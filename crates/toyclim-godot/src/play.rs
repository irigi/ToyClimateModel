//! Playback read-ahead (owner, 2026-12-17, ruling 5): the hours after the play head are
//! prepared in the background, on a pool of low-priority threads (all cores but two unless
//! set), and kept in RAM up to a limit (default 2 GB). Each worker opens the run for itself;
//! nothing here changes what a saved hour shows: an hour is prepared by the same calls the
//! viewer makes when it shows that hour (drawn detail: [`detail::draw`] and `settle`, as
//! [`crate::archive::ClimateArchive`] draws it).

use crate::disk_cache::DiskCache;
use std::collections::{HashMap, HashSet};
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::{Arc, Condvar, Mutex};
use toyclim_core::atlas::detail::storms::{self, HourStorms, StormLayer, Track};
use toyclim_core::atlas::detail::{Detail, DetailGrid, HourInputs};
use toyclim_core::atlas::flow::WindLevel;
use toyclim_core::atlas::products::Explorer;
use toyclim_core::atlas::{Product, TimeSel};

/// What is prepared for each hour.
#[derive(Clone, Debug, PartialEq)]
pub enum Kind {
    /// The wind at a level and, at the surface, the sea-level pressure and its centres; with
    /// the invented storms (true: the drawn view with storms on).
    Winds(WindLevel, bool),
    /// The planet's surface colours and its clouds (as bright as the drawing's formula where
    /// the run saved cloud water).
    Planet,
    /// A value map's product.
    Field(String),
    /// The drawn detail (on the planet: with its surface colours).
    Detail { planet: bool },
}

/// One prepared hour. Display-grid images are row-major, north to south.
pub enum Hour {
    Winds {
        flow: Vec<f32>,
        range: (f32, f32),
        iso: Option<Vec<f32>>,
        centres: Vec<f64>,
    },
    Planet {
        surface: Vec<u8>,
        clouds: Option<Vec<f32>>,
        bright: bool,
    },
    Field {
        data: Vec<f32>,
        unit: String,
        range: (f32, f32),
    },
    Detail {
        drawn: Arc<Detail>,
        ms: f64,
        surface: Option<Vec<u8>>,
    },
}

impl Hour {
    fn bytes(&self) -> usize {
        match self {
            Hour::Winds {
                flow, iso, centres, ..
            } => 4 * flow.len() + iso.as_ref().map_or(0, |v| 4 * v.len()) + 8 * centres.len(),
            Hour::Planet {
                surface, clouds, ..
            } => surface.len() + clouds.as_ref().map_or(0, |v| 4 * v.len()),
            Hour::Field { data, .. } => 4 * data.len(),
            Hour::Detail { drawn, surface, .. } => {
                let d = drawn.as_ref();
                let fine = d.g.len()
                    + d.cover.len()
                    + d.rain.len()
                    + d.water.as_ref().map_or(0, Vec::len)
                    + d.cover_first.len()
                    + d.rain_first.len();
                let st = &d.storms;
                let storms = 5 * st.closure.len()
                    + st.storms.iter().map(|s| 4 * s.table.len()).sum::<usize>();
                8 * (fine + 20 * d.cells.d.len() + storms) + surface.as_ref().map_or(0, Vec::len)
            }
        }
    }
}

/// What drawn hours (and storms) need: the detail grid, the disk cache of drawn hours, the
/// run's storm tracks (invented storms on).
pub struct Drawn {
    pub grid: Arc<DetailGrid>,
    pub disk: Option<Arc<DiskCache>>,
    pub tracks: Option<Arc<Vec<Track>>>,
}

/// What the play head asks for: ready, being prepared, or not possible at that hour.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum State {
    Missing = 0,
    Pending = 1,
    Ready = 2,
}

#[derive(Default)]
struct Store {
    ready: HashMap<usize, Arc<Hour>>,
    /// Hours asked for and not finished (`pending`); of them, those no worker has begun
    /// (`queued`: a worker takes the one nearest the head).
    queued: Vec<usize>,
    pending: HashSet<usize>,
    missing: HashMap<usize, String>,
    bytes: usize,
    /// The largest hour seen, for the budget of hours not prepared yet.
    largest: usize,
}

struct Shared {
    dir: PathBuf,
    size: (usize, usize),
    kind: Kind,
    /// Values at the drawn ground (`Explorer::set_ground`), as on the main explorer.
    ground: bool,
    steps: Vec<u64>,
    grid: Option<Arc<DetailGrid>>,
    /// Drawn hours on disk (read before drawing, written after).
    disk: Option<Arc<DiskCache>>,
    /// The run's storm tracks (invented storms on; with `grid`).
    tracks: Option<Arc<Vec<Track>>>,
    store: Mutex<Store>,
    /// Wakes the workers when hours are queued (or the read-ahead ends).
    wake: Condvar,
    explorers: Mutex<Vec<Explorer>>,
    /// The play head and the window ahead of it: queued hours it has left are dropped.
    head: AtomicUsize,
    window: AtomicUsize,
    stop: AtomicBool,
}

/// The read-ahead of one map of one run: worker threads, each with its own small pool for the
/// parallel parts of one hour, each taking the queued hour nearest the play head. (With one
/// pool for all, a thread waiting inside one hour's parallel loop takes up whole later hours,
/// and the hour nearest the head waits for them: measured, an hour pending for 100 s.)
pub struct Play {
    shared: Arc<Shared>,
    budget: usize,
    threads: usize,
}

impl Drop for Play {
    fn drop(&mut self) {
        // hours under way finish unseen; the workers end after them (not joined)
        self.shared.stop.store(true, Ordering::Relaxed);
        self.shared.wake.notify_all();
    }
}

/// Threads by default: all cores but two (at least one).
pub fn default_threads() -> usize {
    std::thread::available_parallelism().map_or(1, |n| n.get().saturating_sub(2).max(1))
}

/// Lower this thread's priority (nice 10): playback must not slow the window or other work.
pub(crate) fn low_priority() {
    #[cfg(target_os = "linux")]
    // SAFETY: setpriority with PRIO_PROCESS and a thread id changes only that thread's nice
    // value; it reads no memory of ours.
    unsafe {
        let tid = libc::syscall(libc::SYS_gettid) as libc::id_t;
        libc::setpriority(libc::PRIO_PROCESS, tid, 10);
    }
}

impl Play {
    /// `steps`: the run's "Now" timeline (as the viewer indexes it); `size`: the display grid;
    /// `drawn`: for drawn detail (or storms), its grid, the disk cache of drawn hours and the
    /// storm tracks;
    /// the map's kind with whether its values are at the drawn ground (`Explorer::set_ground`);
    /// `threads` 0: [`default_threads`]; `budget_mb`: the RAM for prepared hours.
    pub fn new(
        dir: PathBuf,
        size: (usize, usize),
        (kind, ground): (Kind, bool),
        steps: Vec<u64>,
        drawn: Option<Drawn>,
        threads: usize,
        budget_mb: usize,
    ) -> Result<Play, String> {
        let (grid, disk, tracks) =
            drawn.map_or((None, None, None), |d| (Some(d.grid), d.disk, d.tracks));
        let threads = if threads == 0 {
            default_threads()
        } else {
            threads
        };
        let shared = Arc::new(Shared {
            dir,
            size,
            kind,
            ground,
            steps,
            grid,
            disk,
            tracks,
            store: Mutex::new(Store::default()),
            wake: Condvar::new(),
            explorers: Mutex::new(Vec::new()),
            head: AtomicUsize::new(0),
            window: AtomicUsize::new(0),
            stop: AtomicBool::new(false),
        });
        // hours side by side, each on up to four threads (a drawn hour has serial parts)
        let nw = threads.div_ceil(4);
        for w in 0..nw {
            let per = (threads / nw + usize::from(w < threads % nw)).max(1);
            let pool = rayon::ThreadPoolBuilder::new()
                .num_threads(per)
                .thread_name(move |i| format!("toyclim-play-{w}.{i}"))
                .start_handler(|_| low_priority())
                .build()
                .map_err(|e| e.to_string())?;
            let sh = shared.clone();
            std::thread::Builder::new()
                .name(format!("toyclim-play-{w}"))
                .spawn(move || {
                    low_priority();
                    while let Some(i) = next_job(&sh) {
                        pool.install(|| prepare(&sh, i));
                    }
                })
                .map_err(|e| e.to_string())?;
        }
        Ok(Play {
            shared,
            budget: budget_mb.max(16) * 1_048_576,
            threads,
        })
    }

    pub fn kind(&self) -> &Kind {
        &self.shared.kind
    }

    /// Whether the hours are prepared at the drawn ground.
    pub fn ground(&self) -> bool {
        self.shared.ground
    }

    pub fn threads(&self) -> usize {
        self.threads
    }

    /// The play head is at `head`: forget hours behind it (but the one before), and queue the
    /// next hours in order, as many as the RAM budget holds, at most `ahead`.
    pub fn want(&mut self, head: usize, ahead: usize) {
        let n = self.shared.steps.len();
        if n == 0 {
            return;
        }
        let head = head % n;
        let dist = |i: usize| (i + n - head) % n;
        let window = ahead.min(n - 1);
        self.shared.head.store(head, Ordering::Relaxed);
        self.shared.window.store(window, Ordering::Relaxed);
        let mut st = self.shared.store.lock().unwrap();
        // forget what lies behind (the hour before stays: the step from it is interpolated)
        let keep = |i: usize| dist(i) <= window || dist(i) == n - 1;
        let gone: Vec<usize> = st.ready.keys().copied().filter(|&i| !keep(i)).collect();
        for i in gone {
            if let Some(h) = st.ready.remove(&i) {
                st.bytes -= h.bytes();
            }
        }
        // queued hours the head has left: not begun, so dropped
        let left: Vec<usize> = st.queued.iter().copied().filter(|&i| !keep(i)).collect();
        for i in left {
            st.queued.retain(|&q| q != i);
            st.pending.remove(&i);
        }
        // in order from the head, as many as the RAM holds (counting the hours under way)
        let mut flight = st.pending.len();
        let mut more = false;
        for k in 0..=window {
            let i = (head + k) % n;
            if st.ready.contains_key(&i) || st.pending.contains(&i) || st.missing.contains_key(&i) {
                continue;
            }
            // the next two hours always (else a small budget would stop the play for good)
            let need = st.bytes + (flight + 1) * st.largest.max(1);
            if (need > self.budget && k > 2) || flight >= 2 * self.threads {
                break;
            }
            st.pending.insert(i);
            st.queued.push(i);
            flight += 1;
            more = true;
        }
        drop(st);
        if more {
            self.shared.wake.notify_all();
        }
    }

    pub fn state(&self, index: usize) -> State {
        let st = self.shared.store.lock().unwrap();
        if st.ready.contains_key(&index) {
            State::Ready
        } else if st.missing.contains_key(&index) {
            State::Missing
        } else {
            State::Pending
        }
    }

    pub fn why(&self, index: usize) -> String {
        let st = self.shared.store.lock().unwrap();
        st.missing.get(&index).cloned().unwrap_or_default()
    }

    pub fn get(&self, index: usize) -> Option<Arc<Hour>> {
        self.shared.store.lock().unwrap().ready.get(&index).cloned()
    }

    /// Hours ready in a row after `from` (wrapping; missing hours count, as they are skipped).
    pub fn ready_ahead(&self, from: usize) -> usize {
        let n = self.shared.steps.len();
        let st = self.shared.store.lock().unwrap();
        (1..n)
            .take_while(|k| {
                let i = (from + k) % n;
                st.ready.contains_key(&i) || st.missing.contains_key(&i)
            })
            .count()
    }

    /// RAM in prepared hours \[bytes\] and the budget.
    pub fn memory(&self) -> (usize, usize) {
        (self.shared.store.lock().unwrap().bytes, self.budget)
    }
}

/// The queued hour nearest the play head (waits for one); None when the read-ahead ends.
fn next_job(sh: &Shared) -> Option<usize> {
    let n = sh.steps.len().max(1);
    let mut st = sh.store.lock().unwrap();
    loop {
        if sh.stop.load(Ordering::Relaxed) {
            return None;
        }
        let head = sh.head.load(Ordering::Relaxed);
        if let Some(k) = (0..st.queued.len()).min_by_key(|&k| (st.queued[k] + n - head) % n) {
            return Some(st.queued.swap_remove(k));
        }
        st = sh.wake.wait(st).unwrap();
    }
}

/// Prepare hour `i` on a worker (dropped if the head has left it meanwhile).
fn prepare(sh: &Arc<Shared>, i: usize) {
    let n = sh.steps.len();
    let head = sh.head.load(Ordering::Relaxed);
    let behind = (i + n - head) % n > sh.window.load(Ordering::Relaxed);
    let out = if behind {
        None
    } else {
        let mut ex = sh.explorers.lock().unwrap().pop();
        if ex.is_none() {
            ex = Explorer::open(&sh.dir, sh.size.0, sh.size.1).ok();
            if let Some(e) = ex.as_mut() {
                e.set_ground(sh.ground);
            }
        }
        // a panic in one hour makes it missing (as the explorer's own drawing does), and loses
        // that worker's copy of the run, not the worker
        let r = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            ex.as_mut().map_or_else(
                || Err("the run could not be opened".to_string()),
                |e| make(sh, e, sh.steps[i]),
            )
        }));
        match r {
            Ok(r) => {
                if let Some(e) = ex {
                    sh.explorers.lock().unwrap().push(e);
                }
                Some(r)
            }
            Err(_) => Some(Err(
                "this hour could not be prepared (an internal error)".into()
            )),
        }
    };
    let mut st = sh.store.lock().unwrap();
    st.pending.remove(&i);
    match out {
        Some(Ok(h)) => {
            let b = h.bytes();
            st.largest = st.largest.max(b);
            st.bytes += b;
            st.ready.insert(i, Arc::new(h));
        }
        Some(Err(e)) => {
            st.missing.insert(i, e);
        }
        None => {}
    }
}

fn make(sh: &Shared, ex: &mut Explorer, step: u64) -> Result<Hour, String> {
    let sel = TimeSel::Snapshot {
        step,
        anomaly: false,
    };
    match &sh.kind {
        Kind::Winds(l, with_storms) => {
            let mut f = ex.wind(*l, sel)?;
            let (mut iso, mut centres) = if *l == WindLevel::Surface && ex.pressure_available(sel) {
                let (img, c) = ex.pressure(sel)?;
                let c = c
                    .iter()
                    .flat_map(|c| [c.lat, c.lon, c.hpa, if c.high { 1.0 } else { 0.0 }])
                    .collect();
                (Some(img.data), c)
            } else {
                (None, Vec::new())
            };
            if let (true, Some(t), Some(dg)) = (*with_storms, &sh.tracks, &sh.grid) {
                if let Some(h) = HourStorms::read(&mut ex.archive, step, t)? {
                    let layer = h.layer(dg, t);
                    let radius = ex.archive.planet.radius;
                    let paths = storm_paths(t, &ex.centre_steps(step));
                    add_storms(
                        &layer,
                        dg,
                        radius,
                        *l,
                        sh.size,
                        &mut f.data,
                        iso.as_deref_mut(),
                        &mut centres,
                        &paths,
                    );
                }
            }
            Ok(Hour::Winds {
                flow: f.data,
                range: f.value_range,
                iso,
                centres,
            })
        }
        Kind::Planet => {
            let surface = ex.surface_rgba(sel)?;
            let bright = ex.available(&Product::CloudBrightness, sel);
            let p = if bright {
                Product::CloudBrightness
            } else {
                Product::Clouds
            };
            let clouds = ex.product(&p, sel).ok().map(|c| c.data);
            Ok(Hour::Planet {
                surface,
                clouds,
                bright,
            })
        }
        Kind::Field(name) => {
            let p = Product::parse(name, 0).ok_or_else(|| format!("unknown product {name}"))?;
            let img = ex.product(&p, sel)?;
            Ok(Hour::Field {
                data: img.data,
                unit: img.unit,
                range: img.range,
            })
        }
        Kind::Detail { planet } => {
            let dg = sh.grid.as_ref().ok_or("drawn detail: no grid")?;
            let surface = if *planet {
                Some(ex.surface_rgba(sel)?)
            } else {
                None
            };
            // kept on disk from an earlier viewing (the same numbers, bit for bit)
            let storms = sh.tracks.is_some();
            if let Some((d, ms)) = sh.disk.as_ref().and_then(|c| c.load(step, storms)) {
                return Ok(Hour::Detail {
                    drawn: Arc::new(d),
                    ms,
                    surface,
                });
            }
            let t0 = std::time::Instant::now();
            // exactly as the viewer draws a paused hour (ClimateArchive::start_drawing)
            let mut d = HourInputs::read(&mut ex.archive, step, sh.tracks.clone())
                .map_err(|e| format!("drawn detail: {e}"))?
                .draw(dg);
            let ms = t0.elapsed().as_secs_f64() * 1e3;
            if let Some(c) = &sh.disk {
                // not kept (full, or not writable): drawn again the next time
                c.store(step, &d, ms, storms).ok();
            }
            // the picture (shader and clicked values, `eval_at`) is drawn from the cells and the
            // waves alone: the values at the fine points are not kept (about 25 MB an hour at T42)
            for v in [
                &mut d.g,
                &mut d.cover,
                &mut d.rain,
                &mut d.cover_first,
                &mut d.rain_first,
            ] {
                *v = Vec::new();
            }
            d.water = None;
            Ok(Hour::Detail {
                drawn: Arc::new(d),
                ms,
                surface,
            })
        }
    }
}

/// The invented storms of `layer` added to a winds map's images on the display grid `size`:
/// the wind of `level` (`flow`: \[u, v, value, weight\] per pixel; the surface and 850 hPa
/// winds only, rule 8: none at 250 hPa), the sea-level pressure \[hPa\] (`iso`) and a low
/// centre at each storm (`centres`: lat, lon, hPa, 2 = an invented storm's centre). The
/// model's cell means stay (the storms' closure, [`StormLayer::at`]).
#[allow(clippy::too_many_arguments)]
/// The vortex centres of each track over the saved hours `steps` (unit vectors), by track
/// id: where a storm's model low was during the hours the H and L marks are averaged over
/// (`Explorer::centre_steps`).
pub fn storm_paths(tracks: &[Track], steps: &[u64]) -> Vec<(u32, Vec<[f64; 3]>)> {
    tracks
        .iter()
        .filter_map(|t| {
            let pts: Vec<[f64; 3]> = t
                .points
                .iter()
                .filter(|p| steps.contains(&p.step))
                .map(|p| p.vortex.centre)
                .collect();
            (!pts.is_empty()).then_some((t.id, pts))
        })
        .collect()
}

/// Drop the model's L marks (`centres`: [lat°, lon°, hPa, kind] each, kind 0 a low) that are
/// a storm's own low, drawn once as the storm: within `r0` \[m\] of its centre now or of
/// where its model low was in any hour of `path` (the marks are found on the mean pressure
/// of a day of hours, `Explorer::centre_steps`, so a moving storm's low lies along its path).
pub fn drop_model_lows(
    centres: &mut Vec<f64>,
    centre: [f64; 3],
    path: &[[f64; 3]],
    r0: f64,
    radius: f64,
) {
    let near = |la: f64, lo: f64| {
        let (la, lo) = (la.to_radians(), lo.to_radians());
        let x = [la.cos() * lo.cos(), la.cos() * lo.sin(), la.sin()];
        std::iter::once(&centre)
            .chain(path)
            .any(|c| storms::angle(*c, x) * radius < r0)
    };
    let mut kept = Vec::with_capacity(centres.len());
    for c in centres.chunks(4) {
        if !(c[3] == 0.0 && near(c[0], c[1])) {
            kept.extend_from_slice(c);
        }
    }
    *centres = kept;
}

#[allow(clippy::too_many_arguments)]
pub fn add_storms(
    layer: &StormLayer,
    dg: &DetailGrid,
    radius: f64,
    level: WindLevel,
    size: (usize, usize),
    flow: &mut [f32],
    mut iso: Option<&mut [f32]>,
    centres: &mut Vec<f64>,
    paths: &[(u32, Vec<[f64; 3]>)],
) {
    if layer.storms.is_empty() || level == WindLevel::P250 {
        return;
    }
    let (w, h) = size;
    storms::on_display(layer, dg, radius, w, h, |q, a| {
        let add = if level == WindLevel::Surface {
            a.sfc
        } else {
            a.w850
        };
        if let Some(px) = flow.get_mut(4 * q..4 * q + 2) {
            px[0] += add[0] as f32;
            px[1] += add[1] as f32;
        }
        if let Some(p) = iso.as_deref_mut().and_then(|v| v.get_mut(q)) {
            *p += (a.psl / 100.0) as f32;
        }
    });
    if let Some(iso) = iso {
        for s in &layer.storms {
            let lat = s.centre[2].clamp(-1.0, 1.0).asin();
            let lon = s.centre[1]
                .atan2(s.centre[0])
                .rem_euclid(std::f64::consts::TAU);
            let row =
                ((std::f64::consts::FRAC_PI_2 - lat) / std::f64::consts::PI * h as f64) as usize;
            let col = (lon / std::f64::consts::TAU * w as f64) as usize;
            let hpa = iso
                .get(row.min(h - 1) * w + col.min(w - 1))
                .copied()
                .unwrap_or(0.0);
            let path = paths
                .iter()
                .find(|(id, _)| *id == s.id)
                .map_or(&[][..], |(_, p)| p.as_slice());
            drop_model_lows(centres, s.centre, path, s.r0, radius);
            centres.extend_from_slice(&[lat.to_degrees(), lon.to_degrees(), hpa as f64, 2.0]);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn unit(lat: f64, lon: f64) -> [f64; 3] {
        let (la, lo) = (lat.to_radians(), lon.to_radians());
        [la.cos() * lo.cos(), la.cos() * lo.sin(), la.sin()]
    }

    /// Code review of 2026-12-21: the model's L of a moving storm, found on the day's mean
    /// pressure, lies up to half a day's movement from the storm's centre now; it is the
    /// same low when it lies near the storm's path over the averaged hours. Highs and far
    /// lows stay.
    #[test]
    fn a_storms_own_low_is_dropped_along_its_path() {
        let r = 6.371e6;
        let r0 = 300e3;
        // storm at 20° N 130° E now; 12 h earlier at 20° N 135° E (about 520 km east)
        let now = unit(20.0, 130.0);
        let path = [unit(20.0, 135.0), unit(20.0, 132.5), now];
        let marks = vec![
            20.0, 134.5, 990.0, 0.0, // the daily-mean low, near the path's start
            20.0, 134.5, 1015.0, 1.0, // a high there (not a low)
            40.0, 160.0, 995.0, 0.0, // a far low
        ];
        let mut c = marks.clone();
        drop_model_lows(&mut c, now, &[], r0, r);
        assert_eq!(
            c.len(),
            12,
            "now only: the mean low is kept (the review's double L)"
        );
        let mut c = marks;
        drop_model_lows(&mut c, now, &path, r0, r);
        assert_eq!(c, vec![20.0, 134.5, 1015.0, 1.0, 40.0, 160.0, 995.0, 0.0]);
    }
}
