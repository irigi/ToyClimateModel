# Open snow and ice sheets smooth: plan of an option, switched off (question 275 (b); questions 279–283)

Branch `snow-smooth-option`, 2026-12-24. The owner chose (b) on that day: smooth snow on ice sheets and open ground, as an option, off by default, with an Earth year of its own after the radiation and rain steps; **snow under forest stays as it is.**
**Built on 2026-12-24, off by default. NOT PASSED (C1); results in section 3a, decisions after them in 3b.** Case for it: `docs/plans/snow-roughness.md`. It follows the plan and the sources; it is not meant to mend a known error (at most 7 % of any).

**Accepted by the coordinator on 2026-12-24 (questions 279–283), with five additions, entered and committed before any code:** the bias of the logarithms (section 1), A4 (section 3), the station reading (section 4a), the prediction from the air of the
step before (section 4), and what replaces this option later (section 7). Draft rows for the ladder's sheet: section 4b.

## 1. The form
**Values: 1 mm for wind, 0.1 mm for heat and vapour.** These are the model's present `z0_ice` and `z0h_ratio`, used for sea ice and named "sea-ice and snow roughness" in `docs/tuning.md`. No new number.

| source, opened | z₀ wind / heat [mm] | C_D / C_H neutral at 10 m [10⁻³] |
|---|---|---|
| **SPEC.md §9.4.2, proposed** | **1 / 0.1** | **1.89 / 1.51** |
| ECMWF Cy43r1, Table 8.3, "ice caps and glaciers", used for exposed snow | 1.3 / 0.13 | 2.00 / 1.59 |
| Miller et al. 2017, Summit, fitted to eddy measurements / assumed | 0.38 / 0.1 | 1.54 / 1.37 |
| Gromke et al. 2011, fresh flat snow, wind tunnel | 0.24 ± 0.05 / – | 1.41 / – |
| CLM5 / as lowered by Meier et al. 2022 | 2.4 / 0.78, heat apart | 2.30 / – |
| Brock et al. 2006, Table 1: polar snow; other snow without melting | 0.004–1; 0.2–6 | – |
| today, 100 / 10 mm | 100 / 10 | 7.54 / 5.03 |

1 mm is right in size and lies at the rough end for cold polar snow. It is not lowered here: the plan names it, and the spread (0.24 to 1.3 mm) moves C_H by about ± 10 %, today's value by a factor 3.

**A partly covered cell.** f_s = S/(S + 8.8 kg m⁻²), the cover the albedo and the evaporation already use. Three ways to mix:

| f_s | logarithms of z₀: z₀, C_D / C_H at 60 m | mean of the coefficients |
|---|---|---|
| 0.25 | 31.6 mm, 2.81 / 2.15 | 3.26 / 2.43 |
| 0.5 | 10 mm, 2.11 / 1.67 | 2.62 / 1.98 |
| 0.75 | 3.2 mm, 1.65 / 1.34 | 1.97 / 1.54 |

- *A tile of its own for snow, fluxes added by area:* what ECMWF does. It needs a second skin and soil temperature in every land cell: a new surface scheme, not an option of one line.
- *Mean of the coefficients* over one skin: nearer to ECMWF, but there is then no single z₀ for the 2 m temperature and the 10 m wind.
- ***Logarithms* (proposed, question 280):** what the vegetation scheme already does with trees, grass and bare ground. One z₀ serves the fluxes and the diagnostics. It makes a half-covered cell up to 20 % smoother in its exchange than the mean of the
  coefficients. On the saved year the difference was 0.8 of 6.1 W m⁻² north of 50° N and at most 0.3 elsewhere. No source was opened for it.
  **It is a convention with a known bias, not a neutral choice:** rough patches carry more than their share of the drag, so the true value lies above it (advisor). The mean of the coefficients is printed beside it in the prediction and in the reading of the
  Earth year. If the convention is ever changed, then for trees and grass in the same step.

**Thin snow over rough ground.** Snow smooths the ground only when it buries it. Two rules are possible:
- burial d/(10 z₀ + d), d = depth of the snow, the form behind the 8.8 kg m⁻² (BATS, `docs/tuning.md`) and behind the trees' snow cover in the code. With the default ground of 100 mm it would ask for a metre of snow for half the effect.
  An ice sheet with 300 kg m⁻² would count as half smooth, although its 100 mm is only the default for land and no property of the ice;
- **f_s (proposed):** the same cover as the albedo's. Snow then has one cover in a cell, not two. ECMWF's cover is complete at 0.1 m of snow; f_s is 0.79 there.
- *Limit, to be recorded:* bushes, boulders and stubble that stick out of thin snow are not seen. The effect in autumn and at the snow's edge is therefore an upper value. The prediction prints the burial rule beside it.
- **Snow never makes the ground rougher:** the snow's value is the smaller of 1 mm and the ground's own.

**The rule.** w = share of the land covered by trees; for the part without trees: ln z₀ = f_s ln min(z₀_snow, z₀_ground) + (1 − f_s) ln z₀_ground. The part with trees keeps today's value. The two are joined by logarithms with weights 1 − w and w. z₀ₕ stays a tenth.
Where f_s = 0 or w = 1 the code returns today's number itself, without a round trip through ln and exp.
**Not covered:** bare glacier ice without snow keeps the land's 100 mm (rare in the model: mean cover on the ice sheets 0.96). Melting, furrowed snow is rougher (up to 7 mm, Brock); not modelled. No dependence on wind or age of the snow.

## 2. Where trees are, for every planet
One order, no word about Earth in it (question 281):
1. **Vegetation on:** w = the scheme's own tree cover, step by step. Grass and bare ground get the snow rule, each from its own z₀. The scheme has no trees where snow never leaves, so ice sheets are open by themselves.
2. **Vegetation off, a map given:** `[surface.land] forest = "….npy"`, share of trees 0…1 on the model grid, as `sst` is given today. Together with vegetation: refused, there would be two answers.
3. **Neither:** no trees, all land is open. Right for a planet without plants. For Earth it would be option (c), which the owner did not choose; so the run writes "no tree cover given: all snow on land is smooth" into its log and `meta.json`, and
   **every Earth case that switches the option on must name the map.** A check in the ladder's preparation looks for it. The model itself cannot know that a map is Earth.

**The map for Earth.** Copernicus Global Land Cover 100 m, 2019, classes 111–116 and 121–126, as in the reading (`tools/forest_share.py`; T21 and T42 and the `.npy` form have to be added). Land without data north of 80° N: no trees.
- *Licence:* CC BY 4.0 (Zenodo record 3939050, looked up today). Allowed in a public repository, also changed, with the source named. **Proposed (question 282): not the map in the repository but the recipe,** as for all reference data (`reference/` is
  not tracked): address, checksum, tool, and a line in `SOURCES.md`.
- *Open forest* (trees on 15–70 % of the ground) counts fully as forest, as in the reading. With closed forest only, the effect north of 50° N was 8.6 instead of 7.1 % of the error: no verdict hangs on it.
- *Not used:* the potential vegetation in `reference/derived` (Ramankutty & Foley 1999). It shows forests that have been cleared, and no licence text was found.
- The two ways differ on Earth: the scheme grows the vegetation of its own climate, the map shows today's.

**Key** (question 279): `[boundary_layer] snow_roughness = "land"` (default, today's path) or `"smooth"`. Sea ice, sea and the Louis functions are not touched.

## 3. Pass rule, fixed before any code
**Known when it was written:** all of the reading (the effects on the saved year), the neutral coefficients of section 1, and the cold night below. A1 and A2 are therefore not blind; B and C are.

| | test | pass | why this limit |
|---|---|---|---|
| A1 | neutral C_D and C_H at 10 m, full cover, no trees | C_D between Gromke's and CLM5's (1.41–2.30), C_H within 15 % of both ECMWF and Miller | the span of the sources; 15 % is the largest printed error for heat used for the sea. Known: 1.89; −5 and +10 % |
| A2 | the code against values worked by hand: Louis (1979) with 1 / 0.1 mm at Ri = −1, −0.1, 0, 0.05, 0.1, 0.3, 1 and z = 10, 60 m | relative error ≤ 1e-12 | transcription |
| A3 | stable air against the stable functions of IFS Cy43r1 (section 3.2) at the winter quartiles of Ri | printed, **no verdict** | the Louis function is not changed here; a miss would belong to it |
| A4 | the wind at which the snow comes loose: wind of the steepest change of the skin temperature in the column runs of C1 (winds 1–14 m s⁻¹, steps of 0.5), 100 and 1 mm, beside two published values brought to the lowest level's height | printed, **no verdict** | van de Wiel et al. 2012, eq. 9: U = [(27/4) α g (Q − G)/(θ κ² ρ c_p) · z ln²(z/z₀)]^⅓, α = 5 (from its Table 1), z = 40 m, Q − G = the net loss at the air's temperature; Dome C: 3–7 m s⁻¹ at 10 m (van de Wiel et al. 2017, Fig. 6a). To the level's height by the neutral logarithm, which gives a lower bound in stable air |
| B1 | off = as before | key absent and `"land"`: all tests; a 30-day column over land with snow, sea ice, sea, a mixed cell, and with vegetation; `scripts/regress`: bitwise | the option must not touch anything |
| B2 | on, but no snow; on, all trees; sea and sea ice beside it | bitwise as off **(reworded after the result, section 3b)** | "snow under forest unchanged" is the owner's word |
| B3 | mixing | f_s from 0 to 1, w = 0, 0.3, 1, grounds 100, 20, 4 and 0.5 mm: z₀ never rises with f_s, never above the ground's own; z₀ = 1 mm at f_s = 1, w = 0 (ground ≥ 1 mm) to 1e-12 | the form of section 1 |
| B4 | conservation | the model's own column limits, each scheme and the chain: energy 1e-6 W m⁻², water 1e-9 kg m⁻² s⁻¹; with snowfall, melting, the last snow going, mixed cell, vegetation on; at 0.1, 1 and 10 bar | as for the sea |
| B5 | the two ways to give trees | same w from the map and from the scheme with equal z₀: same number to 1e-12; map and vegetation together refused; map of wrong size or outside 0…1 refused | one model |
| C1 | **cold night**, column, sun off, 10 days, wind 1, 3, 5, 8, 12 m s⁻¹, air 220, 250, 270 K over deep snow, 1 and 100 mm | finite; the skin never more than 0.5 K below the temperature at which its emission equals the longwave down plus the heat from the ground | the physical floor; 0.5 K for the ground's lag |
| C2 | the same: flutter | in the last 5 days the mean of \|T(n+1) − 2 T(n) + T(n−1)\| of the skin is ≤ 0.1 K, **or** not above that of the 100 mm run at any wind | flutter between steps is the known danger of a coefficient held during the step; 0.1 K is **assumed** |
| C3 | the same with half the time step | mean skin of the last 5 days within 0.5 K of the full step | **assumed**; the 100 mm run is printed beside it. If that misses too: **undecided**, to the coordinator |
| C4 | sign | in every run of C1 the 1 mm skin is not warmer than the 100 mm skin by more than 0.1 K, and the heat drawn from the air over the 10 days is not larger | the measured sign of the reading, now with air that answers. A miss is a finding, reported at once: **undecided**, not failed |
| C5 | other planets | C1 at 0.1 and 10 bar, g = 3.7 and 24 m s⁻² | finite, B4 holds |

**Verdict.** *Pass:* all of A1, A2, B1–B5, C1, C2, C3, C5. *Fail:* any of them misses (C3 as described). *Undecided:* only C3 and C4 as described. No value is changed after a failure. A pass means the option does what the sources say,
**not that Earth gets better.**

### The cold night, looked at beforehand
Does the surface run away in very stable air? `tools/snow_cold_night.py`: air held, no heat from the ground, skin minus air in K (heat drawn from the air, W m⁻²):

| air, longwave down | wind | 100 mm (today) | 1 mm | radiation alone |
|---|---|---|---|---|
| 250 K, 170 W m⁻² | 3 m/s | −16.3 (1) | −16.5 (0) | −16.5 |
| | 5 | −14.4 (6) | −15.8 (2) | |
| | 8 | −2.7 (44) | −10.6 (18) | |
| | 12 | −1.2 (50) | −3.4 (41) | |
| 220 K, 85 W m⁻² | 5 | −21.8 (3) | −23.1 (1) | −23.8 |
| | 8 | −3.7 (40) | −17.5 (11) | |
| | 12 | −1.4 (46) | −4.4 (39) | |

- **No runaway without end.** The Louis function has no lower limit: it falls as 1/(1 + 4.7 Ri)². So in light wind the surface does come loose from the air, but it stops at the temperature of radiation alone. **It does so today as well, below about 5 m/s.**
- **What changes is the wind at which it comes loose:** about 2 m/s higher (steepest at 6.5–8.3 m/s with 100 mm, 8–10.8 with 1 mm, five cases). Between them the snow gets 8 to 14 K colder than today (at 8 m/s). In this range the option acts most, more than its mean of 3–4 K says.
- **One steady state at every wind** (0.5–20 m/s, steps of 0.25, five cases): no sudden jump between two states. The change with wind is gentler with 1 mm.
- *Limit:* the air and the ground answer in the model; both soften this. C1–C4 test it.

### Reference data for polar snow (named, not fetched)
- **Greenland:** PROMICE and GC-Net stations, GEUS, doi:10.22008/FK2/IW73UU, CC BY 4.0 (its readme, opened); hold the sensible heat flux, but *computed* with an assumed roughness. Good for temperatures of air and surface and for wind, not as proof of a flux.
- **Summit:** Miller et al. 2017 (opened) and its data set "Surface energy budget at Summit, Greenland", doi:10.18739/A2Z37J (not opened, licence not looked up). Flux from eddy measurements and by formula; the two differ by 8.7 W m⁻² (rms).
- **South Pole:** Town & Walden 2009, doi:10.1029/2009JD011888: paper refused, only a conference abstract opened. It says that the usual formulas give 40–60 % *less* heat than the balance of the surface in stable air. So a colder, looser
  surface need not be the better one. Radiation measurements of the station were not looked up.
- **A warning from Summit.** Measured: about 20 W m⁻² drawn from the air when the sun is below the horizon. The gate year: 24 in the dark hours. The option takes away about half (air held). **There it may lead away from the measurement.** At the
  South Pole the gate gives 53 in the dark; no measured value was opened. The gate's mean 10 m wind in the dark at Summit is 2.1 m/s; whether that is right was not checked, and it matters as much as the roughness.
- *Later on the same day more was found:* see section 4a.
- Ruled (question 283): these stations are a *reading* beside the Earth year, with the comparison fixed before the run, and no part of the pass rule.

## 3a. Results of the tests (2026-12-24). **Verdict by the rule of section 3: NOT PASSED** (C1 misses; B2 misses in one part)
| | result |
|---|---|
| A1 | pass: C_D 1.886e-3 (1.414–2.303); C_H −5.1 % of ECMWF, +10.5 % of Miller |
| A2 | pass: largest relative error 2e-16 |
| A3 | printed: model over IFS at the quartiles of Ri, C_D / C_H: ice sheets 1.02 / 0.98, 1.12 / 1.07, 0.84 / 0.94; open snow 1.00 / 0.97, 1.08 / 1.03, 0.97 / 1.01 |
| A4 | printed: steepest change at 10.8 / 11.3 / 12.3 m s⁻¹ with 100 mm and 0.5 higher with 1 mm (start 220 / 250 / 270 K), 0.3–1.0 K per 0.5 m s⁻¹; van de Wiel 2012 at the same height 5.6 / 6.9 / 7.8 and 8.2 / 9.9 / 11.1; Dome C 3.5–9.6. In this column the air cools with the snow, so the snow never comes loose sharply; the table says little about the threshold |
| B1 | columns pass: absent key, `"land"` and the code before the key give the same bits on all five surfaces over 30 days. `scripts/regress --against bb51e50` (the code before the key), six T21 cases, 1 and 2 threads: every file identical |
| B2 | no snow, all trees (map, scheme), sea alone, ice alone: pass. **Mixed cell: miss.** With snowy land beside them, water and ice get the same roughness as before, but their temperature moves in the first step (water 6e-6 K, ice −0.019 K): the tiles share the lowest layer of air, solved together |
| B3, B5 | pass |
| B4 | pass: at most 6e-9 W m⁻² and 2e-17 kg m⁻² s⁻¹; 0.1, 1, 10 bar; the last snow going, snowfall. The scene for the last snow was mended twice (at first the snow grew instead of going); no limit was touched |
| **C1** | **miss: 8 of 15 runs, up to 0.78 K below the floor (limit 0.5). The 100 mm of today miss too: 9 of 15, up to 1.14 K** |
| C2 | pass: at most 0.0001 K |
| C3 | pass: at most 0.03 K |
| C4 | skin: met everywhere. Heat drawn: larger in 2 of 15 runs (220 and 250 K at 1 m s⁻¹) by 0.010 and 0.039 W m⁻² (*corrected 2026-12-24:* 0.03 was the difference of two rounded numbers; the runs are the same): **undecided** by the rule. There the air is colder than the snow, the heat flows upward, and a smoother surface sends up less |
| C5 | pass: finite and closed in all 60 runs |

**Why C1 misses.** The floor of the rule knows longwave and heat from the ground only. The snow also loses heat by evaporation and, when the air above has become colder than the snow, to the air. With both added the shortfall is 0.001 K or less at the worst step of each run
looked at (six cases, three time steps, 1 and 100 mm). So the snow does not run away; the floor was written incompletely. A second weakness: with shorter steps the first minutes over 270 K snow lie further below (3.4 K with 1 mm, 8.1 K with 100 mm at 12 m s⁻¹ and 60 s), by evaporation.
**The rule is not rewritten here, after the result:** that is for the coordinator and the owner. The two tests stay red on the branch.

**All 15 runs of C1** (information on the cause, asked for by the coordinator, no test). Largest amount by which the skin lies below the floor, K; bold = above the limit of 0.5:

| start K | wind | rule's floor, 1 mm | 100 mm | last 5 days, 1 mm | 100 mm | with evaporation and air, 1 mm | 100 mm |
|---|---|---|---|---|---|---|---|
| 220 | 1 | +0.413 | **+0.565** | +0.413 | +0.565 | 0.0000 | 0.0000 |
| 220 | 3 | +0.469 | +0.453 | +0.469 | +0.453 | 0.0000 | 0.0000 |
| 220 | 5 | +0.270 | +0.251 | +0.270 | +0.251 | 0.0000 | 0.0000 |
| 220 | 8 | −0.395 | −0.714 | −0.395 | −0.714 | 0.0000 | 0.0000 |
| 220 | 12 | −1.476 | −2.409 | −1.476 | −2.409 | 0.0000 | 0.0000 |
| 250 | 1 | **+0.644** | **+0.886** | +0.644 | +0.886 | 0.0000 | 0.0000 |
| 250 | 3 | **+0.537** | **+0.775** | +0.537 | +0.775 | 0.0000 | 0.0000 |
| 250 | 5 | **+0.779** | **+0.908** | +0.779 | +0.908 | 0.0000 | 0.0000 |
| 250 | 8 | +0.451 | +0.396 | +0.451 | +0.396 | 0.0000 | 0.0000 |
| 250 | 12 | −0.245 | −0.670 | −0.245 | −0.670 | 0.0000 | 0.0000 |
| 270 | 1 | **+0.527** | **+0.784** | +0.527 | +0.784 | 0.0000 | 0.0000 |
| 270 | 3 | **+0.549** | **+0.619** | +0.549 | +0.619 | 0.0000 | 0.0000 |
| 270 | 5 | **+0.674** | **+0.838** | +0.674 | +0.838 | 0.0000 | 0.0000 |
| 270 | 8 | **+0.550** | **+1.028** | +0.418 | +0.432 | 0.0000 | 0.0000 |
| 270 | 12 | **+0.711** | **+1.135** | −0.156 | −0.353 | 0.0000 | 0.0000 |

The last two columns are zero **by construction**: with all terms the floor is the model's own balance at the surface. They show that evaporation and air explain the whole shortfall, and that nothing else is lost; they do not show that the exchange is right.

**Ruled 2026-12-24 (coordinator):** neither C1 nor B2 is reworded by the coordinator or this session; that is the owner's alone. The verdict stays "not passed", both tests stay red. *(Decided since: section 3b.)*

**Reviewed** (`/code-review` medium): no fault in the model code; three in the station tool, mended before any measured mean was computed. One more was found by its numbers: without a skin temperature the Summit file holds formula values above 1000 W m⁻²; these hours are left out (heat 12.5 → 17.7 W m⁻²).

## 3b. Decided after the result (question 286, 2026-12-24)
**The owner's decisions, given through the advisor** (`docs/progress.md`, entry "2026-12-24 (52)": the owner let the advisor answer the open questions).
1. **C1 stays MISSED on record, with its cause (section 3a). Its row and its limit in section 3 are unchanged. The verdict stays "not passed".** With that label the option may take its Earth year (step 4 of the ladder).
   In the code the miss is an active test, `c1_stays_missed_as_recorded`: it applies the rule and its 0.5 K as written and asserts the recorded outcome, 8 of 15 runs, worst 0.779 K. *Chosen over an ignored test,* because it runs every time and names the miss; an ignored one is forgotten. That it is green means "missed as recorded", not "passed".
2. **B2 is REWORDED AFTER THE RESULT.**

   | | |
   |---|---|
   | old wording (section 3, kept there) | "on, but no snow; on, all trees; sea and sea ice beside it: bitwise as off" |
   | result by the old wording | **missed** in the mixed cell: water 6e-6 K, ice −0.019 K in the first step, through the shared lowest air |
   | **new wording** | **"same roughness and same exchange coefficient at given air; bitwise where no open snowy land is in the cell"** |

   - *"Given air" includes the friction velocity kept from the step before.* The water's roughness (Charnock) is made from it, and the model keeps one for the whole cell. So from the second step on, smoother snow beside water also changes the water's roughness, by way of the wind stress (see the side effect below).
   - Tests: `water_and_ice_keep_their_exchange_at_given_air`, `bitwise_where_no_open_snowy_land_is` (new in it: the mixed cell with all its land under trees, and with no snow on it).
3. **Forest cells.** "Snow under forest stays as it is" means **under the trees**. The ground without trees inside a forest cell becomes smooth like any open ground (trial on the gate year: +1.9 W m⁻² sensible heat north of 50° N). The owner is told this once more, in case the whole cell was meant.
4. The text for SPEC.md (section 5) stays a draft, with "not passed" in it; it is not entered.

**C4 (coordinator, 2026-12-24):** it stood in the same test as C1 and made it red in two calm runs, although its rule says "undecided, not failed". The test is now pinned to the record: these two runs with 0.010 and 0.039 W m⁻² more heat drawn; any other run or value fails. The skin half of C4 is as strict as before.

**Tests of B2 after the code review (2026-12-24):** the test now reads the drag of water and ice from the boundary-layer scheme itself, run alone from the same air and the same kept friction velocity: equal to 1e-12. The parameters of the two cases differ in the option alone. In the mixed cell with the snow taken off its land before each step, 480 steps are bitwise equal (before, snow fell after 2 steps and the test ended there).

**Known side effect of a shared value (coordinator, 2026-12-24):** the model keeps one friction velocity per cell, and the roughness of water is made from it. So in a cell with snowy land and water the option also changes the water's roughness, from the second step on. Size unknown. To be read in the Earth year (section 4b, row 6).

## 4. Prediction, to be made before the Earth year
From the saved air of **the step the option is set on, so after the radiation step** (never from the gate), with `tools/snow_roughness.py`, which holds the air and lets the skin answer. Written down and committed before the run. From the gate year it would read:

| row of the ladder's sheet | expected | from the gate year |
|---|---|---|
| C1, heat split, land | less heat drawn from the air, a little less vapour | all land +2.6 to +2.8 W m⁻² sensible, −0.6 to −0.7 latent |
| B, temperature over land, winter; 35 stations, nights | colder snow; 2 m nights −0.05 K in the mean of the stations, South Pole −1 K | skin: Greenland −3.2, Antarctica −4.3 K |
| C2, the air's heat budget | less loss of heat at the ground, about +0.8 W m⁻² over the globe (all land × 0.29) | the air above the ice should warm |
| B, longwave at the top | colder ground emits less through dry, clear polar air | sign only |
| B, snow and ice cover | snow stays a little longer: weaker melting by warm air | sign only |
| C5, jets and pressure at high latitudes | drag over ice a third of today's: stronger wind at the ground | sign only |
| C3 rain, C4 sea air, C6 heat into the sea, C7 storms | no prediction; a change beyond the range there is a surprise and is named so | – |

**Added rows, ice sheets apart:** sensible heat, skin and 2 m temperature, 10 m wind over Greenland, Antarctica and open land north of 50° N, by month. The sheet has none for them. They are to be entered in `earth-ladder.md` before the step starts, by the coordinator.
**How it is read:** r = real change / prediction, for the sensible heat over Antarctica, Greenland and open land north of 50° N, with the classes of section 4 of the ladder. **Expected: r below 1,** because the air above cools less, warms, and gives part of the heat back; a guess, no limit.
Two land years do not bring the deep snow into balance; that is recorded.

**Trial on the gate year, not the prediction** (2026-12-24; the tool with the map a run would read): it works, and (b) gives the numbers of the reading. Skin answering, W m⁻² sensible / latent, K:

| | logarithms (the option) | mean of the coefficients | burial by depth |
|---|---|---|---|
| Greenland | +14.9 / −2.4, −3.18 | +14.7 / −2.4, −3.15 | +12.0 / −2.0, −2.58 |
| Antarctica | +15.8 / −1.8, −4.26 | +15.5 / −1.8, −4.16 | +10.2 / −1.7, −2.47 |
| open land north of 50° N | +4.6 / −2.4, −0.43 | +3.8 / −2.1, −0.35 | +1.0 / −0.6, −0.08 |
| forest cells north of 50° N | +1.9 / −1.1, −0.13 | +1.1 / −0.7, −0.07 | +0.3 / −0.2, −0.02 |
| all land | +2.6 / −0.7, −0.52 | +2.3 / −0.6, −0.49 | +1.3 / −0.3, −0.28 |

- **Forest cells do change:** they hold 23 % of ground without trees in the mean, and that part gets smooth. The draft row of section 4b said 0; corrected.
- The way of mixing hardly matters on the ice sheets, and by a fifth on open land. Burial by depth takes away a third in Antarctica and three quarters on open land, mostly because it takes 100 mm for the ice's own roughness.
- *Limits as in the reading:* 74 snapshots, air held; the first closure is met for Greenland only, the second (snow only) for all six regions.

**Tree maps made** (not committed; `out/snow-smooth/maps/t21` and `t42`): the T42 counts equal those of the reading. sha256: T21 f6b95640…, T42 7f39cc49….

## 4a. Station reading, Summit and South Pole, dark hours (fixed on 2026-12-24, before any of the measured means was computed)
**Dark** = sun at or below the horizon: zenith ≥ 90° in the measurements, sunlight at the top = 0 in the model. Measured years 2011, 2012, 2013. Hourly or half-hourly values → month means (a month of a year counts with at least 40 % of its dark hours) →
one mean with the model's number of dark hours in each month as weight. "Range" = smallest to largest of the three single years.

| quantity | Summit | South Pole | model |
|---|---|---|---|
| heat drawn from the air | "Surface energy budget at Summit" (Shupe & Miller, doi:10.18739/A2Z37J, **CC BY 4.0, looked up**): eddy measurement, gaps filled by formula, as its authors do; each also alone | **no direct measurement open.** Estimate: net longwave loss of the snow; heat from the ground and vapour left out ("a few W m⁻²", Town & Walden, abstract) | −`shf` |
| skin temperature | the same file, from the longwave (emissivity 0.985) | from up- and downward longwave, NOAA GML baseline radiation, the same emissivity | `ts` |
| 2 m temperature, 10 m wind | the same file (NOAA GML tower) | NOAA GML hourly meteorology | `tas`, `sfcwind` |
| longwave down | the same file | NOAA GML baseline radiation | `rlds` |

NOAA GML's data are free to use; it asks to be told and offered a part before a *publication*. Used here inside the project only; no data are committed.
**Gaps** (added after the review of the tool, before any measured mean was computed): a month missing in one year takes the mean of that month in the other years; a month no year has is left out, in the model too. No measurement: no verdict.
**Height:** the model's ground is at 2585 m at Summit (3210 m in nature) and 2758 m at the Pole (2835 m). So temperatures are read as skin − 2 m; their own values are printed only.

**First, the wind check of the gate year.** The model's mean 10 m wind in the dark is "too low" ("too high") if it is more than 25 % below (above) the range of the three years. If so, the heat at that station gives **no verdict on the roughness**: the wind's error is as large as what is read.

**Reading of the Earth year,** for each quantity: distance to the measured mean before and after. "Toward", "away", or "not to be told apart" if the change is smaller than the measured range or if both lie inside it. **A move away is reported as such.** It says something about the exchange in very stable
air and is no verdict against the measured roughness of snow. 100 mm may have done, by accident, the work of mixing the model does not have.

**Today's step (gate year) against the measurements, dark hours:**

| | Summit measured (range) | gate | South Pole measured (range) | gate |
|---|---|---|---|---|
| heat drawn from the air, W m⁻² | 17.7 (16.5–19.2) | 23.9 | 17.8 (16.8–18.8), estimate | 53.3 |
| 10 m wind, m s⁻¹ | 6.4 (6.1–6.8) | **2.1** | 6.2 (5.9–6.8) | 4.8 |
| skin, K | 231.8 (230.5–232.8) | 233.4 | 213.5 (212.1–215.8) | 222.8 |
| skin − 2 m, K | −4.1 (−4.3 to −3.9) | −1.2 | −1.4 (−1.5 to −1.3) | −1.4 |
| longwave down, W m⁻² | 144.9 (140.6–149.3) | 137.3 | 100.7 (97.1–106.6) | 83.0 |

- **Summit: wind "too low", a third of the measured. The heat there gives no verdict on the roughness.** Eddy measurements alone never reach 40 % of a month's dark hours in enough months; the measured heat is mostly the formula's. South Pole: wind within the limits.
- At the Pole the model draws three times the estimated heat, so there the option should lead *toward* the measurement. In January–July 2011 the Summit file has no heat; those months come from the other two years.

## 4b. Draft rows for the ladder's sheet (for the coordinator to enter)
> **D. Ice sheets and snow (every step from the radiation step on; year mean and the dark half-year, W m⁻², K, m s⁻¹):**
> 1. Sensible heat, latent heat, net longwave at the ground, over: Greenland's ice (cells ≥ 0.99 land, at least half ice in the Copernicus map), Antarctica (land south of 60° S), open land north of 50° N (forest < 0.2), forest north of 50° N (forest ≥ 0.5).
> 2. Skin and 2 m temperature and their difference, the same four areas; share of the snow hours with the lowest level more than 5 K warmer than the skin.
> 3. 10 m wind and stress over Greenland and Antarctica.
> 4. Snow on the ground in kg m⁻² and cover, north of 50° N, by month; date of the snow's end.
> 5. Summit and South Pole, dark hours: section 4a of `snow-smooth-option.md`.
> 6. Coastal water (cells with land and water) north of 50° N and round Antarctica: stress on the water alone (`tauu_sea`, `tauv_sea`; water and sea ice together), and 10 m stress, sensible and latent heat of the whole cell. Side effect of the one friction velocity per cell (section 3b); no prediction. **The case of the year and the year it is compared with must name `tauu_sea` and `tauv_sea` in their output; they are not written by default.** The heat of the water alone is not an output: the cell's heat mixes it with the direct change over the snowy land, so it cannot show the side effect by itself.
> At step 4 only: r = change / prediction for the sensible heat of the first three areas; the prediction with the mean of the coefficients and with burial by depth beside it. For cells with forest: small, from their ground without trees (trial on the gate year: +1.9 W m⁻²), not 0.

## 5. Draft for SPEC.md §9.4.2 (not entered; goes to the owner with the result of the tests)
The line "Roughness: ocean Charnock, …" stays. After the option for open water, a new item:

> - **Option, off by default:** smooth snow on land without trees (`[boundary_layer] snow_roughness = "smooth"`;
>   default `"land"`: snow-covered land keeps the roughness of the land). On the part of the land without
>   trees ln z_0m = f_s ln min(1e-3 m, z_0,ground) + (1 − f_s) ln z_0,ground, with f_s = S/(S + S_c), the snow
>   cover of the albedo; the part with trees keeps its roughness, the open ground of a forest cell does not; both joined by
>   logarithms, weighted by area. z_0h = z_0m / 10. Trees: the tree cover of the vegetation scheme, else the map
>   `[surface.land] forest`, else none. Earth cases without the vegetation scheme must name the map. Limits:
>   plants and stones that stick out of thin snow, bare glacier ice and the rougher melting snow are not
>   treated. The logarithms give somewhat too little exchange over patchy ground. Nearly the whole effect sits
>   in a narrow range of wind (about 5 to 12 m s⁻¹ at the lowest level), in which the snow comes loose from
>   the air at a stronger wind than before. **Status: not passed** (`docs/plans/snow-smooth-option.md`: the cold-night test C1 is missed, 0.78 K
>   against 0.5; the test's floor leaves out evaporation and colder air). *(Owner, 2026-12-24: added as an option; the default changes only by the owner's decision.)*
> - Known departure: by default snow on land has the roughness of the land, not the 1e-3 m of the line above;
>   under trees it is meant to (IFS Cy43r1, section 8: snow under high vegetation has the vegetation's roughness).

## 6. Sources
Opened: Brock et al. 2006 (J. Glaciol.); Gromke et al. 2011 (Boundary-Layer Meteorol.); IFS Documentation Cy43r1 Part IV, sections 3 and 8; CLM5 technical note; Meier et al. 2022 (GMD); Miller et al. 2017 (The Cryosphere 11, 497);
Town & Walden, EGU2009-11966 (abstract); PROMICE readme; Zenodo record 3939050; van de Wiel et al. 2012 (J. Atmos. Sci. 69, 3116) and 2017 (74, 1057); Summit data set (metadata); NOAA GML readmes. **Not opened:** Vignon et al. 2017, doi:10.1002/qj.2998
(abstract only: two regimes at Dome C, abrupt, set by a threshold of the 10 m wind, in agreement with the theory of van de Wiel); Taylor 1987 and Mason 1988 (named by the advisor); Town & Walden 2009 (refused); Andreas 1987 on heat over snow; anything on mixing roughness by logarithms.

## 7. Not the final form
Once the vegetation work gives every cell a roughness of its own (question 265), burial by depth should replace both the forest map and f_s here: snow smooths what it covers. Today that rule fails only because 100 mm is a default and no property of the ground.

## In plain words
Snow on open ground and on the ice sheets would become as smooth as the plan says; snow under trees stays as it is, clearings between them become smooth. The model learns where trees are from its own plants, or from a map, and on a planet without either there are no trees. The wind then rubs less on the ice, and the ice takes less heat from the air.
On calm nights the snow comes loose from the air above, as it does today, but already in somewhat stronger wind. It cannot cool without end. One measurement on Greenland warns that the change may go too far there. It stays switched off until the owner decides.
