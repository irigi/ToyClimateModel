# Earth tuning, years 4 to 6, read once (2027-01-01, 16:00): gain not confirmed

Rule, written before: `earth-tuning-years-4-6.md` at adfa58f, with the desert rain in the wording of question 455. Nothing was changed after the reading.

**Decided on 1 January 2027, in the evening (question 458, the owner): today's constants stay, the search ends, no second round.**

**In plain words:** the winner of round 1 (x787) had three more years to prove itself and did not. It still scores a little better than today's settings, but no more than chance allows. And in one of its three years a single spot had a little too much rain piled up (the storm index, 2.15 where 2.0 is allowed). By the rule the words are "gain not confirmed", and the owner decides. Today's settings are not flawless either: over the deserts their air is slightly too moist. The desert rain, which was feared to decide the matter, played no part. Clouds are better with x787, in these years too; the other part of its gain in round 1 did not come back (probably weather, *a guess*).

## Verdict: GAIN NOT CONFIRMED, for two reasons, each enough by itself
1. **J is better only within chance:** 15.51 against 16.07, −0.56; chance 0.81.
2. **One named row is lost:** storm index G in year 18, 2.15 (at most 2.0 in each year).

By the page: the owner decides; no other set moves up, no round 2, no constant is changed.

**The runs:** start run years 15 to 17, x787 years 18 to 20 (T42), x787 years 13 to 18 (T21), 08:46:02 to 15:58:07; all 12 years with code 0, whole and as planned, no warning, checksums unchanged.

## Score (T42)

| | start, years 15 to 17 | x787, years 18 to 20 | change; chance | round 1: change; chance |
|---|---|---|---|---|
| **J** (single years) | 16.07 (15.67, 15.99, 16.47) | 15.51 (15.60, 15.26, 15.69) | **−0.56; 0.81** | −2.34; 0.79 |
| J without cloud water | 12.95 (12.52, 12.79, 13.61) | 11.88 (11.95, 11.70, 12.08) | −1.08; 1.08, within chance | −2.69; 1.05 |
| N1, exact net, W/m², at most +4.02 | +2.71 (2.86, 2.84, 2.39) | +3.57 (3.56, 3.36, 3.79), met | +0.87; 0.47 | +1.04 |
| H2, clouds' sunlight error, W/m² | −4.31 | −2.06 | smaller | −4.40 to −2.32 |
| E1 | 1.47 | 1.19 | −0.28; 0.12, better | −0.33 |
| E2 | 1.93 | 1.70 | −0.23; 0.12, better | −0.26 |
| E3 cloud cover | 1.42 | 1.47 | +0.05; 0.03, **worse** | +0.02 |
| E5 | 0.20 | 0.23 | +0.03; 0.11 | +0.08 |
| E6 humidity over the winter sea | 2.14 | 2.22 | +0.08; 0.08, **worse** (just beyond) | −0.14 |
| E7 Hadley cells | 0.66 | 0.65 | −0.01; 0.14 | −0.27 |
| C cloud water; E4n | 1.77; 4.03 | 1.91; 3.37 | C +0.14; 0.10, **worse** | C +0.10; E4n −0.65 |
| clouds' effect, sunlight / heat; cover | −49.7 / 25.7; 0.582 | −47.5 / 24.1; 0.575 | | |
| rain, mm/day; rain map | 3.03; 0.822 | 3.08; 0.827 | | |
| P5 rows (snow and computing time fail in both) | 17 of 19 | 17 of 19 | | |

**Where the gain went** (change of each part's square in J):

| | E1 | E2 | E3 | E5 | E6 | E7 | C | J |
|---|---|---|---|---|---|---|---|---|
| round 1 | −0.89 | −0.94 | +0.07 | +0.04 | **−0.58** | **−0.40** | +0.35 | −2.34 |
| years 4 to 6 | −0.74 | −0.82 | +0.15 | +0.01 | **+0.34** | **−0.01** | +0.51 | −0.56 |

- **The gain in the clouds' radiation (E1, E2) is there again,** almost in full and beyond chance both times. The constants act on it directly.
- **The gain in E6 and E7 is not.** The round 1 page had named this part (about 1.0) as the one to watch: the screen does not compute these two rows.
- Cloud water costs about 0.5: three of the five sea regions stand at the cap or near it.

## Limits (all three years read, none left out)

| limit | allowed | start | x787 |
|---|---|---|---|
| horizontal Courant number (years) | 0.8 | 0.751 (0.694, 0.751, 0.740) | 0.760 (0.753, 0.687, 0.760) |
| vertical Courant number | 1 | 0.627 | 0.575 |
| last three waves at 200 hPa | 1.14 | 0.202 | 0.194 |
| hook at 200 hPa | none | 0.45, none | 0.44, none |
| growth at 200 hPa, % a year | within 2.8 errors | +0.8 ± 1.5 | −1.2 ± 1.5 |
| 850 hPa | not "piles up" | 0.13, "neither" | 0.13, "neither" |
| skin temperature, K | 180.7 to 340.1 | 188.7 to 336.2 | 185.2 to 335.5 |
| air temperature, K | 158.1 to 323.4 | 162.1 to 318.8 | 161.2 to 318.4 |
| not finite, model stop | none | none | none |
| smoothing's own share, W/m² | 0.01 | 0.0000 | 0.0000 |
| **storm index G, each year** | 2.0 | 1.90, 1.66, 1.61 | **2.15**, 1.52, 1.52: **BROKEN** |
| driest land, rain | 228.2656 | 198.0 | 186.5 |
| driest land, humidity | 0.3509 | **0.3518: BROKEN** | 0.3420 |
| **limits tool** | | DOES NOT HOLD | DOES NOT HOLD |

- **G:** the row of a sound run is asked of each year, as the page says. On the mean of the three years x787 has 1.49 (start 1.54), so the P5 row of that name is kept. In ten years of both sets at T42 (start 13 to 17, x787 16 to 20) this is the only one above 2.0. G is the largest rain of one cell over the mean of its eight neighbours, yearly mean; here the cell at 7° S, 270° E, a dry part of the eastern Pacific, which is also the largest of the start run in years 16 and 17 (1.66, 1.61). G has no allowance for chance; *nothing is proposed here after the result.*
- **The start run misses the humidity** by 0.0008. By the page this changes no word about the winner.

**Driest land by year**

| | rain, mm/yr | strict 210 | 228.2656 (in force) | humidity | strict 0.347 | 0.3509 (in force) |
|---|---|---|---|---|---|---|
| start | 198.5, 186.5, 209.1; mean 198.0 | kept | kept | 0.3545, 0.3461, 0.3547; mean 0.3518 | lost | lost |
| x787 | 172.9, 198.8, 187.7; mean 186.5 | kept | kept | 0.3428, 0.3402, 0.3431; mean 0.3420 | kept | kept |

The change of question 455 made no difference to this reading.

## T21: x787 against today's constants (years 14 to 18)
**No row is lost that today's constants keep.** Both lose the same two of 34, both of the driest land, and x787 is further off: rain 292 mm/yr (299, 277, 264, 296, 323) against 251 (242, 287, 236, 255, 237), limit 210; humidity 0.400 against 0.390, limit 0.347. No step above Courant number 1; G 1.75 against 1.61.

Change in units of the December allowances, as a measure of chance only (that rule was made for the smoothing and gives no verdict here). *Corrected after the code review the same day:* those allowances are for means of ten years; for five years against five they are larger by √2, so the numbers first reported were 1.41 times too large (the net +5.3, now +3.7). The same five rows stay beyond two allowances:

| row | today's | x787 | in allowances |
|---|---|---|---|
| net at the top, distance from the reference, W/m² | 1.77 | 3.76 | **+3.7** |
| evaporation of land, distance, W/m² | 14.1 | 17.4 | **+2.8** |
| rain, driest class | 0.759 | 0.908 | **+2.7** |
| rain, all land | 0.175 | 0.247 | **+2.4** |
| evaporation of Amazon and Congo, W/m² | 6.8 | 11.2 | **+2.0** |
| evaporation by region and month, W/m² | 30.1 | 31.8 | +0.8 |
| too warm in local summer, K | 0.47 | 0.68 | +0.7 |
| rain, 13 regions | 0.398 | 0.400 | 0.0 |
| 2 m temperature by region and month, K | 2.85 | 2.75 | −0.3 |
| sensible heat by region, W/m² | 28.6 | 27.5 | −0.7 |
| rain map, 1 − correlation | 0.183 | 0.163 | −0.9 |
| runoff share | 0.086 | 0.074 | −0.9 |

**The same constants on both grids**

| | today's: T42, T21, difference | x787: T42, T21, difference |
|---|---|---|
| exact net at the top, W/m² | +2.71, +2.82, +0.12 | +3.57, **+4.81**, **+1.24** |
| clouds' effect on sunlight, W/m² | −49.7, −55.5, −5.8 | −47.5, −51.7, −4.2 |
| clouds' effect on heat, W/m² | 25.7, 30.1, +4.4 | 24.1, 27.9, +3.8 |
| cloud cover | 0.582, 0.608, +0.025 | 0.575, 0.592, +0.017 |

**On the planets' grid x787 is a worse Earth than today's constants in net, land rain and land evaporation.** Its net there would be above the limit N1 has at T42 (+4.02).

## Maps (opened and looked at)

![rain](../figures/tuning/x787_y4to6_rain.png)

**Rain.** The belts are in place. Too wet: India, the Bay of Bengal and Burma, the Arabian Sea, the western Pacific, Central America, the Andes. Too dry: the equatorial Indian Ocean, the Amazon and southern Brazil, the Atlantic rain belt. Less today's constants: more rain from Bengal to southern China, in the northern Amazon, eastern Brazil, central and southern Africa; less in northern India and Pakistan, central Asia, northern Australia and the south-western Pacific. Inside the pink outlines (the driest land) the change is small and patchy.

![clouds](../figures/tuning/x787_y4to6_clouds.png)

**Clouds and temperature.** As in round 1: clouds too bright over the western Pacific, the Arabian Sea and off Central America, too weak off Peru and California and over southern China; cover far too low around Antarctica and too low over most seas; clear sky lets out too little heat over the tropics, most over the eastern Pacific. Northern Canada and parts of Antarctica more than 8 K too warm, part of East Antarctica as much too cold. No ripples from the grid.

## Not read, not checked
- **The independent rows** (daily range at the stations, land evaporation, heat of the sea surface, jets) were not read: the tool that has them, `tools/ladder_sheet.py`, has not been tried on joined yearly pieces. They choose nothing.
- `tools/tuning_t21_pair.py` was written during the reading, because the frozen T21 rule compares two smoothings only. It reuses that rule's functions; its values for today's constants are those of the December reading. Reviewed afterwards (medium): three findings, all mended (the factor √2 above; it now checks the constants and settings of both T21 runs and of the T42 scores). Run again: every measured value is the same, only the column in allowances changed.
- The second look at 12 h with x787 (question 457) was tied to a confirmed x787 and is not run. Another one, with today's constants, took its place: `earth-tuning-12h-own.md`.

Files, not in git: `tcm-wt-tuning/out/reading_y4to6.txt` (raw output), `out/tuning/more/{start_more,win_more}.json`, `joined_*`.
