//! The input files a case reads (heightmap, prescribed SST and sea ice, an initial ocean
//! state) and where the viewer finds them. Input paths in a case are relative to the working
//! directory of the run; the viewer also looks next to the case file (and its parent
//! folders up to the repository root) and under a data root (`--data-root=`, e.g. the main checkout that holds the
//! git-ignored `reference/derived/`), so that a git worktree can start the cases.

use std::path::{Path, PathBuf};
use toyclim_core::config::{Config, ConfigError};

/// Files an initial ocean state folder must hold (see `primitive::setup`).
const INITIAL_STATE_FILES: [&str; 3] = ["tos.npy", "ocean_td.npy", "ocean_eta.npy"];

/// One input of a case: the key as the case file names it, the path as written, and
/// whether it is a folder.
struct Input {
    key: &'static str,
    folder: bool,
}

/// Where to look for a relative input path, in order.
fn candidates(rel: &Path, config_path: &Path, data_root: Option<&Path>) -> Vec<PathBuf> {
    let mut out = vec![rel.to_path_buf()];
    if let Some(dir) = std::path::absolute(config_path)
        .ok()
        .and_then(|p| p.parent().map(Path::to_path_buf))
    {
        // up to the repository root (the first folder that holds `cases/`), not beyond: a
        // worktree inside the main checkout must not find the main checkout's data, which
        // is named with the data root instead
        for d in dir.ancestors() {
            out.push(d.join(rel));
            if d.join("cases").is_dir() {
                break;
            }
        }
    }
    if let Some(r) = data_root {
        out.push(r.join(rel));
    }
    out
}

/// Read a case as the viewer does: the config with every input path resolved, and the inputs
/// that were not found, as "key: path" (see [`resolve`]). A case with missing inputs must not
/// be built.
///
/// `[star] spectrum` is opened by the config reader while it parses (relative to the working
/// directory), so it is looked for here first, by the rule of the other inputs
/// ([`candidates`]). Only a path the working directory does not hold is replaced, so a case
/// read from the repository root parses exactly as `Config::from_file`. A spectrum found
/// nowhere is a missing input like the others: the case is then parsed without the key.
pub fn read_case(
    config_path: &Path,
    data_root: Option<&Path>,
) -> Result<(Config, Vec<String>), ConfigError> {
    let text = std::fs::read_to_string(config_path).map_err(|source| ConfigError::Read {
        path: config_path.display().to_string(),
        source,
    })?;
    let mut raw: toml::Table = toml::from_str(&text)?;
    let mut missing = Vec::new();
    let absent = raw
        .get("star")
        .and_then(|s| s.get("spectrum"))
        .and_then(|v| v.as_str())
        .map(PathBuf::from)
        .filter(|rel| !rel.is_file());
    let mut cfg = match absent {
        Some(rel) => {
            let found = candidates(&rel, config_path, data_root)
                .into_iter()
                .find(|p| p.is_file());
            match (found, raw["star"].as_table_mut()) {
                (Some(p), Some(star)) => {
                    let path = p.to_string_lossy().into_owned();
                    star.insert("spectrum".into(), toml::Value::String(path));
                }
                (_, star) => {
                    star.and_then(|t| t.remove("spectrum"));
                    missing.push(format!("spectrum: {}", rel.display()));
                }
            }
            Config::parse(&toml::to_string(&raw).map_err(|e| ConfigError::Invalid(e.to_string()))?)?
        }
        None => Config::parse(&text)?,
    };
    missing.extend(resolve(&mut cfg, config_path, data_root));
    Ok((cfg, missing))
}

fn usable(p: &Path, folder: bool) -> bool {
    if folder {
        p.is_dir() && INITIAL_STATE_FILES.iter().all(|f| p.join(f).is_file())
    } else {
        p.is_file()
    }
}

/// Resolve every input path of `cfg` in place (to the first usable candidate) and return
/// the inputs that were not found, as "key: path" (with the missing file of a folder).
pub fn resolve(cfg: &mut Config, config_path: &Path, data_root: Option<&Path>) -> Vec<String> {
    let mut missing = Vec::new();
    let Some(sc) = cfg.surface.as_mut() else {
        return missing;
    };
    let mut slots: Vec<(Input, &mut String)> = Vec::new();
    if let Some(h) = sc.heightmap.as_mut() {
        slots.push((
            Input {
                key: "geography",
                folder: false,
            },
            h,
        ));
    }
    if let Some(p) = sc.prescribed_sst.as_mut() {
        slots.push((
            Input {
                key: "sst",
                folder: false,
            },
            p,
        ));
    }
    if let Some(p) = sc.prescribed_sic.as_mut() {
        slots.push((
            Input {
                key: "sea_ice",
                folder: false,
            },
            p,
        ));
    }
    if let Some(p) = sc.land_forest.as_mut() {
        slots.push((
            Input {
                key: "forest",
                folder: false,
            },
            p,
        ));
    }
    if let Some(p) = sc
        .wind_ocean
        .as_mut()
        .and_then(|w| w.initial_state.as_mut())
    {
        slots.push((
            Input {
                key: "initial_state",
                folder: true,
            },
            p,
        ));
    }
    for (inp, path) in slots {
        let rel = PathBuf::from(path.as_str());
        let found = if rel.is_absolute() {
            usable(&rel, inp.folder).then_some(rel.clone())
        } else {
            candidates(&rel, config_path, data_root)
                .into_iter()
                .find(|p| usable(p, inp.folder))
        };
        match found {
            Some(p) => *path = p.to_string_lossy().into_owned(),
            None => {
                let what = if inp.folder {
                    let lacking: Vec<&str> = INITIAL_STATE_FILES
                        .iter()
                        .filter(|f| !rel.join(f).is_file())
                        .copied()
                        .collect();
                    format!("{} (a folder with {})", path, lacking.join(", "))
                } else {
                    path.clone()
                };
                missing.push(format!("{}: {}", inp.key, what));
            }
        }
    }
    missing
}

#[cfg(test)]
mod tests {
    use super::*;

    fn case(dir: &Path, body: &str) -> PathBuf {
        let p = dir.join("cases/x/c.toml");
        std::fs::create_dir_all(p.parent().unwrap()).unwrap();
        std::fs::write(&p, body).unwrap();
        p
    }

    #[test]
    fn inputs_are_found_or_named() {
        let tmp = std::env::temp_dir().join(format!("toyclim_inputs_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&tmp);
        let data = tmp.join("data");
        std::fs::create_dir_all(data.join("reference")).unwrap();
        std::fs::write(data.join("reference/h.npy"), b"x").unwrap();
        // a committed case's layout (cases/worlds/testworld_t21.toml) with a heightmap
        // under the data root and a prescribed SST that exists nowhere
        let base = std::fs::read_to_string(
            Path::new(env!("CARGO_MANIFEST_DIR")).join("../../cases/worlds/testworld_t21.toml"),
        )
        .unwrap();
        let body = base
            .replace(
                "geography = \"worlds/testworld.npy\"",
                "geography = \"reference/h.npy\"",
            )
            .replace(
                "[surface.ocean]\nmodel = \"slab\"",
                "[surface.ocean]\nmodel = \"prescribed\"\nsst = \"reference/sst.npy\"",
            );
        assert!(body.contains("reference/h.npy") && body.contains("reference/sst.npy"));
        let path = case(&tmp.join("repo"), &body);
        let mut cfg = Config::from_file(&path).unwrap();
        let missing = resolve(&mut cfg, &path, Some(&data));
        assert_eq!(missing, vec!["sst: reference/sst.npy".to_string()]);
        let h = cfg.surface.as_ref().unwrap().heightmap.clone().unwrap();
        assert_eq!(PathBuf::from(h), data.join("reference/h.npy"));
        // without the data root the heightmap is missing too
        let mut cfg = Config::from_file(&path).unwrap();
        assert_eq!(resolve(&mut cfg, &path, None).len(), 2);
        let _ = std::fs::remove_dir_all(&tmp);
    }

    /// A star spectrum that is not in git is a missing input, not a case that does not parse.
    #[test]
    fn a_spectrum_is_found_or_named() {
        let tmp =
            std::env::temp_dir().join(format!("toyclim_missing_spectrum_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&tmp);
        let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
        let thai =
            std::fs::read_to_string(root.join("cases/bench/thai/hab1_info_t21.toml")).unwrap();
        let spectrum_of = |c: &Config| c.system.as_ref().unwrap().star.spectrum.clone();
        let name = "reference/spectra/trappist1_btsettl_2600.txt";
        assert!(thai.contains(name));
        let path = case(
            &tmp.join("repo"),
            &thai.replace(name, "reference/no_such_star.txt"),
        );
        let (cfg, missing) = read_case(&path, None).unwrap();
        assert_eq!(missing, vec!["spectrum: reference/no_such_star.txt"]);
        assert!(spectrum_of(&cfg).is_none());
        // found under the data root
        let data = tmp.join("data/reference");
        std::fs::create_dir_all(&data).unwrap();
        let sun = root.join("cases/data/spectra/sun_tsis1_hsrs.txt");
        std::fs::copy(sun, data.join("no_such_star.txt")).unwrap();
        let (cfg, missing) = read_case(&path, Some(&tmp.join("data"))).unwrap();
        assert!(missing.is_empty(), "{missing:?}");
        assert!(spectrum_of(&cfg).is_some());
        let _ = std::fs::remove_dir_all(&tmp);
    }
}
