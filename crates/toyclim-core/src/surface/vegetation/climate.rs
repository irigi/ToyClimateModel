//! The climate the vegetation sees, and the asynchronous iteration (design note §2, §4).
//!
//! One orbit is split into `n` equal parts (12, the Köppen rule of SPEC.md §9.4.9); per point the
//! accumulator keeps the time-weighted mean surface air temperature of each part and the mean
//! precipitation rate. At the end of the orbit it yields an [`AnnualClimate`]:
//! - T̄: time mean of `tas`;
//! - GDD₀ = 365.25 d × time mean of max(T̄ₖ − 273.15 K, 0) over the parts (with equal parts this is
//!   (365.25 d / n) Σₖ max(T̄ₖ − 273.15, 0)): degree-days per 365.25 days on any orbit;
//! - P: mean precipitation rate (converted to mm per 365.25 days where used);
//! - the snow-free fraction of the time: the share of the steps that end with no snow on the
//!   land. Zero means a snow-free season of zero length (permanent snow or ice, glacier cells
//!   at the snow cap included), and then the equilibrium is bare (owner, question 36 (d)).

use super::{Vegetation, DAYS_PER_YEAR, YEAR};

/// Freezing point used for the growing degree-days \[K\] (0 °C).
const T_ZERO: f64 = 273.15;

/// Relative round-off (in orbits) within which a time counts as an orbit boundary: times are
/// sums of steps, so a boundary can come out a few ulps early or late.
const BOUNDARY_TOL: f64 = 1e-9;

/// Whole orbits completed by time `t` \[s\], with a boundary missed by round-off counted.
fn orbits_done(t: f64, year: f64) -> f64 {
    let x = t / year;
    if (x - x.round()).abs() <= BOUNDARY_TOL {
        x.round()
    } else {
        x.floor()
    }
}

/// One orbit's climatology at a land point.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct AnnualClimate {
    /// Mean surface air temperature \[K\].
    pub t_mean: f64,
    /// Growing degree-days above 0 °C per 365.25 days \[K d\].
    pub gdd0: f64,
    /// Mean precipitation rate \[kg m⁻² s⁻¹\].
    pub precip: f64,
    /// Fraction of the time with no snow on the land (0 = permanent snow or ice).
    pub snow_free: f64,
}

impl AnnualClimate {
    /// Precipitation in mm per 365.25 days.
    pub fn precip_mm_per_year(&self) -> f64 {
        self.precip * YEAR
    }

    /// From the mean temperatures of equal parts of the orbit \[K\], the mean precipitation
    /// rate and the snow-free fraction of the time.
    pub fn from_parts(t_parts: &[f64], precip: f64, snow_free: f64) -> Self {
        let n = t_parts.len() as f64;
        AnnualClimate {
            t_mean: t_parts.iter().sum::<f64>() / n,
            gdd0: DAYS_PER_YEAR * t_parts.iter().map(|t| (t - T_ZERO).max(0.0)).sum::<f64>() / n,
            precip,
            snow_free,
        }
    }
}

/// Accumulates `tas` per part of the orbit and the precipitation, point by point, over `span`
/// orbits (the parts of successive orbits are pooled).
#[derive(Debug, Clone)]
pub struct ClimateAccumulator {
    /// Orbital period \[s\] and number of parts.
    pub year: f64,
    pub parts: usize,
    /// Orbits per climatology.
    pub span: usize,
    npts: usize,
    /// Σ tas Δt per point and part, Σ Δt per part, Σ P Δt and Σ (snow-free) Δt per point.
    t_sum: Vec<f64>,
    w_sum: Vec<f64>,
    p_sum: Vec<f64>,
    sf_sum: Vec<f64>,
    /// Index of the orbit at whose start the current climatology ends.
    end: i64,
    /// Steps whose midpoint is before this time \[s\] are not counted (after a restart).
    skip_until: f64,
}

impl ClimateAccumulator {
    /// Climatologies of `span` orbits of length `year` \[s\] in `parts` parts, for `npts` points,
    /// the first ending `span` orbits after time 0.
    pub fn new(year: f64, parts: usize, span: usize, npts: usize) -> Self {
        ClimateAccumulator {
            year,
            parts,
            span,
            npts,
            t_sum: vec![0.0; npts * parts],
            w_sum: vec![0.0; parts],
            p_sum: vec![0.0; npts],
            sf_sum: vec![0.0; npts],
            end: span as i64,
            skip_until: 0.0,
        }
    }

    /// Drop the sums and start a new climatology at time `t` \[s\]; it ends at the orbit
    /// boundary `span` orbits after the first boundary at or after `t`. Steps before that
    /// boundary are not counted, so the climatology holds exactly `span` full orbits.
    pub fn restart(&mut self, t: f64) {
        self.t_sum.fill(0.0);
        self.w_sum.fill(0.0);
        self.p_sum.fill(0.0);
        self.sf_sum.fill(0.0);
        // a time that is a boundary up to the round-off of summed steps counts as that
        // boundary (else a whole orbit would be skipped)
        let x = t / self.year;
        let first = if (x - x.round()).abs() <= BOUNDARY_TOL {
            x.round()
        } else {
            x.ceil()
        };
        self.skip_until = first * self.year;
        self.end = first as i64 + self.span as i64;
    }

    /// Add a step from time `t` \[s\] of length `dt` with `tas` \[K\], precipitation
    /// \[kg m⁻² s⁻¹\] and whether the land is free of snow at its end, per point. The step goes
    /// to the part of its midpoint. Returns the
    /// climatology when the step reaches the end of the span (it counts in full), else None.
    pub fn add(
        &mut self,
        t: f64,
        dt: f64,
        tas: &[f64],
        precip: &[f64],
        snow_free: &[bool],
    ) -> Option<Vec<AnnualClimate>> {
        let mid = t + 0.5 * dt;
        if mid < self.skip_until {
            return None;
        }
        let phase = (mid / self.year).rem_euclid(1.0);
        let k = ((phase * self.parts as f64) as usize).min(self.parts - 1);
        for p in 0..self.npts {
            self.t_sum[p * self.parts + k] += tas[p] * dt;
            self.p_sum[p] += precip[p] * dt;
            if snow_free[p] {
                self.sf_sum[p] += dt;
            }
        }
        self.w_sum[k] += dt;
        let reached = orbits_done(t + dt, self.year) as i64;
        if reached >= self.end {
            self.end = reached + self.span as i64;
            Some(self.finish())
        } else {
            None
        }
    }

    /// Restart state (PV in 3-D): the sums, the end of the current climatology and the start
    /// of the counted steps, and the shape (orbit, parts, span, points) that a load checks.
    /// Names are prefixed `veg_acc_`.
    pub fn save_arrays(&self) -> Vec<(&'static str, Vec<f64>)> {
        vec![
            (
                "veg_acc_shape",
                vec![
                    self.year,
                    self.parts as f64,
                    self.span as f64,
                    self.npts as f64,
                ],
            ),
            ("veg_acc_clock", vec![self.end as f64, self.skip_until]),
            ("veg_acc_t_sum", self.t_sum.clone()),
            ("veg_acc_w_sum", self.w_sum.clone()),
            ("veg_acc_p_sum", self.p_sum.clone()),
            ("veg_acc_sf_sum", self.sf_sum.clone()),
        ]
    }

    /// Restore from [`Self::save_arrays`]; `get` returns the array of a name. Refuses arrays of
    /// an accumulator with another orbit, number of parts, span or number of points.
    pub fn load_arrays(
        &mut self,
        mut get: impl FnMut(&str) -> Result<Vec<f64>, String>,
    ) -> Result<(), String> {
        let shape = get("veg_acc_shape")?;
        let want = [
            ("orbit", self.year),
            ("parts", self.parts as f64),
            ("span", self.span as f64),
            ("points", self.npts as f64),
        ];
        if shape.len() < want.len() {
            return Err("veg_acc_shape: wrong length".into());
        }
        for ((what, w), s) in want.iter().zip(&shape) {
            if w != s {
                return Err(format!(
                    "vegetation climatology in the restart has {what} {s}, this run {w}"
                ));
            }
        }
        let clock = get("veg_acc_clock")?;
        if clock.len() < 2 {
            return Err("veg_acc_clock: wrong length".into());
        }
        let mut take = |name: &str, out: &mut Vec<f64>| -> Result<(), String> {
            let a = get(name)?;
            if a.len() < out.len() {
                return Err(format!("{name}: wrong length"));
            }
            let n = out.len();
            out.copy_from_slice(&a[..n]);
            Ok(())
        };
        take("veg_acc_t_sum", &mut self.t_sum)?;
        take("veg_acc_w_sum", &mut self.w_sum)?;
        take("veg_acc_p_sum", &mut self.p_sum)?;
        take("veg_acc_sf_sum", &mut self.sf_sum)?;
        self.end = clock[0] as i64;
        self.skip_until = clock[1];
        Ok(())
    }

    /// The climatology accumulated so far; resets the sums. T̄ and GDD₀ weight every part of
    /// the orbit that has data equally (as [`AnnualClimate::from_parts`]), so a span that
    /// starts inside an orbit (after [`ClimateAccumulator::restart`] at any time) does not
    /// weight the seasons unevenly; P and the snow-free fraction are time means.
    pub fn finish(&mut self) -> Vec<AnnualClimate> {
        let wt: f64 = self.w_sum.iter().sum();
        let filled = self.w_sum.iter().filter(|&&w| w > 0.0).count() as f64;
        let out = (0..self.npts)
            .map(|p| {
                let (mut tm, mut g) = (0.0, 0.0);
                for k in 0..self.parts {
                    let w = self.w_sum[k];
                    if w > 0.0 {
                        let tk = self.t_sum[p * self.parts + k] / w;
                        tm += tk;
                        g += (tk - T_ZERO).max(0.0);
                    }
                }
                AnnualClimate {
                    t_mean: tm / filled,
                    gdd0: DAYS_PER_YEAR * g / filled,
                    precip: self.p_sum[p] / wt,
                    snow_free: self.sf_sum[p] / wt,
                }
            })
            .collect();
        self.t_sum.fill(0.0);
        self.w_sum.fill(0.0);
        self.p_sum.fill(0.0);
        self.sf_sum.fill(0.0);
        out
    }
}

/// Settings of the asynchronous coupling (`[vegetation]` years, relaxation, tolerance,
/// max_iterations).
#[derive(Debug, Clone, Copy)]
pub struct AsyncSettings {
    /// Orbits per iteration (used by the caller's climate run).
    pub years: usize,
    /// Weight w of the accelerated step x ← x + w (x* − x).
    pub relaxation: f64,
    /// Convergence: max |Δf|, |Δv| over land below this.
    pub tolerance: f64,
    pub max_iterations: usize,
}

impl Default for AsyncSettings {
    fn default() -> Self {
        AsyncSettings {
            years: 2,
            relaxation: 1.0,
            tolerance: 0.01,
            max_iterations: 20,
        }
    }
}

/// Outcome of [`iterate_asynchronous`].
#[derive(Debug, Clone, Default)]
pub struct AsyncReport {
    /// Largest change of f or v over land in each iteration.
    pub changes: Vec<f64>,
    pub converged: bool,
}

/// One accelerated step of every land point (climate `Some`) towards the equilibrium of its
/// climatology. Returns the largest change of f or v.
pub fn async_step(veg: &mut Vegetation, climates: &[Option<AnnualClimate>], w: f64) -> f64 {
    let mut change: f64 = 0.0;
    for (p, c) in climates.iter().enumerate() {
        if let Some(c) = c {
            let target = veg.params.equilibrium(c);
            change = change.max(veg.jump(p, target, w));
        }
    }
    change
}

/// The asynchronous iteration (design note §4): `run` runs the system with the vegetation
/// fixed for `settings.years` orbits and returns the climatology per point (None: no land);
/// `veg` gives the system's vegetation. Stops when the change is below the tolerance or after
/// `max_iterations` (then `converged` is false).
pub fn iterate_asynchronous<S>(
    sys: &mut S,
    settings: &AsyncSettings,
    mut run: impl FnMut(&mut S) -> Vec<Option<AnnualClimate>>,
    veg: impl Fn(&mut S) -> &mut Vegetation,
) -> AsyncReport {
    let mut rep = AsyncReport::default();
    for _ in 0..settings.max_iterations {
        let climates = run(sys);
        let change = async_step(veg(sys), &climates, settings.relaxation);
        rep.changes.push(change);
        if change < settings.tolerance {
            rep.converged = true;
            break;
        }
    }
    rep
}
