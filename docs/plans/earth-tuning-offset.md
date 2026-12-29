# Why the offline sunlight is too bright: the search (2026-12-29)

Order of the coordinator: half a day of wall time or the third explanation, whichever is first. Only the runs' own constants (= today's) are computed. Limits of the check unchanged. **This page is written before the comparisons; results are added below, the expectations are not changed.**

**Known before.** The check compares two climatological means. Offline minus maps, effect of clouds on sunlight: −1.3 (December), −1.7 and −1.9 (step 1, years 8, 9), −2.0 (step 3a, both years). With the snapshots' own clouds it is no better.

**What the tool does that the model does not:** (a) each column gets the *day's mean sun* at one angle, while its clouds are those of one moment; (b) all snapshots are 5 days apart, so always 0 h UTC: a given longitude is always seen at the same local time; (c) surface albedo from temperature alone, no snow amount; (d) 16 of 128 longitudes.

## Comparison 1: single snapshots, column by column, with the sun of that moment
The saved clouds and air of 3a, year 8, computed with the *true* sun of the step, against the saved `asr` and `asr_cs`. Clear sky over open sea first; it also shows which step the saved flux belongs to.

| explanation | what comparison 1 would show |
|---|---|
| **T: time of the saved flux** (instant or mean, a step late; old sun or old clouds) | clear sea: miss of opposite sign in the morning and the afternoon, gone for one shift of the sun by whole steps. Cloudy columns: scatter, mean near zero. If the flux were a 5-day mean, night columns would have sunlight. |
| **R: radiation called less often** | the best shift would differ from column to column or be larger than one step. (Neither run sets a radiation interval in its case file; read there.) |
| **S: surface** (albedo by band, snow) | clear sky agrees over open sea, misses over land, snow and ice. |
| **O: overlap, optics, cover against in-cloud water** | clear sky agrees, cloudy columns over open sea miss with one sign, more with more cloud layers. If `cldwp` were a grid mean and not in-cloud, `cl` x `cldwp` summed would not give the saved `clwvi`. |
| **D: daily mean** (a + b) | everything agrees column by column within about 1 %, clouds included. The offset is then not in the radiation but in putting the day's mean sun on clouds of any hour. |
| **L: longitudes** (d) | all 128 longitudes give another offset than every 8th, by more than the scatter. |

## Comparison 2, only if D is left: clouds by the hour
From the hourly stream (`clt`, `clwvi`) of 3a and step 1: cloud water and cover weighted with the sun of the hour, against their plain daily mean.
- **If D is right:** clouds are thinner or fewer while the sun shines than over the whole day; the sun-weighted cloud water or cover is lower by a few per cent (the offset is 3 to 4 % of the clouds' effect). The offline result with the true sun of each hour on that hour's clouds would then meet the maps.
- **If the two means are equal** within half a per cent, D is refuted.

## Comparison 3: the maps themselves
The maps are means of 6-hourly moments: four sun positions a day for each longitude. Their absorbed sunlight against the exact sum over all steps (`diagnostics.csv`) gives their own error; the net was 0.3 W/m² too high in the maps. It can explain at most about that much.

## Comparison 4 (question 411, asked before any result): sunlight offset by area beside the cloud water error
The 15 areas of S7, 3a year 8: offset of the clouds' effect on sunlight (offline minus the maps) beside offline / saved cloud water.
- **One fault:** the offset grows with the water error over the 15 areas; the four missed areas (ice 15–40° N, tropics, 15–40° S; tropical rainy sea) carry most of it, and it is near zero where the water agrees.
- **Two faults:** the offset is there also where the water agrees within 1 %, and with the snapshots' own clouds (water error zero) it stays. *Known before writing this:* globally it does stay with the snapshots' own clouds (−2.69 against −2.18).

# Results, comparisons 1, 2 and 4 (step 3a, year 8; `tools/tuning_offset.py`)
**1. Column by column nothing is wrong.** 13 snapshots, 26 624 columns.
- Clear sky, open sea: with the sun one step (15 min) before the snapshot +0.003 W/m², rms 0.022. With the sun of the snapshot rms 33. So the saved flux is that of one instant, the last step; no mean, no old radiation (no interval is set).
- With the saved clouds, true sun: all columns +0.31, open sea +0.07, warm land −0.15. No sign by layers, sun height or cloud kind above 4 W/m² in classes that scatter by 20 to 50 (the clouds in the file are one step newer than those the flux saw). With the clouds diagnosed by the tool: +0.43.
- `cl` x `cldwp` summed is the saved `clwvi` to the last digit: in-cloud water, as assumed.
- Sea ice, clear: +4.6 (the tool's ice without snow is too dark); 0.4 in the global mean, the other sign than the offset.
- **T, R, O refuted; S present but small and of the other sign. D is left.**

**2. Clouds are fewer while the sun shines.** Every hour of a year, cover weighted with the sun of the hour against the plain mean: **−3.2 % (3a), −3.1 %, −3.1 % (step 1)**; land −5 %, sea −2.5 %; middle clouds −7 %. Cloud water −0.8, +0.3, +0.6 %. An effect that goes with the cover would be 3.1 % of about 50 W/m² = 1.6 too strong (*estimate*); the offset is 1.7 to 2.0.

**4. The area test: two faults, not one.** Water error and offset over the 15 areas: correlation −0.5 (diagnosed clouds), −0.4 (saved clouds, whose water error is zero). Tropical rainy sea has −1.0; the tropical ice band −5.5, but its sea parts only +0.5 and −1.0: it is the land in it. N subtropics, clear: water within 0.2 %, offset +6.0. So 412 stands.
**Longitudes:** all 128: −1.77; every 8th, by the choice of the first: −1.2 to −2.1. Part of the scatter, not the cause.

## Comparison 5, a direct test of D (written before it is computed)
An old T42 Earth run has two days with a snapshot every 6 h (`ToyClimateModel/out/p5/G/bitwise/ref`, days 2191.5 to 2193.5, older constants; only its *saved* clouds are used). Same 8 snapshots, two ways: (A) the saved `asr - asr_cs`; (B) saved clouds with the day's mean sun, as the screen does.
- **D right:** B − A between −1 and −3 W/m², and with the true sun of the step the difference is near zero (below 0.5).
- **D wrong:** B − A near zero.

## The mend of the tool (written before it is tried)
Wanted: the clouds while the sun shines, from snapshots that are always at 0 h UTC. Each column's effect of clouds on sunlight is multiplied by r = (cover weighted with the sun of the hour) / (cover at 0 h UTC), both from the hourly `clt_now` of the same run, cell and month (r = 1 where the cover at 0 h is below 0.02 or there is no sun). Assumption: the effect goes with the cover at given in-cloud water. Nothing is fitted; the offset does not enter. The same r for all sets. A run without the hourly stream (December, S5) is computed as before.
Then **once**: the check on 3a, year 8, with the limits as they are, and S5.

# Results, comparison 5 and the mend
**5.** Effect of clouds on sunlight, 8 snapshots over two days: saved −55.69; saved clouds with the sun of the moment −62.24; with the day's mean sun −63.99. **The expectation is met only in part.** Between the two suns, all else equal, the day's mean sun gives **−1.76**, inside the expected −1 to −3. But the sun of the moment does not give the saved flux (−6.5; the clear sky differs by 2.0 too): that run's program (de09870, 2 December) had another radiation, so B − A itself (−8.3) says nothing. The proof that the radiation is right is comparison 1.
**The mend, tried once** (3a, year 8, 37 snapshots; the average of r is 0.991):

| | before | after | limit |
|---|---|---|---|
| albedo | +0.0062 | **+0.0032** | 0.005 |
| clouds' effect on sunlight | −2.18 | **−1.13** | 2 |
| clouds' effect on heat | −0.35 | −0.35 | 2 |

**S5** repeats December to 1.8e-15 as before (that run has no hourly stream, so nothing is mended there).

**Verdict: cause found (D), in the tool, not in the model.** The screen put the day's mean sun on clouds that are always seen at 0 h UTC; in the model clouds are fewer while the sun shines. About half of the offset goes (−2.2 to −1.1). What stays, −1.1, is inside the limit and not taken apart further; known parts are the choice of longitudes and snapshots (± 0.5) and the maps' own four hours a day (net of the maps 0.3 too high; not split into clouds and clear sky).
**Consequence for the start run and any run screened again:** hourly `clt_now` in the `weather` stream beside `precip`.

# Independent confirmation on step 1, years 8 and 9 (written before it is computed)
Why: the mend was found and tried on the same year (3a, year 8). Same tool, unchanged; set 0 only; 37 snapshots each; maps of exactly that year. Limits: albedo 0.005, effects 2 W/m², water in the five areas of J 5 %.
- **Known before, without the mend** (first half of the snapshots, as the check takes them): year 8 albedo +0.0046, sunlight −1.77; year 9 +0.0034, −1.45.
- **Expected if the mend is general:** both checks hold, and in both years the sunlight moves by about +1 (between +0.5 and +1.6; 3a: +1.05), to about −0.7 and −0.4; the albedo falls by about 0.003; heat unchanged.
- **It speaks against the mend** if the sunlight moves by less than +0.5 or the other way in either year, even if the limits hold.
- **A miss of a limit** goes to the advisor. No second mend.

**Result: confirmed.** All rows of both checks hold.

| step 1 | sunlight before | after | expected | albedo after | heat | water, five areas |
|---|---|---|---|---|---|---|
| year 8 | −1.77 | **−0.79** (moved +0.98) | −0.7 | +0.0017 | −0.20 | −3.7 to +3.2 % |
| year 9 | −1.45 | **−0.42** (moved +1.03) | −0.4 | +0.0004 | −0.38 | −3.2 to +2.5 % |


# CORRECTION (found by the code review, written before the numbers are computed again)
When the sun's position was moved from `tuning_offset.py` into `tuning_screen.py`, `% TAU` became `% 2 * math.pi`, which Python reads as `(x % 2) * pi`. For about a quarter of the year the sun then stood 3 to 4 hours off.
- **Not touched:** comparisons 1, 2 and 4 (made before the move; 4 uses the day's mean sun).
- **Made with the wrong sun, so void:** comparison 5, the check after the mend on 3a (−1.13), the confirmation on step 1 (−0.79, −0.42). That the confirmation met its expectation says nothing.
- **Now:** the mend exactly as it was written, with the right sun; the same three checks and comparison 5 again, limits unchanged. This is no second mend. The expectation of the confirmation stands as written: both checks hold, sunlight moves by +0.5 to +1.6. The mean of r is lower with the right sun (0.988 against 0.991), so a somewhat larger movement is likely.

## Results with the right sun (these count)
| set 0, 37 snapshots | sunlight before | after | moved | albedo after | heat | check |
|---|---|---|---|---|---|---|
| 3a, year 8 | −2.18 | **−0.87** | +1.31 | +0.0024 | −0.35 | holds |
| step 1, year 8 | −1.77 | **−0.54** | +1.23 | +0.0009 | −0.20 | holds |
| step 1, year 9 | −1.45 | **−0.27** | +1.18 | −0.0001 | −0.38 | holds |

**The mend is confirmed:** both checks of step 1 hold and the movement lies inside +0.5 to +1.6. Of the offset on 3a 40 % is left and not explained (question 411). Comparison 5 is as before to 0.01: −1.76 between the two suns, the saved flux not met (−6.55), so still met only in part. `tools/test_tuning.py` now compares the sun with the saved clear sky in four seasons; that would have shown the error.

**By band, information without a limit** (offline minus maps, clouds' effect on sunlight / heat, W/m²):

| | 90–65° S | 65–40° S | 40–20° S | 20° S–20° N | 20–40° N | 40–65° N | 65–90° N |
|---|---|---|---|---|---|---|---|
| 3a, year 8 | −3.2 / −0.2 | −1.0 / −0.9 | +0.1 / −0.4 | **−3.1** / +0.6 | +1.0 / −0.7 | +2.2 / −1.5 | −0.3 / −1.0 |
| step 1, year 8 | −2.6 / −0.4 | +1.5 / −1.7 | +1.4 / −0.4 | **−3.0** / +0.7 | 0.0 / +0.1 | +1.6 / −1.0 | −0.8 / +0.2 |
| step 1, year 9 | −2.6 / −0.3 | +1.9 / −1.7 | +0.1 / +0.2 | **−1.5** / 0.0 | +0.8 / −0.6 | +0.4 / −0.5 | −1.8 / −0.5 |

(3a: maps of years 8 and 9 together.) The global mean is good partly because bands of both signs cancel.

**Large factors r:** above 2 on 0.11 % of the area, at most 5.3. No column of set 0 reflects more than it receives on the global mean (0.0000 W/m²); r cut to 0.5 to 2 changes the result by 0.006 W/m². Polar night: r = 1 and no sunlight, no effect. r is the same for set 0 and every other set. **What stays open:** a set with much more or much less cloud gets the run's own r, though its cover could not grow by the same ratio; not testable without computing other sets.
