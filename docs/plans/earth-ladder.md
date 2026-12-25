# The Earth ladder: order, runs and reading sheet

Coordinator, 2026-12-24, after the owner's decision of that day (docs/progress.md, entries 24 and 34). **Written before the first
run.** Nothing is tuned, no default changes. The frozen gate Earth (T42, prescribed sea surface) with one more repair in each run.

## 1. Order
| step | what is added | compared with |
|---|---|---|
| 0 | nothing: the frozen gate Earth, year 7 (`tcm-wt-maps/out/q141/year`) | – |
| 1 | sea: `ocean_scalar_roughness = "smooth"` (#161) | step 0 |
| 2 | heat radiation: `lw_form = "few_band"`, if it passes its rule; *amended 2026-12-24 (owner, through the advisor; before the judging):* also if parts 1–3 are met and part 4 is missed only where the high air holds more than 8 mg/kg of vapour, then as "not passed: part 4 missed in wet high air", off by default | step 1 |
| 3a, 3b | each of the two rain forms, singly, on step 2 | step 2 |
| 4 | ice sheets and open snow smooth (question 275 (b), owner, 2026-12-24); snow under forest unchanged, ground without trees inside forest cells does change; taken as "not passed" (C1; question 286) | the step it is set on: named before its start |

**Changed on 2026-12-24 (owner):** the first order was radiation, sea, land, rain. The sea comes first because it is ready and the radiation is
not; the owner does not want the ladder to wait. The land step is dropped: the soil repair did not pass its column rule. Each step is
compared with the step before it. If the radiation does not pass, the owner is asked before anything goes on top of step 1.

**Order changed again on 2026-12-24, late evening (owner, word for word: "One last version of the formula, and yes to the snow year."):** the radiation failed its judging (part 2). The smooth snow (step 4) runs next, on top of step 1 (sea), as "not passed". Later steps are compared with the step before them **as run**: if one last version of the radiation passes, it is set on sea + snow. Two years, year 8 read.
*Known gap, before the start:* step 1's year did not save `tauu_sea` and `tauv_sea`, so the stress on coastal water has no year to be compared with in this step; step 1 is not run again.

**Base of the next steps (2026-12-25, decided through the advisor in the owner's place):** step 1's year, sea on, snow off. "Compared with the step before" means the last step that is kept; this replaces "as run" of 24 December. The snow year (section 6a) is a recorded side reading.

## 2. Runs
Same case, start (`out/q56/t42_gate_x81/restart`), output and stations as step 0. **Two model years (step 2: three, see section 5): year 7 is discarded, year 8 is read** (as for #65).
4 threads, once. **Binary:** each step has its own release build, frozen; its commit and checksum are written here before the start, with the proof that with the keys of this step off it gives the step before
bitwise (short run or `scripts/regress`). No second run and no other choice after the result. Exit code other than 0, or a run cut: stop, tell the owner.

**What counts as a difference:** a change larger than the range (largest minus smallest) of the gate's years 2–6 of the same quantity, where saved, otherwise "range
not known". (Two single years of the same climate differ by more than such a range in about one row of ten.) So: beyond one range **"marginal"**, beyond two ranges **a finding**. A row predicted
beforehand (section 4) is a finding beyond one range already. The land's soil water and snow have had one year to settle, not equilibrium. The range of each row is computed and committed before the run ends. Step 0 is itself year 7 of the same model.

**Step 1, entered before the start (2026-12-24):** binary from commit 2f0b206c6131 (model code identical to main 847eb37), sha256 7762c585cbe85353f8472ddbe8cae5781e60106a7c47842548a7638ff1e6c133. Key off: three days
bitwise equal to the control's binary in every array, table and restart. Case `cases/bench/ladder/gate_sea_t42.toml` (branch `ladder-sea`, ab4b436): the control's case but for the key, the length and the two windows on year 8.
Script `tools/ladder_sheet.py`, ranges `docs/plans/earth-ladder-ranges.json`, both committed there before the start. Time limit 14 h (estimate 4.7 to 7.8 h).
**Output added from step 2 on (2026-12-24, before step 2):** the wind `u` in the snapshots, so that the depth of the mixed layer can be computed in the model and in ERA5 by the same definition (bulk Richardson number 0.25; question 284). Output only.
**Rows without a known range** (surface heat split, net heat into the sea, stations, 10 m state, storms: single years never saved them): the change is given beside the difference of the two equal years the script prints, as
information; the words "marginal" and "finding" are not used for them, except that the predicted rows of section 4 are read by r.

## 3. Reading sheet, the same at every step
**A. Must hold (a miss stops the ladder):** exit 0; no abort, no non-finite value; energy closure of the air ≤ 0.5 W m⁻² and water closure as in the P5
gate; humidity fixer ≤ 1 % per day; grid-point storm index as in the P5 gate; spectral and vertical Courant numbers < 1.

**B. Read as differences to the step before, never against limits, because nothing is retuned:** outgoing longwave, albedo, net balance at the top, shortwave and longwave cloud
effect, cloud cover (total, low, middle, high), cloud water and ice; temperature over land (year, summer, winter), 35 stations: mean, daily maximum and minimum, day-night
range; snow and ice cover. The rows of P4 and P5 are printed with "not to be read against limits".

**C. Meaningful in themselves, because the sea surface is held** (value, observed value, change):
1. The surface's heat split into warmth and vapour: open sea, land, globe; sea by the latitude bands of `tools/surface_heat_split.py`; evaporative fraction of land.
2. The air's heat budget in four numbers, beside Stephens et al. (2012).
3. Rain: globe, sea, all land, driest class below 60°, India in June to August; convective share; ratios to GPCP. Runoff share of land rain.
4. Humidity: the rainless-day measure of question 142; the air over the open sea at 10 m and 850 hPa, its temperature at 850 hPa; over the open sea also the air–sea temperature difference and the mean 10 m wind.
5. Shape: zonal and map correlation of rain, position of the rain belt, jets.
6. **Net heat flux into the sea, globe and 10° bands:** what a coupled Earth would do next.
7. Storms, step 1 only: tropical storm counts and the largest 10 m wind of the year, as information. The heat per drag in strong wind halves, so counts of the frozen Earth do not carry over.

**No step passes or fails as a whole.** The sheet says what changed, by how much, whether beyond the range, and toward or away from the observations. Whether anything is
switched on is the owner's decision.

## 4. Step 1: prediction and how it is read (fixed before the run)
Prediction with today's air held fixed (`docs/plans/sea-heat-roughness.md`): latent heat of the open sea 116.3 → 104.0 W m⁻²; sensible 2.9 → 3.4; the globe's rain −0.24 mm/day from the
open sea alone (−7 %), −0.28 with coastal water (−8 %), from 3.40.

Real change of the globe's rain ΔP = year 8 of step 1 − step 0. With r = ΔP / (−0.28 mm/day) (the top row was added on 2026-12-24 at 11:40, when the run was at day 2280 and year 8, from day 2556.75, did not exist yet; before, ≥ 0.75 had no upper end):

| r | reading |
|---|---|
| > 1.25 | more than predicted: the air strengthens it |
| 0.75 to 1.25 | the air hardly resists: about as predicted |
| 0.25 to 0.75 | the air makes up part of it |
| 0 to 0.25 | the air makes up most of it |
| < 0 | the opposite of the prediction |

If |ΔP| is within the range of years 2–6: "no change beyond the year-to-year range", whatever r is. The same reading for the latent heat of the open sea (−12.3 W m⁻²).

**Net heat into the sea, the same r:** latent −12.3 and sensible +0.5 give **+11.8 W m⁻² over the open sea, +6.6 as a mean over the globe** (open sea is 0.559 of it), coastal water left out. This is the most
consequential number of the step: on a prescribed sea surface the heat only shows in the budget; **a coupled Earth with this option would warm until it is paid back, so the option could not be switched on there without a new tuning.**

r for the net heat mixes two things: the prediction holds latent and sensible heat only, the real change also the radiation that changed clouds and air alter. The parts (latent, sensible, shortwave, longwave) are given beside it.

**What explains r,** over the open sea: the change of evaporation at the old air (the prediction) and the part from the changed air, split into 10 m humidity, air–sea temperature difference and 10 m wind, by putting the new air's terms one by one into the new law. It is done at the lowest level (about 60 m), not at 10 m, from monthly mean differences; what is left over is shown as "rest". A loss of rain alone does not show the cause: the first rain form gave −0.27 mm/day too.
**Water:** change of global rain against change of global evaporation, sea and land apart.
**Warmth (row C2), expected:** less condensation in the air with the same loss by radiation must be met by more sensible heat, or the air cools and radiates less. Which of the two happens is stated; no number is predicted.
**Expected by the coordinator:** r between 0.25 and 0.75, because drier, unchanged sea air raises evaporation again. An expectation, no limit.

## 5. The rain rule at steps 3a and 3b
The construction of "Question 142 (ii)" (docs/progress.md) stays word for word; its limits come from the step before (step 2), not from the old control:
- E = rain of step 2 in the driest class below 60° minus GPCP. "Main cause": at least half of E goes, and the humidity on rainless days rises from step 2's own level by no more than 0.024.
  "Moved, not removed", "contributes" and "not the main cause" (less than 20 % of E) as written there. The number 233 mm/yr is not used any more.
- 0.024 is the measured range of single years of the frozen Earth; step 2 has too few years to measure it anew, so the width stays and only the level is new.
- If E is smaller than twice the chance error of the difference, there is nothing left to judge: "not judgeable on this control".
Three years as before, year 7 discarded, years 8 and 9 read, with the record |ln(rain / GPCP)| beside the verdict. Step 2 is therefore run once over years 7 to 9: year 8 is read against step 1 (section 2), years 8 and 9 are the control of step 3. The numbers are written down before
the runs of step 3 start.
**Condition on both verdicts (added 2026-12-24, before step 2; questions 278, 285):** both forms are judged on convective rain that falls in showers of one or two steps (3-D: about 86 % of the convective rain, 45–50 % in a single step; in the column all of it, a nearly fixed number of steps apart), with 85–89 % of the tropical sea rain
from the large-scale scheme. The rate while it showers is the same at half the step (3-D: 63 against 61 mm/day), so the forms are not read again at 7.5 min; the *amount* of convective rain over the tropical sea is not (0.60 against 0.39 mm/day). If the convection is ever repaired, both forms, and the earlier "main cause" of the first form, are judged again.
**Absolute rows at the top of the atmosphere are valid for the 15 min step only** (outgoing longwave matches CERES at 15 min); differences between steps of the ladder are not affected.
If the radiation does not pass, there is no step 2; then, and only on the owner's word, the rain forms are judged on step 1 by this same construction.

**Output, added 2026-12-24 before any run of step 2:** every year from step 2 on also writes `tauu_sea` and `tauv_sea` (stress on the water alone, off by default), so that the smooth snow of step 4 can be compared over coastal water with the year before it. Output only; no limit changes.

### 5a. Steps 3a and 3b on step 1 (amended 2026-12-25, before any number of year 9 and before either run)
**Base: step 1, sea on, snow off.** The longwave form failed, so there is no step 2; the owner let the advisor decide (docs/progress.md, "DECISIONS" of 2026-12-25, 09:15). "Step 2" in section 5 now reads "step 1". "Compared with the step before" means the last step that is kept; the snow year is a side reading.
**Control: years 8 and 9 of step 1.** Step 1 ran to the end of year 8; year 9 continues it with the same program (sha256 7762c585…) from a copy of its restart, into a folder of its own: case `cases/bench/ladder/gate_sea_y9_t42.toml`, other windows and three more output fields only. Proof before the start: three days on from day 2922
with step 1's own case and with this one give the same 224 restart arrays, fields, tables and streams bit for bit; only lists of names and start days differ; snow, soil water and sea ice of the restart equal the last snapshot of year 8.
**The construction is not changed.** What follows from it here: chance error of the difference of two two-year means 31 · √(1/2 + 1/2) = **31 mm/yr** (31 is the scatter of seven single years of the frozen Earth, kept like the 0.024 because step 1 has too few years); judgeable if E ≥ 62; limits in whole mm/yr as in the first rule.
The conditions of section 5 stay, among them: **both verdicts hold for convective rain that falls in showers of one or two steps.** The trigger that cuts the showers is not repaired (question 294); if it ever is, both forms are judged again.
How much hangs on it: two 60-day globe runs (PR #185, `docs/plans/convection-trigger.md`, section 8) give convection 15 % of all rain on the globe as the model stands and 63 % without the humidity trigger, at the same total (3.3 mm/day). Both forms are judged with the 15 %. No limit changes by this.
**New, 20° S–20° N:** a change smaller than what the time step alone does (15 → 7.5 min, `docs/plans/time-step-convergence.md`, section 12) is read as **"within what the step alone does"**: outgoing longwave +3.0 ± 0.9 W m⁻² (the ruling); in the same way, by their own numbers there, clear-sky longwave +1.5 ± 0.3 and absorbed sunlight +2.7 ± 1.9. The size counts, not the sign.

| | 3a | 3b |
|---|---|---|
| key, `[condensation]` | `reevaporation = true` (form `"cam3"`, the default form) | `reevaporation = true`, `reevaporation_form = "ifs_cy41r2"` |
| source | NCAR/TN-464+STR (CAM 3.0), eq. 4.139, k_e = 1e-5 | IFS Documentation Cy41r2, part IV, eqs. 7.71–7.77 after Abel and Boutle (2012, not read); eq. 7.76 is misprinted, its integral is built |
| code | `physics/rain_evaporation.rs`, 58f066c, PR #151 | `physics/rain_evaporation_ifs.rs`, da72cfa and the review's repairs, PR #156 |
| in main | yes, off by default | yes, off by default |
| tests | rate and bounds by hand, water and energy closure, never above saturation, off = bitwise | the same, the integral over drops, step size, against the offline tool |
| earlier verdict on the gate Earth (PR #151, #156) | "Main cause": 349 → 181 mm/yr, share 0.72 ± 0.11, humidity +0.017 | "Moved, not removed": 232.7 (limit 233), share 0.50 ± 0.11, humidity +0.051 |

Neither treats convective rain. Cases `cases/bench/ladder/gate_sea_rain_cam3_t42.toml` and `gate_sea_rain_ifs_t42.toml`: step 1's case, one form each, years 7 to 9 from the same start, plus `u`, `tauu_sea`, `tauv_sea`. Rule and limits: `tools/ladder_rain.py`; the ladder's sheet against the mean of years 8 and 9: `tools/ladder_sheet.py sheet RUN CONTROL8+CONTROL9 --rain`.

**Prediction, against step 1.** From the finished pair of the gate Earth (test minus its control), since the sea option changed the land's rain little; the loss offline on the air of step 1's year 8 (`tools/ladder_rain.py offline`), less the 6 and 7 points by which the runs came out below such an estimate:

| | 3a, first form | 3b, second form |
|---|---|---|
| large-scale rain of the driest class lost on its way (offline 0.61, 0.90) | 0.55 | 0.83 |
| the same, all land (offline 0.33, 0.67) | 0.25 | 0.57 |
| rain, driest class below 60° | falls; 0.6 to 0.8 of E goes | falls; 0.3 to 0.7 of E goes |
| humidity on rainless days there | +0.02 (0.01 to 0.03) | +0.05 (0.03 to 0.07) |
| **expected word** | "Main cause"; the humidity limit is near | not "Main cause": "Moved, not removed" or "Contributes", which of the two is near chance |
| rain and evaporation of the globe, mm/day (latent heat, W m⁻²) | −0.26 (−7.5) | −0.36 (−10.5) |
| rain, all land, mm/day | −0.25 | −0.5 |
| convective share of the globe's rain | 0.14 → 0.3 | 0.14 → 0.6 |
| outgoing longwave, W m⁻²: globe; 20° S–20° N | −4; −7 (beyond the step's 3.0) | −3; −7 |
| absorbed sunlight, globe (clouds reflect more) | −4 | −4 |
| net at the top | within ±0.5 | within −1 to 0 |
| south-west US and Sahara | too dry | wetter than with 3a; Australia and southern Africa too dry, Arabia wetter |

A row of the sheet predicted here with a number is a finding beyond one range; all others by section 2. No limit follows from this table.
**Program for both:** release build of e4853206f9bf (model code of main 97523e3; source tree proved with `scripts/built_from`), sha256 587780fec22a863f15a111ee3ab3b1b824963b934913158f0a3397520f167bb2. Both keys off: three days from the same start equal step 1's program bit for bit in 614 of 615 files; `meta.json` differs in the commit only.
With each key on: three days, exit code 0, no warnings, all new fields written.
**Order:** 3a, then 3b, each once, on the coordinator's word. The limits are written into section 5b from years 8 and 9 before either starts.

### 5b. The limits, from years 8 and 9 of step 1 (2026-12-25, before either run starts; `docs/plans/earth-ladder-rain-limits.json`)
Year 9: exit code 0, all rows of A met. Driest class below 60°, 6-hourly means:

| | year 8 | year 9 | mean |
|---|---|---|---|
| rain, mm/yr | 306 | 301 | **303** (GPCP 116) |
| humidity on rainless days (24 h) | 0.320 | 0.325 | **0.3225** |

- **E = 187 mm/yr, chance error of the difference 31** (17 % of E): six times the error, so **judgeable**.
- **"Main cause":** rain ≤ **210** mm/yr and humidity rise ≤ 0.024 (at most 0.3465). **"Moved, not removed":** rain ≤ 210, humidity higher. **"Contributes":** 210 < rain ≤ 266. **"Not the main cause":** rain > **266**.
- |ln(rain / GPCP)| of step 1: driest class 0.96, all land 0.32. Rain of the globe 3.29 mm/day; 20° S–20° N outgoing longwave 260.8 W m⁻² (years 260.8, 260.9).
- *Known when this was written:* while testing the scorer on finished runs, the first form's old run on the gate Earth (PR #151) was read once against year 8 of step 1: 181 mm/yr, humidity 0.345. No limit or prediction was changed by it; it shows how near the humidity limit is (0.3465).

### 5c. Step 3a, first form: result (2026-12-25; written and pushed before any number of 3b was opened)
Exit code 0 after 6 h 32 min, no warnings, all of A met. Whole sheet and score: `docs/plans/earth-ladder-step3a-sheet.md`.

**Verdict by 5b: "Main cause".**

| driest class below 60° | step 1 | 3a | limit |
|---|---|---|---|
| rain, mm/yr | 303 | **166** | ≤ 210 |
| share of E that goes | – | **0.73 ± 0.17** | ≥ 0.5 |
| humidity on rainless days | 0.3225 | **0.341, +0.019** (years 0.336, 0.346) | ≤ +0.024 |

The rain limit is met by 44 mm/yr, 1.4 chance errors. The humidity limit is met by 0.005; the second year alone lies at +0.0235, just inside.

| prediction (5a) | predicted | real |
|---|---|---|
| large-scale rain lost on its way: driest class; all land | 0.55; 0.25 | 0.52; 0.26 |
| share of E that goes | 0.6 to 0.8 | 0.73 |
| humidity there | +0.02 (0.01 to 0.03) | +0.019 |
| rain and evaporation of the globe, mm/day (latent heat, W m⁻²) | −0.26 (−7.5) | −0.27, finding (−7.8) |
| rain, all land, mm/day | −0.25 | −0.32, finding |
| convective share of the globe's rain | 0.3 | 0.33 (from 0.14), finding |
| outgoing longwave, W m⁻²: globe; 20° S–20° N | −4; −7 | −4.4, finding; −7.7 |
| absorbed sunlight, globe | −4 | −4.8, finding |
| net at the top (every step) | within ±0.5 | −0.37, within the range |
| too dry | Sahara, south-west US | Sahara yes (35 against 55 mm/yr); **south-west US hardly** (272 against 307) |

- **Tropical rule, 20° S–20° N:** outgoing longwave −7.7, clear-sky longwave −3.1, absorbed sunlight −9.0 W m⁻². All larger than what the step alone does (3.0, 1.5, 2.7).
- **Rain by region, mm/yr, step 1 → 3a (GPCP), with \|ln(rain/GPCP)\|:** driest class 303 → 166 (116) 0.96 → 0.36; all land 1055 → 938 (769) 0.32 → 0.20; Sahara 188 → 35 (55) 1.24 → 0.43; Arabia 292 → 88 (93) 1.15 → 0.05; south-west US 385 → 272 (307) 0.22 → 0.12; Australia 417 → 288 (314) 0.28 → 0.09; **southern Africa 360 → 255 (395) 0.09 → 0.44, away.**
- **Clouds, findings:** shortwave cloud effect −45.0 → −49.8 (CERES −45.2, away), longwave 23.1 → 25.8 (25.8, toward), cloud cover 0.560 → 0.582 (0.674), cloud water +15 %. Sunlight and longwave both lose 4 to 5 W m⁻², so the net hardly moves.
- **Water and heat:** evaporation over the open sea 118 → 109 W m⁻², over land 60 → 52 (X-BASE 39). Net heat into the open sea 10.9 → 10.6, within the difference of two equal years (0.5).
- **Stations:** mean +0.1 K, day-night range −0.04 K: nothing beyond two equal years.
- **What it does not say:** convective rain does not evaporate in this form; the verdict holds for the convection of today (15 % of the rain, showers of one or two steps); the constant is an Earth value. Switching it on is the owner's.

### 5d. Step 3b, second form: result (2026-12-25; opened after 5c was pushed as 744cf66)
Exit code 0 after 6 h 35 min, no warnings, all of A met. Whole sheet and score: `docs/plans/earth-ladder-step3b-sheet.md`.

**Verdict by 5b: "Contributes".**

| driest class below 60° | step 1 | 3a | 3b | limits |
|---|---|---|---|---|
| rain, mm/yr | 303 | 166 | **239.5** | 210 and 266 |
| share of E that goes | – | 0.73 | **0.34 ± 0.17** | 0.5 and 0.2 |
| humidity on rainless days | 0.3225 | 0.341 | **0.382, +0.060** (years 0.386, 0.379) | +0.024 |

The rain lies less than one chance error (31) from both limits, so the word could by chance have been the one beside it. **That it is not "Main cause" is not chance:** the humidity rises by two and a half times the limit in both years. The effect itself is two chance errors from nothing.

| prediction (5a) | predicted | real |
|---|---|---|
| large-scale rain lost on its way: driest class; all land | 0.83; 0.57 | 0.80; 0.57 |
| share of E that goes | 0.3 to 0.7 | 0.34, at the lower edge |
| humidity there | +0.05 (0.03 to 0.07) | +0.060, finding |
| rain and evaporation of the globe, mm/day (latent heat, W m⁻²) | −0.36 (−10.5) | −0.35, finding (−10.1) |
| rain, all land, mm/day | −0.5 | −0.48, finding |
| convective share of the globe's rain | 0.6 | 0.63 (from 0.14), finding |
| outgoing longwave, W m⁻²: globe; 20° S–20° N | −3; −7 | −3.3, finding; −6.2 |
| absorbed sunlight, globe | −4 | −4.3, finding |
| net at the top (every step) | −1 to 0 | −0.96, finding |
| regions | south-west US and Sahara wetter than with 3a; Australia and southern Africa too dry; Arabia wetter | south-west US yes (328 against 272); **Sahara not** (33 against 35); Australia too dry (146, GPCP 314); southern Africa too dry (312, GPCP 395) but wetter than with 3a; Arabia yes (435, GPCP 93) |

- **Tropical rule, 20° S–20° N:** outgoing longwave −6.2, clear-sky longwave −2.8, absorbed sunlight −7.9 W m⁻²: all larger than what the step alone does (3.0, 1.5, 2.7).
- **Why less goes than with 3a although more evaporates:** 273 of 340 mm/yr of the class's large-scale rain never arrive, but convective rain, which does not evaporate in the scheme, rises there from 21 to 173 mm/yr (3a: 33). Arabia: 13 to 377.
- **\|ln(rain/GPCP)\|, step 1, 3a, 3b:** driest class 0.96, 0.36, 0.72; all land 0.32, 0.20, **0.14**; Sahara 1.24, 0.43, 0.51; Arabia 1.15, 0.05, **1.54**; south-west US 0.22, 0.12, 0.06; Australia 0.28, 0.09, **0.76**; southern Africa 0.09, 0.44, 0.24.
- **Clouds, findings:** shortwave cloud effect −49.3 (away), longwave 25.0, cover 0.569, cloud water +19 %.
- **Heat:** evaporation over land 60 → 50 W m⁻² (X-BASE 39), sensible heat over the globe 8.0 → 14.3 (Stephens 24 ± 7). Net heat into the open sea 10.9 → 9.6.
- **Stations:** mean +0.2 K (nights +0.3), day-night range −0.10 K, away from the 10.3 K observed; two equal years differ by 0.1 and 0.08.

**Both forms beside the first pair (gate Earth):** 3a "Main cause" again (share 0.72 then, 0.73 now). 3b then "Moved, not removed" at 0.50, now "Contributes" at 0.34; the two shares differ by 0.16, less than their errors together (0.20). **What both verdicts hang on:** the convection of today, whose humidity trigger alone decides between 15 and 63 % of the rain (section 5a). With 3b the convective share is 63 % with the trigger in place. Neither form is switched on; the choice is the owner's.

## 6. Step 4 on step 1, smooth snow: entered before the start (2026-12-24)
**Program:** release build of commit 6c938a54a26a (main; source tree proved with `scripts/built_from` of PR #177), sha256 4792acd1485287de8f28e7afda0c8a1a20649a81a6de5afaf649b05be8449760. Snow key off, sea key on: three days from the same restart
bitwise equal to step 1's program in all 615 files but `meta.json`, which differs in the commit alone. **Case** `cases/bench/ladder/gate_sea_snow_t42.toml`: step 1's case plus `snow_roughness = "smooth"` and the map of trees (sha256 7f39cc49…); output only: `u` in the snapshots,
`tauu_sea`, `tauv_sea`. Three days with the key on: `run_health.json` says "smooth; trees from [surface.land] forest". Compared with step 1's year 8. Once, 4 threads, time limit 14 h (step 1 took 5.0 h).

**D. Ice sheets and snow** (section 4b of `snow-smooth-option.md`; `tools/ladder_sheet.py sheet TEST CONTROL --snow`; year mean and dark half-year: October to March in the north, April to September in the south):
1. Outgoing longwave at the top over the two ice sheets; sensible, latent, net longwave at the ground: Greenland's ice, Antarctica, open land and forest north of 50° N, all land (whole land cells: 49, 634, 65, 285, 1994).
2. Skin, 2 m and their difference there; share of the snow with the lowest level more than 5 K warmer than the skin (from the 73 snapshots, not from every hour: the hourly stream has neither).
3. 10 m wind and stress over Greenland and Antarctica (stress: size of the monthly mean vector).
4. Snow in kg m⁻² and cover by month, land north of 50° N without Greenland; its end: the day after 1 March on which the cover falls below half of February's.
5. Summit and South Pole, dark hours: `tools/polar_station_reading.py`. **A reading, no verdict.**
6. Coastal cells north of 50° N and south of 60° S: stress, sensible and latent heat of the whole cell; stress on the water alone. **Known gap:** step 1 did not save the last, so its value is given without a change; the 10 m stress of the whole cell mixes the water with the smoother land beside it. Whether the shared friction velocity matters for the water therefore stays open.

**Ranges:** `docs/plans/earth-ladder-ranges-snow.json`, gate years 2–6 from snapshots, for skin, 2 m, outgoing longwave, the 5 K share and snow. Heat, wind and stress at the ground: not known; beside them the difference of the two equal years.

**Prediction** (`tools/snow_roughness.py --run out/ladder/sea/years --trees MAP`; year 8 of step 1, air held, skin answering; W m⁻², K):

| | sensible heat | latent | skin | mean of the coefficients, sensible | burial by depth, sensible | moves without the option |
|---|---|---|---|---|---|---|
| Greenland | **+15.0** | −2.8 | −3.0 | +14.8 | +12.2 | 2.1 |
| Antarctica | **+16.5** | −1.6 | −4.5 | +16.2 | +11.1 | 0.2 |
| open land north of 50° N | **+5.1** | −2.6 | −0.5 | +4.2 | +1.0 | 3.8 |
| forest cells north of 50° N | +2.1 (small, not 0) | −1.3 | −0.1 | +1.3 | +0.4 | 1.9 |
| all land | +2.7 | −0.7 | −0.6 | +2.4 | +1.4 | 1.3 |

Sensible heat counts upward: "+" means the ground draws less from the air. Last column: the larger of |two equal years| and |step 1 − step 0|. *Limits:* 74 snapshots; all fluxes rebuilt offline: closure of the whole year met for Greenland only, on snow alone for all areas.
- The air's budget (C2): about +0.6 to +0.8 W m⁻² less loss at the ground over the globe (+2.7 on whole land cells, 0.208 of the globe; with coastal land 0.29).
- Signs only: 2 m temperature over land in winter colder; outgoing longwave less from the ice; snow stays longer; stronger wind at the ground at high latitudes. The sheet prints "met" or "not met" for: that temperature, the longwave at the top over Greenland and Antarctica, the snow's end, the 10 m wind over Greenland and Antarctica.
- Rain, sea air, heat into the sea, storms: no prediction. A change beyond the range is a surprise and is named so. (Step 1's predicted rows are not predicted here: "marginal" beyond one range, "finding" beyond two.)
- Skin is predicted with a number larger than its range over Greenland and Antarctica: a finding there beyond one range; elsewhere beyond two. In section D a change no larger than the difference of the two equal years is "not to be told from the weather" whatever the range (that difference is −2.5 K for the skin over Greenland, range 2.5).

**How r is read:** r = change of the year's sensible heat / prediction, for Greenland, Antarctica and open land north of 50° N, classes of section 4. **If the change is no larger than the last column: "not to be told from the weather", whatever r is.** The last column alone makes ± 0.14 in r for Greenland, ± 0.01 for Antarctica and
**± 0.75 for open land, so there one year cannot place r in a class with confidence**; it is printed with its ±. Beside r the same change over the two other predictions. Expected: r below 1, because the air above the ice cools less and gives part of the heat back; a guess, no limit.
Two land years do not bring the deep snow into balance.

**Stations, said beforehand: the option may lead AWAY from the measurement at Summit in the dark.** Step 1's year 8 draws 29.5 W m⁻² there (measured 17.7, range 16.5–19.2) with a wind of 2.8 m s⁻¹ (measured 6.4, "too low"): no verdict on the roughness. With the predicted 14 to 29 W m⁻² less in the winter months (mean over Greenland) it could fall well below the measurement.
At the South Pole (54.0 against an estimate of 17.8, wind within the limits) it should lead toward it. One station's year is weather too: from step 0 to step 1 Summit moved by 6 W m⁻² without any change to snow, and the two equal years differ there by 12 (35.6 and 23.9).
The station tool now reads the window of the run's climatology only (before, it took all hours of the station files, so year 7 as well); the gate's recorded values do not change.

### 6a. Result (2026-12-25): exit code 0, all of A met. Status stays "NOT PASSED (C1), option off"
The run ended by itself at day 2922 after 5.5 h. Whole sheet with the station reading: `docs/plans/earth-ladder-step4-sheet.md`. Nothing in this section 6 was changed after the result.

| sensible heat, W m⁻² | predicted | real | r | reading | skin, K: predicted / real |
|---|---|---|---|---|---|
| Greenland | +15.0 | **+6.5** (moves without the option by 2.1) | 0.43 ± 0.14 | the air makes up part of it | −3.0 / +0.4, within the range |
| Antarctica | +16.5 | **+3.6** (0.2) | 0.22 ± 0.01 | the air makes up most of it | −4.5 / **−2.1, finding** |
| open land north of 50° N | +5.1 | +1.4 (3.8) | 0.27 ± 0.75 | not to be told from the weather | −0.5 / −0.3, within the range |
| forest cells north of 50° N | +2.1 | −1.2 (1.9) | – | smaller than without the option | −0.1 / −0.1, within the range |
| all land | +2.7 | −0.4 (1.3) | – | smaller than without the option | −0.6 / −0.3, within the range |

- **The 10 m wind over the ice rises by 60 to 70 %:** Greenland 3.0 → 5.0, Antarctica 3.9 → 6.6 m s⁻¹ (two equal years: 0.2 and 0.01); the stress falls by about 30 %. The prediction held the wind; a faster wind brings back part of the exchange. That this is the main reason for the low r is likely, not shown: step 1 did not save `u` of the lowest level.
- **The skin comes loose from the air more often:** share of the snow with the lowest level more than 5 K warmer, Antarctica 0.31 → 0.47, Greenland 0.41 → 0.51. Skin minus 2 m: −1.0 → −2.0 K and −1.0 → −1.6 K, findings.
- **Signs:** land winter colder (−0.4 K, within the range), less longwave to space over Greenland (−0.9, two equal years differ by as much) and Antarctica (−3.1, marginal), stronger wind: met. **Snow stays longer: not met** (−4 days, within the range).
- **C2:** less loss at the ground, predicted +0.6 to +0.8 W m⁻² over the globe: real change of the sensible heat +0.1 upward (two equal years: 0.3). Not seen.
- **Surprises by the rule** (no prediction, beyond the range): rain −0.022 mm/day (range 0.016), evaporation −0.023 (0.014), temperature at 850 hPa over the sea −0.08 K (0.07), sea minus 2 m air +0.03 K; all marginal, none beyond two ranges. About one row in ten passes its range by chance. Net heat into the open sea +1.1 W m⁻² (range not known; two equal years: 0.5).
- **Stations, reading without verdict.** South Pole: heat 54.0 → 49.2 (estimate 17.8), toward; wind 4.7 → 7.3 (6.2; largest year 6.8), toward but now above; **skin minus 2 m −1.5 → −3.0 K (−1.4), AWAY.** Summit: wind 2.8 → 4.3 (6.4), toward, still "too low", so no verdict on the heat (29.5 → 23.0, measured 17.7); skin minus 2 m −1.2 → −1.9 (−4.1), toward. The move away at Summit that was feared did not come; it came at the Pole, in the skin.
- **Coastal cells:** stress of the whole cell round Antarctica 192 → 158 mN m⁻², sensible heat +5.0 W m⁻². On the water alone 167 (round Antarctica) and 61 mN m⁻² (north of 50° N), with no year to compare: whether the shared friction velocity matters for the water stays open.

**What the year does not say:** whether the option is right (C1 is missed, whatever the year shows); anything about open land and forest north of 50° N, where one year's weather is larger than the effect; the deep snow's balance; the measured heat at Summit; the water's stress.
