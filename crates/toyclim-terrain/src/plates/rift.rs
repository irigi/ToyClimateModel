//! Rifting (design 5.6) and the smallest number of plates (design 5.8). Taken over from the
//! prototype `9d9725b` (branch `fable-plates-rift`) and rebuilt: the prototype cut every piece of a
//! plate, so the number of pieces grew with every split of a plate of many pieces (57 on seed 201).
//!
//! A plate splits in one of two ways, tried in this order:
//!
//! 1. **Along a suture** (5.6 item 1): a plate made by joins parts into the pieces that came with
//!    one join ([`super::Join::pieces`]) and the rest. No piece is cut, no crust moves, and the
//!    suture becomes a plate edge exactly. Only a join older than [`RiftSettings::rest_myr`] is
//!    undone, the oldest first (old sutures are weak); each side must keep a tenth of the plate's
//!    continental area (of its area, for a split to keep the number of plates).
//! 2. **A cut** (5.6 items 2–3): only the largest piece of the plate is cut (by continental area,
//!    or by area for a split to keep the number), along a great circle through its centre of
//!    continental area, of the [`DIRECTIONS`] tried the one that meets the least continental crust
//!    thickness and leaves a fifth of the weight on each side, with seeded wander. The plate's
//!    other pieces go whole to the side where their own centre lies. One piece is added.
//!
//! A cut adds its new half to every join that lists the piece it was cut from. A merge of a small
//! oceanic piece into its mate (`pieces::MAX_PIECES`) is not followed: the sea floor it held goes
//! with the mate's side of any suture.
//!
//! The halves move apart about the pole c × n (c the centre of the path or of the first group, n
//! towards the second), each with half of [`RiftSettings::opening`] added to the parent's motion,
//! and keep it for a newly drawn time (5.8).

use super::edge::par_map;
use super::motion::unit;
use super::{Plates, V3};
use crate::grid::{cross, dot, normalize};
use serde::{Deserialize, Serialize};

/// Directions tried for a cut.
const DIRECTIONS: usize = 18;
/// Points tried for a cut that keeps the number of plates (through the ocean, anywhere).
const POINTS: usize = 12;
/// Number of the waves of a path's wander around the sphere (design 5.6: correlation length about
/// 10 cells). *Assumption.*
const WANDER_WAVES: f64 = 15.0;
/// Each side of a cut keeps at least this share of the weight. *Assumption.*
const BALANCE: f64 = 0.2;
/// Each side of a split along a suture keeps at least this share of the weight: less than for a
/// cut, since the subducting side of a collision keeps little continent (two discs of 20°: 0.11 of
/// the plate's land). *Assumption.*
const SUTURE_BALANCE: f64 = 0.1;

/// Numbers of the rifting. *Assumptions, no source read*, except where said.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct RiftSettings {
    /// A plate may split when it carries more than this share of all continental area.
    pub share: f64,
    /// Time since the plate's last join or split before it may split \[Myr\].
    pub rest_myr: f64,
    /// Mean waiting time of a split after that \[Myr\].
    pub wait_myr: f64,
    /// Interval of the draws \[Myr\].
    pub every_myr: f64,
    /// Opening speed of a new rift \[rad/Myr\], both halves together. **Source:** Bird (2003),
    /// doi:10.1029/2001GC000252, Table 3: mean relative velocity at oceanic spreading ridges,
    /// 46.6 mm/a = 0.0073 rad/Myr on Earth.
    pub opening: f64,
    /// Fewer plates than this: the largest plate is split at once (design 5.8). **Source:** Bird
    /// (2003), doi:10.1029/2001GC000252, Table 1: 7 plates larger than 1 sr (Pacific, Africa,
    /// Antarctica, North America, Eurasia, Australia, South America; 10.18 sr, 81 % of the sphere;
    /// owner's ruling 2 of question 107). A setting of each world.
    pub min_plates: usize,
    /// Amplitude of a cut's wander \[cell edges\] (design 5.6: noise of 2–4 cells). *Assumption.*
    pub wander_edges: f64,
}

impl Default for RiftSettings {
    fn default() -> Self {
        RiftSettings {
            share: 1.0 / 3.0,
            rest_myr: 150.0,
            wait_myr: 100.0,
            every_myr: 10.0,
            opening: 0.0073,
            min_plates: 7,
            wander_edges: 2.0,
        }
    }
}

/// How a plate split.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum RiftKind {
    /// Along the suture of a join.
    Suture,
    /// A cut through the largest piece.
    Cut,
}

/// A split of a plate.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Rift {
    pub time: f64,
    /// The plate that split and the plate that left it.
    pub plate: u64,
    pub new: u64,
    pub kind: RiftKind,
    /// Made to keep [`RiftSettings::min_plates`] (else drawn by 5.6's rule).
    pub for_number: bool,
    /// Share of all continental area on each side after the split.
    pub continental: (f64, f64),
    /// Time since the plate's last join or split \[Myr\].
    pub since_event_myr: f64,
    /// The path's centre c and the normal n of its great circle, towards the new plate (for a
    /// suture split: the first group's centre, and n towards the other group).
    pub path: (V3, V3),
}

impl Plates {
    /// Area-weighted centre (not normalised) and weight of the cells of piece `p` inside, of its
    /// continental cells only if `land`.
    fn piece_centre(&self, p: usize, land: bool) -> (V3, f64) {
        let pl = &self.plates[p];
        let (mut c, mut a) = ([0.0; 3], 0.0);
        for k in 0..self.grid.len() {
            if self.inside(pl.psi[k]) && (!land || pl.crust[k].is_some_and(|c| c.continental)) {
                let (w, x) = (self.grid.area[k], pl.to_world(self.grid.pos[k]));
                a += w;
                c = [0, 1, 2].map(|i| c[i] + w * x[i]);
            }
        }
        (c, a)
    }

    /// Time of the last join or split of `plate` (0 if none).
    pub fn last_event(&self, plate: u64) -> f64 {
        let joins = self
            .joins
            .iter()
            .filter(|j| j.plate == plate)
            .map(|j| j.time);
        let rifts = (self.evolution.rifts.iter())
            .filter(|r| r.plate == plate || r.new == plate)
            .map(|r| r.time);
        joins.chain(rifts).fold(0.0, f64::max)
    }

    /// The suture split of `plate`: the indices of the pieces that leave, or None.
    fn suture_split(&self, plate: u64, land: bool) -> Option<Vec<usize>> {
        let mine = self.pieces_of(plate);
        let weight =
            |ps: &[usize]| -> f64 { ps.iter().map(|&p| self.piece_centre(p, land).1).sum() };
        let total = weight(&mine);
        let mut joins: Vec<&super::Join> = self
            .joins
            .iter()
            .filter(|j| self.time - j.time >= self.evolution.rift.rest_myr)
            .collect();
        joins.sort_by(|a, b| a.time.total_cmp(&b.time));
        for j in joins {
            let (b, a): (Vec<usize>, Vec<usize>) = mine
                .iter()
                .partition(|&&p| j.pieces.contains(&self.plates[p].id));
            if a.is_empty() || b.is_empty() {
                continue;
            }
            if weight(&a).min(weight(&b)) >= SUTURE_BALANCE * total && total > 0.0 {
                return Some(b);
            }
        }
        None
    }

    /// The cut split of `plate`: cuts its largest piece along a great circle through its centre
    /// (`points` = 0) or through one of `points` drawn points, and returns the indices of the
    /// pieces that leave, the path's centre c and the normal n of its plane (towards them).
    fn cut_split(&mut self, plate: u64, land: bool, points: usize) -> Option<(Vec<usize>, V3, V3)> {
        let width = self.grid.max_edge();
        let mine = self.pieces_of(plate);
        let &big = mine.iter().max_by(|&&a, &&b| {
            let (wa, wb) = (self.piece_centre(a, land).1, self.piece_centre(b, land).1);
            wa.total_cmp(&wb).then(b.cmp(&a))
        })?;
        let (c0, w0) = self.piece_centre(big, land);
        if w0 <= 0.0 {
            return None;
        }
        let through: Vec<V3> = if points == 0 {
            vec![normalize(c0)]
        } else {
            (0..points).map(|_| self.rng.unit_vector()).collect()
        };
        // the piece's cells: place, area, weight, continental thickness (0 in the ocean)
        let pl = &self.plates[big];
        let cells: Vec<(V3, f64, f64, f64)> = (0..self.grid.len())
            .filter_map(|k| {
                let cr = pl.crust[k].filter(|_| self.inside(pl.psi[k]))?;
                let h = if cr.continental { cr.thickness } else { 0.0 };
                let a = self.grid.area[k];
                let w = if land && h == 0.0 { 0.0 } else { a };
                Some((pl.to_world(self.grid.pos[k]), a, w, h))
            })
            .collect();
        let mut best: Option<(f64, V3, V3)> = None;
        for &c in &through {
            let e1 = normalize(cross(
                c,
                if c[2].abs() < 0.9 {
                    [0.0, 0.0, 1.0]
                } else {
                    [1.0, 0.0, 0.0]
                },
            ));
            let e2 = cross(c, e1);
            for d in 0..DIRECTIONS {
                let t = std::f64::consts::PI * d as f64 / DIRECTIONS as f64;
                let n: V3 = [0, 1, 2].map(|i| t.cos() * e1[i] + t.sin() * e2[i]);
                let (mut sides, mut cost) = ([0.0; 2], 0.0);
                for &(x, a, w, h) in &cells {
                    let s = dot(n, x);
                    sides[usize::from(s > 0.0)] += w;
                    if s.abs() < width {
                        cost += a * h;
                    }
                }
                if sides[0].min(sides[1]) < BALANCE * (sides[0] + sides[1]) {
                    continue;
                }
                if best.is_none_or(|b| cost < b.0) {
                    best = Some((cost, c, n));
                }
            }
        }
        let (_, _, n) = best?;
        // the path's centre: the piece's centre on the path's circle, so that the opening about
        // c × n parts the halves across the whole piece (a drawn point may lie beyond it)
        let c = unit([0, 1, 2].map(|i| c0[i] - dot(n, c0) * n[i]));
        let waves: Vec<(V3, f64)> = (0..4)
            .map(|_| {
                (
                    self.rng.unit_vector(),
                    std::f64::consts::TAU * self.rng.uniform(),
                )
            })
            .collect();
        let amp = self.evolution.rift.wander_edges * width / 2.0f64.sqrt();
        let g = |x: V3| -> f64 {
            let w: f64 = waves
                .iter()
                .map(|(d, f)| (WANDER_WAVES * dot(*d, x) + f).sin())
                .sum();
            dot(n, x).clamp(-1.0, 1.0).asin() + 0.5 * amp * w
        };
        // the other pieces go whole to the side of their centre (decided before the cut)
        let mut leave: Vec<usize> = mine
            .iter()
            .filter(|&&p| p != big && g(unit(self.piece_centre(p, false).0)) > 0.0)
            .copied()
            .collect();
        leave.push(self.cut(big, g));
        Some((leave, c, n))
    }

    /// Split `plate`; returns the new plate's number.
    pub(super) fn split(&mut self, plate: u64, for_number: bool) -> Option<u64> {
        let land = !for_number;
        let since = self.time - self.last_event(plate);
        let (leave, c, n, kind) = if let Some(b) = self.suture_split(plate, land) {
            let ca = self
                .pieces_of(plate)
                .iter()
                .filter(|p| !b.contains(p))
                .fold([0.0; 3], |s, &p| {
                    let c = self.piece_centre(p, land).0;
                    [0, 1, 2].map(|i| s[i] + c[i])
                });
            let cb = b.iter().fold([0.0; 3], |s, &p| {
                let c = self.piece_centre(p, land).0;
                [0, 1, 2].map(|i| s[i] + c[i])
            });
            let (ca, cb) = (unit(ca), unit(cb));
            // n: towards the leaving group, perpendicular to ca
            let n = unit(cross(cross(ca, cb), ca));
            (b, ca, n, RiftKind::Suture)
        } else {
            let (l, c, n) = self.cut_split(plate, land, if for_number { POINTS } else { 0 })?;
            (l, c, n, RiftKind::Cut)
        };
        let new = self.separate(&leave);
        let open = cross(c, n);
        let w = self.spin(plate);
        let half = 0.5 * self.evolution.rift.opening;
        for (pl, s) in [(plate, -half), (new, half)] {
            let v = [0, 1, 2].map(|i| w[i] + s * open[i]);
            let l = dot(v, v).sqrt();
            self.set_motion(pl, if l > 0.0 { v } else { [0.0, 0.0, 1.0] }, l);
            self.hold(pl);
        }
        self.drop_empty_pieces();
        let total: f64 = self
            .plate_numbers()
            .iter()
            .map(|&p| self.plate_areas(p).1)
            .sum();
        let share = |h: &Self, p: u64| h.plate_areas(p).1 / total.max(f64::MIN_POSITIVE);
        let continental = (share(self, plate), share(self, new));
        self.evolution.rifts.push(Rift {
            time: self.time,
            plate,
            new,
            kind,
            for_number,
            continental,
            since_event_myr: since,
            path: (c, n),
        });
        Some(new)
    }

    /// 5.6's draw over an interval `every` \[Myr\]: each plate with more than
    /// [`RiftSettings::share`] of all continental area, at rest for [`RiftSettings::rest_myr`],
    /// splits with probability 1 − exp(−every / wait).
    pub fn rift_draw(&mut self, every: f64) {
        let s = self.evolution.rift.clone();
        let total: f64 = self
            .plate_numbers()
            .iter()
            .map(|&p| self.plate_areas(p).1)
            .sum();
        for p in self.plate_numbers() {
            let land = self.plate_areas(p).1;
            if land <= s.share * total || self.time - self.last_event(p) < s.rest_myr {
                continue;
            }
            if self.rng.uniform() < 1.0 - (-every / s.wait_myr).exp() {
                self.split(p, false);
            }
        }
    }

    /// The number of plates that own a world cell (the lowest ψ there, as in a moment). A plate whose
    /// every inside cell lies under another plate is not one of the map's plates: a one-cell remnant
    /// (0.0012 sr) counted among the seven while the map showed six (seed 2 of PR 3, 1 Gyr: such a
    /// plate from 635 Myr, another from 672 Myr; the map at 750 Myr showed six plates).
    pub fn visible_plates(&self) -> usize {
        let own = par_map(self.grid.len(), self.threads, |w| {
            let x = self.grid.pos[w];
            (0..self.plates.len())
                .map(|p| (self.psi_at(p, x), p))
                .min_by(|a, b| a.0.total_cmp(&b.0))
                .map(|o| self.plates[o.1].plate)
        });
        let mut v: Vec<u64> = own.into_iter().flatten().collect();
        v.sort_unstable();
        v.dedup();
        v.len()
    }

    /// Split the largest plate (by area) while fewer than [`RiftSettings::min_plates`] plates own
    /// world cells ([`Plates::visible_plates`]); stops if a split does not add one.
    pub fn keep_plate_number(&mut self) {
        loop {
            let count = self.visible_plates();
            if count >= self.evolution.rift.min_plates {
                return;
            }
            let Some(p) = self
                .plate_numbers()
                .into_iter()
                .map(|p| (p, self.plate_areas(p).0))
                .max_by(|x, y| x.1.total_cmp(&y.1).then(y.0.cmp(&x.0)))
                .map(|(p, _)| p)
            else {
                return;
            };
            if self.split(p, true).is_none() || self.visible_plates() <= count {
                return;
            }
        }
    }
}
