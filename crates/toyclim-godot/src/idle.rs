//! Idle read-ahead to disk (owner, 2026-12-18, question 114 ruling 7): while the viewer is
//! paused on a drawn map, the hours after the one shown are drawn at low priority and kept in
//! the run's disk cache ([`DiskCache`]), up to its limit, so that a later playback or step
//! finds them ready. Nothing is shown from here: an hour is drawn exactly as the viewer draws a
//! paused hour ([`HourInputs`], with the invented storms when the switch is on) and written
//! only to disk.
//!
//! One worker per run and cache, made once: the viewer moves it to the hour shown
//! ([`Idle::aim`]) and pauses it ([`Idle::pause`]) while it is not wanted; it ends when dropped
//! ([`Idle::stop`] also waits for the hour under way).

use crate::disk_cache::{DiskCache, Refused};
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, AtomicU8, AtomicUsize, Ordering};
use std::sync::Arc;
use toyclim_core::atlas::detail::storms::Track;
use toyclim_core::atlas::detail::{DetailGrid, HourInputs};
use toyclim_core::atlas::RunArchive;

/// What the idle read-ahead is doing.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum State {
    /// Drawing the next hours.
    Running = 0,
    /// Every hour of the run that can be drawn is on disk.
    Done = 1,
    /// The disk cache's limit is reached.
    Full = 2,
    /// Paused (not wanted now), or the run could not be opened.
    Paused = 3,
}

struct Shared {
    /// The "Now" index shown: hours are drawn from the one after it.
    from: AtomicUsize,
    active: AtomicBool,
    stop: AtomicBool,
    kept: AtomicUsize,
    state: AtomicU8,
}

/// The idle read-ahead of one run (stopped when dropped).
pub struct Idle {
    shared: Arc<Shared>,
    total: usize,
    worker: Option<std::thread::JoinHandle<()>>,
}

impl Drop for Idle {
    fn drop(&mut self) {
        // the hour under way finishes and is kept; the worker ends after it (not joined)
        self.shared.stop.store(true, Ordering::Relaxed);
    }
}

/// Threads of the idle read-ahead: half of what playback uses (it runs while the viewer is
/// idle, at nice 10, and should leave the machine usable).
pub fn threads() -> usize {
    (crate::play::default_threads() / 2).max(1)
}

impl Idle {
    /// The worker of the run in `dir` and its `disk` cache, paused. `steps`: the run's "Now"
    /// timeline; `tracks`: the run's storm tracks (the switch on), None without storms.
    pub fn new(
        dir: PathBuf,
        grid: Arc<DetailGrid>,
        disk: Arc<DiskCache>,
        steps: Vec<u64>,
        tracks: Option<Arc<Vec<Track>>>,
    ) -> Result<Idle, String> {
        let total = steps.len();
        let shared = Arc::new(Shared {
            from: AtomicUsize::new(0),
            active: AtomicBool::new(false),
            stop: AtomicBool::new(false),
            kept: AtomicUsize::new(0),
            state: AtomicU8::new(State::Paused as u8),
        });
        let pool = rayon::ThreadPoolBuilder::new()
            .num_threads(threads())
            .thread_name(|i| format!("toyclim-idle.{i}"))
            .start_handler(|_| crate::play::low_priority())
            .build()
            .map_err(|e| e.to_string())?;
        let sh = shared.clone();
        let worker = std::thread::Builder::new()
            .name("toyclim-idle".into())
            .spawn(move || {
                crate::play::low_priority();
                pool.install(|| run(&dir, &grid, &disk, &steps, tracks, &sh));
            })
            .map_err(|e| e.to_string())?;
        Ok(Idle {
            shared,
            total,
            worker: Some(worker),
        })
    }

    /// Draw the hours after "Now" index `from` (wrapping round the timeline).
    pub fn aim(&self, from: usize) {
        self.shared.from.store(from, Ordering::Relaxed);
        self.shared.active.store(true, Ordering::Relaxed);
    }

    /// Draw nothing more for now (the hour under way is finished and kept).
    pub fn pause(&self) {
        self.shared.active.store(false, Ordering::Relaxed);
    }

    /// End the worker and wait for the hour under way (before the cache is removed or
    /// reopened).
    pub fn stop(mut self) {
        self.shared.stop.store(true, Ordering::Relaxed);
        if let Some(w) = self.worker.take() {
            w.join().ok();
        }
    }

    /// Hours of the run on disk, the run's hours, and the state.
    pub fn progress(&self) -> (usize, usize, State) {
        let s = if !self.shared.active.load(Ordering::Relaxed) {
            State::Paused
        } else {
            match self.shared.state.load(Ordering::Relaxed) {
                0 => State::Running,
                1 => State::Done,
                2 => State::Full,
                _ => State::Paused,
            }
        };
        (self.shared.kept.load(Ordering::Relaxed), self.total, s)
    }
}

/// The worker: while active, the first hour after `from` that is not on disk is drawn and
/// kept; paused, it waits.
fn run(
    dir: &std::path::Path,
    dg: &DetailGrid,
    disk: &DiskCache,
    steps: &[u64],
    tracks: Option<Arc<Vec<Track>>>,
    sh: &Shared,
) {
    let storms = tracks.is_some();
    let Ok(mut a) = RunArchive::open(dir) else {
        sh.state.store(State::Paused as u8, Ordering::Relaxed);
        return;
    };
    let n = steps.len();
    // hours the viewer cannot draw (no inputs): skipped from then on
    let mut missing = vec![false; n];
    let wait = std::time::Duration::from_millis(200);
    while !sh.stop.load(Ordering::Relaxed) {
        // counted here, not by the window: the files are the truth (the window draws too)
        let on_disk: Vec<bool> = steps.iter().map(|&s| disk.has(s, storms)).collect();
        sh.kept
            .store(on_disk.iter().filter(|&&x| x).count(), Ordering::Relaxed);
        if !sh.active.load(Ordering::Relaxed) || n == 0 {
            std::thread::sleep(wait);
            continue;
        }
        if disk.is_full() {
            sh.state.store(State::Full as u8, Ordering::Relaxed);
            std::thread::sleep(wait);
            continue;
        }
        let from = sh.from.load(Ordering::Relaxed);
        let Some(i) = (1..=n)
            .map(|k| (from + k) % n)
            .find(|&i| !on_disk[i] && !missing[i])
        else {
            sh.state.store(State::Done as u8, Ordering::Relaxed);
            std::thread::sleep(wait);
            continue;
        };
        sh.state.store(State::Running as u8, Ordering::Relaxed);
        let step = steps[i];
        let t0 = std::time::Instant::now();
        // exactly as the viewer draws a paused hour (ClimateArchive::start_drawing)
        let Ok(inputs) = HourInputs::read(&mut a, step, tracks.clone()) else {
            // an hour without drawn detail: skipped, as the viewer skips it
            missing[i] = true;
            continue;
        };
        let d = inputs.draw(dg);
        let ms = t0.elapsed().as_secs_f64() * 1e3;
        match disk.store(step, &d, ms, storms) {
            Ok(_) => {}
            Err(Refused::Full) => sh.state.store(State::Full as u8, Ordering::Relaxed),
            // not writable: not tried again
            Err(Refused::Io) => missing[i] = true,
        }
    }
}
