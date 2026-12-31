# Item 1, fast rotation: why is the pole too cold? A bounded search (2026-12-30)

One worker, one day, saved files first (owner, 30 Dec 2026). **Information only: no verdict, no changed setting, no new 3-D run.**
Sections 1 to 3 were written, committed and pushed **before any test of section 3 was run**. "Ring" = 80 to 90 degrees, both hemispheres.
Paper = Merlis & Schneider (2010), arXiv:1001.5117v1; OGS08 = O'Gorman & Schneider (2008). T42 judges item 1.

## 1. What was tried (from the record, branch `investigation-polar-air` and `docs/progress.md`)

| tried | grid | result (K unless said) | record |
|---|---|---|---|
| paper's roughness; then its longwave form | T21 | night minimum 225.6; 224.0 | 2026-12-18 |
| all small printed differences together (sunlight path, no ice, exact humidity, convection closure, no trigger) | T21 / T42 | night minimum 213.6 / **227.8** (needs 237); slow case 238.5, passes | 2026-12-23 (4) |
| more exchange with the ground (gustiness 6.3 m/s) | T21 | night side 0.59 [0.21, 0.97] and poleward of 80 degrees 0.14 [-0.56, 0.84] of what still air would give: undecided, small | 2026-12-24, R3 |
| heat budget of the ring | T42 | winds bring 103.6 +- 2.2 W/m2; numerics at most 0.5 % of a layer's warming; 9 K are worth 24 W/m2 (+23 %) | 2026-12-27 (2) |
| shallower stirred layer (Ri_c 0.25) | T42 | ground -11.0 +- 1.2, air -6.6 +- 1.8: the wrong way | 2026-12-27 (6) |
| smoothing 12 h instead of 2.4 h | T42 | ground -0.35 +- 0.99, air +0.77 +- 0.95: not shown (up to +2.4 / +3.4 not excluded) | 2026-12-28 (9) |

The statements in the order for this search were checked against these entries and hold. Two remarks. The word "numerics excluded" covers the numerical *terms in the ring's budget*, not what the grid does to the
storms. And "9 K" is the distance to the lower pass limit of 237 K; the ground of the whole ring has 233.5 K, its coldest point 227 to 228 K.

## 2. Set-up against the paper, and what the paper says about spread

The line-by-line table is in [merlis_schneider2010.md](../papers/merlis_schneider2010.md) (D1 to D10, A1); I read both set-up sections again and found it right. **Still different:** virtual temperature in the dynamics and in the
convection (D6), finite-volume transport of vapour (D7), cut-off filter instead of del-8 (D8), T85 with 30 levels (D10). Not printed: stability functions, gustiness formula, levels, sponge, gas constants.
**New in this reading:**
- **The start is not printed by the paper; ours is a mid-latitude jet state** (`jw06`, about 35 m/s of westerlies in both hemispheres). OGS08 (p. 3817) started from "an isothermal rest state". If this planet has more than one steady climate, the start can choose it.
- **The paper prints a circulation that nobody has compared with ours** (2026-12-23 says "the jets were not compared"). Fig. 6, fast, mean wind along latitude circles: on the equator *easterly* above sigma 0.45 (about -20 to -25 m/s at 0.28, about -8 at 0.43),
  a small westerly core of 5 to 10 m/s only near sigma 0.6 to 0.7; westerly jets poleward of 42 degrees, about 32 m/s at 65 degrees and sigma 0.28, 22 at 0.54, 5 to 10 at the ground (all +- 5, read by eye). Our record has +32.7 m/s on the equator at sigma 0.43 (T42)
  and +93.6 at sigma 0.10 (T21). It was counted as "superrotation: yes".
- **Air at the paper's pole** (Fig. 13a): 230 to 240 K at sigma 0.6 to 0.9, the 240 K line meets the edge of the figure at sigma 0.89 (south) and 0.97 (north). So the paper's polar air is not warm either; its ground lies between 240 and 250 K (Fig. 1).
- **Spread between models: the paper gives none for the fast case.** It says (p. 2) that "most features of the simulated flows are similar at T42 resolution or with different subgrid-scale filters", (p. 3) that the radiation constants affect "the precise surface temperatures obtained",
  and (p. 11) that the equatorial superrotation is "sensitive to horizontal resolution and the subgrid-scale filter. With higher resolution or weaker filtering, the superrotation generally extends higher into the troposphere and has a larger maximum value".

## 3. Six causes, each with its test (limits fixed here)

Known to me before writing: all numbers of section 1 and 2, the budget table of 2026-12-27, night-side means (240.3 K fast, 238.9 K slow) and outgoing longwave (207 and 212 W/m2 at T42, against 240 and 221 read from the paper's Fig. 10). Not known: our wind sections, jets, eddy energy, the place of our contours.
"Supported" never means "proved": saved files can show that two things go together, not which drives which.

| # | cause | why; sign and rough size expected | test on saved files | excluded if / supported if |
|---|---|---|---|---|
| C1 | **Another circulation**: the equator turns too fast westerly, the jets at 65 degrees are too weak or misplaced, so less heat reaches the pole | known +33 against about -8 m/s at sigma 0.43. Colder pole with more superrotation; size unknown (guess: several K) | (a) our mean zonal wind against Fig. 6 at the equator (rows within 10 degrees) and 65 degrees, sigma 0.28, 0.43, 0.54, lowest level; (b) S = largest equatorial wind, sigma 0.1 to 0.9, against the ring's T_s over the saved fast runs (T21 old and new, T42, shallower layer, 12 h) | (a) "another circulation" if two or more of the eight points differ by more than 15 m/s. (b) supported if both colder runs (T21 new; T42 shallower layer) have a larger S than T42's control, the latter beyond 2.8 se; excluded *as the common thread* if neither has |
| C2 | **Grid**: T42 instead of T85 | T21 to T42 warmed the night minimum by 14 K; one more doubling could give a few K more. Against it: the paper finds T42 "similar" | T21 against T42, same set-up: ring's T_s and the heat brought to it (outgoing longwave less absorbed sunlight) | excluded if T42's ring is not at least 2 K warmer than T21's; else "possible", size not measurable from two grids (the step differs too) |
| C3 | **Not the pole: the whole night side is too cold**, in both rotations, so the source is in the radiation or the day side | paper: night 240 to 250 K in both; ours 240 and 239 in the mean. Would explain 5 to 10 K everywhere | (a) the T_s contours of Fig. 1, read from the drawing's coordinates, against our T_s at the same points, by region; (b) the grey longwave worked out by hand for the paper's own night-side air of Fig. 9a: which ground temperature does it give? | (a) excluded if the night outside the polar caps (below 70 degrees) is less than 3 K too cold in the fast case; supported if at least 5 K in the fast case and the slow night is too cold by at least 5 K as well (Fig. 9a: just under 250 K, taken as 247 +- 3). (b) if the printed formulas give our ground within 2 K, the paper's warmer slow night does not follow from what it prints |
| C4 | **Weight of water vapour** (virtual temperature) missing | the moist day side is lighter: sharper contrast, stronger storms, warmer pole; guess +5 % heat (1 to 2 K) | column means from saved maps: contrast between 30-50 and 70-90 degrees of T_v (T plus 0.608 T q, q from the column water) over that of T, ratio r; heat brought taken as r^2 (range r to r^4) | excluded *as the only cause* if r^4 < 1.23 (the missing 23 %); "possible alone" if r^2 >= 1.23 |
| C5 | **The start**: two steady climates, ours reached from a jet | would show as another S; sign: warmer from rest; size unknown | the 4000 days of T_s of the ring (every 10 days) and the total angular momentum: a jump between two levels? | supported if two 500-day means of the ring differ by more than 5 K after day 1000, or the momentum jumps between two plateaus. **Cannot be excluded by saved files**, since all runs start alike |
| C6 | **Transport of vapour** (ours semi-Lagrangian with a fixer) brings too little water to the pole | condensation and convection give 12 of the ring's 125 W/m2 | needed: 24 W/m2 more, i.e. three times the rain in the ring; the most the air can carry = the ring's rain scaled by saturation at a 9 K warmer ring | excluded *as the only cause* if that scaling gives less than 24 W/m2 more |

Not on the list because they were tested or bounded before: exchange with the ground and gustiness (R3, small), depth of stirring (wrong way), smoothing (not shown), sunlight at the pole (same formula), the optical depth formula (checked to 1.7e-4).
Time on the machine: minutes, one thread. Each test is read once. Tool: `tools/item1_search.py`, written after this list.

## 4. Added after the tests of section 3 were read (30 Dec 2026, 23:00): the printed constant, and one more test by hand

The tests of section 3 (results in section 5) said: not the pole, the whole night is too cold, and the paper's own night air does not give the paper's ground by the formulas we use. So I looked for the **published** paper.
All our cases rest on the *submitted* version (arXiv:1001.5117v1, January 2010). The *final* version (J. Adv. Model. Earth Syst. 2, Art. 13, "in final form 14 June 2010"; Caltech repository, record vhdgr-khw60) prints on p. 3, below eq. 2.4:
**p1 = 98 Pa, "to keep tau0 order one for conditions typical of Earth"**. The submitted version prints 980 Pa. **Our water vapour is ten times too transparent** (`tau_q` = g/p1: 0.0100, should be 0.100 per kg/m2).

**Test (one more, by hand, limits fixed before its numbers):** the grey formulas with 98 Pa instead of 980 Pa for the paper's air over the slow night (Fig. 9a), our water column of 5.4 kg/m2.
Paper: ground 250 K at the edge of the dark side (Fig. 1), outgoing longwave between 220 and 230 W/m2 (final version, Fig. 1, no line on the night side between the 230 line and the dark).
- **"98 Pa fits the paper's figures, 980 does not"** if 98 Pa gives a ground of 247 to 253 K *and* 980 Pa gives one outside that range (it gave 237.0 K, known).
- Else: "does not decide". The outgoing longwave is printed beside it, without a limit. Doubling and halving the water is printed as the error.
- As information, for our own T42 state of the fast case with temperatures held: the extra downward longwave for the planet, the night side and the ring. No size in kelvin at the pole is read from it: how winds and temperature answer needs a run.

### 4.1 Result of the hand test
| paper's slow night air, our water column | 980 Pa (ours) | 98 Pa (final version) | paper's figures |
|---|---|---|---|
| ground in balance, K (half / double the water) | 237.0 (236.3 / 238.4) | **246.2** (241.9 / 251.1) | 250 at the dark edge |
| outgoing longwave, W/m2 (half / double) | 208.7 (207.4 / 211.2) | **224.3** (217.4 / 231.4) | 220 to 230 |

- **By the limit fixed before: "does not decide".** 246.2 K misses the range 247 to 253 K by 0.8 K. The direction and nine of the missing 13 K are there, and the outgoing longwave falls into the paper's range only with 98 Pa (no limit was set for it).
  The result hangs on the water column, which the paper does not print; ours comes from a planet that is too cold and therefore too dry (my reading).
- **Our fast T42 state with temperatures held (calculated, no answer of the air):** downward longwave of the planet 197 -> 256 W/m2, night 170 -> 200, **ring 105.5 -> 111.1**. The ring needs 24 to 26 W/m2, so the *direct* share at the pole is about 6. The rest would have to
  come from a warmer, moister planet and from other winds. That cannot be calculated here; it needs the run of section 6.

### 4.2 The final version against our case, line by line (new differences only)
| choice | final version (page) | submitted version, ours | weight |
|---|---|---|---|
| water-vapour optical depth | **p1 = 98 Pa** (p. 3) | 980 Pa | tenfold; the lead |
| sunlight in the air | S_TOA exp[-(p/p0)^2] (p. 2, eq. 2.2), **no factor 0.22** | 0.22, from OGS08 | taken literally the planet would absorb 294 W/m2 instead of 237.5 (calculated). Its own outgoing longwave (new Fig. 1: slow case 220 to 250 everywhere) fits 237.5 and not 294, so the factor seems to be missing in print (inferred). Keep 0.22 |
| slab ocean | 5 m of water (p. 2) | 1 m (OGS08) | no effect on a steady mean expected (guess); changes how fast the ground follows storms |
| humidity in eq. 2.4 | mixing ratio r | specific humidity q | 1 to 2 % where it is moist |
| time step | 200 s | 600 s | not tested |
| equatorial wind, mean over the depth | **-7.1 m/s** (Fig. 14 caption) | not printed | ours +15.4 (T42), +37.4 (T21) |

**Both versions show the same runs** (measured): the 250 and 300 K lines of the fast T_s map in the final Fig. 1 lie on those of the submitted one, median distance 0.5 and 0.6 degrees (a few points further off, probably the gaps where labels sit). The same results under two values of p1 mean that one is a misprint;
the final text and the hand test both speak for 98 Pa. The authors were not asked.

## 5. Results of section 3 (read once, 30 Dec 2026, 22:50; output of `tools/item1_search.py`)

| # | measured | word by the fixed limit |
|---|---|---|
| **C1** other circulation | equator, ours/paper, m/s: +22.9/-22 (sigma 0.28), +27.5/-8 (0.43), +25.0/0 (0.54), 0.9/2 (ground). **Jets at 65 degrees fit:** 34.9/32, 26.6/25, 21.9/22, 6.3/8. Eddy energy 0.93 to 1.24e6 J/m2 (two definitions), paper 1.0e6 | (a) **"another circulation"**, at the equator only (3 of 8 points beyond 15 m/s) |
| | S against the ring: T21 new 93.6 m/s, 225.2 K; T42 control 32.4 +- 3.6, 233.5; shallower layer **25.9 +- 0.4, 222.6**; 12 h 30.7 +- 2.1, 233.2; T21 old 33.7, 232.1 | (b) neither supported nor excluded by the letter; but the coldest T42 run has the *weaker* equatorial wind, so this wind is not what sets the pole |
| **C2** grid | ring T21 225.2 -> T42 233.5 K (+8.2); heat brought 107 -> 119 W/m2 (step and grid change together) | **"possible"**; T85 not known |
| **C3** whole night | ours less paper along the lines of Fig. 1, T42 fast: **night below 70 degrees -12.8 K** (0-40: -12.7; 40-70: -12.9), night 70-80 -10.0, day below 70 -7.6. Slow: night 238.7 K against 247 +- 3 (-8), at the dark edge -10.4; day -2.9 | (a) **supported** |
| | the formulas of our case, for the *paper's* slow night air, give a ground of 237.0 K; ours is 238.7 (check on our own state: 183.9 and 211.7 W/m2 by hand, 183.9 and 211.8 saved) | (b) **the paper's warm night does not follow from what the submitted version prints** |
| **C4** weight of vapour | contrast of column T 23.6 K, of the correction 0.31 K: r 1.013, r^2 1.027, r^4 1.054 | **excluded as the only cause** (needs 1.23); worth about 3 W/m2, 1 K (estimate) |
| **C5** start | no jump: 500-day means of the ring after day 500 lie within 225.2 to 226.4 (T21) and 232.5 to 233.9 K (T42); angular momentum steady from day 500 | not supported; cannot be excluded |
| **C6** vapour transport | rain in the ring 11.8 W/m2; at a 9 K warmer ring at most +16.4 | **excluded as the only cause** (needs 24) |

- **The pole is not special.** The night below 70 degrees is as far from the paper as the pole or further, and the slow case, which passes, has the same cold night. The search of the last days for something at the pole looked at a part of a planet-wide shift.
- *Weak points:* Fig. 1 has only the 250 K line and warmer ones on the night side, so the -12.8 K is taken along the warmer half of the paper's night; a shift of the pattern counts as cold there. The 247 +- 3 for the slow night was my assumption. Added after the numbers: the paper's 250 K line there runs at
  longitude 180.2 and, near longitude 0, up to 1.3 degrees inside the dark half, where no sun falls; so the dark ground at the edge is about 250 K. The lowest air of Fig. 9a is colder than 250 K, by how much the lines do not show.
- C3 compares with a figure, not with a table; Figs. 6, 9a and 13a were read by eye.

**What this does to earlier results.** All fast and slow runs of item 1 since 13 December, also the tests of exchange, stirring depth and smoothing, were made with 980 Pa. They remain true for that planet. Whether they hold with 98 Pa is not known. The slow case's "MET" (238.5 K, inside the tolerance only) stands on the same number.

## 6. The run proposed (not started; needs a decision)

One thing changed: `[radiation] tau_q` 0.01001 -> **0.1001** (9.80616 / 98 Pa). It is a constant printed in the final paper, not a value sought to fit. **But ruling 6 of 2026-12-22 says that the case is not changed again whatever it shows**, so the coordinator or the owner has to decide. Information first; a verdict would need the full pair of section 6.2.

### 6.1 Information run, fast case
From the restart of day 4000 (`ms10_fast_paper_t21`, `ms10_fast_paper_t42`; the program accepts a changed physics key without a word, so the settings are compared by hand), 1000 days, the first 500 left out, then five blocks of 100 days. Smoothing, step and grid as in the control.

| grid | control | price (from measured rates: T21 9639 s for 4000 days on 2 threads; T42 1280 to 1990 s for 100 days on 4) |
|---|---|---|
| T21 | the T21 run, days 3500-4000 (ring 225.2 K, one block) | 0.7 h on 2 threads = 1.3 thread-hours |
| **T42** (counts) | `ms10_fast_polar_t42`, five blocks: ring 233.54 +- 0.78 K | 3.6 to 5.5 h on 4 threads = 14 to 22 thread-hours |

**Limits (ring's T_s at T42, changed less control, significant beyond 2.8 se of both):**
- **"The constant is the main cause"**: +5 K or more and significant, *and* the night below 70 degrees comes within 5 K of the lines of Fig. 1 (now -12.8).
- "a share": +2 K or more and significant, without the rest. "The wrong way": a significant cooling. Else "not shown".
- Beside it, no limit: night minimum ("not judged"), equatorial wind against -7.1 m/s, outgoing longwave against the final Fig. 1, planet's T_s. T21 is printed beside it and decides nothing.
- *If the pole stays cold though the rest of the night fits*, the miss is truly polar, and the grid (C2) is the next candidate.
- **Not read** if the largest Courant number passes 0.8 (a warmer planet has stronger winds), the closure passes 0.3 W/m2, the program ends non-zero, or T_s of the two halves of the last 500 days differs by more than 0.3 K. Stop if the planet's mean T_s passes 300 K (more vapour, more trapping: a runaway is possible with this formula; guess).
- **Added 2026-12-30, 23:32, by the coordinator, before the start and before any number:** in old runs the 0.3 K limit fails by weather alone in 7 % (T42) and 15 % (T21) of the windows. If ONLY this limit fails at T42, the run goes on **once** by 500 days (days 5000-5500) and those 500 days are read, with the same limits. If it fails again: "not read". T21 is not extended. The runner does this by itself; the reader names the window it used.
- Expected (guess): night warmer by about 10 K; the pole warmer, by how much I do not know.

### 6.2 If a verdict is wanted later
Fast and slow at T42 from the start, 4000 days, with everything the final version prints (98 Pa, slab 5 m, mixing ratio), criteria unchanged: about 15 h (fast, 4 threads) and 17 h (slow, 2 threads) by the runs of 23 December, 58 and 34 thread-hours. Not proposed now.

## 7. The information run, read once (2026-12-31)

Both grids ended on 31 Dec at 10:28, all 20 pieces without an error. Read once with `tools/item1_p98_read.py` as committed in 90202ca. **Information, no verdict**, also now that the case is corrected.
Closure 0.056 to 0.064 W/m2 at T42 and 0.008 to 0.016 at T21 (limit 0.3), largest Courant number 0.587 and 0.716 (limit 0.8).

**T42 (counts): steady (halves differ by 0.09 K). In the words of section 6.1: "the constant is the main cause".** Both conditions hold: ring +7.15 +- 1.70 K (at least +5, significant from 4.76), night below 70 degrees 4.3 K from the paper's lines (at most 5).

| T42, K unless said | 980 Pa (control, days 4000-4500) | 98 Pa (days 4500-5000) | paper |
|---|---|---|---|
| ring T_s, whole circle | 233.54 +- 0.78 | **240.68 +- 1.51** | 240 to 250 (no line beyond 80 degrees; the last one is 250) |
| night minimum, not judged | 226.7 | **234.0** | "does not fall below ~240" |
| night, mean | 240.2 | 248.7 | |
| less the lines of Fig. 1: night 0-40, 40-70, 70-80 | -12.7, -12.9, -10.0 | -2.6, -6.8, -1.0 | 0 |
| less the lines of Fig. 1: day below 70, 70-80 | -7.6, -5.7 | -4.6, +0.1 | 0 |
| planet's T_s | 259.6 | 265.9 | |
| outgoing longwave, ring, W/m2 | 150.6 | 166.8 | below 170 beyond about 80 degrees (final Fig. 1, by eye) |
| equatorial wind over the depth, m/s | 15.4 | 10.6 | -7.1 |
| *added after the reading, no limit:* equator less ring, whole circle | 27.9 +- 1.0 | **32.3 +- 1.1** | 19 to 29 (estimated) |
| *added:* equator less ring, night half | 8.4 +- 1.0 | 16.3 +- 1.3 | 3 to 13 (estimated) |
| *added:* day less night, latitudes 0-30, 30-60 | 64.9, 58.5 | 56.6, 54.2 | about 51, 53 (Fig. 15, by eye) |

- **T21: not read.** Its two halves differ by 0.39 K (limit 0.3), and by section 6.1 T21 is not extended. The control at T21 has ring 225.2 K and equator less ring 47.6 K.
- **What is left:** the night minimum stays below 240 K, and below the 237 K at which the criterion passes. The equatorial wind keeps the wrong sign. The contrast from equator to pole grew: the equator warmed by 11.6 K, more than the ring; it is now about 4 K warmer than the paper's (estimated).
- **The paper's equator is an estimate**: linear between the few lines of Fig. 1 that cross it, 268.6 K for the circle and 252.9 K at night. The same estimate made from our own map misses its true mean by 0.1 and 1.3 K. The range for the paper comes from its pole, 240 to 250 K.
- **Deviation, disclosed:** the added script (`tools/item1_p98_contrast.py`) first had no steadiness rule and printed T21 numbers with 98 Pa. They were seen, are used nowhere, and the script now refuses them.
- The first 500 days after the change are left out; days before 4000 ran with 980 Pa. A run from the start with 98 Pa has not been made, nor any slow run.

**What a judged run would need:** fast and slow at T42 from the start, 4000 days, last 500 averaged, criteria unchanged. Fast 12 to 15 h on 4 threads (this run: 1090 to 1325 s for 100 days), slow about 17 h on 2 threads (run of 23 December): side by side **about 17 h on 6 threads**, 80 to 95 thread-hours. Before its start the three open differences (slab 5 m, step 200 s, mixing ratio) need a decision; a 200 s step would take about 3 (fast) and 4.5 times (slow) as many steps.
