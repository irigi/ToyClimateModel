# The Earth on the coarse grid (T21) with weaker smoothing: 12 h against 2.4 h

Owner's order of 2026-12-28: an Earth test on the coarse grid, the result to the owner **before anything is changed there**. Branch `earth-smoothing`. The T42 years are in `earth-smoothing.md`. **Information only:** no pass, no verdict, no proposal for a default.
Sections 1 to 4 were written and pushed before the runs were started.

## 1. The runs
- **Two runs, equal but for `[diffusion] tau`:** `cases/bench/smooth_t21/TEST_ONLY_earth_t21_2p4h.toml` and `..._12h.toml`. No T21 Earth with today's defaults existed (the older ones are from before 2026-12-18), so the control is run too.
- **Case:** `t42_earth_default.toml` (today's defaults, prescribed sea) at T21 L26, step 20 min, T21 sea surface and ice. No repair key. *Difference to the T42 pair:* that one had the repaired roughness of the sea (ladder step 1), which is off by default.
- **Program:** the one of the T42 years (commit 2f0b206c6131, sha256 7762c585…). The changes in the code since then that I found are options, off by default. No build.
- **Start:** both cold, from the same state. A changed copy of a restart is not needed.
- **12 years; 1 and 2 are left out, 3 to 12 are read.** Each year is a piece with its own folder, continued from the restart of the one before (tried: 5 + 5 days end bit for bit as 10 days, on 1 and on 2 threads).
- **Speed (timed over 10 days):** 1 thread each side by side 8.9 s per day, 2 threads one after the other 4.4 s: equal. I run them **side by side, 1 thread each**: 0.9 h a year, about **11 h**, no piece over 1 h if the machine stays as free as in the timing. *(After the start: with the other lines at work 13.8 s per day, so 1.4 h a year and about 17 h.)*
- **If a run stops, that is the result.** No second value and no shorter step is tried. "Stops" means that the model ended itself. After a break of the computer, a kill or a full disk the script goes on with the unfinished year.

## 2. What ten years can show
One year against another differs by chance. Ten years against ten halve the chance error of the T42 reading (two against two): 0.45 of it if the scatter is the same. The scatter at T21 is not known before the control has run.
Not to be seen: an answer of the ocean (it is prescribed), rare events, and whether another step or a third value would do better.

## 3. What is read (`tools/earth_smoothing_t21.py`)
1. **Rows of the Earth sheet, as at T42:** twelve errors against observations (evaporation, sensible heat, runoff, temperature, rain, net balance), 27 values (jets, eddies, clouds, radiation, heat, storm index), all rows of P4 and P5 except the cost. *Not read here:* the daily station rows, the 10 m air over the sea and the storms. Humidity on rainless days uses the rain at the snapshot, not of 24 hours. Regions have 3 to 25 cells.
   - Score from the mean maps of the ten years; chance error by leaving out each year in turn, **from the 2.4 h run alone**; allowance = 2.262 × √2 × that error (95 %, 9 degrees of freedom).
   - Words as at T42: "better / worse beyond the allowance", "higher / lower", "no change seen". With 39 rows about two false words are expected.
   - **Order:** `control` reads the 2.4 h years, writes the allowances and tries them on odd against even and first against last years. They are committed and pushed. Only then `read` opens the 12 h years, once.
2. **Stability:** largest horizontal and vertical Courant number, steps above 0.8 and above 1, median day, smallest and largest temperature. Printed.
3. **Spectra:** rule (A) of the T42 reading, with the last waves l 19–21 against the power law of l 7–14: "energy piles up", "cut hard" or "neither". The middle third holds the storms themselves here, so the power law is a weak yardstick. Therefore a second one: the energy at l 16–21 against **our own T42 Earth (2.4 h) at the same waves**, where its smoothing hardly acts. The word for 2.4 h at T21 is **"too strong"** if it has less energy than T42 beyond 2.8 standard errors *and* 12 h lies closer to T42; "undecided" if less but 12 h is not closer; else "not too strong". *Limits:* T42 also resolves more, so it is no truth; its sea roughness differs.
4. **Made energy:** change of the air's energy and vapour minus top minus ground, year by year; a row of the values.
5. **Speed:** wall time per year of both.

## 4. First line of the report, fixed before the start
- **Clear harm:** an error row worse by more than *twice* its allowance, or more than three error rows worse beyond it, or a P4/P5 row lost, or more steps above Courant 1 than the control.
- **Clear gain:** an error row better by more than twice its allowance, or more than three better, or a P4/P5 row gained.
- A P4/P5 row that already passes in some halves of the 2.4 h run and not in others does not count; it is named as weak evidence. `control` finds these rows before the 12 h years are opened.
- Else "no clear gain, no clear harm". Both can be true. "Too warm in local summer" is left out, because it can change its sign.
- **A run that stops is a clear harm** if it is the 12 h run.

**Expected** (before the start): 2.4 h is "too strong" at T21; the energy near the cut-off rises several times; the Courant number a little; more energy is lost in the air, as at T42 (there three times as much). *Guess:* clouds change as at T42 (more high, less low); for rain and temperature I expect no sign.

**Code review (medium) before the start:** three findings, mended: a killed program would have counted as the model's own stop; a stopped 12 h run would have printed no result; one P4/P5 row near its limit could have made a "clear harm" by chance.

## 5. DRAFT: the long T42 Earth test for 12 h (questions 332 and 355, decided 2026-12-28; NOT to be started)
**It waits for the repair of the made energy. If that repair does not pass, this test does not start and the owner is asked.**

**The pair.** 12 h against a 2.4 h control of equal length: same repaired program with **the energy repair switched on in both**, today's defaults (or stage C's case, question 356), same start, no other repair, yearly pieces.

**Shorter step in both, from the start.** SPEC.md 9.8 (line 1900) asks for a shorter step when the horizontal Courant number passes 0.8; the 12 h years reached 0.799 at 15 min. Asked: the largest usual step for which 0.799 × step/15 stays below 0.75, so below 14.1 min.
- **10 min** (0.533). "Usual" = a step that a case file of the project uses: 30, 20, 15, 10, 8, 7.5 and 5 min; 10 min was used at T42 in `ms10_fast_paper_t42.toml`. 12 min would also satisfy the number (0.639) and cost less, but no case uses it.
- **Taking 12 h as the default at T42 would therefore mean taking the shorter step too: a second default, with its price in speed and its own effect on the climate.** At 7.5 min the balance at the top did not matter by its rule (−0.35 ± 0.46 W m⁻²), but the convective rain fell by 20 % (`time-step-convergence.md`, the ordered year). 10 min was never run on the Earth.

**Length.** A year at 15 min took 2.2 to 2.5 h on 4 threads (measured). At 10 min at most 1.5 times that, 3.3 to 3.8 h (estimate; the minutes per year are measured before the start and printed for both runs).
- Six judged years after two left out: 26 to 30 h, over 24 h. **So probably four judged, 6 years, 20 to 23 h a run.** The number is fixed after the timing and said before the start. If fewer than four fit, the owner is asked.

**Stop rule, checked after every year. The 12 h run has "not held" at the first of these:**

| | not held if |
|---|---|
| Courant number, horizontal | a step above the model's own limit of 1. Above 0.8: SPEC.md 9.8 asks for a still shorter step, so the test stops there too and is reported (my reading of "9.8 holds") |
| Courant number, vertical | a step above 1; steps above 0.8 are listed |
| the run | the model stops itself, or a value is not finite |
| energy near the cut-off, 200 hPa | **a hook:** the last three waves carry more energy than the three before them, beyond 2.8 standard errors; **or growth:** their ratio to the power law rises from year to year beyond 2.8 standard errors of the slope |
| temperature of skin and air | more than 5 K beyond the control's smallest or largest. This catches runaway values only; the 5 K are a guess |

With four years the slope rests on four points and its error is itself uncertain; monthly values are used for it. The control must therefore be run first or beside.

**Reading, after the last year:**
1. **The frozen sheet of the T42 years.** Allowances are those of two years against two times √(2/n): × 0.71 for four years, × 0.58 for six. Rows whose scatter comes from two pairs of years only stay weak evidence.
2. **One false word (rule of question 351):** exactly one Earth row "worse" by at most 1.5 allowances is **undecided**; two more years of both runs then decide that row alone, once. More rows or a larger miss: **not passed**. "Better" counts for nothing. If these years take a run past 24 h in sum, the owner is asked first; pieces do not get round that. (With four judged years they would.)
3. **The old spectrum rule, unchanged, with its old word.** "Energy piles up" counts as "worse" and goes to the owner as an **open harm**; the same number is printed for the control. We know that the three 12 h years already had this word (1.07 of the power law, no hook). It stands apart from the count in point 2 (my reading, to be confirmed: otherwise the known word would use up the one row that may be wrong).
4. **Made energy:** within ±0.10 W m⁻², the smoothing's own share at most 0.01, both runs.
5. **Rain on the driest land** beside the gate's own range, 315 to 396 mm a year (from snapshots).
6. **Speed:** minutes per year of both runs, and of 2.4 h at 15 min.

**The step's own effect, a comparison beside it:** the new control (2.4 h, 10 min) against years 8 and 9 of the energy repair's own Earth (2.4 h, 15 min, branch `energy-smoothing-repair`, stage C), both on the repaired program. The older years are without the repair and would mix two changes.
- **It does not hold as written (question 356, open):** stage C runs on step 1 of the ladder, which has the repaired sea roughness; this pair is planned on today's defaults, without it. Step and sea would both differ. Either this pair uses stage C's case (my proposal: the three 12 h years and the scatter behind the allowances come from it too, and the sea key is the same in all runs compared), or two or more extra years on today's defaults at 15 min are run, about 5 to 10 h more with the years left out.
- *It is weak:* four years against two have 0.87 of the chance error of two against two, so hardly less than the T42 reading had. A change of the balance at the top below about 0.5 W m⁻² or of the driest land's rain below about a sixth would not be seen. "No change seen" is then no proof that the step does nothing.

**Decided:** question 355 in all points; the vertical limit and the 5 K are accepted as written.
