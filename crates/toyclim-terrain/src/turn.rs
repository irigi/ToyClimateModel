//! A turned world: an existing world whose chosen place lies on the equator, so that the star of a tidally locked planet
//! without tilt can stand over it (docs/plans/star-overhead.md, step 2; `toyclim world turn`, and the viewer's page
//! "Locked world").
//!
//! The place moves along its own meridian. Each new pixel takes the nearest old pixel: blending would invent heights and
//! drown or raise coasts. The result is another planet, not the old one seen from elsewhere: other land comes to lie at
//! the poles. A new world is written; the old one is not touched. Its plate history, moments and relief files are not
//! turned and not copied.

use crate::import::{self, Heightmap};
use crate::locked::World;
use crate::world::{check_name, world_case, WorldFiles, GENERATOR_VERSION};
use serde_json::{json, Value};
use std::path::{Path, PathBuf};

/// Coarsest step of a turned map: 0.25°.
const ROWS: usize = 720;
/// Template of a world that has no case of its own.
const TEMPLATE: &str = "cases/worlds/testworld_t21.toml";
const METHOD: &str = "the place moves along its meridian to the equator; each new pixel takes the nearest old pixel; \
                      0.25 degrees, or the old map's step if finer";

/// What `turn_world` is asked to do.
#[derive(Debug, Clone)]
pub struct TurnRequest {
    pub source: World,
    /// The place that comes to the equator \[degrees\]; its longitude stays.
    pub lat: f64,
    pub lon: f64,
    pub name: String,
    /// Template case; none: the old world's own case, else the committed test world's.
    pub template: Option<PathBuf>,
    pub worlds_dir: PathBuf,
    /// Replace a turned world of that name (no other).
    pub force: bool,
    /// Files under this folder are named relative to it in what is written (the repository).
    pub root: PathBuf,
}

/// The heights after the turn: nearest pixel, `nlat` × `nlon`.
pub fn sample(h: &Heightmap, lat: f64, lon: f64, nlat: usize, nlon: usize) -> Heightmap {
    let (sin, cos) = lat.to_radians().sin_cos();
    let lon0 = lon.to_radians();
    let tau = std::f64::consts::TAU;
    let mut data = Vec::with_capacity(nlat * nlon);
    for r in 0..nlat {
        let phi = ((0.5 - (r as f64 + 0.5) / nlat as f64) * 180.0).to_radians();
        for c in 0..nlon {
            // x towards (0°, lon), y east of it, z north; the old place is at (cos lat, 0, sin lat), the new at (1, 0, 0)
            let l = (c as f64 + 0.5) / nlon as f64 * tau - lon0;
            let (x, y, z) = (phi.cos() * l.cos(), phi.cos() * l.sin(), phi.sin());
            let (xo, zo) = (cos * x - sin * z, sin * x + cos * z);
            let row = (0.5 - zo.atan2(xo.hypot(y)).to_degrees() / 180.0) * h.nlat as f64;
            let col = (y.atan2(xo) + lon0).rem_euclid(tau) / tau * h.nlon as f64;
            data.push(h.data[(row as usize).min(h.nlat - 1) * h.nlon + col as usize % h.nlon]);
        }
    }
    Heightmap { data, nlat, nlon }
}

/// [`sample`] at 0.25°, or the old map's step if that is finer. A turn by 0° is the old map itself.
pub fn turned(h: &Heightmap, lat: f64, lon: f64) -> Heightmap {
    if lat == 0.0 {
        return h.clone();
    }
    let (nlat, nlon) = (h.nlat.max(ROWS), h.nlon.max(2 * ROWS));
    sample(h, lat, lon, nlat, nlon)
}

/// What to say when the turned map is cut finer than the old one (`rows`: the old map's), else nothing.
pub fn cut_note(rows: usize, lat: f64) -> Option<String> {
    (rows < ROWS && lat != 0.0).then(|| {
        format!(
            "The old map has steps of {:.2}°, the new one 0.25°. Cutting a map finer changes the land share of the \
             model's cells by itself, without any turn: by 0.016 to 0.027 rms at T21 on our test maps (question 461).",
            180.0 / rows as f64
        )
    })
}

/// A world named on the command line: its folder, its map, or its name in `worlds_dir`.
pub fn find_world(what: &Path, worlds_dir: &Path) -> Result<World, String> {
    let stem = |p: &Path| p.file_stem().and_then(|s| s.to_str()).map(String::from);
    let bare = worlds_dir.join(format!("{}.npy", what.display()));
    for p in [what.to_path_buf(), worlds_dir.join(what), bare] {
        let heightmap = p.join("heightmap.npy");
        if heightmap.is_file() {
            let name = std::path::absolute(&p)
                .ok()
                .and_then(|a| a.file_name().and_then(|s| s.to_str()).map(String::from));
            let name = name.ok_or_else(|| format!("{}: a folder with a name", p.display()))?;
            return Ok(World {
                name,
                heightmap,
                dir: p,
            });
        }
        if p.is_file() && p.extension().is_some_and(|e| e == "npy") {
            let name = stem(&p).ok_or_else(|| format!("{}: the name is not UTF-8", p.display()))?;
            // a folder's own map belongs to the world of the folder
            return match (name.as_str(), p.parent()) {
                ("heightmap", Some(d)) => find_world(d, worlds_dir),
                _ => Ok(World {
                    dir: p.with_extension(""),
                    name,
                    heightmap: p,
                }),
            };
        }
    }
    Err(format!(
        "no world {} (a folder with heightmap.npy, a .npy map, or a name in {})",
        what.display(),
        worlds_dir.display()
    ))
}

fn hash_of(map: &Path) -> Result<String, String> {
    let bytes = std::fs::read(map).map_err(|e| format!("{}: {e}", map.display()))?;
    Ok(format!("{:016x}", import::fnv1a64(&bytes)))
}

fn read_json(p: &Path) -> Result<Value, String> {
    let text = std::fs::read_to_string(p).map_err(|e| format!("{}: {e}", p.display()))?;
    serde_json::from_str(&text).map_err(|e| format!("{}: {e}", p.display()))
}

fn place(lat: f64, lon: f64) -> String {
    format!(
        "{:.1}° {}, {:.1}° E",
        lat.abs(),
        if lat < 0.0 { "S" } else { "N" },
        lon
    )
}

/// Whether the world in `dir` may be replaced: with `force`, a turned world only. Another turn than the one it holds also
/// needs a folder without other files: cases made for the old map would run on the new one.
fn may_replace(dir: &Path, req: &TurnRequest, lon: f64, hash: &str) -> Result<(), String> {
    let at = dir.display();
    if !req.force {
        return Err(format!("{at} exists (--force replaces a turned world)"));
    }
    let j = read_json(&dir.join("world.json")).unwrap_or(Value::Null);
    if j["mode"] != "turn" {
        return Err(format!("{at} is not a turned world; it is not replaced"));
    }
    if is_turn(&j, req.lat, lon, hash) {
        return Ok(());
    }
    let own = ["heightmap.npy", "world.json", &format!("{}.toml", req.name)];
    let other = std::fs::read_dir(dir)
        .map_err(|e| format!("{at}: {e}"))?
        .flatten()
        .map(|e| e.file_name().to_string_lossy().into_owned())
        .find(|n| !own.contains(&n.as_str()));
    match other {
        Some(n) => Err(format!(
            "{at} holds {n}, made for another turn; it is not replaced"
        )),
        None => Ok(()),
    }
}

/// Whether a `world.json` records this turn of the map with this hash.
fn is_turn(j: &Value, lat: f64, lon: f64, hash: &str) -> bool {
    j["mode"] == "turn"
        && j["turn"]["lat"] == lat
        && j["turn"]["lon"] == lon
        && j["source"]["fnv1a64"] == hash
}

/// Write the turned world: `heightmap.npy`, `world.json` (mode "turn": place, method, the old map's hash, the old
/// `world.json`) and the world's case.
pub fn turn_world(req: &TurnRequest) -> Result<WorldFiles, String> {
    check_name(&req.name)?;
    if !(req.lat.abs() <= 90.0 && req.lon.is_finite()) {
        return Err("the place needs a latitude from -90 to 90 and a longitude".into());
    }
    let lon = req.lon.rem_euclid(360.0);
    let told = |p: &Path| -> String {
        let p = p.strip_prefix(&req.root).unwrap_or(p);
        p.display().to_string()
    };
    let dir = req.worlds_dir.join(&req.name);
    if req.name == req.source.name {
        return Err(format!("{}: the turned world needs another name", req.name));
    }
    if req.worlds_dir.join(format!("{}.npy", req.name)).exists() {
        return Err(format!("{}: a map of that name exists", req.name));
    }
    let map = &req.source.heightmap;
    let hash = hash_of(map)?;
    if dir.exists() {
        may_replace(&dir, req, lon, &hash)?;
    }
    let (data, nlat, nlon) = toyclim_core::io::heightmap::read(map)?;
    let old = Heightmap { data, nlat, nlon };
    let record = req.source.dir.join("world.json");
    let old_json = if record.is_file() {
        read_json(&record)?
    } else {
        Value::Null
    };
    let template = match &req.template {
        Some(t) => t.clone(),
        None => {
            let own = req.source.dir.join(format!("{}.toml", req.source.name));
            if own.is_file() {
                own
            } else {
                req.root.join(TEMPLATE)
            }
        }
    };
    let text =
        std::fs::read_to_string(&template).map_err(|e| format!("{}: {e}", template.display()))?;
    let h = turned(&old, req.lat, lon);
    let files = WorldFiles {
        heightmap: dir.join("heightmap.npy"),
        json: dir.join("world.json"),
        case: dir.join(format!("{}.toml", req.name)),
        dir,
    };
    let at = place(req.lat, lon);
    let case = world_case(&text, &req.name, Path::new(&told(&files.heightmap)))?;
    let case = crate::edit::relabel_case(
        &case,
        "`toyclim world turn`",
        &format!("{} turned: {at} now on the equator", req.source.name),
    )?;
    let json = json!({
        "name": req.name,
        "mode": "turn",
        "generator": "toyclim-terrain",
        "generator_version": GENERATOR_VERSION,
        "turn": { "lat": req.lat, "lon": lon, "method": METHOD },
        "source": {
            "name": req.source.name,
            "heightmap": told(map),
            "fnv1a64": hash,
            "shape": [nlat, nlon],
            "hypsometry": import::hypsometry(&old),
            "world_json": old_json,
        },
        "not_turned": "plate history, moments, plates.json and relief files stay with the old world",
        "template": told(&template),
        "shape": [h.nlat, h.nlon],
        "hypsometry": import::hypsometry(&h),
        "remake": format!("toyclim world turn --remake {}", told(&files.json)),
    });
    let json = serde_json::to_string_pretty(&json).map_err(|e| e.to_string())? + "\n";
    let err = |p: &Path, e: String| format!("{}: {e}", p.display());
    // whole or not at all: written beside, then moved into place
    let part = req.worlds_dir.join(format!(".{}.part", req.name));
    let _ = std::fs::remove_dir_all(&part);
    std::fs::create_dir_all(&part).map_err(|e| err(&part, e.to_string()))?;
    let write = || -> Result<(), String> {
        let at = |p: &Path| part.join(p.file_name().expect("the world's files have names"));
        toyclim_core::io::npy::write(&at(&files.heightmap), &h.data, &[h.nlat, h.nlon])
            .map_err(|e| err(&files.heightmap, e.to_string()))?;
        std::fs::write(at(&files.json), json).map_err(|e| err(&files.json, e.to_string()))?;
        std::fs::write(at(&files.case), case).map_err(|e| err(&files.case, e.to_string()))?;
        if !files.dir.exists() {
            return std::fs::rename(&part, &files.dir).map_err(|e| err(&files.dir, e.to_string()));
        }
        for p in [&files.heightmap, &files.json, &files.case] {
            std::fs::rename(at(p), p).map_err(|e| err(p, e.to_string()))?;
        }
        Ok(())
    };
    let done = write();
    let _ = std::fs::remove_dir_all(&part);
    done?;
    Ok(files)
}

/// The request recorded in a turned world's `world.json`, to make it again; the old map's hash must still match.
pub fn remake_request(
    world_json: &Path,
    worlds_dir: Option<PathBuf>,
) -> Result<TurnRequest, String> {
    let j = read_json(world_json)?;
    if j["mode"] != "turn" {
        return Err(format!(
            "{}: not a turned world (mode {})",
            world_json.display(),
            j["mode"]
        ));
    }
    let text = |v: &Value, what: &str| -> Result<String, String> {
        v.as_str()
            .map(String::from)
            .ok_or_else(|| format!("{}: no {what}", world_json.display()))
    };
    let number = |k: &str| -> Result<f64, String> {
        j["turn"][k]
            .as_f64()
            .ok_or_else(|| format!("{}: no {k}", world_json.display()))
    };
    let map = PathBuf::from(text(&j["source"]["heightmap"], "source")?);
    let (got, want) = (hash_of(&map)?, text(&j["source"]["fnv1a64"], "hash")?);
    if got != want {
        return Err(format!(
            "the old map {} changed (hash {got}, recorded {want})",
            map.display()
        ));
    }
    Ok(TurnRequest {
        source: find_world(&map, Path::new(""))?,
        lat: number("lat")?,
        lon: number("lon")?,
        name: text(&j["name"], "name")?,
        template: Some(text(&j["template"], "template")?.into()),
        worlds_dir: worlds_dir.map_or_else(|| crate::edit::worlds_dir_of(world_json), Ok)?,
        force: true,
        // the working directory: the same names as when it was made from there
        root: std::env::current_dir().map_err(|e| e.to_string())?,
    })
}

/// The viewer's turn: a name from the place, next to the old world. The same turn of the same map is made once; a name
/// taken by anything else gets a number.
pub fn turn_beside(source: &World, lat: f64, lon: f64, root: &Path) -> Result<WorldFiles, String> {
    let lon = lon.rem_euclid(360.0);
    let clean: String = source
        .name
        .chars()
        .map(|c| {
            if c.is_ascii_alphanumeric() || "_-".contains(c) {
                c
            } else {
                '_'
            }
        })
        .collect();
    let stem = format!(
        "{clean}_turned_{:.0}{}_{:.0}E",
        lat.abs(),
        if lat < 0.0 { "S" } else { "N" },
        lon.round() % 360.0
    );
    let worlds_dir = source.dir.parent().ok_or("the world has no folder")?;
    let hash = hash_of(&source.heightmap)?;
    for k in 1.. {
        let name = match k {
            1 => stem.clone(),
            _ => format!("{stem}_{k}"),
        };
        if worlds_dir.join(format!("{name}.npy")).exists() {
            continue;
        }
        let dir = worlds_dir.join(&name);
        if !dir.exists() {
            return turn_world(&TurnRequest {
                source: source.clone(),
                lat,
                lon,
                name,
                template: None,
                worlds_dir: worlds_dir.into(),
                force: false,
                root: root.into(),
            });
        }
        let files = WorldFiles {
            heightmap: dir.join("heightmap.npy"),
            json: dir.join("world.json"),
            case: dir.join(format!("{name}.toml")),
            dir,
        };
        let same = read_json(&files.json).is_ok_and(|j| is_turn(&j, lat, lon, &hash));
        if same && files.heightmap.is_file() && files.case.is_file() {
            return Ok(files);
        }
    }
    unreachable!()
}

#[cfg(test)]
#[path = "turn_tests.rs"]
mod tests;
