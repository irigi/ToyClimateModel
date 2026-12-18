//! Crust held until it makes whole cells (owner's ruling 1 of question 113, design 5.5a), and sediment
//! that fills enclosed low cells (owner's ruling 2 of question 112).
//!
//! A cell is sea floor or continental, never in between: [`Plates::accrete_to`] turns a cell only
//! when the volume for its full rest thickness is there. What is too little is held on the piece
//! (a [`Pending`] entry, a row of the budget) at a coast cell: the one reached first over the sea
//! from the cell it was short for. Held crust is pooled per plate and per continuous coast (owner's
//! ruling 1 of 2026-12-18, "#89 merged"): the entries on one coastline of the piece (sea-floor cells
//! next to its land, joined to each other; [`Plates::coastline`]) form one pool, and when it holds
//! enough for a whole cell, the cell is made, `margin_thickness` h_ref thick, at the coast cell
//! nearest to the one that received the most since the last cell. That sediment moves along a coast
//! so is an *assumption* (no published distance; the rule has no distance). The plate of the ruling
//! is a piece here (each piece has its own cells; recorded for the owner). Once a step, entries whose
//! coast is gone move to the nearest coast over the sea ([`Plates::settle_pending`]). Half-made cells
//! came from `accrete_to` and from `deposit`'s last resort (which holds too); arcs and stretching
//! make whole cells.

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
    /// Left over when its pool's last cell was made: in the pool, but not counted as received.
    #[serde(default)]
    pub carried: bool,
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

    /// Whether cell `k` of piece `r` is a coast cell: inside, sea floor (any thickness), next to a
    /// continental cell of the piece.
    fn is_coast(&self, r: usize, k: usize) -> bool {
        let pl = &self.plates[r];
        let land = |k: usize| self.inside(pl.psi[k]) && pl.crust[k].is_some_and(|c| c.continental);
        self.inside(pl.psi[k])
            && pl.crust[k].is_some_and(|c| !c.continental)
            && self.grid.neighbours[k].iter().any(|&j| land(j))
    }

    /// The coastline of piece `r` through the coast cells `seeds`: the coast cells joined to them.
    pub(super) fn coastline(&self, r: usize, seeds: &[usize]) -> Vec<bool> {
        let mut on = vec![false; self.grid.len()];
        let mut todo: Vec<usize> = seeds
            .iter()
            .copied()
            .filter(|&k| self.is_coast(r, k))
            .collect();
        for &k in &todo {
            on[k] = true;
        }
        while let Some(k) = todo.pop() {
            for &j in &self.grid.neighbours[k] {
                if !on[j] && self.is_coast(r, j) {
                    on[j] = true;
                    todo.push(j);
                }
            }
        }
        on
    }

    /// The coast cell of piece `r` reached first from cell `k0` over its sea and over cells outside it,
    /// never over its land (`k0` itself if it is one); None if the piece has no coast so reached.
    pub(super) fn coast_by_sea(&self, r: usize, k0: usize) -> Option<usize> {
        self.coast_from(r, k0, false, &|_| true)
    }

    /// As [`Plates::coast_by_sea`], to a coast cell where `fit` holds, and over its land too when
    /// `over_land`.
    fn coast_from(
        &self,
        r: usize,
        k0: usize,
        over_land: bool,
        fit: &dyn Fn(usize) -> bool,
    ) -> Option<usize> {
        let pl = &self.plates[r];
        let land = |k: usize| {
            !over_land && self.inside(pl.psi[k]) && pl.crust[k].is_some_and(|c| c.continental)
        };
        let mut seen = vec![false; self.grid.len()];
        let mut todo = std::collections::VecDeque::from([k0]);
        seen[k0] = true;
        while let Some(k) = todo.pop_front() {
            if self.is_coast(r, k) && fit(k) {
                return Some(k);
            }
            for &j in &self.grid.neighbours[k] {
                if !seen[j] && !land(j) {
                    seen[j] = true;
                    todo.push_back(j);
                }
            }
        }
        None
    }

    /// The coast cells of piece `r` on a coastline with a cell that takes margin `margin_h` thick
    /// (where a pool can make its cell).
    fn usable_coast(&self, r: usize) -> Vec<bool> {
        let (pl, hm) = (&self.plates[r], self.margin_h());
        let mut usable = vec![false; self.grid.len()];
        let mut done = vec![false; self.grid.len()];
        for k in 0..self.grid.len() {
            if done[k] || !self.is_coast(r, k) {
                continue;
            }
            let on = self.coastline(r, &[k]);
            let line: Vec<usize> = (0..self.grid.len()).filter(|&j| on[j]).collect();
            let takes = line
                .iter()
                .any(|&j| pl.crust[j].is_some_and(|c| self.takes_margin(&c, hm)));
            for j in line {
                (done[j], usable[j]) = (true, takes);
            }
        }
        usable
    }

    /// Once a step: an entry whose cell is no longer a coast cell of its piece (its coast went under,
    /// collided, was cut off or was built on), or whose coastline has no cell that takes margin (sea
    /// floor thicker than h / 2, as a plume's: no cell can be made there), moves to the coast cell
    /// of a coastline with one reached first over the sea ([`Plates::coast_by_sea`]; an *assumption*
    /// beyond the owner's ruling: the crust stays on its plate, and its own coast no longer exists or
    /// cannot be built on), or, when none is so reached (a pocket of sea floor closed by land), over
    /// the piece's land (an *assumption*: rivers carry it out); then every coast that holds a whole
    /// cell makes it ([`Plates::pool_coast`]). A piece with no such coast keeps what it holds.
    pub(super) fn settle_pending(&mut self) {
        let mut coasts: Vec<(usize, usize)> = Vec::new();
        let mut usable: Vec<Option<Vec<bool>>> = vec![None; self.plates.len()];
        for i in 0..self.budget.pending.len() {
            let e = self.budget.pending[i];
            let Some(p) = self.plates.iter().position(|pl| pl.id == e.piece) else {
                continue;
            };
            let n = self.grid.nearest(e.at);
            let fit = usable[p].get_or_insert_with(|| self.usable_coast(p));
            let fit = |k: usize| fit[k];
            let Some(c) = self
                .coast_from(p, n, false, &fit)
                .or_else(|| self.coast_from(p, n, true, &fit))
            else {
                continue;
            };
            self.budget.pending[i].at = self.grid.pos[c];
            coasts.push((p, c));
        }
        coasts.sort_unstable();
        coasts.dedup();
        for (p, c) in coasts {
            if self.is_coast(p, c) {
                self.pool_coast(p, c, None);
            }
        }
    }

    /// Make whole cells, `margin_thickness` h_ref thick, out of the pool of the coastline of the coast
    /// cell `c0` of piece `r` while it holds enough (see the module): the entries whose cell is on
    /// that coastline; the cell made is the one of the coastline that takes margin nearest to the
    /// coast cell that received the most since the last cell (the sum of the entries there, what was
    /// left over not counted); what is left is held, as carried over, at a coast cell next to it.
    pub(super) fn pool_coast(&mut self, r: usize, c0: usize, now: Option<f64>) {
        let (id, hm) = (self.plates[r].id, self.margin_h());
        let mut seeds = vec![c0];
        loop {
            let on = self.coastline(r, &seeds);
            let pool: Vec<usize> = (0..self.budget.pending.len())
                .filter(|&i| {
                    let e = &self.budget.pending[i];
                    e.piece == id && on[self.grid.nearest(e.at)]
                })
                .collect();
            if pool.is_empty() {
                return;
            }
            let total: f64 = pool.iter().map(|&i| self.budget.pending[i].volume).sum();
            let fresh = pool.iter().any(|&i| !self.budget.pending[i].carried);
            let mut got: Vec<(usize, f64)> = Vec::new();
            for &i in &pool {
                let e = &self.budget.pending[i];
                if fresh && e.carried {
                    continue;
                }
                let n = self.grid.nearest(e.at);
                match got.iter_mut().find(|g| g.0 == n) {
                    Some(g) => g.1 += e.volume,
                    None => got.push((n, e.volume)),
                }
            }
            let place = got
                .iter()
                .max_by(|a, b| a.1.total_cmp(&b.1).then(b.0.cmp(&a.0)))
                .map(|g| self.grid.pos[g.0])
                .expect("an entry");
            let pl = &self.plates[r];
            let nearest = |cells: &mut dyn Iterator<Item = usize>| {
                cells.min_by(|&a, &b| {
                    angle(self.grid.pos[a], place)
                        .total_cmp(&angle(self.grid.pos[b], place))
                        .then(a.cmp(&b))
                })
            };
            let takes = |k: usize| pl.crust[k].is_some_and(|c| self.takes_margin(&c, hm));
            let Some(k) = nearest(&mut (0..self.grid.len()).filter(|&k| on[k] && takes(k))) else {
                return;
            };
            if total < self.cell_need(r, k, hm) {
                return;
            }
            let mut i = 0;
            self.budget.pending.retain(|_| {
                i += 1;
                !pool.contains(&(i - 1))
            });
            let left = total - self.make_cell(r, k, hm, now);
            // the coast now runs round the new cell
            seeds = self.grid.neighbours[k]
                .iter()
                .copied()
                .filter(|&j| self.is_coast(r, j))
                .collect();
            if left > 0.0 {
                let at = self.grid.pos[seeds.first().copied().unwrap_or(k)];
                self.budget.pending.push(Pending {
                    piece: id,
                    at,
                    volume: left,
                    carried: true,
                });
            }
            if seeds.is_empty() {
                return;
            }
        }
    }

    /// On piece `r` where no coast is reached over the sea from cell `k` (no land of its own there, as
    /// an oceanic plate over a trench): the entries held in the sea so reached from `k` are one pool;
    /// when it holds a whole cell, the cell is made at `k`, `h` thick (an *assumption*: the first cell
    /// of new land where the deposit fell short), and what is left is held there, as carried over,
    /// for the coast it now has ([`Plates::settle_pending`]).
    pub(super) fn pool_open_sea(&mut self, r: usize, k: usize, h: f64, now: Option<f64>) {
        let (pl, id) = (&self.plates[r], self.plates[r].id);
        let land = |j: usize| self.inside(pl.psi[j]) && pl.crust[j].is_some_and(|c| c.continental);
        let mut seen = vec![false; self.grid.len()];
        let mut todo = vec![k];
        seen[k] = true;
        while let Some(i) = todo.pop() {
            for &j in &self.grid.neighbours[i] {
                if !seen[j] && !land(j) {
                    seen[j] = true;
                    todo.push(j);
                }
            }
        }
        let pool = |e: &Pending| e.piece == id && seen[self.grid.nearest(e.at)];
        let total: f64 = self
            .budget
            .pending
            .iter()
            .filter(|e| pool(e))
            .map(|e| e.volume)
            .sum();
        if total < self.cell_need(r, k, h) {
            return;
        }
        let mut kept = std::mem::take(&mut self.budget.pending);
        kept.retain(|e| !pool(e));
        self.budget.pending = kept;
        let left = total - self.make_cell(r, k, h, now);
        if left > 0.0 {
            self.budget.pending.push(Pending {
                piece: id,
                at: self.grid.pos[k],
                volume: left,
                carried: true,
            });
        }
    }

    /// Hold `v` on piece `r` at the plate point `y` (received there).
    pub(super) fn hold_pending(&mut self, r: usize, y: V3, v: f64) {
        let piece = self.plates[r].id;
        self.budget.pending.push(Pending {
            piece,
            at: y,
            volume: v,
            carried: false,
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
