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

## 5. DRAFT: the long T42 Earth test for 12 h (question 332, decided 2026-12-28; NOT to be started)
It waits for the repair of the made energy, which changes the same smoothing.
- **Pair:** 12 h against a 2.4 h control of equal length, both with the repaired program, today's defaults, same start, no other repair.
- **Length:** ten judged years after two left out would be 26 to 30 h per run (2.2 to 2.5 h a year on 4 threads, measured on step 1 and on the 12 h years), over 24 h. So by the decision as many as fit into 20 h: **two left out and six judged, 8 years, 17 to 20 h each on 4 threads.** To be timed again with the repaired program, and the number said before the start. On 2 threads a run would take twice as long, over 24 h.
- **Pieces of one year** (2.2 to 2.5 h), as at T21, so that a break costs little.
- **Held / not held (stop rule), each checked after every year. The 12 h run stops and has "not held" at the first of these:**

| | not held if |
|---|---|
| Courant number, horizontal | a step above the model's own limit of 1. Steps above the warning mark of 0.8 are listed |
| the run | the model stops itself, or a value is not finite |
| Courant number, vertical | *proposal:* a step above 1; steps above 0.8 are listed (11 in the three years read) |
| energy near the cut-off, 200 hPa | see question 355 |
| temperature of skin and air | *proposal:* beyond the control's smallest or largest by more than 5 K (a guess, no source) |

- **Reading after the last year:** the frozen sheet of the T42 years. Allowances are those of two against two times √(2/n), so × 0.58 for six years. **Rain on the driest land** is also set beside the gate's own range, 315 to 396 mm a year (from snapshots). Rows whose scatter comes from two pairs of years only stay weak evidence.
- **Question 355 (open):** the rule for the spectrum says "energy piles up" already for the three 12 h years that were read (1.07 of the power law; 0.78 of the three waves before, still falling to the end). **Taken over unchanged, the long test would fail on a result we know.** Proposal, to be decided before the start: not held if the last three waves carry more energy than the three before them (a hook), or if their ratio to the power law grows from year to year beyond 2.8 standard errors; the word of rule (A) is printed beside it.
