//! `LockedWorld`: the worlds, the stars and the case writer of the viewer's page "Locked world"
//! (docs/plans/star-overhead.md, step 1). A thin wrapper over [`toyclim_terrain::locked`].

use crate::{rf_image, rgba_image};
use godot::classes::Image;
use godot::prelude::*;
use std::path::{Path, PathBuf};
use toyclim_core::atlas::{surface, Relief};
use toyclim_terrain::locked::{
    orbit, star_height, worlds_in, Locked, Sea, StarChoice, World, BLACK_BODY, LIGHT, T_EFF,
};
use toyclim_terrain::turn::turn_beside;

const RECIPE: &str = "tools/star_spectra.py";

/// One world, to be made a tidally locked planet.
#[derive(GodotClass)]
#[class(init, base = RefCounted)]
pub struct LockedWorld {
    base: Base<RefCounted>,
    root: PathBuf,
    world: Option<World>,
    /// Rows of its map.
    rows: usize,
    error: String,
}

/// A number from a field of the page to seven digits, without the binary dust of its steps (0.00183, not
/// 0.0018300000000000002).
fn typed(x: f64) -> f64 {
    format!("{x:.6e}").parse().unwrap_or(x)
}

fn number(d: &VarDictionary, key: &str) -> Result<f64, String> {
    d.get(key)
        .and_then(|v| v.try_to::<f64>().ok())
        .map(typed)
        .ok_or_else(|| format!("{key}: a number is needed"))
}

fn star_of(d: &VarDictionary) -> Result<StarChoice, String> {
    let id = d.get("star").map(|v| v.to_string()).unwrap_or_default();
    Ok(match id.as_str() {
        "sun" => StarChoice::Sun,
        "trappist1" => StarChoice::Trappist1,
        "adleo" => StarChoice::AdLeo,
        "blackbody" => StarChoice::BlackBody {
            t_eff: number(d, "t_eff")?,
            luminosity: number(d, "luminosity")?,
            mass: number(d, "mass")?,
        },
        _ => return Err(format!("no star \"{id}\"")),
    })
}

impl LockedWorld {
    /// The folder the star's spectrum is under: the repository, else the data root. Without the file: what is missing.
    fn data_for(&self, star: &StarChoice) -> Result<PathBuf, String> {
        let Some(file) = star.spectrum() else {
            return Ok(self.root.clone());
        };
        [Some(self.root.clone()), crate::data_root()]
            .into_iter()
            .flatten()
            .find(|d| d.join(file).is_file())
            .ok_or_else(|| format!("file missing: {file} (made by {RECIPE})"))
    }

    fn asked(&self, d: &VarDictionary) -> Result<Locked, String> {
        Ok(Locked {
            lat: number(d, "lat")?,
            lon: number(d, "lon")?,
            star: star_of(d)?,
            light: number(d, "light")?,
            sea: if number(d, "sea")? == Sea::Deep.depth_m() {
                Sea::Deep
            } else {
                Sea::Quick
            },
        })
    }

    fn relief(&self, width: i64, height: i64) -> Option<Relief> {
        let w = self.world.as_ref()?;
        Relief::from_file(&w.heightmap, width.max(2) as usize, height.max(2) as usize).ok()
    }
}

#[godot_api]
impl LockedWorld {
    /// The repository's folder: names in the cases are relative to it.
    #[func]
    fn set_root(&mut self, root: GString) {
        self.root = PathBuf::from(root.to_string());
    }

    /// The worlds in a folder: {name, heightmap}.
    #[func]
    fn list_worlds(&self, folder: GString) -> Array<VarDictionary> {
        worlds_in(Path::new(&folder.to_string()))
            .into_iter()
            .map(|w| {
                let mut d = VarDictionary::new();
                d.set("name", w.name.as_str());
                d.set("heightmap", w.heightmap.to_string_lossy().as_ref());
                d
            })
            .collect()
    }

    /// Open a world by its map in `folder`. False on an error.
    #[func]
    fn open(&mut self, folder: GString, heightmap: GString) -> bool {
        self.error.clear();
        self.world = None;
        let map = PathBuf::from(heightmap.to_string());
        let found = worlds_in(Path::new(&folder.to_string()))
            .into_iter()
            .find(|w| w.heightmap == map);
        let checked = found
            .ok_or_else(|| format!("no world with the map {heightmap}"))
            .and_then(|w| {
                toyclim_core::io::heightmap::read(&w.heightmap).map(|(_, nlat, _)| (w, nlat))
            });
        match checked {
            Ok((w, nlat)) => {
                self.world = Some(w);
                self.rows = nlat;
            }
            Err(e) => self.error = e,
        }
        self.world.is_some()
    }

    /// Rows of the world's map.
    #[func]
    fn get_rows(&self) -> i64 {
        self.rows as i64
    }

    #[func]
    fn get_name(&self) -> GString {
        GString::from(self.world.as_ref().map_or("", |w| w.name.as_str()))
    }

    #[func]
    fn get_last_error(&self) -> GString {
        GString::from(self.error.as_str())
    }

    /// The stars in the page's order: {id, title, reason (why it cannot be chosen, or empty), light \[W m⁻²\]}; the black
    /// body also {t_eff, luminosity, mass}.
    #[func]
    fn get_stars(&self) -> Array<VarDictionary> {
        [
            ("sun", StarChoice::Sun),
            ("trappist1", StarChoice::Trappist1),
            ("adleo", StarChoice::AdLeo),
            ("blackbody", BLACK_BODY),
        ]
        .into_iter()
        .map(|(id, s)| {
            let mut d = VarDictionary::new();
            let why: Vec<String> = s
                .blocked()
                .map(String::from)
                .into_iter()
                .chain(self.data_for(&s).err())
                .collect();
            d.set("id", id);
            d.set("title", s.title().as_str());
            d.set("reason", why.join("; ").as_str());
            d.set("light", s.usual_light());
            if let StarChoice::BlackBody {
                t_eff,
                luminosity,
                mass,
            } = s
            {
                d.set("title", "Black body, temperature as typed");
                d.set("t_eff", t_eff);
                d.set("luminosity", luminosity);
                d.set("mass", mass);
            }
            d
        })
        .collect()
    }

    /// Limits of the fields: {light_min, light_max, t_min, t_max}.
    #[func]
    fn get_limits(&self) -> VarDictionary {
        let mut d = VarDictionary::new();
        d.set("light_min", LIGHT.0);
        d.set("light_max", LIGHT.1);
        d.set("t_min", T_EFF.0);
        d.set("t_max", T_EFF.1);
        d
    }

    /// What planet that is, from {star, light} (and the black body's numbers): {year_days, distance_au, inside_fit}, or
    /// {error}.
    #[func]
    fn preview(&self, asked: VarDictionary) -> VarDictionary {
        let mut d = VarDictionary::new();
        let r = star_of(&asked).and_then(|s| Ok((s, orbit(&s, number(&asked, "light")?)?)));
        match r {
            Ok((s, (a, year))) => {
                d.set("year_days", year / 86400.0);
                d.set("distance_au", a);
                d.set("inside_fit", s.inside_fit());
            }
            Err(e) => d.set("error", e.as_str()),
        }
        d
    }

    /// How high the star stands at a latitude with the star over its longitude \[degrees\].
    #[func]
    fn star_height(&self, lat: f64) -> f64 {
        star_height(lat)
    }

    /// Write the case for {lat, lon, star, light, sea \[m\]} (and the black body's numbers) into the world's folder; its
    /// path, or "" on an error.
    #[func]
    fn write_case(&mut self, asked: VarDictionary) -> GString {
        self.error.clear();
        let r = self.asked(&asked).and_then(|l| {
            let w = self.world.as_ref().ok_or("no world is open")?;
            l.write(w, &self.root, &self.data_for(&l.star)?)
        });
        match r {
            Ok(p) => GString::from(p.to_string_lossy().as_ref()),
            Err(e) => {
                self.error = e;
                GString::new()
            }
        }
    }

    /// Turn the open world so that a place comes to the equator (`toyclim world turn`): a new world beside it, or the one
    /// made before by the same turn. The path of its map, or "" on an error. The open world stays open.
    #[func]
    fn turn_world(&mut self, lat: f64, lon: f64) -> GString {
        self.error.clear();
        let w = self.world.as_ref().ok_or("no world is open".to_string());
        match w.and_then(|w| turn_beside(w, typed(lat), typed(lon), &self.root)) {
            Ok(f) => GString::from(f.heightmap.to_string_lossy().as_ref()),
            Err(e) => {
                self.error = e;
                GString::new()
            }
        }
    }

    /// The pictures below as `ClimateModel` gives them for a running case.
    #[func]
    fn get_relief_image(&self, width: i64, height: i64) -> Option<Gd<Image>> {
        let r = self.relief(width, height)?;
        rf_image(r.width, r.height, &r.elev)
    }

    #[func]
    fn get_land_image(&self, width: i64, height: i64) -> Option<Gd<Image>> {
        let r = self.relief(width, height)?;
        rf_image(r.width, r.height, &r.land)
    }

    #[func]
    fn get_bare_surface_image(&self, width: i64, height: i64) -> Option<Gd<Image>> {
        let r = self.relief(width, height)?;
        let px = surface::colour(&surface::Inputs {
            relief: &r,
            plain: None,
            month_t: None,
            month_p: None,
            snow: None,
            sea_ice: None,
        });
        rgba_image(r.width, r.height, &px)
    }
}
