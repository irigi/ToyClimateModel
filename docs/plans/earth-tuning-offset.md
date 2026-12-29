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
