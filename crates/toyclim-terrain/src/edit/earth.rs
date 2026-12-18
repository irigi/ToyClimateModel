//! G3b, alternative Earths (SPEC.md P10 modes; `docs/plans/explorer-worlds-vegetation.md` §3.2):
//! a base heightmap (ETOPO5 by default, or a user-supplied palaeogeography in any import format)
//! and an ordered list of edits:
//!
//! - **sea level**: the sea stands `shift_m` higher (negative: lower), h' = h − shift;
//! - **scale a range** in a region: land above a base level is scaled, h' = b + f·(h − b), with
//!   the change faded out over `taper_deg` outside the region (f = 0 removes the range);
//! - **strait**: open (a channel of `width_km` along a path, or a region, lowered to
//!   −`depth_m`) or close (the ocean in a region raised to `height_m`);
//! - **move** a continent: the pixels of a region above `shelf_m` turned rigidly about an Euler
//!   pole (or so that their centroid goes to a point); nearest-pixel sampling, so heights are
//!   carried unchanged; the uncovered part of the old place becomes sea floor at
//!   −`gap_depth_m`.
//!
//! Everything works on the fine map (row 0 north, column 0 at 0° E, pixel centres at
//! lat = 90 − (j + ½)·Δ, lon = (i + ½)·Δ), one pixel at a time in a fixed order: the same
//! inputs give the same world bit for bit. With no edits the base is returned unchanged
//! (acceptance row 6). Regions and paths are lon/lat polygons in degrees; a few presets are
//! drawn here by hand from the ETOPO5 map (not from a dataset) and checked by the figure of the
//! progress entry.

use crate::import::{self, Format, Heightmap, Layout, Vertical};
use serde::{Deserialize, Serialize};
use std::path::{Path, PathBuf};

/// Earth's radius for distances on the map \[km\].
const R_KM: f64 = 6371.0;

/// A region: a preset name, a box `[lon_west, lon_east, lat_south, lat_north]` (eastward from
/// west) or a polygon of `[lon, lat]` vertices (degrees; longitudes are unwrapped about the first
/// vertex, so a region may cross 180°, but it must span less than 180° of longitude).
#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Region {
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub preset: Option<String>,
    #[serde(default, rename = "box", skip_serializing_if = "Option::is_none")]
    pub bbox: Option<[f64; 4]>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub polygon: Option<Vec<[f64; 2]>>,
}

/// Preset regions and paths, drawn by hand on the ETOPO5 map (degrees, `[lon, lat]`).
pub fn preset(name: &str) -> Option<Vec<[f64; 2]>> {
    Some(match name {
        // the Himalaya, the Karakoram and the Tibetan plateau with the Qilian Shan, inside the
        // Indus–Ganges–Brahmaputra plains, the Tarim and Qaidam rims and the Sichuan basin
        "himalaya_tibet" => vec![
            [72.0, 34.5],
            [74.5, 37.0],
            [78.0, 36.6],
            [82.0, 36.3],
            [87.0, 37.0],
            [91.0, 38.2],
            [95.0, 39.0],
            [100.0, 38.8],
            [103.5, 36.5],
            [104.0, 33.0],
            [102.5, 29.5],
            [100.5, 26.0],
            [97.5, 27.0],
            [95.0, 28.0],
            [91.5, 27.0],
            [88.0, 26.6],
            [84.0, 27.6],
            [80.5, 28.8],
            [77.5, 30.5],
            [75.0, 32.0],
            [72.5, 33.0],
        ],
        // a path across the Isthmus of Panama, Caribbean to Pacific, along the canal
        "panama" => vec![[-79.95, 9.75], [-79.75, 9.2], [-79.5, 8.6]],
        // Drake Passage between Cape Horn and the Antarctic Peninsula
        "drake" => vec![
            [-70.0, -55.0],
            [-63.0, -54.0],
            [-56.0, -62.5],
            [-58.0, -64.0],
            [-66.0, -63.5],
            [-70.0, -56.5],
        ],
        _ => return None,
    })
}

/// Names of the presets (for messages).
pub const PRESETS: [&str; 3] = ["himalaya_tibet", "panama", "drake"];

impl Region {
    /// The region as a polygon of `[lon, lat]` vertices.
    pub fn polygon(&self) -> Result<Vec<[f64; 2]>, String> {
        let n =
            self.preset.is_some() as u8 + self.bbox.is_some() as u8 + self.polygon.is_some() as u8;
        if n != 1 {
            return Err("a region needs exactly one of preset, box or polygon".into());
        }
        if let Some(p) = &self.preset {
            return preset(p)
                .ok_or_else(|| format!("unknown preset {p:?} (presets: {})", PRESETS.join(", ")));
        }
        if let Some([w, e, s, n]) = self.bbox {
            if !(s < n && (-90.0..=90.0).contains(&s) && (-90.0..=90.0).contains(&n)) {
                return Err(format!(
                    "box latitudes {s}..{n} are not south < north in [-90, 90]"
                ));
            }
            let width = (e - w).rem_euclid(360.0);
            if width == 0.0 || width >= 180.0 {
                return Err(format!(
                    "box {w}..{e}: spans {width}° of longitude; a region must span more than 0° \
                     and less than 180° (split a wider one into two edits)"
                ));
            }
            return Ok(vec![[w, s], [w + width, s], [w + width, n], [w, n]]);
        }
        let p = self.polygon.clone().unwrap();
        if p.len() < 3 {
            return Err("a polygon needs at least 3 vertices".into());
        }
        // longitudes unwrapped vertex by vertex: the span must stay below 180°
        let mut x = p[0][0];
        let (mut lo, mut hi) = (x, x);
        for v in &p[1..] {
            x = unwrap(v[0], x);
            lo = lo.min(x);
            hi = hi.max(x);
        }
        if hi - lo >= 180.0 {
            return Err(format!(
                "polygon spans {}° of longitude: a region must span less than 180° (split it)",
                hi - lo
            ));
        }
        Ok(p)
    }

    /// Parse the command-line form: a preset name or `box:W,E,S,N`.
    pub fn parse(s: &str) -> Result<Self, String> {
        if let Some(b) = s.strip_prefix("box:") {
            let v: Vec<f64> = b
                .split(',')
                .map(|x| {
                    x.trim()
                        .parse::<f64>()
                        .map_err(|_| format!("box {b:?}: W,E,S,N in degrees"))
                })
                .collect::<Result<_, _>>()?;
            if v.len() != 4 {
                return Err(format!("box {b:?}: W,E,S,N in degrees"));
            }
            return Ok(Region {
                bbox: Some([v[0], v[1], v[2], v[3]]),
                ..Default::default()
            });
        }
        let r = Region {
            preset: Some(s.into()),
            ..Default::default()
        };
        r.polygon()?;
        Ok(r)
    }
}

fn default_taper() -> f64 {
    2.0
}
fn default_open_depth() -> f64 {
    1000.0
}
fn default_close_height() -> f64 {
    200.0
}
fn default_width() -> f64 {
    300.0
}
fn default_shelf() -> f64 {
    -1000.0
}
fn default_gap() -> f64 {
    import::EARTH_MEAN_OCEAN_DEPTH_M
}

/// Open or close.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum StraitAction {
    Open,
    Close,
}

/// One edit (TOML: `[[edit]]` with `kind = "sea_level" | "scale_range" | "strait" | "move"`).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
pub enum Edit {
    /// The sea stands `shift_m` higher than in the base (−120: an ice-age coast).
    SeaLevel { shift_m: f64 },
    /// Scale the land above `base_m` in a region by `factor` (0 removes the range). `base_m`
    /// absent: the area-weighted median of the land heights in the band of `taper_deg` around
    /// the region (at least 1 m, so that land stays land).
    ScaleRange {
        region: Region,
        factor: f64,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        base_m: Option<f64>,
        #[serde(default = "default_taper")]
        taper_deg: f64,
    },
    /// Open: every pixel in the region, or within `width_km / 2` of the path, lowered to at
    /// most −`depth_m`. Close: every ocean pixel (≤ 0 m) in the region raised to `height_m`.
    Strait {
        action: StraitAction,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        region: Option<Region>,
        /// A path of `[lon, lat]` points, or a preset path name (`panama`).
        #[serde(default, skip_serializing_if = "Option::is_none")]
        path: Option<PathSpec>,
        #[serde(default = "default_width")]
        width_km: f64,
        #[serde(default = "default_open_depth")]
        depth_m: f64,
        #[serde(default = "default_close_height")]
        height_m: f64,
    },
    /// Turn the pixels of `region` above `shelf_m` about the Euler pole `pole` = `[lon, lat]`
    /// by `angle_deg` (anticlockwise seen from above the pole), or so that their area-weighted
    /// centroid goes to `to` = `[lon, lat]` along a great circle. The uncovered part of the old
    /// place becomes sea floor at −`gap_depth_m`.
    Move {
        region: Region,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        pole: Option<[f64; 2]>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        angle_deg: Option<f64>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        to: Option<[f64; 2]>,
        #[serde(default = "default_shelf")]
        shelf_m: f64,
        #[serde(default = "default_gap")]
        gap_depth_m: f64,
    },
}

/// A path: points or a preset name.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(untagged)]
pub enum PathSpec {
    Preset(String),
    Points(Vec<[f64; 2]>),
}

impl PathSpec {
    fn points(&self) -> Result<Vec<[f64; 2]>, String> {
        match self {
            PathSpec::Preset(p) => preset(p)
                .ok_or_else(|| format!("unknown preset {p:?} (presets: {})", PRESETS.join(", "))),
            PathSpec::Points(v) if !v.is_empty() => Ok(v.clone()),
            PathSpec::Points(_) => Err("an empty path".into()),
        }
    }
}

/// The base map: a heightmap file read through the import (any format and vertical setting).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Base {
    #[serde(default = "default_base_file")]
    pub file: PathBuf,
    #[serde(default = "default_format")]
    pub format: String,
    #[serde(default)]
    pub south_first: bool,
    #[serde(default)]
    pub lon0: f64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub vscale: Option<f64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub sea_level: Option<f64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub land_fraction: Option<f64>,
}

/// ETOPO5 as the model's Earth heightmap (`tools/fetch_reference.py`).
pub const ETOPO5_HEIGHTMAP: &str = "reference/derived/earth_heightmap.npy";

fn default_base_file() -> PathBuf {
    PathBuf::from(ETOPO5_HEIGHTMAP)
}
fn default_format() -> String {
    "auto".into()
}

impl Default for Base {
    fn default() -> Self {
        Base {
            file: default_base_file(),
            format: default_format(),
            south_first: false,
            lon0: 0.0,
            vscale: None,
            sea_level: None,
            land_fraction: None,
        }
    }
}

/// The settings of an alternative Earth (TOML file of `toyclim world earth --settings`; kept in
/// `world.json` as `settings`).
#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct EarthSettings {
    /// What the world is (written to `world.json` as `description`).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub description: Option<String>,
    #[serde(default)]
    pub base: Base,
    #[serde(default, rename = "edit")]
    pub edits: Vec<Edit>,
}

/// What an edit did (recorded in `world.json`).
#[derive(Debug, Clone, PartialEq, Serialize)]
pub struct EditReport {
    pub kind: String,
    /// Pixels whose height changed.
    pub pixels_changed: usize,
    /// Area-weighted land fraction before and after.
    pub land_before: f64,
    pub land_after: f64,
    /// Settled values (e.g. the base level of a range, the rotation of a move).
    pub settled: serde_json::Value,
}

// ------------------------------------------------------------------ geometry

fn lat_of(j: usize, nlat: usize) -> f64 {
    90.0 - (j as f64 + 0.5) * 180.0 / nlat as f64
}

fn lon_of(i: usize, nlon: usize) -> f64 {
    (i as f64 + 0.5) * 360.0 / nlon as f64
}

fn weight(j: usize, nlat: usize) -> f64 {
    lat_of(j, nlat).to_radians().cos()
}

/// `lon` unwrapped to within 180° of `about`.
fn unwrap(lon: f64, about: f64) -> f64 {
    about + (lon - about + 180.0).rem_euclid(360.0) - 180.0
}

/// Point in polygon (ray casting in the lon/lat plane, longitudes unwrapped about the first
/// vertex).
fn inside(poly: &[[f64; 2]], lon: f64, lat: f64) -> bool {
    let a = poly[0][0];
    let x = unwrap(lon, a);
    let mut c = false;
    let n = poly.len();
    for k in 0..n {
        let (p, q) = (poly[k], poly[(k + 1) % n]);
        let (px, qx) = (unwrap(p[0], a), unwrap(q[0], a));
        if (p[1] > lat) != (q[1] > lat) {
            let xc = px + (lat - p[1]) / (q[1] - p[1]) * (qx - px);
            if x < xc {
                c = !c;
            }
        }
    }
    c
}

/// Distance \[km\] from (lon, lat) to the segment p–q on a local equirectangular plane (good for
/// the short distances of tapers and channels).
fn seg_dist_km(lon: f64, lat: f64, p: [f64; 2], q: [f64; 2]) -> f64 {
    let c = lat.to_radians().cos();
    let k = R_KM * std::f64::consts::PI / 180.0;
    // the segment's ends unwrapped together (q about p), then the pair about the point: ends
    // unwrapped one by one could fall on both sides of the point's antimeridian and span the map
    let p0 = unwrap(p[0], lon);
    let q0 = unwrap(q[0], p0);
    let (px, py) = ((p0 - lon) * c * k, (p[1] - lat) * k);
    let (qx, qy) = ((q0 - lon) * c * k, (q[1] - lat) * k);
    let (dx, dy) = (qx - px, qy - py);
    let l2 = dx * dx + dy * dy;
    let t = if l2 > 0.0 {
        (-(px * dx + py * dy) / l2).clamp(0.0, 1.0)
    } else {
        0.0
    };
    let (x, y) = (px + t * dx, py + t * dy);
    (x * x + y * y).sqrt()
}

/// Distance \[km\] from a point to a polygon's boundary.
fn boundary_km(poly: &[[f64; 2]], lon: f64, lat: f64) -> f64 {
    let n = poly.len();
    (0..n)
        .map(|k| seg_dist_km(lon, lat, poly[k], poly[(k + 1) % n]))
        .fold(f64::INFINITY, f64::min)
}

/// Distance \[km\] from a point to a polyline.
fn path_km(path: &[[f64; 2]], lon: f64, lat: f64) -> f64 {
    if path.len() == 1 {
        return seg_dist_km(lon, lat, path[0], path[0]);
    }
    path.windows(2)
        .map(|w| seg_dist_km(lon, lat, w[0], w[1]))
        .fold(f64::INFINITY, f64::min)
}

/// Latitude band \[°\] that can hold a polygon widened by `pad_deg`.
fn lat_band(poly: &[[f64; 2]], pad_deg: f64) -> (f64, f64) {
    let lo = poly.iter().map(|p| p[1]).fold(f64::INFINITY, f64::min) - pad_deg;
    let hi = poly.iter().map(|p| p[1]).fold(f64::NEG_INFINITY, f64::max) + pad_deg;
    (lo, hi)
}

fn land_fraction(h: &Heightmap) -> f64 {
    let (mut l, mut t) = (0.0, 0.0);
    for j in 0..h.nlat {
        let w = weight(j, h.nlat);
        l += w * h.data[j * h.nlon..(j + 1) * h.nlon]
            .iter()
            .filter(|&&x| x > 0.0)
            .count() as f64;
        t += w * h.nlon as f64;
    }
    l / t
}

fn unit(lon: f64, lat: f64) -> [f64; 3] {
    let (lo, la) = (lon.to_radians(), lat.to_radians());
    [la.cos() * lo.cos(), la.cos() * lo.sin(), la.sin()]
}

fn lonlat(v: [f64; 3]) -> (f64, f64) {
    let lat = v[2].clamp(-1.0, 1.0).asin().to_degrees();
    let lon = v[1].atan2(v[0]).to_degrees().rem_euclid(360.0);
    (lon, lat)
}

/// Rotation matrix about unit axis `k` by `a` radians (Rodrigues).
fn rotation(k: [f64; 3], a: f64) -> [[f64; 3]; 3] {
    let (s, c) = a.sin_cos();
    let t = 1.0 - c;
    let [x, y, z] = k;
    [
        [t * x * x + c, t * x * y - s * z, t * x * z + s * y],
        [t * x * y + s * z, t * y * y + c, t * y * z - s * x],
        [t * x * z - s * y, t * y * z + s * x, t * z * z + c],
    ]
}

fn mul(m: &[[f64; 3]; 3], v: [f64; 3]) -> [f64; 3] {
    [
        m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
        m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
        m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2],
    ]
}

fn transpose(m: &[[f64; 3]; 3]) -> [[f64; 3]; 3] {
    [
        [m[0][0], m[1][0], m[2][0]],
        [m[0][1], m[1][1], m[2][1]],
        [m[0][2], m[1][2], m[2][2]],
    ]
}

/// The pixel holding (lon, lat).
fn pixel(lon: f64, lat: f64, nlat: usize, nlon: usize) -> (usize, usize) {
    let j = (((90.0 - lat) / 180.0 * nlat as f64).floor() as isize).clamp(0, nlat as isize - 1);
    let i =
        ((lon.rem_euclid(360.0) / 360.0 * nlon as f64).floor() as isize).rem_euclid(nlon as isize);
    (j as usize, i as usize)
}

// ------------------------------------------------------------------ edits

/// Apply the edits in order. Returns the new map and a report per edit.
pub fn apply(base: &Heightmap, edits: &[Edit]) -> Result<(Heightmap, Vec<EditReport>), String> {
    let mut h = base.clone();
    let mut reports = Vec::with_capacity(edits.len());
    for (k, e) in edits.iter().enumerate() {
        let before = land_fraction(&h);
        let old = h.data.clone();
        let settled =
            apply_one(&mut h, e).map_err(|m| format!("edit {} ({}): {m}", k + 1, kind(e)))?;
        let pixels_changed = old
            .iter()
            .zip(&h.data)
            .filter(|(a, b)| a.to_bits() != b.to_bits())
            .count();
        reports.push(EditReport {
            kind: kind(e).into(),
            pixels_changed,
            land_before: before,
            land_after: land_fraction(&h),
            settled,
        });
    }
    Ok((h, reports))
}

fn kind(e: &Edit) -> &'static str {
    match e {
        Edit::SeaLevel { .. } => "sea_level",
        Edit::ScaleRange { .. } => "scale_range",
        Edit::Strait { .. } => "strait",
        Edit::Move { .. } => "move",
    }
}

fn apply_one(h: &mut Heightmap, e: &Edit) -> Result<serde_json::Value, String> {
    let (nlat, nlon) = (h.nlat, h.nlon);
    match e {
        Edit::SeaLevel { shift_m } => {
            if !shift_m.is_finite() {
                return Err("shift_m is not finite".into());
            }
            if *shift_m != 0.0 {
                for x in &mut h.data {
                    *x = (*x as f64 - shift_m) as f32;
                }
            }
            Ok(serde_json::json!({ "shift_m": shift_m }))
        }
        Edit::ScaleRange {
            region,
            factor,
            base_m,
            taper_deg,
        } => {
            if !(factor.is_finite() && *factor >= 0.0) {
                return Err(format!("factor {factor} is not >= 0"));
            }
            if !(taper_deg.is_finite() && *taper_deg >= 0.0) {
                return Err(format!("taper_deg {taper_deg} is not >= 0"));
            }
            let poly = region.polygon()?;
            let taper_km = taper_deg * R_KM * std::f64::consts::PI / 180.0;
            let (lo, hi) = lat_band(&poly, taper_deg + 1.0);
            // per pixel: weight 1 inside, fading to 0 at taper_km outside; the rim (outside,
            // within the taper) gives the base level
            let mut wts: Vec<(usize, f64)> = Vec::new();
            let mut rim: Vec<(f32, f64)> = Vec::new();
            let mut inside_n = 0usize;
            for j in 0..nlat {
                let lat = lat_of(j, nlat);
                if lat < lo || lat > hi {
                    continue;
                }
                for i in 0..nlon {
                    let lon = lon_of(i, nlon);
                    let idx = j * nlon + i;
                    if inside(&poly, lon, lat) {
                        wts.push((idx, 1.0));
                        inside_n += 1;
                    } else if taper_km > 0.0 {
                        let d = boundary_km(&poly, lon, lat);
                        if d < taper_km {
                            wts.push((idx, 1.0 - d / taper_km));
                            if h.data[idx] > 0.0 {
                                rim.push((h.data[idx], weight(j, nlat)));
                            }
                        }
                    }
                }
            }
            if inside_n == 0 {
                return Err("the region holds no pixel centre".into());
            }
            let (b, from) = match base_m {
                Some(b) => (*b, "given"),
                None => {
                    rim.sort_by(|a, b| a.0.total_cmp(&b.0));
                    let total: f64 = rim.iter().map(|r| r.1).sum();
                    let mut acc = 0.0;
                    let mut med = 0.0f64;
                    for r in &rim {
                        acc += r.1;
                        med = r.0 as f64;
                        if acc >= total / 2.0 {
                            break;
                        }
                    }
                    (med.max(1.0), "median land height of the rim (at least 1 m)")
                }
            };
            for &(idx, w) in &wts {
                let x = h.data[idx] as f64;
                if x > b {
                    let scaled = b + factor * (x - b);
                    h.data[idx] = (x + w * (scaled - x)) as f32;
                }
            }
            Ok(serde_json::json!({
                "base_m": b, "base_from": from, "pixels_inside": inside_n,
                "pixels_in_taper": wts.len() - inside_n, "rim_land_pixels": rim.len(),
            }))
        }
        Edit::Strait {
            action,
            region,
            path,
            width_km,
            depth_m,
            height_m,
        } => {
            let poly = region.as_ref().map(|r| r.polygon()).transpose()?;
            let pts = path.as_ref().map(|p| p.points()).transpose()?;
            if poly.is_some() == pts.is_some() {
                return Err("a strait needs a region or a path (one of them)".into());
            }
            if *action == StraitAction::Close && pts.is_some() {
                return Err("closing needs a region (the ocean in it is raised)".into());
            }
            if !(width_km.is_finite() && *width_km > 0.0) {
                return Err(format!("width_km {width_km} is not positive"));
            }
            if !(depth_m.is_finite() && *depth_m > 0.0 && height_m.is_finite() && *height_m > 0.0) {
                return Err("depth_m and height_m must be positive".into());
            }
            let shape: Vec<[f64; 2]> = poly.clone().or(pts.clone()).unwrap();
            let pad = if pts.is_some() {
                width_km / 2.0 / 111.0 + 1.0
            } else {
                1.0
            };
            let (lo, hi) = lat_band(&shape, pad);
            let mut n_in = 0usize;
            for j in 0..nlat {
                let lat = lat_of(j, nlat);
                if lat < lo || lat > hi {
                    continue;
                }
                for i in 0..nlon {
                    let lon = lon_of(i, nlon);
                    let hit = match (&poly, &pts) {
                        (Some(p), _) => inside(p, lon, lat),
                        (_, Some(p)) => path_km(p, lon, lat) <= width_km / 2.0,
                        _ => false,
                    };
                    if !hit {
                        continue;
                    }
                    n_in += 1;
                    let x = &mut h.data[j * nlon + i];
                    match action {
                        StraitAction::Open => *x = x.min(-*depth_m as f32),
                        StraitAction::Close => {
                            if *x <= 0.0 {
                                *x = *height_m as f32;
                            }
                        }
                    }
                }
            }
            if n_in == 0 {
                return Err("the strait holds no pixel centre".into());
            }
            Ok(serde_json::json!({ "pixels_in_strait": n_in }))
        }
        Edit::Move {
            region,
            pole,
            angle_deg,
            to,
            shelf_m,
            gap_depth_m,
        } => {
            let poly = region.polygon()?;
            let (lo, hi) = lat_band(&poly, 1.0);
            let mut mask = vec![false; nlat * nlon];
            let mut c = [0.0f64; 3];
            let mut n = 0usize;
            for j in 0..nlat {
                let lat = lat_of(j, nlat);
                if lat < lo || lat > hi {
                    continue;
                }
                let w = weight(j, nlat);
                for i in 0..nlon {
                    let lon = lon_of(i, nlon);
                    let idx = j * nlon + i;
                    if h.data[idx] as f64 > *shelf_m && inside(&poly, lon, lat) {
                        mask[idx] = true;
                        n += 1;
                        let u = unit(lon, lat);
                        for d in 0..3 {
                            c[d] += w * u[d];
                        }
                    }
                }
            }
            if n == 0 {
                return Err(format!(
                    "no pixel of the region lies above shelf_m = {shelf_m}"
                ));
            }
            let norm = (c[0] * c[0] + c[1] * c[1] + c[2] * c[2]).sqrt();
            let c = [c[0] / norm, c[1] / norm, c[2] / norm];
            let (axis, angle) = match (pole, angle_deg, to) {
                (Some([plon, plat]), Some(a), None) => (unit(*plon, *plat), a.to_radians()),
                (None, None, Some([tlon, tlat])) => {
                    let t = unit(*tlon, *tlat);
                    let x = [
                        c[1] * t[2] - c[2] * t[1],
                        c[2] * t[0] - c[0] * t[2],
                        c[0] * t[1] - c[1] * t[0],
                    ];
                    let s = (x[0] * x[0] + x[1] * x[1] + x[2] * x[2]).sqrt();
                    let d = c[0] * t[0] + c[1] * t[1] + c[2] * t[2];
                    if s < 1e-12 {
                        return Err(
                            "the target is the centroid or its antipode: give pole and angle"
                                .into(),
                        );
                    }
                    ([x[0] / s, x[1] / s, x[2] / s], s.atan2(d))
                }
                _ => return Err("a move needs pole and angle_deg, or to (not both)".into()),
            };
            let rot = rotation(axis, angle);
            let inv = transpose(&rot);
            // destination pixels: their centre turned back lies in a masked pixel
            let mut moved: Vec<(usize, f32)> = Vec::new();
            for j in 0..nlat {
                let lat = lat_of(j, nlat);
                for i in 0..nlon {
                    let (slon, slat) = lonlat(mul(&inv, unit(lon_of(i, nlon), lat)));
                    let (sj, si) = pixel(slon, slat, nlat, nlon);
                    let s = sj * nlon + si;
                    if mask[s] {
                        moved.push((j * nlon + i, h.data[s]));
                    }
                }
            }
            for (idx, m) in mask.iter().enumerate() {
                if *m {
                    h.data[idx] = -*gap_depth_m as f32;
                }
            }
            for &(idx, v) in &moved {
                h.data[idx] = v;
            }
            let (clon, clat) = lonlat(c);
            let (nlon_c, nlat_c) = lonlat(mul(&rot, c));
            let (plon, plat) = lonlat(axis);
            Ok(serde_json::json!({
                "pixels_moved": n, "pixels_placed": moved.len(),
                "pole": [plon, plat], "angle_deg": angle.to_degrees(),
                "centroid_from": [clon, clat], "centroid_to": [nlon_c, nlat_c],
            }))
        }
    }
}

// ------------------------------------------------------------------ the world

/// What `earth_world` is asked to do.
#[derive(Debug, Clone)]
pub struct EarthRequest {
    pub name: String,
    pub settings: EarthSettings,
    /// Template case (schema 2, not a prescribed ocean).
    pub template: PathBuf,
    pub worlds_dir: PathBuf,
    pub force: bool,
}

/// Read the base map of the settings (through the import).
pub fn read_base(b: &Base) -> Result<import::Imported, String> {
    let format = Format::parse(&b.format)?;
    import::read_with(
        &b.file,
        format,
        Layout {
            south_first: b.south_first,
            lon0: b.lon0,
        },
        &Vertical {
            scale: b.vscale,
            sea_level: b.sea_level,
            land_fraction: b.land_fraction,
        },
    )
}

/// Make an alternative Earth: read the base, apply the edits, write `heightmap.npy`,
/// `world.json` (mode "earth": the settings, the base's hash, the reports) and the world TOML.
pub fn earth_world(
    req: &EarthRequest,
) -> Result<(crate::world::WorldFiles, Vec<EditReport>), String> {
    let dir = req.worlds_dir.join(&req.name);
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
    if dir.exists() && !req.force {
        return Err(format!(
            "{} exists (use --force to replace it)",
            dir.display()
        ));
    }
    let base = read_base(&req.settings.base)?;
    let (h, reports) = apply(&base.heightmap, &req.settings.edits)?;
    if let Some(x) = h
        .data
        .iter()
        .find(|x| !x.is_finite() || x.abs() > import::MAX_ABS_M)
    {
        return Err(format!("edited height {x} m is out of range"));
    }
    let template = std::fs::read_to_string(&req.template)
        .map_err(|e| format!("{}: {e}", req.template.display()))?;
    let files = crate::world::WorldFiles {
        heightmap: dir.join("heightmap.npy"),
        json: dir.join("world.json"),
        case: dir.join(format!("{}.toml", req.name)),
        dir,
    };
    let case = crate::world::world_case(&template, &req.name, &files.heightmap)?;
    let what = match &req.settings.description {
        Some(d) => format!("({})", d.replace('"', "'")),
        None => "(alternative Earth)".to_string(),
    };
    let case = case
        .replacen(
            "written by `toyclim world import`",
            "written by `toyclim world earth` (alternative Earth)",
            1,
        )
        .replacen("(imported heightmap)", &what, 1);
    std::fs::create_dir_all(&files.dir).map_err(|e| format!("{}: {e}", files.dir.display()))?;
    toyclim_core::io::npy::write(&files.heightmap, &h.data, &[h.nlat, h.nlon])
        .map_err(|e| format!("{}: {e}", files.heightmap.display()))?;
    let json = serde_json::json!({
        "name": req.name,
        "mode": "earth",
        "description": req.settings.description,
        "generator": "toyclim-terrain",
        "generator_version": crate::world::GENERATOR_VERSION,
        "settings": req.settings,
        "base": {
            "path": req.settings.base.file.display().to_string(),
            "format": base.format.name(),
            "fnv1a64": format!("{:016x}", base.hash),
            "vertical": base.vertical,
            "hypsometry": import::hypsometry(&base.heightmap),
        },
        "edits": reports,
        "template": req.template.display().to_string(),
        "shape": [h.nlat, h.nlon],
        "hypsometry": import::hypsometry(&h),
        "remake": format!("toyclim world earth --remake {}", files.json.display()),
    });
    std::fs::write(
        &files.json,
        serde_json::to_string_pretty(&json).map_err(|e| e.to_string())? + "\n",
    )
    .map_err(|e| e.to_string())?;
    std::fs::write(&files.case, case).map_err(|e| e.to_string())?;
    Ok((files, reports))
}

/// The request recorded in a world's `world.json` (mode "earth"), to make it again; the base's
/// hash must still match.
pub fn remake_request(
    world_json: &Path,
    worlds_dir: Option<PathBuf>,
) -> Result<EarthRequest, String> {
    let j: serde_json::Value = serde_json::from_str(
        &std::fs::read_to_string(world_json)
            .map_err(|e| format!("{}: {e}", world_json.display()))?,
    )
    .map_err(|e| format!("{}: {e}", world_json.display()))?;
    if j["mode"] != "earth" {
        return Err(format!(
            "{}: not an alternative Earth (mode {})",
            world_json.display(),
            j["mode"]
        ));
    }
    let settings: EarthSettings =
        serde_json::from_value(j["settings"].clone()).map_err(|e| format!("settings: {e}"))?;
    let want = j["base"]["fnv1a64"]
        .as_str()
        .unwrap_or_default()
        .to_string();
    let bytes = std::fs::read(&settings.base.file)
        .map_err(|e| format!("{}: {e}", settings.base.file.display()))?;
    let got = format!("{:016x}", import::fnv1a64(&bytes));
    if got != want {
        return Err(format!(
            "the base {} changed (hash {got}, recorded {want})",
            settings.base.file.display()
        ));
    }
    let dir = world_json.parent().ok_or("world.json has no folder")?;
    Ok(EarthRequest {
        name: j["name"].as_str().ok_or("world.json: no name")?.into(),
        settings,
        template: PathBuf::from(j["template"].as_str().ok_or("world.json: no template")?),
        worlds_dir: worlds_dir
            .unwrap_or_else(|| dir.parent().unwrap_or(Path::new(".")).to_path_buf()),
        force: true,
    })
}
