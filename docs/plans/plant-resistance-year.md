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

## 4. Result (2026-12-24; limits committed in f779fb1 before the first number; code review of the tool: nothing important)
**By the rule: undecided.** The year's evaporation of land falls by 5 to 14 W m⁻² of an excess of 24. A quarter of the excess is 6: both columns with held air are clearly above it, with answering air one sits at it (−6.0) and one is below (−4.6).
It is **not** the near-zero effect that question 254b warned of: here less water is evaporated also when the bucket is full, and it runs off.

r_s 67 s/m; W m⁻², year; runoff as share of land rain. Bucket with r_s = 0: 64, 0.29.

| | air held, r_a 75 s/m | air held, r_a halved | air answers, r_a 75 | air answers, r_a halved | reference |
|---|---|---|---|---|---|
| **all land: fall** | **−8.2** (13 %) | **−13.7** (22 %) | **−4.6** (7 %) | **−6.0** (10 %) | excess 24.2 |
| evaporation left | 55.8 | 50.3 | 59.2 | 57.7 | 38.7 |
| **runoff share** | 0.38 | 0.44 | 0.34 | 0.36 | 0.37 |
| wet land (R_n/LP < 1): fall / runoff | −14.3 / 0.50 | −23.1 / 0.56 | −8.0 / 0.45 | −10.2 / 0.47 | 0.53 |
| middle (1–3) | −9.0 / 0.36 | −15.3 / 0.43 | −5.0 / 0.33 | −6.7 / 0.34 | 0.28 |
| dry (> 3) | −1.0 / 0.10 | −1.8 / 0.12 | −0.6 / 0.09 | −0.7 / 0.09 | 0.04 |
| north of 50° N | −13.1 / 0.47 | −20.4 / 0.57 | −7.5 / 0.40 | −9.6 / 0.43 | 0.52 |
| 20–50° N | −6.8 / 0.35 | −11.3 / 0.41 | −3.8 / 0.31 | −5.0 / 0.33 | 0.35 |
| 20° S–20° N | −8.4 / 0.41 | −15.0 / 0.46 | −4.6 / 0.38 | −6.1 / 0.39 | 0.36 |
| 60–20° S | −3.0 / 0.16 | −5.5 / 0.20 | −1.6 / 0.14 | −2.2 / 0.15 | 0.26 |
| Europe | −17.9 / 0.37 | −27.5 / 0.48 | −10.6 / 0.30 | −13.7 / 0.33 | 0.46 |

The right runoff share does not mean the right water: our land rain is 90 and the reference's 62 W m⁻².

Europe by month, latent heat, W m⁻²:

| | J | F | M | A | M | J | J | A | S | O | N | D |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| model | 51 | 78 | 96 | 130 | 130 | 107 | 67 | 57 | 39 | 39 | 55 | 60 |
| air held | 29 | 43 | 55 | 80 | 100 | 112 | 85 | 62 | 40 | 32 | 36 | 34 |
| air answers | 38 | 58 | 72 | 101 | 112 | 112 | 80 | 62 | 40 | 34 | 42 | 44 |
| X-BASE | 5 | 8 | 17 | 38 | 62 | 83 | 86 | 68 | 41 | 21 | 10 | 5 |

Summer comes close to the reference, because water saved in spring is still there in July. With answering air, January to April stay about three to seven times too large.
Check of the tool: r_s = 10⁹ s/m leaves 11 W m⁻², all of it from ground without plants, snow and dew; it does not depend on r_a.

**What the number leaves out. It is not a bound in either direction.**
- *Would enlarge the fall:* less evaporation gives less rain over land (rain is held here).
- *Would shrink it:* warmer, drier air pulls harder. The columns "air held" have none of it, "air answers" a rough form. Fewer clouds would add sunlight at the ground.
- *Makes the number too large for real plants or for a better cover:* every covered class counts as full cover. *Too small:* plants dormant in winter would hold back more than a constant 67 s/m.
- *Direction unknown:* monthly means in place of the day's course; r_a neutral.

## 5. Europe's spring: which part has which cause? (reading only, `tools/europe_spring.py`)
39 land cells, W m⁻². The demand of a wet surface is split by the linear energy balance into an energy part, ζ/(1 + ζ)·R_n, and the rest, which the air adds.

| | Feb | Mar | Apr | May | Jun |
|---|---|---|---|---|---|
| evaporation, model / X-BASE | 78 / 8 | 96 / 17 | 130 / 38 | 130 / 62 | 107 / 83 |
| net radiation, model / CERES | 11 / 12 | 45 / 46 | 94 / 91 | 126 / 127 | 145 / 149 |
| sensible heat, model (minus = into the ground) | −66 | −48 | −38 | −11 | 28 |
| wet demand = energy + air | 6 + 72 | 23 + 73 | 51 + 82 | 77 + 71 | 100 + 68 |
| β / share of samples with β = 1 | 1.00 / 100 % | 1.00 / 100 % | 0.95 / 72 % | 0.79 / 39 % | 0.50 / 19 % |
| rain, model / GPCP | 160 / 66 | 139 / 58 | 108 / 53 | 108 / 74 | 69 / 84 |

- **Net radiation: no.** April +2 of 92 W m⁻² excess; it is right within 4 W m⁻² from February to June.
- **Full bucket: yes, as the condition, but from rain, not from snowmelt.** Snow never exceeds 1 kg m⁻² in the mean, snowfall 7 W m⁻² at most. Winter rain is about twice GPCP's.
- **The air: the main part.** In April 82 of the 133 W m⁻² demand come from the air and only 51 from sunlight. The ground evaporates more than its net radiation and takes the difference from the air (38 W m⁻² downward).
  The 2 m air is **not dry** (relative humidity 86 %) and warmer than the ground (9.0 against 8.4 °C). So it is a supply of warmth from mild air over wet ground, not dry air. That it comes from the sea is likely, not shown. European winters are 5 to 8 K too warm (−4.6 against +1.1 °C in January); question 196 has this already.
- **Shares of April's excess of 92, roughly:** the energy part lies 13 above the observed evaporation (at most 2 of it from too much net radiation); the remaining 79 come from the air. All need the full bucket.
- **So in this bucket 67 s/m takes 29 (air answers) to 52 (air held) of April's 92** with r_a 75 s/m, and 36 to 74 with half of it. What remains goes with the mild, wet winters, which are not a fault of the land scheme by these data; their cause was not looked for.
