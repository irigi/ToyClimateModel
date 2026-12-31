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
