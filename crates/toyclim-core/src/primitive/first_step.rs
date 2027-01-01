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
/// the evaporation takes from snow and ice) into the surface per land area and per sea area.
pub(super) const N: usize = 10;
const CELL: [usize; 6] = [X::RAIN, X::SNOW, X::PRECIP, X::EVAP, X::TOA_NET, X::SFC_NET];
const LAND: usize = CELL.len();
const SEA: usize = LAND + 2;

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
        .chunks_exact(X::N)
        .enumerate()
        .flat_map(|(p, e)| amounts(e, &tiles(sfc, p)))
        .collect()
}

/// Turn the exchange F₂ of step 2 into 2 F₂ − F₁. The sea's part is spread evenly over open
/// water and ice, whose shares may have changed since step 1.
pub(super) fn correct(exchange: &mut [f64], first: &[f64], sfc: Option<&Surface>, dt: f64) {
    for (p, (e, f1)) in exchange
        .chunks_exact_mut(X::N)
        .zip(first.chunks_exact(N))
        .enumerate()
    {
        let t = tiles(sfc, p);
        let (a, (f, lf)) = (amounts(e, &t), t);
        for ((&i, x2), x1) in CELL.iter().zip(a).zip(f1) {
            e[i] += x2 - x1;
        }
        let Some(s) = sfc else { continue };
        for (slot, at) in [(SLOT_LAND, LAND), (SLOT_OCEAN, SEA), (SLOT_ICE, SEA)] {
            if f[slot] > 0.0 {
                e[X::TEVAP + slot] += a[at] - f1[at];
                e[X::GROUND + slot] += a[at + 1] - f1[at + 1] - lf[slot] * (a[at] - f1[at]);
            }
        }
        // less snow than step 1 brought: no more can be taken back than lies there; the rest
        // has melted and is taken back as rain, with the heat that the melting took
        let mut least = e[X::SNOW].min(0.0);
        if f[SLOT_LAND] > 0.0 {
            least = least.max(-s.snow[p] / dt);
        }
        if f[SLOT_ICE] > 0.0 {
            let a = f[SLOT_ICE] / (f[SLOT_OCEAN] + f[SLOT_ICE]);
            least = least.max(-s.ice_snow[p] / (a * dt));
        }
        let melted = least - e[X::SNOW];
        if melted > 0.0 {
            e[X::SNOW] = least;
            e[X::RAIN] -= melted;
            for slot in [SLOT_LAND, SLOT_OCEAN, SLOT_ICE] {
                e[X::GROUND + slot] += s.params.lf * melted;
            }
        }
    }
}

impl Primitive {
    /// Keeps the amounts in step 1; in step 2 of a fresh start puts the corrected exchange in
    /// place and returns the real one, to be put back after the books.
    pub(super) fn first_step_books(&mut self) -> Option<Vec<f64>> {
        if self.steps == 0 {
            self.first_step = Some(keep(&self.physics.exchange, self.surface.as_ref()));
            return None;
        }
        let first = self.first_step.take()?;
        let real = self.physics.exchange.clone();
        correct(
            &mut self.physics.exchange,
            &first,
            self.surface.as_ref(),
            self.settings.dt,
        );
        Some(real)
    }
}
