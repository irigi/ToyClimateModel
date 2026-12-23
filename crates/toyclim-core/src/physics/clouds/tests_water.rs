//! Single-column tests of the prognostic cloud water (`super::water`, prototype).

use super::water::{CloudWater, WaterParams};
use super::*;
use crate::physics::column::testing::Geometry;
use crate::physics::condensation::{LargeScaleCondensation, PrecipitationFall};
use crate::planet::Planet;

const L: usize = 26;

fn scheme() -> CloudWater {
    CloudWater {
        cover: DiagnosticClouds::new(Condensable::water()),
        par: WaterParams::default(),
    }
}

/// Deterministic numbers in [0, 1).
struct Rand(u64);
impl Rand {
    fn next(&mut self) -> f64 {
        self.0 = self
            .0
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        (self.0 >> 33) as f64 / (1u64 << 31) as f64
    }
}

/// Column enthalpy Σ (c_p T + L_v q) Δp/g \[J m⁻²\] and water Σ (q + q_c) Δp/g \[kg m⁻²\].
fn totals(st: &ColumnState, geo: &Geometry, pl: &Planet, lv: f64) -> (f64, f64) {
    let (mut e, mut w) = (0.0, 0.0);
    for k in 0..L {
        let dm = geo.dp[k] / pl.gravity;
        e += (pl.cp * st.t[k] + lv * st.q[k]) * dm;
        w += (st.q[k] + st.q[L + k]) * dm;
    }
    (e, w)
}

/// Random columns (supersaturated, dry, hot, cold; any vertical motion, earlier heating and
/// convective condensate): water and energy close against the surface rain and snow, nothing
/// goes negative, the cloud memory is in range, for steps from 1 minute to 2 hours.
#[test]
fn conserves_water_and_energy() {
    let geo = Geometry::l26();
    let pl = Planet::earth();
    let s = scheme();
    let c = s.cover.cond.clone();
    let mut r = Rand(7);
    let (mut wet, mut wmax, mut emax) = (0, 0.0f64, 0.0f64);
    for i in 0..600 {
        let dt = [60.0, 1200.0, 2400.0, 7200.0][i % 4];
        let om: Vec<f64> = (0..L).map(|_| 4.0 * (r.next() - 0.5)).collect();
        let mut ctx = geo.ctx(&pl, Some(&c), dt);
        ctx.omega = &om;
        let mut st = ColumnState::new(L, 2);
        let ts = 230.0 + 90.0 * r.next();
        for k in 0..L {
            st.t[k] = (ts - 75.0 * (1.0 - ctx.sigma[k])).max(180.0);
            st.q[k] = 1.15 * r.next() * c.qsat(&pl, st.t[k], ctx.p[k]);
            st.q[L + k] = if r.next() > 0.4 {
                2e-3 * r.next().powi(3)
            } else {
                0.0
            };
        }
        st.begin(dt);
        let (e0, w0) = totals(&st, &geo, &pl, c.latent_heat);
        // a fake convection: heat and dry the upper half, with fusion as SBM does
        st.conv_top = 8;
        for k in 8..L {
            let m = 0.2 * st.q[k] * r.next() * geo.dp[k] / pl.gravity / dt;
            let fi = c.ice_fraction(st.t[k]);
            let dm = geo.dp[k] / pl.gravity;
            st.add_t(
                k,
                (c.latent_heat + fi * c.latent_heat_fusion) * m / (pl.cp * dm),
            );
            st.add_q(0, k, -m / dm);
            st.produce(k, m, fi);
            st.conv_precip += m;
        }
        let mut sfc = SurfaceExchange::default();
        let mut d = vec![0.0; s.diagnostics().len()];
        let mut w = Workspace::new(L);
        let conv = st.conv_precip;
        s.apply(&ctx, &mut st, &mut sfc, &mut d, &mut w);
        PrecipitationFall { cond: c.clone() }.apply(&ctx, &mut st, &mut sfc, &mut [0.0; 2], &mut w);
        let (e1, w1) = totals(&st, &geo, &pl, c.latent_heat);
        let out = (sfc.rain + sfc.snow) * dt;
        assert!(
            (w1 - w0 + out).abs() < 1e-10,
            "water {i}: {:e}",
            w1 - w0 + out
        );
        let e = e1 - e0 - c.latent_heat_fusion * sfc.snow * dt;
        assert!(e.abs() < 1e-5, "energy {i}: {e:e} J/m²");
        wmax = wmax.max((w1 - w0 + out).abs());
        emax = emax.max(e.abs());
        // the diagnostics add up to the precipitation that reaches the surface
        let p = d[d.len() - 2] + conv;
        assert!((p * dt - out).abs() < 1e-10);
        assert!(st.q.iter().all(|&x| x >= 0.0), "negative water in {i}");
        assert!(sfc.rain >= 0.0 && sfc.snow >= 0.0);
        assert!(sfc.cloud[..L].iter().all(|&x| (0.0..=1.0).contains(&x)));
        assert!(sfc.cloud.iter().all(|&x| x.is_finite() && x >= 0.0));
        let path: f64 = (0..L).map(|k| st.q[L + k] * geo.dp[k] / pl.gravity).sum();
        assert!(
            (d[0] - path).abs() < 1e-12 * (1.0 + path),
            "optics hold the tracer's water"
        );
        wet += usize::from(path > 1e-3);
    }
    eprintln!(
        "largest residual per step: {wmax:.1e} kg/m², {emax:.1e} J/m²; {wet} columns with cloud"
    );
    assert!(wet > 300);
}

/// One saturated layer held at T, q with steady ascent `om` \[Pa/s\]; returns the condensate
/// after `time` and the supply \[kg kg⁻¹ s⁻¹\] of the last step.
fn ascent(s: &CloudWater, t: f64, om: f64, dt: f64, time: f64, x0: f64) -> (f64, f64) {
    let geo = Geometry::l26();
    let pl = Planet::earth();
    let c = s.cover.cond.clone();
    let k0 = 17;
    let mut omega = vec![0.0; L];
    omega[k0] = om;
    let mut ctx = geo.ctx(&pl, Some(&c), dt);
    ctx.omega = &omega;
    let (mut x, mut sup) = (x0, 0.0);
    for _ in 0..(time / dt).round() as usize {
        let mut st = ColumnState::new(L, 2);
        st.t.fill(t);
        st.q[k0] = c.qsat(&pl, t, ctx.p[k0]);
        st.q[L + k0] = x;
        st.begin(dt);
        let mut d = vec![0.0; s.diagnostics().len()];
        s.apply(
            &ctx,
            &mut st,
            &mut SurfaceExchange::default(),
            &mut d,
            &mut Workspace::new(L),
        );
        x = st.q[L + k0];
        sup = -st.dq[k0];
    }
    (x, sup)
}

/// Steady ascent of a warm saturated layer: the supply is −ω dq_s/dp along the moist adiabat,
/// and the condensate settles where the conversion (7.49) equals it.
#[test]
fn steady_ascent_balance() {
    let s = scheme();
    let pl = Planet::earth();
    let c = &s.cover.cond;
    let (t, om) = (285.0, -0.1);
    let (x, sup) = ascent(&s, t, om, 1200.0, 20.0 * 86400.0, 0.0);
    // moist-adiabat derivative by finite difference from an independent parcel: lift by δp
    // dry, then solve the saturation adjustment by bisection
    let p = Geometry::l26().p[17];
    let dp = -50.0;
    let t2 = t * ((p + dp) / p).powf(pl.kappa());
    let q0 = c.qsat(&pl, t, p);
    let (mut lo, mut hi) = (0.0, 0.1 * q0);
    for _ in 0..80 {
        let m = 0.5 * (lo + hi);
        if q0 - m > c.qsat(&pl, t2 + c.latent_heat / pl.cp * m, p + dp) {
            lo = m
        } else {
            hi = m
        }
    }
    let want = lo / dp * om;
    eprintln!(
        "steady ascent: supply / parcel − 1 = {:.2e}",
        sup / want - 1.0
    );
    assert!(
        (sup / want - 1.0).abs() < 0.01,
        "supply {sup:e}, parcel {want:e}"
    );
    let w = s.par;
    let loss = w.rate_liquid * x * (1.0 - (-(x / w.crit_liquid).powi(2)).exp());
    assert!(
        (loss / sup - 1.0).abs() < 1e-3,
        "loss {loss:e}, supply {sup:e}"
    );
    eprintln!(
        "rain / supply − 1 = {:.1e}, condensate {x:.3e}",
        loss / sup - 1.0
    );
    assert!((1e-4..2e-3).contains(&x), "condensate {x:e}");
}

/// Without a source the cloud only decays; the result after two hours depends little on the
/// step (20 minutes against 1 minute); sinking air evaporates the cloud.
#[test]
fn decay_and_step_size() {
    let s = scheme();
    let h = 7200.0;
    for (t, x0) in [(285.0, 1e-3), (240.0, 3e-4)] {
        let (a, _) = ascent(&s, t, 0.0, 60.0, h, x0);
        let (b, _) = ascent(&s, t, 0.0, 1200.0, h, x0);
        let (b2, _) = ascent(&s, t, 0.0, 2400.0, h, x0);
        assert!(a > 0.0 && a < x0);
        eprintln!("T {t}: x0 {x0:e} -> dt 60 s {a:e}, 1200 s {b:e}, 2400 s {b2:e}");
        // error of the water left, as a share of the start (the rest decays within a step or two
        // for ice, so a ratio of the small remainders says little)
        assert!((b - a).abs() < 0.05 * x0 && (b2 - a).abs() < 0.07 * x0);
        let (c, _) = ascent(&s, t, -0.1, 60.0, h, 0.0);
        let (d, _) = ascent(&s, t, -0.1, 2400.0, h, 0.0);
        eprintln!("T {t}: ascent 2 h, dt 60 s {c:e}, 2400 s {d:e}");
        assert!((d / c - 1.0).abs() < 0.1);
    }
    // saturated air that is warmed by sinking holds more vapour: the next step it is
    // sub-saturated and the condensate evaporates
    let geo = Geometry::l26();
    let pl = Planet::earth();
    let c = s.cover.cond.clone();
    let omega = vec![0.3; L];
    let mut ctx = geo.ctx(&pl, Some(&c), 1200.0);
    ctx.omega = &omega;
    let mut st = ColumnState::new(L, 2);
    st.t.fill(280.0);
    for k in 0..L {
        st.q[k] = 0.97 * c.qsat(&pl, 280.0, ctx.p[k]);
        st.q[L + k] = 1e-4;
    }
    let (q0, x0) = (st.q[17], st.q[L + 17]);
    st.begin(1200.0);
    let mut d = vec![0.0; s.diagnostics().len()];
    s.apply(
        &ctx,
        &mut st,
        &mut SurfaceExchange::default(),
        &mut d,
        &mut Workspace::new(L),
    );
    assert!(st.q[17] > q0 && st.q[L + 17] < x0);
}

/// With instant conversion and no supply inside cloud the rain of a supersaturated column is
/// that of the present large-scale condensation.
#[test]
fn fast_conversion_is_the_old_rain() {
    let mut s = scheme();
    s.par = WaterParams {
        rate_liquid: 1e6,
        crit_liquid: 1e-12,
        rate_ice: 1e6,
        crit_ice: 1e-12,
        fall_ice: 0.0,
        mix: 0.0,
        ..s.par
    };
    let geo = Geometry::l26();
    let pl = Planet::earth();
    let c = s.cover.cond.clone();
    let ctx = geo.ctx(&pl, Some(&c), 1200.0);
    let col = |n: usize| {
        let mut st = ColumnState::new(L, n);
        for k in 0..L {
            st.t[k] = 300.0 - 60.0 * (1.0 - ctx.sigma[k]);
            st.q[k] = 1.05 * c.qsat(&pl, st.t[k], ctx.p[k]);
        }
        st.begin(1200.0);
        st
    };
    let (mut a, mut b) = (col(2), col(1));
    let mut w = Workspace::new(L);
    let mut d = vec![0.0; s.diagnostics().len()];
    s.apply(
        &ctx,
        &mut a,
        &mut SurfaceExchange::default(),
        &mut d,
        &mut w,
    );
    let mut e = [0.0];
    LargeScaleCondensation { cond: c.clone() }.apply(
        &ctx,
        &mut b,
        &mut SurfaceExchange::default(),
        &mut e,
        &mut w,
    );
    let p = d[d.len() - 2];
    eprintln!(
        "instant rain-out / present scheme − 1 = {:.2e}",
        p / e[0] - 1.0
    );
    // the two differ only by the heat of fusion (released after, not during, condensation)
    assert!((p / e[0] - 1.0).abs() < 0.02, "{p:e} {:e}", e[0]);
}

/// The key: off by default, refused together with the knobs it replaces, parameters checked.
#[test]
fn key_is_off_by_default_and_checked() {
    let get = |t: &str| prognostic_water(&t.parse::<toml::Table>().unwrap());
    assert_eq!(get("").unwrap(), None);
    assert_eq!(get("condensate = \"diagnostic\"").unwrap(), None);
    assert_eq!(
        get("condensate = \"prognostic\"").unwrap(),
        Some(WaterParams::default())
    );
    assert!(get("condensate = \"prognostic\"\nwater_max = 1e-4").is_err());
    assert!(get("cw_detrain = 0.2").is_err());
    assert!(get("condensate = \"prognostic\"\ncw_detrain = 1.2").is_err());
    assert!(get("condensate = \"prognostic\"\ncw_crit_ice = 0.0").is_err());
}
