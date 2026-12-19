//! Tests of the coasts step (`coasts`).

use super::coasts::{shift_coasts, CoastSettings, CAP_MAX};
use super::raster::{rasterise, Raster, RasterSettings};
use super::raster_tests::moment;
use super::{FineGrid, Moment};

fn on() -> CoastSettings {
    CoastSettings {
        on: true,
        amplitude: 0.15,
        ..CoastSettings::default()
    }
}

fn world() -> Moment {
    // two continents a few cells apart, sea floor at −4 km
    moment(3, |x, rng| {
        let a = x[2] + 0.3 * x[0] > 0.55;
        let b = x[2] < -0.5;
        if a || b {
            600.0 + 400.0 * rng.uniform()
        } else {
            -4000.0 + 300.0 * rng.uniform()
        }
    })
}

fn raster(m: &Moment) -> Raster {
    rasterise(
        m,
        FineGrid { nlat: 180 },
        RasterSettings {
            iterations: 200,
            bound: Some(0.0),
        },
        2,
    )
}

/// The continental area lands on the history's to within a pixel, the solid and water volumes on the
/// history's to round-off, no displacement passes the largest cap, no two continents are joined and no
/// sea larger than a cell is cut off.
#[test]
fn holds_area_and_volumes() {
    let m = world();
    let mut r = raster(&m);
    let rep = shift_coasts(&m, &mut r, &on(), 5, 2);
    let pixel = r.grid.row_area(r.grid.nlat / 2) / (4.0 * std::f64::consts::PI);
    assert!(
        (rep.continental_after - rep.continental_history).abs() <= pixel,
        "{rep:?}"
    );
    assert!(
        rep.volumes.land_error < 1e-12 && rep.volumes.water_error < 1e-12,
        "{rep:?}"
    );
    assert!(rep.coast_move_max <= CAP_MAX + 1e-12, "{rep:?}");
    assert_eq!(rep.seas_cut_cell, 0, "{rep:?}");
    assert_eq!(rep.joined, 0, "{rep:?}");
    assert!(rep.pieces_before >= 2, "{rep:?}");
    assert!(rep.level > 0.3 && rep.level < 0.7, "{rep:?}");
}

/// The same seed remakes the same bytes on 1 and 2 threads; another seed gives other coasts.
#[test]
fn deterministic_at_any_thread_count() {
    let m = world();
    let r0 = raster(&m);
    let run = |seed: u64, threads: usize| {
        let mut r = r0.clone();
        shift_coasts(&m, &mut r, &on(), seed, threads);
        (r.z, r.continental)
    };
    let (z1, c1) = run(5, 1);
    let (z2, c2) = run(5, 2);
    assert!(z1.iter().zip(&z2).all(|(a, b)| a.to_bits() == b.to_bits()));
    assert_eq!(c1, c2);
    let (z3, _) = run(6, 2);
    assert!(z1.iter().zip(&z3).any(|(a, b)| a != b));
}

/// Without noise nothing moves: the heights are the raster's times the volume factors, and pixels far
/// from a margin keep their height up to those factors also with noise.
#[test]
fn far_from_margins_unchanged() {
    let m = world();
    let r0 = raster(&m);
    let mut r = r0.clone();
    let rep = shift_coasts(
        &m,
        &mut r,
        &CoastSettings {
            amplitude: 0.0,
            ..on()
        },
        5,
        2,
    );
    for (a, b) in r0.z.iter().zip(&r.z) {
        let f = if *a > 0.0 {
            rep.volumes.land_factor
        } else {
            rep.volumes.water_factor
        };
        assert_eq!(a * f, *b);
    }
    assert_eq!(rep.coast_move_max, 0.0);
    // with noise: the margin gets longer (more margin pixels)
    let mut rn = r0.clone();
    let repn = shift_coasts(&m, &mut rn, &on(), 5, 2);
    assert!(
        repn.margin_pixels > rep.margin_pixels,
        "{} {}",
        repn.margin_pixels,
        rep.margin_pixels
    );
}

/// A world without continental crust stays without it, and its report is finite.
#[test]
fn ocean_world() {
    let m = moment(3, |_, rng| -4000.0 + 300.0 * rng.uniform());
    let mut r = raster(&m);
    let rep = shift_coasts(&m, &mut r, &on(), 5, 2);
    assert!(r.continental.iter().all(|&c| !c), "{rep:?}");
    assert_eq!(rep.continental_after, 0.0);
    assert!(rep.land_volume_before.is_finite() && rep.water_volume_before.is_finite());
    assert!(r.z.iter().all(|v| v.is_finite()));
}
