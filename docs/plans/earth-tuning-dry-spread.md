# How much the deserts' humidity differs from year to year: rule and list, written before the number (2026-12-31, evening)

For the corrected limit of question 450 (owner, 31 December 19:20): the row "driest land, humidity on rainless days" is missed only if the mean of the years read is above **0.347 + s/√n**, n = years read (2 in the rounds, 3 for the winner's years 4 to 6), one-sided.

**s** = the standard deviation between years, pooled within runs: the squares of each year's distance from its own run's mean, summed over all runs, divided by the number of years less the number of runs, and the root of that.

**Which years count (the rule, before the list)**
1. T42 Earth with the prescribed observed sea. (A coupled run has another sea; there is one such year only, so it could add nothing anyway.)
2. A whole model year with what the row needs: the hourly rain of all 8766 hours and the snapshots of vapour, temperature, surface pressure and rain every 5 days. The value is that of `tools/tuning_score.py` (`driest`), year by year.
3. The run ended with code 0.
4. The first year after any change of settings or program physics is left out as settling. Years a run's own plan left out are left out here too.
5. A run = years that follow each other from restart to restart with the same physics, smoothing and step, also over several folders. A different setting is another run with its own mean; so differences between settings do not enter s.
6. A run with a single such year adds nothing and is not in the list.
7. Every year on the disk tonight that meets this is taken, whatever its value.

**The list** (from the runs' own records; 12 runs, 34 years, 22 degrees of freedom)

| run | years | folder below `/home/blue-whale/Projects` |
|---|---|---|
| sea repair, 2.4 h, 15 min | 8, 9, 10, 11 | `tcm-wt-maps/out/ladder/sea/years` (8), `.../sea/year9`, `tcm-wt-physfix/out/energy_smoothing/earth/energy_off/y10`, `y11` |
| the same + energy repair | 8, 9, 10, 11 | `tcm-wt-physfix/out/energy_smoothing/earth/energy_on/y8` to `y11` |
| sea repair + rain 3a | 8, 9 | `tcm-wt-maps/out/ladder/rain/cam3/years` |
| sea repair + rain form IFS | 8, 9 | `tcm-wt-maps/out/ladder/rain/ifs/years` |
| rain 3a, old sea | 8, 9 | `tcm-wt-maps/out/q142/years` |
| rain form IFS, old sea | 8, 9 | `tcm-wt-maps/out/q146/years` |
| sea repair, 12 h, 15 min | 8, 9 | `tcm-wt-veg/out/earth-smoothing/years` |
| sea repair, plants' resistance | 8, 9 | `tcm-wt-veg/out/plant-resistance/year/years` |
| long test, 12 h, 10 min | 9 to 13 | `tcm-wt-veg/out/smooth-t42/12h/y9` to `y13` |
| long test, 2.4 h, 10 min | 9 to 13 | `tcm-wt-veg/out/smooth-t42/2p4h/y9` to `y13` |
| start run, 12 h, 10 min | 15, 16 | `tcm-wt-screen/out/tuning/start/t42_12h/y15`, `y16` |
| **start run, 2.4 h, 15 min** | 13, 14 | `tcm-wt-screen/out/tuning/start/t42_2p4h/y13`, `y14` |

**The start run's own two years are in the list.** s without them is printed beside it, as information only.
*Not in the list:* one single year each (snow form, moving cloud water, two of the gate's year 7, new longwave form, coupled); runs of days; the gate's years 2 to 6 (no hourly rain); the long test's years 7 and 8 (settling, no hourly rain).
*Known before this was written:* the yearly values of the two start runs and of the sea repair's years 8 and 9. The others had not been looked at year by year for this.

**Computed once** by `tools/tuning_dry_spread.py`, after this text and the script are pushed.
