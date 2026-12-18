//! Crust held until it makes whole cells (owner's ruling 1 of question 113, design 5.5a), and sediment
//! that fills enclosed low cells (owner's ruling 2 of question 112).
//!
//! A cell is sea floor or continental, never in between: [`Plates::accrete_to`] turns a cell only
//! when the volume for its full rest thickness is there. What is too little for the next cell is held
//! on the piece at the coast cell it was short for (a [`Pending`], a row of the budget). The next
//! deposit on the piece takes what is held on its coast: entries reached from its first cell by a
//! walk over sea floor and new margin within the reach of a deposit (4 belt widths, as in
//! `deposit`), never across older continent, whatever thickness they were held for (so collision
//! crust and sediment held on one coast make cells together). Half-made cells came from
//! `accrete_to` and from `deposit`'s last resort (now held, too); arcs turn a cell when its magma
//! reaches the margin thickness and stretching makes whole cells, so they need no such rule.

use super::edge::angle;
use super::{PlateCrust, Plates, V3};
use serde::{Deserialize, Serialize};

/// Continental crust held on a piece until it can make a whole cell.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct Pending {
    /// Number of the piece ([`super::EdgePlate::id`]).
    pub piece: u64,
    /// The coast cell it is held for, in the piece's frame.
    pub at: V3,
    /// Volume \[sr·m\].
    pub volume: f64,
}

impl Plates {
    /// Volume held in [`Pending`] entries \[sr·m\]: with the cells, the continental volume of row 10.
    pub fn pending_volume(&self) -> f64 {
        self.budget.pending.iter().map(|p| p.volume).sum()
    }

    /// Continental cells inside their piece more than 1 m thinner than their rest (h_ref if none):
    /// half-made cells, which may not exist (owner's ruling 1 of question 113).
    pub fn half_made_cells(&self) -> usize {
        let href = self.budget.reference_thickness;
        let mut n = 0;
        for pl in &self.plates {
            for (k, c) in pl.crust.iter().enumerate() {
                if c.is_some_and(|c| {
                    c.continental
                        && self.inside(pl.psi[k])
                        && c.thickness < c.rest.unwrap_or(href) - 1.0
                }) {
                    n += 1;
                }
            }
        }
        n
    }

    /// Take what piece `r` holds on the coast of its cell `k0` off the list (see the module); returns
    /// the volume.
    pub(super) fn take_pending(&mut self, r: usize, k0: usize) -> f64 {
        let pl = &self.plates[r];
        let (id, reach, y) = (
            pl.id,
            4.0 * self.rad(self.settings.belt_width_km),
            self.grid.pos[k0],
        );
        if !self.budget.pending.iter().any(|p| p.piece == id) {
            return 0.0;
        }
        let shelf = |k: usize| {
            self.inside(pl.psi[k])
                && pl.crust[k].is_some_and(|c| !c.continental || self.made_as_margin(&c))
        };
        let mut seen = vec![false; self.grid.len()];
        let mut todo = vec![k0];
        seen[k0] = true;
        while let Some(k) = todo.pop() {
            for &j in &self.grid.neighbours[k] {
                if !seen[j] && angle(self.grid.pos[j], y) <= reach && shelf(j) {
                    seen[j] = true;
                    todo.push(j);
                }
            }
        }
        let near: Vec<bool> = self
            .budget
            .pending
            .iter()
            .map(|p| p.piece == id && seen[self.grid.nearest(p.at)])
            .collect();
        let mut v = 0.0;
        let mut i = 0;
        self.budget.pending.retain(|p| {
            i += 1;
            if near[i - 1] {
                v += p.volume;
            }
            !near[i - 1]
        });
        v
    }

    /// Hold `v` on piece `r` at the plate point `y`.
    pub(super) fn hold_pending(&mut self, r: usize, y: V3, v: f64) {
        let piece = self.plates[r].id;
        self.budget.pending.push(Pending {
            piece,
            at: y,
            volume: v,
        });
    }

    /// Before the pieces not marked in `keep` are deleted: what they hold goes to the kept piece
    /// lowest in ψ at its world point (the one over it), in that piece's frame.
    pub(super) fn rehome_pending(&mut self, keep: &[bool]) {
        let mut moved = std::mem::take(&mut self.budget.pending);
        for e in &mut moved {
            let Some(p) = self.plates.iter().position(|pl| pl.id == e.piece) else {
                continue;
            };
            if keep[p] {
                continue;
            }
            let x = self.plates[p].to_world(e.at);
            let q = (0..self.plates.len())
                .filter(|&q| keep[q])
                .min_by(|&a, &b| {
                    self.psi_at(a, x)
                        .total_cmp(&self.psi_at(b, x))
                        .then(a.cmp(&b))
                })
                .expect("a piece is kept");
            (e.piece, e.at) = (self.plates[q].id, self.plates[q].to_plate(x));
        }
        self.budget.pending = moved;
    }

    /// Sediment of piece `r` \[sr·m\] fills its enclosed low cells first (owner's ruling 2 of question
    /// 112: as basins inside continents do), those joined over its continental cells to the cell `k0`
    /// that lost most (never across the sea), nearest to it first; returns what is left. An enclosed low
    /// cell: continental and inside, and every neighbour continental in the world (on this piece or on
    /// the piece over it, as the acceptance's pit check sees it) and thicker; it is filled up to the
    /// lowest of its neighbours' thickness and rest (where they will stand once their belts decay),
    /// and that becomes its rest, so the decay does not take the fill away again (sediment turned
    /// crust; an assumption).
    pub(super) fn fill_basins(&mut self, r: usize, k0: usize, mut v: f64) -> f64 {
        let (pl, href) = (&self.plates[r], self.budget.reference_thickness);
        let y = self.grid.pos[k0];
        let ours = |k: usize| self.inside(pl.psi[k]) && pl.crust[k].is_some_and(|c| c.continental);
        // the land joined to k0
        let mut joined = vec![false; self.grid.len()];
        let mut todo = vec![k0];
        joined[k0] = true;
        while let Some(k) = todo.pop() {
            for &j in &self.grid.neighbours[k] {
                if !joined[j] && ours(j) {
                    joined[j] = true;
                    todo.push(j);
                }
            }
        }
        let level = |c: &PlateCrust| c.thickness.min(c.rest.unwrap_or(href));
        // a neighbour's level: on this piece, or on the piece lowest in ψ at its world point
        let land = |j: usize| -> Option<f64> {
            if self.inside(pl.psi[j]) {
                return pl.crust[j].filter(|c| c.continental).map(|c| level(&c));
            }
            let x = pl.to_world(self.grid.pos[j]);
            let q = (0..self.plates.len()).min_by(|&a, &b| {
                self.psi_at(a, x)
                    .total_cmp(&self.psi_at(b, x))
                    .then(a.cmp(&b))
            })?;
            let c = self.crust_at(q, x).filter(|c| c.continental)?;
            (self.psi_at(q, x) < 0.0).then(|| level(&c))
        };
        let mut low: Vec<(f64, usize, f64)> = (0..self.grid.len())
            .filter(|&k| joined[k])
            .filter_map(|k| {
                let h = pl.crust[k].filter(|c| c.continental && self.inside(pl.psi[k]))?;
                let mut to = f64::MAX;
                for &j in &self.grid.neighbours[k] {
                    to = to.min(land(j)?);
                }
                (to > h.thickness + 1.0).then(|| (angle(self.grid.pos[k], y), k, to))
            })
            .collect();
        low.sort_unstable_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
        for (_, k, to) in low {
            if v <= 0.0 {
                break;
            }
            let area = self.grid.area[k];
            let c = self.plates[r].crust[k].as_mut().expect("crust");
            let add = v.min((to - c.thickness) * area);
            c.thickness += add / area;
            c.rest = Some(c.thickness);
            v -= add;
        }
        v
    }
}
