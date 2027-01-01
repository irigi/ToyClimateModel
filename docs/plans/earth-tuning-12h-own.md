# Second look at the 12 h smoothing, with today's constants, T42 only: the rule, written before the start (2027-01-01, late afternoon)

**READ on 1 January 2027 at 23:55: 2.4 h stays. `earth-tuning-12h-own-reading.md`.**

**STARTED on 1 January 2027 at 16:03:55** by the coordinator, after this page was pushed (c93b16e). Nothing of it is opened before "all lanes ended, code 0" and the coordinator's word. This page takes the place of `earth-tuning-12h-again.md` (the same look with the constants of x787), which is not run.

**In plain words:** on the fine grid the longer smoothing time of 12 h had the better score in December, but too much desert rain by the limit of that day. That limit has since got an allowance for chance. So 12 h gets three new years with today's settings, next to the three years that 2.4 h has just had. It replaces 2.4 h only if it holds every limit and scores better than chance allows. Otherwise nothing changes.

## Written down openly, before the start
- **(a) This order was changed after a result.** The look was planned this afternoon for x787, if x787 was confirmed. Years 4 to 6 were then read and x787 was **not** confirmed (`earth-tuning-years-4-6-reading.md`). The advisor then changed question 457, on 1 January: today's constants, T42 only. It does not depend on the owner's answer about x787.
- **(b) Both sides are partly known.** The start run with 2.4 h, years 15 to 17: **J 16.07** (15.67, 15.99, 16.47; range 0.81). 12 h with a step of 10 min, years 15 and 16: **J 15.63** (15.07, 16.26). So what 12 h must reach is known: **J below 15.26**, or lower still if its own three years differ by more than 0.81. The two old years would not have been enough.
- **(c) 2.4 h itself misses a limit there:** desert humidity 0.3518, at most 0.3509. 12 h must keep that limit to replace it. It had 0.3489 on its two old years.
- **(d) The constants do not change at the start, but the step does.** The start state is the end of year 16 of the 12 h start run, made with 10 min. Its record was set to 15 min and the older of its two saved states was put 15 in place of 10 min back, on the straight line through the two; one cell whose humidity would have fallen below zero was set to zero. Done before for other runs, here for the first time towards a longer step. So of the two differences named for x787, the one in new constants falls away and the one in the step stays. It is printed beside the verdict.
- 12 h with 15 min has not been run with the three repairs before. The last waves at 200 hPa stood at 1.07 to 1.10 with 12 h and 10 min, the limit is 1.14.

## The run

| | 12 h | compared with |
|---|---|---|
| lane | `h12own_t42`, set `h12own`, 4 threads | `start_more` |
| smoothing, step | 12 h, 15 min | 2.4 h, 15 min |
| constants | today's | today's |
| years; left out; read | 17 to 20; 17; **18, 19, 20** | **15, 16, 17**, all read |

Same program file (0e78bc8, equal checksum). The cases differ in the smoothing time, the start state and the years alone; the left-out year has no hourly stream, as always. **No T21 run:** with today's constants 12 h already lost there on 31 December (rain map). **T21 keeps 2.4 h whatever this run shows.**

## The rule (unchanged for T42)
**12 h replaces 2.4 h at T42 only if both hold.**
1. **Every limit, in the wording now in force:** horizontal Courant number at most 0.8 in the three years read and at most 1 in the left-out year; vertical Courant number, temperatures and finite values in all four years; waves at 200 and 850 hPa over the 36 months read; named rows on the mean of the three years, the rows of a sound run in each of them (storm index G at most 2.0 in each); driest land: humidity at most **0.3509** (0.347 + s/√3), rain at most **228.2656 mm/yr** (210 + s/√3); N1, the exact net between −1.98 and +4.02 W/m².
2. **J lower than that of `start_more` beyond chance:** the difference is larger than the larger of the two runs' own ranges, highest less lowest J among the three single years.

**Anything less leaves 2.4 h in place.** The run gives a verdict only; switching is the owner's decision.
- **The three years are judged alone.** The two years of 31 December may be printed beside them, as information.
- If the waves or a Courant number break their limit, the verdict is about **"12 h with a 15 min step"**, not about "12 h" as such.
- If the left-out year breaks a limit, or the run stops early on, that is reported as such: no new start, no other step.

**Printed beside it, without a say:** rain and humidity of the driest land year by year with both wordings and the Courant numbers, for both smoothings; J without cloud water, each E term, H2, E4n.

## Commands (in `/home/blue-whale/Projects/tcm-wt-tuning`; `P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python`, `M=out/tuning/more`, `H=out/tuning/h12own`)

Planned already, nothing computed: `$P tools/tuning_h12_own.py`. **Start, only on the word:**

    TUNING_SET=h12own setsid nohup bash cases/bench/tuning/run.sh start > out/tuning/h12own/start.log 2>&1 < /dev/null &

Reading, once, after "all lanes ended, code 0" and on the word:

    $P -I tools/tuning_score.py score own_12h $H/h12own_t42/y18 $H/h12own_t42/y19 $H/h12own_t42/y20 --joined $H/joined --json $H/t42.json
    $P tools/tuning_limits.py t42 $H/h12own_t42/y17 $H/h12own_t42/y18 $H/h12own_t42/y19 $H/h12own_t42/y20 --score $H/t42.json
    $P tools/tuning_score.py compare $M/start_more.json $H/t42.json
    $P tools/tuning_h12.py beside 2.4h=-:$M/start_more/y15,$M/start_more/y16,$M/start_more/y17 12h=$H/h12own_t42/y17:$H/h12own_t42/y18,$H/h12own_t42/y19,$H/h12own_t42/y20

## Tried
Loaded by the real program with a length of zero: step 15 min, smoothing 12 h; its record differs from that of `start_more` in the smoothing and the dates alone. The scoring tools had been tried on old runs for the same pairing (`earth-tuning-12h-again.md`).
