PAUSED (owner, 2026-12-16). Do not start without the owner's explicit go-ahead (SPEC.md P11).

# Habitable moons of giant planets

Written from the code at cfd32c2; nothing was built or run. [M] = from memory, check in the paper. Paths are under
`crates/toyclim-core/src/` unless they start with another folder.

## What it opens

Large moons of giant planets in the habitable zone: days of 1.5 to 20 Earth days set by the orbit, a giant fixed in the
sky of one hemisphere, an eclipse at every local noon below it, heat from the interior, and light and heat from the giant.

## What the model does today

- **The long day already works.** A moon locked to its planet turns once per moon orbit relative to the stars, and the star
  still rises and sets. That is `spin = "free"` with `rotation_period` = the moon's period and `semi_major_axis` = the
  *planet's* orbit: `system/orbit.rs:136` moves the substellar point at the synodic rate. `spin = "synchronous"` is wrong
  for a moon: it locks to the star (`config/v2.rs:449-451`).
- No eclipses: `Orbit::sun` (`system/orbit.rs:129`) returns the flux of an unobstructed star.
- No interior heat: the soil has zero flux at the bottom (`surface/soil.rs:1-2`), and the ocean's prescribed q-flux is
  re-centred to a zero global mean (`surface/ocean_slab.rs:13-15`).
- No light or heat from above except the star: the downward longwave at the top is 0 (`physics/radiation/solver.rs:377-378`),
  and a column sees one beam (`physics/radiation/solver.rs:99-112`).
- SPEC.md P-5 lists moons as "nothing is tested".

## Method

1. **Geometry.** Moon locked to its planet, circular moon orbit, spin axis = orbit normal. The giant stays at a fixed point
   of the moon's sky: zenith at (0°, `sub_planet_lon`). `[orbit]` stays the giant's orbit around the star; its
   `obliquity` is then the tilt of the moon's orbital plane against the star's orbit.
2. **Eclipse.** θ = angle between the star's direction (declination, substellar longitude: already computed) and the
   giant's. Covered share of the stellar disc = overlap of two discs with angular radii asin(R_p/a_m) and R_star/a_p, for a
   uniform stellar disc. The flux of `SunPosition` is multiplied by (1 − share). One factor for the whole moon: an
   Earth-sized moon at 1 million km shifts the giant by ±0.36° against its own radius of about 4°.
3. **Interior heat.** A uniform flux F [W m⁻²] given by the user. The formula below is only printed beside it.
   - Land: F·Δt goes into the lowest soil layer.
   - Ocean: F is added to the mixed layer. Under ice it melts the base, so ice settles near h = k_i ΔT / F.
4. **Heat of the giant.** Downward longwave at the top, σT_p⁴ (R_p/a_m)² cos z on the hemisphere that sees it, spread over
   the longwave bands with the Planck fractions at T_p.
5. **Light reflected by the giant.** Last, and only after the beam list of `several-suns.md` exists.

| Size of each effect (my arithmetic, Jupiter-size giant) | a = 5.9 R_p | 15 R_p | 27 R_p |
|---|---|---|---|
| Moon period | 1.8 d | 7.2 d | 16.9 d |
| Longest eclipse | 2.3 h | 3.7 h | 4.9 h |
| Starlight lost to eclipses, moon orbit in the star's plane | 5.4 % | 2.1 % | 1.2 % |
| Heat of a 255 K giant, giant at zenith | 6.9 W m⁻² | 1.1 | 0.3 |
| Reflected light at full phase, S 1361, albedo 0.4, zenith | 10 W m⁻² | 1.6 | 0.5 |

So eclipses and interior heat matter, and the giant's light and heat matter only for close moons.

Tidal heating [M]: F = (21/2)(k₂/Q) G M_p² R⁵ n e² / a⁶ / (4πR²). For an Earth-size moon with k₂/Q = 0.01 at 5.9 R_p:
63 W m⁻² at e = 0.004, 390 at e = 0.01; at 15 R_p and e = 0.01, 0.35 W m⁻². It depends on e² and a⁻⁷·⁵, so a wrong input
is worse than none: hence the direct flux.

**Rejected:** a three-body orbit (changes nothing the climate sees in a decade); the moon's own change of distance to the
star (flux ±2a_m/a_p, about ±2.5 % at 27 R_p: record it, do not model it); eclipses per grid point (a correction of minutes); a
latitude pattern of tidal heating (depends on an unknown interior); reusing the q-flux for F (it is re-centred to zero).

## Changes, all off by default

| Place | Change |
|---|---|
| `config/v2.rs`, `system/orbit.rs` | `[orbit.moon]`: `planet_mass`, `planet_radius`, `semi_major_axis`, `sub_planet_lon`, `planet_temperature`; `Option`, `None` by default, skipped in `meta.json` when absent (as `p2_insolation`, `system/orbit.rs:40`) |
| `system/star.rs` | stellar radius, derived from L and T_eff |
| `surface/`, `primitive/mod.rs` | `[surface] interior_heat`; a budget term beside `qflux` (`primitive/mod.rs:296-300`) |
| `physics/radiation/solver.rs` | optional `lw_top` in `Boundary`; without it the code path is the present one |

With `[orbit.moon]` the rotation rate is derived from the moon's period, and an explicit one is checked by
`derive::checked_override`. `spin` other than "free" and `diurnal = false` are refused: a daily mean cannot carry an eclipse
that always falls at the same local hour.

## Steps, tests first

1. **Moon orbit.** Period from Kepler; Io and Titan within 0.5 % of their published periods. Solar day =
   1/(1/P_moon − 1/P_star). Refuse a moon outside half the Hill radius, a(M_p/3M_star)^(1/3) [M].
2. **Eclipse function**, against closed forms: zero when the discs do not touch; full at θ = 0; half the disc at θ = the
   giant's radius to 1 % when the star is small; lost flux over one solar day = asin(R_p/a_m)/π to 1 %; with a 10° tilt the
   eclipses come in two seasons and vanish between them.
3. **Time step.** The same loss sampled at Δt 20 min, two orbits: within 5 % of step 2. If not, average the factor over
   the step.
4. **Column.** Eclipse on: the energy budget closes to 1e-6 W m⁻². `[radiation] interval` > 0: `held.rs:90-100` scales by
   the current insolation, so a call made during totality must still return finite per-unit fluxes; test that first.
5. **Interior heat, single column.** The energy gained over a year equals F·t to 1e-9 relative, over land, open water and
   ice. Ice thickness settles at k_i ΔT/F within 2 % for F = 2 and 5 W m⁻².
6. **Heat of the giant, column.** With `lw_top` > 0 and no absorber the surface receives it all; energy closes to 1e-6.
7. `scripts/regress` at 1 and 4 threads: byte-identical with no moon block.
8. **3-D, T21 aquaplanet with slab.** (a) Earth twin with a 7-day day, (b) the same plus eclipses, (c) plus 2 W m⁻² inside.
   Predict first: the loss of 2.1 % is about 5 W m⁻² absorbed; its place is the sub-planet hemisphere.

## Compare with

- Haqq-Misra & Heller (2018), *Exploring exomoon atmospheres with an idealized general circulation model*, MNRAS [M]: the
  3-D reference, includes the giant's heat. Read it before fixing step 8.
- Heller & Barnes (2013), *Exomoon habitability constrained by illumination and tidal heating*, Astrobiology [M]: orbit
  means of every flux; use its table for steps 2 and 6.
- Forgan & Kipping (2013) [M]: an energy-balance model with eclipses.

Also fetch: Peale, Cassen & Reynolds (1979) or Jackson et al. (2008) for the tidal formula; Hinkel & Kane (2013).

## Likely failures

| Sign | Cause and answer |
|---|---|
| "Not equilibrated" for ever | `tools/equilibrium.py` expects net TOA = 0 up to the closure residual. With interior heat the planet must lose F. Add F to the residual in the tool; never widen its limit |
| P5-style albedo rows look wrong | `rsdt` falls with eclipses: divide by the eclipsed, not the nominal, instellation |
| Eclipse at midnight | sign of `sub_planet_lon`: the star must pass the giant's point at that point's noon |
| Humidity abort with large F | the moon is near a runaway greenhouse. Record as outside P-5; do not raise the 0.1 kg/kg limit |
| Ice thinner than expected under F | check the 50 m cap (`surface/sea_ice.rs:142`) and the concentration rule: sic = min(1, h/0.5 m) opens leads below 0.5 m |

## Proposals for SPEC.md (owner)

P-5: move "moons" to supported, with limits (moon locked to its planet, circular orbit, F ≤ 10 W m⁻²). P11: name the keys.
Section 9.5.2: the equilibrium test counts interior heat.

## Smallest useful version, and where to stop

**Steps 1–5 and 7:** long day, eclipses, interior heat. This is most of what is special about a moon and needs neither new
radiation nor a second beam. Stop there unless the owner wants moons closer than about 10 R_p; only then step 6, and
reflected light only after `several-suns.md`.

**Depends on:** nothing. **The owner decides:** whether moon orbits may be eccentric (the giant would then librate in the
sky); which giant and moon to use for step 8; whether the viewer should draw the giant.
