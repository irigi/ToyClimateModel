# The planet tests of 5 to 7 January 2027: one round at T21, for information

Written 31 December 2026, before any code, case or run of the round. Order: ruling 424 (`docs/progress.md` of the coordinator). Prices: `docs/plans/prices-to-16-january.md` (branch `prices-to-16-jan`).
**No verdict comes from this round.** No criterion, default or SPEC.md is changed. Marks: [m] measured, [e] estimated, [g] guessed. "Year" = the whole number of orbits nearest to 365 days.

## In plain words
All planet tests that can run are run once on the coarse grid with the tuned model, to see where we stand before anything is judged. Everything that could be bent afterwards is fixed here first: which case, which repairs, how long, what is printed. The three tests with simple radiation keep to their papers and get only the smoothing repair; the others get everything the tuned Earth has. Two tests (4, 6) can't run because of a known fault, one (8) has no case. About 29 to 36 hours of the 72 are needed.

## 1. Rules for the whole round
1. **Start:** only after the winner of the tuning is fixed and pushed (`earth-tuning.md`, section 7). One frozen program for all runs, its sha256 noted before the first start.
2. **After the first number of the round is read, nothing in this file changes** and no rule that depends on a number is written. Mistakes found later are reported, not corrected in silence.
3. **Nobody tunes on it.** A result may start a search for a cause, never a change of a constant.
4. **Rows and limits are the frozen ones,** quoted in section 4. The words "met" and "not met" are not used; the tools print "inside", "outside" or "undecided", with "information, T21" in the same line.
5. **Settled** (SPEC.md 9.5.2, 28 December): over the last ten "years" the trend of the yearly mean T_s is below 0.02 K/yr, and the balance at the top, less the closure residual and with the heat of growing ice, snow and ice removed above a cap counted, is within 0.3 W/m². The error of the trend is printed and judged for nothing. Ice removed at more than 0.3 W/m² stands in the same line. Item 5 has its own end.
   **No run of the round is prolonged,** settled or not; the rows are printed with the word "not settled" in front.
6. **Sound:** exit code 0, energy closure within 0.5 W/m², water closure within 1e-3 mm/day (the limits of the tuning plan), nothing non-finite. Otherwise "not sound" is printed and the rows are not read. An abort for too much vapour (above 0.1 kg/kg) is a result: "outside what the model can do".
7. **Step:** 20 min, the T21 default, except where the record already demands a shorter one (section 3). If the spectral Courant number passes 0.8 in a run (SPEC.md 9.8), the run ends as planned, the number stands beside its rows, and a judged run of that case takes 15 min.
8. **What is printed for every run:** program, case and input checksums; settled or not with both numbers and the error; closures; largest Courant numbers; T_s, albedo, outgoing longwave; every row of section 4 with its 95 % error from the ten yearly means (Student t, widened for correlation), its limit, the old value and the paper's.

## 2. Which repairs, and why
| | 1, 2, 9 (gray) | 3 Ben 1 | 3 Hab 1 | 5 | 7 |
|---|---|---|---|---|---|
| **1** smooth-sea roughness | **no** | no water | **no** | yes | yes |
| **2** drying rain (form 3a) | **no** | no rain | yes | yes | yes |
| **3** smoothing that keeps the energy | yes | yes | yes | yes | yes |
| smoothing time | the value the T21 trial of the tuning leaves | same | same | same | same |
| cloud constants | no clouds | no clouds | the winner's | the winner's | the winner's |

- **Principle:** one general model. A test carries everything the tuned Earth carries, except where its paper prints something else (SPEC.md P-3).
- **Repair 1:** the papers of 1, 2, 9 and the THAI protocol print fixed roughness lengths. The program refuses both together, rightly.
- **Repair 2 in the gray tests:** O'Gorman & Schneider (2008, p. 3817), on whom item 1's paper rests, have "no reevaporation of falling condensate". Kaspi & Showman don't state it and cite that paper and Frierson (2007) for their condensation [read in the published text]. Their model has no clouds either, on which form 3a leans. So: off, and for items 2 and 9 "not stated in the paper" is printed.
- **Repair 2 in Hab 1, 5, 7:** their papers' models each have their own rain; nothing is printed against it. Its rate is a fit to Earth at 1 bar; all three planets have 1 bar.
- **Repair 3** corrects an error of the calculation. No paper wants that error.
- **Smoothing time:** 12 h if it passes its T21 trial, else 2.4 h, one value for all. 12 h is also what Kaspi & Showman print (p. 4); item 1's paper uses another filter; the others print none we could copy. **No test counts with 12 h before the owner has agreed.** Two twins with the other value (section 3) show what hangs on it.
- If the tuning keeps today's constants or drops a repair, the round follows it. Nothing is chosen for a planet.

## 3. The runs
| item | run | start | length: left out + read | step | threads, hours | paper's own set-up |
|---|---|---|---|---|---|---|
| **1** | fast, slow, **with 980 Pa** (old case) | from rest, as the case | 4000 d: 350 + 3650 | 20 min | 2; 2.7 each [e] | `ms10_*_paper_t21` |
| **1** | fast, slow, **with 98 Pa** (published paper) | same | same | 20 | 2; 2.7 each [e] | the same, only `tau_q` 0.1001 |
| **2** | rotation 1 and 2; gravity 16; sunlight 600 and 1000 | from the case's start | 11 years: 1 + 10 | 20 | 2; 2.9 each [e] | sunlight straight down, no freezing |
| **2** | rotation 4 | same | same | **10** | 4; 2.8 [e] | same |
| **9** | 1 bar, 3 bar, no convection scheme | 280 K everywhere | 11 years: 1 + 10 | 20 | 2; 2.8 each [e] | same |
| **3** | Ben 1 | 300 K | 11 blocks of 366 d: 1 + 10 | 20 | 2; 3.9 [e] | `ben1_land_t21` |
| **3** | Hab 1 | 300 K | 7320 d: 3660 + 3660 | 20 | 4; 7.6 [m] | `hab1_info_t21` |
| **5** | Sun and AD Leo, 1122 W/m² (82.5 %) | warm ocean | until frozen or open, at most 49 years | 20 | 4; 4.3 and 7.4 [m, old ice], at most 16.3 and 14.5 [e] | with the paper's ice and snow |
| **7** | tilts 0°, 23.5°, 54° | old end states, days 18000, 28800, 10800 | 20 years of 360 d: 10 + 10 | 20 | 4; 8.3 each [e] | `lin15_def_*` |
| **7** | tilt 90° | old end state, day 7200 | same | **15** | 4; 11.1 [e] | same |
| twin | item 1 fast (98 Pa) with the other smoothing | as its partner | same | 20 | 2; 2.7 [e] | – |
| twin | item 7 at 54° with the other smoothing | as its partner | same | 20 | 4; 8.3 [e] | – |

**Together 340 thread-hours: about 29 h on 12 threads, 36 h with a quarter added** [e]; if both runs of item 5 go to their limit 35 and 43 h. No single run comes near 24 h.

**Why so**
- **Item 1, both constants: NOT DECIDED** (question 425, the owner's). Both are prepared. If the owner has decided by the start, only the decided one runs; otherwise both, each marked with its constant. With 98 Pa only this constant changes; the 5 m slab, the mixing ratio and the 200 s step of the published paper belong to the owner's answer and are not in these cases.
- **Item 2 at rotation 4:** its 20-min run blew up on record. **Item 7 at 90°:** the old runs reached 0.87 and 0.86 at 20 min [m], above the 0.8 of SPEC.md 9.8, so 15 min (0.65 [e]). Near the limit, watched: item 1 fast 0.71 and Hab 1 0.71 [m, with 2.4 h; gentler smoothing may raise them].
- **Item 7 from old ends,** because from a new start 23.5° needed 80 years and 54° 30. The first ten years adapt to the repairs and constants and are left out. The program refuses a restart whose record names another step or smoothing, so **labelled copies** are needed whose record alone is changed, every array compared by checksum (as ruled for question 323 and done for the tuning's T21 start). *Ruling 323 also says that no benchmark run may start from such copies: section 6, A.*
- **Item 5** needs the new key for the paper's ice and snow (0.67 / 0.30 and 0.80 / 0.68; Shields et al. 2013). One pair only, whatever comes out.
- **Gray tests start anew,** since sunlight, freezing and smoothing change together. Their 1 m of water follows within months; the first year is left out, and the trend tells if that was too short.

**Held, not run:** 4 and 6 (air without CO₂; the longwave is faulty below 348 ppm, question 394). **8:** no case, no rule. **2 at gravity 4 and sunlight 2000, 9 at 0.3 bar:** outside the tested range (ruled).

**Order,** so that a late start loses the least: (1) both twins with their partners, 7 at 23.5° and 90°, 9; (2) 5, Hab 1, Ben 1; (3) the rest of 1, 7 at 0°, 2. **Left out first if time is short:** 2, then 7 at 0°, then 1 slow. This order is fixed now and not changed by results.

## 4. The rows, as frozen
| item | rows and limits | read over | source |
|---|---|---|---|
| **1 fast** | lowest night T_s at least 240 K (3 K allowed: 237); westerly wind over the equator in the middle troposphere; rain maximum near 15° (printed) | last 500 days, as the case says; settled over ten years | case header, "2026-12-23 (5)" |
| **1 slow** | lowest night T_s as above; rain at least 40 mm/day by the substellar point; weak temperature differences aloft (scatter at 500 hPa printed) | same | same |
| **2 rotation** | 1, 2, 4: equator less pole rises at each step; Hadley cell narrows at each step; number of jets never falls and is higher at the end. At 1: equator less pole 40 ± 3 K, one jet, Hadley edge 25 ± 3° | ten years | question 169, generous reading |
| **2 gravity** | equator less pole larger at 16 than at 9.8 | ten years | benchmarks.md |
| **2 sunlight** | falls from 1000 to 1360. From 600 to 1000 the paper's step (+1 K) is smaller than its reading error: printed only | ten years | questions 164, 169 |
| **9** | from 1 to 3 bar: T_s rises, equator less pole falls. Beside it the paper's −5 (± 2) K, not a limit | ten years | SPEC.md, question 160 |
| **3 Ben 1** | T_s 209.5 to 223.5 K; albedo 0.255 to 0.315; outgoing longwave 158 to 166 W/m² | ten years | question 163 |
| **3 Hab 1** | T_s 224.6 to 252.6; day 257.6 to 270.0; night 191.6 to 235.1 K; cloud cover 0.028 to 1.017; albedo the paper's way 0.19 to 0.31 | last 3660 days | `planet-item-rules.md` |
| **5** | frozen = ice on at least 99 % five years in a row; open = below 90 % and settled; expected sign: Sun frozen, red star open | each year | same, with 381 |
| **7** | pole less equator below 0 at 0° and 23.5°, above 0 at 90°; zero crossing by straight lines within 48 to 60°. **60° is not in the round** (section 6, G) | ten years | case header |

**Error for 2 and 9, fixed here because none was written** (the ruling of 28 December asks for it beforehand). *Proposal:* the 95 % error of rule 8, for differences both runs' errors in quadrature; a sign counts only beyond its error, otherwise "undecided"; the values at Earth's rotation are inside or outside by the mean, the error printed. This is the habit of items 4 and 6. The number of jets has no error; it is counted on the ten-year mean and printed for each year.

**Known weakness of the grid:** items 1, 2 and 9 are judged at T42. At T21 item 1's night was 14 K colder than at T42, item 9's change −0.1 instead of −2.6 K, and the jets at rotation 4 were not resolved. A T21 number of these three says little about the judged run. Items 3, 5 and 7 run here on their judged grid.

## 5. Question 424 a: item 2
**One line:** since item 2 was met, sunlight and freezing (now the paper's), the smoothing (if 12 h counts), the energy repair, the step (5 min to 15, 10 and 7.5) and the length asked (ten years instead of four) have all changed; **a shorter run can show it unmoved as information, but can't renew the verdict, because a run under ten years is not judged; so I advise to leave the recorded MET with its note and not to spend the hours.**

- **Gravity 16 and sunlight 600 and 1000 were never run at T42.** There is nothing at T42 that could be shown "unmoved". Their only evidence is T21, and the round repeats it (17 of the 40 thread-hours of item 2).
- **What could move it:** the temperature rises by 6.5 and 11.5 K a step and the Hadley edge moves by 7 and 3°; sunlight with freezing, and smoothing, moved item 9's difference at T42 by 0.5 and 1 K. **The jets are the weak row:** 1, 1, 2, and at rotation 2 the second jet was already a shoulder. Gentler smoothing could make it a jet (1, 2, 2 or more: still a rise).
- **The short run, if it is wanted** (rule written now, before any number): rotations 1, 2, 4 at T42 from labelled copies of their states of day 3000, with everything changed, 1500 days, the first 300 left out, four blocks of 300. *Unmoved* = every step of temperature and Hadley edge has the sign it had, by more than 2.8 standard errors; the jets don't fall and are higher at the end; the three values at Earth's rotation stay inside ±3 K and ±3°. *Moved* = one of these is broken by more than its error. Else "not shown". Price 15 h on 4 threads, 60 thread-hours [e], no run over 24 h (rotation 4: 7.9 h), against 210 for ten years of the same three and 328 for all six.
- **What stands against it:** the ruling of 28 December says that item 2 "is judged anew at T42 and loses its pass if it misses". Leaving it, or a short run in its place, changes that ruling: the owner's.

## 6. To be decided before the start (no number of the round is needed for any)
- **A. Item 7 from labelled copies.** Ruling 323 forbids benchmark runs from them. *Advice:* allow it for item 7, information and judged run, since ten years are left out in between and no array is changed. Otherwise 20 + 10 years anew: 12.4 h a tilt, and 23.5° has no hope to settle.
- **B. The ends of item 7's runs as start of the judged ones.** *Proposed, fixed now:* the judged piece is the next ten years from there, whatever this round shows; it counts as the first piece, one repetition stays. Only if program, constants, smoothing and step are the same and the table is out.
- **C. Items 3 and 5: the judged run would be the same run twice.** Same program, case and start give the same bits (SPEC.md, test of M6). If nothing changes between, 14 January would repeat 85 thread-hours for numbers already known. The owner could say on 5 January, **before the round is read**, that these runs count. Otherwise they are repeated for form only. *I take no side; it reaches into what "information" means.*
- **D. Ben 1's star** is a 2600 K blackbody in the judged case, the protocol's is BT-Settl; for Hab 1 the paper's spectrum was decided (367). *Advice:* leave the judged case as it is in this round and name the difference; changing it is a decision on a judged case.
- **E. The error for items 2 and 9** in section 4.
- **G. Item 7 at 60°.** The case header judges five tilts, SPEC.md names four (0, 23.5, 54, 90°), and the order for this round names four. Without 60° its sign row is not read, and a crossing above 54° would be a straight line over 36°, too coarse to trust. *Advice:* leave it out of this round, and decide before the judged runs whether the fifth is needed; it costs 8.3 h more on 4 threads.
- **F. Item 1's constant** (425) and the three questions of 5 January (smoothing that counts, whether P7 is judged, the run of 27 h): the owner's.

## 7. Still to build, after the checkpoint
Key for the paper's ice and snow, off by default; the T21 cases of this table, and the T42 cases of 2 and 9 for the judged runs; the reading tools of `planet-item-rules` brought here with a code review; one queue script (12 threads in all, resumes, stops by the rules above, known to `pause.sh`). The smoothing time, cloud constants and program are open places in the cases until the winner is pushed; the queue refuses to start while one is open.
