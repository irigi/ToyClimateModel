//! Tests of the areas (`areas.rs`) and of steps b and c on them.

use super::centres::CentreSettings;
use super::detail::{add_detail, earth_amplitude, DetailSettings};
use super::erosion::{erode, ErosionSettings};
use super::means::Regions;
use super::raster::{rasterise, Raster, RasterSettings};
use super::{FineGrid, Moment};
use crate::grid::{Icosphere, Rng};

const FINE: FineGrid = FineGrid { nlat: 180 };

/// Land and sea with rough heights, a high range and a one-cell island.
fn moment() -> Moment {
    let g = Icosphere::new(3);
    let mut rng = Rng::new(3);
    let land: Vec<bool> = g.pos.iter().map(|p| p[0] + 0.3 * p[1] > 0.2).collect();
    let mut elevation: Vec<f64> = land
        .iter()
        .map(|&l| {
            let r = rng.uniform();
            if l {
                300.0 + 4000.0 * r.powi(4)
            } else {
                -5000.0 + 1500.0 * r
            }
        })
        .collect();
    let far = land.iter().position(|&l| !l).unwrap();
    elevation[far] = 800.0;
    Moment {
        level: 3,
        elevation,
        continental: land,
        thickness: vec![3e4; g.len()],
        age: vec![100.0; g.len()],
        belt_since: vec![f64::NAN; g.len()],
    }
}

fn base(m: &Moment, threads: usize) -> Raster {
    let s = RasterSettings {
        centres: Some(CentreSettings::default()),
        ..Default::default()
    };
    rasterise(m, FINE, s, threads)
}

fn worst(reg: &Regions, z: &[f64], target: &[f64]) -> f64 {
    (reg.means(z).iter().zip(target))
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max)
}

/// Land and water volume and the continental area of a map on the unit sphere.
fn sums(z: &[f64], cont: &[bool]) -> [f64; 3] {
    let mut s = [0.0; 3];
    for (w, v) in z.iter().enumerate() {
        let a = FINE.row_area(w / FINE.nlon());
        s[0] += a * v.max(0.0);
        s[1] += a * (-v).max(0.0);
        s[2] += if cont[w] { a } else { 0.0 };
    }
    s
}

/// The sums over the pixels with the values of their nearest cells.
fn wanted(m: &Moment, r: &Raster) -> [f64; 3] {
    let z: Vec<f64> = r.cell.iter().map(|&c| m.elevation[c as usize]).collect();
    let c: Vec<bool> = (r.cell.iter())
        .map(|&c| m.continental[c as usize])
        .collect();
    sums(&z, &c)
}

fn near(a: f64, b: f64, by: f64) -> bool {
    (a / b - 1.0).abs() < by
}

/// The base has the world's volumes, sum of heights and continental area (to one pixel); nothing but one factor on land
/// and one at sea was applied; the areas hold the base's own means.
#[test]
fn totals_are_exact() {
    let m = moment();
    let r = base(&m, 2);
    let (t, want) = (r.totals.unwrap(), wanted(&m, &r));
    let have = sums(&r.z, &r.continental);
    assert!(near(have[0], want[0], 1e-10) && near(have[1], want[1], 1e-10));
    assert!((have[0] - have[1] - want[0] + want[1]).abs() < 1e-7);
    assert!((have[2] - want[2]).abs() <= FINE.row_area(FINE.nlat / 2));
    assert!(t.level > 0.1 && t.level < 0.9, "{t:?}");
    for (z, f) in r.z.iter().zip(&r.free) {
        let by = if *f > 0.0 {
            t.volumes.land_factor
        } else {
            t.volumes.water_factor
        };
        assert_eq!(*z, f * by);
    }
    assert!(near(t.exact_cells.water, want[1], 0.02));
    let (reg, target) = Regions::held(&r, &m);
    assert_eq!(reg.len(), 162);
    assert!(worst(&reg, &r.z, target) < 1e-9);
}

/// The texture and the erosion keep the means of the areas; the threads do not matter; after the erosion the totals are
/// exact again, and lakes and slopes fit the new heights.
#[test]
fn texture_and_erosion_keep_the_areas() {
    let m = moment();
    let mut r = base(&m, 1);
    let s = DetailSettings {
        seed: 7,
        beta_land: 3.26,
        beta_sea: 3.17,
        amplitude: earth_amplitude().times([0.5, 2.0]),
        first: 1.0,
        size: None,
        lows: None,
        lows_last: false,
    };
    let (mut z, _) = add_detail(&m, &r, &s, 1);
    let (reg, target) = Regions::held(&r, &m);
    assert!(worst(&reg, &z, target) < 1e-6);
    assert!(z == add_detail(&m, &base(&m, 8), &s, 8).0);
    // as `remap_world` runs them: the totals after the texture, then the erosion with the means that leaves
    let mean = reg.global_mean(&r.z);
    r.totals.unwrap().wanted.hold(&mut z, FINE);
    let moved = r.areas.as_mut().unwrap().take(&z, FINE);
    assert!(moved > 0.0 && moved < 100.0, "{moved}");
    let (reg, target) = Regions::held(&r, &m);
    let es = ErosionSettings::default();
    let mut e = erode(&z, FINE, &reg, target, &es, None);
    assert!(worst(&reg, &e.z, target) < 1.0);
    assert!(
        (reg.global_mean(&e.z) - mean).abs() < 1e-3 && (reg.global_mean(&z) - mean).abs() < 1e-7
    );

    let (before, lakes, slope) = (e.z.clone(), e.lakes.clone(), e.slope.clone());
    let v = r
        .totals
        .unwrap()
        .wanted
        .hold_eroded(&mut e, FINE, es.radius);
    let (have, want) = (sums(&e.z, &r.continental), wanted(&m, &r));
    assert!(near(have[0], want[0], 1e-10) && near(have[1], want[1], 1e-10));
    let mut seen = 0;
    for w in 0..e.z.len() {
        assert_eq!(e.z[w] > 0.0, before[w] > 0.0);
        assert_eq!(e.lakes[w] > 0.0, lakes[w] > 0.0);
        if before[w] > 0.0 {
            seen += usize::from(lakes[w] > 0.0);
            assert!((e.lakes[w] - v.land_factor * lakes[w]).abs() < 1e-9);
        }
        // a slope from land to land or to the sea's level goes with the land's factor
        let down = e.drainage.receiver[w] as usize;
        if before[w] > 0.0 && (e.ocean[down] || before[down] > 0.0) {
            assert!((e.slope[w] - v.land_factor * slope[w]).abs() < 1e-12);
        }
    }
    assert!(seen > 0);
}

#[test]
fn factors_scale_the_table() {
    let (a, b) = (earth_amplitude(), earth_amplitude().times([0.5, 2.0]));
    assert_eq!(b.at(300.0, true), 0.5 * a.at(300.0, true));
    assert_eq!(b.at(-4000.0, false), 2.0 * a.at(-4000.0, false));
}

/// One high island in a deep sea: the blend leaves little of it, the factor is large and that is said; with no land left
/// the missed volume is said. A usual world has no warning.
#[test]
fn little_land_is_reported() {
    assert_eq!(base(&moment(), 2).totals.unwrap().warning(), None);
    let mut m = moment();
    let island = |m: &mut Moment, high: f64| {
        for (k, z) in m.elevation.iter_mut().enumerate() {
            *z = if k == 200 { high } else { -5000.0 };
        }
    };
    island(&mut m, 1000.0);
    let w = base(&m, 2).totals.unwrap();
    assert!(w.volumes.land_factor > 1.5, "{w:?}");
    assert!(w.warning().unwrap().contains("multiplied"));
    island(&mut m, 1e-3);
    let w = base(&m, 2).totals.unwrap();
    assert!(w.volumes.land_error > 0.5, "{w:?}");
    assert!(w.warning().unwrap().contains("could not be held"));
}

/// A history of twelve cells has no coarser areas: an error, not a panic.
#[test]
fn level_zero_is_refused() {
    let dir = std::env::temp_dir().join(format!("toyclim_level0_{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let m = Moment {
        level: 0,
        elevation: vec![-4000.0; 12],
        continental: vec![false; 12],
        thickness: vec![7e3; 12],
        age: vec![50.0; 12],
        belt_since: vec![f64::NAN; 12],
    };
    std::fs::write(dir.join("moment.csv"), m.to_csv()).unwrap();
    let s = RasterSettings {
        centres: Some(CentreSettings::default()),
        ..Default::default()
    };
    let e = super::remap_world(
        &dir,
        None,
        FineGrid { nlat: 60 },
        s,
        super::Steps::A,
        &Default::default(),
        &ErosionSettings::default(),
        1,
    );
    assert!(e.unwrap_err().contains("level"));
    assert!(!dir.join("relief").exists());
    // the law of the plains holds for tiles of one level only
    let mut s = s;
    s.centres.as_mut().unwrap().plains = Some(super::plains::SEEN);
    let e = super::remap_world(
        &dir,
        None,
        FineGrid { nlat: 60 },
        s,
        super::Steps::Ab,
        &Default::default(),
        &ErosionSettings::default(),
        1,
    );
    assert!(e.unwrap_err().contains("tiles of level 5"));
    assert!(!dir.join("relief").exists());
    std::fs::remove_dir_all(&dir).ok();
}

/// Near sea level the measured size, whatever the factors; the table's from 500 m on; no jump between.
#[test]
fn texture_near_sea_level() {
    let plain = earth_amplitude().times([0.9, 1.2]);
    let mut a = plain.clone();
    a.near_sea = super::detail::NEAR_SEA.to_vec();
    for crust in [true, false] {
        assert_eq!(a.at(-75.0, crust), 56.0);
        assert_eq!(a.at(0.0, crust), 57.0);
        assert_eq!((a.at(200.0, crust), a.at(-200.0, crust)), (64.0, 90.0));
        for z in [-5000.0, -500.0, 500.0, 3000.0] {
            assert_eq!(a.at(z, crust), plain.at(z, crust));
        }
        let half = 0.5 * (64.0 + plain.at(350.0, crust));
        assert!((a.at(350.0, crust) - half).abs() < 1e-9);
        for k in -600..600 {
            let (x, y) = (a.at(k as f64, crust), a.at(k as f64 + 1.0, crust));
            assert!((x - y).abs() < 5.0, "{k}: {x} {y}");
        }
    }
}

/// Section 8j, with less water, the world's own, more, and none: the totals exact on the base and after the texture, the
/// coast where it was, and no ground above the tiles around it while the powers suffice.
#[test]
fn volumes_below_the_tops() {
    for (up, dry) in [
        (3000.0, false),
        (0.0, false),
        (-250.0, false),
        (9000.0, true),
        (f64::NAN, true),
    ] {
        let mut m = moment();
        // NaN: a dry world whose lowest tile is 0, the level a world of no water has
        let low = m
            .elevation
            .iter()
            .fold(f64::INFINITY, |a: f64, &z| a.min(z));
        let up = if up.is_nan() { -low } else { up };
        m.elevation.iter_mut().for_each(|z| *z += up);
        let s = RasterSettings {
            centres: Some(CentreSettings {
                below_tops: true,
                ..Default::default()
            }),
            ..Default::default()
        };
        let r = rasterise(&m, FINE, s, 2);
        let (t, mut want) = (r.totals.unwrap(), wanted(&m, &r));
        let b = t.beside.unwrap();
        let raised = b.dry_raised_m.unwrap_or(0.0);
        want[0] += raised * 4.0 * std::f64::consts::PI;
        assert!(!dry || r.z.iter().all(|&z| z >= 0.0));
        assert_eq!(b.sea, !dry, "{up}");
        let exact = |z: &[f64], what: &str| {
            let have = sums(z, &r.continental);
            let land = if dry { have[0] - have[1] } else { have[0] };
            assert!(near(land, want[0], 1e-10), "{up} {what}: {have:?} {want:?}");
            if dry {
                assert_eq!(want[1], 0.0);
                // the texture may dig below 0; the sum is what counts
                assert!(what == "texture" || have[1] == 0.0);
            } else {
                assert!(
                    near(have[1], want[1], 1e-10),
                    "{up} {what}: {have:?} {want:?}"
                );
            }
        };
        exact(&r.z, "base");
        let one = rasterise(&m, FINE, s, 1);
        assert!(one.z == r.z);
        if dry {
            let up: Vec<f64> = r.z.iter().zip(&r.free).map(|(a, b)| a - b).collect();
            assert!(up.iter().all(|v| (v - up[0]).abs() < 1e-9));
        } else {
            assert!(r
                .z
                .iter()
                .zip(&r.free)
                .all(|(a, b)| (*a > 0.0) == (*b > 0.0)));
            assert!(b.land_power >= 0.5 && b.sea_power >= 0.5, "{b:?}");
            if (t.volumes.land_factor - 1.0).abs() < 1e-9 {
                let top = m.elevation.iter().fold(f64::MIN, |a, &v| a.max(v));
                assert!(r.z.iter().all(|&z| z < top + 1e-6));
            }
        }
        // the texture, its lows held up last, and the totals again
        let ds = DetailSettings {
            seed: 7,
            beta_land: 3.26,
            beta_sea: 3.17,
            amplitude: earth_amplitude(),
            first: 1.0,
            size: Some(vec![300.0; FINE.len()]),
            lows: (!dry).then_some(0.556),
            lows_last: true,
        };
        let (mut z, _) = add_detail(&m, &r, &ds, 2);
        t.wanted.hold(&mut z, FINE);
        exact(&z, "texture");
        // ground of a dry world dug below 0: all raised by one number, the sum with it
        let mut total = t.wanted;
        if dry {
            z[0] = -500.0;
            total.hold(&mut z, FINE);
            let low = z.iter().fold(0.0, |a: f64, &v| a.min(v));
            assert!(low < 0.0 && total.raise_dry(&mut z) == Some(-low));
            assert!(z.iter().all(|&v| v >= 0.0));
            let have = sums(&z, &r.continental);
            assert!(near(
                have[0],
                want[0] - low * 4.0 * std::f64::consts::PI,
                1e-10
            ));
            assert!(near(have[0], total.land, 1e-10) && total.raise_dry(&mut z).is_none());
        } else {
            assert!(total.raise_dry(&mut z).is_none());
        }
    }
}

/// Held up last, no land of the base is flooded that the rule leaves dry; held up before, the means press some under.
#[test]
fn lows_last() {
    let m = moment();
    let r = base(&m, 2);
    let mut ds = DetailSettings {
        seed: 7,
        beta_land: 3.26,
        beta_sea: 3.17,
        amplitude: earth_amplitude(),
        first: 1.0,
        size: Some(vec![300.0; FINE.len()]),
        lows: None,
        lows_last: true,
    };
    let (free, _) = add_detail(&m, &r, &ds, 2);
    ds.lows = Some(0.556);
    let (last, _) = add_detail(&m, &r, &ds, 2);
    ds.lows_last = false;
    let (first, _) = add_detail(&m, &r, &ds, 2);
    let flooded = |z: &[f64]| {
        (0..z.len())
            .filter(|&w| r.continental[w] && r.z[w] > 0.0 && z[w] <= 0.0)
            .count()
    };
    let deep = (0..free.len())
        .filter(|&w| r.continental[w] && r.z[w] > 0.0 && 0.556 * (r.z[w] - free[w]) >= r.z[w])
        .count();
    assert_eq!(flooded(&last), deep);
    assert!(flooded(&last) < flooded(&first) && flooded(&first) < flooded(&free));
}
