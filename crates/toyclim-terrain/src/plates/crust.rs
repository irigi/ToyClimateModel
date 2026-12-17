//! The crust budget of the history beyond collisions (design 5.3, 5.5, 5.5a): belts decay toward each
//! cell's own rest thickness, a share of what they lose is laid down as new margin on the piece's
//! coast, and sea floor that goes under feeds a volcanic arc on the upper piece.
//!
//! Every term is booked in [`super::Budget`]: `eroded` (lost), `returned` (laid down again), `arc`,
//! `turned` (the ocean crust of cells that became continental), `arc_capped` (counted, never added).

use super::edge::angle;
use super::{Plates, V3};
use crate::elevation::NEW_OCEAN_CRUST_THICKNESS;
use crate::grid::dot;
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
    /// Area made by stretching \[sr\] (see `Settings::stretch_km`).
    #[serde(default)]
    pub stretched_area: f64,
}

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

    /// The decay of belts over `dt` (design 5.3): each continental cell thicker than its rest thickness
    /// (its own start, or the thickness it was made at; h_ref when unknown) relaxes toward it,
    /// h ← rest + (h − rest) exp(−dt/τ) (owner's ruling 4 of 2026-12-17). Of what a piece loses, the
    /// share `margin_share` becomes new margin on its coast nearest to the cell that lost most, made
    /// `margin_thickness` h_ref thick (design 5.5a); the rest is booked as `eroded`, what is laid down
    /// as `returned`.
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
                let y = self.grid.pos[k];
                back = share * lost - self.accrete_to(r, y, share * lost, None, hm, Turn::Margin);
            }
            self.budget.eroded += lost - back;
            self.budget.returned += back;
        }
    }

    /// Stretching of continental margins where a plate opens (see `Settings::stretch_km`): `opened`
    /// are the (piece, cell) pairs that got new crust in this step.
    pub(super) fn stretch(&mut self, opened: &[(usize, usize)]) {
        let w = self.rad(self.settings.stretch_km);
        let hm = self.margin_h();
        if hm <= 0.0 {
            return;
        }
        for &(p, k) in opened {
            let pl = &self.plates[p];
            if pl.crust[k].is_none_or(|c| c.continental) {
                continue;
            }
            let y = self.grid.pos[k];
            let touches = self.grid.neighbours[k]
                .iter()
                .any(|&j| pl.crust[j].is_some_and(|c| c.continental) && self.inside(pl.psi[j]));
            if !touches {
                continue;
            }
            let donors: Vec<(usize, f64)> = (0..self.grid.len())
                .filter(|&j| dot(self.grid.pos[j], y) >= w.cos() && self.inside(pl.psi[j]))
                .filter_map(|j| {
                    let c = pl.crust[j].filter(|c| c.continental)?;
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
                c.thickness -= give * need / all / self.grid.area[j];
                c.rest = Some(
                    c.rest
                        .unwrap_or(self.budget.reference_thickness)
                        .min(c.thickness),
                );
            }
            let c = self.plates[p].crust[k].as_mut().expect("opened");
            c.continental = true;
            c.thickness = hm;
            c.rest = Some(hm);
            self.budget.stretched_area += self.grid.area[k];
            self.budget.new_ocean_area -= self.grid.area[k];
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
            Some(c.thickness)
        } else {
            None
        };
        if let Some(h) = turn {
            self.book_turned(a, h, Turn::Arc);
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
