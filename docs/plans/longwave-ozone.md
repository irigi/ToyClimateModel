# One more attempt at the longwave formula, with the ozone heating: a design

## FINAL WORD (28 December 2026)
**Verdict: NOT PASSED, stopped at the entry. The tuning starts without this formula.** Rule frozen as 6fdcb37, both candidates read once, stop confirmed by the advisor. No third try; the unseen columns stay closed. Sections 1 to 10 are the design and the rule as they stood before the reading; section 11 is the result.

| | |
|---|---|
| **Missed, counted** | **E2:** with another draw of the practice columns one of the owner's rows would break in 46.1 % (B1, 75 terms) and 42.5 % (B2, 69 terms) of the cases; limit 15 %. It is the heat sent to the ground by moist air. **O2:** longwave heating by ozone at 7 hPa, +0.17 K/day globe, +0.19 tropics against RRTMG; limit 0.15; cause not known |
| **Cured** | The doubling of CO2 at high amounts: +0.71 to -0.29 W/m2 of 0.70. Both steps back on the 104 design columns. All 110 rows of the judging are met on the seen columns, for the first time |
| **What it cost** | More terms: 2.5 to 2.8 times today's step (estimate; the 54 terms measured 2.2), more still with ozone. The largest dry error grew inside its limit: out 4.3 to 7.1 of 8, down 6.3 to 7.0 of 12 W/m2, because errors that had cancelled no longer do |
| **Known weakness (K2)** | Thin, hot, very wet air above 50 hPa: 0.66 K/day rms, -0.65 at 0 to 5 hPa. Not touched by the attempt; cause unknown |
| **Changed rows, by name** | **K1:** the 104 design columns were no entry rows any more; "no worse than today's scheme, **or within the judging's own limit**" decided instead. **E2:** the 15 % is new. **P3 criterion 2 (M4):** same limit, 8 W/m2, but measured against line by line instead of RRTMG, for this attempt only, because line by line itself misses it against RRTMG (8.35). Never reached. None of them helped: the attempt fell on E2 and O2 |
| **Not tested** | O3 (a planet without ozone stays bit for bit): no ozone is in the program. No 3-D run, no Rust |
| **Worth keeping** | Ozone in sunlight: eight published bands at the real height agree with RRTMG within 0.11 K/day in all twelve rows of O1, nothing fitted (section 3). Offline only |
| **Net at the top** | not known: the single runs that would show it were never due |
| **Open road: choice D** | the published method with few terms: [`longwave-choice-d.md`](longwave-choice-d.md). A new form, the owner's decision |

**Where things are:** the tool `lw_ozone_why.py` and its output stay on the branch `longwave-ozone` (review: findings, not repaired), as does the three-line switch `co2_frozen` in `tools/lw_practice.py` (69acc02) that `lw_entry.py` needs. Outputs as they came in `longwave-ozone-entry/`. The tables of B1, B2, the 54 terms down to 116 K and ozone (`tools/lw_strengths_full54x.json`, `..._fullB1`, `..._fullB2`, `lw_strengths_ozone.json`, `lw_vapour_full54x`, `...B1`, `...B2`) are on the branch `longwave-ozone`, commit 7457dc3. The tools need the longwave tools of PR #184 and data that are not in the repository.

---

Owner's decision of 2026-12-28 (branch `coord-rulings-2026-12-26`, "OWNER'S DECISIONS after the investigation week", point 1): one more attempt at `lw_form = "few_band"`, the ozone heating repaired alongside it, a pass rule fixed beforehand, **end 25 January 2027**; not passed by then = the tuning starts without it. The unseen columns may be opened once for the judging, only if all practice rows are met first.
**This text is a design. No physics code, no 3-D run, no unseen column opened, no default, criterion, SPEC.md or `docs/tuning.md` changed.** The form is NOT PASSED. The rule in section 6 is a proposal; the coordinator freezes it. Question numbers 340-349.

## Questions, written before the answers
1. Which rows did the form miss, by how much, in which columns; cause of each miss: measured, likely or unknown?
2. What would the new attempt change, as little as possible? Choices with agent hours, gain, risk; one recommendation; or "no realistic chance".
3. Ozone: is the weak heating a shortwave fault, a longwave one, or both? Which repair, which published source, which test of its own? Planets without ozone, other stars; judged apart from the longwave?
4. Air below 150 K: what do the reference tables and the form need?
5. Speed: where does the factor 2.2 go, and what is realistic?
6. The pass rule for the whole attempt; every row tried on today's scheme; standing criteria that even a perfect scheme misses.
7. Calendar to 25 January, with stop points.

**Offline readings planned for this** (seen columns only, one thread, nothing fitted): the practice misses of the 54- and 64-term forms split by column, layer and spectral interval; today's sunlight heating with ozone against RRTMG on saved Earth columns, split into place and strength of the ozone.

---
# Answers

*Words:* **measured** = computed on 28 December on SEEN columns with the saved reference, or taken from a named record. **likely** = supported, not isolated. **unknown** = said so. The try-1 table repeats bit for bit (all rows equal `lw-practice-try1.txt`; one thread, 113 s).

## 1. The rows missed, their cause, the cure, and what the cure costs
54 = try 1, 64 = try 2. Values in W m-2 or K/day. "Seen" = columns drawn like the unseen ones; "104" = the columns the form was designed on, drawn to stretch it (many thin, hot or wet).

| row missed | limit | 54 | 64 | cause | cure in the new design | given up for it |
|---|---|---|---|---|---|---|
| CO2 1600 to 3200 ppm, moist tropical, top, seen (44 columns) | 0.70 | +0.711 | +0.681 met | **measured:** CO2 between 850 and 1080 cm-1 has one strength per interval: +0.35 and +0.55, all other intervals together -0.19 | three CO2 strengths there: **-0.40** | 14 terms more; see "what it uncovers" |
| the same on 40 of the 104, top / tropopause | 0.70 | +1.04 / +1.09 | +1.00 / +1.04 | likely the same (not split by interval) | the same: met | the same |
| down at the ground, vapour 20-40 kg m-2, seen / warm | 1.515 | -1.30 / -0.95, near the line | **-1.77 / -1.54** | **measured where** (54 terms): 850-1250 gives -2.1, 1250-1450 +0.9. **Why, likely:** each vapour class has its strength fitted at optical depth one, too weak where the class is thin. Taking the plain mean strength instead swings the row to +1.84 | one vapour class more in 850-1250 (not computed) | terms |
| cooling above 50 hPa, the 104, rms | 0.5 | 0.66 | 0.62 | **measured where:** columns 33 and 32 (0.3 bar, 310 K, vapour 5.2 and 2.6 % above 50 hPa) carry 60 % of the squares. **Why: unknown** | **none** | - |
| the same, mean of 0-5 hPa | 0.5 | -0.65 | -0.63 | **measured:** too weak in all kinds of air (dry -0.43, wettest group -2.05). The single slant of the rays (1.66) explains 0.1 of it: four angles give -0.55. **The rest: unknown** | **none** | - |

- **The last two rows are not cured by this design.** They are met on the seen columns (rms 0.36, mean -0.31 of 0.5; 64 terms 0.34 and -0.31), and the seen columns are drawn like the unseen ones. So they stood against the judging only because the entry rows were stricter than the judging. That is question 341, and it is not mine to decide.
- **A row that would have failed later, not in the practice:** the unseen columns `held` 14 and 19 lie in the hot dry CO2 corner (known from their inputs, plan 10.23). There the 54 terms send up to 31 W m-2 too much to the ground (column 73 of the 104, limit 12); about 35 of it comes from the same single CO2 strength in 850-1250.
- **What the cure uncovers (measured, the main finding of this design).** With three CO2 strengths in 850-1250 the dry seen columns get *worse*: largest error of outgoing longwave 4.3 to **9.3** (limit 8), down 6.3 to **13.4** (limit 12), in column `held` 30 (1.4 bar, 314 K, 1600 ppm). The window itself is then nearly right there (-0.5, -0.6, -0.6). What shows is 500-580 and 760-850 with **-4.8 and -4.7**, until now hidden by an error of the other sign in the window. So the 54 terms owe part of their good dry rows to two errors that cancel.

**Variants read today** (8 variants of the 54 terms: 6 through all rows, 2 by interval only; seen columns and the 104; throw-away scripts, no code review):

| variant | rows missed | what happens |
|---|---|---|
| 54 terms as recorded | 5 | the table above |
| two angles / four angles in place of 1.66 | 5 / 6 | part 4 on the 104 to 0.59 / 0.58 and -0.56 / -0.55, still missed; no other gain |
| two CO2 strengths in 850-1250 (three ways: cut by hand with two angles and another line model (HITRAN lines without coupling and continuum); cut by hand; cut from spectra) | 7 to 10 | the doubling swings to -0.6 to -1.0; dry largest and down 20-40 missed |
| **three CO2 strengths, cuts from spectra alone** | **4** (5 after the review, section 10) | the doubling row is cured everywhere; dry largest missed as above; down 20-40 at -1.494 of 1.515, with the repaired emission -1.526: missed |
| plain mean vapour strength in 850-1250, with one and with two CO2 strengths (by interval only) | - | down 20-40 +1.84 / +1.37, over 40 +4.52 / +4.19: far too much |

*The exact tests are not counted here:* one of them compares with the frozen CO2 table, so every variant fails it by design.

## 2. What the new attempt changes
| choice | terms | agent hours (own work) + machine | gain | risk |
|---|---|---|---|---|
| A. judge the 54 terms unchanged | 54 | below 1 | none; it misses one entry row by 0.011 | not allowed by the owner's condition; and `held` 14, 19 would probably fail part 1 |
| **B. more strengths where one strength must stand for a wide range, and nowhere else** | **about 75, cap 80** | **3 to 4 + some hours of tables on one thread (guess)** | cures the doubling and the hot dry corner by their cause; the window's vapour likely | errors that cancelled may show elsewhere (it happened today); slower |
| C. only three CO2 strengths in 850-1250 | 68 | 1 to 2 | the doubling row | **measured: misses three owner's rows on the seen columns (section 10).** Ruled out |
| D. a new form by the published method that serves the whole spectrum with few terms (Hogan & Matricardi 2022, doi:10.1029/2022MS003033; 16 to 32 terms) | 32 | 10 to 20 + unknown | the only way seen here to be right and fast together | a new form with new practice, new Rust; the published sets are made for the Earth's air. Not before 25 January |
| E. no attempt | - | 0 | the tuning starts now | Ben 1 stays 5 K too warm, the high air 12 K too warm at 20 hPa |

**Recommendation: B, with a hard first stop on 4 January.** My chance that B passes everything by 25 January: **about one in three (a guess).** It is worth a week because the main cause is now known by interval, and because a stop on 4 January costs little.

**B in full** (nothing else changes: vapour, continuum, N2-N2, angle 1.66, solver as in the 54 terms):
1. 850-980 and 980-1080: three CO2 strengths each, three vapour classes (now one and two). 1080-1250: two CO2 strengths (now one), three vapour classes as now.
2. 500-580 and 760-850: the largest CO2 class, 86 to 90 % of the interval, is cut in two.
3. **Chosen on 28 December at 17:48, before the freeze, no column read (commit de83339, `tools/lw_b_cuts.py`, `lw_b_cuts.json`):** CO2 850-980 and 980-1080 at 10 % and 50 % (error of the transmission 1.39 to 0.18 and 1.13 to 0.16 W m-2 rms), 1080-1250 at 10 % (0.52 to 0.13); largest class of 500-580 and 760-850 at 40 % of it (1.44 to 0.24, 1.07 to 0.20). Vapour for B1 from the list of 24 December (`lw-vapour-choice.txt`): 5 and 20 %, 10 and 30 %, 10 and 40 %; B2 as the 54 terms. That makes 75 and 69 terms. In 850-1250 a class emits by its share of the Planck function at the air's temperature, not by its share of the points (found by the code review). **All cuts are chosen from the spectra alone,** by the error of the transmission over paths of 0.25 to 16 times 400 ppm at three levels. No column is read for it.
4. **Two candidates at most:** B1 as above; B2 the same with the window's third vapour class left out (about 69 terms). **No adjustment after a column has been read.** Of the candidates that meet every entry row, the one with fewer terms is taken. If one meets rows the other loses, both lists are printed; a candidate with any lost row is out.

*Estimate for B1, from today's numbers by interval, not computed:* dry largest in `held` 30: outgoing about 5.6 of 8, down about 4 of 12; down 20-40 between 0 and -1.2 of 1.515. *What I do not know:* what else the change in 500-850 uncovers. That is the most likely way to fail.
**What B gives up:** speed (section 5), and the wish to be right in thin, hot, very wet air above 50 hPa.

## 3. Ozone
**The fault is mostly in the sunlight, and it has two halves: the place and the strength. The longwave part is missing altogether.** Measured on 2048 saved T21 columns, year mean, K/day; direct beam and light sent back by the ground only:

| hPa | 2.4 | 7.2 | 13.6 | 23 | 36 | 52 | 68 | 98 |
|---|---|---|---|---|---|---|---|---|
| RRTMG, sunlight by ozone | 7.07 | 2.74 | 1.73 | 1.00 | 0.55 | 0.30 | 0.16 | 0.07 |
| today's scheme | 0.07 | 0.45 | 0.77 | 0.88 | 0.79 | 0.63 | 0.48 | 0.30 |
| one strength, ozone where it really is | 1.39 | 1.91 | 1.76 | 1.23 | 0.74 | 0.42 | 0.23 | 0.11 |
| 8 published bands, ozone in today's one layer | 1.21 | 3.20 | 1.76 | 1.10 | 0.75 | 0.53 | 0.38 | 0.23 |
| **8 published bands, ozone where it really is** | **6.78** | **2.67** | **1.71** | **1.02** | **0.58** | **0.32** | **0.18** | **0.08** |
| RRTMG, *longwave* by ozone (absent in the model) | +0.10 | -0.27 | -0.47 | -0.12 | +0.27 | +0.39 | +0.31 | +0.19 |

- **Sunlight:** real ozone sits higher than our one layer at 64 hPa, and it stops ultraviolet light up to 5000 times as strongly as visible light. We have one weak strength. Each half alone repairs only a part. Together they agree with RRTMG within 0.3 K/day at 2.4 hPa and 0.07 below. **Nothing was fitted.**
- **Longwave:** the band at 9.6 um is switched off in our runs. It warms 36 to 100 hPa. At 7 to 14 hPa its sign hangs on the temperature: cooling in today's warm high air (table), warming in the colder high air of the information year (+0.2 to +0.3).
- **What it does to the cold high air: checked on the information year's own columns** (year 8, 4 dates a quarter of a year apart, 2048 columns, clear sky, K/day, globe; corrected after the code review):

| hPa | 7.2 | 13.6 | 23 | 36 | 52 | 98 |
|---|---|---|---|---|---|---|
| 54 terms less RRTMG, longwave without ozone | +0.10 | +0.01 | +0.02 | +0.03 | +0.06 | +0.06 |
| change by the ozone repair, sunlight alone | +2.25 | +0.97 | +0.16 | -0.20 | -0.30 | -0.22 |
| **change, sunlight and longwave** | **+2.46** | **+1.27** | **+0.53** | **+0.21** | **+0.08** | **-0.07** |
| as a temperature, each layer by itself | - | +38 K | **+14 K** | +6 K | **+2 K** | - |

  So the form's own cooling is right up there; what is missing is ozone. **The repair would take away most of the 19 K cold at 20 hPa and about a third of the 6 K at 50 hPa.** The temperatures are rough: each layer by itself, no answer of the winds, four dates. **Sunlight alone would make 50 hPa colder; both halves are needed.**
**Repair**
1. **Amount from the case:** ozone as a mixing ratio by pressure, optionally by latitude; **default none**. The same amount serves sunlight and longwave. Nothing for Earth is written in the program; Earth's profile stands in Earth's case. A planet without ozone gets none and stays bit for bit as today.
2. **Sunlight:** eight bands with strength and share of the starlight from Chou & Suarez 1999 (NASA/TM-1999-104606, vol. 15, Table 3 p. 9, band limits Table 1 p. 2; checked on the page image):

| band, um | share of sunlight | strength, per cm-atm |
|---|---|---|
| 0.175-0.225 | 0.00057 | 30.47 |
| 0.225-0.245 and 0.260-0.280 | 0.00367 | 187.24 |
| 0.245-0.260 | 0.00083 | 301.92 |
| 0.280-0.295 | 0.00417 | 42.83 |
| 0.295-0.310 | 0.00600 | 7.09 |
| 0.310-0.320 | 0.00556 | 1.25 |
| 0.320-0.400 | 0.05913 | 0.0345 |
| 0.400-0.700 | 0.39081 | 0.0572 |

3. **Other stars:** the share of each band is computed from the star's own spectrum, the strength is kept. *Checked today* with measured ozone cross sections (Serdyuchenko et al. 2014, doi:10.5194/amt-7-625-2014, 233 K): averaged under a 5772 K blackbody, the strengths agree with the table within 27 % in the ultraviolet bands (55 % in the first, where the data begin only at 0.213 um) and 2 to 11 % in the last two; for a 3000 K star they move by at most 8 %, except 0.32-0.40 um (half) and 0.40-0.70 um (+23 %). **The shares are the weak point:** a blackbody of 5772 K has 3 to 7 times the Sun's ultraviolet below 0.28 um, and real red stars differ far more. So a case with ozone needs a tabulated spectrum (`[star] spectrum` exists); with a blackbody the model warns.
4. **Longwave:** the band already sketched in the form (980-1080 cm-1), with the ozone of the case in place of its built-in layer. Its strengths need ozone's lines. **They are here since 28 December:** HITRAN2024 (Gordon et al. 2026, doi:10.1016/j.jqsrt.2026.109807), three isotopologues, 950 to 1200 cm-1, 67 152 lines, public download without login, in `out/lwfix/o3` (not in git), with the partition sums. HITRAN asks for citation of the edition and, where single data are used, of their sources; its page names no licence text. *Correction:* the first report said the download broke off. It was complete: the server announces one byte more per line than it sends, so the program reports an error; a second download in seven parts has the same lines.

**Apart from the longwave?** Offline yes, with rows of its own (section 6, O). In the model no two repairs start in one run: ozone alone on today's longwave, the form alone (the information year exists for the 54 terms), then both. **But ozone alone should not become a default:** today's longwave leaves 20 hPa 12 K too warm, and more ozone heating makes that worse. The two belong together.

## 4. Cold air below 150 K
- **Known:** the form's tables end at 150 K and hold the edge value. Coldest air: Earth year 145.0 K, 54 degree planet 148.6 K, Ben 1 137.1 K, there 1.08 % of the air. Holding the edge costs 0.005 K/day at 145 K (measured, `lw-info-reading.md`), so this is no cause of any missed row.
- **Reference:** its tables reach 130 K, 0.5 hPa and 13 bar. Enough for all three planets, but with only 7 K to spare on Ben 1.
- **Change:** two more temperatures in the form's tables, 133 and 116 K (same step of 17 K). The line data allow it; the reference gets one more temperature, 110 K. About 40 minutes on one thread (estimate).
- **Not known:** the vapour continuum so far down; there is hardly any vapour. N2-N2 is measured down to 70 K.
- **Outside the tables:** the edge is held, and the model prints per run the number of cells, their largest share of the air's mass and the coldest value (today it warns once). A row, not a wish: section 6, T.

## 5. Speed
- **Measured before** (T42, busy machine): 223 / 201 ms per step today, 466 / 465 ms with 54 terms at 4 threads (2.2 times), 2.28 times at 8. **That is about 4.7 ms per term** (my division).
- **Where it goes: counted in the code, not measured.** Per term and layer: three exponentials for the vapour strength, one for CO2, one or two for the passage of the heat. So probably more than half is finding the strengths, not the radiation itself. A profile was not possible (`perf` is locked on this machine); a timer in the program is the first step of any speed work.
- **B:** about 565 ms, **2.5 to 2.8 times today** (estimate). At 57 minutes a year today that is about 2.5 hours; the target is 30 minutes.
- **Published ways to lose less:** (1) radiation less often (Hogan & Bozzo 2015, doi:10.1002/2015MS000455; Hogan & Hirahara 2016, doi:10.1002/2015GL066868); every second step would halve the extra cost; our own plan is `radiation-interval.md`, question 277 is open. (2) Fewer terms by the method of choice D. Strengths looked up less often than the heat is passed on is a programmer's trick, not a published one; it changes results and is not proposed.
- **Realistic by 25 January: 2.5 to 2.8 times, not faster.** The target of 30 minutes is **not** reachable with this form. Accuracy goes first by the owner's word, but the owner should know the price: question 343.

## 6. The rule, text to be frozen
**State: 28 December, with the advisor's decisions on 340 to 345 (17:43) and the three of the last look (19:22) worked in. FROZEN 28 December, 6fdcb37.**
**Order: E, K, O and T all met, then the judging, then the model. A missed counted row stops everything after it.** Candidates: B1, B2 (section 2), cuts in `tools/lw_b_cuts.json`, no adjustment after a column has been read. Of candidates that meet every counted row, the one with fewer terms is taken.

**E. Entry, seen `earth` + `held` columns**
- **E1, counted.** All rows of the judging with the judging's own limits: the owner's four parts and the additions A, A', B, D, E, F.
- **E2, counted.** The seen columns are redrawn 2000 times, each time all rows of the owner's four parts together: **at most 15 % of the draws may break any of them.** Between 15 and 25 % is no "nearly": the outcome is "stop, tune without it". Reasons (advisor): the seen columns have been read with eight more variants and flatter the candidate by an unknown amount, and the unseen ones keep their worth if they are not opened. *Known:* one row alone breaks in 20 % of the draws with 54 terms, in 59 % with 64. The tool draws part 2 only today; it is extended to all four parts and tried on the 54 terms before a candidate is read.
- **E3, printed.** The hot dry corner: dry columns above 300 K at 1600 ppm one by one, and column 73 of the 104. (Its largest error is counted in E1.)
- **E4, counted.** Polar columns of the 54 degree planet: outgoing, poles less equator within 2 W m-2; each region within 5 out and 5 down. *(Set with the 54-term numbers known: -0.6; +3.1, +3.6; +0.9, -2.1.)*
- **E5, counted.** Ben 1's saved air: out and down within 5 W m-2 of line by line. *(54 terms, known: +0.6, -0.5.)*

**K. The 104 design columns**
- Their rows no longer count as entry rows. *Said openly: this was changed after two forms had failed them; the judging never had them.*
- **K1, counted.** On every measure of the list `docs/plans/longwave-ozone-k1.txt` (71 measures, fixed now, nothing is sorted afterwards) the candidate is **no worse than TODAY'S scheme on the same columns, or within the judging's own limit for that measure.** Size of the error; for the ratio rows the distance from 1. Where the judging has no limit, "no worse than today's" stands alone; that holds for none of the 71.
  - Printed, not counted, also in the list: three measures the judging itself marks "not judged", because the reference cannot carry them (down in dry air, mean; down with vapour 3-5 and 5-10); five without a number for today's scheme (N2-N2, longwave ozone, "nothing baked in"); the 16 rows with a trace of vapour.
  - Printed beside the verdict: on how many measures the candidate is worse than today's scheme, and the largest step back.
  - *Said openly:* this wording was set after the numbers of the 54 terms had been seen, and before B1 or B2 were read. The 54 terms miss it in 2 measures (section 8).
- **K2, no verdict, but in the final word whatever it is:** "known weakness: thin, hot, very wet air above 50 hPa, cause unknown", with the numbers of the candidate (54 terms: rms 0.66 K/day, mean of 0-5 hPa -0.65; limits 0.5), also for the register.

**O. Ozone, offline, a verdict of its own**
- **O1, counted.** Sunlight heating at 7, 20 and 50 hPa within 0.15 K/day of RRTMG: globe, tropics, both poles. *(Set after the estimate had been seen.)*
- **O2, counted.** Longwave by ozone: outgoing within 2 W m-2 of RRTMG, heating at the three heights within 0.15 K/day.
- **O3, counted.** No ozone in the case: every file bit for bit as before. A 3000 K star: printed.
- Ozone is an input of the case, a mixing ratio by pressure and optionally latitude, **default none**. A case with ozone and only a blackbody star gets a warning.

**T. Tables, counted:** in air of 137 K the heating of the layer within 0.1 K/day of line by line. Printed: number of cells outside the tables, their largest share of the air, the coldest value.

**J. Judging, once.** On 8 January the owner is shown the entry result with the changed rows named (K, E2) and asked again in one sentence; the opening cannot be undone. Then the owner's four parts and the additions on the unseen columns, limits unchanged, with the tools rehearsed on the seen ones. No second candidate, no second look.

**M. In the model, only after J.** No two repairs in one run: ozone alone, form alone (Ben 1), then both on Earth.

**M1. Earth, T42, form and ozone together,** one year after one discarded; case, start and base are those of the information year (`docs/plans/lw-info-year.md`), today's scheme = its step 1, year 8. Read once with `tools/p5_rows.py`; energy rows as SPEC.md P4. The two right-hand columns are known (28 December).

| hard row of the Earth gate | limit | today, one year | 54 terms, one year | could -2.5 W m-2 at the top trip it without a fault of the form? | |
|---|---|---|---|---|---|
| global rain, mm/day | 2.4-3.4 | 3.28 | 3.28 | no: at most +0.06 (all of the air's extra loss paid by rain), margin 0.12. *From the gate run's 3.39 it could* | counted |
| rain by latitude, correlation | 0.85 | 0.926 | 0.906 | no | counted |
| tropical peak, mm/day | 5-9, 10 S-12 N | 7.4 at 7 | 6.7 at 7 | no | counted |
| subtropical minima | < 2.5 | 2.10 / 2.12 | 2.16 / 2.04 | no | counted |
| rain map, correlation | 0.60 | 0.795 | 0.788 | no | counted |
| 2 m temperature, land, rms K | 4.5 | 2.37 | 2.13 | no: the sea is held, land moved -0.5 K | counted |
| July less January: correlation; amplitude | 0.90; 0.75-1.3 | 0.961; 0.86 | 0.969; 0.93 | no | counted |
| sea-level pressure, two seasons | 0.60 | 0.91 / 0.95 | 0.91 / 0.95 | no | counted |
| winter jets at 200 hPa, m/s | 30-55 at 25-45 | 36.7, 44.7 | 40.5, 41.3 | no | counted |
| monsoon, mm/day | 3 | 12.6 | 15.0 | no | counted |
| climate zones, share of land | 0.60 | 0.71 | 0.74 | no | counted |
| named regions | all | all | all | no | counted |
| daily range, Sahara / sea, K | 10-22 / < 1.5 | 12.2 / 0.60 | 12.7 / 0.59 | no | counted |
| storm index G | 2.0 | 1.44 | 1.50 | no | counted |
| closure of energy, W m-2; of water, mm/day | 0.5; 1e-3 | 0.02; 5e-7 | 0.03; 6e-6 | no | counted |
| outgoing longwave, W m-2 | 228-250 | 240.5 | 241.8 | no: margin 9 | counted |
| cloud effect, sunlight; longwave | -30 to -60; 15 to 35 | -45.0; 23.2 | -46.0; 26.7 | no: margins 14 and 8 | counted |
| planetary albedo | 0.27-0.33 | 0.283 | 0.286 | no | counted |
| cloud cover | 0.5-0.75 | 0.561 | 0.563 | no | counted |
| net at the top, W m-2 | within 8 | +3.4 | +0.8 | not by -2.5 (margin 8.8 below). **But ozone pushes the other way,** by up to about +7 (question 22, before the high air answers): could be tripped upward | **printed, goes to the tuning.** Outside 8 the pair is not switched on before the tuning has brought it back. The Earth gate's own row "within 8" is unchanged and is judged there as before. The number goes into the final word, split into form and ozone if the single runs allow it |
| snow, February / August, million km2 | 35-58 / < 10 | **28.0, missed** | **33.7, missed** | today's scheme misses it | printed |
| cost, minutes a year | 30 | missed | missed | not a matter of heat | printed; M3 counts |
| *tuning marks, no acceptance rows:* net within 3 of CERES (N1); cloud part of the sunlight error no larger than before (H2) | | | | **yes:** kept sunlight fell by 1.2 through clouds | printed |

- **High air, harm rows and no targets** (SPEC.md 9.7 stands). *Set with the estimate for the repaired model known, about 5 K off at 20 hPa and 3.5 K at 50 hPa.*
  - **counted:** 100 hPa, global mean, no farther from ERA5 (204.7 K) than today's scheme: at most **4.1 K**.
  - **counted:** mean of the absolute errors at 20 and 50 hPa (221.1, 211.2 K): at most today's **8.0 K** (+11.9, +4.1). *54 terms without ozone: 12.3, would miss.*
  - printed singly: all three heights; coldest cell of the top layer at the summer poles.

**M2. Ben 1, form alone, no ozone, counted.** The settling rule for all planets (question 345): ten "years" of 60 orbits (366 days); trend of T_s below 0.02 K a year, its error printed; balance within 0.3 W m-2. **T_s of those ten years between 209.5 and 223.5 K.** Start: last state of the 54-term run (day 1830, 214.5 K), 366 days thrown away, 3660 days read; 4026 days in all.
  - *One repetition, fixed beforehand:* if the first ten "years" are not settled, once more ten "years" (3660 days) from their end, read alone. The range of T_s is judged on the piece that settled; both pieces are reported. **Never a third; none if the first settles.** Neither settled: M2 is not met.
  - *For this attempt only.* No other planet uses the repetition until the owner has decided on SPEC.md 9.5.2.
  - *Why:* a chance miss is possible. The 54-term run's yearly means of T_s differ by 0.1 K or less over three years; with a scatter of 0.1 K a trendless planet misses the trend limit in about 1 of 15 cases, with 0.2 K in more than 1 of 3 (my calculation).
**M3. Speed, counted:** at most **3.0 times** today's time per step, T42, radiation at every step, idle machine, 4 and 8 threads. Printed, not counted: the same with radiation at every second step (question 277).
**M4. SPEC.md's P3 criteria.** *For this attempt* criterion 2 is read **against line by line** on the same 378 columns, limit 8 W m-2 rms, out and down, counted; the number against RRTMG and the twelve hot wet columns are printed. SPEC.md's own text is the owner's. The other P3 criteria as they stand.

| criterion 2, rms, out / down | against RRTMG (SPEC.md) | without the twelve | **against line by line** | without the twelve |
|---|---|---|---|---|
| **today's scheme** | 3.60 / 6.71 | 3.39 / 6.75 | **8.73 / 6.83: missed by 0.73** | 7.45 / 6.93 |
| 54 terms | 9.79 / 5.88 | 8.06 / 5.97 | **2.96 / 2.78: met** | 2.98 / 2.76 |
| line by line | 8.35 / 5.73 | 5.83 / 5.79 | 0 | 0 |

  *What it means:* by the stricter reading today's default misses a criterion it was accepted on. Checked on 28 December by running the tool again: 8.73, as recorded; the miss is 0.73 out, down it is met. **Without the twelve hot wet columns today's scheme meets it, 7.45 of 8.** *Which air:* no methane and no nitrous oxide on either side of the form's number; today's constants hold both gases, which makes part of its 8.73 (how much was not computed here).

**The final word of the attempt, whatever it is, contains:** the verdict; K2 with its numbers; every changed row by name; the net at the top, with the share of the form and of the ozone if the single runs allow it; and **the open road: choice D, a new form with few terms for the whole spectrum by the published method (Hogan & Matricardi 2022, doi:10.1029/2022MS003033), the only way named here to be right and fast together.** If the form fails, ozone alone stays off and its code is kept; whether ozone with today's longwave is ever wanted is then a question for the owner, with the 20 hPa number.

**Every counted row tried on known forms**

| row | today's scheme | 54 terms |
|---|---|---|
| E1 dry air (outgoing rms of 3, largest of 8; down rms of 5, largest of 12) | 25.1, 113; 25.9, 75: **missed** | 1.0, 4.3; 1.5, 6.3: met |
| E1 moist air | met by definition | met, two rows near the line |
| E1 CO2 warming, tropopause, 400 to 800 ppm, of 0.5 | +8.0: **missed** | met |
| E1 cooling above 50 hPa, rms and 0-5 hPa mean of 0.5 | 2.23, -1.66: **missed** | 0.36, -0.31: met |
| E1 additions | several **missed** | **missed: +0.711 of 0.70** |
| E2, at most 15 % | not meaningful (rows already missed) | **missed: 20 % by one row alone** |
| E4 | -4.3; -10.3, -6.0 out: **missed** | met |
| E5 | +22.8 / +35.1 on the one cell recorded: **missed** | met |
| K1, 71 measures | met by definition | **missed in 2** (section 8) |
| O1 | -2.3 at 7 hPa, +0.3 at 52: **missed** | not part of the form |
| O2 | no ozone in the longwave: **missed** | sketch only, open |
| O3 | met | met |
| T | open | open |
| M1 rows above | met but for snow and cost | the same |
| M1 high air: 100 hPa; 20 and 50 | met by definition | 0.5 met; 12.3: **missed** without ozone |
| M2 | 228.3 K: **missed** | 214.5 K inside; too short, not judged |
| M3 | 1 | 2.2: met |
| M4, criterion 2 | **missed** | met |

## 7. Calendar (own work and machine time; one thread offline)
| date | what | if not |
|---|---|---|
| Mon 28 Dec | **done:** ozone lines, cuts from spectra, tools | |
| **Wed 30 Dec, midday** | rule frozen after the advisor's last look | each day of waiting moves everything |
| Sat 2 Jan | tables of B1 and B2 down to 116 K; margin tool for all four parts, tried on the 54 terms; ozone strengths of the 9.6 um band | |
| **Mon 4 Jan: STOP 1** | E, K, O, T read, once per candidate | **a counted row missed by both: "stop, tune without it"**, written that day |
| **Fri 8 Jan** | rehearsal of the judging on seen columns; **the owner is shown the entry result, changed rows named, and asked for the opening** in one sentence. Shown by name as the row most likely to decide: **"down at the ground, vapour 20-40 kg m-2"** (owner's part 2, limit 1.515) with its margin on the seen columns; 54 terms -1.297, margin 0.22; it misses its limit in 20 % of the draws | no word by 11 Jan: remind |
| **Tue 12 Jan: STOP 2** | the judging | **missed: "stop, tune without it".** No third try |
| Fri 15 Jan | form and ozone in the Rust code against the Python form; unit tests; timing of Ben 1 and Earth | |
| Fri 15 to Mon 18 Jan | **Ben 1: 4026 days, about 21 h at 2 threads** (below) | over 24 h by the timing: owner's word first |
| Sat 16 to Tue 19 Jan | Earth: ozone alone (about 3 h), both (about 8 h), 6 threads | |
| Tue 19 to Thu 21 Jan | reserve; Ben 1 once more if not settled (about 19 h) | |
| **Fri 22 Jan: STOP 3** | M read | missed: "stop, tune without it" |
| **Mon 25 Jan** | last day | **not passed by then: the tuning starts without it.** Only the owner moves this date |

**Ben 1's hours (estimate from measured runs).** 54 terms, T21, 2 threads, busy machine: 1098 days in 15 390 s and 732 days in 9 689 s, so 13.2 to 14.0 s a day. Today's scheme needs about 3 s a day at 2 threads (2 204 s for 1098 days at 3 threads, scaled), so about 0.2 s per term and day; 75 terms about 18.5 s a day. **4026 days: about 21 h; 54 terms would need 15 to 16 h.** With 4 threads perhaps 11 to 13 h (not measured). **A single run stays below 24 h, but not by much: with 2 threads on a crowded machine it can pass it.** So 4 threads are asked for. It fits before 22 January, also with one repetition, if the judging is on 12 January.

The other repairs (smoothing, made energy, mixing) do not wait for any of this.

## 8. Questions, all decided on 28 December
Decisions of the advisor in the owner's place, 17:43: **340** line by line for this attempt; SPEC.md's text goes to the owner. **341** the 104 do not count as entry rows; K1 and K2 instead. **342** harm rows, 100 hPa and 20 with 50 hPa together. **343** 3.0 times. **344** yes. **345** ten "years".

**Last look, 19:22, three points decided:**
1. **K1:** "no worse than today's scheme, or within the judging's own limit for that measure"; what the reference cannot carry is printed. Checked on the 54 terms: worse than today's scheme in 3 of the 71 counted measures, **missed in 2**, largest step back 0.57:

| measure on the 104 | today | 54 terms | the judging's limit | |
|---|---|---|---|---|
| CO2 1600 to 3200 ppm, moist tropical, top | +0.60 | +1.04 | 0.70 | **missed** |
| the same, tropopause | +0.51 | +1.09 | 0.70 | **missed** |
| CO2 200 to 400 ppm, moist tropical, top | +0.01 | +0.09 | 0.70 | within the limit; today's scheme is right there by chance |
| *printed only:* down at the ground, vapour 5-10 kg m-2, mean | +1.39 | -2.11 | 2.39 | error of the reference 3.4 |

   *Correction:* the earlier text gave that error as 1.5. That is the value for one moist column of up to 1.1 bar; the five columns of this row include denser ones, and together it is 3.4.
2. **Net at the top (M1):** printed. *Why not counted:* the -2.5 of the form cannot trip it, but perhaps the ozone, which holds back heat the tuning has not seen.
3. **M2:** one repetition of ten "years", for this attempt.

## 9. Measured, estimated, guessed
- **Measured today, seen columns:** the misses by interval and column; the eight variants; ozone sunlight; ozone strengths for two stars. Output: `longwave-ozone-readings.txt`; tools `lw_variants.py`, `lw_b_cuts.py`, `ozone_sunlight.py`, reviewed on 28 December; what changed by the review stands in section 10. The unseen columns were not opened.
- **From records:** Earth year, Ben 1, 54 degree planet, speed, P3.
- **Estimated:** every number for B itself, the cost, the hours. **Guessed:** the chance of one in three.
- **Used up:** the seen columns have now been read with eight more variants. They say less about the unseen ones than before; the margin E2 does not see this.

## 10. Do the numbers repeat? (28 December, evening; tools tidied and reviewed)
Every reading of the first report was run again with the tidied tools (`lw_variants.py`, `ozone_sunlight.py`).
- **Repeated digit for digit:** the seven tables of practice rows (all rows), all errors by interval, the dry columns, the misses above 50 hPa, the cuts of the variants, the ozone heating by layer with eight bands, the strengths under two stars. P3 criterion 2 as recorded on 25 December.
- **Changed, with reason:**

| what | first | now | why |
|---|---|---|---|
| one ozone strength at the real place, 2.4 / 7.2 / 13.6 hPa, K/day | 1.23 / 1.70 / 1.56 | 1.39 / 1.91 / 1.76 | share of the light 0.466 was too small; 0.525 repeats the model's own column heating (9.73 against 9.71 W m-2). The conclusion stands |
| ozone repair on the information year, 23 / 52 hPa, K/day | +0.52 / +0.07 | +0.53 / +0.08 | review: the three dates held the same season twice; now four seasons. In K: +14 as before, +2.4 for +2.2 |
| form less RRTMG at 23 / 98 hPa | +0.03 / +0.07 | +0.02 / +0.06 | review: methane and nitrous oxide were not the same on both sides |
| three CO2 strengths, down 20-40 | -1.494, met | **-1.526, missed (1.515)** | review: a CO2 class emitted by its share of the points; now by its share of the Planck function |
| the same variant, dry largest, down; row 1 of section 1 | 13.4; -0.401 | 13.7; -0.402 | the same |
| two CO2 strengths, down 20-40 | -1.790 | -1.808 | the same; missed before and now |

- **Named wrongly before:** the variant "without CO2 continuum" used another line model altogether (HITRAN lines, no coupling, no continuum).
- **So variant C misses three owner's rows, not two.** Nothing in the choice of B hangs on the changed numbers; it is one more sign that the row "down 20-40" has no room, and B needs its third vapour class.
- *Code review (medium):* six findings, all repaired: the two above, the wrong gases, an abort of the variants with other slants, a cache that could keep old cuts, the wrong name.


## 11. The entry rows, read once on 28 December, 20:50 to 21:05 (rule 6fdcb37; tools and tables 7457dc3)
**Both candidates miss counted rows: E2 and O2. By the order of section 6 everything stops here.** The unseen columns were not opened; nothing was adjusted. Output as it came: `longwave-ozone-entry/`.

| row | limit | 54 terms (trial of the tools) | **B1, 75 terms** | **B2, 69 terms** |
|---|---|---|---|---|
| E1, all rows of the judging, seen columns | none missed | 1 missed (+0.711 of 0.70) | **met** | **met** |
| **E2, draws in which any owner's row breaks** | 15 % | 32.9 % | **46.1 %, MISSED** | **42.5 %, MISSED** |
| - down at the ground, vapour 20-40: value (limit 1.515); breaks alone | | -1.297; 20.8 % | -0.914; 1.9 % | -1.449; 33.1 % |
| - down at the ground, vapour above 40: value (limit 2.083); breaks alone | | +1.517; 14.1 % | +2.013; 43.9 % | +1.424; 11.3 % |
| K1, measures missed of 71; worse than today's scheme; largest step back | 0 | 2; 3; 0.57 | **0; 1; 0.03, met** | **0; 1; 0.02, met** |
| K2, no verdict: thin, hot, very wet air above 50 hPa, rms; 0-5 hPa mean, K/day | (0.5) | 0.662; -0.649 | 0.663; -0.650 | 0.663; -0.650 |
| E4, 54 degree planet: poles less equator; poles out, down; equator out, down | 2; 5 | -0.55; +3.1, +0.9; +3.6, -2.1 | -0.64; +3.0, +1.3; +3.6, -1.8: met | -0.52; +3.2, +0.8; +3.7, -2.3: met |
| E5, Ben 1's saved air, out, down | 5 | +0.61, -0.48 | +0.63, -0.45: met | the same: met |
| O1, sunlight by ozone, largest of 12 | 0.15 | - | -0.105: met (hangs on no candidate) | |
| **O2, longwave by ozone, 7 hPa, globe; tropics**; outgoing | 0.15; 2 | +0.169; +0.192; +0.34 | **+0.169; +0.192, MISSED**; +0.32 | **+0.170; +0.193, MISSED**; +0.31 |
| O3 | bit for bit | not tested: there is no ozone in the program yet | | |
| T, layers of 137 K on Ben 1, largest error | 0.1 | 0.004 | 0.004: met | 0.004: met |

- **What the attempt cured:** the doubling of CO2 at high amounts (+0.71 to -0.29), and both steps back on the 104. All rows of the judging are met on the seen columns, by both. *What got worse, inside its limit:* the largest dry error, out 4.3 to 7.1 of 8, down 6.3 to 7.0 of 12; the 54 terms owed part of their dry rows to errors that cancel.
- **Why it still stops:** the heat sent to the ground by moist air. Its two rows lie on opposite sides of zero (too little at 20-40, too much above 40), and the limits are narrow because they are today's error plus 1, and today's scheme errs there by only 0.51 and 1.08. The third vapour class moves both rows up by half a watt: it saves the first and spends the second. With 20 columns in each bin the draw decides. The two candidates break more often than the 54 terms.
- **O2, whose error? Not known. CORRECTED on 28 December, late evening.** The first text said here that the form agrees with ozone's own lines and the difference is therefore RRTMG's. **That is withdrawn.** The code review of the tool behind it (`tools/lw_ozone_why.py`) shows that it did not look at the error of O2: in its bare air, without vapour and CO2, the form lies 0.21 K/day *below* RRTMG at 7 hPa (-0.065 against +0.145), in row O2 0.19 *above* (tropics). It also compared one band of ours with all of RRTMG's ozone bands, and its lines shared our one temperature per layer. What is left: in bare air three classes and the lines, both with one temperature per layer, give nearly the same (-0.065, -0.069). The tool was neither mended nor run again. The row is missed all the same.
- **Set by me before the reading, not in the frozen text:** a draw's limit moves with the draw; rows the reference cannot carry on the full set are left out (down, dry mean; down, vapour 10-20); E5 on both saved states; T on the eight cells with the coldest layers; ozone in three classes (fewest with an error below 0.25 W m-2). O2 had been seen to fail in the trial with the 54 terms, before B1 and B2 were read; it was left as it was.
- **With ozone in the case** the terms grow from 75 to 93 and from 69 to 81, because each ozone class multiplies the terms of 980-1080. That would have cost speed as well (M3).
- *Code review (medium) before the reading:* six findings. Five repaired (rounded numbers in K1; molar mass of nitrogen for E5; a late crash without $TAB; the exact test for old files; ozone's weak part above 1080 cm-1 now exact at 300 Dobson units). The sixth stands: the judging tool itself cannot build B1 or B2 without a starter and a new freeze list. That work is needed only if a judging is ever ordered.
- **The open road** (section 6, final word): choice D, a new form with few terms for the whole spectrum by the published method (Hogan & Matricardi 2022, doi:10.1029/2022MS003033).
