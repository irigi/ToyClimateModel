# Second look at the 12 h smoothing, with the constants of x787: the rule, written before the start (2027-01-01)

**NOT RUN. Replaced on 1 January 2027, after years 4 to 6 were read and x787 was not confirmed, by the same look with today's constants: `earth-tuning-12h-own.md`.** The set `out/tuning/h12` stays unstarted.

**NOT STARTED.** It starts only if x787 is confirmed by the one reading of years 4 to 6, and only on the coordinator's word (question 457, the advisor's decision). When this was written nothing of years 15 to 20 had been opened.

**In plain words:** the longer smoothing time of 12 h lost in December, when today's constants were still in use. On the fine grid it failed by desert rain, a limit that has since got an allowance for chance; its score was better. On the coarse grid it made the rain map clearly worse. Here it gets a second try with the new constants. It must earn its place on each grid separately. Whatever comes out, 2.4 h stays until the owner decides to switch.

## The runs

| | T42 | T21 |
|---|---|---|
| lane | `h12_t42`, 4 threads | `h12_t21`, 1 thread |
| smoothing, step | 12 h, **15 min** | 12 h, 20 min |
| from | end of year 16 of the 12 h start run (`t42_12h`) | end of year 12 of the 12 h run of the T21 pair (`t21_12h/state`) |
| years; left out; read | 17 to 20; 17; **18, 19, 20** | 13 to 18; 13; **14 to 18** |
| compared with | x787 at 2.4 h, `win_more`, years 18 to 20 | x787 at 2.4 h, `win_t21`, years 14 to 18 |

Constants of x787, the same program file as the runs compared with (0e78bc8), everything else as there. The cases differ from theirs in the smoothing time, the start state and the years alone; without the years no line but `tau` and comments differs.

**Are the starting states comparable?**
- *T21: yes.* Both are the ends of year 12 of the same pair of runs, each ten years (3 to 12) with its own smoothing; same day, same record but for the smoothing. Both meet the new constants in year 13, which is left out.
- *T42: not in two respects, both known beforehand.*
  1. **The state was made with a step of 10 min.** The model refuses it with 15 min. Its record was set to 15 min, the number of steps to match, and the older of the two saved states of the time stepping was put 15 in place of 10 min back, on the straight line through the two; one cell whose humidity would have fallen below zero was set to zero. This was done before for other runs (T21 to T42; 15 to 10 min), here for the first time towards a longer step. The left-out year is there for this too.
  2. **12 h has had the new constants for one year before the years read, `win_more` for three.** That is how round 1 compared its candidates with the start run.

**What is new and may matter:** 12 h with 15 min has not been run with the three repairs. An older pair of years with 12 h and 15 min (sea repair alone) had no step above Courant number 0.8. The last waves at 200 hPa stood at 1.07 to 1.10 with 12 h and 10 min, close to the limit of 1.14.

## The rule

**T42: 12 h replaces 2.4 h only if both hold.**
1. **Every limit, in the wording now in force:** horizontal Courant number at most 0.8 in the three years read and at most 1 in the left-out year; vertical Courant number, temperatures and finite values in all four years; waves at 200 and 850 hPa over the 36 months read; named rows on the mean of the three years; driest land: humidity at most **0.3509** (0.347 + s/√3), rain at most **228.2656 mm/yr** (210 + s/√3); N1, the exact net between −1.98 and +4.02 W/m².
2. **J lower than that of x787 at 2.4 h beyond chance,** by the formula of years 4 to 6: the difference must be larger than the larger of the two runs' own ranges, highest less lowest J among the three single years.

**The word of the T42 verdict** (advisor, added before the start; changes no limit): if the waves at 200 hPa or a Courant number break their limit, the verdict is about **"12 h with a 15 min step"**, not about "12 h" as such.

**T21, judged apart: 12 h replaces 2.4 h only if both hold.**
1. **The row of clear harm of 31 December is not lost again.** That row is the **rain map, 1 − correlation with GPCP**: 0.183 with 2.4 h, **0.235** with 12 h, +0.052, which was 3.3 allowances of 0.0155. It is lost if 12 h is worse than `win_t21` by more than 2 allowances, that is by **more than 0.031**.
2. **No other row is lost that 2.4 h (`win_t21`) keeps.** That is the rest of the same frozen rule (`tuning_limits.py t21`): no other error row worse by more than 2 allowances, no more than three rows worse by more than 1, no named row lost, no more steps above Courant number 1. Driest land there: 210 mm/yr and 0.347, no allowance.

Otherwise **T21 keeps 2.4 h, whatever T42 shows.** And T42 is judged without regard to T21.

**Anything less leaves 2.4 h in place.** The runs give a verdict only. Switching is the owner's decision.

*Known beforehand:* in December the rain map at T21 was worse by 0.030 ± 0.019 year by year, not beyond chance, and ten older years had the other sign. So this row can be lost, or kept, by chance. At T42, 12 h scored better by 1.38 with today's constants; the bar here is *estimated* at about 1.1, so a gain of that size would be close to it.

**Accepted by the coordinator before the start (1 January):** both differences of the T42 starting state; they are printed beside the T42 verdict. If the left-out year breaks a limit, or the run stops early on, that is reported as such: no new start, no other step.

**Printed beside it, without a say in the verdict:** rain and humidity of the driest land year by year with both wordings, and the Courant numbers, for both smoothings; at T21 the rain map's error year by year (years 14 to 18), 12 h less 2.4 h, with mean and spread (advisor, added before the start); J without cloud water, each E term, H2, E4n.

## Commands (in `/home/blue-whale/Projects/tcm-wt-tuning`; `P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python`, `M=out/tuning/more`, `H=out/tuning/h12`)

Planned already, nothing computed: `$P tools/tuning_h12.py plan`. **Start, only on the word:**

    TUNING_SET=h12 setsid nohup bash cases/bench/tuning/run.sh start > out/tuning/h12/start.log 2>&1 < /dev/null &

Reading, once, after "all lanes ended, code 0" and on the word:

    $P -I tools/tuning_score.py score x787_12h $H/h12_t42/y18 $H/h12_t42/y19 $H/h12_t42/y20 --joined $H/joined_t42 --json $H/t42.json
    $P tools/tuning_limits.py t42 $H/h12_t42/y17 $H/h12_t42/y18 $H/h12_t42/y19 $H/h12_t42/y20 --score $H/t42.json
    $P tools/tuning_score.py compare $M/win_more.json $H/t42.json
    $P tools/tuning_limits.py t21 $H/h12_t21 $M/win_t21
    $P tools/tuning_h12.py rainmap $H/h12_t21 $M/win_t21
    $P tools/tuning_h12.py beside 2.4h=-:$M/win_more/y18,$M/win_more/y19,$M/win_more/y20 12h=$H/h12_t42/y17:$H/h12_t42/y18,$H/h12_t42/y19,$H/h12_t42/y20

## Tried, without computing any model time
- Both cases and start states loaded by the real program with a length of zero: step, smoothing and the five constants in its record as planned. The 10 min state without the change is refused, as it should be.
- The start state: all 224 arrays compared, 105 of the older time level moved, the others byte for byte those of the source.
- The scoring tools on old runs: the long test without the three repairs, 12 h (year 8 left out, 9 to 11 read) against 2.4 h; 94 of 94 made-up breaches caught, each by its own limit alone; the modes used before unchanged. The T21 rule on the start pair gives the harm of 31 December again.
