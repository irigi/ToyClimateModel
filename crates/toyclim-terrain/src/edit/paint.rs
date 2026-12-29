//! G3b, painted worlds (SPEC.md P10 modes; `docs/plans/explorer-worlds-vegetation.md` §3.2): an
//! image becomes a world.
//!
//! - **mask**: the image says land or sea (brighter than the threshold is land, or darker with
//!   `invert`); the relief is filled in from the distance to the coast with Earth's median
//!   height (land) and depth (sea) at that distance, measured on ETOPO5 (`EARTH_LAND_BY_DISTANCE`,
//!   `EARTH_OCEAN_BY_DISTANCE`): low coasts and shelves, slopes, abyssal plains, higher interiors.
//! - **sketch**: a grey image whose brightness orders the heights: the threshold splits land from
//!   sea, and inside each the rank of a pixel's grey level (by area) is mapped to the same rank of
//!   Earth's land or ocean hypsometry (`EARTH_LAND_QUANTILES`, `EARTH_OCEAN_QUANTILES`), so the
//!   painted world has Earth's hypsometry and the painter's geography.
//! - **ridges**: strokes (an image whose non-black pixels are strokes, its brightness scaling the
//!   height, and/or polylines in the settings) raise mountain ranges along them: a Gaussian
//!   profile of `height_m` and e-folding half-width `width_km` across the stroke, above the plain
//!   (the mask-mode height at that distance from the sea; where the land already stands higher, as
//!   on a sketch's highlands, it is kept), on land only, so the painted coast is kept exactly.
//!
//! The fine map is equirectangular (row 0 north, column 0 at 0° E) at `resolution_deg`; the image
//! is sampled at the pixel centres (nearest pixel), so the coast of the world is the coast of the
//! image to within one fine pixel (acceptance row 6). Everything is sequential and in a fixed
//! order: the same inputs give the same world bit for bit.

use crate::import::{self, Heightmap, Layout};
use serde::{Deserialize, Serialize};
use std::path::{Path, PathBuf};

const R_KM: f64 = 6371.0;

// ------------------------------------------------------------------ distances on the sphere

fn lat_of(j: usize, nlat: usize) -> f64 {
    90.0 - (j as f64 + 0.5) * 180.0 / nlat as f64
}

fn lon_of(i: usize, nlon: usize) -> f64 {
    (i as f64 + 0.5) * 360.0 / nlon as f64
}

fn unit(lon: f64, lat: f64) -> [f64; 3] {
    let (lo, la) = (lon.to_radians(), lat.to_radians());
    [la.cos() * lo.cos(), la.cos() * lo.sin(), la.sin()]
}

/// For every pixel the nearest pixel of `source` (by great-circle distance between pixel
/// centres, found by vector propagation: raster sweeps forward and backward, each pixel taking a
/// neighbour's nearest source if it is nearer, until nothing changes) and the distance to it
/// \[km\]. Pixels with no source anywhere get `usize::MAX` and infinity. Exact to within the
/// usual error of propagation methods (a pixel or so in odd configurations).
pub fn nearest(source: &[bool], nlat: usize, nlon: usize) -> (Vec<usize>, Vec<f64>) {
    let n = nlat * nlon;
    let u: Vec<[f64; 3]> = (0..n)
        .map(|k| unit(lon_of(k % nlon, nlon), lat_of(k / nlon, nlat)))
        .collect();
    let dot = |a: &[f64; 3], b: &[f64; 3]| a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    let mut near = vec![usize::MAX; n];
    let mut best = vec![f64::NEG_INFINITY; n]; // cosine of the distance (larger is nearer)
    for k in 0..n {
        if source[k] {
            near[k] = k;
            best[k] = 1.0;
        }
    }
    let try_from = |k: usize, m: usize, near: &mut [usize], best: &mut [f64]| -> bool {
        let s = near[m];
        if s == usize::MAX || s == near[k] {
            return false;
        }
        let c = dot(&u[k], &u[s]);
        if c > best[k] {
            best[k] = c;
            near[k] = s;
            true
        } else {
            false
        }
    };
    for _ in 0..100 {
        let mut changed = false;
        // forward: neighbours above and to the left (longitude wraps)
        for j in 0..nlat {
            for i in 0..nlon {
                let k = j * nlon + i;
                let w = j * nlon + (i + nlon - 1) % nlon;
                changed |= try_from(k, w, &mut near, &mut best);
                if j > 0 {
                    for di in [nlon - 1, 0, 1] {
                        let m = (j - 1) * nlon + (i + di) % nlon;
                        changed |= try_from(k, m, &mut near, &mut best);
                    }
                }
            }
        }
        // backward: neighbours below and to the right
        for j in (0..nlat).rev() {
            for i in (0..nlon).rev() {
                let k = j * nlon + i;
                let e = j * nlon + (i + 1) % nlon;
                changed |= try_from(k, e, &mut near, &mut best);
                if j + 1 < nlat {
                    for di in [nlon - 1, 0, 1] {
                        let m = (j + 1) * nlon + (i + di) % nlon;
                        changed |= try_from(k, m, &mut near, &mut best);
                    }
                }
            }
        }
        if !changed {
            break;
        }
    }
    let dist = best
        .iter()
        .map(|&c| {
            if c == f64::NEG_INFINITY {
                f64::INFINITY
            } else {
                R_KM * c.clamp(-1.0, 1.0).acos()
            }
        })
        .collect();
    (near, dist)
}

/// Distance \[km\] from each pixel of the other kind to the coast of `source`: the distance to the
/// nearest `source` pixel centre less half a pixel (along a meridian), so that the coast pixel
/// is about half a pixel from the coast at every resolution.
pub fn coast_distance(source: &[bool], nlat: usize, nlon: usize) -> Vec<f64> {
    let half = R_KM * (90.0 / nlat as f64).to_radians();
    nearest(source, nlat, nlon)
        .1
        .into_iter()
        .map(|d| (d - half).max(0.0))
        .collect()
}

/// Area-weighted median of (value, weight) pairs (sorted by value, ties by order).
fn weighted_median(v: &mut [(f64, f64)]) -> f64 {
    v.sort_by(|a, b| a.0.total_cmp(&b.0));
    let total: f64 = v.iter().map(|x| x.1).sum();
    let mut acc = 0.0;
    for x in v.iter() {
        acc += x.1;
        if acc >= total / 2.0 {
            return x.0;
        }
    }
    v.last().map(|x| x.0).unwrap_or(0.0)
}

/// Area-weighted quantiles at q = 0, 0.01, …, 1 of (value, weight) pairs.
fn weighted_quantiles(v: &mut [(f64, f64)]) -> Vec<f64> {
    v.sort_by(|a, b| a.0.total_cmp(&b.0));
    let total: f64 = v.iter().map(|x| x.1).sum();
    let mut out = Vec::with_capacity(101);
    let mut acc = 0.0;
    let mut k = 0;
    for q in 0..=100 {
        let target = q as f64 / 100.0 * total;
        while k + 1 < v.len() && acc + v[k].1 < target {
            acc += v[k].1;
            k += 1;
        }
        out.push(v[k].0);
    }
    out
}

/// Distance bins \[km\] of the Earth tables (lower edges; the last bin is open).
pub const DISTANCE_BINS_KM: [f64; 16] = [
    0.0, 10.0, 25.0, 50.0, 75.0, 100.0, 150.0, 200.0, 300.0, 400.0, 500.0, 750.0, 1000.0, 1500.0,
    2000.0, 3000.0,
];

/// Earth's tables measured on a heightmap (land > 0 m): the median height of the land per bin
/// of distance to the coast (`coast_distance`), the median depth of the sea per bin of distance to land (with the
/// area-weighted mean distance of each bin), and the land and ocean quantiles.
#[derive(Debug, Clone, PartialEq, Serialize)]
pub struct EarthTables {
    pub land_by_distance: Vec<(f64, f64)>,
    pub ocean_by_distance: Vec<(f64, f64)>,
    pub land_quantiles: Vec<f64>,
    pub ocean_quantiles: Vec<f64>,
}

/// Measure the tables on a heightmap (used once on ETOPO5 to write the constants below).
pub fn measure_tables(h: &Heightmap) -> EarthTables {
    let (nlat, nlon) = (h.nlat, h.nlon);
    let land: Vec<bool> = h.data.iter().map(|&x| x > 0.0).collect();
    let sea: Vec<bool> = land.iter().map(|&l| !l).collect();
    let d_to_sea = coast_distance(&sea, nlat, nlon);
    let d_to_land = coast_distance(&land, nlat, nlon);
    let nb = DISTANCE_BINS_KM.len();
    let mut lb: Vec<Vec<(f64, f64)>> = vec![Vec::new(); nb];
    let mut ob: Vec<Vec<(f64, f64)>> = vec![Vec::new(); nb];
    let (mut ld, mut od) = (vec![(0.0, 0.0); nb], vec![(0.0, 0.0); nb]);
    let (mut lq, mut oq) = (Vec::new(), Vec::new());
    let bin = |d: f64| DISTANCE_BINS_KM.iter().rposition(|&e| d >= e).unwrap_or(0);
    for j in 0..nlat {
        let w = lat_of(j, nlat).to_radians().cos();
        for i in 0..nlon {
            let k = j * nlon + i;
            let x = h.data[k] as f64;
            if land[k] {
                let b = bin(d_to_sea[k]);
                lb[b].push((x, w));
                ld[b].0 += w * d_to_sea[k];
                ld[b].1 += w;
                lq.push((x, w));
            } else {
                let b = bin(d_to_land[k]);
                ob[b].push((x, w));
                od[b].0 += w * d_to_land[k];
                od[b].1 += w;
                oq.push((x, w));
            }
        }
    }
    let table = |bins: &mut Vec<Vec<(f64, f64)>>, dist: &[(f64, f64)]| {
        bins.iter_mut()
            .zip(dist)
            .filter(|(b, _)| !b.is_empty())
            .map(|(b, d)| (d.0 / d.1, weighted_median(b)))
            .collect::<Vec<_>>()
    };
    EarthTables {
        land_by_distance: table(&mut lb, &ld),
        ocean_by_distance: table(&mut ob, &od),
        land_quantiles: weighted_quantiles(&mut lq),
        ocean_quantiles: weighted_quantiles(&mut oq),
    }
}

// ------------------------------------------------------------------ Earth's tables

// Measured on ETOPO5 (NOAA NGDC 1988, `reference/derived/earth_heightmap.npy`, 2160 × 4320,
// area-weighted) by `paint_tests::earth_tables_match_etopo5` on 2026-12-18 and transcribed
// here. Distances \[km\] to the coast (`coast_distance`) are the area-weighted means of the bins of `DISTANCE_BINS_KM`; heights the
// area-weighted medians \[m\]. Today's ice sheets are part of the land (Antarctica, Greenland).

/// Median land height \[m\] against the distance to the sea \[km\] (no land lies farther than
/// about 2000 km from the sea on Earth; beyond the table the last value is kept).
pub const EARTH_LAND_BY_DISTANCE: [(f64, f64); 14] = [
    (4.6, 91.0),
    (17.7, 152.0),
    (37.2, 228.0),
    (62.0, 300.0),
    (87.5, 344.0),
    (124.6, 423.0),
    (174.6, 480.0),
    (248.6, 516.0),
    (348.6, 523.0),
    (448.8, 519.0),
    (617.6, 518.0),
    (868.2, 579.0),
    (1176.3, 609.0),
    (1614.2, 625.0),
];

/// Median sea depth \[m, negative\] against the distance to land \[km\]: shelf, slope, abyssal
/// plain, and shallower again far from land (the mid-ocean ridges).
pub const EARTH_OCEAN_BY_DISTANCE: [(f64, f64); 16] = [
    (4.7, -10.0),
    (17.9, -51.0),
    (37.6, -178.0),
    (62.2, -425.0),
    (87.6, -985.0),
    (124.7, -1812.0),
    (174.6, -2540.0),
    (248.6, -3197.0),
    (349.1, -3719.0),
    (449.2, -4066.0),
    (623.3, -4420.0),
    (872.0, -4611.0),
    (1237.2, -4612.0),
    (1731.6, -4541.0),
    (2375.8, -4199.0),
    (3267.2, -3642.0),
];

/// Area-weighted quantiles of the land heights \[m\] at 0, 1, …, 100 %.
pub const EARTH_LAND_QUANTILES: [f64; 101] = [
    1.0, 15.0, 30.0, 30.0, 45.0, 61.0, 61.0, 61.0, 76.0, 91.0, 91.0, 91.0, 98.0, 107.0, 122.0,
    122.0, 123.0, 137.0, 150.0, 152.0, 152.0, 161.0, 172.0, 183.0, 190.0, 200.0, 213.0, 213.0,
    228.0, 242.0, 244.0, 254.0, 266.0, 274.0, 282.0, 291.0, 305.0, 305.0, 310.0, 325.0, 335.0,
    350.0, 366.0, 366.0, 381.0, 396.0, 411.0, 427.0, 435.0, 457.0, 457.0, 465.0, 488.0, 499.0,
    518.0, 533.0, 549.0, 564.0, 580.0, 610.0, 610.0, 640.0, 670.0, 686.0, 724.0, 762.0, 762.0,
    798.0, 838.0, 869.0, 914.0, 914.0, 960.0, 1003.0, 1037.0, 1067.0, 1113.0, 1158.0, 1204.0,
    1219.0, 1280.0, 1341.0, 1386.0, 1463.0, 1524.0, 1600.0, 1692.0, 1828.0, 1937.0, 2073.0, 2195.0,
    2347.0, 2530.0, 2711.0, 2835.0, 3048.0, 3231.0, 3475.0, 3886.0, 4725.0, 7833.0,
];

/// Area-weighted quantiles of the sea depths \[m\] at 0, 1, …, 100 % (deepest first).
pub const EARTH_OCEAN_QUANTILES: [f64; 101] = [
    -10376.0, -5989.0, -5835.0, -5726.0, -5647.0, -5600.0, -5562.0, -5501.0, -5456.0, -5405.0,
    -5378.0, -5318.0, -5273.0, -5223.0, -5198.0, -5167.0, -5118.0, -5081.0, -5047.0, -5021.0,
    -5006.0, -4999.0, -4989.0, -4966.0, -4918.0, -4869.0, -4821.0, -4798.0, -4759.0, -4710.0,
    -4674.0, -4635.0, -4609.0, -4598.0, -4579.0, -4547.0, -4516.0, -4500.0, -4483.0, -4452.0,
    -4419.0, -4397.0, -4365.0, -4317.0, -4280.0, -4240.0, -4206.0, -4187.0, -4145.0, -4100.0,
    -4061.0, -4030.0, -4009.0, -3999.0, -3990.0, -3970.0, -3931.0, -3881.0, -3825.0, -3794.0,
    -3744.0, -3692.0, -3640.0, -3606.0, -3586.0, -3542.0, -3502.0, -3469.0, -3408.0, -3366.0,
    -3291.0, -3211.0, -3156.0, -3069.0, -3017.0, -2996.0, -2956.0, -2842.0, -2732.0, -2600.0,
    -2496.0, -2340.0, -2134.0, -1998.0, -1808.0, -1572.0, -1357.0, -1034.0, -803.0, -551.0, -396.0,
    -249.0, -188.0, -120.0, -85.0, -57.0, -40.0, -22.0, -10.0, -2.0, 0.0,
];

/// Piecewise-linear interpolation in a (x, y) table, constant beyond its ends.
fn interp(t: &[(f64, f64)], x: f64) -> f64 {
    if x <= t[0].0 {
        return t[0].1;
    }
    for w in t.windows(2) {
        if x <= w[1].0 {
            let f = (x - w[0].0) / (w[1].0 - w[0].0);
            return w[0].1 + f * (w[1].1 - w[0].1);
        }
    }
    t[t.len() - 1].1
}

/// A quantile table (0..=100 %) at the fraction `q` in \[0, 1\].
fn quantile(t: &[f64; 101], q: f64) -> f64 {
    let x = (q.clamp(0.0, 1.0) * 100.0).min(100.0);
    let k = (x.floor() as usize).min(99);
    t[k] + (x - k as f64) * (t[k + 1] - t[k])
}

// ------------------------------------------------------------------ settings

/// How the image is read.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, Default)]
#[serde(rename_all = "lowercase")]
pub enum Mode {
    /// Land or sea only; the relief from the distance to the coast.
    #[default]
    Mask,
    /// Brightness orders the heights; Earth's hypsometry gives the values.
    Sketch,
}

fn default_threshold() -> f64 {
    0.5
}
fn default_resolution() -> f64 {
    0.25
}
/// Finest painted map: 2160 rows (1/12°, ETOPO5's pixel); the distance transform needs about
/// 40 bytes per pixel.
pub const MAX_ROWS: usize = 2160;
/// Default ridge crest above the plain: Earth's 95th percentile of land height (ETOPO5).
pub const DEFAULT_RIDGE_HEIGHT_M: f64 = 3048.0;
fn default_ridge_height() -> f64 {
    DEFAULT_RIDGE_HEIGHT_M
}
/// Default half-width of a ridge (the e-folding distance across the stroke) \[km\].
pub const DEFAULT_RIDGE_WIDTH_KM: f64 = 100.0;
fn default_ridge_width() -> f64 {
    DEFAULT_RIDGE_WIDTH_KM
}

/// The painted image: a PNG or TIFF, global equirectangular (width = 2 × height).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ImageSpec {
    pub file: PathBuf,
    #[serde(default)]
    pub mode: Mode,
    /// Land where the value, as a fraction of the image's range (min → 0, max → 1), lies above
    /// this (below it with `invert`).
    #[serde(default = "default_threshold")]
    pub threshold: f64,
    #[serde(default)]
    pub invert: bool,
    /// Longitude of the western edge of column 0 \[°\].
    #[serde(default)]
    pub lon0: f64,
    #[serde(default)]
    pub south_first: bool,
}

/// Ridge strokes drawn in an image (any 2:1 size): every non-black pixel is a stroke, its
/// brightness (as a fraction of the brightest) scaling the height.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct RidgeImage {
    pub file: PathBuf,
    #[serde(default = "default_ridge_height")]
    pub height_m: f64,
    #[serde(default = "default_ridge_width")]
    pub width_km: f64,
    #[serde(default)]
    pub lon0: f64,
    #[serde(default)]
    pub south_first: bool,
}

/// A ridge along a polyline of `[lon, lat]` points.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct RidgeLine {
    pub path: Vec<[f64; 2]>,
    #[serde(default = "default_ridge_height")]
    pub height_m: f64,
    #[serde(default = "default_ridge_width")]
    pub width_km: f64,
}

/// The settings of a painted world (`toyclim world paint --settings`; kept in `world.json`).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct PaintSettings {
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub description: Option<String>,
    pub image: ImageSpec,
    /// Pixel size of the fine map \[°\] (180 / resolution rows).
    #[serde(default = "default_resolution")]
    pub resolution_deg: f64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub ridges: Option<RidgeImage>,
    #[serde(default, rename = "ridge", skip_serializing_if = "Vec::is_empty")]
    pub ridge_lines: Vec<RidgeLine>,
}

// ------------------------------------------------------------------ images

/// An image read as one value per pixel (grey, or the mean of R, G, B), oriented to the
/// model's convention, with the FNV-1a hash of its bytes.
pub struct Plane {
    pub v: Vec<f64>,
    pub nlat: usize,
    pub nlon: usize,
    pub hash: u64,
}

/// Read a PNG or TIFF as a [`Plane`] (any colour type of PNG: the mean of R, G, B). A GeoTIFF is
/// placed by its own georeference (global latitude–longitude only, as in the import).
pub fn read_plane(path: &Path, lon0: f64, south_first: bool) -> Result<Plane, String> {
    let ctx = |e: String| format!("{}: {e}", path.display());
    let bytes = std::fs::read(path).map_err(|e| ctx(e.to_string()))?;
    let hash = import::fnv1a64(&bytes);
    let mut placed = None;
    let (v, h, w): (Vec<f32>, usize, usize) = if super::png::is_png(&bytes) {
        let img = super::png::decode(&bytes).map_err(ctx)?;
        let c = img.channels;
        let v = img
            .samples
            .chunks_exact(c)
            .map(|p| {
                if c >= 3 {
                    (p[0] as f32 + p[1] as f32 + p[2] as f32) / 3.0
                } else {
                    p[0] as f32
                }
            })
            .collect();
        (v, img.height, img.width)
    } else if super::tiff::is_tiff(&bytes) {
        let r = super::tiff::decode(&bytes).map_err(ctx)?;
        if r.geo.is_some() {
            // a GeoTIFF places itself (as in the import); settings that say otherwise are refused
            let pl = super::tiff::placement(&r).map_err(ctx)?;
            if (lon0 != 0.0 && lon0 != pl.lon0) || (south_first && !pl.south_first) {
                return Err(ctx(format!(
                    "the GeoTIFF places itself (lon0 {}°, south first {}); give no other lon0 or \
                     south_first",
                    pl.lon0, pl.south_first
                )));
            }
            placed = Some((pl.lon0, pl.south_first));
        }
        if let Some(k) = (0..r.data.len())
            .find(|&k| !r.data[k].is_finite() || r.nodata.is_some_and(|n| r.data[k] == n))
        {
            return Err(ctx(format!(
                "pixel ({}, {}) has no value ({}): a painting needs a value everywhere",
                k % r.width,
                k / r.width,
                r.data[k]
            )));
        }
        (
            r.data.iter().map(|&x| x as f32).collect(),
            r.height,
            r.width,
        )
    } else {
        return Err(ctx("a painted image must be a PNG or a TIFF".into()));
    };
    if w != 2 * h || h < 2 {
        return Err(ctx(format!(
            "{w} × {h} pixels: a global equirectangular image is twice as wide as it is high"
        )));
    }
    let o = import::orient(
        Heightmap {
            data: v,
            nlat: h,
            nlon: w,
        },
        {
            let (lon0, south_first) = placed.unwrap_or((lon0, south_first));
            Layout { south_first, lon0 }
        },
    )
    .map_err(ctx)?;
    Ok(Plane {
        v: o.data.iter().map(|&x| x as f64).collect(),
        nlat: h,
        nlon: w,
        hash,
    })
}

/// The plane sampled at the centres of an `nlat` × 2·`nlat` grid (nearest pixel).
fn sample(p: &Plane, nlat: usize) -> Vec<f64> {
    let nlon = 2 * nlat;
    let mut out = Vec::with_capacity(nlat * nlon);
    for j in 0..nlat {
        let sj =
            (((j as f64 + 0.5) / nlat as f64 * p.nlat as f64).floor() as usize).min(p.nlat - 1);
        for i in 0..nlon {
            let si =
                (((i as f64 + 0.5) / nlon as f64 * p.nlon as f64).floor() as usize).min(p.nlon - 1);
            out.push(p.v[sj * p.nlon + si]);
        }
    }
    out
}

/// The plane on an `nlat` × 2·`nlat` grid keeping thin strokes: each grid pixel takes the largest
/// value of the image pixels whose centres fall in it, or, where none does (a finer grid than the
/// image), the nearest pixel's.
fn sample_max(p: &Plane, nlat: usize) -> Vec<f64> {
    let nlon = 2 * nlat;
    let mut out = sample(p, nlat);
    let mut seen = vec![false; nlat * nlon];
    for sj in 0..p.nlat {
        let j = (((sj as f64 + 0.5) / p.nlat as f64 * nlat as f64).floor() as usize).min(nlat - 1);
        for si in 0..p.nlon {
            let i =
                (((si as f64 + 0.5) / p.nlon as f64 * nlon as f64).floor() as usize).min(nlon - 1);
            let k = j * nlon + i;
            let x = p.v[sj * p.nlon + si];
            if !seen[k] || x > out[k] {
                out[k] = x;
                seen[k] = true;
            }
        }
    }
    out
}

/// Land or sea of an image's values by the threshold (a fraction of the value range).
fn classify(v: &[f64], threshold: f64, invert: bool, lo: f64, hi: f64) -> Vec<bool> {
    let span = if hi > lo { hi - lo } else { 1.0 };
    v.iter()
        .map(|&x| {
            let f = (x - lo) / span;
            if invert {
                f < threshold
            } else {
                f > threshold
            }
        })
        .collect()
}

// ------------------------------------------------------------------ the relief

/// What the painting came to (recorded in `world.json`).
#[derive(Debug, Clone, PartialEq, Serialize)]
pub struct PaintReport {
    pub nlat: usize,
    pub nlon: usize,
    pub image_shape: [usize; 2],
    /// Area-weighted land fraction of the image (at its own pixels) and of the world.
    pub land_image: f64,
    pub land_world: f64,
    /// Fine pixels whose land/sea differs from the image at the pixel centre (0 by
    /// construction: ridges only on land, land ≥ 1 m, sea ≤ −1 m).
    pub coast_mismatch: usize,
    /// Fine pixels raised by ridges.
    pub ridge_pixels: usize,
}

fn land_fraction(mask: &[bool], nlat: usize, nlon: usize) -> f64 {
    let (mut l, mut t) = (0.0, 0.0);
    for j in 0..nlat {
        let w = lat_of(j, nlat).to_radians().cos();
        l += w * mask[j * nlon..(j + 1) * nlon]
            .iter()
            .filter(|&&x| x)
            .count() as f64;
        t += w * nlon as f64;
    }
    l / t
}

/// Heights for `mask` from the distance to the coast (Earth's tables).
fn fill_mask(mask: &[bool], nlat: usize, nlon: usize) -> Vec<f32> {
    let sea: Vec<bool> = mask.iter().map(|&l| !l).collect();
    let d_sea = coast_distance(&sea, nlat, nlon);
    let d_land = coast_distance(mask, nlat, nlon);
    mask.iter()
        .enumerate()
        .map(|(k, &l)| {
            if l {
                interp(&EARTH_LAND_BY_DISTANCE, d_sea[k]).max(1.0) as f32
            } else {
                interp(&EARTH_OCEAN_BY_DISTANCE, d_land[k]).min(-1.0) as f32
            }
        })
        .collect()
}

/// Heights for a sketch: the area rank of each grey level inside land (and inside sea) mapped to
/// the same rank of Earth's hypsometry; equal grey levels get the same height (the middle rank
/// of their group).
fn fill_sketch(v: &[f64], mask: &[bool], nlat: usize, nlon: usize) -> Vec<f32> {
    let mut out = vec![0f32; v.len()];
    for land in [true, false] {
        let mut idx: Vec<usize> = (0..v.len()).filter(|&k| mask[k] == land).collect();
        idx.sort_by(|&a, &b| v[a].total_cmp(&v[b]).then(a.cmp(&b)));
        let w = |k: usize| lat_of(k / nlon, nlat).to_radians().cos();
        let total: f64 = idx.iter().map(|&k| w(k)).sum();
        let mut acc = 0.0;
        let mut g = 0;
        while g < idx.len() {
            let mut e = g;
            let mut wsum = 0.0;
            while e < idx.len() && v[idx[e]] == v[idx[g]] {
                wsum += w(idx[e]);
                e += 1;
            }
            let q = (acc + wsum / 2.0) / total;
            let h = if land {
                quantile(&EARTH_LAND_QUANTILES, q).max(1.0)
            } else {
                quantile(&EARTH_OCEAN_QUANTILES, q).min(-1.0)
            };
            for &k in &idx[g..e] {
                out[k] = h as f32;
            }
            acc += wsum;
            g = e;
        }
    }
    out
}

/// Stroke pixels of a polyline on the grid (points every quarter pixel along each segment, in
/// longitude and latitude, longitudes unwrapped about the segment's start).
fn rasterise(path: &[[f64; 2]], nlat: usize, nlon: usize) -> Vec<bool> {
    let mut m = vec![false; nlat * nlon];
    let step = 180.0 / nlat as f64 / 4.0;
    let mut mark = |lon: f64, lat: f64| {
        let j = (((90.0 - lat) / 180.0 * nlat as f64).floor() as isize).clamp(0, nlat as isize - 1);
        let i = ((lon.rem_euclid(360.0) / 360.0 * nlon as f64).floor() as isize)
            .rem_euclid(nlon as isize);
        m[j as usize * nlon + i as usize] = true;
    };
    if path.len() == 1 {
        mark(path[0][0], path[0][1]);
    }
    for w in path.windows(2) {
        let (a, b) = (w[0], w[1]);
        let bl = a[0] + (b[0] - a[0] + 180.0).rem_euclid(360.0) - 180.0;
        let n = (((bl - a[0]).abs().max((b[1] - a[1]).abs())) / step)
            .ceil()
            .max(1.0) as usize;
        for k in 0..=n {
            let f = k as f64 / n as f64;
            mark(a[0] + f * (bl - a[0]), a[1] + f * (b[1] - a[1]));
        }
    }
    m
}

/// Ridge heights from strokes (`strength` per stroke pixel, 0 = none): crest `height_m` ×
/// strength, Gaussian across the stroke with e-folding `width_km`.
fn ridge(strength: &[f64], nlat: usize, nlon: usize, height_m: f64, width_km: f64) -> Vec<f64> {
    let src: Vec<bool> = strength.iter().map(|&s| s > 0.0).collect();
    let (near, d) = nearest(&src, nlat, nlon);
    (0..strength.len())
        .map(|k| {
            if near[k] == usize::MAX {
                0.0
            } else {
                height_m * strength[near[k]] * (-(d[k] / width_km).powi(2)).exp()
            }
        })
        .collect()
}

/// Paint: the fine map and the report.
pub fn paint(s: &PaintSettings) -> Result<(Heightmap, PaintReport), String> {
    if !(s.resolution_deg > 0.0
        && (180.0 / s.resolution_deg - (180.0 / s.resolution_deg).round()).abs() < 1e-9)
    {
        return Err(format!(
            "resolution_deg {} does not divide 180°",
            s.resolution_deg
        ));
    }
    if !(0.0..1.0).contains(&s.image.threshold) {
        return Err(format!("threshold {} is not in [0, 1)", s.image.threshold));
    }
    let nlat = (180.0 / s.resolution_deg).round() as usize;
    let nlon = 2 * nlat;
    if !(2..=MAX_ROWS).contains(&nlat) {
        return Err(format!(
            "resolution_deg {} gives {nlat} rows: 2 to {MAX_ROWS} (1/12°, about 400 MB) are allowed",
            s.resolution_deg
        ));
    }

    let img = read_plane(&s.image.file, s.image.lon0, s.image.south_first)?;
    let (lo, hi) = img
        .v
        .iter()
        .fold((f64::INFINITY, f64::NEG_INFINITY), |(a, b), &x| {
            (a.min(x), b.max(x))
        });
    let image_mask = classify(&img.v, s.image.threshold, s.image.invert, lo, hi);
    let land_image = land_fraction(&image_mask, img.nlat, img.nlon);
    let v = sample(&img, nlat);
    let mask = classify(&v, s.image.threshold, s.image.invert, lo, hi);
    let mut h = match s.image.mode {
        Mode::Mask => fill_mask(&mask, nlat, nlon),
        Mode::Sketch => {
            // a darker sea is deeper, a brighter land higher (inverted with `invert`)
            let ordered: Vec<f64> = if s.image.invert {
                v.iter().map(|x| -x).collect()
            } else {
                v.clone()
            };
            fill_sketch(&ordered, &mask, nlat, nlon)
        }
    };
    // ridges: the largest contribution of the stroke sets, on land only; each set is folded in
    // as soon as it is made, so memory does not grow with the number of ridges
    let mut add = vec![0.0f64; nlat * nlon];
    let mut any = false;
    let mut fold = |set: Vec<f64>| {
        for (a, x) in add.iter_mut().zip(set) {
            *a = a.max(x);
        }
        any = true;
    };
    if let Some(r) = &s.ridges {
        check_ridge(r.height_m, r.width_km)?;
        let p = read_plane(&r.file, r.lon0, r.south_first)?;
        let rv = sample_max(&p, nlat);
        let max = rv.iter().copied().fold(0.0, f64::max);
        if max > 0.0 {
            let st: Vec<f64> = rv.iter().map(|&x| (x / max).max(0.0)).collect();
            fold(ridge(&st, nlat, nlon, r.height_m, r.width_km));
        }
    }
    for l in &s.ridge_lines {
        check_ridge(l.height_m, l.width_km)?;
        if l.path.is_empty() {
            return Err("a ridge with an empty path".into());
        }
        let st: Vec<f64> = rasterise(&l.path, nlat, nlon)
            .iter()
            .map(|&b| if b { 1.0 } else { 0.0 })
            .collect();
        fold(ridge(&st, nlat, nlon, l.height_m, l.width_km));
    }
    // a ridge lifts the land to at least the plain (Earth's median height at that distance from
    // the sea) plus the ridge; it does not stack on a sketch's own highlands
    let mut ridge_pixels = 0;
    if any {
        let plain = match s.image.mode {
            Mode::Mask => h.clone(),
            Mode::Sketch => fill_mask(&mask, nlat, nlon),
        };
        for k in 0..h.len() {
            if mask[k] && add[k] >= 0.5 {
                let lifted = plain[k] as f64 + add[k];
                if lifted > h[k] as f64 {
                    h[k] = lifted as f32;
                    ridge_pixels += 1;
                }
            }
        }
    }
    let coast_mismatch = h
        .iter()
        .zip(&mask)
        .filter(|(x, m)| (**x > 0.0) != **m)
        .count();
    let land_world = land_fraction(&mask, nlat, nlon);
    Ok((
        Heightmap {
            data: h,
            nlat,
            nlon,
        },
        PaintReport {
            nlat,
            nlon,
            image_shape: [img.nlat, img.nlon],
            land_image,
            land_world,
            coast_mismatch,
            ridge_pixels,
        },
    ))
}

fn check_ridge(height_m: f64, width_km: f64) -> Result<(), String> {
    if !(height_m.is_finite() && height_m > 0.0 && height_m < 2.0e4) {
        return Err(format!("ridge height {height_m} m is not in (0, 20000)"));
    }
    if !(width_km.is_finite() && width_km > 0.0) {
        return Err(format!("ridge width {width_km} km is not positive"));
    }
    Ok(())
}

// ------------------------------------------------------------------ the world

/// What `paint_world` is asked to do.
#[derive(Debug, Clone)]
pub struct PaintRequest {
    pub name: String,
    pub settings: PaintSettings,
    pub template: PathBuf,
    pub worlds_dir: PathBuf,
    pub force: bool,
}

/// Paint a world and write `heightmap.npy`, `world.json` (mode "paint": the settings, the
/// images' hashes, the report) and the world TOML.
pub fn paint_world(req: &PaintRequest) -> Result<(crate::world::WorldFiles, PaintReport), String> {
    if req.name.is_empty()
        || !req
            .name
            .chars()
            .all(|c| c.is_ascii_alphanumeric() || c == '_' || c == '-')
    {
        return Err(format!(
            "world name {:?}: letters, digits, '_' and '-' only",
            req.name
        ));
    }
    let dir = req.worlds_dir.join(&req.name);
    if dir.exists() && !req.force {
        return Err(format!(
            "{} exists (use --force to replace it)",
            dir.display()
        ));
    }
    let (h, report) = paint(&req.settings)?;
    let hash = |p: &Path| -> Result<String, String> {
        let b = std::fs::read(p).map_err(|e| format!("{}: {e}", p.display()))?;
        Ok(format!("{:016x}", import::fnv1a64(&b)))
    };
    let mut hashes = serde_json::Map::new();
    hashes.insert("image".into(), hash(&req.settings.image.file)?.into());
    if let Some(r) = &req.settings.ridges {
        hashes.insert("ridges".into(), hash(&r.file)?.into());
    }
    let template = std::fs::read_to_string(&req.template)
        .map_err(|e| format!("{}: {e}", req.template.display()))?;
    let files = crate::world::WorldFiles {
        heightmap: dir.join("heightmap.npy"),
        json: dir.join("world.json"),
        case: dir.join(format!("{}.toml", req.name)),
        dir,
    };
    let case = super::relabel_case(
        &crate::world::world_case(&template, &req.name, &files.heightmap)?,
        "`toyclim world paint` (painted world)",
        req.settings
            .description
            .as_deref()
            .unwrap_or("painted world"),
    )?;
    std::fs::create_dir_all(&files.dir).map_err(|e| format!("{}: {e}", files.dir.display()))?;
    // a world made again must not keep the old world's history
    crate::history::remove(&files.dir)?;
    crate::fine::remove(&files.dir)?;
    toyclim_core::io::npy::write(&files.heightmap, &h.data, &[h.nlat, h.nlon])
        .map_err(|e| format!("{}: {e}", files.heightmap.display()))?;
    let json = serde_json::json!({
        "name": req.name,
        "mode": "paint",
        "description": req.settings.description,
        "generator": "toyclim-terrain",
        "generator_version": crate::world::GENERATOR_VERSION,
        "settings": req.settings,
        "fnv1a64": hashes,
        "report": report,
        "template": req.template.display().to_string(),
        "shape": [h.nlat, h.nlon],
        "hypsometry": import::hypsometry(&h),
        "remake": format!("toyclim world paint --remake {}", files.json.display()),
    });
    std::fs::write(
        &files.json,
        serde_json::to_string_pretty(&json).map_err(|e| e.to_string())? + "\n",
    )
    .map_err(|e| e.to_string())?;
    std::fs::write(&files.case, case).map_err(|e| e.to_string())?;
    Ok((files, report))
}

/// The request recorded in a painted world's `world.json`, to make it again; the images'
/// hashes must still match.
pub fn remake_request(
    world_json: &Path,
    worlds_dir: Option<PathBuf>,
) -> Result<PaintRequest, String> {
    let j: serde_json::Value = serde_json::from_str(
        &std::fs::read_to_string(world_json)
            .map_err(|e| format!("{}: {e}", world_json.display()))?,
    )
    .map_err(|e| format!("{}: {e}", world_json.display()))?;
    if j["mode"] != "paint" {
        return Err(format!(
            "{}: not a painted world (mode {})",
            world_json.display(),
            j["mode"]
        ));
    }
    let settings: PaintSettings =
        serde_json::from_value(j["settings"].clone()).map_err(|e| format!("settings: {e}"))?;
    let mut files = vec![("image", settings.image.file.clone())];
    if let Some(r) = &settings.ridges {
        files.push(("ridges", r.file.clone()));
    }
    for (what, f) in files {
        let b = std::fs::read(&f).map_err(|e| format!("{}: {e}", f.display()))?;
        let got = format!("{:016x}", import::fnv1a64(&b));
        let want = j["fnv1a64"][what].as_str().unwrap_or_default();
        if got != want {
            return Err(format!(
                "the {what} {} changed (hash {got}, recorded {want})",
                f.display()
            ));
        }
    }
    Ok(PaintRequest {
        name: j["name"].as_str().ok_or("world.json: no name")?.into(),
        settings,
        template: PathBuf::from(j["template"].as_str().ok_or("world.json: no template")?),
        worlds_dir: worlds_dir.map_or_else(|| super::worlds_dir_of(world_json), Ok)?,
        force: true,
    })
}
