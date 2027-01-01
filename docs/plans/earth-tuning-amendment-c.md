# Amendment to the plan of the Earth tuning: two limits corrected, the tuning goes on (2026-12-31)

**IN FORCE: question 450, decided by the owner on 31 December at 19:20.** The wording of the decision stands in `docs/progress.md` on branch `coord-rulings-2026-12-31b` ("QUESTION 450 DECIDED BY THE OWNER") and goes before this text. The plan (`docs/plans/earth-tuning.md`, branch `tuning-plan`) stays as it is word by word; what stands here is added. Written before any constant was checked or any set computed on the start run's state.

**Added on 1 January 2027 (question 455, owner):** the desert rain at T42 now has an allowance too, 210 + 31.637033/√n mm/yr; see `earth-tuning-years-4-6.md`. Where 210 stands below for T42, it is the rule before that date; no verdict made with it is read again.

**In plain words:** today's settings missed two limits of the plan by a little. The owner looked at both and found them badly written: one counted a difference far smaller than that between two ordinary years, the other counted two days of a year that no result reads. Both were corrected, for today's settings, every new set and the winner alike. The tuning goes on tonight.

## 1. What was decided
1. **As it was: the start run MISSED two limits under the wording of 30 December.** Horizontal Courant number 0.858 (limit 0.8, any step of all three years); humidity of the driest land on rainless days 0.3481 (limit 0.347). **The wording was corrected on 31 December, AFTER the result, by the owner.** Under the corrected wording the start run holds. It is not said that "it held".
2. **The reasons:** 0.001 above the limit against 0.018 between the two years; the Courant number was above 0.8 on two days of a year that no result reads; no step was above 1.
3. **The two corrected limits,** for the start run, every candidate and the winner, at T42:
   - *Humidity of the driest land on rainless days:* the limit stays 0.347. Missed only if the mean of the n years read is above **0.347 + s/√n**, one-sided, with **s = 0.006809** (34 years, 12 runs, 22 degrees of freedom; `earth-tuning-dry-spread.md`, rule and list pushed before the number, e40286a). **Rounds, n = 2: 0.3518. Winner's years 4 to 6, n = 3: 0.3509.** *Information only:* without the start run's own two years s = 0.006365, limit 0.3515 for two years.
   - *Horizontal Courant number:* 0.8 in the years that are read, 1 in the left-out settling year. In the winner's years 4 to 6 nothing is left out: 0.8 throughout.
4. **Every other limit and every value stays, all rows of T21 included.** Nothing else is read again. Where the start run misses a row, the written number decides.
5. It goes on from the end of the start run's year 14, smoothing 2.4 h, step 15 min at T42 and 20 min at T21.
6. **No winner after the rounds the plan allows: back to the owner with what was learned.** Not final for January.
7. **Rules may change, but before the results they judge are seen.** A row that looks badly written goes to the coordinator, the advisor and the owner before the next thing it judges is read.
8. **Known mild fault:** with the allowance, desert air a little too moist can pass. The three readings, 0.341, 0.349 and 0.348, sit at the limit.
9. **The 12 h smoothing is not reopened tonight.** Its miss in desert rain was within chance too and its score better; it gets a fair look later, with more years. (By the corrected tool it still misses one row, the desert rain: 232 mm/yr, limit 210.)

**Days and years, for a candidate with year 15 left out and years 16 and 17 read**

| limit | read over |
|---|---|
| horizontal Courant number | ≤ 0.8 in any step of years 16 and 17; ≤ 1 in any step of year 15 |
| vertical Courant number ≤ 1, skin and air temperature, not finite, model stop | all three years |
| 200 hPa (last three waves ≤ 1.14, hook, growth), 850 hPa | the 24 months of the two read years |
| P4/P5 rows, made energy, driest land (rain ≤ 210 mm/yr, humidity ≤ 0.3518) | the mean of the two read years; the rows of the sound run in each of them |
| the smoothing's own share ≤ 0.01 W/m² | the last restart |

**Years 4 to 6 of the winner** (confirmed on 31 December, before any number): Courant number and temperatures over every step of the three years, named rows on their mean, the waves over all 36 months. *The limits tool reads two years only and has to learn this before those years are read.*

**Printed only** (`tools/tuning_rounds.py misses`): a candidate's distance from the two corrected limits beside the scatter between its years. It changes no verdict.

## 2. The rows of the plan that compare with the start run

"Relative": measured against the start run, as the plan writes. "Number": the written number decides, whatever the start run has.

| row | place in the plan | reading |
|---|---|---|
| Harm: a named row lost excludes the candidate | section 5 | **number.** A row the start run misses is missed by a candidate too if it is beyond the number. For the humidity the number is the corrected one, 0.3518 |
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

**The screen cannot see the two corrected rows.** Neither the Courant number nor the humidity on rainless days can be computed offline. They are read only in the candidates' runs.

## 3. Restart and years
- **Candidates start from the end of the start run's year 14** (`t42_2p4h/y14/restart`, day 5113.5). The plan says "from the start run's restart" and does not say which one; its end was taken in `tools/tuning_rounds.py` before the run was read. It is the same time of year as the start run's own beginning (day 4017.75).
- **Years compared:** candidates 16 and 17 against the start's 13 and 14. The sea is the same every year, the weather is not; the rule for chance is made for that. The start's years 15 to 17, if they are run, are its "years 4 to 6" and are not used to judge a round. The winner's are 18 to 20.
- **The screen's year:** the plan says "year 2", the second year of the start run: **year 13** (days 4383 to 4748.25), the first read one; the tool takes it by itself. So the screen looks at the state one to two years before the candidates start. It is the start run's own state, as the plan demands. *No other year is named in the plan, and none was chosen by a result.*
- **T21:** unchanged. The winner's Earth starts from the same state as `t21_2p4h` (end of year 12) and has the same years 13 to 18; year 13 is left out in both.

## 4. Commands
`P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python`, `S=out/tuning/start`

First, in `/home/blue-whale/Projects/tcm-wt-screen` (9 workers; minutes):

    nice -n 10 $P -I tools/tuning_screen.py $S/joined_2p4h --score $S/start_2p4h.json --exe out/tuning/toyclim_screen --check --workers 9

Only if that says CHECK PASSED, the screen (0.3 to 0.6 h, *estimated*):

    nice -n 10 $P -I tools/tuning_screen.py $S/joined_2p4h --score $S/start_2p4h.json --exe out/tuning/toyclim_screen --json out/tuning/screen_r1.json --workers 9

After the checkpoint with the picks, in `/home/blue-whale/Projects/tcm-wt-tuning` (3 × 3 threads, 6.5 to 8 h, *estimated*):

    $P tools/tuning_rounds.py plan r1 ../tcm-wt-screen/out/tuning/screen_r1.json
    TUNING_SET=r1 nohup bash cases/bench/tuning/run.sh start > out/tuning/r1/start.log 2>&1 &

`plan more LANE SCORE.json` refuses a candidate that breaks a limit, N1 or H2, loses a named row, is not better in J beyond chance, or is worse in J without cloud water beyond chance. Limits that could not be read are no verdict: the tool stops and says so.
Two runs are compared with `tools/tuning_score.py compare` **of this branch**: it now names a missed row of the driest land also where the start run misses it. The copy in `tcm-wt-screen` would pass over it in silence.
