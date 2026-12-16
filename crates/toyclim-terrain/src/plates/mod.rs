//! Plate history with sub-cell plate edges: prototype of the design in
//! `docs/plans/p10-plates-design.md` (SPEC.md P10, rows 8, 9, 11, 12). It stands beside
//! [`crate::history`], whose grid ([`Icosphere`]) and depth-age law it uses.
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
//! **Not built:** the G1b events. Where two continents overlap, the crust of the lower one is removed
//! and booked ([`Budget::collision_volume`]).
//!
//! Determinism: no random draw; every new value depends only on the state before the step, so the
//! result does not depend on the thread count.

use crate::history::{depth_age, dot, normalize, Icosphere, NEW_OCEAN_CRUST_THICKNESS};
use serde::{Deserialize, Serialize};

#[cfg(test)]
mod tests;

type V3 = [f64; 3];

fn cross(a: V3, b: V3) -> V3 {
    [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ]
}

fn sub(a: V3, b: V3) -> V3 {
    [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
}

/// a + t (b − a)
fn lerp(a: V3, b: V3, t: f64) -> V3 {
    let d = sub(b, a);
    [a[0] + t * d[0], a[1] + t * d[1], a[2] + t * d[2]]
}

/// Angle between two unit vectors; accurate when small.
fn angle(a: V3, b: V3) -> f64 {
    let d = sub(a, b);
    2.0 * (0.5 * dot(d, d).sqrt()).min(1.0).asin()
}

/// Rotate `x` about the unit axis `a` by `theta` (Rodrigues' formula).
pub fn rotate(a: V3, theta: f64, x: V3) -> V3 {
    let (s, c) = theta.sin_cos();
    let k = cross(a, x);
    let d = dot(a, x) * (1.0 - c);
    [
        x[0] * c + k[0] * s + a[0] * d,
        x[1] * c + k[1] * s + a[1] * d,
        x[2] * c + k[2] * s + a[2] * d,
    ]
}

/// Crust of one plate cell.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct PlateCrust {
    pub continental: bool,
    /// Thickness \[m\].
    pub thickness: f64,
    /// Time at which it was made \[Myr\], on the history's clock. Never changes, so an age carries
    /// no accumulated round-off.
    pub made: f64,
}

/// A rigid plate with its extent and its crust.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EdgePlate {
    /// Images of the plate frame's axes in the world frame (the columns of its rotation).
    pub axes: [V3; 3],
    /// Euler pole, world frame.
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
    pub collision_volume: f64,
    /// Continental crust that went under oceanic crust; the ranking forbids it, so it should stay 0.
    pub subducted_continental_volume: f64,
}

/// A saved history.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SavedPlates {
    pub level: usize,
    pub time: f64,
    pub plates: Vec<EdgePlate>,
    pub upper: Vec<Option<usize>>,
    pub budget: Budget,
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
/// Two plates converge when they overlap by this many edges somewhere in a step.
const CONVERGE_EDGES: f64 = 0.01;

fn faces_of(g: &Icosphere) -> (Vec<[usize; 3]>, Vec<Vec<usize>>) {
    let mut faces = Vec::with_capacity(2 * g.len());
    let mut around = vec![Vec::new(); g.len()];
    for a in 0..g.len() {
        for &b in g.neighbours[a].iter().filter(|&&b| b > a) {
            for &c in g.neighbours[b].iter().filter(|&&c| c > b) {
                if g.neighbours[a].binary_search(&c).is_ok() {
                    for v in [a, b, c] {
                        around[v].push(faces.len());
                    }
                    faces.push([a, b, c]);
                }
            }
        }
    }
    (faces, around)
}

/// `f(0..n)` on `threads` threads, in order.
fn par_map<T: Send>(n: usize, threads: usize, f: impl Fn(usize) -> T + Sync) -> Vec<T> {
    if threads <= 1 || n < 2 {
        return (0..n).map(f).collect();
    }
    let chunk = n.div_ceil(threads);
    std::thread::scope(|s| {
        let hs: Vec<_> = (0..n)
            .step_by(chunk)
            .map(|lo| {
                let f = &f;
                s.spawn(move || (lo..(lo + chunk).min(n)).map(f).collect::<Vec<_>>())
            })
            .collect();
        hs.into_iter()
            .flat_map(|h| h.join().expect("plate thread"))
            .collect()
    })
}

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
                    other - score(p, x)
                })
                .collect();
            // a score is not a distance: only its zero line is used
            let psi = h.redistance(&f, true);
            let crust = (0..n)
                .map(|k| h.inside(psi[k]).then(|| crust(p, h.grid.pos[k])))
                .collect();
            h.plates.push(EdgePlate {
                axes: [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
                pole: normalize(pole),
                omega,
                psi,
                crust,
            });
        }
        h
    }

    pub fn save(&self) -> SavedPlates {
        SavedPlates {
            level: self.grid.level,
            time: self.time,
            plates: self.plates.clone(),
            upper: self.upper.clone(),
            budget: self.budget.clone(),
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

    /// ψ of plate `p` at the world point `x`: linear in the triangle of the plate's grid around it.
    fn psi_at(&self, p: usize, x: V3) -> f64 {
        let pl = &self.plates[p];
        let y = pl.to_plate(x);
        let k = self.grid.nearest(y);
        let psi = &pl.psi;
        // far from the edge all values are the cap
        if psi[k].abs() >= self.band()
            && self.grid.neighbours[k]
                .iter()
                .all(|&j| psi[j].to_bits() == psi[k].to_bits())
        {
            return psi[k];
        }
        let mut best = (f64::NEG_INFINITY, psi[k]);
        for &f in &self.around[k] {
            let [a, b, c] = self.faces[f];
            let (pa, pb, pc) = (self.grid.pos[a], self.grid.pos[b], self.grid.pos[c]);
            let vol = dot(pa, cross(pb, pc));
            let w = [
                dot(y, cross(pb, pc)) / vol,
                dot(y, cross(pc, pa)) / vol,
                dot(y, cross(pa, pb)) / vol,
            ];
            let low = w[0].min(w[1]).min(w[2]);
            if low > best.0 {
                let v = (w[0] * psi[a] + w[1] * psi[b] + w[2] * psi[c]) / (w[0] + w[1] + w[2]);
                best = (low, v);
            }
        }
        best.1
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

    /// The rule at cell `k` of plate `p`: its new ψ before the distances are renewed.
    fn new_edge(&self, p: usize, k: usize, others: &Option<Vec<(usize, f64)>>) -> f64 {
        let pl = &self.plates[p];
        let mine = pl.psi[k];
        let mut f = f64::NEG_INFINITY;
        for &(q, other) in others.iter().flatten() {
            let g = if (mine + other).abs() < REST {
                mine
            } else if mine + other >= 0.0 {
                0.5 * (mine - other)
            } else if self.above(p, q, pl.to_world(self.grid.pos[k])) {
                mine
            } else {
                -other
            };
            f = f.max(g);
        }
        if f.is_finite() {
            f
        } else {
            mine
        }
    }

    /// ψ from `f`, whose zero line is the edge: `f` itself on the cells of the triangles that the
    /// edge crosses (so an edge that did not move is not touched), the distance to the edge on the
    /// other cells within the band (on all of them with `renew_all`), the cap beyond.
    fn redistance(&self, f: &[f64], renew_all: bool) -> Vec<f64> {
        let (n, cap) = (f.len(), self.band());
        let mut near = vec![false; n];
        let mut segs: Vec<([usize; 3], V3, V3)> = Vec::new();
        for t in &self.faces {
            let neg = t.map(|v| f[v] < 0.0);
            if neg[0] == neg[1] && neg[1] == neg[2] {
                continue;
            }
            let mut ends = [[0.0; 3]; 2];
            let mut m = 0;
            for (i, j) in [(0, 1), (1, 2), (2, 0)] {
                if neg[i] != neg[j] {
                    let (a, b) = (t[i].min(t[j]), t[i].max(t[j]));
                    let s = f[a] / (f[a] - f[b]);
                    ends[m] = normalize(lerp(self.grid.pos[a], self.grid.pos[b], s));
                    m += 1;
                }
            }
            for &v in t {
                near[v] = true;
            }
            segs.push((*t, ends[0], ends[1]));
        }
        let mut dist = vec![cap; n];
        let mut seen = vec![usize::MAX; n];
        let mut stack = Vec::new();
        for (s, (t, a, b)) in segs.iter().enumerate() {
            let ab = sub(*b, *a);
            let l2 = dot(ab, ab);
            stack.extend_from_slice(t);
            for &v in t {
                seen[v] = s;
            }
            while let Some(v) = stack.pop() {
                let x = self.grid.pos[v];
                let u = if l2 > 0.0 {
                    (dot(sub(x, *a), ab) / l2).clamp(0.0, 1.0)
                } else {
                    0.0
                };
                let d = angle(x, normalize(lerp(*a, *b, u)));
                if d >= cap {
                    continue;
                }
                dist[v] = dist[v].min(d);
                for &w in &self.grid.neighbours[v] {
                    if seen[w] != s {
                        seen[w] = s;
                        stack.push(w);
                    }
                }
            }
        }
        (0..n)
            .map(|k| {
                if near[k] && !renew_all {
                    f[k].clamp(-cap, cap)
                } else if f[k] < 0.0 {
                    -dist[k]
                } else {
                    dist[k]
                }
            })
            .collect()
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
        let f = par_map(n * np, this.threads, |i| {
            this.new_edge(i / n, i % n, &others[i])
        });
        let psi = par_map(np, this.threads, |p| {
            this.redistance(&f[p * n..(p + 1) * n], false)
        });
        let keep = KEEP_EDGES * self.grid.max_edge();
        let line = -INSIDE_EDGES * self.grid.max_edge();
        for (p, new) in psi.into_iter().enumerate() {
            let pl = &mut self.plates[p];
            for (k, &b) in new.iter().enumerate() {
                let a = pl.psi[k];
                let area = self.grid.area[k];
                if a >= line && b < line {
                    // the edge passed the cell outwards: crust made as it passed, unless the crust
                    // that was here a moment ago is still kept
                    match pl.crust[k] {
                        Some(c) if c.continental => {
                            self.budget.collision_volume -= area * c.thickness;
                        }
                        Some(_) => self.budget.subducted_ocean_area -= area,
                        None => {
                            pl.crust[k] = Some(PlateCrust {
                                continental: false,
                                thickness: NEW_OCEAN_CRUST_THICKNESS,
                                made: start + dt * (a - line) / (a - b),
                            });
                            self.budget.new_ocean_area += area;
                        }
                    }
                } else if a < line && b >= line {
                    match pl.crust[k] {
                        Some(c) if c.continental => {
                            self.budget.collision_volume += area * c.thickness;
                        }
                        _ => self.budget.subducted_ocean_area += area,
                    }
                }
                if b > keep {
                    pl.crust[k] = None;
                }
            }
            pl.psi = new;
        }
    }

    /// The present moment on the world grid.
    pub fn moment(&self) -> PlateMoment {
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
        };
        for ((psi, p), next, crust) in cells {
            // no crust within two rings: a sliver of a plate narrower than a cell, at a new edge
            let c = crust.unwrap_or(PlateCrust {
                continental: false,
                thickness: NEW_OCEAN_CRUST_THICKNESS,
                made: self.time,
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
        }
        m
    }
}
