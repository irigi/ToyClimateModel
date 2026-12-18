# Progress log

## READ THIS FIRST — P6 closed on 2026-12-15; current work P7 (plan revised 2026-11-12)

**Start at P7** (question 39 and the scouting list, `docs/scouting/p7_scouting_2026-12-13.md`). The standing owner
rules are in [docs/owner-rules.md](owner-rules.md).

**Owner decision of 2026-12-15 on questions 39 and 40** (entry of that name): **P6b is closed** with four rows recorded as not
met (gyre size, east–west contrast, equatorial Pacific contrast, southern sea ice; the last from too much absorbed sunlight south
of 30° S, an atmosphere limitation; no cloud tuning, the low-cloud rule stays). Question 39: offline sizing of the two red-star
suspects first; a planet-following term only on the terms of ruling 4. The decision paragraphs of P5–P6b are archived at the top
of [P6.md](progress/P6.md). **Done the same day:** both suspects sized, neither explains the albedo or the heating aloft (no code);
the third humidity abort is the dilute envelope at a 328 K summer pole (question 42); the next scouting items need the owner.

**Owner decision of 2026-12-15 on questions 39 and 42** (entry of that name): 39 closed as sized (the gap is cloud); Linsenmeier
obliquity 90° recorded NOT MET, E00o60 is the obliquity benchmark; keys B6, B8a, B8d, B9 added (off by default, bitwise neutral).
Cloud and hot-shortwave sizing done offline; the scouting cases rerun with the keys. New questions 43–45.

**Owner decision of 2026-12-16 on questions 43–45** (entry of that name): question 44's cause found and stated (the averaging of
the near-IR cloud bands), the repair stopped on unfetchable papers (question 46); question 45 diagnosed from saved output.
The star-following shortwave (question 43) is built behind `[radiation] sw_form = "star_bands"`, off by default.

**Owner decision of 2026-12-16 on questions 43, 46 and 47** (entry of that name): separate near-IR cloud bands built behind
`[radiation] cloud_nir_bands = "separate"` (off, bitwise); the star_bands fit round failed its rule, table kept; tree form
`gdd_a11` column stage built (off); P10 G1a built except row 11. Earth with both keys fails three P5 energy rows (question 51,
proposal in `docs/plans/q46-keys-default-proposal.md`). New questions 48–52.

**Owner decision of 2026-12-16 on questions 48–52** (entry of that name): 48–50 closed. `[star] spectrum` built (tabulated
star spectrum, any star; absent = blackbody, bitwise); the Sun as TSIS-1 HSRS fails the pass rule on the surface row by 0.03
(4.55 > 4.52), so the part A calibration and gate (steps 4–6) are stopped (question 53). Cost measured idle and the shortwave
made about 30 % cheaper with both keys, bitwise (question 55). G1a cover rules: one fix round, row 9 broke, not merged
(question 54); isostasy and sea level built (row 2 met). The owner's TropoPlate export imported; P10 §7 records TropoPlate and the test world to equilibrium at T21 with a 50 m slab (40 and 50 years) and one TropoPlate year at T42.

**Owner decision of 2026-12-16 on questions 53–55** (entry of that name): 53 and 54 recorded NOT MET, 55 accepted (cost row NOT
MET with the keys). Earth retuning with both keys: rule fixed and accepted; the baseline fails the rain row (3.64 > 3.4) and no
cloud set is eligible, stopped at checkpoint 2. Question 56 (2026-12-17): one refit of the star_bands table against RRTMG,
**failed its rule** (held-out Sun reflected rms 3.15 > 2.5 at 14 terms); present table kept, stopped for the owner.
Second ruling (2026-12-17): one corrected fit, **passes with 12 terms**; screen 8 eligible; T42 baseline and four candidates running.
Owner rulings of 2026-12-17 (step 5 order): the MACv2 aerosol stays off; **both shortwave keys stay on, one model for Earth and
exoplanets, no fallback** (a rain row that cannot be met is recorded NOT MET for the owner); the winner's T42 gate run may start
without waiting (not an adoption). **Known limitation:** the Yang et al. (2013) case's planetary albedo (about 0.40 against
0.48) is not tuned. **PR #65** (clouds that carry their own water, key off) stays an unmerged draft until after the final Earth run.

**The plan is `SPEC.md`.** Part I (M0–M6) is accepted; Part II (§9) is milestones **P0–P11**.
P0–P6 are closed or accepted; PRs are merged by the owner. P0–P9 and PV are
authorised; P10 runs in parallel; P11 needs a go-ahead. The "M7–M11 first steps" are a **prototype** (SPEC.md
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
| P6 Ocean (Ekman, reduced-gravity layer), coupled Earth | **closed 2026-12-15** (owner, question 40): P6a closed 2026-12-12 (Codron peak row not met, +1.84 / −1.72 PW against ±30 % of +3.1 / −3.0); P6b criterion 1 met (Stommel 6.2 % at T42), criterion 2 at the T42 equilibrium (years 40–50) 11 of 15 rows met, 4 recorded as not met (gyre size, east–west contrast, equatorial Pacific, southern sea ice). Summary below; archive [P6.md](progress/P6.md) |
| P7 Exoplanet gates | first scouting item: two of three humidity aborts traced to the longwave at low CO₂ and fixed (2026-12-14); the third (Linsenmeier, obliquity 90°) is the dilute envelope at a 328 K summer pole, question 42 (2026-12-15); question 39 sized offline: neither red-star suspect explains the albedo or the heating aloft (2026-12-15); separate near-IR cloud bands behind a key (off), Hab 1 and Yang rerun with both keys, Earth with the keys fails 3 P5 energy rows (2026-12-16, questions 48–51); `[star] spectrum` built (off), the Sun with TSIS-1 HSRS fails the surface row by 0.03, part A stopped (2026-12-16, question 53); shortwave cost cut about 30 % with both keys, bitwise (question 55) |
| PV Vegetation–climate feedback (new 2026-12-07, between P7 and P8) | 2026-12-13 (branch `pv-vegetation`): item 1 (single-column tests) passes, item 2 (`mode = "off"` bitwise) regress PASS; no 3-D coupling yet. **To do in item 3:** the climate accumulator into the restart file; the seasonal tree form decided (question 37, ruling 7); the Earth land-mean bucket of 150 kg m⁻² checked on the Earth map; vegetation roughness must be combined with `land_z0` before terrain roughness is ever non-zero (owner, 2026-12-15, ruling 6); season-aware tree form `gdd_a11` column stage built behind `tree_form` (default `brovkin1997`, 2026-12-16) |
| P8 Local statistics, downscaling, biomes, exports | not started |
| P9 Viewer | **V0 done 2026-12-07** (branch `p9-v0-explorer`, stacked on `explorer`): Explorer and Expert modes, timeline, 7 maps, climate chart, playback of saved runs. **V1 mostly done 2026-12-07** (branch `p9-v1-weather`, stacked on V0): weather stream (bitwise neutral), winds with isobars, ocean drift, heat transport, meteogram; P/PET and the monsoon annotation wait for papers (question 23). Screenshots `docs/figures/P9/` for the owner |
| P10 World generator | spec accepted 2026-12-07 (SPEC.md P10); **stages revised 2026-12-13** (plate history in place of the snapshot G1, import first; `docs/plans/p10-tectonic-history.md`, accepted by the owner's merge of PR #29 on 2026-12-15, which went into `p6b-q35`; brought to main by the review-fixes PR); G1–G3 run in parallel with the physics; **G3a (import) built 2026-12-16** (branch `p10-g3a-import`): rows 7 and 6 (ETOPO part) met bitwise; G1a not started; **G1a built 2026-12-16** (branch `p10-g1a`): rows 8, 9, 12 met, row 11 not met (question 52); one fix round 2026-12-16 broke row 9, not merged (question 54); **isostasy and sea level built 2026-12-16** (row 2 met); TropoPlate export imported, P10 §7 records TropoPlate and the test world equilibrated at T21 (slab 50 m), one TropoPlate year at T42 |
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

### P6 Ocean: P6a Ekman transport, P6b reduced-gravity layer and coupled Earth (closed by the owner on 2026-12-15)
- **P6a** (Codron 2012 aquaplanet, T21, at equilibrium): peak latitude ±16.6° (paper 18° / 19°), equatorial SST minimum 1.71 K,
  ocean heat conservation 7.7e-15 W m⁻²: met. **OHT peak +1.84 / −1.72 PW against +3.1 / −3.0 (−41 / −43 %, limit ±30 %): not met**;
  the scheme equals the paper's equations to 7e-15, the shortfall is the aquaplanet atmosphere's (mass transport ×0.70, contrast ×0.86).
- **P6b criterion 1:** Stommel gyre at T42 6.2 % (≤ 10 %), volume 1.5e-16, no flow through coasts: met (T21 11.5 %, record).
- **P6b criterion 2:** Earth T42 L26, path B, years 40–50, equilibrated at year 50 (TOA − residual −0.29977 W m⁻², trend
  +0.015 K/yr); `docs/scorecards/P6b_earth_coupled_q38_t42_y40_50_2026-12-15.json`; 11 of 15 met:

  | Row | T42, years 40–50 | Result |
  |---|---|---|
  | gyre sense (interior rule), western boundary currents, Drake 13.7 Sv, tos RMSE 3.24 K, Köppen 70.2 %, G 1.34, closures 0.016 W m⁻² / 1.5e-8 mm/day, T_s 290.3 K, equilibrium | as listed | 11 met |
  | gyre size 15–70 Sv / east ≥ 2 K colder in 4 of 5 basins / cold tongue ≥ 2 K | NA 12.5, NP 16.6 Sv / 3 of 5 / −0.24 K (obs. −4.3) | not met |
  | sea ice within ×1.6 of observed | N 9.3 of 13.0, **S 0.19 of 15.8** Mkm² | not met |
- **Limitations:** the layer's interior is friction-limited (10–45 % of Sverdrup at the 1.5-cell Stommel width; the Munk line ended,
  question 38); no eastern-boundary or equatorial cold water to speak of; Southern Ocean ice-free from too much absorbed sunlight south of
  30° S (missing cloud reflection; 24 W m⁻² at the top south of 55° S even over observed sea surface and ice), an atmosphere limitation,
  no cloud tuning; the layer's explicit sub-stepped time step (accepted, `docs/design-decisions.md`).
- Archive: [docs/progress/P6.md](progress/P6.md) (all P6a and P6b entries, the energy-balance rounds of questions 19–31 included)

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

## 2026-12-13 — Owner decision on question 34, step 7: PV item 1, the single-column tests (branch `pv-vegetation`)

Worktree of its own (rule 8); files touched: `crates/toyclim-core/src/surface/vegetation/` (new),
`surface/mod.rs`, `surface/land.rs`, `scm.rs`, `scm/vegetation.rs` and `scm/vegetation_tests.rs` (new),
`config/vegetation.rs` (new), `config/mod.rs`, `config/v2.rs`, `primitive/setup.rs`, `docs/papers/vecode.md`,
`docs/pv-vegetation-design.md`, this entry. **No 3-D run of PV**: the 3-D model refuses
`mode = "prognostic"` at set-up until item 3. No default changed, nothing tuned.

**Papers** ([docs/papers/vecode.md](papers/vecode.md), every constant with its page). Read: Brovkin,
Ganopolski & Svirezhev (1997) (scan, all pages); Brovkin et al. (2002, GBC); Goosse et al. (2010, LOVECLIM);
Bathiany, Claussen & Fraedrich (2012); Brovkin et al. (1998, JGR); Claussen et al. (1999, GRL); Brovkin et al.
(2003, Clim. Change); BATS 1e (Dickinson et al. 1993); Petoukhov et al. (2000) §4. Findings that change the
plan of SPEC.md §9.4.10 (the paper wins):
- Brovkin et al. (1997) fit trees to the **mean annual temperature** and precipitation (eq. 2, all constants
  given); GDD₀ and a desert fraction appear only in the later VECODE (2002), whose tree constants c, a, a_for,
  b are not published in any source that could be opened. Used: trees from eq. (2) of 1997; the vegetated
  fraction v* in GDD₀ and P from Bathiany et al. (2012) eq. (1) (constants given); f* = min(f_B, v*).
- VECODE integrates f and v (grass = v − f), with τ_v = τ_g for v ≥ 0.1 and τ_t below; τ comes from NPP, no
  fixed value is published. τ_t = 100 yr, τ_g = 10 yr from the ranges in Claussen et al. (1999): knobs.
- Surface knobs: albedo trees 0.05 / 0.23, grass 0.10 / 0.30, roughness 1.0 / 0.02 m (BATS Table 2), bare
  roughness 0.004 m (Brovkin et al. 1998), canopy snow masking d/(10 z₀ + d) (BATS), buckets 250 / 150 / 100
  kg m⁻² (LOVECLIM Table 3).

**Design** ([docs/pv-vegetation-design.md](pv-vegetation-design.md)): state (f, v) per land point; GDD₀ from
12 equal parts of the orbit, normalised to 365.25 days, and P in mm per 365.25 days (calendar-free, rule 5);
exact exponential steps; synchronous (daily) and asynchronous (N orbits, accelerated step, tolerance)
couplings; β per type over its own root depth of a bottom-filled bucket (the bare part sees the top 100
kg m⁻²); the fractions change only between steps, water above a shrunken capacity leaves as runoff.
Keys: `[vegetation] mode` ("off" default | "prognostic"), `init` ("diagnosed" default | "forest" | "desert" |
"map:<file>", the last 3-D only), `coupling` ("asynchronous" default | "synchronous"), and `years` (2),
`relaxation` (1), `tolerance` (0.01), `max_iterations` (20).

**Tests** (rules in the files' doc comments, written before the first run; `cargo test -p toyclim-core`,
optimized test profile):

| Test | Rule | Measured |
|---|---|---|
| closure, moist land column, fractions changed before every step (672 states), every scheme + chain, 96 rounds | \|ΔE\| < 1e-6 W m⁻², \|ΔW\| < 1e-9 kg m⁻² s⁻¹ every step | max 9.1e-11 W m⁻², 1.1e-17 kg m⁻² s⁻¹; 14.2 kg m⁻² ran off from shrinking buckets |
| same, snowmelt column (canopy masking) | same | max 4.0e-10 W m⁻², 1.8e-17 kg m⁻² s⁻¹ |
| full forest bucket turns bare between steps | closure; W ≤ 100 after; runoff ≥ W₀ − 101 | W 249.96 → 100.00, runoff 149.96 kg m⁻², residuals −3.7e-11 W m⁻², 0 |
| pure states | knobs reproduced bitwise | all `==` (albedo, z₀, W_max, β; bare + snow = the model without PV) |
| continuity, 41 × 41 grid in (f, v), h = 1e-7 | \|Δ\|/h ≤ 1 (albedo, s_eff), 6 (z₀), 150 (W_max), 5 (β) | max 0.60, 0.28, 0.69; 3.91; 100; 1.31 |
| equilibrium forms against the papers' figures | Brovkin 1997 half point; Bathiany Fig. 2 ranges; v* continuous at P₁, P₂ | P_half(25 °C) 1086 mm, f = f_max f₁/2; v*(60, 200, 500 mm) = 0, 0.507, 0.933 |
| relaxation, daily exact steps | e-folding = τ_t, τ_g, τ_t (v < 0.1) to 1e-3 | 100.0000, 10.0000, 100.0000 yr; 3600 d with 30-day vs daily steps: 2.5e-14 |
| synchronous coupling on the column (test τ 20 d / 5 d) | analytic to 1e-12, a step at each of 10 day boundaries | 1.1e-16, 10 steps |
| asynchronous iteration, fixed climate | w = 1: 2 iterations, exact; w = 0.5: predicted count, remainder ≤ tol (1−w)/w | 2 iterations, exact; 9 = 9, 7.8e-4 ≤ 1e-3 |
| asynchronous with a P(v) feedback (beyond item 1) | converges, gap < 0.01 | 5 iterations from desert and from forest, gaps 2.8e-3, 1.6e-3 |
| asynchronous on the moist land column, `diagnosed`, 1 orbit per iteration | converges within 20 | 7 iterations, last change 3.7e-3; f 0.004, v 0.47 (T̄ 324 K, GDD₀ 18 697, P 698 mm); 8 model years in 1.6 s |
| `mode = "off"` on the column (2 variants) | records bitwise equal over 48 steps | equal |
| 3-D with `prognostic` | refused at set-up naming PV item 3 | refused |

One rule was corrected after its first run: the step-size check compared 3630 with 3650 days (30-day steps
cannot make 10 years); now 3600 days on both sides, tolerance unchanged.

**Item 2:** `scripts/regress --against main --threads 1 --jobs 1` (reference 4e1502418dbd, the four
standing sed patches applied to the reference copies as usual): **PASS**, all six cases identical
(held_suarez_t21 120 files, moist_held_suarez_t21 309, moist_held_suarez_sbm_t21 309, gray_aquaplanet_t21 329,
testworld_t21 348, tidally_locked_gray_t21 312). Only one thread count was run (the thread budget of this
session), so the t1-vs-t8 check of the script was not made.

**Only expected, not measured:** the effect of vegetation on any 3-D climate; the Earth land-mean bucket
(150 kg m⁻²) of item 3; how the monthly GDD₀ compares with daily sums on Earth.

**Questions for the owner: question 36 (a)–(e), answered 2026-12-13 (rulings 6–10; entry below):** (a) trees on mean annual temperature (1997) and v* on GDD₀
(Bathiany 2012) in place of SPEC.md's all-GDD form, until the GDD tree constants are found; (b) fixed τ
100 / 10 yr in place of VECODE's NPP-based τ; (c) bare-soil β: bottom-filled bucket, bare part limited to the
top 100 kg m⁻² (LOVECLIM's desert bucket, not thin); (d) v* > 0 on frozen land (GDD₀ = 0 needs only
P > 26 mm/yr): exclude glacier cells? (e) the four keys beyond SPEC.md's three.

Next: PV item 3 (3-D coupling, the Earth equilibrium map) needs the owner's go-ahead for its runs.

## 2026-12-13 — Owner decision on questions 35/36: vegetation rulings 6–10, review (branch `pv-vegetation`)

The five vegetation questions of the entry above are question 36 (a)–(e); rulings 6–10 (2026-12-13).
Files touched: `surface/vegetation/{mod,climate,tests}.rs`, `scm.rs`, `scm/vegetation.rs`,
`scm/vegetation_tests.rs`, `docs/design-decisions.md`, `docs/papers/vecode.md`, `docs/pv-vegetation-design.md`,
this entry. `surface/mod.rs` not touched (700 lines, ruling 11). No 3-D run, nothing tuned, SPEC.md not edited.

- **Rulings 6 and 8** recorded in `docs/design-decisions.md` ("Vegetation (PV)"): trees on T̄ as a temporary
  departure, replaced by a seasonal form before PV runs on any planet other than Earth; the bare-soil water
  rule a labelled assumption and knob, not tuned. Rulings 7, 9, 10 recorded there too.
- **Ruling 7** (τ in physical time): τ was already in seconds (`YEAR` = 365.25 × 86 400 s); the doc says so.
- **Ruling 9** (no vegetation under permanent snow or ice, from the model state): the climatology carries the
  snow-free fraction of the time (steps that end with no land snow); f* = v* = 0 when it is 0. A glacier cell
  (snow at the cap) is a case of this. **Why the forms do not give zero by themselves:** f_B of 1997 needs only
  T̄ > −15 °C, and v* (Bathiany 2012) has no temperature cut-off at all: GDD₀ only moves its precipitation
  thresholds (GDD₀ = 0 gives P₁ = 26 mm/yr). CLIMBER-2 keeps glaciers as a surface type of its own, so VECODE
  never had to.

| Test (rule written before its first run) | Rule | Measured |
|---|---|---|
| `permanent_snow_gives_no_vegetation` (module) | T̄ −5 °C, GDD₀ 200, P 300 mm: no snow-free time gives (0, 0) exactly, snow-free 0.1 gives f*, v* > 0; accumulator 0 and 0.5 | (0, 0); (0.646, 1.0); 0 and 0.5 |
| `frozen_column_keeps_zero_vegetation` (column) | 80°N, 250 K, 500 kg m⁻² snow, diagnosed, synchronous, 2 orbits: snow at every step end, snow-free 0, f = v = 0 every step | 35 065 steps, min snow 500.0 kg m⁻², max f, v 0, snow-free 0 and 0 |
| `time_scale_in_seconds_for_any_orbit` (column) | star mass 1 and 4 M☉ (years differ > 1 %): fractions bitwise equal at 10 day boundaries, analytic in seconds to 1e-12 | years 365.256 and 182.628 d; bitwise equal; 1.1e-16 |

  The frozen column is also too dry for vegetation without the rule (T̄ 193 / 177 K, P 1.1 / 0.0 mm/yr: the
  forms give (0, 0) there as well); the module test is the one that shows the rule bite.
- **Step (c), the GDD tree constants: not found** (second search; details in `docs/papers/vecode.md`). Read:
  Brovkin et al. (2002, GBC) again, Brovkin et al. (1999, Global Ecol. Biogeogr. 8, 509; words only), Clim.
  Past 18, 1897 (2022) §2.1 (points to Brovkin 2002). Not open: Cramer et al. (2001) (HAL bot check, no file on
  PIK PuRe), Brovkin et al. (2006, Clim. Dyn.) (HTML instead of the PDF). The form is not switched.
  **Proposed seasonal form:** keep the published structure of Brovkin et al. (2002) eq. (A11) in G₀ =
  GDD₀ with its published f_max = 0.95 and G_min = 800 K d, and obtain the four unpublished constants (c, a,
  a_for, b) by a least-squares fit to the 1997 T̄-form over Earth's present land climatology (an Earth-only
  fit, logged in `docs/tuning.md`). Trees then vanish wherever the growing season is below 800 K d whatever
  the annual mean, and a cold-mean planet with a warm summer can grow them.
- **Step (d):** `scripts/regress --against main --threads "1 8" --jobs 1` (reference 4e1502418dbd, the four
  standing sed patches): **PASS**, all 18 comparisons identical (old vs new at 1 and at 8 threads, new 1 vs 8):
  held_suarez_t21 120 files, moist_held_suarez_t21 309, moist_held_suarez_sbm_t21 309, gray_aquaplanet_t21 329,
  testworld_t21 348, tidally_locked_gray_t21 312. Run on commit 3e3c713 + the docs commit; the review fix below
  touches only the climate accumulator, which `mode = "off"` never builds.
- **Step (e), review of the branch diff against main.** One fix: a climatology restarted inside an orbit
  (`iterate_vegetation` at a time that is not on an orbit boundary) pooled the rest of that orbit with the
  next, weighting the seasons unevenly. Now the rest of the orbit is skipped and T̄, GDD₀ weight the parts
  equally (as `from_parts`). New test `climatology_from_inside_an_orbit` (sinusoidal tas, restart at day
  100 of 360): relative difference to a full orbit 0 (its first run, with the rest of the orbit kept, missed
  by 1.3e-3; the rule's description was corrected, its criterion unchanged). The column numbers are
  unchanged to the printed digits (asynchronous column: 7 iterations, f 0.0043, v 0.4717, T̄ 324.34 K).
  Noted, not changed: with vegetation on, a pure bare state takes `z0_bare` = 0.004 m, not the cell's
  `land_z0` (the albedo takes the cell's bare-land albedo); the accumulator is not in the restart file
  (needed for item 3).
- Checks: `cargo fmt --check` OK; `cargo clippy --all-targets -- -D warnings` OK; `cargo test -p toyclim-core`
  194 + 4 + 12 + 5 passed (4 test threads).
- PR #28 was then merged; origin/main merged into `pv-vegetation` (docs/progress.md resolved, both sides kept).
- **After the merge (question 37, step 1):** one conflict, `docs/progress.md` (main's entries for questions 33 and 34 and the
  PV entries both kept, main's first; the vegetation questions numbered 36 (a)–(e), answered, also in the list of open questions).
  `scripts/regress --against origin/main --threads "1 4" --jobs 1` (reference f081cc77858f, the four standing sed patches): **PASS**,
  18 of 18 identical (120 / 309 / 309 / 329 / 348 / 312 files). Vegetation and column tests 16 of 16; `cargo test -p toyclim-core`
  194 lib + 2 + 6 + 12 + 6 passed; fmt and clippy clean. Ruling 7 of question 37: the seasonal tree form is not switched; the
  proposal is in the pull request, to be decided at PV item 3.

## 2026-12-13 — P10: proposal for a plate history in the world generator (branch `p10-tectonic-history`); planning only

A second session, in its own worktree (owner rule 8). Files touched: `docs/plans/p10-tectonic-history.md` (new), `SPEC.md` (P10
only), `docs/plans/explorer-worlds-vegetation.md` (one note in section 3), this file (this entry, the P10 status row, question 41, first numbered 36, then 38).
No code, no run, no figure, no tuning change.

- **Asked by the user in the session:** a proposal for simulating the plate history, and the roadmap updated for it.
- **Proposal** ([docs/plans/p10-tectonic-history.md](plans/p10-tectonic-history.md)): G1 becomes a history of about 1 Gyr of rigid
  plates that carry their own crust (exact rigid motion); the heightmap import is built first (G3a); G2 becomes the remap of any
  saved moment; G4 becomes an optional force balance. Out of scope: mantle convection, a carbon cycle, ice-sheet sea level.
- **SPEC.md P10** is edited on this branch (stages, order of work, rows 7–13). Owner rule 4: a change of SPEC.md needs the owner; it
  takes effect when the owner merges the branch. Until then the accepted text of 2026-12-07 stands. The labels G1–G3 keep their
  meaning.
- **TropoPlate** (closed alpha, installed on this machine) was looked at as a comparison: only its README, licence, notices, session
  log, example-world JSON and its itch.io pages. Not decompiled (its licence forbids it). Its method is not published.
- **Measured:** nothing. **Expected only:** a 1 Gyr history in about a minute on the laptop (operation count). **Not done:** no paper
  fetched (list in section 8 of the proposal); `docs/tuning.md` and the entries of 2026-12-07 to 2026-12-12 on the longwave and the
  energy balance were not read in full by this session (their rulings were read in "READ THIS FIRST" and in the open questions).
- **Merge note:** this entry and question 41 sit where the P6b session writes its own; the conflict is trivial.
- **Answers of 2026-12-13 (question 41; numbered 36 in this branch's first commits, 38 at the merge of `p6b-q35`, and 41 on 2026-12-15 because PR #31 also uses 38 and PRs #32 and #33 use 39 and 40):** the revision with the import first; rows 7–13 as written; 1 Gyr by default; a TropoPlate
  export may be used for the import record, kept local.
- **Next step:** the merge of this branch; then G3a (import), tests first.

## 2026-12-14 — P7, first scouting item: the humidity aborts (branch `p7-humidity-abort`; owner decision on question 38, ruling 7)

**Result: a coding defect of the longwave at low CO₂, fixed with a column test.** No default, no Earth result and no knob changes.

### Reproduced
- Yang et al. (2013) case, main f081cc7, 3 threads, more output fields: aborts at step 18920, day 262.8, the step of the scouting run
  ("specific humidity above 0.1 kg/kg for 101 consecutive steps"). Global T_s 295.9 K, warmest 329.8 K, vapour 158 kg m⁻².

### Cause
- The CO₂ terms of the semi-gray longwave use L + κL², L = ln(CO₂/360 ppm), κ = 0.224, fitted to RRTMG from 100 to 10 000 ppm. The parabola has its
  minimum at 39 ppm. **Below that, less CO₂ gives more opacity.** With no CO₂ (the code's floor is 1e-9 ppm) the term is +132 instead of negative.
- Clear-sky OLR of the model minus RRTMG (climlab 0.9.2, no ozone; moist adiabat, 1 bar, RH 0.6), W m⁻²:

| T_s | 0 ppm, before | 0 ppm, after | 1 ppm, before → after | 10 ppm, before → after | 100 ppm (unchanged) |
|---|---|---|---|---|---|
| 250 K | −72.0 | +8.5 | −21.4 → −1.9 | −8.8 → +0.6 | −1.8 |
| 290 K | −150.8 | +3.2 | −42.2 → −14.1 | −16.8 → −8.3 | −3.9 |
| 310 K | −140.2 | +11.1 | −37.0 → −12.3 | −18.3 → −11.3 | −7.5 |

- Both M-star cases that abort (Yang 2013, Haqq-Misra 2018 at 3000 K) have N₂ and no CO₂, which is inside the supported envelope (SPEC.md P-5, CO₂ up to
  1 %). They gained about 95–140 W m⁻² (absorbed solar minus OLR in the snapshots) and warmed until the surface air passed 0.1 kg/kg. The guard itself was right.
- Earth cases (348–800 ppm) and the THAI cases (400 ppm) never reach that branch.

### Fix
- Below 100 ppm, the lowest CO₂ of the fit, the term continues along its tangent (`semigray.rs`, `co2_log`). No new knob; nothing fitted. From 100 ppm upwards it is the
  same expression, bit for bit.
- Sized offline against three other forms (value held at the parabola's minimum; with a floor; plain logarithm with a floor): the tangent has the smallest OLR error at 0 ppm.
- Test `low_co2_is_transparent`: OLR never rises with CO₂ from 0 to 10 000 ppm at four temperatures; within 20 W m⁻² of RRTMG from 0 to 100 ppm; bitwise from 100 ppm.
- Left over: the surface longwave is up to 27 W m⁻² off below 100 ppm (270 K column, 0.1 ppm).

### The two cases with the fix (records, not acceptance; stopped for the checks at day 400, then continued)
| | abort before | day 400: global T_s / warmest [K] | ASR / OLR [W m⁻²] | planetary albedo | paper |
|---|---|---|---|---|---|
| Yang 2013, 3400 K, 1600 W m⁻² | day 262.8 | 288.6 / 313.4 | 295.6 / 283.2, still warming slowly | 0.26 (0.16 at the abort) | 0.53; 246 K |
| Haqq-Misra 2018, 3000 K | day 303.8 | 283.3 / 313.7 | 263.5 / 270.7 | 0.19 (0.08) | temperate |

- Largest humidity in the Yang case at day 400: 0.036 kg/kg.
- **Both ran the full 1800 days without an abort** (ended 2026-12-15). Day 1800: Yang 295.1 K global, ASR − OLR +8.8 W m⁻², still warming
  (planetary albedo about 0.25); Haqq-Misra 282.5 K, −4.5 W m⁻². Records only, not acceptance runs.
- **What remains is not this defect.** The upper troposphere is still very warm and stable (257 K at 100 hPa, 276 K at 270 hPa on the day side at day 300), deep convection
  runs in about 1 % of columns or fewer, and the thick reflecting cloud of the paper is absent. Question 39.
- The Haqq-Misra run shows a log-grid Courant number up to 2.3 (not the spectral one that the abort watches).

### The third abort is a different matter
- Linsenmeier et al. (2015), obliquity 90°, day 1581.9: CO₂ 380 ppm, so this fix does not touch it. Not rerun. Its poles reach 323 K at the equinox and pass
  330 K in polar summer, where saturated surface air holds 0.1 kg/kg. *Interpretation:* the run leaves the supported envelope. Not diagnosed further.

### Checks
- `scripts/check` (8 threads): OK.
- `scripts/regress --against origin/main --threads "1 4" --jobs 2`: **PASS**, all six cases bit for bit identical. None of them uses the semi-gray longwave below 100 ppm;
  the bitwise rule of the new test covers the Earth amounts.

### Not fetched, not read, not done
- No paper was fetched; the numbers of Yang (2013) and Haqq-Misra (2018) are those transcribed in the scouting.
- No tuning; no aquaplanet or exoplanet result was used to choose the form.

## 2026-12-15 — Review of PRs #29–#33 (one combined diff) and its fixes (branch `review-fixes-29-33-pr`)

Asked by the owner in the session: a code review of PRs #29–#33 as one diff, the merge conflict of #31 removed, the findings
fixed in a new PR; then #32 merged with main after #31 and #33 were merged. Files touched: `scm.rs`, `surface/vegetation/climate.rs`, the two vegetation test files, `tools/southern_budget.py`, `tools/cloud_sizing.py`, this file, and the
files of PR #29 (`SPEC.md` P10, `docs/plans/p10-tectonic-history.md`, `docs/plans/explorer-worlds-vegetation.md`). No default
changed, nothing tuned, no run beyond the tests.

- **#31 conflict:** origin/main (with #30) merged into `p6b-q37` (commit 201de58): only `docs/progress.md` and
  `docs/design-decisions.md`, both sides kept; open questions 38, 37, 36 (PV), 35 (answered; main's open 35 superseded).
- **#29 was merged into `p6b-q35`, not main**, and `p6b-q35` is in neither main nor #31 (#31 carries the Munk revert, so
  `p6b-q35` itself must not be merged: it holds the Munk code). This branch carries exactly the diff of #29 (35a0baa..7838bb5)
  onto main. **Its question is renumbered 38 → 41**: #31 uses 38 (Munk), #32 39 and #33 40. The P10 status row now says the
  revision was accepted by the owner's merge of #29 (2026-12-15).
- **Fix 1, `tas` of a partial step** (`Scm::step_with` with a subset of schemes): the vegetation took `tas` from the step's
  diagnostics even when the boundary layer had not run, i.e. 0 K into the climatology. Now only from a scheme that ran, else
  the lowest level. Ordinary runs (`step`, every scheme) are unchanged. Test `single_scheme_steps_feed_no_zero_tas`
  (rule written before its run): before the fix `gray_radiation` alone gave T̄ = 0.00 K (fail); after it 292.6–300.0 K for
  all six schemes.
- **Fix 2, orbit boundaries reached by summed steps** (`ClimateAccumulator`): `restart` took the ceiling of t / year and `add`
  the floor of (t + Δt) / year, so a time a few ulps past (before) a boundary skipped a whole orbit (or ran a step late). Both
  now count a time within 1e-9 orbits of a boundary as the boundary. Test `restart_on_a_boundary_reached_by_summed_steps`
  (360-day orbit, Δt = 86 400 / 7 s, restarts after 1–5 orbits of summed steps, offsets −8.3e-13 to +1.7e-13 orbits): before
  the fix 5041 steps after 1 orbit (fail), after it 2520 steps in all five.
- **Fix 3, tools of #33** (merged since; first made on the branch `p6b-q38-tool-fixes`, carried here): `southern_budget.py` says that its closure has
  no storage term (zero only in equilibrium); `cloud_sizing.py` stops with a message when no snapshot is left after
  `--from-day`, and no longer divides 0/0 where q_sat = 0 (identical result wherever q_sat > 0). The tools were not rerun.
- **Withdrawn finding:** the vegetation's roughness replaces `land_z0`, but `land_z0` is 0 everywhere (the boundary layer's
  0.1 m); no orographic roughness is lost. Not changed.
- **#32 conflict:** after the owner merged #31 and #33, origin/main was merged into `p7-humidity-abort` (62273f7), docs only:
  main's P6 and PV status rows with #32's P7 row; main's entries, then the P7 entry; questions 40, 39 (P7), 38–35 (main's
  answered 35 supersedes the open one). Radiation tests 28 of 28 on the merged tree.
- **Checked, no change:** the CO₂ tangent of #32 (continuous at 100 ppm, slope ≥ 0, bitwise from 100 ppm up); the PV constants
  against the module citations; pure states give the knobs; the CERES and NCEP files read by `southern_budget.py` are 12-month
  climatologies, as its month weights assume.

### Checks
- `scripts/check` (fmt, clippy, all tests in release): OK.
- `scripts/regress --against e3877ea --threads "1 4" --jobs 2` (main before #31 and #33, which change no Rust code; the standing reference patches): **PASS**, 18 of 18 comparisons identical (120 / 309 / 309 / 329 / 348 / 312 files).

## 2026-12-15 — Owner decision on questions 39 and 40: P6 close, join tool, red-star shortwave sizing, the third humidity abort (branch `p6b-close-q39`)

Owner decision of 2026-12-15 (follows PR #34; replaces the two earlier decisions of this date). Rulings: (1) P6b closed with gyre
size, east–west contrast, equatorial Pacific contrast and southern sea ice recorded as not met, no cloud tuning; (2) "equilibrated"
accepted as the tool reports it; (3) the T42 join script into `tools/` with a test, stop if the T42 scorecard changes; (4) question 39:
offline sizing of both suspects, a planet-following term only on stated terms; (5) the 0.53 of Yang et al. is a comparison, never a
target; (6) one line in the PV item 3 list; (7) at most 16 threads. No default changed, nothing tuned, no Rust code changed.

### Rulings 3 and 6, the P6 close
- **Ruling 2, unrounded:** years 40–50 of the T42 run (`out/q38/t42/eq6`, `tools/equilibrium.py`): net TOA −0.28410521345031065,
  closure residual +0.015667772011178888, **TOA − residual −0.29977298546148956 W m⁻²**, T_s trend +0.014573428327230598 K/yr: EQUILIBRATED.
- **Ruling 3:** `out/q38/t42/joinclim.py` and `join10.py` are now `tools/join_climatology.py` (the arithmetic unchanged: sums added,
  means = sum / count, maps as f32; diagnostics and stations concatenated by time). Test `tools/test_join_climatology.py`, rule written
  before the first run: the P5 gate case at T21, 60 days whole against two 30-day halves joined; sample counts equal, f64 sums within
  1e-12 and means within 1e-6 of the field maximum, NaN in the same places, stations and `diagnostics.csv` byte for byte.
  - First run (halves of 31 days): climatology passed (sums 3.3e-15, means 1.3e-15 of the maximum) but `diagnostics.csv` failed on one
    row: a run writes a diagnostics row at its last step, and day 31 is not on the 5-day diagnostics interval. Set-up corrected
    (halves on the interval, as the 5-year T42 segments are); rule unchanged.
  - **Second run: PASS** — 180 climatology files, 240 samples; largest difference sums 3.18e-15, means 1.16e-15 of the field maximum;
    stations and diagnostics identical. (4 threads.)
  - **T42 scorecard unchanged:** b5 + b6 joined again with the tool and scored with the `earth_coupled` suite: the 15 checks identical
    (11 met) and **0 of the metric values differ** from `docs/scorecards/P6b_earth_coupled_q38_t42_y40_50_2026-12-15.json`. A later
    edit only silenced the warning of the empty months (same values); rescored after it: still 0 differences. The join test was not rerun
    after that edit.
- **Ruling 6:** the PV status row's item 3 list has the line on vegetation roughness and `land_z0`.
- **P6 close:** the milestone summary above (row table, limitations); 22 P6 entries and the P5–P6b decision paragraphs moved unchanged
  to [P6.md](progress/P6.md); answered questions 19–22, 24–31, 33–35, 37, 38 and 40 moved to closed-questions.md; CLAUDE.md points to P7.

### Question 39: the two red-star suspects sized offline (`tools/redstar_sw.py`)
- **Reference.** Yang et al. (2016), ApJ 826, 222 (read at iopscience; no arXiv copy found): seven 1-D codes, the line-by-line SMART
  and LBLRTM among them, for the real Sun and a 3400 K blackbody; 1 bar N₂ + 376 ppm CO₂ + H₂O, no O₂; saturated moist adiabat under a
  200 K stratosphere; surface albedo 0.25; 340 W m⁻² at 60° zenith. Their numbers are only in figures: I read Fig. 7 (TOA upward and
  surface downward SW against T_s, both stars; line-by-line values to about ±3 W m⁻²) and Fig. 8 (differences against SMART). Figure 7:
  under the M star the reflected flux is 68 / 59 / 46 W m⁻² at 250 / 273 / 300 K (Sun 94 / 88 / 78); the models' spread there is about
  20 W m⁻² at the top and 90 at the surface for hot columns.
- **Correlated-k beside it:** RRTMG_SW (climlab) with the star imposed band by band through its own `bndsolvar` (each of the 14 bands
  scaled by its blackbody share over its Kurucz share; checked: a unit factor in one band returns exactly that band's Kurucz share). The
  g-point weights inside a band stay solar. Against Fig. 7 the M-star RRTMG is within −0.4…+4.4 W m⁻² at the top and −3…+1.3 at the surface (250–340 K).
- **Yang 2016 columns, 340 W m⁻², reflected at the top / down at the surface [W m⁻²]:**

  | Star, T_s | line-by-line (Fig. 7) | RRTMG | model default | (i) `dry_abs` 0 |
  |---|---|---|---|---|
  | Sun, 250 K | 94 / 297 | 95.3 / 292.9 | 93.3 / 286.4 | 96.5 / 298.7 |
  | Sun, 300 K | 78 / 240 | 79.6 / 235.5 | 76.5 / 232.5 | 76.5 / 232.5 |
  | 3400 K, 250 K | 68 / 282 | 72.4 / 279.0 | 73.6 / 279.1 | 79.4 / 301.0 |
  | 3400 K, 273 K | 59 / 243 | 62.3 / 242.5 | 67.9 / 246.2 | 68.1 / 247.0 |
  | 3400 K, 300 K | 46 / 186 | 47.1 / 184.1 | 42.8 / 183.6 | 42.8 / 183.6 |
  | 3400 K, 320 K | 34 / 137 | 34.3 / 138.3 | 22.1 / 80.2 | 22.1 / 80.2 |
  | 3000 K, 300 K | – | 41.0 / 168.2 | 37.1 / 175.3 | 37.1 / 175.3 |

  - **(i) `dry_abs`:** in pure N₂ RRTMG changes by less than 4 W m⁻² from the N₂ + CO₂ column. Removing the term from the model moves
    it *away* from the reference in dry columns (250 K: +6 W m⁻² reflected, +22 at the surface) and changes nothing at 300 K and above
    (water saturates the strong band). In dry columns it stands in for missing water absorption.
  - **(ii) band shares:** fitted to RRTMG at 250–300 K (the scheme's fitted range), the best `nir_weak_share` is 0.76 for the Sun,
    0.70 for 3400 K and 0.68 for 3000 K (default 0.718; rms 3.8 → 1.8, 3.3 → 3.4, 7.4 → 2.9 W m⁻²). At 3000 K the best share moves 7–11
    W m⁻² of absorption from the surface into the atmosphere (towards RRTMG) and *lowers* the reflected flux by 1–2.4 W m⁻²: a small
    error in where the starlight is absorbed, not in how much is reflected. (A first fit over 250–340 K gave 0.72 / 0.70; the hot
    columns, off for another reason, dominated it; corrected in review.)
- **The Yang 2013 run's own day side** (`yang_fix`, days 1500 and 1800, 928 sunlit ice-free columns, clear sky, N₂ only, weighted by
  the incident flux; fractions of the incident flux):

  | | albedo | absorbed above σ 0.5 | absorbed in the atmosphere |
  |---|---|---|---|
  | RRTMG (3400 K per band) | 0.0414 | 0.384 | 0.484 |
  | model default | 0.0402 | 0.354 | 0.528 |
  | (i) `dry_abs` 0 | 0.0402 | 0.354 | 0.528 |
  | (ii) share 0.60 | 0.0389 | 0.432 | 0.577 |

  (Model at Earth gravity for a like comparison; at the run's 13.73 m s⁻² the model gives 0.0391 / 0.324 / 0.466.)
- **Result: neither suspect explains a large part; reported before coding (step 3), ruling 4 not applied.** Of the albedo gap of the
  run (0.26 against the paper's 0.53, a comparison only) the clear-sky gas terms explain nothing: the model's clear-sky albedo equals
  RRTMG's within 0.001, and (i) changes it by 0.0000, (ii) by −0.0013. The heating aloft is not a scheme excess: RRTMG puts *more*
  starlight above σ 0.5 (0.384) than the model (0.354). The missing albedo is cloud (question 13's optics, the P6b limitation).
- **New, recorded:** above the fitted range (T_s 260–300 K) the semi-gray scheme absorbs too much in the lower troposphere: at 320 K
  the surface gets 80 W m⁻² against 137–138 (line-by-line, RRTMG) under the 3400 K star and 174 against 199–203 under the Sun. The
  warmest day-side columns of the M-star runs (up to 318 K) are near that range. Not tuned.

### Step 5: the third humidity abort (Linsenmeier 2015, obliquity 90°, 380 ppm)
- **Reproduced** at 8 threads: days 0–1560 (28.4 min), then from the restart with 6-hourly fields: abort at **step 113895, day
  1581.875**, "specific humidity above 0.1 kg/kg for 101 consecutive steps" (the scouting: 1581.9).
- **Cause:** the summer pole. Over days 1560–1582 the 86° N row has T_s 326.0 K (max 328.1), ASR 821 / OLR 287 W m⁻² (net +534), cloud
  0.61, no ice; the winter pole is 308 K. At the abort the wettest column (86° N) has T_s 327.5 K, p_s 940 hPa and in its lowest layer
  T 327.1 K, **q 0.1007 kg/kg at RH 0.94**: near-saturated air over a 327.5 K sea, not supersaturation and not a numerical spike
  (saturation there is about 0.107 kg/kg). The paper's polar range is ≈ 312–327 K; the run is at its top and still warming (global
  T_s 292.6 K, slab far from equilibrium).
- **Not a defect:** the guard (SPEC.md §9.4.4) does what it should; the case leaves the dilute envelope at the hottest polar summer.
  Making it run would take a changed envelope (SPEC.md) or a changed polar climate (tuning). **Question 42.**
- Seen on the way, not the cause: the `rh` snapshots show RH > 1.01 at 8.5 % of the points above σ 0.9 (up to 13 in the stratosphere
  where q ≈ 1e-10); the same in Yang (3–4 %) and already at day 780. `rh` is computed from the spectral state after the dynamics, before
  the next physics step removes the excess: an output property, recorded only.

### Step 6: the P7 scouting list in rank order
- A1 (jw06 surface pressure) was fixed in question 34, step 6; A2 (a), (b) fixed 2026-12-14, (c) is question 42 above.
- A3 (fast jets, Courant margin): a fix means a changed sponge or diffusion default: **stopped by the rule** ("a P7 fix would need a
  changed default"); A4 (spin-up length) is run length, not a defect. B5–B10 are envelope or feature questions for the owner; B7 is the
  `dry_abs` term, now sized (it is not the albedo bias). C11 is cloud (no cloud tuning). Nothing further was coded.

### Checks
- No Rust code changed; `scripts/check` not run. The Python tools compile; the join test passes; the T42 scorecard is unchanged.
- Threads: 4 (join test) + 8 (Linsenmeier) at most at once; the RRTMG sizing 4 processes.

### Not fetched, not read, not done
- Yang et al. (2016): figures 9 and 10 and Table 1 in full not read; values read off Fig. 7 by eye (±3 W m⁻²).
- No HM18 day-side columns: that run saved no 3-D fields; the 3000 K star is sized on the idealised columns only.
- RRTMG's within-band solar weighting and its 1050 hPa table edge are limitations of the reference; RRTMG's gravity is Earth's.
- No code for ruling 4 (not applicable); no tuning; no long run beyond the reproduction.

## 2026-12-15 — Owner decision on questions 39 and 42: cloud sizing, hot shortwave proposal, case-fidelity keys, scouting reruns (branch `q39-42-owner-decision`)

Owner decision of 2026-12-15 (follows PR #35). Rulings: (1) question 39 closed as sized, the gap is cloud, no code; (2) question 42
option (a): Linsenmeier obliquity 90° recorded **NOT MET**, stays on the P7 list, the 0.1 kg/kg limit stays, no variant; a lower
obliquity above the paper's critical one may be run as the obliquity benchmark; (3) semi-gray shortwave above 300 K: an offline
proposal only; (4) red-star cloud: offline sizing only, no cloud tuning, 0.53 and the THAI ranges comparisons only; (5) A3: no
changed default, a case may switch on the sponge; (6) keys B6, B8a, B8d, B9 approved, off by default, bitwise neutral; (7) at most
16 threads. **No default changed, nothing tuned, no fitted constant changed** (no `docs/tuning.md` entry: nothing to log).

### Step 1
- `tools/test_join_climatology.py` rerun (4 threads): **PASS**, 180 climatology files, 240 samples, largest difference 3.2e-15 (sums)
  and 1.2e-15 (means) of the field maximum.
- Rulings 1 and 2 written into the open questions; 39 and 42 moved to [closed-questions.md](progress/closed-questions.md).
- **Obliquity benchmark:** the paper (arXiv:1401.5323v4, Tables 1–2, read) ran θ ∈ {0, 60, 90}; θ_c ≈ 55° (§2.2). E00o60 (e = 0,
  50 m) is the only case above θ_c besides 90°; compared with **Fig. 3 left** (red), read off the plot (±2 K). Case
  `cases/bench/linsenmeier2015/lin15_e00o60_t21.toml`, sea-ice albedo 0.7 of Table 1 through key B6.

### Step 2: cloud sizing, offline (`tools/cloud_sw_sizing.py`, RRTMG_SW as for question 39)
RRTMG gets the model's own cloud (cover, liquid and ice path from `cl` and `cldwp`, ice share from the model's temperature ramp,
maximum-random overlap, McICA; r_liq 10 µm, r_ice 30 µm) under the case's star, on the day-side columns (cos zenith > 0.05).
Reflected flux per unit incident = albedo; CRE_SW = clear − all-sky reflected; W m⁻² of the columns' mean incident flux.
Hab 1: a 30-day continuation of the scouting run with 3-D fields (`out/q39b/hab1_3d`, 5 snapshots, 2320 columns, 1595 icy with the
broadband ice albedo inverted from the run's clear-sky ASR). Yang: `p7/yang_fix`, 4 snapshots, 1856 columns. Earth control:
P5 gate A (T42), 4 snapshots, 1903 ice-free ocean columns (25 % of the incident flux on land or ice left out).

| case (incident) | albedo: run / model offline / RRTMG, same cloud | CRE_SW model / RRTMG (vis, NIR) | cover | day-side cloud water path |
|---|---|---|---|---|
| Hab 1, 2600 K (481) | 0.204 / **0.203** / **0.248** | −18.8 / −48.2 (−6.8, −41.4) | 0.73 | 0.052 kg m⁻² |
| Yang, 3400 K (855) | – / **0.236** / **0.298** | −167.4 / −219.3 (−63.4, −155.9) | 0.94 | 0.093 |
| Earth, Sun (846) | – / **0.316** / **0.333** | −175.1 / −192.1 (−112.6, −79.4) | 0.77 | 0.065 (all columns) |

RRTMG with more cloud (deck: cover ≥ 0.8 below σ 0.68 and ≥ 0.6 above σ 0.44 where the layer has water; water × 2, 4, 8):

| case | deck | deck, water × 2 / × 4 / × 8 | model cover, water × 2 / × 4 / × 8 |
|---|---|---|---|
| Hab 1 | 0.267 | 0.304 / 0.338 / 0.365 | 0.278 / 0.309 / 0.335 |
| Yang | 0.354 | 0.407 / 0.448 / 0.476 | 0.355 / 0.403 / 0.438 |
| Earth | 0.396 | 0.483 / 0.562 / 0.623 | 0.403 / 0.471 / 0.527 |

- **Control:** under the Sun the model's cloud reflects within 10 % of RRTMG (CRE −175 against −192; albedo 0.316 against 0.333).
- **(a) Cloud optics in the near-infrared:** with the same cloud RRTMG reflects 1.31× (Yang) and **2.57×** (Hab 1) the model's CRE;
  RRTMG's cloud effect is 71 % (Yang) and 86 % (Hab 1) near-infrared, against 41 % under the Sun. The model's clouds reflect too
  little near-infrared light, which matters little for the Sun and much for red stars (question 13's optics).
- **(b) Too little cloud or water:** Hab 1 has more day-side cloud water (0.052 kg m⁻²) than LMD-G (0.033, Sergeev et al. 2022)
  and a cover near ROCKE-3D's 0.77: (a) alone brings its albedo from 0.203 to 0.248, inside the THAI range 0.22–0.28 (a
  comparison), and the CRE from −19 to −48 (THAI −22 to −48 for CRE_SW, Table 4). The Hab 1 gap is **(a) essentially all**.
  Yang: cover is already 0.94; cloud water is 1.4× the Earth control, against "several times Earth's" in the paper (no number).
  Of the gap from 0.236 to Yang's 0.49 (Table 1; text 0.53), (a) is 0.062 (24 %); a substellar deck adds 0.056, deck with 4×
  water 0.150 more; even deck with 8× water in RRTMG (0.476) stays below 0.49. The Yang gap is (a) one quarter and **(b) three
  quarters**, the missing thick substellar deck with several times the water.
- Not tuned; nothing changed.

### Step 3: semi-gray shortwave above 300 K, offline (`tools/sw_hot_proposal.py`; no model change)
Columns: Earth air (400 ppm, no ozone), moist adiabats on L26 under 200 K, T_s 250–340 K, RH 0.75 and 1, cos zenith 0.25/0.5/0.87,
surface albedo 0.06/0.25 (120 columns). Reference RRTMG_SW, one run per band, so any star is the Planck-weighted sum (checked exact
against a direct run). RRTMG fails beyond its tables at 340 K (p_s 1206–1275 hPa: 1105 W m⁻² absorbed above 500 hPa of 870
incident): 10 of the 12 columns at 340 K dropped, **the reference holds to 330 K**. rms (model − RRTMG) of the surface down flux
[W m⁻² at the column's incident flux], 250–300 K / 310–340 K (max |error| 310–340):

| form | Sun | 3400 K | 3000 K |
|---|---|---|---|
| (1) current (two gray terms, Sun-fitted shares) | 6.6 / 29.6 (60) | 19.0 / 69.9 (148) | 32.3 / 69.0 (149) |
| (2) best two-term refit over 250–340 K | 10.7 / 8.1 (16) | 12.4 / 22.2 (40) | 14.8 / 22.8 (42) |
| (3) N gray terms, weights per RRTMG band, star-following | 7.3 / 24.3 (50) | **3.8 / 4.8 (13)** | **3.4 / 3.2 (9)** |

- **Why it fails above 300 K: the form, not only the constants.** (2) shows that refitting the two terms trades the Earth range
  against the hot range (Sun 6.6 → 10.7 at 250–300 K) and cannot hold the red stars (rms 22, max 40). Two gray terms cannot follow a
  band whose absorption grows with the square root of a vapour path that rises 30-fold; and the shares are the Sun's for every star.
- A star-following k-distribution (3) holds for 3000–3400 K over 250–330 K. For the Sun one piece is missing: RRTMG absorbs by water
  in 0.45–0.78 µm (band 12850–16000 cm⁻¹ mostly), which the model calls visible and leaves water-free: 4 W m⁻² of 500 incident at
  260 K, 14 at 300 K, **28 at 320 K, 37 at 330 K**. The current constants hide it in the near-IR terms at 260–300 K. Moving the visible
  edge to 0.625 µm (tried: `--vis-edge`) fixes the red stars further (max 4–6) but moves Rayleigh scattering into the wrong band for
  the Sun; the clean form is a weak water term in the visible band. **Proposal:** (i) near-IR water absorption as ~20 gray terms
  with weights from the star's Planck shares of the RRTMG bands (no per-star constant), (ii) a water term in the visible band fitted
  on the same columns. (ii) is not emulated (no knob); a SPEC.md/tuning decision for the owner.
- **Earth columns 260–300 K** (Sun, RH 0.75, albedo 0.06, cos zenith 0.5, 500 W m⁻²), (3) against the current scheme: surface
  down +6.9, +7.8, +3.3, −0.7, +5.3 W m⁻² at 260, 270, 280, 290, 300 K; atmosphere −6.2, −6.8, −2.3, +1.1, −5.9; reflected
  −0.4 to +0.9. Error against RRTMG at the surface: current −6.0…+6.2, (3) +0.9…+8.1.
- **The too-hot Linsenmeier pole** (o90 run, days 1560–1582, 4224 sunlit ice-free columns poleward of 70° N, clear sky, mean T_s
  323.4 K, incident 1003.5 W m⁻²): absorbed RRTMG 906.6 / current 911.8 / (3) 904.2; surface 626.3 / 598.7 / 653.3; atmosphere
  280.3 / 313.1 / 250.8 W m⁻². The current scheme gives the surface **28 W m⁻² less** than RRTMG and the column 5 W m⁻² more: it
  cannot explain a too-warm surface, at most ≈ 1–2 K of the column through the 5 W m⁻² (0.6 %). The bias (≈ 1 K at the top of the
  paper's range) is not the shortwave scheme.

### Step 4: the keys (ruling 6)
| key | schema 2 | effect |
|---|---|---|
| B6 | `[surface] ice_snow_albedo = a` or `[vis, nir]` | sea ice and snow albedo fixed at every temperature |
| B8a | `[orbit] p2_insolation = Δs` | KS15 eq. 10 at the top, (S/4)[1 + (Δs/4)(1 − 3 sin²φ)]; perpetual equinox only, 0 ≤ Δs ≤ 2 |
| B8d | `[boundary_layer] z0_ocean = [z0m, z0h]` | fixed open-ocean roughness in place of Charnock |
| B9 | `[surface] geography = "all_land"` | every cell land, flat (Φ_s and p_s as the aquaplanet) |

- Tests first, 7 new: each key's rule and a **bitwise off-state** test against a copy of the code before the key; the B9 rule first
  said "Φ_s exactly 0", which the jw06 start does not have even on the aquaplanet; corrected to "bitwise the aquaplanet's" (one fix
  round). Refusals tested: P2 with diurnal, obliquity, eccentricity, locking, Δs outside [0, 2]; z0 ≤ 0, a single value, a one-element list; albedo
  outside [0, 1] or one value in a list; all_land with a wind-driven or prescribed ocean (all_land with a heightmap is refused in the code, not tested).
- Checks in the gray KS15 case: `rsdt` equator row 441.29, pole row 137.67 W m⁻² (exactly the formula), area mean 340.000.
- `scripts/check`: OK (fmt, clippy, 241 tests; one clippy fix, an unused import). `scripts/regress --against fda7d84` at 1 and 4
  threads: **PASS**, all 6 cases identical. The 5 scouting cases (Ben 1, Hab 1, KS15 Ω_E, Yang, Linsenmeier o90), 30 days, fda7d84
  against this build: **identical** (228–317 files each).

### Step 5: the scouting cases with the keys (records, not acceptance)
| case | run | ours | before the keys | paper |
|---|---|---|---|---|
| THAI Ben 1, all-land | 1098 d, mean 366–1098, 2 threads, 31 min | T_s 228.2, OLR 168.6, αp 0.253, day/night 260.3/194.1 | 228.2, 168.6, 0.253, 260.4/194.0 | T_s 213–220, OLR 160–164, αp 0.27–0.30 |
| KS15 Ω_E, P2 + z0 | 3000 d, mean 1500–3000, 2 threads, 138 min | equator − pole rows **40.4 K**; one jet 34 m/s at ±36°; Hadley edge 24.9° | 60.5 K; jets ±33°, ±66°; 24.9° | ≈ 40 K (Fig. 8a); one jet ≈ 30 m/s at 45°; ≈ 30° |
| KS15 Ω_E/8, P2 + z0 | same | **30.9 K**; jets 31 m/s at ±53°; Hadley edge 58.1° | 39.6 K; 53–58° | ≈ 29 K |
| KS15 change Ω_E/8 → Ω_E | | **+9.5 K** | +20.9 | ≈ +11 |
| Linsenmeier E00o60 (new) | 3600 d, years 6–10, 6 threads, 98 min | poles 308.4 (range 300.1–317.7), **equator 288.0** (287.1–289.0), pole − equator +20.3; global 294.5; clouds 0.84; no ice | – | poles ≈ 308 (300–316), equator ≈ 300 (297–302) (Fig. 3 left) |
| THAI Hab 1, ice 0.25 + z0 | 7320 d = 1200 orbits, mean 4392–7320, 4 threads, 223 min | T_s **252.3**, day/night 269.2/234.2, αp **0.156**, CRE net **−8.5** (SW −17.5, LW +9.0), clouds 0.54, sea ice 0.73 | T_s 249.8, αp 0.198, CRE net −2.3 (not at equilibrium) | T_s 231.6–245.6; αp 0.22–0.28; CRE net −16.8…−38.0 |

- KS15: with the P2 profile both the equator-to-pole contrast and its change with rotation are the paper's within the reading
  error; the second (66°) jet is gone. Spectral Courant max 0.38 / 0.44; no sponge needed (ruling 5 not used). Closure +0.12 / +0.02.
- Ben 1: B9 makes the case faithful but changes nothing measurable (≤ 0.09 K): the 1 m heightmap was already effectively flat. The
  bias against THAI (8–15 K warm, αp low) stays; it is not the geography.
- Linsenmeier o60: no abort; Courant max 0.66; closure +0.04 W m⁻²; net TOA +0.48 (climatology), T_s drift +0.4 K over years 6–10,
  0.0 in year 10. The poles are the paper's; the **equator is ≈ 12 K too cold**, so pole − equator is +20 against ≈ +8. New, recorded.
- Hab 1: **not at equilibrium**: net TOA −2.46 W m⁻² over the window, and the 610-day means of T_as swing between 248 and 258 K
  over the whole run (an oscillation of the sea-ice edge, not a drift); closure +0.03 W m⁻², Courant max 0.71. With the protocol's
  ice albedo 0.25 (in place of the model's ≈ 0.5–0.7) the planetary albedo falls from 0.198 to 0.156 and T_s rises 2.5 K: further
  from THAI (0.22–0.28, 232–246 K) than before. Expected from step 2: the missing near-infrared cloud reflection (CRE −8.5 against
  −16.8 to −38.0); the faithful ice albedo removes a compensation. Not tuned.

### Checks
- Threads: at most 16 at once (stated on each command; `set -o pipefail`). Long runs in the background in `--release`, binary of
  this branch copied to `out/q39b/runs/` before starting.
- No figure was produced in this session (tables only).

### Not fetched, not read, not done
- Linsenmeier et al. (2015): Fig. 3 read off the rendered page; no tabulated values exist for θ = 60°.
- Sergeev et al. (2022) cloud water by model beyond LMD-G; Yang et al. (2013) give no cloud-water number.
- The visible-band water term of the step 3 proposal is not emulated (no knob); RRTMG above 330 K is outside its tables.
- The Linsenmeier pole sizing is clear sky (the o90 run saved no cloud water).
- B5, B8b, B8c, B10 wait (ruling 6). No cloud tuning; no change to the semi-gray scheme.


## 2026-12-16 — Owner decision on questions 43–45: cloud optics cause, star-following shortwave, tree form, P10 import (branches `q44-cloud-optics-cause`, `q43-sw-star-bands`, `q37-tree-form-fit`, `p10-g3a-import`, stacked in that order)

**Decision (owner, 2026-12-16, after PR #36), recorded:** (1) question 44 approved as a repair: state the cause in the code, then
make cloud optics follow the star's spectrum with published band properties for liquid and ice (fetched, cited, transcribed), no
fit to any exoplanet case; column tests first; default only if every Sun case stays bitwise, else behind a key with a question;
(2) question 43: the proposed shortwave form as a second scheme behind a key, off by default, fitted to reference columns only
(RRTMG, 250–330 K, Sun and 3000–3400 K), logged as a radiation fit; no SPEC.md edit; (3) question 45 recorded, short diagnosis
from saved output only; (4) the missing substellar deck in Yang stays a record, no convection or cloud tuning; (5) question 37:
the season-aware tree form (Brovkin et al. 2002 eq. A11, f_max 0.95, G_min 800 K d), constants from Cramer 2001 / Brovkin 2006
if they give them, else fitted to the 1997 form on Earth's land; the 1997 form stays selectable; column stage only; (6) P10 may
start at the first stage of `docs/plans/p10-tectonic-history.md`; (7) question 23: P/PET only if Priestley & Taylor (1972) is in
`out/papers`; (8) at most 16 threads, stated on every command. Papers in `out/papers` (never committed): Brovkin et al. 2006,
Cramer et al. 2001, Klein & Hartmann 1993, Slingo (J. M.) 1987, Wang & Ding 2008.

### Step 1: question 45, Linsenmeier E00o60 (saved output `out/q39b/runs/lin15_o60`, years 6–10; no rerun)

Global means: T_s 294.54 K, absorbed SW 227.78, OLR 227.30, net +0.48 W m⁻², planetary albedo 0.333, cloud cover 0.844,
P 4.24 mm/day. Zonal annual means:

| Latitude | T_s [K] | Insolation | ASR | OLR | Net | Albedo | Cloud |
|---|---|---|---|---|---|---|---|
| equator | 288.2 | 334.9 | ≈ 226 | ≈ 225 | ≈ +1 | 0.325 | 0.889 |
| 13.8° | — | — | — | — | — | 0.350 | 0.896 |
| 10–35° bands | — | — | — | — | −8 to −10 | — | — |
| poles | 308.1–308.5 | 374–376 | — | — | +37 to +42 | 0.28–0.30 | 0.81 |

Implied northward atmospheric transport (from the zonal TOA net, slab storage negligible over the 5 years): **equatorward**, peak
≈ 1.2 PW at 45–52° in each hemisphere (−1.04 PW at 47° N, +1.20 at 52.6° S). The equator is in local TOA balance with
insolation 335 W m⁻² and albedo 0.33 under cloud cover 0.8–0.9 in every month. Paper (Linsenmeier et al. 2015, arXiv:1401.5323;
HTML through §4.3 read): Fig. 3 equator ≈ 300 K, poles ≈ 308 K; Fig. 6a annual transport near zero at 60°; no albedo, TOA or
cloud numbers. **Diagnosis:** transport moves heat toward the equator (the right sign under a 20 K pole–equator contrast) but the
equator stays cold, so the deficit is radiative at the equator: a planetary albedo of 0.33 under near-overcast cloud. A 300 K
equator in local balance would need an albedo near 0.2 (estimate from the TOA balance, not measured). Without the paper's cloud
numbers this cannot be split into cloud amount and cloud optics. Recorded; no tuning.

### Step 2, ruling 1: the cause of question 44 (`tools/cloud_optics_cause.py`; RRTMG_SW of climlab 0.9.2 as for question 39)

**Cause, in the code** (`radiation/cloud_optics.rs`, `CloudOpticsParams::new`): the model has two shortwave albedo bands, so the
three near-infrared Slingo / Ebert & Curry bands (0.69–1.19, 1.19–2.38, 2.38–4.0 µm) are combined into one set by averaging τ,
τω and τωg with the star's Planck weights. The 2.38–4.0 µm band absorbs (ω ≈ 0.72 for liquid); its weight is 6 % of the near-IR
under the Sun (weights 0.63 / 0.31 / 0.06, combined ω 0.979) but 19 % at 2600 K (0.29 / 0.52 / 0.19, combined ω 0.938). The
reflectance of a thick cloud falls steeply with 1 − ω, so the averaged single-scattering albedo, not the band properties,
removes most of the near-IR reflection under a cool star. Two-stream sizing (δ-Eddington, LWP 100 g m⁻²): per-band / combined
near-IR reflectance 1.20 (Sun), 1.34 (3400 K), 1.44 (2600 K).

Measured on the saved cloud fields (sunlit columns of 4–5 snapshots; CRE_SW in W m⁻² at the columns' mean incident flux):

| Case (run) | R0 RRTMG own optics | R1 published optics per RRTMG band | R2 the model's two sets in RRTMG | M the model |
|---|---|---|---|---|
| Hab 1, 2600 K (`out/q39b/hab1_3d`, 2320 columns, 480.7 W m⁻²) | −48.19 (albedo 0.248) | −50.56 (0.253) | −19.92 (0.189) | −18.77 (0.203) |
| Yang, 3400 K (`yang_fix`, 1856 columns, 854.6) | −219.28 (0.298) | −232.48 (0.313) | −161.29 (0.230) | −167.38 (0.236) |
| Earth gate A, Sun (`out/p5/H/gates/gate_a`, 3941 columns, 825.1) | −188.63 (0.335) | −195.74 (0.343) | −172.73 (0.315) | −171.39 (0.317) |

R1 vs R2 isolates the combination (same solver, same cloud, same band properties): ×2.54 at 2600 K, ×1.44 at 3400 K, ×1.13
under the Sun. The model reproduces R2 (M within 1–6 W m⁻²), and the published optics per band reproduce RRTMG's own
(R1 within 5 %). **So the repair is to keep the near-IR bands separate** (each its own solver band, weighted by the star),
which also changes the Sun: +23 W m⁻² more cloud reflection on the Earth gate's sunlit columns (R1 − R2), so it cannot be the
default (it would be behind a key with a question).

**Stopped here (owner stop: "the reference papers for the cloud optics cannot be fetched").** The band constants in the code were
transcribed from the NCAR CAM source, not from the papers; Slingo (1989, J. Atmos. Sci. 46, 1419–1427) is refused to automated
fetching by the AMS site (HTTP 403) and Ebert & Curry (1992, J. Geophys. Res. 97, 3831–3836) is behind AGU/Wiley; neither is in
`out/papers` (the Slingo there is J. M. Slingo 1987, the cloud cover scheme). No code changed for ruling 1; Hab 1 and Yang were
not rerun; the deep-convection share for Yang is not measured. Question 46.

### Step 3, ruling 2: the star-following shortwave form behind a key (`[radiation] sw_form = "star_bands"`, off by default)

**Form** (`radiation/star_bands.rs`, doc comment): the semi-gray two-stream solver unchanged; the shortwave is a sum of gray
terms, each with an albedo band (visible / near-IR), a Rayleigh optical depth at p₀, a water-vapour mass absorption k_wv and a
dry absorber (ozone stays on the visible terms as in `two_term`). A star's term weights are w_i = Σ_b s_b(T_eff) W[b][i]: s_b the
Planck share of each of the 14 RRTMG_SW bands, W a per-band table. No per-star or per-planet constant.

**Fit** (`tools/fit_sw_star_bands.py`, log `out/q43/fit/fit.log`, entry in `docs/tuning.md` as a radiation fit): reference
columns only, RRTMG_SW of climlab 0.9.2, moist adiabats with surface 250–330 K, Sun and 3000 / 3400 K (36 columns, cos zenith
0.5); per band a non-negative least-squares fit of W over a candidate grid (41 terms: 20 visible, 21 near-IR), then backward
elimination with a tolerance of 1 W m⁻² fixed beforehand, leaving **10 terms**. rms against RRTMG (reflected at TOA / down at the
surface / absorbed above 500 hPa, W m⁻²):

| Star | star_bands | two_term (current) |
|---|---|---|
| Sun | 7.42 / 3.52 / 6.34 | 4.52 / 18.37 / 5.83 |
| 3400 K | 1.61 / 3.84 / 6.85 | 9.80 / 44.13 / 18.51 |
| 3000 K | 1.45 / 3.67 / 8.55 | 10.97 / 48.56 / 27.56 |

The Sun's reflected rms is worse (+2.9) and its surface rms 5× better; the red stars are better in all three. The model run on the
same columns gives the fit's numbers exactly (emulator check).

**Column tests first** (`radiation/star_bands_tests.rs`): energy closure 1e-6 at 2600 / 3400 / 5772 K clear and cloudy; weights
sum to 1 and the visible share rises with T_eff; rms against the RRTMG fixture (`testdata/star_bands_rrtmg.json`) ≤ 10 W m⁻² per
star (Sun 7.19 / 2.71 / 5.39, 3400 K 1.50 / 3.54 / 4.11, 3000 K 1.36 / 3.33 / 5.14); key absent or `"two_term"` bitwise; bad
tables refused. All pass; one slip in the test itself (the cloudy diagnostics buffer was too short) was fixed, no code change.

**Key off is bitwise:** `scripts/regress --against origin/main` (6 world cases × threads 1 and 4): **PASS**, all identical, 1 vs 4
threads identical. The o90 key-off run below aborts on the same step (113895, day 1581.875) with the same Courant record (0.840,
248 steps > 0.8) as the P6 scouting run. Code review (`/code-review medium` on the whole stack): no important findings. `scripts/check`: OK.

### Step 4: key on (records, not acceptance; frozen binary of `96baaf4`, 4 threads per run, 2 runs at a time)

**Earth, T21 gate A, fixed SST** (`cases/bench/q43/t21_gate_a_star_bands.toml`), P5 scorecard beside the current scheme
(`out/q43/step4/t21_{off,on}_earth_{amip,energy}.txt`):

| | key off | key on |
|---|---|---|
| P5 rows passed | 16/19 (fail: zonal precip corr 0.827, NH snow, G 2.013) | 16/19 (fail: zonal precip 0.822, subtropical minima NH 2.519, NH snow; G 1.93 passes) |
| T_s / land tas RMSE [K] | 288.78 / 3.05 | 288.71 / 2.87 |
| ASR / OLR / net TOA [W m⁻²] | 235.79 / 235.24 / +0.31 | 231.13 / 234.39 / **−3.47** |
| planetary / clear-sky albedo | 0.307 / 0.151 | 0.321 / 0.161 |
| SW / LW CRE [W m⁻²] | −53.0 / 28.6 | −54.5 / 28.8 |
| precipitation [mm/day] | 3.15 | 3.25 |
| cost [min per model year] | 11.3 | 14.7 |

The `earth_energy` suite passes in both. Key on reflects 4.7 W m⁻² more: the fit's Sun reflected rms (7.4 against 4.5) shows in
3-D as a clear-sky albedo +0.010. This is why it is not a default candidate without a decision.

**Red star, THAI Hab 1 with the protocol's ice albedo 0.25** (2600 K, outside the fit's 3000–3400 K; `hab1_keys_t21.toml` /
`cases/bench/q43/hab1_keys_star_bands.toml`, 7320 days; window the whole run as for question 42; neither run is at equilibrium:
net TOA −2.5 / −2.4, the sea-ice edge oscillation of question 42):

| | key off | key on | Sergeev et al. 2022 Table 4 (four models) |
|---|---|---|---|
| T_s [K] | 252.3 | 254.1 | 231.6–245.6 |
| planetary albedo | 0.156 | 0.144 | 0.22–0.28 |
| clear-sky albedo | 0.078 | 0.066 | — |
| CRE_SW / CRE_LW [W m⁻²] | −17.5 / 9.0 | −17.5 / 9.0 | −21.8…−48.1 / 5.1…15.5 |
| cloud cover / cloud water [kg m⁻²] | 0.54 / 0.027 | 0.58 / 0.032 | — / 0.033 (LMD-G, lowest) |
| energy closure / Courant max | +0.032 / 0.71 | +0.013 / 0.72 | |
| wall time | 3.0 h | 4.0 h | |

Key on absorbs more near-IR in the atmosphere (clear-sky albedo −0.012) and moves Hab 1 a further 1.8 K **away** from THAI. The
cloud effect does not change (cloud optics untouched): the Hab 1 gap is cloud optics (question 44/46), not the gas shortwave.

**Linsenmeier E00o90** (`lin15_e00o90_t21.toml` / `cases/bench/q43/lin15_e00o90_star_bands.toml`, Sun, 2520 days):

| | key off | key on |
|---|---|---|
| outcome | **aborted** day 1581.9 (q > 0.1, as in P6) | finished 2520 days; climatology days 1800–2520 |
| T_s global / equator / poles annual [K] | — | 291.6 / 281.4 / 311.3 (N), 311.7 (S) |
| poles at the solstices, summer / winter [K] | — | 319.8–321.4 / 304.4 |
| warmest point [K] | 328–330 (P6 record) | 322.9 (December) |
| albedo / net TOA / cloud cover | — | 0.340 / +0.22 / 0.84 |
| Courant max / steps > 0.8 | 0.840 / 248 | 0.862 / 336 |
| energy closure [W m⁻²] | — | +0.029 |

Paper (Fig. 3): poles ≈ 317 K. With the key the summer pole stays below the dilute envelope and the run finishes; the annual
poles are 311 K and the equator 281 K, so the cold equator of question 45 appears here too. Why the key cools the summer pole by
≈ 6 K is not measured: the clear-sky offline sizing of question 42 gave the current scheme 28 W m⁻² *less* surface sunlight than
RRTMG at that pole, so the cooling is not from the clear-sky surface flux; the key-on run saved no clear-sky or cloud-water maps
to split it. One run, no spread; not a result for question 42.

**Cost:** key on 30 % (T21 Earth) to 31 % (Hab 1) slower: 10 terms in place of 3.

### Step 5, ruling 5: the season-aware tree form (`tools/fit_tree_gdd.py`; column stage not reached)

Constants: Cramer et al. (2001) and Brovkin et al. (2006), the owner's copies in `out/papers`, read in full: neither gives c, a,
a_for, b of Brovkin et al. (2002) eq. A11 (`docs/papers/vecode.md`, third search). So the four were fitted to the 1997 form
(eq. 2) over Earth's present land: T42 reference climate (NCEP/NCAR 2 m temperature, GPCP, 1991–2020), land fraction ≥ 0.5,
2622 cells, area weights; T̄, GDD₀ and P from the 12 monthly means as `climate.rs` computes them; f_max 0.95, G_min 800 K d.
Rule written into the tool before the first fit: area-weighted rms ≤ 0.10 close, > 0.15 large (the owner's stop).

| | Value |
|---|---|
| c, a, a_for, b | 1.0 (at its upper bound), 3.148, 34.18, 3.73 × 10⁻⁵ |
| rms new − 1997 over land | **0.158 (large)**; mean |Δ| 0.055, max 0.945 |
| mean tree fraction | 0.486 (1997), 0.467 (new); forest class (f > 0.5) agrees on 94.2 % of land |
| cells with GDD₀ ≤ 800 K d | 14.6 % of land; rms 0.385; mean f 0.200 (1997) vs 0 (new); 86.3 % of the squared difference |
| cells with GDD₀ > 800 K d | 85.4 % of land; rms 0.063; mean f 0.535 vs 0.546 |
| GDD₀ ≤ 800 K d with 1997 f > 0.5 | 3.4 % of land; e.g. T̄ −0.3 to −5.5 °C, GDD₀ 570–780 K d, P 760–1840 mm/yr: f 0.92–0.94 → 0 |

**Stopped (owner stop: large difference to the 1997 form on Earth's land).** The difference is structural: the published
G_min removes trees wherever the summer is too cool, whatever the annual mean, which is the purpose of the form and the cold
oceanic case Brovkin et al. (1997, p. 259) name as eq. (2)'s weakness; no choice of the four constants can bring those cells
back. No Rust code; the 1997 form stays the only one. The column tests the owner listed (no trees below 800 K d; a cold-mean
column with a warm summer grows them; Earth land close to 1997) were not written. Question 47. Fit result
`docs/papers/tree_gdd_fit.json`.

### Step 7, ruling 7: P/PET

Priestley & Taylor (1972) is not in `out/papers`, so P/PET stays undone (question 23 unchanged).

### Step 6, ruling 6: P10 stage G3a, the heightmap import (new crate `toyclim-terrain`)

Built, tests first (`crates/toyclim-terrain/src/tests.rs`, `crates/toyclim-headless/tests/world_import.rs`):
`toyclim world import <file> --name <n> [--format npy|etopo5|i16be:NLATxNLON|i16le:NLATxNLON] [--south-first] [--lon0 °]
[--template case] [--worlds-dir worlds] [--force]` writes `worlds/<n>/heightmap.npy` (float32, row 0 north, column 0 at 0° E,
metres), `world.json` (source path, format, layout, FNV-1a hash, shape, area-weighted hypsometry with 500 m bins) and `<n>.toml`
(the template with `[surface] geography` set; a template with a prescribed observed ocean is refused). The import only flips,
turns and converts to float32 as `io::heightmap::read` does; the model regrids the map itself. No Godot, no `unsafe`, no new
external dependency; no physics change. `worlds/*/` is git-ignored (imported worlds stay on the owner's machine).

| Row | Test | Result |
|---|---|---|
| 7, geography | synthetic 90 × 180 map, imported from float64 `.npy` and from a south-first, 180° W int16 file: land fraction and Φ_s at T21 and T42 against `geography.rs` on the source | **bitwise equal** |
| 7, the TOML runs | import (south-first, lon0 −180) and `toyclim run` 1 day at T21 with the test-world template | runs |
| 6, ETOPO part | `ETOPO5.DAT` imported with no edits against `reference/derived/earth_heightmap.npy` (ignored test: git-ignored data) | **bitwise equal** heightmap and geography at T21, T42 |
| determinism | the same import twice: heightmap, `world.json`, TOML | byte-identical |

Not done (next): the records after G3a (one externally made world to equilibrium at T21 with a slab ocean, one year at T42, and
the test world beside it) need the owner's exported world; PNG / GeoTIFF input would need a dependency beyond SPEC.md §2 (convert
to `.npy` meanwhile); sub-grid orography variance and the bare-soil albedo hint are later outputs (G2). G1a not started.

### Checks
- Threads: at most 16 at once, stated on each command, `set -o pipefail`. Step 4 runs: frozen binary
  `out/q43/step4/toyclim_96baaf4`, at most 2 runs × 4 threads.
- `scripts/check` OK on `q43-sw-star-bands` and on `p10-g3a-import` (the whole stack; `q44-cloud-optics-cause` changes one doc comment, `q37-tree-form-fit` no Rust). `scripts/regress --against origin/main`
  PASS with the shortwave key off. Code review of the stack: no important findings.
- No figure was produced in this session (tables only).
- `out/papers` and `out/` are not committed.

### Not fetched, not read, not done
- Not fetchable: Slingo (1989, J. Atmos. Sci. 46, 1419–1427; AMS 403) and Ebert & Curry (1992, J. Geophys. Res. 97, 3831–3836;
  AGU/Wiley). Not in `out/papers`: Priestley & Taylor (1972). Linsenmeier et al. (2015) read through §4.3 only.
- Ruling 1 (cloud optics) not built; Hab 1 and Yang not rerun for it; the deep-convection share for Yang not measured
  (question 46).
- Ruling 5: the column tests of the tree form not written; the 1997 form is the only one (question 47).
- Ruling 7: P/PET not done.
- Step 4: why the key cools the Linsenmeier summer pole by ≈ 6 K is not measured (no clear-sky or cloud maps saved); no Yang run
  with the key (the step asked for one red-star case: Hab 1).
- P10: the G3a records need the owner's exported world; PNG / GeoTIFF input not done; G1a not started.

## 2026-12-16 — Owner decision on questions 43, 46 and 47: separate near-IR cloud bands, star_bands fit round, tree form column stage, G1a (branches `q46-cloud-nir-bands`, `q47-tree-gdd`, `p10-g1a`, each based on main)

**Decision (owner, 2026-12-16, after PRs #37–#40), recorded:** (1) question 46: the stop is lifted; the cloud band constants
in `cloud_optics.rs` used as they are, checked against an open NCAR CAM note that prints them; the three near-IR cloud bands
stay separate, each weighted by the star, behind a key, off by default, key off bitwise, no fitted constant; (2) question 43:
red-star benchmark cases run with both keys on, named in the case file, with the key-off result beside them, the reason being
agreement with the reference columns; 2600 K checked against RRTMG before use, no refit; (3) one more star_bands fit round on
the reference columns only, to lower the Sun's reflected-flux error (7.4 against 4.5 W m⁻²), pass rule stated first, logged in
`docs/tuning.md`, else the table stays; (4) both keys off by default, no Earth recalibration, a proposal only; (5) question 47,
option (a): the difference to the 1997 form accepted as the intended effect of G_min, constants as fitted and labelled an
assumption, c at its upper bound noted, the 1997 form selectable, vegetation off by default, no 3-D coupling; (6) P10 G1a may
start before the import record; that record waits for the owner's heightmap; (7) at most 16 threads, stated on every command,
with pipefail. No stacked PRs from now on.

### Step 1: state
PRs #37–#40 were not on main; PR #41 (`prs-37-40-to-main`, base main) carries their six commits. Every branch of this session
starts from it, so each PR below includes #41's commits until #41 is merged.

### Step 2, ruling 1: separate near-IR cloud bands (`[radiation] cloud_nir_bands = "separate"`, off by default)
- **Constants.** Every Slingo (1989, Table 1) and Ebert & Curry (1992, Table 2) constant in `cloud_optics.rs` equals the papers
  (the owner's copies in `out/papers`, both read). The open CAM 3.0 note (Collins et al. 2004, NCAR/TN-464+STR, §4.8.4,
  www2.mmm.ucar.edu/wrf/site_linked_files/phys_refs/sw_lw/CAM.pdf) names the forms and the four intervals but **does not print
  the coefficients**; the CCM3 note (NCAR/TN-420) and the CAM 5 note could not be fetched (OpenSky bot check, CESM HTTP 401).
  No disagreement, so no stop; the missing note is question 48.
- **Form.** Each near-IR gas term (two-term: 1 term; star_bands: the near-IR terms) becomes three solver bands with the term's
  gas optics and the cloud optics of Slingo band 2, 3 or 4, weighted by the star's flux in that band (per RRTMG band for
  star_bands, `cloud_bands.rs`). Solver bands 3 → 7 (two-term), 10 → 22 (star_bands). The keys combine: the cloud split runs on
  whichever gas form is chosen.
- **Column tests first** (`cloud_bands_tests.rs`, 5 tests, pass): energy closure per column; no cloud gives the bitwise
  same fluxes as key off; weights sum to 1 per term; both keys alone and together; against RRTMG with the same cloud
  (`testdata/cloud_bands_rrtmg.json`, `tools/cloud_bands_columns.py`). rms of the cloud's change of reflected flux, W m⁻²:

  | Star | two-term combined | two-term separate | star_bands combined | star_bands separate |
  |---|---|---|---|---|
  | Sun | 20.90 | 4.68 | 20.95 | 2.64 |
  | 3400 K | 46.36 | 9.06 | 44.96 | 3.44 |
  | 2600 K | 46.59 | 5.43 | 52.29 | 4.62 |
- Code review: no findings. `scripts/check` OK. `scripts/regress --against prs-37-40-to-main --threads "1 4"`: **PASS**, all
  cases byte-identical at 1 and 4 threads (key off bitwise).

### Step 3, ruling 3: one more star_bands fit round (failed; present table kept)
Pass rule stated in `docs/tuning.md` before the fit: Sun reflected rms ≤ 4.52 W m⁻² (two-term's) with no other rms worse by
> 1.0. Five fits (weights 1, 2, 4 on the Sun's reflected flux, old and fine grid): best Sun reflected 5.90 (weight 4), with the
Sun's surface rms 3.52 → 5.47. **Failed**; the table of 2026-12-16 stays. About 4 W m⁻² of the bias is the 5772 K blackbody
against the Kurucz Sun of RRTMG (question 50). Full table in `docs/tuning.md`.

**Ruling 2's 2600 K check** (clear sky, RRTMG, 250–330 K; rule stated before: rms ≤ 10 W m⁻² per quantity), reflected /
surface / aloft rms: star_bands 1.33 / 3.58 / **10.96** (aloft 13.17 over 250–300 K, 3.70 over 310–330 K; worst 28.9);
two-term 12.33 / 56.68 / 41.96. 3000 K star_bands 1.45 / 3.67 / 8.55; 2500 K 1.32 / 3.60 / 11.71. 2600 K misses the aloft rule
by 1.0, far better than two-term; not refitted (question 49).

### Step 4: runs with the keys (records, not acceptance; frozen binary `out/q46/runs/toyclim_1ac1731`, 3–8 threads per run, ≤ 16 in total)
Cases `cases/bench/q46/` (header names the keys and the reason). Fields saved: `cl`, `cldwp`, `t`, `q`, climatology maps
`asr`, `asr_cs`, `olr`, `olr_cs`, `clt`, `clwvi`, `precip_conv`, `conv_active` (out/q46/runs/, not committed).

| Run | Window | Albedo | Clear-sky albedo | SW CRE W m⁻² | Net TOA | T_s K | Equilibrium |
|---|---|---|---|---|---|---|---|
| Hab 1 (ice 0.25), keys off (`out/q43/step4/hab1k_off`) | days 5490–7320 | 0.157 | 0.077 | −18.1 | −1.8 | 251.1 | noisy: half-windows 248.3–252.5 K, net TOA −3.1 to +0.8 |
| Hab 1, both keys | days 5490–7320 | 0.197 | 0.070 | −28.4 | −0.2 | 246.8 | near: last half-windows 247.0 / 246.7 K, net TOA +0.7 / −0.6 |
| Yang s1600, keys off | days 1080–1800 | 0.246 | 0.039 | −82.4 | +10.4 | 293.9 | **no**: warming 1.6 K per 360 d |
| Yang s1600, both keys | days 1080–1800 | 0.399 | 0.051 | −139.2 | −6.4 | 269.1 | **no**: T_s steady (269.0 / 269.2) but net TOA −5.6 / −6.7 |

Yang deep convection (global means over the window): `conv_active` 0.0048 with both keys against 0.0020 key off; convective
share of precipitation 0.299 against 0.295.

Earth T21, gate A, fixed SST, 2191.5 days, window 1822 days (`tools/scorecard.py`, earth_energy and earth_amip):

| Run | Albedo | SW CRE | Net TOA | T_s K | Precip mm/d | P5 earth_energy | earth_amip FAILs | min / model year* |
|---|---|---|---|---|---|---|---|---|
| keys off (`out/q43/step4/t21_off`) | 0.307 | −53.0 | +0.5 | 288.78 | 3.15 | PASS | 3 (zonal precip, NH snow, G) | 11.3 |
| star_bands only (`t21_on`) | 0.321 | −54.5 | −3.3 | 288.71 | 3.25 | PASS | 3 (zonal precip, subtropical min, NH snow) | 14.7 |
| cloud key only | 0.329 | **−60.5** | −5.7 | 288.52 | 3.40 | FAIL (SW CRE) | 5 (+ global precip, named regions) | 27.6 |
| both keys | **0.344** | **−62.3** | **−9.9** | 288.43 | 3.55 | FAIL (albedo, net TOA, SW CRE) | 6 (+ cost) | 34.4 |

*T21 at 4 threads with other runs on the machine: indicative only. The cloud key makes Earth's cloud brighter by 7.5 W m⁻²,
as the column tests predict (the P5 calibration absorbed the old dark cloud); expected, and the reason for the proposal.

### Step 5: proposal (no runs)
`docs/plans/q46-keys-default-proposal.md`: cloud knobs only (β, cap, critical RH, convective cover, LTS intercept,
low_thickness, r_e within the observed ranges), Earth P5 targets; repeat the P4/P5 gate, the slab pair, the P6b coupled
equilibrium and the regress references. Recommended plan about 50 h of runs in 2 sessions; cheaper plan β only, about 1 day.
Risks: precipitation correlation, T2m RMSE, cost at T42 (the P5 cost row may fail).

### Step 6, ruling 5: tree form column stage (`[vegetation] tree_form = "gdd_a11"`, default "brovkin1997")
Constants as fitted (full precision; c = 0.99999999997 at its bound 1), labelled an assumption in the module doc. Tests first
(`tree_form_tests.rs`): no trees at or below G_min 800 K d (pass); a cold-mean column with a warm summer (T̄ −17.15 °C, GDD₀
1234.7 K d, P 500 mm) grows trees, f = 0.9305 against 0 for the 1997 form (pass); Earth's land reproduces the fit (2622 cells,
rms 0.157939, means 0.485869 / 0.466868, agreement 0.94185; pass, ignored test with the Earth data); key parsing (pass).
`scripts/check` OK. `scripts/regress --against prs-37-40-to-main --threads "1 4"` (vegetation off): **PASS**, six cases byte-identical at 1 and 4 threads.

### Step 7, ruling 6: P10 G1a (`toyclim-terrain::history`)
Papers: Parsons & Sclater (1977) eqs. 18, 21, 22 transcribed (`docs/papers/g1a.md`); Christensen & Mooney (1995) abstract only.
Not read: Stein & Stein (1992), Turcotte & Schubert, an oceanic crust thickness source, so continental isostasy and sea level are
not built. Built: icosphere grid, rigid plates on Euler poles, cover rules (gaps get new ocean crust, converging overlaps
subduct), depth–age law, budget, save/restart, threads. Rows (`history/tests.rs`): depth–age law, areas, row 8 (rigid motion
full circle), row 9 (one owner per cell), row 12 (restart and threads bitwise) **pass**; **row 11 (ridge age and depth) NOT
MET**: 42 of 665 cells outside the tolerance (worst 2.06×), spurious young crust near λ ≈ −5.75°; the test is `#[ignore]` with
the tolerance unchanged (question 52). `scripts/check` OK. The TropoPlate save (Planet 3) holds only the game state, no exported
heightmap; the import record waits for the owner's generation.

### Checks
- Threads ≤ 16 at once, stated on each command, `set -o pipefail`.
- PRs: #42 (`p10-g1a`), #43 (`q47-tree-gdd`), #44 (`q46-cloud-nir-bands`), all based on main; each shows #41's commits until #41 is merged.
- `scripts/check` OK on all three branches; regress PASS on `q46-cloud-nir-bands` (key off) and PASS on `q47-tree-gdd` (vegetation off).
- No figure produced (tables only). `out/` and `out/papers` are not committed.
- The machine stood idle from about 03:00 to 07:15 and 07:46 to 10:00 between runs (session waiting), not a model issue.

### Not fetched, not read, not done
- No open NCAR note printing the shortwave cloud coefficients was obtained (question 48).
- Not read: Stein & Stein (1992), Turcotte & Schubert, an oceanic crust source; Christensen & Mooney (1995) beyond the abstract.
- Not done: the import record (no heightmap); G1a row 11; Earth recalibration (ruling 4); Yang to equilibrium (the cases are
  1800 days as in `cases/bench/yang2013`); the Sun's blackbody bias.

## 2026-12-16 — Owner decision on questions 48–52: the Sun's tabulated spectrum, cost, G1a cover rules, the TropoPlate import (branch `q50-solar-spectrum` and others, each based on main)

**Decision (owner, 2026-12-16, after PRs #41–#44), recorded:** (1) question 48 closed: the two papers are the check;
(2) question 49: star_bands used at 2600 K, the aloft row recorded **NOT MET** (10.96 against 10), no refit; (3) question 50:
a star may be given a tabulated spectrum, any star; without one it stays a blackbody, bitwise; the Sun from a published, cited
spectrum; an input, not a fit; pass rule fixed: with the table unchanged the Sun's reflected rms against RRTMG ≤ 4.52 W m⁻²,
surface and aloft rms ≤ 3.52 + 1.0 and 6.34 + 1.0; (4) question 51: the recommended plan approved in two parts, part A this
session (steps 3–5: cost, calibration, gate) with both keys and the solar spectrum, knobs water_ratio, water_max,
rh_crit_surface, rh_crit_upper, conv_coef, conv_max, lts_intercept within their ranges (low_thickness and r_e fixed, no
radiation constant), Earth targets; part B (coupled T42 rerun, default change) waits; (5) question 52: correct the cover rules,
row 11 and its tolerance stay; (6) the owner's TropoPlate export, never committed; (7) vegetation off; (8) at most 16 threads,
stated, with pipefail; long runs in a self-advancing queue.

### Step 1: state
PRs #41–#44 were open at the start. A local merge of all four onto main was clean (one automatic merge in
`docs/tuning.md`); the owner merged them during the session (`origin/main` 23ca9e8, the same tree). `scripts/check` on
fresh main: OK. Every branch of this session starts from that main.

### Step 2, ruling 3: tabulated star spectrum (`[star] spectrum`, absent by default)
- **Source (chosen before any comparison).** The full-spectrum TSIS-1 Hybrid Solar Reference Spectrum, 1 nm bins (LASP
  LISIRD dataset `tsis1_hsrs_binned_fs`, 0.1155–199.9995 µm, integral 1361.489 W m⁻²). Read: the NOAA Solar Irradiance CDR
  v3 C-ATBD (CDRP-ATBD-0612 Rev 3, 2024, §3.3.2: TSIS-1 HSRS is its reference spectrum I_ref) and the CDR use agreement (no
  restriction). **Not read** (publisher 403 to the fetch): Coddington et al. (2021), GRL 48, e2020GL091709; Coddington et
  al. (2023), Earth Space Sci. 10, e2022EA002637; Coddington et al. (2016) BAMS (NRLSSI2). ASTM E-490 / Wehrli: the host
  does not resolve here. `tools/solar_spectrum.py` rebins it (1 nm to 4 µm, 10 nm to 13 µm, 1 µm beyond; energy kept
  per bin) into `cases/data/spectra/sun_tsis1_hsrs.txt` (4972 bins, 144 KB, citation in the header).
- **Code.** `physics/radiation/spectrum.rs` (`Spectrum::Blackbody(T)` calls `planck` exactly as before; `Spectrum::Table`,
  linear within a bin), `io/spectrum.rs` (reader); the spectrum replaces T_eff in every shortwave weight that depends on the
  star: the two-term visible fraction, the star_bands band shares, the near-IR cloud-band shares (combined and separate),
  the albedo's visible fraction. Read at config load (a missing file is refused there); the offline column takes a
  `spectrum` key. The instellation is unchanged (luminosity and orbit); only the spectrum's shape is used.
- **Column tests first** (`spectrum_tests.rs`, 8 tests, all pass): blackbody bitwise; table arithmetic; a 1 nm table
  sampled from a 5772 K blackbody gives its RRTMG and Slingo band shares within 1e-4 (largest 4.2e-7); reader rules; the
  Sun's file against RRTMG_SW's own Kurucz band irradiances: Σ|Δshare| **0.0074** (5772 K blackbody 0.0813; flux below
  0.7 µm 0.4732 against 0.4882); energy closure 1e-6 for both gas forms × both cloud forms, clear and cloudy; config;
  rule 8 (from the code review, test first): a table must reach 0.2–12.195 µm and carry flux there.
- **Code review** (`/code-review`, one finding, fixed): a table not covering the shortwave was accepted and silently
  renormalised (or 0/0). Fixed by rule 8.
- **Checks:** `scripts/check` OK; `scripts/regress --against origin/main --threads "1 4"` (spectrum absent): **PASS**,
  six cases byte-identical at 1 and 4 threads.
- **The Sun's three errors** (`tools/sun_spectrum_check.py`: the model through `toyclim radiation`, star_bands table
  unchanged, the 108 reference columns, RRTMG_SW with the Kurucz Sun; `out/q50/sun_spectrum_check.json`):

  | Sun as | reflected rms | surface rms | aloft rms | means (reflected / surface / aloft) |
  |---|---|---|---|---|
  | 5772 K blackbody (present) | 7.42 | 3.52 | 6.34 | +6.80 / +1.66 / −5.22 |
  | TSIS-1 HSRS | **2.36** | **4.55** | **3.81** | +1.17 / +3.25 / −2.69 |
  | rule | ≤ 4.52 | ≤ 4.52 | ≤ 7.34 | |

  **FAIL on the surface row, 4.55 > 4.52.** The reflected and aloft errors fall by two thirds and two fifths; the surface
  error grows because the table's near-IR terms were fitted to the blackbody's band weights. No refit and no other spectrum
  tried (an input, chosen first). **As ruled, steps 4 and 5 (Earth calibration with both keys, the gate) are stopped**, and
  step 6 (Hab 1 and Yang with the chosen set) with them. Question 53.

### Step 3: cost (idle machine, 8 threads, `toyclim bench`, one run at a time; `out/q50/cost/`)
Cases: gate A at T21 (120 days) and T42 (60 days), keys off / `sw_form = "star_bands"` / `cloud_nir_bands = "separate"`
/ both (`out/q50/cost/cases/`), binary of b150feb's parent (before the waste removal below).

| keys | T21 ms/step | T42 ms/step | T42 min per model year | radiation share of physics (T42) |
|---|---|---|---|---|
| off | 13.17 | 51.20 | **29.9** | 47.5 % |
| star_bands | 18.21 | 68.88 | 40.3 | 67.2 % |
| cloud bands | 16.10 | 60.38 | 35.3 | 60.4 % |
| both | 25.33 | 97.15 | **56.8** | 79.2 % |

The earlier observation (cloud key alone slower than star_bands alone) does not hold on an idle machine: the cloud key
(7 bands) costs less than star_bands (10), as the band counts say; it was the shared load. The P5 cost row (≤ 30 min per
model year at T42, 8 threads) is met with the keys off (29.9) and failed by every key.

**Profile.** `perf` is not permitted on this machine (`perf_event_paranoid` 4; raising it needs root) and valgrind is not
installed, so the shortwave was profiled by a timing test (`offline.rs`, `sw_cost_profile`, ignored; single thread, idle
machine, the 8 cloudy fixture columns of 26 levels, µs per column call):

| form | SW bands | cloud optics | cloudy day | clear day | night (LW) | SW of a cloudy day | SW per band |
|---|---|---|---|---|---|---|---|
| two-term combined | 3 | 0.37 | 9.47 | 7.40 | 3.01 | 6.46 | 2.2 |
| star_bands combined | 10 | 1.03 | 24.43 | 18.71 | 3.66 | 20.77 | 2.1 |
| two-term separate | 7 | 0.57 | 17.93 | 13.69 | 3.23 | 14.69 | 2.1 |
| star_bands separate | 22 | 1.77 | 47.48 | 36.02 | 3.84 | 43.64 | 2.0 |

The shortwave is linear in the solver bands (about 2 µs per band in a cloudy column, of which the clear column is two
thirds); the cloud optics are small. **Waste found:** with the cloud bands separate, the three near-IR cloud bands of one
gas term carry bitwise the same gas optics, yet their clear-sky layers and, in the clear column, their whole adding
solution were computed three times (12 of 22 bands with both keys, 4 of 7 with the cloud key alone). **Removed** (solver:
clear layers copied for a band whose gas optics equal the previous band's; the clear-column solution per unit flux reused
for a band with the same layers and albedo). **Bitwise:** `toyclim radiation` on 24 columns (cloudy, clear, 3000 K) for all
four key combinations: identical output; a 2-day T21 run with both keys, old against new binary: identical (469 files).
Speed (old and new test binaries alternated three times, single thread, under the records' load, so absolute times are about 1.7 × the idle ones; `out/q50/cost/sw_profile_old_new3.txt`), µs per cloudy-day column call: both keys 82.4 → 56.6 (**−31 %**), cloud key alone 32.1 → 23.1 (−28 %); the combined forms unchanged within the noise (star_bands 42.9 → 43.2, two-term 17.5 → 17.7). A first version that kept the unit profile for every band slowed the combined forms by 3–6 %; it was revised before the commit. The idle `toyclim bench` of the code after the waste removal was not run in this session (the Earth retuning runs took the machine); it is measured under question 56, step 7.

**Hours of parts A and B restated** (measured, idle, 8 threads, before the waste removal; both keys at T42 56.8 min per
model year, at T21 11.1): part A: the offline screen on one T42 year about 2.5 h; five candidates of 1 + 2 T42 years, 2.8 h
each, two at a time, about 8.5 h; the gate (6 T42 years) 5.7 h with the 400/800 ppm slab pair at T21 (30 years each, 5.6 h)
beside it: **about 17 h of wall time** (the proposal's estimate: about 22 h), under the 60 h limit. Part B: the P6b coupled
Earth at T42 to equilibrium (50 years; the coupled chain ran 5.5–6.5 h per 10 years with the keys off, 1.2 × the uncoupled
cost): about 68 min per model year with both keys, **about 57 h** in segments under 24 h (the proposal: 28 h).

### Step 7, ruling 5: the G1a cover rules (question 52); not met, stopped after the fix round
Row 11 before: 42 of 665 cells over the tolerance, worst 2.06×. **Diagnosis** (maps of owner and age along the ridge):
new crust is made only where a whole world cell is a gap, in the one plate cell nearest its centre. A plate cell that crosses
the ridge while the other plate's sample still owns the world cell there is never claimed; cells later open inside the plate
as young crust (age 0.5–1 Myr at 10 Myr from the ridge), and the gap-fill's previous-owner rule lets plate 0 build crust west of
the axis, so the ridge drifts about 2 cells west by 25 Myr.
Measured variants (one fix round, then stopped as the decision says):

| variant | row 11 cells over / worst | row 9 | rows 8, 12 |
|---|---|---|---|
| present rules | 42 / 2.06× | pass | pass |
| holes closed by copying a neighbour's crust (gap with one plate around) | 121 / 44× (old crust copied into the opening gap) | — | — |
| the same, holes only when fully enclosed | 42 / 2.06× (no hole is enclosed) | — | — |
| **accretion per plate cell** (an unowned cell at a plate's edge whose position no other plate covers, and where no nearby plate approaches, joins as age-0 crust) + convergence judged by the local centres of each plate's owned cells | **26 / 1.65×**; equator clean, ridge stays at 0° | **FAIL**: 6 cells without owner at step 21 (rules hit the 16-round cap) | pass |
| the last + "nearer plate" condition | 102 / 2.06× | — | — |

Nothing is merged; the present rules stay (row 11 `#[ignore]`, tolerance unchanged). The best variant is kept as
`docs/plans/q52-cover-rules-attempt.patch` (122 lines) with this table. Question 54.
**Continental isostasy and sea level: built** (branch `q50-g1a-isostasy`, PR #45; tests first), from the papers the owner
supplied during the session (White et al. 1992, Christensen & Mooney 1995 in full, Stein & Stein 1992; transcribed in
`docs/papers/g1a.md`). Airy balance of a continental column against a reference ocean column (hydrostatics; Turcotte &
Schubert not read): oceanic crust 7.1 km (White et al.; it replaces the 7000 m placeholder) of 2800 kg m⁻³, continental
crust 2830 kg m⁻³, mantle 3330, water 1000. **My assumption, stated:** the reference column is old sea floor at 6400 m (the
Parsons & Sclater asymptote); against the 2500 m ridge the same crust would stand 2.7 km higher. Then 41.1 km of crust (the
mean of Christensen & Mooney) stands **563 m** above the datum (Earth's mean land height in ETOPO5: 834 m; recorded, not
fitted). Sea level: the ocean volume is a conserved world parameter (by default what the first moment holds, sea level 0
there), solved exactly at each moment. Tests: the balance to 1e-6; the volume held to 1e-9 over 50 steps (sea level after
100 Myr −620 m, land 0.074); young sea floor floods the continents (sea level +2480 m, no land); **row 2, the land
fraction at the final moment within 0.01: met** (targets 0.1 / 0.3 / 0.5 give 0.108 / 0.303 / 0.502). Rows 8, 9, 12 still
pass; `scripts/check` OK. G1b (collision, rifting) not started.

### Step 8: the TropoPlate heightmap
- Found as `out/papers/tropoplate_export.png` (the owner's note: the only png there; not in `out/import/`) with the sidecar
  `tropoplate_export.txt`: 16-bit greyscale, 8192 × 4096, equirectangular, row 0 at 90° N, column 0 at 180° W,
  **km = v / 65535 × 20 − 11**, **sea level 0 km** (TropoPlate conserves it). So **metres per unit = 20000 / 65535 =
  0.30518 m**, offset −11000 m; nothing to ask. 328 pixels sit at the 9 km ceiling (the sidecar's true maximum is
  10.169 km); minimum −8788 m.
- Converted to `out/import/tropoplate_export_m.npy` (float32 metres) and imported: `toyclim world import
  out/import/tropoplate_export_m.npy --name tropoplate --lon0 -180 --template
  cases/bench/p6/earth_slab/earth_slab50_t21_s1.toml` → `worlds/tropoplate/` (not committed). Land fraction **0.389**,
  mean land height 799 m, mean ocean depth 3751 m; on the model grids land 0.388 (T21) and 0.389 (T42), highest cell
  3403 m (T21) and 4443 m (T42).
- **Figure** `docs/figures/P10/tropoplate_import.png`, opened: top, the export as imported (−180° to 180°) with the 0 m
  coastline; bottom, the same at T21 and T42 (orography of cells with any land, the land-fraction 0.5 line). Checked
  against a labelling of land and ocean regions of the heightmap: **one land mass of 0.376 of the sphere** (97 % of the
  land), a northern continent across all longitudes north of about 30° N, highest (6–9 km) between 150° W and 60° W at
  45–75° N, joined in the west (70–30° W) to a southern part reaching 58° S between 60° W and 70° E, and in the east to a
  peninsula at 100–130° E reaching 10° S; between them an **inner sea** (30° W–95° E, 25° S–60° N, 2–6 km deep, island
  chains) open to the world ocean only between about 70° E and 100° E (with an island at 69–79° E on the equator); a
  separate continent at 140–175° E, 17–48° S (1 % of the sphere) and small islands; an open ocean over the western
  hemisphere south of 30° N with a ridge. On the model grids the 0.5 line follows the coastline at both truncations;
  islands appear as scattered partial-land cells, more of them at T21. **For the owner to check** (orientation, sea
  level, height scale).

### Step 8, continued: the P10 §7 records (TropoPlate and the test world)
Queue `out/q50/queue3.sh` (binary dbf3efa, 7 threads per run, 14 in total), the P6 Earth slab cases at T21 (gate A settings, 50 m slab, no
q-flux, 400 ppm, sea ice on, from the jw06 start) with only `[surface] geography` changed, 10-year segments until the 10-year
equilibrium test passes (`tools/equilibrium.py`). Cases `cases/bench/q50/records/` (the TropoPlate cases stay local, as the world does).

| T21, 50 m slab | equilibrated at | T_s trend / TOA − residual | T_s global (land / ocean) K | P mm/day (land / ocean) | cloud | albedo | net TOA | sea ice (ocean) | Courant max |
|---|---|---|---|---|---|---|---|---|---|
| TropoPlate (land 0.388, mean land height 741 m) | year 40 | +0.0165 K/yr / +0.033 W m⁻² | 288.43 (280.21 / 293.65) | 3.00 (2.43 / 3.37) | 0.661 | 0.310 | −0.20 | 0.018 | 0.505 |
| test world (land 0.300, 670 m) | year 50 | −0.0089 / +0.044 | 289.72 (286.17 / 291.24) | 3.10 (2.78 / 3.24) | 0.683 | 0.308 | −0.04 | 0.052 | 0.505 |

Wall time 1.6–2.3 h per 10-year segment, the two worlds side by side. No abort, no step above Courant 1.0.

**T42 year** (`tools/restart_regrid.py`: the T21 restart of year 40 carried to T42, spectral coefficients copied, ln p_s moved
hydrostatically onto the T42 orography, humidity and surface fields interpolated; mean p_s 96578.5 → 96617.0 Pa with the mass
target kept; T42 orography differs by 170 m rms, 2033 m at most): 365.25 days in 2626 s at 6 threads. Year 41 at T42: T_s 287.93
(land 279.05 / ocean 293.57) K, P 3.20 (2.49 / 3.64) mm/day, cloud 0.645, albedo 0.299, net TOA −1.44 W m⁻² (one year after
the change of resolution, not an equilibrium), sea ice 0.015; spectral Courant max 0.781, no step above 1.0, fixer ≤ 4.1e-4.

Figures (kept local with the world: they show the TropoPlate map; opened):
- `docs/figures/P10/records_t21.png`: TropoPlate and the test world at T21. Both have a tropical plateau near 301 K. TropoPlate's
  northern continent is far colder (down to about 232 K over its 6–9 km highlands at 60–70° N, 260–300° E; North Pole zonal
  mean 243 K against 249 K). Rain peaks just south of the equator (6.3 against 5.9 mm/day), with storm-track maxima near ±45°;
  the interior of the northern continent is dry.
- `docs/figures/P10/records_t42.png`: TropoPlate at T21 (years 30–40) and T42 (year 41). The zonal-mean T_s agrees within
  about 1–2 K (T42 slightly colder at 35–60° N); at T42 the rain belts are sharper (ITCZ 8.3 against 6.3 mm/day, southern
  storm track 4.6 against 3.6). Nothing implausible seen.

Measured: the table. Expected only: nothing. Not done: the T42 year is one year, not an equilibrium; no Köppen map.

## 2026-12-16/17 — Owner decision on questions 53–55: the Earth retuning with both keys, checkpoints 1 and 2 (branch `q53-retune`)

**Decision (owner, 2026-12-16, after PRs #45 and #46), recorded:** (1) question 53: the Sun's surface row recorded **NOT MET**
(4.55 against 4.52), the limit stays, no longer a stop; (2) question 54: G1a row 11 recorded **NOT MET**, the patch kept, no
more cover-rule work and no G1b this session; (3) question 55: the slower model accepted, the cost row stays as written and is
recorded **NOT MET** with the keys on; (4) Earth retuned with both keys and the TSIS-1 Sun, the seven cloud knobs within their
ranges, every radiation constant fixed, Earth targets only; (5) the coupled T42 rerun waits; (6) no default changes; at most 12
threads. **Answer to checkpoint 1 (2026-12-16):** the rule accepted with N1, the offline precipitation estimate, path N as the
reference, the noise rule and one second round (`docs/tuning.md`, "Earth retuning with both shortwave keys: the rule").

### Done
- The rule in `docs/tuning.md` before any screen (commits 8e82100, 7840c63); cases from path N with the Courant abort on
  (`cases/bench/q53/`); the gate case `t42_gate.toml` prepared, not run, with monthly `mrro`, `u850`, `v850`, `t850` (2-day T42
  check with and without the four maps: the 465 shared files identical).
- `tools/q53_screen.py` (b4dd4c7): the offline cloud screen with both keys and the spectrum, P_est, D_SW global and 20° S–20° N,
  H1/H2/N1 and the candidate choice. One trap fixed: path N's case sets no cloud knobs, so the screen takes the present values
  from the code (the P5 tool fell back to pre-freeze values).
- T42 runs of 1 + 2 years at 6 threads each, side by side (binary `out/q53/BINARY`): the **baseline** (both keys, TSIS-1, present
  knobs, `out/q53/t42_base_both`) and the **present default** (path N, `out/q53/t42_default`). Both healthy: spectral Courant max
  0.815 / 0.777, no step above 1.0, fixer ≤ 1.1e-4.

### Measured (years 2–3)
| | default (path N) | baseline (both keys) |
|---|---|---|
| P5 rows passed (cost row NOT MET in both: 52.0 and 80.8 min/yr, 6 threads, shared machine) | **17 / 19** | **16 / 19** |
| global precipitation (row 2.4–3.4 mm/day) | 3.35 | **3.64 (fails)** |
| albedo / OLR / net TOA [W m⁻²] | 0.296 / 240.4 / −0.64 | 0.315 / 239.2 / −6.14 (passes ±8, fails N1) |
| SW / LW CRE; cloud cover | −48.7 / 24.4; 0.666 | −55.4 / 24.5; 0.664 |
| J (E1…E8) | 17.79 (1.54, 2.08, 0.82, 0.93, 0.40, 3.00, 0.65, 0) | 23.55 (2.04, 2.78, 0.75, 0.91, 0.37, 3.13, 0.58, 0) |
| C_SW / D_SW / C_LW / D_LW against CERES [W m⁻²] | +1.73 / −3.29 / +1.33 / −1.33 | +1.75 / **−10.02** (fails H2) / +2.48 / −1.28 |
| monsoon / Köppen / land T2m RMSE | 15.80 / 0.738 / 2.43 K | 12.31 / 0.715 / 2.40 K |

The other P5 rows pass in both (NH snow fails in both: 30.8 / 29.3). Atmospheric energy budget, baseline − default (diagnostics
rows, years 2–3): latent heat +8.16, sensible heat +0.27, atmospheric radiative cooling **+8.81**, ASR −6.76, SW down at the
surface +5.66 W m⁻²; (ΔQ − ΔSH)/28.9 = +0.296 mm/day against the measured +0.298 (`out/q53/score/atm_budget.txt`).

**The screen** (37 snapshots of the baseline's year 2, 1028 sets): own set against the online run, albedo +0.003, SW CRE −1.3, LW
CRE −0.2 W m⁻² (rule 0.005 / 2 / 2: passes). **15 sets have P_est ≤ 3.4 mm/day, none is eligible**: all 15 fail albedo, net TOA,
SW CRE and H2 (SW CRE −61 to −76, albedo 0.33–0.38, net TOA −9 to −21); the 149 sets that pass the energy rows, H2 and the shape
test all have P_est ≥ 3.45. **Stopped before the candidate runs, by the rule** (section 8: no set eligible).

**Cause, clear sky** (`out/q53/score/clear_sw_vs_rrtmg.txt`, the 108 reference columns, T_s 250–300 K, model − RRTMG, reflected /
surface down / absorbed above 500 hPa): two-term with the blackbody Sun +1.61 / −0.72 / 0.00; star_bands with TSIS-1 +2.21 /
**+4.81** / −2.44 W m⁻². The keyed gas table lets too much sunlight through the atmosphere; the clouds could hide it only by
over-reflecting, which H2 forbids. Question 56.

### Not done
Candidates, the gate and the slab pair (stopped by the rule); the idle cost benchmark after the waste removal; the code review and
PRs of this branch (next session, question 56 step 1).

## 2026-12-16 — Owner task: repair the viewer (branch `viewer-repair`, worktree `tcm-wt-viewer`, based on main)

**Task (owner, 2026-12-16):** with plain `./run` text overlapped on the left and the maps said no data was available from
the live model. Asked for: exactly one left panel in every situation, a start page, greyed maps with reasons, a left panel
that stays inside the window and scrolls. Changed: `godot/`, `crates/toyclim-godot`, `scripts/viewer_check`, the README
viewer section. No change to `toyclim-core`, a default or SPEC.md was needed. At most 2 threads per command.

### Step 1: the faults reproduced (measured)
The owner's reading of the cause is confirmed: the default case williamson6 (shallow water, no `tas`) never reached
`_set_explorer()`, so the explorer panel (built visible at (8, 8)) and the expert panel (also at (8, 8)) were both shown.
Two more causes: Tab entered the explorer for any case with fields, williamson6 too, where every map but the planet said
"not available from the live model" over the stale picture; and neither panel had a height limit (explorer 873 px, expert
1746 px with the testworld diagnostics), so text ran off the bottom of a 900 px window.

### Step 2: the check (fails before the fix)
`godot/ui_check.gd`, run by `scripts/viewer_check <run> [runs folder]`: after start, Tab, Tab again, a change of case and
Tab, at 1600 × 900 and 1280 × 720, for plain start, williamson6, `worlds/testworld_t21` and a saved run. Checked: exactly one
left panel; no wider than 318 px (the start page: half the window); inside the window; scrolls when its content is taller;
overlaps no other control; in the explorer every map draws or is greyed out with its reason shown; a live model at day 0
says so, and stops saying so once it has stepped; the start page lists runs and cases. Before the fix: 24 failures (plain 6,
williamson6 6, testworld 8, saved run 4). The width check was added later and was seen to fail (expert panel 483 px) with
its fix taken out.

### Steps 3–6: the fix
- `main.gd`: one mode switch (start, explorer, expert). Each left panel is a ScrollContainer from the top to the bottom
  of the window, 318 px wide; map and timeline start at 334 px. Tab switches explorer and expert only for cases with
  `tas`, else a message; for a saved run it toggles the raw variables as before. A change of case keeps Expert.
- Start page (`start_page.gd`; Rust class `ViewerCatalog` in `crates/toyclim-godot/src/catalog.rs`): the saved runs under
  `--runs-dir=` (default `out/`) whose climatology holds a map variable or that have `tas` snapshots, with name, grid
  (T, L), length (last `time_s` of `diagnostics.csv`, else the configured length marked `*`) and contents; a name filter;
  the live cases with maps (primitive model with a `[surface]` block); a button to Expert, which still reaches every case.
  Every panel has a "Start page" button.
- Greyed maps: reasons in plain words in `maps.json` (`missing_run`, `missing_live`). Availability comes from the new
  `ClimateArchive.any_available` / `any_flow` or the live field list. A map that was asked for but is not available
  falls back to the first available map, with a note above the globe. A live model at day 0 says above the map that
  rainfall, clouds, humidity and winds stay empty until it has run (Space); Expert says so for an all-zero field at step 0.

### Step 7: measured
- `scripts/viewer_check out/p9/t42_explorer`: OK, 257 checks passed, 0 failed. `scripts/viewer_check out/q39b/hab1_3d`
  (tidally locked, trappist-1e): OK, 0 failed. Greyed for Hab 1: humidity, ocean drift, climate classes, relief. Greyed
  for live testworld: ocean drift and climate classes (they need a saved run), cloud cover (no clouds). Greyed for T42: none.
- Start page on the main `out/`: 1030 runs listed, 149 run folders hidden (nothing the explorer can show), 137 live cases;
  scan 330–410 ms.
- Screenshots of the viewer (not of model output; opened and described in the session report, not committed): start page
  at both sizes, T42 explorer at both sizes, Hab 1 planet and temperature, testworld at day 0 and day 9.3, testworld Expert
  at 1280 × 720, williamson6 Expert.

### Checks
- `scripts/check` OK (2 threads). Catalog tests `runs_are_found_and_described` and `cases_of_the_repository` pass.

### Other faults seen, not fixed (the owner asked for a list only)
- The start page lists every run alphabetically (1030); the P9 runs sit deep in the list (question 80).
- "reduced to sea level" is offered for an aquaplanet run (Hab 1), where it does nothing.
- In Expert, the flat map is drawn under the left panel (no left offset), as before.

## 2026-12-17 — Owner decision on question 56: the star_bands refit failed its rule; stopped (branch `q53-retune`, PR #58)

**Stopped by the order's stop rule: the refit misses its pass rule. No second refit, no relaxed rule; the present table
stays. Steps 3–5 and 7 not done. Nothing is running.**

### Step 1
- The work of questions 48–55 committed in pieces (069c2ae progress 48–52, 259b488 closed 48–50, 68a76a7 P10 records tool and
  test-world cases, a67e16b `restart_regrid.py`, 39b2360 progress 53–55 and question 56). Not committed: `scratchpad/`, the
  TropoPlate cases and `docs/figures/P10/`. origin/main merged (7ffb666; one conflict in this file, both sides kept).
- `/code-review` (medium) on the branch: two findings, both in `tools/q53_screen.py`, both fixed (fe481a6).
  - The screen ran a fixed, untracked binary (`out/q53/toyclim`), so a screen "with the new table" could silently use the
    old one. The binary is now a required `--exe`, and its SHA-256 goes into the output.
  - When fewer than three sets met N1, the two extra picks could come from sets failing N1, against section 6 of the rule.
    They now come from the N1 sets only.
- PR: one, #58 (`q53-retune` → main). It carries the P10 records commits too. A separate records PR was planned, but a branch
  named `q50-records` already exists, unpushed, in the worktree `tcm-wt-q50-records` with other commits, and was left alone.

### Step 2: the refit (`tools/fit_sw_star_bands.py q56`)
- The pass rule, columns, candidates and choice were committed before the fit (2e46c34; `docs/tuning.md`, "star_bands refit,
  question 56"). Real columns: 150 clear-sky columns of `out/q53/t42_default` year 2 (fit; T_s 222–313 K, p_s 515–1039 hPa)
  and 150 of year 3 (held out; T_s 232–305 K), each with a random snapshot, row, longitude and hour angle, μ ≥ 0.1.
  RRTMG_SW per band took 1 min 51 s on 6 processes (`out/q56/real_per_band.npz`). The fit itself took about 2 minutes.
- 480 candidates: 200 visible, now with dry absorption {0, 0.01, 0.05, 0.4} and Rayleigh 0.01–4; 280 near-IR, with k_wv up to
  30 and dry up to 40. The full NNLS used 91 of them. The emulator (weights × single-term model runs) agrees with the model to
  9e-13 W m⁻² for the Sun and 6e-6 for the red stars.
- **Result: no table of ≤ 14 terms passes.** Largest value / limit over the rule's rows: 1.278 at 14 terms, 1.300 at 13,
  1.318 at 12; 1.100 at 17 terms (the best on the path, over the cap); 1.501 for the full 91-term set. Rows [W m⁻²],
  reflected / surface / absorbed above 500 hPa:

| Rows | limit | present table (10) | 14 terms | 12 terms |
|---|---|---|---|---|
| Sun (TSIS-1) adiabats rms | 2.5 | 2.50 / 4.07 / 3.66 | 1.81 / 1.31 / 2.19 | 1.99 / 1.24 / 2.23 |
| Sun adiabats mean | ±1.5 | +1.40 / +2.62 / −2.49 | +0.72 / −0.38 / −0.66 | +0.75 / +0.08 / −0.43 |
| Sun held-out real rms | 2.5 | 3.74 / 7.07 / 3.49 | **3.15** / 1.90 / 2.40 | **3.29** / 2.09 / 1.51 |
| Sun held-out real mean | ±1.5 | +3.32 / +6.32 / −2.68 | **+1.92** / +0.93 / −1.38 | **+1.93** / +1.34 / −0.79 |
| Sun fit-year real rms (not a rule row) | — | 3.19 / 6.29 / 2.84 | 2.50 / 1.68 / 1.86 | 2.61 / 1.91 / 1.23 |
| 3400 K, 310–330 K rms | present | 1.41 / 1.72 / 3.60 | 0.89 / 1.24 / 2.52 | 0.98 / 1.08 / **3.84** |
| 3000 K, 310–330 K rms | present | 1.25 / 1.54 / 3.75 | 0.75 / 1.45 / 2.34 | 0.88 / 1.18 / **3.99** |
| 2600 K, 310–330 K rms | present | 1.01 / 1.59 / 3.70 | 0.54 / **1.70** / 2.23 | 0.72 / 1.33 / **3.80** |
| 2600 K, 250–300 K rms | present | 1.47 / 4.23 / 13.17 | 0.92 / 3.07 / 4.56 | 1.44 / 3.20 / 6.31 |

  The 3400 K and 3000 K rows at 250–300 K pass at 12 and 14 terms.
- **Why the held-out rows fail** (diagnosis, nothing fitted; `out/q56/diag_held.txt`): the Sun's reflected error is
  proportional to the incident flux (correlation +0.98 fit, +0.99 held out), an over-reflection of a fixed fraction under high
  sun. It sits over dark surfaces: ocean +1.91 (fit year) / +2.86 (held out), land +1.10 / +2.02, ice and snow −0.47 / −0.53
  W m⁻². The held-out year samples more high-sun columns than the fit year.
- **PR #55's claims checked against this.** (i) Too few candidate terms: confirmed for the adiabats. With wider candidates
  every Sun row on the adiabats passes at 12–14 terms, where the present table misses most of them. (ii) Its 12-term
  real-column rms 1.63 / 1.85 / 1.32: not reproduced for the reflected flux (here 2.61 on the fit year, 3.29 held out). Its
  Sun was Kurucz and its fit and check columns came from one sample with ocean-like albedos; here the Sun is TSIS-1, the check is
  another year, and the albedos include ice and snow. (iii) Red-star aloft at 12 / 14 terms 3.76–4.27 / 1.95–2.00: here
  3.80–3.99 / 2.23–2.52, close. (iv) The cloudy-column absorption (+15.4 W m⁻² against RRTMG) and the rain estimates (−0.10
  mm/day refit, −0.13 aerosol): **not checked** (step 3 needs a new table).
- Table not written; `star_bands_table.rs`, its doc comment and the test fixture are unchanged, so no new column tests were
  needed. The default is untouched (no Rust change on this branch in this session).

### Step 6: near-surface winds and stress in the gate case
- `cases/bench/q53/t42_gate.toml` now saves monthly and mean `uas`, `vas`, `tauu`, `tauv` (the output code already could:
  read-only sampling of the boundary-layer diagnostics). A 2-day T42 run with and without them, 8 threads each: the 510 shared
  files are byte-identical apart from the map-name lists in three JSON headers (state, restart and fields identical). 2-day
  global means: uas +1.45, vas −0.12 m s⁻¹, tauu +0.024, tauv −0.004 N m⁻². No later coupled case exists yet in `cases/bench/q53/`;
  the four maps are to be added when it is built.

### Not done
Steps 3 (cloudy columns, prediction, the RRTMG comparison), 4 (screen with and without MACv2), 5 (T42 runs) and 7 (cost of a
new table): all need a new table, and the stop rule stops them. The idle bench after the waste removal (question 55) is
still not run.

## 2026-12-17 — Owner decision on question 56, second ruling: the corrected fit, the screen, checkpoint 3 (branch `q53-retune`, PR #58)

**Running at checkpoint 3:** the T42 queue of step 5 (`out/q56/queue_runs.sh`, two lanes of 4 threads = 8): the new baseline
and the four candidates, 1 + 2 years each, about 7.3 h a run; started 11:31, expected to end about 09:30 on 2026-12-18.

### Step 1: the rulings before the fit
Rulings 1–4 in `docs/tuning.md` (6e2bdde), with the details the prototype of PR #59 left open: M = (Σ r⁸)^(1/8) over every rule
ratio on the fit columns; replacement by any of the 480 candidates, to convergence, no time limit, at every size ≤ 14. New
held-out columns: 150 of year 2 (seed 5602) and 150 of year 3 (seed 5603), none in a (snapshot, row, longitude) cell of the fit
group (checked: 0 shared), RRTMG per band 1 min (6 processes).

### PR #59 checked
Its two causes hold: the first fit weighted residuals per unit flux, and pure elimination cannot replace a term (here: 14 terms
M 1.306 → 0.999 by replacement). Its 100 s limit on the replacement and its swaps inside the elimination are not used.
Its tables are not used: the fit was run here from the rulings.

### Step 2: the corrected fit — **passes, 12 terms**
`tools/fit_sw_star_bands.py q56 fit2 --write` (log `out/q56/fit2.log`). Largest rule ratio after replacement: 14 terms 0.892,
13 0.871, **12 0.997**, 11 1.076, 10 1.212, 9 1.368, 8 2.15, … 3 13.3. Rows of the 12-term table [W m⁻², reflected / surface /
aloft]:

| Rows | limit | 12 terms |
|---|---|---|
| Sun (TSIS-1), adiabats rms / mean | 2.5 / ±1.5 | 1.81 / 2.05 / 2.02; −0.73 / −0.52 / −0.13 |
| Sun, held-out year 2 rms / mean | 2.5 / ±1.5 | 1.80 / 2.38 / 1.78; −0.02 / +0.92 / +0.88 |
| Sun, held-out year 3 rms / mean | 2.5 / ±1.5 | 1.73 / 2.44 / 1.83; +0.11 / **+1.49** / +0.71 |
| 3400 K, 250–300 / 310–330 K rms | 1.70 / 4.54 / 7.99; 1.41 / 1.72 / 3.60 | 0.95 / 2.55 / 4.29; 0.56 / 1.20 / 3.07 |
| 3000 K | 1.54 / 4.36 / 10.13; 1.25 / 1.54 / 3.75 | 0.98 / 3.05 / 5.56; 0.44 / 1.10 / 2.84 |
| 2600 K | 1.47 / 4.23 / 13.17; 1.01 / 1.59 / 3.70 | 1.04 / 3.60 / 7.42; 0.56 / 1.28 / 2.59 |

The tightest row is the Sun's surface mean on year 3 (+1.49, limit 1.5). Written: `star_bands_table.rs` (12 terms, 5 visible),
the fixture (108 adiabats + 300 held-out columns, 0.42 MB) and the test `star_bands_against_rrtmg`, which now checks the
whole rule through the model (it passes). Energy closure now also under the TSIS-1 spectrum (passes, 1e-6 W m⁻²). Emulator
against the model ≤ 1.4e-12 W m⁻² (Sun). Default bitwise: a 2-day T42 run of `t42_default` with the old and the new binary,
466 data files identical. `/code-review` (medium): one finding (`--extra-knobs` cancelled without `--ref-exe`), fixed.
`scripts/check` OK; the check of PR #58 on GitHub green (see below).

### PR #58 check repaired (owner's message)
`catalog::tests::cases_of_the_repository` failed after the merge of #56: the two q53 cases name `[star] spectrum` relative to
the repository root, and the config reader opens it while parsing. Fix in the viewer (`inputs::read_case`): a relative
spectrum path is found by #56's rule for the other inputs before parsing, replaced only if the working folder does not hold
it (a run from the root reads the file exactly as before). The test names each case that does not parse. 46 lines.

### Step 3: the same cloudy columns, three radiations, RRTMG (`tools/q56_allsky.py`, `out/q56/allsky/allsky.json`)
19 snapshots of the baseline run's year 2, 17 888 sunlit columns (8 889 open ocean), the screen's own cloud diagnosis for the
present knobs. Global means [W m⁻², absorbed at the top / surface / atmosphere]:

| | all-sky | clear-sky |
|---|---|---|
| default (two-term, blackbody) | 239.51 / 159.26 / 80.25 | 289.71 / 226.46 / 63.25 |
| present table | 231.96 / 163.36 / 68.59 | 289.21 / 227.02 / 62.19 |
| new table | 233.54 / 161.78 / **71.76** | 290.31 / 225.18 / 65.13 |
| new + MACv2 (information) | 232.13 / 156.61 / 75.52 | 286.92 / 217.65 / 69.27 |

Open ocean, ozone off in both, minus RRTMG with the same clouds (RRTMG all-sky 255.43 / 188.59 / 66.85): default +5.18 / −3.59
/ **+8.76**; present −2.50 / +0.80 / **−3.30**; new −0.88 / −1.10 / **+0.21**; new + aerosol −2.99 / −7.04 / +4.06.
Clear-sky: default −3.81, present −4.61, new −1.51 in the atmosphere. PR #55's +15.4 (default) and −7.9 (present) are not
reproduced; here the columns are the screen's cloud diagnosis and RRTMG has the TSIS-1 Sun.

**Prediction for the new baseline** (clouds and temperatures held): atmosphere +3.17 W m⁻² → rain **−0.110 mm/day**, net TOA
**+1.59**. The screen's correction on its own 37 snapshots: +3.163 → −0.109 mm/day, all-sky reflected −1.581. So the baseline
is predicted at **P 3.53 mm/day** (3.64 − 0.11) and **net TOA −4.56 W m⁻²** (−6.14 + 1.58). PR #59 expected +3.4 to +3.6
and −0.12.

### Step 4: the screen with the new table, and with MACv2 (`out/q56/screen_new*.json`)
**How the rain estimate is corrected for the gas table** (`q53_screen.py --ref-exe`, `table_correction`): the sets are radiated
with the new binary, set 0 (the run's own knobs) and a clear-sky copy with the run's binary. Every difference is then set k
(new) minus the run's own radiation, so ΔQ, and with it P_est = P_run + ΔQ/28.9, contains the table's change of the atmosphere's
cooling. Net TOA and albedo also get the table's clear-sky change. Clouds are held at the run's state, as for the knobs.
Check: with the same binary on both sides the correction is 0 and the present knobs reproduce the run (identity test).

| | P_est ≤ 3.4 | eligible | eligible with N1 | new baseline (present knobs) |
|---|---|---|---|---|
| new table | 289 | **8** | **7** | P_est 3.527, net TOA −4.56, D_SW −9.53, J 22.96 |
| new table + MACv2 | 677 | 105 | 54 | P_est 3.422, net TOA −5.66, D_SW −7.57, J 21.25 |

Best five eligible sets by J, without the aerosol: x784 J 16.23 (net TOA +2.81, P_est 3.38, D_SW −1.01, N1 yes), x317 16.46 (+4.20,
3.35, +0.15, N1 **no**), x81 16.58 (+2.04, 3.37, −2.48), x527 16.77 (+1.79, 3.38, −2.77), x709 17.81 (+1.69, 3.35, −2.61).
With the aerosol: x110 15.14 (+1.55, 3.33, +0.88), x600 15.22 (+1.64, 3.35, +1.71), x957 15.44 (+1.68, 3.31, +1.07), x784 15.68
(+1.40, 3.29, +0.60), x74 15.70 (+0.94, 3.33, +0.78), all N1. Candidates by the rule (without aerosol): **x784, x81, x527** (lowest
J), **x804** (smallest |D_SW|, J 19.09, net +1.33, D_SW −0.98); the "nearest the present knobs" pick is one of these. The
aerosol is not adopted; its screen is information only.

### Step 5: running
Cases `cases/bench/q56/` (the q53 baseline case; the new table is compiled in): `t42_base_new` and `t42_cand_{x784,x81,x527,x804}`,
binary `out/q56/toyclim_new` (sha256 4f712c5e…). Stop rules: the baseline's rain more than 0.1 mm/day from 3.53, a crash or the
Courant abort.

## 2026-12-18 — Owner order on question 56, step 5: the T42 runs, the winner, the gate run; checkpoint 4 (branch `q53-retune`, PR #58)

**Running at checkpoint 4:** the gate run of x81 (`cases/bench/q56/t42_gate_x81.toml` = `cases/bench/q53/t42_gate.toml` with
x81's cloud knobs; binary `out/q56/toyclim_new`, the 12-term table, sha256 4f712c5e…; 8 threads, detached, log
`out/q56/t42_gate_x81.log`). T42 1 + 5 years, started 2026-12-18 05:23, about 39 s per 5 model days, so expected to end about
10:10 (about 4.8 h; the limit is 24 h). Not an adoption; no default changed.

### The runs
The queue of checkpoint 3 ran to its end untouched, all rc = 0 with a restart folder: base_new and x784 (ended 17:41 / 17:30),
x81 and x527 (01:03 / 01:22), x804 (05:21). Run health of every run: no fail row, no Courant abort; the largest spectral Courant
number 0.74–0.84 (warning band 0.8–1.0: base_new 0.805, 6 steps; x527 0.838, 32 steps; none above 1.0), atmospheric energy
closure ≤ 0.014 W m⁻², water ≤ 3.2e-6 mm/day.

### Step 1: the baseline against the prediction — met
base_new (present knobs, 12-term table): **P 3.545 mm/day against the predicted 3.527 (+0.018; the limit is 0.1), net TOA −4.55
against −4.56 W m⁻²**. Against the old table's baseline (out/q53/t42_base_both): ΔP −0.091 (predicted −0.110), Δnet +1.59
(predicted +1.59).

### Step 2: the scores (sections 3–5, years 2–3; `tools/q56_score.py`, `out/q56/score/q56_score.md`)

| run | P (screen) | net TOA (screen) | albedo | OLR | SW / LW CRE | D_SW global / 20°S–20°N | J | rows | H1 | H2 | H3 | N1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| default | 3.352 | −0.64 | 0.2956 | 240.4 | −48.7 / +24.4 | −3.29 / −16.01 | 17.79 | 17 / 19 | yes | yes | yes | yes |
| base_new | 3.545 (3.527) | −4.55 (−4.56) | 0.3111 | 239.0 | −55.0 / +24.5 | −9.65 / −22.72 | 24.17 | 16 / 19 | no (P) | no | yes | no |
| x784 | 3.403 (3.384) | +4.13 (+2.81) | 0.2787 | 241.3 | −44.0 / +22.7 | +1.20 / −5.57 | 17.05 | 16 / 19 | no (P) | yes | yes | no |
| **x81** | 3.383 (3.371) | +3.25 (+2.04) | 0.2844 | 240.3 | −45.7 / +23.5 | −0.41 / −7.06 | **16.94** | **17 / 19** | yes | yes | yes | yes |
| x527 | 3.411 (3.380) | +3.17 (+1.79) | 0.2832 | 240.7 | −45.5 / +23.3 | −0.20 / −6.24 | 16.20 | 16 / 19 | no (P) | yes | yes | yes |
| x804 | 3.379 (3.377) | +2.93 (+1.33) | 0.2780 | 242.8 | −43.7 / +21.0 | +1.56 / −5.80 | 19.21 | 16 / 19 | yes | yes | yes | yes |

E1…E8: default 1.54 2.08 0.82 0.93 0.40 3.00 0.65 0.00; base_new 2.06 2.78 0.82 0.94 0.53 3.16 0.66 0.00; x784 1.19 1.37 1.56 0.70
0.15 3.26 0.38 0.00; x81 1.11 1.45 1.51 0.70 0.21 3.26 0.41 0.00; x527 1.12 1.42 1.52 0.69 0.23 3.14 0.44 0.00; x804 1.31 1.59 1.90
0.74 0.38 3.24 0.42 0.00. Cover: default 0.666, x81 0.567, x804 0.532. Failing rows: default and x81 NH snow and cost; x804 also
named regions; x784, x527 and base_new also global P. Section 5 (energy_diag against CERES): C_SW default +1.73, x81 +2.52; K_SW
1.73 / 0.41; D_LW −1.33 / −2.31, C_LW +1.33 / +2.39.

**Years 2 and 3 separately** (`tools/q56_years.py`): only the difference between the years is used, because the 5-day snapshots
(the only output kept per year; `diagnostics.csv` is 5-daily too) bias the absolute values (default: SW CRE −53.7 against −48.7,
J 22.2 against 17.8). P / net TOA / J, year 2 and year 3: default 3.356 / −0.90 / 18.13 and 3.347 / −0.39 / 17.46; base_new
3.540 / −4.12 / 23.41 and 3.550 / −4.99 / 24.96; x784 3.407 / +4.01 / 17.32 and 3.399 / +4.26 / 16.80; **x81 3.377 / +3.24 /
17.18 and 3.389 / +3.27 / 16.75**; x527 3.417 / +3.34 / 16.13 and 3.405 / +3.01 / 16.29; x804 3.380 / +2.94 / 19.63 and 3.378 /
+2.92 / 18.83. x81 meets the rain row in both years. Rows per year are not counted (that needs the 6-hourly maps).

**The screen against the runs:** the rain estimate was low by +0.018 (base_new), +0.019 (x784), +0.012 (x81), +0.031 (x527) and
+0.002 (x804) mm/day, mean +0.016. The net TOA estimate was good for the baseline (+0.01) and low by 1.2–1.6 W m⁻² for every
candidate (not diagnosed here).

### Step 3: the winner — **x81**
Eligible (H1, H2, H3 online): x81 and x804. By section 7: x81 has more rows (17 against 16); the noise rule does not apply
(different row counts). **Against the default, x81 loses no row** (cost row left out; both fail NH snow and cost). Worse E terms:
**E3 cover 0.82 → 1.51** (cover 0.567, default 0.666) and **E6 winter RH 3.00 → 3.26**. Better: E1 band error 1.54 → 1.11, E2
tropical net CRE 2.08 → 1.45 (−35.2 → −28.9), E4, E5, E7. Knobs: rh_crit_surface 0.9474, rh_crit_upper 0.8762, water_ratio
0.04057, water_max 1.101e-4, conv_coef 0.1858, conv_max 0.5243, lts_intercept −0.5976. Its gate run started (above).

### Rulings recorded (owner order, step 5)
The aerosol stays off (its screen is information only); both shortwave keys stay on; the gate run is not an adoption. The Yang
et al. (2013) albedo gap and PR #65 (an unmerged draft until after the final Earth run) are in "READ THIS FIRST" (101ecc2).

### Recommendation
Score the gate run (years 2–6) by the same rule when it ends; if it keeps H1–H3 and N1, adopt x81 with both keys at the next
decision, then the slab pair (400 / 800 ppm) and the coupled run, which wait for the owner's answer to this checkpoint. Its
rain (3.38, 0.02 below the limit, with the screen's mean error +0.016) is the row nearest to failing.

### Not done
Step 4 (second screen): not needed. Step 7, the idle cost benchmark: still open (the gate run itself is a long job). The gate
run's score: after it ends. No figures were made in this step.

## Open questions for the owner

Latest ruling each; history in [open-questions.md](progress/open-questions.md), closed ones in
[closed-questions.md](progress/closed-questions.md).

80. **Viewer start page: which runs to list** (entry 2026-12-16, viewer repair): the main `out/` holds 1030 runs the explorer
    can show (149 more have nothing to show); most are short test and record runs. The page lists all, alphabetically, with a
    name filter. Keep that, or list only chosen folders (e.g. `out/p9/`) or the runs of at least a year first?
56. **Earth with both keys: the rain is too high from a clear-sky error** (entry 2026-12-16/17, checkpoint 2). The baseline has
    3.64 mm/day (limit 3.4); no cloud set within the ranges lowers it without breaking the energy rows and H2. Cause: the
    star_bands table with the TSIS-1 Sun passes +4.8 W m⁻² too much to the surface on Earth columns. Options (a) one refit of the
    table against RRTMG (recommended), (b) the cloud key alone for Earth, (c) record the rain row NOT MET.
    **Owner (2026-12-17, question 56):** option (a): ONE refit against RRTMG_SW, radiation only, up to 14 terms, wider candidates;
    fit on the 108 adiabats and real clear columns of `out/q53/t42_default` with equal weight, other real columns held out; pass
    rule committed in `docs/tuning.md` before the fit; the retuning rule unchanged; MACv2 aerosol measured offline only.
    **Result (entry 2026-12-17, question 56): the refit missed its rule; stopped.** No table of ≤ 14 terms passes (best: 14 terms,
    largest ratio 1.28). The 14-term table passes every Sun row on the adiabats (rms 1.81 / 1.31 / 2.19, present 2.50 / 4.07 / 3.66)
    and the held-out surface and aloft rows. It fails three rows: the held-out reflected flux (rms 3.15 > 2.5, mean +1.92 > 1.5),
    and 2600 K surface at 310–330 K (1.70 > 1.59). The error is a fixed fraction of the incident flux over dark surfaces under
    high sun. The present table stays. Options: (a) record the rain row NOT MET with the keys (old option c); (b) the cloud key
    alone for Earth (old option b); (c) the owner restates the rule (for example the held-out reflected rows), which would allow
    the 14-term table; nothing more is fitted without a ruling.
    **Owner (2026-12-17, second decision):** one corrected fit (flux weighting, smooth elimination, replacement), the rule
    unchanged, 300 new held-out columns. **Result: passes with 12 terms**; screen: 8 sets eligible, 7 with N1; T42 baseline and
    four candidates running (entry 2026-12-17, second ruling). In work.
    **Step 5 (entry 2026-12-18):** x81 is the winner by section 7 (17 / 19 rows, N1 met, J 16.94, no row lost against the
    default); its T42 gate run (1 + 5 years) is running. The slab pair and the coupled run wait for the owner (checkpoint 4).
51. **Both shortwave keys on Earth.** Owner (2026-12-16, ruling 4): the recommended plan in two parts; part A (cost,
    calibration, gate) this session with both keys and the solar spectrum; part B (coupled T42 rerun, default change) waits.
    Step 3 (cost) done; steps 4–5 stopped by ruling 3's rule (question 53). Part A restated at about 17 h, part B about 57 h
    (questions 53, 55).
    Owner (2026-12-16, questions 53–55): retuning with both keys and TSIS-1; checkpoint 2 stopped by the rule (question 56).
47. **PV, the season-aware tree form (question 37, ruling 5): stopped, large difference** (entry 2026-12-16, step 5). Neither
    Cramer 2001 nor Brovkin 2006 gives the four constants; fitted to the 1997 form on Earth's land with the published G_min
    800 K d: rms 0.158 (> 0.15, the "large" bound stated before the fit). 86 % of the squared difference is in cells with
    GDD₀ ≤ 800 K d (14.6 % of land), where the new form has no trees by construction and the 1997 form gives up to 0.94 — the cold
    oceanic climates where Brovkin et al. (1997, p. 259) say eq. (2) overestimates trees. Elsewhere rms 0.063. Options: (a) accept
    the difference as the intended effect of G_min and build the column stage; (b) give Brovkin et al. (2002) Table A1 values
    another source. No Rust code; the 1997 form stays.
46. **P7: cloud optics under other stars (question 44, ruling 1): stopped, papers not fetchable** (entry 2026-12-16, step 2).
    Cause stated: the averaging of the three near-IR Slingo / Ebert & Curry bands into one set (R1 vs R2: ×2.54 at 2600 K, ×1.44 at
    3400 K, ×1.13 under the Sun). The repair (separate near-IR cloud bands weighted by the star) changes the Earth gate's sunlit
    cloud effect by −23 W m⁻², so it would go behind a key. Needed: Slingo (1989) and Ebert & Curry (1992) in `out/papers`.
45. **P7: Linsenmeier E00o60 equator 12 K too cold** (step 5): poles match Fig. 3, equator 288 against ≈ 300 K. Recorded;
    diagnosed 2026-12-16 from saved output: transport is equatorward (≈ 1.2 PW at 45–52°), the deficit is the equator's albedo
    0.33 under cloud cover 0.89; the paper gives no cloud numbers to split it.
44. **P7: cloud optics under red stars** (step 2). With the same cloud RRTMG reflects 2.6× (Hab 1) and 1.3× (Yang) the model's
    shortwave cloud effect, almost all near-infrared; under the Sun within 10 %. This is the whole Hab 1 albedo gap and a quarter of
    Yang's; the rest of Yang's is the missing thick substellar deck. Any change is cloud optics (question 13), which the rules
    reserve for the owner. Ruling 1 of 2026-12-16: repair approved; cause stated, stopped on the papers (question 46).
43. **P7: the semi-gray shortwave above 300 K and under red stars** (step 3). Proposal: a star-following near-IR k-distribution
    (~20 gray terms, weights from the RRTMG band shares) plus a visible-band water term. It holds 3000–3400 K over 250–330 K
    (rms 3–5 W m⁻²); for the Sun it needs the visible term. Changes Earth columns at 260–300 K by up to 8 W m⁻² at the surface. A
    form change and a fit on Earth columns: a SPEC.md and tuning decision. Not the Linsenmeier pole.
    Ruling 2 of 2026-12-16: built as a second scheme, `[radiation] sw_form = "star_bands"`, off, key off bitwise (entry
    2026-12-16, steps 3–4). 10 terms; rms 1.5–3.8 W m⁻² (red stars), Sun surface 3.5 against 18.4. Key on: Earth T21 net TOA
    −3.5 (albedo +0.014, P5 16/19 as before), Hab 1 1.8 K warmer (further from THAI), Linsenmeier o90 finishes (poles 311 K
    annual), 30 % slower. Open for the owner: whether red-star cases should run with the key.
41. **P10: plate history in place of the snapshot G1** — answered 2026-12-13 in the session (entry "P10: proposal for a plate
    history"): (a) yes, with the import first; (b) rows 7–13 accepted as written (row 13 a record); (c) 1 Gyr is the default length; time budget: history and one remap within one night (row 14);
    (d) an exported TropoPlate heightmap may be used for the import record, kept on the owner's machine and not committed. The
    SPEC.md edit is in force when the branch `p10-tectonic-history` is merged.
36. **PV, the vegetation forms** — answered 2026-12-13, rulings 6–10: (a) trees on T̄ accepted as a temporary departure, replaced by
    a seasonal form before PV runs on another planet (question 37, ruling 7: not switched now; the proposal is in the PV pull request,
    decided at PV item 3); (b) τ 100 / 10 yr accepted as knobs in physical time; (c) the bare-soil water rule a labelled assumption and
    knob, not tuned; (d) no vegetation without a snow-free season, from the model state; (e) the four extra keys accepted. Worked in
    the entry "Owner decision on questions 35/36".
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

Closed: 1 License — MIT. 3 f32 HS asymmetry — accepted as recorded (2026-11-18). 5 Courant
trigger — replaced (2026-11-18). 6 APE westerlies — known limitation (2026-11-23). 7 P2 bistability — both branches hold at 1361 W m⁻² from a proper cold start (2026-11-24); sweep (record) once the knobs are frozen. 8 P2 G, sea ice
— restated, met (2026-11-18). 9 P3 ranges — vs RRTMG, met (2026-11-18). 10 P3 drift — closed
(2026-11-23). 11 CO₂ term — forcing error accepted, band off (2026-11-22). 12 Equilibrium test —
10-year version, ±0.3 W m⁻² (2026-11-21). 14 Decisions of 2026-11-23 — record, history file. 15 T21 shape row — option (a) with a
control gate (2026-12-04); both gates pass (2026-12-05). 16 P7 numerical safety — adopted as the first item of P7 (2026-12-05). 18 P5 NH snow row — recorded limitation, record complete (2026-12-05). 17 P2 slab50 equilibrium — closed as recorded, rows pass (2026-12-06). 19–22, 24–31 P6a and the energy balance — closed with P6a (2026-12-12) and P6 (2026-12-15). 33–35, 37, 38 P6b runs, friction and Munk — answered (2026-12-13/14). 40 P6b close — (a), closed with four rows not met (2026-12-15). 39 red-star suspects — closed as sized, the gap is cloud (2026-12-15). 42 Linsenmeier obliquity 90° — recorded NOT MET, stays on the P7 list, envelope unchanged (2026-12-15). 48–50 NCAR note, 2600 K, the Sun's spectrum — closed (2026-12-16). 52–55 G1a row 11, the Sun's surface row, the cover rules, cost — recorded NOT MET or accepted (2026-12-16).
