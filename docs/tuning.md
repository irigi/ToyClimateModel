# Tuning register

SPEC.md §9.2 P-4. Every tunable parameter is listed here with its default, allowed range,
source, and the date and reason of every change.

Rules (from P-4):

- Tune **only on Earth targets** (P4, P5, P6); values are then frozen.
- **Never tune on an exoplanet benchmark.** A failing exoplanet gate is fixed by physics or
  recorded as an open question.
- A knob may not be a function of latitude, longitude or planet name. (The gray scheme's
  τ₀(φ) violates this; it is a prototype prescription kept for idealized comparators; since
  P3 it is the option `latitude_dependence`, on only in Earth-like idealized cases, SPEC.md
  §9.1.1 item 4.)

Status columns: **fixed** = taken from a paper and not to be tuned; **knob** = tunable within
the range; **proto** = prototype parameter that Phase 2 replaces (listed so that world runs
until then are reproducible; do not tune).

## Earth retuning with both shortwave keys: the rule (fixed 2026-12-16, before any screen or candidate)

Owner decision on questions 53–55, ruling 4. Both keys on (`sw_form = "star_bands"`,
`cloud_nir_bands = "separate"`), the Sun as TSIS-1 HSRS (`[star] spectrum`), Earth AMIP (P5 gate A
otherwise unchanged), Earth targets only. No default changes in the session that tunes; the owner
approves. This rule continues the P5 sweep rule the owner accepted on 2026-12-01
(`docs/progress/P5.md`); what is new here is the clear-sky / cloud separation (5) and the
"cloud no worse" condition (H2).

**Accepted by the owner on 2026-12-16 (answer to checkpoint 1), H2 included, with five changes
written in below:** N1 (net TOA preference), the offline precipitation estimate, the reference
(path N), the year-to-year noise rule and one second round. **Reference:** "present default" and
"accepted gate" mean **path N** as frozen on 2026-12-11 (`out/q28/t42/path_n`, T42 1 + 5 years,
17 of 19 P5 rows), not the gate of 2026-12-05. All runs of the retuning are built from
`cases/bench/q28/t42_path_n.toml` (Courant abort on, the default 24 steps, as decided on
2026-12-05 and kept for path N).

### 1. Knobs and ranges (the ranges of this file, not widened)

| Knob | Present (P5 frozen) | Range | Screen distribution |
|---|---|---|---|
| `rh_crit_surface` | 0.8236 | 0.75–0.95 | uniform |
| `rh_crit_upper` | 0.7941 | 0.75–0.95 | uniform |
| `water_ratio` (β) | 0.0233 | 0.005–0.05 | uniform |
| `water_max` | 1.1655e-4 kg/kg | 1e-4–1e-3 | uniform in log |
| `conv_coef` | 0.1619 | 0.05–0.25 | uniform |
| `conv_max` | 0.4404 | 0.3–0.8 | uniform |
| `lts_intercept` | −0.3655 | −0.75 to −0.35 | uniform |

Fixed: `low_thickness` 320 m, `r_liquid` 10 µm, `r_ice` 30 µm, `rh_crit_exponent` 4, `lts_slope`,
every radiation constant (gas table, cloud optics, `k_lw_liquid`), and all non-cloud knobs
(convection, boundary layer, surface, snow; they were frozen in P5 and are not in the ruling's list).

### 2. Targets and their sources (the P4/P5 targets as used in P5; no new target)

| Target | Value used | Source (as in `tools/scorecard.py`, `tools/p5_score.py`) |
|---|---|---|
| TOA insolation, reflected SW, OLR, clear-sky reflected SW and OLR | global 340.33, 98.95, 240.37, 53.70, 266.14 W m⁻² (albedo 0.2907, clear-sky albedo 0.1578, SW CRE −45.25, LW CRE +25.77, net +1.02) | CERES EBAF Ed4.1, 2001–2020, on the T42 grid (`reference/derived/t42/*_ceres.npy`) |
| CRE and cloud cover in 7 latitude bands | per band | CERES EBAF Ed4.1 (`tools/cre_bands.py`) |
| Liquid water path, 5 regions | per region | ESA Cloud_cci (`reference/raw/cloud_cci`) |
| Winter low cloud, 40–60° oceans | 0.497 (N, DJF), 0.584 (S, JJA) | CALIPSO-GOCCP |
| Winter near-surface ocean RH, 40–60° | 0.802, 0.819 | ICOADS |
| Hadley cells at σ 0.7 | 6.24, 8.16 × 10¹⁰ kg s⁻¹ | NCEP/NCAR reanalysis |
| Precipitation (global, zonal, map, peaks, minima) | the P5 rows | GPCP |
| 2 m temperature, SLP, jets, monsoon, Köppen, regions, diurnal range, snow | the P5 rows | ERA5 / NCEP as in `earth_amip` |

### 3. Score and weights (unchanged from P5)

J = Σ Eᵢ², i = 1…8, **every weight 1**; each Eᵢ is already divided by its stated tolerance:
E1 CERES band CRE error (7 bands, SW and LW, area-weighted rms) / 5 W m⁻²; E2 |20°S–20°N net CRE −
CERES| / 10 W m⁻²; E3 band cover rms / 0.08; E4 rms of ln(LWP / Cloud_cci) over 5 regions / ln 2;
E5 winter low cover error / 0.10; E6 winter ocean RH error / 0.05; E7 Hadley relative error / 0.25;
E8 max(0, 0.85 − zonal P correlation) / 0.10. The all-sky albedo, OLR and net TOA are **not** in J;
they are hard filters (H1). J contains no clear-sky term (see 5).

### 4. Rows that must pass (hard filters; a candidate failing any is not eligible)

- **H1, the P5 energy rows and hard filters** (P4 criteria 1–2 and the P5 filters): albedo 0.27–0.33,
  OLR 228–250 W m⁻², net TOA within ±8 W m⁻², SW CRE −30 to −60, LW CRE +15 to +35; cloud cover
  ≥ 0.51 and the P4 criterion-3 shape test; energy closure ≤ 0.5 W m⁻²; water closure ≤ 1e-3;
  global P 2.4–3.4 mm/day; annual P map correlation against GPCP ≥ 0.694.
- **H2, cloud no worse (new; section 5):** the global SW cloud part of the error against CERES,
  |D_SW|, no larger than the present default's on the same window.
- **H3, a sound run**, judged from the run-health record (`run_health.json`, as `tools/scorecard.py`
  prints it): no NaN, no abort (the Courant abort is on), closures within their limits, no fixer
  or Courant failure.
- **N1, a preference, not an acceptance criterion:** net TOA within ±3 W m⁻² of CERES (+1.02), i.e.
  −1.98 to +4.02 W m⁻². H1 keeps ±8. Reason (owner): J does not see the net flux, and a coupled run
  would turn an imbalance into a temperature drift. Used in the candidate choice (6) and as a
  tie-break in the winner rule (7).

### 5. Clear-sky and cloud errors kept apart

`tools/energy_diag.py` splits each run's net-TOA error against CERES exactly, per cell, into
insolation, **clear-sky SW** C_SW = S_c (a_cs,CERES − a_cs,model), **SW cloud** D_SW (the SW CRE
difference in albedo form), **clear-sky LW** C_LW = −ΔOLR_cs and **LW cloud** D_LW = ΔCRE_LW (sign:
positive = the model keeps more energy than CERES). It is reported for every run, globally, for the
7 bands and for land and ocean.

1. **The knobs are scored on cloud parts only.** The cloud terms of J (E1, E2) compare the model's
   CRE with CERES CRE, cloud with cloud; all-sky numbers enter only as the P4 filters.
2. **The clear-sky parts are not a target.** They are set by the radiation constants (fixed) and the
   state (humidity, snow, ice). They are stated for the baseline before the screen; a candidate whose
   global clear-sky part moves by more than 1 W m⁻² from the baseline is named, with the cause
   (state, not cloud).
3. **H2 stops the clouds from hiding a clear-sky error.** The present default does it now: path N
   (T42, years 2–6) has C_SW = +1.73 (the clear sky reflects too little) and D_SW = −3.50 (the cloud
   reflects too much); in the tropics (20°S–20°N band mean) D_SW = −16.33 against C_SW = +0.72 and
   C_LW = +2.88 W m⁻². (The older gate of 2026-12-05 had +3.29, −7.07 and, in the tropics, −23.45
   against C_LW +10.64.) The gas key reflects more in the clear sky (T21, both keys: C_SW = −1.20),
   so a retuned cloud should need *less* SW cloud error, not more. H2 requires |D_SW| ≤ the
   default's on the same window, measured by the T42 1 + 2-year run of the present default queued
   beside the baseline. **H2 alone would let errors of opposite sign cancel between regions**, so
   the tropical (20°S–20°N) D_SW is reported for every set and candidate beside the global one.
4. **Compensation is reported for every run:** K_SW = min(|C_SW|, |D_SW|) when C_SW and D_SW have
   opposite signs (else 0), K_LW likewise; globally and per band. A winner whose K_SW or K_LW
   exceeds the default's is named. The LW is reported, not filtered: CERES EBAF clear-sky fluxes are
   from cloud-free scenes, the model's from the same column without cloud, so C_LW includes a
   sampling difference that no knob should fix (not corrected; the EBAF clear-sky documentation was
   not read in this session).

### 6. The offline screen and the choice of the T42 candidates (fixed now)

- **State:** the baseline (T42, both keys, TSIS-1, present knobs), year 2, 37 snapshots (every
  second 5-day snapshot), every 8th longitude, all latitudes, as in P5 step 2b
  (`tools/archive/p5_dense.py`).
- **Check first:** the screen's own set must reproduce the baseline's online climatology: albedo
  within 0.005, global SW and LW CRE within 2 W m⁻². The offline radiation is `toyclim radiation`
  with the case's keys and spectrum; if the check fails, one fix round, then stop and report.
- **Sets:** the present set, the P5 named sets (a1, d4, d7), then 1024 Latin-hypercube sets, seed
  20261217, in the knobs and ranges of section 1.
- **Precipitation offline.** The present default has 3.36 mm/day at T42 (path N) against the H1
  limit 3.4, and at T21 both keys raised it from 3.15 to 3.55; the cloud screen keeps the state's
  precipitation and cannot see this. So: (a) the baseline's global precipitation and its atmospheric
  energy budget (net radiative cooling of the atmosphere, surface sensible heat, latent heat = L·P)
  are reported against the default's; (b) for every set the change in the atmosphere's net
  radiative cooling against the baseline's own set, ΔQ_rad (TOA net minus surface net, offline, W
  m⁻²), gives **P_est = P_baseline + ΔQ_rad / 29 W m⁻² per mm/day**, sensible heat held fixed.
  **This is an approximation** (L_v ρ_w × 1 mm/day = 28.9 W m⁻²; the atmosphere's energy balance
  with no change in sensible heat or transport into storage); (c) P_est is the offline value of the
  H1 precipitation row. **If no set has P_est ≤ 3.4 mm/day, stop before the candidate runs** and
  report the cause; the limit stays.
- **Offline eligible:** H1 (offline values; P from P_est; the map correlation from the online
  state), H2 (offline D_SW against the default's), and the shape test.
- **Candidates (3 to 5) are picked from the eligible sets that meet N1**, in this order: the three
  lowest offline J, skipping any set within 0.05 of an already chosen one (each knob scaled to its
  range, largest difference); then the set nearest the present knobs (same scaling), if not already
  chosen; then the set with the smallest |D_SW|, if not already chosen. **If fewer than three
  eligible sets meet N1**, their number is stated and the list is filled up with the eligible sets
  whose offline net TOA is closest to +1.02.
- **Fewer than 3 eligible:** all of them are run and reported. **None eligible:** stop and report
  (the owner's stop line: no candidate passes the P5 energy rows within the ranges).
- **Online:** T42 L26, 1 + 2 years each (score window years 2–3), two at a time at 6 threads, beside
  the baseline and the present default on the same window.

### 7. The rule that chooses the winner (at checkpoint 2, for the owner)

1. Eligible: H1, H2 and H3 met online.
2. Among eligible candidates: the most P5 rows passed of 19; **among those with the same count, one
   that meets N1 comes before one that does not**; then the lowest J. The cost row is recorded
   **NOT MET** for every keyed run (ruling 3) and counted as written.
3. **Noise:** J and the row count are also given for years 2 and 3 separately. If two candidates
   pass the same number of rows (and are equal on N1) and their J differs by less than the spread
   between their own two years (the larger of the two candidates' |J(year 2) − J(year 3)|), the one
   nearer the present knobs wins (scaling of section 6).
4. Every P5 row that passes in the present default (same window) and fails in the winner is named,
   with its values; so is every E term that is worse. **The cost row is left out when rows lost are
   counted.**
5. The winner is a proposal; the owner chooses. The T42 gate (1 + 5 years) and the 400/800 ppm slab
   pair follow only after the owner's answer.

### 8. What counts as failure

- **No candidate eligible online** (H1, H2 or H3 fails for all): **one second screen** is allowed, on
  the state of the candidate that came closest, with the same rule and ranges and **at most three more
  runs**; after that, stop and report. The ranges are not widened.
- **No set with P_est ≤ 3.4 mm/day offline:** stop before the candidate runs and report the cause.
- The offline screen cannot reproduce the baseline (section 6 check) after one fix round: stop.
- A candidate that is unstable fails H3; it is reported, not rerun with other numerics.
- A switched-off key or input not bitwise identical: stop (owner's stop line).
- At the later gate (not this checkpoint): any P4 criterion 1, 2, 3 or 5 failing at T42 1 + 5 years,
  or a P5 row lost against path N (the cost row left out), is reported as failure of the candidate;
  the default is not changed in that session in any case.

## star_bands refit, question 56: the pass rule (fixed 2026-12-17, before the fit)

Owner decision on question 56, rulings 1–4: **one** refit of the `star_bands` table against RRTMG_SW,
radiation only (no climate number enters the fit). Options (b) and (c) of the question are rejected.
This section was committed before the fit was run (`tools/fit_sw_star_bands.py q56`).

**Columns.** (1) The present 108 moist adiabats (T_s 250–330 K, RH 0.75 / 1, μ 0.25 / 0.5 / 0.87,
albedo 0.06 / 0.25; RRTMG cache `out/q39b/hot/per_band.npy`). (2) Fit group: 150 real clear-sky
columns of `out/q53/t42_default`, model year 2: a random 5-day snapshot (all seasons), latitude row
(all latitudes) and longitude, the snapshot's declination with a random hour angle, μ ≥ 0.1, seed
20261217. (3) Held-out group: 150 columns sampled the same way from year 3, seed 20261218. Those
columns are never used to choose a term or a weight. Real columns use the model's T, q and p_s on L26,
400 ppm CO₂ and no ozone (as the adiabats), and one surface albedo for both bands (RRTMG takes one):
ocean 0.06, sea ice 0.5, land 0.2 rising to 0.6 with snow cover S/(S + 8.8 kg m⁻²), mixed by the
cell's fractions. Model and RRTMG see the same albedo. Adiabats and fit group have **equal total
weight** in each band's NNLS: each real column's residuals carry √(108/150).

**Candidates** (ruling 2). Visible terms: Rayleigh {0.01, 0.03, 0.06, 0.1, 0.2, 0.3, 0.6, 1, 2, 4}
× k_wv {0, 3e-5, 1e-4, 3e-4, 1e-3} × dry {0, 0.01, 0.05, 0.4}. Near-IR terms: Rayleigh {0, 0.02}
× k_wv {the 12 previous values, plus 10 and 30} × dry {0, 0.02, 0.05, 0.1, 0.2, 0.406, 1, 3, 10, 40}.
Method as before: NNLS per RRTMG band with Σw = 1. Backward elimination drops, at each step, the term
whose removal gives the smallest largest (value / limit) over the rule's rows below, with the Sun's
rows taken on the adiabats and the **fit** group. Terms no band uses are dropped as they appear.

**References.** The Sun is TSIS-1 (`cases/data/spectra/sun_tsis1_hsrs.txt`): RRTMG's per-band
responses weighted by the file's band shares, and the model given the same file as `[star] spectrum`.
Red stars are blackbodies at 3400, 3000 and 2600 K in both.

**Pass rule** (owner, ruling 4; every line must hold):
- Sun as TSIS-1, separately on the 108 adiabats and on the 150 **held-out** real columns: rms ≤ 2.5
  W m⁻² and |mean| ≤ 1.5 W m⁻² for the reflected flux at the top, the downward flux at the surface and
  the flux absorbed above 500 hPa;
- 3400, 3000 and 2600 K: no rms (reflected, surface, aloft) worse than the present 10-term table's,
  on the adiabats of 250–300 K and of 310–330 K separately (the present table measured by the same
  code, same columns);
- at most 14 terms; of the tables on the elimination path that pass, the one with the fewest terms.

**If the rule is missed** on any line: no second refit, no relaxed rule. The present table stays and
the session stops and reports. The Earth retuning rule above is unchanged (ruling 5), including rain
≤ 3.4 mm/day. The MACv2 aerosol is not adopted; it is only measured offline (ruling 6).

### Question 56, second decision: one corrected fit (fixed 2026-12-17, before the fit)

Owner, question 56, second decision. The first fit missed the rule (change log, 2026-12-17). Its cause was a fault in the
method: the least squares weighted errors per unit of incident flux while the rule is in W m⁻², and backward elimination can
drop a term but never replace one (PR #59, `docs/plans/star-bands-refit-2.md`, checked).
1. The ban on a second refit is lifted for **one** corrected fit. There is no third.
2. The pass rule above stays exactly as it is: the Sun's limits (rms ≤ 2.5, |mean| ≤ 1.5 W m⁻²), the red-star rows, at most 14
   terms, and the fewest terms that pass.
3. Method changes, only these:
   a. every residual in each band's NNLS is also multiplied by the column's incident flux S·μ₀ [W m⁻² / 1000], on top of the
      group weight √(108/150);
   b. elimination drops, at each step, the term whose removal gives the smallest **smooth measure**
      M = (Σ rᵢ⁸)^(1/8). The rᵢ are all value / limit ratios of the rule's rows, taken on the fit columns only (the 108
      adiabats and the 150 fit columns of year 2): the Sun's rms and |mean| for both groups, and every red-star row;
   c. after elimination, for each size n ≤ 14 on the path: single terms are replaced, in turn, by the candidate (any of the
      480, as long as every band keeps a term of its kind) that lowers M the most. Passes repeat until no replacement lowers M,
      with no time limit and on the fit columns only. The resulting table of n terms is the one judged by the rule.
4. **New held-out columns.** The old held-out group (year 3, seed 20261218) has been looked at and is dropped. 300 new columns
   are drawn the same way: 150 from year 2 (seed 5602) and 150 from year 3 (seed 5603). These are not 777 or 778, nor the
   earlier seeds, and no new column shares a (snapshot, row, longitude) cell with the fit group. The Sun rows must pass on
   year 2 and on year 3 **separately**, as well as on the adiabats.
The choice is the fewest n whose swapped table passes every line. If none of n ≤ 14 passes: stop; no third fit.

## Change log

| Date | Parameter | Old → new | Reason, evidence |
|---|---|---|---|
| 2026-11-15 | — | — | Register created in P0 from the prototype code (commit 0f7d33a). No values changed. |
| 2026-11-16 | P1 surface exchange and boundary layer | new | Defaults from Louis (1979), Frierson et al. (2006) and SPEC.md §9.4.2–9.4.3; not tuned (tuning is P4–P6). World cases: TJ16 exchange and Rayleigh drag removed. |
| 2026-11-16 | `tau_sw` in the APE benchmark cases | 0.22 → 0 | Not tuning: the benchmark configuration follows Frierson et al. (2006, no SW absorption). With 0.22 along the slant path the gray scheme heats the polar upper troposphere by several K/day at low sun (P1 SCM diagnosis). World cases keep 0.22 until P3 replaces the radiation. |
| 2026-11-16 | `[dynamics] tracer_transport` in the moist world and APE cases | spectral → semi_lagrangian | Not tuning: SPEC.md §9.8 remedy after the tracer-fixer trigger fired (2.3%/day of the vapour mass at T42). |
| 2026-11-16 | Surface (P2) | prototype land 2e5 J m⁻² K⁻¹ / albedo 0.3 and the 0.6 ice switch → soil, snow, sea ice, band albedos | Not tuning: SPEC.md §9.4.5–9.4.6 schemes at their published or SPEC starting values. |
| 2026-11-16 | `[radiation] reflectance` in the world cases | (new) 0 → 0.23 | Not fitted: observed fraction of the incoming shortwave reflected by clouds and atmosphere, 79/341.3 W m⁻² (Trenberth, Fasullo & Kiehl 2009, Fig. 1); a stand-in for the P4 clouds once the P2 surface albedos replaced the prototype's 0.3. Default 0 (APE, idealized cases unchanged). |
| 2026-11-17 | `[surface.ocean] model = "prescribed"` (Earth AMIP case) | (new) | Not tuning: AMIP-style boundary condition for P2 item 7 and P5; observed monthly SST and ice concentration (OISST v2, 1991–2020) with floe thickness 2 m / 1 m from the CICE prescribed-ice mode. |
| 2026-11-17 | Semi-gray radiation (P3), all knobs | (new) | Fitted, not tuned on climate: `tools/calibrate_radiation.py` fits the semi-gray knobs to RRTMG clear-sky fluxes (climlab 0.9.2) for 630 longwave and 2 × 144 shortwave columns (docs/radiation/calibration.md). Starting values Geen et al. (2016) via the Isca documentation. Earth configuration adds the fitted ozone column. |
| 2026-11-17 | Gray `latitude_dependence` | (new) implicit on → off by default | SPEC.md §9.6 P3 / defect 4: the Earth-shaped τ₀(φ) is now an option; every Earth-like gray case sets it on (results unchanged, regress), the tidally locked cases leave it off (results change on purpose). |
| 2026-11-18 | `[radiation] reflectance` with `scheme = "semigray"` (exploratory Earth AMIP T21 run `out/p3/earth_amip_t21_semigray_r165.toml` only; no case file changed) | 0.23 → 0.165 | Earth target: global planetary albedo. With 0.23 the semigray run had albedo 0.354 (clear-sky gas scattering and absorption add to the stand-in), against 0.30 observed (Trenberth, Fasullo & Kiehl 2009). 0.165 solves r + (1 − r)·0.161 = 0.30; measured 0.298. Exploratory, to separate the radiation change from the albedo error; the cloud stand-in goes away in P4. |
| 2026-11-18 | `[surface.ocean] albedo` in `cases/bench/p3_aquaplanet/aquaplanet_t21.toml` | (new) 0.38 → 0.25 | Case setting for the SPEC.md P3 acceptance 4 cloud stand-in, not fitted to an output of the test: with clear-sky radiation the stand-in must carry the net cloud effect (shortwave and longwave), so the value puts the 285 K warm start in TOA balance. 60-day runs: 0.22 / 0.26 / 0.30 → planetary albedo 0.225 / 0.252 / 0.279, net TOA +5.3 / −2.3 / −11.0 W m⁻². 0.38 (from one offline global-mean column) froze the planet over: 236 K after 10 years. |
| 2026-11-18 | Diagnostic clouds (P4), all knobs | (new) | Not tuned yet: SPEC.md §9.4.7 starting values (table "Clouds" below); optics constants from Slingo (1989) and Ebert & Curry (1992) via the NCAR CAM source. |
| 2026-11-21 | Freeze-dry low-cloud reduction (new physics, `freeze_dry_q`, `freeze_dry_min`, `freeze_dry_sigma`) | (new) off → on, 3e-3 kg/kg, 0.15, σ 0.75 | Not a fitted value: the form and constants of Vavrus & Waliser (2008) as in NCAR CAM `cloud_fraction.F90` (cam_cesm2_2_rel); the paper could not be fetched (HTTP 403); σ 0.75 for CAM's `premib` is unverified (σ 0.70 gave identical results at L26). Reason: P4 completion plan step 4, the RH_c knobs alone could not remove the polar cloud excess (below). T21 Earth AMIP 1 + 1 years: polar cover 0.86 → 0.81 with the old RH_c. |
| 2026-11-21 | Clouds `rh_crit_surface`, `rh_crit_upper`, `water_ratio` (code defaults) | 0.90, 0.80, 0.02 → 0.95, 0.90, 0.03 | Earth targets only (Earth AMIP T21, 1 + 1 years, climatology year 2; observed planetary albedo 0.291, SW / LW CRE −45.2 / +25.8 W m⁻², cloud area 0.67 (CERES EBAF Ed4.1 TOA, 2001–2020 climatology, Loeb et al. 2018, fetched 2026-11-22 via the Zenodo extract doi:10.5281/zenodo.10426438 by `tools/fetch_reference.py`, global means on the T42 grid; these replace the values first quoted here from memory, −47 / +26, which were close; the P4 ranges are −30 to −60 / +15 to +35), the zonal shape of SPEC.md P4 criterion 3). Explored within the ranges: defaults, s 0.95, s 0.95 + u 0.85, n 1, n 8 (no freeze-dry) all left the North Pole at 0.83–0.89 and no northern storm-track maximum; with freeze-dry: s 0.95 + u 0.85 / 0.90 / 0.95, s 0.90 + u 0.90, s 0.95 + u 0.90 + β 0.03. Chosen: s 0.95, u 0.90, β 0.03: albedo 0.301, OLR 237.5, net +0.2, SW CRE −52.4, LW CRE +23.6, cover 0.534; northern storm-track maximum at 64° (local), southern maximum at the 69° band edge (shape row still fails at T21). β restores the albedo lost to the higher RH_c. Not chosen with any reference to the 2×CO₂ warming. Runs: `out/p4/rhc/`, cases `cases/bench/p4_earth/rhc/`. |
| 2026-11-21 | SBM shallow convection (new physics, `[convection] shallow`) | (none: columns with CAPE > 0 and P_q ≤ 0 left alone) → "shallower" | Not a fitted value: closes the SPEC.md §9.4.4 gap ("the paper's shallow-convection treatment"). Frierson (2007, J. Atmos. Sci. 64, 1959–1976, §2c, eqs. 7–9; read from the author's copy, atmos.uw.edu/~dargan/papers/f07a.pdf): the paper's control. Reason: P4 open question 13; in the slab tropics 66 % (400 ppm) / 81 % (800 ppm) of column-steps had CAPE > 0 but were skipped, active convection 31 % → 16 %, CAPE 1012 → 2444 J/kg. Default for `[convection] scheme = "sbm"`; `shallow = "none"` restores the P1 behaviour; the idealized forcing bundles keep "none". Invalidates the P4 cloud tuning (to be redone). |
| 2026-11-22 | SBM shallow convection `[convection] shallow` (code default) | "shallower" → "none"; new option "qref" | Owner decision on P4 question 13: off by default, code and key kept, SPEC.md §9.4.4 gap stays open. Evidence: APE T21 year 2, fixed SST, gray, no clouds: Hadley 15.6 / 4.7 / 5.5 × 10¹⁰ kg s⁻¹ and equatorial precipitation 9.6 / 6.3 / 6.7 mm/d for none / shallower / qref (Frierson 2007 Table 1, T42 gray slab, reports only −26 % Hadley for none → shallower; our rebuild of that slab setup reproduces it, −27 %, so the collapse comes with prescribed SST). "qref" (eqs. 10–15, the reference-humidity adjustment) added as an option and tested; it does not keep the circulation either. `scripts/regress` with "none" reproduces the pre-shallow log (commit 662f27f) line for line apart from timings; `diagnostics.csv` gains three columns only. The P4 cloud tuning of 2026-11-21 (made with shallow off) stands. Not chosen with any reference to the 2×CO₂ warming. |
| 2026-11-22 | Convective cloud geometry `[clouds] convective` (new option, knobs `core_share`, `deep_sigma`, `shallow_sigma`, `anvil_water`, `conv_water_path`) | (new) "column" default, "anvil" option | Not tuned yet: P4 question 13 option (b) after the diagnosis held (tropical net CRE −43.1 against CERES −14.4 W m⁻²; the convective part carries 85 % of the tropical 2×CO₂ net CRE change; convective in-cloud water path median 1.26 kg m⁻², visible τ ≈ 100–200). Form and constants from Slingo (1987, QJRMS 113, 899–927, §3c, Table 1, Table 3; PDF supplied by the owner). "column" stays the default: byte-identical (10-day `ape_control_t21`, P4 `aquaplanet_t21`). |
| 2026-11-22 | Exploratory, T21 Earth AMIP 1 + 1 years, `convective = "anvil"` batch 1 (no default changed) | — | Earth targets only (CERES EBAF Ed4.1 bands, P4 criteria 1–3); runs `out/p4/anvil/`, cases `cases/bench/p4_earth/anvil/`. Year 2, albedo / cover / global SW, LW CRE / 20°S–20°N net CRE (CERES −14.6): column (frozen) 0.301 / 0.534 / −52.4, +23.6 / −51.6; anvil defaults 0.296 / 0.526 / −50.5, +24.6 / −45.2; + RH_c aloft 0.85: 0.309 / 0.554 / −55.1, +26.1 / −50.2; + 0.80: 0.318 / 0.573 / −58.3, +27.7 / −53.3; `conv_water_path` 0.3: 0.292 / 0.537 / −49.2, +24.7 / −42.0. All pass P4 rows 1–2 and the cover range; the shape row fails in every one (as in "column"). The anvil geometry removes 6–10 of the ≈ 37 W m⁻² tropical net CRE excess; widening RH_c aloft adds tropical reflection. Not chosen with any reference to the 2×CO₂ warming. |
| 2026-11-22 | Exploratory, T21 Earth AMIP 1 + 1 years, `convective = "anvil"` batch 2 (no default changed) | — | All on `conv_water_path` 0.3. Year 2, albedo / cover / global SW, LW CRE / 20°S–20°N SW, LW, net CRE (CERES −43.9, +29.3, −14.6): `anvil_water` 3e-5 (b_wm3) 0.291 / 0.538 / −48.9, +24.5 / −68.3, +27.1, −41.2; same + RH_c aloft 0.85 (b_wm3u85) 0.299 / 0.558 / −51.7, +26.0 / −72.3, +28.0, −44.3; β 0.02 + RH_c aloft 0.85 (b_b02u85) 0.295 / 0.558 / −50.3, +23.1 / −72.4, +25.5, −46.9; `water_max` 2e-4 + RH_c aloft 0.80 (b_wm2u80) 0.303 / 0.577 / −52.9, +27.8 / −70.4, +29.4, −41.0. Figure `docs/figures/P4/cre_zonal_t21_anvil_batch2.png`. The tropical SW CRE stays at −68 to −72 whatever the water knobs: the tropical cloud is optically saturated, so its reflection follows its fraction, not its water. Shape row fails in all. |
| 2026-11-22 | Exploratory, T21 Earth AMIP 1 + 1 years, `convective = "anvil"` batch 3, β = 0.01 (Slingo 1987 Table 3 control value; no default changed) | — | All on `conv_water_path` 0.3. Same columns: β 0.01 (c_b01) 0.269 / 0.540 / −41.4, +17.8 / −62.4, +21.3, −41.2 (albedo row fails); + RH_c aloft 0.85 (c_b01u85) 0.274 / 0.555 / −43.1, +18.7 / −64.0, +21.9, −42.2; + 0.80 (c_b01u80) 0.284 / 0.581 / −46.4, +20.1 / −68.5, +23.3, −45.2; + RH_c surface 0.90 (c_b01u80s90) 0.288 / 0.589 / −48.1, +20.1 / −71.2, +23.4, −47.8. Figure `docs/figures/P4/cre_zonal_t21_anvil_batch3.png`. β 0.01 dims the extratropics (40–65°S SW CRE −36 to −43 against CERES −66; global LW CRE ≈ +18–20 against +25.8) without fixing the tropics, so it is not taken. Shape row fails in all. |
| 2026-11-22 | Choice for the step 4 slab pair (exploratory; defaults unchanged) | b_wm2u80: `convective` "anvil", `conv_water_path` 0.3, `water_max` 2e-4, `rh_crit_upper` 0.80 | Chosen on Earth targets only, before any slab run: tropical net CRE −41.0 (tied best with b_wm3 −41.2 and c_b01 −41.2, but those have cover 0.538 / 0.540 < 0.55), cover 0.577, global LW CRE +27.8 (closest to CERES +25.8), 40–65°S SW CRE −57.4 (closest to CERES −65.6), P4 rows 1–2 pass, shape row fails. The tropical net CRE excess is still ≈ 26 W m⁻²; no variant tried removes it. Not a default: the T42 re-tune is the owner's call. |
| 2026-11-23 | Low cloud after Slingo (1987) (new physics, `[clouds] low_cloud`, knobs `low_sigma`, `low_rh`, `low_rh_crit`, `low_omega`, `inv_pressure`, `inv_slope`, `inv_offset`) | (new) "rh" default, "slingo" option | Not tuned yet: owner decision on P4 question 13, option (iv). Reason: Earth target, not the warming — at T42 the boundary-layer stratiform cloud (σ ≥ 0.7) has a 20°S–20°N net CRE of −27.7 W m⁻², the whole excess against CERES EBAF Ed4.1 (−42.3 against −14.4); Slingo: the ω dependence "in the subtropics … suppresses the excessive cloudiness which would otherwise occur". Form and constants from Slingo (1987) §2c, eqs. (5)–(9). The column physics gains ω (σ-coordinate continuity, as in the dynamics). "rh" stays the default: byte-identical (10-day `aquaplanet_t21`, `ape_control_t21`). |
| 2026-11-23 | Low cloud "slingo_lts" (new option, knobs `lts_slope`, `lts_intercept`; `low_sigma`, `low_rh`, `low_rh_crit`, `low_omega`, `inv_pressure` shared with "slingo") | (new) published defaults 0.057, −0.5573 | Not tuned yet. Owner decision (vi)/(A): L26 does not resolve the inversion of Slingo eq. (8) (check of 2026-11-23); the bulk stability is resolved. Offline on the T42 Earth output (`tools/lts_check.py`): law alone 0.50–0.68 in the four main decks at peak season, 0.14–0.16 in the trades, 0.07 in the warm pool; estimated global cover 0.494 → 0.534. "rh" stays the default: byte-identical (10-day `aquaplanet_t21`, `ape_control_t21`, `earth_amip_t21`). |
| 2026-11-24 | Exploratory, T21 Earth AMIP 1 + 1 years, `low_cloud = "slingo_lts"` (owner step 4; no default changed) | — | Earth targets only; year 2; albedo / OLR / net TOA / global SW, LW CRE / cover / 20°S–20°N net CRE (CERES −14.6), cases `cases/bench/p4_lts/t21/`, runs `out/p4/lts/t21/`: (a) frozen 0.301 / 237.5 / +0.21 / −52.4, +23.6 / 0.534 / −51.6; (b) gate only (`low_rh` "sundqvist", `lts_slope` 0) 0.262 / 238.9 / +12.06 / −39.1, +22.2 / 0.457 / −29.0; (c) gate + law 0.305 / 237.5 / −0.81 / −53.6, +23.7 / 0.500 / −47.5; (d) as (c) with `rh_crit_surface` 0.90 / 0.85 / 0.80: −48.5 / −47.1 / −49.9 tropical, cover 0.497 / 0.497 / 0.500; as (c) with `water_max` 3e-4: 0.301 / 236.8 / +1.14 / −52.3, +24.2 / 0.501 / −45.2; `water_max` 2e-4: 0.292 / 237.2 / +3.70 / −49.3, +23.7 / 0.499 / −39.8; `lts_intercept` −0.65: 0.289 / 237.8 / +4.19 / −48.3, +23.3 / 0.485 / −39.9; `water_max` 2e-4 + `rh_crit_upper` 0.85: 0.303 / 235.2 / +1.85 / −53.2, +25.9 / 0.529 / −42.2. No variant reaches the tropical net CRE within 15 W m⁻² of CERES with criteria 1–2 and cover ≥ 0.5 (only (b), −29.0, which fails albedo, net TOA and cover): owner stop condition, nothing adopted. Shape row fails at T21 in all (as with the frozen knobs). Not chosen with any reference to the 2×CO₂ warming. |
| 2026-11-24 | Range of `water_max` (no default changed) | 2e-4–1e-3 → 1e-4–1e-3 kg/kg | Owner rule after step 4 (2026-11-24): water path above about 1.5× observed → extend the `water_max` range downward with the observed water path as the stated target. Step 4b diagnostic on variant (c), year 3 (`tools/water_path.py`, runs `out/p4/lts/t21b/`): grid-mean condensed water path 10°S–10°N 222.7 g m⁻² (liquid 213.5, ice 12.1 from the snapshots) against ESA Cloud_cci AVHRR-PM v3 2003–2012 89.5 (liquid 21.1, ice 68.4; obs4MIPs files fetched 2026-11-24 from CEDA, DOI 10.5285/919157930d7447caac6d42e84e377289; daytime passive retrieval, liquid bias −3.2 g m⁻², ice in-cloud bias −365 g m⁻² against A-Train): 2.5× in total, 10× in liquid; 20°S–20°N 2.4×; subtropics 15–35° 1.2–1.7×; 45–65°S 0.6× (93–94 g m⁻² in every `water_max` variant of step 4: the cap binds only in warm cloud). Step 4 gave 223 / 183 / 140 g m⁻² at 5e-4 / 3e-4 / 2e-4, so the target 89.5 needs about 1e-4. Target: the 10°S–10°N Cloud_cci total. Not chosen with any reference to the 2×CO₂ warming. |
| 2026-11-24 | Exploratory, T21 Earth AMIP 1 + 1 years, step 4b round (owner decision after step 4; no default changed) | — | Earth targets only; all variants are (c) (`low_cloud = "slingo_lts"`, `low_rh = "sundqvist"`, published LTS constants) plus the keys named; year 2; albedo / OLR / net TOA / global SW, LW CRE / cover / 20°S–20°N net CRE (CERES −14.6) / band error (area-weighted RMS of the SW and LW CRE differences over the seven `tools/cre_bands.py` bands, defined before the results; (c) 12.86); cases `cases/bench/p4_lts/t21r/`, runs `out/p4/lts/t21r/`, figure `docs/figures/P4/lts_t21_round.png`: r1 `water_max` 1.5e-4 + `rh_crit_upper` 0.85: 0.296 / 235.3 / +4.21 / −50.5, +25.8 / 0.527 / −37.9 / 9.74; r2 1e-4 + 0.85: 0.281 / 235.7 / **+8.99** (fails ±8) / −45.5, +25.5 / 0.523 / −30.9 / 8.34; r3 1.5e-4 + 0.80: 0.300 / 233.9 / +4.31 / −52.0, +27.2 / 0.543 / −38.4 / 10.65; r4 1e-4 + 0.80: 0.291 / 233.9 / +7.28 / −49.0, +27.5 / 0.548 / −33.2 / 8.92; r5 1e-4 + 0.80 + `rh_crit_surface` 0.90: 0.294 / 233.9 / +6.50 / −49.9, +27.7 / 0.553 / −32.2 / 7.78; **r6 1e-4 + `rh_crit_upper` 0.75: 0.298 / 232.3 / +6.62 / −51.4, +29.2 / 0.567 / −34.1 / 9.99**; r7 as r4 + `low_sigma` 0.85 (weaker gate): bitwise identical to r4 (no L26 level between σ 0.80 and 0.85: levels 0.787, 0.867); r8 1.5e-4 + 0.75 + `rh_crit_surface` 0.90: 0.313 / 232.4 / +1.40 / −56.4, +29.1 / 0.569 / −42.6 / 13.15. `low_omega` is Slingo's published 0.1 Pa s⁻¹ and was not moved. Criteria 1–2 hold in all but r2; the shape row fails at T21 in all. Cover ≥ 0.56 only in r6 and r8; **r6 has the smaller band error and goes on to steps 5–8** (owner rule). Remaining: 20°S–20°N net CRE −34.1 against −14.6 (equatorial SW CRE about −75 against −52), 65–40°S cover 0.61 against 0.87. Not chosen with any reference to the 2×CO₂ warming. |
| 2026-11-24 | r6 frozen in the step 6–7 case files (`cases/bench/p4_lts/step6/`, `gate/`; no default changed) | — | No change after the T21 round; T42 Earth AMIP 1 + 5 years: albedo 0.296, OLR 237.1, net TOA +2.61, SW / LW CRE −50.2 / +25.8, cover 0.567, closure 0.30, band error 8.72, shape row fails (no northern storm-track maximum); T21 slab 400 ppm 297.1 K (ice-free), outside 283–293 K. Owner stop conditions met at step 7; nothing adopted. 2×CO₂ +3.53 K recorded only, not used for any choice. |
| 2026-11-25 | Screen after step 7 (owner option 4), case files only (`cases/bench/p4_lts/screen/`; no default changed) | — | Earth targets for the T42 half (P4 criteria 1–3, CERES band error); the slab half is the owner's screen, not a tuning target. T42 1 + 1 years: r1 (`water_max` 1.5e-4, `rh_crit_upper` 0.85) 0.294 / 239.7 / +0.42, −49.8 / +22.8, cover 0.527, shape fails, band error 9.30; r3 (1.5e-4, 0.80) 0.302 / 238.4 / −0.97, −52.4 / +24.4, 0.548, shape met, 10.19; r5 (1e-4, 0.80, `rh_crit_surface` 0.90) 0.288 / 238.9 / +3.35, −47.8 / +24.1, 0.544, shape fails, 7.98. 400 ppm slab years 46–60: 296.0 / 295.6 / 297.4 K, all ice-free. None passes; nothing adopted. Not chosen with any reference to the 2×CO₂ warming. |
| 2026-11-26 | Freeze-dry (`freeze_dry_sigma` σ 0.75 → `freeze_dry_pressure` 75 000 Pa; scope) | applied to the layer's cloud after the stratus / inversion cloud was combined, at σ ≥ 0.75 → applied to the RH cloud only, before the combination, at p ≥ 750 hPa | **Correction to the source, not tuning** (owner decision after step A, step 4: "if step 2 shows our freeze-dry departs from its source, correct it"). CAM `cloud_fraction.F90` (`cldfrc`, cam_cesm2_2_rel) multiplies `rhcloud` in its low-cloud block (`pmid ≥ premib`; `premib` 750 hPa for CAM4 physics, `namelist_defaults_cam.xml`) and only then takes max(`rhcloud`, `cldst`); threshold 3 g/kg, floor 0.15, every surface type, the lowest level included — those three already matched. Effect: with `low_cloud = "rh"` (P4 frozen default) only levels with p < 750 hPa at σ ≥ 0.75 (high ground) change; with "slingo"/"slingo_lts" the inversion cloud / stability stratus is no longer reduced. SCM tests `freeze_dry_rh_cloud_only_and_by_pressure`, updated `lts_stratus_cap_gate_and_combination`. Exploratory case `rhc/fd_s70` migrated to `freeze_dry_pressure = 70000`. Not chosen with any reference to the 2×CO₂ warming. |
| 2026-11-26 | Diagnostic runs, T21 Earth AMIP 1 + 1 years from r3 (owner step 3; `cases/bench/p4_q13diag/`, runs `out/p4/q13diag/`; no default changed) | — | Diagnostics only. Year 2, albedo / OLR / net TOA / SW, LW CRE / cover / 20°S–20°N net CRE / 32–57°N cover − CERES: a r3 0.300 / 233.9 / +4.31 / −52.0, +27.2 / 0.543 / −38.4 / −0.170; b freeze-dry off 0.307 / 233.9 / +2.14 / −54.3, +27.8 / 0.555 / −40.0 / −0.166; c `low_gate = false` (new diagnostic switch) 0.331 / 232.5 / −4.96 / −62.8, +28.8 / 0.604 / −54.1 / −0.147; d both off 0.333 / 232.5 / −5.53 / −63.4, +28.9 / 0.611 / −54.8 / −0.136; e d + `rh_crit_surface` 0.85 0.342 / 232.1 / −8.30 / −66.5, +29.2 / 0.624 / −59.7 / −0.123; f corrected freeze-dry + `rh_crit_surface` 0.75 (inside the logged range) 0.308 / 233.6 / +1.79 / −54.9, +27.7 / 0.558 / −42.7 / −0.152. None within 0.08 of CERES at 32–57°N: owner stop condition; nothing adopted. |
| 2026-11-26 | Boundary-layer humidity diagnosis, T21 Earth AMIP 1 + 1 years (owner decision after the diagnosis, step 3; `cases/bench/p4_q13bl/`, runs `out/p4/q13bl/`; no default changed) | — | Diagnostics only. Base r3 with the corrected freeze-dry. Year 2, albedo / net TOA / SW CRE / 20°S–20°N net CRE / 32–57°N cover − CERES / ocean lowest-level RH: a reference 0.303 / +3.24 / −53.1 / −39.8 / −0.159 / 0.723; b `rh_ref` 0.8 (logged knob, P5) 0.325 / −2.57 / **−60.9** / −48.6 / −0.091 / 0.757; c `keep_lowest` 2 (diagnostic switch) 0.305 / +2.66 / −53.9 / −40.2 / −0.156 / 0.730; d `ri_crit` 0.25 (logged range 0.25–1) 0.292 / +5.18 / −49.1 / −36.8 / −0.191 / 0.781; e `deep_requires_pt` true 0.308 / +2.46 / −54.9 / −40.6 / −0.149 / 0.725. ICOADS near-surface ocean RH 0.77–0.84 by band. Nothing adopted (docs/progress.md, entry 2026-11-26 afternoon). |
| 2026-11-26 | Convection screen s1–s6, T21 Earth AMIP 1 + 1 years (owner decision after the humidity diagnosis, step 3; `cases/bench/p4_q13scr/`, runs `out/p4/q13scr/`; no default changed) | — | Diagnostics only, cloud knobs at r3. Year 2, winter RH 40–60°N DJF / 40–60°S JJA (ICOADS 0.802 / 0.819), global P (GPCP 2.69), P corr, Hadley N / S cell (NCEP 6.24 / 8.16), albedo, SW CRE: s1 reference 0.700 / 0.673, 2.92, 0.704, 5.47 / 10.88, 0.303, −53.1; s2 `bl_trigger_rh` 0.90 0.709 / 0.662, 2.85, 0.664, 4.35 / 7.34, 0.336, −64.7; s3 0.80 0.683 / 0.671, 2.74, 0.644, 3.98 / 11.27, 0.327, −61.5; s4 `rh_ref` 0.8 + `deep_requires_pt` 0.725 / 0.724, 2.84, 0.630, 4.90 / 8.74, 0.327, −61.3; s5 0.90 + `deep_requires_pt` 0.686 / 0.659, 2.82, 0.622, 5.08 / 9.03, 0.338, −65.2; s6 0.90 + `ri_crit` 0.25 (logged range) 0.782 / 0.797, 2.51, 0.627, 4.58 / 10.58, 0.317, −57.6. No variant meets the step 4 bar; nothing adopted (docs/progress.md, entry 2026-11-26 evening). |
| 2026-11-26 | Resolution and mixing-depth diagnostics v1–v5, T21 Earth AMIP 1 + 1 years (owner decision after the convection screen, step 2; `cases/bench/p4_q13res/`, runs `out/p4/q13res/`; no default changed) | — | Diagnostics only, cloud knobs r3, convection defaults. Year 2, winter RH 40–60°N DJF / 40–60°S JJA (ICOADS 0.802 / 0.819), global P (GPCP 2.69), P corr, low 32–57°N (GOCCP 0.344), tropical net CRE, net TOA: v1 `ri_crit` 0.5 (Holtslag & Boville 1993; logged range 0.25–1) 0.734 / 0.737, 2.85, 0.679, 0.236, −38.2, +3.02; v2 L30 (`sigma_half`: the four layers below σ 0.831 halved) 0.694 / 0.663, 3.12, 0.726, 0.268, −40.6, +3.18; v3 L30 + `ri_crit` 0.25 0.762 / 0.748, 2.92, 0.681, 0.236, −36.5, +6.13; v4 L32 (the six layers below σ 0.649 halved) 0.692 / 0.667, 3.14, 0.722, 0.244, −26.8, +11.01; v5 L32 + `ri_crit` 0.25 0.764 / 0.749, 2.96, 0.665, 0.212, −26.0, +12.33. Nothing adopted (docs/progress.md, entry 2026-11-26 late evening). |
| 2026-11-27 | Diagnostics after the level and mixing runs (owner decision of 2026-11-27; `cases/bench/p4_q13l32/`, runs `out/p4/q13l32/`, offline `out/p4/q13v4/`; no default changed) | — | Diagnostics only. Offline: the v4 (L32) tropical CRE gain is arithmetic (s1 clouds with the low-layer water halved −33.2 against v4 −32.3 and s1 −44.9, offline 20°S–20°N net); offline threshold grid (RH_c,s 0.75–0.95, freeze-dry and gate on/off, model and NCEP humidity) and an offline screen of in-range RH_c / `low_sigma` sets on v4; no knob run. T42 L32 and L26 control (r3, corrected freeze-dry) stopped at days 105 / 110 by the owner's early-stop rule; no results. Nothing adopted (docs/progress.md, entry 2026-11-27). |
| 2026-12-01 | Physical thickness of low stratiform cloud (new physics, `[clouds] low_thickness`, `low_thickness_pressure`) | (new) off (0); 320 m when on, 68 000 Pa | **Not a fitted value.** Owner decision after the v4 analysis (2026-11-29): scheme fix for the layer-thickness dependence of the low-cloud water path (r Δp / g with the layer filled), not a lower `water_max`. H = 320 m, the median of the field-study compilation in Wood (2012, Mon. Wea. Rev. 140, 2373–2423, p. 2378, Fig. 5b; "majority 200–500 m"; satellite 200–300 m subtropical, ≥ 400 m mid-latitude), chosen as the central published value before any run. Form (ii) (every low stratiform deck, p > 680 hPa) chosen over (i) (the stability stratus only) on the offline sizing (`tools/q13_cap.py size`, s1 year 2): 20°S–20°N net CRE change +16.3 (ii) against +6.1 (i) W m⁻² at 320 m; (i) leaves the RH stratus level-dependent. Off by default; byte-identical with it off. Run (a) `cases/bench/p4_q13cap/a_cap320.toml`. |
| 2026-12-01 | Exploratory, T21 Earth AMIP 1 + 1 years, low-cloud thickness round step 3 (`cases/bench/p4_q13cap/`, runs `out/p4/q13cap/`; no default changed) | — | Earth targets only; year 2; albedo / net TOA / SW, LW CRE / cover / 20°S–20°N net CRE (CERES −14.6) / band error / P corr: s1 (reference) 0.303 / +3.24 / −53.1, +27.2 / 0.550 / −39.8 / 10.93 / 0.704; (a) r3 + `low_thickness` 320 0.277 / +12.38 / −43.9, +27.2 / 0.557 / −26.4 / 8.27 / 0.747; (b) (a) at L32 0.266 / +15.48 / −40.6, +27.1 / 0.543 / −19.2 / 6.81 / 0.687. Stopped by the owner's rule ((b) − (a) = 7.2 > 3 W m⁻²); variants c–f not run. |
| 2026-12-01 | — (P4 handed over to P5, owner decision of 2026-12-01) | — | No value changed. The defaults stay as frozen on 2026-11-21; every option added since (`slingo_lts`, `low_thickness`, `bl_trigger_rh`, `deep_requires_pt`, shallow convection, "anvil") stays off. Cloud, convection and boundary-layer knobs are tuned jointly in P5 (proposal in docs/progress.md, entry 2026-12-01 evening; not run). `rh_ref` has no logged range yet: the proposal asks the owner to log 0.5–0.8 (Frierson 2007 §4b). |
| 2026-12-01 | `rh_ref` range; `lts_level`, `low_thickness_deep` (P5 first items 1 and 3) | range (none) → 0.5–0.8; new options, "700hpa" and "exempt" when `slingo_lts` / `low_thickness` are on | Owner decision on the P5 sweep proposal (2026-12-01): `rh_ref` range from Frierson (2007) §4b. The two options are corrections to the definition (Klein & Hartmann 1993 eq. 1) and to the cap form (deep frontal decks are not boundary-layer decks), not fitted values; both act only when `slingo_lts` / `low_thickness` are on, which are off by default, so the defaults are unchanged. Column tests `physics/clouds/tests_p5.rs`. |
| 2026-12-02 | Exploratory, joint P5 sweep stages A–E (owner decision on the P5 sweep proposal, 2026-12-01): T21 1 + 1 years, 2 stage-A runs, 23 stage-B states (`ri_crit` {1, 0.5, 0.25} × `rh_ref` {0.7, 0.8} × `bl_trigger_rh` {0, 0.85} × `deep_requires_pt`), an offline 64-set cloud screen per state, 7 stage-D runs; T42 1 + 1 years, 3 stage-E runs (`cases/bench/p5_sweep/`, runs `out/p5/`; **no default changed**) | — | Earth targets only (CERES EBAF, Cloud_cci, CALIPSO-GOCCP, ICOADS, NCEP/NCAR, GPCP and the P5 rows); nothing chosen by 2×CO₂ or an aquaplanet. Stage-D selection by the owner's rule (hard filters, then most P5 rows, then lowest J): candidate d7 = `bl_trigger_rh` 0.85, `deep_requires_pt` true, RH_c 0.755 / 0.874, `water_ratio` 0.0171, `water_max` 2.80e-4, `conv_coef` 0.158, `conv_max` 0.74, `lts_intercept` −0.450, `low_thickness` 320 m, θ at 700 hPa, deep decks exempt. T42 year 2: albedo 0.286, OLR 238.2, net TOA +4.90, SW / LW CRE −47.0 / +21.4, cover 0.619, shape met (years 1 and 2), 20°S–20°N net CRE −41.0 (CERES −14.4), P map / zonal corr 0.767 / 0.880, P5 rows 17 / 19. Not frozen: stage F waits for the owner. |
| 2026-12-03 | **P5 freeze (stage F)**: cloud and convection defaults (owner decision of 2026-12-02, rulings 1–2 and step 2c / 3 rule; `cases/bench/p5_sweep/F/`, runs `out/p5/F/`) | clouds `rh_crit_surface` 0.95 → 0.8236, `rh_crit_upper` 0.9 → 0.7941, `water_ratio` 0.03 → 0.0233, `water_max` 5e-4 → 1.1655e-4, `conv_coef` 0.125 → 0.1619, `conv_max` 0.8 → 0.4404, `lts_intercept` −0.5573 → −0.3655, `low_cloud` "rh" → "slingo_lts", `low_rh` "slingo" → "sundqvist", `low_thickness` 0 → 320 m (off for "anvil"); convection `bl_trigger_rh` 0 → 0.85, `deep_requires_pt` false → true; unchanged: `lts_level` "700hpa", `low_thickness_deep` "exempt", `ri_crit` 1, `rh_ref` 0.7 | Earth targets only. Model defaults for every world, not Earth-case settings (ruling 2). The cloud set is x889 of a 1024-set Latin-hypercube offline screen (same seven knobs and ranges as stage C, seed 20261203, cap on) on d7's convection state (T21 and T42); chosen by the owner's step 2c rule (eligible offline, shape test with the northern maximum inside the band edge, lowest T42 offline J: 19.22 against d7's 23.01) and confirmed online by the step 3 replacement rule: T42 1 + 1 years (`t42_r1`) passes every hard filter and the shape row in both years, loses no P5 row of t42_d7 (17 / 19 each) and has J 20.59 < 23.01. T42 year 2: albedo 0.302, OLR 233.2, net TOA +4.46, SW / LW CRE −52.6 / +26.9, cover 0.675, 20°S–20°N net CRE −38.9 (CERES −14.4), 65–40°S net CRE −27.0 (−37.5), LWP 45–65°S 45.9 g m⁻² (Cloud_cci 85.0). r2 (x889 with the trigger off) failed the T21 hard filters (P map corr 0.686) and the shape row in both years. The gate case `cases/bench/p5_gate/t42_gate.toml` relies on the defaults and is bitwise identical to `t42_r1` (checked over 2 days from its restart). Klein & Hartmann: the lower level stays θ from the SST as in CAM, a stated deviation from the paper (ruling 3). |
| 2026-12-03 | `[surface] snow_cover_scale` S_c (owner decision of 2026-12-03, ruling 5 and steps 1c / 3b) | 15 → **8.8 kg m⁻²**; range (none) → 8.8–31.8 | **Not a correction**: the form f = S/(S + S_c) is the ISBA form (Douville et al. 1995, S_c = 5 ρ_s z₀, as given by Essery 2007, ECMWF seminar, pp. 130–131) and the BATS form (Niu & Yang 2007, JGR 112, D21101, eq. 2: f = h/(10 z₀g + h), z₀g = 0.01 m), and 15 lies inside the range of the sources. Range: ISBA with z₀ 0.01–0.02 m and BATS, at the bulk densities 176–318 kg m⁻³ of Niu & Yang (2007), give 8.8–31.8 kg m⁻². Sized offline (`tools/p5_snow.py`) on the stage-F gate's monthly snow mass against the Rutgers NH extent: every month is below Rutgers at any S_c in the range (February 23.7 at 15, 27.6 at 8.8; Rutgers 46.3, row band 35–58), so the value is the lower end. The remainder (too little snow mass: 30 % of the area with Rutgers cover ≥ 0.5 has S < 5 kg m⁻²) is a recorded limitation (warm margins). Model default (config and `AlbedoParams`); regress reference patches where it changes a case. Roesch et al. (2001) and Douville et al. (1995) not read in the original. |
| 2026-12-03 | `[diffusion] temperature` (new option, SPEC.md §9.8 "Temperature diffusion over mountains"; owner decision of 2026-12-03, step 3c) | (new) "sigma" (default); "pressure" in the Earth cases of the gate rerun | **Not tuning**: the §9.8 remedy after step 1b found the G hotspot (4.2°S 67.5°W) orographic by the owner's test (present with the old convection at similar strength). "pressure" diffuses T − T_ref(σ p_s) instead of T on σ surfaces; T_ref is the U.S. Standard Atmosphere 1976 below 20 km (288.15 K, 6.5 K/km, 216.65 K above 22 632 Pa). Resting atmosphere over a 2500 m mountain, T21 L26, 5 days: max\|u\| 2.44 m/s with T on σ, 0.56 with the correction, 0.68 without any diffusion. Off in every idealized and regress case. |
| 2026-12-03 | `[dynamics.sponge] enabled` in the Earth and world cases (SPEC.md §9.8 "top-level winds exceed 150 m/s"; owner decision of 2026-12-03, steps 1a / 3a) | false → **true** at the logged values (σ_top 0.02, τ 1 day), in `cases/bench/earth_amip/earth_amip_t21.toml`, `earth_amip_t42.toml`, `cases/worlds/testworld.toml`, `cases/bench/p2_testworld/testworld_t42_slab50.toml`, `cases/bench/p2_budget/land_world_t21.toml` and the step-4 cases; the model default stays false | **Not tuning**: the §9.8 decision rule. Step 1a: the gate's peak wind 158–169 m/s at σ 0.0024, 60–71°S, Aug–Sep (spectral Courant number up to 1.01). T42 year with the sponge (`out/p5/G/sponge`): max |u| 131.9 m/s, spectral Courant number 0.792 ≤ 0.8 at dt 15 min; top levels 70 / 80 / 73 m/s. Single-column test `sponge_conserves_energy_and_damps_only_the_top`. T21 check: shape row fails in year 2 (step 4, stopped; leave-one-out pending) |
| 2026-12-04 | `[dynamics] courant_abort` (new; owner decision of 2026-12-04, step 0, ruling 6) | (new) **24** consecutive steps with spectral Courant number > 1.0 stop the run; 0 = off; gates A and B run with 0 | **Not tuning**: a run-health safeguard, diagnostic otherwise (bitwise identical: 490 + 781 files). N = 24 from the leapfrog computational-mode growth C + √(C² − 1) against the ∇⁸ damping 1/(1 + 2Δt/τ_h) ≈ 0.83 per step at T42 (reasoning in `primitive/health.rs`). |
| 2026-12-04 | `[radiation] interval` (new option; owner decision of 2026-12-04, step 0a; SPEC.md §9.4.1) | (new) default off ("0", every physics step); "1h" tested in the column only | **Not tuning and not used**: the cost on the idle machine was 27.8 min per model year ≤ 30 (step 2), so no case uses it. IFS treatment (shortwave per unit incoming flux rescaled by S·μ₀ each step, longwave held); column test `held_radiation_closes_energy_between_calls`. |
| 2026-12-05 | `testworld_t21` (regress and viewer case): `[dynamics.sponge]` on and `[diffusion] temperature = "pressure"` (owner decision of 2026-12-05, ruling 5) | case settings σ / off → the gate A settings | Not a default change: the case gets the settings every Earth and world case has had since 2026-12-03. Its outputs change on purpose; `scripts/regress` compares it with commit f2aab04 when the reference is older (`scripts/regress_ref_patches/testworld_t21.base`). |
| 2026-12-07 | Removed options (owner decision of 2026-12-06, ruling 7; `docs/cleanup-2026-12-05.md`): `[clouds] convective = "anvil"` with `core_share`, `deep_sigma`, `shallow_sigma`, `anvil_water`, `conv_water_path`; `low_cloud = "slingo"` with `inv_slope`, `inv_offset`; `low_rh` and `low_rh_crit`; `low_gate`; `lts_level`; `low_thickness_deep` | the keys are unknown now; the code paths of the defaults ("column", "sundqvist", gate on, "700hpa", "exempt") stay | **Not tuning**: no default changes, bitwise neutral (scripts/regress). The rows of these knobs left the table below; the log rows above that name them are history. Archived cases that set them no longer parse; the last commit with the options is 2e56431. |
| 2026-12-07 | `[radiation] lw_ozone_tau` (new key; owner decision of 2026-12-07, ruling 3 on question 22) | (new) default **0**: no longwave ozone, every case unchanged (no case sets it) | **Not adopted, proposal only.** Window-band absorption optical depth placed like the shortwave ozone (`ozone_p`, `ozone_width`). Fitted to RRTMG with minus RRTMG without ozone on the 24 576 T42 gate A columns (`tools/calibrate_lw_ozone.py`): **0.0438** with the P3 base knobs (global ΔOLR −6.79 against RRTMG −6.88, column rms 0.76 W m⁻²). The base-term refit (`tools/calibrate_radiation.py --lw-only --mean-1bar-scale`) cannot meet the 1-bar mean within ±1 W m⁻² without worsening the 0.3 / 0.5 bar residuals (stop condition; frontier in `docs/progress.md`, entry 2026-12-07/08), so no longwave knob changed. |
| 2026-12-08 | `[moisture] saturation` (new key; owner decision of 2026-12-08, step 2b/2d) | (new) default **"liquid"** (TJ16 eq. 1, unchanged); option "ifs_mixed" | **Not adopted, option only.** IFS Cy41r2 Part IV eqs. 7.4–7.6, 7.90 (Tetens over water a₃ 17.502, a₄ 32.19; over ice 22.587, −0.7; mixed α = ((T − 250.16)/23)²), used by every scheme through `Condensable::qsat` / `dqsat_dt`. Bitwise neutral when off. Record run `out/humid/t21/mixed` (docs/progress.md, entry 2026-12-08). |
| 2026-12-08 | `[surface.ocean] snow_on_ice` (new key; owner decision of 2026-12-08, step 4) | (new) default **0** (off) | **Not adopted, option only.** Prognostic snow on prescribed sea ice, maximum depth in m (CAM 3.0, Collins et al. 2004 TN-464 §6.1, cap 0.5 m in uncoupled runs, ρ_s 330 kg m⁻³). Column conservation tests `surface::sea_ice::tests::snow_on_prescribed_ice_*`; bitwise neutral when off. T21 record run with 0.5 m `out/humid/t21/snow`. |
| 2026-12-08 | `[radiation] lw_n_window` (new key; owner decision of 2026-12-08, step 3b) | (new) default **absent** (the window band uses `lw_n`, unchanged) | **Not adopted, offline fit only.** A separate pressure exponent of the window band, fitted with `tools/calibrate_radiation.py --window-n`: 0.338 (P3 weights), 0.331 (s 0.25). No case sets it. |
| 2026-12-08 | Record runs, T21 AMIP 1 + 2 years against t21_gate_a (owner decision of 2026-12-08, steps 1, 2d, 4; `cases/bench/humid/`, runs `out/humid/t21/`; **no default changed**) | — | Earth targets only. `lw_ozone_tau` 0.0438, `[moisture] saturation = "ifs_mixed"`, `bl_trigger_rh` 0.80 (logged range 0.80–0.90), `rh_ref` 0.8 (logged range 0.5–0.8), `snow_on_ice` 0.5. Numbers in docs/progress.md, entry 2026-12-08. Nothing adopted. |
| 2026-12-08 | `[radiation] lw_ozone_p`, `lw_ozone_width` (new keys; owner decision on question 25, step 3b) | (new) default **absent** (the longwave ozone term uses the shortwave `ozone_p` / `ozone_width`, unchanged) | **Not adopted, offline fit only.** Own centre pressure and ln-p width of the longwave ozone term. Joint fit to RRTMG's ozone OLR effect and ozone LW heating above 200 hPa on 2048 T21 control columns (weights 1 W m⁻² : 0.1 K/day, stated before fitting): τ 0.0422, 71.1 hPa, width 0.80, against the question 22 placement 0.0438, 64.3 hPa, 1.0; heating rms 0.235 K/day for both. A gray window absorber gives no emission cooling at 7–24 hPa at any placement (`tools/fit_lw_ozone_profile.py`, `out/q25/o3fit`). No case sets them. |
| 2026-12-08 | Window-exponent form with the LW↓ bound (owner decision on question 25, step 3c; `calibrate_radiation.py --window-n --mean-1bar-scale 0.25 --lwdn-max 0.3 7.99`) | — | **Not adopted, offline fit only.** `lw_n` 0.7714, `lw_n_window` 0.3289. Passes every offline P3 criterion as written: OLR rms 3.26 / 3.13 / 2.78, LW↓ rms 7.99 / 5.74 / 4.12 at 0.3 / 0.5 / 1 bar, tests 4–7, RCE 285.49 / 289.53 K (`out/q25/win/cal_m0.25_b799`). RRTMG targets only; no CERES number, model climate or 2×CO₂ warming entered. |
| 2026-12-08 | Record runs (owner decision on question 25, steps 2 and 5; `cases/bench/humid/t42_mixed_snow.toml`, `t21_mixed_snow.toml`, `t21_mixed_snow_trig080.toml`; runs `out/q25/`; **no default changed**) | — | Earth targets only; nothing chosen by net TOA, 2×CO₂ warming or the aquaplanet. `saturation = "ifs_mixed"` + `snow_on_ice` 0.5 at T42 (gate length, against gate A) and T21 (against t21_gate_a), and the T21 pair with `bl_trigger_rh` 0.80. Results in docs/progress.md (2026-12-08, question 25). |
| 2026-12-09 | `[radiation] lw_co2_strat`, `lw_ozone_band` (new keys; owner decision on question 26, step 1) | (new) default **absent** (off; three longwave bands, code path unchanged) | **Not adopted, offline fit only; stopped (P3 criterion 3).** `lw_co2_strat = [l, κ₀, p_D]`: the Jeevanjee et al. (2021) exponential CO₂ band as three gray sub-bands with a pressure floor p_D of the broadening; `lw_ozone_band = [f, τ_core, τ_wing]`: 980–1080 cm⁻¹ carved from the window, core and wings. Fitted together with the base and `lw_n_window` to RRTMG only (`tools/fit_lw_package.py`; 630 P3 columns, weights stated in the tool, revised twice after inspection, disclosed): κ₀ went to its lower bound in every fit, so the CO₂ term is not used. Base + ozone band (`out/q26/fit_noco2`; B): offline tests 4–7 and criterion 2 pass, Earth heating rms at 100–10 hPa 0.64 against 1.33 K/day; **SCM RCE 295.38 K (283–293 K): fails**; with the CO₂ sub-bands (A) 294.27 K and cost 48 % (> 40 %). Nothing set in any case. |
| 2026-12-09 | `[radiation] aerosol_tau`, `aerosol_ssa`, `aerosol_g`, `aerosol_lw_tau`, `aerosol_exp` (new keys; owner decision on question 26, ruling 4) | (new) default **τ 0** (off; bitwise neutral) | **Not adopted, option only.** Earth values from the MACv2 data and description (Kinne 2019; `tools/macv2_aerosol.py`): τ 0.1346 / 0.0809, ω 0.9176 / 0.9566, g 0.7136 / 0.6942 (vis / near-IR), window absorption τ 0.0200, profile exponent 3.19 (Table 3). Published values, nothing fitted. Column test `aerosol_option`; offline clear-sky net TOA −3.63 W m⁻² (RRTMG −3.62). T21 record `out/q26/t21/sal_aer`. |
| 2026-12-09 | `[surface.ocean] salinity` (new key; owner decision on question 26, ruling 4) | (new) default **1** (off; bitwise neutral) | **Not adopted, option only.** Ocean q_s = 0.98 q_sat (IFS Cy41r2 Part IV eq. 8.161; Sverdrup 1942); accepted range (0.9, 1]. Column test `salinity_factor_conserves_and_evaporates_less`. T21 record with the aerosol `out/q26/t21/sal_aer` (`cases/bench/q26/t21_sal_aer.toml`); no default changed. |
| 2026-12-09 | Trade-off map of the longwave form B (owner decision on question 27, step 1; `tools/fit_lw_package.py fit --no-co2 --w-strat W --olr-mean-bound 1.9`, W = 0, 0.5, 1, 1.5, 2 (K/day)⁻¹, weights stated in docs/progress.md before the fits; runs `out/q27/`) and the fallback (q25 3c base b799 held + ozone band) | — | **Not adopted, offline fits only; stopped (no set passes P3).** Fit to RRTMG only. Test 5 (2×CO₂ ΔOLR ≤ 5) fails at W ≥ 0.5 (5.20–6.48); the SCM RCE 2×CO₂ warming fails at W 0, 0.5 and in the fallback (+4.87, +5.05, +4.85; limit 4.5). Earth heating rms 300–10 hPa 0.77–0.87 K/day (P3 defaults 0.99). Nothing set in any case; no default changed. |
| 2026-12-09 | One longwave fit with a 2×CO₂ bound (owner decision on question 28, step 1; `tools/fit_lw_package.py fit --no-co2 --w-strat 0 --olr-mean-bound 1.9 --co2-288-max 4.45`, weights stated in docs/progress.md before the fit; `out/q28/fit`) | — | **Not adopted; the longwave work is closed (path N).** Fit to RRTMG only; the bound is active (4.45). Passes P3 criteria 1, 2, 3 (RCE 289.86 K, +4.41 K with the ozone band) and 5 offline (37 %, busy machine); fails criterion 4 (T21 aquaplanet not steady in 10 years, +0.32 K/yr; the control on current code without the set also fails, +0.24 K/yr). Nothing set in any default case. |
| 2026-12-09 | Path N T42 record (owner decision on question 28, step 3; `cases/bench/q28/t42_path_n.toml`, `out/q28/t42/path_n`; **no default changed**) | — | Earth targets only; nothing chosen by 2×CO₂ warming or the aquaplanet. `saturation = "ifs_mixed"` + `snow_on_ice` 0.5 + `[surface.ocean] salinity` 0.98, P3 longwave, aerosol off: 17 / 19 P5 rows (as gate A), net TOA −0.83 W m⁻² (CERES +1.02). Proposed for freezing (question 29); not frozen. |
| 2026-12-11 | Freeze of path N (owner decision on question 30, rulings 2–3) | `[moisture] saturation` default "liquid" → **"ifs_mixed"** (water, world physics); `[surface.ocean] salinity` 0.98 and `snow_on_ice` 0.5 as **Earth-case settings** | Not tuning: the three settings have published sources (IFS Cy41r2 Part IV eqs. 7.4–7.6, 7.90 and 8.161; CAM 3.0 TN-464 §6.1) and were judged on Earth targets only (P5 rows, CERES, ERA5; question 28 path N T42 record `out/q28/t42/path_n`: 17 / 19 P5 rows, net TOA −1.68 W m⁻² against CERES). Nothing was chosen by the 2×CO₂ warming or the aquaplanet temperature. The TJ16 bundle keeps TJ16 eq. 1 (frozen regression physics). The question 28 longwave set, the longwave ozone band and the MACv2 aerosol stay in the code, off (ruling 2). Salinity and snow on ice are set in `cases/bench/p5_gate/*.toml`; salinity in `cases/bench/p6/earth_slab/*.toml` (slab ice has its own prognostic snow). Reruns: docs/progress.md, entry "Owner decision on question 30". |
| 2026-12-12 | Return flow of the 1.5-layer Ekman scheme, `[surface.ocean] ekman_return` (new key; owner decision on question 31, second part, ruling 2) | T_d from the cell of the surface flow → **"source"**: T_d from the cell the return flow comes from; "surface" keeps the earlier form | **Correction to the source, not tuning.** Codron (2012) §2.4 implies it (docs/papers/codron2012.md). Known before the change, from offline means: +4 to +5 % of Ekman transport at ±16.6°, so it was not expected to rescue the peak. Acts only where `ekman = "1.5layer"` (the Codron cases); "surface" is bitwise the earlier code. |
| 2026-12-14 | CO₂ amount term of the semi-gray longwave below 100 ppm (no key) | L + κL² at every amount → its tangent at 100 ppm below 100 ppm | **Correction of a defect, not tuning** (P7, humidity aborts; owner decision on question 38, ruling 7). The fitted parabola turns at 39 ppm, outside the fit range (100–10 000 ppm), so a planet without CO₂ got an opaque CO₂ greenhouse (clear-sky OLR −151 W m⁻² against RRTMG at 290 K; +3 with the tangent). No fitted value changes; from 100 ppm upwards bit for bit the same. Test `low_co2_is_transparent`. |
| 2026-12-16 | `[radiation] sw_form = "star_bands"` with its table `sw_terms`, `sw_term_weights` (new keys; owner decision on questions 43–45, ruling 2) | (new) default **"two_term"** (the P3 shortwave, bitwise unchanged); no case sets it | **Not adopted, a radiation fit behind a key.** Star-following shortwave gas optics (`radiation/star_bands.rs`): gray terms (4 visible with Rayleigh and a weak water term, 6 near-IR with water and dry absorption), weights per RRTMG_SW band; a star's weights from its Planck shares of the 14 bands. Fitted to RRTMG_SW per band only (`tools/fit_sw_star_bands.py`, cache `out/q39b/hot/per_band.npy`; 108 columns, T_s 250–330 K, RH 0.75 / 1, μ 0.25 / 0.5 / 0.87, albedo 0.06 / 0.25; NNLS per band, then backward elimination 41 → 10 terms within 1 W m⁻² of the full grid, rule stated before the run). rms against RRTMG (reflected / surface down / absorbed above 500 hPa, W m⁻², 250–330 K): Sun 7.42 / 3.52 / 6.34 (two-term 4.52 / 18.37 / 5.83), 3400 K 1.61 / 3.84 / 6.85 (9.80 / 44.13 / 18.51), 3000 K 1.45 / 3.67 / 8.55 (10.97 / 48.56 / 27.56). No climate target entered. |
| 2026-12-16 | `star_bands` table, second fit round (owner decision on questions 43, 46 and 47, ruling 3; `tools/fit_sw_star_bands.py --reflect-weight --vis-rayleigh`) | — | **Rule stated before the fit.** Reference unchanged (RRTMG_SW per band, the 108 columns at 250–330 K, Kurucz Sun, cache `out/q39b/hot/per_band.npy`); no climate target. Four fits fixed beforehand: reflected-flux weight in each band's NNLS 2 or 4 × visible Rayleigh candidates {0.03, 0.1, 0.3, 1.0} (as before) or {0.03, 0.05, 0.07, 0.1, 0.15, 0.2, 0.3, 0.5, 1.0}; elimination as before. **Pass:** the Sun's reflected rms ≤ 4.52 W m⁻² (the two-term form's), every other (star, quantity) rms ≤ the present table's + 1.0 W m⁻² and ≤ 10, at most 12 terms; of the passing fits the one with the smallest Sun reflected rms. **Else the present table stays.** Diagnosis before the round (same columns): the present table's Sun error is a bias, +6.80 W m⁻² mean (rms 7.42) against the Kurucz Sun but +2.46 (rms 3.40) against RRTMG given a 5772 K blackbody, the model's Sun; the two-term form −4.03 (rms 6.74) against the blackbody. **Result: failed; the present table stays** (nothing written; logs `out/q46/fit/*.log`). Reflected / surface / aloft rms, Sun; 3400 K; 3000 K [W m⁻²]: weight 1, old grid (reproduces the table exactly) 7.42/3.52/6.34; 1.61/3.84/6.85; 1.45/3.67/8.55 — weight 2 (9 terms) 7.32/3.95/7.31; 1.10/4.20/6.60; 0.92/3.81/8.09 — weight 4 5.90/5.47/6.41; 1.33/5.16/5.32; 1.09/4.90/6.72 — weight 2, fine grid 6.83/5.64/6.73; 1.25/4.35/6.49; 0.97/3.76/8.03 — weight 4, fine grid 6.30/5.37/6.72; 1.54/4.90/5.67; 1.27/4.79/7.06. Best Sun reflected 5.90 > 4.52, and every fit that lowers it raises the Sun's surface rms by more than 1.0. About 4 W m⁻² of the Sun's reflected bias is the blackbody Sun against Kurucz (above), which a star-independent table cannot remove without biasing other stars; not attempted. |
| 2026-12-16 | `[star] spectrum` (new key; owner decision on questions 48–52, ruling 3) and the Sun's file `cases/data/spectra/sun_tsis1_hsrs.txt` | (new) none: a star is a blackbody at T_eff, **bitwise unchanged** (regress PASS) | **An input, not a fit; no case sets it.** A tabulated spectrum for any star sets the two-term visible fraction, the `star_bands` band shares, the near-IR cloud-band shares and the albedo's visible fraction. Sun: TSIS-1 HSRS, full spectrum, 1 nm bins (LISIRD `tsis1_hsrs_binned_fs`, 0.115–200 µm, 1361.49 W m⁻²; Coddington et al. 2021, 2023, not read, 403; the I_ref of the NOAA SSI CDR v3, C-ATBD CDRP-ATBD-0612 Rev 3 §3.3.2, read), rebinned by `tools/solar_spectrum.py`, chosen before any comparison. Band shares against RRTMG_SW's Kurucz Sun: Σ|Δshare| 0.0074 (5772 K blackbody 0.0813). **Pass rule fixed by the owner before the measurement:** with the `star_bands` table unchanged, the Sun's reflected rms ≤ 4.52 W m⁻² and surface / aloft rms ≤ 3.52 + 1.0 / 6.34 + 1.0. **Measured** (`tools/sun_spectrum_check.py`, the model through `toyclim radiation`, the 108 reference columns, `out/q50/sun_spectrum_check.json`): reflected **2.36** (blackbody 7.42), surface **4.55** (3.52), aloft **3.81** (6.34); means +1.17 / +3.25 / −2.69 (blackbody +6.80 / +1.66 / −5.22). **FAIL on the surface row by 0.03**; no refit, no other spectrum tried; steps 4–5 of the decision (Earth calibration with both keys) stopped. |
| 2026-12-16 | VECODE tree form after Brovkin et al. (2002) eq. A11 in GDD₀ (owner decision on questions 43–45, ruling 5; `tools/fit_tree_gdd.py`) | — (no key, no code) | **Not adopted; stopped (owner stop: large difference to the 1997 form on Earth's land).** Neither Cramer et al. (2001) nor Brovkin et al. (2006) in out/papers gives the constants, so c, a, a_for, b were fitted to the 1997 form (eq. 2) over T42 present-day land (2622 cells, area weights), f_max 0.95 and G_min 800 K d published. Rule before the fit: rms ≤ 0.10 close, > 0.15 large. Result c 1.0 (at its bound), a 3.148, a_for 34.18, b 3.73e-5: **rms 0.158**, mean f 0.486 (1997) vs 0.467; cells with GDD₀ ≤ 800 K d (14.6 % of land) carry 86 % of the squared difference (rms 0.385 there, 0.063 elsewhere). Nothing set; the 1997 form stays. |
| 2026-12-16 | VECODE tree form in GDD₀ made selectable (owner decision on questions 43, 46 and 47, ruling 5, option (a)) | `[vegetation] tree_form` = "brovkin1997" (default, unchanged) or "gdd_a11" | No new fit: the constants of the row below as fitted, at full precision (`docs/papers/tree_gdd_fit.json`: c 0.99999999997, at the fit's upper bound 1.0; a 3.14766; a_for 34.1844; b 3.72683e-5), labelled an assumption in the code. The rms 0.158 to the 1997 form on Earth's land is accepted as the intended effect of G_min. Column tests (`surface/vegetation/tree_form_tests.rs`): f* = 0 for GDD₀ ≤ 800 K d; a cold-mean column (T̄ −17.2 °C, GDD₀ 1235 K d, 500 mm/yr) gives f* 0.93 with the GDD form, 0 with the 1997 form; Earth's land reproduces the fit (rms 0.157939, means 0.485869 / 0.466868, forest-class agreement 0.94185). Default and vegetation off: unchanged. |
| 2026-12-16 | Earth retuning with both shortwave keys | — | Rule fixed before any screen (section "Earth retuning with both shortwave keys: the rule"), owner decision on questions 53–55, step 1; checkpoint 1. No value changed. |
| 2026-12-16 | Earth retuning rule | — | Accepted by the owner with N1, the offline precipitation estimate, path N as the reference, the noise rule and one second round (answer to checkpoint 1); written in before any screen. No value changed. |
| 2026-12-17 | `star_bands` refit (question 56) | — | Pass rule, columns, candidates and choice fixed before the fit (section "star_bands refit, question 56"). No value changed. |
| 2026-12-17 | `star_bands` refit (question 56), result | — | **Failed; the present table stays (nothing written).** `tools/fit_sw_star_bands.py q56` (log `out/q56/fit.log`, path `out/q56/q56_fit.json`); 480 candidates, 91 used by the full NNLS, elimination to 2. Emulator (weights × single-term responses) against the model itself: 9e-13 W m⁻² (Sun), 6e-6 (red stars). **No table of ≤ 14 terms passes**; the smallest largest ratio (value / limit) over the rule rows is 1.278, at 14 terms. The full 91-term set fails too (1.501), and so does every table on the path (best 1.100, at 17 terms). At 14 terms, Sun (TSIS-1) reflected / surface / aloft [W m⁻²]: adiabats rms 1.81 / 1.31 / 2.19, mean +0.72 / −0.38 / −0.66; held-out real columns rms **3.15** / 1.90 / 2.40, mean **+1.92** / +0.93 / −1.38; fit columns rms **2.50** (limit 2.5) / 1.68 / 1.86. 2600 K surface rms at 310–330 K **1.70** > 1.59 (present). Other red-star rows pass. At 12 terms: held-out reflected rms 3.29 and mean +1.93; red-star aloft rms at 310–330 K 3.84 / 3.99 / 3.80 > 3.60 / 3.75 / 3.70. Present table, same code: Sun adiabats rms 2.50 / 4.07 / 3.66; held-out rms 3.74 / 7.07 / 3.49, mean +3.32 / +6.32 / −2.68. Cause (diagnosis, nothing fitted): the reflected error is proportional to the incident flux (correlation +0.99). It sits over dark surfaces: held-out ocean mean +2.86 W m⁻² (fit group +1.91), land +2.02, ice and snow −0.53. The held-out year samples more high-sun columns. |
| 2026-12-17 | `star_bands` table, the corrected fit (question 56, second decision) | 10 terms (2026-12-16) → **12 terms** (5 visible, 7 near-IR) | **Passed the unchanged rule; the table is replaced. `sw_form` stays off by default (no default change).** `tools/fit_sw_star_bands.py q56 fit2 --write` (log `out/q56/fit2.log`, `out/q56/q56_fit2.json`), method as fixed before the fit (section "Question 56, second decision"). Elimination from 91 terms on M = (Σ r⁸)^(1/8), then single-term replacement to convergence at each size. Largest rule ratio after replacement: 14 terms 0.892, 13 terms 0.871, **12 terms 0.997 (pass)**, 11 terms 1.076 (fail); 10 → 3 terms 1.21 → 13.3. Rows of the 12-term table, reflected / surface / aloft [W m⁻²]: Sun (TSIS-1) adiabats rms 1.81 / 2.05 / 2.02, mean −0.73 / −0.52 / −0.13; held-out year 2 rms 1.80 / 2.38 / 1.78, mean −0.02 / +0.92 / +0.88; held-out year 3 rms 1.73 / 2.44 / 1.83, mean +0.11 / **+1.49** / +0.71 (the tightest row, limit 1.5). Fit columns (not a rule row): rms 1.60 / 2.13 / 1.74. Red stars, 250–300 K and 310–330 K: 3400 K 0.95 / 2.55 / 4.29 and 0.56 / 1.20 / 3.07; 3000 K 0.98 / 3.05 / 5.56 and 0.44 / 1.10 / 2.84; 2600 K 1.04 / 3.60 / 7.42 and 0.56 / 1.28 / 2.59, all below the 10-term table's. Emulator against the model: ≤ 1.4e-12 W m⁻² (Sun), ≤ 7.5e-6 (red stars). The Rust test `star_bands_against_rrtmg` checks the whole rule through the model on the new fixture. A 2-day T42 run of the default case with the old and new binary: 466 data files identical. No climate target entered. |
| 2026-12-18 | Earth retuning with both keys, step 5 (question 56): T42 candidates, winner | cloud knobs unchanged in the defaults | **Winner by section 7: x81** (rh_crit_surface 0.9474, rh_crit_upper 0.8762, water_ratio 0.04057, water_max 1.101e-4, conv_coef 0.1858, conv_max 0.5243, lts_intercept −0.5976), run with the 12-term binary. T42 1 + 2 years, scored on years 2–3 against `out/q53/t42_default` (`tools/q56_score.py`, `out/q56/score/q56_score.md`). Baseline (present knobs): P 3.545 (prediction 3.527), net TOA −4.55 (−4.56), not eligible (P). x784: P 3.403, not eligible. x527: P 3.411, not eligible. x804: eligible, 16 / 19 rows, J 19.21. **x81: eligible, 17 / 19 rows (default 17), N1 met (net TOA +3.25), J 16.94 (default 17.79)**; P 3.383, albedo 0.2844, OLR 240.3, SW / LW CRE −45.7 / +23.5, D_SW −0.41 (default −3.29), cover 0.567. No row lost against the default; E3 (cover) 0.82 → 1.51 and E6 (winter RH) 3.00 → 3.26 worse. Gate run (`cases/bench/q56/t42_gate_x81.toml`, T42 1 + 5 years) started 2026-12-18 05:23. **Not an adoption; no default changed.** |
| 2026-12-18 | **Default change (question 56; owner, answer to checkpoint 4, ruling 1)**: both shortwave keys and the x81 cloud knobs | `sw_form` "two_term" → **"star_bands"** (12-term table); `cloud_nir_bands` "combined" → **"separate"**; clouds `rh_crit_surface` 0.8236 → 0.9473738955755964, `rh_crit_upper` 0.7941 → 0.8761819654197203, `water_ratio` 0.0233 → 0.04057426202681413, `water_max` 1.1655e-4 → 1.1013853443072603e-4, `conv_coef` 0.1619 → 0.18579130170456581, `conv_max` 0.4404 → 0.5243114218124721, `lts_intercept` −0.3655 → −0.5976315328184689 | Earth targets only. Model defaults for every world (as the P5 freeze). Values written as the gate run read them, so the defaults reproduce it: `cases/bench/q56/t42_earth_default.toml` (the gate case with keys and knobs left to the defaults) against the gate binary over 2 days at T42, 498 files identical. The owner's condition was met: the gate run of x81 (T42 1 + 5 years, years 2–6, `out/q56/t42_gate_x81`; `tools/q56_score.py --run path_n=… --run x81_gate=…`, `out/q56/gate_score/q56_score.md`) keeps H1, H2, H3 and N1 against path N: P **3.386** mm/day (limit 3.4; path N 3.359), net TOA +3.15 (N1 −1.98 to +4.02), albedo 0.2844, OLR 240.4, SW / LW CRE −45.7 / +23.4, cover 0.567 with the shape test, D_SW −0.46 (path N −3.50), J 16.61 (path N 18.52), 17 / 19 P5 rows (both fail NH snow and cost), no row lost; P4 criteria 1, 2, 3 and 5 met; run health all pass (Courant max 0.778). Worse E terms: E3 cover 0.82 → 1.52, E6 winter RH 3.06 → 3.20. The Sun stays an input of the case (`[star] spectrum`, TSIS-1 HSRS): an Earth case without it runs the 5772 K blackbody. Net TOA +3.15 W m⁻² accepted for fixed SST (owner ruling 3), watched in the slab and coupled runs. Test changes: key tests now check the new defaults; `tests_pressure.rs` pins the intercept it was written for. |
| 2026-12-17 | Low cloud at other surface pressures (owner rulings 1–2 of 2026-12-17; `docs/plans/low-cloud-pressure.md`): `inv_pressure`, `freeze_dry_pressure`, `low_thickness_pressure`, the stability's 700 hPa and its θ reference 1000 hPa × s; `freeze_dry_q`, `water_max` ÷ s; LTS − [N(T_s, p₀) − N(T_s, 1 bar)]; s = p₀ / 1 bar | values unchanged, now read as "value at 1 bar" | **Not tuning: no knob value changed, on any planet.** Physics rule (same T, RH and σ give the same low cloud at any surface pressure; the stability measured against the moist adiabat, Wood & Bretherton 2006 eqs. 3–5). At p₀ = 1e5 Pa bitwise as before. |

## Dynamical core (Part I; frozen regression base)

| Parameter | Config key | Default | Range | Status | Source |
|---|---|---|---|---|---|
| Hyperdiffusion order p (∇²ᵖ) | `[diffusion] order` | 4 | 2–4 | fixed | SPEC.md §4.5 |
| Hyperdiffusion time τ_h at ℓ = M | `[diffusion] tau` | 2.4 h (T42) | — | fixed per resolution | SPEC.md §4.5; HS94 practice |
| Temperature diffusion surface | `[diffusion] temperature` | "sigma" (Earth and world cases from 2026-12-03, `testworld_t21` from 2026-12-05: "pressure") | sigma / pressure | option | SPEC.md §9.8; reference profile U.S. Standard Atmosphere 1976 |
| RAW filter ν | `[time_filter] nu` | 0.1 | — | fixed | Williams (2009) |
| RAW filter α | `[time_filter] alpha` | 0.53 | — | fixed | Williams (2009) |
| Reference temperature T̄ | (code) | 300 K | ≥ warmest typical T | fixed | SPEC.md §5.2 |
| Dry-mass fixer | `mass_fixer` | true | — | fixed | prototype (M4) |
| Orography spectral filter, damping at ℓ = M | `[surface] orography_filter` | 0.1 | — | proto | prototype (M9) |

## Idealized bundles (frozen regression physics; never tuned)

| Parameter | Key in `[forcing]` | Default | Source |
|---|---|---|---|
| HS ΔT_y, Δθ_z, T_surface, T_min | `delta_ty`, `delta_theta_z`, `t_surface`, `t_min` | 60 K, 10 K, 315 K, 200 K | Held & Suarez (1994) |
| HS k_f, k_a, k_s, σ_b | `tau_friction`, `tau_free`, `tau_surface`, `sigma_b` | 1 d, 40 d, 4 d, 0.7 | Held & Suarez (1994) |
| Tidally locked T_night, ΔT_d | `t_night`, `delta_td` | 250 K, 70 K | SPEC.md §8 M5 (own definition) |
| TJ16 T_surface, ΔT_y | `t_surface`, `delta_ty` | 294 K, 65 K | Thatcher & Jablonowski (2016) eqs. 18–20 |
| TJ16 C_H = C_E | `c_h`, `c_e` | 0.0044 | TJ16 eqs. 7–12 |
| TJ16 SST ΔT, T_min, Δφ | `sst_delta`, `sst_min`, `sst_width` | 29 K, 271 K, 26° | TJ16 eq. 6 |
| TJ16 p_pbl, p_strato | `p_pbl`, `p_strato` | 850 hPa, 100 hPa | TJ16 eqs. 15–17 |
| Water L_v, R_v, e₀, T₀ | `[moisture]` overrides | 2.5e6 J kg⁻¹, 461.5 J kg⁻¹ K⁻¹, 610.78 Pa, 273.16 K | TJ16 eqs. 1–5 |

## Prototype world physics (`[forcing] type = "gray_aquaplanet"`; replaced in P1–P4)

| Parameter | Key | Default | Status | Source |
|---|---|---|---|---|
| Gray LW optical depth, equator / pole | `tau_eq`, `tau_pole` | 6, 1.5 | proto | Frierson, Held & Zurita-Gotor (2006) |
| Gray LW linear fraction f_l | `f_linear` | 0.1 | proto | Frierson et al. (2006) |
| LW optical depth per kg m⁻² vapour | `tau_q` | 0 | proto | Byrne & O'Gorman (2013) form, off |
| SW absorption optical depth τ_sw (∝ σ²) | `tau_sw` | 0.22 | proto | O'Gorman & Schneider (2008) |
| SW reflectance at the top (cloud stand-in until P4) | `reflectance` | 0 (worlds: 0.23) | interim | Trenberth et al. (2009): 79 of 341.3 W m⁻² |
| Surface albedo (gray) | `albedo` | 0.3 | proto | Frierson et al. (2006) |
| SBM relaxation time τ | `tau_convection` | 2 h | knob (P1/P5) | Frierson (2007) |
| SBM reference RH | `rh_convection` | 0.7 | knob (P1/P5) | Frierson (2007) |
| Clouds RH_c, SW reflect, LW τ | `cloud_rh_crit`, `cloud_sw_reflect`, `cloud_lw_tau` | 0.8, 0.25, 3 | proto (experimental) | none (untuned); replaced in P4 |

## Surface (`[surface]`, P2; SPEC.md §9.4.5–9.4.6)

The prototype's single-layer land (2e5 J m⁻² K⁻¹, albedo 0.3) and the ice–albedo
temperature switch (0.6 below 271.15 / 273.15 K) were removed in P2. `[surface.land]
heat_capacity` still selects one layer of that heat capacity (P1 single-column stability
tests only).

| Parameter | Key | Default | Range | Status | Source |
|---|---|---|---|---|---|
| Mixed-layer depth | `[surface.ocean] mixed_layer_depth` | 20 m | 10–50 | knob (P6: 50 m) | common slab choice |
| Prescribed ocean heat transport Q₀ | `[surface.ocean] heat_transport` | 0 (worlds: 50 W m⁻²) | 0–60 | knob | Merlis et al. (2013) form, φ₀ = 16° |
| Ocean horizontal diffusivity | `[surface.ocean] diffusivity` | 0 (off) | — | fixed (25 000 m² s⁻¹ for 50 m) | Codron (2012) §2.4 |
| Ekman drag ε, return coefficient α, return cell | `ekman_epsilon`, `ekman_alpha`, `ekman_return` | 1e-5 s⁻¹, 2/3, "source" | — | fixed | Codron (2012) §5.1, eq. (4), §2.4 |
| Ocean albedo (both bands) | `[surface.ocean] albedo` | 0.06 | — | knob | SPEC.md §9.4.6 starting value |
| Bare-land albedo vis / NIR | `[surface.land] albedo` (broadband) | 0.15 / 0.30 | — | knob | SPEC.md §9.4.6 starting values (no paper) |
| Soil volumetric heat capacity, conductivity | `soil_heat_capacity`, `soil_conductivity` | 2.0e6 J m⁻³ K⁻¹, 1.0 W m⁻¹ K⁻¹ | — | knob | SPEC.md §9.4.5 |
| Soil layers | (code) | 5, d₁ = 0.25 √(2κ/ω_day) ∈ [0.01, 0.2] m, ×3 per layer | — | fixed | SPEC.md §9.4.5 |
| Bucket capacity | `[surface.land] bucket_capacity` | 150 kg m⁻² | — | knob | Manabe (1969) |
| β = min(1, W/(0.75 W_max)) | (code) | — | — | fixed | Manabe (1969) |
| Initial bucket fill | `initial_bucket` | 0.75 | — | proto | — |
| Snow cover scale S_c (land) | `snow_cover_scale` | 8.8 kg m⁻² | 8.8–31.8 | knob | ISBA (Douville et al. 1995, via Essery 2007), BATS (Niu & Yang 2007 eq. 2); 2026-12-03 |
| Snow cap | `snow_cap` | 5000 kg m⁻² | — | fixed | SPEC.md §9.4.5 |
| Dry snow albedo vis / NIR | (code) | 0.96 / 0.68 | — | knob | CAM6 Scientific Guide §8.3 |
| Melting snow: loss per K above −1 °C | (code) | 0.10 / 0.15 | — | knob | CAM6 §8.3 |
| Bare sea ice albedo vis / NIR; melt loss per K | (code) | 0.73 / 0.33; 0.075 / 0.075 | — | knob | CAM6 §8.3 |
| Snow cover on ice h_s/(h_s + 0.02 m) | (code) | S/(S + 6.6 kg m⁻²) | — | fixed | CAM6 §8.3 eq. 7, ρ_s = 330 |
| Band weights | (code) | Planck fraction below 0.7 µm at T_eff (Sun 0.49) | — | fixed | — |
| Sea-water freezing point | `[surface.sea_ice] freezing_point` | 271.35 K | — | fixed | SPEC.md §9.4.5; CAM6 −1.8 °C |
| Ice, snow conductivity | (code) | 2.034, 0.31 W m⁻¹ K⁻¹ | — | fixed | CAM6 §8.2 table |
| Ice, snow density | (code) | 917, 330 kg m⁻³ | — | fixed | CAM6 §8.2 table |
| Snow on prescribed sea ice, maximum depth | `[surface.ocean] snow_on_ice` | 0 m (off) | 0 or 0.5 m | **Earth-case setting 0.5** (frozen 2026-12-11, question 30: P5 gate cases; prescribed ice only) | CAM 3.0, Collins et al. (2004) TN-464 §6.1 (2026-12-08) |
| Ocean saturation factor (salinity), q_s = factor × q_sat | `[surface.ocean] salinity` | 1 (off) | (0.9, 1] | **Earth-case setting 0.98** (frozen 2026-12-11, question 30: P5 gate cases, P6a Earth slab cases; a planet property) | IFS Cy41r2 Part IV eq. 8.161; Sverdrup (1942) (2026-12-09) |
| Latent heat of fusion, T_freeze | (condensable) | 3.34e5 J kg⁻¹, 273.15 K | — | fixed | CAM6 §8.2 table |
| Sea-ice concentration scale h₀ | `[surface.sea_ice] h0` | 0.5 m | 0.2–1 | knob | SPEC.md §9.4.5 |
| Prescribed sea-ice floe thickness, NH / SH (AMIP ocean) | `[surface.ocean] ice_thickness` | 2 m / 1 m | 0.5–3 m | knob (P5) | CICE prescribed-ice mode (CICE documentation for CESM 1.0, Hunke & Lipscomb); the CAM6 Scientific Guide §8 gives 2 m / 0.5 m |
| Sea-ice thickness cap | `max_thickness` | 50 m | — | fixed | SPEC.md §9.4.5 |
| Ice fraction ramp of condensate | (condensable `ice_ramp`) | 20 K below T_freeze | 10–40 | knob | SPEC.md §9.4.4 |
| Saturation curve of every scheme | `[moisture] saturation` | **"ifs_mixed"** for water in the world physics (since 2026-12-11; "liquid", TJ16 eq. 1, when the curve is overridden and always in the TJ16 bundle) | "liquid", "ifs_mixed" | **frozen default** (question 30, ruling 3) | IFS Cy41r2 Part IV eqs. 7.4–7.6, 7.90 (2026-12-08) |

## Orbit defaults (become derived quantities in config schema v2, P0)

| Parameter | Key | Default | Source |
|---|---|---|---|
| Year | `[orbit] year` | 365.25 d | Earth |
| Obliquity, perihelion longitude | `obliquity`, `perihelion_longitude` | 23.44°, 282.9° | Earth |
| Instellation | `instellation` | 1361 W m⁻² | Kopp & Lean (2011) |

## Phase 2 knobs

Added here with their defaults and sources as each scheme is implemented (SPEC.md §9.4,
marked **[knob]** there).

### Surface exchange and boundary layer (P1, `[boundary_layer] scheme = "kprofile"`)

| Parameter | Key | Default | Range | Status | Source |
|---|---|---|---|---|---|
| Gustiness w_g | `gustiness` | 1 m s⁻¹ | 0–3 | knob | SPEC.md §9.4.2 |
| Charnock constant α | `charnock` | 0.018 | 0.011–0.035 | knob | SPEC.md §9.4.2 (common NWP value) |
| Minimum ocean roughness | `z0_ocean_min` | 1.5e-5 m | — | knob | SPEC.md §9.4.2 |
| Land roughness (no map) | `z0_land` | 0.1 m | 0.01–1 | knob | SPEC.md §9.4.2 |
| Sea-ice and snow roughness | `z0_ice` | 1e-3 m | — | knob | SPEC.md §9.4.2 |
| z₀h / z₀m over land and ice | `z0h_ratio` | 0.1 | 0.01–1 | knob | SPEC.md §9.4.2 |
| Gust factors (unstable, stable) | `gust_unstable`, `gust_stable` | 3, 1 | — | knob (P8 calibrates) | SPEC.md §9.4.2 placeholder |
| Critical Richardson number Ri_c | `ri_crit` | 1 | 0.25–1 | knob | Frierson et al. (2006) Table 1 |
| Surface-layer fraction f_b | `surface_layer_fraction` | 0.1 | — | fixed | Frierson et al. (2006) Table 1 |
| Background diffusivity above h | `background_k` | 0 m² s⁻¹ | 0–1 | knob | SPEC.md §9.4.3; 0 as in Frierson et al. (2006) |
| Frictional heating | `frictional_heating` | true | — | fixed | SPEC.md §9.4.3 |
| von Kármán κ | (code) | 0.4 | — | fixed | SPEC.md §9.4.2 |
| Louis b, b′, C*_m, C*_h | (code) | 9.4, 4.7, 7.4, 5.3 | — | fixed | Louis (1979) eqs. 14–15, 20 |
| Businger γ_m, γ_h, β, R (2 m/10 m diagnostics) | (code) | 15, 9, 4.7, 0.74 | — | fixed | Businger et al. (1971) via Louis (1979) eqs. 6–9 |

### Dynamics (P1, `[dynamics]`)

| Parameter | Key | Default | Range | Status | Source |
|---|---|---|---|---|---|
| Hyperdiffusion energy fixer | `energy_fixer` | false (worlds: true) | — | fixed | SPEC.md §9.4.3 |
| Sponge on/off | `sponge.enabled` | false (Earth and world cases from 2026-12-03, `testworld_t21` from 2026-12-05: true) | — | decision rule §9.8 | SPEC.md §9.4.3 |
| Sponge bottom σ | `sponge.sigma_top` | 0.02 | — | knob | SPEC.md §9.4.3 |
| Sponge time at the top level | `sponge.tau` | 1 day | — | knob | SPEC.md §9.4.3 |
| Abort after consecutive steps with spectral Courant number > 1.0 | `courant_abort` | 24 (0 = off) | — | safeguard (not a knob) | owner decision 2026-12-04; `primitive/health.rs` |
| Tracer transport | `tracer_transport` | `"spectral"` (moist worlds and APE: `"semi_lagrangian"`) | — | decision rule §9.8 (fired in P1) | SPEC.md §9.8 |
| SL midpoint iterations | (code) | 3 | — | fixed | Ritchie (1987) |
| SL interpolation | (code) | cubic Lagrange 4×4, clipped to the 2×2 range | — | fixed | Bermejo & Staniforth (1992) |
| SL vertical Courant number per sub-step | (code) | 0.5 | — | fixed | numerical (MUSCL, van Leer limiter) |
| Time filter of grid-point tracers | (code) | Robert–Asselin, ν as `[time_filter]`, α = 1 | — | fixed | positivity (all weights ≥ 0) |

### Convection (P1)

| Parameter | Key | Default | Status | Source |
|---|---|---|---|---|
| Dry adjustment | `[convection] scheme = "dry"` or with `"sbm"` | on | fixed | SPEC.md §9.4.3 |
| SBM τ, RH_ref | `[convection] tau`, `rh_ref` | 2 h, 0.7 | knob (P5); `rh_ref` range 0.5–0.8 (owner, 2026-12-01: the values Frierson 2007 §4b tested) | Frierson (2007) |
| SBM boundary-layer humidity trigger RH_cnv: deep convection only where the layer-mean RH of σ ≥ 0.9 and of 0.77 ≤ σ < 0.9 exceeds it | `[convection] bl_trigger_rh` | 0.85 (P5 frozen 2026-12-03; before: 0, off) | knob 0.80–0.90 when on (screen only; not adopted) | SPEEDY v41 description (Molteni & Kucharski, ICTP), appendix B.2 eq. 8, RH_cnv = 0.9 (its PBL σ 0.9–1 and the layer σ 0.77–0.9); range lower end from ICOADS winter near-surface ocean RH 0.80–0.82 at 40–60°; owner decision 2026-11-26 |
| SBM deep convection only where P_T > 0 as well as P_q > 0 | `[convection] deep_requires_pt` | true (P5 frozen 2026-12-03; before: false, the P1 behaviour) | option (published form) | Frierson (2007, J. Atmos. Sci. 64, 1959–1976) §2a after eq. 4 and §2b: "both P_T and P_q are positive" |
| SBM: convection leaves the lowest N levels unchanged | `[convection] keep_lowest` | 0 | diagnostic switch (not a knob, no published source; only in diagnostic runs; needs `shallow = "none"`) | P4 question 13, owner decision after the diagnosis (2026-11-26), step 3c |
| Moisture-budget probes of the levels σ ≥ value (diagnostic output, change nothing) | `[convection] budget_sigma` | absent (no probes) | diagnostic | `physics/budget.rs`, same decision, step 2 |
| SBM shallow convection | `[convection] shallow` | "none" (options "shallower", "qref") | fixed (published options; off by owner decision 2026-11-22, SPEC.md §9.4.4 gap open) | Frierson (2007) §2c: "shallower" eqs. 7–9 (the paper's control), "qref" eqs. 10–15 |

### Radiation (P3, `[radiation] scheme = "semigray"`; SPEC.md §9.4.1)

Fitted values from `tools/calibrate_radiation.py` (2026-11-17); residuals in
`docs/radiation/calibration.md`. Refit only with that tool (against RRTMG), never on a
climate target.

| Parameter | Key | Default | Range | Status | Source |
|---|---|---|---|---|---|
| Visible / near-IR edge | `vis_edge` | 0.75 µm | — | fixed | SPEC.md §9.4.1 |
| Share of the near-IR flux in `nir_weak` | `nir_weak_share` | 0.718 | 0.05–0.95 | fitted | RRTMG fit |
| Rayleigh column τ (vis, nir_weak, nir_strong) | `rayleigh` | 0.187, 0, 0.02 | near-IR ≤ 0.02 | fitted | RRTMG fit (near-IR bounded by the physical value, τ_R ≈ 0.008 at 1 µm) |
| Well-mixed near-IR absorption (weak, strong) | `dry_abs` | 0, 0.406 | — | fitted | RRTMG fit (O₂, CO₂, CH₄; not in SPEC.md) |
| Vapour mass absorption (weak, strong) | `k_wv` | 0.00246, 0.238 m² kg⁻¹ | — | fitted | RRTMG fit |
| Vapour/dry SW pressure exponent | `wv_n` | 0.372 | 0–2 | fitted | RRTMG fit |
| Ozone column τ, centre, width | `ozone_tau`, `ozone_p`, `ozone_width` | 0 (off), 1000 Pa, 1 | — | fitted (Earth: 0.02425, 6430 Pa) | RRTMG fit with climlab's ozone profile |
| Longwave ozone, window band (vertical column τ, placed by `ozone_p`, `ozone_width`) | `lw_ozone_tau` | 0 (off) | ≥ 0 | proposal (Earth fit 0.0438 with the P3 base knobs; not set in any case) | RRTMG with − without ozone on T42 gate A columns, `tools/calibrate_lw_ozone.py` (2026-12-07) |
| Own placement of the longwave ozone term: centre pressure, ln-p width | `lw_ozone_p`, `lw_ozone_width` | absent (= `ozone_p`, `ozone_width`) | > 0 | offline fit only (7110 Pa, 0.80 jointly with τ 0.0422; not set in any case) | `tools/fit_lw_ozone_profile.py` against RRTMG ozone OLR effect and LW heating (2026-12-08, question 25) |
| Stratospheric CO₂ term: l [cm⁻¹], κ₀ [m² kg⁻¹], broadening floor p_D [Pa] (three gray sub-bands at (0, 1, 2.5, 4.5) l) | `lw_co2_strat` | absent (off) | l (0, 10.4], κ₀ ≥ 0, p_D ≥ 0 | offline fit only (κ₀ at its lower bound in every fit; not set in any case) | Jeevanjee, Seeley, Paynter & Fueglistaler (2021), eqs. 1–2, Table 1; p_D added 2026-12-09 (question 26) |
| Two-part ozone band, 980–1080 cm⁻¹: core share f, τ_core, τ_wing | `lw_ozone_band` | absent (off) | f [0, 1], τ ≥ 0 | offline fit only (0.110, 12.45, 0.272 with the B base; not set in any case) | RRTMG LW band 7 limits (climlab); fit to RRTMG ozone OLR effect and heating, `tools/fit_lw_package.py ozone` (2026-12-09) |
| Earth aerosol: τ, ω, g per band group (vis, near-IR); window absorption τ; profile exponent m (dτ/dσ ∝ σ^m) | `aerosol_tau`, `aerosol_ssa`, `aerosol_g`, `aerosol_lw_tau`, `aerosol_exp` | τ 0 (off); m 3.19 | — (published values) | option (not adopted) | MACv2, Kinne (2019) Tellus B 71; global annual means, `tools/macv2_aerosol.py` (2026-12-09) |
| LW rest band, weak part a, b, c, d | `lw_rest` | 0.533, 24.6, 518, 0 | — | fitted | RRTMG fit; Geen et al. (2016) form |
| LW rest band, strong part a, b, c, d | `lw_rest_strong` | 7.84, 30.9, 1.93e4, 3.84 | — | fitted | RRTMG fit (pseudo-band split, not in SPEC.md) |
| Strong share of the rest band | `lw_strong_share` | 0.427 | 0–0.95 | fitted | RRTMG fit |
| LW window a_w, b_w, c_w, d_w | `lw_window` | 0, 346, 2047, 0.0659 | — | fitted | RRTMG fit; Geen et al. (2016) form |
| Window edges | (code) | 8–14 µm | — | fixed | Geen et al. (2016) |
| LW line pressure exponent n, p_ref | `lw_n`, `lw_p_ref` | 0.453, 1e5 Pa | 0–2 | fitted | RRTMG fit (SPEC.md §9.4.1 knob n) |
| LW window-band pressure exponent | `lw_n_window` | absent (= `lw_n`) | 0–2 | offline fit only (0.338 P3 weights, 0.331 s 0.25; not set in any case) | `tools/calibrate_radiation.py --window-n` (2026-12-08) |
| CO₂ pressure exponent, curvature κ | `lw_n_co2`, `lw_co2_curvature` | 0, 0.224 | — | fitted | RRTMG fit |
| Diffusivity factor | (code) | 1.66 | — | fixed | SPEC.md §9.4.1 |
| Shortwave form; star-following table (terms: albedo band, Rayleigh τ, k_wv, dry τ; weights per RRTMG band) | `sw_form`, `sw_terms`, `sw_term_weights` | **"star_bands"** (since 2026-12-18, question 56; before: "two_term") | "two_term", "star_bands" | option, default (12 fitted terms compiled in, `star_bands_table.rs`) | RRTMG_SW per band, `tools/fit_sw_star_bands.py` (2026-12-16, question 43; refitted 2026-12-17, question 56) |
| Separate near-IR cloud bands (Slingo 1989 / Ebert & Curry 1992 bands per gas term) | `cloud_nir_bands` | **"separate"** (since 2026-12-18, question 56; before: "combined") | "combined", "separate" | option, default (no fitted constant) | question 44 repair (2026-12-16, questions 43, 46, 47) |
| Star spectrum (shape only; instellation from luminosity and orbit) | `[star] spectrum` | none: blackbody at T_eff | a file of bins (lower, upper edge µm, irradiance per µm) reaching 0.2–12.2 µm | input (not tuned; the Sun's file not adopted: pass rule failed 2026-12-16) | `cases/data/spectra/sun_tsis1_hsrs.txt`, TSIS-1 HSRS (Coddington et al. 2021, 2023) |
| Two-stream method | (code) | δ-scaled PIFM | — | fixed | Joseph et al. (1976); Zdunkowski et al. (1980); RRTMG_SW default |
| Smallest cos zenith of the beam | (code) | 0.05 | — | fixed | as the gray scheme |
| Calling interval (SW per unit flux rescaled by S·μ₀, LW held) | `interval` | "0" (every physics step) | e.g. "1h" | option (unused; cost 27.8 ≤ 30 min/yr) | IFS Cy28r1 Part IV ch. 2; owner decision 2026-12-04 |
| Top reflectance (cloud stand-in) / forced planetary albedo | `reflectance`, `planetary_albedo` | 0 / none | — | case setting | P3 acceptance 3; replaced by P4 clouds |

### Clouds (P4, `[clouds] scheme = "diagnostic"`; SPEC.md §9.4.7)

Tunable in P4 on Earth targets only (the Earth-like aquaplanet and Earth AMIP). Optics
constants are published values, not tuned.

| Parameter | Key | Default | Range | Status | Source |
|---|---|---|---|---|---|
| Critical RH near the surface / aloft | `rh_crit_surface`, `rh_crit_upper` | **0.9473738955755964, 0.8761819654197203** (x81, 2026-12-18, question 56; P5 frozen 2026-12-03: 0.8236, 0.7941; P4: 0.95, 0.9) | 0.75–0.95 (SPEC) | knob (P4) | SPEC.md §9.4.7; profile shape after ECHAM (Lohmann & Roeckner 1996, not checked) |
| RH_c profile exponent n (RH_c = u + (s − u) e^{1 − σ^−n}) | `rh_crit_exponent` | 4 | 1–8 | knob (P4) | as above |
| Convective cover b, cap (c = min(cap, b ln(1 + P/1 mm day⁻¹))) | `conv_coef`, `conv_max` | **0.18579130170456581, 0.5243114218124721** (x81, 2026-12-18; P5: 0.1619, 0.4404; P4: 0.125, 0.8) | 0.05–0.25, 0.3–0.8 | knob (P4) | form after Slingo (1987) |
| In-cloud water β (fraction of q_sat), cap | `water_ratio`, `water_max` | **0.04057426202681413, 1.1013853443072603e-4** kg/kg (x81, 2026-12-18; P5 frozen 2026-12-03: 0.0233, 1.1655e-4; P4: 0.03, 5e-4; the cap is the value at 1 bar, ÷ p₀ / 1 bar since 2026-12-17) | 0.005–0.05, 1e-4–1e-3 (lower bound 2e-4 until 2026-11-24, see the change log) | knob (P4) | SPEC.md §9.4.7; lower bound: Cloud_cci water path (owner rule of 2026-11-24) |
| No clouds above σ | `sigma_min` | 0.1 | — | fixed | stratosphere |
| Freeze-dry: q scale, minimum factor, pressure bound (applies at p ≥ bound, to the RH cloud only) | `freeze_dry_q`, `freeze_dry_min`, `freeze_dry_pressure` | 3e-3 kg/kg, 0.15, 75 000 Pa (q and pressure at 1 bar: ÷ and × p₀ / 1 bar since 2026-12-17) | — | fixed (published) | Vavrus & Waliser (2008) via NCAR CAM `cloud_fraction.F90` (`cldfrc`, low-cloud block); bound = CAM4 `premib` 750 hPa (`namelist_defaults_cam.xml`); corrected 2026-11-26 (change log) |
| Effective radius liquid / ice | `r_liquid`, `r_ice` | 10, 30 µm | fit ranges 4.2–16, 13–130 µm | knob (P4) | SPEC.md §9.4.7 |
| Liquid LW absorption (vertical) | `k_lw_liquid` | 0.090361 m² g⁻¹ | — | knob (P4) | NCAR CAM (×1.66 = 0.150; SPEC.md ≈ 0.14) |
| Ice LW absorption | (code) | 0.005 + 1/r_e m² g⁻¹ | — | fixed | NCAR CAM / Ebert & Curry (1992) |
| SW optics liquid / ice | (code) | Slingo (1989) / Ebert & Curry (1992), 4 bands; near-IR bands combined by the star's flux | — | fixed | coefficients via the NCAR CAM source (papers paywalled) |
| Convective / stratiform split of the cloud radiative effect (diagnostic output, extra radiation calls, changes nothing) | `cre_split`, `cre_split_low_sigma` | false, 0 | — | diagnostic (on in the P5 gates) | P4 question 13 (b), 2026-11-22 |
| Low-cloud treatment | `low_cloud` | "slingo_lts" (P5 frozen 2026-12-03; before: "rh") | "rh", "slingo_lts" ("slingo" removed 2026-12-07) | option (P4 q13 (iv)) | "slingo_lts": the Sundqvist RH cloud under Slingo (1987, QJRMS 113, 899–927) §2c eq. (7) gate + the stability stratus below (owner decision (vi)/(A), 2026-11-23) |
| σ at and below which the eq. (7) gate applies ("slingo_lts") | `low_sigma` | 0.8 | 0.75–0.85 | knob (P4) | Slingo (1987) Fig. 1, low/middle boundary at about 800 mb (read from the figure) |
| ω of full RH low cloud, eq. (7) ("slingo_lts") | `low_omega` | 0.1 Pa s⁻¹ | — | fixed (published) | Slingo (1987) eq. (7): zero for ω ≥ 0, linear to ω = −0.1 Pa s⁻¹ |
| Stratus placement: most stable level pair below ("slingo_lts") | `inv_pressure` | 75000 Pa (at 1 bar; × p₀ / 1 bar since 2026-12-17) | — | fixed (published) | CAM `premib` for CAM4 physics (750 hPa); Slingo (1987) eq. (8): "the most stable layer below 750 mb" |
| Stratus from lower-tropospheric stability, strat = min(1, max(0, f_ocn (a·LTS + b))), LTS = θ(700 hPa, T interpolated in ln p) − θ_s, open ocean only ("slingo_lts") | `lts_slope`, `lts_intercept` | 0.057 K⁻¹, **−0.5976315328184689** (intercept x81, 2026-12-18; P5 frozen 2026-12-03: −0.3655; published −0.5573) | 0.040–0.075 K⁻¹, −0.75 to −0.35 (my ranges: ±30 % of the slope, ±35 % of the intercept, about the scatter of published LTS regressions; not from a source); `lts_slope = 0` = gate only (diagnostic) | knob (P4); defaults published | Klein & Hartmann (1993, J. Climate 6, 1587–1606) as coded in CAM (`cloud_fraction.F90`, tag cam_cesm2_2_rel, fetched 2026-11-23) and quoted on the CESM forum; the 1993 paper and the CAM3 note NOT read. CAM's −0.125 K/hPa trigger omitted (owner decision (A), 2026-11-23): L26 does not resolve layer inversions |
| Physical thickness H of low stratiform cloud: each deck of adjacent layers with p > bound and stratiform fraction > 0 keeps min(1, H / D) of its stratiform water, D = Σ Δz | `low_thickness`, `low_thickness_pressure` | 320 m (P5 frozen 2026-12-03, column convective cloud; off for "anvil", where it is not implemented; before: 0, off), 68 000 Pa (at 1 bar; × p₀ / 1 bar since 2026-12-17) | — (fixed when on: 320 m; the source's range 200–500 m is recorded, not a tuning range) | fixed (published) | Wood (2012) p. 2378: field-study median 320 m (Fig. 5b), majority 200–500 m; bound = the ISCCP / CALIPSO-GOCCP low-cloud class (p > 680 hPa) |

## World generator, fine relief (P10 G2, `crates/toyclim-terrain/src/relief/`)

Calibrated on Earth only (ETOPO5, CRUST1.0); nothing is fitted on a generated world (owner's ruling 4 of
question 120). **fixed** = paper, **earth** = measured on Earth with a named statistic, **choice** =
numerical choice of mine with its reason.

| constant | value | status | source / statistic | date |
|---|---|---|---|---|
| raster `RELAX` | 0.25 | fixed | Tobler (1979) under-relaxation | 2026-12-18 |
| raster `bound` | 0 | owner | ruling 1 of question 120 | 2026-12-18 |
| `BETA_LAND`, `BETA_SEA` | 3.26, 3.17 | earth | slope of the radially averaged 2-D power density of ETOPO5 (5′) over 56–470 km, 128² isotropic patches with ≥ 90 % land / sea (`tools/g2_etopo_spectrum.py etopo`); the same method on ETOPO box-averaged to 0.25° gives 3.44 / 3.40 (the box average steepens the short end), and that is what a 0.25° relief is compared with | 2026-12-18 |
| amplitude table `EARTH_CONTINENTAL`, `EARTH_OCEANIC` | 160–480 m on land, 260–760 m on the sea floor (21 + 14 bins) | earth | RMS of ETOPO at 0.25° minus its own step-a raster (level 5), by the raster's height in 500 m bins, crust type from CRUST1.0 (oceanic: A1 A0 B- V1 Y3), bins with ≥ 2 × 10⁻⁴ of the sphere (`toyclim world earth-moment`, `worlds/earth_l5/amplitude.json`) | 2026-12-18 |
| noise normalisation | RMS inside the cells = 1 | choice | the unit noise is normalised in the statistic of the table (its own region means removed first), so no gain is fitted: Earth's moment through step b then has 1.05 (continental) and 1.03 (oceanic) times ETOPO's RMS inside the cells, area-weighted (bins 0.81–1.26) | 2026-12-18 |
| octaves | lattice 2 × cell spacing down to 1 pixel | choice | gradient noise of lattice L has its power at wavelengths L–2L; with the last lattice at 2 px the 56–90 km band lacked power (β 4.2 on Earth's run), with 1 px β is 3.37 / 3.48 against ETOPO's 3.40 / 3.44 at 0.25° | 2026-12-18 |
| `SMOOTH_PASSES`, `SMOOTH_TOLERANCE` | 60, 0.01 m | choice | linear spreading of the per-cell mean correction until the largest remainder is below 1 cm (16–19 passes used); only that remainder is a constant per region | 2026-12-18 |
| m/n, n | 0.5, 1 | fixed / choice | Harel et al. (2016) m/n 0.51 ± 0.12; n = 1 my choice (design §4) | 2026-12-18 |
| D (hillslope diffusion) | 4.5 × 10⁻³ m² a⁻¹ | fixed | median of Richardson et al. (2019), Table DR1 | 2026-12-18 |
| `COAST_BETA`, `COAST_AMPLITUDE` (coasts finer than the cells) | **β = 3.75, A = 0.90 cell spacings** (refit 2026-12-20; was A = 0.85) (σ 0.75 cell, taper 2 cells, cap 0.45 × local width ≤ 1 cell over a fan ±60°, smoothed and never above the raw cap: choices / owner) | earth | **statistics named before fitting (owner, 2026-12-19): the indicator spectrum of the continental margin, slope of log10 P over 56–940 km and mean log10 P over 56–200 km** (`tools/g2_coast_stats.py`, patches of g2_etopo_spectrum 15–85 % continental), targets on ETOPO at 0.25°: the −1344 m contour (area above = continental share of Earth's moment 0.3816): **−2.495, 1.512**. Fitted on Earth's level-5 moment (CRUST1.0 type) through the step: grid β 2.5–4 × A 0.2–1.0 and a quadratic surface on the normal-ray cap gave β 3.9, A 0.9 (−2.500 / 1.512); the code review's fixes to the cap changed the method, and the fit was done once more on the final method: (3.9, 0.9) −2.526 / 1.501, (3.7, 0.8) −2.485 / 1.511, (3.8, 0.9) −2.503 / 1.514, (3.7, 0.85) −2.479 / 1.521, **(3.75, 0.85) −2.493 / 1.513**. There the cap acts on 15.8 % of the margin pixels (7.3 % narrow sea, 7.4 % narrow land, 1.0 % the one-cell limit). Check, not fitted: box-counting D of the margin 1.110 (ETOPO 1.074 at 0.25°), of the coastline 1.083 (ETOPO 1.121 at 0.25°, 1.14 at 5′). All runs `docs/figures/P10/g2/coasts_fit_earth.json`. **Refit 2026-12-20** (rulings R1, R2 and R6 of the review of PR #120: the smoothed cap may never exceed the raw one, so the minimum filter's reach became ±3 pixels like the mean's and the cap is min(smoothed, raw); ℓ is chosen again after an undo): at (3.75, 0.85) the level fell to 1.505 (slope −2.496), beyond its last digit, so the fit was done once more on ETOPO, same targets, same statistics, Earth's moment only: (3.75, 0.90) −2.497 / 1.511, (3.75, 0.95) −2.495 / 1.519, (3.85, 0.90) −2.519 / 1.499, (3.85, 0.95) −2.517 / 1.506, (3.95, 0.95) −2.541 / 1.494, (3.95, 1.0) −2.539 / 1.499: **(3.75, 0.90) −2.497 / 1.511**; the cap then acts on 18.5 % of the margin pixels. Never fitted on generated worlds | 2026-12-19, 2026-12-20 |
| **K (stream power), run length T** | **K = 1.5 × 10⁻⁸ a⁻¹** (m = 0.5, n = 1) at **T = 10 Myr**, Δt = 10⁵ a (choice) | earth | **statistic named before fitting (2026-12-18): the concavity θ of the slope–area relation on land (S ∝ A^−θ, least squares in log–log over land pixels with A ≥ 10 pixels and S > 0, S the slope to the receiver on the raw surface), measured the same way on ETOPO at 0.25° (filled, D8; θ = 0.187) and on Earth's level-5 moment through steps a–c.** First fit 2.7 × 10⁻⁹ (θ 0.192); **re-fitted twice the same day** after review fixes changed the relief: lake floors not eroded (θ fell to 0.118; fit 9.3 × 10⁻⁹, θ 0.186), then the incision base at a lake's surface, not its floor (θ fell to 0.155): θ against K: 1.2e-8 0.173; **1.5e-8 0.189**; 1.6e-8 0.193; 2.0e-8 0.212. With the cell means held the steady state does not depend on K (θ → m/n = 0.5), so only K·T is fitted. **Place in Stock & Montgomery (1999)**: converted to their m = 0.4 at A_ref 10⁸–10¹⁰ m² (K₀.₄ = K₀.₅ A_ref^0.1) it is 0.9–1.5 × 10⁻⁷ m^0.2 a⁻¹, 3–5 × below their lowest (Wheeo, granite, 4.4 × 10⁻⁷); it would equal that at T ≈ 2–3 Myr. K acts on 28 km slopes, far below channel slopes, so the comparison is of order only. Checks, not fitted: Hack h 0.590 (ETOPO 0.533), drainage density 0.0051 / km (0.0061), rivers > 1000 km 87 (83) | 2026-12-18 |
| `TEXTURE` (factors on the amplitude table, only with `world remap --centres`, off by default) | **0.528 continental, 0.972 oceanic** (fitted once, 2026-12-30, question 415; replaced by the next row) | earth | **statistic named before fitting (`docs/plans/p10-g2-relief.md` §8f):** mean power at 56–235 km of Earth's map after step b against ETOPO5 at 0.25°, patches of 48 × 48 points ≥ 90 % land (67) or sea (275) in ETOPO. Without texture 0.80 / 0.43 of ETOPO's power, with the table unscaled 1.54 / 1.03, with the factors 1.000 / 0.962 (settled: within 5 %). On land the base alone already has most of the power: its fronts are sharper than today's raster and a gain restores the spread. `tools/g2_tiles_round.py fit` |
| `TEXTURE` (as above; base of round two: noise 0.3 tile, offsets with λ limit 4) | **0.851 continental, 1.162 oceanic** (fitted once, 2026-12-30, question 417; replaced by the next row) | earth | same statistic, same patches. Without texture 0.46 / 0.22 of ETOPO's power, with the table unscaled 1.21 / 0.80, check run with the factors: 1.000 / 0.968 (settled: within 5 %) |
| `TEXTURE` (as above; base of round three: noise 0.4 tile, no means put back, the world's totals held) | **0.912 continental, 1.165 oceanic** (fitted once, 2026-12-30, round three; in the code) | earth | same statistic, same patches; three maps (factors 0, ½, 1). Without texture 0.41 / 0.20 of ETOPO's power, with the table unscaled 1.12 / 0.79, check run with the factors: 1.001 / 0.969 (settled: within 5 %) |
| `TEXTURE` with `--near-sea` (trial, off; `docs/plans/p10-g2-relief.md` §8g: texture near sea level of Earth's measured size, to which the factors don't apply) | **0.970 continental, 1.162 oceanic** (fitted once, 2026-12-30; given on the command line) | earth | same statistic, same patches, three maps. Factors 0: 0.43 / 0.20 of ETOPO's power, 1: 1.04 / 0.79, check run with the factors: 0.999 / 0.975 (settled: within 5 %) |
| `NEAR_SEA` (texture size between −200 and +200 m of the base) | **90, 56, 53, 61, 59, 64 m rms** at −150, −75, −25, 25, 75, 150 m (measured, not fitted, 2026-12-30) | earth | ETOPO5 at 0.25° minus the raster of the cell means, continental crust, only cells that differ from their neighbours, and these among each other, by less than 500 m; `tools/g2_coast_specks.py --amplitude` |
| `plains::CONTINENTAL`, `OCEANIC` (roughness wanted for a regional relief; only with `world remap --centres --plains`, a trial, off; `docs/plans/p10-g2-relief.md` §8h) | **66.8 m, 0.975, 0.910** and **74.7 m, 0.966, 1.138** (value at 300 m, power, spread of the logarithm; fitted once, 2026-12-31, before any map) | earth | six numbers of the roughness (10, 25, 50, 75, 90 %, rms) of ETOPO5 at 0.25° in eight classes of regional relief, places away from the borders between the crusts (2326 and 5472), law or base whichever is larger; misfit 0.134 and 0.167 in the logarithm. Patches: alike by about a third at 230 to 300 km (Earth 0.32, 0.36), cut at ±2; relief kept to 60 to 1469 m, roughness to 878 m. `tools/g2_plains.py --earth` |
| `plains::SEEN` (share of the texture's rms that a circle of 120 km sees) | 0.63 (measured on today's evenly spread texture) → **0.5965** (corrected once, 2026-12-31) | earth | rule fixed before the first map: median of roughness after step b over the expected one on Earth's own map, 4667 places, within 5 % of 1, else one correction by it. First 0.947, after the correction 0.992 (continental 0.953, oceanic 1.005): settled. `tools/g2_plains.py --check` |
| `plains::HEIGHT` (continental law with the height above the world's own sea level, and how far the texture's lows on land are held up; only with `world remap --centres --plains --height`, a trial, off; `docs/plans/p10-g2-relief.md` §8i) | **72.7 m, 1.075, 0.858** (as above), power of height / relief **0.551** about its median 2.302, kept to 0.653 to 5.214; lows **0.556** (fitted once, 2026-12-31, before any seed; not changed after) | earth | the same six numbers of the roughness of ETOPO5 in 19 classes of relief and height / relief, 2326 places; misfit 0.207 in the logarithm, without height 0.299. With other random numbers in the fit: 77.7 m, 1.050, 0.785, 0.507. Lows: share of rough low land under water, ETOPO 0.80 ± 0.10 %; trial script 0.75 % at 0.5 and 0.84 % at 0.6, so 0.556. The program itself gives 0.94 ± 0.10 % (without the lows' rule 1.95 %): within the scatter, not corrected. `tools/g2_plains.py --earth`, `--flooded` |

### Viewer constants: invented storms (display only; `atlas/detail/storms.rs`)

Not model parameters: they shape the invented storms of the viewer, which never go back into the model, a score, a
climate class or a station value. Calibrated once on Earth, the same on every planet, never changed for another
planet (owner, 2026-12-18).

| Constant | Value | Status | Source |
|---|---|---|---|
| `SIZE_FACTOR`: a drawn storm's outer radius = factor × min(PI/\|f\|, (π/2)√(U_β/β)) | **0.62** | calibrated on Earth, derived again on 2026-12-22 with the published radius of largest wind | Chavas & Reed (2019, eq. 12) give the scaling only qualitatively, with no prefactor; the factor makes the median radius of the 12 m/s wind of the drawn storms of `out/p9/t42_explorer` (measured on the drawn surface wind, 1325 of 1472 drawn points reaching 12 m/s) equal Chavas & Emanuel's (2010, GRL 37, doi:10.1029/2010GL044558) measured median r12, 197 km |
| Fade with the warm core; end of the drawn life | smoothstep(0, 0.5 K); 18 h, measured also on the point that ends the gap; a gap of at most 18 h between warm points is drawn across | assumption (owner accepted, 2026-12-18); the gap is TempestExtremes' `--maxgap 2` | Ullrich & Zarzycki (2017, GMD 10, 1069, section 3.1) for the gap; none for the fade |
| `GROW_RATE`, `DECAY_RATE`, `LAND_RATE`: how fast the drawn largest wind moves towards its target | 12, 8 and 20 m/s per day | observed on Earth (an assumption on other planets) | Emanuel (2000, MWR 128, 1139): average intensification and decline over sea, p. 1144; decline of storms limited by landfall, p. 1148 |
| Radius of largest wind | Chavas & Knaff (2022) eqs. 2–4, 7 from the 17.5 m/s radius | published, fitted on North Atlantic storms | *Wea. Forecasting* 37, 563–579, doi:10.1175/WAF-D-21-0103.1, eq. 7 and Table 2 (p. 570), read as published: b 0.699, β_V −0.00618, β_VfR −0.00210 (since 2026-12-22, question 151); eq. 8 (bias adjustment) not used |

Change log:

| Date | Constant | Change | Reason |
|---|---|---|---|
| 2026-12-18 | `SIZE_FACTOR` (new; before, factor 1) | 1 → 0.40 | Owner's ruling on question 116: calibrate on the published median outer radius, 423 km (Chavas & Emanuel 2010). Solved 0.402 on the 1521 drawn points of the tracking fix, kept to two figures (median 421 km). |
| 2026-12-18 | `SIZE_FACTOR` | 0.40 → 0.68 | Owner's ruling replacing the first: **the r0 target was wrong.** Chavas & Emanuel's r0 is not measured; it is their measured r12 carried outward with their own outer-model constants. With the viewer's outer model (CLE15 with Donelan drag, W_cool 2 mm/s) r0 = 423 km gives r12 = 89 km, less than half the measured 197 km, and every storm too small (a 77 m/s storm had a radius of largest wind of 4 km). Recalibrated on the measured median r12: solved 0.683 on the 1372 drawn points of the warm-core drawing, kept to two figures (median 195.9 km). Not chosen with reference to any pressure or count. |
| 2026-12-18 | `SIZE_FACTOR` | 0.68 → **0.69** | The same calibration, measured correctly (code review of the PR): the radius of 12 m/s had been taken from the storm's full-strength profile, also where the drawn storm is faded with its warm core. Measured on the drawn surface wind (the azimuthal mean of the model's tangential wind and the storm's addition as drawn; `storms::drawn_r12`), 0.68 gives a median of 193.4 km over the 1257 of 1372 drawn points that reach 12 m/s, 0.69 gives 197.4 km (solved near 0.689, kept to two figures). Pressures, counts and the wind–pressure check unchanged at the printed precision. |
| 2026-12-18 | `TAU_SEA` 1 day, `TAU_LAND` 12 h (e-folding towards the target) | → `GROW_RATE` 12, `DECAY_RATE` 8, `LAND_RATE` 20 m/s per day (linear) | Owner's ruling 3 at the storm checkpoint (question 134, option b; ruling 4 of step 2 for the land rate): Emanuel's (2000) observed average rates in place of the e-folding, which spun storms up at about 35 m/s per day and held them flat. Not chosen to match any statistic; the strength statistics stay a record (Earth year: reaching 33 m/s 78 % → 53 %, IBTrACS 54 %; lifetime max / PI median 0.69 → 0.59). |
| 2026-12-18 | `SIZE_FACTOR` | 0.69 kept | With Chavas & Knaff's radius of largest wind and the new rates the median r12 is 199 km (target 197): not re-derived (owner, step-2 ruling 2: the target stays r12 = 197 km). |
| 2026-12-22 | Chavas & Knaff's eq. 7: b, β_V, β_VfR | 0.608, −0.00767, −0.00183 → **0.699, −0.00618, −0.00210** | Coordinator's ruling on question 151: the published paper (p. 570) in place of the arXiv preprint. A source correction, not a tuning. |
| 2026-12-22 | `SIZE_FACTOR` | 0.69 → **0.62** | Same ruling: the same procedure, data (`out/p9/t42_explorer`) and target (median r12 197 km) as on 2026-12-18. With the published constants 0.69 gives 229.0 km. Scanned: 0.55 / 0.60 / 0.62 / 0.63 / 0.65 give 164.1 / 186.8 / 195.8 / 200.6 / 210.1 km; solved near 0.622, kept to two figures. Not chosen with reference to any pressure or count. |
