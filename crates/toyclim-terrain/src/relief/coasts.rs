//! G2 between steps a and b: coasts finer than the cells (owner's ruling on question 200, item 3; the
//! rulings of 2026-12-19 and on question 201; design `docs/plans/p10-g2-relief.md`, section 8e).
//!
//! In the history a continental margin is a cell edge, so the raster's continental slope follows the
//! icosphere's cells and the grid shows (question 123). Here the crust type becomes a sample of a
//! smooth field and its margin gets detail at every scale down to a pixel:
//!
//! 1. χ(p): the cells' type (1 continental, 0 oceanic) smoothed by a normalised Gaussian of width σ
//!    (settings; [`SIGMA`] cell spacings by default) around every point, over the cells within
//!    ⌈3σ/s + [`CAP_MAX`]⌉ + 1 rings, plus a narrow bump at every thin cell (an island, a one-cell
//!    arm or strait) whose centre the smoothing puts on the wrong side of 0.5, so that they stay.
//!    The bare margin is χ's 0.5 contour.
//! 2. δ(p): a displacement along n̂ = ∇χ/|∇χ| (toward the continent), δ = τ(p) A s n(p): n is unit
//!    fractal noise (gradient-noise octaves as in step b, spectral slope β), A in cell spacings s,
//!    τ = 1 − fade(d / ([`TAPER`] s)) with d = |χ − 0.5| / |∇χ| the distance to the bare margin.
//! 3. The local cap (ruling on question 201, item 2): |δ| ≤ min([`CAP`] w, [`CAP_MAX`] s), w the
//!    distance from the bare margin to the nearest other bare margin on the side the coast moves into
//!    (across the sea when it advances, across the land when it retreats), over a fan of rays ±60°
//!    about the normal ([`FAN_DEG`]), searched to [`CAP_MAX`]/[`CAP`] s. The margin point is found by
//!    marching from the pixel along the normal. Both caps are then smoothed over a few pixels so
//!    that they never exceed the raw cap at any pixel (the cap is a bound, ruling R1 of 2026-12-20).
//!    Wide oceans get room, narrow seas stay open.
//! 4. The pixel at p takes the relief and the type found at p' = p + δ n̂: z'(p) = z(p') (bilinear on the
//!    raster), continental where χ(p') > ℓ. To first order χ(p') = χ(p) + |∇χ| δ, i.e. the margin is the
//!    ℓ contour of χ + N with N = |∇χ| δ (the accepted design). ℓ is chosen so that the continental
//!    area equals the history's, per world. Pieces that would join two of the history's continents
//!    are undone (their changed pixels take back the raster's type and height) and ℓ is chosen again
//!    over the other pixels, until none joins (ruling R2 of 2026-12-20; [`level_and_undo`]).
//! 5. The water volume and the solid volume ∫ z are brought to the history's (G1's sums) by
//!    [`super::means::hold_volumes`] (one factor on land heights, one on sea depths). A hold confined
//!    to the taper band was measured and is reported, not applied (ruling R5 of 2026-12-20: on land
//!    it would change heights by more than the band's own relief; question 203).
//!    Option (c) of question 203, measured behind `hold_width` (off by default; bitwise the global hold
//!    when off): z ← z (1 − c w), w = 1 − fade(D / (W s)) with D the great-circle distance to the bare
//!    margin ([`margin_distance`]), one c for land heights and one for sea depths.
//!
//! Counted, not repaired: seas cut off from the ocean they belonged to.
//!
//! The noise is seeded from the world's seed; every pixel is computed alone and every sum runs serially
//! in pixel order, so the result does not depend on the thread count.

use super::detail::{frame, gradient_noise};
use super::means::{history_volumes, hold_volumes, VolumeReport};
use super::raster::Raster;
use super::{par_rows, Moment};
use crate::grid::{cross, dot, normalize, Icosphere, Rng};

/// Width of the Gaussian that smooths the cells' type, in cell spacings **[choice]**: of those tried
/// (0.5, 0.75, 1.0, 1.25, with the bumps) the smallest whose bare 0.5 contour no longer shows the
/// cells' corners, and the largest that keeps every piece of the history (from 1.0 two-cell arms and
/// straits break) (`docs/figures/P10/g2/coasts_sigma.png`); 180 km at level 5.
pub const SIGMA: f64 = 0.75;
/// The bumps that keep the history's pieces: a thin cell (at most [`BUMP_THIN`] neighbours of its own
/// type: an island, a one-cell arm or strait) whose centre the smoothing puts on the wrong side of 0.5
/// gets a Gaussian of width [`BUMP_WIDTH`] cell spacings that brings its centre to 0.5 ± [`BUMP_MARGIN`]
/// **[choice]**. Other cells are left to the smoothing (that is what removes the corners).
pub const BUMP_WIDTH: f64 = 0.35;
pub const BUMP_MARGIN: f64 = 0.1;
pub const BUMP_THIN: usize = 2;
/// Length of the taper, in cell spacings **[choice]**: longer than the largest move, so a margin can
/// reach its cap.
pub const TAPER: f64 = 2.0;
/// Largest move as a share of the local width of sea or land **[owner]** (question 201).
pub const CAP: f64 = 0.45;
/// Largest move in cell spacings, "about one cell" **[owner]** (question 201).
pub const CAP_MAX: f64 = 1.0;
/// Directions of the search for the other margin, about the normal \[°\] **[choice]**: a fan, so a
/// strait or bay at an angle to the normal is found.
pub const FAN_DEG: [f64; 5] = [-60.0, -30.0, 0.0, 30.0, 60.0];
/// The caps are made smooth fields: a minimum over ±[`CAP_MIN_PX`] pixels, then a mean over
/// ±[`CAP_MEAN_PX`] **[choice]** (a cap that jumps between neighbouring pixels breaks the coast into
/// pixel fragments). The cap is a bound (ruling R1 of 2026-12-20): with the minimum's reach at least
/// the mean's, every value the mean takes at a pixel is a minimum over a box that holds that pixel, so
/// the smoothed cap is never above the raw one; the final cap is min(smoothed, raw) all the same.
pub const CAP_MIN_PX: usize = 3;
/// A ray's crossing counts as another margin only from this distance off the margin along the
/// normal, in pixels **[choice]**: nearer, an oblique ray meets its own coast's pixel staircase.
pub const HIT_MIN_PX: f64 = 2.0;
pub const CAP_MEAN_PX: usize = 3;
/// Spectral slope of the displacement noise **[earth]**: fitted on ETOPO (`docs/tuning.md`).
pub const COAST_BETA: f64 = 3.75;
/// RMS displacement, in cell spacings **[earth]**: fitted on ETOPO (`docs/tuning.md`).
pub const COAST_AMPLITUDE: f64 = 0.9;
/// Rounds of "choose ℓ, undo the pieces that join two of the history's continents" at most (ruling R2
/// of 2026-12-20) **[choice]**; after the last the remaining joins are undone without a new ℓ (counted).
pub const UNDO_ROUNDS: usize = 16;

/// The settings of the coasts step.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct CoastSettings {
    /// Run the step (else the raster goes to step b as it is). Off by default until the owner has
    /// seen the report (ruling on question 201, item 7).
    pub on: bool,
    pub beta: f64,
    pub amplitude: f64,
    /// σ in cell spacings.
    pub sigma: f64,
    /// Question 203, option (c): hold the volumes with a smooth weight w = 1 − fade(D / (W s)) of the
    /// distance D to the bare margin, z ← z (1 − c w), in place of the global factors; `Some(W)` in
    /// cell spacings. None (the default): the global factors, option (a), bitwise as before.
    pub hold_width: Option<f64>,
}

impl Default for CoastSettings {
    fn default() -> Self {
        CoastSettings {
            on: false,
            beta: COAST_BETA,
            amplitude: COAST_AMPLITUDE,
            sigma: SIGMA,
            hold_width: None,
        }
    }
}

/// What the coasts step did. Areas are shares of the sphere.
#[derive(Debug, Clone, PartialEq, serde::Serialize)]
pub struct CoastReport {
    pub beta: f64,
    pub amplitude: f64,
    pub sigma: f64,
    /// Mean spacing of neighbouring cells and σ \[km\].
    pub spacing_km: f64,
    pub sigma_km: f64,
    /// Cells that needed a bump to stay on their side.
    pub bumps: usize,
    /// The contour level ℓ chosen.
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
    /// Largest |δ| over all margin pixels after, whether their side changed or not \[cell spacings\].
    pub margin_move_max: f64,
    /// Largest |δ| − raw cap (the cap of its direction before smoothing, min(0.45 w, 1 cell)) over the
    /// pixels within the taper \[cell spacings\]: ≤ 0 (ruling R1).
    pub cap_excess_max: f64,
    /// Margin pixels after (a 4-neighbour of the other crust type).
    pub margin_pixels: usize,
    /// Shares of the margin pixels where the cap acted: in all, set by a narrow sea, by a narrow land,
    /// by [`CAP_MAX`].
    pub cap_share: f64,
    pub cap_sea_share: f64,
    pub cap_land_share: f64,
    pub cap_max_share: f64,
    /// RMS of δ over the margin pixels \[cell spacings\].
    pub delta_rms_margin: f64,
    /// Continental pieces after that join pixels of two or more of the history's pieces (forbidden; 0
    /// expected), and the pieces before and after (4-connected, longitude wrapped).
    pub joined: usize,
    /// Pieces that joined two of the history's continents and were undone (over all rounds), the pixels
    /// undone, and the rounds of "choose ℓ, check joins" (1: no join; ruling R2).
    pub joined_undone: usize,
    pub undone_pixels: usize,
    pub undo_rounds: usize,
    pub pieces_before: usize,
    pub pieces_after: usize,
    /// Seas cut off: oceanic pieces after that are not the largest part of the history's oceanic piece
    /// they lie in; their number, how many are larger than one mean cell, and their total area.
    pub seas_cut: usize,
    pub seas_cut_cell: usize,
    pub seas_cut_area: f64,
    /// The raster's land and water volumes before the hold, relative to the history's.
    pub land_volume_before: f64,
    pub water_volume_before: f64,
    /// The volume hold applied: one factor on all land heights and one on all sea depths
    /// ([`hold_volumes`]), and the largest change it makes on land and at sea \[m\] (at the highest
    /// peak, the deepest trench). Measured, not applied (ruling R5 of 2026-12-20): the hold confined to
    /// the coasts' taper band, z(1 − c τ), its c for land and sea, the largest change it would make
    /// \[m\], and the band's own relief (RMS of land heights and of sea depths where τ > 0) \[m\].
    pub global_land_factor: f64,
    pub global_water_factor: f64,
    pub global_land_change_max: f64,
    pub global_water_change_max: f64,
    pub band_land_c: f64,
    pub band_water_c: f64,
    pub band_land_change_max: f64,
    pub band_water_change_max: f64,
    pub band_land_rms: f64,
    pub band_water_rms: f64,
    /// Targets, factors and errors of the global hold (applied unless `hold_width` is set).
    pub volumes: VolumeReport,
    /// With `hold_width`: the hold of option (c), applied, beside the global one (question 203).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub wide_hold: Option<WideHold>,
}

/// The volume hold of question 203 option (c), with the global hold (a) on the same band for comparison.
/// Heights and changes in m; the band is where w > 0.
#[derive(Debug, Clone, PartialEq, serde::Serialize)]
pub struct WideHold {
    /// W in cell spacings.
    pub width: f64,
    /// c of land heights and of sea depths (z ← z (1 − c w)); < 1: no height changes sign.
    pub land_c: f64,
    pub water_c: f64,
    /// Relative volume errors after the hold, land / water.
    pub land_error: f64,
    pub water_error: f64,
    /// The highest land pixel before the hold, and its change by (c) and by (a).
    pub peak_height: f64,
    pub peak_change: f64,
    pub peak_change_global: f64,
    /// Largest |change| on land and at sea, by (c).
    pub land_change_max: f64,
    pub water_change_max: f64,
    /// RMS of land heights and of sea depths in the band before the hold, after (c), after (a).
    pub band_land_rms: f64,
    pub band_land_rms_after: f64,
    pub band_land_rms_after_global: f64,
    pub band_water_rms: f64,
    pub band_water_rms_after: f64,
    pub band_water_rms_after_global: f64,
    /// Share of the sphere in the band.
    pub band_area: f64,
}

/// Per pixel, for the tests: δ \[rad\], the raw caps (sea, land) \[rad\], τ.
#[cfg_attr(not(test), allow(dead_code))]
pub(crate) struct CoastFields {
    pub delta: Vec<f64>,
    pub raw_caps: Vec<(f64, f64)>,
    pub tau: Vec<f64>,
    /// The heights before the volume hold \[m\], and the distance to the bare margin \[rad\]
    /// (with `hold_width` only; else empty).
    pub z_pre: Vec<f64>,
    pub distance: Vec<f64>,
}

/// The level ℓ of `x` (per pixel) so that the continental area, `fixed` pixels keeping `fixed_cont`,
/// equals `target` (serial, ranks with ties by index; to within one pixel).
pub(super) fn choose_level(
    x: &[f64],
    fixed: &[bool],
    fixed_cont: &[bool],
    area_of: &dyn Fn(usize) -> f64,
    target: f64,
) -> f64 {
    let held: f64 = (0..x.len())
        .filter(|&w| fixed[w] && fixed_cont[w])
        .map(area_of)
        .sum();
    let target = target - held;
    let mut order: Vec<usize> = (0..x.len()).filter(|&w| !fixed[w]).collect();
    if order.is_empty() {
        return 0.5;
    }
    order.sort_by(|&a, &b| x[b].total_cmp(&x[a]).then(a.cmp(&b)));
    // no continental crust: nothing above the level; all of it: everything
    let mut level = if target <= 0.0 {
        x[order[0]] + 1.0
    } else {
        x[order[order.len() - 1]] - 1.0
    };
    let mut cum = 0.0;
    for (k, &w) in order.iter().enumerate() {
        if target <= 0.0 {
            break;
        }
        let a = area_of(w);
        if cum + a > target {
            // take the pixel if that comes closer to the target
            let take = k == 0 || cum + a - target < target - cum;
            let (hi, lo) = if take {
                (x[w], order.get(k + 1).map_or(x[w] - 1.0, |&v| x[v]))
            } else {
                (x[order[k - 1]], x[w])
            };
            level = 0.5 * (hi + lo);
            break;
        }
        cum += a;
    }
    level
}

/// What [`level_and_undo`] found.
pub(crate) struct Levelled {
    pub level: f64,
    pub cont: Vec<bool>,
    /// Pixels set back to the raster's type (and height).
    pub undone: Vec<bool>,
    pub joined_undone: usize,
    pub undone_pixels: usize,
    pub rounds: usize,
}

/// ℓ chosen so the continental area is `target`, then (ruling R2) every piece that joins two of the
/// history's continents (`before`) has its changed pixels set back and ℓ is chosen again over the
/// others, until no join remains or [`UNDO_ROUNDS`] rounds are done (then the last joins are set back
/// without a new ℓ).
pub(crate) fn level_and_undo(
    x: &[f64],
    before: &[bool],
    nlat: usize,
    nlon: usize,
    area_of: &dyn Fn(usize) -> f64,
    target: f64,
) -> Levelled {
    let mut undone = vec![false; x.len()];
    let (mut joined_undone, mut undone_pixels) = (0, 0);
    let mut rounds = 0;
    loop {
        rounds += 1;
        let level = choose_level(x, &undone, before, area_of, target);
        let mut cont: Vec<bool> = (0..x.len())
            .map(|w| if undone[w] { before[w] } else { x[w] > level })
            .collect();
        let bad = joined_pieces(before, &cont, nlat, nlon);
        if !bad.is_empty() {
            joined_undone += bad.len();
            let (la, _) = pieces(&cont, nlat, nlon);
            for w in 0..cont.len() {
                if la[w] != u32::MAX && bad.binary_search(&la[w]).is_ok() && cont[w] != before[w] {
                    undone[w] = true;
                    undone_pixels += 1;
                    if rounds >= UNDO_ROUNDS {
                        cont[w] = before[w];
                    }
                }
            }
        }
        if bad.is_empty() || rounds >= UNDO_ROUNDS {
            return Levelled {
                level,
                cont,
                undone,
                joined_undone,
                undone_pixels,
                rounds,
            };
        }
    }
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

/// χ and its tangent gradient at the unit vector `q` from the cells `cand`: the smoothed type plus the
/// bumps that keep every cell centre on its own side (`bump` per cell, width `sb`).
fn chi(f: &Field, cand: &[u32], q: [f64; 3]) -> (f64, [f64; 3]) {
    let (mut x, mut gr) = smooth(f.g, f.t, cand, f.sigma, q);
    let s2 = f.sb * f.sb;
    for &c in cand {
        let b = f.bump[c as usize];
        if b == 0.0 {
            continue;
        }
        let p = f.g.pos[c as usize];
        let d = [q[0] - p[0], q[1] - p[1], q[2] - p[2]];
        let w = b * (-dot(d, d) / (2.0 * s2)).exp();
        x += w;
        for k in 0..3 {
            gr[k] -= w * d[k] / s2;
        }
    }
    let r = dot(gr, q);
    (x, [gr[0] - r * q[0], gr[1] - r * q[1], gr[2] - r * q[2]])
}

/// What χ is made of.
struct Field<'a> {
    g: &'a Icosphere,
    t: &'a [f64],
    sigma: f64,
    sb: f64,
    bump: Vec<f64>,
}

/// The smoothed type alone and its tangent gradient.
fn smooth(g: &Icosphere, t: &[f64], cand: &[u32], sigma: f64, q: [f64; 3]) -> (f64, [f64; 3]) {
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

/// Fractional row and column of the unit vector `q` on the fine grid (pixel centres at integers).
fn grid_coords(r: &Raster, q: [f64; 3]) -> (f64, f64) {
    let st = r.grid.step();
    let lat = q[2].clamp(-1.0, 1.0).asin();
    let lon = q[1].atan2(q[0]).rem_euclid(2.0 * std::f64::consts::PI);
    (
        (std::f64::consts::FRAC_PI_2 - lat) / st - 0.5,
        lon / st - 0.5,
    )
}

/// The pixel containing the unit vector `q`.
fn pixel_of(r: &Raster, q: [f64; 3]) -> usize {
    let (nlat, nlon) = (r.grid.nlat, r.grid.nlon());
    let (fi, fj) = grid_coords(r, q);
    let i = ((fi + 0.5).floor().max(0.0) as usize).min(nlat - 1);
    let j = ((fj + 0.5).floor() as i64).rem_euclid(nlon as i64) as usize;
    i * nlon + j
}

/// Bilinear value of the raster `z` at the unit vector `q` (longitude wrapped, rows clamped).
fn bilinear(r: &Raster, z: &[f64], q: [f64; 3]) -> f64 {
    let (nlat, nlon) = (r.grid.nlat, r.grid.nlon());
    let (fi, fj) = grid_coords(r, q);
    let fi = fi.clamp(0.0, (nlat - 1) as f64);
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

/// Labels (sorted) of the pieces of `after` that contain pixels of two or more pieces of `before`.
fn joined_pieces(before: &[bool], after: &[bool], nlat: usize, nlon: usize) -> Vec<u32> {
    let (lb, _) = pieces(before, nlat, nlon);
    let (la, na) = pieces(after, nlat, nlon);
    let join = join_flags(&lb, &la, na);
    (0..na as u32).filter(|&a| join[a as usize]).collect()
}

/// For every piece of `after` (labels `la`), whether it holds pixels of two pieces of `before` (`lb`).
fn join_flags(lb: &[u32], la: &[u32], na: usize) -> Vec<bool> {
    let mut first = vec![u32::MAX; na];
    let mut join = vec![false; na];
    for w in 0..la.len() {
        if la[w] == u32::MAX || lb[w] == u32::MAX {
            continue;
        }
        let a = la[w] as usize;
        if first[a] == u32::MAX {
            first[a] = lb[w];
        } else if first[a] != lb[w] {
            join[a] = true;
        }
    }
    join
}

/// Pieces of `after` that contain pixels of two or more pieces of `before` (the masks' pieces).
fn joined(before: &[bool], after: &[bool], nlat: usize, nlon: usize) -> (usize, usize, usize) {
    let (lb, nb) = pieces(before, nlat, nlon);
    let (la, na) = pieces(after, nlat, nlon);
    let join = join_flags(&lb, &la, na);
    (join.iter().filter(|&&j| j).count(), nb, na)
}

/// Seas cut off: pieces of `after` (oceanic) that are not the largest part of the `before` piece they
/// overlap most. Returns (count, count larger than `cell_area`, total area).
fn seas_cut(
    before: &[bool],
    after: &[bool],
    nlat: usize,
    nlon: usize,
    area: &dyn Fn(usize) -> f64,
    cell_area: f64,
) -> (usize, usize, f64) {
    let (lb, nb) = pieces(before, nlat, nlon);
    let (la, na) = pieces(after, nlat, nlon);
    // area of each after-piece, and its overlap with each before-piece (sparse, in pixel order)
    let mut size = vec![0.0; na];
    let mut overlap: Vec<std::collections::BTreeMap<u32, f64>> = vec![Default::default(); na];
    for w in 0..after.len() {
        if la[w] == u32::MAX {
            continue;
        }
        size[la[w] as usize] += area(w);
        if lb[w] != u32::MAX {
            *overlap[la[w] as usize].entry(lb[w]).or_insert(0.0) += area(w);
        }
    }
    // the before-piece each after-piece belongs to (largest overlap; none if it lies on former land)
    let home: Vec<Option<u32>> = overlap
        .iter()
        .map(|m| {
            m.iter()
                .max_by(|a, b| a.1.total_cmp(b.1).then(b.0.cmp(a.0)))
                .map(|(&k, _)| k)
        })
        .collect();
    let mut largest = vec![(f64::NEG_INFINITY, usize::MAX); nb];
    for (a, h) in home.iter().enumerate() {
        if let Some(h) = h {
            let l = &mut largest[*h as usize];
            if size[a] > l.0 {
                *l = (size[a], a);
            }
        }
    }
    let (mut n, mut big, mut tot) = (0, 0, 0.0);
    for (a, h) in home.iter().enumerate() {
        if let Some(h) = h {
            if largest[*h as usize].1 != a {
                n += 1;
                big += usize::from(size[a] > cell_area);
                tot += size[a];
            }
        }
    }
    (n, big, tot)
}

/// The coasts step on the raster `r` of the moment `m` (module doc): moves `r.z` and `r.continental`.
pub fn shift_coasts(
    m: &Moment,
    r: &mut Raster,
    s: &CoastSettings,
    seed: u64,
    threads: usize,
) -> CoastReport {
    shift_coasts_fields(m, r, s, seed, threads).0
}

/// [`shift_coasts`] with the per-pixel fields (for the tests).
pub(crate) fn shift_coasts_fields(
    m: &Moment,
    r: &mut Raster,
    s: &CoastSettings,
    seed: u64,
    threads: usize,
) -> (CoastReport, CoastFields) {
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
    let sigma = s.sigma * sp;
    let t: Vec<f64> = m
        .continental
        .iter()
        .map(|&c| f64::from(u8::from(c)))
        .collect();
    // rings: 3σ around the point and the largest move (CAP_MAX) beyond it
    let near = rings(&g, (3.0 * s.sigma + CAP_MAX).ceil() as usize + 1);
    let mut field = Field {
        g: &g,
        t: &t,
        sigma,
        sb: BUMP_WIDTH * sp,
        bump: vec![0.0; g.len()],
    };
    field.bump = (0..g.len())
        .map(|c| {
            let x = smooth(&g, &t, &near[c], sigma, g.pos[c]).0;
            let same = g.neighbours[c]
                .iter()
                .filter(|&&n| (t[n] > 0.5) == (t[c] > 0.5))
                .count();
            if same > BUMP_THIN {
                return 0.0;
            }
            let want = if t[c] > 0.5 {
                (0.5 + BUMP_MARGIN).max(x)
            } else {
                (0.5 - BUMP_MARGIN).min(x)
            };
            want - x
        })
        .collect();
    let bumps = field.bump.iter().filter(|&&b| b != 0.0).count();
    let n = noise(r, 2.0 * g.max_edge(), s.beta, seed, threads);
    // pass 1: χ and its gradient at every pixel, the bare margin
    let bare: Vec<(f64, [f64; 3])> = par_rows(nlat, threads, |i| {
        (0..nlon)
            .map(|j| {
                let w = i * nlon + j;
                chi(&field, &near[r.cell[w] as usize], r.grid.pos(i, j))
            })
            .collect::<Vec<_>>()
    })
    .concat();
    let land0: Vec<bool> = bare.iter().map(|b| b.0 > 0.5).collect();
    // pass 2: the caps. At every pixel within the taper: the bare margin's point m (marched from the
    // pixel along the normal toward the other type) and the widths beyond it, of sea (the coast
    // advancing) and of land (the coast retreating), each the nearest other margin over a fan of rays.
    let z0 = r.z.clone();
    let reach = CAP_MAX / CAP * sp;
    let ray_step = 0.5 * r.grid.step();
    let big = CAP_MAX * sp;
    let along = |o: [f64; 3], dir: [f64; 3], t: f64| {
        normalize([o[0] + t * dir[0], o[1] + t * dir[1], o[2] + t * dir[2]])
    };
    let raw_caps: Vec<(f64, f64)> = par_rows(nlat, threads, |i| {
        (0..nlon)
            .map(|j| {
                let w = i * nlon + j;
                let p = r.grid.pos(i, j);
                let (x, gr) = bare[w];
                let gn = dot(gr, gr).sqrt();
                if gn <= 0.0 || (x - 0.5).abs() / gn >= TAPER * sp {
                    return (big, big);
                }
                let u = [gr[0] / gn, gr[1] / gn, gr[2] / gn];
                let own = land0[w];
                let toward = if own { [-u[0], -u[1], -u[2]] } else { u };
                let mut tm = None;
                let mut t = 0.0;
                while t <= TAPER * sp + ray_step {
                    if land0[pixel_of(r, along(p, toward, t))] != own {
                        tm = Some(t);
                        break;
                    }
                    t += ray_step;
                }
                let Some(tm) = tm else {
                    return (big, big);
                };
                let mpt = along(p, toward, tm);
                let width = |side_land: bool| -> f64 {
                    let nrm = if side_land { u } else { [-u[0], -u[1], -u[2]] };
                    let e = normalize(cross(nrm, mpt));
                    let mut wmin = f64::INFINITY;
                    for &ang in &FAN_DEG {
                        let (sa, ca) = ang.to_radians().sin_cos();
                        let dir = [
                            ca * nrm[0] + sa * e[0],
                            ca * nrm[1] + sa * e[1],
                            ca * nrm[2] + sa * e[2],
                        ];
                        // leave the margin into the side first; the next margin is where it changes back
                        let mut left = false;
                        let mut t = ray_step;
                        while t <= reach.min(wmin) {
                            let l = land0[pixel_of(r, along(mpt, dir, t))];
                            if !left {
                                left = l == side_land;
                            } else if l != side_land && t * ca >= HIT_MIN_PX * r.grid.step() {
                                // (closer to the margin along the normal it is the own coast's
                                // pixel staircase, not another margin)
                                wmin = wmin.min(t);
                                break;
                            }
                            t += ray_step;
                        }
                    }
                    (CAP * wmin).min(big)
                };
                (width(false), width(true))
            })
            .collect::<Vec<_>>()
    })
    .concat();
    // the caps as smooth fields: a minimum over (2·CAP_MIN_PX + 1)² pixels, then a mean over
    // (2·CAP_MEAN_PX + 1)² (longitude wrapped, rows clamped), so the displacement has no jumps
    let filter = |v: &[f64], k: usize, min: bool| -> Vec<f64> {
        par_rows(nlat, threads, |i| {
            (0..nlon)
                .map(|j| {
                    let mut acc = if min { f64::INFINITY } else { 0.0 };
                    let mut n = 0.0;
                    for di in -(k as i64)..=k as i64 {
                        let ii = (i as i64 + di).clamp(0, nlat as i64 - 1) as usize;
                        for dj in -(k as i64)..=k as i64 {
                            let jj = (j as i64 + dj).rem_euclid(nlon as i64) as usize;
                            let x = v[ii * nlon + jj];
                            if min {
                                acc = acc.min(x);
                            } else {
                                acc += x;
                                n += 1.0;
                            }
                        }
                    }
                    if min {
                        acc
                    } else {
                        acc / n
                    }
                })
                .collect::<Vec<f64>>()
        })
        .concat()
    };
    let cs: Vec<f64> = raw_caps.iter().map(|c| c.0).collect();
    let cl: Vec<f64> = raw_caps.iter().map(|c| c.1).collect();
    // the final cap is a bound (ruling R1): never above the raw cap at the pixel
    let bound = |sm: Vec<f64>, raw: &[f64]| -> Vec<f64> {
        sm.into_iter().zip(raw).map(|(a, &b)| a.min(b)).collect()
    };
    let cap_sea = bound(
        filter(&filter(&cs, CAP_MIN_PX, true), CAP_MEAN_PX, false),
        &cs,
    );
    let cap_land = bound(
        filter(&filter(&cl, CAP_MIN_PX, true), CAP_MEAN_PX, false),
        &cl,
    );
    // pass 3: the displacement, the type value χ(p') and the height z(p')
    // (δ, χ(p'), z(p'), cap code: 0 none, 1 sea, 2 land, 3 CAP_MAX, τ)
    let per: Vec<(f64, f64, f64, u8, f64)> = par_rows(nlat, threads, |i| {
        (0..nlon)
            .map(|j| {
                let w = i * nlon + j;
                let p = r.grid.pos(i, j);
                let (x, gr) = bare[w];
                let gn = dot(gr, gr).sqrt();
                if gn <= 0.0 {
                    return (0.0, x, z0[w], 0, 0.0);
                }
                let d = (x - 0.5).abs() / gn;
                if d >= TAPER * sp {
                    return (0.0, x, z0[w], 0, 0.0);
                }
                let tau = 1.0 - fade(d / (TAPER * sp));
                let raw = tau * s.amplitude * sp * n[w];
                if raw == 0.0 {
                    return (0.0, x, z0[w], 0, tau);
                }
                // raw > 0: p takes from inland, the coast advances into the sea (the sea's width caps)
                let cap = if raw > 0.0 { cap_sea[w] } else { cap_land[w] };
                let code = if cap >= big * (1.0 - 1e-12) {
                    3
                } else if raw > 0.0 {
                    1
                } else {
                    2
                };
                let capped = raw.abs() > cap;
                let dl = raw.clamp(-cap, cap);
                let u = [gr[0] / gn, gr[1] / gn, gr[2] / gn];
                let q = normalize([p[0] + dl * u[0], p[1] + dl * u[1], p[2] + dl * u[2]]);
                let (xq, _) = chi(&field, &near[r.cell[w] as usize], q);
                (
                    dl,
                    xq,
                    bilinear(r, &z0, q),
                    if capped { code } else { 0 },
                    tau,
                )
            })
            .collect::<Vec<_>>()
    })
    .concat();
    // the level: the continental area equals the history's; pieces that would join two of the
    // history's continents are set back and the level chosen again (ruling R2)
    let area_of = |w: usize| row_area[w / nlon];
    let gsum: f64 = g.area.iter().sum();
    let hist: f64 = g
        .area
        .iter()
        .zip(&m.continental)
        .filter(|x| *x.1)
        .map(|x| x.0)
        .sum::<f64>();
    let target = hist / gsum * sphere;
    let before_cont = r.continental.clone();
    let xq: Vec<f64> = per.iter().map(|x| x.1).collect();
    let lv = level_and_undo(&xq, &before_cont, nlat, nlon, &area_of, target);
    let (level, cont) = (lv.level, lv.cont);
    let z: Vec<f64> = per
        .iter()
        .zip(&lv.undone)
        .enumerate()
        .map(|(w, (x, &u))| if u { z0[w] } else { x.2 })
        .collect();
    let (lvol, wvol) = {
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
    let targets = (hl * scale, hw * scale);
    // the global hold applied; the band hold measured (ruling R5)
    let tau: Vec<f64> = per.iter().map(|x| x.4).collect();
    let mut zg = z.clone();
    let volumes = hold_volumes(&mut zg, &row_area, nlon, targets);
    let mut zb = z.clone();
    let band = hold_band(&mut zb, &tau, &row_area, nlon, targets);
    let change_max = |za: &[f64], land: bool| -> f64 {
        za.iter()
            .zip(&z)
            .filter(|(_, &v)| (v > 0.0) == land)
            .map(|(a, b)| (a - b).abs())
            .fold(0.0, f64::max)
    };
    let (gl_max, gw_max) = (change_max(&zg, true), change_max(&zg, false));
    let (bl_max, bw_max) = (change_max(&zb, true), change_max(&zb, false));
    let z_pre = z.clone();
    // question 203 (c): the wider weight, applied in place of the global hold when set
    let (z, wide_hold, distance) = match s.hold_width {
        None => (zg, None, Vec::new()),
        Some(wd) => {
            let dist = margin_distance(r, &land0);
            let wgt: Vec<f64> = dist
                .iter()
                .map(|&d| {
                    if d >= wd * sp {
                        0.0
                    } else {
                        1.0 - fade(d / (wd * sp))
                    }
                })
                .collect();
            let mut zc = z.clone();
            let hb = hold_band(&mut zc, &wgt, &row_area, nlon, targets);
            let (l1, w1) = {
                let (mut l, mut wv) = (0.0, 0.0);
                for (w, v) in zc.iter().enumerate() {
                    l += area_of(w) * v.max(0.0);
                    wv += area_of(w) * (-v).max(0.0);
                }
                (l, wv)
            };
            let rel = |a: f64, b: f64| if b > 0.0 { (a - b).abs() / b } else { 0.0 };
            // the highest land pixel before the hold (the first in pixel order on a tie)
            let mut ip = 0;
            for (w, v) in z.iter().enumerate() {
                if *v > z[ip] {
                    ip = w;
                }
            }
            let rms = |za: &[f64], land: bool| -> f64 {
                let (mut s2, mut a) = (0.0, 0.0);
                for (w, (v, &t)) in za.iter().zip(&wgt).enumerate() {
                    if t > 0.0 && (z[w] > 0.0) == land {
                        s2 += area_of(w) * v * v;
                        a += area_of(w);
                    }
                }
                if a > 0.0 {
                    (s2 / a).sqrt()
                } else {
                    0.0
                }
            };
            let band_area = (0..z.len())
                .filter(|&w| wgt[w] > 0.0)
                .map(area_of)
                .sum::<f64>()
                / sphere;
            let wh = WideHold {
                width: wd,
                land_c: hb.land_c,
                water_c: hb.water_c,
                land_error: rel(l1, targets.0),
                water_error: rel(w1, targets.1),
                peak_height: z[ip],
                peak_change: zc[ip] - z[ip],
                peak_change_global: zg[ip] - z[ip],
                land_change_max: change_max(&zc, true),
                water_change_max: change_max(&zc, false),
                band_land_rms: rms(&z, true),
                band_land_rms_after: rms(&zc, true),
                band_land_rms_after_global: rms(&zg, true),
                band_water_rms: rms(&z, false),
                band_water_rms_after: rms(&zc, false),
                band_water_rms_after_global: rms(&zg, false),
                band_area,
            };
            (zc, Some(wh), dist)
        }
    };
    // reports (serial)
    let share = |mask: &dyn Fn(usize) -> bool| -> f64 {
        (0..z.len()).filter(|&w| mask(w)).map(area_of).sum::<f64>() / sphere
    };
    let mut move_max: f64 = 0.0;
    let mut margin_move: f64 = 0.0;
    let mut excess = f64::NEG_INFINITY;
    let (mut nm, mut d2) = (0usize, 0.0);
    let mut ncap = [0usize; 4];
    for w in 0..z.len() {
        if (z0[w] > 0.0) != (z[w] > 0.0) {
            move_max = move_max.max(per[w].0.abs() / sp);
        }
        if per[w].4 > 0.0 {
            let raw = if per[w].0 > 0.0 {
                raw_caps[w].0
            } else {
                raw_caps[w].1
            };
            excess = excess.max((per[w].0.abs() - raw) / sp);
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
            ncap[per[w].3 as usize] += 1;
            d2 += (per[w].0 / sp).powi(2);
            margin_move = margin_move.max(per[w].0.abs() / sp);
        }
    }
    let frac = |k: usize| {
        if nm > 0 {
            ncap[k] as f64 / nm as f64
        } else {
            0.0
        }
    };
    let (joined, pieces_before, pieces_after) = joined(&before_cont, &cont, nlat, nlon);
    let sea_b: Vec<bool> = before_cont.iter().map(|&c| !c).collect();
    let sea_a: Vec<bool> = cont.iter().map(|&c| !c).collect();
    let (cut, cut_cell, cut_area) = seas_cut(
        &sea_b,
        &sea_a,
        nlat,
        nlon,
        &area_of,
        gsum / g.len() as f64 * scale,
    );
    let rep = CoastReport {
        beta: s.beta,
        amplitude: s.amplitude,
        sigma: s.sigma,
        spacing_km: sp * 6371.0,
        sigma_km: sigma * 6371.0,
        bumps,
        level,
        continental_history: hist / gsum,
        continental_before: share(&|w| before_cont[w]),
        continental_after: share(&|w| cont[w]),
        land_before: share(&|w| z0[w] > 0.0),
        land_after: share(&|w| z[w] > 0.0),
        coast_move_max: move_max,
        margin_move_max: margin_move,
        cap_excess_max: if excess.is_finite() { excess } else { 0.0 },
        margin_pixels: nm,
        cap_share: frac(1) + frac(2) + frac(3),
        cap_sea_share: frac(1),
        cap_land_share: frac(2),
        cap_max_share: frac(3),
        delta_rms_margin: if nm > 0 { (d2 / nm as f64).sqrt() } else { 0.0 },
        joined,
        joined_undone: lv.joined_undone,
        undone_pixels: lv.undone_pixels,
        undo_rounds: lv.rounds,
        pieces_before,
        pieces_after,
        seas_cut: cut,
        seas_cut_cell: cut_cell,
        seas_cut_area: cut_area / sphere,
        land_volume_before: if hl > 0.0 { lvol / (hl * scale) } else { 0.0 },
        water_volume_before: if hw > 0.0 { wvol / (hw * scale) } else { 0.0 },
        global_land_factor: volumes.land_factor,
        global_water_factor: volumes.water_factor,
        global_land_change_max: gl_max,
        global_water_change_max: gw_max,
        band_land_c: band.land_c,
        band_water_c: band.water_c,
        band_land_change_max: bl_max,
        band_water_change_max: bw_max,
        band_land_rms: band.land_rms,
        band_water_rms: band.water_rms,
        volumes,
        wide_hold,
    };
    r.z = z;
    r.continental = cont;
    let fields = CoastFields {
        delta: per.iter().map(|x| x.0).collect(),
        raw_caps,
        tau,
        z_pre,
        distance,
    };
    (rep, fields)
}

/// What [`hold_band`] found.
struct BandHold {
    land_c: f64,
    water_c: f64,
    land_rms: f64,
    water_rms: f64,
}

/// The volume hold where the coasts moved, measured (ruling R5): z ← z (1 − c τ), one c for land
/// heights and one for sea depths, so the volumes land on `targets` \[sr·m\]; τ is the taper (smooth,
/// 1 at the bare margin, 0 from two cells off it), so nothing changes beyond it and no height changes
/// sign while c < 1. Also the RMS of the land heights and sea depths where τ > 0 (the band's own
/// relief).
fn hold_band(
    z: &mut [f64],
    tau: &[f64],
    row_area: &[f64],
    nlon: usize,
    (land, water): (f64, f64),
) -> BandHold {
    let (mut l0, mut w0, mut lt, mut wt) = (0.0, 0.0, 0.0, 0.0);
    let (mut sl, mut al, mut sw, mut aw) = (0.0, 0.0, 0.0, 0.0);
    for (k, (v, &t)) in z.iter().zip(tau).enumerate() {
        let a = row_area[k / nlon];
        l0 += a * v.max(0.0);
        w0 += a * (-v).max(0.0);
        lt += a * v.max(0.0) * t;
        wt += a * (-v).max(0.0) * t;
        if t > 0.0 {
            if *v > 0.0 {
                sl += a * v * v;
                al += a;
            } else {
                sw += a * v * v;
                aw += a;
            }
        }
    }
    let lc = if lt > 0.0 { (l0 - land) / lt } else { 0.0 };
    let wc = if wt > 0.0 { (w0 - water) / wt } else { 0.0 };
    for (v, &t) in z.iter_mut().zip(tau) {
        let c = if *v > 0.0 { lc } else { wc };
        *v *= 1.0 - c * t;
    }
    BandHold {
        land_c: lc,
        water_c: wc,
        land_rms: if al > 0.0 { (sl / al).sqrt() } else { 0.0 },
        water_rms: if aw > 0.0 { (sw / aw).sqrt() } else { 0.0 },
    }
}

/// Great-circle distance \[rad\] from every pixel to the nearest pixel of the bare margin (a pixel
/// with a 4-neighbour on the other side of `land`; longitude wrapped), by a nearest-source
/// propagation (Dijkstra over the 8 neighbours, each pixel taking the source of the neighbour that
/// reached it first and the exact distance to that source). Serial, so it does not depend on the
/// thread count. Without any margin every distance is infinite.
pub(crate) fn margin_distance(r: &Raster, land: &[bool]) -> Vec<f64> {
    use std::cmp::Reverse;
    use std::collections::BinaryHeap;
    let (nlat, nlon) = (r.grid.nlat, r.grid.nlon());
    let n = nlat * nlon;
    let pos: Vec<[f64; 3]> = (0..n).map(|w| r.grid.pos(w / nlon, w % nlon)).collect();
    // the angle between two unit vectors from their chord (accurate at small angles)
    let ang = |a: [f64; 3], b: [f64; 3]| -> f64 {
        let d = [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
        2.0 * (0.5 * dot(d, d).sqrt()).min(1.0).asin()
    };
    let mut dist = vec![f64::INFINITY; n];
    let mut src = vec![u32::MAX; n];
    let mut heap = BinaryHeap::new();
    for w in 0..n {
        let (i, j) = (w / nlon, w % nlon);
        let mut nb = vec![i * nlon + (j + 1) % nlon, i * nlon + (j + nlon - 1) % nlon];
        if i > 0 {
            nb.push(w - nlon);
        }
        if i + 1 < nlat {
            nb.push(w + nlon);
        }
        if nb.iter().any(|&v| land[v] != land[w]) {
            dist[w] = 0.0;
            src[w] = w as u32;
            heap.push(Reverse((0u64, w as u32)));
        }
    }
    while let Some(Reverse((db, w))) = heap.pop() {
        let w = w as usize;
        if db != dist[w].to_bits() {
            continue;
        }
        let (i, j) = (w / nlon, w % nlon);
        let s0 = src[w] as usize;
        for di in -1i64..=1 {
            let ii = i as i64 + di;
            if ii < 0 || ii >= nlat as i64 {
                continue;
            }
            for dj in -1i64..=1 {
                if di == 0 && dj == 0 {
                    continue;
                }
                let jj = (j as i64 + dj).rem_euclid(nlon as i64) as usize;
                let v = ii as usize * nlon + jj;
                let d = ang(pos[v], pos[s0]);
                if d < dist[v] {
                    dist[v] = d;
                    src[v] = s0 as u32;
                    heap.push(Reverse((d.to_bits(), v as u32)));
                }
            }
        }
    }
    dist
}
