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

**Owner decision of 2026-12-06** (entry 2026-12-07): the cleanup options are removed (d6a8593).
The clear-sky attribution of step 1 is done. **The longwave refit (step 2) waits for question 22:**
against RRTMG with Earth ozone the scheme's clear-sky OLR is 2.3 W m⁻² too high; against the P3
reference without ozone it is 4.6 too low. The model's humidity explains +2.7 W m⁻² of the term.

**Owner decision of 2026-12-07 on question 22** (entry 2026-12-07/08):
- RRTMG passes the CIRC benchmark (|ΔOLR| ≤ 1.3 W m⁻²).
- CERES − RRTMG on the best observed state leaves 3.1–5.5 W m⁻² unexplained.
- The longwave ozone term (`lw_ozone_tau`, default 0) is coded and fitted (0.0438).
- **The base refit stopped:** the form cannot reach ±1 W m⁻² at 1 bar without worsening the
  0.3 / 0.5 bar residuals. No knob changed.
- The combined proposal and question 24 wait for the owner.

**Owner decision of 2026-12-08 on question 24** (entry 2026-12-08): **stopped at the combined
run.**
- The ozone term (T21, +3.78 W m⁻²) warms 50–30 hPa the wrong way.
- The humidity diagnosis is done:
  - RH is 17–23 points too high below 700 hPa against ERA5;
  - the budget closes;
  - the IFS mixed-phase saturation removes 57 % of the PW excess and lowers the net TOA by
    6.15.
- Snow on ice, the window exponent and the aerosol design are done; nothing is adopted.
- Question 25 waits for the owner.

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
| P6 Ocean (Ekman, reduced-gravity layer), coupled Earth | P6a: scheme and conservation done; **OHT peak row fails** (2.0 against 3.1 PW, question 19; rerun after the energy-balance correction, ruling 5); the correction: longwave ozone term fitted, base refit stopped (question 24), surface terms sized; 2026-12-08: humidity diagnosis done, ozone run stopped the combined run (question 25); P6b not started |
| P7 Exoplanet gates | not started |
| PV Vegetation–climate feedback (new 2026-12-07, between P7 and P8) | not started |
| P8 Local statistics, downscaling, biomes, exports | not started |
| P9 Viewer | **V0 done 2026-12-07** (branch `p9-v0-explorer`, stacked on `explorer`): Explorer and Expert modes, timeline, 7 maps, climate chart, playback of saved runs. **V1 mostly done 2026-12-07** (branch `p9-v1-weather`, stacked on V0): weather stream (bitwise neutral), winds with isobars, ocean drift, heat transport, meteogram; P/PET and the monsoon annotation wait for papers (question 23). Screenshots `docs/figures/P9/` for the owner |
| P10 World generator | spec accepted 2026-12-07 (SPEC.md P10); G1–G3 run in parallel with the physics; not started |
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
- Python tool: `numcodecs` (owner approval 2026-12-08, ruling 4), in `.venv/`, used only by
  `tools/era5_wb2.py fetch` to decode the WeatherBench 2 ERA5 zarr chunks.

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

Runs: `out/p6a/night.sh` started on the other session's go file (`~/Projects/machine-is-free`
at 01:53, start 02:15:00, load 0.01), all lanes rc 0, last run done 2026-12-06 22:25; log
`out/p6a/night.log`. At most 16 threads throughout. **No Courant abort in any run**; spectral
Courant max (run-health record, ruling 6) and steps above 0.8:

| Run | Courant max | Steps > 0.8 | Steps > 1.0 |
|---|---|---|---|
| T21 gate A 1 + 5 years | 0.545 | 0 | 0 |
| slab50 c1 / c2 / c3 (T42, 15 min) | 0.576 / 0.585 / 0.589 | 0 | 0 |
| Earth slab s4 (T21) | 0.609 | 0 | 0 |
| Codron inert / diffusion / Ekman (T21) | 0.626 / 0.597 / 0.574 | 0 | 0 |

The per-output "max Courant" in the run logs is another number: |u|/cos φ · Δt/Δx at the
equator, the maximum of `column_row` (`primitive/tendencies.rs:213`). It grows as 1/cos φ on
the polar Gaussian rows (cos φ ≈ 0.024 at T42), so about 16 m s⁻¹ on the last row reads 2.0.
In slab50 c2 it went to 2.007 (day 10957), while the spectral number stayed at 0.585. It is
not the stability measure and not the abort's.

### Step 1g, verification (all PASS)

- `scripts/regress --against 70f2e51 --threads "1 4" --jobs 1`: PASS; testworld_t21 against
  its gate-settings base (ruling 5); every case identical at 1 and 4 threads.
- `scripts/check`: OK.
- One-year T21 gate A, build 70c1721 (P6a code, ocean off) against the P5 build: identical,
  2440 files.
- Viewer: 452 steps headless, exit 0, no errors.

### Step 2, T21 cost and the gate A figures

- T21 gate A, 60 days on an idle machine, 8 threads: 11.749 ms/step, 1.18 model days/s,
  **5.15 min per model year** (T42 gate: 34.5 under load, 27.8 idle).
- Figures from the T42 gate A run (`out/p5/H/gates/gate_a`), in `docs/figures/P6a/`:
  - `gate_a_t42_maps.png`:
    - Precipitation against GPCP: the ITCZ and the storm tracks are in place. There is too
      much rain over the Bay of Bengal and the Maritime Continent (> 12 mm/day) and along
      45–55° in both storm tracks. The zonal-mean peak is 6.7 against 5.9 mm/day; the
      southern storm-track maximum is 4.5 against 3.1.
    - Land 2 m T against NCEP: close everywhere. The northern high latitudes are a few K
      warm (zonal 70–90°N about +5 K).
    - Köppen: A, B, C, D and E in the right places. The Sahara/Arabia B belt is narrower,
      the B in Australia and the western US is smaller, and the Tibetan E is missing.
    - u at 200 hPa: the jets sit within 5° of NCEP. In JJA the southern jet peaks at 47
      against 40 m s⁻¹.
  - `gate_a_t42_zonal.png`:
    - Two jets of 40–44 m s⁻¹ at 45° near σ 0.15, and weak easterlies at the equator near the
      top.
    - The tropopause is cold (184–190 K) at the equator near σ 0.1, and the temperature
      structure is smooth.
    - The eddy T variance peaks over Antarctica near the surface (>200 K²; the ice-sheet
      boundary layer) and in the NH at 35–40° aloft.
    - Hadley cells of about +6 and −10 × 10¹⁰ kg s⁻¹ (annual mean, the southern stronger)
      reach to 30°; Ferrel cells to 60°.
  - `gate_a_t42_stations_tas.png` and `gate_a_t42_stations_precip.png`: ten-city stations,
    years 2–6 (`tools/station_stats.py --from-day 365.25`, new option; the t = 0 record holds
    0 for tas before the first physics step).
    - Seasonal cycles: Yakutsk 231–300 K (sd 17 K), Prague 257–308 K, the tropical stations
      within ±1–3 K. Delhi has the most intense rain (216 mm/day as a 6-h rate), Cairo and
      the Sahara are almost dry (0.23 and 0.43 mm/day).
    - The 10-colour cycle repeats: Delhi shares the tropical Pacific's colour, Reykjavík the
      Sahara's. The precipitation histogram is not readable beyond its first bins; the
      numbers are in `out/p6a/fig/gate_a_t42_stations_*.txt`.

### Step 3a, energy balance against CERES EBAF Ed4.1 (`tools/energy_diag.py`)

| Run | Net TOA maps | Net TOA diag. | CERES | Closure (limit 0.5) | Insolation | Clear-sky SW refl. | SW CRE | Clear-sky OLR | LW CRE |
|---|---|---|---|---|---|---|---|---|---|
| T42 gate A | +4.63 | **+4.45** | +1.02 | +0.18 | −0.08 | +2.96 | −7.25 | +6.76 | +1.22 |
| T21 gate A (AMIP, years 2–6) | +6.48 | **+6.27** | +1.06 | +0.21 | −0.06 | +3.38 | −10.09 | +7.29 | +4.91 |

- **Model too high:** the clear-sky OLR is too low (+6.8 to +7.3 W m⁻², +8.5 to +10.9 W m⁻²
  of band area at 40°S–20°N). Clear-sky SW reflection is too low at the poles (+14 to +16
  W m⁻² of band area poleward of 65°).
- **The other way:** tropical SW CRE is too strong (−23.6 / −23.8 W m⁻² of band area, the
  recorded tropical CRE limit).
- **T21 is 1.8 W m⁻² above T42:** mostly LW CRE (+3.7) and SW CRE (−2.8). The bias depends on
  the resolution.
- **Ocean surface net, T21 gate A:** **+10.43 W m⁻² of ocean area** against about +0.95
  (von Schuckmann et al. 2023, ESSD 15, 1675: EEI 0.76 ± 0.2 W m⁻² in 2006–2020, about 89 % into the
  ocean): a difference of +9.5 W m⁻². Global surface net
  +6.97 W m⁻². Under AMIP the ocean takes up what the TOA gains, and on a slab that warms the
  ocean (step 3b).

### Step 3b, Earth slab T21, gate A, 50 m, 400 ppm (`cases/bench/p6/earth_slab/`)

| Segment | Years | T_s (10-yr mean) | Ice | Trend (10 yr) | Equilibrium |
|---|---|---|---|---|---|
| s1 | 1–10 | 290.89 | 0.052 | +0.813 K/yr | no |
| s2 | 11–20 | 294.55 | 0.021 | +0.105 | no |
| s3 | 21–30 | 294.91 | 0.017 | +0.045 | no (5-yr 0.021) |
| s4 | 31–40 | **294.88** | **0.018** | **−0.004** | **yes** |

- **Result:** equilibrated within the 60-year cap. **T_s 294.88 K, 2.9 K above the 284–292 K
  range: fails.** Ice-cover fraction 0.018, with the zonal ice edge at 80.3°N / 69.2°S. Net
  TOA within the ±0.3 rule.
- **Beside it:** the T21 AMIP net TOA is +6.27 W m⁻² at T_s 289.50 K. The effective feedback
  is 6.27 / 5.39 K = **1.16 W m⁻² K⁻¹**.
- **Not a runaway:** T_s levelled off and net TOA went from +10.2 to 0.

### Step 3c, knobs and one bounded correction (proposal only, nothing run)

- **What a fix needs:** at the effective feedback of 1.16 W m⁻² K⁻¹, getting T_s into
  284–292 K needs about −3.4 W m⁻² at T21 (to 292 K), and −5 W m⁻² for |net TOA| ≤ 1.5
  against CERES +1.06.
- **Knobs and their place in the split:**
  - **Clear-sky OLR, +7.3, the largest positive term:** the semigray radiation is fitted
    to RRTMG and may not be refitted on a climate target (tuning.md), so the lever is the
    humidity. SBM `rh_ref` 0.7 (owner range 0.5–0.8) sets the free-tropospheric humidity
    after convection (Frierson 2007 §4b).
  - **Polar clear-sky SW:** prescribed sea-ice albedos are CAM6 values; bare sea ice
    0.73 / 0.33 is a knob without a range in tuning.md.
  - **Clouds:** water_ratio, rh_crit and conv_* are frozen at P5. Making clouds brighter to
    offset a clear-sky error is a compensating error, and it would worsen the recorded
    tropical CRE.
- **Proposal: one knob, one step.**
  - Set `[convection] rh_ref` from 0.7 to 0.6, inside the owner's range.
  - Test: T21 and T42 AMIP 1 + 5 years. Accept only if |net TOA − CERES| ≤ 1.5 at both
    resolutions and P5 rows stay 18 / 19 at T42; then rerun the 3b slab.
  - The size of the effect is unknown: no run, no paper number for this model.
  - It is chosen on Earth targets only (CERES, P5 rows). The slab T_s is a check, not the
    target.
  - Cost: about 2 h at T21 and 3 h at T42 on 8 threads.

### Step 4, P6a: Codron (2012) aquaplanet, T21, gate A, 50 m slab + sea ice, 25 years

- **Code:** `surface/ocean_transport.rs`, finite volumes on the Gaussian grid:
  - Ekman mass transport, eq. (3), ε 1e-5 s⁻¹;
  - 1.5-layer return temperature, eq. (4): α 2/3, T₀ 271.35 K, upstream;
  - diffusion D 25 000 m² s⁻¹;
  - no flux through coasts.
- **Single-column conservation test:** offline, residual < 1e-9 W m⁻². Ocean off by default,
  bitwise neutral (step 1g).
- **Climatology and figure:** years 16–25 (`out/p6a/codron/all.oht.txt`), figure
  `docs/figures/P6a/codron_oht_sst.png`.

| Row (SPEC.md §9.6) | Model, Ekman run | Codron (2012) Fig. 4, 1.5-layer | Result |
|---|---|---|---|
| OHT peak N (±30 %) | +2.02 PW | +3.1 PW | **FAIL** (−35 %) |
| OHT peak S (±30 %) | −2.01 PW | −3.0 PW | **FAIL** (−33 %) |
| Peak latitude N / S (±6°) | 16.6°N / 16.6°S | 18°N / 19°S | PASS |
| Equatorial SST minimum | 2.23 K (30.25 °C at the equator, 32.5 °C at ±14°) | ≈ 1 K | PASS |
| Ocean heat conservation (1e-3 W m⁻²) | max 8.4e-15 | — | PASS |

- **Parts:** Ekman +1.87 / −1.87 PW at ±16.6° (paper +2.8 / −2.6). Diffusive +0.88 / −0.87 PW
  at ±38.8° (paper +1.35 / −1.3). Diffusion-only run: +0.89 / −0.86 PW at ±33.2° (paper 1.15
  at 30°).
- **Climate against the paper (Fig. 3):**

  | Run | Equator | Maxima | Global T_s | Ice |
  |---|---|---|---|---|
  | Inert | 35.6 °C | 36.2–36.3 °C at ±8° | 300.5 K | none; poles 12 °C |
  | Diffusion | 35.6 °C | 35.8–36.0 °C at ±8° | — | none |
  | Ekman | 30.3 °C | — | — | none |

  - Paper: inert 27 °C at the equator, an ice edge near 55°, and diffusion warming the
    climate by 5–10 K.
  - Diffusion changes the tropics by < 0.1 K here, because there is no ice to melt. The inert
    run already has a 0.6 K equatorial minimum (the row is met in the inert run too), and
    Ekman deepens it to 2.2 K.
- **Not equilibrated:** none of the three runs passed the equilibrium test within the 25 years
  (trends +0.037 / +0.043 / +0.021 K/yr). The paper's set-up reached steady state in about
  20 years.
- **Diagnosis: the shortfall is in the trade-wind stress, not the scheme.**
  - At 19°: mean Ekman current 0.024 m s⁻¹, M = ρH·v ≈ 1230 kg m⁻¹ s⁻¹, so τ_x ≈ −f M ≈ −0.058 N m⁻².
  - c_w M L (1 − α)(T_s − T₀) = 4000 × 4.7e10 × (33.8 K / 3) ≈ 2.1 PW, which is the measured
    Ekman peak.
  - The tropical T_s − T₀ (≈ 34 K) is as large as in the paper.
  - The paper's 2.8 PW would need M about 50 % larger: τ_x about −0.085 N m⁻² at 17°.
  - Our trades are weaker. The Hadley cell is weak (u200 15 m s⁻¹ at 25°), with no ice and
    a weak pole-to-equator SST gradient.
- **Stop condition:** a P6a row fails with the scheme implemented as in the paper. No tuning,
  nothing else run (open question 19).
- **Ruling 4, slab50 continued 30 years (T42, 15 min):** **not equilibrated at the cap.**

  | Segment | Trend (10 yr) | Net TOA − residual | Last annual T_s |
  |---|---|---|---|
  | c1 | −0.071 K/yr | −0.49 W m⁻² | 273.93 K |
  | c2 | −0.019 K/yr (passes) | −0.35 W m⁻² (fails) | 274.01 K |
  | c3 | −0.026 K/yr (fails) | −0.32 W m⁻² (fails by 0.02) | 273.79 K |

  - **The rows at the end of c3:** G 1.44 at 7.0°S, 42.2°E (19.7 mm/day). EF: 2801 ocean
    cells, none ice-free. Perennial ice in 2638 cells, tos max 271.368 K (none above
    T_f + 0.1). **PASS**, the same as at year 15 (G 1.44).
  - **Outcome:** no flip, so the stop condition of ruling 4 does not apply. The row stays as
    recorded, and question 17 gets the result.

### Commits on `p6a-ocean`

b66ccf5 (Codron 2012 notes), 70c1721 (ocean transport code, ocean off), a589e84 (cases and
`tools/codron_oht.py`), 2978bd3, 01f2ba1 (`surface_heat` map in t21_gate_a), fd95570
(`tools/energy_diag.py`), dfc06c7 (interim record), this entry with `tools/station_stats.py
--from-day` (default unchanged) and the figures.

### Not fetched or not read

- von Schuckmann et al. (2023): the main text was not read, only the abstract. The +0.95 W m⁻²
  of ocean area is my arithmetic: 0.76 × 0.89 / 0.71.
- Codron (2012): the journal version was not seen; the accepted manuscript was read in full.
  The paper does not state the aquaplanet insolation, CO₂, sea-ice albedos or averaging
  period, and does not say whether its runs used the variable α.
- Frierson (2007) §4b was not reread for the size of the `rh_ref` effect.
- Klein & Hartmann (1993) and the CAM3 note: still not read (as recorded in P4).
- CERES EBAF: used from the local derived files of `tools/fetch_reference.py`, not refetched.

## 2026-12-07 — P9 stage V0: the explorer (branch `p9-v0-explorer`)

The owner's request of 2026-12-07 led to a plan (`docs/plans/explorer-worlds-vegetation.md`). The
owner answered six questions, all as recommended, and authorised a one-time SPEC.md edit (P9
rewritten, P10 accepted, new milestone PV). Branch `explorer` (draft PR #12) holds the plan and
the SPEC.md edit. This branch builds V0 on top of it. No physics changed: `toyclim-core` gains a
display-only module `atlas/`.

**Code:**
- **`toyclim-core/src/atlas/`** (no Godot):
  - `archive.rs` opens a run directory (meta, monthly and mean climatology, snapshots), with
    year, season, month and snapshot selections, anomalies against the month's climatology, and
    the run's orbit.
  - `time.rs` defines seasons as quarters of the orbit by solar longitude, with boundaries at
    250°, 340°, 70° and 160°. This gives Dec–Feb … Sep–Nov on Earth, and every season gets a
    month on eccentric orbits.
  - `koppen.rs` is a port of `tools/koppen.py` plus the 14 plain classes.
  - `products.rs` holds the maps on a 720 × 360 display grid.
  - `regrid.rs` is a cubic interpolation, clamped to the four surrounding cell values. It does
    not overshoot, so there is no negative rain.
  - `relief.rs` averages the heightmap to the display grid.
  - `surface.rs` gives the diagnostic surface colour of the live planet.
- **`toyclim-godot`:**
  - new class `ClimateArchive`;
  - `ClimateModel` gains `get_relief_image`, `get_land_image`, `get_bare_surface_image` and
    `get_sun`.
- **Godot:**
  - `explorer/explorer.gd`, `explorer/climate_chart.gd` (Walter–Lieth chart) and
    `explorer/maps.json` (classes, colours, captions as data);
  - shaders `atlas.gdshaderinc`, `atlas_globe`, `atlas_map` (equirectangular and Mollweide):
    - classed colours with isolines and a bold 0 °C line;
    - hillshade on land, coastlines, graticule;
    - the categorical climate map;
    - the planet view with three lighting modes: atlas light for the year; noon of the season
      for month and season, which shows the polar night; the model's sun with day and night for
      now. Clouds get sub-grid detail that keeps the cell mean except where it clamps;
  - `main.gd` gains run-directory playback, Tab for the modes, click-to-pick on the map and the
    globe, and a headless playback check.
- **`scripts/explorer_screenshots`.**

**Checks:**
- `scripts/check` passes (fmt, clippy on all toolchains, all tests). There are 9 new atlas tests:
  seasons, archive selections and anomalies, units and classes, cubic interpolation (exactness
  and no overshoot), relief, surface colours, and Köppen textbook places.
- **Köppen port against `tools/koppen.py`: identical in every cell.** T21 `out/p6a/t21/gate_a`:
  2048 of 2048 cells. T42 `out/p5/H/gates/gate_a`: 8192 of 8192. The comparison ran on copies
  in the scratchpad; nothing was written to `out/`. The ignored test
  `identical_to_tools_koppen_py` repeats it.
- **Headless playback check** (`--run-dir`, every map at every allowed scale, first and last
  index): T21 gate A **43 drawn, 0 failed**; T42 gate A **43 drawn, 0 failed**.
- **M3 live check:** williamson6 advanced 22 685 steps. The test world runs in the explorer's
  live mode (708 steps in the headless check).

**Figures** (`docs/figures/P9/`, T42 gate A, July = month index 6). I opened each one:
- `rainfall_year` (equal-area):
  - The ITCZ, the South Pacific and South Atlantic convergence zones, the deserts (Sahara, Arabia,
    Australia, Kalahari, Atacama) under 250 mm, and the storm tracks are all visible.
  - The class borders are smooth after the cubic interpolation. With bilinear interpolation the
    first version showed stair steps.
  - The first version also had grey patches in the lowest class: an isoline artefact, fixed.
- `rainfall_month6`: the July monsoon. India and the Sahel rain belt are wet; the Mediterranean,
  and also central Europe, are under 25 mm (the summer-dry model bias seen in the climate map).
- `temperature_month6`: the hot NH continents, a bold 0 °C line around Antarctica and Greenland,
  and the cold plateaus of Tibet and the Andes.
- `temperature_sl_year`: the same map reduced to sea level, so the plateaus disappear.
- `humidity_year` and `humidity_month6`: ocean 70–80 %; Sahara, Arabia, Australia and the
  Kalahari below 30 %; in July the dry area spreads to Central Asia and the western US.
- `clouds_year` and `clouds_month6`: storm tracks and the Southern Ocean above 80 %; the
  subtropical deserts below 20 %; in July the Mediterranean and central Asia are nearly clear.
- `climate_year` (equal-area, plain classes):
  - Tropical rainforest along the Amazon, Congo and Indonesia; savanna belts; the Sahara–Arabia
    hot desert; steppe around it; humid continental and taiga across Eurasia and North America;
    tundra and ice caps.
  - **Model finding:** western and central Europe come out Mediterranean (Csa/Csb), not oceanic
    (Cfb). The chart at 48°N 10°E shows a dry July–August (about 30 mm/month) at 1507 mm/yr. At
    T21 the same place is Csa. This is a model result, not a viewer error: the class is
    identical to `tools/koppen.py`.
- `relief_year` (equirectangular): atlas tints and hillshade. A green strip at about 82°S near the
  dateline is the Ross Ice Shelf (about 50 m), real data. A half-texel clamp keeps the poles
  from blending with each other.
- `planet_year`, `planet_month0`, `planet_month6` (globe):
  - January: the low NH sun and a dark Arctic, a dry Sahel, dormant Europe.
  - July: green Europe and Sahel.
  - The first version lit a climatological month at an arbitrary time of day, leaving half the
    globe in night. Noon lighting fixed it.
- `planet_now` (map, day 500): the terminator, snapshot clouds.
- `temperature_now_anomaly` (day 500): synoptic warm and cold anomalies of ±10 K.
- `expert_raw_olr`: the Expert view of a raw variable with automatic range.
- `live_testworld_planet` (live test world, day 28.6): day and night from the model's sun. The
  land is bare (no climate classes while a case runs); the 1° heightmap gives blocky coasts.

**Not done in V0, as planned:**
- the 6-hourly weather stream, the meteogram, wind particles, isobars, the ocean map, P/PET and
  annotations (all V1);
- rivers, lakes, downscaling and biomes (V2);
- Köppen hover (done as click instead, which shows the code in the chart);
- the live mode has no climatology, so no classes and no point chart.

**Review of PR #13 (2026-12-07), fixes:**
1. The live mode tells the model the new map's fields on every map change and after
   `--map-id`. Checked with a screenshot of the live test world on Rainfall.
2. The anomaly is cleared where its checkbox is hidden: other maps, other scales, Expert.
3. The sea-level and anomaly checkboxes now follow the state.
4. In Expert, only the scales the variable has are offered (a snapshot-only variable falls
   back to Now).
5. Space, Tab, M and the arrow keys are handled before the GUI, so a focused control does not
   take them; a text field keeps them.
   - Headless, only Tab failed before the fix. A focused slider steps the timeline by
     itself, and a key press alone did not re-press a button in the test. All three keys are
     checked now.
6. The climate chart clamps very cold months to its bottom line (Antarctic point, mean
   −43.7 °C).
7. A failed case load no longer keeps the previous world's relief and orbit.
8. Snow cover and sea ice have no anomaly product.
9. The Walter–Lieth convention is now checked against Walter (1970), Erdkunde 24, 145–149
   (the text read from the PDF): 10 °C = 20 mm; above 100 mm black, with the scale reduced to
   1/10. The citation is in `climate_chart.gd`.
- New headless UI checks in the playback check (8 checks): all pass on T42 and T21 gate A;
  43 maps drawn, 0 failed on each. `scripts/check` and the M3 check pass.

**Merge note:** this entry sits just before the open questions, as PR #11's entry does. If #11
merges first, the two inserts conflict trivially; I'll rebase on request.

**Not fetched or not read:** none needed for V0. The Köppen rules are the existing tool's (Peel et
al. 2007, already transcribed). The Walter–Lieth chart convention (10 °C = 20 mm, compressed
above 100 mm) is from general knowledge and not checked against a source.

## 2026-12-07 — P9 stage V1: weather stream, winds, ocean drift, meteogram (branch `p9-v1-weather`)

This branch is stacked on `p9-v0-explorer` (PR #13). The model physics is unchanged: the only
change to the core is new output (the weather stream) and display-side code in `atlas/`.

**Code:**
- **Weather stream** (`toyclim-core/src/weather.rs`, `io/weather.rs`): config
  `weather = { every = "6h" }`, with optional `fields`, `chunk_days` and `start`. It writes 16
  2-D fields: tas, huss, precip, prsn, psl, uas, vas, clt, snw, sic, and u, v, T at 850 and
  250 hPa.
  - Storage is f16 with a per-field offset and scale (pressure as a departure from 1013.25 hPa,
    temperatures in °C, precipitation in mm/day, humidity in g/kg). Files are chunked by 30
    days and are rewritten at each output step.
  - A restart into the same directory truncates later samples.
  - Size: T21, 1 year = 93 MB for the 16 fields (T42: about 25 MB per field and year, as
    planned).
- **Pressure levels.** Any `<u|v|t|vor|div|phi|q|rh|omega><hPa>` can be asked for by name. The
  default output list is unchanged.
- **`atlas/weather.rs`** reads the stream. Its samples join the "Now" timeline.
- **`atlas/flow.rs`** holds the new display products:
  - winds at the surface, 850 and 250 hPa, coloured by the temperature departure from the
    zonal mean. Steadiness (|mean vector| / mean speed) comes from the stream, or from
    `sfcwind` at the surface;
  - the Ekman drift, (τ × k̂)/(ρ₀ f) over an assumed 50 m layer, with |f| held at its 5° value
    nearer the equator, coloured by the SST departure from the ocean zonal mean;
  - sea-level pressure with highs and lows: a strict extremum within 1500 km (at least 1.6
    grid spacings), ≥ 1 hPa from the neighbourhood mean, not above 1000 m, and equatorward of
    75°;
  - the northward energy transport from the TOA net radiation and `surface_heat`, each
    corrected by its global mean;
  - the meteogram series.
- **Godot:**
  - `ClimateArchive` gains has_flow, get_wind, get_ocean, get_pressure, get_heat_transport
    and get_meteogram; `ClimateModel.get_flow_image` serves live mode.
  - **GPU particles:** `shaders/flow_particles.gdshader` and `explorer/flow_layer.gd`. The
    particles live in an equirectangular SubViewport; trails come from a multiply-fade, and
    the map and globe shaders composite the layer.
  - Isobars (not above 1500 m, nor poleward of 80°) and H/L labels.
  - New maps "Winds" (level chooser) and "Ocean drift" (its caption says "wind-driven surface
    drift only").
  - `explorer/heat_chart.gd`, and `explorer/meteogram.gd` (shown in Now after a click).
  - `--wind-level=`, and a playback check that covers the wind levels, the meteogram and the
    heat transport.
- **New case** `cases/bench/p9/t21_explorer.toml`: gate A at T21, 1 + 1 years, with the stream
  in year 2 and extra climatology maps (uas, vas, sfcwind, tauu, tauv, shf, rsds, rlds, rlus,
  prsn, ps, u/v/t at 850 and 250 hPa). Run `out/p9/t21_explorer`: 803 s wall at 8 threads,
  sharing the machine with regress.

**Checks:**
- **Bitwise neutrality of the stream:**
  - Test world T21, 6 days, with and without `weather`: every output file is identical.
    `meta.json` and `restart.json` differ only in the config echo.
  - Restart seam: 4 days, then a restart to 6 days in the same directory. The stream is
    byte-identical to the uninterrupted run (25 samples, 4 chunks).
  - Stored `tas` is within 0.016 K of the f32 snapshot.
- **`scripts/regress --against main`** (the six P0 cases at 1 and 8 threads, plus new t1
  against t8): **PASS**. All 18 comparisons are identical, 309–348 files each. The cases do
  not use the stream; this shows that the config, pressure-level and I/O changes are
  neutral.
- `scripts/check` passes: 164 core tests, including the new f16 tests (every f16 value
  round-trips), the transform ranges, the stream reader, stream winds and steadiness, the
  meteogram, the Ekman direction, the heat-transport symmetry and the pressure centres.
- **Headless playback:**
  - `out/p9/t21_explorer`: **68 drawn, 0 failed**. The meteogram at 48°N 10°E has 13 samples
    with t, precip, snow, psl, wind, dir and clt. Heat transport peaks at 4.76 PW northward.
    "Now" at index 0, a spin-up snapshot before the stream starts, is reported n/a for the
    winds.
  - Old T42 gate A (no wind data): **44 drawn, 0 failed**. The flow maps are not offered,
    and only the total heat transport is drawn.
  - M3 live check passes.
- **Heat transport checked against numpy:** T21 total peak 4.76 PW at about 35°N, −3.99 PW in
  the south; ocean (implied by the surface flux) max 1.84 PW; atmosphere max 4.59 PW. T42 gate
  A total: 4.76 / −3.97 PW.

**Figures** (`docs/figures/P9/`, T21 explorer run; I opened each one):
- `winds_surface_month6` (July mean):
  - The subtropical highs are in place but weak: North Pacific 1016, Azores 1015, south
    Atlantic 1015, south Indian 1022 hPa (observed about 1020–1025).
  - The thermal and monsoon lows are deep: Sahara 989, Arabia/Pakistan 979, East Asia 986 hPa
    (observed about 1000–1005). The Southern Ocean lows are 971–983 hPa.
  - Red air over the summer continents; the trades and westerlies are steady.
- `winds_surface_year`: the annual-mean pattern, with weaker centres.
- `winds_surface_now` (day 381, mid-January): synoptic lows of 955–985 hPa in both storm
  tracks, with warm (red) air ahead of the lows and cold (blue) air behind.
  - The meteogram for 50°N 10°E: T between −1 and 7 °C, rain most days with some snow, a low of
    972 hPa on day 382, and wind up to 11 m/s.
- `winds_850_month0`, `winds_250_month0` (January): westerly belts; the 250 hPa jet streams
  stand out in the snapshot `winds_250_now_globe` (day 381), as long streaks with
  eddies.
- `ocean_year`: trade-wind drift away from the equator and westerly drift towards it, with cold
  (blue) water along Peru, California and Benguela.
- `ocean_month6` (July): the strong Somali/Arabian Sea drift of the southwest monsoon.
- **Model findings:**
  - The weak subtropical highs and the deep thermal lows (above) at T21.
  - The implied ocean transport is northward across the equator (+1 to +1.8 PW between 40°S
    and 20°N). The observed transport is southward in the southern tropics, so this reflects
    the surface-flux bias under prescribed SST.
  - At T21 after 1 year, 48°N 10°E is Dsa, against Csb at T42 (the V0 finding of a summer-dry
    Europe).

**Not done in V1:**
- P/PET and the monsoon annotation: the papers could not be fetched (question 23).
- The ITCZ and subtropical-high annotations were left for the same pass as the monsoon, so the
  first annotation set ships complete; the H/L centres already mark the highs.
- Wind particles over the globe use the same 2-px dots as the map, so they are coarse when
  zoomed.

**Not fetched:**
- Priestley & Taylor (1972): AMS 403; a direct download was not allowed.
- Wang & Ding (2008): Elsevier stub; the author's copy did not resolve.
- The secondary statements of the monsoon thresholds were read only as search summaries.
- FAO-56 chapter 3 was read: the γ constants (cp 1.013 × 10⁻³ MJ kg⁻¹ °C⁻¹, ε 0.622, λ 2.45 MJ
  kg⁻¹) and e°(T) = 0.6108 exp(17.27 T / (T + 237.3)).
- The Ekman relation is now checked against Stewart, *Introduction to Physical Oceanography*
  §9.3 (see the review fixes below). The steadiness ratio is a definition, not taken from a
  source.

**Review of PR #14 (2026-12-07), fixes:**
1. A failed draw switches the flow layer off, so no particles, isobars or H/L marks stay
   over the next map. Every failure path reports through `_status`.
   - New headless check: on the T21 explorer run it fails without the fix and passes with
     it. The T42 run has no "Now" winds, so the check is skipped there.
2. Winds come from the monthly climatology first, and from the stream only where the
   climatology lacks them. The stream counts as available only if it has samples in the
   selected months; steadiness comes from the stream only in that case.
   - Test: with a stream of January only, June winds are unavailable instead of an error.
   - The T21 Year winds screenshot was compared with `docs/figures/P9/winds_surface_year.png`:
     the same flow and the same highs and lows (1013, 1015, 993 hPa …). Only the dot colours
     shift, because the annual means now come from the climatology.
3. No Ekman drift on a non-rotating planet: the map is unavailable there and the product
   returns an error, where it used to return inf or NaN (test).
4. Weather chunks are sorted by the step number in the name, not as text (test across the
   8-digit boundary).
5. An unknown `--wind-level` now gives a warning and keeps "surface" (checked with `sfc`).
6. Ekman relation cited in `ocean_drift`: Stewart §9.3, f M_Ey = −T_x, f M_Ex = T_y. The
   source gives no ρ₀ = 1025, no 50 m layer and no 5° floor; these are recorded as display
   choices of the viewer.
- The 37 wind-less "Now" steps of the T21 explorer run were the year-1 spin-up snapshots
  (days 0–360, before the weather stream starts). Fixed by the next two items.
- Playback checks: T21 explorer 68 maps drawn and T42 gate A 44 drawn, 0 failed on each; all
  UI checks pass. `scripts/check` and the M3 live check pass.

**Equilibrated part only, and the T42 explorer run (2026-12-07):**

The owner asked for this: "In general, I want equilibrated part, I want to see finished
result, not the process of equilibration."
- **Spin-up hidden.** A saved run's "Now" timeline starts at its climatology `start`, like
  the Year, Season and Month means.
  - A variable saved only during spin-up keeps its steps (e.g. a one-off orography).
  - In `atlas/archive.rs`, tested.
  - T21 explorer run: 1499 → 1462 "Now" steps.
- **Nearest step with data.** On "Now", the explorer moves to the nearest step the chosen
  map or Expert variable has. Stepping and play skip the steps without its data, in their
  direction.
  - Example: `land` is saved every 10 days, between the 6-hourly stream steps.
  - Headless check "now steps over steps without …" passes on all three runs.
- **T42 explorer run.** `cases/bench/p9/t42_explorer.toml`, run in `out/p9/t42_explorer`:
  gate A continued from its year-6 restart (day 2191.5) for year 7, with the weather stream
  and the V1 climatology maps.
  - Physics unchanged. The Courant abort is on; gate A itself ran with it off.
  - 365.25 days in 1638 s at 12 threads (0.22 model days/s); 983 MB.
  - Health: daily Courant maximum ≤ 0.73. The logged "max Courant" (1.0–1.8) is a
    different quantity; gate A's own log has a median of 1.36.
  - Playback: 71 maps drawn, 0 failed; all UI checks pass.
  - Heat transport peaks at 4.74 PW northward (gate A at T21: 4.76).
  - Meteogram at 48°N 10°E: 13 samples.
- **Figures** in `docs/figures/P9/`, opened and described:
  - `t42_winds_sfc_year.png`: trades and westerlies. The subtropical highs are 1013–1019 hPa,
    stronger than the T21 run's 1006–1015. Southern Ocean lows 977–979 hPa. Thermal lows
    over the Sahara (997–998) and India (995).
  - `t42_winds_250_jan.png`: January westerlies at 250 hPa. Warm air (red) over the North
    Pacific and North Atlantic jets.
  - `t42_ocean_year.png`: Ekman drift. Poleward drift in the trade belts, equatorward drift
    under the westerlies, divergence along the equator.
  - `t42_rain_year.png`: ITCZ and the Maritime Continent above 2000 mm/yr; Sahara,
    Kalahari, Atacama and Australia below 250 mm/yr.
- **Model finding:** 48°N 10°E (southern Germany) comes out as Csa (Mediterranean):
  1596 mm/yr, but a dry July–August below 40 mm. On Earth it is Cfb, wet in summer. This is
  a bias of the model (summer drying of mid-latitude land), not of the viewer.
- **Viewer quirk, not fixed:** the timeline slider shows no track at index 0. The same
  pixels appear in the committed T21 figures; it is cosmetic and was there before.

## 2026-12-07 — Owner decision on the P6a report: cleanup, clear-sky attribution; stopped before the refit (branch `lw-refit`)

Owner decision of 2026-12-06 (follows b48c7ad, PR #10 merged by the owner as 2e56431).

**Rulings:**
- Question 20: `rh_ref` is not a correction.
- Ruling 3: the correction is a refit of the semi-gray longwave against RRTMG only.
- Question 21: a correction is accepted at T42, with T21 reported beside it.
- Question 19: option (a); the Codron runs are rerun after the correction.
- Question 17: closed.
- Ruling 7: remove the cleanup options.
- Ruling 8: P6b not started, and no cloud, convection or surface knob changed.

**Result:** steps 0 and 1 are done. **The session stopped before step 2**, because the step 2
condition depends on a choice of reference that is the owner's (question 22). No model physics
was changed and nothing was tuned. Courant: the one model run of the round (step 1d) did not fire
the abort; its maximum is below.

### Step 0, housekeeping (ruling 7): commit d6a8593, bitwise neutral

- **Removed** (`docs/cleanup-2026-12-05.md`, "remove"), with their tests:
  - `[clouds] convective = "anvil"`, with `core_share`, `deep_sigma`, `shallow_sigma`,
    `anvil_water` and `conv_water_path` (`physics/clouds/anvil.rs` deleted);
  - `low_cloud = "slingo"`, with `inv_slope` and `inv_offset`;
  - `low_rh` and `low_rh_crit`; `low_gate`; `lts_level`; `low_thickness_deep`.
- **Kept code paths:** the defaults ("column", Sundqvist under the eq. 7 gate, θ at 700 hPa, deep
  decks exempt) stay, and their tests now run on the defaults.
- **Cases and docs:**
  - `cases/bench/p5_sweep/F/t42_r1.toml` dropped its explicit `low_rh = "sundqvist"`, which
    is the default.
  - Archived cases that set the removed keys no longer parse (note in `cases/archive/README.md`;
    use 2e56431).
  - tuning.md: the knob rows are gone and a log row is added.
- **Checks:** `scripts/check` OK. `scripts/regress --against 2e56431` PASS (6 cases × 1 and
  8 threads, identical). `t21_gate_a` 2 days identical to 2e56431 (469 files). Nothing in `out/`
  was deleted.
- **For the P7 first item (ruling 7, noted only):** `temperature = "pressure"` and the sponge stay
  case settings. The reference profile of the pressure-surface diffusion is the U.S. Standard
  Atmosphere 1976 (`docs/tuning.md`); before P7 it needs a form that does not assume Earth's
  atmosphere. Nothing implemented.

### Step 1a, clear-sky longwave: scheme or state (`tools/radiation_attrib.py lw`, `state`)

**Method:**
- **Columns:** T42 gate A (`out/p5/H/gates/gate_a`), 24 snapshots evenly over years 2–6
  (the seasons cycle through them), every 8th longitude and every latitude: 24 576 clear-sky
  columns.
- **Model side:** the model's own scheme, offline through `toyclim radiation`, reproduces the
  snapshots' `olr_cs` to −0.06 W m⁻² (global).
- **RRTMG side:** RRTMG through climlab, as in `tools/calibrate_radiation.py` (CO₂ 400 ppm, the
  other gases at climlab's APE defaults), in two settings:
  - **no ozone:** the P3 calibration reference;
  - **with ozone:** climlab's APE ozone at each column's latitude, the Earth composition that
    CERES sees.
- **Why both:** the semi-gray longwave has no ozone, and on the P3 check column ozone lowers the
  RRTMG OLR by 8.1 W m⁻².
- **Scheme part:** RRTMG(state) − scheme(state), the share of the step 3a term (CERES − model,
  +6.76) that the scheme makes.

| | Global | 90–65S | 65–40S | 40–20S | 20S–20N | 20–40N | 40–65N | 65–90N |
|---|---|---|---|---|---|---|---|---|
| 3a term, clear-sky OLR (contribution) | **+6.76** | −0.02 | +1.16 | +0.93 | +3.50 | +0.63 | +0.50 | +0.05 |
| Scheme part, RRTMG without ozone | **+4.59 (68 %)** | +0.23 | +0.60 | +0.47 | +1.92 | +0.58 | +0.56 | +0.22 |
| Scheme part, RRTMG with ozone | **−2.29 (−34 %)** | +0.07 | −0.27 | −0.67 | −0.48 | −0.56 | −0.35 | −0.03 |
| LW↓ surface, model − RRTMG without ozone (band mean) | +0.84 | +2.27 | +2.21 | −2.18 | −0.02 | +0.75 | +3.22 | +4.24 |

- **The two references disagree in sign.** Against its own fit target the scheme's OLR is
  4.6 W m⁻² too low, more than half of the term. Against the composition CERES measures it is
  2.3 W m⁻² too *high*, because it has no ozone.
- **P3 check column** (1 bar, RH 0.75; `out/lwrefit/attrib/p3_column_o3.txt`):

  | | OLR at 290 K | dOLR/dT_s, 270–300 K | ΔOLR, 400 → 800 ppm |
  |---|---|---|---|
  | toyclim | 250.0 | 1.68 | 4.91 |
  | RRTMG without ozone | 255.1 | 1.92 | 4.12 |
  | RRTMG with ozone | 247.0 | 1.82 | 3.87 |

  - The level bias changes sign with the reference.
  - Under either reference the slope is too low and the CO₂ change too high: those are scheme
    errors either way.
- **LW↓ at the surface:** global +0.84 W m⁻² against the reference without ozone and −1.18 with
  ozone. The poles are +2 to +4 W m⁻² of band area.

**State** (`state`): monthly means of the model's T, q, T_s and p_s per calendar month, from the
366 snapshots of years 2–6, on 12 288 columns. They are compared with the NCEP/NCAR reanalysis
1991–2020 monthly means:
- T at 1000–10 hPa, q at 1000–300 hPa; above that, the model's own values;
- `reference/raw/ncep_air_p`, `ncep_shum_p`, already fetched;
- RRTMG with ozone.

The table gives the clear-sky OLR change when the NCEP state replaces the model's, as
contributions to the global mean.

| | Global | 90–65S | 65–40S | 40–20S | 20S–20N | 20–40N | 40–65N | 65–90N |
|---|---|---|---|---|---|---|---|---|
| NCEP T | +1.14 | −0.09 | +0.39 | +0.36 | +0.44 | +0.02 | +0.05 | −0.03 |
| NCEP q | **+2.70** | +0.11 | +0.13 | +0.03 | **+1.53** | +0.34 | +0.38 | +0.17 |
| Both | **+3.74** | +0.02 | +0.51 | +0.35 | +1.92 | +0.34 | +0.46 | +0.15 |
| NCEP − model T, mass mean p > 100 hPa (band mean, K) | | +2.65 | +3.23 | +1.26 | +0.74 | +0.25 | +1.68 | +2.45 |
| NCEP / model q, 300–900 hPa (band mean) | | 0.63 | 0.93 | 1.07 | 0.88 | 0.94 | 0.82 | 0.69 |

**Reading of the state:**
- The model's free troposphere is **too moist**: q 12 % above NCEP in the tropics and 30–40 %
  above it near the poles.
- It is also **too cold** at middle and high latitudes: 1.3–3.2 K below NCEP, with the coldest
  biases poleward of 40°.
- The humidity carries most of the state part. Its zonal maximum, +7.8 W m⁻² near 8°N (figure),
  sits on the term's tropical maximum.

**Closing the budget (global, W m⁻²):** CERES 266.14 − model maps 259.38 = +6.76. In terms of
the sampled columns this is:
- scheme with ozone −2.29;
- the model's state against NCEP +3.74;
- CERES against RRTMG on the NCEP state +7.83 (266.14 − 258.31);
- sampling −2.53: the monthly-mean columns against the instantaneous ones −1.55, and the sample
  against the maps −0.98.

The +7.83 between CERES and RRTMG on the NCEP monthly state is as large as the whole term, and it
is not the model's. Its candidates:
- CERES EBAF Ed4.1 clear-sky fluxes come from cloud-free scenes, which are drier than the mean
  column (the model's clear sky is its full column with the cloud removed);
- NCEP's humidity;
- the monthly-mean columns;
- the APE gases.

None of these was quantified (not fetched: the CERES clear-sky definition papers).

**Against the stop condition:**
- Measured against the P3 reference, as the step text reads ("as in
  tools/calibrate_radiation.py"), the scheme carries 68 % of the term and step 2 would follow.
- Measured against Earth's composition it carries −34 %, and the stop condition holds.
- A refit to the reference without ozone would raise the model's clear-sky OLR by about
  4.6 W m⁻². It would make the scheme too high against the Earth column by about 7 W m⁻² and
  close the CERES gap by leaving the ozone absorption out. That is the compensating error that
  ruling 2(iii) rejects.
- So I stopped and report (question 22).

### Step 1b, clear-sky shortwave (`tools/radiation_attrib.py sw`)

**Method:**
- **Columns:** the same 24 snapshots and columns; the 12 288 sunlit ones count.
- **Sun:** cos zenith and flux come from the model's orbit, transcribed from `system/orbit.rs`.
  The snapshot's radiation belongs to model time (s − 1)·dt: there the terminator matches
  exactly, and at s·dt 126 cells differ.
- **Surface albedo:** rebuilt from the snapshot tiles by the `surface/albedo.rs` rules, with
  sea ice bare.
- **Check:** the offline scheme reproduces the snapshots' clear-sky ASR to −0.05 W m⁻² (global),
  and to −0.03 and −0.01 in the polar bands, so the model's sea ice is effectively bare.
- **Comparison:** the reflected clear-sky SW of the scheme (Earth ozone knobs) against RRTMG
  with ozone.

| | Global | 90–65S | 65–40S | 40–20S | 20S–20N | 20–40N | 40–65N | 65–90N |
|---|---|---|---|---|---|---|---|---|
| 3a term, clear-sky SW reflection (contribution) | **+2.96** | +0.72 | +0.58 | −0.08 | +0.35 | +0.72 | +0.10 | +0.57 |
| Scheme part (RRTMG − scheme) | **−2.80** | −0.32 | −0.46 | −0.39 | −0.84 | −0.32 | −0.22 | −0.24 |
| Surface albedo change that closes the band (term − scheme part) | | +0.14 | +0.04 | +0.01 | +0.01 | +0.03 | +0.01 | +0.13 |

- **Not the scheme:** it reflects 2.8 W m⁻² *more* than RRTMG on the same columns, so it does not
  explain the model's too-low clear-sky reflection; 5.8 W m⁻² remains for the surface and the
  state.
- **Poleward of 65°: the sea-ice surface.**
  - The sea-ice zone carries +1.00 of the +1.29 W m⁻² of the two polar bands: +0.60 south,
    +0.40 north (cells with ice in any month).
  - Ice-sheet and other land carries +0.25.
  - The scheme reflects a little more there too (−0.39 over sea ice).
  - Closing the polar bands needs about +0.14 of surface albedo over the sunlit polar cells.
  - The model's prescribed sea ice is effectively bare (0.73 / 0.33, broadband about 0.53),
    because snow on the prescribed ice is negligible (check above).
- **Elsewhere:**
  - +0.41 over land at 20–40N (zonal peak +10 W m⁻² at 18°N, the Sahara and Arabia, under the
    bare-land albedo 0.15 / 0.30);
  - +1.71 over open ocean between 65°S and 65°N, where the scheme also reflects more (−0.90
    at 20S–20N, −0.36 at 20–40N).
  - The model has no aerosol and a constant ocean albedo of 0.06. These were not separated
    (diagnosis only).

### Step 1c, trade winds (`tools/trade_stress.py`; no runs)

**Method:**
- **No stress in the outputs:** gate A saved neither the surface stress nor u, only v in 3-D.
- **Estimate:** the stress comes from the boundary-layer momentum balance, τ_x ≈ f ∫ v dp/g over
  σ ≥ 0.8. This is the lower Hadley branch, which carries the Ekman transport of the stress; it
  neglects the stress at the layer top and the eddy fluxes.
- **Fields:** ocean cells, years 2–6.
- **NCEP side:** the same estimate on NCEP/NCAR v (1000–700 hPa, ocean, 1991–2020).
- **Check:** NCEP's own surface momentum flux, `uflx`, newly fetched for this step with its
  land mask (`tools/fetch_reference.py`: `ncep_uflx`, `ncep_land`).

| 5–30°, annual mean, ocean (N m⁻²) | NH mean | NH extreme | SH mean | SH extreme |
|---|---|---|---|---|
| NCEP uflx (the reanalysis's stress) | −0.035 | | −0.046 | |
| NCEP, estimate | −0.037 | −0.065 at 20°N | −0.085 | −0.132 at 20°S |
| T42 gate A, estimate | −0.061 (×1.65) | −0.108 at 23.7°N | −0.082 (×0.97) | −0.116 at 20.9°S |
| T21 gate A, estimate | −0.037 (×1.00) | −0.067 at 19.4°N | −0.080 (×0.95) | −0.107 at 19.4°S |

- **Robustness:** the same ratios hold with σ ≥ 0.85 (T42 1.61 / 1.07, T21 0.98 / 1.04). With
  σ ≥ 0.7 they are T42 1.56 / 0.92 and T21 0.71 / 0.88.
- **Accuracy of the estimate:** it matches NCEP's stress in the north and is 1.8× too strong in
  the south, so it compares the model with NCEP only on a like-for-like basis.
- **Result: on Earth the trades are not weak.** T21 matches NCEP in both hemispheres; T42 is
  as NCEP in the south and about 1.6× stronger in the north.
- **So the weak trades of the Codron runs** (about −0.058 against about −0.085 N m⁻² needed,
  question 19) are not an Earth bias of the circulation. They belong to the warm, ice-free
  aquaplanet state.

### Step 1d, record: T21 AMIP 1 + 2 years with `rh_ref` 0.6

**Setup:** `cases/bench/lwrefit/t21_rhref06.toml`, which is `t21_gate_a` with `rh_ref` 0.6,
1 + 2 years, dt 20 min, Courant abort on. Run `out/lwrefit/t21/rhref06`, rc 0.

**Health:**
- Courant maximum 0.542, 0 steps above 0.8.
- Closure: energy 0.073 W m⁻², water −7e-6 mm/day.

**Net TOA** (`cum_toa_net`):

| Years | `t21_gate_a` (`rh_ref` 0.7) | `rh_ref` 0.6 | Difference |
|---|---|---|---|
| 2–3 | +6.17 | +7.58 | **+1.41** |
| 2 | +5.82 | +7.60 | |
| 3 | +6.38 | +7.42 | |

**Global means from the climatology maps** (rh 0.6 years 2–3 against gate A years 2–6, so the
windows differ):

| | Change |
|---|---|
| OLR | −0.33 |
| Clear-sky OLR | −0.13 |
| ASR | +0.98 |
| SW CRE | −55.51 → −54.49 (+1.02) |
| LW CRE | +0.20 |
| Cover | 0.68, unchanged |
| Precipitable water | +0.43 kg m⁻² |

**Reading:** the change has the sign the owner expected (ruling 2(ii)). Net TOA rises by about
1.4 W m⁻², through weaker SW cloud forcing. The clear-sky OLR does not rise. Nothing is chosen
from it.

### Figures (`docs/figures/lwrefit/`)

- `clear_sky_attribution_t42.png`, left panel: the zonal clear-sky OLR term peaks at
  13 W m⁻² near 10°N and 10 W m⁻² near 50°S.
  - The scheme part without ozone is a nearly flat +3 to +7 W m⁻²; with ozone it is negative
    from about 70°S to 90°N (−5 in the subtropics, about 0 at the equator) and positive only over
    Antarctica (up to +3.5).
  - The NCEP-humidity part peaks at +7.8 near 8°N, on the term's tropical maximum.
  - The NCEP-temperature part reaches +5 near 45°S.
- `clear_sky_attribution_t42.png`, right panel: the clear-sky SW term peaks at +17 W m⁻² over
  both polar sea-ice zones and +10 at 18°N. The scheme part is negative at every latitude: −2 to
  −3 in the tropics, down to −9 at the poles.
- `trade_stress_gate_a.png`: the gate A estimates lie on the NCEP estimate in the southern
  trades (−0.11 to −0.13 N m⁻² at 20°S).
  - At T42 the northern trades are stronger (−0.11 at 24°N against −0.065); T21 follows NCEP.
  - NCEP's own stress (dotted) is weaker than the estimate in the south.
  - Poleward of 35° the estimate fails: it grows far above uflx, where the eddy fluxes matter.

### Commits on `lw-refit`

- d6a8593: the cleanup (step 0).
- Step 1 commit:
  - tools: `tools/radiation_attrib.py`, `tools/trade_stress.py`, `fetch_reference.py` (two
    sources);
  - the case `cases/bench/lwrefit/t21_rhref06.toml`;
  - the figures and this entry.
- Outputs: `out/lwrefit/attrib/` (`lw`, `state`, `sw` .txt / .json / .npz), `out/lwrefit/trade_stress_*`,
  `out/lwrefit/t21/rhref06`.

### Not fetched or not read

- The CERES EBAF clear-sky definition papers (Loeb et al. 2018; the Ed4.2 "total-region" clear
  sky). The size of the clear-sky sampling bias was therefore not quantified.
- A satellite wind-stress climatology (for example SCOW). NCEP uflx stands in for it.
- The ozone, CH₄, N₂O and CFC amounts of 2001–2020 against climlab's APE defaults (not
  compared).
- PSL refused connections (504) for about 30 minutes; the download succeeded later.

## 2026-12-07/08 — Owner decision on question 22: reference check, longwave ozone, surface terms; stopped at the refit (branch `p6a-lw-ozone`)

**Decision** (2026-12-07, follows f9bb24b / PR #11), in short:
- option (a) of question 22 with a longwave ozone term, an Earth-composition parameter that is
  0 by default;
- fit targets are RRTMG only: the base terms without ozone, the ozone term with ozone;
- no cloud, convection or surface knob changes and no gate run;
- one combined proposal at the end;
- the monsoon annotation uses the 2.5 mm/day definition (ruling 5);
- P6a stays open and P6b is not started.

**Outcome:**
- step 0 passes;
- step 1a passes (RRTMG is within 2 W m⁻² of line-by-line);
- step 1b leaves **3.1–5.5 W m⁻² unexplained** (> 3);
- step 2 **stopped**: the base terms cannot meet ±1 W m⁻² at 1 bar without worsening the
  0.3 / 0.5 bar residuals (stop condition). The ozone term itself is fitted. No knob changed and
  the T21 record run was not made;
- steps 3 and 4 were done offline.

### Step 0 (ruling 2)

- PR #11 had already been rebased on main 8c9bddb and merged by the owner (bec8438) before the
  ruling arrived, so the merge commit that ruling 2 asks for was not made. The docs/progress.md
  conflict was resolved by keeping both sets of entries, main's first.
- **`scripts/regress --against 2e56431 --threads "1 8"` on bec8438: PASS.** All 18 comparisons
  are identical (6 cases × t1, t8, t1-vs-t8, 120–348 files each), with only the signed-off
  reference patches applied (`out/lwo3/regress_2e56431.log`).
- `scripts/check` passes on the branch.

### Step 1a, RRTMG set-up against a published benchmark (`tools/rrtmg_benchmark.py`)

**Benchmark:** CIRC Phase I, clear-sky cases 1–5 with LBLRTM fluxes (Oreopoulos et al. 2012,
JGR 117, D06118). Inputs and outputs were fetched from earth.gsfc.nasa.gov/climate/models/circ
into `reference/raw/circ/`; the values are transcribed in the tool's docstring. The cases run
through climlab's RRTMG_LW exactly as `radiation_attrib.rrtmg_lw` builds a column.

| Case | T_s [K] | PW [kg m⁻²] | LBLRTM OLR | RRTMG (Δ) | Δ with the CIRC level T | Δ with APE minor gases | LBL LW↓ | RRTMG LW↓ Δ | Δ with level T |
|---|---|---|---|---|---|---|---|---|---|
| 1 SGP Sep | 297.67 | 11.8 | 304.30 | 304.12 (−0.18) | −0.18 | +0.34 | 288.22 | **+9.17** | +0.03 |
| 2 SGP Jul | 308.71 | 49.0 | 292.68 | 293.98 (+1.30) | +1.28 | +1.76 | 439.25 | +2.01 | +0.26 |
| 3 SGP May | 299.86 | 23.3 | 280.80 | 281.18 (+0.38) | +0.36 | +0.88 | 333.03 | **+9.07** | +0.25 |
| 4 NSA May | 266.63 | 3.2 | 230.53 | 229.89 (−0.64) | −0.65 | −0.54 | 192.37 | +0.45 | +0.40 |
| 5 = 4, 2×CO₂ | 266.63 | 3.2 | 229.22 | 228.53 (−0.69) | −0.70 | −0.57 | 195.69 | +0.94 | +0.89 |

- **PASS:** |ΔOLR| ≤ 1.30 W m⁻² in every case (criterion 2).
- 2×CO₂ (case 4 → 5): LBLRTM 1.31, RRTMG 1.36 W m⁻².
- **Set-up as used:**
  - **Levels:** climlab puts layer temperatures at the layer midpoints. Interface temperatures
    are linear in p between them, the top interface takes the top layer's T, and the bottom
    interface is T_s.
  - **Model top:** CIRC reaches 0.07 / 0.10 hPa. The attribution columns reach σ = 0, i.e.
    0 hPa.
  - **Surface emissivity:** 1. The LBLRTM surface emission equals σT_s⁴ to 0.1 W m⁻².
  - **Gases:** the benchmark's own (CO₂ 360 / 375 / 750 ppm, CH₄ 1700 ppb, N₂O 310–320 ppb,
    CFC-11 278, CFC-12 503, CCl₄ 110 ppt, O₃ 287–350 DU). H₂O is handed over as
    q = vmr·M_w/M_d, so climlab rebuilds the CIRC volume mixing ratio exactly.
- **Finding, not a failure:** with a skin much warmer than the lowest air (cases 1 and 3, 8 and
  6 K), the bottom interface at T_s puts **+9 W m⁻²** into the surface LW↓. The OLR is not
  affected. This matters for every LW↓ comparison against RRTMG; the model's columns have a
  smaller skin–air contrast.
- The APE minor gases (CH₄ 1650, N₂O 306 ppb, no CFCs) raise the OLR by 0.1–0.5 W m⁻².

### Step 1b, the +7.83 W m⁻² between CERES and RRTMG on the NCEP monthly state (`tools/clear_sky_reference.py`)

**Method:**
- The 12 288 monthly columns of 2026-12-07: T42 gate A, years 2–6, every 8th longitude.
- RRTMG with APE ozone.
- Each candidate is swapped in alone against its parent.
- The base `v0` reproduces 258.31.

| Candidate | Parent | Global OLR | Δ | 90–65S | 65–40S | 40–20S | 20S–20N | 20–40N | 40–65N | 65–90N |
|---|---|---|---|---|---|---|---|---|---|---|
| v0: the state of 2026-12-07 | | 258.31 | | | | | | | | |
| gas: CO₂ 390.6 ppm, CH₄ 1809, N₂O 324 ppb, CFC-11 240, CFC-12 526, CCl₄ 88 ppt (NOAA GML 2001–2020) | v0 | 257.94 | **−0.36** | −0.01 | −0.05 | −0.06 | −0.13 | −0.06 | −0.04 | −0.01 |
| qx: q handed to climlab as q/(1 − q) | gas | 257.88 | −0.06 | | | | −0.04 | | | |
| R1 q rebuilt from monthly RH, q_sat over water | gas | 258.25 | +0.31 | +0.04 | +0.16 | +0.02 | −0.09 | +0.00 | +0.12 | +0.04 |
| R1 q rebuilt from monthly RH, q_sat over ice below 0 °C | gas | 259.66 | +1.71 | +0.10 | +0.43 | +0.23 | +0.27 | +0.19 | +0.37 | +0.13 |
| **up:** R2 q at 300–100 hPa instead of the model's | gas | 259.66 | **+1.72** | +0.05 | +0.01 | +0.14 | **+1.07** | +0.34 | +0.09 | +0.03 |
| r2_low: NCEP-DOE R2 T and q over R1's ranges | gas | 260.13 | +2.19 | +0.09 | +0.41 | +0.22 | +0.76 | +0.23 | +0.35 | +0.13 |
| r2: R2 q also at 300–100 hPa | r2_low | 262.06 | +1.93 | +0.05 | +0.02 | +0.15 | +1.20 | +0.36 | +0.11 | +0.04 |
| skt: R1 skin temperature instead of the model's T_s | gas | 256.66 | −1.28 | −0.33 | −0.06 | −0.11 | +0.03 | −0.01 | −0.43 | −0.36 |
| **daily:** mean of R1 daily-mean columns (2015, every 3rd day, 137 216 columns) − OLR of the month's mean column | | | **+1.05** | +0.07 | +0.21 | +0.20 | +0.16 | +0.15 | +0.20 | +0.07 |

**Reading, candidate by candidate:**
- **Gas amounts:** −0.36. The 2001–2020 gases lower the reference and widen the gap. The
  q convention adds −0.06.
- **Second data set:** NCEP-DOE R2 (1991–2020 monthly long-term means; R2 has no specific
  humidity on pressure levels, so q comes from RH·q_sat). ERA5 could not be used, see "Not
  fetched".
  - Below 300 hPa, R2 against R1 is between +0.5 and +1.9. The RH → q rule alone moves R1 by
    +0.31 (water) or +1.71 (ice), so the rule, not the reanalysis, carries most of it.
  - **Above 300 hPa the state of 2026-12-07 used the model's q.** The model is too moist there
    (step 3e). R2's q gives +1.72, almost all of it tropical. This **1.7 W m⁻² belongs to the
    model's state, not to the reference.**
- **Monthly-mean against instantaneous columns (observed):** +1.05. These are daily means, so
  the synoptic part only; the diurnal cycle is not resolved.
- **CERES definition** (EBAF Ed4.1 Data Quality Summary, read in full,
  `reference/raw/papers/ceres_dqs/`):
  - `clr_t` (clear sky for the total region) = the observed cloud-free flux + ΔC, with ΔC
    from Fu–Liou on GEOS-5.4.1 T, q and O₃.
  - It is "defined in a manner that is more in line with how clear-sky fluxes are represented
    in climate models". It is the right product, and it was already the one used.
  - Global LW ΔC = −2.2 W m⁻² (`clr_c` 268.30 → `clr_t` 266.13 in the file). Interannual σ is
    0.15; the regional uncertainty is 1 W m⁻² (RMS against MERRA-2, ERA-Interim and ERA5).
  - Regional clear-sky TOA LW uncertainty: 4.6 W m⁻² (DQS Table 6-1). The DQS gives no global
    value.
  - Using `clr_c` would widen the gap by 2.2.
- **Skin temperature:** R1's skin is colder than the model's AMIP T_s at high latitudes
  (−1.28). T_s is observed SST in the model, so this measures R1's skin, not a model error; it
  is not counted.
- **Not covered:** aerosol. The MACv2 clear-sky longwave effect is +1.2 W m⁻² at TOA (Kinne
  2019, step 3d), and CERES sees it while RRTMG here has none. Counting it would widen the gap
  by about 1.2.

**Remaining:** CERES 266.14 − RRTMG(best observed state, instantaneous) = 266.14 − (258.31 −
0.42 + 1.72 + 1.05) = **5.48 W m⁻²** with R1 below 300 hPa. With R2 throughout it is
266.14 − (262.06 − 0.06 + 1.05) = **3.09**. Counting the aerosol longwave, 4.3–6.7.

**Against the stop condition:** the unexplained part stays above 3 W m⁻². Step 1a shows
RRTMG within 1.3 W m⁻² of line-by-line, positive in the moist case. So 1b does not change which
reference is right, and step 2 went ahead under the rule. The remainder sits on the observed
side: reanalysis upper-tropospheric humidity (R1 and R2 differ by up to 1.9 W m⁻² aloft), the
diurnal sampling, and the CERES clear-sky product.

### Step 1c, the step 1a table of 2026-12-07 restated

CERES `clr_t` 266.14 − model maps 259.38 = **+6.76 W m⁻²** (global; T42 gate A):

| Part | 2026-12-07 | Restated | Uncertainty, source |
|---|---|---|---|
| Scheme (model scheme − RRTMG with ozone, same columns) | −2.29 | −2.29 | RRTMG − LBLRTM −0.7 to +1.3 (CIRC, step 1a); APE ozone profile not checked |
| Model state (observed − model state, RRTMG) | +3.74 | **+5.46** (+3.74, plus the upper-tropospheric q, +1.72, that 2026-12-07 counted in the reference) | ±1.5: R1 against R2 below 300 hPa, RH → q rule |
| Sampling: model monthly against instantaneous columns, sample against maps | −2.53 | −2.53 | 2026-12-07 |
| Reference chain: gases and q convention | (in the +7.83) | −0.42 | ±0.05 |
| Reference chain: observed monthly against daily columns | (in the +7.83) | +1.05 | synoptic only; diurnal part not resolved |
| **Unexplained** (CERES − RRTMG on the best observed state) | +7.83 (whole chain) | **+5.48** (R2 throughout: +3.09; with the aerosol longwave: +1.2 more) | CERES regional 4.6; ΔC regional 1, global interannual 0.15 |
| Sum | +6.75 | +6.75 | |

### Step 2, longwave correction (ruling 3)

**Code** (`physics/radiation/semigray.rs`, `world.rs`):
- New key `[radiation] lw_ozone_tau`, default 0.
- It adds a gray absorption optical depth to the window band (the 9.6 µm band lies in
  8–14 µm). It is spread over the layers with the shortwave ozone's ln-p Gaussian (`ozone_p`,
  `ozone_width`).
- **Bitwise neutral:** a 5-day `t21_gate_a` (semigray, SW ozone on) gives identical output from
  the main binary and the branch, 469 files. None of the six regress cases uses semigray.
- **Column test `lw_ozone_term`:**
  - 0 leaves every optical depth unchanged;
  - the term adds exactly τ to the window band only, more than 80 % of it above 200 hPa;
  - it lowers the OLR;
  - OLR = σT⁴ for an isothermal column;
  - TOA net = heating + surface to 1e-6.

**Ozone term** (`tools/calibrate_lw_ozone.py`):
- Target: RRTMG(APE ozone) − RRTMG(no ozone) on the 24 576 instantaneous clear-sky columns of
  T42 gate A, with the RRTMG results of 2026-12-07.
- Model: the scheme's ΔOLR between τ and 0. One parameter, area-weighted least squares; the
  base knobs are held.

| Base knobs | lw_ozone_tau | ΔOLR RRTMG | ΔOLR scheme | Column rms | Band residuals (90–65S … 65–90N) |
|---|---|---|---|---|---|
| P3 | **0.0438** | −6.88 | −6.79 | 0.76 | +0.38, +0.86, +0.09, −0.71, +0.02, +0.97, +0.83 |
| Refit, scale 0.25 (below) | 0.0435 | −6.88 | −6.79 | 0.76 | same within 0.01 |

The term reproduces the global ozone effect within 0.1 W m⁻² and every band within 1 W m⁻².

**Base terms** (`tools/calibrate_radiation.py --lw-only --start-lw --mean-1bar-scale s`):
- Fit set and weights as in P3, stated before fitting: 630 columns at 0.3 / 0.5 / 1 bar, OLR
  and LW↓ / 8, CO₂ pairs / 1, T_s pairs / 2. RRTMG without ozone.
- One residual is added: the mean OLR residual over the twelve 1-bar, 400 ppm columns with T_s
  270–300 K (RH 0.5 / 0.75 / 1), divided by s.
- The shortwave and the Earth ozone are kept from P3.
- s = 0.25 was the stated choice; s = 1.0, 0.5 and 0.1 map what the form can meet
  (`tools/refit_frontier.py`).

| | P3 (recorded) | s 1.0 | s 0.5 | **s 0.25** | s 0.1 |
|---|---|---|---|---|---|
| Mean OLR residual, 1 bar, 270–300 K (target ±1) | −4.37 | −3.65 | −2.44 | **−1.05** | −0.21 |
| 0.3 bar OLR max / rms | 11.08 / 2.95 | 10.89 / 2.97 | 10.57 / 3.12 | 10.20 / **3.44** | 9.96 / 3.71 |
| 0.3 bar LW↓ max / rms | 17.71 / 8.99 | 17.92 / 9.11 | 18.57 / 9.32 | **19.59 / 9.57** | 20.21 / 9.73 |
| 0.5 bar OLR max / rms | 6.22 / 2.57 | 6.55 / 2.59 | 7.10 / 2.83 | **7.93 / 3.36** | 8.45 / 3.77 |
| 0.5 bar LW↓ max / rms | 16.73 / 5.11 | 17.34 / 5.21 | 18.36 / 5.40 | **19.51 / 5.65** | 20.20 / 5.81 |
| 1 bar OLR max / rms | 9.59 / 4.86 | 8.95 / 4.30 | 7.94 / 3.51 | 6.76 / 3.01 | 6.03 / 3.00 |
| 1 bar LW↓ max / rms | 15.21 / 5.30 | 14.74 / 5.24 | 13.95 / 5.19 | 13.06 / 5.20 | 13.43 / 5.24 |
| OLR at 290 K, RH 0.75 (RRTMG 255.1) | 250.0 | 250.7 | 251.9 | 253.2 | 254.1 |
| dOLR/dT_s 270–300 K (RRTMG 1.92) | 1.68 | 1.68 | 1.67 | 1.66 | 1.66 |
| ΔOLR 400 → 800 ppm (RRTMG 4.12) | 4.91 | 4.93 | 4.96 | 4.99 | 5.01 |

**Stop condition met:**
- Every pull of the 1-bar mean toward 0 worsens the 0.3 and 0.5 bar residuals beyond their
  recorded values, already at s = 1.0, where the mean only reaches −3.65.
- The slope and the CO₂ change do not improve either: the form ties them to the level.
- So no knob was changed. The P3 tests 1–7 and the SCM RCE rerun were not needed and not run,
  because the defaults are unchanged (`scripts/check` passes).
- The T21 AMIP record and the regress reference patches were not made. None of the six regress
  cases uses semigray, so a future default change needs no patch there.
- **What the form meets:** the ozone term (fitted). With the stated weights, the 1-bar mean
  comes within 1.05 of ±1, at a cost of +0.5 / +0.8 W m⁻² OLR rms at 0.3 / 0.5 bar.
- **Effect on the T42 columns, clear-sky OLR against the gate's scheme:**
  - ozone term with the P3 base: **−6.79**;
  - s 0.25 base + ozone term: **−3.60** (the base alone +3.19). The scheme then sits −1.31
    below RRTMG with ozone, against +2.29 above it now.

### Step 3, sizes of the other terms (offline, `tools/radiation_attrib.py terms`, `tools/state_bias.py`)

**Method:** the 12 288 sunlit columns of the `sw` attribution (T42 gate A, 24 snapshots), the
model's own scheme. Each number is the net TOA change, global mean over all sampled columns
including night. It is bracketed by the clear-sky value (clouds transparent) and the clear-sky
value × (1 − the snapshot's cloud cover) (clouds mask fully).

| Item | Source | Clear sky | Cloud-masked | Bands (clear sky; 90–65S … 65–90N) |
|---|---|---|---|---|
| (a) Snow on the prescribed sea ice at 0.5 m | CAM 3.0 TN-464 §6.1, §6.3 | **−1.23** | **−0.49** | −0.51, −0.06, 0, 0, 0, −0.08, −0.56 |
| (b) Snow-free land albedo from the CERES map (median of snow-free months) | CERES EBAF Ed4.1 surface | +1.16 | +0.43 | 0, +0.01, +0.11, +0.30, +0.22, +0.40, +0.12 |
| (b′) Same, darkest month | as (b) | +1.70 | +0.66 | |
| (c) Ocean, Jin et al. form, clear sky (f_dif 0.15, 7 m s⁻¹) | Jin, Charlock & Rutledge (AMS 2006 preprint 5.5) | +0.89 | +0.19 | −0.06, −0.33, +0.17, +0.87, +0.30, −0.01, −0.05 |
| (c′) Ocean, diffuse albedo (overcast case) | as (c) | −1.00 | −0.27 | |
| (d) Aerosol, MACv2 total direct effect | Kinne (2019) ACP 19, 10919, Table 3 | −2.3 (solar −3.5, IR +1.2) | all sky −1.1 (solar −1.8, IR +0.66) | |

**(a) Why snow on the prescribed sea ice is negligible: the design.**
- `surface/sea_ice.rs` (`pr.fixed` branch) and `surface/prescribed.rs`: snow falling on
  prescribed ice joins the ocean reservoir, and `ice_snow` is never incremented. The snapshot
  `snw` is land snow.
- This is documented ("no snow on prescribed ice"), not a defect. It differs from the source the
  ice thickness came from: CAM 3.0 (Collins et al. 2004, NCAR/TN-464+STR, §6.1) keeps snow on
  prescribed ice prognostic, "the maximum snow depth is fixed at 0.5 m". Its §6.3 albedos (snow
  0.96 / 0.68, bare ice 0.73 / 0.33, melt −0.10 / −0.15 per K, cover h_s/(h_s + 0.02 m)) are
  ours already.
- The table's value is the cap, an upper bound: 96 % cover all year, melt darkening from the
  cell T_s.
- A prognostic snow would sit between 0 and −1.2 clear-sky (−0.5 cloud-masked), mostly in
  spring before the melt.

**(b) Bare land:**
- The map is the CERES EBAF Ed4.1 clear-sky surface albedo (sfc_sw_up_clr_t / down, the
  MODIS-based surface product). It takes the median of the months with albedo < 0.45 per 1°
  cell, is averaged onto 6931 T42 cells, and is split into bands with the model's 1 : 2 ratio.
- It is darker than 0.15 / 0.30 (broadband 0.227) almost everywhere except the deserts.
- So it would **raise** the net TOA by 0.4–1.2, away from CERES. The model's clear-sky
  reflection deficit over land at 20–40N (+0.41 of 2026-12-07) is therefore not the land
  albedo; the aerosol is the candidate there (dust).
- **Proposed form:** SPEC.md §9.4.6's optional soil albedo map, filled for Earth with this
  snow-free surface albedo (until PV splits vegetation from soil). Off by default.

**(c) Ocean:**
- The Jin form gives the sun-weighted open-ocean albedo **0.058** in clear sky and a diffuse
  albedo of 0.065, against the constant 0.06.
- The all-sky effect lies between +0.19 and −0.54: **about −0.2 ± 0.4**, the smallest term.
- Its own corrections were not applied: f_c of eqs. 11–13, the foam of eq. 14, chlorophyll.

**(d) Aerosol:**
- From Kinne (2019) Table 3, the present-day total aerosol direct effect: −1.1 W m⁻² all sky and
  −2.3 clear sky.
- **As an Earth-composition term** (like ozone, off for other worlds) it would close 3.5 of the
  +2.96 W m⁻² clear-sky SW reflection term (more than all of it). It adds +1.2 to the clear-sky
  longwave greenhouse.
- Size only; no climatology file was fetched (MACv2 is gridded, monthly, 1°).

**(e) Humidity and temperature** (`tools/state_bias.py`, model monthly means against R1 and R2
1991–2020 on their pressure levels; figure `docs/figures/lwo3/state_bias_t42.png`):

| Level [hPa] | T − R1, global [K] | T − R1, 65–90N | q / R1 − 1, global | 20S–20N | 65–90N | q / R2 − 1, global |
|---|---|---|---|---|---|---|
| 1000 | +0.8 | +4.0 | −5 % | −4 % | +33 % | −2 % |
| 850 | −0.6 | +1.7 | +26 % | +26 % | +41 % | +13 % |
| 700 | −0.3 | +1.2 | +21 % | +28 % | +45 % | +17 % |
| 500 | +0.2 | +0.7 | +28 % | +36 % | +66 % | +56 % |
| 400 | +0.1 | +0.3 | +38 % | +46 % | +96 % | +111 % |
| 300 | −1.1 | −2.9 | +11 % | +5 % | +119 % | +157 % |
| 200 | −6.1 | −16.3 | | | | +88 % |
| 150 | −8.2 | −20.0 | | | | +49 % |
| 100 | −6.1 | −12.7 | | | | +25 % |
| 30 | +7.8 | +19.9 | | | | |

- **Moisture:**
  - The excess sits in the free troposphere, 850–400 hPa, not at the surface: the lowest level
    is −5 % against R1.
  - Precipitable water 1000–300 hPa is 24.8 kg m⁻² against 20.5 (R1) and 21.2 (R2), +21 %.
  - Tropics: 39.5 against 31.7. High latitudes: +46 % at 65–90N.
  - Strongest in summer over land: JJA 40–65N 25.8 against 19.1.
  - R2 (RH over ice) puts the upper-tropospheric excess at +100–160 % at 400–300 hPa, R1 at
    +11–38 %. The upper-level observed humidity is poorly constrained.
- **Temperature:**
  - Below 400 hPa the model is within ±1 K except the subtropical 850 hPa (−2.1 K at 40–20S,
    the trade inversion) and the Arctic surface (+4 K at 1000 hPa).
  - **The cold bias is the upper troposphere and tropopause:** −6 K at 200 hPa globally, −16 to
    −20 K at 200–150 hPa poleward of 65°, −2 to −3 K in the tropics.
  - The stratosphere at 50–20 hPa is +8 to +9 K globally and up to +31 K over Antarctica.
  - R1 and R2 agree within 0.4 K.
- **Candidate processes (diagnosis only):**
  - **Moisture:** the vertical moisture transport by convection and the boundary layer above
    the boundary layer. The excess starts at 925–850 hPa and grows with height, while the
    lowest level is right. This points at detrainment / mixing (SBM `rh_ref` relaxation, the
    shallow-convection gap of question 13) rather than surface evaporation.
  - **Temperature:** too much longwave cooling at the extratropical tropopause and too little
    in the stratosphere. Both are signatures of a missing ozone longwave term: ozone absorbs
    upwelling 9.6 µm radiation and warms the tropopause layer, and it cools the stratosphere by
    emission. The upper-level water excess adds to the cooling at 300–200 hPa.
  - The stratospheric warm bias is also where L26 has few levels and the shortwave ozone sits
    (ozone_p 64 hPa).
- **Figure `state_bias_t42.png`** (four panels, annual zonal means):
  - **T against R1 and R2 (top):** almost identical. A blue band of −6 K or less spans
    300–100 hPa poleward of 30° in both hemispheres and deepens to −20 K near the poles. The
    tropics are −2 to −4 K at 100–200 hPa. Red (> +6 K) covers 50–10 hPa poleward of 40°.
  - **q / R1 − 1 (bottom left, 1000–300 hPa):** +20–50 % in the tropics at 500–300 hPa and
    more than +60 % at 300–500 hPa near both poles.
  - **q / R2 − 1 (bottom right, to 100 hPa):** saturates above +60 % from 600 to 150 hPa except
    a dry patch (−20 to −40 %) at 150–200 hPa, 40–60°S.

### Step 4, proposal (nothing run)

**Predicted net TOA at T42**, from model − CERES = **+3.61 W m⁻²** (maps +4.63 against CERES
+1.02; the cum value is +4.45). Offline, instantaneous radiative effects at fixed state. A
negative change moves toward CERES.

| Item | Source | Predicted Δ net TOA |
|---|---|---|
| L1. Longwave ozone term, τ 0.0438, with the P3 base | RRTMG (ruling 3) | **+5 to +6.8** (clear sky +6.79; ozone sits above most clouds) |
| L2. Instead of L1: base refit s 0.25 + ozone term | RRTMG, worsens 0.3 / 0.5 bar | +3.0 to +3.6 |
| a. Snow on prescribed ice, CAM 3.0 rule (prognostic, cap 0.5 m) | Collins et al. 2004 | −0.5 to −1.2 (cap bound) |
| b. Soil / background albedo map | CERES EBAF surface | +0.4 to +1.2 |
| c. Ocean zenith-angle albedo | Jin et al. 2006 | −0.2 ± 0.4 |
| d. Aerosol direct effect as an Earth-composition term | Kinne 2019 (MACv2) | −1.1 (all sky) |

**Totals against CERES:**
- **Step 3 items only (a–d):** +3.61 − 0.86 + 0.80 − 0.18 − 1.1 = **+2.3** (range +1.2 to
  +3.4).
- **With L1:** **+8 (+6 to +10)**.
- **With L2:** **+5.5 (+4.2 to +7)**.
- Every combination stays above 1.5 W m⁻². The physically complete longwave (ozone) moves the
  model further from CERES. This confirms what question 22 expected: the present clear-sky
  agreement rests on the missing ozone absorption compensating the too-moist, too-cold state and
  the too-low base terms.

**Single knob (Hourdin et al. 2017 read; Mauritsen et al. 2012 not obtained):**
- Hourdin et al.: the global energy balance is "a dominant shared target", adjusted "in
  atmosphere-only simulations exposed to observed sea surface temperatures". The parameters used
  are first those "entering in the parameterization of clouds" (their Fig. 1, after Mauritsen et
  al. 2012: entrainment, conversion of cloud water to rain, cloud inhomogeneity, ice fall
  speed), then snow and sea-ice albedo.
- In this model the corresponding cloud knob is the in-cloud water cap **`[clouds] water_max`**
  (frozen at 1.1655e-4 kg/kg; logged range 1e-4–1e-3). It plays the role of the conversion
  threshold to rain in Hourdin's item (f).
- **Logged sensitivities** (T21, P4 configuration, so indicative):
  - 1e-4 → 1.5e-4: net TOA +8.99 → +4.21;
  - 2e-4 → 3e-4: +3.70 → +1.14;
  - that is about −10 W m⁻² per 1e-4 near the frozen value, and −2.6 per 1e-4 above 2e-4.
- **To close:**
  - step 3 items only: about +2.3, so water_max ≈ 1.4e-4 (range 1.3–1.5e-4);
  - with L1: +8, so ≈ 2.5–3e-4.
- **Its cost (from the logged runs):**
  - **P4 criterion 3 / tropical net CRE:** from about −31 to −38 W m⁻² at 1.5e-4 (CERES −14.6),
    i.e. it worsens a recorded failure.
  - The 10°S–10°N water path moves away from Cloud_cci (the reason the range was lowered on
    2026-11-24).
  - Albedo +0.015 per 0.5e-4.
- **P5 rows:** the albedo and net TOA rows move toward CERES. The logged water_max runs were
  P4 runs scored on P4 criteria, not on the P5 rows, so the effect on the other P5 rows is not
  known without a T42 run.
- **Not recommended alone.** A cloud knob would close the balance by compensating the
  humidity error of step 3e. The physically preferred lever is the free-tropospheric humidity
  (convection / boundary layer). It is outside this round (ruling 4) and needs a ruling.

### Figures (`docs/figures/lwo3/`)

- **`refit_frontier.png`, left: OLR rms against the 1-bar mean residual.**
  - The 1-bar rms (green) falls from 4.86 to 3.0 as the mean goes from −4.4 to −0.2.
  - The 0.3 and 0.5 bar curves (blue, orange) rise monotonically from 2.95 / 2.57 to
    3.71 / 3.77.
  - No point lies in the grey ±1 band with both curves at their P3 values.
- **`refit_frontier.png`, right: LW↓ rms.** 0.3 bar rises 8.99 → 9.73, 0.5 bar 5.11 → 5.81,
  1 bar flat at 5.2–5.3.
- **`state_bias_t42.png`:** described under step 3e.

### Commits on `p6a-lw-ozone`

- Single commit, containing:
  - the `lw_ozone_tau` key (default 0, bitwise neutral) and its column test;
  - the tools: `rrtmg_benchmark.py`, `clear_sky_reference.py`, `calibrate_lw_ozone.py`,
    `state_bias.py`, `refit_frontier.py`; `radiation_attrib.py` (`terms`, gas and q options);
    `calibrate_radiation.py` (`--lw-only`, `--start-lw`, `--mean-1bar-scale`, the 1-bar mean in
    the report); `fetch_reference.py` (NCEP-DOE R2 T and RH, R1 daily T 2015, R1 skin T, NOAA
    GML gases);
  - the figures, tuning.md and this entry.
- Outputs:
  - `out/lwo3/`: `bench/`, `ref/`, `cal_m*/`, `o3_*/`, `terms*/`, `state/`, `neutral/`,
    `regress_2e56431.log`;
  - papers under `reference/raw/papers/` (cam3, jin2004, kinne, tuning, ceres_dqs).

### Not fetched or not read

- **Loeb et al. (2020, J. Climate 33)**, the EBAF Ed4.1 paper: OpenSky bot check, data.ucar 404,
  AMS 403. The DQS was read instead.
- **ERA5 as the second data set:** the WeatherBench2 zarr copy needs the `numcodecs` package.
  Its installation was refused by the session's permission check, so NCEP-DOE R2 stands in.
  **Owner: allow the package (or another ERA5 route) if ERA5 is wanted.**
- **HCFC-22** (NOAA GML file, 404): kept at 0 as before.
- **Sub-daily observed columns:** the diurnal part of the instantaneous bias is not covered.
- **Mauritsen et al. (2012, JAMES):** Wiley returns 403 to automated fetching. Its Fig. 1
  parameter list is quoted from Hourdin et al. (2017), which was read
  (NOAA repository PDF).
- **Perovich et al. (2002)**, SHEBA snow-covered sea-ice albedo: Wiley 403. The CAM 3.0 snow
  rule was used instead.
- **The CICE / CESM documentation pages:** www2.cesm.ucar.edu presents a certificate chain that
  is rejected. The CAM 3.0 technical note was read from the WRF mirror
  (www2.mmm.ucar.edu/wrf/site_linked_files/phys_refs/sw_lw/CAM.pdf).
- **Jin et al.:** the open 2006 conference preprint was read
  (ams.confex.com/ams/pdfpapers/112718.pdf), not the 2011 Optics Express paper.
- **The MACv2 gridded climatology files:** not fetched (size only).

## 2026-12-08 — Owner decision on question 24: ozone record run, humidity diagnosis, window exponent, snow on ice, aerosol design; stopped by the ozone run (branch `p6a-humidity`)

**Decision** (2026-12-08, follows 2a65381 / PR #16), in short:
- option (iv) first: the longwave ozone term measured in a run;
- the humidity diagnosis is the main item;
- the longwave base is worked offline only;
- snow on prescribed ice as an option, and the aerosol term as a design;
- every run is a T21 record run against t21_gate_a; no default changes and no gate;
- the round ends with one combined proposal for a T42 gate;
- ERA5 is the second data set.

**Outcome:**
- **Stopped at the combined run.** The ozone run moves the stratospheric temperature bias the
  wrong way at 50–30 hPa, a stop condition. Against R1 and ERA5, the 20°S–20°N bias at 50 hPa
  goes from −0.7 / −0.9 K to +5.4 / +5.2 K, and the global bias from +2.4 to +6.8 / +6.9 K.
  The tropopause (150–100 hPa) and 70 hPa improve by 1.7–7 K. Steps 6 (combined run) and 7
  (T42 proposal) were therefore not made: both include the ozone term.
- The steps that do not depend on the ozone term were finished:
  - step 2 (humidity diagnosis);
  - step 3 (window exponent, offline);
  - step 4 (snow on ice);
  - step 5 (aerosol design).
- Steps 2b and 2c find no defect:
  - every scheme uses the curve it cites (TJ16 eq. 1, liquid);
  - the budget closes to 0.007 mm/day.
- **Run health:** no Courant abort in any run.
  - The health monitor (the abort's metric) peaks at 0.51–0.55, with no step above 0.8.
  - The 5-day `max Courant` log line peaks at 0.83–1.12 in single windows in every run,
    including the unchanged control (1.03). The two diagnostics differ; this was not
    investigated further.

### Step 1: ozone record run (`cases/bench/humid/t21_o3.toml`, `out/humid/t21/o3`)

T21 AMIP, 1 + 2 years, gate A with `lw_ozone_tau` 0.0438. The control is
`out/humid/t21/budget`: t21_gate_a with the moisture budget switched on, which is bitwise
identical in all fields. Both are compared over years 2–3 with `tools/record_compare.py`
(`out/humid/cmp/o3/`).

| quantity | control | ozone | Δ |
|---|---|---|---|
| net TOA, cum. integral, years 2–3 [W m⁻²] | +6.26 | +10.04 | **+3.78** (year 2 +3.87, year 3 +3.69) |
| energy_diag dN against CERES | +5.38 | +9.15 | +3.77 |
| — clear-sky SW reflection term | +3.41 | +3.50 | +0.08 |
| — SW CRE term | −10.03 | −10.59 | −0.56 |
| — clear-sky OLR term | +7.24 | +13.41 | +6.17 |
| — LW CRE term | +4.84 | +2.94 | −1.91 |
| OLR / clear-sky OLR | 228.24 / 258.88 | 223.98 / 252.72 | −4.26 / −6.17 |
| precipitable water [kg m⁻²] (ERA5 24.27) | 27.33 | 28.17 | **+0.84** |
| precipitation [mm/day] | 2.98 | 2.85 | −0.13 |
| P5 rows at T21 (information) | 16 / 19 | 16 / 19 | land T2m RMSE fails (4.90), G passes (1.93) |

- **Measured against offline:** the clear-sky OLR falls by 6.17 W m⁻², at the offline
  −6.79 (RRTMG −6.88). The net TOA rises only +3.78, against the offline +5 to +6.8. The
  difference is the LW cloud term (−1.91: high clouds now cover more of a smaller clear-sky
  emission) and the SW cloud term (−0.56).
- **PW** rises by 0.84 kg m⁻², mostly in the tropics (+1.51). The warmer tropopause lets more
  water through: q at 100 hPa against ERA5 goes from +82 % to +164 %. This works against the
  humidity item.
- **Temperature bias against R1 1991–2020, by band [K]** (control → ozone):

  | band | 200 hPa | 150 hPa | 100 hPa | 70 hPa | 50 hPa | 30 hPa | 20 hPa | 10 hPa |
  |---|---|---|---|---|---|---|---|---|
  | global | −6.1 → −4.8 | −7.8 → −6.0 | −5.9 → −2.8 | −3.4 → +1.7 | **+2.4 → +6.8** | **+11.3 → +12.5** | +13.5 → +12.6 | +1.9 → +1.5 |
  | 20°S–20°N | −2.3 → −0.9 | −2.6 → −0.9 | −3.7 → −0.5 | −5.5 → +1.5 | **−0.7 → +5.4** | **+7.6 → +9.5** | +9.4 → +8.7 | −1.6 → −2.8 |
  | 40–65°N | −9.7 → −8.4 | −14.3 → −12.4 | −9.9 → −6.9 | −3.3 → +0.4 | **+4.0 → +7.2** | **+13.5 → +14.2** | +15.9 → +15.1 | +4.0 → +4.2 |
  | 65–90N | −15.8 → −14.4 | −18.6 → −17.0 | −10.7 → −9.1 | +0.3 → +1.5 | +11.2 → +11.6 | +23.2 → +22.3 | +25.4 → +24.4 | +10.7 → +12.2 |

  ERA5 (1990–2019, mixed-phase RH, `tools/humidity_bias.py`) agrees:
  - 50 hPa: global +2.4 → +6.9, 20°S–20°N −0.9 → +5.2, 40–65°N +4.4 → +7.6;
  - 100 hPa: global −5.0 → −1.9, 20°S–20°N −1.9 → +1.3.
- **Reading.** The term places its absorption like the shortwave ozone (`ozone_p` 6430 Pa,
  `ozone_width` 1). Window-band absorption there warms the 70–30 hPa layer by 4–7 K in the
  tropics and subtropics. That is right at 100–70 hPa, where the model was too cold, and
  wrong at 50–30 hPa, which was already warm. In the real stratosphere the 9.6 µm band mainly
  cools by emission above the ozone maximum; a single gray absorber in the window band
  absorbs upwelling tropospheric radiation at every level where it sits. The vertical
  placement and the missing emission-side cooling are open questions for the owner
  (question 25 below); the term is not adopted.

### Step 2: humidity diagnosis

#### 2a. RH against ERA5, R1 and R2 (`tools/era5_wb2.py`, `tools/humidity_bias.py`)

- **ERA5 route.** WeatherBench 2 ERA5 hourly climatology 1990–2019, 64 × 32, 13 levels
  (`numcodecs` installed per ruling 4). 344 MB raw; derived monthly
  `reference/derived/era5_wb2_monthly.npz`. Global TCWV 24.27 kg m⁻².
- **ERA5 RH is "with respect to saturation over mixed phase"** (ERA5 documentation, Guideline 10,
  read verbatim). The model RH is therefore computed three ways from the same snapshots:
  - with the model's own curve (TJ16, liquid);
  - with IFS Tetens over water;
  - with the IFS mixed-phase rule.
  R1 and R2 RH are compared as stored (their convention was not verified, see below).
- Annual global RH [%]. The model columns are own rule / water / mixed; the reference columns
  are ERA5 / R1 / R2. The q bias is against ERA5.

  | level | T42 gate A model | ERA5 / R1 / R2 | q / ERA5 − 1 (T42) | T21 model | q / ERA5 − 1 (T21) |
  |---|---|---|---|---|---|
  | 850 hPa | 80 / 79 / 81 | 63 / 62 / 68 | +20 % | 82 / 82 / 83 | +26 % |
  | 500 hPa | 51 / 52 / 61 | 37 / 41 / 38 | +36 % | 55 / 56 / 67 | +35 % |
  | 300 hPa | — | 33 / 39 / 32 | — | 59 / 66 / 99 | +74 % |
  | 200 hPa | 63 / 80 / 136 | 24 / – / 37 | +112 % | 64 / 81 / 139 | +115 % |

  T21 is the control `out/humid/t21/budget`, years 2–3.
- **By band (T21, own rule / mixed vs ERA5):**
  - 20°S–20°N: 850 hPa 83 vs 65, 500 hPa 42 / 43 vs 35, 150 hPa 66 / 163 vs 35;
  - 65–90°N: 850 hPa 87 / 94 vs 64, 500 hPa 81 / 118 vs 49, 200 hPa 76 / 189 vs 7, with
    q +70 % / +77 % / +277 % and T at 200 hPa −16.2 K.
- **Seasons** (DJF / JJA rows in `out/humid/rh/*/humidity_bias.txt`): the polar excess is
  present in both seasons and is not systematically largest in winter. At 65–90°N, q at
  850 hPa is +68 % in DJF and +61 % in JJA; at 500 hPa it is +24 % and +107 %.
- **PW excess by band (T21, model − ERA5, kg m⁻²):**

  | 90–65S | 65–40S | 40–20S | 20S–20N | 20–40N | 40–65N | 65–90N |
  |---|---|---|---|---|---|---|
  | +1.03 | +2.76 | +2.67 | +2.65 | +3.58 | **+4.74** | +3.28 |

  In absolute terms the largest excess is in the northern mid-latitudes. The tropics are only
  +7 % (41.5 vs 38.9).
- **The RH excess is real, not a definition effect.** Under the model's own curve, which gives
  the lowest model RH, the lower troposphere is 17–23 points too moist everywhere. RH under the
  mixed rule (ERA5's) is higher still.
- **Figures** `docs/figures/humid/rh_t42_gate_a.png` and `rh_t21_gate_a.png` (opened). Six
  panels each:
  - **Model RH (mixed rule):** two subtropical dry tongues (20–30 % at 500 hPa near ±25°),
    saturated or supersaturated (> 100 %, white) poleward of ±50° at all heights above
    700 hPa, and above about 250 hPa everywhere.
  - **ERA5:** dry tongues reaching 15–25 % from 600 to 200 hPa, a moist tropical column
    (50–60 % up to 150 hPa), and 10–20 % in the polar upper troposphere.
  - **Model − ERA5:** within ±10 points only in the subtropical mid-troposphere cores; 20–40
    points too moist in the lowest 150 hPa; more than +40 poleward of 50° and above 300 hPa.
  - **Own rule − mixed rule:** 0 to −10 points below the 0 °C level, then down to below −40
    above 400 hPa and poleward of 50°. This is the size of the curve difference.
  - **Model − R1 and − R2:** the same pattern. R1 has no RH above 300 hPa.
  - T21 looks like T42 but with a single, broader tropical maximum and weaker dry tongues.

#### 2b. Saturation formula per scheme

- Every scheme calls one function, `Condensable::qsat`:
  - large-scale condensation: `physics/condensation.rs`, the LS step;
  - the SBM parcel and reference profile: `physics/convection.rs`;
  - clouds: `physics/clouds/mod.rs` and `clouds/low.rs`;
  - the boundary-layer surface q_sat at T_s: `physics/boundary_layer.rs`;
  - the moisture probes and the atlas.
- That function is Thatcher & Jablonowski (2016) eq. 1: over liquid at every temperature,
  fixed L = 2.5 × 10⁶ J kg⁻¹, e₀ 610.78 Pa at 273.16 K. SPEC.md §9.4.4 says "One saturation
  curve (over liquid) is used at all temperatures; document this." **The code matches its
  source; this is not a defect** by the stop rule's definition. It is a documented
  simplification.
- The ice fraction of condensate (`ice_ramp`) only splits the latent heat. It does not change
  q_sat.
- **Ratio of the model's curve to the IFS curves** (Cy41r2 Part IV eqs. 7.4–7.6, 7.90):

  | T [K] | model / IFS water | model / IFS mixed (= ice below 250.16 K) |
  |---|---|---|
  | 300 | 0.974 | 0.974 |
  | 263 | 1.000 | 1.070 |
  | 243 | 1.042 | 1.395 |
  | 213 | 1.248 | 2.131 |
  | 193 | 1.627 | 3.034 |

- **Offline sizing** (`tools/saturation_rule.py`, every snapshot column, fixed state). PW change
  in kg m⁻². The lower bound cuts q to the new q_sat; the upper bound keeps the RH relative to
  each scheme's curve.

  | rule | T21 global | T42 global | 65–90° bands |
  |---|---|---|---|
  | water | −0.10 / −0.03 | — | — |
  | mixed (IFS) | −0.31 / −0.46 | −0.27 / −0.43 | −0.34 to −0.79 |
  | ice below 273 K | −0.35 / −0.56 | −0.30 / −0.53 | — |

  The PW excess over ERA5 is +3.05 (T21) and +2.85 (T42). **No rule reaches a quarter of the
  excess offline (0.76).** The curve explains most of the upper-tropospheric RH excess but
  little of the PW, which sits below 700 hPa.

#### 2c. Moisture budget by process (`[climatology] moisture_budget`, `tools/moisture_budget.py`)

- **New diagnostic, output only:**
  - per-scheme Δq in the physics driver;
  - semi-Lagrangian clip, advection, mass fixer and time filter in the dynamics
    (`primitive/qbudget.rs`).
  - The grid-point humidity has no hyperdiffusion, so that term is absent by construction.
- **Bitwise neutral:**
  - off: 549 / 549 files identical with main;
  - on: all fields identical; only the configuration echo in restart.json and meta.json
    differs.
- **Closure over years 2–3 of the control:**
  - physics total +0.0009 mm/day against E − P of the maps +0.0032;
  - all terms +0.0068 mm/day against the storage change −0.0002 mm/day.
  - **No conservation defect.**
- **Column tendency [mm/day]:**

  | process | global | 90–60S | 60–30S | 30–10S | 10S–10N | 10–30N | 30–60N | 60–90N |
  |---|---|---|---|---|---|---|---|---|
  | boundary layer (= evaporation) | +2.99 | +0.43 | +2.55 | +4.07 | +4.18 | +4.21 | +2.22 | +0.81 |
  | convection (SBM + dry adj.) | −0.68 | −0.11 | −0.40 | −0.48 | −1.34 | −0.87 | −0.61 | −0.36 |
  | large-scale condensation | −2.31 | −0.85 | −2.57 | −1.77 | −3.12 | −2.92 | −2.03 | −1.18 |
  | advection (SL) | +0.04 | +0.54 | +0.47 | −1.77 | +0.35 | −0.37 | +0.45 | +0.75 |
  | negative fill (clip + fixer) | −0.04 | −0.01 | −0.03 | −0.04 | −0.06 | −0.05 | −0.03 | −0.01 |
  | rain evaporation / time filter / other | 0.00 | | | | | | | |

- **Figure** `docs/figures/humid/moisture_budget_t21.png` (opened). Eight panels of
  ∂q/∂t (g/kg/day) against latitude and σ:
  - **Boundary layer:** a source of 1–2+ below σ 0.75 between 40°S and 40°N, strongest at
    σ ≈ 0.87 in the subtropics.
  - **Advection:** removes −0.5 to −1 at σ 0.8–0.95 in the subtropics (the trades carry it
    equatorward and up). It moistens +0.1 to +0.5 above σ 0.7, with two plumes at ±25–40°
    and a tropical one up to σ 0.3.
  - **Large-scale condensation:** the main sink everywhere, −0.2 to −1 through the
    troposphere, strongest at σ 0.8 in the tropics and storm tracks.
  - **Convection:** a weak sink, −0.2 to −0.5, confined below σ 0.7 and near the equator.
  - The other four panels are blank at this scale.
- **Tropical excess (20°S–20°N, +20 % q at 850 hPa, RH 83 vs 65):**
  - Convection removes only 1.34 of 4.6 mm/day at 10°S–10°N. Globally the convective
    precipitation is 0.67 of 2.98 mm/day (22 %); large-scale condensation does the rest.
  - SBM relaxes towards rh_ref 0.7 only in columns where deep convection fires. With the P5
    trigger (`bl_trigger_rh` 0.85, `deep_requires_pt`), that is rare. The lower troposphere
    therefore fills to grid-scale saturation (LS sink at σ 0.79: −0.81 g/kg/day) before it
    rains.
  - The excess is a **removal-pathway** effect: too little convective drying. The curve is not
    the cause, since at 285–300 K the curves agree within 3 %.
- **High-latitude excess (60–90°, +70 to +100 % at 850–500 hPa, RH 81–87 vs 49–64):**
  - The local source is small (boundary layer +0.13 to +0.30 g/kg/day near the surface).
    Advection brings +0.10 to +0.17 at σ 0.5–0.8, i.e. poleward transport.
  - The only sink is large-scale condensation at 100 % RH on the liquid curve. Convection is
    near zero above σ 0.9.
  - The air is therefore held at liquid saturation, which at 243–263 K is 7–40 % above the
    mixed / ice curve. Together with a model that is 3–16 K too cold aloft, this leaves q too
    high against a reference whose RH is 49–64 % w.r.t. mixed.
  - This excess is a **saturation-curve plus transport** effect. Its PW weight is small:
    65–90°N has PW 9.85 vs ERA5 6.57, but the two polar caps cover 9 % of the globe. It is
    large in percent but contributes ≈ 0.2 of the +3.05 global excess. Most of the global
    excess comes from 20–65° (+2.7 to +4.7 kg m⁻²), where large-scale condensation is again
    the main sink.

#### 2d. Single-factor record runs (T21 AMIP 1 + 2 years, years 2–3 against the control)

**Stated before running** (in the case headers, `cases/bench/humid/`):

| run | change | source / range | expected |
|---|---|---|---|
| `mixed` | `[moisture] saturation = "ifs_mixed"` (every scheme) | IFS Cy41r2 Part IV eqs. 7.4–7.6, 7.90 (the rule of ERA5's RH) | PW down, offline −0.3 to −0.5 kg m⁻² (2b); upper-tropospheric q down most |
| `trigger080` | `bl_trigger_rh` 0.85 → 0.80 | logged range 0.80–0.90 (SPEEDY v41 B.2 eq. 8; ICOADS) | more deep convection in the tropics (2c: convection removes too little), drier lower troposphere, PW down |
| `rhref08` | `rh_ref` 0.7 → 0.8 | logged range 0.5–0.8 (Frierson 2007 §4b) | PW down by about 0.4 (the mirror of the rh_ref 0.6 record, +0.43) |

**Results.** Global means. The "PW excess removed" row is the fraction of the T21 excess over
ERA5 TCWV (+3.05 kg m⁻²).

| quantity | control | mixed | trigger080 | rhref08 |
|---|---|---|---|---|
| PW [kg m⁻²] (ERA5 24.27) | 27.33 | **25.60 (−1.74)** | 27.13 (−0.20) | 26.70 (−0.64) |
| PW excess removed | — | **57 %** | 7 % | 21 % |
| PW Δ by band, 90S→90N (7 bands) | — | −1.2, −1.5, −1.5, −2.1, −1.4, −1.6, −1.9 | −0.1, 0.0, −0.3, −0.2, −0.3, −0.4, −0.2 | −0.3, −0.3, +0.1, −1.6, −0.1, 0.0, +0.1 |
| precipitation [mm/day] (GPCP 2.69) | 2.98 | 3.18 | 2.94 | 3.14 |
| convective / large-scale P (budget) | 0.68 / 2.31 | 0.64 / 2.54 | 1.14 / 1.81 | 0.47 / 2.67 |
| clear-sky OLR [W m⁻²] | 258.88 | 264.35 (+5.46) | 259.00 (+0.12) | 260.01 (+1.12) |
| net TOA, cum. [W m⁻²] | +6.26 | **+0.11 (−6.15)** | +7.64 (+1.38) | +4.76 (−1.50) |
| Δ split: clear SW / SW CRE / clear OLR / LW CRE | — | −0.31 / +1.39 / −5.46 / −1.79 | −0.08 / +1.40 / +0.12 / −0.07 | −0.08 / +1.69 / −1.12 / −2.00 |
| dN against CERES (energy_diag) | +5.38 | −0.76 | +6.76 | +3.91 |
| q / ERA5 − 1, global, 850 / 500 / 300 / 200 / 100 hPa [%] | +26 / +35 / +74 / +115 / +82 | +22 / +11 / +6 / −1 / −28 | +23 / +39 / +84 / +131 / +98 | +26 / +19 / +46 / +89 / +60 |
| RH (IFS mixed) global, 850 / 500 / 200 hPa (ERA5 63 / 37 / 24) | 83 / 67 / 139 | 82 / 54 / 60 | 81 / 67 / 140 | 83 / 65 / 130 |
| T − R1 global, 300 / 200 / 100 / 50 hPa [K] | −2.1 / −6.1 / −5.9 / +2.4 | −3.0 / −5.5 / −3.2 / +6.8 | −1.7 / −5.9 / −6.1 / +2.0 | −2.6 / −6.2 / −5.8 / +2.7 |
| P5 rows at T21 (information) | 16 / 19 | 16 / 19 | **18 / 19** | 15 / 19 |
| P5 rows that change | — | + G (1.76), + land T2m (3.47); − subtropical minima (2.56 / 2.22) | + zonal P corr (0.853), + G (1.65) | − named regions (central Australia), G 2.01 |
| Courant maximum (log line / health monitor) | 1.03 / 0.52 | 0.93 / 0.52 | 1.04 / 0.51 | 1.12 (day 60) / 0.54 |

- **The mixed-phase rule is the only change that reaches a quarter of the PW excess**, and it
  goes far beyond the offline estimate: −1.74 against −0.3 to −0.5. Three things add to it:
  - the direct cap aloft;
  - the 2.6 % lower Tetens water curve at 300 K, which also lowers the surface q_sat in the
    boundary layer (evaporation +0.19 mm/day, but a lower boundary-layer q);
  - the response: a drier column emits more (clear-sky OLR +5.5), and the troposphere cools
    by about 1.0 K at 700–300 hPa (against ERA5), which removes more water.
  - **It removes the upper-tropospheric excess** (200 hPa +115 % → −1 %; tropical 100 hPa now
    −24 %, too dry). **It leaves the lower-tropospheric excess** (850 hPa +26 % → +22 %; RH 82
    vs 63). That part is the removal-pathway problem of 2c.
  - **Energy:** the net TOA falls by 6.15 W m⁻², from +6.26 to +0.11 (dN against CERES +5.38
    → −0.76). That is the largest single term measured in this round, and it overshoots on its
    own at T21.
  - **Stratosphere:** like the ozone run, it warms 70–30 hPa by 3.7–5.6 K (global 50 hPa
    +2.4 → +6.8). The upper troposphere and stratosphere are drier, so they emit less.
  - **Precipitation:** rises to 3.18 (GPCP 2.69), and the subtropical-minima row fails.
- **The trigger at 0.80** doubles the tropical convective rain (2.60 vs 1.34 mm/day at
  10°S–10N) as expected. But the PW barely moves (−0.20): convection only replaces large-scale
  condensation as the sink, at nearly the same RH. The q excess aloft rises (the deeper
  convection detrains higher). The SW CRE weakens (+1.40), so the net TOA rises. Best P5 count
  (18 / 19).
- **rh_ref 0.8:** PW −0.64 (expected −0.4; the sign as expected). It is concentrated in the
  tropics (−1.55) and reduces the mid- and upper-tropospheric excess (500 hPa +35 → +19 %).
  Convective rain falls to 0.47 mm/day. Net TOA −1.50: the clear-sky OLR rises 1.1 and the LW
  CRE falls 2.0, partly offset by SW CRE +1.69. Loses a P5 row at T21.
- **Best humidity change for step 6:** `saturation = "ifs_mixed"` has a published source and
  reduces the q bias (PW −57 % of the excess; the q profile improves at every level above
  850 hPa). It was **not combined** because step 6 was stopped by the ozone condition.
- **Figure** `docs/figures/humid/q_bias_record_runs.png` (opened). Five panels; lines are
  control, o3, mixed, trigger080 and rhref08.
  - **q / ERA5 − 1, global and 20°S–20°N:** every run except mixed has a maximum of +100 to
    +200 % at 150 hPa. o3 is the moistest above 300 hPa (+190 % at 100 hPa in the tropics).
    Mixed (green) stays within ±25 % from 600 to 150 hPa and turns negative at 100 hPa
    (−24 to −28 %). Below 700 hPa all five lie together at +10 to +26 %.
  - **40–65°N and 65–90°N:** the 150–200 hPa maximum (+170 to +280 %) falls to +30 / +80 %
    with mixed. The lower-tropospheric +40 to +70 % is barely changed by any run.
  - **Global RH (mixed rule) against ERA5 (dashed):** all runs are 15–20 points moist at
    850 hPa. Above 400 hPa the non-mixed runs climb to 130–140 % at 200 hPa (supersaturated
    with respect to ice), while mixed stays at 55–60 %. ERA5 falls from 75 % at 1000 hPa to
    18 % at 150 hPa.

### Step 3: longwave base, offline

#### 3a. The s 0.25 refit against the P3 criteria as written

The refit is the 1-bar mean scale 0.25 point of the frontier (`out/lwo3/cal_m025`). Offline
tests come from `radiation_report_knobs` (`TOYCLIM_RAD_KNOBS=<file>`); RCE uses
`toyclim scm` with the P3 RCE case.

| P3 criterion | as written | P3 defaults | s 0.25 refit | verdict |
|---|---|---|---|---|
| 1 structure (tests 1–3) | code tests | pass | pass (same code) | pass |
| 2 OLR rms ≤ 4 at 0.3 / 0.5 / 1 bar | ≤ 4 | 2.95 / 2.57 / 4.86 | 3.44 / 3.36 / 3.01 | pass |
| 2 LW↓ rms ≤ 8 | per pressure | 8.99 / 5.11 / 5.30 | **9.57** / 5.65 / 5.20 | **fail at 0.3 bar** (pooled 0.3–1 bar ≈ 7.1 under the question 9 reading; P3 defaults ≈ 6.7) |
| 2 SW | ≤ 10 % | pass | 7.3 / 8.2 % | pass |
| test 4 OLR(288) within 8 of 251.1; slope 1.7–2.5 | | 246.19, 1.716 | 249.42, **1.695** | **fail (slope)** |
| test 5 2×CO₂ ΔOLR 2.5–5 | | pass | 4.71 | pass |
| test 6 absorption 0.17–0.24, albedo 0.107 ± 0.015 | | pass | 0.196, 0.116 | pass |
| test 7 spectrum shift | | pass | pass | pass |
| 3 RCE T_s 283–293 K, 2×CO₂ | | 287.45 / 291.54 (+4.09) | 285.50 / 289.27 (+3.77) | pass |
| 4 aquaplanet | 3-D | — | not evaluable offline | — |
| 5 cost | | 21 % | same code | pass |

**The s 0.25 refit fails two criteria as written:** the test 4 slope and the 0.3 bar LW↓ rms.

#### 3b. A separate pressure exponent for the window band (`lw_n_window`)

- `calibrate_radiation.py --window-n` frees one exponent for the window line term, start
  `lw_n`, bounds 0–2. The fit uses the P3 weights, with and without the 1-bar mean scale 0.25.
  Runs are in `out/humid/win/`.
- Rows are 0.3 / 0.5 / 1 bar; OLR and LW↓ rms are in W m⁻². Slope, ΔOLR and the 1-bar mean
  come from `calibration.md`; the P3 test 4–5 values come from `radiation_report_knobs`.

| fit | `lw_n` / `lw_n_window` | OLR rms | LW↓ rms | 1-bar mean OLR residual | dOLR/dT_s 270–300 (calib.) / test 4 slope | ΔOLR 2×CO₂ (calib. / test 5) |
|---|---|---|---|---|---|---|
| P3 defaults | 0.453 / — | 2.95 / 2.57 / 4.86 | 8.99 / 5.11 / 5.30 | ≈ −4.4 | 1.68 / 1.716 | 4.91 / — |
| s 0.25 refit | 0.457 / — | 3.44 / 3.36 / 3.01 | 9.57 / 5.65 / 5.20 | −1.05 | 1.66 / 1.695 | 4.99 / 4.71 |
| window, P3 weights | 0.779 / 0.338 | 2.96 / 2.60 / 4.54 | **7.52** / 5.26 / **4.08** | −3.97 | 1.71 / 1.742 | 5.06 / 4.72 |
| window, s 0.25 | 0.771 / 0.331 | 3.25 / 3.14 / 2.77 | 8.05 / 5.75 / 4.11 | **−1.01** | 1.70 / **1.726** | 5.13 / 4.80 |

- **The second exponent moves the frontier.** At the same 1-bar mean (−1.0) it improves on the
  s 0.25 refit in every OLR rms (by 0.19 / 0.22 / 0.24) and in LW↓ at 0.3 and 1 bar (−1.5 / −1.1).
- **Window s 0.25 against the P3 criteria:**
  - test 4 now passes: OLR(288) 249.60, slope 1.726;
  - test 5 passes (4.80), and tests 6 and 7 pass (SW unchanged);
  - criterion 2 OLR passes;
  - **LW↓ at 0.3 bar is 8.05, still above 8 per pressure** (pooled 0.3–1 bar ≈ 6.4);
  - RCE: 285.49 K at 400 ppm and 289.54 K at 800 ppm, ΔT +4.05. Pass.
- **It does not reach the P3 0.3 / 0.5 bar OLR rms** (2.95 / 2.57). The frontier of
  question 24 is shifted, not removed.
- **Exponents:** the window band falls off with pressure much more weakly (0.33) than the
  lines (0.77). The window continuum is a self-broadened water-vapour term, closer to
  pressure-independent per unit water mass than the line wings.
- **Slope and 2×CO₂:** the slope rises from 1.66 to 1.70 (calib.) and from 1.695 to 1.726
  (test 4); the 2×CO₂ ΔOLR rises from 4.99 to 5.13 (calib.) and from 4.71 to 4.80 (test 5).
  Both change, so **the CO₂-band variant of question 11 was not fitted**.
- **Nothing is adopted;** no case sets `lw_n_window`.

### Step 4: snow on prescribed sea ice (`[surface.ocean] snow_on_ice`, `out/humid/t21/snow`)

- **The CAM 3.0 rule** (Collins et al. 2004, TN-464 §6.1):
  - snow on sea ice is prognostic;
  - it accumulates from snowfall and melts by the surface energy balance;
  - the depth is capped at 0.5 m in uncoupled runs, with ρ_s 330 kg m⁻³;
  - rain has no effect.
- **Implementation:**
  - the snow is kept per ice area;
  - when the prescribed concentration shrinks, the snow on the lost ice goes to the ocean;
  - sublimation takes snow first; frost adds to it;
  - meltwater and the excess above the cap go to the ocean;
  - the existing CAM6 snow-cover albedo and conduction (S/(S + 6.6 kg m⁻²), k_s 0.31) act
    on it.
- **Column tests** (`surface::sea_ice::tests`):
  - `snow_on_prescribed_ice_conserves_water`: 1e-12 relative, caps 165 and 0.001 kg m⁻²,
    concentration 0.9 → 0 → 0.9;
  - `snow_on_prescribed_ice_off_is_unchanged`;
  - `snow_on_prescribed_ice_insulates_and_brightens`.
  - All pass. Bitwise neutral when off: 550 / 550 files.
- **T21 record run, 0.5 m, years 2–3 against the control:**

  | quantity | control | snow | Δ |
  |---|---|---|---|
  | net TOA, cum. [W m⁻²] | +6.26 | +6.09 | −0.17 (year 2 +0.29, year 3 −0.63) |
  | clear-sky SW term | | | −0.85 (clear-sky ASR −0.85) |
  | SW CRE term / clear-sky OLR term / LW CRE term | | | +0.45 / +0.31 / −0.07 |
  | PW [kg m⁻²] | 27.33 | 27.19 | −0.15 (90–65S −0.51) |
  | T − R1 90–65S, 300 / 200 hPa | −4.1 / −11.2 | −4.7 / −11.6 | −0.7 / −0.4 |
  | P5 rows at T21 (information) | 16 / 19 | 16 / 19 | land T2m RMSE 4.43 → 3.95, G 2.05 → 1.94 pass; named regions fail (central Australia) |

- **Reading.** Snow brightens the ice: clear-sky ASR falls by 0.85 W m⁻². The clouds return
  about half of it (+0.45 SW CRE), and the net TOA changes by only −0.17. The year-to-year
  noise of a single 2-year T21 run is ± 0.4 (year 2 +0.29, year 3 −0.63). The polar southern
  troposphere cools by 0.4–0.7 K, which is the wrong way against R1 there.
- The P5 changes (land T2m, G, named regions) lie at grid points far from sea ice. They are
  the internal variability of a 2-year T21 window, not an effect of the option.

### Step 5: design proposal, Earth-composition aerosol (no code)

- **Form.** One aerosol layer in the semi-gray two-stream, shaped like the ozone term: a
  vertical column optical depth spread by a profile, with three parts:
  - **Shortwave:** extinction τ_a in each SW band, scaled from 550 nm by an Ångström law,
    with a single-scattering albedo ω_a and an asymmetry g_a. It is added to the Rayleigh /
    dry-air optics of each layer, using the same δ-two-stream combination as the clouds
    (optical depths add; ω and g weighted by scattering).
  - **Longwave:** an absorption optical depth in the window band only (coarse dust and sea
    salt).
  - **Vertical profile:** exponential in height with scale height H_a above the surface
    (∝ p^{H/H_a} in σ).
- **Parameters** (Earth values from MACv2, Kinne 2019, JAMES 11, global annual means):

  | key | meaning | Earth value | source |
  |---|---|---|---|
  | `aerosol_tau` | column AOD at 550 nm | 0.122 (fine 0.063, coarse 0.058; anthropogenic 0.032) | Kinne (2019) |
  | `aerosol_angstrom` | Ångström exponent | ≈ 0.72 (AOD 0.144 at 0.45 µm, 0.081 at 1.0 µm) | Kinne (2019) |
  | `aerosol_ssa` | single-scattering albedo at 550 nm | 0.941 | Kinne (2019) |
  | `aerosol_g` | asymmetry parameter | 0.702 | Kinne (2019) |
  | `aerosol_lw_tau` | window-band absorption τ | ≈ 0.05 (AOD 0.049 at 10 µm) | Kinne (2019) |
  | `aerosol_h` | scale height | 1.5–2 km (to be fitted) | Kinne (2019) gives four altitude regimes; to be read |

- **Expected size**, Kinne's direct effect at TOA:
  - total aerosol −2.3 W m⁻² clear-sky, −1.1 all-sky;
  - IR +1.2 clear-sky, +0.66 all-sky.
  - In the model's terms: net TOA −0.4 to −1.1 W m⁻², clear-sky SW reflection +2 to +2.5.
- **Calibration:** τ, ω and g are taken from the paper. H_a and the Ångström split are fitted
  only against RRTMG (the P3 tool and columns) with an aerosol profile of those optics. No
  fit against CERES.
- **Source data:** MACv2 global means (read). The gridded monthly MACv2 climatology could later
  give a latitude / season field; it was not fetched.
- **A world without aerosol** (default, every non-Earth world): all parameters 0. The term is
  then absent and the code bitwise neutral, as with `lw_ozone_tau`. A world generator could
  set dust-like values for dry worlds, but that is not proposed here.
- **Ordering:** aerosol belongs with the clear-sky SW items. The clear-sky SW reflection term
  of the control is +3.41 W m⁻² against CERES (too little reflection), and an aerosol term of
  +2 to +2.5 would close most of it.

### Steps 6 and 7: not made (stop condition)

- The ozone run moved the 50–30 hPa temperature bias the wrong way (step 1). Step 6 combines
  the ozone term with the humidity and snow items, and step 7 predicts a T42 gate from it.
  Both were therefore left undone.
- No Earth-slab equilibrium estimate was made.
- The measured T21 effects that a later proposal could use (years 2–3, net TOA from the
  cumulative integral):

  | item | Δ net TOA | Δ PW | 50 hPa T bias (global) | P5 rows at T21 |
  |---|---|---|---|---|
  | `lw_ozone_tau` 0.0438 | +3.78 | +0.84 | +2.4 → +6.8 (wrong way) | 16 / 19 |
  | `saturation = "ifs_mixed"` | −6.15 | −1.74 | +2.4 → +6.8 (wrong way) | 16 / 19 |
  | `snow_on_ice` 0.5 | −0.17 | −0.15 | +2.4 → +2.6 | 16 / 19 |
  | `bl_trigger_rh` 0.80 | +1.38 | −0.20 | +2.4 → +2.0 | 18 / 19 |
  | `rh_ref` 0.8 | −1.50 | −0.64 | +2.4 → +2.7 | 15 / 19 |

  Summed, ozone + mixed + snow give −2.5 W m⁻² at T21 if the effects add. That is not measured.
  The T21 control is at +6.26, and T42 gate A at +4.46 (2026-12-03).

### New code (all off by default, bitwise neutral)

- **Moisture budget diagnostic** (`[climatology] moisture_budget`):
  - physics driver per-scheme Δq;
  - `primitive/qbudget.rs`;
  - headless writes `climatology/moisture_budget.json`.
- **`[moisture] saturation = "ifs_mixed"`:**
  - `Condensable::qsat` / `dqsat_dt`, and the LS condensation and SBM parcel slopes;
  - unit test `ifs_mixed_saturation` (values against eqs. 7.4–7.6 and 7.90, continuity at
    250.16 / 273.16 K, slope against a finite difference);
  - single-column test `conservation_with_ifs_mixed_saturation`: every scheme and the chain
    conserve energy (1e-6) and water (1e-9) in four columns (moist land, ocean, snow melt,
    sea ice), and the land column rains.
- **`[surface.ocean] snow_on_ice`:** three column tests.
- **`[radiation] lw_n_window`:** test `lw_n_window_option`.
- **`radiation_report_knobs`** (ignored test): P3 tests 4–7 for a knob file.
- **Neutrality:** a 12-day t21_gate_a variant with the final build against main 3a012fc gives
  551 files, all identical except meta.json's `git_hash` ("-dirty"). The budget option on
  changes only the configuration echo. `cargo test --release`: 169 + 8 + 2 pass.
  `cargo fmt --check` and `cargo clippy --all-targets -D warnings` are clean.
- **Tools:**
  - `era5_wb2.py` (fetch / derive ERA5);
  - `humidity_bias.py`, `saturation_rule.py`, `moisture_budget.py`, `record_compare.py`,
    `humid_profiles.py`;
  - `calibrate_radiation.py --window-n`.
- **Python dependency:** `numcodecs` 0.17.1 in `.venv/` (owner ruling 4 of 2026-12-08), used
  only by `tools/era5_wb2.py fetch` to decode the zarr chunks.
- **Cases** `cases/bench/humid/`: `t21_budget`, `t21_o3`, `t21_mixed`, `t21_trigger080`,
  `t21_rhref08`, `t21_snow`.
- **Outputs** under `out/humid/`:
  - runs in `t21/`;
  - `rh/`, `cmp/`, `win/`, `p3/`, `neutral/`;
  - binaries in `bin/` (`toyclim_round` ran the 2d and snow runs).

### Figures (`docs/figures/humid/`, all opened)

- `rh_t42_gate_a.png`, `rh_t21_gate_a.png` (step 2a);
- `moisture_budget_t21.png` (step 2c);
- `q_bias_record_runs.png` (step 2d).

### Not fetched or not read

- **NCEP R1 and R2 relative-humidity convention** (over water or ice at cold temperatures):
  not verified. R1 and R2 RH are compared as stored.
- **Kinne (2019)** altitude regimes: the paper's four regimes were noted but its vertical
  profiles were not transcribed. The MACv2 gridded files were not fetched.
- **Mauritsen et al. (2012):** still unread (Wiley 403).
- **IFS Cy41r2 Part IV:** the direct ECMWF PDF link was too large for the fetch tool. The same
  document came through the second link and was read with pdftotext
  (`reference/raw/papers/ifs_cy41r2/`).
- **Buck (1981) and Alduchov & Eskridge (1996):** not read; their constants are taken as quoted
  in IFS Part IV eq. 7.5.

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

19. **P6a: the Codron (2012) heat-transport peak fails (−35 % / −33 %; limit ±30 %)**
    (2026-12-06; entry 2026-12-05/06, step 4).
    - **Evidence:**
      - Ekman run, 1.5-layer as in the paper: +2.02 / −2.01 PW at ±16.6°, against +3.1 at 18°N
        and −3.0 PW at 19°S.
      - Rows passing: peak latitudes, the equatorial minimum (2.2 K) and conservation (8e-15).
      - The aquaplanet is ice-free and 9 K warmer than the paper's at the equator (inert run
        35.6 °C against 27 °C; poles 12 °C).
      - Trade stress about −0.058 N m⁻² at 19°; the paper's transport needs about −0.085.
      - No run equilibrated in 25 years (trends 0.02–0.04 K/yr).
    - **Not done:** no tuning (stop condition), no further runs.
    - **Options:**
      - (a) Record the failure as caused by the atmosphere (weak trades in a warm, ice-free
        aquaplanet). Keep P6a open until the Earth energy-balance correction (question 20),
        then rerun the three cases.
      - (b) Rerun now with the paper's unstated settings varied: no diurnal cycle, or
        perpetual equinox. This is not tuning, but the paper gives no values.
      - (c) Continue the three runs to equilibrium first: about 15 more years, 4 h at 2 threads
        each, or 1.3 h at 8.
    - **Recommendation:** (c) with (a). The rows should be judged at equilibrium, and the warm
      bias is the same one that question 20 addresses.
    - **Owner (2026-12-06, ruling 5):** option (a). The row stays failing, P6a stays open, and the
      three runs are rerun after the correction to the 10-year equilibrium test (cap 60 years).
    - **Step 1c (2026-12-07):** Earth's trades in gate A are not weak (boundary-layer estimate
      against NCEP: T21 ×1.00 / ×0.95, T42 ×1.65 / ×0.97, NH / SH). The weak aquaplanet trades
      belong to its warm, ice-free state, not to an Earth bias of the circulation.

20. **Step 3b: the Earth slab equilibrates at 294.88 K, 2.9 K above 284–292 K**
    (2026-12-06; entry 2026-12-05/06, steps 3a–3c).
    - **Evidence:**
      - Equilibrium in s4 (years 31–40), ice-cover fraction 0.018.
      - T21 AMIP net TOA +6.27 (T42 +4.45; CERES +1.06). Effective feedback 1.16 W m⁻² K⁻¹.
      - Ocean surface net under AMIP +10.4 W m⁻² against about +0.95 published.
    - **Proposal (3c):** `rh_ref` 0.7 → 0.6 (inside the owner's range 0.5–0.8). Test with T21
      and T42 AMIP 1 + 5 years; accept only if |net TOA − CERES| ≤ 1.5 at both and the P5
      rows stay 18 / 19; then rerun the slab.
    - **Not done:** nothing tuned or run (proposal only, as ruled).
    - **Owner (2026-12-06, ruling 2):** `rh_ref` is not a correction (radiation bias against its
      reference, wrong sign through cloud, compensating error). Ruling 3: refit the semi-gray
      longwave against RRTMG. Step 1d records the `rh_ref` 0.6 change (entry 2026-12-07). The
      refit is held at question 22.

21. **Resolution dependence of the energy balance** (2026-12-06; entry, step 3a): T21 gate A
    nets +1.8 W m⁻² more than T42 (LW CRE +3.7, SW CRE −2.8). P5 froze the knobs on T42; the
    slab and the aquaplanet benchmarks run at T21. **Question:** should a correction (question
    20) be accepted on T42, on T21, or on both?
    **Owner (2026-12-06, ruling 4):** at T42; T21 is reported beside it and must not end further
    from CERES than now (+5.2 above); the T21 − T42 difference is a recorded limitation.

22. **Longwave reference** — answered 2026-12-07 (option (a) with a longwave ozone term); the
    result is question 24.

23. **P9 V1: two published definitions could not be fetched** (2026-12-07; entry "P9 stage
    V1"). Number 22 is the longwave refit above. CLAUDE.md requires the paper before a
    published scheme is implemented, so both items are not done:
    - **P/PET.** Priestley & Taylor (1972, MWR 100, 81–92) is refused by the AMS site to
      automated fetching (HTTP 403), and a direct download was not allowed in this session.
      FAO-56 chapter 3 was read (γ constants, e°(T)); its Δ and γ equations are images.
    - **Monsoon annotation.** Wang & Ding (2008, DAO 44, 165–183) is behind Elsevier, and the
      author's open copy does not resolve. Secondary sources disagree: the 2008 paper is
      quoted with an annual range > 300 mm and > 50 % of the annual mean; Wang et al. (2011)
      and IPCC AR6 use an annual range > 2.5 mm/day; the regional domains of Wang et al.
      (2012) use > 2 mm/day and > 55 % in local summer.
    **Question:** can you provide the two papers (or allow the download)? And which monsoon
    definition do you want: AR6's (2.5 mm/day, the current standard, recommended) or the
    2008 one?
    **Owner (2026-12-07, ruling 5):** the monsoon annotation uses the 2.5 mm/day definition
    (Wang et al. 2011, IPCC AR6) from a source read in full. P/PET and anything that needs
    Priestley & Taylor (1972) or Wang & Ding (2008) stays undone until the owner supplies the
    papers. Not yet implemented (not part of the 2026-12-07 steps).

24. **Longwave base terms and the energy balance after the ozone term** (2026-12-08; entry
    2026-12-07/08, steps 2 and 4).
    - **Evidence:**
      - The ozone term fits RRTMG on Earth columns: ΔOLR −6.79 against −6.88, every band
        within 1 W m⁻².
      - The base terms cannot be refitted to the 1-bar mean ±1 W m⁻² without worsening the
        0.3 / 0.5 bar residuals: at s 0.25 the mean is −1.05, and the OLR rms rises 2.95 → 3.44
        and 2.57 → 3.36. The slope (1.66–1.68 against 1.92) and the 2×CO₂ change (4.9–5.0
        against 4.12) do not improve under any weighting.
      - Predicted T42 net TOA against CERES:
        - surface and aerosol terms (a–d) only: +2.3 (+1.2 to +3.4);
        - with the ozone term on the P3 base: +8;
        - with the s 0.25 refit + ozone: +5.5.
      - The model's free troposphere is 21 % too moist (PW), and its extratropical tropopause
        is 6–20 K too cold.
    - **Options:**
      - (i) Adopt the ozone term together with the s 0.25 base refit, accepting the 0.3 /
        0.5 bar loss. The scheme then sits −1.3 W m⁻² below RRTMG with ozone on Earth columns.
      - (ii) Adopt nothing in the longwave until a form change (for example a separate
        pressure dependence of the window band, or the CO₂ band of question 11) is ruled. The
        scheme keeps its +2.3 W m⁻² compensating bias against the Earth column.
      - (iii) Adopt the step 3 items with sources (a, c, d; b raises the net TOA and is
        proposed as the §9.4.6 map, off) and close the rest with one cloud knob (`water_max`
        about 1.4e-4 without the longwave, 2.5–3e-4 with it), which worsens the tropical CRE.
      - (iv) Treat the humidity (convection / boundary layer) as the next item before any
        energy-balance knob.
    - **Recommendation:** (iv) and (i). The humidity error carries +2.7 to +5.5 W m⁻² of the
      clear-sky term, and a cloud knob would only compensate it. Do (iii)'s sourced surface
      and aerosol items with it.
    - **Also needed:** allow `numcodecs` (or another route) if ERA5 should replace R2 as the
      second data set.
    - **Owner ruling (2026-12-08):** (iv) first with the ozone term measured in a run; (i) not
      adopted this round; (iii) a as an option and d as a design. Outcome in entry 2026-12-08;
      follow-up is question 25.


25. **Stratospheric response of the longwave ozone term, and the next humidity step**
    (2026-12-08; entry 2026-12-08).
    - **Evidence:**
      - The ozone term (0.0438, placed like the SW ozone at 6430 Pa) raises the T21 net TOA by
        +3.78 (offline +5 to +6.8). It warms 100–70 hPa (right way) and 50–30 hPa (wrong way:
        global +2.4 → +6.8 K, tropics −0.7 → +5.4 against R1). It also moistens the column
        (PW +0.84).
      - The IFS mixed-phase saturation (`saturation = "ifs_mixed"`, published) removes 57 % of
        the PW excess and the upper-tropospheric q excess. It lowers the net TOA by 6.15 and
        also warms 50 hPa by 4.4 K. The lower-tropospheric excess (+20–26 % at 850 hPa) stays;
        the budget points to too little convective drying.
    - **Options:**
      - (a) Keep the ozone term off and take `ifs_mixed` with snow on ice to a T42 record run
        (no ozone). Then decide the longwave with that state.
      - (b) Refit the ozone term's vertical placement (`ozone_p` / `ozone_width` of the LW part
        separately, RRTMG heating-rate profiles as the target) before any run with it.
      - (c) Run step 6 as written despite the stop, for information.
    - **Recommendation:** (a) then (b). The humidity change has a source and moves the state
      towards ERA5 everywhere above 850 hPa. The ozone term needs a heating-rate check before
      it is combined. Both items warm 50 hPa, so the T42 record run has to report the
      stratosphere first.

Closed: 1 License — MIT. 3 f32 HS asymmetry — accepted as recorded (2026-11-18). 5 Courant
trigger — replaced (2026-11-18). 6 APE westerlies — known limitation (2026-11-23). 7 P2 bistability — both branches hold at 1361 W m⁻² from a proper cold start (2026-11-24); sweep (record) once the knobs are frozen. 8 P2 G, sea ice
— restated, met (2026-11-18). 9 P3 ranges — vs RRTMG, met (2026-11-18). 10 P3 drift — closed
(2026-11-23). 11 CO₂ term — forcing error accepted, band off (2026-11-22). 12 Equilibrium test —
10-year version, ±0.3 W m⁻² (2026-11-21). 14 Decisions of 2026-11-23 — record, history file. 15 T21 shape row — option (a) with a
control gate (2026-12-04); both gates pass (2026-12-05). 16 P7 numerical safety — adopted as the first item of P7 (2026-12-05). 18 P5 NH snow row — recorded limitation, record complete (2026-12-05). 17 P2 slab50 equilibrium — closed as recorded, rows pass (2026-12-06).
