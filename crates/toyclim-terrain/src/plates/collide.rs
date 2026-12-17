//! Collision, mountain belts and their decay (design 5.2, 5.3; acceptance row 10).
//!
//! When a continental cell of one piece goes under another piece, its volume is not lost: it is
//! given to the continental cells of the upper piece within [`Settings::belt_width_km`] of the point,
//! weighted by (1 − d/W) (if none, to the nearest continental cell); no cell is raised past
//! [`Settings::max_thickness_m`], the rest going to cells farther out, up to 4 W; what does not fit
//! there becomes new continental margin (ocean cells nearest to the point turned continental at
//! h_ref, booked as `turned`; owner's ruling 3 of 2026-12-17). The receivers' `belt` is set to now.
//! Where continent meets continent, the closing speed summed over the contact and divided by the
//! number of cells of the pair's whole converging edge, times the step, is added to the pair's
//! shortening (ruling 2: a short contact does not weld two large plates); past
//! [`Settings::join_shortening_km`] the two plates are joined with the area-weighted mean of their
//! angular velocities (ruling 1: no other rule joins them).
//!
//! Belts decay: continental crust thicker than the start's mean thickness h_ref relaxes as
//! h ← h_ref + (h − h_ref) e^{−dt/τ}, exact for any step; the loss is booked as `eroded`.

use super::edge::angle;
use super::{Plates, V3};
use crate::grid::{cross, dot, normalize};
use serde::{Deserialize, Serialize};

/// Numbers of the G1b events. Each is either read from a paper (cited) or a placeholder.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Settings {
    /// Planet radius \[km\]: a property of the planet (Earth's mean radius by default).
    pub radius_km: f64,
    /// Width of the belt that receives the crust of a collision \[km\]. **Assumption, no source
    /// read** (design 5.2: 150 km).
    pub belt_width_km: f64,
    /// Largest continental crust thickness \[m\]: 72 km, the thickest continental crust measured by
    /// seismic refraction (Tibetan Plateau), Christensen & Mooney (1995, J. Geophys. Res. 100, 9761,
    /// p. 9763; orogens 30–72 km, p. 9766).
    pub max_thickness_m: f64,
    /// Shortening along a continental contact after which the two plates are joined \[km\].
    /// **Assumption, no source read** (design 5.2: 500 km).
    pub join_shortening_km: f64,
    /// e-folding time of the excess thickness of a belt \[Myr\]; None switches the decay off.
    /// Default 100 Myr (owner, 2026-12-17): Baldwin, Whipple & Tucker (2003, J. Geophys. Res. 108(B3),
    /// 2158, p. ETG 7-2, para. 3) quote from Pazzaglia & Brandon (1996), **second-hand**, a global
    /// average decay timescale of mean elevation of 69 Myr including isostatic compensation,
    /// "effectively a topographic half-life" of an exponential decline: 69 / ln 2 = 99.5 Myr,
    /// rounded. Were 69 Myr an e-folding time, the value would be 69 Myr. The value is for Earth's
    /// climate; it stays a setting of each world, and a dry planet would need a longer time (the
    /// same paragraph's sequel, para. 4, cites longer timescales in arid regions).
    pub belt_decay_myr: Option<f64>,
    /// PROTOTYPE: share of the eroded crust laid down at the piece's own continental margin (the rest is
    /// lost, as before). 0 = off.
    pub margin_share: f64,
    /// PROTOTYPE: thickness of that new margin, as a share of h_ref (thinner crust: a shelf).
    pub margin_thickness: f64,
    /// PROTOTYPE of 5.5: arc magma per area of sea floor subducted \[m\]. 0 = off.
    pub arc_yield_m: f64,
    /// PROTOTYPE of 5.5: thickness at which an arc cell counts as continental \[m\].
    pub arc_continental_m: f64,
}

impl Default for Settings {
    fn default() -> Self {
        Settings {
            radius_km: 6371.0,
            belt_width_km: 150.0,
            max_thickness_m: 72_000.0,
            join_shortening_km: 500.0,
            belt_decay_myr: Some(100.0),
            margin_share: 0.0,
            margin_thickness: 1.0,
            arc_yield_m: 0.0,
            arc_continental_m: 20_000.0,
        }
    }
}

/// A continental cell that went under in this step.
pub(super) struct Exit {
    /// The world point of the cell that went under.
    pub x: V3,
    /// The piece that receives the volume (the one that cut the cell, else the one now there).
    pub r: usize,
    pub volume: f64,
    /// Cut by another piece (a collision: the receivers become a belt); else the crust goes back
    /// to its own piece.
    pub belt: bool,
    /// The plate the crust came from: no new margin is made on it (it would go under again).
    pub from: u64,
}

/// Per pair of plates: cells of the converging edge.
pub(super) type EdgeCount = ((u64, u64), usize);
/// Per pair of plates: sum of the closing speed \[rad/Myr\] over the continental contact.
pub(super) type Closing = ((u64, u64), f64);

/// A join of two plates.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Join {
    pub time: f64,
    /// The plate kept and the plate joined into it.
    pub plate: u64,
    pub joined: u64,
    /// Shortening at the join \[km\].
    pub shortening_km: f64,
    /// Ids of the pieces that came with the joined plate: the suture of the join is their edge
    /// against the rest of the plate (rifting along it, design 5.6 item 1).
    #[serde(default)]
    pub pieces: Vec<u64>,
}

impl Plates {
    /// Angular distance \[rad\] of `km` on the planet.
    fn rad(&self, km: f64) -> f64 {
        km / self.settings.radius_km
    }

    /// Outward unit normal of piece `r`'s edge near the world point `x` (the gradient of ψ_r).
    fn outward(&self, r: usize, x: V3) -> V3 {
        let e1 = normalize(cross(
            x,
            if x[2].abs() < 0.9 {
                [0.0, 0.0, 1.0]
            } else {
                [1.0, 0.0, 0.0]
            },
        ));
        let e2 = cross(x, e1);
        let h = 0.5 * self.grid.max_edge();
        let at = |e: V3, s: f64| normalize([0, 1, 2].map(|i| x[i] + s * h * e[i]));
        let g1 = self.psi_at(r, at(e1, 1.0)) - self.psi_at(r, at(e1, -1.0));
        let g2 = self.psi_at(r, at(e2, 1.0)) - self.psi_at(r, at(e2, -1.0));
        let g = [0, 1, 2].map(|i| g1 * e1[i] + g2 * e2[i]);
        let l = dot(g, g).sqrt();
        if l > 0.0 {
            g.map(|c| c / l)
        } else {
            g
        }
    }

    /// Speed \[rad/Myr\] at which piece `p` moves into piece `r` at `x`, normal to `r`'s edge.
    pub(super) fn closing_speed(&self, p: usize, r: usize, x: V3) -> f64 {
        let sp = self.plates[p].pole.map(|c| c * self.plates[p].omega);
        let sr = self.plates[r].pole.map(|c| c * self.plates[r].omega);
        let v = cross([0, 1, 2].map(|i| sp[i] - sr[i]), x);
        -dot(v, self.outward(r, x))
    }

    /// Continental cells of piece `r` inside it, within `w` \[rad\] of the plate point `y`, with
    /// their distance.
    fn continental_within(&self, r: usize, y: V3, w: f64) -> Vec<(usize, f64)> {
        let pl = &self.plates[r];
        let k0 = self.grid.nearest(y);
        let mut seen = vec![false; self.grid.len()];
        let (mut stack, mut out) = (vec![k0], Vec::new());
        seen[k0] = true;
        while let Some(k) = stack.pop() {
            let d = angle(self.grid.pos[k], y);
            if d >= w && k != k0 {
                continue;
            }
            if d < w && self.inside(pl.psi[k]) && pl.crust[k].is_some_and(|c| c.continental) {
                out.push((k, d));
            }
            for &j in &self.grid.neighbours[k] {
                if !seen[j] {
                    seen[j] = true;
                    stack.push(j);
                }
            }
        }
        out.sort_unstable_by_key(|c| c.0);
        out
    }

    /// Give `v` \[sr·m\] of continental crust to piece `r` at the world point `x` (design 5.2).
    pub(super) fn deposit(&mut self, r: usize, x: V3, mut v: f64, belt: bool, from: u64) {
        let y = self.plates[r].to_plate(x);
        let hmax = self.settings.max_thickness_m;
        let now = belt.then_some(self.time);
        let w0 = self.rad(self.settings.belt_width_km);
        // the belt: within W, 2 W and 4 W, cells filled up to h_max (owner's ruling 3, 2026-12-17)
        for w in [w0, 2.0 * w0, 4.0 * w0] {
            let mut cand: Vec<(usize, f64)> = self
                .continental_within(r, y, w)
                .into_iter()
                .map(|(k, d)| (k, 1.0 - d / w))
                .collect();
            if cand.is_empty() {
                cand = vec![(self.nearest_receiver(r, y), 1.0)];
            }
            v = self.fill(r, &cand, v, hmax, now);
            if v <= 0.0 {
                return;
            }
        }
        // the belt is full: the rest becomes new margin, ocean cells nearest to the point turned
        // continental at h_ref (booked as `turned`); a full scrap passes it on to the other pieces of
        // its plate, then to the pieces of other plates nearest to the point by their nearest ocean
        // cell that can take crust; never to the plate the crust came from (it would go under again)
        v = self.accrete(r, y, v, now);
        if v <= 0.0 {
            return;
        }
        let mut rest: Vec<(bool, f64, usize)> = (0..self.plates.len())
            .filter(|&q| q != r && self.plates[q].plate != from)
            .filter_map(|q| {
                let d = self.nearest_margin(q, x)?;
                Some((self.plates[q].plate != self.plates[r].plate, d, q))
            })
            .collect();
        rest.sort_by(|a, b| a.0.cmp(&b.0).then(a.1.total_cmp(&b.1)).then(a.2.cmp(&b.2)));
        for (_, _, q) in rest {
            if v <= 0.0 {
                return;
            }
            v = self.accrete(q, self.plates[q].to_plate(x), v, now);
        }
        if v > 0.0 {
            // no ocean cell left on the sphere: the only case in which crust passes h_max; counted
            let k = self.nearest_receiver(r, y);
            self.raise(r, k, v, now);
            self.budget.over_max_thickness += 1;
        }
    }

    /// Angle from the world point `x` to the nearest cell of piece `q` that can become or fill margin
    /// (inside, at most h_ref / 2 thick); None if it has none.
    fn nearest_margin(&self, q: usize, x: V3) -> Option<f64> {
        let (h, pl) = (self.budget.reference_thickness, &self.plates[q]);
        let y = pl.to_plate(x);
        (0..self.grid.len())
            .filter(|&k| {
                self.inside(pl.psi[k]) && pl.crust[k].is_some_and(|c| c.thickness <= 0.5 * h)
            })
            .map(|k| angle(self.grid.pos[k], y))
            .min_by(f64::total_cmp)
    }

    /// Turn ocean cells of piece `r` at most h_ref / 2 thick, nearest to the plate point `y` first, into
    /// continent of h_ref until `v` \[sr·m\] is used; returns what is left. The last cell turned may
    /// be thinner than h_ref (down to its ocean crust's thickness); continental cells at most h_ref / 2
    /// thick are candidates too, so a later overflow fills it before it turns new sea floor.
    fn accrete(&mut self, r: usize, y: V3, v: f64, now: Option<f64>) -> f64 {
        self.accrete_to(r, y, v, now, self.budget.reference_thickness)
    }

    /// [`Plates::accrete`] up to the thickness `h`.
    fn accrete_to(&mut self, r: usize, y: V3, mut v: f64, now: Option<f64>, h: f64) -> f64 {
        let pl = &self.plates[r];
        let mut sea: Vec<(f64, usize)> = (0..self.grid.len())
            // only ocean crust at most half as thick as h_ref becomes margin, so that every cell
            // turned takes at least h_ref / 2 of the volume (a cell about as thick as h_ref would
            // turn and take nothing, and every ocean cell of the piece would turn)
            // a margin cell turned before but left thin (the last of an earlier overflow) is filled
            // like an ocean cell, so thin turned cells do not pile up (found in the worlds of PR E2:
            // 480–650 continental cells of 7.1–20 km in seed 1)
            .filter(|&k| {
                self.inside(pl.psi[k])
                    && pl.crust[k].is_some_and(|c| {
                        // a continental cell not yet full is filled up, however thick already
                        c.thickness <= 0.5 * h || (c.continental && c.thickness < 0.98 * h)
                    })
            })
            .map(|k| (angle(self.grid.pos[k], y), k))
            .collect();
        sea.sort_unstable_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
        for (_, k) in sea {
            if v <= 0.0 {
                return 0.0;
            }
            let area = self.grid.area[k];
            let c = self.plates[r].crust[k].as_mut().expect("crust");
            let add = v.min((h - c.thickness).max(0.0) * area);
            if !c.continental {
                c.continental = true;
                self.budget.turned += area * c.thickness;
            }
            // a cell filled outside a belt keeps the time of its last mountain building
            if now.is_some() {
                c.belt = now;
            }
            c.thickness += add / area;
            v -= add;
        }
        v
    }

    /// The nearest continental cell of piece `r` to the plate point `y`; if `r` has none, its
    /// nearest inside cell is turned continental (its whole thickness booked as `turned`).
    fn nearest_receiver(&mut self, r: usize, y: V3) -> usize {
        let pl = &self.plates[r];
        let best = |land: bool| {
            (0..self.grid.len())
                .filter(|&k| {
                    self.inside(pl.psi[k]) && pl.crust[k].is_some_and(|c| c.continental || !land)
                })
                .min_by(|&a, &b| {
                    angle(self.grid.pos[a], y)
                        .total_cmp(&angle(self.grid.pos[b], y))
                        .then(a.cmp(&b))
                })
        };
        if let Some(k) = best(true) {
            return k;
        }
        let k = best(false).expect("a receiving piece has a cell inside");
        let c = self.plates[r].crust[k].as_mut().expect("crust");
        c.continental = true;
        self.budget.turned += self.grid.area[k] * c.thickness;
        k
    }

    /// Spread `v` over `cand` (cell, weight) of piece `r` up to `hmax`; returns what is left.
    fn fill(
        &mut self,
        r: usize,
        cand: &[(usize, f64)],
        mut v: f64,
        hmax: f64,
        now: Option<f64>,
    ) -> f64 {
        let mut open: Vec<(usize, f64)> = cand
            .iter()
            .copied()
            .filter(|&(k, wt)| wt > 0.0 && self.thickness(r, k) < hmax)
            .collect();
        while v > 0.0 && !open.is_empty() {
            let total: f64 = open.iter().map(|c| c.1).sum();
            let mut placed = 0.0;
            let mut capped = false;
            let mut next = Vec::with_capacity(open.len());
            for &(k, wt) in &open {
                let area = self.grid.area[k];
                let room = (hmax - self.thickness(r, k)) * area;
                let share = v * wt / total;
                if share >= room {
                    self.set_thickness(r, k, hmax, now);
                    placed += room;
                    capped = true;
                } else {
                    let h = self.thickness(r, k) + share / area;
                    self.set_thickness(r, k, h, now);
                    placed += share;
                    next.push((k, wt));
                }
            }
            if !capped {
                return 0.0;
            }
            v -= placed;
            open = next;
        }
        v.max(0.0)
    }

    fn thickness(&self, r: usize, k: usize) -> f64 {
        self.plates[r].crust[k].map_or(0.0, |c| c.thickness)
    }

    fn set_thickness(&mut self, r: usize, k: usize, h: f64, now: Option<f64>) {
        let c = self.plates[r].crust[k].as_mut().expect("receiver crust");
        c.thickness = h;
        if now.is_some() {
            c.belt = now;
        }
    }

    /// Whether piece `r` has a cell inside with crust.
    pub(super) fn has_inside(&self, r: usize) -> bool {
        let pl = &self.plates[r];
        (0..self.grid.len()).any(|k| self.inside(pl.psi[k]) && pl.crust[k].is_some())
    }

    /// Mean thickness \[m\] of the continental crust inside the pieces; 0 without continents.
    pub(super) fn mean_continental_thickness(&self) -> f64 {
        let (mut v, mut a) = (0.0, 0.0);
        for pl in &self.plates {
            for (k, c) in pl.crust.iter().enumerate() {
                if let Some(c) = c.filter(|c| c.continental && self.inside(pl.psi[k])) {
                    v += self.grid.area[k] * c.thickness;
                    a += self.grid.area[k];
                }
            }
        }
        if a > 0.0 {
            v / a
        } else {
            0.0
        }
    }

    fn raise(&mut self, r: usize, k: usize, v: f64, now: Option<f64>) {
        let h = self.thickness(r, k) + v / self.grid.area[k];
        self.set_thickness(r, k, h, now);
    }

    /// The converging edges of this step: the cells of each piece cut back by another plate with
    /// the new edge within half a cell. Per pair of plates (lower number first, in order): the
    /// number of such cells, and the sum of the closing speed over those that are continent under
    /// continent (the contact).
    pub(super) fn contact(&self, rule: &[(f64, Option<usize>)]) -> (Vec<EdgeCount>, Vec<Closing>) {
        let n = self.grid.len();
        let near = 0.5 * self.grid.max_edge();
        let mut edge: Vec<EdgeCount> = Vec::new();
        let mut closing: Vec<Closing> = Vec::new();
        for (i, &(f, cut)) in rule.iter().enumerate() {
            let (p, k) = (i / n, i % n);
            let pl = &self.plates[p];
            let (Some(q), Some(c)) = (cut, pl.crust[k]) else {
                continue;
            };
            if f.abs() > near || !self.inside(pl.psi[k]) {
                continue;
            }
            let (a, b) = (pl.plate, self.plates[q].plate);
            if a == b {
                continue;
            }
            let key = (a.min(b), a.max(b));
            let x = pl.to_world(self.grid.pos[k]);
            // at the point where the ranking was asked ([`Plates::above`])
            let xs = self.grid.pos[self.grid.nearest(x)];
            let cc = c.continental && self.crust_at(q, xs).is_some_and(|c| c.continental);
            match edge.iter_mut().find(|e| e.0 == key) {
                Some(e) => e.1 += 1,
                None => edge.push((key, 1)),
            }
            if cc {
                let v = self.closing_speed(p, q, x);
                match closing.iter_mut().find(|e| e.0 == key) {
                    Some(e) => e.1 += v,
                    None => closing.push((key, v)),
                }
            }
        }
        edge.sort_by_key(|e| e.0);
        closing.sort_by_key(|e| e.0);
        (edge, closing)
    }

    /// The shortening \[km\] recorded for plates `a`, `b`.
    pub fn shortening_km(&self, a: u64, b: u64) -> f64 {
        let key = (a.min(b), a.max(b));
        self.shortening
            .iter()
            .find(|s| (s.0, s.1) == key)
            .map_or(0.0, |s| s.2 * self.settings.radius_km)
    }

    /// Add `d` \[rad\] to the shortening of plates `a`, `b`.
    pub(super) fn add_shortening(&mut self, a: u64, b: u64, d: f64) {
        let key = (a.min(b), a.max(b));
        match self.shortening.iter_mut().find(|s| (s.0, s.1) == key) {
            Some(s) => s.2 += d,
            None => {
                self.shortening.push((key.0, key.1, d));
                self.shortening.sort_by_key(|s| (s.0, s.1));
            }
        }
    }

    /// Join the pairs of plates converging this step (`edge`, in plate-pair order) whose shortening
    /// passed S_join (design 5.2; the only rule, owner's ruling 1 of 2026-12-17).
    pub(super) fn join_collided(&mut self, edge: &[EdgeCount]) {
        let limit = self.rad(self.settings.join_shortening_km);
        let mut done: Vec<u64> = Vec::new();
        for &((a, b), _) in edge {
            if done.contains(&a) || done.contains(&b) || self.pieces_of(a).is_empty() {
                continue;
            }
            let s = self.shortening_km(a, b);
            if self.rad(s) >= limit {
                let (pole, omega) = self.joined_motion(a, b);
                let pieces = self
                    .pieces_of(b)
                    .iter()
                    .map(|&p| self.plates[p].id)
                    .collect();
                self.join(a, b);
                self.set_motion(a, pole, omega);
                self.shortening.retain(|x| (x.0, x.1) != (a, b));
                self.joins.push(Join {
                    time: self.time,
                    plate: a,
                    joined: b,
                    shortening_km: s,
                    pieces,
                });
                done.extend([a, b]);
            }
        }
    }

    /// The decay of belts over `dt` (design 5.3); the loss is booked as `eroded`.
    pub(super) fn decay_belts(&mut self, dt: f64) {
        let Some(tau) = self.settings.belt_decay_myr else {
            return;
        };
        let (f, href) = ((-dt / tau).exp(), self.budget.reference_thickness);
        // without continents at the start there is no h_ref to decay toward
        if href <= 0.0 {
            return;
        }
        let share = self.settings.margin_share;
        let mut lost = 0.0;
        // per piece: the volume eroded, and the cell that lost most (its margin grows first)
        let mut per: Vec<(f64, f64, usize)> = Vec::new();
        for pl in &mut self.plates {
            let mut e = (0.0, 0.0, 0);
            for (k, c) in pl.crust.iter_mut().enumerate() {
                let inside = pl.psi[k] < -super::INSIDE_EDGES * self.grid.max_edge();
                if let Some(c) = c.as_mut().filter(|c| c.continental && inside) {
                    if c.thickness > href {
                        let h = href + (c.thickness - href) * f;
                        let v = self.grid.area[k] * (c.thickness - h);
                        e.0 += v;
                        if v > e.1 {
                            (e.1, e.2) = (v, k);
                        }
                        c.thickness = h;
                    }
                }
            }
            lost += e.0;
            per.push(e);
        }
        self.budget.eroded += lost;
        if share > 0.0 {
            for (r, e) in per.into_iter().enumerate() {
                if e.0 > 0.0 {
                    let y = self.grid.pos[e.2];
                    let left = self.accrete_to(
                        r,
                        y,
                        share * e.0,
                        None,
                        href * self.settings.margin_thickness,
                    );
                    self.budget.eroded -= share * e.0 - left;
                }
            }
        }
    }

    /// PROTOTYPE of 5.5: magma of `area` of sea floor that went under piece `r` at the world point `x`.
    pub(super) fn arc(&mut self, r: usize, x: V3, area: f64) {
        let y = self.plates[r].to_plate(x);
        let d = self.rad(170.0);
        let k0 = self.grid.nearest(y);
        let pl = &self.plates[r];
        let mut best: Option<(f64, usize)> = None;
        for &j in std::iter::once(&k0).chain(&self.grid.neighbours[k0]) {
            for &i in std::iter::once(&j).chain(&self.grid.neighbours[j]) {
                if self.inside(pl.psi[i]) && pl.crust[i].is_some() {
                    let m = (pl.psi[i] + d).abs();
                    if best.is_none_or(|(b, l)| m < b || (m == b && i < l)) {
                        best = Some((m, i));
                    }
                }
            }
        }
        let Some((_, k)) = best else { return };
        let a = self.grid.area[k];
        let hc = self.settings.arc_continental_m;
        let hmax = self.settings.max_thickness_m;
        let c = self.plates[r].crust[k].as_mut().expect("crust");
        let add = (self.settings.arc_yield_m * area / a).min((hmax - c.thickness).max(0.0));
        c.thickness += add;
        if c.continental {
            self.budget.arc += add * a;
        } else if c.thickness >= hc {
            c.continental = true;
            self.budget.arc += c.thickness * a;
        }
    }

    /// Oceanic cells inside a piece whose neighbours all lie on continental crust of the same plate:
    /// sea floor enclosed at a suture (a diagnostic; they are not filled, which would make crust).
    pub fn enclosed_ocean_cells(&self) -> usize {
        (0..self.plates.len())
            .map(|p| {
                let pl = &self.plates[p];
                (0..self.grid.len())
                    .filter(|&k| {
                        self.inside(pl.psi[k])
                            && pl.crust[k].is_some_and(|c| !c.continental)
                            && self.grid.neighbours[k].iter().all(|&j| {
                                let x = pl.to_world(self.grid.pos[j]);
                                self.plates.iter().enumerate().any(|(q, o)| {
                                    o.plate == pl.plate
                                        && self.psi_at(q, x) < 0.0
                                        && self.crust_at(q, x).is_some_and(|c| c.continental)
                                })
                            })
                    })
                    .count()
            })
            .sum()
    }
}
