# Progress log

## READ THIS FIRST — P4 handed over to P5 on 2026-12-01 (plan revised 2026-11-12)

**Start at P5. Do not return to P4.** Owner decision of 2026-12-01: P4 is **not closed**, but its
remaining work is carried into P5, where the clouds, convection and boundary layer are tuned
**jointly**:
- P4 criterion 3 (cover and the shape row) and row 4 are open rows of the P5 gate.
- P4 criteria 1, 2 and 5 are measured again there with the final knobs.
- P4 completion-plan step 6 (APE Control T42, instellation sweep) runs after the P5 freeze.
- Defaults stay as frozen on 2026-11-21, and every option added since stays off until the P5
  freeze.
- SPEC.md is not edited and no criterion is weakened. This overrides SPEC.md §10 item 1's "lowest
  milestone not met" for P4 only.

Read "P4 hand-over to P5" below (state, limitations, options, P5 first items), then the
2026-12-01 (evening) entry, whose joint-sweep proposal is **waiting for the owner**. Do not run
it before the owner rules on it.

**The plan is `SPEC.md`.** Part I (M0–M6) is accepted; Part II (§9) is milestones **P0–P11**.
PRs #5–#7 (P1–P3) are merged; #8 (P4, handed over) is ready to merge (the owner merges). P0–P9 are
authorised; P10 and P11 need a go-ahead. The "M7–M11 first steps" are a **prototype** (SPEC.md
§9.1), not accepted results. `scripts/check` runs fmt + clippy + all tests (≈ 1 min in release).
This file holds the status, the milestone summaries, the P4 hand-over, the latest entries and the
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
| P4 Clouds, Earth-like energy balance | **Handed over to P5 by the owner on 2026-12-01; not closed** (PR #8). T42 gate with frozen knobs (2026-11-21): 1, 2 and 5 met; 3: cover 0.497, shape met; 4: 2×CO₂ +11.1 K. r3 (case files only): 1, 2, 5 and cover 0.545 met, **shape fails**; slab 295.6 K, +2.96 K. Question 13 rounds (2026-11-22 to 2026-12-01: anvil, Slingo / stability stratus, EIS, freeze-dry correction, humidity and convection screens, levels, low-cloud thickness) left the tropical net CRE at −26 to −41 against CERES −14.6. **Carried open into the P5 gate: criterion 3 (cover and shape) and row 4.** Criteria 1, 2 and 5 are measured again in P5. Questions 6, 7, 10, 11 and 12 are closed. Details: "P4 hand-over to P5"; full row and history in [P4.md](progress/P4.md) |
| P5 Earth gate (prescribed ocean) | **current** (from 2026-12-01). It includes the joint cloud / convection / boundary-layer tuning and the open P4 rows. The joint-sweep proposal (2026-12-01 evening entry) waits for the owner; the first items are listed in "P4 hand-over to P5" |
| P6 Ocean (Ekman, reduced-gravity layer), coupled Earth | not started |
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

## P4 hand-over to P5 (owner decision of 2026-12-01; P4 is **not** closed)

**Plan change (owner, 2026-12-01, follows 68ec5b5; SPEC.md not edited, no criterion weakened or
ruled met).** The low-cloud thickness round ended at its step 3; variants c–f, the T42 screen and
the gate were not run. Cloud and convection tuning is done **jointly in P5**:
- P4 criterion 3 (cover and the shape row) and row 4 are carried **open** into the P5 gate.
  Criteria 1, 2 and 5 are measured again there with the final knobs.
- Completion-plan step 6 (APE Control T42, P2 instellation sweep) moves to after the P5 freeze.
- Defaults stay as frozen on 2026-11-21. Every option added since then stays off.
- This supersedes the 2026-11-26 rule "P5 starts only after P4 closes".

**State as measured** (Earth AMIP; T42 L26 Δt 15 min, 1 + 5 years; T21 L26 Δt 20 min, 1 + 1
years, year 2; slab: T21 aquaplanet, 20 m, ≥ 30 years)

| # | Criterion | Frozen knobs, T42 (2026-11-21) | r3, T42 (2026-11-25) | Run (a) = r3 + corrected freeze-dry + `low_thickness` 320 m, T21 (2026-12-01) | Carried into P5 |
|---|---|---|---|---|---|
| 1 | Albedo 0.27–0.33; OLR 228–250; net TOA ±8 | 0.280; 242.5; +2.53 | 0.301; 238.4; −0.56 | 0.277; 233.7; **+12.38** | re-measure |
| 2 | SW CRE −30 to −60; LW CRE +15 to +35 | −44.6; +19.9 | −52.0; +24.2 | −43.9; +27.2 | re-measure |
| 3 | Cover 0.5–0.75; shape (ITCZ and storm-track maxima, subtropical minima) | **0.497**; shape met | 0.545; **shape fails** (N 40–70° maximum 0.668 on the 68.4° edge row; local in 2 of 5 years) | 0.557; **shape fails** (N and S maxima on the 69° row) | **open** |
| 4 | Slab 400 ppm T_s 283–293 K; 2×CO₂ 1.5–6 K (record) | 288.38–288.52 K; **+11.06 K** | **295.62 K**; +2.96 K (both equilibrated, ice-free) | not run | **open** (283–293 K withdrawn as a closing condition on 2026-11-25; measured once on an equilibrated pair with the final knobs) |
| 5 | Energy closure ≤ 0.5 W m⁻² | 0.31 | 0.30 | 0.32 | re-measure |
| — | 20°S–20°N net CRE (CERES −14.6); band error (`tools/cre_bands.py`) | — ; 11.48 | −41.4; 10.09 | −26.4; 8.27 (s1, without the cap: −39.8; 10.93) | target |

Frozen knobs: `low_cloud = "rh"`, RH_c 0.95 / 0.90, β 0.03, `water_max` 5e-4, freeze-dry on
(corrected to CAM on 2026-11-26: RH cloud only, p ≥ 750 hPa; with these knobs it only changes
high ground, so the gate was not rerun). Shallow convection, "anvil", `deep_requires_pt` and the
CO₂ band are off. r3: `low_cloud = "slingo_lts"`, `water_max` 1.5e-4, `rh_crit_upper` 0.80.
These are case files only, not adopted. The r3 gate predates the freeze-dry correction.
Slab-pair attribution of the warming (question 14): convective cloud loss on warm SST; complete
sea-ice melt on a slab without ocean heat transport; semi-gray CO₂ forcing +8 % / +29 %.

**Limitations handed to P5** (evidence in [P4.md](progress/P4.md) and the 2026-12-01 entry below)
- **Tropical net CRE.** −39.8 (s1) / −41.4 (r3, T42) against CERES −14.6. The excess is
  boundary-layer stratiform cloud (−27.7 of 27.9 W m⁻²). The cap brings it to −26.4 at T21, but
  only with net TOA +12.4, which fails criterion 1 with nothing rebalanced. The liquid path is
  still ×2.7 (20°S–20°N) to ×3.6 (10°S–10°N) of Cloud_cci.
- **Mid-latitude low cloud.**
  - Cover at 32–57°N is 0.15–0.17 below CERES; winter low cloud over the 40–60°N ocean is 0.35
    against 0.50 (GOCCP).
  - No in-range toggle of freeze-dry, gate or RH_c brought it within 0.08 of CERES.
  - With NCEP daily humidity the scheme makes even less (0.21), so it is the scheme's thresholds,
    not only the humidity.
- **Near-surface RH.**
  - Winter ocean RH at 40–60° is 0.67–0.70 against ICOADS 0.80–0.82.
  - Winter evaporation is +33 / +62 %; global P is 2.92 (T21) / 3.20 (T42) against GPCP 2.69.
  - RH is set by `ri_crit` and `rh_ref`, not by the levels.
  - `ri_crit` 0.25 meets the RH targets but drops the P correlation to 0.627 (bar ≥ 0.694).
- **Southern Ocean.**
  - Cover at 40–65°S is 0.25–0.30 below CERES.
  - Net CRE there is about −20 against CERES −40.
  - Liquid path is ×0.3 of Cloud_cci with the cap and ×0.65 without it.
- **Level dependence of the cover** (the cap removed the water part):
  - (b) − (a) is 7.2 W m⁻² at 20°S–20°N.
  - Source 1: the stability law's "σ nearest 0.7" level (`cl_lts` 0.114 → 0.049 at L32).
  - Source 2: the RH fraction per half-layer (787 hPa stratiform 0.188 → 0.096 / 0.057).
  - The split between the two is not measured.
- **Longwave layer-splitting difference.** Splitting one layer of an opaque overcast deck changes
  the surface/TOA LW by up to 2.9 W m⁻² at identical water. This comes from the radiation's
  isothermal layers, without the cap, and the column test tolerates it at 3 W m⁻²
  (`physics/clouds/tests_thick.rs`).
- **Question 14 (decisions of 2026-11-23).**
  - Q6: the APE westerlies are a known limitation, so the P5 jet and SLP rows are the binding
    circulation test.
  - Semi-gray CO₂ forcing error accepted.
  - CAM's −0.125 K/hPa stratus trigger omitted as a stated deviation.
  - L26 does not resolve the trade inversion (Slingo eq. (8) kept, off).
  - Heat-transport pair: record only.
  - The warming is revisited with the P6 ocean.

**Options available to P5** (all implemented with SCM/column tests, off or at their defaults;
ranges in `docs/tuning.md`)

| Option | Key | Default | What it does / evidence so far |
|---|---|---|---|
| Stability stratus | `[clouds] low_cloud = "slingo_lts"`, `lts_slope`, `lts_intercept` | "rh" | Slingo eqs. (5)–(7) gate + Klein & Hartmann stratus (CAM `cldfrc` form). Basis of r3: cover 0.545 at T42; it drives the tropical excess. |
| Low-cloud thickness | `[clouds] low_thickness` (320 m when on), `low_thickness_pressure` | 0 (off) | Wood (2012). At T21: tropical net CRE −39.8 → −26.4, P correlation 0.704 → 0.747; still level-dependent through the cover. |
| Corrected freeze-dry | `freeze_dry_pressure` 75 000 Pa (fixed, published) | on, corrected 2026-11-26 | A source correction, already in the code; the frozen gate was not rerun with it. |
| Trigger T (SPEEDY) | `[convection] bl_trigger_rh` | 0 (off) | Range 0.80–0.90 when on. s2/s3: P correlation 0.664 / 0.644, Hadley N 4.35 / 3.98, SW CRE −64.7 / −61.5. |
| Shallow convection | `[convection] shallow = "shallower"` / `"qref"` | "none" | Frierson (2007). Reproduces the paper on a slab; the Hadley cell falls 70 % with prescribed SST. |
| Critical Richardson number | `[boundary_layer] ri_crit` | 1 | Range 0.25–1. 0.5: winter RH 0.734 / 0.737, P correlation 0.679. 0.25: 0.762–0.782 / 0.748–0.797, P correlation 0.627–0.681. |
| SBM reference RH | `[convection] rh_ref` | 0.7 | Frierson (2007) §4b tested 0.5–0.8; the range is **not yet logged in `docs/tuning.md`**. 0.8: 32–57°N cover −0.091, but SW CRE −60.9 (criterion 2 fails). |
| Deep criterion | `[convection] deep_requires_pt` | false | Small on its own (b/e in the humidity diagnosis). |
| EIS | `tools/eis_check.py` (offline only, no model option) | — | Wood & Bretherton (2006). It raises 68–80°N more than 45–65°N, so it failed the shape test (b). |

**P5 first items** (recorded on the owner's instruction; **not done now**)
1. **700 hPa for the stability law.** Take θ at 700 hPa by interpolation in ln p (the
   Klein & Hartmann definition), not at the level with σ nearest 0.7
   (`physics/clouds/low.rs`, `k700`).
   - Do it as a definition correction with a column test.
   - Measure offline on run (b)'s state how much of the 7.2 W m⁻² it removes, then repeat
     (a)/(b).
2. **Klein & Hartmann (1993, J. Climate 6, 1587–1606).**
   - *Reading done on 2026-12-01 at the owner's request* from the PDF the owner supplied; notes
     in [docs/papers/klein1993.md](papers/klein1993.md).
   - The CAM constants are confirmed: Fig. 13, y = 5.70 x − 55.73 %, r² 0.884, 24 seasonal
     points from five subtropical regions and China, stability 13–22 °C.
   - Two definition differences remain for P5. Neither is changed yet:
     - θ at 700 mb, not the level nearest σ 0.7 (item 1);
     - the paper's lower level is **surface air temperature** at sea-level pressure, while the
       code, like CAM, uses the SST. Over the decks the air is 0.5–1 °C cooler, so the code's
       LTS is about 0.5–1 K low, about 3–6 % less stratus at the published slope.
   - Also still to do: correct the doc comment of `physics/clouds/low.rs`, which says the paper
     was not read.
3. **Cap form for deep decks.** Exempt from `low_thickness` the decks that continue above
   680 hPa: deep stratiform or frontal cloud is not a boundary-layer deck. Add a column test
   before any run.

---

## 2026-12-01 — Question 13, owner decision after the v4 analysis: low-cloud thickness; **stopped at step 3, run (b) differs from (a) by 7.2 W m⁻² in the tropics** (branch `p4-clouds`)

Owner decision of 2026-11-29 (follows bd61061 / 5e079e5; recorded under question 13): route B
closed (SPEC.md keeps L26); the level-dependent stratus water path is a defect, fixed by giving
low stratiform cloud a physical thickness; option 3 not taken, convection stays at the defaults
and the convection item closes with "no variant met the bar"; goal: close P4 under the ruling of
2026-11-25. Steps 1–2 done, step 3 stopped by its stop rule after runs (a) and (b); variants
c–f, steps 4–5 not run. Nothing adopted, no default changed.

### Step 1 — sources and offline sizing

**Fetched and read:** Wood, R. (2012), *Stratocumulus clouds*, Mon. Wea. Rev. 140, 2373–2423,
the author's copy of the published PDF (atmos.washington.edu/~robwood/papers/reviews/
MWR-D-11-00121.1.pdf), pp. 2378 and 2386–2387. Transcribed (p. 2378):
- thickness from field studies (his Fig. 5b): "the majority of cases showing thicknesses from
  200–500 m, a median value of 320 m, and a tendency for thicker clouds (median 420 m) in mid-
  and high latitudes"; "200 < h < 400 m almost everywhere";
- from MODIS LWP with an adiabatic assumption (Fig. 5a): "200–300 m over most of the cold
  subtropical eastern oceans to 400 m or more over the midlatitude oceans and continents";
- climatological LWP of stratocumulus regions 40–150 g m⁻² (grid mean; cloud-conditional
  higher).
Caps tested: 200 (low), 320 (central, the median), 500 m (high).

**Not fetched:** MAC-LWP (Elsaesser et al. 2017): the GES DISC files
(`/data/LWP/MACLWP_mean.1/`) redirect to an Earthdata login (HTTP 401). Cloud_cci AVHRR-PM v3 is
kept with its stated biases (liquid −3.2 g m⁻² against A-Train; ice weak).

**Offline sizing** (`tools/q13_cap.py size`, s1 = `out/p4/q13scr/s1_ref` year 2, 74 snapshots,
every column; the model's own radiation offline, daily-mean insolation; changes from the offline
uncapped case added to s1's online climatology; `out/p4/q13cap/size_s1.json`). Cap rule:
Δz_k = (R T_k / g) ln(p_{k+1/2}/p_{k−1/2}); a deck keeps min(1, H/D) of its stratiform water;
(i) the LTS stratus layer where the stratus sets the layer (64 % of the 20°S–20°N columns);
(ii) every deck of adjacent layers with p > 680 hPa and stratiform fraction > 0.

| variant | Δ 20°S–20°N SW / LW / net | est. 20°S–20°N net (CERES −14.6) | Δ global SW / LW | est. global SW / LW (CERES −45.2 / +25.8) |
|---|---|---|---|---|
| s1 (online) | — | −39.8 | — | −53.1 / 27.2 |
| (i) 200 / 320 / 500 m | +8.3 / +6.1 / +3.6 net | −31.5 / −33.7 / −36.2 | SW +6.1 / +4.4 / +2.4 | −47.0 / −48.7 / −50.7 |
| (ii) 200 m | +22.0 / −1.3 / **+20.7** | −19.1 | +14.0 / −0.8 | −39.1 / 26.4 |
| **(ii) 320 m** | +17.1 / −0.8 / **+16.3** | −23.5 | +10.8 / −0.5 | −42.3 / 26.7 |
| (ii) 500 m | +11.5 / −0.4 / **+11.0** | −28.8 | +7.2 / −0.3 | −45.9 / 26.9 |

Liquid water path (g m⁻², × Cloud_cci): s1 10°S–10°N 99.8 (×4.7), 20°S–20°N 80.7 (×3.8), 15–35°N
45.9 (×1.8), 15–35°S 42.9 (×1.4), 45–65°S 55.6 (×0.7), global 59.6 (×1.5); (i) 320 m ×4.4, 3.4,
1.5, 1.2, 0.6, 1.4; (ii) 320 m ×3.5, 2.6, 1.2, 0.9, **0.3**, 1.0. Offline check: global liquid +
ice 80.4 against the online `clwvi` 80.7.

**Stated before any run: form (ii), 320 m.** (ii) is the form that removes the defect: the
v4 gain (2026-11-27) was the whole stratiform low group, and in 36 % of the tropical columns the
level-dependent cloud is the RH stratus, which (i) leaves alone. 320 m is the source's median,
taken as the central published value, not chosen on the result. (ii) brings the global and
subtropical liquid path to Cloud_cci and the tropics from ×3.8 to ×2.6. It costs the Southern
Ocean (×0.65 → ×0.26), where the model's low cloud sits in multi-layer decks. The thickness is a
fixed published value, not a knob; the source's 200–500 m is recorded in `docs/tuning.md`.
Stop rule of step 1 not met (+16.3 ≥ 5).

Figure `docs/figures/P4/q13_cap_size.png`. Left panel: s1 liquid path peaks at 115 g m⁻² at the
equator against Cloud_cci's ~20; (ii) lowers the peak only to ~90, so most of the equatorial
excess is not low stratiform cloud. At 50–65°S (ii) takes the model from ~55 to ~25 while
Cloud_cci rises to 100–130. North of 40°N (ii) takes it from Cloud_cci's level (~55) to ~35.
Right panel: the net CRE change of (ii) 320 m peaks at +19 W m⁻² at the equator and +12 near
55°S; (i) stays below 8 everywhere.

### Step 2 — implementation (off by default)

- `[clouds] low_thickness` = H [m] (0 = off, default) and `low_thickness_pressure` (68 000 Pa,
  the ISCCP / GOCCP low class). Doc comment `DiagnosticClouds::cap_low_water`
  (`physics/clouds/mod.rs`) with the citation and the transcribed numbers. Only the stratiform
  share c_s (1 − c_v) / c of a layer's cover is thinned; cover, convective, mid and high cloud
  unchanged. Rejected with `convective = "anvil"` (not implemented there).
- Column tests (`physics/clouds/tests_thick.rs`, 5): off is value-for-value the scheme without
  the option, only low decks are thinned to H/D; convective water kept; the stability stratus is
  thinned like any deck; config keys; **layer splitting** (L26 → L27, the 744–831 hPa layer
  split; overcast, r at the cap): with 320 m, case (a) stratus in both halves: water ratio 1.0001,
  SW CRE −119.97 against −119.89; case (b) stratus in the lower half only: water 1.023, SW
  −121.03 against −119.89; without the cap case (b) water 0.50, SW −138.5 against −170.9.
  Stated tolerances: water 3 %, SW 3 %, **LW 3 W m⁻²**. The LW CRE differs by 2.7 (a) / 0.8 (b)
  W m⁻² with the cap and by 2.9 / 0.8 without it at identical water: the radiation treats each
  layer as isothermal and an opaque deck emits from its top, which the split moves. The test
  also requires that the cap adds nothing to that (capped within 0.5 W m⁻² of uncapped). **For the
  owner:** the LW part is met only relative to the radiation's own layer resolution.
- No T or q change (asserted in every test). `scripts/check`: OK (147 passed, 7 ignored).
- `docs/tuning.md`: option row and change-log line. Commit 833d6e1.

### Step 3 — T21 runs (a) and (b) (Earth AMIP 1 + 1 years, year 2; `cases/bench/p4_q13cap/`,
`out/p4/q13cap/`, binary `out/p4/q13cap/toyclim_833d6e1`, 4 threads each, ≈ 48 min; both rc 0,
max grid Courant 2.8 / 3.7, no instability)

`tools/q13_cap_report.py` (new; `out/p4/q13cap/report_ab.txt`); s1 water paths from the offline
reconstruction; v4 (L32, no cap) for comparison.

| run | albedo | OLR | net TOA | SW / LW CRE | crit. 1–2 | cover | shape | band error | 20°S–20°N net CRE (CERES −14.6) | 32–57°N cover − CERES | closure |
|---|---|---|---|---|---|---|---|---|---|---|---|
| s1 | 0.303 | 233.8 | +3.24 | −53.1 / 27.2 | met | 0.550 | fails (N max 0.665 at 69°, not local) | 10.93 | −39.8 | −0.159 | 0.33 |
| **a** | 0.277 | 233.7 | **+12.38** | −43.9 / 27.2 | **fails (net TOA)** | 0.557 | fails (N and S max at 69°) | 8.27 | **−26.4** | −0.151 | 0.32 |
| **b** (L32) | 0.266 | 234.2 | +15.48 | −40.6 / 27.1 | fails | 0.543 | fails (N) | 6.81 | **−19.2** | −0.160 | 0.33 |
| v4 (L32, no cap) | 0.280 | 233.9 | +11.01 | −45.5 / 27.6 | fails | 0.543 | fails (N) | 7.35 | −26.8 | −0.154 | 0.33 |

Cover by band (CERES 90–65°S 0.654, 65–40°S 0.869, 40–20°S 0.635, 20°S–20°N 0.639, 20–40°N
0.549, 40–65°N 0.704, 65–90°N 0.726): a 0.636, 0.578, 0.377, 0.619, 0.439, 0.567, 0.695; b 0.631,
0.608, 0.379, 0.584, 0.406, 0.562, 0.699 (s1 0.634, 0.588, 0.376, 0.608, 0.416, 0.562, 0.686).

| run | low 40–60°N DJF, ocean (GOCCP 0.497) | low 40–60°S JJA (0.584) | LWP 10°S–10°N / 20°S–20°N / 15–35°N / 15–35°S / 45–65°S / global (Cloud_cci 21.1 / 21.5 / 26.2 / 31.3 / 85.0 / 39.2) |
|---|---|---|---|
| s1 | 0.348 | 0.378 | 99.8 / 80.7 / 45.9 / 42.9 / 55.6 / 59.6 |
| a | 0.348 | 0.381 | 76.0 / 59.0 / 32.9 / 31.1 / **21.7** / 39.7 (×3.6 / 2.7 / 1.3 / 1.0 / 0.3 / 1.0) |
| b | 0.442 | 0.418 | 63.0 / 52.0 / 31.4 / 28.8 / 25.0 / 37.0 |
| v4 | 0.437 | 0.434 | — (no `cldwp`) |

| run | P global (GPCP 2.69) | P corr | Hadley N / S (NCEP 6.24 / 8.16) | RH 40–60°N DJF / S JJA (ICOADS 0.802 / 0.819) | NW Pacific JJA land / ocean (GPCP 8.51 / 6.01) | 10–30°N JJA (3.50) | u200 max DJF N / S, JJA N / S |
|---|---|---|---|---|---|---|---|
| s1 | 2.92 | 0.704 | 5.47 / 10.88 | 0.700 / 0.673 | 10.91 / 6.63 | 4.50 | 42.1 at 36°, 33.7 at −42°, 17.8 at 42°, 46.4 at −30° |
| a | 3.01 | **0.747** | 5.24 / 11.34 | 0.697 / 0.672 | 9.98 / 7.39 | 4.71 | 44.5, 36.0, 18.8, 47.9 (same latitudes) |
| b | 3.19 | 0.687 | 5.70 / 9.35 | 0.698 / 0.678 | 8.15 / 8.66 | 4.97 | 43.1, 36.3, 16.0, 47.3 |
| v4 | 3.14 | 0.722 | 5.66 / 11.00 | 0.692 / 0.667 | 8.74 / 4.80 | 4.09 | 45.1, 35.7, 18.7, 47.3 |

- **(a) against s1:** the cap moves the tropical net CRE by +13.4 W m⁻² online (+16.3 offline
  estimate), band error 10.93 → 8.27, global SW CRE −53.1 → −43.9. Criterion 1 fails on the net
  TOA (+12.4), as expected with nothing rebalanced (variants c–f were to use this room). Cover
  hardly moves (0.550 → 0.557); the shape row fails as in s1. Southern Ocean liquid ×0.3.
- **Does v4's precipitation gain follow the dimmer cloud? The correlation gain does, the monsoon
  shift does not.** a raises the P correlation 0.704 → 0.747 (v4 0.722) with the same levels as
  s1. NW Pacific JJA ocean rain rises in a (6.63 → 7.39; GPCP 6.01), while v4 cuts it to 4.80,
  so v4's reversed monsoon shift is a level effect, not a cloud effect. Global P rises in a
  (2.92 → 3.01).
- **(b) against (a): 7.2 W m⁻² in the tropics (−19.2 against −26.4), over the 3 W m⁻² limit.**
  The water dependence is halved: 20°S–20°N online `clwvi` a 71.7 / b 64.3 g m⁻² (gap 7.4)
  against s1 92.2 / v4 77.7 (gap 14.5), and that gap now follows the cover. What is left is the
  **cover**, from the two level-set effects named on 2026-11-27 and not touched by the cap
  (20°S–20°N, year 2):
  - the LTS stratus: `cl_lts` 0.114 (a) → 0.049 (b), because the "σ nearest 0.7" level of the
    stability law moves from 0.696 to 0.721 (LTS 10.54 → 8.70 K);
  - the RH stratus: a's 787 hPa layer (total / stratiform 0.247 / 0.188) becomes 0.142 / 0.096 at
    766 hPa and 0.105 / 0.057 at 809 hPa in b (a fraction per half-layer, maximum-overlapped,
    covers less than the whole layer did).
  The split between these two was not measured (it needs an offline run on b's state or one
  more run).
- Figure `docs/figures/P4/q13_cap_t21_ab.png`. Cover: s1, a, b and v4 lie on top of each other,
  about 0.25–0.3 below CERES at 40–65°S and about 0.15 below it at 30–60°N. Net CRE: the
  tropical minimum rises from −48 (s1) to about −35 (a), and b is 7–10 W m⁻² less negative than a
  at 15°S–15°N. Over 40–65°S all runs sit at about −20 against CERES −40. Liquid path: a and b
  peak at 78–86 g m⁻² at the equator (s1 115, Cloud_cci ~20). They are 25–40 at 50–65°S, where
  Cloud_cci has 80–130, and about 30 at 40–60°N, against 50–60.

**Stop rule of step 3 met ("run (b) differs from (a) by more than 3 W m⁻² in the tropics").**
Variants c–f were not screened or run (the offline screen `tools/q13_cap.py screen` is built
and smoke-tested, not used); steps 4–5 not run; the T42 control case
`cases/bench/p4_q13cap/t42_r3.toml` is written, not run.

### Checks

- `scripts/check`: OK. `scripts/regress --against 5e079e5` (P0 list, 1 and 8 threads, run one
  job at a time to stay within 16 threads; a first start with 4 parallel jobs was stopped by
  PID after 4 minutes because it oversubscribed the machine): PASS, all six cases byte-identical against 5e079e5 at 1 and 8 threads, and 1 vs 8 threads identical (`out/p4/q13cap/regress_against_5e079e5.log`)
- Not fetched: MAC-LWP (Earthdata login). Not read: anything beyond Wood (2012) pp. 2373–2388,
  2405 (thickness, liquid water, the feedback diagram).


## 2026-12-01 (evening) — P4 handed over to P5 (owner decision of 2026-12-01): hand-over, archive, joint-sweep proposal; **proposal only, nothing run** (branch `p4-clouds`)

**Done**
- Hand-over written: the section "P4 hand-over to P5" above (state table, open rows,
  limitations, options, P5 first items), the "READ THIS FIRST" note and the status table.
- Archive (SPEC.md §10 item 10): moved unchanged to [P4.md](progress/P4.md):
  - the P4 status row as it stood;
  - the "P4 state (as of 2026-11-26 afternoon)" section;
  - the entries from 2026-11-23 (review round) to 2026-11-29 (code review).

  The full question 13 text (rulings and results of 2026-11-23 to 2026-12-01) moved unchanged to
  [open-questions.md](progress/open-questions.md), leaving the current ruling below. The
  2026-12-01 thickness entry stays here as the latest P4 entry. No other file changed in content.
- Paper notes (at the owner's request): `docs/papers/slingo1987.md` and
  `docs/papers/klein1993.md`. The PDFs are copied to `reference/raw/papers/`, which is
  git-ignored and not redistributed.
- No model run, no code change, no default changed. `docs/tuning.md` gets one change-log row
  (hand-over; defaults stay as frozen on 2026-11-21).
- PR #8 description updated: what is met, what is carried open; not merged.

### Proposal for the joint P5 sweep (not run; for the owner)

**Principle.** Clouds, convection and the boundary layer are tuned together, on Earth targets
only, at T21 first and confirmed at T42. Nothing is chosen by the 2×CO₂ warming or by an
aquaplanet temperature. Defaults change only at the freeze, and every change is logged in
`docs/tuning.md`.

**Knobs and ranges** (as logged in `docs/tuning.md`; base = r3 + corrected freeze-dry + cap,
after the three P5 first items)

| Group | Knob | Range in the sweep | Logged range | Why in / out |
|---|---|---|---|---|
| Cloud | `rh_crit_surface`, `rh_crit_upper` | 0.75–0.95 each | 0.75–0.95 | low and upper cover; shape row |
| Cloud | `water_ratio` β, `water_max` | 0.005–0.05; 1e-4–1e-3 | same | albedo, criterion 1–2 rebalance after the cap |
| Cloud | `conv_coef`, `conv_max` | 0.05–0.25; 0.3–0.8 | same | tropical deep cloud |
| Cloud | `lts_intercept` (slope fixed at 0.057) | −0.75 to −0.35 | same | stratus amount; one of the pair, so the published slope stays |
| Cloud | `low_thickness` | off / 320 m | fixed 320 m when on | on/off only; 200–500 m is the source range, not a knob range |
| Convection | `rh_ref` | 0.7 / 0.8 | **not logged** | Frierson (2007) §4b tested 0.5–0.8; the range must be logged before the sweep (owner) |
| Convection | `bl_trigger_rh` | off / 0.85 | 0.80–0.90 when on | trigger T, middle of its range |
| Convection | `deep_requires_pt` | off / on | option | the paper's deep criterion |
| BL | `ri_crit` | 1 / 0.5 / 0.25 | 0.25–1 | near-surface RH (the one lever that moved it) |
| Held | `rh_crit_exponent`, `low_sigma`, `low_rh_crit`, `r_liquid`, `r_ice`, `k_lw_liquid`, `tau`, `background_k`, `gustiness`, `charnock` | defaults | logged | not implicated by any Q13 diagnosis; optics stay published |
| Excluded | `shallow` | "none" | option | Hadley −70 % with prescribed SST, an Earth-target failure already measured; one diagnostic run only if the owner wants it |

**Earth targets and how they are combined.**
- **Hard filters.** A run must pass all of these to be eligible:
  - P4 criteria 1 and 2;
  - cover ≥ 0.51 (T21);
  - closure ≤ 0.5 W m⁻²;
  - global P 2.4–3.4 mm/day (P5 row);
  - zonal P correlation ≥ 0.694 (no worse than s1 − 0.01, as in the earlier bars);
  - no instability and no shorter time step.
- **Score J.** The sum of squared normalised errors, with the tolerances fixed before any run.
  Equal weights; ties go to the run with fewer default changes.

  | # | Error | Normalised by |
  |---|---|---|
  | E1 | CERES CRE band error (7 bands, SW and LW) | 5 W m⁻² |
  | E2 | \|20°S–20°N net CRE − CERES\| | 10 W m⁻² |
  | E3 | Cover RMS against CERES over the 7 bands | 0.08 |
  | E4 | RMS of ln(LWP / Cloud_cci) over 10°S–10°N, 15–35°N/S, 45–65°S and global | ln 2 |
  | E5 | Winter low cover over the 40–60°N/S ocean against GOCCP (mean of the two) | 0.10 |
  | E6 | Winter near-surface ocean RH, 40–60°N/S, against ICOADS | 0.05 |
  | E7 | Hadley N/S strength against NCEP (relative) | 0.25 |
  | E8 | 0.85 − zonal P correlation, when positive | 0.10 |

- **Shape row.** Applied only at T42 (stage E), as a filter, not a score.

**Design** (machine ≤ 16 threads)
- **Stage A, the three P5 first items.**
  - Code and column tests, the K&H reading, an offline check on (b), then (a′)/(b′) at T21.
  - Two runs, about 1 h wall.
  - Stop if (b′) − (a′) is still > 3 W m⁻² in the tropics; the owner then rules on the cap.
- **Stage B, convection × BL screen online.**
  - T21 1 + 1, full factorial `ri_crit` 3 × `rh_ref` 2 × trigger 2 × `deep_requires_pt` 2:
    **24 runs**.
  - Cloud knobs at the base; monthly 3-D snapshots kept for stage C.
  - Four lanes of 4 threads, about 48 min per run (measured for (a)/(b)): 6 batches, about
    **5 h wall**.
- **Stage C, offline cloud rebalance.**
  - On each stage-B state (year 2): 64 Latin-hypercube cloud sets inside the ranges above, with
    `toyclim radiation` through the `tools/q13_cap.py screen` path. That is 1536 column-radiation
    evaluations, single-threaded workers, ≤ 16.
  - Time not measured; estimate ≤ 2 h, to be timed on the first state before the rest.
  - The best set per state is kept by E1–E5 under criteria 1–2 and cover.
  - Offline misses the cloud feedback on humidity and circulation, so stage D confirms online.
- **Stage D, online confirmation.**
  - T21 1 + 1 of the 8 best (convection/BL, cloud) pairs by offline J: 2 batches, about 1.7 h wall.
  - Selection: lowest J among the runs that pass the hard filters.
  - If none passes: stop and report.
- **Stage E, T42 screen for the shape row.**
  - T42 1 + 1 of the 2 best and the r3 control: two lanes of 6 threads plus one of 4.
  - About 2–2.5 h wall (estimate from the r3 gate: 5.9 h for 6 model years at 6 threads).
  - Shape test (`scorecard.earth_energy`) on year 2. Reported with it:
    - whether the northern 40–70° maximum is local and not on the poleward edge row;
    - cover at 57–80°N against CERES;
    - the same test on CERES cover at T42 resolution.
  - One year is noisy (r3 was local in 2 of 5 single years), so the gate decides on the 5-year
    mean as criterion 3 says. If both candidates fail the 1-year shape row: stop and report
    with the per-year table; no new variant.
- **Stage F, freeze and acceptance.**
  - Log the defaults.
  - Rerun the accepted P1–P3 criteria listed below if a convection or BL default changed.
  - Run `scripts/regress` with deliberate-change reference patches; the owner signs off on those.
  - Then, in parallel within 16 threads, about 7 h wall:
    - the P5 gate (T42 L26 1 + 5, about 6 h at 6 threads; P4 criteria 1, 2, 3, 5 from the same
      run);
    - the 400/800 ppm slab pair (≥ 30 years, 5–7 h) for row 4.
  - Then completion-plan step 6 (APE Control T42, instellation sweep).
- **Total.** About 12 h wall for stages A–E (35 runs plus offline). Stage F: about 7 h, plus
  about 15 h of P1–P3 reruns if a convection or BL default changed (estimate from the
  2026-11-26 route list).

**P1–P3 criteria to rerun if a default changes** (the P1–P3 cases have no clouds; the regress
cases have no clouds, but four of the six use SBM convection)
- **Cloud defaults only** (including turning on `slingo_lts` or `low_thickness`):
  - no P1–P3 rerun; regress unchanged;
  - P4 gate and P5 gate only.
- **A convection default** (`rh_ref`, `bl_trigger_rh`, `deep_requires_pt`, `shallow`):
  - P1 1 (SCM chain conservation), 3 (diurnal cycle, ocean part), 5 (APE T42 1 + 3, about 4 h)
    and 7 (viewer);
  - P2 1–6 (5: T42 test world slab, about 9 h; 6: the bistability pair);
  - P3 3 (SCM RCE with its 2×CO₂ row) and 4 (T21 slab 10 years);
  - new regress references for the SBM cases (moist HS SBM, gray aquaplanet, testworld,
    tidally locked gray).
  - Not affected: P1 2, 4 and 6, and P3 1, 2 and 5.
- **A boundary-layer default** (`ri_crit`, `background_k`, …):
  - P1 1, 2, 3, 5 and 7;
  - P2 1–6;
  - P3 3 and 4;
  - new regress references for the moist cases.
  - Not affected: P1 4 (neutral drag) and 6 (HS / TJ16).

**Owner decisions this proposal needs.**
1. Log a range for `rh_ref`; 0.5–0.8 is what Frierson (2007) tested.
2. Accept the J tolerances and the hard filters as written, or change them.
3. Shallow convection: excluded, or one diagnostic run.
4. Whether stage C (offline) may stand in for an online cloud-knob screen.

### Checks
- `scripts/check`: OK (fmt, clippy, all tests; `out/p4/handover/check.log`)
- `scripts/regress --against 68ec5b5`: PASS, all six cases byte-identical at 1 and 8 threads, and 1 vs 8 threads identical (`out/p4/handover/regress_against_68ec5b5.log`; docs-only change, run one job at a time)
- No figure was produced in this session.
- Not fetched or not read:
  - Klein & Hartmann (1993): AMS 403 to me, as before. The owner then supplied the PDF, so it
    was read (p. 1587–1592, 1601–1605; pp. 1593–1600, the regional seasonal cycles, not read).
  - MAC-LWP: Earthdata login.

**Next step:** P5, after the owner rules on the proposal: stage A (the three first items).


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
      form that exempts decks continuing above 680 hPa. All are listed in "P4 hand-over to P5".
    - **Open for the owner:** the joint-sweep proposal in the 2026-12-01 (evening) entry, and the
      four decisions it lists.

Closed: 1 License — MIT. 3 f32 HS asymmetry — accepted as recorded (2026-11-18). 5 Courant
trigger — replaced (2026-11-18). 6 APE westerlies — known limitation (2026-11-23). 7 P2 bistability — both branches hold at 1361 W m⁻² from a proper cold start (2026-11-24); sweep (record) once the knobs are frozen. 8 P2 G, sea ice
— restated, met (2026-11-18). 9 P3 ranges — vs RRTMG, met (2026-11-18). 10 P3 drift — closed
(2026-11-23). 11 CO₂ term — forcing error accepted, band off (2026-11-22). 12 Equilibrium test —
10-year version, ±0.3 W m⁻² (2026-11-21). 14 Decisions of 2026-11-23 — record, history file.
