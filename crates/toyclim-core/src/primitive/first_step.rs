//! The books of the first two steps of a fresh start (question 434).
//!
//! The leapfrog scheme starts with one Euler step over Δt; the second step leaps over 2 Δt,
//! again from the initial state. So after it the air has exchanged 2 Δt F₂ with the surface and
//! with space, and nothing of F₁. The surface and the global budgets advance by Δt a step and
//! would hold Δt (F₁ + F₂). In step 2 of a fresh start they therefore get 2 F₂ − F₁ in place of
//! F₂. Without it an oversaturated start air rains out one and a half times at the ground.
//!
//! Only the amounts are corrected (rain, snow, evaporation, heat, the flux at the top). The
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

/// Turn the exchange F₂ of step 2 into 2 F₂ − F₁. The sea's part is spread evenly over open
/// water and ice, whose shares may have changed since step 1.
///
/// Where a tile is to give back more snow than lies on it, the rest has melted since. That much
/// is laid on it here, with its heat; [`settle`] takes it back as water. Returns what was laid on
/// the land and on the ice, per land and per sea area \[kg m⁻²\].
pub(super) fn correct(
    exchange: &mut [f64],
    first: &[f64],
    mut sfc: Option<&mut Surface>,
    dt: f64,
) -> Vec<[f64; 2]> {
    let mut laid = vec![[0.0; 2]; first.len() / N];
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
        for (slot, at) in [(SLOT_LAND, LAND), (SLOT_OCEAN, SEA), (SLOT_ICE, SEA)] {
            if f[slot] > 0.0 {
                e[X::TEVAP + slot] += a[at] - f1[at];
                e[X::GROUND + slot] += a[at + 1] - f1[at + 1] - lf[slot] * (a[at] - f1[at]);
            }
        }
        let back = -e[X::SNOW] * dt;
        if f[SLOT_LAND] > 0.0 && back > s.snow[p] {
            let d = back - s.snow[p];
            s.snow[p] += d;
            laid[p][0] = d;
            // with more snow on it, more of the evaporation comes from the snow
            let share = tiles(Some(s), p).1[SLOT_LAND] - lf[SLOT_LAND];
            e[X::GROUND + SLOT_LAND] += s.params.lf * d / dt - share * e[X::TEVAP + SLOT_LAND];
        }
        // prescribed ice without snow on it has no such store
        let store = !s.params.fixed || s.prescribed.as_ref().is_some_and(|x| x.snow_cap > 0.0);
        if f[SLOT_ICE] > 0.0 && store {
            let d = back * f[SLOT_ICE] / (f[SLOT_OCEAN] + f[SLOT_ICE]) - s.ice_snow[p];
            if d > 0.0 {
                s.ice_snow[p] += d;
                laid[p][1] = d;
                for slot in [SLOT_OCEAN, SLOT_ICE] {
                    e[X::GROUND + slot] += s.params.lf * d / dt;
                }
            }
        }
    }
    laid
}

/// After the corrected surface step: the sea gives back the water laid on the ice, and rain
/// taken back from land comes first out of what ran off in step 1, then out of the bucket. What a
/// bucket still lacks comes out of the runoff.
pub(super) fn settle(s: &mut Surface, exchange: &[f64], first: &[f64], laid: &[[f64; 2]], dt: f64) {
    for (p, (e, f1)) in exchange
        .as_chunks::<{ X::N }>()
        .0
        .iter()
        .zip(first.as_chunks::<N>().0)
        .enumerate()
    {
        let fl = s.land_fraction[p];
        s.fluxes.ocean_uptake[p] -= (1.0 - fl) * laid[p][1] / dt;
        if fl > 0.0 {
            let taken = laid[p][0] - e[X::RAIN] * dt;
            s.bucket[p] -= laid[p][0];
            let room = s.bucket_capacity(p) - s.bucket[p];
            let back = taken.min(f1[RUNOFF] * dt / fl).min(room);
            let d = back.max(-s.bucket[p]).max(0.0);
            s.bucket[p] += d;
            s.fluxes.runoff[p] -= fl * d / dt;
        }
    }
}

/// What the two steps hand on between the correction and [`Primitive::first_step_settle`].
pub(super) struct Corrected {
    real: Vec<f64>,
    first: Vec<f64>,
    laid: Vec<[f64; 2]>,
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
        let laid = correct(
            &mut self.physics.exchange,
            &first,
            self.surface.as_mut(),
            self.settings.dt,
        );
        Some(Corrected { real, first, laid })
    }

    /// After the surface step: keeps the runoff in step 1, settles the corrected step 2.
    pub(super) fn first_step_settle(&mut self, corrected: Option<&Corrected>) {
        let Some(s) = self.surface.as_mut() else {
            return;
        };
        if let Some(c) = corrected {
            settle(
                s,
                &self.physics.exchange,
                &c.first,
                &c.laid,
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
