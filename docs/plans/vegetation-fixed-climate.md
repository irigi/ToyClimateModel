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

---

# Results (30 December, each part read once, limits above unchanged)

**In plain words.** The deserts come back. With rain that dries on its way down, the model's plant rule paints the Sahara and most of Arabia as desert; without it both were grass. The rule itself is good enough: with the real climate it agrees with the map of natural vegetation on 74 % of the land. It draws too much forest even then. And the map of 22 December did not "fail to settle": it had arrived and only trembled with the weather, because two years are too short a mean. All model numbers are from the untuned Earth, and the plants could not act back on the climate.

**Test: passed.** The six saved maps repeat to 2e-16. By monthly means, jump 4: land mean of the difference 0.007 (limit 0.02), 99.2 % same class (96), score 60.5 against 60.7, desert 1.9 against 2.0 %. Sahara with observed climate 30.0 %.

## V1: they return
| climate (untuned) | score | forest / grass / desert, % | desert found | right |
|---|---|---|---|---|
| control, years 8–9 | 61.0 | 69.2 / 29.2 / 1.6 | 10.9 | 82 |
| **3a, years 8–9** | **68.2** | 64.7 / 24.4 / **10.9** | **74.8** | **81** |
| 3b, years 8–9, beside | 66.1 | 63.7 / 27.0 / 9.3 | 56.4 | 71 |
| 12 h years 7–13, no 3a | 58.8 | 71.0 / 28.4 / 0.6 | 2.8 | 52 |
| 2.4 h years 7–13, no 3a | 58.3 | 71.9 / 27.4 / 0.7 | 2.3 | 39 |
| reference | | 44.2 / 44.1 / 11.7 | | |

Gain of "found" 63.9 points; the weather's spread is 6.3. The other tree rule gives the same deserts and a score of 70.0.

- Desert share with 3a (control; reference): Sahara 100 (11; 100), Arabia 73 (10; 82), central Asia **0** (0; 10), southern Africa 26 (12; 5).
- *Partly for a wrong reason:* the Sahara now gets 35 mm a year where 54 are observed. "Found" is higher than with the observed climate (58), so the deserts are somewhat too dry and reach too far south.
- *Missing:* 2.9 % of the land, four fifths of it in Asia, where 327 mm fall against 161 observed.
- *Added after the reading, no limit:* the plants' own rain is not in this. With 3a's rain times 1.13 (land rain of the coupled run) found is 71 %, times 1.5 66 %, times 2 58 %. The Sahara does not hang on a hair.
- The 12 h and 2.4 h years, whose energy repair is new, have no more desert than the control. The rain does it, not the other repairs. No saved set has all of them together.

## V2: the rule can do it
| climate | score | forest / grass / desert, % | found | right |
|---|---|---|---|---|
| **observed** | **74.1** | 61.0 / 31.9 / 7.1 | **58.3** | 96 |
| control with observed rain | 74.9 | 60.8 / 31.5 / 7.7 | 61.9 | 94 |
| control with observed temperature | 60.9 | 69.0 / 29.9 / 1.1 | 7.1 | 75 |
| 3a with observed rain | 74.9 | 60.7 / 31.2 / 8.1 | 63.7 | 92 |
| 3a with observed temperature | 68.5 | 64.4 / 25.3 / 10.3 | 71.9 | 82 |

- **The rain decides, the temperature hardly matters.**
- **Too much forest is mostly the rule's:** 61 % with the real climate against 44 in the reference; 19 % of the land is forest by the rule and grass (tundra, steppe, savanna) by the reference. The model's climate adds 8 points, with 3a 4.
- **So about 74 to 76 % is the ceiling.** 3a closes half of the way from 61 to 74.
- Inner Asia's desert is missing with the real climate too: there the rule is the limit.
- `gdd_a11` is a little better with the observed climate (76.0 against 74.1; 57.8 % forest).

## V3: weather alone
| means of | land mean of the change | 95th percentile | largest | land that changes class, % | |
|---|---|---|---|---|---|
| 1 year | 0.078 | 0.32 | 1.0 | 7.6 | 42 pairs |
| **2 years** | **0.056** | 0.23 | 1.0 | 5.1 | 6 pairs (0.052 to 0.061) |
| 3 years | 0.046 | 0.19 | 1.0 | 3.4 | 2 pairs |
| 5 years | 0.036 | 0.15 | | 2.4 | estimated |
| 10 years | 0.025 | 0.11 | | 1.5 | estimated |

- **Ratio 1.07.** The coupled run moved by 0.049, 0.052, 0.056 and 5.0 to 6.1 % of the land: the same as weather does where the plants never change. (Recomputed here, jumps 5 and 6 give 0.054 and 0.059, because the climate of jump 5 comes from a difference.)
- **No drift in the coupled run:** the maps of jumps 3 and 6 differ by 0.053, no more than neighbours. Its separate four-year means differ by 0.040, as the power law says for weather (0.040).
- The change falls with the root of the number of years (power −0.49). **"Largest change below 0.01" can't be met:** the *land mean* alone would need means of about 65 years (estimated), and the largest is 1 even with three.
- The noise of the monthly way (0.007) is small against all this.
- *Weak:* six pairs from two runs; bare plants' climate against a coupled one.

**Averaging the climate of all jumps so far** (coupled jumps 3 to 6), instead of starting anew each time: when two more years are added the map moves by 0.024, 0.016, 0.012 (4, 6, 8 years), the largest change is 0.34, 0.19, 0.23, and the score stays at 59.7 to 60.1 %.

## Proposal for a stopping rule (the owner decides; nothing is changed)
1. After the start and two jumps, each further jump uses the **mean climate of all years since then**, not only the last two.
2. Stop when that mean holds at least eight years, the last two years moved the land mean by less than 0.015, **and** the first and the second half of those years differ by no more than weather does (0.040 for four-year means here; to be measured again for the tuned Earth).
3. The map of the whole mean is the one that is scored, quoted with the spread of the halves.

Cost: 2 (bare start) + 4 (two jumps) + 8 = 14 model years, as many as the December run. The limits 0.015 and eight years were chosen **after** seeing these numbers, so they must be fixed for the tuned Earth before its run. The code can't do step 1 today; it would be a key, off by default.

**Figure** `docs/figures/PV/fixed_climate_deserts.png` (opened): four maps. Control: the Sahara and Arabia are grass with a few red specks. With 3a: a closed red Sahara down to about 15° N and most of Arabia; small red patches in western Australia, south-west Africa and Tibet. Observed climate: a red Sahara and Arabia, thinner than the reference, and grass in inner Asia and on part of the Arctic coast. Reference: also red in Iran, the Gobi and Peru, and grass over the Arctic, the steppes and east Africa, where every model map has forest.

**Review of the tool** (31 December, `/code-review` medium): no finding in it, no number changed; after moving two of its functions the three logs repeat word for word.
