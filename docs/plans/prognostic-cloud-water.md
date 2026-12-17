# Clouds that carry their own water: design, prototype, first results (2026-12-17)

**Status: prototype, off by default.** `[clouds] condensate = "prognostic"`. No default, existing case or SPEC.md is changed.
Code: `physics/clouds/water.rs`, tests `physics/clouds/tests_water.rs` and one in `scm/tests.rs`.

## Answer

1. **It works technically.** Water and energy close in single columns and in the 3-D run, nothing goes negative, the key-off model
   is bitwise the old one.
2. **It removes three Earth-fitted numbers** (`water_ratio`, `water_max`, the 320 m cap) and gives Earth the right order of cloud
   water without any tuning: 124 g m⁻² against 70 now. But untuned Earth reflects 11 W m⁻² more than now, and it was already too bright.
3. **It does not close the Yang albedo gap.** Day-side albedo does not rise (core 0.451 with and without; planet 0.396 against 0.402).
   The expectation of +0.03 to +0.08 in `cloud-deck-diagnosis.md` §3 is **refuted** for this scheme with these constants.
4. **Recommendation: do not adopt it now.** It is the better-founded scheme, but it means retuning Earth and repeating the
   coupled run, and the benchmark that motivated it does not improve. Keep the branch; decide after the Earth retuning.

## 1. What it does

Now the model asks only "how humid is it?" and looks up a fixed amount of water for a cloud; whatever condenses rains out in the
same step. In the prototype, water that condenses stays in the air as cloud, moves with the wind, and leaves as rain, as snow or
by evaporation. The amount of cloud water is the balance of these, on every planet. **The cloud cover is still the present one**
(humidity, stability and convective laws).

One extra tracer q_c holds liquid and ice together; the ice share is the model's present function of temperature (0 at 0 °C, 1 at −20 °C).

| Process | Law | Source (IFS Cy41r2, Part IV ch. 7) |
|---|---|---|
| Condensation, evaporation in cloud | C = −a dq_s/dt, E₁ = a dq_s/dt; dq_s/dt from the vertical motion and this step's heating | 7.23, 7.25, 7.45 |
| Supersaturation of a cell | becomes cloud (now: rain) | §7.3.4 makes rain of it; changed, see below |
| Mixing with clear air | E₂ = a K (q_s − q), K = 3e-6 s⁻¹ | 7.47 |
| Liquid to rain | a c₀ q_cld [1 − exp(−(q_cld/q_crit)²)]; c₀ = 1.67e-4 F s⁻¹, q_crit = 0.25/F g kg⁻¹ | 7.49–7.52, ocean value everywhere |
| Collection by falling rain | F = 1 + 100 √P (P in kg m⁻² s⁻¹, inside the cloud) | 7.52 |
| Ice to snow | same form, c₀ = 1e-3 e^{0.03 (T−273.15)} s⁻¹, q_crit = 0.03 g kg⁻¹ | 7.55 |
| Ice fall | 0.13 m s⁻¹, solved from the top down, implicit | section (i), 7.81 |
| Convective cloud | share `cw_detrain` = 0.1 of the convective condensate stays in the air | **no source: the one free knob** |

Differences from the source, with reasons:
- **Supersaturation goes to the cloud, not to rain.** Our cover is diagnosed, so a saturated cell is simply a full cloud.
- **No new-cloud term C₂ (7.29).** It belongs to a prognostic cover.
- **Convection.** The IFS feeds cloud from its updraught (7.21). Our convection scheme has no updraught, hence the knob.
- **The IFS itself runs a newer rain law by default** (Khairoutdinov–Kogan). It needs a droplet number, an Earth aerosol property.

**Energy.** Cloud water counts as liquid. Condensation releases the heat of vaporisation; the heat of fusion is released when the
water leaves as snow. So c_p T + L_v q changes only by L_f × snow, and ice carried into warm air makes no error. The price: ice cloud
warms its surroundings slightly too little while it exists.

**Order:** same place in the step as large-scale condensation, and it also does the cloud diagnosis. The radiation sees the same
memory layout as before (cover, in-cloud liquid, in-cloud ice).

## 2. Tests (all pass)

| Test | Result |
|---|---|
| 600 random columns, steps 1 min – 2 h, with vertical motion and convection | water closes to < 1e-10 kg m⁻², energy to < 1e-5 J m⁻² per step; no negative water |
| Full single-column model, 480 steps, ocean and moist land | residuals ≤ 7e-9 W m⁻², ≤ 8e-18 kg m⁻² s⁻¹ (limits 1e-6, 1e-9) |
| Steady ascent, saturated layer | supply equals an independently lifted parcel within 1 %; rain release equals supply within 0.1 % |
| No source | cloud only decays |
| Step size: 20 and 40 min against 1 min, 2 h decay | liquid: 3 % and 6 % of the starting amount; ice: 3 % and 6 % |
| Step size: 40 min against 1 min, 2 h ascent | within 10 % (warm cloud 7 %) |
| Instant rain-out | reproduces the present large-scale rain within 2 % |
| **Key off** | 20-day T21 Earth run against `origin/main`: 433 of 434 output files identical, the other is `meta.json` (git hash only) |
| 3-D water, key on, 120 days | vapour + cloud change 2.142, evaporation − rain 2.139 kg m⁻² (397 evaporated): closes to 0.003 |

Two test limits were set after seeing the numbers: the decay test first asked for a *ratio* within 15 %, which fails for ice because
almost nothing is left after 2 h; it now compares with the starting amount.

## 3. Earth, T21, prescribed sea surface, untuned

From the end of `cases/bench/q46/t21_gate_a_both.toml` (6 years), key switched on, 30 days skipped. February–May, against the same months of
the 5-year key-off mean. One season of one year against five, so differences below about 1–2 W m⁻² mean nothing.

| | off | on |
|---|---|---|
| Cloud water, g m⁻² (tropics / rest) | 70 (75 / 66) | **124** (150 / 102) |
| — of it above σ 0.4 / σ 0.4–0.65 / below | 3 / 22 / 46 | 9 / 27 / 87 |
| Cover | 0.69 | 0.67 |
| Shortwave cloud effect, W m⁻² | −61.3 | **−71.4** |
| Longwave cloud effect | 29.0 | 33.2 |
| Absorbed sunlight | 223.3 | 212.4 |
| Outgoing longwave | 232.0 | 228.4 |
| Net at the top | −8.7 | −16.1 |
| Planetary albedo | 0.344 | 0.376 |
| Rain, mm d⁻¹ (convective) | 3.53 (0.54) | 3.29 (0.50) |

(Observed, as used in `docs/tuning.md`: cloud effects −45.2 / +25.8 W m⁻², albedo 0.291.) **The added water is mostly low cloud.**
Our low layers are some 500 m thick, real stratocumulus 200–300 m; the 320 m cap used to hide that.

**Sensitivity runs**, not a tuning; nothing was chosen from them:

| February only | cloud water | SW / LW effect | absorbed sunlight | albedo |
|---|---|---|---|---|
| off (5-year mean) | 70 | −64.5 / 28.4 | 228.2 | 0.345 |
| on | 121 | −73.7 / 32.5 | 218.5 | 0.373 |
| on, rain threshold halved (`cw_crit_liquid` 1.25e-4) | 108 | −69.5 / 32.1 | 223.1 | 0.360 |
| on, mixing × 10 (`cw_mix` 3e-5) | 107 | −66.7 / 32.0 | 225.4 | 0.354 |
| on, no collection (`cw_collect` 0) | 155 | −78.8 / 35.3 | 213.3 | 0.388 |

The convective share hardly matters: `cw_detrain` 0.3 instead of 0.1 gave 129 against 126 g m⁻² and 1 W m⁻² less absorbed sunlight (7 snapshots, 30 days; run then stopped).
So the published constants are within reach of the present Earth state, but no single one brings Earth to the observed values; nor does the present scheme.

## 4. Yang et al. (2013), 1600 W m⁻², 3400 K star, untuned

From day 1800 of the saved run with both shortwave keys, 200 days, the last 100 used. Off is continued the same way. The slab ocean
(50 m) has not settled in that time: the key-on climate was still cooling.

| | off | on |
|---|---|---|
| Albedo, planet | 0.402 | **0.396** |
| Albedo, 0–30° / 30–60° / 60–90° from the substellar point | 0.451 / 0.384 / 0.378 | 0.451 / 0.388 / 0.355 |
| Cloud water, same rings, g m⁻² | 416 / 172 / 45 | 443 / 145 / 42 |
| Cloud water, planet: above σ 0.4 / 0.4–0.65 / below | 35 / 19 / 22 | 16 / 15 / 38 |
| Cover, planet / night side | 0.87 / 0.79 | 0.58 / **0.30** |
| Shortwave / longwave cloud effect | −140 / 33.8 | −137 / **20.8** |
| Surface temperature, K (night side) | 268.1 (248.3) | 264.4 (242.1) |

(Paper: 0.48 in CAM3.) **Why the core does not brighten.** Water in a raining cloud hardly depends on how fast it condenses, because falling
rain sweeps it up. From the rain law alone, with the supply spread over 500 hPa: 1, 3, 10, 30 mm of rain per day hold
0.08, 0.10, 0.13, 0.19 g kg⁻¹ in the cloud. The fixed cap is 0.117 g kg⁻¹. So the cap, for all its Earth origin, happened to be about
what this law gives. The diagnosis expected more because its crude balance had no collection.

**Why the night side clears.** A cloud now starts drying its air before the whole cell is saturated, and thin ice falls out. Cover
follows humidity, so it drops. The planet cools by 4 K, and the planetary albedo did not rise, so the cause is the lost longwave trapping. I have not
checked whether the thinner night cover is right.

## 5. Limits

- T21 and short runs. No T42, no Hab 1 run, no slab Earth, no climate in equilibrium on Yang.
- Cover is still an Earth-fitted humidity law; only the water is new. The cover and water can disagree (a cover without water).
- Rain does not evaporate on its way down (as now); the IFS lets part of it evaporate.
- Fall speed 0.13 m s⁻¹ ignores gravity and air density. In general it should rise with gravity: to be settled before use on other planets.
- The droplet-related constants (c₀, q_crit) are values for Earth's ocean air. Better than a cap, but not free of Earth.
- The CAM3 note (§4.5), whose scheme the Yang paper used, could not be fetched, so this is **not** a test of CAM3's clouds.
- Only water is tested as the condensing substance. Semi-Lagrangian tracers are required (spectral transport is refused).
- A restart written without the key can be continued with it; cloud water then starts from zero and fills in a few days.

**To repeat a run:** add `condensate = "prognostic"` under `[clouds]` in the `q46` case, set a longer `length` and a later
climatology `start`, and run with `--restart` from the saved q46 run. The prototype's own case files are not committed.

## 6. Cost and knobs

One model step is 23–28 % slower at T21 on one thread (231 → 282, 217 → 269 ms; machine shared): physics +4 %, the rest is moving the second tracer. A second tracer also adds its arrays to the restart files.

| | before | after |
|---|---|---|
| Water knobs | `water_ratio`, `water_max`, `low_thickness`, `low_thickness_pressure` | `cw_detrain` (free); `cw_crit_liquid`, `cw_rate_liquid`, `cw_collect`, `cw_rate_ice`, `cw_crit_ice`, `cw_fall_ice`, `cw_mix` (published values) |
| Fitted to Earth's radiation | 3 | 0 so far; a retuning would probably use `cw_crit_liquid` and the cover's `rh_crit` |

The two sets refuse each other in a case file.

## 7. Work order, if the owner wants it (for Opus)

Each step stops the work if its rule fails; report, do not adjust the rule.

1. **Low-cloud thickness.** Let a low cloud fill only part of a thick layer, from a published law, not a new constant. *Stop* if no
   source gives one that holds at any gravity and level set.
2. **Rain evaporation** (IFS 7.67–7.70) and fall speed against gravity and density, each with column tests first. *Stop* if closure
   is worse than 1e-6 W m⁻² or 1e-9 kg m⁻² s⁻¹.
3. **Earth retuning at T21**, at most 12 runs, on Earth targets only, range written down before the first run: `cw_crit_liquid`,
   `rh_crit_surface`, `rh_crit_upper`. *Stop* if the best set is worse than the then-frozen present scheme on the P4 bands.
4. **T42 Earth gate**, then Yang and Hab 1 once each, **recorded, not tuned**. *Stop* if Hab 1 leaves the THAI range.
5. Only then: the owner decides on the default, and the coupled run is repeated.

## 8. Decisions for the owner

1. **Merge the prototype with the key off, or leave it on its branch?** Merging costs nothing at run time; it adds about 700 lines
   to maintain. I would leave it open until after the Earth retuning.
2. **Continue with §7?** I would not do it before the coupled Earth run. The reason to do it later is fewer Earth-fitted numbers,
   not the Yang albedo.
3. **Record the Yang gap (0.40 against 0.48) as a known limitation.** With this result, water supply is no longer the leading explanation;
   what remains is the rain efficiency of CAM3, the width of the deck and CAM's own shortwave bias (`cloud-deck-diagnosis.md` §1).
