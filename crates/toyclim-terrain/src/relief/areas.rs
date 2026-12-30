//! Means held over areas of about two cells, in place of the cells' own means (questions 415 and 416, item 3 of
//! design `docs/plans/p10-g2-relief.md`, section 8f; used with [`super::centres`] only).
//!
//! The areas are the pixels nearest to each centre of the icosphere one level coarser. Wanted in every area: the mean of
//! the history's values over its pixels, each pixel with the value of its nearest cell. [`super::offsets`] brings the base
//! there by moving the cells' outlines; what remains is put into the heights by one smooth field, linear in the triangles
//! between the area centres, so no border of an area or a cell can show as a step.

use super::means::Regions;
use super::raster::{corners, triangles};
use super::{par_rows, FineGrid};
use crate::grid::Icosphere;

/// The areas on the fine grid and what is held there.
#[derive(Debug, Clone)]
pub struct Areas {
    /// Area of every pixel, and the triangle of area centres around it with its weights.
    pub cell: Vec<u32>,
    pub corners: Vec<[(u32, f32); 3]>,
    /// Mean of the history's values \[m\].
    pub mean: Vec<f64>,
}

/// What [`Areas::put_back`] did.
#[derive(Debug, Clone, Copy, PartialEq, Default, serde::Serialize)]
pub struct AreaReport {
    pub areas: usize,
    /// Largest |mean − wanted| before and after \[m\].
    pub mean_before_max: f64,
    pub mean_after_max: f64,
    /// The remainder put into the heights: its largest size and its root mean square over the globe \[m\].
    pub remainder_max: f64,
    pub remainder_rms: f64,
    /// Where it is largest (latitude and longitude in degrees), and its value there with its sign \[m\].
    pub remainder_at: [f64; 2],
    pub remainder_there: f64,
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
        let mean = reg.means(&values);
        Areas {
            cell: own,
            corners,
            mean,
        }
    }

    pub fn regions(&self, fine: FineGrid) -> Regions<'_> {
        Regions::over(fine, &self.cell, &self.corners, self.mean.len())
    }

    /// The triangles of area centres around other places than the pixels, with their weights.
    pub fn corners_at(level: usize, at: &[[f64; 3]]) -> Vec<[(u32, f32); 3]> {
        let g = Icosphere::new(level - 1);
        let tri = triangles(&g);
        at.iter()
            .map(|&p| corners(&g, &tri, g.nearest(p), p).map(|(v, w)| (v as u32, w as f32)))
            .collect()
    }

    /// Put what `z` still lacks into its heights, smoothly, so that every area has its mean.
    pub fn put_back(&self, z: &mut [f64], fine: FineGrid) -> AreaReport {
        let reg = self.regions(fine);
        let before = z.to_vec();
        let keep = reg.keep_means(z, &self.mean, None);
        let added: Vec<f64> = z.iter().zip(&before).map(|(a, b)| a - b).collect();
        let sq: Vec<f64> = added.iter().map(|v| v * v).collect();
        let worst = (0..added.len()).fold(0, |a, w| {
            if added[w].abs() > added[a].abs() {
                w
            } else {
                a
            }
        });
        let (i, j) = (worst / fine.nlon(), worst % fine.nlon());
        AreaReport {
            areas: self.mean.len(),
            mean_before_max: keep.before_max,
            mean_after_max: keep.after_max,
            remainder_max: added[worst].abs(),
            remainder_rms: reg.global_mean(&sq).sqrt(),
            remainder_at: [fine.lat(i).to_degrees(), fine.lon(j).to_degrees()],
            remainder_there: added[worst],
        }
    }
}
