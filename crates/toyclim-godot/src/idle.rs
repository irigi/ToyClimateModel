//! Idle read-ahead to disk (owner, 2026-12-18, question 114 ruling 7): while the viewer is
//! paused on a drawn map, the hours after the one shown are drawn at low priority and kept in
//! the run's disk cache ([`DiskCache`]), up to its limit, so that a later playback or step
//! finds them ready. Nothing is shown from here: an hour is drawn exactly as the viewer draws a
//! paused hour (`ClimateArchive::start_drawing`: [`detail::draw`] then `settle`) and written
//! only to disk.

use crate::disk_cache::DiskCache;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, AtomicU8, AtomicUsize, Ordering};
use std::sync::Arc;
use toyclim_core::atlas::detail::{self, DetailGrid, SnapshotWeather};
use toyclim_core::atlas::RunArchive;

/// What the idle read-ahead is doing.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum State {
    /// Drawing the next hours.
    Running = 0,
    /// Every hour of the run is on disk.
    Done = 1,
    /// The disk cache's limit is reached.
    Full = 2,
    /// Stopped (the play started, the map or run changed) or failed.
    Stopped = 3,
}

/// One idle read-ahead from a "Now" index onwards (stopped when dropped).
pub struct Idle {
    from: usize,
    stop: Arc<AtomicBool>,
    kept: Arc<AtomicUsize>,
    state: Arc<AtomicU8>,
    total: usize,
}

impl Drop for Idle {
    fn drop(&mut self) {
        // the hour under way finishes and is kept; the worker ends after it (not joined)
        self.stop.store(true, Ordering::Relaxed);
    }
}

/// Threads of the idle read-ahead: half of what playback uses (it runs while the viewer is
/// idle, at nice 10, and should leave the machine usable).
pub fn threads() -> usize {
    (crate::play::default_threads() / 2).max(1)
}

impl Idle {
    /// Start drawing the hours after `from` (wrapping round the timeline) that are not on
    /// `disk`, each once, at low priority. `steps`: the run's "Now" timeline.
    pub fn start(
        dir: PathBuf,
        grid: Arc<DetailGrid>,
        disk: Arc<DiskCache>,
        steps: Vec<u64>,
        from: usize,
    ) -> Result<Idle, String> {
        let n = steps.len();
        let kept = Arc::new(AtomicUsize::new(
            steps.iter().filter(|&&s| disk.has(s)).count(),
        ));
        let stop = Arc::new(AtomicBool::new(false));
        let state = Arc::new(AtomicU8::new(State::Running as u8));
        let pool = rayon::ThreadPoolBuilder::new()
            .num_threads(threads())
            .thread_name(|i| format!("toyclim-idle.{i}"))
            .start_handler(|_| crate::play::low_priority())
            .build()
            .map_err(|e| e.to_string())?;
        let (k, st, sp) = (kept.clone(), state.clone(), stop.clone());
        std::thread::Builder::new()
            .name("toyclim-idle".into())
            .spawn(move || {
                crate::play::low_priority();
                let end = pool.install(|| run(&dir, &grid, &disk, &steps, from, &sp, &k));
                st.store(end as u8, Ordering::Relaxed);
            })
            .map_err(|e| e.to_string())?;
        Ok(Idle {
            from,
            stop,
            kept,
            state,
            total: n,
        })
    }

    /// The index it started from.
    pub fn from(&self) -> usize {
        self.from
    }

    /// Hours of the run on disk, the run's hours, and the state.
    pub fn progress(&self) -> (usize, usize, State) {
        let s = match self.state.load(Ordering::Relaxed) {
            0 => State::Running,
            1 => State::Done,
            2 => State::Full,
            _ => State::Stopped,
        };
        (self.kept.load(Ordering::Relaxed), self.total, s)
    }
}

/// Draw and keep the hours after `from`; how it ended.
fn run(
    dir: &std::path::Path,
    dg: &DetailGrid,
    disk: &DiskCache,
    steps: &[u64],
    from: usize,
    stop: &AtomicBool,
    kept: &AtomicUsize,
) -> State {
    let Ok(mut a) = RunArchive::open(dir) else {
        return State::Stopped;
    };
    let n = steps.len();
    // the size of one kept hour, for the limit (the largest seen; none yet: no guess)
    let mut size = 0u64;
    for k in 1..=n {
        if stop.load(Ordering::Relaxed) {
            return State::Stopped;
        }
        let step = steps[(from + k) % n];
        if disk.has(step) {
            continue;
        }
        if size > 0 && disk.full(size) {
            return State::Full;
        }
        let Ok(w) = SnapshotWeather::read(&mut a, step) else {
            // an hour without drawn detail: skipped, as the viewer skips it
            continue;
        };
        let (radius, time) = (a.planet.radius, step as f64 * a.dt);
        let t0 = std::time::Instant::now();
        // exactly as the viewer draws a paused hour (ClimateArchive::start_drawing)
        let mut d = detail::draw(dg, &w.cells(), radius, time, detail::VIEWER_SEED);
        d.settle(dg, &w.cells());
        let ms = t0.elapsed().as_secs_f64() * 1e3;
        match disk.store(step, &d, ms) {
            Some(bytes) => {
                size = size.max(bytes);
                kept.fetch_add(1, Ordering::Relaxed);
            }
            None if disk.full(size.max(1)) => return State::Full,
            None => {}
        }
    }
    State::Done
}
