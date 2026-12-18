//! G2 between steps a and b: coasts finer than the cells (owner's ruling on question 200, item 3, and
//! the rulings of 2026-12-19; design `docs/plans/p10-g2-relief.md`, section 8e).
//!
//! In the history a continental margin is a cell edge, so the raster's continental slope follows the
//! icosphere's cells and the grid shows (question 123). Here the crust type becomes a sample of a
//! smooth field and its margin gets detail at every scale down to a pixel:
//!
//! 1. χ(p): the cells' type (1 continental, 0 oceanic) smoothed by a normalised Gaussian of width
//!    [`SIGMA`] cell spacings around every point (the cells within three rings); its 0.5 contour lies
//!    on the cells' bisectors where the margin is straight and rounds its corners.
//! 2. δ(p): a displacement along n̂ = ∇χ/|∇χ| (toward the continent), δ = τ(p) A s n(p): n is unit
//!    fractal noise (gradient-noise octaves as in step b, spectral slope [`COAST_BETA`]), A
//!    [`COAST_AMPLITUDE`] in cell spacings s, τ = 1 − fade(d/s) a taper that is 1 on χ's 0.5 contour
//!    and 0 from one cell spacing away (d = |χ − 0.5| / |∇χ|). |δ| is capped at [`CAP`] s, so a coast
//!    moves inside its cells and never across an ocean cell.
//! 3. The pixel at p takes the relief and the type found at p' = p + δ n̂: z'(p) = z(p') (bilinear on the
//!    raster), continental where χ(p') > ℓ. To first order χ(p') = χ(p) + |∇χ| δ, i.e. the margin is the
//!    ℓ contour of χ + N with N = |∇χ| δ (the accepted design); the exact form keeps type and heights
//!    together. ℓ is chosen so that the continental area equals the history's (ruling 3), per world.
//! 4. The water volume and the solid volume ∫ z are brought to the history's (G1's sums) by
//!    [`super::means::hold_volumes`] (one factor on land heights, one on sea depths; ruling 2).
//!
//! The noise is seeded from the world's seed; every pixel is computed alone and every sum runs serially
//! in pixel order, so the result does not depend on the thread count.

use super::detail::{frame, gradient_noise};
use super::means::{history_volumes, hold_volumes, VolumeReport};
use super::raster::Raster;
use super::{par_rows, Moment};
use crate::grid::{dot, normalize, Icosphere, Rng};

/// Width of the Gaussian that smooths the cells' type, in cell spacings **[choice]**: half a spacing
/// keeps χ's 0.5 contour within the margin cells and makes it smooth.
pub const SIGMA: f64 = 0.5;
/// Largest displacement, in cell spacings (owner, question 200 ruling item 3) **[owner]**.
pub const CAP: f64 = 0.45;
/// Spectral slope of the displacement noise **[candidate, not fitted]**: the fit on ETOPO
/// (`tools/g2_coast_stats.py`) lies beyond the cap (question 201, `docs/progress.md`); 3.0 is the
/// candidate measured there.
pub const COAST_BETA: f64 = 3.0;
/// RMS displacement, in cell spacings **[candidate, not fitted]** (question 201).
pub const COAST_AMPLITUDE: f64 = 0.3;

/// The settings of the coasts step.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct CoastSettings {
    /// Run the step (else the raster goes to step b as it is). Off by default until question 201 is
    /// ruled.
    pub on: bool,
    pub beta: f64,
    pub amplitude: f64,
}

impl Default for CoastSettings {
    fn default() -> Self {
        CoastSettings {
            on: false,
            beta: COAST_BETA,
            amplitude: COAST_AMPLITUDE,
        }
    }
}

/// What the coasts step did. Areas are shares of the sphere.
#[derive(Debug, Clone, PartialEq, serde::Serialize)]
pub struct CoastReport {
    pub beta: f64,
    pub amplitude: f64,
    /// Mean spacing of neighbouring cells \[km\].
    pub spacing_km: f64,
    /// The contour level ℓ chosen (ruling 3).
    pub level: f64,
    /// Continental area: the history's (Σ A_c over continental cells), the raster's pixels before, after.
    pub continental_history: f64,
    pub continental_before: f64,
    pub continental_after: f64,
    /// Land (z > 0): before (the raster) and after.
    pub land_before: f64,
    pub land_after: f64,
    /// Largest |δ| at a pixel whose land/sea changed \[cell spacings\]: a bound on how far a coast moved
    /// (the old coast lies between p and p').
    pub coast_move_max: f64,
    /// Share of the margin pixels (a 4-neighbour of the other crust type, after) where the cap acted.
    pub cap_share: f64,
    /// Margin pixels after.
    pub margin_pixels: usize,
    /// Connected continental pieces after that join pixels of two or more pieces before (the rule "never
    /// across an ocean cell to another continent"); 0 expected.
    pub joined: usize,
    /// Continental pieces before and after (4-connected, longitude wrapped).
    pub pieces_before: usize,
    pub pieces_after: usize,
    /// The raster's land and water volumes before the hold, relative to the history's.
    pub land_volume_before: f64,
    pub water_volume_before: f64,
    pub volumes: VolumeReport,
    /// RMS of the displacement over the margin pixels \[cell spacings\].
    pub delta_rms_margin: f64,
}

fn fade(t: f64) -> f64 {
    t * t * t * (t * (t * 6.0 - 15.0) + 10.0)
}

/// Cells within `rings` neighbour steps of every cell (sorted).
fn rings(g: &Icosphere, rings: usize) -> Vec<Vec<u32>> {
    (0..g.len())
        .map(|k| {
            let mut set = vec![k];
            let mut front = vec![k];
            for _ in 0..rings {
                let mut next = Vec::new();
                for &c in &front {
                    for &n in &g.neighbours[c] {
                        if !set.contains(&n) {
                            set.push(n);
                            next.push(n);
                        }
                    }
                }
                front = next;
            }
            set.sort_unstable();
            set.into_iter().map(|c| c as u32).collect()
        })
        .collect()
}

/// χ and its tangent gradient at the unit vector `q` from the cells `cand`.
fn chi(g: &Icosphere, t: &[f64], cand: &[u32], sigma: f64, q: [f64; 3]) -> (f64, [f64; 3]) {
    let s2 = sigma * sigma;
    let (mut sw, mut st) = (0.0, 0.0);
    let (mut gw, mut gt) = ([0.0; 3], [0.0; 3]);
    for &c in cand {
        let x = g.pos[c as usize];
        let d = [q[0] - x[0], q[1] - x[1], q[2] - x[2]];
        let w = (-dot(d, d) / (2.0 * s2)).exp();
        let tc = t[c as usize];
        sw += w;
        st += tc * w;
        for k in 0..3 {
            let gk = -w * d[k] / s2;
            gw[k] += gk;
            gt[k] += tc * gk;
        }
    }
    let x = st / sw;
    let mut gr = [0.0; 3];
    for k in 0..3 {
        gr[k] = (gt[k] - x * gw[k]) / sw;
    }
    let r = dot(gr, q);
    (x, [gr[0] - r * q[0], gr[1] - r * q[1], gr[2] - r * q[2]])
}

/// Unit-RMS fractal noise on the fine grid: octaves of gradient noise from lattice spacing `first`
/// down to one pixel, amplitudes 2^(−H o), H = (β − 2)/2 (as step b's).
fn noise(r: &Raster, first: f64, beta: f64, seed: u64, threads: usize) -> Vec<f64> {
    let (nlat, nlon) = (r.grid.nlat, r.grid.nlon());
    let mut spacing = vec![first];
    while spacing[spacing.len() - 1] / 2.0 >= r.grid.step() {
        spacing.push(spacing[spacing.len() - 1] / 2.0);
    }
    let mut rng = Rng::new(seed ^ 0xC0A5_7C0A_u64);
    let frames: Vec<[[f64; 3]; 3]> = spacing.iter().map(|_| frame(&mut rng)).collect();
    let seeds: Vec<u64> = spacing.iter().map(|_| rng.next_u64()).collect();
    let row_area: Vec<f64> = (0..nlat).map(|i| r.grid.row_area(i)).collect();
    let rms = |f: &[f64]| {
        let (mut s2, mut t) = (0.0, 0.0);
        for (row, &a) in f.chunks(nlon).zip(&row_area) {
            for v in row {
                s2 += a * v * v;
                t += a;
            }
        }
        (s2 / t).sqrt()
    };
    let h = (beta - 2.0) / 2.0;
    let mut sum = vec![0.0; nlat * nlon];
    for o in 0..spacing.len() {
        let f = par_rows(nlat, threads, |i| {
            (0..nlon)
                .map(|j| {
                    let p = r.grid.pos(i, j);
                    let q = frames[o].map(|a| dot(a, p) / spacing[o]);
                    gradient_noise(seeds[o], q)
                })
                .collect::<Vec<f64>>()
        })
        .concat();
        let a = 2f64.powf(-h * o as f64) / rms(&f);
        for (s, v) in sum.iter_mut().zip(&f) {
            *s += a * v;
        }
    }
    let n = rms(&sum);
    sum.iter().map(|v| v / n).collect()
}

/// Bilinear value of the raster `z` at the unit vector `q` (longitude wrapped, rows clamped).
fn bilinear(r: &Raster, z: &[f64], q: [f64; 3]) -> f64 {
    let (nlat, nlon) = (r.grid.nlat, r.grid.nlon());
    let st = r.grid.step();
    let lat = q[2].clamp(-1.0, 1.0).asin();
    let lon = q[1].atan2(q[0]).rem_euclid(2.0 * std::f64::consts::PI);
    let fi = ((std::f64::consts::FRAC_PI_2 - lat) / st - 0.5).clamp(0.0, (nlat - 1) as f64);
    let fj = lon / st - 0.5;
    let i0 = (fi.floor() as usize).min(nlat - 1);
    let i1 = (i0 + 1).min(nlat - 1);
    let a = fi - i0 as f64;
    let j0f = fj.floor();
    let b = fj - j0f;
    let j0 = (j0f as i64).rem_euclid(nlon as i64) as usize;
    let j1 = (j0 + 1) % nlon;
    let v = |i: usize, j: usize| z[i * nlon + j];
    (1.0 - a) * ((1.0 - b) * v(i0, j0) + b * v(i0, j1))
        + a * ((1.0 - b) * v(i1, j0) + b * v(i1, j1))
}

/// 4-connected pieces of `mask` (longitude wrapped): a label per pixel (u32::MAX outside) and the count.
pub(crate) fn pieces(mask: &[bool], nlat: usize, nlon: usize) -> (Vec<u32>, usize) {
    let mut label = vec![u32::MAX; mask.len()];
    let mut n = 0u32;
    let mut stack = Vec::new();
    for s in 0..mask.len() {
        if !mask[s] || label[s] != u32::MAX {
            continue;
        }
        label[s] = n;
        stack.push(s);
        while let Some(w) = stack.pop() {
            let (i, j) = (w / nlon, w % nlon);
            let mut nb = [usize::MAX; 4];
            if i > 0 {
                nb[0] = w - nlon;
            }
            if i + 1 < nlat {
                nb[1] = w + nlon;
            }
            nb[2] = i * nlon + (j + nlon - 1) % nlon;
            nb[3] = i * nlon + (j + 1) % nlon;
            for &v in &nb {
                if v != usize::MAX && mask[v] && label[v] == u32::MAX {
                    label[v] = n;
                    stack.push(v);
                }
            }
        }
        n += 1;
    }
    (label, n as usize)
}

/// The coasts step on the raster `r` of the moment `m` (module doc): moves `r.z` and `r.continental`.
pub fn shift_coasts(
    m: &Moment,
    r: &mut Raster,
    s: &CoastSettings,
    seed: u64,
    threads: usize,
) -> CoastReport {
    let g = Icosphere::new(m.level);
    let (nlat, nlon) = (r.grid.nlat, r.grid.nlon());
    let row_area: Vec<f64> = (0..nlat).map(|i| r.grid.row_area(i)).collect();
    let sphere: f64 = row_area.iter().sum::<f64>() * nlon as f64;
    // mean spacing of neighbouring cells [rad]
    let (mut ssum, mut sn) = (0.0, 0usize);
    for (k, nb) in g.neighbours.iter().enumerate() {
        for &n in nb {
            ssum += dot(g.pos[k], g.pos[n]).clamp(-1.0, 1.0).acos();
            sn += 1;
        }
    }
    let sp = ssum / sn as f64;
    let sigma = SIGMA * sp;
    let t: Vec<f64> = m
        .continental
        .iter()
        .map(|&c| f64::from(u8::from(c)))
        .collect();
    let near = rings(&g, 3);
    let n = noise(r, 2.0 * g.max_edge(), s.beta, seed, threads);
    // per pixel: displacement, the type value χ(p') and the height z(p')
    let z0 = r.z.clone();
    let per: Vec<(f64, f64, f64, bool)> = par_rows(nlat, threads, |i| {
        (0..nlon)
            .map(|j| {
                let w = i * nlon + j;
                let p = r.grid.pos(i, j);
                let cand = &near[r.cell[w] as usize];
                let (x, gr) = chi(&g, &t, cand, sigma, p);
                let gn = dot(gr, gr).sqrt();
                let tau = if gn > 0.0 {
                    let d = (x - 0.5).abs() / gn;
                    if d >= sp {
                        0.0
                    } else {
                        1.0 - fade(d / sp)
                    }
                } else {
                    0.0
                };
                let raw = tau * s.amplitude * sp * n[w];
                let capped = raw.abs() > CAP * sp;
                let d = raw.clamp(-CAP * sp, CAP * sp);
                if d == 0.0 {
                    return (0.0, x, z0[w], false);
                }
                let u = [gr[0] / gn, gr[1] / gn, gr[2] / gn];
                let q = normalize([p[0] + d * u[0], p[1] + d * u[1], p[2] + d * u[2]]);
                let (xq, _) = chi(&g, &t, cand, sigma, q);
                (d, xq, bilinear(r, &z0, q), capped)
            })
            .collect::<Vec<_>>()
    })
    .concat();
    // the level: the continental area equals the history's (serial, ranks with ties by index)
    let area_of = |w: usize| row_area[w / nlon];
    let hist: f64 = g
        .area
        .iter()
        .zip(&m.continental)
        .filter(|x| *x.1)
        .map(|x| x.0)
        .sum::<f64>();
    let gsum: f64 = g.area.iter().sum();
    let target = hist / gsum * sphere;
    let mut order: Vec<usize> = (0..per.len()).collect();
    order.sort_by(|&a, &b| per[b].1.total_cmp(&per[a].1).then(a.cmp(&b)));
    let mut cum = 0.0;
    let mut level = per[order[order.len() - 1]].1 - 1.0;
    for (k, &w) in order.iter().enumerate() {
        let a = area_of(w);
        if cum + a > target {
            // take the pixel if that comes closer to the target
            let take = k == 0 || cum + a - target < target - cum;
            let (hi, lo) = if take {
                (
                    per[w].1,
                    order.get(k + 1).map_or(per[w].1 - 1.0, |&v| per[v].1),
                )
            } else {
                (per[order[k - 1]].1, per[w].1)
            };
            level = 0.5 * (hi + lo);
            break;
        }
        cum += a;
    }
    let before_cont = r.continental.clone();
    let cont: Vec<bool> = per.iter().map(|x| x.1 > level).collect();
    let mut z: Vec<f64> = per.iter().map(|x| x.2).collect();
    let (lv, wv) = {
        let (mut l, mut wv) = (0.0, 0.0);
        for (w, v) in z0.iter().enumerate() {
            l += area_of(w) * v.max(0.0);
            wv += area_of(w) * (-v).max(0.0);
        }
        (l, wv)
    };
    // the history's volumes on the fine grid's sphere
    let (hl, hw) = history_volumes(&m.elevation, &g.area);
    let scale = sphere / gsum;
    let volumes = hold_volumes(&mut z, &row_area, nlon, (hl * scale, hw * scale));
    // reports (serial)
    let share = |mask: &dyn Fn(usize) -> bool| -> f64 {
        (0..z.len()).filter(|&w| mask(w)).map(area_of).sum::<f64>() / sphere
    };
    let mut move_max: f64 = 0.0;
    let (mut nm, mut ncap, mut d2) = (0usize, 0usize, 0.0);
    for w in 0..z.len() {
        if (z0[w] > 0.0) != (z[w] > 0.0) {
            move_max = move_max.max(per[w].0.abs() / sp);
        }
        let (i, j) = (w / nlon, w % nlon);
        let mut nb = vec![i * nlon + (j + 1) % nlon, i * nlon + (j + nlon - 1) % nlon];
        if i > 0 {
            nb.push(w - nlon);
        }
        if i + 1 < nlat {
            nb.push(w + nlon);
        }
        if nb.iter().any(|&v| cont[v] != cont[w]) {
            nm += 1;
            ncap += usize::from(per[w].3);
            d2 += (per[w].0 / sp).powi(2);
        }
    }
    let (lb, nb) = pieces(&before_cont, nlat, nlon);
    let (la, na) = pieces(&cont, nlat, nlon);
    let mut first = vec![u32::MAX; na];
    let mut joined = vec![false; na];
    for w in 0..cont.len() {
        if la[w] == u32::MAX || lb[w] == u32::MAX {
            continue;
        }
        let a = la[w] as usize;
        if first[a] == u32::MAX {
            first[a] = lb[w];
        } else if first[a] != lb[w] {
            joined[a] = true;
        }
    }
    let rep = CoastReport {
        beta: s.beta,
        amplitude: s.amplitude,
        spacing_km: sp * 6371.0,
        level,
        continental_history: hist / gsum,
        continental_before: share(&|w| before_cont[w]),
        continental_after: share(&|w| cont[w]),
        land_before: share(&|w| z0[w] > 0.0),
        land_after: share(&|w| z[w] > 0.0),
        coast_move_max: move_max,
        cap_share: if nm > 0 { ncap as f64 / nm as f64 } else { 0.0 },
        margin_pixels: nm,
        joined: joined.iter().filter(|&&j| j).count(),
        pieces_before: nb,
        pieces_after: na,
        land_volume_before: lv / (hl * scale),
        water_volume_before: wv / (hw * scale),
        volumes,
        delta_rms_margin: if nm > 0 { (d2 / nm as f64).sqrt() } else { 0.0 },
    };
    r.z = z;
    r.continental = cont;
    rep
}
