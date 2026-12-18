//! Keeping the history's cell means after a step of the remap (design section 1: "every step restores
//! the cell means"), smoothly.
//!
//! A step (detail, erosion) changes the area mean of a cell's region by r_c. Adding r_c to the region as
//! a constant would put a step of r_c on every region border: the history's cell grid would show in the
//! relief (owner's ruling 1 of question 120). So the correction is spread instead by the linear
//! interpolation of the r_c in the icosphere's triangles (the raster's corner weights), repeated until
//! the largest |r_c| is below a tolerance; only that last remainder is added as a constant per region.

use super::raster::Raster;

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
    /// Smooth passes used, and the largest remainder added as a constant per region \[m\].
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
        Regions {
            nlat,
            nlon,
            cell: &r.cell,
            corners: &r.corners,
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
