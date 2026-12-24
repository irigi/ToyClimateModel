# Do the two switches of the convection share the blame? A column test (question 289)

A measurement, not a repair. Written on 2026-12-24, before any code or number of it. No default, no tuning, no 3-D run; nothing follows from the result without a new order.
Background: `docs/plans/convection-switch.md`. There, two switches were read in the code: **T**, the humidity trigger, and **M**, no mixing where convection would give no rain.

## 1. Columns, changes, steps
| column | what | why this one |
|---|---|---|
| **BOMEX** | trade-wind case, `crates/toyclim-core/examples/bomex.rs`, 26 levels, printed surface fluxes, 6 h (its run B1) | the missing shallow cumulus |
| **S5** | `docs/plans/time-step-convergence.md`: sea fixed at 290 K, wind 5 m/s, **no clouds** | steady, showers |
| **S2** | the same **with clouds** | differs from S5 by the clouds alone. The other cloudy column, S4, has a sea that answers, and question 278 saw such a column fall into a cold overcast state without the trigger; that would hide the answer |

| change | setting, all in the code already |
|---|---|
| **as is** | defaults: `bl_trigger_rh` 0.85, `shallow = "none"` |
| **T** | `bl_trigger_rh = 0` |
| **M** | `shallow = "shallower"` (Frierson 2007, eqs. 7–9) |
| **TM** | both |
| **R** (S2 only, beside it) | the cloud sees the convective rain **averaged over the last 3 h**, with the highest top of these 3 h (Slingo 1987, p. 904: his own number). No setting exists for it; test code only |

All at 15 and 7.5 min. S2, S5: 300 days, last 200 read, 4 starts 0.01 K apart (they are not independent runs, see that plan, 8b). BOMEX: one run each, it has no chance element. In all 8 runs of BOMEX and 72 of the other two.
**The column steps plainly forward.** The globe's leapfrog at 15 min acts like this column at 30 min (that plan, 8b, point 3).

## 2. Which exit each step takes
Read by asking the unchanged scheme, not by copying its formulas: the state that enters the convection is given to the same scheme with T off, and with T and the warming condition off. From what then acts follows the exit:

| exit | meaning |
|---|---|
| no buoyancy | CAPE = 0 |
| no rain, nothing | P_q ≤ 0 and nothing done |
| no rain, mixed | P_q ≤ 0, the non-raining mixing acts |
| no warming | P_q > 0, P_T ≤ 0 |
| trigger | P_q > 0, P_T > 0, humidity below 85 % |
| deep | raining convection |

**Built-in check, every step:** the CAPE of the asked scheme equals the one of the run bit for bit, and "deep" and "mixed" agree with the run's own indicators. Otherwise the program stops.
**A fault's exit is named** if it makes up at least 90 % [mine] of the steps without deep convection (S2, S5: last 200 days; BOMEX: hours 3–6), at both steps. Else "several".

## 3. Verdict words
### Showers (S2, S5)
Event = consecutive steps with raining convection. S = share of the convective rain in events of at most 2 steps. r = mean spacing in hours at 7.5 min over that at 15 min.

| word | rule, tried in this order | limits from |
|---|---|---|
| **cured** | convection on in ≥ 90 % of the steps at both step lengths | `rain-bursts.md`, section 2, "no bursts" |
| **does not cure, convection gone** | no raining step in the 200 days at one of the step lengths | showers that end because convection ends are no cure [mine] |
| undecided | fewer than 20 events at a step length | [mine] |
| **does not cure** | S ≥ 0.5 at both and r ≤ 0.6 | same plan, sections 2 and 3 |
| **cured** | S ≤ 0.25 at both and r ≥ 0.9 | same plan |
| undecided | else | |

A word holds if all 4 starts give it; else undecided.

### Missing cumulus (BOMEX)
Mean of hours 3–6. Band of the 11 large-eddy models at the layer limit near 1605 m, widened by the ratio of friction velocities as in `sea-air-dryness.md`: 0.31 to 4.36 · 10⁻⁵ m/s at 15 min.

| word | rule | from |
|---|---|---|
| **cured** | vapour flux at 1605 m within the band, flux at 2538 m below the band's lower edge at 1605 m, rain below 0.27 mm/day | band: published models. 2538 m: they have at most 0.01 there; the wider limit is [mine], because one coarse layer reaches from 1605 to 2538 m. Rain: the case has none; 0.27 mm/day is the water of the smallest flux in the band |
| **does not cure** | flux at 1605 m below the band, or rain of 0.27 mm/day or more | |
| undecided | else: it acts, but too strongly or too high; or 15 and 7.5 min differ; or the band without the MPI model gives another word | |

"Cured" speaks only of vapour getting out of the lowest 1.3 km. Humidity near the ground and at 1243 m is printed beside it (as is: 16.72 against 16.80–17.16, and 12.56 against 11.74–12.04 g/kg), without a verdict: the lowest layer is stirred too deep by another scheme, which no change here touches.

### Clouds from 3 h of rain (R)
**No verdict on a common origin**: it can neither end the showers nor mix air. Read: does convection go on, share of steps with convective cloud, and longwave, sunlight, net balance and cloud cover against S2 as is, limits 1 W m⁻² and 0.01 (that plan, section 3).
*Known trap:* the showers of S2 and S5 are about 12.5 steps apart, 3.1 h at 15 min and 1.6 h at 7.5 min. A window of 3 h therefore just misses closing the gap at 15 min and closes it at 7.5 min. A difference between the two steps is to be expected and is no finding.

## 4. Common origin
| outcome | rule |
|---|---|
| **shown** | one and the same single change, T or M, cures BOMEX, S5 and S2 |
| **refuted** | one single change cures S5 and S2 but does not cure BOMEX, and the other cures BOMEX but does not cure S5 and S2 |
| **refuted in part** | T, M and TM all read "does not cure" for one of the two faults (or both): these switches are not its origin. An "undecided" among them refutes nothing |
| **only together** | TM cures all columns of a fault, and neither T nor M cures any of them: named, counted as undecided |
| **undecided** | else, also if S5 and S2 disagree, or if the exit named in section 2 speaks against the cure (example: BOMEX cured by T while the trigger was never its exit) |

"Origin" means here: in these three columns.
**Expected (a guess):** T cures the showers and leaves BOMEX as it is; M acts in BOMEX and leaves the showers. So "refuted".

## 5. The unchanged model first
Standing step since 2026-12-24: every row is tried on the unchanged model before the limits are frozen.
1. **As is, both step lengths, all three columns.** S5 and S2 must read "does not cure", BOMEX "does not cure"; otherwise the row cannot show a cure and is mended now, openly.
2. The BOMEX run at 15 min must repeat the stored B1 to the byte (`out/sea-air/bomex/B1.csv` of the folder `tcm-wt-physfix3`), and the reading tool its numbers (16.72; 4.75, 4.52, 0.00, 0.00).
3. The rule must be able to say "cured": the 11 large-eddy models go through the BOMEX rule one by one. For the showers there is no such reference; the word is tried on made-up series in the tool's own test.
4. Exits and indicators agree in every step.

*The tools were reviewed on 2026-12-24 before anything was compiled or run (`/code-review`, medium): five findings, all right, all repaired. Two concern this plan: an "undecided" can no longer count as "does not cure" in section 4, and rows S5 and S2 above must show showers in every start at both steps, not merely "convection gone".*

Then the limits are frozen in a commit, and only then the changed columns run.

**Already known, so not blind:** S5 and S2 as is at both steps (spacing 12.4 and 12.5 steps in S5); BOMEX as is at 15 min; the column of question 278 (sea 2 m deep) with T off rains at every step without clouds and falls into another state with clouds; S2 with rain averaged over 2 h: longwave −41, sunlight −98 W m⁻².
Not known: any run with M in these columns, T in BOMEX, S2 or S5, and every exit but the trigger's in question 278.

### 5a. Unchanged model read, limits frozen (2026-12-24, before the changed columns ran)
**Every row holds; no limit was changed.** BOMEX at 15 min is B1 to the byte, its numbers come out again, all 11 large-eddy models read "cured".

| as is | 15 min | 7.5 min | exit |
|---|---|---|---|
| S5: spacing; convection on | 12.4 steps, 3.10 h; 0.081 | 12.5 steps, 1.57 h; 0.080 | trigger, all steps without convection |
| S2: spacing; convection on | 16.2 steps, 4.06 h; 0.062 | 16.0 steps, 2.00 h; 0.062 | trigger, all steps without convection |
| BOMEX: flux at 1605 m [10⁻⁵ m/s] | 0.00 | 0.00 | **no rain**, all of hours 3–6 (first step: trigger) |

All events are one step long. Largest residuals 1e-9 W m⁻² and 9e-18 kg m⁻² s⁻¹. Time: 48 s for 16 sea cases on 3 threads, so about 3 minutes for the 56 others.
- *Corrected:* section 3 says that the showers of S2 are 12.5 steps apart too. They are 16 apart. The trap of the 3 h window stays the same: it leaves gaps at 15 min (4.1 h) and closes them at 7.5 min (2.0 h).
- **Seen before the freeze, so not blind:** the tool's own test prints the exits of the changed settings over the first 20 days at 15 min. There M alone gave the same counts as "as is" in both columns, and T gave raining convection in 36 % (S2) and 65 % (S5) of the steps, the rest "no warming". No limit was touched after that.

### 5b. Result (2026-12-24, limits of 5a unchanged)
**Common origin, by the rule of section 4: REFUTED.** T cures the showers and not BOMEX; M cures BOMEX and not the showers. The exits agree: the showers stop at the trigger, BOMEX at "no rain".

| | as is | T | M | TM |
|---|---|---|---|---|
| **S5**, no clouds | showers | **cured**: rains at every step | does not cure; bit for bit "as is" | cured, bit for bit T |
| **S2**, clouds | showers | **cured**: rains at every step | does not cure; bit for bit "as is" | cured, bit for bit T |
| **BOMEX** | no flux | does not cure | **cured** | does not cure: it rains |
| flux at 1605 m, 15 / 7.5 min (band 0.31–4.36, with T 0.28–4.6) | 0.00 / 0.00 | 0.03 / 0.03 | 4.32 / 2.15 | 1.74 / 6.42 |
| rain, hours 3–6 [mm/day] | 0 | 0 | 0 | 1.46 / 0.57 |
| q, 0–397 m [g/kg] (band 16.80–17.16) | 16.72 / 16.72 | 16.47 / 16.44 | **16.13 / 16.26** | 15.41 / 15.64 |
| q at 1243 m (large-eddy 11.74–12.04) | 12.56 / 12.55 | 11.85 / 11.91 | 12.17 / 12.27 | 11.00 / 11.10 |

In S2 and S5 "no rain" never comes up as an exit in the 200 days, so M has nothing to do there. That is why it changes no bit.

**The rule says "refuted", but "separate faults" would be too simple. Read after the result, without a verdict:**
- **The cure of BOMEX by M is made of the same one-step pulses.** The mixing acts for one step, then the column has P_q > 0, and **the trigger blocks it** for the next 13–18 steps at 15 min and 11–19 at 7.5 min. The pulses are 3.5–4.75 h apart at 15 min and 1.5–2.5 h at 7.5 min: again counted in steps.
  Hours 3–6 hold one pulse at both steps, so the mean flux there halves with the step (4.32, 2.15), and 4.32 lies only just inside the band. The rule did not ask for a steady flux; that was a gap in it.
- **With both changed the mixing runs steadily**, at every step from hour 7 to 24, without rain; the flux at 1605 m is then 3.7–4.2 · 10⁻⁵ kg m⁻² s⁻¹ from hour 10 on at both steps, steady and of the size of the models' band. TM misses because raining convection fires in the first hours, up to and into the judged ones.
- So: *what starts* the fault is separate in each case (as the rule found), but the trigger also decides *whether the mixing can be steady* once it exists.
- **M dries the lowest 400 m further from the models** (16.72 → 16.13), as expected from the records. "Air too dry at 10 m" would get worse, in this column.

**What the cures cost in the column.** T in S2 fills the sky for good with convective cloud: longwave −26, sunlight −105 W m⁻², net from +44 to −34 W m⁻² (the sea is fixed). The convective cloud's numbers were tuned while it was there in one step of sixteen. In S5, without clouds, T changes longwave by +5 W m⁻² and rain from 2.06 to 2.28 mm/day.

**R, clouds from 3 h of rain (S2):** the showers stay. Longwave −39 / −46, sunlight −92 / −108, net −53 / −61 W m⁻² at 15 / 7.5 min; steps with convective cloud 6 % → 74 / 100 %. Same size as with 2 h (−41, −98). The difference between the two steps was expected (section 3).
The total cloud cover hardly moves (0.98 → 1.00): the column was overcast already, only thinner.

**What it says about the globe: nothing yet.** Output: `out/convswitch` (not in git), 62 MB; table `changed.txt`.

## 6. What the changes make worse, from the records
**A column cannot see any of this**, and a "cured" here outweighs none of it.

| change | made worse | made better |
|---|---|---|
| **M** (P4, 2026-11-22; **the trigger and the warming condition were not built yet**, so these runs were close to **TM**) | over a prescribed sea (T21) the **Hadley cell fell from 15.6 to 4.7 · 10¹⁰ kg/s** and the equatorial rain from 9.6 to 6.3 mm/day, cause never found. Earth T42: zonal rain correlation 0.820 → 0.663, storm index 1.90 → 2.04 (limit 2.0), cloud cover 0.497 → 0.450, net at the top to +11.3 W m⁻². More vapour in the column (23.9 → 25.4 kg/m²) | removes the build-up of CAPE. Its reason in the paper: less rain at the grid scale |
| **T** off (P5 sweep, means over 12 states) | net at the top +9.9 → +11.0 W m⁻², cloud cover 0.591 → 0.558. The frozen clouds were tuned with it on | zonal rain correlation 0.815 → 0.873 |
| **R** | 2 h mean: −41 W m⁻² longwave, −98 sunlight in S2; convection ended in S4 and S1. The clouds were tuned with the single step's rain | |

**M with T on has never been run in 3-D.** The collapse of the Hadley cell was seen without the trigger, so it belongs to the pair.

## 7. What it cannot say
Nothing on the storm index, on the air at 850 hPa over the tropics, on sea air at 10 m, or on whether the trigger makes the showers in 3-D. S2 and S5 have a sea of 290 K; the warm sea does not convect in this column at all. BOMEX is one state of the trades.

## 8. Tools
- `examples/bomex.rs` gets two options, `--keys` (lines for `[convection]`) and `--exits FILE`. Without them it is the program it was.
- `src/scm/tests_convection_switch.rs`, test code: runs S2 and S5, with the 3 h rain. It cannot be an example, because the column's cloud memory is private.
- `examples/common/exits.rs`: the asking of section 2, used by both.
- `tools/convection_switch.py`: writes the cases, reads them, gives the words.

The model's code is not touched, but for the one line that names the test module in `scm.rs`. Time: the first case is timed and the total reported before the rest starts.
