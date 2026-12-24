# Drying bare soil: proposal and pass rule (stage 1, line 3)

Branch `land-soil-resistance`, 2026-12-24. Owner's ruling (question 239): a resistance for wet land, "judged only on
bare and sparsely covered ground. The plants' part waits for the vegetation work and is recorded as such."
Nothing is built. No run of the model, no fit. The new form has not been computed on any drying event.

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
| CLM5 technical note, eqs. 5.72–5.81 (form of Swenson & Lawrence 2014) | yes | vapour path through a dry layer |
| CTSM code `SurfaceResistanceMod.F90` (UCAR, permissive licence) | yes | check of the same; Lee & Pielke (1992) |
| Noah-MP code `ResistanceGroundEvaporationMod.F90` and its table (UCAR, free licence) | yes | formulas of Sakaguchi & Zeng (2009), Sellers et al. (1992) |
| SURFEX v7.2 documentation (supplement of Masson et al. 2013) | yes | two-store "force-restore" soil; diffusivity ∝ 1/p |
| Manabe (1969), eqs. 18–20 | yes | today's bucket |
| Tang & Riley (2013), He & Kobayashi (1998) | yes | critique of the empirical resistances; a dune sand |
| Mutziger et al. (2005), doi:10.1061/(ASCE)0733-9437(2005)131:1(59) | abstract only | accuracy of the FAO-56 form: "about ±15%" |
| Swenson & Lawrence (2014) 10.1002/2014JD022314; Sakaguchi & Zeng (2009) 10.1029/2008JD010834 | **no** (publisher refuses scripts) | read through the notes and codes above |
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
