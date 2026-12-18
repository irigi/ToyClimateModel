//! G3a: reading a heightmap into the model's convention (P10 acceptance rows 6, ETOPO part, and 7).
//!
//! The model's convention (`toyclim_core::io::heightmap`, `surface::geography`): an
//! equirectangular `[lat][lon]` array, row 0 at the north, column 0 starting at 0° E, metres
//! above sea level, ≤ 0 is ocean, stored as float32 `.npy`. The import changes nothing but the
//! layout: it flips a south-first map, turns the columns so that column 0 starts at 0° E, and
//! converts to float32 exactly as `io::heightmap::read` does. No resampling, no smoothing: the
//! model regrids the fine map itself (`geography::from_heightmap`), so a world imported from a
//! file gives the land fraction and orography the file gives directly (row 7).
//!
//! G3b adds image input (`crate::edit::png`, `crate::edit::tiff`): 8 and 16-bit greyscale PNG,
//! TIFF and GeoTIFF. A GeoTIFF places itself (global latitude–longitude grid, checked) and is
//! read in metres; a PNG or a plain unsigned-integer TIFF holds grey levels, turned into metres
//! by a vertical scale and a sea level that are given or estimated ([`Vertical`]).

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
    /// PNG, 8 or 16-bit grey (or RGB with R = G = B), width = 2 × height (G3b).
    Png,
    /// TIFF without using a georeference: placed by `--lon0` and `--south-first`, width = 2 ×
    /// height; unsigned integers are grey levels, signed integers and floats metres (G3b).
    Tiff,
    /// GeoTIFF: a global latitude–longitude grid placed by its georeference, metres (or feet,
    /// by its vertical unit) (G3b).
    GeoTiff,
    /// Chosen from the file's first bytes: npy, PNG, or TIFF (GeoTIFF if it has a
    /// georeference).
    Auto,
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
            "png" => Ok(Format::Png),
            "tiff" => Ok(Format::Tiff),
            "geotiff" => Ok(Format::GeoTiff),
            "auto" => Ok(Format::Auto),
            _ => match s.split_once(':') {
                Some(("i16be", d)) => dims(d).map(|(nlat, nlon)| Format::RawI16Be { nlat, nlon }),
                Some(("i16le", d)) => dims(d).map(|(nlat, nlon)| Format::RawI16Le { nlat, nlon }),
                _ => Err(format!(
                    "unknown format {s:?}: auto, npy, png, tiff, geotiff, etopo5, i16be:NLATxNLON \
                     or i16le:NLATxNLON"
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
            Format::Png => "png".into(),
            Format::Tiff => "tiff".into(),
            Format::GeoTiff => "geotiff".into(),
            Format::Auto => "auto".into(),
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
/// the hash of the source bytes. Metres as stored (no vertical setting); see [`read_with`].
pub fn read(path: &Path, format: Format, layout: Layout) -> Result<(Heightmap, u64), String> {
    let r = read_with(path, format, layout, &Vertical::default())?;
    Ok((r.heightmap, r.hash))
}

/// How stored values become metres: h = (v − sea_level) · scale. Each unset value is taken as
/// stored (metres: scale 1, sea level 0) for files in metres, and estimated for grey levels
/// ([`estimate_vertical`]).
#[derive(Debug, Clone, Copy, Default, PartialEq, serde::Serialize)]
pub struct Vertical {
    /// Metres per stored unit, above and below the sea level (used as given, also for a
    /// GeoTIFF with a vertical unit in feet).
    pub scale: Option<f64>,
    /// The stored value of the sea level (values at or below it are ocean).
    pub sea_level: Option<f64>,
    /// Target land fraction, from which the sea level is estimated (not with `sea_level`).
    pub land_fraction: Option<f64>,
}

/// Earth's hypsometry measured on ETOPO5 (NOAA NGDC 1988, `reference/derived/earth_heightmap.npy`,
/// 2160 × 4320, area-weighted by the cosine of latitude; measured 2026-12-18 for G3b): the land
/// fraction above 0 m, the mean elevation of the land and the mean depth of the ocean \[m\].
pub const EARTH_LAND_FRACTION: f64 = 0.2816;
pub const EARTH_MEAN_LAND_M: f64 = 834.4;
pub const EARTH_MEAN_OCEAN_DEPTH_M: f64 = 3651.4;

/// Smallest share of the area at the lowest grey level that is taken as a painted flat sea.
pub const FLAT_SEA_MIN_AREA: f64 = 0.01;

/// What the vertical setting came to, recorded in `world.json`.
#[derive(Debug, Clone, PartialEq, serde::Serialize)]
pub struct VerticalReport {
    /// "metres" or "grey levels".
    pub units: String,
    /// The sea level as a stored value.
    pub sea_level: f64,
    /// How the sea level was found: "given", "metres" (0), "land fraction F", "flat sea at the
    /// lowest level" or "Earth's land fraction".
    pub sea_level_from: String,
    /// Metres per stored unit above the sea level and below it.
    pub scale_land: f64,
    pub scale_ocean: f64,
    /// "given", "metres", "vertical unit", or "Earth's mean land height and ocean depth".
    pub scale_from: String,
}

/// A read heightmap with its source hash, resolved format and vertical record.
#[derive(Debug, Clone)]
pub struct Imported {
    pub heightmap: Heightmap,
    pub hash: u64,
    pub format: Format,
    pub layout: Layout,
    pub vertical: VerticalReport,
}

/// The format of a file from its first bytes.
pub fn detect(bytes: &[u8]) -> Result<Format, String> {
    if bytes.starts_with(b"\x93NUMPY") {
        Ok(Format::Npy)
    } else if crate::edit::png::is_png(bytes) {
        Ok(Format::Png)
    } else if crate::edit::tiff::is_tiff(bytes) {
        Ok(Format::Tiff)
    } else {
        Err("format not recognised from the file's first bytes: give --format".into())
    }
}

/// Area weight of row j of an equirectangular map (the cosine of the centre latitude).
fn row_weight(j: usize, nlat: usize) -> f64 {
    (90.0 - (j as f64 + 0.5) * 180.0 / nlat as f64)
        .to_radians()
        .cos()
}

/// Area-weighted land fraction of `v > s` (row order does not matter: the weights are
/// symmetric about the equator).
fn land_above(v: &[f64], nlat: usize, nlon: usize, s: f64) -> f64 {
    let (mut land, mut total) = (0.0, 0.0);
    for j in 0..nlat {
        let w = row_weight(j, nlat);
        let n = v[j * nlon..(j + 1) * nlon]
            .iter()
            .filter(|&&x| x > s)
            .count();
        land += w * n as f64;
        total += w * nlon as f64;
    }
    land / total
}

/// The stored value s whose land fraction (area of v > s) is nearest `target`: bisection on
/// the step function, then the nearer of the two sides (ties to the lower s, more land).
pub fn sea_level_for_land_fraction(v: &[f64], nlat: usize, nlon: usize, target: f64) -> f64 {
    let (min, max) = v
        .iter()
        .fold((f64::INFINITY, f64::NEG_INFINITY), |(a, b), &x| {
            (a.min(x), b.max(x))
        });
    if target >= 1.0 {
        return min - 1.0;
    }
    if target <= 0.0 {
        return max;
    }
    // invariant: land(lo) >= target > land(hi)
    let (mut lo, mut hi) = (min - 1.0, max);
    loop {
        let mid = lo + (hi - lo) / 2.0;
        if mid <= lo || mid >= hi {
            break;
        }
        if land_above(v, nlat, nlon, mid) >= target {
            lo = mid;
        } else {
            hi = mid;
        }
    }
    // snap to stored values: the largest value <= lo, the largest value <= hi
    let snap = |s: f64| {
        v.iter()
            .copied()
            .filter(|&x| x <= s)
            .fold(min - 1.0, f64::max)
    };
    let (a, b) = (snap(lo), snap(hi));
    let (fa, fb) = (land_above(v, nlat, nlon, a), land_above(v, nlat, nlon, b));
    if (fb - target).abs() < (fa - target).abs() {
        b
    } else {
        a
    }
}

/// Settle the vertical setting for values `v` (`nlat` × `nlon`, any row order). `grey`: the
/// values are grey levels (estimate what is not given); otherwise metres times `unit_m`.
///
/// Estimation, for grey levels: the sea level from `land_fraction` if given; else, if the lowest
/// level covers at least [`FLAT_SEA_MIN_AREA`] of the area, that level (a painted flat sea);
/// else Earth's land fraction. The scale, if not given, separately above and below the sea
/// level so that the mean land height and mean ocean depth are Earth's (ETOPO5).
pub fn estimate_vertical(
    v: &[f64],
    nlat: usize,
    nlon: usize,
    grey: bool,
    unit_m: f64,
    given: &Vertical,
) -> Result<VerticalReport, String> {
    if given.sea_level.is_some() && given.land_fraction.is_some() {
        return Err("give the sea level or the land fraction, not both".into());
    }
    if let Some(f) = given.land_fraction {
        if !(0.0..=1.0).contains(&f) {
            return Err(format!("land fraction {f} is not in [0, 1]"));
        }
    }
    if let Some(a) = given.scale {
        if !(a.is_finite() && a > 0.0) {
            return Err(format!("vertical scale {a} m per unit is not positive"));
        }
    }
    let (sea_level, sea_level_from) = if let Some(s) = given.sea_level {
        (s, "given".to_string())
    } else if let Some(f) = given.land_fraction {
        (
            sea_level_for_land_fraction(v, nlat, nlon, f),
            format!("land fraction {f}"),
        )
    } else if !grey {
        (0.0, "metres".into())
    } else {
        let min = v.iter().copied().fold(f64::INFINITY, f64::min);
        let (mut at_min, mut total) = (0.0, 0.0);
        for j in 0..nlat {
            let w = row_weight(j, nlat);
            at_min += w * v[j * nlon..(j + 1) * nlon]
                .iter()
                .filter(|&&x| x == min)
                .count() as f64;
            total += w * nlon as f64;
        }
        if at_min / total >= FLAT_SEA_MIN_AREA {
            (min, "flat sea at the lowest level".into())
        } else {
            (
                sea_level_for_land_fraction(v, nlat, nlon, EARTH_LAND_FRACTION),
                "Earth's land fraction".into(),
            )
        }
    };
    let (scale_land, scale_ocean, scale_from) = if let Some(a) = given.scale {
        (a, a, "given".to_string())
    } else if !grey {
        let from = if unit_m == 1.0 {
            "metres"
        } else {
            "vertical unit"
        };
        (unit_m, unit_m, from.to_string())
    } else {
        // area-weighted mean height above and depth below the sea level, in stored units
        let (mut lw, mut lh, mut ow, mut od) = (0.0, 0.0, 0.0, 0.0);
        for j in 0..nlat {
            let w = row_weight(j, nlat);
            for &x in &v[j * nlon..(j + 1) * nlon] {
                if x > sea_level {
                    lw += w;
                    lh += w * (x - sea_level);
                } else if x < sea_level {
                    ow += w;
                    od += w * (sea_level - x);
                }
            }
        }
        let a_l = if lw > 0.0 {
            EARTH_MEAN_LAND_M / (lh / lw)
        } else {
            1.0
        };
        let a_o = if ow > 0.0 {
            EARTH_MEAN_OCEAN_DEPTH_M / (od / ow)
        } else {
            a_l
        };
        (
            a_l,
            a_o,
            "Earth's mean land height and ocean depth".to_string(),
        )
    };
    Ok(VerticalReport {
        units: if grey { "grey levels" } else { "metres" }.into(),
        sea_level,
        sea_level_from,
        scale_land,
        scale_ocean,
        scale_from,
    })
}

/// Apply a settled vertical setting: h = (v − s) · (scale above or below). Exactly the stored
/// value (as f32) when the setting is the identity.
pub fn apply_vertical(v: &[f64], r: &VerticalReport) -> Vec<f32> {
    if r.sea_level == 0.0 && r.scale_land == 1.0 && r.scale_ocean == 1.0 {
        return v.iter().map(|&x| x as f32).collect();
    }
    v.iter()
        .map(|&x| {
            let d = x - r.sea_level;
            (d * if d > 0.0 { r.scale_land } else { r.scale_ocean }) as f32
        })
        .collect()
}

/// Read `path` in `format`, settle the vertical setting and bring the map into the model's
/// convention. For a GeoTIFF the georeference sets the layout (a given layout other than the
/// default is refused); PNG and TIFF must be twice as wide as high (a global equirectangular
/// map).
pub fn read_with(
    path: &Path,
    format: Format,
    layout: Layout,
    vertical: &Vertical,
) -> Result<Imported, String> {
    let bytes = std::fs::read(path).map_err(|e| format!("{}: {e}", path.display()))?;
    let hash = fnv1a64(&bytes);
    let auto = format == Format::Auto;
    let mut format = if auto { detect(&bytes)? } else { format };
    let mut layout = layout;
    let ctx = |e: String| format!("{}: {e}", path.display());
    // (values, nlat, nlon, grey levels?, metres per unit)
    let (values, nlat, nlon, grey, unit_m): (Vec<f64>, usize, usize, bool, f64) = match format {
        Format::Png => {
            let img = crate::edit::png::decode(&bytes).map_err(ctx)?;
            let g = img.grey().map_err(ctx)?;
            check_global_shape(img.width, img.height).map_err(ctx)?;
            let v = g.into_iter().map(|x| x as f64).collect();
            (v, img.height, img.width, true, 1.0)
        }
        Format::Tiff | Format::GeoTiff => {
            // a TIFF with a georeference read as GeoTIFF only when the format was detected
            let detected = format == Format::Tiff && auto;
            let mut placed: Option<crate::edit::tiff::Placement> = None;
            let r = crate::edit::tiff::decode_checked(&bytes, |r| {
                if format == Format::GeoTiff || (detected && r.geo.is_some()) {
                    if layout != Layout::default() {
                        return Err(
                            "a GeoTIFF places itself: --lon0 and --south-first are not used \
                             with it (give --format tiff to place it by hand)"
                                .into(),
                        );
                    }
                    placed = Some(crate::edit::tiff::placement(r)?);
                    Ok(())
                } else {
                    check_global_shape(r.width, r.height)
                }
            })
            .map_err(ctx)?;
            let mut unit_m = 1.0;
            if let Some(p) = placed {
                format = Format::GeoTiff;
                layout = Layout {
                    south_first: p.south_first,
                    lon0: p.lon0,
                };
                unit_m = p.vertical_m;
            }
            if let Some(nd) = r.nodata {
                let n = r
                    .data
                    .iter()
                    .filter(|&&x| x == nd || (nd.is_nan() && x.is_nan()))
                    .count();
                if n > 0 {
                    return Err(ctx(format!(
                        "{n} pixels hold the nodata value {nd}: fill them first (every cell \
                         needs an elevation)"
                    )));
                }
            }
            let grey = format == Format::Tiff
                && matches!(r.sample, crate::edit::tiff::Sample::Unsigned(_));
            (r.data, r.height, r.width, grey, unit_m)
        }
        Format::Npy => {
            let (d, nlat, nlon) = toyclim_core::io::heightmap::read(path)?;
            (
                d.into_iter().map(|x| x as f64).collect(),
                nlat,
                nlon,
                false,
                1.0,
            )
        }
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
                    v as f64
                })
                .collect();
            (d, nlat, nlon, false, 1.0)
        }
        Format::Auto => unreachable!("resolved above"),
    };
    if let Some(x) = values.iter().find(|x| !x.is_finite()) {
        return Err(format!("{}: value {x} is not finite", path.display()));
    }
    let report = estimate_vertical(&values, nlat, nlon, grey, unit_m, vertical).map_err(ctx)?;
    let data = apply_vertical(&values, &report);
    if let Some(x) = data.iter().find(|x| !x.is_finite() || x.abs() > MAX_ABS_M) {
        return Err(format!(
            "{}: value {x} is not an elevation in metres (|h| <= {MAX_ABS_M} m; check the units \
             or the vertical scale)",
            path.display()
        ));
    }
    let heightmap = orient(Heightmap { data, nlat, nlon }, layout)?;
    Ok(Imported {
        heightmap,
        hash,
        format,
        layout,
        vertical: report,
    })
}

/// A global equirectangular image is twice as wide as it is high.
fn check_global_shape(width: usize, height: usize) -> Result<(), String> {
    if width != 2 * height || height < 2 {
        return Err(format!(
            "{width} × {height} pixels: a global equirectangular map (360° × 180°) is twice as \
             wide as it is high"
        ));
    }
    Ok(())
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
