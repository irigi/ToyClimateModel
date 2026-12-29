# The clear sky's missing heat: formula or state? (question 399, before it goes to the owner)

Offline, saved runs only, at most 2 threads. **Sections 1 to 4 were written and pushed before the first number of the 3a Earth was read.**

## 1. The question
With rain form 3a the Earth's clear sky sends out 4.1 W/m² less heat than CERES sees (`tools/energy_diag.py`, years 8 and 9). How much is the formula, how much the state of the air?

**Known before (this is not blind).** The same question was asked on 7 Dec for the Earth of that time (`docs/progress/P6.md`, steps 1a to 1c), and the formula has not changed since: against RRTMG *with the same gases* it sent out 4.6 too little; against RRTMG *with the Earth's ozone* 2.3 too much; the state explained +5.5; 3 to 5.5 stayed unexplained even with observed air. On 23 Dec, another Earth year: 3.5 too little (same gases), ozone −7.1. So I expect: B about +3.5 to +4.5, C about −7, D positive.

## 2. Rows
A = CERES less model = 4.09 (maps, every 6 h). Everything below is in the sense "what is added to the model's outgoing heat".

| row | what | how |
|---|---|---|
| B | **the formula:** RRTMG less ours, same state, **same gases** (vapour, 400 ppm CO₂, and the CH₄ and N₂O that the formula was fitted with) | columns of years 8 and 9 |
| C | **gases the model lacks:** ozone (C1); amounts of 2001–2020 and three CFCs (C2) | RRTMG with less without, same columns |
| D | **the state:** RRTMG on observed less on the model's temperature and vapour, all gases; split into temperature, vapour, vapour above 300 hPa | monthly means, two reanalyses (R1 with R2 above 300 hPa; R2), so the spread is the error |
| E | **rest** = A − B − C − D: not explained (reanalysis, monthly means, aerosol, CERES itself) | |

The rule as asked ("formula = same gases, all else is state") is given as asked. **It would count the missing ozone as "state", so B + C, "the formula against the Earth's real gases", stands beside it:** that is what a full table with ozone would change.

**Sample.** Instantaneous: the snapshot nearest the 15th of each month of both years (24), every 4th longitude staggered by row, all rows: 49 152 columns; weights = area, months equal. State: all snapshots of both years as monthly means, every 8th longitude: 12 288 columns. Error of the sample from the two years against each other. All snapshots are at 00 UTC.
**Line by line** (`tools/lbl_moist.py`: vapour, CO₂, N₂) on up to 8 columns in each of 8 classes of vapour, against RRTMG with vapour and CO₂ only. Its mean difference, weighted by class, corrects B; its mean size is the reference's error. Known weakness: no self-broadening of vapour lines (small on Earth columns: at most 0.02 W/m² above 100 hPa by a later check; below 100 hPa not given there).
**Tool:** `tools/clear_sky_split.py`, on RRTMG through climlab 0.9.2. The sealed columns are not touched.

## 3. Words (fixed)
Share of A: at least 2/3 **"mostly the formula"**; at most 1/3 **"not the formula"**; between **"both"**. Said four times: B, B corrected line by line, B + C, B + C corrected. If the error (sample and reference, added) could move a share over a border, the word carries "within the error". A negative share means that a better formula would make the gap larger.

## 4. Known case, before the reading
The tool must repeat the stored columns of 23 Dec: the same RRTMG and the same own fluxes to 0.01 W/m², −3.43 (RRTMG alone) and −7.09 for the globe; and `docs/radiation/calibration.md`: at 290 K, 400 ppm 250.0 (ours) and 255.1 (RRTMG).
**Repeated, 29 Dec:** RRTMG to 6·10⁻¹⁴, own formula to 0, −3.43, −7.09, 250.0 and 255.1. Ozone by latitude, as used here, gives −6.7 on those columns (P6.md: −6.9).

## 5. "Clear sky" in CERES and in the model
The model leaves the cloud out of every column. We use CERES' product "for the total region", made to be the same: observed cloud-free scenes plus a computed correction, −2.2 W/m² in the global mean for heat, +0.5 for sunlight (EBAF Ed4.1 Data Quality Summary, 9 Dec 2021, pp. 3, 5 and Table 2-1, p. 6). So this difference is taken out already; without it the gap would be 2.2 larger. With other weather data the correction for heat changes by less than 1 W/m² regionally (p. 5); no error of its global mean is printed.
