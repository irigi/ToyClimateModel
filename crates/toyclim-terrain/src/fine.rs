//! `toyclim world generate --fine` (world side line, piece 1): the fine relief of the world's moment
//! ([`crate::relief`]: raster, fractal detail, erosion; 0.25°) as the world's heightmap, in place of the map
//! of the history's cells, which is kept beside it.
//!
//! Two forms ([`Form`]). `centres` (default since 2026-12-30, owner): the cells' heights taken at the cell centres and
//! looked up at shifted places, so the cells' outlines do not show; the world's volumes of land and water are held.
//! It did **not** pass its rule; the misses are in `docs/plans/p10-g2-relief.md`, section 8f, "Round three, measured",
//! and in short in [`KNOWN`]. `cells`: the older form, every cell's mean kept; worlds made before are made again with it.
//!
//! What it is not: the relief design's step d. The sea level is not solved again, so the land fraction
//! changes a little (both are in `world.json`), and there are no shelves. The coasts step stays off (owner,
//! 2026-12-29).

use crate::generate::Report;
use crate::import::{hypsometry, Heightmap};
use crate::relief::{
    centres::CentreSettings, coasts::CoastSettings, erosion::ErosionSettings,
    raster::RasterSettings, remap_world, FineGrid, Steps,
};
use crate::world::WorldFiles;
use std::path::Path;

/// The map of the history's cells, kept beside the fine heightmap.
pub const CELLS: &str = "heightmap_cells.npy";
/// What a world with fine relief lacks (beside [`crate::generate::MISSING`]).
const MISSING: &str = "crustal sinks other than the decay (forearc erosion, delamination); \
                       coasts finer than the cells; shelves and the fine map's own sea level (G2 step d)";
/// Rows of the fine heightmap (0.25°).
pub const NLAT: usize = 720;

/// What is known to be wrong with the form `centres` (measured on seeds 1 to 3 against the form `cells`).
pub const KNOWN: &str = "On two of three test worlds the highest land is 400 to 580 m too low, and plateaus are raised \
                         by 6 to 7 % so that the volume of the land stays exact. Some lakes and islands of one cell are lost.";

/// How the fine relief is made.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum Form {
    /// From the values at the cell centres, shifted; the world's totals held ([`crate::relief::centres`]).
    #[default]
    Centres,
    /// From the area means of the cells, each kept ([`crate::relief::raster`]).
    Cells,
}

impl Form {
    /// Its name on the command line and in `world.json`.
    pub fn name(self) -> &'static str {
        match self {
            Form::Centres => "centres",
            Form::Cells => "cells",
        }
    }
}

impl std::str::FromStr for Form {
    type Err = String;
    fn from_str(t: &str) -> Result<Self, String> {
        [Form::Centres, Form::Cells]
            .into_iter()
            .find(|f| f.name() == t)
            .ok_or_else(|| format!("{t}: centres or cells"))
    }
}

/// The fine map asked for.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Fine {
    pub nlat: usize,
    pub form: Form,
}

/// Make the relief of a generated world's last moment, as `fine` asks, and put it in place of its heightmap;
/// `report` and `world.json` are brought up to it. If this fails, the world stays with the cells' map.
pub fn refine_world(
    files: &WorldFiles,
    report: &mut Report,
    fine: Fine,
    threads: usize,
) -> Result<(), String> {
    let text = |e: std::io::Error| format!("{}: {e}", files.dir.display());
    let form = fine.form;
    let raster = RasterSettings {
        centres: (form == Form::Centres).then(CentreSettings::default),
        ..RasterSettings::default()
    };
    let remap = remap_world(
        &files.dir,
        None,
        FineGrid { nlat: fine.nlat },
        raster,
        Steps::Abc,
        &CoastSettings::default(),
        &ErosionSettings::default(),
        threads,
    )?;
    let (data, nlat, nlon) =
        toyclim_core::io::heightmap::read(&files.dir.join("relief").join("relief.npy"))?;
    let fine = Heightmap { nlat, nlon, data };
    let mut json: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(&files.json).map_err(text)?)
            .map_err(|e| e.to_string())?;
    let cells = json["hypsometry"]["land_fraction"].clone();
    let measured = hypsometry(&fine);
    report.land_heightmap = measured.land_fraction;
    report.missing = MISSING.into();
    // printed at the end of `world generate`
    let warning = remap["a_raster"]["warning"].as_str();
    if let Some(t) = warning {
        report.missing += &format!(". WARNING, fine relief: {t}");
    }
    json["report"] = serde_json::to_value(&*report).map_err(|e| e.to_string())?;
    json["shape"] = serde_json::json!([nlat, nlon]);
    json["hypsometry"] = serde_json::to_value(measured).map_err(|e| e.to_string())?;
    json["fine"] = serde_json::json!({
        "what": "heightmap.npy is the fine relief of the last moment (P10 G2, steps a to c); the map of the history's cells is heightmap_cells.npy",
        "form": form.name(),
        "coasts": false,
        "missing": "step d: the sea level is not solved again for the world's water, no shelves",
        "land_fraction_cells": cells,
        "land_fraction_fine": json["hypsometry"]["land_fraction"],
        "steps": "relief/remap.json",
        "level": remap["level"],
    });
    if form == Form::Centres {
        json["fine"]["known_wrong"] = KNOWN.into();
        json["fine"]["pass_rule"] =
            "not passed (2026-12-30): docs/plans/p10-g2-relief.md, section 8f, round three".into();
        json["fine"]["missing"] =
            "step d: the water keeps its volume by a factor on all depths, not by a new sea level; no shelves".into();
    }
    if let Some(t) = warning {
        json["fine"]["warning"] = t.into();
    }
    let json = serde_json::to_string_pretty(&json).map_err(|e| e.to_string())? + "\n";
    // both new files whole on the disk first, then the names change
    let new = |f: &str| files.dir.join(format!(".{f}.new"));
    let (map, meta) = (new("heightmap.npy"), new("world.json"));
    let cells = files.dir.join(CELLS);
    let put = || -> Result<(), String> {
        toyclim_core::io::npy::write(&map, &fine.data, &[nlat, nlon])
            .map_err(|e| format!("{}: {e}", map.display()))?;
        std::fs::write(&meta, &json).map_err(text)?;
        std::fs::copy(&files.heightmap, &cells).map_err(text)?;
        std::fs::rename(&map, &files.heightmap).map_err(text)?;
        std::fs::rename(&meta, &files.json).map_err(text)
    };
    put().inspect_err(|_| {
        for f in [&map, &meta] {
            let _ = std::fs::remove_file(f);
        }
    })
}

/// Remove the cells' map and the relief of a world that is made again: they belong to the old one.
pub fn remove(world: &Path) -> Result<(), String> {
    let (map, relief) = (world.join(CELLS), world.join("relief"));
    for (p, r) in [
        (&map, std::fs::remove_file(&map)),
        (&relief, std::fs::remove_dir_all(&relief)),
    ] {
        if let Err(e) = r {
            if e.kind() != std::io::ErrorKind::NotFound {
                return Err(format!("{}: {e}", p.display()));
            }
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::generate::GenerateSettings;
    use crate::world::{generate_world, GenerateRequest};
    use std::path::PathBuf;

    fn request(dir: &Path, name: &str, fine: Option<Form>) -> GenerateRequest {
        GenerateRequest {
            name: name.into(),
            seed: 7,
            settings: GenerateSettings {
                level: 3,
                myr: 50.0,
                nlat: 90,
                ..Default::default()
            },
            template: PathBuf::from(env!("CARGO_MANIFEST_DIR"))
                .join("../../cases/worlds/testworld_t21.toml"),
            worlds_dir: dir.into(),
            force: true,
            threads: 2,
            snapshots_myr: Vec::new(),
            history_myr: None,
            fine: fine.map(|form| Fine { nlat: 180, form }),
        }
    }

    #[test]
    fn form_names() {
        for f in [Form::Centres, Form::Cells] {
            assert_eq!(f.name().parse::<Form>(), Ok(f));
        }
        assert!("tiles".parse::<Form>().is_err());
        assert_eq!(Form::default(), Form::Centres);
    }

    /// In both forms: the fine heightmap is the remap's relief, the cells' map is the heightmap of the world made
    /// without the flag, and nothing else that both worlds have differs but `world.json`. A world made again
    /// without the flag has the cells' heightmap again. `world.json` names the form, and the form is what the remap
    /// with the same settings gives.
    #[test]
    fn fine_replaces_only_the_heightmap() {
        let dir = std::env::temp_dir().join(format!("toyclim_fine_{}", std::process::id()));
        std::fs::remove_dir_all(&dir).ok();
        let (plain, _) = generate_world(&request(&dir, "plain", None)).unwrap();
        let read = |p: PathBuf| std::fs::read(p).unwrap();
        assert!(!plain.dir.join(CELLS).exists() && !plain.dir.join("relief").exists());
        // the record of a world without the flag says nothing of a fine map
        let j: serde_json::Value = serde_json::from_slice(&read(plain.json.clone())).unwrap();
        assert!(j.get("fine").is_none() && j["shape"] == serde_json::json!([90, 180]));
        let mut maps = Vec::new();
        for form in [Form::Cells, Form::Centres] {
            maps.push(check(&dir, &plain, form));
        }
        assert!(maps[0] != maps[1]);
        let (again, _) = generate_world(&request(&dir, "fine", None)).unwrap();
        assert!(read(again.heightmap) == read(plain.heightmap));
        assert!(!again.dir.join(CELLS).exists() && !again.dir.join("relief").exists());
        std::fs::remove_dir_all(&dir).ok();
    }

    /// The checks of one form; its heightmap.
    fn check(dir: &Path, plain: &WorldFiles, form: Form) -> Vec<u8> {
        let (fine, r) = generate_world(&request(dir, "fine", Some(form))).unwrap();
        let read = |p: PathBuf| std::fs::read(p).unwrap();
        for f in ["plates.json", "moment.csv"] {
            assert!(read(plain.dir.join(f)) == read(fine.dir.join(f)), "{f}");
        }
        assert!(read(plain.heightmap.clone()) == read(fine.dir.join(CELLS)));
        assert!(read(fine.heightmap.clone()) == read(fine.dir.join("relief/relief.npy")));
        let j: serde_json::Value = serde_json::from_slice(&read(fine.json.clone())).unwrap();
        assert_eq!(j["shape"], serde_json::json!([180, 360]));
        assert_eq!(j["mode"], "generate");
        assert_eq!(j["report"], serde_json::to_value(&r).unwrap());
        assert_eq!(
            j["hypsometry"]["land_fraction"],
            j["report"]["land_heightmap"]
        );
        assert!(!r.missing.contains("nearest-cell"));
        let (a, b) = (
            j["fine"]["land_fraction_cells"].as_f64().unwrap(),
            j["fine"]["land_fraction_fine"].as_f64().unwrap(),
        );
        assert!(a > 0.1 && (a - b).abs() < 0.05, "{a} {b}");
        assert_eq!(j["fine"]["form"], form.name());
        assert_eq!(j["fine"]["known_wrong"].is_string(), form == Form::Centres);
        // the remap of the finished world with the form's settings gives the same map
        let made = read(fine.heightmap.clone());
        remap_world(
            &fine.dir,
            None,
            FineGrid { nlat: 180 },
            RasterSettings {
                centres: match form {
                    Form::Centres => Some(CentreSettings::default()),
                    Form::Cells => None,
                },
                ..Default::default()
            },
            Steps::Abc,
            &CoastSettings::default(),
            &ErosionSettings::default(),
            2,
        )
        .unwrap();
        assert!(made == read(fine.dir.join("relief/relief.npy")));
        made
    }
}
