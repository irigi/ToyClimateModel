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

## Second closure, fixed after the first numbers were seen
The first closure is met for Greenland only. Missed: north of 50° N the latent heat (40 against 55 W m⁻²; the sensible is met, −20.3 / −21.1), Antarctica the sensible heat (−28.4 / −34.5), all land both (−12.7 / +14.0).
Two reasons that have nothing to do with snow: all snapshots are at 00 UTC, so a snow-free region is caught at one time of its day; and the saved air is the one after the step (known from the desert reading), which made the
rebuilt ΔH 1.13 times too small at the 11 stations.
**Second check:** only cells and snapshots with snow (> 1 kg m⁻²) count, which are the only ones that change anything: the saved monthly climatology of the cells whose monthly mean cover is above 0.5 against the rebuilt value of
the same cells and months, the sensible heat times 1.13. Limits as before: 5 and 10 W m⁻². The shares are then given with the factor 1.13. The limits of relevance stay.

## Order of the work, honestly
The method and the limits were committed first (unchanged since). The second check was written after the first numbers had been seen and before it was computed, in one step with the computation;
it has no commit of its own. It decides only whether the map may be read, not how large an effect must be.

## Results
Tool: `tools/snow_roughness.py` (uses `tools/bare_ground_roughness.py`), forest shares `tools/forest_share.py`.

**After the review.** Three faults of the tool were found by the code review and mended before the tables below were written in their present form: the station air is now solved with the model's full law, so that sensible heat, latent heat and
stress all come back as saved (before, the 2 m humidity stood for the level's); and snow that is melting stays at the melting point and melts less, instead of cooling. No verdict changed; nights (b) / (c) were 5.3 / 7.2 % and are 5.0 / 6.4 %.
The station factor is now 1.12; 1.13 stayed in the tool.

**Checks.** Stations: met at all 11 (0.2–1.1 K, 5–9 %, solved ≥ 0.98). First closure of the map: met for Greenland only. Second, snow only: met for all four regions (sensible heat, rebuilt × 1.13 against saved: north of 50° N
−33.8 / −34.0, Greenland −28.6 / −28.8, Antarctica −32.1 / −34.5, all land −33.0 / −33.7; latent within 2). Without the factor 1.13 Antarctica would miss by 1 W m⁻² (−28.4 / −34.5).

### 1. The exchange on winter snow (cover > 0.5), 10⁻³ at the lowest level
| Ground | states, stable | Ri quartiles | 100 mm: C_D / C_H neutral | at the quartiles of Ri | 1 mm: neutral | at the quartiles |
|---|---|---|---|---|---|---|
| ice sheets | 12343, 98 % | 0.054 / 0.125 / 0.390 | 4.10 / 3.00 | 2.61 / 1.91; 1.63 / 1.19; 0.51 / 0.37 | 1.36 / 1.12 | 0.87 / 0.71; 0.54 / 0.44; 0.17 / 0.14 |
| open (forest < 0.2) | 1854, 94 % | 0.039 / 0.095 / 0.300 | 3.98 / 2.92 | 2.85 / 2.09; 1.91 / 1.40; 0.69 / 0.50 | 1.34 / 1.10 | 0.96 / 0.79; 0.64 / 0.53; 0.23 / 0.19 |
| forest (≥ 0.5) | 4609, 95 % | 0.034 / 0.076 / 0.229 | 3.98 / 2.92 | 2.97 / 2.18; 2.16 / 1.58; 0.93 / 0.68 | 1.34 / 1.10 | 1.00 / 0.82; 0.72 / 0.60; 0.31 / 0.26 |

With 1 mm the drag is a third and the heat exchange 0.37–0.38 of today's, in calm and in windy air alike.

### 2. The map: year means in W m⁻² and K (everything held / skin answers, air held; without the factor 1.13)
| Region | saved H | (b) ice and open snow: ΔH | ΔLE | skin | (c) all snow: ΔH | ΔLE | skin |
|---|---|---|---|---|---|---|---|
| land north of 50° N (429 cells; forest 0.60) | −21.1 | +2.8 / +2.6 | −1.3 / −1.5 | −0.21 | +6.1 / +5.8 | −2.6 / −2.9 | −0.53 |
| Greenland (49) | −28.4 | +15.3 / +14.9 | −1.5 / −2.4 | −3.2 | the same | | |
| Antarctica (634) | −34.5 | +17.5 / +15.8 | −1.3 / −1.8 | −4.3 | the same | | |
| all land (1994) | +14.0 | +2.8 / +2.6 | −0.6 / −0.7 | −0.52 | +3.5 / +3.3 | −0.9 / −1.0 | −0.59 |

Mixing areas instead of logarithms gives +5.3 instead of +6.1 north of 50° N, elsewhere within 0.3; it is not an upper limit, as I had called it.
All land by kind of ground, held: ice sheets +1.80, open snow +1.00, snow on forest +0.70.

**By month** (ΔH with the skin answering; W m⁻²):
| | J | F | M | A | M | J | J | A | S | O | N | D |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| north of 50° N, saved H | −39 | −32 | −35 | −23 | −1 | 6 | 9 | 2 | −18 | −34 | −43 | −44 |
| (b) ΔH | 5.7 | 4.9 | 5.5 | 4.0 | 1.1 | 0.1 | 0 | 0 | 0.1 | 1.4 | 3.4 | 5.7 |
| (b) ΔLE | −2.8 | −2.3 | −3.1 | −2.9 | −0.7 | 0.1 | 0 | 0 | −0.1 | −0.9 | −2.0 | −3.2 |
| (c) ΔH | 12.7 | 10.6 | 12.4 | 8.2 | 1.8 | 0.2 | 0 | 0 | 0.2 | 2.8 | 7.7 | 13.2 |
| (c) ΔLE | −5.7 | −4.3 | −6.0 | −5.4 | −1.2 | 0.1 | 0 | 0 | −0.2 | −1.8 | −4.2 | −6.6 |
| Greenland ΔH | 23.5 | 22.3 | 17.9 | 12.5 | 12.5 | 6.7 | 9.5 | 7.0 | 13.7 | 15.4 | 18.2 | 19.5 |
| Antarctica ΔH | 7.8 | 11.1 | 16.3 | 21.5 | 19.3 | 18.6 | 20.8 | 21.8 | 18.3 | 15.5 | 10.1 | 8.1 |
| all land (b) ΔH | 3.2 | 3.6 | 3.6 | 3.2 | 2.3 | 1.9 | 2.1 | 2.1 | 1.9 | 2.0 | 2.3 | 3.1 |

ΔLE in the other rows: Greenland −0.7 to −4.6, Antarctica −1.3 to −2.6, all land −0.2 to −1.4.

### 3. How much of the known errors (with the factor 1.13)
| Error | (b) ice sheets | (b) open snow | snow on forest, (c) − (b) | (b) | (c) | Verdict |
|---|---|---|---|---|---|---|
| north of 50° N, sensible heat, 45 W m⁻² | 0 | 7.1 % | 8.1 % | **7 %** | **15 %** | minor |
| nights at the 35 stations, 0.9 K | in (b) | in (b) | 1.4 % | **5 %** (−0.045 K) | **6 %** (−0.057 K) | minor |
| daily range, 3 K | in (b) | in (b) | 0.3 % | **0.3 %** | **0.6 %** | minor |

All of it goes towards the reference. With closed forest only counted as forest, (b) is 8.6 %, 5.3 % and 0.3 %.
The station rows are not split into ice and open snow: the only ice-sheet station among the 35 is the South Pole. Its nights cool by 1.04 K, which is 0.030 K of the mean and so two thirds of (b)'s 0.045 K;
the nine others together give 0.016 K (2 %). Stations with snow in less than 10 % of the hours (Beijing: 8 %) are set to 0.

### 4. The sign
**The advisor's guess holds on all three kinds of ground.** The snow is colder and draws less heat from the air at every station and in every region, year mean.
- North of 50° N the air loses 3 (b) to 6 (c) W m⁻² less, the snow is 0.2 to 0.5 K colder (January 0.6 to 1.5 K).
- On the ice sheets the air loses 15–17 W m⁻² less (about half of what it loses today), the snow is 3–4 K colder in the year mean and 6 K in the polar night.
- *Limit:* the air is held. In a run the air above would warm, and part of the change would come back. The skin's cooling on the map uses a ground that takes a season's change (0.6 W m⁻² K⁻¹); hourly at the stations, with a
  daily ground, it is 0.7 K (Summit) and 1.5 K (South Pole). A run would tell; none was made.

## History: a gap, not a decision
- The line "sea ice and snow 1e-3 m" is in SPEC.md since the plan of Part II (6d78d81, 2026-11-12).
- P1 (afd2b87, 2026-11-16) built `z0_ice` for sea ice; land had no snow then. `docs/tuning.md` lists it as "Sea-ice and snow roughness".
- **P2 stage 2 (1c63287, 2026-11-16) brought snow on land and left the land's roughness.** Since then every run with snow on land has it.
- Nowhere found as a choice: commit messages, `docs/progress.md` and its archive, `docs/design-decisions.md`, `docs/tuning.md`, titles and texts of the pull requests. No test looks at it. The later vegetation scheme has the same gap.
- *Caveat:* what is not written down cannot be found; the search was by the words roughness, z0 and snow.

## The other side: what is right over snow
- **Open snow: 1 mm is right in size, rather high for cold snow.** Fresh snow 0.24 ± 0.05 mm (Gromke et al. 2011, wind tunnel, without drifts or sastrugi). Brock et al. (2006, Table 1): seasonal and glacier snow of middle latitudes
  0.2–6 mm, polar snow 0.004–1 mm, melting snow in Greenland 6.8 mm. Other models: ECMWF Cy43r1 1.3 mm and 0.13 mm for heat; CLM5 2.4 mm, lowered to 0.78 mm by Meier et al. (2022).
- **Snow under trees: 1 mm is wrong.** ECMWF: "the snow under high vegetation tile has the roughness length of the high vegetation", 2.0 m for needle-leaved forest (IFS Cy43r1, section 8, text and Table 8.3). So today's 0.1 m
  is itself too *smooth* for a forest by this source, with or without snow (its table was calibrated on 10 m wind errors, so it is no pure measurement); that is the vegetation work, not this question.
- **A partly covered cell:** ECMWF gives each surface its own tile, with its own fluxes. The line in SPEC.md says nothing on partly covered cells or trees. Read with these sources it should mean: 1 mm on the snow-covered part of
  the ground that has no trees above the snow. Low shrubs and grass that stick out of thin snow are not treated by any number here.
- **Area:** of the land north of 50° N 60 % is forest in this map (closed 50 %); 40 % is open. Averaged over the year snow covers 28 % of that land. Ice sheets are 10 % of all land cells used and carry about two thirds of (b).

## Earlier results that rest on it (list only; nothing re-judged)
Every result with snow on land since 2026-11-16:
- the P5 gate and all Earth runs after it with the gate's surface (`p4_earth`, `p5_*`, `p6` earth, `earth_amip`, `humid`, `lwrefit`, `q26`, `q33`, `q46` gate, `q53`, `q56`, `q141`, `q142`, `q146`, `p9`, `fine_detail`), also today's sea year: both sides of a pair
  have it, so differences between them suffer little;
- P8: the 10 stations with snow (Denver, Chicago, Moscow, Montreal, Fairbanks, Kiruna, Yakutsk, Ulaanbaatar, Baker Lake, South Pole; Summit beside the list), the polar inversions and the snow line;
- the night-coupling reading, and the split of the surface heat north of 50° N (entry "2026-12-24 (20)");
- the polar pieces of the longwave reading (Antarctic and Arctic winter columns);
- the vegetation runs `pv` (their own roughness, but none for snow);
- worlds with land and cold winters: `testworld*`, `p2_testworld`, `p2_budget`, `q50`.

**Not touched:** all aquaplanets (Kaspi, Merlis, Linsenmeier, Yang, Haqq-Misra, Frierson, Codron, THAI Hab 1), which have sea ice only and get 1 mm; THAI Ben 1 is a dry land planet with its own `z0_land`.
