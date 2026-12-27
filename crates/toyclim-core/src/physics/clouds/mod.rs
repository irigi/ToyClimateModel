//! Diagnostic clouds (SPEC.md §9.4.7, step 6 of §9.3.3): fraction and in-cloud water per
//! layer from the state after convection and condensation, stored in
//! [`SurfaceExchange::cloud`] for the next radiation call. No prognostic cloud water; the
//! scheme changes neither temperature nor humidity.
//!
//! - Stratiform fraction (Sundqvist type): c_s = 1 − √((1 − RH)/(1 − RH_c)) for RH > RH_c,
//!   with RH_c(σ) = RH_u + (RH_s − RH_u) exp(1 − σ^(−n)): RH_s near the surface, RH_u
//!   aloft (the shape of the ECHAM profile, Lohmann & Roeckner 1996; not checked against
//!   the paper, the values are knobs).
//! - Convective fraction from the convective precipitation P of this step, after Slingo
//!   (1987): c_c = min(c_max, b ln(1 + P / 1 mm day⁻¹)), between the top of the convecting
//!   layer and the second level from the bottom. (Slingo's form, a + b ln P, is singular
//!   at small P; the coefficients are knobs.)
//! - Optional "freeze-dry" reduction of the stratiform fraction in cold, dry low levels
//!   (Vavrus & Waliser 2008, J. Climate 21, 5673–5687; the paper could not be fetched, the
//!   form and constants are transcribed from the NCAR CAM source, `cloud_fraction.F90`,
//!   subroutine `cldfrc`, branch `cam_cesm2_2_rel`): for p ≥ p_fd,
//!   c_RH ← c_RH · max(f_min, min(1, q / q_fd)), with q_fd = 3e-3 kg kg⁻¹ and f_min = 0.15.
//!   CAM applies it in its low-cloud block (`pmid ≥ premib`, a pressure bound; `premib` =
//!   750 hPa for CAM4 physics in `namelist_defaults_cam.xml`, 700 hPa for CAM5/6), at every
//!   level of that block including the lowest, over every surface type, and **only to the
//!   RH cloud** (`rhcloud`), before the marine stratus is combined with it by maximum.
//!   Corrected to that on 2026-11-26 (P4 question 13, owner decision after step A, step 2):
//!   before, the factor multiplied the layer's cloud after the stratus (or Slingo inversion
//!   cloud) was combined, and the bound was σ ≥ 0.75 instead of p ≥ 750 hPa. Knob
//!   `freeze_dry_pressure` = p_fd (75 000 Pa). On by default (P4 frozen knobs);
//!   `freeze_dry_q = 0` switches it off.
//! - Combined at each level as independent covers: c = 1 − (1 − c_s)(1 − c_c).
//! - In-cloud water mixing ratio r = min(β q_sat(T, p), r_max), split into ice and liquid
//!   with f_ice(T) of the condensable; path r Δp / g.
//! - No clouds above σ_min.
//! - Optional physical thickness of low stratiform cloud (`low_thickness` = H \[m\], 0 = off,
//!   the default): see [`DiagnosticClouds::cap_low_water`]. With it the water path of a low
//!   stratiform deck no longer depends on how its layers are split.
//!
//! Low cloud, `low_cloud` = "slingo_lts" (default since the P5 freeze) or "rh" (the P4
//! scheme): see [`low`]. The convective cloud fills the convecting depth. The options that were
//! tested in P4 and P5 and not adopted (the Slingo (1987) "anvil" geometry, his inversion cloud
//! `low_cloud = "slingo"`, his RH law `low_rh = "slingo"`, `low_gate = false`,
//! `lts_level = "sigma07"` and `low_thickness_deep = "cap"`) were removed on 2026-12-07
//! (owner decision of 2026-12-06, ruling 7; `docs/cleanup-2026-12-05.md`); the last commit
//! with them is 2e56431.
//!
//! ## Other surface pressures (owner, 2026-12-17; `docs/plans/low-cloud-pressure.md`)
//!
//! Rule: the same temperature, relative humidity and σ = p / p_s give the same low cloud at
//! any surface pressure; the stability law is measured against the air that convection would
//! make at that pressure. With s = p₀ / 1 bar ([`pressure_ratio`], p₀ the planet's reference
//! surface pressure, not the local one) the knobs keep their Earth values, read as "value at
//! 1 bar":
//! - `inv_pressure`, `freeze_dry_pressure`, `low_thickness_pressure`, the 700 hPa level of the
//!   stability and its θ reference pressure 1000 hPa are multiplied by s;
//! - `freeze_dry_q` and `water_max` (per kg of air) are divided by s: the same vapour pressure
//!   marks "cold and dry", and the same in-cloud water per m³ caps the cloud;
//! - the stability LTS loses N(T_s, p₀) − N(T_s, 1 bar), the change of the moist-adiabatic θ
//!   rise from σ 0.95 to σ 0.7 ([`DiagnosticClouds::neutral_rise`]). The idea of measuring
//!   the inversion against the moist adiabat is Wood & Bretherton (2006, J. Climate 19,
//!   6425–6432, eqs. 3–5: EIS = LTS − Γ_m (z700 − LCL), Γ_m(T, p) moist-adiabatic, LCL from
//!   RH₀ = 0.8, read 2026-12-17 from atmos.uw.edu/~robwood/papers/eis/eis_final.pdf); here
//!   only the difference to 1 bar is used, so Earth's fitted law is untouched.
//!
//! Unchanged on purpose: `lts_slope`, `lts_intercept`, the critical humidities, `conv_coef`,
//! `conv_max`, `water_ratio`, `low_thickness`, `low_sigma`, `low_omega` and `sigma_min`. No
//! knob was retuned. At p₀ = 1e5 Pa, s is exactly 1 and every product, quotient and the
//! skipped correction leave the result bitwise as before. Over high ground on Earth (local
//! p_s < 750 hPa) the bounds still switch the limits off, as before (CAM does the same for
//! freeze-dry). The cloud water away from 1 bar is the scheme's uncertainty (the design,
//! section 4: limited by rain, as here, or by supply).
//!
//! Diagnostic: `clwvi`, the grid-mean condensed water path \[kg m⁻²\] (the total cover
//! `clt` comes from the radiation, which uses these clouds in the next step).
//!
//! Optional CRE split (`cre_split`, diagnostic only, P4 question 13): the memory gains a
//! fourth block with the stratiform-only fraction (c_s after freeze-dry), from which the
//! radiation makes an extra call without the convective cloud (`olr_nc`, `asr_nc`); and
//! two more diagnostics, `cc_conv` (the convective fraction c_c of the column) and
//! `cwp_conv` (its in-cloud water path Σ r Δp / g over the convective layers, 0 without
//! convective cloud). Nothing else changes.
//!
//! With `cre_split_low_sigma` = σ_low > 0 (also diagnostic, P4 question 13, review round of
//! 2026-11-23) the fourth block instead holds the total fraction with the *stratiform* cloud
//! removed at σ ≥ σ_low (the convective fraction of those layers is kept, with the layer's
//! stored in-cloud water; the layers above keep the total), so `olr_nc` and `asr_nc` become
//! the fluxes without low stratiform cloud.
//!
//! Convective-cloud probe (`conv_probe = "2h"`, diagnostic only, off by default, needs
//! `cre_split`; questions 285 and 287): the memory also gains [`probe_len`] values, the running
//! mean of the convective rain (memory time as given), its last convection top, and the same
//! column diagnosed twice more: without convective cloud, and with the convective cloud made
//! from that mean rain. Each is a whole `[frac | liquid | ice]` block, so the thinning of low
//! decks is that of the clouds in it (the fourth block above keeps the water of the full
//! cloud). The radiation solves each once more and writes the fluxes; nothing is fed back.
//!
//! Memory of the convective rain (`conv_rain_memory = "3h"`, off by default; **experimental, not
//! accepted**, docs/plans/showers-design.md, part A6): the convective fraction of layer k comes
//! from a remembered rain P̄_k in place of the rain of the step. After convection
//! P̄_k ← P̄_k + (w_k P − P̄_k)(1 − exp(−Δt/T)), w_k the share of the layer that convects (1 below the
//! top, `conv_top_share` in the top layer, 0 above), Δt the model step in either time scheme, and
//! c_c,k = the law above of P̄_k. T = 3 h is the averaging time of the rain in Slingo (1987, QJRMS
//! 113, p. 904); the form with a memory at every level is that of the Met Office GA8 (Willett et
//! al. 2026, doi:10.5194/gmd-19-1473-2026, eq. 5). The P̄_k follow the four blocks of the cloud memory (the
//! fourth is 0 without `cre_split`) and so are in the restart; a restart without them starts at
//! P̄ = 0. `cc_conv` (with `cre_split`) is then the largest c_c,k of the column.

mod config;
mod low;

pub(crate) use config::diagnostic_clouds;
pub use config::{CLOUD_KEYS, R_LIQUID_DEFAULT};

use super::column::{ColumnCtx, ColumnScheme, ColumnState, SurfaceExchange, Workspace};
use super::condensation::Condensable;
use crate::planet::Planet;

/// Extra memory of the convective-cloud probe for `l` levels, after the four blocks:
/// `[mean rain | last top | without convective cloud (3·L) | from the mean rain (3·L)]`.
pub const fn probe_len(l: usize) -> usize {
    2 + 6 * l
}

#[derive(Debug, Clone)]
pub struct DiagnosticClouds {
    pub cond: Condensable,
    /// Critical relative humidity near the surface and aloft, and the profile exponent.
    pub rh_crit_surface: f64,
    pub rh_crit_upper: f64,
    pub rh_crit_exponent: f64,
    /// Convective cover coefficient b and cap c_max.
    pub conv_coef: f64,
    pub conv_max: f64,
    /// In-cloud water as a fraction β of q_sat, capped at `water_max` \[kg kg⁻¹\].
    pub water_ratio: f64,
    pub water_max: f64,
    /// No clouds at σ below this.
    pub sigma_min: f64,
    /// Freeze-dry humidity scale q_fd \[kg kg⁻¹\] (0 = off), minimum factor and the pressure
    /// \[Pa\] at and below which (p ≥ p_fd) it applies to the RH cloud (CAM `premib`).
    pub freeze_dry_q: f64,
    pub freeze_dry_min: f64,
    pub freeze_dry_pressure: f64,
    /// Diagnostic split of the cloud radiative effect into stratiform and convective parts.
    pub cre_split: bool,
    /// With `cre_split`: σ at and below which the extra call drops the stratiform cloud
    /// instead of the convective cloud (0 = off, the convective split).
    pub cre_split_low_sigma: f64,
    /// Diagnostic probe of the convective cloud (module doc): weight of the newest step in the
    /// running mean of the convective rain (0 = off).
    pub conv_probe: f64,
    /// Memory of the convective rain (module docs): the weight 1 − exp(−Δt/T) of a step, 0 = off.
    pub conv_rain_memory: f64,
    /// Low cloud: the RH scheme of P4 or the gated RH cloud plus the stability stratus.
    pub low_cloud: LowCloud,
    /// "slingo_lts": σ at and below which the Slingo (1987) eq. (7) gate applies; ω
    /// \[Pa s⁻¹\] of full ascent in eq. (7).
    pub low_sigma: f64,
    pub low_omega: f64,
    /// "slingo_lts": the stratus is placed in the most stable pair of levels below this
    /// pressure \[Pa\] (CAM `premib`).
    pub inv_pressure: f64,
    /// "slingo_lts": slope \[K⁻¹\] and intercept of the stratus law (Klein & Hartmann 1993
    /// as coded in CAM).
    pub lts_slope: f64,
    pub lts_intercept: f64,
    /// Physical thickness H \[m\] of low stratiform cloud (0 = off) and the pressure \[Pa\]
    /// below which (p > bound) a layer counts as low; see [`Self::cap_low_water`].
    pub low_thickness: f64,
    pub low_thickness_pressure: f64,
}

/// Low-cloud treatment of [`DiagnosticClouds`].
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LowCloud {
    /// The Sundqvist RH cloud at every level (the P4 scheme).
    Rh,
    /// Slingo's suppressed RH cloud plus the lower-tropospheric-stability stratus law
    /// (Klein & Hartmann 1993) in place of his inversion cloud.
    SlingoLts,
}

/// The pressure \[Pa\] at which the knobs hold as given: 1 bar.
pub const P_KNOBS: f64 = 1.0e5;

/// s = p₀ / 1 bar, with p₀ the planet's reference surface pressure ([`Planet::p0`], not the
/// local surface pressure): the factor by which the pressure knobs are multiplied and the
/// per-kg-of-air knobs divided (module doc, "Other surface pressures"). Exactly 1.0 for
/// p₀ = 1e5 Pa, so Earth is bitwise unchanged.
pub fn pressure_ratio(planet: &Planet) -> f64 {
    planet.p0 / P_KNOBS
}

impl DiagnosticClouds {
    /// The defaults. The seven knobs below `cond` (and `lts_intercept`) are x81 of the Earth
    /// retuning with both shortwave keys (question 56; owner, 2026-12-18, answer to checkpoint 4;
    /// `docs/tuning.md`), written as the gate run read them from its case file, so the defaults
    /// reproduce that run bit for bit. Before: the P5 freeze (x889, 2026-12-03).
    pub fn new(cond: Condensable) -> Self {
        DiagnosticClouds {
            cond,
            rh_crit_surface: 0.9473738955755964,
            rh_crit_upper: 0.8761819654197203,
            rh_crit_exponent: 4.0,
            conv_coef: 0.18579130170456581,
            conv_max: 0.5243114218124721,
            water_ratio: 0.04057426202681413,
            water_max: 0.00011013853443072603,
            sigma_min: 0.1,
            freeze_dry_q: 3e-3,
            freeze_dry_min: 0.15,
            freeze_dry_pressure: 75000.0,
            cre_split: false,
            cre_split_low_sigma: 0.0,
            conv_probe: 0.0,
            conv_rain_memory: 0.0,
            low_cloud: LowCloud::SlingoLts,
            low_sigma: 0.8,
            low_omega: 0.1,
            inv_pressure: 75000.0,
            lts_slope: 0.057,
            lts_intercept: -0.5976315328184689,
            low_thickness: 320.0,
            low_thickness_pressure: 68000.0,
        }
    }

    /// The defaults before the P5 freeze (2026-12-02): the values the column tests were
    /// written against (RH low cloud, no thickness cap, the P4 knobs).
    #[cfg(test)]
    pub(crate) fn p4_reference(cond: Condensable) -> Self {
        DiagnosticClouds {
            rh_crit_surface: 0.95,
            rh_crit_upper: 0.9,
            conv_coef: 0.125,
            conv_max: 0.8,
            water_ratio: 0.03,
            water_max: 5e-4,
            low_cloud: LowCloud::Rh,
            lts_intercept: -0.5573,
            low_thickness: 0.0,
            ..Self::new(cond)
        }
    }

    /// Critical relative humidity at σ.
    pub fn rh_crit(&self, sigma: f64) -> f64 {
        let x = (1.0 - sigma.max(1e-6).powf(-self.rh_crit_exponent)).exp();
        self.rh_crit_upper + (self.rh_crit_surface - self.rh_crit_upper) * x
    }

    /// Stratiform fraction for relative humidity `rh` with critical value `rc`.
    pub fn stratiform(rh: f64, rc: f64) -> f64 {
        if rh <= rc {
            0.0
        } else if rh >= 1.0 {
            1.0
        } else {
            1.0 - ((1.0 - rh) / (1.0 - rc)).sqrt()
        }
    }

    /// Freeze-dry factor for specific humidity `q` at pressure `p` \[Pa\] on a planet with
    /// pressure ratio `s` ([`pressure_ratio`]): 1 when off or above s·p_fd, else
    /// q / (q_fd / s) clamped to [f_min, 1].
    pub fn freeze_dry(&self, q: f64, p: f64, s: f64) -> f64 {
        if self.freeze_dry_q <= 0.0 || p < self.freeze_dry_pressure * s {
            1.0
        } else {
            (q / (self.freeze_dry_q / s)).clamp(self.freeze_dry_min, 1.0)
        }
    }

    /// Convective fraction for precipitation `p` \[kg m⁻² s⁻¹\].
    pub fn convective(&self, p: f64) -> f64 {
        if p <= 0.0 {
            return 0.0;
        }
        (self.conv_coef * (1.0 + p * 86400.0).ln()).min(self.conv_max)
    }

    /// Physical thickness of low stratiform cloud (P4 question 13, owner decision after the v4
    /// analysis, 2026-11-29; off unless `low_thickness` > 0).
    ///
    /// The defect it removes: the in-cloud water path of a layer is r Δp / g, so a stratus
    /// that fills one model layer carries water in proportion to the layer's thickness (at L26
    /// the 744–831 hPa layer is about 0.9 km deep; splitting it in two halves the water of a
    /// stratus that fills one half; `docs/progress.md`, 2026-11-27).
    ///
    /// Source of H: Wood, R., 2012: Stratocumulus clouds. Mon. Wea. Rev. 140, 2373–2423,
    /// p. 2378 (read from the author's copy of the published PDF): field studies (his
    /// Fig. 5b) show "the majority of cases showing thicknesses from 200–500 m, a median
    /// value of 320 m, and a tendency for thicker clouds (median 420 m) in mid- and high
    /// latitudes"; satellite adiabatic estimates "200–300 m over most of the cold subtropical
    /// eastern oceans to 400 m or more over the midlatitude oceans and continents"; "200 < h
    /// < 400 m almost everywhere". Default when on: the median, 320 m (one value at all
    /// latitudes, P-4).
    ///
    /// Rule: a deck is a maximal run of adjacent layers with p_k > `low_thickness_pressure`
    /// (680 hPa, the low-cloud class of ISCCP and CALIPSO-GOCCP used for the P4 comparisons)
    /// and a stratiform fraction c_s > 0 (the RH cloud after freeze-dry, or the stability
    /// stratus where it is larger). Its depth D = Σ Δz_k with
    /// Δz_k = (R T_k / g) ln(p_{k+1/2} / p_{k−1/2}) (dry, hydrostatic). The deck keeps the
    /// fraction f = min(1, H / D) of its water: a deck H thick carries the water of r over H,
    /// whatever the layers. In a layer that also holds convective cloud c_v, only the
    /// stratiform share of the cover, c_s (1 − c_v) / c, is thinned:
    /// w_k ← w_k (1 − (1 − f) c_s (1 − c_v) / c). Mid and high cloud, the convective cloud
    /// and the cover are unchanged.
    ///
    /// A deck whose top layer has a layer with stratiform cloud directly above it, at
    /// p ≤ `low_thickness_pressure`, is not capped: it is the lower part of a deep (frontal)
    /// stratiform cloud, not a boundary-layer deck (P5 first item 3, 2026-12-01).
    ///
    /// On entry `m` holds the fraction in block 0, the in-cloud water w_k in block 1 and the
    /// stratiform share of low layers (0 elsewhere) in block 2; on exit the usual
    /// `[fraction | liquid | ice]` memory. Returns Σ c_k w_k (the grid-mean path).
    fn cap_low_water(&self, ctx: &ColumnCtx, t: &[f64], m: &mut [f64]) -> f64 {
        let l = t.len();
        let r_g = ctx.planet.gas_constant / ctx.planet.gravity;
        let dz = |k: usize| r_g * t[k] * (ctx.p_half[k + 1] / ctx.p_half[k]).ln();
        let mut k = 0;
        while k < l {
            if m[2 * l + k] <= 0.0 {
                k += 1;
                continue;
            }
            let (mut k1, mut depth) = (k, dz(k));
            while k1 + 1 < l && m[2 * l + k1 + 1] > 0.0 {
                k1 += 1;
                depth += dz(k1);
            }
            let deep = k > 0 && m[2 * l + k - 1] < 0.0;
            let f = if deep {
                1.0
            } else {
                (self.low_thickness / depth).min(1.0)
            };
            for j in k..=k1 {
                m[l + j] *= 1.0 - (1.0 - f) * m[2 * l + j];
            }
            k = k1 + 1;
        }
        let mut path = 0.0;
        for k in 0..l {
            let (c, w) = (m[k], m[l + k]);
            if c <= 0.0 {
                m[2 * l + k] = 0.0;
                continue;
            }
            let fi = self.cond.ice_fraction(t[k]);
            m[l + k] = (1.0 - fi) * w;
            m[2 * l + k] = fi * w;
            path += c * w;
        }
        path
    }

    /// The clouds of the column for the convective fraction `conv` of each layer, into `m`
    /// (`[frac | liquid | ice]`, and the split fraction when `m` holds a fourth block). Returns
    /// the grid-mean water path and the in-cloud path of the convective layers.
    fn diagnose(
        &self,
        ctx: &ColumnCtx,
        st: &ColumnState,
        q: &[f64],
        inv: Option<(usize, f64, f64)>,
        conv: impl Fn(usize) -> f64,
        m: &mut [f64],
    ) -> (f64, f64) {
        let l = st.nlev;
        let split = m.len() >= 4 * l;
        let (planet, g) = (ctx.planet, ctx.planet.gravity);
        let (mut path, mut conv_path) = (0.0, 0.0);
        let thick = self.low_thickness > 0.0;
        let s = pressure_ratio(planet);
        let (water_max, low_bound) = (self.water_max / s, self.low_thickness_pressure * s);
        for k in 0..l {
            if ctx.sigma[k] < self.sigma_min {
                continue;
            }
            let qs = self.cond.qsat(planet, st.t[k], ctx.p[k]);
            let cv = if k + 1 < l { conv(k) } else { 0.0 };
            let cs = self.layer_cloud(ctx, qs, q[k], k, inv);
            let c = 1.0 - (1.0 - cs) * (1.0 - cv);
            if c <= 0.0 {
                continue;
            }
            let w = (self.water_ratio * qs).min(water_max) * ctx.dp[k] / g;
            if split {
                m[3 * l + k] = self.split_fraction(ctx.sigma[k], cs, cv, c);
                if cv > 0.0 {
                    conv_path += w;
                }
            }
            m[k] = c;
            if thick {
                // provisional: water and the stratiform share, split by `cap_low_water`
                m[l + k] = w;
                if ctx.p[k] > low_bound {
                    m[2 * l + k] = cs * (1.0 - cv) / c;
                } else if cs > 0.0 {
                    m[2 * l + k] = -1.0; // marks stratiform cloud above the low bound
                }
                continue;
            }
            let fi = self.cond.ice_fraction(st.t[k]);
            m[l + k] = (1.0 - fi) * w;
            m[2 * l + k] = fi * w;
            path += c * w;
        }
        if thick {
            path = self.cap_low_water(ctx, &st.t, m);
        }
        (path, conv_path)
    }

    /// Fourth-block fraction of a layer at `sigma` with stratiform fraction `cs`, convective
    /// fraction `cv` and total `c`: the stratiform-only cover, or with `cre_split_low_sigma`
    /// the cover without stratiform cloud at and below that σ.
    fn split_fraction(&self, sigma: f64, cs: f64, cv: f64, c: f64) -> f64 {
        if self.cre_split_low_sigma <= 0.0 {
            cs
        } else if sigma >= self.cre_split_low_sigma {
            cv
        } else {
            c
        }
    }
}

impl ColumnScheme for DiagnosticClouds {
    fn name(&self) -> &'static str {
        "diagnostic_clouds"
    }
    fn diagnostics(&self) -> &'static [&'static str] {
        match (self.cre_split, self.low_cloud) {
            (false, LowCloud::Rh) => &["clwvi"],
            (true, LowCloud::Rh) => &["clwvi", "cc_conv", "cwp_conv"],
            (false, LowCloud::SlingoLts) => &["clwvi", "cl_lts", "lts"],
            (true, LowCloud::SlingoLts) => &["clwvi", "cc_conv", "cwp_conv", "cl_lts", "lts"],
        }
    }
    fn needs_omega(&self) -> bool {
        self.low_cloud != LowCloud::Rh
    }
    fn memory(&self, nlev: usize) -> usize {
        if self.conv_probe > 0.0 {
            4 * nlev + probe_len(nlev)
        } else if self.conv_rain_memory > 0.0 {
            5 * nlev
        } else if self.cre_split {
            4 * nlev
        } else {
            3 * nlev
        }
    }
    fn apply(
        &self,
        ctx: &ColumnCtx,
        st: &mut ColumnState,
        sfc: &mut SurfaceExchange,
        diag: &mut [f64],
        _work: &mut Workspace,
    ) {
        let l = st.nlev;
        let m = &mut sfc.cloud;
        // the probe's running mean, before the memory is cleared
        let probe = self.conv_probe > 0.0;
        let old = match probe && m.len() == self.memory(l) {
            true => (m[4 * l], m[4 * l + 1]),
            false => (0.0, l as f64),
        };
        // the remembered rain, with this step's
        let remember = self.conv_rain_memory > 0.0;
        let mut rain = Vec::new();
        if remember {
            rain = match m.len() == self.memory(l) {
                true => m[4 * l..].to_vec(),
                false => vec![0.0; l],
            };
            for (k, x) in rain.iter_mut().enumerate() {
                let now = match k.cmp(&st.conv_top) {
                    std::cmp::Ordering::Less => 0.0,
                    std::cmp::Ordering::Equal => st.conv_top_share * st.conv_precip,
                    std::cmp::Ordering::Greater => st.conv_precip,
                };
                *x += self.conv_rain_memory * (now - *x);
            }
        }
        m.clear();
        m.resize(self.memory(l), 0.0);
        if remember {
            m[4 * l..].copy_from_slice(&rain);
        }
        let Some(q) = st.humidity() else {
            return;
        };
        let mut cc = self.convective(st.conv_precip);
        let inv = self.column_inversion(ctx, st, q, &sfc.tiles);
        let blocks = if self.cre_split { 4 * l } else { 3 * l };
        let (m, extra) = m.split_at_mut(blocks);
        // the same fraction from the level `top` down
        let tower = |cc: f64, top: usize| move |k: usize| if k >= top { cc } else { 0.0 };
        let (path, conv_path) = if remember {
            let cover: Vec<f64> = rain.iter().map(|&p| self.convective(p)).collect();
            cc = cover[..l - 1].iter().fold(0.0, |a, &b| a.max(b));
            self.diagnose(ctx, st, q, inv, |k| cover[k], m)
        } else {
            self.diagnose(ctx, st, q, inv, tower(cc, st.conv_top), m)
        };
        if probe {
            let mean = old.0 + self.conv_probe * (st.conv_precip - old.0);
            let top = if st.conv_top < l {
                st.conv_top
            } else {
                old.1 as usize
            };
            (extra[0], extra[1]) = (mean, top as f64);
            let (none, smooth) = extra[2..].split_at_mut(3 * l);
            self.diagnose(ctx, st, q, inv, |_| 0.0, none);
            self.diagnose(ctx, st, q, inv, tower(self.convective(mean), top), smooth);
        }
        diag[0] += path;
        if self.cre_split && conv_path > 0.0 {
            diag[1] += cc;
            diag[2] += conv_path;
        }
        self.inversion_diag(inv, diag);
    }
}

#[cfg(test)]
mod tests;
#[cfg(test)]
mod tests_lts;
#[cfg(test)]
mod tests_p5;
#[cfg(test)]
mod tests_pressure;
#[cfg(test)]
mod tests_rain_memory;
#[cfg(test)]
mod tests_thick;
