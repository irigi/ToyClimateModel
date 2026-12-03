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
//! Convective cloud geometry, `convective` = "column" (default, the P4 scheme) or "anvil":
//! see [`anvil`]. Low cloud, `low_cloud` = "rh" (default, the P4 scheme), "slingo" or "slingo_lts": see
//! [`low`].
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

mod anvil;
mod config;
mod low;

pub(crate) use config::diagnostic_clouds;
pub use config::CLOUD_KEYS;

use super::column::{ColumnCtx, ColumnScheme, ColumnState, SurfaceExchange, Workspace};
use super::condensation::Condensable;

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
    /// Convective cloud geometry.
    pub convective: ConvectiveCloud,
    /// "anvil": share of C_c in the full-depth core, σ of the top above which convection is
    /// deep, σ at and below which the shallow remainder sits, anvil in-cloud water content
    /// \[kg m⁻³\], cap of the convective in-cloud water path \[kg m⁻²\].
    pub core_share: f64,
    pub deep_sigma: f64,
    pub shallow_sigma: f64,
    pub anvil_water: f64,
    pub conv_water_path: f64,
    /// Low cloud: the RH scheme of P4 or Slingo (1987) eqs. (5)–(9).
    pub low_cloud: LowCloud,
    /// "slingo": σ at and below which eqs. (6)–(7) apply; the RH law there; its threshold;
    /// ω \[Pa s⁻¹\] of full ascent in eq. (7).
    pub low_sigma: f64,
    pub low_rh: LowRh,
    pub low_rh_crit: f64,
    pub low_omega: f64,
    /// Diagnostic switch (P4 question 13, owner decision after step A, 2026-11-26): false
    /// drops the eq. (7) subsidence gate (factor 1 at every ω); default true.
    pub low_gate: bool,
    /// "slingo": inversion search below this pressure \[Pa\]; eq. (8) slope \[hPa K⁻¹\] and
    /// offset.
    pub inv_pressure: f64,
    pub inv_slope: f64,
    pub inv_offset: f64,
    /// "slingo_lts": slope \[K⁻¹\] and intercept of the stratus law (Klein & Hartmann 1993
    /// as coded in CAM).
    pub lts_slope: f64,
    pub lts_intercept: f64,
    /// "slingo_lts": where θ of the upper level is taken (see [`LtsLevel`]).
    pub lts_level: LtsLevel,
    /// Physical thickness H \[m\] of low stratiform cloud (0 = off) and the pressure \[Pa\]
    /// below which (p > bound) a layer counts as low; see [`Self::cap_low_water`].
    pub low_thickness: f64,
    pub low_thickness_pressure: f64,
    /// Whether a low deck whose top layer has stratiform cloud directly above it (p ≤
    /// `low_thickness_pressure`) is exempt from the thickness cap (see [`DeepDeck`]).
    pub low_thickness_deep: DeepDeck,
}

/// Upper level of the stability of `low_cloud = "slingo_lts"`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LtsLevel {
    /// θ at 700 hPa, T interpolated linearly in ln p (Klein & Hartmann 1993, eq. 1).
    P700,
    /// θ of the level with σ nearest 0.7 (the P4 form, CAM's "level nearest 700 hPa").
    Sigma07,
}

/// Treatment of a low stratiform deck that continues above `low_thickness_pressure`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DeepDeck {
    /// Exempt: deep stratiform (frontal) cloud is not a boundary-layer deck (P5 first item 3).
    Exempt,
    /// Capped like any other deck (the P4 form of 2026-12-01).
    Cap,
}

/// Low-cloud treatment of [`DiagnosticClouds`].
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LowCloud {
    /// The Sundqvist RH cloud at every level (the P4 scheme).
    Rh,
    /// Slingo (1987): RH cloud suppressed under subsidence, plus inversion cloud.
    Slingo,
    /// Slingo's suppressed RH cloud plus the lower-tropospheric-stability stratus law
    /// (Klein & Hartmann 1993) in place of his inversion cloud.
    SlingoLts,
}

/// RH law of the Slingo low cloud C_L'.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LowRh {
    /// Slingo's eq. (6) with RH_e (eq. 5).
    Slingo,
    /// This scheme's Sundqvist fraction with RH_c(σ).
    Sundqvist,
}

/// Convective cloud geometry of [`DiagnosticClouds`].
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ConvectiveCloud {
    /// C_c over the whole convecting depth with β q_sat in-cloud water (the P4 scheme).
    Column,
    /// Slingo (1987): core + low-level shallow part + anvil at the top, capped water path.
    Anvil,
}

impl DiagnosticClouds {
    pub fn new(cond: Condensable) -> Self {
        DiagnosticClouds {
            cond,
            rh_crit_surface: 0.8236,
            rh_crit_upper: 0.7941,
            rh_crit_exponent: 4.0,
            conv_coef: 0.1619,
            conv_max: 0.4404,
            water_ratio: 0.0233,
            water_max: 1.1655e-4,
            sigma_min: 0.1,
            freeze_dry_q: 3e-3,
            freeze_dry_min: 0.15,
            freeze_dry_pressure: 75000.0,
            cre_split: false,
            cre_split_low_sigma: 0.0,
            convective: ConvectiveCloud::Column,
            core_share: 0.25,
            deep_sigma: 0.4,
            shallow_sigma: 0.8,
            anvil_water: 3.5e-5,
            conv_water_path: 1.0,
            low_cloud: LowCloud::SlingoLts,
            low_sigma: 0.8,
            low_rh: LowRh::Sundqvist,
            low_rh_crit: 0.8,
            low_omega: 0.1,
            low_gate: true,
            inv_pressure: 75000.0,
            inv_slope: 6.67,
            inv_offset: 0.667,
            lts_slope: 0.057,
            lts_intercept: -0.3655,
            lts_level: LtsLevel::P700,
            low_thickness: 320.0,
            low_thickness_pressure: 68000.0,
            low_thickness_deep: DeepDeck::Exempt,
        }
    }

    /// The defaults before the P5 freeze (2026-12-02): the values the column tests were
    /// written against (RH low cloud with Slingo's RH law, no thickness cap, the P4 knobs).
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
            low_rh: LowRh::Slingo,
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

    /// Freeze-dry factor for specific humidity `q` at pressure `p` \[Pa\] (1 when off or
    /// above p_fd).
    pub fn freeze_dry(&self, q: f64, p: f64) -> f64 {
        if self.freeze_dry_q <= 0.0 || p < self.freeze_dry_pressure {
            1.0
        } else {
            (q / self.freeze_dry_q).clamp(self.freeze_dry_min, 1.0)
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
    /// and a stratiform fraction c_s > 0 (the RH cloud after freeze-dry, or the Slingo /
    /// stability stratus where it is larger). Its depth D = Σ Δz_k with
    /// Δz_k = (R T_k / g) ln(p_{k+1/2} / p_{k−1/2}) (dry, hydrostatic). The deck keeps the
    /// fraction f = min(1, H / D) of its water: a deck H thick carries the water of r over H,
    /// whatever the layers. In a layer that also holds convective cloud c_v, only the
    /// stratiform share of the cover, c_s (1 − c_v) / c, is thinned:
    /// w_k ← w_k (1 − (1 − f) c_s (1 − c_v) / c). Mid and high cloud, the convective cloud
    /// and the cover are unchanged.
    ///
    /// With `low_thickness_deep = "exempt"` (the default since 2026-12-01, P5 first item 3) a
    /// deck whose top layer has a layer with stratiform cloud directly above it, at
    /// p ≤ `low_thickness_pressure`, is not capped: it is the lower part of a deep
    /// (frontal) stratiform cloud, not a boundary-layer deck. `"cap"` is the P4 form.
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
            let f = if deep && self.low_thickness_deep == DeepDeck::Exempt {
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
            (false, LowCloud::Slingo) => &["clwvi", "cl_inv", "inv_dthdp"],
            (true, LowCloud::Slingo) => &["clwvi", "cc_conv", "cwp_conv", "cl_inv", "inv_dthdp"],
            (false, LowCloud::SlingoLts) => &["clwvi", "cl_lts", "lts"],
            (true, LowCloud::SlingoLts) => &["clwvi", "cc_conv", "cwp_conv", "cl_lts", "lts"],
        }
    }
    fn needs_omega(&self) -> bool {
        self.low_cloud != LowCloud::Rh
    }
    fn memory(&self, nlev: usize) -> usize {
        if self.cre_split {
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
        m.clear();
        m.resize(self.memory(l), 0.0);
        let Some(q) = st.humidity() else {
            return;
        };
        if self.convective == ConvectiveCloud::Anvil {
            self.apply_anvil(ctx, st, q, &sfc.tiles, m, diag);
            return;
        }
        let (planet, g) = (ctx.planet, ctx.planet.gravity);
        let cc = self.convective(st.conv_precip);
        let inv = self.column_inversion(ctx, st, q, &sfc.tiles);
        let (mut path, mut conv_path) = (0.0, 0.0);
        let thick = self.low_thickness > 0.0;
        for k in 0..l {
            if ctx.sigma[k] < self.sigma_min {
                continue;
            }
            let qs = self.cond.qsat(planet, st.t[k], ctx.p[k]);
            let cv = if k >= st.conv_top && k + 1 < l {
                cc
            } else {
                0.0
            };
            let cs = self.layer_cloud(ctx, qs, q[k], k, cv, inv);
            let c = 1.0 - (1.0 - cs) * (1.0 - cv);
            if c <= 0.0 {
                continue;
            }
            let w = (self.water_ratio * qs).min(self.water_max) * ctx.dp[k] / g;
            if self.cre_split {
                m[3 * l + k] = self.split_fraction(ctx.sigma[k], cs, cv, c);
                if cv > 0.0 {
                    conv_path += w;
                }
            }
            m[k] = c;
            if thick {
                // provisional: water and the stratiform share, split by `cap_low_water`
                m[l + k] = w;
                if ctx.p[k] > self.low_thickness_pressure {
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
mod tests_thick;
