//! Single-column tests of the P5 first items (owner decision of 2026-12-01): θ at 700 hPa
//! for the stability stratus and the exemption of deep decks from the low-cloud thickness
//! cap.

use super::*;
use crate::physics::column::testing::Geometry;
use crate::primitive::vertical::L26_HALF;
use crate::surface::{Tile, TileKind};

/// The v4 / run (b) level set: L26 with the six layers below σ 0.649 halved.
const L32_HALF: [f64; 33] = [
    0.0, 0.0048952, 0.0098824, 0.018052, 0.0298372, 0.0446233, 0.0616059, 0.0785124, 0.0923658,
    0.1086636, 0.1278371, 0.1503937, 0.1769304, 0.2081494, 0.2448771, 0.2880852, 0.3389173,
    0.3987186, 0.4690718, 0.5518387, 0.6492097, 0.6967963, 0.7443829, 0.7877021, 0.8310212,
    0.8671608, 0.9033003, 0.9296489, 0.9559975, 0.9705548, 0.9851122, 0.9925561, 1.0,
];

const SST: f64 = 290.0;

/// T linear in ln p: 290 K at 1000 hPa, −45 K per e-folding of pressure.
fn t_lnp(p: f64) -> f64 {
    290.0 + 45.0 * (p / 1.0e5).ln()
}

/// θ(700 hPa) − θ_s of the `t_lnp` column over an SST of `SST` at p_s = 1000 hPa, φ_s = 0.
fn lts_exact() -> f64 {
    let kappa = crate::planet::Planet::earth().kappa();
    t_lnp(7.0e4) * (1.0e5_f64 / 7.0e4).powf(kappa) - SST
}

/// The `lts` diagnostic of "slingo_lts" on the `t_lnp` column (RH 0.9) of the level set `half`.
fn lts_on(half: &[f64]) -> f64 {
    let geo = Geometry::new(half, 1.0e5);
    let l = geo.p.len();
    let planet = crate::planet::Planet::earth();
    let s = DiagnosticClouds {
        low_cloud: LowCloud::SlingoLts,
        ..DiagnosticClouds::p4_reference(Condensable::water())
    };
    let w = vec![0.0; l];
    let mut ctx = geo.ctx(&planet, None, 1200.0);
    ctx.omega = &w;
    let mut st = ColumnState::new(l, 1);
    st.begin(1200.0);
    st.conv_top = l;
    for k in 0..l {
        st.t[k] = t_lnp(geo.p[k]);
        st.q[k] = 0.9 * s.cond.qsat(&planet, st.t[k], geo.p[k]);
    }
    let (t0, q0) = (st.t.clone(), st.q.clone());
    let mut sfc = SurfaceExchange {
        tiles: vec![Tile::new(TileKind::Ocean, 1.0, SST, f64::INFINITY, 0.07)],
        ..Default::default()
    };
    let mut diag = vec![0.0; s.diagnostics().len()];
    s.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(l));
    assert_eq!(st.t, t0);
    assert_eq!(st.q, q0);
    diag[2]
}

/// With T linear in ln p the interpolated stability is exact and the same on L26 and L32.
#[test]
fn lts_at_700_hpa_is_independent_of_the_levels() {
    let exact = lts_exact();
    let a = lts_on(&L26_HALF);
    let b = lts_on(&L32_HALF);
    assert!((a - exact).abs() < 1e-9, "L26 {a} exact {exact}");
    assert!((b - exact).abs() < 1e-9, "L32 {b} exact {exact}");
}

/// No stratus (and no LTS) when 700 hPa is above the model top or below the lowest level.
#[test]
fn lts_at_700_hpa_needs_the_level_inside_the_column() {
    let geo = Geometry::new(&L26_HALF, 6.0e4); // p_s 600 hPa: 700 hPa below the surface
    let planet = crate::planet::Planet::earth();
    let s = DiagnosticClouds {
        low_cloud: LowCloud::SlingoLts,
        ..DiagnosticClouds::p4_reference(Condensable::water())
    };
    let ctx = geo.ctx(&planet, None, 1200.0);
    let t: Vec<f64> = geo.p.iter().map(|&p| t_lnp(p)).collect();
    let q: Vec<f64> = (0..26)
        .map(|k| 0.9 * s.cond.qsat(&planet, t[k], geo.p[k]))
        .collect();
    let tiles = [Tile::new(TileKind::Ocean, 1.0, SST, f64::INFINITY, 0.07)];
    assert!(s.lts_stratus(&ctx, &t, &q, &tiles).is_none());
}

/// Run the cloud scheme with RH 1 where `cloudy(p)` holds and 0.3 elsewhere (L26,
/// 1000 hPa); returns the condensed water path of the layers below 680 hPa.
fn low_water(s: &DiagnosticClouds, cloudy: &dyn Fn(f64) -> bool) -> f64 {
    let geo = Geometry::l26();
    let l = geo.p.len();
    let planet = crate::planet::Planet::earth();
    let ctx = geo.ctx(&planet, None, 1200.0);
    let mut st = ColumnState::new(l, 1);
    st.begin(1200.0);
    st.conv_top = l;
    for k in 0..l {
        st.t[k] = (295.0 * (geo.p[k] / 1.0e5).powf(0.19)).max(200.0);
        let rh = if cloudy(geo.p[k]) { 1.0 } else { 0.3 };
        st.q[k] = rh * s.cond.qsat(&planet, st.t[k], geo.p[k]);
    }
    let mut sfc = SurfaceExchange::default();
    let mut diag = vec![0.0; s.diagnostics().len()];
    s.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(l));
    let m = &sfc.cloud;
    (0..l)
        .filter(|&k| geo.p[k] > 68000.0)
        .map(|k| m[k] * (m[l + k] + m[2 * l + k]))
        .sum()
}

fn thick(h: f64) -> DiagnosticClouds {
    DiagnosticClouds {
        water_max: 1.5e-4,
        low_thickness: h,
        ..DiagnosticClouds::p4_reference(Condensable::water())
    }
}

/// A deck that continues above 680 hPa keeps its water; a deck that ends below 680 hPa is
/// capped.
#[test]
fn deep_decks_are_exempt_from_the_thickness_cap() {
    let deep = |p: f64| p > 45000.0;
    let shallow = |p: f64| p > 72000.0;
    let off = thick(0.0);
    let exempt = thick(320.0);
    let w0 = low_water(&off, &deep);
    assert!(w0 > 0.0);
    assert_eq!(low_water(&exempt, &deep), w0);
    let s0 = low_water(&off, &shallow);
    let se = low_water(&exempt, &shallow);
    assert!(se < 0.5 * s0, "capped {se} uncapped {s0}");
}

#[test]
fn p5_config_keys() {
    let env = crate::physics::RadiationEnv {
        spectrum: crate::physics::radiation::spectrum::Spectrum::Blackbody(5772.0),
        ..Default::default()
    };
    let cond = Condensable::water();
    let parse = |s: &str| {
        let t: toml::Table = toml::from_str(s).unwrap();
        config::diagnostic_clouds(&t, Some(&cond), &env).map(|x| x.0)
    };
    // the options removed on 2026-12-07 are unknown keys now
    assert!(parse("").is_ok());
    for k in [
        "lts_level = \"sigma07\"",
        "low_thickness_deep = \"cap\"",
        "low_gate = false",
        "low_rh = \"slingo\"",
        "convective = \"anvil\"",
        "inv_slope = 6.67",
    ] {
        assert!(parse(k).is_err(), "{k}");
    }
    assert!(parse("low_cloud = \"slingo\"").is_err());
}
