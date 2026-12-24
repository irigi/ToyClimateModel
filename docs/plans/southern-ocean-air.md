# Why the open sea 60–40° S takes heat from the air: plan of the reading (question 284)

Branch `southern-ocean-air`, 2026-12-24. Written and committed **before anything was computed**. Saved output and published data only: no run, no repair, no tuning, no default.

**Known beforehand.** From the ladder sheet, open sea 60–40° S, cells with NOCS (step 1 / step 0 / NOCS): sensible −11.9 / −18.5 / +9.0 W m⁻², latent 77 / 87 / 47. From "2026-12-24 (20)": sea − air at 10 m −0.46 K against +0.81 (NOCS);
humidity difference 1.83 against 1.29 g/kg; 24 of 10 602 cell–months of NOCS carry its good quality flag there. From the search of this question, values of the buoy below. No ERA5 value for the band has been seen.

## Sources
| | what | read as |
|---|---|---|
| **NOCS v2.0** (Berry & Kent 2009, 2011) | ships, 10 m, 1997–2006; on disk | fluxes and state. Its own page warns that "in very poorly sampled regions, such as the Southern Ocean, the uncertainty estimates themselves may be unreliable" (CEDA and GDEX catalogue pages, opened) |
| **ERA5** (Hersbach et al. 2020) through WeatherBench 2, 1.5°, 1990–2019 | reanalysis; the second source | sea surface, sea ice, 2 m temperature, 10 m wind, sensible and latent heat, T, q, ω on levels |
| **ERA5** through ARCO-ERA5, 0.25°: 360 single hours (1991, 1994, …, 2018; days 5, 15, 25; hours 00, 06, 12, 18 in turn; as `tools/era5_stress.py`) | needed because the 2 m dew point is empty in WeatherBench 2, and for the weather inside a month | 2 m temperature and dew point, sea surface, 10 m wind, both fluxes. Every second point. Only monthly sums on the T42 grid are kept |
| **Buoy SOFS**, 47° S 142° E, March 2010 to May 2023, in Sreenath et al. (2025), Weather Clim. Dynam. 6, 1797, Table 1 (opened) | the only direct measurement used; fluxes by COARE 3.5 from measured air, 62 % of the hours | sensible +11.65, latent +67.46 (upward); ERA5 at the same hours +9.99 and +73.62; sea − air about 0.75 K |
| NCEP/NCAR R1 | an old reanalysis, on disk | beside, never for a verdict, except temperature aloft as a second opinion |

ERA5 is a model steered by observations; over this sea mostly by satellites. It computes its fluxes by its own formula. It is not independent of ships and buoys.

## Cells and time
Open sea of the model (land = 0, sea ice < 0.01 in that month) between 60 and 40° S, and cells where NOCS has data, the same for all sources; bands of 5°. Months weigh equally. Step 0 = control year 7 (`out/q141/year`), step 1 = sea year 8 (`out/ladder/sea/years`).
Range from year to year: largest minus smallest of the gate's years 2–6, from its 73 snapshots a year, where the field is in them (sea surface, 2 m, levels). Wind, fluxes and 2 m humidity are not: there the range is "not known".

## 1. Can NOCS be trusted here?
Gap = reference − model. For each flux, band mean over the year:
- **The gap is real:** the model lies on the same side of NOCS and of ERA5, and the smaller of the two gaps is more than twice |NOCS − ERA5|.
- **The gap is mostly the reference's:** the gap to ERA5 is less than half of the gap to NOCS.
- **Real in sign, size uncertain:** everything between, if the side is the same. Different sides: **undecided**.

At the buoy's cell each source stands beside the buoy; "supported" = within 5 W m⁻² (sensible) and 10 W m⁻² (latent). These two limits are assumptions, about the size of ERA5's published error there (1.7 and 6.2) with room for other years.
Also printed: NOCS's own bias and total error, the share of cell–months by quality flag, and where NOCS and ERA5 part company (temperature, humidity or wind; band; month).
**Sampling of NOCS cells:** ERA5's mean over all open sea minus over the cells with NOCS data; and ERA5's mean weighted towards the best-flagged fifth of the NOCS cell–months minus the plain one.

## 2. The state, by month and 5° band
Sea surface, 2 m air, sea minus air, humidity at 2 m and its difference to the saturated sea, 10 m wind, share of the time with stable air (virtual temperature at 2 m, moved down dry-adiabatically, above that of the sea), lowest level (about 60 m): model step 0 and 1 beside ERA5. NOCS at 10 m beside the model's 10 m values.
**The prescribed sea surface:** if the model's sea is colder than the reference's by at least half of the missing sea − air difference, the sea surface is a cause; below a fifth it is not; between: a part.

## 3. Parts of the flux gap
The model's hourly state (every fifth hour, as before) is moved by the monthly difference reference − model of sea − air temperature, of the humidity difference and, as a ratio, of the 10 m wind; the law is the run's own or COARE 3.5 (no cool skin). All 16 combinations; each part is the mean over all orders (Shapley).
- **temperature**, **humidity**, **wind**, **exchange coefficient** (the run's law → COARE 3.5): the four parts.
- **rest, model side:** saved flux − the run's law rebuilt offline.
- **rest, reference side:** reference flux − COARE on the moved state. For ERA5 this is split further with the 360 hours: *weather* (COARE on ERA5's own hours − COARE on the moved model hours) and *ERA5's own formula* (its flux − COARE on its own hours).
Everything is printed with its sum. For NOCS the state is moved at 10 m, for ERA5 at 2 m (wind 10 m).
- **Main cause:** a part with at least half of the gap, against NOCS and against ERA5. **Contributes:** at least a fifth against both. **Not:** below a fifth against both. Else **undecided**. If the reference side's rest is larger than half of the gap, no part is called the main cause.

## 4. If the air differs: where and when
Only if the sea minus air difference misses both references by more than NOCS's bias error (0.2 K for air, 0.19 K for the sea, together 0.28 K).
- **Heights:** model minus ERA5 (NCEP R1 as second opinion) at 2 m, the lowest level, 925, 850, 700 and 500 hPa, temperature relative to the model's and ERA5's own sea surface, by month. ERA5 is interpolated in ln p between its 2 m value and the levels above the ground.
  - *Largest at the ground and less than a third of it at 850 hPa* → the fault is made in the lowest layer: exchange or mixing are candidates.
  - *At least two thirds of it still there at 850 hPa* → the whole lower air mass is too warm: what is carried in (advection, sinking) or too little cooling are candidates.
  - Between: both stay open.
- **Kind of weather:** distribution of sea − air (share of the time below −2, −2 to 0, 0 to 2, 2 to 4, above 4 K) against ERA5's hours. *Too few cold outbreaks:* the share above 2 K is less than two thirds of ERA5's. *Too many warm spells:* the share below 0 is more than 1.5 times. Mean and covariance of the north wind and the 2 m temperature are printed beside.
- **Months:** a cause that works all year is preferred to a seasonal one if the bias in every month is at least half of its yearly mean.
- **The saved heat and vapour budgets** (processes, monthly, both steps) of the lowest three levels and of the layer up to 850 hPa: which process warms and dries the layer, and whether it goes with the bias from month to month and band to band (correlation, printed with the number of points). There is no observed counterpart, so a budget term can only be a **candidate**. Nothing is called a cause from it.

## Stop and report
A run would be needed; a source of the table does not open; free disk below 10 GB; an error in the model's code.
Not opened: Bharti et al. (2019, the NOAA repository refuses the file), Berry & Kent (2009, 2011: only their catalogue pages and the errors in the files). None is needed for a verdict. Tool: `tools/southern_ocean_air.py`; its code is reviewed before its numbers are read.
