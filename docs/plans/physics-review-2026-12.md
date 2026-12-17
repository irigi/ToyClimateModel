# Review of the core physics code, December 2026

Read at origin/main `20a1362` on 2026-12-16 and 17. Findings only: no model code was changed. Every finding was
checked with a small calculation, a throw-away test or a T21 run of 6 days (aquaplanet with fixed SST, mean of
days 3–6); those tests and the temporary switches they needed were not committed. The 6-day runs show the direct
effect on radiation, not a climate.

**For the running Earth retuning: nothing found that should stop or change it.** No finding below changes a result
at about 1 bar with a resolved diurnal cycle, except where a row says so.

CONFIRMED = the wrong behaviour was reproduced. PLAUSIBLE = follows from the code, effect not measured.

## Findings, by consequence

### 1. Low cloud is decided at Earth's pressure levels on every planet — CONFIRMED

**Where:** `physics/clouds/low.rs:65, 100, 108` (700 hPa, 750 hPa) and `physics/clouds/mod.rs:137, 143, 147`
(`freeze_dry_pressure` 75 000 Pa, `inv_pressure` 75 000 Pa, `low_thickness_pressure` 68 000 Pa). None is scaled with
the surface pressure. The other bounds of the same scheme are in σ, so the two drift apart.

**What happens** (column test, moist adiabat over 300 K water, L26):

| Surface pressure | Stability stratus | Layers counted as "low" |
|---|---|---|
| 0.1–0.7 bar | never forms: 700 hPa, or a level below 750 hPa, is not in the column | 0–1 of 26 |
| 1 bar | law gives 0.63, placed at σ 0.79 | 6 |
| 1.5 bar | law gives 1.00, placed at σ 0.51 | 8 |
| 3 bar | law gives 0.39, at σ 0.87 (285 K water: σ 0.27) | 12 |
| 5 bar | law gives 1.00, placed at σ 0.16, in the upper troposphere | 16 |
| 10 bar | law gives 1.00, placed at σ 0.085, above the scheme's own cloud top | 20 |

Below 0.68 bar the 320 m thickness limit and the freeze-dry factor are also off everywhere. At 10 bar both act on
most of the column: cold air above is dry in absolute terms, so its cloud is cut to the minimum factor of 0.15.

**Size** (6-day runs; "scaled" multiplies all the bounds by p₀ / 1 bar):

| Surface pressure | Absorbed sunlight, code as is | Scaled | Cloud cover, as is → scaled |
|---|---|---|---|
| 0.5 bar | 260.7 W m⁻² | 252.8 | 0.72 → 0.84 |
| 2 bar | 258.9 | 265.1 | 0.60 → 0.51 |
| 10 bar | 225.9 | 180.5 | 0.10 → 0.71 |

The scaled form is a comparison, not the truth: how Klein and Hartmann's law carries over to another pressure is a
physics decision. The table shows that the choice is worth 6–8 W m⁻² at 0.5 and 2 bar and 45 W m⁻² at 10 bar.

**Reached by:** every cloudy case away from 1 bar, so the P7 pressure series (SPEC.md P7 item 9: 0.3, 1, 3 bar).
The existing 0.3 and 3 bar cases (Kaspi and Showman) use gray radiation without clouds and are not affected.
**Accepted Earth:** unchanged at sea level. Over high ground (Tibet, Antarctica) the same bounds switch the limits
off; for freeze-dry that copies CAM and is documented. **Retuning:** not affected, but the seven knobs are fitted with
these bounds, so a later change must leave 1 bar bitwise unchanged.

Same family, effect not separated: no cloud above σ 0.1 (`sigma_min`), which is 1 bar on a 10-bar planet; the sponge
below σ 0.02, which is 200 hPa there; the ascent gate of 0.1 Pa s⁻¹ (`low_omega`), although ω grows with pressure
and gravity for the same wind.

### 2. Daily-mean sunlight uses a fixed zenith angle and reflects too much — CONFIRMED

**Where:** `system/orbit.rs:184` returns cos zenith 0.5 at every latitude and season when `diurnal = false`. The doc
comment (line 176) promises "the insolation-weighted value", which is 0.79 at the equator at equinox.

**Failing case:** an Earth-like aquaplanet with `diurnal = false`. Absorbed sunlight is 245.3 W m⁻² against 265.4
with the diurnal cycle; the cloud shortwave effect is −56.6 against −39.1 W m⁻². With the
insolation-weighted angle put in as a test it is 259.0, so about two thirds of the 20 W m⁻² gap comes from the fixed 0.5;
the rest is the averaging itself.

**Reached by:** any new case with `diurnal = false` and the semi-gray scheme. No committed case combines daily-mean
sun with the diagnostic clouds. **Accepted Earth and retuning:** not affected (diurnal cycle on).

### 3. The sun's longitude is wrong for an oblique planet in synchronous or slow rotation — CONFIRMED

**Where:** `system/orbit.rs:136`. The substellar longitude advances with the solar (ecliptic) longitude L_s; it should
advance with the right ascension, atan2(cos ε sin L_s, cos L_s). For the locked case (line 132) the longitude is held
fixed, but with obliquity the true point traces a figure of eight.

**Size** (synchronous, circular orbit, 1361 W m⁻², against exact geometry):

| Obliquity | Largest longitude error | Annual-mean sunlight error, rms / largest |
|---|---|---|
| 23° | 2.5° | 0.8 / 14 W m⁻² |
| 45° | 9.9° | 5.9 / 57 |
| 60° | 19.5° | 16 / 100 |
| 90° | 90° | 71 / 207 |

In the 3:2 resonance at 60° the rms is 8 W m⁻². The global mean is right in every case. With 365 rotations per year
the error averages out to below 0.1 W m⁻². **Reached by:** no committed case; the supported envelope (SPEC.md P-5)
allows the combination. **Accepted Earth:** the time of noon is off by up to 10 minutes, no climate effect.
**Retuning:** not affected.

### 4. Pressure in the weather stream is infinite away from 1 bar — CONFIRMED

**Where:** `weather.rs:26`. `psl` and `ps` are stored as half-precision departures from 1013.25 hPa, and half precision
ends at 65 504. **Failing case:** read back, 0.1 and 0.3 bar give −∞ and 1.7, 3 and 10 bar give +∞, without a message.
Range that works: about 0.36–1.67 bar. Output and viewer only; the climate is not affected. Earth and the retuning
are not affected.

### 5. An eccentric synchronous planet drifts if its rotation period is also written — CONFIRMED

**Where:** `config/v2.rs:441`: an explicit rotation up to 1 % off the orbital period is accepted and
then used. With e = 0 the sun is fixed anyway. With e > 0 it is not: period 6.15 d on a 6.1 d orbit moves the
substellar point 2.9° per orbit and right round the planet in about 120 orbits. No warning is given. Without the
explicit period the libration is correct (+11.4° at a quarter orbit for e = 0.1). Same for resonant spins. No
committed case does this.

### 6. The temperature diffusion over mountains assumes Earth's atmosphere, and is now the default — CONFIRMED, partly known

**Where:** `primitive/tdiff.rs:15, 22`. The reference profile is the U.S. Standard Atmosphere in absolute pressure.
`docs/progress/P6.md` already says it "needs a form that does not assume Earth's atmosphere" before P7; since then
(2026-12-12) it became the default for all 3-D worlds, and the new form was not made.

**What is new:** above 226 hPa the profile is constant, so the correction vanishes. At 0.1 and 0.2 bar it is off in
the whole column; at 0.3 bar it works only below σ ≈ 0.75. There the model silently returns to diffusion on σ
surfaces, which on the recorded test mountain drives a false wind of 2.4 m s⁻¹ against 0.6 with the correction. Effect
on a thin-air climate not measured. Earth and the retuning are not affected.

### 7. Sampling every 6 hours aliases the day on fast rotators — CONFIRMED by arithmetic

**Where:** `climatology.rs`, `maybe_sample`: instantaneous fields at a fixed interval, usually `every = "6h"`. With a
6 h rotation each place is sampled at the same local time, shifting through one full day per Earth year. Monthly maps
then show day on one side and night on the other, and the climate maps built from them are wrong; a full-year mean
averages out. At 12 h rotation there are two local times per place. Zonal and global means are fine. Diagnostics
only. Earth (four local times) is as before.

### 8. Reduced gravity of the wind-driven ocean does not follow gravity — PLAUSIBLE

**Where:** `config/blocks.rs`, `WindOceanConfig`: g′ = 0.03 m s⁻² on every planet. Physically g′ = g Δρ/ρ, so the same
water gives 0.009 at 3 m s⁻² and 0.076 at 25 m s⁻². Wave speed is then off by a factor of about 1.6–1.8 at the ends of
the envelope, and the thermocline tilt by 2.5–3.3. It is a listed knob, so a case can set it; nothing warns that it
should. Earth and the retuning are not affected.

### Smaller notes

- **Thin air and the humidity limit:** the stop at q > 0.1 (loud, as intended) is reached by saturated air at about
  13 °C at 0.1 bar and 31 °C at 0.3 bar. The corner "0.1 bar and temperate" of the envelope therefore cannot be run.
- **Comments that disagree with the code:** SPEC.md §9.4.3 says the sponge is off by default, but it is on (owner decision of
  2026-12-12).
- **Tests:** none found that cannot fail among those that claim to check something. The clouds are tested only
  at about 1 bar and the orbit tests never compare the substellar longitude with geometry, which is why findings 1 and
  3 were not caught.

## Read and found sound

- **Driver and time stepping:** process order, units, accumulation of the budgets, the sun at the middle of the
  leapfrog interval, both time levels and the cloud and held-radiation memory in the restart.
- **Radiation:** two-stream solver with cloud overlap, semi-gray optics and their scaling with gravity, `star_bands`,
  separate near-infrared cloud bands, cloud optics, spectra, the calling interval and its energy bookkeeping, the gray scheme.
  Formulas were checked by reading, not recomputed against the papers.
- **Surface exchange and boundary layer:** stability functions, implicit solve, melt cap, frictional heating. The fixed
  0.608 is known and not listed.
- **Convection, condensation, precipitation fall:** energy and water closure, both saturation rules.
- **Surface:** land bucket and snow, soil, sea ice, caps, prescribed ocean, slab with Ekman transport, reduced-gravity layer
  and its heat. Each exchange conserves by construction.
- **Orbit and calendar otherwise:** Kepler solution, retrograde and resonant spin, solar day, months.
- **Dynamics–physics interface:** tendencies, humidity transport and its mass fixer, dry-mass fixer, energy fixer,
  semi-implicit step.

## Not covered

- Vegetation (`surface/vegetation/`): only searched for Earth constants; it is not coupled in 3-D yet.
- The idealized bundles (Held–Suarez, TJ16), the offline radiation tools, the atlas products, and the headless program
  beyond its run loop.
- The numbers in the fitted radiation tables, and all constants against their papers.
- Longwave absorption above 1 bar: the recorded limitation stands (2–3 bar recorded only, 10 bar never compared).
- No run longer than 6 days and no planet with land: all sizes above are direct radiative effects.
