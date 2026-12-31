# The one decision after the repairs: what goes into the tuning (2026-12-26)

For the owner, prepared by the coordinator, corrected by the advisor. Nothing here is ordered. All times are **estimates**. "Calendar" includes building, reviews and waiting for runs.

## 1. Where the Earth stands
All model numbers here are with the **sea temperature held** at its observed value.

| | model (ladder step 1) | observed |
|---|---|---|
| heat balance at the top, W/m² | +3.4 | about +1 |
| rain, globe, mm/day | 3.28 | 2.69 |
| rain in the driest land, mm/yr | 303 | 116 |
| heat used by evaporation over land, W/m² | about 60 | 39 |
| heat the ground gives to the air directly, globe, W/m² | 8 | about 24 (± 7) |
| share of rain from showers | about 15 % (globe) | about 60 % (tropics, by radar; Schumacher & Houze 2003) |

The fifth row belongs to the rain: the air loses heat to space, and what the ground does not give it directly must come from rain. The sea repair and plant resistance both act there.

## 2. Where the goal stands: the planet tests (milestone P7)
Four of nine tests are failed; **at most two may be**. After the tuning they are run again. What could move them:

| failed test | what is wrong | what could help |
|---|---|---|
| THAI Ben 1 (dry planet) | 228.3 K, the allowed range ends at 223.5 | **only E.** A test run with corrected dry-air radiation gave 212.9 K. No clouds, rain or plants there, so A to D do nothing |
| 7 (tilted planets) | changes sign at 45.7° instead of 54 ± 6°; three of five runs not settled | longer runs; A, C and E may move it, direction unknown |
| 1 (planet with one side always lit) | night side 227.8 K instead of 237 | C perhaps. Mostly too cold air over the pole, cause unknown. **Not E:** its heat radiation is prescribed by the test |
| 9 (air pressure) | about 3 K missing | **none of A to E.** Cause unknown |

**So the tuning alone is not expected to pass P7.** The nearest way to "two failures at most" is Ben 1 (through E) and item 7. Neither is sure.

## 3. What each item gives and costs
**A. Tuning.** Fits the clouds and the heat balance to the observed Earth again. Needed in any case. *5 to 7 days; 20 to 40 machine hours.*
*One small question must be answered before it starts:* how cloud water is scored. With the corrected comparison to satellites (E4n) today's Earth misses that line by 4.2 where 1 is allowed; with the old one it passes with 0.7. The corrected one is the honest one, and it makes the tuning harder. **Proposed: the corrected one.**
After it come, in all three ways alike: a pair of long runs for the climate's sensitivity (about 13 h) and the coupled ocean (last time about 56 h for 50 years, in pieces of 8 to 13 h). **Over 24 h together, so they need your word.**

**B. First rain form.** Driest land 303 → 166 mm/yr. *Built; runs inside the tuning.* Against it:
- the limit for humidity was met by a hair (+0.019 of +0.024; the second year alone +0.0235);
- clouds reflect 4 to 5 W/m² more sunlight, which the tuning must take up;
- southern Africa moves away from the observations;
- it was judged with today's showers and must be judged again if they change.

The second form only "contributes", makes Arabia and Australia worse, and is not proposed.

**C. Showers and convective cloud.** Showers last one or two time steps, and the cloud formula hangs on that. *1 to 2 weeks, uncertain; 15 to 30 machine hours.* The highest risk of all:
- there is no design yet and no published ready-made answer;
- it needs new cloud constants, so it cannot come after the tuning without repeating it;
- the tropical circulation (Hadley cell) collapsed once when this part was changed (22 November), so a short look on the globe comes before any Earth year;
- the result may still depend on the time step: with the trigger off, showers were still 42 % shorter at half the step.

*Early stop:* 3 to 4 days for a design from the sources and column tests, with the rule fixed beforehand. If the column fails, C ends there.

**D. Plant resistance.** Takes 5 to 14 of the 24 W/m² too much off the evaporation of land (offline; "undecided" by its rule). *2 to 3 days; 5 to 10 machine hours.*
- *General model:* it would be tied to the plant cover, so it is zero on a world without plants. The strength per plant (67 s/m) was fitted to the Earth's rivers; that stays its weak point.
- The paused vegetation steps 8 to 10 would then build on it.

**E. New longwave attempt.** *1 to 2 weeks, uncertain, with the ozone heating beside it.* See sections 4 and 5.

## 4. What the longwave year says about E
- **The Earth's weather hardly changes:** rain +0.002 mm/day, 2 m temperature −0.13 K.
- **The heat balance falls from +3.4 to +0.8 W/m².** The tuning can reach that too, without the cost in speed.
- **The high air gets worse:** at about 26 km from 12 K too warm to 19 K too cold. Probably today's weak cooling hides ozone heating that is too weak. Not proven, but one fact points the same way: today's model is coldest at the very top over the *summer* pole (173.5 K), where ozone should warm the air.
- For the Earth E is no cure. **For other planets it has never been measured.**

**A cheap test, proposed for any of the three ways:** Ben 1 once with the new form, *about 2 machine hours*. Then, if you wish, item 7 (all five planets about 80 machine hours at 4 threads, so your word again). Items 1 and 9 need no test. Information only: no verdict, nothing tuned on a planet.

## 5. Speed
Target: 30 min per model year (8 threads, idle machine).
- *Today:* 57 min was the last measurement on an idle machine (mid-December); parts were made faster since, but not measured again. On the busy machine of 25 December about 77 min.
- *With E:* **2.2 ± 0.2 times slower**, measured on 25 December in alternating short runs, on the busy machine.
- A, B and D: nothing expected. C: unknown.

## 6. Three ways
| | order | tuned Earth | planet tests read again | good | bad |
|---|---|---|---|---|---|
| **1. Tune now** | A with B | 1 week | about 2 weeks | soonest | the shower fault stays; tuning repeated if it is mended later |
| **2. Showers first, with a fixed end** | C (stop after 3 to 4 days if the column fails, 2 weeks at most) and D beside it; B judged again; then A | 2 to 4 weeks | 3 to 5 weeks | most likely only one tuning | C may fail; then way 1 follows |
| **3. Everything first** | C, D, E with ozone; then A | 5 to 8 weeks | 6 to 9 weeks | the only way that also works on Ben 1 | two uncertain items, slower model |

"Read again" does not mean "passed". The coupled ocean runs are not in these times.

**Proposal of the coordinator and the advisor: way 2, with the cheap test of Ben 1 at once.** The cloud constants of today were chosen with the shower fault inside, and the rain form was judged with it. If the new form brings Ben 1 into its range, E is put before you again before the tuning starts, because a tuning made before E would have to be repeated after it.

## 7. Known, and not in this list
- Cloud water as a quantity of its own (#65): waits for your word.
- Air over the Southern Ocean too warm near the water and too cold above; cause partly unknown.
- Smooth snow: built, did not pass, off.
- The sea gives too little heat in light wind; a limit of the present formula.
- The smallest roughness of the sea is an Earth length; matters only in thin air.
- Bare ground is probably too rough for heat; up to 6 W/m² over land.
- The field data used to check land evaporation: their authors ask to be contacted if a paper is written.
