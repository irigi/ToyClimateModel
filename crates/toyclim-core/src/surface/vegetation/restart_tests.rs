//! PV in 3-D, guide step 1 (`docs/plans/guides/vegetation-3d.md`): the climate accumulator in
//! the restart file.
//!
//! Pass rules, written before the first run:
//!
//! - `accumulator_save_load_is_bitwise`: three points (different phases of a seasonal `tas`,
//!   different precipitation, snow on one point in part of the orbit), a 360-day orbit in steps
//!   of 86 400 / 7 s whose times are running sums as in the model, climatologies of 2 orbits.
//!   One accumulator runs 5 orbits uninterrupted. Others run the same steps but are saved after
//!   step k, the arrays loaded into a fresh accumulator built with [`ClimateAccumulator::new`],
//!   and continued. For k inside an orbit (k = 1000, inside the first climatology; k = 6000,
//!   inside the second), and for a run that called [`ClimateAccumulator::restart`] at day 100
//!   (`skip_until` not zero) and is cut at k = 1500 (before the skipped part ends) and k = 4000:
//!   every climatology the cut runs return is **bitwise** (`==`) the uninterrupted run's, and
//!   they return at the same steps.
//! - `accumulator_load_refuses_another_shape`: arrays saved by an accumulator of another
//!   orbit, number of parts, span or number of points are refused with an error naming the
//!   mismatch; a missing array is refused.

use super::climate::ClimateAccumulator;
use super::DAY;
use std::collections::HashMap;

const YEAR: f64 = 360.0 * DAY;
const NPTS: usize = 3;

fn forcing(t: f64) -> ([f64; NPTS], [f64; NPTS], [bool; NPTS]) {
    let ph = 2.0 * std::f64::consts::PI * t / YEAR;
    let tas = [
        280.0 + 20.0 * ph.sin(),
        265.0 + 25.0 * (ph + 2.0).sin(),
        300.0 + 3.0 * (3.0 * ph).cos(),
    ];
    let pr = [
        2e-5 * (1.0 + 0.5 * ph.cos()),
        1e-6,
        3e-5 * (1.0 + (2.0 * ph).sin().abs()),
    ];
    let sf = [true, ph.sin() > -0.3, true];
    (tas, pr, sf)
}

/// Run steps `from..to` (times as running sums from `t`); returns the climatologies with the
/// step at which each completed, and the time reached.
fn run(
    acc: &mut ClimateAccumulator,
    mut t: f64,
    from: usize,
    to: usize,
) -> (Vec<(usize, Vec<super::AnnualClimate>)>, f64) {
    let dt = DAY / 7.0;
    let mut out = Vec::new();
    for k in from..to {
        let (tas, pr, sf) = forcing(t + 0.5 * dt);
        if let Some(c) = acc.add(t, dt, &tas, &pr, &sf) {
            out.push((k, c));
        }
        t += dt;
    }
    (out, t)
}

fn reload(acc: &ClimateAccumulator) -> ClimateAccumulator {
    let saved: HashMap<String, Vec<f64>> = acc
        .save_arrays()
        .into_iter()
        .map(|(n, v)| (n.to_string(), v))
        .collect();
    let mut fresh = ClimateAccumulator::new(YEAR, 12, 2, NPTS);
    fresh
        .load_arrays(|name| saved.get(name).cloned().ok_or_else(|| format!("no {name}")))
        .unwrap();
    fresh
}

#[test]
fn accumulator_save_load_is_bitwise() {
    let total = 5 * 7 * 360;
    let check = |restart_day: Option<f64>, cut: usize| {
        let make = || {
            let mut a = ClimateAccumulator::new(YEAR, 12, 2, NPTS);
            if let Some(d) = restart_day {
                a.restart(d * DAY);
            }
            a
        };
        // with a restart at day d the steps start at day d
        let t0 = restart_day.map_or(0.0, |d| d * DAY);
        let mut whole = make();
        let (ref_out, _) = run(&mut whole, t0, 0, total);
        let mut first = make();
        let (mut out, t) = run(&mut first, t0, 0, cut);
        let mut second = reload(&first);
        let (rest, _) = run(&mut second, t, cut, total);
        out.extend(rest);
        eprintln!(
            "restart day {restart_day:?}, cut at step {cut}: {} climatologies at steps {:?}",
            out.len(),
            out.iter().map(|x| x.0).collect::<Vec<_>>()
        );
        assert!(!ref_out.is_empty());
        assert_eq!(out.len(), ref_out.len());
        for ((k1, c1), (k2, c2)) in out.iter().zip(&ref_out) {
            assert_eq!(k1, k2);
            assert_eq!(c1, c2, "climatology at step {k1} differs");
        }
    };
    check(None, 1000);
    check(None, 6000);
    check(Some(100.0), 1500);
    check(Some(100.0), 4000);
}

#[test]
fn accumulator_load_refuses_another_shape() {
    let mut a = ClimateAccumulator::new(YEAR, 12, 2, NPTS);
    run(&mut a, 0.0, 0, 500);
    let saved: HashMap<String, Vec<f64>> = a
        .save_arrays()
        .into_iter()
        .map(|(n, v)| (n.to_string(), v))
        .collect();
    let get = |name: &str| {
        saved
            .get(name)
            .cloned()
            .ok_or_else(|| format!("restart lacks {name}"))
    };
    for (other, what) in [
        (ClimateAccumulator::new(YEAR * 2.0, 12, 2, NPTS), "orbit"),
        (ClimateAccumulator::new(YEAR, 6, 2, NPTS), "parts"),
        (ClimateAccumulator::new(YEAR, 12, 1, NPTS), "span"),
        (ClimateAccumulator::new(YEAR, 12, 2, NPTS + 1), "points"),
    ] {
        let mut o = other;
        let err = o.load_arrays(get).unwrap_err();
        eprintln!("{what}: {err}");
        assert!(err.contains(what), "{what}: {err}");
    }
    let mut o = ClimateAccumulator::new(YEAR, 12, 2, NPTS);
    let err = o
        .load_arrays(|name| {
            if name.ends_with("t_sum") {
                Err(format!("restart lacks {name}"))
            } else {
                get(name)
            }
        })
        .unwrap_err();
    assert!(err.contains("t_sum"), "{err}");
}
