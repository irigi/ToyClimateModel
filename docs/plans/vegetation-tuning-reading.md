# Vegetation, land evaporation and the tuning: a reading (question 290)

Branch `vegetation-tuning-reading`, 2026-12-24. Reading only: code, records, saved output, papers. Nothing built, no model run, no default changed.
Vegetation steps 8–10 stay paused. **No recommendation; the choice is the owner's.** Guesses are marked.

## 0. Short answers
1. **The plan has no resistance of plants to evaporation, and none is built.** Plants change only how much water the ground can hold and how it is shared.
2. **Switching the vegetation on makes the land evaporate more, not less:** latent heat over land 62 → 73 W m⁻², reference 39. It moves away from the observations.
3. **The smallest published form is one number in series with the air's resistance** (Milly & Shmakin 2002), on the same bucket we have. It needs no plant types, light or air dryness.
   What it does to the *year's* evaporation in our model is **not known**.
4. **A held map runs today only by a trick** (section 3). A proper switch is small.

## 1. What the vegetation does today
SPEC.md §9.4.10, `docs/pv-vegetation-design.md` section 6, `surface/vegetation/cover.rs` and `mod.rs`. Each is a mean over the shares of trees, grass and bare ground:

| property | trees | grass | bare |
|---|---|---|---|
| albedo without snow, visible / near-infrared | 0.05 / 0.23 | 0.10 / 0.30 | the cell's (0.15 / 0.30) |
| snow cover | canopy rule (z₀ of the trees) | ground rule | ground rule |
| roughness for wind (logarithmic mean) | 1.0 m | 0.02 m | 0.004 m |
| water the ground can hold | 250 kg m⁻² | 150 | 100 |

- **Evaporation:** each type draws on the water within its own depth: βᵢ = clamp((W − (W_max − Cᵢ))/(0.75 Cᵢ), 0, 1). Once a type's store is three quarters full its β is 1: it evaporates like open water.
- **Resistance of leaves or canopy, water caught on leaves, light, dryness of the air, dormant plants in winter: not in the plan, not in the code.** SPEC.md's list "not modelled" names carbon, CO₂, fire and plant types; it does not name this gap.
- With the vegetation off all land is alike: 0.15 / 0.30, 0.1 m, 150 kg m⁻², Manabe's β.

**How large is the effect?** `tools/vegetation_evaporation.py`, saved climatologies; 1309 pure land cells without Antarctica, W m⁻², year.

| | latent heat | rain (as heat) | latent / rain | soil water, kg m⁻² | sunlight absorbed (top) |
|---|---|---|---|---|---|
| vegetation off (gate, years 2–6) | 61.9 | 88.7 | 0.70 | 69 | 224.5 |
| on, year 5 (one jump) | **73.0** | 100.0 | 0.73 | 106 | 236.3 |
| on, years 11–14 (jumps 4 and 5) | **73.3** | 101.1 | 0.72 | 108 | 234.5 |
| X-BASE, GPCP | 38.7 | 61.9 | 0.63 | – | – |

- By place, off → on (years 11–14), reference: cells that become forest 74 → 90 (46); north of 50° N 54 → 71 (22); Europe 80 → 99 (37); Amazon 99 → 112 (95); grass 35 → 34 (23).
- **The evaporative fraction with vegetation is not on record:** the PV runs did not save sensible heat. The record has 0.74–0.76 for the gate and 0.44–0.45 for X-BASE/CERES.
  *Guess:* it stays near 0.75 or rises a little, since both latent heat and absorbed sunlight rose by about 11 W m⁻².
- Known causes that act in this direction: darker land, larger stores, rougher forest. Their shares were **not separated**.
- The whole-land numbers in the entry of 2026-12-20 (62.8 → 71.4) use another mask (all land, year 5) and agree.

## 2. Published general forms
All evaporation forms below are E = ρ (q_s − q)/(r_a + r_s) times a factor for soil water; r_a = 1/(C_H |V|) is the resistance of the air.

| form | equation | constants and what they were fitted to | needs beyond our model |
|---|---|---|---|
| **LaD**, Milly & Shmakin (2002a), eq. 25, doi:10.1175/1525-7541(2002)003<0283:GMOLWA>2.0.CO;2 | E = r_a/(r_a + r_s) · E₀ · min(1, W/(0.75 W_max)): **Manabe's bucket with one more factor** | r_s by plant type, 100–500 s/m (grass 130, desert 0; Table 1), then **all × 0.4 to match the runoff of river basins**. One value for all plants, fitted: **67 s/m** (2002b, GFDL reprint) | r_s; the share of plant cover |
| **SLIM**, described in Laguë et al. (2021), doi:10.1175/JCLI-D-20-0883.1 | one resistance from the bucket's filling plus one that is prescribed | 30, 100, 200 s/m tried; chosen as "loosely comparable" to forest and grass, not fitted. The equation itself is in the paper of 2019 (doi:10.1175/JCLI-D-18-0812.1), **not opened** | r_s |
| **FAO-56**, Allen et al. (1998), eq. 5 | r_s = r_l / (0.5 LAI) | r_l = 100 s/m, 12 cm grass: **70 s/m**, well watered, daily means | leaf area |
| **SEDGES**, Paiewonsky & Elison Timm (2018), eqs. 7–13, B1–B8, doi:10.5194/gmd-11-861-2018 | wetness = f/(1 + r_c g_a) + (1 − f)/(1 + r_ss g_a), f the leaf cover | r_c follows from light and photosynthesis; bare soil 10 s/m / (W/W_max)² (van de Griend & Owe; JULES) | leaf cover, biomass, CO₂, light: a carbon model |
| **IFS**, Cy49r1 part IV, eqs. 8.9–8.14, Table 8.1 (after Jarvis 1976) | r_c = r_min/LAI · f₁(light) f₂(soil water) f₃(air dryness) | r_min 45–395 s/m for 20 Earth types; f₁: 0.81, 0.004 m² W⁻¹, 0.05; from field experiments | leaf area, light, dryness, soil layers, types |

- **Measured range:** Kelliher et al. (1995), **abstract only, seen through an index:** largest conductance of whole surfaces, plants and soil, 20 mm/s for natural vegetation and 33 for crops (50 and 30 s/m), not systematically tied to leaf area.
- **Published descriptions of the other models:** PlaSim (manual, version 16): wetness = W/(0.25 W_max), at most 1, no resistance (eq. 3.117); its vegetation module multiplies it by a conductance factor whose default is 1.0 (eq. 6.24), so none in practice.
  SEDGES was written to add one. The ExoPlaSim paper (arXiv:2107.07685) and the Isca paper (doi:10.5194/gmd-11-843-2018): no plant resistance found in the text by word search.

**Which is the smallest?** LaD's, with r_s scaled by the cover: weight f + g of the evaporation gets r_a/(r_a + r_s), the bare part keeps today's form. One constant (two if trees and grass differ).
The model has everything it needs: r_a is known in each step, the cover is there. With the vegetation off, the cover would have to come from an input map (as question 252 found for bare soil).
*The weighting by cover is our combination, not LaD's:* LaD takes each cell as fully covered and sets desert to 0. SEDGES weights by cover in the same way.

**What size to expect?** By hand, net radiation and air held, a wet surface, 5 m/s at 63 m, neutral air: E/E₀ = (1 + ε)/(1 + ε + r_s/r_a), ε = (L/c_p) dq_s/dT.

| surface (r_a) | r_s 67 s/m, 10 / 20 / 25 °C | r_s 100 s/m |
|---|---|---|
| land today, z₀ 0.1 m (70 s/m) | 0.71 / 0.78 / 0.81 | 0.62 / 0.70 / 0.74 |
| trees, 1.0 m (33 s/m) | 0.53 / 0.62 / 0.67 | 0.43 / 0.52 / 0.57 |
| grass, 0.02 m (104 s/m) | 0.78 / 0.84 / 0.86 | 0.70 / 0.77 / 0.81 |

- **Warning from our own record (question 254b):** a change worth 13 W m⁻² at a given wetness was worth 1 over the year, because the soil re-wets and our land loses water by runoff only when the bucket overflows. A resistance also re-wets the soil.
  It can lower the year's sum only where more water then runs off: on wet land, not on dry. **How much is left is not known**; it would need the offline bucket of that question (no 3-D run) or a column.
- LaD's own test shows a strong effect on wet land: without r_s very little water runs off (2002a, section 3). It also shows a **compensation: no resistance and a smooth surface (0.01 m) give nearly the same runoff as resistance and a rough surface.** Our land has no resistance and 0.1 m; the vegetation makes forests 1 m rough.
- The resistance acts on evaporation in the growing season. The excess of our land is largest in spring (Europe in April 130 against 38), when real plants are partly dormant. A constant r_s has no dormancy.

**On a planet without Earth's plants:** cover 0 gives exactly today's bare ground, so nothing changes. Where the model grows vegetation on another planet, r_s would be Earth's leaves, as albedo and depth already are.
67 s/m was fitted at 1 bar, with today's CO₂ and starlight like the Sun's; leaves close their pores when CO₂ is high, and none of the small forms knows that (SEDGES does). The factor r_a/(r_a + r_s) itself is general: r_a falls with wind and roughness in our code.
What r_s does at another air pressure was not looked up.

## 3. Vegetation held fixed
**Can the code do it today?** From the code, not tried:
- `init = "map:<file>"` works in the 3-D model: an array [2, latitude, longitude] of tree and vegetated share on the run's grid (`primitive/vegetation.rs`, `read_map`). The single column refuses it.
- **There is no "hold" option.** After `years` orbits (default 2) the first jump moves every cell to the model's own equilibrium; `max_iterations` must be at least 1.
- **Trick:** `years` larger than the length of the run. The first climatology is then never complete and nothing moves. With `init_at_restart = true` it can start from a run without vegetation. It leaves a misleading setting in the case file.
- **A clean switch** (a third `coupling`, "fixed") would skip the climatology and the jumps. *Estimate:* some 30 lines, a restart test, a check that the shares stay bitwise the same.
- **The map file does not exist.** `tools/forest_share.py` makes tree cover only; the vegetated share must be added.

**Cost per T42 year:** with vegetation 2.0 to 2.5 h on 4 threads (8.15 h, 8.19 h and 9.90 h for 4 years each). *Guess:* a held map costs the same as no vegetation, to a few percent; no pair of runs on a quiet machine is on record.

**Which open map?**

| map | licence | gives | does not give |
|---|---|---|---|
| Copernicus Global Land Cover 100 m, 2019, Buchhorn et al. (2020), doi:10.5281/zenodo.3939050 | CC BY 4.0 | classes at 100 m, **today's Earth with fields and towns**, the Earth the satellites and stations see | shares directly: classes must be turned into tree and grass shares by a table; fields count as grass (choice) |
| Ramankutty & Foley (1999), doi:10.1029/1999GB900046 | "may freely download"; no licence text | **potential** vegetation, 15 classes, 0.5°, already on disk | any cover share (the paper has none); fields and cleared forest |

An observed map is Earth data, as the sea surface and the heights are. The coordinator's withdrawn ruling of 2026-12-20 (an observed ice map "no invented planet has") shows where the line was drawn: a map as *input of the Earth case* is one thing, a map that the model needs is another.
Any planet can be given a map in the same format, so the option itself would be general.

**What would differ between tuning with a held map and with none?** The knobs are the seven cloud constants; the targets are the clouds of CERES, cloud water, winter low cloud, sea humidity, Hadley cells and rain (`docs/tuning.md`, question 56). On record, vegetation on (the model's own map, year 5) minus off, global W m⁻²:

| | change | tuned on it? |
|---|---|---|
| clear-sky sunlight | +5.3 (land +4.5) | no: "not a target" |
| cloud effect on sunlight | **−2.0** (observed −45.3) | **yes** (E1, E2) |
| cloud effect on longwave | +0.1 | yes |
| net balance at the top | +2.6 (2.7 → 5.3; CERES 1.0) | not in the score; preferred range ±3 around CERES (N1) would be **left** |
| rain, land mean | +0.29 mm/day | in the score by its pattern (E8); the filter on the global mean allows 2.4–3.4 mm/day, the PV runs had **3.42–3.44** |
| land cloud cover | +0.4 of 100 | yes, per band |

- So by the record the **rain filter and the preference for the net balance** are the first things to move, then the sunlight effect of clouds over land. The last is probably mostly masking (the same cloud over darker ground), not other clouds.
- *These are numbers for the model's own map:* 69–71 % forest against 44 % in Ramankutty & Foley. **For an observed map the changes would be smaller, by an unknown amount.**
- **A known fault comes with any map:** snow-covered forest is too dark by about 0.25 in visible light (0.13 against 0.36–0.39); without vegetation it is too bright by about 0.4 (question 181). One third of the darkening is snow masking. A tuning on top of it would carry it.
- The other repairs (sea, heat radiation) shift these targets too; the numbers above are for the frozen Earth before them.

## 4. The four ways side by side (facts only)

| | costs | risks | done twice |
|---|---|---|---|
| **A. Tune without vegetation** | nothing to build | land is one kind everywhere, 0.1 m, snow forests too bright by 0.4. When vegetation comes: net balance +2.6, cloud effect −2.0 W m⁻² by the record, on an Earth tuned without it | the tuning, if the vegetation is to be part of the scored Earth; or that shift stays |
| **B. Tune with a held map** | the switch, the map and its table (small); a baseline year or two, 2–2.5 h each | evaporation moves away from the observations (62 → up to 73 against 39), rain rises; snow forests too dark by 0.25; the clouds may be tuned to hide it. The map's table is a choice | when plants respond, the model's own map differs (71 % against 44 % forest), so the balance shifts again |
| **C. Tune with responding vegetation** | per candidate at least a jump or two, 4–5 h each at T42; six jumps took 31 h | the map does not settle: 5–6 % of the land changes class per jump, land mean change 0.049 → 0.056. The target moves while the knobs do. Too much rain grows too much forest, which adds rain (land rain 88.7 → 101) | the jumps after each change of the knobs |
| **D. Plants' resistance first, then A, B or C** | a plan with a pass rule, a new key, column tests, an Earth year of its own as in the ladder | effect over the year unknown (question 254b's warning); one constant fitted to Earth's rivers with another model; published runs with 100 → 200 s/m lose low cloud over the northern middle latitudes and absorb more sunlight there (Laguë et al. 2021), so the clouds' targets move | nothing of the tuning if it comes first; if it comes **after** a tuning, the tuning. Alone it needs a cover map (then B's map is needed anyway) |

- In every way, a tuning makes these be done again (question 146): the coupled chain, the showcase year, the station tables, the vegetation jumps.
- Steps 8–10 of the vegetation (the scorecard with vegetation, forest and desert starts, other worlds) come after the tuning in every way, because they score or show the tuned Earth. They stay paused.

## 5. Known and not known
**Known:** no plant resistance in plan or code; vegetation on raises the land's evaporation by 11 W m⁻², away from the reference; a one-constant form exists on the same bucket; a held map is close to possible; the shift of the balance with the model's own map.
**Not known:** the evaporative fraction with vegetation; the year's effect of a resistance in our model; all numbers for an observed map; whether LaD's 67 s/m fits a model that, unlike LaD, evaporates from bare ground beside the plants; the shares of albedo, store and roughness in the +11.
**Not opened:** Laguë et al. (2019), Kelliher et al. (1995, full text), Jarvis (1976). Milly & Shmakin's two papers, SEDGES, FAO-56 ch. 4, the IFS and PlaSim documents and Laguë et al. (2021) were opened.
