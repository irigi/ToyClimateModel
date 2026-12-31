# Hab 1's own columns through RRTMG, day half and night half (ordered 1 Jan 2027): STOPPED before any flux
**Information, never a target of tuning, no verdict on any row.** The order says: stop if RRTMG's tables do not reach the coldest air. They do not. No flux of either code was computed, so the three questions have no answer yet. Read: temperatures, vapour and ground of the saved state only, no wind.

## What was found [measured on the saved state, all 2048 columns]
RRTMG's longwave has two temperature tables (`rrtmg_lw_setcoef.f90`, climlab-rrtmg 4.85). Below their ends it goes on in a straight line from the last two entries.
- *How strongly a gas absorbs:* five temperatures, 30 K to each side of a middle that depends on pressure (294 K at 1054 hPa, 250 K at 388 hPa, 216 K at 117 hPa).
- *How much heat a layer gives off:* from 160 K upward.

| | day half | night half | globe |
|---|---|---|---|
| coldest air | 152.0 K | 152.2 K | 152.0 K, near 45 hPa |
| air below the absorption table, share of its mass | 0.23 | **0.38** | 0.30 |
| vapour below it, share of its mass | 0.04 | 0.22 | 0.07 |
| ground area whose lowest layer lies below it | 0.44 | **1.00** | 0.72 |
| air below 160 K, share of its mass | 0.008 | 0.005 | 0.007 |
| area with some air below 160 K | 0.39 | 0.24 | 0.31 |

**The three lowest layers are outside the table everywhere on the night half,** by up to 53 K (air of 210 K where the table ends at about 263 K). Those layers send most of the heat down to the ground, which is the main number asked for. The 160 K limit alone would matter little: a few kelvin, in under 1 % of the air.

How wrong RRTMG becomes there is not known; that is the reason to stop, not a proof that it is wrong. The same finding stands in `docs/progress.md` for Ben 1 (23 Dec 2026): "RRTMG is not valid on the night half near the ground". A line-by-line calculation was used there instead.

## What this does to earlier statements
- **"Our outgoing longwave is right on average there (−0.2 W/m²)"** in `red-star-warmth.md`, part 3, rests on RRTMG in Hab 1 columns, night ones among them. It has this weakness besides the ones already named. **It should not be used as evidence that the longwave is cleared for Hab 1's night half.**
- **The reading for the red star's planet of item 5 (+1.7 W/m²):** 8 % of its air and none of its vapour (0.00) lie below the table, the lowest layer on 4 % of the area; coldest air 155.9 K. This was not checked at the time. The effect on that sum is probably small [estimate, not computed]. Its control, the Sun's planet in year 1: 29 %, 3 % and 14 %; that column is weaker than it was presented.

## Proposed way on (needs an order; nothing of it begun)
**Heat with the line-by-line code, light with RRTMG.** `tools/lbl_moist.py` computes vapour, CO₂ and N₂–N₂ for any gravity; its tables run from 150 to 325 K, so 152 K is inside. The tables are on this machine and stay out of git.
- *Gases:* N₂ and 400 ppm CO₂, as the case says; no O₂, ozone, CH₄ or N₂O needed. The code takes N₂–N₂ for the whole air, which is right here.
- *To add:* the same clouds as in our model, as a gray absorption in the cloudy part, about 20 lines; code review.
- *Columns:* 4 per latitude row, a quarter turn apart, 128 in all, weighted by area and split at the terminator as in `tools/thai_hab1.py`. One saved state only, so no measure of chance in time; a second set of places gives the chance of the choice of places.
- *Checks first:* our radiation on all columns repeats the run's last row within 1.5 W/m²; line-by-line against RRTMG on warm day columns that lie inside its tables, within 2 W/m² at the top and 5 at the ground (its stated error from Ben 1).
- *Light:* only the day half has any. RRTMG's light tables have to be checked for reach in the same way before use.
- *Time:* one column has to be timed first.

**Proposed limits (to be confirmed before any number; error = ours less reference, plus = ours too warm):**

| | most | a part | not |
|---|---|---|---|
| night half, heat down at the ground, with clouds | 11 W/m² or more | 5 to 11 | below 5 |
| globe, heat the planet keeps at the top, light and heat | 6 or more | 2 to 6 | below 2 |

*Where they come from:* a ground at 230 K gives off 2.8 W/m² more per kelvin (4σT³), so 5.9 K are worth about 16 W/m²; two thirds of that is "most", and 5 is the reference's own error downward. The globe at 248.6 K loses about 2.9 W/m² more per kelvin (4σT³ times 0.83, the clear-sky share let out), so 3.0 K are worth about 9; two thirds is 6, and 2 is the reference's error at the top. **Both steps from W/m² to K are estimates: air, vapour, clouds and motion are held, which they would not be.**

**In plain words.** We wanted to test our heat radiation on this planet against a well-known finer program. That program was made for the Earth. The air above this planet's night side is far colder than anything in its tables, so on just the side we care about it would be guessing. We stopped before computing. A slower, exact program that covers such cold is already here and was used once before for a similar planet; with a small addition for clouds it can answer the question.
