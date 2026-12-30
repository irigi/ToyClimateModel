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

/// Means and spreads of the areas are the cells', the sum of the heights is kept and no value leaves the world's range.
#[test]
fn means_and_spreads_come_back() {
    let m = moment();
    let r = base(&m, 2);
    let rep = r.area_report.unwrap();
    let (reg, target) = Regions::held(&r, &m);
    assert_eq!(reg.len(), 162);
    assert!(worst(&reg, &r.z, target) < 1e-6, "{rep:?}");
    let cells: Vec<f64> = r.cell.iter().map(|&c| m.elevation[c as usize]).collect();
    assert!((reg.global_mean(&r.z) - reg.global_mean(&cells)).abs() < 1e-7);
    let (lo, hi) = (m.elevation.iter()).fold((0.0f64, 0.0f64), |(l, h), &v| (l.min(v), h.max(v)));
    assert!(r.z.iter().all(|&z| z >= lo - 0.0011 && z <= hi + 0.0011));
    assert!(rep.gain_max > 1.0 && rep.gain_mean >= 1.0);
    // closer to the wanted spread than the base was (an area may stay above it, where a gain below 1 would be needed)
    let miss = |s: f64| (s - rep.spread_wanted).abs();
    assert!(
        miss(rep.spread_after) < 0.1 * miss(rep.spread_before),
        "{rep:?}"
    );
    assert!(rep.below < reg.len() / 3, "{rep:?}");
}

/// The texture and the erosion keep the means of the areas; the threads do not matter.
#[test]
fn texture_and_erosion_keep_the_areas() {
    let m = moment();
    let r = base(&m, 1);
    let s = DetailSettings {
        seed: 7,
        beta_land: 3.26,
        beta_sea: 3.17,
        amplitude: earth_amplitude().times([0.5, 2.0]),
        first: 1.0,
    };
    let (z, _) = add_detail(&m, &r, &s, 1);
    let (reg, target) = Regions::held(&r, &m);
    assert!(worst(&reg, &z, target) < 1e-6);
    assert!(z == add_detail(&m, &base(&m, 8), &s, 8).0);
    let e = erode(&z, FINE, &reg, target, &ErosionSettings::default(), None);
    assert!(worst(&reg, &e.z, target) < 1.0);
    assert!((reg.global_mean(&e.z) - reg.global_mean(&z)).abs() < 1e-3);
}

#[test]
fn factors_scale_the_table() {
    let (a, b) = (earth_amplitude(), earth_amplitude().times([0.5, 2.0]));
    assert_eq!(b.at(300.0, true), 0.5 * a.at(300.0, true));
    assert_eq!(b.at(-4000.0, false), 2.0 * a.at(-4000.0, false));
}
