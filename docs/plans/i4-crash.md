# Why the 3000 K run of item 4 broke off (29 Dec 2026)
Diagnosis only: no default, limit or tuning changed, no verdict word, no wind read (question 389). The run (program aa0e175, T21, step 1200 s) went non-finite on day 137.7 of year 1.

## Written before each test
All tests: the same program, 1 thread, own folders in `out/info46_crash/`, one change each.
- **r0, the same run again** to day 136, to get a restart shortly before the end (the crashed run saved none).
- **r1, from r0 on**, nothing changed but output every 20 minutes. *Breaks off at the same step (9915):* the picture of its last hours is that of the lost run. *Doesn't:* r1 is no picture of it, and I say so.
- **b, step 600 s from day 0 to 150** (ordered). *Breaks off as well:* halving the step doesn't help. *Holds:* a shorter step may have helped, or the weather, which is another one after a few weeks, just missed the event. **Alone it proves neither.**
- **c:** chosen after r1, written here before it starts (below).

## What r1 showed, and test c (written 29 Dec, before c starts)
r1 broke off at the same step 9915 with the same number. In it a zigzag of temperature from level to level at 85-140 hPa grows for about 12 hours, step by step, 22-28 degrees east of the point under the star, while the vertical Courant number there is still 0.25-0.5; it passes 1 only in the last two hours. There is hardly any rain at the place.

**Suspicion: the time stepping itself, not the Courant limit.** The model steps gravity waves implicitly about an air of one temperature, `t_ref` = 300 K, and the difference from that air explicitly. That is stable only while the real layering isn't much more stable than the reference. Here a 40 K inversion lies between 118 and 100 hPa (layering 3.9 times the reference at 3 N 208 E on day 136.0). `tools/semi_implicit_stability.py` (new, linear, resting air, no model run) gives for that column a growth per step of 1.039 on day 136.0, 1.063 on day 137.2 and 1.173 on day 137.5 at 1200 s; at 600 s 1.000, 1.000 and 1.030; with `t_ref` = 400 K at 1200 s 1.000, 1.000 and 1.101.

**c: the one change is `t_ref` = 400 K** (key `[planet] t_ref`; a number of the time stepping, no physics uses it), step 1200 s, from r0's day 136 to day 150. The saved state holds temperature as a difference from `t_ref`, so its global-mean coefficient is shifted by the 100 K; the air is the same.
**c0, control of that conversion:** the same with `t_ref` = 301 K, to day 138.5.
- *c0 breaks off on days 137-138.5, c reaches day 150:* the reference temperature decides over this event from the same state; with the linear numbers the cause is then the time stepping over the inversion. It doesn't show that a whole run with 400 K holds, nor that 400 K is as accurate.
- *c breaks off at about the same time as c0:* the suspicion is wrong or not enough; cause still unknown.
- *c0 holds as well:* a tiny disturbance is enough to miss the event; c then proves nothing.
- *c breaks off later:* the reference delays it only; I say when and where.

## Results (29 Dec)
**c0 (301 K) broke off at step 9920, day 137.78, at the same place; c (400 K) reached day 150**, vertical Courant at most 0.32, zigzag at the place 15-21 K throughout. By the text above: **the reference temperature decides over this event from the same state; the cause of the break-off is the time stepping over a strong inversion aloft** (measured, one event). It doesn't show that a whole run with 400 K holds.

| state (every 2nd column within 45 degrees; 300 K, 1200 s; linear estimate) | largest growth per step | columns above 1.01 | that column: 900 s / 600 s / 400 K |
|---|---|---|---|
| 3000 K run, day 136 | 1.043 at 3 N 202 E, where it later broke | 9.4 % | 1.006 / 1.000 / 1.000 |
| c, day 150, seen with 300 K | 1.053 at 3 N 158 E | 16 % | 1.014 / 1.000 / 1.000 |
| old scouting run, day 1800 | 1.006 | 0 % | 1.005 / 1.003 / 1.006 |
| Hab 1, last day | 1.011 | 1.4 % | 1.009 / 1.006 / 1.011 |
| item 6, 1200 W/m2, day 360 | 1.001 | 0 % | 1.001 / 1.001 / 1.001 |

What doesn't shrink with the step (the last three rows) isn't this instability. The estimate leaves out wind, rotation and physics. In r1 the disturbance grew by 8 to 12 % per step in the last hours; the estimate for that column is 6 to 17 %.

**The old run differs aloft:** its global-mean air at 50-70 hPa was 228-237 K (day 1800), ours is 317-322 K (day 136), warmer than the ground (282 K), at similar humidity there. So the balance of heating and cooling aloft is another one. Between the two lie the star's spectrum (blackbody / BT-Settl) and 115 commits; **which of them makes it isn't known**, and the two states are of different age.

**b (600 s) reached day 150**, vertical Courant at most 0.115. Alone that proves neither, as written above. But its air on day 150 is just as layered (320-328 K at 40-70 hPa): stepped with 1200 s, 19 % of its columns would be above 1.01 (largest 1.041); with 600 s that column has 1.000 [linear estimate]. So it didn't escape by milder air on that day. 900 s leaves a rest (1.005-1.014).

**Not tested:** 600 s from the very state of day 136 (a restart refuses another step); either remedy for longer than 150 days; the 2600 K planet of item 4. The air aloft was still warming on day 150.

**After the code review:** `tools/semi_implicit_stability.py` now reads a saved state itself (`RESTART_DIR --dt 1200 600`); before, the driver behind the table above was not in git. It repeats the 1200 s rows checked: 1.043 and 9.4 % (day 136), 1.041 and 18.6 % (b, day 150), 1.011 and 1.4 % (Hab 1), 1.001 and 0 % (item 6). At 600 s the largest in *any* column is 1.001, 1.001, 1.006 and 1.001. Written for T21 only.
