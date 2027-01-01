# Earth tuning, years 4 to 6: what must come out, written before any of it is read (2027-01-01, morning)

**READ on 1 January 2027, 16:00: gain not confirmed. `earth-tuning-years-4-6-reading.md`.**

**Changed on 1 January 2027, before any of these years was read (question 455, the owner's decision, passed on by the advisor): the desert rain is lost only above 210 + s/√n, for three years 228.2656 mm/yr.** Strict 210 is printed beside it. Places that said otherwise are struck through, not removed.

Rules: `docs/plans/earth-tuning.md` (branch `tuning-plan`), sections 1, 5 and 6, with `earth-tuning-amendment-c.md`. Nothing here is a new rule. Where the plan is silent this page says so, and the coordinator gets the question before a result is opened.

**In plain words:** the winner of round 1 (x787) and today's settings each run three more years that had no part in the choice. The winner must again score better and must not break any limit. If it fails, the words are "gain not confirmed" and the owner decides. One limit, the rain of the driest deserts, was close: the winner stood at 206 of 210, and deserts differ by about 30 mm from year to year, so a miss by chance alone was nearly as likely as not. The owner therefore gave this limit the same kind of allowance as the desert humidity: for three years it is now 228.

## The runs (started 1 January, 08:46:02)

| lane | years | from | read |
|---|---|---|---|
| start, T42, 15 min, 2.4 h | 15, 16, 17 | its own year 14 | all three |
| x787, T42, 15 min, 2.4 h | 18, 19, 20 | its own year 17 | all three |
| x787, T21, 20 min, 2.4 h | 13 to 18 | the state `t21_2p4h` began from | 14 to 18 |

The years compared are the 4th to 6th of each run, not the same numbers. The sea is the same every year.

## What the plan asks of the winner (T42)
1. **J lower than the start run's**, each on its own three years.
2. **No row lost.** The written number decides, whatever the start run has: every named row of the limits tool (P4 and P5 rows except northern snow and computing time; cloud shape; the rows of a sound run in each year; driest land), and N1, the exact net at most +4.02 W/m² and at least −1.98.
3. **Every limit, on all three years,** nothing left out: horizontal Courant number at most 0.8 in any step; vertical Courant number, skin and air temperature, finite values over every step; the waves at 200 and 850 hPa over all 36 months; named rows on the mean of the three years. Driest land: rain at most ~~210 mm/yr~~ **228.2656 mm/yr** (question 455), humidity on rainless days at most **0.3509**.

All three kept: **gain confirmed.** Any one not: **"gain not confirmed", and the owner decides.** No other set moves up, no round 2 starts, no constant is changed. The start run is read by the same limits; what it breaks is reported and changes no word about the winner.

Printed and named, without a say in the verdict: each E term worse beyond chance, J without cloud water (letter D), E4n, H2, the two halves of J's gain (E6 and E7 gave about 1.0 of the 2.34 in round 1), the net beside +2.1. The independent rows are read once at the end and choose nothing: daily range at the stations, land evaporation, heat of the sea surface, jets.

## Where the plan is silent: two questions, to be answered before the reading
**A. Does "still better in J" mean beyond chance?** The sentence on years 4 to 6 does not say. The paragraph on chance in the same section says that "a difference in J counts only if it is larger than the larger of the two runs' own differences between their years".
- *Read alone,* any lower J is enough. Two equal sets would pass that half of the time.
- *With the paragraph on chance,* the gain must be larger than the larger range among three single years. That range grows with the number of years: for three it is about 1.5 times that for two. So the bar is somewhat higher than in round 1 (*estimated* about 1.1, from a scatter of about 0.65 for a single year).
- *Proposal:* beyond chance. If J is better but within chance: "gain not confirmed". With a gain as in round 1 (2.34) both readings give the same answer.

**B. The desert rain's limit has no allowance for chance.** The plan's answer is clear: a mean over 210 is a lost row, so "gain not confirmed"; a single year over 210 is none. But question 450 gave the desert humidity an allowance because one year differs from the next by more than the miss, and the same holds for the rain:

| rain of the driest land | mm/yr |
|---|---|
| start run, years 13 and 14 | 233, 173; mean 203 |
| x787, years 16 and 17 | 190, 223; mean 206 |
| spread between years (*measured,* the list and formula of question 450 unchanged: 34 years, 12 runs, 22 degrees of freedom) | **s = 31.6** (without the start run's own years 31.0) |
| standard error of a mean of three years | 18.3 |
| chance that the three years of x787 come out above 210 though nothing changed (*estimated* from its two years and s) | **about 45 %** |
| for comparison, humidity above 0.3509 | about 25 % |
| limit with the allowance of question 450 (210 + s/√3), *information only* | 228 |

By point 7 of the amendment, a row that looks badly written goes to the coordinator before the next thing it judges is read. It is brought forward here. ~~Until the owner says otherwise, 210 stays and decides.~~ *(The owner has decided: question 455, below.)* With 210 alone, "gain not confirmed" because of the desert alone would say little about the set.
*Said openly:* this was noticed because the winner of round 1 stands at 206. No number of years 15 to 20 had been opened. An allowance of 18 would also let pass a desert that is really too wet by that much.

## Both questions answered by the coordinator (1 January, morning, before any result was opened)
These answers go before the proposals above. They hold unless the advisor or the owner decides otherwise before the reading.

**A. "Still better in J" means beyond chance.** The formula of round 1, unchanged, on the years now read: J of x787 (years 18 to 20 together) less J of the start run (years 15 to 17 together) must be below zero and larger in size than **the larger of the two runs' own ranges, highest less lowest J among the three single years**. This is `beyond_chance` in `tools/tuning_score.py`, printed by `compare` ("COUNTS"). Better but within chance: **"gain not confirmed"**.

**B. ~~The 210 mm/yr for the desert rain stay and decide. No allowance.~~** *Replaced later the same day by the owner's decision (question 455, next section). What follows was the rule until then:*
- Mean of the three years of x787 over 210: the row is lost, **"gain not confirmed", the owner decides**. This excludes nothing for good.
- Printed beside it, *information only, no effect on the verdict:* the spread between years (31.6 mm/yr), the chance error of a three-year mean (31.6/√3 = 18.3), and whether the excess over 210 lies inside it, that is whether the mean is at most 228.3. The same for the start run.
- **Known beforehand:** a miss by chance alone was about 45 % likely (*estimated* from the two years of round 1).

## Second wording for the desert rain: IN FORCE (question 455, owner, 1 January 2027)
Prepared in the morning while the runs were computing, as "not in force unless the owner decides so before the reading" (d5b8cd0). The owner decided for it the same day, before any of these years was read.

> *Rain of the driest land, T42:* the limit stays 210 mm/yr. The row is lost only if the mean of the n years read exceeds 210 by more than its uncertainty, that is if it is above **210 + s/√n**, with **s = 31.637033 mm/yr** (spread between years, pooled within runs: 34 years, 12 runs, 22 degrees of freedom; list and formula of question 450, `earth-tuning-dry-spread.md`). **For three years: 228.2656.** The same formula holds for the start run and the winner.

**On record:** changed on 1 January 2027, *after* round 1 was seen (x787 at 206), *before* years 4 to 6 were read.

- **It holds from now on,** also for the second look at the 12 h smoothing. **No earlier verdict is read again now.** For two years the limit is 232.3708. *Known:* under it the 12 h start run at T42 (232.2615) would have held every limit, by 0.1 mm/yr. The choice of 2.4 h stands; 12 h also did clear harm at T21.
- Mean above the limit: the row is lost, "gain not confirmed", the owner decides, as before.
- T21 keeps 210.
- *Known fault:* a desert really too wet by up to 18 mm/yr can pass.
- **The switch:** `RAIN_ALLOWANCE` in `tools/tuning_score.py`, `True` since this decision; the limits tool and the comparison both follow it.
- **Both readings are printed,** with the exact limits, for the start run and the winner, and which one is in force.

## What the T21 run is read for
- **The winner once at T21, years 14 to 18, against `t21_2p4h` (today's constants), same years, same beginning.** A named row lost there is **a question, not an exclusion**; it cannot take the win away.
- The rows are those of T21 as fixed on 30 December: driest land at most 210 mm/yr and 0.347, no allowance. Today's constants already miss both there, so this question is likely; what matters then is whether x787 is better or worse than they are.
- **The difference between T42 and T21** is what it is mainly for: net, clouds' effect on sunlight and heat, and cover of the same constants on both grids. It is printed beside every planet result. No second set is made for T21.
- It is no planet test, and no planet run starts because of it.

## Order of the reading
Once, after all three lanes have ended: limits of the start run and of x787, both scores, the comparison, then T21. The tool for three read years is made and tried on old runs before that.

Spread of the rain: `tools/tuning_dry_spread.py rain` (output, not in git: `tcm-wt-tuning/out/rain_spread.txt`).

## Commands of the reading (in `/home/blue-whale/Projects/tcm-wt-tuning`; `P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python`, `M=out/tuning/more`)

    $P -I tools/tuning_score.py score start_more $M/start_more/y15 $M/start_more/y16 $M/start_more/y17 --joined $M/joined_start --json $M/start_more.json
    $P -I tools/tuning_score.py score x787_more $M/win_more/y18 $M/win_more/y19 $M/win_more/y20 --joined $M/joined_win --json $M/win_more.json
    $P tools/tuning_limits.py t42 $M/start_more/y15 $M/start_more/y16 $M/start_more/y17 --all-read --score $M/start_more.json
    $P tools/tuning_limits.py t42 $M/win_more/y18 $M/win_more/y19 $M/win_more/y20 --all-read --score $M/win_more.json
    $P tools/tuning_score.py compare $M/start_more.json $M/win_more.json      # J, chance over three years, N1, lost rows

`--all-read` was made and tried on 1 January on old runs only (the long test with 2.4 h, years 11 to 13, without the three repairs): all limits kept there, and each of 86 made-up breaches caught by its own limit alone. With a left-out year (years 8 to 10) 76 of 76; the start run's verdict is the same text as before the change. The tool refuses a left-out year with `--all-read`, a read one without it, and a score made of other years.
