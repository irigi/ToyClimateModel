//! The world's own totals, held exactly on the fine grid with the base from the cell centres ([`super::centres`];
//! design `docs/plans/p10-g2-relief.md`, section 8f, round three): land and water volume, and with them the sum of the
//! heights, by one factor on land heights and one on sea depths ([`super::means::hold_volumes`]); the area of the
//! continental crust by the level above which a pixel's share of continental cells makes it continental.
//!
//! Wanted are the sums over the pixels, each with the value of its nearest cell (the regions of [`super::raster`]).

use super::coasts::choose_level;
use super::erosion::{receiver_slope, Eroded, Neighbours};
use super::means::{history_volumes, hold_volumes, VolumeReport};
use super::{FineGrid, Moment};
use crate::grid::Icosphere;

/// Totals on the unit sphere.
#[derive(Debug, Clone, Copy, PartialEq, serde::Serialize)]
pub struct Totals {
    /// Land and water volume \[sr·m\].
    pub land: f64,
    pub water: f64,
    /// Area of the continental crust \[sr\].
    pub continental: f64,
}

/// What was done to the base.
#[derive(Debug, Clone, Copy, PartialEq, serde::Serialize)]
pub struct TotalsReport {
    pub wanted: Totals,
    /// The history's own sums, with the exact areas of its cells (for the record).
    pub exact_cells: Totals,
    /// The level of the continental share, and the relative error of the area it gives.
    pub level: f64,
    pub continental_error: f64,
    pub volumes: VolumeReport,
}

/// A factor on the land heights further from 1 than this is reported as a warning **[choice]**; 1.056 to 1.071 on
/// seeds 1 to 3.
pub const LAND_FACTOR_FAR: f64 = 0.15;

impl TotalsReport {
    /// What the holding could not do well: on a world of little land the blend with the deep sea may leave so little
    /// of it that the rest is raised far, or nothing at all.
    pub fn warning(&self) -> Option<String> {
        let v = &self.volumes;
        if v.land_error > 1e-9 || v.water_error > 1e-9 {
            return Some(format!(
                "the world's volumes could not be held: land off by {:.1e}, water by {:.1e} of themselves",
                v.land_error, v.water_error
            ));
        }
        ((v.land_factor - 1.0).abs() > LAND_FACTOR_FAR).then(|| {
            format!(
                "all land heights were multiplied by {:.2} to hold the land's volume",
                v.land_factor
            )
        })
    }
}

impl Totals {
    /// The totals of the moment `m`; `nearest` is the nearest cell of every pixel.
    pub fn of(m: &Moment, fine: FineGrid, nearest: &[u32]) -> Self {
        let mut t = Totals {
            land: 0.0,
            water: 0.0,
            continental: 0.0,
        };
        for (w, &k) in nearest.iter().enumerate() {
            let (a, v) = (fine.row_area(w / fine.nlon()), m.elevation[k as usize]);
            t.land += a * v.max(0.0);
            t.water += a * (-v).max(0.0);
            t.continental += if m.continental[k as usize] { a } else { 0.0 };
        }
        t
    }

    /// Bring the volumes of `z` to these totals; the coastline stays.
    pub fn hold(&self, z: &mut [f64], fine: FineGrid) -> VolumeReport {
        let rows: Vec<f64> = (0..fine.nlat).map(|i| fine.row_area(i)).collect();
        hold_volumes(z, &rows, fine.nlon(), (self.land, self.water))
    }

    /// The same after the erosion, the lakes and the slopes with it: every height goes through the same rising function,
    /// so the ways of the water stay.
    pub fn hold_eroded(&self, e: &mut Eroded, fine: FineGrid, radius: f64) -> VolumeReport {
        let surface: Vec<f64> = e.z.iter().zip(&e.lakes).map(|(z, l)| z + l).collect();
        let v = self.hold(&mut e.z, fine);
        for (w, l) in e.lakes.iter_mut().enumerate() {
            if *l > 0.0 {
                let s = surface[w];
                *l = s * if s > 0.0 {
                    v.land_factor
                } else {
                    v.water_factor
                } - e.z[w];
            }
        }
        let nb = Neighbours::new(fine, radius);
        e.slope = receiver_slope(&e.z, &e.drainage, &e.ocean, &nb);
        v
    }

    /// The base `z` and the `share` of continental cells at every pixel, brought to these totals: the crust type of every
    /// pixel, and the report.
    pub fn hold_base(
        &self,
        m: &Moment,
        g: &Icosphere,
        fine: FineGrid,
        z: &mut [f64],
        share: &[f64],
    ) -> (Vec<bool>, TotalsReport) {
        let area_of = |w: usize| fine.row_area(w / fine.nlon());
        let none = vec![false; share.len()];
        let level = choose_level(share, &none, &none, &area_of, self.continental);
        let continental: Vec<bool> = share.iter().map(|&c| c > level).collect();
        let have: f64 = (0..share.len())
            .filter(|&w| continental[w])
            .map(area_of)
            .sum();
        let (land, water) = history_volumes(&m.elevation, &g.area);
        let crust = (g.area.iter().zip(&m.continental))
            .map(|(a, &c)| if c { *a } else { 0.0 })
            .sum();
        let report = TotalsReport {
            wanted: *self,
            exact_cells: Totals {
                land,
                water,
                continental: crust,
            },
            level,
            continental_error: if self.continental > 0.0 {
                (have / self.continental - 1.0).abs()
            } else {
                have
            },
            volumes: self.hold(z, fine),
        };
        (continental, report)
    }
}
