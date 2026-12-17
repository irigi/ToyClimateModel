use super::*;
use crate::physics::column::testing::Geometry;

#[test]
fn parcel_converges_with_substeps() {
    let planet = Planet::earth();
    let p: Vec<f64> = (0..26)
        .map(|k| 1e5 * (0.02 + 0.98 * (k as f64 + 0.5) / 26.0))
        .collect();
    let mk = |n| SimplifiedBettsMiller {
        cond: Condensable::water(),
        tau: 7200.0,
        rh_ref: 0.7,
        shallow: Shallow::None,
        deep_requires_pt: false,
        keep_lowest: 0,
        bl_trigger_rh: 0.0,
        release_cape: 0.0,
        substeps: n,
    };
    let mut b = vec![0.0; 26];
    mk(32).parcel(&planet, &p, 300.0, 0.018, &mut b);
    let mut a = vec![0.0; 26];
    mk(2).parcel(&planet, &p, 300.0, 0.018, &mut a);
    let err = a
        .iter()
        .zip(&b)
        .map(|(x, y)| (x - y).abs())
        .fold(0.0, f64::max);
    assert!(err < 0.02, "max difference {err} K");
}

#[test]
fn dry_adjustment_removes_instability_and_conserves_enthalpy() {
    let geo = Geometry::l26();
    let planet = Planet::earth();
    let ctx = geo.ctx(&planet, None, 1800.0);
    let l = geo.p.len();
    let mut st = ColumnState::new(l, 0);
    st.begin(1800.0);
    // superadiabatic lower troposphere (10 K/km near the surface), stable above
    for k in 0..l {
        let z = 7000.0 * (1e5 / geo.p[k]).ln();
        st.t[k] = if z < 2000.0 {
            300.0 - 0.012 * z
        } else {
            276.0 - 0.005 * (z - 2000.0)
        }
        .max(200.0);
    }
    let t0 = st.t.clone();
    let mut diag = [0.0];
    DryAdjustment::default().apply(
        &ctx,
        &mut st,
        &mut SurfaceExchange::default(),
        &mut diag,
        &mut Workspace::new(l),
    );
    let kappa = planet.kappa();
    let de: f64 = (0..l)
        .map(|k| planet.cp * (st.t[k] - t0[k]) * geo.dp[k] / planet.gravity)
        .sum();
    assert!(de.abs() / 1800.0 < 1e-6, "enthalpy change {de} J/m²");
    assert!(diag[0] > 0.0);
    for k in 1..l {
        let th = |k: usize| st.t[k] * (1e5 / geo.p[k]).powf(kappa);
        assert!(th(k) <= th(k - 1) + 1e-6, "unstable at {k}");
    }
}

/// Frierson's "shallower" and "qref" shallow convection on a column with a moist
/// boundary layer under a dry free troposphere (CAPE > 0, P_q < 0): no precipitation,
/// column moisture and enthalpy conserved, moisture moved upward, and nothing at all
/// without shallow convection.
#[test]
fn shallow_convection_conserves_and_moistens_aloft() {
    let geo = Geometry::l26();
    let planet = Planet::earth();
    let cond = Condensable::water();
    let ctx = geo.ctx(&planet, None, 1800.0);
    let l = geo.p.len();
    let run = |shallow: Shallow| {
        let sbm = SimplifiedBettsMiller {
            cond: cond.clone(),
            tau: 7200.0,
            rh_ref: 0.7,
            shallow,
            deep_requires_pt: false,
            keep_lowest: 0,
            bl_trigger_rh: 0.0,
            release_cape: 0.0,
            substeps: 1,
        };
        let mut st = ColumnState::new(l, 1);
        st.begin(1800.0);
        // environment 1 K cooler than the parcel from (300 K, q_s at RH 0.9): buoyant;
        // moist below σ 0.85 (RH 0.9), very dry above (RH 0.1)
        let q0 = 0.9 * cond.qsat(&planet, 300.0, geo.p[l - 1]);
        let mut tp = vec![0.0; l];
        sbm.parcel(&planet, &geo.p, 300.0, q0, &mut tp);
        for k in 0..l {
            st.t[k] = if k == l - 1 {
                300.0
            } else {
                (tp[k] - 1.0).max(200.0)
            };
            let rh = if geo.p[k] > 0.85e5 { 0.9 } else { 0.1 };
            st.q[k] = rh * cond.qsat(&planet, st.t[k], geo.p[k]);
        }
        let (t0, q0v) = (st.t.clone(), st.q.clone());
        let mut sfc = SurfaceExchange::default();
        let mut diag = [0.0; 5];
        sbm.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(l));
        (st, t0, q0v, sfc, diag)
    };
    for variant in [Shallow::Shallower, Shallow::Qref] {
        let (st, t0, q0, sfc, diag) = run(variant);
        assert!(diag[1] > 0.0, "CAPE {}", diag[1]);
        assert_eq!(diag[2], 0.0, "deep convection fired");
        assert_eq!(
            diag[4], 1.0,
            "{variant:?}: shallow convection not done: {diag:?}"
        );
        assert_eq!(diag[0], 0.0);
        assert_eq!(sfc.rain + sfc.snow, 0.0);
        let g = planet.gravity;
        let dw: f64 = (0..l).map(|k| (st.q[k] - q0[k]) * geo.dp[k] / g).sum();
        let dh: f64 = (0..l)
            .map(|k| planet.cp * (st.t[k] - t0[k]) * geo.dp[k] / g)
            .sum();
        let moved: f64 = (0..l)
            .map(|k| (st.q[k] - q0[k]).abs() * geo.dp[k] / g)
            .sum();
        assert!(moved > 1e-3, "nothing moved: {moved} kg/m²");
        assert!(
            dw.abs() < 1e-9 * moved.max(1.0) + 1e-12,
            "water change {dw} kg/m²"
        );
        assert!(dh.abs() < 1e-6, "enthalpy change {dh} J/m²");
        assert!(st.q[l - 1] < q0[l - 1], "boundary layer not dried");
        let up = (0..l - 1).any(|k| geo.p[k] < 0.85e5 && st.q[k] > q0[k]);
        assert!(up, "nothing moistened above the boundary layer");
    }
    let (st2, t2, q2, _, diag2) = run(Shallow::None);
    assert_eq!(diag2[3], 1.0);
    assert_eq!(diag2[4], 0.0);
    assert_eq!(st2.t, t2);
    assert_eq!(st2.q, q2);
}
/// With `deep_requires_pt`, a moist column (P_q > 0) whose buoyant layer sits above a
/// deeper cold layer (P_T < 0) is left alone and counted as skipped; without the key it
/// convects (the P1 behaviour).
#[test]
fn deep_convection_requires_pt_when_asked() {
    let geo = Geometry::l26();
    let planet = Planet::earth();
    let cond = Condensable::water();
    let ctx = geo.ctx(&planet, None, 1800.0);
    let l = geo.p.len();
    let run = |req: bool| {
        let sbm = SimplifiedBettsMiller {
            cond: cond.clone(),
            tau: 7200.0,
            rh_ref: 0.7,
            shallow: Shallow::None,
            deep_requires_pt: req,
            keep_lowest: 0,
            bl_trigger_rh: 0.0,
            release_cape: 0.0,
            substeps: 1,
        };
        let mut st = ColumnState::new(l, 1);
        st.begin(1800.0);
        let q0 = 0.95 * cond.qsat(&planet, 300.0, geo.p[l - 1]);
        let mut tp = vec![0.0; l];
        sbm.parcel(&planet, &geo.p, 300.0, q0, &mut tp);
        // levels l-2 .. l-7 warmer than the parcel (inhibition, 3 K), l-8 and l-9
        // slightly buoyant (0.3 K), stable above
        for k in 0..l {
            st.t[k] = if k == l - 1 {
                300.0
            } else if k >= l - 7 {
                tp[k] + 3.0
            } else if k >= l - 9 {
                tp[k] - 0.3
            } else {
                (tp[k] + 5.0).max(200.0)
            };
            st.q[k] = 0.95 * cond.qsat(&planet, st.t[k], geo.p[k]);
        }
        let (t0, qv) = (st.t.clone(), st.q.clone());
        let mut sfc = SurfaceExchange::default();
        let mut diag = [0.0; 5];
        sbm.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(l));
        (st, t0, qv, diag)
    };
    let (_, _, _, d) = run(false);
    assert!(d[1] > 0.0, "CAPE {}", d[1]);
    assert_eq!(d[2], 1.0, "deep convection expected without the key: {d:?}");
    let (st, t0, q0, d) = run(true);
    assert_eq!(d[2], 0.0);
    assert_eq!(d[3], 1.0, "{d:?}");
    assert_eq!(d[0], 0.0);
    assert_eq!(st.t, t0);
    assert_eq!(st.q, q0);
}
/// `keep_lowest`: deep convection leaves the lowest levels unchanged and still
/// conserves moist enthalpy, and the column water lost equals the precipitation.
#[test]
fn keep_lowest_leaves_bottom_levels_and_conserves() {
    let geo = Geometry::l26();
    let planet = Planet::earth();
    let cond = Condensable::water();
    let ctx = geo.ctx(&planet, Some(&cond), 1800.0);
    let l = geo.p.len();
    let run = |n: usize| {
        let sbm = SimplifiedBettsMiller {
            cond: cond.clone(),
            tau: 7200.0,
            rh_ref: 0.7,
            shallow: Shallow::None,
            deep_requires_pt: false,
            keep_lowest: n,
            bl_trigger_rh: 0.0,
            release_cape: 0.0,
            substeps: 1,
        };
        let mut st = ColumnState::new(l, 1);
        st.begin(1800.0);
        let q0 = 0.9 * cond.qsat(&planet, 300.0, geo.p[l - 1]);
        let mut tp = vec![0.0; l];
        sbm.parcel(&planet, &geo.p, 300.0, q0, &mut tp);
        for k in 0..l {
            st.t[k] = if k == l - 1 {
                300.0
            } else {
                (tp[k] - 1.0).max(200.0)
            };
            st.q[k] = 0.9 * cond.qsat(&planet, st.t[k], geo.p[k]);
        }
        let (t0, qv) = (st.t.clone(), st.q.clone());
        let mut sfc = SurfaceExchange::default();
        let mut diag = [0.0; 5];
        sbm.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(l));
        (st, t0, qv, sfc, diag)
    };
    let (st0, _, q00, _, d0) = run(0);
    assert_eq!(d0[2], 1.0);
    assert!(
        st0.q[l - 1] < q00[l - 1],
        "lowest level not dried without the key"
    );
    for n in [1, 2] {
        let (st, t0, q0, sfc, d) = run(n);
        assert_eq!(d[2], 1.0, "{d:?}");
        for k in l - n..l {
            assert_eq!(st.t[k], t0[k]);
            assert_eq!(st.q[k], q0[k]);
        }
        let g = planet.gravity;
        let dw: f64 = (0..l).map(|k| (st.q[k] - q0[k]) * geo.dp[k] / g).sum();
        let dh: f64 = (0..l)
            .map(|k| {
                planet.cp * (st.t[k] - t0[k]) * geo.dp[k] / g
                    + cond.latent_heat * (st.q[k] - q0[k]) * geo.dp[k] / g
            })
            .sum();
        let pr = (sfc.rain + sfc.snow) * 1800.0;
        assert!(pr > 0.0);
        assert!((dw + pr).abs() < 1e-9 * pr, "water {dw} vs precip {pr}");
        // ice formed above the freezing level releases fusion heat: allow it
        let lf = cond.latent_heat_fusion * sfc.snow * 1800.0;
        assert!(
            (dh - lf).abs() < 1e-6 * (cond.latent_heat * pr),
            "enthalpy {dh}"
        );
    }
}
/// `bl_trigger_rh`: below the threshold in the boundary layer or the layer above, deep
/// convection leaves the column alone and counts it skipped; above it the scheme runs
/// as without the trigger and conserves moist enthalpy and water.
#[test]
fn bl_trigger_gates_deep_convection_and_conserves() {
    let geo = Geometry::l26();
    let planet = Planet::earth();
    let cond = Condensable::water();
    let ctx = geo.ctx(&planet, Some(&cond), 1800.0);
    let l = geo.p.len();
    let run = |trigger: f64, rh_bl: f64, rh_above: f64| {
        let sbm = SimplifiedBettsMiller {
            cond: cond.clone(),
            tau: 7200.0,
            rh_ref: 0.7,
            shallow: Shallow::None,
            deep_requires_pt: false,
            keep_lowest: 0,
            bl_trigger_rh: trigger,
            release_cape: 0.0,
            substeps: 1,
        };
        let mut st = ColumnState::new(l, 1);
        st.begin(1800.0);
        let q0 = rh_bl * cond.qsat(&planet, 300.0, geo.p[l - 1]);
        let mut tp = vec![0.0; l];
        sbm.parcel(&planet, &geo.p, 300.0, q0, &mut tp);
        for k in 0..l {
            st.t[k] = if k == l - 1 {
                300.0
            } else {
                (tp[k] - 1.0).max(200.0)
            };
            let s = geo.sigma[k];
            let rh = if s >= 0.9 {
                rh_bl
            } else if s >= 0.77 {
                rh_above
            } else {
                0.6
            };
            st.q[k] = rh * cond.qsat(&planet, st.t[k], geo.p[k]);
        }
        let (t0, qv) = (st.t.clone(), st.q.clone());
        let mut sfc = SurfaceExchange::default();
        let mut diag = [0.0; 5];
        sbm.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(l));
        (st, t0, qv, sfc, diag)
    };
    // dry boundary layer, then dry layer above: no adjustment, counted as skipped
    for (bl, above) in [(0.85, 0.95), (0.95, 0.85)] {
        let (st, t0, q0, sfc, d) = run(0.9, bl, above);
        assert!(d[1] > 0.0, "CAPE {}", d[1]);
        assert_eq!(d[2], 0.0, "{d:?}");
        assert_eq!(d[3], 1.0, "{d:?}");
        assert_eq!(st.t, t0);
        assert_eq!(st.q, q0);
        assert_eq!(sfc.rain + sfc.snow, 0.0);
    }
    // both moist: same result as without the trigger, conserving
    let (st, t0, q0, sfc, d) = run(0.9, 0.95, 0.95);
    let (st_off, ..) = run(0.0, 0.95, 0.95);
    assert_eq!(d[2], 1.0, "{d:?}");
    assert_eq!(st.t, st_off.t);
    assert_eq!(st.q, st_off.q);
    let g = planet.gravity;
    let dw: f64 = (0..l).map(|k| (st.q[k] - q0[k]) * geo.dp[k] / g).sum();
    let dh: f64 = (0..l)
        .map(|k| {
            (planet.cp * (st.t[k] - t0[k]) + cond.latent_heat * (st.q[k] - q0[k])) * geo.dp[k] / g
        })
        .sum();
    let pr = (sfc.rain + sfc.snow) * 1800.0;
    assert!(pr > 0.0);
    assert!((dw + pr).abs() < 1e-9 * pr, "water {dw} vs precip {pr}");
    let lf = cond.latent_heat_fusion * sfc.snow * 1800.0;
    assert!(
        (dh - lf).abs() < 1e-6 * (cond.latent_heat * pr),
        "enthalpy {dh}"
    );
}
