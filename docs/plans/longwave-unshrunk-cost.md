# What an unshrunk heat-radiation table would cost and need

31 December 2026, paper work, branch `longwave-unshrunk-cost`. Nothing was built into the model, nothing judged, no sealed column opened, no seen column read again.
The table line itself is ended (`longwave-table-result.md`, branch `longwave-table-record`). This page asks for nothing; a new attempt would be a new line with its own rule and the owner's word.
Marks: **[m]** measured, **[e]** estimated from measurements, **[g]** guessed. "Term" = one separate heat-radiation calculation per column.

## 1. Is the picture right?
**"The unshrunk form of stage B cured the moist Earth air; what failed was the adding of the gases (C1)": right on the first half, on practice columns only; the second half is likely, not proven; and it leaves out that stage B failed too, on other rows.**
- Stage B missed 3 of the 42 rows on air with little CO2, at every CO2 amount. These are planets with much vapour high up. It also missed "nothing baked in".
- The adding is blamed because the other suspects were ruled out. The band at fault was not found. Part of stage B's near-zero error may be errors that cancel.

## 2. In plain words
- **Time is the obstacle, not memory.** With stage B's 128 terms an Earth year on the fine grid takes about 7 to 11 hours instead of 1.8; C1's 826 terms take 20 to 29.
- The ended line's own limit was 2.3 times today's step. **No unshrunk form comes near it:** 4 to 6 times for 128 terms, 11 to 16 times for 826.
- On the coarse grid 128 terms take 1.4 to 1.9 hours a year instead of 0.4. That is usable for single runs, not for a tuning on both grids.
- The form that might meet every row, stage B with the vapour carried on aloft, **has never been computed.** That it works is a guess from two neighbours.
- It can't be ready, judged and tuned by 16 January.

## 3. Cost of the three forms
| 4 threads | today | stage B | B + vapour aloft | C1 |
|---|---|---|---|---|
| terms | at most 4 | 128 | 128 | 826 |
| table in memory, once per program | almost none | 17 MB [e] | 17 MB [e] | 4 MB [e] |
| one column, one thread, 26 layers, µs [m, see below] | 7 (6 bands) | 283 | 308 | 923 |
| added per T42 step, s [e] | – | 0.57 to 0.85 | 0.62 to 0.92 | 1.9 to 2.8 |
| **T42, hours per model year** (15 min step) | **1.8 [m]** | **7.3 to 10.1 [e]** | **7.8 to 10.8 [e]** | **20 to 29 [e]** |
| times today, T42 | 1 | 4.0 to 5.6 | 4.3 to 6.0 | 11 to 16 |
| **T21, hours per model year** (20 min step) | **0.4 [m]** | **1.4 to 1.9 [e]** | **1.5 to 2.1 [e]** | **3.8 to 5.5 [e]** |
| times today, T21 | 1 | 3.5 to 4.8 | 3.8 to 5.2 | 10 to 14 |

**Measured:** one small program of its own, one thread, nice 10, 56 seconds, 512 columns. It has the shape of the tables but **made-up numbers**, no table data. The best of 7 rounds is shown; the machine was busy (load 7 to 8), the median is up to 13 % higher.
It counts three passes per column as the Earth cases do: clear, cloudy, and once more for the split of the cloud effect (`cre_split`).
**From there to the model, estimated.** Low end: the loop as it is, shared perfectly by 4 threads. High end: times 1.5. That is what the 54 terms of the closed attempt cost in the model (+243 ms per T42 step on 4 threads, busy machine) against the same kind of work in this loop.
**Today's times, measured:** T42 6465 to 6870 s a year in tonight's start runs; T21 13 143 to 15 359 s per ten years of 360 days, two runs side by side.

**Ways to lose less**
- *Without the split of the cloud effect:* about 17 % (B) and 28 % (C1) of the added time [m in the loop]. The split between convective and layer cloud is then not written; the climate is the same.
- *A faster exponential:* a further 17 % (B + vapour) and 23 % (C1) [m in the loop, not in the model].
- *Radiation less often (question 243b), a separate matter:* every 4th step **failed** and is closed. Every 2nd step is **undecided**: no row failed, but one that has to be judged could not be. If it were allowed, about half of the added time would go: stage B then 4.6 to 6 h a year at T42 [e], still about 3 times today. Not counted above.

## 4. Stage B against every row already read (practice columns, read once on 30 December)
| | rows | result |
|---|---|---|
| **P1** Earth's rows | 110 | 107 met, 2 cannot be judged, **1 missed:** "nothing baked in", air without any absorber still sends up to 11.2 W/m² down, on the thickest columns |
| moist Earth air, heat to the ground | in P1 | met: +0.01 of 1.5 (20 to 40 kg/m² vapour), +1.4 of 2.1 (above 40) |
| nearest to a limit | in P1 | warming by 1600 to 3200 ppm in moist tropical air 0.67 of 0.70; dry air's largest error out 7.4 of 8, down 9.7 of 12 |
| **P2** redrawn columns | 1 | met, 6.4 % of 15 % |
| **P3** little CO2, line by line | 42 at each of 7 amounts | **3 missed at every amount** (next table) |
| **P4** cooling aloft without CO2 | 2 | met: 1.4 of 3.5 and 0.9 of 2.8 K/day |
| **P5** planet at 54° | | met: -0.6 of 2 W/m²; regions at most 1.7 of 5 |
| **P6** Ben 1, frozen planet | | met: at most 1.1 of 5 W/m²; coldest layers 0.008 of 0.1 K/day |
| **P7** ozone | | met: globe -0.02 of 2 W/m²; heating at most 0.04 of 0.15 K/day |

| P3's misses | without CO2 | at 348 ppm | limit |
|---|---|---|---|
| hot, wet columns (`adiabat`), outgoing, rms / largest, W/m² | 10.8 / 34.5 | 9.3 / 29.6 | 5.5 / 11.4 |
| item 4's air (`i4`), outgoing, rms / largest, W/m² | 5.7 / 10.0 | 6.6 / 10.6 | 2.8 / 6.2 |
| `adiabat`, heating near the ground, largest, K/day | 4.4 (4.2 to 4.4 over all amounts) | | 2.1 |

**What the carried vapour would change**
- *Read:* C1 carries it, and there all 42 rows were met at every amount (`adiabat` outgoing 2.7, `i4` 1.6 W/m² rms at 348 ppm). But C1 adds the gases in another way, so this is a hint for stage B, not a result.
- *Read:* on one column, line by line, the vapour aloft changes outgoing heat by 24.6 W/m²; with it carried 25.3, without 20.8. It holds down to 7.3 hPa; higher up it is not shown.
- *Not known:* the Earth rows. On dry Earth air little should change [g], but P1's narrow rows leave little room.
- "Nothing baked in" is not cured by it. That needs the table's leftover absorption taken out as well; C1 did so and met the row. On made-up air it moves the fluxes by 0.4 to 0.5 W/m² rms [m]; on Earth's rows its own share is unknown.

## 5. What is unknown, and the smallest set of steps
1. **Does the vapour fit into stage B's mixtures?** Above 99 hPa the table's sorting knows no vapour there. Added term by term it assumes that strong lines of both gases coincide, the kind of assumption C1 stumbled over. *Step:* write the form, test it on made-up air line by line, limits first.
2. **Does it still meet Earth's rows and P3?** *Step:* one reading of the seen columns, which have been read three times and are only practice now. Needs the owner's word.
3. **Does it hold on columns nobody has seen?** *Step:* the sealed columns, once, only if every practice row is met. No form of the table has been judged on them.
4. **What does it cost in the model?** *Step:* built in, off by default, single-column energy test, then 30 days timed on a quiet machine.
5. **Is a climate at 4 to 6 times the price wanted at all?** The owner's question. It comes first, for it needs none of the others.

If any of 1 to 3 fails, the line ends there. Shrinking stage B's own form without first taking the gases apart has not been tried; only a shrunk form could come under the 2.3 times.

## 6. Licences, as read by us, not legal advice
- The published table (RRTMGP data): BSD 3-Clause; it may be passed on with its notice.
- The newer vapour continuum: the paper is CC BY-NC, non-commercial; values read from it, with citation, were allowed by the owner under conditions (question 422), for the ended line. A new line should ask again.
- The judges (MT_CKD, AER's lines, HITRAN): research use, or no licence text found. They stay on our machine; nothing of them goes into the repository.

## 7. Days, and the calendar of 14 to 16 January
| | time | mark |
|---|---|---|
| rule, form, made-up air, one practice reading, sealed columns | 2 to 3 days with the checkpoints | g |
| built in, with tests and one timing | 1 day (4 to 8 h of work) | e |
| Earth tuned again (about 60 h for today's plan) at 4.3 to 6 times the price | **11 to 15 days of the machine, day and night** | e |
| planets with full radiation at T21: Hab 1 (today 7.6 h), item 7 (8.3 h each) | 29 to 43 h each; past the 24 h allowed for one run, so in pieces | e |

- **It does not fit.** Begun on 1 January it would be judged about 5 January and tuned about 16 to 20 January at the earliest, with nothing else running. The gate of 14 to 15 January already needs 56 to 71 of its 48 hours.
- Tests 1, 2 and 9 have their own simple radiation and would not be touched.
- **As a side piece without tuning** (coarse grid, one Earth year or one planet, information only) it would need steps 1 and 4 and about 4 days. An untuned Earth with it says little about the climate, only what the radiation changes.
- If nothing is done, the hand-over of 16 January names the longwave as the largest known fault, as decided.

## 8. Both sides
**For:** the best heat radiation measured in this project on moist Earth air. No shrinking, which is where accuracy could be lost. Its two failures have known causes. At T21 it is affordable for single runs, and could serve as a yardstick for a cheaper form.
**Against:** 4 to 6 times slower at T42, on top of a target of 30 minutes a year already missed. The needed form is untested, and both changes it needs touch the way gases are added. Practice columns are worn out. It would throw away the running tuning. Table and judge come from one family of data, so meeting the rows is not an independent proof.

## 9. Working with a slow, accurate radiation: general notes, tied to no form
*Added 31 December, after the vapour aloft was tried and missed (`longwave-table-result.md`, section 9). For any later radiation some 4 to 5 times slower. All hours are estimates: T21, 4 threads, 0.4 h a year today, 1.4 to 1.9 h with 128 terms.*

**In plain words.** A slow model answers slowly, so mistakes are found late. Three habits keep the loop short: coarse grid first, save where the climate doesn't change, and let the light radiation do the waiting.

1. **Planets at T21 first.** They need no tuning, and a year costs 1.4 to 1.9 h instead of 7 to 10 at T42. **Earth is tuned once and late,** when the radiation is final; each tuning would cost 11 to 15 days of the machine.
2. **The three savings,** as shares of the added time: cloud effect not split 17 % (climate unchanged); a faster exponential 17 % (rounding only, to be shown); radiation every 2nd step about half (**undecided, not allowed today**). The shares overlap and don't simply add up.
3. **Settle with today's radiation, then switch** to the accurate one for the last years:

| case (T21) | all years accurate | settled light, then 10 years left out + 10 read | saved |
|---|---|---|---|
| item 7, 23.5° (settles in 80 years) | 126-171 h | 60-70 h | about 55 % |
| item 7, 54° (30 years) | 56-76 h | 40-50 h | about 30 % |
| item 7, 60° and 90° (20 years) | 42-57 h each | 36-46 h | about 15-20 % |
| Hab 1; item 7 at 0° | never seen settled | not known | not known |
| Ben 1 (1 year left out, 10 read) | – | – | nothing |
| item 5 (runs until frozen or open) | – | **not used** | the radiation itself decides how it ends |

**Guards**
- **After the switch at least the first year is left out, longer where ground or ocean need it.** The 50 m ocean of item 7 needs 3 to 7 years to follow a change by two thirds (its heat content against 1 to 2 W/m² per degree), so ten years are left out above, not one.
- **How it is known:** not by the estimate but by the rule for "settled" (SPEC.md 9.5.2): trend below 0.02 K a year and balance within 0.3 W/m² over the years read. If that is missed, the run isn't settled, whatever was left out.
- **Ice, or two possible states:** the light radiation may choose the wrong one, and the switch then keeps it. Such cases, item 7 among them, need one check from a fresh start with the accurate radiation. That check costs a full run and can use up the saving of a single case.
- **The start state is named in every table:** which radiation settled it, how many years, how many were left out after the switch.
