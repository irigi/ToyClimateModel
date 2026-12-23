//! The condensable species and large-scale condensation (SPEC.md §9.4.4).
//!
//! Tracer 0 is the specific humidity q \[kg/kg\] of the condensable. Virtual-temperature
//! effects on the dynamics are neglected (dry dynamical core with a moisture tracer).
//! One saturation curve (over liquid, fixed latent heat of vaporization) is used at all
//! temperatures, also where the condensate is ice (SPEC.md §9.4.4; documented choice).
//!
//! **Phase** (P2): condensate formed in a layer at temperature T is ice with the fraction
//! f_ice(T) = clamp((T_freeze − T)/ΔT_ice, 0, 1), ΔT_ice = 20 K **[knob]**; latent heating
//! uses L_v + f_ice L_f. Condensables without a latent heat of fusion (the TJ16 bundle)
//! produce liquid only.
//!
//! **Saturation rule** (owner decision of 2026-12-08, step 2d; the default for water in the
//! world physics since the owner decision on question 30, 2026-12-11; the idealized TJ16
//! bundle keeps the liquid curve; `saturation = "liquid"` selects it in any case):
//! `[moisture] saturation = "ifs_mixed"` replaces the single liquid curve in every scheme by
//! the mixed-phase saturation of the ECMWF IFS (Cy41r2 Part IV, ECMWF 2016, §7.2.1 and
//! §7.5): q_sat = ε e_sat / (p − (1 − ε) e_sat) (eq. 7.4), Tetens e = a₁ exp(a₃ (T − T₀) /
//! (T − a₄)) (eq. 7.5) with a₁ = 611.21 Pa, a₃ = 17.502, a₄ = 32.19 K over water (Buck 1981)
//! and a₃ = 22.587, a₄ = −0.7 K over ice (Alduchov & Eskridge 1996), T₀ = 273.16 K;
//! e_sat = α e_w + (1 − α) e_i (eq. 7.90) with α = ((T − T_ice)/(T₀ − T_ice))² between
//! T_ice = 250.16 K and T₀, 0 below, 1 above (eq. 7.6). It is the rule of ERA5's relative
//! humidity on pressure levels. The latent heating keeps L_v + f_ice L_f.
//!
//! `saturation = "liquid_exact"` (off by default): the liquid curve above with the exact
//! relation between vapour pressure and humidity, q_sat = ε e / (p − (1 − ε) e), in place of
//! ε e / p (O'Gorman & Schneider 2008, J. Climate 21, 3816, footnote 1: "not approximating the
//! relation between specific humidity and vapor pressure"; e from their eq. 4). Any condensable.
//!
//! `[moisture] phases = "vapour_liquid"` (default `"vapour_liquid_ice"`): no ice phase. The
//! latent heat of fusion is zero in every scheme and at the surface, so no snow forms and no
//! fusion heat is exchanged (the same paper, p. 3817: "We only consider the vapor–liquid phase
//! change"; Merlis & Schneider 2010, §2).

use super::column::{ColumnCtx, ColumnScheme, ColumnState, SurfaceExchange, Workspace};
use crate::planet::Planet;
use serde::{Deserialize, Serialize};

/// Thermodynamic properties of the condensing species. Data, not code: water is the
/// tested preset; other species (e.g. methane) only need different numbers.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Condensable {
    pub name: String,
    /// Latent heat of vaporization L \[J/kg\].
    pub latent_heat: f64,
    /// Gas constant of the vapour R_v \[J kg⁻¹ K⁻¹\].
    pub r_vapor: f64,
    /// Saturation vapour pressure e₀ at T₀ \[Pa\].
    pub e0: f64,
    /// Reference temperature T₀ \[K\].
    pub t0: f64,
    /// Density of the liquid \[kg/m³\] (precipitation depth).
    pub rho_liquid: f64,
    /// Latent heat of fusion L_f \[J/kg\] (0 = no ice phase).
    #[serde(default)]
    pub latent_heat_fusion: f64,
    /// Freezing (melting) temperature \[K\].
    #[serde(default = "default_t_freeze")]
    pub t_freeze: f64,
    /// Width of the mixed-phase range below `t_freeze` \[K\] (f_ice ramp).
    #[serde(default = "default_ice_ramp")]
    pub ice_ramp: f64,
    /// Saturation over the IFS mixed phase instead of the single liquid curve (module doc;
    /// water only; set by `MoistureConfig::resolve`, the presets leave it off).
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub ifs_mixed: bool,
    /// Exact q_sat(e_sat, p) on the liquid curve (module doc, `saturation = "liquid_exact"`).
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub exact_q: bool,
}

/// IFS Cy41r2 constants (module doc).
const IFS_A1: f64 = 611.21;
const IFS_T0: f64 = 273.16;
const IFS_TICE: f64 = 250.16;
const IFS_W: (f64, f64) = (17.502, 32.19);
const IFS_I: (f64, f64) = (22.587, -0.7);

/// e_sat \[Pa\] and d e_sat / dT of the IFS mixed phase (eqs. 7.5, 7.6, 7.90).
fn ifs_esat(t: f64) -> (f64, f64) {
    let tet = |(a3, a4): (f64, f64)| {
        let e = IFS_A1 * (a3 * (t - IFS_T0) / (t - a4)).exp();
        (e, e * a3 * (IFS_T0 - a4) / ((t - a4) * (t - a4)))
    };
    let (ew, dw) = tet(IFS_W);
    let (ei, di) = tet(IFS_I);
    if t >= IFS_T0 {
        (ew, dw)
    } else if t <= IFS_TICE {
        (ei, di)
    } else {
        let x = (t - IFS_TICE) / (IFS_T0 - IFS_TICE);
        let a = x * x;
        let da = 2.0 * x / (IFS_T0 - IFS_TICE);
        (
            a * ew + (1.0 - a) * ei,
            a * dw + (1.0 - a) * di + da * (ew - ei),
        )
    }
}

/// The surface over which vapour is saturated.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SaturationOver {
    Liquid,
    Ice,
}

fn default_t_freeze() -> f64 {
    273.15
}

fn default_ice_ramp() -> f64 {
    20.0
}

impl Condensable {
    /// Water: saturation curve and L_v from Thatcher & Jablonowski (2016, eqs. 1–5);
    /// L_f = 3.34e5 J/kg and T_freeze = 273.15 K (CAM6 Scientific Guide §8.2 table:
    /// L_i = 3.340×10⁵ J kg⁻¹, T_melt = 0 °C).
    pub fn water() -> Self {
        Condensable {
            name: "water".into(),
            latent_heat: 2.5e6,
            r_vapor: 461.5,
            e0: 610.78,
            t0: 273.16,
            rho_liquid: 1000.0,
            latent_heat_fusion: 3.34e5,
            t_freeze: default_t_freeze(),
            ice_ramp: default_ice_ramp(),
            ifs_mixed: false,
            exact_q: false,
        }
    }

    /// The same condensable without an ice phase (idealized bundles, frozen physics).
    pub fn without_fusion(&self) -> Self {
        Condensable {
            latent_heat_fusion: 0.0,
            ..self.clone()
        }
    }

    /// Ice fraction of condensate formed at temperature `t`.
    pub fn ice_fraction(&self, t: f64) -> f64 {
        if self.latent_heat_fusion <= 0.0 {
            0.0
        } else {
            ((self.t_freeze - t) / self.ice_ramp).clamp(0.0, 1.0)
        }
    }

    pub fn preset(name: &str) -> Option<Self> {
        match name {
            "water" => Some(Self::water()),
            _ => None,
        }
    }

    /// ε = R_d / R_v.
    pub fn epsilon(&self, planet: &Planet) -> f64 {
        planet.gas_constant / self.r_vapor
    }

    /// Saturation vapour pressure of the liquid curve, e₀ exp(−L/R_v (1/T − 1/T₀)) \[Pa\].
    fn esat_liquid(&self, t: f64) -> f64 {
        self.e0 * (-(self.latent_heat / self.r_vapor) * (1.0 / t - 1.0 / self.t0)).exp()
    }

    fn tetens(phase: SaturationOver, t: f64) -> (f64, f64) {
        match phase {
            SaturationOver::Ice if t < IFS_T0 => IFS_I,
            _ => IFS_W,
        }
    }

    /// e_sat \[Pa\] over one phase: the Tetens curves of the module doc with `ifs_mixed`, else the one
    /// (liquid) curve of this condensable for both. Above T₀ `Ice` is the curve over water too, as in ECMWF's code
    /// (`cloudsc.F90`): a melting surface.
    pub fn esat_over(&self, phase: SaturationOver, t: f64) -> f64 {
        if !self.ifs_mixed {
            return self.esat_liquid(t);
        }
        let (a3, a4) = Self::tetens(phase, t);
        IFS_A1 * (a3 * (t - IFS_T0) / (t - a4)).exp()
    }

    /// Vapour pressure \[Pa\] of humidity `q` at pressure `p`, by the relation that [`Self::qsat`] uses: the exact one,
    /// or e = q p/ε on the dilute curve.
    pub fn vapour_pressure(&self, planet: &Planet, q: f64, p: f64) -> f64 {
        let eps = self.epsilon(planet);
        if self.general_slope() {
            q * p / (eps + (1.0 - eps) * q)
        } else {
            q * p / eps
        }
    }

    /// q_sat and dq_sat/dT over one phase, with the relation between e_sat and q_sat that
    /// [`Self::qsat`] uses.
    pub fn saturation(&self, phase: SaturationOver, planet: &Planet, t: f64, p: f64) -> (f64, f64) {
        if !self.ifs_mixed {
            let qs = self.qsat(planet, t, p);
            return (qs, self.dqsat_dt(planet, qs, t, p));
        }
        let (a3, a4) = Self::tetens(phase, t);
        let (eps, e) = (self.epsilon(planet), self.esat_over(phase, t));
        let q = |e: f64| eps * e / (p - (1.0 - eps) * e);
        if e >= 0.5 * p {
            return (q(0.5 * p), 0.0);
        }
        let dlne = a3 * (IFS_T0 - a4) / ((t - a4) * (t - a4));
        let qs = q(e);
        (qs, qs * dlne * (1.0 + (1.0 - eps) * qs / eps))
    }

    /// Whether q_sat is not simply proportional to e_sat/p, so that schemes must take its
    /// slope from [`Self::dqsat_dt`] rather than from the dilute closed form.
    pub fn general_slope(&self) -> bool {
        self.ifs_mixed || self.exact_q
    }

    /// Saturation specific humidity q_sat(T, p) = (ε e₀ / p) exp(−L/R_v (1/T − 1/T₀))
    /// (TJ16 eq. 1).
    /// With `ifs_mixed`: IFS eq. 7.4 with the mixed-phase e_sat (module doc), e_sat capped
    /// at p/2. With `exact_q`: the same relation with the liquid curve's e_sat.
    pub fn qsat(&self, planet: &Planet, t: f64, p: f64) -> f64 {
        if self.ifs_mixed {
            let eps = self.epsilon(planet);
            let e = ifs_esat(t).0.min(0.5 * p);
            return eps * e / (p - (1.0 - eps) * e);
        }
        if self.exact_q {
            let eps = self.epsilon(planet);
            let e = self.esat_liquid(t).min(0.5 * p);
            return eps * e / (p - (1.0 - eps) * e);
        }
        self.epsilon(planet) * self.e0 / p
            * (-(self.latent_heat / self.r_vapor) * (1.0 / t - 1.0 / self.t0)).exp()
    }

    /// dq_sat/dT at (t, p), given `qs` = `qsat(planet, t, p)`: q_sat L / (R_v T²). With
    /// `ifs_mixed`: q_sat d ln e_sat/dT (1 + (1 − ε) q_sat / ε), ε = `epsilon(planet)` as
    /// in `qsat`, and 0 where `qsat` caps e_sat at p/2 (q_sat is flat there).
    pub fn dqsat_dt(&self, planet: &Planet, qs: f64, t: f64, p: f64) -> f64 {
        if self.ifs_mixed {
            let (e, de) = ifs_esat(t);
            if e >= 0.5 * p {
                return 0.0;
            }
            let eps = self.epsilon(planet);
            return qs * de / e * (1.0 + (1.0 - eps) * qs / eps);
        }
        if self.exact_q {
            if self.esat_liquid(t) >= 0.5 * p {
                return 0.0;
            }
            let eps = self.epsilon(planet);
            return qs * self.latent_heat / (self.r_vapor * t * t) * (1.0 + (1.0 - eps) * qs / eps);
        }
        qs * self.latent_heat / (self.r_vapor * t * t)
    }
}

/// Large-scale condensation: supersaturation is removed in one physics step, latent heat
/// warms the air, the condensate falls out immediately (no clouds; evaporation on the way down
/// is [`super::rain_evaporation`], off by default).
/// The removal is linearised about the provisional state, TJ16 eq. (2):
/// C = (q − q_s) / (Δt_p (1 + L² q_s / (c_p R_v T²))).
/// Diagnostic `precip_ls` \[kg m⁻² s⁻¹\].
pub struct LargeScaleCondensation {
    pub cond: Condensable,
}

impl ColumnScheme for LargeScaleCondensation {
    fn name(&self) -> &'static str {
        "large_scale_condensation"
    }
    fn diagnostics(&self) -> &'static [&'static str] {
        &["precip_ls"]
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
        let planet = ctx.planet;
        let (lv, rv, cp) = (self.cond.latent_heat, self.cond.r_vapor, planet.cp);
        let lf = self.cond.latent_heat_fusion;
        let (mut precip, mut rain, mut snow) = (0.0, 0.0, 0.0);
        for k in 0..st.nlev {
            let (t, q) = (st.t[k], st.q[k]);
            let qs = self.cond.qsat(planet, t, ctx.p[k]);
            if q > qs {
                let slope = if self.cond.general_slope() {
                    lv / cp * self.cond.dqsat_dt(planet, qs, t, ctx.p[k])
                } else {
                    lv * lv * qs / (cp * rv * t * t)
                };
                let c = (q - qs) / (ctx.dt * (1.0 + slope));
                let fi = self.cond.ice_fraction(t);
                st.add_t(k, (lv + fi * lf) / cp * c);
                st.add_q(0, k, -c);
                let m = c * ctx.dp[k] / planet.gravity;
                st.produce(k, m, fi);
                st.ls_rain[k] += (1.0 - fi) * m;
                st.ls_snow[k] += fi * m;
                precip += m;
                rain += (1.0 - fi) * m;
                snow += fi * m;
            }
        }
        sfc.rain += rain;
        sfc.snow += snow;
        diag[0] += precip;
    }
}

/// Precipitation fall (SPEC.md §9.4.4): the rain and snow produced in each layer by
/// convection and condensation are carried down layer by layer. In layers warmer than
/// T_freeze falling snow melts, cooling the layer by L_f per kg, limited so that the
/// layer does not cool below T_freeze. Rain does not refreeze. Evaporation on the way
/// down is a scheme of its own before this one, off by default
/// ([`super::rain_evaporation`]). Hands rain and snow to the surface separately
/// (replacing the totals the producing schemes reported). Diagnostics: `prsn` (snowfall
/// at the surface) and `melt` (snow melted in the column) \[kg m⁻² s⁻¹\].
pub struct PrecipitationFall {
    pub cond: Condensable,
}

impl ColumnScheme for PrecipitationFall {
    fn name(&self) -> &'static str {
        "precipitation_fall"
    }
    fn diagnostics(&self) -> &'static [&'static str] {
        &["prsn", "melt"]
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
        let (cp, g) = (ctx.planet.cp, ctx.planet.gravity);
        let lf = self.cond.latent_heat_fusion;
        let (mut rain, mut snow, mut melted) = (0.0, 0.0, 0.0);
        for k in 0..st.nlev {
            rain += st.prod_rain[k];
            snow += st.prod_snow[k];
            st.prod_rain[k] = 0.0;
            st.prod_snow[k] = 0.0;
            if snow > 0.0 && lf > 0.0 && st.t[k] > self.cond.t_freeze {
                // energy available above freezing over the step, per unit time
                let avail = cp * ctx.dp[k] / g * (st.t[k] - self.cond.t_freeze) / ctx.dt;
                let m = snow.min(avail / lf);
                st.add_t(k, -lf * m * g / (cp * ctx.dp[k]));
                snow -= m;
                rain += m;
                melted += m;
            }
        }
        sfc.rain = rain;
        sfc.snow = snow;
        diag[0] += snow;
        diag[1] += melted;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::physics::column::testing::Geometry;

    /// The IFS mixed-phase option (step 2d of 2026-12-08): Tetens values over water and ice
    /// (IFS Cy41r2 Part IV eqs. 7.4-7.6, 7.90), continuity at T_ice and T₀, the slope against
    /// a finite difference, and the liquid curve unchanged when off.
    #[test]
    fn ifs_mixed_saturation() {
        let e = Planet::earth();
        let liq = Condensable::water();
        let mix = Condensable {
            ifs_mixed: true,
            ..Condensable::water()
        };
        let eps = mix.epsilon(&e);
        let q = |es: f64, p: f64| eps * es / (p - (1.0 - eps) * es);
        // 293.16 K: water; 233.16 K: ice
        let ew = 611.21 * (17.502 * 20.0 / (293.16 - 32.19f64)).exp();
        let ei = 611.21 * (22.587 * -40.0 / (233.16 + 0.7f64)).exp();
        assert!((mix.qsat(&e, 293.16, 9e4) / q(ew, 9e4) - 1.0).abs() < 1e-12);
        assert!((mix.qsat(&e, 233.16, 3e4) / q(ei, 3e4) - 1.0).abs() < 1e-12);
        // halfway in the mixed range: α = 0.25
        let t: f64 = 0.5 * (250.16 + 273.16);
        let (ew, ei) = (
            611.21 * (17.502 * (t - 273.16) / (t - 32.19)).exp(),
            611.21 * (22.587 * (t - 273.16) / (t + 0.7)).exp(),
        );
        assert!((mix.qsat(&e, t, 5e4) / q(0.25 * ew + 0.75 * ei, 5e4) - 1.0).abs() < 1e-12);
        for tc in [250.16, 273.16] {
            let (a, b) = (mix.qsat(&e, tc - 1e-9, 5e4), mix.qsat(&e, tc + 1e-9, 5e4));
            assert!((a / b - 1.0).abs() < 1e-8, "continuous at {tc}");
        }
        for t in [200.0, 240.0, 255.0, 265.0, 280.0, 300.0] {
            let qs = mix.qsat(&e, t, 5e4);
            let fd = (mix.qsat(&e, t + 1e-3, 5e4) - mix.qsat(&e, t - 1e-3, 5e4)) / 2e-3;
            assert!(
                (mix.dqsat_dt(&e, qs, t, 5e4) / fd - 1.0).abs() < 1e-4,
                "slope at {t}"
            );
        }
        // the slope uses the planet's ε (a CO2 atmosphere), and is 0 where e_sat is capped
        let co2 = Planet {
            gas_constant: 188.9,
            ..Planet::earth()
        };
        for (t, p) in [(260.0, 5e4), (300.0, 1e5)] {
            let qs = mix.qsat(&co2, t, p);
            let fd = (mix.qsat(&co2, t + 1e-3, p) - mix.qsat(&co2, t - 1e-3, p)) / 2e-3;
            let d = mix.dqsat_dt(&co2, qs, t, p);
            assert!((d / fd - 1.0).abs() < 1e-4, "CO2 slope at {t}");
        }
        let (t, p) = (330.0, 2e4); // e_sat ≈ 17 kPa > p/2
        let qs = mix.qsat(&e, t, p);
        assert_eq!(mix.qsat(&e, t + 1.0, p), qs);
        assert_eq!(mix.dqsat_dt(&e, qs, t, p), 0.0);
        // colder than the liquid curve below freezing (ice), close to it above
        assert!(mix.qsat(&e, 220.0, 2e4) < 0.6 * liq.qsat(&e, 220.0, 2e4));
        assert!((mix.qsat(&e, 300.0, 1e5) / liq.qsat(&e, 300.0, 1e5) - 1.0).abs() < 0.05);
    }

    /// `saturation = "liquid_exact"`: q = ε e / (p − (1 − ε) e) with the liquid curve, the slope
    /// against a finite difference, and flat where e_sat is capped at p/2.
    #[test]
    fn exact_humidity_relation() {
        let e = Planet::earth();
        let liq = Condensable::water();
        let ex = Condensable {
            exact_q: true,
            ..Condensable::water()
        };
        let eps = ex.epsilon(&e);
        for (t, p) in [(220.0, 2e4), (273.16, 1e5), (300.0, 1e5), (310.0, 9e4)] {
            let es = 610.78 * (-(2.5e6 / 461.5) * (1.0 / t - 1.0 / 273.16f64)).exp();
            let q = ex.qsat(&e, t, p);
            assert!((q / (eps * es / (p - (1.0 - eps) * es)) - 1.0).abs() < 1e-12);
            assert!(q > liq.qsat(&e, t, p));
            // back to the vapour pressure: e = q p / (ε + (1 − ε) q)
            assert!((q * p / (eps + (1.0 - eps) * q) / es - 1.0).abs() < 1e-12);
            let fd = (ex.qsat(&e, t + 1e-3, p) - ex.qsat(&e, t - 1e-3, p)) / 2e-3;
            assert!((ex.dqsat_dt(&e, q, t, p) / fd - 1.0).abs() < 1e-6, "{t}");
        }
        let q = ex.qsat(&e, 340.0, 2e4);
        assert_eq!(ex.qsat(&e, 341.0, 2e4), q);
        assert_eq!(ex.dqsat_dt(&e, q, 340.0, 2e4), 0.0);
    }

    #[test]
    fn qsat_water_values() {
        let w = Condensable::water();
        let e = Planet::earth();
        // at T0 and 1000 hPa: q_s ≈ ε e0 / p ≈ 0.622 · 6.1078 / 1000 ≈ 3.8 g/kg
        let q0 = w.qsat(&e, 273.16, 1e5);
        assert!((q0 - 0.6219 * 610.78 / 1e5).abs() < 1e-5, "{q0}");
        // ~ 20 g/kg at 300 K
        let q300 = w.qsat(&e, 300.0, 1e5);
        assert!(q300 > 0.018 && q300 < 0.026, "{q300}");
    }

    /// Condensation conserves moist enthalpy c_p T + L q per level, only removes
    /// supersaturation, and the column water lost equals the precipitation.
    #[test]
    fn condensation_conserves_moist_enthalpy_and_water() {
        let geo = Geometry::new(&[0.0, 0.25, 0.5, 0.75, 1.0], 1e5);
        let planet = Planet::earth();
        let w = Condensable::water();
        let ctx = geo.ctx(&planet, Some(&w), 1800.0);
        let mut st = ColumnState::new(4, 1);
        st.begin(1800.0);
        st.t.copy_from_slice(&[220.0, 260.0, 290.0, 300.0]);
        st.q.copy_from_slice(&[1e-5, 1e-3, 0.03, 0.001]);
        let (t0, q0) = (st.t.clone(), st.q.clone());
        let mut sfc = SurfaceExchange::default();
        let mut diag = [0.0];
        LargeScaleCondensation { cond: w.clone() }.apply(
            &ctx,
            &mut st,
            &mut sfc,
            &mut diag,
            &mut Workspace::new(4),
        );
        let mut dw = 0.0;
        for k in 0..4 {
            let h = planet.cp * (st.t[k] - t0[k]) + w.latent_heat * (st.q[k] - q0[k]);
            assert!(h.abs() < 1e-9, "level {k}: {h}");
            dw += (st.q[k] - q0[k]) * geo.dp[k] / planet.gravity;
        }
        assert!(st.q[2] < q0[2], "supersaturated level must condense");
        assert_eq!(st.q[3], q0[3], "subsaturated level untouched");
        assert!((dw / 1800.0 + sfc.rain).abs() < 1e-12, "{dw} {}", sfc.rain);
        assert_eq!(diag[0], sfc.rain);
    }

    /// Condensation in a cold layer makes snow (latent heat L_v + L_f); falling through a
    /// warm layer it partly melts, cooling that layer no lower than T_freeze. Column
    /// energy: Σ (c_p ΔT + L_v Δq) Δp/g = L_f × snow at the surface × Δt_p; water: the
    /// column loses rain + snow.
    #[test]
    fn snow_forms_falls_and_melts_conserving_energy_and_water() {
        let geo = Geometry::new(&[0.0, 0.3, 0.6, 0.97, 1.0], 1e5);
        let planet = Planet::earth();
        let w = Condensable::water();
        let dt = 1800.0;
        let ctx = geo.ctx(&planet, Some(&w), dt);
        for t_warm in [273.4, 285.0] {
            let mut st = ColumnState::new(4, 1);
            st.begin(dt);
            st.t.copy_from_slice(&[220.0, 245.0, t_warm, 272.0]);
            st.q.copy_from_slice(&[1e-6, 3e-3, 1e-3, 1e-3]);
            let (t0, q0) = (st.t.clone(), st.q.clone());
            let mut sfc = SurfaceExchange::default();
            let mut d = [0.0];
            LargeScaleCondensation { cond: w.clone() }.apply(
                &ctx,
                &mut st,
                &mut sfc,
                &mut d,
                &mut Workspace::new(4),
            );
            let produced_snow: f64 = st.prod_snow.iter().sum();
            assert!(produced_snow > 0.0);
            let mut d2 = [0.0, 0.0];
            PrecipitationFall { cond: w.clone() }.apply(
                &ctx,
                &mut st,
                &mut sfc,
                &mut d2,
                &mut Workspace::new(4),
            );
            let (mut e, mut wat) = (0.0, 0.0);
            for k in 0..4 {
                let m = geo.dp[k] / planet.gravity;
                e += (planet.cp * (st.t[k] - t0[k]) + w.latent_heat * (st.q[k] - q0[k])) * m;
                wat += (st.q[k] - q0[k]) * m;
            }
            let lf = w.latent_heat_fusion;
            assert!((e - lf * sfc.snow * dt).abs() < 1e-6 * lf * produced_snow * dt + 1e-9);
            assert!((wat / dt + sfc.rain + sfc.snow).abs() < 1e-15);
            assert!(d2[1] > 0.0, "no melting at {t_warm}");
            assert!(st.t[2] >= w.t_freeze - 1e-12, "melt layer {}", st.t[2]);
            if t_warm < 274.0 {
                // too little heat above freezing to melt it all
                assert!(sfc.snow > 0.0 && st.t[2] - w.t_freeze < 1e-9);
            } else {
                assert_eq!(sfc.snow, 0.0);
            }
        }
    }
}
