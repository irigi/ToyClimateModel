//! G2 step b: fractal detail (design `docs/plans/p10-g2-relief.md`, section 3).
//!
//! The raster of step a has no relief between two pixels and the history's cell. Step b adds it: a
//! sum of octaves of 3-D gradient noise evaluated at each pixel's unit vector (no seam, no distortion
//! at the poles), lattice spacing from twice the history's cell spacing down to one pixel, with octave amplitudes
//! falling by 2^−H per halving of the wavelength, H = (β − 2)/2, so that the 2-D spectrum has the slope
//! β measured on ETOPO5 **[earth]** (land and sea floor apart). Its local RMS is σ(z̄, type), the RMS
//! of ETOPO's own relief inside the cells in bins of the raster's height **[earth]**: belt age acts only
//! through the height (owner's ruling 2 of question 120). Afterwards the cell means are restored
//! smoothly ([`super::means`]), so step b keeps them and leaves no step at region borders.
//!
//! The noise is "improved" gradient noise in the sense of Perlin (2002, ACM Trans. Graph. 21, 681:
//! gradients toward the 12 cube edges, quintic fade 6t⁵ − 15t⁴ + 10t³); only the method's form is
//! used, the hash is this crate's SplitMix64 (`grid::Rng`), seeded per world and octave.

use super::means::{KeepReport, Regions};
use super::raster::Raster;
use super::{par_rows, Moment};
use crate::grid::{cross, dot, normalize, Icosphere, Rng};

/// Spectral slopes of relief over 56–470 km, measured on ETOPO5 (`tools/g2_etopo_spectrum.py`, design
/// section 3; `docs/tuning.md`) **[earth]**.
pub const BETA_LAND: f64 = 3.26;
pub const BETA_SEA: f64 = 3.17;

/// RMS of relief inside the history's cells \[m\] by the raster's height \[m\]: Earth's (ETOPO5 at 0.25°
/// minus its own step-a raster at level 5, 500 m bins; `docs/tuning.md`) **[earth]**. Linear between
/// the points, constant beyond the ends.
#[derive(Debug, Clone, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct Amplitude {
    pub continental: Vec<(f64, f64)>,
    pub oceanic: Vec<(f64, f64)>,
    /// Near sea level in place of the two above, for both kinds of crust ([`NEAR_SEA`]); empty: none.
    #[serde(default)]
    pub near_sea: Vec<(f64, f64)>,
}

/// Heights \[m\] up to which [`Amplitude::near_sea`] holds alone, and from which on it has no part (between them linear).
pub const NEAR_SEA_RANGE: (f64, f64) = (200.0, 500.0);

/// (raster height \[m\], RMS of relief \[m\]) of Earth's continental crust near sea level, away from steps: only cells that
/// differ from their neighbours, and these among each other, by less than 500 m (`tools/g2_coast_specks.py --amplitude`,
/// 2026-12-30; design `docs/plans/p10-g2-relief.md`, section 8g) **[earth]**; for oceanic crust an **[assumption]**.
pub const NEAR_SEA: &[(f64, f64)] = &[
    (-150.0, 90.0),
    (-75.0, 56.0),
    (-25.0, 53.0),
    (25.0, 61.0),
    (75.0, 59.0),
    (150.0, 64.0),
];

/// Linear between the points of `t`, constant beyond its ends, 0 without points.
fn along(t: &[(f64, f64)], z: f64) -> f64 {
    let (Some(first), Some(last)) = (t.first(), t.last()) else {
        return 0.0;
    };
    if z <= first.0 {
        return first.1;
    }
    for w in t.windows(2) {
        if z <= w[1].0 {
            let f = (z - w[0].0) / (w[1].0 - w[0].0);
            return w[0].1 + f * (w[1].1 - w[0].1);
        }
    }
    last.1
}

impl Amplitude {
    /// All values times a factor for continental and one for oceanic crust; those near sea level stay.
    pub fn times(mut self, [land, sea]: [f64; 2]) -> Self {
        self.continental.iter_mut().for_each(|x| x.1 *= land);
        self.oceanic.iter_mut().for_each(|x| x.1 *= sea);
        self
    }

    pub fn at(&self, z: f64, continental: bool) -> f64 {
        let table = if continental {
            along(&self.continental, z)
        } else {
            along(&self.oceanic, z)
        };
        let (inner, outer) = NEAR_SEA_RANGE;
        if self.near_sea.is_empty() || z.abs() >= outer {
            return table;
        }
        let f = ((z.abs() - inner) / (outer - inner)).max(0.0);
        (1.0 - f) * along(&self.near_sea, z) + f * table
    }
}

/// Earth's amplitude table (measured by `toyclim world earth-moment`, `docs/tuning.md`) **[earth]**.
pub fn earth_amplitude() -> Amplitude {
    Amplitude {
        continental: EARTH_CONTINENTAL.to_vec(),
        oceanic: EARTH_OCEANIC.to_vec(),
        near_sea: Vec::new(),
    }
}

/// (raster height \[m\], RMS of relief inside the cells \[m\]): `toyclim world earth-moment` on ETOPO5 and
/// CRUST1.0, level 5, 500 m bins holding at least 2 × 10⁻⁴ of the sphere (2026-12-18, `docs/tuning.md`).
#[rustfmt::skip]
const EARTH_CONTINENTAL: &[(f64, f64)] = &[
    (-4750.0, 562.0),
    (-4250.0, 846.0),
    (-3750.0, 956.0),
    (-3250.0, 885.0),
    (-2750.0, 883.0),
    (-2250.0, 830.0),
    (-1750.0, 755.0),
    (-1250.0, 726.0),
    (-750.0, 556.0),
    (-250.0, 251.0),
    (250.0, 159.0),
    (750.0, 261.0),
    (1250.0, 327.0),
    (1750.0, 403.0),
    (2250.0, 392.0),
    (2750.0, 326.0),
    (3250.0, 334.0),
    (3750.0, 398.0),
    (4250.0, 479.0),
    (4750.0, 381.0),
    (5250.0, 275.0),
];
#[rustfmt::skip]
const EARTH_OCEANIC: &[(f64, f64)] = &[
    (-6250.0, 619.0),
    (-5750.0, 276.0),
    (-5250.0, 261.0),
    (-4750.0, 305.0),
    (-4250.0, 323.0),
    (-3750.0, 388.0),
    (-3250.0, 461.0),
    (-2750.0, 583.0),
    (-2250.0, 710.0),
    (-1750.0, 746.0),
    (-1250.0, 757.0),
    (-750.0, 637.0),
    (-250.0, 474.0),
    (250.0, 337.0),
];

/// Settings of the detail.
#[derive(Debug, Clone, PartialEq)]
pub struct DetailSettings {
    pub seed: u64,
    pub beta_land: f64,
    pub beta_sea: f64,
    pub amplitude: Amplitude,
    /// Size by pixel \[m\] in place of the amplitude table ([`super::plains`]).
    pub size: Option<Vec<f64>>,
    /// The texture's lows on land of continental crust are held up above the sea level
    /// ([`super::plains::hold_up`]).
    pub lows: Option<f64>,
    /// Put the areas' means back before the lows are held up, not after (section 8j).
    pub lows_last: bool,
    /// Lattice of the first octave in the cells' largest spacings: 2 where the cells' means are held.
    pub first: f64,
}

/// What step b did.
#[derive(Debug, Clone, PartialEq, serde::Serialize)]
pub struct DetailReport {
    pub octaves: usize,
    /// Lattice spacing of the first and last octave \[rad\].
    pub spacing_first: f64,
    pub spacing_last: f64,
    /// Removing the unit noise's own region means, and its RMS inside the cells after that.
    pub noise_keep: KeepReport,
    pub noise_rms: f64,
    /// Restoring the cell means after the scaled noise was added.
    pub keep: KeepReport,
}

fn hash(seed: u64, x: i64, y: i64, z: i64) -> u64 {
    let mut r = Rng::new(
        seed ^ (x as u64).wrapping_mul(0x9E37_79B9_7F4A_7C15)
            ^ (y as u64).wrapping_mul(0xC2B2_AE3D_27D4_EB4F)
            ^ (z as u64).wrapping_mul(0x1656_67B1_9E37_79F9),
    );
    r.next_u64()
}

const GRAD: [[f64; 3]; 12] = [
    [1.0, 1.0, 0.0],
    [-1.0, 1.0, 0.0],
    [1.0, -1.0, 0.0],
    [-1.0, -1.0, 0.0],
    [1.0, 0.0, 1.0],
    [-1.0, 0.0, 1.0],
    [1.0, 0.0, -1.0],
    [-1.0, 0.0, -1.0],
    [0.0, 1.0, 1.0],
    [0.0, -1.0, 1.0],
    [0.0, 1.0, -1.0],
    [0.0, -1.0, -1.0],
];

fn fade(t: f64) -> f64 {
    t * t * t * (t * (t * 6.0 - 15.0) + 10.0)
}

/// Gradient noise at `p` (lattice spacing 1).
pub fn gradient_noise(seed: u64, p: [f64; 3]) -> f64 {
    let i = p.map(|v| v.floor());
    let f = [p[0] - i[0], p[1] - i[1], p[2] - i[2]];
    let u = f.map(fade);
    let mut v = 0.0;
    for c in 0..8 {
        let d = [c & 1, (c >> 1) & 1, (c >> 2) & 1];
        let g = GRAD[(hash(
            seed,
            i[0] as i64 + d[0] as i64,
            i[1] as i64 + d[1] as i64,
            i[2] as i64 + d[2] as i64,
        ) % 12) as usize];
        let q = [f[0] - d[0] as f64, f[1] - d[1] as f64, f[2] - d[2] as f64];
        let w = (0..3)
            .map(|k| if d[k] == 1 { u[k] } else { 1.0 - u[k] })
            .product::<f64>();
        v += w * dot(g, q);
    }
    v
}

/// A seeded rotation (orthonormal frame) for an octave, so the lattices of the octaves are not aligned.
pub(crate) fn frame(rng: &mut Rng) -> [[f64; 3]; 3] {
    let a = rng.unit_vector();
    let mut b = rng.unit_vector();
    let d = dot(a, b);
    b = normalize([b[0] - d * a[0], b[1] - d * a[1], b[2] - d * a[2]]);
    [a, b, cross(a, b)]
}

fn fine_len(r: &Raster) -> usize {
    r.grid.len()
}

/// Step b on the raster `r` of moment `m`: returns the relief with detail.
pub fn add_detail(
    m: &Moment,
    r: &Raster,
    s: &DetailSettings,
    threads: usize,
) -> (Vec<f64>, DetailReport) {
    let g = Icosphere::new(m.level);
    let (nlat, nlon) = (r.grid.nlat, r.grid.nlon());
    // octaves: lattice spacing from twice the cells' largest spacing down to one pixel (gradient noise
    // of lattice spacing L has its power at wavelengths of about L to 2L, so the shortest wavelength of
    // the grid, two pixels, needs a lattice of one pixel)
    let first = s.first * g.max_edge();
    let last_allowed = r.grid.step();
    let mut spacing = vec![first];
    while spacing[spacing.len() - 1] / 2.0 >= last_allowed {
        spacing.push(spacing[spacing.len() - 1] / 2.0);
    }
    let mut rng = Rng::new(s.seed ^ 0x00D3_7A11_u64);
    let frames: Vec<[[f64; 3]; 3]> = spacing.iter().map(|_| frame(&mut rng)).collect();
    let seeds: Vec<u64> = spacing.iter().map(|_| rng.next_u64()).collect();
    // each octave's field, then its area-weighted RMS (serial)
    let fields: Vec<Vec<f64>> = (0..spacing.len())
        .map(|o| {
            par_rows(nlat, threads, |i| {
                (0..nlon)
                    .map(|j| {
                        let p = r.grid.pos(i, j);
                        let q = frames[o].map(|a| dot(a, p) / spacing[o]);
                        gradient_noise(seeds[o], q)
                    })
                    .collect::<Vec<f64>>()
            })
            .concat()
        })
        .collect();
    let rms: Vec<f64> = fields
        .iter()
        .map(|f| {
            let (mut s2, mut t) = (0.0, 0.0);
            for i in 0..nlat {
                let a = r.grid.row_area(i);
                for v in &f[i * nlon..(i + 1) * nlon] {
                    s2 += a * v * v;
                    t += a;
                }
            }
            (s2 / t).sqrt()
        })
        .collect();
    let weights = |beta: f64| {
        let h = (beta - 2.0) / 2.0;
        let a: Vec<f64> = (0..spacing.len())
            .map(|o| 2f64.powf(-h * o as f64))
            .collect();
        let n = a.iter().map(|x| x * x).sum::<f64>().sqrt();
        a.iter()
            .zip(&rms)
            .map(|(x, r)| x / n / r)
            .collect::<Vec<f64>>()
    };
    let (wl, ws) = (weights(s.beta_land), weights(s.beta_sea));
    // the unit noise, with the slope of the pixel's crust type
    let mut noise: Vec<f64> = (0..fine_len(r))
        .map(|w| {
            let wt = if r.continental[w] { &wl } else { &ws };
            fields.iter().zip(wt).map(|(f, a)| a * f[w]).sum()
        })
        .collect();
    // the noise is normalised in the statistic of the amplitude table: relief inside the cells. Its
    // own region means are removed first (smoothly), then its RMS is brought to 1.
    let (reg, target) = Regions::held(r, m);
    let zero = vec![0.0; reg.len()];
    let noise_keep = reg.keep_means(&mut noise, &zero, None);
    let sq: Vec<f64> = noise.iter().map(|v| v * v).collect();
    let noise_rms = reg.global_mean(&sq).sqrt();
    let mut z = r.z.clone();
    for (w, v) in z.iter_mut().enumerate() {
        let size = match &s.size {
            Some(by_place) => by_place[w],
            None => s.amplitude.at(r.z[w], r.continental[w]),
        };
        let d = size * noise[w] / noise_rms;
        *v = match s.lows {
            Some(l) if !s.lows_last && r.continental[w] && *v > 0.0 => {
                super::plains::hold_up(*v, d, l)
            }
            _ => *v + d,
        };
    }
    let keep = reg.keep_means(&mut z, target, None);
    if let Some(l) = s.lows.filter(|_| s.lows_last) {
        for (w, v) in z.iter_mut().enumerate() {
            let base = r.z[w];
            if r.continental[w] && base > 0.0 {
                *v = super::plains::hold_up(base, *v - base, l);
            }
        }
    }
    (
        z,
        DetailReport {
            octaves: spacing.len(),
            spacing_first: spacing[0],
            spacing_last: spacing[spacing.len() - 1],
            noise_keep,
            noise_rms,
            keep,
        },
    )
}
