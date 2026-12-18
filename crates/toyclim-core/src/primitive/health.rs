//! Run-health record (owner decision of 2026-12-04, step 0; SPEC.md §9.8 "Shorter time
//! step"). Diagnostic only: it reads the state the explicit tendencies use and changes no
//! result.
//!
//! - The spectral Courant number C = |v|_max Δt √(M(M+1)) / a at every step (owner,
//!   2026-11-18, open question 5), |v| the true wind speed √(u² + v²) on the full levels of
//!   the n level, Δt the model time step. Recorded: its maximum with level, latitude and
//!   day; the number of steps above 0.8 (the §9.8 trigger) and above 1.0 (the stability
//!   limit of the leapfrog for the resolved wavenumbers); the longest run of consecutive
//!   steps above 1.0; the daily maxima (for per-year statistics).
//! - The maximum wind speed on the top level (the §9.8 sponge trigger, 150 m s⁻¹).
//! - The vertical Courant number of the explicit vertical advection (owner, 2026-12-17,
//!   question 91), at every step: on full level k,
//!   C_k = max(|σ̇_{k−1/2}|, |σ̇_{k+1/2}|) Δt / Δσ_k, with σ̇ the velocity the dynamics
//!   uses in its centred σ̇ ∂X/∂σ (the same buffer, read after the explicit tendencies) and
//!   Δσ_k the thickness of layer k. For a uniform σ̇ on uniform layers this is the
//!   leapfrog's limit for centred advection, 1.0; above it the grid-scale vertical mode grows
//!   by C + √(C² − 1) per step. Question 91 estimated it from ω / p_s, which differs from σ̇
//!   by σ (∂ ln p_s/∂t + v·∇ ln p_s). Recorded as the Courant number above: the last step's
//!   value and the largest with level, place and day; steps above 0.8 and 1.0; the daily
//!   maxima. No abort (the run already stops when the state becomes non-finite, and the
//!   message then names this record).
//! - The tested range (owner, 2026-12-18, question 111; `config::envelope`): the notes of
//!   the start (mean surface pressure outside the tested range), and at every step with a
//!   surface the global-mean and the per-cell surface temperature: their extremes with place
//!   and day, and the first step outside the tested limits (one warning in the log). No
//!   abort.
//! - The largest single-step correction of the humidity fixers (negative clipping, the
//!   semi-Lagrangian mass fixer, the spectral negative fixer), as a fraction of the global
//!   vapour mass.
//!
//! **Abort.** With `[dynamics] courant_abort = N` (default [`DEFAULT_ABORT_STEPS`]; 0 turns
//! it off) the run stops with a message when C > 1.0 on N consecutive steps. Reasoning for
//! N = 24 (6 h at the T42 step of 15 min, 12 h at T21): for C slightly above 1 the
//! leapfrog's computational mode at the highest resolved wavenumber grows by
//! C + √(C² − 1) per step (1.15 at C = 1.01, 1.37 at C = 1.05), while the implicit ∇⁸
//! hyperdiffusion damps that wavenumber by 1 / (1 + 2Δt/τ_h) = 0.83 per step at T42
//! (τ_h 2.4 h). Single steps above 1.0 are therefore damped or harmless, and the T42 Earth
//! runs of P4–P5 went to 1.01 at single diagnostics rows without any sign of noise. A
//! violation of a few per cent sustained over 24 steps amplifies a grid-scale mode by about
//! 1.13²⁴ ≈ 20 even after the damping: that is no longer a transient gust but a flow that
//! is outside the scheme's limit, and the numbers from then on are not trustworthy. NaN and
//! blow-ups are caught separately (every step).
//!
//! The record covers the run segment since the model was built (a run continued from a
//! restart starts a new record; it is not part of the restart state, so it cannot change a
//! continued run).

use crate::Real;
use rayon::prelude::*;
use serde::Serialize;

/// Default of `[dynamics] courant_abort` (consecutive steps with C > 1.0); see the module
/// documentation for the reasoning.
pub const DEFAULT_ABORT_STEPS: u64 = 24;
/// §9.8 trigger for a shorter time step.
pub const WARN: f64 = 0.8;
/// Stability limit of the explicit (leapfrog) advection at the truncation wavenumber.
pub const LIMIT: f64 = 1.0;

/// Where and when a maximum occurred.
#[derive(Debug, Clone, Copy, Default, Serialize)]
pub struct Peak {
    /// The value (Courant number, wind speed \[m s⁻¹\] or fraction).
    pub value: f64,
    /// Wind speed at the peak \[m s⁻¹\] (Courant and wind peaks).
    pub wind: f64,
    /// Level index (0 = top), its σ, latitude and longitude \[degrees\].
    pub level: usize,
    pub sigma: f64,
    pub lat: f64,
    pub lon: f64,
    /// Model day of the step (time / 86 400 s).
    pub day: f64,
}

/// A surface temperature \[K\] with its place \[degrees\] and model day (global means
/// have no place: 0, 0).
#[derive(Debug, Clone, Copy, Default, Serialize)]
pub struct SurfacePoint {
    pub value: f64,
    pub lat: f64,
    pub lon: f64,
    pub day: f64,
}

/// The tested range of question 111 (module documentation).
#[derive(Debug, Clone, Default, Serialize)]
pub struct TestedRange {
    /// Settings outside the tested range, found at the start (empty inside it).
    pub start_notes: Vec<String>,
    /// The limits checked during the run \[K\]: global mean and any cell.
    pub global_ts_limits: (f64, f64),
    pub cell_ts_limits: (f64, f64),
    /// Lowest and highest global-mean surface temperature \[K\].
    pub global_ts_min: Option<SurfacePoint>,
    pub global_ts_max: Option<SurfacePoint>,
    /// Coldest and warmest cell \[K\], with place and day.
    pub cell_ts_min: Option<SurfacePoint>,
    pub cell_ts_max: Option<SurfacePoint>,
    /// The first step outside the limits, as a message (None while inside).
    pub first_outside: Option<String>,
}

/// The run-health record.
#[derive(Debug, Clone, Default, Serialize)]
pub struct RunHealth {
    /// Model time step \[s\] and the factor √(M(M+1)) / a \[m⁻¹\].
    pub dt: f64,
    pub wavenumber: f64,
    /// Steps recorded, and the model day of the first one.
    pub steps: u64,
    pub first_day: f64,
    /// Largest spectral Courant number.
    pub courant_max: Peak,
    /// Steps with C > 0.8 and C > 1.0, and their fractions of `steps`.
    pub steps_above_warn: u64,
    pub steps_above_limit: u64,
    pub fraction_above_warn: f64,
    pub fraction_above_limit: f64,
    /// Longest run of consecutive steps with C > 1.0.
    pub longest_above_limit: u64,
    /// Abort threshold (consecutive steps above 1.0; 0 = off).
    pub abort_steps: u64,
    /// Largest wind speed on the top level \[m s⁻¹\].
    pub top_wind_max: Peak,
    /// Largest single-step humidity-fixer correction, fraction of the global vapour mass.
    pub fixer_max: Peak,
    /// Vertical Courant number (module documentation): the last step's largest and the
    /// largest of the record, with level, σ, place and day (`wind` = |σ̇| \[s⁻¹\]).
    pub vertical_courant_last: Peak,
    pub vertical_courant_max: Peak,
    /// Steps with a vertical Courant number above 0.8 and above 1.0.
    pub vertical_steps_above_warn: u64,
    pub vertical_steps_above_limit: u64,
    /// Largest vertical Courant number of each model day since `first_day`.
    pub daily_vertical_courant_max: Vec<f64>,
    /// Largest C of each model day since `first_day` (index = day − floor(first_day)).
    pub daily_courant_max: Vec<f64>,
    /// The tested range (question 111): start notes and the surface temperature.
    pub tested_range: TestedRange,
    #[serde(skip)]
    run_above_limit: u64,
}

impl RunHealth {
    pub fn new(dt: f64, mmax: usize, radius: f64, abort_steps: u64) -> Self {
        let m = mmax as f64;
        RunHealth {
            dt,
            wavenumber: (m * (m + 1.0)).sqrt() / radius,
            abort_steps,
            first_day: f64::NAN,
            tested_range: TestedRange {
                global_ts_limits: crate::config::envelope::TESTED_GLOBAL_TS_K,
                cell_ts_limits: crate::config::envelope::TESTED_CELL_TS_K,
                ..Default::default()
            },
            ..Default::default()
        }
    }

    /// Record one step from the grid winds U = u cos φ, V = v cos φ (`[lev][lat·lon]`) of the
    /// state the dynamics uses, `inv_cos2[j]` = 1 / cos² φ_j.
    #[allow(clippy::too_many_arguments)]
    pub fn record_winds(
        &mut self,
        time: f64,
        u: &[&[Real]],
        v: &[&[Real]],
        inv_cos2: &[Real],
        lat: &[f64],
        lon: &[f64],
        sigma: &[f64],
    ) {
        let nlon = lon.len();
        // per level: (largest speed², point); the first point wins ties (fixed order)
        let per: Vec<(f64, usize)> = u
            .par_iter()
            .zip(v.par_iter())
            .map(|(uk, vk)| {
                let mut best = (-1.0f64, 0usize);
                for (j, &ic2) in inv_cos2.iter().enumerate() {
                    let r = j * nlon..(j + 1) * nlon;
                    for (i, (&a, &b)) in uk[r.clone()].iter().zip(&vk[r]).enumerate() {
                        let s2 = ((a * a + b * b) * ic2) as f64;
                        if s2 > best.0 {
                            best = (s2, j * nlon + i);
                        }
                    }
                }
                best
            })
            .collect();
        let mut k_best = 0;
        for (k, p) in per.iter().enumerate() {
            if p.0 > per[k_best].0 {
                k_best = k;
            }
        }
        let day = time / 86_400.0;
        if self.steps == 0 {
            self.first_day = day;
        }
        self.steps += 1;
        let peak = |k: usize| {
            let (s2, p) = per[k];
            let w = s2.max(0.0).sqrt();
            Peak {
                value: w,
                wind: w,
                level: k,
                sigma: sigma[k],
                lat: lat[p / nlon].to_degrees(),
                lon: lon[p % nlon].to_degrees(),
                day,
            }
        };
        let mut best = peak(k_best);
        let c = best.wind * self.dt * self.wavenumber;
        best.value = c;
        if c > self.courant_max.value {
            self.courant_max = best;
        }
        let top = peak(0);
        if top.value > self.top_wind_max.value {
            self.top_wind_max = top;
        }
        if c > WARN {
            self.steps_above_warn += 1;
        }
        if c > LIMIT {
            self.steps_above_limit += 1;
            self.run_above_limit += 1;
            self.longest_above_limit = self.longest_above_limit.max(self.run_above_limit);
        } else {
            self.run_above_limit = 0;
        }
        self.fraction_above_warn = self.steps_above_warn as f64 / self.steps as f64;
        self.fraction_above_limit = self.steps_above_limit as f64 / self.steps as f64;
        let d = (day.floor() - self.first_day.floor()).max(0.0) as usize;
        if self.daily_courant_max.len() <= d {
            self.daily_courant_max.resize(d + 1, 0.0);
        }
        self.daily_courant_max[d] = self.daily_courant_max[d].max(c);
    }

    /// Record the vertical Courant number of one step from σ̇ at the half level below each
    /// full level, `sdl[k]` = σ̇_{k+1/2} (`[lev][lat·lon]`, zero at the surface), and the
    /// layer thicknesses `dsigma`. Call after [`Self::record_winds`] of the same step.
    #[allow(clippy::too_many_arguments)]
    pub fn record_vertical(
        &mut self,
        time: f64,
        sdl: &[&[Real]],
        dsigma: &[f64],
        lat: &[f64],
        lon: &[f64],
        sigma: &[f64],
    ) {
        let nlon = lon.len();
        // per level: (largest |σ̇| of the two faces, point); first point wins ties; the first
        // non-finite σ̇ of a level is its peak (as +∞), so a blow-up is named where it is
        let per: Vec<(f64, usize)> = (0..sdl.len())
            .into_par_iter()
            .map(|k| {
                let below = sdl[k];
                let above = (k > 0).then(|| sdl[k - 1]);
                let mut best = (-1.0f64, 0usize);
                for (p, &b) in below.iter().enumerate() {
                    let a = above.map_or(0.0, |a| a[p]);
                    let (a, b) = (a as f64, b as f64);
                    if !(a.is_finite() && b.is_finite()) {
                        best = (f64::INFINITY, p);
                        break;
                    }
                    let w = b.abs().max(a.abs());
                    if w > best.0 {
                        best = (w, p);
                    }
                }
                (best.0 * self.dt / dsigma[k], best.1)
            })
            .collect();
        let mut k_best = 0;
        for (k, p) in per.iter().enumerate() {
            if p.0 > per[k_best].0 {
                k_best = k;
            }
        }
        let day = time / 86_400.0;
        if self.first_day.is_nan() {
            self.first_day = day;
        }
        let (c, p) = per[k_best];
        let c = c.max(0.0);
        let peak = Peak {
            value: c,
            wind: c * dsigma[k_best] / self.dt,
            level: k_best,
            sigma: sigma[k_best],
            lat: lat[p / nlon].to_degrees(),
            lon: lon[p % nlon].to_degrees(),
            day,
        };
        self.vertical_courant_last = peak;
        if c > self.vertical_courant_max.value {
            self.vertical_courant_max = peak;
        }
        if c > WARN {
            self.vertical_steps_above_warn += 1;
        }
        if c > LIMIT {
            self.vertical_steps_above_limit += 1;
        }
        let d = (day.floor() - self.first_day.floor()).max(0.0) as usize;
        if self.daily_vertical_courant_max.len() <= d {
            self.daily_vertical_courant_max.resize(d + 1, 0.0);
        }
        self.daily_vertical_courant_max[d] = self.daily_vertical_courant_max[d].max(c);
    }

    /// Record the surface temperature of one step, `ts[p]` \[K\] on the grid (`[lat·lon]`),
    /// against the tested range; `weights[j]` are the Gaussian weights of the rows. Returns
    /// the message when this step is the first one outside the limits (for the log).
    pub fn record_surface(
        &mut self,
        time: f64,
        ts: &[f64],
        weights: &[f64],
        lat: &[f64],
        lon: &[f64],
    ) -> Option<String> {
        let nlon = lon.len();
        let day = time / 86_400.0;
        let (mut sum, mut wsum) = (0.0, 0.0);
        let (mut lo, mut hi) = (0usize, 0usize);
        let mut bad = None;
        for (j, &w) in weights.iter().enumerate() {
            for (i, &t) in ts[j * nlon..(j + 1) * nlon].iter().enumerate() {
                let p = j * nlon + i;
                if !t.is_finite() {
                    bad.get_or_insert(p);
                    continue;
                }
                sum += w * t;
                wsum += w;
                if t < ts[lo] {
                    lo = p;
                }
                if t > ts[hi] {
                    hi = p;
                }
            }
        }
        if bad.is_some() || wsum == 0.0 {
            // a non-finite surface is the blow-up check's business, not this record's
            return None;
        }
        let at = |p: usize| SurfacePoint {
            value: ts[p],
            lat: lat[p / nlon].to_degrees(),
            lon: lon[p % nlon].to_degrees(),
            day,
        };
        let g = SurfacePoint {
            value: sum / wsum,
            day,
            ..Default::default()
        };
        let r = &mut self.tested_range;
        let lower = |old: &mut Option<SurfacePoint>, new: SurfacePoint| {
            if old.is_none_or(|o| new.value < o.value) {
                *old = Some(new);
            }
        };
        lower(&mut r.global_ts_min, g);
        lower(&mut r.cell_ts_min, at(lo));
        let higher = |old: &mut Option<SurfacePoint>, new: SurfacePoint| {
            if old.is_none_or(|o| new.value > o.value) {
                *old = Some(new);
            }
        };
        higher(&mut r.global_ts_max, g);
        higher(&mut r.cell_ts_max, at(hi));
        if r.first_outside.is_some() {
            return None;
        }
        let (glo, ghi) = r.global_ts_limits;
        let (clo, chi) = r.cell_ts_limits;
        let msg = if !(glo..=ghi).contains(&g.value) {
            Some(format!(
                "global-mean surface temperature {:.1} K on day {day:.2} is outside the tested \
                 range {glo}–{ghi} K (question 111)",
                g.value
            ))
        } else {
            [(at(lo), "coldest"), (at(hi), "warmest")]
                .into_iter()
                .find(|(c, _)| !(clo..=chi).contains(&c.value))
                .map(|(c, which)| {
                    format!(
                        "{which} surface temperature {:.1} K at {:.1}° lat {:.1}° lon on day \
                         {day:.2} is outside the tested range {clo}–{chi} K (question 111)",
                        c.value, c.lat, c.lon
                    )
                })
        };
        r.first_outside.clone_from(&msg);
        msg
    }

    /// Record the humidity fixers' correction of one step (`moved`, same unit as `vapour`).
    pub fn record_fixer(&mut self, time: f64, moved: f64, vapour: f64) {
        if vapour > 0.0 {
            let f = moved.abs() / vapour;
            if f > self.fixer_max.value {
                self.fixer_max = Peak {
                    value: f,
                    day: time / 86_400.0,
                    ..Default::default()
                };
            }
        }
    }

    /// The abort message, if C has been above 1.0 on `abort_steps` consecutive steps.
    pub fn failure(&self) -> Option<String> {
        (self.abort_steps > 0 && self.run_above_limit >= self.abort_steps).then(|| {
            let p = &self.courant_max;
            format!(
                "spectral Courant number |v|max Δt √(M(M+1))/a above {LIMIT} on {} consecutive \
                 steps (largest {:.3}: {:.1} m/s at σ {:.4}, {:.1}° lat, day {:.2}); the time \
                 step is too long for this flow (SPEC.md §9.8). Shorten dt, or set \
                 [dynamics] courant_abort = 0 to run on.",
                self.run_above_limit, p.value, p.wind, p.sigma, p.lat, p.day
            )
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn surface_temperature_against_the_tested_range() {
        // 2 rows × 2 points, equal weights; limits global 285–302, cell 180–340
        let (lat, lon, w) = ([0.5, -0.5], [0.0, 1.0], [1.0, 1.0]);
        let mut h = RunHealth::new(600.0, 21, 6.371e6, 0);
        assert_eq!(h.tested_range.cell_ts_limits, (180.0, 340.0));
        // inside: no message, extremes recorded
        assert!(h
            .record_surface(0.0, &[280.0, 300.0, 290.0, 290.0], &w, &lat, &lon)
            .is_none());
        let r = &h.tested_range;
        assert_eq!(r.global_ts_max.unwrap().value, 290.0);
        assert_eq!(r.cell_ts_min.unwrap().value, 280.0);
        assert_eq!(r.cell_ts_max.unwrap().value, 300.0);
        // a non-finite cell is skipped (the blow-up check names it), nothing recorded
        assert!(h
            .record_surface(600.0, &[f64::NAN, 400.0, 290.0, 290.0], &w, &lat, &lon)
            .is_none());
        assert_eq!(h.tested_range.cell_ts_max.unwrap().value, 300.0);
        // a warm cell (global mean still inside): message names the place and day
        let m = h
            .record_surface(86_400.0, &[280.0, 280.0, 280.0, 345.0], &w, &lat, &lon)
            .expect("first step outside");
        assert!(m.contains("warmest") && m.contains("345.0 K"), "{m}");
        assert!(
            m.contains("-28.6° lat 57.3° lon") && m.contains("day 1.00"),
            "{m}"
        );
        assert_eq!(h.tested_range.first_outside.as_deref(), Some(m.as_str()));
        // only the first is reported, the extremes go on
        assert!(h
            .record_surface(2.0 * 86_400.0, &[150.0; 4], &w, &lat, &lon)
            .is_none());
        assert_eq!(h.tested_range.global_ts_min.unwrap().value, 150.0);
        assert_eq!(h.tested_range.cell_ts_max.unwrap().value, 345.0);
        // a global mean outside is named first
        let mut h = RunHealth::new(600.0, 21, 6.371e6, 0);
        let m = h.record_surface(0.0, &[310.0; 4], &w, &lat, &lon).unwrap();
        assert!(
            m.starts_with("global-mean surface temperature 310.0 K"),
            "{m}"
        );
    }

    #[test]
    fn courant_peak_level_and_abort() {
        // two levels, 2 × 4 points; a 100 m/s wind at level 1, row 1, point 2
        let (nlat, nlon) = (2, 4);
        let ic2 = vec![1.0 as Real; nlat];
        let lat = [0.5, -0.5];
        let lon = [0.0, 1.0, 2.0, 3.0];
        let sigma = [0.1, 0.9];
        let z = vec![0.0 as Real; nlat * nlon];
        let mut u1 = z.clone();
        u1[nlon + 2] = 100.0;
        let radius = 6.371e6;
        let mut h = RunHealth::new(900.0, 42, radius, 3);
        for s in 0..3 {
            h.record_winds(
                s as f64 * 900.0,
                &[&z, &u1],
                &[&z, &z],
                &ic2,
                &lat,
                &lon,
                &sigma,
            );
        }
        let c = 100.0 * 900.0 * (42.0f64 * 43.0).sqrt() / radius;
        assert!((h.courant_max.value - c).abs() < 1e-12);
        assert_eq!(h.courant_max.level, 1);
        assert!((h.courant_max.lat - (-0.5f64).to_degrees()).abs() < 1e-12);
        assert!((h.courant_max.lon - 2.0f64.to_degrees()).abs() < 1e-12);
        assert_eq!(h.top_wind_max.value, 0.0);
        assert_eq!(h.steps_above_limit, 0);
        assert!(h.failure().is_none());
        // 200 m/s: C ≈ 1.2 > 1 on three consecutive steps → abort
        u1[nlon + 2] = 200.0;
        for s in 3..5 {
            h.record_winds(
                s as f64 * 900.0,
                &[&z, &u1],
                &[&z, &z],
                &ic2,
                &lat,
                &lon,
                &sigma,
            );
            assert!(h.failure().is_none());
        }
        h.record_winds(5.0 * 900.0, &[&z, &u1], &[&z, &z], &ic2, &lat, &lon, &sigma);
        assert!(h.failure().is_some());
        assert_eq!(h.steps_above_limit, 3);
        assert_eq!(h.longest_above_limit, 3);
        assert_eq!(h.daily_courant_max.len(), 1);
        // off
        h.abort_steps = 0;
        assert!(h.failure().is_none());
    }

    #[test]
    fn vertical_courant_peak() {
        // three levels, 2 × 4 points; Δσ = 0.1, 0.2, 0.7; σ̇ below level 0 at row 1, point 1
        // is 1e-4 /s, below level 1 at row 0, point 3 is −1.5e-4 /s (surface face zero)
        let (nlat, nlon) = (2, 4);
        let lat = [0.5, -0.5];
        let lon = [0.0, 1.0, 2.0, 3.0];
        let sigma = [0.05, 0.2, 0.65];
        let ds = [0.1, 0.2, 0.7];
        let z = vec![0.0 as Real; nlat * nlon];
        let (mut s0, mut s1) = (z.clone(), z.clone());
        s0[nlon + 1] = 1e-4;
        s1[3] = -1.5e-4;
        let mut h = RunHealth::new(600.0, 21, 6.371e6, 0);
        h.record_vertical(600.0, &[&s0, &s1, &z], &ds, &lat, &lon, &sigma);
        // level 0 (lower face only): 1e-4·600/0.1 = 0.6; level 1: max(1e-4, 1.5e-4)·600/0.2
        // = 0.45; level 2 (upper face only): 1.5e-4·600/0.7 ≈ 0.13
        let v = h.vertical_courant_last;
        assert!((v.value - 0.6).abs() < 1e-6, "{}", v.value);
        assert_eq!(v.level, 0);
        assert!((v.lat - (-0.5f64).to_degrees()).abs() < 1e-12);
        assert!((v.lon - 1.0f64.to_degrees()).abs() < 1e-12);
        assert!((v.wind - 1e-4).abs() < 1e-9);
        assert_eq!(h.vertical_steps_above_warn, 0);
        // a stronger σ̇ below level 1: level 1 sees 4e-4·600/0.2 = 1.2, level 2 (its upper
        // face) 4e-4·600/0.7 ≈ 0.34; level 0 does not see that face
        s1[3] = -4e-4;
        h.record_vertical(1200.0, &[&s0, &s1, &z], &ds, &lat, &lon, &sigma);
        let v = h.vertical_courant_max;
        assert!((v.value - 1.2).abs() < 1e-6, "{}", v.value);
        assert_eq!(v.level, 1);
        assert!((v.lat - 0.5f64.to_degrees()).abs() < 1e-12);
        assert!((v.lon - 3.0f64.to_degrees()).abs() < 1e-12);
        assert_eq!(h.vertical_steps_above_warn, 1);
        assert_eq!(h.vertical_steps_above_limit, 1);
        assert_eq!(h.daily_vertical_courant_max.len(), 1);
        assert!((h.daily_vertical_courant_max[0] - 1.2).abs() < 1e-6);
        // the spectral record is untouched
        assert_eq!(h.steps, 0);
        assert_eq!(h.courant_max.value, 0.0);
        // a NaN face is the peak, at its own place (level 2 sees face 1 from above)
        s1[nlon + 2] = Real::NAN;
        h.record_vertical(1800.0, &[&s0, &s1, &z], &ds, &lat, &lon, &sigma);
        let v = h.vertical_courant_last;
        assert_eq!(v.value, f64::INFINITY);
        assert_eq!(v.level, 1);
        assert!((v.lat - (-0.5f64).to_degrees()).abs() < 1e-12);
        assert!((v.lon - 2.0f64.to_degrees()).abs() < 1e-12);
        assert_eq!(h.vertical_courant_max.value, f64::INFINITY);
    }
}
