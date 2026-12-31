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
    /// Hold the sum of the heights alone, by adding one number: a world without sea (section 8j).
    #[serde(skip)]
    pub by_sum: bool,
}

/// The highest and the deepest tile beside every pixel \[m\]: of each tile and its neighbours, blended between the
/// tiles with the weights of [`super::plains::Near`]. With it the volumes are held between the summits (design, section
/// 8j): h > 0 becomes top (h / top)^p, the depths likewise, one p for each side of the sea level.
pub struct Beside {
    pub top: Vec<f64>,
    pub bottom: Vec<f64>,
}

/// The powers are not taken below this: coasts would become cliffs **[choice]**.
pub const LEAST_POWER: f64 = 0.5;

/// What [`Beside`] did; the rest is made up by the factors of the [`VolumeReport`].
#[derive(Debug, Clone, Copy, PartialEq, serde::Serialize)]
pub struct BesideReport {
    /// False: a world without sea.
    pub sea: bool,
    pub land_power: f64,
    pub sea_power: f64,
    /// A world without sea: the number added to the whole base so that its lowest ground is 0 \[m\].
    #[serde(skip_serializing_if = "Option::is_none")]
    pub dry_raised_m: Option<f64>,
}

impl Beside {
    /// `at`: the position every pixel looks up.
    pub fn new(m: &Moment, g: &Icosphere, fine: FineGrid, at: &[[f64; 3]], threads: usize) -> Self {
        let of = |better: fn(f64, f64) -> f64| -> Vec<f64> {
            (0..g.len())
                .map(|k| {
                    (g.neighbours[k].iter()).fold(m.elevation[k], |a, &n| better(a, m.elevation[n]))
                })
                .collect()
        };
        let (high, low) = (of(f64::max), of(f64::min));
        let near = super::plains::Near::new(g);
        let nlon = fine.nlon();
        let (top, bottom) = super::par_rows(fine.nlat, threads, |i| {
            (0..nlon)
                .map(|j| {
                    let (mut s, mut a, mut b) = (0.0, 0.0, 0.0);
                    for (k, w) in near.at(at[i * nlon + j]) {
                        s += w;
                        a += w * high[k];
                        b += w * low[k];
                    }
                    (a / s, b / s)
                })
                .collect::<Vec<_>>()
        })
        .into_iter()
        .flatten()
        .unzip();
        Beside { top, bottom }
    }

    /// One side of the sea level (`sign` 1 land, -1 sea) of `z` brought to the volume `wanted`: the power.
    fn side(&self, z: &mut [f64], sign: f64, wanted: f64, area: &dyn Fn(usize) -> f64) -> f64 {
        let bound = if sign > 0.0 { &self.top } else { &self.bottom };
        // pixel, its bound, the logarithm of its height over it, its area
        let on: Vec<(usize, f64, f64, f64)> = (0..z.len())
            .filter(|&w| z[w] * sign > 0.0)
            .map(|w| {
                let h = z[w] * sign;
                let u = (bound[w] * sign).max(h);
                (w, u, (h / u).ln(), area(w))
            })
            .collect();
        let volume = |p: f64| -> f64 { on.iter().map(|&(_, u, l, a)| a * u * (p * l).exp()).sum() };
        // the volume falls as the power grows
        let (mut a, mut b) = (LEAST_POWER, 3.0);
        if on.is_empty() || wanted <= 0.0 {
            return 1.0;
        }
        let p = if volume(a) <= wanted {
            a
        } else if volume(b) >= wanted {
            b
        } else {
            while b - a > 1e-12 {
                let c = 0.5 * (a + b);
                if volume(c) > wanted {
                    a = c;
                } else {
                    b = c;
                }
            }
            0.5 * (a + b)
        };
        for &(w, u, l, _) in &on {
            z[w] = sign * u * (p * l).exp();
        }
        p
    }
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
    #[serde(skip_serializing_if = "Option::is_none")]
    pub beside: Option<BesideReport>,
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
            by_sum: false,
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
        if self.by_sum {
            return self.hold_sum(z, &rows, fine.nlon());
        }
        hold_volumes(z, &rows, fine.nlon(), (self.land, self.water))
    }

    /// A world without sea whose lowest ground `z` lies below 0: all of it raised to 0 by one number, which
    /// the sum to hold takes along. None: nothing to do.
    pub fn raise_dry(&mut self, z: &mut [f64]) -> Option<f64> {
        let low = z.iter().fold(f64::INFINITY, |a: f64, &v| a.min(v));
        if !self.by_sum || low >= 0.0 {
            return None;
        }
        z.iter_mut().for_each(|v| *v -= low);
        self.land -= low * 4.0 * std::f64::consts::PI;
        Some(-low)
    }

    /// Bring the sum of the heights to these totals by adding one number to all.
    fn hold_sum(&self, z: &mut [f64], rows: &[f64], nlon: usize) -> VolumeReport {
        let sum =
            |z: &[f64]| -> f64 { z.iter().enumerate().map(|(w, v)| rows[w / nlon] * v).sum() };
        let all: f64 = rows.iter().sum::<f64>() * nlon as f64;
        let wanted = self.land - self.water;
        let up = (wanted - sum(z)) / all;
        z.iter_mut().for_each(|v| *v += up);
        VolumeReport {
            land_target: self.land,
            water_target: self.water,
            land_factor: 1.0,
            water_factor: 1.0,
            land_error: ((sum(z) - wanted) / wanted).abs(),
            water_error: 0.0,
        }
    }

    /// The same after the erosion, the lakes and the slopes with it: every height goes through the same rising function,
    /// so the ways of the water stay.
    pub fn hold_eroded(&self, e: &mut Eroded, fine: FineGrid, radius: f64) -> VolumeReport {
        let surface: Vec<f64> = e.z.iter().zip(&e.lakes).map(|(z, l)| z + l).collect();
        let v = self.hold(&mut e.z, fine);
        if self.by_sum {
            return v; // every height by the same number: lakes and slopes stay
        }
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
        beside: Option<&Beside>,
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
        let beside = beside.map(|b| {
            let mut r = BesideReport {
                sea: !self.by_sum,
                land_power: 1.0,
                sea_power: 1.0,
                dry_raised_m: None,
            };
            if r.sea {
                r.land_power = b.side(z, 1.0, self.land, &area_of);
                r.sea_power = b.side(z, -1.0, self.water, &area_of);
            }
            r
        });
        let report = TotalsReport {
            beside,
            wanted: *self,
            exact_cells: Totals {
                land,
                water,
                continental: crust,
                by_sum: false,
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
