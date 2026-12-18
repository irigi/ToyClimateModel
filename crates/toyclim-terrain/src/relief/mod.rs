//! G2, the remap of a saved moment (SPEC.md P10; design `docs/plans/p10-g2-relief.md`): a moment of
//! the plate history, on the icosphere, becomes fine relief on an equirectangular grid (0.25° by
//! default).
//!
//! Built so far: **step a, the raster** ([`raster`]): the moment's elevation on the fine grid, smooth
//! and with the area mean of every icosphere cell kept (Tobler 1979, pycnophylactic interpolation).
//! Not yet: fractal detail, erosion and drainage, shelves and coasts, sub-grid statistics.
//!
//! Every loop that runs on several threads writes only its own rows and reads only the state
//! before the loop; sums run serially in pixel order. The result therefore does not depend on the
//! thread count.

pub mod raster;
#[cfg(test)]
mod raster_tests;

use crate::grid::Icosphere;
use crate::plates::{PlateMoment, Plates};
use std::f64::consts::PI;

/// A moment of a history on the icosphere: what G2 reads (from a [`Plates`] in memory, or from a
/// world's `moment.csv`).
#[derive(Debug, Clone, PartialEq)]
pub struct Moment {
    /// Icosphere level (10·4^level + 2 cells, in the grid's order).
    pub level: usize,
    /// Height above the moment's sea level \[m\].
    pub elevation: Vec<f64>,
    pub continental: Vec<bool>,
    /// Crust thickness \[m\].
    pub thickness: Vec<f64>,
    /// Age of the crust \[Myr\].
    pub age: Vec<f64>,
    /// Time since the last mountain building \[Myr\]; NaN where none.
    pub belt_since: Vec<f64>,
}

impl Moment {
    /// The present moment of a history.
    pub fn from_plates(h: &Plates, m: &PlateMoment) -> Self {
        Moment {
            level: h.grid.level,
            elevation: m.elevation.clone(),
            continental: m.continental.clone(),
            thickness: m.thickness.clone(),
            age: m.age.clone(),
            belt_since: m.belt.iter().map(|&b| h.time - b).collect(),
        }
    }

    /// Read a world's `moment.csv` (`Plates::moment_csv`): one row per icosphere cell, in the grid's
    /// order. The level follows from the number of rows; every row's position is checked against the
    /// grid's cell (to the CSV's 6 decimals).
    pub fn from_csv(text: &str) -> Result<Self, String> {
        let mut lines = text.lines();
        let head = lines.next().ok_or("moment.csv: empty")?;
        let col: Vec<&str> = head.split(',').collect();
        let find = |name: &str| {
            col.iter()
                .position(|&c| c == name)
                .ok_or(format!("moment.csv: no column {name}"))
        };
        let (ilat, ilon, icont, ithick, ielev, iage, ibelt) = (
            find("lat_deg")?,
            find("lon_deg")?,
            find("continental")?,
            find("thickness_m")?,
            find("elevation_m")?,
            find("age_myr")?,
            find("belt_myr")?,
        );
        let rows: Vec<Vec<&str>> = lines
            .filter(|l| !l.trim().is_empty())
            .map(|l| l.split(',').collect())
            .collect();
        let level = (0..=9)
            .find(|&l| 10 * 4usize.pow(l as u32) + 2 == rows.len())
            .ok_or(format!(
                "moment.csv: {} rows is no icosphere level",
                rows.len()
            ))?;
        let g = Icosphere::new(level);
        let num = |r: &[&str], i: usize| -> Result<f64, String> {
            r.get(i)
                .ok_or("moment.csv: short row".to_string())?
                .parse::<f64>()
                .map_err(|e| format!("moment.csv: {e}"))
        };
        let mut m = Moment {
            level,
            elevation: Vec::with_capacity(rows.len()),
            continental: Vec::with_capacity(rows.len()),
            thickness: Vec::with_capacity(rows.len()),
            age: Vec::with_capacity(rows.len()),
            belt_since: Vec::with_capacity(rows.len()),
        };
        for (k, r) in rows.iter().enumerate() {
            let (lat, lon) = (num(r, ilat)?.to_radians(), num(r, ilon)?.to_radians());
            let x = g.pos[k];
            let (glat, glon) = (x[2].clamp(-1.0, 1.0).asin(), x[1].atan2(x[0]));
            let dlon = (lon - glon + PI).rem_euclid(2.0 * PI) - PI;
            if (lat - glat).abs() > 1e-6 || (dlon * glat.cos()).abs() > 1e-6 {
                return Err(format!(
                    "moment.csv: row {k} is not cell {k} of level {level}"
                ));
            }
            m.elevation.push(num(r, ielev)?);
            m.continental.push(num(r, icont)? != 0.0);
            m.thickness.push(num(r, ithick)?);
            m.age.push(num(r, iage)?);
            let b = r.get(ibelt).copied().unwrap_or("");
            m.belt_since.push(if b.trim().is_empty() {
                f64::NAN
            } else {
                b.parse::<f64>().map_err(|e| format!("moment.csv: {e}"))?
            });
        }
        Ok(m)
    }
}

/// The fine equirectangular grid: `nlat` rows from the north, `2·nlat` columns from 0° E, pixel
/// centres at half steps (the import's and the model's heightmap convention).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct FineGrid {
    pub nlat: usize,
}

impl FineGrid {
    /// 0.25°: 720 × 1440.
    pub const DEFAULT: FineGrid = FineGrid { nlat: 720 };

    pub fn nlon(&self) -> usize {
        2 * self.nlat
    }
    pub fn len(&self) -> usize {
        self.nlat * self.nlon()
    }
    pub fn is_empty(&self) -> bool {
        self.nlat == 0
    }
    /// Spacing \[rad\], the same in latitude and longitude.
    pub fn step(&self) -> f64 {
        PI / self.nlat as f64
    }
    /// Latitude of the centre of row `i` \[rad\].
    pub fn lat(&self, i: usize) -> f64 {
        PI / 2.0 - (i as f64 + 0.5) * self.step()
    }
    /// Longitude of the centre of column `j` \[rad\].
    pub fn lon(&self, j: usize) -> f64 {
        (j as f64 + 0.5) * self.step()
    }
    /// Unit vector of the centre of pixel (`i`, `j`).
    pub fn pos(&self, i: usize, j: usize) -> [f64; 3] {
        let (lat, lon) = (self.lat(i), self.lon(j));
        [lat.cos() * lon.cos(), lat.cos() * lon.sin(), lat.sin()]
    }
    /// Exact area of a pixel of row `i` on the unit sphere \[sr\]: Δλ (sin φ_north − sin φ_south).
    pub fn row_area(&self, i: usize) -> f64 {
        let n = PI / 2.0 - i as f64 * self.step();
        let s = n - self.step();
        self.step() * (n.sin() - s.sin())
    }
}

/// `f(0..n)` on `threads` threads, results in order (rows of the fine grid are the unit of work).
pub(crate) fn par_rows<T: Send>(n: usize, threads: usize, f: impl Fn(usize) -> T + Sync) -> Vec<T> {
    if threads <= 1 || n < 2 {
        return (0..n).map(f).collect();
    }
    let chunk = n.div_ceil(threads);
    std::thread::scope(|s| {
        let hs: Vec<_> = (0..n)
            .step_by(chunk)
            .map(|lo| {
                let f = &f;
                s.spawn(move || (lo..(lo + chunk).min(n)).map(f).collect::<Vec<_>>())
            })
            .collect();
        hs.into_iter()
            .flat_map(|h| h.join().expect("relief thread"))
            .collect()
    })
}

/// Step a of the remap on a world folder: read `<dir>/moment.csv` (or `moment_<t>.csv` with
/// `moment`), rasterise it, and write `<dir>/relief/raster.npy` (float32, row 0 north, column 0 at
/// 0° E, metres above the moment's sea level) and `<dir>/relief/raster.json` (the report). The
/// world's heightmap is not touched: the remap replaces it only when all its steps are built.
pub fn remap_world(
    dir: &std::path::Path,
    moment: Option<&str>,
    fine: FineGrid,
    s: raster::RasterSettings,
    threads: usize,
) -> Result<raster::RasterReport, String> {
    let name = moment.map_or("moment.csv".to_string(), |t| format!("moment_{t}.csv"));
    let path = dir.join(&name);
    let text = std::fs::read_to_string(&path).map_err(|e| format!("{}: {e}", path.display()))?;
    let m = Moment::from_csv(&text)?;
    let t0 = std::time::Instant::now();
    let r = raster::rasterise(&m, fine, s, threads);
    let wall = t0.elapsed().as_secs_f64();
    let out = dir.join("relief");
    std::fs::create_dir_all(&out).map_err(|e| format!("{}: {e}", out.display()))?;
    let z: Vec<f32> = r.z.iter().map(|&v| v as f32).collect();
    toyclim_core::io::npy::write(&out.join("raster.npy"), &z, &[fine.nlat, fine.nlon()])
        .map_err(|e| e.to_string())?;
    let json = serde_json::json!({
        "step": "G2 a: raster (Tobler 1979), means of the icosphere cells kept",
        "moment": name,
        "level": m.level,
        "shape": [fine.nlat, fine.nlon()],
        "threads": threads,
        "wall_s": wall,
        "report": r.report,
    });
    std::fs::write(
        out.join("raster.json"),
        serde_json::to_string_pretty(&json).map_err(|e| e.to_string())? + "\n",
    )
    .map_err(|e| e.to_string())?;
    Ok(r.report)
}
