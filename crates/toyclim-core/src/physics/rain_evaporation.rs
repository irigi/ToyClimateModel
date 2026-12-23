//! Evaporation of falling large-scale precipitation (SPEC.md §9.4.4, key `[condensation]
//! reevaporation = true`; off by default, and then this scheme is not in the list at all).
//!
//! Two forms of the rate, `reevaporation_form`: `"cam3"` (the default; this page) and `"ifs_cy41r2"`
//! ([`super::rain_evaporation_ifs`]: drops, with air density, diffusion and heat conduction). The fall through
//! the layers, the latent heats and the budgets are the same for both.
//!
//! **Source**: NCAR/TN-464+STR, Collins et al. (2004), "Description of the NCAR Community
//! Atmosphere Model (CAM 3.0)", §4.5, printed pp. 96–97 (after Sundqvist 1988). The evaporation rate of layer k is
//!
//! E = k_e (1 − c) (1 − min(1, q / q_*)) F^{1/2}   (eq. 4.139)
//!
//! with E \[kg kg⁻¹ s⁻¹\], F the flux of precipitation (rain and snow) through the layer's upper
//! interface \[kg m⁻² s⁻¹\], c the cloud fraction ("precipitation falling into the existing cloud in
//! a layer does not evaporate"), q_* the saturation humidity, and k_e = 1 × 10⁻⁵ for stratiform
//! precipitation ([`KE_STRATIFORM`]). The report prints no unit at eq. 4.139; it follows from the
//! equation and is printed for the same form at eq. 4.103: (kg m⁻² s⁻¹)^{−1/2} s⁻¹. Its appendix C
//! gives 1.0e-5 for the spectral T42 and T31 models and 5e-6 for T85 and the finite-volume model.
//! The value is never fitted here.
//!
//! As in the source: the flux obeys F_below = F_above + (P − E) Δp/g (eq. 4.138); precipitation
//! does not evaporate in the layer in which it forms; E Δp/g ≤ F_above; snow evaporates in
//! proportion to its share of F_above (eq. 4.141) and takes L_v + L_f, rain L_v (eq. 4.143).
//!
//! Different from the source:
//! - **Bound by saturation.** The source uses E ≤ (q_* − q)/δt and iterates once for the cooling.
//!   Here the cooling is in the bound, linearised as in the condensation scheme:
//!   E ≤ (q_* − q) / (δt (1 + (L/c_p) dq_*/dT)), so that a layer ends at saturation at most.
//! - **Only the large-scale precipitation evaporates.** The convection scheme relaxes the whole
//!   convecting layer to a reference humidity and takes the vapour for the layers it moistens from
//!   its own precipitation; the source's convective constant belongs to another scheme (its values
//!   differ, 0.2e-5 at eq. 4.103 and 1e-6 to 3e-6 in appendix C).
//! - c is this model's cloud fraction, that of the previous physics step (the one the radiation
//!   sees, convective cloud included); 0 without the diagnostic cloud scheme.
//! - Melting is that of [`super::condensation::PrecipitationFall`], which runs after this scheme.
//!   Here it is only followed, to know which part of the flux is snow.
//!
//! **Other planets.** The two bounds and the budgets hold on any planet. **The rate does not: it is
//! an Earth fit**, for rain of liquid water in air near 1 bar, 9.8 m s⁻² and Earth's temperatures.
//! k_e holds the size and fall speed of the drops and the diffusion of vapour; gravity and pressure
//! act only through the layer mass Δp/g and q_*. Outside that range, at the same relative humidity
//! and flux, the loss on the way down is
//! - too small in thin air and too large in thick air: it grows with the mass of the air, while
//!   for real drops the effects of pressure largely cancel (Loftus and Wordsworth 2021, §4.4);
//! - uncertain at other gravities, even in direction: at weak gravity drops fall more slowly but may
//!   be larger, and the formula knows neither;
//! - without the dependence on temperature that q_* gives real drops: too large in cold air, too
//!   small in hot air;
//! - without a published k_e for any other condensate.
//!
//! Sources, published forms that carry pressure or density, and our own estimates of the size of
//! these errors: docs/progress.md, entry "2026-12-23 (3)".

use super::column::{ColumnCtx, ColumnScheme, ColumnState, SurfaceExchange, Workspace};
use super::condensation::Condensable;
use super::rain_evaporation_ifs::Cover;

/// k_e for stratiform precipitation \[(kg m⁻² s⁻¹)^{−1/2} s⁻¹\], NCAR/TN-464+STR p. 96.
pub const KE_STRATIFORM: f64 = 1.0e-5;

/// Which published rate is used.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum EvaporationForm {
    #[default]
    Cam3,
    IfsCy41r2,
}

impl EvaporationForm {
    pub fn parse(name: &str) -> Result<Self, String> {
        match name {
            "cam3" => Ok(Self::Cam3),
            "ifs_cy41r2" => Ok(Self::IfsCy41r2),
            other => Err(format!(
                "unknown [condensation] reevaporation_form {other:?} (cam3, ifs_cy41r2)"
            )),
        }
    }
}

/// See the module documentation. Runs between the condensation and the precipitation fall and
/// lowers the layers' production (`prod_rain`, `prod_snow`) by what evaporates there, so that the
/// fall scheme carries the reduced flux. Diagnostic: `precip_evap` \[kg m⁻² s⁻¹\], the evaporated precipitation
/// with a **negative** sign: total precipitation is the sum of all `precip_*`.
pub struct RainEvaporation {
    pub cond: Condensable,
    pub form: EvaporationForm,
}

impl ColumnScheme for RainEvaporation {
    fn name(&self) -> &'static str {
        "rain_evaporation"
    }
    fn diagnostics(&self) -> &'static [&'static str] {
        &["precip_evap"]
    }
    fn apply(
        &self,
        ctx: &ColumnCtx,
        st: &mut ColumnState,
        sfc: &mut SurfaceExchange,
        diag: &mut [f64],
        _work: &mut Workspace,
    ) {
        if st.humidity().is_none() {
            return;
        }
        let (planet, cond) = (ctx.planet, &self.cond);
        let (cp, lv, lf) = (planet.cp, cond.latent_heat, cond.latent_heat_fusion);
        // large-scale rain and snow arriving from above, and all snow (as the fall scheme has it)
        let (mut rain, mut snow, mut all_snow) = (0.0f64, 0.0f64, 0.0f64);
        let mut cover = Cover::default();
        for k in 0..st.nlev {
            let mass = ctx.dp[k] / planet.gravity;
            let flux = rain + snow;
            let (mut er, mut es) = (0.0, 0.0);
            if self.form == EvaporationForm::IfsCy41r2 {
                let air = (st.t[k], st.q[k], sfc.cloud.get(k).copied().unwrap_or(0.0));
                (er, es) = cover.evaporate(cond, ctx, k, air, (rain, snow));
            } else if flux > 0.0 {
                let (t, q) = (st.t[k], st.q[k]);
                let qs = cond.qsat(planet, t, ctx.p[k]);
                let ice = snow / flux;
                let l = lv + ice * lf;
                let cloud = sfc.cloud.get(k).copied().unwrap_or(0.0);
                let rate = KE_STRATIFORM
                    * (1.0 - cloud).clamp(0.0, 1.0)
                    * (1.0 - q / qs).clamp(0.0, 1.0)
                    * flux.sqrt();
                let slope = l / cp * cond.dqsat_dt(planet, qs, t, ctx.p[k]);
                let room = ((qs - q) / (ctx.dt * (1.0 + slope))).max(0.0);
                let e = rate.min(room) * mass;
                // all of it: exactly, so that nothing is left by rounding
                (er, es) = if e >= flux {
                    (rain, snow)
                } else {
                    ((e * (1.0 - ice)).min(rain), (e * ice).min(snow))
                };
            }
            if er + es > 0.0 {
                st.add_q(0, k, (er + es) / mass);
                st.add_t(k, -(lv * er + (lv + lf) * es) / (cp * mass));
                st.prod_rain[k] -= er;
                st.prod_snow[k] -= es;
                diag[0] -= er + es;
            }
            // same operations as the fall scheme's sums: without convection both agree bitwise
            rain += st.ls_rain[k] - er;
            snow += st.ls_snow[k] - es;
            all_snow += st.prod_snow[k];
            if all_snow > 0.0 && lf > 0.0 && st.t[k] > cond.t_freeze {
                let avail = cp * ctx.dp[k] / planet.gravity * (st.t[k] - cond.t_freeze) / ctx.dt;
                let m = all_snow.min(avail / lf);
                let mine = if snow >= all_snow {
                    m
                } else {
                    (m * (snow / all_snow)).min(snow)
                };
                all_snow -= m;
                snow -= mine;
                rain += mine;
            }
        }
    }
}

#[cfg(test)]
#[path = "rain_evaporation_tests.rs"]
pub(super) mod tests;
