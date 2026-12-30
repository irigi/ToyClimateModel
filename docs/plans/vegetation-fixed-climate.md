# Vegetation against a fixed climate (V1 to V3): what is read, the limits, what each outcome means

30 December 2026, branch `vegetation-side-line`. Allowed by the owner on 30 December: V1 to V5, one thread, no coupled run, nothing switched on. **Committed before the first number.** Tool: `tools/veg_fixed_climate.py`, written after this text.

**Every number from the saved years is made on the UNTUNED model.** No verdict on a PV item, no criterion, no default, no tuning.

## The method
The model's own rule (tree share f*, vegetated share v*; `surface/vegetation/mod.rs`) gets a saved climate and gives a map; the map is classed and scored by the functions of `tools/veg_compare.py` (forest f ≥ 0.5, desert v < 0.2, else grass; reference Ramankutty & Foley 1999, ice left out; weights: cell area × land share). Tree rule `brovkin1997`, the judged one; `gdd_a11` printed beside it.

From a run's monthly means: 12 monthly temperatures (the model's months are twelfths of the orbit, as in the rule), the year's rain, and "never free of snow" where the least month has at least 1 kg/m² of snow (my choice; 0.01 and 10 are printed beside it).

**One way only.** The plants do not act back on the climate. A map here says what the rule would first ask for, not where a coupled run ends. More plants brought more rain in the coupled run, so V1 can be too dry.

## Climates read
| name | what | length | repairs it carries |
|---|---|---|---|
| veg | `tcm-wt-veg/out/pv/t42_acc_s1` to `s4`, and `t21_trial`, `t21_trial_gdd`: coupled runs with vegetation | climates of the jumps | none |
| control | `tcm-wt-maps/out/ladder/sea/years` and `year9`: years 8 and 9 | 2 years | smooth sea surface only |
| 3a | `tcm-wt-maps/out/ladder/rain/cam3/years`: years 8 and 9 | 2 years | smooth sea surface, evaporating rain (3a) |
| 3b | `tcm-wt-maps/out/ladder/rain/ifs/years`: the same with the other rain form, beside | 2 years | smooth sea surface, second rain form |
| 12 h | `tcm-wt-veg/out/smooth-t42/12h/y7` to `y13` | 7 years | smooth sea surface, energy, 12 h smoothing; **no evaporating rain** |
| 2.4 h | `tcm-wt-veg/out/smooth-t42/2p4h/y7` to `y13` | 7 years | smooth sea surface, energy; **no evaporating rain** |
| observed | `reference/derived/t42/{tas,pr}.npy`, T21 the same | means of many years | – |

3a against control differs in one thing, the rain. **No saved set carries all repairs together;** the tuned Earth will.

## Test of the tool (first; if it fails, stop)
1. **Exact.** The climate each jump used is in the restart files (`veg_last`). The rule on it must give the saved shares of all six restarts (T42 jumps 1, 3, 4, 6; both T21 trials, one with each tree rule): largest difference over land ≤ 1e-9.
2. **By the monthly way**, which V1 to V3 use. Segment 3 is exactly the two years of jump 4. Its monthly means must give the saved map of jump 4: land mean of the larger of |Δf| and |Δv| ≤ 0.02 (a jump moves 0.05), the same class on ≥ 96 % of the compared land, score within 1.5 points of 60.70, desert share within 0.5 points.
3. **Known number.** The observed climate at T21 on the reference's desert cells in the Sahara box must give 30 % of the cells at v* ≥ 0.2 (entry of 2026-12-19), within 1 point.

## V1. Do the deserts return with the repaired rain?
Read, at T42: the model's desert as a share of the compared land (reference 11.7 %); **found** = share of the reference's desert land that is desert in the map; **right** = share of the map's desert that is desert in the reference; the score; the same per box of `tools/water_budget.py`.

| outcome | limit | what it means |
|---|---|---|
| **They return** | 3a: found ≥ 50 % and right ≥ 50 % | The missing deserts of 22 December came from the rain. Steps 8 to 10 are worth their hours as planned |
| **Partly** | found ≥ 25 %, right ≥ 50 %, and found at least 10 points above the control | The rain is one cause. V2 says how much is the rule's |
| **They do not** | anything else | Either the rain is still too much or the rule draws the border elsewhere; V2 decides. Step 9 (green or bare Sahara) would then start from a wrong Sahara |

*Weather:* the seven 12 h years give three separate two-year means; the spread of "found" among them is printed. If the gain of 3a over the control is below twice that spread, V1 is called "not separable" whatever the table says.

## V2. How good can the rule be?
The rule on the observed climate, and with rain and temperature swapped one at a time against 3a and control, over all land.

| outcome | limit | what it means |
|---|---|---|
| **The rule can do it** | score with the observed climate ≥ 60 % and found ≥ 50 % | What is missing on the model's map is the climate's fault. Repairs of the climate can help |
| **The rule is the limit** | score < 60 % or found < 50 % | No tuning of the climate can bring a good map by right means. A MET with the model's climate then rests on errors that cancel. Said to the owner; the criterion stays |

Beside it: which part of too much forest and missing desert is the rule's (observed climate) and which the climate's (the rest).

## V3. Why does the map not settle?
In the coupled run the land mean of the change stayed at 0.049, 0.052 and 0.056 at jumps 4 to 6, and 5.0 to 6.1 % of the land changed class.

Read: the same two numbers between maps of **separate** two-year means of the 12 h and the 2.4 h years, whose plants never change. That is what weather alone does. Three two-year means in each run (years 7–8, 9–10, 11–12), so three pairs in each.

| outcome | limit (mean of the six pairs ÷ 0.052) | what it means |
|---|---|---|
| **Weather alone** | ≥ 0.8 | The coupled map has arrived and only trembles. More jumps change nothing; longer means do |
| **Mostly weather** | 0.5 to 0.8 | The rest is feedback of the plants or the different climate |
| **Not weather** | < 0.5 | The map still moves or swings by itself; longer means would not cure it |

Then, for a proposal only:
- the change with means of 1, 2 and 3 years (measured), the power law through them, and from it 5 and 10 years (**estimated**); whether the rule "largest change < 0.01" could ever be met;
- the coupled run's jump climates averaged (jumps 3 to 6; those of jumps 2 and 5 from the difference of the segment's mean and the last climate): how far the map of an average of 2, 4, 6, 8 years moves when two years are added.

*Weak points, known beforehand:* the fixed-cover years have bare land and other repairs than the coupled run; the monthly rain is a mean of six-hourly values, which adds noise of its own (measured by test 2 and printed beside the weather); six pairs of two runs are few.

**A new stopping rule is only proposed. It is the owner's.**
