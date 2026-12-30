//! G2 step a without the tiles (question 413, trial; design `docs/plans/p10-g2-relief.md`, section 8f): the base of
//! the fine relief from the history's cell values taken **at the cell centres**, in place of the area means that
//! [`super::raster`] keeps. Off by default.
//!
//! - **Base:** z(p) = Σ w_k z_k, w_k ∝ exp(−|p − x_k|² / 2σ²), Σ w_k = 1, over the nearest cell and two rings of
//!   neighbours. The weights are positive, so z stays between the values around it. Between two centres a distance s
//!   apart the step is a logistic curve with 10 to 90 % over 4.4 σ²/s: about one spacing for σ = s/2.
//! - **Shift:** everything (height, crust type, ages) is looked up at p' = (p + δ(p)) / |p + δ(p)|, δ a tangential
//!   vector field without divergence, so that it carries areas along without stretching them, made from long-waved
//!   gradient noise. Its size is what is asked for, or less, so that its steepness (the largest
//!   stretch of its gradient) stays at or below [`STEEPEST`] < 1 everywhere: then p + δ(p) cannot fold.
//! - **Noise on the distance** (Cortial et al. 2019, Comput. Graph. Forum 38(2), doi:10.1111/cgf.13614, section 3, give
//!   the idea without a formula): cell k counts as d'_k = |p' − x_k| + b tanh(a n_k(p') / b) away, n_k noise of its own for
//!   every cell. The weights take d' for the distance, the smallest d' owns the pixel. b is [`BOUND`] of the smallest
//!   spacing, so every centre stays with its cell.
//! - **Offsets** ([`super::offsets`]) move the outlines so that every cell owns its proper area and every larger area
//!   ([`super::areas`]) has its mean. The cell with the largest weight owns the pixel then.

use super::areas::Areas;
use super::detail::{fade, frame, gradient_noise};
use super::offsets::{solve, OffsetReport, Reach};
use super::{par_rows, FineGrid, Moment};
use crate::grid::{cross, dot, normalize, Icosphere, Rng};

/// The largest steepness of the shift.
pub const STEEPEST: f64 = 0.9;

/// Bound of the noise on a distance, as a part of the smallest distance of two centres: below 1/2, so that no other
/// cell comes nearer to a centre than its own.
pub const BOUND: f64 = 0.45;

/// Around every centre the noise of all cells falls to nothing over this distance, in cell spacings (quintic, as the noise's
/// own fade): the centre's own cell is then the nearest there by a full spacing, and the offsets have room **[choice]**.
pub const STILL: f64 = 0.3;

/// Every weight falls to nothing between these distances from its centre, in cell spacings, before the two rings that are
/// looked at end: else a cell would come and go on the straight lines between the nearest-cell regions **[choice]**.
pub const REACH: [f64; 2] = [1.2, 1.6];

/// Factors on Earth's amplitude table for continental and oceanic crust, for this base: fitted so that Earth's map
/// after step b has ETOPO's power at 56 to 235 km (`docs/tuning.md`) **[earth]**. Fitted on the base of round one; to be
/// fitted again on the base with offsets.
pub const TEXTURE: [f64; 2] = [0.528, 0.972];

/// Lengths in cell spacings **[choice]** (design, section 8f).
#[derive(Debug, Clone, Copy, PartialEq, serde::Serialize)]
pub struct CentreSettings {
    /// σ of the weights.
    pub width: f64,
    /// Root-mean-square length of the shift, and the lattice of its noise (wavelengths one to two times that).
    pub shift: f64,
    pub shift_lattice: f64,
    /// Root mean square of the noise on the distance, the lattice of its first octave, the number of octaves (each half
    /// the one before) and the factor of their amplitudes.
    pub noise: f64,
    pub lattice: f64,
    pub octaves: usize,
    pub gain: f64,
    /// Factors on the texture's amplitude, continental and oceanic crust.
    pub texture: [f64; 2],
    pub seed: u64,
}

impl Default for CentreSettings {
    fn default() -> Self {
        CentreSettings {
            width: 0.25,
            shift: 0.35,
            shift_lattice: 5.0,
            noise: 0.3,
            lattice: 1.5,
            octaves: 4,
            gain: 0.5,
            texture: TEXTURE,
            seed: 0,
        }
    }
}

impl std::str::FromStr for CentreSettings {
    type Err = String;

    /// Nothing, or the texture's two factors: "continental,oceanic".
    fn from_str(t: &str) -> Result<Self, String> {
        let mut s = CentreSettings::default();
        if t.trim().is_empty() {
            return Ok(s);
        }
        let v = t
            .split(',')
            .map(|w| w.trim().parse::<f64>().map_err(|e| format!("{w}: {e}")))
            .collect::<Result<Vec<_>, _>>()?;
        s.texture = v
            .try_into()
            .ok()
            .filter(|v: &[f64; 2]| v.iter().all(|x| (0.0..=10.0).contains(x)))
            .ok_or("two factors from 0 to 10, continental and oceanic")?;
        Ok(s)
    }
}

#[derive(Debug, Clone, Copy, PartialEq, serde::Serialize)]
pub struct CentreReport {
    pub settings: CentreSettings,
    /// Mean distance of neighbouring cell centres \[rad\].
    pub spacing: f64,
    /// Length of the shift reached, in cell spacings, and its largest steepness.
    pub shift_rms: f64,
    pub shift_max: f64,
    pub steepness_max: f64,
    pub offsets: OffsetReport,
    pub owned: Owned,
}

/// The pixels each cell owns (nearest after shift or noise).
#[derive(Debug, Clone, Copy, PartialEq, Default, serde::Serialize)]
pub struct Owned {
    /// Cells whose pixels fall into several pieces (joined over pixel sides), the number of the pieces beside each
    /// cell's largest, and their share of the sphere.
    pub cells_in_pieces: usize,
    pub detached: usize,
    pub detached_share: f64,
    pub cells_without_pixels: usize,
    /// The smallest and the largest area owned, in mean cell areas.
    pub smallest: f64,
    pub largest: f64,
}

fn owned(fine: FineGrid, cells: usize, look: &[Look]) -> Owned {
    let nlon = fine.nlon();
    let mut seen = vec![false; look.len()];
    let mut pieces: Vec<Vec<f64>> = vec![Vec::new(); cells];
    let mut stack = Vec::new();
    for start in 0..look.len() {
        if seen[start] {
            continue;
        }
        let k = look[start].cell;
        let mut area = 0.0;
        seen[start] = true;
        stack.push(start);
        while let Some(w) = stack.pop() {
            let (i, j) = (w / nlon, w % nlon);
            area += fine.row_area(i);
            let mut next = |v: usize| {
                if !seen[v] && look[v].cell == k {
                    seen[v] = true;
                    stack.push(v);
                }
            };
            next(i * nlon + (j + 1) % nlon);
            next(i * nlon + (j + nlon - 1) % nlon);
            // over a pole to the other side
            let over = (j + nlon / 2) % nlon;
            next(if i > 0 { w - nlon } else { over });
            next(if i + 1 < fine.nlat {
                w + nlon
            } else {
                i * nlon + over
            });
        }
        pieces[k].push(area);
    }
    let mean = 4.0 * std::f64::consts::PI / cells as f64;
    let mut o = Owned {
        smallest: f64::INFINITY,
        ..Default::default()
    };
    for p in &pieces {
        let (all, top) = (
            p.iter().sum::<f64>(),
            p.iter().fold(0.0, |a: f64, &b| a.max(b)),
        );
        o.cells_without_pixels += usize::from(p.is_empty());
        o.cells_in_pieces += usize::from(p.len() > 1);
        o.detached += p.len().saturating_sub(1);
        o.detached_share += (all - top) / (mean * cells as f64);
        o.smallest = o.smallest.min(all / mean);
        o.largest = o.largest.max(all / mean);
    }
    o
}

/// What a pixel looks up.
pub(super) struct Look {
    /// The shifted position, the cell whose centre is nearest to it, and the cell that owns the pixel by the noisy
    /// distances.
    pub at: [f64; 3],
    pub near: usize,
    pub cell: usize,
    pub z: f64,
    pub continental: bool,
}

/// Mean distance of neighbouring centres \[rad\]: a sphere of n hexagons.
pub fn spacing(cells: usize) -> f64 {
    (8.0 * std::f64::consts::PI / (3f64.sqrt() * cells as f64)).sqrt()
}

/// The shift: δ = p × ∇ψ, ψ gradient noise of lattice `length` \[rad\] in the frame `axes`, times `scale`. It runs along the
/// lines of equal ψ, so it has no divergence: it carries areas along and, to first order, neither stretches nor squeezes
/// them.
struct Shift {
    length: f64,
    axes: [[f64; 3]; 3],
    seed: u64,
    scale: f64,
}

impl Shift {
    /// The tangential shift at `p`.
    fn at(&self, p: [f64; 3]) -> [f64; 3] {
        // central differences along the frame's axes (in lattice units)
        const H: f64 = 1e-4;
        let q = self.axes.map(|a| dot(a, p) / self.length);
        let slope = [0, 1, 2].map(|k| {
            let at = |h: f64| {
                let mut x = q;
                x[k] += h;
                gradient_noise(self.seed, x)
            };
            (at(H) - at(-H)) / (2.0 * H)
        });
        let up = [0, 1, 2].map(|x| (0..3).map(|k| slope[k] * self.axes[k][x]).sum::<f64>());
        cross(p, up).map(|v| self.scale * v)
    }

    /// The place whose shifted position is `x`.
    fn source(&self, x: [f64; 3]) -> [f64; 3] {
        let mut p = x;
        for _ in 0..300 {
            let v = self.at(p);
            let l = (1.0 + dot(v, v)).sqrt();
            p = normalize([0, 1, 2].map(|k| l * x[k] - v[k]));
        }
        p
    }

    /// Root-mean-square length and largest steepness on the pixels: the largest singular value of the gradient, from the
    /// differences to the east and to the south.
    fn measure(&self, fine: FineGrid, threads: usize) -> (f64, f64) {
        let (nlat, nlon) = (fine.nlat, fine.nlon());
        let v: Vec<[f64; 3]> = par_rows(nlat, threads, |i| {
            (0..nlon)
                .map(|j| self.at(fine.pos(i, j)))
                .collect::<Vec<_>>()
        })
        .concat();
        let rows = par_rows(nlat, threads, |i| {
            let (mut sq, mut steep) = (0.0, 0.0f64);
            for j in 0..nlon {
                let a = v[i * nlon + j];
                sq += dot(a, a);
                let slope = |ii: usize, jj: usize| {
                    let (b, p, q) = (v[ii * nlon + jj], fine.pos(i, j), fine.pos(ii, jj));
                    let e = [0, 1, 2].map(|k| q[k] - p[k]);
                    let l = dot(e, e).sqrt();
                    [0, 1, 2].map(|k| (b[k] - a[k]) / l)
                };
                let x = slope(i, (j + 1) % nlon);
                let y = slope(if i + 1 < nlat { i + 1 } else { i - 1 }, j);
                let (xx, yy, xy) = (dot(x, x), dot(y, y), dot(x, y));
                let top = 0.5 * (xx + yy + ((xx - yy).powi(2) + 4.0 * xy * xy).sqrt());
                steep = steep.max(top);
            }
            (sq * fine.row_area(i), steep)
        });
        let area: f64 = (0..nlat).map(|i| fine.row_area(i)).sum::<f64>() * nlon as f64;
        (
            (rows.iter().map(|r| r.0).sum::<f64>() / area).sqrt(),
            rows.iter().fold(0.0f64, |a, r| a.max(r.1)).sqrt(),
        )
    }
}

/// The shifted positions of the pixels, and the report.
fn shifts(
    fine: FineGrid,
    cells: usize,
    s: &CentreSettings,
    threads: usize,
) -> (Shift, Vec<[f64; 3]>, CentreReport) {
    let d = spacing(cells);
    let mut rng = Rng::new(s.seed ^ 0x5417_F7ED_u64);
    let mut shift = Shift {
        length: s.shift_lattice * d,
        axes: frame(&mut rng),
        seed: rng.next_u64(),
        scale: 1.0,
    };
    let (rms, steep) = shift.measure(fine, threads);
    shift.scale = (s.shift * d / rms).min(STEEPEST / steep);
    let nlon = fine.nlon();
    let at = par_rows(fine.nlat, threads, |i| {
        (0..nlon)
            .map(|j| {
                let p = fine.pos(i, j);
                let v = shift.at(p);
                normalize([p[0] + v[0], p[1] + v[1], p[2] + v[2]])
            })
            .collect::<Vec<_>>()
    })
    .concat();
    let (mut sq, mut area, mut longest) = (0.0, 0.0, 0.0f64);
    for (w, q) in at.iter().enumerate() {
        let (p, a) = (fine.pos(w / nlon, w % nlon), fine.row_area(w / nlon));
        let e = [0, 1, 2].map(|k| q[k] - p[k]);
        sq += a * dot(e, e);
        area += a;
        longest = longest.max(dot(e, e));
    }
    let report = CentreReport {
        settings: *s,
        spacing: d,
        shift_rms: (sq / area).sqrt() / d,
        shift_max: longest.sqrt() / d,
        steepness_max: shift.scale * steep,
        offsets: OffsetReport::default(),
        owned: Owned::default(),
    };
    (shift, at, report)
}

/// The base at every pixel.
pub(super) fn look_up(
    m: &Moment,
    g: &Icosphere,
    fine: FineGrid,
    s: &CentreSettings,
    nearest: &[u32],
    areas: &Areas,
    threads: usize,
) -> (Vec<Look>, CentreReport) {
    let (shift, shifted, mut report) = shifts(fine, g.len(), s, threads);
    let d = spacing(g.len());
    let least = (0..g.len())
        .flat_map(|k| g.neighbours[k].iter().map(move |&n| (k, n)))
        .map(|(k, n)| {
            let e = [0, 1, 2].map(|x| g.pos[k][x] - g.pos[n][x]);
            dot(e, e).sqrt()
        })
        .fold(f64::INFINITY, f64::min);
    let bound = BOUND * least;
    let near = crate::history_edges::neighbourhoods(g, 2);
    let mut rng = Rng::new(s.seed ^ 0xD157_A11C_u64);
    let octaves: Vec<_> = (0..s.octaves)
        .map(|o| {
            let length = s.lattice * d / 2f64.powi(o as i32);
            (length, s.gain.powi(o as i32), frame(&mut rng))
        })
        .collect();
    // every cell its own lattice values
    let seeds: Vec<u64> = (0..g.len()).map(|_| rng.next_u64()).collect();
    let noise = |k: usize, p: [f64; 3]| -> f64 {
        octaves
            .iter()
            .enumerate()
            .map(|(o, (length, gain, f))| {
                let seed = seeds[k].wrapping_add(0x9E37_79B9 * o as u64);
                gain * gradient_noise(seed, f.map(|a| dot(a, p) / length))
            })
            .sum()
    };
    // its root mean square, from the pixels' own nearest cells
    let rows = par_rows(fine.nlat, threads, |i| {
        let sq: f64 = (0..fine.nlon())
            .map(|j| {
                let p = fine.pos(i, j);
                noise(g.nearest(p), p).powi(2)
            })
            .sum();
        sq * fine.row_area(i)
    });
    let rms = (rows.iter().sum::<f64>() / (4.0 * std::f64::consts::PI)).sqrt();
    let scale = if rms > 0.0 { s.noise * d / rms } else { 0.0 };
    let sigma = s.width * d;
    // E of the cells in reach of a looked-up position, the nearest cell first
    let stride = 1 + near.iter().map(|v| v.len()).max().unwrap_or(0);
    let reach = |p: [f64; 3]| -> Vec<(u32, f64)> {
        let own = g.nearest(p);
        let e = [0, 1, 2].map(|x| p[x] - g.pos[own][x]);
        let still = fade((dot(e, e).sqrt() / (STILL * d)).min(1.0));
        let d0 = d;
        let mut v: Vec<(u32, f64)> = std::iter::once(own)
            .chain(near[own].iter().map(|&k| k as usize))
            .map(|k| {
                let e = [0, 1, 2].map(|x| p[x] - g.pos[k][x]);
                let n = still * bound * (scale * noise(k, p) / bound).tanh();
                let far = dot(e, e).sqrt();
                let d = (far + n).max(0.0);
                let out = fade(((REACH[1] - far / d0) / (REACH[1] - REACH[0])).clamp(0.0, 1.0));
                (k as u32, out.ln() - d * d / (2.0 * sigma * sigma))
            })
            .collect();
        v.resize(stride, (own as u32, f64::NEG_INFINITY));
        v
    };
    let (cells, energy) = par_rows(fine.nlat, threads, |i| {
        (0..fine.nlon())
            .flat_map(|j| reach(shifted[i * fine.nlon() + j]))
            .collect::<Vec<_>>()
    })
    .into_iter()
    .flatten()
    .unzip();
    let pixels = Reach {
        stride,
        cells,
        energy,
        corners: areas.corners.clone(),
    };
    // the places that look up the centres: p + δ(p) in the direction of x_k (the shift's steepness is below 1)
    let (cells, energy) = g.pos.iter().flat_map(|&x| reach(x)).unzip();
    let from: Vec<[f64; 3]> = g.pos.iter().map(|&x| shift.source(x)).collect();
    let centres = Reach {
        stride,
        cells,
        energy,
        corners: Areas::corners_at(m.level, &from),
    };
    let mut proper = vec![0.0; g.len()];
    for (w, &k) in nearest.iter().enumerate() {
        proper[k as usize] += fine.row_area(w / fine.nlon());
    }
    assert!(
        proper.iter().all(|&a| a > 0.0),
        "the fine grid is too coarse: a cell without a pixel"
    );
    let (offsets, found) = solve(
        fine,
        &pixels,
        &centres,
        areas,
        &m.elevation,
        &proper,
        threads,
    );
    report.offsets = found;
    let look: Vec<Look> = par_rows(fine.nlat, threads, |i| {
        let mut f = vec![0.0; stride];
        (i * fine.nlon()..(i + 1) * fine.nlon())
            .map(|w| {
                let top = pixels.weights(w, &m.elevation, &offsets, &mut f);
                let cells = &pixels.cells[w * stride..(w + 1) * stride];
                let (mut z, mut c) = (0.0, 0.0);
                for (&k, &v) in cells.iter().zip(&f) {
                    z += v * m.elevation[k as usize];
                    c += if m.continental[k as usize] { v } else { 0.0 };
                }
                Look {
                    at: shifted[w],
                    near: cells[0] as usize,
                    cell: cells[top] as usize,
                    z,
                    continental: c > 0.5,
                }
            })
            .collect::<Vec<_>>()
    })
    .into_iter()
    .flatten()
    .collect();
    report.owned = owned(fine, g.len(), &look);
    (look, report)
}

#[cfg(test)]
mod tests {
    use super::super::raster::{rasterise, Raster, RasterSettings};
    use super::*;

    fn moment() -> Moment {
        let g = Icosphere::new(3);
        let land: Vec<bool> = g.pos.iter().map(|p| p[0] + 0.3 * p[1] > 0.2).collect();
        Moment {
            level: 3,
            elevation: land
                .iter()
                .zip(&g.pos)
                .map(|(&l, p)| if l { 1000.0 + 300.0 * p[2] } else { -4000.0 })
                .collect(),
            continental: land,
            thickness: vec![3e4; g.len()],
            age: g.pos.iter().map(|p| 100.0 + p[2]).collect(),
            belt_since: vec![f64::NAN; g.len()],
        }
    }

    fn look(m: &Moment, s: CentreSettings, threads: usize) -> (Vec<Look>, CentreReport) {
        let (g, fine) = (Icosphere::new(3), FineGrid { nlat: 180 });
        let nearest: Vec<u32> = (0..fine.len())
            .map(|w| g.nearest(fine.pos(w / 360, w % 360)) as u32)
            .collect();
        let areas = Areas::new(fine, 3, &nearest, &m.elevation, threads);
        look_up(m, &g, fine, &s, &nearest, &areas, threads)
    }

    fn run(m: &Moment, threads: usize) -> Raster {
        let s = RasterSettings {
            centres: Some(CentreSettings {
                seed: 5,
                ..Default::default()
            }),
            ..Default::default()
        };
        rasterise(m, FineGrid { nlat: 180 }, s, threads)
    }

    /// The shift has its size, is not steeper than allowed, and on every pixel triangle the shifted corners keep their
    /// sense of turning: nothing folds.
    #[test]
    fn shift_does_not_fold() {
        for (seed, asked) in [(5, 0.35), (6, 0.35), (7, 5.0)] {
            let s = CentreSettings {
                seed,
                shift: asked,
                ..Default::default()
            };
            let fine = FineGrid { nlat: 180 };
            let (shift, d, c) = shifts(fine, 642, &s, 2);
            for x in Icosphere::new(3).pos {
                let p = shift.source(x);
                let v = shift.at(p);
                let q = normalize([0, 1, 2].map(|k| p[k] + v[k]));
                assert!(dot(q, x) > 1.0 - 1e-12);
            }
            assert!(c.steepness_max <= STEEPEST + 1e-9, "{c:?}");
            assert!(c.shift_rms > 0.25 && c.shift_rms < 0.5, "{c:?}");
            let n = fine.nlon();
            let q = |i: usize, j: usize| d[i * n + j % n];
            for i in 0..fine.nlat - 1 {
                for j in 0..n {
                    let (a, b, c) = (q(i, j), q(i + 1, j), q(i, j + 1));
                    assert!(dot(a, crate::grid::cross(b, c)) > 0.0, "{i} {j}");
                    let (a, b, c) = (q(i + 1, j), q(i + 1, j + 1), q(i, j + 1));
                    assert!(dot(a, crate::grid::cross(b, c)) > 0.0, "{i} {j}");
                }
            }
        }
    }

    /// The weights are positive and sum to one: a constant stays, and no value leaves the range of the cells'.
    #[test]
    fn weights_sum_to_one() {
        let mut m = moment();
        for l in look(&m, CentreSettings::default(), 2).0 {
            assert!((-4000.001..=1300.001).contains(&l.z));
        }
        m.elevation = vec![-1234.5; m.elevation.len()];
        for l in look(&m, CentreSettings::default(), 2).0 {
            assert!((l.z + 1234.5).abs() < 1e-9);
        }
        assert!(run(&m, 2).z.iter().all(|z| (z + 1234.5).abs() < 1e-6));
    }

    /// Every cell owns its proper area and its centre, none is lost; without noise and shift nothing is in pieces.
    #[test]
    fn no_cell_is_lost_and_all_have_their_area() {
        let (_, r) = look(&moment(), CentreSettings::default(), 2);
        let o = r.offsets;
        // at least 99 % within 5 %, the design's measure
        assert!(o.cells_off_5 <= 6 && o.centres_lost == 0, "{o:?}");
        assert!(r.owned.cells_without_pixels == 0, "{r:?}");
        let still = CentreSettings {
            shift: 0.0,
            noise: 0.0,
            ..Default::default()
        };
        let (l, r) = look(&moment(), still, 2);
        assert!(
            r.owned.detached == 0 && r.offsets.centres_lost == 0,
            "{r:?}"
        );
        let same = l.iter().filter(|x| x.cell == x.near).count();
        assert!(same as f64 > 0.95 * l.len() as f64, "{same}");
    }

    /// No cell outside the two rings is nearer than where the weights end.
    #[test]
    fn two_rings_hold_the_reach() {
        for (level, nlat) in [(3, 90), (5, 180)] {
            let g = Icosphere::new(level);
            let near = crate::history_edges::neighbourhoods(&g, 2);
            let end = REACH[1] * spacing(g.len());
            let fine = FineGrid { nlat };
            for w in (0..fine.len()).step_by(7) {
                let p = fine.pos(w / fine.nlon(), w % fine.nlon());
                let own = g.nearest(p);
                for (k, x) in g.pos.iter().enumerate() {
                    let e = [0, 1, 2].map(|i| p[i] - x[i]);
                    let inside = k == own || near[own].iter().any(|&n| n as usize == k);
                    assert!(inside || dot(e, e).sqrt() > end, "{level} {w} {k}");
                }
            }
        }
    }

    #[test]
    fn threads_do_not_matter() {
        let (one, eight) = (run(&moment(), 1), run(&moment(), 8));
        assert!(one.z == eight.z && one.shifted_cell == eight.shifted_cell);
        assert!(one.continental == eight.continental && one.age == eight.age);
    }

    #[test]
    fn settings_from_text() {
        let d = CentreSettings::default();
        assert_eq!("".parse::<CentreSettings>(), Ok(d));
        let s = "0.5, 2".parse::<CentreSettings>().unwrap();
        assert_eq!(s.texture, [0.5, 2.0]);
        for t in ["1", "1,2,3", "-1,1", "a,1", "NaN,1"] {
            assert!(t.parse::<CentreSettings>().is_err(), "{t}");
        }
    }
}
