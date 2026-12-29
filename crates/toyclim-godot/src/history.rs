//! `PlateHistory`: a world's plate history for the viewer's plate-history mode (SPEC.md P10, G5). A thin
//! wrapper over [`toyclim_terrain::history`] and [`toyclim_terrain::history_view`].

use crate::{rf_image, rgba_image};
use godot::classes::Image;
use godot::prelude::*;
use std::cell::RefCell;
use std::collections::HashMap;
use std::path::Path;
use toyclim_terrain::grid::Icosphere;
use toyclim_terrain::history::{History, PlateMotion, FIELDS};
use toyclim_terrain::history_edges::{edges_at, neighbourhoods, velocity, EdgeCell, RINGS};
use toyclim_terrain::history_view::{classes, edge_lines, plate_colours, unit, Raster};
use toyclim_terrain::plates::{rift::RiftKind, rotate};

/// Refinement of the points that carry a motion arrow (162 points, about 1700 km apart).
const ARROW_LEVEL: usize = 2;

struct Open {
    history: History,
    grid: Icosphere,
    raster: Raster,
    colours: HashMap<u64, usize>,
    /// Neighbourhoods for the direction of the edges.
    near: Vec<Vec<u32>>,
    /// Cells under the arrows' points.
    arrows: Vec<usize>,
    /// The edges of the moment last asked for.
    edges: RefCell<Option<(usize, Vec<EdgeCell>)>>,
}

impl Open {
    /// `f` on the edge cells of moment `t`.
    fn with_edges<T>(&self, t: usize, f: impl FnOnce(&[EdgeCell]) -> T) -> T {
        let mut e = self.edges.borrow_mut();
        if e.as_ref().is_none_or(|e| e.0 != t) {
            *e = Some((t, edges_at(&self.history, &self.grid, &self.near, t)));
        }
        f(e.as_ref().map_or(&[], |e| &e.1))
    }

    fn motion(&self, t: usize, plate: f32) -> Option<&PlateMotion> {
        let m = self.history.meta.moments.get(t)?;
        m.plates.iter().find(|m| m.plate == plate as u64)
    }

    /// rad/Myr → cm/yr
    fn cm_per_yr(&self, speed: f64) -> f64 {
        speed * self.history.meta.radius_km * 0.1
    }
}

/// Latitude and longitude \[deg\].
fn lat_lon(p: [f64; 3]) -> (f64, f64) {
    (
        p[2].clamp(-1.0, 1.0).asin().to_degrees(),
        p[1].atan2(p[0]).to_degrees(),
    )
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
                    near: neighbourhoods(&grid, RINGS),
                    arrows: Icosphere::new(ARROW_LEVEL)
                        .pos
                        .iter()
                        .map(|p| grid.nearest(*p))
                        .collect(),
                    edges: RefCell::new(None),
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
        d.set("lat", lat_lon(p).0);
        d.set("lon", lat_lon(p).1);
        for (name, _) in FIELDS {
            if let Some(f) = o.history.field(name, t) {
                d.set(name, f64::from(f[c]));
            }
        }
        if let Some(m) = o
            .history
            .field("plate", t)
            .and_then(|plate| o.motion(t, plate[c]))
        {
            let v = velocity(m, p);
            let speed = v.iter().map(|v| v * v).sum::<f64>().sqrt();
            d.set("speed_cm_per_yr", o.cm_per_yr(speed));
        }
        o.with_edges(t, |edges| {
            if let Some(e) = edges.iter().find(|e| e.cell == c) {
                d.set("edge_kind", e.kind as i64);
                d.set("edge_other", e.other as i64);
                d.set("edge_speed_cm_per_yr", o.cm_per_yr(e.speed));
                d.set("edge_angle", e.angle);
            }
        });
        d
    }

    /// The plates' edges as lines (premultiplied RGBA), in the colours of the kinds: no motion, spreading,
    /// sinking, sliding.
    #[func]
    fn get_edges(&self, moment: i64, colours: PackedColorArray) -> Option<Gd<Image>> {
        let o = self.open.as_ref()?;
        let t = usize::try_from(moment).ok()?;
        let plate = o.history.field("plate", t)?;
        let c = colours.as_slice();
        if c.len() != 4 {
            return None;
        }
        let c = [0, 1, 2, 3].map(|k| [c[k].r8(), c[k].g8(), c[k].b8()]);
        let px = o.with_edges(t, |e| edge_lines(&o.raster, &o.grid, plate, e, c));
        rgba_image(o.raster.width, o.raster.height, &px)
    }

    /// Motion arrows at points spread evenly: latitude and longitude \[deg\] of the start and of where the plate
    /// would carry it in `myr`, four numbers an arrow.
    #[func]
    fn get_arrows(&self, moment: i64, myr: f64) -> PackedFloat64Array {
        let mut out = PackedFloat64Array::new();
        let (Some(o), Ok(t)) = (&self.open, usize::try_from(moment)) else {
            return out;
        };
        let Some(plate) = o.history.field("plate", t) else {
            return out;
        };
        for &c in &o.arrows {
            if let Some(m) = o.motion(t, plate[c]) {
                let p = o.grid.pos[c];
                let q = rotate(m.pole, m.omega * myr, p);
                for (a, b) in [lat_lon(p), lat_lon(q)] {
                    out.push(a);
                    out.push(b);
                }
            }
        }
        out
    }

    /// The hotspots' places, latitude and longitude \[deg\] by turns (they do not move).
    #[func]
    fn get_hotspots(&self) -> PackedFloat64Array {
        self.open
            .as_ref()
            .map_or_else(PackedFloat64Array::new, |o| {
                let at = o.history.meta.hotspots.iter().map(|p| lat_lon(*p));
                at.flat_map(|(a, b)| [a, b]).collect()
            })
    }

    /// Joins and splits in order of time: `time` \[Myr\], `plate`, `other` (the plate that joined it, or the new
    /// one) and `kind` (`join`, `suture`, `cut`, `transform`).
    #[func]
    fn get_events(&self) -> Array<VarDictionary> {
        let mut out = Array::new();
        let Some(o) = &self.open else { return out };
        let m = &o.history.meta;
        let mut all: Vec<(f64, u64, u64, &str)> = m
            .joins
            .iter()
            .map(|j| (j.time_myr, j.plate, j.joined, "join"))
            .chain(m.splits.iter().map(|s| {
                let kind = match s.kind {
                    RiftKind::Suture => "suture",
                    RiftKind::Cut => "cut",
                    RiftKind::Transform => "transform",
                };
                (s.time_myr, s.plate, s.new, kind)
            }))
            .collect();
        all.sort_by(|a, b| a.0.total_cmp(&b.0));
        for (time, plate, other, kind) in all {
            let mut d = VarDictionary::new();
            d.set("time", time);
            d.set("plate", plate as i64);
            d.set("other", other as i64);
            d.set("kind", kind);
            out.push(&d);
        }
        out
    }
}
