//! Convection: dry convective adjustment and simplified Betts–Miller moist convection.

use super::column::{ColumnCtx, ColumnScheme, ColumnState, SurfaceExchange, Workspace};
use super::condensation::Condensable;
use crate::planet::Planet;

/// Dry convective adjustment (SPEC.md §9.4.3): wherever the provisional profile is
/// statically unstable (potential temperature decreasing with height between adjacent
/// layers), the pair is mixed to a common potential temperature that conserves the
/// enthalpy Σ c_p T Δp. Repeated sweeps until the column is stable to 1e-9 K. Only T is
/// adjusted (Manabe-type adjustment); q and momentum are left to the other schemes.
/// Diagnostic `dry_adj_heat`: column-integrated heating moved by the adjustment \[W m⁻²\]
/// (sum of |c_p ΔT| Δp/g / Δt_p, zero when the column was stable).
pub struct DryAdjustment {
    /// Maximum number of sweeps.
    pub max_sweeps: usize,
}

impl Default for DryAdjustment {
    fn default() -> Self {
        DryAdjustment { max_sweeps: 500 }
    }
}

impl ColumnScheme for DryAdjustment {
    fn name(&self) -> &'static str {
        "dry_adjustment"
    }
    fn diagnostics(&self) -> &'static [&'static str] {
        &["dry_adj_heat"]
    }
    fn apply(
        &self,
        ctx: &ColumnCtx,
        st: &mut ColumnState,
        _sfc: &mut SurfaceExchange,
        diag: &mut [f64],
        work: &mut Workspace,
    ) {
        let l = st.nlev;
        let kappa = ctx.planet.kappa();
        let [pi, t, ..] = &mut work.buf;
        for k in 0..l {
            pi[k] = (ctx.p[k] / ctx.ps).powf(kappa);
            t[k] = st.t[k];
        }
        let mut any = false;
        for _ in 0..self.max_sweeps {
            let mut changed = false;
            for k in (1..l).rev() {
                let (lo, up) = (t[k] / pi[k], t[k - 1] / pi[k - 1]);
                if lo - up > 1e-9 {
                    let (m1, m0) = (ctx.dp[k], ctx.dp[k - 1]);
                    let th = (t[k] * m1 + t[k - 1] * m0) / (pi[k] * m1 + pi[k - 1] * m0);
                    t[k] = th * pi[k];
                    t[k - 1] = th * pi[k - 1];
                    changed = true;
                }
            }
            any |= changed;
            if !changed {
                break;
            }
        }
        if !any {
            return;
        }
        let mut moved = 0.0;
        for k in 0..l {
            moved += (ctx.planet.cp * (t[k] - st.t[k])).abs() * ctx.dp[k] / ctx.planet.gravity;
            st.set_t(k, t[k]);
        }
        diag[0] += moved / ctx.dt;
    }
}

/// Shallow-convection variant of [`SimplifiedBettsMiller`] (Frierson 2007, §2c).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Shallow {
    /// Columns with P_q ≤ 0 are left alone.
    None,
    /// Lowered depth p_shall (eqs. 7–9), the paper's control.
    Shallower,
    /// Full depth, humidity reference scaled (eqs. 10–15).
    Qref,
}

/// Enthalpy closure of deep convection in [`SimplifiedBettsMiller`].
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum DeepClosure {
    /// T_ref shifted by a uniform amount in every deep case (Frierson 2007, eqs. 5–6; the
    /// default): the precipitation is the one of the humidity relaxation, P_q.
    #[default]
    ShiftT,
    /// Where the humidity adjustment outweighs the temperature adjustment (P_q > P_T > 0), the
    /// humidity time scale is lengthened to τ P_q / P_T and T_ref is not shifted, so the
    /// precipitation is P_T; elsewhere as `ShiftT` (O'Gorman & Schneider 2008, J. Climate 21,
    /// p. 3817: "the time scale for the specific humidity adjustment is lengthened so that
    /// enthalpy is conserved at each time step"). Needs P_T > 0 (`deep_requires_pt`).
    LengthenTauQ,
}

/// Where the convecting layer of [`SimplifiedBettsMiller`] ends (key `cloud_top`).
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum CloudTop {
    /// Scan from the ground: the last buoyant level before the first one without buoyancy, once any
    /// buoyancy was found (the default). Whole levels; a rounding error in the stirred air near the
    /// ground can end it (question 320).
    #[default]
    Scan,
    /// The height where the cumulated buoyancy B(p) = ∫ R (T_parcel − T) d ln p from the lowest
    /// level up, inhibition counted, is largest and positive. It is a crossing to negative buoyancy,
    /// found between two levels (T_parcel − T linear in ln p), and the layer that holds it takes
    /// part with its share below the crossing. Reading of Frierson (2007, §2a: the level of zero
    /// buoyancy; P_T > 0 "is equivalent to CAPE + CIN > 0"), eqs. 3–4 with that limit.
    /// **Experimental, not accepted** (docs/plans/showers-design.md, parts A3 and A4).
    MostBuoyancy,
}

/// How a step left [`SimplifiedBettsMiller`], in the order of the tests: the first one that
/// fails counts, so a column that leaves at `Pq` may fail the later ones as well.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Exit {
    /// The parcel is nowhere buoyant (or `keep_lowest` leaves no level to adjust).
    Cape,
    /// P_q ≤ 0: the adjustment would give no rain (whether or not a mixing without rain acted).
    Pq,
    /// P_q > 0 but P_T ≤ 0 (`deep_requires_pt`).
    Pt,
    /// The humidity trigger `bl_trigger_rh` (whether or not the CAPE release acted).
    Rh,
    /// Deep convection ran.
    Ran,
}

/// Simplified Betts–Miller convection (Frierson 2007, J. Atmos. Sci. 64, 1959–1976).
///
/// A parcel from the lowest level is lifted dry-adiabatically to its lifting condensation
/// level and moist-adiabatically above. Where the parcel is buoyant (CAPE > 0), T and q
/// relax towards reference profiles T_ref = T_parcel + ΔT and q_ref = RH_ref q_sat(T_ref)
/// with time scale τ, from the lowest level up to the level of neutral buoyancy.
/// ΔT (uniform in the column) is chosen so the scheme conserves moist enthalpy:
/// ∫ c_p δT dp = −∫ L δq dp ("deep convection" with the energy-conserving closure).
/// Columns where the moisture adjustment would moisten (P_q ≤ 0) get Frierson's (2007,
/// J. Atmos. Sci. 64, 1959–1976, §2c, eqs. 7–9) "shallower" shallow convection when
/// `shallow` is on (his control) and P_T > 0: the top is lowered to the deepest level
/// p_shall where ∫_{p0}^{p_shall} (q − q_ref) dp = 0 (eq. 7; the crossing layer enters with
/// the fraction that makes the integral exactly zero, so the precipitation is identically
/// zero), and T, q relax within that layer with T_ref2 = T_ref − Δk/c_p (eqs. 8–9; with eq. 7
/// this makes the net heating zero). Moisture is moved upward, nothing precipitates. When
/// no such level exists (the lowest layer is already drier than q_ref), nothing is done.
/// The paper's other variant, the "qref" scheme (§2c, eqs. 10–15), keeps the full depth to
/// the level of zero buoyancy and scales the humidity reference by a uniform fraction,
/// q_ref2 = f_q q_ref with f_q = ∫ q dp / ∫ q_ref dp (eqs. 10–13: zero net drying), and shifts
/// T_ref by a uniform amount so that the net heating is zero (eqs. 14–15; the paper's sign
/// convention for Δp is not legible in the copy, the condition "predicted precipitation zero"
/// fixes it). `shallow` none (the default): those columns are left alone (the P1 behaviour).
/// Diagnostics: `precip_conv` \[kg m⁻² s⁻¹\], `cape` \[J/kg\]; indicators (1 in the step,
/// else 0; their time means are frequencies) `conv_active` (deep convection),
/// `conv_skipped` (CAPE > 0 but P_q ≤ 0 and no adjustment) and `conv_shallow` (shallow
/// convection done).
///
/// Deep convection runs for P_q > 0 regardless of P_T (the P1 behaviour), unless
/// `deep_requires_pt` is set: then also P_T > 0 is required, as in the paper (§2a, after
/// eq. 4: "The simplest criterion for deep convection is that both P_T and P_q are
/// positive"; §2b "Deep convection: P_T > 0, P_q > 0"); columns with P_q > 0 and
/// P_T ≤ 0 are then left alone and counted in `conv_skipped`. On by default since the P5
/// freeze (owner decision of 2026-12-02, ruling 2: the configuration validated on Earth is the
/// model default for every world; `docs/tuning.md`).
pub struct SimplifiedBettsMiller {
    pub cond: Condensable,
    /// Relaxation time τ \[s\] (2 h).
    pub tau: f64,
    /// Reference relative humidity (0.7).
    pub rh_ref: f64,
    /// Shallow convection for P_q ≤ 0, P_T > 0 (key `shallow = "shallower" | "qref" |
    /// "none"`; none by default since 2026-11-22, P4 question 13).
    pub shallow: Shallow,
    /// Enthalpy closure of deep convection (key `deep_closure = "shift_t" | "lengthen_tau_q"`,
    /// default "shift_t").
    pub deep_closure: DeepClosure,
    /// Require P_T > 0 for deep convection (key `deep_requires_pt`, default true since the P5 freeze).
    pub deep_requires_pt: bool,
    /// Diagnostic switch (key `keep_lowest`, default 0; P4 question 13, 2026-11-26): deep
    /// convection leaves the lowest `keep_lowest` levels unchanged. The parcel still starts
    /// at the lowest level; P_q, P_T, the energy closure and the relaxation use only the
    /// levels from the top down to the last one above them, so the scheme still conserves
    /// moist enthalpy. Not a published variant; only with `shallow = "none"`.
    pub keep_lowest: usize,
    /// Boundary-layer humidity trigger RH_cnv (key `bl_trigger_rh`, 0 = off; default 0.85 since the
    /// P5 freeze, owner decision of 2026-12-02; knob range 0.80–0.90; P4 question 13, owner decision 2026-11-26). Deep convection runs only
    /// where the layer-mean relative humidity Σ q Δp / Σ q_s(T) Δp exceeds RH_cnv both in the
    /// boundary layer (full levels σ ≥ 0.9) and in the layer above it (0.77 ≤ σ < 0.9);
    /// otherwise the column is left alone and counted in `conv_skipped`. After the SPEEDY
    /// convection trigger (Molteni & Kucharski, "Description of the ICTP AGCM (SPEEDY)
    /// version 41", ICTP, appendix B.2, eq. 8: Q_N > RH_cnv Q_sat,N and Q_N−1 > RH_cnv
    /// Q_sat,N−1, RH_cnv = 0.9 (its table of parameters); SPEEDY's PBL layer N spans
    /// σ 0.9–1 and layer N−1 σ 0.77–0.9, its half levels). SPEEDY's alternative path (eq. 7,
    /// moist static energy of layer N−1 above the saturation value aloft) and its mass-flux
    /// closure are not used: the trigger only gates this scheme's relaxation, which is
    /// otherwise unchanged. Shallow convection (P_q ≤ 0) is not gated.
    pub bl_trigger_rh: f64,
    /// CAPE release (key `release_cape` \[J/kg\], 0 = off, the default; owner ruling on
    /// question 91, 2026-12-17). A column whose CAPE exceeds it, with P_T > 0, in which
    /// neither deep convection (P_q ≤ 0, or the humidity trigger `bl_trigger_rh` failed) nor
    /// the configured shallow convection acts, is mixed by Frierson's "shallower" shallow
    /// convection (see the type's doc comment): no precipitation, column water and moist
    /// enthalpy conserved. Where the trigger failed P_q > 0, and the mixing needs a level
    /// below which the precipitation integral is zero; without one nothing is done.
    /// Counted in the diagnostic `conv_release` (present only with the key on), not in
    /// `conv_shallow` or `conv_skipped`. Why: at 0.3 bar the trigger left columns with CAPE
    /// near 17 000 J/kg to large-scale condensation alone, which grew single-cell storms
    /// until the vertical advection broke its Courant limit (docs/progress.md, 2026-12-17,
    /// question 91). The value 8000 J/kg used in the records is an assumption, not tuned
    /// (ruling 2); whether the release becomes the default, for every planet alike, is
    /// decided after the Earth retuning of questions 53–56 (ruling 3).
    pub release_cape: f64,
    /// Report which way each step left the scheme (key `exit_probe`, default false; diagnostic
    /// only, question 289): 1 in the step, else 0, in `conv_exit_cape`, `conv_exit_pq`,
    /// `conv_exit_pt` and `conv_exit_rh` ([`Exit`]). With `conv_active` they add up to 1.
    pub exit_probe: bool,
    /// The top of the convecting layer (key `cloud_top = "scan" | "most_buoyancy"`, default "scan").
    /// "most_buoyancy" only with `shallow = "none"` and without `keep_lowest` and `release_cape`,
    /// which are not defined for a part of a layer. The diagnostic `cape` is the scan's in both.
    pub cloud_top: CloudTop,
    /// RK4 sub-steps per layer for the parcel ascent. With the exact LCL search, one
    /// sub-step is accurate to ~0.001 K for L26-type layers (see the test).
    pub substeps: usize,
}

impl SimplifiedBettsMiller {
    /// Parcel temperature at each level (index 0 = top) of a parcel starting at the lowest
    /// level with (t0, q0), written to `tp`.
    fn parcel(&self, planet: &Planet, p: &[f64], t0: f64, q0: f64, tp: &mut [f64]) {
        let l = p.len();
        let kappa = planet.kappa();
        let (lv, cp, rd) = (self.cond.latent_heat, planet.cp, planet.gas_constant);
        let eps = self.cond.epsilon(planet);
        tp[l - 1] = t0;
        let mut t = t0;
        let mut pc = p[l - 1];
        let mut saturated = q0 >= self.cond.qsat(planet, t0, pc);
        // moist adiabat: dT/dln p = (R T/c_p)(1 + L q_s/(R T)) / (1 + ε L² q_s/(c_p R T²))
        let f = |tt: f64, pp: f64| {
            let qs = self.cond.qsat(planet, tt, pp);
            let slope = if self.cond.general_slope() {
                lv / cp * self.cond.dqsat_dt(planet, qs, tt, pp)
            } else {
                eps * lv * lv * qs / (cp * rd * tt * tt)
            };
            rd * tt / cp * (1.0 + lv * qs / (rd * tt)) / (1.0 + slope)
        };
        let rk4 = |t: f64, p0: f64, h: f64| {
            let k1 = f(t, p0);
            let k2 = f(t + 0.5 * h * k1, p0 * (0.5 * h).exp());
            let k3 = f(t + 0.5 * h * k2, p0 * (0.5 * h).exp());
            let k4 = f(t + h * k3, p0 * h.exp());
            t + h * (k1 + 2.0 * k2 + 2.0 * k3 + k4) / 6.0
        };
        for k in (0..l - 1).rev() {
            let n = self.substeps.max(1);
            let dlnp = (p[k] / pc).ln() / n as f64;
            for _ in 0..n {
                let pn = pc * dlnp.exp();
                if !saturated {
                    let tn = t * (pn / pc).powf(kappa);
                    if q0 >= self.cond.qsat(planet, tn, pn) {
                        // locate the lifting condensation level within this sub-step
                        let (mut lo, mut hi) = (0.0, 1.0);
                        for _ in 0..30 {
                            let mid = 0.5 * (lo + hi);
                            let pm = pc * (mid * dlnp).exp();
                            if q0 >= self.cond.qsat(planet, t * (pm / pc).powf(kappa), pm) {
                                hi = mid;
                            } else {
                                lo = mid;
                            }
                        }
                        let p_lcl = pc * (hi * dlnp).exp();
                        let t_lcl = t * (p_lcl / pc).powf(kappa);
                        saturated = true;
                        t = rk4(t_lcl, p_lcl, (1.0 - hi) * dlnp);
                    } else {
                        t = tn;
                    }
                } else {
                    t = rk4(t, pc, dlnp);
                }
                pc = pn;
            }
            tp[k] = t;
        }
    }
}

impl SimplifiedBettsMiller {
    /// Frierson's "shallower" shallow convection (see the type's doc comment) for a column
    /// with CAPE > 0 whose moisture adjustment over `top..l` would moisten. Returns false
    /// (nothing done) when no level p_shall with zero precipitation exists. `crossing`: for
    /// a column whose adjustment over `top..l` would dry (P_q > 0, the CAPE release where the
    /// humidity trigger failed), require a zero crossing of the precipitation integral.
    fn shallow_adjust(
        &self,
        ctx: &ColumnCtx,
        st: &mut ColumnState,
        tp: &[f64],
        top: usize,
        crossing: bool,
    ) -> bool {
        let l = st.nlev;
        let planet = ctx.planet;
        let (p, dp) = (ctx.p, ctx.dp);
        let qref = |k: usize| self.rh_ref * self.cond.qsat(planet, tp[k], p[k]);
        let d = |k: usize| (st.q[k] - qref(k)) * dp[k];
        // cumulative from the surface: c = Σ_{k=j}^{l-1} d_k; find the highest j > top with
        // c(j) > 0 (scanning down from the LZB), the zero lies in layer j − 1
        let mut c = 0.0;
        let mut cum = vec![0.0; l + 1];
        for k in (0..l).rev() {
            c += d(k);
            cum[k] = c;
        }
        // With P_q ≤ 0 (cum[top] ≤ 0 up to rounding: the shallow-convection case) the first j
        // with cum[j] > 0 has cum[j − 1] ≤ 0. With P_q > 0 the integral over top..l is
        // positive and that j need not close the budget, so a zero crossing cum[j] > 0 ≥
        // cum[j − 1] is required there: lower down, or nothing (question 91 review: the
        // prototype clamped f and lost water in this case). The P_q ≤ 0 search is kept as it
        // was, so that existing runs stay bitwise.
        let Some(j) = (top + 1..l).find(|&j| cum[j] > 0.0 && (!crossing || cum[j - 1] <= 0.0))
        else {
            return false;
        };
        // fraction of layer j − 1 that makes the integral exactly zero (d_{j−1} < 0)
        let f = (cum[j] / -d(j - 1)).clamp(0.0, 1.0);
        let w = |k: usize| if k == j - 1 { f } else { 1.0 };
        let (mut mass, mut heat) = (0.0, 0.0);
        for k in j - 1..l {
            mass += w(k) * dp[k];
            heat += w(k) * (tp[k] - st.t[k]) * dp[k];
        }
        // T_ref2 = T_ref − Δk/c_p with zero column heating (eq. 8; ∫ L (q − q_ref) = 0)
        let dtref = -heat / mass;
        for k in j - 1..l {
            let dtk = w(k) * (tp[k] + dtref - st.t[k]) / self.tau;
            let dqk = -w(k) * (st.q[k] - qref(k)) / self.tau;
            st.add_t(k, dtk);
            st.add_q(0, k, dqk);
        }
        true
    }

    /// Frierson's "qref" shallow convection (see the type's doc comment) over `top..l`.
    /// Returns false when the column holds no reference humidity (nothing done).
    fn qref_adjust(&self, ctx: &ColumnCtx, st: &mut ColumnState, tp: &[f64], top: usize) -> bool {
        let l = st.nlev;
        let planet = ctx.planet;
        let (p, dp) = (ctx.p, ctx.dp);
        let (mut qsum, mut qrsum, mut heat, mut mass) = (0.0, 0.0, 0.0, 0.0);
        for k in top..l {
            qsum += st.q[k] * dp[k];
            qrsum += self.rh_ref * self.cond.qsat(planet, tp[k], p[k]) * dp[k];
            heat += (tp[k] - st.t[k]) * dp[k];
            mass += dp[k];
        }
        if qrsum <= 0.0 {
            return false;
        }
        let fq = qsum / qrsum; // eqs. 12–13
        let dtref = -heat / mass; // eqs. 14–15: zero net heating
        for k in top..l {
            let qref = fq * self.rh_ref * self.cond.qsat(planet, tp[k], p[k]);
            st.add_t(k, (tp[k] + dtref - st.t[k]) / self.tau);
            st.add_q(0, k, -(st.q[k] - qref) / self.tau);
        }
        true
    }
}

impl SimplifiedBettsMiller {
    /// SPEEDY-type humidity trigger (see `bl_trigger_rh`): layer-mean RH ≥ RH_cnv in the
    /// boundary layer (σ ≥ 0.9) and in the layer above (0.77 ≤ σ < 0.9).
    fn bl_triggered(&self, ctx: &ColumnCtx, st: &ColumnState) -> bool {
        let mut q = [0.0; 2];
        let mut qs = [0.0; 2];
        for k in 0..st.nlev {
            let s = ctx.sigma[k];
            let i = if s >= 0.9 {
                0
            } else if s >= 0.77 {
                1
            } else {
                continue;
            };
            q[i] += st.q[k] * ctx.dp[k];
            qs[i] += self.cond.qsat(ctx.planet, st.t[k], ctx.p[k]) * ctx.dp[k];
        }
        (0..2).all(|i| qs[i] > 0.0 && q[i] > self.bl_trigger_rh * qs[i])
    }
}

impl ColumnScheme for SimplifiedBettsMiller {
    fn name(&self) -> &'static str {
        "simplified_betts_miller"
    }
    fn diagnostics(&self) -> &'static [&'static str] {
        // `conv_release` and the exits only with their keys on, so that runs without them keep
        // their outputs
        const NAMES: [&str; 10] = [
            "precip_conv",
            "cape",
            "conv_active",
            "conv_skipped",
            "conv_shallow",
            "conv_release",
            "conv_exit_cape",
            "conv_exit_pq",
            "conv_exit_pt",
            "conv_exit_rh",
        ];
        const EXITS: [&str; 9] = [
            NAMES[0], NAMES[1], NAMES[2], NAMES[3], NAMES[4], NAMES[6], NAMES[7], NAMES[8],
            NAMES[9],
        ];
        match (self.release_cape > 0.0, self.exit_probe) {
            (false, false) => &NAMES[..5],
            (true, false) => &NAMES[..6],
            (false, true) => &EXITS,
            (true, true) => &NAMES,
        }
    }
    fn apply(
        &self,
        ctx: &ColumnCtx,
        st: &mut ColumnState,
        sfc: &mut SurfaceExchange,
        diag: &mut [f64],
        work: &mut Workspace,
    ) {
        let exit = self.convect(ctx, st, sfc, diag, work);
        if self.exit_probe && exit != Exit::Ran {
            let first = if self.release_cape > 0.0 { 6 } else { 5 };
            diag[first + exit as usize] += 1.0;
        }
    }
}

/// [`CloudTop::MostBuoyancy`]: writes the share of every layer that lies below the top into `share`
/// and returns the highest layer with one; None (and `share` left alone) where the cumulated
/// buoyancy is positive at no crossing. A parcel buoyant to the highest level ends there.
fn most_buoyancy(ctx: &ColumnCtx, tp: &[f64], t: &[f64], share: &mut [f64]) -> Option<usize> {
    let (p, l) = (ctx.p, t.len());
    // buoyancy at the level below [K], and ∫ (T_parcel − T) d ln p from the lowest level up to it
    let (mut below, mut area) = (tp[l - 1] - t[l - 1], 0.0);
    let (mut most, mut end) = (0.0, None);
    for k in (0..l - 1).rev() {
        let b = tp[k] - t[k];
        let depth = (p[k + 1] / p[k]).ln();
        if below > 0.0 && b <= 0.0 {
            let x = below / (below - b);
            let a = area + 0.5 * below * x * depth;
            if a > most {
                (most, end) = (a, Some(p[k + 1] * (-x * depth).exp()));
            }
        }
        area += 0.5 * (below + b) * depth;
        below = b;
    }
    if below > 0.0 && area > most {
        end = Some(p[0]);
    }
    let end = end?;
    for k in 0..l {
        share[k] = ((ctx.p_half[k + 1] - end) / ctx.dp[k]).clamp(0.0, 1.0);
    }
    (0..l).find(|&k| share[k] > 0.0)
}

impl SimplifiedBettsMiller {
    /// The scheme on one column; returns which way it was left.
    fn convect(
        &self,
        ctx: &ColumnCtx,
        st: &mut ColumnState,
        sfc: &mut SurfaceExchange,
        diag: &mut [f64],
        work: &mut Workspace,
    ) -> Exit {
        let l = st.nlev;
        if st.humidity().is_none() || l < 3 {
            return Exit::Cape;
        }
        let planet = ctx.planet;
        let (p, dp) = (ctx.p, ctx.dp);
        let [tp, share, ..] = &mut work.buf;
        self.parcel(planet, p, st.t[l - 1], st.q[l - 1], tp);
        // CAPE and level of neutral buoyancy (scan upward from the surface)
        let rd = planet.gas_constant;
        let mut cape = 0.0;
        let mut top = l; // highest (smallest index) level of the convecting layer
        for k in (0..l - 1).rev() {
            let b = tp[k] - st.t[k];
            if b > 0.0 {
                cape += rd * b * (p[k + 1] / p[k]).ln();
                top = k;
            } else if cape > 0.0 {
                break;
            }
        }
        diag[1] += cape;
        if cape <= 0.0 || top >= l {
            return Exit::Cape;
        }
        match self.cloud_top {
            CloudTop::Scan => share[top..l].fill(1.0),
            CloudTop::MostBuoyancy => match most_buoyancy(ctx, tp, &st.t, share) {
                Some(k) => top = k,
                None => {
                    diag[3] += 1.0;
                    return Exit::Cape;
                }
            },
        }
        let (lv, cp, g) = (self.cond.latent_heat, planet.cp, planet.gravity);
        let qref = |tr: f64, pk: f64| self.rh_ref * self.cond.qsat(planet, tr, pk);
        // bottom (exclusive) of the levels convection modifies
        let kb = l - self.keep_lowest.min(l);
        if top >= kb {
            diag[3] += 1.0;
            return Exit::Cape;
        }
        let mut pq = 0.0; // ∫ (q − q_ref) dp (positive = drying)
        let mut pt = 0.0; // ∫ c_p/L (T_ref − T) dp
        for k in top..kb {
            pq += share[k] * (st.q[k] - qref(tp[k], p[k])) * dp[k];
            pt += share[k] * (cp / lv * (tp[k] - st.t[k])) * dp[k];
        }
        let release = self.release_cape > 0.0 && cape > self.release_cape && pt > 0.0;
        if pq <= 0.0 {
            let done = pt > 0.0
                && match self.shallow {
                    Shallow::None => false,
                    Shallow::Shallower => self.shallow_adjust(ctx, st, tp, top, false),
                    Shallow::Qref => self.qref_adjust(ctx, st, tp, top),
                };
            if done {
                diag[4] += 1.0;
            } else if release && self.shallow_adjust(ctx, st, tp, top, false) {
                diag[5] += 1.0;
            } else {
                diag[3] += 1.0;
            }
            return Exit::Pq;
        }
        if self.deep_requires_pt && pt <= 0.0 {
            diag[3] += 1.0;
            return Exit::Pt;
        }
        if self.bl_trigger_rh > 0.0 && !self.bl_triggered(ctx, st) {
            if release && self.shallow_adjust(ctx, st, tp, top, true) {
                diag[5] += 1.0;
            } else {
                diag[3] += 1.0;
            }
            return Exit::Rh;
        }
        diag[2] += 1.0;
        // energy closure: shift T_ref by a uniform ΔT so that heating balances drying,
        // Σ c_p (T_ref − T) dp = Σ L (q − q_ref) dp (q_ref held at the first-guess value)
        let mass: f64 = (top..kb).map(|k| share[k] * dp[k]).sum();
        // (or, with `LengthenTauQ` and P_q > P_T, slow the drying to match the heating)
        let (dtref, slow_q) = match self.deep_closure {
            DeepClosure::LengthenTauQ if pq > pt => (0.0, Some(pt / pq)),
            _ => ((lv / cp) * (pq - pt) / mass, None),
        };
        let (mut precip, mut rain, mut snow) = (0.0, 0.0, 0.0);
        let lf = self.cond.latent_heat_fusion;
        for k in top..kb {
            let dtk = share[k] * (tp[k] + dtref - st.t[k]) / self.tau;
            let mut dqk = -share[k] * (st.q[k] - qref(tp[k], p[k])) / self.tau;
            if let Some(r) = slow_q {
                dqk *= r;
            }
            // condensate (net drying) of the layer freezes with f_ice of the layer
            let fi = self.cond.ice_fraction(st.t[k]);
            let fusion = if dqk < 0.0 { -fi * lf / cp * dqk } else { 0.0 };
            st.add_t(k, dtk + fusion);
            st.add_q(0, k, dqk);
            let m = -dqk * dp[k] / g;
            let fi = if dqk < 0.0 { fi } else { 0.0 };
            st.produce(k, m, fi);
            precip += m;
            rain += (1.0 - fi) * m;
            snow += fi * m;
        }
        // The closure makes the column heating equal L × precipitation; report the column
        // water loss (the same number) so the water budget closes.
        sfc.rain += rain;
        sfc.snow += snow;
        diag[0] += precip;
        st.conv_precip += precip;
        st.conv_top = st.conv_top.min(top);
        st.conv_top_share = share[top];
        Exit::Ran
    }
}

#[cfg(test)]
mod tests;
#[cfg(test)]
mod tests_cloud_top;
