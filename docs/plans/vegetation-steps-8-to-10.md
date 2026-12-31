# Vegetation, the map again and steps 8 to 10: ready to start, not started

30 December 2026, branch `vegetation-side-line` (V4 and V5 of the side line). **Steps 8 to 10 stay paused.** The winner's settings and the stopping rule are open.

**In plain words.** Everything that can be prepared without the tuned Earth is here: a switch that holds a given plant cover, a program that makes the cases from the tuned Earth's own case, runs them year by year and goes on after a break, and what we expect to see. When the tuning has its winner and the owner has said yes, a short list of open places is filled in and the runs can start.

## 1. What is there
| file | what |
|---|---|
| `[vegetation] coupling = "fixed"` | holds the cover of `init`, or of a restart that has vegetation. The plants do not answer. Without the key nothing changes |
| `cases/bench/pv/steps8to10.plan.json` | the plan; every `null` is open |
| `tools/veg_steps.py` | makes the cases, runs a job in yearly pieces, applies the stopping rule |
| `tools/test_veg_steps.py` | its tests, with a stand-in for the model |

**Why no finished case files:** a copy of today's settings would be out of date when the winner is known. The cases are made from the winner's own T42 and T21 cases; the program changes only what its doc lists and stops if a line it needs is not there exactly once. *The old cases* `t42_acceptance*`, `t42_forest_start`, `t42_desert_start` and `t21_trial*` carry the settings of 18 December and are kept as records.

## 2. The jobs
| job | step | start | cover |
|---|---|---|---|
| `map` | 7 again | the winner's T42 state at a year's end | first two years bare, then by the rule |
| `score` | 8 | end of `map`, its final cover | **held**; 1 + 5 years, to be joined by `tools/join_climatology.py` and scored by `tools/scorecard.py`, suites `earth_amip` and `earth_energy`. Beside it: the winner's own 1 + 5 years without vegetation |
| `forest`, `desert` | 9 | the same T42 state for both | all land forest, or bare |
| `WORLD_forest`, `WORLD_desert` | 10, T21 | cold, 50 m slab, sea ice, tree rule `gdd_a11` | the same |

The worlds: `worlds/testworld.npy` and two generated ones (question 130 (e)), better after the new plate rules.

**Stopping rule, either one** (`"rule"` in the plan):
- `last`: as the model does it, a number of jumps fixed beforehand (December: 6).
- `mean`: the proposal of `vegetation-fixed-climate.md`, not decided. The model has no key for it. The program works out the cover from the climates in the restarts and writes it into a *copy* of the restart; the model's own rule and exact climates, checked against the model's maps to 2e-16. **To score its map:** `tools/veg_compare.py RUN --trunc 42 --cover out/pv_steps/map/cover.npy`; without `--cover` the tool reads the run's last picture, which holds the model's own last jump.

## 3. To fill in before a start
1. From the tuning: `base_t42`, `base_t21` (cases), `state_t42` (restart), smoothing and step (they are in the cases).
2. A program built from main with this branch in it, and its checksum.
3. From the owner: the go-ahead; the stopping rule and its numbers; the tree rule for Earth; the runs over 24 h (each T42 job but `score`; the program stops at 24 h of computing and waits for the word).
4. The heights of the two generated worlds.
5. `python tools/veg_steps.py check PLAN`; then an hour's trial at T42 for the speed.

A job asks only for the entries it uses, so the map can start before the generated worlds are there. All jobs of one folder must rest on the same model, cases, state and rule (compared by content); `score` refuses a map that did not settle until the owner says otherwise.

**Hours, 4 threads at T42** (measured before the repairs, 2.2 h a year at a 15 min step; a quarter more at 10 min; estimated from that): `map` 14 years 31 to 39 h; `score` 15 to 19 h; `forest` and `desert` 12 to 14 years, 27 to 39 h each. T21 worlds 1.1 to 1.5 h a year on one thread, 13 to 21 h each.

## 4. Expected results
**All ranges come from the UNTUNED Earth or from papers.** They are expectations, not limits: nothing is tuned to meet them, and a miss is a result. *Width* says where a range comes from.

### The map again
| quantity | expected | source and width |
|---|---|---|
| agreement | 62 to 70 % | plant rule on the 3a years: 68.2 %; with the rain 1.13 times 67.3, twice 62.1; other tree rule 70.0 |
| ceiling | 74 to 76 % | the rule on the observed climate |
| desert, share of the land | 8 to 11 % (reference 11.7) | the same rows, 7.8 to 10.9 |
| forest | 62 to 76 % (reference 44) | the same rows |
| missing | the deserts of inner Asia | absent there with the observed climate too |
| change per jump, land mean, two-year means | 0.045 to 0.065 | weather alone 0.052 to 0.061, coupled run 0.049 to 0.056 |

**Reading:** below 60 % would mean that the plants' own rain undoes what the repair of the rain brought.

### Step 8, the Earth's score with vegetation (criterion: no row turns from pass to fail)
| with vegetation minus without | expected | source |
|---|---|---|
| net balance at the top | +1.5 to +3.5 W/m² | +2.6 (year 5 of the December run) |
| sunlight absorbed, clear sky | +4 to +6 | +5.3 |
| cloud effect on sunlight | −1 to −3 | −2.0 |
| land's latent heat | +8 to +14 | +11 |
| rain over land | +8 to +18 % | +13 % |

Widths: about a third of each number (guessed), since cover, rain and clouds will differ.
**Rows at risk:** net balance within ±8 (3a stands at +3.0, so about +5 to +7), global rain (3a 3.02 mm a day; the December run had 3.4). A row that turns is a **blocker**; it is reported with the map of the change and nothing is tuned.

### Step 9, forest start and desert start (a record)
| quantity, forest minus desert start | expected | source |
|---|---|---|
| North Africa, desert area | 0 to −7 million km² | Claussen (1998, Table 4), between his two solutions: sand desert −8.5, other desert +1.2; 0 if there is one |
| rest of the Earth | no difference beyond weather; perhaps central east Asia | Claussen, p. 555 |
| land temperature | 0 to −1.2 K | Fraedrich et al. (1999): all green against all desert, no equilibrium; an outer bound |
| land rain | 0 to +100 % | the same |
| land mean of the difference of the two covers | about 0.04 if there is **one** state (four-year means, weather alone) | V3; clearly more would mean two states |

**One state is the likelier outcome** (guess): our bare ground is as bright as Claussen's "desert" (0.20 to 0.22), whose start went to the green solution, not as his bright sand desert (0.35). Since 3a the Sahara is dry, so the one state would now be a desert. The sea is prescribed, so global differences are understated.

### Step 10, other worlds (a record)
No published numbers. The outer bounds of step 9 hold for the land. Expected: the two starts differ, if at all, at the edges of the dry belts; a difference of the covers below 0.04 to 0.06 counts as weather (Earth's number; to be measured on each world from its last climates). With a slab ocean the first years also carry the settling of the sea: **if the global temperature still drifts by more than 0.02 K a year at the end, the pair is reported as not settled.**

## 5. Known weak points
- Snow never reaches the glacier limit in runs of decades (question 182): with a forest start, polar land is forest until the first jump.
- Bare land has one brightness everywhere; snow-covered forest is too dark (question 181).
- Plants have no brake on evaporation (question 290): land evaporation moves away from the observations.
