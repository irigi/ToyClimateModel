# The 12 h smoothing with today's constants at T42, read once (2027-01-01, 23:55): 2.4 h stays

Rule, written before the start: `earth-tuning-12h-own.md` (question 457). Read once, with the four commands of that page, at 1015d7c. Nothing was changed after the reading.

**In plain words:** the longer smoothing time of 12 h is sound on the fine grid: it holds every limit, and its deserts are drier than with 2.4 h, which is right. But it does not describe the Earth better: its score is a little worse than that of 2.4 h, within what chance does. The better score it had in December did not come back. By the rule 2.4 h stays. Nothing is switched.

## Verdict: 2.4 h STAYS at T42
1. **Every limit holds with 12 h and a 15 min step.** Met.
2. **J lower than that of 2.4 h beyond chance: NOT met.** 16.62 against 16.07: higher by 0.55, within chance (0.81). It had to be below 15.26.

T21 keeps 2.4 h as decided before.

**The run:** `h12own_t42`, years 17 to 20 (17 left out), 16:03:55 to 23:54:01, all with code 0, whole and as planned, no warning, checksums unchanged. Compared with `start_more`, years 15 to 17, 2.4 h. Both with today's constants and a step of 15 min.

**The difference named beforehand, beside the verdict:** the 12 h state was made with a step of 10 min and converted to 15 min before year 17. The difference in new constants does not exist here.

## Limits

| limit | allowed | 2.4 h, years 15 to 17 | 12 h, years 18 to 20 |
|---|---|---|---|
| horizontal Courant number, years read | 0.8 | 0.751 (0.694, 0.751, 0.740) | **0.796** (0.762, 0.796, 0.745), kept by 0.004 |
| the same, left-out year | 1 | none left out | 0.775 |
| vertical Courant number | 1 | 0.627 | 0.604 |
| last three waves at 200 hPa | 1.14 | 0.202 | 1.062 (1.056, 1.055, 1.076) |
| hook at 200 hPa | none | 0.45, none | 0.79, none |
| growth at 200 hPa, % a year | within 2.8 errors | +0.8 ± 1.5 | +0.9 ± 1.0 |
| 850 hPa | not "piles up" | 0.13, "neither" | 0.67, "neither" |
| skin temperature, K | 180.7 to 340.1 | 188.7 to 336.2 | 187.7 to 335.6 |
| air temperature, K | 158.1 to 323.4 | 162.1 to 318.8 | 161.8 to 318.7 |
| not finite, model stop | none | none | none |
| smoothing's own share, W/m² | 0.01 | 0.0000 | 0.0000 |
| storm index G, each year | 2.0 | 1.90, 1.66, 1.61 | 1.53, 1.64, 1.64 |
| driest land, rain, mm/yr | 228.2656 (strict 210) | 198.0, kept by both | 184.0, kept by both |
| **driest land, humidity** | 0.3509 (strict 0.347) | **0.3518, LOST by both** | **0.3351, kept by both** |
| N1, exact net, W/m² | −1.98 to +4.02 | +2.71, met | +2.70, met |
| P5 rows | | 17 of 19 | 17 of 19 |
| **limits tool** | | DOES NOT HOLD | HOLDS |

- **One row changes side:** the desert humidity, missed by 2.4 h and kept by 12 h. No row is lost by 12 h. In both, northern snow and computing time fail, as before, and are not counted.
- The wave limit measures against a power law; 12 h leaves much more energy in the last waves than 2.4 h, by design.

**Driest land by year**

| | rain, mm/yr | humidity |
|---|---|---|
| 2.4 h, years 15, 16, 17 | 198.5, 186.5, 209.1 | 0.3545, 0.3461, 0.3547 |
| 12 h, years 18, 19, 20 | 194.2, 175.7, 182.0 | 0.3396, 0.3328, 0.3330 |

## Score

| | 2.4 h | 12 h | change; chance |
|---|---|---|---|
| **J** (single years) | 16.07 (15.67, 15.99, 16.47) | 16.62 (16.48, 16.43, 17.05) | **+0.55; 0.81, within chance** |
| J without cloud water | 12.95 | 13.34 | +0.39; 1.08 |
| exact net, W/m² | +2.71 (2.86, 2.84, 2.39) | +2.70 (2.60, 2.76, 2.70) | −0.01; 0.47 |
| H2, clouds' sunlight error, W/m² | −4.31 | −4.37 | slightly larger |
| E1 | 1.47 | 1.57 | +0.10; 0.14 |
| E2 clouds' net effect, tropics | 1.93 | 2.06 | +0.13; 0.12, **worse** (just beyond) |
| E3 cloud cover | 1.42 | 1.35 | −0.07; 0.02, **better** |
| E5 | 0.20 | 0.28 | +0.08; 0.13 |
| E6 | 2.14 | 2.12 | −0.02; 0.08 |
| E7 Hadley cells | 0.66 | 0.51 | −0.15; 0.14, **better** (just beyond) |
| C; E4n | 1.77; 4.03 | 1.81; 3.98 | C +0.04; 0.10 |
| clouds' effect, sunlight / heat; cover | −49.7 / 25.7; 0.582 | −49.8 / 25.4; 0.596 | |
| rain, mm/day; rain map | 3.03; 0.822 | 3.02; 0.803 | |

**Information only:** the two years of 31 December, 12 h with a step of 10 min, had J 15.63 (15.07, 16.26), desert rain 232 mm/yr (203, 261) and humidity 0.349. The three years here are worse in J and drier over the deserts. Whether the step or the weather of the years makes that difference is not known.

## What it means for the next runs (nothing of it is made or started)
- **Coupled run, T42:** smoothing **2.4 h, step 15 min**. The December coupled state already has both in its record; only the energy repair has to be set there. It gets today's constants: question 458, closed by the owner on 1 January (corrected on 2 January; this line had called it open).
- **400/800 ppm pair, T21:** smoothing **2.4 h, step 20 min**, with today's constants too.
- No case with 12 h is needed on either grid.

**Not done:** no maps were made; the page did not ask for them.

Files, not in git: `tcm-wt-tuning/out/tuning/h12own/reading.txt` (raw output, unchanged), `t42.json`, `joined/`.
