//! Keeping the history's cell means after a step of the remap (design section 1: "every step restores
//! the cell means"), smoothly; and holding the world's land and water volumes.
//!
//! Two rules for what a cell's mean is ([`MeanRule`]):
//!
//! - **Cell** (the rule up to 2026-12-18): the area mean over the cell's region (its Voronoi pixels). A
//!   step changes it by r_c; the correction is spread by the linear interpolation of the r_c in the
//!   icosphere's triangles (the raster's corner weights), repeated until the largest |r_c| is below a
//!   tolerance, and that last remainder is added as a constant per region (a step at region borders).
//! - **Smooth** (owner's ruling on question 123, 2026-12-18): a cell's height is a sample of a smooth
//!   field; its mean is the hat-weighted mean H_c(z) = Σ_p φ_c(p) a_p z_p / W_c, W_c = Σ_p φ_c(p) a_p,
//!   with φ_c the corner weight of cell c at pixel p (linear in the triangles, cut at continental
//!   margins, [`super::raster`]). The correction is Σ_c φ_c(p) x_c, continuous, with x solving the
//!   Gram system Σ_p φ_c φ_k a x_k = W_c (t_c − H_c(z)) by conjugate gradients (Jacobi
//!   preconditioner) to [`HAT_TOLERANCE`]: no per-cell constant anywhere.
//!
//! [`hold_volumes`]: the world's land volume ∫ max(z, 0) and water volume ∫ max(−z, 0) brought to the
//! history's (Σ_c A_c max(v_c, 0), Σ_c A_c max(−v_c, 0), the sums G1's sea level holds) by one factor on
//! all land heights and one on all sea depths: continuous, monotone, the coastline unchanged, so the
//! sea level stays 0 and the crust volume ∫ z (their difference) is the history's too.

use super::raster::Raster;

/// Which mean of a cell is kept (module doc).
#[derive(Debug, Clone, Copy, PartialEq, Eq, serde::Serialize)]
#[serde(rename_all = "lowercase")]
pub enum MeanRule {
    Cell,
    Smooth,
}

/// Largest |H_c(z) − t_c| at which the hat correction stops \[m\] **[choice]** (round-off scale for
/// heights of kilometres, well below any measured quantity).
pub const HAT_TOLERANCE: f64 = 1e-8;
/// Conjugate-gradient iterations at most **[choice]**.
pub const HAT_MAX_ITERATIONS: usize = 1000;

/// The corner weights of the fine grid as hat functions (module doc, rule Smooth).
pub struct Hats<'a> {
    nlon: usize,
    corners: &'a [[(u32, f32); 3]],
    row_area: Vec<f64>,
    /// W_c \[sr\].
    pub weight: Vec<f64>,
    /// The crust type of every cell: the hats of the two types share no pixel (cut at margins), and the
    /// two are solved apart, so neither side's values reach the other even through round-off.
    group: Vec<bool>,
}

impl<'a> Hats<'a> {
    pub fn new(
        corners: &'a [[(u32, f32); 3]],
        row_area: Vec<f64>,
        nlon: usize,
        group: Vec<bool>,
    ) -> Self {
        let ncell = group.len();
        let mut weight = vec![0.0; ncell];
        for (i, &a) in row_area.iter().enumerate() {
            for w in i * nlon..(i + 1) * nlon {
                for &(k, f) in &corners[w] {
                    weight[k as usize] += f as f64 * a;
                }
            }
        }
        Hats {
            nlon,
            corners,
            row_area,
            weight,
            group,
        }
    }

    /// Σ_p φ_c(p) a_p v_p for every cell, over the pixels where `mask` holds (all if None); serial.
    fn project(&self, v: &[f64], mask: Option<&[bool]>) -> Vec<f64> {
        let mut s = vec![0.0; self.weight.len()];
        for (i, &a) in self.row_area.iter().enumerate() {
            for w in i * self.nlon..(i + 1) * self.nlon {
                if mask.is_none_or(|m| m[w]) {
                    for &(k, f) in &self.corners[w] {
                        s[k as usize] += f as f64 * a * v[w];
                    }
                }
            }
        }
        s
    }

    /// Σ_c φ_c(p) x_c at every pixel.
    fn spread(&self, x: &[f64]) -> Vec<f64> {
        self.corners
            .iter()
            .map(|c| c.iter().map(|&(k, f)| f as f64 * x[k as usize]).sum())
            .collect()
    }

    /// The hat-weighted mean of every cell (0 where W_c = 0).
    pub fn means(&self, z: &[f64]) -> Vec<f64> {
        self.project(z, None)
            .iter()
            .zip(&self.weight)
            .map(|(s, &w)| if w > 0.0 { s / w } else { 0.0 })
            .collect()
    }

    /// One correction pass without solving (x = t − H(z)): the cheap step of the raster's sweeps.
    pub fn pass(&self, z: &mut [f64], target: &[f64]) {
        let x: Vec<f64> = self
            .means(z)
            .iter()
            .zip(target)
            .map(|(m, t)| t - m)
            .collect();
        for (v, d) in z.iter_mut().zip(self.spread(&x)) {
            *v += d;
        }
    }

    /// Bring every hat mean of `z` to `target` (module doc), moving only the pixels where `movable`
    /// holds; a cell with no movable weight keeps its error.
    pub fn keep(&self, z: &mut [f64], target: &[f64], movable: Option<&[bool]>) -> KeepReport {
        let n = self.weight.len();
        let mut rep = KeepReport::default();
        let ones: Vec<f64> = vec![1.0; z.len()];
        let wm = self.project(&ones, movable);
        let all: Vec<bool> = (0..n)
            .map(|c| self.weight[c] > 0.0 && wm[c] > 0.0)
            .collect();
        let err = |z: &[f64]| -> Vec<f64> {
            let m = self.means(z);
            (0..n)
                .map(|c| if all[c] { target[c] - m[c] } else { 0.0 })
                .collect()
        };
        let big = |r: &[f64]| r.iter().fold(0.0f64, |a, x| a.max(x.abs()));
        let e0 = err(z);
        rep.before_max = big(&e0);
        for side in [false, true] {
            let active: Vec<bool> = (0..n).map(|c| all[c] && self.group[c] == side).collect();
            if !active.iter().any(|&x| x) {
                continue;
            }
            let e0 = err(z);
            // A x = b, A = Gram matrix of the hats on the movable pixels
            let apply = |x: &[f64]| -> Vec<f64> {
                let mut y = self.project(&self.spread(x), movable);
                for c in 0..n {
                    if !active[c] {
                        y[c] = 0.0;
                    }
                }
                y
            };
            let mut diag = vec![0.0; n];
            for (i, &a) in self.row_area.iter().enumerate() {
                for w in i * self.nlon..(i + 1) * self.nlon {
                    if movable.is_none_or(|m| m[w]) {
                        for &(k, f) in &self.corners[w] {
                            diag[k as usize] += (f as f64).powi(2) * a;
                        }
                    }
                }
            }
            let b: Vec<f64> = (0..n)
                .map(|c| {
                    if active[c] {
                        self.weight[c] * e0[c]
                    } else {
                        0.0
                    }
                })
                .collect();
            let pre = |r: &[f64]| -> Vec<f64> {
                (0..n)
                    .map(|c| {
                        if active[c] && diag[c] > 0.0 {
                            r[c] / diag[c]
                        } else {
                            0.0
                        }
                    })
                    .collect()
            };
            let dotp = |a: &[f64], b: &[f64]| a.iter().zip(b).map(|(x, y)| x * y).sum::<f64>();
            let mut x = vec![0.0; n];
            let mut r = b.clone();
            let mut zr = pre(&r);
            let mut p = zr.clone();
            let mut rz = dotp(&r, &zr);
            let mut its = 0;
            // the stop in metres: the error of the means, |r_c| / W_c
            let metres = |r: &[f64]| {
                (0..n)
                    .filter(|&c| active[c])
                    .map(|c| (r[c] / self.weight[c]).abs())
                    .fold(0.0, f64::max)
            };
            while its < HAT_MAX_ITERATIONS && metres(&r) > HAT_TOLERANCE {
                let ap = apply(&p);
                let pap = dotp(&p, &ap);
                if pap <= 0.0 {
                    break;
                }
                let alpha = rz / pap;
                for c in 0..n {
                    x[c] += alpha * p[c];
                    r[c] -= alpha * ap[c];
                }
                zr = pre(&r);
                let rz2 = dotp(&r, &zr);
                let beta = rz2 / rz;
                rz = rz2;
                for c in 0..n {
                    p[c] = zr[c] + beta * p[c];
                }
                its += 1;
            }
            rep.passes = rep.passes.max(its);
            let d = self.spread(&x);
            for (w, v) in z.iter_mut().enumerate() {
                if movable.is_none_or(|m| m[w]) {
                    *v += d[w];
                }
            }
        }
        rep.after_max = big(&err(z));
        rep
    }
}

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
    /// The rule of the raster these regions belong to; with Smooth, [`Regions::keep_means`] keeps the
    /// hat-weighted means.
    pub rule: MeanRule,
    hats: Option<Hats<'a>>,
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
    /// Smooth passes (rule Cell) or conjugate-gradient iterations (Smooth), and the largest remainder
    /// added as a constant per region \[m\] (rule Cell only; 0 under Smooth).
    pub passes: usize,
    pub constant_max: f64,
    /// Largest |region mean − target| after \[m\] (round-off).
    pub after_max: f64,
}

impl<'a> Regions<'a> {
    pub fn new(r: &'a Raster, ncell: usize) -> Self {
        let (nlat, nlon) = (r.grid.nlat, r.grid.nlon());
        let row_area: Vec<f64> = (0..nlat).map(|i| r.grid.row_area(i)).collect();
        let mut region_area = vec![0.0; ncell];
        for (i, &a) in row_area.iter().enumerate() {
            for w in i * nlon..(i + 1) * nlon {
                region_area[r.cell[w] as usize] += a;
            }
        }
        let hats = (r.rule == MeanRule::Smooth).then(|| {
            let mut group = vec![false; ncell];
            for (w, &c) in r.cell.iter().enumerate() {
                group[c as usize] = r.continental[w];
            }
            Hats::new(&r.corners, row_area.clone(), nlon, group)
        });
        Regions {
            nlat,
            nlon,
            cell: &r.cell,
            corners: &r.corners,
            rule: r.rule,
            hats,
            row_area,
            region_area,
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

    /// The kept mean of every cell under the rule: hat-weighted (Smooth) or the region's (Cell).
    pub fn means(&self, z: &[f64]) -> Vec<f64> {
        match &self.hats {
            Some(h) => h.means(z),
            None => self.cell_means(z),
        }
    }

    /// The hats, under the rule Smooth.
    pub fn hats(&self) -> Option<&Hats<'a>> {
        self.hats.as_ref()
    }

    /// Area mean of `z` over every region (serial, pixel order; 0 for a region without pixels).
    pub fn cell_means(&self, z: &[f64]) -> Vec<f64> {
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
        self.cell_means(z)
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
        if let Some(h) = &self.hats {
            return h.keep(z, target, movable);
        }
        let mut rep = KeepReport::default();
        let mut r = self.residual(z, target);
        let big = |r: &[f64]| r.iter().fold(0.0f64, |a, x| a.max(x.abs()));
        rep.before_max = big(&r);
        // the share of each region that may move, so a correction of r_c on the movable pixels moves
        // the mean by r_c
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
        let scaled = |r: &[f64]| -> Vec<f64> {
            r.iter()
                .zip(&share)
                .map(|(x, &s)| if s > 0.0 { x / s } else { 0.0 })
                .collect()
        };
        let can = |w: usize| movable.is_none_or(|mv| mv[w]);
        while rep.passes < SMOOTH_PASSES && big(&r) > SMOOTH_TOLERANCE {
            let c = scaled(&r);
            for (w, v) in z.iter_mut().enumerate() {
                if can(w) {
                    *v += self.corners[w]
                        .iter()
                        .map(|&(k, f)| f as f64 * c[k as usize])
                        .sum::<f64>();
                }
            }
            rep.passes += 1;
            r = self.residual(z, target);
        }
        let c = scaled(&r);
        rep.constant_max = big(&c);
        for (w, v) in z.iter_mut().enumerate() {
            if can(w) {
                *v += c[self.cell[w] as usize];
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
