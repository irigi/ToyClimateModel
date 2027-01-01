# Our own longwave table: tried, read once, ended on 31 December 2026

**In plain words.** The model needs a formula for how air sends out and swallows heat radiation. Today's formula knows no ozone, is faulty at little CO2, and is weak in hot, moist air.
We tried to build one table for all planets out of a published one. Taking the gases apart and adding them one by one cured planets with a wet upper air and air without any absorber.
But over the moist Earth too much heat then came down to the ground, a little more than allowed. The rule fixed beforehand says that ends the attempt. Today's formula stays.

This page holds words and errors only. No table, no strengths and no coefficients are given here; the working branch and its raw output are kept locally.
Design, pass rule and calendar, written before any number: branch `longwave-table-design`. Questions 403, 407, 408, 422, 423, 426 to 429, 442, 444, 449.

## 1. What was tried
| step | what | result |
|---|---|---|
| A | the published RRTMGP table (128 terms) read offline as it is | good on most air; too much heat down in moist air: +4.4 W/m2 at 20-40 kg/m2 of vapour, +9.0 above 40 |
| B | the same with the newer water vapour continuum | moist Earth cured: +0.01 and +1.4 W/m2. Two faults left: wet upper air, and heat from air without any absorber |
| C1 | each gas adds its own absorption; vapour carried on above 99 hPa, where the table lacks it in 10 of its 16 bands | both faults cured, moist Earth beyond its limit again: **stop reached** |
| C2 to F | shrink to 32 or 48 terms, judge on new columns, build into the model | not started; no new columns were drawn |

**The judge** was line by line (HITRAN lines, MT_CKD 4.3); for ozone, RRTMG. **The rule** had seven parts, P1 to P7. C1's stop: no row that B met may grow in error by more than half of the room it had left.
The rule said 128 terms for C1. It was read with 826, because each term of one gas was paired with each term of the other in a band (question 427).

## 2. What failed
C1 was read once, on 31 December, on the columns also used for B. 736 numbers, none missing. Four were missed; three of them also lie beyond their own limit:

| row | at B | at C1 | limit | grown by | allowed |
|---|---|---|---|---|---|
| P1, moist Earth air, heat at the ground, mean, 20-40 kg/m2 [W/m2] | 0.01 | **1.55** | 1.51 | 1.54 | 0.75 |
| P1, moist Earth air, heat at the ground, mean, above 40 kg/m2 [W/m2] | 1.36 | **2.31** | 2.08 | 0.95 | 0.36 |
| P1, dry air, heat at the ground, largest error [W/m2] | 9.72 | 11.71 | 12 | 1.99 | 1.14 |
| P2, redrawn columns, share of draws with a broken row [%] | 6.4 | **82.0** | 15 | 75.6 | 4.3 |

P2 breaks because of the two moist rows above it.

**The test before it was missed twice.** On made-up air, C1's form was to differ from the full table by at most 1.0 W/m2 (rms), outgoing and at the ground:

| | outgoing | at the ground |
|---|---|---|
| first draw, 300 columns, as judged: **missed** | 1.21 | 2.08 |
| fresh draw, 322 columns, after the one repair allowed, as judged: **missed** | 1.17 | 1.66 |
| the same fresh draw after the slope was mended (section 5), information only | 0.81 | 1.66 |

C1 was read all the same by decision (question 429), because this test was a yardstick of the work and not a part of the rule. It pointed the right way: heat at the ground was the weak spot in both.

## 3. What held
- **Little CO2 (P3):** all 42 rows within their limits at each of 0, 10, 50, 100, 180, 280 and 348 ppm. At B three were missed at every amount. Outgoing heat at 348 ppm, rms: hot wet air (group `adiabat`) 9.27 at B, 2.68 at C1 (limit 5.54); the planet of item 4 6.56 and 1.62 (limit 2.82).
- **Air without any absorber:** 11.2 W/m2 of false heat at B, zero at C1.
- **Outgoing heat (P1):** every row met. Dry air, largest error 7.4 at B, 4.0 at C1 (limit 8). Moist Earth air, rms 1.05 and 1.20 (limit 5.48).
- **Doubling CO2:** every row met; the tightest one, 1600 to 3200 ppm in moist tropical air, went from 0.67 to 0.45 W/m2 (limit 0.70).
- **P4 to P7** (cooling high up without CO2, the 54 degree planet, Ben 1 and item 5's frozen planet, ozone): all met.

These are readings on columns seen before. No unseen column was opened, so none of this has been judged.

## 4. The cause, as far as it is known
**Known.** Between B and C1 three things changed: the vapour above 99 hPa, the way of adding the gases, and the false rest of empty air, which was dropped. That rest makes at most about 0.5 W/m2 (rms) on made-up air. The vapour aloft isn't it: above 7.3 hPa it changes the heat at the ground by at most 0.09 W/m2 on made-up air with Earth's vapour, and the dry row has no vapour at all.
What remains as the main cause is **the adding of the gases itself**; this is a conclusion by exclusion, not a proof. The published table sorts its terms anew for each mixture of two gases; C1 pairs them as if their lines lay independently.
On made-up air the largest differences to the full table at the ground were at 980-1080, 500-630 and 700-820 cm-1.

**Not known.** Which band makes the moist Earth rows grow; whether the pairing does it, or the taking apart of the mixtures; whether B's near zero at 20-40 kg/m2 was partly two errors that cancelled.
That happens in the published table: at 980-1080 cm-1 without ozone it sends down too much with much CO2 (rms 2.7 W/m2 on 16 made-up columns, C1's form 1.0), and this hides lacks at other wavelengths.

## 5. A fault of our own on the way: the slope
Vapour above 99 hPa was carried on with the slope each term has just below. In 18 places of the table, all at 160 to 220 K, that slope was noise of the sorting and up to eleven times steeper than a line can give. A trace of vapour became opaque there.
- *Why the test missed it:* it looked at 200 to 300 K, in the bands where the table has vapour aloft.
- *Found* by the code review before the reading. *Mended* by holding the slope between that of a line's centre (-1) and that of its wing (+1); nothing was fitted.
- *To be known when reading section 3:* the effect on made-up air (outgoing 1.17 to 0.81) was seen before it was decided to read the mended form. The form before it was never read.

## 6. Limits of what was shown
- The carried vapour was checked line by line on **one column** only. It holds down to **7.3 hPa**; at 2.4 hPa its effect on the cooling is 27 % too strong. That is all that is known up there.
- The layer rows above 7.3 hPa were met, but that doesn't show the vapour law there.
- At 1 bar one of the model's 26 layers lies beyond that range, at 0.3 bar four (3 % of the air).
- The table's temperatures end at 160 and 355 K, its pressure at 1.1 bar; beyond, the edge values were held.
- Table and judge come from one family (HITRAN lines, a continuum by the same group). Agreement is not an independent proof.

## 7. Licences, as written in the files
Read by us, not legal advice.

| source | where it stands | what it says |
|---|---|---|
| RRTMGP data v1.9.3 | file `LICENSE`; `CITATION.cff` | "BSD 3-Clause License. Copyright (c) 2015-2018, Atmospheric and Environmental Research and Regents of the University of Colorado."; "license: BSD-3-Clause" |
| Mlawer et al. 2024, the paper (doi:10.1029/2024JD041366) | first page | "Creative Commons Attribution-NonCommercial License [...] not used for commercial purposes" |
| its data, Zenodo 10909710 | licence entry of the record | "cc-by-4.0". The script inside carries the line "Property of Atmospheric and Environmental Research"; nothing was taken from it |
| MT_CKD 4.3 (judge only) | file `LICENSE.md` | "for scientific and research purposes only"; not to be put into "commercial software and data offered for sale without the express written consent of AER" |
| AER line files (used on our machine only) | head of each file | "for scientific and research purposes only"; not in a "commercial product offered for sale" |
| HITRAN lines, N2-N2, CO2-CO2 (judge only) | no licence text found in the files | asks for citation |

**In the repository from this attempt:** no table, no list of strengths, no coefficients, no figure of the papers. What stands there are errors of our own readings and, on the branch `longwave-table-design`, the plan, the rule and a program of our own that reads the published file.
Earlier longwave work was not looked through for this page.
*One exception, named for completeness:* the text of question 423 in the progress archive quotes a few single values of the water continuum for one band (and one beside it at a single wavelength).
The owner had allowed publishing the finished table, with values read from the paper and cited, under conditions (question 422). The table was never published, so that permission was never used.

## 8. Open work for whoever takes it up again
A new try is a **new line**: a new plan, its own rule written before its numbers, and the owner's word. This form is not repaired and not read again. What would help:
1. Find the band behind the moist Earth rows, on made-up air and line by line, before any plan.
2. Test ways to add gases that keep the mixtures' order where two strong gases overlap, at 500-820 and 980-1080 cm-1.
3. More columns between 1 and 7 hPa, line by line, before a vapour law is claimed there.
4. Tests on made-up air down to the coldest and thinnest air the table is meant for, against line by line and not only against the published table, which has errors of its own.
5. The unseen columns are still sealed. The columns used here have been read in all three steps and can only serve as practice.

## 9. The side piece of 31 December: the full table with vapour put back aloft. Ended, not passed
**In plain words.** The published table works well over the moist Earth but forgets most of the vapour high up. We put it back by a simple law, without taking the gases apart, and first tried it on invented air.
In very warm, thin air the law gave far too much. The rule written beforehand says that is a miss. No known column was read with it, nothing went into the model, and it ended there (questions 453 and 454).

**What was tried.** Stage B's table with two changes. In the 10 bands that lose vapour above 99 hPa, what vapour adds to the mixture just below was carried on upwards, with a constant slope for each term. The false rest of empty air was taken out.
**Judged** line by line on 180 invented columns; 100 more, like Earth's air, were compared with stage B. Form, limits and draw were fixed before any number.

**Met:** all exact tests, among them no heat from empty air and no step at 99 hPa. Of 50 further numbers 46.
- In hot, wet air the error in what the vapour aloft does to outgoing heat was halved, 1.11 to 0.56 W/m2.
- In Earth-like air the heat at the ground hardly moved: 0.03 W/m2 at most, limits 0.36 to 1.10.

**Missed:**
| air | quantity | here | limit | stage B |
|---|---|---|---|---|
| warm aloft | heating high up (below sigma 0.05), largest error, K/day | **58.9** | 10.8 | 13.1 |
| warm aloft | effect of the vapour aloft on outgoing heat, rms error, W/m2 | **1.51** | 1.21 (a fifth of the effect) | 0.42 |
| warm aloft | the same | **1.51** | 0.21 (half of stage B's error) | 0.42 |
| hot and wet | the same | **0.559** | 0.556 (half of stage B's error) | 1.11 |

*Note of 1 January 2027:* the 58.9 K/day lies above 0.5 hPa, where the judge itself held its absorption constant. Inside its range the largest miss is 32.5 K/day, still beyond the limit, so the verdict stands ([details](longwave-vapour-aloft-result.md)).

**Cause, as far as shown.** The constant slope is wrong high up. Where the table has vapour of its own aloft, the same law is right within about a quarter down to 9 hPa and up to three times too strong at 0.4 hPa. The largest heating error lies above 1 hPa.
**Not shown:** all of it. The thermal width of the lines, put in with textbook numbers, takes away only a part (58.9 to 21.8, 1.51 to 0.93). For the excess at wavenumbers above 1080 cm-1 no cause was found.
The one repair allowed was not used: no change tried met the limits even on the air it was looked for on.

**A fault of the rule, seen only afterwards:** "half of stage B's error" was almost out of reach. The bands below 630 cm-1, which the form doesn't touch, alone use up the whole limit in both groups. It was not changed after the fact.
The verdict doesn't hang on it: the first two misses in the table have other limits.

**What the hand-over can say**
- On practice columns, never on unseen ones, the full published table with the newer continuum is good for the moist Earth. It is 4 to 6 times too slow at T42 to be used as it is (estimate, `longwave-unshrunk-cost.md`).
- Planets with much vapour high up need vapour data above about 100 hPa. The published table lacks them in 10 of its 16 bands, and a law carried on from below doesn't replace them.

**What a later attempt needs first:** the vapour aloft computed line by line, over the temperatures and pressures the planets have, instead of a law carried on. Then its own rule, with limits checked against what the untouched bands already use up. And the owner's word.
