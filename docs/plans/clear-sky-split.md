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

## 6. Result (29 Dec; plan pushed before as afa7162; 49 152 + 12 288 columns, 64 line by line; about 7 minutes of processor time)

**In plain words.** Against the same gases the formula lets out 3.7 W/m² too little: by the rule as asked, "mostly the formula". But the model has no ozone, and ozone alone holds back 6.7. Against the gases the Earth really has, the formula lets out 3.4 *too much*. A perfect table with ozone would therefore not close the gap of 4.1 but widen it. What is left for the model's air is 2.6 to 5.0: it is about 2 K too cold up to 400 hPa and 7 to 8 K too cold at 150 to 200 hPa. A further 2.5 to 4.9 stays even when the observed air is put in: that part is not shown to be the model's fault.

| W/m², added to the model's outgoing heat | globe | share of 4.09 | 90–65S | 65–40S | 40–20S | 20S–20N | 20–40N | 40–65N | 65–90N |
|---|---|---|---|---|---|---|---|---|---|
| **B formula, same gases** | **+3.71** | 91 % | +4.5 | +3.6 | +2.4 | +4.8 | +3.0 | +3.1 | +3.5 |
| C1 ozone, C2 other gases | −6.67, −0.38 | −172 % | −2.7 | −6.7 | −8.0 | −7.5 | −7.9 | −6.8 | −4.7 |
| **B + C, against the Earth's gases** | **−3.35** | −82 % | +1.8 | −3.1 | −5.6 | −2.7 | −4.9 | −3.7 | −1.3 |
| **D state** (R1; R2) | **+2.57; +4.96** | 63; 121 % | −2.0; 0.0 | +0.1; +3.2 | +0.6; +2.2 | +6.2; +8.9 | +2.2; +3.9 | +1.2; +3.9 | +0.5; +3.1 |
| of it temperature / vapour, each alone | +4.4 / −1.8; +4.4 / +0.4 | | | | | | | | |
| **E rest** (R1; R2) | **+4.86; +2.48** | 119; 61 % | | | | | | | |

(Bands: mean over the band, not its share of the globe.)

**Words by the rule of section 3.** Error of the sample 0.02; of the reference 2.64 (line by line lies above RRTMG in all eight classes, +0.5 in the driest to +4.3 in the wettest).

| | W/m² | word |
|---|---|---|
| B, as asked | +3.71 | **mostly the formula**, within the error (1.1 to 6.4) |
| B corrected line by line | +6.35 | mostly the formula (3.7 to 9.0) |
| B + C | −3.35 | **not the formula** (−6.0 to −0.7) |
| B + C corrected | −0.71 | not the formula, within the error (−3.4 to +1.9) |

**Checks.** The formula offline gives the saved flux to +0.07 (rms 0.50). The sample's mean is 261.52, the maps' 262.05 (00 UTC only; the shares are differences on equal columns and do not feel this). Line-by-line sample: only 8 columns per class, not weighted within the class.
**Too moist aloft?** Not shown: vapour at 300 to 850 hPa is 0.7 to 1.1 of R1 and 1.0 to 1.3 of R2; the two do not agree on the sign of its effect. The cold is the same in both (−2.0 to −2.4 K at 850 to 400 hPa).
**Not covered:** aerosol's heat effect (+1.2, below) would add to the rest; the daily course.

## 7. The +2.2 of sunlight (estimates, not measured)
- **Missing aerosol:** clear sky −3.5 of sunlight, +1.2 of heat, net −2.3; all sky −1.8, +0.66, net −1.1 (Kinne 2019, ACP 19, Table 3, p. 10928). It alone would explain more than all of the +2.2 (1.6 times).
- **Surface albedo:** 2.2 of the 240.7 W/m² that reach the ground under clear sky (Data Quality Summary, Table 2-1, p. 6) is 0.009, if everything reflected at the ground left to space; so at least 0.01 of albedo over the whole globe (observed 29.1/240.7 = 0.121).
- The gap sits over the sea (+2.9 of the global mean; land −0.7), which speaks for aerosol rather than land albedo.

## 8. What it means for question 399
- The gap is no single fault that a better formula would mend. The missing ozone (−6.7) and the formula's own error (+3.7) hide each other in part; the later own table must bring ozone with it.
- An Earth without aerosol should keep about 1.1 W/m² more than the real one (all sky, Kinne). A fair aim for the net flux of this model is then nearer +2.1 than CERES' +1.0. **Estimate; whether to use it is a decision, not made here.**
