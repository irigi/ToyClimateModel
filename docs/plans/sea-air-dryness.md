# Why is the model's air over the sea too dry? Plan of two readings, with the rule fixed beforehand

Branch `sea-air-dryness`, 2026-12-24. Stage 1, line 4. **A measurement, not a repair.** Written before any humidity of the
readings below was compared. No model run, no build, nothing changed in the model. Questions 255–257.

## What is already known (so that everyone sees what the rule was made with)
- Gate Earth, 10 m, ice-free sea 60° S–60° N: q_s − q = 4.67 g/kg against 3.73 (NOCS ships): 0.9 g/kg too dry, at every latitude.
  Error of the ships ± 0.2. Evaporation 122.7 against 105.7 W m⁻². The model's own exchange law gives as much vapour as two
  published ones on the same air (117 against 123 and 117).
- Budget of the lowest level: mixing removes 96 % of what leaves it; of the low layer (σ > 0.90) 71 %.
- Evaporating rain (two forms, years 8–9) hardly changes the dryness: 4.61 and 4.58 instead of 4.67.
- **Older model states already point one way** (`docs/progress/P4.md`, question 13, steps 1b–2, T21, against NCEP; `P6.md`,
  humidity against NCEP): too dry below about 920 hPa, too moist at 860–600 hPa in the winter storm tracks and at 860 hPa in the
  trades; the lowest level gets moister when the critical Richardson number of the mixing is lowered (1 → 0.25), and does not care
  about the number of levels. The free air of the whole model was too moist (+21 % column water). None of this was
  redone for the present gate at T42. **Reading A is therefore not blind; "lifted too high" is the expected outcome.**

## What the code has (checked, also against the advisor's note)
- Mixing: K-profile of Frierson et al. (2006), depth where the bulk Richardson number passes 1; the same K for heat, vapour and
  wind; no mixing above that depth; no separate treatment of entrainment at the top.
- The advisor writes that the model has **no scheme for shallow cumulus**. For the gate run this is right, for the code not
  quite: `[convection] shallow` offers two forms of Frierson (2007), "shallower" and "qref", **off by default** since
  2026-11-22 after tests on question 13, and off in the gate. SPEC.md §9.4.4 asks for the paper's treatment "chosen and
  recorded"; `registry.rs` calls that gap open. The deep scheme acts only where it rains and only above 85 % humidity in
  the two lowest layers. So in the gate only the mixing scheme (and the resolved wind) can lift vapour out of the lowest layer
  where it does not rain.
- That missing scheme **alone** would leave the bottom too moist, not too dry. It can matter only through what stands in for it.

## The candidates and what each predicts
q, T, ω: model − reference. "Low" = up to 925 hPa, "above" = 850 and 700 hPa. V = E / (ρ (q at 10 m − q at 850 hPa)), a speed:
how easily vapour leaves the low layer.

| candidate | q low | q above | other sign | column case BOMEX |
|---|---|---|---|---|
| 1. mixing too deep or too strong at its top | dry | **moist** | V too large; mixing carries the vapour at σ 0.90 and 0.83 | vapour flux too large above the cloud layer, bottom too dry |
| 2. sinking of dry air too strong | dry | **dry** | descent at 850/700 hPa stronger than the reference's | right |
| 3. convection or rain dry the air aloft too much, mixing only delivers it | dry | **dry** | descent right; condensation or convection the main sink above | right |
| 4. deep convection lifts it | dry | moist | V too large, **convection** carries it | right without convection, wrong with it |
| 5. shallow cumulus missing, nothing in its place | **moist** | dry | V too small | flux too small above 900 m, bottom too moist |
| 6. exchange law too weak | dry | dry or right | E too **small** (already contradicted by the known numbers) | right with given fluxes, dry with the model's own |
| 7. cold, dry air carried in | dry | dry | T too low, **relative** humidity right | right |
| 8. ship data, or the step from the lowest level to 10 m | right at 1000 and 925 hPa | right | soundings' surface value and NCEP near 40 m as dry as the model, or only the 10 m value off | right |
| 9. numerical lifting by the humidity transport | dry | moist | V too large; transport minus centred advection carries it | right |

## Reading A: humidity and temperature by height over the sea, saved output only
**Model.** The budget year `tcm-wt-maps/out/q141/year` (year 7 of the gate, same physics): monthly means of 6-hourly T, q, ω and
of the surface pressure on all 26 levels, the vapour budget by process at every level from every step, hourly 2 m humidity.
Checks: the gate's viewer year (74 snapshots, 5 days apart) and the gate's years 2–6 (5-daily) for the spread between years.
**Cells.** Land fraction 0, sea ice < 0.01, by month. Regions: trades 10–25° N and 25–10° S, deep tropics 10° S–10° N, storm
tracks 40–60° N and 60–40° S. Judged: the year. Shown beside: DJF and JJA, 25–40° in both hemispheres, sinking and rising cells apart.
**Levels.** 10 m, 1000 (only where the mean surface pressure is ≥ 1005 hPa in both), 925, 850, 700, 600, 500 hPa. The advisor
proposed 950 and 900 hPa; the open copy of ERA5 has no such levels, and the model has one layer between 0.90 and 0.96 only.
**Reference.** ERA5 1990–2019 at 1.5° (WeatherBench 2), nearest point, monthly means of 4 times a day; 10 m from NOCS as before.
Independent of the ships' averaging: NCEP R1 relative humidity at σ 0.995 (about 40 m) and the surface level of the island soundings (land
influence possible). ERA5's own 2 m humidity cannot be used: the open copy holds only empty values for it (block decoded, no finite value).
**Its error, fixed now:** e = the largest of (i) |ERA5 − IGRA soundings| at the small islands of the region (IGRA v2.2 monthly
means 1991–2020, months present in the sounding record; stations below 100 m in a model cell without land), (ii) half the range
of the gate's years 2–6 at that level. At 10 m: the ships' ± 0.2 g/kg.
Soundings are read by ERA5 too, so (i) is a lower estimate. As a second reference NCEP R1: **a verdict counts only if it is the
same with R1 in ERA5's place**, otherwise "undecided, the references disagree".

**The verdict of a region** (d = model − reference; "dry" d < −e, "moist" d > +e, "right" otherwise):
- S = water surplus between 925 and 600 hPa / water deficit below 925 hPa (trapezoids, kg m⁻²).
- **LIFTED:** dry at 10 m and at 1000 or 925 hPa; moist at 850 or 700 hPa; S ≥ 0.5.
- **DRY THROUGHOUT:** dry at 10 m, 925, 850 and 700 hPa.
- **ONLY AT THE BOTTOM:** dry at 10 m, right at 925, 850, 700 hPa. Then 1000 hPa tells the exchange law (dry) from the ship data and the 10 m formula (right).
- **UNDECIDED:** anything else.
- Over the whole sea a verdict holds if it is that of at least two thirds of the area of the five regions; otherwise it is stated per region.

**Then the cause, in this order:**
1. T and relative humidity apart: if ≥ 2/3 of the low deficit goes with T at unchanged relative humidity, candidate 7.
2. LIFTED: V(model)/V(reference), reference from NOCS and from ERA5; "too large" = above 1 by more than the range of the two and e. Who carries
   the vapour upward through σ 0.90 and 0.83 (mixing, convection, resolved wind, numerical remainder): ≥ 2/3 names it
   → candidate 1, 4 or 9; below that "several".
   If S > 2, the surplus aloft is more than what is missing below: "lifted, **and** too little removed aloft"; two faults, not one.
   If the model's descent at 700 hPa in the sinking cells is < 0.75 of ERA5's, weak sinking is named beside it.
3. DRY THROUGHOUT: descent > 1.25 of ERA5's → candidate 2; between 0.75 and 1.25 → candidate 3; else undecided. (The quarter is
   an assumption: no published error of ERA5's ω over the sea was found. The ratio is printed.)

**Limit of A:** it says where the water is and who moved it, not that the mover is wrong. That is reading B's part.

## Reading B: one column, the trade-wind case BOMEX
**Why BOMEX.** Observed steady trade-wind air with small, non-raining cumulus (22–23 June 1969); initial state, forcing and
surface fluxes fully printed (Siebesma et al. 2003, J. Atmos. Sci. 60, 1201–1219, Table B1 and eqs. B1–B2, opened and read
from the page image); the single results of 11 large-eddy models are open, **with their vapour flux at every height**, which is
the budget that was missing beside ours. Forcing and fluxes balance by design, radiation is prescribed.
- RICO (VanZanten et al. 2011, opened): well printed too, with interactive fluxes, but it rains, and only its figures were found, no profile files. Reserve.
- DYCOMS, ATEX, SANDU: decks under a sharp inversion with cloud-top cooling; our 26 levels do not resolve that inversion (P4). Not used.

**What the single-column mode cannot do with existing keys:** a given initial profile (it has one lapse rate and one relative
humidity), sinking motion, given cooling and drying, a wind that changes with height, given surface fluxes, profiles
in time (it writes only the last). It can do: latitude (Coriolis 0.376e-4 s⁻¹ at 14.9°), surface pressure 1015 hPa, fixed sea
temperature 300.4 K, radiation off, any levels. **So the case cannot be run with keys alone.**
**Proposed (question 255): a small driver program**, `crates/toyclim-core/examples/bomex.rs`, which uses the public fields of the
library's column (`Scm`: `state`, `step_with`): it sets the profile, and between the steps adds the printed forcing. No key, no change in the
model, the physics run as they are. Above 3 km the paper prints nothing: θ goes on with the same gradient, q falls to 0 at 5.5 km (as in the DEPHY collection's version).

| run | levels, step | surface fluxes | convection | purpose |
|---|---|---|---|---|
| B0 | L26, 15 min | none | none | driver only: forcing against hand calculation, water and energy closed to round-off |
| **B1** | **L26, 15 min** | **as printed** (8e-3 K m/s, 5.2e-5 m/s) | as in the gate | **judged** |
| B2 | L26, 15 min | the model's own law, sea 300.4 K | as in the gate | what the exchange law adds |
| B3 | 100 m layers below 3 km, 1 min | as printed | as in the gate | resolution apart from the formula |
| B4 | L26, 15 min | as printed | dry adjustment only | mixing apart from convection |

Given fluxes: the difference to the model's own is put into the lowest layer before the next step. The model's friction velocity
stays its own (paper: 0.28 m/s) and is printed; the flux bands are widened by its relative difference, because K grows with it.
6 hours as in the paper; 24 hours beside it, shown only.

**Quantities.** (i) mean q of the lowest two layers (0 to about 390 m) at hour 6; (ii) vapour flux by all physics
through the model's own layer limits at about 390, 885, 1600 and 2540 m, mean of hours 3–6, split into mixing and convection by a second column.
**Reference:** the 11 models averaged over the same layers, flux = resolved + subgrid part at the same heights.
**Band:** lowest to highest of the 11; for q at least ± 0.13 g/kg about their mean (the paper: they still drift by about 1 g/kg per
day, over the 3 h). Before use: file heights, times and units are checked against the paper's initial profile and surface flux; if they do not agree, B is not read.

**Verdict of B1:**
- **TOO DEEP:** flux above the band at 1600 or 2540 m **and** q at the bottom below the band.
- **TOO SHALLOW:** flux below the band at 885 m **and** q at the bottom above the band.
- **RIGHT:** q and all four fluxes in the band.
- **UNDECIDED:** anything else, each number printed.
- B3 with another verdict than B1: "too coarse levels", not the formula. B4 with another verdict: convection takes part.

**What B cannot say:** nothing about the storm tracks, cloud decks or the size of the error in the year; trades only, one state of the air.

## Both together
| A (trades) | B1 | finding |
|---|---|---|
| lifted, carried by mixing, V too large | too deep | **mixing at the top of the lowest layer is the cause in the trades**; in the storm tracks "supported by A only" if A says the same there |
| lifted, carried by mixing | right | the formula is right under steady trade winds; the cause is the state it works on. Not named |
| lifted, carried by mixing | too shallow or undecided | not named |
| lifted, carried by convection or transport | any | that carrier is named as "supported by A only" |
| dry throughout | right | sinking or drying aloft (candidate 2 or 3), by A |
| dry throughout | too deep | two faults; no single cause named |
| only at the bottom | right | exchange law, 10 m formula or ship data, by A |
| undecided | any | cause unknown; B's verdict is reported as a property of the scheme only |

Nothing is repaired, no key is tried for its effect, and no further run follows from the result without a new order.

## Data (opened means: the file was fetched and its headings read; **no value was compared**)
| data | size | terms | state |
|---|---|---|---|
| ERA5 climatology, WeatherBench 2, 1.5°: q 1.67, T 1.27, ω 1.98 GB; surface pressure and evaporation 0.24 GB (2 m dew point is in the list but empty) | read as a stream, only monthly means kept (< 0.2 GB) | Copernicus licence | file list and three blocks fetched, 6 MB/s |
| IGRA v2.2 monthly vapour pressure and temperature | 0.18 GB, fetched | NOAA, public | months counted: usable islands 15 (deep tropics), 8 and 8 (trades), 3 (north) and 2 (south storm track) |
| NCEP R1 q and T by level | on disk | NOAA, public | used before |
| NOCS v2.0 at 10 m | on disk (`tcm-wt-veg/out/surface-heat`) | open | used before |
| BOMEX, 11 models (doi:10.5281/zenodo.20273966) | 2.7 MB, fetched | open access, **no licence stated**: not to be committed | names, sizes and variables read |
| DEPHY-SCM collection, case BOMEX | text only | **no licence stated** | its forcing numbers agree with the paper's table |

## Correction of reading B, 2026-12-24, before the column was compared with anything (ruled by the coordinator)
- **Old wording, kept above:** "flux = resolved + subgrid part at the same heights". **New:** flux = the files' `wqt` alone, for all 11 models.
- **Why:** the plan took `wqt` for the resolved part. It is the total: at the surface it is 5.2e-5 m/s, the paper's value (MPI 4.85), while
  `wqt` + `wqt_sgs` is twice that; and the models' own water budget between hours 2.5 and 5.5 closes with `wqt`, not with the sum. The meaning
  of the rule, the total flux, is unchanged.
- The band of all 11 judges. The band without MPI is printed beside it; if the two give different verdicts: undecided. EULAG's lowest levels jump (4.29, 5.46): named, not excluded.
- Put into numbers now, because the plan does not say it: the files give the flux as a velocity times humidity (m/s); the column's mass flux is
  divided by its own air density at that height. Divided by the density at the surface instead is printed beside it. "Hours 3–6" are the files' hourly
  means at 3.5, 4.5 and 5.5 h, "hour 6" of q is the last hourly mean (5–6 h) of the files against the column's mean of its states at hours 5 and 6.
