# Proposal: making both shortwave keys the default (owner decision on questions 43, 46 and 47, step 5)

Date: 2026-12-16. **Proposal only: no run was made for it, nothing is changed.** The keys are
`[radiation] sw_form = "star_bands"` (question 43) and `[radiation] cloud_nir_bands = "separate"`
(question 46); both stay off by default (ruling 4). The Earth numbers quoted are from the step-4 runs
of this session (`docs/progress.md`, entry of 2026-12-16 for questions 43, 46 and 47), with the
fixed sea-surface temperatures of P5 gate A at T21.

## 1. What changes on Earth if the keys are default

- **Cloud key.** Against RRTMG with the same cloud (column tests, `cloud_bands_tests.rs`), the
  Sun's cloud reflection error falls from 20.9 to 4.7 W m⁻² rms (two-term) and from 21.0 to 2.6
  (star_bands). The model now reflects about 25 W m⁻² *more* under thick low cloud (question 44's
  +23 W m⁻² on the gate). The P5 calibration was made with the old, too-dark cloud, so Earth's
  cloud knobs absorbed that error: the shortwave cloud effect and the albedo rise (measured
  numbers below).
- **Gas key (star_bands).** For the Sun, clear-sky reflection is worse (rms 7.4 against 4.5
  W m⁻² for two-term; mean +6.8), the surface flux much better (3.5 against 18.4). About
  4 W m⁻² of the reflection bias is the 5772 K blackbody against the Kurucz Sun (ruling 3's
  diagnosis); the fit round of ruling 3 did not remove it and the table was kept.

Measured, step 4 (T21 gate A, fixed SST, 2191.5 days, window = climatology, 1822 days; P5 bands from
`tools/scorecard.py --suite earth_energy / earth_amip`):

| Run | Albedo (0.27–0.33) | SW CRE (−30 to −60) | Net TOA (±8) | T_s K | Precip mm/d | Zonal precip corr | Land T2m RMSE K | min/model year* |
|---|---|---|---|---|---|---|---|---|
| keys off | 0.307 | −53.0 | +0.5 | 288.78 | 3.15 | 0.827 | 3.05 | 11.3 |
| star_bands only | 0.321 | −54.5 | −3.3 | 288.71 | 3.25 | 0.822 | 2.87 | 14.7 |
| cloud key only | 0.329 | **−60.5** | −5.7 | 288.52 | 3.40 | 0.816 | 2.61 | 27.6 |
| both keys | **0.344** | **−62.3** | **−9.9** | 288.43 | **3.55** | 0.807 | 2.59 | 34.4 |

Bold: outside the P5 band. New failures against keys off: SW CRE (cloud key, both), albedo and
net TOA (both), global precipitation 2.4–3.4 mm/d and the subtropical-minimum and named-region
rows of earth_amip (cloud key, both). Clear-sky albedo: 0.151 / 0.161 / 0.152 / 0.161, so the
cloud key's change is almost all cloud (SW CRE −7.5 W m⁻²), the gas key's is mostly clear sky.
*Cost at T21, 4 threads, with other runs sharing the machine: indicative only; the earth_amip
cost row (≤ 30 min per model year at T42 L26, 8 threads) is computed from these and fails for
both keys, so the T42 cost must be measured before a default change.

## 2. Knobs that would be recalibrated (Earth targets only), with their ranges

| Knob | Present | Range (docs/tuning.md) | Expected direction |
|---|---|---|---|
| In-cloud water β, cap (`water_ratio`, `water_max`) | 0.0233, 1.17e-4 | 0.005–0.05, 1e-4–1e-3 | down (brighter cloud per gram) |
| Critical RH surface / aloft | 0.824, 0.794 | 0.75–0.95 | up (less cover) |
| Convective cover b, cap | 0.162, 0.440 | 0.05–0.25, 0.3–0.8 | small |
| LTS stratus intercept | −0.3655 | (P5 fit) | down if low cloud too bright |
| `low_thickness` | 320 m | P4 range | possibly down |
| Effective radius liquid / ice | 10 / 30 µm | 4.2–16 / 13–130 µm (fit ranges) | larger r_e darkens cloud; only within the observed ranges |

No radiation constant is retuned: the gas table and the cloud optics stay as fitted against
RRTMG (CLAUDE.md, "refit only with that tool, never on a climate target").

Targets: the P5 targets as used in the P5 calibration (CERES global albedo and SW/LW cloud
effect, OLR, ERA5/NCEP T2m and zonal precipitation, cloud cover), all Earth.

## 3. What must be repeated

- **P4 criteria and P5 gate** (T42 L26, 1 + 5 years): about 6 h at 6 threads; the 400/800 ppm
  slab pair for P4 row 4 (≥ 30 years each), 5–7 h.
- **P6b coupled Earth** at T42 to equilibrium (years 40–50): the longest item, about 28 h at 8
  threads (5.5–6.5 h per 10 years in the P6b chain, `docs/progress/P6.md`; run in segments under 24 h); the 4 rows recorded as not met there (southern sea ice in particular,
  "too much absorbed sunlight south of 30° S") are the ones the cloud key may move.
- **P3 rows 1–2** (column fluxes against RRTMG) with the keys on: minutes.
- **Regress references**: every case with semi-gray radiation and clouds changes (testworld,
  gray aquaplanet use the gray scheme and do not); new references with signed deliberate-change
  patches.
- **P7 records** already run with the keys (Hab 1, Yang, step 4) need no rerun for the decision.

## 4. Recommended plan (about 3–4 days of machine time, 2 sessions)

1. Offline cloud screen as in P5 stage C (`tools/p5_offline.py`): 64 Latin-hypercube cloud sets
   on the step-4 T21 state with both keys, and on a T42 year-2 state (one T42 year, about 0.5 h at
   8 threads, plus the screen, about 1.5 h).
2. Three to five T42 candidates, 1 + 2 years each (about 1.5 h each at 8 threads, run 2 at a time).
3. Owner chooses; freeze; the gate (6 h), the slab pair (7 h), the P6b coupled rerun (about 28 h in segments),
   regress references.
Total about 50 h of runs, every run under 24 h.

## 5. Cheaper plan (about 1 day)

Keep the present cloud knobs and change only β (`water_ratio`) to restore the P5 global albedo with
both keys, one knob, one 1-D search on T21 gate A (3–4 runs of 68 min at 4 threads), then the T42
gate (6 h). P6b is not rerun (recorded as "not repeated"). Risk: β alone shifts low and high cloud
together, so the shape rows (cover and CRE by latitude) may lose what P5 gained.

## 6. What could get worse

- The P5 rows tuned with the old cloud bias: precipitation correlation (through the cloud–convection
  coupling), the T2m RMSE row (already marginal at T21), NH snow (already failing).
- The Sun's clear-sky reflection with star_bands (+6.8 W m⁻² mean bias) moves into the cloud knobs
  if the albedo target is met with clouds; recommended: report the clear-sky and cloud parts
  separately in the scorecard.
- Cost: the cloud key raises the shortwave solver bands from 3 to 7 (two-term) or from 10 to 22
  (star_bands); measured T21 cost per model year 11.3 (off), 27.6 (cloud key), 34.4 (both), under
  shared load. At T42 the P5 cost row (≤ 30 min per model year, 8 threads) may fail; a cheaper
  cloud split (fewer than 3 NIR bands per gas term) would be a new form and needs its own column
  tests.
