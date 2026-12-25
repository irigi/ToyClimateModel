//! Tests of the few-band longwave (`docs/plans/lw-few-band-rust.md`, section 5, parts B to D).

use super::super::semigray::SemiGray;
use super::super::solver::{CloudOptics, Fluxes, LayerOptics};
use super::super::spectrum::Spectrum;
use super::super::tests::moist_adiabat;
use super::super::{cloud_optics::CloudOpticsParams, Opacity, TwoStream, STEFAN_BOLTZMANN};
use super::*;
use crate::physics::column::testing::Geometry;
use crate::physics::column::{ColumnScheme, SurfaceExchange, Workspace};
use crate::planet::Planet;
use crate::surface::{Tile, TileKind};

fn data() -> Data {
    Table::built_in().unwrap().data.clone()
}
/// The older form with fitted vapour: terms without a vapour class.
fn round3() -> Data {
    Table::read(include_str!("testdata/few_band_table_round3.json"))
        .unwrap()
        .data
}
fn form_of(d: Data) -> FewBand {
    FewBand::new(Arc::new(Table::new(d).unwrap()), 0.0, 0.0)
}
/// The form without N₂–N₂ absorption.
fn no_n2() -> FewBand {
    let mut d = data();
    for v in &mut d.intervals {
        v.n2 = None;
    }
    form_of(d)
}
fn scheme(form: FewBand, co2_ppm: f64) -> SemiGray {
    SemiGray {
        co2_ppm,
        lw_few_band: Some(form),
        ..SemiGray::default()
    }
}
fn ocean(ts: f64) -> SurfaceExchange {
    let mut sfc = SurfaceExchange::default();
    sfc.tiles
        .push(Tile::new(TileKind::Ocean, 1.0, ts, f64::INFINITY, 0.1));
    sfc
}
fn state(t: &[f64], q: &[f64]) -> ColumnState {
    let mut st = ColumnState::new(t.len(), 1);
    st.begin(1800.0);
    st.t.copy_from_slice(t);
    st.q.copy_from_slice(q);
    st
}

/// A column of the tests.
struct Col {
    geo: Geometry,
    t: Vec<f64>,
    q: Vec<f64>,
    ts: f64,
}
/// 0.3, 1 and 3 bar, moist, nowhere warmer above.
fn cols() -> Vec<Col> {
    [(0.3e5, 240.0), (1e5, 288.0), (3e5, 300.0)]
        .iter()
        .map(|&(ps, ts)| {
            let geo = Geometry::new(&crate::primitive::vertical::L26_HALF, ps);
            let t: Vec<f64> = (geo.p.iter())
                .map(|p| (ts * (p / ps).powf(0.2)).max(190.0))
                .collect();
            let planet = Planet::earth();
            let w = crate::physics::condensation::Condensable::water();
            let q = (geo.p.iter().zip(&t))
                .map(|(p, t)| {
                    let q = 0.7 * w.qsat(&planet, *t, *p);
                    if *p < 1e4 {
                        q.min(3e-6)
                    } else {
                        q
                    }
                })
                .collect();
            Col { geo, t, q, ts }
        })
        .collect()
}
fn solve(sg: &SemiGray, c: &Col) -> Fluxes {
    let planet = Planet::earth();
    let mut f = Fluxes::default();
    TwoStream::new(Box::new(sg.clone()), &Spectrum::Blackbody(5772.0)).fluxes(
        &c.geo.ctx(&planet, None, 1800.0),
        &state(&c.t, &c.q),
        &ocean(c.ts),
        None,
        &mut f,
    );
    f
}
fn optics(sg: &SemiGray, c: &Col, gravity: f64) -> LayerOptics {
    let mut planet = Planet::earth();
    planet.gravity = gravity;
    let mut o = LayerOptics::new(c.t.len(), sg.sw_bands(), sg.lw_bands());
    sg.layer_optics(
        &c.geo.ctx(&planet, None, 1800.0),
        &state(&c.t, &c.q),
        &mut o,
    );
    o
}
fn sigma_t4(t: f64) -> f64 {
    STEFAN_BOLTZMANN * t.powi(4)
}

/// The reference numbers of `tools/lw_few_band_table.py testdata`.
#[derive(Deserialize)]
struct Ref {
    #[serde(rename = "about")]
    _about: String,
    ozone: [f64; 5],
    #[serde(rename = "molar_mass_air")]
    _molar_mass_air: f64,
    columns: Vec<super::super::offline::Column>,
    cases: Vec<Case>,
    tau: Vec<TauCase>,
}
#[derive(Deserialize)]
struct Case {
    co2_ppm: f64,
    ch4_ppm: f64,
    n2o_ppm: f64,
    ozone: bool,
    vapour_classes: bool,
    /// `[column][up, down][half level]`
    fluxes: Vec<[Vec<f64>; 2]>,
}
#[derive(Deserialize)]
struct TauCase {
    vapour_classes: bool,
    /// `[column 1, column 4][term][layer]`
    tau: Vec<Vec<Vec<f64>>>,
}

/// The made-up vapour classes of `vapour_table` in `tools/lw_few_band_table.py`: six intervals
/// without CO₂ of the older form get one more term, 42 in all.
fn with_vapour_classes() -> FewBand {
    let mut d = round3();
    let mut terms = Vec::new();
    for t in &d.terms {
        if t.co2.is_some() {
            terms.push(t.clone());
            continue;
        }
        let b = t.interval as f64;
        d.tables.push(
            (d.ln_p.iter())
                .map(|lp| {
                    (d.t.iter())
                        .map(|t| {
                            let x = t - 260.0;
                            (1e-21 * (b + 1.0)).ln() + 0.5 * lp.sin() + 0.01 * x + 2e-5 * x * x
                        })
                        .collect()
                })
                .collect(),
        );
        terms.push(Term {
            share: 0.05,
            h2o: Some(Strength::Table(d.tables.len() - 1)),
            ..t.clone()
        });
        terms.push(Term {
            share: 0.95,
            ..t.clone()
        });
    }
    d.terms = terms;
    form_of(d)
}

/// Part B, rows 3 and 4: optical depths and fluxes against the Python reference, with the built-in
/// table, with the older one and with one that has more terms.
#[test]
fn equals_the_python_reference() {
    let built_in = FewBand::new(Table::built_in().unwrap(), 0.0, 0.0);
    compare(include_str!("testdata/few_band_ref_full.json"), &[built_in]);
    compare(
        include_str!("testdata/few_band_ref.json"),
        &[form_of(round3()), with_vapour_classes()],
    );
}
fn compare(numbers: &str, forms: &[FewBand]) {
    let r: Ref = serde_json::from_str(numbers).unwrap();
    let col = |c: &super::super::offline::Column, co2_ppm: f64| {
        // the reference's molar mass changes with CO₂, its vapour ratio does not
        let (ma, mc, x) = (28.965e-3, 44.0095e-3, co2_ppm * 1e-6);
        let mut planet = Planet::earth();
        planet.gas_constant = R_UNIVERSAL / ((1.0 - x) * ma + x * mc);
        planet.gravity = c.gravity.unwrap();
        let mut water = crate::physics::condensation::Condensable::water();
        water.r_vapor = planet.gas_constant / 0.622;
        let ps = *c.p_half.last().unwrap();
        let half: Vec<f64> = c.p_half.iter().map(|p| p / ps).collect();
        // layer pressures as the reference (and `toyclim radiation`) has them, the mean of the half
        // levels; the model's own full levels differ from it by up to 2 % near the top
        let mut geo = Geometry::new(&half, ps);
        for (p, h) in geo.p.iter_mut().zip(c.p_half.windows(2)) {
            *p = 0.5 * (h[0] + h[1]);
        }
        (planet, water, geo)
    };
    let (mut worst, mut worst_tau) = (0.0f64, 0.0f64);
    for case in &r.cases {
        let mut sg = scheme(
            forms[usize::from(case.vapour_classes)].clone(),
            case.co2_ppm,
        );
        let fb = sg.lw_few_band.as_mut().unwrap();
        (fb.ch4_ppm, fb.n2o_ppm) = (case.ch4_ppm, case.n2o_ppm);
        if case.ozone {
            let [f, core, wing, p, w] = r.ozone;
            sg.lw_ozone_band = Some([f, core, wing]);
            (sg.lw_ozone_p, sg.lw_ozone_width) = (Some(p), Some(w));
        }
        let ts = TwoStream::new(Box::new(sg), &Spectrum::Blackbody(5772.0));
        for (c, want) in r.columns.iter().zip(&case.fluxes) {
            let (planet, water, geo) = col(c, case.co2_ppm);
            let mut f = Fluxes::default();
            ts.fluxes(
                &geo.ctx(&planet, Some(&water), 1.0),
                &state(&c.t, &c.q),
                &ocean(c.ts),
                None,
                &mut f,
            );
            for (got, want) in [(&f.lw_up, &want[0]), (&f.lw_down, &want[1])] {
                assert_eq!(got.len(), want.len());
                for (a, b) in got.iter().zip(want) {
                    worst = worst.max((a - b).abs());
                }
            }
        }
    }
    for case in &r.tau {
        let mut sg = scheme(forms[usize::from(case.vapour_classes)].clone(), 400.0);
        let fb = sg.lw_few_band.as_mut().unwrap();
        (fb.ch4_ppm, fb.n2o_ppm) = (1.9, 0.33);
        for (n, want) in [1, 4].into_iter().zip(&case.tau) {
            let c = &r.columns[n];
            let (planet, water, geo) = col(c, 400.0);
            let l = c.t.len();
            let mut o = LayerOptics::new(l, sg.sw_bands(), sg.lw_bands());
            let ctx = geo.ctx(&planet, Some(&water), 1.0);
            sg.layer_optics(&ctx, &state(&c.t, &c.q), &mut o);
            assert_eq!(want.len() + 1, sg.lw_bands());
            for (i, term) in want.iter().enumerate() {
                for (k, b) in term.iter().enumerate() {
                    let a = o.lw_tau[i * l + k];
                    if a.max(*b) > 1e-12 {
                        worst_tau = worst_tau.max((a / b - 1.0).abs());
                    }
                }
            }
            assert!(o.lw_tau[want.len() * l..].iter().all(|x| *x == 0.0));
        }
    }
    println!("largest difference: flux {worst:.2e} W m-2, optical depth {worst_tau:.2e} relative");
    assert!(worst <= 0.005, "flux {worst}");
    assert!(worst_tau <= 5e-5, "optical depth {worst_tau}");
}

/// Part C 1: heating = net flux difference, and top = air + ground, clear, with clouds, and with the
/// calling interval.
#[test]
fn energy_closes() {
    let planet = Planet::earth();
    for c in cols() {
        let l = c.t.len();
        let settings = [(false, 0.0), (true, 0.0), (true, 3600.0)];
        for (form, (cloudy, interval)) in [form_of(data()), with_vapour_classes()]
            .iter()
            .flat_map(|f| settings.map(|s| (f, s)))
        {
            let mut sg = scheme(form.clone(), 400.0);
            sg.lw_ozone_band = Some([0.12, 10.4, 0.24]);
            sg.aerosol_lw_tau = 0.02;
            let sun = Spectrum::Blackbody(5772.0);
            let mut ts = TwoStream::new(Box::new(sg), &sun);
            ts.interval = interval;
            let mut sfc = ocean(c.ts + 1.0);
            if cloudy {
                ts.clouds = Some(CloudOpticsParams::new(10.0, 30.0, 0.090361, &sun));
                let mut m = vec![0.0; 3 * l];
                (m[l - 4], m[2 * l - 4]) = (0.5, 0.05);
                (m[8], m[2 * l + 8]) = (0.3, 0.01);
                sfc.cloud = m;
            }
            sfc.held.resize(ts.held(l), 0.0);
            let mut ctx = c.geo.ctx(&planet, None, 1800.0);
            (ctx.insolation, ctx.cos_zenith) = (600.0, 0.5);
            let mut st = state(&c.t, &c.q);
            let mut diag = vec![0.0; ts.diagnostics().len()];
            ts.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(l));
            let atm: f64 = (0..l)
                .map(|k| st.dt[k] * planet.cp * c.geo.dp[k] / planet.gravity)
                .sum();
            let ground = sfc.sw_down * (1.0 - sfc.albedo()) + sfc.lw_down - sfc.lw_emission();
            let top = diag[2] - diag[1];
            assert!((top - atm - ground).abs() < 1e-6, "{top} {atm} {ground}");
            // the column's heating is the difference of its net fluxes
            let mut cl = CloudOptics::default();
            let on = ts.cloud_optics(&sfc, l, &mut cl);
            assert_eq!(on, cloudy);
            let mut f = Fluxes::default();
            ts.fluxes(&ctx, &state(&c.t, &c.q), &sfc, on.then_some(&cl), &mut f);
            let net = |k: usize| f.sw_net[k] + f.lw_down[k] - f.lw_up[k];
            assert!((atm - (net(0) - net(l))).abs() < 1e-9);
        }
    }
}

/// Part C 2, 3 and 6: one temperature gives σT⁴, no absorber leaves the ground's emission, twice
/// the gravity halves every optical depth.
#[test]
fn isothermal_empty_and_heavy() {
    let forms = [form_of(data()), with_vapour_classes()];
    let all = (forms.iter()).flat_map(|f| cols().into_iter().map(move |c| (c, f.clone())));
    for (mut c, form) in all {
        let o = optics(&scheme(form.clone(), 400.0), &c, 9.81);
        let h = optics(&scheme(form.clone(), 400.0), &c, 19.62);
        for (a, b) in o.lw_tau.iter().zip(&h.lw_tau) {
            assert!((b - 0.5 * a).abs() <= 1e-12 * a, "{a} {b}");
        }
        let empty = Col {
            q: vec![0.0; c.q.len()],
            t: c.t.clone(),
            geo: Geometry::new(&c.geo.half, c.geo.ps),
            ts: c.ts,
        };
        let f = solve(&scheme(no_n2(), 0.0), &empty);
        let want = sigma_t4(c.ts);
        assert!((f.lw_up.iter()).all(|x| (x / want - 1.0).abs() < 1e-9));
        assert!(f.lw_down.iter().all(|x| *x == 0.0));
        c.t.fill(255.0);
        c.ts = 255.0;
        let f = solve(&scheme(form, 400.0), &c);
        let want = sigma_t4(255.0);
        assert!((f.lw_up.iter()).all(|x| (x / want - 1.0).abs() < 1e-9));
    }
}

/// Part C 4 and 5: every absorber alone lowers the OLR and sends flux down; more CO₂ never raises
/// the OLR; with very much vapour the flux to the ground is that of the lowest layer.
#[test]
fn absorbers_and_the_thick_limit() {
    for c in cols() {
        let l = c.t.len();
        let dry = Col {
            q: vec![0.0; l],
            t: c.t.clone(),
            geo: Geometry::new(&c.geo.half, c.geo.ps),
            ts: c.ts,
        };
        let with = |f: &dyn Fn(&mut SemiGray)| {
            let mut sg = scheme(no_n2(), 0.0);
            f(&mut sg);
            sg
        };
        let few = |sg: &mut SemiGray, ch4: f64, n2o: f64| {
            let fb = sg.lw_few_band.as_mut().unwrap();
            (fb.ch4_ppm, fb.n2o_ppm) = (ch4, n2o);
        };
        let lone = [
            solve(&with(&|_| ()), &c),
            solve(&with(&|s| s.co2_ppm = 400.0), &dry),
            solve(&with(&|s| s.lw_few_band = Some(form_of(data()))), &dry),
            solve(&with(&|s| few(s, 2.0, 0.0)), &dry),
            solve(&with(&|s| few(s, 0.0, 0.3)), &dry),
            solve(&with(&|s| s.lw_ozone_band = Some([0.1, 10.0, 0.2])), &dry),
            solve(&with(&|s| s.aerosol_lw_tau = 0.02), &dry),
        ];
        for (i, f) in lone.iter().enumerate() {
            assert!(f.lw_up[0] < sigma_t4(c.ts) - 1e-6, "{i}: {}", f.lw_up[0]);
            assert!(f.lw_down[l] > 1e-6, "{i}: {}", f.lw_down[l]);
        }
        let mut last = f64::INFINITY;
        for x in [0.0, 1e-3, 1.0, 100.0, 400.0, 3200.0, 1e5] {
            let o = solve(&scheme(form_of(data()), x), &c).lw_up[0];
            assert!(o <= last + 1e-9, "{x} ppm: {o} after {last}");
            last = o;
        }
        // vapour strengths × 1000 (the vapour amount itself cannot grow that far)
        let mut d = data();
        for c in d.terms.iter_mut().flat_map(|t| &mut t.class) {
            for i in [c.table, c.table_self] {
                for x in d.tables[i].iter_mut().flatten() {
                    *x += 1e3f64.ln();
                }
            }
            for x in c.ln_self.iter_mut().chain(&mut c.ln_foreign) {
                *x += 1e6f64.ln();
            }
        }
        if c.ts > 280.0 {
            let form = form_of(d);
            let mut fr = vec![0.0; form.bands(false)];
            form.planck_fraction(c.t[l - 1], None, &mut fr);
            let want = sigma_t4(c.t[l - 1]) * (1.0 - fr.last().unwrap());
            let got = solve(&scheme(form, 400.0), &c).lw_down[l];
            assert!((got / want - 1.0).abs() < 1e-3, "{got} {want}");
        }
    }
}

/// Part C 7 and 8: finite numbers at the edges; the Planck shares sum to 1.
#[test]
fn edges_and_shares() {
    for mut c in cols() {
        for t in [100.0, 400.0] {
            c.t.fill(t);
            c.ts = t;
            for (q, co2) in [(0.0, 0.0), (0.0, 400.0), (0.05, 0.0), (0.05, 1e5)] {
                c.q.fill(q);
                for form in [form_of(data()), with_vapour_classes()] {
                    let mut sg = scheme(form, co2);
                    sg.lw_ozone_band = Some([0.1, 10.0, 0.2]);
                    let f = solve(&sg, &c);
                    assert!(f.lw_up.iter().chain(&f.lw_down).all(|x| x.is_finite()));
                }
            }
        }
    }
    let (new, old) = (form_of(data()), with_vapour_classes());
    for (form, share, n) in [
        (&old, None, 43),
        (&old, Some(0.12), 44),
        (&new, None, 55),
        (&new, Some(0.12), 57),
    ] {
        assert_eq!(form.bands(share.is_some()), n);
        let mut x = vec![0.0; n];
        for i in 0..=30 {
            let t = 100.0 + 10.0 * i as f64;
            form.planck_fraction(t, share, &mut x);
            assert!((x.iter().sum::<f64>() - 1.0).abs() < 1e-12);
            assert!(
                x.iter().all(|x| *x >= 0.0) && x[n - 1] < 0.02,
                "{t} K: {x:?}"
            );
        }
    }
    let round3 = form_of(round3());
    assert_eq!((round3.bands(false), round3.bands(true)), (37, 38));
}

/// Part C 8: a damaged file or table and keys of the other form are refused.
#[test]
fn faults_are_refused() {
    assert!(Table::read(TABLE).is_ok());
    let hurt = TABLE.replacen("\"share\": 0.01003", "\"share\": 0.01004", 1);
    assert_ne!(hurt, TABLE);
    assert!(Table::read(&hurt).unwrap_err().contains("checksum"));
    type Fault = fn(&mut Data);
    let bad: [(&str, Fault); 12] = [
        ("shares", |d| d.terms[0].emission.as_mut().unwrap()[4] = 0.9),
        ("shares", |d| {
            d.terms[0].emission.as_mut().unwrap().pop();
        }),
        ("class of term 0", |d| {
            d.terms[0].class.as_mut().unwrap().table_self = 999
        }),
        ("class of term 0", |d| {
            d.terms[0].class.as_mut().unwrap().ln_self.pop();
        }),
        ("class of term 0", |d| d.classes = None),
        ("reference of the vapour", |d| {
            d.classes.as_mut().unwrap().p_0 = 0.0
        }),
        ("size", |d| {
            d.tables[3].pop();
        }),
        ("values", |d| d.tables[3][2][1] = f64::NAN),
        ("rise", |d| d.t[1] = 0.0),
        ("order", |d| d.terms.swap(0, 5)),
        ("term", |d| d.terms[3].co2 = Some(Strength::Table(999))),
        ("limits", |d| d.limits[0].all.clear()),
    ];
    for (what, f) in bad {
        let mut d = data();
        f(&mut d);
        let e = Table::new(d).unwrap_err();
        assert!(e.contains(what), "{what}: {e}");
    }
    let read = |s: &str| crate::physics::semigray(&s.parse().unwrap(), 400.0);
    let few = "lw_form = \"few_band\"\n";
    for k in [
        "lw_rest = [0.5, 24.0, 518.0, 0.0]",
        "lw_n = 0.4",
        "lw_co2_strat = [10.0, 50.0, 0.0]",
        "lw_ozone_tau = 0.1",
        "ch4_ppm = -1.0",
    ] {
        assert!(read(&format!("{few}{k}")).is_err(), "{k}");
    }
    assert!(read("ch4_ppm = 1.9").is_err());
    assert!(read("lw_form = \"semi_gray\"").is_err());
    assert!(read("lw_form = \"semigray\"")
        .unwrap()
        .lw_few_band
        .is_none());
    assert!(read("").unwrap().lw_few_band.is_none());
    let sg = read(&format!("{few}ch4_ppm = 1.9\nn2o_ppm = 0.33")).unwrap();
    let fb = sg.lw_few_band.unwrap();
    assert_eq!((fb.ch4_ppm, fb.n2o_ppm), (1.9, 0.33));
}

/// The trace gases are keys of the radiation. The composition does not know them, so an amount
/// cannot be given twice; if CH4 or N2O ever joins `atmosphere::GASES`, that has to be refused
/// where the scheme is built.
#[test]
fn trace_gases_are_not_in_the_composition() {
    for g in ["CH4", "N2O"] {
        assert!(gas(g).is_none(), "{g}: refuse a double entry now");
        let x = [("N2".to_string(), 0.999998), (g.to_string(), 2e-6)];
        assert!(crate::atmosphere::mixture(&x.into_iter().collect()).is_err());
    }
}

/// The stated range is data: limits of the settings and of the state, single and combined.
#[test]
fn limits_warn() {
    let mut d = data();
    let hot = r#"{"text": "hot, much CO2", "all": [
        {"quantity": "co2_column", "is": "above", "value": 100.0},
        {"quantity": "temperature", "is": "above", "value": 300.0}]}"#;
    d.limits.push(serde_json::from_str(hot).unwrap());
    let form = form_of(d);
    assert!(form.start_notes(1e5, 400.0).is_empty());
    let n = form.start_notes(5e5, 1e4);
    assert_eq!(n.len(), 2, "{n:?}");
    assert!(n[0].contains("surface pressure above 3 bar") && n[0].contains("untested"));
    assert!(n[1].contains("CO2 above 3200 ppm"));
    let planet = Planet::earth();
    let texts = |c: &Col, co2: f64| -> Vec<String> {
        let ctx = c.geo.ctx(&planet, None, 1.0);
        (form.broken_in_run(&ctx, &state(&c.t, &c.q), co2).iter())
            .map(|&i| form.table.data.limits[i].text.clone())
            .collect()
    };
    let mut c = cols().remove(1);
    assert!(texts(&c, 4e4).is_empty());
    c.t[25] = 310.0;
    assert!(texts(&c, 400.0).is_empty(), "hot, but little CO2");
    assert_eq!(texts(&c, 4e4), ["hot, much CO2"]);
    c.t[0] = 140.0;
    assert_eq!(texts(&c, 400.0), ["a layer colder than 150 K"]);
    // once only
    let ctx = c.geo.ctx(&planet, None, 1.0);
    form.watch(&ctx, &state(&c.t, &c.q), 400.0);
    assert!(texts(&c, 400.0).is_empty());
}

/// The start warnings reach every kind of model that uses the form, and only those.
#[test]
fn start_notes_of_a_single_column() {
    let src = include_str!("../../../../../cases/scm/ocean_diurnal.toml")
        .replace("CO2 = 0.0004", "CO2 = 0.0005")
        .replace("surface_pressure = 100000.0", "surface_pressure = 500000.0")
        .replace("latitude_dependence = true", "");
    let few = src.replace("\"gray\"", "\"semigray\"\nlw_form = \"few_band\"");
    assert_ne!(few, src);
    let notes = |s: &str| {
        crate::config::Config::parse(s)
            .unwrap()
            .tested_range_notes()
    };
    let n = notes(&few);
    assert!(n.len() == 1 && n[0].contains("above 3 bar"), "{n:?}");
    assert!(notes(&few.replace("few_band", "semigray")).is_empty());
}

/// Part D, printed for both forms; judged for the copy only where the form is not in question.
/// SPEC.md §9.4.1 tests 4 and 5 (RRTMG: 251.1 W m⁻², slope 1.93).
/// `cargo test --release few_band_report -- --ignored --nocapture`
#[test]
#[ignore = "prints numbers"]
fn few_band_report() {
    let mut traces = scheme(form_of(data()), 400.0);
    let fb = traces.lw_few_band.as_mut().unwrap();
    (fb.ch4_ppm, fb.n2o_ppm) = (1.9, 0.33);
    for (name, sg) in [
        ("semigray", SemiGray::default()),
        ("few_band", scheme(form_of(data()), 400.0)),
        ("few_band, CH4 1.9, N2O 0.33 ppm", traces),
    ] {
        let olr = |ts: f64, co2_ppm: f64| {
            let geo = Geometry::l26();
            let (t, q) = moist_adiabat(&geo, ts, 0.75);
            let c = Col { geo, t, q, ts };
            solve(
                &SemiGray {
                    co2_ppm,
                    ..sg.clone()
                },
                &c,
            )
            .lw_up[0]
        };
        println!(
            "{name}: OLR(288 K) {:.2} (251.1 ± 8); slope 265-300 K {:.3} (1.7-2.5); 400 → 800 ppm \
             {:.2} (2.5-5)",
            olr(288.0, 400.0),
            (olr(300.0, 400.0) - olr(265.0, 400.0)) / 35.0,
            olr(288.0, 400.0) - olr(288.0, 800.0)
        );
    }
    // the aerosol term of an Earth-like column (MACv2: 0.02 in the window)
    let geo = Geometry::l26();
    let (t, q) = moist_adiabat(&geo, 288.0, 0.75);
    let c = Col {
        geo,
        t,
        q,
        ts: 288.0,
    };
    for (name, base) in [
        ("semigray", SemiGray::default()),
        ("few_band", scheme(form_of(data()), 400.0)),
    ] {
        let a = solve(&base, &c);
        let b = solve(
            &SemiGray {
                aerosol_lw_tau: 0.02,
                ..base
            },
            &c,
        );
        println!(
            "{name}: aerosol 0.02 changes OLR by {:+.3}, down at the ground by {:+.3} W m-2",
            b.lw_up[0] - a.lw_up[0],
            b.lw_down.last().unwrap() - a.lw_down.last().unwrap()
        );
    }
}
