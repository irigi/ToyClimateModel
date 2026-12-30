//! The areas of about two cells whose means the texture and the erosion hold with the base from the cell centres
//! ([`super::centres`]; design `docs/plans/p10-g2-relief.md`, section 8f), in place of the cells' own means: the pixels
//! nearest to each centre of the icosphere one level coarser. Held are the base's own means, whatever they are; nothing
//! is put back into the base (round three).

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
    /// The means held \[m\].
    pub mean: Vec<f64>,
}

impl Areas {
    /// The areas for cells of `level` (1 or more), with the means of `z`.
    pub fn new(fine: FineGrid, level: usize, z: &[f64], threads: usize) -> Self {
        assert!(level > 0, "no icosphere below level 0");
        let g = Icosphere::new(level - 1);
        let tri = triangles(&g);
        let (cell, corners): (Vec<u32>, Vec<_>) = par_rows(fine.nlat, threads, |i| {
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
        let mean = Regions::over(fine, &cell, &corners, g.len()).means(z);
        Areas {
            cell,
            corners,
            mean,
        }
    }

    pub fn regions(&self, fine: FineGrid) -> Regions<'_> {
        Regions::over(fine, &self.cell, &self.corners, self.mean.len())
    }

    /// Hold the means of `z` from now on; the largest change of a mean \[m\].
    pub fn take(&mut self, z: &[f64], fine: FineGrid) -> f64 {
        let new = self.regions(fine).means(z);
        let moved = (new.iter().zip(&self.mean)).fold(0.0, |a: f64, (x, y)| a.max((x - y).abs()));
        self.mean = new;
        moved
    }
}
