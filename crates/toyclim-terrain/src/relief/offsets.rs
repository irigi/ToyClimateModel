//! Offsets on the noisy distances of [`super::centres`], so that every cell owns its proper area again and every area of
//! [`super::areas`] has the mean of the history's values (question 416; design `docs/plans/p10-g2-relief.md`, section 8f,
//! "Round two"): the outlines move sideways, no height is lifted.
//!
//! The weight of cell k at pixel p is w_k ∝ exp(E_k(p) + b_k + λ(p) z_k), E_k = −d'_k² / 2σ², Σ w_k = 1.
//! - b_k, one number a cell: grows by ln(proper / owned area) every round (Sinkhorn's fixed point).
//! - λ(p), linear in the triangles between the area centres: moves the outlines between high and low cells where an
//!   area's mean is off; a damped Newton step a round, |λ| × (standard deviation of the cells in reach) at most [`TILT_MAX`].
//!
//! Every height stays a mean of cell values with positive weights. At the place whose shifted position is the centre of
//! cell k, cell k has the largest weight: b_k is raised where it has not, and the limit of λ halved there if that cannot
//! be had.
//! All sums run over fixed bands of rows, so the number of threads does not matter.

use super::areas::Areas;
use super::{par_rows, FineGrid};

/// Rounds at most, the tolerance of a cell's area (part of its own) and of an area's mean \[m\] **[choice]**.
pub const ROUNDS: usize = 400;
pub const AREA_TOLERANCE: f64 = 0.02;
pub const MEAN_TOLERANCE: f64 = 1.0;
/// Largest tilt, in standard deviations of the cells in reach, and the part of a Newton step taken **[choice]**.
pub const TILT_MAX: f64 = 4.0;
const TILT_STEP: f64 = 0.5;
/// Least variance a step divides by, as a part of that of the cells in reach: where the weights are sharp the step would
/// jump from limit to limit **[choice]**.
const LEAST_VARIANCE: f64 = 0.05;
/// Every how many rounds the centres are looked at, and the passes of raising before λ is halved **[choice]**.
const CENTRES_EVERY: usize = 10;
const RAISING_PASSES: usize = 30;
/// Cells raised by more than this part of the largest raise count as those raised most **[choice]**.
const RAISED_MOST: f64 = 0.9;
/// Largest change of b in a round, and the share of a corner below which it does not count **[choice]**.
const RAISE_MAX: f64 = 2.0;
const LEAST_SHARE: f32 = 0.02;
/// By how much the own cell must win at its centre **[choice]**.
const WIN: f64 = 1e-6;
/// Rows of a band.
const BAND: usize = 16;

/// Pixels or centres with the cells in their reach: `stride` places each, the unused ones with E = −∞.
pub(super) struct Reach {
    pub stride: usize,
    pub cells: Vec<u32>,
    pub energy: Vec<f64>,
    /// The triangle of area centres around each, with its weights.
    pub corners: Vec<[(u32, f32); 3]>,
}

/// The offsets found.
pub(super) struct Offsets {
    pub b: Vec<f64>,
    pub tilt: Vec<f64>,
}

/// What [`solve`] did.
#[derive(Debug, Clone, Copy, PartialEq, Default, serde::Serialize)]
pub struct OffsetReport {
    pub rounds: usize,
    /// Cells more than 2 % and more than 5 % off their proper area, and the worst (part of its own).
    pub cells_off_2: usize,
    pub cells_off_5: usize,
    pub worst_cell: f64,
    /// Largest error of an area's mean \[m\], areas more than 1 m off, areas at the largest tilt.
    pub worst_mean: f64,
    pub areas_off: usize,
    pub areas_at_limit: usize,
    /// Cells raised to keep their centre, and areas whose λ was halved, in all rounds together; centres that are
    /// not with their cell at the end.
    pub raised: usize,
    pub halved: usize,
    pub centres_lost: usize,
}

impl Reach {
    fn tilt(&self, w: usize, o: &Offsets) -> f64 {
        self.corners[w]
            .iter()
            .map(|&(k, f)| f as f64 * o.tilt[k as usize])
            .sum()
    }

    /// The weights at place `w` (sum 1) into `out`, and which one is largest.
    pub fn weights(&self, w: usize, z: &[f64], o: &Offsets, out: &mut [f64]) -> usize {
        let tilt = self.tilt(w, o);
        let r = w * self.stride..(w + 1) * self.stride;
        let mut top = 0;
        for (x, (&k, &e)) in self.cells[r.clone()]
            .iter()
            .zip(&self.energy[r])
            .enumerate()
        {
            out[x] = e + o.b[k as usize] + tilt * z[k as usize];
            if out[x] > out[top] {
                top = x;
            }
        }
        let max = out[top];
        let mut sum = 0.0;
        for v in out.iter_mut() {
            *v = (*v - max).exp();
            sum += *v;
        }
        out.iter_mut().for_each(|v| *v /= sum);
        top
    }
}

/// Owned area of every cell, mean of z and mean variance of z under the weights of every area.
struct Sums {
    owned: Vec<f64>,
    mean: Vec<f64>,
    variance: Vec<f64>,
}

fn sums(
    fine: FineGrid,
    reach: &Reach,
    areas: &Areas,
    z: &[f64],
    o: &Offsets,
    size: &[f64],
    threads: usize,
) -> Sums {
    let nlon = fine.nlon();
    let bands = par_rows(fine.nlat.div_ceil(BAND), threads, |t| {
        let (mut owned, mut mean, mut variance) = (
            vec![0.0; z.len()],
            vec![0.0; size.len()],
            vec![0.0; size.len()],
        );
        let mut f = vec![0.0; reach.stride];
        for i in t * BAND..((t + 1) * BAND).min(fine.nlat) {
            let a = fine.row_area(i);
            for w in i * nlon..(i + 1) * nlon {
                reach.weights(w, z, o, &mut f);
                let (mut m, mut q) = (0.0, 0.0);
                for (&k, &v) in reach.cells[w * reach.stride..].iter().zip(&f) {
                    owned[k as usize] += a * v;
                    m += v * z[k as usize];
                    q += v * z[k as usize] * z[k as usize];
                }
                let c = areas.cell[w] as usize;
                mean[c] += a * m;
                variance[c] += a * (q - m * m).max(0.0);
            }
        }
        (owned, mean, variance)
    });
    let mut s = Sums {
        owned: vec![0.0; z.len()],
        mean: vec![0.0; size.len()],
        variance: vec![0.0; size.len()],
    };
    for (a, b, c) in bands {
        for (to, from) in [(&mut s.owned, a), (&mut s.mean, b), (&mut s.variance, c)] {
            to.iter_mut().zip(from).for_each(|(x, y)| *x += y);
        }
    }
    for (c, &a) in size.iter().enumerate() {
        if a > 0.0 {
            s.mean[c] /= a;
            s.variance[c] /= a;
        }
    }
    s
}

/// Standard deviation of the cells in reach of every area's pixels, each counted as often as it is in reach.
fn in_reach(fine: FineGrid, reach: &Reach, areas: &Areas, z: &[f64], n: usize) -> Vec<f64> {
    let mut s = vec![(0.0, 0.0, 0.0); n];
    for (w, &c) in areas.cell.iter().enumerate() {
        let a = fine.row_area(w / fine.nlon());
        let r = w * reach.stride..(w + 1) * reach.stride;
        for (&k, &e) in reach.cells[r.clone()].iter().zip(&reach.energy[r]) {
            if e.is_finite() {
                let (s, v) = (&mut s[c as usize], z[k as usize]);
                s.0 += a;
                s.1 += a * v;
                s.2 += a * v * v;
            }
        }
    }
    s.iter()
        .map(|&(a, m, q)| {
            if a > 0.0 {
                (q / a - (m / a).powi(2)).max(0.0).sqrt()
            } else {
                0.0
            }
        })
        .collect()
}

/// How much cell k is short of winning at its own centre (its place 0), if it is.
fn short(centres: &Reach, k: usize, z: &[f64], o: &Offsets) -> f64 {
    let tilt = centres.tilt(k, o);
    let value = |x: usize| {
        let c = centres.cells[k * centres.stride + x] as usize;
        centres.energy[k * centres.stride + x] + o.b[c] + tilt * z[c]
    };
    let best = (1..centres.stride).fold(f64::NEG_INFINITY, |a, x| a.max(value(x)));
    best + WIN - value(0)
}

/// Raise b until every cell wins at its centre; where that does not end, start again with the limit of λ halved around the cells raised
/// most. Returns whether anything was changed.
fn keep_centres(
    centres: &Reach,
    z: &[f64],
    o: &mut Offsets,
    limit: &mut [f64],
    rep: &mut OffsetReport,
) -> bool {
    let start = o.b.clone();
    let mut raised = vec![false; z.len()];
    // λ = 0 always ends: E at a centre is largest for its own cell. 60 halvings are as good as that.
    for round in 0..60 {
        for _ in 0..RAISING_PASSES {
            let mut any = false;
            for (k, up) in raised.iter_mut().enumerate() {
                let s = short(centres, k, z, o);
                if s > 0.0 {
                    o.b[k] += s + WIN;
                    *up = true;
                    any = true;
                }
            }
            if !any {
                rep.raised += raised.iter().filter(|r| **r).count();
                return round > 0 || raised.contains(&true);
            }
        }
        let grown: Vec<f64> = o.b.iter().zip(&start).map(|(a, b)| a - b).collect();
        let most = grown.iter().fold(0.0, |a: f64, &v| a.max(v));
        let mut around: Vec<u32> = (0..z.len())
            .filter(|&k| grown[k] > RAISED_MOST * most)
            .flat_map(|k| centres.corners[k])
            .filter(|&(_, f)| f > LEAST_SHARE)
            .map(|(a, _)| a)
            .collect();
        around.sort_unstable();
        around.dedup();
        rep.halved += around.len();
        for a in around {
            let (t, l) = (&mut o.tilt[a as usize], &mut limit[a as usize]);
            *l *= 0.5;
            *t = t.clamp(-*l, *l);
        }
        o.b.copy_from_slice(&start);
        raised.fill(false);
    }
    true
}

/// Find the offsets: `proper` is the area each cell should own \[sr\], `centres` the reach of the places that look up the
/// cells' centres, own cell first.
pub(super) fn solve(
    fine: FineGrid,
    reach: &Reach,
    centres: &Reach,
    areas: &Areas,
    z: &[f64],
    proper: &[f64],
    threads: usize,
) -> (Offsets, OffsetReport) {
    let size = areas.regions(fine).region_area;
    let spread = in_reach(fine, reach, areas, z, size.len());
    // an area's λ reaches into its neighbours: the largest spread it meets counts
    let spread = {
        let mut met = spread.clone();
        for (&c, corners) in areas.cell.iter().zip(&reach.corners) {
            for &(k, f) in corners {
                if f > LEAST_SHARE {
                    let m = &mut met[k as usize];
                    *m = m.max(spread[c as usize]);
                }
            }
        }
        met
    };
    // where all cells in reach are alike to 1 m, there is nothing to tilt
    let mut limit: Vec<f64> = (spread.iter())
        .map(|&s| if s > 1.0 { TILT_MAX / s } else { 0.0 })
        .collect();
    let least: Vec<f64> = spread
        .iter()
        .map(|s| LEAST_VARIANCE * (s * s).max(1.0))
        .collect();
    let mut o = Offsets {
        b: vec![0.0; z.len()],
        tilt: vec![0.0; size.len()],
    };
    let mut rep = OffsetReport::default();
    let measure = |o: &Offsets, rep: &mut OffsetReport| {
        let s = sums(fine, reach, areas, z, o, &size, threads);
        let off: Vec<f64> = (s.owned.iter().zip(proper))
            .map(|(a, p)| (a / p - 1.0).abs())
            .collect();
        let miss: Vec<f64> = (s.mean.iter().zip(&areas.mean))
            .map(|(a, m)| (a - m).abs())
            .collect();
        rep.cells_off_2 = off.iter().filter(|v| **v > AREA_TOLERANCE).count();
        rep.cells_off_5 = off.iter().filter(|v| **v > 0.05).count();
        rep.worst_cell =
            (off.iter()).fold(0.0, |a: f64, &v| if v > a || v.is_nan() { v } else { a });
        rep.areas_off = miss.iter().filter(|v| **v > MEAN_TOLERANCE).count();
        rep.worst_mean = miss.iter().fold(0.0, |a: f64, &v| a.max(v));
        s
    };
    while rep.rounds < ROUNDS {
        let s = measure(&o, &mut rep);
        if rep.cells_off_2 == 0
            && rep.areas_off == 0
            && !keep_centres(centres, z, &mut o, &mut limit, &mut rep)
        {
            break;
        }
        rep.rounds += 1;
        for ((b, p), a) in o.b.iter_mut().zip(proper).zip(&s.owned) {
            // bounded, so that a cell squeezed to nothing comes back in steps
            *b += (p / a.max(f64::MIN_POSITIVE))
                .ln()
                .clamp(-RAISE_MAX, RAISE_MAX);
        }
        for (c, t) in o.tilt.iter_mut().enumerate() {
            let step = TILT_STEP * (areas.mean[c] - s.mean[c]) / s.variance[c].max(least[c]);
            *t = (*t + step).clamp(-limit[c], limit[c]);
        }
        if rep.rounds.is_multiple_of(CENTRES_EVERY) {
            keep_centres(centres, z, &mut o, &mut limit, &mut rep);
        }
    }
    measure(&o, &mut rep);
    rep.areas_at_limit = (o.tilt.iter().zip(&limit))
        .filter(|(t, l)| **l > 0.0 && t.abs() >= **l)
        .count();
    rep.centres_lost = (0..z.len())
        .filter(|&k| short(centres, k, z, &o) > WIN)
        .count();
    assert!(
        o.b.iter().chain(&o.tilt).all(|v| v.is_finite()) && rep.worst_cell.is_finite(),
        "the offsets ran away: {rep:?}"
    );
    (o, rep)
}
