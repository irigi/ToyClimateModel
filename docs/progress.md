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
| P5 Earth gate (prescribed ocean) | **current** (from 2026-12-01). Stage F run (2026-12-02/03 entry). **Frozen defaults** = cloud set r1 (x889) + `bl_trigger_rh` 0.85 + `deep_requires_pt` true, model defaults for every world. Gate T42 1 + 5 years: P4 criteria 1, 2, 3 (cover 0.674; shape in the 5-year mean and in each of the six years) and 5 met; **P5 rows 16 / 19: fails NH snow (Feb 23.7), cost (34.5 min per year idle) and G (2.12, one Amazon cell)**. Stop rule (more than two rows): stopped for the owner; P4 not closed; step 6 not run. Spectral Courant 1.01 > 0.8 flagged. P1–P3 single-column reruns pass; long reruns and the slab pair running |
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

Closed: 1 License — MIT. 3 f32 HS asymmetry — accepted as recorded (2026-11-18). 5 Courant
trigger — replaced (2026-11-18). 6 APE westerlies — known limitation (2026-11-23). 7 P2 bistability — both branches hold at 1361 W m⁻² from a proper cold start (2026-11-24); sweep (record) once the knobs are frozen. 8 P2 G, sea ice
— restated, met (2026-11-18). 9 P3 ranges — vs RRTMG, met (2026-11-18). 10 P3 drift — closed
(2026-11-23). 11 CO₂ term — forcing error accepted, band off (2026-11-22). 12 Equilibrium test —
10-year version, ±0.3 W m⁻² (2026-11-21). 14 Decisions of 2026-11-23 — record, history file.
