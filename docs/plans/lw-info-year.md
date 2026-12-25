# One Earth year with the 54-term longwave, as information only

Ordered 2026-12-25 (decision 1 of 09:08, `docs/progress.md`). **The form is NOT PASSED and stays put aside (`lw-dry-repair.md`, 10.27).** 54 terms were chosen after the result, for a use that gives no verdict; their agreement in the ground flux at 20-40 kg m-2 is partly cancelling errors. No ladder step, nothing is tuned or measured on this year, no row passes or fails. Key off by default. The new unseen columns stay sealed.
**Written before any 3-D number of this form. Reading and prediction FROZEN by the advisor, 2026-12-25 (text of dab3868), with the additions marked "advisor"; no prediction was changed by them.** The year comes last on the machine (after ladder year 9, 3a, 3b), only if the timing gives less than 24 h, and only on the coordinator's word.

## 1. The run
- Case `cases/bench/ladder/gate_sea_lwinfo_t42.toml`: step 1's case (sea on, snow off) with `lw_form = "few_band"`, `ch4_ppm = 1.9`, `n2o_ppm = 0.33`. Same start (gate restart, day 2191.5), length (day 2922), year 7 discarded, year 8 read. Compared with step 1's year 8, `out/ladder/sea/years` (commit 2f0b206c6131).
- **CH4 and N2O are on: confirmed (advisor).** Today's constants already hold both gases (they were fitted to RRTMG with them), so leaving them out would change two things at once. Without them the outgoing longwave would rise by another 2.1 W m-2 (columns below).
- Output added, no physics: `u` in the snapshots, `tauu_sea`, `tauv_sea` (as in every year after step 1).
- **Stop rule (advisor):** if the run becomes unstable it is stopped and reported. No change of time step or damping to carry it through.
- The longwave ozone band is off in both forms, as in step 1.

## 2. Rust against Python (all numbers: `lw-info-rust-check.txt`)
| check | result |
|---|---|
| fluxes, 640 seen columns (104 `fit`, 336 `held`, 160 `earth`, 40 `warm`), 8 gas mixtures | largest difference **0.00025 W m-2** (limit of the plan 0.005); among the mixtures the one of this run, 400 ppm with CH4 1.9 and N2O 0.33 ppm: 0.00025 too, heating 0.0002 K/day |
| optical depth, made-up columns | 8e-10 relative |
| single column, 5 cases, 10 days | energy closes within 7e-9 W m-2, water within 1.4e-17 kg m-2 s-1; today's form the same |
| **key off** | step 1's Earth case, 2 days, main 97523e3 against this branch: 614 files bit for bit, `meta.json` but for the commit; `scripts/regress` against main, six cases at 1 and 8 threads: PASS |
| unit tests C (energy, one temperature, no absorber, thick limit, edges, damaged table) | met, for the 54-term table and for the older kind |
| stated range | warns as before: 0.3-3 bar, 3200 ppm, vapour 0.1 kg/kg, layers 150-320 K |
| **Earth inside the range?** | step 1's snapshots of both years: layers 162.6 to 316.3 K, vapour at most 0.024 kg/kg, ground pressure from 497 hPa: **inside**. With the new form the column estimate for the coldest latitude is 168 K; single days may be some 10 K colder. The run says so in its log if a layer passes 150 K; that is named in the reading |
| SPEC.md 9.4.1 test 4, OLR at 288 K (251.1 +- 8) | 257.2 with CH4 and N2O, 259.6 without (**beyond 8 without them**); today 246.2 |

## 3. How it is read
- Tool `tools/lw_info_sheet.py`, ranges `lw-info-ranges.json`, predictions `lw-info-prediction.json` (from `tools/lw_info_predict.py`), all committed with this text.
- **Change = this year minus step 1's year.** Beside it: the range (largest minus smallest) of the gate's years 2-6, and the difference of two equal years. "Beyond both" only says that the change is larger than the weather of single years. The two equal years are one pair only. Where one of the two is missing the sheet says "one measure only"; a "yes" from the one pair alone is weak, since two years can lie close together by chance (heat into the ground of land: 0.01).
- "Sign as predicted: NO" is named; it is no failure.
- **Source of a row:** rain, evaporation, net at the top and net heat into the ground, each for the globe, are read from every step (`diagnostics.csv`, as in the ladder's sheet); their value from the maps (6-hourly samples) stands beside them and is not the row. Low, middle and high cloud: hourly stream. All others: maps. *(Every-step rows: coordinator's change, 2026-12-25, before any 3-D number.)*
- Land at least 0.99 land, sea at most 0.01 (with sea ice unless "open"), tropics 20S-20N. "Clear-sky longwave by band" is read as bands of latitude; the model saves no longwave by wavenumber.
- **Is one year enough for the high air?** By the column estimate yes: at 50 and 20 hPa 99 % of the change is there after 180 days, all of it after 365. But the circulation answers too, and that is not in the estimate. So the trend is read in any case: this run minus step 1 at the same dates, in ten parts of 73 days; last 146 days against the first 146 of year 8. Not above the range of years = settled; else "still moving", and the row carries that word. *Tried on the snow year against step 1 (no radiation change): "still moving" for 4 of 9 rows, by at most 0.9 K. So the word fires on weather alone; the rule stays as frozen, and a movement below 0.9 K is named as no larger than this false alarm.*
- **Rows without a base value in step 1's year: none** (30 rows have no range of years, because the gate saved no ground fluxes; there only the pair of equal years stands beside the change. The temperatures have a range but no pair.)

- **Dynamics to watch (advisor), second table of section 5:** steps above the Courant limit, largest Courant numbers, strongest winds (whole run, `run_health.json`; strongest wind of the year once a day). In the main table: the **polar night jet**, winter mean of the zonal wind (December-February north, June-August south), strongest between 50 and 10 hPa and 50 to 85 degrees, and the wind at 60 degrees and 10 hPa.
  *Step 1 saved no `u` above 200 hPa by season.* So for both years, and for the range of the gate's years, the wind is made the same way from the temperatures and the wind at 200 hPa (thermal wind). Checked on the ladder's snow year, which has `u`: jet 31.3 against 28.7 and 38.0 against 35.8 m/s, same place; at 60 degrees and 10 hPa 10.1 against 9.3 and 13.7 against 13.3. So up to 3 m/s too strong. The new year's own `u` stands beside it.
  *Known beforehand:* in step 1 the strongest wind of this box lies at its lower, equatorward corner. The model has hardly a polar night jet of its own today.
- **Hypothesis (advisor's wording), not a result: "today's weak longwave cooling hides weak ozone heating".** The row that can contradict it: **T 20 hPa, globe.** At or above **219.9 K** (ERA5 221.1 less the range of single years, 1.2) it is contradicted: the high air is then warm enough with the right cooling. Below that it is only not contradicted; a circulation that differs from the real one could do the same. A cold high air in the year is read as predicted, not as discovered.

## 4. Prediction, from columns only
Method: both forms on step 1's saved year 8 (12 snapshots, 24576 columns, clouds as saved; offline against saved outgoing longwave +0.08 W m-2), then the air above the tropopause answers alone while sunlight and motion there are held (clear sky, year mean). `lw-info-prediction.txt`.

1. **Outgoing longwave rises:** +7.2 W m-2 at the saved state, +3.8 once the high air has cooled. Step 1 has 240.5, CERES 240.4: it will look worse there, because clouds and today's longwave were tuned together. **Net at the top falls by about as much,** from +3.4 to about -0.4 (every step).
2. **The high air changes most:** -9 K at 50 hPa, -31 K at 20 hPa, +5 K at 100 hPa (tropics -12, -32, +2.4). The temperature rise above the tropopause nearly disappears. ERA5 (globe / tropics): 20 hPa 221 / 222, 50 hPa 211 / 207, 100 hPa 205 / 194, 200 hPa 219 / 220 K; step 1: 233 / 229, 215 / 210, 201 / 192, 213 / 216. So 100 hPa would move toward ERA5, 50 hPa overshoot, 20 hPa end about 20 K too cold. **Hypothesis to go with it (section 3):** today's longwave cools the high air much too little (0.17 of line by line above 5 hPa on seen columns, 54 terms 0.84), and that hides a too weak ozone heating up there: the model puts ozone in one simple layer centred at 64 hPa (`docs/tuning.md`, P3), and has no longwave ozone. A finding to look at, not a cure to try; no default changes.
3. **Less longwave reaches the ground:** -1.9 over sea, -2.8 over land. On the held sea the heat into the open sea falls by at least 1.9 W m-2.
4. **Rain hardly changes:** the air loses 1.6 W m-2 more, at most +0.06 mm/day. Longwave cloud effect +2.1 (clouds held).
5. Signs only: land evaporates less, warms the air less and is colder; 850 hPa over the open sea slightly colder.
6. No prediction for clouds, sunlight, rain by region.

*Weak points:* the high air is given no answer of the circulation; clear sky and year means there; land and lower air held. The Earth columns the form was practised on were drawn from today's states; a high air 10 to 30 K colder was in none of them (the made-up columns reach down to 150 K).

## 5. Rows
W m-2, mm/day, K, %. "-" = not known, or no prediction.

| row | source | step 1 | range of years 2-6 | two equal years | predicted change | from |
|---|---|---|---|---|---|---|
| rain, globe | every step | 3.28 | 0.02 | 0.01 | +0.06 | if condensation pays all of the air's loss (28.9 W m-2 per mm/day); less if sensible heat pays part |
| evaporation, globe | every step | 3.28 | 0.01 | 0.01 | +0.06 | if condensation pays all of the air's loss (28.9 W m-2 per mm/day); less if sensible heat pays part |
| net at the top, down, globe | every step | 3.36 | 0.39 | 0.04 | -3.8 | the same; clouds and sunlight held |
| net heat into the ground, globe | every step | 3.25 | 0.51 | 0.14 | - | no prediction |
| rain, globe (from the maps) | maps | 3.28 | 0.04 | 0.01 | - | no prediction |
| evaporation, globe (from the maps) | maps | 3.27 | - | 0.01 | - | no prediction |
| net at the top, down, globe (from the maps) | maps | 3.65 | 0.49 | 0.04 | - | no prediction |
| net heat into the ground, globe (from the maps) | maps | 4.13 | - | 0.12 | - | no prediction |
| rain, land | maps | 2.68 | 0.19 | 0.04 | - | no prediction |
| rain, sea | maps | 3.40 | 0.07 | 0.02 | - | no prediction |
| rain, tropics | maps | 4.44 | 0.09 | 0.04 | - | no prediction |
| evaporation, land | maps | 1.86 | - | 0.05 | - (sign only) | less net radiation |
| evaporation, sea | maps | 3.77 | - | 0.01 | + (sign only) | the air loses more heat |
| evaporation, tropics | maps | 4.50 | - | 0.06 | - | no prediction |
| sensible heat, globe | maps | 8.09 | - | 0.26 | - | no prediction |
| sensible heat, land | maps | 15.79 | - | 1.28 | - (sign only) | less net radiation |
| sensible heat, sea | maps | 4.71 | - | 0.12 | - | no prediction |
| sensible heat, tropics | maps | 13.74 | - | 0.35 | - | no prediction |
| outgoing longwave, globe | maps | 240.49 | 0.40 | 0.15 | +3.8 | saved state +7.2, high air -3.3 |
| outgoing longwave, land | maps | 231.62 | 1.40 | 0.99 | - | no prediction |
| outgoing longwave, sea | maps | 244.12 | 0.40 | 0.17 | - | no prediction |
| outgoing longwave, tropics | maps | 260.76 | 0.68 | 0.76 | +4.8 | saved state +8.7, high air -3.9 |
| sunlight kept at the top, globe | maps | 244.14 | 0.73 | 0.20 | - | no prediction |
| sunlight kept at the top, tropics | maps | 308.18 | 1.70 | 0.82 | - | no prediction |
| net at the top, down, tropics | maps | 47.42 | 1.24 | 0.06 | -4.8 | the same; clouds and sunlight held |
| longwave cloud effect, globe | maps | 23.20 | 0.15 | 0.14 | +2.1 | saved state, clouds held |
| longwave cloud effect, tropics | maps | 22.78 | 0.50 | 0.45 | +2.8 | saved state, clouds held |
| sunlight cloud effect, globe | maps | -45.00 | 0.65 | 0.35 | - | no prediction |
| sunlight cloud effect, tropics | maps | -51.89 | 1.63 | 0.86 | - | no prediction |
| clear-sky outgoing longwave, globe | maps | 263.69 | 0.31 | 0.01 | +5.9 | saved state +9.3, high air -3.3 |
| clear-sky outgoing longwave, tropics | maps | 283.55 | 0.28 | 0.31 | +7.6 | saved state +11.5, high air -3.9 |
| clear-sky outgoing longwave, 90S-60S | maps | 195.58 | 1.48 | 0.42 | +3.9 | saved state +7.1, high air -3.2 |
| clear-sky outgoing longwave, 60S-30S | maps | 254.00 | 0.44 | 0.02 | +5.4 | saved state +8.2, high air -2.8 |
| clear-sky outgoing longwave, 30S-0 | maps | 285.26 | 0.59 | 0.37 | +6.4 | saved state +10.3, high air -3.8 |
| clear-sky outgoing longwave, 0-30N | maps | 283.24 | 0.31 | 0.10 | +7.3 | saved state +11.1, high air -3.8 |
| clear-sky outgoing longwave, 30N-60N | maps | 254.22 | 1.03 | 0.11 | +5.2 | saved state +8.0, high air -2.8 |
| clear-sky outgoing longwave, 60N-90N | maps | 217.47 | 1.92 | 0.99 | +4.2 | saved state +6.9, high air -2.7 |
| longwave down at the ground, globe | maps | 333.84 | - | 0.12 | -2.2 | saved state |
| longwave down at the ground, land | maps | 298.82 | - | 0.64 | -2.8 | saved state; colder air over land makes it larger |
| longwave down at the ground, sea | maps | 346.58 | - | 0.08 | -1.9 | saved state |
| longwave down at the ground, tropics | maps | 396.98 | - | 0.12 | -2.6 | saved state |
| longwave down at the ground, tropical land | maps | 378.36 | - | 0.86 | -3.7 | saved state; colder air over land makes it larger |
| longwave down at the ground, tropical sea | maps | 400.74 | - | 0.12 | -2.3 | saved state |
| net longwave loss of the ground, globe | maps | 65.44 | - | 0.18 | +2.2 | saved state |
| net longwave loss of the ground, land | maps | 71.69 | - | 1.29 | +2.8 | saved state; a colder ground makes it smaller |
| net longwave loss of the ground, sea | maps | 63.66 | - | 0.16 | +1.9 | saved state |
| net longwave loss of the ground, tropics | maps | 61.74 | - | 0.49 | +2.6 | saved state |
| net longwave loss of the ground, tropical land | maps | 66.06 | - | 2.47 | +3.7 | saved state; a colder ground makes it smaller |
| net longwave loss of the ground, tropical sea | maps | 61.24 | - | 0.12 | +2.3 | saved state |
| net heat into the ground, land | maps | -1.33 | - | 0.01 | - | no prediction |
| net heat into the ground, sea | maps | 9.82 | - | 0.24 | -1.9 | longwave only; more evaporation makes it more negative |
| net heat into the ground, tropics | maps | 13.31 | - | 1.79 | - | no prediction |
| net heat into the ground, tropical land | maps | -3.00 | - | 0.38 | - | no prediction |
| net heat into the ground, tropical sea | maps | 22.57 | - | 1.20 | -2.3 | longwave only; more evaporation makes it more negative |
| longwave loss of the air, globe | maps | 175.05 | - | 0.03 | +1.6 | saved state +5.0, high air -3.3 |
| longwave loss of the air, tropics | maps | 199.02 | - | 0.27 | +2.2 | saved state +6.1, high air -3.9 |
| 2 m temperature, globe | maps | 287.95 | 0.14 | 0.01 | - | no prediction |
| 2 m temperature, land | maps | 281.66 | 0.53 | 0.03 | - (sign only) | less radiation down |
| 2 m temperature, tropical land | maps | 296.63 | 0.41 | 0.21 | - (sign only) | less radiation down |
| heat into the open sea | maps | 11.23 | - | 0.46 | -1.9 | longwave only; more evaporation makes it more negative |
| heat into the open sea, 20S-20N | maps | 22.89 | - | 0.97 | -2.3 | longwave only; more evaporation makes it more negative |
| T 20 hPa, globe | maps | 232.99 | 1.19 | - | -30.7 | column, high air answers alone, other heating held |
| T 20 hPa, tropics | maps | 229.00 | 1.41 | - | -32.2 | column, high air answers alone, other heating held |
| T 50 hPa, globe | maps | 215.28 | 0.46 | - | -8.9 | column, high air answers alone, other heating held |
| T 50 hPa, tropics | maps | 210.41 | 0.54 | - | -11.8 | column, high air answers alone, other heating held |
| T 100 hPa, globe | maps | 200.64 | 0.08 | - | +5.3 | column, high air answers alone, other heating held |
| T 100 hPa, tropics | maps | 192.38 | 0.51 | - | +2.4 | column, high air answers alone, other heating held |
| T 200 hPa, globe | maps | 212.50 | 0.18 | - | +1.3 | column, high air answers alone, other heating held |
| T 200 hPa, tropics | maps | 216.27 | 0.16 | - | - | no prediction |
| coldest layer 40-300 hPa, tropics | maps | 192.17 | 0.53 | - | +2.1 | column, high air answers alone, other heating held |
| T 850 hPa, open sea | maps | 281.32 | 0.07 | - | - (sign only) | the air near 850 hPa cools 0.1 K/day more |
| T 850 hPa, tropical open sea | maps | 288.02 | 0.07 | - | - | no prediction |
| T 850 hPa, land | maps | 282.19 | 0.29 | - | - | no prediction |
| polar night jet north | maps | 31.44 | 3.55 | - | - | no prediction |
| polar night jet north, latitude | maps | 51.63 | 2.80 | - | - | no prediction |
| polar night jet north, pressure hPa | maps | 49.42 | 5.00 | - | - | no prediction |
| polar night jet north, at 60 degrees and 10 hPa | maps | 10.90 | 2.25 | - | - | no prediction |
| polar night jet south | maps | 37.49 | 3.95 | - | - | no prediction |
| polar night jet south, latitude | maps | -51.63 | 2.80 | - | - | no prediction |
| polar night jet south, pressure hPa | maps | 49.42 | 5.00 | - | - | no prediction |
| polar night jet south, at 60 degrees and 10 hPa | maps | 14.19 | 1.79 | - | - | no prediction |
| low cloud, % | hourly | 35.57 | 0.33 | 0.03 | - | no prediction |
| middle cloud, % | hourly | 19.03 | 0.19 | 0.00 | - | no prediction |
| high cloud, % | hourly | 36.61 | 0.54 | 0.09 | - | no prediction |

- polar night jet north, step 1: on the edge of its box: no polar night jet of its own there, the speed is that of its neighbour
- polar night jet south, step 1: on the edge of its box: no polar night jet of its own there, the speed is that of its neighbour

| dynamics to watch | step 1, days 2191.5-2922 |
|---|---|
| steps above the Courant limit | 0 of 70128 |
| vertical steps above the limit | 0 |
| longest row of steps above it | 0 (abort at 24) |
| largest Courant number | 0.732 (sigma 0.163, 46 N, day 2602) |
| largest vertical Courant number | 0.709 (sigma 0.192, 7 N, day 2705) |
| strongest wind at the place of the largest Courant number, m/s | 121.9 |
| strongest wind of the top level, m/s | 24.8 (35 N, day 2567) |
| strongest wind anywhere in the year read, once a day, m/s | 121.2 |

## 6. Added after the start (coordinator and advisor, evening of 2026-12-25)
*Nothing above is changed: no row, range or prediction. The year started at 18:27; the layer below 150 K was reported at 19:54, and the run goes on by the frozen text (section 2, last rows).*

1. **Layers below 150 K** are counted by `tools/lw_info_cold.py`, year 7 and year 8 apart: days, places, cells, share of area and mass, and the fluxes with those layers held at 150 K. Snapshots every 5 days can miss cells; the log warns once only. The counts go into the first lines of the reading. First case: day 2365, top layer (sigma 0.0024, about 2.4 hPa), 71 to 77 N, **polar day**, 14 cells, coldest 148.7 K.
2. **Missed prediction:** "coldest latitude 168 K, single days some 10 K colder". The coldest place is the summer pole, and it is colder than 168 K also as a zonal mean (155.6 K at 80 N on day 2370). The final number stands in the reading.
3. **Rows fed by such layers** are marked "outside the tested range", where the snapshots show it, by hemisphere and season.
4. **What the form does below 150 K** (read in the code): the strengths of every gas and the share of each term inside its interval are held at 150 K. Total emission, the share of each interval and the density in the N2 term follow the real temperature.
5. **Does that make the layer too cold?** `tools/lw_info_edge.py`, numbers `lw-info-edge.json`: four saved columns, only the top layer set to 135-170 K, line by line (tables from 130 K) against the form, clear sky, no CH4 and N2O. Heating rate of that layer by longwave, K/day (it is so cold that longwave **warms** it), column at 74 N of day 2365:

   | top layer | line by line | form | form less line by line |
   |---|---|---|---|
   | 170 K | -0.214 | -0.188 | +0.026 |
   | 160 K | +0.095 | +0.086 | -0.009 |
   | 150 K | +0.325 | +0.289 | -0.036 |
   | 148.7 K | +0.350 | +0.313 | -0.037 |
   | 145 K | +0.414 | +0.373 | -0.041 |
   | 135 K | +0.548 | +0.506 | -0.043 |

   Sign: the form warms the layer too little, so it makes it **slightly too cold**. Nearly all of that is there at 150 K already; going below the edge adds 0.001 K/day at 148.7 K and 0.005 at 145 K, the same in all four columns. Held edge and ordinary error of the form are not separated in this small part.
6. **Possible reason for the cold summer pole** (not proven): the top layer gets hardly any sunlight in the model. Its ozone is one simple layer centred at 64 hPa. Offline and in clear sky, the layer above 4.8 hPa got 0.07 K/day from ozone against 7.0 in RRTMG (`docs/progress/P6.md`, question 25, 3a). In step 1's saved heating rates for June at 74 N the top layer has sunlight +0.19 and rising air -0.58 K/day. Step 1 has its coldest cell at the same place (173.5 K on day 2365).
7. **The sheet tool's hemispheres are right**, checked on step 1's year by an independent sum: all six bands of latitude agree, row 0 is north (sunlight in January is zero there), the winter months of both jets are right. The mix-up of north and south was in one hand-made check, not in a tool.
8. **Read on 2026-12-26:** `lw-info-reading.md`.
