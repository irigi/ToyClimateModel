//! The books of a fresh start from oversaturated air (question 434, [`super::first_step`]).

use super::first_step::{correct, keep, keep_runoff, settle};
use super::{from_config, Primitive};
use crate::config::Config;
use crate::model::Model;
use crate::physics::driver::Exchange as X;
use crate::surface::{Surface, SurfaceParams};
use crate::Real;

/// A case of `cases/worlds` with the start humidity times `factor`; on land snow, a nearly
/// empty and a full bucket in turn.
fn world(case: &str, factor: f64) -> Primitive {
    let root = std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..");
    let text = std::fs::read_to_string(root.join(format!("cases/worlds/{case}_t21.toml")))
        .unwrap()
        .replace(
            "\"worlds/testworld.npy\"",
            &format!("\"{}\"", root.join("worlds/testworld.npy").display()),
        );
    let mut m = from_config(&Config::parse(&text).unwrap()).unwrap();
    for s in [&mut m.prev, &mut m.curr] {
        for q in s.gq.iter_mut() {
            for x in q.as_mut_slice() {
                *x *= factor as Real;
            }
        }
        for q in s.tracers.iter_mut() {
            for x in q.as_mut_slice() {
                *x *= factor as Real;
            }
        }
    }
    if let Some(s) = m.surface.as_mut() {
        let land: Vec<usize> = (0..s.len()).filter(|&p| s.land_fraction[p] > 0.0).collect();
        for (i, &p) in land.iter().enumerate() {
            match i % 4 {
                0 => s.snow[p] = 30.0,
                1 => s.bucket[p] = 0.01,
                2 => s.bucket[p] = s.bucket_capacity(p),
                _ => {}
            }
        }
    }
    m
}

/// Water \[mm\] of the air and of the ground, and heat of the ground \[J m⁻²\], each less its
/// books.
fn books(m: &Primitive) -> [f64; 3] {
    let d = m.diagnostics();
    let g = |n: &str| d.iter().find(|(k, _)| *k == n).unwrap().1;
    let area = 4.0 * std::f64::consts::PI * m.planet.radius.powi(2);
    let l = m.condensable.as_ref().unwrap().latent_heat;
    [
        (g("latent_energy") / l - g("cum_evap") + g("cum_precip") - g("cum_fixer")) / area,
        (g("surface_water") - g("cum_precip")
            + g("cum_evap")
            + g("cum_runoff")
            + g("cum_ocean_uptake"))
            / area,
        (g("surface_energy") - g("cum_sfc_net") - g("cum_ice_cap") - g("cum_qflux")) / area,
    ]
}

/// Six steps over sea and over land with snow: the water of the air agrees with the books after
/// steps 1 and 2, the water and the heat of the ground after every step, and no store of water is
/// negative.
/// Booked as before, the air misses millimetres after step 2.
#[test]
fn fresh_start_books_close() {
    for case in ["gray_aquaplanet", "testworld"] {
        let run = |mended: bool| -> Vec<[f64; 3]> {
            let mut m = world(case, 3.0);
            let b0 = books(&m);
            (0..6)
                .map(|_| {
                    if !mended {
                        m.first_step = None;
                    }
                    m.step();
                    let s = m.surface.as_ref().unwrap();
                    for p in 0..s.len() {
                        assert!(
                            s.bucket[p] >= 0.0 && s.snow[p] >= 0.0 && s.ice_snow[p] >= 0.0,
                            "{case}, point {p}: water below zero"
                        );
                    }
                    let b = books(&m);
                    [0, 1, 2].map(|i| b[i] - b0[i])
                })
                .collect()
        };
        let (new, old) = (run(true), run(false));
        println!("{case}: step 2 mended {:?}, before {:?}", new[1], old[1]);
        assert_eq!(new[0], old[0], "step 1 is not touched");
        assert!(old[1][0].abs() > 1.0, "{case}: the start is not wet enough");
        // the air after steps 1 and 2; later the leapfrog's own odd-even wobble comes in
        for b in &new[..2] {
            assert!(b[0].abs() < 1e-2, "{case}: air {} mm", b[0]);
        }
        for b in &new {
            assert!(b[1].abs() < 1e-9, "{case}: ground {} mm", b[1]);
            assert!(b[2].abs() < 1.0, "{case}: ground {} J/m2", b[2]);
        }
    }
}

/// A world of sea, sea ice, snow and bare land, where step 2 takes back more rain, snow, dew and
/// heat than it brings: nothing goes below zero, the ground's water and the sea's heat change by
/// exactly 2 F₂ − F₁. The soil has the temperatures of a step 2 without correction, and the heat
/// that is booked is what the ground got. The ice cover changes between the steps.
#[test]
fn takes_back_more_than_it_brings() {
    let (dt, n) = (1200.0, 6);
    let mut s = Surface::aquaplanet(SurfaceParams::default(), vec![290.0; n]);
    s.land_fraction = vec![0.0, 0.0, 1.0, 1.0, 1.0, 0.4];
    s.ice_h = vec![0.0, 0.3, 0.0, 0.0, 0.0, 0.2];
    for p in [1, 5] {
        s.t_ml[p] = s.params.t_freeze_sea;
    }
    s.snow = vec![0.0, 0.0, 0.5, 0.0, 0.0, 0.1];
    s.bucket = vec![0.0, 0.0, 10.0, 0.0, 150.0, 3.0];
    // heat into the ground per cell area
    let heat_in = |ex: &[f64], s: &Surface| -> Vec<f64> {
        (keep(ex, Some(s))
            .as_chunks::<{ super::first_step::N }>()
            .0
            .iter())
        .enumerate()
        .map(|(p, a)| {
            let fl = s.land_fraction[p];
            fl * a[7] + (1.0 - fl) * a[9] - s.params.lf * a[1]
        })
        .collect()
    };
    let exchange = |k: f64, s: &Surface| -> Vec<f64> {
        let mut ex = vec![0.0; n * X::N];
        for (p, e) in ex.as_chunks_mut::<{ X::N }>().0.iter_mut().enumerate() {
            let f = s.fractions(p);
            (e[X::RAIN], e[X::SNOW]) = (k * 6e-3, k * 1e-3);
            e[X::PRECIP] = e[X::RAIN] + e[X::SNOW];
            for t in 0..3 {
                e[X::TS + t] = 271.0;
                e[X::GROUND + t] = k * 50.0;
                e[X::TEVAP + t] = -k * 2e-5 * (1.0 + t as f64);
                e[X::EVAP] += f[t] * e[X::TEVAP + t];
            }
        }
        let heat = heat_in(&ex, s);
        for (e, a) in ex.as_chunks_mut::<{ X::N }>().0.iter_mut().zip(heat) {
            e[X::SFC_NET] = a;
        }
        ex
    };
    let f1 = exchange(1.0, &s);
    let mut first = keep(&f1, Some(&s));
    s.apply_physics(&f1, 1.0, dt);
    keep_runoff(&mut first, &s);
    let ran_off = s.fluxes.runoff[4] * dt;
    assert!(ran_off > 8.0 && s.bucket[4] == 150.0);
    s.ice_h[1] = 0.1; // another cover in step 2
    s.ice_snow[1] = 0.0; // and its snow has melted
    let f2 = exchange(0.45, &s);
    let mut plain = s.clone();
    plain.apply_physics(&f2, 0.5, dt);
    let (want, before) = {
        let a = keep(&f2, Some(&s));
        let stores: Vec<(f64, f64)> = (0..n).map(|p| (s.water(p), s.energy(p))).collect();
        (a, stores)
    };
    let mut ex = f2.clone();
    let rest = correct(&mut ex, &first, Some(&mut s), dt);
    assert!(rest[1].ice > 0.0);
    s.apply_sea_land(&ex, &f2, 0.5, dt);
    // land that melted its snow in step 1 gives it back as water
    assert!(rest[3].frozen < 0.0 && s.snow[3] == 0.0);
    settle(&mut s, &mut ex, &first, &rest, dt);
    // the full bucket stays full but for a little evaporation: what is taken back ran off
    let lost = 150.0 - s.bucket[4];
    assert!(lost < 0.01, "{lost}");
    assert!(s.fluxes.runoff[4] * dt < -0.5);
    for p in 0..n {
        assert!(
            s.bucket[p] >= 0.0 && s.snow[p] >= 0.0 && s.ice_snow[p] >= 0.0,
            "point {p}: {} {} {}",
            s.bucket[p],
            s.snow[p],
            s.ice_snow[p]
        );
        let fl = s.land_fraction[p];
        let k = super::first_step::N;
        let a: Vec<f64> = (0..k)
            .map(|i| 2.0 * want[p * k + i] - first[p * k + i])
            .collect();
        // evaporation and heat per land (6, 7) and per sea area (8, 9)
        let evap = fl * a[6] + (1.0 - fl) * a[8];
        let water = (a[0] + a[1] - evap - s.fluxes.runoff[p] - s.fluxes.ocean_uptake[p]) * dt;
        let heat = if fl > 0.0 {
            assert_eq!(
                s.soil_t[p], plain.soil_t[p],
                "point {p}: the soil is touched"
            );
            ex[p * X::N + X::SFC_NET] * dt
        } else {
            (a[9] - s.params.lf * a[1]) * dt
        };
        let got = (s.water(p) - before[p].0, s.energy(p) - before[p].1);
        assert!(
            (got.0 - water).abs() < 1e-9,
            "point {p}: water {} {water}",
            got.0
        );
        let cap = s.fluxes.ice_cap[p] * dt;
        assert!(
            (got.1 - cap - heat).abs() < 1e-2,
            "point {p}: heat {} {heat}",
            got.1
        );
    }
}

/// A restart goes on bit for bit, also after step 1; only that one carries the amounts of step
/// 1. One from a later step has nothing to correct, so a run from a saved state is as before.
#[test]
fn restart_after_any_step() {
    for stop in [1, 2, 3] {
        let mut a = world("testworld", 3.0);
        for _ in 0..stop {
            a.step();
        }
        let (arrays, scalars) = a.restart_state();
        assert_eq!(arrays.iter().any(|(n, _)| n == "first_step"), stop == 1);
        let mut b = world("testworld", 1.0);
        b.load_restart_state(&arrays, &scalars).unwrap();
        assert_eq!(b.first_step.is_some(), stop == 1);
        if stop == 1 {
            // tools/restart_regrid.py copies the template's array into a later state
            let mut later = scalars.clone();
            later.iter_mut().find(|(n, _)| n == "steps").unwrap().1 = 1000.0;
            let mut c = world("testworld", 1.0);
            c.load_restart_state(&arrays, &later).unwrap();
            assert!(c.first_step.is_none());
        }
        for _ in 0..3 {
            a.step();
            b.step();
        }
        assert!(a.first_step.is_none() && b.first_step.is_none());
        let bits = |m: &Primitive| -> Vec<u64> {
            let (arrays, scalars) = m.restart_state();
            arrays
                .iter()
                .flat_map(|(_, x)| x)
                .flat_map(|c| [(c.re as f64).to_bits(), (c.im as f64).to_bits()])
                .chain(scalars.iter().map(|(_, x)| x.to_bits()))
                .collect()
        };
        assert!(bits(&a) == bits(&b), "restart after step {stop}");
    }
}

/// One column of land, bare or under snow, through a start in which the skin jumps: the soil goes
/// as without the correction, bucket and snow get 2 F₂ − F₁, and the heat books close.
#[test]
fn land_column_keeps_its_heat() {
    let dt = 1200.0;
    for (snow0, t0) in [(0.0, 290.0), (20.0, 262.0), (0.02, 273.0)] {
        for (k1, k2) in [(1.0, 0.1), (0.1, 1.0)] {
            let mut s = Surface::aquaplanet(SurfaceParams::default(), vec![t0; 1]);
            s.land_fraction = vec![1.0];
            s.snow = vec![snow0];
            s.bucket = vec![60.0];
            let (w0, e0) = (s.water(0), s.energy(0));
            let exchange = |k: f64, s: &Surface| -> Vec<f64> {
                let mut e = vec![0.0; X::N];
                (e[X::RAIN], e[X::SNOW]) = (k * 2e-3, k * 1e-3);
                e[X::PRECIP] = e[X::RAIN] + e[X::SNOW];
                e[X::TEVAP + 2] = k * 1e-4;
                e[X::EVAP] = e[X::TEVAP + 2];
                e[X::GROUND + 2] = -k * 400.0;
                let a = keep(&e, Some(s));
                e[X::SFC_NET] = a[7] - s.params.lf * a[1];
                e
            };
            let f1 = exchange(k1, &s);
            let mut first = keep(&f1, Some(&s));
            s.apply_physics(&f1, 1.0, dt);
            keep_runoff(&mut first, &s);
            let mut booked = f1[X::SFC_NET];
            let f2 = exchange(k2, &s);
            let mut plain = s.clone();
            plain.apply_physics(&f2, 0.5, dt);
            let mut ex = f2.clone();
            let rest = correct(&mut ex, &first, Some(&mut s), dt);
            s.apply_sea_land(&ex, &f2, 0.5, dt);
            settle(&mut s, &mut ex, &first, &rest, dt);
            booked += ex[X::SFC_NET];
            assert_eq!(s.soil_t[0], plain.soil_t[0]);
            let water = 2.0 * (f2[X::PRECIP] - f2[X::EVAP]) * dt;
            let (dw, de) = (s.water(0) - w0, s.energy(0) - e0);
            assert!((dw - water).abs() < 1e-9, "snow {snow0}: {dw} {water}");
            assert!((de - booked * dt).abs() < 1e-2, "snow {snow0}: {de}");
            assert!(s.snow[0] >= 0.0 && (snow0 < 1.0 || s.snow[0] != plain.snow[0]));
        }
    }
}

/// Land that fills up: a bucket that is full just after step 1, and snow at its cap. What is
/// taken back comes out of what ran off in step 2, not out of the full stores.
#[test]
fn full_stores_stay_full() {
    let dt = 1000.0;
    let mut s = Surface::aquaplanet(SurfaceParams::default(), vec![260.0; 2]);
    s.land_fraction = vec![1.0; 2];
    s.bucket = vec![140.0, 0.0];
    s.snow = vec![0.0, s.params.snow_cap];
    // 10 and 6 mm of rain on one cell, 1 and 0.8 mm of snow on the other
    let exchange = |rain: f64, snow: f64| -> Vec<f64> {
        let mut e = vec![0.0; 2 * X::N];
        (e[X::RAIN], e[X::PRECIP]) = (rain / dt, rain / dt);
        (e[X::N + X::SNOW], e[X::N + X::PRECIP]) = (snow / dt, snow / dt);
        e[X::N + X::SFC_NET] = -s.params.lf * snow / dt;
        e
    };
    let (f1, f2) = (exchange(10.0, 1.0), exchange(6.0, 0.8));
    let mut first = keep(&f1, Some(&s));
    s.apply_physics(&f1, 1.0, dt);
    keep_runoff(&mut first, &s);
    let mut ex = f2.clone();
    let rest = correct(&mut ex, &first, Some(&mut s), dt);
    s.apply_sea_land(&ex, &f2, 0.5, dt);
    settle(&mut s, &mut ex, &first, &rest, dt);
    let near = |a: f64, b: f64| assert!((a - b).abs() < 1e-9, "{a} {b}");
    near(s.bucket[0], 150.0);
    near(s.fluxes.runoff[0] * dt, 2.0);
    near(s.snow[1], s.params.snow_cap);
    near(s.fluxes.runoff[1] * dt, 0.6);
    let lf = s.params.lf;
    near(s.fluxes.ice_cap[1] * dt / lf, 0.6);
    near(ex[X::N + X::SFC_NET] * dt / lf, -0.6);
}
