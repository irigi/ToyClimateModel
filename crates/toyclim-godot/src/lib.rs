//! GDExtension wrapper exposing toyclim to Godot (SPEC.md §7, docs/godot-integration.md).
//!
//! `ClimateModel` is a `Node` that owns a [`ModelRunner`] (model on a worker thread). All
//! methods return immediately; field data come from the latest snapshot. Targets the
//! owner's Godot 4.3 double-precision build (feature `double`); the default features build
//! for the stock single-precision 4.3 API (CI).

// The gdext derive macro expands to `base: base` on newer clippy (1.99+).
#![allow(clippy::redundant_field_names)]

use godot::classes::image::Format;
use godot::classes::Image;
use godot::prelude::*;
use std::cell::RefCell;
use std::sync::Arc;
use toyclim_core::atlas::regrid::CubicRegridder;
use toyclim_core::grid::GaussianGrid;
use toyclim_core::runtime::{Command, ModelRunner, Snapshot};
use toyclim_core::system::orbit::Orbit;

mod archive;
mod catalog;
mod disk_cache;
mod history;
mod idle;
mod inputs;
mod locked;
mod play;

/// Data root for case inputs (`--data-root=`): where relative input paths are also looked
/// up, e.g. the main checkout's git-ignored `reference/derived/` from a worktree.
static DATA_ROOT: std::sync::Mutex<Option<std::path::PathBuf>> = std::sync::Mutex::new(None);

pub(crate) fn data_root() -> Option<std::path::PathBuf> {
    DATA_ROOT.lock().ok().and_then(|g| g.clone())
}

/// A FORMAT_RF image from row-major f32 data (row 0 = north, column 0 = 0°E).
pub(crate) fn rf_image(width: usize, height: usize, data: &[f32]) -> Option<Gd<Image>> {
    let bytes: Vec<u8> = data.iter().flat_map(|x| x.to_le_bytes()).collect();
    Image::create_from_data(
        width as i32,
        height as i32,
        false,
        Format::RF,
        &PackedByteArray::from(bytes.as_slice()),
    )
}

/// A FORMAT_RGBAF image from row-major RGBA floats.
pub(crate) fn rgbaf_image(width: usize, height: usize, data: &[f32]) -> Option<Gd<Image>> {
    let bytes: Vec<u8> = data.iter().flat_map(|x| x.to_le_bytes()).collect();
    Image::create_from_data(
        width as i32,
        height as i32,
        false,
        Format::RGBAF,
        &PackedByteArray::from(bytes.as_slice()),
    )
}

/// A FORMAT_RGBA8 image from row-major RGBA bytes.
pub(crate) fn rgba_image(width: usize, height: usize, px: &[u8]) -> Option<Gd<Image>> {
    Image::create_from_data(
        width as i32,
        height as i32,
        false,
        Format::RGBA8,
        &PackedByteArray::from(px),
    )
}

/// Elevation \[m\], or the land fraction, of a heightmap on a `width` × `height` grid; none if the
/// heightmap has fewer rows than that.
pub(crate) fn fine_relief(
    path: &std::path::Path,
    width: i64,
    height: i64,
    land: bool,
) -> Option<Gd<Image>> {
    let (w, h) = (usize::try_from(width).ok()?, usize::try_from(height).ok()?);
    let (data, nlat, nlon) = toyclim_core::io::heightmap::read(path).ok()?;
    if nlat < h || nlon < w || h < 2 {
        return None;
    }
    let r = toyclim_core::atlas::Relief::from_heights(&data, nlat, nlon, w, h);
    rf_image(w, h, if land { &r.land } else { &r.elev })
}

struct ToyclimExtension;

// SAFETY: required by gdext to register the extension entry point; this is the only
// `unsafe` in the workspace and it is confined to this crate.
#[gdextension]
unsafe impl ExtensionLibrary for ToyclimExtension {}

/// A climate model running on a worker thread.
/// Key of a display regridder: (smooth, nlat, nlon, width, height).
type RegridKey = (bool, usize, usize, usize, usize);

#[derive(GodotClass)]
#[class(init, base = Node)]
pub struct ClimateModel {
    base: Base<Node>,
    runner: Option<ModelRunner>,
    /// Snapshot pinned by `refresh()`, so one frame reads one consistent state.
    snap: Option<Arc<Snapshot>>,
    last_error: GString,
    /// Orbit of the loaded case (None: no orbit, e.g. shallow water).
    orbit: Option<Orbit>,
    /// Heightmap of the loaded case, resolved to a path.
    heightmap: Option<std::path::PathBuf>,
    /// The model's Gaussian grid (for the display interpolation and the cell readout).
    grid: Option<GaussianGrid>,
    /// Display regridders by (smooth, model grid, display size).
    regridders: RefCell<Vec<(RegridKey, CubicRegridder)>>,
    /// The last display image, keyed by field, level, step, view and size.
    display_cache: RefCell<Option<(String, Gd<Image>)>>,
}

#[godot_api]
impl ClimateModel {
    /// Set the data root for case inputs (empty: none). See [`data_root`].
    #[func]
    fn set_data_root(&self, path: GString) {
        let p = path.to_string();
        if let Ok(mut g) = DATA_ROOT.lock() {
            *g = (!p.is_empty()).then(|| std::path::PathBuf::from(p));
        }
    }

    /// Version string of the linked toyclim core.
    #[func]
    fn version(&self) -> GString {
        GString::from(concat!("toyclim ", env!("CARGO_PKG_VERSION")))
    }

    /// Load a TOML case (absolute path or relative to the working directory) and start the
    /// worker, paused. `image_width`/`image_height` ≤ 0 → 2·N_lon × N_lon.
    /// Returns false on error (see `get_last_error`).
    #[func]
    fn load_config(&mut self, path: GString, image_width: i64, image_height: i64) -> bool {
        self.runner = None;
        self.snap = None;
        // a failed load must not leave the previous case's world behind
        self.heightmap = None;
        self.orbit = None;
        self.grid = None;
        self.display_cache.replace(None);
        let path = std::path::PathBuf::from(path.to_string());
        let result = inputs::read_case(&path, data_root().as_deref())
            .map_err(|e| e.to_string())
            .and_then(|mut cfg| {
                let missing = inputs::resolve(&mut cfg, &path, data_root().as_deref());
                if !missing.is_empty() {
                    return Err(format!(
                        "input files not found (give the folder that holds them with --data-root=): {}",
                        missing.join("; ")
                    ));
                }
                let model = toyclim_core::build::build_model(&cfg)?;
                let grid = model.grid().clone();
                let json = serde_json::to_value(&cfg).map_err(|e| e.to_string())?;
                let size = (image_width > 0 && image_height > 0)
                    .then_some((image_width as usize, image_height as usize));
                let heightmap = cfg
                    .surface
                    .as_ref()
                    .and_then(|s| s.heightmap.as_ref())
                    .map(std::path::PathBuf::from);
                let orbit = cfg
                    .planet
                    .resolve()
                    .ok()
                    .and_then(|p| cfg.orbit.as_ref().map(|o| o.resolve(p.rotation_rate)));
                Ok((ModelRunner::start(model, json, size), heightmap, orbit, grid))
            });
        match result {
            Ok((r, heightmap, orbit, grid)) => {
                self.runner = Some(r);
                self.grid = Some(grid);
                self.heightmap = heightmap;
                self.orbit = orbit;
                self.last_error = GString::new();
                true
            }
            Err(e) => {
                self.last_error = GString::from(e.as_str());
                false
            }
        }
    }

    #[func]
    fn get_last_error(&self) -> GString {
        self.last_error.clone()
    }

    fn send(&self, c: Command) {
        if let Some(r) = &self.runner {
            r.send(c);
        }
    }

    #[func]
    fn run(&mut self) {
        self.send(Command::Run);
    }
    #[func]
    fn pause(&mut self) {
        self.send(Command::Pause);
    }
    /// Take `n` steps, then pause.
    #[func]
    fn step(&mut self, n: i64) {
        self.send(Command::Step(n.max(0) as u64));
    }
    /// Target model steps per wall second while running; 0 = as fast as possible.
    #[func]
    fn set_steps_per_second(&mut self, sps: f64) {
        self.send(Command::SetStepsPerSecond(sps));
    }
    /// Fields carried by snapshots, e.g. ["h", "vor"]. Fewer fields = cheaper snapshots.
    #[func]
    fn set_fields(&mut self, names: PackedStringArray) {
        let v = names.as_slice().iter().map(|s| s.to_string()).collect();
        self.send(Command::SetFields(v));
    }
    #[func]
    fn save_restart(&mut self, dir: GString) {
        self.send(Command::SaveRestart(dir.to_string().into()));
    }

    /// Pin the latest snapshot; call once per frame before the getters below.
    /// Returns true if the snapshot changed since the previous call.
    #[func]
    fn refresh(&mut self) -> bool {
        let Some(r) = &self.runner else { return false };
        let s = r.snapshot();
        let changed = self.snap.as_ref().is_none_or(|old| !Arc::ptr_eq(old, &s));
        self.snap = Some(s);
        changed
    }

    #[func]
    fn get_step(&self) -> i64 {
        self.snap.as_ref().map_or(0, |s| s.step as i64)
    }
    /// Model time in days.
    #[func]
    fn get_time_days(&self) -> f64 {
        self.snap.as_ref().map_or(0.0, |s| s.time / 86400.0)
    }
    #[func]
    fn is_running(&self) -> bool {
        self.snap.as_ref().is_some_and(|s| s.running)
    }
    #[func]
    fn get_steps_per_second(&self) -> f64 {
        self.snap
            .as_ref()
            .map_or(0.0, |s| s.steps_per_second_actual)
    }
    /// Model error (e.g. blow-up), empty if none.
    #[func]
    fn get_model_error(&self) -> GString {
        self.snap
            .as_ref()
            .and_then(|s| s.error.clone())
            .map_or(GString::new(), |e| GString::from(e.as_str()))
    }
    #[func]
    fn get_diagnostics(&self) -> VarDictionary {
        let mut d = VarDictionary::new();
        if let Some(s) = &self.snap {
            for (k, v) in &s.diagnostics {
                d.set(k.as_str(), *v);
            }
        }
        d
    }
    #[func]
    fn get_available_fields(&self) -> PackedStringArray {
        let mut a = PackedStringArray::new();
        if let Some(s) = &self.snap {
            for f in &s.available_fields {
                a.push(f.as_str());
            }
        }
        a
    }
    /// Number of vertical levels of a field in the current snapshot (0 if absent).
    #[func]
    fn get_level_count(&self, name: GString) -> i64 {
        self.field(&name).map_or(0, |f| f.nlev as i64)
    }
    /// (min, max) of a field level in the current snapshot.
    #[func]
    fn get_field_range(&self, name: GString, level: i64) -> Vector2 {
        self.field(&name)
            .and_then(|f| f.range.get(level as usize).copied())
            .map_or(Vector2::ZERO, |(a, b)| Vector2::new(a as real, b as real))
    }
    /// Field level as an equirectangular FORMAT_RF image (row 0 = north, column 0 = 0°E),
    /// ready for `ImageTexture.update()`. Null if the field is not in the snapshot.
    #[func]
    fn get_field_image(&self, name: GString, level: i64) -> Option<Gd<Image>> {
        let f = self.field(&name)?;
        let lev = (level.max(0) as usize).min(f.nlev.saturating_sub(1));
        rf_image(f.width, f.height, f.level(lev))
    }

    /// A field level for the explorer on a `width` × `height` display grid: `smooth` →
    /// clamped cubic interpolation between the model cells (the saved runs' interpolation,
    /// no new extremes), else each model cell drawn flat. Null if the field is not in the
    /// snapshot. Cached for the current snapshot.
    #[func]
    fn get_display_image(
        &self,
        name: GString,
        level: i64,
        smooth: bool,
        width: i64,
        height: i64,
    ) -> Option<Gd<Image>> {
        let f = self.field(&name)?;
        let grid = self.grid.as_ref()?;
        let (w, h) = (width.max(2) as usize, height.max(2) as usize);
        let lev = (level.max(0) as usize).min(f.nlev.saturating_sub(1));
        let step = self.snap.as_ref().map_or(0, |s| s.step);
        let key = format!("{name}|{lev}|{step}|{smooth}|{w}|{h}");
        if let Some((k, img)) = self.display_cache.borrow().as_ref() {
            if *k == key {
                return Some(img.clone());
            }
        }
        if (f.nlat, f.nlon) != (grid.nlat, grid.nlon) {
            return None;
        }
        let mut regs = self.regridders.borrow_mut();
        let rk = (smooth, grid.nlat, grid.nlon, w, h);
        if !regs.iter().any(|(k, _)| *k == rk) {
            let r = if smooth {
                CubicRegridder::new(grid, w, h)
            } else {
                CubicRegridder::cells(grid, w, h)
            };
            regs.push((rk, r));
        }
        let r = &regs.iter().find(|(k, _)| *k == rk)?.1;
        let img = rf_image(w, h, &r.regrid(f.grid_level(lev)))?;
        self.display_cache.replace(Some((key, img.clone())));
        Some(img)
    }

    /// The value of a field in the model cell that holds (`lat`, `lon`) \[degrees\]: {value,
    /// lat, lon (the cell centre)}; empty if the field is not in the snapshot.
    #[func]
    fn get_cell(&self, name: GString, level: i64, lat: f64, lon: f64) -> VarDictionary {
        let mut d = VarDictionary::new();
        let (Some(f), Some(g)) = (self.field(&name), self.grid.as_ref()) else {
            return d;
        };
        if (f.nlat, f.nlon) != (g.nlat, g.nlon) {
            return d;
        }
        let lev = (level.max(0) as usize).min(f.nlev.saturating_sub(1));
        let j = toyclim_core::atlas::regrid::grid_row(g, lat.to_radians());
        let i = toyclim_core::atlas::regrid::grid_col(g, lon.to_radians());
        d.set("value", f.grid_level(lev)[j * g.nlon + i] as f64);
        d.set("lat", g.lat[j].to_degrees());
        d.set("lon", g.lon[i].to_degrees());
        d
    }

    /// Wind for the explorer's particles (FORMAT_RGBAF): u, v [m/s], the departure of `t`
    /// from its zonal mean [K], weight 1. Null unless all three are in the snapshot.
    #[func]
    fn get_flow_image(&self, u: GString, v: GString, t: GString) -> Option<Gd<Image>> {
        let (fu, fv, ft) = (self.field(&u)?, self.field(&v)?, self.field(&t)?);
        let (w, h) = (fu.width, fu.height);
        if (fv.width, fv.height, ft.width, ft.height) != (w, h, w, h) {
            return None;
        }
        let (du, dv, dt) = (fu.level(0), fv.level(0), ft.level(0));
        let mut data = Vec::with_capacity(w * h * 4);
        for r in 0..h {
            let row = &dt[r * w..(r + 1) * w];
            let mean = row.iter().map(|&x| x as f64).sum::<f64>() / w as f64;
            for c in 0..w {
                let i = r * w + c;
                data.extend_from_slice(&[du[i], dv[i], (dt[i] as f64 - mean) as f32, 1.0]);
            }
        }
        rgbaf_image(w, h, &data)
    }

    /// Mean elevation \[m\] of the case's heightmap on a `width` × `height` grid
    /// (FORMAT_RF); null without a heightmap.
    #[func]
    fn get_relief_image(&self, width: i64, height: i64) -> Option<Gd<Image>> {
        let r = self.relief(width, height)?;
        rf_image(r.width, r.height, &r.elev)
    }

    /// As [`Self::get_relief_image`]; null if the heightmap has fewer rows than `height`.
    #[func]
    fn get_fine_relief(&self, width: i64, height: i64) -> Option<Gd<Image>> {
        fine_relief(self.heightmap.as_deref()?, width, height, false)
    }

    /// Land fraction of [`Self::get_fine_relief`].
    #[func]
    fn get_fine_land(&self, width: i64, height: i64) -> Option<Gd<Image>> {
        fine_relief(self.heightmap.as_deref()?, width, height, true)
    }

    /// Land fraction of the case's heightmap on a `width` × `height` grid (FORMAT_RF).
    #[func]
    fn get_land_image(&self, width: i64, height: i64) -> Option<Gd<Image>> {
        let r = self.relief(width, height)?;
        rf_image(r.width, r.height, &r.land)
    }

    /// Surface colour without climate classes (FORMAT_RGBA8): neutral land by elevation,
    /// ocean by depth; for the live planet view of a running case.
    #[func]
    fn get_bare_surface_image(&self, width: i64, height: i64) -> Option<Gd<Image>> {
        let r = self.relief(width, height).unwrap_or_else(|| {
            toyclim_core::atlas::Relief::aquaplanet(width.max(2) as usize, height.max(2) as usize)
        });
        let px = toyclim_core::atlas::surface::colour(&toyclim_core::atlas::surface::Inputs {
            relief: &r,
            plain: None,
            month_t: None,
            month_p: None,
            snow: None,
            sea_ice: None,
        });
        rgba_image(r.width, r.height, &px)
    }

    /// The case's orbit: {tidally_locked, seasonless (no obliquity, circular orbit),
    /// substellar_lon (degrees, of a tidally locked planet)};
    /// empty without an orbit.
    #[func]
    fn get_orbit_info(&self) -> VarDictionary {
        let mut d = VarDictionary::new();
        if let Some(o) = &self.orbit {
            d.set("tidally_locked", o.tidally_locked);
            d.set(
                "seasonless",
                o.obliquity.abs() < 1e-9 && o.eccentricity.abs() < 1e-9,
            );
            d.set("substellar_lon", o.substellar_lon.to_degrees());
        }
        d
    }

    /// Sun now: (declination, substellar longitude) in degrees; null without an orbit or before the first snapshot.
    #[func]
    fn get_sun(&self) -> Variant {
        let (Some(o), Some(s)) = (&self.orbit, &self.snap) else {
            return Variant::nil();
        };
        let p = o.sun(s.time);
        Vector2::new(
            p.declination.to_degrees() as real,
            p.substellar_lon.to_degrees() as real,
        )
        .to_variant()
    }
    /// Same data as a flat PackedFloat32Array (for custom processing in GDScript).
    #[func]
    fn get_field_data(&self, name: GString, level: i64) -> PackedFloat32Array {
        match self.field(&name) {
            Some(f) => {
                let lev = (level.max(0) as usize).min(f.nlev.saturating_sub(1));
                PackedFloat32Array::from(f.level(lev))
            }
            None => PackedFloat32Array::new(),
        }
    }
}

impl ClimateModel {
    fn relief(&self, width: i64, height: i64) -> Option<toyclim_core::atlas::Relief> {
        let p = self.heightmap.as_ref()?;
        toyclim_core::atlas::Relief::from_file(p, width.max(2) as usize, height.max(2) as usize)
            .ok()
    }

    fn field(&self, name: &GString) -> Option<&toyclim_core::runtime::SnapshotField> {
        let n = name.to_string();
        self.snap.as_ref()?.fields.iter().find(|f| f.name == n)
    }
}
