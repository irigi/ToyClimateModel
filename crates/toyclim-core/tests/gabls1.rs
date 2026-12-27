//! The driver of the stable column case (docs/plans/stable-column.md) sets what the case prints. The
//! results of the case are not looked at here.

#[path = "../examples/common/gabls1.rs"]
#[allow(dead_code)]
mod gabls1;
use gabls1::stable_law::{brake_by_height, local_k, Rule};
use gabls1::{theta0, Case, CORIOLIS, U_GEO};

/// Heat content of the layers against the integral of the printed profile, layer by layer; layers where
/// the plan has them; the printed Coriolis parameter.
#[test]
fn initial_state() {
    for (dz, first) in [(None, 116.1), (Some(6.25), 6.25), (Some(100.0), 100.0)] {
        let c = Case::new(dz, 10.0, "");
        assert!((c.z_half[1] - first).abs() < 0.05, "{}", c.z_half[1]);
        if let Some(dz) = dz {
            let n = (400.0 / dz) as usize;
            for i in 0..=n {
                assert!(
                    (c.z_half[i] - i as f64 * dz).abs() < 1e-6,
                    "{i} {}",
                    c.z_half[i]
                );
            }
        }
        assert!(c.z_half.windows(2).all(|w| w[1] > w[0]));
        let th = c.theta();
        let l = th.len();
        for (k, &theta) in th.iter().enumerate().skip(1) {
            let (lo, hi) = (c.z_half[l - 1 - k], c.z_half[l - k]);
            if hi > 2000.0 {
                continue;
            }
            // integral of θ over height; the layer mean weighs by mass, so allow for the density's change
            let n = 2000;
            let mean = (0..n)
                .map(|i| theta0(lo + (hi - lo) * (i as f64 + 0.5) / n as f64))
                .sum::<f64>()
                / n as f64;
            let slack = 1e-9 + (hi - lo).powi(2) * 0.01 / 8.0e3 / 6.0;
            assert!((theta - mean).abs() < slack, "{k}: {theta} {mean}");
        }
        assert!(c.m.state.u.iter().all(|&u| u == U_GEO) && c.m.state.v.iter().all(|&v| v == 0.0));
        let f = 2.0 * c.m.planet.rotation_rate * c.m.settings.lat.sin();
        assert!((f / CORIOLIS - 1.0).abs() < 1e-12);
    }
}

/// Ground 262.75 K after nine hours at every step length; energy closed; the fluxes rebuilt from the
/// changes of the layers end in the scheme's own surface fluxes; the depth is that of a stress profile.
#[test]
fn ground_energy_and_fluxes() {
    for (dz, dt, keys) in [
        (None, 1800.0, ""),
        (None, 10.0, ""),
        (Some(25.0), 60.0, ""),
        (Some(25.0), 60.0, "frictional_heating = false"),
    ] {
        let mut c = Case::new(dz, dt, keys);
        let (steps, a) = c.run();
        assert_eq!(steps.len(), (32400.0 / dt) as usize);
        let end = steps[steps.len() - 1];
        assert!(
            (end.ts - 262.75).abs() < 1e-9 && end.time == 32400.0,
            "{}",
            end.ts
        );
        for s in &steps {
            assert!(s.residual.abs() < 1e-6, "{}", s.residual);
        }
        let last = &steps[steps.len() - (3600.0 / dt) as usize..];
        let mean = |f: &dyn Fn(&gabls1::Surface) -> f64| {
            last.iter().map(f).sum::<f64>() / last.len() as f64
        };
        let k = a.wth.len() - 1;
        let near = |x: f64, y: f64| assert!((x - y).abs() < 1e-8 * y.abs().max(1e-3), "{x} {y}");
        near(a.wth[k], mean(&|s| s.wth));
        near(a.uw[k], -mean(&|s| s.tau[0]));
        near(a.vw[k], -mean(&|s| s.tau[1]));
    }
}

/// The instrument with the model's rule is the model's scheme: same state after nine hours.
#[test]
fn instrument_repeats_the_scheme() {
    for (dz, dt, keys) in [
        (None, 1800.0, ""),
        (Some(25.0), 60.0, ""),
        (Some(25.0), 60.0, "ri_crit = 0.25\ngustiness = 0.0"),
        (Some(25.0), 60.0, "ri_crit_depth = 0.25"),
    ] {
        let mut a = Case::new(dz, dt, keys);
        let mut b = Case::new(dz, dt, keys);
        b.use_rule(Rule::AsIs, keys);
        let (sa, _) = a.run();
        let (sb, _) = b.run();
        let near = |x: f64, y: f64| assert!((x - y).abs() < 1e-9 * y.abs().max(1.0), "{x} {y}");
        for (x, y) in sa.iter().zip(&sb) {
            near(x.ustar, y.ustar);
            near(x.wth, y.wth);
            near(x.pblh, y.pblh);
        }
        for k in 0..a.m.state.nlev {
            near(a.m.state.t[k], b.m.state.t[k]);
            near(a.m.state.u[k], b.m.state.u[k]);
            near(a.m.state.v[k], b.m.state.v[k]);
        }
    }
}

/// The model's own key `ri_crit_depth` is the instrument's rule H: every step of nine hours, on the
/// grids and steps of the run table (F, O30).
#[test]
fn the_key_is_rule_h() {
    let key = "ri_crit_depth = 0.25";
    for (dz, dt) in [(Some(6.25), 10.0), (None, 1800.0)] {
        let mut a = Case::new(dz, dt, key);
        let mut b = Case::new(dz, dt, "");
        b.use_rule(Rule::Depth(0.25), "");
        let ((sa, _), (sb, _)) = (a.run(), b.run());
        for (x, y) in sa.iter().zip(&sb) {
            for (p, q) in [
                (x.h, y.h),
                (x.pblh, y.pblh),
                (x.wth, y.wth),
                (x.ustar, y.ustar),
            ] {
                assert!((p - q).abs() < 1e-7 * q.abs().max(1e-3), "{p} {q}");
            }
        }
    }
}

/// Energy, heat and momentum of every other rule are kept as well as with the model's.
#[test]
fn other_rules_conserve() {
    for rule in [Rule::Depth(0.25), Rule::Height, Rule::Local(4.7)] {
        for (dz, dt) in [(None, 1800.0), (Some(25.0), 60.0)] {
            let mut c = Case::new(dz, dt, "");
            c.use_rule(rule, "");
            let (steps, a) = c.run();
            assert!(steps.iter().all(|s| s.residual.abs() < 1e-6));
            let last = &steps[steps.len() - (3600.0 / dt) as usize..];
            let mean = |f: &dyn Fn(&gabls1::Surface) -> f64| {
                last.iter().map(f).sum::<f64>() / last.len() as f64
            };
            let k = a.wth.len() - 1;
            let near = |x: f64, y: f64| assert!((x - y).abs() < 1e-8 * y.abs().max(1e-3));
            near(a.wth[k], mean(&|s| s.wth));
            near(a.uw[k], -mean(&|s| s.tau[0]));
            near(a.vw[k], -mean(&|s| s.tau[1]));
        }
    }
}

/// The formulas against values worked out by hand from the printed equations.
#[test]
fn formulas() {
    // eq. 20 at the lowest level: 0.1 ln(100) / 0.9; in proportion to z below; Ri of the height above
    let (z, ri) = ([10.0, 50.0], [0.1, 0.3]);
    let at = |x: f64| brake_by_height(x, &z, &ri, 1.0, 0.1);
    let near = |x: f64, y: f64| assert!((x - y).abs() < 1e-12, "{x} {y}");
    near(at(10.0), 0.1 * 100f64.ln() / 0.9);
    near(at(5.0), 0.5 * at(10.0));
    near(at(30.0), 0.2 * 300f64.ln() / 0.8);
    assert!(brake_by_height(30.0, &z, &ri, 0.2, 0.1).is_infinite());
    // a surface layer with φ = 1 + z/L: eq. 20 gives z/L back at every height (z₀ = z₀h, ends at ln z/z₀)
    for zeta in [0.05, 0.5, 2.0] {
        let ln = (20.0f64 / 0.1).ln();
        near(
            brake_by_height(20.0, &[20.0, 40.0], &[zeta / (ln + zeta), 1.0], 1.0, 0.1),
            zeta,
        );
    }
    // local law: l = κz, f = (1 − αRi)², Ri = N²/S²
    near(local_k(50.0, 0.04, 0.0, 4.7), 400.0 * 0.04);
    near(local_k(50.0, 0.04, 0.0016 * 0.1, 4.7), 16.0 * 0.53 * 0.53);
    near(local_k(50.0, 0.04, 0.0016 * 0.22, 4.7), 0.0);
    near(local_k(50.0, 0.0, 1e-4, 4.7), 0.0);
    // the same law in the other form: K = κ u* z/φ, φ = 1 + αζ, Ri = ζ/φ
    let (us, zeta, z) = (0.3, 0.7, 40.0);
    let phi = 1.0 + 4.7 * zeta;
    let shear = us * phi / (0.4 * z);
    near(
        local_k(z, shear, zeta / phi * shear * shear, 4.7),
        0.4 * us * z / phi,
    );
}
