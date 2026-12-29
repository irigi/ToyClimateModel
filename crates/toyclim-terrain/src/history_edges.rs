//! What happens at the plates' edges at a moment of a history (SPEC.md P10, G5): spreading, sinking or
//! sliding, from the plates' motions and the direction of the edge.
//!
//! **Dividing angle:** Bird, P. (2003), "An updated digital model of plate boundaries", Geochem. Geophys.
//! Geosyst. 4(3), 1027, doi:10.1029/2001GC000252, paragraph 127 (p. 46): a step of a plate boundary is
//! strike-slip if the azimuth of the relative velocity lies within ±20° of the azimuth of the step,
//! otherwise it is divergent or convergent.
//!
//! **The edge's direction** is taken over the cells within [`RINGS`] neighbours of a cell, because the sides
//! of single cells have only the grid's own directions (a straight edge is a zigzag of ±30°, more
//! than the dividing angle). Nothing is smoothed in time.

use crate::grid::{cross, dot, Icosphere};
use crate::history::{History, PlateMotion};
use std::f64::consts::PI;

/// Largest angle between the relative motion and a sliding edge \[deg\] (see the module).
pub const SLIDING_DEG: f64 = 20.0;
/// Neighbourhood over which the edge's direction is taken, in rings of neighbours.
pub const RINGS: usize = 3;
/// Plates slower than this against each other are at rest \[rad/Myr\] (0.006 mm/a on Earth).
const REST: f64 = 1e-9;

/// What an edge does.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    /// No edge here, or no motion across it.
    None = 0,
    /// The plates part.
    Spreading = 1,
    /// The plates converge: one sinks under the other, or continents collide.
    Sinking = 2,
    /// The plates slide past each other.
    Sliding = 3,
}

/// A cell with a neighbour on another plate, and what it does against that plate.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct EdgeCell {
    pub cell: usize,
    /// The plate across the edge.
    pub other: u64,
    pub kind: Kind,
    /// Speed of that plate against the cell's own \[rad/Myr\].
    pub speed: f64,
    /// Direction of that motion \[deg\]: 90 straight apart, 0 along the edge, −90 straight together.
    pub angle: f64,
}

/// The cells within `rings` neighbours of every cell, itself left out.
pub fn neighbourhoods(grid: &Icosphere, rings: usize) -> Vec<Vec<u32>> {
    (0..grid.len())
        .map(|c| {
            let mut all = vec![c];
            let mut from = 0;
            for _ in 0..rings {
                let to = all.len();
                for i in from..to {
                    for &n in &grid.neighbours[all[i]] {
                        if !all.contains(&n) {
                            all.push(n);
                        }
                    }
                }
                from = to;
            }
            all[1..].iter().map(|&n| n as u32).collect()
        })
        .collect()
}

/// Velocity of a place on a moving plate \[rad/Myr\].
pub fn velocity(m: &PlateMotion, x: [f64; 3]) -> [f64; 3] {
    cross(m.pole, x).map(|v| v * m.omega)
}

/// The edge cells of a moment: `plate` is the plate of every cell, `near` from [`neighbourhoods`]. In the order
/// of the cells; a cell that touches several plates has a record for each, first the one with the most of its
/// neighbours (then the lower number).
pub fn edge_cells(
    grid: &Icosphere,
    near: &[Vec<u32>],
    plate: &[f32],
    motions: &[PlateMotion],
) -> Vec<EdgeCell> {
    let motion = |p: f32| motions.iter().find(|m| m.plate == p as u64);
    let mut out = Vec::new();
    for c in 0..grid.len() {
        let own = plate[c];
        // the plates across, with the number of the cell's neighbours on each
        let mut across: Vec<(f32, usize)> = Vec::new();
        for &n in &grid.neighbours[c] {
            let p = plate[n];
            match across.iter_mut().find(|a| a.0 == p) {
                Some(a) => a.1 += 1,
                None if p != own => across.push((p, 1)),
                None => {}
            }
        }
        across.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.total_cmp(&b.0)));
        for (other, _) in across {
            let (kind, speed, angle) = match (motion(own), motion(other)) {
                (Some(a), Some(b)) => what(grid, &near[c], plate, c, other, a, b),
                _ => (Kind::None, 0.0, 0.0),
            };
            out.push(EdgeCell {
                cell: c,
                other: other as u64,
                kind,
                speed,
                angle,
            });
        }
    }
    out
}

/// Kind, speed and angle of the edge between cell `c`, moving as `a`, and the plate `other`, moving as `b`.
fn what(
    grid: &Icosphere,
    near: &[u32],
    plate: &[f32],
    c: usize,
    other: f32,
    a: &PlateMotion,
    b: &PlateMotion,
) -> (Kind, f64, f64) {
    let x = grid.pos[c];
    // towards the other plate, over the neighbourhood
    let mut n = [0.0; 3];
    for &w in near {
        let w = w as usize;
        let s = if plate[w] == other {
            grid.area[w]
        } else if plate[w] == plate[c] {
            -grid.area[w]
        } else {
            continue;
        };
        let along = dot(grid.pos[w], x);
        for i in 0..3 {
            n[i] += s * (grid.pos[w][i] - along * x[i]);
        }
    }
    let (va, vb) = (velocity(a, x), velocity(b, x));
    let v = [0, 1, 2].map(|i| vb[i] - va[i]);
    let (speed, len) = (dot(v, v).sqrt(), dot(n, n).sqrt());
    if speed <= REST || len <= 0.0 {
        return (Kind::None, speed, 0.0);
    }
    let angle = (dot(v, n) / (speed * len)).clamp(-1.0, 1.0).asin() * 180.0 / PI;
    let kind = if angle.abs() <= SLIDING_DEG {
        Kind::Sliding
    } else if angle > 0.0 {
        Kind::Spreading
    } else {
        Kind::Sinking
    };
    (kind, speed, angle)
}

/// The edge cells of moment `t` of a history.
pub fn edges_at(h: &History, grid: &Icosphere, near: &[Vec<u32>], t: usize) -> Vec<EdgeCell> {
    match (h.field("plate", t), h.meta.moments.get(t)) {
        (Some(plate), Some(m)) => edge_cells(grid, near, plate, &m.plates),
        _ => Vec::new(),
    }
}

/// How restless the kinds are: of the cells on an edge at three moments running, the share whose kind
/// differs in the middle one while the first and the last agree; and the number of such triples. A cell counts
/// with its first record.
pub fn flicker(h: &History, grid: &Icosphere, near: &[Vec<u32>]) -> (f64, usize) {
    let kinds: Vec<Vec<Kind>> = (0..h.meta.moments.len())
        .map(|t| {
            let mut k = vec![Kind::None; grid.len()];
            for e in edges_at(h, grid, near, t).iter().rev() {
                k[e.cell] = e.kind;
            }
            k
        })
        .collect();
    let (mut back, mut all) = (0, 0);
    for w in kinds.windows(3) {
        for ((a, b), d) in w[0].iter().zip(&w[1]).zip(&w[2]) {
            if [a, b, d].iter().all(|k| **k != Kind::None) {
                all += 1;
                back += usize::from(a == d && a != b);
            }
        }
    }
    (back as f64 / all.max(1) as f64, all)
}

#[cfg(test)]
#[path = "history_edges_tests.rs"]
mod tests;
