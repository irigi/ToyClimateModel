//! G2 step b, the size of the texture by place (a trial, off; design `docs/plans/p10-g2-relief.md`, section 8h). Only with
//! the base from the cell centres ([`super::centres`]).
//!
//! In place of a size by height, everywhere the same, the texture supplies what the base lacks of the roughness that
//! Earth has where neighbouring tiles differ as much in height:
//!
//! - **Regional relief** of a tile: root mean square of the height differences to its neighbours of the same crust, so
//!   that the step between continent and deep sea, which the base draws, is left out. Between the tiles the logarithm is
//!   interpolated with smooth weights ([`Near`]).
//! - **Wanted roughness** R = a (relief / 300 m)^b e^(s n): [`Law`], measured on Earth, one for each kind of crust. n is a
//!   smooth random field of spread 1, cut at ±2: calm and rough patches (Earth's relief is patchy on all scales: Gagnon,
//!   Lovejoy & Schertzer 2006, Nonlin. Processes Geophys. 13, 541, doi:10.5194/npg-13-541-2006; no constant of theirs is used).
//! - **Texture** of root mean square √(R² − B²) / [`SEEN`], none where the base's own roughness B is larger already.
//!
//! With [`Height`] (a further trial, section 8i) the continental law also knows the height H above or below the world's own
//! sea level (mean of the base within [`RADIUS`]): the wanted roughness goes with (H / relief)^c, and the lows of the texture
//! are held up on land ([`hold_up`]). A world without sea has no such level: its law gets no height, and the lows stay.
//!
//! Roughness: root mean square of the heights within [`RADIUS`] about their best plane. The law is measured with tiles of
//! icosphere level 5 ([`LEVEL`]) and holds only there: the relief between neighbours depends on their distance.

use super::raster::Raster;
use super::{par_rows, FineGrid, Moment};
use crate::grid::{cross, dot, normalize, Icosphere, Rng};
use std::f64::consts::PI;

/// Level of the history the law is measured on.
pub const LEVEL: usize = 5;

/// 120 km on Earth \[rad\] **[choice]**. An angle, like the tiles.
pub const RADIUS: f64 = 120.0 / 6371.0;

/// Roughness wanted for a regional relief: `at_300` \[m\] at 300 m, its power, and the spread of its logarithm.
#[derive(Debug, Clone, Copy, PartialEq, serde::Serialize)]
pub struct Law {
    pub at_300: f64,
    pub power: f64,
    pub spread: f64,
}

/// Fitted on ETOPO5 at 0.25° (`tools/g2_plains.py --earth`, 2026-12-31, `docs/tuning.md`) **[earth]**.
pub const CONTINENTAL: Law = Law {
    at_300: 66.8,
    power: 0.975,
    spread: 0.910,
};
pub const OCEANIC: Law = Law {
    at_300: 74.7,
    power: 0.966,
    spread: 1.138,
};

/// The continental law with height (design, section 8i): R = law · (H / relief / middle)^power, H / relief kept in `range`.
#[derive(Debug, Clone, Copy, PartialEq, serde::Serialize)]
pub struct Height {
    pub law: Law,
    pub power: f64,
    pub middle: f64,
    pub range: (f64, f64),
    /// A low of the texture is flooded where it is 1 / `lows` times as deep as the land is high.
    pub lows: f64,
}

/// Fitted once on ETOPO5 at 0.25° (`tools/g2_plains.py --earth` and `--flooded`, 2026-12-31, `docs/tuning.md`) **[earth]**.
pub const HEIGHT: Height = Height {
    law: Law {
        at_300: 72.7,
        power: 1.075,
        spread: 0.858,
    },
    power: 0.551,
    middle: 2.302,
    range: (0.653, 5.214),
    lows: 0.556,
};

impl Height {
    /// Factor of the wanted roughness at height `h` \[m, above or below the sea level\] for a regional relief \[m\].
    pub fn factor(&self, h: f64, relief: f64) -> f64 {
        let r = h.abs() / relief.clamp(RELIEF.0, RELIEF.1);
        (r.clamp(self.range.0, self.range.1) / self.middle).powf(self.power)
    }

    /// Wanted roughness \[m\]; the largest roughness bounds the product, as in the fit.
    pub fn at(&self, relief: f64, patch: f64, factor: f64) -> f64 {
        (self.law.free(relief, patch) * factor).min(ROUGHEST)
    }
}

/// Height of a pixel of land `h` > 0 with the texture `d` added; its lows held up. A low of u h becomes
/// h (1 − (1 − l u)^(1/l)) deep while l u < 1, and reaches (u − 1/l) h below the sea beyond: small lows and all highs
/// are unchanged, and nothing jumps at the sea level.
pub fn hold_up(h: f64, d: f64, l: f64) -> f64 {
    let u = -d / h;
    if u <= 0.0 {
        h + d
    } else if l * u < 1.0 {
        h * (1.0 - l * u).powf(1.0 / l)
    } else {
        h / l + d
    }
}

/// Regional reliefs \[m\] the law is used for, and the largest roughness \[m\] it gives **[choice]**; the upper two are the
/// 98 % and the 99 % of Earth.
pub const RELIEF: (f64, f64) = (60.0, 1469.0);
pub const ROUGHEST: f64 = 878.0;

/// Cut of the patches in their spread **[choice]**.
pub const CUT: f64 = 2.0;

/// Part of its neighbours' sum in the random value of a tile: places 230 to 300 km apart are then alike by about a
/// third, as on Earth (0.32 continental, 0.36 oceanic) **[earth]**.
pub const ALIKE: f64 = 0.12;

/// Share of the texture's root mean square that a circle of [`RADIUS`] sees (its longest waves are longer): 0.63 measured
/// on a map of evenly spread texture, corrected once on Earth's own map by 0.947 (`docs/tuning.md`) **[earth]**.
pub const SEEN: f64 = 0.5965;

/// Weights of the tiles around a point fall to zero at this many tile spacings **[choice]**.
const REACH: f64 = 1.7;

impl Law {
    pub fn at(&self, relief: f64, patch: f64) -> f64 {
        self.free(relief, patch).min(ROUGHEST)
    }

    /// Without the largest roughness.
    fn free(&self, relief: f64, patch: f64) -> f64 {
        let r = relief.clamp(RELIEF.0, RELIEF.1) / 300.0;
        self.at_300 * r.powf(self.power) * (self.spread * patch).exp()
    }
}

/// Regional relief of every tile \[m\]; NaN without a neighbour of its own crust.
pub fn regional_relief(m: &Moment, g: &Icosphere) -> Vec<f64> {
    (0..g.len())
        .map(|k| {
            let d: Vec<f64> = (g.neighbours[k].iter())
                .filter(|&&n| m.continental[n] == m.continental[k])
                .map(|&n| (m.elevation[n] - m.elevation[k]).powi(2))
                .collect();
            (d.iter().sum::<f64>() / d.len() as f64).sqrt()
        })
        .collect()
}

/// The tiles around a point: weight ((reach − d) / d)², which goes to zero smoothly, so a tile that comes near or
/// leaves makes no step.
pub(super) struct Near<'a> {
    g: &'a Icosphere,
    rings: Vec<Vec<u32>>,
    reach: f64,
}

impl<'a> Near<'a> {
    pub(super) fn new(g: &'a Icosphere) -> Self {
        Near {
            g,
            rings: crate::history_edges::neighbourhoods(g, 2),
            reach: REACH * super::centres::spacing(g.len()),
        }
    }

    /// (tile, weight), the weights not normalised.
    pub(super) fn at(&self, p: [f64; 3]) -> Vec<(usize, f64)> {
        let own = self.g.nearest(p);
        std::iter::once(own)
            .chain(self.rings[own].iter().map(|&k| k as usize))
            .filter_map(|k| {
                let e = [0, 1, 2].map(|x| p[x] - self.g.pos[k][x]);
                let d = dot(e, e).sqrt();
                (d < self.reach).then(|| (k, ((self.reach - d) / d.max(1e-3)).powi(2)))
            })
            .collect()
    }
}

/// Root mean square of `z` within `radius` \[rad\] of every pixel about the best plane there (area weighted), and the
/// height of that plane at the pixel.
pub fn roughness(z: &[f64], fine: FineGrid, radius: f64, threads: usize) -> Vec<(f64, f64)> {
    let (nlat, nlon) = (fine.nlat, fine.nlon());
    let chord = 2.0 * (radius / 2.0).sin();
    let rows = (radius / fine.step()).ceil() as usize + 1;
    par_rows(nlat, threads, |i| {
        // the pixels of the circle around column 0 of this row; those of the other columns are the same, turned
        let p = fine.pos(i, 0);
        let east = normalize(cross([0.0, 0.0, 1.0], p));
        let north = cross(p, east);
        let mut circle = Vec::new();
        for ii in i.saturating_sub(rows)..(i + rows + 1).min(nlat) {
            for dj in 0..nlon {
                let q = fine.pos(ii, dj);
                let e = [0, 1, 2].map(|k| q[k] - p[k]);
                if dot(e, e) <= chord * chord {
                    let a = [1.0, dot(e, east) / radius, dot(e, north) / radius];
                    circle.push((ii, dj, a, fine.row_area(ii)));
                }
            }
        }
        // normal matrix of the plane, and its inverse
        let mut m = [[0.0; 3]; 3];
        for (_, _, a, w) in &circle {
            for r in 0..3 {
                for c in 0..3 {
                    m[r][c] += w * a[r] * a[c];
                }
            }
        }
        let area = m[0][0];
        let cof = [cross(m[1], m[2]), cross(m[2], m[0]), cross(m[0], m[1])];
        let det = dot(m[0], cof[0]);
        (0..nlon)
            .map(|j| {
                // about the pixel's own height, for the round-off
                let z0 = z[i * nlon + j];
                let (mut b, mut sq) = ([0.0; 3], 0.0);
                for &(ii, dj, a, w) in &circle {
                    let c = if j + dj < nlon { j + dj } else { j + dj - nlon };
                    let v = z[ii * nlon + c] - z0;
                    sq += w * v * v;
                    for k in 0..3 {
                        b[k] += w * a[k] * v;
                    }
                }
                let x = [0, 1, 2].map(|k| (0..3).map(|r| cof[r][k] * b[r]).sum::<f64>() / det);
                (((sq - dot(b, x)).max(0.0) / area).sqrt(), z0 + x[0])
            })
            .collect::<Vec<_>>()
    })
    .concat()
}

/// What the form asks for and gives at every pixel.
#[derive(Debug, Clone)]
pub struct Sizes {
    /// Roughness wanted, that of the base, and the root mean square of the texture \[m\].
    pub wanted: Vec<f64>,
    pub base: Vec<f64>,
    pub texture: Vec<f64>,
    /// The height used: None without `--height`, and Some(false) in a world without sea.
    pub sea: Option<bool>,
}

/// The texture's size for the base `r` of moment `m`; `seen` is [`SEEN`] but in its fit on Earth.
pub fn sizes(
    m: &Moment,
    r: &Raster,
    seed: u64,
    seen: f64,
    height: Option<Height>,
    threads: usize,
) -> Sizes {
    let g = Icosphere::new(m.level);
    let (fine, nlon) = (r.grid, r.grid.nlon());
    let relief = regional_relief(m, &g);
    let mut rng = Rng::new(seed ^ 0x9147_C4E5_u64);
    // normal numbers (Box and Muller)
    let own: Vec<f64> = (0..g.len())
        .map(|_| {
            let (u, v) = (1.0 - rng.uniform(), rng.uniform());
            (-2.0 * u.ln()).sqrt() * (2.0 * PI * v).cos()
        })
        .collect();
    let random: Vec<f64> = (0..g.len())
        .map(|k| own[k] + ALIKE * g.neighbours[k].iter().map(|&n| own[n]).sum::<f64>())
        .collect();
    let near = Near::new(&g);
    // looked up where the base's heights are, at the shifted positions
    let fields: Vec<(f64, f64)> = par_rows(fine.nlat, threads, |i| {
        (0..nlon)
            .map(|j| {
                let (mut w1, mut lnr, mut w2, mut n) = (0.0, 0.0, 0.0, 0.0);
                for (k, w) in near.at(r.shifted_at[i * nlon + j]) {
                    w2 += w;
                    n += w * random[k];
                    if relief[k].is_finite() {
                        w1 += w;
                        lnr += w * relief[k].max(5.0).ln();
                    }
                }
                let relief = if w1 > 0.0 { (lnr / w1).exp() } else { RELIEF.0 };
                (relief, n / w2)
            })
            .collect::<Vec<_>>()
    })
    .concat();
    let (mut sq, mut area) = (0.0, 0.0);
    for (w, f) in fields.iter().enumerate() {
        let a = fine.row_area(w / nlon);
        sq += a * f.1 * f.1;
        area += a;
    }
    let spread = (sq / area).sqrt();
    let (base, mean): (Vec<f64>, Vec<f64>) =
        roughness(&r.z, fine, RADIUS, threads).into_iter().unzip();
    // heights count from the world's sea level; ground nowhere below it: a world without sea
    let sea = height.map(|_| r.z.iter().any(|&z| z < 0.0));
    let wanted: Vec<f64> = (0..fields.len())
        .map(|w| {
            let (relief, n) = fields[w];
            let n = (n / spread).clamp(-CUT, CUT);
            match (r.continental[w], height) {
                (true, Some(h)) => {
                    let by_height = match sea {
                        Some(true) => h.factor(mean[w], relief),
                        _ => 1.0,
                    };
                    h.at(relief, n, by_height)
                }
                (true, None) => CONTINENTAL.at(relief, n),
                (false, _) => OCEANIC.at(relief, n),
            }
        })
        .collect();
    let texture = (wanted.iter().zip(&base))
        .map(|(w, b)| (w * w - b * b).max(0.0).sqrt() / seen)
        .collect();
    Sizes {
        wanted,
        base,
        texture,
        sea,
    }
}

#[cfg(test)]
mod tests {
    use super::super::centres::CentreSettings;
    use super::super::raster::{rasterise, RasterSettings};
    use super::*;

    fn moment(level: usize) -> Moment {
        let g = Icosphere::new(level);
        let land: Vec<bool> = g.pos.iter().map(|p| p[0] > 0.2).collect();
        Moment {
            level,
            // calm in the south, rough in the north
            elevation: (0..g.len())
                .map(|k| {
                    let up = if g.pos[k][2] > 0.0 { 800.0 } else { 20.0 };
                    up * (k % 5) as f64 + if land[k] { 100.0 } else { -4000.0 }
                })
                .collect(),
            continental: land,
            thickness: vec![3e4; g.len()],
            age: vec![50.0; g.len()],
            belt_since: vec![f64::NAN; g.len()],
        }
    }

    fn base(m: &Moment, nlat: usize) -> Raster {
        let s = RasterSettings {
            centres: Some(CentreSettings::default()),
            ..Default::default()
        };
        rasterise(m, FineGrid { nlat }, s, 2)
    }

    /// A tilted plane is smooth, a checkerboard of ±h has roughness h, also at the date line and beside the poles.
    #[test]
    fn roughness_of_made_maps() {
        let fine = FineGrid { nlat: 180 };
        let n = fine.nlon();
        let radius = 4.0 * fine.step();
        let tilt: Vec<f64> = (0..fine.len())
            .map(|w| dot([700.0, 300.0, 1000.0], fine.pos(w / n, w % n)))
            .collect();
        let bumps: Vec<f64> = (0..fine.len())
            .map(|w| {
                tilt[w]
                    + if (w / n + w % n).is_multiple_of(2) {
                        50.0
                    } else {
                        -50.0
                    }
            })
            .collect();
        let (a, b) = (
            roughness(&tilt, fine, radius, 2),
            roughness(&bumps, fine, radius, 2),
        );
        // the sphere's curvature leaves about radius² / 4 of the height
        assert!(a.iter().all(|v| v.0 < 2.0));
        // the plane's height at the pixel is the map's
        for (w, v) in a.iter().enumerate() {
            assert!((v.1 - tilt[w]).abs() < 5.0, "{w}: {} {}", v.1, tilt[w]);
        }
        for (w, (v, _)) in b.iter().enumerate() {
            assert!((v - 50.0).abs() < 2.0, "{} {}: {v}", w / n, w % n);
        }
        assert!(b == roughness(&bumps, fine, radius, 1));
    }

    /// The step to the other crust does not count; a tile without a neighbour of its crust has no relief.
    #[test]
    fn relief_within_the_crust() {
        let g = Icosphere::new(3);
        let mut m = moment(3);
        m.elevation = m
            .continental
            .iter()
            .map(|&c| if c { 100.0 } else { -4000.0 })
            .collect();
        assert!(regional_relief(&m, &g).iter().all(|&v| v == 0.0));
        let k = (0..g.len()).find(|&k| g.pos[k][0] < -0.9).unwrap();
        m.continental[k] = true;
        let r = regional_relief(&m, &g);
        assert!(r[k].is_nan() && r.iter().filter(|v| v.is_nan()).count() == 1);
    }

    #[test]
    fn law_stays_in_range() {
        for l in [CONTINENTAL, OCEANIC] {
            assert!((l.at(300.0, 0.0) - l.at_300).abs() < 1e-9);
            assert_eq!(l.at(0.0, 0.0), l.at(60.0, 0.0));
            assert_eq!(l.at(5000.0, 0.0), l.at(1469.0, 0.0));
            assert_eq!(l.at(5000.0, 2.0), ROUGHEST);
            assert!(l.at(100.0, 1.0) > l.at(100.0, -1.0));
        }
    }

    /// The weights change little from pixel to pixel: no step where a tile comes near or leaves.
    #[test]
    fn weights_are_smooth() {
        let g = Icosphere::new(3);
        let near = Near::new(&g);
        let step = 1e-4;
        let value = |a: f64| {
            let p = normalize([a.cos(), a.sin(), 0.3 * (3.0 * a).sin()]);
            let w = near.at(p);
            let s: f64 = w.iter().map(|x| x.1).sum();
            w.iter().map(|&(k, x)| x * (k % 7) as f64).sum::<f64>() / s
        };
        for k in 0..60000 {
            let a = k as f64 * step;
            let d = (value(a + step) - value(a)).abs();
            assert!(d < 0.05, "{a}: {d}");
        }
    }

    /// Texture only where the base lacks roughness, larger where the tiles differ more; the same on any number of threads.
    #[test]
    fn texture_fills_the_base() {
        let m = moment(4);
        let r = base(&m, 180);
        let a = sizes(&m, &r, 7, SEEN, None, 1);
        let b = sizes(&m, &r, 7, SEEN, None, 2);
        assert!(a.texture == b.texture && a.wanted == b.wanted);
        assert!(a.wanted != sizes(&m, &r, 8, SEEN, None, 2).wanted);
        for k in 0..a.texture.len() {
            let all = (a.base[k].powi(2) + (SEEN * a.texture[k]).powi(2)).sqrt();
            assert!((all - a.base[k].max(a.wanted[k])).abs() < 1e-6);
        }
        let n = r.grid.nlon();
        let mean = |rows: std::ops::Range<usize>| {
            let v: Vec<f64> = rows
                .flat_map(|i| a.wanted[i * n..(i + 1) * n].to_vec())
                .collect();
            v.iter().sum::<f64>() / v.len() as f64
        };
        assert!(mean(20..70) > 5.0 * mean(110..160));
    }

    /// Small lows and all highs as they are, no step anywhere, flooded only below h / l.
    #[test]
    fn lows_are_held_up() {
        let l = HEIGHT.lows;
        for h in [1e-6, 3.0, 400.0] {
            assert_eq!(hold_up(h, 250.0, l), h + 250.0);
            assert!((hold_up(h, -0.01 * h, l) - 0.99 * h).abs() < 1e-3 * h);
            assert!(hold_up(h, -0.999 * h / l, l) > 0.0);
            assert!((hold_up(h, -h / l - 7.0, l) + 7.0).abs() < 1e-9);
            let at = |k: i32| hold_up(h, k as f64 * h * 1e-3, l);
            for k in -4000..1000 {
                let up = at(k + 1) - at(k);
                assert!((0.0..=1.001e-3 * h).contains(&up), "{h} {k}: {up}");
                assert!(at(k) >= h + k as f64 * h * 1e-3 - 1e-9);
            }
        }
    }

    /// With height: a pure number of height and relief, continental crust only; without sea no height at all.
    #[test]
    fn height_in_the_law() {
        let h = HEIGHT;
        assert!((h.factor(2.302 * 200.0, 200.0) - 1.0).abs() < 1e-12);
        assert_eq!(h.factor(-500.0, 200.0), h.factor(500.0, 200.0));
        assert_eq!(h.factor(500.0, 100.0), h.factor(1000.0, 200.0));
        assert_eq!(h.factor(0.0, 200.0), h.factor(0.6 * 200.0, 200.0));
        // 2229 m before the bound, which comes after the factor
        assert_eq!(h.at(1469.0, 2.0, 0.5), ROUGHEST);
        assert!((h.at(1469.0, 2.0, 0.3) - 669.0).abs() < 5.0);
        assert!(h.factor(0.0, 200.0) > 0.49 && h.factor(1e5, 200.0) < 1.58);

        let m = moment(4);
        let r = base(&m, 180);
        let (a, b) = (
            sizes(&m, &r, 7, SEEN, None, 2),
            sizes(&m, &r, 7, SEEN, Some(h), 2),
        );
        assert_eq!((a.sea, b.sea), (None, Some(true)));
        let mut changed = 0;
        for w in 0..a.wanted.len() {
            if r.continental[w] {
                changed += usize::from(a.wanted[w] != b.wanted[w]);
            } else {
                assert_eq!(a.wanted[w], b.wanted[w]);
            }
        }
        assert!(changed > 1000);
        // the same ground lifted out of the sea: no level to count from, so any lift gives the same
        let dry = |up: f64| {
            let mut r = base(&m, 180);
            r.z.iter_mut().for_each(|z| *z += up);
            sizes(&m, &r, 7, SEEN, Some(h), 2)
        };
        let (c, d) = (dry(20000.0), dry(50000.0));
        assert_eq!(c.sea, Some(false));
        assert!(c.wanted == d.wanted && c.wanted != b.wanted);
    }
}
