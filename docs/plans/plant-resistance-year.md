# Would a resistance of plants lower the year's evaporation of land? (question 292)

Branch `vegetation-tuning-reading`, 2026-12-24. Offline: saved gate year, no model run, no model code, no repair. Order of magnitude only.
The question: is the resistance worth a repair of its own? Tool: `tools/plant_resistance_year.py`.

## 1. Method (written before any number with r_s > 0)
- **Bucket of question 254b:** one bucket per land cell, daily rain and melt of the gate year, 3 h steps, 150 kg m⁻², runoff only when full, year repeated until the water returns.
- **Factor:** β becomes k = β·[(1 − c) + c·r_a/(r_a + r_s)]. r_s = 67 s/m, as published (Milly & Shmakin 2002b), not touched. c = plant cover.
  The factor is LaD's; the weighting by cover is ours. c = 0 gives today's ground.
- **Evaporation:** E = k(1 + ζ)/(1 + ζk) · E_w, the linear surface energy balance with net radiation held; E_w, the demand of a wet surface, is derived from the saved year so that r_s = 0 gives that year back. Snow-covered ground keeps today's evaporation. Rain held.
- **Cover map:** Copernicus 2019, 1 − "bare or sparse" − permanent ice, already read for questions 252 and 265. Cover is on the high side: a covered class counts as fully covered, all year (no dormancy). Land mean 0.83.
- **r_a:** ground to the lowest level (63 m), neutral, z₀ 0.1 m, from the saved monthly 10 m wind. By day the air is unstable and r_a smaller; a second column takes half of it.
- **Air held:** temperature and humidity of the lowest level stay.
- **Air answers (my simplest answer):** the air near 850 hPa (σ 0.87) is held instead, and the lowest air becomes warmer and drier with the fluxes. That is one more resistance R in series for heat and vapour:
  k′ = k(r_a + R)/(r_a + kR). R = humidity drop from 2 m to σ 0.87 over the evaporation, per cell, from the model's own year (median 79 s/m). It is a rough mean: it takes all vapour to leave upward and none sideways.

## 2. Validation, r_s = 0
Limits: evaporation within 5 %, runoff share within 0.05, in **every** group and every column. They are those of question 254b, carried over and not chosen here. Each row was tried on the unchanged form before freezing, so I had seen that all pass. Southern land 60–20° S passes just barely (+5.0 %).
Europe by month, printed, not judged: within 7 W m⁻² (July +6).

| group (cells) | evaporation, model → bucket, W m⁻² | runoff share, model → bucket |
|---|---|---|
| all land (1309) | 62.9 → 64.0 | 0.28 → 0.29 |
| wet, middle, dry | 79.5 → 80.8, 69.2 → 70.4, 34.6 → 35.4 | 0.37 → 0.39, 0.26 → 0.27, 0.07 → 0.07 |
| Europe (39) | 75.6 → 76.8 | 0.20 → 0.18 |

What this does and does not show: E_w is made from the same year's evaporation, so evaporation is close by construction. The check covers the water: that the bucket fills, empties and overflows as the model's does.

## 3. How the answer is read (fixed now)
The model's land evaporates 24 W m⁻² too much (62.9 against 38.7). Fall of the all-land year mean at 67 s/m:

| reading | condition |
|---|---|
| **worth a repair of its own** | at least a quarter (6 W m⁻²) in all four columns |
| **not** | below a tenth (2.4 W m⁻²) in all four |
| **undecided** | anything else |

A quarter and a tenth are question 254b's.
