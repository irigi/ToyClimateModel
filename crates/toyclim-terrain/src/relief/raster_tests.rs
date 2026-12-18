//! Tests of G2 step a (`raster`).

use super::means::MeanRule;
use super::raster::{rasterise, RasterSettings};
use super::{FineGrid, Moment};
use crate::grid::{Icosphere, Rng};
use std::f64::consts::PI;

pub(super) fn moment(level: usize, f: impl Fn([f64; 3], &mut Rng) -> f64) -> Moment {
    let g = Icosphere::new(level);
    let mut rng = Rng::new(11);
    let elevation: Vec<f64> = g.pos.iter().map(|&x| f(x, &mut rng)).collect();
    let n = g.len();
    Moment {
        level,
        continental: elevation.iter().map(|&e| e > 0.0).collect(),
        elevation,
        thickness: vec![35_000.0; n],
        age: (0..n).map(|k| k as f64).collect(),
        belt_since: vec![f64::NAN; n],
    }
}

/// The exact pixel areas tile the sphere.
#[test]
fn pixel_areas_sum_to_the_sphere() {
    let f = FineGrid { nlat: 90 };
    let s: f64 = (0..f.nlat).map(|i| f.row_area(i) * f.nlon() as f64).sum();
    assert!((s / (4.0 * PI) - 1.0).abs() < 1e-13, "{s}");
}

/// A constant moment stays constant.
#[test]
fn constant_stays_constant() {
    let m = moment(3, |_, _| 1234.5);
    let r = rasterise(&m, FineGrid { nlat: 90 }, RasterSettings::default(), 2);
    assert!(r.report.bound_excess_max < 1e-9, "{:?}", r.report);
    let worst = r.z.iter().map(|z| (z - 1234.5).abs()).fold(0.0, f64::max);
    assert!(worst < 1e-9, "{worst}");
}

/// The rule before 2026-12-18.
fn cell_rule(bound: Option<f64>) -> RasterSettings {
    RasterSettings {
        bound,
        rule: MeanRule::Cell,
        ..Default::default()
    }
}

/// Rule Cell. Random cell values (a land–sea contrast of kilometres): every region keeps its cell's
/// area mean to round-off; 1 and 2 threads give the same raster bit for bit; the step left at region
/// borders is small against the jumps between cells.
#[test]
fn area_means_kept_and_threads_equal() {
    let m = moment(4, |x, rng| {
        let base = if x[2] + 0.3 * x[0] > 0.2 {
            800.0
        } else {
            -4000.0
        };
        base + 500.0 * (rng.uniform() - 0.5)
    });
    let fine = FineGrid { nlat: 180 };
    let free = cell_rule(None);
    let r1 = rasterise(&m, fine, free, 1);
    let r2 = rasterise(&m, fine, free, 2);
    let b1 = rasterise(&m, fine, cell_rule(Some(0.0)), 1);
    let b2 = rasterise(&m, fine, cell_rule(Some(0.0)), 2);
    assert!(b1
        .z
        .iter()
        .zip(&b2.z)
        .all(|(a, b)| a.to_bits() == b.to_bits()));
    assert!(r1
        .z
        .iter()
        .zip(&r2.z)
        .all(|(a, b)| a.to_bits() == b.to_bits()));
    let rep = r1.report;
    eprintln!("{rep:?}");
    assert_eq!(rep.cells_without_pixels, 0);
    assert!(rep.mean_error_max < 1e-9, "{rep:?}");
    // cell-to-cell jumps are up to ~5 km; the last sweep must change far less than that
    assert!(rep.last_change_max < 50.0, "{rep:?}");
    assert!(r1.z.iter().all(|z| z.is_finite()));
}

/// More sweeps change less (the iteration converges to Tobler's fixed point).
#[test]
fn sweeps_converge() {
    let m = moment(3, |_, rng| 3000.0 * rng.uniform());
    let fine = FineGrid { nlat: 90 };
    let step = |n| {
        rasterise(
            &m,
            fine,
            RasterSettings {
                iterations: n,
                ..cell_rule(None)
            },
            2,
        )
        .report
        .last_change_max
    };
    let (a, b, c) = (step(10), step(100), step(400));
    eprintln!("change in the last sweep after 10 / 100 / 400 sweeps: {a:.2} / {b:.2} / {c:.2} m");
    assert!(b < a && c < b, "{a} {b} {c}");
}

/// A moment read back from its CSV equals the one in memory (to the CSV's decimals).
#[test]
fn moment_csv_round_trip() {
    use crate::generate::{history, GenerateSettings};
    let s = GenerateSettings {
        level: 3,
        myr: 20.0,
        nlat: 45,
        ..Default::default()
    };
    let h = history(3, &s, 2);
    let pm = h.moment();
    let a = Moment::from_plates(&h, &pm);
    let b = Moment::from_csv(&h.moment_csv(&pm)).unwrap();
    assert_eq!(a.level, b.level);
    assert_eq!(a.continental, b.continental);
    for (x, y) in a.elevation.iter().zip(&b.elevation) {
        assert!((x - y).abs() <= 0.051, "{x} {y}");
    }
    for (x, y) in a.belt_since.iter().zip(&b.belt_since) {
        assert!(
            (x.is_nan() && y.is_nan()) || (x - y).abs() <= 6e-4,
            "{x} {y}"
        );
    }
}

/// With bounds, every pixel stays within its region's bounds (to a small excess left by the last,
/// exact restoring), the means are still kept, and the extremes are those of the cells.
#[test]
fn bounds_hold_and_means_kept() {
    let m = moment(4, |x, rng| {
        let base = if x[2] + 0.3 * x[0] > 0.2 {
            800.0
        } else {
            -4000.0
        };
        base + 3000.0 * (rng.uniform() - 0.5)
    });
    let fine = FineGrid { nlat: 180 };
    let free = rasterise(&m, fine, cell_rule(None), 2);
    let b = rasterise(&m, fine, cell_rule(Some(0.0)), 2);
    let (lo, hi) = m
        .elevation
        .iter()
        .fold((f64::MAX, f64::MIN), |(a, b), &v| (a.min(v), b.max(v)));
    let range = |z: &[f64]| {
        z.iter()
            .fold((f64::MAX, f64::MIN), |(a, b), &v| (a.min(v), b.max(v)))
    };
    eprintln!(
        "cells {lo:.0}..{hi:.0}; free {:?}; bounded {:?}; {:?}",
        range(&free.z),
        range(&b.z),
        b.report
    );
    assert!(b.report.mean_error_max < 1e-9, "{:?}", b.report);
    assert!(b.report.bound_excess_max < 1.0, "{:?}", b.report);
    let (blo, bhi) = range(&b.z);
    assert!(blo >= lo - 1.0 && bhi <= hi + 1.0);
}

/// Review: a pixel whose own cell has a belt age gets a finite one (a corner without a belt and of zero
/// weight must not make it NaN).
#[test]
fn belt_age_finite_where_the_cell_has_one() {
    let mut m = moment(3, |_, rng| 1000.0 * rng.uniform());
    let g = Icosphere::new(3);
    m.belt_since = g
        .pos
        .iter()
        .map(|x| {
            if x[0] > 0.1 {
                50.0 + 100.0 * x[2]
            } else {
                f64::NAN
            }
        })
        .collect();
    let r = rasterise(&m, FineGrid { nlat: 90 }, RasterSettings::default(), 2);
    let bad = (0..r.z.len())
        .filter(|&w| m.belt_since[r.cell[w] as usize].is_finite() && !r.belt_since[w].is_finite())
        .count();
    assert_eq!(bad, 0);
}

/// Rule Smooth (owner's ruling on question 123): the hat-weighted means are kept (before the volume
/// hold, to the solver's tolerance; after it, to the size of the factors), the land and water volumes
/// are the history's to round-off, the sea level stays 0 (no pixel changes sign in the hold), and 1 and
/// 2 threads give the same raster bit for bit.
#[test]
fn smooth_keeps_volumes_and_threads_equal() {
    use super::means::{history_volumes, MeanRule};
    let m = moment(4, |x, rng| {
        let base = if x[2] + 0.3 * x[0] > 0.2 {
            800.0
        } else {
            -4000.0
        };
        base + 1500.0 * (rng.uniform() - 0.5)
    });
    let g = Icosphere::new(4);
    let fine = FineGrid { nlat: 180 };
    let r1 = rasterise(&m, fine, RasterSettings::default(), 1);
    let r2 = rasterise(&m, fine, RasterSettings::default(), 2);
    assert_eq!(r1.rule, MeanRule::Smooth);
    assert!(r1
        .z
        .iter()
        .zip(&r2.z)
        .all(|(a, b)| a.to_bits() == b.to_bits()));
    let rep = r1.report;
    eprintln!("{rep:?}");
    let k = rep.hat_keep.unwrap();
    assert!(k.after_max < 1e-3, "{k:?}");
    let v = rep.volumes.unwrap();
    assert!(v.land_error < 1e-12 && v.water_error < 1e-12, "{v:?}");
    // the volumes measured independently
    let (hl, hw) = history_volumes(&m.elevation, &g.area);
    let (mut l, mut w) = (0.0, 0.0);
    for (i, row) in r1.z.chunks(fine.nlon()).enumerate() {
        for &z in row {
            l += fine.row_area(i) * z.max(0.0);
            w += fine.row_area(i) * (-z).max(0.0);
        }
    }
    assert!((l / hl - 1.0).abs() < 1e-12 && (w / hw - 1.0).abs() < 1e-12);
    assert!(rep.mean_error_max < 0.05 * 4000.0, "{rep:?}");
    assert!(r1.z.iter().all(|z| z.is_finite()));
}

/// Rule Smooth: no height of a continent reaches an oceanic pixel. Two moments that differ only in the
/// continental cells' heights (all well above sea level, the noise small enough that no pixel changes
/// sign: the hold of the water volume would otherwise see continental pixels) give oceanic pixels equal
/// bit for bit.
#[test]
fn smooth_does_not_leak_across_margins() {
    let base = |x: [f64; 3], rng: &mut Rng| {
        let r = rng.uniform();
        if x[2] + 0.3 * x[0] > 0.2 {
            1500.0 + 300.0 * r
        } else {
            -4000.0 + 300.0 * r
        }
    };
    let a = moment(4, base);
    let mut b = moment(4, base);
    for (e, &c) in b.elevation.iter_mut().zip(&b.continental) {
        if c {
            *e = 2.0 * *e + 500.0;
        }
    }
    let fine = FineGrid { nlat: 180 };
    let ra = rasterise(&a, fine, RasterSettings::default(), 2);
    let rb = rasterise(&b, fine, RasterSettings::default(), 2);
    let mut differ = 0;
    for w in 0..ra.z.len() {
        if !ra.continental[w] {
            assert!(ra.z[w] < 0.0 && rb.z[w] < 0.0);
            if ra.z[w].to_bits() != rb.z[w].to_bits() {
                differ += 1;
            }
        } else {
            assert!(ra.z[w] > 0.0 && rb.z[w] > 0.0);
        }
    }
    assert_eq!(differ, 0);
    // and the continents did change
    assert!((0..ra.z.len()).any(|w| ra.continental[w] && ra.z[w] != rb.z[w]));
}
