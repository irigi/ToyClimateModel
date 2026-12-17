//! Geometry of the plate edges: vector helpers, the grid's triangles, ψ read between cells, and the
//! renewal of the signed distance from an edge function.

use super::{Plates, V3};
use crate::grid::{cross, dot, normalize, Icosphere};

pub(super) fn sub(a: V3, b: V3) -> V3 {
    [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
}

/// a + t (b − a)
pub(super) fn lerp(a: V3, b: V3, t: f64) -> V3 {
    let d = sub(b, a);
    [a[0] + t * d[0], a[1] + t * d[1], a[2] + t * d[2]]
}

/// Angle between two unit vectors; accurate when small.
pub(super) fn angle(a: V3, b: V3) -> f64 {
    let d = sub(a, b);
    2.0 * (0.5 * dot(d, d).sqrt()).min(1.0).asin()
}

/// Rotate `x` about the unit axis `a` by `theta` (Rodrigues' formula).
pub fn rotate(a: V3, theta: f64, x: V3) -> V3 {
    let (s, c) = theta.sin_cos();
    let k = cross(a, x);
    let d = dot(a, x) * (1.0 - c);
    [
        x[0] * c + k[0] * s + a[0] * d,
        x[1] * c + k[1] * s + a[1] * d,
        x[2] * c + k[2] * s + a[2] * d,
    ]
}

pub(super) fn faces_of(g: &Icosphere) -> (Vec<[usize; 3]>, Vec<Vec<usize>>) {
    let mut faces = Vec::with_capacity(2 * g.len());
    let mut around = vec![Vec::new(); g.len()];
    for a in 0..g.len() {
        for &b in g.neighbours[a].iter().filter(|&&b| b > a) {
            for &c in g.neighbours[b].iter().filter(|&&c| c > b) {
                if g.neighbours[a].binary_search(&c).is_ok() {
                    for v in [a, b, c] {
                        around[v].push(faces.len());
                    }
                    faces.push([a, b, c]);
                }
            }
        }
    }
    (faces, around)
}

/// `f(0..n)` on `threads` threads, in order.
pub(super) fn par_map<T: Send>(n: usize, threads: usize, f: impl Fn(usize) -> T + Sync) -> Vec<T> {
    if threads <= 1 || n < 2 {
        return (0..n).map(f).collect();
    }
    let chunk = n.div_ceil(threads);
    std::thread::scope(|s| {
        let hs: Vec<_> = (0..n)
            .step_by(chunk)
            .map(|lo| {
                let f = &f;
                s.spawn(move || (lo..(lo + chunk).min(n)).map(f).collect::<Vec<_>>())
            })
            .collect();
        hs.into_iter()
            .flat_map(|h| h.join().expect("plate thread"))
            .collect()
    })
}

impl Plates {
    /// ψ of plate `p` at the world point `x`: linear in the triangle of the plate's grid around it.
    pub(super) fn psi_at(&self, p: usize, x: V3) -> f64 {
        let pl = &self.plates[p];
        let y = pl.to_plate(x);
        let k = self.grid.nearest(y);
        let psi = &pl.psi;
        // far from the edge all values are the cap
        if psi[k].abs() >= self.band()
            && self.grid.neighbours[k]
                .iter()
                .all(|&j| psi[j].to_bits() == psi[k].to_bits())
        {
            return psi[k];
        }
        let mut best = (f64::NEG_INFINITY, psi[k]);
        for &f in &self.around[k] {
            let [a, b, c] = self.faces[f];
            let (pa, pb, pc) = (self.grid.pos[a], self.grid.pos[b], self.grid.pos[c]);
            let vol = dot(pa, cross(pb, pc));
            let w = [
                dot(y, cross(pb, pc)) / vol,
                dot(y, cross(pc, pa)) / vol,
                dot(y, cross(pa, pb)) / vol,
            ];
            let low = w[0].min(w[1]).min(w[2]);
            if low > best.0 {
                let v = (w[0] * psi[a] + w[1] * psi[b] + w[2] * psi[c]) / (w[0] + w[1] + w[2]);
                best = (low, v);
            }
        }
        best.1
    }

    /// ψ from `f`, whose zero line is the edge: `f` itself on the cells of the triangles that the
    /// edge crosses (so an edge that did not move is not touched), the distance to the edge on the
    /// other cells within the band (on all of them with `renew_all`), the cap beyond.
    pub(super) fn redistance(&self, f: &[f64], renew_all: bool) -> Vec<f64> {
        let (n, cap, reach) = (f.len(), self.band(), self.grid.max_edge());
        let mut near = vec![false; n];
        let mut segs: Vec<([usize; 3], V3, V3)> = Vec::new();
        for t in &self.faces {
            let neg = t.map(|v| f[v] < 0.0);
            if neg[0] == neg[1] && neg[1] == neg[2] {
                continue;
            }
            let mut ends = [[0.0; 3]; 2];
            let mut m = 0;
            for (i, j) in [(0, 1), (1, 2), (2, 0)] {
                if neg[i] != neg[j] {
                    let (a, b) = (t[i].min(t[j]), t[i].max(t[j]));
                    let s = f[a] / (f[a] - f[b]);
                    ends[m] = normalize(lerp(self.grid.pos[a], self.grid.pos[b], s));
                    m += 1;
                }
            }
            for &v in t {
                near[v] = true;
            }
            segs.push((*t, ends[0], ends[1]));
        }
        let mut dist = vec![cap; n];
        let mut seen = vec![usize::MAX; n];
        let mut stack = Vec::new();
        for (s, (t, a, b)) in segs.iter().enumerate() {
            let ab = sub(*b, *a);
            let l2 = dot(ab, ab);
            stack.extend_from_slice(t);
            for &v in t {
                seen[v] = s;
            }
            while let Some(v) = stack.pop() {
                let x = self.grid.pos[v];
                let u = if l2 > 0.0 {
                    (dot(sub(x, *a), ab) / l2).clamp(0.0, 1.0)
                } else {
                    0.0
                };
                let d = angle(x, normalize(lerp(*a, *b, u)));
                if d >= cap {
                    continue;
                }
                dist[v] = dist[v].min(d);
                for &w in &self.grid.neighbours[v] {
                    if seen[w] != s {
                        seen[w] = s;
                        stack.push(w);
                    }
                }
            }
        }
        (0..n)
            .map(|k| {
                if near[k] && !renew_all {
                    // a corner of a triangle that the edge crosses is at most one cell edge from it;
                    // a larger value is no distance and is cut to that (question 105)
                    f[k].clamp(-reach, reach)
                } else if f[k] < 0.0 {
                    -dist[k]
                } else {
                    dist[k]
                }
            })
            .collect()
    }
}
