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

## 5. The long T42 Earth test for 12 h (questions 332, 355 and 356, decided 2026-12-28; FROZEN 2026-12-29 with section 7, before any start)
**The repair of the made energy has passed (stage C, question 396).** Program, cases, start, number of years and the wording of the rules in numbers: section 7. Nothing below was changed; where section 7 fills a gap, it says so.

**The pair.** 12 h against a 2.4 h control of equal length: same repaired program with **the energy repair switched on in both**, same start, yearly pieces.
**The case is stage C's: step 1 of the ladder, with the repaired roughness of the sea for heat and vapour** (also the case of the three 12 h years). **This is not today's defaults: that key is off by default. So the test speaks for the model with that repair, and the result must say so.**

**Shorter step in both, from the start.** SPEC.md 9.8 (line 1900) asks for a shorter step when the horizontal Courant number passes 0.8; the 12 h years reached 0.799 at 15 min. Asked: the largest usual step for which 0.799 × step/15 stays below 0.75, so below 14.1 min.
- **10 min** (0.533). "Usual" = a step that a case file of the project uses: 30, 20, 15, 10, 8, 7.5 and 5 min; 10 min was used at T42 in `ms10_fast_paper_t42.toml`. 12 min would also satisfy the number (0.639) and cost less, but no case uses it.
- **Taking 12 h as the default at T42 would therefore mean taking the shorter step too: a second default, with its price in speed and its own effect on the climate.** At 7.5 min the balance at the top did not matter by its rule (−0.35 ± 0.46 W m⁻²), but the convective rain fell by 20 % (`time-step-convergence.md`, the ordered year). 10 min was never run on the Earth.

**Length.** A year at 15 min took 2.2 to 2.5 h on 4 threads (measured). At 10 min at most 1.5 times that, 3.3 to 3.8 h (estimate; the minutes per year are measured before the start and printed for both runs).
- Six judged years after two left out: 26 to 30 h, over 24 h. Five judged: 23 to 27 h. Four judged: 20 to 23 h. **Six if they fit under 24 h, else five, else four; the 10 min step is timed first** and the number said before the start. If fewer than four fit, the owner is asked.

**Stop rule, checked after every year. The 12 h run has "not held" at the first of these:**

| | not held if |
|---|---|
| Courant number, horizontal | a step above the model's own limit of 1. Above 0.8: SPEC.md 9.8 asks for a still shorter step, so the run stops there too and the word is "not held" |
| Courant number, vertical | a step above 1; steps above 0.8 are listed |
| the run | the model stops itself, or a value is not finite |
| energy near the cut-off, 200 hPa | **a hook:** the last three waves carry more energy than the three before them, beyond 2.8 standard errors; **or growth:** their ratio to the power law rises from year to year beyond 2.8 standard errors of the slope |
| temperature of skin and air | more than 5 K beyond the control's smallest or largest. This catches runaway values only; the 5 K are a guess |

With four years the slope rests on four points and its error is itself uncertain; monthly values are used for it. The control must therefore be run first or beside.

**Reading, after the last year:**
1. **The frozen sheet of the T42 years.** Allowances are those of two years against two times √(2/n): × 0.71 for four years, × 0.58 for six. Rows whose scatter comes from two pairs of years only stay weak evidence.
2. **One false word (rule of question 351):** exactly one Earth row "worse" by at most 1.5 allowances is **undecided**; two more years of both runs then decide that row alone, once. More rows or a larger miss: **not passed**. "Better" counts for nothing. If these years take a run past 24 h in sum, the owner is asked first; pieces do not get round that. (They would.)
3. **The old spectrum rule, unchanged, with its old word.** "Energy piles up" counts as "worse" and goes to the owner as an **open harm**; the same number is printed for the control. We know that the three 12 h years already had this word (1.07 of the power law, no hook). It is not counted in point 2, **but it is never silent: whenever it is said, the final word carries it ("held, with energy piling up at 200 hPa").**
4. **Made energy:** within ±0.10 W m⁻², the smoothing's own share at most 0.01, both runs.
5. **Rain on the driest land** beside the gate's own range, 315 to 396 mm a year (from snapshots).
6. **Speed:** minutes per year of both runs, and of 2.4 h at 15 min.

**The step's own effect, a comparison beside it:** the new control (2.4 h, 10 min) against years 8 and 9 of the energy repair's own Earth (2.4 h, 15 min, branch `energy-smoothing-repair`, stage C), both on the repaired program. The older years are without the repair and would mix two changes.
- **Same case in both (question 356, decided):** stage C and this pair both run on step 1 of the ladder with the energy repair on, so only the step differs.
- *It is weak:* four years against two have 0.87 of the chance error of two against two, so hardly less than the T42 reading had. A change of the balance at the top below about 0.5 W m⁻² or of the driest land's rain below about a sixth would not be seen. "No change seen" is then no proof that the step does nothing.

**Decided:** questions 355 and 356 in all points; the vertical limit and the 5 K are accepted as written.

## 6. Result (read once on 2026-12-29; information only, no proposal)
Both runs ended with return code 0 after 12 years, in 18.8 h. The allowances were pushed at 11:22 (7ca08ae), before the 12 h years were opened. Halves of the unchanged run against each other: 0 of 39 rows beyond.

**First line by the rule of section 4: CLEAR GAIN AND CLEAR HARM. Gain: rain of the 13 regions. Harm: too much evaporation of land; too much rain on land.**

### 6.1 Rows of the Earth sheet
Errors, smaller is better:

| row | 2.4 h | 12 h | change | allowance | word | chance error 2.4 h; 12 h |
|---|---|---|---|---|---|---|
| evaporation by region and month, W m-2 | 29.3 | 30.6 | +1.3 | 1.49 | no change seen | 0.47; 0.39 |
| sensible heat by region, W m-2 | 31.0 | 31.0 | -0.0 | 1.08 | no change seen | 0.34; 0.35 |
| evaporation of Amazon and Congo, W m-2 | 1.3 | 2.8 | +1.5 | 1.54 | no change seen | 0.48; 0.59 |
| evaporation of land, distance from the reference, W m-2 | 18.8 | 21.5 | +2.7 | 0.86 | **worse beyond the allowance** | 0.27; 0.34 |
| runoff share of land rain | 0.106 | 0.106 | -0.000 | 0.0089 | no change seen | 0.0028; 0.0045 |
| 2 m temperature by region and month, K | 3.36 | 2.94 | -0.42 | 0.232 | **better beyond the allowance** | 0.072; 0.100 |
| too warm in local summer, all land (may be negative: colder), K | 1.09 | 1.07 | -0.03 | 0.220 | no change seen | 0.069; 0.076 |
| rain, all land, \|ln\| | 0.255 | 0.300 | +0.045 | 0.0212 | **worse beyond the allowance** | 0.0066; 0.0090 |
| rain, 13 regions, \|ln\| | 0.589 | 0.481 | -0.108 | 0.0431 | **better beyond the allowance** | 0.0135; 0.0115 |
| rain, driest class, \|ln\| | 1.094 | 1.159 | +0.064 | 0.0392 | **worse beyond the allowance** | 0.0123; 0.0276 |
| rain map, 1 - correlation | 0.254 | 0.240 | -0.014 | 0.0155 | no change seen | 0.0049; 0.0087 |
| net balance at the top, W m-2 | 0.54 | 0.26 | -0.28 | 0.376 | no change seen | 0.118; 0.045 |

Values:

| row | 2.4 h | 12 h | change | allowance | word | chance error 2.4 h; 12 h |
|---|---|---|---|---|---|---|
| jet, north, Dec-Feb, 200 hPa, m/s | 39.2 | 41.5 | +2.3 | 0.97 | **higher** | 0.30; 0.41 |
| its latitude, deg | 33.5 | 33.4 | -0.0 | 1.32 | no change seen | 0.41; 0.32 |
| jet, south, Jun-Aug, m/s | 41.5 | 44.7 | +3.2 | 1.17 | **higher** | 0.37; 0.30 |
| its latitude, deg | -33.0 | -32.8 | +0.2 | 1.19 | no change seen | 0.37; 0.22 |
| eddy kinetic energy, globe, m2/s2 | 64.8 | 70.3 | +5.5 | 1.19 | **higher** | 0.37; 0.42 |
| the same, 30-60N, m2/s2 | 81.9 | 89.5 | +7.6 | 2.72 | **higher** | 0.85; 0.39 |
| the same, 30-60S, m2/s2 | 73.1 | 84.3 | +11.2 | 2.04 | **higher** | 0.64; 0.43 |
| kinetic energy lost by the smoothing, W m-2 | 3.059 | 2.530 | -0.529 | 0.0389 | **lower** | 0.0122; 0.0078 |
| energy made in the air (minus: lost), W m-2 | 0.0827 | 0.0095 | -0.0732 | 0.00414 | **lower** | 0.00130; 0.00050 |
| rain, globe, mm/day | 3.218 | 3.318 | +0.100 | 0.0187 | **higher** | 0.0058; 0.0037 |
| rain, driest class, mm/yr | 352 | 375 | +23 | 13.8 | **higher** | 4.3; 10.4 |
| latent heat, globe, W m-2 | 92.8 | 95.7 | +2.9 | 0.55 | **higher** | 0.17; 0.12 |
| sensible heat, globe, W m-2 | 7.2 | 6.2 | -1.1 | 0.18 | **lower** | 0.06; 0.06 |
| sensible heat, open sea, W m-2 | 2.5 | 2.0 | -0.5 | 0.22 | **lower** | 0.07; 0.10 |
| latent heat, open sea, W m-2 | 113.6 | 117.4 | +3.8 | 1.04 | **higher** | 0.32; 0.21 |
| convective share of the rain | 0.179 | 0.171 | -0.008 | 0.0028 | **lower** | 0.0009; 0.0016 |
| cloud cover | 0.610 | 0.611 | +0.001 | 0.0015 | no change seen | 0.0005; 0.0008 |
| low cloud | 0.410 | 0.396 | -0.014 | 0.0027 | **lower** | 0.0008; 0.0005 |
| middle cloud | 0.242 | 0.226 | -0.016 | 0.0017 | **lower** | 0.0005; 0.0004 |
| high cloud | 0.401 | 0.417 | +0.016 | 0.0024 | **higher** | 0.0007; 0.0009 |
| cloud water and ice, g m-2 | 70.2 | 70.1 | -0.1 | 0.32 | no change seen | 0.10; 0.13 |
| outgoing longwave, W m-2 | 233.8 | 234.9 | +1.1 | 0.32 | **higher** | 0.10; 0.08 |
| absorbed sunlight, W m-2 | 235.8 | 236.6 | +0.8 | 0.18 | **higher** | 0.06; 0.11 |
| cloud effect on sunlight, W m-2 | -53.9 | -53.2 | +0.7 | 0.22 | **higher** | 0.07; 0.10 |
| cloud effect on longwave, W m-2 | 28.9 | 27.8 | -1.0 | 0.14 | **lower** | 0.04; 0.05 |
| humidity on rainless days, driest class | 0.389 | 0.385 | -0.004 | 0.0100 | no change seen | 0.0031; 0.0035 |
| grid-point storm index | 1.75 | 1.68 | -0.07 | 0.188 | no change seen | 0.059; 0.033 |

P4/P5: 22 of 25 rows pass in both; none lost, none gained.

- **The harm on land rain is close to the bar:** 2.1 allowances, the bar is 2. The evaporation of land has 3.1, the gain in the regions 2.5.
- Better by one to two allowances: 2 m temperature by region (1.8). Worse by one to two: rain on the driest land (1.6).
- 5 of 12 error rows and 21 of 27 values change. About two of 39 would by chance.

### 6.2 Stability and speed, years 3 to 12
| | 2.4 h | 12 h |
|---|---|---|
| largest horizontal Courant number; median day | 0.534; 0.343 | 0.553; 0.361 |
| largest vertical; median day | 0.471; 0.200 | 0.561; 0.233 |
| steps above 0.8; above 1 (both numbers) | 0; 0 | 0; 0 |
| skin, K | 181.0–334.8 | 187.3–333.7 |
| air, K (snapshots) | 162.7–316.9 | 162.2–317.1 |
| minutes a year, 1 thread | 92.7 | 93.0 |

### 6.3 Spectra, last waves l 19–21
| | 2.4 h | 12 h |
|---|---|---|
| 200 hPa: / power law; / three before; word | 0.06; 0.15; "cut hard" | 0.35; 0.41; "neither" |
| 850 hPa: the same | 0.05; 0.15; "cut hard" | 0.36; 0.40; "neither" |
| l 16–21 / our T42 Earth, 200 hPa; 850 hPa | 0.11; 0.13 | 0.71; 0.83 |

- **By the frozen rule the smoothing with 2.4 h is "too strong" at T21,** at both heights. No energy piles up with 12 h.
- With 2.4 h the loss reaches far down: at l = 15 only 0.43 (200 hPa) of the T42 energy is left, with 12 h 0.90.
- Both T21 runs have more energy than T42 in the longest waves (l 1–7 at 200 hPa); with 12 h somewhat less.

### 6.4 Made energy
**+0.083 W m⁻² with 2.4 h, +0.010 with 12 h** (made, in every one of the ten years). The step from 2.4 h to 12 h goes the same way as at T42 (there from −0.02 to −0.055, energy lost). So the nearly closed balance at 12 h may be two errors that cancel; it was not taken apart here.

### 6.5 Beside T42
| | T21, ten years against ten | T42, two against two |
|---|---|---|
| the same direction, beyond the allowance in both | high cloud +0.016, low −0.014, middle −0.016; driest land wetter (352 → 375 mm/yr) | +0.021, −0.011, −0.008; 303 → 375 (observed 116) |
| the same sign, at T42 within the allowance | evaporation of land +2.7 W m⁻² | +1.0 ± 0.9 |
| only at T21 | eddies +5.5 m² s⁻², jets +2.3 and +3.2 m/s, rain of the globe +0.10 mm/day | no change seen |
| not the same sign | rain of the regions better | +0.045 ± 0.061, no change seen |

### 6.6 Added afterwards, no words (`tools/earth_smoothing_t21_after.py`)
- Land: rain 996 → 1042 mm/yr (reference 772); latent heat 58.4 → 61.1 W m⁻² (39.5). Both were too high and rise further.
- **The gain in the regions is mostly India:** rain 0.36 → 0.94 of the observed, about two thirds of the gain of the row. Australia (1.77 → 1.14) and southern Africa (2.07 → 1.48) help too. Central Asia (2.00 → 2.50) and Europe (1.12 → 1.30) get worse.
- 2 m temperature: India +3.8 → +2.3 K, eastern US +4.3 → +2.5; Europe +2.1 → +2.8.
- Years 3–7 and 8–12 taken alone give the same signs in all five rows looked at (evaporation of land, rain of land, regions and driest land, temperature).

### 6.7 What it does not show
- Whether 12 h is the best value: no third value was run. Whether a longer step or another order of the smoothing would do better.
- An answer of the ocean: the sea surface is prescribed.
- **Why** land gets wetter and India gains its rain: cause unknown. Nothing was tested.
- T21 and T42 differ also in the roughness of the sea (repaired at T42 only), so "only at T21" may partly come from that.
- Not read: daily station rows, storms, 10 m air over the sea. The regions have 3 to 25 cells; India, Australia, southern Africa, Arabia and SW US have only 3 each, so the gain rests on few cells.
- The energy repair was in neither run. It changes the smoothing itself, so these numbers belong to the smoothing of today.

*Expected and found:* "too strong", more energy near the cut-off, a little higher Courant number and the clouds came as expected. **Not as expected:** I guessed no sign for rain and temperature, and both changed. The smoothing takes less kinetic energy out (3.06 → 2.53), as at T42 (1.71 → 1.31).

## 7. The long T42 test, made ready (2026-12-29; written before the start; the start waits for the coordinator's word)
### 7.1 The runs
| | |
|---|---|
| program | `toyclim_1f372f342b52`, sha256 fa7ebb49…, a copy of stage C's; nothing was built |
| cases | `cases/bench/smooth_t42/TEST_ONLY_earth_t42_2p4h.toml` and `..._12h.toml`; they differ in `[diffusion] tau` and the description alone. Against stage C's: step 10 min and less output |
| keys on in both | `[diffusion] conserve_energy`; the smooth-surface roughness of the sea for heat and vapour. Not today's defaults |
| start | one state for both: the gate's restart of day 2191.5, the one of stage C |
| years | model years 7 to 13; **7 and 8 left out, 9 to 13 judged (five)** |
| driver | `cases/bench/smooth_t42/TEST_ONLY_run.sh 13`: both side by side, 4 threads each, one folder a year, then the stop rule, then the next year |

- **Start states** (`tools/earth_smoothing_long_start.py`): the model refuses a restart with another step or smoothing, and reckons its time as steps × step. So the steps are × 1.5, the older of the two saved states is put 10 min back in place of 15 (straight line between the two, as in `restart_regrid.py`), and the settings record is changed. Checked: all arrays of both starts are the same bytes.
- **Timed,** 12 days, both side by side, another run of 4 threads beside: 31.3 and 31.5 s a day, so **3.2 h a year. Six judged years: 25.5 h, over 24 h. Five: 22.3 h. So five, by the written rule.** It is 1.7 h under the limit; stage C's years of the same case varied by 20 % with the load of the machine, so the pair can end above 24 h. The number of years stays five then.

### 7.2 Output
- **What the reading opens was logged**, file by file, on year 9 of stage C. Kept: hourly rain, low, middle and high cloud and the winds at 200 and 850 hPa; all climatology maps; the snapshots the rows use; stations. Left out: 17 fields of the hourly stream, the monthly budget folders, 17 snapshot fields. In years 7 and 8 only the winds, every 6 h, for the stop rule.
- **No row of the reading is lost and none is computed in another way.** Two groups of the ladder's sheet that this test never reads fall away: tropical storms, and the air 10 m over the sea.
- Half a day with the full and the thin output ends in the same state bit for bit.
- **Disk:** about 1.6 GB a judged year and 0.6 GB a year left out, so **18 to 19 GB for both runs** (estimated from the timing run and stage C).

### 7.3 The stop rule in numbers (`tools/earth_smoothing_long.py check`)
As in section 5. Where that left a gap:
- **Growth at 200 hPa** is looked for from the second judged year on, over the judged years only (years 7 and 8 hold the change from 2.4 h to 12 h itself): ln of last three waves / power law by month, less the mean of the same calendar month, a straight line in the year; "growth" above 2.8 standard errors. Months are taken as independent.
- **Hook:** the twelve months of the year just ended.
- **Temperatures:** the year just ended against the smallest and largest of all the control's years so far. The skin at every step, the air from the snapshots.
- If the *control* stops itself there is no word; the script stops and I report.

**Tried.** *On the eight saved years 8 to 11 of stage C and its control (15 min, 2.4 h), each against the other, for every number of years: silent in all 20 cases.* Largest growth 1.2 standard errors. Coldest skin of a single year 186.1 to 189.9 K, so the 5 K are wider than what years differ by. *On spoilt numbers: 11 of 11 fire, each for its own reason;* a vertical number of 0.95 is only listed.

### 7.4 The reading in numbers (`tools/earth_smoothing_long.py read`, once)
- Rows, allowances and formulas are those of the T42 years, imported and not edited; allowances × √(2/5) = 0.63. The ladder's sheet took 96 steps a day for granted; the tool gives it the run's own number.
- As in stage C, because section 5 leaves it open: the 13 rows are the 11 errors, humidity on rainless days (either way counts as "worse") and evaporation of land. **A row of section A missed, or a row of P4 or P5 lost, means "not passed"**; such a row counts as passed if it passes in every judged year.
- "Undecided" would ask for two more years of both runs, 6.4 h, so past 24 h: the owner is asked first. The script does not do it by itself. **Fixed now, as in stage C:** only the two new years (14 and 15) count, two against two, with that one row and its unscaled allowance; "worse" means "not passed", else the row holds. The other rows are not judged again; the stop rule goes on.
- **Tried on known years:** stage C, years 8 to 11, against its control, four against four: 13 times "no change seen", the largest 0.68 of the allowance (runoff share); all 18 values "no change seen"; P4/P5 the same rows in all eight years. Made energy: the control *without* the energy repair misses its own share (0.033 against 0.01), as it must. The sheet of year 9 repeats its older one in every row.

**Code review** (medium, 29 December, driver and tools): three findings. (1) A power cut could leave an empty end mark that read as "the model stopped itself": marks are now written whole or not at all, and a broken one means "year not finished". (2) `read` could have said "held" although the stop rule had not been read for a year: it now asks for a mark of every year. (3) The two more years of "undecided" were not provided for: fixed in words above, not in the script.

**Question 405 (decided 2026-12-29, 16:30, before the start):** the points filled in above are confirmed. Added:
- *The step's own effect* is read against stage C's years 8 to 11, information only. Years 10 and 11 were added after the decision on section 5 and before any comparison.
- *The final word carries:* "without the drying of falling rain (3a), which will be on in the tuning; the tuning's start run is where 12 h and 3a first meet".
- *24 h:* the pair starts as one timed at 22.3 h. If a run has computed 24 h and years are left, the year it is in is finished, the script stops at that restart (code 14), and the owner is asked; it goes on only with the file `owner_said_go_on`. Counted is the computing of the finished years; paused, asleep or switched off is not. Five judged years stay five.

**Driver read once more line by line** after these changes: four weak spots of my own, mended. A stop while a mark could not be written would have left the other model running; a finished model's process number stayed on the list of those to be ended; the time of a year with a broken mark was counted; a clock set back gave a negative step. All trials with the stand-in were made again, and new ones for the 24 h, the file of the owner, a pause (35 s of 62 were not counted, but for the 10 s of one step) and a mark that cannot be written. Not tried: the stop below 20 GB, which takes the same way as the time limit.

### 7.5 What this test will not show
- Whether the shorter step is needed at 12 h, or another smoothing time would do better.
- The behaviour of 12 h on today's defaults, on other planets, or with an ocean that answers.
- A slow growth of the last waves below about 3 % a year (2.8 × the 0.9 % seen with four years).

## 8. Beside the reading: what 12 h gains and harms (written 2026-12-30, after both runs had ended and before any of their years was read)
Asked by the coordinator with the order to read. Information only; **the word "held" or "not held" comes from section 5 alone.** Known before: the numbers the stop rule prints each year (Courant numbers, last waves at 200 hPa, extremes of temperature).

- **Tool:** `tools/earth_smoothing_long_extra.py`. *targets:* E1 to E8, J and its filters, E4n, by the project's own tools, unchanged. *sheet:* 94 rows of the ladder's sheet (rain in the tropics, heat into the sea and others). *polar:* air at 70–90° and 50–70° and in the tropics, five heights, two seasons.
- **Every number year by year;** five years against five; 95 % by Student's t from the scatter of the single years (2.306, eight degrees of freedom), years taken as independent. Words: "no change seen", "higher", "lower", with "better" or "worse" where an observed value exists. "(99.9 %)" marks a change beyond that level.
- **False words:** one in twenty. A single row at 95 % alone is no finding; the number of rows beyond is printed beside the number expected by chance.
- **Did the harm of T21 come again?** For land evaporation, rain of all land and rain on the driest land, by the rows and allowances of section 5: "yes" if worse beyond the allowance, "same sign, not seen" if worse within it, else "no". The same for the two gains, rain of the regions and 2 m temperature.
- **Code review of this tool** (medium, 30 December, after the reading of section 5 and before any row of this section was read): four findings, mended. (1) The scorecard inside `targets` wrote its map of climate classes into the runs; it is now held. The trial had already written it into the eight saved runs of stage C and the ladder: six new files, two overwritten, `climatology/koppen_earth_amip.npy`, all outside my folder. Reported, not removed. (2, 3) "Near 500 hPa" was a sigma level, wrong over Antarctica, and 850 hPa lies inside its ice: now true pressures, over cells where the air reaches that deep. (4) E4n must not rank runs (`cloud-water-limit.md`, section 8): its values are printed for each run, without a word on the change.
- **Tried again** on stage C, years 8 to 11, against its control: 1 of 160 rows beyond 95 % (winter low cloud), about 8 expected; the runs were not touched. The pressure interpolation agrees with an independent one to rounding at 4868 points. The mended lines had no second review.
