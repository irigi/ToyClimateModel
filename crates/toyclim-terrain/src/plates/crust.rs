//! The crust budget of the history beyond collisions (design 5.3, 5.5, 5.5a): belts decay toward each
//! cell's own rest thickness, a share of what they lose is laid down as new margin on the piece's
//! coast, and sea floor that goes under feeds a volcanic arc on the upper piece.
//!
//! Every term is booked in [`super::Budget`]: `eroded` (lost), `returned` (laid down again), `arc`,
//! `turned` (the ocean crust of cells that became continental), `arc_capped` (counted, never added).

use super::edge::angle;
use super::{Plates, V3};
use crate::elevation::NEW_OCEAN_CRUST_THICKNESS;
use serde::{Deserialize, Serialize};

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
    /// Continental volume added by arcs (magma on continental cells, and the magma of an ocean cell
    /// when it turns continental: design 5.5; its ocean crust is booked as `turned`), by hotspots on
    /// continents, and lost by the decay of belts (net of `returned`) \[sr·m\].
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
    /// Crust removed by the decay and laid down again as new margin (design 5.5a) \[sr·m\]; `eroded` is
    /// what is lost, so the decay removed `eroded` + `returned` in all. Information, not a budget term
    /// (the volume stays continental).
    #[serde(default)]
    pub returned: f64,
    /// Arc magma not added \[sr·m\]: its receiver was at h_max, or the piece had no cell near the point
    /// (counted, never added).
    #[serde(default)]
    pub arc_capped: f64,
    /// Sea floor that went under a piece that cut it and so fed an arc \[sr\] (the rest of
    /// `subducted_ocean_area` went under by the renewal alone, with no upper piece).
    #[serde(default)]
    pub arc_area: f64,
    /// All arc magma added \[sr·m\], on continental and on ocean cells (`arc` is what became or was
    /// continental; magma on ocean cells that go under before they turn is lost with them).
    #[serde(default)]
    pub arc_made: f64,
    /// `turned` by what turned the cell: collision crust beyond the belt (5.2), eroded crust laid down
    /// at a margin (5.5a), an arc (5.5) \[sr·m\].
    #[serde(default)]
    pub turned_by: [f64; 3],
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
    /// The world's water \[sr·m\], set at the start from the land fraction and kept (owner's ruling 1
    /// of question 107; `generate::set_water`). 0 for a history not made by the generator.
    #[serde(default)]
    pub ocean_volume_start: f64,
    /// Land fraction of the start moment: on the icosphere, on its map, and the one the sea level
    /// reaches (row 2).
    #[serde(default)]
    pub land_start: [f64; 3],
    /// Continental area made by stretching where a plate opens at its coast \[sr\] (design 5.6,
    /// `Settings::stretch_km`); it is not counted in `new_ocean_area`.
    #[serde(default)]
    pub stretched_area: f64,
    /// Arc magma on sea floor that went under, accreted to the upper piece (`Settings::arc_accretion`)
    /// \[sr·m\]; included in `arc`.
    #[serde(default)]
    pub arc_accreted: f64,
    /// Arc magma on sea floor that went under and was not accreted (sunk) \[sr·m\]; never continental.
    #[serde(default)]
    pub arc_sunk: f64,
    /// Area of ocean cells turned continental, by any cause \[sr\] (with `stretched_area` and the start,
    /// what collisions removed follows from the last moment's continental area).
    #[serde(default)]
    pub turned_area: f64,
    /// Continental area of the start \[sr\] (set with the water, `generate::set_water`).
    #[serde(default)]
    pub continental_area_start: f64,
    /// Crust the hotspots made, on ocean and continents \[sr·m\] (design 5.7; on continents it is
    /// `plume`).
    #[serde(default)]
    pub plume_made: f64,
    /// Hotspot crust not added \[sr·m\]: its cell at h_max, or sea floor as high as continental crust
    /// at h_max.
    #[serde(default)]
    pub plume_capped: f64,
    /// Plume crust on sea floor that went under and sank \[sr·m\] (no share accreted: ruling 7).
    #[serde(default)]
    pub plume_sunk: f64,
    /// Continental crust held until it makes a whole cell (owner's ruling 1 of question 113,
    /// [`super::pending`]): with the cells, the continental volume of row 10.
    #[serde(default)]
    pub pending: Vec<super::pending::Pending>,
}

/// Sea floor that went under and was dropped: (id of the piece it went under, world point, area
/// \[sr\], arc magma on it \[sr·m\]).
pub(super) type Sunk = (u64, V3, f64, f64);

/// What turned an ocean cell continental (an index of [`Budget::turned_by`]).
#[derive(Clone, Copy)]
pub(super) enum Turn {
    Collision = 0,
    Margin = 1,
    Arc = 2,
}

impl Plates {
    /// Book an ocean cell of `area` and thickness `h` that turned continental: its ocean crust (up to
    /// the thickness of new sea floor) as `turned`, arc magma it carried as `arc`.
    pub(super) fn book_turned(&mut self, area: f64, h: f64, why: Turn) {
        let ocean = h.min(NEW_OCEAN_CRUST_THICKNESS);
        self.budget.turned += ocean * area;
        self.budget.turned_by[why as usize] += ocean * area;
        self.budget.arc += (h - ocean) * area;
    }

    /// Sea floor dropped in this step feeds an arc on the piece it went under (5.5); of the arc magma it
    /// carried, `arc_accretion` is accreted to that piece as new margin (owner's ruling 5 of question
    /// 107; booked as `arc` and `arc_accreted`), the rest sinks (`arc_sunk`). The piece: the one it went
    /// under if it still has cells inside, else the one lowest in ψ at the point.
    pub(super) fn sunk_arcs(&mut self, sunk: &[Sunk]) {
        let np = self.plates.len();
        for &(id, x, a, magma) in sunk {
            let q = (0..np)
                .find(|&q| self.plates[q].id == id && self.has_inside(q))
                .or_else(|| {
                    (0..np).filter(|&q| self.has_inside(q)).min_by(|&a, &b| {
                        self.psi_at(a, x)
                            .total_cmp(&self.psi_at(b, x))
                            .then(a.cmp(&b))
                    })
                });
            let Some(q) = q else {
                self.budget.arc_sunk += magma;
                continue;
            };
            self.budget.arc_area += a;
            self.arc(q, x, a);
            let v = self.settings.arc_accretion * magma;
            let left = if v > 0.0 {
                let (y, hm) = (self.plates[q].to_plate(x), self.margin_h());
                self.accrete_to(q, y, v, None, hm, Turn::Arc)
            } else {
                0.0
            };
            self.budget.arc += v - left;
            self.budget.arc_accreted += v - left;
            self.budget.arc_sunk += magma - (v - left);
        }
    }

    /// Stretching where a plate opens at its coast (owner's ruling 5 of question 107, design 5.6):
    /// each cell of `opened` (piece, cell: new crust in this step) that touches continental crust of
    /// its piece becomes continental, `margin_thickness` h_ref thick (its rest), if the continental
    /// cells of the piece within `stretch_km` of the coast (the cells it touches, and those within
    /// that distance of them) can give that volume without any getting thinner than that; each gives
    /// in proportion to what it has above it. Volume is kept; the area is booked as `stretched_area`
    /// and taken off `new_ocean_area`.
    pub(super) fn stretch(&mut self, opened: &[(usize, usize)]) {
        let hm = self.margin_h();
        let w = self.rad(self.settings.stretch_km);
        if hm <= 0.0 || self.settings.stretch_km <= 0.0 {
            return;
        }
        for &(p, k) in opened {
            let pl = &self.plates[p];
            if pl.crust[k].is_none_or(|c| c.continental) {
                continue;
            }
            let land =
                |j: usize| self.inside(pl.psi[j]) && pl.crust[j].is_some_and(|c| c.continental);
            let coast: Vec<usize> = self.grid.neighbours[k]
                .iter()
                .copied()
                .filter(|&j| land(j))
                .collect();
            if coast.is_empty() {
                continue;
            }
            let donors: Vec<(usize, f64)> = (0..self.grid.len())
                .filter(|&j| {
                    land(j)
                        && (coast.contains(&j)
                            || coast
                                .iter()
                                .any(|&q| angle(self.grid.pos[j], self.grid.pos[q]) <= w))
                })
                .filter_map(|j| {
                    let c = pl.crust[j]?;
                    let give = (c.thickness - hm) * self.grid.area[j];
                    (give > 0.0).then_some((j, give))
                })
                .collect();
            let all: f64 = donors.iter().map(|d| d.1).sum();
            let need = hm * self.grid.area[k];
            if all < need {
                continue;
            }
            for &(j, give) in &donors {
                let c = self.plates[p].crust[j].as_mut().expect("donor");
                c.thickness = (c.thickness - give * need / all / self.grid.area[j]).max(hm);
                if c.rest.unwrap_or(self.budget.reference_thickness) > c.thickness {
                    c.rest = Some(c.thickness);
                }
            }
            let c = self.plates[p].crust[k].as_mut().expect("opened");
            c.continental = true;
            c.thickness = hm;
            c.rest = Some(hm);
            self.budget.stretched_area += self.grid.area[k];
            self.budget.new_ocean_area -= self.grid.area[k];
        }
    }

    /// An ocean cell of piece `r` about to turn continental by a collision, a margin or an accreted arc
    /// keeps no ocean crust (owner's ruling 4 of question 107, design 5.5a): its thickness becomes the
    /// arc magma on it (above 7.1 km), booked as `arc`.
    pub(super) fn strip_ocean(&mut self, r: usize, k: usize) {
        let area = self.grid.area[k];
        let c = self.plates[r].crust[k].as_mut().expect("crust");
        let magma = (c.thickness - NEW_OCEAN_CRUST_THICKNESS).max(0.0);
        // plume crust on it (5.7) becomes continental `plume`, the rest of the magma `arc`
        let plume = c.plume.min(magma);
        c.thickness = magma;
        c.plume = 0.0;
        self.budget.arc += (magma - plume) * area;
        self.budget.plume += plume * area;
        self.budget.turned_area += area;
    }

    /// The decay of belts over `dt` (design 5.3): each continental cell thicker than its rest thickness
    /// (its own start, or the thickness it was made at; h_ref when unknown) relaxes toward it,
    /// h ← rest + (h − rest) exp(−dt/τ) (owner's ruling 4 of 2026-12-17). Of what a piece loses, the
    /// share `margin_share` is sediment: it fills the piece's enclosed low cells joined over land to
    /// the cell that lost most, nearest first ([`Plates::fill_basins`], owner's ruling 2 of question 112), and the rest becomes
    /// new margin on its coast nearest to that cell, made `margin_thickness` h_ref thick (design 5.5a);
    /// the rest is booked as `eroded`, what is laid down or held as `returned`.
    pub(super) fn decay_belts(&mut self, dt: f64) {
        let Some(tau) = self.settings.belt_decay_myr else {
            return;
        };
        let (f, href) = ((-dt / tau).exp(), self.budget.reference_thickness);
        // without continents at the start there is no h_ref
        if href <= 0.0 {
            return;
        }
        let inside = -super::INSIDE_EDGES * self.grid.max_edge();
        // per piece: the volume lost and the cell that lost most
        let mut per: Vec<(f64, f64, usize)> = Vec::with_capacity(self.plates.len());
        for pl in &mut self.plates {
            let mut e = (0.0, 0.0, 0);
            for (k, c) in pl.crust.iter_mut().enumerate() {
                if let Some(c) = c.as_mut().filter(|c| c.continental && pl.psi[k] < inside) {
                    let rest = c.rest.unwrap_or(href);
                    if c.thickness > rest {
                        let h = rest + (c.thickness - rest) * f;
                        let v = self.grid.area[k] * (c.thickness - h);
                        e.0 += v;
                        if v > e.1 {
                            (e.1, e.2) = (v, k);
                        }
                        c.thickness = h;
                    }
                }
            }
            per.push(e);
        }
        let (share, hm) = (
            self.settings.margin_share,
            self.settings.margin_thickness * href,
        );
        for (r, (lost, _, k)) in per.into_iter().enumerate() {
            if lost <= 0.0 {
                continue;
            }
            let mut back = 0.0;
            if share > 0.0 {
                // enclosed low cells first (owner's ruling 2 of question 112), then the coast
                let y = self.grid.pos[k];
                let rest = self.fill_basins(r, k, share * lost);
                back = share * lost - self.accrete_to(r, y, rest, None, hm, Turn::Margin);
            }
            self.budget.eroded += lost - back;
            self.budget.returned += back;
        }
    }

    /// Volcanic arc (design 5.5): sea floor of `area` \[sr\] that went under piece `q` at the world point
    /// `x` adds `arc_yield_m` × `area` of magma to one cell of `q`: among its cells with crust inside
    /// within 1.5 d_arc of the point, the one whose ψ is nearest −d_arc (ties, the lower index); if none
    /// lies that near, the nearest such cell within two cells more; if none, the magma is not added and
    /// is counted in `arc_capped`. An ocean cell turns continental when it reaches the
    /// thickness of new margin (`margin_thickness` h_ref, its rest thickness); its magma is then booked
    /// as `arc`, its ocean crust as `turned`. Magma above h_max is counted in `arc_capped`.
    pub(super) fn arc(&mut self, q: usize, x: V3, area: f64) {
        let yield_m = self.settings.arc_yield_m;
        if yield_m <= 0.0 {
            return;
        }
        let d = self.rad(self.settings.arc_distance_km);
        let Some(k) = self.arc_receiver(q, self.plates[q].to_plate(x), d) else {
            self.budget.arc_capped += yield_m * area;
            return;
        };
        let (a, hmax) = (self.grid.area[k], self.settings.max_thickness_m);
        let hc = self.settings.margin_thickness * self.budget.reference_thickness;
        let c = self.plates[q].crust[k]
            .as_mut()
            .expect("arc receiver crust");
        let want = yield_m * area / a;
        let add = want.min((hmax - c.thickness).max(0.0));
        self.budget.arc_capped += (want - add) * a;
        self.budget.arc_made += add * a;
        c.thickness += add;
        let turn = if c.continental {
            self.budget.arc += add * a;
            None
        } else if hc > 0.0 && c.thickness >= hc {
            c.continental = true;
            c.rest = Some(hc);
            // plume crust on it (5.7) becomes continental `plume`
            let plume = std::mem::take(&mut c.plume);
            self.budget.plume += plume * a;
            Some(c.thickness - plume)
        } else {
            None
        };
        if let Some(h) = turn {
            self.book_turned(a, h, Turn::Arc);
            self.budget.turned_area += a;
        }
    }

    /// The receiving cell of an arc on piece `q` for the plate point `y` (see [`Plates::arc`]).
    fn arc_receiver(&self, q: usize, y: V3, d: f64) -> Option<usize> {
        let pl = &self.plates[q];
        let ok = |k: usize| self.inside(pl.psi[k]) && pl.crust[k].is_some();
        // cells within 1.5 d of the point, walked outward from the nearest cell
        let start = self.grid.nearest(y);
        let mut seen = vec![start];
        let mut i = 0;
        while i < seen.len() {
            let k = seen[i];
            i += 1;
            for &j in &self.grid.neighbours[k] {
                if !seen.contains(&j) && angle(self.grid.pos[j], y) <= 1.5 * d {
                    seen.push(j);
                }
            }
        }
        let near = seen
            .iter()
            .copied()
            .filter(|&k| ok(k) && angle(self.grid.pos[k], y) <= 1.5 * d)
            .min_by(|&a, &b| {
                (pl.psi[a] + d)
                    .abs()
                    .total_cmp(&(pl.psi[b] + d).abs())
                    .then(a.cmp(&b))
            });
        near.or_else(|| {
            // nothing that near (the cells of a coarse grid are wider than d_arc): the nearest cell,
            // if it lies within two cells more; else no receiver (the piece moved away)
            let reach = 1.5 * d + 2.0 * self.grid.max_edge();
            (0..self.grid.len())
                .filter(|&k| ok(k) && angle(self.grid.pos[k], y) <= reach)
                .min_by(|&a, &b| {
                    angle(self.grid.pos[a], y)
                        .total_cmp(&angle(self.grid.pos[b], y))
                        .then(a.cmp(&b))
                })
        })
    }
}
