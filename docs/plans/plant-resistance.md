# Resistance of plants to evaporation: design of an option, switched off (item D; questions 310–312)

Branch `plant-resistance`, 2026-12-26. Sections 1–6 are written before any code; the limits of the column tests (section 7) before any test.
**STATUS: the column stage is NOT PASSED** (row F2 missed at suns 800 and 900 at the 1 h step; coordinator, question 314). Nothing later turns this into "passed". Off by default. Not tested above a 20 min step.
**Questions 310–312 decided by the coordinator on 2026-12-26 as proposed; section 7 frozen as written.**
Case for it: `plant-resistance-year.md` (offline: 5 to 14 of the 24 W m⁻² too much evaporation of land, "undecided"). The vegetation scheme stays off.

## 1. The form
**Source, opened again on 2026-12-26:** Milly & Shmakin (2002a), J. Hydrometeorol. 3, 283–299, **p. 287, eq. (25)**, for ground without snow:

E = ρ_a / (r_a + r_s) · [q_s(T_o) − q_a] · min(W / (0.75 W*), 1)

r_a: resistance of the air; r_s: "bulk stomatal resistance under conditions of negligible water stress"; W, W*: water in the root zone and its maximum. With r_s = 0 this is Manabe's bucket, our land of today (their p. 290, reduction 1).
Over snow and glacier ice, eq. (24), same page: no r_s.

**The number:** r_s = **67 s/m**, one value for all plants: Milly & Shmakin (2002b), J. Hydrometeorol. 3, 301–310, **p. 305**. Taken as printed, not fitted here.
**We take it at 1013.25 hPa. That reference pressure is ours, not the paper's; with it Earth's covered land has 62 s/m in the mean** (section 4).

**In our code** the land tile's evaporation is β ρ C_E|V| (q_sat(T_s) − q_a). r_a = 1/(C_E|V|), so eq. (25) is one more factor on β:

- β_plants = β_Manabe · [1 − c · y], y = r_s C_E|V| / (1 + r_s C_E|V|), c = plant cover of the land, 0 to 1.
- 1 − y = r_a/(r_a + r_s). Written with y, c = 0 or r_s = 0 gives the factor 1 exactly, not to rounding.
- **The weighting by cover is ours.** The papers count a cell as fully covered (2002a, p. 290: eq. (25) "effectively assumes full vegetation cover") and set desert to r_s = 0. Bare and covered ground share one skin temperature and one bucket.

## 2. Where it enters the surface solve (`physics/boundary_layer.rs`)
| | |
|---|---|
| **Coupling** | β already multiplies the exchange inside the implicit solve (skin temperature and lowest air at the new time). The factor goes in with it, so evaporation, skin and air stay solved together. r_s has no dependence on the skin, so nothing new is linearised. |
| **C_E** | needs the stability, which needs β through the moist surface air. First with the neutral C_E, then with the final one, as on branch `land-soil-resistance`. No iteration. |
| **Snow** | the snow-covered part f_s keeps β = 1 and gets no r_s (eq. 24): β = f_s + (1 − f_s) β_plants. f_s runs smoothly to 0, so nothing jumps when snow melts. The snow's share of the evaporation, f_s/β, changes with β; the solve hands it to the land step, which today works it out again itself. Otherwise the heat of sublimation and the water would no longer match. |
| **Dew and frost** | untouched. **A departure from eq. (25) read literally,** which names no exception and would brake dew too (question 312). Reason: water settling on leaves does not pass their pores. If the solved flux is downward, the tile is solved once more with today's β. The sign does not depend on β (it is that of the balance without vapour flux), so there is no flip-flop, and both sides meet at zero flux. For C_E the factor is left out where the skin starts the step at or below the dew point. |
| **Dry ground** | the factor multiplies Manabe's β, which runs to 0 with the water: no jump. |
| **Sea, sea ice** | not touched; the factor exists on the land tile only. |
| **2 m humidity** | follows by itself: the saved surface humidity is β q_sat + (1 − β) q_a, which with r_s is the air just outside the leaves. |
| **Bucket size, runoff, albedo, roughness** | unchanged. No new state, nothing new in a restart. |

## 3. Input
In `[surface.land]`, all absent by default:

| key | meaning |
|---|---|
| `plant_resistance = "constant"` | switches it on; default `"none"` |
| `plant_cover` | **required** when on: a number 0 to 1, or a `.npy` map on the model grid (3-D only). No default, because no value is right for every planet. A world without plants: the key off, or cover 0 |
| `stomatal_resistance` | 67 s/m at 1013.25 hPa (reference pressure ours; 62 s/m in the mean on Earth's covered land) |

Cover or resistance given with the key off: refused. With `[vegetation]` on: refused for now, the cover would have two sources; later `vegetated` of the scheme takes the place of the map. Dry model: refused. The log and the run health name the mean cover.
`plant_cover` 1 − `bare_fraction` of question 252 would be the same information; that key lives on another branch, so nothing is shared yet.

## 4. Thin and thick air (question 310)
r_a in s/m does not depend on the density of the air. Vapour leaves a leaf by **diffusion through pores**, and diffusion is faster in thin air. So a resistance in s/m cannot be the same at every pressure.
- **Source, opened:** CLM5 technical note, section 9.3 (printed p. 104). Leaves have their conductance per mole; it is turned into s/m by r[s/m] = r[s m² µmol⁻¹] · P / (10⁻⁹ R θ). For the same leaf, **r_s grows in proportion to the pressure.**
- **Proposed: r_s = 67 s/m · p_s / 1013.25 hPa.** No new constant that was fitted. The reference pressure is **my choice**; the paper names none.
- *Earth hardly notices:* the covered land has p_s/p₀ = 0.93 in the mean (saved gate Earth), so r_s is 62 s/m there, 7 % less than printed. 4 % of the covered land lies below 0.8; the lowest value is 0.50 (Tibet's height), r_s 34 s/m.
- *Left out:* the temperature (1/θ in that formula: ± 7 % between 273 and 310 K), because the paper's number is a mean over all seasons.

By hand, neutral air, 5 m/s at 63 m, z₀ 0.1 m (r_a = 70 s/m), wet ground fully covered. Factor on the exchange:

| pressure | r_s | r_a/(r_a + r_s) | with 67 s/m at every pressure |
|---|---|---|---|
| 0.1 bar | 6.6 s/m | 0.91 | 0.51 |
| 1 bar | 66 | 0.51 | 0.51 |
| 10 bar | 660 | 0.10 | 0.51 |

In thin air plants hardly brake, in thick air they nearly stop the evaporation. **Nobody has measured this;** it is the physics of the pores with Earth's leaves held. Leaves elsewhere could have more or larger pores.
**Stated limits, no code (coordinator, question 310):** the diffusivity also depends on the gas (vapour spreads at another speed through CO₂ than through N₂) and on the temperature (about T^1.8). Neither is in the form.
Another condensable than water, other CO₂ (leaves close when it is high), other starlight: not in the form.

## 5. The cover map for Earth (question 311)
**Recipe: `tools/plant_cover.py`,** written and run (T21 and T42); the map itself is not committed. Copernicus Global Land Cover 100 m, 2019 (Buchhorn et al. 2020, doi:10.5281/zenodo.3939050, CC BY 4.0), discrete map, md5 in the tool.
**Cover = share of the cell's land that is neither class 60 (bare or sparse: "never has more than 10 % vegetated cover") nor class 70 (snow and ice).** Water is left out; cells without land in the map get 0.
- *All other classes count as fully covered, all year* — also grass with gaps, fields after harvest, moss, towns. This is on the high side of the real cover, but it is how the number 67 was fitted (section 1). A finer cover (the map's fractions per pixel) would need its own fit.
- *Numbers:* 83.0 % of the map's land is covered, 15.5 % bare or sparse, 1.5 % ice. On the model's land at T42: 0.83 north of 60° S, 0.76 with Antarctica. The definition is that of question 292; it differs only where ice and bare ground share a cell (that reading took the bare share of the ice-free land; at most 0.20 in one cell, 0.002 in the mean).
- 16 land cells (at least half land) north of 60° S have no land in the map and get 0; with the slivers 0.2 % of the land's area.
- An observed map is Earth data, like the sea temperature. The model does not need it: any planet can be given a map or a number.

## 6. Weak points
1. **The strength was fitted to Earth's rivers, with another model.** 22 river basins, the year 1988, runoff only. Albedo (0.12), rooting depth (0.74 m) and r_s were fitted together; with other partners r_s would have come out differently. LaD's store there is 0.74 m times 63 to 132 kg m⁻³ for mineral soils (2002a, Table 2), 47 to 98 kg m⁻²; ours is 150. A larger store evaporates more.
2. **It is not a leaf's resistance.** The leaf values (100 to 500 s/m, 2002a, Table 1) had to be cut to about 0.4 of themselves. The authors' explanation is evaporation from wet leaves and bare soil, which LaD lacks. Our model evaporates from bare ground beside the plants, so 67 s/m is, if anything, too weak here. **Not corrected.**
3. **One value for all plants fits the rivers worse:** error of the runoff share 0.095, against 0.065 with values by plant type. Broadleaf forest evaporates too much with it. We keep one value, because plant types are Earth's.
4. **No season, no night, no dry air, no CO₂.** Real plants rest in winter and close at night. The brake is therefore too weak in winter and spring, where our excess is largest (Europe in April).
5. **The authors warn** (2002b, p. 309): the sensitivity with prescribed weather "may be much greater" than with a live atmosphere, because the air becomes warmer and drier and pulls harder. Our offline test found the same (−8 with held air, −5 with answering air).
6. **Expected: a part of the fault, not a cure.** Dry land hardly changes, and Europe's mild, wet winters remain (question 196).

## 7. Column tests, limits fixed now
Each must pass. "Today" = the key absent.

| | test | limit |
|---|---|---|
| **A** | key absent, or `"none"`: `scripts/regress` against main | bit for bit |
| **B** | water and energy through wet, drying, empty, snow, melt, frost and dew, 15 min steps | ≤ 10⁻⁶ W m⁻², ≤ 10⁻⁹ kg m⁻² s⁻¹; bucket and snow never below 0 |
| **C1** | cover 0; and r_s = 0 with cover 1: the scenarios of B | bit for bit today's |
| **C2** | written form: snow-free, cover 1 and 0.5, W full and at 0.375 W_max: evaporation of the step against eq. (25) worked out in the test from the solved skin and air | 10⁻⁹, relative |
| **C3** | r_s at 0.1, 1 and 10 bar in proportion to p_s; the factor between 0 and 1 for 230–330 K, 0.1–10 bar, calm and storm | round-off |
| **D1** | r_s = 10⁹ s/m, cover 1, no snow, sunlit: evaporation | ≤ 10⁻⁵ of today's |
| **D2** | the same with cover 0.5 | the skin is warmer than today's; evaporation above 0 and below today's |
| **D3** | the same with snow, cover 1 | all evaporation comes out of the snow; the bucket loses nothing |
| **D4** | dew with r_s = 10⁹ s/m, skin below the dew point at the start of the step | bit for bit today's |
| **E** | no jump: one step over fine rows of soil water (0 to 150), of snow (20 to 0) and of air humidity across the change from dew to evaporation; the row made twice as fine | the largest difference between neighbours falls to 0.4–0.6 of itself |
| **F** | step: ten days of drying with daily sun, 7.5 min, 15 min and 1 h | evaporation within 2 % |
| **F2** | *added on 2026-12-26 by the coordinator (question 313), **after F's numbers on today's model were seen**, before anything was built:* the same with the key on, cover 1: spread over 7.5 min, 15 min and 1 h, for each of nine suns (300, 400, 500, 550, 600, 650, 700, 800, 900 W m⁻²) | no larger than today's in the same sun |
| **G** | sea and sea-ice tiles beside a land tile, key on: exchange coefficients | bit for bit today's |
| **H** | restart in the 3-D model; 1 and 3 threads | bit for bit |

A miss is reported; no constant is changed to meet a test.

### 7a. Rows E and F on today's model (2026-12-26, key does not exist yet, nothing built)
`surface/plant_resistance_tests.rs`: the model's own surface solve and land step under prescribed weather at the lowest level. The set-up was fixed before the first number and run once; the limits are those above.

**E, no jump: met in all four rows.** One 15 min step, the air answering; 100 against 200 intervals.

| row | evaporation, mm/day | largest difference between neighbours | when halved, evaporation / skin (0.4–0.6) |
|---|---|---|---|
| soil water 0 to 150, sun | 0.00 to 14.30 | 0.243 mm/day, 0.072 K | 0.502 / 0.501 |
| snow 20 to 0, sun, melting | 0.08 to 0.18 | 0.029 mm/day, 0.913 K | 0.501 / 0.500 |
| snow 20 to 0, night, frost | 0.03 to 0.03 | 0.0001 mm/day, 0.0001 K | 0.506 / 0.506 |
| humidity 0.5 to 1.3, night | 4.47 to −1.67 | 0.099 mm/day, 0.025 K | 0.505 / 0.504 |

**F, step length: MISSED by today's model** in one of three suns. Ten days of drying from 100 kg m⁻², air held, 295 ± 6 K, humidity 0.5, 5 m/s; evaporation in mm:

| noon sun, W m⁻² | 7.5 min | 15 min | 1 h | spread (limit 0.02) |
|---|---|---|---|---|
| 300 | 10.471 | 10.467 | 10.602 | 0.013 |
| 600 | 33.331 | 33.276 | 35.680 | **0.072** |
| 900 | 55.302 | 55.291 | 55.938 | 0.012 |

The model's own 15 min and 7.5 min agree within 0.2 %; the miss comes from the 1 h step.

**Why (looked at after the miss, judges nothing; test `f_diagnosis`):** at 1 h the skin swings from step to step in the afternoon of the first day (sun 600): 299.6, 296.3, 302.7, 296.8, 301.5, 295.8 K from hour 10 to 15, evaporation 0.24, 0.71, 0.17, 0.82, 0.15, 0.65 mm.
At 7.5 min both run smoothly, 297.4 to 299.0 K and 0.28 to 0.46 mm. Reading from the code, not tested by a change: the exchange coefficient is taken from the skin at the *start* of the step. A cool skin under warm air looks stable, so little heat leaves and the skin overshoots; then it looks unstable, and so on.
The swing raises the sum, since evaporation is steeper on the warm side.

| noon sun | 7.5 min | 15 min | 20 min | 30 min | 1 h | 1 h: spread with 7.5 and 15 min |
|---|---|---|---|---|---|---|
| 300 | 10.471 | 10.467 | 10.470 | 10.484 | 10.602 | 1.29 % |
| 400 | 17.733 | 17.715 | 17.710 | 17.719 | 17.884 | 0.95 % |
| 500 | 25.456 | 25.420 | 25.408 | 25.408 | 26.756 | 5.26 % |
| 550 | 29.384 | 29.339 | 29.322 | 29.630 | 31.346 | 6.84 % |
| 600 | 33.331 | 33.276 | 33.262 | 33.904 | 35.680 | 7.22 % |
| 650 | 37.279 | 37.216 | 37.452 | 37.992 | 39.449 | 6.00 % |
| 700 | 41.167 | 41.172 | 41.316 | 41.644 | 42.923 | 4.27 % |
| 800 | 48.545 | 48.522 | 48.573 | 48.749 | 49.568 | 2.16 % |
| 900 | 55.302 | 55.291 | 55.298 | 55.415 | 55.938 | 1.17 % |

- 7.5 against 15 min: at most 0.2 % in all nine suns. **20 min (most T21 cases, measured on the coordinator's order): at most 0.5 % from 7.5 min** (sun 650). 30 min: up to 2.1 % (sun 650). 1 h: up to 7.2 %.
- The air is held here; whether an answering air calms the swing or not was not tried. The Earth runs use a model step of 15 min, which solves the surface over 30 min (section 7b, correction).
- **Decided by the coordinator (question 313):** F stays at 2 % and is **recorded as missed by today's model at 1 h**. Its part 7.5 against 15 min keeps 2 % and must be met with the key on. Row F2 is added. The test asserts these two and prints the 1 h miss.
- The swing itself is question 315 in the coordinator's register: a known fault, no repair now.

### 7b. Result of the column tests (2026-12-26, key on; code of 28b0185)
**NOT PASSED: F2 is missed in two of nine suns; the other rows are met.** No constant and no limit was changed. Rows A and H came last and are met.

| | result | |
|---|---|---|
| A | `scripts/regress --against aa0e175`, 1 thread, code of 28b0185: all seven cases bit for bit (since then only a log warning with the key on, and tests) | met |
| B | through all states ≤ 1.1·10⁻⁹ W m⁻², ≤ 6·10⁻¹⁷ kg m⁻² s⁻¹ (cover 1 and 0.5, r_s 67 and 10⁹); coupled column with showers, cover 0.7: 5·10⁻¹⁰, 1·10⁻¹⁷ | met |
| C1 | every step of 120 days equal bit for bit: cover 0, and r_s = 0 | met |
| C2 | ≤ 5·10⁻¹¹ | met |
| C3 | in proportion to round-off; factor 0.914, 0.516, 0.096 at 0.1, 1, 10 bar with r_a 70.5 s/m; β in 0–1 everywhere tried | met |
| D1 | 1.3·10⁻⁶ of 14.3 mm/day: 1·10⁻⁷ | met |
| D2 | 7.53 of 14.30 mm/day; skin 296.7 against 294.8 K | met |
| D3 | snow gives all but 7·10⁻⁸ of it; that rest is the braked ground's own, inside D1's limit | met |
| D4 | bit for bit | met |
| E | ratios 0.500–0.506 with 67 s/m, 0.500–0.556 with 10⁹ | met |
| F, 7.5 against 15 min | at most 0.22 % (sun 900) | met |
| **F2** | below | **missed at 800 and 900** |
| G | all fluxes of the sea and ice tiles and the stress on them, bit for bit (test air so heavy that the tiles share nothing) | met |
| H | 3-D T21, one day: 1 against 3 threads, restart after 12 h; cover 0 against the key absent: restart files bit for bit in all three; all fields too (cover 0: only the key's own entries in three json files differ). Made-up test world, step 20 min | met |

F and F2, evaporation in mm over ten days; spread over 7.5 min, 15 min, 1 h:

| noon sun | with plants, 7.5 min / 15 min / 1 h | spread | today's | F2 |
|---|---|---|---|---|
| 300 | 9.291 / 9.283 / 9.367 | 0.91 % | 1.28 % | met |
| 400 | 15.975 / 15.952 / 16.086 | 0.84 | 0.96 | met |
| 500 | 23.130 / 23.085 / 23.278 | 0.84 | 5.26 | met |
| 550 | 26.621 / 26.589 / 26.851 | 0.98 | 6.84 | met |
| 600 | 29.742 / 29.743 / 30.171 | 1.44 | 7.22 | met |
| 650 | 32.537 / 32.564 / 33.142 | 1.86 | 6.00 | met |
| 700 | 35.081 / 35.128 / 35.793 | 2.03 | 4.26 | met |
| **800** | 39.621 / 39.696 / 40.497 | **2.21** | 2.16 | **missed** by 0.05 |
| **900** | 43.640 / 43.736 / 44.699 | **2.43** | 1.17 | **missed** |

**Why (looked at after the miss, judges nothing; test `f2_diagnosis`, sun 900):** *not the swing.* With plants the skin runs smoothly at 1 h too; without them it swings by up to 8 K on the first day (304.9, 298.2, 304.5 K). What is left with plants is a lag: at 1 h the ground
evaporates too little in the morning (hour 7: 0.05 against 0.13 mm) and too much in the late afternoon (hours 15 to 18: 1.10 against 0.94 mm), every day alike, together + 2.4 %. Today's ground has the lag too (last day, no swing: + 1.2 %). That it is larger with plants, because the ground becomes warmer (305 against 302 K), is my reading, not tested.
With the plants the 1 h spread is smaller in seven suns and never above 2.5 %; today's reaches 7.2 %.
**Decided by the coordinator (question 314):** the column stage is not passed; F2 is not reworded, no constant changed.
**Condition for going on, limit fixed before the number (2026-12-26):** with plants, 20 min against 7.5 min within **2 %** in **all nine suns**. 30 min against 7.5 min is information. If 20 min misses: stop.

**A correction found while preparing this, before any number of it (2026-12-26):** the steps of rows F and F2 are *physics* steps, and I read them as the model's time step. **In the 3-D model they differ by a factor 2:** the leapfrog runs the physics, the surface solve among it, over 2Δt
and then advances the ground by Δt with the resulting fluxes (`primitive/physics_step.rs`; SPEC.md line 919; `time-step-convergence.md`, section 12: "the globe's physics works with 30 min"). So a run at 15 min solves the surface over 30 min, one at 20 min over 40 min.
My sentence "the Earth runs use 15 min" was wrong in that sense.
- The condition above is run as it was fixed (plain column, 20 min).
- **Beside it, information without a limit:** the same nine suns with the model's own stepping, solve over 2Δt and ground advanced by Δt, for Δt = 7.5, 15 and 20 min, with plants and without, against the plain column at 7.5 min. Only the surface is stepped this way; the air is held.

### 7c. The condition of question 314: met (2026-12-26)
Evaporation over ten days against the plain column at 7.5 min, in %; with plants unless "today". Only the second column is judged.

| noon sun | plain, 20 min (limit 2 %) | plain, 30 min | own stepping, 15 min | own, 20 min | today, own, 15 min | today, own, 20 min |
|---|---|---|---|---|---|---|
| 300 | -0.11 | -0.05 | -0.58 | -0.70 | -0.45 | -0.52 |
| 400 | -0.20 | -0.19 | -0.80 | -1.00 | -0.65 | -0.80 |
| 500 | -0.27 | -0.30 | -0.92 | -1.15 | -0.72 | -0.91 |
| 550 | -0.16 | -0.13 | -0.72 | -0.92 | -0.75 | -0.94 |
| 600 | +0.04 | +0.20 | -0.31 | -0.36 | -0.77 | -0.97 |
| 650 | +0.17 | +0.41 | -0.02 | +0.05 | -0.77 | -0.99 |
| 700 | +0.25 | +0.56 | +0.18 | +0.33 | -0.71 | -0.91 |
| 800 | +0.34 | +0.70 | +0.42 | +0.67 | -0.49 | -0.62 |
| 900 | +0.38 | +0.77 | +0.55 | +0.85 | -0.29 | -0.34 |

- **20 min: at most 0.38 % (limit 2 %), met in all nine suns.** 30 min: at most 0.77 %, information.
- **With the 3-D model's own stepping** (solve over 2Δt; information): at most 1.15 % at a model step of 20 min and 0.92 % at 15 min; today's ground 0.99 and 0.77 %. No swing in either.
- **The word stays: column stage NOT PASSED.** Above a model step of 20 min the option is untested in this stepping; the log warns.

## 8. What would be touched
`surface/plant_resistance.rs` (new, form and input), `physics/boundary_layer.rs` (factor, second solve for dew), `physics/driver.rs` and `scm.rs` (one more exchange number, the snow's share), `surface/land.rs`, `surface/mod.rs`, `config/`, `primitive/setup.rs`, `toyclim-godot/src/inputs.rs` (looking up the map), README. *Estimate:* 200 lines and the tests.
No default, no criterion, no SPEC.md line changes. A line in SPEC.md §9.4.5 would be the owner's, if the option is ever kept.

## 9. Decided by the coordinator, 2026-12-26
- **310:** r_s in proportion to the surface pressure, 67 s/m at 1013.25 hPa. Wherever the number is quoted, the reference pressure is called ours and the 62 s/m are named.
- **311:** cover as in section 5. No finer cover without a fit of its own. Source, licence and attribution stand in the README.
- **312:** dew is not braked; a departure from the literal eq. (25).
- **314:** the column stage is NOT PASSED; going on was tied to the 20 min condition, met (section 7c).
- Rows E and F first run once on today's model, before anything is built.

## 10. In plain words
Plants do not let water out as freely as a puddle. They hold it back with their leaf pores. Our model does not know this, so its land dries too fast. We add the simplest published brake: one number, tied to how much of the ground is green. No plants, no brake. The number comes from rivers on Earth, so on another planet it is a guess. We expect it to mend a part of the fault.

## 11. The Earth years: pass rule, FROZEN (2026-12-26 20:56, coordinator, question 321)
**Frozen before any run.** The column stage stays NOT PASSED whatever the years give. Tool: `tools/plant_resistance_rule.py`; limits: `plant-resistance-limits.json`. The first proposal is commit 552ee80; two changes were made at the freezing:
- **(a)** evaporation of Amazon and Congo is a harm row of its own. **It was added with the offline number known** (a fall of 5 to 15 W m⁻² there), so it is a row that is expected to be missed.
- **(b)** two judged years, 8 and 9, against two; one was proposed. All allowances are worked out anew.

**Run:** step 1 of the ladder plus the key: `cases/bench/ladder/gate_sea_plants_t42.toml`, cover = the T42 map of section 5, 67 s/m (at 1013.25 hPa; that reference pressure is ours, Earth's covered land has 62). Same start (the gate's restart), year 7 dropped, **years 8 and 9 judged**, once, no constant changed.
Start script: `cases/bench/ladder/gate_sea_plants_run.sh`; first inside it, with the key off, three days bit for bit step 1's program, or the years do not start. The model step is 15 min, so the surface is solved over 30 min (sections 7b, 7c).
**Program:** release build of ef3f462 from a clean clone (`scripts/built_from`: one tree), sha256 54d6e07d225cbc42062e2ff3a79eff22f33682db382078f2b24acc84f896de93; the map 6c7665ba…, the case 6f1959fb….
**The three-day check is met (2026-12-26 22:20, 1 thread):** key off, step 1's case, windows moved to the start: 614 of 615 files bit for bit step 1's program (sha256 7762c585…); `meta.json` differs in the commit alone. The script repeats it only if the program is another one. With the key on one day runs through; the run records a mean cover of 0.7559 and the tool refuses any other.
*Expected time:* 6.5 h on 4 threads (measured for the rain forms, the same three years), about 11 GB.
**Control:** years 8 and 9 of step 1. Every score is taken from the mean maps of the two years, in the test and in the control alike. All values: pure land cells north of 60° S with X-BASE data, W m⁻².

**1. The word.** Evaporation of land: control 59.6, reference 38.7 (X-BASE, at most the rain), excess **E = 20.9**. Chance error of the difference **0.9**, so judgeable. The same fifth and half as the rain forms of 2026-12-25:

| evaporation of land falls by | word |
|---|---|
| ≥ 10.4 (half of E) | "Main cause" |
| ≥ 4.2 (a fifth) | "Contributes" |
| less | "Not the main cause" |

**2. Harm.** Each row is an error that is better when smaller. Harm = it rises above the control by more than the allowance: twice the chance error of (mean of two years) − (mean of two years), which is σ·√(1/2 + 1/2), σ = scatter of one year.

| row | control | σ | allowance |
|---|---|---|---|
| evaporation, 13 regions × 12 months, rms error | 30.2 | 0.84 | **1.7** |
| sensible heat, year, 13 regions, rms error (CERES net radiation − X-BASE) | 32.0 | 0.49 | **1.0** |
| **evaporation of Amazon and Congo, year, rms error of the two** (added, see above) | 0.6 | 2.5 | **5.1** |
| runoff share of land rain, distance from 0.375 | 0.090 | 0.0062 | **0.012** |
| 2 m temperature, 13 regions × 12 months, rms error, K (6.5 K/km to the station maps' height) | 2.42 | 0.27 | **0.54** |
| 2 m temperature, local summer, all land: too warm by, K | 0.31 | 0.19 | **0.38** |
| rain, \|ln(rain/GPCP)\|, all land | 0.324 | 0.025 | **0.049** |
| the same, mean of the 13 regions | 0.487 | 0.061 | **0.123** |
| the same, driest class below 60° | 0.961 | 0.096 | **0.191** |
| rain, 1 − map correlation | 0.196 | 0.015 | **0.030** |
| net balance at the top, distance from CERES (1.02) | 2.06 | 0.28 | **0.56** |

Harm too: humidity on rainless days in the driest class moves by more than ±0.024 (the rain forms' width; control 0.3225, both directions because plants dry the air); evaporation of land below the reference by more than 1.8 (two chance errors); any row of section A of the ladder's sheet missed; any row of P4 or P5 that passes in both years of the control and fails in the test.

**Where σ comes from:** two pairs of years of one model with another course of the weather (step 1, years 8 and 9; step 0, control and gate), σ = √(Σd²/2n). For temperature, rain and the top also the spread of the gate's years 2–6 (73 snapshots each); the larger counts. Two rows use the scatter of the uncut value, because the score itself is cut off or folded at 0: "too warm in summer", and Amazon and Congo (each region's own scatter).

**3. Result.** **PASSED** = "Contributes" or "Main cause", **and** no harm. Else NOT PASSED. Passed does not switch anything on; that is the owner's. **The report gives the size of the gain and of every harm beside the word.**

**4. Beside it, no weight:** evaporation by region (each of the 13), Europe by month, sensible heat, temperature error by region and season, stations' daily maximum and minimum, rain and evaporation of the globe, convective share; the whole ladder sheet.

**Expected** (offline, 67 s/m): evaporation −4.6 to −13.7, so "Contributes" is likely and "Main cause" possible; the lower end lies 0.4 above the limit, less than the chance error. Runoff share 0.34 to 0.44. Dry land hardly changes.
**Expected to go wrong: Amazon and Congo.** They are right today (94 and 93; X-BASE 95 and 94), and the offline test takes 5 to 15 away between 20° S and 20° N, against an allowance of 5.1. So **"NOT PASSED" by this row alone is the likely result**, and the sizes will matter more than the word.

### 11a. Every row tried on the unchanged model
**Single years** of one model against each other, all rows. The limits are made for two-year means, so this trial is stricter than the rule by a factor √2:

| | evaporation falls by | word | harm |
|---|---|---|---|
| step 1: year 8 against 9; 9 against 8 | −0.5; +0.5 | "Not the main cause" | none |
| step 0: control against gate; gate against control | +1.7; −1.7 | "Not the main cause" | none; **one false alarm:** global rain 3.41 against the P4 limit 3.4 |

**Two years against two others**, gate years 2–6, only rain, temperature and the top (from snapshots; the other rows were not saved by year): (2, 3) against (4, 5) and against (5, 6): nothing beyond an allowance. (3, 4) against (5, 6): **a second false alarm, temperature by region and month 0.59 K against 0.54.** Those values come from 73 moments a year and are noisier than a run's own means; the limit was not changed for it.

- **The first false alarm:** that row flips where the model stands on its limit (3.40, 3.41 mm/day in step 0). Step 1 has 3.28 and 3.30, and plants lower the rain, so the row is kept.
- **Near the edge:** net at the top, step 1's two years differ by 0.563 against 0.564.
- **Not independent:** the scatter of evaporation, sensible heat and runoff comes from these same two pairs. That their rows hold here is no proof; with two pairs the scatter itself is uncertain by about a factor 2.
- **False alarms:** eleven rows at two chance errors each, one-sided. If they were independent, about one unchanged run in five would show a harm (estimate). So one harm just above its allowance is weak evidence; the rule still says NOT PASSED.
- **What it cannot see:** a warming that adds less than 0.54 K to the error by region and month, or 0.6 W m⁻² at the top.
- **Do the rows react?** The two finished rain runs, two years each, for information: first form −8.0, "Contributes", no harm; second form −9.9, "Contributes", harm: Amazon and Congo +9.0, humidity +0.060. On humidity that agrees with the rain rule's words.
  *It also warns:* a change of the rain lowers land evaporation as much as plants are expected to. The word says that evaporation falls, not that plants are the reason for today's excess.
- **Changed after the first trial, before freezing:** (1) the scatter of "too warm in summer" was 0 in the gate years, because the row is cut off at 0; it now takes the scatter of the uncut value. (2) Rain is compared with the GPCP map all other sheets use; I had taken another regridding, with 98 in place of 116 mm/yr in the driest class.

## 12. Result of the Earth years (2026-12-27; judged once by section 11 as frozen, nothing changed)
**By the rule: NOT PASSED. The word for the cause: "Contributes".** Evaporation of land falls by **6.8 ± 0.9 W m⁻²** (59.6 → 52.8, X-BASE 38.7), a third of the excess of 20.9 (share 0.33 ± 0.04). Two harms: **Amazon and Congo**, and **too warm in summer**. The column stage stays NOT PASSED as well.

**The run is whole** (checked before any judged number): return code 0, 1095.75 days to day 3287.25, 24 months of budgets, 17 533 hours and 147 snapshots of years 8 and 9, nothing non-finite; energy closure of the air 0.019 W m⁻², water 1.8·10⁻⁶ mm/day; program, case and map by their checksums. All of section A met.

| row | control | with plants | change | allowance | verdict |
|---|---|---|---|---|---|
| evaporation, 13 regions × 12 months, error | 30.2 | 22.8 | **−7.4** | 1.7 | no harm; better |
| sensible heat, 13 regions, error | 32.0 | 25.3 | **−6.7** | 1.0 | no harm; better |
| **evaporation of Amazon and Congo, error** | 0.6 | 14.8 | **+14.2** | 5.1 | **HARM** |
| runoff share, distance from 0.375 | 0.090 | 0.059 | **−0.031** | 0.012 | no harm; better |
| 2 m temperature, regions × months, error, K | 2.42 | 2.49 | +0.07 | 0.54 | no harm |
| **local summer, all land: too warm by, K** | 0.31 | 0.92 | **+0.61** | 0.38 | **HARM** |
| rain, \|ln(rain/GPCP)\|, all land | 0.324 | 0.246 | **−0.078** | 0.049 | no harm; better |
| the same, mean of 13 regions | 0.487 | 0.473 | −0.014 | 0.123 | no harm |
| the same, driest class below 60° | 0.961 | 1.097 | +0.136 | 0.191 | no harm |
| rain, 1 − map correlation | 0.196 | 0.183 | −0.013 | 0.030 | no harm |
| net at the top, distance from CERES | 2.06 | 2.16 | +0.10 | 0.56 | no harm |
| humidity on rainless days, driest class | 0.323 | 0.328 | +0.005 | ±0.024 | no harm |
| evaporation of land below the reference by more than 1.8 | – | 14.1 above | – | – | no harm |
| section A; rows of P4 and P5 | – | all of A met; no row lost | – | – | no harm |

"Better" = improved by more than the allowance; the rule gives it no weight.

**How strong are the two harms?**
- **Amazon and Congo: strong.** 2.8 times the allowance, 5.6 chance errors, and foreseen. Amazon 94 → 81 (X-BASE 95), Congo 93 → 78 (94). They were right before and are now too low.
- **Too warm in summer: weaker, but not a near miss.** 1.6 times the allowance, 3.2 chance errors. No harm lies just over its limit. Even so, one of three trials on the unchanged model raised a false alarm (in another row), so one harm of this size is no proof by itself. It was not foreseen in size. The direction is what less evaporation does.

**Against the expectation:** the fall of 6.8 lies in the offline range (4.6 to 13.7), near its lower end, the one with an answering air. The runoff share rises less than expected (0.285 → 0.316; expected 0.34 to 0.44), because the rain falls too.

### 12a. Beside the rule, not judged (`tools/plant_resistance_beside.py`)
![Change of evaporation by place and by kind of land](../figures/plant_resistance_years.png)

*Left:* change of the year's evaporation, land only. Nearly all green land is red (less): Europe, Russia, eastern North America, India, south-east Asia, the Amazon and central Africa. Deserts and steppes (Sahara, Arabia, central Asia, Australia, the Kalahari) are pale to blue (more). *Right:* today's model, with plants, and X-BASE. Everywhere but in tropical forest the model evaporates too much, with plants too; there it now evaporates too little.

| kind of land (share of area) | control | with plants | X-BASE | part of the −6.8 |
|---|---|---|---|---|
| tropical forest (0.16) | 89.7 | 77.1 | 85.4 | |
| northern forest (0.22) | 64.0 | 52.6 | 31.0 | |
| **all forest, trees ≥ half (0.39)** | 74.7 | 62.9 | | **−4.6** |
| **open land, mostly green (0.45)** | 59.2 | 52.9 | | **−2.8** |
| bare or sparse (0.16) | 24.2 | 27.8 | 7.5 | +0.6 |

- **Season:** local summer −10.2, spring −7.3, autumn −6.1, winter −3.7. Europe: April 110 → 85 (X-BASE 38), July 112 → 90 (86), January 49 → 48 (5). The winter excess stays, as section 6 said.
- **Rain:** all land −82 mm/yr (−7.5 %), forest −152; globe 3.29 → 3.22 mm/day (GPCP 2.69). Land loses about as much rain (6.5 W m⁻²) as evaporation (6.8). **So this run cannot say how much of the fall is the plants' own brake and how much follows from less rain.**
- **Driest land:** 303 → 348 mm/yr (GPCP 116), the wrong way, by 1.4 chance errors of the rain rule (31): not to be told from chance. Bare land evaporates 3.6 more; the control's two years differ by 1.4.
- **Land temperature:** year +0.4 K, summer +0.6, spring +0.9, winter −0.2 (the control's two years differ by 0.7 there). Northern forest in spring +2.7 K. The stations' daily maximum rises 17.5 → 18.0 °C (observed 19.7), the minimum 10.0 → 10.3 (9.4). So at the stations the days, too cool over the year, get better and the nights worse, while the map says that summers were already a little too warm. The two references do not agree on the sign for the days; the rule uses the map.
- **Sensible heat of land** 21.7 → 26.9 W m⁻².
- **Net balance at the top** 3.08 → 3.18 W m⁻² (CERES 1.02); the control's two years differ by 0.56: no change to be seen.
- **Speed: not readable.** 26 718 s for the three years against 23 536 s for the first rain form, both on 4 threads of a shared machine.

**What it means, as a reading:** one resistance for all plants brakes where water is plentiful, the tropical forests too, which were right. The authors name the same weakness (section 6, point 3: broadleaf forest). It takes a third of the excess, mostly in northern and tropical forest, does nothing for bare land and little in winter. Nothing is tuned and nothing is switched on; what follows is the coordinator's and the owner's.
