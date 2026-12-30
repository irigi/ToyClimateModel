# Dry planet (THAI Ben 1) with the 54-term longwave, and the tilted planets: readings fixed before the numbers

Investigation week, sections a and d of `docs/plans/investigation-week.md` (branch `coord-rulings-2026-12-26`), questions 296 to 299. Information only:
no verdict on a benchmark, no repair, no default, criterion or constant changed. The 54-term form is NOT PASSED and stays off.
Known when this was written: all numbers of the entries "2026-12-23" and "2026-12-24" on Ben 1 (control 228.3 K, R2 212.9 K), and the Earth year of the form. **Not known: any number of the 54-term form in Ben 1's air, offline or in 3-D.**

## A. Offline: the form against line by line
- Columns: the last saved state of the control (`out/bench/thai_ben1_accept`) and of R2 (`out/q236/r2`), 256 cells each, chosen as on 2026-12-23. Reference: `tools/lbl_dry.py` with N2-N2, the same tables (`tab_a`).
  This reference is not the one the form was fitted to (`lbl_ref.py`). It holds its strengths at 150 K below 150 K, like the form.
- First a few cells of the control are computed again; they must equal the saved ones. Else stop.
- Measures as there: outgoing longwave, downward at the ground, heating by layer, for globe, day and night half; today's form and R2's constants beside it. Error of the reference: **2 W m-2 (outgoing), 5 (downward)**.
- *Reading, for each state:* the form is "right in this air" if globe, day and night all differ by at most 2 and 5 W m-2; otherwise "off", with the half and the sign named.
- Cells with a layer below 150 K are counted in all 2048 cells; what holding that air at 150 K does to the fluxes is printed.
- **Prediction before the run,** by one factor from the two finished runs: from the control to R2 the globe fell 15.4 K for the change of the downward flux on the control's columns between today's constants and R2's. The same kelvin per W m-2 times the 54 terms' change gives the predicted globe. Committed before the run. Its error is guessed at 4 K.

## B. The run
- `cases/bench/thai/ben1_fewband_t21.toml`: the judged case with `lw_form = "few_band"`; `t` is added to the output. 1098 days from the same isothermal start, mean of days 366 to 1098, 2 threads.
- Program: `out/ben1fb/bin/toyclim_lwinfo` (a673e03, sha256 d42bd3fe…, the program of the Earth year; the model code of this branch is the same). First it repeats the judged run's first 61 days with the form off; bitwise, or the difference is named and the run waits.

**Settled** (one rule, tried on both finished runs): over the last 366 days, from the 7 global rows of `diagnostics.csv`, the trend of T_s is at most 1.0 K per 366 days and outgoing longwave less absorbed starlight at most 1.0 W m-2, both either way.
The control has -0.41 K and -0.20 W m-2, R2 -0.46 and -0.13: both settled. The limits are chosen by me with these two values known; they are not SPEC.md's rule (10 years, 0.02 K/yr, 0.3 W m-2), which no Ben 1 run has been held to.
A run that is not settled gets no row of the table; it is reported, not continued.

**The number that decides** is the globe's mean T_s of days 366 to 1098, as judged. The mean of the last 366 days (control 227.65, R2 211.99 K) is printed beside it; if the two fall on different sides of a limit the answer is "undecided".

| settled, globe | points to |
|---|---|
| 209.5 to 223.5 K | the longwave is the cause, and this form would cure it. Longwave goes back to the owner before any tuning |
| warmer than 223.5 K | the form does not cure it. A says whether its error in dry air is the reason: yes if its globe downward flux is more than 5 W m-2 too large on the control's columns; if it is right there, the reason is unknown |
| colder than 209.5 K | a second error of the other sign, for example in the heat carried to the night side; or the form itself, if A finds it off by more than 5 W m-2 the other way |

*Inside the range is no pass of the benchmark:* the form has failed its own judging.

**Compared, without limits** (`tools/ben1_few_band.py read`): globe, day and night half: T_s, coldest and warmest cell, longwave down at the ground, outgoing longwave, absorbed starlight; day less night. Beside the control, R2, ExoCAM, LMD-G, ROCKE-3D and the UM (both files; the UM's globe is 213 K in the paper).
Layers below 150 K: counted in the 18 snapshots of `t` (every 61 days; between them cells are missed), with share of area and of air. More than 1 % of the air below 150 K in any snapshot after day 366 means "outside the form's stated range", said in the first line of the result.

### Added before the run, after part A on the control's columns (no reading changed)
- Control's columns: the 54 terms are **right in this air**: outgoing +0.61 / +0.92 / +0.30 W m-2 (globe / day / night), downward -0.48 / -0.99 / +0.03. Today's form: -7.11 / -21.60 / +7.37 and +33.78 / +33.98 / +33.58; R2's constants +2.49 / +0.83 / +4.14 and +1.58 / +0.34 / +2.82.
- **Prediction by the rule of A:** (212.92 - 228.27) K / (1.58 - 33.78) W m-2 = 0.477 K per W m-2; the 54 terms' change of -34.26 W m-2 gives **211.9 K, error guessed at 4 K**.
  The rule looks at the ground only. The 54 terms cool the air itself 3.9 W m-2 less than R2's constants (loss of the air +0.13 against +4.06 from the reference); by that I would expect a little warmer than R2, not colder. Expected span therefore 211 to 217 K (guess).
- The reading tool had a code review (medium) before the run: three findings, all repaired (the 1 % rule for air below 150 K is now applied by the tool; missing snapshots and mixed states are refused).
- The program repeats the judged run's first 61 days bitwise with the form off (8 fields, all rows and columns of `diagnostics.csv`), with `t` added to the output.

## D. Continuation of the run by 732 days (coordinator's order, 2026-12-26, after the run was read; written before the continuation starts)
- **Information only.** The answer of B stays "undecided" whatever comes out; this section has no table and gives no word of its own.
- Purpose: is 215 K where the planet stays, or a point on the way down?
- From the restart of day 1098 (`out/ben1fb/run/restart`) to day 1830, same program (sha256 d42bd3fe...), same case file, 2 threads, new folder `out/ben1fb/cont`, script `out/ben1fb/cont.sh`.
- **Printed are only** (`tools/ben1_few_band.py last out/ben1fb/cont 1830`), from the 7 instantaneous global rows and the 7 snapshots every 61 days from day 1464 to day 1830, both ends included and all with equal weight:
  1. the mean of T_s;
  2. the trend of T_s: least-squares line through the 7 rows, times 366 days, with its own error, one standard error from the scatter about the line with 5 degrees of freedom. The rows are taken as independent; if they are not, the true error is larger;
  3. the largest share of the air's mass below 150 K in one of the 7 snapshots.
- Beside them only the same three numbers for days 732 to 1098: 214.68 K, -1.03 +/- 0.43 K, 1.08 %.
- Known limits: the air at the top stays outside the form's stated range, and one more year of 7 rows cannot show a drift smaller than about 0.8 K per 366 days (two standard errors).

## C. Tilted planets (item 7)
- Program, cases and rule unchanged: `toyclim_main_abfcd17`, `lin15_def_o*_t21_cont.toml`, pieces of 3600 days each from the previous restart (`_c2`, `_c3`, …). Order: 23.5°, 54° (up to 4 pieces each), then 0° one piece.
- **Settled** = `tools/equilibrium.py` on the last 10 years: trend below 0.02 K/yr and net top less closure residual within 0.3 W m-2. A case stops at the first piece that passes; one that never passes is "not settled after 60 years".
- With several pieces tested in turn, a chance pass is possible when a slow drift is near the limit; so the trend of every piece is reported, not the last alone.
- Then `tools/obliquity_item7.py` with the last piece of every case (60° and 90°: `_c1`, settled on 2026-12-22). Reported: pole less equator by case, the place of the sign change, beside 45.7° of years 11 to 20.
- 0°: the ice-cap flow (`cum_ice_cap`) is printed beside the balance and **not** counted as known (question 168 b).
- *Expected:* the sign change stays near 46°. Item 7 stays NOT MET either way; no cause is sought here.

## E. Reading of the tilted planets: rows listed before the maps are opened (2026-12-27, 20:50)
**Already seen when this was written:** everything in `out/bench/item7_c2/equilibrium.txt` (annual means, trends, balances of all six pieces) and the coordinator's questions. **Not opened:** any map or other column of `_c2` to `_c5`.

**E1. Asked by the frozen section C:** the test per piece, and `tools/obliquity_item7.py` with the last piece of every case (23.5° `_c5`, 54° `_c2`, 0° `_c2`, 60° and 90° `_c1`). Two of the five cases are not settled, so the sign change is information, as on 2026-12-22.

**E2. Added after seeing the numbers of `equilibrium.txt`** (coordinator's order; no verdict, no limit of a benchmark). Tool `tools/item7_drift.py`:
- *Trend with its error:* line through annual means; the error is one standard error, widened for the correlation of neighbouring years r (factor sqrt((1+r)/(1-r)), r from the residuals, not below 0). Per piece, and over all years from day 3600.
  0°: "slow drift" if the trend over years 11 to 30 is more than two such errors from zero; otherwise "not told apart from year-to-year swing".
- *23.5°, by piece `_c1` to `_c5`:* T_s, absorbed sunlight, outgoing longwave, net at the top, ice cover, cloud cover, vapour, in six bands of 30°; each band's share of the global warming. The planet is all sea, so there is no land row.
- *Globe, clear sky and clouds apart* (`asr_cs`, `olr_cs` in `diagnostics.csv`): which part of the net at the top holds against the warming. This can show **what keeps the warming going**, not what began it. A cause is named only if one part alone is larger than the loss by the warming (outgoing longwave of clear air); otherwise "unknown".
- *How long still:* yearly net at the top (less the closure residual of its piece) against T_s, 23.5°, years 11 to 60. Years are named only if the slope is negative by more than two errors; otherwise "cannot be estimated". 0°: only if E2's trend is a slow drift; otherwise the same words. Hours from `done.txt`.
- *Tried first on known answers:* `_c1` of all cases must give the table of 2026-12-22 (global 286.10 / 288.77 / 293.30 K, ice 0.172 / 0.093 / 0, sign change 45.7°, trends +0.1114 / -0.0223 / -0.0196 K/yr).

## F. Where the heat goes at 23.5° (first job; the owner's condition 3 of 2026-12-27). Written before the terms are computed
**Already seen:** `equilibrium.txt` (net at the top +0.26 to +0.40, closure residual -0.11 to -0.12 W m-2, ice-cap flow, annual T_s) and `run_health.json` of years 1 to 20 (air's closure +0.12). So the size of the made energy below is known; its place, its change, the stores and the feedback are not.
- **Sign:** the tool's residual is sources less stores; positive = the model loses energy. Ours is negative: **the stores gain about 0.11 W m-2 more than comes in, the model makes energy.** It adds to the warming.
- **Budget,** per piece and over all five, exact from the last row of one piece to the last row of the next: S (all stores: air with vapour, mixed layer, ice, snow) = N (net at the top) + I (ice above the 3 m cap, thrown away) + C (made by the model, air and surface apart). The surface store is made again from the restart files (2e8 J m-2 K-1; melt heat 3.34e5 J/kg, ice 917 kg m-3).
- **"Looks like a leak"** if any holds over the five pieces: C above 0.3 W m-2 in size (the limit of the settling rule); C at least half of S (only if S is above 0.1); C of the last piece differs from the first by more than 0.05 W m-2; the surface alone does not close to 0.02 W m-2, or its store cannot be made again from the restarts to 0.02.
- **"Slow adjustment"** if none of these holds, the mixed layer's warming times its heat capacity gives S within 15 %, **and** the yearly net at the top falls as T_s rises, by more than two errors (tool `ahead`): only then is there an end in sight.
- **"Cannot be told from the saved output"** otherwise. In particular: no leak, but the net at the top does not fall. That would be real heat from the star with a feedback that keeps the gap open; which part (ice, clouds, clear air) is read from E2's table, and no end can be named.
- **Tried once first** on 54° `_c2` (settled): no leak may come out, and the terms must add up.
- Limit: C is only known as a sum. Even a small C matters where the net at the top hardly answers to the temperature.

**Result of F (2026-12-27, 21:15): "cannot be told from the saved output"; no sign of a leak.** S 0.458 = N 0.322 + I 0.021 + C 0.116 W m-2 over years 11 to 60; C steady (0.120 to 0.110), a quarter of S, made in the air. Net at the top against T_s -0.003 +/- 0.054 W m-2 per K: it does not close.
By E2's rule the retreat of the ice keeps it open (sunlight kept under clear sky +6.50 against longwave lost -5.92 W m-2, 78 % of the extra sunlight poleward of 60°). Table and limits: `docs/progress.md`, "2026-12-27 (tilted-planets-budget)".

## G. Reading of all tilts from the saved output (2026-12-27, pieces up to 23.5° `_c5`, 0° `_c2`, 54° `_c2`; `_c6` not read)
**The frozen section C asked for:**

| tilt | last piece | trend [K/yr] (limit 0.02) | net top less residual [W m-2] (limit 0.3) | reading | `_c1`: trend, balance |
|---|---|---|---|---|---|
| 0° | `_c2`, years 21-30 | +0.0350 | -0.470 | **not settled** | -0.0196, -0.670: not settled |
| 23.5° | `_c5`, years 51-60 | +0.0936 | +0.508 | **not settled** | +0.1114, +0.425: not settled |
| 54° | `_c2`, years 21-30 | +0.0104 | +0.254 | settled | -0.0223, -0.191: not settled |
| 60°, 90° | `_c1`, years 11-20 | | | settled (2026-12-22) | |

- **Pole less equator:** -61.0 / -34.1 / +16.2 / +21.4 / +32.1 K at 0 / 23.5 / 54 / 60 / 90°. **Sign change at 44.2°** (45.7° in years 11 to 20). Information: two of five cases are not settled, and 23.5° is one of the two that fix the crossing. Asked: 54 +/- 6°. **Item 7 stays NOT MET.**
- 0°, ice-cap flow (not counted as known, question 168 b): +0.487 and +0.429 W m-2.

**Added after the numbers were seen (E2):**
- **0°: "not told apart from year-to-year swing".** Years 11 to 30: -0.0018 +/- 0.0115 K/yr (0.2 errors from zero; r 0.54). By simulation 92 % of trendless series show as strong a trend. The error is itself too small (below): with the corrected memory r 0.75 about +/- 0.017. So a drift of the size of the limit (0.02) is not excluded either.
- **0° cannot pass the balance test as long as it throws ice away at this rate.** With still stores, net top less residual = -(ice-cap flow), here -0.43 to -0.49, beyond the limit of 0.3 whatever the length of the run. With the ice counted the sum is -0.18 and -0.04. The rule for this is question 168 b, the owner's; nothing changed here.
- **What each unsettled tilt would need: "cannot be estimated", both.** 23.5°: net at the top against T_s -0.003 +/- 0.054 W m-2 per K, no slope below zero. 0°: no slow drift shown, slope +0.70 +/- 0.83.
  Cost if continued: 23.5° 2.9 to 4.4 h, 0° 3.4 h per 10 years on 4 threads.
- **54°, a caution:** settled by the rule, but the mixed layer gained 0.25 W m-2 in years 21 to 30 after losing 0.23 in years 11 to 20. Over both: +0.0004 +/- 0.0055 K/yr. A swing, no drift seen.

**Budget at 0° and 54°** (no verdict: rule F was written for 23.5 degrees), W m-2, years 11 to 30:

| | N, top | I, ice cap | C, made in the air | S, stores |
|---|---|---|---|---|
| 0° | -0.698 | +0.458 | +0.128 | -0.113 |
| 54° | -0.019 | 0.000 | +0.050 | +0.031 |

At 0° the energy made (+0.128) is as large as the change of the stores (-0.113), with the other sign. At 54° it is larger than the stores' change. No new rule was written after seeing this.

**What the code review of `tools/item7_drift.py` (medium, 5 findings, all repaired) changed:**
- *Ice-cap heat was missing from the slope.* 23.5°, with it: **-0.024 +/- 0.055** W m-2 per K, mean gap 0.471 (without, as section C counts: -0.003 +/- 0.054, 0.452). 0°, with it: +0.47 +/- 0.77, mean gap -0.084 (without -0.540). Answers unchanged.
- *Errors of trends over 10 to 20 years were too small.* At a true memory of 0.5 over 20 years "two errors" called 14 % of trendless series a drift; the new simulation 8 % (5 asked), so still somewhat too many. The errors keep their values, a chance is printed beside them: 0° 92 %; 23.5° years 11 to 60 below 0.1 %; 54° years 11 to 30 96 %; single first pieces 0° 17 %, 23.5° 6 %, 54° 8 %.
- *The slope from the accumulated flux decides,* not the daily rows; *the tool prints rule F's three-way answer* (mixed layer / S 0.86); *no verdict away from 23.5 degrees.* No number changed.
- Found beside it: `cum_diffusion_ke` counts the loss of a double time step at every step, so it is **twice** the rate. Smoothed wind energy returned as heat at 23.5° is 1.75, not 3.5 W m-2 (printed by the tool only, in no entry). See section H.

## H. Which process makes the energy in the air (coordinator and advisor, 2026-12-27; code, records and saved output, no run)
No rule was fixed before; this is a search. Measure: change of the air's energy (with vapour) less (net at the top - net at the surface), + = made (`crates/toyclim-headless/src/main.rs`, `write_health`).

**Answer: the smoothing of temperature on sigma levels** (`primitive/mod.rs`, hyperdiffusion of `next.tmp`; pressure form in `tdiff.rs`). It keeps the global mean of T on every level. Energy is the mean of p_s times T. Where p_s and the smoothed part of T go together, energy appears or is lost, and nothing gives it back: the energy fixer returns only the wind's part.
Tool `tools/made_energy_restart.py` undoes and repeats the last smoothing step from a saved restart; the wind's part is computed beside it (the fixer reckons with p_0 instead of p_s).

| W m-2 | states | made by smoothing T | by the wind's part | sum | recorded | rest |
|---|---|---|---|---|---|---|
| **known answer: Earth T42 gate B, sigma form** | 1 | -0.295 | 0.000 | **-0.294** | **-0.300** | -0.006 |
| **known answer: gate A, pressure form** | 1 | +0.011 | -0.003 | **+0.008** | **-0.022** | -0.030 |
| tilted 0° | 3 | +0.131 | +0.004 | +0.135 +/- 0.014 | +0.128 | -0.007 |
| tilted 23.5° | 6 | +0.097 | +0.003 | +0.100 +/- 0.007 | +0.117 | +0.017 |
| tilted 54° | 3 | +0.033 | +0.010 | +0.042 +/- 0.007 | +0.051 | +0.009 |
| KS15 1 bar T21, 2.4 h / 12 h | 5 / 5 | +0.150 / +0.081 | 0.000 | +0.150 +/- 0.012 / +0.081 +/- 0.002 | +0.174 / +0.055 | +0.024 / -0.026 |
| KS15 3 bar T21, 2.4 h / 12 h | 5 / 5 | +0.188 / +0.173 | -0.001 / +0.001 | +0.187 +/- 0.010 / +0.174 +/- 0.012 | +0.218 / +0.112 | +0.031 / -0.062 |
| KS15 T42 2.4 h, 1 / 3 bar | 6 / 6 | +0.031 / +0.051 | +0.002 | +0.033 / +0.053 | +0.010 / +0.016 | -0.023 / -0.037 |
| KS15 rotation 2, T21 / T42 | 1 / 1 | +0.349 / +0.142 | +0.010 / +0.001 | +0.359 / +0.143 | +0.326 / +0.127 | -0.033 / -0.016 |
| KS15 rotation 4, T21 / T42 | 1 / 1 | +0.365 / +0.366 | +0.039 / +0.021 | +0.403 / +0.387 | +0.360 / +0.379 | -0.043 / -0.008 |
| Earth slab T21 | 3 | +0.140 | -0.005 | +0.135 +/- 0.008 | +0.109 | -0.026 |
| Ben 1, dry, T21 (accepted run) | 1 | +0.003 | +0.007 | +0.010 | -0.046 | -0.056 |
| generated worlds tropoplate T21 | 4 | +0.250 | +0.009 | +0.259 +/- 0.019 | +0.135 | -0.124 |
| Earth slab T42 (P6a, c3) | 1 | +0.101 | +0.004 | +0.105 | +0.016 | -0.089 |

- **How sure:** errors are of the mean over the states. States are samples (one per restart), records are means over the run; so single states are weak. The two known answers differ in one setting only, and the tool gives both. A check: the heat returned from the wind comes out within a few per cent of the recorded one where several states exist.
- **Where it does not fit well:** worlds with land and seasons, last two rows. Their restarts all lie on the same day of the year, so the season alone can do it; not shown.
- **Why the saved heat budget shows nothing** (KS15: `hyperdiffusion` +0.001 W m-2 from time means): on a planet without mountains it is made by the weather, by highs and lows that go with cold and warm air, and a product of time means cannot hold that.
- **Does it scale?** With the smoothing time: less at 12 h (KS15 T21, half at 1 bar, hardly at 3 bar). With the grid: less at T42 at rotation 1 and 2, **not at rotation 4.** Measured on the records: T21 2.4 h to 12 h 0.174 to 0.056 and 0.216 to 0.111. **Preliminary:** the T42 12 h pair is unfinished; its 3 bar half prints 0.046, 0.048 and 0.047 without sign (days 3300, 3600, 3900; 0.016 at 2.4 h); nothing read of 1 bar.
- **Does Earth have it?** Recorded: T21 +0.05 to +0.11, T42 -0.010 to -0.025, T42 with the old sigma form -0.300.

**High land (question 327): an estimate only, the runs were not kept. CORRECTED on 2026-12-27 after the code review, before any test run.** Tool `tools/made_energy_static.py` lays the zonal-mean temperature of a saved T21 state over the height map of 18 December (seed 1, median land 1121 m; not the map of the recorded years, 1376 m in the last). It has no weather and no contrast of land and sea.
The first version forgot that the model smooths its heights (`surface/geography.rs`, factor 0.1 at the truncation). It gave +0.25 to +1.00 W m-2 and the sentence "the same process can make the recorded amount". **Both are withdrawn.**

| | heights as they are | heights x 0.15 | recorded |
|---|---|---|---|
| pressure form (used) | **+0.02 to +0.16** | 0.00 | 0.83 / 1.34 / 0.555; x 0.15: 0.110 |
| sigma form | -1.01 to -1.16 | -0.03 | |

So the mountains at rest explain only a small part of the recorded amount; weather over the mountains is not in the estimate. **Whether the smoothing is the cause over high land is open;** the test runs decide. Tried on known cases: gates +0.011 (pressure) and -0.306 (sigma); the smoke run's own p_s +0.150 against +0.155 from the height map.

**Excluded or small:**
- *Smoothed wind returned wrongly:* +0.04 at most, mostly below 0.01 (table).
- *Vapour and its fixers:* the water of the air closes to about 1e-5 mm/day, 0.0003 W m-2.
- *Virtual temperature:* the core uses dry T everywhere, so there is no mismatch.
- *Surface, snow and ice:* close to 0.000. *Column physics:* closes in the single-column tests; phase heat in the air is part of them. Their action in 3-D with a moving p_s is not tested.
**Left, for the rest of -0.06 to +0.03 (land worlds to -0.12):** time filter (its loss of wind energy is not returned), mass fixer (its energy is not booked), the core's own conversion of heat to wind on the truncated grid, tendencies applied with p_s of another moment. Not separable from saved output. For high land also: pressure force over slopes.

**Smallest set of test runs (NOT run; for the advisor).** T21, generated world seed 1, release program unchanged, 4 threads, 2 s per day (730 s per 365 days). "Tool" = sum by `made_energy_restart.py`.

| # | run | cost | if smoothing of T | if pressure force or conversion over slopes | if mass fixer / time step |
|---|---|---|---|---|---|
| 1 | full heights, 90 days, then 9 pieces of 10 days with a restart each | 6 min | record +0.3 to +1.3, tool within 0.05 to 0.1 of it | record large, tool small | record large, tool small |
| 2 | the same with heights x 0.15 | 6 min | both below about 0.15 | record small, tool small | unchanged from 1 |
| 3 | full, `temperature = "sigma"`, 30 days from day 90 of 1 | 1 min | record changes sign, far below -0.3, tool follows | record hardly moves | record hardly moves |
| 4 | full, `mass_fixer = false`, 30 days from day 90 | 1 min | record as 1 | record as 1 | record less tool goes to 0: mass fixer |
| 5 | full, step 10 instead of 20 min, 90 + 30 days | 8 min | record as 1 | record as 1 | record less tool halves: time filter or time levels |

Runs 1 to 3 (13 min) decide the main question, 4 and 5 (9 min) only the rest. 3 and 4 need a restart with one changed setting: a labelled copy, as in `tools/polar_air_runs.sh copies`. The height map must be made again by the generator or taken from the copy of 18 December (sha256 c7f2ae97...). **What could be done about it** (returning the made energy like the wind's part, or smoothing p_s T) changes the core and is the owner's; nothing is proposed here.

**Moist Held-Suarez:** yes, its prescribed heating is outside the sum: the relaxation scheme never reports a flux (`physics/idealized/held_suarez.rs`, `_sfc` unused), and `cum_toa_net` and `cum_sfc_net` are exactly 0 in the run; so -48 and -44 W m-2 are the forcing itself, not a leak.

### H2. The five test runs: limits, written before any of them starts (2026-12-27; coordinator's limits, runs approved by the advisor at 21:27)
**Height map:** the copy of 18 December (sha256 c7f2ae97..., median land 1121 m), not the map of the recorded years. The recorded 0.555 cannot be checked with it.
**Program:** `out/physfix/bin/toyclim_main_abfcd17` (sha256 432b7c7c...), the unchanged program of the tilted planets; no build. Cases `cases/bench/made_energy/TEST_ONLY_*.toml`, runner `tools/made_energy_runs.sh`, output `out/made_energy/`. One thread, one after the other.

**"The smoothing makes it over high land"** if all three hold:
1. run 1: the tool's mean over the 9 states lies within 0.10 W m-2 or two errors of the recorded mean;
2. run 2: the record stays below 0.15 W m-2;
3. run 3 moves the record by more than -0.3 W m-2, and the tool follows within 20 %.

If one fails: **"part of it"**, with the numbers. **"Not it"** if the tool explains less than a third in run 1.

*How these are read (mine, also before the runs):* record = mean of the closures of the 10-day pieces; tool = mean of the sums at the end of the same pieces; error = standard error of the mean of the 9 differences (tool less record). Run 2: size of the mean. Run 3: its 3 pieces less the same 3 pieces of run 1 (days 90 to 120); "follows" = tool's change / record's change between 0.8 and 1.2.
If limit 1 holds only by the two errors and not by 0.10, that is said. Runs 4 and 5 have no limit; their numbers are given for the rest (record less tool).
**Already seen when this was written:** smoke tests of 1 day (run 1 +0.197, run 2 -0.073 W m-2 on the first day from the cold start; no part of the reading).
**Code review of the two tools (medium, 7 findings, all repaired, before the runs).** One changed numbers: the missing smoothing of the heights, above. The large table of section H was run again: **no number changed.** The others: `energy_fixer = false` was counted as heat returned; pressure axis fixed at 1 bar; runs without budget columns or with one row stopped the tool; two "recorded" columns could cover different periods; height maps coarser than the grid are refused.
**Reading tool, written before the start:** `tools/made_energy_read.py` holds the limits above; tried on made-up numbers for each of the three words.

### H3. Result of the five test runs (2026-12-27, 21:32 to 22:43; read once with `tools/made_energy_read.py`)
**The height map is the copy of 18 December, and the recorded 0.555 cannot be checked with it.** To make the recorded map again (not done): program of commit b635a90 (branch `p10-water`, PR #80; the map was drawn before the review commit 58fcc1c), `toyclim world generate --seed 1`, level 5, 1000 Myr; the check is land 0.273 and median land 1376 m. It needs a build. That this commit made the recorded year is read from the dates of the commits, not proven.

**By the limits: "the smoothing makes it over high land".** All three hold.

| W m-2 | record, mean | tool, mean | limit | holds |
|---|---|---|---|---|
| 1. full heights, 9 pieces, days 90 to 180 | +0.299 (0.271 to 0.335) | +0.326 (0.247 to 0.384) | tool less record within 0.10 or two errors: +0.026 +/- 0.016 | yes, by the 0.10 |
| 2. heights x 0.15, 9 pieces | +0.087 (0.071 to 0.105) | +0.100 | record below 0.15 | yes |
| 3. sigma form, 3 pieces, less run 1 on the same days | -1.003 (to -0.709) | -1.037 | more than -0.3; ratio 0.8 to 1.2: 1.03 | yes |

Runs 4 and 5, no limit; days 90 to 120, record less tool: run 1 -0.027, no mass fixer -0.052 (record +0.292), step 10 min -0.035 (record +0.329).
- **The rest is neither the mass fixer nor the time step,** as far as 3 pieces can show: it does not go to 0 without the fixer and does not halve with half the step. At -0.03 it is about as large as its own scatter.
- **What this does not show:** this world made +0.30 W m-2, below the model's limit of 0.5. The recorded 0.555 to 1.34, with higher land, were not reached. The process is shown here; that it was also the whole of those is likely, not measured.
- **The two badly fitting land cases** (tropoplate T21, Earth slab T42): 90 days cannot show whether the single day of the year was the reason, because their restarts lie at the turn of the year and these pieces at days 100 to 180. What is shown: on a land world with states spread over 90 days the tool fits (+0.026), without the +0.09 to +0.12 it was too high there.
- All 30 pieces ended with return code 0, checksums equal, one thread, 71 minutes. Highest Courant number 0.335 in the recorded pieces.

## I. What published models do about it (reading only, 2026-12-27; no design, nothing proposed)
Question: smoothing of pressure-weighted temperature, a correction back to pressure surfaces, or a fixer that closes the whole energy budget? Documentation only, no source code opened. Page = printed page (pdf page). "Not mentioned" means: not found in the document, which does not prove the model lacks it.

| Model (coordinate, core) | Temperature smoothed on | Wind energy smoothed away | Fixer for the whole energy | Source, page read |
|---|---|---|---|---|
| CAM 3.0, spectral Eulerian | model levels, del-4, with a *partial* correction to pressure surfaces: leading term, with the local dT/dp and del-4 of ln p_s; made "to offset partially a spurious diffusion of T over mountains" | returned as heat **where it was lost** (from the local wind tendency) | **yes, every step:** one number added to T everywhere; the target is the energy before plus the net flux at top and surface | Collins et al. 2004, NCAR/TN-464+STR, p. 25 (37), 26 (38), 39 (51), 46 (58) |
| IFS (Cy49r1; same in Cy25r1) | model levels; the smoothed quantity is T - T_c, T_c from ln p_s and a reference gradient that depends on the level only | not mentioned | not mentioned in Part III; mass fixers for surface pressure and tracers | IFS Doc. Cy49r1 Part III, p. 15 and 26 (15, 26); Cy25r1 Part III, p. 26 (28) |
| the same, measured | | | imbalance 2.0 W m-2 at 9 km, below 1 after water is conserved; no energy fixer named | ECMWF Newsletter 172 (web page, no page number; read through a summary tool, not line by line) |
| ECHAM5 | model levels, **no correction mentioned** | not mentioned in the chapter | not mentioned | Roeckner et al. 2003, MPI Report 349, ch. 4, p. 30 (36) |
| PlaSim | sigma levels, spectral (Laursen and Eliasen 1989), no correction mentioned; temperature damped slowly, 15.6 days at T21 | not mentioned | not mentioned | Reference Manual v16, sect. 3.2, p. 20 |
| GFDL spectral core (used by Isca) | horizontal n-th harmonic diffusion; a correction is not mentioned | see right | **optional:** "a globally uniform constant every time step" added to T so that c_p T plus wind energy is kept. It names the diffusion **and the time filter** as the parts that do not keep energy | GFDL spectral core notes, p. 14 (14) |
| SPEEDY v41 | sigma levels, 4th power of the Laplacian, with a term that "simulates diffusion on pressure surfaces" for T **and** humidity | not mentioned on that page | not mentioned on that page | SPEEDY description, Appendix A, p. 1 (1) |
| **ours** | sigma levels, T less a fixed reference profile at sigma p_s | returned as heat, one number for the whole globe | none | `primitive/mod.rs`, `tdiff.rs` |

- **Pressure-weighted temperature (smoothing p_s T): found in none** of the documents read.
- **The correction to pressure surfaces is common** (CAM, IFS, SPEEDY). Ours is of the IFS kind: a fixed profile. CAM's uses the model's own dT/dp. None of the texts says that the correction keeps energy.
- **Closing the whole budget with one number for T** is what CAM does and the GFDL core offers.
- *Not read:* Laursen and Eliasen 1989 and Simmons 1987 (cited by PlaSim and IFS), the ECHAM3 and ECHAM4 reports (not reachable), the code of any model.

## J. Ben 1 with 12 h smoothing, today's longwave (question 328, decided through the advisor on 2026-12-28, 04:25). Written before the start
**Information only,** no benchmark, no proposal, no further value. Reason: the owner will weigh the smoothing against a new longwave for the dry planet.

**First check, no reason against the run:** the case has no smoothing of its own (it runs with the code's default, del^8 and 2.4 h). The THAI protocol prescribes none: Fauchez et al. 2020, sect. 3.3, leaves resolution and time steps to each model, and its text names no smoothing of this kind. The judged program is there (`out/physfix/bin/toyclim_main_9938585`, sha256 7013a2f0...) and takes `[diffusion] tau` from the case; no build.

**The run:** `cases/bench/thai/TEST_ONLY_ben1_tau12_t21.toml` = the judged case with `tau = "12h"`, and `t` added to the output. Same start (300 K everywhere), 1098 days, mean of days 366 to 1098. First the program repeats the judged run's first 61 days, bitwise, else stop. Runner `tools/ben1_tau12_run.sh`, 3 threads, output `out/ben1tau12/`.

**Limits (coordinator, 28 Dec):** the judged mean surface temperature today is 228.3 K, the range 209.5 to 223.5 K.
- **"a share":** it moves toward the range by more than 2 K **and** by more than its significance;
- **"the wrong way":** it moves away by more than its significance;
- **"not shown":** everything else.

*Significance (my reading, before the run):* two errors of the difference of the two means. The error of one mean comes from the 13 global rows of days 366 to 1098, scatter about their line, widened for the memory of neighbouring rows. For the judged run it is 0.16 K.
*Settled* is judged by section B (trend at most 1.0 K, balance 1.0 W m-2 over the last 366 days). If the run is not settled, that is said beside the word; the word does not change.

**Beside it, no limits:** day and night means, coldest cell, made energy with sign (record of the whole run, and the tool of section H on the last state), share of air below 150 K, and the 54-term run (215.2 K). The judged run saved no `t`, so its cold air is known at day 1098 only, from the restart; the same is printed for all three.

**Tried on known answers:** with the 54-term run in the place of the new one the tool gives 215.18 against 228.27 K, not settled (-1.03 K), 1.08 % of the air below 150 K, as recorded; made energy -0.024 and -0.046 as recorded. The restart of day 1098 gives the saved air temperature of that day within 0.01 K (1.024 % below 150 K); the judged run has none (coldest layer 165.3 K).

**Code review before the start (medium), two findings, both repaired:** the tool read the restart's coefficients wrongly (it gave the judged run 0.004 % of cold air; it has none); and a mean that falls through the range and out below it would have been called "a share" without a remark: the word stays as fixed by the coordinator, the tool now adds the remark. The first commit (57a70d8) holds the wrong reading of the restart; no number of it was used.

### J2. Result (read once, 2026-12-28, after the end at 05:10; rc 0, checksums unchanged, first 61 days bitwise as judged)
**By the limits fixed before the start: "not shown".** The mean surface temperature is 228.13 K against 228.27 K, a change of -0.14 K; significance 0.48 K (two errors), needed more than 2 K. The planet stays 4.6 K above the range (209.5 to 223.5 K).

| | mean T_s, days 366 to 1098 [K] | day / night [K] | coldest cell [K] | last 366 days: trend [K], OLR - ASR [W m-2] | made energy, whole run [W m-2] | air below 150 K, day 1098 |
|---|---|---|---|---|---|---|
| 12 h | **228.13** | 262.28 / 193.99 | 177.24 | -0.37, +0.34: settled | -0.066 (a loss) | none (coldest layer 165.7 K) |
| judged, 2.4 h | 228.27 | 262.36 / 194.19 | 176.32 | -0.41, -0.20: settled | -0.046 (a loss) | none (165.3 K) |
| 54-term longwave, 2.4 h | 215.18 | 261.14 / 169.23 | 156.28 | -1.03, +0.29: not settled | -0.024 (a loss) | 1.02 % (137.1 K) |

*Fixed before the start:* the word, its limits, the significance, the settled rule, the columns. In all 19 snapshots of the 12 h run no air is below 150 K. The smoothing itself makes +0.005 W m-2 in the last state (+0.010 as judged), so the loss has another cause, not known. The reading is in `out/ben1tau12/read.txt`.

*Added after the numbers:* a cooling by smoothing of more than about 0.6 K is not compatible with this pair (change plus two errors); 4.8 K are missing. The 13 single moments give +0.17 K instead of -0.14 K; both are inside the significance of 0.48 K, so the sign is not known. (Found by the coordinator. The bound of 0.6 K is rechecked: from the 13 moments it would be 0.3 K, so 0.6 K is the more careful of the two and stays.) Largest Courant number 0.507 (0.511 as judged).

**For the owner's choice:** on this planet, going from 2.4 to 12 h smoothing does not reduce the miss, while the 54-term longwave moves the mean by -13 K into the range, so smoothing is no substitute for a new longwave here. **It does not say** that the 54-term form is right or ready (its run was not settled at the judged length and stays "undecided"), nor what other smoothing times, a finer grid or both changes together would do, nor anything about the other planets.

## K. The made energy: costs and choices for the owner (question 327; reading only, 2026-12-28; no design, no code, nothing proposed)
**How large it is.** Limit 0.5 W m-2. Recorded: Earth T42 -0.01 to -0.03 (T21 +0.05 to +0.11), tilted planets +0.05 to +0.13, item 9 up to +0.22, one world with high land +0.30, 4 times Earth's rotation 0.38. Older height maps gave up to 1.34, not repeated since. *Estimated:* with the model's own sensitivity (about 0.75 W m-2 per K, from 4.9 K for doubled CO2) 0.1 W m-2 moves the mean temperature by about 0.1 K, 0.3 by about 0.4 K. That is small beside the misses of the failed tests (4.8 K in Ben 1, 9 K in item 1). The test for a settled planet already takes the recorded residual off, so it is not spoiled.

| | 1. Fixer for the whole budget, every step (CAM 3; option in the GFDL core) | 2. A better correction to pressure surfaces (CAM: the local dT/dp; ours uses a fixed profile) | 3. Leave it and declare it |
|---|---|---|---|
| What changes | one number is added to the temperature everywhere, each step; the sum closes for every planet | the smoothing itself, most over mountains and strong pressure systems; patterns can change, not only the mean | nothing; the number and its sign stand beside each result, above 0.5 is a fault |
| Results of all planets | all change in the last digits at once; the means by about 0.1 to 0.4 K (estimated) | all change; size unknown | the same, bit for bit |
| Earth's reference and gates again? | **yes** if it is the default (one model for all): gate, slab pair, coupled chain. Earth T42 should hardly move (0.02 W m-2) | **yes**, and with more doubt: the smoothing shapes Earth's weather | no |
| Work, by an agent as in this project (estimated) | code and tests 2 to 4 hours, then reading the runs | 3 to 8 hours, with a real chance of a second round | under 1 hour |
| Machine (from measured run times) | Earth gate 4.7 h on 6 threads; slab pair 5.6 h; coupled chain 30 h on 8 threads (three pieces, 11.1, 10.2 and 8.4 h); all judged exoplanet runs about 190 h of single runs on 2 to 4 threads, so about 3 days with three side by side | the same | none |
| Speed of the model | under 1 % slower (estimated: one more sum over the globe per step) | a few % (guessed) | none |
| What stays unsolved | **the cause.** The heat is still made in some places and is then taken away everywhere alike; a fixer also hides any new leak unless it reports what it corrects. Heating that is prescribed (Held-Suarez) must be counted in, or it would be "repaired" away | whether it cures planets without mountains (+0.10 to +0.19 there) is not known; no text says that this correction keeps energy; the sum would still not be exactly zero | planets with high land and fast rotation stay nearest the limit |

- **1 and 2 do not exclude each other:** CAM 3 has both.
- **Weaker smoothing is not a repair.** 12 h lowers the made energy at T21 (0.17 to 0.06 and 0.22 to 0.11), but at T42 and on Earth it ends in a small loss of about -0.05 W m-2: cause unknown, inside the limit, not searched this week. A fixer would hide this loss, not explain it.
- **Not every run need be repeated.** A smaller order is Earth's gate and the tests near a limit; which ones is the owner's choice. If other repairs come (longwave, mixing, smoothing), one set of new Earth runs can serve them together, but then their effects cannot be told apart.
- **Smoothing of p_s T** (keeps the sum by itself) is not in the table: no published model read here does it.

**In plain words.** Our air makes a little heat from nothing, or loses a little: on Earth almost none, on some planets a tenth to a third of a watt per square metre. We can close the books by force each step (cheap to build, but Earth must be run again), smooth more carefully (dearer, result uncertain), or leave it and always say how large it is (free). None of the three would make a failed test pass by itself: the effect is far too small.

## L. 23.5° settled at year 80: reading of `_c6` and `_c7` (written 2026-12-28, before any map or term of the two pieces was opened by me)
**Already seen, from the coordinator:** `_c6` not equilibrated (+0.0627 K/yr, +0.459 W m-2); `_c7` equilibrated (+0.0144, +0.159; T_s 293.2 K); net at the top 0.350 and 0.054, stores 0.459 and 0.159, made 0.109 and 0.105 W m-2; ice cover poleward of 60° 0.00 in both halves in `_c7`.
**History, for the record:** the run was extended by the owner's order of 27 Dec ("up to 40 more model years"; it stops at the unchanged settling limit or at the stated years, whichever comes first), after the first results had been seen. Pieces were tested in turn; `_c7` is the seventh tested, so a chance pass is possible (section C). Pass limits unchanged.

1. *Budget and drift:* `tools/item7_drift.py budget`, `trend`, `bands`, `ahead`, rows of section F, for `_c1` to `_c7`. Rule F's words are printed for years 11 to 80; F's result for years 11 to 60 stays as it is.
2. *The expectation* ("When there is none left this feedback ends, and the gap could then close", progress entry of 27 Dec):
   - **"borne out"** if the ice is gone (cover below 0.001 of the globe in `_c7`) **and** the yearly net at the top with the ice-cap heat falls from `_c6` to `_c7` by more than two errors of the difference of the two means;
   - **"not borne out"** if the ice is gone and the net does not fall by that much; **"not tested"** if ice is left.
   - Even "borne out" shows an order in time, no cause. A cause would need a run with the ice held; none is planned. A sign for or against it: absorbed sunlight under clear sky must stop rising.
3. *Robust?* For `_c7`: trend with its simulated chance; first five years against the last five. **"Robust"** if the chance is above 5 %, the halves differ by less than two errors **and** the trend plus two errors stays below 0.02 K/yr; **"settled by the rule, further drift not excluded"** if only the last fails; else **"still drifting within the limit"**.
4. *Warming by the made energy (estimate):* C of `_c7` divided by the fall of the net per kelvin. Slope from `ahead` on `_c7` if below zero by two errors; otherwise 0.75 W m-2 per K (the model's slab, 4.9 K for doubled CO2), marked as borrowed.
5. *Item 7:* `tools/obliquity_item7.py` with 23.5° `_c7`, 54° `_c2`, 60° and 90° `_c1` and 0° `_c2` (unsettled). Judged rule of 2026-12-21: MET only if all five cases are settled, all sign tests pass and the crossing lies within 48 to 60°. The crossing is fixed by 23.5° and 54° alone. The status stays the coordinator's; 0° `_c3` is not read.
6. *Figure:* annual T_s, and ice cover (yearly snapshot at the year's end, and ten-year means; the yearly mean was not saved).

### L2. Result (read once, 2026-12-28)
**1. Heat budget, W m-2** (exact, last row to last row; terms as in section F)

| years | 11-20 | 21-30 | 31-40 | 41-50 | 51-60 | 61-70 | 71-80 | all |
|---|---|---|---|---|---|---|---|---|
| N, net at the top | 0.305 | 0.351 | 0.295 | 0.260 | 0.398 | 0.349 | **0.052** | 0.287 |
| I, ice above the cap | 0.072 | 0.024 | 0.007 | 0.001 | 0 | 0 | 0 | 0.015 |
| C, made in the air | 0.120 | 0.118 | 0.116 | 0.115 | 0.110 | 0.109 | **0.106** | 0.113 |
| S, all stores | 0.497 | 0.493 | 0.418 | 0.376 | 0.508 | 0.458 | **0.158** | 0.415 |
| of it mixed layer / melted ice | .424 / .041 | .395 / .047 | .395 / .036 | .320 / .036 | .437 / .027 | .413 / .007 | .170 / 0 | .365 / .028 |
| T_s, mean [K] | 288.77 | 289.69 | 290.39 | 291.04 | 291.93 | 292.73 | 293.14 | |
| trend [K/yr] | +0.111 | +0.087 | +0.081 | +0.075 | +0.094 | +0.063 | **+0.014** | +0.074 |
| ice cover, share of globe | 0.093 | 0.074 | 0.058 | 0.044 | 0.022 | 0.0045 | **0** | |

The surface closes to 0.000 in every piece. **Rule F over years 11 to 80: no sign of a leak** (C 27 % of S), and "cannot be told from the saved output": net at the top against T_s -0.040 +/- 0.031 W m-2 per K. One line through all years mixes the time with ice and the time without.
*Caution:* in `_c7` alone C is **67 %** of S. Rule F takes all pieces together, so it is not broken; but most of what still goes into the ocean is now energy the model makes, not sunlight.

**2. The expectation: "borne out", by a small margin.** The ice is gone; the net falls from 0.458 +/- 0.079 to 0.158 +/- 0.114, by 0.300 (two errors: 0.277).
- *Shown:* first the ice goes (year-end snapshots 0.000 from year 67 on), then the warming flattens (from about year 73). The gap is smaller.
- *Only consistent with it:* that the ice had kept the gap open. For it speaks: sunlight kept under clear sky rose by 1.3 to 2.0 W m-2 per piece up to `_c6`, then by 0.4, while the clear-sky longwave loss went on rising (0.9). A cause would need a run with the ice held.

**3. Robust? "Settled by the rule, further drift not excluded".** Trend +0.0144 +/- 0.0054 K/yr, chance 16 %; plus two errors +0.025. First five years 293.11, last five 293.18 K: +0.06 K, two errors 0.09. The mixed layer still gains 0.17 W m-2 (+0.026 K/yr from end to end). It passed on the seventh test of one series.

**4. Made energy in the final state (estimate):** 0.106 / 0.75 = **about 0.14 K** too warm. The 0.75 W m-2 per K is borrowed from the model's Earth-like slab; the piece gives no slope of its own (+0.5 +/- 3.9). *Not covered:* over years 11 to 80 the made energy was 27 % of all heat stored. Whether the ice would have gone without it, and when, is not known; if not, its effect on this planet would be much larger than 0.14 K.

**5. Item 7** (54° `_c2`, 60° and 90° `_c1`: settled; 0° `_c2`: not settled)

| tilt | 0° | 23.5° | 54° | 60° | 90° |
|---|---|---|---|---|---|
| pole less equator [K] | -60.97 | **-25.20** (before -34.1; years 11-20 -43.4) | +16.22 | +21.38 | +32.09 |
| sign asked | < 0, yes, unsettled | < 0, yes | - | > 0, yes | > 0, yes |

- **Sign change at 42.1°** (45.7°, then 44.2° before): outside 54 +/- 6°, and now between two settled cases. It moved **away** from the range. My expectation in section C ("stays near 46°") was wrong.
- By the judged rule MET is not possible whatever 0° gives, because 0° does not enter the crossing. **The status stays NOT MET; the ruling is the coordinator's.**
- *Waiting for 0° `_c3` (not read):* whether 0° is settled, its row in the table, its trend and its budget. Not the crossing.

**6. Figure** `docs/figures/P7/item7_23p5_years_10_80.png` (opened): T_s climbs from 288.2 to 293.0 K nearly evenly over years 11 to 73, with a short flat stretch near years 29 to 32 and 41 to 44, then stays at 293.1 to 293.2 K. Ice cover falls from 0.106 to zero; it grows back for a few years once (0.052 to 0.068, years 31 to 34).

**Beside every use of this result:** the run was extended after the first results were seen, by the owner's order, with the stopping rule written before the start (at most 40 more years, stop at the unchanged settling limit). It stopped after 20.
*Method:* new tool `tools/item7_end.py`, written after the rows above were committed (785af00) and after the tables of `item7_drift.py` had been read; no code review. Section J2's correction is in the same commit.

## M. 0° up to year 50: reading of `_c3` and `_c4` (written 2026-12-28, before any map, budget term or other column of the two pieces was opened)
**Already seen:** all lines of `out/bench/item7_c2/equilibrium.txt` for `_c2`, `_c3`, `_c4`: annual T_s of years 21 to 50, trends (+0.0350, +0.0290, +0.0516 K/yr), net at the top (-0.597, -0.449, -0.356), residual (-0.127, -0.126, -0.122), their difference (-0.470, -0.323, -0.233) and the ice-cap flow (+0.429, +0.377, +0.342 W m-2); return codes, and "NOT EQUILIBRATED" for both. So the answer to question 1, and that `_c4` alone meets the balance limit, are known; so is the rough course of T_s. The rules below were chosen with that known.
**History, for the record:** extended by the owner's order of 27 Dec after the first results were seen (up to 20 years for 0°; stop at the unchanged settling limit or at the stated years). The 20 years are used up. Pass limits unchanged; no further run.
**Inputs:** checksums of the case, `equilibrium.py`, `icecap.py` and the program (432b7c7c...) match.

1. *Settled:* the lines of `equilibrium.txt`, per piece, naming the missed limit.
2. *Trend:* `tools/item7_drift.py trend` over years 11 to 50 (`_c1` to `_c4`) and 31 to 50 (`_c3`, `_c4`). Decided by the simulated chance printed there: **"drifts"** if fewer than 5 % of trendless series show as strong a trend; otherwise **"not told apart from wandering"**, with trend plus or minus two errors as the drift that is not excluded. If the two windows differ, both are said. The answer of section G for years 11 to 30 stays.
3. *Budget:* `budget` with `_c1` to `_c4`, `bands` and `ahead`; terms N, I, C, S with sign. **No verdict:** rule F was written for 23.5°.
4. *Balance limit and the ice flow:* exactly, net top less residual = S - I. The change from `_c3` to `_c4` is split into the part of S and the part of I. **"Met only because the ice flow became smaller"** if S of `_c4` with I of `_c3` would miss the limit of 0.3 **and** S of `_c3` with I of `_c4` would meet it; otherwise the two parts are given.
5. *Why the ice flow became smaller:* yearly flow from `cum_ice_cap` (function `exact`), and from the restart at the end of every piece the share of the globe with ice at least 2.99 m thick (cap 3 m) and the mean ice. Flow = share at the cap times the growth there, so: share fell in proportion, "less ice at the cap"; share kept, "slower growth at the cap"; else both, with the numbers. The share is one moment per ten years. What lies behind it (air, clouds, transport) is read from the bands as company, not as a cause.
6. *Item 7:* `tools/obliquity_item7.py` with 0° `_c4`, the rest as in section L. 0° is marked unsettled if it is. The crossing stays 42.1°.

### M2. Result (read once, 2026-12-28; no tool changed after a number was seen)
**1. Not settled, in both pieces.** `_c3` misses **both** limits (trend +0.0290 K/yr, limit 0.02; balance -0.323 W m-2, limit 0.3). `_c4` misses **the trend only** (+0.0516); its balance passes (-0.233). The 20 years are used up: 0° is recorded "not settled after 50 years".

**2. Trend: the two windows differ.**

| years | trend [K/yr] | trendless series as strong | by the rule | two errors |
|---|---|---|---|---|
| 11 to 50 | +0.0124 +/- 0.0052 | 12.6 % | not told apart from wandering | +0.002 to +0.023 |
| 31 to 50 | +0.0337 +/- 0.0063 | 0.7 % | **drifts** (warming) | +0.021 to +0.046 |

T_s by piece: 286.10, 286.05, 286.14, 286.45 K. So no trend for 20 years, then a warming of about 0.3 K, most of it in years 47 and 48. *Limits:* the window 31 to 50 was fixed after the annual means had been seen; it starts just after a low stretch. Neither window shows where it will end.

**3. Budget, W m-2** (+ = into the planet, or made; no verdict, rule F was written for 23.5°)

| years | 11-20 | 21-30 | 31-40 | 41-50 | all |
|---|---|---|---|---|---|
| N, net at the top | -0.799 | -0.598 | -0.449 | -0.356 | -0.550 |
| I, ice above the cap | +0.487 | +0.429 | +0.377 | +0.342 | +0.409 |
| C, made in the air | +0.128 | +0.127 | +0.126 | +0.122 | +0.126 |
| S, all stores | -0.184 | -0.041 | +0.054 | +0.108 | -0.016 |

The surface closes to 0.000. C is steady. In years 41 to 50 it is as large as the whole gain of the stores: N + I alone is -0.014. *Arithmetic, no cause:* without the made energy, and with all else the same, the planet would not be gaining heat. The heat going into the stores rises with T_s (+0.56 +/- 0.28 W m-2 per K; 5 % by chance): nothing seen that would end the warming, so its end cannot be estimated.

**4. Is the balance limit met only because the ice flow became smaller? No, by the rule.** The balance is S - I. From `_c3` to `_c4` it moved by +0.090: **+0.054 because the stores gain more heat, +0.035 because less ice is thrown away.** Either alone would just have met the limit (-0.269; -0.288). So `_c4` passes this test in larger part **because the planet has begun to warm**, which is no sign of rest. Over all four pieces the change is +0.437: +0.292 from the stores, +0.145 from the ice.

**5. Why the ice flow became smaller:** from `_c3` to `_c4`, **"less ice at the cap"**: flow -9 %, share of the globe at 3 m 0.105 to 0.097, -8 %.

| end of year | 10 | 20 | 30 | 40 | 50 |
|---|---|---|---|---|---|
| share at the cap, north / south | .055 / .053 | .062 / .050 | .054 / .059 | .051 / .054 | .045 / .051 |
| mean ice [m] | 0.428 | 0.427 | 0.434 | 0.410 | 0.397 |

Before that the flow fell from 0.487 to 0.377 while the share fell by 6 % only: mostly slower growth at the cap. (Share: one moment per ten years.) Yearly flow: 0.45 to 0.58 up to year 22, then 0.27 to 0.46.
*Company, not a cause:* the ice retreats in the north. Between 30 and 60° N its cover halves (0.102 to 0.053) and the surface warms by 0.75 K, poleward of 60° N by 1.16 K; the south stays (0.111 to 0.113; +0.00 and +0.04 K).

**6. Item 7, 0° from `_c4`:** global 286.44 K, equator 302.99, poles 241.48 (241.74 / 241.21), **pole less equator -61.52 K; sign asked < 0: yes. UNSETTLED.** Other rows as in L2; the crossing stays 42.1°. No status changed.

**Added after the numbers:** a planet without tilt has the same sunlight in both halves, but here the halves grow apart: from years 11 to 20 to years 41 to 50 the belt 30 to 60° N warms by 1.25 K, 30 to 60° S by -0.13 K. Whether this is a swing between the halves or the start of an ice retreat as at 23.5° cannot be told from 50 years.

**Beside every use of this result:** the run was extended after the first results were seen, by the owner's order; the stopping rule was written before the start. Full output `out/item7_o00_c4_read.txt`. The ice table comes from `tools/item7_icecap.py`: as defined in M 5, written before the reading, no code review.

## N. How our judged cases differ from the papers' set-up (reading only, 2026-12-28; no run, no case or criterion changed)
Values: the papers, our case files, `meta.json` of the judged runs, the code of the judged programs. "Not stated" = not found in the paper. "Never tested" = found in no entry; no size is guessed.

### N1. THAI Ben 1 (item 3). F = Fauchez et al. 2020, GMD 13, 707; T = Turbet et al. 2022, arXiv v2. Ours: `ben1_land_t21.toml`, run `thai_ben1_accept`

| what | paper | ours (judged case) | |
|---|---|---|---|
| star | 2600 K, BT-Settl spectrum (F Table 1) | 2600 K blackbody | **differs (1)** |
| planet, orbit | 900 W m-2, 6.1 d, radius 5798 km, 9.12 m s-2 (T Table 1) | the same | same |
| air | 1 bar N2, 400 ppm CO2, dry (F Table 2) | the same | same |
| longwave | correlated-k in all four models (T Table 3); N2-N2 absorption "should be included" (F sect. 3.1), two of four have it (T Table 3) | `semigray`: a window at 8 to 14 um and constant dry absorption outside it; no N2-N2 term of its own | **differs (2, 3)** |
| shortwave | correlated-k (T Table 3) | 12 fitted terms (`star_bands`) | **differs (4)** |
| convection | dry adjustment in LMD-G; elsewhere a shallow or turbulence scheme (T p. 7, 8) | dry adjustment | same as LMD-G |
| clouds | none (dry) | none | same |
| boundary layer | four different schemes (T Table 3) | K-profile (Troen and Mahrt form), Louis 1979 at the ground | **differs (5)** from each |
| roughness | 0.01 m, heat 0.001 m (F Table 2); ROCKE-3D 0.041 m (T Table 3) | 0.01 and 0.001 m | same |
| ground | albedo 0.3, 2e6 J m-3 K-1, inertia 2000, at least 3 m (F sect. 3.2, Table 2) | the same; 5 layers, 3.6 m | same |
| gravity waves, CO2 frost | off (F Table 2) | none | same |
| grid | free (F sect. 3.3); 72 x 46, UM 144 x 90; 38 to 51 levels, top 1 to 13 Pa (T Table 2) | T21, 64 x 32; 26 levels, top layer 0 to 490 Pa | **differs (6)**, allowed |
| smoothing | not prescribed; each model its own; UM none, but damping of vertical wind (T p. 6, 7) | del^8, 2.4 h; damping above 20 hPa, 1 day | **differs (7)**, allowed |
| start | 300 K, at rest (F Table 2, T p. 3) | 300 K | same |
| length, settling | "until top-of-atmosphere radiative balance is reached" (T p. 3); no number given | 1098 days. **SPEC.md 9.5.2 not tested: 3 years, 19 rows** (it asks for 10 annual means). Beside it my weaker check: last 366 days -0.41 K, OLR less ASR -0.20 W m-2, "settled" by my own limits; by 9.5.2's limits not settled (section O) | **differs (8)** |
| judged number | mean of 10 orbits, 61 days, every 6 h (T p. 3; F sect. 4) | mean of days 366 to 1098, every 6 h; range: four models 213 to 220 K, widened by P-2 | **differs (9)** |

**Tested?**
1. Star: offline only, "both are named" (star and formula): 3.9 to 4.2 of 12 W m-2 too much sunlight taken up by the air. Entry "2026-12-23 (2)", worker's.
2. Longwave: R2 "main cause", -15.4 K, entry "2026-12-24 — THAI Ben 1, sensitivity run R2"; 54 terms, 215.2 K, "undecided", entry "2026-12-26 (investigation-dry-planet, 2)".
3. N2-N2: offline only, no word given; +15.5 W m-2 to the ground. Entry "2026-12-23 — THAI Ben 1".
4. Shortwave: offline only, with (1): 8.0 of the 12 W m-2. Same entry as (1).
5. Boundary layer: never tested in this case.
6. Grid and height of the top: never tested in this case.
7. Smoothing: 12 h, "not shown", entry "2026-12-28 (ben1-smoothing-read)". The damping at the top: never tested.
8. The rule: not tested; question 329, the coordinator's. As information, the 54-term run was carried on to day 1830.
9. Mean over 61 days instead of 732: never tested. The 13 rows of the judged mean lie between 227.2 and 229.9 K.

### N2. Tilted planets (item 7). L = Linsenmeier et al. 2015, arXiv v4; F14 = Ferreira et al. 2014, Icarus 243, 236, doi 10.1016/j.icarus.2014.09.015, accepted manuscript (its printed pages); M = PlaSim Reference Manual, version 16, 8 June 2011
L cites the manual of 2011 for details; ours is of that year. Settings read from M are defaults; L does not say that it kept them. "Differs" is against L.

| what | L (PlaSim) | F14 (MITgcm, SPEEDY physics) | ours (`lin15_def_o*_t21`) | |
|---|---|---|---|---|
| tilts run | 0, 60, 90° (Table 1) | 23.5, 54, 90° (p. 9) | 0, 23.5, 54, 60, 90° | **differs (1)** |
| planet, orbit | 6300 km, 7.29e-5 s-1, 9.81, 360 days, circular, 1365 W m-2 (Table 1, p. 10) | radius 6370 km (Fig. 13); 1366 W m-2, circular (p. 8); rest not stated | as L | same |
| daily cycle | zenith angle from latitude and time (p. 5); daily cycle not stated for these runs | none (p. 8) | yes | not stated |
| CO2, ozone | 380 ppm; ozone absorbs in both parts (p. 5), amount not stated | present-day CO2 (p. 8); ozone not stated | 380 ppm; **no ozone** | **differs (2)** |
| longwave | broad-band emissivity, Sasamori 1968: vapour, CO2, ozone (p. 5) | four bands, long and short together (p. 8) | `semigray`: window and rest, fitted to RRTMG | **differs (3)** |
| shortwave | Lacis and Hansen 1974, two ranges (p. 5) | see above | 12 fitted terms (`star_bands`) | **differs (4)** |
| convection | Kuo 1965, 1974 (p. 6) | mass flux (p. 8) | simplified Betts-Miller | **differs (5)** |
| clouds | diagnostic, from humidity and convective rain (p. 6) | diagnostic (p. 8) | diagnostic, same idea, other formulas; tuned on Earth | **differs (6)** |
| surface exchange | bulk, Louis 1979 and 1981 (p. 6); roughness "fixed and uniform" (p. 9), value not stated | not stated | Louis 1979; Charnock over water, 0.001 m on ice; K-profile above | **differs (7)** |
| ocean | 50 m slab, no heat transport, albedo 0.069 (Table 1) | 3000 m, currents (p. 6, 7); at 90° also slabs (p. 20) | 50 m slab, no transport, 0.069 | same as L |
| ice, basics | zero-layer (Semtner), albedo 0.7, no drift (p. 6, Table 1); M p. 41 has 0.5 to 0.7 by temperature | 3 layers, albedo by temperature and snow (p. 9) | zero-layer, 0.7 fixed, no drift | same as L |
| ice cover of a cell | all or nothing, from 0.1 m (M p. 66; 0.1 m also L Table 1) | a fraction (p. 9) | fraction, full at 0.5 m | **differs (8)** |
| ice cap | 3 m (p. 7, Table 2); above it no heat flows through the ice, **nothing is thrown away** (M p. 66) | none, thickness "not artificially limited" (p. 23) | 3 m; the ice goes on growing and **the surplus is thrown away** (0.34 to 0.49 W m-2 at 0°) | **differs (9)** |
| grid | T21, 10 levels (p. 8) | about 3.75°, 5 levels (p. 7, 8) | T21, 26 levels | **differs (10)** |
| smoothing | "del^8" of vorticity, divergence, temperature (p. 5), time not stated; M p. 20, default T21: 15.6 days for temperature, 0.2 and 1.1 days for the winds | not stated | del^8, 2.4 h for all | **differs (11)** |
| length, settling | 50 years per step of sunlight, last 30 averaged (p. 17); no test stated | "to statistical equilibrium" (p. 9), no length | up to 80 years; 9.5.2 tested; 0° not settled | **differs (12)** |
| start | sunlight lowered step by step from about 1 (p. 17); first state not stated | not stated; slabs at 15 °C (p. 20) | mid-latitude wave start, no ice | **differs (13)** |
| judged number | gives no sign change of temperature | gives none either; see below | pole rows less equator rows, last 10 years, straight line between tilts | **differs (14)** |

**Tested?**
1. Not a test: 23.5 and 54° have no value in L.
3. Dry-air fault offline at 54°: "not its cause", entry "2026-12-23 (17)". Another longwave in a run: never.
4. Only an older form of our own against the present one at 90° (the abort went away; question 43). Against L's: never.
6. No run. Read from saved output: at 60° our equator is dark under 0.89 cloud (question 45); at 54° the greenhouse term makes the warm poles (entry "2026-12-22 (4)"). L gives no cloud numbers to compare.
12. Years added twice; the sign change went from 45.7 to 42.1° (section L2).
2, 5, 7, 8, 9, 10, 11, 13, 14: **never tested in this case.** (The smoothing was tested in items 1, 3, 9 and on Earth, not here.)

### N3. Item 7: the three questions
**Which longwave?** Ours: `semigray`. L's: a broad-band emissivity method. Not the same kind.
**Which differences concern ice (question 168 b)?** Row 9, how the cap works, and row 8, how much of a cell is ice. The cap height (3 m) and the albedo (0.7) are the same. In PlaSim, by the manual, no heat leaves through the cap, so the loss that keeps our 0° planet from passing the balance test would not arise there. Whether L used this default is not stated.
**Where do 54 and +/- 6 come from (rule P-3)?** *54° is SPEC.md's number* (P7 item 7: "meridional temperature gradient changes sign near 54°"). *+/- 6° is rule P-2* (one model with other physics). Neither paper gives a tilt at which the **temperature** gradient changes sign:
- **L:** about 55° is where the yearly **sunlight** gradient turns (p. 7). Around 55° the temperature is "most homogeneous" (p. 26). No run between 0 and 60°.
- **F14 ran 54°** and says 54° for the **sunlight** (p. 3). There the temperature gradient is "nearly vanishing, but the tropics are slightly warmer than the poles" (p. 24). No number in K. Read from Fig. 14 (yearly mean, lowest level): pole and equator differ by less than one contour step, 10 K. So in F14 the sign change lies **above** 54° and below 90°. Ours at 54°: poles **16.2 K warmer**.
- F14 contradicts itself on one point: the yearly heat transport at 54° is "poleward" on p. 24 and "equatorward" on p. 30. Its Fig. 14 shows poleward.
- Further values of F14, yearly pole less equator: about 30 K colder at 23.5° (no sea ice there), about 20 K warmer at 90° (p. 10, 25). Ours: -25.2 (ice-free) and +32.1 K.

The criterion is not changed. It is SPEC.md's reading; F14 supports a number near 54° for temperature, L does not test it.

**Sunlight at 42°.** From the orbit alone (circular, 1365 W m-2) at our outermost and equatorial rows:

| tilt | equator | pole | pole less equator, W m-2 |
|---|---|---|---|
| 42.1° (our sign change of temperature) | 380.2 | 291.4 | **-88.8** |
| 53.9° | | | 0 (sign change of sunlight) |
| 54° | 350.6 | 351.3 | +0.7 |

At the five tilts we ran, the saved `rsdt` gives the same numbers within 0.01 W m-2. **So on our planet the poles become warmer than the equator at a tilt where they still get 89 W m-2 less sunlight than the equator over the year**; the two sign changes lie 11.8° apart. A fact, no cause. (42.1° is a straight line between 23.5 and 54°, no run.)

**For the owner, not begun:** a budget by latitude of why. For five tilts it exists for years 11 to 20 (entry "2026-12-22 (4)", `tools/tilt_budget.py`). Repeating it on the new last pieces: about 15 to 30 minutes of an agent's work, no run (estimate).

## O. Which judged P7 runs took the settling test of SPEC.md 9.5.2? (question 329; definition written 2026-12-28 before any number of it was computed)
**Covered:** every P7 run on which a verdict stands in `docs/benchmarks.md` or an entry. "Tested" = `tools/equilibrium.py` with its ten years was run on it, by the record. Runs that only scouted, or broke off, carry no verdict and are listed as such.

**The weaker check** (`tools/weaker_settling.py`, the arithmetic of `equilibrium.py`):
- *Window:* ten Earth years (3652.5 days) at the end, if the saved rows reach that far back. Otherwise from the end of the case's own spin-up (`climatology.start`) to the last row. The brief says "the longest window"; rows from before the end of the spin-up are left out, because they hold the start itself. This is the form accepted for 4 Omega_E (question 166). All these planets have a circular orbit and no tilt, so there are no seasons and the window need not be whole years.
- *Year:* 365.25 days for the trend. The tool takes the planet's own year; for Ben 1 that is 6.1 days and for item 1 fast 1 day, and "K per year" would then mean something else.
- *Trend:* straight line through global T_s. With 12 rows or more per year through annual means, otherwise through the single rows (snapshots), with the standard error of the slope beside it.
- *Top:* net at the top less closure residual, from the summed columns.
- *Word:* "settled by a weaker check" if |trend| < 0.02 K/yr **and** |top less residual| <= 0.3 W m-2; else "not settled by a weaker check". Fewer than 4 rows in the window: "no check". The standard error does not change the word; it is said when it is larger than the limit, because the trend then decides nothing.
- *Already in the record:* with 9.5.2's own limits (item 2 at T42, three runs) the record is quoted and nothing computed. Item 1 and Ben 1 were checked with other, wider limits; they are quoted **and** computed, and the word follows 9.5.2's limits. I know those quoted numbers already (Ben 1 -0.41 K over 366 days; item 1 fast -0.11 K between two 500-day means), so a miss there would not surprise.
- It gives no status and re-judges nothing.

**Hours for a run of 9.5.2's length:** recorded wall time per model day x (spin-up of the case + 3652.5 days), same threads; beside it the missing days only, if the run were continued from its restart. A scaling: assumes equal speed; an estimate.

### O1. Result (computed once, 2026-12-28; the tool was first run on these runs after the definition was committed as 58810ff)
Tried on a known answer: 4 Omega_E at T42 gives -0.018 W m-2 and -0.014 K/yr, as recorded on 2026-12-21.
**No run failed the test of 9.5.2 and stands as passed.** Only item 7 took the test. "K/yr | W m-2" = trend (limit 0.02) and top less residual (limit 0.3).

| item, judged run (folder) | verdict, where | days, rows | 9.5.2 | weaker check, K/yr and W m-2 | `sw_path` against the paper | `phases` against the paper |
|---|---|---|---|---|---|---|
| 1 fast, `ms10_fast_paper_t42` | NOT MET, "2026-12-23 (5)" | 4000, 4001 | not tested | ten Earth years: -0.015 +/- 0.014, +0.014: settled. Record: steady by its own rule (0.3 K between 500-day means) | "vertical": as the paper (O'Gorman and Schneider 2008 eq. 3) | "vapour_liquid": as the paper (M&S p. 2) |
| 1 slow, `ms10_slow_paper_t42` | MET, same | 4000, 4001 | not tested when judged; its rows allow the test, now run as information: +0.0001, +0.000: passed | same numbers | as the paper | as the paper |
| 2 rotation, `ks15_rot1_dt5_p2_t42` | MET, question 169 | 3000, 3001 | not tested | on record, 4 years: -0.017, -0.003: settled | absent, slant: **differs** (K&S eq. 10) | absent, with ice: **differs** (K&S p. 4) |
| 2 rotation, `ks15_rot2_dt5_p2_t42` | MET, same | 3000, 3001 | not tested | on record, 4 years: -0.0055, -0.000: settled | **differs** | **differs** |
| 2 rotation, `ks15_rot4_dt5_p2_t42` | MET, same | 3000, 7 | not tested | on record, 4 snapshots: -0.014, -0.018: settled | **differs** | **differs** |
| 2 reference of g and S0, `ks15_rot1_p2` (`out/q39b/runs`) | MET, same | 3000, 7 | not tested | -0.026 +/- 0.041, -0.001: **not settled** (a) | **differs** | **differs** |
| 2 gravity, `ks15_g16_p2_t21` | MET, same | 3000, 7 | not tested | -0.025 +/- 0.009, -0.004: **not settled** | **differs** | **differs** |
| 2 sunlight, `ks15_s600_p2_t21` | MET, same | 3000, 7 | not tested | -0.019 +/- 0.041, +0.001: settled (a) | **differs** | **differs** |
| 2 sunlight, `ks15_s1000_p2_t21` | MET, same | 3000, 7 | not tested | -0.029 +/- 0.091, +0.002: **not settled** (a) | **differs** | **differs** |
| 3 Ben 1, `thai_ben1_accept` | NOT MET, question 163 | 1098, 19 | not tested | -1.02 +/- 0.19, -0.68: **not settled** (b) | not applicable (own radiation) | dry: not applicable |
| 7, 0 deg, `lin15_def_o00_t21_c4` | item 7 NOT MET, "2026-12-22 (3)"; last pieces read since | 18000, daily from day 3601 | **tested: failed** (balance) | - | not applicable (own radiation) | absent, with ice: not stated in the paper (c) |
| 7, 23.5 deg, `_c7` | same | 28800, same | **tested: passed** | - | same | same |
| 7, 54 deg, `_c2` | same | 10800, same | **tested: passed** | - | same | same |
| 7, 60 and 90 deg, `_c1` | same | 7200, same | **tested: passed** | - | same | same |
| 9, 1 bar, `ks15_p1_p2` | NOT MET, question 160 | 3000, 7 | not tested | +0.004 +/- 0.027, +0.012: settled (a) | **differs** | **differs** |
| 9, 3 bar, `ks15_p3_p2` | NOT MET, same | 3000, 7 | not tested | -0.003 +/- 0.026, -0.008: settled (a) | **differs** | **differs** |

(a) The error of the slope is larger than the limit: four single days say little about 0.02 K/yr. The top-of-atmosphere balance is met with wide margin in every run of items 1, 2 and 9; their ground is 1 m of water, which follows quickly.
(b) **This corrects the impression section B and N1 may leave.** "Settled" there was by my own limits, 1 K and 1 W m-2 over the last 366 days. By 9.5.2's limits Ben 1 misses both, the balance by a factor of 2: from day 366 to 1098 the planet cools by about 2 K. In the last 366 days it is slower (-0.41 K, -0.20 W m-2). The judged mean contains the cooling, so a longer run would give a colder mean if the cooling went on; how much is not measured.
(c) L (2015) does not say it. The PlaSim manual of 2011 (p. 32, 34) lets the latent heat change to that of sublimation with temperature, so it has ice in the air as ours.

**Never judged, so not in the list:** Hab 1 (scouting only), items 4, 5, 6 and 8 (no acceptance run). Broken off, "outside the tested range": 0.3 bar, g = 4, S0 = 2000. Replaced: the T21 runs of item 1 of 2026-12-18 (`ms10_*_z0`, `ms10_*_lwms`: 4 or 5 rows, not tested) and the T21 rotation points (1/8, 1/4, 1/2, 2, 4 Omega_E; 7 rows, not tested), which the T42 runs took over.

**`sw_path` and `phases` in items 2 and 9.** The programs of these runs (3b4ff54, 5ab9daf) do not know the two keys; slant path and freezing were the only way. K&S eq. 10 lets sunlight fall off as exp(-tau_s sigma^2), straight down; ours divides the depth by 0.5 with this form of sunlight. By arithmetic the air takes up 14.8 % of the sunlight on its way down, against 7.7 % in the paper. K&S p. 4: "Only the vapor-liquid phase change is considered".
**Other printed values the item 2 and 9 cases contradict, met on the way:** virtual temperature in the pressure force (eqs. 3 and 5; ours has none, P11); smoothing 12 h at the smallest scale (p. 4; ours 2.4 h). The g and S0 points ran at T21; the paper "mostly" uses T42 (p. 3). No full comparison was made.

### O2. What a run of 9.5.2's length would cost (estimate: recorded wall time per model day, scaled; same threads)
"New" = spin-up of the case + 3652.5 days. "Continued" = from the saved restart: runs with 7 or 19 rows need ten new years with daily rows; the two with daily rows need 2152.5 days.

| run | recorded | threads | new, h | continued, h |
|---|---|---|---|---|
| item 1, both | 14.6 and 16.9 h, 4000 days | 4, 2 | 0: ten years are saved | 0 |
| 2, Omega_E, T42 | 71 593 s, 3000 days | 4 | 34 | 14 |
| 2, 2 Omega_E, T42 | 65 300 s | 4 | 31 | 13 |
| 2, 4 Omega_E, T42 | 85 522 s | 4 | 41 | 29 |
| 2, reference, T21 | 8 299 s | not found | 4.0 | 2.8 |
| 2, g = 16, T21 | 47 264 s | 1 | 23 | 16 |
| 2, S0 600 and 1000, T21, each | 7 681 s | 2 | 3.7 | 2.6 |
| 3, Ben 1 | 3 829 s, 1098 days | 2 | 3.9 | 3.5 |
| 9, 1 bar | 16 048 s | 1 | 7.7 | 5.4 |
| 9, 3 bar | 35 755 s | 1 | 17 | 12 |

Together about 169 h new or 101 h continued, one after another. A continued run keeps the differing sunlight and freezing of items 2 and 9; a corrected case would have to start new.
**One gap in the rule:** the test tool counts the planet's own year. For Ben 1 that is 6.1 days, so ten "years" would be 61 days and 0.02 K per 6.1 days a very loose limit; for item 1 fast it refuses. Earth years are used here. What 9.5.2 means on such planets is not written down.

## P. Item 7: the yearly heat budget by latitude, and what differs from Ferreira et al. (written 2026-12-28, committed before anything new was read)
**This departs from the plan of the week** ("no search for a cause this week"). Decided through the advisor, 28 December 10:30, passed on by the coordinator. Reason: the runs ended early and the reading costs no machine time. It is a reading: no run of the model, no build, no verdict, criterion, case, default or tuning touched. A cause is not expected from it; the words are "consistent with", "speaks against", "cannot be told".

**Already known when this was written (so not a blind reading):** the whole budget of years 11 to 20 (entry "2026-12-22 (4)", when 0, 23.5 and 54 deg were unsettled): at 54 deg insolation +0, albedo -5, transport -12, humidity +11, clouds in the longwave +27 W m-2 between poles and equator; against Linsenmeier (L) the equator 14 to 16 K colder, the poles within 5 K. Also poles less equator -25.2 (23.5 deg) and +16.2 K (54 deg) of the last pieces, and Ferreira's (F14) sentences of section N. **Not known:** any band, month, cloud or transport value of 23.5 deg `_c7` and 54 deg `_c2`; January values of any run beside F14.

**Runs:** 23.5 deg `_c7` (years 71-80), 54 deg `_c2` (21-30), 60 and 90 deg `_c1` (11-20); all settled by 9.5.2 and without ice. 0 deg is left out (not settled).

**Terms and how each is computed** (`tools/tilt_budget.py`, definitions in its head; bands 0-10, 10-30, 30-60, 60-80, 80-90 deg, both hemispheres together):
- *Saved directly:* sunlight in and absorbed, longwave out, T_s, vapour, cloud cover, ice cover.
- *Implied transport:* absorbed less emitted less storage (two saved states) less residual, summed from the south pole. The ocean of our model carries nothing, so all of it is the air's.
- *Energy residual, with the made energy in it:* known only for the globe. The tool takes it away evenly. It is printed beside the transport; its largest possible false transport is |residual| x area of the planet, and a transport smaller than that is not read.
- *Clouds' effect:* an estimate. Clear-sky fluxes were not saved by latitude; the tool computes them from saved columns with the radiation code of the runs' own program (no model step). Error on record: monthly global rms up to 1 W m-2, poles within 5 to 7 W m-2.
- *The turn, 42.1 deg:* **not run.** Straight lines between 23.5 and 54 deg for every term, always marked "interpolated".
- *Spread:* 54 deg `_c1` against `_c2` shows how much a ten-year mean moves (it also holds the drift).

**Questions, and what each answer would point to**
1. *Budget by latitude* at 23.5, 54, 60, 90 deg, and interpolated at the turn. No limit; numbers.
2. *Pole too warm or equator too cold?* Ours less paper at the equator (dE) and the poles (dP), each with the reading error u of the figure.
   - "Equator too cold" if dE < -u and |dE| > 2 |dP|; "pole too warm" if dP > u and |dP| > 2 |dE|; "both" if both exceed u in these directions and neither is twice the other; else "cannot be told".
   - F14 at 54 deg: Fig. 14, potential temperature near the ground, lines every 10 K: u = 5 K. L at 60 and 90 deg: Fig. 3, u = 2 K. L ran no 54 deg.
   - Sunlight (1366 against 1365), CO2 ("present-day" against 380 ppm) and other physics move the whole planet. So the difference pole less equator can be compared, the single temperatures only with that reserve. If a global mean can be had, the same rule is applied to temperatures less the global mean.
   - Season: F14 shows January. Ours: mean of the local months centred 15 days before and after, weighted to a day 25 days after the solstice (2/3 of month 4 and 1/3 of month 5 on the summer side, months 10 and 11 on the winter side). L: yearly range at the poles.
3. *Set-up against F14:* one row per part (ocean currents, ocean depth and storage, sea ice, ice cap, atmosphere). For each: acts on the yearly mean or the season, by physics and with the paper's own statement. No size is guessed.
4. *Transport, absorbed sunlight or longwave?* From the account of pole less equator at 54 deg: a term is "consistent with" warm poles if it favours them and is at least half of the sum of all terms, and stays so in `_c1` and `_c2`. A term that works against warm poles "speaks against" itself. The season is named separately, because the yearly sums cannot see it.
   - *Compared with F14:* only what F14 prints (transport, temperature). If both planets carry little heat and ours carries it away from the poles, then too little transport away from the poles cannot be what makes our poles warmer, and the difference must sit in local gain or loss (sunlight absorbed, longwave sent out). Which of the two: "cannot be told", F14 prints neither for 54 deg.
   - Clouds and humidity answer to temperature. A large term holds the pattern up; it does not say what began it.
5. *At most two one-change runs,* existing keys only, with hours from the recorded wall times (3.7 to 4.9 h per ten years on 4 threads at 54 deg) and what each result would mean. Named for the owner; nothing starts.

**Stop** if a needed field was not saved (name it, go on), or if a tool must change after a number is seen.
**Tools, changed before the reading:** `tilt_budget.py` found the start state only for `_c1`; now for every `_cN` (radiation on 1 thread). Test: the table of 22 December must come back byte for byte. New `tools/tilt_compare.py` reads only the table; test on the old table with the known +16.2 K (bands).

### P1. Budget by latitude (read once; table of every row, band and month: `docs/figures/P7/q168_heat_budget_settled.csv`)
W m-2, both hemispheres together. "Brought in" = by the air, after storage and residual. No ice in any of the four planets.

| tilt, band | T_s [K] | sunlight in | absorbed | longwave out | brought in | cloud cover | vapour [kg m-2] |
|---|---|---|---|---|---|---|---|
| **23.5°** 0-10 | 302.5 | 414.5 | 292.5 | 256.6 | -35.8 | 0.67 | 46.3 |
| 10-30 | 299.0 | 394.4 | 305.5 | 262.9 | -42.7 | 0.52 | 31.3 |
| 30-60 | 288.8 | 314.9 | 191.1 | 213.0 | +22.1 | 0.74 | 21.2 |
| 60-80 | 281.0 | 205.1 | 132.4 | 204.7 | +72.1 | 0.64 | 12.2 |
| 80-90 | 278.2 | 177.4 | 112.1 | 200.4 | +88.5 | 0.61 | 10.2 |
| **54°** 0-10 | 288.1 | 350.0 | 233.8 | 226.2 | -7.7 | 0.85 | 15.1 |
| 10-30 | 289.0 | 343.0 | 218.1 | 223.4 | +5.2 | 0.82 | 17.5 |
| 30-60 | 295.7 | 334.4 | 207.8 | 211.6 | +4.2 | 0.79 | 31.5 |
| 60-80 | 302.5 | 345.7 | 220.5 | 208.2 | -11.3 | 0.78 | 49.5 |
| 80-90 | 304.4 | 350.6 | 230.7 | 209.7 | -20.1 | 0.77 | 53.0 |
| **60°** 0-10 / 80-90 | 285.6 / 306.8 | 334.6 / 374.9 | 216.2 / 251.2 | 217.7 / 218.4 | +1.4 / -32.6 | 0.85 / 0.78 | 12.8 / 72.1 |
| **90°** 0-10 / 80-90 | 280.1 / 311.7 | 281.3 / 432.1 | 187.1 / 293.6 | 204.4 / 228.3 | +17.4 / -65.8 | 0.83 / 0.79 | 8.1 / 125.0 |
| **42.1°, interpolated, not run** 0-10 / 80-90 | 293.7 / 294.2 | 375.1 / 283.0 | 256.7 / 184.4 | 238.1 / 206.1 | -18.7 / +22.3 | 0.78 / 0.71 | 27.3 / 36.3 |

- *Transport:* 23.5° up to 4.9 PW toward the poles, at 33°. 54°: +0.34 PW toward the poles at 10°, but 0.41 PW **away** from them at 45 and 60°.
- *Residual, with the made energy:* -0.105 (23.5°), -0.050 (54°), -0.044, -0.012 W m-2. Largest false transport 0.05 and 0.02 PW at 23.5 and 54°: far below the transports read.
- *Ten years against the ten before, 54°:* every band within 0.4 K and 1.3 W m-2.
- *At the turn (interpolated):* poles less equator absorb -72 and are given +41 by the air; they send out 32 less at the same temperature. That is what lets them be as warm.

### P2. Is the pole too warm or the equator too cold?
F14, Fig. 14: potential temperature carried on to 950 hPa by eye, ± 5 K; this is air. Ours: ground, and (added afterwards, not in the plan) air at 2 m.

| | paper, equator / pole | ours | dE / dP | word by the rule | less the global mean, dE / dP | word |
|---|---|---|---|---|---|---|
| 54°, F14 | 302 / 296.5 | 288.5 / 304.7 (air 287.5 / 303.6) | -13.5 / +8 | **both** | -7 / +15 | pole too warm, just (2.1 times) |
| 60°, L Fig. 3, ± 2 K | 300.5 / 308.7 | 285.7 / 307.1 | -15 / -2 | **equator too cold** | -5 / +8 | both |
| 90°, L Fig. 3 | 296 / 316.5 | 280.0 / 312.1 | -16 / -4 | **equator too cold** | -4 / +8 | both |

- **In all three the equator is 13 to 16 K colder than in the paper.** Our planets are colder as a whole: 293.3 K against about 300 (F14), 292.8 and 291.2 against about 302.5 and 303 (L; means weighted from my readings). The sunlight constant differs by at most 1 W m-2; F14's CO2 is only called "present-day". So the colder globe must come from other parts of the set-up or the physics. If the whole planet is brought to the same mean, the misfit is shared by both ends.
- **The contrast is what can be compared.** Poles less equator, 54°: ours +16, F14 about -5 (their text: tropics slightly warmer). 60°: +21 against +8. 90°: +32 against +21.
- **Season at 54°, "January" (Fig. 14), air:** summer pole 310 against 312 K, the same. **Winter pole 300 against 291 K** (between their lines 290 and 300), equator 287 against 303 K. So the poles are too warm **in the dark half**, not in summer. The coldest and warmest month at our poles are 297 and 312 K.
- L, yearly range at the poles: 60° 300 to 318 K, ours 299 to 316; 90° 306 to 328, ours 303 to 322.

### P3. Set-up against Ferreira et al. (further column of N2)

| part | F14 | what stands for it in ours | acts on |
|---|---|---|---|
| ocean currents | full ocean, moved by the wind (p. 6, 7) | nothing: no ocean heat flux at all | **mostly the season** at 54°: in January up to 7 PW across the tropics, in the yearly mean at most 0.3 PW and near zero beyond 50° (Fig. 14; p. 30 "only a small residual") |
| ocean depth and storage | 3000 m; summer warms the upper 200 m (p. 11), winter mixing brings the heat up again (p. 18, 19) | 50 m slab, the same everywhere and always; no heat exchange with below | **season** directly; the yearly mean through ice, cloud, vapour and longwave, which do not answer evenly to warm and cold |
| both together, F14's own test at 90° | coupled ocean | 50 m slab: their polar cap (55 to 90°) is warmer in every month, 5 K in January, 12 in July; **yearly mean 29 against 20 °C** (Fig. 11, read ± 1 °C) | **both, shown by the paper**, but at 90°, not at 54° |
| sea ice | 3 layers, snow, thickness free | zero-layer; **none forms** at 23.5 to 90° | no part here |
| ice cap 3 m | none | present | no part here: no ice (it matters at 0° only) |
| air | 5 levels, own rain, cloud and radiation scheme, no daily cycle | 26 levels, own schemes | both; F14 prints no cloud, longwave or reflected sunlight for 54° |

F14 p. 21 explains the warmer slab winters: "probably because a slab ocean is more efficient at storing heat in the summer because it has no compensating OHT toward the Equator". They conclude all the same that the slab runs "closely reproduce" the surface climate, for habitability.

### P4. Transport, absorbed sunlight or longwave?
Poles less equator at 54°, W m-2, + favours warm poles; years 11-20 in brackets. Clouds and humidity are estimates.

| sunlight, clear sky | clouds, sunlight | transport | humidity | clouds, longwave | sum |
|---|---|---|---|---|---|
| +1.5 (+1.4) | -4.7 (-5.6) | -13.4 (-12.2) | +11.7 (+11.3) | **+28.2 (+26.5)** | +23.3 (+21.5) |

- **Longwave: consistent with** the warm poles. Clouds pass the rule clearly, humidity exactly at its edge. Polar cloud holds back 83 to 95 W m-2 in the five dark months, 13 in the sunny ones; cover 0.88 to 0.95 against 0.39 to 0.56.
- **Absorbed sunlight, yearly:** speaks against. **Transport, yearly:** speaks against; it cools the poles.
- **The season is not excluded, and the yearly sums cannot see it.** The dark-month cloud and the too warm winter pole fall in the same half-year, over a slab that gives back 146 to 211 W m-2 from summer.
- *From 23.5 to 54°* the sum changes from -47 to +23: sunlight +220, transport -138, clouds in sunlight -43, clouds in longwave +26, humidity +5.
- **Compared with F14:** there the yearly transport is poleward up to 0.48 PW at 15 to 20° and about zero at 60° (read). Ours is much like it at 10° (+0.34) but carries 0.41 PW, 12 W m-2, out of the caps beyond 60°. So a missing yearly transport **cannot by itself** be what makes our poles warmer; the difference must sit in the local gain or loss. Sunlight or longwave: **cannot be told**, F14 prints neither at 54°.
- **Compared with L,** who has the same slab without currents: the contrast is still 11 to 13 K smaller there. So the ocean alone does not explain our misfit with **both** papers; at least that part lies in the physics of the air (or in L's shorter list of settings, section N2).

**Summary, as strong as the numbers:** two differences are seen. (1) Against F14 a too warm winter pole, consistent with the slab ocean without currents. (2) Against both papers a cold equator under 0.85 cloud cover, consistent with our cloud, vapour and longwave physics. Neither is shown to be the cause.

### P5. At most two runs that would separate them (named for the owner; nothing started, no case written)
Both at 54°, one change each, hours from 3.7 to 4.9 h per ten years on 4 threads.
1. **Ocean:** `[surface.ocean] model = "wind_driven"` (currents and a second layer below the 50 m; in the model since P6, never run on this planet). New start, 30 years: about 11 to 15 h, plus the ocean's own cost, not measured; a short test first. *Contrast falls by more than 6 K, by a colder winter pole:* the ocean carries that part, and the F14 number is no fair target for a slab. *Hardly any change:* the ocean is out, the air's physics remains.
2. **Cloud:** `[clouds] low_cloud = "rh"` in place of the present low-cloud rule. From the saved state, 20 to 30 years: about 7 to 15 h. *Contrast moves by more than 6 K:* it hangs on the cloud rule. *No change:* this rule is out, but not cloud as such. The clean test of question 235, the same cloud for the longwave at every latitude, needs a key that does not exist.
The limit of 6 K is P-2's for temperature. Run 1 first: it is backed by a printed test of the paper itself.

**Limits of this reading.** `tilt_compare.py` and the change to `tilt_budget.py` had no code review. F14's near-surface values are carried on by eye. Clear-sky fluxes, surface fluxes and humidity by month and latitude were not saved, so the cloud share is an estimate and there is no surface budget. The turn is interpolated.

## Q. Item 7 at 54 degrees: does today's longwave hold back heat over the poles, as on Ben 1? (written 2026-12-28, committed before any 54 degree column was computed with these tools)
Offline and information only. Like section P it departs from "no search for a cause this week" (suggested by the advisor, ordered by the coordinator, 28 December). No climate run, no status, no verdict on item 7. **An offline error is not a changed climate.**

**Already known, so not a blind test:** the entry "2026-12-23 (2)", part C, compared today's form on the two states then saved (day 3600 and 7200, not settled) with a weaker line-by-line code: outgoing -9.1 / -8.6 (north / south pole) and -3.0 (equator), so poles less equator **-5.9** W m-2 (-3.7 against RRTMG alone), called "undecided" by the limits of that day. The limit of 5 proposed now lies close to that number. It is kept as proposed.
New here: the settled state, a better reference (self-broadened lines, water up to 3000 cm-1, tables from 0.5 hPa; `lbl_ref.py`), and the 54-term form.

**Questions**
1. Clear-sky error (form less reference) of today's form, outgoing and down at the ground, over the poles (80 to 90°, both) and the equator (0 to 10°), and poles less equator.
2. Its size and sign against the 16.5 W m-2 by which our poles lose less than the equator in the yearly mean (all sky).
3. The same for the 54-term form.
4. Are the columns inside the ranges: form 150 to 320 K, 0.3 to 3 bar, up to 3200 ppm, q up to 0.1; reference tables 130 to 350 K, 0.5 hPa to 13 bar.

**Columns**
- *Saved, they decide:* real columns by level exist only in the restarts. Used: the states at the start and end of the settled window (`_c1` day 7200, `_c2` day 10800), all rows poleward of 80° and within 10°, every 8th longitude, staggered: 128 columns. Both states fall on the northern spring equinox: the north pole is at the end of its winter, the south pole at the end of its summer. **No column of midwinter or midsummer was saved.**
- *Estimated, beside them:* the monthly columns of `tilt_budget.py` (12 months, the same 8 rows, 96 columns): yearly mean temperature by level plus the month's change at 2 m and 850 hPa, humidity scaled to the month's vapour. They are no real columns. They give an estimate for summer (local months 4, 5), winter (10, 11) and the year.
- A yearly mean of columns is used nowhere as a column.

**Reference:** line by line with one temperature per layer, as the model's solver has it and as on Ben 1; the case's 380 ppm, no ozone, methane or nitrous oxide on either side. Its error in moist air at 1 bar by the repair plan: 1 W m-2 outgoing, 1.5 down; for a difference of two regions 1.4 and 2.1. Beside it: the same with temperature sloping inside the layers, and RRTMG.

**Words, for the outgoing longwave of today's form, D = error at the poles less error at the equator** (negative = the poles lose too little, which would favour warm poles):

| D on the saved columns | word |
|---|---|
| -5 W m-2 or lower | "a share supported" |
| between -2 and +2 | "door shut for the clear-sky longwave" |
| +5 or higher | "the wrong way" |
| else | "small, undecided" |

*Two additions, with reason:* (a) the saved columns are two equinoxes and the 16.5 is a yearly mean, so the word needs the estimated year in the same row of the table; otherwise "small, undecided", with both numbers. (b) If D lies within 1.4 of a limit, "close to the limit" is said with the word. The 54-term form gets numbers, no word.

**Limits known now:** clear sky only; our planet has 0.77 to 0.85 cloud cover, and thick cloud hides an error of the air below it. So D is not a part of the 16.5; the ratio only shows the size.
**Tool:** `tools/tilt_lw.py`, no code review. Tried on one Ben 1 cell before the freeze: reference 68.86 (recorded 68.87) and down 35.87 (36.00); errors of today's form +22.76 / +35.12 and of the 54 terms +0.12 / -0.07, the same as the recorded tool gives.

### Q1. Result (computed once, 2026-12-28; plan frozen in 54b04c1; output `out/tilt_lw/report.txt`)
**Word: "small, undecided", close to the limit.** Poles less equator, today's form is off by **-4.3** W m-2 on the saved columns and **-4.8** in the estimated year (limit -5, error of the reference 1.4). The sign is the one that favours warm poles.

Clear sky, form less line by line, W m-2:

| columns | n | T_s [K] | vapour [kg m-2] | line by line | **outgoing:** today | 54 terms | RRTMG | **down at the ground:** today | 54 terms |
|---|---|---|---|---|---|---|---|---|---|
| north pole, end of winter | 32 | 297.5 | 19 | 271.5 | -12.4 | +3.8 | -2.1 | +6.0 | -2.4 |
| south pole, end of summer | 32 | 309.5 | 108 | 289.7 | -8.2 | +2.4 | -4.1 | +5.4 | +4.2 |
| **poles, saved** | 64 | 303.5 | 64 | 280.6 | **-10.3** | +3.1 | -3.1 | +5.7 | +0.9 |
| **equator, saved** | 64 | 288.2 | 17 | 263.4 | **-6.0** | +3.6 | -1.7 | +2.6 | -2.1 |
| **poles less equator, saved** | | | | +17.2 | **-4.3** | **-0.6** | -1.4 | +3.1 | +3.1 |
| *estimate:* poles, summer | 8 | 310.2 | 81 | 282.7 | -11.5 | +2.5 | -3.7 | +7.9 | +4.1 |
| *estimate:* poles, winter | 8 | 301.7 | 30 | 275.4 | -11.7 | +3.6 | -2.6 | +7.2 | -1.2 |
| *estimate:* **poles less equator, year** | | | | +14.3 | **-4.8** | **-0.4** | -1.5 | +4.5 | +3.5 |

1. **Today's form lets too little out everywhere here, and more so over the poles.** The two states give -4.6 and -3.9. Against the reference with sloping layers the contrast is -3.5 (year -3.8), against RRTMG -2.9 (-3.3): always the same sign and the same row of the table.
2. **Against the 16.5 W m-2:** 26 % of it in size (29 % in the estimated year), sign as asked. It is **not a part of it**: the 16.5 is with clouds. In clear sky our poles send out *more* than the equator (+13 by today's form, +17 line by line). Under 0.8 cloud cover the clear-sky error can show only in part; how much was not computed.
3. **54 terms:** -0.6 and -0.4 poles less equator, within the reference's error of zero. They let out 3 to 4 too much at both places.
4. **Ranges:** pressure (959 to 1064 hPa), CO2 (380 ppm), vapour share (at most 0.037) and the warm end (313 K) are inside. Outside the form's 150 K: one layer at 7 to 8 hPa, down to 148.6 K, in 14 of the 128 columns, all at the south pole; the form holds it at 150 K. The reference tables reach 130 K. RRTMG extrapolates in part (at least 66 % of the air's mass is inside its tables).

**Is it the fault of Ben 1? No.** There today's form sends 34 W m-2 too much to the ground in air without vapour. Here the ground gets 3 to 7 too much, and all columns are moist (9 kg m-2 or more). This is the smaller error in moist air known from Earth.
**Added afterwards, no part of the word:** today's form was fitted to a reference with methane and nitrous oxide, which this planet does not have. By RRTMG these gases hold back 3.8 (poles) and 4.3 (equator). So they explain about 4 of the 10 and 6 W m-2, and nothing of the contrast (+0.4, the other way).
**Against 23 December:** -5.9 then, with the weaker reference and unsettled states; -4.3 now.

**Limits.** Two equinoxes, no saved midwinter or midsummer. Clear sky only. The reference and RRTMG differ by 1.4 between poles and equator, as much as the assumed error. `tilt_lw.py` had no code review. Nothing here says what the planet would do with another longwave; that would need a run, which is the owner's.

## R. Item 7 at 54 degrees with `low_cloud = "rh"`: do the clouds carry a share of our warm poles? (questions 360 to 362; written 2026-12-28, committed before the first step of the run)
Ordered by the owner on 28 December as information only, with limits written beforehand. One run of a planet with one key changed. **No status, no verdict on item 7, no proposal for a default; nothing is tuned on a planet.** It is run 2 of section P5, now with a smaller limit (below).

**What the key does** (read in the code of the runs' own program, abfcd17; no code change). Below σ 0.8 today's rule `"slingo_lts"` lets cloud from relative humidity form only in rising air, allows none in the lowest layer, and adds a deck where the air is stable. `"rh"` drops all three: cloud wherever the air is moist enough. Above σ 0.8 nothing changes, and the water, thickness and dry-air rules stay.
**So the run does not take low cloud away.** The stable deck covers only 0.007 of this planet (saved daily rows of `_c2`), so there is almost nothing to lose; what changes is mainly that low cloud is also allowed in sinking air and at the ground. The clouds over our poles sit mostly higher, at σ 0.2 to 0.7 (seen in the two saved states). A null result therefore says nothing about those.

**Known when this was written:** all of sections P and Q, and for the control: contrast (item 7's: two outermost rows less the two at the equator) +16.15 K in `_c1` and +16.22 K in `_c2`; poles less equator in the longwave sent out -16.4 and -16.5 W m-2 (bands 80 to 90° and 0 to 10°). Of the run itself: nothing.

**Runs** (program abfcd17, T21, 50 m slab, 4 threads, `tools/tilt_low_cloud.sh`)
- *Run:* `lin15_rhlow_o54_t21.toml`, from a labelled copy of the settled state (`_c2`, day 10800), in pieces of 10 years. **At least two pieces, at most four.** It ends after the first piece from the second on that passes SPEC.md 9.5.2 (`tools/equilibrium.py`); two at least, because the test sees only the mean temperature and the ground needs about 5 years to answer. The last piece is read.
- *Control:* `lin15_def_o54_t21_more.toml`, years 21 to 30 once more with more output (clouds by level, clear-sky fluxes, fields every 30 h). It must repeat `_c2` byte for byte, else stop. It runs last. Tried over 5 days: state and daily rows equal with and without the extra output.
- *Time:* 2.4 h per piece from 5 days on the free machine, 4.1 h from the old runs beside others. Five pieces: 12 to 21 h. A piece starts only if it and the control still fit in 24 h, counted while the computer is awake; each has a limit of 8 h and may not use the 4.1 h kept for the control. An interrupted piece is run again from its start, its time counts.
- *Stop at once:* program ends with an error; Courant number above 0.8 (control 0.60); energy closure beyond 0.3 W m-2 (control 0.05); checksum of program, case or start state differs; less than 10 GB free.

**Reading** (`tools/tilt_low_cloud.py`, once). Means from the saved maps; spread from the ten yearly means of the last piece, taken as five blocks of two years, se = standard deviation / √5, for a difference the two se added in squares. *Significant* = more than 2.8 se.

*360, what changes:* contrast; poles less equator in longwave; cloud cover by band, and low, middle, high and by level; absorbed sunlight; mean T_s. Numbers with se, no limit.

*361, a share?* Δ = contrast of the run less that of the control.

| Δ | word |
|---|---|
| not significant | "not shown" (not the same as "no share") |
| significant, -4.05 K or lower (a quarter of 16.2) | "a share" |
| significant, +4.05 K or higher | "the wrong way" |
| significant, between | "less than a quarter", with the sign |
| no piece passes 9.5.2 | "not settled": numbers, no word |

- The quarter is the coordinator's example and is taken; P5 had named 6 K. Whether |Δ| passes 6 K is said beside it.
- *If the mean T_s moves by 2 K or more,* the word carries "on a planet x K colder (warmer)", and the share is not called the clouds' alone: we have no run with the same clouds and another mean temperature, so that part cannot be separated.
- *If ice forms* (yearly cover above 0.01 in any row) the word is "cannot be told, ice", because white ice moves the contrast by itself. Yearly means of every year read; the same for year 1 in question 362.
- "A share" would mean: the contrast hangs on this low-cloud rule. It would not mean that the rule is wrong.

*362, from where?* Only if Δ is significant. The push: net sunlight less longwave at the top in **year 1 of the run**, before the ground has fully answered, less the control's ten-year mean; D_p at 80 to 90°, D_e at 0 to 10°, D_g for the globe. u = 2.8 √1.1 times the year-to-year standard deviation of poles less equator in the control, and at least 2 W m-2.

| | word |
|---|---|
| \|D_p - D_e\| below u | "no uneven push: the changed mean temperature, or the answer of the air" |
| D_p - D_e and Δ of opposite sign | "cannot be told" |
| \|D_p - D_g\| at least twice \|D_e - D_g\| | "from the poles" |
| the reverse | "from the equator" |
| neither | "from both" |

Beside it, no word: the push split into clear sky, clouds in sunlight and clouds in longwave, and the change of low, middle and high cover in the same year. Year 1 holds part of the answer already, so the push is an estimate.
Also printed for the settled piece: the account poles less equator (clear sunlight, clear longwave, clouds in both, transport). With clear-sky fluxes now saved, the +28 W m-2 of section P4 is measured for the first time; a difference to the estimate is reported.

**Expected (guess):** more low cloud, most of it in sinking air; planet 1 to 6 K colder; contrast changed by less than 4 K, sign unknown. Most likely word: "less than a quarter".

### R1. Result (read once, 2026-12-29; limits of a1d13e5 unchanged; tool as reviewed in the commit after it; output `out/tilt_low/reading.txt`)
**Return codes:** 0 for both pieces and the control. **Health:** Courant number 0.434 and 0.449, control 0.604 (limit 0.8); energy closure 0.039, 0.038, control 0.050 W m-2 (limit 0.3); no step above the program's own limits; mean T_s inside its tested range (285 to 302 K). In the control the *vertical* Courant number once reached 0.86 (7 steps above the program's warning, none above its limit); the run stays at 0.52. The control repeats `_c2` byte for byte (daily rows and 303 arrays).
**Settling (SPEC.md 9.5.2 as amended on 28 December):** years 31 to 40 (`_c1`) **not settled**, -0.271 K/yr and -2.755 W m-2. Years 41 to 50 (`_c2`) **settled**: -0.0036 K/yr (95 % ± 0.011, printed only), -0.016 W m-2; no ice, none removed at the cap. One repetition was used, as the amended rule allows. **Everything below is read on `_c2` alone;** only the push of question 362 uses year 1 of `_c1`, as planned.

| row | limit | control | run | change ± se |
|---|---|---|---|---|
| **361 contrast, item 7's rows [K]** | falls by 4.05 = "a share" | +16.22 | **+14.09** | **-2.13 ± 0.24** |
| mean T_s [K] | 2 K is named with the word | 293.32 | 289.65 | -3.68 ± 0.04 |
| largest yearly ice cover of a row | 0.01 | 0 | 0 | |
| **362 push, poles less equator, year 1 [W m-2]** | u = 9.77 | | | **-12.8** (poles -19.7, equator -6.9, globe -11.6) |
| longwave out, poles less equator | none | -16.5 | -26.8 | -10.2 ± 0.6 |
| absorbed sunlight, globe | none | 217.4 | 203.8 | -13.6 ± 0.3 |
| absorbed sunlight, poles less equator | none | -3.2 | -27.9 | -24.8 ± 1.1 |
| cloud cover / low cloud, globe | none | 0.809 / 0.662 | 0.891 / 0.740 | +0.082 / +0.078 (± 0.002 / 0.003) |

**Words. 361: "less than a quarter (falls), on a planet 3.7 K colder".** All changes with a se are significant (2.8 se). 6 K is not passed. **362: "from both"**, poles and equator (their distances from the globe are 8.1 and 4.7, a ratio of 1.7; 2 was asked for one side).

*Bands (control → run)*

| band | T_s [K] | absorbed sunlight | longwave out | cover | low | middle | high |
|---|---|---|---|---|---|---|---|
| 0-10° | 288.1 → 285.0 | 233.8 → 228.4 | 226.2 → 218.4 | 0.85 → 0.91 | 0.60 → 0.74 | 0.15 → 0.13 | 0.63 → 0.66 |
| 10-30° | 289.0 → 286.4 | 218.1 → 214.4 | 223.4 → 217.5 | 0.82 → 0.84 | 0.70 → 0.76 | 0.18 → 0.20 | 0.43 → 0.39 |
| 30-60° | 295.7 → 291.5 | 207.8 → 188.1 | 211.6 → 192.1 | 0.79 → 0.92 | 0.68 → 0.76 | 0.44 → 0.59 | 0.46 → 0.55 |
| 60-80° | 302.5 → 297.4 | 220.5 → 193.3 | 208.2 → 190.3 | 0.78 → 0.91 | 0.64 → 0.64 | 0.51 → 0.63 | 0.58 → 0.65 |
| 80-90° | 304.4 → 299.4 | 230.7 → 200.4 | 209.7 → 191.6 | 0.77 → 0.91 | 0.59 → 0.57 | 0.51 → 0.63 | 0.59 → 0.66 |

*Account poles less equator, W m-2, + favours warm poles*

| | sunlight, clear sky | clouds, sunlight | longwave, clear sky | clouds, longwave | transport |
|---|---|---|---|---|---|
| control | +1.3 | -4.5 | -12.4 | **+28.9** | -12.4 |
| run | +1.1 | -29.0 | -12.2 | +38.9 | +0.8 |
| change | -0.3 | **-24.5** | +0.2 | **+10.0** | **+13.2** |

**What it shows**
1. The contrast answers to this rule, by 2.1 of 16.2 K. The poles cool by 5.0 K, the equator by 3.2 K, the planet by 3.7 K.
2. More cloud over the poles shades them (-24.5) and also keeps their heat in (+10.0). Together the clouds' help for warm poles falls from +24 to +10. **The air makes up for most of it:** it no longer carries heat out of the caps (+13.2).
3. At first the added cloud is low, everywhere (+0.13 to +0.15 in year 1). In the settled state low cover over the poles is as before; it sits lower down, and **the gain there is middle and high cloud** (+0.13 and +0.07), which the key does not touch. That is an answer of the changed planet.
4. The +28 W m-2 of section P4 was an estimate; measured it is +28.9.

**What it does not show**
- *Not* that the clouds as a whole are innocent. The run adds low cloud and takes none away, and the longwave effect of the polar clouds grew.
- *Not* how much of the 2.1 K is the clouds' own: the planet is also 3.7 K colder, and we have no run that separates the two.
- *Not* where the sign change of item 7 would lie with `"rh"`: only 54° was run. As a rough sum only, with 23.5° taken from the present rule, it would move from 42.1 to about 43°.

**Does the low cloud explain the miss of item 7?** Not in the main; at most a small part. With the other rule the poles are still 14 K warmer than the equator at 54°. Ferreira et al. have about -5 K there (read from their figure), so 2 of about 21 K go away. This is information, no verdict; item 7 stays as it was, and it says nothing about which rule is better.

**The guess before the run** (1 to 6 K colder, contrast changed by less than 4 K, "less than a quarter") came out.
**Figure** `docs/figures/P7/q360_low_cloud_rh_o54.png`, opened. a: ground temperature, the same bowl shape with warm poles, 3 to 5 K lower. b: total cover rises to about 0.91 poleward of 35°; low cover rises between 60° S and 60° N and hardly beyond. c: absorbed sunlight falls by 20 to 30 W m-2 poleward of 30°, the longwave by nearly as much; at the equator both fall by only 5 to 8. d: much more cloud at σ 0.87, strongest within 25° of the equator (above +0.4); less at 0.7 to 0.8; more at 0.25 to 0.65 poleward of 30°.

## S. Item 7 at 54 degrees with the wind-driven ocean: does heat carried by the sea change poles less equator? (questions 363, 364; limits written 2026-12-29 before any step of this planet with that ocean)
Agreed by the owner on 29 December as information only, for when the machine is free. **No status, no verdict on item 7, no proposal for a default; nothing is tuned on a planet. Prepared, not started; the start is the coordinator's word.** It is run 1 of section P5.

### S1. What the two studies do about ocean heat
- **Linsenmeier et al. (2015): none.** Slab of 50 m; the model "excludes any sea ice and ocean dynamics" (section 2) and simplifies by "the exclusion of oceanic heat transport". **Against this paper the run does not bring our set-up nearer, it takes it further away.** It tests our model only.
- **Ferreira et al. (2014): a full moving ocean**, 3000 m deep, 15 levels, flat, no land, with parametrised eddies (coefficient 1200 m2 s-1) and vertical diffusivity 3e-5 m2 s-1 (p. 7, 8). Ours is nearer to that in kind, not the same: one moving layer of 400 m, no salt, no eddies, vertical diffusivity 1e-5.
- **What their ocean does at 54°** (appendix, p. 29, 30, Fig. 14): in January the seasonal Hadley cell drives a mirror cell in the sea and both carry heat into the winter half (up to 7 PW by the sea, read in section P3). Over the year this cancels: "the annual mean values are only a small residual" (at most 0.3 PW, read).
- **Their own test, at 90° only:** a slab of 50 m gives warmer winters than the moving ocean and else "closely reproduce[s] the surface climate" (p. 21). They conclude that "a dynamical ocean makes little difference" for habitability (p. 29). So by the paper a large change of the yearly contrast is **not** to be expected.

### S2. Does this ocean run on this planet? (read in the code, abfcd17)
- **Gravity (`physics-review-2026-12.md` no. 8):** the reduced gravity is a fixed 0.03 m s-2 on every planet; the finding holds. **This planet is not touched:** its gravity is 9.81 against Earth's 9.80616 in the program, so scaling would give 0.03001 (+0.04 %). What stays an assumption is the density step (0.3 %) itself, chosen for Earth; here the sea is warm throughout.
- Radius, rotation and the grid go into the layer by the planet's own values. No key is Earth-only. **No new physics and no code change is needed.** It has only ever run on Earth with land; without land there are no gyres, and the yearly mean flow across latitudes is the wind-driven cell alone.
- The equations are linear in the depth of the layer. Without coasts the pressure slope must balance the zonal flow, so the layer could become very thin or thick. The program then limits the outflow and counts the cells (stop rule below).

### S3. Runs
- **Run:** `lin15_wind_o54_t21.toml`: the control's case with `[surface.ocean] model = "wind_driven"`, all its keys at their defaults, and output of the ocean. Program abfcd17, the same as the control's.
- **Control: the existing run, nothing new.** Years 21 to 30 with more output (`out/tilt_low/ctl/lin15_def_o54_t21_c2`, settled, 293.32 K, contrast +16.22 K): same program, grid, planet, air, ice, mixed layer of 50 m. **It is equal in all but the ocean model.**
- **What the one key changes at once** (the model offers no smaller step): (a) currents carry heat; (b) horizontal diffusion 3125 m2 s-1; (c) a second layer of 350 m which the mixed layer reaches when it cools in winter, so more heat is stored. The difference to the control is the sum of all. A run with the same two layers and the flow held still (friction and Ekman drag set very large, diffusion 0; existing keys) would separate (a) and (b) from (c). It costs as much again. **Named, not planned.**
- **Start and spin-up.** On Earth the lower layer needs 22 years per e-fold and about 84 years to settle from its default start (P6). That does not fit in 24 h. So the state starts from the settled control (day 10800) in a labelled copy, and the lower layer gets a state computed beforehand with the model's own ocean code alone, under one year of the control's daily ground temperature and wind stress, repeated until it is steady (as "path B" was used on Earth). **Spin-up in the coupled run: 30 years, fixed now, not read.** Then ten years, read alone if settled by SPEC.md 9.5.2; if not, ten more, once, and never a third.
- **Pieces of one year** (360 days), each in its own folder; after a stop the same command goes on behind the last finished year.
- **Stop at once:** error code; Courant number above 0.8 (control 0.60); energy closure beyond 0.3 W m-2; checksum differs; less than 10 GB free; more than 5 % of the cells with limited outflow in the mean of a year (the layer then leaves the range of its equations); no more than 24 h in all, counted while the computer is awake.

### S4. Words and limits
Means of the ten years read; se from five blocks of two years, for a difference added in squares; *significant* = more than 2.8 se. As in section R.

**363. Does poles less equator change, by how much, which way?** Δ = contrast (item 7's rows) of the run less the control's +16.22 K.

| Δ | word |
|---|---|
| not significant | "not shown" |
| significant, -4.05 K or lower (a quarter) | "a share, toward the papers" |
| significant, +4.05 K or higher | "the wrong way" |
| significant, between | "less than a quarter", falls or grows |
| neither ten years pass 9.5.2 | "not settled": numbers, no word |

- |Δ| beyond 6 K (the limit of P5) is said beside it. If the mean T_s moves by 2 K or more the word carries it; with yearly ice cover above 0.01 in any row it is "cannot be told, ice".
- *Is the sea at rest?* 9.5.2 sees only the globe. If the lower layer still takes up heat at the poles and at the equator (80 to 90° less 0 to 10°) at a rate that differs by more than 1 W m-2, the word carries "deep water still moving".

**364. Is it the season, and does the sea carry heat?**
- *Winter pole,* air at 2 m, outermost rows, 25 days after the solstice (definition of section P): Ferreira et al. have 291 K, ours 300. Change of -2.25 K or lower (a quarter of 9) and significant: "the winter pole gets colder, a share"; +2.25 or higher and significant: "the wrong way"; significant between: "less than a quarter"; else "not shown".
- *Heat carried by the sea,* no word: the year's by latitude from the surface heat flux less the storage of both layers (heat counted from 293 K, about the sea's mean; the same for the lower layer's uptake in 363); "January" from the overturning part alone, flow of the upper 50 m relative to the layer times T_s less T_d, because the heat of a net flow of water depends on the temperature it is counted from; beside Ferreira's 0.3 and 7 PW.
- *Account* poles less equator as in section R, no word.

**What each answer would mean.** "A share": part of our miss against Ferreira et al. comes from comparing a slab with a moving sea; against Linsenmeier et al. it explains nothing, because they have a slab too. "Less than a quarter" or "not shown": the sea is not the cause, the physics of the air remains. In no case does it say which ocean model is right.

**Expected (guess):** the contrast changes by less than 2 K, sign unknown; winter pole within 2 K; the sea carries some PW across the equator in January and little in the yearly mean. Most likely word: "less than a quarter" or "not shown".

### S5. Preparation done, and what was seen in it (2026-12-29; limits of S4 unchanged)
Read before the start, so the run is not quite blind; none of it is a number S4 judges.
- **Stress:** one more year of the control (day 10800 to 11160) was run with the wind stress saved, 2 threads, 30 min.
- **Ocean alone** (`examples/ocean_cycle.rs`, the model's own ocean code, ground temperature held to the control's year, 300 repeats): steady to 0.001 K after 70 years. Lower layer 296.2 / 296.5 K at the poles and 286.3 K at the equator, near the coldest month there. The layer's depth changes by -67 to +24 m; no cell limited. **So the ocean runs on this planet without new physics.**
- **It carries heat from the poles to the equator in the yearly mean:** 0.9 PW at 30° north, 0.4 PW at 64° (estimate, with the temperatures held). Ferreira et al. have at most 0.3 PW, read. This is toward a smaller contrast, and more than I guessed; an estimate by hand gives some 10 W m-2 out of the caps. **New guess: the contrast falls, by 1 to 5 K.** The first guess stays above as written.
- **Definitions made exact while testing:** heat counted from 293 K (code review), "January" from the overturning part (seen in the ocean alone: counted from 293 K, water moving across the equator gave a wrong sign).
- **Start test, 5 days:** return code 0, Courant 0.40, energy closure 0.035 W m-2, no cell limited. Settings differ from the control's only in the ocean.
- **Time:** 22.5 s for 5 days on 2 threads beside other work, the slab 22.4 s: the ocean costs under 1 %. On 4 threads the last three ten-year runs took 3.4 to 3.9 h. **40 years 14 to 16 h, 50 years 17 to 19 h;** alone on the machine less (2.4 h per ten years from 5 days). Disk: 40 MB a year, about 2 GB.
- **Tried on old runs:** the control read against itself gives no change in every row, and a yearly heat transport of the sea of 0.00 PW, as a slab must. Joining and reading of years tried on made-up years; the runner with a stand-in program (stop by signal, by kill, restart, second ten years).

### S6. Result: NOT SETTLED (read once, 2026-12-30; limits of S4 unchanged; output `out/tilt_ocean/reading_y41.txt`, `reading_y31.txt`, `reading_drift.txt`)
**Return codes** 0 for all 50 years; checksums in order. **Health:** Courant number at most 0.63 (limit 0.8, control 0.60), energy closure at most 0.052 W m-2 (0.3), no cell with limited outflow in any year, no ice.
**Settling (SPEC.md 9.5.2):** trend met in both windows, balance missed in both. Years 31 to 40: +0.0096 K/yr, +0.707 W m-2; years 41 to 50: +0.0172 K/yr, +0.466 W m-2 (limits 0.02 and 0.3). The one repetition is used. **By the rule the words of 363 and 364 are "not settled"; the numbers below are information without a word.**

| row | limit | control | years 31-40, change ± se | **years 41-50**, value and change ± se |
|---|---|---|---|---|
| **363 contrast [K]** | -4.05 | +16.22 | -0.55 ± 0.21 | +15.54, **-0.68 ± 0.24** |
| **364 winter pole, air [K]** | -2.25 | 300.2 | -0.48 ± 0.13 | 299.5, **-0.66 ± 0.21** |
| mean T_s [K] | 2 K is named | 293.32 | +0.29 ± 0.04 | 293.68, +0.36 ± 0.05 |
| lower layer, uptake at the poles less at the equator [W m-2] | 1 | | -0.33 | -0.82 |
| longwave out, poles less equator [W m-2] | none | -16.5 | -6.1 ± 0.7 | -22.9, -6.4 ± 0.8 |

*Bands, control → years 41-50, T_s [K]:* 0-10° 288.1 → 289.1; 10-30° 289.0 → 290.0; 30-60° 295.7 → 295.6; 60-80° 302.5 → 302.0; 80-90° 304.4 → 304.2.

**Can the missing settlement turn the answer?** Not likely by far (estimate).

| years | contrast | winter pole | mean T_s | heat into the lower layer [W m-2] |
|---|---|---|---|---|
| 1-10 | +0.50 | -0.62 | 292.91 | +2.28 |
| 11-20 | -0.13 | -0.64 | 293.25 | +1.50 |
| 21-30 | -0.17 | -0.36 | 293.49 | +0.94 |
| 31-40 | -0.55 | -0.48 | 293.61 | +0.60 |
| 41-50 | -0.68 | -0.66 | 293.68 | +0.37 |

- *Distance:* 3.4 K are left to the limit of the contrast, 1.6 K to that of the winter pole. *Drift between the windows:* -0.14 and -0.18 K, both inside their errors. Trend of years 21 to 50: -0.23 ± 0.10 and -0.14 ± 0.15 K per ten years; of years 31 to 50 -0.05 ± 0.16 and -0.11 ± 0.28.
- *The uptake shrinks by a factor of 0.63 per ten years* (22 years per e-fold, as on Earth). If the contrast goes on in step with it, about -0.2 K more is to come from the drift between the windows, and about -0.7 K with the steepest trend the errors allow (two standard errors). So the contrast would end near -0.9, at the outside near -1.4 K. For the winter pole the same sums give about -0.3 and -1.1 K more, so -1 and at the outside -1.8 K. **Neither reaches its limit; the winter pole's margin is the smaller one.**
- *Direction:* the drift goes toward a smaller contrast, because the lower layer still warms under the equator (+0.43) and cools under the poles (-0.39 W m-2).

**Where the leftover heat goes.** Into the lower layer: +0.37 of the +0.41 W m-2 net at the top; the upper 50 m take +0.15 and the air's residual (-0.04) and storage the small rest (maps and restarts do not sample alike, about 0.1). By latitude: 23 % within 10° of the equator, 27 % at 10 to 30°, 50 % at 30 to 60°, about nothing beyond. Only two layers exist, so depth is not resolved further.

**How much heat does the sea move?** The control moves none (0.00 PW, as a slab must).
- *Yearly mean:* from the poles toward the equator in both halves: 0.24 PW at 61°, 0.43 at 44°, **0.75 PW at 22°**; in the last 10° it turns outward (0.26). It takes 7.9 W m-2 from the caps. Ferreira et al. have at most 0.3 PW (read).
- *Of what kind* (years 41 to 50, from yearly and monthly means): at 44° 0.24 of 0.43 PW is horizontal diffusion with the model's fixed 3125 m2 s-1, 0.12 the wind-driven overturning, 0.07 the rest (seasonal net flow and the scheme's own mixing). At 22°: 0.22, 0.28, 0.25. **So in middle latitudes more than half hangs on a chosen constant, not on the wind.**
- *"January", overturning part:* up to 1.0 PW at 19° of the summer half, toward the equator, but **nothing crosses it**. Ferreira et al. have up to 7 PW across the tropics. Our sea lacks their seasonal cell; the cause was not looked for.
- *The air answers:* it brings the caps 3.3 W m-2 more than before (it carries less away), clouds in the longwave another 3.3. That takes back most of the 7.9.

**In plain words: does the wind-driven ocean explain a share of item 7's miss?** No share by our limits, and the run is not settled, so this is no word of the rule. The sea does carry warmth from the warm poles toward the equator. But the air and the clouds give the poles most of it back. The contrast falls by 0.7 of 16.2 K; the poles stay 15.5 K warmer than the equator, where Ferreira et al. have about -5 K.

**What it does not show**
- Where the planet ends: it still takes up heat.
- Which part comes from the currents, from diffusion or from the greater store of heat. The run with the flow held still was not made.
- That a fuller ocean would do no more. Ours has no seasonal cell across the equator, no eddies, no salt.

**The guesses:** the first ("less than 2 K") came out; the second, made from the ocean alone ("falls by 1 to 5 K"), was too large, because it left out the answer of the air.
**Figure** `docs/figures/P7/q363_wind_ocean_o54.png`, opened. a: the ground is 0.6 K warmer at the equator and up to 1.7 K at 14°, up to 0.7 K cooler at 50 to 75°, nearly the same at the poles; the lower layer lies 8 K below the ground at the poles and 1 K at the equator. b: heat of the sea, toward the equator in both halves with peaks at 22°, outward near the equator; "January" only in the summer half. c: by month the pole is hardly changed, slightly cooler in winter; the equator about 1 K warmer all year. d: the caps take in about 5 W m-2 more at the top than before.
**Tool:** `tools/tilt_wind_drift.py` (decades, uptake, parts of the transport) was written after the first reading, for question 2; no code review, no word depends on it.
