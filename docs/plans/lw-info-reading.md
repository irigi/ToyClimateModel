# The Earth year with the 54-term longwave: the reading

**Information only. The form is NOT PASSED; no row passes or fails, nothing is switched on.** Read once, 2026-12-26, by the frozen text `lw-info-year.md` (sections 3 to 5, unchanged). Year 8 against step 1's year 8.

**Outside the tested range** *(added after the start)*: in the top layer (sigma 0.0024, about 2.4 hPa) air became colder than 150 K near the **summer poles**, in the polar day. The polar night had none.

| | year 7 (discarded) | year 8 (read) |
|---|---|---|
| snapshots with cells below 150 K | 16 of 73 | 26 of 74 |
| cells in all | 856 | 3581 |
| when and where | days 2365-2420, 71-80 N; from day 2540, 74-88 S | to day 2605 and from day 2905, 71-88 S; days 2735-2785, 71-80 N |
| coldest cell | 146.1 K (82 S, day 2555), 3.9 K below | **145.0 K (77 S, day 2570)**, 5.0 K below |
| largest share of area / of the air's mass | 0.75 % / 0.004 % | 0.96 % / 0.005 % |
| those layers held at 150 K offline: outgoing longwave of these columns / of the globe | +0.004 / +1e-6 W m-2 | +0.006 / +7e-6 W m-2 |
| their own cooling changes by, mean (largest) | +0.02 (0.07) K/day | +0.03 (0.09) K/day |

Snapshots every 5 days can miss cells; the log warned once only (day 2360 to 2365). No other layer came below 172 K in a snapshot. It is a season, not a drift: at both poles the air warms again after the solstice. The run ends inside the second southern cold season (147.4 K on day 2920; 146.1 K on day 2555, the same date a year earlier).

*Rows concerned:* the outgoing longwave rows (with cloud effect and net at the top) of the globe, 60N-90N and 90S-60S contain such columns; the direct effect is the one in the table. No temperature, jet or trend row reads the top layer, so none is fed directly by it. What the cold layer does to the winds below was not tested.

**Missed prediction: the coldest layer.** Predicted from columns: 168 K as the mean along a circle of latitude, in the coldest of the months tried (January, July, September; near 35 N), "single days some 10 K colder". Real: the coldest month is **149.3 K** (January, 88 S), a single cell 145.0 K. So 19 K too warm, and the wrong place: the columns had the summer poles warm up. Mean of the whole year: 168.8 K (80 N) against 169.8 K (18 S) predicted. Likely reason, from the saved heating rates of the top layer: rising air cools it more than in step 1 (June, 74 N: -1.19 instead of -0.58 K/day; January, 80 S: -1.36 instead of -1.03), and the columns held that motion fixed. Sunlight gives it only 0.15 to 0.19 K/day.

## What the year shows

1. **The model ran through:** exit code 0, no step above a limit, largest Courant number 0.742 (step 1 0.732), two years in 5.9 h at 6 threads.
2. **Weather hardly changes, as predicted.** Rain +0.002 mm/day (predicted at most +0.06), 2 m temperature -0.13 K, both inside the weather of single years. Land is 0.5 K colder, at the size of that range. The sea temperature is held, so a full answer cannot show.
3. **Net at the top falls from +3.36 to +0.84 W m-2** (predicted about -0.4). Outgoing longwave rises by only +1.3 instead of +3.8; of the missing 2.5, 1.1 are clear sky (+4.8 instead of +5.9) and 1.4 are longwave held back by clouds (+3.5 instead of +2.1). Kept sunlight falls by 1.2, mostly by clouds; that was not predicted. With 241.8 the outgoing longwave is a little further from CERES (240.4) than before (240.5).
4. **The high air does what the columns said:**

   | globe, K | step 1 | this year | change | predicted | ERA5 |
   |---|---|---|---|---|---|
   | 20 hPa | 233.0 | 202.2 | -30.8 | -30.7 | 221.1 |
   | 50 hPa | 215.3 | 205.5 | -9.8 | -8.9 | 211.2 |
   | 100 hPa | 200.6 | 205.2 | +4.5 | +5.3 | 204.7 |
   | 200 hPa | 212.5 | 214.9 | +2.4 | +1.3 | 218.6 |

   100 and 200 hPa come closer to ERA5. 50 hPa goes from 4 K too warm to 6 K too cold, 20 hPa from 12 K too warm to 19 K too cold. In the tropics 100 hPa warms by 4.3 K, more than predicted (2.4), from about 2 K too cold to about 3 K too warm.
5. **Less longwave reaches the ground:** -1.5 over sea, -4.3 over land (predicted -1.9, -2.8; colder air over land was named as a reason for more). The heat into the open sea falls by 3.7, twice the longwave-only prediction.
6. **Signs that went the other way:** longwave loss of the air, globe (-0.2, predicted +1.6; probably the clouds), and 850 hPa over the open sea (+0.03, no change).
7. **Hypothesis "today's weak longwave cooling hides weak ozone heating": not contradicted.** 20 hPa ends at 202.2 K, below the 219.9 K that would contradict it. This is no proof: a wrong circulation could do the same. *(Added:)* the older offline comparison in `docs/progress/P6.md` (question 25, 3a) points the same way for the highest layers: ozone heating there is 0.44 against 2.71 K/day at 7 hPa and 0.76 against 1.71 at 14 hPa.
8. **Winter jets:** no polar night jet of its own in either year. The wind at that place falls from 31 to 15 m/s in the north, and from 37 to 34 in the south (inside the range). Made from temperatures; the year's own saved wind says 14 and 32.
9. **Settled?** 20 hPa and 50 hPa (globe) are settled. For six of nine rows the word is "still moving", by at most 0.75 K. That is no larger than the false alarm of 0.9 K found beforehand, so it need not be a trend.

*"Yes" under "sign as predicted" for rain and evaporation is worth nothing: their change is as good as zero.* Ranges come from few years, and 30 rows have only one pair of years beside them.

## The sheet, as the tool wrote it

| row | source | this year | step 1 | change | range of years 2-6 | two equal years | beyond both | predicted | sign as predicted |
|---|---|---|---|---|---|---|---|---|---|
| rain, globe | every step | 3.28 | 3.28 | +0.00 | 0.02 | 0.01 | no | +0.06 | yes |
| evaporation, globe | every step | 3.28 | 3.28 | +0.00 | 0.01 | 0.01 | no | +0.06 | yes |
| net at the top, down, globe | every step | 0.84 | 3.36 | -2.52 | 0.39 | 0.04 | yes | -3.8 | yes |
| net heat into the ground, globe | every step | 0.68 | 3.25 | -2.57 | 0.51 | 0.14 | yes | - | - |
| rain, globe (from the maps) | maps | 3.28 | 3.28 | +0.00 | 0.04 | 0.01 | no | - | - |
| evaporation, globe (from the maps) | maps | 3.27 | 3.27 | +0.00 | - | 0.01 | no, one measure only (one pair) | - | - |
| net at the top, down, globe (from the maps) | maps | 1.17 | 3.65 | -2.48 | 0.49 | 0.04 | yes | - | - |
| net heat into the ground, globe (from the maps) | maps | 1.60 | 4.13 | -2.53 | - | 0.12 | yes, one measure only (one pair) | - | - |
| rain, land | maps | 2.64 | 2.68 | -0.04 | 0.19 | 0.04 | no | - | - |
| rain, sea | maps | 3.42 | 3.40 | +0.02 | 0.07 | 0.02 | no | - | - |
| rain, tropics | maps | 4.39 | 4.44 | -0.05 | 0.09 | 0.04 | no | - | - |
| evaporation, land | maps | 1.83 | 1.86 | -0.03 | - | 0.05 | no, one measure only (one pair) | - (sign only) | yes |
| evaporation, sea | maps | 3.79 | 3.77 | +0.02 | - | 0.01 | yes, one measure only (one pair) | + (sign only) | yes |
| evaporation, tropics | maps | 4.48 | 4.50 | -0.02 | - | 0.06 | no, one measure only (one pair) | - | - |
| sensible heat, globe | maps | 7.80 | 8.09 | -0.29 | - | 0.26 | yes, one measure only (one pair) | - | - |
| sensible heat, land | maps | 14.60 | 15.79 | -1.19 | - | 1.28 | no, one measure only (one pair) | - (sign only) | yes |
| sensible heat, sea | maps | 4.79 | 4.71 | +0.08 | - | 0.12 | no, one measure only (one pair) | - | - |
| sensible heat, tropics | maps | 14.15 | 13.74 | +0.41 | - | 0.35 | yes, one measure only (one pair) | - | - |
| outgoing longwave, globe | maps | 241.81 | 240.49 | +1.32 | 0.40 | 0.15 | yes | +3.8 | yes |
| outgoing longwave, land | maps | 232.80 | 231.62 | +1.18 | 1.40 | 0.99 | no | - | - |
| outgoing longwave, sea | maps | 245.49 | 244.12 | +1.38 | 0.40 | 0.17 | yes | - | - |
| outgoing longwave, tropics | maps | 264.24 | 260.76 | +3.48 | 0.68 | 0.76 | yes | +4.8 | yes |
| sunlight kept at the top, globe | maps | 242.99 | 244.14 | -1.16 | 0.73 | 0.20 | yes | - | - |
| sunlight kept at the top, tropics | maps | 307.81 | 308.18 | -0.37 | 1.70 | 0.82 | no | - | - |
| net at the top, down, tropics | maps | 43.57 | 47.42 | -3.85 | 1.24 | 0.06 | yes | -4.8 | yes |
| longwave cloud effect, globe | maps | 26.72 | 23.20 | +3.51 | 0.15 | 0.14 | yes | +2.1 | yes |
| longwave cloud effect, tropics | maps | 26.82 | 22.78 | +4.03 | 0.50 | 0.45 | yes | +2.8 | yes |
| sunlight cloud effect, globe | maps | -45.95 | -45.00 | -0.95 | 0.65 | 0.35 | yes | - | - |
| sunlight cloud effect, tropics | maps | -52.23 | -51.89 | -0.34 | 1.63 | 0.86 | no | - | - |
| clear-sky outgoing longwave, globe | maps | 268.53 | 263.69 | +4.83 | 0.31 | 0.01 | yes | +5.9 | yes |
| clear-sky outgoing longwave, tropics | maps | 291.06 | 283.55 | +7.52 | 0.28 | 0.31 | yes | +7.6 | yes |
| clear-sky outgoing longwave, 90S-60S | maps | 197.81 | 195.58 | +2.23 | 1.48 | 0.42 | yes | +3.9 | yes |
| clear-sky outgoing longwave, 60S-30S | maps | 257.76 | 254.00 | +3.75 | 0.44 | 0.02 | yes | +5.4 | yes |
| clear-sky outgoing longwave, 30S-0 | maps | 291.15 | 285.26 | +5.88 | 0.59 | 0.37 | yes | +6.4 | yes |
| clear-sky outgoing longwave, 0-30N | maps | 290.49 | 283.24 | +7.25 | 0.31 | 0.10 | yes | +7.3 | yes |
| clear-sky outgoing longwave, 30N-60N | maps | 256.89 | 254.22 | +2.67 | 1.03 | 0.11 | yes | +5.2 | yes |
| clear-sky outgoing longwave, 60N-90N | maps | 220.17 | 217.47 | +2.69 | 1.92 | 0.99 | yes | +4.2 | yes |
| longwave down at the ground, globe | maps | 331.67 | 333.84 | -2.18 | - | 0.12 | yes, one measure only (one pair) | -2.2 | yes |
| longwave down at the ground, land | maps | 294.56 | 298.82 | -4.26 | - | 0.64 | yes, one measure only (one pair) | -2.8 | yes |
| longwave down at the ground, sea | maps | 345.05 | 346.58 | -1.53 | - | 0.08 | yes, one measure only (one pair) | -1.9 | yes |
| longwave down at the ground, tropics | maps | 393.71 | 396.98 | -3.27 | - | 0.12 | yes, one measure only (one pair) | -2.6 | yes |
| longwave down at the ground, tropical land | maps | 372.47 | 378.36 | -5.89 | - | 0.86 | yes, one measure only (one pair) | -3.7 | yes |
| longwave down at the ground, tropical sea | maps | 397.81 | 400.74 | -2.93 | - | 0.12 | yes, one measure only (one pair) | -2.3 | yes |
| net longwave loss of the ground, globe | maps | 66.94 | 65.44 | +1.50 | - | 0.18 | yes, one measure only (one pair) | +2.2 | yes |
| net longwave loss of the ground, land | maps | 73.27 | 71.69 | +1.58 | - | 1.29 | yes, one measure only (one pair) | +2.8 | yes |
| net longwave loss of the ground, sea | maps | 65.13 | 63.66 | +1.47 | - | 0.16 | yes, one measure only (one pair) | +1.9 | yes |
| net longwave loss of the ground, tropics | maps | 64.72 | 61.74 | +2.98 | - | 0.49 | yes, one measure only (one pair) | +2.6 | yes |
| net longwave loss of the ground, tropical land | maps | 70.46 | 66.06 | +4.40 | - | 2.47 | yes, one measure only (one pair) | +3.7 | yes |
| net longwave loss of the ground, tropical sea | maps | 64.17 | 61.24 | +2.93 | - | 0.12 | yes, one measure only (one pair) | +2.3 | yes |
| net heat into the ground, land | maps | -1.48 | -1.33 | -0.15 | - | 0.01 | yes, one measure only (one pair) | - | - |
| net heat into the ground, sea | maps | 6.31 | 9.82 | -3.51 | - | 0.24 | yes, one measure only (one pair) | -1.9 | yes |
| net heat into the ground, tropics | maps | 10.25 | 13.31 | -3.06 | - | 1.79 | yes, one measure only (one pair) | - | - |
| net heat into the ground, tropical land | maps | -3.34 | -3.00 | -0.34 | - | 0.38 | no, one measure only (one pair) | - | - |
| net heat into the ground, tropical sea | maps | 18.76 | 22.57 | -3.81 | - | 1.20 | yes, one measure only (one pair) | -2.3 | yes |
| longwave loss of the air, globe | maps | 174.87 | 175.05 | -0.18 | - | 0.03 | yes, one measure only (one pair) | +1.6 | NO |
| longwave loss of the air, tropics | maps | 199.52 | 199.02 | +0.50 | - | 0.27 | yes, one measure only (one pair) | +2.2 | yes |
| 2 m temperature, globe | maps | 287.83 | 287.95 | -0.13 | 0.14 | 0.01 | no | - | - |
| 2 m temperature, land | maps | 281.13 | 281.66 | -0.53 | 0.53 | 0.03 | yes | - (sign only) | yes |
| 2 m temperature, tropical land | maps | 296.37 | 296.63 | -0.26 | 0.41 | 0.21 | no | - (sign only) | yes |
| heat into the open sea | maps | 7.55 | 11.23 | -3.68 | - | 0.46 | yes, one measure only (one pair) | -1.9 | yes |
| heat into the open sea, 20S-20N | maps | 19.16 | 22.89 | -3.73 | - | 0.97 | yes, one measure only (one pair) | -2.3 | yes |
| T 20 hPa, globe | maps | 202.18 | 232.99 | -30.81 | 1.19 | - | yes, one measure only (range) | -30.7 | yes |
| T 20 hPa, tropics | maps | 199.43 | 229.00 | -29.57 | 1.41 | - | yes, one measure only (range) | -32.2 | yes |
| T 50 hPa, globe | maps | 205.50 | 215.28 | -9.78 | 0.46 | - | yes, one measure only (range) | -8.9 | yes |
| T 50 hPa, tropics | maps | 200.64 | 210.41 | -9.77 | 0.54 | - | yes, one measure only (range) | -11.8 | yes |
| T 100 hPa, globe | maps | 205.15 | 200.64 | +4.51 | 0.08 | - | yes, one measure only (range) | +5.3 | yes |
| T 100 hPa, tropics | maps | 196.64 | 192.38 | +4.26 | 0.51 | - | yes, one measure only (range) | +2.4 | yes |
| T 200 hPa, globe | maps | 214.87 | 212.50 | +2.37 | 0.18 | - | yes, one measure only (range) | +1.3 | yes |
| T 200 hPa, tropics | maps | 216.49 | 216.27 | +0.22 | 0.16 | - | yes, one measure only (range) | - | - |
| coldest layer 40-300 hPa, tropics | maps | 196.32 | 192.17 | +4.15 | 0.53 | - | yes, one measure only (range) | +2.1 | yes |
| T 850 hPa, open sea | maps | 281.35 | 281.32 | +0.03 | 0.07 | - | no, one measure only (range) | - (sign only) | NO |
| T 850 hPa, tropical open sea | maps | 287.86 | 288.02 | -0.15 | 0.07 | - | yes, one measure only (range) | - | - |
| T 850 hPa, land | maps | 281.94 | 282.19 | -0.25 | 0.29 | - | no, one measure only (range) | - | - |
| polar night jet north | maps | 15.17 | 31.44 | -16.27 | 3.55 | - | yes, one measure only (range) | - | - |
| polar night jet north, latitude | maps | 51.63 | 51.63 | +0.00 | 2.80 | - | no, one measure only (range) | - | - |
| polar night jet north, pressure hPa | maps | 49.42 | 49.42 | +0.00 | 5.00 | - | no, one measure only (range) | - | - |
| polar night jet north, at 60 degrees and 10 hPa | maps | 3.23 | 10.90 | -7.67 | 2.25 | - | yes, one measure only (range) | - | - |
| polar night jet south | maps | 33.99 | 37.49 | -3.49 | 3.95 | - | no, one measure only (range) | - | - |
| polar night jet south, latitude | maps | -51.63 | -51.63 | +0.00 | 2.80 | - | no, one measure only (range) | - | - |
| polar night jet south, pressure hPa | maps | 49.42 | 49.42 | +0.00 | 5.00 | - | no, one measure only (range) | - | - |
| polar night jet south, at 60 degrees and 10 hPa | maps | 16.17 | 14.19 | +1.98 | 1.79 | - | yes, one measure only (range) | - | - |
| low cloud, % | hourly | 35.73 | 35.57 | +0.16 | 0.33 | 0.03 | no | - | - |
| middle cloud, % | hourly | 19.33 | 19.03 | +0.31 | 0.19 | 0.00 | yes | - | - |
| high cloud, % | hourly | 37.06 | 36.61 | +0.45 | 0.54 | 0.09 | no | - | - |

- polar night jet north, this year: on the edge of its box: no polar night jet of its own there, the speed is that of its neighbour
- polar night jet south, this year: on the edge of its box: no polar night jet of its own there, the speed is that of its neighbour
- polar night jet north, step 1: on the edge of its box: no polar night jet of its own there, the speed is that of its neighbour
- polar night jet south, step 1: on the edge of its box: no polar night jet of its own there, the speed is that of its neighbour

| dynamics to watch | this run | step 1 |
|---|---|---|
| steps above the Courant limit | 0 of 70128 | 0 of 70128 |
| vertical steps above the limit | 0 | 0 |
| longest row of steps above it | 0 (abort at 24) | 0 (abort at 24) |
| largest Courant number | 0.742 (sigma 0.192, 38 N, day 2906) | 0.732 (sigma 0.163, 46 N, day 2602) |
| largest vertical Courant number | 0.652 (sigma 0.192, 4 N, day 2520) | 0.709 (sigma 0.192, 7 N, day 2705) |
| strongest wind at the place of the largest Courant number, m/s | 123.5 | 121.9 |
| strongest wind of the top level, m/s | 19.0 (13 N, day 2716) | 24.8 (35 N, day 2567) |
| strongest wind anywhere in the year read, once a day, m/s | 117.7 | 121.2 |

rows that could not be made: none

### Has the high air settled? This run minus step 1 at the same dates, means of 73 days from the common start [K]

- T 20 hPa, globe: -21.51 -29.19 -30.26 -30.66 -30.41 -31.04 -30.66 -30.84 -30.90 -30.66; within the year read +0.07, range of years 1.19: settled
- T 20 hPa, tropics: -20.59 -28.07 -29.29 -29.30 -29.06 -29.54 -29.41 -29.77 -29.72 -29.43; within the year read -0.10, range of years 1.41: settled
- T 50 hPa, globe: -4.67 -8.21 -9.09 -9.81 -9.96 -10.09 -9.50 -9.59 -9.88 -9.86; within the year read -0.08, range of years 0.46: settled
- T 50 hPa, tropics: -4.12 -7.46 -8.87 -9.55 -10.07 -11.04 -9.32 -9.46 -9.59 -9.61; within the year read +0.58, range of years 0.54: still moving
- T 100 hPa, globe: +5.15 +5.40 +4.42 +4.35 +4.38 +4.87 +4.85 +4.32 +4.28 +4.26; within the year read -0.59, range of years 0.08: still moving
- T 100 hPa, tropics: +5.20 +4.83 +4.14 +3.35 +3.02 +3.50 +4.34 +4.68 +4.55 +4.32; within the year read +0.52, range of years 0.51: still moving
- T 200 hPa, globe: +2.01 +3.09 +2.47 +2.67 +2.65 +2.98 +2.67 +2.09 +1.89 +2.26; within the year read -0.75, range of years 0.18: still moving
- T 200 hPa, tropics: +0.42 +0.30 +0.73 +0.63 +0.57 +0.55 +0.40 -0.01 +0.09 +0.18; within the year read -0.34, range of years 0.16: still moving
- coldest layer 40-300 hPa, tropics: +5.14 +4.52 +3.93 +3.05 +2.77 +3.18 +4.04 +4.55 +4.29 +4.06; within the year read +0.56, range of years 0.53: still moving

### Layers below 150 K (addition made after the start; no frozen row, range or prediction is changed)

Snapshots every 5 days can miss cells; the log warns once only.

#### year 7, discarded: 73 snapshots

- coldest cell 146.1 K (sigma 0.0024, latitude -82, day 2555); step 1 162.6 K (sigma 0.0024, latitude -77, day 2220)
- coldest zonal mean 149.8 K (sigma 0.0024, latitude -88, day 2555). Predicted from columns, zonal mean of the coldest month tried: 168 K, single days some 10 K colder
- coldest cell of each snapshot, day: K at latitude: 2195: 167 at -82, 2210: 170 at -77, 2225: 166 at -80, 2240: 164 at -82, 2255: 165 at -77, 2270: 166 at -80, 2285: 168 at -1, 2300: 166 at +32, 2315: 163 at +74, 2330: 159 at +77, 2345: 154 at +74, 2360: 152 at +74, 2375: 150 at +74, 2390: 148 at +74, 2405: 149 at +74, 2420: 150 at +74, 2435: 153 at +74, 2450: 156 at +74, 2465: 160 at +74, 2480: 161 at +32, 2495: 163 at +7, 2510: 159 at -82, 2525: 155 at -85, 2540: 149 at -82, 2555: 146 at -82
- 16 snapshots with cells below 150 K (day: cells): 2365: 14, 2370: 2, 2375: 6, 2380: 5, 2385: 16, 2390: 24, 2395: 18, 2400: 15, 2405: 13, 2410: 32, 2415: 2, 2420: 4, 2540: 49, 2545: 134, 2550: 235, 2555: 287
- 856 cells in all, 843 of them in the polar day and 0 in the polar night; sigma 0.0024; latitudes -88 to -74 and +71 to +80
- share of the globe's area: largest 0.75 %, mean of the snapshots 0.034 %; of the air's mass: largest 0.00368 %, mean 0.000167 %
- offline, these 856 columns (outgoing longwave offline less saved +0.20 W m-2): with the cold layers held at 150 K their outgoing longwave changes by +0.0041 W m-2 (largest 0.0122); mean over the globe and the snapshots +1.4e-06 W m-2
- the cold layers' own cooling is -0.346 K/day and changes by +0.023 K/day on average (largest 0.068)
  *This shows how much the temperature below 150 K itself matters to the fluxes; it is no check of the strengths held at 150 K.*

#### year 8, the year read: 74 snapshots

- coldest cell 145.0 K (sigma 0.0024, latitude -77, day 2570); step 1 162.9 K (sigma 0.0024, latitude -77, day 2595)
- coldest zonal mean 148.6 K (sigma 0.0024, latitude -88, day 2565). Predicted from columns, zonal mean of the coldest month tried: 168 K, single days some 10 K colder
- coldest cell of each snapshot, day: K at latitude: 2560: 146 at -82, 2575: 146 at -77, 2590: 147 at -85, 2605: 149 at -80, 2620: 153 at -77, 2635: 157 at -82, 2650: 162 at -80, 2665: 164 at +35, 2680: 162 at +74, 2695: 157 at +77, 2710: 154 at +77, 2725: 150 at +74, 2740: 148 at +74, 2755: 147 at +74, 2770: 148 at +74, 2785: 148 at +74, 2800: 153 at +74, 2815: 156 at +74, 2830: 161 at +74, 2845: 164 at -1, 2860: 165 at +35, 2875: 160 at -82, 2890: 155 at -82, 2905: 150 at -80, 2920: 147 at -77
- 26 snapshots with cells below 150 K (day: cells): 2560: 329, 2565: 365, 2570: 333, 2575: 262, 2580: 288, 2585: 276, 2590: 254, 2595: 180, 2600: 83, 2605: 31, 2735: 12, 2740: 20, 2745: 17, 2750: 31, 2755: 35, 2760: 38, 2765: 41, 2770: 28, 2775: 33, 2780: 34, 2785: 25, 2905: 8, 2910: 170, 2915: 219, 2920: 206, 2922: 263
- 3581 cells in all, 3527 of them in the polar day and 0 in the polar night; sigma 0.0024; latitudes -88 to -71 and +71 to +80
- share of the globe's area: largest 0.96 %, mean of the snapshots 0.131 %; of the air's mass: largest 0.00472 %, mean 0.000642 %
- offline, these 3581 columns (outgoing longwave offline less saved +0.12 W m-2): with the cold layers held at 150 K their outgoing longwave changes by +0.0055 W m-2 (largest 0.0156); mean over the globe and the snapshots +7.2e-06 W m-2
- the cold layers' own cooling is -0.362 K/day and changes by +0.029 K/day on average (largest 0.086)
  *This shows how much the temperature below 150 K itself matters to the fluxes; it is no check of the strengths held at 150 K.*

### Jet from temperatures against the saved wind, this year

```
74 snapshots; jet from temperatures | from the saved wind
  polar night jet north                   15.2 |    14.0
  polar night jet north, latitude         51.6 |    51.6
  polar night jet north, pressure hPa     49.4 |    49.4
  polar night jet north, at 60 degrees and 10 hPa     3.2 |     3.0
  polar night jet south                   34.0 |    31.8
  polar night jet south, latitude        -51.6 |   -51.6
  polar night jet south, pressure hPa     49.4 |    49.4
  polar night jet south, at 60 degrees and 10 hPa    16.2 |    15.2
```
