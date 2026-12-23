//! The weather stream (SPEC.md §9.6 P9, stage V1): a light set of 2-D fields sampled every
//! few hours (6 h by default) for the explorer's "Now" maps, the meteogram and the wind
//! particles. Output only: sampling reads the model state and changes nothing (checked
//! bitwise with `scripts/regress`, see `docs/progress.md`).
//!
//! Values are stored as IEEE half precision after a per-field linear transform,
//! `stored = (value − offset) · scale`, chosen so that every field sits in the normal f16
//! range with about three significant digits (pressure as a departure from 1013.25 hPa,
//! temperatures in °C, precipitation in mm/day, humidity in g/kg). The transform is written
//! to `weather/weather.json`; readers apply `value = stored / scale + offset`.

use crate::config::WeatherConfig;
use crate::model::Model;

/// The default fields: surface weather plus wind and temperature at 850 and 250 hPa.
/// Fields the model does not offer are left out of the default list (an explicit list
/// with an unknown field is an error).
pub const DEFAULT_FIELDS: &[&str] = &[
    "tas", "huss", "precip", "prsn", "psl", "uas", "vas", "clt", "snw", "sic", "u850", "v850",
    "t850", "u250", "v250", "t250",
];

/// `(offset, scale)` of the stored value for a field name.
pub fn transform(name: &str) -> (f64, f64) {
    match name {
        "psl" | "ps" => (101325.0, 1.0),
        "tas" | "ts" | "tos" => (273.15, 1.0),
        n if n.starts_with('t') && n[1..].chars().all(|c| c.is_ascii_digit()) && n.len() > 1 => {
            (273.15, 1.0)
        }
        "precip" | "prsn" | "evap" | "precip_conv" | "precip_ls" | "precip_evap" => (0.0, 86400.0),
        "huss" | "q" => (0.0, 1000.0),
        // condensed water path in g m⁻² (kg m⁻² values near 1e-5 would be subnormal in f16)
        "clwvi" | "cwp_conv" => (0.0, 1000.0),
        _ => (0.0, 1.0),
    }
}

/// IEEE 754 binary16 bits of an f32, rounded to nearest even (overflow → ±inf, NaN kept).
pub fn f16_from_f32(x: f32) -> u16 {
    let b = x.to_bits();
    let sign = ((b >> 16) & 0x8000) as u16;
    let exp = ((b >> 23) & 0xff) as i32;
    let man = b & 0x7f_ffff;
    if exp == 0xff {
        return sign | 0x7c00 | if man != 0 { 0x200 } else { 0 };
    }
    let e = exp - 127 + 15;
    if e >= 0x1f {
        return sign | 0x7c00;
    }
    if e <= 0 {
        // subnormal or zero: shift the implicit-1 mantissa
        if e < -10 {
            return sign;
        }
        let m = man | 0x80_0000;
        let shift = (14 - e) as u32;
        let half = 1u32 << (shift - 1);
        let rest = m & ((1u32 << shift) - 1);
        let mut v = m >> shift;
        if rest > half || (rest == half && v & 1 == 1) {
            v += 1;
        }
        return sign | v as u16;
    }
    let rest = man & 0x1fff;
    let mut v = ((e as u32) << 10) | (man >> 13);
    if rest > 0x1000 || (rest == 0x1000 && v & 1 == 1) {
        v += 1; // may carry into the exponent, which is the correct rounding (up to inf)
    }
    sign | v as u16
}

/// The f32 value of IEEE binary16 bits.
pub fn f16_to_f32(h: u16) -> f32 {
    let sign = ((h & 0x8000) as u32) << 16;
    let exp = ((h >> 10) & 0x1f) as u32;
    let man = (h & 0x3ff) as u32;
    let bits = match exp {
        0 if man == 0 => sign,
        0 => {
            // subnormal: value = man · 2^-24
            let v = man as f32 * 2f32.powi(-24);
            return if sign != 0 { -v } else { v };
        }
        0x1f => sign | 0x7f80_0000 | (man << 13),
        _ => sign | ((exp + 127 - 15) << 23) | (man << 13),
    };
    f32::from_bits(bits)
}

/// Samples the configured fields every `every` steps and buffers one file's worth
/// ("chunk") of samples at a time.
pub struct WeatherRecorder {
    pub fields: Vec<String>,
    pub transforms: Vec<(f64, f64)>,
    /// Sampling interval in steps.
    pub every: u64,
    /// Samples per file.
    pub chunk: usize,
    /// No samples before this time \[s\].
    pub start: f64,
    pub nlat: usize,
    pub nlon: usize,
    /// Buffered sample times \[s\] and steps of the current chunk.
    pub times: Vec<f64>,
    pub steps: Vec<u64>,
    /// Per field, the buffered samples `[time][lat][lon]` as f16 bits.
    pub data: Vec<Vec<u16>>,
}

impl WeatherRecorder {
    /// `dt` is the model time step \[s\].
    pub fn new(model: &dyn Model, cfg: &WeatherConfig, dt: f64) -> Result<Self, String> {
        let names: Vec<String> = if cfg.fields.is_empty() {
            DEFAULT_FIELDS
                .iter()
                .filter(|n| model.field(n).is_some_and(|f| f.nlev == 1))
                .map(|s| s.to_string())
                .collect()
        } else {
            for n in &cfg.fields {
                match model.field(n) {
                    None => return Err(format!("weather field {n:?} not provided by the model")),
                    Some(f) if f.nlev != 1 => {
                        return Err(format!("weather field {n:?} is 3-D; give a 2-D field"))
                    }
                    _ => {}
                }
            }
            cfg.fields.clone()
        };
        let every = (cfg.every.seconds() / dt).round().max(1.0) as u64;
        let chunk = ((cfg.chunk_days * 86400.0 / (every as f64 * dt)).round() as usize).max(1);
        let g = model.grid();
        Ok(WeatherRecorder {
            transforms: names.iter().map(|n| transform(n)).collect(),
            data: vec![Vec::new(); names.len()],
            fields: names,
            every,
            chunk,
            start: cfg.start.map_or(0.0, |d| d.seconds()),
            nlat: g.nlat,
            nlon: g.nlon,
            times: Vec::new(),
            steps: Vec::new(),
        })
    }

    /// Sample now if `step` is a sampling step. Returns true when the chunk is full (write
    /// it with `io::weather::write_chunk`, then call [`Self::clear`]).
    pub fn maybe_sample(&mut self, model: &dyn Model) -> Result<bool, String> {
        let step = model.step_count();
        if !step.is_multiple_of(self.every) || model.time() < self.start - 1e-6 {
            return Ok(false);
        }
        for ((name, buf), &(off, sc)) in
            self.fields.iter().zip(&mut self.data).zip(&self.transforms)
        {
            let f = model
                .field(name)
                .ok_or_else(|| format!("weather field {name:?} not provided by the model"))?;
            buf.extend(
                f.data
                    .iter()
                    .map(|&x| f16_from_f32(((x as f64 - off) * sc) as f32)),
            );
        }
        self.times.push(model.time());
        self.steps.push(step);
        Ok(self.times.len() >= self.chunk)
    }

    pub fn is_empty(&self) -> bool {
        self.times.is_empty()
    }

    pub fn clear(&mut self) {
        self.times.clear();
        self.steps.clear();
        self.data.iter_mut().for_each(Vec::clear);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn f16_round_trip() {
        for &x in &[
            0.0f32,
            1.0,
            -2.5,
            0.1,
            65504.0,
            6.1035156e-5,
            5.96e-8,
            1234.5,
            -0.0,
        ] {
            let y = f16_to_f32(f16_from_f32(x));
            assert!((y - x).abs() <= x.abs() * 1e-3 + 6e-8, "{x} -> {y}");
        }
        assert_eq!(f16_from_f32(1.0), 0x3c00);
        assert_eq!(f16_from_f32(-2.0), 0xc000);
        assert_eq!(f16_from_f32(65504.0), 0x7bff);
        assert_eq!(f16_from_f32(1e6), 0x7c00);
        assert!(f16_to_f32(f16_from_f32(f32::NAN)).is_nan());
        // round to nearest even: 1 + 2^-11 lies halfway between 1 and 1 + 2^-10
        assert_eq!(f16_from_f32(1.0 + 2f32.powi(-11)), 0x3c00);
        assert_eq!(f16_from_f32(1.0 + 3.0 * 2f32.powi(-11)), 0x3c02);
        // every f16 value survives a round trip exactly
        for h in 0u16..0x7c00 {
            assert_eq!(f16_from_f32(f16_to_f32(h)), h, "{h:#x}");
        }
    }

    #[test]
    fn transforms_keep_values_in_the_normal_range() {
        let cases = [
            ("psl", 95000.0, 105000.0),
            ("tas", 200.0, 330.0),
            ("t250", 190.0, 250.0),
            ("precip", 1e-6, 2e-3),
            ("huss", 1e-4, 0.03),
            ("uas", -40.0, 40.0),
        ];
        for (n, lo, hi) in cases {
            let (o, s) = transform(n);
            for v in [lo, hi] {
                let x = ((v - o) * s) as f32;
                assert!(x.abs() < 6e4, "{n} {v}");
                let back = f16_to_f32(f16_from_f32(x)) as f64 / s + o;
                let tol = match n {
                    "psl" => 10.0,
                    "tas" | "t250" => 0.05,
                    _ => v.abs() * 1e-3,
                };
                assert!((back - v).abs() <= tol, "{n} {v} -> {back}");
            }
        }
    }
}
