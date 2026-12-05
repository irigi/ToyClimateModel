# Progress log

## READ THIS FIRST — P5 accepted on 2026-12-05; cleanup, then P6a (plan revised 2026-11-12)

**Start at P5.** P4 closed on 2026-12-04 under the owner's ruling of 2026-12-03: criteria 1, 2,
3 and 5 met at the P5 stage-F gate of de09870, row 4 recorded from the equilibrated slab pair
(400 ppm 299.63 K, outside 283–293 K and open with the owner; 2×CO₂ +3.65 K). Any later P5
change must keep P4 criteria 1, 2, 3 and 5 passing in the final gate. The P4 summary is under
"Milestone summaries"; the hand-over to P5 and all P4 entries are in
[docs/progress/P4.md](progress/P4.md).

**P5 is met under the SPEC.md rule** (2026-12-05, entry 2026-12-04/05): gate A (all changes) meets
P4 criteria 1, 2, 3 and 5 and fails one P5 row (NH snow, a ruled limitation); cost 27.8 min per
model year idle. Step 4 is done (P2 land reruns, regress PASS with one new patch, completion-plan
step 6). **Accepted by the owner on 2026-12-05** (decision recorded at the end of that entry):
gate A's settings are final; P6a is authorised, P6b is not; a cleanup comes first (ruling 11).

**The plan is `SPEC.md`.** Part I (M0–M6) is accepted; Part II (§9) is milestones **P0–P11**.
PRs #5–#7 (P1–P3) are merged; #8 (P4, handed over) is ready to merge (the owner merges). P0–P9 are
authorised; P10 and P11 need a go-ahead. The "M7–M11 first steps" are a **prototype** (SPEC.md
§9.1), not accepted results. `scripts/check` runs fmt + clippy + all tests (≈ 1 min in release).
This file holds the status, the milestone summaries, the latest entries and the
open questions. Older entries are archived unchanged in [docs/progress/](progress/); open the
archive only where a summary points to it.

Format per SPEC.md §10 item 10. Newest entry at the bottom.

## Status

| Milestone | State |
|---|---|
| M0 Skeleton | done (CI to be confirmed on first push) |
| M1 Spectral transforms | done |
| M2 Shallow water | done |
| M3 Godot viewer | done 2026-11-08 on the laptop: headless check passes in the owner's double-precision Godot 4.3; globe/map/UI viewer |
| M4 Primitive equations | done (tests 1–3 pass, test 4 recorded at T85) |
| M5 Held–Suarez / tidally locked | done 2026-11-12: HS T42 L20 1200 d meets all jet criteria; tidally locked and rotation sweeps recorded |
| M6 Performance/robustness | budget met on the laptop (1 model year in 290 s on 8 threads); f32 HS: jets OK, hemispheric asymmetry 3.19 m/s > 3 (open question 3) |
| M7–M11 "first steps" (moisture, gray radiation, slab/land, clouds, Python tools) | **prototype**, superseded by Phase 2 (SPEC.md §9.1); numbers in the entries below are history |
| P0 Groundwork (refactor, config v2, regress script, f32 question) | done 2026-11-15 (branch `p0-groundwork`): regress byte-identical, derivations tested, files < 700 lines; f32 asymmetry data for the owner (question 3) |
| P1 Surface exchange, boundary layer, sequential physics, SCM (detail) | 2026-11-16: criteria 1–4, 6, 7 met; APE gate fails only the 35–60° westerlies row at T21, T42 and T63 (open question 6; owner: P2 proceeds, retest after P3/P4); §9.8 tracer-fixer trigger fired (2.3%/day) and was resolved by grid-point semi-Lagrangian humidity transport (T42: 0.12%/day) |
| P2 Land, snow, sea ice, precipitation phase | 2026-11-18 (PR #6): acceptance 1–5 and 7 met (5 after the owner restated G and the sea-ice rule, question 8: G 1.71, perennial ice ≤ 271.37 K); 6 (bistability) open, retest after P4 (question 7); defect 1 diagnosed |
| P3 Radiation (multi-band two-stream, semi-gray) | 2026-11-18 (PR #7): acceptance 1, 2, 3, 5 met (1 and 2 as restated by the owner against RRTMG, question 9); 4: numerically stable, closure and G met, but drifts to a snowball, retest in P4 with clouds (question 10). Earth T21: subtropical jets form, 14 of 19 P5 rows would pass |
| P4 Clouds, Earth-like energy balance | **closed 2026-12-04** (owner ruling of 2026-12-03): 1, 2, 3 (cover 0.674, shape in every year) and 5 met at the P5 gate of de09870; 4: slab 400 ppm 299.63 K (outside 283–293 K, open with the owner), 2×CO₂ +3.65 K, both equilibrated. Summary below; archive [P4.md](progress/P4.md) |
| P5 Earth gate (prescribed ocean) | **accepted 2026-12-05** (owner; met under the SPEC rule; branch `p5-earth-gate`, PR #9): gate A (frozen defaults, S_c 8.8, sponge, pressure-surface T diffusion) T42 1 + 5 years meets P4 criteria 1, 2, 3 (shape in every year) and 5; **P5 rows 18 / 19** (NH snow fails, ruled a limitation); G 1.54; cost 27.8 min per year idle; spectral Courant max 0.838 (years 2–3), never above 1.0. Control gate B (T diffused along σ) also 18 / 19, G 2.00. Run-health record and radiation-interval option (off) added, bitwise neutral. P2 land reruns pass (slab50 not equilibrated after 15 years, question 17); regress PASS (the `testworld_t21` snow patch signed off) |
| P6 Ocean (Ekman, reduced-gravity layer), coupled Earth | P6a authorised 2026-12-05 (after the cleanup); P6b not started |
| P7 Exoplanet gates | not started |
| P8 Local statistics, downscaling, biomes, exports | not started |
| P9 Viewer | not started |
| P10 Procedural terrain | needs go-ahead |
| P11 Extended envelope | needs go-ahead |

## Versions

- Rust 1.97.0 (cloud session), edition 2021.
- `godot` crate 0.5.5. Default features: `api-4-3` (stock single-precision 4.3+, CI).
  Laptop: feature `double` (`api-custom-json` + `double-precision`) against the owner's
  custom build *Godot v4.3.stable.custom_build.77dcf97d8* (`scons precision=double`,
  `~/src/godot-4.3-stable`, `~/.local/bin/godot4`), tested 2026-11-08.
- Laptop toolchain (2026-11-08): Rust 1.96.0, Python 3.12.3 with numpy 2.4, matplotlib 3.10,
  scipy 1.17; i7-11850H, 16 threads.

## Dependencies beyond the SPEC.md §2 allow-list

- Python tools: `netCDF4` and `xarray` (owner approval 2026-11-17), to read the netCDF
  reference data of §9.5.3 for the `earth_amip` scorecard. Installed in the git-ignored
  `.venv/` (`python3 -m venv .venv && .venv/bin/pip install -r tools/requirements.txt`).
  The Rust crates are unaffected.
- Radiation calibration (P3): RRTMG through `climlab` 0.9.2 + `climlab-rrtmg` (MIT), which
  exist only on conda-forge (owner approval 2026-11-17: micromamba environment). micromamba
  2.10.0 in `~/.local/bin`, environment in the git-ignored `.rrtmg/`:
  `micromamba create -p ./.rrtmg -c conda-forge python=3.12 climlab climlab-rrtmg numpy scipy
  matplotlib-base cycler pillow kiwisolver fonttools pyparsing python-dateutil contourpy`.
  Used only by `tools/calibrate_radiation.py`; the model does not depend on it.

---

## Milestone summaries

Accepted milestones, with the rows the owner sent to a retest; numbers copied from the archive.

### M0–M6 (Part I) and the prototype
- M0: CI config present, 13 tests pass (status: CI to be confirmed on first push). M1 tests 1–6
  met: orthonormality T170 ≤ 2.4e-14, round trip ≤ 7.6e-14, wind 3.3e-14, solid body 2.3e-16.
- M2 met: W2 T42 l2 1.1e-9 (< 1e-5), mass 7e-16; W5 T85 energy 3.1e-7; W6 balance 9.6e-14,
  enstrophy drift 2.0e-3, phase 11.28 °/day vs 12.20 (−7.5%); Galewsky 8.1e-3; 14.0 model days/s.
- M3 met: headless exit 0, 9210 steps = 127.9 model days. M4 met: rest max|u| = 0; gravity waves
  ≤ 1.5e-4 off; mass −9.8e-16; JW06 unperturbed 0.141 m/s, day-9 min p_s 940.8 hPa (recorded).
- M5 met (T42 L20 1200 d): jets 33.72 / 32.20 m/s at ±43.3°, σ 0.225; surface −5.66 / +4.31
  m/s; asymmetry 2.13 m/s (< 3); KE trend −1.52 %. Tidally locked and rotation sweeps recorded.
- M6 met: bitwise across threads/restart; 289.6 s per model year on 8 threads (≤ 10 min); f32
  1.31×, asymmetry 3.19 m/s > 3: question 3, owner (2026-11-18) chose (a), accepted as recorded.
- Deviations: W2 with rotated Coriolis (paper wins); JW06 top interface set to 0; global
  dry-mass fixer on by default.
- M7–M11 "first steps" (moisture, gray radiation, slab/land, clouds, tools) are a prototype,
  not accepted work (SPEC §9.1). Laptop-checklist item 5 (HS vs SpeedyWeather/Isca) never done.
- Archive: [docs/progress/M0-M6-prototype.md](progress/M0-M6-prototype.md)

### P0 Groundwork
- Regress: PASS, all 6 cases × {1, 8} threads byte-identical vs pre-P0 0f7d33a (met).
- Derivations met: Earth S = 1361 W m⁻², year 365.256 d (to 1e-4); TRAPPIST-1e (Agol et al.
  2021) year 6.098 d, S = 880 W m⁻² (within 5% of 900); inconsistent overrides rejected.
- Files < 700 lines: met, largest core file 478 lines.
- f32 item (question 3): 2200 d, asymmetry f64 1.52 / 1.79, f32 4.24 / 0.87 m/s; accepted as
  recorded (2026-11-18). Laptop item 2 (W6, Galewsky constants) done, all agree with the code.
- Deviations: typed physics blocks lower to the prototype bundle (inverted in P1); envelope
  enforced by warnings, not refusal; allocations inside prototype schemes left until P1;
  tidally locked case keeps S = 900 W m⁻² with a star L 2% above Agol et al. 2021.
- New question 5 (Courant trigger): owner replaced it (2026-11-18) with |v|_max Δt √(M(M+1)) / a.
- Archive: [docs/progress/P0.md](progress/P0.md)

### P1 Surface exchange, boundary layer, sequential physics, SCM
- 1 SCM conservation: max energy residual 4e-9 W m⁻² (limit 1e-6), water within 1e-9: met.
- 2 stiff land: no 2Δt oscillation over 10 days: met. 3 diurnal: dry land 8.6 K (8–25),
  stable night; 50 m ocean 0.73 K (< 1): met. 4 neutral C_D: 1.44e-3 (1.0e-3–1.6e-3): met.
- 5 APE Control T42 (semi-Lagrangian): easterlies, peak westerlies 5–12 m s⁻¹, P = E (8e-5),
  closure 0.006 W/m², G 1.19 met; westerlies at 35–60° open: −3.69 m/s at 60°.
  T63 −2.55 m/s; P3 retest −6.1 m/s; after P4 (2026-11-21) −4.95 m/s at 62.8°. Question 6
  closed by the owner on 2026-11-23 as a known limitation (question 14).
- 6 HS T21 regression identical: met. 7 viewer advances 1856 steps: met.
- §9.8 tracer-fixer trigger fired (2.29 %/day at T42); fixed by semi-Lagrangian humidity
  transport (0.12 %/day).
- Limitation: eddy-driven circulation 10–15° equatorward of APE models (jet near 32°).
- Deviations: APE cases use tau_sw = 0 (FHZ06); `psl` reduction unverified (written from
  memory); SBM shallow convection not implemented; hyperdiffusion energy fixer on.
- Archive: [docs/progress/P1.md](progress/P1.md)

### P2 Land, snow, sea ice, precipitation phase
- 1 SCM snow/sea-ice conservation: met (status table); numbers not recorded in the archive.
- 2 water budget 7.3e-4 mm/day (≤ 1e-3): met. 3 energy closure 0.11 W/m² (≤ 0.5): met.
- 4 bitwise restart and thread independence: met (`land_world_runs_and_restarts`).
- 5 (restated by the owner, question 8): G 1.71 (≤ 2.0, cells with neighbour mean ≥ 1 mm/day;
  was 2.18); 0 EF cells over ice-free ocean; perennial ice in 2804 cells, `tos` ≤ 271.369 K
  (T_f 271.35 K): met.
- 6 bistability: open, one climate (ice start deglaciates, ice edge 41.5°; no snowball down to
  92 % within 6 years); question 7, retest after P4 (status table: rerun before P6).
- 7 Earth scorecard recorded: 11 of 19 P5 rows would pass at T21 and T42.
- Defect 1: storms vanish only with P1 physics, pointing to (c), sequential physics.
- Limitations: excess sea ice poleward of ~45° (EF 30 %); too-wet subtropics, no subtropical
  jets under gray; NH February snow 30.8 vs 46.3; weaker defect 1 over the Amazon at T42 (G 2.53).
- Archive: [docs/progress/P2.md](progress/P2.md)

### P3 Radiation
- 1 offline tests 1–7: met as restated by the owner (question 9): tests 4 and 6 relative to
  RRTMG (OLR 246.2 vs 251.1 W m⁻², albedo 0.116 vs 0.107).
- 2 calibration: met as restated (question 9: rms over 0.3–1 bar): OLR 2.6–4.9, LW↓ 5.1–9.0,
  SW 7–8 %; maxima recorded (OLR 6.2–11.1, LW↓ 15–18, SW 30 %), 2–3 bar OLR max 23–37.
- 3 SCM RCE 285.20 K (283–293); 2×CO₂ ΔT = +3.95 K (1.5–4.5): met. 5 radiation cost ≈ 21 %
  of a T42 L26 step (< 40 %): met.
- 4 T21 aquaplanet: closure 0.13 W m⁻², G 1.38, numerically stable 20 years, but cools to a
  snowball (275 → 268 K); question 10, owner ruled "stable" = steady climate; P4 retest with
  clouds 286.5 K, trend −0.004 K/yr; closed by the owner on 2026-11-23.
- Earth T21 semigray: subtropical jets form, 14 of 19 P5 rows would pass. Limitations: water
  closure 2.0e-3 mm/day (new defect); monsoon row 1.0 (≥ 3);
  2×CO₂ forcing 4.91 vs 4.12 W m⁻² (later accepted, question 11: +8 % cold / +29 % warm).
- Deviations: PIFM not δ-Eddington; extra semi-gray terms; `every > 1` not implemented; worlds
  gray; RRTMG as reference (Koll & Cronin 2018 inaccessible).
- Archive: [docs/progress/P3.md](progress/P3.md)

### P4 Clouds, Earth-like energy balance (closed 2026-12-04, owner ruling of 2026-12-03)
- Closed on the P5 stage-F gate of de09870 (T42 L26, 1 + 5 years, frozen defaults: cloud set x889,
  `bl_trigger_rh` 0.85, `deep_requires_pt` true): 1 albedo 0.302, OLR 232.7, net TOA +4.81;
  2 SW / LW CRE −52.5 / +26.9; 3 cover 0.674, shape in the 5-year mean and in each of six years;
  5 energy closure 0.30 W m⁻². Any later P5 change must keep 1, 2, 3 and 5 passing.
- 4 (T21 slab aquaplanet, 20 m, 45 years, means of years 41–45, both equilibrated by §9.5.2):
  400 ppm T_s **299.63 K**, outside 283–293 K (withdrawn as a closing condition, 2026-11-25;
  open with the owner); 2×CO₂ warming **+3.65 K** (1.5–6 K). Ice-free at 400 ppm.
- Limitations carried on: tropical net CRE about −39 against CERES −14.4 (structural, P6 risk
  list); mid-latitude low cloud and Southern Ocean cover below CERES; near-surface winter ocean
  RH 0.67–0.70 against 0.80–0.82; semi-gray CO₂ forcing +8 % / +29 %; L26 does not resolve the
  trade inversion; APE westerlies (question 6); warming revisited with the P6 ocean.
- Questions 6, 7, 10, 11 and 12 closed; question 13 stays in the list (tropical net CRE
  accepted as a recorded limit on 2026-12-03, no more cloud tuning).
- Archive: [docs/progress/P4.md](progress/P4.md) (all entries and the hand-over to P5)

## 2026-12-01/02 — P5: owner decision on the joint sweep; step 0, stages A–E (branch `p5-earth-gate`)

**Owner decision on the P5 sweep proposal (2026-12-01; recorded here).** Work on a new branch
from main; CLAUDE.md gets "start at P5".
- **Rulings on the four questions:**
  1. `rh_ref` range 0.5–0.8 (Frierson 2007 §4b), logged in `docs/tuning.md`.
  2. The tolerances E1–E8 and the hard filters are accepted, with the changes below.
  3. Shallow convection is excluded, with no diagnostic run.
  4. The offline cloud screen may stand in for an online one, because stage D confirms online.
- **Changes to the proposal:**
  - **Step 0** (before stage A, no runs): the full `earth_amip` scorecard on existing output.
  - **The P5 rows enter the sweep:**
    - they are computed for every stage B and D run;
    - stage D selects among runs that pass the hard filters, by most P5 rows passed, then the
      lowest J;
    - a P5 row that passes in the base run may not be lost without being named.
  - **Stage A stop replaced:** if (b′) − (a′) > 3 W m⁻² in the tropics, measure offline how much
    is the RH fraction per layer. If the unexplained rest is ≤ 3 W m⁻², record it as a
    structural limitation and continue.
  - **Klein & Hartmann:** read and compare if a PDF is in the repository; otherwise implement on
    CAM's wording.
  - **Stage E** reports the P5 scorecard for each T42 run, next to the shape row.
- **Scope:** run stages A–E. Then stop and report:
  - the candidate, with its P4 criteria and P5 rows at T21 and T42;
  - the shape row with the per-year note;
  - what was lost and gained against r3;
  - the reruns a freeze would need.
- **Stage F** (freeze, P1–P3 reruns, regress references, the gate) needs the owner's go-ahead.
- **Stop earlier if:**
  - no stage D run passes the hard filters;
  - a run is unstable or needs a shorter time step;
  - regress regresses.
- If both T42 candidates fail the shape row, that is not an early stop: finish the stage E
  report and give options.
- **Rules:** ≤ 16 threads; Earth targets only; nothing chosen by the 2×CO₂ warming or an
  aquaplanet temperature; no criterion weakened; SPEC.md not edited; P5 thresholds unchanged
  (question 4).

**A correction to my proposal text (no rule changed).** The proposal's hard filter said "zonal
P correlation ≥ 0.694 (no worse than s1 − 0.01, as in the earlier bars)". The earlier bars were
set on the annual precipitation **map** correlation, which is s1 0.704. The zonal correlation at
T21 is 0.93. `tools/p5_score.py` applies the 0.694 filter to the map correlation, the quantity
the bar was made from. E8 uses the zonal correlation as written.

### Step 0 — P5 rows on existing output (no runs)

`tools/p5_rows.py` (new) runs the `earth_amip` suite of `tools/scorecard.py` unchanged on each
run's climatology window. The T42 runs are 1 + 5 years and the T21 runs year 2. Files:
`out/p5/step0/rows.md` and `rows.json`.

| P5 row | frozen (T42) | r3 (T42) | s1 (T21) | a (T21) |
|---|---|---|---|---|
| global P 2.4–3.4 | ✓ 3.18 | ✓ 3.20 | ✓ 2.92 | ✓ 3.01 |
| zonal P corr ≥ 0.85 | **✗** 0.820 | ✓ 0.857 | ✓ 0.929 | ✓ 0.925 |
| tropical peak 5–9 | ✓ 5.56 at 7° | ✓ 5.72 at 7° | ✓ 5.85 at 8° | ✓ 5.85 at 3° |
| subtropical minima < 2.5 | ✓ 2.18 / 2.17 | ✓ 2.28 / 2.15 | ✓ 2.00 / 1.87 | ✓ 2.04 / 2.01 |
| P map corr ≥ 0.60 | ✓ 0.711 | ✓ 0.722 | ✓ 0.704 | ✓ 0.747 |
| land T2m RMSE ≤ 4.5 K | ✓ 3.70 (bias +2.86) | ✓ 3.88 (bias +3.10) | **✗** 5.50 (bias +4.01) | **✗** 5.17 (bias +3.62) |
| Jul−Jan T2m corr ≥ 0.90 | ✓ 0.963 | ✓ 0.972 | ✓ 0.958 | ✓ 0.961 |
| Jul−Jan amplitude 0.75–1.3 | ✓ 0.946 | ✓ 0.969 | ✓ 0.985 | ✓ 0.983 |
| SLP DJF/JJA corr ≥ 0.60 | ✓ 0.911 / 0.914 | ✓ 0.931 / 0.917 | ✓ 0.800 / 0.892 | ✓ 0.898 / 0.927 |
| jets 200 hPa 30–55 at 25–45° | ✓ 41.3 at 38°, 46.4 at −35° | ✓ 42.5 at 38°, 47.0 at −35° | ✓ 42.1 at 36°, 46.4 at −30° | ✓ 44.5 at 36°, 47.9 at −30° |
| monsoon ≥ 3 | ✓ 16.82 | ✓ 14.29 | ✓ 9.88 | ✓ 7.04 |
| Köppen main ≥ 60 % | ✓ 0.727 | ✓ 0.738 | ✓ 0.728 | ✓ 0.721 |
| named regions | ✓ all | ✓ all | ✓ all | ✓ all |
| diurnal range Sahara / tropical Pacific | ✓ 12.5 / 0.48 | ✓ 12.1 / 0.42 | ✓ 11.6 / 0.35 | ✓ 11.2 / 0.36 |
| NH snow Feb / Aug (Mkm²) | **✗** 24.3 / 1.1 | **✗** 24.6 / 0.8 | **✗** 22.0 / 0.0 | **✗** 23.1 / 0.0 |
| G ≤ 2.0 | ✓ 1.90 | ✓ 1.84 | **✗** 2.24 | **✗** 2.06 |
| energy closure ≤ 0.5 | ✓ 0.31 | ✓ 0.30 | ✓ 0.33 | ✓ 0.32 |
| water closure ≤ 1e-3 | ✓ 4.9e-7 | ✓ 1.2e-6 | ✓ 5.7e-6 | ✓ 3.6e-6 |
| cost ≤ 30 min/yr | **✗** 52.0 | **✗** 59.3 | (22.1) | (15.4) |
| rows passed | 16 / 19 | **17 / 19** | 15 / 18 | 15 / 18 |

- No field is missing: every row could be computed from the existing output, at both
  resolutions.
- The cost row is a T42 row. Its T21 values are only recorded ("record T21 too") and are not
  counted at T21.
- **Failing rows, and whether a sweep knob can move them:**
  - **NH February snow** (22–25 against 35–58 Mkm²; fails in all four runs).
    - Land T2m is +2.9 to +4.0 K warm in the annual mean.
    - A sweep knob can move it only partly. Winter low cloud and `ri_crit` (stable-layer mixing)
      change winter land temperatures, but a 10–13 Mkm² gap is larger than any T21 change seen
      in P4.
    - The snow scheme (`snow_cover_scale`) and the land surface are not sweep knobs. This is
      likely a P5 row that fails after the sweep. It goes to the P5 report with the §9.8 check.
  - **Cost** (52–59 min per model year): not a knob.
    - Both values come from runs on 6 threads, on a machine shared with slab runs; SPEC.md asks
      for 8 threads on an idle machine (P4 placement note).
    - It must be measured properly in stage F before it is judged.
  - **Zonal P correlation, frozen T42 0.820:** r3 already passes (0.857), so cloud and
    convection knobs move it.
  - **T21 only: land T2m RMSE 5.2–5.5 and G 2.06–2.24.** Both pass at T42 in both T42 runs.
    - At T21 they come mostly from resolution: coarse orography and the 5-cell neighbourhood
      of G.
    - `ri_crit` and the convection knobs move the T2m bias and G somewhat. They are reported in
      stages B and D but are not used to rank (the owner's rule counts the rows as measured).

### Stage A — the P5 first items and the level test (T21 Earth AMIP 1 + 1 years, year 2)

**Implementation** (commit 8e44376; binary `out/p5/toyclim_8e44376`):
- **`[clouds] lts_level`:** `"700hpa"` is the new default when `slingo_lts` is on.
  - T is interpolated linearly in ln p to 700 hPa, then θ is taken there. This is Klein &
    Hartmann (1993) eq. (1), read from the copy in `reference/raw/papers/` (notes in
    `docs/papers/klein1993.md`).
  - `"sigma07"` keeps the P4 / CAM "level nearest 700 hPa" form, to reproduce the P4 runs.
  - The lower level stays at the SST, as CAM has it. The paper's lower level is the surface air
    temperature, 0.5–1 K cooler over the decks. That difference is stated in the code and is not
    changed; it is an owner decision (`docs/papers/klein1993.md`).
- **`[clouds] low_thickness_deep`:** `"exempt"` is the default. A low deck whose top layer has
  stratiform cloud directly above it (p ≤ 680 hPa) is the lower part of a deep, frontal cloud,
  so it is not capped. `"cap"` is the P4 form.
- Both act only with `slingo_lts` / `low_thickness` on, which are off by default, so the defaults
  and the regress cases are unchanged.
- **Column tests** (`physics/clouds/tests_p5.rs`):
  - `lts_at_700_hpa_is_independent_of_the_levels`: T linear in ln p gives the exact LTS on L26
    and on L32 to 1e-9, while the P4 form differs by > 0.5 K between the two level sets;
  - `lts_at_700_hpa_needs_the_level_inside_the_column`;
  - `deep_decks_are_exempt_from_the_thickness_cap`: a deep deck keeps its water with "exempt",
    is cut below half with "cap", and a shallow deck is capped the same by both;
  - `p5_config_keys`.
- The P4 `tests_lts.rs` tests now pin `lts_level = "sigma07"`, since they test the CAM form.
  `scripts/check`: OK.

**Runs:** `cases/bench/p5_sweep/a1.toml` and `b1.toml` are run (a) and (b) of 2026-12-01, with
both new defaults active; runs in `out/p5/A/`, 2 × 8 threads, 21 and 24 min. Both rc 0, max
Courant 3.49 / 3.18, no NaN. Scores from `tools/p5_score.py` (new), in `out/p5/A/score.md`.

| run | albedo / OLR / net TOA | SW / LW CRE | cover | 20°S–20°N net CRE | `cl_lts` / LTS (20°S–20°N, land 0) | band error | map / zonal P corr | P5 rows (T21, of 18) |
|---|---|---|---|---|---|---|---|---|
| a (P4) | 0.277 / 233.7 / +12.38 | −43.9 / 27.2 | 0.557 | −26.4 | 0.114 / 10.54 | 8.27 | 0.747 / 0.925 | 15 |
| b (P4, L32) | 0.266 / 234.2 / +15.48 | −40.6 / 27.1 | 0.543 | −19.2 | 0.049 / 8.70 | 6.81 | 0.687 / 0.896 | 16 |
| **a1** | 0.277 / 234.7 / **+11.43** | −44.4 / 26.7 | 0.547 | **−25.8** | 0.095 / 10.00 | 7.45 | 0.745 / 0.934 | 14 |
| **b1** (L32) | 0.278 / 232.9 / +12.82 | −44.8 / 28.2 | 0.560 | **−22.6** | 0.080 / 9.60 | 6.28 | 0.714 / 0.922 | 15 |

- **(b′) − (a′) = 3.16 W m⁻²**, against 7.2 before. The 700 hPa form cuts the LTS gap between
  the level sets from 1.84 to 0.40 K, and the stratus gap from 0.065 to 0.015.
- **The RH fraction per layer, offline** (`tools/p5_stage_a.py`, new; b1's own state, year 2,
  37 snapshots, every 4th longitude, 20°S–20°N).
  - The RH cloud of each L26 layer was computed once from the pair's RH and given to both
    halves, against the model's per-half-layer RH cloud.
  - Offline net CRE: −28.59 per half-layer against −29.39 merged, so **0.79 W m⁻²** comes from
    the RH fraction per layer.
  - **Unexplained: 3.16 − 0.79 = 2.37 W m⁻² ≤ 3.** It is recorded as a **structural
    limitation** (the remaining L26/L32 difference of the circulation and humidity, and of the
    stratus layer choice), and the sweep continues as the owner ruled.
- **Other differences of a1 against a.**
  - The deep-deck exemption returns the frontal water to the Southern Ocean: LWP at 45–65°S goes
    from 21.7 to 50.9 g m⁻² (Cloud_cci 85).
  - The global LWP rises from 39.7 to 47.1.
  - **a1 loses one P5 row that a passed: named regions (central Australia is not B at T21).**
    A single T21 year; recorded, not acted on.
  - Neither run meets criterion 1: net TOA is +11 to +13, as before the cloud rebalance of
    stage C.
- **Base of the sweep: a1** (net TOA +11.4, so not eligible itself; 14 of 18 P5 rows at T21).

### Stage B — convection × boundary-layer factorial (T21, 1 + 1 years, cloud knobs at a1)

**Design.** 24 states: `ri_crit` {1, 0.5, 0.25} × `rh_ref` {0.7, 0.8} × `bl_trigger_rh`
{0, 0.85} × `deep_requires_pt` {false, true}.
- Cases are in `cases/bench/p5_sweep/B/`, named `r{ri}_h{rh_ref}_t{trigger}_p{f|t}`.
- r10_h07_t0_pf is a1 itself, so it was not run again; 23 runs.
- Runs in `out/p5/B/`, on 4 lanes × 4 threads, 22:23–02:16 UTC.
- **Stability:** all rc 0, no NaN. Max Courant 2.66–4.26 against 3.49 in a1, and the time step
  was not shortened.

**Scores** (`out/p5/B/score.md`, base a1).
- **No state is eligible with the a1 cloud set.**
  - Net TOA is +7.4 to +13.7 W m⁻².
  - The map correlation is below 0.694 in 17 of the 24 states.
- **Most P5 rows:** r05_h07_t0_pt and r10_h08_t0_pt, with 16 of 18. Ten states lose
  the zonal P correlation row that a1 passes. Those rows are named in the table, and none of
  those states was carried forward.
- **Main effects** (means over the 8 or 12 states of each level):

| factor | level | net TOA | map / zonal P corr | cover | E5 (winter low) | E6 (winter RH) | J | P5 rows |
|---|---|---|---|---|---|---|---|---|
| `ri_crit` | 0.25 | +11.75 | 0.633 / 0.820 | 0.554 | 1.48 | 0.47 | 12.03 | 14.2 |
| | 0.5 | +10.69 | 0.673 / 0.855 | 0.571 | 0.98 | 1.23 | 11.70 | 14.6 |
| | 1 | +8.97 | 0.695 / 0.857 | 0.598 | 0.81 | 2.36 | 15.96 | 14.5 |
| `rh_ref` | 0.7 | +11.55 | 0.679 / 0.880 | 0.569 | 1.32 | 1.56 | 14.62 | 14.5 |
| | 0.8 | +9.39 | 0.655 / 0.808 | 0.580 | 0.86 | 1.15 | 11.83 | 14.4 |
| `bl_trigger_rh` | 0 | +11.02 | 0.668 / 0.873 | 0.558 | 1.54 | 1.34 | 14.07 | 14.8 |
| | 0.85 | +9.91 | 0.666 / 0.815 | 0.591 | 0.64 | 1.36 | 12.39 | 14.2 |
| `deep_requires_pt` | false | +10.35 | 0.652 / 0.825 | 0.573 | 1.11 | 1.36 | 13.47 | 14.2 |
| | true | +10.58 | 0.682 / 0.862 | 0.576 | 1.06 | 1.34 | 12.99 | 14.8 |

- **The main trade-off is in `ri_crit`.**
  - A smaller critical Richardson number mixes less in stable layers. The winter
    near-surface ocean RH then approaches ICOADS (E6 2.36 → 0.47).
  - The precipitation map loses skill at the same time: the map correlation falls from 0.695
    to 0.633, and every `ri_crit` 0.25 state fails the 0.694 filter.
  - So no state fixes the winter RH while keeping the precipitation map. The stage-B states
    that reach D are all `ri_crit` 0.5 or 1.
- **The other knobs:**
  - `rh_ref` 0.8 and the boundary-layer trigger raise cover and lower net TOA.
  - Both cost zonal P correlation: 0.88 → 0.81 for `rh_ref`, and 0.87 → 0.82 for the trigger.
  - `deep_requires_pt` true helps both precipitation correlations a little and raises the
    mean P5 count.

### Stage C — offline cloud screen per state

`tools/p5_offline.py` screens 64 cloud sets (a Latin hypercube, seed 20261201) on each stage-B
state's own year-2 state.
- The sets cover RH_c surface and upper, β, r_max, the convective cover coefficient and maximum,
  and the LTS intercept; `low_thickness` stays at 320 m.
- Precipitation, circulation and humidity are the online values of the state; only the clouds
  and radiation are recomputed.
- 24 states × 64 sets, 02:16–03:30 UTC.
- **Eligible offline sets** exist for 7 states.
  - They are exactly the 7 states whose online map correlation passes 0.694.
  - The other 17 fail it online, and the offline screen takes the map correlation from the online
    state, since no cloud set changes it offline.
- **Selection** (`tools/p5_select.py`, `out/p5/C/select.md`):
  - states are ranked by the P5 rows they passed online in stage B, then by the best offline J;
  - the base state r10_h07_t0_pf (a1) was screened as well, and became d6.

| D run | state | P5 rows (B) | offline J | offline net TOA | cloud set: RH_c sfc / upper, β, r_max, conv coef / max, LTS b |
|---|---|---|---|---|---|
| d1 | r05_h07_t0_pt | 16 | 11.95 | +7.79 | 0.867 / 0.805, 0.0347, 1.40e-4, 0.247 / 0.63, −0.411 |
| d2 | r10_h08_t0_pt | 16 | 16.66 | +5.35 | 0.932 / 0.929, 0.0252, 1.46e-4, 0.228 / 0.70, −0.394 |
| d3 | r05_h07_t085_pt | 15 | 13.15 | +7.97 | 0.878 / 0.767, 0.0120, 8.55e-4, 0.142 / 0.67, −0.397 |
| d4 | r10_h07_t0_pt | 15 | 16.43 | +6.50 | 0.831 / 0.799, 0.0406, 1.36e-4, 0.233 / 0.37, −0.363 |
| d5 | r05_h08_t085_pf | 14 | 10.96 | +7.43 | as d1 |
| d6 | r10_h07_t0_pf (a1) | 14 | 19.18 | +6.55 | as d4 |
| d7 | r10_h07_t085_pt | 14 | 20.44 | +7.08 | 0.755 / 0.874, 0.0171, 2.80e-4, 0.158 / 0.74, −0.450 |

### Stage D — online confirmation (T21, 1 + 1 years)

- Runs in `out/p5/D/`, 4 lanes × 4 threads, 03:30–04:45 UTC.
- **Stability:** all rc 0, no NaN, max Courant 3.08–3.53.
- Scores: `out/p5/D/score.md`; full report: `out/p5/D/report.md`.

| run | eligible (failed) | albedo / OLR / net TOA | SW / LW CRE | cover | 20°S–20°N net CRE (CERES −14.6) | band error | map / zonal P corr | E1 … E8 | J | P5 rows (of 18) | failing P5 rows |
|---|---|---|---|---|---|---|---|---|---|---|---|
| a1 | no (crit 1) | 0.277 / 234.7 / +11.43 | −44.4 / 26.7 | 0.547 | −25.8 | 7.45 | 0.745 / 0.934 | 1.49 1.12 2.14 0.91 1.86 2.65 0.88 0.00 | 20.14 | 14 | T2m RMSE, named regions, snow, G |
| d1 | no (map) | 0.301 / 231.0 / +6.86 | −52.2 / 30.2 | 0.600 | −31.9 | 9.38 | 0.646 / 0.916 | 1.88 1.74 1.54 1.20 0.95 1.61 1.69 0.00 | 16.69 | 14 | T2m RMSE, named regions (Arabia), snow, G |
| d2 | no (map) | 0.290 / 236.0 / +5.52 | −48.8 / 24.6 | 0.592 | −34.5 | 7.70 | 0.675 / 0.847 | 1.54 1.99 1.43 1.11 0.55 1.75 0.86 0.03 | 13.73 | 14 | zonal P corr, T2m RMSE, snow, G |
| d3 | no (crit 1, map) | 0.286 / 234.8 / +8.20 | −47.3 / 24.0 | 0.636 | −36.4 | 9.86 | 0.690 / 0.829 | 1.97 2.18 1.17 1.18 0.36 1.10 1.22 0.21 | 14.29 | 14 | zonal P corr, T2m RMSE, snow, G |
| **d4** | **yes** | 0.311 / 228.9 / +5.44 | −55.9 / 32.5 | 0.627 | −33.0 | 11.30 | 0.719 / 0.921 | 2.26 1.84 1.28 0.98 0.41 2.14 1.58 0.00 | 18.35 | **15** | T2m RMSE, snow, G |
| d5 | no (map) | 0.302 / 231.0 / +6.36 | −52.9 / 29.8 | 0.623 | −34.4 | 9.83 | 0.693 / 0.837 | 1.97 1.98 1.26 1.10 0.28 1.44 0.40 0.13 | 12.90 | 14 | zonal P corr, T2m RMSE, named regions, snow |
| d6 | yes | 0.311 / 229.6 / +4.86 | −55.8 / 32.0 | 0.622 | −34.1 | 11.38 | 0.745 / 0.931 | 2.28 1.96 1.37 1.02 0.74 2.55 0.91 0.00 | 19.84 | 15 | T2m RMSE, snow, G |
| **d7** | **yes** | 0.292 / 233.9 / +7.05 | −49.5 / 24.9 | 0.632 | −39.2 | 10.28 | 0.726 / 0.878 | 2.06 2.46 1.09 1.27 0.91 2.67 0.73 0.00 | 21.58 | **16** | T2m RMSE, snow |

- **The offline screen against the online runs:**
  - net TOA: online minus offline is −1.7 to +0.2 W m⁻² (d1 −0.9, d2 +0.2, d3 +0.2,
    d4 −1.1, d5 −1.1, d6 −1.7, d7 0.0);
  - the precipitation map moves with the clouds: d1 falls from 0.733 in its stage-B state to
    0.646, which the offline screen cannot see. This is the reason the online stage D is needed
    (question 4).
- **Three runs pass all hard filters: d4, d6 and d7.** The owner's rule (most P5 rows, then the
  lowest J) gives **d7 (16 rows), then d4 (15 rows, J 18.35)**. These are the two stage-E
  candidates.
  - d6 also has 15 rows, but J 19.84.
  - d7 has the highest J of the eligible runs. The rule ranks by P5 rows first, so this is
    recorded, not acted on.
- **No P5 row is lost against the base a1** in d4, d6 or d7, so no row needs to be named.
  - Against a1, the three runs gain named regions, so central Australia is right.
  - d7 also gains G (1.98, against a1's 2.15).
  - d7 also passes the P4 shape row at T21: N max 0.677 at 58° and S max 0.782 at 47°, both
    local maxima. d4 fails it (N max at 69°, not local).
- **Figure `out/p5/D/stageD.png`** (zonal cover, net CRE and LWP of a1, d4, d6, d7 against CERES
  and Cloud_cci; opened):
  - **Cover:** all three D runs raise the subtropical and midlatitude cover toward CERES.
    - 40–20°S goes from 0.36 to 0.48–0.50 (CERES 0.64), and 20–40°N from 0.41 to 0.49–0.50
      (CERES 0.55).
    - d7 reaches 0.78 at 55°S, against 0.71 for d4 and d6 (CERES 0.92).
    - The tropics overshoot: 0.79–0.80 at the equator against CERES 0.73.
  - **Net CRE:** the extra reflection that brings net TOA inside ±8 comes mostly from the deep
    tropics.
    - The 20°S–20°N net CRE goes from −25.8 to −33 / −34 / −39 (CERES −14.6), and d7 reaches
      −51 at 5°N.
    - The Southern Ocean (45–65°S) stays at −25 to −31 against CERES about −40.
    - So criterion 1 is met by brightening the tropics, not by fixing the Southern Ocean, and
      E2 rises from 1.1 to 1.8–2.5.
  - **LWP:** the tropical LWP peaks at 100 (d4, d6) and 137 g m⁻² (d7), against Cloud_cci of
    about 20–25.
    - At 45–65°S, d4 and d6 reach about 90, while d7 drops to 48 (Cloud_cci 80–130).
    - d7's low β with a high r_max (0.0171, 2.8e-4) moves water out of the Southern Ocean and into the tropics.

### Stage E — T42 screen (T42 L26, Earth AMIP 1 + 1 years, year 2)

**Runs.**
- Cases are in `cases/bench/p5_sweep/E/`. `tools/p5_t42.py` (new) changes a T21 case only where
  the P4 T42 control differs from its T21 sibling: truncation, dt 15 min, the snapshot fields
  and the T42 SST and sea-ice files.
  - **t42_d7** and **t42_d4** are the two stage-D candidates.
  - **t42_r3c** is the r3 control, `cases/bench/p4_q13cap/t42_r3.toml`, with
    `lts_level = "sigma07"`, which is the P4 form.
- They ran in `out/p5/E/` on 6 + 6 + 4 threads, 04:46–07:40 UTC.
- **Stability:**
  - All three rc 0 and no NaN.
  - Max Courant: t42_r3c 12.5, t42_d7 8.4, t42_d4 9.3.
  - The P4 T42 runs logged the Courant number once a year, so there is no earlier 5-day maximum
    to compare with.
  - The control, whose physics ran 6 years in the P4 gate, has the highest value. The
    candidates are not less stable, and the time step was not shortened.

**Hard filters, P4 criteria, errors** (`out/p5/E/score.md`, base t42_r3c; full report
`out/p5/E/report.md`):

| run | eligible (failed) | albedo / OLR / net TOA | SW / LW CRE | cover | 20°S–20°N net CRE (CERES −14.4) | band error | map / zonal P corr | E1 … E8 | J | P5 rows (of 19) | lost vs r3c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| t42_r3c | no (map 0.685) | 0.305 / 238.6 / −2.27 | −53.7 / 24.6 | 0.555 | −42.5 | 10.53 | 0.685 / 0.830 | 2.11 2.81 1.76 1.13 1.68 2.87 0.50 0.20 | 28.09 | 15 | — |
| **t42_d7** | **yes** | 0.286 / 238.2 / +4.90 | −47.0 / 21.4 | 0.619 | −41.0 | 10.56 | 0.767 / 0.880 | 2.11 2.66 0.99 1.24 0.37 2.91 0.63 0.00 | 23.01 | **17** | — |
| t42_d4 | no (map 0.691) | 0.307 / 233.6 / +2.39 | −53.7 / 28.8 | 0.628 | −34.9 | 9.44 | 0.691 / 0.879 | 1.89 2.05 1.06 0.89 0.34 2.89 0.52 0.00 | 18.40 | 16 | G ≤ 2.0 (2.14) |

- **t42_d4 fails the map-correlation filter**, by 0.003.
  - The single-year noise of this quantity is larger: the r3 control gives 0.685 in this year
    and 0.722 as the 5-year mean of the P4 gate.
  - It is recorded as a fail all the same. The filter is not relaxed.
- **The control fails it too**, so the year-2 map correlation of r3 at T42 is below the filter
  that was set from s1 at T21.

**P5 scorecard at T42** (year 2; cost from these runs):

| P5 row | t42_r3c | t42_d7 | t42_d4 |
|---|---|---|---|
| global P 2.4–3.4 | ✓ 3.22 | ✓ 3.24 | ✓ 3.20 |
| zonal P corr ≥ 0.85 | **✗** 0.830 | ✓ 0.880 | ✓ 0.879 |
| tropical peak 5–9 | ✓ 5.83 at 7° | ✓ 6.76 at 7° | ✓ 6.06 at 7° |
| subtropical minima < 2.5 | ✓ 1.96 / 2.17 | ✓ 2.06 / 2.06 | ✓ 2.12 / 2.10 |
| P map corr ≥ 0.60 | ✓ 0.685 | ✓ 0.767 | ✓ 0.691 |
| land T2m RMSE ≤ 4.5 K | **✗** 4.82 (bias +3.89) | ✓ 3.87 (bias +3.03) | ✓ 4.28 (bias +3.36) |
| Jul−Jan T2m corr ≥ 0.90 | ✓ 0.956 | ✓ 0.970 | ✓ 0.970 |
| Jul−Jan amplitude 0.75–1.3 | ✓ 0.935 | ✓ 1.047 | ✓ 0.983 |
| SLP DJF/JJA corr ≥ 0.60 | ✓ 0.884 / 0.881 | ✓ 0.881 / 0.946 | ✓ 0.887 / 0.926 |
| jets 200 hPa 30–55 at 25–45° | ✓ 43.9 at 38°, 46.9 at −35° | ✓ 37.0 at 32°, 45.1 at −38° | ✓ 44.4 at 38°, 47.6 at −35° |
| monsoon ≥ 3 | ✓ 17.45 | ✓ 18.32 | ✓ 16.00 |
| Köppen main ≥ 60 % | ✓ 0.728 | ✓ 0.737 | ✓ 0.732 |
| named regions | ✓ all | ✓ all | ✓ all |
| diurnal range Sahara / tropical Pacific | ✓ 12.5 / 0.43 | ✓ 12.4 / 0.49 | ✓ 12.6 / 0.37 |
| NH snow Feb / Aug (Mkm²) | **✗** 22.0 / 0.7 | **✗** 24.1 / 0.4 | **✗** 23.4 / 0.7 |
| G ≤ 2.0 | ✓ 1.82 | ✓ 1.99 | **✗** 2.14 |
| energy closure ≤ 0.5 | ✓ 0.30 | ✓ 0.30 | ✓ 0.30 |
| water closure ≤ 1e-3 | ✓ 4.8e-6 | ✓ 4.2e-6 | ✓ 5.3e-6 |
| cost ≤ 30 min/yr | **✗** 86.8 | **✗** 70.8 | **✗** 70.9 |
| **rows passed** | 15 / 19 | **17 / 19** | 16 / 19 |

- The cost values were measured on 6 and 4 threads, with all 16 threads busy. They are not the
  SPEC.md measurement (8 threads, idle machine), which is a stage-F item.

**Shape row, per year** (`tools/p5_shape.py`, new; `out/p5/E/shape.json`):
- The test is the one of `scorecard.earth_energy`, applied to each model year's mean of the 5-day
  `clt` snapshots. Year 1 includes the spin-up from the jw06 state, and year 2 is the
  climatology window.
- The year-2 scorecard values come from the accumulated climatology. They differ from the
  snapshot means by ≤ 0.005.

| run | year | shape | N 40–70° max (local?) | S 40–70° max (local?) | ITCZ | N / S 15–35° min | cover 57–80°N (CERES 0.729) |
|---|---|---|---|---|---|---|---|
| t42_r3c | 1 | **fail** | 0.686 at 68.4° (no, edge row) | 0.678 at 57.2° (yes) | 0.672 | 0.416 / 0.366 | 0.651 |
| | 2 | **fail** | 0.673 at 68.4° (no, edge row) | 0.686 at 60.0° (yes) | 0.676 | 0.407 / 0.372 | 0.652 |
| **t42_d7** | 1 | **pass** | 0.687 at 54.4° (yes) | 0.798 at 48.8° (yes) | 0.759 | 0.447 / 0.460 | 0.649 |
| | 2 | **pass** | 0.695 at 54.4° (yes) | 0.784 at 48.8° (yes) | 0.762 | 0.465 / 0.461 | 0.664 |
| t42_d4 | 1 | **fail** | 0.694 at 68.4° (no, edge row) | 0.731 at 54.4° (yes) | 0.745 | 0.485 / 0.495 | 0.685 |
| | 2 | **fail** | 0.696 at 68.4° (no, edge row) | 0.733 at 51.6° (yes) | 0.745 | 0.475 / 0.482 | 0.683 |
| CERES EBAF on the T42 grid | — | pass | 0.759 at 57.2° (yes) | 0.930 at 60.0° (yes) | 0.760 | 0.497 / 0.568 | 0.729 |

- **t42_d7 passes the shape row in both single years.**
  - Its northern maximum sits at 54.4°, two rows inside the band, close to CERES (57.2°).
  - r3 was local in only 2 of 5 single years in the P4 gate. That is why the gate still decides
    on the 5-year mean, as criterion 3 says. Two of two years is the evidence these runs can
    give.
- **The northern 57–80°N cover is still low** in all three runs: 0.65–0.68 against CERES 0.729.
  - d7 does not fix it. Its storm-track maximum moved equatorward of the 68° edge because the
    40–60°N cover rose (40–65°N 0.576 → 0.633, CERES 0.706). The polar side did not rise.
- **t42_d4 fails the row in both years**, like r3, with its maximum on the 68.4° edge row.

**Figure `out/p5/E/stageE.png`** (zonal cover, net CRE and LWP of t42_r3c, t42_d7, t42_d4
against CERES and Cloud_cci; opened):
- **Cover:**
  - d7 raises the 40–20°S and 20–40°N minima from 0.41 / 0.44 to 0.50 / 0.50 (CERES
    0.63 / 0.54).
  - It also raises the Southern Ocean peak from 0.69 to 0.79 near 50°S (CERES 0.93 at 60°S).
  - The northern storm-track hump moves to 50–55°N, with a dip at 70–80°N.
  - The equatorial cover is 0.76 for d7 and d4, against 0.67 for r3c and CERES 0.76.
- **Net CRE:**
  - All three runs are far too negative in the tropics: −35 to −50 near the equator against
    CERES −13.
  - In the Southern Ocean, d7 is the least negative: 65–40°S net CRE −21.4, against −29.8 for
    r3c and CERES −37.5. Its high cover there carries little water.
  - The tropical error of r3 (−42.5) is not fixed by d7 (−41.0). d4 improves it to −34.9.
- **LWP:**
  - d7 has the most tropical water: a 122 g m⁻² peak at 7°N against Cloud_cci about 25.
  - It has the least Southern Ocean water: 30 g m⁻² at 45–65°S, ×0.4 Cloud_cci, against 59 for
    r3c and 72 for d4.
  - This is the stage-D pattern again: d7's low β and high r_max (0.0171, 2.8e-4) put water
    where q_s is large.

### The candidate: d7 (`ri_crit` 1, `rh_ref` 0.7, `bl_trigger_rh` 0.85, `deep_requires_pt` true; cloud set RH_c 0.755 / 0.874, β 0.0171, r_max 2.80e-4, conv 0.158 / 0.74, LTS b −0.450, `low_thickness` 320 m, θ at 700 hPa, deep decks exempt)

**P4 criteria** (year 2; criterion 4, row 4, the 2×CO₂ slab pair, is not part of stages A–E):

| | T21 (d7) | T42 (t42_d7) | criterion |
|---|---|---|---|
| 1: albedo, OLR, net TOA | 0.292, 233.9, +7.05 ✓ | 0.286, 238.2, +4.90 ✓ | 0.27–0.33, 228–250, ±8 |
| 2: SW / LW CRE | −49.5 / 24.9 ✓ | −47.0 / 21.4 ✓ | −30 to −60 / +15 to +35 |
| 3: cover; shape | 0.632 ✓; ✓ | 0.619 ✓; ✓ (years 1 and 2) | 0.5–0.75; shape |
| 5: energy closure | 0.32 ✓ | 0.30 ✓ | ≤ 0.5 |

**P5 rows:**
- **T21:** 16 of 18. It fails land T2m RMSE (5.34, bias +3.82) and NH snow (22.1 / 0.0).
- **T42:** 17 of 19. It fails NH snow (24.1 / 0.4) and cost (70.8, not a proper measurement).

**Lost and gained against r3** (the T42 control t42_r3c, same year and length; the P4 r3 gate
mean in brackets where it differs):
- **P5 rows lost: none.**
- **P5 rows gained:**
  - zonal P correlation, 0.830 → 0.880 (gate 0.857, which passed);
  - land T2m RMSE, 4.82 → 3.87 (gate 3.88, which passed).
  - So against the 5-year r3 gate (17 of 19), d7 has the same count. It fails the same two
    rows, snow and cost.
- **P4 criteria gained:**
  - the shape row, in both years;
  - cover, 0.555 → 0.619.
- **Also gained:**
  - the precipitation map, 0.685 → 0.767, the best of any T42 run (frozen 0.711, r3 gate
    0.722);
  - winter low cover against GOCCP: 0.349 / 0.397 → 0.548 / 0.606 (GOCCP 0.497 / 0.584), E5
    1.68 → 0.37;
  - band cover RMS: E3 1.76 → 0.99;
  - J 28.09 → 23.01.
- **Lost or worse (no row fails, but recorded):**
  - **Southern Ocean water:** LWP at 45–65°S goes from 59 to 30 g m⁻² (×0.4 Cloud_cci), and
    the 65–40°S net CRE from −29.8 to −21.4 (CERES −37.5).
  - **North-west Pacific JJA monsoon over land:** 16.2 mm/day, against 7.1 for r3c and GPCP
    8.0. The monsoon row passes (18.3 ≥ 3), but this is a factor-2 overshoot in one box.
  - **The NH DJF jet** is weaker and further equatorward: 37.0 at 32°, against 43.9 at 38° for
    r3c. It is still inside the row.
  - **Winter ocean RH, 40–60°S JJA:** 0.657 → 0.634 (ICOADS 0.819). E6 is about 2.9 in all
    three T42 runs; no state with the map correlation intact fixes it (stage B).
- **Unchanged:**
  - the tropical net CRE, −42.5 → −41.0 (CERES −14.4), about −27 W m⁻² too negative;
  - the band error, 10.53 → 10.56;
  - NH snow (22 → 24, still short of 35).

**Reruns a freeze of d7 would need (stage F, owner's go-ahead):**
- **Cloud and stratus settings** (`slingo_lts` with θ at 700 hPa, `low_thickness` 320 m with
  deep decks exempt, the six cloud knobs) are Earth-case settings. Under the proposal's
  rerun list they need the P4 and P5 gates only, not P1–P3 reruns.
- **Two convection defaults change**: `bl_trigger_rh` 0 → 0.85 and `deep_requires_pt` false →
  true. `ri_crit` and `rh_ref` stay at 1 and 0.7, so there is no boundary-layer rerun. If they
  become model defaults, the proposal's convection list applies:
  - P1 1 (SCM chain conservation), 3 (diurnal cycle, ocean part), 5 (APE T42 1 + 3, about 4 h)
    and 7 (viewer);
  - P2 1–6, including 5 (the T42 test-world slab, about 9 h) and 6 (the bistability pair);
  - P3 3 (SCM RCE with its 2×CO₂ row) and 4 (the T21 slab, 10 years);
  - new regress references for the four SBM cases (moist HS SBM, gray aquaplanet, testworld,
    tidally locked gray), with deliberate-change patches for the owner to sign off.
  - About 15 h of P1–P3 reruns (the proposal's estimate).
- **If the two convection settings stay Earth-case settings, not model defaults:**
  - P1–P3 and regress are untouched;
  - but the Earth case then differs from the configuration that P1–P3 accepted. That is the
    owner's call.
- **Then, in either case:**
  - the P5 gate (T42 L26 1 + 5, about 6 h at 6 threads; P4 criteria 1, 2, 3, 5 from the same
    run, the 5-year shape row);
  - the 400/800 ppm slab pair for row 4 (≥ 30 years, 5–7 h);
  - a proper cost measurement (8 threads, idle machine);
  - P5 rows from the 5-year gate. The T2m RMSE row is the one to watch: it passed at T42 in
    year 2 with 3.87, but it fails at T21.

### Checks
- `scripts/check`: OK (`out/p5/check.log`; the only Rust change of this session is 8e44376).
- `scripts/regress --against 298ada4` (main before this branch): PASS, all six cases byte-identical at 1 and 8 threads, and 1 vs 8 threads identical (`out/p5/regress_against_298ada4.log`). The defaults are unchanged.
- Figures produced and opened: `out/p5/D/stageD.png`, `out/p5/E/stageE.png`.
- Not fetched or not read:
  - MAC-LWP (Earthdata login);
  - the CAM3 technical note (not needed: Klein & Hartmann 1993 itself was read for the 700 hPa
    form);
  - Klein & Hartmann (1993) pp. 1593–1600 (the regional seasonal cycles).

**Next step:** the owner's decision on stage F, the freeze of d7. Stopped here as instructed.


## 2026-12-02/03 — P5: owner decision after stages A–E; steps 1–3, stage F freeze and gate; **stopped: the gate fails three P5 rows** (branch `p5-earth-gate`)

**Owner decision after stages A–E (2026-12-02, follows 20d9a75; recorded here).**
- **Rulings:**
  1. The stop was correct. d7 is the candidate of record, not yet frozen: first one bounded
     refinement (steps 2–3), then stage F (step 4), with the go-ahead given.
  2. The frozen settings become model defaults, clouds and convection alike, not Earth-case
     settings. Other worlds run the configuration validated on Earth.
  3. Klein & Hartmann: the lower level stays at the SST, as in CAM. This is a stated deviation
     from the paper.
  4. Reasons for the refinement:
     - d7 leaves the 20°S–20°N net CRE at −41 (CERES −14.4);
     - it takes the 65–40°S net CRE to −21.4 (CERES −37.5) and the 45–65°S liquid path to ×0.4
       of Cloud_cci;
     - each state was screened with only 64 cloud sets;
     - it was not known whether the shape pass comes from the cloud set or from the convection
       settings.
- **Step 1** (idle machine, before any long run):
  - (a) the cost of T42 L26 Earth AMIP with d7's settings on 8 threads, with component shares;
  - (b) snow from t42_d7, report only.
- **Step 2** (no runs):
  - (a) attribution of the shape pass;
  - (b) a dense offline screen, ≥ 1000 Latin-hypercube sets on the four T21 states and t42_d7;
  - (c) candidates by a fixed rule: r1 is the lowest J qualifying on d7's state at T21 and T42;
    r2 is the lowest J on the state with the fewest convection changes, if that is not d7's.
- **Step 3:**
  - T21, then T42, 1 + 1 years.
  - Replacement rule: at T42 every hard filter and the shape row in both years, no P5 row lost
    against t42_d7, and J < 23.01.
  - No further variants.
- **Step 4, stage F:**
  - (a) defaults, logged in `docs/tuning.md`;
  - (b) P1–P3 reruns if a convection default changed (single-column rows first), and new
    regress references as deliberate-change patches;
  - (c) the gate: T42 1 + 5 years, P4 criteria 1, 2, 3 and 5 with the shape row for the 5-year
    mean and each year, and the full P5 scorecard;
  - (d) the T21 slab pair 400 / 800 ppm, ≥ 30 years, recorded only;
  - (e) if P4 1, 2, 3 and 5 pass, close P4 (row 4 open with the owner) and run completion-plan
    step 6;
  - (f) the P5 report with the §9.8 check per failing row. No P6.
- **Stop and report if:**
  - an accepted P1–P3 criterion fails in a rerun;
  - the gate fails the shape row, P4 criterion 1, 2 or 5, or **more than two P5 rows**;
  - a run is unstable or needs a shorter step;
  - regress regresses where it must be identical.
- **Rules unchanged:** ≤ 16 threads, Earth targets only, nothing chosen by the 2×CO₂ warming or
  an aquaplanet temperature, no criterion weakened, SPEC.md not edited, P5 thresholds unchanged.

### Result in one paragraph

The refinement found a better cloud set on d7's convection: **r1** (Latin-hypercube set x889).
At T42 it passed the replacement rule (J 20.59 against 23.01, shape in both years, 17 / 19 P5
rows, none lost). It was frozen as the model default, together with d7's two convection
settings. The single-column P1–P3 reruns all pass. **The gate (T42 L26 Earth AMIP, 1 + 5 years,
the 5-year mean of years 2–6) meets P4 criteria 1, 2, 3 and 5, and the shape row passes in the
5-year mean and in each of the six years. It fails three P5 rows:**
- NH snow, Feb 23.7 against 35–58 million km²;
- cost, ≤ 30 min per model year, missed: idle-machine figure 34.5 (step 1a); the gate's own 56.4
  was measured on a loaded machine;
- **G 2.12 > 2.0**, at one Amazon cell. t42_r1 had 1.97 for its single year 2.

That is more than two, so the stop rule applies. Separately, the run's spectral Courant number
is 1.01, above the §9.8 value 0.8, as in every T42 Earth run before it. The run was stable and
this is flagged for the owner (step 4c). P4 is not closed, step 6 is not run, and there
is no new variant. The P1–P3 long reruns and the slab pair keep running in the background. They
finish overnight (the slab pair about 13:00 UTC on 2026-12-04) and are reported in an addendum.

### Step 1a — cost (T42 L26, d7's settings, 8 threads, idle machine)

| item | value |
|---|---|
| run | `out/p5/F/cost/` (60 model days, from the jw06 state; `toyclim bench`) |
| speed | 0.18 model days per s, 59.4 ms per step |
| cost | **34.5 min per model year** (budget 30; twice the budget, §9.9, is 60) |
| physics | 37.0 ms per step, 62.3 % |
| implicit solve | 15.1 ms per step, 25.4 % |
| spectral transforms and grid kernel (synthesis, analysis, kernel) | 2.7 + 2.7 + 2.2 % |
| tracers / diffusion and filter / fixers | 2.2 / 1.9 / 0.5 % |

No optimisation was done, as instructed.

### Step 1b — snow (t42_d7, no run; `tools/p5_snow.py`, `out/p5/F/snow/snow_t42_d7.json`)

Reference: Rutgers extent and NCEP weasd monthly LTM 1981–2010. The 1991–2020 LTM was not
available.

| NH land 30–90°N | model | reference |
|---|---|---|
| Feb extent (million km²) | 24.0 | Rutgers 45.8 |
| Feb extent from the model's cover formula (S_c 15) applied to NCEP snow mass | — | 30.1 |
| share of Rutgers ≥ 0.5 cover with S < 5 kg m⁻² | 0.30 | NCEP 0.002 |
| mean cover where Rutgers ≥ 0.5 | 0.53 | 0.90 |
| Feb T2m (bias) | 265.4 K (+3.6; +4.2 where Rutgers ≥ 0.5) | 261.8 K |
| NDJF precipitation, cold cells (mm/day) | 1.85 | GPCP 1.15 |

**Reading:**
- The formula alone loses about 16 of the 22 million km². Applied to observed snow mass, it
  gives 30 rather than 46.
- The remainder is warm margins with too little mass. 30 % of the observed snow area has
  S < 5 kg m⁻², concentrated at 30–50°N; there the T2m bias is +1 to +4 K.
- Snowfall is not short: precipitation is 1.6× GPCP.
- Figure `docs/figures/P5/snow_feb_t42_d7.png`: maps of February model and Rutgers cover, and
  the zonal extent. The model's cover stops about 5–10° poleward of the observed edge over
  Eurasia and North America, and stays below 0.6 in the deep interior where Rutgers is near 1.

### Step 2a — attribution (`tools/p5_attrib.py`, `out/p5/F/attrib/attrib.json`)

Offline: the stage-C cloud fields on the four states with `ri_crit` 1 and `rh_ref` 0.7.

| state (trigger / deep_requires_pt) | set | shape | N max (rows inside) | eligible | J | online |
|---|---|---|---|---|---|---|
| t0_pf (off / off) | d7 | fail | 69.2° (0) | yes | 26.54 | — |
| t0_pf | d4 | fail | 69.2° (0) | yes | 19.18 | d6: fail |
| t0_pt (off / on) | d7 | pass | 58.1° (2) | yes | 21.01 | — |
| t0_pt | d4 | pass | 58.1° (2) | yes | 16.43 | d4: **fail** |
| t085_pf (0.85 / off) | d7 | pass | 58.1° (2) | no (state map corr) | 20.85 | — |
| t085_pf | d4 | pass | 58.1° (2) | no | 22.15 | — |
| t085_pt (0.85 / on) | d7 | pass | 58.1° (2) | yes | 20.44 | d7: pass |
| t085_pt | d4 | pass | 58.1° (2) | no | 22.58 | — |

**Reading:**
- The shape pass does not belong to the cloud set: d7 and d4 give the same result on every
  state.
- Offline, either convection change is enough. On the default state both sets put the northern
  maximum on the poleward row (69.2°).
- Online, only the trigger state has passed. With `deep_requires_pt` alone, d4 failed online in
  stage D, and the state with the trigger alone fails its map-correlation filter.
- So the pass belongs to the convection state, and the one confirmed online is the trigger
  together with `deep_requires_pt`.

### Step 2b — dense offline screen (`tools/p5_dense.py`, `out/p5/F/dense/`)

**Setup:**
- 1024 Latin-hypercube sets with seed 20261203, the same seven knobs and ranges as stage C, the
  thickness cap on, plus the named sets a1, d7 and d4. Each state's own set is a reference.
- Subsampling: 37 snapshots per state (year 2, every second 5-day snapshot). Columns every 4th
  longitude at T21 and every 8th at T42, all latitudes kept.
- Check: stride 4 against stride 1 on one state (`check_stride4.json`) changes the global
  numbers by less than the filter margins.
- Wall time: 43 min per T21 state, 87 min at T42.

| state | eligible | qualifying | min J (qualifying) | 20°S–20°N net CRE (qualifying) | 65–40°S net CRE | LWP 45–65°S (g m⁻²) |
|---|---|---|---|---|---|---|
| t0_pf | 358 | 0 (no eligible set passes the shape) | — | — | — | — |
| t0_pt | 358 | 126 | 13.79 | −51.5 to −29.9 | −27.7 to −17.9 | 24–101 |
| t085_pf | 0 (state map corr fails) | 0 | — | — | — | — |
| t085_pt (d7's) | 257 | 257 | 18.15 | −50.0 to −33.7 | −25.9 to −19.1 | 25–88 |
| t42_d7 | 463 | 463 | 15.77 | −55.0 to −32.1 | −31.7 to −19.1 | 19–86 |

- **No eligible set comes near CERES in the tropics.** Over all sets the 20°S–20°N net CRE
  reaches −14.1 (T21) and −13.7 (T42), but every such set fails criteria 1–2: net TOA ≥ +7.6,
  or albedo too low. The eligible sets stop at about −33 (T21) and −32 (T42).
  - Correction to a remark of mine during the session: I first said no set came within about
    3 W m⁻² of CERES. That holds only for the eligible sets.
- **The Southern Ocean bias is not removed either.** No eligible set reaches the CERES 65–40°S
  net CRE (−37.5) or the Cloud_cci 45–65°S liquid path (85 g m⁻²); the best are −31.7 and
  101 g m⁻², but not in the same set.
- Figure `docs/figures/P5/dense_J_vs_tropcre.png`: J against the 20°S–20°N net CRE for all sets
  on d7's state, T21 and T42 panels.
  - All sets form a U with its bottom at −30 to −22 W m⁻².
  - The eligible and shape-passing sets (orange) occupy only the left arm, at ≤ −33.
  - d7, d4 and a1 sit inside the orange cloud; r1 is near its low-J edge.
  - The CERES line at −14.4 runs through grey (ineligible) sets only.

### Step 2c — candidates (rule fixed before the screen's results were read; `tools/p5_candidates.py`)

**The rule** (written in the tool's docstring before the results were read):
- "at least one row inside the band edge" means not on the band's poleward row;
- r1 and r2 are ranked by the T42 and the T21 offline J respectively.

**The candidates:**
- 257 sets qualify on d7's state at both T21 and T42.
- **r1 = x889 on d7's state:**
  - knobs: RH_c 0.8236 / 0.7941, β 0.0233, r_max 1.1655e-4, conv 0.1619 / 0.4404, LTS b −0.3655,
    `low_thickness` 320 m;
  - T42 offline J 19.22, 20°S–20°N net CRE −36.8, 65–40°S −26.5, LWP 45–65°S 42.1.
- **r2:** the state with no change (t0_pf) has no qualifying set, so the tier with one change is
  used. Its lowest T21 J is the same set x889 on t0_pt (`deep_requires_pt` only), J 13.79.
- Both candidates were stated before running.

### Step 3 — online confirmation (`cases/bench/p5_sweep/F/`, `out/p5/F/t21`, `out/p5/F/t42`)

**T21 L26, 1 + 1 years, year 2:**

| run | hard filters | albedo / OLR / net TOA | cover | trop. net CRE | J | P5 rows | shape (years 1 / 2) |
|---|---|---|---|---|---|---|---|
| d7 (stage D) | pass | 0.292 / 233.9 / +7.05 | 0.632 | −39.2 | 21.58 | 16 / 18 | pass / pass |
| r1 | pass | 0.308 / 228.9 / +6.64 | 0.678 | −36.2 | 21.07 | 15 / 18 (loses G, 2.06) | pass / pass (N max 58.1°) |
| r2 | **fails** map corr 0.686 < 0.694 | 0.294 / 233.5 / +6.91 | 0.617 | −31.6 | 15.71 | 15 / 18 | fail / fail (N max 69.2°, not local) |

- r2 stops at T21.
- G fails at T21 in most runs; it is a T21-only row in stage A–E, so losing it at T21 does not
  block r1.

**T42 L26, 1 + 1 years, year 2:**

| run | albedo / OLR / net TOA | SW / LW CRE | cover | trop. net CRE | band err | map / zonal P corr | P | J | P5 rows |
|---|---|---|---|---|---|---|---|---|---|
| t42_d7 | 0.286 / 238.2 / +4.90 | −47.0 / 21.4 | 0.619 | −41.0 | 10.56 | 0.767 / 0.880 | 3.24 | 23.01 | 17 / 19 |
| **t42_r1** | 0.302 / 233.2 / +4.46 | −52.6 / 26.9 | 0.675 | −38.9 | 10.17 | 0.768 / 0.866 | 3.20 | **20.59** | 17 / 19, none lost |

- t42_r1 E1–E8: 2.03 2.45 0.79 1.01 0.62 2.86 0.50 0.00.
- Shape: year 1 passes (N max 0.712 at 54.4°); year 2 passes (0.725 at 54.4°).
- Bands: 65–40°S net CRE −27.0 (d7 −21.4; CERES −37.5). LWP 45–65°S 45.9 g m⁻² (d7 34.6;
  Cloud_cci 85).
- Max spectral Courant number 0.97 at its diagnostics rows (t42_d7 1.03). See the note under step 4c: above the §9.8 value 0.8.
- **r1 replaces d7.**

### Step 4a — the freeze

The defaults are logged in `docs/tuning.md` (change-log row 2026-12-03 and the table rows):
- clouds: RH_c 0.8236 / 0.7941, `water_ratio` 0.0233, `water_max` 1.1655e-4, `conv_coef` 0.1619,
  `conv_max` 0.4404, `low_cloud` "slingo_lts", `low_rh` "sundqvist", `lts_intercept` −0.3655,
  `low_thickness` 320 m (0 for "anvil");
- convection (SBM): `bl_trigger_rh` 0.85, `deep_requires_pt` true;
- unchanged: `lts_level` "700hpa", `low_thickness_deep` "exempt", `ri_crit` 1, `rh_ref` 0.7.

Code:
- `DiagnosticClouds::new`, the config parser and `physics::sbm()`.
- The cloud column tests keep the P4 values through a test-only constructor `p4_reference`. The
  config tests check the new defaults.
- The TJ16 forcing table accepts the two convection keys, so the moist Held–Suarez SBM case runs
  with the new defaults too.
- The Klein & Hartmann deviation (ruling 3) is noted in `clouds/low.rs` and in the `lts_level`
  row.

**Bitwise check.** `cases/bench/p5_gate/t42_gate.toml` sets no cloud or convection knob. Over
2 days from the t42_r1 restart, the new binary on it is identical to the old binary on the
explicit `t42_r1.toml` (439 field files and `diagnostics.csv`). So the gate continues t42_r1
(step 4c).

### Step 4b — P1–P3 reruns, single-column rows (all pass)

| row | result |
|---|---|
| P1 1, SCM conservation | largest energy residual 6.7e-9 W m⁻², water ≤ 2.8e-18 |
| P1 3, diurnal range | dry land 8.6 K with a stable night (sensible heat flux −6.3 W m⁻², θ inversion 0.36 K); ocean 0.747 K |
| P2 1, snow and sea-ice columns | snow melt holds T_s at 271.01 K; sea ice grows 1.0 → 1.105 m (cold) and melts 0.3 → 0 m (warm) |
| P3 3, SCM RCE 400 / 800 ppm (last-year mean) | 287.45 / 291.54 K, **+4.10 K**, albedo 0.300, residual 5.0e-10. Before: 285.20 / 289.15, +3.95 |

In the RCE column, deep convection is now active in 9 % (400 ppm) and 14 % (800 ppm) of steps,
against 100 % before.

The long rows (P1 5 APE T42 1 + 3, P2 2–3 land world, P2 5 test world T42 slab, P2 6
bistability, P3 4 from the slab pair) are running; see "Still running".

**Regress references** (deliberate-change patches for the owner's sign-off):
- `scripts/regress_ref_patches/{gray_aquaplanet_t21,testworld_t21,moist_held_suarez_sbm_t21,tidally_locked_gray_t21}.sed`
  add `bl_trigger_rh = 0.85` and `deep_requires_pt = true` to the reference copy of each SBM case.
- The old TJ16 table rejects those keys. The reference is therefore local commit **7d5da9c**
  (branch `regress-ref-p5-freeze`, not pushed): 20d9a75 plus only the key list, with no change to
  any result.
- `scripts/regress --against 7d5da9c` and `scripts/check` wait for free threads.

### Step 4c — the gate (T42 L26 Earth AMIP 1 + 5 years, dt 15 min)

Case `cases/bench/p5_gate/t42_gate.toml`; run `out/p5/F/gate/t42_gate`.
- Continued from the t42_r1 restart at day 730.5 to day 2191.5.
- 1461 model days in 13 524 s on 8 threads, beside the rerun lanes.
- Climatology: days 365.25–2191.5, i.e. years 2–6, 7306 six-hourly samples.
- No NaN, exit 0. The logged grid Courant number stays ≤ 8.5, as before.
- **Time-step trigger (§9.8), for the owner.**
  - The spectral Courant number |v|_max Δt √(M(M+1)) / a at the diagnostics rows is **1.01**,
    above the §9.8 value 0.8.
  - It has been above 0.8 in every T42 Earth AMIP run at the gate's Δt 15 min: the P4 r3 gate
    1.05 (recorded in [P4.md](progress/P4.md) as "the run was stable"), t42_d7 1.03 and t42_r1
    0.97.
  - All of these ran stably. Δt was not changed, because the gate's Δt is the one the
    configuration was validated on.
  - Under the owner's stop list ("needs a shorter time step") this is a second reason to stop.
    Whether the trigger applies to the T42 Earth gate is for the owner to decide.

**P4 criteria 1, 2, 3 and 5, mean of years 2–6 (`tools/scorecard.py --suite earth_energy`): all pass.**

| criterion | value | range |
|---|---|---|
| 1 planetary albedo | 0.302 | 0.27–0.33 |
| 1 OLR | 232.7 | 228–250 |
| 1 net TOA | +4.81 | ±8 |
| 2 SW / LW CRE | −52.5 / +26.9 | −30 to −60 / +15 to +35 |
| 3 total cloud cover | 0.674 | 0.5–0.75 |
| 3 shape row | pass | maxima in ITCZ and storm tracks, subtropical minima |
| 5 energy closure (atmosphere) | 0.30 W m⁻² | ≤ 0.5 |

Clear-sky albedo 0.148; cloud water path 65 g m⁻²; fixer 0.10 % per day.

**Shape row per year (`tools/p5_shape.py --years 6`, `out/p5/F/gate/shape.json`).** Every year
passes.

| years | shape | cover | 57–80°N | N min / max (lat) | S min / max (lat) | ITCZ |
|---|---|---|---|---|---|---|
| 1 | pass | 0.670 | 0.685 | 0.505 / 0.712 (54.4°) | 0.525 / 0.822 (48.8°) | 0.821 |
| 2 | pass | 0.676 | 0.701 | 0.506 / 0.725 (54.4°) | 0.526 / 0.823 (48.8°) | 0.829 |
| 3 | pass | 0.674 | 0.696 | 0.502 / 0.718 (57.2°) | 0.525 / 0.825 (48.8°) | 0.829 |
| 4 | pass | 0.674 | 0.711 | 0.496 / 0.725 (57.2°) | 0.522 / 0.829 (51.6°) | 0.828 |
| 5 | pass | 0.672 | 0.696 | 0.520 / 0.718 (54.4°) | 0.528 / 0.825 (48.8°) | 0.826 |
| 6 | pass | 0.676 | 0.697 | 0.510 / 0.721 (54.4°) | 0.529 / 0.821 (51.6°) | 0.836 |
| **2–6** | **pass** | 0.675 | 0.700 | 0.507 / 0.720 (54.4°) | 0.527 / 0.823 (48.8°) | 0.829 |
| CERES | pass | 0.674 | 0.729 | 0.497 / 0.759 (57.2°) | 0.568 / 0.930 (60.0°) | 0.760 |

**Sweep numbers, mean of years 2–6 (`tools/p5_score.py`, `out/p5/F/gate/score.md`):**
- albedo / OLR / net TOA 0.302 / 232.7 / +4.81; cover 0.674;
- 20°S–20°N net CRE −39.2 (CERES −14.4); band error 10.41;
- P map / zonal correlation 0.793 / 0.878; P 3.18;
- E1–E8 2.08 2.48 0.81 1.03 0.57 2.97 0.68 0.00, **J 21.79** (t42_r1 year 2: 20.59).

**P5 scorecard, mean of years 2–6 (`tools/scorecard.py --suite earth_amip`, `out/p5/F/gate/rows.md`): 16 / 19.**

| P5 row | t42_gate (years 2–6) | t42_r1 (year 2) |
|---|---|---|
| global P 2.4–3.4 | ✓ 3.18 | ✓ 3.20 |
| zonal P corr ≥ 0.85 | ✓ 0.878 | ✓ 0.866 |
| tropical peak 5–9 | ✓ 6.63 at 7° | ✓ 6.63 at 7° |
| subtropical minima < 2.5 | ✓ 1.95 / 1.99 | ✓ 1.94 / 1.99 |
| P map corr ≥ 0.60 | ✓ 0.793 | ✓ 0.768 |
| land T2m RMSE ≤ 4.5 K | ✓ 4.02 (bias +3.18) | ✓ 4.31 (+3.36) |
| Jul−Jan T2m corr ≥ 0.90 | ✓ 0.969 | ✓ 0.961 |
| Jul−Jan amplitude 0.75–1.3 | ✓ 0.924 | ✓ 0.938 |
| SLP DJF / JJA corr ≥ 0.60 | ✓ 0.899 / 0.954 | ✓ 0.888 / 0.934 |
| jets 200 hPa 30–55 at 25–45° | ✓ 39.3 at 40°N, 45.9 at 35°S | ✓ 39.4, 47.5 |
| monsoon ≥ 3 | ✓ 16.35 | ✓ 14.67 |
| Köppen main ≥ 60 % | ✓ 74.3 % (30-class 42.7 %) | ✓ 73.3 % |
| named regions | ✓ all nine | ✓ all |
| diurnal range | ✓ Sahara 12.1, tropical ocean 0.48 K | ✓ 12.3 / 0.46 |
| NH snow Feb 35–58 / Aug < 10 | **✗ 23.7** / 0.8 | ✗ 22.4 / 0.4 |
| G ≤ 2.0 | **✗ 2.12** | ✓ 1.97 |
| energy closure ≤ 0.5 | ✓ 0.30 | ✓ 0.30 |
| water closure ≤ 1e-3 mm/day | ✓ 6.3e-7 | ✓ 1.0e-6 |
| cost ≤ 30 min per year | **✗** 56.4 on a loaded machine; idle 34.5 (step 1a) | ✗ 30.9 (16 threads) |

### Step 4f — the failing rows: evidence and the §9.8 check

**1. NH snow, Feb 23.7 million km² (35–58); Aug 0.8 passes.**
- Evidence: step 1b. About 16 of the 22 million km² is the cover formula (S_c 15 kg m⁻²). The
  rest is warm margins (+1 to +4 K) with too little snow mass. Snowfall is 1.6× GPCP.
- §9.8: no conditional item covers snow cover. Rain re-evaporation is for wet deserts and does
  not apply. No trigger.
- Options for the owner:
  - (i) `snow_cover_scale` as a P5 tuning knob, on Rutgers (Earth target);
  - (ii) record it as a known limitation;
  - (iii) look at the warm winter margins first, i.e. the +3.2 K land T2m bias.

**2. Cost: 34.5 min per model year on an idle machine (budget 30).**
- The gate's 56.4 is not a valid figure: the machine was loaded.
- Physics is 62 % of a step and the implicit solve 25 %.
- §9.8 has no cost item. §9.9's review trigger (cost above twice the budget, 60) does not fire.
- Not optimised, as instructed.

**3. G 2.12 (≤ 2.0): one grid cell, 4.2°S 67.5°W (western Amazon lowland, orography 8 m).**
- 5-year mean P there is 10.84 mm/day against 5.13 in its 8 neighbours.
- The same cell is the maximum of G in t42_d7 (1.99) and t42_r1 (1.97); the five-year mean makes
  it slightly worse.
- The next highest cells are 1.55 (9.8°S 61.9°W) and 1.49 (7.0°N 11.2°W). Nowhere else is above
  1.6.
- Along 4.2°S the profile from the Andes east is P 4.2 / 3.9 / 3.4 / 6.8 / **10.8** / 4.6 /
  2.2 mm/day. At T42 the orography there is 786 / 617 / 146 / −69 / 8 / 56 / 28 m, with spectral
  undershoot below sea level.
- The cell is excluded from none of G's tests, because its neighbours differ by less than 300 m.
- Per year: G cannot be taken from the 5-daily instantaneous snapshots. Their yearly means give
  G ≈ 2.9–4.4 at random ocean cells, sampling noise. The cell's own ratio in them is 1.74–2.18,
  with no trend. The snapshots' 5-year mean gives 1.93 at the same cell. The scored value is
  2.12, from the six-hourly climatology.
- **§9.8 checks:**
  - **Grid-point tracer transport:** the fixer is 0.10 % per day, not above 1 %. Humidity
    already has semi-Lagrangian transport since P1.
  - **The ripple half of the same trigger** ("precipitation ripples next to orography exceed 20 %
    of the local mean in the P5 maps"). My reading: |P − mean of 8 neighbours| / mean on land
    cells with a neighbour mean ≥ 1 mm/day.
    - 19 % of the cells next to steep orography (a neighbour differs by > 300 m) exceed 20 %,
      against 5 % of flat cells. Median 0.09 against 0.05.
    - The largest values near steep orography are on the Andes (9.8°S, 12.6°S, 23.7°S). The
      largest flat-cell value is the G cell (1.12), three cells east of the Andes.
    - On this reading the trigger fires. The remedy it names (grid-point transport) is already
      in place for humidity.
  - **Temperature diffusion over mountains** ("spurious precipitation or temperature anomalies
    locked to steep orography") is the item that fits the Andes ripple. It is not applied:
    there is no new variant.
- Options for the owner:
  - (i) apply the §9.8 diffusion item (hyperdiffusion on T minus a reference profile along σ)
    and rerun the gate;
  - (ii) accept the result as is, G 2.12 at one cell;
  - (iii) review G at T42 with the owner (§9.9: the gate fails three rows after the allowed
    tuning).

### Still running (reported in an addendum)

Started 14:37 and 18:21 UTC, on 8 threads beside the gate, then on all 16:

| run | case | for |
|---|---|---|
| slab_t21_400 / 800 | `cases/bench/p4_aquaplanet/gate_t21_{400,800}.toml`, 45 years | step 4d and P3 4; ends about 13:00 UTC on 2026-12-04 |
| testworld_t42_slab50 | P2 5 (G, EF, sea-ice rules) | ends overnight |
| ape_control_t42, then land_world_t21 | P1 5 APE T42 rows except the westerlies; P2 2–3 | ends overnight |
| bistab_warm / bistab_ice | P2 6, both branches hold | ends overnight |

Also waiting:
- `scripts/regress --against 7d5da9c` (must be identical with the patches) and `scripts/check`;
- the P1 7 viewer check (`godot4 --headless`).

### Checks
- `cargo test -p toyclim-core`: 141 pass after the default change. `scripts/check` waits for free
  threads.
- Figures produced and opened:
  - `docs/figures/P5/snow_feb_t42_d7.png` (step 1b, described above);
  - `docs/figures/P5/dense_J_vs_tropcre.png` (step 2b, described above).
- Tools: new `tools/p5_attrib.py`, `p5_dense.py`, `p5_candidates.py` and `p5_snow.py`.
  `tools/p5_shape.py` now reads `cl` when a run has no `clt` snapshots and takes `--years`.
- Not fetched or not read:
  - MAC-LWP (Earthdata login);
  - the NCEP weasd 1991–2020 monthly LTM (not available; 1981–2010 used).
- The canonical `cases/bench/earth_amip` cases have no `[clouds]` block, so they run the new
  defaults.

**Next step:** the owner's decision on the three failing P5 rows (options above). P4 stays
open; step 6 is not run; no new variant. The overnight reruns are reported when they finish.


## 2026-12-03/04 — P5: owner decision after the gate; overnight results, P4 close, diagnoses, cost, gate rerun (branch `p5-earth-gate`)

**Owner decision after the gate (2026-12-03, follows de09870; recorded here).**
- **Rulings:**
  1. The stop was correct. The overnight runs finish as planned.
  2. **P4:** the gate met criteria 1, 2, 3 and 5, with the shape row in every year. P4 closes
     when the slab pair is in (step 0). Any later change in P5 must keep these four criteria
     passing in the final gate.
  3. **Time step:** the §9.8 value 0.8 is not waived. 1.01 is at the stability limit of the time
     scheme, too thin a margin for P6 and other planets. Find where the peak wind is before
     shortening the step (step 1a).
  4. **Cost:** optimisation is authorised if the results stay bitwise identical. Radiation
     called less often than every step is the fallback only (step 2).
  5. **Snow:** check the cover formula against a published scheme before tuning
     `snow_cover_scale`; the SPEC.md form was written from memory (step 1c).
  6. **G:** no remedy until the cause is known (step 1b).
     - G was 1.82–1.90 in the two 5-year gates before the convection change, and 1.97–2.14 in
       every T42 run with a new convection setting. The cell is on flat lowland.
     - If the cause is the convection trigger, G stays as a recorded failing row; SPEC.md P5
       allows up to two.
  7. **Tropical net CRE** (−39 against CERES −14.4) is accepted as a recorded structural limit,
     with the dense-screen evidence. It goes on the P6 risk list. No more cloud tuning.
  8. **Regress reference:** push the branch `regress-ref-p5-freeze`. The four patches are signed
     off once `scripts/regress --against 7d5da9c` passes.
- **Step 0:**
  - add the overnight runs, regress, `scripts/check` and the viewer check to the entry;
  - slab pair: if both runs are equilibrated by the §9.5.2 rule, record T_s and the warming for
    row 4 and mark P4 closed (criteria 1, 2, 3 and 5 met at the gate of de09870; row 4 recorded
    and open with the owner). Write the closing entry with the limitations and archive the older
    entries (§10 item 10). Otherwise report and leave P4 open on that point only;
  - completion-plan step 6 runs after this round's final gate, not now.
- **Step 1, diagnoses, no model change:**
  - (a) peak wind: level, latitude and season of the |v|_max behind 1.01, how often it is above
    0.8, and the top-level maximum against the sponge trigger (150 m/s);
  - (b) the G cell (4.2°S 67.5°W), in the gate and in the P4 r3 gate: convective and
    large-scale rain, steady or episodic, where G peaks and this cell's ratio, whether the
    hotspot exists at T21. State the cause: orographic, the convection settings, or not decided;
  - (c) snow cover: fetch and read at least one published scheme (to be checked: Roesch et al.
    2001; Niu & Yang 2007), transcribe form and constants, compare with SPEC.md §9.4.5 and
    15 kg m⁻².
- **Step 2, cost:**
  - profile and optimise with bitwise-identical results: regress identical, and a 2-day run of
    the gate case identical to the binary of de09870;
  - target ≤ 27 min per model year at T42 L26 on 8 threads, idle machine, at step 3a's time step;
  - if not met: radiation at most one hour apart, after one T21 year with and without (change in
    criteria 1–2).
- **Step 3, changes for the gate rerun (each tested before 3-D):**
  - (a) time step: if the top-level winds exceed 150 m/s, enable the sponge with its logged
    values for the Earth and world cases, and check on a T42 year that the spectral Courant
    number is ≤ 0.8 at 15 min. Otherwise, or if the sponge is not enough: 12 min for the T42
    Earth case. Do not raise the diffusion;
  - (b) snow: correct the form or value to the source if it departs, as a logged correction; log
    a range from the sources; size the value offline on the Rutgers monthly extent with the
    model's snow mass, inside the range. The rest is a limitation (warm margins). Rerun the P2
    snow column test;
  - (c) G: only if step 1b says orographic, the §9.8 item (hyperdiffusion on T minus a reference
    profile along σ) as an option, off in the idealized regress cases, with a resting-atmosphere
    test over a mountain. Otherwise no change, and G is a recorded failing row;
  - state the final list of changes before the step 4 runs.
- **Step 4, check and gate:**
  - T21 Earth AMIP 1 + 1 years with all changes: hard filters, P4 criteria 1–2, shape row and P5
    rows, against r1 at T21;
  - the gate, T42 L26 Earth AMIP 1 + 5 years: P4 criteria 1, 2, 3 and 5 with the shape row per
    year; the full P5 scorecard; the spectral Courant number; cost from the idle measurement;
  - then the P2 land reruns (rows 2, 3 and 5) with the final settings; new regress references
    where a default changed (patches for sign-off); completion-plan step 6;
  - the P5 report: if at most two rows fail, state that P5 is met under the SPEC.md rule, with
    each failing row and its evidence under "Open questions". Do not start P6.
- **Stop and report if:**
  - an overnight run or later rerun fails an accepted P1–P3 criterion;
  - the step 2 bitwise check cannot be met;
  - the T21 check or the gate fails a hard filter, the shape row or P4 criterion 1, 2 or 5, or
    the gate fails more than two P5 rows (no new variant, no cloud retuning);
  - a run is unstable; regress regresses where it must be identical.
- **Rules unchanged:** ≤ 16 threads, cost measured on an idle machine, Earth targets only, nothing
  chosen by the 2×CO₂ warming or an aquaplanet temperature, no criterion weakened, SPEC.md not
  edited, P5 thresholds unchanged.

### Step 1a — peak wind (`tools/p5_wind.py`, run `out/p5/G/wind/t42_wind`)

The gate continued from its final restart (1 January of year 7) to day 2495 (end of October),
configuration unchanged, with daily 3-D u (`cases/bench/p5_diag/t42_wind.toml`, 4 threads).

- **The peak is at the top level, in the southern polar-night jet.** The year's maximum,
  158.3 m/s (spectral Courant number 0.95 at 15 min), is at σ 0.0024, 71.2°S, day of year 263
  (late September).
- The daily maximum is on the top two levels (σ 0.0024 / 0.0072) on 202 of 304 days. Every day
  above 0.8 (133.3 m/s) has its maximum at σ 0.0024 (14 days) or 0.0072 (6 days), at 60–71°S.
- Fraction of days above 0.8: **6.6 %** (all in August–September; September 58 %). In the
  gate's 5-day diagnostics (441 rows, 6 years) it is 15.7 %, maximum 168.8 m/s (1.01).
- Year maximum per level: 158.3 (σ 0.0024), 146.2 (0.0072), 125.3 (0.0138), 110.5 (0.0237);
  the tropospheric jet peaks at 117.2 m/s (σ 0.139). Only the top two levels exceed 133 m/s.
- **Top-level maximum against the §9.8 sponge trigger: 158.3 m/s > 150 m/s** (3 of 304 days).
  In the gate's 6 years, max u per year was 161.1, 155.9, 168.1, 147.7, 168.8, 150.6.
- Figure `out/p5/G/wind/ana/wind.png`:
  - left, daily max |u| per level: the top level (red) climbs from about 75 m/s in April to
    145–158 m/s in September, above the 0.8 line (133) from day ≈ 240 to 275; σ 0.19 stays
    below 120;
  - middle, profile of the year maximum: about 100–117 m/s from σ 0.03 to 0.3, rising
    steeply above σ 0.02 to 158 at the top;
  - right, latitude of the daily maximum: northern high latitudes (σ 0.0072) in
    January–February, the subtropical jets in March–June, 60–71°S from July; every day above
    0.8 is at 60–71°S in August–September.

So step 3a is the sponge (below).

### Step 1b — the G cell, 4.2°S 67.5°W (`tools/p5_gcell.py`, `tools/p5_gcell_years.py`)

Hourly stations on the cell and its 8 neighbours, in two one-year continuations:
- the P5 gate (new convection), January–October of year 7 (the wind run above);
- the P4 r3 gate (old convection, binary 923fb1c), a full year 7
  (`cases/bench/p5_diag/t42_r3_cont.toml`, `out/p5/G/r3cont/t42_r3_cont`).

| year 7, January–October | P cell / neighbours | ratio | convective cell / nb | large-scale cell / nb | large-scale share cell | top 10 % of days carry | cell above nb |
|---|---|---|---|---|---|---|---|
| old convection (r3) | 9.16 / 5.26 | **1.74** | 7.51 / 4.64 | 1.65 / 0.63 | 0.18 | 41 % of the excess | 60 % of days |
| new convection (frozen) | 8.71 / 5.11 | **1.70** | 2.70 / 2.04 | 6.01 / 3.07 | 0.69 | 41 % | 58 % |

- In the full r3 year the cell ratio is 1.77 (convective 7.64 / 4.61, large-scale 1.76 / 0.71).
  The year's G is 1.90, at 18.1°N 42.2°E (as in the P4 frozen gate).
- **Steady with episodes, the same in both.** The daily excess is 5–15 mm/day on most
  wet-season days, with episodes of 25–45 mm/day in September. The top 10 % of days carry 41 %
  of it in both runs.
- Per-year cell ratio from the 5-day snapshots of the P5 gate: 1.80, 2.18, 2.09, 1.99, 1.74,
  1.77. From the 10-day snapshots of the P4 r3 gate: 1.84, 1.31, 1.74, 1.91, 2.61, 1.57. The
  year-to-year spread in either configuration covers both 5-year means (1.84 old, 2.12 new).
- Where G peaks (5-year means): P4 frozen gate 1.897 at 18.1°N 42.2°E (the cell 1.85); P4 r6
  1.860 and r3 1.841 at the cell; P5 gate 2.116 at the cell.
- T21: no hotspot. The largest western-Amazon ratio is 0.95–1.15 in a1, the stage-B states and
  r1 (stage-F analysis).
- Orography around the cell (T42 spectral): the cell is at 8 m, its western neighbour in a Gibbs
  trough at −69 m, the truncated Andes (146–786 m) 2–4 cells to the west. The ETOPO5 mean over
  the cell and its neighbours is 30–134 m.
- Figure `out/p5/G/gcell.png`:
  - top, monthly bars, cell beside the neighbour mean: old convection, the cell's excess is red
    (convective) from November to May and partly blue in September–October; new convection,
    the same excess is mostly blue (large-scale) in every month;
  - bottom, daily excess: the same shape in both runs, small positive values most days with
    spikes in September.

**Cause: orographic** by the owner's test. The hotspot is on the same cell at similar strength
with the old convection (1.74 against 1.70 over the same months; 1.84 against 2.12 over 5 years,
inside each configuration's spread between years), and it is a T42 feature. The convection
change alters the kind of rain at the cell (82 % convective → 69 % large-scale) but not the
ratio. So step 3c applies.

### Step 1c — snow cover against published schemes

Read (PDFs fetched and converted with `pdftotext`):
- Niu & Yang (2007), JGR 112, D21101:
  - eq. 2, BATS: f = h / (10 z₀g + h), z₀g = 0.01 m;
  - eq. 3, Yang et al. (1997): f = tanh(h / (2.5 z₀g));
  - eq. 4, their new form: f = tanh(h / (2.5 z₀g (ρ_sno/ρ_new)^m)), ρ_new = 100 kg m⁻³,
    m = 1.6;
  - CLM LSM 1.0: f = min(1, h / 0.05 m);
  - bulk snow densities 176 kg m⁻³ (October) to 318 (May).
- Essery (2007), ECMWF seminar, pp. 130–131:
  - Douville et al. (1995, ISBA): f = S / (S + 5 ρ_s z₀);
  - Verseghy (1991, CLASS): f = min(10 S / ρ_s, 1);
  - Roesch et al. (2001, ECHAM5): f = 0.95 tanh(0.1 S) · (S / (S + 0.15 σ_z))^½;
  - Essery's figure uses ρ_s = 300 kg m⁻³ and z₀ = 0.02 m.

Comparison:
- **Form:** ours, f = S/(S + S_c), is the ISBA form, and also BATS written in snow mass. It
  does not depart from the sources.
- **Value:** S_c = 5 ρ z₀ (ISBA, z₀ 0.01–0.02 m) or 10 z₀g ρ (BATS), at ρ 176–318 kg m⁻³, spans
  **8.8–31.8 kg m⁻²**. The value 15 is inside the range; it does not depart either.
- **Not read in the original:** Roesch et al. (2001) and Douville et al. (1995), seen only
  through Essery (2007).

### Step 3b — snow: sizing inside the range (`tools/p5_snow_size.py`)

The stage-F gate's monthly snow mass through f = S/(S + S_c), counted as the scorecard counts
it (NH extent, million km²):

| S_c | Jan | Feb | Mar | Apr | Oct | Nov | Dec |
|---|---|---|---|---|---|---|---|
| Rutgers | 46.8 | **46.3** | 41.4 | 31.4 | 17.7 | 33.6 | 43.0 |
| 3 (outside the sources) | 33.5 | 35.1 | 30.0 | 20.0 | 9.1 | 23.6 | 30.3 |
| **8.8 (lower end)** | 25.8 | **27.6** | 24.5 | 16.9 | 5.3 | 15.7 | 22.6 |
| 15 (before) | 21.8 | 23.7 | 21.5 | 15.1 | 4.0 | 12.1 | 18.6 |
| 31.8 (upper end) | 16.1 | 18.0 | 17.0 | 12.3 | 2.6 | 7.9 | 13.1 |

- Every month is below Rutgers at any S_c in the range, so the sized value is the lower end,
  **8.8 kg m⁻²**, now the model default (docs/tuning.md).
- Offline, February is 27.6 against the row's 35–58, so the row still fails offline. The
  albedo feedback of the extra cover is only in the online runs.
- What remains is too little snow mass: in February, 30 % of the land with Rutgers cover ≥ 0.5
  has S < 5 kg m⁻², and 47 % has S < 15. It is recorded as a limitation (warm margins).
- June–September: model 0.8–2.5, Rutgers 4.3–11.7, at any S_c.
- Figure `out/p5/G/snow/size.png`: Rutgers (black) above every curve in every month. The
  February band (grey, 35–58) is reached only by S_c 1–3, outside the sources. The curves for
  8.8–31.8 are 18–28 in February and close to zero from June to September.
- **P2 snow column test, rerun at S_c 8.8: pass.** Snow melt holds T_s at or below freezing (end
  270.50 K, snow 40 → 0.10 kg m⁻², bucket 56.2 → 100.4). Trace snow on warm land stays bounded
  (max 284.8 K). Sea ice grows 1.000 → 1.105 m in the cold and melts 0.3 → 0 m in the warm.

### Step 3c — T diffusion with the pressure-surface correction (option)

- **The option:** `[diffusion] temperature = "pressure"`; the default "sigma" is off in every
  idealized and regress case. It diffuses T − T_ref(σ p_s) instead of T on σ surfaces:
  - T ← R + D (T − R), with D the implicit hyperdiffusion factor and R the spectral reference
    field at the new p_s; ℓ = 0 is untouched;
  - T_ref is the U.S. Standard Atmosphere 1976 below 20 km: 288.15 K, 6.5 K/km, 216.65 K above
    22 632 Pa;
  - below the reference tropopause the profile separates, T₀ σ^a (p_s/p₀)^a, so those levels
    share one transform. Only the levels the tropopause crosses get their own. The shared path
    matches the per-level analysis to 2.8e-13 K (test
    `reference_temperature_spec_matches_per_level_analysis`).
- **Resting atmosphere over a mountain** (test `mountain_rest_with_pressure_surface_diffusion`):
  - setup: T21 L26, a 2500 m Gaussian mountain at 30°N 90°E, T = T_ref(p) in hydrostatic
    balance, 5 days, no physics;
  - max |u|: no diffusion 0.68 m/s (the σ-coordinate pressure-gradient error), T diffused on σ
    2.44 m/s, **with the correction 0.56 m/s**;
  - the correction removes the circulation the diffusion drives.
- **Cost:** 2-day bench of the gate case, 4 threads, loaded machine. The diffusion phase goes
  from 3.2 to 5.7 ms per step, about 1 % of the step.

### Step 3a — sponge: the T42 year (`cases/bench/p5_diag/t42_sponge.toml`, `out/p5/G/sponge`)

The gate continued one year from its final restart (day 2191.5 → 2556.75) with the sponge on at
its logged values, dt 15 min, 6-hourly diagnostics and daily 3-D u (4 threads, 104 min wall on a
loaded machine).
- **Largest |u| of the year: 131.9 m/s (6-hourly rows), spectral Courant number 0.792 ≤ 0.8.**
  No 6-hourly row and no daily snapshot is above 0.8.
- **The margin is thin (1 %)** and the peak has moved down. It is now the southern subtropical
  jet: 131.8 m/s at σ 0.139, 37.7°S, day 231 (August). In the year without the sponge, that
  level's maximum was 117.2 m/s (January–October). One year cannot tell a sponge effect on the
  tropospheric jet from year-to-year spread.
- The top levels are held at 70 (σ 0.0024), 80 (0.0072) and 73 m/s (0.0138), against 158 /
  146 / 125 without the sponge.
- Figure `out/p5/G/sponge/ana/wind.png`:
  - left, daily max |u| per level: the top three levels stay at 10–45 m/s all year; σ 0.19
    (purple) is the highest at 80–118 m/s;
  - middle, profile of the year maximum: it peaks at σ 0.14 just under the 0.8 line and falls
    to 70–80 m/s above σ 0.03;
  - right, latitude of the daily maximum: the 30–50° jets of the winter hemisphere all year; no
    point above 0.8.
- **Decision by the owner's rule: the sponge, dt stays 15 min.** The gate rerun reports the
  spectral Courant number per year. If a year goes above 0.8, it is reported and 12 min is the
  rule's next step.

### Step 3a — sponge: single-column test

The sponge had no single-column test, so one was added: `sponge_conserves_energy_and_damps_only_the_top`,
L26, logged values, one day of 15-min steps.
- c_p T + kinetic energy is conserved to 1e-13 (relative).
- The kinetic energy removed equals the `sponge_heat` diagnostic.
- The top level decays by (1 + Δt/τ)^-96 ≈ e^-1.
- Damping weakens monotonically downward, and levels at σ ≥ 0.02 are untouched.

### Final list of changes for step 4 (stated before the runs)

1. Sponge on at its logged values (σ_top 0.02, τ 1 day) for the Earth and world cases; dt stays
   15 min (step 3a).
2. `[diffusion] temperature = "pressure"` for the same cases (step 3c).
3. `snow_cover_scale` default 8.8 kg m⁻² (step 3b).
4. The bitwise-identical cost optimisations (step 2).

### Step 4 — T21 check (`cases/bench/p5_gate/t21_check.toml`, `out/p5/G/t21/t21_check`): **stopped, the shape row fails in year 2**

T21 L26 Earth AMIP 1 + 1 years, year 2, binary with all four changes. 730.5 days in 3619 s on
2 threads (loaded machine); max grid Courant number 0.387; stable.

| run | hard filters | albedo / OLR / net TOA | SW / LW CRE | cover | trop. net CRE | map / zonal P corr | J | P5 rows | shape (years 1 / 2) |
|---|---|---|---|---|---|---|---|---|---|
| r1 (stage F) | pass | 0.308 / 228.9 / +6.64 | −55.0 / 30.4 | 0.678 | −36.2 | 0.722 / 0.850 | 21.07 | 15 / 18 | pass / pass (N max 58.1°) |
| **check** | pass | 0.311 / 228.3 / +6.15 | −55.7 / 30.7 | 0.687 | −36.2 | 0.700 / 0.807 | 21.88 | 14 / 18 (loses zonal P corr) | pass / **fail** (N max 69.2°, edge row) |

- Hard filters and P4 criteria 1–2 pass. Energy closure 0.07 W m⁻². Global P 2.99 mm/day.
- **Shape row, per year** (`tools/p5_shape.py`, `cl` snapshots with maximum-random overlap; the
  form that disqualified r2 in stage F):
  - year 1 passes (max 0.715 at 58.1°);
  - **year 2 fails**: the 40–70°N maximum is on the poleward row, 0.734 at 69.2° against 0.731
    at 63.7° and 0.722 at 58.1°. The margin is 0.003; the band is a plateau over 58–69°.
- The same test on the year-2 climatology of the model's `clt` (`scorecard.earth_energy`)
  passes by 0.001 (0.732 at 63.7° against 0.731 at 69.2°). The two forms disagree by less than
  their own spread. Read with the stage-F precedent, the shape row fails.
- Against r1 (year 2, snapshot form):
  - cover rose by 0.029 at 63.7° and 0.032 at 69.2°, and fell by 0.056 at 74.7°;
  - r1's 40–70°N maximum is a clear local maximum at 58.1° (0.711 against 0.687 at 63.7°).
- P5 rows against r1:
  - zonal P correlation 0.807 (r1 0.850; lost);
  - SLP DJF / JJA correlation 0.711 / 0.878 (r1 0.818 / 0.908; still pass);
  - NH snow Feb 25.0 Mkm² (r1 22.1; target 35–58, still fails);
  - G at T21 2.19 (r1 2.07);
  - land T2m RMSE 5.34 K (r1 5.77).
  - The cost row is not counted at T21.
- **By the stop rule, the gate rerun was not started.** A launcher queued behind the regress
  was cancelled before it ran.
- Diagnostic, not a new variant: three leave-one-out T21 runs of the step-3 changes, to tell
  the owner which change moves the northern cover (`cases/bench/p5_diag/loo/`, `out/p5/G/loo/`:
  sponge off; T diffusion along σ; S_c 15). Each ran 730.5 days in about 3650 s on 2 threads
  and was stable.

**Leave-one-out (T21, 1 + 1 years, year 2; `out/p5/G/loo/score.json`):**

| run | hard filters | albedo / OLR / net TOA | cover | trop. net CRE | map / zonal P corr | J | P5 rows | shape (years 1 / 2), N max |
|---|---|---|---|---|---|---|---|---|
| check (all changes) | pass | 0.311 / 228.3 / +6.15 | 0.687 | −36.2 | 0.700 / 0.807 | 21.88 | 14 / 18 | pass / **fail**, 69.2° |
| without the sponge | pass | 0.309 / 228.8 / +6.33 | 0.678 | −36.1 | 0.714 / 0.826 | 20.11 | 15 / 18 (loses zonal P corr) | pass / pass, 58.1° |
| T diffusion along σ | pass | 0.309 / 228.2 / +6.92 | 0.678 | −35.2 | 0.726 / 0.883 | 19.56 | 15 / 18, none lost | pass / pass, 58.1° |
| S_c 15 | pass | 0.310 / 228.2 / +6.52 | 0.681 | −36.0 | 0.721 / 0.852 | 21.45 | 14 / 18 (loses SLP corr) | pass / pass, 63.7° |
| r1 (none) | pass | 0.308 / 228.9 / +6.64 | 0.678 | −36.2 | 0.722 / 0.850 | 21.07 | 15 / 18 | pass / pass, 58.1° |

- **Removing any one of the three changes restores the shape row in both years.** No single
  change carries the failure.
- The year-2 40–70°N profiles (climatology, model `clt`) are flat over 58–69° in all runs. The
  maximum moves among 58.1°, 63.7° and 69.2° by 0.01–0.03, the same size as the differences
  between runs that differ by one change.
- Reading: the check's year 2 is one realisation of a plateau that sits within about 0.01 of
  failing in every run. That is year-to-year spread at T21, not an effect of one change.
- The zonal P correlation spreads just as widely: 0.807–0.883 across runs one change apart.
  The highest J (worst) is the check, 21.88; the lowest is the run with T diffusion along σ,
  19.56.
- These runs are diagnostics, not candidates. Nothing was changed. The choice goes to the owner
  (open question below).

**Spread over four years (T21; the check and r1 each continued two years from their restarts,
`cases/bench/p5_diag/t21_check_cont.toml`, `t21_r1_cont.toml`, `out/p5/G/t21cont/`; r1 with the
binary of de09870; both stable).** Shape row per year, from the `cl` snapshots:

| run | year 1 | year 2 | year 3 | year 4 | mean of years 2–4 |
|---|---|---|---|---|---|
| check (all changes) | pass, 58.1° | **fail**, 69.2° (by 0.003) | pass, 52.6° | pass, 58.1° | **fail**, 0.727 at 69.2° |
| r1 (no changes) | pass, 58.1° | pass, 58.1° | **fail**, 69.2° (by 0.003) | pass, 52.6° | **fail**, 0.709 at 69.2° |

- **r1 itself fails the shape row in one of four years, and in its three-year mean, at T21.**
  The check does the same. Neither set of changes is the cause. The T21 northern maximum
  wanders among 52.6°, 58.1° and 69.2° from year to year, within 0.01–0.03 of the edge row.
- At T42 (the gate of de09870) the shape row passed in all six years with the maximum at
  54.4–57.2°, four or more rows inside the band. The T21 shape row does not separate these settings; the T42 gate decides it.

### Step 0 — overnight runs (frozen settings, binary of de09870)

- **Regress against 7d5da9c** (ruling 8; state A = the current code with S_c 15, worktree
  `scratchpad/wtA`, `--threads "1 4" --jobs 1`, log `out/p5/G/regress_7d5da9c.log`): **PASS**.
  All six cases (four with the reference patches) identical at 1 and 4 threads, and
  thread-independent (120–348 files each). The four patches are signed off by the owner's
  ruling. The snow default (8.8) and the case changes need new references; they wait for the
  owner's choice after the T21 stop.
- **land_world_t21** (P2 rows 2–3): water closure 1.8e-6 mm/day (≤ 1e-3), energy closure
  0.12 W m⁻² (≤ 0.5). **Pass.** Max grid Courant number 1.78 (the P2 run: 1.90).
- **APE Control T42** (P1 row 5): easterlies pass; peak westerlies 8.0 / 7.9 m/s pass;
  P − E 4.6e-6 pass; closure 0.005 W m⁻² pass; G 1.22 pass. Westerlies 35–60° fail at
  −3.17 m/s, the limitation accepted under question 6. Spectral Courant number 0.49.
- **Bistability pair: wrong case run overnight.** The queue ran the P2 gray cases
  `cases/bench/p2_bistability/{warm,ice}.toml`. Both reach one climate (ice edge 41.5°, T_s
  279.8 / 279.7 K), the known P2 result. The criterion was accepted (question 7, 2026-11-24)
  on the cold start `cases/bench/p4_retest/bistab_cold.toml`. That case is rerunning
  (`out/p5/G/bistab/bistab_cold`); the warm branch is slab_t21_400.
- **bistab_cold rerun** (frozen defaults, 12 years T21, ended 05:00 UTC): stays fully
  ice-covered, concentration 1.000 in every cell over years 8–12, ice edge at the equator rows.
  Global T_s 218.7 (year 1) → 208.5 K (year 12), still cooling 0.23 K/yr. This matches the
  accepted run (218.4 → 208.1 K). **The ice branch holds.** The warm branch is evaluated when
  slab_t21_400 ends.
- **Slab pair** (`cases/bench/p4_aquaplanet/gate_t21_{400,800}.toml`, T21 L26 aquaplanet, 20 m
  slab, de09870 binary, 45 years, ended 11:55 UTC; `tools/equilibrium.py`, last 10 years):

  | run | annual-mean T_s, years 36–45 | trend | net TOA | TOA − residual | climatology T_s (years 41–45) |
  |---|---|---|---|---|---|
  | 400 ppm | 299.50–299.71 K | +0.0094 K/yr | −0.081 | −0.019 W m⁻² | 299.629 K |
  | 800 ppm | 303.20–303.42 K | −0.0091 K/yr | −0.003 | +0.041 W m⁻² | 303.281 K |

  - Both **equilibrated** by §9.5.2 (|trend| < 0.02 K/yr, |TOA − residual| ≤ 0.3 W m⁻²).
  - **P4 row 4:** 400 ppm T_s 299.63 K, outside 283–293 K (withdrawn as a closing condition on
    2026-11-25, recorded and open with the owner). **2×CO₂ warming +3.65 K**, inside 1.5–6 K
    (recorded). Warming by band: 3.91 K at 0–30°, 3.50 K at 30–50°, 3.32 K at 50–90°. The
    400 ppm run is ice-free (frozen knobs of 2026-11-21: 288.4 K, +11.06 K; r3: 295.6 K,
    +2.96 K).
  - **Bistability (P2 row 6):** `tools/p2_bistab.py slab_t21_400 bistab_cold`: warm branch
    open water everywhere (299.6 K), ice branch fully covered (209.1 K over years 8–12). **Both
    branches hold.**
  - **P4 closed** (owner ruling 2: criteria 1, 2, 3 and 5 met at the gate of de09870, row 4
    recorded). The P4 hand-over section and the two 2026-12-01 entries moved unchanged to
    [P4.md](progress/P4.md) (old lines 162–579); the summary is under "Milestone summaries".
  - The P4 close used the de09870 defaults. The four changes of this round are not in the slab
    pair, so the final gate must show criteria 1, 2, 3 and 5 again (ruling 2).
- **`scripts/check`** (working tree with the four changes, idle machine, 2026-12-04 ~12:00 UTC):
  fmt and clippy clean; 155 tests pass, 0 fail, 7 ignored. **OK.**
- **Viewer check** (P1 row 7; extension rebuilt from the working tree with `./run --build-only`,
  owner's double-precision Godot 4.3): `godot4 --headless --path godot --quit-after 600 --
  --case=testworld_t21 --run` loads the world and advances 1411 steps (19.6 days, 133–145
  steps/s), exit 0, no errors. **Pass.** `testworld_t21.toml` does not have the case changes
  yet (they wait for question 15).
- **testworld_t42_slab50** (P2 row 5, de09870 binary, case as of 14:37 UTC on 2026-12-03,
  before the sponge and diffusion lines were added; climatology years 10–15; ended 06:28 UTC):
  - G **1.78** (4.2°S 165.9°E, 4.9 mm/day; the P2 value was 1.71); pass;
  - EF over ice-free ocean: 0 cells (2774 EF ocean cells, all with ice); pass;
  - perennial ice (annual concentration ≥ 0.95): 2542 cells, annual-mean `tos` ≤ 271.367 K,
    none above T_f + 0.1 K; pass;
  - equilibrium: net TOA − closure residual −0.71 W m⁻² over the last 5 years (the P2 value
    was −0.79; the P2 limit was ±1 W m⁻²). The case writes one diagnostics row a year, so the
    T_s trend of §9.5.2 cannot be formed from annual means. Under the current rule (10 years,
    ±0.3 W m⁻², open question 12) the TOA part gives −0.94 W m⁻² and would fail. The P2 row
    was accepted under the earlier rule, and the result has not changed. The current rule
    would need daily diagnostics and a longer run.
- Threads: in the night of 2026-12-03 the sponge year, the r3 continuation, the wind run and a
  regress with 4 jobs ran on top of the 16 overnight threads, above the 16-thread limit. The
  regress was stopped and restarted with `--jobs 1`.

## 2026-12-04/05 — P5: owner decision on question 15; step 0 (step 2 write-up, radiation interval, run-health record, P7 proposal), cost, two gates (branch `p5-earth-gate`)

**Owner decision on question 15 (2026-12-04; recorded here).**
- **Rulings:**
  1. The stop was correct, and the four-year diagnostic settles it: r1 itself fails the T21
     shape row in one year of four. The T21 shape row is no longer a stop condition. The
     criterion is unchanged: it is decided at T42, per year and in the 5-year mean.
  2. Option (a): the gate runs with all changes. A control gate runs beside it (step 3).
  3. Steps 1a, 1b, 1c, 3a, 3b, 3c are accepted as reported. S_c 8.8 stays. The snow row is
     expected to fail and is recorded as a limitation (snow mass).
  4. testworld_t42_slab50: accepted as recorded (unchanged from the accepted P2 result). Its
     rerun with the final settings writes daily diagnostics.
  5. Nothing heavy starts before the slab pair ends. The gate does not start before the cost
     decision of step 2.
  6. Numerical safety: the spectral Courant number is a stability limit, not a calibration
     value, and the safe time step depends on the planet. A run outside the limit must not pass
     unnoticed. Step 0 adds a run-health record now; the rest is a proposal for P7.
- **Step 0** (light work while the slab pair runs): the missing step 2 section (what was
  optimised, the bitwise check, the profile before and after, `scripts/check` and the viewer);
  radiation at an interval as an option, off by default and bitwise identical when off
  (held heating rates and surface fluxes, 1 h; doc comment on the zenith angle and the model
  compared with; column test of energy closure); the run-health record (spectral Courant number
  every step: maximum with level, latitude and day, fraction of steps above 0.8; top-level
  wind maximum, closure residuals, largest humidity-fixer correction; scorecard prints it with
  pass / warning / fail; abort after a proposed number of consecutive steps above 1.0; the two
  gates run with the abort off); a proposal only for P7 (time step chosen or shortened by the
  model, a half-time-step comparison for every new planet, range checks of T and p against the
  validity of the radiation and saturation formulas), with the gaps under "Open questions".
- **Step 1** (when the slab pair ends): equilibrium by §9.5.2, T_s and warming for row 4, the
  warm branch of the bistability test; if equilibrated, close P4 as ruled on 2026-12-03.
- **Step 2** (cost, idle machine): T42 L26, 8 threads, the binary and case of the gate rerun with
  the run-health record on. At most 30 min per model year: no radiation interval, report the
  margin. Above 30: one T21 1 + 1 run with the 1 h interval against t21_check (hard filters,
  P4 criteria 1–2, diurnal range row, energy closure); if these pass, the interval goes into both
  gates and the cost is measured again; if one fails, stop.
- **Step 3** (two gates in parallel, T42 L26 Earth AMIP 1 + 5 years, 6 threads each): gate A all
  changes; gate B the same without `temperature = "pressure"`. Rule fixed now: A is the result if
  it meets P4 criteria 1, 2, 3, 5 and fails at most two P5 rows; B replaces A only if A does not
  and B does; if both do, A stays and B measures what the diffusion does; if neither: stop, no
  new variant. A year of the chosen gate above 0.8 is reported with level and latitude; the step
  is not changed without a ruling.
- **Step 4** (after the gate): P2 land reruns with the final settings, regress references where a
  default changed (patches), completion-plan step 6, the P5 report. No P6.
- **Stop if:** slab pair not equilibrated or warm branch fails; the radiation interval fails its
  column test or the T21 comparison; the run-health record changes a result; neither gate meets
  the rule; a run is unstable; regress regresses where it must be identical.
- **Rules unchanged:** ≤ 16 threads (counted before each launch), cost on an idle machine, Earth
  targets only, nothing chosen by the 2×CO₂ warming or an aquaplanet temperature, no criterion
  weakened, SPEC.md not edited, P5 thresholds unchanged, no cloud retuning.
- **Owner's timing note (this session):** no model run before 23:35 local time on 2026-12-04.

### Step 1 — already done before this decision arrived

The slab pair had ended (11:55 UTC on 2026-12-04) and was reported in the 2026-12-03/04 entry,
"Step 0 — overnight runs": both runs equilibrated by §9.5.2 (trends +0.0094 / −0.0091 K/yr,
TOA − residual −0.019 / +0.041 W m⁻²), 400 ppm T_s 299.63 K (outside 283–293 K, open with the
owner), 2×CO₂ +3.65 K; the warm branch holds (open water everywhere, 299.6 K) and the ice branch
holds (209.1 K, full cover). P4 was closed then as ruled on 2026-12-03; the status table, "READ
THIS FIRST" and the archive ([P4.md](progress/P4.md)) were updated in that entry. Nothing is
repeated here; no slab run was running when this session started.

### Step 2 of 2026-12-03 — cost optimisation, bitwise identical (the missing section)

**What was optimised** (no change of arithmetic; only the order of independent work):
1. Semi-Lagrangian humidity transport (`primitive/semi_lagrangian.rs`): the 26 levels are
   advected in parallel (before: one level after the other, rows parallel inside each); the
   Cartesian wind components are built in parallel over rows; the departure-point
   interpolation finds the four neighbour indices once for the three wind components
   (`bilinear3`, the same arithmetic per component); the scatter back to `[lev][point]` is
   parallel over levels.
2. Tracer masses for the fixers (`grid_tracer_mass_ps`): p_s is synthesised once per step
   instead of once per mass call; the level sums run in parallel over fixed 1024-point chunks
   with the levels summed in order at each point (fixed order, so the same sums); the
   clipping of negatives and the τ·P update are parallel element-wise.
3. Radiation (`radiation/solver.rs`, `mod.rs`): the clear-sky layer optics and longwave
   transmissions of a column are computed once and reused for the cloud-free layers of the
   cloudy column (adding a zero cloud optical depth is bitwise the same) and for the second
   solve of the CRE split (`fluxes_again`, test `fluxes_again_is_bitwise_a_fresh_call`).
4. Profiling only: per-scheme thread-time counters in the physics driver and a separate
   `sl_transport` phase in `toyclim bench` (the clock is read, nothing else).

**Bitwise check** (`out/p5/G/bitwise/`): 2 model days of the gate case from the stage-F gate's
final restart (step 210 384), 4 threads, binary of de09870 against the optimised binary:
**665 files compared (fields, stations, restart arrays, `diagnostics.csv`; `meta.json` and
`restart.json` excluded for the git hash), 0 differ.** Wall time 60.5 s → 39.1 s on a loaded
machine (−35 %). `scripts/regress --against 7d5da9c` (2026-12-03/04 entry) ran on the optimised
code and passed: all six cases identical at 1 and 4 threads.

**Profile before and after** (T42 L26 Earth AMIP, `toyclim bench`):

| | before (step 1a, de09870, 8 threads, idle) | after (this session, 8 threads, idle) |
|---|---|---|
| ms per step | 59.4 | 47.57 (median of 8 tries, 47.32–47.66) |
| min per model year | 34.5 | **27.8** (27.65–27.85) |
| physics | 37.0 ms (62.3 %) | 28.4 ms (60.1 %) |
| implicit solve incl. semi-Lagrangian transport (before) / transport alone (after) | 15.1 ms (25.4 %) | 10.4 ms (22.1 %) |

The "implicit" phase of step 1a contained the semi-Lagrangian transport (it was timed with
the semi-implicit solve); the new profile times it separately (`sl_transport`). Physics by
scheme (thread time, share of physics; 4-thread loaded profile of 2026-12-03,
`out/p5/G/cost/`): radiation 50 %, SBM 20 %, column set-up and copy-out 7.5 %, boundary layer
8.7 %, clouds 6.3 %, dry adjustment 4.5 %, the rest < 2 % each.

`scripts/check` (fmt, clippy, 155 tests) and the viewer check passed on this code on
2026-12-04 (2026-12-03/04 entry, step 0); they are run again on this session's code below.

### Step 0a — radiation called at an interval (option, off by default)

- `[radiation] interval = "1h"` (semigray / two-stream scheme only); absent or "0" = every physics
  step, and then the code path is the old one (`TwoStream::apply` returns early into
  `apply_held` only when the interval is positive). Code: `physics/radiation/held.rs`.
- A full solve runs in the first physics step of each interval (⌊t/I⌋ changed since t − Δt) and
  whenever the held block is empty. It solves with a horizontal top flux of 1, so its shortwave
  results are per unit of incoming flux.
- Held per column (a new per-column block in the driver, `ColumnScheme::held`, saved in the
  restart's `physics_memory` after the cloud memory): shortwave heating per layer and band fluxes
  at the surface per unit incoming flux, longwave heating per layer, longwave down at the surface,
  OLR, the surface emission the call saw, the cloud and clear-sky diagnostics.
- Between calls the shortwave is the held per-unit values times the current S·μ₀; the
  longwave is held. **Zenith angle:** the call uses μ₀ at the call time (clipped below at
  `mu_min` = 0.05, as every step does), so a call in darkness solves with the low-sun path and a
  sunrise inside the interval gets low-sun transmissivities; between calls only the incoming flux
  follows the sun. **Compared with:** ECMWF's IFS, where the full radiation runs hourly (earlier
  every 3 h) and the shortwave is updated every step from the transmissivities of the last call
  and the current solar zenith angle, with the longwave held (IFS Documentation Cy28r1 Part IV;
  ECMWF memos on the radiation grid and the reorganisation of the radiation calculations; Hogan
  & Bozzo 2015, ECMWF Tech. Memo, on the error of a fixed μ₀ over 3 h). These were seen through
  search summaries, not read in full (listed under "Not read").
- **Energy.** Atmosphere and surface use the same held numbers. If a tile's band albedo
  changed since the call, the difference in absorbed shortwave is reflected to space (removed
  from `asr` and the TOA net); the change of the tiles' emission σT_s⁴ since the call leaves at
  the top (added to `olr`), as SPEC.md §9.4.1 has it for the surface solve's linearised change.
- **Column test** `held_radiation_closes_energy_between_calls` (3 h of 15-min steps, interval
  1 h, sunrise after the first call, surface warming 0.7 K and albedo rising every step): every
  step closes TOA net = atmospheric heating + surface absorption to 1e-6 W m⁻² (pass); calls at
  0, 1 h and 2 h exactly; shortwave after sunrise before the next call. **Pass.**
- A restart from a run without the held block starts the block empty (a call in the first
  step); a restart of a run with it is bitwise continued (the block is in `physics_memory`).

### Step 0b — run-health record (diagnostic only)

- Code: `primitive/health.rs`. Every step, from the winds the explicit dynamics uses (the n
  level): the spectral Courant number C = |v|max Δt √(M(M+1)) / a with |v| = √(u² + v²), its
  maximum with level, σ, latitude, longitude and day; steps with C > 0.8 and > 1.0 and their
  fractions; the longest run above 1.0; the daily maximum of C (for per-year values); the
  top-level wind maximum; the largest single-step humidity-fixer correction (clipping +
  semi-Lagrangian mass fixer + spectral negative fixer) as a fraction of the vapour mass. The
  runner adds the energy closure of the atmosphere and the water closure (atmosphere and system)
  of the run segment, computed as `tools/scorecard.py` does, and writes the record to
  `meta.json` (`run_health`) and `run_health.json` at every output step, at the end, and before
  an abort.
- `tools/scorecard.py` prints the record after the checks (any suite) with pass / warning /
  fail: Courant max and per year pass ≤ 0.8, warning ≤ 1.0, fail above; longest run above 1.0
  fails at the abort length; top-level wind warning above 150 m s⁻¹ (§9.8 sponge trigger);
  closures fail above 0.5 W m⁻² and 1e-3 mm/day; fixer step warning above 0.1 % of the vapour
  mass. It is reported, not counted as an acceptance row.
- **Abort:** `[dynamics] courant_abort = N`, default **N = 24** consecutive steps with C > 1.0
  (0 = off). Reasoning (also in the module documentation): for C slightly above 1 the
  leapfrog's computational mode at the truncation wavenumber grows by C + √(C² − 1) per step
  (1.15 at C = 1.01, 1.37 at 1.05), while the ∇⁸ hyperdiffusion damps that wavenumber by
  1/(1 + 2Δt/τ_h) = 0.83 per step at T42. Single steps just above 1.0 are damped, which is why
  the T42 Earth runs at 1.01 were stable. A violation of a few per cent held for 24 steps
  (6 h at T42, 12 h at T21) amplifies a grid-scale mode by about 1.13²⁴ ≈ 20 even after the
  damping: that is a flow outside the scheme's limit, not a gust. The two gates set
  `courant_abort = 0`.
- Not in the restart: a continued run starts a new record (it cannot change a result).
- Test `courant_peak_level_and_abort` (peak level, latitude, longitude, the value against the
  formula, the abort after three steps above 1.0 with N = 3, off with 0): pass.
- **Bitwise:** the build with the record and the radiation option (`out/p5/toyclim_h1`) against
  the build before them (`toyclim_g3`, all four changes of 2026-12-03), both from a cold start
  (`out/p5/H/bitwise/`, compare every file except `meta.json`, `restart.json`,
  `run_health.json`): gate case (T42, 2 days; g3 on 4 threads, h1 on 8) **490 files, 0 differ**;
  T21 check case (30 days, 4 threads each) **781 files, 0 differ**. The record changes no result,
  and the radiation option off is the old path.
  - First attempt: h1 rejected `courant_abort` in the schema-2 `[dynamics]` block (a second
    struct, `config/v2.rs`, lowers it); fixed, rebuilt, rerun.
  - The 2-day record of gate A: C max 0.486 (81.0 m/s at σ 0.0072, 9.8°S, day 0.80), no step
    above 0.8; top-level wind 69.1 m/s; largest fixer step 0.010 % of the vapour mass; segment
    closures from the cold start: energy −0.150 W m⁻², water −2.8e-3 mm/day (a 2-day spin-up
    from the jw06 state; the gates report the closure over their climatology window).
- Housekeeping: `primitive/mod.rs` had grown to 792 lines with the step-3c code; the T
  diffusion reference (`tdiff.rs`) and the semi-Lagrangian step and fixer (`sl_step.rs`) moved
  to their own files unchanged (656 lines).

### Step 2 — cost on an idle machine: 27.8 min per model year, no radiation interval

Binary `out/p5/toyclim_h1` (the gate binary), case `out/p5/H/cost/gate_a_60d.toml` (the gate A
case: sponge, pressure diffusion, run-health on, abort off; 60 days from a cold start),
`toyclim bench`, 8 threads, script `out/p5/H/cost/idle_bench.sh` (starts only when no Godot job
runs and the 1-minute load is below 1.0 at two checks 30 s apart; samples the other processes
every 5 s during the bench).

- Two earlier attempts were invalid: another session's headless Godot checks (≈ 9 cores) ran
  during them (52.1 and 61.9 ms/step, load up to 14). They are not used.
- Eight tries between 00:48 and 01:44 on 2026-12-05, all on an idle machine (no other process
  above 30 % of a core in any sample; the script's own filter wrongly counted the bench itself,
  whose name `top` truncates to "toyclim+", so it labelled all eight "interfering": the samples
  contain only that name; the script now excludes the bench by its PID): **47.32 – 47.66 ms/step, median 47.57 ms/step = 27.8 min per model
  year** (35 064 steps). Profile (try 1): physics 28.4 ms (60.1 %; radiation 51 % of it),
  semi-Lagrangian transport 10.4 ms (22.1 %), spectral dynamics 5.8 ms, diffusion 1.8 ms.
- **At most 30: the gates run without a radiation interval. Margin 2.2 min per model year
  (7.3 %).** The T21 interval check was therefore not run; the option stays off by default and
  untested in 3-D.
- Run-health of the 60 days: C max 0.671 (111.8 m/s at σ 0.192, 40.5°, day 34.2), no step above
  0.8; top-level wind 69.1 m/s.

### Step 3 — two gates: A meets the rule and is the result; B meets it too and measures the diffusion

Both from a cold start (jw06), T42 L26 Earth AMIP 1 + 5 years (2191.5 days), binary
`out/p5/toyclim_h1`, 6 threads each in parallel (12 of 16; nothing else running at the launch,
01:44 on 2026-12-05), abort off (`courant_abort = 0`). Cases `cases/bench/p5_gate/t42_gate_a.toml`
(all changes: frozen defaults, S_c 8.8, sponge, `temperature = "pressure"`) and
`t42_gate_b.toml` (the same without `temperature = "pressure"`). Both ended with exit 0, no NaN,
after 16 780 s (A) and 16 632 s (B). Climatology years 2–6 (7306 samples). Output
`out/p5/H/gates/`, analysis `out/p5/H/gates/analyze.sh`.

**P4 criteria 1, 2, 3 and 5, mean of years 2–6 (`tools/scorecard.py --suite earth_energy`): both pass.**

| criterion | A | B | range |
|---|---|---|---|
| 1 planetary albedo | 0.304 | 0.303 | 0.27–0.33 |
| 1 OLR | 232.4 | 232.5 | 228–250 |
| 1 net TOA | +4.45 | +4.51 | ±8 |
| 2 SW / LW CRE | −52.7 / +27.0 | −52.5 / +26.9 | −30 to −60 / +15 to +35 |
| 3 total cloud cover | 0.678 | 0.677 | 0.5–0.75 |
| 3 shape row (years 2–6) | pass | pass | |
| 5 energy closure (atmosphere) | **0.02** W m⁻² | 0.30 W m⁻² | ≤ 0.5 |

**Shape row per year (`tools/p5_shape.py --years 6`, `out/p5/H/gates/shape.txt`): every year
passes in both gates.**

| year | A: cover / 57–80°N / N max (lat) / S max (lat) | B: cover / 57–80°N / N max (lat) / S max (lat) |
|---|---|---|
| 1 | 0.675 / 0.686 / 0.719 (57.2°) / 0.817 (46.0°) | 0.675 / 0.687 / 0.710 (54.4°) / 0.826 (48.8°) |
| 2 | 0.678 / 0.699 / 0.733 (54.4°) / 0.811 (46.0°) | 0.679 / 0.701 / 0.720 (57.2°) / 0.820 (46.0°) |
| 3 | 0.678 / 0.702 / 0.731 (57.2°) / 0.805 (46.0°) | 0.680 / 0.707 / 0.737 (57.2°) / 0.822 (46.0°) |
| 4 | 0.681 / 0.707 / 0.720 (60.0°) / 0.819 (48.8°) | 0.678 / 0.700 / 0.736 (54.4°) / 0.803 (46.0°) |
| 5 | 0.678 / 0.692 / 0.720 (54.4°) / 0.808 (48.8°) | 0.678 / 0.701 / 0.732 (54.4°) / 0.819 (46.0°) |
| 6 | 0.677 / 0.698 / 0.722 (54.4°) / 0.830 (46.0°) | 0.679 / 0.689 / 0.733 (54.4°) / 0.813 (48.8°) |
| **2–6** | **pass** 0.678 / 0.700 / 0.722 (54.4°) / 0.813 (46.0°) | **pass** 0.679 / 0.699 / 0.729 (54.4°) / 0.815 (46.0°) |

Every northern and southern maximum is a local maximum; subtropical minima 0.50–0.54; ITCZ
0.82–0.84 (CERES: N max 0.759 at 57.2°, S max 0.930 at 60.0°).

**P5 scorecard, mean of years 2–6 (`tools/scorecard.py --suite earth_amip`, `tools/p5_rows.py`,
`out/p5/H/gates/rows.md`), with the stage-F gate F for comparison.**

| P5 row | A | B | F (stage F, 2026-12-03) |
|---|---|---|---|
| global P 2.4–3.4 | ✓ 3.16 | ✓ 3.17 | ✓ 3.18 |
| zonal P corr ≥ 0.85 | ✓ 0.876 | ✓ 0.866 | ✓ 0.878 |
| tropical peak 5–9 | ✓ 6.79 at 7° | ✓ 6.75 at 7° | ✓ 6.63 at 7° |
| subtropical minima < 2.5 | ✓ 1.88 / 1.90 | ✓ 1.93 / 1.95 | ✓ 1.95 / 1.99 |
| P map corr ≥ 0.60 | ✓ 0.797 | ✓ 0.784 | ✓ 0.793 |
| land T2m RMSE ≤ 4.5 K | ✓ 3.80 (bias +3.04) | ✓ 3.87 (+3.11) | ✓ 4.02 (+3.18) |
| Jul−Jan T2m corr ≥ 0.90 | ✓ 0.976 | ✓ 0.978 | ✓ 0.969 |
| Jul−Jan amplitude 0.75–1.3 | ✓ 0.933 | ✓ 0.940 | ✓ 0.924 |
| SLP DJF / JJA corr ≥ 0.60 | ✓ 0.899 / 0.944 | ✓ 0.910 / 0.909 | ✓ 0.899 / 0.954 |
| jets 200 hPa 30–55 at 25–45° | ✓ 41.3 at 38°N, 47.2 at 35°S | ✓ 40.8 at 38°N, 47.5 at 32°S | ✓ 39.3, 45.9 |
| monsoon ≥ 3 | ✓ 15.51 | ✓ 16.10 | ✓ 16.35 |
| Köppen main ≥ 60 % | ✓ 74.7 % | ✓ 73.7 % | ✓ 74.3 % |
| named regions | ✓ all nine | ✓ all | ✓ all |
| diurnal range | ✓ Sahara 12.2, tropical ocean 0.46 K | ✓ 12.2 / 0.46 | ✓ 12.1 / 0.48 |
| NH snow Feb 35–58 / Aug < 10 | **✗ 27.9** / 0.9 | **✗ 27.7** / 1.2 | ✗ 23.7 / 0.8 |
| G ≤ 2.0 | ✓ **1.54** at 18.1°N 42.2°E | ✓ 2.00 at 4.2°S 67.5°W | ✗ 2.12 (Amazon cell) |
| energy closure ≤ 0.5 | ✓ 0.02 | ✓ 0.30 | ✓ 0.30 |
| water closure ≤ 1e-3 mm/day | ✓ 7.6e-7 | ✓ 2.6e-6 | ✓ 6.3e-7 |
| cost ≤ 30 min per year | ✓ **27.8** (step 2, idle, 8 threads) | ✓ (same binary; the diffusion option is not in the profile) | ✗ 34.5 idle |
| **rows passed** | **18 / 19** | **18 / 19** | 16 / 19 |

The scorecard's own cost row reads the wall time of the run (46.6 / 46.2 min per year, two
6-thread gates side by side) and prints a fail. That is not the measurement the row asks for
(T42 L26, 8 threads, idle machine); the row is decided by step 2. Counted with the scorecard's
reading instead, both gates fail two rows (snow, cost): the rule's outcome is the same.

Sweep numbers (`tools/p5_score.py`, years 2–6): J 20.86 (A) and 19.34 (B); 20°S–20°N net CRE
−39.1 / −38.5 (CERES −14.4); E1–E8 A 2.07 2.47 0.83 1.01 0.65 2.80 0.70 0.00.

**The rule.** A meets P4 criteria 1, 2, 3 and 5 and fails at most two P5 rows (snow only on the
step-2 cost; snow and cost on the scorecard's reading), so **A is the result**. B meets the rule
as well, so A stays and B is the measure of the diffusion:
- G: 1.54 (A) against 2.00 (B). The Amazon cell's 5-year ratio is 1.35 in A (6.45 against 4.77
  mm/day in its neighbours) and 2.00 in B (10.09 against 5.05). In A, G peaks at 18.1°N 42.2°E
  (Asir, the P4 frozen gate's location); in B, at the Amazon cell.
- Per year (`tools/p5_gcell_years.py`, 5-day snapshots), cell ratio, A: 1.10, 1.61, 1.77, 1.43,
  1.15, 1.20. B: 1.82, 2.65, 1.77, 1.62, 1.55, 2.18. The per-year G from 73 snapshots is noisier
  (A 3.0–5.4, B 2.6–4.3, at scattered places; a one-year mean of 73 snapshots is not the
  climatology the row uses).
- Atmospheric energy closure: 0.02 (A) against 0.30 W m⁻² (B). Everything else is within the
  run-to-run spread: albedo, OLR, CRE, cover and shape differ by ≤ 0.002, ≤ 0.2 W m⁻² and
  ≤ 0.01. J is 1.5 lower in B (E1, E2 and E6 slightly lower).

**Run health (the record, years by 365.25 days; figure `docs/figures/P5/gates_ab_health.png`).**

| | A | B |
|---|---|---|
| spectral Courant max | 0.838 (139.6 m/s, σ 0.139, 40.5°S 67.5°E, day 593.7) | 0.821 (136.8 m/s, σ 0.139, 37.7°S 118.1°E, day 974.2) |
| per year | 0.759, **0.838**, **0.838**, 0.772, 0.751, 0.771 | **0.808**, 0.784, **0.821**, 0.800, 0.800, 0.767 |
| steps above 0.8 / 1.0 | 250 / 0 of 210 384 (0.12 %) | 38 / 0 (0.02 %) |
| days with a step above 0.8 | 544, 592, 593, 594, 597, 742 | 190, 974 |
| top-level wind max | 69.1 m/s (12.6°S, day 0.7, spin-up) | 69.0 m/s |
| energy / water closure, whole run | −0.022 W m⁻² / −1.25e-6 mm/day | −0.300 / −2.33e-7 |
| largest fixer step | 0.0102 % (day 0, the cold start) | 0.0102 % |

- **A, the chosen gate, has C > 0.8 in years 2 and 3** (owner rule: report with level and latitude,
  no change of the step without a ruling). Year 2: 0.838 at σ 0.139 (about 140 hPa, near the top of
  the jet core), 40.5°S 67.5°E, day 593.7 (mid-August, southern winter);
  the five days above 0.8 in year 2 are one southern-winter jet episode (days 592–597) and one
  in late June (day 544). Year 3: 0.838 (139.5 m/s) at σ 0.163
  (about 165 hPa), 43.3°N 154.7°E (the northwest Pacific jet), day 742.3 (mid-January, northern
  winter). The record keeps the location of the run's maximum only; this one comes from a
  deterministic rerun of gate A (cold start to day 735, then days 735–750 with a new record,
  `out/p5/H/gates/c3/`): its daily maxima are identical to gate A's to the last digit (days
  540–545 and 742 checked), and its day-593.66 peak is the same point.
- Nothing above 1.0 in either gate; the longest run above 1.0 is 0 steps, so the abort (off
  here) would not have fired. The Δt was not changed.
- The figure: upper panel, the daily maximum of the spectral Courant number for 6 years, A blue
  and B orange; both stay mostly at 0.45–0.75 with excursions to 0.8 in southern winter, none
  near the 1.0 line; the first weeks rise from 0.4 (spin-up). Lower panel, the Amazon cell's
  annual ratio per year: A below B in five of six years (equal in year 3), A never above 2.

### Step 4 — after the gate: P2 land reruns, regress, completion-plan step 6

Final settings = gate A: the frozen defaults, S_c 8.8, and in the Earth and world cases the
sponge and `temperature = "pressure"`. The P2 cases already had both lines (added on
2026-12-03); binary `out/p5/toyclim_h1`; `out/p5/H/step4/`.

- **land_world_t21** (P2 rows 2–3; 3 years T21, 8 threads, 1051 s): system water budget
  **7.3e-7 mm/day** (≤ 1e-3) and system energy closure **0.14 W m⁻²** (≤ 0.5). **Pass** (with
  de09870 on 2026-12-04: 1.8e-6 and 0.12). G 1.50; spectral Courant max 0.355; fixer
  0.39 % per day.
- **testworld_t42_slab50** (P2 row 5; 15 years T42, 8 threads, now with daily diagnostics as
  ruled; 26 246 s; `tools/p2_slab_rows.py`, new, which reproduces the de09870 run's numbers
  exactly: G 1.78, 2774 EF ocean cells, 2542 perennial cells ≤ 271.367 K):
  - G **1.44** (7.0°S 42.2°E); EF over ice-free ocean: 0 cells (2797 EF ocean cells, all
    with ice); perennial ice: 2585 cells, annual-mean `tos` ≤ 271.369 K, none above
    T_f + 0.1 K. **These three parts pass.**
  - **Equilibrium (new, from the daily diagnostics): not equilibrated.** `tools/equilibrium.py`,
    last 10 years: T_s trend **−0.146 K/yr** (limit 0.02), TOA − residual −1.10 W m⁻² (limit
    ±0.3). Under the P2 rule of the time (5 years, ±1 W m⁻²): trend **−0.087 K/yr** (fails),
    TOA − residual −0.78 (passes). Annual-mean T_s, years 1–15: 282.40, 279.59, 278.12,
    276.93, 276.40, 275.89, 275.56, 275.34, 275.24, 275.02, 274.82, 274.78, 274.71, 274.63,
    274.47 K; annual net TOA (from `cum_toa_net`) −4.39 … −1.09 (year 9) … −0.82 (year 15).
    Climatology (years 10–15): T_s 274.55 K and sea-ice fraction 0.232, against 275.08 K and
    0.227 in the de09870 run (S_c 15 there, no sponge, T diffused along σ).
  - Figure `docs/figures/P5/slab50_rerun_ts.png`: upper panel, global-mean T_s from the daily
    rows (thin, with the seasonal cycle of about 4 K), the annual means (dots) and the de09870
    run's yearly rows (squares, single January instants). The annual means decay
    exponentially from 282 K and still fall by 0.1–0.15 K per year at the end. The old run's
    January instants lie near the rerun's seasonal minima, so it was likely on a similar path,
    which its one row a year could not show. Lower panel, annual net TOA: negative every year,
    shrinking from −4.9 to −0.4 to −0.8 W m⁻².
  - Reading: a 50 m slab with sea ice started warm (jw06) is not equilibrated after 15 years.
    The run is stable. Under ruling 4 the row stays accepted as recorded; the measured trend
    goes to the owner (question 17). Not a stop condition of this decision.
- **Regress** (`scripts/regress --against de09870 --threads "1 4" --jobs 1`, `out/p5/H/regress_de09870_b.log`): **PASS.** All six cases identical to de09870 at 1
  and 4 threads and thread-independent (120–348 files each).
  - New reference patch, for the owner's sign-off: `scripts/regress_ref_patches/testworld_t21.sed`
    adds `snow_cover_scale = 8.8` under `[surface.land]` of the reference copy (the default
    changed from 15 on 2026-12-03; the only regress case with land snow). The other five cases
    have no land and need no patch.
  - `scripts/regress_compare.py` now leaves out the run-health record (`run_health.json` and the
    `run_health` key of `meta.json`), which the reference build does not write. Its neutrality
    is the step 0b bitwise check.
  - The first attempt (`out/p5/H/regress_de09870.log`) failed on exactly these two points: the
    patch put the key under `[surface]` (the reference build rejected it), and the comparator
    counted the run-health file and key. No result file differed in any case.
  - Not changed: `testworld_t21.toml` (the regress and viewer case) keeps T diffused along σ and
    no sponge. de09870 cannot run `temperature = "pressure"`, so adding the gate settings to it
    would make it uncomparable; they are case settings, not defaults. For the owner: add them
    with the next reference commit, or keep the case as the regress base.
- **Completion-plan step 6** (SPEC.md §9.6 step 6, record only):
  - APE Control T42 and the bistability pair were run with the frozen physics on 2026-12-03/04
    (2026-12-03/04 entry, "Step 0 — overnight runs"): APE easterlies, peak westerlies 8.0 /
    7.9 m/s, P − E, closure and G pass, westerlies 35–60° −3.17 m/s (question 6, accepted);
    bistability: warm branch open water (299.6 K), ice branch full cover (209.1 K). This round's
    changes do not reach those cases (the sponge and the pressure diffusion are Earth and world
    case lines; S_c acts on land snow and the cases have no land), so they were not rerun.
  - The P2 instellation sweep (P2 acceptance 6, *record*; `cases/bench/p5_step6/sweep_{98..88}.toml`,
    `out/p5/H/sweep/`, table `out/p5/H/sweep/table.txt` from `tools/p2_sweep_table.py`, figure from `tools/p2_sweep_fig.py`): T21 L26
    slab 50 m with the frozen P5 defaults; every member continues the equilibrated 400 ppm warm
    state (`out/p5/F/rerun/slab_t21_400`, year 45, 299.63 K at 100 %) for 15 years (46–60), with
    luminosity and instellation scaled together; climatology years 51–60; ice edge = most
    equatorward latitude with zonal annual-mean sic ≥ 0.15. Two threads per member; all six exit
    0. Run health: Courant max 0.59–0.72, no step above 0.8.

    | S / S₀ | T_s (51–60) [K] | ice fraction | ice edge N / S | trend last 5 / 10 yr [K/yr] | year 60 [K] |
    |---|---|---|---|---|---|
    | 100 % (parent, years 36–45) | 299.63 | 0.000 | none | −0.009 / +0.009 | 299.56 (year 45) |
    | 98 % | 297.22 | 0.000 | none | −0.013 / −0.011 | 297.18 |
    | 96 % | 294.91 | 0.000 | none | −0.018 / −0.025 | 294.83 |
    | 94 % | 292.29 | 0.011 | 74.7° / 80.3° | −0.010 / −0.079 | 292.05 |
    | 92 % | 286.79 | 0.115 | 58.1° / 58.1° | −0.418 / −0.572 | 284.62 |
    | 90 % | 279.42 | 0.239 | 41.5° / 41.5° | −1.263 / −1.307 | 273.54 |
    | 88 % | 263.17 | 0.465 | 19.4° / 19.4° | −6.174 / −4.378 | 239.09 |

    - Figure `docs/figures/P5/instellation_sweep.png` (opened). Upper panel, global annual-mean
      T_s from the daily diagnostics: the 100 % parent is flat near 299.6 K over years 30–45;
      98 % and 96 % settle within about 5 years at 297.2 and 294.9 K; 94 % flattens near 292 K
      after about 8 years; 92 % and 90 % keep cooling at a slowly decreasing rate (to 284.6 and
      273.5 K at year 60); 88 % cools faster each year after year 54 (to 239 K at year 60), the
      runaway of the ice–albedo feedback. Lower panel, global sea-ice fraction at each year-end
      output (instantaneous, so it carries the season of the output day): zero at 98 % and 96 %,
      about 0.02 at 94 %, levelling near 0.16 at 92 % from year 55, rising steadily to 0.37 at
      90 % and accelerating to 0.79 at 88 %.
    - Reading (record, nothing chosen from it): 98–94 % are equilibrated by the §9.5.2 trend
      test (|trend| < 0.02 K/yr over the last 5 years; the 10-year trend of 94 % still carries
      the first years). 92 % and 90 % are not equilibrated after 15 years and their tabulated
      edges are transient; 88 % is heading to a snowball (ice cover 0.79 and accelerating at
      year 60). The warm branch at the frozen defaults therefore loses stability between 94 %
      and 92 %, or, if 92 % levels off (its ice fraction is flat over years 55–60 while T_s still
      falls 0.4 K/yr), between 92 % and 88 %. Pinning the point would need the 92 % and 90 %
      members run on; that is not part of this decision and is left for the owner.

### The P5 report

**P5 is met under the SPEC.md rule** (§9.6 P5: "continue with P6 only if at most two rows
fail"): the gate (gate A, T42 L26 Earth AMIP 1 + 5 years, mean of years 2–6) fails **one** of
the 19 rows, NH snow cover. With the scorecard's own cost reading (the parallel run's wall time)
it fails two, snow and cost; the step-2 idle measurement (27.8 min per year on 8 threads) is the
row's definition. The same gate meets P4 criteria 1, 2, 3 (shape row in every year) and 5.

- Failing row, NH snow (February 27.9 million km², range 35–58; August 0.9 passes): evidence
  under question 18. Ruled a limitation (snow mass) by the owner on 2026-12-04 (ruling 3).
- §9.8 conditional items checked for it on 2026-12-03 (step 4f of the 2026-12-02/03 entry): none
  covers snow cover. The knob in `docs/tuning.md` (S_c) is at the lower end of its sourced range.
- The §9.8 time-step item: the spectral Courant number of the gate is above 0.8 in years 2
  and 3 (0.838 at σ 0.139, 40.5°S, and at σ 0.163, 43.3°N), on 6 days in 6 years, never above
  1.0. Reported; the step is not changed without a ruling (owner rule of 2026-12-04).
- Recorded and not acceptance rows: tropical net CRE −39.1 (CERES −14.4), a structural limit on
  the P6 risk list (owner, 2026-12-03); the 30-class Köppen agreement 43.9 % (main groups 74.7 %;
  `docs/scorecards/P5_earth_amip_gate_a_2026-12-05.json`).
- Not done: the T21 cost (a *record* item of the cost row) was not measured on an idle machine
  in this round; the maps, cross sections and the ten-city station distributions of the
  *record* list are not produced as a set (the gate writes the fields and 12 stations).
- P6 is not started (owner).

### Step 0c — proposal for P7: a planet outside Earth's range must not run silently wrong (nothing implemented)

What SPEC.md already requires: P-5, a run outside the envelope refuses or warns loudly (in P0
this was implemented as warnings only); §9.4.4, abort when q > 0.1 on 100 consecutive steps;
§9.8, reduce Δt for a case whose spectral Courant number exceeds 0.8 (by hand, after the
fact); §9.3.2, default steps 15 min at T42 and 30 min at T21; P7 compares with published
benchmarks but has no numerical check of its own; P11 brings k-tables for thin and thick
atmospheres. Proposal:

1. **Time step chosen by the model.** `dt = "auto"`: before the run, Δt from the truncation
   and a planet-scaled wind estimate (for example the thermal-wind or cyclostrophic scale from
   the equator-to-pole instellation contrast and the rotation rate), rounded down to a divisor of
   the output interval, with the estimate and its inputs written to `meta.json`. **Shortened by
   the model:** when the run-health record shows C > 0.8 for more than a set share of a model
   day, the run stops at the next restart point and continues from that restart with the next
   shorter step of a fixed ladder (15 → 12 → 10 → 7.5 min at T42), recomputing the semi-implicit
   matrices (SPEC.md §5.3) and starting the leapfrog with a forward step. The decision is taken
   only at restart points and written to the record, so a run stays reproducible from its
   config and record. No increase of the diffusion (§9.8).
2. **Half-time-step comparison, standard for every new planet** (`tools/dt_check.py`): from the
   same spun-up restart, one T21 year at Δt and at Δt/2. Compared: global means of T_s,
   precipitation, OLR and planetary albedo, and the zonal means of u and T. Pass when every
   difference is inside the year-to-year spread of the Δt run (or 0.5 K / 5 % where one year
   gives no spread). A failure goes to the planet's report like a failed benchmark; Δt is then
   the smaller one.
3. **Range checks against formula validity**, as counters in the run-health record (fraction of
   column-steps outside each range, and the extreme), with a warning, and an abort only for
   values no formula covers:
   - radiation: the semi-gray fit covers T_s 250–310 K, CO₂ 100–10 000 ppm and p_s 0.3–1 bar
     (2–3 bar extrapolated, recorded errors 23–37 W m⁻²) (P3, docs/radiation/); layer
     temperatures and the window Planck-fraction fit have their own fitted ranges;
   - saturation: one Clausius–Clapeyron curve over liquid with constant L (TJ16 eqs. 1–5) at all
     temperatures; its error grows with the distance from 273 K (the size per range is to be
     measured against a reference formula in P7, not assumed here), and q > 0.1 is outside the
     dilute envelope (already an abort after 100 steps);
   - pressure: surface pressure outside 0.1–10 bar, and model-top pressures where the L26 top
     does not hold the stratosphere (§9.8 "longer levels");
   - temperatures below 100 K or above 400 K anywhere: abort (no scheme was calibrated there).
4. **Envelope check at load time**, turned from warnings into refusals for the hard limits of
   P-5 (with an explicit `allow_outside_envelope = true` that the record and every scorecard
   then print).

**Gaps against SPEC.md** (question 16 below): the envelope reaches 10 bar but the radiation is
calibrated to 1 bar (3 bar extrapolated) and P11 holds the fix; there is no Δt rule for other
planets beyond "reduce Δt for that case"; no range check of T or p against the formulas; and P-5
is implemented as warnings only.

### Not fetched or not read

- IFS Documentation Cy28r1 Part IV ch. 2, the ECMWF Technical Memorandum on the reorganisation of
  the radiation calls (2014) and Hogan & Bozzo (2015, ECMWF Tech. Memo): seen only through
  search-result summaries, not read in the original. The held-radiation doc comment cites them
  for the treatment (shortwave rescaled by the current S·μ₀, longwave held); the option is off
  and unused.
- Roesch et al. (2001) and Douville et al. (1995): not read in the original (as recorded on
  2026-12-03; S_c from Essery 2007 and Niu & Yang 2007).
- Klein & Hartmann (1993) is read; the CAM3 note is not (unchanged since 2026-11-23).
- Nothing else was fetched in this session.

### Checks on this session's code

- **`scripts/check`** (working tree with the run-health record and the radiation option,
  2026-12-05 ~02:00, 4 threads beside the two gates): fmt and clippy clean; 157 tests pass
  (two new: `courant_peak_level_and_abort`, `held_radiation_closes_energy_between_calls`),
  0 fail. **OK** (`out/p5/H/check.txt`).
- **Viewer check** (P1 row 7; extension rebuilt from the working tree with `./run --build-only`,
  owner's double-precision Godot 4.3; `RAYON_NUM_THREADS=4`): `godot4 --headless --path godot
  --quit-after 600 -- --case=testworld_t21 --run` loads the world and advances 373 steps (5.2
  days, 35–42 steps/s with 12 threads busy), exit 0, no errors. **Pass**
  (`out/p5/H/viewer.log`).
- **File length:** `crates/toyclim-core/src/physics/mod.rs` is 757 lines (745 at de09870; +12
  for the radiation-interval option), above the ~700 guide. Not split in this round; the next
  change to it should move the scheme registry into its own file.

### Owner decision on the P5 report (2026-12-05, follows aaba8c8; recorded here)

1. **P5 is accepted as met:** gate A, 18 / 19 rows, NH snow a recorded limitation. Gate A's
   settings are final. Push `p5-earth-gate` and open the pull request; the owner merges (merge
   commit, no squash, so the cited commits stay reachable).
2. The regress reference patch `testworld_t21.sed` (`snow_cover_scale` 8.8) is **signed off**.
3. Question 18 is **closed**: the record is complete.
4. Question 17: **option (b).** Continue `testworld_t42_slab50` from its restart until the
   10-year equilibrium test passes, then evaluate G, EF and the ice rule there. Cap: 30 more
   years. The row stays accepted as recorded until then.
5. `testworld_t21` gets the gate settings (sponge, `temperature = "pressure"`) in a separate
   commit after the P5 commit; regress for that case references the new commit from then on.
6. Time step: Earth T42 stays at 15 min. Courant 0.838 on 6 days in 6 years is accepted as
   recorded. From now on every run has the Courant abort on (default settings); report the
   Courant maximum and the number of steps above 0.8 with every run.
7. Question 16: the proposal is adopted for P7, items 2, 3 and 4 as written. Item 1 without the
   planet-scaled wind estimate: the start step is the resolution default scaled with the planet
   radius, and the shortening ladder at restart points does the rest. Until P11, a world outside
   the calibrated radiation range is refused unless the explicit override is set. Nothing of
   this is implemented now; it is the first item of P7. The owner edits SPEC.md.
8. P4 row 4 stays recorded as not met on temperature (299.63 K) and met on warming (+3.65 K).
   Nothing is tuned on it. It is measured again after any correction of the energy balance.
9. The Earth net TOA of +4.45 W m⁻² is diagnosed now and corrected only after an owner ruling.
   No tuning in this round.
10. **P6a is authorised.** P6b is not started.
11. Cleanup after the P5 close, before P6a: no rewriting of git history; every cleanup commit
    bitwise neutral for the model output; nothing deleted without an owner ruling, only moved or
    listed; cleanup commits separate from the P5 commit and from P6a work.

Steps 0 (housekeeping and the ruling-4 continuation), 1 (cleanup), 2 (records left out of the P5
report), 3 (energy-balance diagnosis, proposal only), 4 (P6a) and 5 (report) follow on a new
branch, with the stop conditions of the decision; they are recorded in the next entry. This
branch ends with this record (ruling 1).

## Open questions for the owner

Latest ruling each; history in [open-questions.md](progress/open-questions.md), closed ones in
[closed-questions.md](progress/closed-questions.md).

2. **Station time series and a procedural-terrain milestone** (scoping answers in
   `docs/design-decisions.md`; both extend the SPEC). Owner (2026-11-23): no decision now.
4. **Earth-gate thresholds of P5/P6** (2026-11-12). Owner (2026-11-23): unchanged until a P5
   scorecard exists with the final physics.
13. **P4: tropical cloud response, Earth low-cloud excess and the cloud shape; carried into P5.**
    The full history (2026-11-23 to 2026-12-01: options (iv)–(vi), the r6 / r3 gates, EIS, the
    diagnoses, the convection screen, the level runs, the thickness round) is in
    [open-questions.md](progress/open-questions.md).
    - **Last result (2026-12-01):** the thickness round stopped at step 3; (b) − (a) = 7.2 W m⁻²
      at 20°S–20°N, and the remaining level dependence is cover.
    - **Owner decision (2026-12-01, follows 68ec5b5):**
      - The round ends there; c–f, the T42 screen and the gate are not run.
      - P4 is not closed, and no criterion is weakened or ruled met.
      - Cloud and convection tuning is done jointly in P5. P4 criterion 3 (cover and the shape
        row) and row 4 are carried open into the P5 gate; criteria 1, 2 and 5 are measured again
        there.
      - Completion-plan step 6 moves to after the P5 freeze.
      - Defaults stay as frozen on 2026-11-21, and every option added since stays off.
      - SPEC.md is not edited.
    - **P5 first items:** the 700 hPa interpolation, reading Klein & Hartmann (1993), and the cap
      form that exempts decks continuing above 680 hPa. All are listed in "P4 hand-over to P5" (archived in [P4.md](progress/P4.md)).
    - **Owner decision on the sweep proposal (2026-12-01):** the four questions ruled; stages
      A–E run with the changes recorded in the 2026-12-01/02 entry.
    - **Result (2026-12-02):** candidate d7.
      - At T42 year 2 it meets P4 criteria 1, 2, 3 (cover 0.619; the shape row passes in both
        single years, with the northern maximum at 54.4°) and 5.
      - It passes 17 of 19 P5 rows at T42, failing NH snow and cost.
      - Not fixed: the 20°S–20°N net CRE (−41.0 against CERES −14.4), the Southern Ocean water
        (×0.4) and the 57–80°N cover (0.664 against 0.729).
    - **Open for the owner: stage F.**
      - Whether to freeze d7.
      - Whether its two convection settings (`bl_trigger_rh` 0.85, `deep_requires_pt` true)
        become model defaults, with the P1–P3 reruns and new regress references, or stay
        Earth-case settings.
      - The reruns are listed in the entry.
    - **Owner decision after stages A–E (2026-12-02):** one bounded refinement, then stage F;
      frozen settings become model defaults; Klein & Hartmann lower level stays at the SST
      (stated deviation).
    - **Result (2026-12-03):** r1 (cloud set x889 on d7's convection) replaced d7 and was frozen.
      - The gate (T42 1 + 5 years) meets P4 criteria 1, 2, 3 (cover 0.674; shape in the 5-year
        mean and in all six years) and 5.
      - P5 rows 16 / 19, failing NH snow, cost and G (2.12, one cell at 4.2°S 67.5°W).
      - Stopped by the "more than two P5 rows" rule.
      - Tropical net CRE −39.2 (CERES −14.4): the dense screen shows no eligible set above
        about −32.
    - **Open for the owner:**
      - the three failing rows (options in the 2026-12-02/03 entry, step 4f);
      - whether the §9.8 time-step trigger (spectral Courant 1.01 > 0.8, as in every T42 Earth
        run) applies to the gate;
      - sign-off of the regress reference patches (local commit 7d5da9c).
    - **Rulings of 2026-12-03 and 2026-12-04, and the result (2026-12-05):** the snow row is a
      recorded limitation (snow mass); the Courant number is a stability limit, monitored by the
      run-health record; the patches of 7d5da9c are signed off. Gate A (2026-12-04/05 entry):
      cost 27.8 min per year on an idle machine, G 1.54, P5 rows 18 / 19 (snow fails); the
      tropical net CRE (−39.1, CERES −14.4) stays a recorded structural limit (P6 risk list).
      What remains open is the owner's to close.

16. **P7: numerical safety on planets outside Earth's range** (2026-12-04; entry 2026-12-04/05,
    "Step 0c"). The run-health record now reports the spectral Courant number, the top wind,
    the closures and the fixer, and aborts after 24 consecutive steps above 1.0. Gaps against
    SPEC.md for the owner:
    - the envelope (P-5) reaches 10 bar, the semi-gray radiation is calibrated to 1 bar (2–3 bar
      extrapolated, OLR errors up to 23–37 W m⁻²); the fix is P11 (k-tables), so 3–10 bar worlds
      have no validated radiation until then;
    - SPEC.md has no time-step rule for other planets beyond §9.8 "reduce Δt for that case";
      proposed: `dt = "auto"`, a shortening ladder at restart points, and a half-time-step
      comparison as a standard check for every new planet;
    - no range checks of T and p against the radiation fit and the saturation curve; proposed
      as counters in the run-health record with warnings, and an abort below 100 K or above
      400 K;
    - P-5 is implemented as warnings (P0 deviation); proposed: refusals with an explicit
      override that every record and scorecard prints.
    - **Owner (2026-12-05, ruling 7):** adopted for P7 as its first item (items 2, 3, 4 as
      written; item 1 without the planet-scaled wind estimate; out-of-range worlds refused
      unless overridden until P11). Nothing implemented now; the owner edits SPEC.md.

17. **P2 row 5: the test-world slab is not equilibrated after 15 years** (2026-12-05; entry
    2026-12-04/05, step 4).
    - **Evidence:** the rerun with the final settings writes daily diagnostics (ruling 4). G 1.44,
      the EF and perennial-ice parts pass; but T_s still falls: −0.146 K/yr over the last 10
      years, −0.087 K/yr over the last 5 (limit 0.02 in both rules); net TOA −0.4 to −0.8 W m⁻²
      in years 12–15. The accepted P2 run (and the de09870 rerun) wrote one row a year, so its
      trend was never measured. Figure `docs/figures/P5/slab50_rerun_ts.png`.
    - **Not done:** no longer run, and no change to the row (it stays accepted as recorded under
      ruling 4).
    - **Options:** (a) keep it as recorded; (b) continue the rerun from its restart until the
      §9.5.2 test passes (from the decay of the annual means about 15–25 more years, about
      7–12 h on 8 threads) and evaluate G, EF and the ice rule there; (c) a shorter spin-up
      for the case (a colder initial state).
    - **Recommendation:** (b), as an overnight run before P6; the G, EF and ice numbers barely
      moved between the two runs' years 10–15 (G went from 1.78 to 1.44 with the settings,
      both far below 2.0), so (b) is unlikely to change the row.
    - **Owner (2026-12-05, ruling 4):** option (b), cap 30 more years; the row stays accepted
      as recorded until then. Runs on the next branch.

Closed: 1 License — MIT. 3 f32 HS asymmetry — accepted as recorded (2026-11-18). 5 Courant
trigger — replaced (2026-11-18). 6 APE westerlies — known limitation (2026-11-23). 7 P2 bistability — both branches hold at 1361 W m⁻² from a proper cold start (2026-11-24); sweep (record) once the knobs are frozen. 8 P2 G, sea ice
— restated, met (2026-11-18). 9 P3 ranges — vs RRTMG, met (2026-11-18). 10 P3 drift — closed
(2026-11-23). 11 CO₂ term — forcing error accepted, band off (2026-11-22). 12 Equilibrium test —
10-year version, ±0.3 W m⁻² (2026-11-21). 14 Decisions of 2026-11-23 — record, history file. 15 T21 shape row — option (a) with a
control gate (2026-12-04); both gates pass (2026-12-05). 18 P5 NH snow row — recorded limitation, record complete (2026-12-05).
