# Amendment C to the plan of the Earth tuning (draft, 2026-12-31)

**VALID ONLY WITH THE OWNER'S YES TO C. Until then: stop, no tuning.** The plan (`docs/plans/earth-tuning.md`, branch `tuning-plan`) stays as it is word by word; only what stands here is added. Written after the start run was read and before any constant was checked or any set computed on its state.

**In plain words:** today's settings themselves miss two limits of the plan by a little. With C the tuning goes on all the same, but every new set of constants must keep all the limits, these two included. If none does, the tuning is over for January and today's constants stay.

## 1. What C says
1. **The stop is lifted, no limit is.** The start run's two misses stay recorded: horizontal Courant number 0.858 (limit 0.8), humidity of the driest land on rainless days 0.3481 (limit 0.347).
2. It goes on from the end of the start run's year 14, smoothing 2.4 h, step 15 min at T42 and 20 min at T21.
3. **Every candidate and the winner must hold every limit of section 1 of the plan as written.** No margin, nothing is read a second time, no other years are taken.
4. **Where the start run misses a row, the written number decides, never the start's own value.**
5. **No winner after the rounds the plan allows:** the tuning is ended for January, today's constants stay, the planet round starts with the start state. No third way. The three more years of step 7 of the plan are then not run.

**Days and years, for a candidate with year 15 left out and years 16 and 17 read**

| limit | read over |
|---|---|
| horizontal Courant number ≤ 0.8, vertical ≤ 1 | **any step of all three years, the left-out one included** |
| skin and air temperature, not finite, model stop | all three years |
| 200 hPa (last three waves ≤ 1.14, hook, growth), 850 hPa | the 24 months of the two read years |
| P4/P5 rows, made energy, driest land (rain ≤ 210 mm/yr, **humidity ≤ 0.347**) | the mean of the two read years; the rows of the sound run in each of them |
| the smoothing's own share ≤ 0.01 W/m² | the last restart |

**Printed only** (`tools/tuning_rounds.py misses`): for a candidate that is thrown out by the Courant number or the humidity, its distance from the limit beside the scatter between its years. It changes no verdict.

## 2. The rows of the plan that compare with the start run

"Relative": measured against the start run, as the plan writes. "Number": the written number decides, whatever the start run has.

| row | place in the plan | reading |
|---|---|---|
| Harm: a named row lost excludes the candidate | section 5 | **number.** A row the start run misses is missed by a candidate too if it is beyond the number. This is where C matters: humidity ≤ 0.347 |
| The limits of section 1 (Courant number and the others) | sections 1, 5 | **number** |
| Northern snow and computing time | section 1 | as written: "failing already and not counted" |
| H2: clouds' part of the sunlight error no larger than the start run's | section 5, step 3 | relative; the plan has no number. Start run: −4.40 W/m², so at most 4.40 |
| N1, energy rows, rain ≤ 3.4 mm/day, cloud shape | section 5, step 3 | number. N1 in the screen: the start run's exact net (+2.60) plus the offline change |
| Third pick: J below the start's, nearest today's constants | section 5, step 4 | relative (J 17.01) |
| Winner beats the start run beyond chance | section 5 | relative; the larger of the two runs' differences between years (start: 0.79 in J) |
| J without cloud water not worse beyond chance | section 5, letter D | relative (13.87; years 13.37, 14.42) |
| Harm: E terms worse beyond chance | section 5 | relative, and only named; it excludes nobody |
| Most P4/P5 rows, then lowest J | section 5, step 6 | among the candidates that are allowed |
| Regions at the cap | section 5 | fixed by the start run: 15–40° N (2.54) and 15–40° S (3.96) |
| Years 4 to 6: winner still better in J, loses no row | section 5 | J relative, against the start's years 4 to 6; "loses no row": **number** |
| Winner at T21: a named row lost is a question | section 6 | **number**, and as written a question, not an exclusion. The start state already misses both rows of the driest land at T21, so this question is likely |
| Planets: a crash or a broken closure the start state does not have | section 7 | relative, as written |
| Single changes of `rh_crit_surface`, `conv_coef`, `conv_max` by more than 0.5 | section 2 | change against today's constants; a question |
| Check of today's constants (0.005; 2 W/m²) | section 5, step 2 | number, against the run's own maps |

**The screen cannot see the two missed rows.** Neither the Courant number nor the humidity on rainless days can be computed offline. They are read only in the candidates' runs.

## 3. Restart and years
- **Candidates start from the end of the start run's year 14** (`t42_2p4h/y14/restart`, day 5113.5). The plan says "from the start run's restart" and does not say which one; its end was taken in `tools/tuning_rounds.py` before the run was read. It is the same time of year as the start run's own beginning (day 4017.75).
- **Years compared:** candidates 16 and 17 against the start's 13 and 14. The sea is the same every year, the weather is not; the rule for chance is made for that. The start's years 15 to 17, if they are run, are its "years 4 to 6" and are not used to judge a round. The winner's are 18 to 20.
- **The screen's year:** the plan says "year 2", the second year of the start run: **year 13** (days 4383 to 4748.25), the first read one; the tool takes it by itself. So the screen looks at the state one to two years before the candidates start. It is the start run's own state, as the plan demands. *No other year is named in the plan, and none was chosen by a result.*
- **T21:** unchanged. The winner's Earth starts from the same state as `t21_2p4h` (end of year 12) and has the same years 13 to 18; year 13 is left out in both.

## 4. To be confirmed with the yes
- **Years 4 to 6 of the winner.** The plan writes the limits for two read years, here there are three and none is left out. *Proposal, before any number:* Courant number and temperatures over every step of the three years, named rows on their mean, the waves over all 36 months. The limits tool reads two years only and would have to learn this; not needed before round 1 is judged.
- **How much room the two rows leave.** *Measured:* the start run's two years have 0.357 and 0.339 in humidity, and of 25 model years looked through with 2.4 h and 15 min one (the start run's first) passed 0.8; the highest of the others was 0.799. *Guess:* a candidate whose constants leave the deserts' humidity as it is would miss 0.347 about as often as not. So "no winner" is a likely end, also for a set with a better score.

## 5. Commands (none has been run)
`P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python`, `S=out/tuning/start`

First, in `/home/blue-whale/Projects/tcm-wt-screen` (9 workers; minutes):

    nice -n 10 $P -I tools/tuning_screen.py $S/joined_2p4h --score $S/start_2p4h.json --exe out/tuning/toyclim_screen --check --workers 9

Only if that says CHECK PASSED, the screen (0.3 to 0.6 h, *estimated*):

    nice -n 10 $P -I tools/tuning_screen.py $S/joined_2p4h --score $S/start_2p4h.json --exe out/tuning/toyclim_screen --json out/tuning/screen_r1.json --workers 9

After the checkpoint with the picks, in `/home/blue-whale/Projects/tcm-wt-tuning` (3 × 3 threads, 6.5 to 8 h, *estimated*):

    $P tools/tuning_rounds.py plan r1 ../tcm-wt-screen/out/tuning/screen_r1.json owner-decision-C-stop-lifted
    TUNING_SET=r1 nohup bash cases/bench/tuning/run.sh start > out/tuning/r1/start.log 2>&1 &

The word passes over the start run's two recorded misses, number by number, and over nothing else. Without it, with another word, or if the start run's reading showed any other miss, there is no round. `plan more LANE SCORE.json` refuses a candidate that breaks a limit, N1 or H2, loses a named row, is not better in J beyond chance, or is worse in J without cloud water beyond chance; no word lifts that. Limits that could not be read are no verdict: the tool stops and says so.
Two runs are compared with `tools/tuning_score.py compare` **of this branch**: it now names a missed row of the driest land also where the start run misses it. The copy in `tcm-wt-screen` would pass over it in silence.
