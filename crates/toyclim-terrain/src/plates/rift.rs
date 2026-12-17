//! Rifting (design 5.6) and the smallest number of plates (design 5.8).
//!
//! A plate is cut along a great circle through the centre of its continental crust: **every** piece
//! of the plate is cut by the same function g of the world point, so the cut is one line however many
//! pieces it crosses; the halves with g > 0 leave as a new plate. Both halves keep the parent's
//! motion plus an opening about the pole c × n (c the path's centre, n the normal of the circle's
//! plane), 90° from the centre, so the rift opens fastest at its centre.

use super::{Plates, V3};
use crate::grid::{cross, dot, normalize};
use serde::{Deserialize, Serialize};

/// Directions tried for a path.
const DIRECTIONS: usize = 18;
/// Amplitude of the path's wandering \[cell edges\] and its waves around the sphere.
const WANDER_EDGES: f64 = 2.0;
const WANDER_WAVES: f64 = 15.0;

/// Numbers of the rifting. *Assumptions, no source read*, except where said.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct RiftSettings {
    /// A plate may split when it carries more than this share of all continental crust (area).
    pub share: f64,
    /// Time since the plate's last join or split before it may split \[Myr\].
    pub rest_myr: f64,
    /// Mean waiting time after that \[Myr\].
    pub wait_myr: f64,
    /// Opening speed at the path's centre \[rad/Myr\], both halves together.
    pub opening: f64,
    /// Fewer plates than this: the largest plate is split.
    pub min_plates: usize,
}

impl Default for RiftSettings {
    fn default() -> Self {
        RiftSettings {
            share: 1.0 / 3.0,
            rest_myr: 150.0,
            wait_myr: 100.0,
            opening: 0.008,
            min_plates: 5,
        }
    }
}

/// A split of a plate.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Rift {
    pub time: f64,
    /// The plate that split and the plate that left it.
    pub plate: u64,
    pub new: u64,
    /// Share of all continental area on each side.
    pub continental: (f64, f64),
    /// Split to keep [`RiftSettings::min_plates`].
    pub for_number: bool,
}

impl Plates {
    /// Numbers of the plates, in order.
    pub fn plate_numbers(&self) -> Vec<u64> {
        let mut v: Vec<u64> = self.plates.iter().map(|p| p.plate).collect();
        v.sort_unstable();
        v.dedup();
        v
    }

    /// Area and area-weighted centre of the plate, of its continental cells only if `land`.
    fn centre(&self, plate: u64, land: bool) -> (f64, V3) {
        let (mut a, mut c) = (0.0, [0.0; 3]);
        for pl in self.plates.iter().filter(|p| p.plate == plate) {
            for k in 0..self.grid.len() {
                if self.inside(pl.psi[k]) && (!land || pl.crust[k].is_some_and(|c| c.continental)) {
                    let w = self.grid.area[k];
                    let x = pl.to_world(self.grid.pos[k]);
                    a += w;
                    c = [0, 1, 2].map(|i| c[i] + w * x[i]);
                }
            }
        }
        (a, c)
    }

    /// Split `plate` along a great circle through `c` (made a cell centre's direction by the caller);
    /// the direction of [`DIRECTIONS`] that meets the least continental crust thickness while leaving
    /// at least a fifth of the weight (`land`: continental area, else area) on each side. None if no
    /// direction does.
    fn split(
        &mut self,
        plate: u64,
        through: &[V3],
        land: bool,
        opening: f64,
        cap: f64,
    ) -> Option<u64> {
        let width = self.grid.max_edge();
        // the plate's cells: place, area, continental thickness (0 in the ocean)
        let mut cells: Vec<(V3, f64, f64)> = Vec::new();
        for pl in self.plates.iter().filter(|p| p.plate == plate) {
            for k in 0..self.grid.len() {
                if let Some(cr) = pl.crust[k].filter(|_| self.inside(pl.psi[k])) {
                    let h = if cr.continental { cr.thickness } else { 0.0 };
                    cells.push((pl.to_world(self.grid.pos[k]), self.grid.area[k], h));
                }
            }
        }
        let mut best: Option<(f64, V3, V3)> = None;
        for &c in through {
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
                for &(x, a, h) in &cells {
                    let s = dot(n, x);
                    if !land || h > 0.0 {
                        sides[usize::from(s > 0.0)] += a;
                    }
                    if s.abs() < width {
                        cost += a * h;
                    }
                }
                if sides[0].min(sides[1]) < 0.2 * (sides[0] + sides[1]) {
                    continue;
                }
                if best.is_none_or(|b| cost < b.0) {
                    best = Some((cost, c, n));
                }
            }
        }
        let (_, c, n) = best?;
        // the wandering: a few waves, drawn from the history's generator
        let waves: Vec<(V3, f64)> = (0..4)
            .map(|_| {
                let d = self.rng.unit_vector();
                (d, std::f64::consts::TAU * self.rng.uniform())
            })
            .collect();
        let amp = WANDER_EDGES * width / 2.0f64.sqrt();
        let g = |x: V3| -> f64 {
            let w: f64 = waves
                .iter()
                .map(|(d, f)| (WANDER_WAVES * dot(*d, x) + f).sin())
                .sum();
            dot(n, x).clamp(-1.0, 1.0).asin() + 0.5 * amp * w
        };
        let pieces = self.pieces_of(plate);
        let born: Vec<usize> = pieces.into_iter().map(|p| self.cut(p, g)).collect();
        let new = self.separate(&born);
        let open = cross(c, n);
        let w = self.spin(plate);
        for (pl, s) in [(plate, -0.5), (new, 0.5)] {
            let v = [0, 1, 2].map(|i| w[i] + s * opening * open[i]);
            let l = dot(v, v).sqrt();
            if l > 0.0 {
                self.set_motion(pl, v.map(|x| x / l), l.min(cap));
            }
        }
        self.drop_empty_pieces();
        Some(new)
    }

    /// The splits of an interval `dt` \[Myr\] (call it every 10 Myr or so). `cap`: the largest
    /// angular speed the time step allows.
    pub fn rift(&mut self, s: &RiftSettings, dt: f64, cap: f64) {
        let total: f64 = self
            .plate_numbers()
            .iter()
            .map(|&p| self.centre(p, true).0)
            .sum();
        let share = |h: &Self, p: u64| h.centre(p, true).0 / total.max(f64::MIN_POSITIVE);
        for p in self.plate_numbers() {
            let (a, c) = self.centre(p, true);
            let last = (self.joins.iter().filter(|j| j.plate == p).map(|j| j.time))
                .chain(
                    self.rifts
                        .iter()
                        .filter(|r| r.plate == p || r.new == p)
                        .map(|r| r.time),
                )
                .fold(0.0, f64::max);
            if a <= s.share * total || self.time - last < s.rest_myr {
                continue;
            }
            if self.rng.uniform() < 1.0 - (-dt / s.wait_myr).exp() && dot(c, c) > 0.0 {
                if let Some(new) = self.split(p, &[normalize(c)], true, s.opening, cap) {
                    let sh = (share(self, p), share(self, new));
                    self.rifts.push(Rift {
                        time: self.time,
                        plate: p,
                        new,
                        continental: sh,
                        for_number: false,
                    });
                }
            }
        }
        while self.plate_numbers().len() < s.min_plates {
            let Some(p) = self
                .plate_numbers()
                .into_iter()
                .map(|p| (p, self.centre(p, false).0))
                .max_by(|x, y| x.1.total_cmp(&y.1).then(y.0.cmp(&x.0)))
                .map(|(p, _)| p)
            else {
                return;
            };
            // through any of some points of the sphere: the path that meets least continent wins
            let points: Vec<V3> = (0..12).map(|_| self.rng.unit_vector()).collect();
            let Some(new) = self.split(p, &points, false, s.opening, cap) else {
                return;
            };
            let sh = (share(self, p), share(self, new));
            self.rifts.push(Rift {
                time: self.time,
                plate: p,
                new,
                continental: sh,
                for_number: true,
            });
        }
    }
}
