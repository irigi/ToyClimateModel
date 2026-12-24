//! Column tests of the star-following shortwave form (`sw_form = "star_bands"`; owner decision
//! on questions 43–45 of 2026-12-16, ruling 2 and step 3). Rules written before the first run:
//!
//! 1. Energy: TOA net = atmospheric heating + surface absorption to 1e-6 W m⁻², clear and
//!    cloudy, under 2600, 3400 and 5772 K stars and the Sun as TSIS-1 (`[star] spectrum`).
//! 2. The band shares and the term weights sum to 1 for any T_eff in 2500–7000 K; every weight
//!    is ≥ 0.
//! 3. Against RRTMG_SW (fixture `testdata/star_bands_rrtmg.json`, written with the table by
//!    `tools/fit_sw_star_bands.py q56 fit2`): the pass rule of question 56 (docs/tuning.md), for
//!    the Sun as TSIS-1 on the adiabats and the held-out real columns of years 2 and 3, and for
//!    3400, 3000 and 2600 K on the adiabats (see the test). The values are printed.
//! 4. Keys: `sw_form = "two_term"` gives the two-term scheme bitwise; no `sw_form` gives the
//!    fitted table (the default since question 56, 2026-12-18); a table with "two_term", a
//!    two-term knob under "star_bands" (named or by default), a wrong shape and weights not
//!    summing to 1 are refused.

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
    let tsis = crate::io::spectrum::read(std::path::Path::new(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../cases/data/spectra/sun_tsis1_hsrs.txt"
    )))
    .unwrap();
    let spectra = [
        (2600.0, super::spectrum::Spectrum::Blackbody(2600.0)),
        (3400.0, super::spectrum::Spectrum::Blackbody(3400.0)),
        (5772.0, super::spectrum::Spectrum::Blackbody(5772.0)),
        (5772.0, tsis),
    ];
    for (t_eff, spectrum) in &spectra {
        let t_eff = *t_eff;
        for ts in [260.0, 300.0, 320.0] {
            for cloudy in [false, true] {
                let (t, q) = moist_adiabat(&geo, ts, 0.8);
                let mut scheme = TwoStream::new(Box::new(star_bands()), spectrum);
                let mut sfc = SurfaceExchange::default();
                let mut tile = Tile::new(TileKind::Ocean, 1.0, ts, f64::INFINITY, 0.06);
                tile.albedo_bands = [0.06, 0.25];
                sfc.tiles.push(tile);
                if cloudy {
                    scheme.clouds = Some(cloud_optics::CloudOpticsParams::new(
                        10.0, 30.0, 0.090361, spectrum,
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

#[derive(serde::Deserialize, Clone)]
struct FxColumn {
    p_half: Vec<f64>,
    t: Vec<f64>,
    q: Vec<f64>,
    ts: f64,
    albedo: [f64; 2],
    s0: f64,
    mu0: f64,
    co2_ppm: f64,
}

#[derive(serde::Deserialize)]
struct FxStar {
    name: String,
    t_eff: f64,
    /// The Sun as the TSIS-1 file (`[star] spectrum`); else a blackbody at `t_eff`.
    tsis: bool,
    /// RRTMG's (reflected, surface down, absorbed above 500 hPa) per column and group \[W m⁻²\].
    refs: std::collections::BTreeMap<String, Vec<[f64; 3]>>,
}

#[derive(serde::Deserialize)]
struct FxLimit {
    star: String,
    range: String,
    rms: [f64; 3],
}

#[derive(serde::Deserialize)]
struct Fixture {
    groups: std::collections::BTreeMap<String, Vec<FxColumn>>,
    stars: Vec<FxStar>,
    red_limits: Vec<FxLimit>,
    sun_rms: f64,
    sun_mean: f64,
}

/// (reflected, surface down, absorbed above 500 hPa) of the fitted table on the columns.
fn star_bands_triples(cols: &[FxColumn], star: &FxStar) -> Vec<[f64; 3]> {
    let mut knobs = toml::Table::new();
    knobs.insert("sw_form".into(), toml::Value::String("star_bands".into()));
    let spectrum = star.tsis.then(|| {
        concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../../cases/data/spectra/sun_tsis1_hsrs.txt"
        )
        .to_string()
    });
    let cs: Vec<Column> = cols
        .iter()
        .map(|c| Column {
            p_half: c.p_half.clone(),
            t: c.t.clone(),
            q: c.q.clone(),
            ts: c.ts,
            albedo: c.albedo,
            s0: c.s0,
            mu0: c.mu0,
            t_eff: star.t_eff,
            co2_ppm: c.co2_ppm,
            gravity: None,
            gas_constant: None,
            vapour_gas_constant: None,
            cloud: None,
            mu_min: None,
            spectrum: spectrum.clone(),
        })
        .collect();
    evaluate(&knobs, &cs)
        .unwrap()
        .iter()
        .zip(&cs)
        .map(|(x, c)| {
            let ph = &c.p_half;
            let k = ph.iter().position(|&p| p >= 5e4).unwrap();
            // net flux at 500 hPa, linear in p between half levels (as the fit tool)
            let w = (5e4 - ph[k - 1]) / (ph[k] - ph[k - 1]);
            let net500 = x.sw_net[k - 1] + w * (x.sw_net[k] - x.sw_net[k - 1]);
            [x.sw_up_top, x.sw_down_sfc, x.sw_net[0] - net500]
        })
        .collect()
}

/// The pass rule of question 56 (docs/tuning.md, 2e46c34 and the second decision), on the
/// fixture written with the table (`tools/fit_sw_star_bands.py q56 fit2`): the Sun as TSIS-1 on
/// the 108 adiabats and on the held-out real columns of years 2 and 3 separately, rms ≤ 2.5 and
/// |mean| ≤ 1.5 W m⁻²; 3400, 3000 and 2600 K on the adiabats of 250–300 K and 310–330 K no rms
/// above the previous 10-term table's. A 0.01 W m⁻² allowance for the fixture's 7 digits.
#[test]
fn star_bands_against_rrtmg() {
    let fx: Fixture = serde_json::from_str(include_str!("testdata/star_bands_rrtmg.json")).unwrap();
    let tol = 0.01;
    for star in &fx.stars {
        for (g, cols) in &fx.groups {
            let refs = &star.refs[g];
            let m = star_bands_triples(cols, star);
            let stats = |sel: &dyn Fn(&FxColumn) -> bool| {
                let (mut ss, mut sum, mut n) = ([0.0; 3], [0.0; 3], 0.0);
                for ((x, r), c) in m.iter().zip(refs).zip(cols) {
                    if sel(c) {
                        for i in 0..3 {
                            ss[i] += (x[i] - r[i]).powi(2);
                            sum[i] += x[i] - r[i];
                        }
                        n += 1.0;
                    }
                }
                (ss.map(|s| (s / n).sqrt()), sum.map(|s| s / n))
            };
            if star.tsis {
                let (rms, mean) = stats(&|_| true);
                println!("{} {g}: rms {rms:.2?}, mean {mean:+.2?} W m-2", star.name);
                assert!(
                    rms.iter().all(|&x| x <= fx.sun_rms + tol),
                    "{g}: rms {rms:?}"
                );
                assert!(
                    mean.iter().all(|&x| x.abs() <= fx.sun_mean + tol),
                    "{g}: mean {mean:?}"
                );
            } else if g == "adiabats" {
                for (range, lo, hi) in [("250-300 K", 250.0, 300.0), ("310-330 K", 310.0, 330.0)] {
                    let (rms, _) = stats(&|c| c.ts >= lo && c.ts <= hi);
                    let lim = fx
                        .red_limits
                        .iter()
                        .find(|l| l.star == star.name && l.range == range)
                        .unwrap();
                    println!(
                        "{} {range}: rms {rms:.2?} (limit {:.2?})",
                        star.name, lim.rms
                    );
                    for i in 0..3 {
                        assert!(rms[i] <= lim.rms[i] + tol, "{} {range}: {rms:?}", star.name);
                    }
                }
            }
        }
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
    // SemiGray::default() is the two-term form without the cloud split; parsed, the split is the
    // default since 2026-12-18, so the comparison names "combined".
    let base = run(SemiGray::default());
    {
        let sg = parse("sw_form = \"two_term\"\ncloud_nir_bands = \"combined\"").unwrap();
        assert!(sg.sw_star_bands.is_none());
        let f = run(sg);
        assert_eq!(f.sw_up_top.to_bits(), base.sw_up_top.to_bits());
        assert!(f
            .sw_net
            .iter()
            .zip(&base.sw_net)
            .all(|(a, b)| a.to_bits() == b.to_bits()));
    }
    assert!(parse("sw_form = \"two_term\"\nk_wv = [0.003, 0.25]").is_ok());
    let sb = parse("sw_form = \"star_bands\"").unwrap();
    assert_eq!(sb.sw_star_bands, Some(StarBands::fitted()));
    assert_eq!(parse("").unwrap().sw_star_bands, Some(StarBands::fitted()));
    let ones = vec!["[1.0]"; 14].join(", ");
    let one_term = format!(
        "sw_form = \"star_bands\"\nsw_terms = [[1, 0.0, 0.01, 0.0]]\nsw_term_weights = [{ones}]"
    );
    assert!(parse(&one_term).is_ok());
    for bad in [
        format!(
            "sw_form = \"two_term\"\nsw_terms = [[1, 0.0, 0.01, 0.0]]\nsw_term_weights = [{ones}]"
        ),
        "sw_form = \"star_bands\"\nsw_terms = [[1, 0.0, 0.01]]\nsw_term_weights = [[1.0]]"
            .to_string(),
        format!(
            "sw_form = \"star_bands\"\nsw_terms = [[1, 0.0, 0.01, 0.0]]\nsw_term_weights = [{}]",
            vec!["[0.5]"; 14].join(", ")
        ),
        "sw_form = \"star_bands\"\nsw_terms = [[2, 0.0, 0.01, 0.0]]\nsw_term_weights = [[1.0]]"
            .to_string(),
        "sw_form = \"k_table\"".to_string(),
        "k_wv = [0.003, 0.25]".to_string(),
        "sw_form = \"star_bands\"\nrayleigh = [0.18, 0.0, 0.02]".to_string(),
    ] {
        assert!(parse(&bad).is_err(), "{bad}");
    }
}
