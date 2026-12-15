# Progress log

## READ THIS FIRST — P6a closed on 2026-12-12; current work P6b (plan revised 2026-11-12)

**Start at P6b.** The standing owner rules are in [docs/owner-rules.md](owner-rules.md).

**Owner decision of 2026-12-14 on question 38** (entry of that name): **the Munk line has ended**, friction stays "stommel"; the code is
removed (tag `munk-record-2026-12-14`), `scripts/check` and the regression against main pass. Gyre size, east–west contrast and
equatorial Pacific contrast will be recorded as not met at the close. The T42 run continues (at most to year 50); southern sea ice and
the first P7 item are worked on the branches `p6b-q38` and `p7-humidity-abort`.

**Owner decision of 2026-12-13 on question 37** (entry of that name): Munk with free slip, one round: **stopped**. M1 at T42
(10.8 %), rule 4 at c = 1 (22 %) and the solid-body false drag (3.4e-8 s⁻¹) fail; question 38. **First full T42 scorecard**
(path B, years 30–40; record): 10 of 15 rows would pass; not in equilibrium at year 40 (TOA − residual −0.36 W m⁻²); NA gyre 12.7 Sv,
SH sea ice 0.16 Mkm². Vegetation PR #30 open.

**Owner decision of 2026-12-13 on questions 35 and 36** (entry of that name): T42 path-B run started (running); **Munk viscosity
stopped at step 3** (no slip fails M1/M2 through zonal sidewall layers; free slip matches; question 37); vegetation rulings applied
on `pv-vegetation`, waiting for PR #28.

**Owner decision of 2026-12-13 on question 34** (entry "Owner decision on question 34"): **stopped before step 5; question 35.**
- No Stommel width passes the Sverdrup-interior test (best 0.5 cells at T42: 51 % short); none adopted; a lateral-viscosity proposal is
  written (not coded). Ocean heat transport: no part above twice the observed. `[surface.ocean] initial_state` and the jw06 pressure fix
  are in, tested, regress PASS. The T42 run is ready but not started: the step-4 review moved one reported q33 value (−4.4 → −4.3 Sv).

**Owner decision of 2026-12-13 on question 33** (entry "Owner decision on question 33"): **stopped at step 2; question 34.**
- Every row of criterion 2 is judged at equilibrium; T21 may run to 100 years; the gyre sense is read from the interior flow (rule in
  `tools/ocean_score.py`, written before scoring). T21 stays a record, no knob changes.
- The steady layer gives 10–45 % of the Sverdrup transport of its own stress (T21, T42, model and ERA5 stress): its interior is
  friction-limited by the default r. The code matches the Stommel solution. Nothing is concluded from the T21 run, which continues.

**Owner decision of 2026-12-12 on question 32** (entries "Owner decision on question 32"):
- **P6a is closed.** The transport peak row is recorded as **not met** (+1.84 / −1.72 PW, −41 / −43 %);
  cause: the aquaplanet atmosphere (weaker trades, flatter SST gradient). The scheme equals the paper's
  equations to rounding. The criterion is not changed. Grid error of the "source" form at T21: +11 %.
- **P6b has its go-ahead.** Criterion 1 is met at T42 (6.2 %; T21, 11.5 %, does not meet it). Criterion 2 is
  scored at T42; T21 is for development and spin-up only. No knob moves before a first full scorecard.
- The layer's explicit sub-stepped time step is accepted, with a condition (docs/design-decisions.md).
- Numerics: one set for every moist case becomes the default only if its record runs pass (step 2).
- P7 scouting runs are records; P7 is not opened for acceptance.

P5 was accepted by the owner on 2026-12-05: gate A meets 18 of 19 P5 rows (NH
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

**Owner decision of 2026-12-11 on question 30** (entry "Owner decision on question 30"): **path N is
frozen; question 31 waits for the owner.**
- `saturation = "ifs_mixed"` is the model default; salinity 0.98 and snow on ice 0.5 are Earth-case
  settings. The energy-balance work has ended.
- Cost 29.5 min/yr on the idle machine (passes). No P1–P4 criterion that passed before fails.
- Earth slab 288.13 K (passes 284–292). Codron peak +1.75 / −1.66 PW against +3.1 / −3.0: fails, P6a
  stays open.

**Second owner decision of 2026-12-12 on question 31** (entry "Owner decision on question 31, second
part"): **no stop; question 31 waits for the owner.**
- The Ekman return flow takes the temperature of the cell it comes from (`ekman_return`, default
  "source"). New equilibrium: peak **+1.84 / −1.72 PW, still fails**; the other three P6a rows pass.
- The scheme equals the paper's equations to 7e-15. The shortfall is the atmosphere's: weaker mass
  transport (63–73 %) and a smaller temperature contrast (28–30 %). Proposal: record as not met and close.
- Earth slab 287.95 K with the merged build (replaces 288.13). P6b criterion 1 passes (layer uncoupled).
- The numerics choices (table in the entry) are settled at the opening of P7.

**Owner decision of 2026-12-10 on question 29** (entry "Owner decision on question 29"): **no stop;
question 30 waits for the owner.**
- The aquaplanet control of question 28 is bitwise identical to the P4 row 4 run (years 0–10):
  closed as P4 row 4.
- Path L T42 (path N + the question 28 longwave set + MACv2 aerosol) keeps 17 / 19 P5 rows; net
  TOA +0.66 W m⁻² from CERES (path N −1.68), by compensation; tropical 70 hPa +7 K.
- Idle machine: path L 34.2 min/yr (fails the cost row), radiation share 38.4 %; gate A 28.8 min/yr.
- By the rule both paths are proposed, with the requirements of each kind of freeze (question 30).

**Owner decision of 2026-12-09 on question 28** (entry "Owner decision on question 28"): **path N;
no stop.**
- One longwave fit with the 2×CO₂ bound (4.45) passes P3 offline with the ozone band in the RCE
  (+4.41 K). **Criterion 4 fails:** the T21 aquaplanet is not steady after 10 years.
- A control on current code without the set fails it too (299.5 K, +0.24 K/yr, against 286.5 K
  when question 10 was closed): question 29.
- Path N T42 (`ifs_mixed` + snow on ice 0.5 + salinity 0.98) keeps gate A's 17 / 19 P5 rows. Net
  TOA −0.83 W m⁻² against CERES +1.02; the rest is the tropical SW CRE.
- Freeze proposal and the closing knob (named, not run) wait for the owner (question 29).

**Owner decision of 2026-12-09 on question 27** (entry "Owner decision on question 27"): **stopped at
step 2.**
- Map of form B at 5 stratospheric heating weights, each with the 1-bar mean OLR within ±1.9 W m⁻² of
  RRTMG, plus the fallback (b799 base + ozone band). None passes every P3 criterion:
  - test 5 (2×CO₂ ΔOLR ≤ 5) fails at W_s ≥ 0.5;
  - the RCE 2×CO₂ warming (≤ 4.5 K) fails at W_s 0 and 0.5 and in the fallback.
- The stratospheric warm bias is now a recorded limitation (ruling 4).
- Kinne (2019) Table 3 clear-sky aerosol value recorded.
- Question 28 waits for the owner.

**Owner decision of 2026-12-09 on question 26** (entry 2026-12-09): **stopped at the SCM RCE.**
- The longwave package was fitted to RRTMG only. The stratospheric CO₂ term is not used by the
  fit (κ₀ at its lower bound); the base's own CO₂ term does the cooling.
- Base refit + two-part ozone band passes offline tests 1–7 and criterion 2, and halves the
  Earth heating error at 100–10 hPa. Its RCE settles at 295.38 K (283–293 K).
- Salinity (0.98) and the MACv2 aerosol are coded as options; one T21 record without the
  package.
- Question 27 waits for the owner.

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
| P6 Ocean (Ekman, reduced-gravity layer), coupled Earth | P6a: scheme and conservation done; **OHT peak row fails** (2.0 against 3.1 PW, question 19; rerun after the energy-balance correction, ruling 5); the correction: longwave ozone term fitted, base refit stopped (question 24), surface terms sized; 2026-12-08: humidity diagnosis done, ozone run stopped the combined run (question 25); question 25: T42 record with `ifs_mixed` + snow on ice keeps the P5 rows (G 1.38), net TOA 2.10 below CERES, stratosphere +6 to +14 K at 50–20 hPa from missing CO₂ cooling (question 26); question 26: longwave package fitted, fails the SCM RCE (295.38 K), salinity and MACv2 aerosol options added (question 27); question 27: no point of the trade-off map nor the fallback passes P3 (test 5 or the RCE CO₂ range), stratospheric bias recorded as a limitation (question 28); question 28: longwave fit with the 2×CO₂ bound passes P3 offline but fails criterion 4 (the aquaplanet), which current code fails too; path N T42 (`ifs_mixed` + snow + salinity) keeps 17 / 19 P5 rows, net TOA 1.85 below CERES; freeze proposal (question 29); question 29: aquaplanet closed as P4 row 4, path L T42 keeps 17 / 19 rows, N − CERES +0.66, idle cost 34.2 min/yr; freeze choice (question 30); **question 30: path N frozen, reruns pass, Earth slab 288.13 K; the Codron peak fails at equilibrium (+1.75 / −1.66 PW, question 31)**; **question 31, second part: return flow corrected, peak +1.84 / −1.72 PW still fails, three rows pass, Earth slab 287.95 K; proposal "record as not met and close"**; **P6a closed 2026-12-12, peak row recorded as not met (owner, question 32)**; P6b: go-ahead 2026-12-12; criterion 1 met at T42 (6.2 %), coupling in work; **2026-12-13: stopped at question 33 step 2, the layer's interior is friction-limited (10–45 % of Sverdrup), question 34**; T21 run to year 100 continuing; **2026-12-15: T42 equilibrated at year 50, 11 of 15 rows of criterion 2 (4 not met: three by ruling 3 of question 38, southern ice); close proposed (question 40)** |
| P7 Exoplanet gates | first scouting item: two of three humidity aborts traced to the longwave at low CO₂ and fixed (2026-12-14); question 39 |
| PV Vegetation–climate feedback (new 2026-12-07, between P7 and P8) | 2026-12-13 (branch `pv-vegetation`): item 1 (single-column tests) passes, item 2 (`mode = "off"` bitwise) regress PASS; no 3-D coupling yet |
| P8 Local statistics, downscaling, biomes, exports | not started |
| P9 Viewer | **V0 done 2026-12-07** (branch `p9-v0-explorer`, stacked on `explorer`): Explorer and Expert modes, timeline, 7 maps, climate chart, playback of saved runs. **V1 mostly done 2026-12-07** (branch `p9-v1-weather`, stacked on V0): weather stream (bitwise neutral), winds with isobars, ocean drift, heat transport, meteogram; P/PET and the monsoon annotation wait for papers (question 23). Screenshots `docs/figures/P9/` for the owner |
| P10 World generator | spec accepted 2026-12-07 (SPEC.md P10); **stages revised 2026-12-13** (plate history in place of the snapshot G1, import first; `docs/plans/p10-tectonic-history.md`, accepted by the owner's merge of PR #29 on 2026-12-15, which went into `p6b-q35`; brought to main by the review-fixes PR); G1–G3 run in parallel with the physics; not started |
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
  - *Note of 2026-12-12 (question 31): the −0.085 N m⁻² is too large. It scaled an M taken at 19° and
    used f there. Inverting the scheme at the paper's own peak (±16.9°) gives τ_x −0.067 N / −0.064 S
    with the corrected return flow. Entry "Owner decision on question 31, second part".*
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

## 2026-12-08 — Owner decision on question 25: Courant measures, T42 record run, longwave heating rates, ozone placement, bounded window fit, humidity proposal (branch `p6a-t42-mixed`)

**Decision** (2026-12-08, follows PR #17), in short:
- options (a) and (b) of question 25 in parallel; (c) is not run;
- the ozone term stays off in every 3-D run, and no default changes;
- the window-exponent refit of 2026-12-08 is not adopted (LW↓ rms at 0.3 bar was 8.05);
- ERA5 is the primary state reference, with R1 and R2 beside it;
- P6a stays open and P6b is not started.

**Outcome:** no stop condition fired.
- **Step 1:** the abort's Courant measure is the right one for the spectral model, and the P5
  record (0.838, never above 1.0) stands.
- **Step 2:** the T42 record run (`ifs_mixed` + `snow_on_ice` 0.5, no ozone, 1 + 5 years) keeps
  every P5 row of gate A, and G improves from 1.54 to 1.38.
  - Net TOA: from +4.47 to **−1.26** (cumulative, years 2–6), against CERES +1.02.
    `energy_diag` puts it 2.10 W m⁻² below CERES; gate A was 3.61 above.
  - PW 25.23 kg m⁻², against ERA5 24.27 and gate A 27.12: two thirds of the excess is gone.
  - **The stratosphere warms by about 5 K at 70–10 hPa**: 50 / 30 / 20 hPa go to +6.1 / +13.2 /
    +14.1 K against ERA5.
  - Gate A's stratosphere was 25–70 % too moist at 30–70 hPa, and that water cooled it, a
    compensating error. The mixed rule leaves it 34–64 % too dry.
- **Step 3a:** the +11 to +13 K at 30–20 hPa is missing longwave cooling, mostly by CO₂
  (RRTMG CO₂ cools 2.35 K/day at 23 hPa). It is not the shortwave ozone heating and not the
  level spacing. No formula departs from its source.
- **Step 3b:** the ozone term's own placement barely moves in the joint fit (71 hPa, width
  0.80, against 64 hPa and 1.0). A gray window absorber cannot give ozone's emission cooling
  at 7–24 hPa at any placement; the smallest form that can is proposed (two-part ozone band).
- **Step 3c:** the window-exponent form with LW↓ rms at 0.3 bar ≤ 8 (7.99) passes every
  offline P3 criterion as written. Not adopted.
- **Step 4:** proposal only. The 850 hPa excess comes from the large-scale condensation
  removing water only at grid saturation.
- **Step 5:** both T21 records keep 17 of 19 rows (the control has 16). The trigger at 0.80
  adds +1.55 W m⁻² on the new state.

### Step 1: the two Courant measures (no code changed)

**What each one measures** (code: `primitive/health.rs`, `primitive/tendencies.rs` `explicit` /
`column_row`, `toyclim-headless/src/main.rs`):

| | health monitor (`run_health.json`, the abort) | log line "max Courant" |
|---|---|---|
| formula | C = \|v\| Δt √(M(M+1)) / a, \|v\| = √(u² + v²) | C = (\|u\| / cos φ) Δt · nlon / (2π a) |
| components | both wind components | zonal wind only |
| length scale | the spectral truncation: the shortest resolved wavelength 2πa / √(M(M+1)), the same at every latitude | the grid spacing at the latitude, 2πa cos φ / nlon |
| time step | Δt (20 min T21, 15 min T42) | Δt |
| levels | all 26 full levels | all 26 full levels |
| sampling | every step, the n-level winds of the dynamics | the single step at which output is written (every 5 days in the record runs) |
| kept | maximum with level, latitude, day; steps > 0.8 and > 1.0; longest run > 1.0; daily maxima | one value per output in the log |

- **Check of the reading:** the log values of a 6-hourly run from the T21 control restart are
  reproduced from the u snapshots by the second formula (0.676 / 0.652 / 0.655 / 0.648 logged,
  0.676 / 0.653 / 0.655 / 0.647 recomputed; `scratchpad` run, not kept).
- **At the equator the two differ only by the scale:** nlon / (2π √(M(M+1))) = 0.474 (T21),
  0.479 (T42); the log line would read half the health value. **Toward the poles the log line
  grows as 1 / cos φ:** on the last Gaussian row cos φ = 0.074 (T21, 85.8°) and 0.037 (T42,
  87.9°), i.e. ×13.5 and ×26.8.
- **Where the maxima sit** (from 6-hourly u, v snapshots, continued from the control restarts):

  | | T21 control, 90 days, 360 snapshots | T42 gate A, 30 days, 120 snapshots |
  |---|---|---|
  | health measure, max over snapshots | 0.409 (run record over all steps 0.413) | 0.719 (record 0.726) |
  | its location | σ 0.14–0.19 (levels 10–12), median 36° latitude: the jet cores | levels 10–13, median 40°: the jet cores |
  | log measure, max over snapshots / mean | 0.866 / 0.439 | 2.536 / 1.399 |
  | its location | the last Gaussian row (85.8°) in 355 of 360 snapshots, any level | 87.9° in 120 of 120 |
  | largest log value | u 33.4 m s⁻¹ at 85.8°, level 4 (health 0.375 at that time) | u 32.8 m s⁻¹ at 87.9°, level 14 (health 0.536) |

  In the full gate A log (439 lines, 6 years) the log line exceeds 1.0 in 397 lines and reaches
  3.44; the health record over the same 210 384 steps has a maximum of 0.838 and no step above
  1.0. The 0.83–1.12 log-line peaks of the T21 record runs of 2026-12-08 are the same polar-row
  quantity (T21 control 1.033 at day 1015).
- **Which one is right for this model:** the advection is spectral. A spherical harmonic Y_n^m
  has its local zonal wavenumber m / (a cos φ) bounded by √(n(n+1)) / a (it is evanescent
  poleward of cos φ = m / √(n(n+1))), so the largest advective frequency anywhere is |v|
  √(M(M+1)) / a — the health formula. For solid-body rotation the exact eigenvalues are
  m u_eq / a ≤ M u_eq / a, slightly below it. The log line's grid spacing at 85–88° is not a
  resolved scale of the spectral model; it is a grid-point-model formula and overstates the
  stability limit by 1/cos φ near the poles while understating it by about 2 at the equator.
- **Not in either measure: the vertical advection**, which is explicit (centred, Simmons &
  Burridge) in the dynamics. Estimated from σ̇ at the half levels (column continuity from u, v,
  δ and ∇ln p_s of 6-hourly snapshots, `scratchpad/tools/vert_courant.py`), |σ̇| Δt / Δσ_full:
  at most **0.23** at T21 (30 days, half level σ 0.21) and **0.45** at T42 (30 days, σ 0.18).
  Below the horizontal maxima (0.41 / 0.72 in the same windows) at every half level.
- **Answers:**
  - The abort uses the health measure (`RunHealth::record_winds`, `courant_abort` = 24
    consecutive steps above 1.0).
  - The P5 record "maximum 0.838, never above 1.0" (`docs/progress/P5.md`, gate A run-health
    table) is the health measure: spectral, every step, both components, all levels.
  - **The record stands.** The abort's measure does not understate the horizontal Courant
    number of the spectral advection; the vertical Courant number, which neither measures, is
    below it. No stop condition.
  - **Correction to 2026-12-08:** that entry called the log line a "5-day maximum". It is a
    single-step sample at each output, of the grid-point formula above.
- **Consequence for the stop rule of this round** ("log-line maximum exceeds the control's by
  more than 0.2"): the log line is dominated by the zonal wind on the last Gaussian row and is
  reported as asked, with the health measure beside it.

### Step 2: T42 record run (`cases/bench/humid/t42_mixed_snow.toml`, `out/q25/t42/mixed_snow`)

- **Set-up:** gate A with `saturation = "ifs_mixed"`, `snow_on_ice` 0.5 and the moisture
  budget; no ozone; Courant abort on.
  - Length and scoring as the P5 gate: 1 + 5 years, scored on years 2–6.
  - Compared with gate A (`out/p5/H/gates/gate_a`) by:
    - `record_compare.py --years 2 6` (new option, default unchanged);
    - `p5_rows.py`, `humidity_bias.py --years 2 6 --lon-stride 2`, `moisture_budget.py`.
  - Outputs under `out/q25/cmp/`, `out/q25/rh/`.

**Energy balance against CERES EBAF** (`energy_diag.py`, maps of years 2–6; terms are
model − CERES contributions to the net TOA):

| quantity | gate A | mixed + snow | Δ |
|---|---|---|---|
| net TOA, cum. integral, years 2–6 [W m⁻²] (CERES +1.02) | +4.47 | **−1.26** | −5.71 (years 2…6: −5.17, −5.73, −5.69, −6.16, −5.79) |
| dN against CERES | +3.61 | **−2.10** | −5.71 |
| — clear-sky SW reflection | +2.96 | +1.80 | −1.16 |
| — SW CRE | −7.25 | −4.34 | +2.92 |
| — clear-sky OLR | +6.76 | +1.44 | −5.32 |
| — LW CRE | +1.22 | −0.92 | −2.15 |
| OLR / clear-sky OLR | 232.39 / 259.38 | 239.85 / 264.70 | +7.47 / +5.32 |
| cloud cover | 0.677 | 0.672 | −0.006 |

- **Where the −2.10 sits:** the 20°S–20°N band contributes −6.01, from SW CRE −6.08 (the
  tropical clouds reflect 18 W m⁻² more than CERES in the band mean). The southern ocean
  partly offsets it: 65–40°S +2.13, 90–65°S +0.65.
- **By surface:** ocean −0.81, land −1.30.
- The year-by-year net TOA is steady: −1.08, −1.29, −1.13, −1.28, −1.41 for years 2–6.
- The T21 effects (step 5) carry over to T42 almost unchanged: −6.41 at T21 against −5.71
  here.

**P5 rows** (`out/q25/cmp/p5_rows_t42.md`):

| P5 row | gate A (T42) | mixed + snow (T42) |
|---|---|---|
| global P 2.4–3.4 | ✓ 3.16 | ✓ **3.39** |
| zonal P corr ≥ 0.85 | ✓ 0.876 | ✓ 0.888 |
| tropical peak 5–9 | ✓ 6.79 at 7° | ✓ 7.01 at 7° |
| subtropical minima < 2.5 | ✓ 1.88 / 1.90 | ✓ 2.18 / 2.16 |
| P map corr ≥ 0.60 | ✓ 0.797 | ✓ 0.806 |
| land T2m RMSE ≤ 4.5 K | ✓ 3.80 (bias +3.04) | ✓ **2.65** (bias +1.70) |
| Jul−Jan T2m corr ≥ 0.90 | ✓ 0.976 | ✓ 0.986 |
| Jul−Jan amplitude 0.75–1.3 | ✓ 0.933 | ✓ 0.955 |
| SLP DJF/JJA corr ≥ 0.60 | ✓ 0.899 / 0.944 | ✓ 0.903 / 0.958 |
| jets 200 hPa 30–55 at 25–45° | ✓ 41.3 at 38°, 47.2 at −35° | ✓ 39.6 at 38°, 44.2 at −32° |
| monsoon ≥ 3 | ✓ 15.51 | ✓ 14.62 |
| Köppen main ≥ 60 % | ✓ 0.747 | ✓ 0.730 |
| named regions | ✓ all | ✓ all |
| diurnal range | ✓ 12.2 / 0.46 | ✓ 12.1 / 0.50 |
| NH snow Feb/Aug | ✗ 27.9 / 0.9 | ✗ 30.0 / 1.3 |
| G ≤ 2.0 | ✓ 1.54 | ✓ **1.38** |
| energy closure ≤ 0.5 | ✓ 0.02 | ✓ 0.01 |
| water closure ≤ 1e-3 | ✓ 7.6e-07 | ✓ 7.0e-08 |
| cost ≤ 30 min/yr | (P5 record 27.8, idle) | not measured idle (see below) |

- **No scored row changes state.** Gate A is 18 / 19 with its idle cost record. The run is
  17 / 19 plus the cost row, which was not measured idle.
- The tool's own cost figure reads the wall time, which was contended in both runs. For gate A
  it gives 46.6 against its idle record of 27.8; for this run, 41.8 (15 043 s for 6 years,
  8 threads, with the T21 runs and the fits on the other threads until 12:54 UTC).
  The new run is therefore not slower; an idle measurement was not made.
- **Rows that moved:**
  - global P rose to 3.39, 0.01 below the limit;
  - the subtropical minima rose by 0.3 (still < 2.5);
  - land T2m RMSE fell from 3.80 to 2.65;
  - G fell from 1.54 to 1.38.

**Precipitation** (GPCP 2.69 mm/day):
- Global: 3.39, against gate A 3.16.
- **Convective share of the surface precipitation:** 0.170 (0.58 of 3.39), against gate A
  0.210 (0.66 of 3.16). At 10°S–10°N: 1.33 of 5.05, against 1.67 of 4.75.
- **Subtropical minima:** 2.18 / 2.16, against gate A 1.88 / 1.90.
- Evaporation 3.38 (+0.23).
- **Moisture budget at 10°S–10°N** [mm/day]: boundary layer +4.36, convection −1.33, large
  scale −3.72, advection +0.72. Large-scale condensation is the main sink in every band, as at
  T21.

**State against ERA5** (annual, years 2–6; the 100–10 hPa levels from `tools/era5_strat.py`,
the rest from WB2 as before):

| p [hPa] | T−ERA5 gate A | T−ERA5 run | T−R1 / T−R2 run | q/ERA5 − 1 gate A | q/ERA5 − 1 run | RH mixed run / ERA5 |
|---|---|---|---|---|---|---|
| 10 | −2.3 | **+2.8** | +2.4 / +2.8 | −3 % | −64 % | 0 / 0 |
| 20 | +8.8 | **+14.1** | +14.2 / +14.2 | +12 % | −58 % | 0 / 1 |
| 30 | +7.9 | **+13.2** | +13.1 / +13.3 | +25 % | −53 % | 0 / 2 |
| 50 | +1.2 | **+6.1** | +6.0 / +6.1 | +49 % | −42 % | 1 / 2 |
| 70 | −2.7 | +1.4 | +1.0 / +1.0 | +72 % | −31 % | 7 / 13 |
| 100 | −5.2 | −2.3 | −3.2 / −3.2 | +112 % | −14 % | 30 / 18 |
| 150 | −7.3 | −5.6 | −6.5 / −6.4 | +157 % | +4 % | 48 / 19 |
| 200 | −5.2 | −5.0 | −5.9 / −5.8 | +112 % | −5 % | 60 / 24 |
| 300 | −0.4 | −1.6 | −2.3 / −2.3 | +67 % | 0 % | 56 / 32 |
| 500 | +0.2 | −0.8 | −0.8 / −0.7 | +36 % | +11 % | 50 / 37 |
| 700 | −0.2 | −1.0 | −1.0 / −1.0 | +22 % | +12 % | 59 / 46 |
| 850 | −0.4 | −1.0 | −1.2 / −1.3 | +20 % | +17 % | **80 / 63** |
| 925 | +1.2 | +0.7 | +0.1 / −0.1 | +11 % | +7 % | 79 / 77 |
| 1000 | +0.8 | +0.4 | −0.1 / −0.6 | +2 % | −1 % | 74 / 76 |

- **By band, T − ERA5 at 50 / 30 / 20 hPa (gate A → run):**

  | band | 50 hPa | 30 hPa | 20 hPa |
  |---|---|---|---|
  | 20°S–20°N | −0.5 → +5.2 | +3.8 → +9.8 | +3.3 → +9.1 |
  | 40–65°N | +2.5 → +6.5 | +10.6 → +15.2 | +12.1 → +16.9 |
  | 65–90°N | +9.1 → +13.7 | +20.9 → +25.3 | +22.3 → +26.7 |
  | 65–40°S | +5.1 → +8.9 | +14.9 → +18.8 | +16.8 → +20.8 |
  | 90–65°S | +14.3 → +18.8 | +28.4 → +32.6 | +31.4 → +35.4 |

  R1 and R2 agree with ERA5 within 1 K at these levels (largest gap: 90–65°S, where R1 is
  0.8–0.9 K warmer than ERA5 at 30–20 hPa).
- **Reading:**
  - The run is 1.5–5 K warmer than gate A at every level from 100 to 10 hPa, in every band.
  - The stratospheric water fell from +12 to +72 % (gate A, 20–70 hPa) to −31 to −64 %. In
    gate A that excess water emitted and cooled the stratosphere: RRTMG's stratospheric H₂O
    cools 0.24–0.36 K/day at 7–52 hPa on the drier T21 control (3a). Its removal accounts for
    the warming.
  - **Gate A's colder stratosphere was a compensating error.** The underlying gap is the
    missing CO₂ cooling (3a).
  - ERA5's stratospheric water includes methane oxidation, which the model does not have. The
    q deficit growing with height (−14 % at 100 hPa, −64 % at 10 hPa) is consistent with that
    (not verified against a source).
  - Tropopause 100–200 hPa: from −5.2 / −7.3 / −5.2 to −2.3 / −5.6 / −5.0, better.
  - Upper troposphere: q excess gone (300 hPa 0 %); RH at 150–250 hPa still 2–2.5 times ERA5.
  - 850 hPa: q +17 %, RH 80 against 63, almost unchanged (gate A 81).
- **Precipitable water:** 25.23 kg m⁻² (gate A 27.12, ERA5 24.27): from +2.85 to +0.96. By band
  (Δ against gate A): tropics 40.92 (−3.02), 40–65°N 15.16 (−1.68), 65–90°N 8.10 (−1.87).

**Run health (both Courant measures):**

| | gate A | mixed + snow |
|---|---|---|
| health (spectral, every step; the abort's measure): max | 0.838 | 0.850 (day 1699, 37.7°S, σ 0.14, 142 m s⁻¹) |
| steps > 0.8 / > 1.0 | 250 / 0 | 33 / 0 |
| log line (grid zonal, one step per output): max | 3.440 | 3.283 (−0.16) |
| log lines > 1.0 | 397 of 439 | 393 of 439 |
| energy / water closure | | −0.011 W m⁻² / −1.2e-06 mm/day |

The abort did not fire, and the log-line maximum is below the control's, so neither stop
condition fired.

**Figure `docs/figures/q25/t42_bias_era5.png`** (opened):
- Four panels, gate A (blue) and the run (red), years 2–6; global on the left, 20°S–20°N on
  the right.
- **Top, T − ERA5:** the run's curve lies to the right of gate A's above 150 hPa, by about 5 K
  at 70–10 hPa; it peaks at +14 K at 20 hPa globally and +10 K at 30 hPa in the tropics. Below
  300 hPa it is 0.5–1.5 K colder than gate A.
- **Bottom, q / ERA5 − 1:** gate A's large excess (peak +157 % global, +130 % tropics at
  150 hPa) is gone. The run lies near 0 from 300 to 150 hPa, at +10–17 % from 850 to 400 hPa,
  and turns negative above 100 hPa (−64 % at 10 hPa).

### Step 3: longwave, offline

#### 3a. Heating rates against RRTMG (`tools/heating_rates.py`, `out/q25/hr/t21_control`)

- **Columns:** the T21 control (`out/humid/t21/budget`, the run that carries the +11 to +13 K at
  30–20 hPa), 8 snapshots of years 2–3 × every 8th longitude × 32 latitudes = 2048 columns,
  1024 sunlit. Clear sky, surface to the model top (σ = 0). Diurnal and seasonal means through
  the fixed-UTC snapshots. RRTMG: CO₂ 400 ppm, APE gases and ozone, the same albedo.
- **Gas split of RRTMG:** each gas's term is RRTMG minus RRTMG without that gas (overlap
  included in each).
  - longwave: ozone, CO₂, and water above 100 hPa;
  - shortwave: ozone.
- **Level spacing:** every layer split into 4 and averaged back. **FDH:** the scheme difference ÷
  RRTMG's damping rate for +1 K above 100 hPa.
- **Global mean [K/day]:**

  | p [hPa] | scheme total | RRTMG total | LW scheme − RRTMG | SW scheme − RRTMG | RRTMG LW: CO₂ / O₃ / H₂O above 100 hPa | SW ozone: scheme / RRTMG | spacing (scheme / RRTMG) | FDH ΔT [K] | run T − ERA5 [K] |
  |---|---|---|---|---|---|---|---|---|---|
  | 7 | −0.09 | +0.71 | +1.76 | −2.56 | −1.90 / −0.27 / −0.17 | 0.44 / 2.71 | 0.00 / +0.15 | −12.5 | (10 hPa: +2.3) |
  | 14 | −0.12 | −1.52 | **+2.58** | −1.18 | −2.76 / −0.47 / −0.24 | 0.76 / 1.71 | +0.02 / +0.19 | **+16.3** | (20 hPa: +13.5) |
  | 23 | −0.15 | −1.64 | **+1.77** | −0.28 | **−2.35** / −0.12 / −0.33 | 0.88 / 0.99 | +0.02 / +0.11 | **+20.1** | +13.5 (20) / +11.4 (30) |
  | 36 | −0.14 | −0.78 | +0.52 | +0.13 | −1.39 / +0.27 / −0.36 | 0.79 / 0.55 | +0.01 / +0.03 | +12.7 | +11.4 (30) |
  | 52 | −0.07 | −0.07 | −0.25 | +0.25 | −0.60 / +0.39 / −0.32 | 0.62 / 0.30 | 0.00 / −0.01 | 0.0 | +2.4 (50) |
  | 68 | −0.01 | +0.22 | −0.49 | +0.27 | −0.15 / +0.31 / −0.24 | 0.47 / 0.16 | −0.01 / −0.01 | −8.2 | −2.9 (70) |
  | 83 | 0.00 | +0.25 | −0.50 | +0.24 | +0.01 / +0.23 / −0.22 | 0.37 / 0.09 | −0.01 / −0.01 | −6.5 | |
  | 98 | −0.05 | +0.20 | −0.44 | +0.19 | +0.02 / +0.19 / +0.21 | 0.30 / 0.07 | −0.01 / −0.01 | — | −5.0 (100) |

  **Rerun after review (PR #18):** the columns first took the Sun at s·Δt; `radiation_attrib.py`
  uses (s − 1)·Δt, the start of the step. Rerun with that time (`out/q25/hr/t21_control_v2`,
  `out/q25/o3fit_v2`):
  - the longwave terms and the 3b ozone fits are identical;
  - the shortwave differences move by ≤ 0.08 K/day;
  - the FDH moves by ≤ 0.2 K at 14–100 hPa globally (≤ 0.5 K in the tropics).
  The tables and the figure are from the first run.
  Above about 5 hPa the comparison has no meaning for the bias. The top layer (0–4.8 hPa) gets
  0.07 K/day of SW ozone heating in the scheme against 7.0 in RRTMG, and its damping rate is
  tiny, so the FDH is undefined there. The ERA5 comparison stops at 10 hPa.
- **By band, at 23 hPa:**

  | band | LW scheme − RRTMG | FDH ΔT | run T − ERA5 (20 / 30 hPa) |
  |---|---|---|---|
  | 20°S–20°N | +1.30 | +12.8 | +8.6 / +7.2 |
  | 40–65°N | +2.17 | +26.4 | — |
  | 65–90°N | +2.70 | +33.2 | — |
  | 90–65°S | +3.21 | +35.5 | — |

  The R1 bias at 20 / 30 hPa is +15.9 / +13.5 at 40–65°N, +25.4 / +23.2 at 65–90°N and +33.0 /
  +30.1 at 90–65°S. The FDH estimate follows the observed pattern: smallest in the tropics, largest
  over the poles.
- **Which term carries the +11 to +13 K at 30–20 hPa: missing longwave cooling, mostly CO₂.**
  - **The scheme's stratosphere sits in radiative balance:** total heating 0 to −0.15 K/day
    from 100 to 7 hPa.
  - **RRTMG on the same temperatures cools 14–36 hPa by 0.8–1.6 K/day.** That is
    1.8–2.6 K/day more longwave cooling than the scheme has at 14–23 hPa.
  - RRTMG's CO₂ alone cools 2.35 K/day at 23 hPa. Its ozone emission (−0.12 to −0.47 at
    14–23 hPa) and the stratospheric water (−0.24 to −0.33) are smaller.
  - In the semi-gray scheme CO₂ is a gray opacity term of the rest and window bands, scaled with
    ln(CO₂/360 ppm) (0.11 of its opacity at 400 ppm). Question 11 found its stratospheric
    behaviour wrong in the other direction too: under 2×CO₂ it cools the stratosphere far more
    than RRTMG (−7.5 K at 14 hPa in the SCM against −1.7 K).
  - **Shortwave:** the scheme heats 37–100 hPa by 0.13–0.27 K/day more than RRTMG and
    14–23 hPa by 0.3–1.2 less. Its ozone sits at 64 hPa (Gaussian width 1 in ln p), RRTMG's
    higher. At 30–20 hPa the SW works against the warm bias, not for it.
  - **Level spacing:** the ×4 split changes the heating by ≤ 0.02 (scheme) and ≤ 0.19 K/day
    (RRTMG) at 7–100 hPa, an order smaller than the longwave difference. **Not the cause.**
  - **FDH:** the scheme difference is worth +12.7 / +20.1 / +16.3 K at 36 / 23 / 14 hPa, against
    the run's +11.4 (30 hPa) and +13.5 (20 hPa) against ERA5. At 70–100 hPa the scheme cools
    0.44–0.50 K/day more than RRTMG, an FDH of −6 to −8 K. The run is 3–5 K too cold there:
    the missing ozone LW absorption, which RRTMG puts at +0.19 to +0.31 K/day.
- **The CO₂ band of question 11** (`lw_co2_band`, band3 of 2026-11-22, Jeevanjee et al. 2021),
  offline variant on the same columns:
  - It adds cooling where it is missing: −1.88 K/day at 23 hPa and −3.58 at 14 hPa.
  - It removes cooling at 36–100 hPa (+0.4 to +0.8 K/day).
  - FDH with the band: −5.3 / −25.3 K at 23 / 14 hPa (overshoot), and +21 / +24 / +17 K at
    36 / 52 / 68 hPa (worse than now).
  - Its band-centre emitting level is a single gray level, so the cooling it moves lands as a
    narrow layer. It does not fix the profile.
- **Source check (stop condition):** no departure found.
  - Each term follows its cited form: the gray two-band longwave after Geen et al. (2016), the
    CO₂ band after Jeevanjee et al. (2021) as transcribed, the ozone Gaussian of the P3
    calibration.
  - The missing stratospheric CO₂ cooling is the gray form's structure; question 11 already
    recorded it (2×CO₂ stratospheric cooling −7.5 K at 14 hPa in the SCM against RRTMG −1.7).
    It is not a transcription error.
- **Figure `docs/figures/q25/heating_rates_t21.png`** (opened). Two rows (global, 20°S–20°N) of
  three panels, 300–2 hPa:
  - **Left:** the scheme's total heating (blue) hugs zero through the stratosphere. RRTMG's
    (black) is negative from 10 to 40 hPa, with a minimum of −1.6 (global) / −1.0 K/day
    (tropics) near 20 hPa, and rises to +7 K/day at the top from SW ozone. The scheme's SW
    ozone peaks at 0.9 K/day near 25 hPa; RRTMG's grows upward.
  - **Middle:** the LW difference (red) is +2 to +2.6 K/day at 10–25 hPa and −0.5 at
    50–100 hPa. RRTMG's CO₂ cooling (green dots) mirrors it above 40 hPa. The CO₂-band
    variant (green dash-dot) reaches −3.6 at 14 hPa. The level-spacing line (grey) stays near
    zero.
  - **Right:** the FDH ΔT (red) runs +13 / +20 / +16 K at 36 / 23 / 14 hPa, next to the run's
    ERA5 bias (black dashed, +11 to +13 K). Both turn negative below 50 hPa. The CO₂-band FDH
    (green) swings from +24 at 50 hPa to −25 at 14 hPa.

#### 3b. Ozone term: its own placement (`[radiation] lw_ozone_p`, `lw_ozone_width`; `tools/fit_lw_ozone_profile.py`, `out/q25/o3fit`)

- **New option** (`physics/radiation/semigray.rs`, `world.rs`):
  - The longwave ozone term gets its own centre pressure and ln-p width. Each one unset = the
    shortwave value, which is exactly the old code path. No case sets them.
  - Unit test `lw_ozone_own_placement`: the same values reproduce the old term; with its own
    values the term keeps the column total, only the window band changes, and energy closes.
- **Targets, on the 2048 columns of 3a:** RRTMG(ozone) − RRTMG(no ozone), as the per-column OLR
  effect and the band-mean LW heating at the layers above 200 hPa.
- **Weights, stated in the tool before fitting:**
  - a column-rms OLR error of 1 W m⁻² counts as much as a band-profile rms heating error of
    0.1 K/day;
  - base LW knobs: P3; SW unchanged;
  - Nelder-Mead from three starts.

| fit | τ | p [hPa] | width | ΔOLR scheme / RRTMG | column rms | OLR residual by band, 90S→90N | heating rms above 200 hPa [K/day] |
|---|---|---|---|---|---|---|---|
| question 22 (SW placement) | 0.0438 | 64.3 | 1.00 | −6.70 / −6.73 | 0.80 | +0.40, +0.85, +0.17, −0.78, 0.00, +0.90, +0.80 | 0.24 |
| **joint** | 0.0422 | 71.1 | 0.80 | −6.68 / −6.73 | 0.81 | +0.32, +0.86, +0.21, −0.76, +0.04, +0.92, +0.77 | **0.235** |
| OLR only (reference) | 0.0377 | 3.7 | 0.21 | −6.72 | 0.56 | −0.32 … +0.60 | 2.35 |
| heating only (reference) | 0.0573 | 92.3 | 1.00 | −8.63 | 2.16 | −0.6 to −2.9 | 0.236 |

- **Global-mean ozone LW heating [K/day]:**

  | p [hPa] | 7 | 14 | 23 | 36 | 52 | 68 | 98 | 136 | 188 |
  |---|---|---|---|---|---|---|---|---|---|
  | RRTMG | −0.27 | −0.47 | −0.12 | +0.27 | +0.39 | +0.31 | +0.19 | +0.13 | +0.09 |
  | question 22 term | +0.14 | +0.12 | +0.17 | +0.28 | +0.32 | +0.29 | +0.20 | +0.12 | +0.06 |
  | joint fit | +0.03 | +0.06 | +0.13 | +0.27 | +0.36 | +0.35 | +0.25 | +0.14 | +0.06 |

- **Reading:**
  - **The placement was not the fault.** The question 22 term already matches RRTMG's ozone LW
    heating at 36–200 hPa (warming of 0.2–0.4 K/day, which RRTMG has too). The joint refit
    barely moves it (71 hPa, width 0.80).
  - The 50–30 hPa warming of the 2026-12-08 ozone run is what ozone's longwave does in RRTMG on
    that state. The run was already too warm there because of the missing CO₂ cooling (3a).
  - **A gray window absorber cannot give the emission-side cooling.** In every fit its heating
    stays ≥ 0 at 7–24 hPa, where RRTMG has −0.12 to −0.47 K/day. The upwelling window
    radiance it absorbs (brightness 260–290 K) outweighs its emission at the local 210–240 K,
    at any placement.
  - The OLR-only fit shows the trade: it puts a thin absorber at 3.7 hPa and heats it by
    several K/day.
- **Smallest form that can** (proposal, not coded):
  - Split the 9.6 µm interval out of the window as its own band: a Planck fraction of about
    0.05–0.06 of σT⁴ near 250 K for 980–1100 cm⁻¹, to be computed with the window's Planck
    table.
  - Give it two sub-bands like `lw_strong_share`:
    - a strong core, opaque above about 20 hPa, which emits to space from the warm upper
      stratosphere and cools it;
    - weak wings, thin, which absorb the upwelling radiance below 30 hPa and warm 30–100 hPa.
  - Parameters: core share, core τ, wing τ (the core and wings sharing the ozone profile), fitted
    to the same two targets.
  - This is a new term, so it waits for a ruling. It would fix 0.1–0.5 K/day at 7–24 hPa. **The
    larger missing cooling at 14–36 hPa is CO₂'s (1.4–2.8 K/day), which no ozone form can
    supply.**

#### 3c. Window-exponent form with LW↓ rms at 0.3 bar ≤ 8.0 as a hard bound

- **Method:**
  - `calibrate_radiation.py --window-n --mean-1bar-scale 0.25` (the s 0.25 point of 2026-12-08)
    with the new `--lwdn-max PS RMS`: a one-sided penalty, (excess) / 0.002 W m⁻², added to the
    residuals and checked after the fit.
  - Started from the 2026-12-08 window fit. A first run with the limit 8.0 ended at
    8.0000025, on the boundary but strictly above it, so it was refitted with the limit 7.99
    from there (`out/q25/win/cal_m0.25_b799`).
  - Tests 4–7 with `radiation_report_knobs` on `out/q25/win/b799_knobs.toml`; RCE with the P3
    RCE case and these knobs (`out/q25/win/rce_{400,800}_b799`).
- **Knobs:** `lw_n` 0.7714, `lw_n_window` 0.3289. The rest are within 1 % of the 2026-12-08
  window fit (`calibration.json`).

| P3 criterion | limit | P3 defaults | window s 0.25 (2026-12-08) | **window s 0.25, LW↓(0.3 bar) ≤ 8** | verdict |
|---|---|---|---|---|---|
| 1 structure (tests 1–3) | code tests | pass | pass | pass (same code) | pass |
| 2 OLR rms at 0.3 / 0.5 / 1 bar | ≤ 4 | 2.95 / 2.57 / 4.86 | 3.25 / 3.14 / 2.77 | **3.26 / 3.13 / 2.78** | pass |
| 2 LW↓ rms at 0.3 / 0.5 / 1 bar | ≤ 8 each | 8.99 / 5.11 / 5.30 | 8.05 / 5.75 / 4.11 | **7.99 / 5.74 / 4.12** | **pass** |
| 2 SW absorption, rms relative (no ozone / ozone) | ≤ 10 % | pass | 7.3 / 8.2 % | 7.3 / 8.2 % (unchanged, --lw-only) | pass |
| test 4: OLR(288 K) within 8 of 251.1; slope 265–300 K 1.7–2.5 | | 246.19, 1.716 | 249.60, 1.726 | **249.60, 1.726** | pass |
| test 5: 2×CO₂ ΔOLR 2.5–5 | | pass | 4.80 | **4.80** | pass |
| test 6: absorption 0.17–0.24, albedo 0.107 ± 0.015 | | pass | 0.196, 0.116 | 0.196, 0.116 | pass |
| test 7: spectrum shift (no ozone, Earth) | | pass | pass | pass | pass |
| 3 RCE T_s 283–293 K, 400 / 800 ppm | | 287.45 / 291.54 | 285.49 / 289.54 | **285.49 / 289.53 (+4.05)** | pass |
| 4 aquaplanet | 3-D | — | — | not evaluable offline | — |
| 5 cost | | 21 % | same code | same code | pass |

- **Other numbers (not P3 criteria):**
  - 1-bar mean OLR residual −1.02 (question 22 target ±1, just outside);
  - dOLR/dT_s 270–300 K 1.70 (RRTMG 1.92);
  - ΔOLR 400 → 800 ppm at 290 K 5.13 (RRTMG 4.12);
  - OLR at 290 K, RH 0.75: 253.5 (RRTMG 255.1).
- **Every offline P3 criterion passes as written.** The bound costs almost nothing: 0.01 W m⁻²
  of OLR rms and 0.01 of LW↓ at 0.5 / 1 bar against the unbounded fit.
- Criterion 4 (aquaplanet) needs a 3-D run. **Nothing is adopted;** no case sets these knobs.

### Step 4: the lower-tropospheric humidity that `ifs_mixed` leaves (proposal only, no code)

**The state.** T21, years 2–3, RH at 850 hPa under the mixed rule, ERA5 63 % globally and 65 % at
20°S–20°N:

| run | RH 850 global / tropics | q / ERA5 − 1 at 850 hPa | convective share of P (10°S–10°N) | SW CRE change vs control |
|---|---|---|---|---|
| control | 83 / 83 | +26 % | 0.68 of 2.98 (1.34 of 4.5) | — |
| mixed + snow (5a) | 82 / 83 | +22 % | 0.65 of 3.18 (1.15 of 4.7) | +1.58 |
| mixed + snow + trigger 0.80 (5b) | 80 / 82 | +19 % | 1.07 of 3.11 (2.20 of 4.7) | +3.12 |
| rh_ref 0.8 (2026-12-08) | 83 / 83 | +26 % | 0.47 of 3.14 | +1.69 |

The moisture budget of 5a (mm/day, 10°S–10°N): boundary layer +4.55, convection −1.15, large-scale
condensation −3.54, advection +0.22. The large-scale condensation, which removes water only at
100 % grid-box RH, stays the main sink in every band. The 850 hPa excess is therefore the
removal pathway: the lower troposphere fills to grid-scale saturation before it rains. The
saturation curve is not the cause there (the curves agree within 3 % at 285–300 K, and the
mixed rule moved RH 850 by one point).

**Candidates with a published source.** Expected effects are my estimates, with the reasoning
given; none was run.

| # | change | source | RH 850 | low cloud | SW CRE (net TOA) |
|---|---|---|---|---|---|
| a | **Large-scale condensation below saturation:** relax q towards RH_lsc(σ) q_sat with τ_lsc = 4 h wherever RH > RH_lsc(σ) = 0.9 + 0.1 (σ² − 1) (0.87 at σ 0.85, 0.80 at σ 0) | SPEEDY v41 (Molteni & Kucharski, ICTP), appendix B.3 eqs. 22–24 and the parameter table (read, `reference/raw/papers/speedy/`) | largest of the list: grid points now held at 100 % are capped near 87 %; the mean RH 850 is 82, so it falls by the saturated share times about 13 points, of order −3 to −8 | **down strongly:** the model's RH cloud (Sundqvist form, RH_c 0.82 at the surface) gives a fraction of 1 at saturation but 1 − √((1 − 0.87)/(1 − 0.82)) ≈ 0.15 at 87 %; the LTS stratus is unaffected | weaker by several W m⁻² up to more than 10 unless the cloud RH is made relative to RH_lsc (SPEEDY does that: RH_cl 0.30 → RH′_cl 1.0, eqs. 26–28); a cloud change, so it reopens the frozen cloud knobs |
| b | **Salinity on the ocean q_sat:** q_s = 0.98 q_sat(T_s) | IFS Cy41r2 Part IV §8.10.3 eq. 8.161, after Sverdrup et al. (1942) (read) | −1 to −2 points: the IFS text says the 2 % equals about 13 % of the air–sea humidity difference; evaporation (3.18 against GPCP precipitation 2.69) should fall by a few per cent | small decrease (through RH) | +0.3 to +1 W m⁻² (fewer low clouds), clear-sky OLR up slightly (less water) |
| c | **Frierson (2007) shallow convection** ("shallower", the question 13 gap; implemented, off) | Frierson (2007) JAS 64, §2c eqs. 7–9 (transcribed 2026-11-22) | **up or unchanged:** it carries boundary-layer water to 850–700 hPa. The P4 Earth T42 pair (old physics, `out/p4/earth_amip_t42` against `out/p4/shallow_score/earth_amip_t42`): PW 23.9 → 25.4 kg m⁻² | cover 0.56 → 0.45 in that pair | +7 to +9 W m⁻² net TOA in that pair (+2.5 → +11.3); zonal precipitation correlation 0.820 → 0.663, G 1.90 → 2.04. Not a remedy for the PW excess |
| d | **SPEEDY shallow convection** between the two lowest layers (moisture flux F* q_sat max(RH_N − RH_N−1, 0), F* = Δp_N / (g τ_shc), τ_shc 6 h; condition MSE_N > MSS_N−1) | SPEEDY v41 B.8 eqs. 64–67 (read) | small: in L26 the two lowest layers are σ 0.99 and 0.97, below 850 hPa; it dries the surface layer and moistens the one above. A version over the boundary layer would need a mapping the source does not give | small | small |
| e | **Deep-convection trigger** `bl_trigger_rh` 0.80 (logged range 0.80–0.90) | SPEEDY v41 B.2 eq. 8 (RH_cnv 0.9); ICOADS | measured: −2 points (5b against 5a), −1 in the tropics | cover −0.01 | measured SW CRE +1.54, net TOA +1.55 on the new state |
| f | **SBM reference RH** `rh_ref` 0.8 | Frierson (2007) §4b range 0.5–0.8 | measured: 0 | — | measured SW CRE +1.69, net TOA −1.50 |

**Not candidates:** re-evaporation of rain is not modelled (`[condensation] reevaporation` is
not implemented); adding it would moisten the lower troposphere, the wrong sign. A boundary-layer
nonlocal term (Holtslag & Boville 1993, CAM 3.0 TN-464 §4.11) moves water up out of the surface
layer; its sign at 850 hPa depends on the boundary-layer depth and is not estimated.

**Reading.** Only (a) addresses the pathway the budget shows (large-scale condensation at grid
saturation). It is also the one that breaks the cloud scheme's calibration, because the frozen
RH cloud gives its cover from grid RH near saturation. A consistent version is (a) together with
a cloud RH scale relative to RH_lsc, which is a cloud change (question 13 territory). (b) is a
small, published, Earth-only correction with the right sign. (c) moistens. (e) and (f) are
measured and small at 850 hPa.

**Proposal:** (b) as an option with a column test and a T21 record; (a) only as a design with
its cloud counterpart, for a ruling, since it reopens the frozen clouds.

### Step 5: T21 records, 1 + 2 years, against the T21 control (`out/humid/t21/budget`)

`cases/bench/humid/t21_mixed_snow.toml` (5a) and `t21_mixed_snow_trig080.toml` (5b), runs
`out/q25/t21/`, compared over years 2–3 (`out/q25/cmp/t21`, `out/q25/rh/t21_*`). Neither is
chosen by its net TOA.

| quantity | control | 5a mixed + snow | 5b + trigger 0.80 |
|---|---|---|---|
| PW [kg m⁻²] (ERA5 24.27) | 27.33 | **25.62 (−1.71)** | 25.40 (−1.93) |
| PW excess removed | — | 56 % | 63 % |
| PW Δ by band, 90S→90N | — | −1.2, −1.5, −1.2, −2.3, −1.2, −1.5, −1.7 | −1.3, −1.7, −2.1, −1.9, −1.7, −2.4, −1.9 |
| precipitation [mm/day] (GPCP 2.69) | 2.98 | 3.18 | 3.11 |
| convective / large-scale P (budget) | 0.68 / 2.31 | 0.65 / 2.53 | 1.07 / 2.04 |
| clear-sky OLR [W m⁻²] | 258.88 | 264.05 (+5.17) | 263.76 (+4.88) |
| net TOA, cum. [W m⁻²] | +6.26 | **−0.15 (−6.41)** | +1.39 (−4.87) |
| Δ split: clear SW / SW CRE / clear OLR / LW CRE | — | −1.08 / +1.58 / −5.16 / −1.77 | −1.30 / +3.12 / −4.87 / −1.82 |
| dN against CERES (energy_diag) | +5.38 | −1.03 | +0.54 |
| q / ERA5 − 1, global, 850 / 500 / 300 / 200 / 100 hPa [%] | +26 / +35 / +74 / +115 / +82 | +22 / +13 / +9 / +2 / −29 | +19 / +16 / +14 / +5 / −24 |
| RH (IFS mixed) global, 850 / 500 / 200 hPa (ERA5 63 / 37 / 24) | 83 / 67 / 139 | 82 / 54 / 60 | 80 / 55 / 61 |
| T − R1 global, 300 / 200 / 100 / 50 hPa [K] | −2.1 / −6.1 / −5.9 / +2.4 | −2.8 / −5.3 / −3.2 / +6.6 | −2.8 / −5.5 / −3.2 / +6.6 |
| T − ERA5 global, 100 / 70 / 50 / 30 / 20 / 10 hPa [K] | −5.0 / −2.9 / +2.4 / +11.4 / +13.5 / +2.3 | −2.3 / +0.8 / +6.6 / +15.2 / +16.8 / +5.0 | −2.4 / +1.4 / +6.7 / +14.8 / +16.2 / +4.3 |
| q / ERA5 − 1, 50 / 30 / 20 / 10 hPa | −9 / −42 / −59 / −75 % | −66 / −79 / −86 / −91 % | similar to 5a |
| P5 rows at T21 (information) | 16 / 19 | **17 / 19** | **17 / 19** |
| P5 rows that change | — | + G (1.97); zonal P corr 0.830 still fails | + G (1.77); zonal P corr 0.838 still fails |
| Courant maximum (log line / health) | 1.03 / 0.52 | 1.13 / 0.52 | 1.07 / 0.52 |

- **Additivity:** the single-factor effects of 2026-12-08 (mixed −6.15, snow −0.17) sum to
  −6.32 against −6.41 measured.
  - The trigger adds +1.55 on the new state against +1.38 on the control, mostly through the
    SW CRE (+1.54).
  - The cost rows (25.6 / 25.7 min per year) were measured on 3 contended threads and are not
    comparable with the control's 11.8.
- **Subtropical minima:** 2.31 / 2.27 (5a) and 2.29 / 1.95 (5b). The row that `mixed` alone
  failed (2.56 / 2.22) passes again with snow on ice.
- **The T21 effects carry to T42** (step 2): Δ net TOA −6.41 at T21 against −5.71 at T42; PW
  −1.71 against −1.89.

### Step 6: report and proposal

**T42 state** (step 2):
- net TOA 2.10 W m⁻² below CERES (gate A: 3.61 above);
- PW +0.96 over ERA5 (gate A: +2.85);
- P5 rows unchanged, G 1.38;
- the stratosphere 1.5–5 K warmer than gate A from 100 to 10 hPa;
- 850 hPa still 17 % too moist.

**Predicted effects of the candidate terms at T42** (offline, or measured at T21; not run at
T42):

| term | net TOA | 100–10 hPa T | basis |
|---|---|---|---|
| longwave ozone, question 22 placement (0.0438; the joint refit 0.0422, 71 hPa, 0.80 gives the same OLR effect: −6.68 against −6.70) | **+3.8** (3-D T21 measured +3.78; the offline ΔOLR is −6.79 on T42 columns, −6.73 on T21, so the T21 ratio carries) | 150–70 hPa +1.7 to +7 K (right way: the run is −5.6 / −2.3 at 150 / 100 hPa); **50 hPa +4.4 K global, +6.1 K in the tropics (wrong way: the run is already +6.1 there)** | T21 run of 2026-12-08; offline 3b |
| ozone with the joint placement | same as above within 0.1 W m⁻² | 0.04–0.11 K/day less heating at 7–23 hPa, 0.04–0.06 more at 50–70 hPa: FDH within ±2 K | 3b heating profiles |
| aerosol (design of 2026-12-08) | −0.4 to −1.1 | none | design, not coded |
| bl_trigger_rh 0.80 (option) | +1.55 (T21 on the new state) | none | 5b |

**Predicted T42 net TOA against CERES for the full set:**
- mixed + snow + ozone + aerosol: −2.10 + 3.8 − (0.4 to 1.1) = **+0.6 to +1.3 W m⁻²** above
  CERES (model net TOA about +1.6 to +2.3);
- with the trigger as well: +2.2 to +2.9.
- These assume additivity, which held to 0.1 W m⁻² for mixed + snow at T21.
- **The full set would bring the energy balance within 1.3 W m⁻² of CERES, but it would push
  the 50 hPa bias from +6 K to about +10 K, on top of +13 to +14 K at 30–20 hPa.**

**P5 rows at risk with the full set:**
- **global P** at 3.39, against the limit 3.4. The ozone term lowered the T21 precipitation by
  0.13, so it would help, but the trigger at T21 lowered it by 0.07 too.
- **subtropical minima** at 2.18 / 2.16 (< 2.5): the mixed rule alone failed this row at T21.
- **cost:** not measured idle for the new state.
- NH snow fails as before (a recorded limitation).

**What to run next** (my recommendation; nothing is run without a ruling):
1. **The stratospheric CO₂ cooling first.** It is the term behind the +11 to +14 K at 30–20 hPa
   (3a), and every candidate change (ozone term, drier stratosphere) uncovers it further. The
   question 11 band moves the cooling but in a single layer (FDH −25 K at 14 hPa, +21 to +24 K
   at 36–52 hPa). The smallest candidate, by analogy with `lw_strong_share` and the 3b ozone
   form:
   - a CO₂ 15 µm band with an opaque core, emitting from the upper stratosphere, and wings;
   - fitted to RRTMG's CO₂ heating rates and the 2×CO₂ forcing at fixed temperatures (no
     warming target).
   - Offline first, with the heating-rate tool of 3a as the check.
2. **The stratospheric water source** (methane oxidation), to be read and sized: the run is
   42–64 % too dry at 50–10 hPa against ERA5.
3. Then the ozone term (two-part form of 3b, or the gray term as is) on top. Then a T42 record
   run of the set.
4. **Humidity:** the salinity factor (step 4 (b)) as an option with a column test and a T21
   record. The SPEEDY-type condensation below saturation (step 4 (a)) as a design with its
   cloud counterpart, for a ruling.
5. An idle cost measurement of the T42 configuration (30 days, 8 threads).

### New code (off by default, bitwise neutral)

- **`[radiation] lw_ozone_p`, `lw_ozone_width`** (`semigray.rs`, `world.rs`):
  - the longwave ozone term's own Gaussian in ln p; unset = the shortwave placement;
  - unit test `lw_ozone_own_placement`.
- **Neutrality:** a 12-day t21_gate_a with the branch build against main 16b75c6: 524 files,
  all identical except meta.json's `git_hash` ("-dirty").
- **`scripts/check`:** passes (fmt, clippy, tests).
- **Tools:**
  - `heating_rates.py`: scheme against RRTMG heating rates by gas, level spacing, FDH; figure;
  - `fit_lw_ozone_profile.py`;
  - `era5_strat.py`: ERA5 T and q at 70–10 hPa from WB2, 48-h samples;
  - `humidity_bias.py`: stratospheric levels, T − R1 / R2 columns;
  - `record_compare.py --years`;
  - `calibrate_radiation.py --lwdn-max PS RMS` (one-sided bound).
- **Cases** `cases/bench/humid/`: `t42_mixed_snow`, `t21_mixed_snow`, `t21_mixed_snow_trig080`.
- **Outputs** `out/q25/` (not committed):
  - `t42/`, `t21/`, `cmp/`, `rh/`, `hr/`, `o3fit/`, `win/`, `neutral/`;
  - binaries in `bin/`.

### Figures (`docs/figures/q25/`, all opened)

- `heating_rates_t21.png` (3a);
- `lw_ozone_placement.png` (3b);
- `t42_bias_era5.png` (step 2).

### Not fetched or not read

- **ERA5 above 100 hPa:** sampled, not a full climatology. One 48-h WB2 chunk per month, every
  third year of 1991–2018 (10 years). Checked at 50 hPa against the WB2 1990–2019 climatology: annual
  global −0.004 K, monthly zonal-mean rms 0.79 K, maximum 4.2 K.
- **SPEEDY v41:** a separate appendix B link gave 404. The document fetched as
  `km_ver41_appendixA.pdf` contains the parametrisations (sections B.1–B.9), and the equations
  quoted in step 4 were read there (B.3 condensation, B.8 vertical diffusion with shallow
  convection).
- **SpeedyWeather large-scale condensation page:** 404.
- **NCEP R1 / R2 RH convention:** still not verified.
- **MACv2 gridded aerosol data and Mauritsen et al. (2012):** still not read.
- **Methane oxidation source of stratospheric water:** not looked up. The link to the q
  deficit is my reading, without a source.


## 2026-12-09 — Owner decision on question 26: longwave package, salinity, aerosol; stopped at the SCM RCE (branch `p6a-lw-package`)

**Decision** (2026-12-09, follows PR #18), in short:
- the stratospheric CO₂ term, the two-part ozone band and the window-exponent base, fitted
  together to RRTMG only, as options off by default;
- the salinity factor 0.98 as an option; the aerosol only if the MACv2 data and description
  are obtained and read;
- the stratospheric dryness is a recorded limitation (no methane source);
- no default changes; record runs only; P6a stays open, P6b is not started.

**Outcome: stopped at step 1 (stop condition "a column test or the SCM RCE fails").**
- **The stratospheric CO₂ term is not used by the fit.** In every fit κ₀ went to its lower
  bound. The stratospheric cooling came instead from the base's own CO₂ term, whose pressure
  exponent went to 0. With the term held at the paper's values the fit is worse (cost 2423
  against 2013 free).
- **Base refit + ozone band (B, the smallest form)** passes offline tests 1–7 and criterion 2
  as written. It halves the Earth heating error at 100–10 hPa (rms 1.33 → 0.64 K/day).
- **It fails criterion 3:** the SCM RCE settles at **295.38 K** (283–293 K). The fit buys
  the heating with OLR: OLR(288 K) 243.3 against 251.1 (RRTMG) and 249.6 (start). With the
  CO₂ sub-bands (A) the RCE is 294.27 K, and the cost is 48 % of a step (> 40 %).
- No 3-D run with the package was kept (three were stopped at day 20 or earlier).
- **Salinity and aerosol** are coded, column-tested and bitwise neutral when off. The aerosol
  uses MACv2 values that were read and checked against the data. Its offline clear-sky net TOA
  is −3.63 W m⁻², against RRTMG −3.62 on the same aerosol.
- **One T21 record without the package** (mixed + snow + salinity + aerosol): net TOA −0.89
  W m⁻² against `mixed_snow`. 50 / 30 / 20 hPa stay as in `mixed_snow`, worse than the control
  (the step 3 stop condition also holds, inherited from `ifs_mixed`).
- Steps 4 and 5 not made (stop).

### Step 0
- Branch `p6a-lw-package` from main 5e7dedf (PR #18 merged).
- **Neutrality:** 12-day `t21_gate_a` (`cases/bench/p5_gate`), branch build against a main
  build in a worktree: 524 files, all identical except meta.json's `git_hash` ("-dirty").
- `scripts/check` passes (fmt, clippy, 173 + 8 + 2 tests).

### Step 1a: the form of the two new terms (proposal, written before coding)

**Why the present scheme cannot cool 10–40 hPa.**
- The longwave has three gray bands: the window and the two rest pseudo-bands.
- Their absorption per unit mass is pressure-broadened, (p/p_ref)^n with n ≈ 0.77, so the
  stratosphere is nearly transparent in all three and emits little.
- RRTMG's CO₂ alone cools 23 hPa by 2.35 K/day (question 25, 3a).
- The question 11 band of Jeevanjee et al. (2021) is one gray band with one absorption
  coefficient. It emits from a single level, so it cools one layer (FDH −25 K at 14 hPa) and
  warms 36–68 hPa.
- In the paper's own spectrum, κ(ν) = κ₀ exp(−|ν − ν₀|/l) (eq. 1), each wavenumber emits from
  its own level: the emission level moves by a factor e^{1/2} in p per l of wavenumber
  (τ ∝ κ p², eq. 2). The cooling is therefore spread over ln p.

#### (i) Stratospheric CO₂ term: the exponential band as a few gray sub-bands (`lw_co2_strat`)

- **Spectrum** (Jeevanjee et al. 2021, eqs. 1–2, Table 1; ν₀ = 667.5 cm⁻¹, D = 1.5,
  p_ref = 100 hPa): the band |ν − ν₀| ≤ 4.5 l is cut into **3 sub-bands** j.
  - Edges in units of l: e = (0, 1, 2.5, 4.5).
  - Sub-band j covers e_j l ≤ |ν − ν₀| < e_{j+1} l, on both sides of ν₀.
- **Optical depth of layer k in sub-band j** (vertical; the solver divides flux depths by
  1.66):

  τ_jk = [D κ₀ exp(−(e_j + e_{j+1})/2) q_c (max(p_k, p_D) / p_ref) Δp_k / g] / 1.66 + τ_weak,k

  - q_c: the CO₂ mass mixing ratio (CO₂ ppm × M_CO₂ / M_air).
  - exp(−midpoint): the geometric mean of κ over the sub-band.
  - τ_weak,k: the optical depth the weak rest pseudo-band has in layer k (water vapour and the
    dry term). It stands for the overlap of water lines and continuum inside the CO₂ band (the
    paper's H₂O emission level, eqs. 8–9), so the term adds no water parameter.
- **Planck fraction of sub-band j:** ∫ πB_ν(T) dν / σT⁴ over its two intervals.
  - The upper side is cut at the window edge (714.3 cm⁻¹, 14 µm), so the term never overlaps
    the window.
  - The flux comes out of the two rest pseudo-bands in proportion to their shares, as the core
    of the question 11 band does.
  - Tabulated in T, as the window fraction is (cost).
  - p_D: a pressure floor of the broadening (**added after the first fit**, see below). Below
    p_D the absorption per unit mass stops falling with pressure, as the Doppler width takes
    over from the Lorentz width (my estimate: the two half-widths of a CO₂ line, about
    0.07 cm⁻¹ atm⁻¹ × p and 5 × 10⁻⁴ cm⁻¹, cross near 8 hPa). p_D = 0 is the paper's form,
    which is written for the troposphere.
- **New parameters (3):** `lw_co2_strat = [l, κ₀, p_D]`.
  - Starting values are the paper's: l 10.2 cm⁻¹, κ₀ 50 m² kg⁻¹; p_D 1000 Pa.
  - Fitted within l 5–10.4 (the upper side stays below 714 cm⁻¹), κ₀ 5–1000, p_D 0–3000 Pa.
- **Revision after the first fit (disclosed):** with p_D = 0 the sub-bands cannot cool the
  2–14 hPa layers: RRTMG cools them by 1.5–1.9 K/day on the 1 bar 290 K column, the paper's
  form by 0.3–0.7. With p_D 1000 Pa and κ₀ 50 the same column gets 1.6–2.2 K/day at 400 and
  800 ppm (a quick check before refitting).
  - The edges e and the number of sub-bands are fixed in the code.
- Off when the key is absent: three longwave bands, code path unchanged. It is exclusive with
  `lw_co2_band`.
- **What other worlds get:**
  - **Different CO₂:** τ ∝ CO₂. Each sub-band's emission level moves as CO₂^(−1/2) in p, which
    is how the paper obtains the logarithmic forcing, 2l ln(CO₂ ratio) × ΔB, as long as the
    widening stays within 4.5 l. Beyond that, the existing ln(CO₂) terms of the rest and window
    bands (d, d_w, d₂) carry it; they stay in the fit.
  - **No CO₂:** the sub-bands keep only the weak-band opacity, i.e. the carved flux behaves as
    weak-band flux.
  - **Other surface pressure or gravity:** τ ∝ p Δp/g (the paper's pressure broadening), so
    the emission levels stay at the same pressures and a thicker atmosphere adds opacity at
    the bottom.
  - Nothing in the term depends on Earth beyond the composition.
- **Cost:** three more longwave bands, 6 instead of 3.
- **Other surface pressure** with p_D: the floor is a fixed pressure, so a thin atmosphere
  (0.3 bar) keeps it at the same level; only layers above p_D are affected.

#### (ii) Two-part ozone band (`lw_ozone_band`), replacing the gray `lw_ozone_tau`

- **Spectral interval:** 980–1080 cm⁻¹, RRTMG longwave band 7, whose key absorbers are H₂O and
  O₃ (the RRTMG band table, climlab `rrtmg_lw.py` `wavenum_bounds`). Its Planck fraction is
  carved from the window.
- **Two sub-bands with the same ozone weights** w_k (the ln-p Gaussian of `lw_ozone_p` /
  `lw_ozone_width`, or of the shortwave ozone when unset; Σ w_k = 1):
  - **core**, share f of the band's flux: τ_k = τ_core w_k + τ_win,k;
  - **wings**, share 1 − f: τ_k = τ_wing w_k + τ_win,k.
  - τ_win,k is the window band's own layer optical depth (continuum, lines), so the band
    keeps the window's background.
- **Why two parts:**
  - With τ_core of order 3–10 the core is opaque. Its emission to space comes from the top of
    the ozone layer, which cools the upper stratosphere (RRTMG: −0.27 / −0.47 K/day at
    7 / 14 hPa).
  - The thin wings absorb the upwelling window radiance below and warm 30–100 hPa (RRTMG:
    +0.3 to +0.4 K/day).
  - The single gray term can do only the second (3b of question 25).
- **New parameters (3):** `lw_ozone_band = [f, τ_core, τ_wing]`. The placement keys
  `lw_ozone_p` / `lw_ozone_width` may be fitted too (2 more), if the three alone do not reach
  the targets.
- Off when absent. Exclusive with `lw_ozone_tau` > 0.
- **What other worlds get:** like `ozone_tau`, it is an Earth-composition term, absent for a
  world without ozone; nothing scales it with CO₂ or surface pressure. A world with ozone but
  another surface pressure keeps the Gaussian in ln p around the same centre pressure, as the
  shortwave ozone does.
- **Cost:** two more longwave bands.

#### (iii) Base

- The window exponent `lw_n_window` of question 25, 3c, refitted with the rest of the base.
- The base knobs are the 16 of the P3 fit plus `lw_n_window`.

**Package size:**
- **Longwave bands:** 3 → 8, plus the old CO₂ band if someone turns it on as well, which is
  rejected.
- **New knobs:** 6 (+2 if the placement is fitted).
- **Cost:** P3 criterion 5 (radiation < 40 % of a T42 L26 step; 21 % now) is measured with the
  package on.
- **Smaller fallbacks** if the targets are met without them: 2 CO₂ sub-bands; no ozone band
  (the gray term).

### Step 1b: the fit (`tools/fit_lw_package.py`, runs `out/q26/`)

**Fit set:** the 630 RRTMG columns of the P3 set, 0.3 / 0.5 / 1 bar × 250–310 K × RH 0.5 /
0.75 / 1 × CO₂ 100–10 000 ppm. The 2 and 3 bar columns are reported, not fitted. Reference
in `out/q26/ref`: climlab RRTMG, clear sky, no ozone.

**Weights (in the tool's docstring, stated before the first fit):**
- OLR and LW↓ per column: residual / 8 W m⁻²;
- the CO₂ change at fixed T between neighbouring amounts: / 1 W m⁻²;
- the T_s response at 400 ppm: / 2 W m⁻² per 10 K;
- heating, every layer: / σ, with σ = 0.5 K/day in the stratosphere and 1.0 below;
- hard one-sided bounds: OLR and LW↓ rms ≤ 7.9 W m⁻² per fitted p_s.

**Revisions, each after a fit that failed and each disclosed in the docstring:**
1. **Heating weights by mass** (after `out/q26/fit_v1`): with equal layer weights the thin
   bottom layers of the 0.3 bar columns dominated, and every flux rms sat on its bound.
2. **The upper group is the column's stratosphere** (its isothermal cap), not p < 100 hPa
   (after `fit_v2`). In the 0.3 bar columns 25–100 hPa is troposphere cooling 6–11 K/day, and
   its errors under σ 0.5 drove κ₀ to 5.8.
3. **A hard bound dOLR/dT_s ≥ 1.75** on the 1 bar, RH 0.75, 400 ppm columns, 270–300 K
   (after `fit_v3`, whose P3 test 4 slope was 1.649 < 1.7).
- Also added after the first fit: the floor p_D in the CO₂ term (step 1a).
- A crash: two fits died when `cargo build` replaced the binary they call. The tools now take
  `TOYCLIM_BIN`, and the fits use a pinned copy (`out/q26/bin/toyclim_pkg`).

**The three forms** (final fits, `out/q26/fit*`):

| fit | CO₂ term | cost | κ₀ / p_D | note |
|---|---|---|---|---|
| A `fit` | free | 2049.8 | **5.0 (lower bound)** / 12.6 Pa, l 10.40 | the sub-bands carry the weak band's opacity only |
| B `fit_noco2` | off | 2770.7 | — | 300 evaluations (cap) |
| `fit_fixco2_v3` (before revision 3) | held at l 10.2, κ₀ 50, p_D 1000 | 2422.6 | fixed | A_v3 2012.7, B_v3 2749.7 under the same weights |

- In every fit the base's CO₂ pressure exponent `lw_n_co2` went to about 0, and the strong
  band's CO₂ coefficient d₂ to 8.3–8.5 (P3: 3.84; start: 4.31).
- That term is pressure-independent per unit mass. It emits from the whole stratosphere and
  does the cooling the new term was meant for.
- **The smallest form that meets the targets is B.** A's three extra bands are used only as a
  redistribution of the 621–713 cm⁻¹ flux, and they fail the cost criterion (below).

**Ozone band** (`ozone`, Earth columns of the T21 control: 2048 clear-sky columns, 8
snapshots, every 8th longitude; RRTMG with − without its ozone; Nelder–Mead from three
starts, weights 1 W m⁻² : 0.1 K/day above 200 hPa, as in question 25):
- B: f 0.1104, τ_core 12.45, τ_wing 0.272;
- A: f 0.1156, τ_core 11.32, τ_wing 0.256.
- Ozone OLR effect, global: **−6.71** (B) against RRTMG **−6.73**. Column rms 0.87 W m⁻²;
  ozone heating rms above 200 hPa 0.098 K/day (the gray term of question 25: 0.235).
- By band, 90S → 90N (B / RRTMG):

| band | 90–65S | 65–40S | 40–20S | 20S–20N | 20–40N | 40–65N | 65–90N |
|---|---|---|---|---|---|---|---|
| B | −2.30 | −5.25 | −7.52 | −8.07 | −7.44 | −5.46 | −3.71 |
| RRTMG | −3.03 | −6.22 | −7.60 | −7.16 | −7.35 | −6.44 | −4.74 |

**P3 criteria as written** (tests 4–7 from `radiation_report_knobs` without the ozone band, as
the RRTMG reference of test 4 has none; RCE with the P3 RCE case and the package, Earth SW
ozone at 6430 Pa):

| P3 criterion | limit | P3 defaults | start (q25 3c, b799) | **B: base + ozone band** | A: B + CO₂ sub-bands |
|---|---|---|---|---|---|
| 1 tests 1–3 | code tests | pass | pass | pass (`scripts/check`) | pass |
| 2 OLR rms 0.3 / 0.5 / 1 bar | ≤ 8 each | 2.95 / 2.57 / 4.86 | 3.26 / 3.13 / 2.78 | **7.90 / 3.26 / 7.90** | 7.90 / 2.64 / 5.88 |
| 2 LW↓ rms 0.3 / 0.5 / 1 bar | ≤ 8 each | 8.99 / 5.11 / 5.30 | 7.99 / 5.74 / 4.12 | **7.90 / 4.92 / 7.90** | 7.90 / 5.21 / 6.15 |
| 2 SW absorption | ≤ 10 % | 7.3 / 8.2 % | same | unchanged (no SW knob fitted) | unchanged |
| test 4 OLR(288) within 8 of 251.1; slope 1.7–2.5 | | 246.19, 1.716 | 249.60, 1.726 | **243.30, 1.759** | 244.82, 1.764 |
| test 5 2×CO₂ ΔOLR 2.5–5 | | 4.61 | 4.80 | **4.87** | 4.65 |
| test 6 absorption 0.17–0.24, albedo 0.107 ± 0.015 | | 0.196, 0.116 | same | 0.196, 0.116 | same |
| test 7 spectrum shift | | pass | pass | pass | pass |
| **3 RCE T_s 283–293 K; 2×CO₂ +1.5–4.5 K** | | 287.45 / 291.54 | 285.49 / 289.53 | **295.38 / 298.13 (+2.75): fail** | 294.27 / 297.64 (+3.37): fail |
| 4 aquaplanet (3-D) | | closed (q10) | — | not run (stopped) | not run |
| 5 cost (T42 L26, 1 thread, contended) | < 40 % | 29.7 % | same code | **37.1 %** | **48.3 %: fail** |

- **Correction:** the tables of 2026-12-07/08 and 2026-12-08 gave the criterion 2 OLR limit
  as "≤ 4". That was my error: SPEC.md P3 item 2 says 8 W m⁻² rms for both OLR and LW↓. The
  verdicts there do not change.
- **Cost row:** `toyclim bench`, `cases/bench/humid/t42_mixed_snow.toml`, 1 model day on one
  thread, while other users' processes loaded the machine. Shares are radiation ÷ step within
  each run. P3's 21 % was measured without clouds; the cloudy radiation adds a second solve.
  Package B has 5 longwave bands, A has 8.
- **RCE:** both are stable (year 8 equals year 7 to 0.01 K; energy residual 6e-10 W m⁻²). The
  failure is the level, not stability.
- **Why the RCE fails:** the heating weights pull the OLR down. On the 1 bar 288 K column B's
  OLR is 7.8 W m⁻² below RRTMG; the start knobs were 1.5 below. On the Earth columns the
  clear-sky OLR bias against RRTMG (with ozone) goes from +1.79 (present) to −7.69 (B) and
  −5.89 (A).

**Fluxes at every p_s** (rms, W m⁻²; 2 and 3 bar recorded, not fitted):

| p_s [bar] | 0.3 | 0.5 | 1 | 2 | 3 |
|---|---|---|---|---|---|
| OLR B / A / P3 | 7.90 / 7.90 / 2.95 | 3.26 / 2.64 / 2.57 | 7.90 / 5.88 / 4.86 | 21.16 / 13.73 / 11.34 | 33.86 / 22.88 / 18.87 |
| LW↓ B / A / P3 | 7.90 / 7.90 / 8.99 | 4.92 / 5.21 / 5.11 | 7.90 / 6.15 / 5.30 | 13.71 / 9.69 / 8.28 | 18.83 / 13.91 / 11.18 |
| heating rms, stratosphere B / A / P3 [K/day] | 0.79 / 0.72 / 2.22 | 0.69 / 0.65 / 1.50 | 0.48 / 0.49 / 0.71 | 0.34 / 0.41 / 0.53 | 0.27 / 0.36 / 0.47 |

**Other numbers:**
- dOLR/dT_s, 1 bar, RH 0.75, 270–300 K: RRTMG 1.916; B 1.75; A 1.75; P3 defaults 1.683.
- 2×CO₂ ΔOLR at fixed T (288 K, 1 bar, RH 0.75):

| | RRTMG | B | A | P3 defaults |
|---|---|---|---|---|
| no ozone | 4.05 | 4.87 | 4.64 | 4.61 |
| with ozone | 3.80 | 4.58 | 4.40 | 4.61 (no LW ozone) |

**Earth-column heating against RRTMG** (2048 T21 control columns, clear sky, RRTMG with
ozone; rms / bias in K/day; full table in `package_fit.json`, `report`):

| p [hPa] | 2.4 | 7.2 | 13.6 | 23.4 | 36.4 | 51.9 | 68.4 | 83.4 | 98.2 | 136 | 188 | 260 | 498 | 969 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| present rms | 0.55 | 1.81 | 2.65 | 1.92 | 0.80 | 0.47 | 0.53 | 0.52 | 0.47 | 0.30 | 0.19 | 0.33 | 0.36 | 2.01 |
| B rms | 0.42 | 1.04 | 1.29 | 0.89 | 0.31 | 0.30 | 0.30 | 0.26 | 0.23 | 0.38 | 0.75 | 0.65 | 0.54 | 1.61 |
| A rms | 0.29 | 0.65 | 0.63 | 0.31 | 0.64 | 0.75 | 0.57 | 0.43 | 0.35 | 0.51 | 0.90 | 0.77 | 0.47 | 1.77 |

- **100–10 hPa rms:** present **1.33**, B **0.64**, A **0.55** K/day. The stop condition
  "worsens 100–10 hPa" does not fire.
- **Worse below:** 120–300 hPa, B 0.4–0.8 and A 0.5–0.95 against 0.2–0.4. Both have too
  little cooling there (bias +0.5 to +0.9 K/day).

**Figure** `docs/figures/q26/lw_package_heating.png` (opened):
- **Left and centre:** Earth-column rms and bias by level. The present scheme peaks at
  2.6 K/day at 13.6 hPa, all of it too little cooling. B halves the peak and A quarters it.
  Both packages move part of the error to 120–300 hPa (too little cooling).
- **Right:** the 1 bar 290 K P3 column. RRTMG cools 2–14 hPa by 1.5–1.9 K/day; the P3
  defaults by 0.2–0.5, B by 0.7–1.0, A by 0.95–1.4. Below 100 hPa both packages follow RRTMG
  as closely as the P3 defaults do, except the bump near 190 hPa.

### Step 1c: column tests
- `lw_package_options` (`physics/radiation/tests.rs`):
  - band counts 3 → 8;
  - Planck fractions non-negative, summing to 1; the window and rest only lose flux;
  - the ozone fraction equals 980–1080 cm⁻¹ of the window;
  - base bands unchanged; CO₂ sub-bands ordered;
  - with CO₂ 0 the sub-bands equal the weak band; with ozone τ 0 the fluxes equal those
    without the band (1e-9);
  - 10–40 hPa cooled more; isothermal OLR = σT⁴ (1e-9); energy closure 1e-6.
- P3 tests 1–7: above. SCM RCE with the package: **fails** (above).

### Step 2: salinity and aerosol options

**Salinity** (`[surface.ocean] salinity`, default 1; accepted (0.9, 1]):
- the ocean tile's q_s = factor × q_sat in the three boundary-layer sites (IFS Cy41r2 Part IV
  eq. 8.161; Sverdrup 1942);
- column test `salinity_factor_conserves_and_evaporates_less` (`scm/tests.rs`):
  - energy and water close with every scheme and the chain;
  - evaporation at 0.98 is below that at 1 and above 0.8 × it;
  - 1.0 gives identical diagnostics; 0.5 is rejected.

**Aerosol** (ruling 4: the data and description were obtained and read):
- **Source:** ftp-projects.mpimet.mpg.de/aerocom/climatology/MACv2_2018 (fetched 2026-12-08,
  `reference/raw/macv2/`, git-ignored). Read in full: the description
  `documents/climatology_Tellus_1906/MACv2_clima_2019_06.pdf` (Kinne, "The MACv2 aerosol
  climatology", the June 2019 manuscript of Tellus B 71), the READMEs, and the total-aerosol
  spectral files (14 solar, 16 IR RRTM bands, monthly 1°).
- **Check against the description:** the gridded 550 nm global means are AOD 0.1217, SSA
  (AOD-weighted) 0.941 and g 0.704 (description, Table 2: 0.122, 0.941, 0.702). Fine / coarse
  AOD is 0.063 / 0.058 (Table 2: same).
- **Values** (`tools/macv2_aerosol.py`; nothing fitted):
  - shortwave per band group, 5772 K flux weights: vis τ 0.1346, ω 0.9176, g 0.7136; near-IR
    τ 0.0809, ω 0.9566, g 0.6942;
  - window absorption τ (1 − SSA) over 8.85–13.2 µm: 0.0200 (description, Table 2: AOD 0.049,
    SSA 0.58 at 10 µm → 0.021; the design of 2026-12-08 said 0.05, corrected);
  - profile dτ/dσ ∝ σ^m, m 3.19, fitted to the ECHAM-HAM height fractions of Table 3: above
    1 / 3 / 6 km 0.605 / 0.214 / 0.041 against 0.636 / 0.179 / 0.059.
- **Data anomaly, unresolved:** the SSA in the files at 1.78–3.47 µm is 0.02–0.37 (medians
  0.04–0.05), while the AOD continues smoothly from 1.46 µm. Neither the README nor the
  description explains it, and it is not physical for sea salt and dust. SSA and g are held at
  their 1.46 µm values beyond (stated in the tool).
- **Code** (`semigray.rs`): τ, ω, g added to each layer's gas optics, ω and g weighted by
  scattering; the window and the ozone band carved from it get the absorption; layer weight
  σ_{k+½}^{m+1} − σ_{k−½}^{m+1}. Off (bitwise) when both τ are 0.
- **Column test `aerosol_option`:**
  - neutral when off with other aerosol knobs set;
  - column τ and τω exact per band (1e-12); the window and both ozone sub-bands get exactly
    `aerosol_lw_tau`, the other bands nothing;
  - the profile share below every half level is 1 − σ^{m+1} (1e-12);
  - surface SW falls by more than 5 W m⁻²; the TOA net SW falls;
  - isothermal OLR = σT⁴; energy closure 1e-6.
- **Offline net TOA effect** (`tools/aerosol_offline.py`, the 2048 T21 control columns, clear
  sky, the same aerosol everywhere; `out/q26/aerosol`):

| W m⁻² (with − without) | scheme | RRTMG, SSA held as the scheme | RRTMG, file SSA |
|---|---|---|---|
| net SW at the top | −4.19 | −4.17 | −3.17 |
| OLR | −0.56 | −0.55 | −0.55 |
| **net TOA** | **−3.63** | **−3.62** | −2.63 |
| net SW at the surface | −8.08 | −6.27 | −8.25 |
| LW↓ at the surface | +1.85 | +1.84 | +1.84 |

  - The scheme reproduces RRTMG at the top. At the surface it takes 1.8 W m⁻² more SW (less
    atmospheric absorption).
  - For scale, the description's Table 4 gives the all-aerosol direct effect at the top, all
    sky: −1.1 (SW + IR), −1.8 (SW). This is clear sky with a uniform aerosol, which puts it
    over dark oceans everywhere.

### Step 3: T21 record without the package (`cases/bench/q26/t21_sal_aer.toml`, `out/q26/t21/sal_aer`)

Under the stop, step 3 runs without the package only if useful as a record. 3a without the
package is `mixed_snow` of question 25, so only one run was made: 3b without the package,
t21_mixed_snow + salinity 0.98 + aerosol. 1 + 2 years, compared over years 2–3 (`record_compare`,
`humidity_bias`, `p5_rows`, `moisture_budget`; `out/q26/cmp`, `out/q26/rh_sal_aer`).

| quantity | control | mixed_snow (q25) | **+ salinity + aerosol** |
|---|---|---|---|
| PW [kg m⁻²] (ERA5 24.27) | 27.33 | 25.62 | **25.28** |
| precipitation [mm/day] (GPCP 2.69) | 2.98 | 3.18 | 3.08 |
| convective / large-scale P (budget) | 0.68 / 2.31 | 0.65 / 2.53 | 0.56 / 2.53 |
| clear-sky OLR [W m⁻²] | 258.88 | 264.05 | 263.45 |
| net TOA, cumulative [W m⁻²] | +6.26 | −0.15 | **−1.04 (−0.89 vs mixed_snow)** |
| Δ split vs control: clear SW / SW CRE / clear OLR / LW CRE | — | −1.08 / +1.58 / −5.16 / −1.77 | −5.13 / +4.88 / −4.57 / −2.47 |
| dN against CERES (energy_diag) | +5.38 | −1.03 | **−1.89** |
| q / ERA5 − 1, 850 / 500 / 300 / 200 / 100 hPa [%] | +26 / +35 / +74 / +115 / +82 | +22 / +13 / +9 / +2 / −29 | +21 / +9 / +4 / −3 / −30 |
| q / ERA5 − 1, 50 / 30 / 20 / 10 hPa [%] | −9 / −42 / −59 / −75 | −66 / −79 / −86 / −91 | −65 / −78 / −85 / −91 |
| RH (IFS mixed), 850 / 500 / 200 hPa (ERA5 63 / 37 / 24) | 83 / 67 / 139 | 82 / 54 / 60 | 81 / 54 / 59 |
| P5 rows (T21, information) | 16 / 19 | 17 / 19 | 16 / 19 (G 2.0045, just over 2.0) |
| Courant max / steps > 0.8 | 0.52 / 0 | 0.52 / 0 | 0.51 / 0 |
| energy / water closure | 0.08 / 2.4e-6 | 0.09 / 5.4e-6 | 0.09 / 3.8e-6 |

**T − ERA5 at 100–10 hPa by band [K]** (control / mixed_snow / + salinity + aerosol):

| band | 100 | 70 | 50 | 30 | 20 | 10 |
|---|---|---|---|---|---|---|
| global | −5.0 / −2.3 / −2.4 | −2.9 / +0.8 / +0.9 | +2.4 / +6.6 / +6.7 | +11.4 / +15.2 / +15.2 | +13.5 / +16.8 / +16.7 | +2.3 / +5.0 / +5.0 |
| 90–65S | −4.8 / −0.3 / +0.3 | +6.5 / +10.4 / +10.6 | +17.7 / +21.5 / +21.3 | +31.0 / +34.7 / +34.5 | +33.8 / +37.5 / +37.3 | +16.7 / +20.1 / +19.7 |
| 65–40S | −8.4 / −4.3 / −4.1 | +0.4 / +3.2 / +3.1 | +8.7 / +10.9 / +10.8 | +19.0 / +21.1 / +21.1 | +21.0 / +23.4 / +23.2 | +8.3 / +11.0 / +10.7 |
| 40–20S | −3.6 / −1.9 / −2.3 | −3.0 / −0.5 / −0.6 | −0.2 / +3.4 / +3.5 | +7.0 / +10.9 / +11.1 | +9.6 / +13.1 / +13.0 | +0.5 / +3.2 / +3.1 |
| 20S–20N | −1.9 / −0.5 / −0.5 | −4.9 / −0.3 / +0.1 | −0.9 / +4.6 / +4.9 | +7.2 / +11.9 / +11.9 | +8.6 / +12.4 / +12.3 | −1.9 / +1.0 / +1.0 |
| 20–40N | −4.3 / −2.3 / −2.5 | −5.1 / −1.9 / −1.7 | −2.5 / +2.0 / +2.2 | +5.8 / +10.6 / +10.6 | +8.8 / +13.1 / +13.0 | −0.7 / +2.6 / +2.5 |
| 40–65N | −9.9 / −5.5 / −6.0 | −3.0 / +0.5 / +0.2 | +4.4 / +7.6 / +7.5 | +14.1 / +16.9 / +16.7 | +16.5 / +19.0 / +18.9 | +4.4 / +6.7 / +6.8 |
| 65–90N | −10.6 / −4.1 / −4.9 | +0.5 / +5.6 / +5.2 | +11.5 / +15.0 / +15.0 | +24.2 / +25.7 / +26.3 | +26.4 / +27.2 / +27.8 | +11.4 / +12.1 / +12.7 |

- **Stop condition of step 3:** 50 / 30 / 20 hPa are worse than the control (+6.7 / +15.2 /
  +16.7 against +2.4 / +11.4 / +13.5). The difference is `ifs_mixed`'s, as in `mixed_snow`.
  Salinity and aerosol change it by 0.1 K or less.
- **Aerosol in 3-D:** the clear-sky SW reflection grows by 4.05 W m⁻² (offline 4.19). Clouds
  mask most of it: the SW CRE term moves +3.30, and the all-sky ASR falls by 0.75. The
  aerosol window absorption lowers the clear-sky OLR by about 0.6.
- **Salinity:** evaporation −0.09 mm/day, PW −0.34 kg m⁻². Convective precipitation falls
  0.65 → 0.56 mm/day, the monsoon index 12.4 → 9.0 (≥ 3) and the tropical peak 6.28 → 5.77.
  The two terms are not separated (one run).
- **Cost row** 9.1 min/yr: 6 threads on a loaded machine, not comparable.

### Steps 4 and 5: not made (stop condition)
- The T42 run needs every P3 criterion to pass; criterion 3 fails.
- **Nothing is proposed for freezing.**
- **Remaining biases** (T21, with `ifs_mixed` + snow, no package): stratosphere +6.7 / +15.2 /
  +16.7 K at 50 / 30 / 20 hPa against ERA5; 850 hPa q +21 %.
- **Expected effect of the package** (offline only): about half the 100–10 hPa heating error
  removed, which would cool 30–10 hPa. Its OLR shift (−7.7 W m⁻² clear sky on Earth columns)
  would also raise the net TOA by several W m⁻². Neither was measured in 3-D.
- **Idle cost row:** not measured. The machine was never idle (other users' processes).

### New code (off by default, bitwise neutral)
- `[radiation] lw_co2_strat = [l, κ₀, p_D]`, `lw_ozone_band = [f, τ_core, τ_wing]`
  (`semigray.rs`, `world.rs`; exclusive with `lw_co2_band` and `lw_ozone_tau` > 0
  respectively); Planck tables per sub-band, filled once in the offline evaluator.
- `[radiation] aerosol_tau`, `aerosol_ssa`, `aerosol_g`, `aerosol_lw_tau`, `aerosol_exp`.
- `[surface.ocean] salinity` (also `[scm.surface] salinity`).
- Tests `lw_package_options`, `aerosol_option`, `salinity_factor_conserves_and_evaporates_less`.
- Tools:
  - `fit_lw_package.py` (modes ref, fit, ozone, report, figure);
  - `macv2_aerosol.py`;
  - `aerosol_offline.py`;
  - `TOYCLIM_BIN` in `calibrate_radiation.py` and `radiation_attrib.py`.
- Case `cases/bench/q26/t21_sal_aer.toml`.
- Outputs `out/q26/` (not committed): `ref`, `fit*`, `rce_A`, `rce_B`, `aerosol`, `t21`,
  `cmp`, `rh_sal_aer`, `cost`, `neutral`, `bin`.

### Figures (`docs/figures/q26/`, opened)
- `lw_package_heating.png` (step 1b).

### Not fetched or not read
- **Doppler / Lorentz widths behind p_D:** the half-widths 0.07 cm⁻¹ atm⁻¹ and 5 × 10⁻⁴ cm⁻¹
  are from memory, not fetched. p_D is fitted, so they only motivate the form.
- **MACv2:**
  - the companion paper (Kinne 2019, ACP 19, 10919, "Aerosol radiative effects with MACv2")
    was not read;
  - the journal version of the description was not read; the June 2019 manuscript on the
    MACv2 server was;
  - the SSA anomaly at 1.78–3.47 µm is not explained;
  - the gridded monthly fields are not used (global means only).
- **Methane oxidation:** not looked up (ruling 5).
- **Still open from before:** NCEP R1 / R2 RH convention not verified; Mauritsen et al.
  (2012) not read.

## 2026-12-09 — Owner decision on question 27: trade-off map of the longwave form B; stopped, no point passes P3 (branch `p6a-lw-tradeoff`)

### Step 1: weights, stated before the fits (written 23:40, before any fit of this round ran)
- **Form B:** the base's 17 knobs, `lw_n_window` included, fitted together; no CO₂ term (the CO₂
  sub-bands and the separate CO₂ term are dropped, ruling 2). Then the two-part ozone band is fitted on
  the Earth columns with the base held, as on 2026-12-09.
- **Start:** `out/q25/win/cal_m0.25_b799/calibration.json`, the same as B on 2026-12-09.
- **Kept from 2026-12-09, unchanged** (`tools/fit_lw_package.py`, docstring):
  - OLR and LW↓ per column: residual / 8 W m⁻²;
  - the CO₂ change between neighbouring amounts: / 1 W m⁻²;
  - the T_s response at 400 ppm: / 2 W m⁻² per 10 K;
  - tropospheric heating: mass-weighted per column group, σ 1.0 K/day;
  - hard bounds: OLR and LW↓ rms ≤ 7.9 W m⁻² per fitted p_s, and dOLR/dT_s ≥ 1.75 (1 bar, RH 0.75,
    400 ppm, 270–300 K). Penalty scale 0.5 then 0.002 W m⁻².
- **Varied: the stratospheric heating weight only.** W_s = 1/σ_s = **0, 0.5, 1.0, 1.5, 2.0
  (K/day)⁻¹**. 2.0 (σ 0.5 K/day) is the value of 2026-12-09, and 0 removes the stratospheric layers
  from the fit.
- **New hard bound, every fit:** |mean(OLR − OLR_RRTMG)| ≤ **1.9 W m⁻²**, over the 1 bar, 400 ppm columns
  at 270, 280, 290, 300 K and RH 0.5, 0.75, 1 (12 columns). 1.9 is the owner's ±2 with the same margin
  as 7.9 under 8, and it uses the same one-sided penalty.
- **Selection metric:** the Earth-column heating error over 300–10 hPa. Columns: the 2048 clear-sky
  T21 control columns of 2026-12-09, against RRTMG with ozone. The metric is the root mean square over
  the levels at 10–300 hPa (global-mean pressure) of each level's rms, as the 100–10 hPa number.
- These weights are not revised after a fit (ruling 3).

### Outcome: stopped at step 2. Neither a point of the map nor the fallback passes every P3 criterion
- **W_s ≥ 0.5:** offline test 5 fails. The 2×CO₂ ΔOLR at 288 K is 5.20–6.48 W m⁻² (limit 2.5–5;
  RRTMG 4.05).
- **W_s = 0:** test 5 passes (4.93), and the RCE is 289.85 K, but its 2×CO₂ warming is **+4.87 K**
  (limit 1.5–4.5).
- **Fallback** (the b799 base held, plus the two-part ozone band): RCE 289.53 K, 2×CO₂ warming
  **+4.85 K** (fails). Without the ozone band the same base gave 285.49 / +4.04 (2026-12-08). The
  band's longwave ozone greenhouse (−6.7 W m⁻² of OLR) warms the RCE by 4 K, and the warmer RCE has a
  larger CO₂ response.
- Under ruling 4, **the stratospheric warm bias is now a recorded limitation of the semi-gray
  scheme.** Steps 3–5 were not run. No default changed and nothing is proposed for freezing.

**Reading of the fallback:** "the window-exponent base of step 3c" is taken as the bounded window
fit of question 25, step 3c (`out/q25/win/cal_m0.25_b799`, entry 2026-12-08). It is the only
window-exponent base, and it was the start of 2026-12-09.

### Step 1: the map (`out/q27/w*`; `tools/fit_lw_package.py fit --no-co2 --w-strat W --olr-mean-bound 1.9`)
- Five fits ran in parallel, each followed by the ozone band on Earth columns and the report. Pinned
  binary `out/q27/bin/toyclim` (main 854056c).
- P3 offline tests 4–7 use `radiation_report_knobs` with the knobs without the ozone band (test 4's
  RRTMG reference has none). The RCE uses the q25 b799 RCE cases with the longwave lines replaced by
  the knobs including the ozone band, and it settled in every run (the last year equals the year
  before to 0.01 K; energy residual 6e-10 W m⁻²).
- **The mean-OLR bound is active in every fit.** The 1-bar mean residual sits at −1.90 (its edge), and
  the slope at its bound of 1.75.
- **Evaluation cap:** W_s 0.5–2.0 stopped at the cap of 300 evaluations; W_s 0 converged in 235.
- **Two families:**
  - W_s 0 and 0.5 land on one family (lw_n 0.62–0.63, strong-band share 0.40–0.42);
  - W_s 1–2 land on the other (lw_n 0.36–0.39, share 0.18–0.21, the CO₂ pressure exponent ≈ 0, as
    B on 2026-12-09). This family's stratospheric cooling comes with a 2×CO₂ ΔOLR of 5.9–6.5.

**P3 criteria as written, per point** (SPEC.md P3; RRTMG values in brackets where used):

| P3 criterion (limit) | P3 defaults | W_s 0 | 0.5 | 1.0 | 1.5 | 2.0 | fallback (b799 + O₃ band) |
|---|---|---|---|---|---|---|---|
| 1 tests 1–3 (code) | pass | pass | pass | pass | pass | pass | pass |
| 2 OLR rms 0.3 / 0.5 / 1 bar (≤ 8) | 2.95 / 2.57 / 4.86 | 4.68 / 2.35 / 2.87 | 5.02 / 2.39 / 3.30 | 7.90 / 3.46 / 4.61 | 7.90 / 3.54 / 4.87 | 7.90 / 3.60 / 5.54 | 3.26 / 3.13 / 2.78 |
| 2 LW↓ rms 0.3 / 0.5 / 1 bar (≤ 8) | 8.99 / 5.11 / 5.30 | 7.90 / 5.25 / 4.73 | 7.90 / 5.14 / 4.92 | 7.90 / 5.40 / 6.97 | 7.90 / 5.35 / 7.05 | 7.90 / 5.59 / 7.90 | 7.99 / 5.74 / 4.12 |
| 2 SW absorption (≤ 10 %) | 7.3 / 8.2 % | unchanged (no SW knob fitted) | ← | ← | ← | ← | ← |
| test 4 OLR(288) (251.1 ± 8); slope 265–300 K (1.7–2.5) | 246.19, 1.716 | 248.95, 1.774 | 248.99, 1.775 | 249.11, 1.768 | 249.07, 1.766 | 248.96, 1.760 | 249.60, 1.726 |
| **test 5 2×CO₂ ΔOLR (2.5–5)** | 4.61 | 4.93 | **5.20 fail** | **5.95 fail** | **6.08 fail** | **6.48 fail** | 4.80 |
| test 6 absorption 0.17–0.24, albedo 0.107 ± 0.015 | 0.196, 0.116 | same | same | same | same | same | same |
| test 7 spectrum shift | pass | pass | pass | pass | pass | pass | pass |
| 3 RCE T_s (283–293 K) | 287.45 | 289.85 | 289.98 | 291.14 | 291.18 | 291.36 | 289.53 |
| **3 RCE 2×CO₂ warming (1.5–4.5 K)** | +4.09 | **+4.87 fail** | **+5.05 fail** | +3.58 | +3.45 | +3.57 | **+4.85 fail** |
| 4 aquaplanet (3-D) | closed (q10) | not run (no point qualified offline) | ← | ← | ← | ← | ← |
| 5 radiation share of a T42 L26 step (< 40 %) | 29.1–29.3 % | 35.8–36.2 % | (form B) | 35.8–36.4 % | (form B) | (form B) | 35.9–36.2 % |
| **qualifies** | — | no | no | no | no | no | **no** |

- The 2026-12-08/09 P3 defaults RCE (287.45 / +4.09) is the P3 case as committed. It has no longwave
  ozone.
- **Cost row:** `toyclim bench` on `cases/bench/humid/t42_mixed_snow.toml` with each knob set, 1
  model day, one thread, two repeats. Share = physics share × the radiation share of physics. W_s 0.5,
  1.5 and 2.0 have the same five bands as W_s 0 and 1.0, so they were not run separately. The load
  average was 2.6–8.3 during the measurement (my RCE runs had just finished), so the machine was not
  idle.

**Other numbers per point:**

| | P3 defaults | W_s 0 | 0.5 | 1.0 | 1.5 | 2.0 | fallback |
|---|---|---|---|---|---|---|---|
| fit cost | — | 1454.0 | 1847.7 | 2530.1 | 2770.9 | 3243.0 | — |
| mean 1-bar OLR residual 270–300 K [W m⁻²] | −4.37 | −1.90 | −1.90 | −1.90 | −1.90 | −1.90 | −1.02 |
| dOLR/dT_s 270–300 K (RRTMG 1.916) | 1.683 | 1.750 | 1.750 | 1.750 | 1.750 | 1.750 | 1.698 |
| 2×CO₂ ΔOLR at 288 K, no ozone (RRTMG 4.05) | 4.61 | 4.92 | 5.20 | 5.94 | 6.08 | 6.48 | 4.80 |
| 2×CO₂ ΔOLR at 288 K, with ozone (RRTMG 3.80) | 4.61 (no LW O₃) | 4.70 | 4.94 | 5.55 | 5.68 | 6.06 | 4.58 |
| Earth heating rms 100–10 hPa [K/day] | 1.33 | 1.16 | 1.14 | **0.89** | 0.90 | 0.92 | 1.37 |
| Earth heating rms 300–120 hPa | 0.26 | **0.23** | 0.27 | 0.64 | 0.65 | 0.69 | 0.50 |
| **Earth heating rms 300–10 hPa** (selection metric) | 0.99 | 0.87 | 0.86 | **0.77** | 0.78 | 0.80 | 1.05 |
| Earth clear-sky OLR bias vs RRTMG (with O₃) | +1.79 | −2.84 | −2.82 | −2.74 | −2.77 | −3.01 | −1.91 |
| P3-column stratospheric heating rms 0.3 / 0.5 / 1 / 2 / 3 bar | 2.22 / 1.50 / 0.71 / 0.53 / 0.47 | 2.10 / 1.45 / 0.78 / 0.58 / 0.51 | 2.08 / 1.43 / 0.76 / 0.55 / 0.48 | 1.02 / 0.68 / 0.54 / 0.39 / 0.31 | 0.92 / 0.75 / 0.56 / 0.40 / 0.30 | 0.94 / 0.76 / 0.56 / 0.41 / 0.31 | 2.18 / 1.51 / 0.80 / 0.61 / 0.53 |
| OLR rms 2 / 3 bar (recorded) | 11.34 / 18.87 | 7.95 / 14.07 | 10.50 / 18.19 | 16.74 / 28.43 | 16.93 / 28.35 | 18.55 / 30.86 | 6.77 / 12.68 |
| LW↓ rms 2 / 3 bar (recorded) | 8.28 / 11.18 | 6.63 / 8.73 | 7.84 / 10.46 | 11.78 / 15.89 | 11.61 / 15.49 | 13.77 / 18.93 | 5.43 / 7.92 |
| ozone band f, τ_core, τ_wing | — | 0.121, 10.42, 0.239 | 0.121, 10.48, 0.240 | 0.116, 11.31, 0.256 | 0.116, 11.31, 0.256 | 0.113, 11.91, 0.264 | 0.120, 10.48, 0.240 |
| ozone OLR effect, global (RRTMG −6.73) | — | −6.72 | −6.72 | −6.71 | −6.71 | −6.71 | −6.71 |
| ozone column rms / heating rms above 200 hPa | — | 0.85 / 0.102 | 0.85 / 0.102 | 0.86 / 0.100 | 0.85 / 0.100 | 0.86 / 0.099 | 0.86 / 0.102 |

- **Ozone OLR effect by band**, 90S → 90N:
  - W_s 1.0: −2.29, −5.26, −7.54, −8.06, −7.43, −5.47, −3.70;
  - every point within 0.05 of this;
  - RRTMG: −3.03, −6.22, −7.60, −7.16, −7.35, −6.44, −4.74.
- **What the map shows:**
  - With the 1-bar mean OLR held within ±1.9, the best 100–10 hPa error is 0.89 K/day (W_s 1.0),
    against 0.64 with no OLR bound on 2026-12-09.
  - The fits that cool the stratosphere (W_s ≥ 1) do it with the base's CO₂ term at pressure exponent
    ≈ 0. That term also makes the 2×CO₂ ΔOLR at fixed T 1.5–2.4 W m⁻² larger than RRTMG's, and test
    5 fails.
  - The fits that pass test 5 (W_s 0, fallback) leave the stratospheric heating as in the P3 defaults.
  - The longwave ozone band, which every point needs for the ozone greenhouse, warms the RCE to
    289.5–290 K, where the 2×CO₂ warming exceeds 4.5 K.
  - The form cannot meet test 5, the RCE CO₂ range and the 100–10 hPa heating together.
- **Selection rule (step 2):** no point qualifies, so the fallback applies. The fallback fails
  criterion 3, so the first stop condition holds.

**Figure** `docs/figures/q27/tradeoff_map.png` (opened). Three panels against W_s:
- **Left:** Earth-column heating rms.
  - 300–10 hPa falls from 0.87 (W_s 0) to 0.77 (W_s 1) and rises slightly to 0.80 (W_s 2).
  - 100–10 hPa drops from 1.16 to 0.89 between W_s 0.5 and 1.
  - 300–120 hPa jumps from 0.27 to 0.64 at the same step (the family change).
  - The fallback (dashed) is worse than every point at 100–10 hPa and better than W_s ≥ 1 at
    300–120 hPa.
- **Centre:** RCE T_s 289.9–291.4 K, inside the grey 283–293 K band at every point; fallback 289.5 K.
- **Right:** test 5 ΔOLR rises 4.93 → 6.48 and crosses its limit of 5 between W_s 0 and 0.5. The RCE
  2×CO₂ warming is above its limit of 4.5 at W_s 0 and 0.5 (4.87, 5.05) and below it at W_s ≥ 1
  (3.45–3.58). No W_s is under both limits.

### Step 2: column tests
The trade-off map adds no code to the model, only fit-tool options, so the column tests are those of
2026-12-09: `lw_package_options` and `aerosol_option` pass in `scripts/check`. P3 offline tests 1–7
on every point and the fallback are in the table above.

### Steps 3–5: not run (stop condition 1)
- No T21 or T42 run was made, and nothing is proposed for freezing.
- **Idle-machine cost row and radiation share:** not measured, and they need a window from the owner.
  The share above was measured on a busy machine.
- **Remaining biases:** unchanged from 2026-12-09 (T21 with `ifs_mixed` + snow, no longwave package):
  - stratosphere against ERA5 +6.7 / +15.2 / +16.7 K at 50 / 30 / 20 hPa — the recorded limitation
    (ruling 4);
  - 850 hPa q +21 %.

### Aerosol (ruling 5): the SSA beyond 1.46 µm, recorded
- **The option keeps SSA and g at their 1.46 µm values beyond 1.46 µm** (`tools/macv2_aerosol.py`,
  unchanged).
- **File values** (MACv2 `gt_t_*` global means, 2026-12-09): SSA at 1.78–3.47 µm 0.02–0.37 (medians
  0.04–0.05), while the AOD continues smoothly from 1.46 µm. Not explained in the README or the
  description.
- **Clear-sky TOA net, with − without, on the 2048 T21 control columns** (aerosol uniform everywhere):

| | TOA net | TOA solar | TOA IR (−ΔOLR) | surface net solar | surface LW↓ |
|---|---|---|---|---|---|
| scheme (held SSA) | −3.63 | −4.19 | +0.56 | −8.08 | +1.85 |
| RRTMG, SSA held as the scheme | −3.62 | −4.17 | +0.55 | −6.27 | +1.84 |
| RRTMG, file SSA | **−2.63** | −3.17 | +0.55 | −8.25 | +1.84 |
| **Kinne (2019), ACP 19, 10919, Table 3, total aerosol, clear sky** | **−2.3** | −3.5 | +1.2 | −7.4 | +2.8 (surface IR) |
| Kinne (2019) Table 3, all sky | −1.1 | −1.8 | +0.66 | −5.5 | +1.5 |

- Kinne's clear-sky value uses the gridded monthly aerosol, which is larger over land and bright
  surfaces.
- His IR term (+1.2) is twice the scheme's (+0.56), from coarse dust and sea salt across the whole
  IR, not only the window.
- His surface clear-sky total is −4.6 (solar + IR); ours is −6.2 (scheme), and −4.4 / −6.4 for RRTMG
  held / file SSA.
- **Source:** Table 3 was read from the journal's spreadsheet of the table
  (`acp-19-10919-2019-t03.xlsx`, fetched 2026-12-09). The article HTML was read up to Section 8 by a
  fetch agent; the PDF was too large to fetch.

### Code and tools
- `tools/fit_lw_package.py`: options `--w-strat`, `--olr-mean-bound`; `report` adds the 300–120 and
  300–10 hPa rms and the 1-bar mean OLR residual. No model code changed.
- Outputs (not committed): `out/q27/w0`, `w0.5`, `w1.0`, `w1.5`, `w2.0`, `fallback` (fit, ozone,
  report, `p3_tests.log`, `rce/`), `out/q27/cost`, `out/q27/bin`.

### Figures (`docs/figures/q27/`, opened)
- `tradeoff_map.png` (step 1).

### Measured numbers (summary)
- **Selection metric (300–10 hPa) per W_s 0 / 0.5 / 1 / 1.5 / 2:** 0.87 / 0.86 / 0.77 / 0.78 / 0.80
  K/day; fallback 1.05; P3 defaults 0.99.
- **Test 5:** 4.93 / 5.20 / 5.95 / 6.08 / 6.48; fallback 4.80.
- **RCE:** 289.85 / 289.98 / 291.14 / 291.18 / 291.36 K, 2×CO₂ +4.87 / +5.05 / +3.58 / +3.45 / +3.57;
  fallback 289.53, +4.85.
- **Cost share:** form B 35.8–36.4 %, P3 defaults 29.1–29.3 % (busy machine).
- **Aerosol clear-sky TOA:** −3.63 (scheme), −3.62 / −2.63 (RRTMG held / file SSA), −2.3 (Kinne 2019
  Table 3).

### Not fetched or not read
- **Kinne (2019), ACP:**
  - only Tables 2 and 3 (spreadsheets) were read in full;
  - the text up to Section 8 was read by a fetch agent, Sections 9–11 and the appendices only as an
    unverified summary;
  - the PDF was not fetched (size limit).
- Not explained: the MACv2 SSA anomaly at 1.78–3.47 µm.
- The criterion 4 aquaplanet was not run for any point (none qualified offline).
- Still open from before:
  - the Doppler / Lorentz widths (from memory);
  - NCEP R1 / R2 RH convention not verified;
  - Mauritsen et al. (2012) not read;
  - methane oxidation not looked up (ruling 5 of question 26).

**Review of PR #20 (2026-12-10):** `/code-review` of the PR's diff found nothing to report, so no
fixes were made. The review was not posted on GitHub. The owner merged the PR the same day.

## 2026-12-09 — Owner decision on question 28: one longwave fit with a 2×CO₂ bound (branch `p6a-lw-co2bound`)

**Branch base:** PR #20 was still open when this round started (07:40), so this branch starts from
`p6a-lw-tradeoff` (dee2df0), not from main. It needs that round's fit options. Nothing was merged by me.

### Step 1: weights, stated before the fit (written 07:45, before the fit ran)
- **Form B:** the base's 17 knobs with `lw_n_window`, no CO₂ term; start
  `out/q25/win/cal_m0.25_b799/calibration.json` (as in questions 26 and 27). Then the two-part ozone
  band on the Earth columns with the base held.
- **Unchanged from the question 27 entry:**
  - OLR and LW↓ / 8 W m⁻²;
  - CO₂ pairs / 1 W m⁻²;
  - T_s pairs / 2 W m⁻²;
  - tropospheric heating σ 1.0 K/day, mass-weighted;
  - bounds: OLR and LW↓ rms ≤ 7.9 per fitted p_s, dOLR/dT_s ≥ 1.75, and the mean 1-bar OLR residual
    (270–300 K, 400 ppm, 12 columns) within ±1.9 W m⁻²;
  - penalty scale 0.5, then 0.002 W m⁻².
- **W_s = 0** (ruling 5): the stratospheric layers are not in the fit.
- **New hard bound:** OLR(400 ppm) − OLR(800 ppm) ≤ **4.45 W m⁻²** (RRTMG 4.05 + 10 %), on the 1 bar,
  288 K, RH 0.75 moist-adiabat column without ozone. That is the column of the report's 2×CO₂ number,
  and P3 test 5 gives the same value to 0.01 W m⁻². It uses the same one-sided penalty, with no margin
  under the owner's 4.45.
- **Evaluation cap:** 300 per phase as before. If the optimizer reports that it has not converged
  (status 0), the fit reruns with the cap raised to 1000, and this entry says so.
- No weight is revised after the fit.

### Outcome: path N. Criterion 4 failed, so the longwave work is closed; the T42 record keeps the P5 rows
- **Step 1, the fit:** it converged in 192 evaluations (status 3, xtol), so the cap was not raised.
  The 2×CO₂ bound is active (4.4504 against 4.45). The set passes every P3 criterion offline,
  including the RCE with the ozone band (+4.41 K), at a busy-machine cost share of 37.0–37.1 %.
  Path L qualified.
- **Path L:**
  - column tests pass;
  - the T21 record has no stop (the stratosphere and 100 hPa checks pass);
  - **criterion 4 fails.** The T21 aquaplanet is not in a steady climate after 10 years (+0.32 K/yr
    over years 5–10; net TOA +1.04 W m⁻²).
  - By ruling, path N. The path L T42 had started early; it was stopped at day 480 and is not
    scored.
- **The control shows that criterion 4 fails on current code without the set** (+0.24 K/yr,
  299.5 K, against 286.5 K steady when question 10 was closed). The failure is therefore not
  specific to the longwave set; question 29.
- **Step 3, path N** (T42, gate length, `ifs_mixed` + snow on ice 0.5 + salinity 0.98, aerosol off):
  - 17 / 19 P5 rows, the same as gate A. No row lost; G 1.40, P 3.36: no stop.
  - Net TOA −0.83 W m⁻² (diagnostics, years 2–6) against CERES +1.02.
- **Step 4:** freeze proposal (question 29). More than 1.5 W m⁻² remains against CERES, so the
  closing knob is named below and not run.

### Step 1: the fit (`out/q28/fit`; `tools/fit_lw_package.py fit --no-co2 --w-strat 0 --olr-mean-bound 1.9 --co2-288-max 4.45`, then `ozone`)
- Converged in 192 evaluations (status 3, xtol); cost 1497.18. Cap 300, not raised.
- Knobs (`out/q28/fit/package_knobs.toml`):
  - `lw_rest = [0.26857, 26.443, 673.28, 0.0088626]`
  - `lw_window = [1.3433e-06, 268.14, 6127.8, 0.061945]`
  - `lw_n = 0.63268`, `lw_n_co2 = 0.036010`
  - `lw_rest_strong = [15.116, 272.34, 1902.4, 4.3173]`, `lw_strong_share = 0.42338`
  - `lw_co2_curvature = 0.22576`, `lw_n_window = 0.34917`
  - `lw_ozone_band = [0.12099, 10.384, 0.23858]` (fitted with the base held)

**P3 table** (offline; the RCE with the ozone band, ruling 2):

| P3 criterion | limit | Q28 set | verdict |
|---|---|---|---|
| 1 tests 1–7 | as written | test 4: 248.97 W m⁻², slope 1.774; test 5: 4.45; test 6: 0.196 / 0.116; test 7 passes | pass |
| 2 OLR rms ≤ 8 at 0.3 / 0.5 / 1 bar | ≤ 8 | 4.94 / 2.58 / 2.52 | pass |
| 2 LW↓ rms ≤ 8 at 0.3 / 0.5 / 1 bar | ≤ 8 | 7.90 / 5.35 / 4.70 | pass |
| 3 SCM RCE | 283–293 K | 289.86 K (the year before: 289.86); energy residual 5.9e-10 | pass |
| 3 2×CO₂ | +1.5 to +4.5 K | 294.27 K: **+4.41** | pass |
| 4 T21 aquaplanet, 10 years | steady, closure ≤ 0.5, G ≤ 2.0 | +0.32 K/yr (years 5–10), net TOA +1.04; closure 0.055, G 1.35 | **fail** (see below) |
| 5 radiation share of a T42 step | < 40 % | 37.0–37.1 % (busy machine; P3 defaults 29.3–29.5 %) | pass |

At 2 / 3 bar (not a criterion): OLR rms 7.18 / 13.22, LW↓ 6.27 / 8.25.

**Other numbers:**

| quantity | value |
|---|---|
| mean 1-bar OLR residual (12 columns) | −1.90 W m⁻² (bound ±1.9) |
| dOLR/dT_s | 1.750 (bound ≥ 1.75) |
| 2×CO₂ ΔOLR, 288 K column, without / with ozone | 4.45 / 4.26 W m⁻² |
| Earth heating rms 100–10 / 300–120 / 300–10 hPa | 1.14 / 0.25 / 0.86 K/day |
| Earth clear-sky OLR bias | −2.82 W m⁻² |
| stratospheric heating rms by band | 2.15 / 1.49 / 0.77 / 0.55 / 0.48 K/day |
| ozone band f, τ_core, τ_wing | 0.121, 10.38, 0.2386 |
| ozone band dOLR (RRTMG) | −6.72 (−6.73) W m⁻²; column rms 0.85, heating rms 0.102 K/day |
| ozone band OLR effect by latitude band | −2.30, −5.29, −7.54, −8.06, −7.41, −5.48, −3.72 W m⁻² |

### Path L
**Column tests:** `lw_package_options`, `aerosol_option` and
`salinity_factor_conserves_and_evaporates_less` pass; `scripts/check` OK (173 lib tests).

**T21 record, 1 + 2 years** (`cases/bench/q28/t21_lw_sal_aer.toml`, `out/q28/t21/lw_sal_aer`):
`ifs_mixed` + snow on ice 0.5 + salinity 0.98 + aerosol + the Q28 longwave set.
- Run health: Courant max 0.467, no step above 0.8; energy 0.085 W m⁻²; water −5.3e-6 mm/day.
- **Net TOA**, years 2–3: +2.61 W m⁻². The same record without the longwave set
  (`out/q26/t21/sal_aer`) gives −1.04, and the control (`out/humid/t21/budget`) +6.26.
- **Split against the control:** clear SW −5.02, SW CRE +5.24, clear OLR −0.01, LW CRE −3.86.
- Maps N 2.78, diagnostics 2.57 (CERES 1.06).
- PW Δ −1.70 kg m⁻²; P 2.97 mm/day.
- Moisture budget: boundary layer 2.974, convection −0.586, large-scale −2.387 mm/day.
- q/ERA5−1 at 850 / 500 / 300 / 200 / 100 / 50 / 30 / 20 / 10 hPa:
  +22 / +14 / +9 / +4 / −10 / −49 / −67 / −76 / −85 %.
- RH at 850 / 500 / 200 hPa: 81 / 54 / 58 % (ERA5 63 / 37 / 24).
- **T − ERA5 (K)** at 200 / 150 / 100 / 70 / 50 / 30 / 20 / 10 hPa:

| band | control | sal_aer (no LW set) | lw_sal_aer |
|---|---|---|---|
| global | −5.2 −6.9 −5.0 −2.9 +2.4 +11.4 +13.5 +2.3 | −4.6 −5.0 −2.4 +0.9 +6.7 +15.2 +16.7 +5.0 | −3.8 −4.2 −0.7 +4.3 +9.1 +12.6 +9.5 −4.3 |
| 20S–20N | −1.2 −0.8 −1.9 −4.9 −0.9 +7.2 +8.6 −1.9 | −2.3 −1.1 −0.5 +0.1 +4.9 +11.9 +12.3 +1.0 | −1.7 −0.3 +1.9 +5.3 +8.5 +10.0 +5.5 −9.0 |
| 20–40N | −2.3 −4.2 −4.3 −5.1 −2.5 +5.8 +8.8 −0.7 | −2.3 −3.1 −2.5 −1.7 +2.2 +10.6 +13.0 +2.5 | −1.2 −1.7 −0.1 +1.9 +5.3 +8.6 +5.8 −7.4 |
| 40–20S | −3.0 −4.7 −3.6 −3.0 −0.2 +7.0 +9.6 +0.5 | −2.1 −3.1 −2.3 −0.6 +3.5 +11.1 +13.0 +3.1 | −1.3 −1.9 +0.2 +3.1 +6.6 +9.1 +5.9 −6.8 |
| 40–65N | −9.5 −14.2 −9.9 −3.0 +4.4 +14.1 +16.5 +4.4 | −7.5 −10.5 −6.0 +0.2 +7.5 +16.7 +18.9 +6.8 | −6.2 −9.2 −4.4 +2.3 +8.8 +13.7 +11.5 −1.8 |
| 65–40S | −11.0 −14.6 −8.4 +0.4 +8.7 +19.0 +21.0 +8.3 | −7.9 −9.9 −4.1 +3.1 +10.8 +21.1 +23.2 +10.7 | −7.5 −9.7 −3.5 +4.7 +11.9 +17.7 +15.7 +2.4 |
| 65–90N | −16.2 −18.8 −10.6 +0.5 +11.5 +24.2 +26.4 +11.4 | −13.1 −13.6 −4.9 +5.2 +15.0 +26.3 +27.8 +12.7 | −11.9 −12.6 −4.3 +6.2 +15.3 +22.3 +20.4 +5.5 |
| 90–65S | −10.9 −12.5 −4.8 +6.5 +17.7 +31.0 +33.8 +16.7 | −8.3 −7.9 +0.3 +10.6 +21.3 +34.5 +37.3 +19.7 | −7.9 −8.5 −1.3 +9.1 +19.2 +28.3 +28.0 +13.3 |

- **Stop checks pass:**
  - The largest rise against `sal_aer` at 50 / 30 / 20 hPa is +3.6 K (tropics, 50 hPa); the
    limit is 5.
  - The tropical 100 hPa bias is +1.9 against −0.5 K: 1.4 K worse in magnitude, against a
    limit of 2.
  - Noted: at 70 hPa in the tropics the bias goes from +0.1 to +5.3 K.
- **P5 rows (T21):** 16 / 19, the same count as `sal_aer` and the control, but different rows.
  - Fails: zonal P correlation 0.816, named regions (central Australia wrong), NH snow 30.3 / 0.1.
  - G 1.88 passes (control 2.05).
  - Table: `out/q28/cmp/p5_rows_t21.md`.

**Criterion 4: T21 aquaplanet, 10 years.**
- Case `cases/bench/q28/aquaplanet_t21_lw.toml`, run `out/q28/aqua/lw`. It is the question 10 case
  (`cases/bench/p4_aquaplanet/aquaplanet_t21.toml`, clouds) with the longwave set; the length is
  10 years and the climatology covers years 6–10.
- The control `cases/bench/q28/aquaplanet_t21_ctl.toml` (`out/q28/aqua/ctl`) is the same case on
  current code with the P3 default longwave. It was run to attribute the result, not to choose
  anything.

| T21 aquaplanet | Q10 retest (2026-11-18, P4 code) | control, current code | Q28 set |
|---|---|---|---|
| T_s at the end of years 0, 2, 4, 6, 8, 10 (K) | 286.5 (years 11–30) | 285.9, 293.6, 297.1, 298.8, 299.2, 299.5 | 285.9, 295.5, 299.2, 300.6, 301.5, 301.7 |
| T_s trend, years 5–10 / 8–10 (K/yr) | −0.004 (20 years) | +0.24 / +0.16 | +0.32 / +0.07 |
| net TOA, years 6–10 (W m⁻²) | −0.17 | +0.90 | +1.04 |
| closure (W m⁻²) | 0.10 | 0.061 | 0.055 |
| G | 1.21 | 1.35 | 1.35 |
| Courant max, steps > 0.8 | — | 0.765 / 0 | 0.779 / 0 |
| planetary albedo | — | 0.295 | 0.297 |

- **Verdict: criterion 4 fails.**
  - The trend fails 0.02 K/yr.
  - Net TOA minus the closure residual is +0.98 / +0.84 W m⁻², outside ±0.3 (question 12).
- Measured with the yearly instantaneous T_s in `diagnostics.csv`: the case writes one row per
  year, so `tools/equilibrium.py` (which needs ≥ 12 rows per year) cannot be applied.
- Both runs approach a state 13–15 K warmer than the P4 retest. Net TOA falls to 0.2–0.4 W m⁻² in
  year 10. The set adds 2.2 K.
- Not attributed: which change since 2026-11-18 warms the case.
  - Candidates are the P5 cloud and convection freeze of 2026-12-03 (`conv_coef`, `conv_max`,
    `water_ratio`, `water_max`, the `low_cloud` / LTS settings, `bl_trigger_rh`,
    `deep_requires_pt`) and the surface changes of P5 and P6a.
  - I did not run the bisection; question 29.
- Figure: `docs/figures/q28/aquaplanet_drift.png`.

**Path L ends here; path N by ruling.** The path L T42 (`cases/bench/q28/t42_path_l.toml`) was
started early to save time. It was stopped at day 480 and is kept unscored in
`out/q28/t42/path_l_stopped`.

### Step 3: T42 record, path N (`cases/bench/q28/t42_path_n.toml`, `out/q28/t42/path_n`)
- `cases/bench/humid/t42_mixed_snow.toml` (`ifs_mixed` + snow on ice 0.5) plus ocean salinity
  0.98, aerosol off, P3 default longwave. Gate length (1 + 5 years), 8 threads.
- 14 624 s wall, alongside the 4-thread control aquaplanet.
- Run health:
  - Courant max 0.795; no step above 0.8; no abort;
  - energy −0.012 W m⁻²; water −1.4e-6 mm/day.

**P5 rows (19), years 2–6** (`tools/p5_rows.py`, `out/q28/cmp/p5_rows_t42.md`):

| P5 row | gate A | Q25 T42 record (`out/q25/t42/mixed_snow`) | path N |
|---|---|---|---|
| global P 2.4–3.4 | ✓ 3.16 | ✓ 3.39 | ✓ 3.36 |
| zonal P corr ≥ 0.85 | ✓ 0.876 | ✓ 0.888 | ✓ 0.892 |
| tropical peak 5–9 | ✓ 6.79 at 7° | ✓ 7.01 at 7° | ✓ 7.00 at 7° |
| subtropical minima < 2.5 | ✓ 1.88 / 1.90 | ✓ 2.18 / 2.16 | ✓ 2.20 / 2.10 |
| P map corr ≥ 0.60 | ✓ 0.797 | ✓ 0.806 | ✓ 0.797 |
| land T2m RMSE ≤ 4.5 K | ✓ 3.80 (bias +3.04) | ✓ 2.65 (+1.70) | ✓ 2.43 (+1.45) |
| Jul−Jan T2m corr ≥ 0.90 | ✓ 0.976 | ✓ 0.986 | ✓ 0.985 |
| Jul−Jan amplitude 0.75–1.3 | ✓ 0.933 | ✓ 0.955 | ✓ 0.985 |
| SLP DJF/JJA corr ≥ 0.60 | ✓ 0.899 / 0.944 | ✓ 0.903 / 0.958 | ✓ 0.909 / 0.951 |
| jets 200 hPa 30–55 at 25–45° | ✓ 41.3 at 38°, 47.2 at −35° | ✓ 39.6 at 38°, 44.2 at −32° | ✓ 40.2 at 38°, 43.7 at −32° |
| monsoon ≥ 3 | ✓ 15.51 | ✓ 14.62 | ✓ 16.95 |
| Köppen main ≥ 60 % | ✓ 0.747 | ✓ 0.730 | ✓ 0.737 |
| named regions | ✓ all | ✓ all | ✓ all |
| diurnal range | ✓ 12.2 / 0.46 | ✓ 12.1 / 0.50 | ✓ 12.2 / 0.50 |
| NH snow Feb/Aug | ✗ 27.9 / 0.9 | ✗ 30.0 / 1.3 | ✗ 30.4 / 1.0 |
| G ≤ 2.0 | ✓ 1.54 | ✓ 1.38 | ✓ 1.40 |
| energy closure ≤ 0.5 | ✓ 0.02 | ✓ 0.01 | ✓ 0.01 |
| water closure ≤ 1e-3 | ✓ 7.6e-07 | ✓ 7.0e-08 | ✓ 9.9e-07 |
| cost ≤ 30 min/yr | ✗ 46.6 | ✗ 41.8 | ✗ 40.6 (**busy machine**) |
| rows passed | 17 / 19 | 17 / 19 | 17 / 19 |

- **Stop checks:** no row lost against gate A (0 of the allowed 2); G 1.40 inside its band; P 3.36 ≤ 3.4
  (0.04 from the limit). No stop.
- NH snow is the recorded limitation of P5. The cost row was measured on a busy machine (the control
  aquaplanet and other sessions ran alongside); see "Cost" below.

**Net TOA against CERES EBAF** (`tools/record_compare.py --control out/p5/H/gates/gate_a --years 2 6`,
`out/q28/cmp/t42/`; energy split by `tools/energy_diag.py`, model − CERES as contributions to N):

| run | N diag | N maps | insolation | clear SW | SW CRE | clear OLR | LW CRE | N − CERES |
|---|---|---|---|---|---|---|---|---|
| gate A | +4.45 | +4.63 | −0.08 | +2.96 | −7.25 | +6.76 | +1.22 | **+3.61** |
| Q25 T42 record | −1.26 | −1.08 | −0.08 | +1.80 | −4.34 | +1.44 | −0.92 | **−2.10** |
| path N | −0.83 | −0.66 | −0.07 | +1.73 | −3.50 | +1.40 | −1.24 | **−1.68** |

CERES +1.02 W m⁻² on the T42 grid. Path N by band (contributions to the global N − CERES):

| band | clear SW | SW CRE | clear OLR | LW CRE | N − CERES |
|---|---|---|---|---|---|
| 90–65S | +0.37 | +0.44 | −0.03 | −0.11 | +0.66 |
| 65–40S | +0.51 | +1.12 | +0.37 | +0.26 | +2.21 |
| 40–20S | −0.10 | +0.06 | +0.13 | −0.27 | −0.26 |
| 20S–20N | +0.24 | **−5.46** | +0.96 | −1.49 | **−5.77** |
| 20–40N | +0.60 | −0.46 | −0.02 | −0.16 | −0.00 |
| 40–65N | −0.11 | +0.65 | −0.01 | +0.31 | +0.89 |
| 65–90N | +0.22 | +0.15 | −0.01 | +0.22 | +0.60 |

The tropical SW CRE is −16.3 W m⁻² too strong as a band mean (question 13's tropical CRE
excess). The other bands partly cancel it.

**Precipitation and the subtropical minima:** global 3.36 mm/day (gate A 3.16); tropical peak 7.00
at 7°; subtropical minima 2.20 / 2.10 (limit 2.5; gate A 1.88 / 1.90); zonal correlation 0.892; map
correlation 0.797.

**Humidity against ERA5** (`tools/humidity_bias.py --years 2 6 --lon-stride 2`, global annual mean):

| p (hPa) | gate A RH / q−1 | Q25 record RH / q−1 | path N RH / q−1 | ERA5 RH |
|---|---|---|---|---|
| 850 | 80 / +20 % | 78 / +17 % | 78 / +15 % | 63 |
| 700 | 60 / +22 % | 56 / +12 % | 56 / +10 % | 46 |
| 500 | 51 / +36 % | 42 / +11 % | 42 / +7 % | 37 |
| 300 | 54 / +67 % | 34 / −0 % | 34 / −6 % | 32 |
| 200 | 63 / +112 % | 28 / −5 % | 28 / −10 % | 24 |
| 100 | 35 / +112 % | 10 / −14 % | 10 / −16 % | 18 |

Stratospheric T − R1 (path N, years 2–6) at 50 / 30 / 20 hPa, global +6.0 / +13.0 / +14.1 K; tropics
+5.6 / +10.1 / +9.9; 90–65S +17.8 / +31.5 / +34.5. That is gate A +4.9 to +5.2 K. The rise
comes from `ifs_mixed` (the Q25 record has the same), as recorded in question 25.

### Step 4: report and freeze proposal
**Items, sources and measured effects (T42, years 2–6):**

| item | source | from → to | measured effect |
|---|---|---|---|
| `saturation = "ifs_mixed"` + `snow_on_ice = 0.5` | IFS Cy41r2 Part IV (mixed-phase saturation); question 24/25 | gate A → Q25 T42 record | N −5.71 W m⁻²; clear OLR −5.32, LW CRE −2.15, SW CRE +2.92, clear SW −1.16; PW −1.89 kg m⁻²; RH 850 80 → 78 %, q 300 hPa +67 % → 0; land T2m RMSE 3.80 → 2.65; rows 17 → 17; strat. +5 K |
| `[surface.ocean] salinity = 0.98` | IFS Cy41r2 Part IV eq. 8.161; Sverdrup (1942) | Q25 T42 record → path N | N +0.43; SW CRE +0.84, LW CRE −0.32, clear SW −0.07, clear OLR −0.04; PW −0.50; P −0.035 mm/day; q 850 +17 → +15 %; land T2m RMSE 2.65 → 2.43; rows 17 → 17 |
| longwave set Q28 | this entry | — | closed (criterion 4) |
| MACv2 aerosol | Kinne (2019) | — | off on path N |

**What remains** (path N against CERES and ERA5):
- **Net TOA −1.68 W m⁻²** against CERES (maps; diagnostics −1.85), almost all of it from the tropical
  SW CRE (−5.46 as a global contribution), partly cancelled at 65–40S (+2.21).
- **Stratosphere:** +6 / +13 / +14 K globally at 50 / 30 / 20 hPa against R1; a recorded
  limitation (ruling 5 of question 28). The LW set would have lowered 30 / 20 hPa by about 3–7 K at
  T21 and raised 70 hPa in the tropics by 5 K.
- **850 hPa humidity:** RH 78 % against ERA5 63 %, q +15 %.
- **Omitted on path N, with sizes:**
  - LW ozone band: offline dOLR −6.72 W m⁻² on the Earth columns (RRTMG −6.73). In the T21
    record the whole LW set changed net TOA by +3.65 W m⁻² (+2.61 against −1.04 for `sal_aer`;
    clear OLR −0.01 and LW CRE −3.86 against the control). That is the set with its refitted
    base, not the band alone.
  - MACv2 aerosol: offline clear-sky TOA −3.63 W m⁻² (RRTMG −3.62; Kinne 2019 Table 3 clear-sky
    −2.3, all-sky −1.1). Including it would move path N's N about −1 to −2 W m⁻² further from
    CERES (not run at T42).
- NH snow (recorded limitation) and the cost row (busy machine).

**Closing knob (named, not run; −1.68 > 1.5 W m⁻² remains):**
- The term is the tropical SW CRE. The knob that acts on it is the convective cloud cover cap
  `conv_max` (P5 frozen 0.4404; convective cover c = min(cap, b ln(1 + P))). The in-cloud water
  ratio `water_ratio` acts on all clouds at once, so it would also move the extratropics, where
  the split is already of the other sign.
- **Cost:**
  - it reopens the P5 frozen cloud set (an owner decision);
  - one T42 gate-length run per value, about 4 h wall at 8 threads on a busy machine. At least 2
    values, so 8–10 h;
  - P4 criteria 1–3 (cover 0.5–0.75 and the shape row) and the 19 P5 rows must be rechecked;
  - criterion 4 of P3 cannot be used to check it until question 29 is resolved.
- I have not run it.

**Freeze proposal (question 29):** freeze path N's three settings (`saturation = "ifs_mixed"`,
`snow_on_ice = 0.5`, `[surface.ocean] salinity = 0.98`) as the Earth settings. Keep the P3 default
longwave and the aerosol off. Whether they become model defaults (with the P1–P3 reruns and new
regression references) or Earth-case settings is the owner's call. Nothing is frozen or changed
by me.

### Cost (ruling 7: busy values, marked)
- **Idle-machine measurement (requested; the machine was not idle):**
  - At 05:00 the machine was busy (steamwebhelper 100 %, Firefox 20 %).
  - Run at 07:20, with Godot jobs of another session from 07:29:
    - gate A 49.216 ms/step = 28.8 min/yr (one Firefox sample interfering; the P5 idle record is
      27.8);
    - `t42_mixed_snow` 53.518 ms/step = 31.3 min/yr (Godot interfering).
  - Radiation share at 1 thread: P3 defaults 64.9 % × 45.5 % ≈ 29.5 %; W_s 1.0 set 36.4 %; fallback
    36.6 / 36.2 %.
  - Q28 set 37.0–37.1 % (defaults 29.3–29.5 %).
- **Path N T42:** 40.6 min/yr at 8 threads, busy (alongside a 4-thread run).
- All busy values; the idle window is the owner's to announce.

### Code, cases and tools
- `tools/fit_lw_package.py`: option `--co2-288-max` (the one-sided 2×CO₂ bound on the 288 K column);
  the fit records the optimizer status and the bound's value. No model code changed.
- Cases (`cases/bench/q28/`):
  - `aquaplanet_t21_lw.toml`, `aquaplanet_t21_ctl.toml`;
  - `t21_lw_sal_aer.toml`;
  - `t42_path_l.toml` (stopped), `t42_path_n.toml`.
- Outputs (not committed): `out/q28/fit`, `out/q28/aqua/{lw,ctl}`, `out/q28/t21/lw_sal_aer`,
  `out/q28/t42/{path_n,path_l_stopped}`, `out/q28/cmp/`, `out/q28/bench_*.txt`.

### Figures (`docs/figures/q28/`, opened)
- `aquaplanet_drift.png`: the T21 aquaplanet, end-of-year global T_s and annual net TOA over 10 years,
  control (current code, P3 default longwave) against the Q28 set. Both rise from 285.9 K and level
  off near 299.5 / 301.7 K. The net TOA falls from 10.7 / 14.2 W m⁻² in year 1 to 0.2–0.4 in year 10.
  The dashed line marks the question 10 retest (286.5 K).

### Measured numbers (summary)
- **Fit:** 192 evaluations, status 3; test 5 4.45; RCE 289.86 K, +4.41 K; cost share 37.0–37.1 % (busy).
- **T21 record (with the set):** N +2.61 (without −1.04, control +6.26); 16 / 19 rows.
- **Aquaplanet, 10 years:** set +0.32 K/yr, 301.7 K; control +0.24 K/yr, 299.5 K.
  Question 10: 286.5 K, −0.004 K/yr.
- **T42 path N:** 17 / 19 rows (gate A 17, Q25 17); N −0.83 (diagnostics) against CERES +1.02;
  split clear SW +1.73, SW CRE −3.50, clear OLR +1.40, LW CRE −1.24; P 3.36; minima 2.20 / 2.10;
  RH 850 78 % (ERA5 63).

### Not fetched or not read
- Nothing new was fetched this round.
- Not run:
  - the bisection of the aquaplanet warming since question 10;
  - the closing knob;
  - path N with the aerosol;
  - the T42 of path L (stopped at day 480).
- Still open from before:
  - Kinne (2019) Sections 9–11 and the appendices (unverified summary only), and the PDF;
  - the MACv2 SSA anomaly at 1.78–3.47 µm;
  - the Doppler / Lorentz widths (from memory);
  - the NCEP R1 / R2 RH convention;
  - Mauritsen et al. (2012);
  - methane oxidation.

**Review of PR #21 (2026-12-10):** `/code-review` of the PR's diff against main found nothing to
report, so no fixes were made. The diff still held PR #20's commits, so those were reviewed a second
time. The review was not posted on GitHub. The owner merged the PR the same day.

## 2026-12-10 — Owner decision on question 29: aquaplanet check, path L T42 record, cost, freeze proposal (branch `p6a-q29-pathl`)

**Decision** (2026-12-10, follows PR #21), in short:
- PRs #20 and #21 are merged by the owner; this branch starts from main 1e7e87f.
- The aquaplanet gate of the question 28 decision is withdrawn (the owner's error). The case run is
  P4 row 4, recorded not met at 299.63 K and withdrawn as a closing condition on 2026-11-25. P3
  criterion 4 stays closed as ruled on 2026-11-23. No criterion changes.
- Question 29 (ii): no bisection and no 30-year run. Step 1 checks the control against the P4 record.
- Path L is reopened: the question 28 longwave set with the ozone band, plus `ifs_mixed`,
  `snow_on_ice` 0.5, salinity 0.98 and the MACv2 aerosol. No new fit and no change to the set.
- Question 29 (iii): `conv_max` is not run; the P5 cloud set stays frozen.
- Question 29 (i): no freeze this round; step 4 prepares the owner's ruling.
- The stratospheric warm bias, the 850 hPa humidity excess and the tropical 70 hPa warming of the
  set are recorded limitations, not targets.
- P6a stays open, P6b is not started. Physics runs keep priority on threads.

### Step 0
- Branch `p6a-q29-pathl` from main 1e7e87f (PR #21 merged). Pinned binary `out/q29/bin/toyclim`
  (release build of 1e7e87f).
- `scripts/check` passes (fmt, clippy, 173 + 8 + 2 tests, including the column tests of the path L
  options: `lw_package_options`, `aerosol_option`, `salinity_factor_conserves_and_evaporates_less`,
  `conservation_with_ifs_mixed_saturation`).
- The review entries for PRs #20 and #21 are at the end of the question 27 and 28 entries.

### Step 1: the question 28 control against the P4 row 4 record (no new runs; `tools/aqua_vs_record.py`)
- **The record:** the P4 row 4 run is `out/p5/F/rerun/slab_t21_400`. Its case is
  `cases/bench/p4_aquaplanet/gate_t21_400.toml`, it ran 45 years from day 0 with daily diagnostics
  rows, and the gate binary was built from 20d9a75 plus the changes committed as de09870. The
  climatology of years 41–45 gives the 299.63 K.
- **The control:** `out/q28/aqua/ctl`, case `cases/bench/q28/aquaplanet_t21_ctl.toml`, run with
  854056c (main of 2026-12-09), 10 years with one diagnostics row per year.
- **Case differences:** only the header comments, the description, the length (45 against
  10 years), `diagnostics_every = "1day"` in the record (not set in the control: one row per output,
  i.e. per year) and the climatology start (day 14 610 against 1826.25). The physics blocks are
  identical. The control was derived from `aquaplanet_t21.toml`, the question 10 case, whose
  physics block is the same.
- **Code differences between the two binaries:** everything added since de09870, i.e. the P5
  run-health record and radiation-interval option, the P6a ocean transport, `lw_ozone_tau`,
  `lw_ozone_p` / `lw_ozone_width`, `ifs_mixed`, the moisture budget, `snow_on_ice`, `lw_n_window`,
  the longwave package keys, salinity and the aerosol, and the cleanup of 2026-12-06 (d6a8593). All
  are off in this case, and each was checked bitwise neutral when it was added. One default changed
  after de09870: the land snow-cover scale S_c, 15 → 8.8 kg m⁻² (aaba8c8, P5). It acts only on land
  snow, and this aquaplanet has no land.

| Year | T_s, end of year, record (K) | control (K) | Δ | Net TOA, annual mean, record (W m⁻²) | control | Annual-mean T_s, record (daily rows) |
|---|---|---|---|---|---|---|
| 0 | 285.88 | 285.88 | 0.00 | | | |
| 1 | 290.75 | 290.75 | 0.00 | 10.73 | 10.73 | 287.84 |
| 2 | 293.55 | 293.55 | 0.00 | 8.54 | 8.54 | 291.81 |
| 3 | 295.60 | 295.60 | 0.00 | 5.85 | 5.85 | 294.40 |
| 4 | 297.12 | 297.12 | 0.00 | 4.57 | 4.57 | 296.09 |
| 5 | 298.17 | 298.17 | 0.00 | 3.09 | 3.09 | 297.30 |
| 6 | 298.77 | 298.77 | 0.00 | 2.16 | 2.16 | 298.16 |
| 7 | 299.27 | 299.27 | 0.00 | 1.17 | 1.17 | 298.72 |
| 8 | 299.16 | 299.16 | 0.00 | 0.65 | 0.65 | 299.03 |
| 9 | 299.44 | 299.44 | 0.00 | 0.14 | 0.14 | 299.14 |
| 10 | 299.49 | 299.49 | 0.00 | 0.38 | 0.38 | 299.27 |

- **The control reproduces the record bitwise.** All 11 diagnostics rows of the control equal the
  record's rows at the same steps in every column (as text), and all 77 yearly field files
  (`ts`, `tos`, `sic`, `sit`, `snw`, `precip`, `tas` at years 0–10) are byte-identical
  (`cmp`). The difference at year 10 is 0 K, within the 0.5 K of the step.
- **Result: the item is closed as the known P4 row 4.** The 299.5 K of question 28 is the P4 row 4
  state (299.63 K at years 41–45 of the same run), reached in about 10 years from the jw06/tj16
  start. Nothing changed between de09870 and main in this case. The 286.5 K of question 10 was
  measured on the cloud knobs of 2026-11-18, before the Earth cloud tuning (ruling 2).
- Output: `out/q29/aqua/ctl_vs_p4row4.{txt,json}`.

### Step 2: T42 record of path L (`out/q29/t42/path_l`)
- **Case:** `cases/bench/q28/t42_path_l.toml`, unchanged from question 28. The path L set is
  `ifs_mixed`, snow on ice 0.5, salinity 0.98, the MACv2 aerosol, and the question 28 longwave set
  with the ozone band. The run is gate length (2191.5 days, climatology years 2–6).
- **Restart:** a restart is written only at the end of a run or after a crash
  (`toyclim-headless`, `dump_restart`). The question 28 run stopped at day ~480
  (`out/q28/t42/path_l_stopped`) has none, so the run was started from day 0, as the ruling
  allows.
- **Run:** 2026-12-10 08:50–13:11 UTC, 12 threads, pinned binary 1e7e87f, 15 660 s wall. The
  machine was busy alongside other work (load 11–15).
- **Run health:**
  - Courant maximum 0.779 (day 1448, 43° N, σ 0.16); no step above 0.8; no abort, no NaN.
  - Energy closure −0.010 W m⁻²; water −1.2e-6 mm/day.
- **Stop checks:**
  - No P5 row is lost against gate A (0 of the 2 allowed).
  - G is 1.49, inside its band (≤ 2.0).
  - Global P is 3.17 ≤ 3.4.
  - No stop.

**P5 rows (19), years 2–6** (`tools/p5_rows.py`, `out/q29/score/p5_rows.md`):

| P5 row | gate A | Q25 T42 record | path N | path L |
|---|---|---|---|---|
| global P 2.4–3.4 | ✓ 3.16 | ✓ 3.39 | ✓ 3.36 | ✓ 3.17 |
| zonal P corr ≥ 0.85 | ✓ 0.876 | ✓ 0.888 | ✓ 0.892 | ✓ 0.895 |
| tropical peak 5–9 | ✓ 6.79 at 7° | ✓ 7.01 at 7° | ✓ 7.00 at 7° | ✓ 6.38 at 7° |
| subtropical minima < 2.5 | ✓ 1.88 / 1.90 | ✓ 2.18 / 2.16 | ✓ 2.20 / 2.10 | ✓ 2.03 / 1.99 |
| P map corr ≥ 0.60 | ✓ 0.797 | ✓ 0.806 | ✓ 0.797 | ✓ 0.794 |
| land T2m RMSE ≤ 4.5 K | ✓ 3.80 (bias +3.04) | ✓ 2.65 (+1.70) | ✓ 2.43 (+1.45) | ✓ 2.82 (+1.91) |
| Jul−Jan T2m corr ≥ 0.90 | ✓ 0.976 | ✓ 0.986 | ✓ 0.985 | ✓ 0.980 |
| Jul−Jan amplitude 0.75–1.3 | ✓ 0.933 | ✓ 0.955 | ✓ 0.985 | ✓ 0.979 |
| SLP DJF/JJA corr ≥ 0.60 | ✓ 0.899 / 0.944 | ✓ 0.903 / 0.958 | ✓ 0.909 / 0.951 | ✓ 0.910 / 0.945 |
| jets 200 hPa 30–55 at 25–45° | ✓ 41.3 at 38°, 47.2 at −35° | ✓ 39.6 at 38°, 44.2 at −32° | ✓ 40.2 at 38°, 43.7 at −32° | ✓ 36.4 at 38°, 44.0 at −35° |
| monsoon ≥ 3 | ✓ 15.51 | ✓ 14.62 | ✓ 16.95 | ✓ 16.88 |
| Köppen main ≥ 60 % | ✓ 0.747 | ✓ 0.730 | ✓ 0.737 | ✓ 0.716 |
| named regions | ✓ all | ✓ all | ✓ all | ✓ all |
| diurnal range | ✓ 12.2 / 0.46 | ✓ 12.1 / 0.50 | ✓ 12.2 / 0.50 | ✓ 12.2 / 0.47 |
| NH snow Feb/Aug | ✗ 27.9 / 0.9 | ✗ 30.0 / 1.3 | ✗ 30.4 / 1.0 | ✗ 29.2 / 1.0 |
| G ≤ 2.0 | ✓ 1.54 | ✓ 1.38 | ✓ 1.40 | ✓ 1.49 |
| energy closure ≤ 0.5 | ✓ 0.02 | ✓ 0.01 | ✓ 0.01 | ✓ 0.01 |
| water closure ≤ 1e-3 | ✓ 7.6e-07 | ✓ 7.0e-08 | ✓ 9.9e-07 | ✓ 9.7e-07 |
| cost ≤ 30 min/yr (run wall time, busy) | ✗ 46.6 | ✗ 41.8 | ✗ 40.6 | ✗ 43.5 |
| rows passed | 17 / 19 | 17 / 19 | 17 / 19 | 17 / 19 |

The cost row in this table comes from each run's own wall time on a busy machine. The idle-machine
values are under step 3.

**Net TOA against CERES EBAF** (`tools/record_compare.py --control out/p5/H/gates/gate_a --years 2 6`,
`out/q29/cmp/t42/`; split by `tools/energy_diag.py`; model − CERES, as contributions to N):

| run | N diag | N maps | insolation | clear SW | SW CRE | clear OLR | LW CRE | N − CERES |
|---|---|---|---|---|---|---|---|---|
| gate A | +4.47 | +4.63 | −0.08 | +2.96 | −7.25 | +6.76 | +1.22 | **+3.61** |
| Q25 T42 record | −1.26 | −1.08 | −0.08 | +1.80 | −4.34 | +1.44 | −0.92 | **−2.10** |
| path N | −0.81 | −0.66 | −0.07 | +1.73 | −3.50 | +1.40 | −1.24 | **−1.68** |
| path L | **+1.55** | **+1.68** | −0.12 | −1.87 | −1.63 | +6.58 | −2.30 | **+0.66** |

- CERES is +1.02 W m⁻² on the T42 grid. Path L's yearly N (diagnostics) for years 2–6 is +1.50, +1.44, +1.69, +1.43 and
  +1.72.
- **Path L is the closest of the four, but by compensation.**
  - Against path N, the longwave set lowers clear-sky OLR by 5.2 W m⁻² (clear OLR term +1.40 → +6.58).
  - The aerosol and the drier, clearer state reflect more in clear sky (clear SW +1.73 → −1.87).
  - The SW CRE is weaker (−3.50 → −1.63), and the LW CRE is −2.30.

Path L by band (contributions to the global N − CERES):

| band | clear SW | SW CRE | clear OLR | LW CRE | N − CERES |
|---|---|---|---|---|---|
| 90–65S | +0.46 | +0.44 | +0.01 | −0.13 | +0.77 |
| 65–40S | −0.18 | +1.57 | +0.95 | −0.03 | +2.26 |
| 40–20S | −0.78 | +0.43 | +1.01 | −0.50 | +0.09 |
| 20S–20N | −1.05 | **−5.03** | +3.16 | −1.62 | **−4.59** |
| 20–40N | +0.04 | −0.23 | +0.92 | −0.30 | +0.45 |
| 40–65N | −0.54 | +1.00 | +0.45 | +0.06 | +1.00 |
| 65–90N | +0.19 | +0.19 | +0.08 | +0.22 | +0.69 |
| ocean / land | −0.96 / −0.91 | −2.79 / +1.17 | +5.20 / +1.38 | −1.39 / −0.92 | +0.90 / −0.24 |

The insolation column is −0.05 to +0.04 in each band (−0.12 global). The tropical SW CRE is still
−15.0 W m⁻² as a band mean (question 13). The clear-sky OLR deficit of the set (+3.16 in the
tropics) now offsets it.

**Maps against gate A:**
- PW −1.73 kg m⁻² (path N −2.39); tropical PW 40.98 (path N 39.93, gate A 43.93).
- P +0.01 mm/day.
- Cloud cover −0.014.

**T − ERA5 [K], years 2–6** (`tools/humidity_bias.py --years 2 6 --lon-stride 2`,
`out/q29/cmp/t42/t_era5_strat.md`), at 200 / 150 / 100 / 70 / 50 / 30 / 20 / 10 hPa:

| band | gate A | Q25 T42 record | path N | path L |
|---|---|---|---|---|
| global | −5.2 −7.3 −5.2 −2.7 +1.2 +7.9 +8.8 −2.3 | −5.0 −5.6 −2.3 +1.4 +6.1 +13.2 +14.1 +2.8 | −5.3 −5.8 −2.4 +1.5 +6.1 +13.1 +14.0 +2.7 | −4.2 −4.5 −0.3 +4.7 +8.9 +12.0 +8.8 −4.9 |
| 90–65S | −12.3 −14.8 −8.3 +2.5 +14.3 +28.4 +31.4 +14.9 | −10.2 −10.8 −3.2 +7.5 +18.8 +32.6 +35.4 +18.8 | −10.4 −11.1 −3.7 +7.0 +18.5 +32.4 +35.3 +18.8 | −9.3 −10.6 −3.5 +7.5 +18.2 +27.8 +27.5 +13.0 |
| 65–40S | −11.1 −15.8 −10.1 −2.4 +5.1 +14.9 +16.8 +4.7 | −9.5 −11.7 −5.5 +1.7 +8.9 +18.8 +20.8 +9.0 | −9.7 −11.9 −5.9 +1.3 +8.8 +18.8 +20.8 +9.0 | −8.2 −10.6 −4.4 +3.7 +10.7 +16.4 +14.5 +1.6 |
| 40–20S | −2.8 −4.2 −2.9 −3.4 −2.4 +2.8 +4.1 −4.8 | −2.6 −2.7 −0.9 −0.2 +2.3 +8.6 +9.9 +0.4 | −2.8 −2.8 −1.2 −0.2 +2.3 +8.4 +9.7 +0.3 | −1.5 −1.2 +1.3 +3.5 +5.9 +8.0 +4.7 −7.9 |
| 20S–20N | −0.8 −0.9 −1.4 −2.2 −0.5 +3.8 +3.3 −7.3 | −1.9 −1.1 +0.5 +2.5 +5.2 +9.8 +9.1 −2.0 | −2.4 −1.5 +0.4 +2.8 +5.2 +9.6 +9.0 −2.0 | −1.6 −0.3 **+3.2 +7.0** +9.0 +9.5 +4.5 −10.0 |
| 20–40N | −2.1 −3.9 −3.6 −4.4 −3.2 +2.3 +3.7 −5.7 | −2.4 −2.9 −1.4 −0.7 +2.0 +8.4 +9.7 −0.3 | −2.7 −3.0 −1.6 −0.8 +1.9 +8.3 +9.6 −0.3 | −1.7 −1.4 +1.1 +3.2 +5.7 +8.0 +4.7 −8.5 |
| 40–65N | −9.5 −14.4 −9.9 −3.9 +2.5 +10.6 +12.1 −0.0 | −8.4 −11.1 −6.1 −0.2 +6.5 +15.2 +16.9 +4.9 | −8.5 −11.1 −6.0 −0.0 +6.7 +15.2 +16.7 +4.6 | −7.0 −9.7 −4.5 +2.2 +8.6 +13.5 +11.2 −2.4 |
| 65–90N | −16.5 −20.2 −12.7 −1.7 +9.1 +20.9 +22.3 +7.5 | −14.6 −15.8 −7.4 +3.3 +13.7 +25.3 +26.7 +11.8 | −14.5 −15.6 −7.4 +3.0 +13.4 +25.0 +26.3 +11.2 | −13.5 −15.2 −7.4 +3.7 +13.6 +22.0 +20.7 +6.3 |

- **Tropics (20S–20N), 100 / 70 hPa:** path L +3.2 / +7.0 K; path N +0.4 / +2.8; gate A −1.4 / −2.2.
- **Against path N:** the set lowers 30 / 20 / 10 hPa by 0–5 / 4–8 / 6–8 K, and raises 100–50 hPa by
  2–4 K equatorward of 40° (0–2 K at the poles). That is the pattern of the T21 record of question 28, and it is a recorded limitation
  (ruling 7), not a target.
- **Humidity, global RH / q − 1** at 850 / 700 / 500 / 300 / 200 / 100 hPa:
  - path L: 78 / +17 %, 56 / +13 %, 43 / +14 %, 34 / +3 %, 28 / +1 %, 10 / +12 %;
  - path N: 78 / +15 %, 56 / +10 %, 42 / +7 %, 34 / −6 %, 28 / −10 %, 10 / −16 %;
  - ERA5: 63, 46, 37, 32, 24, 18.
  - The warmer tropopause lets more water through at 100 hPa: q +12 % against −16 %.

**2×CO₂ forcing of the set against RRTMG** (`tools/co2_forcing.py out/q29/t42/path_l --from-day 365.25
--n-snap 24 --lon-stride 8 --procs 4`, 24 snapshots of years 2–6, 24 576 columns; instantaneous
TOA ΔOLR 400 → 800 ppm on the model's own states; `out/q29/t42/path_l/co2_forcing_q29pathl_{oz,nooz}.json`):

| | set | RRTMG | set / RRTMG | 0–30° | 30–60° | 60–90° | ΔLW↓ surface, set / RRTMG |
|---|---|---|---|---|---|---|---|
| with ozone (the set's band; RRTMG with APE ozone by latitude, `--rrtmg-ozone`) | **3.29** | **3.23** | **1.018** | 4.59 / 3.80 | 2.60 / 3.01 | −0.10 / 1.50 | 1.85 / 2.32 |
| without ozone (`--drop-knob lw_ozone_band`; RRTMG without ozone) | 3.47 | 3.47 | 1.001 | 4.79 / 4.04 | 2.78 / 3.27 | 0.01 / 1.66 | 1.90 / 2.36 |

- The global forcing is within 2 % of RRTMG. For comparison, the P3 default longwave on the P4
  T21 snapshots gave 3.77 against 3.45 (+9 %).
- The pattern is wrong by latitude: the set gives 21–19 % too much forcing in the tropics, 14 %
  too little at 30–60°, and none at 60–90°, where RRTMG gives 1.5–1.7 W m⁻². The surface
  ΔLW↓ is 20 % low.
- The check of the tool against the stored P4 values reproduced them exactly
  (`out/q29/co2_forcing_check_p4snap.json`).

### Step 3: cost on an idle machine (`out/q29/cost/`)
- **Procedure:** the P5 one (`out/p5/H/cost/idle_bench.sh`), with gate A at P3 defaults
  (`gate_a_60d.toml`) and path L (`path_l_60d.toml`), pinned binary 1e7e87f.
  - Per case: 3 valid 8-thread tries of 60 days, and 2 valid 1-thread tries of 1 day for the
    profile.
  - Before each try, the script waits for no `godot4` process and a 1-minute load below 1.0 at two
    checks 30 s apart.
  - A try is invalid if any other process takes more than 30 % of a core.
  - Load averages are in `out/q29/cost/idle_bench.log`.
- **Window:** the owner opened it at 20:13 on 2026-12-10.
  - At 21:05 and 21:26 Godot jobs of another session ran, and Firefox briefly. The two path L tries
    they overlapped were discarded (61.59 and 60.80 ms/step), and one more with 2 Firefox samples
    (58.73). Their files are in `out/q29/cost/first_session/`.
  - At the owner's request, the script was stopped at 21:40. The last three tries ran from 00:30
    to 00:40 on 2026-12-11 (`idle_bench_rest.sh`, the same procedure).
  - The 1-minute load at the start of each try was 0.06–0.86.

| case | 8 threads, 60 days [ms/step] | mean | min / model year | 1 thread: physics share × radiation share of physics | radiation share of a step |
|---|---|---|---|---|---|
| gate A (P3 defaults) | 49.096 / 49.441 / 49.480 | 49.34 | **28.8** | 63.0 % × 50.1 / 49.8 % | **31.6 / 31.4 %** |
| path L | 58.955 / 57.871 / 58.461 | 58.43 | **34.2** | 69.3 % × 55.3 / 55.4 % | **38.3 / 38.4 %** |

- **Path L costs 18.4 % more per step than gate A.** It fails the P5 cost row: 34.2 > 30 min/yr.
- **Its radiation share passes P3 criterion 5:** 38.4 % < 40 %.
- The 1-thread step is 230 / 234 ms for gate A and 292 / 280 ms for path L.
- **Against the P5 record:** gate A here is 3.7 % slower than the P5 idle record (47.57 ms/step,
  27.8 min/yr). It still passes the cost row.
- **The radiation share of P3 defaults:** 31.5 % here, against 29.3–29.5 % busy in question 28.
  The procedures differ: here the P5 gate case at T42 for 1 day; there a busy machine.
- **Path N was not measured idle** (not asked). In question 28, on a busy machine, the Q25 record
  ran 8.7 % slower than gate A (53.52 against 49.22 ms/step). Applied to today's gate A, that
  gives about 31.3 min/yr for path N, an estimate, not a measurement.

### Step 4: freeze proposal by the rule
**The rule, checked for path L:**

| condition | path L | result |
|---|---|---|
| loses no P5 row against gate A other than the cost row | 17 / 19, the same rows as gate A (NH snow, cost on the busy run) | met |
| G in its band (≤ 2.0) | 1.49 | met |
| global P ≤ 3.4 | 3.17 | met |
| \|net TOA − CERES\| < path N's 1.68 W m⁻² | 0.66 (maps) | met |
| cost row on the idle machine (≤ 30 min/yr) | 34.2 (gate A 28.8) | **fails** |
| radiation share on the idle machine (< 40 %) | 38.4 % | met |

**Proposal: both paths, with the measured cost; the choice is the owner's.** Path L fails only the
cost row on the idle machine, so the rule names both.

| | path N | path L |
|---|---|---|
| settings | `saturation = "ifs_mixed"`, `snow_on_ice = 0.5`, `[surface.ocean] salinity = 0.98`; P3 default longwave; aerosol off | path N + the question 28 longwave set (form B knobs, `lw_ozone_band`) + the MACv2 aerosol |
| P5 rows (T42) | 17 / 19 | 17 / 19 |
| N − CERES | −1.68 | +0.66 (by compensation: clear OLR +6.58, clear SW −1.87) |
| cost, idle | not measured (about 31.3 min/yr estimated from busy ratios) | 34.2 min/yr; radiation 38.4 % |
| T − ERA5, tropics 100 / 70 hPa | +0.4 / +2.8 K | +3.2 / +7.0 K |
| T − ERA5, global 30 / 20 hPa | +13.1 / +14.0 K | +12.0 / +8.8 K |
| 2×CO₂ forcing / RRTMG | P3 default: +9 % (P4 T21 snapshots) | +1.8 % global; tropics +21 %, 60–90° none |
| P3 offline | accepted (2026-11-23) | passes criteria 1–3 and 5 (question 28 fit) |

**What each kind of freeze requires** (wall times from the runs as recorded; lanes in parallel
within 16 threads):

*As model defaults.* The longwave set, `ifs_mixed`, salinity, `snow_on_ice` and the aerosol would
become the defaults, so every case that does not set them changes. The longwave set and the ozone
band act only under the semi-gray scheme. `snow_on_ice` acts only on prescribed ice.

| item | why | wall time |
|---|---|---|
| P1 rerun: APE Control T42, 1 + 3 years (gray radiation) | `ifs_mixed` and salinity change the moist physics and the ocean evaporation | ~5.5 h (4 threads) |
| P1 SCM tests and the Held–Suarez / TJ16 regression | dry cases unchanged; SCM chain with the new defaults | ~0.5 h |
| P2 reruns: land world T21, 3 years (water and energy closure) | new moist defaults | ~0.6 h (4 threads) |
| P2: test world T42 slab 50 m, equilibrated | rows 5 (G, EF, perennial ice) | ~15 h (4 threads) |
| P2: bistability, T21 aquaplanet slab, warm and cold starts | criterion 6 | ~5 h each, in parallel |
| P3: offline tests 1–7, the calibration report (`docs/radiation/`) and its criteria table with the set's residuals | the set becomes the semi-gray default (path L only) | ~1–2 h (fit tools, RRTMG references exist) |
| P3: SCM RCE and 2×CO₂ (with the ozone band) | criterion 3 (question 28: 289.86 K, +4.41 K) | < 0.5 h |
| P3 criterion 5 | measured here: 38.4 % | done |
| regression references: `scripts/regress` P0 cases (`gray_aquaplanet_t21`, `testworld_t21`, moist HS) re-recorded with `scripts/regress_ref_patches/*.base`; the ratchet (`scripts/regress`) | outputs change on purpose | ~0.5 h |
| P4 / P5 gate cases | gate A's settings change; the T42 record here, or a T21 gate rerun | T42 done (path L); T21 gate ~0.5 h |
| **total** | | **about 1 day of wall time** (the 15 h test world sets it) |

*As Earth-case settings.* The keys go into the Earth cases only (the P5 gate cases and the Earth
slab of P6a). Nothing else changes:
- no P1–P3 rerun, and the regression references stay as they are;
- the P3 calibration report stays at the P3 default for the model, with a section recording the
  Earth longwave set and its P3 table (path L only);
- the T42 record of the chosen path is this run (path L) or `out/q28/t42/path_n`.
- Wall time: **~0 h** of runs, plus about 1 h of documentation.

**Settings of the P6a reruns:**

| rerun | as model defaults | as Earth-case settings |
|---|---|---|
| Codron (2012) aquaplanet, T21, 3 runs × 25 years (gate A physics, semi-gray, slab 50 m + ice; 7.2–12.2 h each in parallel) | the frozen set (all keys) | as now: gate A physics, P3 longwave, no aerosol (an idealized aquaplanet, not an Earth case) |
| test world slab 50 m (`cases/bench/p2_testworld/slab50_cont/`, gray radiation; ~15 h) | `ifs_mixed` and salinity (the longwave set does not act under gray) | as now |
| Earth slab T21 (`cases/bench/p6/earth_slab/`, semi-gray, 6 × 10 years at 2.6–3.1 h) | the frozen set | the frozen set (an Earth case) |

**Rows to re-record with the frozen set (not run):**
- **P4 row 4**, the T21 aquaplanet at 400 and 800 ppm, 45 years each (as `gate_t21_400`; ~21 h in
  parallel on 2 threads each).
  - It changes only if the frozen keys reach the aquaplanet case: under model defaults always,
    under Earth-case settings only if the owner wants it run with them.
  - Path L's set warmed the 10-year aquaplanet by 2.2 K over the control (question 28: 301.7 against
    299.5 K).
- **P2 bistability retest**, T21 aquaplanet slab, warm and cold starts at 1361 W m⁻² (~5 h each in
  parallel). The same condition applies.

Nothing is frozen or changed. No knob was tuned in this round, so `docs/tuning.md` is unchanged.

### Figures (opened)
- `out/q29/cmp/t42/hum_path_l.png`: the annual zonal-mean RH of path L against ERA5, R1 and R2
  (6 panels; not committed, an output figure).
  - Under the mixed rule the model is 20–40 points too humid at 150–300 hPa poleward of 50° and
    at 100–200 hPa over the equator.
  - It is within ±10 points in the subtropical dry zones at 400–600 hPa, and 10–15 points too humid
    at 850 hPa.
  - The model's own rule gives 20–40 points less than the mixed rule at the cold levels (lower-left
    panel). Part of the upper-level excess is the rule, not the water.
  - The pattern is that of path N (question 28).

### Code, cases and tools
- `tools/aqua_vs_record.py` (step 1).
- `tools/co2_forcing.py`: options `--rrtmg-ozone`, `--drop-knob`, `--procs`, `--from-day` and
  `--n-snap`; outputs tagged.
- No model code changed. No case changed. The cost cases are `out/q29/cost/*.toml` (not
  committed).
- Outputs (not committed): `out/q29/aqua/`, `out/q29/t42/path_l`, `out/q29/score/`,
  `out/q29/cmp/t42/`, `out/q29/forcing/`, `out/q29/cost/`.

### Measured numbers (summary)
- **Step 1:** the control is bitwise identical to P4 row 4 over years 0–10 (Δ 0 K); closed as P4 row 4.
- **Step 2, path L T42:**
  - 17 / 19 P5 rows (gate A 17); G 1.49; P 3.17.
  - N +1.55 (diag) / +1.68 (maps) against CERES +1.02: **+0.66**.
  - Split: clear SW −1.87, SW CRE −1.63, clear OLR +6.58, LW CRE −2.30.
  - Tropical T − ERA5 at 100 / 70 hPa +3.2 / +7.0 K.
  - 2×CO₂ forcing 3.29 against RRTMG 3.23 with ozone, 3.47 / 3.47 without.
  - Courant max 0.779.
- **Step 3, idle:**
  - gate A 49.34 ms/step = 28.8 min/yr, radiation 31.5 %;
  - path L 58.43 ms/step = 34.2 min/yr, radiation 38.4 %.
- **Step 4:** both paths proposed. Freeze as model defaults: about 1 day of runs. As Earth-case
  settings: none.

### Not fetched or not read
- Nothing was fetched this round.
- Not run:
  - path N on the idle machine;
  - the P4 row 4 and P2 bistability re-records;
  - `conv_max` (ruling 5).
- Still open from before:
  - Kinne (2019) Sections 9–11 and the appendices, and the PDF;
  - the MACv2 SSA anomaly at 1.78–3.47 µm;
  - the Doppler / Lorentz widths (from memory);
  - the NCEP R1 / R2 RH convention;
  - Mauritsen et al. (2012);
  - methane oxidation.

## 2026-12-11/12 — Owner decision on question 30: freeze of path N, reruns for the new default, P6a reruns (branch `p6a-q30-freeze`)

**Decision** (2026-12-11, follows PR #22), in short:
- Path N is frozen. The longwave stays at the P3 default; the question 28 longwave set, the ozone
  band and the MACv2 aerosol stay in the code, off, as a recorded candidate (path L, T42 record
  `out/q29/t42/path_l`). The energy-balance work ends here.
- `saturation = "ifs_mixed"` becomes the model default. `salinity = 0.98` and `snow_on_ice = 0.5`
  are Earth-case settings.
- The −1.68 W m⁻² against CERES, the tropical SW cloud effect, the stratospheric warm bias and the
  850 hPa humidity excess are recorded limitations. `conv_max` is not run.
- The cost row stays at 30 min/yr. P6a stays open, P6b is not started.
- No physics is Earth-only (ruling 7): the audit is below.

**Result:** no P1–P4 criterion that passed before fails with the new default. The Earth slab now
passes its 284–292 K check. **The Codron heat-transport peak still fails, and by more than before**
(question 31).

### Step 1: cost on the idle machine (`out/q30/cost/`)
- Procedure of question 29, step 3. Window opened by the owner, 10:17–11:28 on 2026-12-11; 1-minute
  load 0.48–0.86 at the start of each valid try. Three gate A tries overlapped by Firefox were
  discarded. An earlier session at load 10 is in `out/q30/cost/first_session/`, also discarded.

| case | 8 threads, 60 days [ms/step] | mean | min / model year | radiation share of a step (1 thread) |
|---|---|---|---|---|
| gate A (before the freeze) | 49.41 / 49.57 / 47.97 | 48.98 | 28.6 | 31.6 / 31.4 % |
| **path N** | 50.35 / 50.41 / 50.42 | 50.40 | **29.5** | 29.8 / 29.9 % |

- **The cost row passes (≤ 30), by 0.5 min/yr.** No optimisation was needed. The path N case also
  writes the moisture-budget diagnostic.

### Step 2: freeze (commit fa6b91a)
- Default changed in `config/blocks.rs`. It applies to water in the world physics. Two exemptions
  keep the liquid curve: the idealized TJ16 bundle (its paper's eq. 1; an explicit `ifs_mixed` is
  refused there) and any case that overrides `latent_heat`, `e0` or `t0`.
- Earth-case keys: `salinity` and `snow_on_ice` in the four P5 gate cases; `salinity` in the Earth
  slab cases. `snow_on_ice` acts only on prescribed ice, so the slab cannot take it.
- `docs/tuning.md`: change-log row of 2026-12-11 and three table rows.
- **Check:** the frozen T42 gate A is bitwise identical to the path N record over 5 days (460 field
  files). The path N record is therefore the record of the frozen gate.
- **P4 criteria from `out/q28/t42/path_n`, years 2–6 (no new run):**

| P4 criterion | Path N | Gate A (P5) | Result |
|---|---|---|---|
| 1 albedo / OLR / net TOA | 0.296 / 240.2 / −0.66 | 0.304 / 232.4 / +4.45 | pass |
| 2 SW / LW CRE | −48.9 / +24.5 | −52.7 / +27.0 | pass |
| 3 cover; shape row | 0.667; every year 1–6 | 0.678; every year | pass |
| 5 energy closure | 0.014 W m⁻² | 0.02 | pass |

### Ruling 7: keys the Earth cases set that the defaults do not
- **Planet properties:** star, orbit, atmosphere composition, `ozone_tau` / `ozone_p`, geography,
  prescribed SST and ice files, `salinity`, `snow_on_ice`, water as condensable and its initial
  state, initial ocean, `mixed_layer_depth` 50 m (default 20), sea ice on.
- **Run control and diagnostics:** `cre_split`, `budget_sigma`, `courant_abort`, `moisture_budget`;
  `bucket_capacity` 150 equals the default.
- **Physics or numerics choices found, reported and not changed:**
  - `[dynamics.sponge]` on (default off);
  - `[diffusion] temperature = "pressure"` (default along σ);
  - `tracer_transport = "semi_lagrangian"` (default spectral);
  - `energy_fixer = true` (default false);
  - Δt 20 min at T21 (default 30);
  - scheme choices that a case has to make: semi-gray radiation, diagnostic clouds, SBM, K-profile;
  - only in the old P2 `earth_amip` cases: `latitude_dependence = true` and `reflectance = 0.23`,
    which are Earth-shaped prescriptions.

### Step 3: every P1–P4 criterion with the new default
Binary of fa6b91a (`out/q30/bin/toyclim_fa6b91a`), outputs `out/q30/runs/`, Courant abort on in
every run; it never fired. "Before" is the last record with the P5 settings unless stated.

| Criterion | Before | New default | Result |
|---|---|---|---|
| P1 1 SCM conservation | 4e-9 W m⁻² | 6.7e-9 W m⁻² (≤ 1e-6), water 1.3e-17 | pass |
| P1 3 diurnal range, dry land / ocean | 8.59 / 0.747 K | 8.59 / 0.751 K | pass |
| P1 5 APE T42: tropical easterlies | −5.27 m/s | −5.36 m/s | pass |
| — peak westerlies N / S | 8.00 / 7.88 m/s | 8.25 / 8.22 m/s | pass |
| — P = E (relative) | 4.6e-6 | 1.9e-5 | pass |
| — energy closure | 0.005 W m⁻² | 0.006 W m⁻² | pass |
| — G | 1.22 | 1.20 | pass |
| — westerlies at 35–60° | −3.17 m/s | −3.05 m/s | **fails as before** (limitation, question 6) |
| P2 2 water budget (≤ 1e-3 mm/day) | 7.3e-7 | 3.1e-6 | pass |
| P2 3 energy closure (≤ 0.5 W m⁻²) | 0.14 | 0.14 | pass |
| P2 5 test world T42: G | 1.44 | 1.43 | pass |
| — EF over ice-free ocean | 0 of 2801 cells | 0 of 2817 | pass |
| — perennial ice, warmest `tos` | 271.368 K | 271.364 K (2647 cells) | pass |
| — equilibrium | no, at year 45 | **yes**, year 65: −0.0097 K/yr, −0.298 W m⁻² | passes by 0.002 W m⁻² |
| P2 6 bistability: warm / cold branch | 299.6 / 209.1 K, hold | 295.6 / 207.7 K, hold | pass |
| P3 3 SCM RCE (283–293 K) | 287.45 K | 284.12 K | pass |
| — 2×CO₂ (1.5–4.5 K) | +4.10 K | +4.42 K | pass, 0.08 K inside the limit |
| P3 5 radiation share (< 40 %) | 31.5 % | 29.9 % | pass |
| P4 4 400 ppm T_s (283–293 K; record only) | 299.63 K | 295.57 K | **outside, as before** |
| — 2×CO₂ warming (1.5–6 K; record only) | +3.65 K | +3.84 K | inside |

- **P4 4:** both runs equilibrated (years 36–45). 800 ppm: 299.41 K (303.28). Warming by band
  4.10 / 3.46 / 3.82 K at 0–30 / 30–50 / 50–90° (3.91 / 3.50 / 3.32).
- **APE humidity fixer** 0.40 % per day (0.37; trigger 1 %).
- **Test world:** continued from year 45 of the old-default run (c3), so the new default acts on
  years 45–65 only. c4 (years 45–55) missed the flux limit, −0.341 W m⁻²; c5 passed.
- **Cold branch:** still cooling at −0.25 K/yr after 12 years, fully ice-covered.

**Judged unaffected, not run as separate cases:**
- P1 2 (stiff land) and P1 4 (neutral C_D): dry tests without a saturation curve; they pass in
  `cargo test`.
- P1 6 (Held–Suarez): dry. The moist TJ16 cases are identical to main without a patch.
- P1 7 (viewer): no viewer code changed.
- P2 1 (snow / sea-ice column conservation): runs in `cargo test` with the new default; passes.
- P2 4 (restart and threads): the restart test passes, and regress is identical at 1 and 4 threads.
- P2 7 (Earth scorecard, a record): superseded by the T42 record of path N.
- P3 1 and 2 (offline tests and calibration): the columns are prescribed, and no radiation code or
  constant changed.
- P3 4 (T21 aquaplanet): closed by ruling on 2026-11-23. The steady 400 ppm run above
  (+0.008 K/yr) is consistent with it.
- P4 1, 2, 3, 5: step 2.

**Regress** (`--against 3cd76d9 --threads "1 4" --jobs 1`): **PASS**. **For the owner's sign-off:**
`scripts/regress_ref_patches/{gray_aquaplanet_t21,testworld_t21,tidally_locked_gray_t21}.sed` add
`saturation = "ifs_mixed"` to the reference copy. With them the outputs are identical.

### Step 4: P6a with the frozen settings

**Earth slab T21** (`cases/bench/p6/earth_slab/`, cold start, 50 m, 400 ppm):

| Segment | Years | T_s, last year | Trend | TOA − residual | Equilibrium |
|---|---|---|---|---|---|
| s1 | 1–10 | 287.45 K | +0.323 K/yr | +1.86 W m⁻² | no |
| s2 | 11–20 | 287.78 K | +0.048 | +0.02 | no |
| s3 | 21–30 | 287.87 K | +0.013 | −0.09 | **yes** |

- **T_s 288.13 K (climatology of s3; before 294.88 K): inside 284–292 K, passes.** The segment table
  uses the once-a-day diagnostics rows, which read 0.25 K lower.
- Sea-ice fraction 0.084 (0.018), same method in both.

**Codron (2012) aquaplanet, T21:**

| Row | Codron Fig. 4 | Before (2026-12-06) | Frozen settings | Result |
|---|---|---|---|---|
| OHT peak N (±30 %) | +3.1 PW | +2.02 (−35 %) | **+1.75 (−44 %)** | **FAIL** |
| OHT peak S (±30 %) | −3.0 PW | −2.01 (−33 %) | **−1.66 (−45 %)** | **FAIL** |
| Peak latitude (±6°) | 18°N / 19°S | ±16.6° | ±16.6° | pass |
| Equatorial SST minimum | present | 2.23 K | 2.20 K | pass |
| Conservation (≤ 1e-3 W m⁻²) | — | 8.4e-15 | 9.6e-15 | pass |

| Run | Equator SST | Global T_s | Ice | Trend | TOA − residual | Equilibrium |
|---|---|---|---|---|---|---|
| inert, years 25–35 | 31.9 °C (35.6) | 296.2 K (300.4) | none | −0.014 K/yr | −0.07 W m⁻² | yes |
| diffusion, years 25–35 | 31.8 °C (35.6) | 297.4 K (301.5) | none | +0.017 | +0.11 | yes |
| Ekman, years 15–25 | 26.6 °C (30.3) | 295.9 K (299.4) | none | +0.012 | +0.11 | yes |

(earlier run in brackets)

- **The runs are now judged at equilibrium.** On 2026-12-06 none of the three was.
- **Diffusion run:** peak +0.78 / −0.77 PW at ±27.7° (before +0.89 / −0.86 at ±33.2°; paper 1.15 PW at
  30°). Diffusion warms the global mean by 1.2 K over the inert run (paper 5–10 K, where it melts ice).
  It was continued once: after 25 years the trend was +0.0216 K/yr, just over the limit.
- **Why the peak is weaker.** The Ekman heat transport at ±16.6° is proportional to
  M (T_s − T₀), with M the Ekman mass transport and T₀ 271.35 K:

| ±16.6° | Ekman part | T_s − T₀ | M (from the other two) |
|---|---|---|---|
| N | 1.87 → 1.56 PW (−17 %) | 34.0 → 30.4 K (−11 %) | −7 % |
| S | 1.87 → 1.47 PW (−21 %) | 34.1 → 30.3 K (−11 %) | −12 % |

- **This speaks against the reason given for option (a) of question 19.** The rerun was to show
  whether a less warm climate restores the peak. The climate moved towards the paper's (inert
  equator 35.6 → 31.9 °C, paper 27 °C), and the peak moved away from it. The cooler ocean carries less
  heat per unit of mass, and the trades did not strengthen. No ice forms; the paper has an ice edge
  near 55°.
- Stop condition of step 4: runs finished, ocean scheme unchanged, options in question 31.

### Courant record

| run | max | steps > 0.8 | steps > 1.0 |
|---|---|---|---|
| ape_control_t42 | 0.648 | 0 | 0 |
| land_world_t21 | 0.334 | 0 | 0 |
| testworld c4 / c5 (T42) | 0.609 / 0.612 | 0 | 0 |
| slab_t21_400 | 0.787 | 0 | 0 |
| **slab_t21_800** | **0.887** | **626** | 0 |
| bistab_cold | 0.724 | 0 | 0 |
| earth_slab s1 / s2 / s3 | 0.474 / 0.465 / 0.480 | 0 | 0 |
| codron inert 0 / 1 | 0.570 / 0.522 | 0 | 0 |
| codron diffusion 0 / 1 | 0.522 / 0.530 | 0 | 0 |
| codron Ekman | 0.546 | 0 | 0 |

### Figure (opened)
- `docs/figures/P6a/codron_oht_sst_q30.png`.
  - Left, zonal-mean SST: inert and diffusion are flat at 32 °C within about 10° of the equator. Ekman
    peaks at 28.9 °C near ±14°, with a dip to 26.6 °C at the equator. Diffusion is the warmest at the
    poles (about 10 °C, against 8 °C for Ekman and 6 °C for inert).
  - Right, northward heat transport: the Ekman total peaks at ±16.6°, below the lower end of both of
    Codron's error bars (about ±2.1 PW). Its Ekman part peaks at ±5.5° and turns against the total
    poleward of about 35°. The diffusive part peaks near ±39° and opposes the Ekman part at ±5.5°. The
    diffusion run stays below 0.8 PW.

### Open for the close of P6a
- The Codron peak row (question 31). Every other P6a row passes.
- The owner's sign-off of the regress references at the freeze commit (the sed patches of step 3
  were replaced by `.base` files on 2026-12-12; entry below).

### Not fetched or not read
- Nothing was fetched this round. Codron (2012) was not reread; its numbers are those transcribed on
  2026-12-06.
- Not run: the P2 Earth scorecard cases and the P3 offline tools (reasons above); `conv_max`.
- The surface wind stress of the Codron runs was not measured directly: `tools/trade_stress.py`
  stops on their output, so M above is inferred.
- Still open from before: the list at the end of the question 29 entry is unchanged.

## 2026-12-12 — Review of PR #23: four fixes (branch `p6a-q30-freeze`)

A code review of PR #23 found four defects. All four are fixed on the branch. No tuning: nothing
in `docs/tuning.md` changes.

1. **`r_vapor` override and the `ifs_mixed` default** (`config/blocks.rs`). The default went to
   `ifs_mixed` unless `latent_heat`, `e0` or `t0` was set. `r_vapor` was missing, although it is
   part of the liquid curve. A case that set only `r_vapor` silently lost its curve. It now keeps
   the liquid curve. Test `saturation_default_is_ifs_mixed_for_water` covers `r_vapor` and `t0`.
   No case in `cases/` overrides the curve, so no run changes.
2. **`dqsat_dt` with `ifs_mixed`** (`physics/condensation.rs`). The slope had three defects:
   - It used ε = 287.04 / R_v instead of the planet's R_d / R_v, which `qsat` uses.
   - It ignored the cap of e_sat at p/2 in `qsat`. It now returns 0 there, where q_sat is flat.
   - The boundary layer passed the salinity-scaled q_sat into the nonlinear factor
     (1 + (1 − ε) q_sat / ε). It now takes the slope of the unscaled q_sat, times the factor.

   The signature is now `dqsat_dt(planet, qs, t, p)`. New checks in `ifs_mixed_saturation`: the
   slope against finite differences for R_d = 188.9 (CO₂) at 260 K / 500 hPa and 300 K / 1000 hPa
   (< 1e-4), and a zero slope at 330 K / 200 hPa (capped).
3. **P9 explorer cases** (`cases/bench/p9/t21_explorer.toml`, `t42_explorer.toml`). These cases
   were missing gate A's `salinity = 0.98` and `snow_on_ice = 0.5`; both now have them. Apart
   from output settings and the Courant abort, they now match gate A key for key. The T42
   explorer now restarts from `out/q28/t42/path_n/restart`: 2191.5 days, 210 384 steps, frozen
   gate A physics. The pre-freeze `out/p5/H/gates/gate_a/restart` is not used. A 1-day T21 run
   parses the case and echoes salinity 0.98 and ice snow 0.5. The explorer runs in `out/p9/` are
   from before the freeze and were not rerun.
4. **Regress references** (`scripts/regress_ref_patches/`). The sed line `saturation =
   "ifs_mixed"` broke `--against` for every ref before 0875f0b (2026-12-08). `[moisture]` rejects
   unknown fields, so the old build refused the patched case. The line is removed from the three
   `.sed` files. `gray_aquaplanet_t21.base` and `tidally_locked_gray_t21.base` (new) and
   `testworld_t21.base` (was f2aab04) name fa6b91a57b42. A ref older than the freeze is compared
   against the freeze build. **For the owner's sign-off**, in place of the three patches.

**Measured:**
- `scripts/check`: OK (fmt, clippy, all tests).
- `scripts/regress --against fa6b91a --threads 1`: **PASS**. All six cases are identical (120,
  309, 309, 329, 348 and 312 files), so fixes 1 and 2 leave them unchanged.
- `scripts/regress --against 441bcdc --threads 1` (P5 merge): **PASS**, six of six identical.
  The three world cases are compared against fa6b91a. Before the fix they ended in "RUN FAILED".
- T21 gate A, 30 days, freeze build vs fixed build: 599 of 599 files identical. Salinity acts
  only on ocean tiles, and their surface temperature is prescribed, so the slope is not used.
- Earth slab `earth_slab50_t21_s1`, 30 days: not bitwise (25 of 54 field files differ).
  - Day 30: max |Δts| 8.9 K (divergence of the weather), global-mean Δts +0.042 K, Δtas +0.034 K.
  - The changed term is (1 − ε) · 0.02 · q_sat / ε ≈ 2·10⁻⁴ relative to the slope.
  - Not rerun: the P6a Earth slab row (288.13 K, step 4 above) was measured with the freeze build.
    The change is expected to sit far inside the 284–292 K window, but that is not measured.
  - The slab tests with Codron-style transport have no salinity and are unaffected.

## 2026-12-12 — Owner decision on question 31, second part: return flow, direct stress, analytic test, P6b criterion 1 (branch `p6a-q31-return-flow`)

**No stop condition was met.** The step 3 pass rule with the paper's stress is withdrawn by the owner as
not testable (the paper does not give its stress). The peak row is unchanged and still failing.

### The four P6a rows

Ekman run continued from year 25 to a new equilibrium (years 35–45, climatology of that segment):

| Row | Codron Fig. 4 | Old return flow ("surface") | **New ("source")** | Result |
|---|---|---|---|---|
| OHT peak N (±30 %) | +3.1 PW | +1.75 (−44 %) | **+1.84 (−41 %)** | **FAIL** |
| OHT peak S (±30 %) | −3.0 PW | −1.66 (−45 %) | **−1.72 (−43 %)** | **FAIL** |
| Peak latitude (±6°) | 18°N / 19°S | ±16.6° | ±16.6° | pass |
| Equatorial SST minimum | present | 2.20 K | 1.71 K | pass |
| Conservation (≤ 1e-3 W m⁻²) | — | 9.6e-15 | 7.7e-15 | pass |

- Equilibrium: years 25–35 fail (+0.034 K/yr); years 35–45 pass (−0.015 K/yr, TOA − residual
  −0.08 W m⁻²). 20 of the 30 years allowed.
- The trend passes by a small margin, and T_s fell from 296.22 to 296.09 K over the segment.
- Figure `docs/figures/P6a/codron_oht_sst_q31.png`:
  - SST: the two runs agree between 10° and 40°; the new one is 0.4 K warmer at the equator and about
    1 K warmer at the poles.
  - Transport: the Ekman part no longer peaks at ±5.5° (1.75 → 1.43 PW) and is weaker poleward of 40°.
    Both totals stay below the ±30 % bars of the paper's peaks.

### Why the peak is low

**The scheme is right.** Analytic test, rule stated before the first run: the code's Ekman and diffusive
transports equal an independent evaluation of the paper's equations within 1e-12 of the maximum at every
latitude. Largest error **7.0e-15** (T21 and T42, both forms, zonal and wavy states).

- Grid error against the continuous equations at the NH Ekman peak (record, no rule): "source" +11.3 %
  at T21, +2.1 % at T42, +1.0 % at T85; "surface" +2.7, +0.5, +0.2 %. The corrected form carries more
  first-order grid diffusion.

**Split of the Ekman shortfall** (new run, at ±16.6°; paper at ±16.9°):

| | N ours / paper | S ours / paper | Share of the shortfall N / S |
|---|---|---|---|
| Ekman heat transport | +1.69 / +2.79 PW (×0.61) | −1.58 / −2.67 (×0.59) | |
| Mass transport [kg m⁻¹ s⁻¹] | 1043 / 1492 (×0.70) | 975 / 1427 (×0.68) | 71 / 72 % |
| Temperature contrast | 10.5 / 12.2 K (×0.86) | 10.6 / 12.2 K (×0.86) | 30 / 28 % |
| Rest (scheme, grid, covariance) | ×1.01 | ×1.00 | −1 / 0 % |
| τ_x at the peak [N m⁻²] | −0.0486 / −0.0667 | −0.0455 / −0.0638 | |
| Trade maximum [N m⁻²] | −0.061 / −0.074 | −0.057 / −0.072 | |

- **The paper's mass transport and stress are inferred** by inverting the scheme on Figs. 3 and 4. They
  are not published and are no independent test.
- Reading errors: 0.005 PW and 0.02 K, negligible. The paper's ρC is not given; if it is 4 % above ours
  (its diffusive transport suggests so), mass transport explains 63–65 % and ρC 8 %.
- Offline through the model's code, total peak N / S in PW (paper +3.11 / −2.97):
  our stress and SST +1.83 / −1.72; our stress, paper SST +2.41 / −2.28 (at ±22.2°); inferred stress,
  our SST +2.43 / −2.32; both from the paper +3.02 / −2.85. Either one alone would bring the peak inside
  ±30 %. These are offline numbers, not model results.
- Figure `docs/figures/P6a/codron_split_q31.png`:
  - Stress: ours is weaker than the inferred one from 5° to 25° and in the westerlies, with the trade
    maximum at 19.4° against 20.6°. The inferred trades exceed those of ERA5 over Earth's ocean.
  - SST: our tropics are 4–6 K colder and our water poleward of 35° is warmer (about 8 K at 60°):
    a much flatter gradient.
  - Transport: the two offline curves lie about halfway between our run and the paper's.

**Ocean zonal stress, measured directly** (`tools/trade_stress.py`: saved stress, or the ocean currents
inverted; annual means, N m⁻²):

| | N mean 5–30° | N peak | S mean | S peak |
|---|---|---|---|---|
| ERA5 (360 hourly samples in 10 years) | −0.041 | −0.0575 ± 0.0008 at 16.8° | −0.050 | −0.0678 ± 0.0011 at −16.5° |
| T21 gate A (saved, before the freeze) | −0.043 | −0.0649 at 19.4° | −0.049 | −0.0622 at −13.8° |
| T42 gate A (saved, before the freeze) | −0.047 | −0.0666 at 18.1° | −0.044 | −0.0609 at −15.3° |
| Codron diffusion run | −0.030 | −0.0467 at 13.8° | −0.031 | −0.0478 at −13.8° |
| Codron Ekman run, old form | −0.042 | −0.0608 at 19.4° | −0.039 | −0.0579 at −19.4° |
| **Codron Ekman run, new form** | −0.042 | −0.0606 at 19.4° | −0.039 | −0.0573 at −19.4° |

- On Earth the model's trade maxima are 13–16 % above ERA5 in the north and 8–10 % below in the south.
- The earlier estimate f·V overstates the northern peaks by 36–43 % (T42 −0.095 against −0.067 saved).
  The statement of 2026-12-07 that the T42 trades are 1.6 times NCEP's came from it and does not hold.
- The inert run saved no stress; only the f·V estimate exists.

**Not established:** why this atmosphere gives a flatter SST gradient and weaker trades than LMDZ. The
paper does not give insolation, CO₂ or albedos, and our aquaplanet has no ice where the paper's has ice
poleward of 65–70°.

### Options for the peak row (owner)

- **(a) Record as not met and close P6a (proposed, standing rule 1).** One diagnostic round is done and the
  cause is measured outside the ocean code. No later milestone builds on the number: the scheme is exact,
  conserving and tested, and P6b tests the transport with Earth's winds.
- (b) Vary the unstated settings (insolation, albedos). About 25 years per run. Choosing the value that
  fits would be tuning on a benchmark.
- (c) Rerun at T42. It removes most of the grid error, which raises the T21 transport, so the peak could
  fall. Cost not measured.

### Step 1: leftovers

- `earth_amip` T21 and T42: salinity 0.98 and snow on ice 0.5; a 1-day run accepts each.
- **T42 gate A, 5 days, merged build against the path N record: bitwise identical** (54 field files,
  6 station files, 3 diagnostics lines; 224 restart and 176 climatology files against the verify run).
- **Codron (2012) reread** (accepted manuscript, all 11 pages):
  - *Agrees with the code:* eqs. 1–6, ε, α, T₀, D, 50 m, no flux at coasts. Eq. 6 prints −DΔT_s; read as
    down-gradient, which Fig. 4 confirms.
  - *Differs or ambiguous:* the return-flow cell (corrected here); ρC not given (about 4.17e6 from Fig. 4
    against our 4.0e6 J m⁻³ K⁻¹); whether the optional variable α was used; whether stress passes
    through ice.
  - *Not stated:* wind stress or surface wind, insolation, CO₂, averaging period, albedos.
  - *Stated:* LMDZ, 48 × 48 points, 19 levels, steady in about 20 years, one-layer sea ice, seasonal cycle.
    §5.2 says its westerlies are too close to the equator and its midlatitude SST gradient too steep.
- `docs/papers/codron2012.md`: three reading errors corrected, with the old values noted. The entry of
  2026-12-06 has a dated note on −0.085 N m⁻² (about −0.067 / −0.064 is right).

### Step 2: Earth slab

Segment s3 (years 20–30) rerun from the same restart with the merged build (boundary-layer slope correction):

| | Freeze build | **Merged build** |
|---|---|---|
| T_s (climatology) | 288.13 K | **287.95 K** (−0.18 K; stop limit 0.3) |
| Sea-ice fraction | 0.084 | 0.087 |
| T_s trend, TOA − residual | +0.013 K/yr, −0.09 W m⁻² | −0.018 K/yr, −0.19 W m⁻² |

Passes 284–292 K and the equilibrium test; the trend is close to its 0.02 limit. The shift is about twice
the year-to-year spread (0.10 K), from one run each, so it is not shown to come from the correction.

### Step 3: return flow

- New key `[surface.ocean] ekman_return`, default "source"; "surface" keeps the earlier form and is bitwise
  the earlier code (5 days from year 25: 16 field, 225 restart, 64 climatology files).
- Column tests, before the 3-D run: heat conserved to rounding in both forms; the two forms differ with the
  expected sign. Pass.
- `codron_ekman_t21.toml` (record of years 0–25) pins "surface"; `_c1` to `_c3` take the default.

### Step 6: P6b criterion 1

`surface/ocean_wind.rs`: linear 1.5-layer model, Arakawa C grid on the Gaussian grid, H 400 m,
g′ 0.03 m s⁻², r for a Stommel layer of 1.5 cells. **Nothing calls it and it has no key.** Tests in
`crates/toyclim-core/tests/ocean_layer.rs`, rules written before the first run:

| Test | Rule | Result |
|---|---|---|
| Stommel gyre, T42, 20–40°N × 60°, default parameters, local error beyond 3 r/β | ≤ 10 % | **6.2 %, pass** |
| Volume under random coasts and stress, 2000 calls | ≤ 1e-13 | **1.5e-16, pass** |
| Flow through closed faces, η on land | exactly 0 | **0, pass** |
| Energy of free flow, 208 days (extra) | within 5 % | +0.002 % |

- Record, no rule: T21 **11.5 %**, T85 5.4 %. The error does not go to zero with resolution, because the
  sphere is compared with a β-plane solution. At T21 the layer would not meet the 10 %.
- T42 ψ maximum 7.97 Sv against 7.80.
- **Differs from SPEC.md §9.4.8:** gravity is forward-backward and the Coriolis term alternates, with sub-steps,
  instead of the semi-implicit step. The wave speed is only 3.5 m s⁻¹. For the owner.
- **Order of work:** Stommel (1948) was read after the tests had passed, not before as the project rule asks. Its
  eqs. (9), (10), (19), (20) equal what the test uses (`docs/papers/stommel1948.md`).

### Numerics choices for the opening of P7 (nothing changed)

Which benchmark and gate case of P1–P6a sets what:

| Cases | Sponge | T diffusion | Tracers | Energy fixer | Δt at T21 |
|---|---|---|---|---|---|
| `codron2012`, `earth_amip`, `humid`, `lwrefit`, `p2_budget` land world, `p2_testworld`, `p5_gate/t21_gate_a` and `t42_gate_a`, `p6/earth_slab`, `p9`, `q26`, `q28/t21_lw_sal_aer`, path L, path N, `worlds/testworld` | on | pressure | semi-Lagrangian | on | 20 min |
| `p5_gate/t42_gate_b` (control) | on | σ | semi-Lagrangian | on | — |
| `frierson2007`, `neale_hoskins2000`, `p2_bistability`, `p3_aquaplanet`, `p4_aquaplanet`, `p4_earth`, `p4_feedback`, `p4_retest`, `p5_gate/t42_gate`, `p5_step6`, `p5_sweep`, `q28/aquaplanet`, `worlds/gray_aquaplanet`, `worlds/tidally_locked_gray` | off | σ | semi-Lagrangian, except `ape_control_t63` (spectral) | on | 20 min, except `f07_none_t21`, `f07_shallower_t21`, `ape_control_t21` (30 min) |
| `cases/core/jw06*`, `cases/idealized/*` (15 cases, no surface) | off | σ | default (spectral) | off | set in each case |
| **Model default** | **off** | **σ** | **spectral** | **off** | **30 min** |

What a change of each default would require:

| New default | Cases that must pin the old value (or be rerun) | Regress cases touched | Other |
|---|---|---|---|
| Sponge on | rows 3 and 4 | all but `testworld_t21` | SPEC.md default |
| T diffusion on pressure surfaces | rows 2, 3 and 4 | all but `testworld_t21` | SPEC.md default |
| Semi-Lagrangian tracers | `ape_control_t63`; row 4 (only those with moisture can change) | the two moist Held–Suarez cases | — |
| Energy fixer on | row 4 | the three Held–Suarez cases | — |
| 20 min at T21 | the three 30-min cases | none | SPEC.md §9.3.2 text (30 min) |

- With the old values pinned, every result stays bitwise and no rerun is needed. To score a case with a new
  default instead, it must be rerun; for row 3 that means P1–P4 evidence.
- Sponge and T diffusion decide the most: all P1–P4 aquaplanet evidence was made without them, and all P5–P6a
  evidence with them. A P7 case written from bare defaults would run with the untested combination "off / σ /
  spectral / no fixer / 30 min".
- Read from the case files, not tested by running.

### Checks

- `scripts/check`: OK. `scripts/regress --against 808f10f --threads 1`: **PASS**, six of six identical.
- Courant abort on in all runs. Maxima in the run-health record: Ekman 0.483 and 0.528, Earth slab 0.480; no step above 0.8.
  The logs print a different, yearly maximum, up to 0.782 (slab); it also stays below 1.0.

### Not fetched, not read, not done

- The journal version of Codron (2012): only the accepted manuscript was read.
- Not checked: the citation "Carver & Merose 2023" for ARCO-ERA5 in `tools/era5_stress.py` is from memory.
- ERA5 stress is a sample of 360 hourly fields, not the full record.
- The saved T21 and T42 stresses come from gate A before the freeze; no new atmosphere run was made, as ruled.
- The diffusion and inert Codron runs were not repeated: the return flow does not act in them.
- P6b beyond criterion 1 was not started.

## 2026-12-12 — Owner decision on question 32, step 0: code review of PR #24 (branch `p6b-q32-review`)

**State found:** PR #24 was already merged (20:41 CET, 9e8b5b1) when the decision arrived, so the
review could not come before the merge. The diff reviewed is the PR's, 808f10f..7a02ae2; the fixes are
on a branch of their own, off main. Nothing on main was rewritten. Steps 1–9 wait for this branch.

**Result:** six findings, all fixed. **No reported P6a number and no test result changes**; nothing was
rerun in 3-D beyond short identity checks, and nothing was tuned. Lines are those of 7a02ae2.

| # | Where | Finding | Fix and test | Results it changes |
|---|---|---|---|---|
| 1 | `surface/ocean_wind.rs:99–110` | `gravity_limit` used the uniform-grid formula, which is no bound on the sphere: at the polar rows it overstates the stable step by 12 % (T21 13 310 s against 11 934, T42 3363 / 3011, T85 845 / 756). The factor 0.5 in `step` hid it, so no run was unstable. | Gershgorin bound from the open faces of the grid (T21 11 923 s). Test `gravity_limit_bounds_the_discrete_waves`: power iteration on the layer, with and without coasts; it fails if the old 12 % is put back. | none (layer uncoupled; steady state does not depend on the step) |
| 2 | `config/blocks.rs:415–419` | The config echo left `ekman_return` out when it was "source". The echoes of the runs of question 30 ("surface") and question 31 ("source") are identical: a saved run does not say which form it used. | With the Ekman transport on, the echo always names the form; without it the echo is unchanged. Test `ekman_return_is_resolved_and_echoed` (the key had no test). | none |
| 3 | `tools/codron_split.py:79` | Follows from 2: the guard against the wrong `--form` could never fire. | Refuses a mismatch; says so when the run does not record its form. Not a test: checked by hand on the saved run. | none: the two splits on record used the right form (old/surface, new/source) |
| 4 | `tests/ocean_layer.rs:196–197` | The mass test took `max(v/a)`, and `f64::max` drops NaN: a layer that blew up would have passed. The first step is 0/0. | Values must be finite, and the largest error above 0. | none (1.5e-16 as before) |
| 5 | `tools/trade_stress.py:99–107` | Source "currents" used `uo`, `vo` as currents, but they are cell means (ocean fraction × current): too weak a stress in cells with some land. | Divided by the ocean fraction. | none: used on aquaplanets only (same to 3e-10 N m⁻²) |
| 6 | `tools/trade_stress.py:168–176` | `V_mean` was written as 0 for a stress that was measured directly. | Written as null. | the `V_mean` entries of `out/q31/stress_*.json`, which are quoted nowhere |

**Tests that were missing, added** (the code passes them unchanged):
- `transport_respects_walls_turning_and_mirror`, both return forms: heat of two basins separated by land
  is conserved in each; turning the planet past the date line turns the heating; mirroring it at the
  equator mirrors it.
- `the_layer_knows_no_first_column_and_no_leak`: the same for the layer, the turn bit for bit.

**Read and found correct:**
- `ocean_transport.rs`: eq. (3) and its signs; both return forms, upstream on either flow direction; mass
  flux at the interface; closed coasts and partial cells; no flux at the poles; periodic rows; heating
  per ocean area.
- `ocean_wind.rs`: face indices at the poles and the date line; masks; energy-neutral Coriolis and
  pressure terms; units; sub-step count; the Stommel test's forcing, solution and rule.
- Config lowering and refusal of unknown values; the four Codron cases; `ekman_analytic.py` (shares no code with the
  model); `era5_stress.py` (sign, mask, sampling), except its citation, which is step 1.

**Not defects, but P6b has to settle them** (step 4):
- `stommel_friction` is 0 without rotation and very small on a synchronous rotator: the layer then has
  almost no friction, and no steady state at Ω = 0.
- The Coriolis order alternates (`Layer::odd`), so this flag has to be in the restart.
- The stress handed to the ocean is the cell mean over land, ice and water; in coastal cells that is not the
  stress on the water. It did not matter on the aquaplanet.
- Nothing checks the Courant number of the Ekman advection.

**Return flow of the saved Ekman runs** (their echo does not say): `out/q30/runs/codron_ekman_0` "surface"
(build fa6b91a, before the key), `out/q31/runs/codron_ekman_c1` and `_c2` "source" (3cc511c).

**Checks:**
- `scripts/check`: OK. `scripts/regress --against 9e8b5b1 --threads "1 4"`: **PASS**, six of six identical at
  1 and 4 threads and between them.
- Codron Ekman case (`codron_ekman_t21.toml`, "surface"), 10 days, merged build against this branch: identical
  (309 files). The "source" form was not run in 3-D again; its transport code is untouched.
- `tools/ekman_analytic.py`: pass; grid errors as recorded ("source" T21 +11.3 %).
- Stommel gyre at default settings: T42 **6.20 %** (rule 10 %), T21 11.54 %, T85 5.37 %, as recorded.
- Trade stress and split of the question 31 Ekman run: the recorded numbers.

**Not read again:** the Codron (2012) and Stommel (1948) papers; the review used the notes in `docs/papers/`.
Nothing was fetched, and no figure was made.


## 2026-12-12 — Owner decision on question 32, steps 1–5: housekeeping, design and code of the coupled ocean (branch `p6b-ocean`)

**Step 1.** Rulings 2, 3, 4 and 9 written down (`docs/owner-rules.md`, `docs/design-decisions.md`, "READ THIS FIRST",
CLAUDE.md). The ARCO-ERA5 citation in `tools/era5_stress.py` was wrong in its details and is corrected against the README of
the data set's repository (Carver and Merose 2023, 22nd Conf. on AI for Env. Science, Amer. Meteor. Soc., 4A.1).

**Step 4, design:** [docs/p6b-coupling.md](p6b-coupling.md), committed before the code (aca5738). Choices that go beyond SPEC.md §9.4.8:
- The layer's transport already contains the Ekman transport. The mixed layer therefore gets (H_s/H) U + (H_d/H) M/ρ and the
  thermocline water the rest; adding Codron's full M would count part of it twice.
- The thermocline box has the moving thickness H_d + η, so heat and volume close exactly while the layer adjusts.
- Coasts come from connected sea areas in the heightmap. Every sea-fraction threshold up to 0.7 left Central America open at T21.
- The stress is that on the water tiles, not the cell mean. Friction has a floor of 1e-6 s⁻¹ (inactive on Earth).
- Diffusivity 3125 m² s⁻¹ in both boxes (Codron's D ∝ 1/depth); vertical diffusivity 1e-5 m² s⁻¹.

**Step 5, code and tests** (577551a): `surface/ocean_heat.rs`, `surface/geography.rs` (`sea_openings`), `surface/ocean_wind.rs`
(partial cells, mean transports, thin-layer limiter), keys of `[surface.ocean] model = "wind_driven"`.

| Test | Rule | Measured |
|---|---|---|
| heat against the surface flux, random coasts and winds | 1e-6 W m⁻² | 1e-12 to 7e-10 |
| same, strong wind with the limiter active (155 cells) | 1e-6 | 3e-11 or less |
| volume | 1e-12 of the layer | ≤ 3e-17 |
| temperatures outside the initial range | 1e-9 K | 0 |
| 4 Ω, 0.1 Ω, −Ω, 0 Ω, half radius (also with 4 Ω), T85, T85 with half radius | the same rules | pass; at most 5 heat and 4 layer sub-steps |
| energy of the free flow with partial cells, 100 days | ±10 % | 0.998–1.002 |
| 3-D, T21 L26, 108 steps, surface heat closure | 1e-3 W m⁻² | 1e-9 |
| restart after an odd number of steps; 1 against 3 threads | bitwise | bitwise |
| all sea; all land | run and close | pass |
| Stommel gyre (criterion 1) after the change | unchanged | T42 6.20 %, T21 11.54 %, T85 5.37 % |

**Review** (own, before the first long run): the diff read line by line; tests for the signs of the Ekman drift, upwelling,
streamfunction and boundary currents, for energy with partial cells and for the water stress were missing and are added. One of
these new tests failed at first: it expected warming where uniform water sinks. The right value is 0, which the code gives; the
expectation was corrected, not the code.

**Suite `earth_coupled`** (`tools/ocean_score.py`): the boxes and rules of P6b criterion 2 are fixed in the file before the
first coupled run.

**Thread rule not kept for a few minutes:** `scripts/regress` (4 jobs, up to 4 threads each) ran beside the step 2 runs, load
about 20 instead of 16.

**Not fetched or not read:** Waterhouse et al. (2014), only the abstract (PDF refused); Zebiak and Cane (1987), McCreary and Yu
(1992) and Ledwell et al. (1993) not read; the GFDL thesis chapter not reachable. The structure of the Zebiak–Cane ocean is taken from
Cane's own book chapter.

## 2026-12-12 — Owner decision on question 32, step 6: one and ten years of Earth with the wind-driven ocean (branch `p6b-ocean`); STOPPED before step 7

**Runs** (T21, build 577551a, cases `cases/bench/p6/earth_wind/`): year 1 (`out/q32/wind/y1`), years 2–11 (`out/q32/wind/s1`, 10 threads, 6.3 min
per model year). Model year 1 and years 2–11:

| | year 1 | years 2–11 |
|---|---|---|
| surface heat against its fluxes, whole run [W m⁻²] (rule 1e-3) | −3.3e-12 | 3.1e-12 |
| largest over one day | 3.5e-9 | 1.4e-8 |
| system energy closure [W m⁻²] | −0.094 | −0.112 |
| largest spectral Courant number; steps above 0.8 | 0.410; 0 | 0.421; 0 |
| sub-steps of heat / layer; cells limited | 1 / 1; 0 | 1 / 1; 0 |
| largest \|η\| [m] | 41.5 | 120 |

**Cost** (30 days, idle machine, twice each): 8 threads 12.6 ms/step slab, 13.0 wind-driven: the ocean takes 0.45 ms, 3.5 %.
1 thread: 64 ms both, the difference (−0.3 %) is below the scatter (3 %).

**Adjustment of T_d.** Uptake of the deep box (global mean) 12.7 W m⁻² in year 1–2, 8.6 in year 10–11: e-folding 22 years
(21.7 from all years, 22.2 from year 4). From this fit, not measured: 0.3 W m⁻² after about **84 years**, 0.9 at year 60. T_d at 30°N
rose from 280.9 to 286.2 K. T_s 284.0 → 282.2 (year 4) → 283.8 K. The layer has its own slow adjustment (below).

**Scorecard, a record of a run far from equilibrium** (`docs/scorecards/P6b_earth_coupled_q32_t21_y2_11_2026-12-12.json`): passes: subtropical
sense, western boundary currents, Drake eastward (3.3 Sv), sea ice, G, both closures. Fails: subpolar sense, size of the northern
gyres (4.8 and 7.3 Sv against 15–70), east–west contrast (2 of 5 basins at −2 K or colder in the east, 4 needed), cold tongue (+0.3 K, observed −4.2), tos RMSE
(4.25 K, bias −3.6), Köppen (47.7 %), T_s (283.2 K), equilibrium (net TOA +10.6 W m⁻²).

**Stop condition "gyre of the wrong sense": the North Pacific subpolar gyre.** North of 48°N the ten-year mean flows clockwise, 1.45 Sv;
anticlockwise 0.00. The scorecard first passed this: my rule asked only for more than 0 Sv. It now asks that the right sense exceeds
the other, as for the subtropical gyres (stricter). Diagnosis with the model's layer alone, same coasts, this run's mean cell stress, constant
(`crates/toyclim-core/examples/ocean_steady.rs`), right / wrong sense [Sv]:

| basin | run, years 2–11 | layer, year 10 | layer, steady (150 yr) | steady, half friction | quarter |
|---|---|---|---|---|---|
| North Atlantic | 4.8 / 0.5 | 5.4 / 0.8 | 5.8 / 0.0 | 9.6 / 0.2 | 14.4 / 1.2 |
| North Pacific | 7.3 / 0.8 | 7.7 / 0.9 | 8.0 / 1.0 | 13.4 / 1.5 | 19.3 / 2.4 |
| South Atlantic | 4.7 / 0.2 | 4.5 / 1.2 | 3.5 / 1.4 | 6.3 / 3.7 | 11.7 / 7.9 |
| South Pacific | 9.6 / 0.1 | 9.6 / 0.1 | 7.2 / 0.0 | 11.0 / 0.2 | 15.9 / 0.9 |
| South Indian | 2.9 / 0.6 | 2.5 / 2.3 | **1.4 / 5.0** | 3.2 / 7.5 | 7.3 / 9.4 |
| North Atlantic subpolar | 0.4 / 0.3 | 0.6 / 0.2 | 0.4 / 1.2 | 1.1 / 2.0 | 2.6 / 3.1 |
| North Pacific subpolar | **0.0 / 1.45** | 0.1 / 1.5 | 1.15 / 1.4 | 1.8 / 1.6 | 3.0 / 1.0 |

- **North Pacific: mostly spin-up.** The wind is right (stress curl +0.4 to +0.5e-7 N m⁻³ at 52–64°N). The layer alone gives the same wrong flow
  after 10 years and an anticlockwise 1.15 Sv at 58°N when steady. What stays "wrong" is the edge of the subtropical gyre at 52.6°N.
- **South Indian: a limit of my scoring rule.** In the steady layer the interior flows north, the right way (1.4 Sv); the 5.0 Sv southward are the
  western boundary current, which also carries 5.0 Sv that entered the basin elsewhere (net flow of the row). The rule, made for closed
  basins, would fail this row at equilibrium. Not changed: that would loosen a rule after seeing a result.
- The friction columns are a diagnosis. No knob was changed. They agree with the estimate that 15 Sv is out of reach at T21.
- Limits: the cells' mean stress in place of the stress on the water; no seasons; no heat.

**Second stop condition, expected:** no equilibrium in 60 years. Both are question 33.

Not done: step 7, the T42 plan (its length depends on question 33), step 8 (waits for PR #26). No paper was needed or fetched in this step.

## 2026-12-12 — Owner decision on question 32, steps 2–3: numerics defaults (branch `numerics-defaults`)

**Step 2, record runs** (build c1f942e, T21, 3 threads each; cases `cases/bench/q32/*_set.toml`; the old set was rerun beside the new):

| | APE control old | new | gray aquaplanet old | new | tidally locked gray old | new |
|---|---|---|---|---|---|---|
| P1 rows passed | 5 of 6 | 5 of 6 | – | – | – | – |
| T_s [K] | 286.30 (prescribed) | 286.30 | 283.87 | 284.08 | 271.77 | 271.56 |
| jet [m/s] | 39.7 | 39.4 | 40.3 (top level) | 27.4 | 63.5 | 62.9 |
| largest zonal-mean wind on the top level [m/s] | 24.2 | 0.2 | 40.3 | 0.6 | 37.7 | 0.2 |
| energy closure [W m⁻²] | 0.100 (atm.) | 0.108 (atm.) | −0.116 | −0.130 | +0.043 | +0.037 |
| largest Courant number | 0.559 | 0.375 | 0.374 | 0.322 | 0.530 | 0.545 |

- The failing P1 row is the westerlies at 35–60° (question 6), as before. No step above 0.8 in any run. Precipitation of the APE run
  4.66 → 4.71 mm/day, G 1.30 → 1.33. Scorecards: `docs/scorecards/P1_aquaplanet_q32_t21_{old,set}_2026-12-12.json`.
- The time step changed only in the APE run (30 → 20 min). The gray world's fastest wind was a polar jet on the top level;
  without it the jet is the tropospheric one at 36°.
- The two gray worlds ran 455 and 365 days, means from day 90. The tidally locked world is far from equilibrium in both runs
  (net TOA −37 W m⁻²): a comparison of equal runs, not of climates.

**Step 3, defaults:** table in docs/design-decisions.md. 232 case files pin the earlier values
(`tools/archive/pin_numerics_2026-12-12.py`), archived cases included.
- The five settings in force, read from all 287 3-D case files before and after: 0 differ.
- 5 days, old build and old file against new build and pinned file, bitwise identical: `t42_gate_b`, `f07_none_t21`,
  `ape_control_t63`, `earth_amip_t21` (p4_earth), `ape_control_t21`, `jw06_t42`, `moist_held_suarez_t21`, `tidally_locked_t21`.
- `scripts/regress --against c1f942e --threads 1`: PASS, six of six identical. `scripts/check`: OK.
- First attempt: the 20 min also reached the single-column cases; the checks caught it, and they keep 30 min.
- Two tests that stated the old defaults state the new ones; the older 3-D test fixtures pin the old values.
- **For the owner:** the new defaults also hold for new dry 3-D cases; ruling 6 speaks of moist physics.
- Not run: the pinned cases other than those named; they rest on the comparison of settings.

## 2026-12-13 — Owner decision on question 33: T21 to equilibrium, the layer alone, T42 plan, scouting (branch `p6b-q33`); STOPPED at step 2

**Ruling 1:** PR #26 and PR #27 were both merged when the decision arrived (main 4e15024); nothing to resolve. Work is on `p6b-q33`.

**Stop condition met (step 2): the layer misses the Sverdrup transport of its own stress, at T21 and at T42, with the model's stress
and with ERA5's, by 37–92 % in every box above 2 Sv** (rule 20 %). As ruled, nothing is concluded from the T21 run; it continues as a
record (step 1, below). Diagnosis and split below; question 34.

### Step 1: the T21 run (equilibrated at year 100)

- Segments 2–10 (`cases/bench/p6/earth_wind/earth_wind_t21_s2.toml` … `_s10`, years 11–20, then 10 years each to year 100), chained
  by `out/q33/wind/chain.sh` from the year-11 restart of `out/q32/wind/s1`; build 4e15024 (copied binary), 8 threads. The chain
  stops at the first segment that passes `tools/equilibrium.py`, on an ocean heat residual above 1e-3 W m⁻², or on a non-zero exit.
- **Segment 2 (years 11–20), measured:** ocean heat against its fluxes −2.2e-12 W m⁻² (largest over a day 4.2e-9); system closure
  −0.094 W m⁻²; net TOA +7.8 W m⁻², deep-box uptake 7.1 W m⁻²; Courant max 0.415, no step above 0.8; T_s 281.7 → 284.4 K over the
  segment; max |η| 147 m; one heat and one layer sub-step; no limited cell. Speed about 11 min per model year (machine shared), so
  year 100 is about 16 h after the start (23:00 UTC on 2026-12-12) if the run does not equilibrate first.
- **Gyre rule of ruling 4, written before scoring** (1f0fad2, `tools/ocean_score.py`): in a row, the interior is every sea cell of
  the basin run east of its western quarter (relative position k/(n−1) > 0.25, the quarter of the boundary-current row); the
  interior transport is the layer's northward transport summed over it, reversed (clockwise positive); over the rows of the
  unchanged box, the largest of the right sense must exceed the largest of the other. The two sense rows use it; the earlier
  rule's verdicts are kept in the scorecard as `gyre_sense_earlier_rule`. The size row is measured as before.
  - On the years 2–11 run (spin-up, not scored) both rules agree except the North Atlantic subpolar box: the earlier rule passes
    it, the interior rule fails it (0.12 Sv clockwise, 0 anticlockwise).
- **Equilibrium reached in segment 10 (years 90–100), measured.** Annual-mean T_s 291.33–291.48 K (`tools/equilibrium.py`), trend
  −0.004 K/yr; net TOA +0.130, closure −0.071, TOA − residual +0.200 W m⁻² (≤ 0.3). Years 81–90 had passed the trend (−0.001 K/yr)
  but not TOA − residual (+0.447). Ocean heat against its fluxes 2.3e-10 W m⁻² (largest over a row interval 5.7e-9); deep uptake
  0.27 W m⁻²; Courant max 0.475, no step above 0.8 in 262 980; max |η| 139 m; one heat and one layer sub-step; no limited cell.
  None of the decision's stop conditions on the run was reached.
- **Scorecard at equilibrium** (`docs/scorecards/P6b_earth_coupled_q33_t21_y90_100_2026-12-13.json`, record only, window years
  90–100): 8 of 15 rows would pass. T_s 291.0 K (scorecard, climatology window; passes 284–292), OLR 237.6, albedo 0.301, energy
  closure 0.071 W m⁻², water closure 1.5e-6 mm/day, G and Köppen main group (66 %) pass, equilibrated.

  | Box | Earlier rule: right / other, Sv | Interior rule: right / other, Sv | Sense, earlier / interior |
  |---|---|---|---|
  | North Atlantic | 6.42 / 0.13 | 6.31 / 0.00 | pass / pass |
  | North Pacific | 8.56 / 0.88 | 8.50 / 0.00 | pass / pass |
  | South Atlantic | 3.08 / 0.93 | 2.86 / 0.26 | pass / pass |
  | South Pacific | 6.36 / 0.07 | 6.29 / 0.00 | pass / pass |
  | South Indian | 1.31 / 4.37 | 0.62 / 0.86 | **fail / fail** |
  | North Atlantic subpolar | 0.47 / 0.79 | 0.34 / 0.40 | **fail / fail** |
  | North Pacific subpolar | 1.47 / 0.42 | 1.12 / 0.00 | pass / pass |

  Both rules give the same verdicts at equilibrium: the subtropical-sense row and the subpolar-sense row would fail (South Indian;
  North Atlantic subpolar). The other rows that would fail: gyre size 15–70 Sv (NA 6.4, NP 8.6), east–west contrast at 20–30°
  (NA −3.7 K, others −1.3…+0.1, observed −2.3…−5.4), equatorial Pacific east − west +0.8 K (observed −4.2), tos RMSE 4.0 K (bias
  +2.3 K), sea-ice extent (NH 9.3 against 13.4 Mkm², SH 0.66 against 17.0). Boundary currents on the western sides and the Drake
  Passage flow (9.4 Sv) would pass. Under the step-2 stop nothing is concluded from these numbers; the size row and both sense
  failures are where the step-2 steady layer at T21 already put them (friction-limited interior; South Indian and NA subpolar wrong
  with the T21 model stress).
- **Segments 3–5 (years 21–50), measured:** not in equilibrium; annual-mean T_s 286.3 → 287.7, 287.9 → 289.0, 289.0 → 290.1 K;
  10-year trend +0.162, +0.120, +0.106 K/yr; at year 50 net TOA +2.47 W m⁻², closure −0.075, TOA − residual +2.54 W m⁻². Segment 6
  started 04:27 UTC. (A projection made at year 50, that T_s would pass 292 K and not equilibrate by year 100, was wrong: the
  warming slowed; years 51–80 trends +0.075, +0.051, +0.018 K/yr, T_s 290.6, 291.0, 291.2 K at years 60, 70, 80.)

### Step 2: why the gyres are weak (the layer alone)

**Rule, stated before the first steady run** (committed in `tools/sverdrup.py`, 4ac1fc2): Sverdrup transport V = curl τ / (ρβ)
(ρ = 1000 kg m⁻³, the layer's constant), integrated from the eastern coast of the basin run to 3 r/β from the western coast
(where criterion 1 was scored; west of it the boundary layer's own transport, 5 % at that point, is not Sverdrup flow),
computed independently of the model's code; the layer's interior transport over the same cells. Per box (the boxes of
`ocean_score.py`), the row of largest |Sverdrup|; where that is ≥ 2 Sv the layer passes if |layer − Sverdrup| ≤ 20 % of
|Sverdrup|. 20 % = the grid error of criterion 1 (T21 11.5 %, T42 6.2 %) + the 5 % residual + partial coastal cells.

**Stresses** (annual means, stress on the water):
- model T21: a 1-year continuation (years 11–12) from the year-11 restart of the coupled run, case `cases/bench/q33/stress_t21_y12.toml`;
- model T42: one year (6–7) of path N (the gate A settings since the freeze) from its year-6 restart, `cases/bench/q33/stress_t42_y7.toml`,
  4 threads, Courant max 0.781, no step above 0.8;
- the model's stress on the water is now an output by name (`tauu_sea`, `tauv_sea`: the exchange slots the ocean already takes; not in the
  default output, so cases that write every field are unchanged; test in `tests/ocean_coupled.rs`). The year-12 run with the new build
  is **identical** to the chain's year 12 with the old build: 366 daily diagnostics rows, byte for byte;
- ERA5: `tools/era5_stress_map.py`, the same 360 hourly fields as `tools/era5_stress.py` (both components, 10 annual means), averaged over
  the ocean pixels of each model cell. Its ocean zonal means equal the earlier samples to 2e-8 N m⁻².

**Steady layers** (`examples/ocean_steady.rs`, same code as the coupled run, default friction, from rest; T21 200 years, T42 300 years;
largest change of η over the last 20 / 30 years 4e-8 m; wall 11.5 and 63 min, one thread each). Interior transport to 3 r/β [Sv],
clockwise positive (`out/q33/steady/*.json`):

| box | T21 model: Sverdrup / layer | T21 ERA5 | T42 model | T42 ERA5 |
|---|---|---|---|---|
| North Atlantic | 14.1 / 5.4 (−62 %) | 16.3 / 6.6 (−60 %) | 34.5 / 11.0 (−68 %) | 23.3 / 9.2 (−61 %) |
| North Pacific | 28.4 / 6.0 (−79 %) | 37.8 / 5.7 (−85 %) | 52.5 / 10.6 (−80 %) | 43.1 / 8.0 (−82 %) |
| South Atlantic | −16.7 / −1.9 (−89 %) | −24.3 / −2.3 (−91 %) | −35.8 / −4.4 (−88 %) | −29.9 / −5.0 (−83 %) |
| South Pacific | −28.8 / −6.7 (−77 %) | −29.8 / −6.9 (−77 %) | −44.0 / −9.2 (−79 %) | −36.7 / −11.6 (−68 %) |
| South Indian | −13.8 / +0.4 (−103 %) | −39.4 / −4.2 (−89 %) | −54.9 / −4.7 (−91 %) | −52.5 / −5.7 (−89 %) |
| North Atlantic subpolar | 0.5 / −0.1 (< 2 Sv) | 0.6 / −0.5 (< 2 Sv) | −28.6 / −5.8 (−80 %) | −16.5 / −7.5 (−54 %) |
| North Pacific subpolar | 2.6 / 1.6 (−37 %) | −22.5 / −0.3 (−99 %) | −32.6 / −2.8 (−91 %) | −38.1 / −3.2 (−92 %) |

(T21 integrates over fewer cells, because 3 r/β is wider there.) **Observed:** RAPID 26.5° N, April 2004 – November 2024, Florida Straits
31.7 ± 2.2 Sv, upper mid-ocean −17.9 ± 2.8 Sv (rapid.ac.uk/data/integrated-transports, release v2024-2; a project page, no journal
citation read). Kuroshio, Agulhas, East Australian Current and subpolar transports: not fetched (pages refused, below).

**Is the tool right?** Two checks:
- Synthetic T21 rectangle (criterion 1's basin and stress) against the closed-form Sverdrup integral: middle row 0.826 of the exact value,
  which is the centred difference of that sine over one row (sin x / x = 0.827); the two edge rows, one-sided, +61 and +71 %. That
  basin has 3 rows and a half sine across them, far sharper than Earth's winds; for a 30° gyre the centred error is about −6 %.
  The selected Earth rows (30.5° N etc.) have sea on both sides in most columns.
- The layer's own limit: in the q32 friction runs (T21, cell stress of years 2–11) layer / Sverdrup rises with falling friction:
  North Atlantic 0.35 / 0.52 / 0.70, North Pacific 0.23 / 0.44 / 0.64, South Pacific 0.27 / 0.37 / 0.50 at r, r/2, r/4, heading for
  about 1 as r → 0. So the Sverdrup numbers are what the layer itself approaches; the tool is not the cause.

**Diagnosis: the default friction makes the interior friction-limited, at T21 and at T42.** In the analytic Stommel solution that
criterion 1 is scored against, the interior equals Sverdrup only within 1/a = βb²/(π²r) of the eastern coast (b the meridional size of
the gyre) and saturates at τ₀ b/(ρ r π) farther west. With r set to a Stommel width of 1.5 cells, r/β is 780 km at T21 and 400 km at
T42, while a Sverdrup interior across a 6000 km basin needs r/β ≪ b²/(π²L) ≈ 150 km (b 3000 km). Estimates, not measurements:
saturation about 6 Sv at T21 and 12 Sv at T42 for τ₀ 0.1 N m⁻²; the steady layers give 5.4 and 11.0 Sv in the North Atlantic. In
criterion 1's own basin at T21 the Stommel solution saturates at 1.8 Sv against a Sverdrup value of 28–51 Sv: criterion 1 tested the
code against Stommel, which it matches; it did not test that the interior is Sverdrup. **The layer code is not shown to be wrong;
its friction is too strong for a Sverdrup interior.** No knob was changed (ruling 5).

**Split of the gyre shortfall** (North Atlantic, T21, model stress; the scorecard's 15 Sv as the target):
- **Winds:** the model's own Sverdrup transport is 14.1 Sv at T21 against 16.3 for ERA5 (−14 %); North Pacific −25 %, South Indian −65 %, and
  the North Pacific subpolar curl has the **wrong sign** at T21 (+2.6 against −22.5 Sv). At T42 the model's curl is **stronger** than ERA5's in every
  box but the North Pacific subpolar one (North Atlantic +48 %, North Pacific +22 %, subpolar North Atlantic +74 %). Winds are a T21 problem, not
  a T42 one.
- **Resolution and friction:** layer / Sverdrup 0.1–0.45 at both resolutions; halving r (T21 → T42) doubles the layer transport (North Atlantic
  5.4 → 11.0, North Pacific 6.0 → 10.6 Sv), as the saturation estimate says. This is the dominant term.
- **Layer (code):** matches the analytic Stommel solution (criterion 1); no defect found.

**Scorecard measures on the steady layers** (`out/q33/steady_rows.py`; a guide to what to expect, not a run with heat or seasons):
- T42 model stress: all 5 subtropical and both subpolar gyres of the right sense under both rules; size North Atlantic 13.1, North Pacific 19.4 Sv.
- T21 model stress: South Indian and North Atlantic subpolar wrong under both rules; North Pacific subpolar right only under the interior rule.
- T42 ERA5 stress: all right; size 11.0 / 13.8 Sv.

Figure `docs/figures/P6b/q33_layer_sverdrup.png`: left, per box, the layer's interior transport (dark) is 10–45 % of the Sverdrup
transport of the same stress (light) at both resolutions and with both stresses, the T42 bars about twice the T21 ones, with the RAPID
Florida Straits value (31.7 Sv) marked for the North Atlantic; right, in the q32 friction runs the T21 ratio rises from 0.02–0.35 at the
default friction to 0.22–0.70 at a quarter of it, never into the ±20 % band.

### Step 3: plan for T42 (not run; any run above 24 h waits for the owner)

- Cost: gate A on the idle machine 28.8 min per model year (question 30), the ocean +3.5 % (question 32): **about 30 min per year at
  8 threads**, about 40 when the machine is shared.
- Adjustment times: T_d e-folding 22 years at T21 (question 32), equilibrium (0.3 W m⁻²) from that fit near 84 years; **the layer alone
  takes 100–150 years from rest at T42** (η changes 2.4 m in years 60–90, 0.19 m in years 90–120; T21: 60–100 years).
- (A) **From rest:** about 90–100 years, **45–50 h** at 8 threads (owner). The layer's own spin-up runs inside the T_d adjustment.
- (B) **From the T21 equilibrium ocean plus the steady T42 layer:** T_s and T_d regridded from the T21 run at equilibrium, η, u, v from the
  steady layer under the T42 model stress (computed here in 1 h on one thread), atmosphere from the path N T42 restart. Needs a new,
  reviewed initialisation key (read the ocean state from files; no default changed) with its tests. Expected re-adjustment 20–40 years
  (stronger gyres and winds than T21), **10–20 h**. Depends on the T21 run reaching equilibrium.
- **Expected rows (from step 2, an expectation only):** subpolar sense passes at T42 (both rules, both stresses); gyre size **fails**:
  North Atlantic about 11–13 Sv against 15, North Pacific about 14–19 Sv. The row would pass only with a weaker friction, which ruling 5
  leaves until after the first full scorecard.

### Steps 4 and 5

- **Step 4 (P7 scouting), done:** record, not acceptance; P7 not opened, nothing fixed, tuned or scored. Report
  [`docs/scouting/p7_scouting_2026-12-13.md`](scouting/p7_scouting_2026-12-13.md), cases in `cases/bench/{merlis_schneider2010,thai,
  kaspi_showman2015,linsenmeier2015,haqq_misra2018,yang2013}/`, paper notes in `docs/papers/`. T21 L26, merged defaults, 4 threads.

  | Item | Run | Length | Courant max / >0.8 | Closure W m⁻² | Ours | Paper |
  |---|---|---|---|---|---|---|
  | 1 | ms10_fast | 1460 d | 0.499 / 0 | +0.033 | T_s 263.6 K; night min **224.1**; u_eq +41 m/s | night ≥ ~240 K |
  | 1 | ms10_slow | 1095 d | 0.366 / 0 | +0.011 | 263.2 K; night min 246.0 | ≥ ~240 K |
  | 3 | THAI hab1 | 2196 d, still cooling | 0.661 / 0 | +0.032 | 249.8 K; albedo **0.198**; cloud effect **−2.3** | 231.6–245.6; 0.22–0.28; −16.8…−38.0 |
  | 3 | THAI ben1 | 1098 d | 0.490 / 0 | +0.048 | **228.2 K**; OLR 168.6; albedo 0.253 | 213–220; 160–164; 0.27–0.30 |
  | 2 | ks15_rot1 | 730 d | 0.346 / 0 | +0.177 | 296.4 K; eq−pole **60.5** K | ~40 K (fig.) |
  | 2 | ks15_rot8th | 730 d | 0.407 / 0 | +0.031 | 294.3 K; eq−pole 39.6 K | ~29 K (fig.) |
  | 9 | ks15_p03/p1/p3_iso | 730 d | 0.53 / 0.31 / 0.23, 0 | +0.16…+0.28 | eq−pole 62.4 / 59.8 / 59.1 K | ~46 / 42 / 37.5 (fig.) |
  | 9 | ks15_p03, p3 (jw06 start) | 730 d | 0.38 / 0 | +0.232 | identical: ran at 1 bar | invalid |
  | 7 | lin15_o90 | **aborted** day 1582 (q > 0.1) | **0.840 / 248** | +0.035 | poles 306/323 K at equinox | poles ~317 |
  | 4 | hm18_3000k | **aborted** day 304 (q > 0.1) | 0.531 / 0 | +0.008 | 296.6 K rising; albedo **0.084** | temperate |
  | 6 | yang13_s1600 | **aborted** day 263 (q > 0.1) | 0.218 / 0 | +0.031 | 295.9 K rising; albedo **0.16** | albedo 0.53; 246 K |

  Ranked list (the agent's; explanations marked as hypotheses are not separated):
  1. The `jw06` start ignores `[atmosphere] surface_pressure` (sets 10⁵ Pa, no warning): every non-1-bar case with that start ran at
     1 bar. Recorded, not fixed (two case files carry a NOTE; `_iso` reruns used).
  2. Three temperate cases (Yang 2013, HM18 3000 K, Linsenmeier 90°) leave the dilute envelope (q > 0.1 abort, warmest point
     329–330 K); items 4, 6, 7 cannot finish.
  3. Courant margin: 0.840 with 248 steps > 0.8 in Linsenmeier 90°.
  4. Spin-up: slabs and night-side ice reaching the 50 m cap do not equilibrate within the run lengths.
  5–10. Missing for the cases: non-blackbody stellar spectra; a fixed ice-albedo key; composition-dependent near-IR absorption;
     idealised gray forcings (P2 insolation, M&S `tau_q`, fixed roughness); an all-land preset; a dynamic ocean (Ferreira 2014).
  11. Red-star planets absorb too much (diagnostic cloud optics, semigray near-IR): Hab1 cloud SW −10 against −22…−48 W m⁻²;
     HM18/Yang albedo far too low (hypothesis: this drives problem 2). The most consequential bias found.
  12–15. Ben1 8 K warm; KS15 equator−pole 10–22 K too large (trends with rotation and pressure of the paper's sign); M&S fast
     night side 224 K; Linsenmeier polar summers too hot.

  Not run: Shields 2013, Boutle 2017, Bolmont 2016 (fetched, not read). Not fetched/read: Noda 2017 (HTML only), Ferreira 2014
  (wrong arXiv id), Komacek & Abbot 2019. No figures, no scorecards. Deviations: Hab1 on a 1 m slab (as the UM run), Yang star mass
  from Kepler's law; two 5-s load checks on 2 threads beside a 4-thread run.
- **Step 5 (PV column tests):** not started.

### Checks

- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`: OK. `tests/ocean_coupled.rs::surface_heat_closes_and_water_moves`
  (with the new field check): pass. `scripts/check`: OK (it ran with its default thread count beside the runs, so the 16-thread
  limit was exceeded for a few minutes). `scripts/regress --against 4e15024 --threads 1`: **PASS**, six of six identical.
- Threads: chain 8 + side runs 4 + 4 (later steady layers 1 + 1) + scouting 4; the load briefly reached 19 while the scouting agent compiled.

### Not fetched, not read, not done

- Imawaki et al. (2001, Kuroshio), Beal et al. (2015, Agulhas), McCarthy et al. (2015, RAPID), the NOAA AOML Florida Current page: refused
  (HTTP 403 / 404). Sloyan et al. (2016, East Australian Current): no verified address. Frajka-Williams et al. (2019) read, gives only
  the total overturning. The RAPID values come from the project's data page, without a journal citation.
- No paper on the Stommel friction-limited interior was fetched; the saturation statement follows from the analytic solution in
  `tests/ocean_layer.rs` (Stommel 1948, notes in `docs/papers/stommel1948.md`).
- Not done: the T42 run (owner), step 5 (PV column tests; held back while the
  step-2 stop is open).

## 2026-12-13 — Owner decision on question 34: review, width scan, heat transport, ocean start from files, jw06 (branch `p6b-q33`); STOPPED before step 5

**Stopped before step 5 (the T42 run), on the first stop condition.** The review of step 4 found that
`examples/ocean_steady.rs` (the layer alone) ran without the coupled model's thin-layer bound (η ≥ H_s − H_d = −300 m;
it used η_min = −∞). Rerun with the bound, the q33 T42 steady layer (model stress) changes by at most 0.05 Sv in every
box, but one value reported in the q33 table crosses a rounding step: South Atlantic, T42 model stress, layer −4.35 →
**−4.30 Sv** (reported −4.4, error −88 % either way). No verdict changes. The T21 layer is byte for byte identical (its
η never reaches the bound). Taken literally the condition is met, so the T42 run was not started; question 35.

### Step 0: review of `p6b-q33` against main (code review, high)

Two findings, both in `tools/sverdrup.py`, both fixed (272464a); neither changes a reported number or verdict:
1. A box without a usable row counted as a pass. Now "NOT EVALUATED", and the layer is not called right. No q33 box was
   without a row.
2. The row of largest |Sverdrup| could favour rows next to land (one-sided differences). Measured on the four q33 steady
   layers: the one-sided cells are 0–3 per selected row; replaced by the centred value of their sea neighbours, every box of
   at least 2 Sv moves by at most 1.4 %, except the T21 model North Pacific subpolar row, 2.61 → 2.73 Sv (−37 → −40 %). The
   tool now prints the one-sided cells and their share.
Not yet pushed at the time of this entry; pushed with the pull request below.

### Step 1: the analytic test of the Sverdrup interior (rule 4 of `tests/ocean_layer.rs`, stated before the run)

Basin 20°–40° N, 67.5° of longitude (6500 × 2200 km), the stress of rule 1; the layer's ψ at the first point at least 3 r/β
and one cell from the western wall against curl τ/(ρβ) times the distance to the eastern wall; tolerance 20 %. Expected from
the analytic Stommel solution, before the run: 0.15 (T21) and 0.22 (T42) of Sverdrup at the present width. **Measured: fails,
as expected**: T21 worst row 3.25 / 28.16 Sv (miss 88.5 %), T42 3.54 / 16.29 (78.2 %), steady in 3 and 5 periods.
Rule 5 (no grid-scale wave at the western boundary: ψ rises to one maximum and falls, no step against that above 1e-3 of the
row's maximum): passes at the present width in both basins at T21 and T42 (wiggle 0, no row with v changing sign twice).

### Step 2: width scan (rules (a)–(d) stated before the run)

| width [cells] | (a) rule 4 worst row, T21 / T42: layer / Sverdrup | (b) Stommel test, T42, default g′ (10 %) | (c) rule 5 | (d) planets and grids; restart and threads |
|---|---|---|---|---|
| 1.5 | 0.12 / 0.22 (miss 88 / 78 %) | 6.20 % | pass | pass |
| 1.0 | 0.15 / 0.29 (85 / 72 %) | 7.61 % | pass | pass |
| 0.75 | 0.18 / 0.37 (82 / 63 %) | 8.49 % | pass | pass |
| 0.5 | 0.23 / 0.49 (77 / 51 %) | 9.35 % | pass | pass |

(d): `tests/ocean_heat.rs` rule 5 at each width (4 Ω, 10-day synchronous, −Ω, 0 Ω, half radius, half radius with 4 Ω, T85,
T85 half radius): heat 3e-12 to 7e-10 W m⁻², volume ≤ 6e-19, no range excess, at most 5 heat and 4 layer sub-steps
(`out/q34/planets_scan.log`); `tests/ocean_coupled.rs` restart after 7 steps and 1 against 3 threads bitwise at each width.
**No width passes (a), so none is adopted; the default stays 1.5 cells; nothing is logged in docs/tuning.md.** The proposal for a
scale-selective viscosity is written, not coded: [docs/p6b-lateral-viscosity-proposal.md](p6b-lateral-viscosity-proposal.md)
(Munk 1950, read: `docs/papers/munk1950.md`). In short: A ∇²u with no slip, A(φ) = β(φ)(c a cos φ Δλ)³ so that the Munk width is
c cells at every latitude (explicit limit ≥ 8700 s at T21), linear friction down to a floor of about 5e-7 s⁻¹, new keys with
"stommel" bitwise the present code; tests listed there.

Steady Earth layers per width (`ocean_steady`, 200 years at T21, 300 at T42, from rest; interior transport to 3 r/β of that width,
`tools/sverdrup.py --friction-factor`; Sverdrup / layer [Sv]; `out/q34/scan_table.py`). **These runs had no thin-layer bound**
(see the stop above); their lowest η is given, and where it is below −300 m the coupled model would have limited those cells:

| box | T21 model: 1.5 / 1.0 / 0.75 / 0.5 | T21 ERA5 | T42 model | T42 ERA5 |
|---|---|---|---|---|
| North Atlantic | 14.1/5.4, 18.4/6.8, 20.6/7.6, 20.6/10.3 | 16.3/6.6, 21.1/8.3, 23.4/8.8, 23.4/12.4 | 34.5/11.0, 36.9/13.0, 38.1/13.4, 38.1/19.2 | 23.3/9.2, 26.1/10.7, 27.1/10.8, 27.1/15.0 |
| North Pacific | 28.4/6.0, 31.2/5.3, 31.9/6.7, 31.9/10.1 | 37.8/5.7, 40.3/5.3, 40.8/6.8, 40.8/11.0 | 52.5/10.6, 54.8/13.5, 55.3/13.1, 55.3/19.6 | 43.1/8.0, 43.5/11.2, 43.7/13.6, 43.9/17.9 |
| South Atlantic | −16.7/−1.9, −19.9/−4.5, −21.1/−3.5, −21.1/−6.4 | −24.3/−2.3, −28.0/−2.6, −28.0/−3.4, −30.0/−4.1 | −35.8/−4.3, −38.0/−5.1, −38.0/−6.9, −39.2/−10.2 | −29.9/−5.0, −32.0/−6.2, −32.0/−8.5, −32.9/+1.5 |
| South Pacific | −28.8/−6.7, −30.9/−8.5, −32.3/−10.3, −33.4/−12.6 | −29.8/−6.9, −32.5/−9.4, −34.4/−11.6, −34.4/−14.6 | −44.0/−9.2, −45.6/−14.2, −46.5/−17.1, −46.5/−22.1 | −36.7/−11.6, −37.9/−14.9, −39.0/−17.6, −40.1/−21.8 |
| South Indian | −13.7/+0.4, −15.6/+0.6, −16.5/+0.6, −17.6/+0.4 | −39.4/−4.2, −45.7/−4.8, −45.7/−6.9, −48.7/−9.8 | −54.9/−4.7, −59.1/−6.7, −60.5/−7.8, −60.5/−17.8 | −52.5/−5.7, −54.0/−8.5, −55.4/−11.1, −56.8/−17.0 |
| NA subpolar | 0.5/−0.1, −4.5/−0.8, −6.8/−0.9, −9.1/−0.8 | 0.6/−0.5, −4.4/−3.6, −11.3/−6.5, −25.0/−5.1 | −28.6/−5.8, −38.6/−1.7, −40.4/+0.3, −42.6/−2.0 | −16.5/−7.5, −40.7/−7.8, −42.9/−5.9, −47.9/−11.0 |
| NP subpolar | 2.6/1.6, 4.0/1.9, −5.9/−0.9, −12.4/−1.6 | −22.5/−0.3, −29.1/−1.6, −32.0/−2.6, −38.8/−2.5 | −32.6/−2.8, −38.4/−2.3, −43.0/−4.6, −46.5/−9.1 | −38.1/−3.2, −45.4/−2.2, −46.8/−3.4, −48.3/−6.1 |
| lowest η [m] | −145, −214, −282, −411 | −210, −307, −401, −585 | −316, −452, −580, −810 | −410, −601, −786, −1136 |

(The Sverdrup column changes with the width because 3 r/β moves.) At 0.5 cells the layer still carries 0.3–0.5 of the Sverdrup
transport in the subtropical boxes, as the analytic solution says. Observed: RAPID, 31.7 ± 2.2 Sv Florida Straits (q33 entry).

### Step 3: ocean heat transport by part, and the 3 K (figure `docs/figures/P6b/q34_oht_split.png`, `tools/ocean_heat_split.py`)

From the T21 years 90–100 climatology (exact total from the flow and diffusion heating of the mixed layer; parts from the mean
fields) against **Trenberth, Zhang, Fasullo and Cheng (2019), J. Climate 32, 4567–4583**, values of their Fig. 4a (global,
2000–2016, CC BY 4.0 data set doi:10.5065/9v3y-fn61, read): observed peaks **+1.77 PW at 17.5° N, −1.04 PW at 15.5° S**.

| part | N peak [PW] | S peak [PW] |
|---|---|---|
| total (exact) | +0.81 at 16.6° | −0.71 at 33.2° |
| Ekman | +0.47 at 13.8° | −0.26 at 13.8° |
| gyre (mixed layer) | +0.01 | −0.00 |
| deep box (gyre in the thermocline box) | +0.18 at 24.9° | −0.06 |
| net mass | +0.13 | −0.04 |
| mixed-layer diffusion (exact) | +0.05 | −0.09 |
| thermocline diffusion | +0.45 at 38.8° | −0.50 at 38.8° |

No part is above twice the observed peak (3.54 / 2.08 PW): the stop condition of step 3 is not met. The parts from the mean
fields miss the exact total by at most 0.36 PW (at 55° S: seasonal and transient covariances); the global mean removed before
integrating, −0.258 W m⁻², is the thermocline box's uptake (0.27 W m⁻²).
Figure (opened): left, the model total is about half the observed in the tropics (0.81 against 1.77 PW north) but equals or exceeds
it south of 40° S (−0.56 against −0.52 PW at 55° S); Ekman dominates the tropics, thermocline diffusion the midlatitudes, the gyres
carry little. Middle, coupled minus slab: +17 K at 70° S, +10 K at 85° N, ~0 in the tropics; sea ice −0.73 at 70° S and −0.34 at
75° N. Right: clear-sky absorbed solar +54 W m⁻² at 65° S and +29 at 75° N, clouds giving back −21 and −15, OLR +21 and +12.
**Where the 3 K comes from (measured, from existing output):** the slab run has **no ocean transport at all** (`ocean_ekman = "none"`,
diffusivity 0, no q-flux). Global ASR +3.9 W m⁻² (234.06 → 237.95), of which about +1.8 from south of 55° S and +1.2 from north
of 55° N (band means × area share), +1.1 from tropical clouds (−30…0°). South of 55° S (32.7e12 m² of sea): the ocean brings
0.557 PW across 55° S and gives 16.7 W m⁻² per sea area to the atmosphere; sea ice 0.49 → 0.05, T_s 264.8 → 278.0 K, TOA net
−75.2 → −66.7 W m⁻². *Interpretation (not separated by a run):* the coupled ocean carries about the observed transport into the
Southern Ocean, the slab carried none; the ice and its albedo go with it, and the global warming follows the high-latitude albedo
loss. The SH sea-ice extent (0.66 Mkm² against 17.0 observed) says the Southern Ocean is now too warm for the transport it gets,
which points at the atmosphere and ice (not separated). Nothing changed on this account (ruling 4).

### Step 4: `[surface.ocean] initial_state` (default off)

Reads `tos.npy`, `ocean_td.npy`, `ocean_eta.npy` and optionally `ocean_u.npy` / `ocean_v.npy` of the run's grid; land and closed
faces set to 0; refuses missing files, wrong shapes, non-finite values, temperatures outside freezing − 10 K to 373.15 K (units),
a thermocline box thinner than the mixed layer, u without v, and `initial_deep` or an initial ice thickness beside it.
Tests (rules stated before the run, `tests/ocean_coupled.rs`): a state written after 7 steps and read into a fresh model is bit
for bit the same; the model's own start written and read runs 6 steps bit for bit like the default; all refusals happen. **Review**
(code review, high) found three problems, all fixed (2e9077d): the loader refused the layer's own bound (η = H_s − H_d exactly);
`ocean_steady` had no thin-layer bound and wrote states at any friction factor (the source of the stop above); the test heightmap
file was shared between test threads. `tools/ocean_init_files.py` puts the T21 equilibrium temperatures on the T42 grid (6278 sea
cells, T_s 271.4–303.3 K, T_d never above T_s). The T42 layer for path B is ready (300 years with the bound, lowest η −300.0 m,
20 cells limited in the last year): `out/q34/init/layer_t42`. The case files `cases/bench/p6/earth_wind/earth_wind_t42_b1`–`b4`
and the chain `out/q34/t42/chain.sh` (stops on equilibrium, heat residual, non-zero exit, T_s outside 284–292 K for ten years,
the 24 h limit) are written; **not started**.

### Step 6: jw06 surface pressure

`primitive/cases.rs` `jw06` took ln p_s = ln 1e5; now ln of the planet's surface pressure (same η profiles). Test
`tests/jw06_pressure.rs` (rules stated before the run): at 1 bar the spectral ln p_s is bit for bit the earlier value; 0.3 and 3 bar
starts have that mean pressure to 1e-6. `scripts/regress --against main --threads 1`: **PASS**, six of six identical (with the
initial_state key and the jw06 change). Reruns as a record (KS15 pressure cases, jw06 start, T21, 730 days, 4 threads each,
`out/q34/ks15/`): 0.3 bar: p_s 30 000 Pa throughout, T_s 290.05 K, equator 299.4, poles (> 70°) 251.1, Courant 0.56, none above 0.8;
3 bar: p_s 300 000 Pa, T_s 303.07 K, equator 311.9, poles 266.0, Courant 0.25. (The scouting's isothermal-start reruns: 290.2 and
303.7 K.)

### Step 7: PV single-column tests

Running in a separate worktree (branch `pv-vegetation`, 2 threads, no 3-D run); its results are not in this entry.

### Checks

`cargo fmt --check`; `cargo clippy --all-targets -- -D warnings` (the exit code of clippy itself); tests `ocean_layer`, `ocean_heat`,
`ocean_coupled`, `jw06_pressure` pass (ignored scans run as above); `scripts/regress --against main --threads 1` PASS.
Thread limit: for about 15 minutes the load reached 16–17 (scan 6 + layer 1 + KS15 8 + the PV agent's compiles). One clippy failure was
committed by a pipe that hid the exit code (5cbd889) and fixed in the next commit.

### Not fetched, not read, not done

- Munk (1950) pages 85–93 not read; Bryan, Manabe & Pacanowski (1975) and Griffies (2004) not fetched.
- Trenberth & Caron (2001) and the AMS copy of Trenberth et al. (2019) refused (403); the 2019 paper's text was not read, only its
  data set; Trenberth & Fasullo (2017) refused (503). The uncertainty of the observed transport is not in the data set.
- Not done: step 5 (T42 run, stopped), the T42 scorecard; step 7 results pending.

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

## 2026-12-13 — Owner decision on questions 35 and 36: T42 path-B run started; Munk estimate and scheme (STOPPED at step 3); vegetation rulings (branch `p6b-q35`, `pv-vegetation`)

### Step 1: T42 path-B run (running)
Started 2026-12-13 15:30 UTC, 8 threads, binary of f282779 (`out/q34/bin/toyclim-t42b`), chain `out/q34/t42/chain.sh`
(pipefail added before the start), start files `out/q34/init/t42_b` (T21 years 90–100 temperatures on the T42 grid, 6278 sea
cells, T_s 271.4–303.3 K, no cell with T_d > T_s; the bounded T42 layer). At 17:20 UTC: day 879, about 8 model days per minute
with the machine shared (load up to 36 from other work), so about 7.5 h per 10-year segment; the 24 h limit will end it after 2 or 3
segments (20–30 years). Scorecard: when it stops (next entry).

### Step 2: analytic estimate for the Munk form (before coding)
Written out in `docs/p6b-lateral-viscosity-proposal.md`, "Question 35, step 2" (`out/q35/munk_estimate.py`). Interior over Sverdrup
= (1 − e^{−R})/R, **R = A k⁴ L / β + r k² L / β**, with the proposal's A = β (cΔx)³: R_A = (π/b)⁴ L (cΔx)³. Rule 4's basin at T42:
0.97 / 0.92 / 0.83 / 0.72 / 0.61 at c = 0.5 … 1.5 (at 6δ from the wall, r = 0), passing for c ≤ 1.07; T21 passes only for c ≤ 0.54.
The proposal's floor r = 5e-7 alone takes R = 0.33, so the Munk friction default is 1e-7. Resolution: **Griffies and Hallberg (2000),
Mon. Wea. Rev. 128, 2935, §2e (read)**: noisy if Δx > L_bdy ∝ (A/β)^{1/3}, common practice two grid points in the layer, read as
**c ≥ 1**. Expected: c = 1 passes at T42, nothing resolved passes at T21. The proposal's "Sverdrupian at any A" is wrong and corrected
(true only for δ ≪ (b⁴/π⁴L)^{1/3} = 340 km in rule 4's basin). Missed by the estimate: zonal coasts with no slip.

### Step 3: Munk viscosity coded; **STOP: M1 and M2 fail**
(Removed from the tree on 2026-12-14, question 38; code and tests at the tag `munk-record-2026-12-14`.)

`surface/ocean_wind/viscosity.rs`: A(∇D − k×∇ζ) in a variational C-grid form (exactly energy-dissipating for any coasts and A),
no slip by ghost values, A(φ) = β(φ)(c a cos φ Δλ)³, explicit with sub-steps of at most 1/rate (Gershgorin bound). Keys
`[surface.ocean] friction = "stommel" | "munk"`, `munk_cells` (1), `munk_friction` (1e-7). **Departure, labelled:** div–curl form, not the
stress form of the proposal (no angular-momentum conservation). Tests `tests/ocean_munk.rs`, rules M1–M5 stated before the first run.
- M4 passes (Σ E u·t = −2Φ to 1e-12, one step of 1/rate keeps 0.71 of the energy, A = 0 bitwise over 500 steps); the exact reference
  reproduces Stommel to 1e-3 and Munk's overshoot (1.160 against 1 + e^{−π/√3} = 1.163). M5: `scripts/regress --against main
  --threads 1` PASS, 6/6 identical (stommel unchanged).
- **M1 fails** (constant A, δ = 1 cell, rule 1's basin): T42 ψ max 13.8 Sv against the exact 27.9, interior error 50 %, boundary current
  59 %; T85 51 % / 47 %. **M2 (rule 4) fails at every c at T42**: worst row 64, 77, 86, 92, 94 % for c = 0.5, 0.75, 1.0, 1.25, 1.5
  (`out/q35/munk_scan.log`). M3: one extra reversal in one row (c = 0.5, T42) and two rows (M1 T85).
- **Diagnostic (not a rule):** with free slip at the zonal walls (as the separable reference), the same basin matches: boundary current
  within 7 % (T42) and 2 % (T85), rule 4's worst row 14 % and 7 %. Cause: no slip on a zonal coast makes a sidewall layer of width
  ≈ (A L / β)^{1/4} ≈ 600 km at T42 (b = 2224 km). No coding error found; no fix round attempted, because the changes that would pass
  (free slip, or another reference for M1) are design or test changes for the owner. No steady Earth layer, no coupled run. Question 37.

### Step 5: vegetation (branch `pv-vegetation`, worktree agent; commits 3e3c713, 5d2be41, 28830ec, d7afc4e)
- Rulings 6–10 in `docs/design-decisions.md` ("Vegetation (PV)"). Ruling 7: τ was already in seconds; test with years of 365.256 and
  182.628 days: bitwise equal fractions, analytic to 1.1e-16. Ruling 9: equilibrium zero where the snow-free fraction of the climatology is
  0 (glaciers included, from the model's state); module test (0, 0) with no snow-free time against (0.646, 1.0) with 0.1; frozen column
  (80°N, 250 K, 500 kg m⁻² snow, two orbits) zero at every step. Why the forms did not give zero: the 1997 tree form needs only T̄ > −15 °C,
  Bathiany's v* has no temperature cut-off (26 mm/yr at GDD₀ = 0), CLIMBER-2 had glaciers as a separate type.
- (c) The degree-day tree constants were not found (Brovkin 2002 lists them as "const."; Brovkin 1999 GEB in words; Cramer 2001 and
  Brovkin 2006 not open). Proposed seasonal form: Brovkin 2002 eq. A11 in GDD₀ with f_max 0.95, G_min 800 K d, and c, a, a_for, b fitted on
  Earth's present land climatology to the 1997 form (logged in tuning.md). Not switched.
- (d) `scripts/regress --against main --threads "1 8"`: PASS, 18/18 identical. (e) Review: one fix (a climatology started inside an orbit),
  test added; noted: bare roughness fixed at 0.004 m with vegetation on; the climate accumulator is not in the restart file.
- (a) waits for PR #28 (open); then merge, number 36 (a)–(e), push, pull request.

### Not fetched, not read
Bryan, Manabe & Pacanowski (1975) (403); Griffies (2004) not fetched; MOM5 manual chapter 25 read in part (no Munk criterion found);
Munk (1950) pages 85–93 still not read (his zonal-wall treatment unknown); Pedlosky's sidewall-layer scale quoted from memory, not
read. Vegetation: as listed above.

## 2026-12-13 — Owner decision on question 37: free slip, one round (STOPPED at step 2); vegetation 5(a); T42 run (branch `p6b-q37`, `pv-vegetation`)

### T42 path-B run (question 35, step 1): **the first full T42 scorecard; at the limit, not in equilibrium**
Chain `out/q34/t42/chain.sh`: 8 threads, binary of f282779, start 2026-12-13 15:30 UTC.

| Segment | Years | Wall | Heat residual [W m⁻²] | Courant max | T_s trend [K/yr] | TOA − residual [W m⁻²] |
|---|---|---|---|---|---|---|
| b1 | 0–10 | 20 652 s | 3.3e-10 | 0.72 | −0.027 | −0.838 |
| b2 | 10–20 | 23 397 s | 3.8e-10 | 0.74 | −0.007 | −0.668 |
| b3 | 20–30 | 19 775 s | 3.9e-10 | 0.79 | +0.014 | −0.489 |
| b4 | 30–40 | 19 858 s | 4.1e-10 | 0.74 | +0.005 | −0.364 |

- **Ended at year 40** on 2026-12-14 at 14:45 UTC ("END: year 40 reached without equilibrium"), inside the 24 h limit. It was
  not extended.
- **Stop checks**, none tripped:
  - ocean heat against its fluxes ≤ 4.1e-10 W m⁻² (limit 1e-3);
  - no step above Courant 0.8 in 4 × 350 640 steps (the abort is at 24 steps above 1.0);
  - annual T_s 290.1–290.6 K in all 40 years (limit 284–292).
- **Not in equilibrium at the limit.** T_s passes (+0.005 K/yr, limit 0.02); TOA − residual fails: −0.364 W m⁻² against 0.3.
  - Fit: the decade means of TOA − residual (−0.838, −0.668, −0.489, −0.364) follow −0.99 e^{−t/35.5 yr} to 0.02 W m⁻².
  - In that fit t is the **midpoint** of the 10-year window. It reaches 0.3 at a midpoint of year 42–43, so the test would pass
    for a run that ends near **year 47–48**, not 42 (corrected in the review of 2026-12-14). That is a projection, not measured.
- **Scorecard** `docs/scorecards/P6b_earth_coupled_q35_t42_y30_40_2026-12-14.json` (record; window years 30–40, 3652 days): **10 of
  15 rows would pass**.
  - Global means: T_s 290.4 K, OLR 241.9 W m⁻², ASR 241.5 W m⁻², albedo 0.290, net TOA −0.35 W m⁻², precipitation 3.37 mm/day.
  - Pass: energy closure 0.016 W m⁻² (atmosphere and system), water closure 1.1e-7 mm/day, G 1.39, Köppen main group 70.6 %,
    tos RMSE 3.28 K (bias +1.53 K).
  - Run health: Courant max 0.736, top wind 25.3 m/s.
  - Cost 33.1 min per model year at 8 threads, on a shared machine.

  | Box | Earlier rule: right / other, Sv | Interior rule: right / other, Sv | Sense, earlier / interior |
  |---|---|---|---|
  | North Atlantic | 12.70 / 0.85 | 12.59 / 0.00 | pass / pass |
  | North Pacific | 16.79 / 1.70 | 16.79 / 0.00 | pass / pass |
  | South Atlantic | 8.10 / 2.90 | 7.88 / 2.84 | pass / pass |
  | South Pacific | 12.12 / 3.95 | 12.12 / 3.71 | pass / pass |
  | South Indian | 5.44 / 7.19 | 4.88 / 3.24 | **fail** / pass |
  | North Atlantic subpolar | 4.30 / 2.98 | 2.57 / 1.23 | pass / pass |
  | North Pacific subpolar | 4.84 / 0.06 | 4.77 / 0.00 | pass / pass |

  - **The rule decides one row.** With the interior rule (`tools/ocean_score.py`, written before scoring in question 33) both
    sense rows pass. With the earlier rule the subtropical row fails on the South Indian.
  - Rows that pass:
    - both sense rows (interior rule);
    - boundary currents on the western sides;
    - Drake Passage, 14.3 Sv eastward;
    - tos RMSE, Köppen, G, energy and water closure;
    - T_s.
  - Rows that would fail:
    - **gyre size 15–70 Sv: North Atlantic 12.7 Sv** (North Pacific 16.8 passes), recorded per ruling 2 and not acted on;
    - east–west contrast at 20–30°: model NA −6.0, NP −1.1, SA −3.1, SP −2.5, SI −1.6 K against observed −5.3, −2.8, −5.9, −6.0,
      −1.7 K (3 of 5 basins at least 2 K colder in the east; 4 needed);
    - equatorial Pacific east − west −0.24 K (observed −4.3);
    - sea ice: NH 9.0 against 13.0 Mkm² (passes within 1.6×), **SH 0.16 against 15.8**;
    - equilibrated.
  - Against the T21 record at its equilibrium (question 33, years 90–100): T42 gyres are about twice as strong (NA 12.7 against
    6.4 Sv, NP 16.8 against 8.6). The South Indian and NA subpolar boxes turn to the right sense in the interior. T_s is 0.6 K
    cooler, and tos RMSE 3.3 against 4.0 K.
  - Nothing is tuned (ruling 5). The warm climate and the missing southern ice stand as recorded.
- Per the owner's instruction, nothing in the main folder was touched while the chain ran; all new work was in worktrees. The
  scorecard was computed from the main folder (the reference data lives only there) after the chain had ended.

### Munk viscosity, free slip (step 2): **STOP**
(Removed from the tree on 2026-12-14, question 38; code and tests at the tag `munk-record-2026-12-14`.)

- Tests restated first and committed (ce7a797), then the coasts changed, then one run:
  - The free-slip reference is the separable solution with ψ = ψ_xx = 0 on the east and west walls; it holds free slip on all
    four walls. The condition is from Farneti, ICTP notes 2023, eq. 6.95 (read). No fetched source gives the solution itself;
    its derivation is in `docs/p6b-lateral-viscosity-proposal.md`, "Question 37: the free-slip reference". The western layer
    is ψ_I[1 − e^{−ξ/2}(cos(√3ξ/2) − sin(√3ξ/2)/√3)], with a maximum of 1.298 ψ_I.
  - M2 measures at 6 δ_row, with at least 3 columns beyond.
  - M6: solid-body rotation.
  - M7: the friction floor, chosen by M3 and the planet checks.
- Code: one boundary rule, free slip, in `viscosity.rs`: a corner touching a closed face carries no ζ term. The no-slip ghosts
  and the diagnostic switch are removed. The no-slip result is in `docs/design-decisions.md`.
- Results (logs `out/q37/` in the worktree; table in the proposal, "Question 37, step 2"):
  - The free-slip reference matches the layer formula to 2.9e-3, with a maximum of 1.300.
  - **M1 T42 fails**: interior **10.82 %** (limit 10 %), boundary current 9.43 %; ψ max 35.36 Sv against 32.38 Sv exact.
  - M1 T85 passes: 3.78 % / 7.15 %. At T21 no point qualifies (a record).
  - **M2 at T42, c = 1, fails**: the worst row is 0.78 of Sverdrup (22.0 % short; 0.83 was expected). It has 16 columns beyond
    the measuring point.
  - M2 at T42 passes only for c ≤ 0.75 (13.1 %). Those widths are below one cell (Griffies & Hallberg: unresolved), and
    c = 0.5 has extra reversals in 6 rows.
  - M3: 0 extra reversals in every basin at T21 and T42 at every floor (c ≥ 0.75). M4 passes: Σ E u·t = −2Φ = −6.243e9.
  - **M6 fails**: largest |−t_u/u| = **3.43e-8 s⁻¹** at 1.4°, and −2.69e-8 (a push) at 54°. The analytic
    (2A/a²)(1 − 4 tan²φ) matches every row to 1 %. That is 0.34 of the old floor 1e-7, and 343 times the allowed tenth of
    the floor that M7 picks. The owner's estimate of 7e-9 is A(40°)/a²; the factor 2 and the A′ tan φ term were missing.
  - M7: M3 and all eight planet and grid checks pass at 1e-9, 1e-8, 1e-7 and 1e-6, so the floor by the rule is **1e-9**.
  - M5: `scripts/regress --against origin/main` (f081cc7, the merge of PR #28) `--threads 1`: **PASS, 6/6 identical** (stommel unchanged).
  - Ordinary tests: ocean_layer 6, ocean_heat 12, ocean_coupled 6, ocean_munk 3 passed (the failing rules are `--ignored`, so the suite stays green). fmt clean; clippy `--all-targets -D warnings` clean.
- Stop conditions met: M1 and rule 4 fail after one round, and the false drag breaks ruling 4.
- Not done: step 3 (code review), step 4 (steady Earth layers at T42 and T21), step 5 (proposal). No coupled run.

### Vegetation step 5(a)
- PR #28 was confirmed merged.
- origin/main (f081cc7) merged into `pv-vegetation` (01fbf7b, 19b798c). One conflict, in `docs/progress.md`; both sides' entries kept.
- Questions numbered 36 (a)–(e).
- `scripts/regress --against origin/main --threads "1 4" --jobs 1` with mode "off": **PASS, 18/18 identical**.
- Vegetation and column tests 16/16 pass; fmt and clippy clean.
- **PR #30** opened, not merged. Its body carries the seasonal-form proposal as text (ruling 7), for the owner to decide at PV
  item 3.

### Not fetched, not read
- The free-slip Munk solution in a fetched source: Pedlosky (1996) and Vallis were not fetched.
- UBC EOSC 512 ch. 5 and EOSC 579 "lecture_munk" were fetched as text; neither has the free-slip case.
- Trieste "CD notes ch6–7": over 10 MB, not fetched.
- Munk (1950) pages 85–93 still not read.

## 2026-12-14 — Owner decision on question 38, step 1: Munk removed, review of PR #31 (branch `p6b-q37`)

**Question number:** this is question 38 of the P6b line. PR #29 (P10, plate history) also uses the number 38 for another question;
it is not renumbered (ruling 6).

### Removal
- Tag `munk-record-2026-12-14` at fb6cde0 (pushed). Then three revert commits: 823c00c (of 2f58c99), f3e1e3e (of ce7a797),
  0b7cec4 (of d28cb4e). The code, the keys `friction`, `munk_cells`, `munk_friction` and the tests are gone; `docs/` was kept.
- Measured: `crates`, `cases`, `tools`, `scripts`, `Cargo.toml` and `Cargo.lock` do not differ from main (f081cc7). What is left in the PR
  against main: this file, `docs/design-decisions.md`, the proposal, and the T42 scorecard of years 30–40.

### Review of the remaining diff
- The T42 scorecard was computed again from a copy of the run: every printed value is the same; 10 of 15 rows would pass. Spot checks of the
  Munk numbers and of the T42 chain table against their logs agree. No defect that changes a scorecard number.
- **One error fixed:** the equilibrium projection. The fit uses the midpoint of each 10-year window, so TOA − residual reaches
  0.3 W m⁻² for a run ending near year 47–48, not at year 42. Still a projection.
- **One limitation noted:** the observed sea-ice extent (13.0 / 15.8 Mkm²) applies the 15 % threshold to a long-term mean
  concentration, which widens the edge. No verdict depends on it.

### Checks
- `scripts/check` (fmt, clippy, all tests in release, 8 threads): OK.
- `scripts/regress --against origin/main --threads "1 4" --jobs 2`: **PASS**, all six cases bit for bit identical, at 1 and 4 threads and between them.
- Steps 2–5 of the decision are recorded on the branch `p6b-q38`, so that this PR does not wait for the T42 run.

## 2026-12-14 — Owner decision on question 38, steps 2–5 (branch `p6b-q38`)

### Step 2: T42 run beyond year 40: **equilibrated at year 50**
- Two segments of 5 years (`cases/bench/p6/earth_wind/earth_wind_t42_b5.toml`, `_b6.toml`; they differ from b4 in text, length and climatology
  start only). Started 2026-12-14 21:02 UTC from the year-40 restart, binary of f282779 (checksum checked), 8 threads, same stop checks.
  Wall time 4.8 h and 3.6 h (shared machine). Ended 2026-12-15 05:22 UTC.
- Stop checks, none tripped: ocean heat against its fluxes ≤ 1.1e-8 W m⁻²; no step above Courant 0.8 (max 0.715 / 0.740); annual T_s 290.27–290.51 K.
- Equilibrium test (`tools/equilibrium.py` on the joined diagnostics):
  - years 35–45: T_s trend +0.001 K/yr, TOA − residual **−0.307** W m⁻² (limit 0.3): not equilibrated;
  - years 40–50: T_s trend +0.0146 K/yr, TOA − residual **−0.300** W m⁻² (net TOA −0.284, residual +0.016): **equilibrated**, on the limit.
  - The projection was −0.32 at year 45 and −0.285 at year 50.
- **Scorecard** `docs/scorecards/P6b_earth_coupled_q38_t42_y40_50_2026-12-15.json` (record; window years 40–50, 3651.5 days): **11 of 15 rows would pass.**
  - The two segments write one 5-year climatology each. `out/q38/t42/joinclim.py` adds their raw sums and sample counts as the model does
    (7305 + 7305 samples; mean = sum / count, maps to f32) and joins the hourly stations; `tools/scorecard.py` is unchanged.
    The record's run-health block covers b6 only; b5: Courant max 0.715, top wind 29.4 m/s, energy closure −0.016 W m⁻².
  - Global means: T_s 290.27 K, OLR 241.7, ASR 241.5 W m⁻², albedo 0.290, precipitation 3.36 mm/day.

  | Box | Earlier rule: right / other, Sv | Interior rule: right / other, Sv | Sense, earlier / interior |
  |---|---|---|---|
  | North Atlantic | 12.53 / 0.86 | 12.42 / 0.00 | pass / pass |
  | North Pacific | 16.65 / 1.93 | 16.65 / 0.00 | pass / pass |
  | South Atlantic | 7.96 / 3.07 | 7.65 / 3.07 | pass / pass |
  | South Pacific | 11.74 / 4.20 | 11.72 / 4.10 | pass / pass |
  | South Indian | 5.20 / 7.38 | 4.64 / 3.41 | **fail** / pass |
  | North Atlantic subpolar | 4.43 / 3.48 | 1.52 / 1.39 | pass / pass |
  | North Pacific subpolar | 4.80 / 0.05 | 4.65 / 0.00 | pass / pass |

  - As at year 40 the rule decides one row: interior rule, both sense rows pass; earlier rule, the subtropical row fails on the South Indian.
  - The North Atlantic subpolar gyre is weaker in the interior than at year 40 (1.52 against 1.39 Sv; 2.57 against 1.23 then).
  - Against years 30–40 nothing changed verdict except "equilibrated". Every other number moved by at most 0.4 Sv or 0.1 K.

### Step 3: why the Southern Ocean stays ice-free (existing output only)
Tools: `tools/southern_budget.py`, `tools/cloud_sizing.py`. Sea area south of 55° S, W m⁻², positive = into the sea.

| term | T42 wind-driven, years 30–40 | T21 wind-driven, years 90–100 | T21 slab Earth gate | T42 AMIP (path N: observed sea surface and ice) | observed |
|---|---|---|---|---|---|
| absorbed solar, surface* | +96.1 | +93.3 | +71.2 | +79.8 | +66.0 |
| net longwave* | −59.8 | −58.9 | −48.6 | −52.1 | −36.2 |
| sensible heat* | −0.5 | −6.8 | −4.5 | +8.5 | +0.4 |
| latent heat | −52.9 | −46.4 | −26.4 | −27.5 | −21.5 |
| heat brought by the ocean | +16.9 | +13.5 | 0 | – | about +16 (0.52 PW across 55° S) |
| sum | −0.1 | −5.4 | −8.3 | +8.7 | – |
| T_s [K]; sea-ice fraction | 281.1; 0.00 | 280.8; 0.02 | 267.9; 0.41 | 269.2; 0.35 | –; 0.35 |
| TOA absorbed solar, all-sky / clear-sky | 149.6 / 192.1 | 147.4 / 190.9 | 125.0 / 155.1 | 133.9 / 167.5 | 111.9 / 164.0 |
| cloud cover | 0.67 | 0.71 | 0.69 | 0.69 | 0.90 |

- *Estimated:* the coupled and slab runs did not store these. They come from fits to the P9 explorer runs (same radiation and exchange code),
  with an error of 0–2 W m⁻² per term for the area mean there. The sum of a steady run should be near 0 and is not used in the fit: it is the test. The
  split is good for T42 and uncertain by 5–8 W m⁻² at T21.
- Observed: CERES EBAF Ed4.1 (radiation), NCEP/NCAR 1991–2020 (latent, sensible; a model product), Trenberth et al. (2019; ocean).
  The observed column is averaged on the data's own grids; the excesses below use CERES on the model grid (109.8 instead of 111.9 at T42).

**Where the heat comes from**
1. **The ocean's share is about right.** It brings 13–17 W m⁻², as observed. The slab brings none, and has ice for that reason.
2. **The sun's share is too large, before any ocean is coupled.** With observed sea surface and ice, the atmosphere already lets in
   24 W m⁻² too much at the top south of 55° S: 17 from missing cloud reflection, 7 from clear sky. Cover is 0.69 against 0.89.
3. **Ice loss adds the rest.** Coupled, the clear-sky excess grows from 7 to 31 W m⁻²; clouds over open water give about 9 back. The total excess is 40 (whole rows
   weighted by sea area).
- The slab shows the same cloud error (21 W m⁻²), hidden by too much ice.
- *Interpretation, not separated by a run:* a correct ocean transport meets a sea that already absorbs about 24 W m⁻² too much. At T21,
  +13.5 W m⁻² of ocean heat goes with +12.9 K, about 1 K per W m⁻², ice feedback included.

**The global warmth is the southern warmth**
- T42 against the AMIP run: +1.74 K, of which +1.05 from south of 55° S (+11.7 K there) and +0.63 from 55–30° S (+4.0 K). The tropics give +0.1, the north ~0.
- T21 against the slab: +3.04 K, of which +1.13 and +0.42 from the same bands, +0.74 from north of 55° N, +0.54 from 30–55° N.
- By term, T42 against AMIP, global W m⁻²: clear-sky solar +1.43, cloud solar +0.51, clear-sky longwave −2.59, cloud longwave +0.89. South of 55° S alone
  clear-sky solar gives +1.69: the lost ice.
- T21 against the slab: clear-sky solar +5.88, cloud solar −2.00, clear-sky longwave −5.13, cloud longwave +1.96.

**Which change could help** (48 snapshots of the AMIP run through the model's own radiation; temperature, humidity and surface held fixed;
offline minus stored fluxes: −0.5 to −0.7 solar, +0.1 longwave in the global mean). Change of absorbed solar and of net TOA:

| change | sea south of 55° S, solar | net there | sea 20° S–20° N, solar | global net |
|---|---|---|---|---|
| needed | about −17 | – | 0 | – |
| CAM 3.0 liquid/ice split (−10 to −40 °C instead of 0 to −20 °C) | −2.3 | −0.2 | −1.7 | −0.3 |
| `water_ratio` × 1.5 | −4.2 | −0.2 | −1.9 | +0.3 |
| `water_ratio` × 2 | −6.4 | +0.3 | −3.2 | +0.9 |
| low-cloud ω rule off (Slingo 1987, eq. 7) | −5.5 | −4.6 | −8.0 | −4.8 |
| freeze-dry off | −0.8 | −0.3 | 0.0 | −0.1 |
| `rh_crit_surface` 0.75 | −0.1 | −0.1 | +0.6 | +0.3 |

- More water or more liquid in the same clouds does not help: the extra reflection is paid back by trapped longwave. The deficit is cover.
- The ω rule removes low cloud wherever the air does not rise. It is the largest single lever, and it is a third of what is missing.
- A first look with two snapshots gave −17 for the ω rule; 48 snapshots give −5.5. The small sample was wrong.

**Proposal: no change now; record the southern sea-ice row as not met.** The one candidate worth a run, if the owner wants a round:
- **Switch off the ω rule for low cloud** (the humidity cloud below σ 0.8 no longer scaled by upward motion).
- *Planet-independent:* yes. It removes a rule made for Earth's subtropics and adds no latitude or planet dependence.
- *Expected, not run:* about 4–5 K colder south of 55° S, so some winter ice, but probably not the 9.9 Mkm² the row needs. Global T_s about 3 K lower (near 287 K).
- *Cost:* it was introduced against too much subtropical low cloud. The tropical net cloud effect, already about 25 W m⁻² too strong, gets about 7 W m⁻² worse
  over the sea. The P5 set was tuned jointly with it, so all P4 and P5 rows need a rerun; the tropical cloud and the global cover rows are at risk. NH ice (9.0 of 13.0 Mkm², passes) would grow.

### Step 4: P7, the humidity aborts
On branch `p7-humidity-abort` (its own PR): a coding defect of the longwave at low CO₂, fixed with a column test.

### Step 5: P6b rows
| Row of criterion 2 | T42, years 40–50 (equilibrium) | status |
|---|---|---|
| Criterion 1, layer alone against Stommel, T42 | 6.2 % | met |
| Subtropical gyres, right sense in 5 basins (interior rule) | yes (earlier rule: South Indian fails) | met |
| Subpolar gyres, right sense (interior rule) | yes (earlier rule: yes; NA subpolar interior 1.52 / 1.39 Sv, a narrow margin) | met |
| Boundary currents in the west | yes | met |
| Eastward flow through Drake Passage | 13.7 Sv | met |
| North Atlantic and North Pacific gyres 15–70 Sv | 12.5 / 16.6 Sv | **not met** (ruling 3) |
| East at least 2 K colder at 20–30° in 4 of 5 basins | 3 of 5 (NA −6.3, NP −1.1, SA −3.3, SP −2.4, SI −1.4 K) | **not met** (ruling 3) |
| Equatorial Pacific, east at least 2 K colder | −0.24 K (observed −4.3) | **not met** (ruling 3) |
| SST error 60° S–60° N ≤ 3.5 K | 3.24 K | met |
| Sea ice within a factor 1.6, both hemispheres | N 9.3 of 13.0, **S 0.19 of 15.8** Mkm² | **not met**; step 3 proposes no change (the one candidate is yours to decide) |
| Köppen main groups ≥ 50 % | 70.2 % | met |
| G ≤ 2 | 1.34 | met |
| Energy closure < 0.5 W m⁻² | 0.016 | met |
| Water closure < 1e-3 mm/day | 1.5e-8 | met |
| Global T_s 284–292 K | 290.3 K | met |
| Equilibrated | −0.300 W m⁻² (limit 0.3), +0.015 K/yr | **met at year 50** |

Scored at equilibrium (years 40–50). **11 of 15 met; the 4 not met are the 3 rows of ruling 3 and the southern sea ice.** Nothing waits on a run.

### Not done, not read
- No run with any cloud change. The response of temperature, ice and circulation is an estimate.
- The source of the 7 W m⁻² clear-sky excess (surface albedo, no aerosol) was not separated.
- Trenberth et al. (2019) and Slingo (1987) were read in earlier sessions, Collins et al. (2004) §4.5.3 likewise; none was reread. NCEP/NCAR sensible heat was newly
  fetched (`reference/raw/ncep_shtfl`); CERES surface fluxes are in the file used since P4.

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

## Open questions for the owner

Latest ruling each; history in [open-questions.md](progress/open-questions.md), closed ones in
[closed-questions.md](progress/closed-questions.md).

41. **P10: plate history in place of the snapshot G1** — answered 2026-12-13 in the session (entry "P10: proposal for a plate
    history"): (a) yes, with the import first; (b) rows 7–13 accepted as written (row 13 a record); (c) 1 Gyr is the default length; time budget: history and one remap within one night (row 14);
    (d) an exported TropoPlate heightmap may be used for the import record, kept on the owner's machine and not committed. The
    SPEC.md edit is in force when the branch `p10-tectonic-history` is merged.
40. **P6b: close, and the southern sea ice** (2026-12-15; entry "Owner decision on question 38, steps 2–5"; 39 is in PR #32, P7).
    The T42 run is in equilibrium at year 50 (TOA − residual −0.300 W m⁻², on the limit) and scores 11 of 15 rows. Not met: gyre size
    (North Atlantic 12.5 Sv), east–west contrast (3 of 5), equatorial Pacific (−0.24 K), southern sea ice (0.19 of 15.8 Mkm²).
    - Southern ice: the ocean brings about the observed heat; the atmosphere lets in about 24 W m⁻² too much sunlight south of
      55° S even over observed sea surface and ice (17 of it cloud). No offline cloud change closes it; the largest, switching the
      low-cloud ω rule off (planet-independent), gives about −5 W m⁻² there and costs about −8 W m⁻² of tropical cloud reflection.
    - For a ruling: (a) close P6b with the four rows recorded as not met (recommended); or (b) one tuning round with the ω rule off,
      followed by P4/P5 reruns, before closing.
39. **P7: hot, convection-free atmospheres under red stars** (2026-12-14; entry "P7, first scouting item"). With the CO₂ defect fixed the M-star cases
    stay in the supported range, but the planetary albedo is 0.26 against 0.53 in Yang et al. (2013).
    - Seen: near-infrared starlight heats the vapour aloft, the column is stable, deep convection runs in about 1 % of columns or fewer, and no thick cloud forms over the substellar point.
    - Two suspects, neither tested: (i) the near-infrared absorption by well-mixed gases (`dry_abs`, 0.41) is Earth's O₂, CO₂ and CH₄ and does not follow the planet's
      composition, so it also acts in pure N₂; (ii) the near-infrared band shares are fitted to the Sun and the same for every star.
    - Recommended: size both offline against a line-by-line or correlated-k reference for a 3000–3400 K star before any change. This is a design matter, not a defect fix.
38. **P6b: the Munk line fails with free slip too** (2026-12-13; entry "Owner decision on question 37"). **Answered 2026-12-14: (a)**, the line
    ends and the code leaves the tree; worked in the entry "Owner decision on question 38". (PR #29 uses 38 for another question.)
    One round: M1 at T42 interior 10.82 % (limit 10 %), rule 4 at T42 with c = 1 22.0 % short (limit 20 %), and the div–curl
    form's solid-body false drag 3.43e-8 s⁻¹, against a floor of 1e-9 by the rule (1e-7 before). T85 passes M1 (3.8 %).
    - For a ruling: (a) end the Munk line and keep "stommel" (its rule-4 failure stays recorded); or (b) the stress-divergence form
      (no solid-body drag by construction), as one more round, with A constant in latitude (A′ = 0 removes the tan φ term)
      and M1/M2 unchanged; or (c) Munk at T85 only, a record.
    - Recommended: (a) for the T42 scorecard work; (b) only if a lateral viscosity is wanted for other planets, since at T42
      δ = 1 cell sits on M1's limit whatever the form.
37. **P6b, Munk with no slip** — answered 2026-12-13 (free slip, one round); worked in the entry "Owner decision on question 37";
    follow-up question 38.
36. **PV, the vegetation forms** — answered 2026-12-13, rulings 6–10: (a) trees on T̄ accepted as a temporary departure, replaced by
    a seasonal form before PV runs on another planet (question 37, ruling 7: not switched now; the proposal is in the PV pull request,
    decided at PV item 3); (b) τ 100 / 10 yr accepted as knobs in physical time; (c) the bare-soil water rule a labelled assumption and
    knob, not tuned; (d) no vegetation without a snow-free season, from the model state; (e) the four extra keys accepted. Worked in
    the entry "Owner decision on questions 35/36".
35. **P6b, the T42 run and the viscosity** — answered 2026-12-13 (rulings 1–5 of questions 35/36); follow-up question 37.
34. **P6b, friction and the T42 plan** — answered 2026-12-13 (step-2 stop closed; width by a numerical rule; path B up to 40 years /
    24 h); worked in the entry "Owner decision on question 34"; follow-up question 35.
33. **P6b, the T21 run to equilibrium** — answered 2026-12-13 (yes to (a), (b), (c) on the owner's terms); worked in the entry "Owner
    decision on question 33"; follow-up question 34.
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
    (2026-12-08; entry 2026-12-08) — **answered 2026-12-08:** options (a) and (b) in parallel,
    (c) not run; worked in the entry "Owner decision on question 25", follow-up question 26.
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

26. **The stratospheric longwave before the ozone term** (2026-12-08; entry 2026-12-08,
    question 25) — **answered 2026-12-09:** one longwave package (CO₂ term, two-part ozone
    band, window-exponent base), salinity and aerosol options; worked in the entry "Owner
    decision on question 26", follow-up question 27.
    - **Evidence:**
      - At T42 the IFS mixed-phase rule with snow on ice keeps every P5 row (G 1.38) and brings
        the PW to +0.96 over ERA5. The net TOA moves from 3.61 above CERES to 2.10 below.
      - It removes a compensating error in the stratosphere: the excess water there had been
        cooling it. T − ERA5 is now +6.1 / +13.2 / +14.1 K at 50 / 30 / 20 hPa, with the
        stratosphere 42–64 % too dry at 50–10 hPa.
      - Heating rates against RRTMG (3a) put the cause on missing longwave CO₂ cooling
        (2.35 K/day at 23 hPa). The ozone term (+3.8 W m⁻²) warms 50 hPa by a further 4.4 K.
      - A gray window absorber cannot give ozone's emission cooling, and the question 11 CO₂
        band moves the cooling into a single layer.
    - **Options:**
      - (a) Design and fit offline a stratospheric CO₂ term: a 15 µm core and wings, with
        RRTMG CO₂ heating rates and the 2×CO₂ forcing at fixed T as targets. Then the ozone
        term on top, then a T42 record of the set.
      - (b) Take the ozone term (gray, question 22 placement) and the aerosol into a T42
        record now. Predicted net TOA +0.6 to +1.3 above CERES, with 50 hPa about +10 K.
      - (c) The two-part ozone band of 3b first, then (a).
    - Also for a ruling:
      - a methane-oxidation water source (to be read);
      - the salinity factor 0.98 (step 4 (b)) as an option;
      - the SPEEDY-type condensation below saturation with its cloud counterpart (step 4 (a)),
        a design only.
    - **Recommendation:** (a). Every candidate change exposes the missing CO₂ cooling further,
      and it is the largest stratospheric term.

27. **The longwave package fails the SCM RCE** (2026-12-09; entry 2026-12-09) — **answered
    2026-12-09:** trade-off map of form B, fallback b799 + ozone band; worked in the entry "Owner
    decision on question 27", follow-up question 28.
    - **Evidence:**
      - Fitted to RRTMG only, the exponential CO₂ term is not used (κ₀ at its lower bound
        in every fit). The base's own CO₂ term with pressure exponent 0 gives the
        stratospheric cooling. With the CO₂ sub-bands the cost is 48 % of a step (> 40 %).
      - Base + ozone band (B) passes criterion 2 and tests 1–7. It halves the Earth heating
        error at 100–10 hPa (1.33 → 0.64 K/day) and gets the ozone OLR effect right
        (−6.71 against −6.73).
      - It moves the OLR down: 288 K column 243.3 against RRTMG 251.1; Earth clear sky −7.7
        against RRTMG. Its RCE settles at 295.38 K (limit 293).
      - The heating weights (σ 0.5 K/day in the stratosphere) traded flux for heating. All
        three weight revisions are disclosed.
    - **Options:**
      - (a) Refit B with one more RRTMG-only bound: the 1-bar mean OLR residual within
        ±2 W m⁻² (question 22 asked ±1). Then rerun the P3 criteria; RCE as the check, not a
        target. Expected: part of the 100–10 hPa gain is lost.
      - (b) Map the trade-off first: fits at stratospheric σ 0.5, 1, 2 K/day, each with its
        1-bar mean OLR residual, 100–10 hPa rms and RCE T_s. The owner picks the point.
      - (c) Keep the P3 base and add only the ozone band (fitted on Earth columns as here).
        This leaves the 13.6 hPa error (2.6 K/day) in place.
    - Also for a ruling:
      - the CO₂ sub-bands: drop them from the code, or keep them as an off option;
      - the aerosol and salinity options: their T21 record is in the entry (net TOA −0.89
        W m⁻² together; masking by clouds of the clear-sky −4).
    - **Recommendation:** (b) then (a), with B's form and without the CO₂ sub-bands. The
      ozone band and the base's CO₂ term already do the work the package was meant to do. The
      open item is the flux–heating balance, which needs a ruling on weights rather than a new
      term.

28. **No longwave set passes P3 with the ozone band** (2026-12-09; entry "Owner decision on question
    27") — **answered 2026-12-09:** one fit with a 2×CO₂ bound, then path L or N; worked in the
    entry "Owner decision on question 28" (path N), follow-up question 29.
    - **Evidence:**
      - Form B with the 1-bar mean OLR bound: the fits that cool the stratosphere (W_s ≥ 1, 100–10 hPa
        rms 0.89 against 1.33) fail test 5 (2×CO₂ ΔOLR 5.9–6.5, limit 5).
      - The fits that pass test 5 (W_s 0, fallback) fail the RCE CO₂ range: +4.85 to +4.87 K (limit
        4.5).
      - The longwave ozone band itself warms the RCE by 4 K (b799: 285.49 → 289.53 K), and the
        warmer RCE responds more to CO₂ (+4.04 → +4.85).
      - Ruling 4: the stratospheric warm bias is now a recorded limitation.
    - **Options:**
      - (a) Close the longwave work. Keep every new key as an off option, and go on with P6a's own
        open row (the OHT peak) on the present radiation.
      - (b) Step 3 as a record with the set that does pass P3 offline: the b799 base alone (no
        longwave ozone; 2026-12-08: RCE 285.49 / +4.04, test 5 4.80, criterion 2 met), with
        `ifs_mixed` + snow + salinity + aerosol. Criterion 4 (the aquaplanet) has not been run for
        it.
      - (c) Owner ruling on the RCE case. The P3 RCE case has no longwave ozone, so adding the real
        ozone greenhouse moves it 4 K warmer. Whether criterion 3 is to be met with or without the
        longwave ozone is the owner's call; I do not change the case or the limits.
    - Also for a ruling: the idle-machine window for the cost row and the radiation share.
    - **Recommendation:** (a), with (b) as a record only if the owner wants the b799 base in 3-D. The
      map shows that the semi-gray form trades the stratospheric cooling against the CO₂ forcing, and
      no weight resolves it.

29. **Path N freeze proposal; P3 criterion 4 fails on current code** (2026-12-09; entry "Owner
    decision on question 28") — **answered 2026-12-10:** the aquaplanet gate withdrawn (P4 row 4,
    P3 criterion 4 stays closed); no bisection; path L reopened; `conv_max` not run; no freeze
    this round. Worked in the entry "Owner decision on question 29"; follow-up question 30.
    - **Evidence:**
      - The T42 record of path N (`ifs_mixed` + snow on ice 0.5 + salinity 0.98, P3 longwave,
        aerosol off) passes 17 / 19 P5 rows, like gate A and the question 25 record. It fails NH
        snow (recorded limitation) and cost (40.6 min/yr, busy machine).
      - Net TOA −0.83 W m⁻² against CERES +1.02 (gate A +4.45). Almost all of the −1.68 (maps) is
        the tropical SW CRE.
      - The T21 aquaplanet of question 10 on current code (P3 default longwave) warms from 285.9 to
        299.5 K in 10 years (+0.24 K/yr over years 5–10, net TOA +0.90 W m⁻²). On P4 code it held
        286.5 K (−0.004 K/yr). The Q28 longwave set adds 2.2 K. The change that warms it is not
        bisected.
    - **For a ruling:**
      - (i) Freeze path N's three settings as the Earth settings: as model defaults (with the P1–P3
        reruns and new regression references) or as Earth-case settings.
      - (ii) P3 criterion 4 on current code: (a) bisect the warming since 2026-11-18 (T21, 10 years
        per step, about 2 h each on 4 threads); (b) a 30-year run as for question 10, to see
        whether it settles; (c) record it, and recheck at the P6/P7 close.
      - (iii) The closing knob: `conv_max` (convective cover cap) against the tropical SW CRE. It
        reopens the P5 cloud set; at least 2 T42 gate-length runs (8–10 h busy) and a P4 / P5
        recheck. Not run.
      - The idle window for the cost row (ruling 7) is still the owner's to announce.
    - **Recommendation:**
      - (i) as Earth-case settings until (ii) is known;
      - (ii)(a), because an accepted criterion that no longer holds on current code is a
        regression to locate before anything is frozen as a default;
      - (iii) not before (ii).

30. **Freeze: path N or path L, as model defaults or as Earth-case settings** (2026-12-11; entry
    "Owner decision on question 29") — **answered 2026-12-11:** path N frozen, `ifs_mixed` as
    model default, salinity and snow on ice as Earth-case settings; worked in the entry "Owner decision
    on question 30"; follow-up question 31.
    - **Evidence:**
      - Step 1: the question 28 aquaplanet control is bitwise identical to the P4 row 4 run over
        years 0–10; closed as P4 row 4.
      - Path L T42 (`out/q29/t42/path_l`): 17 / 19 P5 rows, like gate A and path N; G 1.49; P 3.17;
        N − CERES +0.66 W m⁻² (path N −1.68), by compensation (clear OLR +6.58, clear SW −1.87).
      - Its tropical T − ERA5 is +3.2 / +7.0 K at 100 / 70 hPa (path N +0.4 / +2.8); 20 hPa is 5 K
        cooler globally. Its 2×CO₂ forcing is 3.29 against RRTMG 3.23 (with ozone), but none at
        60–90° (RRTMG 1.5).
      - Idle machine: path L 34.2 min/yr (cost row fails), radiation share 38.4 % (< 40 %); gate A
        28.8 min/yr, 31.5 %. Path N not measured idle (about 31.3 min/yr estimated).
    - **By the rule of question 29, step 4:** path L fails only the cost row on the idle machine, so
      both paths are proposed:
      - path N: `ifs_mixed`, snow on ice 0.5, salinity 0.98;
      - path L: path N + the question 28 longwave set + the MACv2 aerosol.
    - **For a ruling:**
      - (i) path N or path L;
      - (ii) as model defaults (P1–P3 reruns, regression references, the P3 calibration report:
        about 1 day of runs, the 15 h test world the longest) or as Earth-case settings (no reruns;
        the Codron and test-world reruns of P6a keep their current settings, the Earth slab takes
        the frozen set);
      - (iii) whether P4 row 4 (400 / 800 ppm) and the P2 bistability retest are re-recorded with
        the frozen set (about 21 h and 5 h, in parallel). Not run.
    - **Recommendation** (the choice is the owner's under the rule):
      - (ii) as Earth-case settings;
      - (i) path N. Path L's closer net TOA comes from compensating clear-sky errors, it has no
        2×CO₂ forcing poleward of 60°, and it costs 18 % more per step. Path N keeps the accepted P3
        longwave and the smaller tropopause bias. Before freezing, measure path N on the idle
        machine (about 20 min): its busy-ratio estimate, 31.3 min/yr, is above the 30 min/yr row.

31. **P6a: the Codron peak fails by more with the frozen settings** (2026-12-12; entry "Owner
    decision on question 30", step 4). Follows question 19.
    - **Evidence:**
      - Ekman run at equilibrium: +1.75 / −1.66 PW (−44 % / −45 %; before −35 % / −33 %; limit
        ±30 %). The other three P6a rows pass.
      - The aquaplanet is 3.7 K cooler at the equator than before and closer to the paper, and the
        peak is weaker. Cooler water explains about 11 % of the loss, weaker mass transport 7–12 %.
      - The aquaplanet is still ice-free and 5 K warmer at the equator than the paper's (inert run).
      - Earth's trades are not weak against NCEP (question 19, step 1c, gate A before this freeze).
      - The Earth slab passes: 288.13 K.
    - **Options:**
      - (a) Record the row as a limitation of the atmosphere on this aquaplanet, and close P6a with
        it. The scheme itself is tested by conservation, the peak latitude and the equatorial
        minimum. The coupled Earth of P6b then tests the transport where the trades are realistic.
      - (b) Test the scheme apart from the atmosphere: drive it offline with the paper's wind stress
        and SST, and compare the transport. Needs the stress from the paper's figures (to be read).
        About a day of work, no long run. It would show whether the scheme or the trades fall short.
      - (c) Vary settings the paper does not state (diurnal cycle, perpetual equinox): about 25 years
        per run, 8–14 h on 2 threads. Choosing the setting that fits would come close to tuning on a
        benchmark.
    - **Recommendation:** (b), then (a) if the scheme reproduces the paper offline. The earlier
      diagnosis (weak trades) is an inference, and this round removed one of its supports.
    - **Update 2026-12-12, after the second decision** (entry "Owner decision on question 31, second part"):
      - Option (b) is done as far as it can be: the scheme equals the paper's equations to 7e-15. The paper does
        not give its stress, so the rule with the paper's stress is withdrawn as not testable.
      - With the corrected return flow the peak is +1.84 / −1.72 PW (−41 / −43 %): still fails. The other three
        rows pass.
      - **Proposal: record as not met and close P6a** (standing rule 1). Waiting for the ruling.
      - Also for a ruling: forward-backward gravity with sub-steps in the P6b layer, instead of the semi-implicit
        step of SPEC.md §9.4.8.
      - The regress bases are signed off and the numerics choices are deferred to the opening of P7.
    - **Owner (2026-12-12, decision on question 32): P6a is closed**, the peak row recorded as not met, the
      criterion unchanged; the layer's explicit time step accepted with a condition; go-ahead for the rest of P6b.
    - Asked before the decision: sign-off of the regress bases at the freeze commit fa6b91a (they replace the
      three sed patches; entry of 2026-12-12, review of PR #23); whether any physics or numerics choice
      of the ruling 7 list should become a default.

Closed: 1 License — MIT. 3 f32 HS asymmetry — accepted as recorded (2026-11-18). 5 Courant
trigger — replaced (2026-11-18). 6 APE westerlies — known limitation (2026-11-23). 7 P2 bistability — both branches hold at 1361 W m⁻² from a proper cold start (2026-11-24); sweep (record) once the knobs are frozen. 8 P2 G, sea ice
— restated, met (2026-11-18). 9 P3 ranges — vs RRTMG, met (2026-11-18). 10 P3 drift — closed
(2026-11-23). 11 CO₂ term — forcing error accepted, band off (2026-11-22). 12 Equilibrium test —
10-year version, ±0.3 W m⁻² (2026-11-21). 14 Decisions of 2026-11-23 — record, history file. 15 T21 shape row — option (a) with a
control gate (2026-12-04); both gates pass (2026-12-05). 16 P7 numerical safety — adopted as the first item of P7 (2026-12-05). 18 P5 NH snow row — recorded limitation, record complete (2026-12-05). 17 P2 slab50 equilibrium — closed as recorded, rows pass (2026-12-06).
