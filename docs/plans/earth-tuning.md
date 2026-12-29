# The one Earth tuning: OUTLINE (checkpoint, 2026-12-29; the full plan follows after the coordinator's word)

Paper only: no model run, no default, SPEC.md or `docs/tuning.md` changed, nothing tuned. **Measured** = read from saved runs; **estimated** = from the saved offline screen of 17 Dec; **guessed** is marked.

## In plain words
After the repairs the Earth rains about right, but its clouds reflect too much sunlight. That extra reflection now hides another fault: under a clear sky the model keeps about 6 W/m² too much heat. If the tuning makes the clouds as bright as observed, the planet as a whole takes up too much heat, and a free ocean would warm. Both cannot be right at once with today's heat radiation. **Which of the two comes first must be settled before the first run (T1).** Cloud water will very probably stay too low in the subtropics whatever we turn.

## 1. Starting state (keys that then differ from main)
| key | pass rule | measured in |
|---|---|---|
| `ocean_scalar_roughness = "smooth"` (*owner's answer open, question 398*) | missed at B6 (0.604, limit 0.6), accepted by the owner as not blocking; all else met | ladder step 1, T42, years 7–9 |
| `reevaporation = true` (form `cam3`, 3a) | "Main cause": driest land 303 → 166 mm/yr | on step 1, years 7–9 |
| `conserve_energy = true` | all rows hold except A0 as first written; A0b holds | on step 1 **without 3a**, years 7–11 |
| `tau` 12 h **and** a 10 min step at T42 (*only if the long test holds*) | not judged yet | on step 1 without 3a; at 15 min so far |

**Never run together:** 3a with the energy repair, 3a with 12 h, 3a with a 10 min step. First run of the plan: the whole state, T42, 1 + 2 years, constants untouched; about 7 h on 4 threads (15 min step) or 10 h (10 min step), *estimated* from 6.5 h measured for 3a. It must keep every row of P4/P5 and of the ladder's part A. If not: stop, no tuning.

## 2. Constants
Effect near today's values per tenth of the range (*estimated*, rough: a smooth fit to the 1029 sets of `screen_new.json`, made on an older state; W/m²; "net" = heat kept at the top):

| constant | now | place in range | published values, opened | sunlight reflected by clouds, change of the effect | net | proposal |
|---|---|---|---|---|---|---|
| `rh_crit_upper` | 0.876 | 63 % | 0.70–0.80 (CAM 3.0, Table C.1, printed p. 199) | +1.4 | +0.7 | turn |
| `water_ratio` | 0.0406 | 79 % | none found yet | +0.4 | +0.9 | turn |
| `water_max` | 1.10e-4 | **4 %, at the lower end** | PlaSim holds 0.21e-3 kg/m³ at the ground (manual, eq. 3.99); not the same quantity | −3.3 | −3.1 | turn |
| `lts_intercept` | −0.598 | 38 % | −0.557 (Klein and Hartmann 1993, Fig. 13, p. 1603) | −1.0 | −0.8 | turn |
| `rh_crit_surface` | 0.947 | **99 %, at the upper end** | 0.88–0.91 (CAM 3.0, same table) | 0.0 | 0.0 | hold |
| `conv_coef`, `conv_max` | 0.186, 0.524 | 68, 45 % | 0.125 and 0.8 (PlaSim eq. 3.96; Slingo 1987, Table 1 and p. 904) | 0.0, −0.1 | 0.0, −0.1 | hold; look again, because 3a raises the showers' share from 14 to 33 % |
| `r_liquid` | 10 µm | – | 14 µm over sea, 8 over warm land (CAM 3.0, section 4.8.4) | not known | not known | **question T2** |

So **four constants**. The ranges stay those of `docs/tuning.md`; several there are our own, not published, and today's `rh_crit_upper` lies outside CAM's values. Not to be touched: radiation tables, 3a's constant (1e-5; CAM uses 5e-6 to 1e-5), convection, mixing, surface, snow, smoothing.

## 3. Targets (all *measured*; global means, T42)
| | today (gate, years 2–6) | step 1 | **with 3a** | observed |
|---|---|---|---|---|
| rain, mm/day | 3.39 | 3.29 | **3.02** | 2.69 (GPCP); row 2.4–3.4 |
| net at the top, W/m² | +3.15 | +3.4 | **+3.02** | +1.02 (CERES) |
| cloud effect, sunlight / heat | −45.7 / +23.4 | −45.0 / +23.1 | **−49.8 / +25.8** | −45.3 / +25.8 (CERES) |
| the same, tropics, net | −29.0 | −29.3 | **−33.8** | −14.6 (CERES) |
| cloud cover | 0.567 | 0.560 | **0.582** | 0.674 (CERES) |
| J, the score of the last tuning (smaller is better) | 16.6 | 20.5; 21.9 (single years) | **14.5** | 0 |
| P5 rows of 19 | 17 | 17 | **17** (snow and speed fail) | |
| **cloud water E4n, largest miss (limit 1)** | 3.99, undecided (4.17, fail, in year 7) | 4.39, undecided; 4.05, fail (single years) | **3.99, fail** | |

**Where the net error of +2.0 with 3a comes from** (`tools/energy_diag.py`): clear sky reflects too little +2.2, clear sky sends out too little heat +4.1, clouds reflect too much −4.4, clouds' heat 0.0.

J of 3a is from two years, that of step 1 from single years: not quite like for like. "Undecided" comes from the 5 % sampling check of E4n; scored regions fail there too.

**Conflicts**
1. **Brightness against balance.** Clouds as observed would leave the net near +7 (by the sum above). Balance near +1 needs clouds 6 W/m² too bright. No constant of section 2 mends the clear sky.
2. **Brightness against cloud water.** Of the sets within 3 W/m² of the observed brightness, the wettest hold 1.6 times (15–35° S) and 1.7 times (15–35° N) today's liquid (*estimated*, wider bands than E4n). E4n needs at least 2.6 and 1.7 times. So 15–40° S looks out of reach; 15–40° N and 40–60° S (needs 1.2) are at the edge. Ice is also below its bracket from 40° S to 40° N, and no constant of section 2 acts on ice alone. **By letter D this is then a known fault.**
3. **Rain against balance** was the tightest pair in December (3.38 of 3.4). With 3a it no longer binds.

**Scored (proposal):** cloud effects by latitude, tropics, cover, winter low cloud, E4n in place of E4. **Must hold:** all P4/P5 rows now passed, driest land, humidity on rainless days, closures. **Watched only:** winter sea humidity and the Hadley cells (the four constants hardly move them, but humidity alone makes up a third of J), stations, evaporation, southern Africa, heat into the sea.

## 4. to 7. In short, to be worked out
- **Rule:** start run; offline screen on its own state; at most 3 candidates (1 + 2 years) and one second round of at most 2; winner 1 + 5 years. A change counts only beyond the scatter of single years. Years 4–6 of the winner are the check and choose nothing.
- **Prescribed sea:** the heat into the sea by latitude is watched, never fitted. The 30 h coupled run changes no constant.
- **Grid:** tune at T42 only. The same constants are then read once on a T21 Earth, because the planets run there; a failure there is a question, not a second set.
- **Price (*estimated*):** start 7–10 h, candidates 20–50 h, winner 13–20 h, T21 about 10–17 h, coupled 30 h (allowed); no other single run over 24 h; 3 to 6 days with two runs side by side on 4 threads each. Disk about 2 GB per candidate without the `weather` stream (1.7 GB measured), with it over 10 GB.
- **Other planets:** the planets already run at T21 are run again with start and winner; only stability, energy, water and "moved by how much". Not priced yet. No benchmark number may choose a set.

## Not settled (questions for the coordinator)
- **T1.** What comes first: clouds as observed (net near +7, a free ocean warms) or the balance (clouds stay too bright and hide the clear-sky fault)? The last rule asked for both and could, because the clear sky was then only 4.9 off. *Proposed:* neither is forced; net stays within the old band −2 to +4, the clouds get no brighter than in the start state, and the clear-sky fault is written down for the own longwave table. This may need the owner.
- **T2.** May the droplet size be a fifth constant (10 to 14 µm)? Larger drops reflect less for the same water, so it is the only one that eases conflict 2. It is listed as tunable, but the last rule held it.
- **T3.** J with E4n in it: E4n was frozen as "not part of J". Its new place needs an edit of `docs/tuning.md`, and a cap, so that a miss of 4 that cannot be mended does not steer everything.
- **T4.** What if question 398 is answered no? Then 3a has no run on that state (only the older pair on the gate Earth), and the start run decides.
- *Not looked up yet:* published range for `water_ratio`; error of the observed global means; the screen's running time.

Sources of the numbers: `tools/p5_score.py`, `tools/cloud_water_limit.py` (frozen, one call, windows = the runs' own), `tools/energy_diag.py` on `ToyClimateModel/out/q56/t42_gate_x81` and `tcm-wt-maps/out/ladder/{sea/years,sea/year9,rain/cam3/years}`; output in `tcm-wt-tuning/out/tuning-plan/` (not in git); screen `ToyClimateModel/out/q56/screen_new.json`.
