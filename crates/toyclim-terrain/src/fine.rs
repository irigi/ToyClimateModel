//! `toyclim world generate --fine` (world side line, piece 1): the fine relief of the world's moment
//! ([`crate::relief`]: raster, fractal detail, erosion; 0.25°) as the world's heightmap, in place of the map
//! of the history's cells, which is kept beside it.
//!
//! What it is not: the relief design's step d. The sea level is not solved again, so the land fraction
//! changes a little (both are in `world.json`), and there are no shelves. The coasts step stays off (owner,
//! 2026-12-29).

use crate::import::{hypsometry, Heightmap};
use crate::relief::{
    coasts::CoastSettings, erosion::ErosionSettings, raster::RasterSettings, remap_world, FineGrid,
    Steps,
};
use crate::world::WorldFiles;
use std::path::Path;

/// The map of the history's cells, kept beside the fine heightmap.
pub const CELLS: &str = "heightmap_cells.npy";
/// Rows of the fine heightmap (0.25°).
pub const NLAT: usize = 720;

/// Make the relief of a generated world's last moment, on `nlat` rows, and put it in place of its heightmap.
pub fn refine_world(files: &WorldFiles, nlat: usize, threads: usize) -> Result<(), String> {
    let text = |e: std::io::Error| format!("{}: {e}", files.dir.display());
    let remap = remap_world(
        &files.dir,
        None,
        FineGrid { nlat },
        RasterSettings::default(),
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
    json["shape"] = serde_json::json!([nlat, nlon]);
    json["hypsometry"] = serde_json::to_value(hypsometry(&fine)).map_err(|e| e.to_string())?;
    json["fine"] = serde_json::json!({
        "what": "heightmap.npy is the fine relief of the last moment (P10 G2, steps a to c); the map of the history's cells is heightmap_cells.npy",
        "coasts": false,
        "missing": "step d: the sea level is not solved again for the world's water, no shelves",
        "land_fraction_cells": cells,
        "land_fraction_fine": json["hypsometry"]["land_fraction"],
        "steps": "relief/remap.json",
        "level": remap["level"],
    });
    std::fs::rename(&files.heightmap, files.dir.join(CELLS)).map_err(text)?;
    toyclim_core::io::npy::write(&files.heightmap, &fine.data, &[nlat, nlon])
        .map_err(|e| format!("{}: {e}", files.heightmap.display()))?;
    let json = serde_json::to_string_pretty(&json).map_err(|e| e.to_string())?;
    std::fs::write(&files.json, json + "\n").map_err(text)
}

/// Remove the cells' map of a world that is made again.
pub fn remove(world: &Path) -> Result<(), String> {
    let p = world.join(CELLS);
    match std::fs::remove_file(&p) {
        Err(e) if e.kind() != std::io::ErrorKind::NotFound => Err(format!("{}: {e}", p.display())),
        _ => Ok(()),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::generate::GenerateSettings;
    use crate::world::{generate_world, GenerateRequest};
    use std::path::PathBuf;

    fn request(dir: &Path, name: &str, fine: Option<usize>) -> GenerateRequest {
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
            fine,
        }
    }

    /// The fine heightmap is the remap's relief, the cells' map is the heightmap of the world made
    /// without the flag, and nothing else that both worlds have differs but `world.json`. A world made again
    /// without the flag has the cells' heightmap again.
    #[test]
    fn fine_replaces_only_the_heightmap() {
        let dir = std::env::temp_dir().join(format!("toyclim_fine_{}", std::process::id()));
        std::fs::remove_dir_all(&dir).ok();
        let (plain, _) = generate_world(&request(&dir, "plain", None)).unwrap();
        let (fine, _) = generate_world(&request(&dir, "fine", Some(180))).unwrap();
        let read = |p: PathBuf| std::fs::read(p).unwrap();
        assert!(!plain.dir.join(CELLS).exists() && !plain.dir.join("relief").exists());
        for f in ["plates.json", "moment.csv"] {
            assert!(read(plain.dir.join(f)) == read(fine.dir.join(f)), "{f}");
        }
        assert!(read(plain.heightmap.clone()) == read(fine.dir.join(CELLS)));
        assert!(read(fine.heightmap.clone()) == read(fine.dir.join("relief/relief.npy")));
        let j: serde_json::Value = serde_json::from_slice(&read(fine.json.clone())).unwrap();
        assert_eq!(j["shape"], serde_json::json!([180, 360]));
        assert_eq!(j["mode"], "generate");
        let (a, b) = (
            j["fine"]["land_fraction_cells"].as_f64().unwrap(),
            j["fine"]["land_fraction_fine"].as_f64().unwrap(),
        );
        assert!(a > 0.1 && (a - b).abs() < 0.05, "{a} {b}");
        let (again, _) = generate_world(&request(&dir, "fine", None)).unwrap();
        assert!(read(again.heightmap) == read(plain.heightmap));
        assert!(!again.dir.join(CELLS).exists());
        std::fs::remove_dir_all(&dir).ok();
    }
}
