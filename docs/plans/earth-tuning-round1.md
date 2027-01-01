# Earth tuning, round 1: check of the constants, screen and picks (2026-12-31)

Rules: `docs/plans/earth-tuning.md` (branch `tuning-plan`) with `earth-tuning-amendment-c.md`. Screened state: the start run with 2.4 h and 15 min, year 13. No candidate has been run yet.

**In plain words:** the quick calculation reproduces today's clouds well enough. Of 1024 sets of constants 180 are allowed, 12 of them score better than today's. The best two should gain about 1.4 points of 17. The third, the one nearest today's settings, gains almost nothing. These are estimates from a calculation without weather; only the real runs decide.

**What round 1 runs: x706, x596 and x787 (question 452, decided by the advisor on 31 December, for this round only).** By the plan's rule the picks would have been x706, x596 and x104. The rule was changed **after the screen's numbers and before any run's**: x787, the third lowest J, takes the place of x104, the set nearest today's constants. Reason: x104 gains 0.07 where a gain counts only beyond 0.79, and x706 may fall out by its net. Every limit is unchanged.
x787: `rh_crit_upper` 0.9414, `water_ratio` 0.04058, `water_max` 1.084e-4, `lts_intercept` −0.4508, `r_liquid` 10.39 µm; J 15.92, without cloud water 12.46; E4n 3.54; net +3.54; clouds' error −1.65; cover 0.569; rain 3.10. Its distance from the two others was checked by the same rule (at least 0.05 of a range in one constant).

**Check of today's constants: passed.** Albedo +0.0013 (limit 0.005), clouds' sunlight −0.88 and heat +0.03 W/m² (limit 2), cloud water of the five scored sea areas −1.5 to +3.1 % (limit 5).

**Screen:** 1024 sets, seed 20261230, 37 snapshots; 31 minutes with 9 workers. Not allowed because of (a set can miss several): clouds' error larger than the start's (H2) 789, net (N1) 750, energy rows 456. Rain, cover and cloud shape: none.

| | today | x706 | x596 | x104 |
|---|---|---|---|---|
| why | start | lowest J | second lowest J, far enough from the first | nearest today's with J below the start's |
| `rh_crit_upper` | 0.8762 | 0.9473 | 0.8904 | 0.9076 |
| `water_ratio` | 0.04057 | 0.04833 | 0.02618 | 0.03214 |
| `water_max` | 1.101e-4 | 1.656e-4 | 1.064e-4 | 1.026e-4 |
| `lts_intercept` | −0.5976 | −0.5678 | −0.4013 | −0.5051 |
| `r_liquid`, µm | 10 | 12.99 | 11.47 | 9.39 |
| **J** (without cloud water) | 17.01 (13.87) | **15.57** (13.83) | **15.65** (12.31) | **16.94** (13.17) |
| C cloud water; largest miss E4n | 1.77; 3.96 | 1.32; 2.90 | 1.83; 3.30 | 1.94; 3.89 |
| E1, E2, E3, E5 | 1.50, 1.96, 1.43, 0.23 | 1.26, 1.71, 1.82, 0.56 | 1.33, 1.86, 1.17, 0.22 | 1.33, 1.89, 1.44, 0.24 |
| exact net, W/m² (N1: at most +4.02) | +2.60 | **+4.01** | +2.90 | +2.50 |
| clouds' part of the sunlight error (at most 4.40) | −4.40 | −1.49 | −1.78 | −2.20 |
| clouds' effect, sunlight / heat | −49.8 / 25.8 | −46.9 / 24.3 | −47.2 / 23.5 | −47.6 / 23.5 |
| cloud cover; rain, mm/day | 0.583; 3.02 | 0.543; 3.02 | 0.609; 3.17 | 0.579; 3.10 |

- **x706** gains by cloud water and by less bright clouds; cover gets worse. Its net stands 0.01 under the limit, and single years of the start run differ by 0.5: in the real run it may well fail N1.
- **x596** gains almost only without cloud water: more low cloud over cool sea, less water in cold cloud.
- **x104** is 0.07 better than the start. A gain counts only beyond the scatter between years (0.79 in the start run), so by the screen it cannot win.
- E6, E7 and E8 cannot be computed offline and are held at the start's values.
- *Next in J:* x787 15.92 (net +3.54), x628 16.03 (net +3.27), x211 16.20.
- *Information (question 410), not run:* the smallest cloud error of the allowed sets has x329, 0.01 W/m², J 18.31, place 29 of 180.
- *Held constants:* a tenth of the range in `rh_crit_surface`, `conv_coef` or `conv_max` (down) moves net and clouds by at most 0.05: no question. `conv_max` up cannot be computed.
- **Not visible in the screen:** desert humidity, desert rain, Courant number.

Files, not in git: `tcm-wt-screen/out/tuning/screen_r1.json`; printed output `tcm-wt-tuning/out/{check_r1,screen_r1}.txt`.

# Round 1, read once (2027-01-01, morning)

**In plain words:** one set of constants, **x787**, holds every limit and scores clearly better than today's: 14.67 against 17.01, where 0.79 would be chance. By the written rule it is the winner of round 1. x706 scores still better, but lets the planet take in a little too much energy and is out. x596 holds the limits, but its gain is no larger than chance. The winner is not final: its three further years and its T21 Earth are still to come, and nothing of them has been started.

**The runs:** x706, x596, x787, years 15 to 17 each, started 20:04:49, ended 04:16:06, all nine years with code 0, whole, no warning, no unfinished attempt. Step 15 min, smoothing 2.4 h, the three repairs on, each year from the restart of the year before, the first from the end of the start run's year 14. Constants in each run's record equal to the plan's; checksums unchanged. Closure every year: energy −0.031 to −0.035 W/m², water at most 9e-6 mm/day. Nothing of the reading had been run before the session was cut off in the night; it was run once, in the morning, with the tools as committed in a2c9911.

## Limits (year 15 left out, 16 and 17 read)

| limit | allowed | x706 | x596 | x787 |
|---|---|---|---|---|
| horizontal Courant number, years read | 0.8 | 0.751 | **0.798** | 0.769 |
| the same, left-out year | 1 | 0.726 | 0.735 | 0.710 |
| vertical Courant number | 1 | 0.480 | 0.602 | 0.587 |
| last three waves at 200 hPa | 1.14 | 0.195 | 0.194 | 0.193 |
| hook at 200 hPa | none | 0.44, none | 0.44, none | 0.44, none |
| growth at 200 hPa, % a year | within 2.8 errors | +2.4 ± 2.3 | +0.7 ± 2.6 | +0.7 ± 2.8 |
| 850 hPa | not "piles up" | 0.13 "neither" | 0.13 "neither" | 0.13 "neither" |
| skin temperature, K | 180.7 to 340.1 | 187.7 to 335.0 | 185.6 to 336.3 | 187.0 to 334.9 |
| air temperature, K | 158.1 to 323.4 | 161.7 to 318.5 | 161.7 to 317.6 | 161.3 to 318.6 |
| not finite, model stop | none | none | none | none |
| made energy, W/m² | ±0.10 | −0.032 | −0.034 | −0.032 |
| smoothing's own share, W/m² | 0.01 | +0.0001 | 0.0000 | 0.0000 |
| P4/P5 rows | none lost | 17 of 19 | 17 of 19 | 17 of 19 |
| driest land, rain, mm/yr (by year) | 210 | 168 (194, 142) | 187 (188, 186) | **206** (190, 223) |
| driest land, humidity (by year) | 0.3518 | 0.341 (0.345, 0.337) | 0.347 (0.349, 0.345) | 0.347 (0.349, 0.344) |
| **verdict of the limits tool** | | HOLDS | HOLDS | HOLDS |

P5 rows failing in all three, as in the start run and not counted: northern snow, computing time. **The two corrected limits of question 450 made no difference here:** all three hold the wording of 30 December too (Courant number at most 0.8 in every year; humidity 0.3407, 0.34695, 0.3467 against 0.347).

## Score and the further conditions

| | start | x706 | x596 | x787 |
|---|---|---|---|---|
| **J** (single years) | 17.01 (16.62, 17.41) | 14.02 (14.00, 14.07) | 16.42 (17.08, 15.83) | **14.67** (14.50, 14.85) |
| change; chance | | −2.99; 0.79 | −0.59; 1.25 | **−2.34; 0.79** |
| better beyond chance | | yes | **no** | yes |
| J without cloud water; change; chance | 13.87 | 12.02; −1.85; 1.05 | 13.12; −0.74; 1.39 | 11.17; −2.69; 1.05 |
| **N1:** exact net, W/m², at most +4.02 (years) | +2.60 | **+4.18 (4.26, 4.08): NOT met** | +2.93 (2.95, 2.88) | +3.64 (3.43, 3.83) |
| **H2:** clouds' sunlight error, at most 4.40 | −4.40 | −1.52 | −2.74 | −2.32 |
| E1, E2, E3 | 1.50, 1.96, 1.43 | 1.18, 1.64, 1.75 | 1.44, 2.00, 1.15 | 1.17, 1.70, 1.45 |
| E5, E6, E7, E8 | 0.23, 2.22, 0.88, 0 | 0.37, 2.05, 0.74, 0 | 0.28, 2.25, 0.77, 0 | 0.31, 2.08, 0.61, 0 |
| C; E4n | 1.77; 3.96 | 1.41; 2.80 | 1.82; 3.17 | 1.87; 3.31 |
| clouds' effect, sunlight / heat; cover | −49.8 / 25.8; 0.583 | −47.0 / 24.4; 0.548 | −48.3 / 23.7; 0.613 | −47.8 / 24.3; 0.576 |
| rain, mm/day; rain map | 3.02; 0.825 | 3.02; 0.817 | 3.12; 0.829 | 3.07; 0.843 |
| named rows lost | | N1 | none | none |
| **can it win** | | **no: N1** | **no: within chance** | **yes** |

**By the written rule: x787 is the winner of round 1.** It is the only candidate left, so the order among several (P5 rows, then J) is not needed. Round 2 is only for the case that no candidate is allowed or none beats the start; it is not needed.

**Worse than the start beyond chance, named as the plan asks (it excludes nobody):** x787: E5 (winter low cloud) +0.08, and the cloud water C +0.10. x706: E3 +0.33, E5 +0.15. x596: E5 +0.05.

**To be known with the result**
- **x787 was not a pick of the plan's own rule.** With x706, x596 and x104 this round could have had a winner only in x104, which was expected to gain 0.07. The change (question 452) was made after the screen's numbers and before any run.
- *About 1.0 of x787's gain of 2.34* comes from humidity over the winter sea (E6) and the Hadley cells (E7). The screen does not compute them and the plan expected the constants to move them hardly. Years 4 to 6 will show whether that part stays. Without them the gain would be 1.36, still more than 0.79 (a calculation beside the rule).
- **Its desert rain is close to the limit:** 206 of 210, one of the two years above it (223). In years 4 to 6 it may fail.
- **The net is higher than today's,** +3.64 against +2.60. By the plan's line (0.68 K for 1 W/m²) a free ocean would end about 0.7 K warmer than with today's constants (*estimated*, at least ±1 K).
- x706 misses N1 by 0.16; its two years differ by 0.18 and both are above. N1 has no allowance.

## Forecast of the screen beside the runs (change against the start)

| | x706: forecast, run | x596 | x787 |
|---|---|---|---|
| J | −1.44, −2.99 | −1.36, −0.59 | −1.09, −2.34 |
| E1 | −0.24, −0.32 | −0.17, −0.06 | −0.31, −0.33 |
| E2 | −0.25, −0.32 | −0.10, +0.04 | −0.27, −0.26 |
| exact net, W/m² | +1.41, +1.58 | +0.30, +0.32 | +0.94, +1.04 |
| clouds' error (H2), W/m² | +2.91, +2.89 | +2.62, +1.66 | +2.75, +2.08 |
| clouds' effect on sunlight, W/m² | +2.91, +2.86 | +2.62, +1.58 | +2.75, +2.00 |
| clouds' effect on heat, W/m² | −1.50, −1.40 | −2.32, −2.09 | −1.81, −1.54 |
| E4n | −1.06, −1.16 | −0.66, −0.79 | −0.42, −0.65 |

The net is foretold to 0.2. By area the screen is worst at 20–40° S: it foretold +0.35 (x787) and −0.36 (x596), the runs gave −2.35 and −2.41; the clouds there got brighter, not weaker. Both sets have more low cloud over cool sea; the daily cycle of that cloud is what the screen does not know (*guess*).

## Maps of x787 (opened and looked at)

![rain](../figures/tuning/r1_x787_rain.png)

**Rain.** The belts are in place and the pattern is nearer to GPCP than in the start run. Against the start run: less rain over the Arabian Sea, western and southern India, Indochina and southern China; more over Bangladesh and Burma, where it was too wet already, over southern Africa, the northern Amazon and eastern Brazil. Still too dry over the equatorial Indian Ocean, parts of the Amazon and the Atlantic rain belt. In the driest land the change is patchy: more in the western Sahara and the Gobi, less in Iran and eastern Arabia.

![clouds](../figures/tuning/r1_x787_clouds.png)

**Clouds and temperature.** The too bright clouds over the western Pacific and the Arabian Sea are weaker than in the start run, but still there; off Central America they stay. Off Namibia, western Australia and Peru the missing low cloud is partly made good. Cover around Antarctica is still far too low. The clear sky still lets out too little heat over the tropics. Northern Canada and parts of Antarctica stay more than 8 K too warm. No ripples from the grid.

Files, not in git: `tcm-wt-tuning/out/tuning/r1/{x706,x596,x787}.json`, `joined_*`; printed output `tcm-wt-tuning/out/reading_r1.txt`.
