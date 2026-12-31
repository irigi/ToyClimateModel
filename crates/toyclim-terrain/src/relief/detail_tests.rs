//! Tests of G2 step b (`detail`), the smooth mean keeping (`means`) and Earth's moment (`earth`).

use super::detail::{add_detail, earth_amplitude, gradient_noise, Amplitude, DetailSettings};
use super::earth::{box_average, earth_moment};
use super::means::Regions;
use super::raster::{rasterise, RasterSettings};
use super::raster_tests::moment;
use super::{FineGrid, Moment};
use crate::grid::Icosphere;

fn settings(seed: u64) -> DetailSettings {
    DetailSettings {
        seed,
        beta_land: 3.26,
        beta_sea: 3.17,
        amplitude: earth_amplitude(),
        first: 2.0,
        size: None,
        lows: None,
        lows_last: false,
    }
}

fn land_sea(level: usize) -> Moment {
    moment(level, |x, rng| {
        let base = if x[2] + 0.3 * x[0] > 0.2 {
            800.0
        } else {
            -4000.0
        };
        base + 500.0 * (rng.uniform() - 0.5)
    })
}

/// Gradient noise is 0 at the lattice points, bounded, deterministic and depends on the seed.
#[test]
fn gradient_noise_basics() {
    assert_eq!(gradient_noise(7, [3.0, -2.0, 5.0]), 0.0);
    let p = [0.37, 1.91, -4.2];
    assert_eq!(gradient_noise(7, p), gradient_noise(7, p));
    assert_ne!(gradient_noise(7, p), gradient_noise(8, p));
    let mut big: f64 = 0.0;
    for i in 0..2000 {
        let t = i as f64 * 0.0137;
        big = big.max(gradient_noise(1, [t, 2.0 * t + 0.3, -t * 0.7]).abs());
    }
    assert!(big > 0.1 && big < 1.5, "{big}");
}

/// The amplitude table: linear inside, constant beyond the ends; Earth's is filled.
#[test]
fn amplitude_interpolates() {
    let a = Amplitude {
        continental: vec![(0.0, 100.0), (1000.0, 300.0)],
        oceanic: vec![],
        near_sea: vec![],
    };
    assert_eq!(a.at(-50.0, true), 100.0);
    assert_eq!(a.at(500.0, true), 200.0);
    assert_eq!(a.at(5000.0, true), 300.0);
    assert_eq!(a.at(0.0, false), 0.0);
    let e = earth_amplitude();
    assert!(e.continental.len() > 10 && e.oceanic.len() > 10);
}

/// Step b keeps every cell's mean (to round-off), is the same at 1 and 2 threads bit for bit, differs
/// between seeds, and adds relief of the table's size inside the cells.
#[test]
fn detail_keeps_means_threads_equal() {
    let m = land_sea(3);
    let fine = FineGrid { nlat: 180 };
    let r = rasterise(&m, fine, RasterSettings::default(), 2);
    let (z1, rep) = add_detail(&m, &r, &settings(5), 1);
    let (z2, _) = add_detail(&m, &r, &settings(5), 2);
    assert!(z1 == z2, "threads differ");
    let (z3, _) = add_detail(&m, &r, &settings(6), 2);
    assert!(z1 != z3, "seed has no effect");
    let reg = Regions::new(&r, m.elevation.len());
    let worst = reg
        .means(&z1)
        .iter()
        .zip(&m.elevation)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max);
    assert!(worst < 1e-6, "{worst} {rep:?}");
    // the relief inside the cells: RMS of z − raster, area weighted, of the order of the table
    let d: Vec<f64> = z1
        .iter()
        .zip(&r.z)
        .map(|(a, b)| (a - b) * (a - b))
        .collect();
    let rms = reg.global_mean(&d).sqrt();
    assert!(rms > 150.0 && rms < 800.0, "{rms}");
}

/// The smooth mean keeping: a smooth error is removed without a constant remainder above the
/// tolerance; with a mask, only the movable pixels move and the means of regions that have some are
/// kept.
#[test]
fn keep_means_smooth_and_masked() {
    let m = land_sea(3);
    let fine = FineGrid { nlat: 120 };
    let r = rasterise(&m, fine, RasterSettings::default(), 2);
    let reg = Regions::new(&r, m.elevation.len());
    let mut z: Vec<f64> = (0..fine.len())
        .map(|w| r.z[w] + 50.0 * fine.pos(w / fine.nlon(), w % fine.nlon())[2])
        .collect();
    let z0 = z.clone();
    let rep = reg.keep_means(&mut z, &m.elevation, None);
    assert!(rep.passes > 0 && rep.constant_max == 0.0, "{rep:?}");
    assert!(rep.after_max < 1e-8, "{rep:?}");
    // the correction is continuous: its largest jump between east–west neighbours across a region
    // border is no larger than inside the regions (a per-region constant would make it far larger)
    let d: Vec<f64> = z.iter().zip(&z0).map(|(a, b)| a - b).collect();
    let nlon = fine.nlon();
    let (mut across, mut inside) = (0.0f64, 0.0f64);
    for w in 0..fine.len() {
        let e = w - w % nlon + (w % nlon + 1) % nlon;
        let j = (d[w] - d[e]).abs();
        if r.cell[w] == r.cell[e] {
            inside = inside.max(j);
        } else {
            across = across.max(j);
        }
    }
    assert!(across <= 1.5 * inside, "across {across} inside {inside}");
    let mv: Vec<bool> = (0..fine.len()).map(|w| w % 3 != 0).collect();
    let mut y = z.clone();
    for v in y.iter_mut() {
        *v += 10.0;
    }
    let before = y.clone();
    let rep = reg.keep_means(&mut y, &m.elevation, Some(&mv));
    assert!(rep.after_max < 1e-8, "{rep:?}");
    for w in 0..fine.len() {
        if !mv[w] {
            assert_eq!(y[w], before[w]);
        }
    }
}

/// Earth's helpers: the box average keeps a constant, the moment of a constant map is that constant,
/// and the moment's CSV reads back.
#[test]
fn earth_helpers() {
    let (z, fine) = box_average(&vec![-250.0f32; 36 * 72], 36, 72, 3);
    assert_eq!(fine.nlat, 12);
    assert!(z.iter().all(|&v| (v + 250.0).abs() < 1e-9));
    let fine = FineGrid { nlat: 90 };
    let crust = vec![1u8; 180 * 360];
    let m = earth_moment(&vec![321.0; fine.len()], fine, &crust, 2, 2);
    assert!(m.elevation.iter().all(|&v| (v - 321.0).abs() < 1e-9));
    assert!(m.continental.iter().all(|&c| c));
    assert_eq!(m.elevation.len(), Icosphere::new(2).len());
    let back = Moment::from_csv(&m.to_csv()).unwrap();
    assert_eq!(back.level, 2);
    for (a, b) in back.elevation.iter().zip(&m.elevation) {
        assert!((a - b).abs() < 0.06);
    }
}
