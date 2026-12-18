//! Drawn fine detail (`docs/plans/fine-detail.md`, work order step 2): clouds and rain inside
//! the model cells, **invented**, that agree with the model's numbers. Display only.
//!
//! The model knows one number per cell (about 300 km at T42). This module draws a finer
//! picture for the live planet view ("Now") under the seven rules of the plan, section 2:
//!
//! 1. **Cell means are kept**: cover, rain and cloud water, averaged over a model cell (the
//!    equal-area points of [`DetailGrid`]), equal the model's value to 1e-6 relative. No wind
//!    or pressure detail is drawn, so theirs is zero.
//! 2. **One hidden pattern** g for everything: cloud where g + d > 0, rain where g is higher
//!    still, cloud water thickest where g is largest; rain falls inside the drawn cloud.
//! 3. **It moves with the model's wind** (850 hPa), and small features live shorter than
//!    large ones: an octave of wavelength λ lives τ = 1 day · (λ / 1000 km)^(2/3).
//! 4. **Same world, seed and time give the same picture**, also after a jump in time: no
//!    state is carried; each octave is the sum of two copies half a lifetime apart, each
//!    carried by the wind from its birth and faded by sin(π age), so any time is computed
//!    directly.
//! 5. **No places, only conditions**: the noise lives in 3-D coordinates on the sphere (no
//!    seam at any longitude, no bunching at the poles); nothing depends on latitude,
//!    longitude or "Earth". Scales come from the model grid and the planet's radius.
//! 6. **Nothing the model contradicts**: no cloud where the model cell has none, no rain
//!    where it has none; a dry planet (no cover, no rain) gets no detail.
//! 7. **It never goes back** into the model, a score, a climate class or a station value:
//!    only the viewer's "Now" view calls this module (checked by a test that scans the
//!    sources).
//!
//! Cells that rain without cloud: in the weather stream they have two causes (measured on
//! the T42 explorer, entry of 2026-12-17 in `docs/progress.md`): the cover `clt` of a step
//! comes from the radiation, which uses the clouds of the step before (about 5 % of such
//! cell-samples over a month), and the model's large-scale condensation rains from saturated
//! low layers that get no cloud under the Slingo low-cloud rules (the lowest layer, or sinking
//! air at σ ≥ 0.8; about 95 %). The first is
//! removed by drawing with `clt_now` (the cover of the same step's clouds) where the run has
//! it. The second is the model's own: such a cell is drawn with rain shaped by the same
//! pattern but no cloud, as the model has it (rule 6 forbids drawing cloud the model
//! does not have).
//!
//! The method and its constants are those of the prototype `tools/detail_prototype.py`
//! (same noise, same hash, same fits); the constants marked "by eye" are not calibrated
//! (work order step 6 calibrates them once, on Earth).

use crate::grid::GaussianGrid;
use rayon::prelude::*;

/// Roughness: amplitude of an octave ∝ λ^H (by eye; 1/3, a k^(−5/3) spectrum, looks too grainy).
pub const H: f64 = 0.6;
/// Longest drawn wavelength, in model cells (π / nlat).
pub const L0: f64 = 4.0;
/// Lifetime of a pattern 1000 km across \[s\]; shorter ones live ∝ λ^(2/3).
pub const TAU0: f64 = 86400.0;
/// Largest share of the cloudy area that rains (by eye).
pub const RAIN_SHARE: f64 = 0.4;
/// Cell-mean rain \[mm/day\] at which that share is reached (by eye).
pub const RAIN_FULL: f64 = 20.0;
/// How much more cloud water stands over a cell's heaviest rain than over no rain (by eye).
const RAIN_THICK: f64 = 3.0;
/// Where rain ends next to a dry cell (by eye): rain is kept where g + d + EDGE_SLOPE (t −
/// EDGE_MID) > 0 (g + d: the cloud's field), t falling from 1 to 0 across the half cell next to
/// the dry cell; EDGE_SOFT is the softness of that edge in units of g.
const EDGE_SLOPE: f64 = 8.0;
const EDGE_MID: f64 = 0.4;
const EDGE_SOFT: f64 = 0.5;
/// What the edge leaves of the rain's shape at least, so that a cell whose shape the edge would
/// remove entirely keeps it (else `close` would fill the cell evenly, cloud or not).
const EDGE_FLOOR: f64 = 1e-3;
/// Drawn cover, as a share of the cell's largest, below which no rain falls, and above which the
/// cloud does not limit it (by eye).
const GATE_LOW: f64 = 0.05;
const GATE_HIGH: f64 = 0.2;
/// The factor of a cell that has a target but no shape to scale (see `fit_factor`); finite in
/// f32, so that the shader's 0 · k stays 0.
const EMPTY_K: f64 = 1e30;
/// Softness of the cloud edge, in units of g.
const SOFT: f64 = 0.25;
/// Weak drizzle term, so that every cloudy cell can carry its rain without a block.
const DRIZZLE: f64 = 0.01;

/// The points inside the model cells: `sub` × `sub` per cell, of equal area (rows equally
/// spaced in μ = sin φ between the edges of the Gaussian cell, columns equally spaced in
/// longitude), so a cell mean is the plain mean of its points. Fine rows north to south,
/// columns from the western edge of cell 0 (longitude −Δλ/2) eastward.
pub struct DetailGrid {
    /// Bends of the cell borders: a cell's drawn region is its straight cell moved by them.
    pub bends: Vec<Twist>,
    pub nlat: usize,
    pub nlon: usize,
    pub sub: usize,
    /// μ of the fine rows, north to south.
    pub fine_mu: Vec<f64>,
    /// Longitude of the fine columns \[rad\].
    pub fine_lon: Vec<f64>,
    /// μ of the cell centres (the Gaussian latitudes), north to south.
    pub mu_centres: Vec<f64>,
    /// μ of the cell edges, from 1 (north pole) to −1, `nlat + 1` values.
    pub mu_edges: Vec<f64>,
    // linear interpolation between cell centres: row (j0, weight) and column (i0, weight)
    j0: Vec<usize>,
    wj: Vec<f64>,
    i0: Vec<usize>,
    wi: Vec<f64>,
}

/// One bend of the cell borders: a turn about `axis` by `amp` sin(`k` s + `phase`), s = axis · x.
/// It keeps s and every area, and turning back by the same angle undoes it exactly.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Twist {
    pub axis: [f64; 3],
    pub amp: f64,
    pub k: f64,
    pub phase: f64,
}

impl Twist {
    fn turn(&self, x: [f64; 3], back: bool) -> [f64; 3] {
        let a = &self.axis;
        let d = a[0] * x[0] + a[1] * x[1] + a[2] * x[2];
        let t = self.amp * (self.k * d + self.phase).sin();
        let (s, c) = (if back { -t } else { t }).sin_cos();
        let k = [
            a[1] * x[2] - a[2] * x[1],
            a[2] * x[0] - a[0] * x[2],
            a[0] * x[1] - a[1] * x[0],
        ];
        [0, 1, 2].map(|i| x[i] * c + k[i] * s + a[i] * d * (1.0 - c))
    }
}

/// Bends of the cell borders, per size: (wavelength, displacement of one bend) in cell widths, by eye.
const BENDS: [(f64, f64); 3] = [(3.0, 0.16), (1.2, 0.07), (0.5, 0.03)];
/// Bends per size, about axes drawn at random on the sphere (no special place or direction).
const BENDS_EACH: usize = 6;

fn bends(nlat: usize) -> Vec<Twist> {
    let cell = std::f64::consts::PI / nlat as f64;
    let mut out = Vec::new();
    for (o, &(wave, amp)) in BENDS.iter().enumerate() {
        for i in 0..BENDS_EACH {
            let u = |c: i64| hash([o as i64, i as i64, c], 77) as f64 / 2f64.powi(32);
            let (z, l) = (2.0 * u(0) - 1.0, std::f64::consts::TAU * u(1));
            let r = (1.0 - z * z).sqrt();
            out.push(Twist {
                axis: [r * l.cos(), r * l.sin(), z],
                amp: amp * cell,
                k: std::f64::consts::TAU / (wave * cell),
                phase: std::f64::consts::TAU * u(2),
            });
        }
    }
    out
}

impl DetailGrid {
    /// Where the point `x` of the straight cells lies on the planet.
    pub fn bend(&self, x: [f64; 3]) -> [f64; 3] {
        self.bends.iter().fold(x, |x, t| t.turn(x, false))
    }

    /// [`DetailGrid::bend`] of many points at once, in place (the same values; faster, as the
    /// turns of different points overlap in the processor).
    pub fn bend_all(&self, xs: &mut [[f64; 3]]) {
        for t in &self.bends {
            for x in xs.iter_mut() {
                *x = t.turn(*x, false);
            }
        }
    }

    /// The point of the straight cells that lies at the planet's point `x`.
    pub fn unbend(&self, x: [f64; 3]) -> [f64; 3] {
        self.bends.iter().rev().fold(x, |x, t| t.turn(x, true))
    }

    /// With straight cell borders (for comparison).
    pub fn straight(grid: &GaussianGrid, sub: usize) -> Self {
        DetailGrid {
            bends: Vec::new(),
            ..Self::new(grid, sub)
        }
    }

    pub fn new(grid: &GaussianGrid, sub: usize) -> Self {
        let (nlat, nlon) = (grid.nlat, grid.nlon);
        let sub = sub.max(1);
        // cell edges in μ from the north pole: 1 − cumulative weights
        let mut edges = vec![1.0];
        for j in 0..nlat {
            let e = edges[j] - grid.weights[j];
            edges.push(e);
        }
        let mut fine_mu = Vec::with_capacity(nlat * sub);
        for j in 0..nlat {
            for s in 0..sub {
                fine_mu.push(edges[j] + (edges[j + 1] - edges[j]) * (s as f64 + 0.5) / sub as f64);
            }
        }
        let dl = std::f64::consts::TAU / nlon as f64;
        let fine_lon: Vec<f64> = (0..nlon * sub)
            .map(|i| (i as f64 + 0.5) / sub as f64 * dl - 0.5 * dl)
            .collect();
        // row position in units of cell rows (clamped to the outermost centres)
        let (mut j0, mut wj) = (Vec::new(), Vec::new());
        for &m in &fine_mu {
            let k = grid.mu.partition_point(|&c| c > m); // first centre south of m
            let (j, w) = if k == 0 {
                (0, 0.0)
            } else if k >= nlat {
                (nlat - 2, 1.0)
            } else {
                (k - 1, (grid.mu[k - 1] - m) / (grid.mu[k - 1] - grid.mu[k]))
            };
            j0.push(j.min(nlat.saturating_sub(2)));
            wj.push(w);
        }
        let (mut i0, mut wi) = (Vec::new(), Vec::new());
        for &l in &fine_lon {
            let c = l / dl;
            let f = c.floor();
            i0.push((f as i64).rem_euclid(nlon as i64) as usize);
            wi.push(c - f);
        }
        DetailGrid {
            bends: bends(nlat),
            nlat,
            nlon,
            sub,
            fine_mu,
            fine_lon,
            mu_centres: grid.mu.clone(),
            mu_edges: edges,
            j0,
            wj,
            i0,
            wi,
        }
    }

    /// Where a point (μ = sin φ, longitude \[rad\]) lies: its cell, the interpolation between
    /// cell centres of [`DetailGrid::smooth`] and its place in the cell of
    /// [`DetailGrid::smooth_min`]. At the fine points it gives exactly what those use, so the
    /// drawing can be evaluated anywhere (the viewer's shader does the same per pixel).
    pub fn locate(&self, mu: f64, lon: f64) -> Loc {
        let (nlat, nlon) = (self.nlat, self.nlon);
        let dl = std::f64::consts::TAU / nlon as f64;
        let lon = (lon + 0.5 * dl).rem_euclid(std::f64::consts::TAU) - 0.5 * dl;
        let k = self.mu_centres.partition_point(|&c| c > mu);
        let (j0, wj) = if k == 0 {
            (0, 0.0)
        } else if k >= nlat {
            (nlat - 2, 1.0)
        } else {
            let c = &self.mu_centres;
            (k - 1, (c[k - 1] - mu) / (c[k - 1] - c[k]))
        };
        let c = lon / dl;
        let f = c.floor();
        let x = (lon + 0.5 * dl) / dl;
        let j = self
            .mu_edges
            .partition_point(|&e| e >= mu)
            .saturating_sub(1)
            .min(nlat - 1);
        let e = &self.mu_edges;
        Loc {
            j,
            i: (x.floor() as i64).rem_euclid(nlon as i64) as usize,
            j0: j0.min(nlat.saturating_sub(2)),
            wj,
            i0: (f as i64).rem_euclid(nlon as i64) as usize,
            wi: c - f,
            py: 2.0 * (e[j] - mu) / (e[j] - e[j + 1]) - 1.0,
            px: 2.0 * (x - x.floor()) - 1.0,
        }
    }

    /// Where the planet's point (μ, λ) is drawn from: its place in the straight cells (the
    /// cell and the interpolation weights), through the bends undone.
    pub fn loc_at(&self, mu: f64, lon: f64) -> Loc {
        if self.bends.is_empty() {
            return self.locate(mu, lon);
        }
        let c0 = (1.0 - mu * mu).max(0.0).sqrt();
        let y = self.unbend([c0 * lon.cos(), c0 * lon.sin(), mu]);
        self.locate(y[2].clamp(-1.0, 1.0), y[1].atan2(y[0]))
    }

    /// The model cell (j · nlon + i) drawn at each texel centre of a `w` × `h` latitude-longitude
    /// texture (rows from 90° southward, columns from −180° eastward; texel (x, y) at
    /// lat = 90 − (y + ½) 180 / h, lon = (x + ½) 360 / w − 180 degrees), worked out in f64 as
    /// [`Detail::eval_at`] does. The viewer's GPU takes the cell from it: in f32 it would put
    /// points within about 1e-6 rad of a bent cell border into the neighbouring cell.
    pub fn cell_map(&self, w: usize, h: usize) -> Vec<f32> {
        (0..w * h)
            .into_par_iter()
            .map(|p| {
                let (y, x) = (p / w, p % w);
                let lat = 90.0 - (y as f64 + 0.5) / h as f64 * 180.0;
                let lon = (x as f64 + 0.5) / w as f64 * 360.0 - 180.0;
                let l = self.loc_at(lat.to_radians().sin(), lon.to_radians());
                (l.j * self.nlon + l.i) as f32
            })
            .collect()
    }

    /// [`DetailGrid::smooth`] at one point.
    pub fn smooth_at(&self, l: &Loc, f: &[f64]) -> f64 {
        let nlon = self.nlon;
        let (j, w) = (l.j0, l.wj);
        let j1 = (j + 1).min(self.nlat - 1);
        let (a, b, t) = (l.i0, (l.i0 + 1) % nlon, l.wi);
        let up = f[j * nlon + a] * (1.0 - t) + f[j * nlon + b] * t;
        let dn = f[j1 * nlon + a] * (1.0 - t) + f[j1 * nlon + b] * t;
        up * (1.0 - w) + dn * w
    }

    /// The value of [`DetailGrid::smooth_min`] at a pole (row `j` beyond the first or last): the
    /// mean of the whole polar row, since all its cells meet there (question 90). The smallest
    /// would leave a dry hole at the pole; a cell still never uses more than its own value.
    fn pole_min(&self, f: &[f64], j: i64) -> f64 {
        let r = j.clamp(0, self.nlat as i64 - 1) as usize;
        let row = &f[r * self.nlon..(r + 1) * self.nlon];
        // cells without a shape to scale (EMPTY_K) have no say
        let (s, n) = row
            .iter()
            .filter(|&&x| x < EMPTY_K)
            .fold((0.0, 0), |(s, n), &x| (s + x, n + 1));
        if n > 0 {
            s / n as f64
        } else {
            f64::INFINITY
        }
    }

    /// [`DetailGrid::smooth_min`] at one point.
    pub fn smooth_min_at(&self, l: &Loc, f: &[f64]) -> f64 {
        let (nlat, nlon) = (self.nlat, self.nlon);
        let at = |j: i64, i: i64| -> f64 {
            if j < 0 || j >= nlat as i64 {
                return self.pole_min(f, j);
            }
            f[j as usize * nlon + i.rem_euclid(nlon as i64) as usize]
        };
        let (j, i) = (l.j as i64, l.i as i64);
        let (dj, wy) = (if l.py < 0.0 { -1 } else { 1 }, l.py.abs());
        let (di, wx) = (if l.px < 0.0 { -1 } else { 1 }, l.px.abs());
        let own = at(j, i);
        let (ns, ew) = (own.min(at(j + dj, i)), own.min(at(j, i + di)));
        let corner = ns.min(ew).min(at(j + dj, i + di));
        (own * (1.0 - wx) + ew * wx) * (1.0 - wy) + (ns * (1.0 - wx) + corner * wx) * wy
    }

    /// Fine points: rows × columns.
    pub fn shape(&self) -> (usize, usize) {
        (self.nlat * self.sub, self.nlon * self.sub)
    }

    pub fn len(&self) -> usize {
        self.nlat * self.nlon * self.sub * self.sub
    }

    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }

    /// Cell values (rows north to south) interpolated linearly to the fine points.
    pub fn smooth(&self, f: &[f64]) -> Vec<f64> {
        let (rows, cols) = self.shape();
        let nlon = self.nlon;
        let mut out = vec![0.0; rows * cols];
        out.par_chunks_mut(cols).enumerate().for_each(|(r, row)| {
            let (j, w) = (self.j0[r], self.wj[r]);
            let j1 = (j + 1).min(self.nlat - 1);
            for (c, o) in row.iter_mut().enumerate() {
                let (a, b, t) = (self.i0[c], (self.i0[c] + 1) % nlon, self.wi[c]);
                let up = f[j * nlon + a] * (1.0 - t) + f[j * nlon + b] * t;
                let dn = f[j1 * nlon + a] * (1.0 - t) + f[j1 * nlon + b] * t;
                *o = up * (1.0 - w) + dn * w;
            }
        });
        out
    }

    /// Cell values interpolated linearly between the cell centres and the cells' edges and corners,
    /// where the value is the smallest of the cells that meet there. Continuous, and nowhere in a
    /// cell larger than the cell's own value.
    pub fn smooth_min(&self, f: &[f64]) -> Vec<f64> {
        let (s, nlat, nlon) = (self.sub, self.nlat, self.nlon);
        let (rows, cols) = self.shape();
        let at = |j: i64, i: i64| -> f64 {
            if j < 0 || j >= nlat as i64 {
                return self.pole_min(f, j);
            }
            f[j as usize * nlon + i.rem_euclid(nlon as i64) as usize]
        };
        // place in the cell from its centre, in half cells: -1 at one edge, 1 at the other
        let place = |p: usize| 2.0 * ((p % s) as f64 + 0.5) / s as f64 - 1.0;
        let mut out = vec![0.0; rows * cols];
        out.par_chunks_mut(cols).enumerate().for_each(|(r, row)| {
            let (j, y) = ((r / s) as i64, place(r));
            let (dj, wy) = (if y < 0.0 { -1 } else { 1 }, y.abs());
            for (c, o) in row.iter_mut().enumerate() {
                let (i, x) = ((c / s) as i64, place(c));
                let (di, wx) = (if x < 0.0 { -1 } else { 1 }, x.abs());
                let own = at(j, i);
                let (ns, ew) = (own.min(at(j + dj, i)), own.min(at(j, i + di)));
                let corner = ns.min(ew).min(at(j + dj, i + di));
                *o = (own * (1.0 - wx) + ew * wx) * (1.0 - wy)
                    + (ns * (1.0 - wx) + corner * wx) * wy;
            }
        });
        out
    }

    /// Means over the model cells of a fine field.
    pub fn mean(&self, f: &[f64]) -> Vec<f64> {
        let (s, nlon, cols) = (self.sub, self.nlon, self.nlon * self.sub);
        let mut m = vec![0.0; self.nlat * nlon];
        let n = (s * s) as f64;
        // one model row per task; inside it the same order of sums as a plain loop
        m.par_chunks_mut(nlon).enumerate().for_each(|(j, mrow)| {
            for row in f[j * s * cols..(j + 1) * s * cols].chunks(cols) {
                for (c, &x) in row.iter().enumerate() {
                    mrow[c / s] += x;
                }
            }
            mrow.iter_mut().for_each(|x| *x /= n);
        });
        m
    }

    /// [`DetailGrid::mean`] of `fx(p, smooth(f)[p])` over the fine points p, without making the
    /// fine fields: the same values summed in the same order, so bit for bit
    /// `mean(&fx(smooth(f)))` (test `fused_means_are_exact`). For the fits' loops.
    pub fn mean_smooth(&self, f: &[f64], fx: impl Fn(usize, f64) -> f64 + Sync) -> Vec<f64> {
        let (s, nlon, cols) = (self.sub, self.nlon, self.nlon * self.sub);
        let mut m = vec![0.0; self.nlat * nlon];
        let n = (s * s) as f64;
        m.par_chunks_mut(nlon).enumerate().for_each(|(jm, mrow)| {
            for r in jm * s..(jm + 1) * s {
                // as `smooth`
                let (j, w) = (self.j0[r], self.wj[r]);
                let j1 = (j + 1).min(self.nlat - 1);
                for c in 0..cols {
                    let (a, b, t) = (self.i0[c], (self.i0[c] + 1) % nlon, self.wi[c]);
                    let up = f[j * nlon + a] * (1.0 - t) + f[j * nlon + b] * t;
                    let dn = f[j1 * nlon + a] * (1.0 - t) + f[j1 * nlon + b] * t;
                    mrow[c / s] += fx(r * cols + c, up * (1.0 - w) + dn * w);
                }
            }
            mrow.iter_mut().for_each(|x| *x /= n);
        });
        m
    }

    /// [`DetailGrid::mean`] of `fx(p, smooth_min(f)[p])`, as [`DetailGrid::mean_smooth`]: bit for
    /// bit `mean(&fx(smooth_min(f)))`.
    pub fn mean_smooth_min(&self, f: &[f64], fx: impl Fn(usize, f64) -> f64 + Sync) -> Vec<f64> {
        let (s, nlat, nlon, cols) = (self.sub, self.nlat, self.nlon, self.nlon * self.sub);
        let at = |j: i64, i: i64| -> f64 {
            if j < 0 || j >= nlat as i64 {
                return self.pole_min(f, j);
            }
            f[j as usize * nlon + i.rem_euclid(nlon as i64) as usize]
        };
        let place = |p: usize| 2.0 * ((p % s) as f64 + 0.5) / s as f64 - 1.0;
        let mut m = vec![0.0; nlat * nlon];
        let n = (s * s) as f64;
        m.par_chunks_mut(nlon).enumerate().for_each(|(jm, mrow)| {
            for r in jm * s..(jm + 1) * s {
                // as `smooth_min`
                let (j, y) = ((r / s) as i64, place(r));
                let (dj, wy) = (if y < 0.0 { -1 } else { 1 }, y.abs());
                for c in 0..cols {
                    let (i, x) = ((c / s) as i64, place(c));
                    let (di, wx) = (if x < 0.0 { -1 } else { 1 }, x.abs());
                    let own = at(j, i);
                    let (ns, ew) = (own.min(at(j + dj, i)), own.min(at(j, i + di)));
                    let corner = ns.min(ew).min(at(j + dj, i + di));
                    let v = (own * (1.0 - wx) + ew * wx) * (1.0 - wy)
                        + (ns * (1.0 - wx) + corner * wx) * wy;
                    mrow[c / s] += fx(r * cols + c, v);
                }
            }
            mrow.iter_mut().for_each(|x| *x /= n);
        });
        m
    }

    /// Largest value in each model cell of a fine field.
    pub fn top(&self, f: &[f64]) -> Vec<f64> {
        let (s, nlon, cols) = (self.sub, self.nlon, self.nlon * self.sub);
        let mut m = vec![f64::NEG_INFINITY; self.nlat * nlon];
        for (p, &x) in f.iter().enumerate() {
            let k = (p / cols / s) * nlon + (p % cols) / s;
            m[k] = m[k].max(x);
        }
        m
    }

    /// A cell value at every fine point of its cell.
    pub fn spread(&self, f: &[f64]) -> Vec<f64> {
        let (s, nlon, cols) = (self.sub, self.nlon, self.nlon * self.sub);
        (0..self.len())
            .map(|p| f[(p / cols / s) * nlon + (p % cols) / s])
            .collect()
    }

    /// Unit position vectors of the fine points (where they are drawn on the planet, bent).
    pub fn positions(&self) -> Vec<[f64; 3]> {
        let cols = self.fine_lon.len();
        let mut out = vec![[0.0; 3]; self.len()];
        out.par_chunks_mut(cols).enumerate().for_each(|(r, row)| {
            let m = self.fine_mu[r];
            let c = (1.0 - m * m).max(0.0).sqrt();
            for (x, &l) in row.iter_mut().zip(&self.fine_lon) {
                *x = [c * l.cos(), c * l.sin(), m];
            }
            self.bend_all(row);
        });
        out
    }

    /// The model's wind (u eastward, v northward, cell values \[m/s\]) at the fine points `pos`
    /// (from [`DetailGrid::positions`]) as 3-D vectors \[m/s\].
    pub fn velocities(&self, pos: &[[f64; 3]], u: &[f64], v: &[f64]) -> Vec<[f64; 3]> {
        let (us, vs) = (self.smooth(u), self.smooth(v));
        pos.par_iter()
            .enumerate()
            .map(|(p, &x)| {
                // the wind's east and north at the drawn place of the point
                let (east, north) = east_north(x);
                [0, 1, 2].map(|i| us[p] * east[i] + vs[p] * north[i])
            })
            .collect()
    }
}

/// Unit vectors to the east and north at `x` (at a pole: along longitude 0).
fn east_north(x: [f64; 3]) -> ([f64; 3], [f64; 3]) {
    let c = (x[0] * x[0] + x[1] * x[1]).sqrt();
    let (cl, sl) = if c > 0.0 {
        (x[0] / c, x[1] / c)
    } else {
        (1.0, 0.0)
    };
    ([-sl, cl, 0.0], [-x[2] * cl, -x[2] * sl, c])
}

/// Where a point lies on the model grid ([`DetailGrid::locate`]).
#[derive(Clone, Copy, Debug)]
pub struct Loc {
    /// Its cell (row north to south, column).
    pub j: usize,
    pub i: usize,
    j0: usize,
    wj: f64,
    i0: usize,
    wi: f64,
    /// Place in the cell from its centre, in half cells (−1 at the northern or western edge).
    py: f64,
    px: f64,
}

/// One copy of one octave of the pattern at one time: the noise seed, the weight (amplitude ·
/// fade · normalisation), `back` = (age − ½) τ / radius \[s/m\] (times the wind, how far the
/// copy has moved on the unit sphere since the middle of its life), and the lattice scale and
/// offset. The viewer's shader gets these as uniforms, so it draws the
/// same pattern without doing the time arithmetic in single precision.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Wave {
    pub seed: u32,
    pub fade: f64,
    pub back: f64,
    pub scale: f64,
    pub off: f64,
}

/// The copies of the octaves `octs` at `time` \[s\] for a planet of `radius` \[m\].
pub fn waves(octs: &[(f64, f64, f64)], radius: f64, time: f64, seed: u32) -> Vec<Wave> {
    let var: f64 = octs.iter().map(|o| o.1 * o.1).sum();
    let norm = 1.0 / var.sqrt().max(1e-300);
    let mut out = Vec::with_capacity(2 * octs.len());
    for (k, &(wave, amp, tau)) in octs.iter().enumerate() {
        for copy in 0..2u32 {
            let x = time / tau + 0.5 * copy as f64;
            let birth = x.floor();
            let age = x - birth;
            out.push(Wave {
                seed: seed
                    .wrapping_add((birth as i64 as u32).wrapping_mul(4))
                    .wrapping_add(copy)
                    .wrapping_add(1009 * k as u32),
                fade: amp * (std::f64::consts::PI * age).sin() * norm,
                back: (age - 0.5) * tau / radius,
                scale: 2.0 / wave,
                off: 17.3 * k as f64,
            });
        }
    }
    out
}

/// The pattern at one point `r` (unit vector) moving with `v` (\[m/s\], 3-D).
pub fn pattern_at(r: [f64; 3], v: [f64; 3], waves: &[Wave]) -> f64 {
    let mut g = 0.0;
    for w in waves {
        let mut p = [
            r[0] - v[0] * w.back,
            r[1] - v[1] * w.back,
            r[2] - v[2] * w.back,
        ];
        let n = (p[0] * p[0] + p[1] * p[1] + p[2] * p[2]).sqrt();
        for x in &mut p {
            *x = *x / n * w.scale + w.off;
        }
        g += w.fade * noise3(p, w.seed);
    }
    g
}

/// 32-bit hash of an integer lattice point and a seed (the prototype's, wrapping u32).
fn hash(q: [i64; 3], seed: u32) -> u32 {
    let mut h = (q[0] as u32).wrapping_mul(73_856_093)
        ^ (q[1] as u32).wrapping_mul(19_349_663)
        ^ (q[2] as u32).wrapping_mul(83_492_791)
        ^ seed.wrapping_mul(2_654_435_761);
    h = (h ^ (h >> 15)).wrapping_mul(0x2C1B_3C6D);
    h = (h ^ (h >> 12)).wrapping_mul(0x297A_2D39);
    h ^ (h >> 15)
}

/// Value noise on the integer lattice of 3-D space, about zero mean, in [−1, 1);
/// deterministic in (p, seed). Quintic fade between the eight corners.
pub fn noise3(p: [f64; 3], seed: u32) -> f64 {
    let i = [p[0].floor(), p[1].floor(), p[2].floor()];
    let mut f = [p[0] - i[0], p[1] - i[1], p[2] - i[2]];
    for x in &mut f {
        *x = *x * *x * *x * (*x * (*x * 6.0 - 15.0) + 10.0);
    }
    let i = [i[0] as i64, i[1] as i64, i[2] as i64];
    let mut out = 0.0;
    for c in 0..8u32 {
        let d = [c & 1, (c >> 1) & 1, (c >> 2) & 1];
        let q = [i[0] + d[0] as i64, i[1] + d[1] as i64, i[2] + d[2] as i64];
        let mut w = 1.0;
        for k in 0..3 {
            w *= if d[k] == 1 { f[k] } else { 1.0 - f[k] };
        }
        out += w * (hash(q, seed) as f64 / 2f64.powi(31) - 1.0);
    }
    out
}

/// The octaves of the pattern on a grid of `nlat` model rows drawn `sub` times finer:
/// (wavelength \[rad\], amplitude, lifetime \[s\]) for a planet of `radius` \[m\].
pub fn octaves(nlat: usize, sub: usize, radius: f64) -> Vec<(f64, f64, f64)> {
    let cell = std::f64::consts::PI / nlat as f64;
    let mut wave = L0 * cell;
    let mut out = Vec::new();
    while wave > 1.9 * cell / sub as f64 {
        out.push((
            wave,
            wave.powf(H),
            TAU0 * (wave * radius / 1e6).powf(2.0 / 3.0),
        ));
        wave /= 2.0;
    }
    out
}

/// The hidden pattern g at points `pos` (unit vectors) moving with `vel` (\[m/s\], 3-D), at
/// `time` \[s\]: the octaves of [`octaves`], each the sum of two copies half a lifetime
/// apart, carried by the wind from their birth and faded by sin(π age). Unit variance of
/// the octave sum (by construction, not by measuring).
pub fn pattern(
    pos: &[[f64; 3]],
    vel: &[[f64; 3]],
    octs: &[(f64, f64, f64)],
    radius: f64,
    time: f64,
    seed: u32,
) -> Vec<f64> {
    let w = waves(octs, radius, time, seed);
    pos.par_iter()
        .zip(vel)
        .map(|(r, v)| pattern_at(*r, *v, &w))
        .collect()
}

/// One moment of the model in its cells (rows north to south), the input of [`draw`].
pub struct CellWeather<'a> {
    /// Cloud cover \[0–1\] (`clt_now` where the run has it, else `clt`).
    pub cover: &'a [f64],
    /// Precipitation \[mm/day\].
    pub rain: &'a [f64],
    /// Grid-mean condensed water path (any unit), where the run has it.
    pub water: Option<&'a [f64]>,
    /// Wind at 850 hPa \[m/s\].
    pub u: &'a [f64],
    pub v: &'a [f64],
}

/// The drawn detail at the fine points of a [`DetailGrid`] (rows north to south).
#[derive(Clone)]
pub struct Detail {
    /// The hidden pattern g.
    pub g: Vec<f64>,
    /// Cloud cover \[0–1\], cell means exact at the fine points.
    pub cover: Vec<f64>,
    /// Rain \[mm/day\]: as [`draw`] makes it, cell means exact at the fine points; after
    /// [`Detail::settle`], over each cell's region instead (the fine points' means then differ).
    pub rain: Vec<f64>,
    /// Cloud water path (the input's unit), None without input; cell means as for `rain`.
    pub water: Option<Vec<f64>>,
    /// Cover and rain before the last correction (for the plan's 30 % stop rule).
    pub cover_first: Vec<f64>,
    pub rain_first: Vec<f64>,
    /// The cell values and pattern waves that reproduce this drawing anywhere.
    pub cells: CellParams,
    pub waves: Vec<Wave>,
    /// The invented storms of this moment (one object each, read by every map: their wind
    /// and pressure, rule 8 of `docs/plans/fine-detail.md`) and their marks on the pattern
    /// ([`storms::swirl_g`]); empty without storms.
    pub storms: storms::StormLayer,
    pub swirls: Vec<storms::Swirl>,
}

/// The drawing at one point: cover \[0–1\], rain \[mm/day\], cloud water (None without input).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct PointDetail {
    pub g: f64,
    pub cover: f64,
    pub rain: f64,
    pub water: Option<f64>,
}

impl Detail {
    /// The drawing at a point (μ = sin φ, longitude \[rad\]), as [`draw`] computes it at its
    /// fine points, from the cell values alone; what the viewer's shader computes per pixel.
    pub fn eval_at(&self, dg: &DetailGrid, mu: f64, lon: f64) -> PointDetail {
        let c0 = (1.0 - mu * mu).max(0.0).sqrt();
        let r = [c0 * lon.cos(), c0 * lon.sin(), mu];
        // the point of the straight cells that is drawn here: it says which cell this is
        let l = dg.loc_at(mu, lon);
        self.eval_loc(dg, r, &l).0
    }

    /// [`Detail::eval_at`] at the planet's point `r`, drawn from `l`; also the cloud water before its
    /// closing factor without the thickening by rain, and the part of it that rain thickens.
    fn eval_loc(&self, dg: &DetailGrid, r: [f64; 3], l: &Loc) -> (PointDetail, f64, f64) {
        let cp = &self.cells;
        let l = *l;
        let k = l.j * dg.nlon + l.i;
        let mut parts = (0.0, 0.0);
        let (us, vs) = (dg.smooth_at(&l, &cp.u), dg.smooth_at(&l, &cp.v));
        let (east, north) = east_north(r);
        let v = [0, 1, 2].map(|i| us * east[i] + vs * north[i]);
        let g = storms::swirl_g(pattern_at(r, v, &self.waves), r, &self.swirls);
        let ds = dg.smooth_at(&l, &cp.d);
        let c_first = ((g + ds) / SOFT + 0.5).clamp(0.0, 1.0);
        let c = cp.cover_a[k] * c_first + cp.cover_b[k];
        let es = dg.smooth_at(&l, &cp.e);
        let t = dg.smooth_min_at(&l, &cp.wet);
        let top = dg.smooth_min_at(&l, &cp.cover_top);
        let gate = if top > 0.0 {
            ((c / top - GATE_LOW) / (GATE_HIGH - GATE_LOW)).clamp(0.0, 1.0)
        } else {
            1.0
        };
        let drizzle = DRIZZLE * (3.0 * g).exp();
        let edge =
            ((g + ds + EDGE_SLOPE * (t - EDGE_MID)) / EDGE_SOFT + 0.5).clamp(EDGE_FLOOR, 1.0);
        let core = (((g + es).max(0.0) + drizzle) * c + drizzle * cp.bare[k]) * edge * gate;
        let rain = cp.rain_a[k] * (core * dg.smooth_min_at(&l, &cp.rain_k)) + cp.rain_b[k];
        let water = (!cp.water_k.is_empty()).then(|| {
            let wet = if cp.rain_top[k] > 0.0 {
                rain / cp.rain_top[k]
            } else {
                0.0
            };
            let (b, t) = water_parts(c, g, cp.water_bare[k]);
            let ks = dg.smooth_min_at(&l, &cp.water_k);
            parts = (b * ks, t * ks);
            cp.water_a[k] * ((b + t * wet) * ks) + cp.water_b[k]
        });
        let p = PointDetail {
            g,
            cover: c,
            rain,
            water,
        };
        (p, parts.0, parts.1)
    }

    /// Close the cell totals of rain and cloud water over each bent cell's whole region, not only
    /// at the fine points (rule 1 of `docs/plans/fine-detail.md`, question 88). [`draw`] closes
    /// them at its `sub` × `sub` points per cell; a pattern's finest wavelength is only about
    /// two of those wide, and rain that peaks between them is not counted there, so the picture
    /// between the points (the viewer's texture, [`Detail::eval_at`]) can be far off the model.
    ///
    /// Each cell with rain is integrated again on [`SETTLE_SUB`]² points (even in latitude and
    /// longitude, weighted by area); where the rain factor this gives differs from the one before
    /// by more than [`SETTLE_STEP`] (a hard cell), on twice as many points per side, up to
    /// [`SETTLE_MAX`]² points. The closing factors of rain (`rain_a`, `rain_top`) and cloud water
    /// (`water_a`) are set from these means. Rain and water are linear in their own cell's factor,
    /// so the means come out exact on the points used, whatever the neighbouring cells do.
    ///
    /// Not changed: cells without rain (their cloud water keeps `draw`'s factor), cells whose rain
    /// is filled evenly, cover, the pattern.
    ///
    /// After it, every field of `self` describes the settled drawing: `rain` and `water` are drawn
    /// again at the fine points from the new factors, and `cells` gives the same values anywhere
    /// ([`Detail::eval_at`]). Their means **at the fine points** are then no longer exactly the
    /// model's (over each cell's region they are, to the accuracy of the integral).
    /// `cover_first` and `rain_first` (before the closing factors) are unchanged.
    pub fn settle(&mut self, dg: &DetailGrid, w: &CellWeather) {
        let n = dg.nlat * dg.nlon;
        let this = &*self;
        let new: Vec<Option<(f64, f64, f64)>> = (0..n)
            .into_par_iter()
            .map(|k| {
                let mut s = SETTLE_SUB;
                let mut last = this.cells.rain_a[k];
                let mut r = this.settle_cell(dg, w, k, s)?;
                while s < SETTLE_MAX && (r.0 - last).abs() > SETTLE_STEP * r.0 {
                    last = r.0;
                    s *= 2;
                    r = this.settle_cell(dg, w, k, s)?;
                }
                Some(r)
            })
            .collect();
        for (k, x) in new.into_iter().enumerate() {
            if let Some((a, top, wa)) = x {
                self.cells.rain_a[k] = a;
                self.cells.rain_top[k] = top;
                if !self.cells.water_a.is_empty() {
                    self.cells.water_a[k] = wa;
                }
            }
        }
        // the fine fields drawn again from the new factors, as `draw` does
        let cp = &self.cells;
        self.rain = apply(dg, &self.rain_first, &cp.rain_a, &cp.rain_b);
        if let Some(water) = &mut self.water {
            let ks = dg.smooth_min(&cp.water_k);
            let (s, nlon, cols) = (dg.sub, dg.nlon, dg.nlon * dg.sub);
            let (g, c, r) = (&self.g, &self.cover, &self.rain);
            water.par_iter_mut().enumerate().for_each(|(p, x)| {
                let k = (p / cols / s) * nlon + (p % cols) / s;
                let (b, t) = water_parts(c[p], g[p], cp.water_bare[k]);
                let wet = if cp.rain_top[k] > 0.0 {
                    r[p] / cp.rain_top[k]
                } else {
                    0.0
                };
                *x = cp.water_a[k] * ((b + t * wet) * ks[p]) + cp.water_b[k];
            });
        }
    }

    /// [`Detail::settle`] for cell `k` on `sub` × `sub` points: the new (`rain_a`, `rain_top`,
    /// `water_a`), or None to keep the cell as it is.
    fn settle_cell(
        &self,
        dg: &DetailGrid,
        w: &CellWeather,
        k: usize,
        sub: usize,
    ) -> Option<(f64, f64, f64)> {
        let cp = &self.cells;
        let rain = w.rain[k].max(0.0);
        // dry cells, and cells whose rain is filled evenly (no pattern to integrate)
        if rain <= 0.0 || cp.rain_a[k] <= 0.0 {
            return None;
        }
        let nlon = dg.nlon;
        let (j, i) = (k / nlon, k % nlon);
        let (e0, e1) = (dg.mu_edges[j], dg.mu_edges[j + 1]);
        let dl = std::f64::consts::TAU / nlon as f64;
        // sums of rain, of the cloud water's part without rain, and of its rain part times rain
        // (b + t · rain / top, both before the water's factor); the largest rain
        // points even in latitude and longitude, each weighted by its area (cos φ): even in μ
        // (equal areas) they would crowd away from a pole, and in the cells at a pole leave the
        // tip, where all of them meet, to a few points far apart
        let (p0, p1) = (e0.clamp(-1.0, 1.0).asin(), e1.clamp(-1.0, 1.0).asin());
        let place = |p: usize| -> (f64, f64, f64) {
            let phi = p0 + (p1 - p0) * ((p / sub) as f64 + 0.5) / sub as f64;
            let lon = (i as f64 - 0.5 + ((p % sub) as f64 + 0.5) / sub as f64) * dl;
            (phi.sin(), lon, phi.cos())
        };
        let mut xs: Vec<[f64; 3]> = (0..sub * sub)
            .map(|p| {
                let (mu, lon, c) = place(p);
                [c * lon.cos(), c * lon.sin(), mu]
            })
            .collect();
        dg.bend_all(&mut xs);
        // weighted sums of rain, of the cloud water's part without rain, and of its rain part
        // times rain (b + t · rain / top, both before the water's factor); the largest rain
        let (mut n, mut sr, mut top, mut sb, mut st) = (0.0, 0.0, 0.0f64, 0.0, 0.0);
        for (p, &x) in xs.iter().enumerate() {
            let (mu, lon, a) = place(p);
            let (e, b, t) = self.eval_loc(dg, x, &dg.locate(mu, lon));
            n += a;
            sr += a * e.rain;
            top = top.max(e.rain);
            sb += a * b;
            st += a * t * e.rain;
        }
        if sr <= 0.0 {
            return None;
        }
        let f = rain * n / sr;
        // the rain factor scales rain and its top alike, so rain / top (and with it the water's
        // shape) stays as sampled; water_b is 0 wherever water_a > 0 (`close_factors`)
        let wt = w.water.map_or(0.0, |x| x[k].max(0.0));
        let m = (sb + if top > 0.0 { st / top } else { 0.0 }) / n;
        let wa = match cp.water_a.get(k) {
            Some(&a) if a > 0.0 && m > 0.0 => wt / m,
            Some(&a) => a,
            None => 0.0,
        };
        Some((cp.rain_a[k] * f, top * f, wa))
    }
}

/// The cloud water at a point before its factors, in two parts (b, t): b + t · rain / top, with
/// cover `c`, pattern `g` and `bare` (1 in cells with water but no cover).
fn water_parts(c: f64, g: f64, bare: f64) -> (f64, f64) {
    let e = (2.0 * g).exp();
    ((c + DRIZZLE * bare) * e, (RAIN_THICK - 1.0) * c * e)
}

/// [`Detail::settle`]: points per side of a cell at first (twice [`VIEWER_SUB`]).
pub const SETTLE_SUB: usize = 16;
/// [`Detail::settle`]: a cell is integrated again on twice as many points per side while its rain
/// factor changes by more than this share.
pub const SETTLE_STEP: f64 = 0.1;
/// [`Detail::settle`]: at most this many points per side.
pub const SETTLE_MAX: usize = 128;

/// Cell shifts d with mean(shape(smooth(d))) close to `target` (damped fixed-point steps;
/// the shifts are interpolated, so neighbours interact). The rest is closed by [`close`].
///
/// `shape(p, x)`: the drawn value at fine point p of the smoothed shift x there.
fn fit_shift(
    dg: &DetailGrid,
    shape: impl Fn(usize, f64) -> f64 + Sync,
    target: &[f64],
    from: Option<&[f64]>,
    tol: f64,
) -> Vec<f64> {
    let mut d = from.map_or_else(|| vec![0.0; target.len()], |f| f.to_vec());
    for _ in 0..40 {
        // mean(shape(smooth(d))) without the fine fields (the same sums)
        let m = dg.mean_smooth(&d, &shape);
        let mut worst: f64 = 0.0;
        for ((x, t), y) in d.iter_mut().zip(target).zip(&m) {
            let new = (*x + 0.8 * (t - y)).clamp(-2.0, 2.0);
            worst = worst.max((new - *x).abs());
            *x = new;
        }
        ITERS.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        if worst < tol {
            break;
        }
    }
    d
}

/// Iterations of the fits (record tests).
pub static ITERS: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);

/// `f` times a factor k that is continuous between cells, with cell means equal to target.
///
/// Each cell has its own value of k at its centre; on the edge to a neighbour k is the smaller of
/// the two ([`DetailGrid::smooth_min`]). So a wet cell never spreads into a drier neighbour, and the
/// factor falls to zero towards a dry cell. A cell's mean grows with its own value whatever the
/// neighbours are, so the fit has a solution wherever f is not zero in the whole cell.
fn fit_factor(dg: &DetailGrid, f: &[f64], target: &[f64], tol: f64) -> (Vec<f64>, Vec<f64>) {
    let mean_f = dg.mean(f);
    let mut k: Vec<f64> = target
        .iter()
        .zip(&mean_f)
        .map(|(&t, &m)| {
            if t > 0.0 && m > 0.0 {
                t / m
            } else if t > 0.0 {
                // nothing to scale in this cell (`close` fills it): a factor that does not
                // pull the neighbours' factors down on the shared edges (f is zero here, so the
                // cell itself stays zero until `close`)
                EMPTY_K
            } else {
                0.0
            }
        })
        .collect();
    let drawn = |k: &[f64]| -> Vec<f64> {
        let ks = dg.smooth_min(k);
        f.par_iter().zip(&ks).map(|(a, b)| a * b).collect()
    };
    for _ in 0..40 {
        // mean(drawn(k)) without the fine field (the same sums)
        let m = dg.mean_smooth_min(&k, |p, x| f[p] * x);
        let mut worst: f64 = 0.0;
        for ((x, t), y) in k.iter_mut().zip(target).zip(&m) {
            if *y > 0.0 && *x < EMPTY_K {
                worst = worst.max((t / y - 1.0).abs());
                *x *= (t / y).clamp(0.25, 4.0);
            }
        }
        // converged: the closing step is then a no-op to rounding
        ITERS.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        if worst < tol {
            break;
        }
    }
    let out = drawn(&k);
    (k, out)
}

/// Make cell means exact: per cell, x ↦ a x + b. Scale each cell (cells whose field is all
/// zero are filled evenly), or, with `upper`, scale down or fill towards `upper` (1 for cover).
fn close_factors(
    dg: &DetailGrid,
    f: &[f64],
    target: &[f64],
    upper: Option<f64>,
) -> (Vec<f64>, Vec<f64>) {
    let m = dg.mean(f);
    m.iter()
        .zip(target)
        .map(|(&c, &t)| match upper {
            None if c > 0.0 => (t / c, 0.0),
            None => (0.0, t),
            Some(u) => {
                // x down + (u − x down) up
                let down = if c > 0.0 { (t / c).min(1.0) } else { 0.0 };
                let up = if c < u {
                    ((t - c) / (u - c)).max(0.0)
                } else {
                    0.0
                };
                (down * (1.0 - up), u * up)
            }
        })
        .unzip()
}

/// `a x + b` with the cell factors of [`close_factors`].
fn apply(dg: &DetailGrid, f: &[f64], a: &[f64], b: &[f64]) -> Vec<f64> {
    let (s, nlon, cols) = (dg.sub, dg.nlon, dg.nlon * dg.sub);
    f.par_iter()
        .enumerate()
        .map(|(p, &x)| {
            let k = (p / cols / s) * nlon + (p % cols) / s;
            a[k] * x + b[k]
        })
        .collect()
}

/// Everything per model cell that the drawing needs besides the pattern (rows north to south):
/// with [`Detail::eval_at`] (and the viewer's shader, which gets these as textures) it can be
/// drawn at any point.
#[derive(Clone, Debug, Default)]
pub struct CellParams {
    /// Cloud: shift of the pattern, and the closing factors (cover = a c + b).
    pub d: Vec<f64>,
    pub cover_a: Vec<f64>,
    pub cover_b: Vec<f64>,
    /// Rain: shift, 1 where it rains, 1 where it rains without cloud, largest drawn cover,
    /// factor (interpolated as `smooth_min`), closing factors.
    pub e: Vec<f64>,
    pub wet: Vec<f64>,
    pub bare: Vec<f64>,
    pub cover_top: Vec<f64>,
    pub rain_k: Vec<f64>,
    pub rain_a: Vec<f64>,
    pub rain_b: Vec<f64>,
    /// Cloud water: largest drawn rain, 1 where there is water but no cover, factor, closing
    /// factors (empty without water input).
    pub rain_top: Vec<f64>,
    pub water_bare: Vec<f64>,
    pub water_k: Vec<f64>,
    pub water_a: Vec<f64>,
    pub water_b: Vec<f64>,
    /// The 850 hPa wind \[m/s\].
    pub u: Vec<f64>,
    pub v: Vec<f64>,
}

impl CellParams {
    /// The cells' numbers a fraction `f` (0–1) of the way from `self` to `next`, for a picture
    /// between two saved hours during playback (owner, 2026-12-17, ruling 6: drawn with the
    /// pattern at its own time; record test `play_between`). Linear, but a factor that one hour
    /// has no shape for ([`EMPTY_K`]) takes the other hour's (and stays empty if both are). A cell
    /// that is dry at one hour has factor 0 there, so its rain grows from 0 with `f`.
    pub fn between(&self, next: &CellParams, f: f64) -> CellParams {
        // the hours themselves, bit for bit
        if f <= 0.0 {
            return self.clone();
        }
        if f >= 1.0 {
            return next.clone();
        }
        let lin = |a: &Vec<f64>, b: &Vec<f64>| -> Vec<f64> {
            if a.len() != b.len() {
                return if f < 0.5 { a.clone() } else { b.clone() };
            }
            a.iter().zip(b).map(|(x, y)| x + f * (y - x)).collect()
        };
        let factor = |a: &Vec<f64>, b: &Vec<f64>| -> Vec<f64> {
            if a.len() != b.len() {
                return if f < 0.5 { a.clone() } else { b.clone() };
            }
            a.iter()
                .zip(b)
                .map(|(&x, &y)| match (x >= EMPTY_K, y >= EMPTY_K) {
                    (true, true) => EMPTY_K,
                    (true, false) => y,
                    (false, true) => x,
                    _ => x + f * (y - x),
                })
                .collect()
        };
        CellParams {
            d: lin(&self.d, &next.d),
            cover_a: lin(&self.cover_a, &next.cover_a),
            cover_b: lin(&self.cover_b, &next.cover_b),
            e: lin(&self.e, &next.e),
            wet: lin(&self.wet, &next.wet),
            bare: lin(&self.bare, &next.bare),
            cover_top: lin(&self.cover_top, &next.cover_top),
            rain_k: factor(&self.rain_k, &next.rain_k),
            rain_a: lin(&self.rain_a, &next.rain_a),
            rain_b: lin(&self.rain_b, &next.rain_b),
            rain_top: lin(&self.rain_top, &next.rain_top),
            water_bare: lin(&self.water_bare, &next.water_bare),
            water_k: factor(&self.water_k, &next.water_k),
            water_a: lin(&self.water_a, &next.water_a),
            water_b: lin(&self.water_b, &next.water_b),
            u: lin(&self.u, &next.u),
            v: lin(&self.v, &next.v),
        }
    }
}

/// Draw clouds, rain and cloud water at `time` \[s\] (any origin; the same time gives the
/// same picture) for a planet of `radius` \[m\].
pub fn draw(dg: &DetailGrid, w: &CellWeather, radius: f64, time: f64, seed: u32) -> Detail {
    draw_from(dg, w, radius, time, seed, None, (0.0, 1e-12))
}

/// [`draw`] with the fits started from the cells of another hour and stopped at `tol` (shifts,
/// factors): the closing factors keep the cell means exact at the fine points all the same.
pub fn draw_from(
    dg: &DetailGrid,
    w: &CellWeather,
    radius: f64,
    time: f64,
    seed: u32,
    from: Option<&CellParams>,
    tol: (f64, f64),
) -> Detail {
    draw_with(
        dg,
        w,
        radius,
        time,
        seed,
        from,
        tol,
        &storms::StormLayer::default(),
    )
}

/// [`draw_from`] with the invented storms of `layer` marked on the pattern
/// ([`storms::swirl_g`]) and kept with the drawing; with none it is [`draw_from`] exactly.
#[allow(clippy::too_many_arguments)]
pub fn draw_with(
    dg: &DetailGrid,
    w: &CellWeather,
    radius: f64,
    time: f64,
    seed: u32,
    from: Option<&CellParams>,
    tol: (f64, f64),
    layer: &storms::StormLayer,
) -> Detail {
    let swirls = &layer.swirls(time, radius)[..];
    let pos = dg.positions();
    let vel = dg.velocities(&pos, w.u, w.v);
    let octs = octaves(dg.nlat, dg.sub, radius);
    let mut g = pattern(&pos, &vel, &octs, radius, time, seed);
    if !swirls.is_empty() {
        g.par_iter_mut()
            .zip(&pos)
            .for_each(|(x, p)| *x = storms::swirl_g(*x, *p, swirls));
    }
    let cover: Vec<f64> = w.cover.iter().map(|c| c.clamp(0.0, 1.0)).collect();
    let rain: Vec<f64> = w.rain.iter().map(|r| r.max(0.0)).collect();

    let cloud = |d: &[f64], soft: f64| -> Vec<f64> {
        g.par_iter()
            .zip(d)
            .map(|(x, y)| ((x + y) / soft + 0.5).clamp(0.0, 1.0))
            .collect()
    };
    // `cloud` at one point
    let cloud_at = |p: usize, y: f64, soft: f64| ((g[p] + y) / soft + 0.5).clamp(0.0, 1.0);
    let d = fit_shift(
        dg,
        |p, y| cloud_at(p, y, SOFT),
        &cover,
        from.map(|c| &c.d[..]),
        tol.0,
    );
    let c_first = cloud(&dg.smooth(&d), SOFT);
    let (cover_a, cover_b) = close_factors(dg, &c_first, &cover, Some(1.0));
    let c = apply(dg, &c_first, &cover_a, &cover_b);

    // rain: the same pattern above a higher threshold, so inside the cloud; the share of the
    // cloudy area that rains grows with the cell's rain rate; a weak drizzle term follows
    // the pattern. Cells that rain without cloud (the model's own, see the module
    // documentation) get rain shaped by the pattern and no cloud.
    let share: Vec<f64> = cover
        .iter()
        .zip(&rain)
        .map(|(c, r)| c * RAIN_SHARE * (r / RAIN_FULL).clamp(0.05, 1.0).sqrt())
        .collect();
    let e0 = fit_shift(
        dg,
        |p, y| cloud_at(p, y, 0.1),
        &share,
        from.map(|c| &c.e[..]),
        tol.0,
    );
    let e: Vec<f64> = e0.iter().zip(&d).map(|(a, b)| a.min(b - 0.1)).collect();
    let es = dg.smooth(&e);
    let bare: Vec<f64> = cover
        .iter()
        .zip(&rain)
        .map(|(c, r)| if *c <= 0.0 && *r > 0.0 { 1.0 } else { 0.0 })
        .collect();
    let bare = dg.spread(&bare);
    // towards a dry neighbour the pattern decides where the rain ends: t falls from 1 to 0
    // across the half cell next to a dry cell (as the rain factor, [`DetailGrid::smooth_min`]),
    // and rain is kept where the cloud's own field g + d exceeds EDGE_SLOPE (EDGE_MID − t), with
    // a soft edge: near a dry cell only the thickest cloud rains, so the rain stays inside the
    // cloud and ends along a contour of the pattern, not along the cell edge
    let wet: Vec<f64> = rain
        .iter()
        .map(|&r| if r > 0.0 { 1.0 } else { 0.0 })
        .collect();
    let t = dg.smooth_min(&wet);
    let ds = dg.smooth(&d);
    // rain needs real cloud above it: none where the drawn cover is below GATE_LOW of the
    // cell's largest, all of it above GATE_HIGH. The largest cover is interpolated as the rain
    // factor ([`DetailGrid::smooth_min`]): continuous across cells, so the gate does not cut
    // along a cell edge, and nowhere above the cell's own, so a cell always keeps a place to
    // rain from (where its own largest cover is), however thin its cloud
    let cover_top = dg.top(&c);
    let c_top = dg.smooth_min(&cover_top);
    let gate = |p: usize| -> f64 {
        if c_top[p] > 0.0 {
            ((c[p] / c_top[p] - GATE_LOW) / (GATE_HIGH - GATE_LOW)).clamp(0.0, 1.0)
        } else {
            1.0
        }
    };
    let core: Vec<f64> = (0..g.len())
        .into_par_iter()
        .map(|p| {
            let drizzle = DRIZZLE * (3.0 * g[p]).exp();
            let edge = ((g[p] + ds[p] + EDGE_SLOPE * (t[p] - EDGE_MID)) / EDGE_SOFT + 0.5)
                .clamp(EDGE_FLOOR, 1.0);
            (((g[p] + es[p]).max(0.0) + drizzle) * c[p] + drizzle * bare[p]) * edge * gate(p)
        })
        .collect();
    let (rain_k, r_first) = fit_factor(dg, &core, &rain, tol.1);
    let (rain_a, rain_b) = close_factors(dg, &r_first, &rain, None);
    let r = apply(dg, &r_first, &rain_a, &rain_b);

    // cloud water: thicker where the pattern is strong and where it rains (up to RAIN_THICK times
    // at the cell's heaviest rain), same mean over the cell
    let rain_top_cells = dg.top(&r);
    let rain_top = dg.spread(&rain_top_cells);
    let mut cells = CellParams {
        d: d.clone(),
        cover_a,
        cover_b,
        e,
        wet,
        bare: cover
            .iter()
            .zip(&rain)
            .map(|(c, r)| if *c <= 0.0 && *r > 0.0 { 1.0 } else { 0.0 })
            .collect(),
        cover_top,
        rain_k,
        rain_a,
        rain_b,
        rain_top: rain_top_cells,
        u: w.u.to_vec(),
        v: w.v.to_vec(),
        ..Default::default()
    };
    let water = w.water.map(|wt| {
        let wt: Vec<f64> = wt.iter().map(|x| x.max(0.0)).collect();
        // cells with cloud water but no cover (with the lagged `clt`, or water the cover
        // scheme does not count): water shaped by the pattern, no cloud, as rain without cloud
        let bare_w: Vec<f64> = cover
            .iter()
            .zip(&wt)
            .map(|(c, x)| if *c <= 0.0 && *x > 0.0 { 1.0 } else { 0.0 })
            .collect();
        cells.water_bare = bare_w.clone();
        let bare_w = dg.spread(&bare_w);
        let f: Vec<f64> = (0..g.len())
            .into_par_iter()
            .map(|p| {
                let wet = if rain_top[p] > 0.0 {
                    r[p] / rain_top[p]
                } else {
                    0.0
                };
                let (b, t) = water_parts(c[p], g[p], bare_w[p]);
                b + t * wet
            })
            .collect();
        let (k, first) = fit_factor(dg, &f, &wt, tol.1);
        let (a, b) = close_factors(dg, &first, &wt, None);
        cells.water_k = k;
        cells.water_a = a;
        cells.water_b = b;
        apply(dg, &first, &cells.water_a, &cells.water_b)
    });
    Detail {
        g,
        cover: c,
        rain: r,
        water,
        cover_first: c_first,
        rain_first: r_first,
        cells,
        waves: waves(&octs, radius, time, seed),
        storms: layer.clone(),
        swirls: swirls.to_vec(),
    }
}

/// What drawing one saved hour needs from the run ([`HourInputs::read`] on the caller's
/// thread, [`HourInputs::draw`] anywhere).
pub struct HourInputs {
    pub step: u64,
    pub weather: SnapshotWeather,
    /// The run's storm tracks and the hour's storm inputs; None: storms off.
    pub storms: Option<(
        std::sync::Arc<Vec<storms::Track>>,
        Option<storms::HourStorms>,
    )>,
    pub radius: f64,
    pub time: f64,
}

impl HourInputs {
    /// Read the inputs of saved step `step`, with the invented storms of `tracks` (None: off).
    pub fn read(
        a: &mut crate::atlas::RunArchive,
        step: u64,
        tracks: Option<std::sync::Arc<Vec<storms::Track>>>,
    ) -> Result<Self, String> {
        let weather = SnapshotWeather::read(a, step)?;
        let storms = match tracks {
            Some(t) => {
                let h = storms::HourStorms::read(a, step, &t)?;
                Some((t, h))
            }
            None => None,
        };
        Ok(HourInputs {
            step,
            weather,
            storms,
            radius: a.planet.radius,
            time: step as f64 * a.dt,
        })
    }

    /// The drawn hour exactly as the viewer shows it (paused, in playback and on disk):
    /// [`draw_with`] at the viewer's seed with the hour's storm layer (none with storms off),
    /// then [`Detail::settle`].
    pub fn draw(&self, dg: &DetailGrid) -> Detail {
        let layer = match &self.storms {
            Some((t, Some(h))) => h.layer(dg, t),
            _ => storms::StormLayer::default(),
        };
        let w = self.weather.cells();
        let mut d = draw_with(
            dg,
            &w,
            self.radius,
            self.time,
            VIEWER_SEED,
            None,
            (0.0, 1e-12),
            &layer,
        );
        d.settle(dg, &w);
        d
    }
}

/// [`HourInputs::read`] and [`HourInputs::draw`] in one.
pub fn draw_hour(
    dg: &DetailGrid,
    a: &mut crate::atlas::RunArchive,
    step: u64,
    tracks: Option<std::sync::Arc<Vec<storms::Track>>>,
) -> Result<Detail, String> {
    Ok(HourInputs::read(a, step, tracks)?.draw(dg))
}

/// The constants of the drawing in the order the viewer's shader takes them (`det_k`): SOFT,
/// EDGE_SLOPE, EDGE_MID, EDGE_SOFT, EDGE_FLOOR, GATE_LOW, GATE_HIGH, DRIZZLE, RAIN_THICK.
pub fn shader_constants() -> [f64; 9] {
    [
        SOFT, EDGE_SLOPE, EDGE_MID, EDGE_SOFT, EDGE_FLOOR, GATE_LOW, GATE_HIGH, DRIZZLE, RAIN_THICK,
    ]
}

// The cloud reflection (display only, the planet view) is shared with the smooth planet at
// "Now" (owner, 2026-12-17): its formula lives with the planet's colours.
pub use super::surface::{cloud_reflection as brightness, tau_per_water, REFLECT_HALF};

/// Version of the drawing: [`draw`], [`Detail::settle`], [`Detail::eval_at`] and what the viewer
/// keeps of an hour ([`Detail::to_bytes`]). The viewer's disk cache of drawn hours (owner,
/// 2026-12-18, ruling 2) is made afresh when it changes. **Raise it with any change to the
/// picture**; the test `drawing_version_pinned` fails until it is raised.
pub const DRAW_VERSION: u32 = 1;

/// The fields of [`CellParams`] in the order of [`Detail::to_bytes`].
fn cell_fields(c: &CellParams) -> [&Vec<f64>; 17] {
    [
        &c.d,
        &c.cover_a,
        &c.cover_b,
        &c.e,
        &c.wet,
        &c.bare,
        &c.cover_top,
        &c.rain_k,
        &c.rain_a,
        &c.rain_b,
        &c.rain_top,
        &c.water_bare,
        &c.water_k,
        &c.water_a,
        &c.water_b,
        &c.u,
        &c.v,
    ]
}

impl Detail {
    /// What the viewer needs of a drawn hour, as bytes: the cells' numbers and the pattern's
    /// waves, exactly (every f64 bit for bit). The fine points' values are left out: the picture
    /// and clicked values are drawn from these alone ([`Detail::eval_at`]).
    pub fn to_bytes(&self) -> Vec<u8> {
        let mut out = Vec::new();
        out.extend_from_slice(b"TCDH");
        out.extend_from_slice(&DRAW_VERSION.to_le_bytes());
        for v in cell_fields(&self.cells) {
            out.extend_from_slice(&(v.len() as u64).to_le_bytes());
            for x in v.iter() {
                out.extend_from_slice(&x.to_le_bytes());
            }
        }
        out.extend_from_slice(&(self.waves.len() as u64).to_le_bytes());
        for w in &self.waves {
            out.extend_from_slice(&w.seed.to_le_bytes());
            for x in [w.fade, w.back, w.scale, w.off] {
                out.extend_from_slice(&x.to_le_bytes());
            }
        }
        self.storms.write(&mut out);
        out.extend_from_slice(&(self.swirls.len() as u64).to_le_bytes());
        for s in &self.swirls {
            for x in s.to_array() {
                out.extend_from_slice(&x.to_le_bytes());
            }
        }
        out
    }

    /// The hour of [`Detail::to_bytes`] (no fine points: `g`, `cover`, … empty, `water` None);
    /// None if the bytes are not one of this [`DRAW_VERSION`].
    pub fn from_bytes(b: &[u8]) -> Option<Detail> {
        let mut at = 0usize;
        let mut take = |n: usize| -> Option<&[u8]> {
            let s = b.get(at..at + n)?;
            at += n;
            Some(s)
        };
        if take(4)? != b"TCDH" || u32::from_le_bytes(take(4)?.try_into().ok()?) != DRAW_VERSION {
            return None;
        }
        let mut vecs: Vec<Vec<f64>> = Vec::with_capacity(17);
        for _ in 0..17 {
            let n = u64::from_le_bytes(take(8)?.try_into().ok()?) as usize;
            let raw = take(n.checked_mul(8)?)?;
            vecs.push(
                raw.as_chunks::<8>()
                    .0
                    .iter()
                    .map(|c| f64::from_le_bytes(*c))
                    .collect(),
            );
        }
        let nw = u64::from_le_bytes(take(8)?.try_into().ok()?) as usize;
        let mut waves = Vec::with_capacity(nw.min(1 << 16));
        for _ in 0..nw {
            let seed = u32::from_le_bytes(take(4)?.try_into().ok()?);
            let mut f = [0.0; 4];
            for x in &mut f {
                *x = f64::from_le_bytes(take(8)?.try_into().ok()?);
            }
            waves.push(Wave {
                seed,
                fade: f[0],
                back: f[1],
                scale: f[2],
                off: f[3],
            });
        }
        let storms = storms::StormLayer::read(&mut |n| take(n).map(<[u8]>::to_vec))?;
        let ns = u64::from_le_bytes(take(8)?.try_into().ok()?) as usize;
        let mut swirls = Vec::with_capacity(ns.min(1 << 10));
        for _ in 0..ns {
            let mut a = [0.0; storms::SWIRL_LEN];
            for x in &mut a {
                *x = f64::from_le_bytes(take(8)?.try_into().ok()?);
            }
            swirls.push(storms::Swirl::from_array(a));
        }
        if take(1).is_some() {
            return None;
        }
        let mut it = vecs.into_iter();
        let mut next = || it.next().unwrap_or_default();
        let cells = CellParams {
            d: next(),
            cover_a: next(),
            cover_b: next(),
            e: next(),
            wet: next(),
            bare: next(),
            cover_top: next(),
            rain_k: next(),
            rain_a: next(),
            rain_b: next(),
            rain_top: next(),
            water_bare: next(),
            water_k: next(),
            water_a: next(),
            water_b: next(),
            u: next(),
            v: next(),
        };
        Some(Detail {
            g: Vec::new(),
            cover: Vec::new(),
            rain: Vec::new(),
            water: None,
            cover_first: Vec::new(),
            rain_first: Vec::new(),
            cells,
            waves,
            storms,
            swirls,
        })
    }
}

/// Size of the viewer's drawn-detail texture (one hour drawn once on the GPU; question 85).
pub const VIEWER_TEX: (usize, usize) = (4096, 2048);

/// Seed of the drawn detail in the viewer (any fixed number: the same world, seed and time give
/// the same picture).
pub const VIEWER_SEED: u32 = 1;
/// Fine points per model cell and direction of the viewer's drawing (the finest octave is
/// about 1.9 / `VIEWER_SUB` of a cell).
pub const VIEWER_SUB: usize = 8;

/// One "Now" step of a saved run as the input of [`draw`]: cover (`clt_now` where the run has
/// it, else `clt`, in [0, 1]), rain \[mm/day\], cloud water (`clwvi`, where the run has it) and
/// the 850 hPa wind. Owned copies of [`CellWeather`]'s fields; an error names what is missing.
pub struct SnapshotWeather {
    pub cover: Vec<f64>,
    pub rain: Vec<f64>,
    pub water: Option<Vec<f64>>,
    pub u: Vec<f64>,
    pub v: Vec<f64>,
    /// Which cover was used: `clt_now` or `clt`.
    pub cover_name: &'static str,
}

impl SnapshotWeather {
    pub fn read(a: &mut crate::atlas::RunArchive, step: u64) -> Result<Self, String> {
        let sel = crate::atlas::TimeSel::Snapshot {
            step,
            anomaly: false,
        };
        let mut get = |v: &str| -> Result<Vec<f64>, String> {
            if !a.has(v, sel) {
                return Err(format!("no {v} at this step"));
            }
            Ok(a.field(v, sel, 0)?.iter().map(|&x| x as f64).collect())
        };
        let (cover, cover_name) = match get("clt_now") {
            Ok(c) => (c, "clt_now"),
            Err(_) => (get("clt")?, "clt"),
        };
        // cover is saved as a fraction (0–1); rain in kg m⁻² s⁻¹
        let rain = get("precip")?.iter().map(|x| x * 86400.0).collect();
        let water = get("clwvi").ok();
        Ok(SnapshotWeather {
            cover,
            rain,
            water,
            u: get("u850")?,
            v: get("v850")?,
            cover_name,
        })
    }

    pub fn cells(&self) -> CellWeather<'_> {
        CellWeather {
            cover: &self.cover,
            rain: &self.rain,
            water: self.water.as_deref(),
            u: &self.u,
            v: &self.v,
        }
    }
}

pub mod storms;
#[cfg(test)]
mod tests;
