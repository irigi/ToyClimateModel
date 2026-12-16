//! Plate history, stage G1a (SPEC.md P10; `docs/plans/p10-tectonic-history.md` §5; sources in
//! `docs/papers/g1a.md`).
//!
//! **Built:** rigid plates on an icosphere, each carrying its own crust on its own copy of the grid
//! (plan §5.1), so that motion only changes a plate's rotation and no crust field is ever
//! interpolated; motion about fixed Euler poles (Rodrigues' formula); the cover of the world grid
//! with its rules: a world cell that no plate covers is a gap and gets new oceanic crust of age 0 on
//! the plate that left it (else the nearer plate); a world cell that several plates cover is an overlap: where they converge the
//! lower plate loses its cell there (continental crust stays on top of oceanic crust; of two
//! oceanic crusts the older goes under; of two continental crusts, a collision that G1b will
//! treat, the thinner one is removed and its volume is booked in [`Budget`]), elsewhere the overlap
//! is only sampling and the nearer sample owns the cell ([`History::upper`]); sea-floor
//! depth from the age by Parsons & Sclater (1977) eqs. (21)–(22) ([`depth_age`]).
//!
//! Elevation and sea level (plan §5.4; owner decision on questions 48–52, step 7): continents by
//! Airy isostasy against an old-ocean column ([`continental_elevation`]), sea floor from the age;
//! sea level from a conserved ocean volume ([`History::ocean_volume`], [`sea_level`]); the volume
//! for a requested land fraction at the final moment ([`History::ocean_volume_for_land_fraction`]).
//!
//! **Not built yet:** the G1b events.
//!
//! Determinism: no random draw in a step; the cover is computed in parallel over world cells with
//! each cell's result independent of the others, and the rules are applied in cell order, so the
//! result does not depend on the thread count.

use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::f64::consts::PI;

#[cfg(test)]
mod tests;

/// Age \[Myr\] at which the two depth relations of Parsons & Sclater (1977) are equal; the depth
/// switches from eq. (21) to eq. (22) there (an implementation choice, `docs/papers/g1a.md`).
pub const DEPTH_SWITCH_MYR: f64 = 26.268_197_500_085_876;

/// Sea-floor depth below the sea surface \[m\] at age `t` \[Myr\]: Parsons & Sclater (1977,
/// J. Geophys. Res. 82, 803), p. 819, eq. (21) d = 2500 + 350 √t m (0 < t < 70 Myr) and eq. (22)
/// d = 6400 − 3200 e^{−t/62.8} m (t > 20 Myr), switching where they are equal.
pub fn depth_age(t: f64) -> f64 {
    let t = t.max(0.0);
    if t < DEPTH_SWITCH_MYR {
        2500.0 + 350.0 * t.sqrt()
    } else {
        6400.0 - 3200.0 * (-t / 62.8).exp()
    }
}

pub(crate) fn dot(a: [f64; 3], b: [f64; 3]) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

fn cross(a: [f64; 3], b: [f64; 3]) -> [f64; 3] {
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

/// Seeded generator (SplitMix64) for set-up draws; every draw in a fixed order.
#[derive(Debug, Clone)]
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

/// Rotation about the unit axis `a` by `theta` \[rad\] as a matrix (Rodrigues' formula).
fn rotation(a: [f64; 3], theta: f64) -> [[f64; 3]; 3] {
    let (s, c) = theta.sin_cos();
    let t = 1.0 - c;
    let [x, y, z] = a;
    [
        [c + x * x * t, x * y * t - z * s, x * z * t + y * s],
        [y * x * t + z * s, c + y * y * t, y * z * t - x * s],
        [z * x * t - y * s, z * y * t + x * s, c + z * z * t],
    ]
}

fn matmul(a: &[[f64; 3]; 3], b: &[[f64; 3]; 3]) -> [[f64; 3]; 3] {
    let mut m = [[0.0; 3]; 3];
    for (i, row) in m.iter_mut().enumerate() {
        for (j, v) in row.iter_mut().enumerate() {
            *v = (0..3).map(|k| a[i][k] * b[k][j]).sum();
        }
    }
    m
}

/// Crust of one plate cell.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct Crust {
    pub continental: bool,
    /// Thickness \[m\].
    pub thickness: f64,
    /// Time since the crust was made \[Myr\].
    pub age: f64,
}

/// Thickness given to new oceanic crust \[m\]: the mean igneous oceanic crust away from fracture
/// zones and hotspots, 7.1 ± 0.8 km (White, McKenzie & O'Nions 1992, J. Geophys. Res. 97, 19683,
/// abstract; `docs/papers/g1a.md`).
pub const NEW_OCEAN_CRUST_THICKNESS: f64 = 7100.0;

/// Mantle and sea-water density \[kg m⁻³\]: the values of Stein & Stein (1992, Nature 359, 123,
/// p. 125), kept from Parsons & Sclater's plate model.
pub const RHO_MANTLE: f64 = 3330.0;
pub const RHO_WATER: f64 = 1000.0;
/// Mean density of the continental crust \[kg m⁻³\] (Christensen & Mooney 1995, J. Geophys. Res.
/// 100, 9761, abstract and p. 9778).
pub const RHO_CONTINENTAL_CRUST: f64 = 2830.0;
/// Density of oceanic crust \[kg m⁻³\]: 2.8 g cm⁻³ as in White et al. (1992), Fig. 8 caption
/// (d = 2.8 d_m / 3.3 + d_w / 3.3).
pub const RHO_OCEANIC_CRUST: f64 = 2800.0;
/// Water depth of the reference ocean column of the Airy balance \[m\]: old sea floor, the
/// asymptote of [`depth_age`] (Parsons & Sclater 1977 eq. 22). An assumption, stated in
/// `docs/papers/g1a.md`: continental lithosphere is old and cold, so its column is balanced
/// against old oceanic lithosphere rather than the hot ridge.
pub const REFERENCE_OCEAN_DEPTH: f64 = 6400.0;

/// Elevation \[m\] above the datum (the sea surface the depth–age law refers to) of continental
/// crust `thickness` \[m\] thick, by Airy isostasy: equal pressure at a compensation depth with
/// the reference ocean column (water [`REFERENCE_OCEAN_DEPTH`], oceanic crust
/// [`NEW_OCEAN_CRUST_THICKNESS`], mantle below). Hydrostatic balance, no fitted constant:
/// e = h (1 − ρ_c/ρ_m) − d_ref (1 − ρ_w/ρ_m) − h_o (1 − ρ_o/ρ_m).
pub fn continental_elevation(thickness: f64) -> f64 {
    thickness * (1.0 - RHO_CONTINENTAL_CRUST / RHO_MANTLE)
        - REFERENCE_OCEAN_DEPTH * (1.0 - RHO_WATER / RHO_MANTLE)
        - NEW_OCEAN_CRUST_THICKNESS * (1.0 - RHO_OCEANIC_CRUST / RHO_MANTLE)
}

/// Sea level \[m above the datum\] at which cells of heights `z` \[m\] and areas `area` hold
/// `volume` \[sr·m\] of water below it: the root of Σ area · max(0, s − z) = volume, exact on the
/// piecewise-linear curve (cells sorted by height, ties by index).
pub fn sea_level(z: &[f64], area: &[f64], volume: f64) -> f64 {
    let mut idx: Vec<usize> = (0..z.len()).collect();
    idx.sort_by(|&a, &b| z[a].total_cmp(&z[b]).then(a.cmp(&b)));
    let (mut a_sum, mut az_sum) = (0.0, 0.0);
    for (n, &i) in idx.iter().enumerate() {
        a_sum += area[i];
        az_sum += area[i] * z[i];
        // water held at the next cell's height (or without bound past the last)
        let next = idx.get(n + 1).map_or(f64::INFINITY, |&j| z[j]);
        if a_sum * next - az_sum >= volume {
            return (volume + az_sum) / a_sum;
        }
    }
    f64::INFINITY
}

/// A rigid plate: rotation from its own frame to the world, Euler pole (world frame), angular
/// speed \[rad/Myr\], the cells of its grid it owns, and the crust on every cell of its grid (read
/// only where owned).
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Plate {
    pub id: usize,
    pub rot: [[f64; 3]; 3],
    pub pole: [f64; 3],
    pub omega: f64,
    pub owned: Vec<bool>,
    pub crust: Vec<Crust>,
}

impl Plate {
    pub fn new(id: usize, pole: [f64; 3], omega: f64, owned: Vec<bool>, crust: Vec<Crust>) -> Self {
        Plate {
            id,
            rot: [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
            pole: normalize(pole),
            omega,
            owned,
            crust,
        }
    }
    /// A point of the plate's frame in the world frame.
    pub fn to_world(&self, x: [f64; 3]) -> [f64; 3] {
        let r = &self.rot;
        [dot(r[0], x), dot(r[1], x), dot(r[2], x)]
    }
    /// A point of the world frame in the plate's frame (the transpose).
    pub fn to_plate(&self, x: [f64; 3]) -> [f64; 3] {
        let r = &self.rot;
        [
            r[0][0] * x[0] + r[1][0] * x[1] + r[2][0] * x[2],
            r[0][1] * x[0] + r[1][1] * x[1] + r[2][1] * x[2],
            r[0][2] * x[0] + r[1][2] * x[1] + r[2][2] * x[2],
        ]
    }
}

/// What the boundary rules made and removed, cumulative: areas in steradians, volumes in sr·m.
#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
pub struct Budget {
    pub new_ocean_area: f64,
    pub subducted_ocean_area: f64,
    /// Continental crust removed where two continents overlap (a collision; G1b conserves it).
    pub collision_continental_volume: f64,
    /// Continental crust under oceanic crust is never removed; kept for the budget's completeness.
    pub subducted_continental_volume: f64,
}

/// A saved history: the grid level, the plates, the time and the budget.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Saved {
    pub level: usize,
    pub time: f64,
    pub steps: usize,
    pub world_owner: Vec<usize>,
    pub plates: Vec<Plate>,
    pub budget: Budget,
    /// Ocean volume \[sr·m\] (absent in saves from before isostasy: taken from the loaded moment).
    #[serde(default)]
    pub ocean_volume: Option<f64>,
}

/// One moment on the world grid.
#[derive(Debug, Clone)]
pub struct Moment {
    pub owner: Vec<usize>,
    pub continental: Vec<bool>,
    pub age: Vec<f64>,
    /// Sea-floor depth \[m\] below the datum for oceanic crust ([`depth_age`]); NaN on continents.
    pub depth: Vec<f64>,
    /// Elevation above sea level \[m\]: sea floor −depth, continents by
    /// [`continental_elevation`], both less the sea level.
    pub elevation: Vec<f64>,
    /// Sea level above the datum \[m\] holding [`History::ocean_volume`].
    pub sea_level: f64,
}

pub struct History {
    pub grid: Icosphere,
    pub plates: Vec<Plate>,
    pub time: f64,
    pub budget: Budget,
    /// Apply the gap and overlap rules after each move (off only for the rigid-motion test).
    pub boundary_rules: bool,
    /// Rounds of the rules that changed something in the last step (diagnostic).
    pub last_rounds: usize,
    /// Steps taken (the turn of tied plates at a gap).
    pub steps: usize,
    /// Owner plate of every world cell after the last step (usize::MAX: none yet).
    pub world_owner: Vec<usize>,
    /// Ocean volume \[sr·m\], a parameter of the world, conserved (plan §5.4): by default what
    /// the first moment's basins hold below the datum, so that moment has sea level 0.
    pub ocean_volume: f64,
    threads: usize,
}

/// Rounds of the rules per step at most (a removed or added plate cell can change the cover of a
/// second world cell that maps to it).
const MAX_RULE_ROUNDS: usize = 16;

/// Two plates are equally near a gap when their dot products differ by at most this.
const TIE_TOL: f64 = 1e-12;

impl History {
    pub fn new(grid: Icosphere, plates: Vec<Plate>, threads: usize) -> Self {
        let n = grid.len();
        let mut h = History {
            grid,
            plates,
            time: 0.0,
            budget: Budget::default(),
            boundary_rules: true,
            last_rounds: 0,
            steps: 0,
            world_owner: vec![usize::MAX; n],
            ocean_volume: 0.0,
            threads: threads.max(1),
        };
        h.record_owners();
        let z = h.heights(&h.owners());
        h.ocean_volume = z
            .iter()
            .zip(&h.grid.area)
            .map(|(z, a)| a * (-z).max(0.0))
            .sum();
        h
    }

    /// Height above the datum of every world cell owned in `owners` (NaN for a gap).
    fn heights(&self, owners: &[Option<(usize, usize)>]) -> Vec<f64> {
        owners
            .iter()
            .map(|o| match *o {
                Some((p, k)) => {
                    let c = self.plates[p].crust[k];
                    if c.continental {
                        continental_elevation(c.thickness)
                    } else {
                        -depth_age(c.age)
                    }
                }
                None => f64::NAN,
            })
            .collect()
    }

    /// The ocean volume \[sr·m\] that gives the present moment the land fraction `f` (plan §5.4,
    /// acceptance row 2: solved once for the final moment): the sea level halfway between the
    /// heights on either side of the area quantile.
    pub fn ocean_volume_for_land_fraction(&self, f: f64) -> f64 {
        let z = self.heights(&self.owners());
        let area = &self.grid.area;
        let total: f64 = area.iter().sum();
        let mut idx: Vec<usize> = (0..z.len()).filter(|&i| z[i].is_finite()).collect();
        idx.sort_by(|&a, &b| z[b].total_cmp(&z[a]).then(a.cmp(&b)));
        let mut land = 0.0;
        let mut s = z[idx[idx.len() - 1]];
        for (n, &i) in idx.iter().enumerate() {
            if land + area[i] > f * total {
                let above = if n > 0 { z[idx[n - 1]] } else { z[i] + 1.0 };
                s = 0.5 * (above + z[i]);
                break;
            }
            land += area[i];
        }
        z.iter()
            .zip(area)
            .filter(|(z, _)| z.is_finite())
            .map(|(z, a)| a * (s - z).max(0.0))
            .sum()
    }

    fn record_owners(&mut self) {
        self.world_owner = self
            .owners()
            .iter()
            .map(|o| o.map_or(usize::MAX, |(p, _)| p))
            .collect();
    }

    pub fn save(&self) -> Saved {
        Saved {
            level: self.grid.level,
            time: self.time,
            steps: self.steps,
            world_owner: self.world_owner.clone(),
            plates: self.plates.clone(),
            budget: self.budget.clone(),
            ocean_volume: Some(self.ocean_volume),
        }
    }

    pub fn load(s: Saved, threads: usize) -> Self {
        let mut h = History::new(Icosphere::new(s.level), s.plates, threads);
        h.time = s.time;
        h.steps = s.steps;
        h.world_owner = s.world_owner;
        h.budget = s.budget;
        if let Some(v) = s.ocean_volume {
            h.ocean_volume = v;
        }
        h
    }

    /// For every world cell, the (plate, plate cell) pairs that cover it, in plate order.
    pub fn cover(&self) -> Vec<Vec<(usize, usize)>> {
        let n = self.grid.len();
        let one = |w: usize| -> Vec<(usize, usize)> {
            let x = self.grid.pos[w];
            self.plates
                .iter()
                .enumerate()
                .filter_map(|(p, pl)| {
                    let k = self.grid.nearest(pl.to_plate(x));
                    pl.owned[k].then_some((p, k))
                })
                .collect()
        };
        if self.threads == 1 {
            return (0..n).map(one).collect();
        }
        let chunk = n.div_ceil(self.threads);
        std::thread::scope(|s| {
            let handles: Vec<_> = (0..self.threads)
                .map(|t| {
                    let one = &one;
                    s.spawn(move || {
                        ((t * chunk).min(n)..((t + 1) * chunk).min(n))
                            .map(one)
                            .collect::<Vec<_>>()
                    })
                })
                .collect();
            handles
                .into_iter()
                .flat_map(|h| h.join().expect("cover thread"))
                .collect()
        })
    }

    /// Area of the world cells that plate `p` covers \[sr\].
    pub fn plate_area(&self, p: usize) -> f64 {
        self.owners()
            .iter()
            .enumerate()
            .filter(|(_, o)| matches!(o, Some((q, _)) if *q == p))
            .map(|(w, _)| self.grid.area[w])
            .sum()
    }

    /// The owner of every world cell ([`History::upper`]); None for a gap.
    pub fn owners(&self) -> Vec<Option<(usize, usize)>> {
        self.cover()
            .iter()
            .enumerate()
            .map(|(w, c)| self.upper(w, c))
            .collect()
    }

    /// Owner of world cell `w` among the plate cells `c` over it. Where two of them converge
    /// (their crust samples approach each other in the plates' relative motion), the ranking of
    /// subduction holds ([`History::rank`]; ties: lower plate). Where none converge, the overlap
    /// is only the sampling of rotated grids (at a ridge, for example), nothing goes under, and the
    /// sample nearest to the cell's centre owns it (ties: lower plate).
    fn upper(&self, w: usize, c: &[(usize, usize)]) -> Option<(usize, usize)> {
        self.upper_conv(w, c).0
    }

    /// [`History::upper`] and whether the plate cells over `w` converge.
    fn upper_conv(&self, w: usize, c: &[(usize, usize)]) -> (Option<(usize, usize)>, bool) {
        let x = self.grid.pos[w];
        let sample = |(p, k): (usize, usize)| self.plates[p].to_world(self.grid.pos[k]);
        let vel = |p: usize| {
            let pl = &self.plates[p];
            let v = cross(pl.pole, x);
            [pl.omega * v[0], pl.omega * v[1], pl.omega * v[2]]
        };
        let converging = c.iter().enumerate().any(|(i, &a)| {
            c[i + 1..].iter().any(|&b| {
                let (xa, xb) = (sample(a), sample(b));
                let (va, vb) = (vel(a.0), vel(b.0));
                let d = [xa[0] - xb[0], xa[1] - xb[1], xa[2] - xb[2]];
                let u = [va[0] - vb[0], va[1] - vb[1], va[2] - vb[2]];
                dot(d, u) < 0.0
            })
        });
        let up = if converging {
            c.iter().copied().max_by(|&(p, k), &(q, l)| {
                self.rank(p, k)
                    .partial_cmp(&self.rank(q, l))
                    .unwrap()
                    .then(q.cmp(&p))
            })
        } else {
            c.iter().copied().max_by(|&a, &b| {
                dot(sample(a), x)
                    .total_cmp(&dot(sample(b), x))
                    .then(b.0.cmp(&a.0))
            })
        };
        (up, converging)
    }

    /// Advance by `dt` \[Myr\]: move, age, then the rules.
    pub fn step(&mut self, dt: f64) {
        for pl in &mut self.plates {
            pl.rot = matmul(&rotation(pl.pole, pl.omega * dt), &pl.rot);
            for (c, &o) in pl.crust.iter_mut().zip(&pl.owned) {
                if o {
                    c.age += dt;
                }
            }
        }
        self.time += dt;
        self.steps += 1;
        if self.boundary_rules {
            self.last_rounds = 0;
            while self.last_rounds < MAX_RULE_ROUNDS && self.apply_rules() {
                self.last_rounds += 1;
            }
            self.record_owners();
        }
    }

    /// One round of the overlap and gap rules; true if anything changed.
    ///
    /// Overlaps: where the plates converge, a plate cell that covers a world cell without being
    /// its owner goes under (removed) unless it owns another world cell: the plate grids are rotated copies of the
    /// world grid, so one plate cell can lie nearest to two world cells, and removing it there
    /// would open a gap beside a cell it still owns.
    fn apply_rules(&mut self) -> bool {
        let cover = self.cover();
        let oc: Vec<(Option<(usize, usize)>, bool)> = cover
            .iter()
            .enumerate()
            .map(|(w, c)| self.upper_conv(w, c))
            .collect();
        let owner: Vec<Option<(usize, usize)>> = oc.iter().map(|o| o.0).collect();
        let used: std::collections::HashSet<(usize, usize)> =
            owner.iter().flatten().copied().collect();
        let mut changed = false;
        for (w, c) in cover.iter().enumerate() {
            let (Some(up), true) = oc[w] else { continue };
            for &(p, k) in c {
                if (p, k) == up || used.contains(&(p, k)) || !self.plates[p].owned[k] {
                    continue;
                }
                let cr = self.plates[p].crust[k];
                let a = self.grid.area[w];
                if cr.continental {
                    if self.plates[up.0].crust[up.1].continental {
                        self.budget.collision_continental_volume += a * cr.thickness;
                    } else {
                        self.budget.subducted_continental_volume += a * cr.thickness;
                    }
                } else {
                    self.budget.subducted_ocean_area += a;
                }
                self.plates[p].owned[k] = false;
                changed = true;
            }
        }
        if changed {
            return true;
        }
        // gaps: new ocean crust on the plate that owned the cell before the step (the plate that
        // moved away from it), if it still has an owned cell within two rings of the plate-grid
        // cell under the gap; else on the nearer plate (plan §5.1): the plate with an owned cell
        // nearest to the gap's centre within those rings, plates equally near taking turns; no
        // plate that near: a later round fills the gap. Keeping the previous owner holds a
        // symmetric ridge in place; the nearer plate alone lets it wander by half a cell a step.
        for w in 0..self.grid.len() {
            if !cover[w].is_empty() {
                continue;
            }
            let x = self.grid.pos[w];
            // per plate the largest dot product with an owned cell nearby
            let near: Vec<Option<f64>> = self
                .plates
                .iter()
                .map(|pl| {
                    let y = pl.to_plate(x);
                    let k0 = self.grid.nearest(y);
                    std::iter::once(&k0)
                        .chain(&self.grid.neighbours[k0])
                        .flat_map(|&k1| {
                            std::iter::once(k1).chain(self.grid.neighbours[k1].iter().copied())
                        })
                        .filter(|&k| pl.owned[k])
                        .map(|k| dot(self.grid.pos[k], y))
                        .max_by(f64::total_cmp)
                })
                .collect();
            let Some(top) = near.iter().flatten().copied().max_by(f64::total_cmp) else {
                continue;
            };
            // plates equally near (to round-off) take turns, by cell and step, so a symmetric
            // ridge accretes on both sides
            let tied: Vec<usize> = (0..near.len())
                .filter(|&p| near[p].is_some_and(|d| top - d <= TIE_TOL))
                .collect();
            let prev = self.world_owner[w];
            let p = if prev < near.len() && near[prev].is_some() {
                prev
            } else {
                tied[(w + self.steps) % tied.len()]
            };
            let pl = &mut self.plates[p];
            let k = self.grid.nearest(pl.to_plate(self.grid.pos[w]));
            if !pl.owned[k] {
                pl.crust[k] = Crust {
                    continental: false,
                    thickness: NEW_OCEAN_CRUST_THICKNESS,
                    age: 0.0,
                };
                self.budget.new_ocean_area += self.grid.area[w];
                pl.owned[k] = true;
                changed = true;
            }
        }
        changed
    }

    /// Order of crusts in an overlap: continental above oceanic; then younger above older; then
    /// thicker above thinner.
    fn rank(&self, p: usize, k: usize) -> (u8, f64, f64) {
        let c = self.plates[p].crust[k];
        (u8::from(c.continental), -c.age, c.thickness)
    }

    /// The present moment on the world grid (each world cell's owner).
    pub fn moment(&self) -> Moment {
        let owners = self.owners();
        let n = self.grid.len();
        let mut m = Moment {
            owner: vec![usize::MAX; n],
            continental: vec![false; n],
            age: vec![f64::NAN; n],
            depth: vec![f64::NAN; n],
            elevation: vec![f64::NAN; n],
            sea_level: 0.0,
        };
        for (w, o) in owners.iter().enumerate() {
            if let Some((p, k)) = *o {
                let cr = self.plates[p].crust[k];
                m.owner[w] = p;
                m.continental[w] = cr.continental;
                m.age[w] = cr.age;
                if !cr.continental {
                    m.depth[w] = depth_age(cr.age);
                }
            }
        }
        let z = self.heights(&owners);
        let (zf, af): (Vec<f64>, Vec<f64>) = z
            .iter()
            .zip(&self.grid.area)
            .filter(|(z, _)| z.is_finite())
            .map(|(z, a)| (*z, *a))
            .unzip();
        m.sea_level = sea_level(&zf, &af, self.ocean_volume);
        for (e, z) in m.elevation.iter_mut().zip(&z) {
            *e = z - m.sea_level;
        }
        m
    }
}
