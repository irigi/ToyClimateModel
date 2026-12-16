//! G3a: reading a heightmap into the model's convention (P10 acceptance rows 6, ETOPO part, and 7).
//!
//! The model's convention (`toyclim_core::io::heightmap`, `surface::geography`): an
//! equirectangular `[lat][lon]` array, row 0 at the north, column 0 starting at 0° E, metres
//! above sea level, ≤ 0 is ocean, stored as float32 `.npy`. The import changes nothing but the
//! layout: it flips a south-first map, turns the columns so that column 0 starts at 0° E, and
//! converts to float32 exactly as `io::heightmap::read` does. No resampling, no smoothing: the
//! model regrids the fine map itself (`geography::from_heightmap`), so a world imported from a
//! file gives the land fraction and orography the file gives directly (row 7).

use std::path::Path;

/// Source formats.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Format {
    /// `.npy` float32 or float64 `[lat][lon]` (read with `toyclim_core::io::heightmap`).
    Npy,
    /// Raw 16-bit signed integers, big-endian, `nlat` × `nlon`, row-major, metres.
    RawI16Be { nlat: usize, nlon: usize },
    /// Raw 16-bit signed integers, little-endian.
    RawI16Le { nlat: usize, nlon: usize },
}

impl Format {
    /// ETOPO5 (NOAA NGDC 1988, `ETOPO5.DAT`): 2160 × 4320 big-endian int16, row 0 at 90° N,
    /// column 0 at 0° E, 5 arc-minutes (as `tools/fetch_reference.py`, `etopo5`).
    pub const ETOPO5: Format = Format::RawI16Be {
        nlat: 2160,
        nlon: 4320,
    };

    /// Parse "npy", "etopo5", "i16be:NLATxNLON" or "i16le:NLATxNLON".
    pub fn parse(s: &str) -> Result<Self, String> {
        let dims = |d: &str| -> Result<(usize, usize), String> {
            let (a, b) = d
                .split_once('x')
                .ok_or_else(|| format!("format {s:?}: dimensions as NLATxNLON"))?;
            let n = |x: &str| {
                x.parse::<usize>()
                    .map_err(|_| format!("format {s:?}: {x:?} is not a size"))
            };
            Ok((n(a)?, n(b)?))
        };
        match s {
            "npy" => Ok(Format::Npy),
            "etopo5" => Ok(Format::ETOPO5),
            _ => match s.split_once(':') {
                Some(("i16be", d)) => dims(d).map(|(nlat, nlon)| Format::RawI16Be { nlat, nlon }),
                Some(("i16le", d)) => dims(d).map(|(nlat, nlon)| Format::RawI16Le { nlat, nlon }),
                _ => Err(format!(
                    "unknown format {s:?}: npy, etopo5, i16be:NLATxNLON or i16le:NLATxNLON"
                )),
            },
        }
    }

    pub fn name(&self) -> String {
        match *self {
            Format::Npy => "npy".into(),
            f if f == Format::ETOPO5 => "etopo5".into(),
            Format::RawI16Be { nlat, nlon } => format!("i16be:{nlat}x{nlon}"),
            Format::RawI16Le { nlat, nlon } => format!("i16le:{nlat}x{nlon}"),
        }
    }
}

/// Layout of the source.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Layout {
    /// Row 0 is the southernmost row (flip to north-first).
    pub south_first: bool,
    /// Longitude \[°\] of the western edge of column 0 (turned so that column 0 starts at
    /// 0° E); must be a whole number of columns.
    pub lon0: f64,
}

impl Default for Layout {
    fn default() -> Self {
        Layout {
            south_first: false,
            lon0: 0.0,
        }
    }
}

/// Largest accepted |elevation| \[m\]: anything beyond is taken for wrong units or a corrupt
/// file (Olympus Mons rises about 22 km above the Martian datum).
pub const MAX_ABS_M: f32 = 1.0e5;

/// A heightmap in the model's convention.
#[derive(Debug, Clone, PartialEq)]
pub struct Heightmap {
    pub data: Vec<f32>,
    pub nlat: usize,
    pub nlon: usize,
}

/// FNV-1a 64-bit hash of the source bytes (identification in `world.json`, not security).
pub fn fnv1a64(bytes: &[u8]) -> u64 {
    bytes.iter().fold(0xcbf2_9ce4_8422_2325, |h, &b| {
        (h ^ b as u64).wrapping_mul(0x0000_0100_0000_01b3)
    })
}

/// Read `path` in `format` and bring it into the model's convention. Returns the heightmap and
/// the hash of the source bytes.
pub fn read(path: &Path, format: Format, layout: Layout) -> Result<(Heightmap, u64), String> {
    let bytes = std::fs::read(path).map_err(|e| format!("{}: {e}", path.display()))?;
    let hash = fnv1a64(&bytes);
    let (data, nlat, nlon) = match format {
        Format::Npy => toyclim_core::io::heightmap::read(path)?,
        Format::RawI16Be { nlat, nlon } | Format::RawI16Le { nlat, nlon } => {
            if nlat < 2 || nlon < 2 || bytes.len() != 2 * nlat * nlon {
                return Err(format!(
                    "{}: {} bytes, expected 2 × {nlat} × {nlon}",
                    path.display(),
                    bytes.len()
                ));
            }
            let be = matches!(format, Format::RawI16Be { .. });
            // pairs by index (`as_chunks` needs Rust 1.88; the workspace's minimum is 1.87)
            let d = (0..nlat * nlon)
                .map(|k| {
                    let c = [bytes[2 * k], bytes[2 * k + 1]];
                    let v = if be {
                        i16::from_be_bytes(c)
                    } else {
                        i16::from_le_bytes(c)
                    };
                    v as f32
                })
                .collect();
            (d, nlat, nlon)
        }
    };
    if let Some(x) = data.iter().find(|x| !x.is_finite() || x.abs() > MAX_ABS_M) {
        return Err(format!(
            "{}: value {x} is not an elevation in metres (|h| <= {MAX_ABS_M} m)",
            path.display()
        ));
    }
    let h = orient(Heightmap { data, nlat, nlon }, layout)?;
    Ok((h, hash))
}

/// Flip and turn a heightmap into the model's convention.
pub fn orient(mut h: Heightmap, layout: Layout) -> Result<Heightmap, String> {
    let (nlat, nlon) = (h.nlat, h.nlon);
    if layout.south_first {
        let mut d = Vec::with_capacity(h.data.len());
        for j in (0..nlat).rev() {
            d.extend_from_slice(&h.data[j * nlon..(j + 1) * nlon]);
        }
        h.data = d;
    }
    let cols = layout.lon0.rem_euclid(360.0) / 360.0 * nlon as f64;
    let shift = cols.round();
    if (cols - shift).abs() > 1e-9 {
        return Err(format!(
            "lon0 {}° is not a whole number of columns ({} per 360°)",
            layout.lon0, nlon
        ));
    }
    // column c of the source starts at lon0 + c·Δλ; it goes to column (c + shift) mod nlon
    let shift = shift as usize % nlon;
    if shift != 0 {
        for row in h.data.chunks_exact_mut(nlon) {
            row.rotate_right(shift);
        }
    }
    Ok(h)
}

/// Area-weighted statistics of a heightmap (cell areas ∝ the cosine of the row's centre
/// latitude).
#[derive(Debug, Clone, PartialEq, serde::Serialize)]
pub struct Hypsometry {
    /// Area fraction above 0 m.
    pub land_fraction: f64,
    /// Mean elevation of the land \[m\].
    pub mean_land_m: f64,
    /// Mean depth of the ocean below 0 m \[m, positive\].
    pub mean_ocean_depth_m: f64,
    pub min_m: f64,
    pub max_m: f64,
    /// Lower edge of the first 500 m bin \[m\].
    pub histogram_from_m: f64,
    /// Area fraction per 500 m bin from `histogram_from_m`.
    pub histogram_500m: Vec<f64>,
}

pub fn hypsometry(h: &Heightmap) -> Hypsometry {
    let (nlat, nlon) = (h.nlat, h.nlon);
    let (mut min, mut max) = (f64::INFINITY, f64::NEG_INFINITY);
    for &x in &h.data {
        min = min.min(x as f64);
        max = max.max(x as f64);
    }
    let from = (min / 500.0).floor() * 500.0;
    let nbins = (((max - from) / 500.0).floor() as usize + 1).max(1);
    let mut hist = vec![0.0; nbins];
    let (mut total, mut land, mut land_h, mut ocean, mut ocean_d) = (0.0, 0.0, 0.0, 0.0, 0.0);
    for j in 0..nlat {
        let lat = (90.0 - (j as f64 + 0.5) * 180.0 / nlat as f64).to_radians();
        let w = lat.cos();
        for &x in &h.data[j * nlon..(j + 1) * nlon] {
            let x = x as f64;
            total += w;
            if x > 0.0 {
                land += w;
                land_h += w * x;
            } else {
                ocean += w;
                ocean_d -= w * x;
            }
            let b = (((x - from) / 500.0).floor() as usize).min(nbins - 1);
            hist[b] += w;
        }
    }
    hist.iter_mut().for_each(|v| *v /= total);
    Hypsometry {
        land_fraction: land / total,
        mean_land_m: if land > 0.0 { land_h / land } else { 0.0 },
        mean_ocean_depth_m: if ocean > 0.0 { ocean_d / ocean } else { 0.0 },
        min_m: min,
        max_m: max,
        histogram_from_m: from,
        histogram_500m: hist,
    }
}
