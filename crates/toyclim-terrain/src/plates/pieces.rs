//! Pieces and plates (design 5.1) and the crust budget (design section 7).
//!
//! A **piece** is what [`EdgePlate`] holds: a rigid region with its own grid, edge and crust. A
//! **plate** is the group of pieces with the same [`EdgePlate::plate`] number and one motion.
//!
//! - *Joining* gives two plates one motion ([`Plates::join`]). No crust is resampled; the common edge
//!   of their pieces then stays at rest and is the recorded suture.
//! - *Splitting* is either cutting a piece in two along a path ([`Plates::cut`]) or letting pieces of a
//!   plate part along their suture ([`Plates::separate`]).
//! - A piece with no cell inside is deleted; numbers are never reused.
//! - Past [`MAX_PIECES`] pieces, the smallest oceanic piece is merged into its plate-mate by
//!   nearest-cell copying, the only resampling; it is counted and its volume change booked.

use super::{EdgePlate, PlateCrust, Plates, V3};
use crate::elevation::NEW_OCEAN_CRUST_THICKNESS;
use crate::grid::normalize;

/// Most pieces before the smallest oceanic piece is merged into its plate-mate \[choice, design 5.1\].
pub const MAX_PIECES: usize = 24;

/// A cut leaves no cell between the halves: |g| is raised to this many longest edges (design 5.6).
const CUT_SHIFT_EDGES: f64 = 2e-3;

impl Plates {
    /// Continental crust volume \[sr·m\]: area × thickness of the continental cells inside their
    /// piece, summed in piece and cell order on one thread (design section 7).
    pub fn continental_volume(&self) -> f64 {
        let mut v = 0.0;
        for pl in &self.plates {
            for (k, c) in pl.crust.iter().enumerate() {
                if let Some(c) = c {
                    if c.continental && self.inside(pl.psi[k]) {
                        v += self.grid.area[k] * c.thickness;
                    }
                }
            }
        }
        v
    }

    /// The continental volume the budget expects: start + arc + plume + oceanic crust turned
    /// continental − eroded + resampling (design section 7, row 10). Collisions move crust between
    /// pieces and are not a term.
    pub fn continental_expected(&self) -> f64 {
        let b = &self.budget;
        b.continental_start + b.arc + b.plume + b.turned - b.eroded + b.resampled
    }

    /// Relative error of the crust budget: (volume of the cells and held − expected) / starting volume (or / 1 sr·m when
    /// there was no continental crust at the start).
    pub fn budget_error(&self) -> f64 {
        let v = self.continental_volume() + self.pending_volume();
        (v - self.continental_expected()) / self.budget.continental_start.max(1.0)
    }

    /// Area \[sr\] of the cells inside piece `p`.
    pub fn piece_area(&self, p: usize) -> f64 {
        let pl = &self.plates[p];
        (0..self.grid.len())
            .filter(|&k| self.inside(pl.psi[k]))
            .map(|k| self.grid.area[k])
            .sum()
    }

    /// Indices of the pieces of plate `plate`.
    pub fn pieces_of(&self, plate: u64) -> Vec<usize> {
        (0..self.plates.len())
            .filter(|&p| self.plates[p].plate == plate)
            .collect()
    }

    /// Set the motion of every piece of `plate`: Euler pole (normalised once) and angular speed
    /// \[rad/Myr\]. All pieces get bitwise the same values.
    pub fn set_motion(&mut self, plate: u64, pole: V3, omega: f64) {
        let pole = normalize(pole);
        for pl in self.plates.iter_mut().filter(|pl| pl.plate == plate) {
            pl.pole = pole;
            pl.omega = omega;
        }
    }

    /// Angular velocity vector \[rad/Myr\] of `plate`.
    pub fn spin(&self, plate: u64) -> V3 {
        let pl = self
            .plates
            .iter()
            .find(|pl| pl.plate == plate)
            .expect("plate");
        pl.pole.map(|c| c * pl.omega)
    }

    /// The area-weighted mean of the angular velocities of plates `a` and `b` (design 5.2), as a
    /// pole and a speed.
    pub fn joined_motion(&self, a: u64, b: u64) -> (V3, f64) {
        let area = |plate: u64| -> f64 {
            self.pieces_of(plate)
                .iter()
                .map(|&p| self.piece_area(p))
                .sum()
        };
        let (wa, wb) = (area(a), area(b));
        let (sa, sb) = (self.spin(a), self.spin(b));
        let w = [0, 1, 2].map(|i| (wa * sa[i] + wb * sb[i]) / (wa + wb));
        let l = (w[0] * w[0] + w[1] * w[1] + w[2] * w[2]).sqrt();
        if l > 0.0 {
            (w.map(|c| c / l), l)
        } else {
            ([0.0, 0.0, 1.0], 0.0)
        }
    }

    /// Join plate `b` into plate `a`: the pieces of `b` take `a`'s number and motion. No crust is
    /// resampled. Give the group a new motion afterwards with [`Plates::set_motion`].
    pub fn join(&mut self, a: u64, b: u64) {
        let (pole, omega) = {
            let pl = &self.plates[self.pieces_of(a)[0]];
            (pl.pole, pl.omega)
        };
        for pl in self.plates.iter_mut().filter(|pl| pl.plate == b) {
            pl.plate = a;
            pl.pole = pole;
            pl.omega = omega;
        }
    }

    /// Let the pieces `pieces` (indices) leave their plate as a new plate, with the same motion
    /// until [`Plates::set_motion`] gives it another. Returns the new plate's number.
    pub fn separate(&mut self, pieces: &[usize]) -> u64 {
        let id = self.next_id;
        self.next_id += 1;
        for &p in pieces {
            self.plates[p].plate = id;
        }
        id
    }

    /// Cut piece `p` in two along the zero line of `g` (a function of the world point, about the
    /// signed distance in rad to the path, as in design 5.6; renewed as the distance to its zero
    /// line on the grid): ψ_a = max(ψ, g), ψ_b = max(ψ, −g); both
    /// halves keep the rotation and the plate; each crust cell goes to the half where g has its
    /// sign (where it is inside). Returns the index of the new piece (b).
    pub fn cut(&mut self, p: usize, g: impl Fn(V3) -> f64) -> usize {
        let (cap, shift) = (self.band(), CUT_SHIFT_EDGES * self.grid.max_edge());
        let old = &self.plates[p];
        let raw: Vec<f64> = (0..self.grid.len())
            .map(|k| g(old.to_world(self.grid.pos[k])).clamp(-cap, cap))
            .collect();
        // g need not be a distance (a wandering path is steeper than one edge per edge); its zero
        // line is kept and the values renewed as distances to it, so that a node far inside by g is
        // not next to the line (such a node, at the cap, is out of the rule's reach and would stay)
        let gk: Vec<f64> = self
            .redistance(&raw, true)
            .into_iter()
            .map(|v| if v.abs() < shift { shift } else { v })
            .collect();
        let mut a = old.clone();
        let mut b = old.clone();
        b.id = self.next_id;
        self.next_id += 1;
        // the new half came with the same join as the piece it was cut from (its suture, 5.6)
        for j in &mut self.joins {
            if j.pieces.contains(&a.id) {
                j.pieces.push(b.id);
            }
        }
        for (k, &g) in gk.iter().enumerate() {
            a.psi[k] = a.psi[k].max(g);
            b.psi[k] = b.psi[k].max(-g);
            if g < 0.0 {
                b.crust[k] = None;
            } else {
                a.crust[k] = None;
            }
        }
        // what the piece held goes to the half where it lies
        for e in self.budget.pending.iter_mut().filter(|e| e.piece == a.id) {
            if gk[self.grid.nearest(e.at)] > 0.0 {
                e.piece = b.id;
            }
        }
        self.plates[p] = a;
        self.plates.push(b);
        let np = self.plates.len();
        // the new piece stands to the others as the old one did
        let mut map: Vec<Option<usize>> = (0..np - 1).map(Some).collect();
        map.push(None);
        self.remap_upper(&map, Some((p, np - 1)));
        np - 1
    }

    /// Delete the pieces with no cell inside (keeping at least one), then merge pieces while
    /// there are more than [`MAX_PIECES`].
    pub(super) fn drop_empty_pieces(&mut self) {
        let alive: Vec<bool> = (0..self.plates.len())
            .map(|p| self.plates[p].psi.iter().any(|&s| self.inside(s)))
            .collect();
        if alive.iter().any(|&a| !a) && alive.iter().any(|&a| a) {
            self.keep_pieces(&alive);
        }
        while self.plates.len() > MAX_PIECES && self.merge_smallest_oceanic() {}
    }

    /// Keep the pieces marked in `keep`, in order.
    fn keep_pieces(&mut self, keep: &[bool]) {
        self.rehome_pending(keep);
        let mut p = 0;
        self.plates.retain(|_| {
            p += 1;
            keep[p - 1]
        });
        // the old index of each new piece
        let old_of: Vec<Option<usize>> = (0..keep.len()).filter(|&p| keep[p]).map(Some).collect();
        self.remap_upper(&old_of, None);
    }

    /// Rebuild [`Plates::upper`] for the present pieces: `old_of[j]` is the old index of new piece
    /// j (None: new). `copy = (from, to)`: the new piece `to` takes the old piece `from`'s pairs.
    fn remap_upper(&mut self, old_of: &[Option<usize>], copy: Option<(usize, usize)>) {
        let n_old = (self.upper.len() as f64).sqrt().round() as usize;
        let np = old_of.len();
        let new_of = |o: usize| old_of.iter().position(|&x| x == Some(o));
        let src = |j: usize| match (old_of[j], copy) {
            (Some(o), _) => Some(o),
            (None, Some((from, to))) if to == j => old_of[from],
            _ => None,
        };
        let mut up = vec![None; np * np];
        for i in 0..np {
            for j in i + 1..np {
                let (Some(a), Some(b)) = (src(i), src(j)) else {
                    continue;
                };
                if a == b {
                    continue;
                }
                let Some(u) = self.upper[a.min(b) * n_old + a.max(b)] else {
                    continue;
                };
                // the upper old piece stands for whichever of i, j came from it
                up[i * np + j] = if u == a {
                    Some(i)
                } else if u == b {
                    Some(j)
                } else {
                    new_of(u)
                };
            }
        }
        self.upper = up;
    }

    /// Merge the smallest piece without continental crust into the largest other piece of its
    /// plate by nearest-cell copying; false if no piece qualifies.
    fn merge_smallest_oceanic(&mut self) -> bool {
        let np = self.plates.len();
        let area: Vec<f64> = (0..np).map(|p| self.piece_area(p)).collect();
        let oceanic = |p: usize| {
            let pl = &self.plates[p];
            !(0..self.grid.len())
                .any(|k| self.inside(pl.psi[k]) && pl.crust[k].is_some_and(|c| c.continental))
        };
        let mate_of = |s: usize| {
            (0..np)
                .filter(|&m| m != s && self.plates[m].plate == self.plates[s].plate)
                .max_by(|&a, &b| area[a].total_cmp(&area[b]).then(b.cmp(&a)))
        };
        let Some((s, m)) = (0..np)
            .filter(|&s| oceanic(s))
            .filter_map(|s| mate_of(s).map(|m| (s, m)))
            .min_by(|a, b| area[a.0].total_cmp(&area[b.0]).then(a.0.cmp(&b.0)))
        else {
            return false;
        };
        let before = self.continental_volume();
        let n = self.grid.len();
        let mate = &self.plates[m];
        let xs: Vec<V3> = (0..n).map(|k| mate.to_world(self.grid.pos[k])).collect();
        let f: Vec<f64> = (0..n)
            .map(|k| mate.psi[k].min(self.psi_at(s, xs[k])))
            .collect();
        // only where the union changed the edge is it drawn anew: the mate's other edges keep their
        // values
        let psi = self.redistance(&f, false);
        let mut crust = mate.crust.clone();
        let mut made = 0.0;
        for k in 0..n {
            if self.inside(psi[k]) && !(self.inside(mate.psi[k]) && crust[k].is_some()) {
                crust[k] = self.crust_at(s, xs[k]).or(crust[k]).or_else(|| {
                    made += self.grid.area[k];
                    Some(PlateCrust {
                        continental: false,
                        thickness: NEW_OCEAN_CRUST_THICKNESS,
                        made: self.time,
                        belt: None,
                        rest: None,
                        under: None,
                        plume: 0.0,
                    })
                });
            }
        }
        self.budget.new_ocean_area += made;
        let pl: &mut EdgePlate = &mut self.plates[m];
        pl.psi = psi;
        pl.crust = crust;
        let keep: Vec<bool> = (0..np).map(|p| p != s).collect();
        self.keep_pieces(&keep);
        self.budget.resampled += self.continental_volume() - before;
        self.budget.merges += 1;
        true
    }
}
