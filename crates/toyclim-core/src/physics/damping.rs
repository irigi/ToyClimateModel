//! Momentum damping: the sponge at the model top and boundary-layer Rayleigh friction.

use super::column::{ColumnCtx, ColumnScheme, ColumnState, SurfaceExchange, Workspace};

/// Sponge (SPEC.md §9.4.3, `[dynamics.sponge]`, off by default): linear damping of u, v
/// towards zero where σ < `sigma_top`, rate k(σ) = k_top ((σ_top − σ)/(σ_top − σ_1))², so the
/// time scale is `tau` at the top full level σ_1. Implicit in time; the kinetic energy
/// removed is returned as heat in the same layer (frictional heating).
/// Diagnostic `sponge_heat`: column heating from the removed kinetic energy \[W m⁻²\].
#[derive(Debug, Clone)]
pub struct Sponge {
    /// Bottom of the sponge in σ (0.02).
    pub sigma_top: f64,
    /// Damping time at the top full level \[s\] (1 day).
    pub tau: f64,
}

impl Default for Sponge {
    fn default() -> Self {
        Sponge {
            sigma_top: 0.02,
            tau: 86400.0,
        }
    }
}

impl ColumnScheme for Sponge {
    fn name(&self) -> &'static str {
        "sponge"
    }
    fn diagnostics(&self) -> &'static [&'static str] {
        &["sponge_heat"]
    }
    fn apply(
        &self,
        ctx: &ColumnCtx,
        st: &mut ColumnState,
        _sfc: &mut SurfaceExchange,
        diag: &mut [f64],
        _work: &mut Workspace,
    ) {
        let s1 = ctx.sigma[0];
        if s1 >= self.sigma_top {
            return;
        }
        let (cp, g) = (ctx.planet.cp, ctx.planet.gravity);
        let mut heat = 0.0;
        for k in 0..st.nlev {
            let s = ctx.sigma[k];
            if s >= self.sigma_top {
                break;
            }
            let rate = ((self.sigma_top - s) / (self.sigma_top - s1)).powi(2) / self.tau;
            let fac = 1.0 / (1.0 + rate * ctx.dt);
            let (u, v) = (st.u[k] * fac, st.v[k] * fac);
            let dke = 0.5 * (u * u + v * v - st.u[k] * st.u[k] - st.v[k] * st.v[k]);
            st.set_u(k, u);
            st.set_v(k, v);
            let t = st.t[k] - dke / cp;
            st.set_t(k, t);
            heat -= dke * ctx.dp[k] / g / ctx.dt;
        }
        diag[0] += heat;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::physics::column::testing::Geometry;
    use crate::planet::Planet;

    /// Single-column test (owner decision of 2026-12-03, step 3a): the sponge with its logged
    /// values (σ_top 0.02, τ 1 day) on L26 conserves total energy (cp T + kinetic energy) to
    /// round-off, leaves levels at σ ≥ 0.02 untouched, damps the top level with the implicit
    /// factor 1/(1 + Δt/τ), and the kinetic energy removed equals the `sponge_heat` diagnostic.
    #[test]
    fn sponge_conserves_energy_and_damps_only_the_top() {
        let geo = Geometry::l26();
        let planet = Planet::earth();
        let dt = 900.0;
        let ctx = geo.ctx(&planet, None, dt);
        let l = geo.p.len();
        let sp = Sponge::default();
        let mut st = ColumnState::new(l, 0);
        st.begin(dt);
        for k in 0..l {
            st.t[k] = 220.0 + 70.0 * geo.sigma[k];
            st.u[k] = 160.0 - 100.0 * geo.sigma[k];
            st.v[k] = -20.0 + 10.0 * geo.sigma[k];
        }
        let (t0, u0, v0) = (st.t.clone(), st.u.clone(), st.v.clone());
        let energy = |t: &[f64], u: &[f64], v: &[f64]| -> f64 {
            (0..l)
                .map(|k| {
                    (planet.cp * t[k] + 0.5 * (u[k] * u[k] + v[k] * v[k])) * geo.dp[k]
                        / planet.gravity
                })
                .sum()
        };
        let mut steps_heat = 0.0;
        // one day of steps
        for _ in 0..96 {
            let mut diag = [0.0];
            sp.apply(
                &ctx,
                &mut st,
                &mut SurfaceExchange::default(),
                &mut diag,
                &mut Workspace::new(l),
            );
            steps_heat += diag[0] * dt;
        }
        let e0 = energy(&t0, &u0, &v0);
        let e1 = energy(&st.t, &st.u, &st.v);
        assert!(
            ((e1 - e0) / e0).abs() < 1e-13,
            "energy change {} J/m²",
            e1 - e0
        );
        let ke = |u: &[f64], v: &[f64]| -> f64 {
            (0..l)
                .map(|k| 0.5 * (u[k] * u[k] + v[k] * v[k]) * geo.dp[k] / planet.gravity)
                .sum()
        };
        let removed = ke(&u0, &v0) - ke(&st.u, &st.v);
        assert!(removed > 0.0);
        assert!(
            ((steps_heat - removed) / removed).abs() < 1e-10,
            "{steps_heat} vs {removed}"
        );
        // top level: (1 + dt/tau)^-96, about e^-1 after one day
        let f = (1.0 / (1.0 + dt / sp.tau)).powi(96);
        assert!((st.u[0] / u0[0] - f).abs() < 1e-12);
        assert!((f - (-1.0f64).exp()).abs() < 0.01);
        // monotone weaker damping downward, nothing at σ ≥ 0.02
        let mut prev = 0.0;
        for k in 0..l {
            let r = st.u[k] / u0[k];
            if geo.sigma[k] >= sp.sigma_top {
                assert_eq!(st.u[k], u0[k]);
                assert_eq!(st.v[k], v0[k]);
                assert_eq!(st.t[k], t0[k]);
            } else {
                assert!(r > prev, "level {k}: {r} after {prev}");
                assert!(st.t[k] > t0[k]);
                prev = r;
            }
        }
    }
}
