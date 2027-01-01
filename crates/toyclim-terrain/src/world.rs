//! The world directory (`worlds/<name>/`, SPEC.md P10 outputs):
//!
//! - `heightmap.npy`: float32 `[lat][lon]`, the model's convention (`import`);
//! - `world.json`: name, mode, generator version, source (path, format, layout, FNV-1a hash),
//!   shape and hypsometry;
//! - `<name>.toml`: a schema-2 case made from a template case, with `[surface] geography`
//!   pointing at the heightmap; nothing else of the template changes.
//!
//! A generated world (`generate_world`, `toyclim world generate --seed N`) is written through the
//! same import path and adds `moment.csv` (the last moment of the history, per icosphere cell)
//! and `plates.json` (the history's save, from which it continues); its `world.json` has mode
//! `generate`, the seed, the settings, the report (land fraction target and result, height
//! range, budget) and what is missing.
//!
//! Not yet written (later stages): the sub-grid orography variance, the bare-soil albedo hint,
//! an initial vegetation map, the moments of a history before the last.

use crate::import::{self, Format, Heightmap, Layout};
use std::path::{Path, PathBuf};

pub const GENERATOR_VERSION: &str = env!("CARGO_PKG_VERSION");

/// What `import_world` was asked to do.
#[derive(Debug, Clone)]
pub struct ImportRequest {
    /// World name: letters, digits, '_' and '-'.
    pub name: String,
    pub source: PathBuf,
    pub format: Format,
    pub layout: Layout,
    /// Vertical scale and sea level (G3b; default: metres as stored, estimated for grey levels).
    pub vertical: import::Vertical,
    /// Template case (schema 2) for the world TOML.
    pub template: PathBuf,
    /// Parent directory of the world (`worlds`).
    pub worlds_dir: PathBuf,
    /// Replace an existing world of the same name.
    pub force: bool,
}

/// Paths of a written world.
#[derive(Debug, Clone)]
pub struct WorldFiles {
    pub dir: PathBuf,
    pub heightmap: PathBuf,
    pub json: PathBuf,
    pub case: PathBuf,
}

pub(crate) fn check_name(name: &str) -> Result<(), String> {
    if name.is_empty()
        || !name
            .chars()
            .all(|c| c.is_ascii_alphanumeric() || c == '_' || c == '-')
    {
        return Err(format!(
            "world name {name:?}: letters, digits, '_' and '-' only"
        ));
    }
    Ok(())
}

/// The world TOML: the template with `[surface] geography` set to `heightmap` and the
/// description naming the world. A template that fixes the ocean to Earth's observed SST or
/// covers the planet with land is refused: those belong to Earth's geography.
pub fn world_case(template: &str, name: &str, heightmap: &Path) -> Result<String, String> {
    let mut t: toml::Table = template.parse().map_err(|e| format!("template: {e}"))?;
    if t.get("schema").and_then(|v| v.as_integer()) != Some(2) {
        return Err("template: schema = 2 expected".into());
    }
    if t.get("model").and_then(|v| v.as_str()) != Some("primitive") {
        return Err("template: model = \"primitive\" expected".into());
    }
    let sfc = t
        .entry("surface")
        .or_insert_with(|| toml::Value::Table(toml::Table::new()))
        .as_table_mut()
        .ok_or("template: [surface] is not a table")?;
    for key in ["all_land", "heightmap"] {
        if sfc.contains_key(key) {
            return Err(format!(
                "template: [surface] {key} conflicts with a geography"
            ));
        }
    }
    if let Some(o) = sfc.get("ocean").and_then(|v| v.as_table()) {
        let prescribed = o.get("model").and_then(|v| v.as_str()) == Some("prescribed");
        if prescribed || o.contains_key("sst") || o.contains_key("sea_ice") {
            return Err(
                "template: a prescribed (observed) ocean does not fit another geography".into(),
            );
        }
    }
    let path = heightmap
        .to_str()
        .ok_or("heightmap path is not valid UTF-8")?;
    sfc.insert("geography".into(), toml::Value::String(path.into()));
    let old = t
        .get("description")
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .to_string();
    t.insert(
        "description".into(),
        toml::Value::String(format!(
            "World {name} (imported heightmap); from template: {old}"
        )),
    );
    let body = toml::to_string(&t).map_err(|e| e.to_string())?;
    Ok(format!(
        "# World {name}, written by `toyclim world import` (P10 G3a, toyclim-terrain \
         {GENERATOR_VERSION}).\n# The template's settings, unchanged except [surface] geography \
         and the description.\n{body}"
    ))
}

/// The `world.json` document.
pub fn world_json(req: &ImportRequest, h: &Heightmap, hash: u64) -> serde_json::Value {
    world_json_with(req, h, hash, None)
}

/// [`world_json`] with the resolved read (G3b): the format and layout actually used and the
/// vertical setting, recorded so that the world can be made again.
pub fn world_json_with(
    req: &ImportRequest,
    h: &Heightmap,
    hash: u64,
    read: Option<&import::Imported>,
) -> serde_json::Value {
    let mut j = serde_json::json!({
        "name": req.name,
        "mode": "import",
        "generator": "toyclim-terrain",
        "generator_version": GENERATOR_VERSION,
        "source": {
            "path": req.source.display().to_string(),
            "format": req.format.name(),
            "south_first": req.layout.south_first,
            "lon0": req.layout.lon0,
            "fnv1a64": format!("{hash:016x}"),
        },
        "template": req.template.display().to_string(),
        "shape": [h.nlat, h.nlon],
        "hypsometry": import::hypsometry(h),
    });
    if let Some(r) = read {
        j["source"]["format"] = r.format.name().into();
        j["source"]["south_first"] = r.layout.south_first.into();
        j["source"]["lon0"] = r.layout.lon0.into();
        j["source"]["vertical_given"] = serde_json::to_value(req.vertical).unwrap();
        j["vertical"] = serde_json::to_value(&r.vertical).unwrap();
    }
    j
}

/// Import a heightmap as a world: read, orient, write the three files.
pub fn import_world(req: &ImportRequest) -> Result<WorldFiles, String> {
    check_name(&req.name)?;
    let dir = req.worlds_dir.join(&req.name);
    if dir.exists() && !req.force {
        return Err(format!(
            "{} exists (use --force to replace it)",
            dir.display()
        ));
    }
    let read = import::read_with(&req.source, req.format, req.layout, &req.vertical)?;
    let (h, hash) = (&read.heightmap, read.hash);
    let template = std::fs::read_to_string(&req.template)
        .map_err(|e| format!("{}: {e}", req.template.display()))?;
    let files = WorldFiles {
        heightmap: dir.join("heightmap.npy"),
        json: dir.join("world.json"),
        case: dir.join(format!("{}.toml", req.name)),
        dir,
    };
    let case = world_case(&template, &req.name, &files.heightmap)?;
    std::fs::create_dir_all(&files.dir).map_err(|e| format!("{}: {e}", files.dir.display()))?;
    // a world made again must not keep the old world's history
    crate::history::remove(&files.dir)?;
    crate::fine::remove(&files.dir)?;
    toyclim_core::io::npy::write(&files.heightmap, &h.data, &[h.nlat, h.nlon])
        .map_err(|e| format!("{}: {e}", files.heightmap.display()))?;
    let json = serde_json::to_string_pretty(&world_json_with(req, h, hash, Some(&read)))
        .map_err(|e| e.to_string())?;
    std::fs::write(&files.json, json + "\n").map_err(|e| e.to_string())?;
    std::fs::write(&files.case, case).map_err(|e| e.to_string())?;
    Ok(files)
}

/// A world generated from a plate history (P10 G1, short form; `generate`).
#[derive(Debug, Clone)]
pub struct GenerateRequest {
    pub name: String,
    pub seed: u64,
    pub settings: crate::generate::GenerateSettings,
    pub template: PathBuf,
    pub worlds_dir: PathBuf,
    pub force: bool,
    pub threads: usize,
    /// Earlier moments to write as `moment_<t>.csv` \[Myr\], each with the sea level of the world's
    /// water (set at the start, kept).
    pub snapshots_myr: Vec<f64>,
    /// Keep the history's moments every so many Myr in `history/` ([`crate::history`], SPEC.md G5).
    pub history_myr: Option<f64>,
    /// Put the fine relief of the last moment in place of the heightmap ([`crate::fine`]).
    pub fine: Option<crate::fine::Fine>,
}

/// Run the history, write its last moment through the import path ([`import_world`], format
/// npy), then add to the world folder the moment as CSV (`moment.csv`, for
/// `tools/p10_plates_plot.py`), the history's save (`plates.json`, from which it continues) and,
/// in `world.json`, the seed, the settings, the report and what is missing.
pub fn generate_world(
    req: &GenerateRequest,
) -> Result<(WorldFiles, crate::generate::Report), String> {
    use crate::generate::{finish, history_each};
    use crate::history::Recorder;
    check_name(&req.name)?;
    let dir = req.worlds_dir.join(&req.name);
    if dir.exists() && !req.force {
        return Err(format!(
            "{} exists (use --force to replace it)",
            dir.display()
        ));
    }
    req.settings.check()?;
    if let Some(fine) = req.fine {
        fine.check(req.settings.level)?;
    }
    let t0 = std::time::Instant::now();
    // earlier moments, written once the folder exists
    let mut early: Vec<(f64, String)> = Vec::new();
    let (times, mut next) = (&req.snapshots_myr, 0);
    let mut recorder = match req.history_myr {
        Some(every) => Some(Recorder::new(every, req.settings.myr, req.settings.level)?),
        None => None,
    };
    let mut h = history_each(req.seed, &req.settings, req.threads, |h, step| {
        while step > 0 && next < times.len() && h.time >= times[next] - 1e-6 {
            // written now: the owners are indices of the present pieces
            let m = h.moment();
            early.push((h.time, h.moment_csv(&m)));
            next += 1;
        }
        if let Some(r) = &mut recorder {
            r.observe(h);
        }
    });
    let wall = t0.elapsed().as_secs_f64();
    let (z, nlat, nlon, m, mut report) = finish(&mut h, req.seed, &req.settings);
    // acceptance row 2 (owner's ruling 1 of question 107): the start's land fraction on the icosphere
    // and on its map, and the water kept to 1e-9; a world that misses it is not written
    if report.water_error > 1e-9 {
        return Err(format!(
            "row 2 missed: the ocean volume changed by {:.1e} of the start's",
            report.water_error
        ));
    }
    let tol = crate::generate::LAND_TOLERANCE;
    for (what, f) in [
        ("icosphere", report.start_land_icosphere),
        ("heightmap", report.start_land_heightmap),
    ] {
        if (f - report.land_target).abs() > tol {
            return Err(format!(
                "row 2 missed: land fraction of the start {f:.4} on the {what}, target {} ± {tol}{}",
                report.land_target,
                report
                    .land_reason
                    .as_ref()
                    .map(|r| format!(" ({r})"))
                    .unwrap_or_default()
            ));
        }
    }
    std::fs::create_dir_all(&req.worlds_dir).map_err(|e| e.to_string())?;
    let source = req.worlds_dir.join(format!(".{}.generated.npy", req.name));
    toyclim_core::io::npy::write(&source, &z, &[nlat, nlon])
        .map_err(|e| format!("{}: {e}", source.display()))?;
    let files = import_world(&ImportRequest {
        name: req.name.clone(),
        source: source.clone(),
        format: Format::Npy,
        layout: Layout::default(),
        vertical: import::Vertical::default(),
        template: req.template.clone(),
        worlds_dir: req.worlds_dir.clone(),
        force: req.force,
    });
    let _ = std::fs::remove_file(&source);
    let files = files?;
    h.write_moment_csv(&m, &files.dir.join("moment.csv"))
        .map_err(|e| e.to_string())?;
    for (t, csv) in &early {
        std::fs::write(files.dir.join(format!("moment_{t:.0}.csv")), csv)
            .map_err(|e| e.to_string())?;
    }
    let save = serde_json::to_string(&h.save()).map_err(|e| e.to_string())?;
    std::fs::write(files.dir.join("plates.json"), save).map_err(|e| e.to_string())?;
    let mut json: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(&files.json).map_err(|e| e.to_string())?)
            .map_err(|e| e.to_string())?;
    json["mode"] = "generate".into();
    json["source"] = serde_json::json!({
        "generator": "plate history (P10 G1, short form)",
        "seed": req.seed,
        "settings": req.settings,
        "history_wall_s": wall,
        "threads": req.threads,
    });
    if let Some(every) = req.history_myr {
        json["source"]["history_every_myr"] = every.into();
    }
    json["report"] = serde_json::to_value(&report).map_err(|e| e.to_string())?;
    std::fs::write(
        &files.json,
        serde_json::to_string_pretty(&json).map_err(|e| e.to_string())? + "\n",
    )
    .map_err(|e| e.to_string())?;
    let case = std::fs::read_to_string(&files.case).map_err(|e| e.to_string())?;
    std::fs::write(
        &files.case,
        case.replacen(
            "written by `toyclim world import`",
            &format!("generated by `toyclim world generate --seed {}`", req.seed),
            1,
        ),
    )
    .map_err(|e| e.to_string())?;
    // last: if this fails (a full disk), the world itself is complete
    if let Some(r) = recorder {
        r.finish(&h, req.seed).write(&files.dir)?;
    }
    if let Some(fine) = req.fine {
        crate::fine::refine_world(&files, &mut report, fine, req.threads)?;
    }
    Ok((files, report))
}
