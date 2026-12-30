//! Means and spreads held over areas of about two cells, in place of the cells' own means (question 415, item 3 of
//! design `docs/plans/p10-g2-relief.md`, section 8f; used with [`super::centres`] only).
//!
//! The areas are the pixels nearest to each centre of the icosphere one level coarser. Wanted in every area: the mean and
//! the standard deviation of the history's values over its pixels, each pixel with the value of its nearest cell. The base
//! gets them by a smooth field added and a smooth gain on its departure, both linear in the triangles between the area
//! centres, so no border of an area or a cell can show as a step. The gain is never below 1 (nothing is flattened) and
//! at most [`GAIN_MAX`]; the base stays between the world's lowest and highest cell value.

use super::means::Regions;
use super::raster::{corners, triangles};
use super::{par_rows, FineGrid};
use crate::grid::Icosphere;

/// Largest gain, rounds of its adjustment, and how close the bounds must be held \[m\] **[choice]**.
pub const GAIN_MAX: f64 = 3.0;
pub const GAIN_ROUNDS: usize = 30;
pub const BOUND_TOLERANCE: f64 = 1e-3;
/// Rounds of cutting to the bounds and putting the means back, at most **[choice]**.
const BOUND_ROUNDS: usize = 200;

/// The areas on the fine grid and what is held there.
#[derive(Debug, Clone)]
pub struct Areas {
    /// Area of every pixel, and the triangle of area centres around it with its weights.
    pub cell: Vec<u32>,
    pub corners: Vec<[(u32, f32); 3]>,
    /// Mean and standard deviation of the history's values \[m\].
    pub mean: Vec<f64>,
    pub spread: Vec<f64>,
}

/// What [`Areas::restore`] did.
#[derive(Debug, Clone, Copy, PartialEq, Default, serde::Serialize)]
pub struct AreaReport {
    pub areas: usize,
    /// Largest |mean − wanted| before and after \[m\].
    pub mean_before_max: f64,
    pub mean_after_max: f64,
    /// Area-weighted root mean square of the wanted spread, of the base's and of the result's \[m\].
    pub spread_wanted: f64,
    pub spread_before: f64,
    pub spread_after: f64,
    /// Areas whose spread ends more than 2 % below, and more than 2 % above, the wanted one.
    pub below: usize,
    pub above: usize,
    pub gain_mean: f64,
    pub gain_max: f64,
    /// Largest distance outside the bounds at the end \[m\], and the rounds that took.
    pub bound_excess_max: f64,
    pub bound_rounds: usize,
}

/// Area-weighted standard deviation of `z` in every region.
fn spreads(reg: &Regions, z: &[f64]) -> Vec<f64> {
    let mean = reg.means(z);
    let sq: Vec<f64> = z
        .iter()
        .zip(reg.cell())
        .map(|(v, &c)| (v - mean[c as usize]).powi(2))
        .collect();
    reg.means(&sq).iter().map(|v| v.sqrt()).collect()
}

impl Areas {
    /// The areas for cells of `level` (1 or more) with the values `elevation`; `cell` is the nearest cell of every pixel.
    pub fn new(
        fine: FineGrid,
        level: usize,
        cell: &[u32],
        elevation: &[f64],
        threads: usize,
    ) -> Self {
        assert!(level > 0, "no icosphere below level 0");
        let g = Icosphere::new(level - 1);
        let tri = triangles(&g);
        let (own, corners): (Vec<u32>, Vec<_>) = par_rows(fine.nlat, threads, |i| {
            (0..fine.nlon())
                .map(|j| {
                    let p = fine.pos(i, j);
                    let k = g.nearest(p);
                    let c = corners(&g, &tri, k, p).map(|(v, w)| (v as u32, w as f32));
                    (k as u32, c)
                })
                .collect::<Vec<_>>()
        })
        .into_iter()
        .flatten()
        .unzip();
        let values: Vec<f64> = cell.iter().map(|&c| elevation[c as usize]).collect();
        let reg = Regions::over(fine, &own, &corners, g.len());
        let (mean, spread) = (reg.means(&values), spreads(&reg, &values));
        Areas {
            cell: own,
            corners,
            mean,
            spread,
        }
    }

    pub fn regions(&self, fine: FineGrid) -> Regions<'_> {
        Regions::over(fine, &self.cell, &self.corners, self.mean.len())
    }

    /// Bring `z` to the wanted means and spreads, inside `[lo, hi]` (module doc).
    pub fn restore(&self, z: &mut Vec<f64>, fine: FineGrid, lo: f64, hi: f64) -> AreaReport {
        let reg = self.regions(fine);
        let n = self.mean.len();
        let rms = |v: &[f64]| {
            let (mut s, mut t) = (0.0, 0.0);
            for (x, a) in v.iter().zip(&reg.region_area) {
                s += a * x * x;
                t += a;
            }
            (s / t).sqrt()
        };
        let mut rep = AreaReport {
            areas: n,
            spread_wanted: rms(&self.spread),
            spread_before: rms(&spreads(&reg, z)),
            ..Default::default()
        };
        let mut departure = z.clone();
        reg.keep_means(&mut departure, &vec![0.0; n], None);
        let mut gain = vec![1.0f64; n];
        let made = |gain: &[f64]| {
            let mut out: Vec<f64> = departure
                .iter()
                .zip(&self.corners)
                .map(|(d, c)| {
                    d * c
                        .iter()
                        .map(|&(k, w)| w as f64 * gain[k as usize])
                        .sum::<f64>()
                })
                .collect();
            let keep = reg.keep_means(&mut out, &self.mean, None);
            (out, keep)
        };
        for round in 0..GAIN_ROUNDS {
            let (out, keep) = made(&gain);
            if round == 0 {
                rep.mean_before_max = (reg.means(z).iter().zip(&self.mean))
                    .map(|(a, b)| (a - b).abs())
                    .fold(keep.after_max, f64::max);
            }
            for ((g, found), wanted) in gain.iter_mut().zip(spreads(&reg, &out)).zip(&self.spread) {
                if found > 0.0 {
                    *g = (*g * wanted / found).clamp(1.0, GAIN_MAX);
                }
            }
        }
        *z = made(&gain).0;
        let outside = |z: &[f64]| z.iter().fold(0.0f64, |a, v| a.max(v - hi).max(lo - v));
        while rep.bound_rounds < BOUND_ROUNDS && outside(z) > BOUND_TOLERANCE {
            for v in z.iter_mut() {
                *v = v.clamp(lo, hi);
            }
            reg.keep_means(z, &self.mean, None);
            rep.bound_rounds += 1;
        }
        rep.bound_excess_max = outside(z);
        rep.mean_after_max = (reg.means(z).iter().zip(&self.mean))
            .map(|(a, b)| (a - b).abs())
            .fold(0.0, f64::max);
        let after = spreads(&reg, z);
        rep.spread_after = rms(&after);
        rep.below = (after.iter().zip(&self.spread))
            .filter(|(a, w)| **a < 0.98 * **w)
            .count();
        rep.above = (after.iter().zip(&self.spread))
            .filter(|(a, w)| **a > 1.02 * **w)
            .count();
        rep.gain_mean = gain.iter().sum::<f64>() / n as f64;
        rep.gain_max = gain.iter().fold(0.0, |a: f64, &g| a.max(g));
        rep
    }
}
