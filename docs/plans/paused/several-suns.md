PAUSED (owner, 2026-12-16). Do not start without the owner's explicit go-ahead (SPEC.md P11).

# Planets with two suns

Written from the code at cfd32c2; nothing was built or run. [M] = from memory, check in the paper. Paths are under
`crates/toyclim-core/src/` unless they start with another folder.

## What it opens

Planets circling a close pair of stars: two suns in the sky, double shadows, sunlight that pulses with the orbit of the
pair, short eclipses of one sun by the other, and two colours of light with different effect on ice and water vapour.

**Two kinds, very different in value:**

- **Around both stars (close pair).** Both suns matter. Everything below is about this kind.
- **Around one star with a distant companion.** The companion gives almost nothing: at 11 to 36 times the Earth–Sun distance
  and half the Sun's light, 5.4 to 0.5 W m⁻² against 1361. Its real effect is to stretch the planet's orbit over thousands
  of years; that is an eccentricity the user can already set. No new code.

## What the model does today

- One star in the config (`config/v2.rs:144`), one sun position (`system/orbit.rs:129`), one flux and one zenith
  angle per column (`physics/driver.rs:406-419, 488-506`).
- The solver takes one beam: `s0`, `mu0` and one set of spectral weights (`physics/radiation/solver.rs:99-112`), although
  SPEC.md §9.4.1 says "the interface takes a list". One vector of weights per run (`physics/radiation/mod.rs:60-92`).
- Held radiation keeps shortwave per unit of one incoming flux (`physics/radiation/held.rs`): with two suns, one per sun.
- The viewer asks for one sun (`crates/toyclim-godot/src/lib.rs:312`, `crates/toyclim-godot/src/archive.rs:178`).

So this is not a small switch: the single sun runs through config, orbit, driver, solver, held radiation and viewer.

## Method

The two stars follow a Kepler ellipse around their common centre of mass; the planet follows its own ellipse around that
centre. Each star is one beam with its own flux, direction and spectrum. Shortwave is linear in the incoming light, so the
beams are solved one after the other and added; the longwave is solved once.

| Example (my arithmetic, circular) | Pair at 0.2 AU, two equal Suns, planet at 1.4 AU | Pair at 0.2 AU, 1 + 0.3 solar masses (light 1 + 0.01), planet at 1 AU |
|---|---|---|
| Period of the pair | 23 days | 29 days |
| Sunlight over that period | about −0.5 to +1.5 % | about −8 to +10 % |
| Largest distance of the suns in the sky | 8° | 11° |

The unequal pair pulses more, because the bright star itself moves. Over an ocean the heat capacity hides most of it.

**Rejected:** planets circling at less than the stability limit (Holman & Wiegert 1999, AJ [M]: about 2.4 times the pair's
distance for equal masses, circular): refuse with a message; full three-body motion of the planet; one mean star with the
summed light as the final answer (it is the first version below, and the control run).

## Steps, tests first

1. **Orbits, no climate.** Centre of mass at rest; both periods from Kepler; flux range of the two examples above; suns'
   distance in the sky. The mean over time slightly exceeds that of a single central star: compute it, do not force it.
2. **First version: one beam with the summed, changing flux** from the middle of the two suns, weighted by light, with
   spectral weights of the summed light. Needs only orbit and config. Test: two equal stars at distance 0 give the same
   bytes as one star with the summed luminosity and the same spectrum.
3. **Beam list in the solver, column.** Two beams of half the flux at the same angle equal one beam to 1e-12 relative; one
   beam goes through the old path byte for byte; energy closed to 1e-6 W m⁻² with one sun below the horizon.
4. **Held radiation per beam:** one block per beam; restart continuation exact. Old restarts with one beam still load.
5. **Mutual eclipses:** the disc-overlap function of `moons.md` step 2. Skip it if that plan was not done; for the equal pair
   above it removes light during about 3 % of the time, only when the orbits lie in nearly one plane.
6. **3-D, T21 aquaplanet:** (a) one star, (b) step 2, (c) two beams. Predict first: (b) − (c) is small, since the suns
   stand within 8–11° of each other. **If it is below the year-to-year noise, the two-beam code is for the picture, not for
   the climate: say so.**
7. **Viewer:** two discs, two shadow terminators. Separate task, after the owner has seen step 6.

Cost: shortwave twice, only where both suns are up. Skip a beam below the horizon.

## Compare with

- Popp & Eggl (2017), Nature Communications, *Climate variations on Earth-like circumbinary planets* [M]: the main
  reference: 3-D climate, pulsing sunlight, small effect on the mean climate.
- Haghighipour & Kaltenegger (2013), ApJ [M]: habitable zone around two stars with weighted spectra; use for step 2.
- Wolf et al. (2020), JGR Planets [M]: response of land and water planets to circumbinary light.

Also fetch: Holman & Wiegert (1999) for the limit, with its full formula.

## Likely failures

| Sign | Cause and answer |
|---|---|
| Temperature drifts with the pair's period | the averaging window cuts pair orbits; average over whole ones |
| Monthly maps look noisy | 12 months of the planet's year are no multiple of 23 days. Use many years |
| Energy error when one sun sets | `mu_min` clipping (`physics/radiation/mod.rs:98`) must act per beam |
| `spin = "synchronous"` with two suns | has no fixed noon: refuse |
| `diurnal = false` | daily means add per star; allowed, but test it separately |

## Proposals for SPEC.md (owner)

P-5: two stars, planet around both, outside the stability limit, total light within 0.3–1.5 of Earth's **at its maximum**.
§9.4.1: correct the sentence on the beam list, or do step 3.

## Smallest useful version, and where to stop

**Steps 1 and 2:** a planet with pulsing sunlight of mixed colour, no change in the radiation code. It probably holds most
of the climate effect. Go on to step 3 only for close suns of very different colour, or if reflected light from a giant
planet (`moons.md`) is wanted: both need the same beam list.

**Depends on:** nothing. **The owner decides:** whether two suns are wanted for the climate (stop after step 2) or also for
the picture (steps 3 and 7).
