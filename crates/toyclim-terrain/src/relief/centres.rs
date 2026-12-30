//! G2 step a without the tiles (question 413, trial; design `docs/plans/p10-g2-relief.md`, section 8f): the base of
//! the fine relief from the history's cell values taken **at the cell centres**, in place of the area means that
//! [`super::raster`] keeps. Off by default.
//!
//! - **Base:** z(p) = Σ w_k z_k, w_k ∝ exp(−|p − x_k|² / 2σ²), Σ w_k = 1, over the nearest cell and two rings of
//!   neighbours. The weights are positive, so z stays between the values around it. Between two centres a distance s
//!   apart the step is a logistic curve with 10 to 90 % over 4.4 σ²/s: about one spacing for σ = s/2.
//! - **Shift:** everything (height, crust type, ages) is looked up at p' = (p + δ(p)) / |p + δ(p)|, δ a tangential
//!   vector of gradient noise. Its size is what is asked for, or less, so that its steepness (the largest stretch of its
//!   gradient) stays at or below [`STEEPEST`] < 1 everywhere: then p + δ(p) cannot fold.

//! - **Or, second form, noise on the distance** ([`Form::Distance`]; Cortial et al. 2019, Comput. Graph. Forum 38(2),
//!   doi:10.1111/cgf.13614, section 3, give the idea without a formula): nothing is shifted, but cell k counts as
//!   d'_k = |p − x_k| + b tanh(a n_k(p) / b) away, n_k noise of its own for every cell. The weights take d' for the distance,
//!   the smallest d' owns the pixel. b is [`BOUND`] of the smallest spacing, so every centre stays with its cell.

use super::detail::{frame, gradient_noise};
use super::{par_rows, FineGrid, Moment};
use crate::grid::{dot, normalize, Icosphere, Rng};

/// The largest steepness of the shift.
pub const STEEPEST: f64 = 0.9;

/// Bound of the noise on a distance, as a part of the smallest distance of two centres: below 1/2, so that no other
/// cell comes nearer to a centre than its own.
pub const BOUND: f64 = 0.45;

/// How the cells' straight outlines are broken.
#[derive(Debug, Clone, Copy, PartialEq, Eq, serde::Serialize)]
pub enum Form {
    /// The place looked up is shifted.
    Shift,
    /// The distances to the centres get noise.
    Distance,
}

#[derive(Debug, Clone, Copy, PartialEq, serde::Serialize)]
pub struct CentreSettings {
    pub form: Form,
    /// σ of the weights, in cell spacings.
    pub width: f64,
    /// Root-mean-square length of the shift asked for, of all steps together, in cell spacings; in the
    /// second form that of the noise on the distance.
    pub shift: f64,
    /// Lattice spacing of the first octave in cell spacings (the noise's wavelengths are one to two times that), the
    /// number of octaves (each half the one before) and the factor of their amplitudes.
    pub lattice: f64,
    pub octaves: usize,
    pub gain: f64,
    /// Shifts one after another, each with its own noise and each no steeper than [`STEEPEST`]: none can fold, so neither can
    /// all together, and the whole reaches further than one shift may.
    pub steps: usize,
    pub seed: u64,
}

impl Default for CentreSettings {
    fn default() -> Self {
        CentreSettings {
            form: Form::Shift,
            width: 0.5,
            shift: 0.4,
            lattice: 1.5,
            octaves: 2,
            gain: 0.5,
            steps: 1,
            seed: 0,
        }
    }
}

impl std::str::FromStr for CentreSettings {
    type Err = String;

    /// "width,shift,steps" or "distance,width,noise,gain"; what is left out has its default.
    fn from_str(t: &str) -> Result<Self, String> {
        let mut s = CentreSettings::default();
        let mut words: Vec<&str> = t
            .split(',')
            .map(str::trim)
            .filter(|w| !w.is_empty())
            .collect();
        if words.first() == Some(&"distance") {
            words.remove(0);
            s = CentreSettings {
                form: Form::Distance,
                width: 0.25,
                shift: 0.3,
                octaves: 4,
                ..s
            };
        }
        let v = words
            .iter()
            .map(|w| w.parse::<f64>().map_err(|e| format!("{w}: {e}")))
            .collect::<Result<Vec<_>, _>>()?;
        if v.len() > 3 || v.iter().any(|x| !(0.0..=100.0).contains(x)) || v.first() == Some(&0.0) {
            return Err("three numbers at most, the first above 0".into());
        }
        s.width = v.first().copied().unwrap_or(s.width);
        s.shift = v.get(1).copied().unwrap_or(s.shift);
        match (s.form, v.get(2)) {
            (Form::Shift, Some(&n)) => s.steps = n as usize,
            (Form::Distance, Some(&g)) => s.gain = g,
            _ => {}
        }
        Ok(s)
    }
}

#[derive(Debug, Clone, Copy, PartialEq, serde::Serialize)]
pub struct CentreReport {
    pub settings: CentreSettings,
    /// Mean distance of neighbouring cell centres \[rad\].
    pub spacing: f64,
    /// Length of the whole shift reached, in cell spacings, and the largest steepness of any one of its steps.
    pub shift_rms: f64,
    pub shift_max: f64,
    pub steepness_max: f64,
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
    /// The shifted position, the cell whose centre is nearest to it, and the cell that owns the pixel (another one only
    /// with noise on the distance).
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

type Axes = [([[f64; 3]; 3], u64); 3];

/// One shift: gradient noise per axis, (lattice \[rad\], factor, axes) of every octave, times `scale`.
struct Shift {
    octaves: Vec<(f64, f64, Axes)>,
    scale: f64,
}

impl Shift {
    fn new(rng: &mut Rng, d: f64, s: &CentreSettings) -> Self {
        let octaves = (0..s.octaves)
            .map(|o| {
                (
                    s.lattice * d / 2f64.powi(o as i32),
                    s.gain.powi(o as i32),
                    [0; 3].map(|_| (frame(rng), rng.next_u64())),
                )
            })
            .collect();
        Shift {
            octaves,
            scale: 1.0,
        }
    }

    /// The tangential shift at `p`.
    fn at(&self, p: [f64; 3]) -> [f64; 3] {
        let mut v = [0.0; 3];
        for (length, gain, axes) in &self.octaves {
            for (v, (f, seed)) in v.iter_mut().zip(axes) {
                *v += gain * gradient_noise(*seed, f.map(|a| dot(a, p) / length));
            }
        }
        let up = dot(v, p);
        [0, 1, 2].map(|k| self.scale * (v[k] - up * p[k]))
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
) -> (Vec<[f64; 3]>, CentreReport) {
    let d = spacing(cells);
    let mut rng = Rng::new(s.seed ^ 0x5417_F7ED_u64);
    let asked = s.shift * d / (s.steps.max(1) as f64).sqrt();
    let mut steepness_max = 0.0f64;
    let steps: Vec<Shift> = (0..s.steps)
        .map(|_| {
            let mut one = Shift::new(&mut rng, d, s);
            let (rms, steep) = one.measure(fine, threads);
            if rms > 0.0 {
                one.scale = (asked / rms).min(STEEPEST / steep);
                steepness_max = steepness_max.max(one.scale * steep);
            }
            one
        })
        .collect();
    let nlon = fine.nlon();
    let at = par_rows(fine.nlat, threads, |i| {
        (0..nlon)
            .map(|j| {
                steps.iter().fold(fine.pos(i, j), |p, one| {
                    let v = one.at(p);
                    normalize([p[0] + v[0], p[1] + v[1], p[2] + v[2]])
                })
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
        steepness_max,
        owned: Owned::default(),
    };
    (at, report)
}

/// The base at every pixel.
pub(super) fn look_up(
    m: &Moment,
    g: &Icosphere,
    fine: FineGrid,
    s: &CentreSettings,
    threads: usize,
) -> (Vec<Look>, CentreReport) {
    if s.form == Form::Distance {
        return by_distance(m, g, fine, s, threads);
    }
    let (shifted, mut report) = shifts(fine, g.len(), s, threads);
    let near = crate::history_edges::neighbourhoods(g, 2);
    let sigma = s.width * report.spacing;
    let nlon = fine.nlon();
    let look: Vec<Look> = par_rows(fine.nlat, threads, |i| {
        (0..nlon)
            .map(|j| {
                let at = shifted[i * nlon + j];
                let cell = g.nearest(at);
                let dist = |k: usize| {
                    let e = [0, 1, 2].map(|x| at[x] - g.pos[k][x]);
                    dot(e, e)
                };
                // against the nearest one's, so that narrow weights do not all vanish
                let d0 = dist(cell);
                let (mut w, mut z, mut c) = (0.0, 0.0, 0.0);
                for k in std::iter::once(cell).chain(near[cell].iter().map(|&k| k as usize)) {
                    let f = ((d0 - dist(k)) / (2.0 * sigma * sigma)).exp();
                    w += f;
                    z += f * m.elevation[k];
                    c += if m.continental[k] { f } else { 0.0 };
                }
                Look {
                    at,
                    near: cell,
                    cell,
                    z: z / w,
                    continental: c / w > 0.5,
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

/// The base with noise on the distances.
fn by_distance(
    m: &Moment,
    g: &Icosphere,
    fine: FineGrid,
    s: &CentreSettings,
    threads: usize,
) -> (Vec<Look>, CentreReport) {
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
    let scale = if rms > 0.0 { s.shift * d / rms } else { 0.0 };
    let sigma = s.width * d;
    let look: Vec<Look> = par_rows(fine.nlat, threads, |i| {
        (0..fine.nlon())
            .map(|j| {
                let p = fine.pos(i, j);
                let own = g.nearest(p);
                let far: Vec<(usize, f64)> = std::iter::once(own)
                    .chain(near[own].iter().map(|&k| k as usize))
                    .map(|k| {
                        let e = [0, 1, 2].map(|x| p[x] - g.pos[k][x]);
                        let n = bound * (scale * noise(k, p) / bound).tanh();
                        (k, (dot(e, e).sqrt() + n).max(0.0))
                    })
                    .collect();
                let (cell, d0) =
                    far.iter()
                        .fold((own, f64::INFINITY), |a, &b| if b.1 < a.1 { b } else { a });
                let (mut w, mut z, mut c) = (0.0, 0.0, 0.0);
                for &(k, dk) in &far {
                    let f = ((d0 * d0 - dk * dk) / (2.0 * sigma * sigma)).exp();
                    w += f;
                    z += f * m.elevation[k];
                    c += if m.continental[k] { f } else { 0.0 };
                }
                Look {
                    at: p,
                    near: own,
                    cell,
                    z: z / w,
                    continental: c / w > 0.5,
                }
            })
            .collect::<Vec<_>>()
    })
    .into_iter()
    .flatten()
    .collect();
    let report = CentreReport {
        settings: *s,
        spacing: d,
        shift_rms: 0.0,
        shift_max: 0.0,
        steepness_max: 0.0,
        owned: owned(fine, g.len(), &look),
    };
    (look, report)
}

#[cfg(test)]
mod tests {
    use super::super::raster::{rasterise, RasterSettings};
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

    fn run(s: CentreSettings, threads: usize) -> super::super::raster::Raster {
        rasterise(
            &moment(),
            FineGrid { nlat: 180 },
            RasterSettings {
                centres: Some(s),
                ..Default::default()
            },
            threads,
        )
    }

    /// The base stays inside the range of the values, a constant stays, nothing folds, and the threads do not matter.
    #[test]
    fn base_is_bounded_and_the_shift_does_not_fold() {
        let s = CentreSettings {
            seed: 5,
            ..Default::default()
        };
        let r = run(s, 1);
        assert!(r.z.iter().all(|z| (-4000.001..=1300.001).contains(z)));
        let c = r.centres.unwrap();
        assert!(
            c.steepness_max <= STEEPEST + 1e-9 && c.shift_rms > 0.05,
            "{c:?}"
        );
        let two = run(s, 2);
        assert!(r.z == two.z && r.continental == two.continental);
        // on every pixel triangle the shifted corners keep their sense of turning
        let (d, _) = shifts(r.grid, 642, &s, 2);
        let n = r.grid.nlon();
        let q = |i: usize, j: usize| d[i * n + j % n];
        for i in 1..r.grid.nlat - 2 {
            for j in 0..n {
                let (a, b, c) = (q(i, j), q(i + 1, j), q(i, j + 1));
                assert!(dot(a, crate::grid::cross(b, c)) > 0.0, "{i} {j}");
            }
        }
    }

    /// Noise on the distances: bounded, every centre stays with its cell, no cell vanishes, the threads do not matter.
    #[test]
    fn noise_on_the_distance_keeps_every_cell() {
        let s = CentreSettings {
            form: Form::Distance,
            width: 0.25,
            octaves: 4,
            seed: 5,
            ..Default::default()
        };
        let r = run(s, 1);
        assert!(r.z.iter().all(|z| (-4000.001..=1300.001).contains(z)));
        let two = run(s, 2);
        assert!(r.z == two.z && r.shifted_cell == two.shifted_cell);
        let o = r.centres.unwrap().owned;
        assert!(o.cells_without_pixels == 0 && o.smallest > 0.05, "{o:?}");
        assert!(r.shifted_cell != r.cell);
        let g = Icosphere::new(3);
        for (k, p) in g.pos.iter().enumerate() {
            let i = ((0.5 - p[2].asin() / std::f64::consts::PI) * 180.0) as usize;
            let j = (p[1].atan2(p[0]) / std::f64::consts::TAU).rem_euclid(1.0) * 360.0;
            if (2..178).contains(&i) {
                assert_eq!(r.shifted_cell[i * 360 + j as usize % 360] as usize, k);
            }
        }
        // without noise the owner is the nearest centre, in one piece
        let q = run(CentreSettings { shift: 0.0, ..s }, 2);
        assert!(q.shifted_cell == q.cell && q.centres.unwrap().owned.detached == 0);
    }

    /// Without a shift and with narrow weights every pixel has its own cell's value.
    #[test]
    fn narrow_weights_give_the_cells() {
        let s = CentreSettings {
            width: 0.02,
            shift: 0.0,
            ..Default::default()
        };
        let (r, m) = (run(s, 2), moment());
        let same =
            r.z.iter()
                .zip(&r.cell)
                .filter(|(z, &c)| (**z - m.elevation[c as usize]).abs() < 1.0)
                .count();
        assert!(same as f64 > 0.99 * r.z.len() as f64, "{same}");
        assert!(r
            .continental
            .iter()
            .zip(&r.cell)
            .all(|(&k, &c)| k == m.continental[c as usize]));
    }
}
