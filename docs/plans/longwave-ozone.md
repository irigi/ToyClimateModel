# One more attempt at the longwave formula, with the ozone heating: a design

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
| two CO2 strengths in 850-1250 (three ways: cut by hand with two angles and no CO2 continuum; cut by hand; cut from spectra) | 7 to 10 | the doubling swings to -0.6 to -1.0; dry largest and down 20-40 missed |
| **three CO2 strengths, cuts from spectra alone** | **4** | the doubling row is cured everywhere; dry largest missed as above; down 20-40 at -1.494 of 1.515 |
| plain mean vapour strength in 850-1250, with one and with two CO2 strengths (by interval only) | - | down 20-40 +1.84 / +1.37, over 40 +4.52 / +4.19: far too much |

*The exact tests are not counted here:* one of them compares with the frozen CO2 table, so every variant fails it by design.

## 2. What the new attempt changes
| choice | terms | agent hours (own work) + machine | gain | risk |
|---|---|---|---|---|
| A. judge the 54 terms unchanged | 54 | below 1 | none; it misses one entry row by 0.011 | not allowed by the owner's condition; and `held` 14, 19 would probably fail part 1 |
| **B. more strengths where one strength must stand for a wide range, and nowhere else** | **about 75, cap 80** | **3 to 4 + some hours of tables on one thread (guess)** | cures the doubling and the hot dry corner by their cause; the window's vapour likely | errors that cancelled may show elsewhere (it happened today); slower |
| C. only three CO2 strengths in 850-1250 | 68 | 1 to 2 | the doubling row | **measured: misses two owner's rows on the seen columns.** Ruled out |
| D. a new form by the published method that serves the whole spectrum with few terms (Hogan & Matricardi 2022, doi:10.1029/2022MS003033; 16 to 32 terms) | 32 | 10 to 20 + unknown | the only way seen here to be right and fast together | a new form with new practice, new Rust; the published sets are made for the Earth's air. Not before 25 January |
| E. no attempt | - | 0 | the tuning starts now | Ben 1 stays 5 K too warm, the high air 12 K too warm at 20 hPa |

**Recommendation: B, with a hard first stop on 4 January.** My chance that B passes everything by 25 January: **about one in three (a guess).** It is worth a week because the main cause is now known by interval, and because a stop on 4 January costs little.

**B in full** (nothing else changes: vapour, continuum, N2-N2, angle 1.66, solver as in the 54 terms):
1. 850-980 and 980-1080: three CO2 strengths each, three vapour classes (now one and two). 1080-1250: two CO2 strengths (now one), three vapour classes as now.
2. 500-580 and 760-850: the largest CO2 class, 86 to 90 % of the interval, is cut in two.
3. **All cuts are chosen from the spectra alone,** by the error of the transmission over paths of 0.25 to 16 times 400 ppm at three levels. No column is read for it. *Known already for the window at three strengths:* cuts at 10 % and 50 %.
4. **Two candidates at most:** B1 as above; B2 the same with the window's third vapour class left out (about 69 terms). **No adjustment after a column has been read.** Of the candidates that meet every entry row, the one with fewer terms is taken. If one meets rows the other loses, both lists are printed; a candidate with any lost row is out.

*Estimate for B1, from today's numbers by interval, not computed:* dry largest in `held` 30: outgoing about 5.6 of 8, down about 4 of 12; down 20-40 between 0 and -1.2 of 1.515. *What I do not know:* what else the change in 500-850 uncovers. That is the most likely way to fail.
**What B gives up:** speed (section 5), and the wish to be right in thin, hot, very wet air above 50 hPa.

## 3. Ozone
**The fault is mostly in the sunlight, and it has two halves: the place and the strength. The longwave part is missing altogether.** Measured on 2048 saved T21 columns, year mean, K/day; direct beam and light sent back by the ground only:

| hPa | 2.4 | 7.2 | 13.6 | 23 | 36 | 52 | 68 | 98 |
|---|---|---|---|---|---|---|---|---|
| RRTMG, sunlight by ozone | 7.07 | 2.74 | 1.73 | 1.00 | 0.55 | 0.30 | 0.16 | 0.07 |
| today's scheme | 0.07 | 0.45 | 0.77 | 0.88 | 0.79 | 0.63 | 0.48 | 0.30 |
| one strength, ozone where it really is | 1.23 | 1.70 | 1.56 | 1.09 | 0.66 | 0.38 | 0.21 | 0.10 |
| 8 published bands, ozone in today's one layer | 1.21 | 3.20 | 1.76 | 1.10 | 0.75 | 0.53 | 0.38 | 0.23 |
| **8 published bands, ozone where it really is** | **6.78** | **2.67** | **1.71** | **1.02** | **0.58** | **0.32** | **0.18** | **0.08** |
| RRTMG, *longwave* by ozone (absent in the model) | +0.10 | -0.27 | -0.47 | -0.12 | +0.27 | +0.39 | +0.31 | +0.19 |

- **Sunlight:** real ozone sits higher than our one layer at 64 hPa, and it stops ultraviolet light up to 5000 times as strongly as visible light. We have one weak strength. Each half alone repairs only a part. Together they agree with RRTMG within 0.3 K/day at 2.4 hPa and 0.07 below. **Nothing was fitted.**
- **Longwave:** the band at 9.6 um is switched off in our runs. It warms 36 to 100 hPa. At 7 to 14 hPa its sign hangs on the temperature: cooling in today's warm high air (table), warming in the colder high air of the information year (+0.2 to +0.3).
- **What it does to the cold high air: checked on the information year's own columns** (year 8, 3 dates, 1536 columns, clear sky, K/day, globe):

| hPa | 7.2 | 13.6 | 23 | 36 | 52 | 98 |
|---|---|---|---|---|---|---|
| 54 terms less RRTMG, longwave without ozone | +0.10 | +0.01 | +0.03 | +0.03 | +0.06 | +0.07 |
| change by the ozone repair, sunlight alone | +2.26 | +0.97 | +0.16 | -0.20 | -0.30 | -0.22 |
| **change, sunlight and longwave** | **+2.46** | **+1.27** | **+0.52** | **+0.20** | **+0.07** | **-0.07** |
| as a temperature, each layer by itself | - | +37 K | **+14 K** | +6 K | **+2 K** | - |

  So the form's own cooling is right up there; what is missing is ozone. **The repair would take away most of the 19 K cold at 20 hPa and about a third of the 6 K at 50 hPa.** The temperatures are rough: each layer by itself, no answer of the winds, three dates. **Sunlight alone would make 50 hPa colder; both halves are needed.**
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
4. **Longwave:** the band already sketched in the form (980-1080 cm-1), with the ozone of the case in place of its built-in layer. Its strengths need ozone's lines (HITRAN), which are not in our folders; today's download broke off.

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

## 6. Proposed pass rule (the coordinator freezes it)
**Order: E, O and T all met, then the judging, then the model. A missed row stops everything after it.**

**E. Entry, seen `earth` + `held` columns** (drawn like the unseen ones)
- E1. All rows of the judging, **with the judging's own limits:** the owner's four parts (dry air; moist air no worse than today; CO2 warming; cooling above 50 hPa) and the additions A, B, D, E, F. Unchanged.
- E2. **Margin for the unseen columns, as a number:** the seen columns are redrawn 2000 times (tool exists); **at most 25 % of the draws may break any of the owner's rows.** Reason: the opening happens once, and three in four is the least worth spending it on. For scale: row "down 20-40" alone breaks in 20 % of the draws with 54 terms and in 59 % with 64.
- E3. The hot dry corner: the seen dry columns above 300 K with 1600 ppm, largest error 8 / 12, printed one by one. Column 73 of the 104 is printed beside it, without a limit.
- E4. The 104 design columns: **all rows printed, none counts.** *This is a change of the practice rows of tries 1 and 2, not of an owner's condition. It must be decided knowingly: with them the 54, the 64 and probably B fail.* Question 341.
- E5. Polar columns of the 54 degree planet, offline: poles less equator within 2 W m-2, each region within 5 out and 5 down. *(Set with the 54-term numbers known: -0.6; +3.1 and +3.6 out; +0.9 and -2.1 down.)*
- E6. Ben 1's saved air, offline: out and down within 5 W m-2 of line by line. *(54 terms, known: +0.6 and -0.5.)*

**O. Ozone, offline, its own verdict**
- O1. Sunlight heating at 7, 20 and 50 hPa within 0.15 K/day of RRTMG, globe, tropics and both poles. *(The limit was set after the estimate above had been seen.)*
- O2. Longwave by ozone: outgoing within 2 W m-2, heating at the three heights within 0.15 K/day.
- O3. No ozone in the case: all files bit for bit as before. A 3000 K star: printed.

**T. Tables:** with air at 137 K the heating of the layer within 0.1 K/day of line by line; the count of cells outside printed.

**J. Judging, once, with the owner's word:** the owner's four parts and the additions on the unseen columns, limits unchanged, exactly the tools rehearsed on the seen ones. **No second candidate, no second look.**

**M. In the model, only after J**
- M1. Earth, T42, one year after one discarded, form and ozone together: the hard rows of the Earth gate as they stand. At 20, 50 and 100 hPa the global mean no farther from ERA5 (221.1, 211.2, 204.7 K) than today's scheme. The top layer at the summer pole: coldest cell printed, no limit.
- M2. Ben 1, form alone, no ozone: T_s between 209.5 and 223.5 K, and at most 1 W m-2 imbalance over the last year. **Hangs on the owner's open question how a short run is shown settled:** the range is judged in any case, and "settled" is printed by both rules.
- M3. Speed: measured on an idle machine at 4 and 8 threads, against the limit of question 343.
- M4. SPEC.md's P3 criteria as they stand. **Criterion 2 cannot be met honestly:** question 340.

**Every row tried on today's scheme**

| row | today | verdict |
|---|---|---|
| dry: outgoing rms 25.1 of 3; largest 113 of 8; down rms 25.9 of 5; largest 75 of 12 | | **missed** |
| moist air no worse than today | by definition | met |
| CO2 warming, 400 to 800 at the tropopause: +8.0 of 0.5 | | **missed** |
| cooling above 50 hPa: rms 2.23 of 0.5, 0-5 hPa -1.66 of 0.5 | | **missed** |
| additions: 200 to 400 ppm moist tropical +1.43 of 0.7; CO2 alone, effect on outgoing -9.3 of 2.8; vapour alone 13.2 of 7.0 | | **missed**; moist limit (F) met |
| E3 (largest 113 / 75 over all dry columns) | | **missed** |
| E5: poles -10.3, equator -6.0, difference -4.3 | | **missed** |
| E6: +22.8 / +35.1 on the one cell recorded | | **missed** |
| O1: -2.3 at 7 hPa, -0.1 at 23, +0.3 at 52 | | **missed** at two of three |
| O2: no ozone in the longwave | | **missed** |
| O3 | | met |
| T: not computed for today's scheme | | open |
| M1 at 20 / 50 / 100 hPa: +11.9 / +4.1 / -4.1 K | | met by definition; the 54-term year -18.9 / -5.7 / +0.5: **missed at 20 and 50** |
| M2: 228.3 K | | **missed**; 54 terms 215.2 K: met, trend -1.03 K a year |
| M4, criterion 2: 3.6 of 8 | | met |

**Rows even a perfect scheme cannot meet:** P3 criterion 2 (line by line 8.35 of 8). M1 at 50 hPa is the one I trust least: the estimate gives about -3.5 K of 4.1, and it judges the whole model, not the formula.

## 7. Calendar (my own work and machine time; one thread offline, six for the Earth year)
| date | what | if not |
|---|---|---|
| Wed 30 Dec | rule frozen, questions 340 and 341 answered | each day of waiting moves everything |
| Sat 2 Jan | cuts from spectra, tables of B1 and B2 down to 116 K; ozone lines | ozone lines not to be had: O2 falls, back to the coordinator |
| **Mon 4 Jan: STOP 1** | entry rows E, O1, T read, once per candidate | **a row missed by both: "stop, tune without it".** Written that day. The ozone work is kept, off by default |
| Fri 8 Jan | margin E2, rehearsal of the judging on seen columns; owner asked to open | no word by 11 Jan: remind; each week of waiting costs the reserve |
| **Tue 12 Jan: STOP 2** | the judging | **missed: "stop, tune without it".** No ladder, no third try |
| Fri 15 Jan | form and ozone in the Rust code, compared with the Python form; unit tests | a difference above 0.005 W m-2 is found first |
| Tue 19 Jan | Ben 1 (about a day, guess), ozone alone on Earth, then both on Earth (3 h a model year at 6 threads with 54 terms, more with 75) | |
| **Fri 22 Jan: STOP 3** | M read | missed: "stop, tune without it"; the rows go to the owner |
| **Mon 25 Jan** | last day, reserve of three days | **not passed by then: the tuning starts without it** |

The other repairs (smoothing, made energy, mixing) do not wait for any of this.

## 8. Questions
**340, for the owner, before the rule is frozen: a limit that the truth itself misses.** *In plain words:* SPEC.md asks that our longwave agree with a well known program, RRTMG, within 8 W m-2 on 378 test columns. We computed the same columns line by line, the most exact way there is, and **the exact answer misses the limit too: 8.35.** The reason is twelve hot, wet columns in which RRTMG leaves out part of the vapour's effect. Without those twelve the exact answer is at 5.8. Our 54-term form is at 9.0 to 9.8, today's scheme at 3.6, because it was fitted to RRTMG. So the better the form, the more it fails. *Choices:* (a) measure against line by line on the same columns, limit 8 kept; (b) RRTMG kept, the twelve columns printed but not counted; (c) as it stands: then this attempt cannot pass and should not start. *Recommended: (a).* It is stricter for today's scheme and asks for the truth instead of another program. **It changes an accepted criterion, so only the owner can say it.**

**341, for the owner:** may the 104 design columns be printed without counting in the entry (E4)? *For:* the judging never had them; they lie in thin, hot, wet air. *Against:* the rows were written as entry rows, and they are dropped after two forms had failed them. *Recommended: yes, said openly.* If no, I advise against the attempt.

**342, coordinator or advisor:** the high air on Earth. SPEC.md 9.7 says "no ozone; the stratosphere is too cold and not a target". Rows at 20, 50 and 100 hPa make it one. *Recommended:* M1 as written, with 20 hPa printed and not counted if the owner keeps that sentence.

**343, for the owner:** how slow may it be? *Proposed limit:* at most 3.0 times today's step with radiation at every step. The target of 30 minutes a year cannot be met with this form; radiation every second step (question 277) would bring it to about 1.9 times.

**344, coordinator:** ozone as an input of the case, default none, and the warning when a case with ozone has only a blackbody star. *Recommended: yes.*

**345, for the owner, already open:** how is a short run shown settled? Ben 1's row (M2) is written to stand without the answer.

## 9. Measured, estimated, guessed
- **Measured today, seen columns:** the misses by interval and column; the eight variants; ozone sunlight; ozone strengths for two stars. Output: `longwave-ozone-readings.txt`; the throw-away scripts are **not reviewed and not in the repository** (`/tmp/claude-1000/s/590967635820/scratchpad/lwo_*.py`). The unseen columns were not opened.
- **From records:** Earth year, Ben 1, 54 degree planet, speed, P3.
- **Estimated:** every number for B itself, the cost, the hours. **Guessed:** the chance of one in three.
- **Used up:** the seen columns have now been read with eight more variants. They say less about the unseen ones than before; the margin E2 does not see this.
