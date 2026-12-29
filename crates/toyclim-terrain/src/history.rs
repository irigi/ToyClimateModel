//! The moments of a plate history as files (SPEC.md P10, G5): `worlds/<name>/history/`, written by
//! `toyclim world generate --history <Myr>` and read by the viewer's plate-history mode.
//!
//! - `history.json` ([`Meta`]): the format's number, the grid, the times, and per moment the sea level,
//!   the plates with their motion, and which piece lies on top where two converge; the joins and splits so
//!   far; the hotspots (fixed in the world frame).
//! - one `.npy` (float32) per field of [`FIELDS`], shape `[moment][cell]`, on the cells of
//!   [`Icosphere::new`]`(level)` (the grid is made again from its level, it is not stored).
//!
//! The physical values are first rounded to the digits `moment.csv` prints (0.1 m, 0.001 Myr), so a float32
//! printed again gives the CSV's text (row (b)); rounding the f64 to float32 directly changes the last
//! printed digit of about one thickness in a hundred.
//!
//! Recording only reads the history: it draws nothing and changes nothing (acceptance row (a)).

use crate::grid::Icosphere;
use crate::plates::rift::RiftKind;
use crate::plates::{Plates, V3};
use serde::{Deserialize, Serialize};
use std::path::Path;

/// Number of the format; a reader refuses another.
pub const FORMAT: u32 = 1;
/// Folder of the history in a world's folder.
pub const FOLDER: &str = "history";

/// The fields, in the order of [`History::fields`].
pub const FIELDS: [(&str, &str); 8] = [
    ("piece", "number of the rigid piece"),
    ("plate", "number of the plate"),
    ("continental", "1 continental crust, 0 oceanic"),
    ("thickness", "crust thickness [m]"),
    ("elevation", "height above the moment's sea level [m]"),
    ("age", "age of the crust [Myr]"),
    (
        "belt",
        "time since the last mountain building [Myr]; NaN where none",
    ),
    ("plume", "hotspot crust on sea floor, part of thickness [m]"),
];

/// Motion of one plate at a moment: that of the step that ended there, or the new one where the plate
/// was split at that moment. The start has the motions of the first step, which are drawn in it.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct PlateMotion {
    pub plate: u64,
    /// Euler pole (unit vector, world frame: x to 0° E, z to the north pole).
    pub pole: V3,
    /// Angular speed \[rad/Myr\].
    pub omega: f64,
}

/// Two pieces of different plates that converge, and the one on top. None at the start. (Continental crust lies above oceanic whatever this
/// says: `Plates::above`.)
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct OnTop {
    pub pieces: (u64, u64),
    pub top: u64,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct MomentMeta {
    pub time_myr: f64,
    /// Sea level above the history's datum \[m\]; `elevation` is already above it.
    pub sea_level_m: f64,
    pub plates: Vec<PlateMotion>,
    pub on_top: Vec<OnTop>,
}

/// Plate `joined` became part of `plate`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct JoinEvent {
    pub time_myr: f64,
    pub plate: u64,
    pub joined: u64,
}

/// Plate `new` left `plate`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct SplitEvent {
    pub time_myr: f64,
    pub plate: u64,
    pub new: u64,
    pub kind: RiftKind,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Meta {
    pub format: u32,
    pub seed: u64,
    /// Icosphere level and its number of cells.
    pub level: usize,
    pub cells: usize,
    pub radius_km: f64,
    /// The interval asked for \[Myr\]; the times are those of the first steps that reached its
    /// multiples.
    pub every_myr: f64,
    pub moments: Vec<MomentMeta>,
    pub joins: Vec<JoinEvent>,
    pub splits: Vec<SplitEvent>,
    pub hotspots: Vec<V3>,
    /// Name and meaning of every field file.
    pub fields: Vec<(String, String)>,
}

/// A history's moments in memory.
#[derive(Debug, Clone)]
pub struct History {
    pub meta: Meta,
    /// Per field of [`FIELDS`]: `[moment][cell]`.
    pub fields: Vec<Vec<f32>>,
}

/// `x` with `digits` decimals, rounded as the CSV's formatting rounds.
fn printed(x: f64, digits: usize) -> f64 {
    format!("{x:.digits$}").parse().unwrap_or(f64::NAN)
}

/// The motion of every plate now, by plate number.
fn motions(h: &Plates) -> Vec<PlateMotion> {
    let mut plates: Vec<PlateMotion> = Vec::new();
    for p in &h.plates {
        if !plates.iter().any(|q| q.plate == p.plate) {
            plates.push(PlateMotion {
                plate: p.plate,
                pole: p.pole,
                omega: p.omega,
            });
        }
    }
    plates.sort_by_key(|p| p.plate);
    plates
}

/// Collects the moments while a history runs.
pub struct Recorder {
    every: f64,
    /// The next multiple of `every` to record.
    next: u64,
    /// The start's motions are still to be taken from the first step.
    start_at_rest: bool,
    moments: Vec<MomentMeta>,
    fields: Vec<Vec<f32>>,
}

/// Largest history kept in memory and on disk \[bytes\].
const LIMIT_BYTES: f64 = 4.0e9;

impl Recorder {
    /// `every` \[Myr\] over a history of `myr` on an icosphere of `level`. Refuses an interval that is
    /// not positive, or a history larger than 4 GB.
    pub fn new(every: f64, myr: f64, level: usize) -> Result<Self, String> {
        // false also for NaN
        if !(every > 0.0 && every.is_finite()) {
            return Err(format!(
                "--history: the interval must be positive, not {every}"
            ));
        }
        let cells = 10.0 * 4f64.powi(level as i32) + 2.0;
        let bytes = (myr / every + 2.0) * cells * (4 * FIELDS.len()) as f64;
        if bytes > LIMIT_BYTES {
            return Err(format!(
                "--history {every}: the moments would take {:.1} GB (at most {:.0}); use a longer interval",
                bytes / 1e9,
                LIMIT_BYTES / 1e9
            ));
        }
        Ok(Recorder {
            every,
            next: 0,
            start_at_rest: false,
            moments: Vec::new(),
            fields: vec![Vec::new(); FIELDS.len()],
        })
    }

    /// Call at the start and after every step: keeps the moment if it is the first to reach the next
    /// multiple of the interval.
    pub fn observe(&mut self, h: &Plates) {
        if h.time == 0.0 {
            self.start_at_rest = true;
        } else if std::mem::take(&mut self.start_at_rest) {
            let now = motions(h);
            for p in &mut self.moments[0].plates {
                if let Some(q) = now.iter().find(|q| q.plate == p.plate) {
                    *p = q.clone();
                }
            }
        }
        if h.time < self.next as f64 * self.every - 1e-6 {
            return;
        }
        self.keep(h);
        // a step longer than the interval gives one moment, not one per multiple passed
        while self.next as f64 * self.every <= h.time + 1e-6 {
            self.next += 1;
        }
    }

    fn keep(&mut self, h: &Plates) {
        let m = h.moment();
        let np = h.plates.len();
        let mut on_top = Vec::new();
        for p in 0..np {
            for q in p + 1..np {
                // two plates that joined in this step still have their entry
                if h.plates[p].plate == h.plates[q].plate {
                    continue;
                }
                if let Some(u) = h.upper[p * np + q] {
                    on_top.push(OnTop {
                        pieces: (h.plates[p].id, h.plates[q].id),
                        top: h.plates[u].id,
                    });
                }
            }
        }
        self.moments.push(MomentMeta {
            time_myr: h.time,
            sea_level_m: m.sea_level,
            plates: motions(h),
            on_top,
        });
        let f = &mut self.fields;
        for w in 0..m.owner.len() {
            let own = &h.plates[m.owner[w]];
            let values = [
                own.id as f64,
                own.plate as f64,
                f64::from(u8::from(m.continental[w])),
                printed(m.thickness[w], 1),
                printed(m.elevation[w], 1),
                printed(m.age[w], 3),
                printed(h.time - m.belt[w], 3),
                printed(m.plume[w], 1),
            ];
            for (f, v) in f.iter_mut().zip(values) {
                f.push(v as f32);
            }
        }
    }

    /// The history, with the present state as its last moment.
    pub fn finish(mut self, h: &Plates, seed: u64) -> History {
        if self.moments.last().is_none_or(|m| m.time_myr != h.time) {
            self.keep(h);
        }
        History {
            meta: Meta {
                format: FORMAT,
                seed,
                level: h.grid.level,
                cells: h.grid.len(),
                radius_km: h.settings.radius_km,
                every_myr: self.every,
                moments: self.moments,
                joins: h
                    .joins
                    .iter()
                    .map(|j| JoinEvent {
                        time_myr: j.time,
                        plate: j.plate,
                        joined: j.joined,
                    })
                    .collect(),
                splits: h
                    .evolution
                    .rifts
                    .iter()
                    .map(|r| SplitEvent {
                        time_myr: r.time,
                        plate: r.plate,
                        new: r.new,
                        kind: r.kind,
                    })
                    .collect(),
                hotspots: h.evolution.hotspots.clone(),
                fields: FIELDS
                    .iter()
                    .map(|(a, b)| (a.to_string(), b.to_string()))
                    .collect(),
            },
            fields: self.fields,
        }
    }
}

impl History {
    /// The values of field `name` at moment `t`, one per cell.
    pub fn field(&self, name: &str, t: usize) -> Option<&[f32]> {
        let f = FIELDS.iter().position(|f| f.0 == name)?;
        let n = self.meta.cells;
        self.fields[f].get(t * n..(t + 1) * n)
    }

    /// Write into `<world>/history/`, in place of what is there.
    pub fn write(&self, world: &Path) -> Result<(), String> {
        remove(world)?;
        let dir = world.join(FOLDER);
        let err = |p: &Path, e: &dyn std::fmt::Display| format!("{}: {e}", p.display());
        std::fs::create_dir_all(&dir).map_err(|e| err(&dir, &e))?;
        let shape = [self.meta.moments.len(), self.meta.cells];
        for ((name, _), f) in FIELDS.iter().zip(&self.fields) {
            let p = dir.join(format!("{name}.npy"));
            toyclim_core::io::npy::write(&p, f, &shape).map_err(|e| err(&p, &e))?;
        }
        // last: a folder without it is not a history
        let p = dir.join("history.json");
        let text = serde_json::to_string(&self.meta).map_err(|e| err(&p, &e))?;
        std::fs::write(&p, text + "\n").map_err(|e| err(&p, &e))
    }

    /// Read `<world>/history/`; everything the reader relies on is checked.
    pub fn read(world: &Path) -> Result<Self, String> {
        let dir = world.join(FOLDER);
        let p = dir.join("history.json");
        let text = std::fs::read_to_string(&p).map_err(|e| format!("{}: {e}", p.display()))?;
        // the format's number first: another format need not have these fields at all
        let v: serde_json::Value =
            serde_json::from_str(&text).map_err(|e| format!("{}: {e}", p.display()))?;
        if v["format"].as_u64() != Some(u64::from(FORMAT)) {
            return Err(format!(
                "{}: format {}, this program reads {FORMAT}",
                p.display(),
                v["format"]
            ));
        }
        let meta: Meta = serde_json::from_value(v).map_err(|e| format!("{}: {e}", p.display()))?;
        if meta.level > 8 || meta.cells != 10 * 4usize.pow(meta.level as u32) + 2 {
            return Err(format!(
                "{}: {} cells do not fit level {}",
                p.display(),
                meta.cells,
                meta.level
            ));
        }
        if meta.moments.is_empty() {
            return Err(format!("{}: no moments", p.display()));
        }
        let mut fields = Vec::new();
        for (name, _) in FIELDS {
            let p = dir.join(format!("{name}.npy"));
            let (f, shape) = toyclim_core::io::npy::read::<f32>(&p)
                .map_err(|e| format!("{}: {e}", p.display()))?;
            if shape != [meta.moments.len(), meta.cells] {
                return Err(format!(
                    "{}: shape {shape:?}, expected {:?}",
                    p.display(),
                    [meta.moments.len(), meta.cells]
                ));
            }
            fields.push(f);
        }
        Ok(History { meta, fields })
    }

    /// The grid of the cells.
    pub fn grid(&self) -> Icosphere {
        Icosphere::new(self.meta.level)
    }
}

/// Remove a world's history folder, if there is one (a world made again without `--history` must not
/// keep the old world's).
pub fn remove(world: &Path) -> Result<(), String> {
    let dir = world.join(FOLDER);
    match std::fs::remove_dir_all(&dir) {
        Err(e) if e.kind() != std::io::ErrorKind::NotFound => {
            Err(format!("{}: {e}", dir.display()))
        }
        _ => Ok(()),
    }
}

#[cfg(test)]
#[path = "history_tests.rs"]
mod tests;
