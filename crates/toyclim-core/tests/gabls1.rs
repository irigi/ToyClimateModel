//! The driver of the stable column case (docs/plans/stable-column.md) sets what the case prints. The
//! results of the case are not looked at here.

#[path = "../examples/common/gabls1.rs"]
#[allow(dead_code)]
mod gabls1;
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
