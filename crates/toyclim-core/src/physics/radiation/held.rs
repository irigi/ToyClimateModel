//! Radiation called at an interval (`[radiation] interval`, e.g. "1h"; off by default).
//! Owner decision of 2026-12-04 (step 0); SPEC.md §9.4.1 "Calling interval".
//!
//! **Calls.** A full solve runs in the first physics step of each interval, i.e. when
//! ⌊t / I⌋ changed since the previous model step (t − Δt, Δt = Δt_p / 2 of the leapfrog), and
//! whenever the held block is empty (first step, restart from a run without it).
//!
//! **What is held between calls** (per column, in the driver's held block):
//! - longwave: the heating rate of every layer, the downward flux at the surface, the OLR,
//!   and the surface emission the solve saw — held as absolute values;
//! - shortwave: the same quantities **per unit of incoming flux** at the top (the call solves
//!   with a horizontal top flux of 1). In every step they are multiplied by the current
//!   incoming flux S·μ₀(t). This is the treatment of ECMWF's IFS, whose full radiation runs
//!   hourly (earlier every 3 h) and whose shortwave fluxes are updated every time step from
//!   the transmissivities of the last full call and the current solar zenith angle, with the
//!   longwave held (IFS Documentation Cy28r1 Part IV ch. 2; ECMWF Tech. Memo on the
//!   reorganisation of the radiation calculations, 2014). It is also the rescaling SPEC.md
//!   §9.4.1 asks for.
//!
//! **Solar zenith angle.** The call uses μ₀ at the call time for the slant path, clipped below
//! at `mu_min` as in every step. A call in darkness therefore solves with the low-sun path
//! μ₀ = `mu_min`, so a sunrise inside the interval gets low-sun transmissivities rather than
//! none. Between calls only the incoming flux follows the sun; the path length of the call
//! is kept (Hogan & Bozzo 2015, ECMWF Tech. Memo 9930, discuss the error of a fixed μ₀ over
//! a 3-hour interval; with 1 h it is smaller).
//!
//! **Energy.** Atmosphere and surface use the same held numbers, so the column budget
//! closes: (i) the surface's absorbed shortwave is computed with the tiles' current band
//! albedos from the held band fluxes; any difference from the held net surface shortwave
//! (the albedo changed since the call) is reflected to space and removed from `asr`; (ii)
//! the difference between the tiles' current emission σT_s⁴ and the emission the call saw
//! leaves at the top and is added to `olr`, as the surface solve's linearised emission
//! change does (SPEC.md §9.4.1).

use super::solver::Fluxes;
use super::{TwoStream, WORK, WORK_NC};
use crate::physics::column::{ColumnCtx, ColumnState, SurfaceExchange};

/// Layout of the held block: flag, SW heating per unit flux (L), LW heating (L), SW down at
/// the surface per band per unit flux (nsw), then the scalars below.
const LW_DOWN: usize = 0;
const SW_TOP: usize = 1;
const LW_UP_TOP: usize = 2;
const LW_UP_SFC: usize = 3;
const SW_SFC: usize = 4;
const CLT: usize = 5;
const OLR_CS: usize = 6;
const ASR_CS: usize = 7;
const OLR_NC: usize = 8;
const ASR_NC: usize = 9;
const NSCALAR: usize = 10;

/// Length of the held block for `nlev` levels and `nsw` shortwave bands.
pub fn len(nlev: usize, nsw: usize) -> usize {
    1 + 2 * nlev + nsw + NSCALAR
}

impl TwoStream {
    /// Whether this physics step makes a full call.
    fn is_call(&self, ctx: &ColumnCtx, held: &[f64]) -> bool {
        if held.first() != Some(&1.0) {
            return true;
        }
        let i = self.interval;
        (ctx.time / i).floor() != ((ctx.time - 0.5 * ctx.dt) / i).floor()
    }

    /// The column scheme with a calling interval (see the module documentation).
    pub(super) fn apply_held(
        &self,
        ctx: &ColumnCtx,
        st: &mut ColumnState,
        sfc: &mut SurfaceExchange,
        diag: &mut [f64],
    ) {
        let l = st.nlev;
        let nsw = self.opacity.sw_bands();
        let n = len(l, nsw);
        if sfc.held.len() != n {
            sfc.held.clear();
            sfc.held.resize(n, 0.0);
        }
        let call = self.is_call(ctx, &sfc.held);
        if call {
            self.call(ctx, st, sfc, l, nsw);
        }
        let h = &sfc.held;
        let o = 1 + 2 * l;
        let sc = o + nsw;
        let s = ctx.insolation;
        let g = ctx.planet.gravity;
        for k in 0..l {
            st.add_t(
                k,
                g / (ctx.planet.cp * ctx.dp[k]) * (s * h[1 + k] + h[1 + l + k]),
            );
            st.note_shortwave(k, g / (ctx.planet.cp * ctx.dp[k]) * (s * h[1 + k]));
        }
        let sw_down: f64 = (0..nsw).map(|b| s * h[o + b]).sum();
        let mut absorbed = s * h[sc + SW_SFC];
        if sw_down > 0.0 && !sfc.tiles.is_empty() {
            absorbed = 0.0;
            for t in &mut sfc.tiles {
                let mut r = 0.0;
                for b in 0..nsw {
                    r += s * h[o + b] * t.albedo_bands[self.opacity.sw_albedo_band(b)];
                }
                t.albedo = r / sw_down;
                absorbed += t.frac * (1.0 - t.albedo) * sw_down;
            }
        }
        // (i) albedo change since the call → reflected to space; (ii) emission change → OLR
        let (reflect, emit) = if call || sfc.tiles.is_empty() {
            (0.0, 0.0)
        } else {
            (
                s * h[sc + SW_SFC] - absorbed,
                sfc.lw_emission() - h[sc + LW_UP_SFC],
            )
        };
        let asr = s * h[sc + SW_TOP] - reflect;
        let olr = h[sc + LW_UP_TOP] + emit;
        sfc.sw_down = sw_down;
        sfc.lw_down = h[sc + LW_DOWN];
        sfc.toa_net = asr - olr;
        diag[0] += ctx.insolation;
        diag[1] += olr;
        diag[2] += asr;
        diag[3] += sw_down;
        diag[4] += h[sc + LW_DOWN];
        if self.clouds.is_some() {
            diag[5] += h[sc + CLT];
            diag[6] += h[sc + OLR_CS] + emit;
            diag[7] += s * h[sc + ASR_CS] - reflect;
            if self.cre_split {
                diag[8] += h[sc + OLR_NC] + emit;
                diag[9] += s * h[sc + ASR_NC] - reflect;
            }
        }
    }

    /// A full solve with a unit incoming flux; the results go to the held block.
    fn call(
        &self,
        ctx: &ColumnCtx,
        st: &ColumnState,
        sfc: &mut SurfaceExchange,
        l: usize,
        nsw: usize,
    ) {
        let cu = ColumnCtx {
            insolation: 1.0,
            ..*ctx
        };
        let split = self.cre_split && self.clouds.is_some() && sfc.cloud.len() >= 4 * l;
        let mut nc = (0.0, 0.0);
        let f: Fluxes = WORK.with(|w| {
            let (work, f) = &mut *w.borrow_mut();
            let mut cl = std::mem::take(&mut work.clouds);
            let cloudy = self.cloud_optics(sfc, l, &mut cl);
            self.fluxes_with(&cu, st, sfc, cloudy.then_some(&cl), f, work);
            if split {
                WORK_NC.with(|g| {
                    let g = &mut *g.borrow_mut();
                    let strat = &sfc.cloud[3 * l..4 * l];
                    let any = cloudy && strat.iter().any(|&c| c > 0.0);
                    if any {
                        cl.frac.clear();
                        cl.frac.extend_from_slice(strat);
                    }
                    self.fluxes_again(&cu, any.then_some(&cl), g, work);
                    nc = (g.lw_up[0], g.sw_net[0]);
                });
            } else {
                nc = (f.lw_up[0], f.sw_net[0]);
            }
            work.clouds = cl;
            f.clone()
        });
        let h = &mut sfc.held;
        h[0] = 1.0;
        for k in 0..l {
            h[1 + k] = f.sw_net[k] - f.sw_net[k + 1];
            h[1 + l + k] = (f.lw_down[k] - f.lw_up[k]) - (f.lw_down[k + 1] - f.lw_up[k + 1]);
        }
        let o = 1 + 2 * l;
        for b in 0..nsw {
            h[o + b] = f.sw_down_sfc.get(b).copied().unwrap_or(0.0);
        }
        let sc = o + nsw;
        h[sc + LW_DOWN] = f.lw_down[l];
        h[sc + SW_TOP] = f.sw_net[0];
        h[sc + LW_UP_TOP] = f.lw_up[0];
        h[sc + LW_UP_SFC] = f.lw_up[l];
        h[sc + SW_SFC] = f.sw_net[l];
        h[sc + CLT] = f.cloud_cover;
        h[sc + OLR_CS] = f.clear_olr;
        h[sc + ASR_CS] = 1.0 - f.clear_sw_up_top;
        h[sc + OLR_NC] = nc.0;
        h[sc + ASR_NC] = nc.1;
    }
}
