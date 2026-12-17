# Question 56: why the first refit failed, and a fit that passes the same rule

2026-12-17, Fable. Offline only. The pass rule of `docs/tuning.md` (2e46c34) is **not changed**. The tables here show
that the rule can be met; they are not adopted.

## Why it failed

1. **The fit and the rule measured different things.** The least squares minimised errors per unit of incident sunlight;
   the rule is in W m⁻². Columns under a high sun, where an error of a given fraction is largest, counted no more than
   columns at sunset. This gave the over-reflection proportional to the incident flux. Per band it sits mostly in
   16000–22650 cm⁻¹ (+1.15 W m⁻² reflected, −1.19 at the surface): Rayleigh scattering, which the form can represent.
   With all 480 candidates, changing only the weight lowers the held-out surface rms from 3.51 to 2.32 and its mean from
   +2.25 to +1.06.
2. **Backward elimination alone gets stuck.** It can drop a term but never replace one. At 14 terms it ends at 1.22 times
   the limit on the fit columns; replacing single terms by other candidates until nothing improves gives 0.84.

## The corrected method

- Multiply every residual by the column's incident flux (W m⁻²), besides the existing group weight √(108/150).
- Eliminate on a smooth measure, (Σ rᵢ⁸)^(1/8) of all value/limit ratios of the rule, on the adiabats and the fit group.
- After the elimination: for each term in turn try every candidate of the same albedo band, keep the best replacement, repeat
  until no replacement helps. Only fit columns are used.

## Result (Sun as TSIS-1; W m⁻²; reflected / surface / absorbed above 500 hPa)

| Columns | limit | present | 13 terms | 14 terms |
|---|---|---|---|---|
| 108 adiabats, rms | 2.5 | 2.50 / 4.07 / 3.66 | 1.70 / 1.76 / 2.10 | 1.35 / 1.39 / 1.88 |
| 108 adiabats, mean | 1.5 | +1.40 / +2.62 / −2.49 | −0.86 / −0.39 / −0.02 | −0.42 / −0.28 / −0.28 |
| held out (question 56), rms | 2.5 | 3.74 / 7.07 / 3.49 | 1.72 / 2.09 / 1.73 | 1.82 / 2.28 / 1.06 |
| held out, mean | 1.5 | +3.32 / +6.32 / −2.68 | −0.01 / +1.01 / +0.15 | +0.33 / +1.39 / +0.17 |
| 150 new columns, year 3, rms | 2.5 | 3.58 / 6.99 / 3.08 | 1.66 / 2.06 / 1.55 | 1.68 / 2.16 / 1.00 |
| 150 new columns, year 3, mean | 1.5 | +3.12 / +6.32 / −2.44 | −0.21 / +0.95 / +0.37 | +0.14 / +1.21 / +0.31 |
| red stars, largest value / limit | 1 | 1 | 0.87 | 0.84 |

12 terms fail on the old held-out mean (1.59). The new columns (seeds 777 and 778, 150 each; year 2 is similar) were drawn after
the tables were made. The old held-out group has now been looked at twice, so the real fit needs new held-out columns.

## With clouds (as in `star-bands-refit.md`, section 2)

Atmospheric absorption: both keys 71.2 → 74.8 (13 terms) or 74.6 (14) W m⁻², default 82.5. Absorbed sunlight 235.8 → 237.6.
Sunlit open ocean against RRTMG with the same clouds: atmosphere **+0.3** (13) and −0.3 (14); present table −7.9, default +15.4.
Expected rain change: 3.6 / 28.9 = **−0.12 mm/day**, so the baseline goes from 3.64 to about 3.52. This ignores the slower
response of the climate. With the MACv2 aerosol another 3.8 W m⁻² (about −0.13 mm/day).

## Scripts

`tools/proto/sbr_why.py` (bands, weights; run first), `sbr_elim2.py` (fit with replacement), `sbr_fresh.py` (new columns), `sbr_allsky3.py`
(clouds). Working scripts, run from the repository root with `out/q56` and `out/q53/t42_default` present and an existing `out/sbr/`. They
need the `q56` functions of `tools/fit_sw_star_bands.py` from PR #58. Tables: `tools/proto/ts13.json`, `ts14.json`.
