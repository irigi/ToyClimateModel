# The planet tests of 5 to 7 January 2027: one round at T21, for information

Written 31 December 2026, before any code, case or run of the round. Order: ruling 424 (`docs/progress.md` of the coordinator). Prices: `docs/plans/prices-to-16-january.md` (branch `prices-to-16-jan`).
**Changed on 1 January, before any run: section 9 (order, items 4 and 6, 60°, star of Ben 1, possibly judged runs). Where it differs, section 9 holds.**
**No verdict comes from this round,** except for runs the owner names (section 9). No criterion, default or SPEC.md is changed. Marks: [m] measured, [e] estimated, [g] guessed. "Year" = the whole number of orbits nearest to 365 days.

## In plain words
All planet tests that can run are run once on the coarse grid with the tuned model, to see where we stand before anything is judged. Everything that could be bent afterwards is fixed here first: which case, which repairs, how long, what is printed. The three tests with simple radiation keep to their papers and get only the smoothing repair; the others get everything the tuned Earth has. Two tests (4, 6) carry a known fault and run as information (since 1 January), one (8) has no case. About 49 to 61 hours on 12 threads are needed [e].

## 1. Rules for the whole round
1. **Start:** only after the winner of the tuning is fixed and pushed (`earth-tuning.md`, section 7). One frozen program for all runs, its sha256 noted before the first start.
2. **After the first number of the round is read, nothing in this file changes** and no rule that depends on a number is written. Mistakes found later are reported, not corrected in silence.
3. **Nobody tunes on it.** A result may start a search for a cause, never a change of a constant.
4. **Rows and limits are the frozen ones,** quoted in section 4. The words "met" and "not met" are not used; the tools print "inside", "outside" or "undecided", with "information, T21" in the same line.
5. **Settled** (SPEC.md 9.5.2, 28 December): over the last ten "years" the trend of the yearly mean T_s is below 0.02 K/yr, and the balance at the top, less the closure residual and with the heat of growing ice, snow and ice removed above a cap counted, is within 0.3 W/m². The error of the trend is printed and judged for nothing. Ice removed at more than 0.3 W/m² stands in the same line. Item 5 has its own end.
   **No run of the round is prolonged,** settled or not; the rows are printed with the word "not settled" in front.
   ***Added 2 January 2027, after items 3 and 6 (1200 W/m²) had been read and before item 5 is*** (the advisor, question 462; an exception to rule 2, the owner is informed): **A judged run whose first read year still shows the start may have its read window moved one year later, once, fixed before the extra year is run.** It is recognised so: the trend over the ten years read misses its limit (0.02 K/yr), and the trend over the last nine of them keeps it. It does not apply to Hab 1's prolongation (there is no second prolonging). Item 5 keeps its own rule: frozen, or open and settled.
6. **Sound:** exit code 0, energy closure within 0.5 W/m², water closure within 1e-3 mm/day (the limits of the tuning plan), nothing non-finite. Asked of every piece, with one exception for this information round (question 433, *31 December, before the start*):
   - **The first piece is the first 350 days after the start, the same number for every case.** No row reads a day of it; the tool refuses. *Narrower since 436:* in items 1, 2 and 9 (since 1 January also 4 and 6, section 9) only the water of its **first day** is not asked for closure; from day 1 on it is, as written. The energy is asked of every piece.
   - The water it misses is printed in every table, in mm: 350 days, day 1 alone, and step 2 with the exact sum of section 8; half of the first rain where `first` saved it (since 2 January; for this round's runs the table of section 8 has it).
   - A case is excused only if `planet_round.py first` has shown the cause with the same program and case: missing water and exact sum within 0.01 mm, no ice, nothing on the ground after step 2.
   - No exception for a run at T42, for a run from a restart (item 7), or for items 3 and 5, which may come to count. **For judged runs there is none:** the owner's, 5 January (section 8).
   Otherwise "not sound" is printed and the rows are not read. An abort for too much vapour (above 0.1 kg/kg) is a result: "outside what the model can do".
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
- **Item 7 from old ends,** because from a new start 23.5° needed 80 years and 54° 30. The first ten years adapt to the repairs and constants and are left out. The program refuses a restart whose record names another step or smoothing, so **labelled copies** are needed whose record alone is changed, every array compared by checksum (as ruled for question 323 and done for the tuning's T21 start). *Allowed for this round: section 6, A.*
- **Item 5** needs the new key for the paper's ice and snow (0.67 / 0.30 and 0.80 / 0.68; Shields et al. 2013). One pair only, whatever comes out.
- **Gray tests start anew,** since sunlight, freezing and smoothing change together. Their 1 m of water follows within months; the first year is left out, and the trend tells if that was too short.

**4 and 6** (air without CO₂; the longwave is faulty below 348 ppm, question 394): held on 31 December, in the round since 1 January (section 9). **8:** no case, no rule. **2 at gravity 4 and sunlight 2000, 9 at 0.3 bar:** outside the tested range (ruled).

**Order** (*replaced on 1 January, section 9*), so that a late start loses the least: (1) both twins with their partners, 7 at 23.5° and 90°, 9; (2) 5, Hab 1, Ben 1; (3) the rest of 1, 7 at 0°, 2. **Left out first if time is short:** 2, then 7 at 0°, then 1 slow. This order is fixed now and not changed by results.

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
| **7** | pole less equator below 0 at 0° and 23.5°, above 0 at 90°; zero crossing by straight lines within 48 to 60°. 60° is information, without a limit (section 9) | ten years | case header |

**Error for 2 and 9, fixed here because none was written** (the ruling of 28 December asks for it beforehand). *Decided (431 E):* the 95 % error of rule 8, for differences both runs' errors in quadrature; a sign counts only beyond its error, otherwise "undecided"; the values at Earth's rotation are inside or outside by the mean, the error printed. This is the habit of items 4 and 6. The number of jets has no error; it is counted on the ten-year mean and printed for each year.

*Added (433):* the error of items 2 and 9 is multiplied by **1.42** (section 6, E). No other row changes.

**Known weakness of the grid:** items 1, 2 and 9 are judged at T42. At T21 item 1's night was 14 K colder than at T42, item 9's change −0.1 instead of −2.6 K, and the jets at rotation 4 were not resolved. A T21 number of these three says little about the judged run. Items 3, 5 and 7 run here on their judged grid.

## 5. Question 424 a: item 2
**One line:** since item 2 was met, sunlight and freezing (now the paper's), the smoothing (if 12 h counts), the energy repair, the step (5 min to 15, 10 and 7.5) and the length asked (ten years instead of four) have all changed; **a shorter run can show it unmoved as information, but can't renew the verdict, because a run under ten years is not judged; so I advise to leave the recorded MET with its note and not to spend the hours.**

- **Gravity 16 and sunlight 600 and 1000 were never run at T42.** There is nothing at T42 that could be shown "unmoved". Their only evidence is T21, and the round repeats it (17 of the 40 thread-hours of item 2).
- **What could move it:** the temperature rises by 6.5 and 11.5 K a step and the Hadley edge moves by 7 and 3°; sunlight with freezing, and smoothing, moved item 9's difference at T42 by 0.5 and 1 K. **The jets are the weak row:** 1, 1, 2, and at rotation 2 the second jet was already a shoulder. Gentler smoothing could make it a jet (1, 2, 2 or more: still a rise).
- **The short run, if it is wanted** (rule written now, before any number): rotations 1, 2, 4 at T42 from labelled copies of their states of day 3000, with everything changed, 1500 days, the first 300 left out, four blocks of 300. *Unmoved* = every step of temperature and Hadley edge has the sign it had, by more than 2.8 standard errors; the jets don't fall and are higher at the end; the three values at Earth's rotation stay inside ±3 K and ±3°. *Moved* = one of these is broken by more than its error. Else "not shown". Price 15 h on 4 threads, 60 thread-hours [e], no run over 24 h (rotation 4: 7.9 h), against 210 for ten years of the same three and 328 for all six.
- **What stands against it:** the ruling of 28 December says that item 2 "is judged anew at T42 and loses its pass if it misses". Leaving it, or a short run in its place, changes that ruling: the owner's.

## 6. Decided on 31 December, before the start (question 431; no number of the round was read)
- **A. Item 7 from labelled copies: yes, for this information round.** Ruling 323 stays for benchmark runs. Ten years are left out in between; the origin of the start stands in every table and beside the run (`origin.json`); the settling rule is printed for the ten years that are read.
- **B. The ends of item 7's runs as start of the judged ones: the owner's, 5 January.** *Intention, written now:* the judged piece is the next ten years from there, whatever this round shows; only if program, constants, smoothing and step are the same and the table is out.
  - *Guard as ruled:* the judged run meets 9.5.2 on its own years; for the tilt with the most ice (0°: 16 % ice, the other three none [m]) the end state is compared with the old run from a fresh start: ice edge 57.3°, global mean 286.4 K [m].
  - *A weakness of it, and a better one:* the old run has other constants and no repairs, so it will differ even where the start does no harm. **Proposed:** at 0° a second run from the case's own warm start with the *same* program and constants, 20 + 10 years (12.4 h on 4 threads [e]), only if the item is to be judged. If ice edge and global mean of the two ten-year means differ by more than their 95 % errors in quadrature, the fresh start is the judged one. The guard as ruled is printed as well. *(433: good, but only if item 7 is to be judged; the 12.4 h stand on the owner's list with B.)*
- **C. Items 3 and 5 as judged runs: the owner's, 5 January, before the round is read.** No answer before the reading: information only. Fixed now:
  - they can count only if the owner has said that P7 is judged and which smoothing counts;
  - **item 3 does not count if the longwave table comes in (8 January), whatever it shows;**
  - the runs are the judged case files bit for bit; `cases/bench/planets_jan/round.sha256` names commit, program, cases, spectra and start states before the first start;
  - the frozen rules stay (item 5: 381, "undecided, no next pair, ask");
  - **nobody opens the results of 3 and 5 before that.** The reading tool prints nothing of them until the coordinator's file `tcm-mail/planet-round-open.txt` has the line `item 3: open` (or `item 5: open`). The queue says only that a run has ended. How long item 5 ran can still be seen from the number of folders, and that hints at its end.
- *(1 January: changed to BT-Settl, section 9.)* **D. Ben 1's star stays a blackbody in this round,** named in every table. Searched: SPEC.md P-5, `docs/`, the progress file and its archive. **No ruling chose it knowingly.** It was the only choice when the case was written (`docs/papers/thai.md`: "BT-Settl not available"); a tabulated star became possible on 16 December, the judged run of 19 December kept the blackbody without a word. So it goes to the owner as a correction of the judged case (list of 425).
  - *Sign and size:* our own program on the final state of the judged run, one day with each star [m]: with BT-Settl the air takes up 19.7 instead of 21.8 W/m², the ground 145.5 instead of 143.8; albedo 0.2656 instead of 0.2635, absorbed sunlight 0.46 W/m² less. Line by line the air's share is 3.9 to 4.2 W/m² (23 December).
  - *What it means for the rows* [e]: T_s about 0.7 K colder (1.4 K with the line-by-line number; 0.33 K per W/m², from the split of 23 December). It was 4.8 K too warm, so **that row does not turn on it.** The outgoing longwave would fall by about 0.5 W/m², and it was 0.2 above its limit of 166: **that row could turn.**
  - *For the owner's list (433):* if it is corrected, the case is judged anew as a whole, and the record says in one line that the correction moves a missed row (longwave 166.2, limit 166) towards met, by about 0.5 W/m² as estimated beforehand. The judged case is not touched before the answer.
- **E. The error for items 2 and 9: as proposed in section 4.** **"Undecided" is not met and stands with the not met in the count of the gate** until a longer run decides it.
  - *Neighbouring years:* the error is widened by the correlation from one year to the next, found from the ten values themselves, and never made smaller. Ten values find too little of it. Tried on made-up series: the 95 % error really holds 96 % without correlation, 92 % at 0.2, 88 % at 0.4. So it **errs to the lax side** when years are alike: a sign may count a little too early. Unwidened it would be 82 % at 0.4.
  - *Mended (433), before any number:* **one fixed factor, 1.42, on top of that error,** so that it holds in 95 % at a likeness of 0.4. Made-up series: 400,000 of ten values, x(t) = r x(t−1) + normal noise, seed 433; the exact factor is 1.4162, rounded up; code `tools/planet_error_factor.py`. Held before and after: 95.8 and 99.1 % at 0; 92.3 and 97.8 % at 0.2; 86.9 and 95.1 % at 0.4; 79.0 and 89.5 % at 0.6. For the difference of two runs at 0.4: 90.5 and 97.2 %. Never narrower than before; it touches items 2 and 9 only, and at Earth's rotation only the printed error, because those rows go by the mean.
- *(1 January: 60° runs as information, section 9.)* **G. Item 7 at 60° is left out.** The paper ran **0°, 60° and 90°** (Linsenmeier et al. 2015, Tables 1 and 2); 23.5° and 54° are ours. SPEC.md names 0, 23.5, 54 and 90°, the case header adds 60°. So of the paper's three, this round has two, and 60° is the one next to the change of sign. Four or five tilts: the owner's, before the judged runs. Its sign row is not read; a crossing above 54° would be a straight line over 36°, too coarse to trust.
- **Item 2 at T42: no hours now** (section 5). Its name is the owner's, 5 January; proposed: "met with an older set-up, not judged again".
- **F. Item 1's constant** (425) and the three questions of 5 January (smoothing that counts, whether P7 is judged, the run of 27 h): the owner's.

## 7. Built on 31 December
- **Key** `[surface] ice_albedo`, `snow_albedo` (visible, near-infrared): off by default.
- **Cases:** `cases/bench/planets_jan/`, written by `tools/planet_cases.py` from the papers' cases; the T42 cases of 1, 2 and 9 for judged runs beside them. The open places (smoothing time, cloud constants) sit in one file, `winner.toml.txt`; while it says `open = true` the queue refuses to start.
- **Reading:** `tools/planet_round.py read`, over the older single-run tools. The runs go in pieces of a year, each with its own means; the tool joins them.
- **Queue:** `tools/planet_round.sh start | stop | status`, known to `pause.sh`. `PLANET_THREADS=4` (6, 8, 10) in front lets it use fewer than 12 threads.
- *Item 1's error:* the last 500 days are read, so the error is that of one piece of 500 days, from the scatter of the seven pieces from day 500 on. "Middle troposphere" is the mean of sigma 0.3 to 0.7 over the two rows beside the equator.

**Steps to the start:** winner pushed → fill `winner.toml.txt`, `open = false` → `planet_cases.py write` → program built, copied to `out/planets_jan/bin/toyclim` → star spectra into `reference/spectra/` → commit → `planet_round.py states`, `freeze` → commit and push → `planet_round.py first` (four steps of each fresh case; the queue refuses without it) → the coordinator's word → `start`.

## 8. The water missing at the start: traced on 31 December (questions 433, 434)
**Corrected on 2 January 2027, before any run of items 4 and 6 (or any other of this round) was read: the reason, not the rule.** No limit, no scope, no case changes.
- *Said until then:* the first day's water books are wrong and close again afterwards; the exact sum after step 2 is what is missing.
- *Right is:* **what is excused is a lasting gap. It is fixed at step 2, stays the same to the end of the run and does not grow.** Its size is half of the first step's evaporation less rain, so half of the first rain where that is a downpour. The exact sum says what is missing right after step 2, in the chain of the even steps alone; it proves the cause, but it isn't the size of what stays.
- *Why it was wrong:* the air keeps two chains, of odd and of even steps, and the odd one holds step 1 for good. I had looked at step 2 alone. Measured with every step saved over 31 days: the mean of two neighbouring steps keeps its gap to 0.0001 mm from step 2 on (branch `first-step-rain`, entry 4 of 1 January; locked case with a first rain of 2.31 mm: 1.157 mm).
- *Why the rule stands:* closure is asked from day 1 on as before, and a gap that doesn't change adds nothing there. The days that are read are not touched.
- *No mend comes* (434 decided on 2 January): where the text below and section 9 speaks of a mend, it is overtaken. The excuse holds for this information round only, as before.

**The air loses no water. In a fresh start the books, and the ground, get the first step's rain one and a half times.** Nothing is mended; the mend waits until after the tuning and goes to the owner first.

**How it happens.** The time stepping leaps over two steps; only step 1 goes one step, dt. Step 2 leaps 2 dt, again from the state at the start (`crates/toyclim-core/src/primitive/physics_step.rs`: `dtp` line 13, physics on the state before, line 32). Air that starts oversaturated rains out its whole excess X in both. The air loses X once, as it should. But the rain rate, X/dt and then X/(2 dt), is booked times dt each time (`area`, line 71; `budget.precip`): X + X/2. The surface gets the same through `apply_physics` (line 35).

**Item 9 at 3 bar, every step saved [m]:** rain 13.832 mm in step 1 and 6.836 in step 2; missing 0.000 after step 1, **7.004 mm after step 2**, 7.010 after two days.
- *7.004 against half of step 1's rain, 6.916:* 0.080 mm because step 2 rained less than half as much, 0.008 mm because dew was booked in the same way. Of the 0.080, about 0.067 is water that went to the ground as dew, which over 2 dt takes twice as much [e]; the last 0.013 is not traced.
- The exact sum is (rain of step 1 − rain of step 2) + (evaporation of step 2 − that of step 1). It follows from the scheme: the books take step 1 plus step 2, the air loses twice step 2. It gave the missing water within 0.0001 mm in nearly all starts tried; the largest departure was 0.001 mm.

**Heat: not booked twice in any amount that matters.**
- The energy books of the air count what passes the top and the ground. Condensation happens inside the air and isn't an entry. Rain carries no heat to the ground in the model.
- *Item 9 at 3 bar [m]:* **the ground's energy books miss 0.00 J/m² in step 2.** Radiation, sensible heat and dew are rates and are booked rightly; their small change between the two steps leaves 1.4 · 10⁴ J/m², **0.0004 W/m² over a first piece of 365 days.** The air's whole gap is 0.4 to 0.9 · 10⁵ J/m² after two days, 0.003 W/m² over that piece. If the heat of the 7 mm had been booked, it would be 1.75 · 10⁷ J/m² or 0.56 W/m², above the limit of 0.5: it is not there.
- *Snow is the exception* [read in the code, `physics/driver.rs` line 640]: its melting heat is part of the ground's flux, so it is booked like the rain. In the starts of items 5 and 7 the first step's snow is 0.0004 mm [m], so about 70 J/m² too much [e]: nothing.

**Which cases start fresh with land or snow and oversaturated air? None** [m: one start of each of the 62 kinds among the 282 moist cases, four steps]. All with land (Earth, test world) rain at most 0.0004 mm in step 1, so the ground gets at most 0.0002 mm too much. Two test-only cases were not tried (their map is not kept). Not counted: columns, the archive, dry cases.

| fresh start [m] | missing after step 2, mm | half of step 1's rain |
|---|---|---|
| **item 9**, 3 bar / 1 bar | 7.003 / 2.110 (T42 7.003 / 2.111) | 6.915 / 2.090 (6.936 / 2.096) |
| **item 1 slow**, 980 Pa | 1.354 (T42 1.348) | 1.347 (1.346) |
| **item 2**, rotation 4 / 2 | 0.332 / 0.111 (T42 0.342 / 0.112) | 0.345 / 0.123 (0.353 / 0.119) |
| item 2, others; item 1 fast | at most 0.003 | at most 0.006 |
| items 5, 7 (no ice at first; snow already lies after step 2) | 0.0005 | 0.0002 |
| item 3 Hab 1 | −0.005 | 0.000 |
| *held:* item 4 | 0.42 to 0.84 | 0.65 to 1.29 |
| *held:* item 6 | 0.47 to 0.48 | 0.58 to 0.59 |

Earth: fresh start 0.013, restart 0.012, the tuning's start run at most 0.018 mm, wobbling without growth. **The tuning's start is not touched.**

**Proposed for judged runs: the owner's, 5 January** (wording as in 436); until then the tool gives a judged run no exception.
1. Not asked for water closure: **the first day of a fresh start over a slab ocean with no land, no snow and no sea ice, at the start or after step 2.** From day 1 on the water is asked as written. The energy is asked from the start: the heat is not booked twice.
2. With any land, snow or ice at the start or after step 2, the extra water is below 0.1 mm, **shown by a run.** (Items 5 and 7 start without ice, yet snow already lies after step 2: 0.0005 mm, shown.)
3. The mm missing after step 2 agree with **the exact sum within 0.01 mm: one number for all cases, written on 31 December before any judged run is read.** Nothing in the saved precision asks for more: the output carries 17 digits. A case that does not fit gets no exception.
4. A run from a restart needs no exception and gets none.

**Checked on every fresh case of the round** [m, today's program and constants; to be repeated with the frozen one]: 17 cases, worst difference 0.0001 mm. Items 3 and 5 are in it: it reads four steps from the known start and nothing of their runs, so it says nothing of their results. In the tables they stay closed.

**Why 350 days, if the fault is in step 2?** The model writes its closure once per saved piece, and pieces are 365 to 500 days long, so the exemption was first as long as a piece. It needn't be: the daily rows give the water from day 1 on at no cost, and so the tool now asks it. (From step 3 on would need output every step; the gain is one day.) The 350 days stay for one thing only: no result reads them, because the planet is still adapting; 350 is where item 1's settling window begins.

**For the owner, in two sentences** (reason corrected on 2 January). *What is exempt:* in tests that start new over open water, a gap in the water books that arises in the second step and then stays as it is, because the model writes down half of the very first downpour too much. *Why it changes no judged number:* the air itself loses the right amount, open water takes no harm from the extra rain and gets no extra heat, and no result reads the first 350 days; over land, snow or ice it would be real extra water, so there it is not exempt.

## 9. Decided on 1 January, before any run
x787 was not confirmed in years 4 to 6. **Prepared with today's constants, 2.4 h and the three repairs**; the preparation with x787 is commit 1c274a2. No number of the round exists.

**Order (decided later on 1 January):** Hab 1; item 6 with 355 ppm CO₂; item 6 at 1200 W/m² without CO₂; Ben 1; item 5, both; item 7 at 60°; the rest (item 7 at 54° with its twin, 23.5°, 90°, item 9, item 7 at 0°, item 2).
**The last group waits for the coordinator's own word:** item 6 at 1600 and 2000, item 4's three stars. The queue ends before it, and starts no new run below 15 GB of free disk; it goes on once the coordinator's file has the line `last group: go` and `start` is given again.
**Item 1 is not in this round.** It comes back with 5 m and the mixing ratio as its judged pair; its cases stay in the folder.

| new runs | set-up | length | threads, hours each [e] |
|---|---|---|---|
| **item 6:** 1200, 1600, 2000 W/m² | `info46/i6_*`, no CO₂, warm start | 20 pieces of 360 d: 10 + 10 | 4; 7.3 |
| **item 6, information:** 1200 W/m² with **355 ppm CO₂** | the same, one line changed | same | 4; 7.3 |
| **item 4:** stars of 3000, 2600, 3700 K | `info46/i4_*`, no CO₂, warm start | 20 pieces of 363, 366, 355 d: 10 + 10 | 4; 7.2 to 7.5 |
| **item 7, information: 60°** | `lin15_def_o60`, old end state of day 7200 | 20 pieces of 360 d: 10 + 10 | 4; 8.3 (below the 12 asked about) |

**Whole round** [e], without the last group: 405 thread-hours. 35 h on 12 threads, 51 on 8, 64 on 6, 102 on 4; a quarter more with reserve; if both of item 5 go to their limit 42, 62, 76, 121 h. The last group adds 147 thread-hours (14 h on 12 threads). No single run is longer than 16.3 h.
**Threads:** the results don't depend on their number: Hab 1 and item 6 with 355 ppm, four days each with 1, 2, 3 and 4 threads, all files bit-identical [m]. Two threads take 1.6 times, three 1.2 times as long as four [m]. `planet_round.sh threads N` changes the number while the queue works; a run takes it over at its next piece (about 20 minutes). If there are too few, the youngest runs wait between two pieces. Item 5 never gets fewer than 3, so that it stays below 24 h (at most 19.7 h [e]).

**Items 4 and 6: rows as frozen in `planet-item-rules.md`, read over the last ten pieces.**
- *Item 6:* albedo and day-side cloud cover rise at both steps of sunlight, each beyond its error. The 355 ppm run is no part of the sweep: its difference to the run without CO₂ is printed beside the paper's (T_s 237.5 against 230.0 K, albedo 0.45 in both; Yang et al. 2013, Table 1, group 6).
- *Item 4:* wind over the equator above 0 (3000 and 2600 K), speed at most 59 m/s (3000 K), speed grows from the slow to the fast planet. **The winds stay unread** until the coordinator's file has the line `item 4: winds open`.
- **Known fault, printed in front of every row without CO₂:** without CO₂ our longwave can hardly cool the vapour high up (question 394). It touches every row of item 4 and of the sweep of item 6. An old run of item 4 at 3000 K broke off on day 138 because of it, and that can happen again: a break-off is a result. The day-side cover was at its ceiling (0.94) in an old run, so that row will probably be undecided [g].
- **They may not be settled:** the old run of item 6 at 1200 W/m² still cooled by 0.6 K in its sixth year, with ice growing [m, made with the fault]. Then "not settled" stands in front, as for every run; none is prolonged.
- **Water of the first day:** they miss 0.42 to 0.84 mm after step 2 [m], so without the excuse of 436 they would be "not sound" (limit 1e-3 mm/day over the first piece: 0.36 mm). **The words of 436 do not cover them:** there is no ice at the start, but the sea at the poles starts just below freezing, and after one step a cell there is covered to 0.29 with ice [m: 1200 W/m² and 3000 K]. *Decided:* excused all the same, for these information runs only, where `first` finds the exact sum and nothing lies on the ground after step 2. *Corrected after `first`:* "zero" on 31 December was a number printed with four digits. It is 2e-9 to 1.4e-7 mm of snow [m], so the strict test refused all seven runs. **Decided by the coordinator, 1 January, before any run started: in items 4 and 6 at most 1e-4 mm counts as nothing on the ground. This limit was chosen after these numbers were seen.** The condition is there so that no extra rain lies on the ice; such a trace adds nothing to it, and the exact sum within 0.01 mm stays the proof. Information runs only, no judged run uses it; items 2 and 9 keep exactly zero. It is named in front of each row. *Reason corrected on 2 January 2027, before items 4 and 6 were read:* what is excused is not only the first day's gap but a lasting one, fixed at step 2, about half of the first rain (0.65 to 1.29 mm in item 4, 0.58 to 0.59 in item 6 [m]); see the head of section 8. There is no mend (434).

**Ben 1: BT-Settl, the case is judged anew if the owner says so.** THAI protocol, Table 1 (Fauchez et al. 2020, p. 709): "2600 K BT-Settl with Fe/H = 0"; no gravity of the star is named. Ours: BT-Settl CIFIST2011, 2600 K, [M/H] 0, log g 5.0 (5.5 gives the same shares within 0.007), the file Hab 1 already uses, sha256 b5b770b4…1278. It is not in git; the recipe is `tools/star_spectra.py trappist1`. The correction moves a missed row (longwave 166.2, limit 166) towards met, by about 0.5 W/m² as estimated beforehand (section 6, D).

**Item 7.** The ends of its runs may be the spin-up of judged ones, with the guard that the judged run meets SPEC.md 9.5.2 on its own years. 0, 60 and 90° are compared with the paper; 23.5 and 54° are ours and named so. The change of sign is printed from the four tilts as frozen, and beside it from five.
**Our case against the paper** (Linsenmeier et al. 2015, Tables 1 and 2, sections 2.1 and 2.3). *The layer of water is 50 m in both.* The same: radius 6300 km, rotation 7.29e-5 /s, gravity 9.81, year 360 d, CO₂ 380 ppm, sunlight 1365 W/m², round orbit, no land, ocean albedo 0.069, no heat transport in the sea, ice albedo 0.7, thickest ice 3 m, T21. **Nothing was changed.** Different:

| | paper | ours | what it does |
|---|---|---|---|
| heat the water holds | 1030 kg/m³ × 4180 J/kg/K | 1000 × 4000: 7 % less | like 46.5 m of their water: seasons slightly larger [e], yearly mean hardly |
| ice | density 920, conducts 2.03 W/m/K; at least 0.1 m thick | 917, 2.034; no least thickness, and full cover only from 0.5 m on | thin ice covers only part of a cell, so less ice shows; matters at 0° only, no ice at the other tilts |
| ice, thickest | Table 1 says 9 m, Table 2 and the text 3 m | 3 m | the paper contradicts itself; 3 m holds for the runs in question |
| levels | 10 | 26 | not sized |
| ozone | its radiation has ozone (2.1); amount not printed | none | our stratosphere takes up less sunlight; ground not sized |
| physics | PlaSim: Kuo convection, its own clouds and radiation | our own, tuned on Earth | the likely source of the differences in the rows [g] |
| start | not copied: given for the sweep of sunlight only | warm sea, here from an old end state | small once settled [g] |

**Item 2's name:** "met with an older set-up, not judged again". Its runs here are information.

**Started before the owner's answers (advisor's decision, 1 January).** `constants` and `judged` stand as "pending" in `winner.toml.txt` and stay so in the frozen record. Program and constants are today's defaults, nothing was switched; if the constants change, the runs are made again.
- **Nothing is read before the answers,** information runs included; only health: running, return codes, Courant number above or below 0.8, disk. `tools/planet_gate.py` blocks `planet_round.py read` and the six single-run tools for this folder.
- **The answer is given once,** with its date, in `answers.toml.txt` beside the record, committed first. A change after that commit is refused; so is reading after a "no" to the constants.
- **What we look at** (`done.txt`, `status`) holds no result. **Not opened before the answers:** a run's `yNN.log` (its warnings give the global temperature), `failed` (the reason of a stop, e.g. humidity), `diagnostics.csv`, `run_health.json`, `checks.txt`.

**The owner's answers: one line each in `winner.toml.txt`, `[answers]`.** `freeze` and the queue refuse while `constants` or `judged` has no answer, and if `constants` is neither "yes" nor "pending". What they say is part of the frozen record: **it can't be changed afterwards,** and the reading tool refuses if it was (only `first_day` may still be filled in). Nothing counts as judged until the coordinator says so.

| line | question | default | effect on hours |
|---|---|---|---|
| `constants` | Does the round run with today's constants and 2.4 h? | yes | none |
| `judged` | Are Hab 1, Ben 1 and both of item 5 judged, everything else information? | "none" until answered | none; it must be there before the freeze |
| `first_day_46` | *The coordinator's:* is the first day of items 4 and 6 excused although a little ice forms at the poles? | **answered: yes, 1 January** | none |
| `first_day` | Is the first day of a judged fresh start over open water left out of the water closure? | no | none. **No run of this round waits for it:** Ben 1 has no water, Hab 1 misses 0.005 mm and item 5 0.0005 mm [m], far below the 0.36 mm at which the limit would bite |

**After the word:** fill in the answers and `open = false`, then `bash tools/planet_round.sh prepare` (write, commit, states, freeze, commit, push, first), then `start`.
