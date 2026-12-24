//! Evaporation of falling rain from the physics of single drops, the second form of
//! [`super::rain_evaporation`] (`[condensation] reevaporation = true`, `reevaporation_form =
//! "ifs_cy41r2"`; off by default).
//!
//! **Source**: ECMWF (2016), IFS Documentation Cy41r2, Part IV, chapter 7 (printed page numbers), after
//! Abel and Boutle (2012), doi:10.1002/qj.1949, which could not be opened (closed access). As printed:
//!
//! - one drop: dm/dt = 4π C (S_w − 1) F / (A″ + B″), C = D/2, S_w = e/e_sw (eq. 7.71, p. 106);
//! - ventilation: F = 0.78 + 0.31 S_c^{1/3} R_e^{1/2}, S_c = 0.6, R_e = v(D) D ρ/μ (eq. 7.72);
//! - heat conduction and diffusion: A″ = L/(K_a T) (L/(R_v T) − 1), B″ = R_v T/(χ e_sw), χ = 2.21/p
//!   (eqs. 7.73, 7.74);
//! - drops: m = a D^b (7.14), N = n_a Λ^{n_b} exp(−ΛD) (7.15, 7.16), v = c D^d (ρ_0/ρ)^{1/2} (7.20), p. 96;
//! - S_evap = (1/ρ) ∫ N dm/dt dD in the clear-sky part of the precipitation (7.75, 7.76);
//! - precipitation fraction a_P, maximum-random overlap, at least 0.1 (7.62–7.66, pp. 104–105), reduced
//!   in proportion to the flux that evaporates; the flux is divided evenly over it (p. 105);
//! - evaporation only below the humidity RH_crit = 0.7 + 0.3 a_P^clr/(1 − a), "that can be reached by
//!   evaporation" (7.77, pp. 106–107): here also the upper bound of a layer's humidity;
//! - snow: **not** the drop physics but Kessler's (1969) form, with the deficit to ice saturation (p. 107):
//!   S = a_P^clr α_1 (q_sat − q_env) (√(p/p_0) P^clr/(α_2 a_P^clr))^{α_3} (7.70), q = a q_sat + (1 − a) q_env.
//!
//! | constant | value | printed | kind |
//! |---|---|---|---|
//! | 0.78, 0.31 | – | eq. 7.72 (Beard and Pruppacher 1971) | general (drops in a gas), measured in air |
//! | S_c | 0.6 | p. 106 | property of air |
//! | χ p | 2.21 Pa m² s⁻¹ | p. 106 | property of water vapour in air near 0 °C, no temperature dependence |
//! | K_a | 0.024 W m⁻¹ K⁻¹ × s(T) | **no**: ECMWF code | property of air |
//! | μ | 1.717e-5 kg m⁻¹ s⁻¹ × s(T) | **no**: ECMWF code | property of air |
//! | s(T) | (T/273)^{1.5} 393/(T + 120) | **no**: ECMWF code | property of air |
//! | n_a, n_b | 0.22, 2.2 (SI) | table 7.1, p. 97 | **Earth fit** (observed drop sizes) |
//! | a, b | π/6 × liquid density, 3 | table 7.2 | geometry |
//! | c, d | 386.8, 0.67 (SI) | table 7.3 | **Earth fit** (fall speed of water drops at 9.8 m s⁻²) |
//! | ρ_0 | 1 kg m⁻³ | p. 96 | reference of that fit |
//! | α_1, α_2, α_3 | 5.44e-4 s⁻¹, 5.09e-3, 0.5777 | p. 106 | **Earth fit** (snow only) |
//! | p_0 | surface pressure | value **not** printed: ECMWF code | convention of that fit |
//! | least a_P | 0.1 | p. 105 | **Earth choice** (grid cells of a weather model) |
//! | RH_crit | 0.7, 0.3 | eq. 7.77 | **Earth choice** (the same) |
//!
//! ECMWF code: github.com/ecmwf-ifs/dwarf-p-cloudsc (Apache 2.0), `cloudsc.F90` and `config-files/input.h5`; only these
//! numbers were read from it.
//!
//! **Misprints.** Eq. 7.76 cannot be used as it stands. Integrating 7.71 over 7.15 with 7.72 and 7.20 gives
//!
//! S = a_P^clr 2π n_a (S_w − 1)/(ρ (A″ + B″)) \[0.78 Γ(2) Λ^{n_b−2} + 0.31 S_c^{1/3} (c/μ)^{1/2} (ρρ_0)^{1/4} Γ(d/2 + 5/2)
//! Λ^{n_b−d/2−5/2}\],
//!
//! while the print has Γ(2 − n_b)/Λ² in the first term (Γ(−0.2) < 0: rain would grow in dry air) and
//! 1/ρ twice. ECMWF's code has the exponent and the Γ of the integral. (That code differs from its documentation
//! elsewhere: a factor 0.5, no 1/ρ, 0.4 for 0.5 in 7.20, 6 times larger mass in 7.18. None of this is used: the printed equations
//! are.) μ is called kinematic but R_e needs the dynamic viscosity, and table 7.2 leaves out the density of water in a.
//!
//! **Flux to drops, without a closure of our own.** The source has rain water as a variable; this model
//! has the flux P. With the source's own N, m and v, the flux through a level is the integral
//! P/a_P = ∫ N m v dD = n_a a c (ρ_0/ρ)^{1/2} Γ(b + d + 1) Λ^{n_b−b−d−1}, which gives Λ. ECMWF uses this mass-weighted
//! fall speed for rain itself from Cy47r1 on (p. 111; Cy49r1 eq. 7.45, p. 123). In Cy41r2 rain falls at 4 m/s
//! "to avoid" numerical shocks with prognostic rain (p. 104); there is no such variable here, and that number knows no density.
//!
//! **Readings of ours.** Where nothing falls from above, precipitation starts with the fraction of the layer's cloud (7.65
//! below a cloudless layer). S_w and the threshold use the humidity of the cell, as the page says for the threshold.
//! Rain and snow in one layer see the same air and share its room. a is the cloud fraction of the previous step, convective
//! cloud included, as in the first form.
//!
//! **Uncertain, recorded before the result of the three years (question 144, code review; ruled: not changed, also not
//! after it).** *Start of the precipitation fraction:* rain that forms where the previous step had no cloud starts on a tenth of the cell. That is the
//! print (p. 105: at least 10 % "when there is no cloud fraction in the column above"), but this model forms
//! large-scale rain only when the whole cell is saturated, so the loss may be too small. By the control year the expected loss
//! would be 0.90 instead of 0.87 for the driest class below 60°, and 0.79 instead of 0.68 over all land, with a full cell there; probably an
//! upper estimate, because rain and cloud there come from different averages. *Humidity for rain:* that of
//! the clear part instead of the cell would change the loss by 0.002 at most.
//!
//! **Needs the diagnostic cloud scheme:** without cloud fractions every rain would fall on a tenth of the cell, so the form
//! is refused at load.
//!
//! **Other planets.** Pressure, density, temperature and gas constant act on diffusion, conduction, ventilation
//! and fall speed. **Not in it:** gravity (c and the drop sizes are those of Earth; it acts only through the layer mass), gases other
//! than air in χ, K_a, μ and S_c, and any condensate but water in n_a, n_b, c, d. Snow stays an Earth fit altogether.

use super::column::ColumnCtx;
use super::condensation::{Condensable, SaturationOver};

const VENT: (f64, f64) = (0.78, 0.31);
const SCHMIDT: f64 = 0.6;
/// χ p \[Pa m² s⁻¹\].
const CHI_P: f64 = 2.21;
const K_AIR_273: f64 = 0.024;
const MU_AIR_273: f64 = 1.717e-5;
const RHO_0: f64 = 1.0;
const N_A: f64 = 0.22;
const N_B: f64 = 2.2;
const B: f64 = 3.0;
const C: f64 = 386.8;
const D: f64 = 0.67;
/// Γ(d/2 + 5/2) = Γ(2.835) and Γ(b + d + 1) = Γ(4.67).
const GAMMA_VENT: f64 = 1.726_995_177_081_834_4;
const GAMMA_FLUX: f64 = 14.781_691_155_227_042;
const ALPHA: (f64, f64, f64) = (5.44e-4, 5.09e-3, 0.5777);
const MIN_COVER: f64 = 0.1;
const RH_CRIT: f64 = 0.7;

/// s(T) of the module table: the temperature dependence of μ and K_a of air (Sutherland).
fn sutherland(t: f64) -> f64 {
    (t / 273.0).powf(1.5) * 393.0 / (t + 120.0)
}

/// Dynamic viscosity of **air** at temperature `t` \[kg m⁻¹ s⁻¹\] (module table), also used by
/// [`super::surface_flux`]. No other gas is known to the model.
pub(super) fn air_viscosity(t: f64) -> f64 {
    MU_AIR_273 * sutherland(t)
}

/// Evaporation of the local rain flux `p_loc` \[kg m⁻² s⁻¹\] in air of vapour saturation ratio `sw`: \[kg kg⁻¹ s⁻¹\]
/// (module doc, the integral). `esw` is the saturation pressure over liquid \[Pa\].
pub(super) fn rain_rate(
    w: &Condensable,
    p_loc: f64,
    sw: f64,
    esw: f64,
    t: f64,
    p: f64,
    rho: f64,
) -> f64 {
    if p_loc <= 0.0 || sw >= 1.0 {
        return 0.0;
    }
    let (ka, mu) = (K_AIR_273 * sutherland(t), air_viscosity(t));
    let (l, rvt) = (w.latent_heat, w.r_vapor * t);
    let ab = l / (ka * t) * (l / rvt - 1.0) + rvt * p / (CHI_P * esw);
    let a = std::f64::consts::PI / 6.0 * w.rho_liquid;
    let lambda =
        (N_A * a * C * (RHO_0 / rho).sqrt() * GAMMA_FLUX / p_loc).powf(1.0 / (B + D + 1.0 - N_B));
    let drops = VENT.0 * lambda.powf(N_B - 2.0)
        + VENT.1
            * SCHMIDT.cbrt()
            * (C / mu).sqrt()
            * (rho * RHO_0).powf(0.25)
            * GAMMA_VENT
            * lambda.powf(N_B - 0.5 * D - 2.5);
    2.0 * std::f64::consts::PI * N_A * (1.0 - sw) / (rho * ab) * drops
}

/// Sublimation of the local snow flux (eq. 7.70 per unit of a_P^clr) \[kg kg⁻¹ s⁻¹\].
pub(super) fn snow_rate(p_loc: f64, deficit: f64, p_over_p0: f64) -> f64 {
    ALPHA.0 * deficit.max(0.0) * (p_over_p0.sqrt() * p_loc.max(0.0) / ALPHA.1).powf(ALPHA.2)
}

/// The precipitation fraction on its way down (eq. 7.65).
#[derive(Default)]
pub(super) struct Cover {
    /// a_P of the layer above after its evaporation, 0 where nothing falls; that layer's cloud.
    frac: f64,
    cloud_above: f64,
}

impl Cover {
    /// Rain and snow that evaporate in layer `k` \[kg m⁻² s⁻¹\] of the fluxes `rain` and `snow` from above.
    pub(super) fn evaporate(
        &mut self,
        w: &Condensable,
        ctx: &ColumnCtx,
        k: usize,
        (t, q, cloud): (f64, f64, f64),
        (rain, snow): (f64, f64),
    ) -> (f64, f64) {
        let a = cloud.clamp(0.0, 1.0);
        let above = std::mem::replace(&mut self.cloud_above, a);
        let flux = rain + snow;
        if flux <= 0.0 {
            // what forms here (it does not evaporate here) starts with this layer's cloud
            self.frac = a.max(MIN_COVER);
            return (0.0, 0.0);
        }
        let ap = 1.0 - (1.0 - self.frac) * (1.0 - a.max(above)) / (1.0 - above.min(1.0 - 1e-6));
        let ap = ap.max(MIN_COVER);
        self.frac = ap;
        let clear = ap - a;
        if clear <= 0.0 {
            return (0.0, 0.0);
        }
        let (planet, p) = (ctx.planet, ctx.p[k]);
        let crit = (RH_CRIT + (1.0 - RH_CRIT) * clear / (1.0 - a)).min(1.0);
        let rho = p / (planet.gas_constant * t);
        // rate and the room below the threshold, linearised for the cooling as in the condensation
        let room = |sat: f64, slope: f64, l: f64| {
            ((crit * sat - q) / (ctx.dt * (1.0 + crit * l / planet.cp * slope))).max(0.0)
        };
        let (mut er, mut es, mut bound, mut capped) = (0.0, 0.0, 0.0f64, false);
        if rain > 0.0 {
            let (qs, slope) = w.saturation(SaturationOver::Liquid, planet, t, p);
            let r = room(qs, slope, w.latent_heat);
            if r > 0.0 {
                let esw = w.esat_over(SaturationOver::Liquid, t);
                let e = w.vapour_pressure(planet, q.max(0.0), p);
                er = clear * rain_rate(w, rain / ap, e / esw, esw, t, p, rho);
                bound = r;
                capped |= slope == 0.0;
            }
        }
        if snow > 0.0 {
            let (qs, slope) = w.saturation(SaturationOver::Ice, planet, t, p);
            let r = room(qs, slope, w.latent_heat + w.latent_heat_fusion);
            if r > 0.0 {
                let env = ((q - a * qs) / (1.0 - a)).max(0.0);
                es = (clear * snow_rate(snow / ap, qs - env, p / ctx.ps)).min(r);
                bound = bound.max(r);
                capped |= slope == 0.0;
            }
        }
        let total = er + es;
        if total <= 0.0 {
            return (0.0, 0.0);
        }
        // never above the model's own saturation curve either
        let l = w.latent_heat + es / total * w.latent_heat_fusion;
        let qs = w.qsat(planet, t, p);
        let slope = l / planet.cp * w.dqsat_dt(planet, qs, t, p);
        bound = bound.min(((qs - q) / (ctx.dt * (1.0 + slope))).max(0.0));
        // The tangent is enough where the curve bends upwards. It does not where e_sat is capped at p/2
        // (thin air; one phase alone can be capped, and its threshold then has no slope) nor through 273 K
        // (mixed phase): there halve the interval.
        let share = if capped || slope == 0.0 { crit } else { 1.0 };
        let fits = |e: f64| {
            let cooled = t - l / planet.cp * e * ctx.dt;
            q + e * ctx.dt <= share * w.qsat(planet, cooled, p)
        };
        let wanted = bound.min(total);
        if wanted > 0.0 && !fits(wanted) {
            let (mut lo, mut hi) = (0.0, wanted);
            for _ in 0..50 {
                let mid = 0.5 * (lo + hi);
                if fits(mid) {
                    lo = mid;
                } else {
                    hi = mid;
                }
            }
            bound = lo;
        }
        let to_flux = (bound.max(0.0) / total).min(1.0) * ctx.dp[k] / planet.gravity;
        let (er, es) = ((er * to_flux).min(rain), (es * to_flux).min(snow));
        self.frac = (ap - clear * (er + es) / flux).max(MIN_COVER);
        (er, es)
    }
}

#[cfg(test)]
#[path = "rain_evaporation_ifs_tests.rs"]
mod tests;
