//! One height correction for every value made below the model cell (question 197; SPEC.md
//! §9.4.9; owner, 2026-12-21: "any weather model, now or later, that makes weather at stations
//! or elsewhere MUST be the same model").
//!
//! The model's tas belongs to the model's own surface: the spectrally filtered orography
//! Φ_s / g (`primitive/setup.rs`, `surface/geography.rs::from_heightmap`; saved as `orog`). A
//! value at another height z (the drawn relief, a station) is
//!
//! ```text
//!     t(z) = t − Γ (z − z_model)                                       [`t_at`]
//! ```
//!
//! with Γ the model's own climatological lower-troposphere lapse rate per cell and month
//! ([`model_lapse`]), never a fixed 6.5 K/km. Hourly uses take Γ of the hour's calendar month
//! (the hourly tas − t850 includes the boundary layer's daily cycle; SPEC.md asks for the
//! climatological rate). The model's cell means are not changed: the correction is a
//! difference from the model's height, applied by the readers (the viewer, the P8 tools via
//! `toyclim lapse`); the model's own output (`stations.rs`) stays at the cell's height.
//!
//! Definition (the one of `tools/lapse_rate.py`, which this replaces; that file's formula is
//! kept only as the identity test), between the 2 m temperature and 850 hPa:
//!
//! ```text
//!     Γ = (tas − t850) / (z850 − z_s − 2 m),   z850 − z_s = (R T̄ / g) ln(p_s / 850 hPa),
//!     T̄ = (tas + t850) / 2                     (hypsometric equation over the layer)
//! ```
//!
//! with the planet's R, g and c_p. Rules:
//! 1. Γ is computed only where 0.6 ≤ 850 hPa / p_s ≤ 850/900 (850 hPa in the lower
//!    troposphere, above the ground: the model holds t850 constant below its lowest level).
//!    Elsewhere Γ is filled, month by month, by repeated averaging of the valid or filled
//!    cells among the 8 neighbours (longitude periodic, no wrap over the poles), from the valid
//!    cells inwards. A month with no valid cell: not available.
//! 2. Inversions (Γ < 0) are kept.
//! 3. Γ ≤ g / c_p (the dry adiabat).
//! 4. p_s: the saved monthly `ps`; else the monthly means of the saved `ps` snapshots; only
//!    if neither exists, estimated from `psl` and the orography with T_m = tas + Γ_e z_s / 2,
//!    Γ_e = 6.5 K/km ([`PS_ESTIMATE_LAPSE`], part of the definition: Γ is not yet known there).

use super::archive::RunArchive;
use crate::io::npy;
use crate::planet::Planet;
use serde_json::Value;

/// The upper pressure of the layer \[Pa\].
pub const P850: f64 = 85000.0;
/// 850 hPa / p_s at most: at least about 450 m of layer.
pub const RATIO_MAX: f64 = 850.0 / 900.0;
/// 850 hPa / p_s at least: at most about 4 km of layer (lower troposphere).
pub const RATIO_MIN: f64 = 0.6;
/// \[K m⁻¹\] Only in rule 4's estimate of p_s from psl when a run saved no surface pressure.
pub const PS_ESTIMATE_LAPSE: f64 = 0.0065;

/// The value at height `z_target` of a value `t` that belongs to the height `z_model`, with
/// lapse rate `gamma` \[K m⁻¹\]: t − Γ (z_target − z_model). The one formula of every value
/// made below the model cell.
#[inline]
pub fn t_at(t: f64, z_model: f64, z_target: f64, gamma: f64) -> f64 {
    t - gamma * (z_target - z_model)
}

/// Surface pressure from the sea-level pressure at height `z` \[m\], hypsometric with the
/// layer's mean temperature t + Γ z / 2 (`t` the near-surface temperature \[K\], Γ \[K m⁻¹\]).
pub fn ps_from_psl(psl: f64, t: f64, z: f64, gamma: f64, planet: &Planet) -> f64 {
    let tm = t + 0.5 * gamma * z;
    psl * (-planet.gravity * z / (planet.gas_constant * tm)).exp()
}

/// Γ \[K m⁻¹\] where rule 1 allows it, NaN elsewhere.
pub fn raw_lapse(tas: f64, t850: f64, ps: f64, rd: f64, g: f64) -> f64 {
    let r = P850 / ps;
    if !(RATIO_MIN..=RATIO_MAX).contains(&r) {
        return f64::NAN;
    }
    let tbar = 0.5 * (tas + t850);
    let dz = rd * tbar / g * (ps / P850).ln() - 2.0;
    (tas - t850) / dz
}

/// Rule 1's filling of one month in place (`[lat·lon]`, row 0 at the north): repeated
/// averaging of the valid or already filled cells among the 8 neighbours.
pub fn fill(g: &mut [f64], nlat: usize, nlon: usize) -> Result<(), String> {
    if g.iter().all(|x| x.is_nan()) {
        return Err("no cell where 850 hPa lies in the lower troposphere \
                    (0.6 <= 850 hPa / p_s <= 850/900)"
            .into());
    }
    let mut s = vec![0.0; g.len()];
    let mut n = vec![0u32; g.len()];
    while g.iter().any(|x| x.is_nan()) {
        s.iter_mut().for_each(|x| *x = 0.0);
        n.iter_mut().for_each(|x| *x = 0);
        // the order of the sums is tools/lapse_rate.py's (dj, di) loop, so that the result is
        // the same to the last bit
        for dj in [-1i64, 0, 1] {
            for di in [-1i64, 0, 1] {
                if dj == 0 && di == 0 {
                    continue;
                }
                for j in 0..nlat {
                    let js = j as i64 - dj;
                    if js < 0 || js >= nlat as i64 {
                        continue; // no wrap over the poles
                    }
                    for i in 0..nlon {
                        let is = (i as i64 - di).rem_euclid(nlon as i64) as usize;
                        let v = g[js as usize * nlon + is];
                        let k = j * nlon + i;
                        if !v.is_nan() {
                            s[k] += v;
                            n[k] += 1;
                        }
                    }
                }
            }
        }
        for k in 0..g.len() {
            if g[k].is_nan() && n[k] > 0 {
                g[k] = s[k] / n[k] as f64;
            }
        }
    }
    Ok(())
}

/// The model's lapse rate per calendar month and cell.
#[derive(Debug, Clone)]
pub struct Lapse {
    /// Γ \[K m⁻¹\], `[month][lat·lon]`.
    pub gamma: Vec<Vec<f64>>,
    /// Cells filled from neighbours (rule 1), `[month][lat·lon]`.
    pub filled: Vec<Vec<bool>>,
    /// How p_s was obtained.
    pub ps_source: String,
}

impl Lapse {
    /// A plain note: what Γ is and where p_s came from.
    pub fn note(&self) -> String {
        format!(
            "the model's lapse rate tas to 850 hPa (p_s: {})",
            self.ps_source
        )
    }

    /// Mean Γ over the given months.
    pub fn mean_of(&self, months: &[usize]) -> Vec<f64> {
        let n = self.gamma[0].len();
        let mut out = vec![0.0; n];
        for &m in months {
            for (o, x) in out.iter_mut().zip(&self.gamma[m]) {
                *o += x;
            }
        }
        let k = months.len().max(1) as f64;
        out.iter_mut().for_each(|o| *o /= k);
        out
    }
}

/// Γ from monthly fields (`[month][lat·lon]`, K and Pa) on an `nlat` × `nlon` grid.
pub fn lapse_from(
    tas: &[Vec<f64>],
    t850: &[Vec<f64>],
    ps: &[Vec<f64>],
    nlat: usize,
    nlon: usize,
    planet: &Planet,
    ps_source: String,
) -> Result<Lapse, String> {
    let (rd, g) = (planet.gas_constant, planet.gravity);
    let cap = g / planet.cp;
    let mut gamma = Vec::with_capacity(tas.len());
    let mut filled = Vec::with_capacity(tas.len());
    for m in 0..tas.len() {
        let mut raw: Vec<f64> = (0..tas[m].len())
            .map(|k| raw_lapse(tas[m][k], t850[m][k], ps[m][k], rd, g))
            .collect();
        filled.push(raw.iter().map(|x| x.is_nan()).collect());
        fill(&mut raw, nlat, nlon).map_err(|e| format!("month {m}: {e}"))?;
        raw.iter_mut().for_each(|x| *x = x.min(cap));
        gamma.push(raw);
    }
    Ok(Lapse {
        gamma,
        filled,
        ps_source,
    })
}

/// A monthly climatology `[month][lat·lon]` in f64 (a one-month calendar: the whole-run mean),
/// as `tools/world_data.py` reads it; a month without samples is an error.
fn climate(a: &RunArchive, v: &str) -> Result<Vec<Vec<f64>>, String> {
    let n = a.grid.len();
    let nm = a.nmonths();
    let clim = a.dir.join("climatology");
    let monthly = clim.join(format!("monthly_{v}.npy"));
    let (d, _) = if nm == 1 && !monthly.exists() {
        read_f64(&clim.join(format!("mean_{v}.npy")))
            .map_err(|_| format!("field {v} missing (one-month calendar)"))?
    } else {
        read_f64(&monthly).map_err(|_| format!("field {v} missing"))?
    };
    if d.len() != nm * n {
        return Err(format!("monthly_{v}: {} values, not {nm} × {n}", d.len()));
    }
    if d.iter().any(|x| x.is_nan()) {
        return Err(format!(
            "monthly_{v} has months without samples; the run must cover a full year"
        ));
    }
    Ok(d.chunks(n).map(<[f64]>::to_vec).collect())
}

/// An `.npy` file as f64, whichever of f32 or f64 it holds (as numpy's `astype(float)`).
fn read_f64(path: &std::path::Path) -> Result<(Vec<f64>, Vec<usize>), String> {
    npy::read::<f64>(path)
        .or_else(|_| {
            npy::read::<f32>(path).map(|(d, s)| (d.iter().map(|&x| x as f64).collect(), s))
        })
        .map_err(|e| format!("{}: {e}", path.display()))
}

/// Monthly means of the saved `ps` snapshots by the model's calendar (`system/calendar.rs`:
/// floor(frac(t / year) × months)), snapshots before the climatology's start left out; None
/// without snapshots or with a month that has none.
fn ps_from_snapshots(a: &RunArchive, meta: &Value) -> Option<(Vec<Vec<f64>>, String)> {
    let dt = meta.pointer("/config/dt").and_then(Value::as_f64)?;
    if dt == 0.0 {
        return None;
    }
    let year = meta
        .pointer("/calendar/year")
        .and_then(Value::as_f64)
        .unwrap_or(365.25 * 86400.0);
    let start = meta
        .pointer("/config/climatology/start")
        .and_then(Value::as_f64)
        .unwrap_or(0.0);
    let mut files: Vec<(u64, std::path::PathBuf)> = std::fs::read_dir(a.dir.join("fields"))
        .ok()?
        .flatten()
        .filter_map(|e| {
            let name = e.file_name().to_string_lossy().into_owned();
            let step = name
                .strip_prefix("ps_")?
                .strip_suffix(".npy")?
                .parse()
                .ok()?;
            Some((step, e.path()))
        })
        .collect();
    files.sort();
    let (nm, n) = (a.nmonths(), a.grid.len());
    let mut sums = vec![vec![0.0; n]; nm];
    let mut count = vec![0usize; nm];
    for (step, p) in files {
        let t = step as f64 * dt;
        if t < start {
            continue;
        }
        let m = (((t / year).rem_euclid(1.0) * nm as f64) as usize).min(nm - 1);
        let (d, _) = read_f64(&p).ok()?;
        for (s, x) in sums[m].iter_mut().zip(&d) {
            *s += *x;
        }
        count[m] += 1;
    }
    if count.contains(&0) {
        return None;
    }
    for (s, &c) in sums.iter_mut().zip(&count) {
        s.iter_mut().for_each(|x| *x /= c as f64);
    }
    let (lo, hi) = (count.iter().min()?, count.iter().max()?);
    let total: usize = count.iter().sum();
    Some((
        sums,
        format!("monthly means of the saved ps snapshots ({total} snapshots, {lo}-{hi} per month)"),
    ))
}

/// The model's lapse rate of a saved run (rules 1–4), or why it is not available.
pub fn model_lapse(a: &RunArchive) -> Result<Lapse, String> {
    let meta: Value = std::fs::read_to_string(a.dir.join("meta.json"))
        .ok()
        .and_then(|s| serde_json::from_str(&s).ok())
        .unwrap_or(Value::Null);
    let tas = climate(a, "tas")?;
    let t850 = climate(a, "t850")?;
    let (ps, how) = if a.has_monthly("ps") {
        (climate(a, "ps")?, "saved monthly ps".to_string())
    } else if let Some(s) = ps_from_snapshots(a, &meta) {
        s
    } else {
        let psl = climate(a, "psl")?;
        let orog = a.orography();
        let est = psl
            .iter()
            .zip(&tas)
            .map(|(p, t)| {
                p.iter()
                    .zip(t)
                    .zip(&orog)
                    .map(|((&p, &t), &z)| {
                        ps_from_psl(p, t, (z as f64).max(0.0), PS_ESTIMATE_LAPSE, &a.planet)
                    })
                    .collect()
            })
            .collect();
        (est, "estimated from psl and the orography".to_string())
    };
    lapse_from(&tas, &t850, &ps, a.grid.nlat, a.grid.nlon, &a.planet, how)
}

/// Γ of every calendar month and the model's surface height at a point, bilinear from the four
/// cells around it with the weights of the model's own station output (`stations.rs`).
#[derive(Debug, Clone)]
pub struct PointLapse {
    /// The model's surface height at the point \[m\].
    pub z_model: f64,
    /// Γ per calendar month \[K m⁻¹\].
    pub gamma: Vec<f64>,
}

/// [`PointLapse`] at (`lat`, `lon`) \[degrees\].
pub fn at_point(a: &RunArchive, lat: f64, lon: f64) -> Result<PointLapse, String> {
    let l = a.lapse()?;
    let g = &a.grid;
    let s = crate::grid::PointSampler::new(g, lat.to_radians(), lon.to_radians());
    let orog: Vec<f64> = a.orography().iter().map(|&z| z as f64).collect();
    Ok(PointLapse {
        z_model: s.sample_f64(&orog, g.nlon),
        gamma: l.gamma.iter().map(|m| s.sample_f64(m, g.nlon)).collect(),
    })
}

/// The month of a model time \[s\] by the model's calendar.
pub fn month_of_time(t: f64, year: f64, nmonths: usize) -> usize {
    (((t / year).rem_euclid(1.0) * nmonths as f64) as usize).min(nmonths.max(1) - 1)
}

/// The height a value is drawn at on the display: the drawn relief on land, the sea surface
/// (0 m) over sea that the relief shows as below 0 (its floor is not where the air is).
pub fn drawn_height(elev: f32, land: f32) -> f64 {
    if elev < 0.0 && land < 0.5 {
        0.0
    } else {
        elev as f64
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// t_at at the model's own height returns the model's value exactly; above it, colder by
    /// Γ per metre; an inversion (Γ < 0) makes it warmer.
    #[test]
    fn t_at_is_exact_at_the_model_height() {
        for &(t, z, g) in &[
            (288.15, 0.0, 0.0065),
            (250.3, 3120.7, 0.0091),
            (301.0, -40.0, -0.002),
        ] {
            assert_eq!(t_at(t, z, z, g), t);
        }
        assert!((t_at(280.0, 500.0, 1500.0, 0.006) - 274.0).abs() < 1e-12);
        assert!((t_at(270.0, 500.0, 1500.0, -0.002) - 272.0).abs() < 1e-12);
    }

    /// The layer depth is hypsometric: tas − t850 = 6.5 K over the depth of an isothermal-mean
    /// layer gives 6.5 K/depth; outside the window NaN; the cap at g / c_p holds.
    #[test]
    fn raw_lapse_and_window() {
        let p = Planet::earth();
        let (tas, t850, ps) = (290.0, 280.0, 100000.0);
        let dz = p.gas_constant * 285.0 / p.gravity * (ps / P850).ln() - 2.0;
        let g = raw_lapse(tas, t850, ps, p.gas_constant, p.gravity);
        assert!((g - 10.0 / dz).abs() < 1e-15, "{g}");
        assert!(raw_lapse(tas, t850, 88000.0, p.gas_constant, p.gravity).is_nan());
        assert!(raw_lapse(tas, t850, 150000.0, p.gas_constant, p.gravity).is_nan());
        // cap: a 4×4 grid with a super-adiabatic column and one cell to fill
        let n = 16;
        let tas = vec![vec![300.0; n]];
        let t850 = vec![vec![270.0; n]];
        let mut ps = vec![vec![100000.0; n]];
        ps[0][5] = 80000.0;
        let l = lapse_from(&tas, &t850, &ps, 4, 4, &p, "test".into()).unwrap();
        let cap = p.gravity / p.cp;
        assert!(l.gamma[0].iter().all(|&x| x == cap));
        assert!(l.filled[0][5] && !l.filled[0][4]);
    }

    /// Filling: a single valid cell spreads to the whole grid; no wrap over the poles (a cell
    /// in the first row is not a neighbour of the last row); longitudes wrap.
    #[test]
    fn fill_spreads_from_valid_cells() {
        let (nlat, nlon) = (3, 4);
        let mut g = vec![f64::NAN; nlat * nlon];
        g[0] = 1.0; // row 0, col 0
        g[nlon * 2 + 2] = 3.0; // row 2, col 2
        fill(&mut g, nlat, nlon).unwrap();
        // row 0, col 3 touches col 0 across the date line only
        assert_eq!(g[3], 1.0);
        // row 1, col 1: neighbours (0,0) = 1 and (2,2) = 3
        assert_eq!(g[nlon + 1], 2.0);
        assert!(g.iter().all(|x| x.is_finite()));
        let mut none = vec![f64::NAN; 4];
        assert!(fill(&mut none, 2, 2).is_err());
    }

    /// The same rule as `tools/lapse_rate.py` on a saved run: set TOYCLIM_LAPSE_RUN to a run
    /// and TOYCLIM_LAPSE_PY to the tool's Γ (`.npy`, `[month][lat][lon]`, float64) to compare
    /// (`tools/test_height.py` does both).
    #[test]
    #[ignore]
    fn identical_to_tools_lapse_rate_py() {
        let (Ok(run), Ok(py)) = (
            std::env::var("TOYCLIM_LAPSE_RUN"),
            std::env::var("TOYCLIM_LAPSE_PY"),
        ) else {
            return;
        };
        let a = RunArchive::open(std::path::Path::new(&run)).unwrap();
        let l = model_lapse(&a).unwrap();
        let (want, _) = npy::read::<f64>(std::path::Path::new(&py)).unwrap();
        let got: Vec<f64> = l.gamma.concat();
        assert_eq!(got.len(), want.len());
        let worst = got
            .iter()
            .zip(&want)
            .map(|(a, b)| (a - b).abs())
            .fold(0.0, f64::max);
        assert!(worst < 1e-12, "largest difference {worst} K/m");
    }
}
