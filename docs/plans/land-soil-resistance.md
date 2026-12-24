# Drying bare soil: proposal and pass rule (stage 1, line 3)

Branch `land-soil-resistance`, 2026-12-24. Owner's ruling (question 239): a resistance for wet land, "judged only on
bare and sparsely covered ground. The plants' part waits for the vegetation work and is recorded as such."
*State of 2026-12-24, evening:* built behind a key, off by default, and tested on the column: **not passed (undecided)**, section 13. No 3-D run, no fit.
**The scheme and its key live on branch `land-soil-resistance` (98ed5c6) only; they are not in main.** Every key, test, module and code file of the scheme named below is
meant there; main holds this plan, the entries in `docs/progress.md` and the reading tools (`tools/bare_soil_*.py`, `tools/bare_ground_share.py`, `tools/potential_evaporation_share.py`).

## 1. The answer first
- **Over a year the scheme will do next to nothing to the evaporation of bare ground.** Bare ground is mostly dry, and dry
  ground returns nearly all its rain: in the gate year the Sahara evaporates 18 of 19 W m⁻² of rain, Australia 34 of 35
  (entry "2026-12-24 (20)", C). A resistance changes *when* the water leaves. The year's sum can fall only by what runs off
  or stays in the ground instead. The excess measured there comes from too much rain.
- **It does change the days after rain.** Today's bucket has no thin layer that dries, so bare soil keeps evaporating almost
  as fast on the sixth day as on the first (section 3). Real bare soil falls to about 40 %.
- **It must not be expected to repair the 0.76 against 0.44 of all land.** That excess sits on wet land with plants.
- An honest scheme **needs one more number per land cell**: how much water is in the top 10 cm.

## 2. Sources
| source | opened? | used for |
|---|---|---|
| FAO-56, Allen et al. (1998), ch. 7, eqs. 72–74, Table 19, Example 31 | yes (fao.org) | thin store, its two limits |
| CLM5 technical note, eqs. 5.72–5.81 | yes | vapour path through a dry layer |
| CTSM code `SurfaceResistanceMod.F90` (UCAR, permissive licence) | yes | check of the same; Lee & Pielke (1992) |
| Noah-MP code `ResistanceGroundEvaporationMod.F90` and its table (UCAR, free licence) | yes | formulas of Sakaguchi & Zeng (2009), Sellers et al. (1992) |
| SURFEX v7.2 documentation (supplement of Masson et al. 2013) | yes | two-store "force-restore" soil; diffusivity ∝ 1/p |
| Manabe (1969), eqs. 18–20 | yes | today's bucket |
| Tang & Riley (2013), He & Kobayashi (1998) | yes | critique of the empirical resistances; a dune sand |
| Mutziger et al. (2005), doi:10.1061/(ASCE)0733-9437(2005)131:1(59) | abstract only | accuracy of the FAO-56 form: "about ±15%" |
| Swenson & Lawrence (2014) 10.1002/2014JD022314; Sakaguchi & Zeng (2009) 10.1029/2008JD010834 | **no** (publisher refuses scripts) | not cited as read: the source of the vapour path is the CLM5 note |
| FAO-56, ch. 3, eqs. 21–25, 37, 39, Examples 8 and 11 | yes (fao.org) | downward longwave where it was not measured (section 10) |
| Milly (1992), J. Climate 5, 209–226 | yes (gfdl.noaa.gov) | part 1 (section 11) |
| Rodell et al. (2015), J. Climate 28, 8289–8318, Table 3 | yes (NASA/MIT reprint) | runoff of the continents (section 11) |
| van de Griend & Owe (1994) 10.1029/93WR02747; Sellers et al. (1992); Lee & Pielke (1992); Lehmann et al. (2018) 10.1029/2018GL078803; Ritchie (1972) 10.1029/WR008i005p01204 | **no** | not used for any constant |

Data: weighing lysimeters of USDA-ARS, Bushland, Texas (section 6), opened.

## 3. What today's bucket does on bare soil
β = min(1, W/112.5), W ≤ 150 kg m⁻². Manabe took the 0.75 from Alpatev's finding for "evaporation from **crop field**": it is
a curve for soil with roots 1 m deep, not for bare soil.
- After rain on a full bucket the first 37.5 mm leave without any slowing. FAO-56 gives bare loam 8–10 mm.
- After rain on an empty bucket the opposite is wrong: 10 mm give β = 0.09, although the surface is wet.
- By hand (5 mm/day demand, 20 °C, no ground heat): evaporation of days 5–6 over days 1–2 is **1.00, 0.89, 0.80, 0.71** for
  a bucket holding 150, 75, 40, 20 mm. The lysimeters give 2.56/6.45 = **0.40**.
- *Seen on the way, not a coding error:* Manabe's (Budyko's) rule makes E a fraction of the **potential** evaporation. A model that
  multiplies the exchange at the actual, warmer skin by β gives more: E/E_p = β(1+ε)/(1+βε), ε = (L/c_p) dq_sat/dT, 2.3 at 20 °C
  (change of outgoing longwave left out). β = 0.5 then gives E = 0.77 E_p. This acts on all land that is part dry, and belongs to the vegetation work.

## 4. Why a second store, and which
A resistance needs the dryness of the surface. The bucket knows only the water of 1 m of soil. If W stood for the surface, a
shower on dry ground would find a dry surface, and wet deep soil would never let the surface dry. Both are wrong in sign.

**Forms looked at**
- *Dry layer of CLM5 or Sakaguchi & Zeng:* need the water of a layer about 2 cm thick, fed from below by a many-layer soil. Without
  that supply they shut too early: by hand, vapour alone through 15 mm gives about 0.2 mm/day at 25 °C.
- *Force-restore (ISBA):* a thin marker store beside the bulk. Its supply hangs on C₁, and the printed formula for it could not be
  checked against its original paper. Not taken.
- *Sellers et al.:* r = exp(8.25 − 4.225 s), 56 s/m even when saturated; a fit without pressure. Not taken.
- *FAO-56:* measured water depths of a 10 cm layer that already contain the supply from below. One store, two published numbers.
  **Taken**, with the vapour path of CLM5 below it.

## 5. Proposed form
Key `[surface.land] soil_evaporation = "bucket"` (default, today's code path) or `"drying_layer"`.

**New state** m [kg m⁻²]: evaporable water in the top layer, 0 ≤ m ≤ min(TEW, W). It is a **part of W**, not extra water, so the
water budget keeps its one reservoir. Rain, melt and dew fill m first (to TEW). One more array in the restart file, written only with the key on;
a restart without it starts from m = min(TEW, W) and says so.

**Liquid share** (FAO-56 eq. 74), D = TEW − m: K = 1 for D ≤ REW, else (TEW − D)/(TEW − REW). TEW = 20, REW = 9 mm ("For Loam",
Example 31; Table 19 gives 16–22 and 8–10). K is defined against potential evaporation, so it enters the model's exchange as
β_l = K / (1 + ε′(1 − K)), ε′ = ε / (1 + 4σT_s³ / (ρ c_p C_H |V|)). This is section 3 solved for β, with the change of outgoing longwave
included; my derivation, exact for a linear energy balance with fixed ground heat; test C2.

**Vapour share** (CLM5 eqs. 5.76–5.81): β_v = (1 − K) / (1 + r C_H |V|), r = δ/(D_v τ), δ = 15 mm,
D_v = 2.12e-5 (T/273.15)^1.75 (p₀/p) m² s⁻¹, p₀ = 1013.25 hPa, τ = Φ_a² (Φ_a/Φ)^(3/B) = 0.124 for loam (43 % sand, 18 % clay: Φ 0.435, B 5.77,
air-dry 0.067). The factor p₀/p is not in CLM5; SURFEX has it.

**Together** β_bare = β_l + β_v. The liquid share is taken from m, the vapour share from the water below, from m if there is none.
No more leaves in a step than W holds. If the air is moister than the saturated skin (dew), β_bare = 1.

**With Manabe's β: replace, not multiply.** On the bare share b of the tile β_bare replaces it; the covered share keeps it:
β = s + (1 − s)[b β_bare + (1 − b) β_Manabe], s the snow cover (unchanged, β = 1). Dryness is then counted once everywhere. The covered share draws
on the water below m first.

**Beside plants later:** b = 1 − v from the vegetation state; the term of the bare type in `cover.rs` (its 100 kg m⁻² top store) is the
only thing replaced. SPEC.md §9.4.10 already asks for "β with the bare-soil part limited to a thin top layer". Until then b is an input (question 252).

### Physics and fit
| part | kind | elsewhere |
|---|---|---|
| r: vapour through dry soil | physics; ∝ p, T^−1.75 | r at 25 °C: 490 s/m at 0.1 bar, 4900 at 1, 49 000 at 10 bar |
| D_v 2.12e-5 | water vapour in air | other gas or condensable: its own value, as a knob |
| δ = 15 mm | set for Earth inside CLM5 | knob |
| TEW, REW | fits to Earth's farm soils, water, 1 g | independent of p, as liquid flow is. **Other gravity: wrong by an unknown amount** (stronger gravity should shorten the wet stage) |
| ε′ | physics | follows T, p, L, c_p, wind |

- *Frozen ground:* the model has no soil ice; the same form acts, although frozen water does not flow to the surface. Limitation.
- *Snow:* unchanged. *Bare rock or sand:* the bucket is the same for all ground today and stays so; FAO's sand (TEW 6–12, REW 2–7) can be
  set per planet, not per cell. A soil map is a later step.
- *Condensable other than water:* depths scale with the liquid's density; its capillary flow is unknown. Works, not validated.
- *Light showers:* FAO-56 treats 3 mm on dry soil as a part-wet layer (K = 0.27); real skin wetting dries faster. Limitation.
- *Heat:* the vapour path uses the skin's temperature, although the water sits 15 mm deeper and is cooler by day.

Cost: one number per land cell, two exchange slots, about 150 lines, no measurable run time.

## 6. Reference for the column stage
Bushland, Texas, 35.2° N, 1170 m, clay loam; 3 m × 3 m weighing lysimeters; daily and 15-minute water balance (CC0;
doi:10.15482/USDA.ADC/1526334, …/1528713, …/1528081), calendars (…/1526331, …/1528741, …/1528067), 15-minute weather at 2 m (…/1526433).
`tools/bare_soil_events.py` picks the events **by rain and irrigation only**:
- bare window: from the day after the lysimeter surface was first tilled, raked or planted that year to the day before emergence;
- wetting: consecutive days ≥ 1 mm, together ≥ 10 mm; then at least 6 days < 0.5 mm each (at most 14 used).

Result: **23 lysimeter events, 11 wettings** (2009, 2011, 2016, 2019), 8 twin pairs. Means over the wettings:

| | observed [mm] | range | one lysimeter against its twin |
|---|---|---|---|
| days 1–2 | 6.45 | 3.97–9.18 | 7.8 % |
| days 1–6 | 12.00 | 7.95–17.30 | 7.1 % |
| days 5–6 | 2.56 | 1.37–3.73 | 8.2 % |

**These values were seen before the form was chosen and the limits written.** The late rate of about 1.3 mm/day is one reason why the pure
vapour form was not proposed. No constant was taken from them: all come from FAO-56 and CLM5. Whether Table 19 or the ±15 % of Mutziger et al.
rest partly on Bushland soils is not known.

**Test set-up:** the model's own land tile, soil heat and exchange law, driven by the observed 2 m air, wind, sunlight, pressure and rain
(new test driver, no atmosphere). Downward longwave is not in the weather file; it is taken from the lysimeter files if they have it, else
from a published clear-sky formula named before the test. Start: the first day of the bare window, m = 0. Today's bucket is run from full and from half full.

## 7. Pass rule, single column
Fixed now, before anything is built. Each part must pass. Observed values are averaged over the lysimeters of a wetting, then over the 11 wettings.

**A. Off.** Key absent or `"bucket"`: bitwise the same output and restart as main (`scripts/regress`). Any difference: fail.

**B. Water and energy.** Columns through wet, drying, exhausted, snow, melt, frost and dew: residuals ≤ 1e-6 W m⁻² and ≤ 1e-9 kg m⁻² s⁻¹
(SPEC.md §9.5.1); 0 ≤ m ≤ min(TEW, W) and W ≥ 0 at every step without clipping; six-day evaporation at 15 min and 1 h steps within 2 %. Else fail.

**C. Written form.** C1: the store alone returns FAO-56 Example 31 (evaporation of the ten days) to 0.05 mm a day. C2: at fixed available energy,
evaporation over potential evaporation is K within 0.03 for K = 0.25, 0.5, 0.75 at 10, 20 and 30 °C, vapour path off. C3: K = 1 gives β = 1 exactly;
r ∝ p to round-off; β within 0–1 for 230–330 K and 0.1–10 bar. Else fail.

**D. Bushland.** x = model/observed, of the means:
| | quantity | limit | why |
|---|---|---|---|
| D0 | day 1, with the soil held wet (K = 1) | within ±20 % | control of weather and exchange law, not of the soil; the ±15 % below, plus 8 % scatter and 10 % for longwave (**assumed**) |
| D1 | days 1–6 | within ±17 % | published accuracy ±15 % with one lysimeter's 8 % |
| D2 | days 1–2 | within ±17 % | the same |
| D3 | days 5–6 | 1/1.4 to 1.4 | TEW − REW of loam in Table 19 is 6–14 mm, 10 ± 4 |
| D4 | rms error of the daily values, all dry days | not above today's bucket, better start of the two | the repair must be a repair |

- **Pass:** D0–D4 all met. **Fail:** D0 met and D4 missed, or D1, D2 or D3 outside by more than one standard error of the mean over the 11 wettings.
- **Undecided:** D0 missed (the test then says nothing about soil), or a value outside by less than that error.

**E. Dry land no worse.** A bare column with 100 mm of rain a year in ten showers, third year: evaporation over rain not lower than today's bucket gives
by more than 0.02; no runoff where today's has none. Else fail.

**Verdict:** pass = A–E pass. Fail = any fails; no second try with other constants, the owner is told at once. Undecided = D undecided, the others
pass; it counts as not passed, and the owner decides. A column with FAO's
heavier soils (REW 8–11, TEW 22–27) is printed beside it and does not count.

**Expected, before the test:** A, B, C, E pass. D1 and D3 can go either way: Example 31 gives 1.15 mm/day on days 5–6 after heavy rain,
but many Bushland wettings are lighter. D2 depends on the exchange law more than on the soil.

## 8. "Bare and sparsely covered" on the globe (fixed before any reading)
- **Source:** Copernicus Global Land Cover 100 m, v3.0.1, 2019 (CC BY 4.0, doi:10.5281/zenodo.3939050), discrete map, one file of 1.7 GB. **Class 60**: "exposed soil,
  sand, or rocks and never has more than 10 % vegetated cover during any time of the year" (wording from the manual of version 2.0; the class is the same
  number in version 3). The manual gives this class an accuracy above 85 %.
- **Cell:** model land fraction ≥ 0.99, not Antarctica; share of class 60 in the cell's land without ice (70) and water (80, 200) **≥ 0.80**. Cells with 0.50–0.80
  are printed as a second group, not judged. 0.80 is my choice: at most a fifth of the cell can then carry plants.
- **Wet or dry:** R_n/(L_v P) of the references below or above 3, the point where the model leaves the observed curve (entry "2026-12-24 (20)").
  With fewer than 10 wet bare cells the reading is: "there is no wet bare land to judge at this grid".
- **Read:** evaporative fraction, evaporation over rain, runoff, daily range of temperature, evaporation on days 1–6 after rain. All land is printed with the
  sentence that it is not judged.
- **Expected:** evaporation over rain on dry bare cells within 0.02 of today's. The scheme on Earth is then judged as "no harm", not as a cure.

## 9. Remaining work
Build with column tests, test driver, reading: 2–3 hours of my own time, my estimate; machine time under 15 minutes, no global run. An Earth year (stage 2)
about 2 h 20 min on 4 threads.

## 10. Additions of 2026-12-24, after the coordinator's ruling and before anything is built
The form and the rule of 932194c are accepted. C2 stays as it is. Added:

- **C4, vapour path alone** (counts like C1–C3). Skin held at 25 °C, air at 25 °C and 50 % humidity, m = 0, 100 mm below, bare share 1.
  (i) Evaporation within **2 %** of ρ(q_s − q_a)/(r + 1/(C_H|V|)), r worked out by hand from the CLM5 equations: 483, 4835 and 48 350 s/m at 0.1, 1 and
  10 bar; at 1 bar that is 0.21 mm/day. (ii) All of it comes from the water below, m stays 0, the total is closed as in B.
  The Bushland events are also run with the vapour path alone and with the liquid path alone; **printed, not judged.**
- **Downward longwave for D: named now, not changed whatever D0 does.** The lysimeter data sets (…/1526333, …/1528684, …/1528074) hold measured downward longwave
  for parts of the windows: 2 % of the time in 2011, 22 % in 2016, 5 % in 2019, none in 2009. A 15-minute value between 100 and 600 W m⁻² is used where
  it exists. Elsewhere FAO-56 eq. 39 read as downward flux: σT_a⁴ [1 − (0.34 − 0.14 √e_a)(1.35 R_s/R_so − 0.35)], T_a each 15 minutes, e_a [kPa] and
  R_s/R_so ≤ 1 as daily means, R_so = (0.75 + 2·10⁻⁵ z) R_a. Its bias against the measured values is printed, and not corrected.
- **Other inputs of D, fixed too:** absorbed sunlight = measured incoming minus measured reflected; where the reflected part is missing, the median
  daily albedo of all measured bare days. Roughness: the model's own value for bare ground, 4 mm (`z0_bare`), heat a tenth of it, reference height 2 m.
  Air, wind, pressure: the weather file; gaps up to 2 hours linear, an event with longer gaps in its dry days is dropped and named.
  Water: the lysimeter's own 15-minute rain and irrigation. Soil heat: the model's soil column, started at the mean air temperature of the first ten days.
  Step 15 minutes.
- **Rulings:** 252: `bare_fraction` is required when the key is on, a number or a map, no default. 253: internal use, cited, no data committed, nobody contacted.
  254: the Earth year is read as "no harm"; the sheet is the coordinator's. 251 is with the owner.

## 11. Part 1, a measurement: β at the actual instead of the potential evaporation (question 254b)
**Written before any number of it was computed.** Saved gate year only; no model run, no repair.

**What the papers say.** Manabe (1969) solves the actual surface temperature T* from the heat balance with the actual evaporation (eq. 16), takes r_ws at T* (eq. 15) and
uses the same expression as "evaporability" in E = E₀ W/W_K (eqs. 18–19). Milly (1992, p. 211): "Manabe (1969) approximated β_s(w) by β_w(w)". **So the model is as
published**; the inconsistency is Manabe's, against Budyko's data. Milly's eq. 22 is the factor asked for, with ζ = L q_s′ / (c_p + 4σT³ r_a/ρ).

**Seen beforehand, and it matters.** Milly's Table 1 repeats this comparison for Manabe's bucket at eight places: evaporation over rain changes by 0.00–0.02 over the
year, because runoff occurs only from a full bucket and the soil re-wets. With a runoff that depends on soil water (Table 2) by up to 0.04. Our bucket has Manabe's runoff.
I therefore expect "not". Known too: rain 90 and evaporation 63 W m⁻² on our land, so roughly 0.3 of the rain runs off.

**(a) Upper limit.** Cell by cell and month: β from saved soil water (5-day fields), ζ at the skin temperature. Factor f = (1 + ζ)/(1 + ζβ); excess = snow-free evaporation × (1 − 1/f).
Two values of r_a: 0 (largest), and a neutral one from the 10 m wind, z₀ 0.1 m and z₀h 0.01 m.

**(a) Bounded estimate.** Milly's own experiment on our year, a bucket per cell in a script: water in = rain + melt from the saved hourly rain and snow, daily steps, capacity 150,
runoff when full, year repeated until W returns within 0.1 mm. The demand is E_p(T_w) of the month, derived from the saved evaporation, β and f, r_a = 0.
Run once with β_s = β (today) and once with β against E_p(T_w). The difference is the bounded estimate. The rain and air do not react.
*Control:* today's version must return the saved evaporation of all land within 5 % and the runoff share within 0.05. If not: undecided.

**(b) Runoff share of rain:** `mrro`/rain of the gate against Rodell et al. (2015), Table 3, Q/P (balanced values): world land 0.86/2.18 = **0.39 ± 0.04**,
North America 0.45, South America 0.42, Eurasia 0.41, Africa 0.19, mainland Australia 0.35. By land class only our own reference is available (GPCP rain − X-BASE evaporation); marked as weaker.

**Classes:** share of Copernicus class 60 ≥ 0.80 "bare", 0.50–0.80 "half bare" (section 8); the other cells by the reference R_n/(L_v P): dry > 3, middle 1–3, wet < 1;
north of 50° N apart. All cells: land ≥ 0.99, no Antarctica.

**Limits.** s = fall of the all-land evaporative fraction (LE/(LE + H), net radiation held) in the bounded estimate, over 0.32.
| reading | condition |
|---|---|
| **accounts for a relevant part** | s ≥ 0.25 **and** our runoff share is below 0.39 by more than 0.04 |
| **not** | s < 0.10, or the upper limit itself gives less than 0.10 |
| **undecided** | anything else, or the control missed |

0.25 and 0.10 are my choice: a quarter of the error would change the order of repairs, a tenth (0.03) is smaller than the spread between evaporation data sets.

**Result (2026-12-24):** "not": s = 0.04 bounded, 0.50 as upper limit, control met; runoff share 0.28 against 0.39. Table in `docs/progress.md`, entry
"2026-12-24 (land-soil-resistance, 2)". Section 8 is settled too: 142 bare cells, one of them wet, so there is no wet bare land to judge at this grid.

## 12. How the form is written in the code (fixed before the first test)
- **Slope in ε′:** not the tangent at T_s but the slope of q_sat between the skin and the wet surface of the same available energy, found by three
  repetitions. So β_l gives E = K E_p on the real, curved q_sat, which is what section 5 asks for; at K = 1 it is exactly 1.
- **C_H:** β needs C_H, and C_H needs β through the surface's virtual temperature. β is first formed with the neutral C_H, then once more with the final one.
- **m is a depth over the bare share**, W a mean over the cell's land. Order in a step: the bare share's liquid loss leaves m; rain, melt and dew enter m up to TEW;
  then m = min(m, W): everything else has been drawn from below m as long as there was water there.
- **No more than there is:** each share is limited so that a saturated skin over dry air would take at most a quarter of its store in a step.
- **Vegetation on** together with this key is refused for now. A dry model too. Extra knobs: `evaporable_water` (20), `readily_evaporable` (9), `dry_layer` (0.015 m),
  `vapour_diffusivity` (2.12e-5 m² s⁻¹).
- **C2 as judged:** steady state under constant sunlight, longwave and air, no ground heat, and the *same* C_H for the drying and the wet surface (that is what the formula
  assumes). The ratio with the model's own, stability-dependent C_H on both is printed beside it.
- **D, details fixed before its run:** the drying layer starts with W = 75 kg m⁻² (from full is printed). D0 holds the store full for the whole window and is read on day 1 of each
  event. Evaporation is the sum of the upward 15-minute values, as the lysimeter data count it (dew is separate there). D4 pools all dry days of all lysimeters. The standard error is that of
  model minus observed over the 11 wettings, divided by the observed mean.
- **Input check, no evaporation in it:** FAO-56 eq. 39 gives 18 W m⁻² more downward longwave than the 7381 measured values (rms 29). Not corrected, as decided. Median albedo of the bare soil 0.170
  (198 days). All 23 events are kept.
- **A fault found on the first start of D, before it printed any number, and mended:** dew was decided by the skin at the *start* of the step. When the sun turned dew into evaporation
  within a step, an empty store lost water like a wet surface (m = −0.002 mm; the assertion of B stopped the run). Dew is now decided by the sign of the flux. No constant changed.
  B's own scenarios had not caught it; test `b_dew_is_decided_by_the_flux` does (it fails with the old rule).

## 13. Result of the column stage (2026-12-24, judged once)
**Verdict: undecided, which counts as not passed. The owner decides.** The control D0 missed, so by the rule D says nothing about the soil.

| part | result | limit | |
|---|---|---|---|
| A off | identical: six cases, 1 and 3 threads | bitwise | pass |
| B budgets | ≤ 1.1·10⁻⁹ W m⁻², ≤ 6·10⁻¹⁷ kg m⁻² s⁻¹; 15 min against 1 h 0.0–0.24 % | 10⁻⁶, 10⁻⁹, 2 % | pass, after the mended fault of section 12 |
| C1 | all ten days within 0.005 mm | 0.05 | pass |
| C2 | largest difference 0.0025 (0.027 with the model's own C_H) | 0.03 | pass |
| C3 | exact | | pass |
| C4 | 0.1 % | 2 % | pass |
| D0 day 1 held wet | 7.99 / 4.28 mm = 1.87 | 0.80–1.20 | **missed** |
| D1 days 1–6 | 15.09 / 12.00 = 1.26 ± 0.07 | 0.83–1.17 | **missed** |
| D2 days 1–2 | 9.61 / 6.45 = 1.49 ± 0.07 | 0.83–1.17 | **missed** |
| D3 days 5–6 | 1.77 / 2.56 = 0.69 ± 0.10 | 0.71–1.40 | **missed**, by less than its error |
| D4 daily rms | 1.26 mm against 2.14 of today's bucket | not above | met |
| E dry land | 1.000 against 1.000, no runoff | −0.02 | pass |

*Afterwards, changes nothing in the verdict:* FAO-56's reference evaporation on the same first days, from the same weather, is 6.0 mm. A wet bare soil should give about 1.05 times that
(Example 31), 6.3 mm; the model held wet gives 8.0, the lysimeters 4.3. So two things meet: the model's wet surface evaporates about a quarter more than FAO's, and the real soil was no
longer fully wet on day 1. The second means that D0 was not a clean control; the choice was mine. The formula longwave is also 18 W m⁻² too high against the measured values.

## 14. Why did D0 miss? One diagnosis, list and limits fixed before it (2026-12-24, ordered by the coordinator)
D1–D4 are not run again; scheme and constants stay. **Seen before this list was written:** a quick FAO-56 reference evaporation of the 11 first days (mean 6.0 mm, section 13), so the
answer to question 1 is roughly known to me. The rest is not computed yet.
Gap to explain, means over the 11 wettings: 7.99 (model, held wet) − 4.28 (lysimeters) = **3.71 mm** on day 1.

**1. Which side is off?** R = 1.20 · ET_o, FAO-56's upper limit K_c max for a wet bare soil (Example 31), ET_o by eq. 6 from the same weather.
- model / R > 1.2: the model's wet rate is too high. Between 0.8 and 1.2: it is not.
- lysimeter / R < 0.8: the lysimeter's surface was not at the potential rate on day 1.
- Shares of the gap: (model − R) and (R − lysimeter).
- When in the day: lysimeter over model for 6–10, 10–14, 14–18 h and the night. A share that falls through the day means that the surface dries on day 1.

**2–4. The model's wet rate with one term replaced at a time** (soil held wet, everything else as in D0):
| term | replaced by | source |
|---|---|---|
| net radiation | the model's own, moved to the measured net radiation (events that have it only) | lysimeter files |
| longwave | formula values less the measured bias, 18.2 W m⁻² | section 12 |
| albedo | median of the measured first days after a wetting | lysimeter files |
| z₀ 4 mm (the test's value; not the land default of 0.1 m) | 1 mm and 10 mm; beside them the default 0.1 m | Meier et al. (2022): bare soil 0.01–10 mm, "frequently around" 1 mm; 10 mm in CLM5 |
| z₀h = 0.1 z₀ | z₀ exp(−0.13 (u* z₀/ν)^0.45) | Zeng & Dickinson (1998) as in Meier et al. eq. 14 |
| gustiness 1 m/s | none, the wind is measured | — |
| stability | neutral C_H | — |
| history | held wet from day 1 only, not since the start | — |

No roughness of this site's bare soil was found in an opened paper: Colaizzi et al. (2004), on these lysimeters, assume z₀h = 0.1 z₀ (abstract read; the paper is refused to scripts).
Wind and air are measured at 2 m, the height used. Day 1 is 0–24 h local time; water falling on it and the driver column's energy balance are printed.

**Reading.** One side or one term is **the main one** if it explains at least half of the gap (1.86 mm); it **counts** from a fifth (0.74 mm); else minor. None at half: "none stands out".
A main term in the exchange (roughness, z₀h, gustiness, stability) would be a finding for the owner's list, not a repair.

### Result of the diagnosis (2026-12-24; D1–D4 not run again, nothing changed in scheme or constants)
`tools/bare_soil_day1.py` and test `d0_diagnosis`. Means over the 11 wettings, day 1:

| | mm | against R |
|---|---|---|
| model, held wet | 7.99 | 1.17 |
| R = 1.20 ET_o, FAO-56's upper limit for wet bare soil | 6.82 | 1 |
| lysimeters | 4.29 (sum of the quarter hours; 4.28 daily) | 0.63 |

**The main side is the lysimeters' surface: it was not at the potential rate on day 1.** R − lysimeter = 2.53 of the 3.69 mm gap (69 %, limit half). Model − R = 1.17 mm (32 %): it counts, but is
not the main one, and model/R = 1.17 is inside the fixed 0.8–1.2 (near its edge). Lysimeter over model by the hour: 0.65 (6–10 h), 0.59 (10–14 h), 0.39 (14–18 h), 0.67 (night). It is
lowest in the afternoon, as for a surface that dries during day 1, but it is below 1 from the morning on. On the two cool, moist events of 2019 (days 82, 131) model and lysimeter agree
within 8 %; the gap is large on windy or dry days (2011 day 124: 14.9 against 6.3 mm).

| one term replaced | day 1, mm | removes of the gap |
|---|---|---|
| net radiation measured (5 wettings) | 10.41 → 9.10 | 1.32 of 5.23 (25 %) |
| longwave − 18.2 W m⁻² | 7.65 | 9 % |
| albedo 0.155 | 8.08 | −3 % |
| z₀ 1 mm | 6.78 | 33 % |
| z₀ 10 mm | 9.21 | −33 % |
| z₀h by Zeng & Dickinson | 8.60 | −17 % |
| no gustiness | 7.90 | 2 % |
| neutral C_H | 8.22 | −6 % |
| wet from day 1 only | 8.24 | −7 % |
| *beside:* z₀ 0.1 m, the land default | 16.82 | −239 % |

- **Among the terms of the model none stands out** (none reaches half). Roughness counts, but in both directions: the published range 1–10 mm moves the wet rate by ± 1.2 mm.
- Net radiation: the model has 230, the lysimeters 171 W m⁻² (5 wettings). The measured value belongs to the real, drier and warmer surface, which emits more, so 25 % is more than the
  share of the input alone.
- Day 1 is 0–24 h. Water fell on it in 2 of 23 events (0.23 and 0.85 mm). Energy of the driver column: net radiation 183, sensible heat −50 (down), ground 1 W m⁻², the rest evaporation;
  residual within the limit of B.
- u* in the z₀h formula is the neutral one.
- **What it means for D:** D0 asked the wrong thing. It took for granted that day 1 is still at the potential rate; it was not. So D0 does not show a wrong weather input or driver.
  **The verdict stays undecided.** A new control would be a new rule and a second reading; that is not mine to decide.
- **For the owner's list, not a repair:** with the land default z₀ = 0.1 m (z₀h 0.01 m) a wet bare soil under this weather evaporates 16.8 mm a day, 2.5 times R and 2.1 times the 4 mm
  value. Bare soil in the literature read here has 0.01–10 mm. In the 3-D model the air would answer and damp this; how much was not measured.

## 15. Review after the verdict (2026-12-24)
Three faults of the new code, mended; the output of D and of the diagnosis is the same to the last printed digit afterwards (D's program was run again for this check only).
- Ground without any water (W = 0) took up no dew, because β = 0 leaves no flux whose sign could be read. The skin is then compared with the air.
- A store with TEW − REW smaller than one step's evaporation could be overdrawn. The keys now need TEW − REW ≥ 3 kg m⁻² (default 11).
- The viewer did not look up a `bare_fraction` map under its data folder.

## 16. For the record (2026-12-24, asked for by the coordinator)
- The model's wet rate, 1.17 times FAO's upper limit, is inside the band of 0.8–1.2 but at its edge, and the formula longwave that went in is 18 W m⁻² too high. No action.
- "Not passed" is partly the test's fault: the lysimeters stood at 0.63 of FAO's limit on day 1, and **no scheme that lets wet ground evaporate at the potential rate could have met D0, because the lysimeters' surface was at 0.63 of that rate on the first day**. (At FAO's upper limit, 6.82 mm, the ratio would be 1.59; the rule allowed 1.20.) A fair second test needs a new rule, fixed beforehand, and other data.
- **Owner's decision, 2026-12-24:** off, recorded as not passed, no Earth year. The code stays on its branch; only this plan with its results, the tools and the diagnosis are merged. No soil line in SPEC.md (question 251 closed).
- The land's default roughness on bare ground: `bare-ground-roughness.md` (question 265).

## 17. A fault in the input, found by the code review after the verdict (2026-12-24)
**The sunlight in the weather file of 2011 (`w2011.xlsx`) does not follow the lysimeters' own:** correlation of the daily means 0.14 (days 21–150), against 1.00 in 2016 and 2019 (one lysimeter of 2016 has a bad day). On
day 124 it has 170, the lysimeter 344 W m⁻². For 2009 nothing can be compared in the bare window. I had not checked this.
- **What it touched:** the cloud factor of the formula longwave in 2011 (4 of the 11 wettings, 6 of the 23 events) and ET_o of those days. **What it did not touch:** the absorbed sunlight, which came from the lysimeters themselves.
- **D is not run again.** From the numbers already printed, without 2011 (7 wettings): D0 1.74, D1 1.39 ± 0.10, D2 1.54 ± 0.11, D3 0.87 ± 0.12. D0 is missed as before, so **the verdict stays "undecided", not passed**;
  D1 and D2 are missed too, D3 would be met. D4 cannot be formed from the printed numbers.
- **The diagnosis holds:** lysimeter over FAO's upper limit 0.63 as recorded; 0.61 with the lysimeters' sunlight where it exists; 0.61 without 2011.
- **The longwave bias holds:** +24 in 2011, +18 in 2016 and 2019 (W m⁻²; 95 % of the measured values are from the last two).
- The example of 2011 day 124 (14.9 against 6.3 mm, section 14) had about 70 W m⁻² too much longwave; it should not be quoted for wind and dryness alone.
- The tools keep the input as used, so the recorded numbers can be made again; `bare_soil_day1.py` prints both values, and `bare_soil_forcing.py` names the fault.
