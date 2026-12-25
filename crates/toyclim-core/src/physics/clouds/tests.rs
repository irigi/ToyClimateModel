//! Single-column tests of the diagnostic clouds.

use super::*;
use crate::physics::column::testing::Geometry;
use crate::physics::radiation::solver::cloud_cover;

fn scheme() -> DiagnosticClouds {
    DiagnosticClouds::p4_reference(Condensable::water())
}

#[test]
fn fraction_limits_and_profile() {
    assert_eq!(DiagnosticClouds::stratiform(0.5, 0.8), 0.0);
    assert_eq!(DiagnosticClouds::stratiform(1.01, 0.8), 1.0);
    let c = DiagnosticClouds::stratiform(0.95, 0.8);
    assert!((c - (1.0 - 0.25f64.sqrt())).abs() < 1e-12);
    let s = scheme();
    assert!((s.rh_crit(1.0) - 0.95).abs() < 1e-12);
    assert!((s.rh_crit(0.4) - 0.9).abs() < 1e-6);
    assert_eq!(s.convective(0.0), 0.0);
    let ten = 10.0 / 86400.0;
    assert!((s.convective(ten) - 0.125 * 11f64.ln()).abs() < 1e-12);
    assert_eq!(s.convective(1.0), 0.8);
    // freeze-dry: factor q / 3 g/kg between 0.15 and 1, at p ≥ 750 hPa only; off with q_fd = 0
    let off = DiagnosticClouds {
        freeze_dry_q: 0.0,
        ..scheme()
    };
    assert_eq!(off.freeze_dry(1e-4, 95000.0, 1.0), 1.0);
    let f = scheme();
    assert!((f.freeze_dry(1.5e-3, 90000.0, 1.0) - 0.5).abs() < 1e-12);
    assert_eq!(f.freeze_dry(1e-4, 90000.0, 1.0), 0.15);
    assert_eq!(f.freeze_dry(5e-3, 90000.0, 1.0), 1.0);
    assert_eq!(f.freeze_dry(1e-4, 50000.0, 1.0), 1.0);
}

/// Freeze-dry in a cold, dry saturated column: low cloud reduced, still no tendencies,
/// fractions in [0, 1]; a warm moist column is unchanged.
#[test]
fn freeze_dry_column() {
    let geo = Geometry::l26();
    let planet = crate::planet::Planet::earth();
    let ctx = geo.ctx(&planet, None, 1200.0);
    let run = |s: &DiagnosticClouds, t_sfc: f64| {
        let mut st = ColumnState::new(26, 1);
        st.begin(1200.0);
        for k in 0..26 {
            st.t[k] = t_sfc - 50.0 * (1.0 - ctx.sigma[k]);
            st.q[k] = 0.97 * s.cond.qsat(ctx.planet, st.t[k], ctx.p[k]);
        }
        let q0 = st.q.clone();
        let mut sfc = SurfaceExchange::default();
        s.apply(&ctx, &mut st, &mut sfc, &mut [0.0], &mut Workspace::new(26));
        assert_eq!(st.q, q0);
        assert!(st.dt.iter().chain(&st.dq).all(|&x| x == 0.0));
        assert!(sfc.cloud[..26].iter().all(|&c| (0.0..=1.0).contains(&c)));
        sfc.cloud
    };
    let off = DiagnosticClouds {
        freeze_dry_q: 0.0,
        ..scheme()
    };
    let on = scheme();
    let (a, b) = (run(&off, 245.0), run(&on, 245.0));
    assert!(b[25] < 0.5 * a[25] && b[25] > 0.0, "{} {}", a[25], b[25]);
    assert_eq!(a[5], b[5]); // aloft unchanged
    assert_eq!(run(&off, 300.0), run(&on, 300.0));
}

/// CRE split: same fraction and water blocks as without it, a fourth block with the
/// stratiform-only fraction (≤ the total), and the convective fraction and in-cloud path.
#[test]
fn cre_split_memory() {
    let geo = Geometry::l26();
    let planet = crate::planet::Planet::earth();
    let ctx = geo.ctx(&planet, None, 1200.0);
    let run = |s: &DiagnosticClouds| {
        let mut st = ColumnState::new(26, 1);
        st.begin(1200.0);
        for k in 0..26 {
            st.t[k] = 295.0 - 70.0 * (1.0 - ctx.sigma[k]);
            st.q[k] = 0.93 * s.cond.qsat(ctx.planet, st.t[k], ctx.p[k]);
        }
        st.conv_precip = 20.0 / 86400.0;
        st.conv_top = 8;
        let mut sfc = SurfaceExchange::default();
        let mut diag = [0.0; 3];
        s.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(26));
        assert!(st.dt.iter().chain(&st.dq).all(|&x| x == 0.0));
        (sfc.cloud, diag)
    };
    let (a, da) = run(&scheme());
    let on = DiagnosticClouds {
        cre_split: true,
        ..scheme()
    };
    let (b, db) = run(&on);
    assert_eq!(a.len(), 78);
    assert_eq!(b.len(), 104);
    assert_eq!(&a[..], &b[..78]);
    assert_eq!(da[0], db[0]);
    let cc = on.convective(20.0 / 86400.0);
    assert!((db[1] - cc).abs() < 1e-12);
    assert!(db[2] > 0.0);
    for k in 0..26 {
        assert!(b[78 + k] <= b[k] + 1e-15);
        if (8..25).contains(&k) && b[k] > 0.0 {
            let expect = 1.0 - (1.0 - b[78 + k]) * (1.0 - cc);
            assert!((b[k] - expect).abs() < 1e-12, "{k}");
        }
    }
    // without convection the stratiform-only block equals the total
    let mut st = ColumnState::new(26, 1);
    st.begin(1200.0);
    for k in 0..26 {
        st.t[k] = 295.0 - 70.0 * (1.0 - ctx.sigma[k]);
        st.q[k] = 0.93 * on.cond.qsat(ctx.planet, st.t[k], ctx.p[k]);
    }
    let mut sfc = SurfaceExchange::default();
    let mut d = [0.0; 3];
    on.apply(&ctx, &mut st, &mut sfc, &mut d, &mut Workspace::new(26));
    assert_eq!(&sfc.cloud[..26], &sfc.cloud[78..104]);
    assert_eq!(d[1], 0.0);
}

/// CRE split without low stratiform cloud (`cre_split_low_sigma`): the first three
/// blocks and the diagnostics are unchanged; the fourth block equals the total above σ_low
/// and the convective fraction alone at and below it (zero where there is no convection).
#[test]
fn cre_split_low_memory() {
    let geo = Geometry::l26();
    let planet = crate::planet::Planet::earth();
    let ctx = geo.ctx(&planet, None, 1200.0);
    let run = |s: &DiagnosticClouds, conv: bool| {
        let mut st = ColumnState::new(26, 1);
        st.begin(1200.0);
        for k in 0..26 {
            st.t[k] = 295.0 - 70.0 * (1.0 - ctx.sigma[k]);
            st.q[k] = 0.97 * s.cond.qsat(ctx.planet, st.t[k], ctx.p[k]);
        }
        if conv {
            st.conv_precip = 20.0 / 86400.0;
            st.conv_top = 8;
        }
        let mut sfc = SurfaceExchange::default();
        let mut diag = [0.0; 3];
        s.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(26));
        assert!(st.dt.iter().chain(&st.dq).all(|&x| x == 0.0));
        (sfc.cloud, diag)
    };
    {
        let conv = DiagnosticClouds {
            cre_split: true,
            ..scheme()
        };
        let low = DiagnosticClouds {
            cre_split_low_sigma: 0.7,
            ..conv.clone()
        };
        for with_conv in [false, true] {
            let (a, da) = run(&conv, with_conv);
            let (b, db) = run(&low, with_conv);
            assert_eq!(&a[..78], &b[..78]);
            assert_eq!(da, db);
            let mut dropped = false;
            for k in 0..26 {
                let (c, cs, x) = (b[k], a[78 + k], b[78 + k]);
                if ctx.sigma[k] < 0.7 {
                    assert_eq!(x, c, "{k}");
                } else {
                    // the convective cover of the layer: c = 1 − (1 − cs)(1 − cv)
                    let cv = if cs < 1.0 {
                        1.0 - (1.0 - c) / (1.0 - cs)
                    } else {
                        x
                    };
                    assert!((x - cv).abs() < 1e-12, "{k}: {x} {cv}");
                    assert!(x <= c + 1e-15);
                    if !with_conv {
                        assert_eq!(x, 0.0);
                    }
                    dropped |= cs > 0.0;
                }
            }
            assert!(dropped, "the test column must have low stratiform cloud");
        }
    }
}

/// The scheme leaves T and q alone, stores fractions in [0, 1] and positive paths, and
/// a saturated layer is overcast.
#[test]
fn column_memory_and_no_tendencies() {
    let geo = Geometry::l26();
    let planet = crate::planet::Planet::earth();
    let ctx = geo.ctx(&planet, None, 1200.0);
    let s = scheme();
    let mut st = ColumnState::new(26, 1);
    st.begin(1200.0);
    for k in 0..26 {
        st.t[k] = 290.0 - 60.0 * (1.0 - ctx.sigma[k]);
        st.q[k] = 0.5 * s.cond.qsat(ctx.planet, st.t[k], ctx.p[k]);
    }
    st.q[20] = 1.05 * s.cond.qsat(ctx.planet, st.t[20], ctx.p[20]);
    st.conv_precip = 20.0 / 86400.0;
    st.conv_top = 10;
    let (t0, q0) = (st.t.clone(), st.q.clone());
    let mut sfc = SurfaceExchange::default();
    let mut diag = [0.0; 1];
    s.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(26));
    assert_eq!(st.t, t0);
    assert_eq!(st.q, q0);
    assert!(st.dt.iter().chain(&st.dq).all(|&x| x == 0.0));
    let m = &sfc.cloud;
    assert_eq!(m.len(), 78);
    assert_eq!(m[20], 1.0);
    let cv = s.convective(st.conv_precip);
    assert!((m[12] - cv).abs() < 1e-12, "{}", m[12]);
    assert_eq!(m[5], 0.0); // above the convection, dry
    assert_eq!(m[25], 0.0); // lowest level: no convective cloud
    assert!(m.iter().all(|&x| x >= 0.0));
    assert!(m[..26].iter().all(|&c| (0.0..=1.0).contains(&c)));
    assert!(cloud_cover(&m[..26]) >= 1.0 - 1e-12 && diag[0] > 0.0);
    // warm layer liquid, cold layer ice
    assert!(m[26 + 20] > 0.0);
}
/// The low cloud on a column with temperature from potential temperature `theta` and
/// relative humidity `rh` per level, uniform ω, optional convection; no surface tiles, so
/// no stability stratus.
fn gated_run(
    s: &DiagnosticClouds,
    theta: &[f64],
    rh: &[f64],
    omega: f64,
    conv: bool,
) -> (Vec<f64>, Vec<f64>) {
    let geo = Geometry::l26();
    let planet = crate::planet::Planet::earth();
    let w = vec![omega; 26];
    let mut ctx = geo.ctx(&planet, None, 1200.0);
    ctx.omega = &w;
    let mut st = ColumnState::new(26, 1);
    st.begin(1200.0);
    for k in 0..26 {
        st.t[k] = theta[k] * (ctx.p[k] / 1.0e5).powf(planet.kappa());
        st.q[k] = rh[k] * s.cond.qsat(ctx.planet, st.t[k], ctx.p[k]);
    }
    if conv {
        st.conv_precip = 20.0 / 86400.0;
        st.conv_top = 8;
    }
    let (t0, q0) = (st.t.clone(), st.q.clone());
    let mut sfc = SurfaceExchange::default();
    let mut diag = vec![0.0; s.diagnostics().len()];
    s.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(26));
    assert_eq!(st.t, t0);
    assert_eq!(st.q, q0);
    assert!(st.dt.iter().chain(&st.dq).all(|&x| x == 0.0));
    (sfc.cloud, diag)
}

/// "slingo_lts" on the P4 knobs.
fn gated() -> DiagnosticClouds {
    DiagnosticClouds {
        low_cloud: LowCloud::SlingoLts,
        ..scheme()
    }
}

/// Slingo (1987) eq. (7) gate of "slingo_lts": no RH low cloud under subsidence, half at
/// ω = −0.05 Pa/s, all of the Sundqvist cloud from ω = −0.1 Pa/s; nothing in the lowest
/// layer; levels above σ 0.8 keep the ungated cloud; no stratus without ocean tiles.
#[test]
fn gate_suppresses_low_rh_cloud_under_subsidence() {
    let geo = Geometry::l26();
    let theta = vec![300.0; 26];
    let rh: Vec<f64> = geo
        .sigma
        .iter()
        .map(|&s| if s >= 0.6 { 0.97 } else { 0.3 })
        .collect();
    let (m_rh, _) = gated_run(&scheme(), &theta, &rh, 0.05, false);
    assert!(m_rh[23] > 0.0);
    for (omega, f) in [
        (0.05, 0.0),
        (0.0, 0.0),
        (-0.05, 0.5),
        (-0.1, 1.0),
        (-0.3, 1.0),
    ] {
        let (m, diag) = gated_run(&gated(), &theta, &rh, omega, false);
        assert_eq!((diag[1], diag[2]), (0.0, 0.0), "no stratus without ocean");
        for k in 0..26 {
            let want = if k == 25 {
                0.0
            } else if geo.sigma[k] >= 0.8 {
                f * m_rh[k]
            } else {
                m_rh[k]
            };
            assert!(
                (m[k] - want).abs() < 1e-12,
                "ω {omega} k {k}: {} vs {want}",
                m[k]
            );
        }
    }
}

/// Random columns, ω, convection and options: fractions and memory in range, no
/// tendencies, no cloud in the lowest layer.
#[test]
fn gated_random_columns_in_range() {
    let geo = Geometry::l26();
    let mut seed = 12345u64;
    let mut rnd = || {
        seed = seed
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        (seed >> 11) as f64 / (1u64 << 53) as f64
    };
    for case in 0..400 {
        let theta: Vec<f64> = (0..26)
            .map(|k| 285.0 + 40.0 * (1.0 - geo.sigma[k]) + 10.0 * rnd())
            .collect();
        let rh: Vec<f64> = (0..26).map(|_| 1.1 * rnd()).collect();
        let s = DiagnosticClouds {
            cre_split: case % 3 == 0,
            ..gated()
        };
        let (m, diag) = gated_run(&s, &theta, &rh, 0.4 * rnd() - 0.2, case % 4 < 2);
        let nb = if s.cre_split { 4 } else { 3 };
        assert_eq!(m.len(), nb * 26);
        for k in 0..26 {
            assert!((0.0..=1.0).contains(&m[k]), "case {case} k {k}: {}", m[k]);
            assert!(m[26 + k] >= 0.0 && m[52 + k] >= 0.0);
            if s.cre_split {
                assert!((0.0..=m[k] + 1e-15).contains(&m[78 + k]));
            }
        }
        assert_eq!(
            m[25], 0.0,
            "lowest layer: no stratiform and no convective cloud"
        );
        let i = if s.cre_split { 3 } else { 1 };
        assert!((0.0..=1.0).contains(&diag[i]), "{}", diag[i]);
    }
}

/// Freeze-dry against its source (CAM `cldfrc`, corrected 2026-11-26): it scales the RH cloud
/// before the stratus is combined by maximum, so a stratus above the reduced RH cloud is kept
/// whole; the bound is a pressure, so a column with p_s = 700 hPa (all levels above 750 hPa)
/// is not reduced at all.
#[test]
fn freeze_dry_rh_cloud_only_and_by_pressure() {
    let s = scheme();
    let geo = Geometry::l26();
    let planet = crate::planet::Planet::earth();
    let mut ctx = geo.ctx(&planet, None, 1200.0);
    let (q, qs) = (1e-3, 1e-3 / 0.99);
    let k = 22;
    let rh_cloud = DiagnosticClouds::stratiform(0.99, s.rh_crit(ctx.sigma[k]));
    let fd = s.freeze_dry(q, ctx.p[k], 1.0);
    assert!(fd < 0.5 && ctx.p[k] > 75000.0);
    assert!((s.layer_cloud(&ctx, qs, q, k, None) - rh_cloud * fd).abs() < 1e-12);
    // a stratus larger than the reduced RH cloud is not reduced (gated low cloud mode)
    let lts = DiagnosticClouds {
        low_cloud: LowCloud::SlingoLts,
        ..scheme()
    };
    let c = lts.layer_cloud(&ctx, qs, q, k, Some((k, 0.6, 20.0)));
    assert_eq!(c, 0.6);
    // high ground: p = σ · 700 hPa < 750 hPa at every level, no reduction
    let p: Vec<f64> = ctx.sigma.iter().map(|s| s * 70000.0).collect();
    ctx.p = &p;
    assert_eq!(s.freeze_dry(q, ctx.p[25], 1.0), 1.0);
    assert!((s.layer_cloud(&ctx, qs, q, k, None) - rh_cloud).abs() < 1e-12);
}

/// Convective-cloud probe: the present blocks and diagnostics are unchanged; the first extra
/// block is the diagnosis of the same column without convection, the second that with the
/// running mean of the rain, which decays when the rain stops and keeps its last top.
#[test]
fn conv_probe_memory() {
    let geo = Geometry::l26();
    let planet = crate::planet::Planet::earth();
    let ctx = geo.ctx(&planet, None, 1200.0);
    // the present defaults: with the thinning of low decks
    let split = DiagnosticClouds {
        cre_split: true,
        ..DiagnosticClouds::new(Condensable::water())
    };
    let on = DiagnosticClouds {
        conv_probe: 0.125,
        ..split.clone()
    };
    let step = |s: &DiagnosticClouds, rain: f64, sfc: &mut SurfaceExchange| {
        let mut st = ColumnState::new(26, 1);
        st.begin(1200.0);
        for k in 0..26 {
            st.t[k] = 295.0 - 70.0 * (1.0 - ctx.sigma[k]);
            st.q[k] = 0.97 * s.cond.qsat(ctx.planet, st.t[k], ctx.p[k]);
        }
        if rain > 0.0 {
            (st.conv_precip, st.conv_top) = (rain, 8);
        }
        let mut diag = [0.0; 5];
        s.apply(&ctx, &mut st, sfc, &mut diag, &mut Workspace::new(26));
        assert!(st.dt.iter().chain(&st.dq).all(|&x| x == 0.0));
        diag
    };
    let rain = 30.0 / 86400.0;
    let fresh = |rain: f64| {
        let mut x = SurfaceExchange::default();
        let d = step(&split, rain, &mut x);
        (x.cloud, d)
    };
    let mut sfc = SurfaceExchange::default();
    let mut mean = 0.0;
    for now in [0.0, rain, 0.0, 0.0, rain, 0.0] {
        let d = step(&on, now, &mut sfc);
        mean += 0.125 * (now - mean);
        let m = &sfc.cloud;
        assert_eq!(m.len(), 104 + probe_len(26));
        let (plain, dp) = fresh(now);
        assert_eq!(&m[..104], &plain[..]);
        assert_eq!(d, dp);
        assert_eq!(m[104], mean);
        assert_eq!(&m[106..184], &fresh(0.0).0[..78]);
        assert_eq!(&m[184..262], &fresh(mean).0[..78]);
        if now > 0.0 {
            assert_ne!(&m[106..184], &m[..78]);
        }
    }
}

/// `conv_probe` is a duration, needs `cre_split`, the model step and radiation at every step.
#[test]
fn conv_probe_keys() {
    use crate::config::SchemeConfig;
    use crate::physics::{build_world, RadiationEnv};
    let w = Condensable::water();
    let build = |clouds: &str, radiation: &str, step: f64| {
        let pc = crate::config::PhysicsConfig {
            radiation: SchemeConfig::new("semigray", radiation.parse().unwrap()),
            boundary_layer: SchemeConfig::new("kprofile", toml::Table::new()),
            convection: None,
            condensation: None,
            clouds: Some(SchemeConfig::new("diagnostic", clouds.parse().unwrap())),
        };
        let env = RadiationEnv {
            step,
            ..Default::default()
        };
        build_world(&pc, None, Some(&w), &env).map(|_| ())
    };
    let on = "cre_split = true\nconv_probe = \"2h\"";
    build(on, "", 900.0).unwrap();
    assert!(build("conv_probe = \"2h\"", "", 900.0).is_err());
    assert!(build(on, "", 0.0).is_err());
    assert!(build(on, "interval = \"30min\"", 900.0).is_err());
    for bad in ["2.0", "\"0h\"", "\"-1h\"", "\"soon\"", "true"] {
        let keys = format!("cre_split = true\nconv_probe = {bad}");
        assert!(build(&keys, "", 900.0).is_err(), "{bad}");
    }
}
