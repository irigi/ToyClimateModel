//! Column tests of the separate near-infrared cloud bands (`[radiation] cloud_nir_bands =
//! "separate"`; owner decision on questions 43, 46 and 47, ruling 1 and step 2). Rules written
//! before the first run:
//!
//! 1. Energy: TOA net = atmospheric heating + surface absorption to 1e-6 W m⁻², clear and
//!    cloudy, under 2600, 3400 and 5772 K stars, with the two-term and the `star_bands`
//!    shortwave.
//! 2. No cloud: with the key on, the shortwave fluxes (reflected at the top, net at every half
//!    level, down at the surface) equal those with the key off to 1e-9 W m⁻², both forms, three
//!    stars (the split only shares a term's flux out over sub-bands of the same gas optics).
//! 3. Keys: key absent and `"separate"` give bitwise the same fluxes (the default since question
//!    56, 2026-12-18), with clouds, both forms; `"combined"` has no split; any other value is
//!    refused.
//! 4. Weights: the sub-bands of a gas term carry its weight to 1e-12 (relative); the two-term
//!    shares are the combined set's weights; each `star_bands` term's shares are ≥ 0 and sum to
//!    1; visible terms take cloud band 0, near-IR terms cloud bands 1, 2, 3 in order.
//! 5. Against RRTMG_SW with the same cloud (fixture `testdata/cloud_bands_rrtmg.json`, written by
//!    `tools/cloud_bands_columns.py`; Slingo / Ebert & Curry optics given to RRTMG per band): for
//!    every column (T_s 288 and 300 K; low liquid 50 and 150 g m⁻², high ice 20 g m⁻², both) and
//!    every star (the Sun, 3400 K, 2600 K), the key-on change of the reflected flux by the cloud,
//!    dR = R(cloudy) − R(clear), is within max(10 W m⁻², 15 % of RRTMG's dR) of RRTMG's, with
//!    either shortwave form; and under 3400 K and 2600 K the rms error of dR over the columns is
//!    smaller with the key on than with it off, with either form. The values are printed.

use super::cloud_bands;
use super::cloud_optics::CloudOpticsParams;
use super::offline::{evaluate, Column};
use super::semigray::SemiGray;
use super::solver::Fluxes;
use super::star_bands::StarBands;
use super::tests::moist_adiabat;
use super::*;
use crate::physics::column::testing::Geometry;
use crate::planet::Planet;
use crate::surface::{Tile, TileKind};

const STARS: [f64; 3] = [2600.0, 3400.0, 5772.0];

fn scheme(star: bool, separate: bool) -> SemiGray {
    SemiGray {
        sw_star_bands: star.then(StarBands::fitted),
        ..SemiGray::default()
    }
    .with_cloud_nir_bands(separate)
}

fn cloud_memory(l: usize) -> Vec<f64> {
    let mut m = vec![0.0; 3 * l];
    for k in [8, 18, 22] {
        m[k] = 0.6;
        m[l + k] = 0.05;
        m[2 * l + k] = if k == 8 { 0.02 } else { 0.0 };
    }
    m
}

/// One column (T_s 290 K, RH 0.8) through `TwoStream::apply`: (TOA net − heating − surface
/// absorption, fluxes).
fn column(sg: SemiGray, t_eff: f64, cloudy: bool) -> (f64, Fluxes) {
    let geo = Geometry::l26();
    let l = geo.dp.len();
    let planet = Planet::earth();
    let (t, q) = moist_adiabat(&geo, 290.0, 0.8);
    let mut sch = TwoStream::new(Box::new(sg), &super::spectrum::Spectrum::Blackbody(t_eff));
    let mut sfc = SurfaceExchange::default();
    let mut tile = Tile::new(TileKind::Ocean, 1.0, 290.0, f64::INFINITY, 0.06);
    tile.albedo_bands = [0.06, 0.25];
    sfc.tiles.push(tile);
    sch.clouds = Some(CloudOpticsParams::new(
        10.0,
        30.0,
        0.090361,
        &super::spectrum::Spectrum::Blackbody(t_eff),
    ));
    if cloudy {
        sfc.cloud = cloud_memory(l);
    }
    let mut st = ColumnState::new(l, 1);
    st.begin(1800.0);
    st.t.copy_from_slice(&t);
    st.q.copy_from_slice(&q);
    let mut ctx = geo.ctx(&planet, None, 1800.0);
    ctx.insolation = 900.0;
    ctx.cos_zenith = 0.6;
    let mut f = Fluxes::default();
    let mut cl = solver::CloudOptics::default();
    let has = sch.cloud_optics(&sfc, l, &mut cl);
    sch.fluxes(&ctx, &st, &sfc, has.then_some(&cl), &mut f);
    let mut diag = vec![0.0; 10];
    sch.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(l));
    let atm: f64 = (0..l)
        .map(|k| st.dt[k] * planet.cp * geo.dp[k] / planet.gravity)
        .sum();
    let sfc_net = sfc.sw_down * (1.0 - sfc.albedo()) + sfc.lw_down - sfc.lw_emission();
    (diag[2] - diag[1] - atm - sfc_net, f)
}

#[test]
fn cloud_bands_energy_closes() {
    for star in [false, true] {
        for t_eff in STARS {
            for cloudy in [false, true] {
                let (res, f) = column(scheme(star, true), t_eff, cloudy);
                assert!(
                    res.abs() < 1e-6,
                    "star_bands {star}, T_eff {t_eff}, cloudy {cloudy}: residual {res}"
                );
                assert!(f.sw_up_top > 0.0 && f.sw_up_top < 900.0 * 0.6);
            }
        }
    }
}

#[test]
fn cloud_bands_clear_sky_unchanged() {
    for star in [false, true] {
        for t_eff in STARS {
            let (_, a) = column(scheme(star, false), t_eff, false);
            let (_, b) = column(scheme(star, true), t_eff, false);
            let d_top = (a.sw_up_top - b.sw_up_top).abs();
            let d_net = a
                .sw_net
                .iter()
                .zip(&b.sw_net)
                .map(|(x, y)| (x - y).abs())
                .fold(0.0, f64::max);
            let d_sfc =
                (a.sw_down_sfc.iter().sum::<f64>() - b.sw_down_sfc.iter().sum::<f64>()).abs();
            println!("star_bands {star}, T_eff {t_eff}: clear-sky differences {d_top:.1e} {d_net:.1e} {d_sfc:.1e}");
            assert!(
                d_top.max(d_net).max(d_sfc) < 1e-9,
                "{d_top} {d_net} {d_sfc}"
            );
        }
    }
}

#[test]
fn cloud_bands_keys() {
    let parse = |s: &str| crate::physics::semigray(&toml::from_str(s).unwrap(), 400.0);
    for form in ["sw_form = \"two_term\"\n", "sw_form = \"star_bands\"\n"] {
        let base = parse(form).unwrap();
        assert!(base.cloud_split.is_some());
        let (_, f0) = column(base, 3400.0, true);
        let sep = parse(&format!("{form}cloud_nir_bands = \"separate\"")).unwrap();
        assert!(sep.cloud_split.is_some());
        let (_, f1) = column(sep, 3400.0, true);
        assert_eq!(f0.sw_up_top.to_bits(), f1.sw_up_top.to_bits());
        assert!(f0
            .sw_net
            .iter()
            .zip(&f1.sw_net)
            .all(|(a, b)| a.to_bits() == b.to_bits()));
        let comb = parse(&format!("{form}cloud_nir_bands = \"combined\"")).unwrap();
        assert!(comb.cloud_split.is_none());
        for bad in ["\"split\"", "true", "1"] {
            assert!(
                parse(&format!("{form}cloud_nir_bands = {bad}")).is_err(),
                "{bad}"
            );
        }
    }
}

#[test]
fn cloud_bands_weights() {
    for star in [false, true] {
        let gas = scheme(star, false);
        let sep = scheme(star, true);
        let split = sep.cloud_split.clone().unwrap();
        let n_gas = Opacity::sw_bands(&gas);
        assert_eq!(Opacity::sw_bands(&sep), split.len());
        // cloud band mapping
        let mut next = 0;
        for i in 0..n_gas {
            let ab = Opacity::sw_albedo_band(&gas, i);
            let js: Vec<usize> = split
                .iter()
                .enumerate()
                .filter(|(_, s)| s.0 == i)
                .map(|(e, s)| {
                    assert_eq!(e, next);
                    next += 1;
                    assert_eq!(Opacity::sw_albedo_band(&sep, e), ab);
                    assert_eq!(Opacity::sw_cloud_band(&sep, e), Some(s.1));
                    s.1
                })
                .collect();
            assert_eq!(js, if ab == 0 { vec![0] } else { vec![1, 2, 3] });
        }
        assert_eq!(Opacity::sw_cloud_band(&gas, 0), None);
        for t_eff in [2500.0, 2600.0, 3400.0, 5772.0, 7000.0] {
            let mut wg = vec![0.0; n_gas];
            Opacity::sw_weights(&gas, &super::spectrum::Spectrum::Blackbody(t_eff), &mut wg);
            let mut ws = vec![0.0; split.len()];
            Opacity::sw_weights(&sep, &super::spectrum::Spectrum::Blackbody(t_eff), &mut ws);
            for (i, &w) in wg.iter().enumerate() {
                let s: f64 = split
                    .iter()
                    .zip(&ws)
                    .filter(|((g, _), _)| *g == i)
                    .map(|(_, x)| x)
                    .sum();
                assert!(
                    (s - w).abs() <= 1e-12 * w.max(1e-300),
                    "{star} {t_eff} {i}: {s} vs {w}"
                );
            }
            assert!(ws.iter().all(|&x| x >= 0.0));
            if star {
                for sh in cloud_bands::star_band_shares(
                    &StarBands::fitted(),
                    &super::spectrum::Spectrum::Blackbody(t_eff),
                ) {
                    assert!(sh.iter().all(|&x| x >= 0.0));
                    assert!((sh.iter().sum::<f64>() - 1.0).abs() < 1e-12, "{sh:?}");
                }
            } else {
                // the two-term shares are the combined set's weights: τ of the combined set is
                // the share-weighted mean of the three bands
                let sh = cloud_bands::nir_shares(&super::spectrum::Spectrum::Blackbody(t_eff));
                let c = CloudOpticsParams::new(
                    10.0,
                    30.0,
                    0.090361,
                    &super::spectrum::Spectrum::Blackbody(t_eff),
                );
                let k: f64 = (0..3).map(|j| sh[j] * c.liquid_bands[j + 1].k_ext).sum();
                assert!(
                    (k - c.liquid[1].k_ext).abs() < 1e-9 * k,
                    "{k} {}",
                    c.liquid[1].k_ext
                );
            }
        }
    }
}

#[derive(serde::Deserialize)]
struct Fixture {
    columns: Vec<Column>,
    names: Vec<String>,
    /// Per star: name, T_eff of the model, RRTMG's (clear, cloudy) reflected flux per column.
    stars: Vec<(String, f64, Vec<[f64; 2]>)>,
}

#[test]
fn cloud_bands_against_rrtmg() {
    let fx: Fixture =
        serde_json::from_str(include_str!("testdata/cloud_bands_rrtmg.json")).unwrap();
    let mut failures = Vec::new();
    for form in ["two_term", "star_bands"] {
        for (name, t_eff, refs) in &fx.stars {
            let cols: Vec<Column> = fx
                .columns
                .iter()
                .map(|c| Column {
                    t_eff: *t_eff,
                    ..c.clone()
                })
                .collect();
            let clear: Vec<Column> = cols
                .iter()
                .map(|c| Column {
                    cloud: None,
                    ..c.clone()
                })
                .collect();
            let mut rms = [0.0; 2];
            for (n, sep) in ["combined", "separate"].iter().enumerate() {
                let mut knobs = toml::Table::new();
                knobs.insert("sw_form".into(), toml::Value::String(form.into()));
                knobs.insert(
                    "cloud_nir_bands".into(),
                    toml::Value::String(sep.to_string()),
                );
                let a = evaluate(&knobs, &cols).unwrap();
                let c = evaluate(&knobs, &clear).unwrap();
                let mut ss = 0.0;
                for (i, ((x, y), r)) in a.iter().zip(&c).zip(refs).enumerate() {
                    let dr = x.sw_up_top - y.sw_up_top;
                    let dref = r[1] - r[0];
                    ss += (dr - dref).powi(2);
                    let tol = (0.15 * dref.abs()).max(10.0);
                    println!(
                        "{form}, {sep}, {name}, {}: dR {dr:.2} RRTMG {dref:.2} (error {:+.2}, \
                         allowed {tol:.2})",
                        fx.names[i],
                        dr - dref
                    );
                    if n == 1 && (dr - dref).abs() > tol {
                        failures.push(format!("{form}, {name}, {}", fx.names[i]));
                    }
                }
                rms[n] = (ss / refs.len() as f64).sqrt();
            }
            println!(
                "{form}, {name}: rms error of dR, combined {:.2}, separate {:.2}",
                rms[0], rms[1]
            );
            if *t_eff < 5000.0 && rms[1] >= rms[0] {
                failures.push(format!("{form}, {name}: rms not smaller with the key on"));
            }
        }
    }
    assert!(failures.is_empty(), "{failures:#?}");
}

/// The convective-cloud probe (`[clouds] conv_probe`) changes no flux, tendency or earlier
/// diagnostic, by day and night, and gives the fluxes of fresh calls with its own clouds;
/// with the clouds of the model's call it repeats that call.
#[test]
fn conv_probe_gives_fresh_calls_and_changes_nothing() {
    let geo = Geometry::l26();
    let l = 26;
    let planet = Planet::earth();
    let (t, q) = moist_adiabat(&geo, 290.0, 0.8);
    let sun = super::spectrum::Spectrum::Blackbody(5772.0);
    let make = |probe: bool| {
        let mut s = TwoStream::new(Box::new(scheme(true, true)), &sun);
        s.clouds = Some(CloudOpticsParams::new(10.0, 30.0, 0.090361, &sun));
        (s.cre_split, s.conv_probe) = (true, probe);
        s
    };
    let full = cloud_memory(l);
    let mut less = full.clone();
    less[8] = 0.0;
    let mut more = full.clone();
    (more[10], more[l + 10], more[2 * l + 10]) = (0.3, 0.01, 0.01);
    let none = vec![0.0; 3 * l];
    for (cos_zenith, sunlight) in [(0.6, 900.0), (0.0, 0.0)] {
        let mut ctx = geo.ctx(&planet, None, 1800.0);
        (ctx.insolation, ctx.cos_zenith) = (sunlight, cos_zenith);
        for (main, a, b) in [
            (&full, &less, &more),
            (&full, &none, &full),
            (&none, &none, &more),
        ] {
            let mut sfc = SurfaceExchange::default();
            let mut tile = Tile::new(TileKind::Ocean, 1.0, 290.0, f64::INFINITY, 0.06);
            tile.albedo_bands = [0.06, 0.25];
            sfc.tiles.push(tile);
            let run = |probe: bool, clouds: &[f64]| {
                let mut st = ColumnState::new(l, 1);
                st.begin(1800.0);
                st.t.copy_from_slice(&t);
                st.q.copy_from_slice(&q);
                let mut x = sfc.clone();
                x.cloud = clouds.to_vec();
                let s = make(probe);
                let mut d = vec![0.0; s.diagnostics().len()];
                s.apply(&ctx, &mut st, &mut x, &mut d, &mut Workspace::new(l));
                (d, st.dt, [x.sw_down, x.lw_down, x.toa_net, x.albedo()])
            };
            let split = &main[..l];
            let plain = [&main[..], split].concat();
            let probed = [&main[..], split, &[0.0, 0.0], &a[..], &b[..]].concat();
            let (d0, dt0, s0) = run(false, &plain);
            let (d1, dt1, s1) = run(true, &probed);
            assert_eq!((d0.len(), d1.len()), (10, 17));
            assert_eq!((&d0[..], dt0, s0), (&d1[..10], dt1, s1));
            assert_eq!(d1[10], d1[1]);
            for (i, m) in [a, b].into_iter().enumerate() {
                let (d, ..) = run(false, &[&m[..], &m[..l]].concat());
                assert_eq!(d1[11 + 3 * i..14 + 3 * i], [d[1], d[2], d[5]], "{i}");
            }
        }
    }
}
