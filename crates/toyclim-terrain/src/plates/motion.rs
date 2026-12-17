//! Plate motions (design 5.8) and the driver of a history with rifting ([`Plates::evolve`]).
//!
//! Each plate keeps its motion for its own drawn time; then it draws a new pole (uniform on the
//! sphere) and a speed from one of two ranges, by whether the plate is mostly continental. A join
//! keeps the area-weighted motion of the two plates (5.2), a split gives the halves the parent's
//! motion ± half the opening (5.6); both draw a new time. Before every step the net rotation of the
//! lithosphere is removed: Ω₀ solves Σ_cells a (I − x xᵀ) Ω₀ = Σ_cells a (I − x xᵀ) Ω_plate (a 3 × 3
//! system) and is subtracted from every plate. If a plate is then faster than
//! [`MotionSettings::cap`], all plates are slowed by one factor (which keeps the net rotation
//! zero); such slowings are counted.
//!
//! Every draw comes from the history's generator in a fixed order (plates by number), and all the
//! state is in the save ([`Evolution`]), so a restart is bitwise and the thread count changes nothing.

use super::rift::{Rift, RiftSettings};
use super::{Plates, V3};
use crate::grid::{dot, normalize};
use serde::{Deserialize, Serialize};

/// Ranges of plate motions.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct MotionSettings {
    /// Angular speeds \[rad/Myr\] of mostly continental plates, drawn uniformly. **Source:** Bird
    /// (2003), G-cubed 4(3), 1027, doi:10.1029/2001GC000252, Table 1 (Euler poles relative to the
    /// Pacific plate); the net rotation removed approximately here (area-weighted mean of the
    /// Euler vectors, 0.0121 rad/Myr subtracted): Africa 0.0042, Antarctica 0.0037, Eurasia
    /// 0.0036, North America 0.0032, South America 0.0025, Somalia 0.0053.
    pub continental_omega: (f64, f64),
    /// Angular speeds \[rad/Myr\] of the other plates. **Source:** as above: Sunda 0.0074,
    /// India 0.0086, Arabia 0.0094, Australia 0.0108, Pacific 0.0121, Nazca 0.0123, Philippine
    /// Sea 0.0164.
    pub oceanic_omega: (f64, f64),
    /// A plate with at least this share of its area continental draws from `continental_omega`.
    /// *Assumption* (Bird's plates are not classed by a number).
    pub continental_share: f64,
    /// Range of the time a plate keeps its motion \[Myr\], drawn uniformly. *Assumption*: no
    /// source found (owner's rule 3 of the order of 2026-12-17: keep the present numbers).
    pub hold_myr: (f64, f64),
    /// Largest angular speed of any plate \[rad/Myr\]; the time step is set from it. Default: the
    /// top of `oceanic_omega` (plates faster after a split or after the net rotation is removed
    /// slow all plates down together).
    pub cap: f64,
    /// A join leaves the plate's time to draw a new motion as it was. Without it (the default of
    /// this prototype) every join and split starts a new time, and since they come more often than
    /// the times run out, plates hardly ever draw again: joins average their motions away.
    pub join_keeps_time: bool,
}

impl Default for MotionSettings {
    fn default() -> Self {
        MotionSettings {
            continental_omega: (0.0025, 0.0053),
            oceanic_omega: (0.0074, 0.0164),
            continental_share: 0.5,
            hold_myr: (50.0, 100.0),
            cap: 0.0164,
            join_keeps_time: false,
        }
    }
}

/// Settings and state of an evolving history (rifting and motions), all saved.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, Default)]
#[serde(default)]
pub struct Evolution {
    pub rift: RiftSettings,
    pub motion: MotionSettings,
    /// Per plate: the time \[Myr\] until which it keeps its motion.
    pub holds: Vec<(u64, f64)>,
    /// The splits so far.
    pub rifts: Vec<Rift>,
    /// Time of the next draw of 5.6's rifting \[Myr\].
    pub next_rift: f64,
    /// Steps at which all plates were slowed to keep the fastest at the cap.
    pub slowed: usize,
}

impl Plates {
    /// Numbers of the plates, in order.
    pub fn plate_numbers(&self) -> Vec<u64> {
        let mut v: Vec<u64> = self.plates.iter().map(|p| p.plate).collect();
        v.sort_unstable();
        v.dedup();
        v
    }

    /// Area of `plate` and of its continental crust \[sr\] (cells inside, on the pieces' grids).
    pub fn plate_areas(&self, plate: u64) -> (f64, f64) {
        let (mut all, mut land) = (0.0, 0.0);
        for pl in self.plates.iter().filter(|p| p.plate == plate) {
            for k in 0..self.grid.len() {
                if self.inside(pl.psi[k]) {
                    all += self.grid.area[k];
                    if pl.crust[k].is_some_and(|c| c.continental) {
                        land += self.grid.area[k];
                    }
                }
            }
        }
        (all, land)
    }

    /// A drawn time to keep a motion \[Myr\].
    fn draw_hold(&mut self) -> f64 {
        let (a, b) = self.evolution.motion.hold_myr;
        a + (b - a) * self.rng.uniform()
    }

    /// Keep the present motion of `plate` for a newly drawn time.
    pub(super) fn hold(&mut self, plate: u64) {
        let until = self.time + self.draw_hold();
        let holds = &mut self.evolution.holds;
        match holds.iter_mut().find(|h| h.0 == plate) {
            Some(h) => h.1 = until,
            None => holds.push((plate, until)),
        }
    }

    /// New motions for plates whose time is up and for plates without one; holds of plates gone
    /// are dropped.
    fn draw_due_motions(&mut self) {
        let plates = self.plate_numbers();
        self.evolution.holds.retain(|h| plates.contains(&h.0));
        for p in plates {
            let due = self
                .evolution
                .holds
                .iter()
                .find(|h| h.0 == p)
                .is_none_or(|h| self.time >= h.1);
            if !due {
                continue;
            }
            let (all, land) = self.plate_areas(p);
            let m = &self.evolution.motion;
            let (lo, hi) = if land >= m.continental_share * all {
                m.continental_omega
            } else {
                m.oceanic_omega
            };
            let pole = self.rng.unit_vector();
            let omega = lo + (hi - lo) * self.rng.uniform();
            self.set_motion(p, pole, omega);
            self.hold(p);
        }
    }

    /// Net rotation of the lithosphere \[rad/Myr\]: the Ω₀ of the module doc, over the cells inside
    /// every piece.
    pub fn net_rotation(&self) -> V3 {
        let (mut m, mut b) = ([[0.0; 3]; 3], [0.0; 3]);
        for pl in &self.plates {
            let w = pl.pole.map(|c| c * pl.omega);
            for k in 0..self.grid.len() {
                if !self.inside(pl.psi[k]) {
                    continue;
                }
                let (a, x) = (self.grid.area[k], pl.to_world(self.grid.pos[k]));
                let xw = dot(x, w);
                for i in 0..3 {
                    for j in 0..3 {
                        m[i][j] += a * (f64::from(u8::from(i == j)) - x[i] * x[j]);
                    }
                    b[i] += a * (w[i] - x[i] * xw);
                }
            }
        }
        solve3(m, b)
    }

    /// Subtract the net rotation from every plate; slow all plates by one factor if one is then
    /// faster than the cap.
    pub fn remove_net_rotation(&mut self) {
        let w0 = self.net_rotation();
        let mut fastest = 0.0f64;
        let mut spins: Vec<(u64, V3)> = Vec::new();
        for p in self.plate_numbers() {
            let s = self.spin(p);
            let w = [0, 1, 2].map(|i| s[i] - w0[i]);
            fastest = fastest.max(dot(w, w).sqrt());
            spins.push((p, w));
        }
        let cap = self.evolution.motion.cap;
        let f = if fastest > cap {
            self.evolution.slowed += 1;
            cap / fastest
        } else {
            1.0
        };
        for (p, w) in spins {
            let l = dot(w, w).sqrt();
            if l > 0.0 {
                self.set_motion(p, w, (l * f).min(cap));
            } else {
                self.set_motion(p, [0.0, 0.0, 1.0], 0.0);
            }
        }
    }

    /// One step of a history with rifting and motions: new motions where due, net rotation
    /// removed, [`Plates::step`], a new time for joined plates, 5.6's draw every
    /// [`RiftSettings::every_myr`], and splits until there are [`RiftSettings::min_plates`].
    pub fn evolve(&mut self, dt: f64) {
        self.draw_due_motions();
        self.remove_net_rotation();
        let joins = self.joins.len();
        self.step(dt);
        for j in joins..self.joins.len() {
            let p = self.joins[j].plate;
            if !self.evolution.motion.join_keeps_time {
                self.hold(p);
            }
        }
        let every = self.evolution.rift.every_myr;
        if self.time >= self.evolution.next_rift - 1e-9 {
            self.rift_draw(every);
            // the next multiple of the interval (a save from before E2 has 0 here: one draw, not
            // one per step until it catches up)
            self.evolution.next_rift = ((self.time + 1e-9) / every).floor() * every + every;
        }
        self.keep_plate_number();
    }
}

/// Solve the symmetric 3 × 3 system `m x = b` (Cramer's rule); zero if `m` is singular.
fn solve3(m: [[f64; 3]; 3], b: V3) -> V3 {
    let det = |m: [[f64; 3]; 3]| {
        m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
            - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
            + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0])
    };
    let d = det(m);
    if d.abs() < 1e-300 {
        return [0.0; 3];
    }
    [0, 1, 2].map(|c| {
        let mut mc = m;
        for r in 0..3 {
            mc[r][c] = b[r];
        }
        det(mc) / d
    })
}

/// A unit vector (zero stays zero).
pub(super) fn unit(v: V3) -> V3 {
    if dot(v, v) > 0.0 {
        normalize(v)
    } else {
        v
    }
}
