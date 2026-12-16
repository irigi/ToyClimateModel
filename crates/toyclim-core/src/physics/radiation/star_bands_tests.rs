//! Column tests of the star-following shortwave form (`sw_form = "star_bands"`; owner decision
//! on questions 43–45 of 2026-12-16, ruling 2 and step 3). Rules written before the first run:
//!
//! 1. Energy: TOA net = atmospheric heating + surface absorption to 1e-6 W m⁻², clear and
//!    cloudy, under 2600, 3400 and 5772 K stars.
//! 2. The band shares and the term weights sum to 1 for any T_eff in 2500–7000 K; every weight
//!    is ≥ 0.
//! 3. Against RRTMG_SW (fixture `testdata/star_bands_rrtmg.json`, written by
//!    `tools/fit_sw_star_bands.py` from the same RRTMG runs the fit used): for each star (the
//!    Sun, 3400 K, 3000 K) over T_s 250–330 K, the rms of the reflected flux at the top, the
//!    downward flux at the surface and the flux absorbed above 500 hPa are each ≤ 10 W m⁻² at
//!    the column's incident flux. The rms values are printed.
//! 4. Keys: no `sw_form` and `sw_form = "two_term"` give the two-term scheme bitwise; a table
//!    without "star_bands", a wrong shape and weights not summing to 1 are refused.

use super::offline::{evaluate, Column};
use super::semigray::SemiGray;
use super::solver::Fluxes;
use super::star_bands::{StarBands, RRTMG_BANDS};
use super::tests::moist_adiabat;
use super::*;
use crate::physics::column::testing::Geometry;
use crate::planet::Planet;
use crate::surface::{Tile, TileKind};

fn star_bands() -> SemiGray {
    SemiGray {
        sw_star_bands: Some(StarBands::fitted()),
        ..SemiGray::default()
    }
}

#[test]
fn star_bands_energy_closes() {
    let geo = Geometry::l26();
    let l = geo.dp.len();
    let planet = Planet::earth();
    for t_eff in [2600.0, 3400.0, 5772.0] {
        for ts in [260.0, 300.0, 320.0] {
            for cloudy in [false, true] {
                let (t, q) = moist_adiabat(&geo, ts, 0.8);
                let mut scheme = TwoStream::new(
                    Box::new(star_bands()),
                    &super::spectrum::Spectrum::Blackbody(t_eff),
                );
                let mut sfc = SurfaceExchange::default();
                let mut tile = Tile::new(TileKind::Ocean, 1.0, ts, f64::INFINITY, 0.06);
                tile.albedo_bands = [0.06, 0.25];
                sfc.tiles.push(tile);
                if cloudy {
                    scheme.clouds = Some(cloud_optics::CloudOpticsParams::new(
                        10.0,
                        30.0,
                        0.090361,
                        &super::spectrum::Spectrum::Blackbody(t_eff),
                    ));
                    let mut m = vec![0.0; 3 * l];
                    for k in [8, 18, 22] {
                        m[k] = 0.6;
                        m[l + k] = 0.05;
                        m[2 * l + k] = if k == 8 { 0.02 } else { 0.0 };
                    }
                    sfc.cloud = m;
                }
                let mut st = ColumnState::new(l, 1);
                st.begin(1800.0);
                st.t.copy_from_slice(&t);
                st.q.copy_from_slice(&q);
                let mut ctx = geo.ctx(&planet, None, 1800.0);
                ctx.insolation = 900.0;
                ctx.cos_zenith = 0.6;
                let mut diag = vec![0.0; 10];
                scheme.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(l));
                let atm: f64 = (0..l)
                    .map(|k| st.dt[k] * planet.cp * geo.dp[k] / planet.gravity)
                    .sum();
                let sfc_net = sfc.sw_down * (1.0 - sfc.albedo()) + sfc.lw_down - sfc.lw_emission();
                let toa = diag[2] - diag[1];
                assert!(
                    (toa - atm - sfc_net).abs() < 1e-6,
                    "T_eff {t_eff}, T_s {ts}, cloudy {cloudy}: {toa} vs {atm} + {sfc_net}"
                );
                assert!(diag[2] > 0.0 && diag[2] < 900.0);
            }
        }
    }
}

#[test]
fn star_bands_weights_sum_to_one() {
    let sb = StarBands::fitted();
    assert_eq!(sb.weights.len(), RRTMG_BANDS.len());
    for w in &sb.weights {
        assert!(w.iter().all(|&x| x >= 0.0));
        assert!((w.iter().sum::<f64>() - 1.0).abs() < 1e-9);
    }
    let mut out = vec![0.0; sb.terms.len()];
    let mut vis = Vec::new();
    for t_eff in [2500.0, 2600.0, 3000.0, 3400.0, 4500.0, 5772.0, 7000.0] {
        let s = StarBands::band_shares(&super::spectrum::Spectrum::Blackbody(t_eff));
        assert!(s.iter().all(|&x| x >= 0.0));
        assert!((s.iter().sum::<f64>() - 1.0).abs() < 1e-12);
        sb.term_weights(&super::spectrum::Spectrum::Blackbody(t_eff), &mut out);
        assert!(out.iter().all(|&x| x >= 0.0));
        assert!((out.iter().sum::<f64>() - 1.0).abs() < 1e-9, "{t_eff}");
        vis.push(
            out.iter()
                .zip(&sb.terms)
                .filter(|(_, t)| t.albedo_band == 0)
                .map(|(w, _)| w)
                .sum::<f64>(),
        );
    }
    // the visible share rises with the star's temperature
    assert!(vis.windows(2).all(|p| p[1] > p[0]), "{vis:?}");
}

#[derive(serde::Deserialize)]
struct Fixture {
    columns: Vec<Column>,
    /// Per star: T_eff of the model, and RRTMG's (reflected, surface down, absorbed above
    /// 500 hPa) per column \[W m⁻²\].
    stars: Vec<(String, f64, Vec<[f64; 3]>)>,
}

#[test]
fn star_bands_against_rrtmg() {
    let fx: Fixture = serde_json::from_str(include_str!("testdata/star_bands_rrtmg.json")).unwrap();
    let mut knobs = toml::Table::new();
    knobs.insert("sw_form".into(), toml::Value::String("star_bands".into()));
    for (name, t_eff, refs) in &fx.stars {
        let cols: Vec<Column> = fx
            .columns
            .iter()
            .map(|c| Column {
                t_eff: *t_eff,
                ..c.clone()
            })
            .collect();
        let r = evaluate(&knobs, &cols).unwrap();
        let mut ss = [0.0; 3];
        for ((x, c), rf) in r.iter().zip(&cols).zip(refs) {
            let ph = &c.p_half;
            let k = ph.iter().position(|&p| p >= 5e4).unwrap();
            // net flux at 500 hPa, linear in p between half levels (as the fit tool)
            let w = (5e4 - ph[k - 1]) / (ph[k] - ph[k - 1]);
            let net500 = x.sw_net[k - 1] + w * (x.sw_net[k] - x.sw_net[k - 1]);
            let m = [x.sw_up_top, x.sw_down_sfc, x.sw_net[0] - net500];
            for i in 0..3 {
                ss[i] += (m[i] - rf[i]).powi(2);
            }
        }
        let n = refs.len() as f64;
        let rms = ss.map(|s| (s / n).sqrt());
        println!(
            "{name}: rms reflected {:.2}, surface down {:.2}, absorbed above 500 hPa {:.2} W m-2 \
             ({n} columns)",
            rms[0], rms[1], rms[2]
        );
        assert!(rms.iter().all(|&x| x <= 10.0), "{name}: {rms:?}");
    }
}

#[test]
fn star_bands_keys() {
    let geo = Geometry::l26();
    let (t, q) = moist_adiabat(&geo, 288.0, 0.75);
    let planet = Planet::earth();
    let mut ctx = geo.ctx(&planet, None, 1800.0);
    ctx.insolation = 1000.0;
    ctx.cos_zenith = 0.5;
    let mut st = ColumnState::new(t.len(), 1);
    st.begin(1800.0);
    st.t.copy_from_slice(&t);
    st.q.copy_from_slice(&q);
    let mut sfc = SurfaceExchange::default();
    let mut tile = Tile::new(TileKind::Ocean, 1.0, 288.0, f64::INFINITY, 0.06);
    tile.albedo_bands = [0.06, 0.06];
    sfc.tiles.push(tile);
    let run = |sg: SemiGray| {
        let mut f = Fluxes::default();
        TwoStream::new(Box::new(sg), &super::spectrum::Spectrum::Blackbody(3400.0))
            .fluxes(&ctx, &st, &sfc, None, &mut f);
        f
    };
    let parse = |s: &str| crate::physics::semigray(&toml::from_str(s).unwrap(), 400.0);
    let base = run(SemiGray::default());
    for s in ["", "sw_form = \"two_term\""] {
        let sg = parse(s).unwrap();
        assert!(sg.sw_star_bands.is_none());
        let f = run(sg);
        assert_eq!(f.sw_up_top.to_bits(), base.sw_up_top.to_bits());
        assert!(f
            .sw_net
            .iter()
            .zip(&base.sw_net)
            .all(|(a, b)| a.to_bits() == b.to_bits()));
    }
    let sb = parse("sw_form = \"star_bands\"").unwrap();
    assert_eq!(sb.sw_star_bands, Some(StarBands::fitted()));
    let ones = vec!["[1.0]"; 14].join(", ");
    let one_term = format!(
        "sw_form = \"star_bands\"\nsw_terms = [[1, 0.0, 0.01, 0.0]]\nsw_term_weights = [{ones}]"
    );
    assert!(parse(&one_term).is_ok());
    for bad in [
        format!("sw_terms = [[1, 0.0, 0.01, 0.0]]\nsw_term_weights = [{ones}]"),
        "sw_form = \"star_bands\"\nsw_terms = [[1, 0.0, 0.01]]\nsw_term_weights = [[1.0]]"
            .to_string(),
        format!(
            "sw_form = \"star_bands\"\nsw_terms = [[1, 0.0, 0.01, 0.0]]\nsw_term_weights = [{}]",
            vec!["[0.5]"; 14].join(", ")
        ),
        "sw_form = \"star_bands\"\nsw_terms = [[2, 0.0, 0.01, 0.0]]\nsw_term_weights = [[1.0]]"
            .to_string(),
        "sw_form = \"k_table\"".to_string(),
    ] {
        assert!(parse(&bad).is_err(), "{bad}");
    }
}
