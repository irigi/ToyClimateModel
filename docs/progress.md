# Progress log

## READ THIS FIRST — P5 accepted on 2026-12-05; cleanup, then P6a (plan revised 2026-11-12)

**Start at P6a.** P5 was accepted by the owner on 2026-12-05: gate A meets 18 of 19 P5 rows (NH
snow a recorded limitation) and P4 criteria 1, 2, 3 and 5; its settings are final. The P4 and P5
summaries are under "Milestone summaries"; all entries are archived in
[docs/progress/P4.md](progress/P4.md) and [docs/progress/P5.md](progress/P5.md).

**Owner decision of 2026-12-05** (recorded at the end of [P5.md](progress/P5.md)):
- P6a is authorised; P6b is not started.
- A cleanup came first (ruling 11: no history rewriting, every cleanup commit bitwise neutral,
  nothing deleted).
- The Earth net TOA (+4.45 W m⁻²) is diagnosed and corrected only after a ruling; no tuning.
- Every run has the Courant abort on and reports the Courant maximum and the steps above 0.8.
- The current entry (2026-12-05/06) holds the cleanup, the records, the diagnosis and P6a.

**The plan is `SPEC.md`.** Part I (M0–M6) is accepted; Part II (§9) is milestones **P0–P11**.
PRs #5–#8 (P1–P4) are merged; #9 (P5) is ready to merge (the owner merges, with a merge commit). P0–P9 are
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
| P5 Earth gate (prescribed ocean) | **accepted 2026-12-05** (summary below; archive [P5.md](progress/P5.md)) (owner; met under the SPEC rule; branch `p5-earth-gate`, PR #9): gate A (frozen defaults, S_c 8.8, sponge, pressure-surface T diffusion) T42 1 + 5 years meets P4 criteria 1, 2, 3 (shape in every year) and 5; **P5 rows 18 / 19** (NH snow fails, ruled a limitation); G 1.54; cost 27.8 min per year idle; spectral Courant max 0.838 (years 2–3), never above 1.0. Control gate B (T diffused along σ) also 18 / 19, G 2.00. Run-health record and radiation-interval option (off) added, bitwise neutral. P2 land reruns pass (slab50 not equilibrated after 15 years, question 17); regress PASS (the `testworld_t21` snow patch signed off) |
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

### P5 Earth gate, prescribed ocean (accepted by the owner on 2026-12-05)
- Gate A (T42 L26 Earth AMIP, 1 + 5 years from a cold start, means of years 2–6; case
  `cases/bench/p5_gate/t42_gate_a.toml`): **18 of 19 P5 rows** pass. The rule is met (at most two
  failing rows). The one failing row is NH February snow, 27.9 million km² against 35–58 (August
  0.9 < 10 passes); the owner ruled it a recorded limitation (snow mass, warm winter margins).
  G 1.54; energy closure 0.02 W m⁻²; water closure 7.6e-7 mm/day; land T2m RMSE 3.80 K; jets
  41.3 / 47.2 m/s; Köppen main groups 74.7 %.
- Cost: 27.8 min per model year (T42 L26, 8 threads, idle machine; 47.57 ms/step, physics 60 %).
  The radiation interval was not needed. The T21 cost is recorded in the 2026-12-05/06 entry.
- The same gate meets P4 criteria 1, 2, 3 and 5 again: albedo 0.304, OLR 232.4, net TOA +4.45;
  CRE −52.7 / +27.0; cover 0.678 with the shape row in every one of six years. Control gate B
  (T diffused along σ) also passes 18 of 19 rows, with G 2.00.
- Final settings (model defaults unless stated):
  - the cloud set x889 with `bl_trigger_rh` 0.85 and `deep_requires_pt` true (frozen 2026-12-03);
  - `snow_cover_scale` 8.8 kg m⁻²;
  - case settings in every Earth and world case: the sponge (σ_top 0.02, τ 1 day) and T
    diffused along pressure surfaces.
  - All values and sources are in `docs/tuning.md`.
- Spectral Courant number of the gate: at most 0.838 (years 2–3, on 6 days in 6 years), never
  above 1.0. Accepted as recorded; Earth T42 stays at Δt 15 min. Since 2026-12-05 every run has
  the abort on (24 steps above 1.0) and reports the maximum and the steps above 0.8.
- P2 reruns with the final settings: land rows 2–3 pass. The test-world slab (row 5) is not
  equilibrated after 15 years (question 17, continued under ruling 4). Instellation sweep 98–88 %
  recorded: the warm branch holds at 98–94 %; 92 and 90 % still cool after 15 years; 88 % heads to
  a snowball. Regress PASS; the reference patches are signed off.
- Limitations recorded:
  - tropical net CRE −39.1 against CERES −14.4 (structural, P6 risk list);
  - the Earth net TOA +4.45 W m⁻², diagnosed in P6a's first round and corrected only after an
    owner ruling;
  - P4 row 4 (slab 400 ppm 299.63 K, outside 283–293 K; warming +3.65 K), to be measured
    again after any energy-balance correction;
  - Köppen 30-class agreement 43.9 %.
- Not done as part of P5 (records): the T21 cost on an idle machine, and the set of maps, cross
  sections and ten-city distributions. Both are produced in the 2026-12-05/06 entry.
- Archive: [docs/progress/P5.md](progress/P5.md) (all P5 entries; the owner decision of 2026-12-05
  at the end of the last one)

## 2026-12-05/06 — Owner decision on the P5 report: housekeeping, cleanup, records, energy-balance diagnosis, P6a (branch `p6a-ocean`)

The owner decision of 2026-12-05 is recorded at the end of the last P5 entry
([P5.md](progress/P5.md)). Steps 0–5 are done on this branch; the P5 branch ends with the record
(PR #9). No model ran before 23:35 (user).

<!-- ENTRY_BODY -->

**Interim record (2026-12-06 03:30; the full entry follows when the runs finish).**

- Gate: model runs waited for the other session (user, 2026-12-05): `~/Projects/machine-is-free`
  appeared at 01:53, the runs started at 02:15:00 (load 0.01). Script `out/p6a/night.sh`,
  log `out/p6a/night.log`.
- **Step 2, T21 cost (idle machine, nothing above 30 % CPU during the bench):** t21_gate_a,
  60 days, 4320 steps in 50.755 s on 8 threads: 11.749 ms/step, 1.18 model days/s,
  **5.15 min per model year** (T42 gate: 34.5).
- **Step 1g verification (cleanup commits and the P6a ocean code, ocean off), all PASS:**
  - `scripts/regress --against 70f2e51 --threads "1 4" --jobs 1`: PASS (testworld_t21 against
    its base f2aab04 per ruling 5; every case identical at 1 and 4 threads);
  - `scripts/check`: OK (fmt, clippy, all tests);
  - one-year T21 gate A, build 70c1721 vs the P5 build (aaba8c8 Rust): **identical, 2440 files**
    (`scripts/regress_compare.py`);
  - viewer: `godot4 --headless --path godot --quit-after 600 -- --case=testworld_t21 --run`,
    452 steps (6.28 days, 45–47 steps/s with 14 threads busy), exit 0, no errors.
- **Step 3a (T42 gate A, `tools/energy_diag.py`, `out/p6a/energy_gate_a_t42.txt`):** net TOA,
  maps +4.63 and diagnostics (`cum_toa_net`, days 370–2192) +4.45; CERES EBAF Ed4.1 +1.02;
  the parts sum to (diagnostics − CERES) within **+0.18 W m⁻²** (limit 0.5). Global split
  (W m⁻²): insolation −0.08, clear-sky SW reflection +2.96, SW CRE −7.25, clear-sky OLR +6.76,
  LW CRE +1.22, total +3.61. Tropics 20°S–20°N: SW CRE −23.6 and clear-sky OLR +10.5 W m⁻² of
  band area (contribution −4.33); every band poleward of 40° contributes positive (+1.0 to +3.1).
  Ocean +3.30 and land +0.30 contributions; the land/ocean split carries the diurnal aliasing of the
  6-hourly samples, kept in the insolation term by the albedo form (land −3.4 W m⁻² of land).
  Ocean surface net: from the T21 gate A run (map `surface_heat`), reference von Schuckmann et al.
  (2023, ESSD 15, 1675): EEI 0.76 ± 0.2 W m⁻² (2006–2020), about 89 % into the ocean, so about
  +0.95 W m⁻² of ocean area (abstract read; the main text's per-ocean-area value not verified).
- P6a code: `surface/ocean_transport.rs` (Codron 2012 Ekman 1.5-layer and diffusion), offline
  conservation test residual < 1e-9 W m⁻² with coasts; cases `cases/bench/codron2012/`.
- Running at 03:26 (16 threads): slab50 c1 (day 6436), T21 gate A 1 + 5 years (day 610), Earth
  slab s1 (day 512), Codron Ekman (day 281); then Codron diffusion and inert. No Courant abort.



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
    - **2026-12-05:** P5 accepted (ruling 1); every sub-question above is ruled. Kept in the list
      only because the owner has not closed it; nothing is pending on this side.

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
control gate (2026-12-04); both gates pass (2026-12-05). 16 P7 numerical safety — adopted as the first item of P7 (2026-12-05). 18 P5 NH snow row — recorded limitation, record complete (2026-12-05).
