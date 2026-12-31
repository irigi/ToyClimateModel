# Earth tuning, step 1: the start run read once (2026-12-31)

Plan: `docs/plans/earth-tuning.md` on branch `tuning-plan` (frozen, approved 2026-12-30). Tools: `tools/tuning_score.py` (main), `tools/tuning_limits.py` (PR #202). Program 0e78bc8, constants untouched. No limit was changed before or after the reading.

**In plain words:** the longer smoothing time of 12 h does not hold, on either grid. On the fine grid (T42) the runs are sound and the smallest waves behave, but the deserts get too much rain: 232 mm a year, at most 210 allowed. On the coarse grid (T21) the rain map is clearly worse than with today's 2.4 h, mostly too much rain over Indochina and the Bay of Bengal. By the plan the next run would be the same start run with 2.4 h; the owner is asked first. Nothing of the search was started.

## 1. T42, 12 h with 10 min: DOES NOT HOLD (year 14 left out, 15 and 16 read)

| limit | measured | allowed | |
|---|---|---|---|
| horizontal Courant number, any step | 0.525 | 0.8 | met |
| vertical Courant number | 0.396 | 1 | met |
| last three waves at 200 hPa / power law | 1.070 (years 1.082, 1.058) | 1.14 | met |
| hook at 200 hPa | 0.78, none | none | met |
| growth at 200 hPa | −2.2 ± 1.7 % a year | not beyond 2.8 errors | met |
| 850 hPa | 0.69, "neither" | not "piles up" | met |
| skin temperature | 189.1 to 335.3 K | 180.7 to 340.1 | met |
| air temperature | 161.8 to 317.8 K | 158.1 to 323.4 | met |
| not finite, model stop | none | none | met |
| smoothing's own share of the made energy | −0.0000 W/m² | 0.01 | met |
| named rows of P4/P5 | none lost (17 of 19; snow and speed failed before) | none lost | met |
| **driest land, rain** | **232 mm/yr** (years 203, 261; observed 116) | **210** | **BROKEN** |
| **driest land, humidity on rainless days** | **0.349** (years 0.347, 0.351) | **0.347** | **BROKEN** |

Steps above Courant number 1: 0 in all three years, 0 in the two judged alone.

- *Size of the misses:* the rain is 22 mm/yr over and the two years differ by 58; year 15 alone would be inside. The humidity is over by 0.002, less than the two years differ (0.004). The rule has no margin for chance; the verdict stands.
- *Against the older run with this rain repair* (3a: 2.4 h, 15 min, no energy repair): 166 (years 168, 163) and 0.341. All three years here (230, 203, 261) are above it.
- *Where the +66 mm/yr lie:* Arabia and Iran +30, central Asia +16, Sahara +13, the Thar +9. India's monsoon is stronger too (summer less winter 20.1 against 12.9 mm/day).
- *Cause not known.* Smoothing, step and energy repair changed together against 3a. Only the 2.4 h run with the energy repair separates that repair from the other two.

## 2. T21, 12 h against 2.4 h: DOES NOT HOLD, clear harm in the rain map (years 14 to 18)

| error row | 2.4 h | 12 h | change | in allowances |
|---|---|---|---|---|
| **rain map, 1 − correlation** | 0.183 | 0.235 | **+0.052** | **+3.3 (limit 2)** |
| evaporation of land, distance, W/m² | 14.1 | 15.2 | +1.1 (limit 1.7) | +1.3 |
| rain, all land | 0.175 | 0.198 | +0.023 (limit 0.042) | +1.1 |
| too warm in local summer, K | 0.47 | 0.65 | +0.18 | +0.8 |
| rain, driest class | 0.759 | 0.780 | +0.021 | +0.5 |
| evaporation by region and month, W/m² | 30.1 | 30.4 | +0.3 | +0.2 |
| sensible heat by region, W/m² | 28.6 | 28.6 | 0.0 | 0.0 |
| evaporation of Amazon and Congo, W/m² | 6.8 | 6.4 | −0.3 | −0.2 |
| 2 m temperature by region and month, K | 2.85 | 2.75 | −0.10 | −0.4 |
| net at the top, W/m² | 1.77 | 1.56 | −0.21 | −0.6 |
| runoff share | 0.086 | 0.080 | −0.006 | −0.7 |
| rain, 13 regions | 0.398 | 0.336 | −0.062 | −1.4 |

- The two harms of December are smaller now and inside their limits. Three rows are beyond one allowance (more than three would break the rule). No row is lost that 2.4 h keeps; the two rows of the driest land fail with **both** values at T21. No step above Courant number 1 in any of the 6 years.
- *How sure:* year by year the rain map has 0.18 to 0.27 with 2.4 h (mean 0.228) and 0.24 to 0.29 with 12 h (0.258): +0.030 ± 0.019, not beyond chance. In the ten-year pair before the repairs the sign was the other way (0.254 to 0.240). The plan says beforehand that five years make a false "back to 2.4 h" more likely. The verdict stands; it is the frozen rule.

## 3. Score of the start state (T42, 12 h, years 15 and 16)

J = 15.63 (years 15.07, 16.26); without cloud water 12.39 (11.87, 12.96). 3a with 2.4 h: 16.98 and 13.90. The gain of 1.35 is just above the 1.19 between the two years here; the years of 3a alone are not in its file, so by the plan's rule it is **not** decided whether it is more than chance.

| part of J | miss in its own unit | years differ by | in the score | share of J | 3a, 2.4 h |
|---|---|---|---|---|---|
| E6 humidity over the winter sea | 0.110 too dry | 0.006 | 2.20 | 31 % | 2.24 |
| E2 clouds' net effect, tropics | 19.4 W/m² too strong (−33.8, CERES −14.4) | 0.7 | 1.94 | 24 % | 1.94 |
| C cloud water, five seas | 1.80 allowances, capped | 0.03 | 1.80 | 21 % | 1.75 |
| E1 clouds' effects in seven bands | 7.0 W/m² | 0.4 | 1.40 | 12 % | 1.51 |
| E3 cloud cover in bands | 0.102 | 0.002 | 1.27 | 10 % | 1.43 |
| E7 Hadley cells | 10 % | 4 % | 0.39 | 1 % | 0.85 |
| E5 low cloud, winter sea | 0.027 | 0.004 | 0.27 | 0.5 % | 0.29 |
| E8 zonal rain | none | 0 | 0 | 0 | 0 |

- **Cloud water, uncapped** (E4n 3.85, limit 1): 15–40° S 3.85, 15–40° N 2.48, tropics 2.14, 40–60° S 1.64, 40–60° N 1.25. **Three regions stand at the cap of 2** (two in 3a; the tropics are new): there J does not see an improvement until it is large.
- **Net at the top:** exact +2.78 (2.69, 2.87), maps +2.88, CERES +1.02; N1 met. Expected were about +3.0.
- **Split against CERES (maps), W/m²:** sunlight coming in −0.11; clear sky reflects too little +2.29; clouds reflect too much −4.08; clear sky lets out too little heat +4.29; clouds hold back heat −0.53.
- Clouds' effect −49.6 / +25.2 W/m², cover 0.598, rain 3.05 mm/day, rain map 0.801 (3a 0.819). Made energy −0.043 W/m².

## 4. The maps (opened and looked at; `tools/tuning_start_maps.py`)

![rain at T42](../figures/tuning/start_rain_t42.png)

**Rain, T42.** The belts are in place. Too wet: India, the Arabian Sea and the Bay of Bengal (6 mm/day and more over), New Guinea, the Andes, the west coast of Canada. Too dry: the equatorial Indian Ocean, the Amazon and southern Brazil, the rain belt of the Atlantic and the eastern Pacific. Against 3a the rain has moved from the South China Sea and Indochina to India and New Guinea. On land a wide wet area runs from Arabia over Iran and Pakistan to China; the pink outlines (driest land) lie partly in it.

![clouds at T42](../figures/tuning/start_clouds_t42.png)

**Clouds, T42.** Too bright over the western Pacific, the Arabian Sea and off Central America; too weak off California, Peru and Namibia, where low cloud is missing, and over southern China. Cover is too low over nearly all seas outside the tropics, most around Antarctica, and too high along the equator in the Pacific. The clear sky lets out too little heat almost everywhere, most over the tropical Pacific and the Arabian Sea. In the net the warm western Pacific loses 30 to 40 W/m² too much, the Sahara, the southern ocean and the eastern subtropical seas gain too much. Air at 2 m: northern Canada and parts of Antarctica more than 8 K too warm; the spots in Tibet and the Andes are partly the smoothed mountains. No ripples or stripes from the grid in any map.
*The net is shown without the difference in incoming sunlight:* the 6-hourly maps give that term a false pattern of four waves around the globe, which cancels in the mean.

![rain at T21](../figures/tuning/start_rain_t21.png)

**Rain, T21.** Both values put far too much rain on Indochina and the Bay of Bengal; 12 h makes it worse (14° N, 101° E: observed 5, with 2.4 h 14, with 12 h 19 mm/day). The 14 cells that add most to the error all lie between India and the South China Sea. Elsewhere the change is patchy: less rain in the northern Pacific belt, some of it back near the Solomon Islands.

## 5. What the plan says next

1. **The owner is asked about both grids.** T42: "the same start run with 2.4 h and 15 min, and the owner is asked. If that fails too: stop, no tuning." T21: back to 2.4 h, step 20 min.
2. After a yes: fallback run `start_t42_2p4h_15min`, 3 years, 4 threads: the plan says 8 h; *estimated* 5 to 5.5 h from the measured 2.3 to 2.5 h a year with 10 min and two thirds of the steps. Then one reading by the same limits.
3. Only if it holds: the check of today's constants in the screen, the screen (1 to 2 h), round 1 with at most three candidates.

*Whether 2.4 h will hold is not known.* 3a kept the driest land with 166 and 0.341, but without the energy repair; the humidity has little room (0.006).

**Files (not in the repository):** `tcm-wt-screen/out/tuning/start/` (`start.json`, `joined/`, the runs); printed output of the three commands in `tcm-wt-tuning/out/reading-start/`.

# The fallback start run read once: 2.4 h with a step of 15 min (2026-12-31, evening)

**In plain words:** 2.4 h does not hold its limits either. Two are broken: on the second and third day of the run a very strong wind near Japan brought one stability number to 0.858 (at most 0.8), and the air over the deserts is slightly too moist on rainless days (0.348, at most 0.347). By the plan the tuning stops here. No constant was checked, screened or changed.

T42, `t42_2p4h`, years 12 to 14 (12 left out, 13 and 14 read), each whole and ended with code 0; checksums as before the start; computing time 6465, 6625, 6870 s with 4 threads (the pause of the laptop not counted).

| limit | measured | allowed | |
|---|---|---|---|
| **horizontal Courant number, any step** | **0.858, 38 steps above 0.8**, all in the left-out year; years 13, 14: 0.700, 0.704 | **0.8** | **BROKEN** |
| vertical Courant number | 0.603 | 1 | met |
| last three waves at 200 hPa / power law | 0.194 (years 0.193, 0.195) | 1.14 | met |
| hook at 200 hPa | 0.44, none | none | met |
| growth at 200 hPa | +1.2 ± 2.5 % a year | within 2.8 errors | met |
| 850 hPa | 0.13, "neither" | not "piles up" | met |
| skin temperature | 186.9 to 334.4 K | 180.7 to 340.1 | met |
| air temperature | 162.4 to 318.1 K | 158.1 to 323.4 | met |
| not finite, model stop | none | none | met |
| made energy | −0.032 W/m² | ±0.10 | met |
| smoothing's own share | +0.0001 W/m² | 0.01 | met |
| P4/P5 rows | none lost, 17 of 19 | none lost | met |
| driest land, rain | 203 mm/yr (years 233, 173) | 210 | met |
| **driest land, humidity on rainless days** | **0.3481** (years 0.357, 0.339) | **0.347** | **BROKEN** |

**What is known about the two misses (measured; it does not change the verdict)**
- *Courant number:* 0.858 came 1.2 days after the start (40° N, 155° E, about 190 hPa, wind 143 m/s); only days 2 and 3 are above 0.8, no later day is above 0.75. No step is above 1. The run stayed sound. Whether the new rain repair, switched on at the start, or the weather of the start state made it is not known; the run before it ended with 0.65 on its last day.
- *Its limit:* 0.8 was fixed beside the long test's 0.535, which had a step of 10 min. Earlier T42 runs with 2.4 h and 15 min reached 0.68 to 0.80 (highest 0.799), so with this step little room was left from the beginning. That was not said when the limit was fixed.
- *Humidity:* over by 0.001; the two years differ by 0.018. The rule has no margin for chance. 12 h missed the same row (0.349); 3a without the energy repair had 0.341.
- *Rain of the driest land:* 203 against 232 with 12 h, but single years go from 173 to 261 over both runs: no difference between them is shown.

**Score, for the record:** J 17.01 (16.62, 17.41), without cloud water 13.87; almost that of 3a (16.98, 13.90). 12 h with 10 min had 15.63: better by 1.38, more than either run's years differ (1.19, 0.79). Parts: E1 1.50, E2 1.96, E3 1.43, C 1.77, E5 0.23, E6 2.22, E7 0.88, E8 0. E4n 3.96, two regions at the cap (15–40° N 2.54, 15–40° S 3.96), the tropics just under it (1.97). Net exact +2.60, maps +2.83; split: clear-sky sunlight +2.25, clouds' sunlight −4.40, clear-sky heat +3.97, clouds' heat +0.03, incoming −0.04. Clouds' effect −49.8 / +25.8, cover 0.583, rain 3.02 mm/day.

![rain, 2.4 h](../figures/tuning/start_rain_t42_2p4h.png)

**Rain.** The same picture as with 12 h, with less excess over India and New Guinea: too wet over India, the Arabian Sea, Indochina and east Africa; too dry over the equatorial Indian Ocean, the Amazon and the Atlantic rain belt. Against 3a the change is patchy; less rain over Burma and the South China Sea, more over India, Pakistan, Iran and eastern Arabia, which is where the driest land gets wetter.

![clouds, 2.4 h](../figures/tuning/start_clouds_t42_2p4h.png)

**Clouds and temperature.** As with 12 h: clouds too bright over the western Pacific, the Arabian Sea and off Central America, missing off California, Peru and Namibia; cover too low around Antarctica; clear sky lets out too little heat over the tropical Pacific and the Arabian Sea; northern Canada and parts of Antarctica more than 8 K too warm. No ripples from the grid.

**Next, by the plan:** "If that fails too: stop, no tuning." The check of the constants and the screen were not run. What follows is the owner's to decide.

Steps of the runs: T42 2.4 h 15 min; T42 12 h 10 min; both T21 runs 20 min.

**Added at 19:30, after the owner's decision (question 450):** the text above is the reading under the wording of 30 December and stays: the start run missed two limits. Both were then corrected by the owner, after this result and with reasons; under the corrected wording the start run holds, and the tuning goes on (`earth-tuning-amendment-c.md`).
