//! The world directory (`worlds/<name>/`, SPEC.md P10 outputs):
//!
//! - `heightmap.npy`: float32 `[lat][lon]`, the model's convention (`import`);
//! - `world.json`: name, mode, generator version, source (path, format, layout, FNV-1a hash),
//!   shape and hypsometry;
//! - `<name>.toml`: a schema-2 case made from a template case, with `[surface] geography`
//!   pointing at the heightmap; nothing else of the template changes.
//!
//! Not yet written (later stages): the sub-grid orography variance, the bare-soil albedo hint,
//! an initial vegetation map, saved moments of a history.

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

fn check_name(name: &str) -> Result<(), String> {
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
    serde_json::json!({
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
    })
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
    let (h, hash) = import::read(&req.source, req.format, req.layout)?;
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
    toyclim_core::io::npy::write(&files.heightmap, &h.data, &[h.nlat, h.nlon])
        .map_err(|e| format!("{}: {e}", files.heightmap.display()))?;
    let json =
        serde_json::to_string_pretty(&world_json(req, &h, hash)).map_err(|e| e.to_string())?;
    std::fs::write(&files.json, json + "\n").map_err(|e| e.to_string())?;
    std::fs::write(&files.case, case).map_err(|e| e.to_string())?;
    Ok(files)
}
