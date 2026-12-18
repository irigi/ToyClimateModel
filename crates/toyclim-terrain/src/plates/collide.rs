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

use super::crust::Turn;
use super::edge::angle;
use super::{PlateCrust, Plates, V3};
use crate::elevation::NEW_OCEAN_CRUST_THICKNESS;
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
    /// Share of the crust removed by the decay that is laid down as new margin on the piece's own
    /// coast; the rest is lost (subducted as sediment). Design 5.5a: Clift et al. (2009, Earth-Sci.
    /// Rev. 97, 80, abstract): rivers export 1.8 km³/a to the oceans and 1.65 km³/a of sediment is
    /// subducted, 1 − 1.65 / 1.8 = 0.083 (owner's ruling of 2026-12-17: about a tenth).
    pub margin_share: f64,
    /// Thickness of new margin and of new arc crust as a share of h_ref: extended crust, 30.5 km
    /// against the global mean 41.1 km (Christensen & Mooney 1995, Table 3): 0.742 (owner's ruling 3).
    pub margin_thickness: f64,
    /// Arc magma per area of sea floor subducted \[m\] (design 5.5, 5.5a): Clift et al. (2009) Table 1,
    /// 32 trenches, 40 225 km: 3.779 million km³/Myr of arc magma, 1.332 million km³/Myr of forearc
    /// eroded, 2.889 million km² subducted per Myr; **net** of forearc erosion (the model has none):
    /// (3.779 − 1.332) / 2.889 = 0.847 km (gross 1.308 km). 0 switches arcs off.
    pub arc_yield_m: f64,
    /// Distance of the arc from the trench \[km\]: Stern & Scholl (2010, Int. Geol. Rev. 52, p. 11) a
    /// mature arc lies 100–200 km from the trench; the middle, 150 km.
    pub arc_distance_km: f64,
    /// Share of the arc magma on sea floor that goes under which is accreted to the upper piece as new
    /// margin; the rest sinks (owner's ruling 5 of question 107). **Source:** Clift et al. (2009),
    /// Earth-Sci. Rev. 97, 80–104, Fig. 6: 88 % of the arc crust in the Taiwan collision reaches the
    /// Asian margin.
    pub arc_accretion: f64,
    /// Width \[km\] of the crust that stretches where a plate opens at its coast (owner's ruling 5 of
    /// question 107, design 5.6): continental cells of the piece within this of the coast give the
    /// volume of a new margin cell (`margin_thickness` h_ref) in the gap, none thinner than that.
    /// Measured from the coast: the cells beside the gap are within any width. *Assumption* (owner's
    /// ruling 1 of question 110): 100 km, the mean of half of Clift et al.'s (2009, p. 88)
    /// continent–ocean transitions (50 km volcanic, 150 km non-volcanic), which are not widths of
    /// stretched crust. Papers that would settle it (not read): Brune et al. 2014,
    /// doi:10.1038/ncomms5014; Péron-Pinvidic et al. 2013, doi:10.1016/j.marpetgeo.2013.02.002.
    /// 0: no stretching.
    pub stretch_km: f64,
    /// Crust the hotspots under ocean crust add together \[km³/a\] (design 5.7). **Source:** Clift et al.
    /// (2009), section 7.1: oceanic plateaus, 1.1 km³/a.
    pub plume_ocean_km3_per_yr: f64,
    /// Crust the hotspots under continental crust add together \[km³/a\]. **Source:** Clift et al.
    /// (2009), abstract and section 7.2: continental flood basalts with their roots, 0.12 km³/a.
    pub plume_continent_km3_per_yr: f64,
}

impl Default for Settings {
    fn default() -> Self {
        Settings {
            radius_km: 6371.0,
            belt_width_km: 150.0,
            max_thickness_m: 72_000.0,
            join_shortening_km: 500.0,
            belt_decay_myr: Some(100.0),
            margin_share: 0.083,
            margin_thickness: 0.742,
            arc_yield_m: 847.0,
            arc_distance_km: 150.0,
            arc_accretion: 0.88,
            stretch_km: 100.0,
            plume_ocean_km3_per_yr: 1.1,
            plume_continent_km3_per_yr: 0.12,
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
    pub(super) fn rad(&self, km: f64) -> f64 {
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
                // the nearest continental cell; a piece with none takes the crust as new margin
                match self.nearest_continental(r, y) {
                    Some(k) => cand = vec![(k, 1.0)],
                    None => break,
                }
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
    /// (inside, [`Plates::takes_margin`]); None if it has none.
    fn nearest_margin(&self, q: usize, x: V3) -> Option<f64> {
        let (h, pl) = (self.budget.reference_thickness, &self.plates[q]);
        let y = pl.to_plate(x);
        (0..self.grid.len())
            .filter(|&k| {
                self.inside(pl.psi[k]) && pl.crust[k].is_some_and(|c| self.takes_margin(&c, h))
            })
            .map(|k| angle(self.grid.pos[k], y))
            .min_by(f64::total_cmp)
    }

    /// Turn ocean cells of piece `r`, nearest to the plate point `y` first, into continent of h_ref until
    /// `v` \[sr·m\] is used (design 5.2); returns what is left. Cells made as new margin or arc that it
    /// reaches are filled to h_ref as well: left at 0.742 h_ref inside the overflow around them, they
    /// were pits 1.6 km deep (PR F1). (Making the overflow itself 0.742 h_ref thick gave so many cells
    /// of one height that row 2 failed on seed 301.)
    fn accrete(&mut self, r: usize, y: V3, v: f64, now: Option<f64>) -> f64 {
        let h = self.budget.reference_thickness;
        self.accrete_to(r, y, v, now, h, Turn::Collision)
    }

    /// Thickness of new margin \[m\]: `margin_thickness` × h_ref.
    pub(super) fn margin_h(&self) -> f64 {
        self.settings.margin_thickness * self.budget.reference_thickness
    }

    /// Whether the crust `c` can take new margin made `h` thick: ocean crust at most h / 2 thick (so
    /// that every cell turned takes at least h / 2 of the volume; a cell about as thick as h would turn
    /// and take nothing); a cell made as new margin or arc reached by a thicker margin (a collision's
    /// overflow at h_ref); or an **unfinished** margin or arc cell, continental and more than 1 m below
    /// its own rest thickness (the last cell of an earlier margin takes only what is left; filled
    /// first, so thin cells do not pile up as pits: PR E2's worlds, and the owner's prototype
    /// `5913b33`, where they had moved to 20–30 km).
    pub(super) fn takes_margin(&self, c: &PlateCrust, h: f64) -> bool {
        if c.continental {
            // a cell with no rest of its own (an old save) rests at h_ref
            let rest = c.rest.unwrap_or(self.budget.reference_thickness);
            c.thickness < rest - 1.0 || (self.made_as_margin(c) && c.thickness < h - 1.0)
        } else {
            c.thickness <= 0.5 * h
        }
    }

    /// Whether `c` was made as new margin or arc: its rest is the margin's thickness (5.5a).
    fn made_as_margin(&self, c: &PlateCrust) -> bool {
        c.rest
            .is_some_and(|rest| (rest - self.margin_h()).abs() < 1.0)
    }

    /// Turn ocean cells of piece `r` (see [`Plates::takes_margin`]) into continent `h` thick (their rest
    /// thickness), and fill unfinished margin to its own rest thickness, until `v` \[sr·m\] is used;
    /// returns what is left. Cells nearest to the plate point `y` first. A cell turned keeps no ocean
    /// crust (owner's ruling 4 of question 107, design 5.5a): only the arc magma on it stays
    /// ([`Plates::strip_ocean`]), and the deposit fills it. The last cell may stay thinner than its
    /// rest (unfinished); an ocean cell whose neighbours all lie on continental crust (of any piece) is
    /// turned only if `v` fills it (else it would be a pit), unless no other cell takes what is left.
    /// `why` is the cause, for the record.
    pub(super) fn accrete_to(
        &mut self,
        r: usize,
        y: V3,
        mut v: f64,
        now: Option<f64>,
        h: f64,
        _why: Turn,
    ) -> f64 {
        let mut sea = self.margin_order(r, y, h);
        sea.sort_unstable_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
        let mut skipped = None;
        for (_, k) in sea {
            if v <= 0.0 {
                return 0.0;
            }
            let area = self.grid.area[k];
            let before = self.plates[r].crust[k].expect("crust");
            // made as margin or arc, reached by a thicker margin: raised to it, its rest with it
            let raise =
                before.continental && self.made_as_margin(&before) && h > self.margin_h() + 1.0;
            let (start, full) = if before.continental {
                let full = if raise { h } else { before.rest.unwrap_or(h) };
                (before.thickness, full)
            } else {
                ((before.thickness - NEW_OCEAN_CRUST_THICKNESS).max(0.0), h)
            };
            if !before.continental && v < (full - start) * area && self.enclosed(r, k) {
                skipped = skipped.or(Some(k));
                continue;
            }
            if !before.continental {
                self.strip_ocean(r, k);
            }
            let c = self.plates[r].crust[k].as_mut().expect("crust");
            if !before.continental || raise {
                c.continental = true;
                c.rest = Some(h);
            }
            let add = v.min((full - c.thickness).max(0.0) * area);
            // a cell filled outside a belt keeps the time of its last mountain building
            if now.is_some() {
                c.belt = now;
            }
            c.thickness += add / area;
            v -= add;
        }
        // what no open cell took goes to the nearest enclosed cell skipped (a pit is better than crust
        // past h_max, `deposit`'s last resort)
        if let (Some(k), true) = (skipped, v > 0.0) {
            self.strip_ocean(r, k);
            let area = self.grid.area[k];
            let c = self.plates[r].crust[k].as_mut().expect("crust");
            (c.continental, c.rest) = (true, Some(h));
            if now.is_some() {
                c.belt = now;
            }
            let add = v.min((h - c.thickness).max(0.0) * area);
            c.thickness += add / area;
            v -= add;
        }
        v
    }

    /// The cells of piece `r` that take margin `h` thick ([`Plates::takes_margin`]), by distance from
    /// the plate point `y`; an **unfinished** cell (continental, below its rest) reached from the
    /// nearest ocean cell that takes margin by a walk over cells of the piece that are sea floor, new
    /// margin or unfinished (not older continent), all within the reach of a deposit (4 belt widths, as in `deposit`) of `y`, counts as
    /// nearer by that reach. So a deposit finishes the cell begun on its own coast before it turns a new one (nearest
    /// first alone let every deposit smaller than a cell begin its own: 140–230 unfinished cells per
    /// world at 500 Myr), and never one across land (review of PR 2: deposits sent across a continent).
    fn margin_order(&self, r: usize, y: V3, h: f64) -> Vec<(f64, usize)> {
        let pl = &self.plates[r];
        let href = self.budget.reference_thickness;
        let inside = |k: usize| pl.crust[k].filter(|_| self.inside(pl.psi[k]));
        let unfinished =
            |c: &PlateCrust| c.continental && c.thickness < c.rest.unwrap_or(href) - 1.0;
        let mut sea: Vec<(f64, usize)> = (0..self.grid.len())
            .filter(|&k| inside(k).is_some_and(|c| self.takes_margin(&c, h)))
            .map(|k| (angle(self.grid.pos[k], y), k))
            .collect();
        let reach = 4.0 * self.rad(self.settings.belt_width_km);
        let first = sea
            .iter()
            .filter(|&&(_, k)| inside(k).is_some_and(|c| !c.continental))
            .min_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)))
            .map(|&(_, k)| k);
        if let Some(k0) = first {
            // walk from k0 over sea floor, new margin and unfinished cells, at most `reach` from `y`
            let mut seen = vec![false; self.grid.len()];
            let mut todo = vec![k0];
            seen[k0] = true;
            while let Some(k) = todo.pop() {
                for &j in &self.grid.neighbours[k] {
                    if seen[j] || angle(self.grid.pos[j], y) > reach {
                        continue;
                    }
                    seen[j] = true;
                    let shelf =
                        |c: &PlateCrust| !c.continental || unfinished(c) || self.made_as_margin(c);
                    if inside(j).is_some_and(|c| shelf(&c)) {
                        todo.push(j);
                    }
                }
            }
            for e in &mut sea {
                if seen[e.1] && inside(e.1).is_some_and(|c| unfinished(&c)) {
                    e.0 -= reach;
                }
            }
        }
        sea
    }

    /// Whether every neighbour of cell `k` of piece `r` lies, in the world, on continental crust of
    /// some piece (this one, a plate-mate or the colliding plate).
    fn enclosed(&self, r: usize, k: usize) -> bool {
        let pl = &self.plates[r];
        self.grid.neighbours[k].iter().all(|&j| {
            let x = pl.to_world(self.grid.pos[j]);
            (0..self.plates.len()).any(|q| {
                self.psi_at(q, x) < 0.0 && self.crust_at(q, x).is_some_and(|c| c.continental)
            })
        })
    }

    /// The nearest continental cell of piece `r` to the plate point `y`, if it has one.
    fn nearest_continental(&self, r: usize, y: V3) -> Option<usize> {
        let pl = &self.plates[r];
        (0..self.grid.len())
            .filter(|&k| self.inside(pl.psi[k]) && pl.crust[k].is_some_and(|c| c.continental))
            .min_by(|&a, &b| {
                angle(self.grid.pos[a], y)
                    .total_cmp(&angle(self.grid.pos[b], y))
                    .then(a.cmp(&b))
            })
    }

    /// As [`Plates::nearest_continental`]; if `r` has no continental cell, its nearest inside cell is
    /// turned continental, keeping only the arc magma on it ([`Plates::strip_ocean`]; owner's ruling 4
    /// of question 107): the last resort of [`Plates::deposit`], when no cell takes margin.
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
        self.strip_ocean(r, k);
        let c = self.plates[r].crust[k].as_mut().expect("crust");
        c.continental = true;
        c.rest = Some(self.budget.reference_thickness);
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
