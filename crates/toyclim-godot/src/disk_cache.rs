//! Drawn hours kept on disk beside the run (owner, 2026-12-18, ruling 2): derived data in
//! `<run>/viewer-cache/drawn/` (never in git: run folders live under the ignored `out/`), one
//! file per "Now" step with the cells' numbers and the pattern's waves exactly
//! ([`Detail::to_bytes`]), so that a second viewing starts at once and shows the same pictures.
//! The folder is made afresh when the drawing's version ([`detail::DRAW_VERSION`]) or source
//! (`atlas/detail.rs`, hashed when built), its seed, fineness or texture size, or any file of
//! the run (name, size, time) changes. A limit on its size stops new
//! files, never removes old ones.

use std::hash::{Hash, Hasher};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use toyclim_core::atlas::detail::{self, Detail};

/// The cache's folder in a run folder (left out of the run's fingerprint).
pub const FOLDER: &str = "viewer-cache";

pub struct DiskCache {
    dir: PathBuf,
    limit: u64,
    used: AtomicU64,
    /// The largest hour kept (0: none yet), for [`DiskCache::is_full`].
    hour: AtomicU64,
}

/// Why an hour was not kept.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Refused {
    /// The limit is reached.
    Full,
    /// The file could not be written.
    Io,
}

impl DiskCache {
    /// Open (or make afresh) the cache of drawn hours of the run in `run`, at most `limit_mb`
    /// on disk in all (hours with invented storms and without, and the cell map). None if
    /// the folder cannot be written (the viewer then draws every hour).
    pub fn open(run: &Path, limit_mb: u64) -> Option<DiskCache> {
        let dir = run.join(FOLDER).join("drawn");
        let key = format!(
            "toyclim drawn detail\nversion {}\nsource {:016x}\nseed {}\nfineness {}\ntexture {:?}\nrun {:016x}\n",
            detail::DRAW_VERSION,
            source_hash(),
            detail::VIEWER_SEED,
            detail::VIEWER_SUB,
            detail::VIEWER_TEX,
            fingerprint(run)
        );
        let key_file = dir.join("key.txt");
        if std::fs::read_to_string(&key_file).ok().as_deref() != Some(key.as_str()) {
            if dir.exists() {
                std::fs::remove_dir_all(&dir).ok()?;
            }
            std::fs::create_dir_all(&dir).ok()?;
            std::fs::write(&key_file, &key).ok()?;
        }
        let (mut used, mut hour) = (0, 0);
        for e in std::fs::read_dir(&dir).ok()?.flatten() {
            let Ok(m) = e.metadata() else { continue };
            used += m.len();
            let name = e.file_name();
            let name = name.to_string_lossy();
            let stem = name.strip_suffix(".bin").map(|n| n.trim_end_matches('s'));
            if stem.is_some_and(|n| n.parse::<u64>().is_ok()) {
                hour = hour.max(m.len());
            }
        }
        Some(DiskCache {
            dir,
            limit: limit_mb.saturating_mul(1_048_576),
            used: AtomicU64::new(used),
            hour: AtomicU64::new(hour),
        })
    }

    /// The file of `step`, drawn with the run's invented storms (`storms`) or without: they
    /// are different pictures.
    fn file(&self, step: u64, storms: bool) -> PathBuf {
        self.dir
            .join(format!("{step}{}.bin", if storms { "s" } else { "" }))
    }

    /// Whether the drawn hour of `step` (with storms or without) is kept.
    pub fn has(&self, step: u64, storms: bool) -> bool {
        self.file(step, storms).exists()
    }

    /// Whether another hour (as large as the largest kept) no longer fits under the limit.
    pub fn is_full(&self) -> bool {
        self.used.load(Ordering::Relaxed) + self.hour.load(Ordering::Relaxed).max(1) > self.limit
    }

    /// The drawn hour of `step` (with storms or without) if it is kept (and reads back whole).
    pub fn load(&self, step: u64, storms: bool) -> Option<(Detail, f64)> {
        let b = std::fs::read(self.file(step, storms)).ok()?;
        let (ms, rest) = b.split_at_checked(8)?;
        let ms = f64::from_le_bytes(ms.try_into().ok()?);
        Some((Detail::from_bytes(rest)?, ms))
    }

    /// Keep the drawn hour of `step` (`ms`: the time its drawing took; `storms`: drawn with
    /// the run's storms), unless the limit is reached or it is kept already. Written whole or
    /// not at all, and once: a written file linked into place, which fails if another writer
    /// placed the hour first. The bytes added (0: kept already).
    pub fn store(&self, step: u64, d: &Detail, ms: f64, storms: bool) -> Result<u64, Refused> {
        let path = self.file(step, storms);
        if path.exists() {
            return Ok(0);
        }
        let mut b = ms.to_le_bytes().to_vec();
        b.extend_from_slice(&d.to_bytes());
        let n = b.len() as u64;
        if self.used.fetch_add(n, Ordering::Relaxed) + n > self.limit {
            self.used.fetch_sub(n, Ordering::Relaxed);
            self.hour.fetch_max(n, Ordering::Relaxed);
            return Err(Refused::Full);
        }
        let tmp = self.dir.join(format!(
            ".{step}{storms}.{:?}.tmp",
            std::thread::current().id()
        ));
        let placed = std::fs::write(&tmp, &b).and_then(|()| std::fs::hard_link(&tmp, &path));
        std::fs::remove_file(&tmp).ok();
        match placed {
            Ok(()) => {
                self.hour.fetch_max(n, Ordering::Relaxed);
                Ok(n)
            }
            Err(e) => {
                self.used.fetch_sub(n, Ordering::Relaxed);
                if e.kind() == std::io::ErrorKind::AlreadyExists {
                    // another writer (the window or the idle drawing) placed it first
                    Ok(0)
                } else {
                    Err(Refused::Io)
                }
            }
        }
    }

    /// The run's cell map ([`detail::DetailGrid::cell_map`] at [`detail::VIEWER_TEX`]), made
    /// with `make` and kept the first time (it takes seconds; 32 MB at the viewer's size).
    pub fn cell_map(&self, make: impl FnOnce() -> Vec<f32>) -> Vec<f32> {
        let path = self.dir.join("cellmap.bin");
        let (w, h) = detail::VIEWER_TEX;
        if let Ok(b) = std::fs::read(&path) {
            if b.len() == 4 * w * h {
                return b
                    .as_chunks::<4>()
                    .0
                    .iter()
                    .map(|c| f32::from_le_bytes(*c))
                    .collect();
            }
        }
        let m = make();
        let b: Vec<u8> = m.iter().flat_map(|x| x.to_le_bytes()).collect();
        let n = b.len() as u64;
        let tmp = self
            .dir
            .join(format!(".cellmap.{:?}.tmp", std::thread::current().id()));
        if std::fs::write(&tmp, &b).is_ok() && std::fs::rename(&tmp, &path).is_ok() {
            self.used.fetch_add(n, Ordering::Relaxed);
        } else {
            std::fs::remove_file(&tmp).ok();
        }
        m
    }

    /// Bytes on disk and the limit.
    pub fn usage(&self) -> (u64, u64) {
        (self.used.load(Ordering::Relaxed), self.limit)
    }
}

/// The drawing's source (`atlas/detail.rs`: the grid, its cell map, the reading of a step,
/// the drawing and its bytes; `detail/storms.rs`; `atlas/archive.rs`, which lists the steps
/// the hours and the storm tracks are drawn from), hashed at compile time: any change to it,
/// also one that [`detail::DRAW_VERSION`] and its pinned test do not see, makes the cache
/// afresh.
fn source_hash() -> u64 {
    const SOURCE: &[u8] = include_bytes!("../../toyclim-core/src/atlas/detail.rs");
    const STORMS: &[u8] = include_bytes!("../../toyclim-core/src/atlas/detail/storms.rs");
    const ARCHIVE: &[u8] = include_bytes!("../../toyclim-core/src/atlas/archive.rs");
    let mut h = std::collections::hash_map::DefaultHasher::new();
    SOURCE.hash(&mut h);
    STORMS.hash(&mut h);
    ARCHIVE.hash(&mut h);
    h.finish()
}

/// Every file of the run (below `run`, but the cache): relative path, size and modification
/// time, hashed. Any change to the run gives another number.
fn fingerprint(run: &Path) -> u64 {
    let mut files = Vec::new();
    let mut todo = vec![run.to_path_buf()];
    while let Some(d) = todo.pop() {
        let Ok(rd) = std::fs::read_dir(&d) else {
            continue;
        };
        for e in rd.flatten() {
            let p = e.path();
            if p.file_name().is_some_and(|n| n == FOLDER) && d == run {
                continue;
            }
            let Ok(m) = e.metadata() else { continue };
            if m.is_dir() {
                todo.push(p);
            } else {
                let t = m
                    .modified()
                    .ok()
                    .and_then(|t| t.duration_since(std::time::UNIX_EPOCH).ok())
                    .map_or(0, |d| d.as_nanos());
                let rel = p
                    .strip_prefix(run)
                    .unwrap_or(&p)
                    .to_string_lossy()
                    .into_owned();
                files.push((rel, m.len(), t));
            }
        }
    }
    files.sort();
    let mut h = std::collections::hash_map::DefaultHasher::new();
    files.hash(&mut h);
    h.finish()
}
