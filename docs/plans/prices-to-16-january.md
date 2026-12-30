# Prices for the plan to 16 January: the planet tests, and a vegetation side line

30 December 2026, branch `prices-to-16-jan`. Records, code and run logs were read; nothing was built, no model was run, no field was opened. No criterion, default or rule is changed.
Marks: **[m]** measured in a run of ours, **[e]** estimated from measured speeds, **[g]** guessed. "Year" = 365 days. "Thread-hours" = hours × threads.

## In plain words
**Planet tests, 5 to 7 January, as information: they fit.** One round on the coarse grid takes 25 to 31 hours of the 72, about 28 to 35 with the two extra runs for the smoothing question. Two of the nine tests can't run at all: 4 (winds) and 6 (clouds under the star) use air without carbon dioxide, for which our heat formula has a known fault. Test 8 has no case yet and is only a record.

**The gate, 14 and 15 January: as planned it does not fit.** All tests that can run need 56 to 71 hours; there are 48. The cause is the finer grid for tests 1, 2 and 9. **Without test 2 it fits, just (30 to 37 hours), if nothing has to be repeated.**

**The way out:** tests 1, 2 and 9 use their papers' own simple radiation and have no clouds. Neither the cloud constants being tuned nor the new radiation table touches them. They can run days earlier, once you have said which smoothing counts and that the gate is judged. Then 14 and 15 January need only 15 to 19 hours.

**If the new table goes in on 8 January, the gate does not fit in those two days in any form:** the planets with full radiation must settle anew with it, and each run is 1.6 to 2 times slower.

**What even a perfect gate can't bring:** tests 4 and 6 are blocked, test 5 can end only as "sign right, size open", and 7 will probably miss its settling rule. So the gate would say how good the model is, not that the milestone is passed.

**Vegetation:** the scheme is built and in the main program, switched off. Its map passed once, on the old Earth, with too much forest and almost no desert. Six to ten hours of work and almost no machine time would prepare everything that must wait for the tuned Earth and would show early whether the repaired rain brings the deserts back. What can't be done without the big runs is the interesting question itself: whether a green and a bare Earth stay different.

---

# Price 1. The planet tests

## 1.1 Speeds used
| kind of run | speed | from | mark |
|---|---|---|---|
| simple ("gray") radiation, T21, 20 min step | 5.0 to 5.1 thread-seconds a day: 375 s per 300 days on 4 threads, two runs side by side; 7576 and 7681 s per 3000 days on 2 | `tcm-wt-physfix3/out/polar_air/done.txt` (28 Dec), `tcm-wt-physfix/out/bench/done.txt` | m |
| item 1, T21, 2 threads | 9639 s (fast), 9410 s (slow) per 4000 days | `tcm-wt-physfix3/out/item1_paper/done.txt` | m |
| gray, T42, 15 min step, 4 threads, two side by side | 2060 s per 300 days | `polar_air/done.txt` (pair R2, 12 h smoothing) | m |
| item 1, T42 | fast 52 413 s (4 threads, 10 min), slow 60 718 s (2 threads, 15 min) per 4000 days | `item1_paper/done.txt` | m |
| item 2, T42, **5 min** step, 4 threads | 71 593, 65 300, 85 522 s per 3000 days (1, 2, 4 times Earth's rotation) | run logs in `out/bench` | m |
| full radiation, 50 m ocean, T21, 4 threads, two side by side | 13 143 to 15 359 s per 3600 days, so **4.1 h per ten years** | `out/bench/item7_cont_done.txt` | m |
| item 5, T21, 4 threads | Sun 13 years 4.3 h, AD Leo 25 years 7.4 h | `tcm-wt-maps/out/info46/done.txt` | m |
| Ben 1, 2 threads | 3829 s per 1098 days | `bench/done.txt` | m |
| Hab 1, 4 threads | 27 454 s per 7320 days | `tcm-wt-maps/out/hab1/info.log` | m |

- **Three runs of 4 threads at once were not timed for these cases.** The machine has 8 real cores. Every total is therefore given twice: from the speeds as they are, and **with a quarter added** [g]. Single runs of the record varied more than that when others computed beside them (item 7: 8000 to 17 500 s for the same length).
- 12 h smoothing itself costs nothing measurable (T42 pair of 29 to 30 Dec: 2.4 h and 12 h within 0.6 % each year [m]). The cost of the other two repairs on planets is not known; on Earth it was not visible against the load.
- **The new radiation table** would make full-radiation runs 1.6 (32 terms) to 2 times (48) slower [e, `longwave-table-design.md`]. The gray runs don't use it.

## 1.2 What the frozen rule asks (SPEC.md 9.5.2, decided 28 December)
Ten whole "years" after the start-up, trend of the yearly mean T_s below 0.02 K a year, balance within 0.3 W/m² with growing ice counted; shorter runs are not judged; a miss may be repeated **once**, by ten more years. The start-up's length is not fixed there; it must be written before each run. Item 5 has its own end: frozen five years in a row, or open and settled, at most 49 years.

**What is known about settling (old settings) [m]:** items 1, 2, 9 have 1 m of water and settle within the first years. Item 7: 60° and 90° at year 20, 54° at year 30, 23.5° only at year 80, 0° not in 50. Hab 1 not after 20 years (−0.073 K a year). Ben 1 has never been run for ten years.

## 1.3 (a) All tests once at T21, information, 5 to 7 January
| item | cases | length | threads | hours each | thread-hours | mark |
|---|---|---|---|---|---|---|
| 1 | fast, slow | 1 + 10 years | 2 | 2.7; 2.6 | 11 | e |
| 2 | rotation 1, 2; g 16; sunlight 600, 1000 | 1 + 10 | 2 | 2.9 | 29 | e |
| 2 | rotation 4 (10 min step; its run at 20 min broke off) | 1 + 10 | 4 | 2.8 | 11 | e |
| 9 | 1 bar, 3 bar | 1 + 10 | 2 | 2.8 | 11 | e |
| 3 | Ben 1 | 1 + 10 | 2 | 3.9 | 8 | e |
| 3 | Hab 1 | 20 | 4 | 7.6 | 30 | m |
| 5 | Sun, AD Leo at 82.5 % | until frozen or open (13; 25 last time) | 4 | 4.3; 7.4 | 47 | e |
| 7 | 0°, 23.5°, 54°, 90° | 20 from the old end states (10 to adapt, 10 read) | 4 | 8.3 | 132 | e |
| **sum** | 18 runs | | | | **279** | |
| smoothing lead | item 1 fast and item 7 at 54° once more with the other smoothing | as above | 2; 4 | 2.7; 8.3 | 38 | e |
| 4, 6 | **held:** the longwave below 348 ppm CO₂ is a known fault (question 394) | – | – | – | – | – |
| 8 | **no case, no rule, record only** | – | – | – | – | – |

**Side by side on 12 threads:** three runs of 4, or a pair of 2 in place of any of them. Simple packing gives **25 h, with a quarter added 31 h; with the smoothing lead 28 and 35 h.** On 8 threads (4 left to other lines) 40 and 50 h. **It fits into 72 h** on 12 threads with more than a day to spare, on 8 threads with less than a day.

- *When the tuning runs late* (start 31 Dec 08:00, 3.1 to 3.6 days of computing, 4 to 5 by the calendar, so it ends 4 to 5 January): one day less is still enough.
- *First to leave out:* item 2 (40 thread-hours; it is judged at T42, and at four times Earth's rotation T21 gave another answer), then 0° of item 7 (never settled), then the slow case of item 1. Last to leave out: item 7 at 54° and item 1 fast with both smoothings, for which the round was wanted.
- **No single run comes near 24 h.**
- *No reading counts with 12 h at T21 until the owner has agreed* (30 December).

## 1.4 (b) The gate once by the frozen rules, 14 to 15 January
Grids as decided on 28 December: 1, 2, 9 at T42; 3, 5, 7 at T21.

| item | runs | length | threads | hours each | thread-hours | mark |
|---|---|---|---|---|---|---|
| 1, T42 | fast (10 min), slow (15 min) | 4000 days, the last ten years tested | 4 | 14.6; 8.4 | 92 | m; slow e (from 2 threads) |
| 9, T42 | 1, 3 bar (15 min) | 1500 days + 10 years | 4 | 9.8 | 79 | e |
| 2, T42 | rotation 1 (also the reference), g 16, sunlight 600, 1000 (15 min) | 1500 days + 10 years | 4 | 9.8 | 157 | e; the last three never ran at T42 |
| 2, T42 | rotation 2 (10 min) | the same | 4 | 15.6 | 62 | e |
| 2, T42 | rotation 4 (7.5 min) | the same | 4 | **27.2** | 109 | e |
| 3, T21 | Ben 1; Hab 1 | 1 + 10; 20 years | 2; 4 | 3.9; 7.6 | 38 | e; m |
| 5, T21 | first pair with the paper's ice | until frozen or open | 4 | 4.3; 7.4 (at 49 years 16.3; 14.5) | 47 | e |
| 7, T21 | 0°, 23.5°, 54°, 90° | 10 years **on from the runs of 5 to 7 January** | 4 | 4.1 | 66 | e |
| **sum** | 18 runs | | | | **650** | |

| what is run | on 12 threads | with a quarter added | in 48 h? |
|---|---|---|---|
| everything above | 56 h | 71 h | **no** |
| **without item 2** | 30 h | 37 h | **yes, if nothing is repeated** |
| without item 2, every other run but item 5's repeated once | 46 h | 58 h | hardly |
| items 3, 5, 7 alone (1, 2, 9 done earlier) | 15 h | 19 h | **yes**; with all repeats 21 and 26 h |
| items 1, 2, 9 alone, at T42 | 44 h | 55 h | to be placed between 8 and 13 January |

**Runs over 24 h (the owner's word):**
- item 2, rotation 4: 27 h at a 7.5 min step; at the recorded 5 min step 41 h, and rotation 1 and 2 then 34 and 31 h.
- A repeat makes these chains pass 24 h: item 1 fast (14.6 + 13.3 h), item 2 rotation 2 (15.6 + 11.0 h) and rotation 4.
- *Steps:* the 5 min runs had Courant numbers of 0.21, 0.19, 0.24 (sideways) and 0.25, 0.35, 0.52 (up and down) [m]. Scaled, 15 min gives rotation 1 0.63 and 0.76; 10 min gives rotation 2 0.38 and 0.70; 7.5 min gives rotation 4 0.36 and 0.78 [e]. Gentler smoothing may raise them. An hour's trial each comes first.

**What would be left out first:** item 2. It is half of the cost, it holds a recorded MET, and its own run is over 24 h. Its old pass then stands with the note it has ("sunlight, phases and smoothing differ from the paper"). Next the slow case of item 1, but then item 1 can't be judged anew. Item 5's size (about 8 runs, 50 to 80 h [g]) is out in any case.

**Conditions of the item 7 price.** The information runs serve as start-up only if this is written down before they start, the constants and the smoothing stay the same, and the table is out. From a new start (20 + 10 years, 12.4 h each) the four runs take 198 thread-hours in place of 66, and the whole gate 67 to 84 h. **23.5° and 0° will probably miss the settling rule either way** (80 years and never, by the record).

**If the table goes in (verdict 8 January):** the second tuning takes 3.1 to 3.6 days of the 9 to 13 January, and items 3, 5, 7 start anew with 1.6 to 2 times the time: 450 to 570 thread-hours, 40 to 50 h at least, before any repeat. Items 4 and 6 would become possible, but not in these days: at 20 years a run about 265 thread-hours at today's speed [e], 420 to 530 with the table.

## 1.5 A calendar that would fit (a proposal; the coordinator and the owner decide)
1. **5 January, with the first tuning's result:** ask the owner then, not on 8 January, (i) which smoothing counts at T21 and at T42, (ii) whether P7 is judged, (iii) the 27 h run.
2. **5 to 7 January:** the T21 round, 31 h. The rest of the three days, about 40 h, begins items 1 and 9 at T42 (18 to 23 h).
3. **8 to 13 January:** item 2 at T42 (30 to 37 h), if the table is out. If it is in, the tuning comes first and item 2 is left out.
4. **14 to 15 January:** items 3, 5, 7 (15 to 19 h), repeats, reading of all.

*The frozen tuning plan says no planet run before the winner is fixed.* Items 1, 2, 9 and Ben 1 could not influence the choice, having no clouds, but the sentence makes no exception, and the calendar above needs none.

## 1.6 Missing before the runs
Hours of work are a worker's, by comparable pieces of the record (section 2.3), so [g].

| missing | hours | needed for |
|---|---|---|
| Corrected cases of items 2 and 9: sunlight straight down, vapour and liquid only, that grid's smoothing; daily rows; the three T42 cases that never existed. The keys are on main | 1 | a, b |
| Which of the three repairs each planet case carries. They are off by default; whether drying rain belongs into the gray cases is open. To be written before any run | 0.5 | a, b |
| Item 5: key for the paper's ice and snow brightness (six points in `planet-item-rules.md`), **not built**. Without it (b) can't judge item 5, and (a) would repeat a known pair | 2–3 | b, better a |
| Reading tools `own_settling.py`, `planet_items.py`, `thai_hab1.py` and `star_spectra.py` are only on branch `planet-item-rules`; `own_settling.py` has no code review | 1–1.5 | a, b |
| Rule text for the new judging of items 2 and 9 (error fixed beforehand), start-up lengths, one queue script | 1–1.5 | b |
| Inputs that are not in git: Ben 1's land map, three star spectra; all four are on this machine | – | a, b |

Disk: at most a few hundred MB a run by the old runs' folders, so some GB in all; 88 GB are free.

---

# Price 2. A vegetation side line

## 2.1 What exists
| piece | where | state |
|---|---|---|
| Scheme: tree and grass shares, surface properties, climate memory, both couplings; column and 3-D | main (#103) | built, `mode = "off"` by default; items 1 and 2 of PV pass |
| Start modes forest, desert, diagnosed, map; start from a run without vegetation; exact restart | main | built, tested |
| Season-aware tree rule `gdd_a11`, the one for other planets | main | built, off; one T21 trial; never at T42 |
| Item 3, the map at T42 | main | **MET** on 22 Dec: 60.70, 60.17, 61.43 % (60 asked). Not converged by its own rule. Forest 69 % against 44, desert 0.9 against 11.7. **On the Earth before the repairs** |
| Reference map, scoring and desert tools, papers for the two-start test | main; map on disk | ready |
| Cases for the forest and the desert start, T42 | main | written with expected results, never run; older settings |
| Cases for step 8 (Earth's score with vegetation) and step 10 (other worlds) | – | **missing** |
| Brake of the plants on evaporation | branch `plant-resistance` | built, **NOT PASSED** (column and Earth years); refuses to run together with the vegetation scheme |
| Snow seen through a forest (question 181, option G) | design on main | **not built;** needs one sourced number (leaf density times shading), papers not opened |
| Land-ice map | branch `pv-r8-landice` | withdrawn: Earth-only input |
| Steps 8 to 10 | – | paused since 22 December until the Earth tuning |

## 2.2 What can be done against a fixed climate
| | piece | work, h | machine | tests | depends on | the owner decides |
|---|---|---|---|---|---|---|
| **V1** | **Do the deserts come back with the repaired rain?** The model's plant rule on the saved monthly temperature and rain of the 3a years, the 12 h years and the gate; later on the tuned Earth | 1–1.5 | minutes, 1 thread | must first repeat the saved maps of the vegetation runs from their own climate; limit written before | nothing; saved years are on disk | nothing |
| **V2** | **How good can the rule be?** The same with observed temperature and rain (the guide's diagnostic round, never made) | 0.5–1 | minutes | the known 30 % of Sahara cells must come out again | V1's tool | nothing |
| **V3** | **Why does the map not settle?** How much it moves only because two years of weather differ from the next two; what 5 or 10 years would give | 1–1.5 | minutes | against the measured 5 to 6 % of land per jump | V1's tool | only if a new stopping rule follows |
| **V4** | **A switch that holds a given cover** (today a trick), about 30 lines | 1–2 | under 1 thread-hour | shares bit for bit the same, restart, off = today; a few days at T21 | nothing | nothing (off by default, owner rule 3) |
| **V5** | **Steps 8 to 10 made ready:** cases on the tuned settings, step 8 and step 10 cases, run scripts, expected results, code review | 2–3 | trials of a few days, 1 thread-hour | every case loads; restart accepted | settings of the winner filled in last; new worlds after the plate rules | nothing |
| **V6** | **Snow seen through forest,** key off by default | 2–4 after the source | minutes (column) | energy closes; no forest = today; pure forest against the design's table | the source: Verseghy (1991), Roesch and Roeckner (2006) | getting the papers; switching on is a new tuning question |
| **V7** | Plants' brake driven by the scheme's own cover | 1.5–2.5 | minutes (column) | as on its branch | V4 | whether a repair that did not pass is taken further. *Advice: not now* |

**Together V1 to V5: about 6 to 9 h of work and 1 to 2 thread-hours; V6 2 to 4 h more.** One thread is enough, so the tuning is not slowed. *Order:* V1, V2, V3 (they say whether steps 8 to 10 are worth their hours), then V4, V5, V6.

**What a fixed climate can't show.** With the climate held, the rule has one answer per place: forest start and desert start end alike by construction. So two different equilibria, the vegetation's effect on climate and any score of the Earth with vegetation need coupled runs. V1 is a forecast too: more plants bring more rain in the coupled model (land about +13 % on record).

## 2.3 Where the hours of work come from
Commit times of comparable pieces: the plants' brake from design to key, column tests, pass rule and start script 3.2 h (26 Dec, 19:13 to 22:22); the longwave repair for low CO₂ from order to verdict 1.0 h (29 Dec, 06:16 to 07:14); the tuning's cases, script and limits about 1.1 h (30 Dec, 18:30 to 19:37). The hours of the table are guesses beside these.

## 2.4 What waits for the tuned model
All coupled. Measured: 31.0 h for 14 model years with six jumps, at 4 threads and the 15 min step. With the 10 min step a quarter more [e].

| | run | hours, 4 threads | over 24 h? |
|---|---|---|---|
| Item 3 again on the tuned Earth (a tuning makes it be done again, question 146) | 14 years, T42 | 39 [e] | **yes** |
| Step 8, Earth's score with vegetation | 6 years, T42 | 15–19 [e] | no |
| Step 9, forest and desert start | 2 × 14 years, T42 | 2 × 39 [e] | **yes**, both |
| Step 10, test world and two others, both starts | 6 × 14 years, T21 | 15–21 each on **1** thread [e] | no |

**About 135 h on 4 threads for T42 and 90 to 130 thread-hours for T21.** None of it fits before 16 January beside the planet tests.

**Risks already on record:** the vegetation adds 2.6 W/m² to the heat the planet keeps, and rain; the tuned Earth is tuned without it. So step 8 may turn a passed Earth row into a miss, and that blocks, it is not tuned away. Land evaporation rises from 62 to 73 W/m² where 39 is observed. Bare ground has one brightness everywhere, so the Sahara is too dark.

## 2.5 For the owner
1. **May the side line V1 to V5 start, one worker, one thread, no coupled run?** It lifts the pause only for this; steps 8 to 10 stay paused.
2. V6: only when the papers are there.
3. Later, after the tuning: the runs of 2.4, three of them over 24 h.

## Not known
Speed with three runs of 4 threads at once; whether item 2 holds the longer steps; how long the planets take to settle after the change of constants, repairs and smoothing; the tuning's true end; whether the table comes in.
