# What the investigation week found (for the owner, 2026-12-28)

Started 26 Dec 2026 19:00, fixed end 2 Jan 2027 19:00. All runs are finished. This week was for information only: nothing was judged again, no default was changed, nothing was tuned.
"Machine hours" are the computer's time, "agent hours" the time a Claude worker needs to build something. "Estimate" marks a number nobody has measured.

## 1. In short
- **One of the four failures has a strongly supported main cause, though not proven by our own rule:** the dry planet (Ben 1). Our formula for heat radiation holds back too much heat in dry air.
- **One is partly explained:** air pressure (item 9). Our grid was too coarse and our smoothing too strong. With the study's grid, smoothing and sunlight we reach the edge of its range.
- **Two have no known cause:** the planet with one side always lit (item 1), and the tilted planets (item 7).
- **We found a fault in the model's core:** the smoothing makes a little energy out of nothing, everywhere, and more over high land. On Earth it is small.
- **We found a set-up fault in a test we count as passed** (item 2). Its effect is not measured.
- Two repairs were built and neither passed: the showers and the plants' resistance to losing water.

## 2. Where the planet tests stand
Eight tests count (1 to 7 and 9). With more than two failures the plan stops us from going on to the next milestone. Four have failed.

**What would have to happen to get down to two failures.** Items 1 and 7 have no known cause, so they would be the two. Then everything else must go right:
- Ben 1 is cured, and Hab 1, the other half of item 3, passes as well;
- item 9 passes a new judgment;
- items 4, 5 and 6 all pass at their first judgment;
- item 2 still passes with the correct set-up.

**I think the odds are small,** because each step can fail and there is no room for even one miss. This is my judgment, not a calculation. Finding the cause of item 1 or 7 would give us room.

| Test | State | Remark |
|---|---|---|
| 1, one side always lit | failed | cause unknown |
| 2, rotation, sunlight, gravity | passed | judged with sunlight, freezing and smoothing that differ from the study |
| 3, dry planet Ben 1 | failed | cause strongly supported |
| 7, tilted planets | failed | cause unknown |
| 9, air pressure | failed | partly explained |
| 4, 5, 6 and the wet planet Hab 1 | **never judged** | see below |

The four unjudged ones were ordered on 18 December and left to me to schedule on 20 December. I didn't do it. All are machine hours, estimated on the coarse grid, and up to four times more if a planet settles slowly (Hab 1: up to twice).

| Test | What it asks | Machine hours, and what stands in the way |
|---|---|---|
| 4 | do three rotation speeds give the study's three wind patterns? | 14–30; the rule for naming a pattern isn't written |
| 5 | does a planet of a red star freeze over at less sunlight? | 9–20 for the direction only; no case and no star spectrum yet |
| 6 | do clouds gather on the lit side and cool it? | 14–30; in a trial run that cloud was too dim |
| Hab 1 | a wet planet against four other models | 5–8; the trial run had not settled |

None of these can solve the count by itself, because four have already failed.

Item 3 has two halves: Ben 1, a dry planet, and Hab 1, a planet with an ocean. The plan counts them as one test.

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
- **On the coarse grid** the study's sunlight alone changed nothing we could see (+0.5 ± 0.9).
- **Open:** about 2 degrees to the middle of the study's range. Whether grid and smoothing are one effect or two. Why the corrected case has more extra heat high above the poles (1.1 to 2.3 degrees; 9 on the coarse grid).
- **How our case still differs:** 26 levels instead of 30, the weight of water vapour is left out, our own damping at the top.
- **Your choices that touch it:** smoothing, and which case is the judged one. It uses the study's own simple heat radiation, so a new longwave changes nothing here.

### One side always lit, item 1
- **Judged:** the coldest place on the night side has 227.8 K; about 240 is needed, 237 at least.
- **Tried and out as the whole cause:** the smoothing (the air over the pole is about 9 degrees too cold; a share of 2 to 3 is not excluded, the whole is), the mixing near the ground (less mixing made the pole 11 degrees colder), and the heat radiation (it is the study's own formula).
- **Open:** the cause. **No fourth candidate is named, and I offer no further search.**
- **How our case differs:** weight of water vapour, the way vapour is carried, a coarser grid (the study: T85 with 30 levels), another filter.
- **Your choices that touch it:** a repair of the near-ground mixing could make it worse.

### Tilted planets, item 7
- **Judged:** the poles should become warmer than the equator from about 54 degrees of tilt (6 either way). Ours do so from 42.1.
- **Where the numbers come from:** 54 is in our plan and the 6 is our own spread rule. A study I had not used before (Ferreira and others, 2014) supports "near 54": there, at 54 degrees, the equator is still slightly warmer than the poles. Ours has poles 16 degrees warmer.
- **Found:** at 54 degrees neither the year's sunlight nor the winds make our poles warm. The poles lose less heat to space. Whether clouds cause that or follow from it can't be told.
- **Our heat-radiation formula, checked offline under clear skies:** it lets out too little heat at the poles, by about 4 to 5 W/m² more than at the equator. That is the right direction, but small beside the difference of 16 W/m² we would like to understand. **Word fixed beforehand: "small, undecided", close to our limit of 5.** It is not the fault of the dry planet, which sits in dry air. This planet is mostly under cloud, and clouds were not checked.
- **Settled:** 23.5 and 54 degrees. The planet without tilt was not, after 50 years, but it can't change the 42.1.
- **How our case differs:** 50 m of water without currents (Ferreira: a full ocean); ice above 3 m is thrown away; no ozone.
- **Your choices that touch it:** two possible runs, see question 10.

## 4. The model makes energy
- **Cause shown:** the smoothing of the temperature does not keep the energy. It acts everywhere; high land makes it larger.
- **Size, in W/m², where our limit is 0.5:** Earth at most 0.03 on the finer grid and 0.05 to 0.11 on the coarse one. A test world with high land 0.30, the same world flattened 0.09.
- **Older invented worlds had up to 1.34.** We could not repeat that, because their height maps were not kept. That it has the same cause is likely, not measured.
- **Also seen:** a small loss (about 0.05) in some runs. Cause unknown, not searched.

| Way | Agent hours (estimate) | What it does |
|---|---|---|
| Correct the total at each step | 2–4 | closes the balance, hides where the error arises |
| Correct the smoothing itself | 3–8 | goes to the cause |
| Leave it and say so | under 1 | worlds with high land stay slightly too warm |

A repair needs the Earth tests again (about 40 machine hours). All judged planet runs again would be about 190.

## 5. Smoothing: 2.4 hours (ours) or 12
- **Only one other value was ever tried.** The 12 hours come from one study of a planet without land.
- **Earth, three years on the finer grid:** 12 of 13 measures show no change. One is slightly worse: rain in the driest lands goes from 303 to 375 mm a year (observed 116). Single years of the test itself lie between 315 and 396.
- **A warning sign:** small-scale energy starts to pile up in the high air (7 % above the expected curve). Smoothing is there to prevent just that.
- **Stability:** the run did not fail, but it came to 0.799 where the plan's mark for a shorter time step is 0.8. A second number, for up and down motion, went over 0.8 on one day. There is almost no margin.
- **Coarse grid:** there our smoothing was found too strong at both pressures of item 9. That grid was used for most planet tests, and 12 hours was never tried there on Earth.
- **Other models:** at the smallest waves ours is stronger than in nearly every full Earth model we listed for these grids. At medium waves it is close to one of them (CAM 3).

## 6. The other lines
- **Showers:** NOT PASSED, and by its rule this stage is ended. 9 of 11 column tests met everything; both thin-air columns missed. **Today's scheme misses the same rule in all 11,** because its rain depends on the length of the time step. The new form cures that in the nine, but over the sea it rains at every step instead of in showers, and the clouds are far too bright with today's settings. It never ran on the whole globe. It stays off.
- **Plants' resistance:** NOT PASSED, but it helps. The excess evaporation over land falls by about a third. The Amazon and Congo become too dry and summers 0.6 degrees warmer. It stays off.
- **Mixing near the ground in calm, cold air:** too strong against a standard test case. About 70 % of the excess comes from a mixed layer that is too deep. No rule we tried is inside the published range.
- **Rain that dries up while falling (from the days before this week):** the simple published rule brings the driest land from 303 to 166 mm a year (observed 116). Its verdict was "Main cause". Southern Africa gets worse and the Sahara a little too dry. It also makes the Earth take up about 5 W/m² less sunlight, which the tuning must balance. It is still off and waits for you.

## 7. What each repair would do to each test
| Repair | The four failures | Earth |
|---|---|---|
| New longwave formula | Ben 1: probably cured. 1 and 9: nothing. 7: perhaps a small help; that planet, already colder than in the studies, would probably get colder still | large: 2.5 W/m² less heat stays in, so it forces a new tuning. The model runs 2.2 times slower |
| 12 h smoothing | 9: better on the finer grid. 1 and Ben 1: no effect shown. 7: unknown | 12 of 13 measures unchanged |
| Repair of the made energy | none is expected to pass because of it | expected small, not measured |
| Showers, the form built | unknown for item 7; not tried on any of the four | no run on the globe; clouds too bright |
| Drying of falling rain | not tried on any of the four | driest lands much better, southern Africa worse; about 5 W/m² less sunlight taken up |
| Plants' resistance | none; these planets have no plants | drier air over land, warmer summers |
| Less mixing in calm air | 1: worse in the form tried. 9: no effect shown. 7 and Ben 1: unknown | could help the warm nights; not measured |

## 8. What only you can decide
### First: three questions that set everything else

**1. Which way?**

| Way | Tuned Earth, from your decision | What stays wrong |
|---|---|---|
| A. Repair the core, settle smoothing and rain, then tune | 2–3 weeks | Ben 1, items 1 and 7, the showers |
| B. The same, and beside it one longwave attempt with a fixed end | up to 5–7 weeks; your date | items 1 and 7, the showers; Ben 1 too if the attempt fails |
| C. Tune now without repairs | 1–2 weeks | everything in A, and the core |

In every way item 9 also stays failed unless you answer yes to question 4 and the new judgment passes. These times are my estimates.

- **I recommend B.** The longwave is the only repair known to force a new tuning, so B makes a second tuning least likely. **No way can promise a single tuning:** the showers, the plants and the near-ground mixing stay open, and repairing one of them later may ask for another.
- **B need not hold up the rest.** The repairs of A are built and tested while the longwave attempt runs. Only the tuning waits. If the attempt has not passed by your date, we tune without it.
- **The price of the longwave:** it would be the third try at this formula; the last two missed. The heating by ozone must be repaired with it, because with the new formula the air at about 26 km was 19 degrees too cold. Its tables must reach below −123 °C. The model becomes 2.2 times slower, and it already needs about 57 minutes for a model year where our target is 30.
- *If you don't answer:* the tuning keeps waiting.

**2. Smoothing of 12 hours as the default?** I recommend yes in principle on the finer grid, final only after the long Earth test has held with it, by a stop rule written beforehand. For the coarse grid I recommend the missing Earth test first; by my estimate less than half a machine day. A shorter time step would give back margin but costs speed; how much is not measured.
*If you don't answer:* 2.4 hours stays, and question 4 falls away.

**3. Repair the made energy, and how?** I recommend correcting the smoothing itself, before the tuning.
*If you don't answer:* it stays as a known fault, and a later repair means the Earth tests again.

### Then: questions that follow from these
**4. A new judgment of item 9 on the finer grid, with the study's sunlight and no freezing?** I recommend yes, under three conditions. It is a new and longer run, not the one already seen. Its error is fixed beforehand. It uses only the smoothing that is our default for that grid, so it depends on question 2; smoothing chosen for this one test would be tailoring. **The chance is about even:** we have seen −3.1 ± 0.2, and the edge is −3.0.

**5. Repeat item 2 with the correct set-up?** I recommend yes, after question 2. A coarse run takes about 2.3 machine hours, a finer one 18–24. It may turn a passed test into a failed one.

**6. The drying of falling rain (the simple rule) switched on before the tuning?** I recommend yes.

**7. The showers: keep today's scheme for this tuning?** I recommend yes. The new form is better on the time step, but its clouds are far too bright and it was never tried on a globe. A new design would add at least 1–2 weeks and may fail again.

**8. How is a short planet run shown to be settled?** The plan wants ten yearly means; only item 7 was tested that way. I recommend a written check for short runs, counted in Earth years, because some of these planets have a year of 1 or 6 days. Full length for all would take about 170 machine hours with new runs, or 100 if the old ones are continued.

*If you don't answer 4 to 8:* the tests keep their present state, and the tuning goes ahead with today's rain and showers.

### Last: questions that can wait until after the tuning
**9. Items 4, 5, 6 and Hab 1.** I recommend the coarse grid, because on the finer one each run with a 50 m ocean would exceed 24 hours. For item 5, only the direction at first, with the star's measured spectrum. Until then they count as open, never as passed.

**10. Item 7, two possible runs at 54 degrees:** another rule for low clouds (7–15 machine hours), or a wind-driven ocean (11–15 plus the ocean's own cost). I recommend the cloud run first, because the check under clear skies explains only little and the clouds are the largest open point.

**11. The mixing in calm air.** I recommend searching on, always tested on item 1 too. A repair found later could ask for a second tuning; until then it is carried as a known fault.

**12. Smaller points,** where your word on the order is enough: the showers' code into the main version, switched off; a second form of the plants' resistance; how cloud water is scored in the tuning (question 264; this one must be settled before the tuning starts); whether ice thrown away counts in the settling test (168 b); one longwave test that even the exact reference calculation misses (P3 criterion 2).

### Machine time
| Work | Machine hours (estimate) | Inside the weeks above? |
|---|---|---|
| Earth tests after the core repair | 40 | yes, A and B |
| Tuning | 5–7 days | yes, all ways |
| All judged planet runs again | 190 | no |
| Items 4, 5, 6 and Hab 1 | 42–88, more if slow | no |
| Item 2 again, item 9 again | not added up yet | no |
| Short runs to full length | 100–170 | no, only if you want it |
| Long final Earth runs, one with a full ocean | about 13 and 56, the 56 in pieces | no; they need your word |

**When could the planet milestone be reached?** At the earliest about 2 to 3 weeks after the tuned Earth, so 7 to 10 weeks from your decision by way B, and only if the whole chain in section 2 goes right. By A or C it can't be reached: Ben 1 stays failed beside items 1 and 7, unless somebody finds a cause for one of those.

## 9. How far to trust this
- Limits and words were fixed before each result was read. The tilted planets were extended after their first results were seen, by your order.
- I repeated the main numbers of each result from the saved files. I did not repeat everything: the split into clouds and humidity at item 7 is the worker's alone.
- Eight small reading tools had no code review: `item7_end`, `made_energy_read`, `earth_smoothing_after`, `item7_icecap`, `weaker_settling`, `tilt_budget`, `tilt_compare`, `tilt_lw`.
- "Not shown" means that we could not see an effect. It does not mean that there is none.
- **Two things you were told this week were wrong.** The near-ground mixing is not shown to be the cause of item 1: less of it made the pole colder. And the poles of the tilted planet do not get too much heat brought to them: they lose too little.
- Details and corrections: `docs/progress.md`, entries of 26 to 28 December.
