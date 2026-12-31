# Design decisions (owner answers, 2026-11-04)

> **Update 2026-11-12.** The plan for everything after M6 is now SPEC.md §9 (Phase 2,
> milestones P0–P11). Where this file says "M7+", "M9" or "M11", read the matching Phase 2
> milestone: moisture/physics → P1–P4, surface → P2, ocean → P6, downscaling, point
> statistics and biomes → P8, procedural terrain → P10, exotic worlds (thick/thin
> atmospheres, other condensables, moons, binary stars) → P11. The decisions below still
> hold; the supported envelope until P11 is in SPEC.md §9.2.

Answers to the scoping questions asked in the M0 session. They do not change the
M0–M6 acceptance criteria in SPEC.md; they say what those milestones must leave room for
and how M7+ should be shaped once the owner gives the go-ahead.

## Purpose

**Worldbuilding sandbox.** Design a planet, run it, get believable climate. No goals,
scoring or progression layer. Science fidelity first.

## Deliverables (all wanted)

1. **Local weather statistics** — the headline output. For a place on the planet: how
   often it does not rain, rains 2 mm/h, 20 mm/h; distributions of wind speed and
   temperature; how these distributions change through the year.
2. Climate/biome maps (Köppen, Holdridge; annual and seasonal means).
3. Live weather view in Godot.
4. Exported map layers for other tools.
5. Numbers and plots via the Python tools.

## Run time budget

**Overnight is fine.** T85 and long spin-ups (decades for a slab ocean) are acceptable for
final runs. Restarts and robust long runs (M6) matter more than raw speed; a fast
low-resolution preview is still useful but not required.

## Worlds to support (eventually all)

- Earth-like with any rotation (fast, slow, zero, retrograde), obliquity, eccentricity.
- Tidally locked.
- Thin (Mars-like) to thick (Venus-like) atmospheres.
- Exotic/fictional: non-water condensables (e.g. methane), moons, binary stars.

**Generality: generic interfaces now, water first.** Code from M7 on takes condensable
properties (latent heat, Clausius–Clapeyron constants, molar mass) and the gas mix as
data; only water on an N₂/O₂-like atmosphere is tested until the owner asks for more.
Consequence for M0–M6: `ColumnIn`/`ColumnOut` must allow a list of tracers rather than a
single hard-coded `q`; the planet's thermodynamic constants stay data, not code.

## Weather statistics: stations only

Statistics are collected from **stations**: user-placed points (name, lat, lon) at which the
model writes full time series at high frequency (every step or hourly) for the whole run.
Any distribution can be computed afterwards in Python. No per-cell online histograms.

- Proposed config shape (to add to SPEC §6 when implemented):
  `stations = [{ name = "Port Ash", lat = 41.2, lon = 12.0 }]`,
  `station_every = "1h"`, `station_fields = ["precip", "u10", "v10", "t2m", "ps"]`.
- Output: `out/<run>/stations/<name>.npy` (`[time][field]`) plus names in `meta.json`.
- Interpolation from the Gaussian grid: bilinear (cheap, deterministic).
- **Implemented in M2** (SPEC §6 "Stations"). Precipitation arrives with M7.
  Config keys: `[[stations]]`, `station_every`, `station_fields`; example
  `cases/core/williamson5_stations.toml`.
- **Weather stream for the viewer (P9 V1, owner answer of 2026-12-07):** maps of 16 2-D
  fields (surface weather; u, v, T at 850 and 250 hPa) every 6 h, f16 with a per-field
  offset and scale (`crate::weather`, files in `weather/`). It feeds the explorer's "Now"
  timeline, its wind particles and the meteogram; it is not a statistics product (those
  stay with the stations). Optional (`weather = { every = "6h" }`), output only, and
  bitwise neutral for the model state.

## Point-scale extremes: stochastic downscaling

A T42 cell (~300 km) gives area-mean rain; point rain rates are far more intermittent.
Report both:

- grid-cell statistics (raw model output), and
- point-like statistics from a **stochastic sub-grid generator** (rain intermittency and
  intensity, gustiness), calibrated against Earth station data, clearly labelled as
  statistical. Belongs with M11 (downscaling), together with the lapse-rate and
  Smith–Barstad orographic corrections.

## Calendar

**Custom calendar.** Config defines year length, day length and named months/seasons;
statistics and climatologies are binned by them. Default: Earth months. Tidally locked
planets with no seasons get a trivial calendar.

## Terrain

**Full procedural generation** (plate-tectonics-like) inside toyclim. This is a large,
separate project; proposed as its own future milestone (after M9 orography support), not
before. Until then, orography comes from a heightmap file (M9).

## Interaction

**Configure, then watch.** Set up a planet (TOML or viewer), run, pause, change speed, save
restarts. Changing physics means a new run or a restart with new parameters. No live
parameter tweaking or terrain painting.

## Platform and licence

- Viewer mainly on **Linux**; no Windows build path needed for now.
- Licence: **MIT**.

## Implementation status (updated 2026-11-04 night)

| Decision | Status |
|---|---|
| Stations (hourly series) | done (M2), restart-continuous |
| Stochastic point-rain downscaling | first uncalibrated version: `tools/point_rain.py` (Python, post-processing of station series) |
| Custom calendar | done: `[orbit] months`, written to `meta.json`; `station_stats.py --by-month`, monthly climatology maps |
| Generic condensable | done: `[moisture]` with water preset and overrides |
| Climate/biome maps | Köppen from monthly climatology (`tools/koppen.py`) and downscaled to the heightmap with a lapse-rate correction (`tools/downscale.py`) |
| Terrain | heightmap input (`[surface] heightmap`) + simple spectral-noise generator `tools/make_planet.py`; full procedural (plate tectonics) still future |
| Exported layers | `.npy` fields and climatologies; PNG via tools; GeoTIFF not yet |
| Live weather view | done (M3): Godot viewer with globe/map, runs any case live (`./run`) |

## Time step of the reduced-gravity ocean layer (owner, 2026-12-12)

SPEC.md §9.4.8 asks for semi-implicit Coriolis and gravity terms in the layer of P6b. **Accepted in
its place** (question 32, ruling 3; SPEC.md is not edited): the explicit step of `surface/ocean_wind.rs`,
forward-backward for gravity, alternating for Coriolis, implicit for friction, in sub-steps. The
layer's wave speed √(g′H) is only 3.5 m s⁻¹, so no elliptic solve is needed.

**Condition:** the number of sub-steps is computed from the stability limits for the planet and grid at
hand (radius, rotation rate, g′, H, row spacing), and tests cover 4 Ω, a synchronous rotator, half
Earth's radius and T85.

## Numerics defaults of the 3-D model (owner, 2026-12-12, question 32, ruling 6)

One set for every case with moist physics, the one the Earth gate was accepted with. Since 2026-12-12 it is
what a case gets that does not name these keys:

| Key | New default | Earlier default |
|---|---|---|
| `[dynamics.sponge]` | on, σ < 0.02, 1 day (with the typed physics; the idealized bundles have no sponge) | off |
| `[diffusion] temperature` | `"pressure"` | `"sigma"` |
| `[dynamics] tracer_transport` | `"semi_lagrangian"` | `"spectral"` |
| `[dynamics] energy_fixer` | `true` | `false` |
| `dt` at T21 (schema 2) | 20 min | 30 min |

- Every older case file that relied on an earlier default names it now and stays bitwise identical. No accepted
  result is rescored.
- The config echo in `meta.json` names the filled-in values.
- The single-column model has no dynamics; its 30 min at T21 is unchanged. At T42 the default stays 15 min.
- The defaults hold for the dry 3-D model too. SPEC.md §9.3.2 still says 30 min; it is not edited.

## Coasts of the Munk lateral viscosity: free slip (owner, 2026-12-13, question 37, ruling 1)

**Ended on 2026-12-14 (owner decision on question 38): the only friction is "stommel". What follows is a record; its code, keys and
tests are at the tag `munk-record-2026-12-14`, not in the tree.**

- With `[surface.ocean] friction = "munk"`, every coast is free slip: no flow through the coast
  and no tangential stress (ζ = 0 at every vorticity corner that touches a closed face). There
  is one rule, the same on every planet, and no switch.
- **No slip, the first version, failed and is recorded here, not kept as code.** With no slip at
  every coast (question 35, commit d28cb4e), the T42 test gyre (M1) carried 13.8 Sv against 27.9 Sv
  exact; the errors were 50–59 % at T42 and T85. Rule 4 (M2) missed by 64–94 % at every c from 0.5
  to 1.5.
- The cause is the no-slip zonal coasts. They grow sidewall layers about (A L / β)^{1/4} ≈ 600 km
  wide at T42, which halve the gyre. With free slip on the zonal walls (a diagnostic), the
  boundary current came within 7 % (T42) and 2 % (T85) of the exact solution.
- Details: `docs/p6b-lateral-viscosity-proposal.md`, "Question 35, step 3", and
  `docs/progress.md`, the entry for questions 35 and 36.
- **Departure, accepted (ruling 4):** the operator is the div–curl (vector-invariant) form, not
  the stress form. It never creates energy, but it does not conserve angular momentum. A layer in
  solid-body rotation feels a false tendency (2A/a²)(1 − 4 tan²φ), with A ∝ cos⁴φ (test M6,
  `tests/ocean_munk.rs`).

## Vegetation (PV): departures and assumptions (owner, 2026-12-13, question 36)

- **Trees by mean annual temperature (ruling 6, a departure).** The tree equilibrium uses the
  form of Brovkin et al. (1997, Ecol. Model. 101, 251), eq. (2), in the mean annual temperature
  T̄. VECODE as published later uses growing degree days, but its tree constants are not printed
  (`docs/papers/vecode.md`). T̄ does not see the seasons, so the form is accepted only as a
  temporary one: it is replaced by a form that sees the seasons **before PV runs on any planet
  other than Earth**.
- **Time scales (ruling 7).** τ_t = 100 yr and τ_g = 10 yr are knobs in physical time (seconds;
  a year is 365.25 × 86 400 s), never in the planet's own years.
- **The bare-soil water rule (ruling 8, a labelled assumption and knob, not tuned).** The bucket
  capacity is the cover-weighted sum of 250 / 150 / 100 kg m⁻² (trees / grass / bare, from
  LOVECLIM), and β is the cover-weighted sum of a bottom-filled bucket per cover type
  (`docs/pv-vegetation-design.md` §6). No paper read gives a bare-soil rule in this form; it is
  an assumption, labelled as such in the code, and is not tuned.
- **Permanent snow or ice (ruling 9).** No vegetation where the model's own climatology has a
  snow-free season of zero length (snow on the land at the end of every step of the orbit; a
  glacier cell at the snow cap is a case of this). It is decided from the model state, not from
  an Earth glacier map.
- **Config keys (ruling 10).** The four keys beyond SPEC.md, `years`, `relaxation`, `tolerance` and
  `max_iterations` under `[vegetation]` are accepted.

## Fine relief of generated worlds (P10 G2): a form that did not pass its rule (owner, 2026-12-30)

- `world generate --fine` takes the plate cells' heights at the cell centres, looked up at shifted places, so the cells' outlines do not show.
- **The form did not pass its rule.** Missed: own outlines on land, spectrum at the cell size on land (two of three worlds), steep
  land (one), highest 1 % (two; 405 and 581 m too low), false relief (all; 0.7 to 1.3 % of the globe, limit 0.5). No limit was moved.
  Numbers: `docs/plans/p10-g2-relief.md`, section 8f, "Round three, measured".
- **Departure from the principle of G2** ("every step restores the cell means"): only the world's totals (water, land volume, sum of
  heights, continental area) are kept. Heights cut to T42 differ from the older form's by 361 to 388 m rms.
- The older form stays: `--fine-form cells`. `--fine` and the finer coasts stay off by default.
- **Replaced as the way `--fine` is made (owner, 2026-12-31, question 435)** by that form with texture of Earth's roughness, the height in its law, and
  the volumes held below the highest tile (`remap --centres --plains --height --below-tops`; `--fine-form plains`). The form above stays as `--fine-form centres`.
- **The new form did not pass its rule either.** Of 27 rows 1 to 6 are missed per world on nine worlds (14 to 17 before, three worlds). Missed: highest 1 % on six
  (up to 7 % too low; on four of them it was met before), lowest 1 % on five, teeth on five, notches on two, own outlines on land on four, spectrum at the cell size on
  land on four and at sea on two, middle land slope on three. High plateaus are too smooth, and coasts fall off to deep water more steeply than before. The false-relief row is met by construction. No limit was moved.
  Numbers: `docs/plans/p10-g2-relief.md`, section 8j, "Decided".
- The shelf (section 8k there) is not built with it; it comes with the plate rules.
