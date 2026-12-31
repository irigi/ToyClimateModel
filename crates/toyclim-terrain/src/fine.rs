//! `toyclim world generate --fine` (world side line, piece 1): the fine relief of the world's moment
//! ([`crate::relief`]: raster, fractal detail, erosion; 0.25°) as the world's heightmap, in place of the map
//! of the history's cells, which is kept beside it.
//!
//! Three forms ([`Form`]). `plains` (default since 2026-12-31, owner, question 435): the cells' heights taken at the cell
//! centres and looked up at shifted places, so the cells' outlines do not show; texture in the size and patches Earth has
//! where neighbouring tiles differ as much in height; the volumes of land and water held without raising ground above the
//! highest tile beside it. It is `world remap --centres --plains --height --below-tops`. It did **not** pass its rule;
//! every miss is in `docs/plans/p10-g2-relief.md`, section 8j, "Decided", and in short in [`KNOWN`]. `centres`: that form
//! before the last three parts (default 2026-12-30 to 31, not passed either). `cells`: the oldest, every cell's mean kept.
//! The older two are there to make worlds of their time again.
//!
//! What it is not: the relief design's step d. The land fraction changes a little (both are in `world.json`), and there
//! are no shelves; they come with the plate rules, if at all (section 8k). The coasts step stays off (owner, 2026-12-29).

use crate::generate::Report;
use crate::import::{hypsometry, Heightmap};
use crate::relief::{
    centres::CentreSettings,
    coasts::CoastSettings,
    erosion::ErosionSettings,
    plains::{HEIGHT, LEVEL, SEEN},
    raster::RasterSettings,
    remap_world, FineGrid, Steps,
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

/// What is known to be wrong with the form `plains` (nine worlds: seeds 1 to 3 and 401 to 406).
pub const KNOWN: &str = "On six of nine test worlds the highest land is lower than the rule allows, by up to 7 %, and on \
                         four of them the older form met that limit. High plateaus are too smooth. Coasts are a little too \
                         toothed on five worlds, and fall off to deep water more steeply than before. There are no shelves. Some lakes and islands of one cell are lost.";
/// The same for the form `centres` (seeds 1 to 3 against the form `cells`).
pub const KNOWN_CENTRES: &str =
    "On two of three test worlds the highest land is 400 to 580 m too low, and plateaus are raised \
     by 6 to 7 % so that the volume of the land stays exact. Some lakes and islands of one cell are lost.";

/// How the fine relief is made.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum Form {
    /// As `Centres`, with the texture by Earth's roughness ([`crate::relief::plains`], with the height in its law) and
    /// the volumes held below the tops ([`crate::relief::totals`]).
    #[default]
    Plains,
    /// From the values at the cell centres, shifted; the world's totals held ([`crate::relief::centres`]).
    Centres,
    /// From the area means of the cells, each kept ([`crate::relief::raster`]).
    Cells,
}

impl Form {
    pub const ALL: [Form; 3] = [Form::Plains, Form::Centres, Form::Cells];

    /// Its name on the command line and in `world.json`.
    pub fn name(self) -> &'static str {
        match self {
            Form::Plains => "plains",
            Form::Centres => "centres",
            Form::Cells => "cells",
        }
    }

    /// The settings of the remap that makes it.
    pub fn raster(self) -> RasterSettings {
        let centres = CentreSettings::default();
        RasterSettings {
            centres: match self {
                Form::Plains => Some(CentreSettings {
                    plains: Some(SEEN),
                    height: Some(HEIGHT),
                    below_tops: true,
                    ..centres
                }),
                Form::Centres => Some(centres),
                Form::Cells => None,
            },
            ..RasterSettings::default()
        }
    }

    /// What is known to be wrong, where the rule it did not pass stands, and how the water is kept; None: never judged.
    fn known(self) -> Option<[&'static str; 3]> {
        match self {
            Form::Plains => Some([
                KNOWN,
                "not passed (2026-12-31): docs/plans/p10-g2-relief.md, section 8j",
                "step d: the water keeps its volume between the sea level and the deepest tile beside, not by a new sea level; no shelves",
            ]),
            Form::Centres => Some([
                KNOWN_CENTRES,
                "not passed (2026-12-30): docs/plans/p10-g2-relief.md, section 8f, round three",
                "step d: the water keeps its volume by a factor on all depths, not by a new sea level; no shelves",
            ]),
            Form::Cells => None,
        }
    }
}

impl std::str::FromStr for Form {
    type Err = String;
    fn from_str(t: &str) -> Result<Self, String> {
        Form::ALL
            .into_iter()
            .find(|f| f.name() == t)
            .ok_or_else(|| format!("{t}: plains, centres or cells"))
    }
}

/// The fine map asked for.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Fine {
    pub nlat: usize,
    pub form: Form,
}

impl Fine {
    /// Refuses what the form cannot make, before the history is computed: the law of `plains` is measured on one size of
    /// tile and one grid.
    pub fn check(&self, level: usize) -> Result<(), String> {
        if self.form == Form::Plains && (level != LEVEL || self.nlat != NLAT) {
            return Err(format!(
                "--fine: the form \"plains\" is for a history of level {LEVEL} and a map of {NLAT} rows, not level {level} \
                 and {} rows; --fine-form centres makes this one (not passed either: {KNOWN_CENTRES})",
                self.nlat
            ));
        }
        Ok(())
    }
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
    let remap = remap_world(
        &files.dir,
        None,
        FineGrid { nlat: fine.nlat },
        form.raster(),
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
    if let Some([wrong, rule, missing]) = form.known() {
        json["fine"]["known_wrong"] = wrong.into();
        json["fine"]["pass_rule"] = rule.into();
        json["fine"]["missing"] = missing.into();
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

    /// A small world; for `plains` (`full`) with the tiles and the grid it is for, and a short history.
    fn request(dir: &Path, name: &str, fine: Option<Form>, full: bool) -> GenerateRequest {
        let (level, myr, nlat) = if full {
            (LEVEL, 10.0, NLAT)
        } else {
            (3, 50.0, 180)
        };
        GenerateRequest {
            name: name.into(),
            seed: 7,
            settings: GenerateSettings {
                level,
                myr,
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
            fine: fine.map(|form| Fine { nlat, form }),
        }
    }

    #[test]
    fn form_names() {
        for f in Form::ALL {
            assert_eq!(f.name().parse::<Form>(), Ok(f));
        }
        assert!("tiles".parse::<Form>().is_err());
        assert_eq!(Form::default(), Form::Plains);
    }

    /// In every form: the fine heightmap is the remap's relief, the cells' map is the heightmap of the world made
    /// without the flag, and nothing else that both worlds have differs but `world.json`. A world made again
    /// without the flag has the cells' heightmap again. `world.json` names the form, and the form is what the remap
    /// with the same settings gives.
    #[test]
    fn fine_replaces_only_the_heightmap() {
        replaces_only_the_heightmap(&[Form::Centres, Form::Cells], false);
    }

    /// The same for `plains`, `world generate --fine` without further keys; it needs the full tiles and grid.
    #[test]
    #[ignore = "about two minutes: cargo test --release -p toyclim-terrain fine -- --ignored"]
    fn fine_replaces_only_the_heightmap_plains() {
        replaces_only_the_heightmap(&[Form::default()], true);
    }

    #[test]
    fn plains_only_with_its_tiles_and_grid() {
        let fine = |form, nlat| Fine { nlat, form };
        assert!(fine(Form::Plains, NLAT).check(LEVEL).is_ok());
        assert!(fine(Form::Plains, NLAT).check(4).is_err());
        assert!(fine(Form::Plains, 180).check(LEVEL).is_err());
        assert!(fine(Form::Centres, 180).check(4).is_ok());
        let dir = std::env::temp_dir().join(format!("toyclim_nofine_{}", std::process::id()));
        // refused before anything is made
        let e = generate_world(&request(&dir, "fine", Some(Form::Plains), false)).unwrap_err();
        assert!(e.contains("--fine-form centres") && !dir.exists(), "{e}");
    }

    fn replaces_only_the_heightmap(forms: &[Form], full: bool) {
        let dir = std::env::temp_dir().join(format!("toyclim_fine_{}_{full}", std::process::id()));
        std::fs::remove_dir_all(&dir).ok();
        let (plain, _) = generate_world(&request(&dir, "plain", None, full)).unwrap();
        let read = |p: PathBuf| std::fs::read(p).unwrap();
        assert!(!plain.dir.join(CELLS).exists() && !plain.dir.join("relief").exists());
        // the record of a world without the flag says nothing of a fine map
        let j: serde_json::Value = serde_json::from_slice(&read(plain.json.clone())).unwrap();
        assert!(j.get("fine").is_none() && j["shape"] == serde_json::json!([90, 180]));
        let mut maps = Vec::new();
        for &form in forms {
            maps.push(check(&dir, &plain, form, full));
        }
        assert!(maps.windows(2).all(|m| m[0] != m[1]));
        let (again, _) = generate_world(&request(&dir, "fine", None, full)).unwrap();
        assert!(read(again.heightmap) == read(plain.heightmap));
        assert!(!again.dir.join(CELLS).exists() && !again.dir.join("relief").exists());
        std::fs::remove_dir_all(&dir).ok();
    }

    /// The checks of one form; its heightmap.
    fn check(dir: &Path, plain: &WorldFiles, form: Form, full: bool) -> Vec<u8> {
        let q = request(dir, "fine", Some(form), full);
        let nlat = q.fine.unwrap().nlat;
        let (fine, r) = generate_world(&q).unwrap();
        let read = |p: PathBuf| std::fs::read(p).unwrap();
        for f in ["plates.json", "moment.csv"] {
            assert!(read(plain.dir.join(f)) == read(fine.dir.join(f)), "{f}");
        }
        assert!(read(plain.heightmap.clone()) == read(fine.dir.join(CELLS)));
        assert!(read(fine.heightmap.clone()) == read(fine.dir.join("relief/relief.npy")));
        let j: serde_json::Value = serde_json::from_slice(&read(fine.json.clone())).unwrap();
        assert_eq!(j["shape"], serde_json::json!([nlat, 2 * nlat]));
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
        assert_eq!(j["fine"]["known_wrong"].is_string(), form != Form::Cells);
        let j: serde_json::Value =
            serde_json::from_slice(&read(fine.dir.join("relief/remap.json"))).unwrap();
        let what = j["a_raster"]["what"].as_str().unwrap();
        let section = match form {
            Form::Plains => "section 8j)",
            Form::Centres => "section 8f)",
            Form::Cells => "Tobler",
        };
        assert!(what.contains(section), "{what}");
        // the remap of the finished world with the form's settings, written out here, gives the same map
        // (that `world remap`'s keys give these settings is a test of the command line)
        let made = read(fine.heightmap.clone());
        remap_world(
            &fine.dir,
            None,
            FineGrid { nlat },
            RasterSettings {
                centres: match form {
                    Form::Plains => Some(CentreSettings {
                        plains: Some(SEEN),
                        height: Some(HEIGHT),
                        below_tops: true,
                        ..Default::default()
                    }),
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
