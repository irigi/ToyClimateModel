//! G2 step a: a moment's elevation on the fine grid, keeping the area mean of every icosphere cell
//! (design `docs/plans/p10-g2-relief.md`, section 2).
//!
//! The region of an icosphere cell on the fine grid is the set of pixels whose centre is nearest to
//! the cell's centre (`Icosphere::nearest`, exact); its area is the sum of their exact pixel areas.
//! The method is Tobler's (1979) smooth pycnophylactic interpolation:
//!
//! 1. start from the linear interpolation of the cell values in the icosphere's triangles;
//! 2. repeat `iterations` times: one under-relaxed Jacobi sweep of the Laplace equation on the
//!    sphere (Tobler's smoothing step, here in the finite-volume five-point form, so the poles need no
//!    special case), then add to every pixel of a region the difference between the cell's value and
//!    the region's area mean (his additive correction; his rule against negative values is off, as he
//!    allows for signed data).
//!
//! Tobler, W. R. (1979), Smooth pycnophylactic interpolation for geographical regions, J. Am. Stat.
//! Assoc. 74(367), 519–536, doi:10.1080/01621459.1979.10481647 (notes in `docs/papers/g2.md`).
//!
//! After every sweep the means are exact again; how much the last sweep still changed is reported
//! ([`RasterReport::last_change_max`]). The number of sweeps is a
//! numerical choice (no physics), chosen by measurement in the design.

use super::areas::Areas;
use super::centres::{look_up, CentreReport, CentreSettings};
use super::totals::{Beside, Totals, TotalsReport};
use super::{par_rows, FineGrid, Moment};
use crate::grid::{cross, dot, Icosphere};

/// Under-relaxation of a sweep: Tobler (1979, section 5, step 1) moves a point by 0.25 of the
/// difference between its neighbours' mean and its value (the full step would not damp a
/// checkerboard pattern).
pub const RELAX: f64 = 0.25;

/// Clamp-and-restore passes per sweep when bounds are on **[choice]**.
pub const BOUND_PASSES: usize = 4;
/// ... and after the last sweep, until the largest correction is below [`BOUND_TOLERANCE`] \[m\].
pub const BOUND_PASSES_LAST: usize = 2000;
pub const BOUND_TOLERANCE: f64 = 1e-3;

/// Settings of the raster.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct RasterSettings {
    /// Smoothing sweeps (Tobler's iterations); 0 keeps the linear interpolation with the means
    /// restored once.
    pub iterations: usize,
    /// Bounds on the pixels of a region (Tobler's rule against negative values, section 5 steps 3 and
    /// 5, generalised **[choice]**): the range of the cell's value and its neighbours' values, widened
    /// on both sides by this fraction of that range. None: no bounds (Tobler's rule off), a surface that
    /// overshoots (troughs around islands, extremes beyond any cell's). Default 0 (design section 2).
    pub bound: Option<f64>,
    /// The base from the values at the cell centres, shifted, in place of the area means ([`super::centres`], a
    /// round three): the two settings above are not used then. None (default): off.
    pub centres: Option<CentreSettings>,
}

impl Default for RasterSettings {
    fn default() -> Self {
        RasterSettings {
            iterations: 200,
            bound: Some(0.0),
            centres: None,
        }
    }
}

/// What the raster measured.
#[derive(Debug, Clone, Copy, PartialEq, serde::Serialize)]
pub struct RasterReport {
    pub iterations: usize,
    /// Icosphere cells with no pixel centre (their value cannot be kept; a fine grid too coarse for
    /// the level).
    pub cells_without_pixels: usize,
    /// Largest and area-weighted root-mean-square change of a pixel in the last sweep (smoothing and
    /// correction together) \[m\]: how far from Tobler's fixed point the raster stopped. (The
    /// correction itself does not vanish there: at the fixed point the smoothing moves every region's
    /// mean by a constant that the correction gives back.)
    pub last_change_max: f64,
    pub last_change_rms: f64,
    /// Largest |area mean of a region − its cell's value| at the end \[m\].
    pub mean_error_max: f64,
    /// With bounds: the largest distance of a pixel outside its region's bounds at the end \[m\] (the
    /// last, exact restoring of the means may leave some).
    pub bound_excess_max: f64,
}

/// A moment on the fine grid.
#[derive(Debug, Clone)]
pub struct Raster {
    pub grid: FineGrid,
    /// Height above the moment's sea level \[m\], row 0 north.
    pub z: Vec<f64>,
    /// Icosphere cell whose region the pixel is in.
    pub cell: Vec<u32>,
    /// Crust type of that cell.
    pub continental: Vec<bool>,
    /// Crust age \[Myr\] and time since the last mountain building \[Myr\] (NaN where none), linear in
    /// the icosphere's triangles (no mean is kept; they set the amplitude of the detail, step b).
    pub age: Vec<f64>,
    pub belt_since: Vec<f64>,
    /// The icosphere triangle of every pixel: its three corners (cells) and their weights (sum 1), the
    /// linear interpolation used by the later steps to spread a per-cell correction smoothly.
    pub corners: Vec<[(u32, f32); 3]>,
    pub report: RasterReport,
    /// With [`RasterSettings::centres`]: its report, the cell that owns every pixel there, the areas whose
    /// means the later steps hold, what was done for the world's totals, and the base before that.
    pub centres: Option<CentreReport>,
    pub shifted_cell: Vec<u32>,
    /// ... and the position it looks up.
    pub shifted_at: Vec<[f64; 3]>,
    pub areas: Option<Areas>,
    pub totals: Option<TotalsReport>,
    pub free: Vec<f64>,
}

/// Triangles of the icosphere around each cell: (cell, a, b) with a, b neighbours of the cell and of
/// each other.
pub(super) fn triangles(g: &Icosphere) -> Vec<Vec<[usize; 2]>> {
    (0..g.len())
        .map(|k| {
            let nb = &g.neighbours[k];
            let mut t = Vec::new();
            for (x, &a) in nb.iter().enumerate() {
                for &b in &nb[x + 1..] {
                    if g.neighbours[a].binary_search(&b).is_ok() {
                        t.push([a, b]);
                    }
                }
            }
            t
        })
        .collect()
}

/// Weights of the three corners for the point `p` in the triangle around cell `k` that contains it
/// (the one with the largest smallest weight; negative weights, when `p`'s triangle has not `k` as a
/// corner, are set to 0 and the rest renormalised).
pub(super) fn corners(
    g: &Icosphere,
    tri: &[Vec<[usize; 2]>],
    k: usize,
    p: [f64; 3],
) -> [(usize, f64); 3] {
    let mut best = ([(k, 1.0), (k, 0.0), (k, 0.0)], f64::NEG_INFINITY);
    for &[a, b] in &tri[k] {
        let (pa, pb, pk) = (g.pos[a], g.pos[b], g.pos[k]);
        let det = dot(pk, cross(pa, pb));
        let w = [
            dot(p, cross(pa, pb)) / det,
            dot(pk, cross(p, pb)) / det,
            dot(pk, cross(pa, p)) / det,
        ];
        let low = w[0].min(w[1]).min(w[2]);
        if low > best.1 {
            best = ([(k, w[0]), (a, w[1]), (b, w[2])], low);
        }
    }
    let mut c = best.0;
    let s: f64 = c.iter().map(|x| x.1.max(0.0)).sum();
    for x in &mut c {
        x.1 = x.1.max(0.0) / s;
    }
    c
}

/// The moment `m` on the fine grid `fine`.
pub fn rasterise(m: &Moment, fine: FineGrid, s: RasterSettings, threads: usize) -> Raster {
    let g = Icosphere::new(m.level);
    assert_eq!(g.len(), m.elevation.len(), "moment and level differ");
    let tri = triangles(&g);
    let (nlat, nlon) = (fine.nlat, fine.nlon());
    let shifted = s.centres.map(|c| look_up(m, &g, fine, &c, threads));
    // the region of every pixel, and the linear interpolation of the fields
    let rows = par_rows(nlat, threads, |i| {
        let mut out = Vec::with_capacity(nlon);
        for j in 0..nlon {
            let p = fine.pos(i, j);
            let k = g.nearest(p);
            let own = corners(&g, &tri, k, p);
            // the fields are looked up at the shifted position, if any
            let look = shifted.as_ref().map(|(l, _)| &l[i * nlon + j]);
            let (c, k_at) = look.map_or((own, k), |l| (corners(&g, &tri, l.near, l.at), l.cell));
            // corners of zero weight are left out: 0 × NaN would be NaN
            let lin = |f: &[f64]| {
                c.iter()
                    .filter(|x| x.1 > 0.0)
                    .map(|&(v, w)| w * f[v])
                    .sum::<f64>()
            };
            let belt = if c.iter().any(|&(v, w)| w > 0.0 && m.belt_since[v].is_nan()) {
                m.belt_since[k_at]
            } else {
                lin(&m.belt_since)
            };
            let cw = own.map(|(v, w)| (v as u32, w as f32));
            let z = look.map_or_else(|| lin(&m.elevation), |l| l.z);
            out.push((k as u32, z, lin(&m.age), belt, cw));
        }
        out
    });
    let n = fine.len();
    let (mut cell, mut z, mut age, mut belt_since, mut corner) = (
        Vec::with_capacity(n),
        Vec::with_capacity(n),
        Vec::with_capacity(n),
        Vec::with_capacity(n),
        Vec::with_capacity(n),
    );
    for r in rows {
        for (k, e, a, b, c) in r {
            cell.push(k);
            z.push(e);
            age.push(a);
            belt_since.push(b);
            corner.push(c);
        }
    }
    let area: Vec<f64> = (0..nlat).map(|i| fine.row_area(i)).collect();
    let mut region = vec![0.0; g.len()];
    for i in 0..nlat {
        for j in 0..nlon {
            region[cell[i * nlon + j] as usize] += area[i];
        }
    }
    let cells_without_pixels = region.iter().filter(|&&a| a == 0.0).count();
    // the difference of every region's mean from its cell's value, added to its pixels
    let restore = |z: &mut [f64]| -> f64 {
        let mut sum = vec![0.0; g.len()];
        for (i, &a) in area.iter().enumerate() {
            for w in i * nlon..(i + 1) * nlon {
                sum[cell[w] as usize] += a * z[w];
            }
        }
        let r: Vec<f64> = (0..g.len())
            .map(|c| {
                if region[c] > 0.0 {
                    m.elevation[c] - sum[c] / region[c]
                } else {
                    0.0
                }
            })
            .collect();
        for (w, v) in z.iter_mut().enumerate() {
            *v += r[cell[w] as usize];
        }
        r.iter().fold(0.0, |a: f64, x| a.max(x.abs()))
    };
    // weights of the five-point Laplacian on the sphere (finite volumes): east and west 1/cos²φ,
    // north and south cos φ_edge / cos φ, in units of the grid step squared
    let weights: Vec<[f64; 3]> = (0..nlat)
        .map(|i| {
            let c = fine.lat(i).cos();
            let edge = |k: usize| (std::f64::consts::FRAC_PI_2 - k as f64 * fine.step()).cos();
            let north = if i == 0 { 0.0 } else { edge(i) / c };
            let south = if i + 1 == nlat { 0.0 } else { edge(i + 1) / c };
            [1.0 / (c * c), north, south]
        })
        .collect();
    if let Some((look, centres)) = shifted {
        let free = z.clone();
        let share: Vec<f64> = look.iter().map(|l| l.continental).collect();
        let mut wanted = Totals::of(m, fine, &cell);
        let beside = s.centres.filter(|c| c.below_tops).map(|_| {
            // no tile below the level the heights count from: a world without sea
            wanted.by_sum = wanted.water == 0.0;
            let at: Vec<[f64; 3]> = look.iter().map(|l| l.at).collect();
            Beside::new(m, &g, fine, &at, threads)
        });
        let (continental, mut totals) =
            wanted.hold_base(m, &g, fine, &mut z, &share, beside.as_ref());
        // a world without sea: no ground below 0, where the steps after this one see sea
        let raised = totals.wanted.raise_dry(&mut z);
        if let Some(b) = &mut totals.beside {
            b.dry_raised_m = raised;
        }
        let areas = Areas::new(fine, m.level, &z, threads);
        // outside the world's lowest and highest cell value (the totals' factors may lead there)
        let (lo, hi) = (m.elevation.iter())
            .fold((f64::INFINITY, f64::NEG_INFINITY), |(l, h), &v| {
                (l.min(v), h.max(v))
            });
        let bound_excess_max = z.iter().fold(0.0f64, |a, &v| a.max(v - hi).max(lo - v));
        let sum: Vec<f64> = region_sums(&z, &cell, &area, nlon, g.len());
        let mean_error_max = (0..g.len())
            .filter(|&c| region[c] > 0.0)
            .map(|c| (sum[c] / region[c] - m.elevation[c]).abs())
            .fold(0.0, f64::max);
        return Raster {
            grid: fine,
            z,
            cell,
            continental,
            age,
            belt_since,
            corners: corner,
            report: RasterReport {
                iterations: 0,
                cells_without_pixels,
                last_change_max: 0.0,
                last_change_rms: 0.0,
                mean_error_max,
                bound_excess_max,
            },
            centres: Some(centres),
            shifted_cell: look.iter().map(|l| l.cell as u32).collect(),
            shifted_at: look.iter().map(|l| l.at).collect(),
            areas: Some(areas),
            totals: Some(totals),
            free,
        };
    }
    restore(&mut z);
    // the bounds of every region (Tobler's skip rule generalised): clamp and restore again until the
    // means are kept within the bounds, then one exact restoring
    let bounds: Option<Vec<(f64, f64)>> = s.bound.map(|f| {
        (0..g.len())
            .map(|c| {
                let v = m.elevation[c];
                let (lo, hi) = g.neighbours[c].iter().fold((v, v), |(lo, hi), &k| {
                    (lo.min(m.elevation[k]), hi.max(m.elevation[k]))
                });
                (lo - f * (hi - lo), hi + f * (hi - lo))
            })
            .collect()
    });
    let bounded = |z: &mut [f64], passes: usize| {
        if let Some(b) = &bounds {
            for _ in 0..passes {
                for (w, v) in z.iter_mut().enumerate() {
                    let (lo, hi) = b[cell[w] as usize];
                    *v = v.clamp(lo, hi);
                }
                if restore(z) < BOUND_TOLERANCE {
                    break;
                }
            }
        }
    };
    bounded(&mut z, BOUND_PASSES);
    let mut before = z.clone();
    for _ in 0..s.iterations {
        before.copy_from_slice(&z);
        let old = &z;
        let rows = par_rows(nlat, threads, |i| {
            let [ew, wn, ws] = weights[i];
            let total = 2.0 * ew + wn + ws;
            (0..nlon)
                .map(|j| {
                    let e = old[i * nlon + (j + 1) % nlon];
                    let w = old[i * nlon + (j + nlon - 1) % nlon];
                    let mut v = ew * (e + w);
                    if wn > 0.0 {
                        v += wn * old[(i - 1) * nlon + j];
                    }
                    if ws > 0.0 {
                        v += ws * old[(i + 1) * nlon + j];
                    }
                    let z0 = old[i * nlon + j];
                    z0 + RELAX * (v / total - z0)
                })
                .collect::<Vec<f64>>()
        });
        z = rows.concat();
        restore(&mut z);
        bounded(&mut z, BOUND_PASSES);
    }
    // what the last sweep moved, and the means left
    let (mut step_max, mut sq, mut tot) = (0.0f64, 0.0, 0.0);
    for (i, &a) in area.iter().enumerate() {
        for w in i * nlon..(i + 1) * nlon {
            let r = if s.iterations == 0 {
                0.0
            } else {
                z[w] - before[w]
            };
            step_max = step_max.max(r.abs());
            sq += a * r * r;
            tot += a;
        }
    }
    // the last restoring with bounds runs until the means hold within them
    bounded(&mut z, BOUND_PASSES_LAST);
    let mut sum = vec![0.0; g.len()];
    for (i, &a) in area.iter().enumerate() {
        for w in i * nlon..(i + 1) * nlon {
            sum[cell[w] as usize] += a * z[w];
        }
    }
    let mean_error_max = (0..g.len())
        .filter(|&c| region[c] > 0.0)
        .map(|c| (sum[c] / region[c] - m.elevation[c]).abs())
        .fold(0.0, f64::max);
    let bound_excess_max = bounds.as_ref().map_or(0.0, |b| {
        z.iter()
            .enumerate()
            .map(|(w, &v)| {
                let (lo, hi) = b[cell[w] as usize];
                (lo - v).max(v - hi).max(0.0)
            })
            .fold(0.0, f64::max)
    });
    let continental = cell.iter().map(|&k| m.continental[k as usize]).collect();
    Raster {
        grid: fine,
        z,
        cell,
        continental,
        age,
        belt_since,
        corners: corner,
        report: RasterReport {
            iterations: s.iterations,
            cells_without_pixels,
            last_change_max: step_max,
            last_change_rms: (sq / tot).sqrt(),
            mean_error_max,
            bound_excess_max,
        },
        centres: None,
        shifted_cell: Vec::new(),
        shifted_at: Vec::new(),
        areas: None,
        totals: None,
        free: Vec::new(),
    }
}

/// Σ area · z over the pixels of every region.
fn region_sums(z: &[f64], cell: &[u32], area: &[f64], nlon: usize, regions: usize) -> Vec<f64> {
    let mut sum = vec![0.0; regions];
    for (i, &a) in area.iter().enumerate() {
        for w in i * nlon..(i + 1) * nlon {
            sum[cell[w] as usize] += a * z[w];
        }
    }
    sum
}
