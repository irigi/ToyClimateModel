# The four planet items that were never judged (P7: items 4, 5, 6 and THAI Hab 1)

2026-12-28, reading only: no run, no build, no verdict. "Scouting" = a run made to find faults; **it judges nothing**.

| | 4 rotation regimes | 5 star and ice | 6 clouds under the star | Hab 1 (half of item 3) |
|---|---|---|---|---|
| **Judged?** | no | no | no | no |
| **Case file** | 1 of 3 | none | 1 of at least 2 | yes, on older settings |
| **Runs so far** | scouting, 1800 days | none | scouting, 1800 days | scouting, 7320 days |
| **Runs needed** | 3 | at least 2; 6 or more for the size | at least 2; 3 advised | 1 |
| **Hours at T21** (estimate) | 14 to 30; slow settling 54 to 118 | 2 runs: 9 to 20, slow 36 to 79; 6 runs: 27 to 59, slow 109 to 236 | 3 runs: 14 to 30; slow 54 to 118 | 5 to 8 for 20 years; 10 to 16 for 40 |
| **A single run over 24 h?** | only if it needs more than about 49 years | the same | the same | no |
| **Main obstacle** | the rule for naming a regime is not written | no case, no transcription, no M-star spectrum | cloud deck under the star too dim; cover already near its ceiling | not settled in scouting; star below the fitted range |

**No verdict was found outside `docs/benchmarks.md`.** The guide (`docs/plans/guides/exoplanet-benchmarks.md`) writes "Hab 1 passes", but says itself that nothing there is formally scored. That is a reading of a scouting run.

## Questions for the owner
1. Does an unjudged item count as failed? Four have failed (1, 3, 7, 9) and SPEC.md allows two, so **no result of these four can bring P7 to "accepted"**. The runs would only tell what the model can do.
2. Is item 3 one item or two?
3. T21 or T42 for these items?
4. May short runs be judged by an own settling check, and what is a "year" in 9.5.2 for a planet with a year of 4 to 60 days? (Already with the owner through questions 329 and 331.)
5. Item 5: AD Leo's spectrum or a blackbody; the sign only, or both thresholds?

*If only one is run:* Hab 1 is the cheapest and nearly ready, but by the reading above it cannot change the count.

---

# Backing, item by item

## Hours: how estimated
- *Base:* the five tilted planets of item 7 (full physics of the present defaults, T21, 50 m ocean, 4 threads): 8038 to 17 461 s for 3600 days (`tcm-wt-physfix/out/bench/done.txt`), so **2.3 to 4.9 h per 10 years**.
- *Length:* SPEC.md 9.5.2 asks for ten yearly means with a trend below 0.02 K/yr and the top balance within 0.3 W/m2 of the residual. The tilted planets show the spread: 60 and 90 degrees settled at year 20, 54 at year 30, 23.5 only at year 80, 0 degrees not in 50. The first range in the table is 20 years per run, "slow" is 80.
- *Check against the items' own scouting runs:* Yang took 12 690 s for 1800 days on a shared machine, or 7.2 h per 10 years. On a busy machine the hours are therefore about half as much again, and 24 h is reached at about 34 years.
- *Hab 1:* 223 min for 7320 days (4 threads, old shortwave) times 1.31 for the present shortwave, up to 28 806 s measured on a shared machine.
- *T42 is not included.* SPEC.md P-5 calls T21 a preview and T42 production; P7 names no grid for these items. T42 Earth years took about 2.2 to 2.5 h each on 4 threads, so 20 years are 43 to 51 h: **every 50 m ocean run at T42 would pass 24 h.**
- The earlier figures (22 h and 52 h for item 5) were guesses, and are replaced by this table.

## Item 4: circulation regimes
1. **SPEC.md:** "three rotation periods spanning their slow, intermediate and fast regimes; the circulation pattern (day–night overturning vs. superrotation and stationary Rossby gyres vs. mid-latitude jets) matches the regime the paper assigns." Three runs.
2. **Exists:** `haqq_misra2018/hm18_3000k_t21.toml` (3000 K, 8.83 days, the middle regime). First run aborted on day 303.8 (too humid); after the low-CO2 repair it ran 1800 days (2 h 39 min).
3. **Missing:**
   - *Two cases.* Kopparapu et al. (2017), Table 1, now read. Slow: for example 3700 K, 1.102 times Earth's sunlight, 44.33 days. Fast: 2600 K, 0.882, 4.51 days. The 3300 K star (22 days) is a poor slow case: the paper puts it "in a transition zone" (Haqq-Misra p. 14).
   - *The rule for naming a regime, before the runs.* The paper uses two lengths against the planet's radius: Rossby (eq. 8) and Rhines (eq. 9, from the day side's surface wind, p. 14). The first is nearly fixed by the period alone: 2.6 / 1.2 / 0.8 for 44 / 8.8 / 4.5 days (my arithmetic at 280 K). It would agree almost by itself, so the test must rest on the winds.
   - *Output:* the present case does not save the surface wind as a map.
   - *Known limits:* air without CO2 lies outside the longwave fit (an extension is used); 2600 K lies outside the shortwave fit (3000 to 3400 K).
4. **Hint, not judged** [run with the fault of the longwave at zero CO2]: 282.4 K, day / night 291.8 / 273.0 K, albedo 0.19, still losing about 3 W/m2. Its winds were never compared with the paper.

## Item 5: star and ice
1. **SPEC.md:** "the instellation at which an aquaplanet freezes over is lower for an M-dwarf spectrum than for a G star (sign required; magnitude by the spread rule)." Number of runs not stated.
2. **Exists:** nothing: no case, no run, no paper note.
3. **Missing:**
   - *The case.* Shields et al. (2013), now read: 50 m ocean without heat transport (p. 10), tilt 23 degrees, circular orbit (p. 19), CO2 400 ppm (p. 20), no ozone, 37 years at full sunlight, then 40 per step (p. 11). Frozen over at **92 %** (Sun) and **73 %** (M star AD Leo) of 1360 W/m2 (p. 20).
   - *The spectrum.* The paper uses AD Leo's measured spectrum. Our code can read one (`[star] spectrum`), but only the Sun's file exists. A blackbody would be an approximation; SPEC.md P-5 names a blackbody.
   - *The definition of "frozen over"*, before the runs. `ice_snow_albedo` must stay unset, or the effect under test is removed.
   - *Settling of a frozen planet:* our 3 m ice cap throws surplus ice away. At tilt 0 this alone was 0.27 to 0.58 W/m2 of heat a year. On a frozen globe it may keep the run from passing 9.5.2 (inferred, not tested).
   - *Range:* the paper's frozen globe has 215 K; ours was tested at 285 to 302 K.
4. **Cheapest test of the sign** (a suggestion): both stars at one sunlight between 73 and 92 %, from the same warm start. If only the Sun's planet freezes, the sign is shown. If both or neither do, more runs follow. The size needs both thresholds.
5. **Hint:** none.

## Item 6: clouds under the star
1. **SPEC.md:** "for a slowly rotating synchronous planet the day-side cloud cover and the planetary albedo increase with instellation." At least two sunlights; the guide advises 1200, 1600 and 2000 W/m2.
2. **Exists:** `yang2013/yang13_s1600_t21.toml`, and two copies in `q46/` (new shortwave keys on and off). First run aborted on day 262.8; three later runs of 1800 days. Only 1600 W/m2 was ever run, **so the trend is unknown**.
3. **Missing:** the other sunlights and settled runs. *Known faults:* the cloud deck under the star is too dim, and no repair is ready (`docs/plans/cloud-deck-diagnosis.md`, which asks for one more sunlight first); no CO2, as in item 4. SPEC.md's ceiling is 2042 W/m2.
4. **Paper** (Yang et al. 2013, Table 1, CAM3 with ice): albedo 0.45 / 0.49 / 0.51 at 1200 / 1600 / 2000 W/m2, only 0.06 from end to end. Its text gives 0.53 at 1600 (p. 3), which is the table's value for 2200. No table of cloud cover.
5. **Hints, not judged** [run with the fault of the longwave at zero CO2]: with both keys albedo 0.40, 269 K (paper 246 K), still losing about 6 W/m2. Day-side cover is already 0.94, so little room is left for it to rise.
6. **Possible saving:** in the paper the depth of the ocean hardly matters (1 m: 229.0 K and 0.45; 100 m: 230.0 K and 0.45). A shallow ocean might settle sooner; Hab 1, with 1 m, did not do so quickly.

## THAI Hab 1
1. **Place in SPEC.md:** item 3, "cases Ben1 (…) and Hab1 (…) … Global-mean, day-side and night-side surface temperatures, cloud cover and planetary albedo within the multi-model range widened per P-2." One run.
2. **Exists:** `thai/hab1_t21.toml`, `thai/hab1_keys_t21.toml`, `q43/hab1_keys_star_bands.toml`, `q46/hab1_keys_both.toml`. The last is nearest to today's model (7320 days, both keys), but older than the present cloud settings.
3. **Missing:** a run on the present defaults, and settled. Night means and three of the four cloud covers are only in the paper's figures. *Set-up:* the star is a 2600 K blackbody instead of the protocol's spectrum, and outside the shortwave fit. In Ben 1 the longwave of dry air was the main cause of the miss; its effect here is not measured.
4. **Hints, not judged** (`q46/runs/hab1_both`):

| | ours | four models | widened range |
|---|---|---|---|
| global T_s, days 5490 to 7320 | 246.8 K | 231.6 to 245.6 K | 224.6 to 252.6 K |
| albedo, same days | 0.197 | 0.22 to 0.28 | 0.19 to 0.31 |
| day / night T_s, days 4392 to 7320 | 267.1 / 229.8 K | about 261 to 268 K by day; night only in figures | not worked out |
| cloud cover, same days | 0.57 | highest 0.77; others only in figures | not worked out |

The albedo is only 0.007 above the lower edge. **The run was not settled:** over its last ten years -0.5 +/- 0.2 K/yr and -2.4 W/m2, from six single days (a rough check, not the test of 9.5.2).

**Can item 3 count more than once?** SPEC.md counts "items" and "a benchmark", and Hab 1 is a case inside item 3. As written, item 3 is one item and has failed through Ben 1. Then Hab 1 cannot add a failure, and passing it cannot lift the failure. SPEC.md does not say this in so many words; the guide asked the owner (its question 5) and no answer was found.

## Earlier rulings found in the record
- 18 Dec, owner: items 3 to 8 run "as acceptance runs one at a time". So they are ordered, not cancelled.
- 20 Dec, owner: a run that completes and disagrees is a failure; one that cannot complete outside the tested range is recorded, not counted.
- 20 Dec: "Not done: items 4, 5, 6, 8 and Hab 1 (scheduled by the coordinator)". No entry was found that scheduled them since.
- Any run over 24 h needs the owner. No ruling was found that makes them wait for a new longwave, and no owner's stop.
- `tools/scorecard.py` still lacks the suites `tidally_locked` and `sweep` that SPEC.md 9.5.2 names.
