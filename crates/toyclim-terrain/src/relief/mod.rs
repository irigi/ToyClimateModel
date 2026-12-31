//! G2, the remap of a saved moment (SPEC.md P10; design `docs/plans/p10-g2-relief.md`): a moment of
//! the plate history, on the icosphere, becomes fine relief on an equirectangular grid (0.25° by
//! default).
//!
//! Built: **step a, the raster** ([`raster`]): the moment's elevation on the fine grid, smooth and with
//! the area mean of every icosphere cell kept (Tobler 1979, pycnophylactic interpolation); **coasts
//! finer than the cells** ([`coasts`]); **step b**, fractal detail ([`detail`]); **step c**, erosion and
//! drainage ([`erosion`]). Steps b and c keep the cell means of the relief the coasts step left. Not
//! yet: deposition, sub-grid statistics.
//!
//! Every loop that runs on several threads writes only its own rows and reads only the state
//! before the loop; sums run serially in pixel order. The result therefore does not depend on the
//! thread count.

pub mod areas;
#[cfg(test)]
mod areas_tests;
pub mod centres;
pub mod coasts;
#[cfg(test)]
mod coasts_tests;
pub mod detail;
#[cfg(test)]
mod detail_tests;
pub mod earth;
pub mod erosion;
#[cfg(test)]
mod erosion_tests;
pub mod means;
pub mod plains;
pub mod raster;
#[cfg(test)]
mod raster_tests;
pub mod totals;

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

/// The steps of the remap that are built.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Steps {
    /// a: the raster.
    A,
    /// a and b: the raster and the fractal detail.
    Ab,
    /// a, b and c: with erosion and drainage.
    Abc,
}

/// The name of a form from the cell centres for `remap.json`, and where its verdict stands (`docs/plans/p10-g2-relief.md`).
fn form_said(c: &centres::CentreSettings) -> &'static str {
    match (c.plains.is_some(), c.height.is_some(), c.below_tops) {
        (true, true, true) => "sections 8i and 8j together (question 435; not passed: section 8j)",
        (false, false, false) if !c.near_sea => {
            "round three (questions 413 to 416; not passed: section 8f)"
        }
        _ => "a trial from the cell centres (sections 8g to 8j; the settings say which)",
    }
}

/// The remap on a world folder: read `<dir>/moment.csv` (or `moment_<t>.csv` with `moment`), run the
/// steps, write `<dir>/relief/raster.npy`, `cell.npy` (the history's cell of each pixel) and, with step b, `<dir>/relief/detail.npy` (float32, row 0
/// north, column 0 at 0° E, metres above the moment's sea level), and `<dir>/relief/remap.json` (the
/// reports). The world's heightmap is not touched: the remap replaces it only when all its steps are
/// built. The detail's seed is the world's (`world.json` source.seed), else 0.
#[allow(clippy::too_many_arguments)]
pub fn remap_world(
    dir: &std::path::Path,
    moment: Option<&str>,
    fine: FineGrid,
    s: raster::RasterSettings,
    steps: Steps,
    coast: &coasts::CoastSettings,
    erosion: &erosion::ErosionSettings,
    threads: usize,
) -> Result<serde_json::Value, String> {
    if steps == Steps::Abc {
        erosion::check(erosion)?;
    }
    let name = moment.map_or("moment.csv".to_string(), |t| format!("moment_{t}.csv"));
    let path = dir.join(&name);
    let text = std::fs::read_to_string(&path).map_err(|e| format!("{}: {e}", path.display()))?;
    let m = Moment::from_csv(&text)?;
    if s.centres.is_some_and(|c| c.plains.is_some()) && m.level != plains::LEVEL {
        return Err(format!(
            "--plains: its law is measured on tiles of level {}, not {}",
            plains::LEVEL,
            m.level
        ));
    }
    if s.centres.is_some_and(|c| c.plains.is_some()) && fine != FineGrid::DEFAULT {
        return Err("--plains: its law is measured on the grid of 0.25 degrees (720 rows)".into());
    }
    if s.centres.is_some() && m.level == 0 {
        return Err("the form from the cell centres needs a level of 1 or more".into());
    }
    let seed = std::fs::read_to_string(dir.join("world.json"))
        .ok()
        .and_then(|t| serde_json::from_str::<serde_json::Value>(&t).ok())
        .and_then(|j| j["source"]["seed"].as_u64())
        .unwrap_or(0);
    let out = dir.join("relief");
    std::fs::create_dir_all(&out).map_err(|e| format!("{}: {e}", out.display()))?;
    let write = |file: &str, z: &[f64]| -> Result<(), String> {
        let z: Vec<f32> = z.iter().map(|&v| v as f32).collect();
        toyclim_core::io::npy::write(&out.join(file), &z, &[fine.nlat, fine.nlon()])
            .map_err(|e| e.to_string())
    };
    let t0 = std::time::Instant::now();
    let mut s = s;
    if let Some(c) = &mut s.centres {
        if coast.on {
            return Err(
                "the coasts step works on the raster that keeps the cell means, not on --centres"
                    .into(),
            );
        }
        c.seed = seed;
    }
    let mut r = raster::rasterise(&m, fine, s, threads);
    let wall_a = t0.elapsed().as_secs_f64();
    write("raster.npy", &r.z)?;
    // the history's cell of every pixel (exact in float32 below 2^24 cells): the test of the grid's
    // visibility (owner's ruling 1 of question 120, `tools/g2_grid_test.py`)
    let cells: Vec<f64> = r.cell.iter().map(|&c| c as f64).collect();
    write("cell.npy", &cells)?;
    let mut json = serde_json::json!({
        "moment": name,
        "level": m.level,
        "shape": [fine.nlat, fine.nlon()],
        "threads": threads,
        "a_raster": {"what": "raster (Tobler 1979), means of the icosphere cells kept, bounded",
                     "wall_s": wall_a, "report": r.report},
    });
    if let Some(c) = &r.centres {
        json["a_raster"]["what"] = format!(
            "{}: values at the cell centres, shifted, noise on the distances; the world's totals held, no means put back",
            form_said(&c.settings)
        )
        .into();
        json["a_raster"]["centres"] = serde_json::to_value(c).map_err(|e| e.to_string())?;
        json["a_raster"]["totals"] = serde_json::to_value(r.totals).map_err(|e| e.to_string())?;
        if let Some(b) = r.totals.and_then(|t| t.beside) {
            json["a_raster"]["volumes_form"] = if b.sea {
                "held below the highest and above the deepest tile beside (section 8j)"
            } else {
                "a world without sea: only the sum of the heights is held (section 8j)"
            }
            .into();
        }
        if let Some(t) = r.totals.and_then(|t| t.warning()) {
            json["a_raster"]["warning"] = t.into();
        }
        // the base before the totals, and the crust type
        write("base.npy", &r.free)?;
        let c: Vec<f64> = (r.continental.iter())
            .map(|&v| f64::from(u8::from(v)))
            .collect();
        write("continental.npy", &c)?;
        let k: Vec<f64> = r.shifted_cell.iter().map(|&c| c as f64).collect();
        write("shifted_cell.npy", &k)?;
    }
    if coast.on {
        let t = std::time::Instant::now();
        let rep = coasts::shift_coasts(&m, &mut r, coast, seed, threads);
        write("coast.npy", &r.z)?;
        let c: Vec<f64> = r
            .continental
            .iter()
            .map(|&v| f64::from(u8::from(v)))
            .collect();
        write("continental.npy", &c)?;
        json["a2_coasts"] = serde_json::json!({"what": "coasts finer than the cells: smooth crust type, fractal margin, relief displaced with it; continental area, solid and water volumes held",
            "seed": seed, "wall_s": t.elapsed().as_secs_f64(), "report": rep,
            "files": {"coast.npy": "m, the raster after the step", "continental.npy": "1 continental crust"}});
    }
    // what steps b and c keep: the cell means of the relief the coasts step left (the history's without it);
    // with the base from the cell centres the means of its areas instead (`Regions::held`)
    let held = Moment {
        elevation: if coast.on {
            means::Regions::new(&r, m.elevation.len()).means(&r.z)
        } else {
            m.elevation.clone()
        },
        ..m.clone()
    };
    if steps != Steps::A {
        let t1 = std::time::Instant::now();
        let mut ds = detail::DetailSettings {
            seed,
            beta_land: detail::BETA_LAND,
            beta_sea: detail::BETA_SEA,
            amplitude: match &s.centres {
                Some(c) => {
                    let mut a = detail::earth_amplitude().times(c.texture);
                    if c.near_sea {
                        a.near_sea = detail::NEAR_SEA.to_vec();
                    }
                    a
                }
                None => detail::earth_amplitude(),
            },
            first: if s.centres.is_some() { 1.0 } else { 2.0 },
            size: None,
            lows: None,
            lows_last: s.centres.is_some_and(|c| c.below_tops),
        };
        // the trial of section 8h: the size by place in place of the table; with the height that of section 8i
        let height = s.centres.and_then(|c| c.height);
        let sizes = (s.centres.and_then(|c| c.plains))
            .map(|seen| plains::sizes(&m, &r, seed, seen, height, threads));
        let sea = sizes.as_ref().and_then(|p| p.sea);
        if let Some(p) = sizes {
            write("wanted.npy", &p.wanted)?;
            write("rough_base.npy", &p.base)?;
            ds.size = Some(p.texture);
            ds.lows = height.filter(|_| p.sea == Some(true)).map(|h| h.lows);
        }
        let (mut z, rep) = detail::add_detail(&held, &r, &ds, threads);
        // the world's totals again after the step. The erosion holds the means this leaves, not the base's: it moves
        // land only, and a sliver of land would have to make up for the sea of its whole area
        let mut totals = r.totals.map(|t| t.wanted);
        let b_volumes = totals.map(|t| t.hold(&mut z, fine));
        // without sea no ground may lie below the level the heights count from, where readers and the erosion see sea
        let mut raised = totals.as_mut().and_then(|t| t.raise_dry(&mut z));
        let b_means_moved = r.areas.as_mut().map(|a| a.take(&z, fine));
        write("detail.npy", &z)?;
        let wall_b = t1.elapsed().as_secs_f64();
        if steps == Steps::Abc {
            let t2 = std::time::Instant::now();
            let (reg, target) = means::Regions::held(&r, &held);
            let mut e = erosion::erode(&z, fine, &reg, target, erosion, None);
            let c_volumes = totals.map(|t| t.hold_eroded(&mut e, fine, erosion.radius));
            if let Some(up) = totals.as_mut().and_then(|t| t.raise_dry(&mut e.z)) {
                raised = Some(raised.unwrap_or(0.0) + up);
            }
            write("relief.npy", &e.z)?;
            let km2: Vec<f64> = e.drainage.area.iter().map(|a| a * 1e-6).collect();
            write("area.npy", &km2)?;
            write("lakes.npy", &e.lakes)?;
            write(
                "basin.npy",
                &e.basin.iter().map(|&b| b as f64).collect::<Vec<_>>(),
            )?;
            write(
                "flowlen.npy",
                &e.flow_length.iter().map(|l| l * 1e-3).collect::<Vec<_>>(),
            )?;
            write(
                "ocean.npy",
                &e.ocean
                    .iter()
                    .map(|&o| f64::from(u8::from(o)))
                    .collect::<Vec<_>>(),
            )?;
            write("rslope.npy", &e.slope)?;
            write(
                "mouth.npy",
                &e.mouth
                    .iter()
                    .map(|&o| f64::from(u8::from(o)))
                    .collect::<Vec<_>>(),
            )?;
            json["c_erosion"] = serde_json::json!({"what": "stream power (Braun & Willett 2013), diffusion, Priority-Flood+eps; cell means kept on land",
                "wall_s": t2.elapsed().as_secs_f64(), "report": e.report,
                "files": {"relief.npy": "m", "area.npy": "drainage area km2", "lakes.npy": "lake depth m",
                          "basin.npy": "outlet pixel index", "flowlen.npy": "longest flow path upstream km", "ocean.npy": "1 ocean", "rslope.npy": "slope to receiver m/m", "mouth.npy": "1 at a land pixel draining into an outlet"}});
            if let Some(v) = c_volumes {
                json["c_erosion"]["volumes"] =
                    serde_json::to_value(v).map_err(|e| e.to_string())?;
            }
        }
        // the relief inside the cells that step b made, in the table's form (compare Earth's)
        let amp = earth::measure_amplitude(&z, &r, 500.0);
        let rows = |t: &[(f64, f64, f64)]| -> Vec<[f64; 3]> {
            t.iter().map(|&(a, b, c)| [a, b, c]).collect()
        };
        json["b_detail"] = serde_json::json!({"what": "fractal detail, Earth's slope and amplitude",
            "seed": seed, "wall_s": wall_b, "report": rep,
            "rms_inside_cells": {"columns": ["raster_m", "rms_m", "area_share"],
                "continental": rows(&amp.continental), "oceanic": rows(&amp.oceanic)}});
        if ds.size.is_some() {
            json["b_detail"]["plains"] = serde_json::json!({"what": "trial (section 8h): size of the texture by place, in place of the table by height",
                "continental": plains::CONTINENTAL, "oceanic": plains::OCEANIC, "seen": s.centres.and_then(|c| c.plains), "radius_rad": plains::RADIUS,
                "form": match sea {
                    None => "relief only (section 8h)",
                    Some(true) => "relief and height above the world's sea level, lows held up (section 8i)",
                    Some(false) => "without height: the world has no sea (section 8i, known limit)",
                },
                "files": {"wanted.npy": "roughness wanted m", "rough_base.npy": "roughness of the base m"}});
            if let Some(h) = height {
                json["b_detail"]["plains"]["height"] =
                    serde_json::to_value(h).map_err(|e| e.to_string())?;
                json["b_detail"]["plains"]["continental"] =
                    serde_json::to_value(h.law).map_err(|e| e.to_string())?;
            }
        }
        if let Some(v) = b_volumes {
            json["b_detail"]["volumes"] = serde_json::to_value(v).map_err(|e| e.to_string())?;
            // the largest change of an area's mean by these factors [m]
            json["b_detail"]["area_means_moved_max"] = b_means_moved.into();
        }
        if let Some(up) = raised {
            // the whole world without sea raised by one number [m] in steps b and c: no ground lies below 0
            json["b_detail"]["dry_world_raised_m"] = up.into();
        }
    }
    std::fs::write(
        out.join("remap.json"),
        serde_json::to_string_pretty(&json).map_err(|e| e.to_string())? + "\n",
    )
    .map_err(|e| e.to_string())?;
    Ok(json)
}

/// The drainage of a heightmap alone (no erosion): ETOPO's rivers through the same routing as step c.
/// Reads `input` (float32 equirectangular, row 0 north, column 0 at 0° E) and writes `area.npy`,
/// `lakes.npy`, `basin.npy`, `flowlen.npy` into `out`.
pub fn drainage_of(
    input: &std::path::Path,
    out: &std::path::Path,
    s: &erosion::ErosionSettings,
) -> Result<serde_json::Value, String> {
    let (h, shape) = toyclim_core::io::npy::read::<f32>(input).map_err(|e| e.to_string())?;
    if shape.len() != 2 || shape[1] != 2 * shape[0] {
        return Err("a 2-D equirectangular map (nlon = 2 nlat) expected".into());
    }
    let fine = FineGrid { nlat: shape[0] };
    let z: Vec<f64> = h.iter().map(|&v| v as f64).collect();
    let nb = erosion::Neighbours::new(fine, s.radius);
    let r2 = s.radius * s.radius;
    let row_area: Vec<f64> = (0..fine.nlat).map(|i| fine.row_area(i)).collect();
    let pixel_area: Vec<f64> = row_area.iter().map(|a| a * r2).collect();
    let ocean = erosion::ocean_mask(&z, &nb, &row_area);
    let (outlet, _) = erosion::outlets(&z, &ocean, fine, &nb, &s.keep_basins);
    let d = erosion::drainage(&z, &outlet, &ocean, &nb, &pixel_area, None);
    let (lakes, basin, len) = erosion::products(&z, &d, &outlet, &nb);
    let slope = erosion::receiver_slope(&z, &d, &ocean, &nb);
    std::fs::create_dir_all(out).map_err(|e| e.to_string())?;
    let write = |file: &str, v: &[f64]| -> Result<(), String> {
        let v: Vec<f32> = v.iter().map(|&x| x as f32).collect();
        toyclim_core::io::npy::write(&out.join(file), &v, &[fine.nlat, fine.nlon()])
            .map_err(|e| e.to_string())
    };
    write(
        "area.npy",
        &d.area.iter().map(|a| a * 1e-6).collect::<Vec<_>>(),
    )?;
    write("lakes.npy", &lakes)?;
    write(
        "basin.npy",
        &basin.iter().map(|&b| b as f64).collect::<Vec<_>>(),
    )?;
    write(
        "flowlen.npy",
        &len.iter().map(|l| l * 1e-3).collect::<Vec<_>>(),
    )?;
    write(
        "ocean.npy",
        &ocean
            .iter()
            .map(|&o| f64::from(u8::from(o)))
            .collect::<Vec<_>>(),
    )?;
    write("rslope.npy", &slope)?;
    write(
        "mouth.npy",
        &erosion::mouths(&d, &outlet)
            .iter()
            .map(|&o| f64::from(u8::from(o)))
            .collect::<Vec<_>>(),
    )?;
    write("relief.npy", &z)?;
    let ocean_share = ocean
        .iter()
        .zip(0..)
        .map(|(&o, w)| if o { row_area[w / fine.nlon()] } else { 0.0 })
        .sum::<f64>()
        / (4.0 * std::f64::consts::PI);
    Ok(serde_json::json!({"input": input.display().to_string(), "ocean_share": ocean_share}))
}

/// Earth as a world folder for the comparison (design section 6): `<dir>/moment.csv` (ETOPO5's
/// means on the level's icosphere, CRUST1.0's type), `<dir>/etopo_q.npy` (ETOPO5 at 0.25°, float32)
/// and `<dir>/amplitude.json` (the relief inside the cells by height and type, step b's calibration).
pub fn earth_world(
    etopo5: &std::path::Path,
    crust1: &std::path::Path,
    dir: &std::path::Path,
    level: usize,
    threads: usize,
) -> Result<serde_json::Value, String> {
    let (h, shape) = toyclim_core::io::npy::read::<f32>(etopo5).map_err(|e| e.to_string())?;
    if shape.len() != 2 {
        return Err("ETOPO5: a 2-D array expected".into());
    }
    let (c, cshape) = toyclim_core::io::npy::read::<f32>(crust1).map_err(|e| e.to_string())?;
    if cshape != [180, 360] {
        return Err("CRUST1.0 mask: 180 x 360 expected".into());
    }
    let c: Vec<u8> = c.iter().map(|&v| u8::from(v > 0.5)).collect();
    let (etopo, fine) = earth::box_average(&h, shape[0], shape[1], 3);
    let (m, r) = earth::earth_raster(&etopo, fine, &c, level, threads);
    let amp = earth::measure_amplitude(&etopo, &r, 500.0);
    std::fs::create_dir_all(dir).map_err(|e| e.to_string())?;
    std::fs::write(dir.join("moment.csv"), m.to_csv()).map_err(|e| e.to_string())?;
    let z: Vec<f32> = etopo.iter().map(|&v| v as f32).collect();
    toyclim_core::io::npy::write(&dir.join("etopo_q.npy"), &z, &[fine.nlat, fine.nlon()])
        .map_err(|e| e.to_string())?;
    let rows = |t: &[(f64, f64, f64)]| -> Vec<serde_json::Value> {
        t.iter()
            .map(|&(z, s, a)| serde_json::json!({"z_m": z, "rms_m": s, "area_share": a}))
            .collect()
    };
    let json = serde_json::json!({
        "what": "relief inside level-{level} cells of ETOPO5 at 0.25 deg: RMS of ETOPO minus its raster, by raster height",
        "level": level,
        "bin_m": amp.bin_m,
        "continental": rows(&amp.continental),
        "oceanic": rows(&amp.oceanic),
        "raster": r.report,
    });
    std::fs::write(
        dir.join("amplitude.json"),
        serde_json::to_string_pretty(&json).map_err(|e| e.to_string())? + "\n",
    )
    .map_err(|e| e.to_string())?;
    Ok(json)
}
