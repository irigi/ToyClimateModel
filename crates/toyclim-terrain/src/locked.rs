//! A tidally locked case for an existing world: the star stands for good over a chosen longitude
//! (docs/plans/star-overhead.md, step 1; the viewer's page "Locked world").
//!
//! The case is the template `locked_world.toml` with the star, the orbit, the world's heightmap and the sea's depth put
//! in. It goes into the world's folder under a name of its own; the world's own case is not touched. Without tilt the
//! star stands over the equator: of the place chosen only the longitude can be used, and the case says so.

use std::path::{Path, PathBuf};
use toyclim_core::system::derive::{instellation, orbital_period, SOLAR_CONSTANT};
use toyclim_core::system::star::Star;

const TEMPLATE: &str = include_str!("locked_world.toml");

/// Supported light \[W m⁻²\] and black-body temperature \[K\] (SPEC.md P-5; the light there in shares of Earth's).
pub const LIGHT: (f64, f64) = (0.3 * SOLAR_CONSTANT, 1.5 * SOLAR_CONSTANT);
pub const T_EFF: (f64, f64) = (2500.0, 7000.0);
/// Shortest rotation supported \[s\] (SPEC.md P-5).
const SHORTEST_DAY: f64 = 6.0 * 3600.0;
/// Where our absorption of starlight was fitted beside the Sun \[K\] (docs/progress/P7.md, 2026-12-16).
pub const FITTED: (f64, f64) = (3000.0, 3400.0);

/// A star the page offers.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum StarChoice {
    /// The Sun's measured spectrum (TSIS-1 HSRS), in git.
    Sun,
    /// TRAPPIST-1: a computed spectrum (BT-Settl, 2600 K); its file is not in git.
    Trappist1,
    /// AD Leo: a measured spectrum, not in git. Cannot be used: no published luminosity and mass are on record here.
    AdLeo,
    /// A black body; luminosity and mass in solar units.
    BlackBody {
        t_eff: f64,
        luminosity: f64,
        mass: f64,
    },
}

/// The black body the page starts with: the 3000 K star of Kopparapu et al. (2017), ApJ 845, 5, Table 1
/// (docs/papers/haqq_misra2018.md).
pub const BLACK_BODY: StarChoice = StarChoice::BlackBody {
    t_eff: 3000.0,
    luminosity: 0.00183,
    mass: 0.143,
};

impl StarChoice {
    /// What it is, as the page and the case name it.
    pub fn title(&self) -> String {
        match self {
            StarChoice::Sun => "Sun, measured (TSIS-1)".into(),
            StarChoice::Trappist1 => "TRAPPIST-1, computed spectrum (BT-Settl, 2600 K)".into(),
            StarChoice::AdLeo => "AD Leo, measured".into(),
            StarChoice::BlackBody { t_eff, .. } => format!("Black body, {t_eff} K"),
        }
    }

    /// For file names.
    pub fn id(&self) -> String {
        match self {
            StarChoice::Sun => "sun".into(),
            StarChoice::Trappist1 => "trappist1".into(),
            StarChoice::AdLeo => "adleo".into(),
            StarChoice::BlackBody { t_eff, .. } => format!("blackbody{t_eff:.0}"),
        }
    }

    /// Its spectrum file, relative to the repository.
    pub fn spectrum(&self) -> Option<&'static str> {
        match self {
            StarChoice::Sun => Some("cases/data/spectra/sun_tsis1_hsrs.txt"),
            StarChoice::Trappist1 => Some("reference/spectra/trappist1_btsettl_2600.txt"),
            StarChoice::AdLeo => Some("reference/spectra/adleo.txt"),
            StarChoice::BlackBody { .. } => None,
        }
    }

    /// Why it cannot be chosen, whatever files are there.
    pub fn blocked(&self) -> Option<&'static str> {
        matches!(self, StarChoice::AdLeo).then_some(
            "needs a published luminosity and mass, cited in the case; none is on record yet",
        )
    }

    /// Light the page starts with \[W m⁻²\]: Earth's, THAI Hab 1's, and that of the 3000 K star's planet (0.955 of
    /// Earth's, same table as [`BLACK_BODY`]).
    pub fn usual_light(&self) -> f64 {
        match self {
            StarChoice::Sun => SOLAR_CONSTANT,
            StarChoice::Trappist1 | StarChoice::AdLeo => 900.0,
            StarChoice::BlackBody { .. } => (0.955 * SOLAR_CONSTANT).round(),
        }
    }

    /// The star for the case.
    fn star(&self) -> Result<Star, String> {
        if let Some(why) = self.blocked() {
            return Err(format!("{}: {why}", self.title()));
        }
        let mut s = match *self {
            StarChoice::Sun => Star::sun(),
            StarChoice::BlackBody {
                t_eff,
                luminosity,
                mass,
            } => Star {
                t_eff,
                luminosity,
                mass,
                spectrum: None,
            },
            _ => Star::trappist1(),
        };
        s.validate()?;
        if !(T_EFF.0..=T_EFF.1).contains(&s.t_eff) {
            return Err(format!(
                "star temperature {} K: {} to {} K are supported",
                s.t_eff, T_EFF.0, T_EFF.1
            ));
        }
        s.spectrum = self.spectrum().map(String::from);
        Ok(s)
    }

    /// Whether its light lies where our absorption of starlight was fitted.
    pub fn inside_fit(&self) -> bool {
        match *self {
            StarChoice::Sun => true,
            StarChoice::Trappist1 => false,
            StarChoice::AdLeo => true,
            StarChoice::BlackBody { t_eff, .. } => {
                (FITTED.0..=FITTED.1).contains(&t_eff) || (t_eff - 5772.0).abs() < 1.0
            }
        }
    }
}

/// How deep the sea is.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Sea {
    /// 1 m, as the UM in THAI (Sergeev et al. 2022, Planet. Sci. J. 3, 212, Table 2).
    Quick,
    Deep,
}

impl Sea {
    pub fn depth_m(self) -> f64 {
        match self {
            Sea::Quick => 1.0,
            Sea::Deep => 50.0,
        }
    }
}

/// What the page asks for.
#[derive(Debug, Clone, PartialEq)]
pub struct Locked {
    /// The place clicked \[degrees\]; the star stands over its longitude, on the equator.
    pub lat: f64,
    pub lon: f64,
    pub star: StarChoice,
    /// Light at the planet \[W m⁻²\].
    pub light: f64,
    pub sea: Sea,
}

/// Distance \[AU\] and year \[s\] (the rotation too) of a planet that gets `light` from `star`.
pub fn orbit(star: &StarChoice, light: f64) -> Result<(f64, f64), String> {
    let s = star.star()?;
    if !(LIGHT.0..=LIGHT.1).contains(&light) {
        return Err(format!(
            "light {light} W/m²: {:.0} to {:.0} W/m² are supported",
            LIGHT.0, LIGHT.1
        ));
    }
    let a = (instellation(&s, 1.0) / light).sqrt();
    let year = orbital_period(&s, a);
    if year < SHORTEST_DAY {
        return Err(format!(
            "the planet would turn once in {:.1} h; 6 h is the shortest supported",
            year / 3600.0
        ));
    }
    Ok((a, year))
}

/// How high the star stands at the place \[degrees above the horizon\], with the star over its longitude.
pub fn star_height(lat: f64) -> f64 {
    90.0 - lat.abs()
}

fn place(lat: f64, lon: f64) -> String {
    format!(
        "{:.1}° {}, {:.1}° E",
        lat.abs(),
        if lat < 0.0 { "S" } else { "N" },
        lon.rem_euclid(360.0)
    )
}

impl Locked {
    /// The case for the world `world` with its map at `geography`, both as text. `base`: put before the spectrum's path
    /// (empty: relative to the repository).
    pub fn case(&self, world: &str, geography: &str, base: &Path) -> Result<String, String> {
        if !(self.lat.abs() <= 90.0 && self.lon.is_finite()) {
            return Err("the place needs a latitude from -90 to 90 and a longitude".into());
        }
        let (a, year) = orbit(&self.star, self.light)?;
        let mut star = self.star.star()?;
        star.spectrum = star
            .spectrum
            .map(|s| base.join(s).to_string_lossy().into_owned());
        let lon = self.lon.rem_euclid(360.0);
        let mut t: toml::Table = TEMPLATE
            .parse()
            .map_err(|e| format!("locked_world.toml: {e}"))?;
        let what = format!(
            "{world} as a tidally locked planet: star over 0° N, {lon:.1}° E; {}; {} W/m²; {} m sea",
            self.star.title(),
            self.light,
            self.sea.depth_m()
        );
        t.insert("description".into(), what.clone().into());
        t.insert(
            "star".into(),
            toml::Value::try_from(&star).map_err(|e| e.to_string())?,
        );
        let mut o = toml::Table::new();
        for (k, v) in [
            ("semi_major_axis", a),
            ("eccentricity", 0.0),
            ("obliquity", 0.0),
            ("substellar_lon", lon),
        ] {
            o.insert(k.into(), v.into());
        }
        o.insert("spin".into(), "synchronous".into());
        o.insert("months".into(), vec!["all"].into());
        t.insert("orbit".into(), o.into());
        let sea = t["surface"].as_table_mut().ok_or("template: [surface]")?;
        sea.insert("geography".into(), geography.into());
        sea["ocean"]
            .as_table_mut()
            .ok_or("template: [surface.ocean]")?
            .insert("mixed_layer_depth".into(), self.sea.depth_m().into());
        let source = match self.star {
            StarChoice::Sun => "nominal solar values",
            StarChoice::Trappist1 => {
                "luminosity and mass: Agol et al. (2021), Planet. Sci. J. 2, 1, Table 7"
            }
            _ => "temperature, luminosity and mass as typed",
        };
        let body = toml::to_string(&t).map_err(|e| e.to_string())?;
        Ok(format!(
            "# {what}.\n\
             # Written by the viewer's page \"Locked world\" (docs/plans/star-overhead.md). For information, not a benchmark.\n\
             # Place chosen: {}. Without tilt the star stands over the equator only, so the star is {:.0}° above the\n\
             # horizon there.\n\
             # Star: {source}. The distance follows from the light; the year, which is also the rotation, is {:.2} days.\n\
             # Physics: the program's defaults and three repairs of the work on the Earth (roughness of a smooth sea,\n\
             # evaporation of falling rain, smoothing that keeps the energy).\n{body}",
            place(self.lat, lon),
            star_height(self.lat),
            year / 86400.0,
        ))
    }

    /// The file's name without ending.
    fn stem(&self, world: &str) -> String {
        format!(
            "{world}_locked_{:.0}E_{}_{:.0}W_{:.0}m",
            self.lon.rem_euclid(360.0).round() % 360.0,
            self.star.id(),
            self.light,
            self.sea.depth_m()
        )
    }

    /// Write the case into the world's folder; its path. A file of that name with other contents is kept: the new one
    /// gets a number. `root` is the repository: a world under it is named relative to it, as every case of ours. For
    /// another, the paths are written in full; `data` is then the folder the star's spectrum is under (the repository, or
    /// the viewer's data root).
    pub fn write(&self, world: &World, root: &Path, data: &Path) -> Result<PathBuf, String> {
        let inside = world.heightmap.strip_prefix(root).ok();
        let base = if inside.is_some() {
            Path::new("")
        } else {
            data
        };
        let geography = inside.unwrap_or(&world.heightmap);
        let text = self.case(
            &world.name,
            geography.to_str().ok_or("the map's path is not UTF-8")?,
            base,
        )?;
        let err = |p: &Path, e: std::io::Error| format!("{}: {e}", p.display());
        std::fs::create_dir_all(&world.dir).map_err(|e| err(&world.dir, e))?;
        let stem = self.stem(&world.name);
        for k in 1.. {
            let name = match k {
                1 => format!("{stem}.toml"),
                _ => format!("{stem}_{k}.toml"),
            };
            let path = world.dir.join(name);
            match std::fs::read_to_string(&path) {
                Ok(old) if old == text => return Ok(path),
                Ok(_) => continue,
                Err(e) if e.kind() == std::io::ErrorKind::NotFound => {
                    std::fs::write(&path, text).map_err(|e| err(&path, e))?;
                    return Ok(path);
                }
                Err(e) => return Err(err(&path, e)),
            }
        }
        unreachable!()
    }
}

/// A world on disk.
#[derive(Debug, Clone, PartialEq)]
pub struct World {
    pub name: String,
    pub heightmap: PathBuf,
    /// Where its cases go. A bare map (`worlds/testworld.npy`) gets the folder of its name.
    pub dir: PathBuf,
}

/// The worlds in a folder, by name: `<name>/heightmap.npy`, and bare maps `<name>.npy`.
pub fn worlds_in(folder: &Path) -> Vec<World> {
    let mut out: Vec<World> = std::fs::read_dir(folder)
        .into_iter()
        .flatten()
        .flatten()
        .filter_map(|e| {
            let p = e.path();
            let name = p.file_stem()?.to_str()?.to_string();
            if name.starts_with('.') {
                return None;
            }
            if p.is_dir() {
                let heightmap = p.join("heightmap.npy");
                let name = p.file_name()?.to_str()?.to_string();
                return heightmap.is_file().then_some(World {
                    name,
                    heightmap,
                    dir: p,
                });
            }
            (p.extension()? == "npy").then(|| World {
                dir: folder.join(&name),
                name,
                heightmap: p,
            })
        })
        .collect();
    out.sort_by(|a, b| (&a.name, &a.heightmap).cmp(&(&b.name, &b.heightmap)));
    out
}

#[cfg(test)]
#[path = "locked_tests.rs"]
mod tests;
