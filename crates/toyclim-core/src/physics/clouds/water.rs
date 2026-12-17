//! Prognostic cloud water (**prototype**, `[clouds] condensate = "prognostic"`, off by default;
//! design and results in `docs/plans/prognostic-cloud-water.md`).
//!
//! One extra tracer (tracer 1) holds the cloud condensate q_c \[kg kg⁻¹\], liquid and ice
//! together; the ice share is f_ice(T) of the condensable. The scheme replaces
//! [`LargeScaleCondensation`](crate::physics::condensation::LargeScaleCondensation) and the
//! diagnosed in-cloud water of [`DiagnosticClouds`]: `water_ratio`, `water_max` and
//! `low_thickness` are not used. The cover a is the one of `DiagnosticClouds` (humidity,
//! stability and convective laws), evaluated after supersaturation has been removed.
//!
//! **Source of the equations and constants:** IFS Documentation Cy41r2 (ECMWF 2016), Part IV,
//! Chapter 7 (read; equation numbers below are its). Written independently. Per layer, top down:
//!
//! - supersaturation of the cell condenses into the cloud (rain directly if the cell has no
//!   cloud cover);
//! - condensation in existing cloud C₁ = −a dq_sat/dt and evaporation E₁ = a dq_sat/dt (7.25,
//!   7.45), with dq_sat/dt from the vertical motion and the temperature change of this step's
//!   earlier schemes (7.23). Both are linearised here as one saturation adjustment, 1/(1 + Γ),
//!   which is (dq_sat/dp) along the moist adiabat to first order;
//! - mixing with clear air E₂ = a K (q_sat − q) (7.47); the cover does not shrink with it
//!   because it is diagnosed. Without cover the condensate evaporates, as far as the air takes it;
//! - liquid to rain, Sundqvist form (7.49) with the collection factor (7.50–7.52) of the
//!   precipitation falling in from above; the ocean value of the threshold on every planet;
//! - ice to snow, the same form with c₀(T) (7.55) and its own threshold;
//! - ice falls at a constant speed (section (i)); what arrives in the next layer joins its cloud
//!   in the cover a and becomes snow in the rest (7.81 solves this implicitly; so does this).
//!
//! The sinks grow with q_c, so the end value is the root of an increasing function, found by a
//! safeguarded Newton iteration: positive and bounded for any step.
//!
//! **Convection** (simplified Betts–Miller) has no updraught, so (7.21) cannot be evaluated: a fixed
//! share `cw_detrain` of the net convective condensate stays in the air as cloud. **Knob,
//! no source.**
//!
//! **Energy.** Condensate counts as liquid: condensation releases L_v, and the heat of fusion
//! is released when the condensate leaves as snow. So Σ (c_p T + L_v q) Δp/g changes only by
//! L_f × snow, and one tracer is enough without an error where cloud ice moves into warm air.
//!
//! **Not done** (prototype): evaporation of falling rain (the model has none), ice
//! supersaturation (7.30–7.32), new cloud C₂ (7.29; the cover is diagnosed), riming, the
//! dependence of the fall speed on gravity and density.

use super::{DiagnosticClouds, LowCloud};
use crate::physics::column::{ColumnCtx, ColumnScheme, ColumnState, SurfaceExchange, Workspace};

/// Constants of the prognostic condensate (IFS Cy41r2 Part IV ch. 7 unless stated).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct WaterParams {
    /// Conversion rate c₀* \[s⁻¹\] and threshold q_crit* \[kg kg⁻¹\] of liquid (after 7.52; ocean).
    pub rate_liquid: f64,
    pub crit_liquid: f64,
    /// Collection factor b₁ \[(kg m⁻² s⁻¹)^−½\] (7.52).
    pub collect: f64,
    /// Ice: rate at 0 °C \[s⁻¹\], its exponent \[K⁻¹\] (7.55) and threshold \[kg kg⁻¹\].
    pub rate_ice: f64,
    pub rate_ice_exp: f64,
    pub crit_ice: f64,
    /// Fall speed of cloud ice \[m s⁻¹\].
    pub fall_ice: f64,
    /// Mixing with clear air K \[s⁻¹\] (7.47).
    pub mix: f64,
    /// Share of the net convective condensate that stays as cloud (knob, no source).
    pub detrain: f64,
}

impl Default for WaterParams {
    fn default() -> Self {
        WaterParams {
            rate_liquid: 1.67e-4,
            crit_liquid: 2.5e-4,
            collect: 100.0,
            rate_ice: 1e-3,
            rate_ice_exp: 0.03,
            crit_ice: 3e-5,
            fall_ice: 0.13,
            mix: 3e-6,
            detrain: 0.1,
        }
    }
}

/// Covers below this count as no cloud.
const A_MIN: f64 = 1e-3;

/// Prognostic condensate with the diagnostic cover of [`DiagnosticClouds`].
#[derive(Debug, Clone)]
pub struct CloudWater {
    pub cover: DiagnosticClouds,
    pub par: WaterParams,
}

/// Sundqvist conversion rate \[s⁻¹\] for the in-cloud amount `r`.
fn sundqvist(c0: f64, crit: f64, r: f64) -> f64 {
    -c0 * (-(r / crit).powi(2)).exp_m1()
}

impl CloudWater {
    /// Loss rates \[s⁻¹\] of the condensate at in-cloud amount `r`: (liquid to rain, ice to snow),
    /// each per unit of its phase.
    pub fn rates(&self, r: f64, fi: f64, t: f64, f1: f64) -> (f64, f64) {
        let p = &self.par;
        let liq = sundqvist(p.rate_liquid * f1, p.crit_liquid / f1, (1.0 - fi) * r);
        let c_ice = p.rate_ice * (p.rate_ice_exp * (t - 273.15)).exp();
        (liq, sundqvist(c_ice, p.crit_ice, fi * r))
    }

    /// Implicit end value x of dx/dt = −loss(x) x from `x0` over `dt`, with the loss rate rising
    /// with x: root of x (1 + dt loss(x)) = x0 in [0, x0].
    fn implicit(x0: f64, dt: f64, loss: impl Fn(f64) -> f64) -> f64 {
        if x0 <= 0.0 {
            return 0.0;
        }
        let f = |x: f64| x * (1.0 + dt * loss(x)) - x0;
        let (mut lo, mut hi) = (0.0, x0);
        let mut x = x0 / (1.0 + dt * loss(x0));
        for _ in 0..60 {
            let y = f(x);
            if y > 0.0 {
                hi = x;
            } else {
                lo = x;
            }
            if y.abs() <= 1e-13 * x0 || hi - lo <= 1e-15 * x0 {
                break;
            }
            let h = 1e-6 * x;
            let d = (f(x + h) - y) / h;
            let n = x - y / d;
            x = if d > 0.0 && n > lo && n < hi {
                n
            } else {
                0.5 * (lo + hi)
            };
        }
        x
    }
}

impl ColumnScheme for CloudWater {
    fn name(&self) -> &'static str {
        "cloud_water"
    }
    fn diagnostics(&self) -> &'static [&'static str] {
        match (self.cover.cre_split, self.cover.low_cloud) {
            (false, LowCloud::Rh) => &["clwvi", "precip_ls", "cw_cond"],
            (true, LowCloud::Rh) => &["clwvi", "cc_conv", "cwp_conv", "precip_ls", "cw_cond"],
            (false, LowCloud::SlingoLts) => &["clwvi", "cl_lts", "lts", "precip_ls", "cw_cond"],
            (true, LowCloud::SlingoLts) => &[
                "clwvi",
                "cc_conv",
                "cwp_conv",
                "cl_lts",
                "lts",
                "precip_ls",
                "cw_cond",
            ],
        }
    }
    fn extra_tracers(&self) -> usize {
        1
    }
    fn needs_omega(&self) -> bool {
        true
    }
    fn memory(&self, nlev: usize) -> usize {
        self.cover.memory(nlev)
    }
    fn apply(
        &self,
        ctx: &ColumnCtx,
        st: &mut ColumnState,
        sfc: &mut SurfaceExchange,
        diag: &mut [f64],
        work: &mut Workspace,
    ) {
        let l = st.nlev;
        let nd = diag.len();
        sfc.cloud.clear();
        sfc.cloud.resize(self.memory(l), 0.0);
        if st.ntracers() < 2 {
            return;
        }
        let cond = &self.cover.cond;
        let (planet, g, cp, dt) = (ctx.planet, ctx.planet.gravity, ctx.planet.cp, ctx.dt);
        let (lv, lf) = (cond.latent_heat, cond.latent_heat_fusion);
        let (kappa, eps) = (planet.kappa(), cond.epsilon(planet));
        let cc = self.cover.convective(st.conv_precip);

        // convective condensate that stays in the air, in proportion to where it formed
        let formed: f64 = (0..l)
            .map(|k| (st.prod_rain[k] + st.prod_snow[k]).max(0.0))
            .sum();
        let share = if formed > 0.0 && cc > 0.0 {
            (self.par.detrain * st.conv_precip / formed).clamp(0.0, 1.0)
        } else {
            0.0
        };
        let mut precip = 0.0; // net precipitation of this scheme [kg m⁻² s⁻¹]
        let mut made = 0.0; // condensation minus evaporation [kg m⁻² s⁻¹]
        if share > 0.0 {
            for k in 0..l {
                let m = st.prod_rain[k] + st.prod_snow[k];
                if m > 0.0 {
                    let dm = ctx.dp[k] / g;
                    st.add_t(k, -lf * share * st.prod_snow[k] / (cp * dm));
                    st.add_q(1, k, share * m / dm);
                    sfc.rain -= share * st.prod_rain[k];
                    sfc.snow -= share * st.prod_snow[k];
                    st.prod_rain[k] *= 1.0 - share;
                    st.prod_snow[k] *= 1.0 - share;
                    precip -= share * m;
                }
            }
        }
        // remove supersaturation first: the cover is that of the adjusted state
        let excess = &mut work.buf[0];
        excess.fill(0.0);
        for (k, ex) in excess.iter_mut().enumerate().take(l) {
            let (t, q) = (st.t[k], st.q[k]);
            let qs = cond.qsat(planet, t, ctx.p[k]);
            if q > qs {
                let c = (q - qs) / (1.0 + lv / cp * cond.dqsat_dt(planet, qs, t, ctx.p[k]));
                st.add_t(k, lv / cp * c / dt);
                st.add_q(0, k, -c / dt);
                *ex = c;
                made += c / dt * ctx.dp[k] / g;
            }
        }
        let inv = self.cover.column_inversion(ctx, st, &st.q[..l], &sfc.tiles);
        let (mut path, mut conv_path) = (0.0, 0.0);
        let mut fall = 0.0; // cloud ice arriving from above [kg m⁻² s⁻¹]
        let mut flux = 0.0; // precipitation arriving from above [kg m⁻² s⁻¹]
        let mut a_above: f64 = 0.0; // largest cover above
        for k in 0..l {
            let (p, dm) = (ctx.p[k], ctx.dp[k] / g);
            let (t, q) = (st.t[k], st.q[k]);
            let qs = cond.qsat(planet, t, p);
            let cv = if k >= st.conv_top && k + 1 < l {
                cc
            } else {
                0.0
            };
            let (cs, a) = if ctx.sigma[k] < self.cover.sigma_min {
                (0.0, 0.0)
            } else {
                let cs = self.cover.layer_cloud(ctx, qs, q, k, inv);
                (cs, 1.0 - (1.0 - cs) * (1.0 - cv))
            };
            let mut x = st.q[l + k] + excess[k]; // condensate of the layer [kg kg⁻¹]
            let (mut rain, mut snow) = (0.0, 0.0); // formed here [kg kg⁻¹]
            let cloudy = a > A_MIN;
            let dqs = cond.dqsat_dt(planet, qs, t, p);
            let gam = 1.0 + lv / cp * dqs;
            if cloudy {
                // dq_sat over the step (7.23): diabatic part before this scheme + vertical motion
                let om = ctx.omega.get(k).copied().unwrap_or(0.0) * dt;
                let dqsdp = if cond.ifs_mixed {
                    -qs / p * (1.0 + (1.0 - eps) * qs / eps)
                } else {
                    -qs / p
                };
                let own = excess[k] * lv / cp; // latent heat added just above
                let d = (dqs * (st.dt[k] * dt - own) + om * (dqs * kappa * t / p + dqsdp)) / gam;
                // condensation is limited by the vapour above what the clear part holds, and by
                // q itself; evaporation by the cloud and the room to saturation
                let room = ((qs - q) / gam).max(0.0);
                let c = if d < 0.0 {
                    // the supersaturation already removed is part of the same condensation
                    (-a * d - excess[k]).max(0.0).min(0.5 * q)
                } else {
                    -(a * d).min(x).min(room)
                };
                let c = c
                    - (a * self.par.mix * dt * (qs - q).max(0.0))
                        .min((x + c).max(0.0))
                        .min((room + c).max(0.0));
                x = (x + c).max(0.0);
                st.add_t(k, lv / cp * c / dt);
                st.add_q(0, k, -c / dt);
                made += c / dt * dm;
            } else {
                let e = x.min(((qs - q) / gam).max(0.0));
                st.add_t(k, -lv / cp * e / dt);
                st.add_q(0, k, e / dt);
                made -= e / dt * dm;
                let rest = x - e;
                x = 0.0;
                let fi = cond.ice_fraction(st.t[k]);
                snow += fi * rest;
                rain += (1.0 - fi) * rest;
            }
            // ice from above: into the cloud where there is one, else snow
            let keep = if cloudy { a } else { 0.0 };
            x += keep * fall * dt / dm;
            snow += (1.0 - keep) * fall * dt / dm;
            fall = 0.0;
            let tk = st.t[k];
            let fi = cond.ice_fraction(tk);
            if x > 0.0 {
                let f1 = if flux > 0.0 {
                    1.0 + self.par.collect * (flux / a_above.max(a)).sqrt()
                } else {
                    1.0
                };
                let dz_rate = {
                    // v ρ g / Δp, ρ = p/(R T)
                    let rho = p / (planet.gas_constant * tk);
                    self.par.fall_ice * rho / dm
                };
                let total = |x: f64| {
                    let (dl, di) = self.rates(x / a, fi, tk, f1);
                    (1.0 - fi) * dl + fi * (di + dz_rate)
                };
                let x1 = Self::implicit(x, dt, total);
                let lost = x - x1;
                if lost > 0.0 {
                    let (dl, di) = self.rates(x1 / a, fi, tk, f1);
                    let (wl, wi, wf) = ((1.0 - fi) * dl, fi * di, fi * dz_rate);
                    let s = wl + wi + wf;
                    if s > 0.0 {
                        rain += lost * wl / s;
                        snow += lost * wi / s;
                        fall = lost * wf / s * dm / dt;
                        x = x1;
                    }
                }
            }
            // cloud ice leaving the lowest layer reaches the surface as snow
            if k + 1 == l && fall > 0.0 {
                snow += fall * dt / dm;
                fall = 0.0;
            }
            st.add_t(k, lf * snow / (cp * dt));
            st.set_q(1, k, x);
            st.prod_rain[k] += rain * dm / dt;
            st.prod_snow[k] += snow * dm / dt;
            precip += (rain + snow) * dm / dt;
            sfc.rain += rain * dm / dt;
            sfc.snow += snow * dm / dt;
            flux += st.prod_rain[k] + st.prod_snow[k];
            a_above = a_above.max(a);
            if cloudy {
                let w = x / a * dm;
                sfc.cloud[k] = a;
                sfc.cloud[l + k] = (1.0 - fi) * w;
                sfc.cloud[2 * l + k] = fi * w;
                path += a * w;
                if self.cover.cre_split {
                    sfc.cloud[3 * l + k] = self.cover.split_fraction(ctx.sigma[k], cs, cv, a);
                    if cv > 0.0 {
                        conv_path += w;
                    }
                }
            }
        }
        diag[0] += path;
        if self.cover.cre_split && conv_path > 0.0 {
            diag[1] += cc;
            diag[2] += conv_path;
        }
        self.cover.inversion_diag(inv, diag);
        diag[nd - 2] += precip;
        diag[nd - 1] += made;
    }
}
