//! `PlateHistory`: a world's plate history for the viewer's plate-history mode (SPEC.md P10, G5). A thin
//! wrapper over [`toyclim_terrain::history`] and [`toyclim_terrain::history_view`].

use crate::rf_image;
use godot::classes::Image;
use godot::prelude::*;
use std::collections::HashMap;
use std::path::Path;
use toyclim_terrain::grid::Icosphere;
use toyclim_terrain::history::{History, FIELDS};
use toyclim_terrain::history_view::{classes, plate_colours, unit, Raster};

struct Open {
    history: History,
    grid: Icosphere,
    raster: Raster,
    colours: HashMap<u64, usize>,
}

/// The plate history of one generated world.
#[derive(GodotClass)]
#[class(init, base = RefCounted)]
pub struct PlateHistory {
    base: Base<RefCounted>,
    open: Option<Open>,
    error: String,
}

#[godot_api]
impl PlateHistory {
    /// Open `<world>/history/`, to be drawn on a `width` × `height` raster. False on an error.
    #[func]
    fn open(&mut self, world: GString, width: i64, height: i64) -> bool {
        self.open = None;
        self.error.clear();
        let threads = rayon::current_num_threads();
        match History::read(Path::new(&world.to_string())) {
            Ok(history) => {
                let grid = history.grid();
                let raster = Raster::new(
                    &grid,
                    width.max(2) as usize,
                    height.max(2) as usize,
                    threads,
                );
                self.open = Some(Open {
                    colours: plate_colours(&history.meta.moments),
                    history,
                    grid,
                    raster,
                });
                true
            }
            Err(e) => {
                self.error = e;
                false
            }
        }
    }

    #[func]
    fn get_last_error(&self) -> GString {
        GString::from(self.error.as_str())
    }

    /// `seed`, `level`, `cells`, `radius_km`, `every_myr`, and per moment `times` \[Myr\], `sea_level` \[m\]
    /// and `plates` (how many).
    #[func]
    fn get_info(&self) -> VarDictionary {
        let mut d = VarDictionary::new();
        let Some(o) = &self.open else { return d };
        let m = &o.history.meta;
        d.set("seed", m.seed as i64);
        d.set("level", m.level as i64);
        d.set("cells", m.cells as i64);
        d.set("radius_km", m.radius_km);
        d.set("every_myr", m.every_myr);
        let of = |f: &dyn Fn(&toyclim_terrain::history::MomentMeta) -> f64| {
            m.moments.iter().map(f).collect::<PackedFloat64Array>()
        };
        d.set("times", &of(&|x| x.time_myr));
        d.set("sea_level", &of(&|x| x.sea_level_m));
        d.set("plates", &of(&|x| x.plates.len() as f64));
        d
    }

    /// Heights above the moment's sea level \[m\], blended between the cell centres.
    #[func]
    fn get_relief(&self, moment: i64) -> Option<Gd<Image>> {
        let o = self.open.as_ref()?;
        let z = o
            .history
            .field("elevation", usize::try_from(moment).ok()?)?;
        rf_image(o.raster.width, o.raster.height, &o.raster.blended(z))
    }

    /// The colour class of every pixel in a flat layer (`plates`, `crust`, `crust_age`, `seafloor_age`);
    /// `edges`: the class edges of the ages \[Myr\].
    #[func]
    fn get_classes(
        &self,
        layer: GString,
        moment: i64,
        edges: PackedFloat32Array,
    ) -> Option<Gd<Image>> {
        let o = self.open.as_ref()?;
        let t = usize::try_from(moment).ok()?;
        let c = classes(
            &o.history,
            &o.colours,
            &layer.to_string(),
            t,
            edges.as_slice(),
        )?;
        rf_image(o.raster.width, o.raster.height, &o.raster.flat(&c))
    }

    /// The colour class of a plate in the layer `plates`; -1 for an unknown plate.
    #[func]
    fn get_plate_colour(&self, plate: i64) -> i64 {
        self.open
            .as_ref()
            .and_then(|o| o.colours.get(&(plate as u64)))
            .map_or(-1, |k| *k as i64)
    }

    /// The stored values at a place: `cell`, the cell's centre `lat`, `lon` and every field by its name
    /// (NaN: none). Empty without a history or such a moment.
    #[func]
    fn get_point(&self, moment: i64, lat: f64, lon: f64) -> VarDictionary {
        let mut d = VarDictionary::new();
        let (Some(o), Ok(t)) = (&self.open, usize::try_from(moment)) else {
            return d;
        };
        if t >= o.history.meta.moments.len() {
            return d;
        }
        let c = o.grid.nearest(unit(lat, lon));
        let p = o.grid.pos[c];
        d.set("cell", c as i64);
        d.set("lat", p[2].clamp(-1.0, 1.0).asin().to_degrees());
        d.set("lon", p[1].atan2(p[0]).to_degrees());
        for (name, _) in FIELDS {
            if let Some(f) = o.history.field(name, t) {
                d.set(name, f64::from(f[c]));
            }
        }
        d
    }
}
