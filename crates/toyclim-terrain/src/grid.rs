//! The geodesic grid of the plate history (P10 G1a): an icosphere with exact cell areas and an
//! exact nearest-cell locator, the vector helpers, and the seeded random generator.

use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::f64::consts::PI;

pub(crate) fn dot(a: [f64; 3], b: [f64; 3]) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

pub(crate) fn cross(a: [f64; 3], b: [f64; 3]) -> [f64; 3] {
    [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ]
}

pub(crate) fn normalize(a: [f64; 3]) -> [f64; 3] {
    let n = dot(a, a).sqrt();
    [a[0] / n, a[1] / n, a[2] / n]
}

/// Seeded generator (SplitMix64); every draw in a fixed order. Its state is part of a saved
/// history, so a restarted history draws the same events (design section 7).
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct Rng(u64);

impl Rng {
    pub fn new(seed: u64) -> Self {
        Rng(seed)
    }
    pub fn next_u64(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }
    /// Uniform in [0, 1).
    pub fn uniform(&mut self) -> f64 {
        (self.next_u64() >> 11) as f64 / (1u64 << 53) as f64
    }
    /// Uniform on the unit sphere.
    pub fn unit_vector(&mut self) -> [f64; 3] {
        let z = 2.0 * self.uniform() - 1.0;
        let phi = 2.0 * PI * self.uniform();
        let r = (1.0 - z * z).max(0.0).sqrt();
        [r * phi.cos(), r * phi.sin(), z]
    }
}

/// Geodesic grid: the vertices of an icosahedron subdivided `level` times (10·4^level + 2 cells),
/// each cell the region of the sphere nearer to its vertex than to any other ([`Icosphere::nearest`]).
/// Areas are those of the dual polygons through the centroids of the adjacent triangles; they tile
/// the sphere, so they sum to 4π to round-off.
#[derive(Debug, Clone)]
pub struct Icosphere {
    pub level: usize,
    pub pos: Vec<[f64; 3]>,
    pub area: Vec<f64>,
    /// Neighbours of every cell (the triangulation's edges), in increasing index order.
    pub neighbours: Vec<Vec<usize>>,
    max_edge: f64,
    rows: Vec<Row>,
    row_height: f64,
}

#[derive(Debug, Clone)]
struct Row {
    cols: usize,
    cells: Vec<Vec<usize>>,
}

/// Signed area of the spherical triangle a, b, c (Van Oosterom & Strackee 1983).
fn tri_area(a: [f64; 3], b: [f64; 3], c: [f64; 3]) -> f64 {
    let num = dot(a, cross(b, c));
    let den = 1.0 + dot(a, b) + dot(b, c) + dot(c, a);
    2.0 * num.atan2(den)
}

fn lat_lon(p: [f64; 3]) -> (f64, f64) {
    (
        p[2].clamp(-1.0, 1.0).asin(),
        p[1].atan2(p[0]).rem_euclid(2.0 * PI),
    )
}

impl Icosphere {
    pub fn new(level: usize) -> Self {
        let t = (1.0 + 5f64.sqrt()) / 2.0;
        let mut pos: Vec<[f64; 3]> = [
            [-1.0, t, 0.0],
            [1.0, t, 0.0],
            [-1.0, -t, 0.0],
            [1.0, -t, 0.0],
            [0.0, -1.0, t],
            [0.0, 1.0, t],
            [0.0, -1.0, -t],
            [0.0, 1.0, -t],
            [t, 0.0, -1.0],
            [t, 0.0, 1.0],
            [-t, 0.0, -1.0],
            [-t, 0.0, 1.0],
        ]
        .iter()
        .map(|&p| normalize(p))
        .collect();
        let mut faces: Vec<[usize; 3]> = vec![
            [0, 11, 5],
            [0, 5, 1],
            [0, 1, 7],
            [0, 7, 10],
            [0, 10, 11],
            [1, 5, 9],
            [5, 11, 4],
            [11, 10, 2],
            [10, 7, 6],
            [7, 1, 8],
            [3, 9, 4],
            [3, 4, 2],
            [3, 2, 6],
            [3, 6, 8],
            [3, 8, 9],
            [4, 9, 5],
            [2, 4, 11],
            [6, 2, 10],
            [8, 6, 7],
            [9, 8, 1],
        ];
        for _ in 0..level {
            let mut mid: HashMap<(usize, usize), usize> = HashMap::new();
            let mut midpoint = |a: usize, b: usize, pos: &mut Vec<[f64; 3]>| -> usize {
                let key = (a.min(b), a.max(b));
                *mid.entry(key).or_insert_with(|| {
                    let (p, q) = (pos[a], pos[b]);
                    pos.push(normalize([p[0] + q[0], p[1] + q[1], p[2] + q[2]]));
                    pos.len() - 1
                })
            };
            let mut next = Vec::with_capacity(faces.len() * 4);
            for &[a, b, c] in &faces {
                let ab = midpoint(a, b, &mut pos);
                let bc = midpoint(b, c, &mut pos);
                let ca = midpoint(c, a, &mut pos);
                next.extend_from_slice(&[[a, ab, ca], [b, bc, ab], [c, ca, bc], [ab, bc, ca]]);
            }
            faces = next;
        }
        let n = pos.len();
        // faces around each vertex, and the edges
        let mut around: Vec<Vec<usize>> = vec![Vec::new(); n];
        let mut neighbours: Vec<Vec<usize>> = vec![Vec::new(); n];
        for (f, &[a, b, c]) in faces.iter().enumerate() {
            for (v, w) in [(a, b), (b, c), (c, a)] {
                around[v].push(f);
                neighbours[v].push(w);
                neighbours[w].push(v);
            }
        }
        for nb in &mut neighbours {
            nb.sort_unstable();
            nb.dedup();
        }
        let centroid: Vec<[f64; 3]> = faces
            .iter()
            .map(|&[a, b, c]| {
                let (p, q, r) = (pos[a], pos[b], pos[c]);
                normalize([p[0] + q[0] + r[0], p[1] + q[1] + r[1], p[2] + q[2] + r[2]])
            })
            .collect();
        let area: Vec<f64> = (0..n)
            .map(|v| {
                let p = pos[v];
                // order the adjacent face centroids by angle around p
                let e1 = normalize(cross(
                    p,
                    if p[2].abs() < 0.9 {
                        [0.0, 0.0, 1.0]
                    } else {
                        [1.0, 0.0, 0.0]
                    },
                ));
                let e2 = cross(p, e1);
                let mut fs: Vec<(f64, usize)> = around[v]
                    .iter()
                    .map(|&f| (dot(centroid[f], e2).atan2(dot(centroid[f], e1)), f))
                    .collect();
                fs.sort_by(|a, b| a.0.total_cmp(&b.0));
                (0..fs.len())
                    .map(|i| tri_area(p, centroid[fs[i].1], centroid[fs[(i + 1) % fs.len()].1]))
                    .sum::<f64>()
                    .abs()
            })
            .collect();
        let max_edge = (0..n)
            .flat_map(|v| neighbours[v].iter().map(move |&w| (v, w)))
            .map(|(v, w)| dot(pos[v], pos[w]).clamp(-1.0, 1.0).acos())
            .fold(0.0, f64::max);
        // locator buckets: rows of height ≥ max_edge, columns at least that wide everywhere in the row
        let nrows = ((PI / max_edge).floor() as usize).max(1);
        let row_height = PI / nrows as f64;
        let mut rows: Vec<Row> = (0..nrows)
            .map(|r| {
                let lo = -PI / 2.0 + r as f64 * row_height;
                let pole = lo.abs().max((lo + row_height).abs());
                let cols = ((2.0 * PI * pole.cos() / row_height).floor() as usize).max(1);
                Row {
                    cols,
                    cells: vec![Vec::new(); cols],
                }
            })
            .collect();
        for (k, &p) in pos.iter().enumerate() {
            let (lat, lon) = lat_lon(p);
            let r = (((lat + PI / 2.0) / row_height) as usize).min(nrows - 1);
            let c = ((lon / (2.0 * PI) * rows[r].cols as f64) as usize).min(rows[r].cols - 1);
            rows[r].cells[c].push(k);
        }
        Icosphere {
            level,
            pos,
            area,
            neighbours,
            max_edge,
            rows,
            row_height,
        }
    }

    pub fn len(&self) -> usize {
        self.pos.len()
    }

    pub fn is_empty(&self) -> bool {
        self.pos.is_empty()
    }

    /// Largest angle between neighbouring cell centres \[rad\].
    pub fn max_edge(&self) -> f64 {
        self.max_edge
    }

    /// The cell whose centre is nearest to the unit vector `p` (largest dot product; on a tie the
    /// lower index). Exact: the nearest centre is never farther than the longest edge, and the
    /// buckets searched cover that distance.
    pub fn nearest(&self, p: [f64; 3]) -> usize {
        let (lat, lon) = lat_lon(p);
        let nrows = self.rows.len();
        let h = self.max_edge;
        let r0 = (((lat + PI / 2.0) / self.row_height) as usize).min(nrows - 1);
        let cmin = (lat.abs() + h).min(PI / 2.0).cos();
        let s = (h / 2.0).sin() / cmin.max(1e-300);
        let dlon = if s >= 1.0 { PI } else { 2.0 * s.asin() + 1e-9 };
        let mut best = (f64::NEG_INFINITY, usize::MAX);
        for r in r0.saturating_sub(1)..=(r0 + 1).min(nrows - 1) {
            let row = &self.rows[r];
            let cw = 2.0 * PI / row.cols as f64;
            let cols: Vec<usize> = if dlon >= PI || 2.0 * dlon + 2.0 * cw >= 2.0 * PI {
                (0..row.cols).collect()
            } else {
                let a = ((lon - dlon) / cw).floor() as i64;
                let b = ((lon + dlon) / cw).floor() as i64;
                (a..=b)
                    .map(|c| c.rem_euclid(row.cols as i64) as usize)
                    .collect()
            };
            for c in cols {
                for &k in &row.cells[c] {
                    let d = dot(self.pos[k], p);
                    if d > best.0 || (d == best.0 && k < best.1) {
                        best = (d, k);
                    }
                }
            }
        }
        best.1
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Icosphere levels 0–5: the Voronoi cell areas sum to 4π to 1e-12 relative, every area > 0,
    /// and the locator returns, for 2000 seeded random points and every cell centre, the cell of
    /// largest dot product found by brute force.
    #[test]
    fn grid_areas_sum_to_the_sphere() {
        for level in 0..=5 {
            let g = Icosphere::new(level);
            let s: f64 = g.area.iter().sum();
            assert!((s / (4.0 * PI) - 1.0).abs() < 1e-12, "level {level}: {s}");
            assert!(g.area.iter().all(|&a| a > 0.0));
            let mut rng = Rng::new(7 + level as u64);
            let mut pts: Vec<[f64; 3]> = g.pos.clone();
            for _ in 0..2000 {
                pts.push(rng.unit_vector());
            }
            for p in pts {
                let brute = (0..g.len())
                    .max_by(|&a, &b| {
                        dot(g.pos[a], p)
                            .total_cmp(&dot(g.pos[b], p))
                            .then(b.cmp(&a))
                    })
                    .unwrap();
                assert_eq!(g.nearest(p), brute, "level {level} point {p:?}");
            }
        }
    }
}
