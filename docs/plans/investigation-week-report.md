# What the investigation week found (DRAFT for the advisor, 2026-12-28; not yet given to the owner)

Started 26 Dec 2026 19:00, fixed end 2 Jan 2027 19:00. All runs are finished. This week was for information only: nothing was judged again, no default was changed, nothing was tuned.
Hours are machine time unless said otherwise. "Estimate" marks a number nobody has measured.

## 1. In short
- **One of the four failures has a strongly supported main cause, though not proven by our own rule:** the dry planet (Ben 1). Our formula for heat radiation holds back too much heat in dry air.
- **One is partly explained:** air pressure (item 9). Our grid was too coarse and our smoothing too strong. With the study's grid, smoothing and sunlight we reach the edge of its range.
- **Two have no known cause:** the planet with one side always lit (item 1), and the tilted planets (item 7).
- **We found a fault in the model's core:** over high land it makes a little energy out of nothing. On Earth it is small.
- **We found a set-up fault in a test we count as passed** (item 2). Its effect is not measured.
- Two repairs were built and neither passed: the showers and the plants' resistance to losing water.

## 2. Where the planet tests stand
The plan allows two failures. Four have failed, so the planet milestone can't be accepted as things are.

| Test | State | Remark |
|---|---|---|
| 1, one side always lit | failed | cause unknown |
| 2, rotation, sunlight, gravity | passed | judged with sunlight, freezing and smoothing that differ from the study |
| 3, dry planet Ben 1 | failed | cause strongly supported |
| 7, tilted planets | failed | cause unknown |
| 9, air pressure | failed | partly explained |
| 4, 5, 6 and the wet planet Hab 1 | **never judged** | see below |

The four unjudged ones were ordered on 18 December and left to me to schedule on 20 December. I didn't do it. All hours are estimates on the coarse grid, and up to four times more if a planet settles slowly (Hab 1: up to twice).

| Test | What it asks | Hours, and what stands in the way |
|---|---|---|
| 4 | do three rotation speeds give the study's three wind patterns? | 14–30; the rule for naming a pattern isn't written |
| 5 | does a planet of a red star freeze over at less sunlight? | 9–20 for the direction only; no case and no star spectrum yet |
| 6 | do clouds gather on the lit side and cool it? | 14–30; in a trial run that cloud was too dim |
| Hab 1 | a wet planet against four other models | 5–8; the trial run had not settled |

None of these can bring the milestone to "accepted" by itself, because four have already failed.

## 3. The four failures

### Dry planet, Ben 1 (part of item 3)
- **Judged:** 228.3 K. The other models with their allowed spread: 209.5 to 223.5 K.
- **Found:** with the new 54-term heat-radiation formula the planet has 215.2 K, inside the range. But that run missed two of our conditions by a little: it was not fully settled (1.03 degrees of drift, limit 1.0), and slightly too much of its air was colder than the formula is made for (1.08 %, limit 1 %). The formula has also not passed its own tests in moist air, so it is not usable yet. Two more model years kept the planet at 214 to 215 K.
- **Not the cause:** weaker smoothing (228.1 K, no change shown).
- **Word by the plan:** "undecided". Agreed wording for this report, after the result: "strongly supported, not established by the frozen rule".
- **How our case differs:** the star is a smooth curve, not a measured spectrum; heat absorbed by nitrogen alone is missing. The judged run lasted 3 years, and a stricter check calls it not settled, though it was near balance in its last year.
- **Your choices that touch it:** the new longwave formula.

### Air pressure, item 9
- **Judged:** going from 1 to 3 bar, the difference between equator and pole should shrink by about 5 degrees (2 either way). Ours did not shrink (+0.1).

| Set-up | Change, degrees |
|---|---|
| Coarse grid, as judged | +0.1 |
| Finer grid | −2.6 |
| Finer grid, the study's smoothing | −3.6 |
| The same, with the study's sunlight and no freezing | **−3.1 ± 0.2** |

- **Word fixed beforehand for the last row:** "at the edge of the paper's range". The step from −3.6 to −3.1 is within the scatter.
- **Open:** about 2 degrees to the middle of the study's range. Whether grid and smoothing are one effect or two. Why the corrected case has more extra heat high above the poles (1.1 to 2.3 degrees; 9 on the coarse grid).
- **How our case still differs:** 26 levels instead of 30, the weight of water vapour is left out, our own damping at the top.
- **Your choices that touch it:** smoothing, and which case is the judged one. It uses the study's own simple heat radiation, so a new longwave changes nothing here.

### One side always lit, item 1
- **Judged:** the coldest place on the night side has 227.8 K; about 240 is needed, 237 at least.
- **Tried and out as the whole cause:** the smoothing (a share of 2 to 3 degrees is not excluded, the missing 9 are), the mixing near the ground (less mixing made the pole 11 degrees colder), and the heat radiation (it is the study's own formula).
- **Open:** the cause. **No fourth candidate is named, and I offer no further search.**
- **How our case differs:** weight of water vapour, the way vapour is carried, a coarser grid (the study: T85 with 30 levels), another filter.
- **Your choices that touch it:** a repair of the near-ground mixing could make it worse.

### Tilted planets, item 7
- **Judged:** the poles should become warmer than the equator from about 54 degrees of tilt (6 either way). Ours do so from 42.1.
- **Where the numbers come from:** 54 is in our plan and the 6 is our own spread rule. A study I had not used before (Ferreira and others, 2014) supports "near 54": there, at 54 degrees, the equator is still slightly warmer than the poles. Ours has poles 16 degrees warmer.
- **Found:** at 54 degrees neither the year's sunlight nor the winds make our poles warm. The poles lose less heat to space. Whether clouds cause that or follow from it can't be told.
- **Settled:** 23.5 and 54 degrees. The planet without tilt was not, after 50 years, but it can't change the 42.1.
- **How our case differs:** 50 m of water without currents (Ferreira: a full ocean); ice above 3 m is thrown away; no ozone.
- **Your choices that touch it:** two possible runs, see question 9.

## 4. The model makes energy over high land
- **Cause shown:** the smoothing of the temperature does not keep the energy.
- **Size, in W/m²:** Earth 0.01 to 0.11. A test world with high land 0.30, the same world flattened 0.09. Some older invented worlds up to 1.34; our limit is 0.5.
- **Also seen:** a small loss (about 0.05) on planets without high land. Cause unknown, not searched.

| Way | Work by an agent (estimate) | What it does |
|---|---|---|
| Correct the total at each step | 2–4 h | closes the balance, hides where the error arises |
| Correct the smoothing itself | 3–8 h | goes to the cause |
| Leave it and say so | under 1 h | invented worlds with high land stay slightly too warm |

A repair needs the Earth tests again (about 40 h), and all judged planet runs about 190 h.

## 5. Smoothing: 2.4 hours (ours) or 12
- **Earth, three years at the finer grid:** 12 of 13 measures show no change. One is slightly worse: rain in the driest lands goes from 303 to 375 mm a year (observed 116). Single years of the test itself lie between 315 and 396.
- **Stability:** it ran without trouble, but reached 0.799 where our warning mark is 0.8. There is almost no margin.
- **Other models:** at the smallest waves ours is stronger than in nearly every full Earth model we listed for these grids. At medium waves it is close to one of them (CAM 3).

## 6. The other lines
- **Showers:** NOT PASSED, and by its rule this stage is ended. 9 of 11 column tests met everything; both thin-air columns missed. It cures the dependence on the time step, but over the sea it rains at every step instead of in showers, and the clouds are far too bright with today's settings. It never ran on the whole globe. It stays off.
- **Plants' resistance:** NOT PASSED, but it helps. The excess evaporation over land falls by about a third. The Amazon and Congo become too dry and summers 0.6 degrees warmer. It stays off.
- **Mixing near the ground in calm, cold air:** too strong against a standard test case. About 70 % of the excess comes from a mixed layer that is too deep. No rule we tried is inside the published range.
- **Rain that dries up while falling (from the days before this week):** the simple published rule brings the driest land from 303 to 166 mm a year (observed 116). Its verdict was "Main cause". Southern Africa gets worse and the Sahara a little too dry. It is still off and waits for you.

## 7. What each repair would do to each test
| Repair | The four failures | Earth |
|---|---|---|
| New longwave formula | Ben 1: probably cured. 1 and 9: nothing. 7: unknown | large; needs the tuning after it |
| 12 h smoothing | 9: better on the finer grid. 1 and Ben 1: no effect shown. 7: unknown | 12 of 13 measures unchanged |
| Repair of the made energy | none is expected to pass because of it | small, not measured |
| Showers, the form built | unknown for item 7; not tried on any of the four | no run on the globe; clouds too bright |
| Drying of falling rain | not tried on any of the four | driest lands much better, southern Africa worse |
| Plants' resistance | none; these planets have no plants | drier air over land, warmer summers |
| Less mixing in calm air | 1: worse in the form tried. 9: no effect shown. 7 and Ben 1: unknown | could help the warm nights; not measured |

## 8. What only you can decide
**First, the way:**

| Way | Tuned Earth, counted from your decision | What stays wrong |
|---|---|---|
| A. Repair the core, settle the smoothing and the drying of rain, then tune | 2–3 weeks | Ben 1, the showers; a new longwave later needs a second tuning |
| B. The same, with a new longwave attempt before the tuning | 5–7 weeks | items 1 and 7, the showers |
| C. Tune now without repairs | 1–2 weeks | all of the above, and probably a second tuning |

A new design for the showers would add at least 1–2 weeks to any way, and it may fail again. All these times are my estimates. The earlier ones (3–5 and 6–9 weeks from 26 December) assumed that the showers would pass. **I recommend B.** You wanted one tuning. The longwave is the repair with the best supported effect on a failed test, and it changes the Earth so much that a tuning done before it would have to be repeated. It can fail like the last one, so I would allow one attempt with a rule fixed beforehand, and then go on with A.

1. **Which way, A, B or C?** I recommend B.
2. **Repair the made energy, and how?** I recommend correcting the smoothing itself, before the tuning.
3. **Smoothing of 12 hours as the default on the finer grid?** I recommend yes, if a shorter time step or another measure gives back some margin. For the coarse grid I recommend no change until it is tested on Earth.
4. **May the corrected case on the finer grid become the judged case of item 9?** I recommend yes, with a fresh judgment by a rule fixed beforehand. You should know that we have already seen the likely result.
5. **Repeat item 2 with the study's sunlight, no freezing and its smoothing?** I recommend yes. At least one coarse run takes about 2.3 h; each finer run 18–24 h.
6. **How is a short planet run shown to be settled?** The plan wants ten yearly means, and only item 7 was tested that way. Full length for all would take about 170 h of new runs, or 100 h if the old ones are continued. I recommend a written check for short runs, counted in Earth years, because some of these planets have a year of 1 or 6 days.
7. **Does "never judged" count as failed, and is item 3 one test or two?** I recommend that it counts as open, never as passed, and that item 3 stays one.
8. **Items 4, 5, 6 and Hab 1: which, when, on which grid?** I recommend after the repairs, on the coarse grid: on the finer one each run with a 50 m ocean would exceed 24 h. For item 5, the direction only at first, with the measured star spectrum.
9. **Two runs for item 7?** At 54 degrees: one with a wind-driven ocean (11–15 h plus the ocean's own cost), one with another rule for low clouds (7–15 h). I recommend the cloud run first, because the clouds are the open point.
10. **Mixing in calm air: search on?** I recommend after the tuning decision, always tested on item 1 as well.
11. **Switch on the drying of falling rain (the simple rule) before the tuning?** I recommend yes, with the other repairs already in, and with its effect on the four planet tests measured afterwards.
12. **The showers: leave today's scheme, or start a new design?** I recommend today's scheme for this tuning. The form built this week should not go into it.

**Only your word on the order is needed for these:** whether the showers' code may go to main switched off; whether the plants' resistance is revised; how cloud water is scored in the tuning (question 264); whether ice thrown away counts in the settling test (168 b); one longwave test that even the exact reference calculation misses (P3 criterion 2).

## 9. How far to trust this
- Limits and words were fixed before each result was read. The tilted planets were extended after their first results were seen, by your order.
- I repeated the main numbers of each result from the saved files. I did not repeat everything: the split into clouds and humidity at item 7 is the worker's alone.
- Seven small reading tools had no code review: `item7_end`, `made_energy_read`, `earth_smoothing_after`, `item7_icecap`, `weaker_settling`, `tilt_budget`, `tilt_compare`.
- "Not shown" means that we could not see an effect. It does not mean that there is none.
- Details and corrections: `docs/progress.md`, entries of 26 to 28 December.
