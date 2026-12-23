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
//! A split to keep the number of plates is first tried (once per call) as a **collapsing
//! transform** (question 115, option (b), owner 2026-12-18): the plate that splits (the largest,
//! 5.8) is cut through its largest piece (by area, as a cut) if that piece shows sea floor older
//! than [`RiftSettings::old_myr`] on the map (sea floor under another plate is already going under
//! and does not count). The circles tried pass through its oldest cell and through the [`POINTS`]
//! cells of the old sea floor's edge with the largest step in age to a neighbour, in [`DIRECTIONS`]
//! directions each. A circle may meet no continental crust of the piece (shown or not: the cut
//! parts every cell) and must leave on each side a fifth of the area the piece shows on the map (so
//! both halves are on the map). Its centre c is the middle of its band in the piece, and every part
//! of the band must lie less than 90° from c (the closing falls as the cosine of that distance and
//! turns to opening beyond; so a piece is cut only across less than a half circle); the step in
//! sea-floor age across it is taken over the band with each cell weighted by its closing rate (the
//! cosine of its distance from c), so the older side is older where the halves meet. The circle
//! with the largest step, at least [`RiftSettings::min_step_myr`], is taken. The halves converge at
//! [`RiftSettings::closing`] about c × n, so the old side goes under the young one (the pair's
//! upper plate is the one with the younger crust where they first overlap,
//! [`Plates::decide_upper`]). **Source:** Stern & Gerya (2018), "Subduction initiation in nature
//! and models: a review", Tectonophysics, doi:10.1016/j.tecto.2017.10.014, §5.1.3 and Fig. 8:
//! spontaneous subduction initiation by "oceanic transform faults/fracture zone collapse due to a
//! lateral thermal buoyancy contrast between adjacent oceanic plates of contrasting ages"; "old,
//! dense lithosphere sinks asymmetrically"; the weakness "must be a few thousand km long" (§6.2;
//! Izu–Bonin–Mariana 2500 km). No wander: a transform is a straight fault (*assumption*: a great
//! circle, not a small circle). Without such a path the split is made as below.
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
    /// Closing speed of a collapsing transform \[rad/Myr\], both halves together. **Source:** Bird
    /// (2003), doi:10.1029/2001GC000252, Table 3: mean relative velocity at subduction zones,
    /// 62.3 mm/a = 0.00978 rad/Myr on Earth.
    pub closing: f64,
    /// A split to keep the number of plates is a collapsing transform while some sea floor is older
    /// than this \[Myr\]: the owner's measure of old sea floor (question 115: Earth's oldest is about
    /// 180–200 Myr; Bird 2003 counts sea floor dated by magnetic anomalies, younger than 180 Ma).
    pub old_myr: f64,
    /// Smallest step in mean sea-floor age across a collapsing transform \[Myr\]. **Source:** Hall
    /// et al. (2003), as cited by Stern & Gerya (2018, §6.4): a fracture zone "with a 40 Myr age
    /// offset" became a self-sustaining subduction zone; *assumption* that this one modelled case is
    /// the least offset.
    pub min_step_myr: f64,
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
            closing: 0.0623 / 6.371,
            old_myr: 200.0,
            min_step_myr: 40.0,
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
    /// A collapsing transform through the oldest sea floor (question 115 (b)); the halves converge.
    Transform,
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
        let opening = self.evolution.rift.opening;
        Some(self.part(plate, &leave, (c, n), (kind, for_number), opening, since))
    }

    /// Let the pieces `leave` part from `plate` as a new plate, the halves moving apart (`speed` >
    /// 0) or together (< 0) about c × n at |`speed`| both together, and record the split.
    fn part(
        &mut self,
        plate: u64,
        leave: &[usize],
        (c, n): (V3, V3),
        (kind, for_number): (RiftKind, bool),
        speed: f64,
        since: f64,
    ) -> u64 {
        let new = self.separate(leave);
        let open = cross(c, n);
        let w = self.spin(plate);
        let half = 0.5 * speed;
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
        new
    }

    /// The inside crust cells of piece `p` that the piece shows on the map (the lowest ψ at the
    /// world point; sea floor under another plate, already going under, is not counted).
    fn shown_cells(&self, p: usize) -> Vec<bool> {
        let pl = &self.plates[p];
        par_map(self.grid.len(), self.threads, |k| {
            if pl.crust[k].is_none() || !self.inside(pl.psi[k]) {
                return false;
            }
            let x = pl.to_world(self.grid.pos[k]);
            let lowest = (0..self.plates.len())
                .map(|q| (self.psi_at(q, x), q))
                .min_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
            lowest.is_some_and(|o| o.1 == p)
        })
    }

    /// The path of a collapsing transform through piece `big` beside its old sea floor (module
    /// text), with `k0` its oldest cell and `shown` its cells on the map: the path's centre c (the
    /// middle of the path's band in the piece) and the normal n of its circle; None if no circle
    /// is allowed.
    fn transform_path(&self, big: usize, k0: usize, shown: &[bool]) -> Option<(V3, V3)> {
        let (old_myr, min_step) = (
            self.evolution.rift.old_myr,
            self.evolution.rift.min_step_myr,
        );
        let width = self.grid.max_edge();
        let pl = &self.plates[big];
        let age_at = |k: usize| -> Option<f64> {
            let c = pl.crust[k].filter(|c| !c.continental && shown[k])?;
            Some(self.time - c.made)
        };
        // the piece's inside cells (the cut parts all of them): place, area shown on the map,
        // sea-floor age shown on the map (crust under another plate is already going under), and
        // whether it is continental (shown or not)
        let cells: Vec<(V3, f64, Option<f64>, bool)> = (0..self.grid.len())
            .filter_map(|k| {
                let cr = pl.crust[k].filter(|_| self.inside(pl.psi[k]))?;
                let a = if shown[k] { self.grid.area[k] } else { 0.0 };
                let age = (shown[k] && !cr.continental).then_some(self.time - cr.made);
                Some((pl.to_world(self.grid.pos[k]), a, age, cr.continental))
            })
            .collect();
        // the edge of the old sea floor: old cells beside younger sea floor of the piece, the
        // largest step first (ties: the lower cell)
        let mut edge: Vec<(f64, usize)> = (0..self.grid.len())
            .filter_map(|k| {
                let a = age_at(k).filter(|&a| a > old_myr)?;
                let young = (self.grid.neighbours[k].iter())
                    .filter_map(|&j| age_at(j))
                    .fold(f64::INFINITY, f64::min);
                (young < a).then_some((a - young, k))
            })
            .collect();
        edge.sort_by(|a, b| b.0.total_cmp(&a.0).then(a.1.cmp(&b.1)));
        let mut through = vec![pl.to_world(self.grid.pos[k0])];
        through.extend((edge.iter().take(POINTS)).map(|&(_, k)| pl.to_world(self.grid.pos[k])));
        // (age step, n, c)
        let mut best: Option<(f64, V3, V3)> = None;
        for &c0 in &through {
            let e1 = normalize(cross(
                c0,
                if c0[2].abs() < 0.9 {
                    [0.0, 0.0, 1.0]
                } else {
                    [1.0, 0.0, 0.0]
                },
            ));
            let e2 = cross(c0, e1);
            'direction: for d in 0..DIRECTIONS {
                let t = std::f64::consts::PI * d as f64 / DIRECTIONS as f64;
                let n: V3 = [0, 1, 2].map(|i| t.cos() * e1[i] + t.sin() * e2[i]);
                let (mut sides, mut band, mut path) = ([0.0; 2], Vec::new(), Vec::new());
                for &(x, a, age, land) in &cells {
                    let s = dot(n, x);
                    let side = usize::from(s > 0.0);
                    sides[side] += a;
                    if s.abs() < width {
                        if land {
                            continue 'direction;
                        }
                        path.push(x);
                        if let Some(age) = age {
                            band.push((x, side, age));
                        }
                    }
                }
                if sides[0].min(sides[1]) <= 0.0
                    || sides[0].min(sides[1]) < BALANCE * (sides[0] + sides[1])
                {
                    continue;
                }
                // c: the middle of the band, on the circle; the halves close along the whole path
                // (the closing falls as the cosine of the distance from c and turns to opening
                // beyond 90°)
                let mid = path
                    .iter()
                    .fold([0.0; 3], |m, x| [0, 1, 2].map(|i| m[i] + x[i]));
                let m = [0, 1, 2].map(|i| mid[i] - dot(n, mid) * n[i]);
                if dot(m, m) <= 0.0 {
                    continue;
                }
                let c = unit(m);
                // every part of the path must close: none of it 90° or more from c (a path round
                // most of a circle has no such centre)
                if path.iter().any(|&x| dot(x, c) <= 0.0) {
                    continue;
                }
                // the step in age across the path, each cell weighted by its closing rate, so the
                // older side is the one that is older where the halves meet
                let (mut sum, mut w) = ([0.0; 2], [0.0; 2]);
                for &(x, side, age) in &band {
                    let r = dot(x, c);
                    sum[side] += r * age;
                    w[side] += r;
                }
                if w[0] <= 0.0 || w[1] <= 0.0 {
                    continue;
                }
                let step = (sum[1] / w[1] - sum[0] / w[0]).abs();
                if step >= min_step && best.is_none_or(|b| step > b.0) {
                    best = Some((step, n, c));
                }
            }
        }
        let (_, n, c) = best?;
        Some((c, n))
    }

    /// A split of `plate` by a collapsing transform (module text) through its largest piece (by
    /// area, as a cut to keep the number); returns the new plate's number.
    pub(super) fn transform_split(&mut self, plate: u64) -> Option<u64> {
        let &big = self.pieces_of(plate).iter().max_by(|&&a, &&b| {
            let (wa, wb) = (self.piece_centre(a, false).1, self.piece_centre(b, false).1);
            wa.total_cmp(&wb).then(b.cmp(&a))
        })?;
        // its oldest sea floor shown on the map, if older than `old_myr`
        let shown = self.shown_cells(big);
        let pl = &self.plates[big];
        let (_, k0) = (0..self.grid.len())
            .filter(|&k| shown[k])
            .filter_map(|k| Some((self.time - pl.crust[k].filter(|c| !c.continental)?.made, k)))
            .filter(|&(age, _)| age > self.evolution.rift.old_myr)
            .max_by(|a, b| a.0.total_cmp(&b.0).then(b.1.cmp(&a.1)))?;
        let (c, n) = self.transform_path(big, k0, &shown)?;
        let since = self.time - self.last_event(plate);
        let mut leave: Vec<usize> = (self.pieces_of(plate).into_iter())
            .filter(|&p| p != big && dot(n, self.piece_centre(p, false).0) > 0.0)
            .collect();
        leave.push(self.cut(big, |x| dot(n, x).clamp(-1.0, 1.0).asin()));
        let closing = self.evolution.rift.closing;
        let kind = (RiftKind::Transform, true);
        Some(self.part(plate, &leave, (c, n), kind, -closing, since))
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
    /// world cells ([`Plates::visible_plates`]): by a collapsing transform
    /// ([`Plates::transform_split`]), else along a suture or by a cut ([`Plates::split`]); stops if
    /// a split does not add a plate.
    pub fn keep_plate_number(&mut self) {
        // at most one collapsing transform per call. Each half keeps a fifth of the cells the piece
        // shows on the map, so both are on the map and the transform adds a plate; if not, stop
        // (as after a split that adds none)
        let mut tried = false;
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
            if !tried {
                tried = true;
                if self.transform_split(p).is_some() {
                    if self.visible_plates() > count {
                        continue;
                    }
                    return;
                }
            }
            let count = self.visible_plates();
            if self.split(p, true).is_none() || self.visible_plates() <= count {
                return;
            }
        }
    }
}
