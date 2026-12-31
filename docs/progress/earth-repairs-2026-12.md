# Progress archive: Repairs and measurements on the Earth: rain evaporation, sea, land, snow, clouds, time step

Moved unchanged from `docs/progress.md` on 2026-12-31 (its lines in commit a141e8d: 9593–9770, 10274–10328, 10329–10392, 10393–10470, 10471–10503, 10588–10666, 10786–10896, 10897–11014, 11438–11549, 12102–12117, 12145–12219, 12220–12233, 12234–12306, 12307–12339, 12340–12369, 12370–12408, 12409–12435, 12436–12479, 12495–12515, 12516–12527, 12528–12542, 12543–12552, 12553–12594, 12611–12696, 12797–13132, 14865–14879, 14880–14891, 14892–14899, 14900–14915, 15989–15998, 15999–16008, 16009–16017); newest at the bottom.
Links count from the folder `docs/`, as in the file the text comes from.

## 2026-12-22 — Why the model Earth rains too much over dry land: a measurement on the saved gate year (branch `earth-dry-rain`, worktree `tcm-wt-maps`; analysis only)

Coordinator's task: in which part of the water cycle does the excess rain over dry land arise, by region and by month?
Saved output only (`out/q56/gate_view`, read only). No model run, no build, no fix, no tuning, no default, criterion or
SPEC.md change. Tool: `tools/dry_rain.py`.

### The plan (committed before any model rain was looked at in these regions)
- **Saved:** monthly maps, sampled every 6 h, of rain (convective, large-scale), evaporation, column water, runoff, bucket
  water, near-surface humidity, lowest-level RH, CAPE, convection counts, the water tendencies of the layer σ ≥ 0.87 after
  each scheme, winds at 10 m, 850 and 250 hPa; hourly maps of rain (total, convective), 2 m humidity, winds; 5-daily
  snapshots of q, RH, T, ω, v on 26 levels; hourly series at 44 stations. **Not saved:** water-vapour transport, u on
  levels, column water by the hour on the map.
- **Regions, from GPCP's annual mean and the land mask (land fraction ≥ 0.5), fixed first:** driest (< 250 mm/yr), dry (250–500),
  rest (≥ 500); the first two also for |lat| < 60° only (the polar land is "driest" by rain but is not a desert question).
  Boxes: Sahara 18–30°N 10°W–30°E and Arabia 18–28°N 42–55°E (both as in SPEC.md §9.5), central Asia 36–48°N 52–80°E,
  Australia 20–30°S 120–140°E (SPEC.md), south-western US 30–40°N 120–105°W, southern Africa 18–30°S 14–28°E.
- **Terms, per region and month:** rain against GPCP; evaporation E; change of column water dW/dt; moisture convergence as the
  remainder C = P − E + dW/dt; change of bucket water and snow; runoff; column water, 2 m humidity and lowest-level RH;
  convective share; rain by local hour; wet days and rain per wet day, against GPCP daily on the same grid.
- **Comparison data:** GPCP v2.3 monthly (observation; Adler et al. 2018) and GPCP daily v1.3 (2015–2016); ERA5 (a reanalysis, not an
  observation, its rain and evaporation are a model's): WeatherBench 2 climatology 1990–2019 and 6-hourly 2015–2016.
- **Decision rules, fixed now:**
  1. *Air too moist, or rain too eager?* P = W × (P/W). If the model's column water W is within 10 % of ERA5's while the rain
     is above 1.5×, the excess is in the conversion of vapour to rain (P/W), not in the vapour supply standing over the region.
     Tested again at equal column water: mean rain per bin of column water, model and ERA5.
  2. *Recycled or imported?* Of the annual and monthly rain excess, the part matched by ΔE and by ΔC; and the recycling ratio
     r = E L/(E L + 2 F) (Brubaker et al. 1993 form) with F the vapour flow into the box, if the flow can be rebuilt from the
     snapshots to within 20 % of its check (the hourly 850 hPa wind). If not, r is not given.
  3. *Which scheme?* The convective and the large-scale parts of the rain, each compared with the excess.
  4. A cause is named only if the numbers exclude the others; otherwise they are ranked with the deciding measurement.
- **Validation first:** the 36 station ratios of `out/final/gate/gpcp_check.txt` (median 1.47, Riyadh 5.3, Tamanrasset 4.7), global
  rain 3.41 mm/day, and the closed land water balance. A miss stops the work.

### Two departures from the plan
- u could not be rebuilt well enough: the same rebuild applied to v (which is saved) misses the true vapour flow by 44 % rms over land,
  above the 20 % limit. So the recycling ratio is given **only as an upper bound**, from the north and south walls, where the wind is saved.
- After the first result, a second test was added to rule 1: rain at equal column **relative humidity** (850–300 hPa), and the state on days
  without rain. It changes the reading of rule 1; both are shown. ERA5's saved moisture divergence is empty in the public copy, so its C is P − E.

### Validated (measured)
- 36 station cells: median model/GPCP **1.47**, Riyadh 5.30, Tamanrasset 4.69, all as recorded. Global rain **3.41 mm/day** (hourly maps 3.410,
  6-hourly maps 3.408, the run's own accumulated total 3.411).
- Land water balance, inland cells (land fraction ≥ 0.99), P (hourly) − E − runoff − change of bucket and snow: residual **+1.9 mm/yr of 374** in the
  driest class below 60°, +1.8 of 234 in the Sahara, +2.5 of 746 in the dry class, +17 of 1033 (1.7 %) over all land; largest in a box +36 of
  623 (southern Africa), −23 of 496 (SW US). The rest is the 6-hourly sampling of evaporation and runoff.

### Observations and their error
- GPCP **v2.3** monthly, means of 1991–2020 (Adler et al. 2018, Atmosphere 9, 138). Its bias error is estimated in Adler, Gu & Huffman (2012,
  J. Appl. Meteor. Climatol. 51, 84–99, `out/papers/adler2012.pdf`): **7.5 % for all land** (Table 2), 4–5 % for tropical land, above 30 % in winter
  north of 50°N. **No number is given for dry land**: the relative-error map (Fig. 2e) is blank over the Sahara and Arabia. The model's excess (×3.2, ×4.2)
  is far outside any of these.
- GPCP daily v1.3, 2015–2016, gives 52 mm/yr in the Sahara (monthly product 55). ERA5 has only 21 there: it is **drier than GPCP by 2.6×** in the
  Sahara and 1.5× in Arabia, so ERA5's rain there is no better than a lower bound. In the classes it is close (99 against 116; 394 against 380).

### Measured: where the water goes (gate year, mm per year)

| region (cells) | GPCP | model | ratio | convective share | column water, model/ERA5 | (P/W) ratio | ls rain formed in the lowest layer, σ > 0.90 |
|---|---|---|---|---|---|---|---|
| driest, all (877) | 114 | 295 | 2.59 | 10 % | 1.19 | 2.19 | 4.1 % |
| **driest, below 60° (238)** | 116 | 367 | **3.16** | 9 % | 1.19 | 2.65 | 1.1 % |
| dry, all (650) | 371 | 687 | 1.85 | 19 % | 1.08 | 1.71 | 5.0 % |
| **dry, below 60° (304)** | 380 | 728 | **1.92** | 18 % | 1.07 | 1.79 | 2.9 % |
| rest (1095) | 1182 | 1600 | 1.35 | 30 % | 0.98 | 1.38 | 4.6 % |
| globe | 983 | 1245 | 1.27 | 15 % | 0.99 | 1.28 | 2.5 % |
| Sahara (70) | 55 | 227 | 4.16 | 2 % | 1.20 | 3.47 | 0.2 % |
| Arabia (18) | 93 | 487 | 5.25 | 14 % | 1.35 | 3.88 | 1.6 % |
| central Asia (37) | 291 | 616 | 2.12 | 13 % | 0.95 | 2.23 | 1.5 % |
| Australia (28) | 314 | 433 | 1.38 | 10 % | 1.02 | 1.35 | 1.7 % |
| SW US (14) | 307 | 447 | 1.46 | 8 % | 1.01 | 1.44 | 2.0 % |
| southern Africa (22) | 395 | 581 | 1.47 | 18 % | 1.10 | 1.33 | 2.2 % |

- **1. Evaporation returns the rain; it does not supply it.** Inland cells, P / E / runoff: driest below 60° 374 / 353 / 15, Sahara 234 / 228 / 1,
  Arabia 487 / 462 / 16, dry below 60° 746 / 633 / 98 (ERA5's E 105, 30, 55, 373). Over a year ΔE nearly equals ΔP, as it must
  where almost nothing runs off.
- **Recycled or imported.** The share of the rain that the box's own evaporation can supply is **at most** 8 % (Sahara), 17 % (Arabia), 22 % (central Asia),
  13 % (Australia), 15 % (SW US), 21 % (southern Africa). The rest comes out of air passing through. Through the Sahara's north and south walls
  1258 mm/yr of vapour enter, in ERA5 1010 (+25 %); Arabia +40 %, central Asia +20 %, southern Africa +14 %, Australia −5 %, SW US −7 %.
- **2. It falls as large-scale rain, formed aloft.** In the Sahara 222 of 227 mm are large-scale condensation, and only 0.2 % of that forms in the layer σ > 0.90
  (about the lowest kilometre). Median base of the raining column 637 hPa, with a mean RH of 0.48 below it. With no convective rain at all the driest class
  would still have 2.9× GPCP. Deep convection acts 0.03 % of the time in the Sahara (0.4 % in the driest class); CAPE is present but held back 52–55 %
  of the time.
- **3. It rains too often, and somewhat too hard** (days ≥ 1 mm on the cell; mm per such day), model / GPCP daily: Sahara 9.4 / 3.1 % and 6.0 / 3.8 mm;
  Arabia 17.8 / 4.6 % and 7.2 / 4.2; driest below 60° 18.1 / 7.3 % and 5.1 / 3.9; dry 37.0 / 22.6 % and 5.1 / 4.4; Australia 19.4 / 12.3 % and 5.7 / 6.7.
  Published: Sun et al. (2006, J. Climate 19, 916–934, `out/papers/sun2006.pdf`, p. 925) find the same fault, too many light-rain days, in most of
  18 models; in dry regions observed days above 10 mm are "less than a few percent".
- **4. The air is too close to saturation.** Two ways to compare the rain with ERA5's:

  | rain, mm/yr (snapshot days) | model | model's rain at ERA5's distribution | ERA5's rain at the model's distribution | ERA5 |
  |---|---|---|---|---|
  | driest below 60°, by column water | 366 | 294 | 140 | 109 |
  | driest below 60°, **by column relative humidity** | 366 | **140** | 283 | 109 |
  | dry below 60°, by column relative humidity | 739 | 403 | 655 | 389 |
  | Sahara, by column relative humidity | 176 | 65 | 132 | 28 |
  | Arabia, by column relative humidity | 518 | 54 | 578 | 51 |
  | driest below 60°, by ω at 700 hPa | 366 | 398 | 106 | 109 |

  - At equal column **water** the model rains 2.7× as much as ERA5 (294 against 109); at equal column **relative humidity** 1.3× (140 against 109; dry class 1.0×).
    So ERA5's humidity distribution would take away 226 of the 257 mm between the two. The Sahara keeps 2.3× (ERA5 is itself too dry there).
    What differs is how often the column is near saturation: above 0.6 for 23.2 % of the time against 8.4 % (driest), 8.8 against 1.7 % (Sahara), 22.8
    against 1.8 % (Arabia), 47.5 against 27.8 % (dry).
  - It is not made by the rain events alone. On days **without rain** the column RH is 0.331 against 0.264 (driest), 0.299 against 0.243 (Sahara), 0.350
    against 0.254 (Arabia), 0.379 against 0.324 (dry), and 0.442 against 0.346 over the rest of the land.
  - Both parts of RH are off. Dry days, driest class: vapour 850–300 hPa +15 %, saturation value −10 % (too cold). At 00 UTC, 850 and
    700 hPa (cells above ground only): q +32 and +24 %, T −1.8 and −2.5 K; Sahara q +30 and +21 %, T −1.2 and −2.4 K.
  - The model has no more ascent: ω₇₀₀ below −0.1 Pa/s for 14.2 % of the time against 15.9 % (Sahara 15.6 / 16.3).
- **By month** (excess over GPCP, mm). Sahara: April +51, May +40, then 1–17 in every other month: over half of the year's +172 in two spring months, when column
  water is 1.53× ERA5's. Driest class: every month +12 to +39, largest April–May. Central Asia: October–July, none in August–September. SW US: January–April, too dry in
  July–September. Australia: too dry January–March, far too wet in May: there the season is wrong, not only the amount.
- **Time of day:** nearly flat (Sahara 0.48–0.69 mm/day, largest at 2 h local; driest class 0.87–1.13, largest at 19 h): not an afternoon convective rain.

### Is one year enough? (measured)

| mm/yr | years 2–3 | years 4–6 | year 7 (this) | coupled year (other SST) | GPCP |
|---|---|---|---|---|---|
| driest below 60° | 343 | 358 | 367 | 358 | 116 |
| dry below 60° | 723 | 678 | 728 | 811 | 380 |
| Sahara | 217 | 229 | 227 | 229 | 55 |
| Arabia | 298 | 416 | 487 | 296 | 93 |
| central Asia | 630 | 582 | 616 | 693 | 291 |
| Australia | 524 | 398 | 433 | 938 | 314 |
| SW US | 313 | 357 | 447 | 926 | 307 |
| southern Africa | 535 | 550 | 581 | 529 | 395 |

- Enough for the classes and the Sahara (within 8 %). **Not enough** for Arabia, Australia and the SW US: there the ratio over years 2–7 runs from 3.2 to 5.2,
  1.3 to 1.7, and 1.0 to 1.5. The spring peak in the Sahara is in years 2–6 too (April 29, May 42 mm), in April weaker than in year 7.
- The state comparison uses 74 snapshots at 00 UTC of one year against ERA5's 365 of 2015; the Sahara's rain in those windows is 176, not 227.

### Interpretation
**Where:** in the atmosphere, not at the ground. The excess is large-scale condensation above about 900 hPa, in air brought in from outside, in columns that come near
saturation about three times as often as in ERA5 (driest class; five times in the Sahara). Excluded as the source by the numbers: surface evaporation and the bucket (they return the rain; own supply at most
8–22 %), the convective scheme's rain (2–19 % of the total), more frequent ascent.

Rule 1 as written (W within 10 % and rain above 1.5×) holds for the dry class and central Asia: "conversion, not supply". It does not apply to Australia, the SW US and
southern Africa (rain below 1.5×), nor to the Sahara, Arabia and the driest class (W more than 10 % too high), where both parts are too large. The added test says what the
high conversion is: mostly nearness to saturation, only a little more rain at the same humidity.

**Why the air is too near saturation is not decided by the saved output.** Ranked:
1. **The free troposphere over land is too humid and too cold in general**, and dry land receives this air. For: it holds on rainless days, in every region and over wet
   land; more vapour enters the Sahara, Arabia and central Asia. In this model large-scale rain starts only at 100 % RH of the grid cell and rain hardly
   comes from convection, so little dries the air before it saturates (the pathway P6 named, candidate (a) of its humidity list). Against: which process keeps it humid is
   not measured, because the water budget by process is saved as zonal means only, land and sea together.
2. **Rain does not evaporate while it falls** (`reevaporation` is refused as not implemented, `physics/world.rs`; SPEC.md §9.8 lists it for deserts too wet). For: the
   rain falls through about 3 km of dry air (Sahara: base 637 hPa; driest class 686 hPa). Offline, with CAM 3.0's formula (NCAR/TN-464 eqs. 4.103, 4.139; k = 1e-5, cloud base at RH 0.8), the share lost would be
   76 % in the Sahara, 42 % in the driest class, 22 % in the dry class, 10 % on the rest of the land; it acts where the error is. Against: the estimate has no feedback, and falls to 32, 15, 6 and 2 %
   with CAM's convective constant (0.2e-5); the added vapour would raise a humidity that is already too high; at equal RH the driest class already rains only 1.3× ERA5.
3. **Too little drying by convection** (held back 52–57 % of the time). For: the counts above. Against: no measure here links it to the humidity.
4. **Weaker sinking.** For: mean ω₇₀₀ +0.007 against +0.022 Pa/s (Sahara). Against: with ERA5's ω distribution the rain does not fall (366 → 398).

**The one measurement that decides between 1 and 2:** a pair of one-year T42 runs from the gate restart, with and without rain evaporation, with the water budget by process and
level saved separately for the land classes. If the desert rain falls below 2× GPCP and the rainless-day RH does not rise, 2 leads; if the rain comes back through the higher
humidity, 1 does. It cannot be made now: rain evaporation has to be written and pass its column tests first, and the budget needs a land mask. About 2.8 h per year on 4 threads (this run's
time). Rain evaporation is general physics, the same on any planet. Question 141.

### Not done
- No run, build, tuning, or change of a default, criterion or SPEC.md. No u on levels, so no exact recycling ratio; no budget by process over land; no hourly column humidity.
- No observed evaporation or humidity: ERA5 is a reanalysis, and only 2015 was used for profiles and winds. GPCP's error over deserts is not published in the paper read.
- Dai (2006), J. Climate 19, 4605–4630, doi 10.1175/JCLI3884.1, could not be opened. `scripts/check` was not run locally (it builds Rust; the CI runs it).

### Figures (opened)
- `docs/figures/P8/dry_rain_months.png`: monthly rain, GPCP and evaporation in nine regions. The model lies above GPCP all year in the classes; the Sahara has a tall April–May peak that GPCP lacks;
  evaporation follows the rain by about a month; Australia and the SW US cross GPCP in summer.
- `docs/figures/P8/dry_rain_humidity.png`: top, how often each column RH occurs: the model is shifted to the humid side, with a much larger tail above 0.6. Bottom, the rain at that
  RH: the two curves are close in all three; in the Sahara the model rains more below 0.7 and less above it.

### Code review (medium), four findings, all fixed before this text was final
- The 850 hPa level had double weight in the column RH, and levels below high ground were included: now trapezoid weights, and only levels above the surface, the same cells in both data sets.
  This weakened the main contrast (driest class above RH 0.6: 22.9 / 5.8 % became 23.2 / 8.4 %) but not its sign.
- The start state for the water balance was fixed in the code: now `--start`. Rule 1 had been applied to three boxes that do not meet its rain condition: corrected.

### Reproduce
`tools/dry_rain.py fetch | measure out/q56/gate_view --start out/q56/t42_gate_x81 | figures` (20 s; about 2 GB of public reference data in `out/dry_rain/ref`), self-test `tools/test_dry_rain.py`. All numbers: `out/dry_rain/dry_rain.json`, `measure.txt`.

### In plain language
The model's deserts get about three times too much rain, the Sahara four times. We asked where that extra water comes from. It does not come from the ground: the ground only gives back the rain that fell.
Nearly all of it is drawn from air that blows in from elsewhere, and it falls from clouds high above the desert. In the model this air is too damp and too cool, so it reaches the point of raining far too often: on about one
day in eleven in the Sahara, against one in thirty in reality. Once the air is that damp, the model rains only a little more than it should. Also, rain in the model never dries up on its way down, although over a desert
much of it should. We cannot yet say which of these two faults matters more. That needs a new experiment, which has not been started. Making the ground hold or release water differently would not cure it.

## 2026-12-22 — P7: evaporation of falling rain, off by default; the test of three years prepared (question 142 (ii)) (branch `rain-evaporation`, worktree `tcm-wt-maps`; stops at the checkpoint before the run)

Owner's decision of 2026-12-22, 15:45 (PR #145): write it, off by default and bitwise neutral when off, and run three test years. The rule for the pair stands in PR #145 and is not repeated or changed here. The branch starts from `earth-water-budget` (577cae2, PR #149).

### The source, read as printed (NCAR/TN-464+STR, CAM 3.0, pp. 88–89, 95–97, appendix C)
- E = k_e (1 − c) (1 − min(1, q/q_*)) F^{1/2} (eq. 4.139): E in kg/kg/s, F the flux of rain **and snow** from above in kg m⁻² s⁻¹, c the cloud fraction of the layer. k_e = 1e-5 for stratiform precipitation. No unit is printed there; it follows from
  the equation and is printed for the same form at eq. 4.103: (kg m⁻² s⁻¹)^{−1/2} s⁻¹. **The formula has the factor (1 − c)**, which the offline estimates of PR #147 and #149 left out (they used a cut at a relative humidity instead).
- **Appendix C gives k_e by resolution and dynamical core:** 1.0e-5 for the spectral T42 and T31 models, 5e-6 for T85 and the finite-volume model. Used: 1e-5, the value of the text and of T42.

| | CAM 3.0 | this model, before | built here |
|---|---|---|---|
| large-scale rain | evaporates, k_e 1e-5 | falls unchanged | as CAM |
| large-scale snow | evaporates by its share of the flux, same k_e, takes L_v + L_f (eqs. 4.140–4.143) | falls, melts above 0 °C | as CAM |
| convective rain and snow | same formula, own k_e: 0.2e-5 in the text (eq. 4.103), 3e-6 at T42 and 1e-6 at T85 in appendix C | the scheme (simplified Betts–Miller) relaxes the convecting layer to a relative humidity of 0.7; where that moistens a layer, the vapour is taken from its rain | **not added** (proposal, question 143) |
| cloud | no evaporation in the cloudy part, random overlap | diagnostic cloud, no cloud water store | cloud fraction of the previous step, the one the radiation uses |
| bound | (q_* − q)/δt, iterated once for the cooling; not more than the flux; none in the layer where it forms | – | the same, with the cooling inside the bound (linearised as in the condensation): a layer ends at saturation at most |
| melting | all snow at once above 0 °C | limited by the heat above 0 °C | unchanged |

**On other planets.** Nothing refers to Earth's map or climate. But k_e holds the size and fall speed of water drops in air near 1 bar and 9.8 m s⁻². Gravity and pressure enter only through the mass of a layer and q_*. How drops differ at other gravities is not in it, and another condensate needs another k_e. No published general form was used. The two bounds hold everywhere. (Corrected 2026-12-23: here stood that in dense air and at weak gravity rain would evaporate more than the formula says; in dense air it evaporates less, and at weak gravity the direction is open, see entry 2026-12-23 (3).)

### Built
- `physics/rain_evaporation.rs`, a scheme of its own between condensation and precipitation fall, in the list only with `[condensation] reevaporation = true` (that key was refused until now). So it has its own term in the vapour, heat and moisture budgets. Diagnostic `precip_evap` (kg m⁻² s⁻¹, negative:
  total precipitation is the sum of all `precip_*`). `precip_ls` is what forms, no longer what reaches the ground.
- Column tests: one layer by hand with and without cloud (1e-10); water (1e-13 of the rain) and energy (1e-9) close with rain, melting snow and snow at the ground, with convective rain beside it, on Earth, at 0.3 bar and with gravity 3.7 m s⁻² and other gas constants; never above
  saturation (1e-9) for rain up to 100 kg m⁻² s⁻¹ on both saturation curves; light rain into dry air is gone exactly; saturated air, a cloudy column and a dry column change nothing, bitwise. In 3-D (T21): key absent and `false` bitwise equal; with `true` both budgets close, and the ground gets
  what formed less what evaporated.
- How strong the published formula is: through 600 hPa of cloudless air at 30 % relative humidity, rain below about 38 mm/day evaporates completely (F = (k_e (1 − RH) M/2)², M the mass of the air per m²).

### The one number, committed before any 3-D run was scored (commit da34a05): **57 % of the large-scale rain of the driest class below 60° evaporates on its way down**
Method (`tools/rain_evap_pair.py offline`): each 5-daily snapshot of the control year, each cell with large-scale rain at that moment; that rain is spread over the levels as the month's condensate of the cell (saved for every step), and falls through the air, cloud and temperature of the snapshot with the
model's formula and bounds. Loss = evaporated / formed: 0.575 ± 0.019 (sampling only). This is the loss of falling rain, **not the drop to expect at the ground**: the air does not take up the vapour here, and it can rain again. As a share of all rain of the class, convective included, 53 %.
Between the earlier estimates (42 % from the snapshots of PR #147, with a cloud base at 80 % humidity; 87 % from monthly means). Without the cloud factor 0.578. Sahara 74, dry class below 60° 42, wetter land 31, all land 33 %.

### The test case and its scoring, written before the run
- `cases/bench/q142/gate_rainevap_t42.toml` differs from the control `cases/bench/q141/gate_budget_t42.toml` by the key, the length (day 3287.25 instead of 2556.75), the description, and the start of climatology, budgets and hourly stream (day 2556.75 instead of 2191.5), so that all of them hold exactly the two scored years. Same restart.
- `tools/rain_evap_pair.py score RUN`: the rule with its limits as written, and beside it global rain, the energy rows of the scorecard, temperatures, and rain formed, evaporated and reaching the ground per region. It refuses a run whose maps are not years 8 and 9. On the control it returns the known numbers (316 mm/yr; every step 314;
  humidity 0.325; global rain 3.398; all energy rows pass). Self-test `tools/test_rain_evap_pair.py`.
- **A choice the rule leaves open:** which control the humidity rise is measured from. Taken: 0.328, the mean of the two years with hourly rain (0.331 and 0.325). To be confirmed before the run.

### Smoke run (5 days, T42, 4 threads; final binary `out/q142/bin/toyclim_q142b`, commit 58f066c, runs `out/q142/b_*`, not in git)
- Old binary of the control against the new one without the key: 749 files, only the git hash differs. With the key `false` (first binary, same scheme): only the hash and the saved settings differ. **Off is bitwise identical.**
- On: exit 0, largest vertical Courant number 0.33 (off 0.36), no warnings, atmosphere energy closure −0.02 W/m², water −2e-4 mm/day (off −3e-4). Budgets close to 3e-22 s⁻¹ and 2e-17 K/s. The evaporation term is nowhere negative; heat taken per kg 2.60e6 J (between L_v 2.50e6 and L_v + L_f 2.83e6).
- 23.0 s per day against 21.9 (+5 %), beside two other runs; 26.2 against 25.3 in the first pair. Three years: 7 to 8 h, about 11 GB.
- The final binary differs from the first one by the review's fix (a moisture probe now sits after the evaporation): state, restart and fields are bitwise the same.
- Five days say nothing about the climate, but for information (global, mm/day, off → on): large-scale formed 2.74 → 2.65, evaporated 0.61, convective 0.48 → **0.97**. Convective rain answers at once.

### Not done, not known
- Checks: `scripts/check` OK (497 tests passed, 0 failed, 44 ignored and not run). Code review (medium): three findings, fixed: a lint error in a test; the budget tool and `tools/q56_score.py` would have counted evaporated rain as rain; the low-level moisture
  probe left the evaporation out.
- The three years were started after this entry; their result is in the entry of 2026-12-23 below. No default, criterion, SPEC.md or tuned constant changed. Global rain, clouds and radiation will move with the key on; nothing is retuned for it.

### In plain language
Rain that falls through dry air shrinks, and much of it never arrives. The model had no such effect: every drop that formed reached the ground. Now it can be switched on. We took a published formula with its published number and did not adjust it. The bookkeeping is exact, and with the switch off the
model is the same to the last digit. From the saved year we expect a little over half of the desert rain to evaporate on the way down. That water stays in the air and may rain out again, so the deserts will dry by less than that. Three model years will show by how much.

## 2026-12-23 — P7: evaporation of falling rain, result of the three test years: "Main cause" (question 142 (ii)) (branch `rain-evaporation`, worktree `tcm-wt-maps`)

Run `out/q142/years` (T42, model years 7–9, year 7 discarded; frozen binary, commit 58f066c; not in git): exit 0 on 2026-12-23, 01:22, 8 h 57 min, no warnings, largest spectral Courant number 0.75, largest vertical 0.64. The rule (PR #145), its limits and `tools/rain_evap_pair.py` are
unchanged since before the start. One run, no other settings tried. Control: the budget year 7, except where the rule fixes its own control (349 mm/yr, humidity 0.328).

### Verdict by the rule: **"Main cause"**
| driest class below 60° | control of the rule | test, years 8–9 | limit |
|---|---|---|---|
| rain, 6-hourly means [mm/yr] | 349 | **181** (every step 181; years 184 and 178) | ≤ 233 |
| share of the excess over GPCP (116) that goes | – | **0.72 ± 0.11** | ≥ 0.5 |
| column humidity on rainless days (24 h) | 0.328 | **0.345**, rise **+0.017** (years 0.346, 0.344) | rise ≤ 0.024 |

- The rain limit is met by 52 mm/yr, two of the rule's errors (25). The humidity limit is met by 0.007; measured from the budget year alone (0.325) the rise is +0.020, also inside.
- **Not all of the excess goes:** the class still gets 1.56 times GPCP (budget year 2.72). Against the budget year alone (316 mm/yr) the drop is 135 mm/yr, 68 % of that year's excess.

### Kind of rain (ruling 3 on question 143) [mm/yr, every step], test (control)
| | large-scale formed | evaporated on the way | large-scale at the ground | convective | evaporation at the ground |
|---|---|---|---|---|---|
| driest below 60° | 284 (287) | 146 (0) | 138 (287) | 43 (27) | 247 (372) |
| globe | 998 (1056) | 238 (0) | 760 (1056) | **382 (186)** | 1143 (1242) |

- In the driest class as much large-scale rain forms as before; what evaporates is what is missing at the ground. Convective rain takes back 16 of the 149 mm/yr. The escape is small there.
- **Over the globe convective rain doubles**, from 15 to 33 % of all rain. It does not evaporate in the scheme.
- Measured loss of the class's large-scale rain on its way down: **51 %** (146 of 284); written down before the run: 57 ± 2 % (sampling error only, control's air). Right in size, too high by more than its sampling error; the reason is not measured.

### Beside the verdict
- Global rain 3.128 mm/day (3.398; limit 3.4: met). All eight energy rows pass, as in the control: albedo 0.296 (0.284), OLR 236.8 (240.6), net TOA 2.88 (3.05), shortwave cloud effect −49.7 (−45.6), longwave +25.6 (+23.2) W/m², cloud cover 0.583 (0.566). Closure: water 2.7e-6 mm/day, energy 0.018 W/m².
- Temperature over the class: near the surface +0.7 K, boundary layer +0.5 K, layer above +0.5 K. Globe near the surface −0.17 K (sea surface prescribed).
- Regions, rain as a ratio to GPCP, test (control): Sahara 0.68 (3.15), Arabia 1.54 (3.11), central Asia 1.52 (1.98), Australia 1.21 (1.70), southern Africa 0.96 (1.24), south-west US **0.54** (1.18), all land 1.30 (1.43). **The Sahara and the south-west US are now too dry.** Single regions
  vary much between years: Australia 252 and 509 mm/yr in the two years.

### Rain by latitude [mm/day, every step], test (control)
| | at the ground | large-scale formed | convective | evaporated |
|---|---|---|---|---|
| 60–90°N | 1.61 (1.72) | 1.47 (1.43) | 0.40 (0.30) | 0.26 |
| 30–60°N | 3.00 (3.17) | 3.07 (2.78) | 0.69 (0.39) | 0.76 |
| 15–30°N | 2.89 (3.34) | 2.26 (2.78) | 1.15 (0.56) | 0.53 |
| 0–15°N | 5.23 (5.75) | 3.31 (4.51) | 2.66 (1.24) | 0.75 |
| 0–15°S | 3.90 (3.94) | 2.67 (3.17) | 1.78 (0.76) | 0.55 |
| 15–30°S | 2.22 (2.61) | 1.78 (2.14) | 0.88 (0.47) | 0.44 |
| 30–60°S | 3.36 (3.64) | 4.00 (3.46) | 0.43 (0.18) | 1.07 |
| 60–90°S | 1.19 (1.20) | 1.27 (1.12) | 0.15 (0.08) | 0.23 |

**Tropical rain belt:** maximum at 6.6°N (control 7.2; control and saved years 7.1 to 7.4), so half a degree nearer the equator than any of them, a fifth of a grid row (2.8°). The centroid between 20°S and 20°N did not move (1.57°N; range 1.56 to 1.69). By the script's measure, set before the result, the maximum moved and the centroid did not; the step is too small to call a shift of the belt.

### P5 rain rows, test | control: all pass in both
Global mean 3.128 | 3.398 mm/day; zonal correlation 0.901 | 0.885; tropical peak 6.17 | 6.97 at 7.0°N; subtropical minima 1.95 and 1.87 | 2.32 and 2.21; map correlation 0.784 | 0.764; monsoon **21.38 | 10.42**; G 1.56 | 1.73.

**The monsoon row passes and its number is much worse. That holds for its box (10–25°N, 70–90°E) only.** The row has only a lower limit (≥ 3 mm/day). June–August minus December–February rain at 10–25°N, 70–90°E is 21.4 mm/day, 2.6 times GPCP (8.2). The control has 10.4, the saved years 11.4 to 13.0. Both test years show it (22.1 and 20.9), so chance is unlikely.
Large-scale rain formed there rises from 9.2 to about 17, convective from 1.3 to about 6, and 2 evaporate. The cause is not measured. (This split was added to `tools/rain_evap_records.py` after the result was seen; it enters no rule.)
**Over South Asia as a whole the summer rain does not double** (corrected 2026-12-23 after the coordinator's check, recomputed here): June–August rain over 0–30°N, 60–112°E is 11.5 mm/day in the test, 10.8 in the control, 11.7 (years 2–3), 11.5 (years 2–6) and 11.3 (year 7) in the saved years, 6.7 in GPCP.
The test lies inside the range of the runs without the key. So the rain is distributed differently, with more of it over India, and the region's excess over GPCP is older than the key.

### Not done, not known
- Not known: why more of South Asia's summer rain falls over India (the box of the monsoon row), and what makes up the remaining dry-land excess (65 mm/yr). One run of two scored years with prescribed sea surface: nothing here says what a coupled Earth or another planet does with the key on.
- The key stays off. **Switching it on is the owner's separate decision**; for that decision the monsoon box, the doubled convective rain and the two regions now too dry count beside the verdict. No default, criterion, SPEC.md or tuned constant changed; nothing retuned. No figure made.
- Code review (medium) before the PR: no finding in the model; four in tools that read runs with the key on, fixed: `dry_rain.py` (share formed in the lowest layer, now not given for such runs), `night_heat_budget.py` (refused the new term), the figure of `water_budget.py` (left the term out), `q91_records.py`
  (large-scale share used what forms). None of them made a number of this entry. `q13_step1.py` and `q13_v4.py` print `precip_ls`, which is rain formed when the key is on; they are reports on named older runs and are left.
- Checks after merging main: full `scripts/check` OK (500 passed, 0 failed, 44 ignored), self-tests of the tools pass.

### In plain language
The model Earth rained about three times too much on its driest land. We let falling rain evaporate, as it does in nature, with a published formula we did not adjust. About three quarters of the surplus disappeared, and the desert air became only slightly damper. By the rule written down beforehand, the
missing evaporation was the main cause. It is not a finished repair: the driest land still gets half again as much rain as observed, the Sahara and the American south-west now get too little, and over India the summer rain, already too much, doubled. Over South Asia as a whole it stayed as it was, about 1.7 times the observed amount: more of the same rain now falls on India. The switch therefore stays off until the owner decides.

## 2026-12-23 (2) — P7: why does more of South Asia's summer rain fall on India with evaporation of falling rain? (branch `south-asia-rain`, worktree `tcm-wt-maps`; coordinator's order of 2026-12-23; saved years only, no new run)

### Plan, written and committed before the quantities are computed
**Already seen, so not blind:** the June–August rain of the coordinator's four boxes, the monthly rain of the India box in every run (June: test 26, control 4.5, years 2–3 15.5 mm/day), and the kinds of rain there by year. Everything else below is not yet looked at.

**Runs.** With the key: years 8 and 9. Without: control year 7 (all fields, budgets by process), `gate_view` year 7 (same settings, another realisation of the same year; hourly fields, no budgets), years 2–3 and 2–6 (monthly maps; q, t, v, omega and rain every 5 days; **no low-level zonal wind, no hourly fields**).
Same prescribed sea surface in all, so differences in the sea surface are excluded as a cause.

**Boxes** (all cells, land and sea). India 10–25°N 70–90°E; south 0–10°N 60–100°E; east 10–25°N 90–112°E; whole 0–30°N 60–112°E. Other summer monsoons, each in its own season: West Africa 5–15°N 15°W–20°E, July–September; northern Australia 10–20°S 120–150°E, December–February;
South America 5–20°S 40–70°W, December–February; Central America 5–20°N 75–105°W, June–September.

**When a difference counts.** Single years without the key give the spread. "Clear": both test years lie outside the range of all years without the key **and** the difference of the means is more than twice its standard error from that spread. Where only the two realisations of year 7 exist: "indication" if both test years lie
outside both of them and the difference is more than three times the larger of the two within-group differences; never "clear". Everything else: "not separable".

| | quantity | what the outcomes would mean | cannot tell |
|---|---|---|---|
| a1 | India box and whole region, June–August: rain, evaporation at the ground, difference = moisture import (exact from the vapour budget in test and control) | import carries ≥ 2/3 of the extra rain: the circulation or the moisture of the inflowing air changed; evaporation at the ground ≥ 1/3: local recycling | why the import changed |
| a2 | import across each edge of the India box, whole column (5-daily, winds rebuilt from three levels) and at 850 hPa; change split into wind × old moisture, old wind × moisture, both | wind part ≥ 2/3: changed flow; moisture part ≥ 2/3: moister air on the same flow; else mixed | cause or effect: more rain draws in more air. Used only if the four edges add up to a1 within 25 % |
| b | the other four monsoons: rain in test, control, saved years, GPCP | clear and of the same sign in ≥ 3 of 4: a general effect on summer monsoons; in none: particular to South Asia | with different signs: nothing general |
| c | daily rain per cell, India box: share of the season's rain from days > 50 mm; size of the connected areas > 50 mm on such days (1–2 cells "single", ≥ 6 "wide"); ascent at 500 hPa on them (5-daily) and divergence at 250 hPa less 850 hPa (hourly) | share up by single cells with extreme ascent: storms at grid scale, a numerical suspect; share up by wide areas: more or stronger organised systems; share unchanged: more ordinary rain days | the observed daily rain (GPCP) is itself smoothed, and covers other years |
| d | convective share in the box by month | rises only where the total rises: goes with the rain; rises everywhere by the same: the scheme change itself (convective rain does not evaporate) | |
| e | onset: monthly rain May–September; first 5-day mean above half of the run's own June–August mean that stays so for 10 days | earlier onset with the same peak: a shift in time; higher in every month: a stronger season | one date per year |
| f | heating by large-scale condensation, convection and evaporation of rain with height, box and south of it, June–August (test, control) | more heating above 500 hPa: deeper, able to drive the flow; cooling below 700 hPa: direct mark of the scheme | one control year: indication only |
| g | temperature 200–500 hPa, land 20–35°N 60–100°E minus sea 10°S–5°N 60–100°E: May, June–August | contrast larger already in May, before the rain: a driver of the flow; larger only with the rain: likely its result | |
| h | soil moisture and temperature near the ground, land of 10–35°N 60–90°E, April–May and June–August | drier and warmer before the onset: stronger heating of the land draws the monsoon in; wetter: more evaporation; no change before the onset: soil is not the start | |
| i | wind at 850 hPa over the Arabian Sea (5–20°N 50–70°E, eastward) and across the equator (5°S–5°N 40–55°E, northward); column water of the box | stronger flow from May on: circulation leads; the same flow and more water: moisture leads | years 2–6 have no 850 hPa wind |

**A cause is named only if** one of g, h, i differs clearly *before* the rain does (April–May) and a2 points the same way. Otherwise the answer is "the saved data do not decide it", with the measurement that would.

### Result (computed after the plan above was pushed, commit 8f153b5; `tools/monsoon_shift.py`, all numbers in `out/monsoon_shift.txt`, not in git)
**The saved data do not decide the cause.** By the rule above no cause is named. What they do show, test (years 8, 9) against the years without the key:

**A deviation from the plan, found by the code review:** the plan compares with all *single* years, but a1, b and d use the means of years 2–3 and 4–6 (evaporation and import exist only so), which hides extreme years. Rain was therefore checked again against single years (5-daily fields, the same for every
year; section j of the output). India 25.0 and 24.8 against 14.4–19.7, the south, July (29.5 and 27.8 against 16.6–27.1) and West Africa stay clear. **June (27.7 and 20.0 against 5.5–20.0) and Central America (8.0 and 8.6 against 8.6–11.5) pass only by a hair: read them as an indication.** "Clear" for evaporation and import means clear against those means.

**a1, where the water comes from (clear).** June–August, mm/day; without the key: years 2–3, 4–6, 7 (view), 7 (control).
| | rain: test | without the key | rain − evaporation at the ground: test | without the key |
|---|---|---|---|---|
| India | 24.5 24.2 | 15.3 15.5 13.8 12.5, **clear** | 17.6 17.2 | 8.3 8.7 7.2 5.8, **clear** |
| south of it | 4.9 5.3 | 9.0 9.4 10.0 9.6, **clear** | 0.4 0.5 | 3.0 3.4 3.4 3.5, **clear** |
| east of it | 13.1 18.9 | 21.1 19.0 20.5 18.6, not separable | 8.1 13.6 | 15.1 13.3 14.2 12.7, not separable |
| whole | 11.0 11.9 | 11.7 11.4 11.3 10.8, not separable | 5.8 6.7 | 6.0 5.8 5.4 5.0, not separable |

India's extra 9.6 ± 1.3 mm/day is **all imported moisture** (+9.5); evaporation at its ground does not change (6.9 against 6.6–7.1). So local recycling is excluded. The neighbours lose about as much as India gains: south −6.3 and east −3.8, counted in mm/day over the India box (the boxes east and India share the column at 90°E).
Evaporation from the ground and sea falls clearly in the south (−1.5), the east (−0.8) and the whole region (−0.5).

**a2, wind or moisture: not usable.** The edges add up to the exact import within −8 and +12 % in the test years but to +56 % in the control year, outside the 25 % set above (18 times a season, zonal wind rebuilt from three levels). For the record only: the change is mostly wind on old moisture (+4.9 of +7.0), net through the west (+1.6) and east edges (+3.2, less outflow); the
extra inflow in the south (+5.9) leaves again in the north (−5.8); the same sign at 850 hPa (+2.8 against +0.5).

**b, other summer monsoons: none gets wetter.** West Africa 6.9 and 6.8 against 7.8–8.5 (clear, GPCP 7.3), Central America 8.5 and 8.6 against 9.3–9.9 (clear, GPCP 8.3); South America 6.5 and 6.0 against 6.2–7.1 (GPCP 8.1) and northern Australia 3.2 and 6.2 against 4.6–9.5 (GPCP 7.1) not separable, both lower. Two of four are clear (Central America only just), so neither
outcome of the plan is met in full. The usual answer is less rain; **India is the exception**, not an example of a general effect.

**c, daily rain (indication).** Days above 50 mm bring 53 and 50 % of the season's rain in the box against 35 and 35 %; they are 16 and 14 % of the cell-days against 6 and 5 %. The rain on the other days rises too (11.6 and 12.1 against 8.9 and 8.2 mm/day). The heavy rain falls in **wide areas** (≥ 6 cells: 63 and 62 % of it, against 35 and 44 %, itself not
separable by the rule), single cells bring 10–12 % (17–26 %). The ascent on those days is not stronger (−0.62 and −0.54 Pa/s at 500 hPa against −0.79 and −0.70; divergence 3.3 and 3.4 against 4.1 and 3.8 × 10⁻⁵ s⁻¹). So: more frequent organised rain, **no sign of storms at grid scale**. In GPCP such days bring 8 % (2015–2016, a smoothed product): the model has too many of them
with and without the key.

**d, convective share.** Higher in every month from April to November, in dry and wet months alike (June–August 19–31 % against 5–21 %; October 49–58 against 28–34 %): the mark of the scheme itself, not of the monsoon.

**e, onset.** Day 141 and 162 against 141 and 134, by half of each run's own season mean. That threshold is higher in the wetter test years and would delay their date, so it was repeated with one threshold for all: at 6.5 mm/day 140 and 160 against 141 and 134, at 10 mm/day 141 and 162 against 158 and 135.
No sign of an earlier onset, with only two dates on each side. Rain is higher in June (30.7 and 19.1 against 5.8–16.2) and July (23.6 and 28.0 against 12.0–17.9), both clear against the means, June only just against single years; August, September, April and May are not separable. **A stronger season in June and July, not a shift in time.**

**f, heating with height, India box, K/day (one control year: no more than an indication).** Condensation and convection together above σ 0.65: upper layer 7.0 and 6.6 (2.9), middle 10.0 and 9.6 (4.2); south of it 1.9 and 2.2 (2.4) and 1.9 and 2.0 (3.4). Evaporation of rain cools the lowest layer over India by 3.8 and 4.2, over the south by 1.0 and 1.2.
The heating moves with the rain; it cannot tell which came first.

**g, h, i, before the season: nothing clear but one marginal item.** Land–sea temperature contrast of 200–500 hPa in May −1.8 and −1.9 K against −2.1 to −0.3; June–August 5.0 and 4.7 K against 4.8 to 6.6 (if anything weaker). Soil moisture, temperature near the ground, winds at 850 hPa over the Arabian Sea and across the equator: not separable in April and May,
and **the 850 hPa winds of June–August are not separable either** (Arabian Sea June 15.6 and 12.4 m/s against 13.1 and 10.4). A warmer or drier land drawing the monsoon in is thus not supported. The one item: **column water over India in May 44.9 and 43.6 kg/m² against 35.4–42.6**, clear by the rule but only just outside the range, not separable in April, and one of about twenty,
partly overlapping, items tested before the onset; one such by chance is not surprising. It would point to moisture leading, which a2 cannot confirm. During June–August column water (+5 kg/m²) and soil moisture (+22 kg/m²) are clearly higher, as they must be where it rains more.

### Which explanations are out, which remain
- **Out:** local recycling of evaporation; storms of single grid cells; a general strengthening of summer monsoons; differences of the sea surface (prescribed, the same). **Not supported:** an earlier onset; land heated more before the season.
- **Remaining, not separable here:** (1) the air arrives moister, because rain evaporated on the way over the sea and the south kept its water, and it rains out over India; (2) heating and circulation reinforce each other: less rain in the south, more ascent over India. Both fit all of the above.
- **What would decide it** (named only; it needs new 3-D runs and is not proposed): pairs with and without the key started on 1 May from the same states of several years, with the moisture flux across the box edges saved every step, so that what changes first can be seen; and the key switched on only inside, or only outside, the India box.
- Spread: rain of the India box varies by about 1.7 mm/day (one standard deviation) from year to year without the key, soil moisture by a tenth. The test has two years, the control one; items with only the two year-7 runs are never more than an indication.

### In plain language
With evaporating rain, India gets about 10 mm a day more in summer, and the sea to its south and the land to its east get less. The extra water is carried in from outside; it does not come from India's own soil. It is not an earlier monsoon but a stronger one in June and July, with more days of widespread heavy rain. Other monsoon regions do not get wetter: West Africa and probably Central America get less rain and come closer
to the observations; for South America and northern Australia no change can be told from chance, and both are drier than observed. Why India is different cannot be seen in the saved years: before the season begins, the test years look almost the same as the others.

## 2026-12-23 (3) — P7: evaporation of falling rain, valid for which atmospheres? (branch `south-asia-rain`; coordinator's order of 2026-12-23; sources only, no code, nothing proposed)

**The paragraph.** The formula we built, E = k_e (1 − c)(1 − min(1, q/q_*)) F^½ (CAM 3.0, NCAR/TN-464+STR, eq. 4.139, p. 96; same form for convective rain, eq. 4.103, p. 88), is general in three things: rain evaporates only where the air is below saturation, never past saturation and never more than falls (the two bounds, pp. 96–97),
and water and energy close for any gas and gravity. **Its rate is an Earth fit.** The report takes it from Sundqvist (1988) and calls k_e "an adjustable constant" (p. 96). The size, number and fall speed of the drops, the diffusion of vapour in air and the amount of vapour at saturation are all inside k_e. The related published forms write out what is missing.
Kessler's, as printed in the IFS documentation Cy41r2 (part IV, eqs. 6.41–6.44, p. 85, and 7.67–7.70, p. 105), is proportional to the deficit q_sat − q instead of 1 − q/q_*, and **carries pressure explicitly**: the fall speed goes with (p/p_0)^(−½), so E ∝ (√(p/p_0) F)^0.5777. Abel and Boutle's (same document, eqs. 7.71–7.76, p. 106) carries **air density, the
diffusivity (∝ 1/p), heat conduction, viscosity and latent heat**, and is the nearest to general physics, though its drop sizes are again fitted on Earth. **Pressure:** for water drops the smallest one that reaches the ground hardly depends on surface pressure from below 0.1 to 100 bar, because the effects largely cancel (Loftus and Wordsworth 2021, arXiv
2102.09570v1, §4.4 and fig. 6a, p. 21). Eq. 4.139 has no such cancelling: at the same humidity and flux its loss grows with the mass of air below the cloud. It therefore evaporates **too little in thin air and too much in thick air**; by our estimate the column loss from 1 bar to 0.1 and 10 bar changes by factors 0.1 and 10, against 0.3 and 1.2 for a 1 mm drop with the IFS
equations. **Gravity:** drops fall more slowly at weak gravity, but the possible drop sizes also go as g^(−½) (same page), and larger drops lose a smaller share. Eq. 4.139 knows neither, and
**even the direction of its error is open**: by our estimate the loss at 3.7 m s⁻² is 3.5 times that at 9.8 for drops of the same size and 1.4 times for drops larger by g^(−½); the formula gives 2.65. **Temperature**, not asked but the same gap: without q_sat the formula does not slow down in cold air or speed up in hot air. By our estimate, relative to the rate at 285 K, a 1 mm drop
evaporates 0.24 times as fast at 255 K and 1.9 times at 320 K, Kessler's form 0.10 and 7.9 times (at 285 K itself Kessler's form gives 4.9 times the rate of eq. 4.139, the 1 mm drop 1.2 times). **Condensate:** water only; for another one k_e has no published value here, while Loftus and Wordsworth's equations take the condensate's properties as input. So: near 1 bar, near 10 m s⁻², at Earth's temperatures and for water it is an ordinary published fit; elsewhere its bounds and budgets hold but its rate
is not supported by a source.

**Our convection scheme and its own rain.** Frierson (2007, J. Atmos. Sci. 64, 1959–1976, doi:10.1175/JAS3935.1), §2, pp. 1961–1962, has **no evaporation of convective rain**; the word appears only for evaporation at the surface. Moisture relaxes to a reference profile (eq. 1), and the rain is the net loss of the column (eq. 3), so a layer drier than the reference is moistened from
what other layers lose. The paper reads the cooling low down when P_q < P_T as "roughly simulating the effect of downdrafts" (p. 1961). It is moistening of the layers it relaxes, up to the level of zero buoyancy, with no fall through dry air. What we built acts on large-scale rain only and in the same step after condensation, so nothing is counted twice; and convective rain has no loss on
its way except what that relaxation holds back. This agrees with the ruling on question 143.

| source | opened? | used for |
|---|---|---|
| CAM 3.0, NCAR/TN-464+STR | yes (local copy) | eqs. 4.103, 4.138–4.143; origin of the form |
| Sundqvist (1988), pp. 433–461, doi:10.1007/978-94-009-3041-4_10 | **no** (paywall) | only as cited by CAM 3.0; whether its k_E is the same number is **not verified** |
| Sundqvist, Berge and Kristjánsson (1989), Mon. Wea. Rev. 117, 1641–1657, doi:10.1175/1520-0493(1989)117<1641:CACPSW>2.0.CO;2 | **no** (refused) | nothing; HIRLAM's report (DMI TR 02-10, p. 20) says it uses relative humidity and the root of the rain intensity |
| Kessler (1969), doi:10.1007/978-1-935704-36-2_1 | **no** (paywall) | only through the next two |
| Kessler (1995), Atmos. Res. 38, 109–145 | yes | eq. 13, p. 123: E ∝ N_0^(7/20) m M^(13/20), derived on pp. 29–30 of the 1969 monograph; no density in it; density enters the fall speed (p. 124). Its author calls it "a rather rough approximation" |
| IFS documentation Cy41r2, part IV | yes (local copy) | Kessler's form with pressure; Abel and Boutle's with density |
| Loftus and Wordsworth (2021), J. Geophys. Res. Planets, doi:10.1029/2020JE006653 | yes (arXiv version; its page numbers) | pressure, gravity, gas composition |
| Frierson (2007) | yes | our convection scheme |

- The advisor's two recollections: Sundqvist 1988 as the origin is **confirmed by the CAM report**, not by the paper itself. Kessler 1969 with density or pressure: **the evaporation law itself has none** in Kessler's own later print; pressure comes in through the fall speed when the law is written for the flux.
- The estimates are ours, not from a paper: the printed equations at 285 K, 50 % humidity, rain 8.6 mm/day; IFS eq. 7.70 over the whole cell; eqs. 7.71–7.74 with one drop size of 1 mm, falling 4 m/s at 1 bar and changing with ρ^(−½) and (g × size)^(½). They show direction and rough size, not values to use. Gas composition other than air was not estimated.
- `docs/tuning.md` (row of 2026-11-21) links atmos.uw.edu/~dargan/papers/f07b.pdf for Frierson (2007). That file is another paper by the same author (the Kelvin wave paper); the right one was read from math.nyu.edu. The equations 7–9 named there are in the right paper. The log is left as it is.

**In plain language.** Our rule for how fast falling rain dries up was fitted to rain on Earth. It keeps the books right anywhere, but its speed is only trustworthy for water rain in air like ours. On a world with thick air it would dry up too much rain, on one with thin air too little.

## 2026-12-23 (6) — P7: climate classes and day-night range with evaporation of falling rain, two records for question 146 (branch `rain-evap-koeppen`, worktree `tcm-wt-maps`; saved data only, no run)
(Entry number (6): (4) is item 1's, (5) the coordinator's.)

### Plan, written and committed before looking
**Records for the owner. They enter no rule and give no verdict; no threshold is set or changed here.** Not blind: the rain of the dry regions in these runs is already known (entry of 2026-12-23), so less desert rain, and hence more desert, is to be expected.

**Years.** With the key: 8 and 9 together and each alone (`out/q142/years`). Without: control year 7 (`out/q141/year`), `gate_view` year 7, years 2–3 (`t42_cand_x81`), years 2–6 (`t42_gate_x81`), and years 4–6 from the last two. A mean of several years is compared with a mean of several, a single year with single years: averaging alone moves cells between classes.
Single years 2 to 6 are not given: their monthly rain was saved only as means, and the 5-daily snapshots are too few for a month.

**1. Köppen classes.** Code: `tools/koppen.py` (Peel et al. 2007), called as the P5 row in `tools/scorecard.py` calls it, on monthly `tas` and `precip` (**all rain at the ground**, not `precip_ls`). Observed: Beck et al. (2018) at T42, the reference of the P5 row. Beside it the observed temperature and GPCP rain through the same code, as in question 196, to show what the code
and the T42 grid do on their own. Cells and weights of the P5 row: land fraction ≥ 0.5, a class in Beck, weight area × land fraction.
- Area of BW and BS [million km²] and their share of the land.
- Share of the observed BW area that the model also calls BW; the same for BW or BS; and the reverse, the share of the model's BW area that is BW in Beck, so that a model with too much desert does not look good.
- Agreement of the main class (the number of the P5 row) and of all 30 classes.
- Regions, boxes of the water budget (`tools/water_budget.py`): Sahara, Arabia, central Asia, Australia, south-west US, southern Africa: share of the land area that is BW and BS.
- Check: the P5 numbers must come out as the scorecard prints them.

**2. Day-night range of the 2 m temperature.** The measure of the P8 station record (−3.1 K at 35 stations): `tools/dtr_causes.py`, mean over the observed months of (highest − lowest hourly value of a local day), against ISD 2011–2020. The stations of the test and the control hold what it needs. Test against control year 7 and `gate_view` year 7; mean difference to ISD, number of
stations below ISD, highest and lowest temperature separately; the same for the stations whose cell is class B in Beck. Beside it the P5 row (Sahara, open tropical ocean). Check: `gate_view` must give the known −3.08 K.

**3. Maps:** classes of test, control and Beck side by side.

### Result (`tools/rain_evap_climate.py`, plan 6e21f2a; all numbers in `out/rain_evap_climate.txt`, not in git)
**1. Köppen classes.** Land of the P5 row: 2622 cells, 133.8 million km².
| | BW [million km²] (share) | BS (share) | observed BW also BW in the model | model BW that is BW in Beck | observed BW or BS found | main class (P5 row) | all 30 |
|---|---|---|---|---|---|---|---|
| **with the key, years 8–9** | **18.8 (14.1 %)** | 11.6 (8.7 %) | **0.59** | **0.87** | 0.62 | **0.756** | 0.483 |
| without, years 2–3 | 12.1 (9.0 %) | 10.9 (8.1 %) | 0.42 | 0.97 | 0.50 | 0.738 | 0.455 |
| without, years 4–6 | 10.3 (7.7 %) | 14.2 (10.6 %) | 0.36 | 0.98 | 0.51 | 0.727 | 0.450 |
| without, years 2–6 | 11.3 (8.4 %) | 12.8 (9.5 %) | 0.40 | 0.99 | 0.51 | 0.734 | 0.469 |
| *single:* with the key, year 8 | 19.8 (14.8 %) | 10.4 (7.8 %) | 0.64 | 0.91 | 0.61 | 0.754 | 0.482 |
| *single:* with the key, year 9 | 18.7 (14.0 %) | 10.0 (7.4 %) | 0.58 | 0.86 | 0.58 | 0.749 | 0.462 |
| *single:* control year 7 | 12.6 (9.4 %) | 10.8 (8.0 %) | 0.43 | 0.96 | 0.49 | 0.724 | 0.429 |
| *single:* `gate_view` year 7 | 10.6 (8.0 %) | 11.5 (8.6 %) | 0.36 | 0.95 | 0.46 | 0.711 | 0.419 |
| observed T and GPCP, same code | 18.9 (14.1 %) | 14.1 (10.5 %) | 0.67 | 1.00 | 0.74 | 0.866 | 0.724 |
| Beck et al. 2018 | 28.0 (20.9 %) | 16.2 (12.1 %) | 1 | 1 | 1 | 1 | 1 |

- **More desert, and most of the added desert is in the right place.** Its area is above every run without the key (10.3–12.6), in both years. Observed temperature and rain through the same code give 18.9, so the T42 grid and the code alone miss a third of Beck's desert.
- **How much more, like with like:** means of several years 18.8 against 12.1, 10.3 and 11.3 (+55, +83 and +66 %); single years 19.8 and 18.7 against 12.6 and 10.6 (+48 to +87 %).
- **More desert in wrong places too:** BW where Beck has none is 2.4 million km² against 0.4, 0.2 and 0.2 (years 2–3, 4–6, 2–6), and for single years 1.9 and 2.6 against 0.5 and 0.6. In the mean of years 8–9 0.7 of it lies along the southern edge of the Sahara (0.2, 0.1, 0.1 without the key) and 0.6 in South America (0), the rest in small patches (split made after
  the result).
- Steppe hardly changes. The main class agrees on 0.75 to 0.76 of the land against 0.71 to 0.74; the row's limit (0.60) is met by all.

Share of the land that is BW / BS:
| | with the key 8–9 | without 2–3 | 4–6 | 2–6 | *single:* key 8 | key 9 | control 7 | `gate_view` 7 | observed T, GPCP | Beck |
|---|---|---|---|---|---|---|---|---|---|---|
| Sahara (70 cells) | 1.00 / 0 | 0.97 / 0.03 | 0.85 / 0.15 | 0.94 / 0.06 | 1.00 / 0 | 1.00 / 0 | 0.99 / 0.01 | 0.87 / 0.13 | 1.00 / 0 | 1.00 / 0 |
| Arabia (18) | 0.94 / 0.06 | 0.72 / 0.28 | 0.20 / 0.62 | 0.49 / 0.45 | 0.88 / 0.12 | 1.00 / 0 | 0.72 / 0.28 | 0.15 / 0.58 | 1.00 / 0 | 1.00 / 0 |
| central Asia (37) | 0.19 / 0.14 | 0 / 0.24 | 0 / 0.30 | 0 / 0.27 | 0.16 / 0.16 | 0.19 / 0.11 | 0.05 / 0.22 | 0 / 0.21 | 0.08 / 0.48 | 0.69 / 0.25 |
| Australia (28) | 0.15 / 0.85 | 0 / 0.78 | 0.11 / 0.89 | 0.03 / 0.93 | 0.75 / 0.25 | 0.04 / 0.57 | 0 / 0.78 | 0.18 / 0.67 | 0.57 / 0.43 | 1.00 / 0 |
| south-west US (14) | 0.42 / 0.44 | 0.27 / 0.22 | 0.13 / 0.29 | 0.13 / 0.29 | 0.27 / 0.59 | 0.57 / 0.22 | 0.06 / 0.51 | 0 / 0.20 | 0.06 / 0.59 | 0.49 / 0.44 |
| southern Africa (22) | 0.43 / 0.43 | 0.24 / 0.48 | 0.20 / 0.52 | 0.24 / 0.48 | 0.43 / 0.43 | 0.48 / 0.43 | 0.34 / 0.47 | 0.29 / 0.43 | 0.33 / 0.67 | 0.47 / 0.53 |

- Arabia, the south-west US, central Asia and southern Africa have more desert than without the key in both comparisons, means of several years and single years; the margin is smallest in the south-west US (0.42 against 0.27 in years 2–3) and southern Africa. **Australia says nothing:** its two years give 75 and 4 %. The regions have 14 to 70 cells and a year moves many of them.
- The two references differ in the south-west US (6 % against 49 % BW): the model's rain there is below GPCP, yet its classes are nearer to Beck.
- Central Asia stays mostly neither desert nor steppe (33 % of the land against 94 % in Beck).

**Sampling, found by a check:** the control year classified from every step and from 6-hourly maps differs in 124 cells of 2622, though every share in the table changes by less than 0.01 (steppe area by 0.2 million km²). The single years are therefore all from hourly maps (30 cells from every step); the means of several years are from 6-hourly maps, the only ones there are. The scorecard's own
loop gives the P5 numbers 0.756 (test), 0.725 (control), 0.708 (`gate_view`).

**2. Day-night range of the 2 m temperature: no change.** Model minus ISD, 35 stations, observed mean 10.34 K:
| | range | difference | median | below ISD | highest | lowest |
|---|---|---|---|---|---|---|
| with the key, years 8–9 | 7.31 | **−3.03** | −3.06 | 35 of 35 | −1.89 | +1.13 |
| control year 7 | 7.34 | **−3.00** | −3.46 | 35 of 35 | −2.04 | +0.96 |
| `gate_view` year 7 | 7.26 | **−3.08** (the known value) | −3.04 | 35 of 35 | −2.17 | +0.90 |

The test lies between the two years without the key, which differ by 0.08 K from each other. The 11 stations in cells of class B: −3.08 against −3.04 and −3.21; there the days are less cold by 0.6 and 0.9 K and the nights warmer by 0.7 and 0.8 K, so the range stays. P5 row: Sahara 12.3 K (12.2, 11.9), open tropical ocean 0.58 K in all.

**3. Maps** `docs/figures/P7/rain_evap_koppen.png` (opened): left all classes, right desert and steppe with the six boxes. From top to bottom: with the key, years 8–9; without, years 2–3 (also a mean of two years, the fair comparison); the control year alone (one year, not to be compared with the first row); Beck. Against years 2–3 the desert fills Arabia, reaches
further south from the Sahara than observed, and grows in the south-west US, east of the Caspian Sea and in southern Africa; a strip in South America is not in Beck. Australia is mostly steppe with and without the key, with some more desert at its edges with it. The deserts of inner Asia from the Aral Sea to the Gobi are mostly missing in all model rows, and the interior of North America is too wet.
(Corrected after the code review: the first version compared the two-year mean with the single control year, which the plan above rules out.)

![Köppen classes with and without evaporation of falling rain](figures/P7/rain_evap_koppen.png)

**What these records cannot say.** The test has two years, the control one; prescribed sea surface; nothing was retuned with the key on. Köppen classes have sharp limits, so a small change of rain can move a whole cell.

**In plain language.** With evaporating rain the model Earth has between about one half and nine tenths more desert, depending on which years are compared; that is closer to the real amount, and most of the new desert is where deserts are. Some is not: the Sahara reaches a little too far south. Inner Asia's deserts are still missing. The difference between day and night does not change: it is still about 3 degrees too small.

## 2026-12-23 (9) — P7: evaporation of falling rain with air density, diffusion and heat conduction, a second form, off by default; three years prepared (question 146) (branch `rain-evap-general`, worktree `tcm-wt-maps`; stops at the checkpoint before the run)
(Entry number (9): (7) and (8) are the coordinator's.)

Order: owner's decision of 2026-12-23 on question 146 (entry (8), PR #155). Off by default, no constant adjusted, rule, limits, control and length of "Question 142 (ii)" unchanged.

### Sources
| source | opened? | used for |
|---|---|---|
| IFS documentation Cy41r2, part IV (local copy; pages looked at as images) | yes | everything: pp. 96–97, 104–107 |
| Abel and Boutle (2012), doi:10.1002/qj.1949 | **no** (closed access, refused) | nothing; only as cited by ECMWF |
| IFS documentation Cy47r1, Cy49r1, Cy50r1, part IV | yes (public) | same equations; from Cy47r1 (p. 111) rain itself falls with the mass-weighted speed of the same drops (Cy49r1 eq. 7.45, p. 123) |
| ECMWF's published cloud code, `dwarf-p-cloudsc` (Apache 2.0) | yes | values the documentation does not print (K_a, μ, p_0) and a check of a misprint |

### Every constant
| constant | value | source | kind |
|---|---|---|---|
| ventilation | 0.78, 0.31 | eq. 7.72, p. 106 | general, measured in air |
| Schmidt number | 0.6 | p. 106 | property of air |
| diffusivity × pressure | 2.21 Pa m² s⁻¹ | p. 106 | vapour in air near 0 °C; no temperature dependence is printed |
| heat conductivity, viscosity at 273 K, and their change with temperature | 0.024 W m⁻¹ K⁻¹, 1.717e-5 kg m⁻¹ s⁻¹, (T/273)^1.5 · 393/(T + 120) | **not printed**; ECMWF's code | property of air |
| drop sizes n_a, n_b | 0.22, 2.2 | table 7.1, p. 97 (Abel and Boutle) | **Earth fit** |
| drop mass | π/6 × density of the liquid, 3 | table 7.2 (density left out there) | geometry |
| fall speed c, d; reference density | 386.8, 0.67; 1 kg m⁻³ | table 7.3, eq. 7.20 | **Earth fit** |
| snow α_1, α_2, α_3 (Kessler) | 5.44e-4, 5.09e-3, 0.5777 | p. 106 | **Earth fit** |
| p_0 of the snow form | surface pressure | not printed; ECMWF's code | convention of that fit |
| least precipitation fraction | 0.1 | p. 105 | **Earth choice** (weather model's cells) |
| humidity above which nothing evaporates | 0.7 + 0.3 × share of the clear part that is rained on | eq. 7.77 | **Earth choice** |

- **Fall speed:** contains the air density (ρ^−½), **not gravity**. Drop sizes do not know gravity either.
- **Gas:** density, heat capacity and saturation humidity follow the planet's gas. Diffusivity, conductivity, viscosity and Schmidt number are those of air whatever the gas.
- **Another condensate:** latent heat, gas constant, saturation curve and liquid density enter by its own values; drop sizes and fall speed are those of water. Not supported by the source.
- **Snow is not treated by the drop physics in the source:** p. 107 uses Kessler's rain formula with the deficit to ice. Built so. Snow stays an Earth fit, and with p_0 the surface pressure its loss hardly depends on the thickness of the atmosphere.

### Can a flux of rain drive the equations without a closure of our own? **Yes**
The source carries rain water, we have only the flux. With the source's own drop numbers, masses and fall speeds the flux is an integral over the drops, and it fixes the one unknown, the slope Λ. No constant is added. ECMWF uses the same mean fall speed since Cy47r1. Cy41r2 itself lets rain fall at 4 m/s for numerical
reasons (p. 104); with that the rate would be 2 to 9 % lower at 0.9 to 86 mm/day (285 K, 900 hPa).

**For the coordinator to check: eq. 7.76 cannot be used as printed.** Its first term has Γ(2 − 2.2)/Λ², which is negative (weak rain would grow in dry air), and 1/ρ appears twice (also in 7.75). The same print stands in Cy47r1 to Cy50r1. Built instead: the integral of the printed eqs. 7.71–7.74 over the printed drops
(7.14–7.20), which gives Γ(2) Λ^0.2 and one 1/ρ; a test does the integral numerically. ECMWF's code has the same first term. Elsewhere that code differs from its documentation (a factor 0.5 on the rate, no 1/ρ, density exponent 0.4, a mass six times larger in Λ, a limit at 80 % humidity); **not used**, because the order is the
documentation's equations. So this form evaporates about twice what ECMWF's own code would from the factor 0.5 alone.

**Our readings, where the page leaves a choice:** precipitation starts with the cloud fraction of the layer where it forms (at least 0.1); the humidity of the cell drives rain, that of its clear part drives snow; rain and snow share the room below the limit; the cloud is that of the previous step, as in the first form.
**A difference to the first form:** the source spreads rain over a fraction of the cell. This matters much, because the loss changes only with about the 0.26th power of the rain rate.

### Built
- `[condensation] reevaporation_form = "cam3"` (default) or `"ifs_cy41r2"`, read only with `reevaporation = true` (refused otherwise). `physics/rain_evaporation_ifs.rs` with the equations and constants; the fall, the latent heats and the budgets are those of the first form. Large-scale rain and snow only.
- Column tests (9 new for the form, 1 for the key): rate against the numerical integral over drops (1e-5) at 255 to 320 K and 0.1 to 10 bar; layers and snow by hand (1e-9); water and energy over 48 columns (0.1, 1, 10 bar; 9.8 and 3.7 m s⁻²; 255 to 320 K; with and without convective rain): worst **6e-19 kg m⁻² s⁻¹** and **7e-10 W m⁻²**
  (limits 1e-9 and 1e-6); never above saturation (1e-9), never more than falls, no negative water, for rain from 1e-12 to 100 kg m⁻² s⁻¹; saturated air, full cloud, air above the limit and no rain change nothing, bitwise.
- Step size: two hours of strong rain at steps of 3600, 1800, 900, 450, 112.5 s evaporate 5.94, 6.11, 6.09, 6.05, 6.02 kg/m².
- **Found on the way, not changed:** the first form's bound is a tangent. In air so thin and hot that the vapour pressure passes half the air pressure the saturation curve is capped, and the tangent fails: at 0.1 bar and 310 K, with an unphysical rain of 100 kg m⁻² s⁻¹, a layer ended far above saturation. At 1 and 10 bar it held in all
  cases tried. The second form checks the result and halves the interval. The first form must stay bitwise, so it is left.

### Beside the first form: share of a steady rain lost on the way down (σ 0.35 to the ground, air of one temperature at 80 % humidity, cloud over the whole cell; first / second form)
| T, g | rain [mm/day] | 0.1 bar | 1 bar | 10 bar |
|---|---|---|---|---|
| 285 K, 9.8 | 10 | 0.16 / 1.00 | 0.99 / 1.00 | 1.00 / 1.00 |
| 285 K, 9.8 | 100 | 0.05 / 1.00 | 0.47 / 0.71 | 1.00 / 0.74 |
| 285 K, 3.7 | 100 | 0.14 / 1.00 | 0.94 / 1.00 | 1.00 / 1.00 |
| 285 K, 9.8 | 2592 (to see the trend) | 0.01 / 0.36 | 0.10 / 0.38 | 0.79 / 0.33 |
| 255 K (snow), 9.8 | 100 | 0.05 / 0.46 | 0.47 / 0.45 | 1.00 / 0.45 |

With pressure the second form hardly changes, as expected from Loftus and Wordsworth (2021); the first changes in proportion to the air's mass. In one layer (285 K, 900 hPa, 50 % humidity) the second form's rate is 37, 14 and 6 times the first's at 0.9, 8.6 and 86 mm/day over the raining part: the first form's constant has the cell's rain-free part in it.

### The expected loss, committed before any 3-D run with the scheme: **87 % of the large-scale rain of the driest class below 60° evaporates on its way down** (first form: 57 % expected, 51 % measured)
Method unchanged (`tools/rain_evap_general.py offline` calls the pair's own code with the second form): 0.870 ± 0.010 (sampling only). Sahara 97, dry class below 60° 75, wetter land 67, all land **68** (first form 33). The air does not take up the vapour here, so these are upper-side numbers, not the drop to expect at the ground.
For the weight of the raining fraction: 60 % if rain always covered a tenth of the cell, 92 % if always all of it. These two are not proposals.
**What that means for the run:** twice the first form's loss over all land. The class may well pass the rain limit and the deserts already too dry with the first form (Sahara, south-west US) get drier still. The first form raised the humidity by +0.017 (limit +0.024); more evaporation may raise it further. This is expectation, not measurement.

### The three years, prepared and **not started**
- `cases/bench/q146/gate_rainevap_ifs_t42.toml`: the q142 case with one more key, `reevaporation_form = "ifs_cy41r2"`, and texts.
- `out/q146/years.sh` (4 threads, nice 10, limit 16 h; refuses if the checksum or an existing run folder is in the way), binary `out/q146/bin/toyclim_q146`. Scoring: `tools/rain_evap_general.py score out/q146/years`, which calls the pair's unchanged rule and writes its own files.

### Smoke run (5 days, T42, 4 threads; frozen binary `toyclim_q146`, commit da72cfa, sha256 edaa6375…; runs `out/q146/s_*`, not in git; after the expected loss was committed)
- **Key off: the control's path, bitwise.** Against the binary of the control year (`toyclim_q141`) and that of the finished pair: 749 common files, among them state and restart; three JSON files differ, by the git hash and by an `end_day` line in the budgets that main has added since (with one new file, `heat_ps.npy`). The control
  year's own snapshot of day 2195 (27 fields) is identical too.
- **First form on: bitwise as the finished pair's binary**, with the same three exceptions.
- Second form on: exit 0, no warnings, largest spectral Courant number 0.56 (off 0.57), vertical 0.34 (off 0.36). Atmosphere energy closure −0.016 W/m² (off −0.013), water −2e-4 mm/day (off −3e-4). Budgets close to 2e-17 K/s and 2e-22 s⁻¹; the evaporation term is nowhere negative; heat taken 2.55e6 J per kg. Humidity nowhere negative.
- For information, not climate (global, mm/day; off, first, second form): large-scale formed 2.74, 2.65, 2.59; evaporated 0, 0.61, **1.39**; convective 0.48, 0.97, **1.73**. Convective rain, which does not evaporate, grows again.
- 18.6 s per day (off 18.3, first form 19.6): three years about 6 h on a machine as free as now, 9 h as the finished run had it.
- Checks: `scripts/check` OK (518 passed, 0 failed, 44 ignored and not run); `tools/test_rain_evap_general.py` and `test_rain_evap_pair.py` pass. The scorer called on the finished run returns its known numbers. Two separate codes (Rust and Python) agree to 1e-5 on one mixed column. The code review came later, see below.

### Code review during the run (high; Rust and Python), after the coordinator's rulings on 144 and 145
Four findings. The first two could change the running result; ruled by the coordinator (entry (10)): the run goes on, neither is changed, also not after the result. Sizes offline from the control year, before any result of the three years:

| expected loss of large-scale rain | driest class below 60° | all land |
|---|---|---|
| as built and running | 0.870 | 0.677 |
| (1) humidity of the clear part drives rain, in place of the cell's | 0.871 | 0.679 |
| (2) rain that forms where the previous step had no cloud starts on the whole cell, in place of a tenth | 0.902 | 0.794 |
| (1), and the whole cell wherever rain forms | 0.905 | 0.806 |

- **(2) is the one that counts, as an uncertainty of the coming result:** the print has the tenth where there is no cloud above (p. 105), but this model forms large-scale rain only in a saturated cell. The scheme may evaporate too little, mostly outside the driest class. Probably an upper estimate: offline 22 % of the class's rain (24 % over land) forms at
  cloud 0, but there rain is placed by monthly profiles against the cloud of a snapshot. The model's own share is not measured.
- (3), repaired: with `saturation = "liquid"` the vapour pressure followed another relation than the model's saturation humidity. (4), repaired: where the saturation curve is capped (vapour pressure above half the air pressure) the threshold humidity was passed. Each has a column test that failed before the repair. Neither case occurs in the Earth run.
- The form is now refused at load without the diagnostic cloud scheme: every rain would fall on a tenth of the cell.
- **The repairs do not touch the Earth case:** five days with the repaired code (built into `target`, runs `out/q146/after/s_*`) against the frozen binary's, second form on and key off: 750 of 750 files compared each, only the git hash in `meta.json` differs. So the running three years are what the repaired code would give.
- Checks after merging main (#155): `scripts/check` OK (520 passed, 0 failed, 44 ignored and not run); both self-tests of the tools pass.

### Not done, not known
- Abel and Boutle's paper was not read; whether its own evaporation equation agrees with ECMWF's print is not known.
- No exoplanet run. The form is not tested for gases other than air: its four gas properties do not change.
- No default, criterion, SPEC.md, docs/tuning.md or rule changed; nothing tuned. No figure made.

### Questions for the coordinator (both ruled yes on 2026-12-23, entry (10); the three years were started at 17:31)
- **144.** Is the integral of the printed equations accepted in place of the misprinted eq. 7.76? Without it the form cannot run at all as printed. Recommended: yes.
- **145.** May the three years start? The expected loss is high and could be read as a reason to change something first; the order forbids that, and nothing was changed after it was seen.

### In plain language
The first rule for drying rain was a single number fitted on Earth. The new one follows the drops: how big they are, how fast they fall in air of a given density, how quickly vapour and heat move around them. It should hold in thin and thick air. It is not free of Earth: drop sizes, fall speed and the whole treatment of snow are
still measured on Earth, gravity is not in it, and the gas is taken to be air. It dries rain much faster than the first rule: from the saved year we expect most desert rain never to reach the ground, and twice as much loss over all land. Three model years will show what the climate makes of it.

## 2026-12-24 — P7: evaporation of falling rain, second form (drops), result of the three years: "Moved, not removed" (question 146) (branch `rain-evap-general`, worktree `tcm-wt-maps`)

Run `out/q146/years` (T42, model years 7–9, year 7 discarded; frozen binary of da72cfa; not in git): exit 0 on 2026-12-24, 00:25, 6 h 54 min, no warnings, largest spectral Courant number 0.80, largest vertical 0.43. Rule ("Question 142 (ii)"), limits, control and scorer (`tools/rain_evap_general.py`, unchanged since before the run) as fixed. One run; nothing changed after it.
The key stays off.

### Verdict by the rule: **"Moved, not removed"** — "the rain meets that limit but the humidity rises by more. Not a repair."
| driest class below 60° | control of the rule | first form | **second form** | limit |
|---|---|---|---|---|
| rain, 6-hourly means [mm/yr] | 349 | 181 | **232.7** (every step 232.1; years 216, 248) | ≤ 233 |
| share of the excess over GPCP (116) that goes | – | 0.72 | **0.50 ± 0.11** | ≥ 0.5 |
| column humidity on rainless days (24 h) | 0.328 | 0.345 (+0.017) | **0.379, +0.051** (years 0.375, 0.384) | rise ≤ 0.024 |
| verdict | | Main cause | **Moved, not removed** | |

- **The rain limit is met by 0.3 mm/yr, with an expected chance error of 25.** Half a millimetre more would have read "Contributes". So which of these two words applies is chance; **that it is not "Main cause" is not**: the humidity is over its limit by 0.027, in both years.
- The two forms get different verdicts; by entry "2026-12-23 (10)" both stand and the choice belongs to the owner's tuning decision.

### Expected before the run and found
| share of large-scale rain lost on its way | expected | found | first form: expected, found |
|---|---|---|---|
| driest class below 60° | 0.87 | **0.80** | 0.57, 0.51 |
| all land | 0.68 | **0.58** | 0.33, 0.25 |

- **The loss itself came out below the expectation**, by 7 and 10 points, as for the first form (6 and 8): the estimate leaves the air unchanged, in the run it becomes damper.
- **Where the expectation failed: more loss did not give drier deserts.** The entry before the run expected the Sahara and the south-west US to get drier still; both got **wetter** than with the first form (57 against 37, 241 against 165 mm/yr). The driest class as a whole gets 233 against 181. What dried instead are Australia and southern Africa, which the entry did not name.
- The reason is visible in the kinds of rain: the evaporated water comes back as **convective rain, which does not evaporate in the scheme**. More convective rain and more humidity were listed as risks before the run; their size was not estimated.

### Kind of rain at the ground [mm/yr, every step]: control, first form, second form
| | large-scale formed | large-scale at the ground | convective |
|---|---|---|---|
| driest below 60° | 287, 284, 341 | 287, 138, **69** | 27, 43, **163** |
| Arabia | 271, 222, 403 | 271, 92, 71 | 17, 46, **423** |
| all land | 801, 759, 693 | 801, 569, 294 | 294, 430, 610 |
| globe | 1056, 998, 925 | 1056, 760, 411 | 186, 382, **693** |

Convective rain is now 63 % of all rain (control 15, first form 33 %) and 70 % in the driest class (control 9, first form 24 %). Global rain 3.028 mm/day (3.398, 3.128; limit 3.4 met).

### Regions, and the record |ln(rain/GPCP)| of entry "2026-12-23 (12)" (no limit, no weight in the verdict; smaller is nearer to the observed rain; 6-hourly means)
| | rain [mm/yr]: control, first, second | GPCP | abs. ln: control, first, **second** | single years, second form | seven years without the key |
|---|---|---|---|---|---|
| **driest below 60°** | 316, 181, 233 | 116 | 1.00, 0.44, **0.69** | 216, 248 | 313–395 |
| **all land** | 1096, 1002, 906 | 769 | 0.35, 0.26, **0.16** | 904, 904 | 1094–1145 |
| dry below 60° | 691, 581, 518 | 380 | 0.60, 0.42, 0.31 | 518, 515 | 659–827 |
| rest of the land | 1604, 1500, 1334 | 1182 | 0.30, 0.24, 0.12 | 1334, 1328 | 1596–1655 |
| Sahara | 172, 37, 57 | 55 | 1.15, 0.38, 0.04 | 27, 84 | 172–270 |
| Arabia | 288, 143, **510** | 93 | 1.13, 0.43, **1.70** | 572, 415 | 259–548 |
| central Asia | 576, 443, 410 | 291 | 0.68, 0.42, 0.34 | 362, 455 | 515–633 |
| Australia | 533, 380, **180** | 314 | 0.53, 0.19, **0.56** | 228, 127 | 258–887 |
| south-west US | 362, 165, 241 | 307 | 0.16, 0.62, 0.24 | 278, 191 | 277–555 |
| southern Africa | 489, 381, **161** | 395 | 0.21, 0.04, **0.89** | 195, 114 | 478–766 |

(The control column is year 7. The control of the rule, the seven-year mean 349, gives 1.10 for the driest class. The last column mixes 5-daily snapshot means of six years with the 6-hourly year 7. Single years are from every step.)
**Worse than the control year:** Arabia, Australia, southern Africa, south-west US. **Worse than the first form:** the driest class, Arabia, Australia, southern Africa.
- **Arabia** (18 cells) gets 5.5 times GPCP. Against the seven years without the key it is not unusual (259–548), so it is "not repaired" rather than shown to be worse; against the first form (115 and 161 in its two years) it clearly is.
- **Australia and southern Africa are now too dry**, below every year without the key: 0.57 and 0.41 times GPCP.
- **Better than both:** the Sahara (57 against 55, but 27 and 84 in the two years, so the match is luck), central Asia, all land and the wetter classes.

### India (10–25° N, 70–90° E) [mm/day]
| | June–August | December–February | difference (P5 row) | South Asia, June–August |
|---|---|---|---|---|
| control | 12.5 | 2.1 | 10.4 | 10.8 |
| first form | 24.3 | 2.9 | 21.4 | 11.5 |
| **second form** | **18.6** | 2.0 | **16.6** | 10.2 |
| GPCP | 8.8 | 0.6 | 8.2 | 6.7 |

Less wrong than the first form, more than the control: 2.1 times GPCP in summer. The kind has turned over: of the difference, convective rain now brings 13 to 15 mm/day (control 1.3, first form 5 to 7). From every step the difference is 15.5, from the 6-hourly maps 16.6: the 6-hourly sampling overstates it here.

### P5 rain rows and energy rows, control | first | second: **all pass in all three**
| | control | first | second |
|---|---|---|---|
| zonal correlation (≥ 0.85) | 0.885 | 0.901 | **0.871** |
| tropical peak [mm/day] | 6.97 | 6.17 | 5.79 |
| subtropical minima north, south [mm/day] (< 2.5) | 2.32, 2.21 | 1.95, 1.87 | 1.98, 1.73 |
| map correlation (≥ 0.60) | 0.764 | 0.784 | 0.767 |
| monsoon [mm/day] (≥ 3, no upper limit) | 10.42 | 21.38 | 16.61 |
| G (≤ 2) | 1.73 | 1.56 | 1.65 |
| albedo | 0.284 | 0.296 | 0.296 |
| OLR; net at the top [W/m²] | 240.6; +3.05 | 236.8; +2.88 | 237.5; **+2.13** |
| cloud effect shortwave; longwave [W/m²] | −45.6; +23.2 | −49.7; +25.6 | −49.6; +25.0 |
| cloud cover | 0.566 | 0.583 | 0.573 |

Zonal correlation is the only one of these rows that is lower than in the control; it passes by 0.02. Closure: water 2.5e-6 mm/day, energy 0.017 W/m². Temperature near the surface over the driest class +0.9 K against the control (first form +0.7), globe −0.2 K (sea surface prescribed).
Tropical belt: maximum at 6.8° N (control 7.2, first 6.6), centroid 1.84° N (1.69, 1.57).

### Desert area and climate classes (Beck et al. 2018; 133.8 million km²)
| | desert [million km²] | of Beck's desert found | model desert that is right | desert in the wrong place | main class | all 30 |
|---|---|---|---|---|---|---|
| **second form, years 8–9** | **22.4** | **0.66** | 0.83 | **3.9** | 0.752 | 0.505 |
| first form, years 8–9 | 18.8 | 0.59 | 0.87 | 2.4 | 0.756 | 0.483 |
| without, years 2–3; 2–6 | 12.1; 11.3 | 0.42; 0.40 | 0.97; 0.99 | 0.4; 0.2 | 0.738; 0.734 | 0.455; 0.469 |
| *single:* second form, 8; 9 | 22.3; 23.0 | 0.65; 0.64 | 0.82; 0.78 | 3.9; 5.1 | 0.742; 0.749 | 0.486; 0.473 |
| *single:* control year 7 | 12.6 | 0.43 | 0.96 | 0.5 | 0.724 | 0.429 |
| Beck | 28.0 | 1 | 1 | 0 | 1 | 1 |

Share of the land that is desert, second / first / without (years 2–3) / Beck: Sahara 0.99 / 1.00 / 0.97 / 1.00; **Arabia 0.61 / 0.94 / 0.72 / 1.00**; central Asia 0.27 / 0.19 / 0 / 0.69; **Australia 0.96 / 0.15 / 0 / 1.00**; south-west US 0.27 / 0.42 / 0.27 / 0.49; **southern Africa 0.91 / 0.43 / 0.24 / 0.47**.
By class Australia looks best with the second form, because Beck has desert there; by rain it is too dry. Both are true.

**Figure** `docs/figures/P7/rain_evap_forms_koppen.png` (opened): left all classes, right desert (red) and steppe (orange) with the six boxes; from top to bottom second form, first form, without (years 2–3, also a two-year mean), Beck. With the second form central Australia and nearly all of southern Africa are red, the latter
far more than in Beck; the southern edge of the Sahara lies further north than with the first form and closer to Beck; a gap opens in Arabia; a false desert strip in South America stays; inner Asia east of the Aral Sea is still not desert.

![Climate classes with the two forms of rain evaporation](figures/P7/rain_evap_forms_koppen.png)

### Not known
- **Whether three years are enough.** Two scored years per form. Between single years without the key the driest class varies by 24 to 32 mm/yr (standard deviation; the first without, the second with sampling error), so the difference between the two forms, 52 mm/yr, is about two standard errors. All land: 19, so its 96 mm/yr is firm. **Single regions are not firm:** standard deviations of 34
  (Sahara), 47 (central Asia), 89 (south-west US), 112 (Arabia), 114 (southern Africa) and 213 mm/yr (Australia); in the seven years without the key. The noise with a form on is not known, only its two years.
- **Uncertain in the form, all written down before the run and not taken up now:** ECMWF's own code halves the rate without saying so (this run may evaporate twice as fast as theirs); rain without cloud above starts on 10 % of the cell, where a full cell would mean more loss (expected 0.90 for the driest class, 0.79 for all land); drop sizes, fall speed and snow are Earth fits. In which direction any
  of them would move the verdict is not measured.
- **What is behind the convective rain** (the vapour left low down, or the missing evaporation of convective rain) is not measured. Prescribed sea surface; nothing retuned with the key on.

### Done and not done
Records: `tools/rain_evap_forms.py` (new, only reads the runs), printout `out/q146/forms.txt`, score `out/q146/score.txt`. No second run, no constant, default, criterion, SPEC.md or docs/tuning.md changed. Day–night range not repeated (not ordered).

**Before the pull request:** code review (medium), one finding, repaired: in very thin air just below freezing (268 K, 825 Pa) only the curve over liquid is capped, and the threshold humidity was passed (0.93 instead of 0.73); the new column test failed before the repair. The branch acts only where the vapour pressure at saturation passes half the air pressure. That is not
expected where rain falls on Earth, but it was **not** shown by a new 5-day run (no model run was allowed); the bitwise proof of entry "2026-12-23 (9)" is for the code before this repair. With the key off the scheme is not in the list, so nothing changes there. `scripts/check` OK (521 passed, 0 failed, 44 ignored), self-tests of the four rain tools pass.

### In plain language
We tried the more physical rule for drying falling rain. It dries the rain more than the first rule did, a little less than we had estimated. But the water does not disappear: the air gets damper and gives it back as thunderstorm-like rain, which in this model does not dry on its way down. So the driest land gets less rain than before, but more than with the simple rule, and the air there is too damp.
By the rule fixed beforehand the fault was moved, not removed. Over all land the amount of rain is the best so far; Arabia is far too wet, and Australia and southern Africa are now too dry.

## 2026-12-24 (20) — Why the gate Earth's surface gives so little sensible heat (branch `surface-heat-split`; saved data only, nothing repaired)

Plan with its limits: `docs/plans/surface-heat-split.md` (committed before the numbers; the reference of part B was fixed after part A and before its values were opened). Tool: `tools/surface_heat_split.py`; data under `out/surface-heat/` (not committed).

### Where the heat is missing (measured; W m⁻², gate year 7)
| class | share of the globe | sensible | latent | adds to the global sensible |
|---|---|---|---|---|
| ice-free sea | 0.559 | 2.90 | 121.5 | 1.62 |
| sea with ice | 0.052 | −2.45 | 19.3 | −0.13 |
| land (land fraction ≥ 0.99) | 0.208 | 13.97 | 56.5 | 2.90 |
| coast (mixed cells, not split) | 0.182 | 9.48 | 97.5 | 1.73 |

Global 6.12 and 98.38. With coast cells shared by their land fraction: land 13.1 / 63.7, water 3.4 / 112.0.

### A. Sea: the exchange law
- **From the code:** over open water heat and vapour get the same coefficient (`surface_flux.rs`, `z₀h = z₀m`), so the ratio H/LE is set by the air's state alone; the law sets only the size of both.
- **Closure:** the model's law, rebuilt outside the model from the saved hourly 2 m / 10 m state, gives 2.8 against the saved 2.8 (heat) and 117.4 against 122.7 (vapour, −4.3 %), 60° S–60° N; limits 1 W m⁻² and 5 %, met. In 60–40° S it is 5.6 % low for vapour.
- **Published laws on the same state** (60° S–60° N): heat 8.5 (CAM 3.0, NCAR/TN-464 §4.10.2) and 6.4 (COARE 3.5, sea surface taken as skin; 4.3 with the cool skin computed); vapour 123.3 and 116.9. **The model's vapour flux is reproduced, its heat flux is 3.6–5.7 lower than the published laws give.**
- **Where:** in stable air (23 % of the time, 60 % in 60–40° S), where the sea takes heat from the air. Stable part of the mean: model −8.3, CAM 3.0 −3.4, COARE −5.6; unstable part 11.0, 11.8, 12.0. Putting the CAM 3.0 roughness for heat (Large & Pond) into the model's law moves the stable part from −8.3 to −4.1; putting its stability functions in moves it only to −7.7. So the ingredient is `z₀h = z₀m`: the roughness of the waves is also used for heat, and in strong wind that carries too much heat down.

### Code read against its sources (step 2; nothing changed)
No coding error found. Differences by design:
1. Ocean `z₀h = z₀m` from Charnock (SPEC.md §9.4.2). CAM 3.0: 2.2e-9 m stable, 4.9e-5 m unstable, vapour 9.5e-5 m. COARE 3.5: min(1.6e-4, 5.8e-5/Rr^0.72). Neither grows with the waves.
2. Louis' stable function never reaches zero (long tail); CAM 3.0 uses 1 + 5ζ. Small here (−8.3 → −7.7).
3. Louis (1979) divides the heat coefficient by R = 0.74; the model does not (stated in the module doc). Louis' paper is behind Springer, **not opened this time**; the constants were not checked again.
4. The prescribed bulk sea surface temperature is used as the skin; COARE's cool skin would lower heat by 2.1 and vapour by 6.4.
5. Constant gustiness 1 m s⁻¹; COARE ties it to convection.
6. Vapour: 0.98 for salt, as in COARE. Same in the published laws here.
7. Land: Manabe (1969), opened: β = W/(0.75 W_FC), W_FC = 15 cm, eqs. 19–20, transcribed correctly. There is no resistance of leaves or soil: β = 1 already at three quarters of the bucket.

### B. Sea: the state of the air beside ship observations
NOCS v2.0 (Berry & Kent; ICOADS ships, bias corrected, 10 m, 1997–2006), same cells, same height. Bias errors in its files: air ± 0.2 K, sea ± 0.19 K, humidity ± 0.2 g/kg, wind ± 0.2 m s⁻¹.

| year mean, 10 m; model / NOCS | sea − air [K] | q_s − q [g/kg] | wind [m s⁻¹] | sensible | latent |
|---|---|---|---|---|---|
| 60° S–60° N | 0.90 / 1.13 | 4.67 / 3.73 | 7.3 / 7.8 | 2.8 / 10.8 | 122.7 / 105.7 |
| 40° S–60° N | 1.23 / 1.20 | 5.37 / 4.33 | 6.8 / 7.4 | 8.1 / 11.2 | 131.7 / 120.1 |
| 20° S–20° N | 1.17 / 1.20 | 6.37 / 5.06 | 6.5 / 6.9 | 7.1 / 9.8 | 143.3 / 133.0 |
| **60–40° S** | **−0.46 / 0.81** | 1.83 / 1.29 | 9.6 / 9.4 | **−18.8 / 9.0** | 85.8 / 47.1 |
| **40–60° N** | **0.33 / 0.90** | 2.10 / 1.61 | 8.3 / 9.1 | **−0.3 / 12.2** | 87.8 / 59.5 |

- **The air over the sea is too dry**, by 0.9 g/kg at 10 m, at every latitude; four times the bias error. Raw ICOADS agrees in sign (0.7 at 10 m). With the observed air the same sea would give 19 W m⁻² less vapour.
- **The air is too warm over the storm-track seas of both hemispheres**: warmer than the water south of 42° S, where ships find it 0.8 K colder. Elsewhere the temperature difference is right on the mean (too large near 25°, right at the equator). The two references differ by 0.4 K from each other (raw ICOADS 0.71 over 60° S–60° N), so outside the storm tracks nothing can be said.
- **Terms of the sea gap, 8.0 W m⁻² against NOCS (60° S–60° N):** law +4.7 ± 1.1 (58 %), state +3.6 ± 3.2 (45 %, error 5–85 %). **By the plan's rule: undecided**, because the state's error covers both limits. The law term is outside its error, the state term just barely.
- **The gap is regional:** 60–40° S alone makes 3.0 of the 4.4 W m⁻² (global mean) that the open sea lacks against NOCS. There the ships are few: 24 of 10 602 cell–months carry the good quality flag. In the well-flagged cells (nearly all north of 40° S) the gap is 4.1, law +3.4, state +1.1 ± 3.2.
- Not observations, for orientation: NCEP/NCAR reanalysis has 12.2 and 105.1 over the same sea.
- The terms are offline: a law that takes less heat out of the air leaves the air warmer, so a repaired law would close less than 4.7.

Figure `docs/figures/surface_heat_sea.png` (opened): by latitude, the model's sea–air temperature difference falls below zero in 42–60° S and 44–50° N where both ship sets stay positive; its humidity difference lies above both everywhere; its sensible heat follows; the published laws on the model's state halve the dip but do not remove it.

### C. Land: evaporation and the soil
Reference: evaporation FLUXCOM X-BASE 2003–2012 (Nelson et al. 2024, opened; tower fluxes spread by machine learning, CC BY 4.0), capped by GPCP rain because the paper itself says it evaporates more than the rain in deserts; net radiation CERES EBAF Ed4.1; sensible heat is the remainder. 1309 pure land cells without Antarctica, 0.186 of the globe. Independent check: L'Ecuyer et al. (2015, opened), Table 4, continents without Antarctica: sensible 43 ± 7, latent 42.

| year, model / reference | R_n | latent | sensible | rain (as heat) | evaporative fraction |
|---|---|---|---|---|---|
| all land | 82 / 87 | 63 / 39 | **19.5 / 48.3** | 90 / 62 | **0.76 / 0.44** |
| north of 50° N | 34 / 46 | 55 / 22 | **−21 / 24** | 79 / 45 | **1.62 / 0.47** |
| Europe | 57 / 64 | 76 / 37 | −19 / 27 | 95 / 69 | 1.32 / 0.57 |
| eastern US | 89 / 98 | 90 / 55 | −2 / 43 | 107 / 98 | 1.02 / 0.56 |
| India | 116 / 112 | 94 / 57 | 22 / 56 | 149 / 83 | 0.81 / 0.50 |
| Amazon | 115 / 145 | 97 / 95 | 19 / 50 | 163 / 196 | 0.84 / 0.65 |
| Sahara | 92 / 55 | 18 / 3 | 74 / 52 | 19 / 3 | 0.20 / 0.06 |
| Australia | 99 / 99 | 34 / 21 | 65 / 78 | 35 / 24 | 0.35 / 0.21 |

- **Too evaporative by the plan's rule:** fraction +0.32 (limit 0.10); +0.27 against L'Ecuyer. Of it the model's own excess rain explains +0.06, the scheme +0.24 (80 %; limit two thirds): **scheme**. The 29 W m⁻² of missing sensible heat are 27.7 partition and 1.1 net radiation.
- **Wet land is wrong, dry land is right:** where net radiation is more than about 3 times the rain's heat the model lies on the reference's curve; there the excess is all rain (Sahara, southern Africa). Wetter than that it rises above it, and past 1 where the reference stays below 0.65.
- **Season:** the excess is in spring. Europe in April 130 against 38, boreal Asia in May 99 against 29; in July–August Europe is right or below (67 / 86), because its soil is then empty (β 0.2). The bucket evaporates like open water as soon as it is three quarters full: nothing stands for dormant plants, leaf pores or a drying top layer.
- **North of 50° N the surface takes heat from the air** in 81 % of the cell–months, in winter always. That is the same sign as over the storm-track seas (part B). "Scheme" here means everything that is not rain: how much is the missing resistance and how much the warm air that feeds it is **not separated**.
- Against a published wet-surface rate (Priestley & Taylor 1972, opened, α = 1.26, times the model's own β): the model evaporates 62, the formula 35.
- Limits of the reference: X-BASE is not corrected for the towers' missing energy (makes its latent low, the remainder high); little snow evaporation in winter; monthly values contain ground heat and are only shown.
- **Soil wetness:** SoMo.ml layer 10–30 cm (O & Orth; three years, 2003, 2007, 2011; its paper not opened, no licence stated on its page). Only the season can be compared. Correlation of the twelve months: Europe 0.93, Amazon 0.89, southern Africa 0.89, SW US 0.86, India 0.85, central Asia 0.82, eastern US 0.60; none in Congo, Australia, the deserts and the boreal boxes. Whether the soil is too wet in absolute terms: **not known**.

Figure `docs/figures/surface_heat_land.png` (opened): left, model and reference curves meet beyond a dryness of 3 and part below it, many wet cells above 1; right, all 13 regions lie above the reference, the four of the northern middle and high latitudes past 1.

### The two runs with evaporation of falling rain (years 8–9)
| | gate | first form (q142) | second form (q146) | reference |
|---|---|---|---|---|
| sensible, sea 60° S–60° N | 2.8 | 6.7 | 10.4 | 10.8 (NOCS) |
| sea − air at 10 m [K] | 0.90 | 1.18 | 1.36 | 1.13 |
| the same, 60–40° S | −0.46 | −0.10 | 0.35 | 0.81 |
| q_s − q at 10 m [g/kg] | 4.67 | 4.61 | 4.58 | 3.73 |
| law term | +4.7 | +3.7 | +2.4 | 0 |
| sensible, pure land | 19.5 | 25.9 | 29.6 | 48.3 |
| evaporative fraction, land | 0.76 | 0.68 | 0.63 | 0.44 |
| part of it not from rain | +0.24 | +0.20 | +0.16 | 0 |
| land north of 50° N, sensible | −21 | −17 | −15 | 24 |

Changes: the air near the sea is cooler, so sea heat rises to the ships' value, but in the subtropics by a too large temperature difference. Does not change: the dry air over the sea, the ocean's heat roughness, the over-evaporation of wet land, the downward heat north of 50° N.

### D. What accounts for the missing 17.9 W m⁻² (6.1 against 24 ± 7)
Published split (L'Ecuyer et al. 2015, Table 4): oceans 19.1 ± 3.5, continents 38.1 ± 6.3. Coast cells shared by land fraction, the model has 3.4 and 13.1. So **water lacks 11.3 ± 2.5 and land 7.0 ± 1.8 W m⁻² of the global mean**.

| part of the global mean, W m⁻² | |
|---|---|
| open sea, exchange law (roughness for heat) | 2.6 ± 0.6 |
| open sea, state (air too warm over the storm tracks) | 2.0 ± 1.8 |
| pure land, partition not from rain | about 4.1 |
| pure land, from too much rain | about 1.0 |
| pure land, net radiation | 0.2 |
| coastal land, not split | about 1.7 |
| **left over** | **about 6.3** |

The error of the land lines together is about ± 1.3. **Most of what is left over is a disagreement between the references**, not a finding about the model: ships give 10.8 over the sea where the budget paper needs 19.1. If the ships are right for all water, the Earth's sensible heat would be about 18, at the lower edge of 24 ± 7, and the model would lack 12, not 18. The terms are offline and do not add up to what a repair would give.

### Not known, not done
- Why the lower air is too warm over the storm-track seas and the northern land, and too dry over the sea. One cause for both places is a guess, not tested.
- What any change would do: that needs a run. None was made; nothing built, changed or tuned.
- Not opened: Louis (1979), Berry & Kent (2009, 2011; error values taken from the data files and abstract), Fairall et al. (2003; NOAA's code used instead), Wild et al. (2015; damaged copy, not used). OAFlux not used (certificate).
- One model year against multi-year references; the gate's year-to-year spread of these fluxes was not measured.

**In plain words.** The model's surface sheds its heat as steam rather than as warmth, for two separate reasons. On land, wet ground evaporates like a lake, worst in spring, when real plants are still asleep; in the north it even draws heat out of the air to do so. At sea, the model lets waves stir heat down out of warm air too easily, and its air over the stormy seas is itself too warm. Dry deserts behave correctly for the rain they get. About a third of the missing heat is a quarrel between the measurements themselves.

## 2026-12-24 (land-soil-resistance) — Drying bare soil: proposal and pass rule; it will hardly change a year's evaporation (stage 1, line 3)

Proposal and rule: `docs/plans/land-soil-resistance.md`. Tool: `tools/bare_soil_events.py` (observations only). **Nothing built, no model run, nothing fitted; the new form was not computed on any event.**

- **Result to expect, said beforehand: next to nothing over a year on bare ground.** Dry ground returns nearly all its rain (gate year: Sahara 18 of 19 W m⁻², Australia 34 of 35), so a resistance moves evaporation in time, not in sum. It cannot repair the 0.76 against 0.44 of all land, which sits on wet land with plants. **The plants' part waits for the vegetation work** (owner's ruling).
- **What is wrong today on bare soil:** the evaporation hardly falls after rain. Days 5–6 over days 1–2: 0.71–1.00 by hand for today's bucket, 0.40 measured. Manabe's 0.75 comes from crop fields (his text), not from bare soil.
- **A thin store is needed.** The bucket holds the water of 1 m of soil and cannot say whether the surface is dry. Proposed: one more number per land cell, the water in the top 10 cm, counted as a part of the bucket, so the water budget keeps one reservoir.
- **Proposed form** (key `[surface.land] soil_evaporation = "drying_layer"`, off by default; on branch `land-soil-resistance` only, not in main): FAO-56's two limits for loam (9 mm leave freely, 20 mm in all), and below them vapour through 15 mm of dry soil as in CLM5, with a diffusivity that falls as 1/pressure. It replaces Manabe's β on the bare share of a cell; the covered share keeps it. The water depths are fits to Earth's farm soils; at other gravity they are wrong by an unknown amount.
- **Reference found:** USDA weighing lysimeters at Bushland, Texas (CC0): 23 events after 11 wettings on tilled, unplanted soil, chosen by rain only. Means: 6.45 mm on days 1–2, 12.00 on days 1–6, 2.56 on days 5–6; two lysimeters side by side differ by 7–8 %. These values were seen before the limits were written; no constant was taken from them.
- **Pass rule:** bitwise when off; budgets closed; the printed FAO example returned; days 1–2 and 1–6 within ±17 %, days 5–6 within a factor 1.4, daily errors not larger than today's; dry land keeps evaporating its rain. "Undecided" is defined. Bare ground on the globe is fixed too: Copernicus land cover class 60 on at least 80 % of the cell's land.
- **Seen on the way, no coding error:** β multiplies the exchange at the actual, warmer skin, while Budyko's rule in Manabe's paper is a fraction of the potential evaporation. At 20 °C β = 0.5 gives 0.77 of the potential. For the vegetation work.

**Not opened:** Swenson & Lawrence (2014), Sakaguchi & Zeng (2009) (publisher refuses scripts; read through the CLM5 note and the open codes of CTSM and Noah-MP), van de Griend & Owe (1994), Sellers et al. (1992), Lee & Pielke (1992), Ritchie (1972), Lehmann et al. (2018). Mutziger et al. (2005): abstract only. **Not done:** the bare-ground map was not downloaded, so the number of wet bare cells is not known.

**In plain words.** After rain, bare soil dries at the top within days and then lets little water out, even if it is wet below. Our model does not know this. We can teach it with one extra number per place. But in deserts nearly all rain evaporates sooner or later, so the yearly sums will hardly move. The big error of wet land comes from plants, and this repair does not touch it.

## 2026-12-24 (sea-air-dryness) — Why is the air over the sea too dry? Both readings done: UNDECIDED, the cause is not named (branch `sea-air-dryness`, worktree `tcm-wt-physfix3`)

Stage 1, line 4: a measurement, not a repair. Plan, cause table and rule: [docs/plans/sea-air-dryness.md](plans/sea-air-dryness.md). The first part below is the checkpoint, written before any comparison; the results follow the rulings.

- **Reading A, saved output only:** humidity and temperature by height over the ice-free sea, trades, deep tropics and storm tracks apart, from the budget year of the gate (`tcm-wt-maps/out/q141/year`: all 26 levels, vapour by process). Reference ERA5 at 1.5°, its error from soundings on small islands (IGRA), NCEP R1 as a second reference that must give the same verdict. Outcomes: lifted, dry throughout, only at the bottom, undecided.
- **Reading B, one column:** the trade-wind case BOMEX (Siebesma et al. 2003, opened), judged against the band of the 11 published large-eddy models, whose files hold the vapour flux at every height. Outcomes: too deep, right, too shallow, undecided.
- **BOMEX cannot be run with the existing keys**: no given profile, no sinking motion, no given cooling, no given surface fluxes. A driver program of its own can do it without a key (question 255).
- **The advisor's statement that there is no shallow-cumulus scheme, checked:** right for the gate run; the code holds two forms of Frierson (2007), off by default since 2026-11-22 (question 13). The gap in SPEC.md §9.4.4 is recorded as open in `registry.rs`. The scheme's absence alone would make the bottom too moist, not too dry.
- **Not blind:** the records of P4 and P6 (T21, older states, against NCEP) already show air too dry below 920 hPa and too moist above. "Lifted too high" is the expected outcome of A; B is the independent test.
- **Known already against two candidates:** a too weak exchange law (evaporation is too large, not too small) and rain that does not evaporate (both rain forms leave the dryness as it is).
- **Fetched:** IGRA monthly means (0.18 GB), the 11 BOMEX files (2.7 MB; no licence stated, not committed); in `out/sea-air/ref`, not in git. **Still to be read as a stream:** ERA5, about 5.2 GB, of which under 0.2 GB is kept.
- **Not found or not used:** ERA5 at 950 and 900 hPa in an open small copy; ERA5's 2 m humidity (listed in the open copy, but empty); profile files of RICO; a published error of ERA5's vertical motion over the sea (the limit of a quarter is an assumption).

### Rulings of the coordinator (2026-12-24), before any comparison
- **The plan is accepted as it stands at commit 663cf8a and frozen there.**
- 255: yes, the driver program, no key and no change of the library. 256: yes, for the storm tracks "supported by A only", never "shown". 257: no.

- **Ruling on the large-eddy files (2026-12-24, before the column was run or compared):** their flux is `wqt` alone, not `wqt` + `wqt_sgs`; old wording kept in the plan, commit 7dc0603. The band of all 11 models judges, the band without MPI is beside it.

### Result
**Reading A: undecided in all five regions. Reading B, judged run B1: undecided. By the plan's table: "cause unknown; B's verdict is a property of the scheme only".** The mixing at the top of the lowest layer is neither shown nor cleared.

**Reading A, year mean, model minus reference in g/kg; in brackets e, the error of the reference** (`tools/sea_air.py verdict` → `out/sea-air/verdict.txt`, also DJF, JJA, 25–40°, temperature):

| region | 10 m, NOCS (0.2) | 1000, ERA5 / NCEP | 925, ERA5 / NCEP | 850, ERA5 / NCEP | 700, ERA5 / NCEP |
|---|---|---|---|---|---|
| deep tropics | −1.25 | −0.01 (0.52) / −1.03 (0.48) | +0.27 (0.15) / +1.31 (1.21) | +0.93 (0.66) / +1.69 (1.87) | −0.40 (0.12) / +0.16 (0.66) |
| trades 10–25° N | −0.84 | +0.28 (0.26) / −1.17 (0.57) | +1.12 (0.41) / +1.68 (1.18) | +1.78 (0.57) / +2.36 (1.56) | +0.14 (0.06) / +0.26 (0.20) |
| trades 25–10° S | −0.85 | +0.26 (0.23) / −1.34 (1.33) | +0.33 (0.03) / +0.65 (0.62) | +0.76 (0.46) / +1.31 (1.36) | −0.16 (0.13) / −0.30 (0.11) |
| storm track 40–60° N | −0.47 | +0.03 (0.41) / −0.87 (1.07) | +0.21 (0.23) / −0.08 (0.40) | +0.63 (0.11) / +0.48 (0.13) | +0.36 (0.17) / +0.02 (0.25) |
| storm track 60–40° S | −0.60 | −0.24 (0.34) / −1.35 (0.88) | −0.14 (0.27) / −0.45 (0.38) | +0.54 (0.03) / +0.38 (0.09) | +0.34 (0.13) / −0.10 (0.46) |

- **Why undecided.** With ERA5 the air is too dry at 10 m only; at 1000 and 925 hPa it is right or too moist, so "lifted" fails its condition on the low layer, and at 850 hPa it is too moist, so "only at the bottom" fails. With NCEP it is too dry at 1000 hPa in four regions, but each fails one condition of "lifted": in the deep tropics and the northern trades the low layer as a whole has no deficit (S below 0), in the deep tropics and the southern trades the surplus at 850 hPa is within the error, in the northern storm track the deficit at 1000 hPa is, in the southern one S is 0.05 instead of 0.5.
- **The two references differ by 0.9–1.6 g/kg at 1000 hPa**, as much as the error looked for. The soundings lie between them in the deep tropics and the trades: ERA5 is 0.2–0.5 drier, NCEP 0.5–1.3 moister. The 1000 hPa value covers few cells and months (1 % of the deep tropics' area, 19–29 % of the trades, 39 and 7 % of the storm tracks), because the model's lowest level often lies above 1000 hPa.
- **"Dry throughout" fits nowhere in the year.** Sinking air at 700 hPa is as strong as in ERA5 in the tropics and trades (ratio 0.87, 0.99, 0.98), stronger in the storm tracks (1.29 and 2.02).
- **Moisture leaves the lowest air too fast, everywhere** (evaporation over the humidity step from 10 m to 850 hPa; shown beside, since the verdict was not "lifted"): 8.5, 10.5, 9.0 mm/s in the deep tropics and trades against 5.7–7.1, and 15.2 and 19.7 mm/s in the storm tracks against 5.9–7.5. Above the limit in all five.
- **Who carries it** (beside): the boundary-layer scheme takes 83–97 % of what leaves upward through about 885 m; through about 1600 m 80 and 92 % in the storm tracks, but only 33–47 % in the deep tropics and trades, where it is "several".
- **Seasons:** also undecided in all ten cases. Three of twenty single readings say "lifted" (DJF 40–60° N with ERA5, DJF 60–40° S with NCEP, JJA 60–40° S with ERA5), each time against the other reference.

**Reading B, BOMEX** (`crates/toyclim-core/examples/bomex.rs`, `tools/bomex_read.py` → `out/sea-air/bomex/bomex.txt`):

- **B0, forcing alone:** water and heat change equal the forcing to round-off (1e-19 kg m⁻² s⁻¹). Against the hand calculation, first hour, below 3 km: q −182.8 g/kg m on 26 levels and −198.9 on 100 m layers, by hand −198.8; θ −54.3 and −47.1 K m, by hand −47.8. So 26 levels see 8 % less drying by the sinking air than printed.
- Files: heights, times, units and surface flux agree with the paper (MPI 4.85 instead of 5.2).

| hours 3–6 | band of 11 | B1 judged | B2 own surface fluxes | B3 100 m layers | B4 dry adjustment only |
|---|---|---|---|---|---|
| q of the lowest two layers, 0–397 m [g/kg] | 16.80–17.16 | **16.72** | 16.30 | 16.89 | 16.72 |
| flux at 397 m [1e-5 m/s] | 3.53–6.42 | 4.75 | 3.72 | 3.62 | 4.75 |
| flux at 890 m | 3.13–7.94 | 4.52 | 4.17 | **2.80** | 4.52 |
| flux at 1605 m | 0.31–4.36 | **0.00** | **0.00** | **0.00** | **0.00** |
| flux at 2538 m | 0.00–0.01 | 0.00 | 0.00 | 0.00 | 0.00 |
| verdict | | undecided | undecided | undecided | undecided |

- Without MPI: the same verdicts. With the surface air density in place of the local one: the same. EULAG's lowest levels jump (4.29, 5.46); not excluded.
- **Not foreseen by the rule:** the bottom is too dry (by 0.08 against the band) although *less* moisture than in the large-eddy models goes up through 1600 m, namely none. The column stirs the lowest 1.3 km (mixing depth 1282 m; the large-eddy models have a well-mixed layer of about 500 m with cumulus above) and nothing passes its top. At 1243 m it is too moist (12.56 against 11.74–12.04), at 264 m too dry (16.41 against 16.75–16.98).
- **Convection does nothing here:** B4 equals B1 to the last digit printed.
- **The coarse levels are not shown to be the reason:** with 100 m layers the same verdict, and the flux ends lower still, near 1300 m. That run also rains 0.69 mm/day in a case that has none; its flux counts the rain as a loss.
- The model's u* is 0.21 m/s, the case's 0.28; the flux bands are widened by 24 % for it, as planned. With its own exchange law (B2) the column evaporates 99 W/m² where the case has 152.
- After 24 h (shown only): `bomex.txt`.

![Humidity over the sea against two references, and the BOMEX column](figures/sea_air_profiles.png)

*Figure, opened.* Top: five regions, model minus ERA5 (blue) and NCEP (orange) by pressure, with the error of each reference, and the black mark for ships at 10 m. The black mark is left of zero in all five; at 850 hPa both curves are right of zero in all five; at 1000 hPa blue lies near zero and orange at about −1. Bottom left: BOMEX humidity; the column (blue) follows the grey band except near 260 m, where it is drier; with fine layers (orange) it is moister than the band between 700 and 1200 m and drier above 1300 m. Bottom right: vapour flux; the band reaches 1.5 to 2 km, the fine column ends at 1.3 km, the coarse one between 0.9 and 1.6 km.

**What went wrong on the way, all kept in the open:**
- **The first run of reading A was invalid.** The soundings' format note says the vapour pressure is in pascals; the numbers are tenths. The error e came out near 100 g/kg and every region read "only at the bottom". Settled without the model: read as tenths of a pascal, all 87 800 island values give 2–101 % relative humidity, at all 43 stations and in all years. Corrected, with a check in the tool; the rule was not touched. So the correction was made after the invalid table had been seen.
- The driver first applied the sinking motion at the middle of each layer only (B0: −151.5 instead of −198.8); changed to layer means before B1 was run.
- The first print of reading B used the layer limits 133–1605 m by an index slip; now 397–2538 m as in the plan. Undecided in both.

**What an independent reader could object to:** (1) The 10 m deficit is measured against ships, the levels above against analyses; with ERA5 the whole dryness sits between 10 m and 1000 hPa, which may be a difference between data sets. In the same cells humidity falls by 1.6–1.8 g/kg from NOCS at 10 m to ERA5 at 1000 hPa in the tropics and trades, but by 0.2–0.6 to NCEP and by 0.5–0.6 in the model. (2) The islands are few (2 and 3 in the storm tracks) and not open sea. (3) "Undecided" in B rests on 0.08 g/kg of q; with q inside the band it would be undecided as well, because of the flux at 1605 m. (4) B is one state of the trades, with a u* that is too small. (5) The column is a 26-level model read at heights where the large-eddy flux changes fast.

**State.** Measured: all numbers above. Only expected: nothing is claimed about the cause. Not done: no repair, no key, no other run, no PR. No coding error of the model was found. Checks: format, lints and all tests in release passed; code review: one finding (a lint in the driver), fixed, B1 and B3 unchanged to the byte. Data: `out/sea-air` (not in git).

**In plain words.** The air at ship's height is too dry in every sea region, and the air about one and a half kilometres up is too moist nearly everywhere. That looks like moisture stirred up too high, but the two weather analyses do not agree on the air just above the surface, so our rule, fixed beforehand, says: undecided. In the test column the model does something else than expected: it stirs the lowest 1.3 km like one pot and lets nothing through the lid, while in the detailed simulations small clouds carry moisture up to about 2 km. The bottom still comes out slightly too dry. The cause stays open.

## 2026-12-24 (sea-heat-roughness) — A roughness of its own for heat and vapour over open water: proposal and pass rule (branch `sea-heat-roughness`, worktree `tcm-wt-maps`; stage 1, line 2; stops at the checkpoint)

Plan, pass rule and the SPEC.md draft: `docs/plans/sea-heat-roughness.md`. Tool: `tools/sea_heat_roughness_refs.py` (published formulas and the present law only). **Nothing built, no run, SPEC.md not edited, no default touched.**

- **Proposed, as an option, off:** z₀h = 0.40 ν/u*, z₀q = 0.62 ν/u* (IFS Documentation Cy41r2, eq. 3.26, after Brutsaert 1982): the thickness of the still film of air on the water. ν from the model's own air (temperature, density); the viscosity itself is that of air for every gas.
- **Why this one:** it has no number with a unit. COARE 3.0/3.5 and CAM 3.0 hold lengths in metres, so they are Earth's. Two other forms without units exist; one is about 9 % off below 10 m/s, the other (Fairall et al. 2003, eq. 35) follows the ship data better inside its range but collapses beyond it (30 m/s, or dense air).
- **Measured offline, neutral, vapour, against COARE 3.0:** present law 18 % rms off at 1–10 m/s and 53 % at 11–20 m/s; proposed form 3.2 % and 6.5 %. In stratified air the present law lies 0.27 (stable) and 0.23 (unstable) in ln outside the three published laws; the proposed form was **not** computed there, so that part of the rule is blind. The neutral part is not.
- **Expected, not measured:** exchange at 30 m/s about half of today's; weaker storms; 2 m values over the sea change even for the same air. What Earth does with it is not known.
- **Against it:** ECMWF replaced this form in 2024 (Cy49r1) by one with waves and a tuning coefficient.
- **Seen, not changed, no coding error:** the momentum floor 1.5e-5 m is an Earth length (question 248); in light wind and unstable air the present law gives 25–40 % less heat than all three published laws, mostly from the Louis function, which this repair does not touch (question 249).
- Not opened: Brutsaert (1975, 1982), Zeng et al. (1998), Edson et al. (2013), DeCosmo et al. (1996; abstract only), Louis (1979).

**In plain words.** The model lets high waves carry heat as well as they carry the push of the wind. Really a thin still film of air on the water slows the heat down. The new rule uses that film; it holds in thin and dense air alike. Up to 20 m/s it comes close to what ships measured. It stays switched off, and nothing is built until the rule is accepted.

## 2026-12-24 (sea-heat-roughness-2) — Heat and vapour over open water: the option built, off by default; all but B6 of the pass rule passed; the prediction before any Earth year (branch `sea-heat-roughness`, worktree `tcm-wt-maps`)

`[boundary_layer] ocean_scalar_roughness = "smooth"` (default `"momentum"`), SPEC.md §9.4.2 option text entered (approved by the owner on 2026-12-24 as an option, off; the default line is word for word). Rule: `docs/plans/sea-heat-roughness.md`, frozen before the code (d10da7d). No 3-D run, no default changed, no constant changed after a test.

**Verdict: all but B6 passed; B6 is a recorded miss, which by the owner's decision of 2026-12-24 does not block the sea repair.** (The frozen rule says "Fail: any of them fails"; read by its letter, one missed test makes the whole a fail. The owner decided otherwise, question 250: the limit stays as written, the result stays a miss, and the repair goes on if its remaining tests pass. They passed; A5 has no verdict by the rule.)

| test | limit | measured | |
|---|---|---|---|
| A1 vapour, neutral, 1–10 m/s: rms, largest | 5 %, 10 % | 3.2, 5.1 (present law 17.8, 28.9) | passed, not blind |
| A2 the same, 11–20 m/s | 10 %, 15 % | 6.5, 7.4 (53, 69) | passed, not blind |
| A3 heat, neutral, 1–20 m/s, largest | 15 % | 8.6 (69) | passed, not blind |
| A4 heat in stable / unstable air: mean ln distance outside three published laws | 0.10 / 0.10 | **0.027 / 0.031** (0.269 / 0.233) | passed, blind |
| A4 no state farther out than now by more than | 0.05 | 0.045 (stable, 5 m/s, −5 K); 0.043 (unstable, 5 m/s, +5 K) | passed, barely |
| A5 at 2–3 m/s | printed | stable up to 0.25 (present 0.08), unstable 0.20–0.41 (0.30–0.54) | no verdict |
| A6 neutral, 21–30 m/s | 20 %, no fall | 6.8 heat, 10.1 vapour; rises | passed, not blind |
| B1 off, 30 days over sea, ice, land, mixed cell | bitwise | bitwise, also against the code before the key | passed |
| B2 five hand-worked states | 1e-12 | below it | passed |
| B3 stress, u*, layer height, C_D in one step | bitwise | bitwise | passed |
| B4 energy, water | 1e-6 W m⁻², 1e-9 kg m⁻² s⁻¹ | 7e-9, 4e-18 at 0.1, 1, 10 bar | passed |
| B5 ice, land, alone and beside water | bitwise | bitwise | passed |
| **B6 smoothness: largest jump after halving the step** | **0.6** | **0.604 on the first run** | **missed** |
| C1 similarity, three pressures and gravities | 1e-12 | below it | passed |
| C2 beside two other forms without units | 15 % | −7.5 to +4.0 % (0.1 bar), −5.7 to +4.9 % (10 bar) | passed, not blind |
| C3 calm, very stable | finite, < 2 m | largest length 4 mm | passed |
| C4 30 days, three pressures, calm and 30 m/s | closure as B4 | 8e-9 W m⁻², 2e-17 | passed |

**B6, as it was.** First run: steps of 0.033 K, then 0.017 K; the largest jump of C_H along temperature falls to 0.604 of itself (limit 0.6); of C_E 0.605; along the wind 0.50. The rule is silent on the step: a gap. The present law gives the same 0.604 at the same place, calm air with the sea 0.3 K colder than the air, where the Louis function is steep. It stays a miss; the owner decided it does not block (question 250). The test stays in the code as it ran, with its limit, marked `#[ignore]` with this reason; run with `--ignored` it still fails. So that it cannot hide a new failure, `scripts/regress` (milestone run) and `scripts/night_runs` skip it by its exact name and run it alone through `scripts/known_miss_b6`. That prints the number (0.605, the largest of the four ratios, rounded up) and counts as a failure only if the number is larger than 0.605, or if the test did not run. Checked: the real test alone; exactly one of 45 ignored tests is skipped; with a stand-in for cargo the flag goes up for a worse number, a missing test, a broken build and a failure in another test. The whole milestone run was not made.

**Known property of the present law** (recorded at the owner's request; not caused by this option): over water the Louis stability function is steep in calm, slightly stable air, the sea about 0.3 K colder than the air. The largest jump of C_H falls only to 0.604 of itself when a step of 0.033 K is halved, and to 0.50 with finer steps: continuous, but steep.

Ratio of the largest jump of C_H along temperature after each halving of the step (from 0.13 K), by a script outside the repository:

| law, wind | to 0.067 K | 0.033 | 0.017 | 0.008 | 0.004 | 0.002 | 0.001 |
|---|---|---|---|---|---|---|---|
| present, 0 m/s | 0.638 | 0.782 | **0.604** | 0.556 | 0.594 | 0.512 | 0.501 |
| smooth, 0 m/s | 0.637 | 0.784 | **0.604** | 0.556 | 0.594 | 0.512 | 0.501 |
| present, 1 m/s | 0.532 | 0.802 | 0.557 | 0.530 | 0.545 | 0.505 | 0.502 |
| smooth, 1 m/s | 0.526 | 0.803 | 0.556 | 0.529 | 0.544 | 0.505 | 0.502 |
| present, 5 m/s | 0.566 | 0.533 | 0.505 | 0.503 | 0.503 | 0.500 | 0.501 |
| smooth, 5 m/s | 0.561 | 0.531 | 0.505 | 0.503 | 0.503 | 0.500 | 0.501 |

### Prediction, written before any Earth year
Both laws on the gate year's saved hourly air (every fifth hour), ice-free sea, **the air held as it is**. W m⁻²:

| | share of the globe | sensible: present → smooth | latent: present → smooth |
|---|---|---|---|
| all open sea | 0.559 | 2.9 → 3.4 (**+0.5**) | 116.3 → 104.0 (**−12.3, −10.6 %**) |
| 60–40° S | 0.108 | −17.6 → −12.9 (+4.6) | 81.0 → 65.7 (−15.2, −19 %) |
| 40–20° S | 0.112 | 9.7 → 9.1 (−0.5) | 117.1 → 105.2 (−11.8, −10 %) |
| 20° S–20° N | 0.217 | 6.9 → 6.6 (−0.3) | 138.7 → 128.0 (−10.7, −8 %) |
| 20–40° N | 0.073 | 11.7 → 10.6 (−1.1) | 128.1 → 115.3 (−12.8, −10 %) |
| 40–60° N | 0.040 | −0.3 → 0.2 (+0.6) | 82.5 → 67.8 (−14.7, −18 %) |

- **This option is mostly a change of evaporation, not of heat.** The sea stops drawing 1.9 W m⁻² out of warm air, but in unstable air it also gives 1.4 less. The 3.6–5.7 W m⁻² named in entry (20) belong to laws that also give more heat in light wind; that part sits in the Louis function (question 249).
- **Rain of the globe:** evaporation over the open sea alone falls by 6.9 W m⁻² of the global mean, 0.24 of 3.40 mm/day (−7 %). Water in coastal cells was not computed; scaled alike it adds 1.2 W m⁻² (0.04 mm/day). Rain must follow evaporation, so −7 to −8 % with the air held.
- **Caveat:** the air will answer. With less evaporation it gets drier, which draws more vapour, so the real fall should be smaller; how much is not known. The present law rebuilt offline gives 116.3 where the model saved 121.5.
- **For the storm line** (neutral, 10 m, 300 K; the present law has C_H = C_E = C_D, ratio 1 at every wind):

| wind [m/s] | 10 | 15 | 20 | 25 | 30 | 35 | 40 |
|---|---|---|---|---|---|---|---|
| C_H/C_D, smooth | 0.79 | 0.69 | 0.62 | 0.57 | 0.53 | 0.49 | 0.46 |
| C_E/C_D, smooth | 0.82 | 0.71 | 0.64 | 0.59 | 0.54 | 0.50 | 0.47 |

  The potential-intensity map keeps its fixed 0.7. Resolved storms are expected to weaken; storm counts of the frozen Earth will not carry over.

**Limits of the option:** the viscosity is that of air for every gas (C_H about 1.5 % off in CO₂, 5 % in H₂); in light wind and unstable air still too little heat; nothing measured beyond 20 m/s.

**Checks.** `scripts/check` in release: OK (533 passed, none failed; 45 ignored, B6 among them). `scripts/regress --against origin/main` (3ff7b6b) with the key off: PASS, six cases, 1 and 3 threads, every file identical. #160, merged afterwards, changes no model code.

Reproduce: `cargo test --release -p toyclim-core --lib ocean_`; `tools/sea_heat_roughness_refs.py a4 <folder of NOAA's COARE code> | predict K N | predict-report N | storms`.

**In plain words.** The new rule for the sea is built and switched off. It passed every test but one. That one asked whether the exchange changes smoothly; it missed by a hair, and today's rule misses it in the same place by the same amount. The larger news: the option mainly changes evaporation and hardly the heat. With today's air held fixed the open sea evaporates about a tenth less (−12.3 W m⁻²) and gives off hardly more warmth (+0.5 W m⁻²). So it does not bring the missing warmth over the sea. With less evaporation comes less rain, perhaps up to 7 or 8 per cent less on the globe.

## 2026-12-24 (land-soil-resistance, 3) — Drying bare soil: built on its branch, not in main; column test NOT PASSED ("undecided"); owner: off, no Earth year

Key `[surface.land] soil_evaporation = "drying_layer"`. **Scheme, key and tests live on branch `land-soil-resistance` (98ed5c6) only; they are not in main.** Rule, code notes, result and diagnosis: `docs/plans/land-soil-resistance.md`, sections 7, 10 and 12–14. No 3-D run, no constant changed, one reading.

| part | measured | limit | |
|---|---|---|---|
| A off is bitwise the same | identical: six cases, 1 and 3 threads, against 3ff7b6b; the three with surface tiles again on the final build | bitwise | pass |
| B water and energy | ≤ 1.1·10⁻⁹ W m⁻², ≤ 6·10⁻¹⁷ kg m⁻² s⁻¹; 15 min against 1 h ≤ 0.24 % | 10⁻⁶, 10⁻⁹, 2 % | pass |
| C1 FAO-56 Example 31 | within 0.005 mm on ten days | 0.05 | pass |
| C2 share of potential | largest difference 0.0025 | 0.03 | pass |
| C3 limits, C4 vapour alone | exact; 0.1 % | 2 % | pass |
| D0 day 1 held wet, model / lysimeter | 7.99 / 4.28 mm = 1.87 | 0.80–1.20 | **missed** |
| D1 days 1–6 | 15.09 / 12.00 = 1.26 ± 0.07 | 0.83–1.17 | **missed** |
| D2 days 1–2 | 9.61 / 6.45 = 1.49 ± 0.07 | 0.83–1.17 | **missed** |
| D3 days 5–6 | 1.77 / 2.56 = 0.69 ± 0.10 | 0.71–1.40 | **missed**, within its error |
| D4 daily rms, against today's bucket | 1.26 / 2.14 mm | not above | met |
| E dry land, evaporation / rain | 1.000 / 1.000, no runoff | −0.02 | pass |

- **Verdict by the rule: undecided**, because the control D0 missed. That counts as not passed. Had D0 been met, D1 and D2 would have made it a fail. Today's bucket on the same days: days 1–6 1.69–1.88 times the measured, days 5–6 2.2–2.5 times.
- **Why D0 missed (limits fixed first):** mainly the measured soil was not at the potential rate on day 1 (2.53 of the 3.69 mm gap). FAO-56's upper limit for wet bare soil is 6.82 mm; the model gives 1.17 times that, the lysimeters 0.63. Of the model's own terms none stands out; the roughness counts, 1–10 mm moves the wet rate by ± 1.2 mm. So the control asked the wrong thing; the choice was mine.
- **Record, not judged:** heavier soils of FAO-56 give days 1–6 1.31 and 1.38, days 5–6 0.83 and 0.96; liquid path alone 1.14 and 0.45; vapour path alone 0.18 and 0.28.
- **Faults in the new code found by its own tests, no constant changed:** (1) the store went below zero by rounding (−2·10⁻¹⁵); rain, melt and dew are now added up directly. (2) Dew was decided by the skin at the start of the step, and an empty store lost 0.002 mm; it is now decided by the sign of the flux. (2) stopped the first start of D before it printed a number.
- **Code review (medium), after the verdict:** three faults mended: no dew on ground without any water; a store too small for one step could be overdrawn (the keys now need TEW − REW ≥ 3 kg m⁻²); the viewer did not find a map of the bare ground. The numbers of D are unchanged to the last printed digit.
- **Weather input:** FAO-56's longwave is 18 W m⁻² above the 7381 measured values; not corrected, as fixed before. It explains 9 % of the gap of D0.
- **Finding, not repaired (question 265):** with the land's default roughness (0.1 m) a wet bare soil evaporates 16.8 mm a day in this weather, 2.5 times FAO's upper limit; the sources read give bare soil 0.01–10 mm. In the 3-D model the air would damp this; not measured.
- **A fault in the input, found by the review after the verdict:** the sunlight in the site's weather file of 2011 does not follow the lysimeters' own (correlation 0.14; 1.00 in 2016 and 2019). It spoiled the cloud factor of the longwave for 4 of the 11 wettings; the absorbed sunlight was right. D is not run again. Without 2011 the printed numbers give D0 1.74, D1 1.39, D2 1.54, D3 0.87: D0 is still missed, the verdict stays, and so does the diagnosis (0.61 instead of 0.63 of FAO's limit). Section 17 of the plan.
- **Owner's decision, 2026-12-24:** off, recorded as not passed, no Earth year; the code stays on its branch, only the plan with its results, the tools and the diagnosis go to main; no soil line in SPEC.md.
- **On the control test:** no scheme that lets wet ground evaporate at the potential rate could have met D0, because the lysimeters' surface was at 0.63 of that rate on the first day. (At FAO's upper limit, 6.82 mm, the ratio would be 1.59; the rule allowed 1.20.)
- **For the record:** the model's wet rate, 1.17 times FAO's limit, sits at the edge of the band (0.8–1.2), with the formula longwave 18 W m⁻² too high on the input side. No action.
- **Not done:** no Earth year. On the branch, prognostic vegetation and dry models are refused with the key. The plants' part waits for the vegetation work.

**In plain words.** The new formula lets bare soil dry the way a crust forms, and it follows the measured days clearly better than today's bucket. But it did not pass the test we wrote down: it lets out too much in the first two days. The test's own control also failed, mainly because the real soil was already drying on the first day. So the test cannot settle the matter, and the repair stays on its branch, outside main.

## 2026-12-24 (cloud-water-limit) — A better limit for the cloud water, fixed blind: proposal (stage 1, line 5)

Proposal and pass rule: `docs/plans/cloud-water-limit.md`. Checkpoint: nothing in the model, `docs/tuning.md` or SPEC.md
changed; no run made or opened. Tools: `tools/cloud_water_obs.py`, `tools/cloud_water_ccic.py` (observations only).

**Blind?** Yes for the present default and for #65: nothing of them was seen. One leak: a text search printed line 276 of
`docs/tuning.md` with the cloud water of an old default (November 2026). It is quoted in the plan, section 1. After it
the ice rule was made stricter, not looser.

**Found.** Cloud_cci sees liquid only from above and by day. The microwave sees all liquid in the column at all hours,
but only over sea, and it cannot separate cloud water from rain. Annual means, sea with little rain, g m⁻², microwave /
Cloud_cci: 40–60°N 92.7 / 60.1; 15–40°N 53.1 / 32.7; 15°S–15°N 50.0 / 28.2; 15–40°S 65.4 / 38.5; 40–60°S 83.7 / 76.4.
Over rainy tropical sea: 97 / 17. Ice, two products: a factor of 2.3 to 3.1 apart.

**Proposed (E4n).** Liquid in five sea regions with little rain, each alone within a factor of 1.34 to 1.42 of the
middle of the two products; the worst region counts; limit 1. Two brackets must hold as well: liquid over rainy sea, and
ice. Expected, not measured: how any model run scores. Not done: the reading script; MAC-LWP itself (needs an account).

**Added the same day: reviewed and frozen.** A second person, also blind, got identical tables and said "adopt with
changes". The coordinator ruled 259 yes, 260 accept, 261 no. No number changed. Texts corrected and all choices closed
(plan, section 8). `docs/tuning.md` is untouched until the owner decides. Script `tools/cloud_water_limit.py`, tested on
made-up fields only: pass, fail, narrow fail and undecided come out as written. From the code alone, the diagnosing and
the carrying cloud scheme write the same quantities, so a reading is possible (plan, section 7). No run was read.
Correction: the monthly mean rain overstates the rain water by a factor of 1.4–1.6, not "a little".

**In plain words.** The old limit compared all water in the model's clouds with what a satellite sees from above. The new
one uses two kinds of satellites where both work, and lets the model be off by no more than they leave open. Water wrong
by a factor of 2 fails there. This covers 16 % of the tropical sea and two thirds of the Southern Ocean belt. Where it
rains, and for ice, only wide bounds are possible.

## 2026-12-24 (ladder-sea) — The Earth ladder, step 1: prepared, not started (branch `ladder-sea`, worktree `tcm-wt-maps`)

Sheet: `docs/plans/earth-ladder.md` (coordinator's branch, c8f2faf). No run of the year was made; it waits for the coordinator's go.

**Case.** `cases/bench/ladder/gate_sea_t42.toml` = the control's `cases/bench/q141/gate_budget_t42.toml` plus `ocean_scalar_roughness = "smooth"`, length 2922 days, climatology and weather stream from day 2556.75, and the description. The resolved configuration of the smoke run beside the control year's `meta.json`: the key, the length and the description differ, nothing else.

**Binary.** Commit 2f0b206c6131, `out/ladder/sea/bin/toyclim_ladder_sea`, sha256 7762c585cbe85353f8472ddbe8cae5781e60106a7c47842548a7638ff1e6c133. The model code is that of main after #161.
- **Key off = the control:** three days from the gate's restart, the control's case. Every array, the diagnostics table and the restart are the same bytes as the control binary's three-day run (614 files; only the commit in `meta.json` and a new entry `end_day` in two budget headers differ, and one new map is written). Against the control year itself: 37 station files, 26 weather files and the three daily rows of the diagnostics table are the same.
- **Key on:** two days, exit 0, the same kinds of files, no non-finite value except in the monthly maps of months the two days do not hold.

**Scoring script** `tools/ladder_sheet.py`, self-test `tools/test_ladder_sheet.py`; ranges of years 2–6 in `docs/plans/earth-ladder-ranges.json`, computed before the run. Rain, evaporation, net balance and runoff come from running totals (rain of the globe: range 0.016 mm/day). The others come from 73 snapshots a year, so their ranges are rather too wide. The surface heat split, the net heat into the sea, the 35 stations, the 10 m state and the storms were never saved by single years: "range not known".
- *Control against itself:* every change 0.
- *Two years 7 of the same model* (viewer year and control): no finding, three rows "marginal" (cloud water, liquid, August snow). Of the rows without a range: latent heat of the open sea 0.5 W m⁻² apart, net heat into it 0.5, single 10° bands up to 11.5.
- *The first rain form* (years 8–9): the numbers on record come back: heat budget 173.9, 72.5, 10.2, 90.2 W m⁻²; driest class 181 mm/yr; India 24.3 mm/day.

**The coordinator's arithmetic for the net heat into the sea is right:** +11.7 W m⁻² over the open sea (+11.8 from the rounded numbers), +6.6 over the globe. By band: 60–40° S +10.6, 40–20° S +12.4, 20° S–20° N +11.0, 20–40° N +13.8, 40–60° N +14.1; least 0–10° N +7.5 and 60–50° S +6.2, most 10–20° N +17.2.

**To know when reading:** the predicted net heat holds only the two turbulent fluxes; the real change also holds the radiation at the surface, which the clouds change (in the rain pair −5.2 of +0.2). The sheet prints that part beside r. The split of r moves the control's hourly air by the difference of the monthly means at the lowest level (about 60 m), not at 10 m; what is left over is named "rest" (−1.9 of −9.3 in the rain pair).

**Two repairs of the scoring script during the run (review ordered by the coordinator).** Found while year 8 was being computed; nothing of `out/ladder/sea/years` had been opened, read or scored. Prediction, limits and ranges stay as they were.
1. *The first half day of a window was lost.* The control's window starts on day 2191.5, its diagnostics table on day 2192.0; the script took that first row for the start and still divided by the whole year. The start now comes from the last row of the run it continues (the gate, day 2191.5). The script stops if that day is not the window's start, if the totals do not carry on, or if a day lies outside the table. The viewer year had the same fault; years 2–6 did not, so every range is unchanged. The two equal years lost the same half day, so their differences move by less than 0.0001.

| every step | control, before | after | viewer year, before | after |
|---|---|---|---|---|
| rain, globe, mm/day | 3.39466 | 3.39893 | 3.40589 | 3.41016 |
| evaporation, globe, mm/day | 3.39473 | 3.39919 | 3.40756 | 3.41202 |
| net balance at the top, W m⁻² | 2.648 | 2.662 | 2.605 | 2.619 |
| net surface, W m⁻² | 2.640 | 2.660 | 2.501 | 2.521 |
| runoff, mm/day | 0.25689 | 0.25715 | 0.25621 | 0.25647 |

   For r of the rain it is worth 0.015 (0.0043 of 0.28 mm/day). No other row of the control moved.
2. *The heat into the sea in parts.* New rows for the open sea: sunlight (control +197.8 W m⁻²), longwave (−62.5), melting of falling snow (−0.08); with latent and sensible heat they add up to the net. Section 4 prints the change by part, and r for the global mean too (+6.6).

Tests added: a table that starts half a day late, five other tables or days that must be refused, and the saved control itself (3.39893; the first version gives 3.39466 and fails). Control against itself: every change 0 again.

**Uncertainty of the prediction, to be said beside r:** offline, the law gives about 5 W m⁻² less latent heat than the model saves on the control, about 4 with the new law (review). So −12.3 may be off by the order of 1 W m⁻², 0.1 in r.

**In plain words.** Everything for the first step is ready and checked, and nothing has been started. The new program with the switch off repeats the old Earth to the last digit. The table that will read the result was tried on years whose answers were known, and it gave them back.

## 2026-12-24 (radiation-interval) — Radiation less often than every step: what the key does, proposal and test (question 243b; plan only)

Plan, sources and pass rule: [radiation-interval.md](plans/radiation-interval.md). Nothing built, no model run, no default, criterion, SPEC.md or `docs/tuning.md` change.

**Read in the code.** `[radiation] interval` holds the longwave between calls and scales the shortwave with the present sunlight. The ground's own emission already follows the present ground temperature at every
step, and energy closes in every step. Missing: (1) the slant of the sunbeam is that of the start of the interval; (2) the air neither absorbs the ground's extra emission nor sends more back; (3) clouds are one moment's sample;
(4) the interval is in Earth hours; (5) the shortwave is also solved in the dark. The key was never run in 3-D.
**Coding error, column model only, reported and not repaired:** with an interval that is no multiple of the step, calls are missed (`held.rs`, `is_call`: `time − dt/2` is right for the 3-D leapfrog only). No case is affected.
Coordinator, 2026-12-24: it is repaired with the build, with a test that fails before the repair.

**Computed** (by hand arithmetic and from the saved gate year, no model run):
- Slant at the start of the interval, calls every 15° of sun travel, beam only: up to −56 W m⁻² in the worst local hour, mornings −14, afternoons +9 (optical depth 0.3). With the mean over the sunlit steps ahead: −4, −1, −1.
- The ground's emission in the Sahara changes by 10 W m⁻² in one hour on average (99 %: 32), 20 in two, 29 in three.
- Chance error between single years of the gate, for the limits: global fluxes 0.2–0.3 W m⁻², daily maximum at single stations 0.02–1.0 K.

**Cost: the factor 2.7 of the longwave plan starts from an old step** (49 ms, before the costly shortwave became the default on 18 December). Against today's step, about 78 ms, it is about × 1.6–2.1 (estimate). Calls every 4th step
would bring the new form to about 57–68 ms. To be measured on a quiet machine; the plan says how. The gate and coupled cases also carry a diagnostic (`cre_split`) that solves the cloudy radiation twice.

**Proposed:** extend the key: `every = N` steps with a limit on the sun's travel (15°), the slant from the sunlit steps ahead, and the ground's and air's changed emission followed at every step without a fitted number. About 165 lines.
**Test:** columns (24, 6 and 3 h days, locked planet with moving clouds, false oscillation), then 3-D: Earth T21, a locked planet, a 6 h day, Earth T42; about 30 h at 4 threads, longest run 4.5 h. Limits, pass / fail / undecided fixed.

**State.** Measured: only what "Computed" lists. Expected: the costs, the hours, the size. Not done: any code, run or timing. Not opened: the CAM5 technical note, Manners et al. (2009), Morcrette (2000). Questions 270–274.

**In plain words.** The model works out sunlight and heat radiation every 15 minutes, and that is its most expensive part. It can already do so less often, but then it treats the morning sun as too low and the afternoon sun as too
high. Better models correct for this. I propose the same correction, plus one so that the air feels a hot or cold ground at once. Whether the result is as good as working it out every time is tested on Earth, on a planet that always
shows one face to its star, and on one with a 6-hour day, with limits written down now. If it passes, long runs could become affordable even with the new heat-radiation formula.

## 2026-12-24 (cloud-brightness) — Why are today's clouds bright enough with too little water? Not the cover, not the law; droplet size undecided; the rest is not understood (question 263; branch `cloud-brightness`)

A measurement on saved output: no model run, no change, no repair. Plan with limits, committed before any number (ff647d0): [docs/plans/cloud-brightness.md](plans/cloud-brightness.md). Tool: `tools/cloud_brightness.py`; output `out/cloud-brightness/reading.txt` and `.json` (not in git). The E4n verdict is not touched; its water is an input.

**Checked first, from the code:** the water written out is the water the radiation sees, in both runs. That is not the reason.

**Verdict by the plan, today's clouds, five seas with little rain.** "Share" is how much of the gap left by the missing water (liquid and ice) a factor fills.

| factor | 40–60° N | 15–40° N | 15° S–15° N | 15–40° S | 40–60° S | over all |
|---|---|---|---|---|---|---|
| cloud cover | −0.16 ± 0.08 | −0.15 ± 0.05 | −0.06 ± 0.07 | −0.14 ± 0.04 | −0.16 ± 0.08 | **not the cause** |
| optical-depth law of liquid | 6 % at 10 µm | same | same | same | same | **not the cause** (from the code) |
| droplet size | 0.14 ± 0.22 | 0.15 ± 0.18 | 0.25 ± 0.30 | 0.17 ± 0.14 | 0.18 ± 0.22 | **undecided** |
| ice crystal size | −0.28 ± 0.37 | −0.14 ± 0.17 | −0.11 ± 0.15 | −0.08 ± 0.11 | −0.28 ± 0.41 | not |
| the region is in truth too dim | 0.00 ± 0.22 | 0.34 ± 0.20 | 0.26 ± 0.32 | 0.53 ± 0.18 | −0.03 ± 0.22 | undecided; at least a part in 15–40° S |
| the rest, H | 1.19 ± 0.48 | 0.77 ± 0.31 | 0.65 ± 0.44 | 0.51 ± 0.24 | 1.20 ± 0.51 | **at least a part; not understood** |

(Clear-sky reflection: 0.01 to 0.11, not.)

- **The cover works the other way.** The model has less cloud than observed in all five seas (0.37–0.74 against 0.59–0.89 by CERES; Cloud_cci by day 0.47–0.85, CALIPSO 0.61–0.87). Few clouds and little water should both make it dimmer. Each satellite counts cloud differently, but none of the three comes down to the model's value except Cloud_cci in the tropics (0.474 against 0.475).
- **Droplets:** the model has 10 µm everywhere; Cloud_cci sees 12.2 to 14.5 µm over these seas. Smaller droplets are brighter, so the direction is right, but satellite products spread by half their mean.
- **"Not understood" is the plan's own word:** the observed H as a remainder (0.18–0.23) is 2.6 to 3.1 times smaller than the unevenness Cloud_cci itself shows (0.54–0.63); the limit was 1.5.
- **Overlap** makes no difference: with maximum or random instead of the model's overlap the ruler gives 1 to 2 % less or more.
- **"The right shortwave effect" is a global mean, not true sea by sea** (W m⁻², model / CERES): 40–60° N −62.1 / −62.0; 15–40° N −37.2 / −47.8; tropics −31.7 / −37.2; **15–40° S −28.0 / −47.7**; 40–60° S −69.2 / −68.6. The rainy tropical sea is too bright and makes up for part of it: −55.9 / −47.0. (These are free of the 6-hourly sampling of the sun; see the review below.)

**Added after the reading, without weight in the verdict** (`after.txt`): the same split with Cloud_cci alone as the yardstick, whose cover, water and optical depth belong together.
- **Inside the cloud, today's optical depth agrees with the satellites:** log mean 7.7 / 4.4 / 3.2 / 4.5 / 8.2 in the five seas (order of the table; cloud thicker than 0.3), Cloud_cci 7.3 / 4.5 / 4.4 / 4.4 / 7.4, CERES 6.8 / 3.6 / 2.8 / 3.7 / 7.2.
- Then H is nearly the same in model and observation (0.38–0.48 against 0.37–0.44): nothing is left to explain by it. What fills the gap is optical depth per gram of liquid: 0.159 m² g⁻¹ in the model, 0.096–0.111 in Cloud_cci (0.40 to 0.68 of the gap). That holds the droplet size and the way the product averages; it cannot be split further here. Cloud_cci computes its water from optical depth and radius, so this is not independent.
- So the large H of the judged reading comes, at least in good part (likely, not shown), from the yardstick: the microwave liquid and the ice with snow hold about twice the optical depth that the satellites see.

**#65 beside it:** its water gap is small or zero, so its shares say little (error larger than the share nearly everywhere). Two things stand out: it is too bright at 40–60° (−70.5 and −76.2); and its water sits in too little of its cloud. 10 to 17 % of its cover in the tropics and subtropics holds no water at all, only 0.29–0.33 of the sea there has cloud thicker than optical depth 0.3 (cover 0.42–0.49), and that cloud has about twice the optical depth the satellites see (log mean 6.7–8.2 there, 13.5–15.6 at 40–60°).

![Shares of the water gap, cloud effect and optical depth](figures/cloud_brightness.png)

*Figure, opened.* Left: cover and ice crystals lie left of zero, droplets around 0.15 to 0.25 with bars across the limits, the rest far right. Middle: today's clouds (blue) lie on CERES (black) at 40–60° and clearly left of it at 15–40° S. Right: blue lies close to the two satellites; #65 (orange) lies far right of them in all five seas.

**What an independent reader could object to:** (1) the ruler is an even, non-absorbing cloud, not a radiation calculation; (2) annual means are combined, with satellites that see the clouds only by day; (3) one year (2007) of radii; (4) the error of the cloud effect, 5.9 W m⁻², is that of a single 1° cell and month and widens the bars; (5) the part with Cloud_cci alone was added after the result was seen; (6) the limit of 0.3 for a cloud that a satellite sees is ours.

**State.** Measured: all numbers above. Only expected: where "likely" is written. Not done: no swap of single factors in the model's own radiation, no run. No coding error found. First print of the tool stopped at its own check, because it had taken one irregular snapshot too many (74 instead of the 73 of E4n); corrected before the other regions were seen.

**Code review, three findings, all right and corrected:** (1) the saved fluxes are sampled every 6 h, so sunlight along a latitude is uneven; free of that, no word for a single factor changes and no share moves by more than 0.02 (`reading_corrected.txt`; the table is the plan's own form). (2) The first text said #65's cloud was almost transparent at low latitudes; that number came from an arbitrary floor for cover without water. It is now taken over cloud thicker than 0.3, and says the opposite. (3) The plain words named the droplets as a cause; the verdict does not. Checks: format, lints and all tests in release passed.

**In plain words.** Our clouds hold too little water and also cover too little of the sea. They still reflect about the right amount in the stormy seas because each gram of water in them counts for more light than the satellites' own numbers give. Our droplets are smaller than the ones satellites see, which would work that way, but this reading cannot show that it is the reason. In the southern subtropics our clouds are simply too dim, by about 40 %, and too bright clouds in the rainy tropics hide part of that in the world average. How much is due to the droplets cannot be settled yet, since the satellites themselves disagree on how much water there is.

## 2026-12-24 (snow-roughness) — Snow on land keeps the land's roughness: a gap, not a decision; it explains little of the known errors, but much on the ice sheets (question 275; branch `snow-roughness`, worktree `tcm-wt-veg`)

Order: coordinator, 2026-12-24; saved gate year and offline arithmetic, no run, no repair. Method, limits and all tables: `docs/plans/snow-roughness.md` (limits committed before any number, ea438ac).
Tools: `tools/snow_roughness.py`, `tools/forest_share.py`; they use `tools/bare_ground_roughness.py` and `tools/bare_ground_share.py`, copied unchanged from PR #163.

**History.** SPEC.md §9.4.2 asks for 1 mm on "sea ice and snow". P1 (afd2b87) built it for sea ice; P2 (1c63287, 2026-11-16) brought snow on land and left 0.1 m. Nowhere recorded as a choice, no test looks at it. A gap.

**Options read:** (a) as now; (b) ice sheets and open snow 1 mm, forest unchanged; (c) all snow 1 mm, as SPEC.md's words read. Forest by the Copernicus map 2019, since the gate has no vegetation.
- **The exchange:** with 1 mm the drag is a third and the heat exchange 0.37–0.39 of today's, on all three kinds of ground, neutral and at the quartiles of the winter's stability (94–98 % of the states are stable).
- **Known errors, share explained at most, (b) / (c):** heat taken from the air north of 50° N (45 W m⁻² off) **7 / 15 %**, half of (c) from snow on forest; nights at the 35 stations (0.9 K) **5 / 6 %**; daily range (3 K) **0.3 / 0.6 %**.
  By the limits fixed first all are **minor** (< 20 %), all in the right direction.
- **Ice sheets:** the air would lose 15–17 W m⁻² less, about half of today's; the snow 3–4 K colder in the year mean, 6 K in the Antarctic winter. Upper values: the air is held. No reference was read there.
- **All land:** +2.8 / +3.5 W m⁻² in the sensible heat, −0.6 / −0.9 in the latent.
- **Sign:** colder snow and less heat drawn from the air, at every station and in every region: the advisor's guess is confirmed.
- **Checks:** met at all 11 snow stations. The code review found three faults in the tool (humidity of the station air, its law, melting snow); mended, no verdict changed. The map's first closure was met for Greenland only (one time of day; the air after the step). A second one, for snow only and with the station factor 1.13, was written after the first numbers were seen; met
  in all four regions. Without the factor Antarctica would miss it by 1 W m⁻².
- **Sources:** snow without melting 0.004–6 mm (Gromke et al. 2011; Brock et al. 2006); ECMWF 1.3 mm for open snow, but the forest's own roughness for snow under trees. So 1 mm is right in the open and wrong under trees; (c) is not advised.

**In plain words:** Snow is smooth, and the plan says so, but the model treats snowy land as rough as fields. This was overlooked when snow was added, not decided. Making open snow smooth would hardly mend the known errors in Siberia
and Canada or the warm nights. It would matter on Greenland and Antarctica: the snow there would be some degrees colder and take about half as much heat from the air. Under trees the plan's number would be wrong.

## 2026-12-24 (snow-smooth-option, decided) — Smooth open snow stays "not passed" and may take its Earth year; B2 reworded after the result (question 286; branch `snow-smooth-option`)

The owner's decisions, given through the advisor (entry "2026-12-24 (52)"). Plan, section 3b. All tests of the option run as recorded.

- **C1 stays missed, limit unchanged, verdict "not passed".** The code now has a test that applies the rule as written and asserts the recorded miss (8 of 15 runs, worst 0.779 K against 0.5). Green there means "missed as recorded".
- **B2 reworded after the result:** "same roughness and same exchange coefficient at given air; bitwise where no open snowy land is in the cell". Old wording and numbers (water 6e-6 K, ice −0.019 K) stay in the plan.
- **C4:** its rule says "undecided, not failed". The test is pinned to the two calm runs on record, 0.010 and 0.039 W m⁻² (coordinator). The 0.03 written before was a rounding slip in the record, not a change of the runs.
- **Known side effect:** the model keeps one friction velocity per cell and makes the water's roughness from it, so smooth snow also changes the water beside it from the second step on. Size unknown; the Earth year gets a row for coastal water north of 50° N and round Antarctica.
- **Clearings in forest cells become smooth too** (trial +1.9 W m⁻²); "snow under forest stays as it is" means under the trees. SPEC.md: draft only, with "not passed" in it.

**In plain words:** The switch for smooth snow did not pass its own test, and that stays written down, in the text and in the code. It may still be tried for one model year. One other test asked for something impossible, that water beside snow does not feel the changed air at all; it now asks for what was meant.

## 2026-12-24 (snow-smooth-option, built) — Smooth open snow: code and tests, off by default; the pass rule is NOT passed (branch `snow-smooth-option`, worktree `tcm-wt-veg`)

Plan with all results: `docs/plans/snow-smooth-option.md`, sections 3a and 4a. Code: `surface/snow_roughness.rs`; key `[boundary_layer] snow_roughness`, map `[surface.land] forest`. No 3-D run, no default changed, no SPEC.md change.

- **Off is bitwise the code before the key** in five columns over 30 days, and in the six T21 cases of `scripts/regress --against bb51e50` (1 and 2 threads, every file identical).
- **Missed, C1 (cold night):** 8 of 15 runs with 1 mm lie more than 0.5 K below the rule's floor (worst 0.78 K); with today's 100 mm 9 of 15 (worst 1.14 K). The floor left out evaporation and heat given to colder air; with them the shortfall is 0.0000 K in all 15 runs, by construction (it is the model's own surface balance). No runaway.
- **Missed, one part of B2:** in a mixed cell water and ice move by 6e-6 and 0.019 K in the first step, because all tiles share the lowest air. Their roughness is unchanged; alone they are bitwise.
- **Undecided, C4:** two runs at 1 m/s, by 0.010 and 0.039 W/m2 (0.03 written first was a rounding slip). All other tests passed. In the full suite nothing else fails.
- **Stations, gate year, dark hours:** Summit's 10 m wind is 2.1 m/s against 6.1–6.8 measured: no verdict on roughness from its heat. South Pole: 53 W/m2 drawn from the air against about 18 estimated.
- **Ruled (coordinator):** C1 and B2 are not reworded; that is the owner's alone. Verdict "not passed", both tests stay red, so `scripts/check` as a whole is red too.
- **Tree maps** T21 and T42 made by the recipe, not committed. **Trial of the prediction tool on the gate year (not the prediction):** Greenland +14.9, Antarctica +15.8, open land north of 50° N +4.6, forest cells +1.9 W/m2 sensible heat; my draft row "forest: 0" was wrong and is corrected.

**In plain words:** The switch for smooth snow is built and does what the sources say. When it is off, nothing changes. By the letter of our own rule it did not pass: the test for "does the snow get impossibly cold" forgot that snow also cools by evaporating. The model of today fails that test more clearly than the new option.
We did not change the rule afterwards; the owner and the coordinator decide. A comparison with real stations shows that the model's wind on top of Greenland is only a third of the real one, and that at the South Pole the model takes three times too much heat from the air.

## 2026-12-24 (snow-smooth-option) — Open snow and ice sheets smooth: plan and pass rule, nothing built (question 275 (b); branch `snow-smooth-option`, worktree `tcm-wt-veg`; checkpoint)

Plan: `docs/plans/snow-smooth-option.md`; tool for the cold night: `tools/snow_cold_night.py`. No model code, no run.
- **Form:** 1 mm for wind, 0.1 mm for heat (the present `z0_ice`; ECMWF has 1.3 / 0.13) on the snow-covered part of the land without trees; cover f_s as the albedo has it; mixed by logarithms, as the vegetation scheme does. Forest keeps today's value.
- **Trees:** the vegetation scheme's cover, else a map, else none. Earth cases must name the map (Copernicus 2019, CC BY 4.0; the recipe goes into the repository, not the map).
- **Cold night, air held:** no runaway; the skin stops at the temperature of radiation alone. It comes loose from the air today below about 5 m/s, and would do so at winds about 2 m/s higher; at 8 m/s the snow is then 8–14 K colder than today. One steady state at each wind.
- **Warning:** at Summit about 20 W m⁻² are measured in the dark; the gate has 24, the option would take about half away.

**In plain words:** The rule for smooth snow is written down, with the tests it must pass. Nothing is built yet. It holds for any planet. One measurement on Greenland says it could go too far there.

## 2026-12-24 (ladder-sea, 2) — The Earth ladder, step 1: the year with the new sea formula (branch `ladder-sea`)

**For the owner, first:**
1. **Rain fell by 3.5 %, not by the predicted 7 to 8 %** (3.399 → 3.281 mm/day, −0.118 against −0.28; r = 0.42). It is still 22 % above GPCP; before, 26 %.
2. **The open sea takes up 0.9 W m⁻² more heat, not 11.8** (10.3 → 11.2; r = 0.08). Two equal years differ by 0.5, so this change is small and its year-to-year range is not known.

The full sheet as it came out: [docs/plans/earth-ladder-step1-sheet.md](plans/earth-ladder-step1-sheet.md) (d9f46db; script frozen at 0281e4b). Run: binary 2f0b206, days 2191.5 to 2922, exit 0 on 2026-12-24 at 16:06, 18 000 s, no warning. Year 8 beside the control's year 7. One year each; no tuning, no default changed.

**A, must hold: all met.** Closure of the air 0.019 W m⁻², of the water 4.5·10⁻⁷ mm/day, humidity fixer 0.130 % per day, storm index 1.44, Courant number spectral 0.732, vertical 0.709.

**Section 4, the readings fixed before the run**

| | change | predicted | r | reading |
|---|---|---|---|---|
| rain, globe, mm/day | −0.118 (range of years 2–6: 0.016) | −0.28 | 0.42 | the air makes up part of it |
| latent heat, open sea, W m⁻² | −4.6 | −12.3 | 0.38 | the air makes up part of it; range not known |
| net heat into the open sea, W m⁻² | +0.9 | +11.8 | 0.08 | the air makes up most of it; range not known |
| the same over the globe, W m⁻² | +0.50 | +6.6 | 0.08 | as above |

The prediction may be off by the order of 1 W m⁻², 0.1 in r: offline, the law gives about 5 W m⁻² less latent heat than the model saves (from a full year), about 4 with the new law (from the reviewer's two-day smoke run only). An error of 0.1 in r changes none of the four readings. The coordinator expected r of the rain between 0.25 and 0.75.

**What explains r** (open sea, W m⁻², up). The new law on the old air takes 12.6 off the latent heat, as predicted. The changed air gives back: humidity +6.3, wind +1.4, temperature +0.5; rest −0.4. Real: −4.6. The lowest level is drier by 0.25 g/kg (FINDING). For sensible heat: law +0.6, temperature +1.5, wind +0.1, rest +0.2; real +2.4.

**Net heat into the open sea by part** (down): latent +4.6, sensible −2.4, longwave −2.3, sunlight +0.9, melting of falling snow −0.01. So the smaller loss by evaporation is mostly spent on more sensible and longwave loss. Single 10° bands move by −7.6 to +10.2, two equal years by up to 11.5.

**Warmth of the air:** 3.4 W m⁻² less latent heat; more sensible heat pays 50 % of it, less loss by radiation 52 % (sunlight takes a little back). Both of the expected ways happen, about equally.

**Other changes beyond the range**
- FINDING (more than twice the range): low cloud −0.009; cloud water and ice −1.1 g m⁻²; rain over the sea −0.11 mm/day; humidity at 850 hPa −0.15 g/kg (toward ERA5); temperature at 850 hPa −0.24 K (away from ERA5, already too cold); sea minus air at 2 m +0.10 K.
- Marginal: net balance at the top +0.70 W m⁻² (2.66 → 3.36, away from CERES 1.02); net surface +0.59; cloud cover −0.006; liquid; ice.
- Within the range: land temperature, all land rain (−0.14 mm/day), driest class (−10 mm/yr), India (+1.8 mm/day), outgoing longwave, albedo, cloud effects, map and zonal correlation of rain, rain belt, jets.
- Heat fluxes over the sea move toward NOCS in every band, sensible and latent; only the sensible heat at 20–40° N gets there (13.1 against 13.2). Tropical storms 19 → 13, for information only.
- No row of P4 or P5 changed between pass and fail.

**Not shown by this year.** Why the lowest air is drier is not separated here; *a guess:* less evaporation dries it, which then draws evaporation up again. Why clouds thin a little is not known. How a coupled sea would drift was not run; the net heat changes far less than feared, but that is one year with a held sea surface.

**How the reading went (openly).**
- My first measuring loop numbered the three parts of the hourly air 1 to 3 instead of 0 to 2, which would have left out one sample. Seen before any value was looked at; the wrong part and the table made with it are set aside in `out/ladder/misnumbered/`, unread, and the measuring was repeated. The script was not touched. The sheet was made once.
- The top and the surface changed by different amounts (+0.70 and +0.59). Checked after the sheet: in the gate's years 2–6 the two differ by −0.13 to +0.23 W m⁻², so 0.11 is ordinary.

**In plain words.** The new formula lets the sea evaporate less. By itself it would have cut the world's rain by 7 to 8 %, but the air over the sea became drier, and dry air pulls more water out of the sea. So a bit less than half of the cut remains: 3.5 %. The rain is closer to what is observed, but still about a fifth too much. The sea gains little extra heat, because what it saves on evaporation it mostly loses as warmth and heat radiation. Nothing broke, and nothing is switched on; that decision is the owner's.

## 2026-12-24 (southern-ocean-air) — Why the open sea 60–40° S takes heat from the air: the model's air there is 1 K too warm at the sea and too cold above 1 km (question 284; branch `southern-ocean-air`)

Reading only: no run, no repair, no default changed. Plan with its rules, committed before computing (e854102): `docs/plans/southern-ocean-air.md`. Tool `tools/southern_ocean_air.py` with self-tests; the code review's five findings were mended before any number was read. Output `out/southern-ocean-air/` (not in git).

**Finding.** The fault is the model's, not the ships'. About three quarters of the missing sensible heat comes from air that is 1.0 K too warm at 2 m. The sea repair took the exchange coefficient out of the gap and left the warm air as it was. The warm air is only the lowest 900 m; above, the model is too cold.

**1. The ships can be trusted here for the sensible heat, less for the latent heat.** Band mean, W m⁻² upward:

| | step 0 | step 1 | NOCS (ships) | ERA5 | NCEP R1 |
|---|---|---|---|---|---|
| sensible | −18.4 | −11.7 | 9.0 | 8.3 | 5.0 |
| latent | 87.4 | 77.1 | 47.0 | 58.8 | 48.2 |

- Verdicts: sensible "the gap is real" at both steps. Latent "the gap is real" at step 0, "real in sign, size uncertain" at step 1, because NOCS and ERA5 differ by 11.8.
- **Buoy SOFS, 47° S 142° E, 2010–2023** (Sreenath et al. 2025, Table 1): sensible 11.7, latent 67.5. In its cell NOCS has 12.3 / 68.7, ERA5 9.4 / 73.7, the model −13.4 / 114.1 (step 0) and −5.5 / 96.8 (step 1). One place, other years.
- NOCS is thin: 62 % of the cell–months never carry its good flag, and its own page calls its errors here possibly unreliable. All open-sea cells hold a value, so no cells are missing. In the best-flagged fifth NOCS and ERA5 differ as elsewhere (+1.3 and −10.2).
- ERA5 also reads ships and buoys, so the sources are not independent. The two disagree most in humidity (NOCS +0.34 g/kg, though at 10 m against 2 m), sea surface (+0.55 K) and wind (−0.67 m s⁻¹).

**2. The state** (year, band)

| | step 0 | step 1 | ERA5 | NOCS |
|---|---|---|---|---|
| sea − air at 2 m / 10 m, K | −0.36 / −0.44 | −0.38 / −0.42 | +0.64 / – | – / +0.82 |
| air at 2 m (NOCS 10 m), K | 281.47 | 281.48 | 280.31 | 280.68 |
| sea surface, K | 281.10 | 281.10 | 280.95 | 281.49 |
| humidity at 2 m (NOCS 10 m), g/kg | 5.26 | 5.01 | 5.27 | 5.61 |
| wind at 10 m, m s⁻¹ | 9.66 | 9.61 | 10.05 | 9.38 |
| stable air, share of the time | 0.60 | 0.58 | 0.34 | – |

- The warm bias at 2 m is there in every month: +0.9 to +1.1 K at step 0, +0.5 to +1.2 K at step 1; by band +0.7 to +1.2 K. The range of years 2–6 is 0.07 K.
- **The prescribed sea surface** is not a cause against ERA5 (the model's sea is 0.16 K warmer there), "a part" against NOCS (0.39 K colder).

**3. Parts of the gap** (reference − model, W m⁻², against NOCS / ERA5)

| | temperature | humidity | wind | exchange coefficient | rest, model side | rest, reference side |
|---|---|---|---|---|---|---|
| sensible, step 0 (+27.5 / +26.7) | **+20.1 / +19.8** | 0 / 0 | 0 / 0 | +5.0 / +5.3 | +1.2 | +1.1 / +0.6 |
| sensible, step 1 (+20.8 / +20.1) | **+16.5 / +16.1** | 0 / 0 | 0 / 0 | +1.9 / +1.6 | +0.7 | +1.6 / +1.6 |
| latent, step 0 (−40.3 / −28.5) | +0.7 / 0 | −21.1 / −6.5 | −3.8 / +1.1 | −12.3 / −18.1 | −4.9 | +1.2 / −0.1 |
| latent, step 1 (−30.1 / −18.3) | +1.2 / +0.7 | **−26.4 / −15.6** | −3.1 / +0.8 | +2.0 / +1.2 | −3.5 | −0.2 / −2.0 |

- Verdicts: sensible: temperature is the main cause at both steps (73 to 81 %). Latent: at step 0 coefficient and humidity contribute; at step 1 humidity is the main cause (85 to 88 %) and the coefficient is not one any more.
- *Humidity against ERA5 at step 0* is not dry air: the 2 m humidity is equal (5.26 and 5.27). The larger difference to the sea comes from the slightly warmer sea and the lower air pressure (below). At step 1 the air is also drier, by 0.26 g/kg.
- The small rests are partly sums that cancel: for ERA5's sensible heat, weather +2.6 and +3.5, its own formula −1.8.

**4. Where in height, and what goes with it**
- By the plan's rule "both stay open". The rule did not foresee what is there: **the difference changes sign.** Against ERA5 at equal pressure: +1.0 K at 2 m, +1.45 at 60 m, +1.6 at 925 hPa, **−0.9 at 850, −2.9 at 700, −3.3 at 500 hPa** (step 0; step 1 the same within 0.3). NCEP R1 has the same signs from 925 hPa up (+0.9, −1.7, −2.5, −2.8).
- Kind of weather: the sea is colder than the air for 66 % of the time (step 1: 63 %) against 37 % in ERA5: too many warm spells, both steps. Too few cold outbreaks (sea more than 2 K warmer) at step 0 only: 11 % against 19 %; step 1 15 %.
- **Added after the report was read, not in the plan** (`after`):
  - At equal heights above the sea the same picture: +1.4 K at 100 m, +1.1 at 500 m, −0.4 at 1000 m, −1.8 at 1500 m, −2.9 at 2000 m.
  - **The model's boundary-layer mixing carries heat down**: 49 to 54 W m⁻² through about 900 hPa at step 0, 45 to 50 at step 1 (upper values by season at step 0: 38 in summer, 70 in winter; for the span see "Follow-ups", 1). It warms the lowest three levels by 3.0 K/day and cools the layers near 780 and 690 hPa by 2.4 and 1.7 K/day. The sea takes 18 (12) of it; radiation, cold air flowing in and vertical motion use up the rest.
  - Its mixed layer is 2.1 km deep on the mean, ERA5's 1.0 km. The two are defined differently (critical Richardson number 1 in the model, Frierson et al. 2006), so the factor is not a measure of the error.
  - Surface pressure over this sea is 12 hPa lower than ERA5's (993 against 1005). This is not a local fault: the global mean is 975 against 986 hPa, lower in every latitude belt. The model's air has 1 % less mass (the case file starts from `surface_pressure` = 1000 hPa); at the same temperature that raises the saturation humidity of the sea by about 1 % (0.08 g/kg here).
- Budget and bias from month to month (48 band–months, which are not independent): in the lowest levels only radiation (r −0.8) and drying by convection (+0.7 to +0.8) go clearly with the bias; mixing does not (0.0 and −0.2). So the budget's variation in time does not confirm the candidate below.

**Candidates, none shown to be a cause**
1. *Too deep mixing in stable, windy air*, which stirs potentially warmer air down from above 1 km. For it: warm below and cold above, all year; the heat flux above; the known dry air. Against it: no link from month to month.
2. *Too few cold outbreaks from the south, too many warm spells*, tied to the wind field. For it: the shares above.
3. *Too cold air above 1 km for another reason* (radiation, clouds). It would not warm the lowest layer by itself.
A run with one thing changed would tell them apart; that is not part of this question. Saved T21 runs with a smaller critical Richardson number exist (`out/p4/q13res`, `docs/tuning.md`, 2026-11-26) and could be read first; not done.

**Follow-ups** (coordinator, the same day; from code, documents and small tables, nothing computed anew beyond sums of saved fields)
1. *The 4.7 W m⁻² left at the top of the column are frictional heating; no heat is lost.* The scheme gives the kinetic energy that mixing and surface drag remove back as heat, in the layer that loses it (`boundary_layer.rs`, "Frictional heating"); the budget term holds both. The mixing of heat itself is written as fluxes between layers and conserves c_pT + Φ to round-off. Moist terms do not enter: vapour is mixed on its own. Sampling is not it: budget and surface flux are both summed every step, and their every-step flux (−18.44) equals the saved map (−18.43).
   Evidence: heating of the column minus surface flux is +4.77 (step 1: +4.69), in no cell and month below −0.03, 2.2 W m⁻² for the globe, and follows stress times wind (r 0.91). So the downward flux is too large by the friction below the level. That share is not saved; if friction heats every layer it lies between 0 and 4.8: **hence 49 to 54 (45 to 50), not "about 54"**. The finding stands.
2. *Surface pressure:* question 288 below.
3. *The T21 runs with a smaller critical Richardson number are on disk* (1.4 GB, `out/p4/q13res`; T21, 2 years each, year 2 read then; dt 20 min, cloud and convection settings of 2026-11-26).

   | levels | Ri_c 1 | 0.5 | 0.25 |
   |---|---|---|---|
   | L26 | `q13scr/s1_ref` | `v1_ric05` | `q13bl/d_ric025` |
   | L30 (four lowest layers below σ 0.83 halved) | `v2_l30` | – | `v3_l30ric025` |
   | L32 (six layers halved) | `v4_l32` | – | `v5_l32ric025` |

   By their case files, runs of one row differ in `ri_crit` and output fields only; `d` came from an earlier program, whose difference is not checked. `ri_crit` sets **two** things, the depth and the strength of mixing in stable air. More such groups: 23 states in `out/p5/B` with 1, 0.5 and 0.25.
   - *Saved:* every 5 days T, q, relative humidity, p_s, surface temperature, ω, v; monthly 2 m temperature and humidity, sea surface, latent heat, pressure, lowest-level wind, mixed-layer height. *Not saved:* maps of sensible heat (global mean only), the wind component u, 10 m wind, budgets, hours. 
   - *What they can answer:* whether shallower, weaker mixing makes the lowest air cooler and the air at 850–700 hPa warmer over 60–40° S. That would support or weaken candidate 1. *What not:* depth and strength apart; the size of the effect in today's model; the sensible heat.
   - *A reading would need:* first the check that the T21 runs with Ri_c 1 show the same pattern at all, otherwise they cannot judge; a rule fixed beforehand (sign and size at 2 m, 925, 850, 700 hPa; three groups of levels must agree); the profile code made ready for the T21 grid; minutes on one core.
   - *Already on record from them* (`docs/progress/P4.md`): 40–60° S in winter, mixed layer 2081 m with Ri_c 1 and 994 m with 0.25; relative humidity 0.673 and 0.761 (observed 0.819). So the dry air there does respond.

   *A depth defined alike in model and ERA5:* the height where the bulk Richardson number, counted from the ground, first passes 0.25 (Vogelezang & Holtslag 1996, as used by Seidel et al. 2012, JGR 117, D17106, read on 2026-11-26). It needs T, q, u and v by height at single times. In ERA5: the open ARCO copy has 37 pressure levels, to be read in the model's layers so that both are equally coarse. In the model: **not possible from saved years, because u is not in the snapshots**; it needs `u` in the output of a later run. From what is saved, only a depth without wind can be had (height of the strongest rise of potential temperature or fall of humidity), too coarse near 850 hPa, where the layers are 670 to 890 m thick, and blind to wind stirring.

**Certain:** sign and rough size of the sensible gap; temperature as its main part; the bias in all months, warm below and cold above, against two reanalyses. **Uncertain:** size of the latent gap (12 W m⁻² between the references); the values between 2 m and 925 hPa, where the open ERA5 copy has few levels. **A guess:** every "why" of the warm air.
**Limits:** one model year per step; references of other years; ERA5's hours are 360 samples (they match its climatology to 0.03 K and 0.3 W m⁻²). Not opened: Bharti et al. (2019), Berry & Kent (2009, 2011).

**In plain words.** South of 40° S the ships, a buoy and the weather archive agree: the sea warms the air. In the model the air warms the sea. The new sea formula made that smaller, but it could not cure it, because the model's air just above the water is one degree too warm. Higher up, above about a kilometre, the model's air is two to three degrees too cold. It looks as if the model stirs the air too deeply and brings warmth down from above, but this reading cannot prove it.

## 2026-12-24 (mixing-depth-reading) — Does shallower mixing cool the lowest air and warm the air above, 60–40° S? Reading of saved T21 runs (branch `mixing-depth-reading`)

Reading only. Plan with its rule, committed before any temperature was read: `docs/plans/mixing-depth-reading.md` (32e156a). Tool `tools/mixing_depth.py` with self-tests, reviewed. Output `out/mixing-depth/` (not in git).

**Step 1, runs with `ri_crit` 1 only: the pattern is there in all four groups.** Air minus sea surface, model minus ERA5, year 2, K:

| | 60 m | 925 hPa | 850 hPa | 700 hPa | 2 m |
|---|---|---|---|---|---|
| L26 | +1.50 | +1.81 | −0.19 | −2.25 | +0.99 |
| L30 | +1.59 | +1.75 | −0.47 | −2.55 | +1.16 |
| L32 | +1.75 | +1.97 | −0.12 | −2.45 | +1.26 |
| P5 (mean of 8) | +1.51 | +1.90 | −0.10 | −2.21 | +0.98 |
| for comparison T42, step 0 (question 284) | +1.45 | +1.63 | −0.94 | −2.85 | +1.00 |
| noise N of a pair (95 %, 11 runs) | 0.25 | 0.32 | 0.34 | 0.66 | – |

- Trial on the unchanged runs: false alarms 1, 1, 0, 0 of 11; every height is used. No drift between the years (at most 0.07 K).
- N in the half-years: May–October 0.25, 0.30, 0.34, 0.77; November–April 0.40, 0.53, 0.61, 1.02.
- *Noted before step 2:* at 850 hPa the difference from ERA5 is smaller than the noise in three groups. There 20 % of it is next to nothing, so "yes" rests on the noise alone, and the share says little. The rule stays.

**Step 2, `ri_crit` 0.25 minus 1: verdict "only below".** With less mixing the lowest air cools in every group; warming above is not shown. **Depth and strength of the mixing are not separated:** `ri_crit` sets both. Change, year 2, K (share of the difference from ERA5 that it takes away):

| | 60 m | 925 hPa | 850 hPa | 700 hPa | 2 m |
|---|---|---|---|---|---|
| L26 | −0.78 (52 %) | −0.45 (25 %) | +0.27 | +0.33 (15 %) | −0.39 |
| L30 | −0.85 (53 %) | −0.53 (30 %) | +0.19 | +0.43 (17 %) | −0.53 |
| L32 | −0.89 (51 %) | −0.65 (33 %) | +0.07 | +0.08 (3 %) | −0.54 |
| P5 (mean of 8) | −1.06 (70 %) | −0.78 (41 %) | −0.16 | −0.12 (−5 %) | −0.58 |
| word, all four groups | **yes** | **yes** | undecided | undecided | beside |

- **Below:** 60 m cools in each of the 11 pairs (−0.75 to −1.24 K, N 0.25). By group it does so in both half-years, beyond their noise, and in all four rows of latitude (rows have no noise of their own). At 60 m half or more of the warm error goes, at 2 m about 40 to 60 %.
- **Above:** no change beyond the noise, and the signs differ (three single pairs up, P5 down). "Undecided", not "no".
- *After the reading, not in the rule:* the eight P5 pairs give 700 hPa −0.12 ± 0.34 K (95 %, from their own spread). So there the warming is at most about +0.2 K, a tenth of the 2.2 K that are missing. The cold air above 1 km is then mostly not the other side of the mixing and needs its own cause (candidate 3 of question 284).
- **Did the setting act?** Yes: mixed layer 1637–1735 → 831–903 m (partly by definition).
- **Beside, no verdict:** humidity at 2 m +0.17 to +0.19 g/kg; latent heat −11 to −14 W m⁻² (the T42 model has 18 to 40 too much there). `ri_crit` 0.5 lies between in P5 (−0.63 K at 60 m) and in `v1` below (−0.43), but `v1` has +0.45 and +0.90 K above, more than any run with 0.25: one pair, other program.

**What it means.** Mixing (depth and strength together) is a real part of the warm air near the sea at T21. The picture "warm air stirred down from above 1 km" is only half confirmed, because the air above does not answer clearly. It does not say that `ri_crit` should be changed: the same runs lost low cloud over 45–60° S (0.407 → 0.359, observed 0.599) and rain pattern (0.704 → 0.623; `docs/progress/P4.md`, L26). The size in today's T42 model is unknown (old exchange over the sea, 20 min step, clouds of that time).

**Longwave, freeze before the one judging (branch `lw-dry-repair`, 345a810; three main checksums recomputed by the coordinator): accepted.** Self-test and rehearsal are owed first; both clean, the judging follows without another word.
- Confirmed: the worker's four hardenings of the ladder step (tests that need the Rust key; a missed exact test; a part more than a third unjudged; rows without numbers).
- Ruled before the judging: a missed addition is named but does not stop ladder step 2, which runs at one fixed CO₂ amount (E, 1600 → 3200 ppm in moist tropical air, is expected to be missed: +1.2 against 0.7). Exception: A, A′ or D missed on the Earth columns comes to the coordinator first.

**243d: path B, by the owner in person, 20:55** (through the advisor, who had explained both paths): the vapour is improved first. It replaces answer 1 above; answers 2 to 5 stand. The judging had not started; `held` and `earth` are unopened.
- Frame: one extra computed class per interval for the strongest vapour lines, only in intervals without CO₂ classes, at most 44 terms; change and gate written first (part 4 by vapour group on the practice columns, every earlier gate row and parts 1–3 still met); at most two fit rounds; gate missed: the judging follows on the form as it then is; the verdict's first lines carry the full count of changes made after seeing errors.
- The freeze of 345a810 is kept as a record, not used. The gate goes to the advisor before anything is computed.

**Speed later** (owner, through the advisor, about 21:00): no speed work until the model's accuracy is satisfactory. So it is no line of its own; cost is still measured with every repair, and the missed cost row stays missed.
- **Ruled, 21:05:** the timing of N = 2 is stopped and postponed; it was stalled on the busy machine and held up four lines. Tries that count so far: 84.4, 83.2, 83.1 ms per step (every step) against one of 64.2 (every second): no verdict. Started instead: mixing-depth reading, switch test, smooth-snow tests, preparation of the year at 7.5 min.
- **Clean-up on the owner's request:** worktree `scratchpad/wtA` (its uncommitted changes archived in `out/archived-worktrees/wtA`, restored once as a check) and two old regress copies removed. The protected outputs are all there.

**Longwave, correction (worker, 24 December, late evening):** "parts 1 to 3 met on the practice columns" was too strong; it rested on 10 dry columns. Over all 60, the row "dry, down, largest" is 30.9 W m⁻² against 12, by one column (dry, 3 bar, 320 K throughout, 1600 ppm; the next largest error is 8.0; today's scheme is off by 104 there). Cause: one CO₂ strength per interval in 850–1250 cm⁻¹; the vapour change cannot mend it. Found because every gate row is now tried on the present form first. How the gate treats it: with the advisor; told to the owner.

**Mixing depth over the Southern Ocean, read at T21 (branch `mixing-depth-reading`, 9bcfe7e, #173; step 1 committed before step 2): "only below".** Less mixing (`ri_crit` 0.25 for 1) cools the lowest air in all 11 pairs, by 0.8–1.1 K at 60 m, half to two thirds of the warm error. The cold air above 1 km does not change beyond the noise and probably needs its own cause. No repair: the same setting made low cloud and the rain pattern worse. Goes on the list of causes for the tuning.
**Ordered, 21:06: the new longwave form in Rust,** key off by default, tables as data so that the vapour class can still be added (branch `lw-few-band`; not judged, not in an Earth run).

**Gate of path B: the advisor's wording, waits for the owner's yes in person** (plan 10.18, 9ee8a80, otherwise sound). (1) Rows on columns without vapour must come out equal to the present form's to rounding, since the change cannot move them; a difference is a fault. (2) Such a row that is already missed is named with its cause and counts neither for nor against the gate; in the judging it counts as written. (3) Every row with vapour stays as written.
- *Refined by the worker, accepted:* 3 of the 60 "dry" practice columns hold a trace of vapour (0.004 kg m⁻²). Equality is asked of the 57 with exactly none; a row missed only there counts neither way; over the 3 others it counts as written.
- Before the fit every row is printed for the present form over its full set. The weak corner (hot, dry air with much CO₂ in the column) is named by column amount and temperature now; the judging prints part 1 with and without it; no column leaves the judging.
- **Now possible: part 1 is missed on the unseen columns.** Then no ladder step, back to the owner. The worker also expects the gate to be missed above 120 mg/kg (five practice columns at 0.3 bar).
- #171 and #172 are not merged: the merger session has the owner's direct instruction to ask them when a criterion or SPEC.md changes, and waits for their yes.

**Owner, 2026-12-24, late evening:** the old build files are deleted too; questions about the rulings go to the advisor (Fable), also in future.
- *Standing rule:* questions about rulings go to the advisor marked "DECISION"; the answer is recorded as the owner's decision, given through the advisor. The matters the owner reserved by name still go to the owner.
- *Gate of path B:* it was the question open at that moment; the advisor's wording above, with the refinement, therefore holds. The fit is free once the full row table is committed and no row with vapour is already missed.
- *Deleted:* `ToyClimateModel/target/p1fix`, `wt`, `wt_de09870`, `tcm-wt-fable-cloudwater/target` (12 GB, build files only; the saved year of #65 is untouched).
- *Confirmed by the owner, 21:13:* the advisor answers the coordinator's questions regularly; the owner asks from time to time for the status (where it is heading, what is missing, how long until the goal). The advisor's reservation on entry (52) is lifted. It sends back to the owner what weakens a criterion of the owner's own rule, changes a default or cannot be undone; the opening of the unseen longwave columns goes to the owner too. Standing status list for both: `tcm-mail/STATUS.md`.

**Question 289, column test (branch `convection-switch`, aa8af13; limits frozen in f11bf4b before the changed columns): a common origin is REFUTED.** Humidity trigger off cures the one-step showers (rain at every step) and not BOMEX; the non-raining mixing on cures BOMEX and not the showers.
- *Read after the result, no verdict:* the two are still linked. With the trigger on, the mixing too runs in one-step pulses counted in steps (flux 4.32 at 15 min, 2.15 at 7.5 min, one pulse in the judged hours); with both changed it runs steadily.
- *Cost in the column:* trigger off fills S2 with convective cloud for good (sunlight −105, longwave −26 W m⁻²), since the cloud numbers were tuned with the cloud there one step in sixteen; the mixing dries the lowest 400 m further. The Hadley collapse of 22 November was seen with the mixing on and the trigger not yet built, so it belongs to the pair; the mixing with the trigger has never run in 3-D.
- No repair, no proposal now: first the year at 7.5 min, with the exits counted on the globe.
- *Advisor, for after that year (advice; any repair is the owner's to order):* one at a time, column first. (1) The trigger's strength as in its source (zero at the threshold) for the on/off switch; judged on convergence with the time step, rain statistics and budgets, not on Earth's radiation, since frequent convection needs the convective cloud tuned anew. (2) Slingo's 3 h mean only if the cloud still blinks. (3) The non-raining mixing last, with a rule of its own and a 3-D check.

**Correction, vegetation and land evaporation (advisor, checked against SPEC.md §9.4.10):** it was said, also to the owner, that the excess evaporation of land (0.735 of its heat against 0.445) belongs to the vegetation milestone. PV as specified sets albedo, snow masking, roughness, bucket capacity and the bare-soil part of β; it has **no resistance of plants or canopy**, so it would probably not cure it. That would be an addition to the plan, the owner's to order.
- **Question 290, a reading, ordered:** published resistance forms without Earth plant types; whether the cover can be held at a map during the tuning, and what that costs; four ways side by side. Steps 8–10 stay paused.

**Owner to the merger session, reported by it at about 21:20:** it follows the coordinator's merge orders. It takes the coordinator's order as sufficient from now on, also where a criterion, SPEC.md, a default or the tuning is touched; #65 only with the owner's release named in the order. *The coordinator's own duty is unchanged:* a default, the tuning and #65 go to the owner first; questions about rulings and wordings to the advisor; every order names what it touches and whose decision it is.

**Longwave path B, result (branch `lw-dry-repair`, c320da1, plan 10.19): better, but the gate is MISSED after both rounds,** 8 of 139 rows (before 16), all in part 4 above 10 hPa in wet high air. Practice columns, rms of the cooling, limit 0.5 K/day: up to 8 mg/kg 0.35 (met), 8–120 0.91 (before 1.12), above 120 2.96 (4.74). Round 5 stands by the rule, 42 terms; no further change of form.
- By the owner's frame the one judging follows on this form. Rehearsal and freeze are ordered; **the go to open the unseen columns is asked of the owner in person,** since it cannot be repeated. Expected: part 4 missed, part 1 open (three unseen columns in the hot, CO₂-rich corner, by inputs), parts 2 and 3 met.

**Smooth snow (PR #174, acc99cc): NOT PASSED, ready as an option switched off.** C4 on record is 0.010 and 0.039 W m⁻², not 0.03 (rounding slip in the worker's record, same runs; the word stays "undecided"). For its Earth year both years compared must write `tauu_sea` and `tauv_sea`; entered in `docs/plans/earth-ladder.md` for every year from step 2 on. Convection switch test: PR #175.

**Question 290 answered (branch `vegetation-tuning-reading`, c05296a; reading, no recommendation).** No resistance of plants is planned or built. In the records the vegetation **raises** the latent heat of land, 62 → 73 W m⁻² (X-BASE 39), rain 89 → 101 as heat (GPCP 62); it makes this fault larger, not smaller.
- Smallest published form: one resistance in series on the same bucket (Milly & Shmakin 2002; 67 s/m for all plants, fitted to river runoff). Its effect over a year in our model is not known (the soil re-wets, question 254b).
- A held cover map: the code reads a map but has no "hold"; about 30 lines (estimate); the map file must be made (Copernicus 2019, CC BY 4.0). With the model's own map the net balance moves by +2.6 W m⁻² and global rain to 3.42–3.44 mm/day (filter 3.4).
- Four ways side by side in section 4 there; the choice goes to the owner with the tuning decision.

**Year at 7.5 min started 2026-12-24 21:25** (`globe-step-year`, binary from 5eef70d, 30 + 365 days, 6 threads; end expected between 02:45 and 06:00, then a 60-day twin at 15 min). New keys on against off: bit for bit.
- **Question 291, open, a trace ordered:** main no longer repeats the gate's saved day 5 from its cold start bit for bit; the gate's binary of 17 December does. The two agree after step 1 and differ in the last saved digit after step 2, which looks like rounding; which change did it is not known yet. The run goes on: it is compared with the spread of five gate years, not bit for bit.
- *Probable cause of 291, already on record:* PR #72 (the Sun's longitude on a tilted planet, merged 2026-12-18 after the freeze; a real, accepted correction, sunlight per latitude at most 7·10⁻⁴ W m⁻² over the year; ruled then: no rerun). Whether it is the only change is being tested on the full-precision state.

**Vegetation and the tuning, advisor's view (advice; the choice is the owner's):** it withdraws the held map on its own. Order of preference: (a) plant resistance as a repair with its own rule and rung, vegetation scheme off, cover as an input map; then tune; (b) tune without, vegetation later, a second tuning accepted; (c) held map without resistance; (d) responding vegetation. (a) goes to the owner only if an offline test shows that it moves the year's sum; otherwise (b), with the land excess recorded as a limitation.
- **Question 292, ordered, offline only:** the bucket of question 254b with the published 67 s/m, and what makes the spring excess (Europe in April 130 against 38 W m⁻², too much for this resistance).

**Longwave, freeze ready (d84c017, plan 10.20): round 5, 42 terms, 28 files with sums, no verdict file, unseen fluxes unopened.** Rehearsal on practice columns: 39 rows by the `judge` command and 54 rows by its reading and rules agree with the gate; *not* compared this way: CO₂ gate, exact tests, rows only the gate has. The coordinator read the first lines and the list of files. Waits only for the owner's go, asked for in person at about 21:30.
- **Owner, 2026-12-24, in person:** yes, the unseen cases are opened and the final judgment is run. Ordered at once, one run, exactly as frozen.

**Merge order, 2026-12-24:** #173 (head e252d91), sent to the merger; reading, tool and progress only. #171 and #172 were merged on the owner's direct yes (main 9e8435c, checks passed).

**LONGWAVE, THE ONE JUDGING: FAILED (149f8c5; full text `docs/plans/lw-dry-repair-verdict.txt` on `lw-dry-repair`; read by the coordinator). The owner's part 2, "moist air no worse than today", is missed.** Run once, as frozen, exit 0, every column complete.

| part | result | key row |
|---|---|---|
| 1 dry air | met | down, largest 6.3 W m⁻² (limit 12); met with and without columns 30, 37, 43 |
| **2 moist air no worse than today** | **MISSED, 4 rows** | all are heat radiation to the ground on the `earth` columns |
| 3 CO₂ warming | met, every row | – |
| 4 cooling above 50 hPa | met, narrowly | rms 0.475 K/day (limit 0.5; today 2.23); by group still outside above 8 mg/kg |

- The four rows [W m⁻²: new, limit, today]: rms of all moist 4.63, 2.70, 2.50; mean at vapour 3–5 kg m⁻² +5.21, 3.98, 2.98; 5–10 +3.63, 2.30, 1.30; above 40 +7.69, 2.08, 1.08. The means are too much radiation to the ground.
- Met in part 2: outgoing radiation, rms 1.30 on `earth` (today 5.28), 1.78 on `held` (11.32); radiation to the ground on `held` 5.66 (10.30).
- **Consequence, fixed beforehand:** no ladder step; back to the owner in person. No repair, fit or explaining run until then.
- *The forecast was wrong:* part 4 missed and part 2 met were expected, the reverse came. The practice rows had shown an error of the same size (5.63), but its limit there was 10.8, because today's scheme is poor on those columns. The rule "no worse than today" thus had little force on the practice columns; nobody saw it beforehand, the coordinator included.
- **Advisor's view (advice; the way on is the owner's in person, asked 2026-12-24 at about 21:45):** the form is better than today nearly everywhere and worse in one flux on one kind of column. The practice set held no Earth-like warm moist air; the advisor names its own share in not seeing that.
  A. Diagnosis on the columns now seen, nothing fitted: the error split by interval, term and vapour, and the fitted continuum replaced by the reference's own. *Its guess, to be tested:* the fitted continuum is too strong in warm wet air.
  B. Then one more version, one change (the continuum computed from its source in place of fitted), practice columns with Earth-like air and limits in W m⁻², new unseen columns drawn before the fit, the owner's rule unchanged, one judging, written beforehand as the last for this form.
  C. No Earth year with the failed form now. D. The smooth-snow year could go first, on top of step 1, if the owner allows the change of order.
  *Honest beside it:* the reference's own flux to the ground differs by about 5 W m⁻² in the wettest air between two versions of the published continuum. The rule fixed the reference beforehand; the verdict stands.

**Question 291 closed (branch `bitwise-repeat`, e7a9020): PR #72 is the only cause.** Main with only `orbit.rs` turned back repeats the gate's saved fields over 5 days bit for bit (54 of 54 files; 2 steps in double precision 257 of 257). A change of value, not rounding: absorbed sunlight by up to 0.016 W m⁻² at step 2; accepted and ruled on 2026-12-18.
- **Question 293, open, repair of a tool ordered:** cargo can return an old program when several source trees share one target folder, and `scripts/regress` builds its references that way. No wrong past result is known. First the programs of the running year and of the sea year are checked against clean builds; then one folder per reference and an Earth anchor case of 12 steps.

**Question 292 (branch `vegetation-tuning-reading`, cdd3f72; limits before the first number): a plant resistance is UNDECIDED by its rule,** though not without effect. Offline, 67 s/m takes 4.6 to 13.7 W m⁻² off the land's year of evaporation, out of an excess of 24 (rule for "worth a repair": at least 6 in all four variants; one has 4.6). Dry land hardly changes.
- Europe in April (130 against 38 W m⁻²): net radiation is right (94 against 91); the ground is nearly full from winter rain about twice the observed, and mild air supplies most of the heat. The resistance would take a third to a half of it; the rest belongs to the mild, wet winters (question 196).
- Goes to the owner with the tuning decision.

**Merge order, 2026-12-24:** #173 merged (3127ad2, checks passed). #174 (head afe4703) ordered: smooth snow, option off, NOT PASSED; the option by the owner (entry 46), the B2 wording by the owner through the advisor (entry 52). #174 merged (9b63892). #175 (head 00f349b) ordered: documents, test code, tool; no model behaviour. #175 merged (35d6673). #176 (head e2373f6) ordered: questions 290 and 292, the entries of the evening.
- *293, step 1:* the running year's program equals a clean build bit for bit (new keys on, off, and the year's own case); the sea year's program too with its key on, off still running. All 169 saved programs found come from one source tree each.
- *Seen on the way:* a run started twice into the same folder doubles its climatology sums and its table without a warning (a control folder of the 7.5 min year; the year's own folder was written once, checked by the coordinator). Not repaired; a refusal or a warning would be the cure.

**Longwave form in Rust, built, off by default (branch `lw-few-band`, 89a6157; no PR, no SPEC.md text).** As a copy of the Python it meets every limit fixed beforehand: fluxes within 0.00025 W m⁻² (limit 0.005), layers within 0.00016 K/day (0.01), key off bit for bit. The table in it is round 3 (36 terms), not the judged round 5; the form is data, the continuum one function.
- **One more miss of the form, not of the copy:** the standing P3 criterion 2 of SPEC.md (within 8 W m⁻² rms of RRTMG over 378 columns) reads 8.88 for outgoing radiation, 8.33 with CH₄ and N₂O; today's scheme 3.60. It comes from 12 columns at 310 K with more than 0.1 kg/kg of vapour, outside the form's stated range; without them 6.59. Recorded as missed; a next version is read against it before its judging.
- Rough cost: T21 with 36 terms 16.0 s against 11.7 s for 2 days, one try on a busy machine; no fair timing yet.

**OWNER'S DECISION, 2026-12-24, late evening, through the advisor: one last version of the formula, and yes to the snow year.** The terms they were shown (advisor's wording):
1. Diagnosis first on the columns now seen, and on the 12 hot, wet P3 columns; reported before the form is changed.
2. One last version, one change: vapour absorption in warm, wet air computed in place of fitted. If the diagnosis points elsewhere, back to the advisor before any other change.
3. Practice columns include Earth-like warm, moist air; practice limits are absolute (W m⁻²).
4. Before the judging: read against the standing P3 criterion 2 and the Earth columns now seen; every row first run on today's model.
5. Freshly drawn unseen columns; the owner's four conditions unchanged; one judging; the opening needs the owner's go in person.
6. **If it fails, the formula is put aside.** No Earth year with the failed form meanwhile. Told to the owner: roughly 3 to 5 days.

The smooth-snow year runs now, on top of step 1, still "not passed" by its own rule. Not chosen: Earth years with the failed form; putting the longwave aside now. Both ordered at 22:50.

**Merge orders, late evening:** #176 merged (6c938a5). #177 (head 5ce93f8) ordered: regression script repaired and today's Earth added to it (question 293); scripts only. #178 (guard against a second run into the same folder) follows with #177 already in it. *Found on the way:* `moisture_budget.json` keeps only the last part after a true continuation; 103 saved budgets checked, none affected; repair ordered.

**Smooth-snow Earth year started 2026-12-24 23:01** (ladder step 4 on step 1; branch `ladder-snow`, e67af36; program from 6c938a5, sha256 4792acd1…, 4 threads; end expected 04:00 to 07:00). Snow key off, sea key on: three days bit for bit equal to step 1's program, commit line apart. Prediction, D rows, reading and ranges committed before the start (section 6 of the ladder file there). Sensible heat predicted [W m⁻²]: Greenland +15.0, Antarctica +16.5, open land north of 50° N +5.1, forest cells +2.1.
- *Known beforehand:* open land north of 50° N differs by 3.8 W m⁻² between equal years, so one year can hardly place it; the ice sheets it can. Summit differs by 12 W m⁻² between equal years and says little.
- #177 merged (533b443), #178 merged (d5c9ea5), #179 (head 9db09a0, moisture budget continued after a restart) ordered.

**Longwave, diagnosis (lw-dry-repair 0965846, plan 10.21 and 10.22; rule fixed before the look): "ELSEWHERE", the continuum alone does not carry the miss.** Stopped as the owner's term 2 says; asked of the advisor as DECISION, nothing runs until then.
- With the source's continuum put in, the flux to the ground moves from +5.2 to +7.9 W m⁻² at 3–5 kg m⁻² and from +7.7 to −3.6 above 40. The fitted vapour lines and the fitted continuum balance each other's faults: lines too strong at 350–580 cm⁻¹, continuum too strong and lines too weak at 980–1250. So it is all water vapour, not one part of it.
- Two versions of the published continuum differ in this flux by 5.8 W m⁻² above 40 kg m⁻²; the row's limit is 2.08.
- P3 criterion 2: in the 12 hot, wet columns the form is 3 W m⁻² from line by line, RRTMG 34. The miss reported this evening is there mostly the reference's; the criterion stays as written.
- Draft: all vapour absorption computed, nothing fitted, 54 to 63 terms in place of 42.
- Fault of our line-by-line reference: no self-broadening above 100 hPa; outgoing radiation up to 1.7 W m⁻² too high in very hot, wet columns, at the ground under 0.02. The verdict's four rows are not affected.

**Decision on the longwave, 2026-12-24, 23:28 (the owner's, given through the advisor):** the draft "all vapour absorption computed, nothing fitted" **is the owner's one change.** No condition of the owner's is touched; the 44 terms were the frame of path B and go. The advisor tells the owner the cost (whole step × 2.5–4.5, not timed) so that they can stop it.
1. Last version, one judging; terms 3 to 6 unchanged. Every choice that is left (class limits, grid, averages, overlap) written down with its reason before computing, from spectra alone where possible. No fitted constant comes back.
2. The smallest number of classes that meets the practice limits, at most 4 per interval, two tries, 64 terms. Missed after two tries: no judging, the formula is put aside, back to the owner.
3. P3 criterion 2 unchanged; beside it the row against line by line and without the 12 columns. Missed only through those 12: to the owner in person. *For that note:* today's scheme is itself about 26 W m⁻² from line by line there, so its pass is agreement with RRTMG's fault.
4. Practice limits: the judging's numbers less the sampling spread (resampled over the 160 seen Earth-like columns). The difference between two versions of the continuum is information, no allowance.
5. The reference's missing self-broadening is mended for all new columns.
- *Plan 10.23 committed (b478575) before anything was computed; accepted.* Two tries: 54, then 64 terms, each further class where the spectral error falls most. Estimate: freeze ready on 25 December between midday and late afternoon (the new reference columns take about 22 hours of one thread). Likeliest reasons for a miss on practice, named now: part 4 and addition E, both missed by round 5 there. "Dry, down, largest" (hot dry air with much CO₂) cannot be met by any change of the vapour; named on practice, counted in the judging.
- **Known before the opening, from inputs only:** 21 of the 240 judged new columns lie in the hot corner with much CO₂ (air above 300 K, more than 25 kg m⁻² of CO₂), 6 of them dry; two are of the kind of practice column 73 (+30.9 W m⁻², limit 12) with nearly twice its CO₂. Part 1 will therefore probably be missed through the frozen CO₂ part, whatever the vapour does. The columns stay as drawn, no cure is looked for. What a miss in this corner alone would mean goes to the owner before the opening.
- *The corner on seen columns (plan 10.24):* the form is beyond 12 W m⁻² in 1 of 171 dry cases, today's scheme in 148; column 73 +31 against today's +104. Cause: one CO₂ strength per interval at 850–1250 cm⁻¹ absorbs too much. Air that cools with height keeps the limit up to 152 kg m⁻² of CO₂; air of one temperature crosses it at 320 K between 47 and 74. A miss is therefore likely, not certain. No case of the repository lies in the corner (largest 18.6 kg m⁻²). Proposal before the owner, asked in person by coordinator and advisor: missed only there and everything else met = "not passed", named, off, Earth years allowed; own repair later.

**Last longwave version, try 1 (54 terms, lw-dry-repair d40eb0b, plan 10.26; 2026-12-25, 00:30): practice limits NOT MET, 5 rows; try 2 (64 terms) runs, the last one.**
- *Repaired on the seen columns:* all four rows that failed the judging are inside its limits (ground flux rms 4.63 → 1.61, limit 2.70; above 40 kg m⁻² +7.69 → +1.52, limit 2.08).
- *Missed:* CO₂ doubling 1600 to 3200 ppm in moist tropical air (+0.711 of 0.70 on the seen, +1.04 and +1.09 on the 104) and the cooling above 50 hPa on the 104 (rms 0.66, 0–5 hPa −0.65, limit 0.5; on seen `earth` + `held` 0.36). Both were known misses of round 5 on the same columns when the rule was written.
- *The coordinator's oversight, named before try 2 is known:* the additions block nothing in the judging (ruling of 24 December) but count in the practice rule. The rule stays as written; whatever is done after a second miss is the owner's.
- **P3 criterion 2 is missed by the line-by-line code itself (8.35 of 8 against RRTMG);** a perfect scheme would fail it. New form 9.79 (9.04 with CH₄ and N₂O), 2.96 against line by line; today's scheme 3.60 and 8.73. The criterion is the owner's; not urgent.
- *Fixed before the numbers of try 2 (advisor, 00:35):* should the owner allow a judging although practice is missed, the smaller form (54) is judged, unless 64 terms meets a counting practice row that 54 misses. The advisor names the hole in the practice rule as its own too and would recommend to the owner to let the one judging run: a blind judging with unchanged limits cannot give a false pass. The decision is the owner's in person.

**LAST LONGWAVE VERSION, TRY 2 (64 terms, lw-dry-repair e910ac7, plan 10.26 and 10.27; 2026-12-25, 01:26): PRACTICE LIMITS NOT MET, 6 rows. Both tries are used: no judging, the formula is put aside, back to the owner in person.** The new unseen columns are unopened.

| missed or near | columns | limit | today | round 5 | 54 terms | 64 terms |
|---|---|---|---|---|---|---|
| part 2, ground flux, 20–40 kg m⁻² [W m⁻²] | seen `earth` | 1.515 | +0.51 | +1.21 | −1.30, near | **−1.77, missed** |
| the same | `warm` | 1.515 | +0.83 | +1.36 | −0.95, near | **−1.54, missed** |
| part 4, rms / 0–5 hPa [K/day] | the 104 | 0.5 | 3.27 / −3.47 | 1.00 / −0.90 | **0.66 / −0.65** | **0.62 / −0.63** |
| CO₂ 1600 → 3200, top / tropopause (addition) | the 104 | 0.70 | +0.60 / +0.51 | +1.00 / +1.02 | **+1.04 / +1.09** | **+1.00 / +1.04** |

- *Repaired:* the four rows that failed the judging, ground flux on seen `earth`: rms 4.63 → 1.46, above 40 kg m⁻² +7.69 → +0.61 (64 terms). Part 4 on seen `earth` + `held` 0.34 of 0.5 (today 2.23). Against line by line over the 378 P3 columns: outgoing 1.8 to 3.0 W m⁻², today's scheme 8.7.
- **The rule of 00:35 for which form would be judged gives 64 terms** (it meets one counting row that 54 misses, by 0.03). That form already misses an owner's row on the seen columns; in 59 to 93 % of resampled draws it would miss it again. The coordinator does not change that rule after the result. So a judging would now probably be a judging known to fail, which is not what was in view at 00:35.
- **Advisor (01:27; advice, the word is the owner's in person):** no judging; its picking rule of 00:35 forgot rows lost, it stands and is not mended afterwards. The new unseen columns stay sealed; their references are computed since 04:22 (all columns present; only counted, no value looked at). The question of the hot CO₂ corner falls away.
  To put to the owner: (i) put aside entirely; (ii) *a change of the owner's own term 6:* one Earth year as information, a side branch and no ladder step, nothing measured or tuned on it, never called passed, only to learn whether a better longwave moves the Earth's known faults; (iii) a new line later with its own rule. Both lean to (ii), and only if (iii) is open at all. For (ii) the form (54 or 64 terms) is the owner's choice, recorded as made after the result.

**Earth year at half the time step (question 285, PR #180, `docs/plans/time-step-convergence.md` 12; 2026-12-25, 03:45): read and checked by the coordinator; exit code 0 for the year and the twin.**
- *By the limits fixed before the run:* net at the top 2.49 against 2.84 W m⁻², −0.35 ± 0.46: **does not matter.** Longwave +1.27 ± 0.54 and sunlight +0.95 ± 0.93: undecided, partly cancelling. Between 20° S and 20° N the longwave changes (+3.0 ± 0.9).
- *Meaning for the tuning:* the balance does not hang on the step, but its two parts may; a tuning is made at a fixed step, and the step is written beside it.
- *Convection:* tropical showers last 1.5 steps at both lengths, and 98 % of their ends are made by the humidity trigger. So the column's finding (question 289) holds on the globe. A mean over the rain would treat the result, not the cause.
- **A third step length (3.75 min, about 12 h): not ordered; the coordinator proposes "not now"** and asks the advisor. Reason: the showers' cause is found, and a repair of the trigger would make the reading old.
- PR #180: diagnostics only, all keys off by default, state bit for bit unchanged; content checked, checks green, **merged as aba5f49, checks of main passed.** The lost bitwise repeat of the gate named there is already explained (question 291, PR #72).

- **Decision (through the advisor, in the owner's place, 2026-12-25): no year at 3.75 min now.** The test of a repaired trigger gets both step lengths instead.
- *Advice, for the owner's word:* a fourth repair, the trigger's strength as in the source, is written and tested in the column first, by a rule fixed beforehand and at both step lengths, **before** the years of the rain forms (step 3). If it passes, it takes a place on the ladder ahead of step 3; if not, step 3 goes ahead as planned. Reason: rain forms would otherwise be read on a convection that depends on the step just where they act. Nothing is started; adding a ladder step is the owner's.

**Smooth-snow Earth year (ladder step 4 on step 1, PR #181, `docs/plans/earth-ladder.md` 6a and `earth-ladder-step4-sheet.md`; 2026-12-25, 04:38): read and checked by the coordinator; exit code 0, every "must hold" row met. Status unchanged: NOT PASSED (C1), option off.**
- *Sensible heat, real / predicted [W m⁻²]:* Antarctica +3.6 / +16.5 (r = 0.22), Greenland +6.5 / +15.0 (r = 0.43); open land and forest north of 50° N not to be told from the weather. The sign is right, the size is not: the prediction held the wind, and the 10 m wind over the ice rises by 60 to 70 % (likely the reason, not shown).
- *Stations:* the heat at the South Pole goes 54.0 → 49.2 (estimate 17.8); its wind passes the measured value (4.7 → 7.3, measured 6.2); skin minus 2 m moves away (−1.5 → −3.0 K, measured −1.4). Summit moves toward the measurements in all three, still far off in wind.
- *Meaning:* smooth snow alone does not repair the heat over the ice. The globe hardly notices.
- PR #181: a case, plan documents, reading tools; no model code, no default. Merged as e6fcb55, checks of main passed.
- **Decision (through the advisor, in the owner's place, 2026-12-25): the base of the next ladder steps is step 1's year, sea on, snow off.** "Compared with the step before" means the last step that is kept; this replaces the advisor's wording "as run" of 24 December. The snow year stays a recorded side reading.
- *Advisor's reading, taken over with one limit:* roughness alone does not bring the polar heat flux down. What holds it up is not shown by this year.
- **To the owner in person this morning, two questions:** what follows for the longwave ((i), (ii) or (iii) above; cost of (ii) 14 to 22 h at 4 threads, not timed), and whether the repair of the humidity trigger is written and tested in the column before step 3.

**Owner, 2026-12-25, on both questions of the morning (longwave: one Earth year as information, put aside for good, or a new attempt later; trigger repair: column test before step 3 or not): the advisor decides each.** Its answers count as the owner's. The change of the owner's term 6 was named in the question. Still in person: switching on for good, the tuning, #65, unsealing the new columns, runs above 24 h.

**DECISIONS (through the advisor, in the owner's place, 2026-12-25, 09:08; the advisor tells the owner, who can overrule before either Earth run starts):**
1. **Longwave: one Earth year as information only.**
   - *Term 6 is changed by this, openly: changed after the result, by the owner through the advisor.* The form stays NOT PASSED and put aside as a candidate; no judging; the new columns stay sealed.
   - *Form: 54 terms*, chosen after the result, for a use that gives no verdict. Its agreement at 20–40 kg m⁻² is partly cancelling errors.
   - *A new attempt later stays open, not ordered;* the owner's in person after this year is read. Nobody prepares it meanwhile.
   - *Base:* step 1's year, sea on, snow off. A side branch, no ladder step; nothing is measured on top of it or tuned on it.
   - *Before 3-D:* the Rust form repeats the Python reference (0.00025 W m⁻²) and passes the single-column conservation test, reviewed; then a timing of a few days. Above 24 h estimated: the owner in person.
   - *Read, fixed before the run, no pass or fail, each against the year-to-year error:* rain, 850 hPa temperature, heat into the sea, net, longwave and sunlight at the top, clear-sky longwave by band, longwave down and net heat at the ground (land and sea apart, tropics apart), evaporation and sensible heat, low and high cloud, temperature at 200, 100 and 50 hPa and at the tropical tropopause (with the trend, if one year is too short to settle), longwave to space 20° S–20° N. The worker's prediction of sign and rough size of each row is written before the run.
2. **Repair of convection's humidity trigger: column work now.** If it passes its rule it gets a ladder place ahead of step 3, with its own Earth run on step 1's base; if not, step 3 goes ahead as planned.
   - *Source first* (Molteni 2003, doi 10.1007/s00382-002-0268-2); the paper wins. If its constants are tied to the Earth in a way that is not general: stop before building.
   - *One change:* the strength of the trigger as in the source. The no-rain exit and the mixing stay. No constant fitted on a column. Option off: bitwise as today.
   - *The rule holds rows for* showers in minutes, share of steps, convective rain, longwave and sunlight at 7.5 and 15 min, mean tropical rain, no collapse of sunlight in S2, BOMEX no worse; predicted beforehand; every row tried once on the unchanged model before the rule is frozen.
   - *Before the Earth year:* a short 3-D look with a must-hold row on the Hadley strength, the same row in the year. If the look fails, no year.
- Both rule texts go to the advisor before they are frozen.

**Trigger repair, source read (question 294, `docs/plans/convection-trigger.md`, branch `convection-trigger` b60c7be; 2026-12-25): the source's strength fades only for the lowest layer; for the layer above it has an on/off like ours.**
- Read was the authors' technical note (SPEEDY version 41); the paper of 2003 is closed.
- In the column without clouds the lowest layer closes the trigger, in the column with clouds the upper one, in every dry step. So the ordered repair would probably miss in the cloudy column [estimate, no run].
- **Building is held.** The coordinator proposes not to build, to read for a published continuous form instead, and to go on with step 3 on step 1's base; the advisor is asked.

**DECISIONS (through the advisor, in the owner's place, 2026-12-25, 09:15; the advisor tells the owner, who can overrule before the runs start):**
- **The trigger repair is not built.** Decision 2 of 09:08 is withdrawn as it stood, and no ladder place is reserved. "Strength as in the source" was said before the source was read. Instead one reading, no build: what the trigger stands in for in S2 (perhaps cloud water, not convection); published continuous closures for relaxation schemes; how other models make convective cloud from rain that comes and goes. A new proposal goes to the advisor, a ladder place for it to the owner again.
- **The rain forms (steps 3a, 3b) go ahead on step 1**, since there is no step 2. First step 1 is continued by year 9, same binary and case; the limits are written from years 8 and 9 before either run; "not judgeable" and no run if E is below twice its chance error; then 3a and 3b, three years each.
- A rain-form row at 20° S–20° N smaller than the change with the time step (longwave +3.0 ± 0.9 W m⁻²) is read as "within what the step alone does".
- The ladder runs go before the longwave information year where they compete for the machine.

**Longwave information year: reading and prediction FROZEN (advisor, in the owner's place, 2026-12-25, 09:31; `docs/plans/lw-info-year.md`, branch `lw-info-year` dab3868, before any 3-D number).**
- The Rust form repeats Python within 0.00025 W m⁻²; key off is bit for bit in two days of the Earth.
- CH₄ and N₂O on, because today's constants already hold both; "by band" means bands of latitude; net at the top is read from every step (coordinator).
- *Added by the advisor:* watch rows for Courant numbers, upper wind and polar night jet; an unstable run is stopped and reported, never carried through by another step or damping; "weak cooling hides weak ozone heating" is a hypothesis, with the row that would contradict it named.
- *Predicted from columns:* rain at most +0.06 mm/day, heat into the sea −1.9 W m⁻², outgoing longwave +3.8, −9 K at 50 hPa and −31 K at 20 hPa. If the year confirms this, a better longwave is no cure for the Earth's known faults.
- **Order on the machine:** last, after year 9 and both rain forms, and only if the timing gives less than 24 h.

**What the trigger stands in for (question 294, PR #183, `docs/plans/convection-trigger.md` 7; 2026-12-25, 09:40): read and checked by the coordinator.**
- *Shown in the cloudy column:* with the trigger off, convective cloud carries the whole loss of sunlight (−131 of a sum of −105 W m⁻²; without that cloud +9). The cover is a capped logarithm of one step's rain, so short bursts make little cloud and steady rain much.
- *So two faults hide each other:* showers that blink, and a cloud formula that hangs on the blinking. On the globe the effect is not measured, probably much smaller.
- No relaxation scheme read has such a trigger. Two published candidates, neither recommended.
- *The coordinator's proposal, asked of the advisor:* no repair now; the pair goes to the owner with the tuning decision; one short run with the trigger off, information only, to size it on the globe.
- **Decision (through the advisor, in the owner's place, 2026-12-25, 09:35): no repair now.** The pair "showers and convective cloud" goes to the owner with the tuning decision, beside the plant resistance; today's cloud constants were chosen with the trigger on, so it cannot be mended without new ones.
- **Two runs of 60 days with `bl_trigger_rh = 0`, at 15 and 7.5 min, information only:** how large is it on the globe, and is the trigger the whole of the step dependence? The reading is written first. No default, no repair, no conclusion beyond the size.

**Longwave information year: code, reading and review done (PR #184, `lw-info-year` 2bebc0b; 2026-12-25, 09:42); checked by the coordinator.**
- Rust repeats Python within 0.00025 W m⁻², also with CH₄ and N₂O; key off passes `scripts/regress` and 614 files of the Earth. The predictions are unchanged since they were frozen; two rules for reading the sheet were added after the review, before any 3-D number.
- The hypothesis "weak longwave cooling hides weak ozone heating" is contradicted if T at 20 hPa, globe, is at or above 219.9 K.
- *Noted before the run:* the trend rule says "still moving" for 4 of 9 rows on weather alone; the model has no polar night jet of its own in step 1.
- **#184 is not merged (draft):** the form is not passed and this year is a side branch. Whether the code goes into main, off, is decided after the year is read.
- Timing: between two ladder runs, on the coordinator's word.

**The globe without the trigger, two runs of 60 days (question 294, PR #185, `docs/plans/convection-trigger.md` 8; 2026-12-25, 10:50): read and checked by the coordinator; exit code 0 for both, information only.**
- *Radiation, 15 / 7.5 min:* sunlight changes by −14 / −15 W m⁻² through convective cloud and by +16 / +14 through the other clouds. The net hardly moves (−0.9 ± 1.4 / −0.5 ± 0.8), only because the two cancel.
- *Rain:* the amount stays, the convective share goes from 15 to 63 %. The rain forms are judged with 15 %; this belongs to the condition in section 5 of the ladder plan.
- *Step dependence:* showers last 30 → 208 min at 15 min, but still 42 % shorter at half the step. **The trigger is not the whole of it.**
- *Not learnt:* the climate without the trigger, the Hadley cells, and which state is nearer to nature. No repair, no default; it goes to the owner with the tuning decision.
- *For the note to the owner with the tuning decision (advisor, 10:49):* the convective share of 15 % is probably a fault to name itself, since tropical rain is observed to be mostly convective. A lead, not a target: the observed share is still to be read from satellite papers (TRMM). Whoever takes convection up later starts from which test ends a shower with the trigger off.

**Owner, 2026-12-25 (through the advisor, 10:52): go on as planned.** On the convection fault and the cost of its repair the owner had been told: put off, not dropped.
- *Order confirmed:* rain forms, then the longwave information year, then ONE decision of the owner on the tuning, the pair "showers and convective cloud", the plant resistance and a possible new longwave attempt.
- *For that decision the coordinator prepares a note with the cost of each item:* days of work, machine hours, effect on speed.

**Rain forms 3a and 3b on step 1: ready, checked by the coordinator (`docs/plans/earth-ladder.md` 5a and 5b, branch `ladder-rain` 56e5e48; 2026-12-25, 11:25).**
- *Year 9 of step 1:* exit code 0, 1 h 57 min, every "must hold" row met; the continuation was proved bit for bit over three days.
- **Judgeable:** driest class of land below 60°, rain 303 mm/yr against 116 observed, E = 187, chance error 31.
- *Limits, committed before either run:* "main cause" at rain ≤ 210 mm/yr with a humidity rise ≤ 0.024; the same rain with more humidity is "moved, not removed"; 210 to 266 "contributes"; above 266 "not the main cause".
- *Predicted before year 9 was read:* 3a "main cause", the humidity limit near; 3b not "main cause".
- *Noted openly:* after the prediction the worker read the first form's old run of the gate Earth once with the new tool (181 mm/yr, humidity 0.345 of 0.3465). Nothing was changed by it.
- **Ruling:** the tropical rule "within what the step alone does" also holds for clear-sky longwave (1.5) and sunlight (2.7), by the same reasoning. Both runs go side by side, 4 threads each, once each, after the longwave timing.

**Timing of the 54-term longwave (`lw-info-year` 531c819; 2026-12-25, 11:18 to 11:48): the whole model takes 2.2 ± 0.2 times as long; two model years about 9 to 11 h at 4 threads [estimate], under the 24 h that would need the owner.** Measured A-B-A-B at 4 and 8 threads on a machine that other programs loaded with 6 to 7 cores. 8.5 days each, exit code 0, no warning, Courant numbers as with today's form. No climate number was read.
- **Order: the two rain forms start now (about 11:50), side by side; the longwave year follows when they have ended.**

**Rain forms 3a and 3b on step 1: results, checked by the coordinator against the pushed files (PR #186, `ladder-rain` 76dd9c5, `docs/plans/earth-ladder.md` 5c and 5d; 2026-12-25, 18:35).** Both exit code 0, every "must hold" row met, limits unchanged since 56e5e48; 3a's verdict was pushed (744cf66) before the commit with 3b's.

| driest class below 60° | step 1 | 3a (CAM 3.0) | 3b (IFS) | limits |
|---|---|---|---|---|
| rain, mm/yr (GPCP 116) | 303 | **166** | **239.5** | 210 and 266 |
| share of the excess that goes | – | 0.73 ± 0.17 | 0.34 ± 0.17 | 0.5 and 0.2 |
| humidity on rainless days | 0.3225 | +0.019 | +0.060 | +0.024 |
| **verdict** | | **"Main cause"** | **"Contributes"** | |

- *How firm:* 3a meets the humidity limit by 0.005 only (its second year alone +0.0235). 3b's rain lies less than one chance error (31) from both limits; that it is not "main cause" is firm, by the humidity.
- *Rain over all land* (GPCP 769): 1055 → 938 (3a), 880 (3b). *Away from the observed rain:* southern Africa with both; Arabia (435 against 93) and Australia (146 against 314) with 3b.
- *Net at the top* −0.37 and −0.96 W m⁻²; with both the clouds reflect more sunlight (−45.0 → −49.8 and −49.3; CERES −45.2).
- **What both hang on:** today's convection. Convective rain does not evaporate in either form, and its share of the rain goes from 14 to 33 % (3a) and 63 % (3b). If the convection is changed, both are judged again. Both hold Earth constants.
- Nothing is switched on. Whether a form goes into the tuning, and whether that waits for the convection, is part of the owner's one decision.
- *Merge order to the merger session:* #186 (cases, scoring tools, documents; no model code, no default) at head 76dd9c5, when its checks are green.

**Longwave information year: started 18:27:07** on the coordinator's word after both rain runs had ended (exit code 0): 6 threads, limit 20 h, 38 s per model day, end expected about 02:30 to 03:30 on 26 Dec [estimate]. Program sha256 d42bd3fe…, built from a673e03, whose code is that of 531c819 (as the worker reports).

**Longwave information year: a layer fell below 150 K, outside the form's stated range (warning of 2026-12-25, 19:53:37, model days 2360 to 2365); the run is stable and goes on (coordinator, 19:55).**
- *Where:* the top layer, about 2.4 hPa, at 71 to 77° **N** in June, the polar **day** (first written here as the southern polar night: the worker had read the rows of the grid upside down and corrected it at once). Coldest cell 166.0 K at day 2300 and 151.5 K at day 2360; step 1 had 183.8 and 174.1 K. Below 150 K the form takes its values at 150 K; the result there is untested.
- *Predicted too warm:* 168 K for the coldest latitude, single days some 10 K colder.
- **Ruling: go on.** The frozen text expects the case ("that is named in the reading") and stops only an unstable run. An earlier line of the coordinator's brief ("stop and report if the form leaves its range") was written before that text; the worker reported and asked.
- *Added after the start, labelled so:* count of cells and snapshots for each year, the rows concerned marked "outside the tested range", an offline estimate of the effect if the saved columns allow it. No frozen row or prediction changes.
- **Corrected and ruled again (19:56), checked by the coordinator in the saved fields: still go on.** Day 2365: 14 cells below 150 K, all in the top layer, coldest 148.7 K (step 1: 173.5 K at the same latitude). The whole top layer is about 25 K colder than in step 1, 156 against 180 K in the mean at 85° N. The reason for going on does not hang on the place: the frozen text names the case, the run is stable, nothing is passed by it.
- *What the form does there (read in the code):* strengths and the split within an interval are held at their 150 K values, no extrapolation; the emission follows the real temperature. The sign was open at first; see below.
- *Measured afterwards (`lw-info-year` 4595dcd, `docs/plans/lw-info-year.md` 6, labelled "added after the start"):* against line by line the form makes the layer slightly too cold, by 0.037 K/day at 148.7 K; 0.036 of it is there at 150 K already, so holding the edge is not the cause. With the layers held at 150 K the outgoing longwave of the 16 columns concerned changes by 0.002 W m⁻². Days 2370 and 2375: 149.7 and 149.6 K, no longer falling fast.
- *Possible reason, well supported, not proven:* the model's ozone is one layer centred at 64 hPa, so the top layer gets hardly any sunlight even in the polar day (step 1, June, 74° N: +0.19 K/day from sunlight, −0.58 from rising air). The cold summer pole is already in today's model. It belongs to the ozone remark in the owner's note.
- The sheet tool has its hemispheres right (checked on step 1's year by an independent sum); the mix-up was in one hand-made check.

**Longwave information year: ended with exit code 0 (2026-12-26, 00:23, 5.9 h at 6 threads) and read once by the frozen text (`lw-info-year` 9922654, `docs/plans/lw-info-reading.md`); checked by the coordinator (00:28).** The form stays NOT PASSED; nothing is switched on. The net at the top was summed again from the raw diagnostics: 0.83 against 3.35 W m⁻².

| year 8 | step 1 | this year | change | predicted |
|---|---|---|---|---|
| rain, mm/day | 3.281 | 3.283 | +0.002 | at most +0.06 |
| net at the top, W m⁻² | 3.36 | 0.84 | −2.52 | −3.8 |
| outgoing longwave | 240.5 | 241.8 | +1.3 | +3.8 |
| heat into the open sea | 11.2 | 7.6 | −3.7 | −1.9 |
| 20 hPa, K (ERA5 221.1) | 233.0 | 202.2 | −30.8 | −30.7 |
| 50 hPa, K (211.2) | 215.3 | 205.5 | −9.8 | −8.9 |
| 100 hPa, K (204.7) | 200.6 | 205.2 | +4.5 | +5.3 |

- *Held:* weather hardly moves (2 m −0.13 K; the sea temperature is held), the high air moves as the columns said, no step above the Courant limit.
- *Missed:* outgoing longwave a third of the predicted change (clouds hold back more, +3.5 instead of +2.1; clear sky gives less); sea heat twice the prediction, partly because 1.2 W m⁻² less sunlight is kept, which was not predicted; longwave loss of the air with the wrong sign; coldest layer 19 K too warm and at the wrong place.
- *Outside the tested range:* top layer below 150 K at both summer poles, 26 of 74 snapshots of the year read, coldest 145.0 K, at most 0.96 % of the globe's area. Direct effect on the globe's outgoing longwave below 0.0001 W m⁻²; an effect on the winds below was not tested.
- *"Weak longwave cooling hides weak ozone heating":* not contradicted (202.2 K; limit 219.9), not proven.
- **In one sentence:** a better longwave does not cure the Earth's known faults; its worth is for other planets and the high air, and it would need the ozone heating looked at with it.
- #184 stays a draft; what of it goes into main: see below.

**Observed share of convective rain, read from the source:** stratiform rain is 40 % of the rain between 20° S and 20° N, so convective about 60 % (TRMM radar, 1998–2000; Schumacher & Houze 2003, J. Climate 16, 1739, abstract). Regional 25 to 60 % stratiform. The model has about 15 % convective over the globe. A comparison, not a target.

**Draft of the note for the owner's one decision:** `docs/plans/owner-decision-tuning.md`, with the cost of each item; it goes to the advisor first.

**Decided by the advisor in the owner's place (2026-12-26, 00:29):**
- **#184 stays a draft, its code on its branch;** its documents (plan, reading, numbers) go into main by a docs PR.
- **Question 295, ozone heating of the high air: a known fault, nothing ordered,** tied to a new longwave attempt. Offline 0.44 against 2.71 K/day in RRTMG at 7 hPa. On a planet without ozone there is nothing to hide, so there the new form's high air would be the truer one; the fault is in the Earth's sunlight side, not in the form.
- *The note for the owner* is changed after ten corrections (00:30). Largest: the goal was missing. **Read from the cases: P7 items 1 and 9 prescribe their (gray) longwave, so no new longwave form can move them;** Ben 1 is dry and cloudless, so only the longwave can. The tuning alone is not expected to pass P7 (four failures, two allowed).
- *Proposed to the owner, not ordered:* Ben 1 once with the 54-term form, about 2 machine hours, information only.

## 2026-12-25 (ladder-snow) — Ladder step 4 on step 1, smooth snow: the air makes up most of the change over Antarctica, part over Greenland; the wind over the ice rises by 60 to 70 % (branch `ladder-snow`)

**Status unchanged: NOT PASSED (C1), option off.** One run, years 7 and 8, year 8 against step 1's year 8; exit code 0, all "must hold" rows met. Prediction, rows and reading committed before the start (e67af36): `docs/plans/earth-ladder.md`, sections 6 and 6a; whole sheet `docs/plans/earth-ladder-step4-sheet.md`.

- **Program** 6c938a54a26a, sha256 4792acd1…; snow key off, 3 days bitwise equal to step 1's program (615 files, only the commit in `meta.json` differs). 5.5 h with 4 threads, 5.9 GB in `tcm-wt-maps/out/ladder/snow/years`.
- **Sensible heat, change / prediction (W m⁻²):** Antarctica +3.6 / +16.5 (r = 0.22 ± 0.01), Greenland +6.5 / +15.0 (0.43 ± 0.14), open land north of 50° N +1.4 / +5.1 (weather alone moves it by 3.8: no reading), forest cells −1.2 / +2.1 (weather 1.9).
- **10 m wind:** Antarctica 3.9 → 6.6, Greenland 3.0 → 5.0 m s⁻¹. **Skin:** Antarctica −2.1 K (finding), Greenland +0.4 K (within the range). Skin minus 2 m twice as large over Antarctica.
- **Signs foreseen:** five of six met, "snow stays longer" not met; two of the five (land winter, longwave over Greenland) are no larger than the weather.
- **Stations (no verdict):** South Pole heat 54.0 → 49.2 toward the estimate 17.8, but skin minus 2 m −1.5 → −3.0 K away from −1.4; Summit wind 2.8 → 4.3, still too low against 6.4.
- **Globe:** rain −0.022, evaporation −0.023 mm/day, marginal and not predicted; net balance at the top 3.36 → 3.38.
- **Tools:** section D in `tools/ladder_sheet.py` (`--snow`, `snow_ranges`); step 1's sheet comes out the same byte for byte. `tools/polar_station_reading.py` now reads the window of the climatology only (before also the discarded year); the gate's recorded values stay. Reviewed before the start, three findings repaired.
- **Open:** the stress on the coastal water has no year to compare with, because step 1 did not save it. The prediction holds the wind; for ice sheets that is a poor assumption, as the wind is what changes most.

**In plain words.** With smooth snow the wind over the ice blows much faster, now a little too fast at the South Pole and closer to the measurements on Greenland. The faster wind probably brings much of the heat back that the smooth snow should have saved. So the ice takes only a little less heat from the air than before, still far too much at the South Pole. The snow surface there now gets too cold compared with the air just above it. The rest of the Earth hardly notices.

## 2026-12-25 (ladder-rain) — Ladder steps 3a and 3b on step 1 prepared: control years 8 and 9 complete, limits written, neither run started (branch `ladder-rain`)

Everything stands in `docs/plans/earth-ladder.md`, sections 5a (base, forms, prediction) and 5b (limits). Base: step 1, sea on, snow off (decision through the advisor, 2026-12-25, 09:15).
- **Year 9 of step 1:** exit code 0, 1 h 57 min with 4 threads, `tcm-wt-maps/out/ladder/sea/year9`; same program and physics as step 1. Continuation proved on three days: state and all shared arrays bit for bit.
- **E = 187 mm/yr** (rain 303: 306 and 301; GPCP 116), chance error 31: judgeable. "Main cause" at most 210 mm/yr with a humidity rise of at most 0.024 from 0.3225; "not the main cause" above 266.
- **Program for 3a and 3b:** e4853206f9bf, sha256 587780fe…; both keys off, three days equal step 1's program bit for bit (615 files, only the commit in `meta.json` differs).
- **Predicted before year 9 was read:** first form "Main cause" with the humidity limit near; second form not "Main cause". Tropical outgoing longwave about −7 W m⁻² with both, more than the time step does (3.0).
- **Tools:** `tools/ladder_rain.py` (rule and limits), `tools/ladder_sheet.py` (control in two folders, `--rain`). The sheets of steps 1 and 4 come out the same byte for byte. Code review: four findings, all repaired before the limits were computed.
- **Condition on both verdicts:** they hold for convection that makes 15 % of the globe's rain in showers of one or two steps; without the humidity trigger it is 63 % (PR #185).

**In plain words.** The model's driest land gets 303 mm of rain a year, where 116 are observed. The next two runs test whether rain that dries up while falling explains this. The passing marks were calculated from the two finished years and written down before the runs. The runs wait for the word to start.

## 2026-12-25 (ladder-rain, 2) — Ladder step 3a, first rain form on step 1: "Main cause" (branch `ladder-rain`)

Years 8 and 9 against step 1's; exit code 0, all "must hold" rows met. Rule and limits fixed before the start. `docs/plans/earth-ladder.md` 5c; sheet `docs/plans/earth-ladder-step3a-sheet.md`. Option stays off.
- **Driest class below 60°:** 303 → 166 mm/yr (limit 210, GPCP 116), 0.73 ± 0.17 of the excess goes. Humidity on rainless days +0.019 (limit +0.024; second year alone +0.0235).
- **Globe:** rain 3.29 → 3.02 mm/day, convective share 0.14 → 0.33, outgoing longwave −4.4, absorbed sunlight −4.8, net −0.37 W m⁻² (within the range). 20° S–20° N longwave −7.7, more than the step does alone (3.0).
- **|ln(rain/GPCP)|:** driest class 0.96 → 0.36, all land 0.32 → 0.20. Southern Africa moves away (0.09 → 0.44), the Sahara is now too dry (35 against 55 mm/yr).
- **Prediction:** met in every row but one: the south-west US is hardly too dry (272 against 307).

## 2026-12-25 (ladder-rain, 3) — Ladder step 3b, second rain form on step 1: "Contributes" (branch `ladder-rain`)

Exit code 0, all "must hold" rows met; opened after 3a was pushed. `docs/plans/earth-ladder.md` 5d; sheet `docs/plans/earth-ladder-step3b-sheet.md`. Option stays off.
- **Driest class below 60°:** 303 → 239.5 mm/yr (limits 210 and 266), 0.34 ± 0.17 of the excess goes; less than one chance error from both limits. Humidity on rainless days +0.060 (limit +0.024), in both years: not "Main cause", and that is no chance.
- **Why:** 80 % of the class's large-scale rain evaporates, but convective rain there rises from 21 to 173 mm/yr, and that does not evaporate.
- **Globe:** rain −0.35 mm/day, convective share 0.14 → 0.63, outgoing longwave −3.3, absorbed sunlight −4.3, net −0.96 W m⁻². All land comes nearest to GPCP (|ln| 0.32 → 0.14); Arabia (435 against 93 mm/yr) and Australia (146 against 314) move away.
- **Prediction:** met but for the Sahara, which is as dry as with the first form.

| step 1 → | 3a, first form | 3b, second form |
|---|---|---|
| verdict | **Main cause** | **Contributes** |
| share of the excess that goes | 0.73 ± 0.17 | 0.34 ± 0.17 |
| humidity rise (limit 0.024) | +0.019 | +0.060 |

**In plain words.** Rain that dries up while it falls explains most of the surplus rain in the driest lands if the simple published rule is used. With the more detailed rule even more rain dries up, but the water stays in the air there and comes back as showers, which the model does not let dry up. So the deserts get less relief. Both results hold only for the showers the model makes today. Nothing is switched on.

## 2026-12-25 (convection-trigger) — The trigger's source gives a strength for the lowest layer only; in the cloudy column the other layer closes it (question 294; branch `convection-trigger`)
- **Step 1 only:** the source and its possible readings, `docs/plans/convection-trigger.md`. Nothing built, no rule yet, no choice made.
- **Source:** Molteni & Kucharski, technical note of version 41, pages 5, 6 and 16, equations (6) to (21). The paper of 2003 is closed and was not read.
- In the source the strength is a relaxation of the lowest layer's humidity towards the threshold (0.9) in 6 h, so it starts from zero. **For the layer above it has an on/off, like ours.**
- **Read on the unchanged model** (200 days, 15 and 7.5 min alike): without clouds (S5) the lowest layer closes the trigger in every dry step, with clouds (S2) the upper layer in every dry step. On the globe both are often too dry (tropical sea: only the lowest 30 %, only the upper 21 %, both 40 % of all places and snapshots).
- **Expected [estimate]:** the form ends the showers of S5; in S2 it makes them weaker but probably does not end them.
- Three readings are listed (R1 all levels scaled by one factor, R2 rain set by the lowest layer's vapour, R3 lowest layer alone). The largest entrainment is missing in the note, so the source's own rain cannot be computed.
- The constants are not tied to the Earth in their form; 0.9 and 6 h were chosen for an Earth model without a derivation, like our 2 h and 0.85.
- *In plain words:* Our rule for tropical showers was borrowed from another model, but only half of it. The other half would let the rain begin softly. It does so for the air next to the ground only. In our test column with clouds it is the next layer up that cuts the rain, and for that layer the borrowed model has the same hard switch. So the repair may help only half of the cases, and this should be decided before it is built.

## 2026-12-25 (convection-trigger, 2) — In the cloudy column the trigger holds back convective cloud, and that is a side effect (question 294; branch `convection-trigger`)
- **The trigger repair is not built** (advisor in the owner's place): no form R1 to R3, no rule.
- This round: reading only, the unchanged model in the column and published papers. `docs/plans/convection-trigger.md`, section 7. No default, criterion or tuning row changed.
- **Sunlight, trigger off minus as is, column S2 (15 min; 7.5 min within 0.4 W/m²):** sum −105.0 W/m² = clear sky −0.2, large-scale cloud +26.3, **convective cloud −131.1**. Longwave out −26.4 = +4.9, +21.0, −52.3. The same pair without convective cloud: sunlight **+8.8**, longwave +0.9.
- **Why:** the cover is a capped logarithm of one step's rain. Bursts in 6 % of the steps give a mean cover of 0.032; rain in every step gives 0.22. The same rain spread evenly would already give 0.18.
- **Not shown for the globe, and probably much smaller there:** cloud from the 2 h mean rain changes sunlight by −2.4 W/m² on the globe (question 285, at one instant, trigger on) against −98 in S2. Over the tropical sea "no rain" keeps convection off in 69 % of the steps, the trigger in 28 %. In the P5 sweep the trigger raised cover (0.558 → 0.591), the opposite sign.
- **History:** built against dry winter sea air, which it did not cure; kept in P5 because, of the 3-D runs within the hard limits, only the one with it and `deep_requires_pt` passed the shape of the cloud by latitude. The energy balance passed without it too. It did not cure the Hadley strength or the rain. The cloud constants were chosen with it on.
- **Papers:** none of the relaxation schemes read has such a trigger. Betts & Miller 1993 slow the boundary layer down so that convection is "less apt to be shut off". Averaging in time besides Slingo: NASA GEOS-1. Janjić 1994 could not be read.
- *In plain words:* Our rule that cuts tropical showers short also keeps their clouds small, because our cloud formula makes far more cloud from steady drizzle than from the same rain in short bursts. If we let the showers run on in the test column, about two fifths of the absorbed sunlight is lost, all through these clouds. So two weak points hide each other, and mending only the showers would uncover the other one. On the whole globe the effect is probably much smaller; the one number we have is about forty times smaller, and it is only a first push.

## 2026-12-25 (trigger-globe) — Without the humidity trigger two large cloud changes cancel on the globe; showers get longer but still hang on the step (question 294; branch `trigger-globe`)
- **Information only**, ordered after the decision "no repair now". Two runs of 60 days, 15 and 7.5 min, frozen binary, one change (`bl_trigger_rh` = 0), against the pair of question 285 on the same days (2200–2250). Reading and prediction were written first. `docs/plans/convection-trigger.md`, section 8; tool `tools/trigger_globe.py`. Both exit code 0. No default changed.
- **Globe, trigger off minus on (15 / 7.5 min) [W/m²]:** sunlight by convective cloud **−14.3 / −14.6**, by cloud from humidity **+16.0 / +14.4**; all sunlight +1.6 ± 1.1 / −0.3 ± 1.0; longwave out +2.5 ± 1.3 / +0.1 ± 0.7; **net −0.9 ± 1.4 / −0.5 ± 0.8**. Net and sunlight are within the scatter of another weather (1.9 and 4.3).
- So the 105 W/m² lost in the cloudy column do not appear on the globe. **Correction to the entry "(convection-trigger, 2)":** its "forty times smaller" was too small for the convective cloud itself; that is about a ninth of the column's.
- **Rain:** steps with convection 1.3 → 20.9 %, convective rain 0.50 → 2.08 mm/day, all rain unchanged (3.28 → 3.32). Total cover 57.1 → 52.6 %.
- **Step dependence:** as a share, convective rain hangs much less on the step (−23 % → −3 %); in amounts this is not shown (−0.11 ± 0.04 → −0.06 ± 0.06 mm/day). **The length of a shower still does:** 208 min at 15 min, 121 min at 7.5 min; two thirds of the showers still end after one or two steps, now by the other on/off tests. For the radiation 60 days cannot tell.
- **Hadley cells:** all changes within the scatter; not shown by 60 days.
- *In plain words:* We ran the whole globe for two months without the rule that cuts tropical showers short. The showers then make much more cloud, which keeps sunlight out. But the air gets drier, and the other clouds shrink by almost the same amount, so the heat balance of the globe hardly moves. Rain falls as much as before, only four times as much of it now comes from showers. Without the rule the amount of shower rain changes by a few per cent with the time step, not by a quarter. But showers still get shorter with a shorter step, so the rule is not the only reason for that.
