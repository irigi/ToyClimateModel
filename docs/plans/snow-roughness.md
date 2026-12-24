# Snow on land keeps the land's roughness: fault, gap or decision, and what it does (question 275)

Saved data and offline arithmetic only: no run, no repair, no value fitted. Ordered by the coordinator on 2026-12-24. **Method and limits are written before any number of this reading.**
SPEC.md §9.4.2 asks for "sea ice and snow 1e-3 m"; the code gives 1e-3 m to sea ice and 0.1 m to snow-covered land.
*Order:* the split in three and the options (a), (b), (c) were asked for by the coordinator (advisor's advice) after I had drafted this plan, but before it was committed and before anything was computed.
**Known to me beforehand:** the desert reading (`bare-ground-roughness.md`): a smoother ground weakens the exchange by day and by night, and the 2 m temperature hardly follows the skin. Land north of 50° N, year mean: sensible
heat −21 W m⁻² (it takes heat out of the air) against +24 of the reference, a gap of 45 (entry "2026-12-24 (20)", C). Nights at the stations 0.9 K too warm, range 3 K too small.
**The advisor's guess, to be measured:** colder snow, and less heat drawn from the air.

## The options
The code has one land tile per cell. Snow covers the share f_s = S/(S + 8.8) of it.
- **(a) as now:** 100 mm everywhere.
- **(b) ice sheets and open snow smooth, forest unchanged:** ln z₀ is the mean of ln 1 mm (open and snow-covered) and ln 100 mm (the rest).
- **(c) all snow smooth**, as the words of SPEC.md read: the same with the whole snow-covered share. Wrong under trees, which stay rough above the snow.
- *Beside them, upper limit:* (c) with the fluxes mixed by area instead of the logarithms.

Heat and vapour: a tenth of z₀, as in the model.

**Three kinds of ground:** *ice sheets* (Greenland, Antarctica: cells that are at least half permanent ice in the Copernicus map, and all land south of 60° S); *forest*; *open* (all other land: bare, grass, crops, shrubs).
The gate carries no vegetation, so **forest is decided by the Copernicus map 2019** (100 m, doi:10.5281/zenodo.3939050): classes 111–116 (closed forest, trees over 70 % of the ground) and 121–126 (open forest, 15–70 %).
Open forest counts as forest; the result with closed forest only is printed. Each cell's effect is split by its shares: open part by (b), forest part by (c) minus (b).

## Data and method
1. **Stations** (hourly, gate year; land ≥ 0.9, snow in at least 10 % of the hours): second way of `tools/bare_ground_roughness.py`, air before the step from the saved flux and stress. *Check:* against the air of the first way
   within 1.5 K and 25 % (medians), and at least 90 % of the hours solved. Only hours with snow (> 1 kg m⁻²).
2. **Map** (all cells with land ≥ 0.99, the 5-daily snapshots at 00 UTC): sensible and latent heat by the law from the saved lowest level. *Closure:* year mean of the rebuilt sensible heat against the saved climatology within
   5 W m⁻² for each region (latent: 10). At the stations ΔH of both ways is compared; the ratio is stated as the map's error. Regions: land north of 50° N without Greenland, Greenland, Antarctica, all land; by month.
3. **(i) Everything held:** ΔH, ΔLE. **(iii) The skin answers, the air held:** emission, both fluxes and the ground; the ground takes 12.1 W m⁻² K⁻¹ for a daily change (nights) and 0.6 for a change that lasts the season
   (I √ω at one year). Snow keeps the skin at or below 273.15 K; what is left over melts snow.
4. **Night temperature** at the stations: change of the 2 m temperature, 21–5 h, in the snow hours, times the share of such hours, averaged over the 35 stations of the record (no snow: 0). The range in the same way.
5. **C_D and C_H** for 100 and 1 mm at winter states (snow, December–February in the north, June–August in the south): neutral, and at the median and quartiles of Ri at the lowest level, for the three kinds of ground.
6. **Sign** of the change of the skin temperature and of the heat drawn from the air, stated for each kind, against the advisor's guess.

## What counts
Share of the error explained at most: everything held or skin answering, whichever is larger; for (b) and (c), and for each of the three kinds of ground apart:
- *north of 50° N:* change of the year-mean sensible heat towards the reference, over the gap of 45 W m⁻²;
- *nights:* cooling of the station nights, over 0.9 K; *range:* growth of the range, over 3 K.

**≥ 50 %: a main cause. 20–50 %: counts. < 20 %: minor.** A change away from the reference is named as such. For ice sheets there is no gap with a reference here: the change is given in W m⁻² and K only.
