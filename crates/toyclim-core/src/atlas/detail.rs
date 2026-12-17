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
    pub nlat: usize,
    pub nlon: usize,
    pub sub: usize,
    /// μ of the fine rows, north to south.
    pub fine_mu: Vec<f64>,
    /// Longitude of the fine columns \[rad\].
    pub fine_lon: Vec<f64>,
    // linear interpolation between cell centres: row (j0, weight) and column (i0, weight)
    j0: Vec<usize>,
    wj: Vec<f64>,
    i0: Vec<usize>,
    wi: Vec<f64>,
}

impl DetailGrid {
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
            nlat,
            nlon,
            sub,
            fine_mu,
            fine_lon,
            j0,
            wj,
            i0,
            wi,
        }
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
        let mut out = Vec::with_capacity(rows * cols);
        for r in 0..rows {
            let (j, w) = (self.j0[r], self.wj[r]);
            let j1 = (j + 1).min(self.nlat - 1);
            for c in 0..cols {
                let (a, b, t) = (self.i0[c], (self.i0[c] + 1) % nlon, self.wi[c]);
                let up = f[j * nlon + a] * (1.0 - t) + f[j * nlon + b] * t;
                let dn = f[j1 * nlon + a] * (1.0 - t) + f[j1 * nlon + b] * t;
                out.push(up * (1.0 - w) + dn * w);
            }
        }
        out
    }

    /// Cell values interpolated linearly between the cell centres and the cells' edges and corners,
    /// where the value is the smallest of the cells that meet there. Continuous, and nowhere in a
    /// cell larger than the cell's own value.
    pub fn smooth_min(&self, f: &[f64]) -> Vec<f64> {
        let (s, nlat, nlon) = (self.sub, self.nlat, self.nlon);
        let (rows, cols) = self.shape();
        let at = |j: i64, i: i64| -> f64 {
            let j = j.clamp(0, nlat as i64 - 1) as usize;
            f[j * nlon + i.rem_euclid(nlon as i64) as usize]
        };
        // place in the cell from its centre, in half cells: -1 at one edge, 1 at the other
        let place = |p: usize| 2.0 * ((p % s) as f64 + 0.5) / s as f64 - 1.0;
        let mut out = Vec::with_capacity(rows * cols);
        for r in 0..rows {
            let (j, y) = ((r / s) as i64, place(r));
            let (dj, wy) = (if y < 0.0 { -1 } else { 1 }, y.abs());
            for c in 0..cols {
                let (i, x) = ((c / s) as i64, place(c));
                let (di, wx) = (if x < 0.0 { -1 } else { 1 }, x.abs());
                let own = at(j, i);
                let (ns, ew) = (own.min(at(j + dj, i)), own.min(at(j, i + di)));
                let corner = ns.min(ew).min(at(j + dj, i + di));
                out.push(
                    (own * (1.0 - wx) + ew * wx) * (1.0 - wy)
                        + (ns * (1.0 - wx) + corner * wx) * wy,
                );
            }
        }
        out
    }

    /// Means over the model cells of a fine field.
    pub fn mean(&self, f: &[f64]) -> Vec<f64> {
        let (s, nlon, cols) = (self.sub, self.nlon, self.nlon * self.sub);
        let mut m = vec![0.0; self.nlat * nlon];
        for (r, row) in f.chunks(cols).enumerate() {
            let j = r / s;
            for (c, &x) in row.iter().enumerate() {
                m[j * nlon + c / s] += x;
            }
        }
        let n = (s * s) as f64;
        m.iter_mut().for_each(|x| *x /= n);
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

    /// Unit position vectors of the fine points.
    pub fn positions(&self) -> Vec<[f64; 3]> {
        let mut out = Vec::with_capacity(self.len());
        for &m in &self.fine_mu {
            let c = (1.0 - m * m).max(0.0).sqrt();
            for &l in &self.fine_lon {
                out.push([c * l.cos(), c * l.sin(), m]);
            }
        }
        out
    }

    /// The model's wind (u eastward, v northward, cell values \[m/s\]) at the fine points as
    /// 3-D vectors \[m/s\].
    pub fn velocities(&self, u: &[f64], v: &[f64]) -> Vec<[f64; 3]> {
        let (us, vs) = (self.smooth(u), self.smooth(v));
        let mut out = Vec::with_capacity(self.len());
        let mut p = 0;
        for &m in &self.fine_mu {
            let c = (1.0 - m * m).max(0.0).sqrt();
            for &l in &self.fine_lon {
                let (sl, cl) = l.sin_cos();
                let east = [-sl, cl, 0.0];
                let north = [-m * cl, -m * sl, c];
                out.push([
                    us[p] * east[0] + vs[p] * north[0],
                    us[p] * east[1] + vs[p] * north[1],
                    us[p] * east[2] + vs[p] * north[2],
                ]);
                p += 1;
            }
        }
        out
    }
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
    let var: f64 = octs.iter().map(|o| o.1 * o.1).sum();
    let norm = 1.0 / var.sqrt().max(1e-300);
    let mut g = vec![0.0; pos.len()];
    for (k, &(wave, amp, tau)) in octs.iter().enumerate() {
        for copy in 0..2u32 {
            let x = time / tau + 0.5 * copy as f64;
            let birth = x.floor();
            let age = x - birth;
            let s = seed
                .wrapping_add((birth as i64 as u32).wrapping_mul(4))
                .wrapping_add(copy)
                .wrapping_add(1009 * k as u32);
            let fade = amp * (std::f64::consts::PI * age).sin() * norm;
            let back = (age - 0.5) * tau / radius;
            let (scale, off) = (2.0 / wave, 17.3 * k as f64);
            for ((gp, r), v) in g.iter_mut().zip(pos).zip(vel) {
                let mut p = [r[0] - v[0] * back, r[1] - v[1] * back, r[2] - v[2] * back];
                let n = (p[0] * p[0] + p[1] * p[1] + p[2] * p[2]).sqrt();
                for x in &mut p {
                    *x = *x / n * scale + off;
                }
                *gp += fade * noise3(p, s);
            }
        }
    }
    g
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
pub struct Detail {
    /// The hidden pattern g.
    pub g: Vec<f64>,
    /// Cloud cover \[0–1\], cell means exact.
    pub cover: Vec<f64>,
    /// Rain \[mm/day\], cell means exact.
    pub rain: Vec<f64>,
    /// Cloud water path (the input's unit), cell means exact; None without input.
    pub water: Option<Vec<f64>>,
    /// Cover and rain before the last correction (for the plan's 30 % stop rule).
    pub cover_first: Vec<f64>,
    pub rain_first: Vec<f64>,
}

/// Cell shifts d with mean(shape(smooth(d))) close to `target` (damped fixed-point steps;
/// the shifts are interpolated, so neighbours interact). The rest is closed by [`close`].
fn fit_shift(dg: &DetailGrid, shape: impl Fn(&[f64]) -> Vec<f64>, target: &[f64]) -> Vec<f64> {
    let mut d = vec![0.0; target.len()];
    for _ in 0..40 {
        let m = dg.mean(&shape(&dg.smooth(&d)));
        for ((x, t), y) in d.iter_mut().zip(target).zip(&m) {
            *x = (*x + 0.8 * (t - y)).clamp(-2.0, 2.0);
        }
    }
    d
}

/// `f` times a factor k that is continuous between cells, with cell means equal to target.
///
/// Each cell has its own value of k at its centre; on the edge to a neighbour k is the smaller of
/// the two ([`DetailGrid::smooth_min`]). So a wet cell never spreads into a drier neighbour, and the
/// factor falls to zero towards a dry cell. A cell's mean grows with its own value whatever the
/// neighbours are, so the fit has a solution wherever f is not zero in the whole cell.
fn fit_factor(dg: &DetailGrid, f: &[f64], target: &[f64]) -> Vec<f64> {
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
        f.iter().zip(&ks).map(|(a, b)| a * b).collect()
    };
    for _ in 0..40 {
        let m = dg.mean(&drawn(&k));
        for ((x, t), y) in k.iter_mut().zip(target).zip(&m) {
            if *y > 0.0 && *x < EMPTY_K {
                *x *= (t / y).clamp(0.25, 4.0);
            }
        }
    }
    drawn(&k)
}

/// Make cell means exact: scale each cell (cells whose field is all zero are filled
/// evenly), or, with `upper`, scale down or fill towards `upper` (1 for cover).
fn close(dg: &DetailGrid, f: &[f64], target: &[f64], upper: Option<f64>) -> Vec<f64> {
    let m = dg.mean(f);
    let (s, nlon, cols) = (dg.sub, dg.nlon, dg.nlon * dg.sub);
    let cell = |p: usize| (p / cols / s) * nlon + (p % cols) / s;
    f.iter()
        .enumerate()
        .map(|(p, &x)| {
            let (c, t) = (m[cell(p)], target[cell(p)]);
            match upper {
                None if c > 0.0 => x * t / c,
                None => t,
                Some(u) => {
                    let down = if c > 0.0 { (t / c).min(1.0) } else { 0.0 };
                    let up = if c < u {
                        ((t - c) / (u - c)).max(0.0)
                    } else {
                        0.0
                    };
                    x * down + (u - x * down) * up
                }
            }
        })
        .collect()
}

/// Draw clouds, rain and cloud water at `time` \[s\] (any origin; the same time gives the
/// same picture) for a planet of `radius` \[m\].
pub fn draw(dg: &DetailGrid, w: &CellWeather, radius: f64, time: f64, seed: u32) -> Detail {
    let pos = dg.positions();
    let vel = dg.velocities(w.u, w.v);
    let octs = octaves(dg.nlat, dg.sub, radius);
    let g = pattern(&pos, &vel, &octs, radius, time, seed);
    let cover: Vec<f64> = w.cover.iter().map(|c| c.clamp(0.0, 1.0)).collect();
    let rain: Vec<f64> = w.rain.iter().map(|r| r.max(0.0)).collect();

    let cloud = |d: &[f64], soft: f64| -> Vec<f64> {
        g.iter()
            .zip(d)
            .map(|(x, y)| ((x + y) / soft + 0.5).clamp(0.0, 1.0))
            .collect()
    };
    let d = fit_shift(dg, |x| cloud(x, SOFT), &cover);
    let c_first = cloud(&dg.smooth(&d), SOFT);
    let c = close(dg, &c_first, &cover, Some(1.0));

    // rain: the same pattern above a higher threshold, so inside the cloud; the share of the
    // cloudy area that rains grows with the cell's rain rate; a weak drizzle term follows
    // the pattern. Cells that rain without cloud (the model's own, see the module
    // documentation) get rain shaped by the pattern and no cloud.
    let share: Vec<f64> = cover
        .iter()
        .zip(&rain)
        .map(|(c, r)| c * RAIN_SHARE * (r / RAIN_FULL).clamp(0.05, 1.0).sqrt())
        .collect();
    let e0 = fit_shift(dg, |x| cloud(x, 0.1), &share);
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
    let c_top = dg.smooth_min(&dg.top(&c));
    let gate = |p: usize| -> f64 {
        if c_top[p] > 0.0 {
            ((c[p] / c_top[p] - GATE_LOW) / (GATE_HIGH - GATE_LOW)).clamp(0.0, 1.0)
        } else {
            1.0
        }
    };
    let core: Vec<f64> = (0..g.len())
        .map(|p| {
            let drizzle = DRIZZLE * (3.0 * g[p]).exp();
            let edge = ((g[p] + ds[p] + EDGE_SLOPE * (t[p] - EDGE_MID)) / EDGE_SOFT + 0.5)
                .clamp(EDGE_FLOOR, 1.0);
            (((g[p] + es[p]).max(0.0) + drizzle) * c[p] + drizzle * bare[p]) * edge * gate(p)
        })
        .collect();
    let r_first = fit_factor(dg, &core, &rain);
    let r = close(dg, &r_first, &rain, None);

    // cloud water: thicker where the pattern is strong and where it rains (up to RAIN_THICK times
    // at the cell's heaviest rain), same mean over the cell
    let rain_top = dg.spread(&dg.top(&r));
    let water = w.water.map(|wt| {
        let wt: Vec<f64> = wt.iter().map(|x| x.max(0.0)).collect();
        // cells with cloud water but no cover (with the lagged `clt`, or water the cover
        // scheme does not count): water shaped by the pattern, no cloud, as rain without cloud
        let bare_w: Vec<f64> = cover
            .iter()
            .zip(&wt)
            .map(|(c, x)| if *c <= 0.0 && *x > 0.0 { 1.0 } else { 0.0 })
            .collect();
        let bare_w = dg.spread(&bare_w);
        let f: Vec<f64> = (0..g.len())
            .map(|p| {
                let wet = if rain_top[p] > 0.0 {
                    r[p] / rain_top[p]
                } else {
                    0.0
                };
                c[p] * (2.0 * g[p]).exp() * (1.0 + (RAIN_THICK - 1.0) * wet)
                    + DRIZZLE * (2.0 * g[p]).exp() * bare_w[p]
            })
            .collect();
        close(dg, &fit_factor(dg, &f, &wt), &wt, None)
    });
    Detail {
        g,
        cover: c,
        rain: r,
        water,
        cover_first: c_first,
        rain_first: r_first,
    }
}

#[cfg(test)]
mod tests;
