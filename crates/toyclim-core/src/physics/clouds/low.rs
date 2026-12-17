//! Low cloud of [`DiagnosticClouds`], `low_cloud = "slingo_lts"` (default since the P5 freeze).
//!
//! The subsidence gate is Slingo, J. M., 1987: The development and verification of a cloud
//! prediction scheme for the ECMWF model. Q. J. R. Meteorol. Soc. 113, 899–927, §2c, p. 906,
//! read from the PDF supplied by the owner. Transcribed: eq. (7) "C_L = 0 if there is
//! subsidence, i.e. ω ≥ 0. There is a linear transition up to a weak ascent:
//! C_L = C_L'(−10.0 ω) for ω ≥ −0.1 where 0.1 Pa s⁻¹ = 3.6 mb h⁻¹. Otherwise C_L = C_L'";
//! Fig. 1: low cloud below about 800 mb; "no cloud is allowed in the lowest model layer".
//! His inversion cloud (eqs. 8–9, `low_cloud = "slingo"`) and his RH law (eqs. 5–6,
//! `low_rh = "slingo"`) were tested in P4 and removed on 2026-12-07 (L26 does not resolve the
//! inversion eq. (8) needs, `tools/inversion_check.py`); the last commit with them is 2e56431.
//!
//! ## `low_cloud = "slingo_lts"`
//!
//! At σ ≥ `low_sigma` (0.8, Fig. 1) the Sundqvist RH cloud with RH_c(σ), multiplied by the
//! eq. (7) factor min(1, max(0, −ω/`low_omega`)) with `low_omega` = 0.1 Pa s⁻¹ (ω of the state
//! the physics sees, [`ColumnCtx::omega`]; no ω, as in the SCM, counts as ω = 0); no RH cloud
//! in the lowest layer; mid and high levels keep the ungated Sundqvist cloud. In place of
//! Slingo's eqs. (8)–(9), the lower-tropospheric-stability stratus law of Klein & Hartmann (1993,
//! J. Climate 6, 1587–1606). **Source of the numbers:** the CAM implementation, ESCOMP/CAM tag
//! `cam_cesm2_2_rel`, `src/physics/cam/cloud_fraction.F90`, subroutine `cldfrc`, and
//! `bld/namelist_files/namelist_defaults_cam.xml` (fetched 2026-11-23), with the same
//! constants quoted on the CESM forum (bb.cgd.ucar.edu thread "parameterization of cloud in
//! CAM3"). The CAM3 technical note (NCAR/TN-464+STR) was not read (UCAR servers refused the
//! download). **The 1993 paper was read on 2026-12-01** from the owner's copy (notes in
//! `docs/papers/klein1993.md`): eq. (1) Δθ = θ(700 mb) − θ(sea-level pressure, surface air
//! temperature); Fig. 13 y = 5.70 x − 55.73 (%, °C), r² 0.884, which is CAM's 0.057 / −0.5573.
//! Code written independently; nothing copied.
//! Transcribed from the CAM source:
//! - strat = min(1, max(0, f_ocn ((θ(k700) − θ_s) · 0.057 − 0.5573))), k700 the level nearest
//!   700 hPa by reference pressure;
//! - θ_s = (SST − Γ φ_s / g)(p₀/p_s)^κ, Γ = 6.5 K km⁻¹, p₀ = 1000 hPa, only where the ocean
//!   fraction (CAM `ocnfrac`, open ocean without sea ice) exceeds 0.01;
//! - placement: the most stable adjacent pair of levels whose lower level is at p ≥ `premib`
//!   (750 hPa for CAM4 physics; here `inv_pressure`), Δθ/Δp = (θ_lower − θ_upper)/(p_lower −
//!   p_upper); the stratus goes into the lower level of that pair as
//!   min(strat, max(RH_k, RH_{k+1})) and combines with the RH cloud of that layer by maximum.
//! - **Stated deviation (owner decision (A), 2026-11-23):** CAM only forms the stratus where
//!   that most stable Δθ/Δp is below −0.125 K/hPa (and then tries the surface pair). The
//!   trigger is omitted, because L26 does not resolve layer inversions (same argument as for
//!   eq. 8): with it the decks get 0.09–0.37, without it 0.36–0.68 (`tools/lts_check.py`).
//!   Without the trigger a level pair always exists over the ocean, so the surface pair is
//!   never needed and is not coded. CAM caps with the RH already reduced for its convective
//!   cloud; here the plain RH q/q_sat.
//!
//! Here: f_ocn = the area fraction of the `Ocean` tiles of the cell and SST their
//! area-weighted skin temperature (no tiles: no stratus; the paper uses the surface air
//! temperature, 0.5–1 K cooler over the decks: a stated deviation, kept as in CAM; confirmed
//! by the owner's ruling 3 of 2026-12-02).
//! θ(700): T interpolated linearly in ln p to 700 hPa, as the paper defines it (since
//! 2026-12-01, P5 first item 1; the P4 form, the level with σ nearest 0.7, was removed on
//! 2026-12-07).
//! Knobs `lts_slope` (0.057 K⁻¹) and `lts_intercept` (−0.5573); `lts_slope = 0` leaves the
//! gated RH cloud alone (the "gate only" diagnostic variant). Freeze-dry multiplies the
//! RH cloud only, not the stratus (as CAM; corrected 2026-11-26); σ_min is unchanged.
//! Diagnostics `cl_lts` (the stratus placed, after the RH cap) and `lts` (θ(700 hPa) − θ_s \[K\], 0 without open ocean).

use super::{pressure_ratio, DiagnosticClouds, LowCloud, P_KNOBS};
use crate::physics::column::{ColumnCtx, ColumnState};
use crate::planet::Planet;
use crate::surface::{Tile, TileKind};

/// Lapse rate of the θ_s height correction \[K m⁻¹\] (CAM `lapse`, U.S. Standard Atmosphere).
const LTS_LAPSE: f64 = 6.5e-3;
/// Upper level of the stability, 700 hPa \[Pa\] (Klein & Hartmann 1993, eq. 1); × s.
const LTS_P: f64 = 70000.0;
/// σ of the start (cloud base) and of the top of the neutral rise N (module doc).
const N_SIGMA_BASE: f64 = 0.95;
const N_SIGMA_TOP: f64 = 0.7;

impl DiagnosticClouds {
    /// N(T_s, P): the rise of potential temperature \[K\] from the surface to σ 0.7 in
    /// convecting air over a sea at `ts` \[K\] under a surface pressure `p` \[Pa\], dry from
    /// T_s to σ 0.95 and moist-adiabatic above, in one midpoint step (module doc, "Other
    /// surface pressures"; `docs/plans/low-cloud-pressure.md` §3):
    ///
    /// T₀ = T_s s₀^κ, T_m = T₀ (s_m/s₀)^(κ Γ(T₀, s₀ P)), N = T₀ (s₁/s₀)^(κ Γ(T_m, s_m P)) s₁^(−κ) − T_s,
    /// s₀ = 0.95, s₁ = 0.7, s_m = √(s₀ s₁), with Γ(T, p) = (1 + L q/(R T)) / (1 + L² q/(c_p R_v T²)),
    /// q = q_sat(T, p): d ln T / d ln p of the moist adiabat over that of the dry one (Wood &
    /// Bretherton 2006, eq. 5, divided by g/c_p). The planet's R, c_p and the condensable's L,
    /// R_v and q_sat in both calls, so the difference N(T_s, p₀) − N(T_s, 1 bar) concerns the
    /// pressure alone.
    pub fn neutral_rise(&self, planet: &Planet, ts: f64, p: f64) -> f64 {
        let kappa = planet.kappa();
        let (r, cp) = (planet.gas_constant, planet.cp);
        let (lv, rv) = (self.cond.latent_heat, self.cond.r_vapor);
        let gamma = |t: f64, p: f64| {
            let q = self.cond.qsat(planet, t, p);
            (1.0 + lv * q / (r * t)) / (1.0 + lv * lv * q / (cp * rv * t * t))
        };
        let (s0, s1) = (N_SIGMA_BASE, N_SIGMA_TOP);
        let sm = (s0 * s1).sqrt();
        let t0 = ts * s0.powf(kappa);
        let tm = t0 * (sm / s0).powf(kappa * gamma(t0, s0 * p));
        t0 * (s1 / s0).powf(kappa * gamma(tm, sm * p)) * s1.powf(-kappa) - ts
    }

    /// Slingo (1987) eq. (7) factor for ω \[Pa s⁻¹\]: 0 under subsidence (ω ≥ 0), linear to 1
    /// at ω = −`low_omega`.
    pub fn omega_factor(&self, omega: f64) -> f64 {
        (-omega / self.low_omega).clamp(0.0, 1.0)
    }

    /// Lower-tropospheric-stability stratus of a column ("slingo_lts", see the module
    /// documentation): (level, fraction after the RH cap, LTS \[K\]) or `None` without open
    /// ocean or without a qualifying pair of levels.
    pub fn lts_stratus(
        &self,
        ctx: &ColumnCtx,
        t: &[f64],
        q: &[f64],
        tiles: &[Tile],
    ) -> Option<(usize, f64, f64)> {
        let (mut f_ocn, mut sst) = (0.0, 0.0);
        for tile in tiles.iter().filter(|t| t.kind == TileKind::Ocean) {
            f_ocn += tile.frac;
            sst += tile.frac * tile.ts;
        }
        if f_ocn <= 0.01 {
            return None;
        }
        sst /= f_ocn;
        let l = t.len();
        let kappa = ctx.planet.kappa();
        // other surface pressures (module doc): levels and the θ reference follow s = p₀ / 1 bar
        let s = pressure_ratio(ctx.planet);
        let (p_ref, p_700, p_inv) = (P_KNOBS * s, LTS_P * s, self.inv_pressure * s);
        let theta = |k: usize| t[k] * (p_ref / ctx.p[k]).powf(kappa);
        let theta_s =
            (sst - LTS_LAPSE * ctx.phis / ctx.planet.gravity) * (p_ref / ctx.ps).powf(kappa);
        // T interpolated linearly in ln p to 700 hPa (× s), then θ (Klein & Hartmann 1993
        // eq. 1: θ at 700 mb); no stratus if that level is not inside the column
        let k = (1..l).find(|&k| ctx.p[k - 1] < p_700 && ctx.p[k] >= p_700)?;
        let x = (p_700 / ctx.p[k - 1]).ln() / (ctx.p[k] / ctx.p[k - 1]).ln();
        let t700 = t[k - 1] + (t[k] - t[k - 1]) * x;
        let theta700 = t700 * (p_ref / p_700).powf(kappa);
        let mut lts = theta700 - theta_s;
        if s != 1.0 {
            // the change of the neutral (moist-adiabatic) rise with pressure; at s = 1 it is
            // N − N = 0 exactly, so the branch is skipped without changing a bit
            lts -= self.neutral_rise(ctx.planet, sst, ctx.planet.p0)
                - self.neutral_rise(ctx.planet, sst, P_KNOBS);
        }
        let strat = (f_ocn * (self.lts_slope * lts + self.lts_intercept)).clamp(0.0, 1.0);
        let mut best: Option<(usize, f64)> = None;
        for k in 1..l {
            if ctx.p[k] < p_inv {
                continue;
            }
            let ds = (theta(k) - theta(k - 1)) / (ctx.p[k] - ctx.p[k - 1]);
            if best.is_none_or(|(_, b)| ds < b) {
                best = Some((k, ds));
            }
        }
        let (k, _) = best?;
        let rh = |k: usize| q[k] / self.cond.qsat(ctx.planet, t[k], ctx.p[k]);
        // CAM cldfrc caps with "both layers below the inversion" (k and k+1), not the pair
        let cap = rh(k).max(rh((k + 1).min(l - 1)));
        Some((k, strat.min(cap).max(0.0), lts))
    }

    /// Stratiform fraction of level k with q_sat `qs`, humidity `q` and the column's stability
    /// stratus `inv`. Freeze-dry multiplies the RH cloud only, before the stratus is combined
    /// with it (as CAM `cldfrc`).
    pub(super) fn layer_cloud(
        &self,
        ctx: &ColumnCtx,
        qs: f64,
        q: f64,
        k: usize,
        inv: Option<(usize, f64, f64)>,
    ) -> f64 {
        let sigma = ctx.sigma[k];
        let fd = self.freeze_dry(q, ctx.p[k], pressure_ratio(ctx.planet));
        if self.low_cloud == LowCloud::Rh {
            return Self::stratiform(q / qs, self.rh_crit(sigma)) * fd;
        }
        let mut c = if k + 1 == ctx.sigma.len() {
            0.0 // Slingo: no RH cloud in the lowest model layer
        } else if sigma >= self.low_sigma {
            Self::stratiform(q / qs, self.rh_crit(sigma))
                * self.omega_factor(ctx.omega.get(k).copied().unwrap_or(0.0))
        } else {
            Self::stratiform(q / qs, self.rh_crit(sigma))
        } * fd;
        if let Some((kb, ci, _)) = inv {
            if kb == k {
                c = c.max(ci);
            }
        }
        c
    }

    /// The column's extra low cloud (level, fraction, LTS): the stability stratus.
    pub(super) fn column_inversion(
        &self,
        ctx: &ColumnCtx,
        st: &ColumnState,
        q: &[f64],
        tiles: &[Tile],
    ) -> Option<(usize, f64, f64)> {
        match self.low_cloud {
            LowCloud::Rh => None,
            LowCloud::SlingoLts => self.lts_stratus(ctx, &st.t, q, tiles),
        }
    }

    /// Write the diagnostics of the stability stratus (`cl_lts`, `lts`).
    pub(super) fn inversion_diag(&self, inv: Option<(usize, f64, f64)>, diag: &mut [f64]) {
        if self.low_cloud != LowCloud::Rh {
            let i = if self.cre_split { 3 } else { 1 };
            if let Some((_, ci, s)) = inv {
                diag[i] += ci;
                diag[i + 1] += s;
            }
        }
    }
}
