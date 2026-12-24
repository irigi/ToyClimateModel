//! Radiation called less often than every physics step. Two keys, both off by default, not to
//! be given together: `[radiation] interval` (a duration, e.g. "1h"; owner decision of
//! 2026-12-04, SPEC.md §9.4.1 "Calling interval") and `[radiation] every` (a number of steps;
//! question 270, docs/plans/radiation-interval.md), which adds the corrections of the last
//! section below.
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
//! is kept (Hogan & Hirahara 2016, doi:10.1002/2015GL066868, discuss the error over a 3-hour
//! interval; with 1 h it is smaller).
//!
//! **Energy.** Atmosphere and surface use the same held numbers, so the column budget
//! closes: (i) the surface's absorbed shortwave is computed with the tiles' current band
//! albedos from the held band fluxes; any difference from the held net surface shortwave
//! (the albedo changed since the call) is reflected to space and removed from `asr`; (ii)
//! the difference between the tiles' current emission σT_s⁴ and the emission the call saw
//! leaves at the top and is added to `olr`, as the surface solve's linearised emission
//! change does (SPEC.md §9.4.1).
//!
//! # `every = N`, `max_sun_angle`
//!
//! A full call in every n-th physics step, n = max(1, min(N, ⌊`max_sun_angle` / 360° · solar
//! day / Δt⌋)); without a turning sun (locked planet, daily-mean or prescribed sunlight) n = N.
//! With n = 1 the scheme takes its ordinary path, bitwise. Three corrections:
//!
//! 1. *Slant.* The call uses the mean cos z over the sunlit steps up to the next call, from the
//!    orbit (the sunlit mean of Hogan & Hirahara 2016). All of them dark: no shortwave solve.
//! 2. *Ground.* For each longwave band the call keeps the share D of the ground's emission that
//!    reaches each level, and the emission itself. In every step the emission of the present
//!    ground temperatures (all tiles, exact Planck function) minus that of the call heats the
//!    layers in between and leaves at the top according to D.
//! 3. *Layers.* The call keeps how much each layer's emission to the ground (J) and to space (K)
//!    changes per kelvin. In every step the layer pays (J + K) ΔT, the ground gets J ΔT and
//!    space K ΔT, with ΔT = its temperature at the start of the physics step (before the implicit
//!    surface and boundary-layer solve of the same step) minus that at the call. Linear: the
//!    neglected curvature is about 1.5 ΔT / T of the correction for σT⁴ (5 % at 10 K).
//!
//! The idea of 2 and 3 is that of Hogan & Bozzo (2015, doi:10.1002/2015MS000455), whose air
//! part is a constant fitted to Earth; here it follows from the column. In a call step all
//! three vanish exactly. What is given is what is taken, so energy closes as above.
//!
//! **What stays wrong between calls:** the exchange of longwave radiation between the layers
//! is held; clouds and vapour, and with them all shares and transmissivities, are those of the
//! call (at the terminator of a locked planet these two are the whole error); the slant of the
//! beam is one mean per interval.
//!
//! **Hourly calls fail in this model, because clouds are held** (n = 4 at 15 min, columns of
//! 2026-12-24, docs/plans/radiation-interval.md 7.8): the clouds are diagnosed anew in every
//! step, and with one moment's cloud held for an hour the ground under broken or passing cloud
//! gets the wrong sunlight and longwave (−1.9 W m⁻² of net sunlight in the mean over damp land;
//! up to 2.7 K under a deck that comes and goes every 1.5 h). Clear columns pass. That other
//! models call their radiation hourly is no argument here. n = 2 is undecided.
//!
//! A warning is given once when n Δt exceeds 1 / b in some layer, b = the change per kelvin of
//! its emission through both faces / its heat capacity: half the limit 2 / b at which held
//! cooling becomes unstable (Pauluis & Emanuel 2004, Mon. Wea. Rev. 132, 673).

use super::solver::{self, Fluxes, LwShares};
use super::{RadWork, TwoStream, STEFAN_BOLTZMANN, WORK, WORK_NC};
use crate::physics::column::{ColumnCtx, ColumnState, SurfaceExchange};
use crate::system::orbit::Orbit;
use std::sync::atomic::Ordering;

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

/// Offsets of what `every` appends to the held block, for `l` levels and `b` longwave bands.
struct Extra {
    /// Number of the step at which the next regular call was due when this block was written.
    until: usize,
    /// Ground emission of the call per band (b) and its share at the half levels (b × (l + 1)).
    emission: usize,
    ground: usize,
    /// Shares reaching space: clear sky, and without convective cloud (b each).
    ground_clear: usize,
    ground_nc: usize,
    /// Temperature at the call and the changes per kelvin (l each).
    t: usize,
    to_ground: usize,
    to_space: usize,
    to_space_clear: usize,
    to_space_nc: usize,
    end: usize,
}

impl Extra {
    fn new(start: usize, l: usize, b: usize) -> Self {
        let emission = start + 1;
        let ground = emission + b;
        let ground_clear = ground + b * (l + 1);
        let t = ground_clear + 2 * b;
        Extra {
            until: start,
            emission,
            ground,
            ground_clear,
            ground_nc: ground_clear + b,
            t,
            to_ground: t + l,
            to_space: t + 2 * l,
            to_space_clear: t + 3 * l,
            to_space_nc: t + 4 * l,
            end: t + 5 * l,
        }
    }
}

/// What the present temperatures change against the call \[W m⁻²\].
#[derive(Default)]
struct Change {
    lw_down: f64,
    olr: f64,
    olr_clear: f64,
    olr_nc: f64,
}

/// Length of the held block for `nlev` levels and `nsw` shortwave bands.
pub fn len(nlev: usize, nsw: usize) -> usize {
    1 + 2 * nlev + nsw + NSCALAR
}

impl TwoStream {
    /// Whether fluxes are held between calls at all.
    pub(super) fn is_held(&self) -> bool {
        self.interval > 0.0 || self.calls > 1
    }

    /// Length of the held block.
    pub(super) fn held_len(&self, nlev: usize) -> usize {
        let n = len(nlev, self.opacity.sw_bands());
        if self.calls > 1 {
            Extra::new(n, nlev, self.opacity.lw_bands()).end
        } else {
            n
        }
    }

    /// The held lengths of the other settings: a restart written with one of them is accepted,
    /// and its held block dropped.
    pub(super) fn other_held_len(&self, nlev: usize) -> Vec<usize> {
        let n = len(nlev, self.opacity.sw_bands());
        let every = Extra::new(n, nlev, self.opacity.lw_bands()).end;
        let own = if self.is_held() {
            self.held_len(nlev)
        } else {
            0
        };
        [n, every].into_iter().filter(|&x| x != own).collect()
    }

    /// The model step, and from it the number of steps between calls (module documentation).
    pub(super) fn set_step(&mut self, dt: f64, orbit: Option<&Orbit>) {
        self.step = dt;
        self.calls = self.every;
        if self.every <= 1 {
            return;
        }
        if let Some(day) = orbit
            .filter(|o| o.diurnal && !o.tidally_locked && o.p2_insolation.is_none())
            .map(Orbit::solar_day)
        {
            // 0.1 % of tolerance: a day that is not a round number of steps
            let n = self.max_sun_angle / 360.0 * day / dt * 1.001;
            self.calls = self.every.min(n.floor() as usize).max(1);
        }
        log::info!(
            "[radiation] every = {}: a full call every {} steps ({} s)",
            self.every,
            self.calls,
            self.calls as f64 * dt
        );
    }

    /// Number of the physics step at `time`.
    fn step_number(&self, time: f64) -> usize {
        (time / self.step).round() as usize
    }

    /// The times of the steps from `time` up to the next regular call (`every` only).
    pub(super) fn times_ahead(&self, time: f64) -> Vec<f64> {
        if self.calls <= 1 {
            return Vec::new();
        }
        let left = self.calls - self.step_number(time) % self.calls;
        (0..left).map(|i| time + i as f64 * self.step).collect()
    }

    /// Whether this physics step makes a full call.
    fn is_call(&self, ctx: &ColumnCtx, held: &[f64]) -> bool {
        if held.first() != Some(&1.0) {
            return true;
        }
        if self.calls > 1 {
            // a block from a restart with other settings, or carried over from another run, does
            // not cover this step: call again
            let l = ctx.dp.len();
            let x = Extra::new(len(l, self.opacity.sw_bands()), l, self.opacity.lw_bands());
            let n = self.step_number(ctx.time);
            let until = held[x.until];
            return n.is_multiple_of(self.calls)
                || n as f64 >= until
                || n as f64 + self.calls as f64 <= until;
        }
        let i = self.interval;
        (ctx.time / i).floor() != ((ctx.time - self.step) / i).floor()
    }

    /// Incoming flux and cos z a call solves with: a unit flux at the present cos z, or with
    /// `every` at the mean cos z of the sunlit steps ahead (no flux if all are dark).
    fn call_sun(&self, ctx: &ColumnCtx) -> (f64, f64) {
        if self.calls <= 1 {
            return (1.0, ctx.cos_zenith);
        }
        let Some((orbit, ahead)) = ctx.sun_ahead else {
            return (if ctx.insolation > 0.0 { 1.0 } else { 0.0 }, ctx.cos_zenith);
        };
        let (mut sum, mut lit) = (0.0, 0);
        for sun in ahead {
            let z = orbit.cos_zenith(sun, ctx.lat, ctx.lon);
            if z > 0.0 {
                sum += z;
                lit += 1;
            }
        }
        if lit == 0 {
            (0.0, 0.0)
        } else {
            (1.0, sum / lit as f64)
        }
    }

    /// Corrections 2 and 3 of the module documentation: heats the layers, returns the changes
    /// at the ground and at the top. `x`: the part of the held block that `every` appends.
    fn follow_temperatures(
        &self,
        t: &[f64],
        heat: &mut [f64],
        sfc: &SurfaceExchange,
        x: &Extra,
    ) -> Change {
        let l = t.len();
        let h = &sfc.held;
        let mut c = Change::default();
        WORK.with(|w| {
            let RadWork { frac, lw_sfc, .. } = &mut w.borrow_mut().0;
            self.surface_emission(sfc, frac, lw_sfc);
            for (b, now) in lw_sfc.iter().enumerate() {
                let d = now - h[x.emission + b];
                let share = &h[x.ground + b * (l + 1)..x.ground + (b + 1) * (l + 1)];
                for k in 0..l {
                    heat[k] += (share[k + 1] - share[k]) * d;
                }
                c.olr += share[0] * d;
                c.olr_clear += h[x.ground_clear + b] * d;
                c.olr_nc += h[x.ground_nc + b] * d;
            }
        });
        for k in 0..l {
            let d = t[k] - h[x.t + k];
            let (down, up) = (h[x.to_ground + k] * d, h[x.to_space + k] * d);
            heat[k] -= down + up;
            c.lw_down += down;
            c.olr += up;
            c.olr_clear += h[x.to_space_clear + k] * d;
            c.olr_nc += h[x.to_space_nc + k] * d;
        }
        c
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
        let n = self.held_len(l);
        if sfc.held.len() != n {
            sfc.held.clear();
            sfc.held.resize(n, 0.0);
        }
        let call = self.is_call(ctx, &sfc.held);
        if call {
            self.call(ctx, st, sfc, l, nsw);
        }
        let follow = (self.calls > 1).then(|| {
            let x = Extra::new(len(l, nsw), l, self.opacity.lw_bands());
            let mut heat = vec![0.0; l];
            let c = self.follow_temperatures(&st.t, &mut heat, sfc, &x);
            (c, heat)
        });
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
        if let Some((_, heat)) = &follow {
            for (k, x) in heat.iter().enumerate() {
                st.add_t(k, g / (ctx.planet.cp * ctx.dp[k]) * x);
            }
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
        // (i) albedo change since the call → reflected to space; (ii) emission change → OLR,
        // with `every` shared between the layers and space
        let (reflect, emit) = if call || sfc.tiles.is_empty() {
            (0.0, 0.0)
        } else {
            (
                s * h[sc + SW_SFC] - absorbed,
                sfc.lw_emission() - h[sc + LW_UP_SFC],
            )
        };
        let c = follow.map_or(
            Change {
                lw_down: 0.0,
                olr: emit,
                olr_clear: emit,
                olr_nc: emit,
            },
            |f| f.0,
        );
        let asr = s * h[sc + SW_TOP] - reflect;
        let olr = h[sc + LW_UP_TOP] + c.olr;
        let lw_down = h[sc + LW_DOWN] + c.lw_down;
        sfc.sw_down = sw_down;
        sfc.lw_down = lw_down;
        sfc.toa_net = asr - olr;
        diag[0] += ctx.insolation;
        diag[1] += olr;
        diag[2] += asr;
        diag[3] += sw_down;
        diag[4] += lw_down;
        if self.clouds.is_some() {
            diag[5] += h[sc + CLT];
            diag[6] += h[sc + OLR_CS] + c.olr_clear;
            diag[7] += s * h[sc + ASR_CS] - reflect;
            if self.cre_split {
                diag[8] += h[sc + OLR_NC] + c.olr_nc;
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
        let (insolation, cos_zenith) = self.call_sun(ctx);
        let cu = ColumnCtx {
            insolation,
            cos_zenith,
            ..*ctx
        };
        // `every`: the shares of the present clouds and of those without the convective part
        let mut shares = (self.calls > 1).then(<(LwShares, LwShares)>::default);
        let mut emission = Vec::new();
        let split = self.cre_split && self.clouds.is_some() && sfc.cloud.len() >= 4 * l;
        let mut nc = (0.0, 0.0);
        let f: Fluxes = WORK.with(|w| {
            let (work, f) = &mut *w.borrow_mut();
            let mut cl = std::mem::take(&mut work.clouds);
            let cloudy = self.cloud_optics(sfc, l, &mut cl);
            self.fluxes_with(&cu, st, sfc, cloudy.then_some(&cl), f, work);
            let mut slope = Vec::new();
            if let Some((all, _)) = &mut shares {
                self.source_slope(&st.t, &mut slope);
                emission.clone_from(&work.lw_sfc);
                solver::lw_shares(&work.optics, cloudy.then_some(&cl), &slope, &work.sw, all);
            }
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
                    if let Some((_, nc)) = &mut shares {
                        solver::lw_shares(&work.optics, any.then_some(&cl), &slope, &work.sw, nc);
                    }
                });
            } else {
                nc = (f.lw_up[0], f.sw_net[0]);
                if let Some((all, nc)) = &mut shares {
                    nc.clone_from(all);
                }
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
        h[sc + ASR_CS] = insolation - f.clear_sw_up_top;
        h[sc + OLR_NC] = nc.0;
        h[sc + ASR_NC] = nc.1;
        if let Some((all, nc)) = &shares {
            let nlw = self.opacity.lw_bands();
            let x = Extra::new(sc + NSCALAR, l, nlw);
            let n = self.step_number(ctx.time);
            h[x.until] = (n + self.calls - n % self.calls) as f64;
            let top = |s: &LwShares| (0..nlw).map(|b| s.ground[b * (l + 1)]).collect::<Vec<_>>();
            for (at, v) in [
                (x.emission, &emission),
                (x.ground, &all.ground),
                (x.ground_clear, &all.ground_clear),
                (x.ground_nc, &top(nc)),
                (x.t, &st.t),
                (x.to_ground, &all.to_ground),
                (x.to_space, &all.to_space),
                (x.to_space_clear, &all.to_space_clear),
                (x.to_space_nc, &nc.to_space),
            ] {
                h[at..at + v.len()].copy_from_slice(v);
            }
            self.check_thin_air(ctx, &all.own);
        }
    }

    /// Change per kelvin of the source of every band and layer (centred difference over 1 K;
    /// the band fractions are tables, so there is no closed form).
    fn source_slope(&self, t: &[f64], out: &mut Vec<f64>) {
        let (l, nlw) = (t.len(), self.opacity.lw_bands());
        out.clear();
        out.resize(nlw * l, 0.0);
        let mut frac = vec![0.0; nlw];
        for (k, t) in t.iter().enumerate() {
            for (x, sign) in [(t + 0.5, 1.0), (t - 0.5, -1.0)] {
                self.opacity.lw_planck_fraction(x, &mut frac);
                let b = sign * STEFAN_BOLTZMANN * x.powi(4);
                for (band, f) in frac.iter().enumerate() {
                    out[band * l + k] += f * b;
                }
            }
        }
    }

    /// The warning of the module documentation, once per run. `own`: change per kelvin of the
    /// emission through one face.
    fn check_thin_air(&self, ctx: &ColumnCtx, own: &[f64]) {
        let held = self.calls as f64 * self.step;
        let c = ctx.planet.gravity / ctx.planet.cp;
        let rate = |k: usize| 2.0 * own[k] * c / ctx.dp[k];
        let Some(k) = (0..own.len()).find(|&k| held * rate(k) > 1.0) else {
            return;
        };
        if !self.warned.swap(true, Ordering::Relaxed) {
            log::warn!(
                "[radiation] every: full calls {held:.0} s apart, but the layer at {:.4e} Pa \
                 (lat {:.1}°, lon {:.1}°, t = {:.0} s) loses heat within {:.0} s; the held cooling \
                 may oscillate. Use a smaller `every`.",
                ctx.p[k],
                ctx.lat.to_degrees(),
                ctx.lon.to_degrees(),
                ctx.time,
                1.0 / rate(k)
            );
        }
    }

    /// Whether the thin-air warning has been given.
    #[cfg(test)]
    pub(crate) fn thin_air(&self) -> bool {
        self.warned.load(Ordering::Relaxed)
    }
}
