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
