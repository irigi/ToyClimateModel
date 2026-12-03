//! Single-column tests of the physical thickness of low stratiform cloud (`low_thickness`,
//! see [`DiagnosticClouds::cap_low_water`]).

use super::*;
use crate::physics::column::testing::Geometry;
use crate::physics::radiation::offline::{evaluate, Column};
use crate::primitive::vertical::L26_HALF;
use crate::surface::{Tile, TileKind};

/// Temperature of the test atmosphere at pressure p \[Pa\]: 295 K at the surface, a
/// dry-adiabat-like decrease, 200 K floor.
fn temp(p: f64) -> f64 {
    (295.0 * (p / 1.0e5).powf(0.19)).max(200.0)
}

/// L26 with the 744–831 hPa layer (full level σ 0.787) split at its σ midpoint.
fn l27_half() -> Vec<f64> {
    let k = 21; // half levels 21, 22 = σ 0.7444, 0.8310
    let mut h = L26_HALF.to_vec();
    h.insert(k + 1, 0.5 * (L26_HALF[k] + L26_HALF[k + 1]));
    h
}

fn scheme(h: f64) -> DiagnosticClouds {
    DiagnosticClouds {
        water_max: 1.5e-4,
        low_thickness: h,
        ..DiagnosticClouds::p4_reference(Condensable::water())
    }
}

/// Run the cloud scheme on a column of `geo` with RH 1 where `cloudy(p)` holds and 0.3
/// elsewhere, optional convective precipitation \[kg m⁻² s⁻¹\] down from level `conv_top`.
/// Checks that T and q are left alone. Returns (memory, grid-mean path, T, q).
fn run(
    s: &DiagnosticClouds,
    geo: &Geometry,
    cloudy: &dyn Fn(f64) -> bool,
    conv: Option<(f64, usize)>,
) -> (Vec<f64>, f64, Vec<f64>, Vec<f64>) {
    let l = geo.p.len();
    let planet = crate::planet::Planet::earth();
    let ctx = geo.ctx(&planet, None, 1200.0);
    let mut st = ColumnState::new(l, 1);
    st.begin(1200.0);
    for k in 0..l {
        st.t[k] = temp(geo.p[k]);
        let rh = if cloudy(geo.p[k]) { 1.0 } else { 0.3 };
        st.q[k] = rh * s.cond.qsat(&planet, st.t[k], geo.p[k]);
    }
    if let Some((pr, top)) = conv {
        st.conv_precip = pr;
        st.conv_top = top;
    } else {
        st.conv_top = l;
    }
    let (t0, q0) = (st.t.clone(), st.q.clone());
    let mut sfc = SurfaceExchange::default();
    let mut diag = vec![0.0; s.diagnostics().len()];
    s.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(l));
    assert_eq!(st.t, t0);
    assert_eq!(st.q, q0);
    assert!(st.dt.iter().chain(&st.dq).all(|&x| x == 0.0));
    (sfc.cloud, diag[0], st.t, st.q)
}

/// Condensed water path of the layers with p in (lo, hi] \[kg m⁻²\] (in-cloud, cover-weighted).
fn low_path(m: &[f64], geo: &Geometry, lo: f64, hi: f64) -> f64 {
    let l = geo.p.len();
    (0..l)
        .filter(|&k| geo.p[k] > lo && geo.p[k] <= hi)
        .map(|k| m[k] * (m[l + k] + m[2 * l + k]))
        .sum()
}

/// Cloud radiative effect (SW, LW) \[W m⁻²\] of the memory `m` on the column of `geo`.
fn cre(m: &[f64], geo: &Geometry, t: &[f64], q: &[f64]) -> (f64, f64) {
    let col = |cloud| Column {
        p_half: geo.ph.clone(),
        t: t.to_vec(),
        q: q.to_vec(),
        ts: 295.0,
        albedo: [0.06, 0.06],
        s0: 400.0,
        mu0: 0.6,
        t_eff: 5772.0,
        co2_ppm: 400.0,
        gravity: None,
        cloud,
        mu_min: Some(0.05),
    };
    let r = evaluate(&toml::Table::new(), &[col(None), col(Some(m.to_vec()))]).unwrap();
    (r[0].sw_up_top - r[1].sw_up_top, r[0].olr - r[1].olr)
}

/// Off (0) is the scheme without the option, value for value; on, only the low stratiform
/// deck is thinned, to H/D of its water, and mid/high cloud and the cover are unchanged.
#[test]
fn thickness_caps_only_low_stratiform_decks() {
    let geo = Geometry::l26();
    // a low deck 744–903 hPa (levels σ 0.787, 0.867) and a mid cloud at 500–600 hPa
    let cloudy = |p: f64| (74_500.0..90_000.0).contains(&p) || (50_000.0..60_000.0).contains(&p);
    let (m0, path0, ..) = run(
        &DiagnosticClouds {
            low_thickness: 0.0,
            ..scheme(0.0)
        },
        &geo,
        &cloudy,
        None,
    );
    let (mref, pathref, ..) = run(
        &DiagnosticClouds {
            water_max: 1.5e-4,
            ..DiagnosticClouds::p4_reference(Condensable::water())
        },
        &geo,
        &cloudy,
        None,
    );
    assert_eq!(m0, mref);
    assert_eq!(path0, pathref);
    let (m1, path1, t, _) = run(&scheme(320.0), &geo, &cloudy, None);
    let l = geo.p.len();
    assert_eq!(m1[..l], m0[..l], "cover unchanged");
    let r_g = 287.04 / 9.80616;
    let deck: Vec<usize> = (0..l)
        .filter(|&k| m0[k] > 0.0 && geo.p[k] > 68_000.0)
        .collect();
    assert_eq!(deck.len(), 2, "{deck:?}");
    let depth: f64 = deck
        .iter()
        .map(|&k| r_g * t[k] * (geo.ph[k + 1] / geo.ph[k]).ln())
        .sum();
    assert!(depth > 1000.0, "{depth}");
    let f = 320.0 / depth;
    for k in 0..l {
        let (w0, w1) = (m0[l + k] + m0[2 * l + k], m1[l + k] + m1[2 * l + k]);
        if deck.contains(&k) {
            assert!((w1 - f * w0).abs() < 1e-12, "k {k}: {w1} vs {}", f * w0);
        } else {
            assert_eq!(w1, w0, "k {k}");
        }
    }
    let low0 = low_path(&m0, &geo, 68_000.0, 1e6);
    let low1 = low_path(&m1, &geo, 68_000.0, 1e6);
    assert!((low1 - f * low0).abs() < 1e-12);
    assert!((path0 - path1 - (low0 - low1)).abs() < 1e-12);
    // a thick enough H changes nothing
    let (m2, ..) = run(&scheme(depth * 1.01), &geo, &cloudy, None);
    assert_eq!(m2, m0);
}

/// With convective cloud in the deck, only the stratiform share of the cover is thinned.
#[test]
fn thickness_keeps_convective_water() {
    let geo = Geometry::l26();
    let cloudy = |p: f64| (74_500.0..90_000.0).contains(&p);
    // 10 mm/day of convective rain from σ 0.5 down
    let top = (0..26).find(|&k| geo.sigma[k] > 0.5).unwrap();
    let conv = Some((10.0 / 86400.0, top));
    let (m0, ..) = run(&scheme(0.0), &geo, &cloudy, conv);
    let (m1, _, t, _) = run(&scheme(320.0), &geo, &cloudy, conv);
    let l = geo.p.len();
    let s = scheme(0.0);
    let cv = s.convective(10.0 / 86400.0);
    assert!(cv > 0.2);
    let r_g = 287.04 / 9.80616;
    let deck: Vec<usize> = (0..l)
        .filter(|&k| geo.p[k] > 68_000.0 && cloudy(geo.p[k]))
        .collect();
    let depth: f64 = deck
        .iter()
        .map(|&k| r_g * t[k] * (geo.ph[k + 1] / geo.ph[k]).ln())
        .sum();
    let f = 320.0 / depth;
    for k in 0..l {
        let (w0, w1) = (m0[l + k] + m0[2 * l + k], m1[l + k] + m1[2 * l + k]);
        if deck.contains(&k) {
            // stratiform fraction 1 (RH 1): the share c_s (1 − c_v) / c = 1 − c_v
            let share = 1.0 - cv;
            let want = w0 * (1.0 - (1.0 - f) * share);
            assert!((w1 - want).abs() < 1e-12, "k {k}: {w1} vs {want}");
            assert!(w1 > f * w0);
        } else {
            assert_eq!(w1, w0, "k {k}");
        }
    }
}

/// The defect: splitting the 744–831 hPa layer in two (L26 → L27). Cases: (a) a stratus
/// filling both halves, (b) one filling the lower half only (what L32 did at 787 hPa,
/// 2026-11-27); at L26 both are the whole layer. Overcast (RH 1, cover 1), r at the cap.
///
/// Stated tolerances, with the thickness on (320 m): the low water path within 3 %; the SW
/// cloud effect within 3 %; the LW cloud effect within 3 W m⁻². The LW tolerance is not set
/// by the water rule: with identical water (case a, thickness off) the LW effect already
/// differs by 2.9 W m⁻², because the radiation treats each layer as isothermal and an opaque
/// deck emits from its top, which the split moves up by half a layer. So the test also
/// requires that the thickness adds nothing to that: the capped LW difference within
/// 0.5 W m⁻² of the uncapped one, case by case. Without the thickness, case (b) halves the
/// water and the SW effect changes by about 20 %.
#[test]
fn thickness_makes_low_water_independent_of_layer_splitting() {
    let (g26, g27) = (Geometry::l26(), Geometry::new(&l27_half(), 1.0e5));
    let mid = 0.5 * (L26_HALF[21] + L26_HALF[22]) * 1.0e5;
    let whole = |p: f64| (L26_HALF[21] * 1e5..L26_HALF[22] * 1e5).contains(&p);
    let lower = |p: f64| (mid..L26_HALF[22] * 1e5).contains(&p);
    let cases: [(&str, &dyn Fn(f64) -> bool); 2] = [("a", &whole), ("b", &lower)];
    // [h][case] → (water ratio L27/L26, ΔSW, ΔLW, SW at L26)
    let mut res = vec![];
    for h in [320.0, 0.0] {
        let s = scheme(h);
        let (m26, _, t26, q26) = run(&s, &g26, &whole, None);
        let w26 = low_path(&m26, &g26, 68_000.0, 1e6);
        let cre26 = cre(&m26, &g26, &t26, &q26);
        assert!(
            w26 > 0.0 && cre26.0 < -50.0 && cre26.1 > 10.0,
            "{w26} {cre26:?}"
        );
        let mut row = vec![];
        for (_, cloudy) in cases {
            let (m27, _, t27, q27) = run(&s, &g27, cloudy, None);
            let w27 = low_path(&m27, &g27, 68_000.0, 1e6);
            let cre27 = cre(&m27, &g27, &t27, &q27);
            row.push((w27 / w26, cre27.0 - cre26.0, cre27.1 - cre26.1, cre26.0));
        }
        res.push(row);
    }
    for (i, (case, _)) in cases.iter().enumerate() {
        let (wr, dsw, dlw, sw) = res[0][i];
        let (_, _, dlw_off, _) = res[1][i];
        assert!((wr - 1.0).abs() < 0.03, "case {case}: water ratio {wr}");
        assert!(
            dsw.abs() < 0.03 * sw.abs(),
            "case {case}: ΔSW {dsw} of {sw}"
        );
        assert!(dlw.abs() < 3.0, "case {case}: ΔLW {dlw}");
        assert!(
            (dlw - dlw_off).abs() < 0.5,
            "case {case}: ΔLW {dlw} vs {dlw_off} off"
        );
    }
    // without the thickness the split matters: case (b) carries half the water
    let (wr, dsw, _, sw) = res[1][1];
    assert!((wr - 0.5).abs() < 0.05, "{wr}");
    assert!(dsw.abs() > 0.1 * sw.abs(), "{dsw} of {sw}");
}

/// The stability stratus ("slingo_lts") is a low stratiform deck like any other: thinned to
/// H over its layer, the cover kept.
#[test]
fn thickness_applies_to_the_stability_stratus() {
    let geo = Geometry::l26();
    let planet = crate::planet::Planet::earth();
    let s0 = DiagnosticClouds {
        low_cloud: LowCloud::SlingoLts,
        ..scheme(0.0)
    };
    let s1 = DiagnosticClouds {
        low_thickness: 320.0,
        ..s0.clone()
    };
    let w = vec![0.05; 26]; // subsidence: no RH low cloud below σ 0.8
    let mut ctx = geo.ctx(&planet, None, 1200.0);
    ctx.omega = &w;
    let mut out = vec![];
    for s in [&s0, &s1] {
        let mut st = ColumnState::new(26, 1);
        st.begin(1200.0);
        for k in 0..26 {
            // well mixed at 292 K below σ 0.867, a 16 K jump, mildly stable above
            let theta = if k >= 22 {
                292.0
            } else {
                308.0 + 0.04 * (geo.p[21] - geo.p[k]) / 100.0
            };
            st.t[k] = theta * (geo.p[k] / 1.0e5).powf(planet.kappa());
            let rh = if k >= 22 { 0.95 } else { 0.3 };
            st.q[k] = rh * s.cond.qsat(&planet, st.t[k], geo.p[k]);
        }
        st.conv_top = 26;
        let mut sfc = SurfaceExchange {
            tiles: vec![Tile::new(TileKind::Ocean, 1.0, 290.0, f64::INFINITY, 0.07)],
            ..Default::default()
        };
        let mut diag = vec![0.0; s.diagnostics().len()];
        s.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(26));
        out.push((sfc.cloud, st.t.clone()));
    }
    let ((m0, t), (m1, _)) = (&out[0], &out[1]);
    assert_eq!(m0[..26], m1[..26]);
    let k = 22; // the stratus sits in the lower level of the most stable pair (0.787, 0.867)
    assert!(m0[k] > 0.3, "{}", m0[k]);
    let dz = 287.04 / 9.80616 * t[k] * (geo.ph[k + 1] / geo.ph[k]).ln();
    let f = 320.0 / dz;
    let (w0, w1) = (m0[26 + k] + m0[52 + k], m1[26 + k] + m1[52 + k]);
    assert!((w1 - f * w0).abs() < 1e-12, "{w1} {}", f * w0);
}

/// Config: keys parsed, defaults, bad values and combinations rejected.
#[test]
fn thickness_config_keys() {
    let env = crate::physics::RadiationEnv {
        t_eff: 5772.0,
        ..Default::default()
    };
    let cond = Condensable::water();
    let parse = |s: &str| {
        let t: toml::Table = toml::from_str(s).unwrap();
        config::diagnostic_clouds(&t, Some(&cond), &env).map(|x| x.0)
    };
    // 320 m by default since the P5 freeze (owner decision of 2026-12-02); off for the anvil
    let d = parse("").unwrap();
    assert_eq!(d.low_thickness, 320.0);
    assert_eq!(d.low_thickness_pressure, 68000.0);
    assert_eq!(parse("convective = \"anvil\"").unwrap().low_thickness, 0.0);
    let c = parse("low_thickness = 320").unwrap();
    assert_eq!(c.low_thickness, 320.0);
    assert!(parse("low_thickness = -1.0").is_err());
    assert!(parse("low_thickness = 0\nlow_thickness_pressure = 70000.0").is_err());
    assert!(parse("low_thickness = 320.0\nlow_thickness_pressure = 0.0").is_err());
    assert!(parse("low_thickness = 320.0\nconvective = \"anvil\"").is_err());
}
