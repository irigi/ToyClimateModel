//! Plate history of P10 G1a with sub-cell plate edges (SPEC.md P10, rows 2, 8, 9, 11, 12; the
//! design is `docs/plans/p10-plates-design.md`, accepted by the owner on 2026-12-17). The grid is
//! [`crate::grid::Icosphere`]; elevation and sea level are [`crate::elevation`].
//!
//! **The edge.** Each plate carries, on its own rotating copy of the grid, the signed distance
//! ψ \[rad\] to its own edge (negative inside, capped at ±[`Plates::band`]). A plate's extent is the
//! region ψ < 0, known to a fraction of a cell, not a set of whole cells. Rigid motion changes only
//! the rotation, so neither crust nor edge is interpolated by it.
//!
//! **The rule.** After the move, where plates p and q meet at a point, with ψ_p, ψ_q there:
//!
//! - ψ_p + ψ_q > 0, they moved apart: the new edge is where ψ_p = ψ_q, so each side takes half of
//!   the opening: F_p = (ψ_p − ψ_q) / 2;
//! - ψ_p + ψ_q < 0, they overlap: the upper plate keeps its edge, F = ψ_upper, and the lower one is
//!   cut back to it, F = −ψ_upper;
//! - F_p is the largest of these over the other plates, and is the plate's new ψ.
//!
//! The two branches agree at ψ_p + ψ_q = 0, and F_p = −F_q, so a pair leaves neither gap nor overlap
//! beyond the interpolation error. A cell whose F turns negative was passed by a spreading edge:
//! its crust is dated by the moment ψ crossed zero within the step.
//!
//! Which plate is the upper one: continental crust is always above oceanic; otherwise one answer
//! for the whole pair, from the age of the crust, kept while the pair converges.
//!
//! **One owner.** A world cell belongs to the plate with the smallest ψ there (ties: lower plate).
//!
//! **Elevation and sea level** (plan §5.4): sea floor from its age, continents by Airy isostasy
//! ([`crate::elevation`]); the ocean volume is a parameter of the history, by default what the first
//! moment holds below the datum, and conserved; the sea level of every moment holds it.
//!
//! **Not built:** the G1b events. Where two continents overlap, the crust of the lower one is removed
//! and booked ([`Budget::collision_volume`]).
//!
//! Determinism: no random draw; every new value depends only on the state before the step, so the
//! result does not depend on the thread count.

use crate::elevation::{
    continental_elevation, depth_age, ocean_volume_for_land_fraction, sea_level,
    NEW_OCEAN_CRUST_THICKNESS,
};
use crate::grid::{dot, normalize, Icosphere, Rng};
use serde::{Deserialize, Serialize};

mod collide;
#[cfg(test)]
mod collide_tests;
mod edge;
mod pieces;
#[cfg(test)]
mod pieces_tests;
#[cfg(test)]
mod tests;

use collide::Exit;
pub use collide::{Join, Settings};
pub use edge::rotate;
use edge::{faces_of, par_map};

type V3 = [f64; 3];

/// Crust of one plate cell.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct PlateCrust {
    pub continental: bool,
    /// Thickness \[m\].
    pub thickness: f64,
    /// Time at which it was made \[Myr\], on the history's clock. Never changes, so an age carries
    /// no accumulated round-off.
    pub made: f64,
    /// Time of the last mountain building here \[Myr\] (design 5.2), if any.
    #[serde(default)]
    pub belt: Option<f64>,
}

/// A rigid **piece** (design 5.1) with its extent and its crust. A *plate* is the group of pieces
/// with the same `plate` number; they share one motion, set by [`Plates::set_motion`], so their
/// common edges stay at rest bit for bit.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EdgePlate {
    /// Number of the piece; never reused.
    pub id: u64,
    /// Number of the plate the piece belongs to.
    pub plate: u64,
    /// Images of the plate frame's axes in the world frame (the columns of its rotation).
    pub axes: [V3; 3],
    /// Euler pole, world frame (the plate's; change it only with [`Plates::set_motion`]).
    pub pole: V3,
    /// Angular speed \[rad/Myr\].
    pub omega: f64,
    /// Signed distance to the plate's edge \[rad\], on the plate's cells.
    pub psi: Vec<f64>,
    /// Crust where the plate has or lately had some.
    pub crust: Vec<Option<PlateCrust>>,
}

impl EdgePlate {
    pub fn to_world(&self, x: V3) -> V3 {
        let a = &self.axes;
        [0, 1, 2].map(|i| a[0][i] * x[0] + a[1][i] * x[1] + a[2][i] * x[2])
    }
    pub fn to_plate(&self, x: V3) -> V3 {
        self.axes.map(|a| dot(a, x))
    }
}

/// What the edges made and removed, cumulative, on plate cells: areas \[sr\], volumes \[sr·m\].
#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
pub struct Budget {
    pub new_ocean_area: f64,
    pub subducted_ocean_area: f64,
    /// Continental crust moved from a lower piece to an upper one by collisions \[sr·m\]
    /// (design 5.2; conserved, so not a term of the budget).
    pub collision_volume: f64,
    /// Continental crust volume \[sr·m\] at the start (the budget of design section 7).
    pub continental_start: f64,
    /// Continental volume added by arcs (whole thickness of cells turned continental), by hotspots on
    /// continents, and removed by the decay of belts \[sr·m\] (G1b; zero until those events exist).
    pub arc: f64,
    pub plume: f64,
    pub eroded: f64,
    /// Continental volume changed by the only resampling, the merge of a piece into its plate-mate
    /// (design 5.1), and the number of merges.
    pub resampled: f64,
    pub merges: usize,
    /// Oceanic crust turned continental to receive a collision's crust where the upper piece had
    /// no continental cell (its whole thickness, a source of the budget) \[sr·m\].
    #[serde(default)]
    pub turned: f64,
    /// Deposits that found every continental cell of the upper piece at the largest thickness.
    #[serde(default)]
    pub over_max_thickness: usize,
    /// h_ref of the decay: the mean continental thickness at the start \[m\] (design 5.3).
    #[serde(default)]
    pub reference_thickness: f64,
    /// Continental cells that left their plate under a plate whose crust is oceanic at the point
    /// where the ranking was asked (the centre of the nearest world cell: continental crust within
    /// half a cell of its coast), and with no plate cutting them (edge noise); counted, never taken
    /// off.
    pub continental_exits_under_ocean: usize,
    pub continental_exits_uncut: usize,
}

/// A saved history.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SavedPlates {
    pub level: usize,
    pub time: f64,
    pub plates: Vec<EdgePlate>,
    pub upper: Vec<Option<usize>>,
    pub budget: Budget,
    /// Ocean volume \[sr·m\] ([`Plates::ocean_volume`]).
    pub ocean_volume: f64,
    pub next_id: u64,
    /// State of the history's random generator, so a restart draws the same events.
    pub rng: Rng,
    #[serde(default)]
    pub settings: Settings,
    #[serde(default)]
    pub shortening: Vec<(u64, u64, f64)>,
    #[serde(default)]
    pub joins: Vec<Join>,
}

/// One moment on the world grid.
#[derive(Debug, Clone, PartialEq)]
pub struct PlateMoment {
    pub owner: Vec<usize>,
    pub continental: Vec<bool>,
    pub thickness: Vec<f64>,
    pub age: Vec<f64>,
    /// Sea-floor depth \[m\] ([`depth_age`]); NaN on continents.
    pub depth: Vec<f64>,
    /// ψ of the owner, and the smallest ψ of any other plate. Their sum is the width of a gap (> 0)
    /// or an overlap (< 0) left between the two plates' own ideas of their common edge.
    pub psi: Vec<f64>,
    pub psi_next: Vec<f64>,
    /// Height above sea level \[m\]: sea floor −depth, continents by [`continental_elevation`],
    /// both less [`PlateMoment::sea_level`].
    pub elevation: Vec<f64>,
    /// Sea level above the datum \[m\] that holds [`Plates::ocean_volume`].
    pub sea_level: f64,
    /// World cells whose owner has no crust within two rings of the cell (a sliver narrower than a
    /// cell at a new edge); they are shown as new ocean crust.
    pub filled: usize,
}

pub struct Plates {
    pub grid: Icosphere,
    /// Triangles of the grid and, for every cell, those around it.
    faces: Vec<[usize; 3]>,
    around: Vec<Vec<usize>>,
    pub plates: Vec<EdgePlate>,
    /// For each pair p < q (at p · plates + q) that converges, the plate on top ([`Plates::above`]).
    pub upper: Vec<Option<usize>>,
    pub time: f64,
    pub budget: Budget,
    /// Ocean volume \[sr·m\], a parameter of the world, conserved (plan §5.4): by default what the
    /// first moment's basins hold below the datum, so that moment has sea level 0.
    pub ocean_volume: f64,
    /// Number for the next new piece or plate.
    pub next_id: u64,
    /// The history's random generator (seed 0 unless set); saved with the history.
    pub rng: Rng,
    /// Numbers of the G1b events.
    pub settings: Settings,
    /// Shortening \[rad\] of each pair of plates in continental contact (lower number first).
    pub shortening: Vec<(u64, u64, f64)>,
    /// The joins so far.
    pub joins: Vec<Join>,
    threads: usize,
}

/// Cap of ψ in longest grid edges.
const BAND_EDGES: f64 = 3.0;
/// Crust that an edge has just passed is kept until the edge is this many edges away, so that an
/// edge trembling about a cell neither destroys nor makes crust.
const KEEP_EDGES: f64 = 0.5;
/// A cell counts as inside when the edge has passed its centre by this many edges, so that round-off
/// at a centre lying on the edge makes no crust.
const INSIDE_EDGES: f64 = 1e-3;
/// A gap or overlap narrower than this \[rad\] (0.6 mm on Earth) leaves both edges as they are. Plates
/// that move together keep their edge bit for bit; a slow opening adds up until it is wider.
const REST: f64 = 1e-10;
/// Two pieces of one plate share a gap wider than this many edges as at a ridge; a narrower one is
/// filled by the later piece alone.
const MATE_GAP_EDGES: f64 = 0.5;
/// A cell centre lying exactly on the first edge is put this far \[rad\] inside the lowest plate of
/// the tie, so that it belongs to one plate.
const TIE: f64 = 1e-9;
/// Two plates converge when they overlap by this many edges somewhere in a step.
const CONVERGE_EDGES: f64 = 0.01;

impl Plates {
    /// Plates at time 0. `score(p, x)` is a continuous function on the sphere; the plate with the
    /// largest score owns the point. `motion[p]` is the Euler pole and the speed \[rad/Myr\].
    pub fn new(
        grid: Icosphere,
        motion: &[(V3, f64)],
        score: impl Fn(usize, V3) -> f64,
        crust: impl Fn(usize, V3) -> PlateCrust,
        threads: usize,
    ) -> Self {
        let (faces, around) = faces_of(&grid);
        let n = grid.len();
        let mut h = Plates {
            grid,
            faces,
            around,
            plates: Vec::new(),
            upper: vec![None; motion.len() * motion.len()],
            time: 0.0,
            budget: Budget::default(),
            ocean_volume: 0.0,
            next_id: motion.len() as u64,
            rng: Rng::new(0),
            settings: Settings::default(),
            shortening: Vec::new(),
            joins: Vec::new(),
            threads: threads.max(1),
        };
        for (p, &(pole, omega)) in motion.iter().enumerate() {
            let f: Vec<f64> = (0..n)
                .map(|k| {
                    let x = h.grid.pos[k];
                    let other = (0..motion.len())
                        .filter(|&q| q != p)
                        .map(|q| score(q, x))
                        .fold(f64::NEG_INFINITY, f64::max);
                    let f = other - score(p, x);
                    // a centre exactly on the first edge goes to the lowest plate of the tie
                    if f == 0.0 {
                        let lowest = (0..motion.len()).find(|&q| score(q, x) == score(p, x));
                        if lowest == Some(p) {
                            -TIE
                        } else {
                            TIE
                        }
                    } else {
                        f
                    }
                })
                .collect();
            // a score is not a distance: only its zero line is used; the second pass draws the line
            // from the distances themselves, so a step that leaves the edge alone changes nothing
            let psi = h.redistance(&h.redistance(&f, true), false);
            let crust = (0..n)
                .map(|k| h.inside(psi[k]).then(|| crust(p, h.grid.pos[k])))
                .collect();
            h.plates.push(EdgePlate {
                id: p as u64,
                plate: p as u64,
                axes: [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
                pole: normalize(pole),
                omega,
                psi,
                crust,
            });
        }
        h.budget.continental_start = h.continental_volume();
        let land: f64 = (0..h.grid.len())
            .flat_map(|k| h.plates.iter().map(move |pl| (k, pl)))
            .filter(|(k, pl)| pl.crust[*k].is_some_and(|c| c.continental) && h.inside(pl.psi[*k]))
            .map(|(k, _)| h.grid.area[k])
            .sum();
        h.budget.reference_thickness = if land > 0.0 {
            h.budget.continental_start / land
        } else {
            0.0
        };
        let z = h.heights();
        h.ocean_volume = z
            .iter()
            .zip(&h.grid.area)
            .map(|(z, a)| a * (-z).max(0.0))
            .sum();
        h
    }

    pub fn save(&self) -> SavedPlates {
        SavedPlates {
            level: self.grid.level,
            time: self.time,
            plates: self.plates.clone(),
            upper: self.upper.clone(),
            budget: self.budget.clone(),
            ocean_volume: self.ocean_volume,
            next_id: self.next_id,
            rng: self.rng.clone(),
            settings: self.settings.clone(),
            shortening: self.shortening.clone(),
            joins: self.joins.clone(),
        }
    }

    pub fn load(s: SavedPlates, threads: usize) -> Self {
        let grid = Icosphere::new(s.level);
        let (faces, around) = faces_of(&grid);
        Plates {
            grid,
            faces,
            around,
            plates: s.plates,
            upper: s.upper,
            time: s.time,
            budget: s.budget,
            ocean_volume: s.ocean_volume,
            next_id: s.next_id,
            rng: s.rng,
            settings: s.settings,
            shortening: s.shortening,
            joins: s.joins,
            threads: threads.max(1),
        }
    }

    /// Cap of ψ \[rad\].
    pub fn band(&self) -> f64 {
        BAND_EDGES * self.grid.max_edge()
    }

    /// Whether a cell with this ψ belongs to its plate (its crust counts in areas and volumes).
    pub fn inside(&self, psi: f64) -> bool {
        psi < -INSIDE_EDGES * self.grid.max_edge()
    }

    /// Longest step \[Myr\]: the fastest plate moves half a cell.
    pub fn longest_step(&self) -> f64 {
        let w = self
            .plates
            .iter()
            .map(|p| p.omega.abs())
            .fold(0.0, f64::max);
        0.5 * self.grid.max_edge() / w
    }

    /// The crust of plate `p` nearest to the world point `x`, within two rings of its cell.
    fn crust_at(&self, p: usize, x: V3) -> Option<PlateCrust> {
        let pl = &self.plates[p];
        let y = pl.to_plate(x);
        let k = self.grid.nearest(y);
        if pl.crust[k].is_some() && self.inside(pl.psi[k]) {
            return pl.crust[k];
        }
        let mut best: Option<(f64, usize)> = None;
        for &j in &self.grid.neighbours[k] {
            for &i in std::iter::once(&j).chain(&self.grid.neighbours[j]) {
                let d = dot(self.grid.pos[i], y);
                if self.inside(pl.psi[i])
                    && pl.crust[i].is_some()
                    && best.is_none_or(|(b, l)| d > b || (d == b && i < l))
                {
                    best = Some((d, i));
                }
            }
        }
        best.map_or(pl.crust[k], |(_, i)| pl.crust[i])
    }

    /// Whether plate `p` lies above plate `q` at the world point `x`: continental above oceanic;
    /// otherwise as decided for the pair when it began to converge ([`Plates::decide_upper`]).
    /// Deciding cell by cell from the age, as the plan's text reads, lets the two plates grow
    /// through each other like fingers where old and young crust alternate along the edge.
    fn above(&self, p: usize, q: usize, x: V3) -> bool {
        // both plates ask at the same point, the centre of the world cell, so that they agree
        let x = self.grid.pos[self.grid.nearest(x)];
        let land = |p| self.crust_at(p, x).is_some_and(|c| c.continental);
        match (land(p), land(q)) {
            (true, false) => true,
            (false, true) => false,
            _ => self.upper[p.min(q) * self.plates.len() + p.max(q)].unwrap_or(p.min(q)) == p,
        }
    }

    /// The other plates within the band at cell `k` of plate `p`, with their ψ there; None where the
    /// edge of `p` is out of reach.
    fn others(&self, p: usize, k: usize) -> Option<Vec<(usize, f64)>> {
        let pl = &self.plates[p];
        if pl.psi[k].abs() >= self.band() {
            return None;
        }
        let x = pl.to_world(self.grid.pos[k]);
        Some(
            (0..self.plates.len())
                .filter(|&q| q != p)
                .map(|q| (q, self.psi_at(q, x)))
                .collect(),
        )
    }

    /// For every pair that has begun to converge, the plate with the younger crust (on average over
    /// the overlap) is on top, and stays there until the pair no longer converges anywhere. Ties: the
    /// lower number.
    fn decide_upper(&mut self, others: &[Option<Vec<(usize, f64)>>]) {
        let (n, np) = (self.grid.len(), self.plates.len());
        let depth = -CONVERGE_EDGES * self.grid.max_edge();
        let mut sum = vec![0.0; np * np];
        let mut met = vec![false; np * np];
        for (i, list) in others.iter().enumerate() {
            let (p, k) = (i / n, i % n);
            for &(q, other) in list.iter().flatten() {
                if self.plates[p].psi[k] + other >= depth {
                    continue;
                }
                if self.plates[p].plate == self.plates[q].plate {
                    continue;
                }
                let pair = p.min(q) * np + p.max(q);
                met[pair] = true;
                if self.upper[pair].is_none() {
                    let x = self.plates[p].to_world(self.grid.pos[k]);
                    if let (Some(a), Some(b)) =
                        (self.crust_at(p.min(q), x), self.crust_at(p.max(q), x))
                    {
                        sum[pair] += a.made - b.made;
                    }
                }
            }
        }
        for p in 0..np {
            for q in p + 1..np {
                let pair = p * np + q;
                self.upper[pair] = match (met[pair], self.upper[pair]) {
                    (false, _) => None,
                    (true, None) => Some(if sum[pair] >= 0.0 { p } else { q }),
                    (true, u) => u,
                };
            }
        }
    }

    /// The rule at cell `k` of plate `p`: its new ψ before the distances are renewed, and the plate
    /// that cut it back there (the upper plate of an overlap whose branch gave the value), if any.
    fn new_edge(
        &self,
        p: usize,
        k: usize,
        others: &Option<Vec<(usize, f64)>>,
    ) -> (f64, Option<usize>) {
        let pl = &self.plates[p];
        let mine = pl.psi[k];
        let (mut f, mut by) = (f64::NEG_INFINITY, None);
        for &(q, other) in others.iter().flatten() {
            // pieces of one plate do not move against each other. Their common edge, the suture, is
            // held by the first piece; the later piece takes the complement, −ψ of the first. So the
            // two readings of one edge through different grids cannot drift apart: the later edge is
            // a function of the first, not a sum of steps. Only a gap wider than MATE_GAP_EDGES (new
            // sea floor at the end of a suture, a gap from before a join) is shared as at a ridge.
            let sum = mine + other;
            let (g, cut) = if pl.plate == self.plates[q].plate {
                if sum.abs() < REST {
                    (mine, None)
                } else if sum > MATE_GAP_EDGES * self.grid.max_edge() {
                    (0.5 * (mine - other), None)
                } else if pl.id < self.plates[q].id {
                    // the first piece is the one with the lower number, which never changes,
                    // whatever the order of the pieces after a cut, a drop or a merge
                    (mine, None)
                } else {
                    (-other, (sum < 0.0).then_some(q))
                }
            } else if (mine + other).abs() < REST {
                (mine, None)
            } else if mine + other >= 0.0 {
                (0.5 * (mine - other), None)
            } else if self.above(p, q, pl.to_world(self.grid.pos[k])) {
                (mine, None)
            } else {
                (-other, Some(q))
            };
            if g > f {
                (f, by) = (g, cut);
            }
        }
        if f.is_finite() {
            (f, by)
        } else {
            (mine, None)
        }
    }

    /// Advance by `dt` \[Myr\]: move the plates, then find the new edges.
    pub fn step(&mut self, dt: f64) {
        for pl in &mut self.plates {
            pl.axes = pl.axes.map(|a| rotate(pl.pole, pl.omega * dt, a));
        }
        let (n, np) = (self.grid.len(), self.plates.len());
        let start = self.time;
        self.time += dt;
        if np < 2 {
            return;
        }
        let others = par_map(n * np, self.threads, |i| self.others(i / n, i % n));
        self.decide_upper(&others);
        let this = &*self;
        let rule = par_map(n * np, this.threads, |i| {
            this.new_edge(i / n, i % n, &others[i])
        });
        let psi = par_map(np, this.threads, |p| {
            let f: Vec<f64> = rule[p * n..(p + 1) * n].iter().map(|r| r.0).collect();
            this.redistance(&f, false)
        });
        let keep = KEEP_EDGES * self.grid.max_edge();
        let line = -INSIDE_EDGES * self.grid.max_edge();
        let (edge, closing) = self.contact(&rule);
        // continental cells that go under, read before anything changes
        let mut exits = Vec::new();
        let (mut under_ocean, mut uncut) = (0, 0);
        for (p, new) in psi.iter().enumerate() {
            let pl = &self.plates[p];
            for (k, &b) in new.iter().enumerate() {
                if !(pl.psi[k] < line && b >= line) {
                    continue;
                }
                let Some(c) = pl.crust[k] else { continue };
                let x = pl.to_world(self.grid.pos[k]);
                let cutter = rule[p * n + k].1;
                let r = cutter.unwrap_or_else(|| {
                    (0..np)
                        .filter(|&q| q != p)
                        .min_by(|&a, &b| {
                            self.psi_at(a, x)
                                .total_cmp(&self.psi_at(b, x))
                                .then(a.cmp(&b))
                        })
                        .expect("another piece")
                });
                if !c.continental {
                    continue;
                }
                // at the point where the ranking was asked ([`Plates::above`])
                let xs = self.grid.pos[self.grid.nearest(x)];
                match cutter {
                    None => uncut += 1,
                    Some(_) => {
                        under_ocean +=
                            usize::from(!self.crust_at(r, xs).is_some_and(|c| c.continental))
                    }
                }
                exits.push(Exit {
                    x,
                    r,
                    volume: self.grid.area[k] * c.thickness,
                });
            }
        }
        self.budget.continental_exits_under_ocean += under_ocean;
        self.budget.continental_exits_uncut += uncut;
        for (p, new) in psi.into_iter().enumerate() {
            let pl = &mut self.plates[p];
            for (k, &b) in new.iter().enumerate() {
                let a = pl.psi[k];
                let area = self.grid.area[k];
                if a >= line && b < line {
                    // the edge passed the cell outwards: crust made as it passed, unless the crust
                    // that was here a moment ago is still kept (continental crust never is: it went
                    // to the upper piece when it left)
                    match pl.crust[k] {
                        Some(_) => self.budget.subducted_ocean_area -= area,
                        None => {
                            pl.crust[k] = Some(PlateCrust {
                                continental: false,
                                thickness: NEW_OCEAN_CRUST_THICKNESS,
                                made: start + dt * (a - line) / (a - b),
                                belt: None,
                            });
                            self.budget.new_ocean_area += area;
                        }
                    }
                } else if a < line && b >= line {
                    match pl.crust[k] {
                        Some(c) if c.continental => pl.crust[k] = None,
                        Some(_) => self.budget.subducted_ocean_area += area,
                        None => {}
                    }
                }
                if b > keep {
                    pl.crust[k] = None;
                }
            }
            pl.psi = new;
        }
        // the crust of the exits goes to the upper pieces, in piece and cell order
        for e in &exits {
            self.deposit(e.r, e.x, e.volume);
            self.budget.collision_volume += e.volume;
        }
        for (key, v, m) in closing {
            self.add_shortening(key.0, key.1, dt * v / m as f64);
        }
        self.join_collided(&edge);
        self.decay_belts(dt);
        self.drop_empty_pieces();
    }

    /// The present moment on the world grid.
    pub fn moment(&self) -> PlateMoment {
        let mut m = self.moment_at_datum();
        m.sea_level = sea_level(&m.elevation, &self.grid.area, self.ocean_volume);
        for e in &mut m.elevation {
            *e -= m.sea_level;
        }
        m
    }

    /// The present moment with heights above the datum (sea level 0).
    fn moment_at_datum(&self) -> PlateMoment {
        let cells = par_map(self.grid.len(), self.threads, |w| {
            let x = self.grid.pos[w];
            let (mut own, mut next) = ((f64::INFINITY, 0), f64::INFINITY);
            for p in 0..self.plates.len() {
                let v = self.psi_at(p, x);
                if v < own.0 {
                    next = own.0;
                    own = (v, p);
                } else {
                    next = next.min(v);
                }
            }
            (own, next, self.crust_at(own.1, x))
        });
        let mut m = PlateMoment {
            owner: Vec::new(),
            continental: Vec::new(),
            thickness: Vec::new(),
            age: Vec::new(),
            depth: Vec::new(),
            psi: Vec::new(),
            psi_next: Vec::new(),
            elevation: Vec::new(),
            sea_level: 0.0,
            filled: 0,
        };
        for ((psi, p), next, crust) in cells {
            // no crust within two rings: a sliver of a plate narrower than a cell, at a new edge
            m.filled += usize::from(crust.is_none());
            let c = crust.unwrap_or(PlateCrust {
                continental: false,
                thickness: NEW_OCEAN_CRUST_THICKNESS,
                made: self.time,
                belt: None,
            });
            let age = self.time - c.made;
            m.owner.push(p);
            m.continental.push(c.continental);
            m.thickness.push(c.thickness);
            m.age.push(age);
            m.depth.push(if c.continental {
                f64::NAN
            } else {
                depth_age(age)
            });
            m.psi.push(psi);
            m.psi_next.push(next);
            m.elevation.push(if c.continental {
                continental_elevation(c.thickness)
            } else {
                -depth_age(age)
            });
        }
        m
    }

    /// Height above the datum \[m\] of every world cell at the present moment.
    fn heights(&self) -> Vec<f64> {
        self.moment_at_datum().elevation
    }

    /// The ocean volume \[sr·m\] that gives the present moment the land fraction nearest to `f`
    /// that a sea level can give, and that fraction (acceptance row 2: solved once, for the final
    /// moment; [`ocean_volume_for_land_fraction`]).
    pub fn ocean_volume_for_land_fraction(&self, f: f64) -> (f64, f64) {
        ocean_volume_for_land_fraction(&self.heights(), &self.grid.area, f)
    }
}
