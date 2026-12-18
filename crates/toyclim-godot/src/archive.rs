//! `ClimateArchive`: a saved run opened for the explorer (SPEC.md P9, V0). A thin wrapper
//! over [`toyclim_core::atlas`]; all computation happens there.

use crate::disk_cache::DiskCache;
use crate::play::{Hour, Kind, Play};
use crate::{rf_image, rgba_image, rgbaf_image};
use godot::classes::Image;
use godot::prelude::*;
use std::collections::VecDeque;
use std::sync::Arc;
use toyclim_core::atlas::detail::{self, CellParams, Detail, DetailGrid, SnapshotWeather, Wave};
use toyclim_core::atlas::flow::{FlowImage, WindLevel};
use toyclim_core::atlas::koppen;
use toyclim_core::atlas::products::Explorer;
use toyclim_core::atlas::time::{mid_time, season_label};
use toyclim_core::atlas::{Product, TimeSel};

/// Time scales of the explorer's timeline, as the viewer passes them.
pub const SCALE_YEAR: i64 = 0;
pub const SCALE_SEASON: i64 = 1;
pub const SCALE_MONTH: i64 = 2;
pub const SCALE_NOW: i64 = 3;

/// A saved run directory for the explorer.
#[derive(GodotClass)]
#[class(init, base = RefCounted)]
pub struct ClimateArchive {
    base: Base<RefCounted>,
    ex: Option<Explorer>,
    /// Snapshot steps of the "Now" timeline (those with near-surface temperature).
    steps: Vec<u64>,
    last_error: GString,
    /// Drawn detail (display only; view 4): the hours drawn last, the one being drawn in the
    /// background and the one asked for next.
    detail: DetailCache,
    /// The run directory and the display grid it was opened for.
    dir: std::path::PathBuf,
    size: (usize, usize),
    /// Playback read-ahead (`play_*`).
    play: Option<Play>,
    /// Drawn hours on disk beside the run (`set_play_disk`; opened with the first drawn hour).
    disk: Option<Arc<DiskCache>>,
    disk_tried: bool,
    /// Its limit \[MB\]; 0: no disk cache. None: the default, [`DISK_MB`].
    disk_mb: Option<u64>,
    /// Drawing the next hours to disk while the viewer is idle (`idle_*`).
    idle: Option<crate::idle::Idle>,
}

/// The default limit of the disk cache of drawn hours of one run \[MB\] (an hour at T42 is
/// about 1.1 MB).
const DISK_MB: u64 = 2048;

/// Hours kept drawn (the one shown, the one before, the one prepared next).
const DETAIL_KEEP: usize = 3;

/// One drawn hour: the drawing and the time it took \[ms\].
type Drawn = (Arc<DetailGrid>, Arc<Detail>, f64);

/// The background drawing of one hour (and of the run's cell map, with its first hour).
type Worker = std::thread::JoinHandle<(Drawn, Option<Vec<f32>>)>;

/// The drawn hours of a run and the background drawing of the next ([`ClimateArchive::
/// detail_request`]). One hour is drawn at a time, on one thread (rayon inside `draw`).
#[derive(Default)]
struct DetailCache {
    grid: Option<Arc<DetailGrid>>,
    done: VecDeque<(u64, Drawn)>,
    busy: Option<(u64, Worker)>,
    /// The model cell at each texel centre of the viewer's texture ([`DetailGrid::cell_map`];
    /// once per run, with its first hour).
    cell_map: Option<Arc<Vec<f32>>>,
    /// The cell map being made in the background (playback started before any hour was drawn).
    map_job: Option<std::thread::JoinHandle<Vec<f32>>>,
    next: Option<u64>,
    failed: Option<(u64, String)>,
}

impl DetailCache {
    fn get(&self, step: u64) -> Option<&Drawn> {
        self.done.iter().find(|d| d.0 == step).map(|d| &d.1)
    }
}

#[godot_api]
impl ClimateArchive {
    /// Open a run directory for display on a `width` × `height` grid.
    #[func]
    fn open(&mut self, path: GString, width: i64, height: i64) -> bool {
        let dir = std::path::PathBuf::from(path.to_string());
        match Explorer::open(&dir, width.max(2) as usize, height.max(2) as usize) {
            Ok(ex) => {
                // a new run: forget its drawings (one still being drawn finishes unseen)
                self.detail = DetailCache::default();
                self.play = None;
                self.idle = None;
                self.disk = None;
                self.disk_tried = false;
                self.dir = dir.clone();
                self.size = (width.max(2) as usize, height.max(2) as usize);
                self.steps = ex.archive.snapshot_steps(&["tas"]);
                self.ex = Some(ex);
                self.last_error = GString::new();
                true
            }
            Err(e) => {
                self.ex = None;
                self.last_error = GString::from(e.as_str());
                false
            }
        }
    }

    #[func]
    fn get_last_error(&self) -> GString {
        self.last_error.clone()
    }

    /// Run summary: truncation, month and season names, snapshot days, variable lists,
    /// whether a heightmap was found, tidal locking, whether the planet has no seasons
    /// (climate classes from annual values), and for a tidally locked planet the substellar
    /// point found from the run's own sunshine (`substellar`: Vector2(lat, lon) in degrees).
    #[func]
    fn get_info(&mut self) -> VarDictionary {
        let mut d = VarDictionary::new();
        let Some(ex) = &mut self.ex else { return d };
        if ex.archive.orbit.tidally_locked {
            // from the run's own sunshine; without rsdt, from the run's orbit
            let (p, source) = match ex.substellar() {
                Some(p) => (p, "the run's mean incoming sunshine"),
                None => (
                    (0.0, ex.archive.orbit.substellar_lon.to_degrees()),
                    "the run's orbit (no incoming sunshine saved)",
                ),
            };
            d.set("substellar", Vector2::new(p.0 as real, p.1 as real));
            d.set("substellar_source", source);
        }
        d.set("seasonless", ex.seasonless());
        if let Some(h) = ex.archive.ocean_layer_depth {
            d.set("ocean_layer_depth", h);
        }
        if let Some(hs) = ex.archive.mixed_layer_depth {
            d.set("mixed_layer_depth", hs);
        }
        let a = &ex.archive;
        d.set("truncation", a.truncation as i64);
        d.set("dir", a.dir.to_string_lossy().as_ref());
        d.set("months", &strings(&a.months));
        let seasons: Vec<String> = a
            .seasons()
            .iter()
            .map(|m| season_label(m, &a.months))
            .collect();
        d.set("seasons", &strings(&seasons));
        let days: PackedFloat64Array = self
            .steps
            .iter()
            .map(|&s| s as f64 * a.dt / 86400.0)
            .collect();
        d.set("snapshot_days", &days);
        d.set("monthly_vars", &strings(&a.monthly_vars));
        d.set("mean_vars", &strings(&a.mean_vars));
        // calendar months with data, and "" or e.g. "this run covers Jan and Feb only"
        d.set(
            "covered",
            &a.covered.iter().copied().collect::<Array<bool>>(),
        );
        d.set("coverage_note", a.coverage_note().as_str());
        d.set("r_liquid", a.r_liquid);
        let snaps: Vec<String> = a.snapshots.keys().cloned().collect();
        d.set("snapshot_vars", &strings(&snaps));
        d.set("has_heightmap", a.heightmap.is_some());
        d.set(
            "heightmap_named",
            a.heightmap_named.as_deref().unwrap_or(""),
        );
        d.set("tidally_locked", a.orbit.tidally_locked);
        d.set("year_days", a.orbit.year / 86400.0);
        d.set("radius", a.planet.radius);
        d.set("planet", a.planet.name.as_str());
        d
    }

    /// Names of the classes of "koppen" or "plain".
    #[func]
    fn get_class_names(&self, which: GString) -> PackedStringArray {
        match which.to_string().as_str() {
            "koppen" => koppen::CLASSES.iter().map(|s| GString::from(*s)).collect(),
            _ => koppen::PLAIN.iter().map(|s| GString::from(*s)).collect(),
        }
    }

    /// Whether `product` (see `Product::parse`) can be drawn at the selection.
    #[func]
    fn is_available(&self, product: GString, scale: i64, index: i64, anomaly: bool) -> bool {
        let (Some(ex), Some(sel)) = (&self.ex, self.sel(scale, index, anomaly)) else {
            return false;
        };
        Product::parse(&product.to_string(), 0).is_some_and(|p| ex.available(&p, sel))
    }

    /// Whether `product` can be drawn at some index of `scale` (for "Now": at some step of
    /// the timeline; for the climatological scales the index does not matter).
    #[func]
    fn any_available(&self, product: GString, scale: i64) -> bool {
        let Some(p) = Product::parse(&product.to_string(), 0) else {
            return false;
        };
        let Some(ex) = &self.ex else { return false };
        self.indices(scale).any(|i| {
            self.sel(scale, i, false)
                .is_some_and(|s| ex.available(&p, s))
        })
    }

    /// The cloud cover the cloud map, the planet and a clicked place show at the selection:
    /// "clt_now" or "clt" (see `Explorer::cover_var`).
    #[func]
    fn cover_name(&self, scale: i64, index: i64) -> GString {
        match (&self.ex, self.sel(scale, index, false)) {
            (Some(ex), Some(sel)) => GString::from(Explorer::cover_var(&ex.archive, sel)),
            _ => GString::from("clt"),
        }
    }

    /// Whether the run covers every month of the period (a "Now" step: always): a mean over
    /// months is shown only with all of them (owner, 2026-12-17).
    #[func]
    fn covers(&self, scale: i64, index: i64) -> bool {
        let (Some(ex), Some(sel)) = (&self.ex, self.sel(scale, index, false)) else {
            return false;
        };
        let a = &ex.archive;
        match sel {
            TimeSel::Year => a.covers_year(),
            TimeSel::Season(k) => a.covers(&a.seasons()[k]),
            TimeSel::Month(m) => a.covers(&[m]),
            TimeSel::Snapshot { .. } => true,
        }
    }

    /// Whether the flow product `kind` (as `has_flow`) can be drawn at some index of
    /// `scale`.
    #[func]
    fn any_flow(&self, kind: GString, scale: i64) -> bool {
        self.indices(scale)
            .any(|i| self.has_flow(kind.clone(), scale, i))
    }

    /// The display view of the products: smooth (clamped cubic interpolation, the
    /// default) or the model grid (each cell drawn flat).
    #[func]
    fn set_smooth(&mut self, smooth: bool) {
        if let Some(ex) = self.ex.as_mut() {
            ex.set_smooth(smooth);
        }
    }

    /// A product's value in the model cell that holds (`lat`, `lon`) \[degrees\]: {value,
    /// unit, lat, lon (the cell centre)}; empty on error (see `get_last_error`).
    #[func]
    fn get_cell(
        &mut self,
        product: GString,
        scale: i64,
        index: i64,
        anomaly: bool,
        lat: f64,
        lon: f64,
    ) -> VarDictionary {
        let mut d = VarDictionary::new();
        let sel = self.sel(scale, index, anomaly);
        let (Some(ex), Some(sel)) = (self.ex.as_mut(), sel) else {
            return d;
        };
        let Some(p) = Product::parse(&product.to_string(), 0) else {
            return d;
        };
        match ex.cell_value(&p, sel, lat, lon) {
            Ok((v, unit, clat, clon)) => {
                // climate classes: the class name too
                match p {
                    Product::Koppen => d.set("name", koppen::CLASSES[v as usize]),
                    Product::PlainClass => d.set("name", koppen::PLAIN[v as usize]),
                    _ => {}
                }
                d.set("value", v);
                d.set("unit", unit.as_str());
                d.set("lat", clat);
                d.set("lon", clon);
            }
            Err(e) => self.last_error = GString::from(e.as_str()),
        }
        d
    }

    /// A product as {image (FORMAT_RF), unit, min, max}; empty on error (see
    /// `get_last_error`). `level` applies to raw 3-D snapshot fields.
    #[func]
    fn get_product(
        &mut self,
        product: GString,
        scale: i64,
        index: i64,
        anomaly: bool,
        level: i64,
    ) -> VarDictionary {
        let mut d = VarDictionary::new();
        let sel = self.sel(scale, index, anomaly);
        let Some(ex) = self.ex.as_mut() else { return d };
        let Some(p) = Product::parse(&product.to_string(), level.max(0) as usize) else {
            self.last_error = GString::from(format!("unknown product {product}").as_str());
            return d;
        };
        let Some(sel) = sel else { return d };
        match ex.product(&p, sel) {
            Ok(img) => {
                if let Some(im) = rf_image(img.width, img.height, &img.data) {
                    d.set("image", &im);
                }
                d.set("unit", img.unit.as_str());
                d.set("min", img.range.0 as f64);
                d.set("max", img.range.1 as f64);
            }
            Err(e) => self.last_error = GString::from(e.as_str()),
        }
        d
    }

    /// Ask for the drawn detail of "Now" step `index` (view 4 of `docs/plans/fine-detail.md`,
    /// **invented**, display only). Never waits for the drawing: 2 drawn (ready for
    /// [`get_detail`]), 1 being drawn or next in line (poll with [`detail_poll`]), 0 not possible
    /// (`get_last_error` says why: the step lacks cover, rain or the 850 hPa wind). The inputs
    /// are read here; the drawing runs in the background, one hour at a time; a later request
    /// replaces one still waiting.
    #[func]
    fn detail_request(&mut self, index: i64) -> i64 {
        let Some(TimeSel::Snapshot { step, .. }) = self.sel(SCALE_NOW, index, false) else {
            return 0;
        };
        if self.detail.get(step).is_some() {
            return 2;
        }
        // drawn by the playback read-ahead (the same drawing): take it over
        if let (Some(p), Ok(i)) = (&self.play, usize::try_from(index)) {
            if let (Some(h), Some(dg)) = (p.get(i), &self.detail.grid) {
                if let Hour::Detail { drawn, ms, .. } = h.as_ref() {
                    self.detail
                        .done
                        .push_back((step, (dg.clone(), drawn.clone(), *ms)));
                    while self.detail.done.len() > DETAIL_KEEP {
                        self.detail.done.pop_front();
                    }
                    return 2;
                }
            }
        }
        if let Some((s, e)) = &self.detail.failed {
            if *s == step {
                self.last_error = GString::from(e.as_str());
                return 0;
            }
        }
        if self.detail.busy.as_ref().map(|b| b.0) == Some(step) {
            return 1;
        }
        if self.detail.busy.is_some() {
            self.detail.next = Some(step);
            return 1;
        }
        if self.start_drawing(step) {
            1
        } else {
            0
        }
    }

    /// Collect a finished background drawing and start the one waiting; the step index (in
    /// the "Now" timeline) of the hour just finished, else −1. Call once per frame while a
    /// request is open.
    #[func]
    fn detail_poll(&mut self) -> i64 {
        let finished = match &self.detail.busy {
            Some((_, h)) if h.is_finished() => self.detail.busy.take(),
            _ => None,
        };
        let Some((step, h)) = finished else {
            return -1;
        };
        match h.join() {
            Ok((drawn, map)) => {
                if let Some(m) = map {
                    self.detail.cell_map = Some(Arc::new(m));
                }
                self.detail.done.push_back((step, drawn));
                while self.detail.done.len() > DETAIL_KEEP {
                    self.detail.done.pop_front();
                }
            }
            Err(_) => self.detail.failed = Some((step, "drawn detail: the drawing failed".into())),
        }
        if let Some(n) = self.detail.next.take() {
            if self.detail.get(n).is_none() {
                self.start_drawing(n);
            }
        }
        self.steps
            .iter()
            .position(|&s| s == step)
            .map_or(-1, |p| p as i64)
    }

    /// The drawn detail of "Now" step `index` for the shader, once [`detail_request`] said 2
    /// (else empty): the cell values as four FORMAT_RGBAF images of nlon × nlat (`cells0`: d,
    /// e, u, v; `cells1`: wet, largest cover, rain factor, water factor; `cells2`: cover a, b,
    /// rain a, b; `cells3`: water a, b, largest rain, bare rain + 2 bare water), the μ of the
    /// cell centres and edges (`mu`, FORMAT_RF, nlat + 1 × 2), the waves of the pattern
    /// (`waves`: fade, back, scale, offset each; `seeds`), the bends of the cell borders
    /// (`bends`: axis x, y, z, amplitude, wavenumber, phase each), `has_water`, `tau_per_water`
    /// (the optical depth per kg m⁻² of cloud water for the run's droplets of `r_liquid` µm),
    /// `drawn_ms` (the
    /// time the drawing took).
    #[func]
    fn get_detail(&mut self, index: i64) -> VarDictionary {
        let out = VarDictionary::new();
        let Some(TimeSel::Snapshot { step, .. }) = self.sel(SCALE_NOW, index, false) else {
            return out;
        };
        let Some(r_liquid) = self.ex.as_ref().map(|e| e.archive.r_liquid) else {
            return out;
        };
        let Some((dg, d, ms)) = self.detail.get(step) else {
            self.last_error = GString::from("drawn detail: this hour is not drawn yet");
            return out;
        };
        detail_dict(dg, &d.cells, &d.waves, r_liquid, *ms)
    }

    /// The limit of the disk cache of drawn hours \[MB\] (owner, 2026-12-18, ruling 2; default
    /// 2048 per run; 0: none). Set before the first drawn hour of a run.
    #[func]
    fn set_play_disk(&mut self, mb: i64) {
        self.disk_mb = Some(mb.max(0) as u64);
        // the idle drawing writes through the cache it was given: ended with it
        if let Some(i) = self.idle.take() {
            i.stop();
        }
        self.disk = None;
        self.disk_tried = false;
    }

    /// Remove the run's disk cache of drawn hours (for the check of a first viewing); the next
    /// drawn hour makes it afresh.
    #[func]
    fn play_disk_clear(&mut self) -> bool {
        // the idle drawing ends first, its hour under way written before the folder goes
        if let Some(i) = self.idle.take() {
            i.stop();
        }
        self.disk = None;
        self.disk_tried = false;
        let d = self.dir.join(crate::disk_cache::FOLDER).join("drawn");
        !d.exists() || std::fs::remove_dir_all(&d).is_ok()
    }

    /// Idle read-ahead (owner, question 114, ruling 7): while the viewer is paused on a drawn
    /// map at "Now" step `index`, draw the following hours at low priority and keep them on
    /// disk, up to the cache's limit. Called again: moves to `index` (one worker per run). False
    /// if there is no disk cache (then nothing is prepared).
    #[func]
    fn idle_start(&mut self, index: i64) -> bool {
        let from = index.max(0) as usize;
        if self.idle.is_none() {
            let Some(disk) = self.disk_cache() else {
                return false;
            };
            let Some(ex) = self.ex.as_ref() else {
                return false;
            };
            let dg = self
                .detail
                .grid
                .get_or_insert_with(|| {
                    Arc::new(DetailGrid::new(&ex.archive.grid, detail::VIEWER_SUB))
                })
                .clone();
            match crate::idle::Idle::new(self.dir.clone(), dg, disk, self.steps.clone()) {
                Ok(i) => self.idle = Some(i),
                Err(e) => {
                    self.last_error = GString::from(e.as_str());
                    return false;
                }
            }
        }
        if let Some(i) = &self.idle {
            i.aim(from);
        }
        true
    }

    /// Threads of the idle read-ahead.
    #[func]
    fn idle_threads(&self) -> i64 {
        crate::idle::threads() as i64
    }

    /// Pause the idle read-ahead (the hour under way is finished and kept).
    #[func]
    fn idle_stop(&mut self) {
        if let Some(i) = &self.idle {
            i.pause();
        }
    }

    /// The idle read-ahead: (hours of the run on disk, the run's hours, state: 0 drawing,
    /// 1 all on disk, 2 the disk limit reached, 3 paused; −1 not started).
    #[func]
    fn idle_progress(&self) -> Vector3i {
        match &self.idle {
            Some(i) => {
                let (k, n, s) = i.progress();
                Vector3i::new(k as i32, n as i32, s as i32)
            }
            None => Vector3i::new(0, self.steps.len() as i32, -1),
        }
    }

    /// Check one kept hour against a fresh drawing (as `start_drawing` draws it; waits for the
    /// drawing): "" if the kept cells and waves are the same bit for bit, else what differs.
    #[func]
    fn detail_verify(&mut self, index: i64) -> GString {
        let Some(TimeSel::Snapshot { step, .. }) = self.sel(SCALE_NOW, index, false) else {
            return "no such hour".into();
        };
        let Some(disk) = self.disk_cache() else {
            return "no disk cache".into();
        };
        let Some((kept, _)) = disk.load(step) else {
            return "this hour is not kept on disk".into();
        };
        let Some(ex) = self.ex.as_mut() else {
            return "no run".into();
        };
        let a = &mut ex.archive;
        let w = match SnapshotWeather::read(a, step) {
            Ok(w) => w,
            Err(e) => return format!("drawn detail: {e}").as_str().into(),
        };
        let dg = self
            .detail
            .grid
            .get_or_insert_with(|| Arc::new(DetailGrid::new(&a.grid, detail::VIEWER_SUB)))
            .clone();
        let mut d = detail::draw(
            &dg,
            &w.cells(),
            a.planet.radius,
            step as f64 * a.dt,
            detail::VIEWER_SEED,
        );
        d.settle(&dg, &w.cells());
        if d.to_bytes() == kept.to_bytes() {
            GString::new()
        } else {
            "the kept hour differs from a fresh drawing".into()
        }
    }

    /// The disk cache of drawn hours: Vector2(MB used, MB limit), (-1, -1) without one.
    #[func]
    fn play_disk(&self) -> Vector2 {
        self.disk.as_ref().map_or(Vector2::new(-1.0, -1.0), |c| {
            let (u, l) = c.usage();
            Vector2::new(u as real / 1_048_576.0, l as real / 1_048_576.0)
        })
    }

    /// Start the playback read-ahead (owner, 2026-12-17, ruling 5) of map `kind` at "Now":
    /// "winds:surface|850|250", "planet", "field:<product>", "detail" or "detail:planet" (with
    /// the surface colours); `threads` 0: all
    /// cores but two; `ram_mb`: the RAM for prepared hours. Replaces one running for another map.
    #[func]
    fn play_start(&mut self, kind: GString, threads: i64, ram_mb: i64) -> bool {
        // the play prepares its own hours (and keeps drawn ones on disk): no idle drawing beside it
        if let Some(i) = &self.idle {
            i.pause();
        }
        let k = kind.to_string();
        let kind = match k.as_str() {
            "planet" => Kind::Planet,
            "detail" => Kind::Detail { planet: false },
            "detail:planet" => Kind::Detail { planet: true },
            _ => match (k.strip_prefix("winds:"), k.strip_prefix("field:")) {
                (Some(l), _) => match WindLevel::parse(l) {
                    Some(l) => Kind::Winds(l),
                    None => return false,
                },
                (_, Some(p)) => Kind::Field(p.to_string()),
                _ => return false,
            },
        };
        let threads = threads.max(0) as usize;
        if let Some(p) = &self.play {
            if *p.kind() == kind && (threads == 0 || p.threads() == threads) {
                return true;
            }
        }
        let Some(ex) = self.ex.as_ref() else {
            return false;
        };
        let grid = if matches!(kind, Kind::Detail { .. }) {
            let dg = self
                .detail
                .grid
                .get_or_insert_with(|| {
                    Arc::new(DetailGrid::new(&ex.archive.grid, detail::VIEWER_SUB))
                })
                .clone();
            if self.detail.cell_map.is_none() && self.detail.map_job.is_none() {
                let (tw, th) = detail::VIEWER_TEX;
                let g = dg.clone();
                let disk = self.disk_cache();
                self.detail.map_job = Some(std::thread::spawn(move || match disk {
                    Some(c) => c.cell_map(|| g.cell_map(tw, th)),
                    None => g.cell_map(tw, th),
                }));
            }
            Some(dg)
        } else {
            None
        };
        let drawn = grid.map(|g| (g, self.disk_cache()));
        match Play::new(
            self.dir.clone(),
            self.size,
            kind,
            self.steps.clone(),
            drawn,
            threads,
            ram_mb.max(16) as usize,
        ) {
            Ok(p) => {
                self.play = Some(p);
                true
            }
            Err(e) => {
                self.last_error = GString::from(e.as_str());
                false
            }
        }
    }

    /// Stop the read-ahead and free its hours (work in flight finishes unseen).
    #[func]
    fn play_stop(&mut self) {
        // (the hours under way finish unseen)
        self.play = None;
    }

    /// The play head is at "Now" step `index`: prepare up to `ahead` hours after it.
    #[func]
    fn play_want(&mut self, index: i64, ahead: i64) {
        if let Some(p) = &mut self.play {
            p.want(index.max(0) as usize, ahead.max(1) as usize);
        }
    }

    /// 2 prepared, 1 being prepared, 0 not possible at this hour (`play_why`); 0 without a
    /// read-ahead.
    #[func]
    fn play_state(&self, index: i64) -> i64 {
        self.play
            .as_ref()
            .map_or(0, |p| p.state(index.max(0) as usize) as i64)
    }

    #[func]
    fn play_why(&self, index: i64) -> GString {
        GString::from(
            self.play
                .as_ref()
                .map_or(String::new(), |p| p.why(index.max(0) as usize))
                .as_str(),
        )
    }

    /// Hours prepared in a row after `index`.
    #[func]
    fn play_ready_ahead(&self, index: i64) -> i64 {
        self.play
            .as_ref()
            .map_or(0, |p| p.ready_ahead(index.max(0) as usize) as i64)
    }

    /// Vector3(MB in prepared hours, the budget in MB, threads).
    #[func]
    fn play_memory(&self) -> Vector3 {
        self.play.as_ref().map_or(Vector3::ZERO, |p| {
            let (b, m) = p.memory();
            Vector3::new(
                (b as f64 / 1_048_576.0) as real,
                (m as f64 / 1_048_576.0) as real,
                p.threads() as real,
            )
        })
    }

    /// A prepared hour, as the viewer's own calls give it: winds {image, min, max, iso,
    /// centres} (as `get_wind` and `get_pressure`), planet {surface, clouds, bright}, a field
    /// {image, unit, min, max}, drawn detail as `get_detail`. Empty if it is not ready.
    #[func]
    fn play_get(&self, index: i64) -> VarDictionary {
        let mut d = VarDictionary::new();
        let (Some(p), Some(ex)) = (&self.play, &self.ex) else {
            return d;
        };
        let Some(h) = p.get(index.max(0) as usize) else {
            return d;
        };
        let (w, ht) = self.size;
        match h.as_ref() {
            Hour::Winds {
                flow,
                range,
                iso,
                centres,
            } => {
                if let Some(im) = rgbaf_image(w, ht, flow) {
                    d.set("image", &im);
                }
                d.set("min", range.0 as f64);
                d.set("max", range.1 as f64);
                if let Some(im) = iso.as_ref().and_then(|v| rf_image(w, ht, v)) {
                    d.set("iso", &im);
                }
                d.set("centres", &PackedFloat64Array::from(centres.as_slice()));
            }
            Hour::Planet {
                surface,
                clouds,
                bright,
            } => {
                if let Some(im) = rgba_image(ex.relief.width, ex.relief.height, surface) {
                    d.set("surface", &im);
                }
                if let Some(im) = clouds.as_ref().and_then(|v| rf_image(w, ht, v)) {
                    d.set("clouds", &im);
                }
                d.set("bright", *bright);
            }
            Hour::Field { data, unit, range } => {
                if let Some(im) = rf_image(w, ht, data) {
                    d.set("image", &im);
                }
                d.set("unit", unit.as_str());
                d.set("min", range.0 as f64);
                d.set("max", range.1 as f64);
            }
            Hour::Detail { drawn, ms, surface } => {
                if let Some(dg) = &self.detail.grid {
                    d = detail_dict(dg, &drawn.cells, &drawn.waves, ex.archive.r_liquid, *ms);
                }
                if let Some(im) = surface
                    .as_ref()
                    .and_then(|s| rgba_image(ex.relief.width, ex.relief.height, s))
                {
                    d.set("surface", &im);
                }
            }
        }
        d
    }

    /// Drawn detail between two prepared hours `a` and `b` (owner, 2026-12-17, ruling 6): the
    /// cells' numbers a fraction `f` of the way ([`CellParams::between`]), the pattern at its
    /// own time (that fraction between the hours' times). As `get_detail`; empty unless both
    /// hours are prepared. Never a saved hour's picture unless `f` is 0 or 1.
    #[func]
    fn play_detail_between(&self, a: i64, b: i64, f: f64) -> VarDictionary {
        let (Some(p), Some(ex), Some(dg)) = (&self.play, &self.ex, &self.detail.grid) else {
            return VarDictionary::new();
        };
        let (Some(ha), Some(hb)) = (p.get(a.max(0) as usize), p.get(b.max(0) as usize)) else {
            return VarDictionary::new();
        };
        let (Hour::Detail { drawn: da, .. }, Hour::Detail { drawn: db, .. }) =
            (ha.as_ref(), hb.as_ref())
        else {
            return VarDictionary::new();
        };
        let (Some(&sa), Some(&sb)) = (
            self.steps.get(a.max(0) as usize),
            self.steps.get(b.max(0) as usize),
        ) else {
            return VarDictionary::new();
        };
        let f = f.clamp(0.0, 1.0);
        let arc = &ex.archive;
        let (ta, tb) = (sa as f64 * arc.dt, sb as f64 * arc.dt);
        // across the end of the timeline (b before a) the time runs on from a by the spacing of
        // the saved hours before a
        let spacing = match a.max(0) as usize {
            0 => self.steps.get(1).map_or(0, |s| s - self.steps[0]),
            k => self.steps[k] - self.steps[k - 1],
        };
        let tb = if tb < ta {
            ta + spacing as f64 * arc.dt
        } else {
            tb
        };
        let r = arc.planet.radius;
        let cells = da.cells.between(&db.cells, f);
        let waves = if f <= 0.0 {
            da.waves.clone()
        } else if f >= 1.0 {
            db.waves.clone()
        } else {
            detail::waves(
                &detail::octaves(dg.nlat, detail::VIEWER_SUB, r),
                r,
                ta + f * (tb - ta),
                detail::VIEWER_SEED,
            )
        };
        detail_dict(dg, &cells, &waves, arc.r_liquid, 0.0)
    }

    /// The model cell drawn at each texel centre of the drawn-detail texture (FORMAT_RF, `tex_w`
    /// × `tex_h` of [`get_detail`]; the cell j · nlon + i), once the run's first hour is drawn.
    #[func]
    fn get_detail_cell_map(&mut self) -> Option<Gd<Image>> {
        if self
            .detail
            .map_job
            .as_ref()
            .is_some_and(|j| j.is_finished())
        {
            if let Some(Ok(m)) = self.detail.map_job.take().map(|j| j.join()) {
                self.detail.cell_map.get_or_insert(Arc::new(m));
            }
        }
        let m = self.detail.cell_map.as_ref()?;
        let (w, h) = detail::VIEWER_TEX;
        rf_image(w, h, m)
    }

    /// The drawn detail of "Now" step `index` at a point, computed on the CPU from the same
    /// cell values as the shader: Vector3(cover 0–1, rain mm/day, cloud water or −1). For the
    /// check that the shader and the CPU agree.
    #[func]
    fn detail_at(&self, index: i64, lat: f64, lon: f64) -> Vector4 {
        let none = Vector4::new(-1.0, -1.0, -1.0, -1.0);
        let Some(TimeSel::Snapshot { step, .. }) = self.sel(SCALE_NOW, index, false) else {
            return none;
        };
        let (Some((dg, d, _)), Some(ex)) = (self.detail.get(step), self.ex.as_ref()) else {
            return none;
        };
        let p = d.eval_at(dg, lat.to_radians().sin(), lon.to_radians());
        let b = p.water.map_or(-1.0, |w| {
            detail::brightness(p.cover, w, ex.archive.r_liquid)
        });
        Vector4::new(
            p.cover as real,
            p.rain as real,
            p.water.unwrap_or(-1.0) as real,
            b as real,
        )
    }

    /// The live planet view's surface colour (FORMAT_RGBA8) at the selection.
    #[func]
    fn get_surface(&mut self, scale: i64, index: i64) -> Option<Gd<Image>> {
        let sel = self.sel(scale, index, false)?;
        let ex = self.ex.as_mut()?;
        match ex.surface_rgba(sel) {
            Ok(px) => rgba_image(ex.relief.width, ex.relief.height, &px),
            Err(e) => {
                self.last_error = GString::from(e.as_str());
                None
            }
        }
    }

    /// Mean elevation \[m\] on the display grid (FORMAT_RF).
    #[func]
    fn get_relief(&self) -> Option<Gd<Image>> {
        let r = &self.ex.as_ref()?.relief;
        rf_image(r.width, r.height, &r.elev)
    }

    /// Land fraction on the display grid (FORMAT_RF).
    #[func]
    fn get_land(&self) -> Option<Gd<Image>> {
        let r = &self.ex.as_ref()?.relief;
        rf_image(r.width, r.height, &r.land)
    }

    /// Sun at the middle of the selection: (declination, substellar longitude) in
    /// degrees. For the whole year: the equinox geometry at the year's start.
    #[func]
    fn get_sun(&self, scale: i64, index: i64) -> Vector2 {
        let (Some(ex), Some(sel)) = (&self.ex, self.sel(scale, index, false)) else {
            return Vector2::ZERO;
        };
        let a = &ex.archive;
        let t = mid_time(sel, &a.orbit, a.nmonths(), a.dt).unwrap_or(0.0);
        let s = a.orbit.sun(t);
        let dec = if sel == TimeSel::Year {
            0.0
        } else {
            s.declination.to_degrees()
        };
        Vector2::new(dec as real, s.substellar_lon.to_degrees() as real)
    }

    /// Monthly climate at (lat, lon) in degrees: {t (°C), p (mm per twelfth of 365.25 days in
    /// each calendar month), koppen, plain,
    /// orography (m)}; empty without a monthly climatology.
    #[func]
    fn get_point(&mut self, lat: f64, lon: f64) -> VarDictionary {
        let mut d = VarDictionary::new();
        let Some(ex) = self.ex.as_mut() else { return d };
        match ex.point(lat, lon) {
            Ok(pc) => {
                d.set("t", &pc.t.iter().copied().collect::<PackedFloat64Array>());
                d.set("p", &pc.p.iter().copied().collect::<PackedFloat64Array>());
                // no class without every month (the chart says why)
                d.set("koppen", pc.koppen.map_or("", |k| koppen::CLASSES[k]));
                d.set(
                    "plain",
                    pc.koppen
                        .map_or("", |k| koppen::PLAIN[koppen::plain_class(k)]),
                );
                d.set("orography", pc.orography);
            }
            Err(e) => self.last_error = GString::from(e.as_str()),
        }
        d
    }

    /// Whether a flow product can be drawn: "wind:surface|850|250", "ocean" (any of the
    /// three ocean flows), "ocean:drift" (wind-driven Ekman drift), "ocean:mixed" and
    /// "ocean:layer" (the run's own currents of the mixed layer and of the whole moving
    /// layer), "pressure", "heat" (heat transport, climatology only) or "meteogram"
    /// (weather stream).
    #[func]
    fn has_flow(&self, kind: GString, scale: i64, index: i64) -> bool {
        let (Some(ex), Some(sel)) = (&self.ex, self.sel(scale, index, false)) else {
            return false;
        };
        let k = kind.to_string();
        match k.as_str() {
            "ocean" => ex.ocean_available(sel) || ex.ocean_currents_available(sel, false),
            "ocean:drift" => ex.ocean_available(sel),
            "ocean:mixed" => ex.ocean_currents_available(sel, false),
            "ocean:layer" => ex.ocean_currents_available(sel, true),
            "pressure" => ex.pressure_available(sel),
            "heat" => ex.heat_transport_available(),
            "meteogram" => ex.meteogram_available(),
            _ => k
                .strip_prefix("wind:")
                .and_then(WindLevel::parse)
                .is_some_and(|l| ex.wind_available(l, sel)),
        }
    }

    /// Wind at a level ("surface", "850", "250") as {image (FORMAT_RGBAF: u, v, T
    /// departure from the zonal mean, steadiness), min, max (of the T departure)}.
    #[func]
    fn get_wind(&mut self, level: GString, scale: i64, index: i64) -> VarDictionary {
        let sel = self.sel(scale, index, false);
        let (Some(ex), Some(sel)) = (self.ex.as_mut(), sel) else {
            return VarDictionary::new();
        };
        let Some(l) = WindLevel::parse(&level.to_string()) else {
            return VarDictionary::new();
        };
        let r = ex.wind(l, sel);
        self.flow_dict(r)
    }

    /// An ocean flow, as `get_wind` (value: SST departure from the zonal-mean SST of the
    /// ocean; weight 0 on land and under sea ice): `kind` "drift" (wind-driven Ekman drift
    /// from the wind stress), "mixed" or "layer" (the run's own currents of the mixed
    /// layer and of the whole moving layer).
    #[func]
    fn get_ocean(&mut self, kind: GString, scale: i64, index: i64) -> VarDictionary {
        let sel = self.sel(scale, index, false);
        let (Some(ex), Some(sel)) = (self.ex.as_mut(), sel) else {
            return VarDictionary::new();
        };
        let r = match kind.to_string().as_str() {
            "mixed" => ex.ocean_currents(sel, false),
            "layer" => ex.ocean_currents(sel, true),
            _ => ex.ocean_drift(sel),
        };
        self.flow_dict(r)
    }

    /// Sea-level pressure: {image (FORMAT_RF, hPa), min, max, centres: [lat, lon, hPa,
    /// 1 high / 0 low, ...]}.
    #[func]
    fn get_pressure(&mut self, scale: i64, index: i64) -> VarDictionary {
        let mut d = VarDictionary::new();
        let sel = self.sel(scale, index, false);
        let (Some(ex), Some(sel)) = (self.ex.as_mut(), sel) else {
            return d;
        };
        match ex.pressure(sel) {
            Ok((img, centres)) => {
                if let Some(im) = rf_image(img.width, img.height, &img.data) {
                    d.set("image", &im);
                }
                d.set("min", img.range.0 as f64);
                d.set("max", img.range.1 as f64);
                let c: PackedFloat64Array = centres
                    .iter()
                    .flat_map(|c| [c.lat, c.lon, c.hpa, if c.high { 1.0 } else { 0.0 }])
                    .collect();
                d.set("centres", &c);
            }
            Err(e) => self.last_error = GString::from(e.as_str()),
        }
        d
    }

    /// Northward energy transport [PW]: {lat, total, atmosphere, ocean} (north to south;
    /// atmosphere and ocean only when the run kept the surface energy flux).
    #[func]
    fn get_heat_transport(&mut self) -> VarDictionary {
        let mut d = VarDictionary::new();
        let Some(ex) = self.ex.as_mut() else { return d };
        match ex.heat_transport() {
            Ok(h) => {
                let pk = |v: &[f64]| -> PackedFloat64Array { v.iter().copied().collect() };
                d.set("lat", &pk(&h.lat));
                d.set("total", &pk(&h.total));
                if let (Some(a), Some(o)) = (&h.atmosphere, &h.ocean) {
                    d.set("atmosphere", &pk(a));
                    d.set("ocean", &pk(o));
                }
            }
            Err(e) => self.last_error = GString::from(e.as_str()),
        }
        d
    }

    /// The weather at a point around the "Now" sample `index`, `days` either side:
    /// {days, now, units: {key: unit}, <key>: PackedFloat32Array} with keys t, precip,
    /// snow, psl, wind, dir, clt (those the stream has).
    #[func]
    fn get_meteogram(&mut self, lat: f64, lon: f64, index: i64, days: f64) -> VarDictionary {
        let mut d = VarDictionary::new();
        let Some(&step) = self
            .steps
            .get((index.max(0) as usize).min(self.steps.len().saturating_sub(1)))
        else {
            return d;
        };
        let Some(ex) = self.ex.as_mut() else { return d };
        match ex.meteogram(lat, lon, step, days) {
            Ok(m) => {
                let dd: PackedFloat64Array = m.days.iter().copied().collect();
                d.set("days", &dd);
                d.set("now", m.now as i64);
                let mut units = VarDictionary::new();
                for (k, u, v) in &m.series {
                    let pv: PackedFloat32Array = v.iter().copied().collect();
                    d.set(k.as_str(), &pv);
                    units.set(k.as_str(), u.as_str());
                }
                d.set("units", &units);
            }
            Err(e) => self.last_error = GString::from(e.as_str()),
        }
        d
    }
}

fn strings(v: &[String]) -> PackedStringArray {
    v.iter().map(|s| GString::from(s.as_str())).collect()
}

impl ClimateArchive {
    fn flow_dict(&mut self, r: Result<FlowImage, String>) -> VarDictionary {
        let mut d = VarDictionary::new();
        match r {
            Ok(f) => {
                if let Some(im) = rgbaf_image(f.width, f.height, &f.data) {
                    d.set("image", &im);
                }
                d.set("min", f.value_range.0 as f64);
                d.set("max", f.value_range.1 as f64);
            }
            Err(e) => self.last_error = GString::from(e.as_str()),
        }
        d
    }

    /// The indices of a scale worth probing: every "Now" step, every season and month (a
    /// run may not cover all of them), the year.
    fn indices(&self, scale: i64) -> std::ops::Range<i64> {
        match (scale, &self.ex) {
            (_, None) => 0..0,
            (SCALE_NOW, _) => 0..self.steps.len() as i64,
            (SCALE_SEASON, _) => 0..4,
            (SCALE_MONTH, Some(ex)) => 0..ex.archive.nmonths() as i64,
            _ => 0..1,
        }
    }

    fn sel(&self, scale: i64, index: i64, anomaly: bool) -> Option<TimeSel> {
        let ex = self.ex.as_ref()?;
        let i = index.max(0) as usize;
        Some(match scale {
            SCALE_YEAR => TimeSel::Year,
            SCALE_SEASON => TimeSel::Season(i.min(3)),
            SCALE_MONTH => TimeSel::Month(i.min(ex.archive.nmonths() - 1)),
            SCALE_NOW => TimeSel::Snapshot {
                step: *self.steps.get(i.min(self.steps.len().checked_sub(1)?))?,
                anomaly,
            },
            _ => return None,
        })
    }
}

impl ClimateArchive {
    /// The run's disk cache of drawn hours, opened (or made afresh) the first time; None when
    /// turned off or the folder cannot be written.
    fn disk_cache(&mut self) -> Option<Arc<DiskCache>> {
        if !self.disk_tried {
            self.disk_tried = true;
            let mb = self.disk_mb.unwrap_or(DISK_MB);
            if mb > 0 && self.ex.is_some() {
                self.disk = DiskCache::open(&self.dir, mb).map(Arc::new);
            }
        }
        self.disk.clone()
    }

    /// Read the inputs of `step` and start drawing it in the background; false (with
    /// `last_error`) when the step lacks an input.
    fn start_drawing(&mut self, step: u64) -> bool {
        let Some(ex) = self.ex.as_mut() else {
            return false;
        };
        let a = &mut ex.archive;
        let w = match SnapshotWeather::read(a, step) {
            Ok(w) => w,
            Err(e) => {
                let e = format!("drawn detail: {e}");
                self.last_error = GString::from(e.as_str());
                self.detail.failed = Some((step, e));
                return false;
            }
        };
        let dg = self
            .detail
            .grid
            .get_or_insert_with(|| Arc::new(DetailGrid::new(&a.grid, detail::VIEWER_SUB)))
            .clone();
        let (radius, time) = (a.planet.radius, step as f64 * a.dt);
        let need_map = self.detail.cell_map.is_none();
        let disk = self.disk_cache();
        let h = std::thread::spawn(move || {
            // kept on disk from an earlier viewing: the same numbers, bit for bit
            let kept = disk.as_ref().and_then(|c| c.load(step));
            let (d, ms) = kept.unwrap_or_else(|| {
                let t0 = std::time::Instant::now();
                let mut d = detail::draw(&dg, &w.cells(), radius, time, detail::VIEWER_SEED);
                // the texture shows the drawing between the fine points too: the cell totals
                // closed over each cell's region (rule 1, question 88)
                d.settle(&dg, &w.cells());
                let ms = t0.elapsed().as_secs_f64() * 1e3;
                if let Some(c) = &disk {
                    // not kept (full, or not writable): drawn again the next time
                    c.store(step, &d, ms).ok();
                }
                (d, ms)
            });
            let (tw, th) = detail::VIEWER_TEX;
            let map = need_map.then(|| match &disk {
                Some(c) => c.cell_map(|| dg.cell_map(tw, th)),
                None => dg.cell_map(tw, th),
            });
            ((dg, Arc::new(d), ms), map)
        });
        self.detail.busy = Some((step, h));
        true
    }
}

/// The drawn detail for the shader (see [`ClimateArchive::get_detail`]): the cells' numbers,
/// the pattern's waves at the picture's time, the grid's bends and μ.
fn detail_dict(
    dg: &DetailGrid,
    c: &CellParams,
    waves: &[Wave],
    r_liquid: f64,
    ms: f64,
) -> VarDictionary {
    let mut out = VarDictionary::new();
    out.set("drawn_ms", ms);
    out.set("tex_w", detail::VIEWER_TEX.0 as i64);
    out.set("tex_h", detail::VIEWER_TEX.1 as i64);
    out.set("tau_per_water", detail::tau_per_water(r_liquid));
    out.set("r_liquid", r_liquid);
    let bends: Vec<f32> = dg
        .bends
        .iter()
        .flat_map(|t| [t.axis[0], t.axis[1], t.axis[2], t.amp, t.k, t.phase].map(|x| x as f32))
        .collect();
    out.set("bends", &PackedFloat32Array::from(bends.as_slice()));
    let (nlat, nlon) = (dg.nlat, dg.nlon);
    let n = nlat * nlon;
    let pick = |v: &Vec<f64>, k: usize| v.get(k).copied().unwrap_or(0.0) as f32;
    let pack =
        |f: [&Vec<f64>; 4]| -> Vec<f32> { (0..n).flat_map(|k| f.map(|v| pick(v, k))).collect() };
    let bare: Vec<f64> = (0..n)
        .map(|k| c.bare[k] + 2.0 * c.water_bare.get(k).copied().unwrap_or(0.0))
        .collect();
    let imgs = [
        pack([&c.d, &c.e, &c.u, &c.v]),
        pack([&c.wet, &c.cover_top, &c.rain_k, &c.water_k]),
        pack([&c.cover_a, &c.cover_b, &c.rain_a, &c.rain_b]),
        pack([&c.water_a, &c.water_b, &c.rain_top, &bare]),
    ];
    for (i, px) in imgs.iter().enumerate() {
        if let Some(im) = rgbaf_image(nlon, nlat, px) {
            out.set(format!("cells{i}").as_str(), &im);
        }
    }
    let mut mu: Vec<f32> = dg.mu_centres.iter().map(|&x| x as f32).collect();
    mu.push(0.0);
    mu.extend(dg.mu_edges.iter().map(|&x| x as f32));
    if let Some(im) = rf_image(nlat + 1, 2, &mu) {
        out.set("mu", &im);
    }
    let waves_f: Vec<f32> = waves
        .iter()
        .flat_map(|w| [w.fade as f32, w.back as f32, w.scale as f32, w.off as f32])
        .collect();
    let seeds: Vec<i32> = waves.iter().map(|w| w.seed as i32).collect();
    out.set("waves", &PackedFloat32Array::from(waves_f.as_slice()));
    out.set("seeds", &PackedInt32Array::from(seeds.as_slice()));
    let k: Vec<f32> = detail::shader_constants()
        .iter()
        .map(|&x| x as f32)
        .collect();
    out.set("consts", &PackedFloat32Array::from(k.as_slice()));
    out.set("nlat", nlat as i64);
    out.set("nlon", nlon as i64);
    out.set("has_water", !c.water_k.is_empty());
    out
}
