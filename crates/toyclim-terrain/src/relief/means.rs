//! Keeping the history's cell means after a step of the remap (design section 1: "every step restores
//! the cell means"), smoothly.
//!
//! A step (detail, erosion) changes the area mean of a cell's region by r_c. Adding r_c to the region as
//! a constant would put a step of r_c on every region border: the history's cell grid would show in the
//! relief (owner's ruling 1 of question 120). So the correction is a continuous field Σ_k φ_k(p) x_k,
//! φ_k the corner weights of the raster (linear in the icosphere's triangles), on the movable pixels;
//! x solves P x = A r, P_ck = Σ_{p in region c, movable} φ_k(p) a_p, A_c the region's area: every
//! region's mean lands on its target. P is not symmetric (a hat reaches into the neighbouring regions),
//! so the solver is BiCGSTAB (van der Vorst 1992, SIAM J. Sci. Stat. Comput. 13, 631–644) with P's
//! diagonal as preconditioner, serial and so the same at any thread count, to [`KEEP_TOLERANCE`]. No
//! per-cell constant (owner's ruling on question 200, 2026-12-18; before, the remainder after 60
//! smoothing passes was added as one, up to 0.11 m).
//!
//! [`hold_volumes`]: the world's land volume ∫ max(z, 0) and water volume ∫ max(−z, 0) brought to given
//! totals by one factor on all land heights and one on all sea depths (continuous, monotone, the
//! coastline unchanged).

use super::raster::Raster;
use super::{FineGrid, Moment};

/// The largest |region mean − target| at which the correction stops \[m\] **[choice]**: round-off
/// scale for heights of kilometres.
pub const KEEP_TOLERANCE: f64 = 1e-8;
/// BiCGSTAB iterations at most **[choice]**.
pub const KEEP_MAX_ITERATIONS: usize = 1000;

/// What [`hold_volumes`] did.
#[derive(Debug, Clone, Copy, PartialEq, Default, serde::Serialize)]
pub struct VolumeReport {
    /// The history's land and water volumes \[sr·m\].
    pub land_target: f64,
    pub water_target: f64,
    /// The factors applied to land heights and sea depths.
    pub land_factor: f64,
    pub water_factor: f64,
    /// Relative errors after \[1\] (round-off).
    pub land_error: f64,
    pub water_error: f64,
}

/// The history's land and water volumes \[sr·m\]: Σ_c A_c max(±v_c, 0) with the icosphere's exact
/// areas (G1's sums).
pub fn history_volumes(elevation: &[f64], area: &[f64]) -> (f64, f64) {
    let (mut l, mut w) = (0.0, 0.0);
    for (v, a) in elevation.iter().zip(area) {
        l += a * v.max(0.0);
        w += a * (-v).max(0.0);
    }
    (l, w)
}

fn volumes(z: &[f64], row_area: &[f64], nlon: usize) -> (f64, f64) {
    let (mut l, mut w) = (0.0, 0.0);
    for (row, &a) in z.chunks(nlon).zip(row_area) {
        for v in row {
            l += a * v.max(0.0);
            w += a * (-v).max(0.0);
        }
    }
    (l, w)
}

/// Bring the land and water volumes of `z` to the history's (module doc).
pub fn hold_volumes(
    z: &mut [f64],
    row_area: &[f64],
    nlon: usize,
    (land, water): (f64, f64),
) -> VolumeReport {
    let (l0, w0) = volumes(z, row_area, nlon);
    let fl = if l0 > 0.0 { land / l0 } else { 1.0 };
    let fw = if w0 > 0.0 { water / w0 } else { 1.0 };
    for v in z.iter_mut() {
        *v *= if *v > 0.0 { fl } else { fw };
    }
    let (l1, w1) = volumes(z, row_area, nlon);
    let rel = |a: f64, b: f64| if b > 0.0 { (a - b).abs() / b } else { 0.0 };
    VolumeReport {
        land_target: land,
        water_target: water,
        land_factor: fl,
        water_factor: fw,
        land_error: rel(l1, land),
        water_error: rel(w1, water),
    }
}

/// Correction passes of [`Regions::keep_means`] before the constant remainder **[choice]**.
pub const SMOOTH_PASSES: usize = 60;
/// The remainder below which the passes stop \[m\] **[choice]**.
pub const SMOOTH_TOLERANCE: f64 = 0.01;

/// The regions of the icosphere cells on the fine grid, with the exact pixel areas.
pub struct Regions<'a> {
    nlat: usize,
    nlon: usize,
    cell: &'a [u32],
    corners: &'a [[(u32, f32); 3]],
    /// Area of a pixel of each row \[sr\].
    pub row_area: Vec<f64>,
    /// Area of each region \[sr\].
    pub region_area: Vec<f64>,
}

/// What a [`Regions::keep_means`] did.
#[derive(Debug, Clone, Copy, PartialEq, Default, serde::Serialize)]
pub struct KeepReport {
    /// Largest |region mean − target| before \[m\].
    pub before_max: f64,
    /// BiCGSTAB iterations used, and the largest remainder added as a constant per region \[m\] (0:
    /// none is added since question 200; kept in the report for its readers).
    pub passes: usize,
    pub constant_max: f64,
    /// Largest |region mean − target| after \[m\] (round-off).
    pub after_max: f64,
}

impl<'a> Regions<'a> {
    pub fn new(r: &'a Raster, ncell: usize) -> Self {
        Self::over(r.grid, &r.cell, &r.corners, ncell)
    }

    /// Any regions: the region of every pixel, and the triangle of region centres around it with its weights.
    pub fn over(
        grid: FineGrid,
        cell: &'a [u32],
        corners: &'a [[(u32, f32); 3]],
        ncell: usize,
    ) -> Self {
        let (nlat, nlon) = (grid.nlat, grid.nlon());
        let row_area: Vec<f64> = (0..nlat).map(|i| grid.row_area(i)).collect();
        let mut region_area = vec![0.0; ncell];
        for (i, &a) in row_area.iter().enumerate() {
            for w in i * nlon..(i + 1) * nlon {
                region_area[cell[w] as usize] += a;
            }
        }
        Regions {
            nlat,
            nlon,
            cell,
            corners,
            row_area,
            region_area,
        }
    }

    /// What steps b and c hold of the raster `r` of moment `m`: the means of the cells, or of the areas of
    /// [`super::areas`] with the base from the cell centres.
    pub fn held(r: &'a Raster, m: &'a Moment) -> (Self, &'a [f64]) {
        match &r.areas {
            Some(a) => (a.regions(r.grid), &a.mean),
            None => (Self::new(r, m.elevation.len()), &m.elevation),
        }
    }

    pub fn len(&self) -> usize {
        self.region_area.len()
    }
    pub fn is_empty(&self) -> bool {
        self.region_area.is_empty()
    }

    /// Region of every pixel.
    pub fn cell(&self) -> &[u32] {
        self.cell
    }

    /// Area mean of `z` over every region (serial, pixel order; 0 for a region without pixels).
    pub fn means(&self, z: &[f64]) -> Vec<f64> {
        let mut sum = vec![0.0; self.len()];
        for (i, &a) in self.row_area.iter().enumerate() {
            for w in i * self.nlon..(i + 1) * self.nlon {
                sum[self.cell[w] as usize] += a * z[w];
            }
        }
        sum.iter()
            .zip(&self.region_area)
            .map(|(s, &a)| if a > 0.0 { s / a } else { 0.0 })
            .collect()
    }

    /// Area mean of `z` over the whole grid.
    pub fn global_mean(&self, z: &[f64]) -> f64 {
        let (mut s, mut t) = (0.0, 0.0);
        for (row, &a) in z.chunks(self.nlon).zip(&self.row_area) {
            for v in row {
                s += a * v;
                t += a;
            }
        }
        s / t
    }

    fn residual(&self, z: &[f64], target: &[f64]) -> Vec<f64> {
        self.means(z)
            .iter()
            .zip(target)
            .zip(&self.region_area)
            .map(|((m, t), &a)| if a > 0.0 { t - m } else { 0.0 })
            .collect()
    }

    /// Bring the area mean of every region of `z` to `target`, smoothly (module doc). Only the
    /// pixels where `movable` is true are moved (all if None); a region with none keeps its error.
    pub fn keep_means(
        &self,
        z: &mut [f64],
        target: &[f64],
        movable: Option<&[bool]>,
    ) -> KeepReport {
        let mut rep = KeepReport::default();
        let r = self.residual(z, target);
        rep.before_max = r.iter().fold(0.0f64, |a, x| a.max(x.abs()));
        // the share of each region that may move (regions with none keep their error)
        let share: Vec<f64> = match movable {
            None => vec![1.0; self.len()],
            Some(mv) => {
                let mut a = vec![0.0; self.len()];
                for (i, &ra) in self.row_area.iter().enumerate() {
                    for w in i * self.nlon..(i + 1) * self.nlon {
                        if mv[w] {
                            a[self.cell[w] as usize] += ra;
                        }
                    }
                }
                a.iter()
                    .zip(&self.region_area)
                    .map(|(m, &t)| if t > 0.0 { m / t } else { 0.0 })
                    .collect()
            }
        };
        let n = self.len();
        let can = |w: usize| movable.is_none_or(|mv| mv[w]);
        let active: Vec<bool> = (0..n)
            .map(|c| self.region_area[c] > 0.0 && share[c] > 0.0)
            .collect();
        // y = P x on the active regions (identity on the others, whose x stays 0)
        let apply = |x: &[f64]| -> Vec<f64> {
            let mut y = vec![0.0; n];
            for (i, &a) in self.row_area.iter().enumerate() {
                for w in i * self.nlon..(i + 1) * self.nlon {
                    if can(w) {
                        let d: f64 = self.corners[w]
                            .iter()
                            .map(|&(k, f)| f as f64 * x[k as usize])
                            .sum();
                        y[self.cell[w] as usize] += a * d;
                    }
                }
            }
            for c in 0..n {
                if !active[c] {
                    y[c] = x[c];
                }
            }
            y
        };
        let mut diag = vec![0.0; n];
        for (i, &a) in self.row_area.iter().enumerate() {
            for w in i * self.nlon..(i + 1) * self.nlon {
                if can(w) {
                    let c = self.cell[w];
                    for &(k, f) in &self.corners[w] {
                        if k == c {
                            diag[c as usize] += a * f as f64;
                        }
                    }
                }
            }
        }
        let pre = |v: &[f64]| -> Vec<f64> {
            (0..n)
                .map(|c| {
                    if active[c] && diag[c] > 0.0 {
                        v[c] / diag[c]
                    } else {
                        v[c]
                    }
                })
                .collect()
        };
        let dot = |a: &[f64], b: &[f64]| a.iter().zip(b).map(|(x, y)| x * y).sum::<f64>();
        // the stop in metres: the error of the means, |res_c| / A_c
        let metres = |res: &[f64]| {
            (0..n)
                .filter(|&c| active[c])
                .map(|c| (res[c] / self.region_area[c]).abs())
                .fold(0.0, f64::max)
        };
        let b: Vec<f64> = (0..n)
            .map(|c| {
                if active[c] {
                    self.region_area[c] * r[c]
                } else {
                    0.0
                }
            })
            .collect();
        // BiCGSTAB, right-preconditioned, from x = 0
        let mut x = vec![0.0; n];
        let mut res = b.clone();
        let r0 = res.clone();
        let (mut rho, mut alpha, mut omega) = (1.0, 1.0, 1.0);
        let (mut v, mut p) = (vec![0.0; n], vec![0.0; n]);
        while rep.passes < KEEP_MAX_ITERATIONS && metres(&res) > KEEP_TOLERANCE {
            let rho1 = dot(&r0, &res);
            if rho1 == 0.0 || omega == 0.0 {
                break;
            }
            let beta = (rho1 / rho) * (alpha / omega);
            rho = rho1;
            for c in 0..n {
                p[c] = res[c] + beta * (p[c] - omega * v[c]);
            }
            let ph = pre(&p);
            v = apply(&ph);
            let rv = dot(&r0, &v);
            if rv == 0.0 {
                break;
            }
            alpha = rho / rv;
            let sres: Vec<f64> = (0..n).map(|c| res[c] - alpha * v[c]).collect();
            rep.passes += 1;
            if metres(&sres) <= KEEP_TOLERANCE {
                for c in 0..n {
                    x[c] += alpha * ph[c];
                }
                break;
            }
            let sh = pre(&sres);
            let t = apply(&sh);
            let tt = dot(&t, &t);
            omega = if tt > 0.0 { dot(&t, &sres) / tt } else { 0.0 };
            for c in 0..n {
                x[c] += alpha * ph[c] + omega * sh[c];
                res[c] = sres[c] - omega * t[c];
            }
        }
        for (w, v) in z.iter_mut().enumerate() {
            if can(w) {
                *v += self.corners[w]
                    .iter()
                    .map(|&(k, f)| f as f64 * x[k as usize])
                    .sum::<f64>();
            }
        }
        let after = self.residual(z, target);
        rep.after_max = (0..self.len())
            .filter(|&k| share[k] > 0.0)
            .map(|k| after[k].abs())
            .fold(0.0, f64::max);
        rep
    }

    pub fn shape(&self) -> (usize, usize) {
        (self.nlat, self.nlon)
    }
}
