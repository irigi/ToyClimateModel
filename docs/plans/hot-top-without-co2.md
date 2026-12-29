# Why the air high up is so hot on planets without CO2 (29 Dec 2026)
Diagnosis, offline; no 3-D run, no formula, default or limit changed, nothing repaired, no wind read. Tool: `tools/hot_top_columns.py`, on the branches `planet-item-rules` and `lw-low-co2`, not on main (128 columns per state, clear sky unless said; RRTMG through climlab, only run, nothing fitted or copied). The code review found one fault: RRTMG counted vapour with Earth's gravity. Mended and redone; item 6 moved by up to 16 %, the conclusion not.
A repair was tried afterwards and failed: `docs/plans/longwave-low-co2.md`.

**Result: a fault of our formulas, not physics.** On a planet without CO2 the longwave cancels the vapour's own opacity high up, so the vapour there takes up starlight but can hardly give off heat.

## The two terms
1. **Longwave, the main one** (`semigray.rs`, `layer_optics`): the opacity of the strong band is (p/p_ref)^0.45 [7.8 + 30.9 ln(1 + 19262 q)] + 3.84 L, not below 0. L is the logarithm of CO2 / 360 ppm. For no CO2 it is set at 1e-9 ppm, and the CO2 part is then **-45 at every height**. The vapour part at 50 hPa and q = 0.15 g/kg is +13. The sum is cut to 0: no emission in the strong water lines down to about 500 hPa. The window band has the same fault. At 380 and 400 ppm the CO2 part is about +0.2 to +0.4: no effect.
2. **Shortwave, needed as well:** the new star-following form (default since 18 Dec) heats this air at 1.3 to 2.1 K/day where the old form had 0.25 to 0.4 and RRTMG has 0.8 to 1.2. Its CO2-like "dry" part, which stays on without CO2, is only 0.06 K/day of it.

## Heating and cooling, global means, K/day
| state | sigma | T | vapour, mg/kg | sunlight ours / RRTMG | longwave ours / RRTMG | longwave ours without the CO2 term |
|---|---|---|---|---|---|---|
| 3000 K, day 150 | 0.053 | 327 | 174 | +2.1 / +1.2 | -2.0 / -9.4 | -20 |
| 3000 K, day 150 | 0.101 | 290 | 254 | +1.9 / +1.6 | -1.9 / -6.7 | -8.6 |
| item 6, 1200 W/m2, day 1800 | 0.014 | 335 | 141 | +1.0 / +1.4 | -1.1 / -11.0 | -15 |
| item 6, 1200 W/m2, day 1800 | 0.053 | 310 | 144 | +1.3 / +0.8 | -1.4 / -7.1 | -16 |
| Hab 1, last day | 0.053 | 169 | 0.0 | +0.06 / +0.17 | +0.13 / -0.02 | +0.12 |

Sunlight and longwave balance each other within about 0.1 K/day over most of sigma 0.02 to 0.14 in item 6 (0.3 in the 3000 K planet). Cloud changes at most 0.2 there. So mixing, sponge and made energy aren't needed to explain it; they were not measured. The sponge damps winds above sigma 0.02 only and gives their energy back as heat.
Outgoing longwave of the same air: 290.6 against RRTMG's 334.2 W/m2 (3000 K), 210.3 against 242.5 (item 6), 187.9 against 189.1 (Hab 1).

## Where each scheme settles: one mean column, vapour and all below sigma 0.2 held, no motion
| temperature at sigma 0.007 / 0.024 / 0.053 / 0.101 | item 6 | 3000 K |
|---|---|---|
| the 3-D run | 345 / 327 / 310 / 289 | 298 / 323 / 327 / 290 (still warming) |
| **our scheme** | **342 / 327 / 309 / 287** | 349 / 340 / 320 / 287 |
| ours without the longwave CO2 term | 197 / 196 / 199 / 208 | 199 / 202 / 208 / 220 |
| **RRTMG** | **194 / 177 / 185 / 201** | 210 / 187 / 195 / 215 |
| ours without the "dry" shortwave part | 339 / 324 / 306 / 284 | 345 / 337 / 317 / 285 |
| ours, blackbody star | the same (its star is one) | 357 / 347 / 326 / 292 |
| ours, longwave from before ee441d1 | 170 / 201 / 217 / 226 | 181 / 213 / 228 / 236 |
| ours, shortwave form from before 18 Dec | 241 / 237 / 235 / 234 | 253 / 245 / 240 / 236 |
| ours, both old | 160 / 190 / 206 / 217 | 169 / 199 / 213 / 225 |

Our scheme alone gives the 3-D profile of item 6 within 2 to 3 K above 100 hPa. Hab 1 lies within 13 K of RRTMG's balance everywhere.
*Limits:* RRTMG is not a line-by-line model and was built for Earth; sunlight inside its bands keeps the Sun's fine structure; its top layer is doubtful. Vapour was held at our hot runs' values; colder air would hold less. "Without the CO2 term" means the opacity of 360 ppm, a test, **not a repair**.

## Published values
- **Yang et al. (2019), Fig. 15c,d** (synchronous, M star, 1360 W/m2, no ozone, 376 ppm CO2), five models: 178 to 185 K at 10 hPa, about 180 to 200 K at 50 hPa, vapour there 1e-6 kg/kg or a little more [read from the figure]. None is hot.
- **Yang et al. (2013), Fig. 2b** (item 6's paper, no CO2): vapour high up at 1200 W/m2 about 3e-7 by volume, under the star [figure]. Ours: 140 mg/kg, 2.2e-4, about 700 times more (global mean, day 1800).
- **Kopparapu et al. (2017), Fig. 4b** (item 4's paper, no CO2), 3000 K, 8.8 days: about 4e-5 by volume at 1 hPa [figure]. Ours at 2 hPa: 70 mg/kg, 1.1e-4. No temperature profile of this planet is printed; their text names up to about 210 K for other warm cases.

## Which change made it
Not the spectrum: a blackbody makes the balance up to about 8 K *warmer*. **Between the old scouting run and ours it is c7d21f0 alone (18 Dec, new shortwave form).** The old run (`hm18_fix`, 15 Dec) already had the longwave fault: its own program gives the same outgoing longwave as today's on its last state (291.58 W/m2), but 0.36 instead of 2.37 K/day of sunlight at sigma 0.053. Its air settled where too little cooling met too little sunlight. The longwave fault came in with ee441d1 (15 Dec, before that run); before it, no CO2 counted as a huge CO2 greenhouse, a larger fault. Taking back either change alone cools sigma 0.05 by 75 to 90 K. The test of ee441d1 looks only at the heat leaving the top, not at single layers.
*Corrected on 29 Dec:* a first version said that both commits came after the old run and that it was cold because of the older fault. That was wrong; I had read the commit in its record, not that its program carried the change already.

## What it can touch
| rows | CO2 | touched? |
|---|---|---|
| item 4, all three planets; item 6, all sunlights | none | **yes, all rows**: heat to space, cloud and vapour high up, winds, and the time-step break-off |
| the old scouting runs of items 4 and 6 | none | yes: the 1800-day runs by this fault, the two that broke off on days 263 and 304 by the older one |
| items 2, 5, 9 and Hab 1 | 400 ppm | not by the CO2 term; the shortwave form is a separate, smaller question |
| item 7 | 380 ppm | no |
| Earth | 348 to 800 ppm | no (at 348 ppm the term is -0.1) |
How much the surface temperature of items 4 and 6 would move isn't known: it needs a run.
