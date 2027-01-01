//! The books of the first two steps of a fresh start (question 434).
//!
//! The leapfrog scheme starts with one Euler step over Δt; the second step leaps over 2 Δt,
//! again from the initial state. So after it the air has exchanged 2 Δt F₂ with the surface and
//! with space, and nothing of F₁. The surface and the global budgets advance by Δt a step and
//! would hold Δt (F₁ + F₂). In step 2 of a fresh start they therefore get 2 F₂ − F₁ in place of
//! F₂. Without it an oversaturated start air rains out one and a half times at the ground.
//!
//! Land gets the correction of its water alone (rain, snow, evaporation), its heat stays F₂: its
//! skin jumps in step 1, so F₁ and F₂ are far apart, and 2 F₂ − F₁ of the heat makes the thin top
//! layer swing (test world, after step 2: 7.8 K off instead of 3.0). The ground's books hold what
//! the land got; the air's miss F₂ − F₁ of the land's heat, as in a start without the correction.
//!
//! Only the amounts are corrected (rain, snow, evaporation, the sea's heat, the flux at the top). The
//! skin temperatures, the stress and the friction velocity are states and stay those of step 2;
//! so do all output fields of step 2. A run that goes on from a restart is not touched, unless
//! the restart was written after the very first step: it carries F₁ for this.

use super::Primitive;
use crate::physics::driver::Exchange as X;
use crate::surface::{Surface, MAX_TILES, SLOT_ICE, SLOT_LAND, SLOT_OCEAN};

/// Values kept a point: the cell's fluxes, then evaporation and heat (with the melt and what
/// the evaporation takes from snow and ice) into the surface per land
/// area and per sea area, and the runoff.
pub(super) const N: usize = 11;
const CELL: [usize; 6] = [X::RAIN, X::SNOW, X::PRECIP, X::EVAP, X::TOA_NET, X::SFC_NET];
const LAND: usize = CELL.len();
const SEA: usize = LAND + 2;
/// What step 1 let run off the land as liquid, per cell area; written after the surface step.
const RUNOFF: usize = SEA + 2;

/// Tile fractions of point p, and the latent heat a tile's evaporation takes from its frozen
/// store \[J kg⁻¹\]: ice gives it all, land the share that comes from the snow.
fn tiles(sfc: Option<&Surface>, p: usize) -> ([f64; MAX_TILES], [f64; MAX_TILES]) {
    let mut lf = [0.0; MAX_TILES];
    let Some(s) = sfc else {
        return (lf, lf);
    };
    let f = s.fractions(p);
    lf[SLOT_ICE] = s.params.lf;
    if f[SLOT_LAND] > 0.0 {
        let (fs, beta) = s.land_cover(p);
        let b = fs + (1.0 - fs) * beta;
        lf[SLOT_LAND] = if b > 0.0 { s.params.lf * fs / b } else { 0.0 };
    }
    (f, lf)
}

/// The amounts of one point's exchange `e` with [`tiles`].
fn amounts(e: &[f64], (f, lf): &([f64; MAX_TILES], [f64; MAX_TILES])) -> [f64; N] {
    let mut a = [0.0; N];
    for (x, &i) in a.iter_mut().zip(&CELL) {
        *x = e[i];
    }
    let sea = f[SLOT_OCEAN] + f[SLOT_ICE];
    for (slot, at, w) in [
        (SLOT_LAND, LAND, 1.0),
        (SLOT_OCEAN, SEA, f[SLOT_OCEAN] / sea),
        (SLOT_ICE, SEA, f[SLOT_ICE] / sea),
    ] {
        if f[slot] > 0.0 {
            a[at] += w * e[X::TEVAP + slot];
            a[at + 1] +=
                w * (e[X::GROUND + slot] + e[X::MELT + slot] + lf[slot] * e[X::TEVAP + slot]);
        }
    }
    a
}

/// The amounts of every point, kept after step 1. `sfc` as it was for the physics.
pub(super) fn keep(exchange: &[f64], sfc: Option<&Surface>) -> Vec<f64> {
    exchange
        .as_chunks::<{ X::N }>()
        .0
        .iter()
        .enumerate()
        .flat_map(|(p, e)| amounts(e, &tiles(sfc, p)))
        .collect()
}

/// What [`settle`] has to do at one point.
#[derive(Debug, Clone, Copy, Default)]
pub(super) struct Rest {
    /// Snow laid on the ice here, to be taken back from the sea \[kg m⁻² of sea\].
    pub ice: f64,
    /// The land's correction \[kg m⁻² of land\]: into the bucket, into the snow, and how much of
    /// it is rain and dew taken back.
    pub liquid: f64,
    pub frozen: f64,
    pub back: f64,
}

/// Turn the exchange F₂ of step 2 into 2 F₂ − F₁, but for the land tile, whose water follows in
/// [`settle`]. The sea's part is spread evenly over open water and ice, whose shares may have
/// changed since step 1.
///
/// Where the ice is to give back more snow than lies on it, the rest has melted since. That much
/// is laid on it here, with its heat; [`settle`] takes it back as water.
pub(super) fn correct(
    exchange: &mut [f64],
    first: &[f64],
    mut sfc: Option<&mut Surface>,
    dt: f64,
) -> Vec<Rest> {
    let mut rest = vec![Rest::default(); first.len() / N];
    for (p, (e, f1)) in exchange
        .as_chunks_mut::<{ X::N }>()
        .0
        .iter_mut()
        .zip(first.as_chunks::<N>().0)
        .enumerate()
    {
        let t = tiles(sfc.as_deref(), p);
        let (a, (f, lf)) = (amounts(e, &t), t);
        for ((&i, x2), x1) in CELL.iter().zip(a).zip(f1) {
            e[i] += x2 - x1;
        }
        let Some(s) = sfc.as_deref_mut() else {
            continue;
        };
        for (slot, at) in [(SLOT_OCEAN, SEA), (SLOT_ICE, SEA)] {
            if f[slot] > 0.0 {
                e[X::TEVAP + slot] += a[at] - f1[at];
                e[X::GROUND + slot] += a[at + 1] - f1[at + 1] - lf[slot] * (a[at] - f1[at]);
            }
        }
        if f[SLOT_LAND] > 0.0 {
            // CELL holds rain and snow first
            let (rain, snow) = (a[0] - f1[0], a[1] - f1[1]);
            let evap = a[LAND] - f1[LAND];
            let from_snow = if s.params.lf > 0.0 {
                evap * lf[SLOT_LAND] / s.params.lf
            } else {
                0.0
            };
            rest[p].liquid = (rain - (evap - from_snow)) * dt;
            rest[p].frozen = (snow - from_snow) * dt;
            let dew = (-f1[LAND]).max(0.0) - (-a[LAND]).max(0.0);
            rest[p].back = ((-rain).max(0.0) + dew.max(0.0)) * dt;
            // the land keeps F₂'s heat; the heat of the snow that settle moves is booked there
            e[X::SFC_NET] -= f[SLOT_LAND] * (a[LAND + 1] - f1[LAND + 1] - s.params.lf * snow);
        }
        let back = -e[X::SNOW] * dt;
        // prescribed ice without snow on it has no such store
        let store = !s.params.fixed || s.prescribed.as_ref().is_some_and(|x| x.snow_cap > 0.0);
        if f[SLOT_ICE] > 0.0 && store {
            let d = back * f[SLOT_ICE] / (f[SLOT_OCEAN] + f[SLOT_ICE]) - s.ice_snow[p];
            if d > 0.0 {
                s.ice_snow[p] += d;
                rest[p].ice = d;
                for slot in [SLOT_OCEAN, SLOT_ICE] {
                    e[X::GROUND + slot] += s.params.lf * d / dt;
                }
            }
        }
    }
    rest
}

/// After the surface step: the sea gives back the water laid on the ice, and the land's snow and
/// bucket get their correction. No temperature is touched: snow comes and goes with its latent
/// heat, which is booked; snow to be taken back that has melted since is taken as water. Water
/// taken back comes first out of what ran off in the two steps, then out of the bucket; what a
/// bucket still lacks comes out of the runoff.
pub(super) fn settle(s: &mut Surface, exchange: &mut [f64], first: &[f64], rest: &[Rest], dt: f64) {
    for (p, ((e, f1), r)) in exchange
        .as_chunks_mut::<{ X::N }>()
        .0
        .iter_mut()
        .zip(first.as_chunks::<N>().0)
        .zip(rest)
        .enumerate()
    {
        let fl = s.land_fraction[p];
        s.fluxes.ocean_uptake[p] -= (1.0 - fl) * r.ice / dt;
        if fl > 0.0 {
            let (lf, cap) = (s.params.lf, s.params.snow_cap);
            // what this step let run off, as ice from snow at the cap and as water
            let ran = s.fluxes.runoff[p] * dt / fl;
            let ice = if s.snow[p] >= cap && lf > 0.0 {
                (s.fluxes.ice_cap[p] * dt / (fl * lf)).clamp(0.0, ran.max(0.0))
            } else {
                0.0
            };
            let kept = (-r.frozen).clamp(0.0, ice);
            let all = s.snow[p] + r.frozen + kept;
            let snow = all.clamp(0.0, cap);
            let (melted, shed) = ((-all).max(0.0), (all - snow).max(0.0) - kept);
            e[X::SFC_NET] -= fl * lf * (snow + shed - s.snow[p]) / dt;
            s.fluxes.ice_cap[p] += fl * lf * shed / dt;
            s.snow[p] = snow;

            let (w, capacity) = (s.bucket[p] + r.liquid - melted, s.bucket_capacity(p));
            let back = (r.back + melted)
                .min(f1[RUNOFF] * dt / fl + ran - ice)
                .min(capacity - w)
                .max(0.0);
            s.bucket[p] = (w + back).clamp(0.0, capacity);
            s.fluxes.runoff[p] += fl * (shed + w - s.bucket[p]) / dt;
        }
    }
}

/// What the two steps hand on between the correction and [`Primitive::first_step_settle`].
pub(super) struct Corrected {
    real: Vec<f64>,
    first: Vec<f64>,
    rest: Vec<Rest>,
}

impl Primitive {
    /// Before the surface step: keeps the amounts in step 1; in step 2 of a fresh start puts the
    /// corrected exchange in the place of the real one.
    pub(super) fn first_step_books(&mut self) -> Option<Corrected> {
        if self.steps == 0 {
            self.first_step = Some(keep(&self.physics.exchange, self.surface.as_ref()));
            return None;
        }
        let first = self.first_step.take()?;
        let real = self.physics.exchange.clone();
        let rest = correct(
            &mut self.physics.exchange,
            &first,
            self.surface.as_mut(),
            self.settings.dt,
        );
        Some(Corrected { real, first, rest })
    }

    /// The surface step; in step 2 of a fresh start the land gets the real exchange.
    pub(super) fn first_step_surface(&mut self, corrected: Option<&Corrected>, frac: f64, dt: f64) {
        if let Some(s) = self.surface.as_mut() {
            let ex = &self.physics.exchange;
            s.apply_sea_land(ex, corrected.map_or(ex, |c| &c.real), frac, dt);
        }
    }

    /// After the surface step: keeps the runoff in step 1, settles the corrected step 2.
    pub(super) fn first_step_settle(&mut self, corrected: Option<&Corrected>) {
        let Some(s) = self.surface.as_mut() else {
            return;
        };
        if let Some(c) = corrected {
            settle(
                s,
                &mut self.physics.exchange,
                &c.first,
                &c.rest,
                self.settings.dt,
            );
        } else if let Some(f) = self.first_step.as_mut() {
            keep_runoff(f, s);
        }
    }

    /// After the books: the real exchange of step 2 again, for the output.
    pub(super) fn first_step_done(&mut self, corrected: Option<Corrected>) {
        if let Some(c) = corrected {
            self.physics.exchange = c.real;
        }
    }
}

/// Write the liquid runoff of step 1 into the amounts kept. Land at the snow cap sheds ice.
pub(super) fn keep_runoff(first: &mut [f64], s: &Surface) {
    for (p, f) in first.as_chunks_mut::<N>().0.iter_mut().enumerate() {
        if s.snow[p] < s.params.snow_cap {
            f[RUNOFF] = s.fluxes.runoff[p];
        }
    }
}
