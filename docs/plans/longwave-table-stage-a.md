# Stage A: the published RRTMGP table as it stands, offline (question 404)

29 Dec 2026. **INFORMATION: no verdict, no attempt, nothing shrunk, fitted or chosen. Written before any column was read.**
Tool `tools/rrtmgp_table.py`. Table v1.9.3, commit dd983b1, sha256 in the tool, kept outside git; no table is pushed.
One worker day at most, under one machine hour, one thread, no start after 21:30. The sealed columns stay closed.

## What is read, once
- **Main reading:** 128 terms, one slant (1.66), one temperature per layer, as our model solves today and as the earlier forms were read.
  Outside the table: absorption of the edge, emission of the true temperature.
- *Beside it, printed:* four slants, as the line-by-line reference has (table alone, without our solver's share); 256 terms, one and four slants;
  and `straight`, the table's own straight lines carried on beyond its edge.
- Vapour, CO2 and nitrogen as in the reference; ozone, CH4, N2O only in rows that ask for them.

| rows | columns | limits |
|---|---|---|
| E1: the owner's four parts and the additions | seen `earth` and `held` | those of the closed attempt (`longwave-ozone.md`, section 6) |
| E2: redrawn 2000 times, any row of the four parts broken | the same | printed only; the closed attempt asked for 15 % |
| 42 rows at 0, 10, 50, 100, 180, 280, 348 ppm; cooling at sigma 0.053, items 4 and 6 | the 170 of `longwave-low-co2.md` | frozen there |
| E4 | 54 degree planet, poles and equator | poles less equator 2, each 5 W/m2 |
| E5, T | Ben 1's saved air; its 8 coldest cells | 5 W/m2; 0.1 K/day below 140 K |
| O2 | ozone's longwave against RRTMG, 2048 Earth columns | 2 W/m2; 0.15 K/day |

The 104 design columns (row K) are not read: the order names the four parts and the additions.
For every set: how many layers lie outside the table (below 160 K, above 355 K, above 1096.6 hPa), and by how much.

## What the outcome will be taken to mean (borders mine)
- **Moist hot air** is the question: E1 part 2 with more than 20 kg/m2 of vapour, E2, and the moist and item 4 rows of the 42.
- *The full table holds them* (E1 part 2 all kept and E2 at most 15 %, main reading): a shrunk one has something to lose; stage B may be priced as in the design.
- *It holds them with four slants or 256 terms only:* the solver or the number of terms is the cause; the design must name the price of that.
- *It misses them in every reading:* shrinking alone cannot be expected to cure moist hot air. The design says so in its first lines.
  Part of such a miss may be the older water continuum (MT_CKD 3.2 against 4.3 in the reference); it is estimated from the reference's own 4.1.1 rows, not proved.
- Columns outside the table speak only about its edge, not about its worth inside.

## Known before
- The reader gives the table's own published example (100 profiles, all gases) within 0.13 W/m2 with 256 terms and 0.61 with 128; the published numbers were made with 256.
- **With no absorber at all the table keeps a rest:** 1.7 W/m2 down at the ground on a made-up column. So the row "nothing baked in" (1e-9) will be missed.
- From 10 ppm down to nothing CO2 fades out smoothly; at zero the table has a node of its own (vapour alone).
- These columns are not fresh: read by today's form, the few-band rounds, 54 terms, B1, B2 and the failed repair. **This is one more form.**
- *Reference:* line by line with HITRAN lines and MT_CKD 4.3. The table comes from an older edition of the same lines and continuum, so this is no independent test.

---
## What came out (read once, 29 Dec 2026, program and text of commit 314d0c5)
**INFORMATION, no verdict. The seen columns, the 170 and the saved planet columns have now been read with one more form.** 8.6 minutes on one thread.

| | today's scheme | 54 terms | **RRTMGP, 128 terms, main reading** | 128, four slants | 256, four slants |
|---|---|---|---|---|---|
| E1: counting rows beyond their limit, of 110 | 80, and 7 without a number | none of the four parts | **4** | 5 | 4 |
| E2: draws with any broken row | – | 32.9 % | **100 %** | – | 100 % |
| 42 rows above the limit at 0 / 10 / 50 / 100 / 180 / 280 / 348 ppm | 36 28 22 19 19 16 0 | 13 13 15 14 15 16 17 | **9 9 8 8 12 12 11** | 9 7 7 7 10 9 9 | 9 8 8 8 11 10 10 |
| cooling at sigma 0.053, 0 ppm, item 4 / 6 (line by line 10.6 / 7.5) | 2.0 / 1.4 | 8.9 / 6.6 | **10.0 / 6.6** | 10.0 / 6.6 | – |
| the same at 348 ppm (17.6 / 12.8) | 20.6 / 15.6 | 16.2 / 12.3 | **17.2 / 11.4** | 17.2 / 11.3 | – |
| 54 degree planet: poles less equator, limit 2 | -4.3 | -0.6 | **-2.3** | -1.9 | – |
| Ben 1's saved air, out / down, limit 5 | – | +0.6 / -0.5 | **-0.5 / +0.2** | -0.7 / +0.3 | – |
| ozone against RRTMG (O2) | no number | missed | **met** | – | – |

**The four rows it misses.** Three are one thing: *heat to the ground in moist Earth air* (mean error +4.4 W/m2 at 20 to 40 kg/m2 of vapour, limit 1.5;
+9.0 above 40, limit 2.1; rms 4.9, limit 2.7). The fourth is "nothing baked in": a rest of up to 11 W/m2 down with no absorber at all, on the thickest columns.

**Why the moist rows fail** [measured on the same columns; computed after the reading, so not foreseen in its details]. Down at the ground, mean error, W/m2:

| vapour, kg/m2 | older continuum less newer, in our line by line (4.1.1 less 4.3) | table, four slants, against newer | the same against older | table, one slant, against older |
|---|---|---|---|---|
| 10-20 | +1.3 | +1.9 | +0.6 | +0.3 |
| 20-40 | +3.4 | +4.0 | **+0.6** | +1.0 |
| above 40 | +5.8 | +6.6 | **+0.7** | +3.1 |

- **About nine tenths of the error is the older water continuum** the table was made with. The rest is under 1 W/m2. In the very wettest air one slant adds 2.4.
- The table has MT_CKD 3.2, not 4.1.1; in the window the self part was the same from 1.0 to 4.1.1 (Mlawer et al. 2024, Fig. 3, p. 5). In the far infrared it is not checked.
- By the borders written above this is the third case: **missed in every reading, so shrinking alone will not cure moist hot air.** The continuum has to be renewed first.

**Outside the table** (its own program refuses; its kernels alone would carry straight lines on):

| | outside | what holding the edge costs |
|---|---|---|
| cold: Ben 1, 137 K | all 2048 columns, at most 3.3 % of their air | 0.008 K/day at 137 K, limit 0.1. **Straight lines cost 0.13: missed** |
| cold: 54 degree planet, 149 K | 256 of 1120 columns, 1.3 % of the air | not visible |
| thick, 1.1 to 3 bar | seen columns, up to 89 % of the air | all rows kept: dry air rms 1.7 out, 3.5 down (limits 4, 7) |
| thick, 3 to 10 bar | reported only | **not usable:** dry air rms 8 out, 25 down; largest 73 W/m2 |
| CO2 above 1600 ppm | no ceiling in table or program | rms within the limits at 1 % (largest errors not: 11 and 14 W/m2); at 3 % dry rows begin to miss |
| hot, 357 K (item 6) | 7 of 32 columns | small |

**Other misses, not explained:** down in the i6 and cool columns (largest 15 at 0 ppm, limit 11 to 12), heating near the ground in single columns; both against RRTMG, not line by line.
