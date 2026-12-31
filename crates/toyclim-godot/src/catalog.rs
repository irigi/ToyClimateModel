//! `ViewerCatalog`: what the viewer's start page lists (owner task of 2026-12-16): the saved
//! runs under a runs folder that the explorer can show, and the live cases under `cases/`
//! with explorer maps. Reads only `meta.json`, directory listings and the last line of
//! `diagnostics.csv` of each run, and parses each case file; nothing is written.

use godot::prelude::*;
use serde_json::Value;
use std::io::{Read, Seek, SeekFrom};
use std::path::{Path, PathBuf};
use toyclim_core::atlas::archive::month_coverage;
use toyclim_core::atlas::weather::WeatherStream;
use toyclim_core::config::ModelKind;

/// Folders inside a run that are not runs themselves (skipped by the walk).
const RUN_PARTS: [&str; 6] = [
    "fields",
    "climatology",
    "weather",
    "stations",
    "restart",
    "papers",
];
/// Climatology variables that some explorer map draws (rainfall, temperature, humidity,
/// clouds, winds, ocean drift); a climatology of other variables only is not listed.
const MAP_VARS: [&str; 6] = ["precip", "tas", "huss", "clt", "uas", "tauu"];
/// How deep below the runs folder the walk looks for `meta.json`.
const MAX_DEPTH: usize = 6;

/// One saved run as the start page lists it.
#[derive(Debug, Clone, PartialEq)]
pub struct RunInfo {
    /// Path relative to the runs folder, `/`-separated.
    pub name: String,
    pub path: PathBuf,
    pub truncation: u64,
    pub levels: u64,
    /// Model days the run reached (last `diagnostics.csv` row), else the configured length.
    pub days: f64,
    /// Whether `days` comes from the configured length (the run may have stopped earlier).
    pub days_configured: bool,
    /// Climatology start \[days\] (0: the climatology covers the whole run).
    pub climate_from_days: f64,
    /// A climatology with at least one variable of [`MAP_VARS`].
    pub has_climatology: bool,
    pub has_weather: bool,
    /// Snapshots of near-surface temperature (the explorer's "Now" timeline).
    pub has_now: bool,
    pub planet: String,
    pub tidally_locked: bool,
    /// "all months", "covers Jan only (Feb: 3 of 122 samples in part)", "months not known".
    pub months: String,
    /// The ocean's own currents (`uo`, `vo`) saved.
    pub has_currents: bool,
    /// Near-surface winds (`uas`, `vas`) in the climatology, the snapshots or the weather.
    pub has_winds: bool,
    /// Interval of the weather stream \[h\] (0: none).
    pub weather_hours: f64,
}

impl RunInfo {
    /// Whether the explorer has maps for this run: a climatology of a map variable (year,
    /// season, month) or near-surface temperature snapshots ("Now").
    pub fn showable(&self) -> bool {
        self.has_climatology || self.has_now
    }
}

fn has_file(dir: &Path, pred: impl Fn(&str) -> bool) -> bool {
    std::fs::read_dir(dir).is_ok_and(|rd| {
        rd.flatten()
            .any(|e| pred(e.file_name().to_string_lossy().as_ref()))
    })
}

/// Model time \[s\] of the last row of `diagnostics.csv` (column `time_s`), if any.
fn last_diagnostics_time(dir: &Path) -> Option<f64> {
    let mut f = std::fs::File::open(dir.join("diagnostics.csv")).ok()?;
    let mut header = String::new();
    std::io::BufReader::new(&f)
        .take(4096)
        .read_to_string(&mut header)
        .ok()?;
    let col = header
        .lines()
        .next()?
        .split(',')
        .position(|h| h.trim() == "time_s")?;
    let len = f.metadata().ok()?.len();
    f.seek(SeekFrom::Start(len.saturating_sub(4096))).ok()?;
    let mut tail = String::new();
    f.read_to_string(&mut tail).ok()?;
    let last = tail.lines().rev().find(|l| !l.trim().is_empty())?;
    last.split(',').nth(col)?.trim().parse().ok()
}

/// Read one run directory; None if it is not a 3-D run with a grid.
pub fn read_run(root: &Path, dir: &Path) -> Option<RunInfo> {
    let meta: Value =
        serde_json::from_str(&std::fs::read_to_string(dir.join("meta.json")).ok()?).ok()?;
    meta.pointer("/grid/nlat")?.as_u64()?;
    let cfg = meta.get("config");
    let num = |p: &str| meta.pointer(p).and_then(Value::as_f64);
    let has_climatology = has_file(&dir.join("climatology"), |n| {
        n.strip_suffix(".npy")
            .and_then(|s| {
                s.strip_prefix("monthly_")
                    .or_else(|| s.strip_prefix("mean_"))
            })
            .is_some_and(|v| MAP_VARS.contains(&v))
    });
    let has_weather = dir.join("weather").is_dir();
    let has_now = has_file(&dir.join("fields"), |n| {
        n.starts_with("tas_") && n.ends_with(".npy")
    }) || (has_weather && has_file(&dir.join("weather"), |n| n.starts_with("tas")));
    // which months the climatology covers (the same rule as the explorer)
    let names: Vec<String> = meta
        .pointer("/calendar/months")
        .and_then(Value::as_array)
        .map(|a| {
            a.iter()
                .filter_map(|m| m.as_str().map(String::from))
                .collect()
        })
        .filter(|v: &Vec<String>| !v.is_empty())
        .unwrap_or_else(|| (1..=12).map(|m| format!("M{m}")).collect());
    // which months the run covers, by the explorer's own rule (sums.json, else the weather
    // stream's sample times, else a NaN scan)
    let year = num("/calendar/year")
        .or_else(|| num("/config/orbit/year"))
        .unwrap_or(365.25 * 86400.0);
    let dt = num("/config/dt").unwrap_or(0.0);
    let ngrid =
        (meta.pointer("/grid/nlat")?.as_u64()? * meta.pointer("/grid/nlon")?.as_u64()?) as usize;
    let stream = WeatherStream::open(dir, ngrid).and_then(Result::ok);
    let months = match month_coverage(
        dir,
        names.len(),
        year,
        dt,
        stream.as_ref().map(|w| (w.times.as_slice(), w.every)),
    ) {
        Some(c) => match c.note(&names) {
            n if n.is_empty() => "all months".to_string(),
            n => n.trim_start_matches("this run ").to_string(),
        },
        None => "months not known".to_string(),
    };
    let saved = |v: &str| {
        has_file(&dir.join("climatology"), |n| {
            n == format!("monthly_{v}.npy") || n == format!("mean_{v}.npy")
        }) || has_file(&dir.join("fields"), |n| n.starts_with(&format!("{v}_")))
            || dir.join("weather").join(v).exists()
    };
    let has_currents = saved("uo") && saved("vo");
    let has_winds = saved("uas") && saved("vas");
    let weather_hours = std::fs::read_to_string(dir.join("weather/weather.json"))
        .ok()
        .and_then(|t| serde_json::from_str::<Value>(&t).ok())
        .and_then(|w| w.get("every_s").and_then(Value::as_f64))
        .map_or(0.0, |s| s / 3600.0);
    let (days, days_configured) = match last_diagnostics_time(dir) {
        Some(t) => (t / 86400.0, false),
        None => (num("/config/length").unwrap_or(0.0) / 86400.0, true),
    };
    let name = dir
        .strip_prefix(root)
        .unwrap_or(dir)
        .components()
        .map(|c| c.as_os_str().to_string_lossy().into_owned())
        .collect::<Vec<_>>()
        .join("/");
    Some(RunInfo {
        name: if name.is_empty() { ".".into() } else { name },
        path: dir.to_path_buf(),
        truncation: meta.get("truncation").and_then(Value::as_u64).unwrap_or(0),
        levels: meta
            .get("sigma")
            .and_then(Value::as_array)
            .map_or(0, |a| a.len() as u64),
        days,
        days_configured,
        climate_from_days: num("/config/climatology/start").unwrap_or(0.0) / 86400.0,
        has_climatology,
        has_weather,
        has_now,
        planet: meta
            .pointer("/planet/name")
            .and_then(Value::as_str)
            .unwrap_or("")
            .to_string(),
        tidally_locked: cfg
            .and_then(|c| c.pointer("/orbit/tidally_locked"))
            .and_then(Value::as_bool)
            .unwrap_or(false),
        months,
        has_currents,
        has_winds,
        weather_hours,
    })
}

/// Every run directory (one with `meta.json`) below `root`, sorted by name; the second
/// number counts the runs the explorer cannot show.
pub fn scan_runs(root: &Path) -> (Vec<RunInfo>, usize) {
    let mut out = Vec::new();
    let mut hidden = 0;
    let mut stack = vec![(root.to_path_buf(), 0usize)];
    while let Some((dir, depth)) = stack.pop() {
        if dir.join("meta.json").is_file() {
            match read_run(root, &dir) {
                Some(r) if r.showable() => out.push(r),
                _ => hidden += 1,
            }
            // a run folder holds no further runs
            continue;
        }
        if depth >= MAX_DEPTH {
            continue;
        }
        let Ok(rd) = std::fs::read_dir(&dir) else {
            continue;
        };
        for e in rd.flatten() {
            let n = e.file_name().to_string_lossy().into_owned();
            if n.starts_with('.') || RUN_PARTS.contains(&n.as_str()) {
                continue;
            }
            if e.file_type().is_ok_and(|t| t.is_dir()) {
                stack.push((e.path(), depth + 1));
            }
        }
    }
    out.sort_by(|a, b| a.name.cmp(&b.name));
    (out, hidden)
}

/// One case file as the start page and the expert case list use it.
#[derive(Debug, Clone, PartialEq)]
pub struct CaseInfo {
    /// Path below `cases/` without `.toml`, e.g. `worlds/testworld_t21`.
    pub name: String,
    pub truncation: u64,
    /// "shallow water", "primitive", … ; empty if the file does not parse.
    pub model: String,
    /// A primitive-equation world with a surface: the explorer's live maps (temperature,
    /// rainfall, clouds, the planet) have data.
    pub has_maps: bool,
    pub description: String,
    /// Parse error, if any.
    pub error: String,
    /// Input files that were not found ("key: path"); the case cannot start without them.
    pub missing: Vec<String>,
}

fn case_names(base: &Path, rel: &str, out: &mut Vec<String>) {
    let dir = if rel.is_empty() {
        base.to_path_buf()
    } else {
        base.join(rel)
    };
    let Ok(rd) = std::fs::read_dir(&dir) else {
        return;
    };
    let mut entries: Vec<_> = rd.flatten().collect();
    entries.sort_by_key(|e| e.file_name());
    for e in entries {
        let n = e.file_name().to_string_lossy().into_owned();
        let sub = if rel.is_empty() {
            n.clone()
        } else {
            format!("{rel}/{n}")
        };
        if e.file_type().is_ok_and(|t| t.is_dir()) {
            // single-column cases run with `toyclim scm`; cases/archive holds trial cases
            // of finished searches; cases/data holds inputs
            if rel.is_empty() && matches!(n.as_str(), "scm" | "archive" | "data") {
                continue;
            }
            case_names(base, &sub, out);
        } else if let Some(stem) = sub.strip_suffix(".toml") {
            out.push(stem.to_string());
        }
    }
}

/// Every case below `cases_dir` (as `_case_names` in main.gd: `scm/`, `archive/` left out),
/// with the input files it lacks (looked up as the viewer loads them, see [`crate::inputs`]).
pub fn scan_cases(cases_dir: &Path, data_root: Option<&Path>) -> Vec<CaseInfo> {
    let mut names = Vec::new();
    case_names(cases_dir, "", &mut names);
    names
        .into_iter()
        .map(|name| {
            let path = cases_dir.join(format!("{name}.toml"));
            match crate::inputs::read_case(&path, data_root) {
                Ok((c, missing)) => CaseInfo {
                    missing,
                    truncation: c.truncation as u64,
                    model: match c.model {
                        ModelKind::ShallowWater => "shallow water",
                        ModelKind::Primitive => "primitive",
                        ModelKind::Dummy => "dummy",
                        ModelKind::Scm => "single column",
                    }
                    .to_string(),
                    has_maps: c.model == ModelKind::Primitive && c.surface.is_some(),
                    description: c.description.clone(),
                    error: String::new(),
                    name,
                },
                Err(e) => CaseInfo {
                    name,
                    truncation: 0,
                    model: String::new(),
                    has_maps: false,
                    description: String::new(),
                    error: e.to_string(),
                    missing: Vec::new(),
                },
            }
        })
        .collect()
}

/// The start page's lists, for GDScript.
#[derive(GodotClass)]
#[class(init, base = RefCounted)]
pub struct ViewerCatalog {
    base: Base<RefCounted>,
    hidden_runs: i64,
}

#[godot_api]
impl ViewerCatalog {
    /// Saved runs below `root` that the explorer can show: [{name, path, truncation, levels,
    /// days, days_configured, climate_from_days, climatology, weather, now, planet,
    /// tidally_locked}], sorted by name. `hidden_run_count()` gives the others.
    #[func]
    fn list_runs(&mut self, root: GString) -> Array<VarDictionary> {
        let (runs, hidden) = scan_runs(Path::new(&root.to_string()));
        self.hidden_runs = hidden as i64;
        runs.iter()
            .map(|r| {
                let mut d = VarDictionary::new();
                d.set("name", r.name.as_str());
                d.set("path", r.path.to_string_lossy().as_ref());
                d.set("truncation", r.truncation as i64);
                d.set("levels", r.levels as i64);
                d.set("days", r.days);
                d.set("days_configured", r.days_configured);
                d.set("climate_from_days", r.climate_from_days);
                d.set("climatology", r.has_climatology);
                d.set("weather", r.has_weather);
                d.set("now", r.has_now);
                d.set("planet", r.planet.as_str());
                d.set("tidally_locked", r.tidally_locked);
                d.set("months", r.months.as_str());
                d.set("currents", r.has_currents);
                d.set("winds", r.has_winds);
                d.set("weather_hours", r.weather_hours);
                d
            })
            .collect()
    }

    /// Run folders of the last `list_runs` that the explorer cannot show.
    #[func]
    fn hidden_run_count(&self) -> i64 {
        self.hidden_runs
    }

    /// A case's output fields and whether it has a heightmap, by building the model
    /// without running it: {fields, has_relief}; {error} if it does not build (missing input
    /// files are named).
    #[func]
    fn case_fields(&self, path: GString) -> VarDictionary {
        let mut d = VarDictionary::new();
        let path = PathBuf::from(path.to_string());
        let built = crate::inputs::read_case(&path, crate::data_root().as_deref())
            .map_err(|e| e.to_string())
            .and_then(|(cfg, missing)| {
                if !missing.is_empty() {
                    return Err(format!("input files not found: {}", missing.join("; ")));
                }
                let relief = cfg.surface.as_ref().is_some_and(|s| s.heightmap.is_some());
                toyclim_core::build::build_model(&cfg).map(|m| (m, relief))
            });
        match built {
            Ok((m, relief)) => {
                let f: PackedStringArray =
                    m.field_names().iter().map(|n| GString::from(*n)).collect();
                d.set("fields", &f);
                d.set("has_relief", relief);
            }
            Err(e) => d.set("error", e.as_str()),
        }
        d
    }

    /// Cases below `cases_dir`: [{name, truncation, model, has_maps, description, error,
    /// missing (input files not found)}].
    #[func]
    fn list_cases(&self, cases_dir: GString) -> Array<VarDictionary> {
        scan_cases(
            Path::new(&cases_dir.to_string()),
            crate::data_root().as_deref(),
        )
        .iter()
        .map(|c| {
            let mut d = VarDictionary::new();
            d.set("name", c.name.as_str());
            d.set("truncation", c.truncation as i64);
            d.set("model", c.model.as_str());
            d.set("has_maps", c.has_maps);
            d.set("description", c.description.as_str());
            d.set("error", c.error.as_str());
            d.set(
                "missing",
                &c.missing
                    .iter()
                    .map(|m| GString::from(m.as_str()))
                    .collect::<PackedStringArray>(),
            );
            d
        })
        .collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use toyclim_core::config::Config;

    fn tmp(name: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("toyclim-catalog-{}-{name}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        std::fs::create_dir_all(&d).unwrap();
        d
    }

    fn write(p: &Path, s: &str) {
        std::fs::create_dir_all(p.parent().unwrap()).unwrap();
        std::fs::write(p, s).unwrap();
    }

    const META: &str = r#"{"truncation": 21, "grid": {"nlat": 32, "nlon": 64},
        "sigma": [0.1, 0.5, 0.9], "planet": {"name": "earth"},
        "config": {"length": 864000.0, "climatology": {"start": 172800.0},
                   "orbit": {"tidally_locked": true}}}"#;

    #[test]
    fn runs_are_found_and_described() {
        let root = tmp("runs");
        // a run with a climatology and a diagnostics file
        let a = root.join("p9/a");
        write(&a.join("meta.json"), META);
        write(&a.join("climatology/monthly_tas.npy"), "");
        write(
            &a.join("diagnostics.csv"),
            "step,time_s,mass\n0,0.0e0,1\n96,4.32000000000000000e5,1\n",
        );
        // snapshots of tas only, no diagnostics: configured length
        let b = root.join("b");
        write(&b.join("meta.json"), META);
        write(&b.join("fields/tas_000010.npy"), "");
        // nothing to show (shallow water-like: no tas, no climatology)
        let c = root.join("c");
        write(&c.join("meta.json"), META);
        write(&c.join("fields/h_000010.npy"), "");
        // not a 3-D run
        write(&root.join("d/meta.json"), r#"{"truncation": 21}"#);
        // a climatology of a variable no map draws
        let e = root.join("e");
        write(&e.join("meta.json"), META);
        write(&e.join("climatology/mean_u.npy"), "");
        // a folder inside a run is not searched
        write(&a.join("fields/inner/meta.json"), META);

        let (runs, hidden) = scan_runs(&root);
        let names: Vec<&str> = runs.iter().map(|r| r.name.as_str()).collect();
        assert_eq!(names, ["b", "p9/a"]);
        assert_eq!(hidden, 3);
        let a = &runs[1];
        assert_eq!((a.truncation, a.levels), (21, 3));
        assert_eq!(a.days, 5.0);
        assert!(!a.days_configured && a.has_climatology && !a.has_now && a.tidally_locked);
        assert_eq!(a.climate_from_days, 2.0);
        let b = &runs[0];
        assert!(b.days_configured && b.has_now && !b.has_climatology);
        assert_eq!(b.days, 10.0);
        let _ = std::fs::remove_dir_all(&root);
    }

    /// The viewer's live cases (cases/viewer/) start from committed inputs and give every
    /// live map its field (all but ocean drift and climate classes, which need a saved run).
    #[test]
    fn viewer_cases_have_the_live_fields() {
        let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../cases");
        let cases = scan_cases(&dir, None);
        let viewer: Vec<&CaseInfo> = cases
            .iter()
            .filter(|c| c.name.starts_with("viewer/"))
            .collect();
        assert_eq!(viewer.len(), 3);
        for c in viewer {
            assert!(
                c.error.is_empty() && c.missing.is_empty() && c.has_maps,
                "{c:?}"
            );
            assert_eq!(c.truncation, 21);
            let path = dir.join(format!("{}.toml", c.name));
            let mut cfg = Config::from_file(&path).unwrap();
            assert!(crate::inputs::resolve(&mut cfg, &path, None).is_empty());
            let model = toyclim_core::build::build_model(&cfg).unwrap();
            let names = model.field_names();
            for f in [
                "tas", "precip", "rh", "clt", "uas", "vas", "psl", "u850", "v850", "t850",
            ] {
                assert!(names.contains(&f), "{}: no {f}", c.name);
            }
        }
    }

    #[test]
    fn cases_of_the_repository() {
        let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../cases");
        let cases = scan_cases(&dir, None);
        let get = |n: &str| cases.iter().find(|c| c.name == n).unwrap();
        // committed inputs are found; the git-ignored Earth heightmap only where it exists
        assert!(get("worlds/testworld_t21").missing.is_empty());
        let earth = dir.join("../reference/derived/earth_heightmap.npy");
        let m = &get("bench/humid/t21_mixed_snow_trig080").missing;
        if earth.is_file() {
            // a worktree may hold the heightmap without the prescribed sea
            assert!(m.iter().all(|x| !x.starts_with("geography")), "{m:?}");
        } else {
            assert!(
                m.iter()
                    .any(|x| x == "geography: reference/derived/earth_heightmap.npy"),
                "{m:?}"
            );
        }
        let w6 = get("core/williamson6");
        assert_eq!(w6.model, "shallow water");
        assert!(!w6.has_maps);
        assert!(get("worlds/testworld_t21").has_maps);
        assert!(!get("idealized/held_suarez_t21").has_maps);
        assert!(cases.iter().all(|c| !c.name.starts_with("scm/")));
        let errors: Vec<String> = cases
            .iter()
            .filter(|c| !c.error.is_empty())
            .map(|c| format!("{}: {}", c.name, c.error))
            .collect();
        assert!(errors.is_empty(), "cases that do not parse: {errors:#?}");
        // only files of the git-ignored folders may be missing; anything else is a wrong path
        let wrong: Vec<String> = cases
            .iter()
            .flat_map(|c| c.missing.iter().map(move |m| format!("{}: {m}", c.name)))
            .filter(|m| !m.contains(": reference/") && !m.contains(": out/"))
            .collect();
        assert!(wrong.is_empty(), "committed inputs not found: {wrong:#?}");
    }
}
