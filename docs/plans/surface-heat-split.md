# Why the gate Earth's surface gives so little sensible heat: plan of the measurement

Branch `surface-heat-split`, 2026-12-24. Written and committed **before any flux, difference or fraction was
computed**. Saved data only; nothing is repaired or tuned. Known beforehand: global sensible 6.1 against 24 ± 7,
latent 98.4 against 88 ± 10 W m⁻² (Stephens et al. 2012, Fig. B1), and the crude land/sea split of entry
"2026-12-24 (19)". The gap to explain is G = 17.9 W m⁻², itself uncertain by ± 7.

## Mask
The model's own land fraction (`fields/land_*`, fractional at T42) and sea ice (monthly map). Four classes, by month:
**sea** (land = 0, ice < 0.01), **ice** (land = 0, ice ≥ 0.01), **land** (land ≥ 0.99), **coast** (the rest). The saved
fluxes are cell means over tiles, so coasts are reported on their own and never split. Land with and without snow
(snow water ≥ 1 kg m⁻²) and Antarctica are listed separately.

## A. Sea: law or state
1. *Identity from the code:* over open water heat and vapour have the same coefficient, so H/LE = c_p Δs/(L_v Δq) does
   not depend on the exchange law at all. Read from the code, checked on the saved data.
2. *Model law on the saved state* (closure): hourly 2 m temperature and humidity, 10 m wind, prescribed sea surface,
   pressure → flux, against the saved monthly flux. Must return it to 1 W m⁻² (heat) and 5 % (vapour), sea mean;
   otherwise the reconstruction is not used.
3. *Published law on the same state:* the ocean formula of CAM 3.0 (NCAR/TN-464, Large & Pond 1982 neutral values,
   its own stability functions), and a second one (COARE) if its text or official code can be opened.
Error of a published law: taken from its paper; until read, 10 % of the flux.

## B. Sea: state against observations
ICOADS 2° enhanced monthly means (ships and buoys), 1991–2020, the years of the prescribed sea surface: SST − air
temperature, q_s − q, wind speed, and their products. Observations are made near 10–25 m, not at 2 m, so the model is
evaluated at 2, 10 and 20 m and at its lowest level (about 63 m) with its own profile functions; the spread is part of
the error. Only cells and months with observations, the same mask for both. Error of the ICOADS mean difference:
from a published source if one opens, else ± 0.3 K and ± 0.5 g/kg are **assumed** and called so.
NCEP/NCAR and other reanalyses are model products: shown beside, never used for a verdict.

## Reading of A and B (sea, 60° S–60° N)
Law term = published law(model state) − model flux. State term = published law(observed state) − published
law(model state). Sea gap = reference sea sensible heat − model's.
- **State:** state term ≥ 50 % of the sea gap with its error excluded, law term < 25 %.
- **Law:** law term ≥ 50 %, state term < 25 %.
- **Both:** each ≥ 25 %.
- **Undecided:** anything else, or if the error of the state term covers both sides of a limit.

## C. Land
Reference: evaporation of FLUXCOM X-BASE (machine learning on eddy-covariance towers and satellite data; not a
climate model), net radiation of CERES EBAF Ed4.1 at the surface; sensible heat as the remainder, on the year (ground
heat ≈ 0); by month the remainder contains ground heat and is only shown. Evaporative fraction EF = LE/(LE + H).
Regions: latitude bands and the boxes of the rain work; same cells for both.
- H gap over land is split exactly: −ΔEF · R_n(ref) (partition) and (1 − EF_model) · ΔR_n (energy).
- **Too evaporative:** ΔEF > 0.10 over land; **not:** |ΔEF| ≤ 0.05; between: undecided.
- **Rain or scheme:** the reference's own relation of EF to dryness R_n/(L_v P) (rain GPCP), read at the model's dryness,
  gives the EF the model should have with the rain it has. What this explains of ΔEF is "rain", the rest "scheme".
  A share ≥ 2/3 names it, otherwise both.
- Soil wetness: a bucket (150 kg m⁻²) has no observed counterpart in absolute terms; only season (month of maximum and
  minimum) and range are compared, and only if a product opens without registration. Otherwise "not known".

## D. Sum
Contribution of each class to G = its area × (reference − model). Stated with errors; what is left is called unexplained.
The two runs with rain evaporation (years 8 and 9) are put through A–C unchanged.

Stop and report: an error in the code; a needed source closed; a run needed; free disk < 15 GB.

## Addition, after part A was computed and before any observed value was opened
- **Reference for B is NOCS v2.0** (Berry & Kent 2009, 2011; NCAR GDEX d260003, open): the same ship observations as
  ICOADS, corrected for known biases, adjusted to **10 m**, by optimal interpolation, with its own error fields and its own
  sensible and latent heat flux. Years 1997–2006. Same height as the model's values: 10 m. Raw ICOADS (1991–2020) stays as
  the second reference. OAFlux (WHOI) was not used: its server's certificate could not be verified.
- Error of the mean state: the printed total error where the paper or the files give it for the mean; the bias part of the
  files' error does not average out and is taken as the error of the regional mean.
- The files' own sensible heat is the reference of the sea gap where they have data; the published land/sea budget is
  the second.
- Second published law: COARE 3.5 (NOAA PSL's own code), with the prescribed sea surface once as skin and once as bulk
  temperature (cool skin computed). The law term is the mean of CAM 3.0 and COARE (skin), its error their half
  difference.
