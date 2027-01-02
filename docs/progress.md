# Progress log

## READ THIS FIRST — where the project stands (1 January 2027)

One general climate model that fits the Earth well and can be trusted for other planets. The plan is `SPEC.md`; the standing owner
rules are in [owner-rules.md](owner-rules.md). Dates below are the day a fact was written down.

**Milestones.** P0–P6 are closed or accepted (P6 on 2026-12-15, with four rows recorded as not met; questions 39 and 40,
[P6.md](progress/P6.md)). **P7 (planet tests) is the lowest open one:** item 2 is met; items 1 (fast planet), 7 and 9 and the
planet Ben 1 are not met; items 4 and 6 are held by a fault of the longwave (31 Dec). P8 cannot be accepted before P7. The plants
(PV, steps 8 to 10) wait for the tuned Earth. The viewer (P9) and the world generator (P10) run beside the physics. P11 needs the
owner's go-ahead.

**Order of work** (owner, 24 Dec): repair first, then ONE tuning of the Earth, then the planets. The model stays one for all
planets; the Earth is no special case.

**Running or waiting (1 Jan).** What changes daily is in the coordinator's `STATUS.md`, in the folder `tcm-mail` beside the
repository's folders, not in git.

| line of work | state | branch |
|---|---|---|
| Tuning of the Earth | no better set of constants found: x787 won round 1, but its gain wasn't confirmed in years 4 to 6 (1 Jan). By the owner's word the search ends and today's constants stay (458). Running: a second look at the 12 h smoothing with them, T42 only (457) | `tuning-rounds` |
| P7 item 1 | our case had a constant ten times too large; it is corrected, both cases are to be judged with it (425). Read once with the right one, as information: it was the main cause; the night minimum stays too cold (234 K; the criterion needs 237, the paper has about 240). Judged between 8 and 13 January (443) | `item1-search` |
| Planet tests at T21 | running since 1 January, 19:25, with today's constants and 2.4 h; judged are Hab 1, Ben 1 and both runs of item 5, the rest is information (459) | `planet-tests-january` |
| A place under the star | viewer page for a locked world with land (460), #212; turning the world is step 2 | `star-overhead` |
| Our own radiation table | ended on 31 December by its own rule: over the moist Earth a little too much heat at the ground (449). [Result](plans/longwave-table-result.md); what the unshrunk table would cost: [paper](plans/longwave-unshrunk-cost.md). A side piece (454) and a paper test of published vapour tables (456) ended too. Nothing is built before 20 January | `longwave-table-design` |
| World generator (P10) | `--fine` has the new plains and coasts, recorded as not passed, off by default (435, 446). The pass rule for the land's height is in force, its limits measured on forty worlds (#209). First plate change planned: fourteen plates instead of seven; the forty worlds judge both changes together (451); the shelf comes with the plate rules (437) | `plate-sea-floor-plan` |
| Plants (PV) | a given plant cover can be held; steps 8 to 10 wait for the tuning | in main |

**The owner's to decide (1 Jan):** the reading rule in SPEC.md §10 item 1; sediment as a third change of the plate rules (437);
the smoothing at T42, once the 12 h look is read (457).

**Known faults, not repaired (31 Dec).** Longwave: no ozone heating to speak of (295), wrong below 348 ppm CO₂ (394). The Earth
with a free ocean is about 5 K too warm, accepted by the owner. With today's constants the driest land is slightly too humid on
rainless days (0.3518, limit 0.3509). Item 1's night minimum is 234 K with the right constant, 3 K below
what the criterion needs and about 6 K below the paper (443); in item 7 the poles are warmer than the equator from 42° of tilt on
(168). Convection acts in single steps (285, 287, 320), and two switches stop it, neither as its source recommends (289). No
single exchange law gives the right heat to the ground at night both on the locked planet and on Earth (234). The air over the
Southern Ocean is too warm near the water. Land evaporates too much. Generated land stands too high. A fresh start books the first
step's rain one and a half times (434).

**Do not start or merge without the owner:** #65 (clouds with their own water) and #184 (draft).

**How this file works**
- Here: this page, the open questions, the milestones, and the entries still open. An entry stays while its title names an open
  question or a branch that is not in main, or while it is the newest one of a running line.
- [progress/index.md](progress/index.md) finds every question by number and every entry by title. Finished entries lie unchanged
  in [progress/](progress/), one file per milestone or line of work. This page as it was until 31 December:
  [read-this-first-until-2026-12-31.md](progress/read-this-first-until-2026-12-31.md).
- New entries go to the end of this file. If it conflicts when main is merged into a branch, `scripts/progress_port` puts the
  branch's own entries there and prints what must be placed by hand.

## Index of open questions

Full texts:
"Open questions for the owner" below, or at the place that [progress/index.md](progress/index.md) names (it has all numbers).

| no. | state | subject |
|---|---|---|
| 2 | open | station time series and a procedural-terrain milestone (owner 2026-11-23: no decision now) |
| 13 | open | tropical cloud response, low-cloud excess, cloud shape (all parts ruled, never closed by the owner) |
| 23 | open | P9: the monsoon mark waits for its paper (Wang & Ding 2008); P/PET is built |
| 118 | open | P8: which temperature mean the downscaling keeps; ruled when P8 is taken up |
| 124 | open | P8: the Holdridge chart's numbers, paper needed |
| 125 | open | P8: Whittaker polygons from a second-hand digitisation; ruled when P8 is taken up |
| 126 | open | P8: tolerance of "at the cap" for `glacier`; ruled when P8 is taken up |
| 127 | open | P8 rivers: routing misses Congo and Lena; needs the owner |
| 168 | open | P7 item 7: (a) cause of the warm poles, open; (b) ice in the balance, decided 28 Dec |
| 181 | open | PV: snow-covered forest too dark; form chosen (sky view), not built, needs a sourced value |
| 182 | open | PV: glacier criterion never fires on a cold start |
| 192 | open | P8: station rain is a sampled rate, for information |
| 198 | open | temperature below ground and near-surface lapse rate, for information |
| 235 | open | item 7: clouds' longwave contrast, cause or consequence; neither step started |
| 248 | open | least roughness for the wind's push is an Earth length; for the owner, later |
| 249 | open | too little heat from the sea in light wind |
| 253 | open | lysimeter files: contact with the authors is the owner's |
| 265 | open | the land's roughness on bare ground; with the vegetation work |
| 273 | open | `cre_split` off in long coupled runs: not decided |
| 277 | open | radiation interval: waits for a timing on a quiet machine |
| 285 | open | does the physics converge with the time step; a third step length is not decided |
| 287 | open | convective cloud is made from the rain of a single step |
| 295 | known fault | ozone heating of the high air too weak |
| 315 | known fault | the land's skin swings at long time steps |
| 320 | known fault | search for the cloud top stops too early |
| 434 | closed | first step's rain: half of a first rain that is a shock is booked too much, once per fresh start; no mend (advisor, 2 Jan), known fault |
| 461 | known fault | a coarse map is shared out to the model's cells by whole pixels; small for Earth |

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
| P7 Exoplanet gates | first scouting item: two of three humidity aborts traced to the longwave at low CO₂ and fixed (2026-12-14); the third (Linsenmeier, obliquity 90°) is the dilute envelope at a 328 K summer pole, question 42 (2026-12-15); question 39 sized offline: neither red-star suspect explains the albedo or the heating aloft (2026-12-15); separate near-IR cloud bands behind a key (off), Hab 1 and Yang rerun with both keys, Earth with the keys fails 3 P5 energy rows (2026-12-16, questions 48–51); `[star] spectrum` built (off), the Sun with TSIS-1 HSRS fails the surface row by 0.03, part A stopped (2026-12-16, question 53); shortwave cost cut about 30 % with both keys, bitwise (question 55); **item 7 (obliquity) NOT MET 2026-12-22**: sign change at 45.7° against 54 ± 6°, three of five cases not equilibrated; the 90° case now completes (question 168) |
| PV Vegetation–climate feedback (new 2026-12-07, between P7 and P8) | 2026-12-13 (branch `pv-vegetation`): item 1 (single-column tests) passes, item 2 (`mode = "off"` bitwise) regress PASS; no 3-D coupling yet. **To do in item 3:** the climate accumulator into the restart file; the seasonal tree form decided (question 37, ruling 7); the Earth land-mean bucket of 150 kg m⁻² checked on the Earth map; vegetation roughness must be combined with `land_z0` before terrain roughness is ever non-zero (owner, 2026-12-15, ruling 6); season-aware tree form `gdd_a11` column stage built behind `tree_form` (default `brovkin1997`, 2026-12-16); **3-D coupling built 2026-12-18** (branch `pv-3d`, guide steps 1–6): accumulator in the restart, hook after the surface physics, start modes, `init_at_restart`, output fields; regress PASS; Ramankutty & Foley map at T21/T42 (class areas within 2 %); first Earth T21 year run (checkpoint 1: closure +0.111 W m⁻², −2.0e-5 mm/day); question 130 ruled; the T21 trial (2 threads) running; T42 acceptance segments 1–3 run (21.1 h); **step 7 scored 2026-12-21: 60.70 % at day 3652.5 (target 60 %), not converged by the rule**; **jumps 5 and 6: 60.17, 61.43 %, map row MET by the rule of question 183 (2026-12-22)**, almost no desert (0.9 % against 11.7 %); steps 8–10 open |
| P8 Local statistics, downscaling, biomes, exports | **not acceptable**: three failed P7 benchmarks (owner ruling 3, 2026-12-20). Tools steps 1–8 built (#94, #96, #98, #101, #104, #105 and on); step 9 recorded on the gate Earth year 2026-12-20: wind95 MET 13/17, DTR NOT MET 4/17, rain rows NOT MET (2 of 17 scorable); mountain boxes: sign 4/4, correlation NOT MET 1/4 (questions 129, 190 closed; 193, 194 open) |
| P9 Viewer | **V0 done 2026-12-07** (branch `p9-v0-explorer`, stacked on `explorer`): Explorer and Expert modes, timeline, 7 maps, climate chart, playback of saved runs. **V1 mostly done 2026-12-07** (branch `p9-v1-weather`, stacked on V0): weather stream (bitwise neutral), winds with isobars, ocean drift, heat transport, meteogram; P/PET and the monsoon annotation wait for papers (question 23). Screenshots `docs/figures/P9/` for the owner |
| P10 World generator | spec accepted 2026-12-07 (SPEC.md P10); **stages revised 2026-12-13** (plate history in place of the snapshot G1, import first; `docs/plans/p10-tectonic-history.md`, accepted by the owner's merge of PR #29 on 2026-12-15, which went into `p6b-q35`; brought to main by the review-fixes PR); G1–G3 run in parallel with the physics; **G3a (import) built 2026-12-16** (branch `p10-g3a-import`): rows 7 and 6 (ETOPO part) met bitwise; G1a not started; **G1a built 2026-12-16** (branch `p10-g1a`): rows 8, 9, 12 met, row 11 not met (question 52); import record waits for the heightmap; **plates design built 2026-12-17** (worktree `tcm-wt-plates`): #61, #62 merged (rows 2, 8, 9, 11, 12); PR C #64 (collisions, belts, joins, decay; row 10; questions 101, 102 ruled); PR D (`toyclim world generate --seed N`, short form: three worlds meet row 2, one ran 1 year at T21 without abort); PR E1 #68 merged (joining rules of 2026-12-17, row 9 by three cover checks, question 103); **PR E2 (rifting, motions) 2026-12-17**: acceptance on ten unseen seeds passes (rows 2, 8, 9, 10, 11, 12), questions 104 and 105 closed, #76 merged; **PR F1 (crust budget: margins, arcs, rest thickness, pit check) 2026-12-17**: acceptance passes on ten seeds, question 106 closed; **question 107 ruled 2026-12-17, built 2026-12-18**: #80 (constant water), #81 (7 plates, joins keep the clock, accreted arcs, stretched margins), PR 3 (hotspots), each acceptance on ten seeds passes; CHECKPOINT, questions 109 (sourced start, default length) and 110 (stretching width); **109 and 110 ruled and built 2026-12-18 (branch `p10-start`, not pushed): stopped on row 9 (seed 305), questions 112, 113, 115; **112 and 113 ruled and built 2026-12-18: acceptance passes on ten seeds (whole cells, held volume, basins)**; **held crust pooled per coast 2026-12-18 (branch `p10-coast-pool`): held 0.2–0.6 % of the start; stopped on row 9 (seed 310, a cell without crust at 412.5 Myr), passes with the cover rule (a world cell goes to the lowest-ψ piece with crust near it); question 135 closed**; **question 115 (b), the collapsing transform, built 2026-12-19 (branch `p10-transform-collapse`): acceptance passes; ocean older than 200 Myr 0.33 → 0.28 at 500 Myr; question 170 (option (c))**; missing fine relief, erosion; **G3b PR 1 (PNG, GeoTIFF input) 2026-12-18** (branch `p10-g3b-image`): row 7 bitwise for PNG and GeoTIFF; **PR 2 (alternative Earths)** (branch `p10-g3b-earth`): row 6 (ETOPO part) bitwise, remake byte-identical, three example worlds run 30 days at T21; CHECKPOINT; question 131 ruled and closed; **PR 3 (painted worlds) 2026-12-18** (branch `p10-g3b-paint`): row 6 (painted part) met (no pixel beyond one fine pixel of the painted coast), two painted worlds run 30 days at T21; two design notes; CHECKPOINT; **G2 (2026-12-18, branch `p10-g2`): design at its checkpoint (question 120); step a, the raster that keeps every cell's mean, built**; **question 120 ruled 2026-12-18; step b built (fractal detail matching Earth's spectrum and amplitude); the grid is visible (question 123); **step c built 2026-12-18, K fitted on Earth; CHECKPOINT: questions 123 and 132 (no plains)**; **second pass, part 1 (question 200 ruled 2026-12-18): step a keeps rule cell, per-cell constant removed, grid test NOT MET (continental margins); coasts finer than the cells built 2026-12-19 (question 201 ruled): margin ratios near ETOPO's, all edges NOT MET, off by default until seen; speckle (question 202); review fixes 2026-12-20 (cap a strict bound, re-level after undo, refit A 0.85 → 0.90; global volume hold kept, question 203); **question 203 (c) measured 2026-12-21 (branch `p10-q203c`): all widths eligible, rule proposes W 3; ruled: (a) stays, (c) kept off, question 204 closed**)** |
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

## 2026-12-21 — PV step 7: the T42 map after jump 4 (day 3652.5) scored; convergence; question 181 design note (branch `pv-3d`, worktree `tcm-wt-veg`)

Coordinator's order of 2026-12-21. Read: `CLAUDE.md`, `docs/owner-rules.md`, the guide `docs/plans/guides/vegetation-3d.md`
(all), `docs/pv-vegetation-design.md`, this file's "READ THIS FIRST", the PV entries from 2026-12-18 on (with rulings R8–R12
and the R8 correction) and the owner rulings of 2026-12-20, handover 2026-12-18 §1, §3.5, §7. **Analysis of saved output
only: no run, no model code, no default, criterion, threshold or SPEC.md changed, nothing tuned.** `out/pv/` read only.
Python niced, ≤ 2 threads. New: figure `docs/figures/PV/t42_acceptance_jump4.png`, design note
`docs/plans/q181-snow-masking-note.md`; the CLM5 technical note in `/home/blue-whale/Projects/ToyClimateModel/out/papers/clm50_tech_note.pdf`.
Not recorded before: segment 2 (jumps 2–3) and segment 3 (jump 4); both are below.

### The segments (measured, `run_health.json` and the logs)
All three are from `out/pv/toyclim_10a` (10a500a: vegetation on the frozen Earth's physics e1153d6; ruling R12), default
`tree_form = "brovkin1997"`, 4 threads, prescribed OISST.

| segment | days | wall | energy / water closure (atm.) | spectral Courant max | steps above 0.8 / 1.0 |
|---|---|---|---|---|---|
| s1 `out/pv/t42_acc_s1` | 0 → 1461 | 8.15 h | −0.012 W m⁻² / −4.3e-6 mm/day | 0.767 | 0 / 0 |
| s2 `out/pv/t42_acc_s2` | 1461 → 2922 | 29 473 s = 8.19 h | −0.021 / +2.0e-6 | 0.777 (day 2599) | 0 / 0 |
| s3 `out/pv/t42_acc_s3` | 2922 → 3652.5 | 17 140 s = 4.76 h | −0.022 / +1.6e-6 | 0.765 (day 3104) | 0 / 0 |

s2's log ends "done: 1461.00 model days in 29472.53 s wall" (2026-12-20 22:33 local), s3's "done: 730.50 model days in
17139.92 s wall" (2026-12-21 03:21 local). T42 time used: 8.15 + 8.19 + 4.76 = **21.1 h of the 24 h** (ruling 2 of
2026-12-19).

### Step 7: score per jump (measured; `tools/veg_compare.py` rules and masks, T42 reference)
Scored on the snapshot that holds each jump's fractions (the fractions are fixed between jumps; checked: the snapshot
after a jump equals the next segment's first one bit for bit, and the one before differs). Weights cell area × land
fraction (trap T6). Agreement with ice left out is the judged number (question 130 (b)); the class thresholds f ≥ 0.5
forest, v < 0.2 desert are those fixed before any map. Changes are max(|Δf|, |Δv|) per land point, as the model records
them (recomputed from the snapshots: equal).

| state | day | largest | 95th pct | land mean | class change (all land / compared land) | agreement (judged) | with ice | open shrubland as desert | Claussen grouping (reported only) | capacity (kg m⁻²) |
|---|---|---|---|---|---|---|---|---|---|---|
| diagnosed start | 730.5 | – | – | – | – | 60.01 % | 53.75 | 53.71 | 64.78 | 205.2 |
| jump 1 | 1461 | 1.000 | 0.980 | 0.164 | 16.2 / 8.0 % | 59.81 % | 62.37 | 53.37 | 65.86 | 202.7 |
| jump 2 | 2191.5 | 1.000 | 0.264 | 0.063 | 5.4 / 6.0 % | 61.84 % | 64.20 | 55.37 | 67.84 | 201.2 |
| jump 3 | 2922 | 1.000 | 0.269 | 0.058 | 5.1 / 5.7 % | 60.10 % | 62.67 | 53.28 | 66.82 | 202.4 |
| **jump 4** | **3652.5** | **1.000** | **0.2205** | **0.0494** | 5.0 / 5.5 % | **60.70 %** | 63.21 | 53.99 | 68.60 | 202.2 |

Land means of f and v after jumps 1–4: 0.589 / 0.876, 0.584 / 0.856, 0.589 / 0.871, 0.592 / 0.861.

**Where the largest change sits.** On the compared land (reference class 1–14, ice left out) the largest change is
0.78, 0.86, 0.60 at jumps 2, 3, 4 (95th pct 0.281, 0.278, 0.229; mean 0.070, 0.064, 0.054). The changes of 1.0 are in
land the score leaves out: at jump 4 three cells, all Antarctic (65.6°S 124°E and 141°E, land fractions 0.10 and 0.08;
79.5°S 304°E, land 0.40); at jump 3 one cell of Greenland (73.9°N 309°E) and one Antarctic; at jump 2 four Antarctic
coast cells. Change > 0.5 covers 9.9, 1.5, 1.2, 0.24 % of land at jumps 1–4. Land north of 60°S at jump 4: largest 0.60.
Classes the same after jumps 2, 3 and 4: 91.6 % of land (90.8 % of compared land); the agreement on those stable
compared cells is 62.2 %. Class back to its jump-2 value after a different one at jump 3: 1.8 % of land. v changed by
more than 0.3 in jumps 3 and 4 with opposite signs on 11 cells (0.60 % of land), 10 of them on the Sahara's edge and in
Arabia at 21–35°N (e.g. 26.5°N 11°E: v 0.24 → 0.67 → 0.24), one at 23.7°S 290°E (Atacama/Altiplano); all are reference
desert. An oscillation of this size is the guide's "oscillation between two states" (§6); it is recorded, nothing is
changed (relaxation stays 1.0).

**Jump 4 in detail (the judged map).** 3 × 3 table, rows reference, columns model, % of compared land:

| | model forest | model grass | model desert |
|---|---|---|---|
| reference forest (44.2 %) | 42.6 | 1.6 | 0.0 |
| reference grass (44.1 %) | 27.9 | 16.2 | 0.0 |
| reference desert (11.7 %) | 0.7 | 9.0 | 1.9 |

Model shares forest / grass / desert 71.3 / 26.8 / 2.0 % against 44.2 / 44.1 / 11.7 %. By continent (agreement, share of
compared land): Africa 43.3 % (25.7), Asia 63.3 % (30.3), Australia 75.2 % (5.9), Europe 81.6 % (6.8), North America
67.3 % (16.3), South America 61.1 % (13.7). By latitude: south of 30°S 45.5 %, 30–10°S 58.5 %, 10°S–10°N 65.3 %, 10–30°N
53.0 %, 30–50°N 53.1 %, 50–90°N 76.2 %. Reference desert cells in the Sahara box (15–32°N, 20°W–40°E): model grass 72 %,
desert 28 %, forest 0. Land-mean bucket capacity **202.2 kg m⁻²** against the fixed 150 (design note §9 point 5; no
scale factor). South of 60°S the model has 98.4 % desert (bare), 1.5 % forest. Greenland's interior (68–77°N, 28–53°W) is
desert (bare), out of the score.
**T21 beside it** (the guide asks for it): only the T21 trial exists, two jumps, unscored: 61.7 % at its jump 2 (entry
2026-12-19); T42 at jump 2 61.84 %. No T21 run to day 3652.5 was made (no runs in this order).

**Figure** `docs/figures/PV/t42_acceptance_jump4.png` (opened): top left the model's classes after jump 4, top right
Ramankutty & Foley (accepted table, savanna as grass; Greenland and Antarctica white, left out), bottom left agree
(blue) / differ (red), bottom right the class changes of jump 4 (orange) and the 11 oscillating cells (purple). The
model has forest over the whole boreal belt up to the Arctic coast of Canada and Siberia, over the eastern US and the
prairies, Europe, the central-Asian steppe's northern part, southern China, the Amazon, the Congo and South-East Asia;
grass over the Sahara and Sahel, Arabia, central Asia, the south-western US and Mexico, the Kalahari, much of
Australia and Patagonia; desert only in a patch of the central Sahara (about 20–30°N, 0–20°E), a few cells in Arabia,
the interior of Greenland and Antarctica. The red areas are the tundra and prairie/steppe belts (reference grass, model
forest), the Sahara and Arabia (reference desert, model grass), the cerrado and the African savanna (reference grass,
model forest), and inland Australia's edges. The class changes of jump 4 are scattered single cells on the Sahara's
northern edge, in Arabia, the Sahel, southern Africa, Australia and along the Arctic coast. The title says "equilibrium
of the asynchronous coupling, not a transient; NOT converged by the rule".

### Convergence by the guide's condition (measured)
- The module's rule: a jump with the largest change over land below `tolerance` (0.01) ends the iteration as converged
  (`crates/toyclim-core/src/primitive/vegetation.rs:184`, `if step.largest < self.settings.tolerance`).
- The guide, trap T1 (`docs/plans/guides/vegetation-3d.md:110-114`): "It asks that the *largest* change over *all* land
  points be below 0.01 … Measure it: print largest, 95th percentile and land-area mean. If the mean settles while the
  largest does not, report "not converged by the rule" with these numbers and propose an area-mean rule, or more years
  per climatology, to the owner. Do not loosen the tolerance yourself."
- **Not converged by the rule:** largest 1.0 at every jump (0.60 on compared land at jump 4), 60–100 × the tolerance.
- **The mean is settling, slowly:** 0.164 → 0.063 → 0.058 → 0.049 (−9 % and −14 % per jump after jump 2); 95th pct
  0.98 → 0.26 → 0.27 → 0.22; the class change per jump stays at 5.0–5.4 % of land. So the guide's case applies: what
  it prescribes next is a **proposal to the owner** (question 183), not a run. Not started; no tolerance touched.

### Energy shift beside the map (ruling 7 of 2026-12-20; not a criterion)
Global net TOA from the cumulative column of `diagnostics.csv` (divided by 4πa²), prescribed SST: bare years 0–720
**+2.07 W m⁻²**; vegetated 720–1440 +5.25, 1461–2190 +5.22, 2190–2922 +5.13, 2922–3652.5 +5.39; days 1461–3652.5
**+5.25** against the vegetation-off gate run of x81, years 2–6, **+2.72** (entry of 2026-12-20). The shift, about
+2.5 W m⁻² against the gate and +3.2 against the bare years, stays the size measured after jump 1; precipitation 3.36
(bare) → 3.42–3.44 mm/day. The split (snow-free land darker about two thirds, snow masking one third) is that of the
2026-12-20 entry; not recomputed for jump 4.

### Question 181: design note (step 3)
`docs/plans/q181-snow-masking-note.md`. Sources: **the CLM5 technical note opened** (two-stream canopy over a snowy
ground, eqs. 3.1–3.7, 3.58–3.59, pp. 25–29; canopy interception and the snow-covered canopy fraction, eqs. 7.5,
7.13–7.16, 7.25, pp. 79–80; burial, eqs. 2.1–2.2, p. 17; ground snow cover, eqs. 8.1–8.3, pp. 93–95; transcribed with
printed page numbers). **Essery (2013) and Roesch et al. (2001) could not be opened** (Wiley 403, CORE 403, Edinburgh
portal 403; Springer browser challenge). The missing term is identified as the ground's snow seen through the canopy
(the transmission e^{−K(L+S)} over a ground albedo blended by the ground's snow fraction). Three options are listed;
the reduced closed form (C) has no opened source and is not proposed. **One-general-model check: passes** for options A
and B on condition that L + S and tree heights are per-type constants or the model's own state (never the MODIS LAI or
ICESat maps CLM uses), no MODIS-fitted soil colour, and σ_topo from the planet's own heightmap; Earth-fitted constants
are used unchanged on every planet; fitting anything to MODIS snowy-forest albedo is Earth tuning (owner, Earth frozen).
Missing: a sourced constant L + S for a tree type; the two-stream coefficients (eqs. 3.23–3.57) not transcribed. No code.

### For the owner (question 183)
- **Step 7 (target ≥ 60 % of land): proposed MET**, on the map the ruling on question 180 named as the judged one: day
  3652.5, **60.70 %**, labelled "not converged by the rule". Evidence and caveats: the four jumps scored 59.81, 61.84,
  60.10, 60.70 %, so the margin (0.70 points) is smaller than the jump-to-jump spread (2.0 points), and 5 % of land
  still changes class per jump; the map is warm- and wet-side (forest 71 % against 44 %; Africa 43 %), causes recorded
  on 2026-12-19 (the model's rain over the Sahara 3× observed) and in trap T3. Because the score is above the target,
  the guide's diagnostic round for a map below 60 % (observed climate into f*, v*, guide §6) was not made.
- **Convergence: not converged by the rule** (above). The guide's next step is a proposal, with these numbers: (a) an
  area-mean stopping rule (a threshold the owner fixes before any further jump), (b) more years per climatology (to be
  set before a run; the effect on the jump-to-jump noise is expected, not measured), or (c) more jumps under the present
  rule (about 4.1–4.8 h per jump at 4 threads; question 180 (b)). Any of them needs a run and the owner.

### Not done
- Ruling 7's check of the model's snow-free broadband albedo per class against an openly readable MODIS table by land
  cover: not done in this order; the source it needs is a MODIS albedo table by IGBP class (Gao et al. 2005,
  doi:10.1029/2004JD005190, Wiley 403 on 2026-12-20).
- The diagnostic round with the observed climate (the guide's §6 row "map below 60 %"): not triggered.
- T21 to day 3652.5; steps 8–10; the `gdd_a11` T42 run (owner).
- Essery (2013) and Roesch et al. (2001) unread.

## 2026-12-21 (3) — PV: question 181 note from Essery (2013) and Roesch et al. (2001); ruling 7's snow-free albedo check against Gao et al. (2005) (branch `pv-3d`, worktree `tcm-wt-veg`)

Coordinator's order of 2026-12-21. Read: `CLAUDE.md`, `docs/owner-rules.md`, handover 2026-12-18 §1 and §7, the q181
note, question 181, ruling 7 of 2026-12-20 and the PV entries of 2026-12-20 and 2026-12-21. **Analysis and design only:
no run, no model code, no default, criterion or SPEC.md changed, nothing tuned.** `out/pv/` only read; the segment-4
launcher (PID 4140637) not touched. Python niced, one thread. New: `tools/veg_snowfree_albedo.py` (reads saved output);
the note `docs/plans/q181-snow-masking-note.md` extended (§2, §3A–3C, §4–§7).

### The papers (identity checked on the title pages)
- `out/papers/essery2013.pdf`: Essery, "Large-scale simulations of snow albedo masking by forests", GRL 40, 5521–5525,
  doi:10.1002/grl.51008 (p. 5521). Read in full.
- `out/papers/roesch2001.pdf`: Roesch, Wild, Gilgen & Ohmura, "A new snow cover fraction parametrization for the ECHAM4
  GCM", Clim. Dyn. (2001) 17: 933–946 (p. 933; the DOI is not printed on the pages). Read pp. 933–941, 944–945.
- `out/papers/gao2005.pdf`: Gao, Schaaf, Strahler, Roesch, Lucht & Dickinson, "MODIS bidirectional reflectance
  distribution function and albedo Climate Modeling Grid products and the variability of albedo for major global
  vegetation types", JGR 110, D01104, doi:10.1029/2004JD005190 (p. 1 of 13). Tables 1 (p. 7) and 2 (p. 11) and ¶12–16.
All three are the papers named; no stop condition met.

### Question 181 (design note; nothing built)
Transcribed with equation and page: Essery eqs. (1)–(3), Table 1 (fitted α₀, α_s per PFT), Table 2 (skill of the three
methods); Roesch eqs. 1–4 and Table 1 (ECHAM4 before), 6–7 (SCF, a = 100 m⁻¹, b = 0.95, σ_z), 8–16 (CLASS sky view
SVF = e^{−0.5 LAI} / e^{−1.5 LAI}, α_for = SVF α_g + (1 − SVF) α_c, α_sc = 0.20, S_nc,max = 0.2 mm × LAI, interception
store with C₁ = −270.15 K, C₂ = 1.87e5 K s, C₃ = 1.56e5 m, grid-box eq. 16); Gao Table 1 snow-covered maxima (forests
0.23–0.37 shortwave, grassland 0.70–0.73).
**The missing term now has a sourced closed form** (the old note's option C had none): Roesch's eq. 9 / Essery's eq. 2.

Ranked (evidence in note §6):
1. **G, gap fraction / sky view** (Roesch eqs. 8–10, 16; Essery eq. 2), canopy snow off (f_c = 0): unfitted, bias 0.02,
   RMS 0.07, r 0.88 against MODIS (Essery Table 2, p. 5523), close to the fitted eq. 1 (0.004 / 0.05 / 0.92) and the
   two-stream (0.03 / 0.07 / 0.89); no new state; two bands kept.
2. **A, CLM two-stream:** same skill in Essery's test, much more code, coefficients not transcribed.
3. **I, interception store:** add-on; f_c = 1 raises the bias (0.02 → 0.05, Essery p. 5523); new prognostic.
4. **F, Essery eq. 1 with fitted α_s per type:** a fit to Earth by construction, land-cover-dataset dependent,
   broadband only (needleleaf α_s = α₀ = 0.06).
5. **E4, ECHAM4 snow albedo by forest fraction** (the scheme Roesch replaced).
Roesch's SCF (eq. 6/7) is not a masking option: it would change the PV-off Earth's snow cover (default change, owner).

**Recommendation (for the owner, future, off by default):** G with f_c = 0, behind a vegetation key that is bitwise
neutral when off, after single-column tests. **Expected, not measured** (arithmetic, pure forest, deep dry snow):
visible 0.24–0.25 with k = 0.5 and LAI 3.0–3.1, but 0.06 with k = 1.5, LAI 3.1 and 0.32 with k = 1.5, LAI 0.8: the
result is set by k·LAI, for which no generic sourced value exists for the model's single tree type.

**One-general-model check (note §5):** no option needs an Earth-only input. Every input is the model's own state (f, S,
T_s, snowfall, wind, sun angle) or a per-type constant; σ_z (Roesch eq. 7, CLM 8.3) would come from the planet's own
heightmap (the model has no subgrid σ_z yet). The papers' *experiments* used Earth maps (IMS snow, Lawrence & Chase
LAI, MODIS land cover); a toy version takes none. **Fitting** k, LAI, α_s, a, b or S_c to MODIS snowy-forest albedo is
Earth tuning: owner, Earth frozen (rule 7; ruling 7 of 2026-12-20).

### Ruling 7's check: snow-free albedo per class against Gao et al. (2005) (measured on saved output)
Model (code): tree 0.05 / 0.23, grass 0.10 / 0.30 (`crates/toyclim-core/src/surface/vegetation/mod.rs:145-146`, BATS),
bare = PV-off land 0.15 / 0.30 (`surface/albedo.rs:47`, a knob; no `land_albedo` key in
`cases/bench/pv/t42_acceptance.toml`); broadband = 0.4882 × visible + 0.5118 × near-IR (`surface/albedo.rs:62`, 5772 K):
**tree 0.142, grass 0.202, bare / PV-off 0.227**. Saved T42 output, day 3652.5 (`out/pv/t42_acc_s3/fields/*_350640.npy`,
`tools/veg_snowfree_albedo.py`): cells of model class forest (f ≥ 0.5; mean f 0.74–0.92) 0.147–0.158 broadband by
latitude band, 0.151 overall (visible 0.058, near-IR 0.241); class grass 0.185–0.204, 0.196 overall; class desert 0.226.
Gao: white-sky, high-quality, 2001–2003, CMG cells ≥ 90 % one class; Table 2 = seasonal min–max of 20° band means.

**Class correspondence (mine):** model tree type ↔ IGBP 1–5 (forests); model grass ↔ IGBP 10 (grasslands; savannas
and croplands beside it); model bare ↔ no class in Gao's tables (IGBP 16, barren, is not listed), so not compared.

| IGBP class (Gao Table 2, p. 11) | band | Gao SW min–max | model pure type | model class cells | model − Gao |
|---|---|---|---|---|---|
| 1 evergreen needleleaf | 60–40°N | 0.081–0.097 | tree 0.142 | forest 0.151 | **+0.045 to +0.061** (pure) |
| 1 evergreen needleleaf | 40–20°N | 0.087–0.109 | 0.142 | 0.150 | +0.033 to +0.055 |
| 3 deciduous needleleaf | 60–40°N | 0.107–0.123 | 0.142 | 0.151 | +0.019 to +0.035 |
| 4 deciduous broadleaf | 60–40°N | 0.116–0.165 | 0.142 | 0.151 | within range |
| 4 deciduous broadleaf | 0–20°S | 0.109–0.134 | 0.142 | 0.153 | +0.008 to +0.033 |
| 5 mixed forest | 60–40°N | 0.103–0.142 | 0.142 | 0.151 | at the max |
| 5 mixed forest | 40–20°N | 0.089–0.114 | 0.142 | 0.150 | +0.028 to +0.053 |
| 2 evergreen broadleaf | 20°N–0 | 0.126–0.134 | 0.142 | 0.151 | +0.008 to +0.016 |
| 2 evergreen broadleaf | 0–20°S | 0.129–0.138 | 0.142 | 0.153 | +0.004 to +0.013 |
| 2 evergreen broadleaf | 20–40°S | 0.110–0.130 | 0.142 | 0.158 | +0.012 to +0.032 |
| 10 grasslands | 60–40°N | 0.161–0.202 | grass 0.202 | grass 0.187 | at the max |
| 10 grasslands | 40–20°N | 0.165–0.207 | 0.202 | 0.204 | within range |
| 10 grasslands | 20°N–0 | 0.248–0.327 | 0.202 | 0.197 | **−0.046 to −0.125** |
| 10 grasslands | 0–20°S | 0.159–0.209 | 0.202 | 0.185 | within range |
| 10 grasslands | 20–40°S | 0.164–0.198 | 0.202 | 0.189 | +0.004 to +0.038 |
| (PV-off land, every cell) | all | forests 0.081–0.165 | 0.227 | – | **+0.062 above the highest forest max** |

By band: model tree visible 0.05 against Gao forests 0.016–0.046 (above every forest class's maximum); near-IR 0.23
against evergreen needleleaf 0.129–0.173 (+0.06 to +0.10) and within the broadleaf and mixed ranges (0.138–0.290). Grass
visible 0.10 and near-IR 0.30 lie inside the grassland ranges (0.047–0.207, 0.230–0.446). Gao Table 1 (p. 7) means
agree: evergreen needleleaf 0.087–0.097 shortwave at 70–30°N.
**Reading (no change proposed):** the PV-off land (0.227) is brighter than every snow-free forest class in Gao, which
supports ruling 7's statement "too bright snow-free forest"; the model's tree type (0.142) sits inside the broadleaf and
mixed ranges and 0.03–0.06 above evergreen needleleaf; grass matches outside the tropics and is darker than tropical
grassland. Model mean cells are slightly brighter than the pure tree because 8–26 % of forest-class cells is grass.
Caveats: Gao's values are white-sky and seasonal min–max, the model's are angle-free constants; the reference cells are
≥ 90 % pure, the model's are mixed. No default is proposed to change; ruling 7 sets no criterion, so no MET / NOT MET.

### Coordinator ruling on question 181 and ruling 7's check (2026-12-21, on the owner's delegation)
1. Design chosen: option G, canopy snow off; I and A later add-ons only if G's residual needs them; F and E4 rejected.
2. Built after the PV verdict (jumps 5–6), own PR, key off by default and bitwise neutral when off, single-column tests
   first; switching on is an Earth-retune decision.
3. k·LAI needs a sourced, general value before any build (Verseghy 1991, Roesch & Roeckner 2006; choice labelled; never
   fitted to MODIS); without one, G stays a design.
4. Ruling 7's check closed as information; its three findings go to the Earth retune list, item 4 (land surface). No
   default changes.

### Measured / expected / not done
- **Measured:** the albedo table above (saved output and code constants); the three papers' identities; transcriptions.
- **Expected, not measured:** option G's pure-forest albedos (arithmetic); that G would close part of the gap to MODIS.
- **Not done:** CLM two-stream coefficients; a generic sourced LAI; bare land against a barren-class table (source
  needed: a MODIS snow-free albedo table that lists IGBP 16, barren — none opened); Roesch pp. 942–943, 946; no code,
  no test, no run.

## 2026-12-22 — Coordinator rulings at the handover: order of work, questions 150, 168 (a) and 170, vegetation steps paused, notes to #143 (branch `coord-rulings-2026-12-22`, docs only)

A new coordinating session took over at 10:31 (handover in `tcm-mail/done/20261222-1031-handover.md`; the previous coordinator rules no more).
The owner gave the word to start on 2026-12-22, with questions going to the advisor. No default, criterion, tuning or SPEC.md change here.

### Notes to the obliquity verdict (PR #143; the verdict NOT MET stands)
- **It repeats question 45.** Annual means at |φ| < 10° from the saved climatologies: 60° in the run of 2026-12-15 (`lin15_o60`, years 6–10) T_s 288.0 K,
  albedo 0.330, cloud 0.88; 60° on the default model (years 11–20) 285.6 K, 0.354, 0.85. 54° / 90°: 288.1 / 280.1 K, 0.332 / 0.335, 0.85 / 0.83.
  The paper's equator at 60° is about 300 K; the poles there agree (306.8 against about 308 K). Ice cover is 0 at 54, 60 and 90°.
  At 54°, not run by the paper, the poles absorb no more than the equator and emit 16 W m⁻² less, so the poles are not excluded there.
- **"45.7°" is the rule's straight line between 23.5° and 54°**; no run lies between them. More years cannot rescue it: with +16.15 K at 54°, a crossing at 48°
  needs −66 K at 23.5°, and that case has −43 K and is still warming.
- **"Fourth failure" is a count.** The ruling of 2026-12-20 counted items 1, 9 and Ben 1. Item 7's 90° case was NOT MET since 2026-12-15 (humidity abort) and
  was not in that count. The abort is gone; the item now fails on the sign change and on equilibrium.

### Rulings
1. **Question 170 stays closed as a known limitation; its "unverified lead" is answered from this log.** The generated worlds make 2.14 km² of sea floor per year and
   subduct 1.94 (worlds 1–10, 500 Myr, entry 2026-12-19 (8)). Earth, as quoted in the entry "2026-12-18 — P10 plates: question 107 answered": made 3.40 on all
   divergent boundaries, 3.01 on ridges (Bird 2003); subducted 2.89 (Clift et al. 2009) or 2.96 (Bird). So 63–71 % of Earth's production and 66–67 % of its subduction
   (corrected 2026-12-22: the first version compared subduction with the production figures). It is a likely contributor to the old floor, **not a shown cause**; nothing is built.
   Not recomputed from the histories here.
2. **Question 150: (a), leave it.** One factor cannot meet both medians (197 km for all storms, 303 km for strong ones), so option (b) would move the error to the weak
   storms, and it changes a calibration target after the result was seen. To be looked at again if Wang & Chavas (2023, doi:10.1175/JAS-D-23-0088.1) is read.
3. **Question 168 (a): a budget of longwave, cloud and heat transport on the saved obliquity runs**, read with question 45. Measurement only.
4. **Vegetation guide steps 8–10 are paused**; this replaces "steps 8–10 go next" of the entry "2026-12-22 — PV step 7". They would score a climate with about 1.5 times the
   observed rain at the stations. The map row stays MET. They resume after the owner's decision on an Earth tuning (question 146).
5. **Item 1's night side: heating budget by level.** The paper prints no such budget and no night-side surface flux, so the budget cannot be compared with it; only the
   temperatures can. Therefore the same budget is taken for the **fast case (fails) and the slow case (passes)**, the slow one as the control. Any new output is off by
   default and bitwise neutral. No status change follows from it.
6. **Rain over dry land: the cause is looked for in the saved gate year.** It prepares the owner's decision on a new Earth tuning. No run, no tuning, no fix.
7. **Order:** 3, 5 and 6 now; #135 is brought up to date after #143 and #144 are merged; the rotation sweep is judged by question 166's rule when both runs exist.
   No further scoring line opens before the owner's decision on an Earth tuning.
8. **Question numbers:** planets' block 160–169 is nearly full (169 left); planets take **230–239** next.

Check against handover 2026-12-18 section 1: no Earth-only input, no tuning, nothing fitted to a benchmark.

### Additions after the advisor's answer (2026-12-22, 11:05; before any result of ruling 5 exists)
- **Ruling 5, a first step:** the night-side mean outgoing longwave of the model, fast and slow case, against the paper's own figure or text. In a steady state on a
  1 m slab with no ocean transport it equals the energy carried into the night side. Reading rule, fixed now: e is the paper's reading error (half a contour
  interval, or the printed precision). Within e: "enough energy arrives". Lower by more than 2e: "too little energy arrives". Anything else: undecided. If the paper gives no such
  number, that is recorded and the step is dropped.
- **Ruling 5, closure decides whether the budget is read:** the residual allowed per level is written down before the run. The slow case is a contrast, not a control for the inversion.
- **Ruling 5, set-up:** what the paper's model does with turbulent exchange under stable air is read in the source and put beside ours.
- **Question 170, for a later plates session:** whether the low sea-floor production comes from ridge length or from spreading speed; both are to be read from the saved histories.
- **Question 150:** the advisor sees no reason for option (b) either.

### Question 168 (a) measured (PR #146); ruling on question 235 (2026-12-22, 11:20)
- **Accepted as a measurement.** The coordinator recomputed the exact account from the saved maps with a separate script: transport and absorbed sunlight agree to 0.1 W m⁻², the
  greenhouse term within 2.2 (band-mean T_s instead of σT_s⁴ row by row). The split into cloud and humidity parts was not checked independently.
- **What it adds:** at 54° (not equilibrated) the annual sunlight, the albedo and the transport do not favour warm poles; the clouds' longwave effect (estimate) and the drier equator do.
  At 60° and 90° the paper's air brings more heat into 0–10° than ours (about 14 against 1, and 54 against 17 W m⁻², reading ±5): a lead for the cold equator, not its cause.
- **Question 235: neither step is started now.** Both concern a non-Earth case (owner rule 6: recorded and ranked, not fixed), and the run with uniform clouds needs a new key. The question stays
  open and is looked at again together with the night-side budget (ruling 5).

### Rain over dry land measured (PR #147); ruling on question 141 (2026-12-22, 11:30)
- **Accepted as a measurement.** Recomputed by the coordinator from the raw maps with a separate script: Sahara 226 mm/yr (5 convective, 221 large-scale), evaporation 228; Arabia 491
  (66 convective); globe 3.408 mm/day. The comparison with ERA5's humidity was not recomputed.
- **Question 141, first half ruled: option (b) now.** One year from the gate restart with the present physics, with the vapour and temperature tendencies saved by process as maps in a few
  layers. It is output only, off by default and bitwise neutral, and it is also the control run of option (a), so nothing is lost if (a) follows. The regions are applied afterwards, outside the
  model: no mask and no Earth input enters the model. No tuning.
- **Second half, for the owner: writing rain evaporation (`reevaporation`).** SPEC.md §9.8 allows it on the trigger "P5 deserts too wet with the other rows passing". The deserts are too wet, but the
  P5 gate has other rows that fail (northern snow is recorded), so the trigger is not met as written, and the coordinator does not read it more loosely. SPEC.md §9.4 already describes the option, off by default.
- **(Replaced on 2026-12-22, 14:10, see "question 142 ruled".) Rule for the pair, fixed before either run exists** (driest class below 60°, annual, control against rain evaporation; year-to-year spread of the rain 8 %): "rain evaporation is a main cause" if the ratio
  to GPCP falls below 2.0 (now 3.16) **and** the column relative humidity on rainless days rises by no more than 0.01 (now 0.331). "Not the main cause" if the ratio stays above 2.8. Otherwise
  "contributes, not sufficient". Global rain and the energy rows are reported beside it. No constant of the scheme is adjusted to the result.

**Additions to question 141 after the advisor's answer (11:40; neither run of the pair exists):**
- Two more candidates are tested: rain in the **wrong place** (a displaced storm track or rain belt; from the saved year, before the run) and condensate that **rains out at once** (what the cloud-water
  prototype #65 changes). The control year saves the condensation on all levels and keeps numerical mixing, diffusion and the humidity fixer as separate terms.
- **(Replaced, as above.) Rule for the pair, amended before any run:** (i) the allowed rise of the rainless-day humidity is the larger of 0.01 and its measured year-to-year range; this condition is there to exclude that the
  water is only moved, not removed; (ii) the difference of two single years carries about 11 % noise (8 % each), as large as the step from 3.16 to 2.8, so a ratio between 2.0 and 2.8 is "cannot say how much",
  not a graded result, and a value near 2.8 decides nothing; (iii) reported beside it: global rain (3.386 against the limit 3.4), the energy rows, and the low-level temperature over the dry class.
- The advisor would order the rain-evaporation scheme only after the wrong-place test has given its number. The coordinator agrees: the request to the owner waits for it.

### Item 1, night-side budget by level: accepted as a measurement (PR #148, 2026-12-22, 13:15)
- **Checked by the coordinator** with a separate script on the saved arrays of `ms10_*_heat_ps`: night outgoing longwave 222.4 (fast) and 232.8 W m⁻² (slow), global absorbed sunlight 253.0,
  every column sum of the night side, the sums below σ 0.9, night mean and minimum T_s, largest residual 5.2e-12 and 6.2e-12 K/day: all as reported. The paper's Fig. 10 read again
  from the drawing's coordinates: 240.6 (fast), 221.7 (slow), against the worker's 239.9 and 221.1. The curve's peak (529) fits an area mean and not the two other readings of "integral",
  so the comparison is of the same quantity. Not checked: the regions other than the night side, the boundary-layer formulas of the two older papers.
- **By the rule fixed before: fast "too little energy arrives" (−18 W m⁻²), slow "undecided" (+12).** The status stays NOT MET. No cause is named: in a steady state a colder night side emits less
  *and* receives less, so this number alone does not say which comes first.
- **The model's planet absorbs more sunlight than the paper's probably does** (253.0 against 237.5, the latter computed, not printed), and still sends less to the night side: 44 % of the
  day side's absorbed sunlight in the fast case, against about 51 % if 237.5 is right.
- **The boundary layer is not switched off** on the fast night side (15 W m⁻² reach the ground), so "no mixing under stable air" is excluded as the simple explanation. Whether 15 is right is not known.
- **Three known differences from the paper's set-up are now listed with sizes:** the slant path of sunlight (+15.5 W m⁻² global), snow (question 230; 1.5 W m⁻² on the fast night side), and the exchange
  under stable air (1.7–2.9 times weaker than Frierson et al. 2006 at Ri 0.1–0.5; the paper's own form is not printed). Resolution (T21 against T85) is the fourth.

### Ruling on question 230 and item 1's next step (2026-12-22, 13:25; after the advisor's answer; before any code or run)
CLAUDE.md puts the paper's constants into the case file. A case that differs where the paper prints its choice is a faulty test, so it is corrected once, not searched over.
1. **All printed differences are corrected together, in one step.** They are listed first from a fresh reading of Merlis & Schneider §2 and O'Gorman & Schneider (2008) §2 by a session that has not
   seen the budget, and the list is committed before any code. Known so far: the vertical shortwave path, and no ice phase.
2. **Question 230: yes, build the key.** A general switch of the water phases in the case file (vapour and liquid only), off by default, bitwise neutral when off, with a single-column conservation
   test before 3-D. The same for the shortwave path. Neither is presented as a repair of the cold night side.
3. **Not matched: the exchange under stable air.** The paper does not print its form; choosing one to close the gap would be tuning on a benchmark. The measured ratio stays in the record.
4. **Runs: fast and slow at T21, then fast and slow at T42, all with the corrected case**, whatever the T21 pair shows. The T42 runs are timed on a short stretch first; above 24 h each they go to the owner.
   Whether the waves are resolved at T21 is also worked out from the deformation radius, as a record; it decides nothing.
5. **Judgement, fixed now. The T42 pair judges item 1; T21 is reported beside it.** The criteria and tolerance are the ones in force, unchanged, for both cases: night minimum T_s "not below ~240 K" with the
   ±3 K of SPEC.md §9 P7, and the other quantities of P7 item 1. A slow case that breaks its criterion is recorded NOT MET like the fast one. If a T42 run is cut or not steady, item 1 keeps today's status.
6. **After this no further change to the case, whatever it shows.** The old results stay in the record beside the new ones.
7. Not held behind the Earth tuning decision (question 146): no default is touched, and the result is an input to it.

The advisor reads the first step as "the fault is transport". The coordinator does not record that: the measurement does not separate cause from consequence (above).
Seen in #148 and noted before the runs: the coldest column of the fast case is in the row next to the pole, where the numerical terms are as large as the physical ones (up to −2 K/day).

### Questions 231 and 232 ruled; ruling 1 on item 1 amended (2026-12-22, 13:35; before any code or run)
The fresh reading (branch `p7-item1-paper-setup`, table in `docs/papers/merlis_schneider2010.md`) found ten printed differences, two of them too large for a key.
- **Question 231: (a).** Ruling 1 now reads: every printed difference that a small, general key or the case file can remove is corrected together; the others are listed. **Corrected:** vertical shortwave path (D1),
  no ice phase (D2), the exact relation of humidity and vapour pressure (D3), the convection closure where drying outweighs warming (D4; Frierson 2007 is to be opened first, doi:10.1175/JAS3935.1), no humidity
  trigger (D5), the averaging window (D9). **Listed, not corrected:** virtual temperature in the dynamics (D6: SPEC.md §9.6 puts it under P11, which only the owner opens), the vapour advection scheme (D7),
  the filter (D8) and the resolution (D10). For the last two the paper says that "most features of the simulated flows are similar at T42 resolution or with different subgrid-scale filters" (p. 2).
- **Question 232: keep our form.** Not printed as a formula, so not matched, as with the exchange under stable air.
- **Length: as printed,** 4000 days, average over the last 500, for all four runs. If a T42 run would take more than 24 h, it goes to the owner; the window is not shortened to fit.
- **Consequence for the verdict, said now:** item 1 can be MET with the four differences listed. If it is NOT MET, the record names virtual temperature and the other three as remaining printed differences, not as causes.
- If D4 cannot be written from what the two papers print, it moves to the list of differences and the rest goes on.

### Water and heat budget of the dry land accepted (PR #149); question 142 ruled (2026-12-22, 14:10)
- **Question 142 (i): (a), the year is an ordinary year and may be read.** Its rain check used means over 2 and 3 years as if they were single years. Single-year maps of years 2–6 exist
  (`out/q56/gate_score/years/t42_gate_x81_y2` … `_y6`). From them and year 7, driest class below 60°: 366, 313, 364, 395, 322, 367 mm/yr; mean 354, standard deviation 31 (8.8 %); the new year 316 is inside.
  Ratio to GPCP (116): 2.69 to 3.40 in single years, new year 2.72. Of the 12 regions only the Sahara lies outside the six years (172 against 196–256, two standard deviations); one in twelve is no surprise.
  An effect of PR #72 (the Sun's longitude, noon up to 10 minutes earlier or later) is not excluded, but nothing points to it. No second control year.
- **Checked by the coordinator** with a separate script on the raw arrays: rain of all regions; closure (8e-22 s⁻¹); the vapour table of the driest class in all four layers; 58 % (Sahara 84 %) of the condensate above σ 0.65.
  Not recomputed: the heat table, the offline evaporation loss, the wrong-place shares, the wind directions.
- **Evaporation above the rain in this class (371 against 316) is mostly the coast:** 55 of its 238 cells hold some sea. Inland: rain 332, evaporation 309.
- **The readings by the rules fixed beforehand are now final:** (1) nothing else dries the air: between; (2) falling rain never evaporates: **for**; (3) convection dries too little: between; (4) weak subsidence: between;
  (5) condensate rains out at once: **against** (6 %), so the cloud-water prototype #65 is not the lead here. Wrong place: **not the main explanation**, for both dry classes. "For" says that the candidate fits, not that it is proved.
- The new diagnostic also shows that the 6-hourly `evap` map is off by up to 6 % in single regions; `evap` in the single-year folders is the same map for every year and must not be read as single years.

**Question 142 (ii): the pair's rule, set anew before the rain-evaporation run exists.** It replaces both versions under question 141, which had gaps between 2.0 and 2.8 and used one year (3.16) as the control.
- Control: the mean of the seven single years, 349 mm/yr (3.00 times GPCP); excess over GPCP 232 mm/yr. Test: the mean of two years with rain evaporation, after one discarded year for the soil. Expected chance error of the
  difference: 31 · √(1/2 + 1/7) = 25 mm/yr, 11 % of the excess.
- **"Main cause":** at least half of the excess goes (rain ≤ 233) and the column humidity on rainless days (24 h definition) rises by no more than 0.024, its measured year-to-year range.
- **"Moved, not removed":** the rain meets that limit but the humidity rises by more. Not a repair.
- **"Not the main cause":** less than 20 % of the excess goes (rain > 302). **"Contributes":** everything between; the share is given with its error.
- Reported beside it, as before: global rain against 3.4 mm/day (six single years 3.35 to 3.41), the energy rows, the low-level temperature over the class. The scheme's constant is the published one, not adjusted to the result.

**Correction (2026-12-22, after the worker's check on PR #149; confirmed by the coordinator from the saved fields):** the maps `t42_gate_x81_y2` … `_y6` are means of each year's 73 five-daily rain snapshots, not true yearly means as written above.
- *Question 142 (i) holds.* Compared like for like (snapshot means), the new year has 345 mm/yr in the driest class below 60° against 313–395, and the Sahara 243 against 196–270: both inside. One region of twelve lies outside, central Asia (438 against 515–633).
  The Sahara's outlier above came from setting a 6-hourly mean (172) against snapshot means.
- *The control stands:* 6-hourly means of all seven years give 349 mm/yr as well (years 2–6 together 352, year 7 367, new year 316).
- *The noise was overstated, not understated:* the 31 mm/yr contains the sampling error of the snapshots; the 6-hourly means give about 24 (few degrees of freedom), so about 19 instead of 25 for the pair's difference. The limits stay as they are; they are on the safe side.
- "2.69 to 3.40 in single years" and "global rain 3.35 to 3.41" are ranges of snapshot means (the upper end of the second, 3.41, is a 6-hourly mean). **The rain-evaporation run is scored with 6-hourly or every-step means only.**

**Added after the advisor's answer (14:20; the test run does not exist):**
- *Reading the middle band:* a drop of 20 % of the excess is about two standard errors from "nothing happened". "Contributes" therefore says that there is an effect; its size is uncertain by 25 mm/yr.
- *Expected size, written before the scheme:* offline, with the published constant for large-scale rain (1e-5), 42 % of the driest class's rain would evaporate on its way down by the snapshots of the saved year (PR #147) and
  87 % by the monthly means of the new year (PR #149; an upper estimate). These are losses of falling rain, not the drop to expect at the ground: the vapour stays in the column and can rain again. Before the 3-D
  run the builder narrows this with the condensate per level now saved, and commits one number.
- *For the build:* formula and constant read from the source and not fitted; evaporation capped at saturation of the layer; column tests of water and energy first; off by default, bitwise neutral when off.
- *Two numbers for the Sahara that look at odds:* evaporation equals the rain (228 and 226 mm/yr), yet by PR #147 the ground supplies at most 8–22 % of the rain. The first is a balance over the year; the second estimates where the raining
  water last evaporated, and assumes a well-mixed column. Air passing through can take up the local evaporation and leave other water behind as rain. The budget's lift of vapour from the ground layer may mean the 8–22 % is too low; not measured.

**For the owner (question 146, first part): may rain evaporation be written, off by default, and run for three years?** The condition set by the advisor and the coordinator (the wrong-place test) is met. SPEC.md §9.8 asks for "P5 deserts too wet
with the other rows passing"; other rows fail, so the trigger is not met as written and the owner decides. **Recommended: yes.** Nothing is written until then.

**Owner's decision (2026-12-22, 15:45): yes.** Evaporation of falling rain is to be written, off by default and bitwise neutral when off, with the conditions recorded above, and the three test years are to be run. Switching it on by
default is **not** part of this; that would be a separate decision of the owner. Work order given to the worker of PR #149 (folder `tcm-wt-maps`): source and offline number first, then a checkpoint with the coordinator before the 3-D run.
The new branch starts from `earth-water-budget`, because the test needs that branch's case and budget output; its pull request is opened only after #149 is merged.

### Merge orders (from 15:35)

The owner confirmed directly on 2026-12-22 that the coordinator can send pull requests to the
merger session (folder `tcm-wt-merge`). Conditions: the checks are green and the coordinator has
checked the contents; a pull request that changes a model default, a pass criterion, SPEC.md or
the Earth tuning goes to the owner first; every order is written here. Other sessions still do
not merge.

- 15:35: **#143** ordered (head 64efd6d, merge commit). No model code, default or criterion
  changes in it (compared with main at b9c3a30).
- 15:40: #143 not merged yet: the merger's own instructions allow only pull requests the owner named to it, so it waits
  for the owner's word in its session.
- **#144 held for the owner**: it changes `SIZE_FACTOR` of the invented storms from 0.69 to 0.62
  in `docs/tuning.md`, calibrated on the same Earth data and target as before, after the
  published Chavas & Knaff (2022) constants replaced the preprint's.
- **Both merged**, as reported by the merger session, to which the owner named both directly: #143 as bc10988, #144 as
  7b62b60. The merger also reports the owner's word that it may merge what the coordinator sends, in that order.
- Next, in this order, once their checks are green: **#145, #146, #147, #148**. #149 follows after its own session has taken
  in #148's final heat-budget code. None of the four changes a default, a criterion, SPEC.md or the tuning.

### Kept safe
Branches that existed on one disk only are pushed (no pull request owed): `q56-coupled-viewer`, `q56-view-binary` (source of the viewer-year binary),
`worktree-agent-a76f635ab53b57462`, `detail-d2`, `fable-detail-play`, `fable-detail-rain`, `fable-plates-crust`, `fable-plates-suture`, `q91-scratch`, `review-29-33`. **Not pushed:**
`q50-records`, because it holds case files and a figure from the owner's TropoPlate export, which is never committed. The vegetation jump-scoring scripts are copied
from `/tmp` to `tcm-wt-veg/out/pv/scripts/j56/`.

## 2026-12-22 (4) — P7 item 7, question 168 (a): heat budget of the tilted planets from the saved runs (branch `p7-q168-budget`, worktree `tcm-wt-physfix2`)

Measurement on saved output only: no model run, no build, no verdict, status, default, criterion, tuning or SPEC.md change; nothing fitted to the paper.
0°, 23.5° and 54° are **not equilibrated** (entry 2026-12-22 (3)); every number from them carries that label ("n.e." in the tables).

### Plan (written and committed before the computation)

**What the saved files hold** (`tcm-wt-physfix/out/bench/lin15_def_o*_t21_c1`, years 11–20, 14 400 samples 6 h apart):
- maps, annual and per month (12 months of 30 days from the northern spring equinox): `ts tas precip evap pw olr asr rsdt clt sic t850 u850 u200`;
- zonal sections (level × latitude), whole-period mean only: u, v, T, their products and the eddy covariances (v*T* among them), p_s;
- daily global means in `diagnostics.csv`, with `olr_cs`, `asr_cs`, `shf`, `lhf`, `rlus`, `rlds`, `sfc_net`, the energy contents and the cumulative budgets;
- two full states (`restart/`, day 3600 and day 7200): T, wind, humidity, slab temperature, ice thickness, and the cloud memory (fraction, liquid
  and ice path per layer) that the radiation reads. Both fall on the northern spring equinox, midnight at longitude 0;
- one snapshot a year of ts, precip, sic, clt, ps.

**Computed directly:** insolation, absorbed sunlight (ASR), albedo, OLR, net at the top N, cloud cover, vapour column, T_s, P, E, by row, by band
(0–10, 10–30, 30–60, 60–80, 80–90°, both hemispheres together), annual and monthly.
**Computed from budgets:**
- heat stored: annual, per row, from the two restarts (slab, ice, air, vapour), exact for the window; monthly, slab: 2.0×10⁸ J m⁻² K⁻¹ times the
  Fourier derivative of the monthly T_s (only where there is no ice), air: c_p p_s/g times that of T850 plus L times that of the vapour column (T850 stands for the whole column: an approximation);
- implied transport of the atmosphere: integral from the south pole of N − storage − closure residual + ice-cap flux. The slab carries no heat sideways.
  The ice-cap flux is known only globally; it is spread over the cells with 3 m ice in both restarts (assumption). Latent part: L ∫(E − P). Dry part: the rest;
  the eddy share of the dry part from v*T*;
- an exact account of the surface temperature: σT_s⁴ = ASR + C + G, with C = −N the heat brought in (or drawn from storage) and G = σT_s⁴ − OLR the greenhouse effect of vapour,
  CO₂ and clouds. The pole − equator difference of σT_s⁴ is split into the same terms, the ASR part further into insolation and albedo.
**Radiation offline** with the runs' own binary (`toyclim_main_abfcd17 radiation`):
- (a) the two restart states, every column, with and without clouds: OLR and sunlight. **A snapshot is not a mean**, and both are equinoxes, when the poles have
  almost no sun, so the polar sunlight effect of clouds cannot come from here;
- (b) an estimate of the clear-sky annual mean: one column per row and month, T(σ) = the period's zonal mean plus the monthly anomaly of tas and t850, humidity = the restarts' profile scaled to the
  month's vapour column, the sun at eight hour angles on two days a month. Checked against the daily global `olr_cs`, `asr_cs`, and per row by applying the same averaging to the restart states.
**Not in the files:** clear-sky, surface sensible and latent, and surface radiative fluxes as maps; monthly sections of T, v, q; the vertical humidity by month. So no
surface budget by latitude and no monthly split of the transport beyond the latent part.
**Validation, tolerances fixed now:** at 0° the transport must close at the north pole within 0.05 PW (0.1 W m⁻² of global mean) after storage, residual and ice cap; the global and band means of the entry
2026-12-22 (3) must come back to their last printed digit; the offline all-sky radiation of the last restart must give the last `diagnostics.csv` row's global OLR and ASR within 1 W m⁻².

### Validation (all passed)

| Check | Result | Limit |
|---|---|---|
| 0°: transport left at the north pole after storage (−0.18), closure residual (−0.13) and ice cap (0.49 W m⁻²) | +0.0035 PW; other cases at most 0.0031 | 0.05 PW |
| Global T_s, equator and pole rows, mean ice cover, the 54° band table of entry 2026-12-22 (3) | every printed digit returns | last digit |
| Last restart, offline all-sky radiation against the last `diagnostics.csv` row, five cases | OLR within 0.15, ASR within 0.88; clear sky OLR within 0.03, ASR within 0.01 W m⁻² | 1 W m⁻² |
| Clear-sky estimate against the daily global means, by month | OLR rms 0.14–1.04 (largest 1.8), ASR rms 0.07–0.21 W m⁻² | none set |
| Clear-sky OLR estimate against the restart states, by band | equator within 1.5; poles within 4.6 (0°, 23.5°, 54°, 90°) and 6.9 W m⁻² (60°) | none set |

The first check is partly by construction (the closure residual is the global remainder of the same budget); it tests the 6-hourly samples and the storage by row.
**Three changes to the plan, made after these checks and before the results were read:** (1) scaling the restarts' humidity profile gave supersaturated polar columns and a clear-sky OLR up to
22 W m⁻² too low there at the equinox; now the profile of relative humidity is scaled and capped at saturation. (2) A zonal-mean column emits 0.4–6 W m⁻² less than the row's columns; the difference
measured on the restarts is added. (3) A humidity swap was added (below).
**Weak point:** T850 stands for the whole air column in the monthly storage; the true global value (daily rows) is up to 9 W m⁻² larger in single months. Monthly "air brings" and monthly transport
are therefore rough (about ±1–2 PW mid-latitude); the annual ones are not affected.

### Annual budget by band [W m⁻²]

C = heat brought in by the air (− = exported), corrected for storage and residual. CRE = effect of clouds (estimate); G = σT_s⁴ − OLR. "n.e." = not equilibrated.

| Case, band | T_s [K] | Insolation | ASR | Albedo | OLR | N | C | of it latent / dry | Cloud cover | Vapour [kg m⁻²] | G | CRE SW / LW |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **0°** n.e. 0–10 | 302.3 | 432.0 | 292.7 | 0.323 | 249.3 | +43.4 | −43.8 | +63.3 / −107.1 | 0.71 | 49.1 | 224.0 | −89 / +33 |
| 10–30 | 297.1 | 408.9 | 316.7 | 0.225 | 259.2 | +57.5 | −57.8 | −94.6 / +36.8 | 0.53 | 27.9 | 182.5 | −43 / +24 |
| 30–60 | 281.3 | 314.8 | 180.8 | 0.426 | 203.8 | −23.0 | +22.8 | +27.8 / −5.0 | 0.72 | 14.5 | 152.8 | −80 / +38 |
| 60–80 | 255.2 | 160.4 | 54.2 | 0.662 | 172.8 | −118.6 | +114.6 | +19.4 / +95.2 | 0.61 | 4.4 | 68.2 | −8 / +18 |
| 80–90 | 244.6 | 61.0 | 19.2 | 0.686 | 158.5 | −139.3 | +133.0 | +12.3 / +120.7 | 0.67 | 2.9 | 44.5 | −4 / +13 |
| **23.5°** n.e. 0–10 | 300.7 | 414.5 | 286.3 | 0.309 | 250.2 | +36.1 | −36.0 | +41.5 / −77.5 | 0.71 | 41.5 | 213.6 | −79 / +31 |
| 10–30 | 296.7 | 394.4 | 303.6 | 0.230 | 257.6 | +46.0 | −45.8 | −67.0 / +21.3 | 0.54 | 26.8 | 181.7 | −43 / +24 |
| 30–60 | 285.3 | 314.9 | 191.0 | 0.394 | 207.7 | −16.7 | +17.2 | +19.5 / −2.3 | 0.73 | 16.5 | 168.3 | −81 / +41 |
| 60–80 | 266.3 | 205.1 | 92.9 | 0.547 | 187.5 | −94.6 | +95.6 | +19.3 / +76.3 | 0.59 | 6.8 | 99.2 | −20 / +24 |
| 80–90 | 258.3 | 177.4 | 62.3 | 0.649 | 175.2 | −112.9 | +109.6 | +13.7 / +96.0 | 0.64 | 4.9 | 79.5 | −8 / +20 |
| **54°** n.e. 0–10 | 288.1 | 350.0 | 233.8 | 0.332 | 226.2 | +7.6 | −7.5 | −13.1 / +5.5 | 0.85 | 15.1 | 164.5 | −71 / +30 |
| 10–30 | 289.0 | 343.0 | 217.9 | 0.365 | 223.1 | −5.2 | +5.3 | +8.6 / −3.3 | 0.83 | 17.6 | 172.5 | −81 / +36 |
| 30–60 | 295.7 | 334.4 | 207.3 | 0.380 | 212.0 | −4.7 | +4.3 | +4.1 / +0.2 | 0.80 | 31.7 | 222.0 | −85 / +53 |
| 60–80 | 302.5 | 345.7 | 220.3 | 0.363 | 208.7 | +11.6 | −12.5 | −10.0 / −2.6 | 0.78 | 50.0 | 266.6 | −82 / +58 |
| 80–90 | 304.3 | 350.6 | 229.6 | 0.345 | 209.8 | +19.9 | −20.5 | −21.3 / +0.8 | 0.77 | 54.1 | 277.3 | −77 / +57 |
| **60°** 0–10 | 285.6 | 334.6 | 216.2 | 0.354 | 217.7 | −1.5 | +1.4 | −10.7 / +12.1 | 0.85 | 12.8 | 159.5 | −74 / +33 |
| 10–30 | 286.9 | 331.7 | 206.5 | 0.378 | 216.3 | −9.9 | +9.8 | +10.2 / −0.4 | 0.87 | 16.2 | 167.9 | −82 / +40 |
| 30–60 | 296.2 | 342.3 | 221.2 | 0.354 | 221.3 | −0.0 | −0.1 | +3.5 / −3.7 | 0.78 | 37.0 | 216.0 | −78 / +48 |
| 60–80 | 304.9 | 367.3 | 238.7 | 0.350 | 217.5 | +21.1 | −20.9 | −15.5 / −5.4 | 0.78 | 65.9 | 273.4 | −84 / +56 |
| 80–90 | 306.8 | 374.9 | 251.2 | 0.330 | 218.4 | +32.8 | −32.6 | −25.6 / −6.9 | 0.78 | 72.1 | 284.7 | −78 / +56 |
| **90°** 0–10 | 280.1 | 281.3 | 187.1 | 0.335 | 204.4 | −17.4 | +17.4 | −10.6 / +28.0 | 0.83 | 8.1 | 144.7 | −56 / +36 |
| 10–30 | 282.8 | 308.0 | 186.3 | 0.395 | 206.6 | −20.3 | +20.3 | +12.1 / +8.2 | 0.86 | 12.6 | 156.2 | −80 / +42 |
| 30–60 | 296.5 | 367.0 | 239.7 | 0.347 | 234.4 | +5.4 | −5.4 | +10.0 / −15.3 | 0.74 | 47.6 | 205.0 | −82 / +39 |
| 60–80 | 309.0 | 418.6 | 286.1 | 0.317 | 236.0 | +50.1 | −50.1 | −43.3 / −6.8 | 0.77 | 108.1 | 282.1 | −85 / +44 |
| 80–90 | 311.7 | 432.1 | 293.6 | 0.321 | 228.3 | +65.3 | −65.8 | −38.8 / −27.0 | 0.79 | 125.0 | 308.3 | −90 / +48 |

Every row and band, annual and monthly: `docs/figures/P7/q168_heat_budget.csv` (monthly rows count from the northern spring equinox, monthly bands from the local one, as below; column `month_from`).
Peak annual transport: ±6.6 PW at 33° (0°), +5.0 / −5.4 at 33° (23.5°), poleward; −0.45 at 55° N (54°), −1.09 at 44° N (60°), −2.59 at 39° N (90°), equatorward, mirrored in the south.

### Where the pole − equator difference comes from [W m⁻², 80–90° minus 0–10°]

Exact account of σT_s⁴ (ASR = insolation + albedo part; no estimate in it):

| ε | ΔT_s | ΔσT_s⁴ | insolation | albedo | heat brought (−N) | greenhouse G |
|---|---|---|---|---|---|---|
| 0 n.e. | −57.7 K | −270.4 | −183.9 | −89.6 | +182.7 | −179.5 |
| 23.5 n.e. | −42.4 | −209.1 | −123.5 | −100.5 | +149.0 | −134.1 |
| 54 n.e. | **+16.2** | +96.5 | +0.4 | −4.6 | −12.2 | **+112.8** |
| 60 | +21.2 | +126.0 | +26.6 | +8.5 | −34.3 | +125.2 |
| 90 | +31.6 | +187.5 | +101.4 | +5.1 | −82.6 | +163.6 |

Most of G is the answer of the longwave to a warmer, moister column, not a push. The emitted longwave separates the two: OLR must change by ΔASR − ΔN, and what temperature does not do is done by
relative humidity (clear-sky OLR of the equator's column with the poles' relative humidity and the reverse, equinox states, mean of the two) and by the clouds' longwave effect:

| ε | sunlight, clear sky | clouds, shortwave | transport | relative humidity | clouds, longwave | sum | OLR change by temperature alone (swap, two ways) |
|---|---|---|---|---|---|---|---|
| 54 n.e. | +1.4 | −5.6 | −12.2 | +11.3 (9.6 to 13.1) | **+26.5** | +21.5 | +24.3 / +20.9 |
| 60 | +38.6 | −3.5 | −34.3 | +9.8 (8.4 to 11.2) | +22.8 | +33.4 | +36.9 / +34.1 |
| 90 | **+140.9** | −34.4 | −82.6 | +14.8 (8.2 to 21.5) | +11.8 | +50.5 | +57.4 / +44.1 |

+ favours warm poles. The sum equals the annual clear-sky OLR difference plus the humidity term by construction, so its agreement with the last column (within 7 W m⁻²) tests only the annual
clear-sky estimate against the equinox states, **not the split**. The cloud longwave term has one direct check: in the restart states themselves (equinoxes, not means) it is +41 (54°), +26 (60°) and +34 W m⁻² (90°),
the same sign. At 0° and 23.5° sunlight with the ice (−359, −295) decides and transport (+183, +149) opposes; relative humidity −0.7, +1.7.

### By month (local calendar, month 1 begins at the local spring equinox; both hemispheres averaged) [W m⁻²]

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **54° n.e., poles** T_s [K] | 297.0 | 297.8 | 302.7 | 308.4 | 311.8 | 311.7 | 309.4 | 306.8 | 304.6 | 302.6 | 300.5 | 298.5 |
| ASR | 111 | 474 | 774 | 761 | 490 | 140 | 4 | 0 | 0 | 0 | 0 | 3 |
| OLR | 175 | 216 | 250 | 258 | 250 | 229 | 224 | 209 | 190 | 176 | 172 | 169 |
| slab takes up | −72 | +228 | +471 | +375 | +128 | −123 | −204 | −186 | −161 | −153 | −162 | −140 |
| air brings (rough) | +2 | −1 | −3 | −67 | −77 | −48 | −23 | −15 | −10 | 0 | −7 | +12 |
| cloud cover | 0.89 | 0.52 | 0.40 | 0.56 | 0.73 | 0.82 | 0.81 | 0.85 | 0.89 | 0.92 | 0.94 | 0.94 |
| CRE LW (estimate) | 83 | 37 | 13 | 13 | 26 | 47 | 50 | 61 | 78 | 91 | 92 | 93 |
| CRE SW (estimate) | −127 | −190 | −150 | −166 | −179 | −102 | −3 | 0 | 0 | 0 | 0 | −3 |
| **54° n.e., equator** T_s [K] | 287.7 | 288.4 | 288.5 | 288.0 | 288.0 | 288.5 | 289.2 | 289.4 | 288.7 | 287.4 | 286.7 | 286.9 |
| ASR | 317 | 265 | 219 | 214 | 250 | 281 | 263 | 211 | 145 | 142 | 210 | 289 |
| OLR | 237 | 229 | 231 | 223 | 213 | 212 | 214 | 228 | 232 | 232 | 230 | 233 |
| cloud cover | 0.82 | 0.85 | 0.79 | 0.85 | 0.90 | 0.90 | 0.89 | 0.83 | 0.79 | 0.84 | 0.86 | 0.84 |
| CRE LW (estimate) | 20 | 28 | 27 | 33 | 43 | 45 | 44 | 32 | 25 | 24 | 24 | 21 |
| CRE SW (estimate) | −65 | −77 | −63 | −67 | −92 | −101 | −94 | −65 | −46 | −49 | −65 | −68 |
| **60°, poles** T_s [K] | 299.0 | 300.0 | 305.2 | 311.5 | 315.4 | 315.0 | 311.8 | 308.9 | 306.6 | 304.6 | 302.6 | 300.6 |
| ASR / OLR | 118/180 | 528/226 | 846/257 | 840/264 | 534/256 | 143/234 | 3/243 | 0/229 | 0/204 | 0/183 | 0/174 | 3/172 |
| CRE LW (estimate) | 83 | 36 | 15 | 17 | 32 | 52 | 39 | 50 | 70 | 89 | 97 | 96 |
| **60°, equator** T_s [K] | 285.3 | 286.2 | 286.2 | 285.6 | 285.5 | 285.9 | 286.6 | 286.8 | 286.0 | 284.7 | 283.9 | 284.3 |
| ASR / OLR | 311/229 | 250/221 | 187/217 | 180/208 | 229/204 | 269/205 | 254/208 | 197/221 | 122/229 | 110/220 | 198/223 | 288/228 |
| **90°, poles** T_s [K] | 302.9 | 304.3 | 310.1 | 317.0 | 321.6 | 321.2 | 317.9 | 314.3 | 311.3 | 308.6 | 306.5 | 304.5 |
| ASR / OLR | 138/186 | 607/230 | 987/265 | 1011/272 | 617/254 | 158/232 | 3/248 | 0/242 | 0/230 | 0/217 | 0/186 | 2/179 |
| CRE LW (estimate) | 80 | 36 | 12 | 14 | 36 | 54 | 32 | 35 | 47 | 56 | 84 | 91 |
| **90°, equator** T_s [K] | 280.3 | 281.4 | 281.1 | 279.8 | 279.6 | 280.4 | 281.3 | 281.6 | 280.5 | 278.7 | 277.9 | 278.7 |
| ASR / OLR | 324/218 | 224/205 | 108/201 | 108/196 | 221/194 | 281/197 | 255/200 | 172/211 | 38/206 | 36/198 | 178/208 | 303/218 |

### What the numbers say, and what they do not

- **54° (n.e.), measured:** insolation (+0.4), planetary albedo (−4.6) and transport (−12.2) do not favour warm poles in the annual mean; the last two work against them. The **season** of the sunlight
  is not excluded: the poles get all of theirs in half a year, and that drives the slab's storage and may set the clouds. The poles give 20 W m⁻² to the
  air, almost all as vapour. What is left is the longwave: at equal temperature the poles would emit less, because of clouds (+26.5, estimate) and moister air (+11, equinox states only).
- **When:** the polar cloud longwave effect is 78–93 W m⁻² in the dark months 9–12 (cover 0.89–0.94), when clouds cost at most 3 W m⁻² of sunlight; in month 1 it is 83 against −127 in the shortwave, a net cooling; and it is 13 W m⁻² in the two sunniest months, when cover falls to 0.40–0.56. The slab
  carries the summer's sunlight through: it takes up 471 W m⁻² in month 3 and gives back 123–204 in months 6–12.
- **The equator at 54° (n.e.) and 60°:** nearly in local balance (N +7.6 and −1.5). Clouds take 71–74 W m⁻² of sunlight and give back 30–33: net −41 at both, against −20 and −22 at the poles.
- **90°:** sunlight is the largest term (+141 clear sky); clouds in the shortwave (−34) and transport (−83) reduce the contrast; the clouds' longwave part is only +12.
- **Not a root cause.** Clouds and humidity answer to the temperature and the circulation, so the account names the terms that hold the pattern up, not what set it up. What remains open: whether the clouds' longwave contrast
  (i) sustains the warm poles or (ii) follows from them, the same for the dry equator, and what the strong polar season does to both. **The one measurement that would decide the first:** a 54° run in which the longwave sees the same clouds
  at every latitude, to equilibrium (question 235). Not started.

### Against the paper (Fig. 3 ±2 K; Fig. 6a read at 400 dpi, ±0.2 PW; hemispheres averaged)

| | T_s equator, paper / model | T_s poles | transport near 10° (+ = toward the pole) | 47–64° | peak |
|---|---|---|---|---|---|
| 0° n.e. | 304 / 303 | 210–215 / 242 | ≈ +0.8 / +1.8 PW | – | +8.3 at 42° / +6.6 at 33° |
| 60° | 300 / 286 | 308 / 307 | −0.6 / −0.05 | −0.9 / −1.0 to −0.6 | −0.9 at 47–64° / −1.07 at 44° |
| 90° | 296 / 280 | 317 / 312 | −2.35 / −0.74 | −1.9 / −2.4 to −1.4 | −2.8 at 14° / −2.6 at 39° |

- The paper's "nearly zero at θ = 60°" is 0.9 PW equatorward in its own figure: outside the tropics the transports agree to 0.1–0.5 PW. They differ **inside** the tropics: into the belt 0–10° the paper's air would bring about 14 (60°)
  and 54 W m⁻² (90°), ours 1 and 17 (±5 from the reading).
- Caution: the paper's 0° curve stays within 0.5 PW of zero out to 8° (ours +1.4 there), little for a strongly heated equator; its values may be a direct product of
  winds and energy, not a budget (not stated). So this is a lead for the 14–16 K cold equator, not its cause. The paper prints no OLR, albedo or cloud numbers, so the rest cannot be compared.
- Fig. 6a "month 3" (60°: −6.2 PW at 8° N, 90°: −9.5 at 14° N) lies near our month 4 (−5.4 at 8° N and −9.2 at 8° N), not our month 3 (−1.1, −4.4). The paper does not say when its month 1 begins; ours are rough. Recorded only.

**Other saved runs, same tool:** years 1–10 (climatology of years 6–10) give the same annual account: at 54° (n.e.) G +116.8, transport −13.2, albedo −4.8, insolation +0.4 of +99.3. The older 60° run (older defaults, `out/q39b/runs/lin15_o60`): +122.8 = +27.8 insolation
+13.6 albedo −40.4 transport +121.8 G; equator 288.1 K, albedo 0.330.

**Figure** `docs/figures/P7/q168_heat_budget.png` (opened), four panels. a: annual transport by latitude; 0° and 23.5° reach ±5 to 6.6 PW poleward, 54° stays within 0.5 PW, 60° and 90° run equatorward to 1.1 and 2.6 PW.
b: the five terms of the second table as bars for 54, 60 and 90°; sunlight grows from +1 to +141, transport from −12 to −83, the clouds' longwave part shrinks from +27 to +12. c, d: 54°, equator and poles by month: at the
equator absorbed sunlight swings about a flat OLR; at the poles it peaks at 770 W m⁻² in months 3–4 and is zero from month 8 to 11, while the clouds' longwave effect rises to 93.

**Interpreted, not measured:** that G is mostly the answer to temperature; the split of OLR uses equinox states for humidity and an annual estimate for clear sky (poles up to 7 W m⁻² off at the equinox).
**Not done:** no surface budget by latitude and no direct clear-sky maps (not saved: one more model year from the day-7200 restarts with `olr_cs asr_cs shf lhf rlus rlds sfc_net` as monthly maps would give them,
about 25 minutes per case at 4 threads by the continuation's wall times); no monthly dry transport; the eddy share is in the tool's output only. `scripts/check` not run locally (it builds Rust; the CI runs it). No Rust file touched.

**Command:** `tools/tilt_budget.py 0=RUN 23.5=RUN 54=RUN 60=RUN 90=RUN --bin tcm-wt-physfix/out/physfix/bin/toyclim_main_abfcd17 --unsettled 0 23.5 54 --csv … --fig …` (17 s; the `_c1` folders).
**Code review** (/code-review, medium): six findings, all fixed: seasons mixed in the monthly bands of the table, the circular check above, the statement on month 1, the equilibrium label, the wording of question 235, a crash with `--csv` on runs without a first half.

**Files touched:** `tools/tilt_budget.py` (new; `--self-test`), `tools/README.md`, `docs/figures/P7/q168_heat_budget.{png,csv}`, `docs/progress.md`.

## 2026-12-22 — P7: water and heat budget by process of the gate Earth, one year: the control of the rain-evaporation pair (question 141, option (b)) (branch `earth-water-budget`, worktree `tcm-wt-maps`; measurement only)

### Written before any result (plan and reading rules, committed first)
**Overlap.** The night-side work (branch `p7-item1-night-budget`, read at b67ccee, then not pushed or merged; PR #148, merged since) has `[climatology] heat_budget`: the temperature change by process at every level and
column, closing to round-off. It does not give what is needed here alone: no vapour, one mean over the whole run, nothing kept across a restart. Its code under `crates/` is taken over **unchanged** (so the
two branches hold the same lines); new here are `vapour_budget` (`primitive/vapour_budget.rs`, same structure, names and file format) and monthly files for both. That branch should merge first.

**Diagnostic.** Off by default, output only, no region or Earth input in the model. With `[climatology] monthly = true` both budgets are written per calendar month (a restart starts a new
file; every file carries its steps and seconds, so files add up). Means over every step, on **all 26 levels** (expected 1.0 GB for the year; above 2 GB: fewer months, not fewer levels).
- Temperature [K/s]: each physics scheme (radiation split into longwave and shortwave), horizontal advection, vertical advection, adiabatic; numerics each alone: spectral truncation, semi-implicit term,
  horizontal diffusion, energy fixer, time filter; storage.
- Vapour [kg/kg/s]: each physics scheme, semi-Lagrangian transport, clipping of negative values, humidity (mass) fixer, time filter; storage. The humidity has **no horizontal diffusion** in this model: no such term exists.
- Interpolation mixing of the vapour transport cannot be isolated exactly: the interpolation *is* the advection. Estimate, not part of the sum: the transport minus −v·∇q (spectral) and
  −σ̇ ∂q/∂σ (centred) computed at the same steps. It also holds the truncation error of those two; it is given as its own map and called "transport minus centred advection".
- Large-scale condensation also split by the rate in the step, edges 1.0e-8, 2.6e-8, 5.8e-8, 1.2e-7, 3.0e-7 kg/kg/s; monthly T, q, relative humidity and ω on all levels (6-hourly samples).

**Layers** (σ half levels; applied afterwards): boundary layer 0.903–1; lower free troposphere 0.649–0.903; middle 0.399–0.649; upper 0.150–0.399; above. Free troposphere = 0.150–0.903.
**Regions**: the fixed ones of question 141 (GPCP classes, six boxes) and all land. Rain-making terms in mm/yr (Δq Δσ p̄_s/g with the monthly mean p_s).

**Closure, or the budget is not read.** Per region and layer, |storage − Σ terms| ≤ 0.01 K/day and ≤ 1 mm/yr. The terms against the independently saved maps, per region and year: large-scale
condensation against `precip_ls`, convection against `precip_conv`, boundary layer against `evap`, each within 2 % or 5 mm/yr (monthly mean p_s; 6-hourly samples). A layer whose numerical terms
(fixer, clip, filter; for T also truncation, diffusion, semi-implicit) sum to more than 10 % of its largest physical term is named, and no conclusion rests on it.

**Which outcome speaks for or against each candidate** (driest class below 60°, annual; free troposphere unless said). A budget shows what balances what; none of these proves a cause.
1. *Too humid and too cold in general, nothing dries it before saturation.* For: large-scale condensation is ≥ 75 % of all vapour sinks there and transport is ≥ 75 % of the sources.
   Against: another sink (vertical advection, boundary-layer mixing, convection) takes ≥ 50 %. "Too humid" and "too cold" apart: which of the two moves relative humidity more in the months of rain, as d ln q/dt by
   transport against −(d ln q_sat/dT) dT/dt by radiation plus vertical motion plus adiabatic.
2. *Falling rain never evaporates.* For: ≥ 50 % of the condensate forms above σ 0.65, and the offline loss from the monthly full-level fields is ≥ 25 % of the rain. Against: loss < 10 %.
3. *Too little drying by convection.* For: convection is < 10 % of the free-troposphere sinks here, but ≥ 30 % in the wet land class ("rest"). Against: its share here is at least that of the wet class.
4. *Weaker subsidence.* For: condensation heating balances ≥ 50 % of the radiative cooling (descent then needs less than half). Against: descent (adiabatic plus vertical advection) balances ≥ 75 %.
   Latent heating and descent answer each other, so this cannot say which came first.
5. *Every condensate rains out at once (a cloud store would act).* Weak = a rate below 5.8e-8 kg/kg/s where the monthly mean T > 273.15 K and below 1.0e-8 where colder: the rate at which Sundqvist's
   conversion balances cloud water at its critical value, c0 q_crit (1 − 1/e), with c0 = 1.67e-4 s⁻¹ and q_crit = 0.55 g/kg over land (0.25 over sea: 2.6e-8), and for ice 3e-5 kg/kg and c0 = 1e-3 e^{0.03 (T − 273.15)} at −20 °C
   (IFS Cy41r2 Part IV, eqs. 7.49–7.55, pp. 102–104). Far from saturated = monthly mean relative humidity < 0.6 (0.5 and 0.7 beside it).
   For: ≥ 1/3 of the large-scale condensate is both; against: < 10 %; between: "partly".

**Run.** The gate viewer year repeated on main (`gate_view.toml` physics, stations, weather stream and snapshots unchanged, so the pair's rule can be computed with `tools/dry_rain.py`), from the
restart of `out/q56/t42_gate_x81`, plus the two budgets and four maps. Rain per region is checked against the range of the saved years 2–7; the older values are means over 2 and 3 years, so a single
year may fall slightly outside for that reason alone; outside still means stop and report.

**From the saved gate year, no new run** (readings fixed here)
- *Is the rain in the wrong place?* Excess = model (year 7, monthly) − GPCP, classes driest and dry below 60°. Dry-belt axis per hemisphere: the row between 10° and 45° where the
  GPCP rain averaged over land cells is least; flanks: poleward (axis included) and equatorward. Seasons: half-years, warm = May–Oct in the north and Nov–Apr in the south, cold = the other. Four boxes (season × flank,
  hemispheres together, each with its own summer); shares of the net annual excess; the area share beside them; by hemisphere and by quarter for information. **"Consistent with a displaced rain belt or storm track"** if one box
  holds ≥ 2/3; **"not the main explanation"** if none holds > 1/2; otherwise "partly".
- *Direction.* Rain on days ≥ 1 mm by the quadrant the daily mean 850 hPa wind blows from (poleward, equatorward, west, east), against the share of all days; cells with a mean surface pressure below 870 hPa left out, their share given.
- *Spread of the relative humidity on rainless days.* Years 2–6 have snapshots of q, T and p_s every 5 days but no hourly rain, so "rain < 0.1 mm in the 24 h around" cannot be applied. Proxy for every year 2–7: the
  instantaneous rain at the snapshot < 0.1 mm/day; both definitions for year 7. Reported: the yearly values, their standard deviation and range, against the 0.01 of the pair's rule.
- *Constant for falling rain.* NCAR/TN-464 (CAM 3.0), p. 96, eq. 4.139: k_e = 1e-5 for stratiform precipitation; the convective k_e is a separate adjustable parameter (appendix C; 0.2e-5). Large-scale rain is therefore quoted
  with 1e-5 only, and its range is that of the assumed cloud base (relative humidity 0.7–0.9).

### Outcome: the budget closes; the rain check failed first, the year was then accepted (question 142, ruled 2026-12-22), and the readings are FINAL by the fixed rules
The rule above says a region's rain outside the saved range means stop and report. **8 of 12 regions are outside** (table), so the work stopped there and the readings were provisional until the coordinator ruled
that the year is an ordinary one and may be read (PR #145). Why the check failed: two of its three values were means over 2 and 3 years, used as if they were single years.

| mm/yr | driest | driest <60° | dry | dry <60° | rest | Sahara | Arabia | central Asia | Australia | SW US | southern Africa | all land |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| this year | **258** | **316** | 640 | 691 | **1604** | **172** | **288** | **576** | **533** | 362 | **489** | 1096 |
| saved, years 2–3 | 277 | 342 | 662 | 722 | 1599 | 217 | 297 | 631 | 525 | 312 | 538 | 1103 |
| saved, years 4–6 | 286 | 358 | 635 | 678 | 1579 | 228 | 419 | 584 | 398 | 356 | 551 | 1088 |
| saved, year 7 | 295 | 367 | 687 | 729 | 1601 | 226 | 491 | 618 | 434 | 450 | 585 | 1113 |

**Is something wrong with the run?** Nothing found:
- Settings compared key by key with the gate viewer year: only the output keys differ. The code differs from its binary (e1153d6) in one thing that acts here: the Sun's longitude on a tilted planet (PR #72).
- Same start state: T850 differs from the saved year 7 by 0.03 K rms after 1 day, 0.2 K after 5, 2.4 K after 15, 4.9 K after 29. Rain of the first 5 days in the driest class below 60°: 4.66 and 4.65 mm. That is the growth of weather
  differences, not another climate setup. Global rain 3.398 mm/day (year 7: 3.408; years 2–6: 3.386); water balance −5e-6 mm/day; atmospheric energy −0.02 W/m².
- The range was too narrow for this use: two of its three values are means over 2 and 3 years. Single years 2–6 exist only as means of the rain at the 73 snapshots of each year, 5 days apart. The folders
  `out/q56/gate_score/years/t42_gate_x81_y2` … `_y6` (`climatology/mean_precip.npy`) are these same means (equal to 4e-8), not means over every step or 6 hours. They must be compared with the snapshot mean of the new year:

| mm/yr, snapshot means | driest | driest <60° | dry | dry <60° | rest | Sahara | Arabia | central Asia | Australia | SW US | southern Africa | all land |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| year 2 | 296 | 366 | 667 | 719 | 1655 | 226 | 440 | 609 | 368 | 277 | 687 | 1139 |
| year 3 | 257 | 313 | 745 | 827 | 1648 | 196 | 259 | 603 | 887 | 555 | 478 | 1145 |
| year 4 | 286 | 364 | 623 | 659 | 1596 | 258 | 437 | 515 | 258 | 341 | 478 | 1094 |
| year 5 | 312 | 395 | 678 | 726 | 1596 | 270 | 548 | 633 | 450 | 437 | 766 | 1112 |
| year 6 | 265 | 322 | 665 | 705 | 1638 | 212 | 298 | 521 | 276 | 400 | 632 | 1122 |
| year 7 (6-hourly mean) | 300 (295) | 371 (367) | 714 (687) | 769 (729) | 1635 (1601) | 201 (226) | 449 (491) | 565 (619) | 476 (434) | 520 (451) | 655 (586) | 1140 (1113) |
| new year (6-hourly mean) | 279 (258) | 345 (316) | 682 (640) | 742 (691) | 1650 (1604) | 243 (172) | 392 (288) | **438** (576) | 531 (533) | 509 (362) | 737 (489) | 1136 (1096) |

  By the same measure the new year lies inside years 2–7 in 11 of 12 regions (outside: central Asia); the driest class below 60° is 345 inside 313–395. One snapshot year misses its true value by up to 29 mm there (sampling error about
  24) and by up to 71 mm in the Sahara, so the scatter of the snapshot years, 31 mm with year 7's 6-hourly mean, is not the true year-to-year spread. From the 6-hourly means alone (years 2–3, 4–6, 7 and
  the new year, weighted by their length) the mean is 349 mm/yr and the spread of one year 24 mm (three degrees of freedom, so uncertain). PR #72's effect on the climate is not separated from chance.

### Measured: diagnostic
- Tests: terms sum to the change to round-off (vapour 6e-23 against 5e-8 s⁻¹; heat 3e-13 K/day); a known rate lands in its term and its bin; the centred advection equals that of the heat budget for a humidity proportional to T;
  state bitwise unchanged; a run stopped within a month and continued adds up to the uninterrupted one. T42 gate case, 3 days, on against off: 598 files, only the two that hold the settings differ.
- Cost: 23.6 s per day against 21.4 without (+10 %); the year 8 387 s (2 h 20 min) on 4 threads, exit 0. Disk: budgets 0.96 GB on all 26 levels and 12 months, climatology in all 1.2 GB; with the hourly stream and snapshots 5.1 GB.
- **Closure in the year:** residual ≤ 2e-13 mm/yr and 2e-14 K/day in every region and layer.
- **Against the saved maps: large-scale and convective rain agree everywhere, evaporation fails the 2 % rule in five regions** (southern Africa 470 against 441, rest 1083 against 1058, Australia 548 against 537, SW US 399 against 412, central Asia 487
  against 499). Cause: the maps are sampled every 6 hours, four fixed local times at each longitude, and evaporation has a strong daily cycle. Against the model's own evaporation of every step the terms agree within 0.5 mm/yr in every
  region. So the budget is right and **the 6-hourly evaporation map is off by up to 6 % in single regions** (the P − E of PR #147 used it; its driest classes are within 1 mm here).
- Numerical terms: fixer, clip and filter ≤ 1 mm/yr in every layer. Above the 10 % line and not read: heat of the upper layer in the two dry classes (diffusion and others, 0.12–0.13) and the layer above σ 0.15 in several regions.

### Measured: the budget of the driest class below 60° (this year)
| vapour, mm/yr | transport | boundary-layer mixing | convection | condensation | numerics |
|---|---|---|---|---|---|
| upper 0.15–0.40 | +25 | 0 | +1 | −25 | 0 |
| middle 0.40–0.65 | +113 | +28 | +1 | −142 | 0 |
| lower 0.65–0.90 | −301 | +434 | −15 | −117 | −1 |
| boundary layer 0.90–1 | +109 | −90 (with evaporation, 372) | −14 | −4 | 0 |

| heat, K/day | horizontal advection | vertical motion | radiation | boundary-layer mixing | convection | condensation |
|---|---|---|---|---|---|---|
| upper | +0.34 | +0.13 | −0.58 | 0.00 | +0.01 | +0.08 |
| middle | +0.17 | +0.53 | −1.17 | −0.05 | +0.05 | +0.44 |
| lower | −0.47 | +0.65 | −1.12 | −0.27 | +0.88 (dry adjustment included) | +0.32 |

- **The free troposphere here is fed from below.** Boundary-layer mixing lifts 462 mm/yr above σ 0.90, more than the class's whole rain (315). Transport removes most of it from the lower layer and brings 113 to the middle one, where
  condensation is the only sink. Over the column, transport takes away 57 mm/yr: evaporation exceeds the rain. The budget does not say where the lifted water came from first.
  That excess is mostly the coast: 55 of the class's 238 cells hold some sea (land fraction below 0.999). In the other 183 the rain is 332 and the evaporation 309 mm/yr (6-hourly maps; 329 and 310 from every step).
- Transport split with the centred estimate: middle layer horizontal 0, vertical +74, remainder **+39**; lower layer −126, −147, −28. The remainder is interpolation mixing plus truncation error (not separable): up to a quarter of the middle layer's
  condensate, so numerical upward mixing of vapour cannot be excluded as a contributor.
- "Too humid" and "too cold" apart, months with more rain than the mean: in the middle layer transport raises ln q by 0.16 per day, radiation raises relative humidity by cooling at 0.10, vertical motion lowers it by 0.04, horizontal
  heat advection by 0.01. Both count; moistening is the larger. In the lower layer transport dries (−0.10) against the mixing from below.
- 58 % of the condensate forms above σ 0.65 (Sahara 84 %) and 61 % where the monthly mean relative humidity is below 0.6, but only 13 % at weak rates: strong events in air that is dry on average.

### Readings by the fixed rules (final; "for" means the candidate fits, not that it is proved; driest class below 60° | Sahara)
1. Nothing else dries the air: **between** (condensation 62 % of the sinks, but transport 0 % of the net sources, largest other sink 22 %) | between (43 %, 0, 44 %).
2. Rain never evaporates: **for** (58 % forms above σ 0.65; offline loss 87 %, range 80–89 % for cloud bases at 0.7–0.9) | for (84 %; 99 %). The loss is an **upper estimate**: monthly means hide that the air is moist while it rains.
   The snapshots of PR #147 gave 42 % | 76 % with the same constant, still above the 25 % line.
3. Convection dries too little: **between** (3 % of the sinks here, but only 19 % over wetter land, below the 30 % the rule asks for) | between.
4. Weak subsidence: **between** (condensation heating 29 %, descent 46 % of the radiative cooling) | against (17 %, 125 %).
5. Condensate rains out at once: **against** (weak and in dry-mean air 6 %; 3 and 10 % at mean relative humidity 0.5 and 0.7) | against (8 %). A cloud-water store would act on little of this rain by this measure.

### Measured from the saved gate year (independent of the new run)
- **Wrong place? "Not the main explanation", for both classes.** Driest below 60° (excess 251 mm/yr; axes 29.3° N, 26.5° S): warm poleward 22, warm equatorward 24, cold poleward 27, cold equatorward 28 % of the excess, on 48 / 52 % of the area: even over
  flanks and seasons. Dry below 60° (348 mm/yr): 31, 9, **45**, 16 %, on 78 / 22 % of the area; the cold poleward box is the largest and below the 50 % line. Both together: 28, 15, 38, 20 %.
  By quarter the largest single share is spring (north, March–May: 37 % of the driest class's excess, both flanks alike).
- **Direction on rain days** (850 hPa, driest below 60°, 81 % of its area usable): from poleward 27 % of all days but 15 % of rain days and 11 % of their rain; equatorward 13 / 23 / 30; west 18 / 34 / 33; east 42 / 27 / 26. Rain favours air from the
  equator side and the west; no comparison with ERA5 was made.
- **Year-to-year spread of the relative humidity on rainless days**, driest below 60°, by the proxy, years 2–7: 0.372 0.367 0.374 0.372 0.350 0.367; standard deviation 0.009, **range 0.024**. This year 0.357. By the 24 h definition 0.331 (year 7) and 0.325 (this year).
  The spread is about the 0.01 of the first form of the pair's rule, so 0.01 alone would not have been resolvable.
- **Constant for falling rain:** 1e-5 for stratiform rain (NCAR/TN-464, p. 96, eq. 4.139); the convective constant is a separate adjustable parameter and does not apply to large-scale rain. The 32 / 15 / 6 / 2 % of PR #147 should not be quoted for it.

### Brought up to date with #148 (2026-12-22, after its merge)
- The heat budget is now #148's final version, unchanged; the vapour budget and the monthly files are added on top. New from #148: the mean surface pressure (`heat_ps.npy`), the true start and end day in the description, and the refusal to continue into a folder that holds an earlier segment's budget. The last two now
  hold for the vapour budget as well.
- Same case, 5 days at T42, against the binary of this year: of 749 files only the descriptions differ (`end_day` is new) and the git hash; `heat_ps.npy` is new. **Every budget number is the same, bitwise.** Budgets off against on: the same files bitwise, except the budget folder and the settings. Off by default.

### Consequence for the pair's rule (for the coordinator, before the second run)
This control has rain 314 mm/yr against GPCP's 116: **ratio 2.70, already below the 2.8 of "not the main cause"**. The limits 2.0 and 2.8 were set from 3.16. With this control the rule cannot return "not the main cause" even if rain
evaporation does nothing. Question 142 (ii), **ruled 2026-12-22: the new rule is in PR #145**, section "Question 142 (ii)"; it replaces the earlier versions.

### Code review (medium), four findings, all fixed
The rain check weighted the model's equal months with Gregorian lengths (≤ 4 mm/yr); reading 1 could say "for" while its "against" also held (now the transport is split in both, and a conflict is printed as "both"); a month in two folders
kept only the last one's humidity rates; a second run into the same folder left old months behind (now removed, and a folder reaching past the start is refused). The year ran with the binary of commit bf94ab1, before the last fix, which does
not touch the model or the numbers. The every-step check was added to the tool **after** the evaporation check had failed; the fixed check is still printed beside it.

### Not done, not known
- One year; no second year to separate chance from PR #72. No reference budget (ERA5 tendencies): the budget shows what balances what in the model, not which term is wrong. No rain evaporation written, no tuning, no change of a default, criterion or SPEC.md.

### Reproduce
`cases/bench/q141/gate_budget_t42.toml` (command in its head); `tools/water_budget.py saved | budget out/q141/year | figure`; self-test `tools/test_water_budget.py`. All regions: `out/water_budget/budget.txt`, `saved.txt`. Changing one key of that case gives the second run.
Figure (opened): `docs/figures/P8/water_budget_dry_land.png`, vapour and heat by process in four layers, driest class beside wetter land. The largest vapour bars of the driest class are mixing up from the boundary layer and transport out of the lower
layer; over wetter land convection and condensation take that place; the numerical terms are invisible for vapour.

### In plain language
We let the model write down, for a whole year, what every part of it does to the moisture and the heat of the air. The bookkeeping is exact. But this year's deserts were drier than in the earlier years we compared with (the Sahara got 172 mm instead of
about 225), and we had agreed to stop and ask in that case. The answer was that it is an ordinary year: the two years start alike and drift apart like two weather forecasts, and earlier single years scatter as much. What the books show: turbulence near the hot ground lifts
moisture high into the air; there almost nothing removes it except rain; and that rain forms high up in air that is usually dry, where in reality much of it would evaporate again. The deserts are not wet because the rain belts sit in the wrong
place: the excess is spread over all seasons and both sides of the dry belt.

## 2026-12-23 (14) — P7: how heat reaches the ground under stable air: items 1 and 9 and Earth's nights, from saved data (questions 233, 234; branch `night-coupling`, worktree `tcm-wt-physfix3`) — CHECKPOINT

Owner's order: entry "2026-12-23 (13)" (branch `coord-rulings-2026-12-23`). Plan with references, reading errors and outcomes, committed before any number (a520e99):
[docs/plans/night-coupling-plan.md](plans/night-coupling-plan.md). **A measurement: no run, no build, no default, constant, criterion or benchmark status changed.**
"Louis" = the model's exchange law; "Frierson" = the law printed in Frierson et al. (2006, eqs. 13–14), with the model's roughness. "Frozen air" = air, wind and LW↓ held, only the ground answers.

### Answers
- **A and B, item 1 (fast).** At the coldest point (88° N, 227.8 K) the ground gains 99.7 W m⁻² from longwave and 52.0 from turbulence and emits 153.1. It is **not** cut off: Ri 0.05–0.12 poleward of 80°, exchange coefficient half the neutral one.
  237 K needs 26 W m⁻² more. The air over the pole is colder than the paper's: 227 against about 236 K at σ 0.79, 236 against about 241 near the ground (± 3). With the paper's air and our law the row at 88° warms by 5.9 K (3.5 to 8.2 within the reading error) [corrected 2026-12-24: 6.0 K, 3.5 to 8.4];
  with our air and Frierson's law by 1.2 K [corrected 2026-12-24: 0.8 K], the coldest point by 2.9. Missing: 9.2 K. So **cold air is the larger part (share 0.64, range 0.38–0.89), the exchange law small or a part (0.13–0.32)** [corrected 2026-12-24: 0.65, range 0.38–0.91; 0.09–0.32]. Which of them is "main" by the plan's limits: undecided.
  **The two shares are not additive:** each was found with the other left as it is, both with frozen air, and the air's temperature and the exchange act on each other. Changed together in the same balance they give +7.6 K at 88° (5.9 and 1.2 apart) [corrected 2026-12-24: +7.2 K; 6.0 and 0.8]. They are not parts of one whole.
- **A and B, item 9.** The polar ground is **warmer** than the air above it (by 0.6 K at 1 bar, 0.4 at 3 bar) and loses heat to it. No stable layer, so no law of stable exchange matters: no exchange at all or unlimited exchange moves T_s by at most 0.4 K; about 3 K are missing.
- **A and B, Earth.** Night ground at the 23 all-land stations: LW↓ 323, emission −374, turbulence +31, evaporation −16, from the soil and snow +36 W m⁻² [corrected 2026-12-24: 322, −372, +31, −15, +35]. The minimum is too warm by 0.5 K on calm, 1.1 on middle and 1.2 on windy nights [corrected 2026-12-24: 0.5, 1.0 and 1.3].
  The planned test (calm minus windy) gives **−0.72 K [−1.37, −0.10]** [corrected 2026-12-24: −0.84 K [−1.50, −0.20], same verdict]: *not* the classic "too much mixing on calm nights". What makes the nights too warm is not settled: exchange in windy, weakly stable air and heat from the soil both remain possible.
- **C. No.** Items 1 and 9 do not share this process: one has an inversion of 6 K over its pole, the other none.
- **D. No, not by one law of exchange depending on stability.** At the same Ri it would have to be too weak on the locked planet and too strong on Earth: the distributions of Ri overlap by 0.84 (whole night side) and 0.50 (poleward of 80°, where the minimum lies); the plan's limit is 0.5, so the
  second is on the line. Independent of that: Frierson's law warms both (locked pole +1.2 to +2.9 K, Earth's night ground +0.7 K) [corrected 2026-12-24: +0.8 to +2.9 K; +0.75 K], so it helps one and harms the other. A common factor cannot do it either; more exchange warms every ground colder than its air.

**Tested on 2026-12-24 with the air free to answer (entry of that date, T21): undecided by the fixed limits, but the real gain was smaller than the frozen one. Read the exchange share 0.13–0.32 [corrected 2026-12-24: 0.09–0.32] as not confirmed, not as a lower bound.**

### Item 1, numbers (T42, paper's set-up, days 3500–4000; W m⁻², + warms the ground)

| region (fast) | T_s | LW↓ | −LW↑ | −H | −LE |
|---|---|---|---|---|---|
| night side | 240.3 | 170.7 | −189.9 | +19.6 | −0.2 |
| antisolar 0–20° | 237.5 | 176.6 | −180.4 | +4.1 | −0.4 |
| antisolar 30–50° | 237.5 | 169.8 | −180.5 | +11.4 | +0.2 |
| antisolar 60–90° | 242.7 | 136.8 | −198.0 | +60.3 | +0.5 |
| night, poleward of 80° | 231.1 | 105.0 | −162.2 | +55.6 | 0.0 |
| coldest point | 227.8 | 99.7 | −153.1 | +52.0 | +0.1 |
| **slow:** night side | 238.9 | 184.4 | −184.7 | +0.3 | 0.0 |

- The rest of each row (−1.6 to +0.9) is slab storage and noise of the 500 days. In the slow case longwave carries 99.8 % of the gain; unlimited exchange would add 1.1 K.
- Exchange in the end state (one instant), fast night side: C_H 0.58e-3 (neutral 1.11, Frierson 0.81), Ri median 0.10, 5 % of the area above 1. Poleward of 80°: 0.60e-3 (Frierson 0.94), T_L − T_s +5.8 K, wind 13 m/s.
- Unlimited exchange with the lowest level: at 88° the air is 235.9 K in the time mean, 236.4 as the ground would feel it, still below 237. A ceiling for this level only; mixing from above could add more.
- Without turbulence the polar ground would be 23 K colder. It is the exchange that holds it up, not what lets it down.
- **Optical depth:** code and paper's eqs. 2.2–2.3 agree within 1.7e-4 at every level. LW↓ recomputed from the T21 mean state with the paper's formula agrees within 0.03 W m⁻² (slow) and 0.5 (fast night mean; up to 1.7 near the poles, where the
  mean state hides variability; the planned limit of 1 is passed everywhere else). Radiation is not misplaced.
- **At T21 with the older set-up it was different:** coldest point T_L − T_s +9.6 K (mean), Ri 0.59 at the end, Frierson's law +12.8 K there. How much the exchange matters depends on resolution and set-up; the T42 pair judges the item.

### Item 9, numbers (1 → 3 bar, both hemispheres)

| | T_s | ΔLW↓ | Δ(−H) | Δ(−LE) | the same in K |
|---|---|---|---|---|---|
| 0–20° | +5.64 | +32.3 | −3.8 | +8.8 | +4.9, −0.6, +1.3 |
| 60–90° | +5.42 | +22.6 | −3.6 | +6.1 | +4.6, −0.7, +1.3 |
| last row (86°) | +5.47 | +20.5 | −0.1 | +1.6 | +4.6, 0.0, +0.4 |

- Paper: pole +8.5 ± 1.4 K. **The model's pole is uncertain by itself:** the two poles warm by 4.1 (north) and 6.9 K (south) although the case is symmetric. The "+4 K" of the older entries is the north alone; the mean is +5.5 K.
- **Heat is carried, but not brought down.** Largest poleward eddy flux 7.0 → 8.4 PW (+1.4; paper 5.6 → 7.1, +1.5); at 60° 4.0 → 4.6 PW (+0.6). The additional heat warms the polar air by 12–15 K at σ 0.2–0.4 but only 4–6 K at σ 0.6–0.99, and leaves as longwave to space (+20 W m⁻² poleward of 60°).
  Ground and lower air warm together. So the fault lies in the depth of the polar air and in the vertical placing of the heat, not at the ground.
- Already at 1 bar our pole is 266.3 K against the paper's 258.5, and our eddy flux at 60° about twice the paper's (4.0 against 2.1 PW).
- **Correction of the plan:** its reading of Fig. 14a at 60° (2.2 → 2.9 PW) was wrong. Enlarged, the page gives 2.1 → 2.3 (± 0.1). This was seen after the model's number. Against it the model's rise at 60° (+0.6) is larger than the paper's (+0.2) instead of equal; "carried" holds with both.

### Earth, numbers

| nights by wind, 34 stations | calm | middle | windy |
|---|---|---|---|
| 10 m wind, model / ISD [m/s] | 2.1 / 1.3 | 3.8 / 2.4 | 5.9 / 4.1 |
| fall from 18–20 h to the minimum, model / ISD [K] | 5.7 / 6.5 | 4.7 / 6.1 | 4.1 / 5.7 |
| *the same, corrected 2026-12-24* | **4.8** / 6.5 | **3.9** / 6.1 | **3.4** / 5.7 |
| error of the minimum [K], 95 % interval | +0.5 [−0.5, +1.5] | +1.1 [+0.2, +2.0] | +1.2 [+0.4, +2.1] |
| *the same, corrected 2026-12-24* | +0.5 [−0.5, +1.5] | +1.0 [+0.1, +2.0] | +1.3 [+0.5, +2.2] |
| *error of the fall [K], corrected (before)* | −1.6 [−2.1, −1.2] (−0.8) | −2.2 [−2.6, −1.7] (−1.4) | −2.2 [−2.6, −1.8] (−1.6) |

- The model cools too little after sunset on all nights, most on windy ones. Weakness of the test: the model's calm and windy nights differ more in wind (3.8 m/s) than the observed ones (2.8), which by itself pushes the result the way it came out. South Pole left out (5 common months). ISD has no
  cloud; in the model alone clear nights fall 5.8 K, cloudy ones 3.7 [corrected 2026-12-24: 4.9 and 3.1].
- Land cells at night (74 fields, 36 950 cell-times): T_L − T_s +2.4 K, H −22 W m⁻², Ri median 0.13 (10–90 %: 0.04–0.72). Frozen air, change of T_s: Frierson +0.7 K, no exchange −1.9, unlimited +3.0 [corrected 2026-12-24: 41 996 cell-times; +2.5 K; −23; Ri 0.13, 0.04–0.78; +0.75, −1.95, +3.15; only about 45° W to 75° E, since the fields are at 00 UTC]. At 2 m about 0.6 of these. Curing +0.9 K by exchange alone would mean switching most of it off, so it is hardly the only cause.
- Soil: with the model's thermal inertia a surplus of 1 W m⁻² held for 10 h warms the ground by 0.15 K, so 0.9 K corresponds to 6 of the 36 W m⁻² the soil gives [corrected 2026-12-24: of 35]. No observed soil flux or inertia is at hand: neither supported nor excluded.
- LW↓ is 3.4 W m⁻² too low against CERES (known), night evaporation cools: both have the wrong sign to explain warm nights.
- The night H of −31 W m⁻² lies at the edge of the −5 to −30 observed in one night of CASES-99 (Svensson et al. 2011, p. 189–190, opened). Another place and season: an order of magnitude, no comparison.

### What differs between the cases

| | locked fast pole | locked slow night | KS15 pole | Earth's land nights |
|---|---|---|---|---|
| wind at the lowest level [m/s] | 13 | 2 | 4 | 6.6 |
| Ri, median | 0.08 | 0.38 | −0.2 / −0.0 | 0.13 |
| T_L − T_s [K] | +5.8 | +0.6 | −0.6 / −0.4 (means) | +2.4 |
| turbulent share of the ground's gain | 35 % | 0.2 % | none (loss) | 8 % |
| length of the night against the ground | endless; slab 15 days (radiation alone) | endless | no night, steady sun | about 12 h; ground still cooling |
| radiation | gray | gray | gray | bands, clouds |

On Earth the soil's stored heat is as large as the turbulence; on the locked planet storage is zero in the mean. This process exists on one side only, so it can at most explain Earth.

### Code against its sources (read, nothing changed)
Already listed in [merlis_schneider2010.md](papers/merlis_schneider2010.md) and confirmed here from the opened papers: stable side Louis (1979) instead of Frierson's (1 − Ri)² with cutoff; gustiness in quadrature, papers "additive"; same height rule, same profile, zero above. M&S and O'Gorman & Schneider (2008) print no
stability function; Kaspi & Showman (p. 4) name Frierson et al. (2006) and "Monin–Obukhov", no formula. New: at the locked pole and on Earth the code's C_H is 0.6 of Frierson's in the area mean. The soil has fixed conductivity and capacity, whatever its water.

### How far the method can be trusted
u* recomputed from the end states agrees with the saved one within 2–4 % (median). On Earth 6 % (u*), but H comes out 15 % low: the run saved no zonal wind at the lowest level, so its speed was found from the 10 m wind (check against the saved v: 7 % low, r 0.997). The plan asked for 10 % in a flux or u*: met by u*, not by H.
Exchange numbers of the gray runs are one instant. Frozen air ignores that air which gives heat away cools (real gains are smaller) and that mixing brings warmer air from above (they are larger). The air test with the paper's profile was **added after the first numbers**; the paper's air was shaped by its own exchange, so the two shares are not independent.

### Possible repairs, named only (no recommendation; for 26 December)

| what | would touch | would do | cost |
|---|---|---|---|
| another stable exchange law | every planet; Earth would have to be tuned again | item 1 +1 to +3 K at most of 9, probably less (R3); Earth's nights 0.7 K warmer, the wrong way | small key, column tests, then new Earth runs |
| less exchange in weakly stable air | the same | Earth's nights cooler; item 1 colder | the same |
| soil capacity and conductivity by soil water | land on all planets; items 1 and 9 untouched | size unknown | new scheme, a source and observations |
| finding why the polar air is cold (item 1) or warmed aloft (item 9) | dynamics, resolution, convection | the larger part of item 1, all of item 9 | long runs (T85, virtual temperature: P11) |

### Which short runs would still decide something (question 233)
**Ruled (coordinator, entry "2026-12-23 (15)"): R2 and R3 yes, after both long runs have ended; R1 and R4 no.** Plan with fixed limits and the ten case files committed before any run: [plan](plans/night-coupling-plan.md), "R2 and R3". Gustiness 6.3 m/s for the changed runs, from the difference of the two exchange laws.
Run on 2026-12-24, see the next entry.
- **R1 (GABLS1): cannot be run with existing keys.** The single-column mode has no falling prescribed ground temperature, and a new key may only write output. Of Beare et al. (2006) only a 3-page conference version was opened, not the article.
- **R2** (column with a free ground, four winds): shows at what wind the ground decouples. Minutes. Record without a reference.
- **R3** (item 1 fast, T21, stronger gustiness against a control): tests frozen air when the air may cool. By the 9639 s of the 4000-day T21 run on 2 threads, two runs of 700 days take under an hour together.
- **R4** (gate Earth, two months with hourly lowest-level temperature): splits the day's −2.17 K and separates soil from exchange at night. Whether the station output takes the lowest-level fields was not tested.

### Figure (opened): `docs/figures/P7/night_ground_budgets.png`
Three panels, one scale (W m⁻², to the right = warms the ground), bars for the six terms. Left, locked planet, night poleward of 80°: longwave +105 and turbulence +56 stand against an emission of −162; the rest is within 2. Middle, item 9's pole, 1 bar blue and 3 bar orange:
longwave +223 / +244 and sunlight +76 against emission; turbulence is a small loss (−2), so the bar points the other way than at left and right. Right, Earth's land stations: the largest longwave and emission (+323, −374), then stored heat +36 and turbulence +31, evaporation −16 [corrected 2026-12-24: +322, −372; +35, +31, −15; figure redrawn]. Drawn by `tools/night_coupling_fig.py`.
The 6 K in the left title is the end state (one instant), the 2.4 K at right is for all land cells at night [corrected 2026-12-24: 2.5 K], not the stations.

### Not done
Short runs: the next entry. Cause of the cold polar air (item 1) and of the warming aloft (item 9) not looked for. Observed soil heat, inversions and turbulent fluxes at the stations: none available. The 71 % of Earth's range error that belongs to the day is outside this entry. Read of `docs/progress.md`: the entries named in the order, not the whole file.

### Correction of 2026-12-24 (code review of the three measurements; coordinator's ruling the same day)

The old numbers stay in the text and are marked. **No verdict and no limit changes.**
- **Local clock.** The night tools counted local time with days of 86 400 s. The run's solar day is 86 401.37 s, so in year 7 its sun stands 0.8–1.0 h later: the clock was that much ahead (centre of the daily sunlight at the stations at 13.16 h by the old clock, 12.26 by the new one, with values saved once an hour).
  Now the run's own solar day is used (`tools/night_coupling.py`, `solar_hours`; the equation of time, up to 0.27 h, is left out, as in the stations' clock).
  The largest change: **the model cools after sunset by 1.6 / 2.2 / 2.2 K too little on calm / middle / windy nights, not 0.8 / 1.4 / 1.6**; the calm nights now show it nearly as much as the windy ones. The planned test is −0.84 K [−1.50, −0.20]: still not "too much mixing on calm nights".
- **Overlap of the Ri distributions** (question D, limit 0.5): recomputed with 27 classes 0.848 → 0.836 and 0.508 → 0.501 (0.84 and 0.50 in the text): still on the line. The answer rests on the sign of Frierson's law, which stays.
- **Item 1, air test.** Half of the row at 88° is lit; the 8.1 W m⁻² of sunlight its ground absorbs were missing. With them: paper's air +6.0 K (3.5 to 8.4), Frierson's law +0.8 K, both +7.2 K. The coldest point (+2.9 K) and all night regions have no sun and do not change. The run R3 used night regions only.
- **Clear-sky longwave at the stations** (entry "2026-12-23 (2)"): +3.6 → +4.0 W m⁻² at night, still undecided.
- `tools/surface_heat_split.py` does not sort by local time: nothing to repeat. The plain-language paragraphs hold no number that changed.
- *Other tools that count days of 86 400 s* (looked at, not repaired): question 240.

### Reproduce
`NC_OUT=out/night_coupling python tools/night_coupling_gray.py item1 RUN...`, `... item9 RUN_1BAR RUN_3BAR`, `tools/night_coupling_earth.py`; shared code `tools/night_coupling.py`. The overlap of the Ri distributions (25 logarithmic classes from 0.01 to 10, one for Ri < 0, one above) was computed from the `*_ri.npz` files these write.

### In plain language
On a planet that always shows its star the same side, the ground at the dark pole is too cold mainly because the air above it is too cold; the wind there does bring heat down, and it is a third of what the ground receives. On the planet with three times more air, the pole's ground is not under a cold layer at all: the extra
heat arrives, but high up, and escapes to space. On Earth the nights are a little too warm, and more so when it is windy, not when it is calm. No single rule for how the wind stirs the lowest air can repair both the locked planet and Earth: what helps one harms the other.

## 2026-12-24 (land-soil-resistance, 2) — Soil factor against potential evaporation: 4 % of the excess over land, not the cause (question 254b)

Limits fixed first (f7cbc97, `docs/plans/land-soil-resistance.md`, section 11). Saved gate year only, no model run, nothing repaired. Tools: `tools/potential_evaporation_share.py`, `tools/bare_ground_share.py`.

- **Reading by the fixed rule: "not".** Applying β to the evaporation at the actual instead of the potential surface temperature explains **1.0 W m⁻²** of the land's evaporation, 0.012 of the 0.32 excess in evaporative fraction (s = 0.04, limit 0.10).
- **The model is as published.** Manabe (1969, eqs. 15, 16, 19) takes his "potential evaporation" at the actual surface temperature. Milly (1992, opened) names this as the inconsistency, against Budyko's data. No coding error.
- **At a given soil wetness the effect is large: 13.3 W m⁻²** (12.3 with a finite air resistance), s = 0.50. But the soil re-wets: 80 instead of 72 kg m⁻², and the year's evaporation hardly changes, because our runoff comes only from a full bucket. Milly found the same at eight places (0.00–0.02 of the rain).
- *Control met:* the bucket script with saved rain returns the model's evaporation within 1.8 % (limit 5 %) and its runoff share within 0.011 (limit 0.05).

| class | cells | β | factor | upper limit | bounded | runoff/rain model | reference P − E |
|---|---|---|---|---|---|---|---|
| all land | 1309 | 0.53 | 1.28 | 13.3 | 1.0 | 0.28 | 0.37 |
| bare | 139 | 0.11 | 2.18 | 13.3 | 0.2 | 0.04 | 0.00 |
| half bare | 42 | 0.33 | 1.56 | 13.5 | 0.5 | 0.22 | 0.15 |
| dry | 113 | 0.23 | 1.70 | 18.2 | 0.4 | 0.08 | 0.06 |
| middle | 658 | 0.57 | 1.28 | 14.4 | 1.3 | 0.26 | 0.28 |
| wet | 357 | 0.81 | 1.13 | 8.9 | 1.3 | 0.37 | 0.53 |
| north of 50° N | 429 | 0.86 | 1.10 | 4.5 | 0.6 | 0.29 | 0.52 |

(W m⁻²; the reference by class is GPCP rain minus X-BASE evaporation, weak on bare land, where the evaporation is capped by the rain.)

- **Runoff is too small:** 0.28 of the rain against 0.39 ± 0.04 (Rodell et al. 2015, Table 3). By continent, model / Rodell: North America 0.22 / 0.45, South America 0.32 / 0.42, Eurasia 0.31 / 0.41, Africa 0.26 / 0.19, Australia 0.07 / 0.35. It is missing on wet land and in the north, not on dry land.
- **A pointer, not a proposal:** the missing 0.11 of the rain is 10 W m⁻², a third of the excess in evaporative fraction (arithmetic; the rain is held fixed). Real land also loses water below saturation; our bucket does not. In Milly's Table 2 such a runoff also makes the soil factor matter more, up to 0.04 of the rain. Plants' resistance and this runoff cannot be told apart by these data.
- **Bare ground on the globe is now counted:** 142 land cells have at least 80 % bare ground (139 with an X-BASE reference). **Only one of them is wet** (77° N, Greenland's edge). By section 8 the reading is: "there is no wet bare land to judge at this grid".

**In plain words.** Our formula lets half-dry soil evaporate faster than the measurements behind it say. Over a year this hardly counts: the soil just dries earlier and then stops. Water would have to leave by rivers instead, and our land sends too little there: 28 % of its rain, the real one about 39 %.

## 2026-12-24 (bare-ground-roughness) — The land's roughness of 0.1 m on bare ground: matters for the desert's heat, not for the day-night range (question 265; branch `soil-records`)

Method and limits first: `docs/plans/bare-ground-roughness.md`. Tool: `tools/bare_ground_roughness.py`. Saved gate year and offline arithmetic only; nothing run, nothing changed, no value proposed.

- **Every land cell of the frozen Earth has 0.1 m for wind and 0.01 m for heat**, forest, desert and ice sheet alike; there is no map. Bare or sparse ground is 15.7 % of the land without ice sheets.
- **Heat of the land: relevant.** With 10 mm (heat 1 mm) and everything else held, three desert cells (Riyadh, Tamanrasset, 24° N 10° E) give 147 W m⁻² less by day, take 12 less at night, −40 over 24 hours; −5.7 on the land mean (limit 1.4). If the skin may answer: −17 and −2.4. **The sign is the unhelpful one**: the land already gives too little sensible heat.
- **Day-night range: not relevant in this estimate.** +0.13 K at 2 m (limit 0.3; missing: 3 K). The skin would swing 4 K more, but the 2 m temperature then lies closer to the air above. The air is held; with less heating by day it could turn the sign. Only a run could tell.
- **Exchange coefficient for heat**, neutral, at 10 m: 5.0, 2.5, 1.5 · 10⁻³ for 100, 10, 1 mm.
- **Published:** bare soil 0.01–10 mm (Meier et al. 2022), desert plots 0.02–8.7 mm (Prigent et al. 2012), "desert" 13 mm for wind and 0.13 mm for heat (ECMWF Cy43r1). For wind, hills speak for more on a cell of 300 km (an effective value up to dekametres in mountains, ECMWF Tech. Memo. 427), and the model has no other drag from unresolved relief. For heat that argument does not hold. **So the one-sided point is the heat roughness, 10 mm in the model.**
- **The first way missed its own closure** (flux 14 % low by day, 7–9 W m⁻² at night): the saved 2 m values belong to the air after the step, the flux to the air before it. A second way, fixed after those numbers were seen, uses the saved flux and stress; its check is met at all three cells. Both give the same reading.
- **Known limitation, added to the list of 2026-12-20** (owner, 2026-12-24; evidence only, Earth stays frozen): one roughness for all land, too rough for heat on bare ground (15.7 % of the ice-free land).
- **Seen beside it:** `docs/tuning.md` calls `z0_ice` "sea-ice and snow roughness"; the code uses it on sea ice only, snow on land keeps 0.1 m. Reported, not changed.

**In plain words.** The model gives a sand desert the same roughness as a forest. That makes the desert hand too much heat to the air for a given temperature difference. A smoother desert would have a hotter ground, but the day-night difference of the air near the ground would hardly change as far as we can tell without a run.

## 2026-12-24 (rain-bursts) — Rain in single-step bursts: set by the convection's humidity trigger; the 3-D tropics do it too, but only in the convective tenth of the rain (question 278; branch `rain-bursts`)

A reading; no scheme, constant or default changed. Method and limits were committed before the first number (a3be491): `docs/plans/rain-bursts.md`; full tables in its section 5, the list of results that could rest on it in section 4. Tools: `tools/rain_bursts_columns.py`, `tools/rain_bursts_3d.py`, one ignored test. Output: `out/bursts` (not in git).

- **Cause in the column:** convection starts only when the air near the ground is above 85 % relative humidity, and one step of it dries that air below 85 %. It has no memory and no lower limit for stopping. Nothing in the code counts steps.
  Period 13.9 steps at 15 min, 14.1 at 7.5, 14.3 at 1.875 min (3.47, 1.76, 0.45 h). Of the changes made one at a time only the trigger ends the bursts: without it (and without clouds, a pair added after the first reading) steady rain, 3.92 mm/day at both steps.
  Condensation, dry adjustment, radiation, clouds and leapfrog are not the cause. The convection time sets the number of steps (28, 14, 7, 4 at 1, 2, 4, 8 h).
- **Does the column's mean depend on the step?** Rain and column water: no, at 15 min and below. Cloud cover (−0.049 ± 0.029) and outgoing longwave (+3.5 ± 1.2 W m⁻²) at 15 against 1.875 min: yes, through the clouds. At 30 min all of them.
- **3-D (gate Earth T42, tropical all-sea points, every step, 15 days, two pairs): "it does it too"**, by the rule fixed before. 89 and 86 % of the convective rain falls in events of at most two steps (15 and 7.5 min); time between events 9.1 h and 4.7 h, ratio 0.50 ± 0.04.
  But only 11 % of the tropical sea rain is convective; the rest is large-scale rain in long events. Of all rain 2 % falls in short events.
- **Does the 3-D mean depend on the step? Not settled.** Rain −0.39 ± 0.35 mm/day (−9 %, limit 5 %) at the shorter step: undecided. Convective share: no. Cloud cover −0.021 ± 0.019 and outgoing longwave +1.3 ± 1.7 W m⁻²: undecided. No all-clear: about 65 scored days per run would be needed (about 4 h on 3 threads); not started.
- **Ruled by the coordinator (2026-12-24):** a longer pair, once and final, judged on new days only (days 21–85, January to March); its method was fixed before the run (plan, section 6). Limitations 8 and 9 entered in the list. No repair of the trigger is proposed.
- **Result of the longer pair (new days only, 65 days per run, two pairs; plan, section 7), 7.5 against 15 min, tropical sea:** rain +0.01 ± 0.37 mm/day (limit 0.20): **undecided, final**. The 9 % less above did not come back. Convective share −0.052 ± 0.021 (limit 0.05) and cloud cover −0.009 ± 0.014 (0.010): undecided.
  **Outgoing longwave +3.9 ± 1.8 W m⁻² (limit 1): yes**, in both pairs. Without a verdict: convective rain −0.21 ± 0.05 of 0.60 mm/day; global rain +0.10 ± 0.11 of 3.28; tropical land +0.21 ± 0.28 of 5.14.
- **Not known:** by which way the longwave changes (cloud height, thickness and vapour were not saved); the net balance at the top (shortwave not saved); whether the trigger is the cause in 3-D as well (not tested); why the column over a fixed warm sea never convects; other seasons, T21, other planets.

**In plain words:** the model's shower clouds switch on when the air near the ground is humid enough, rain for one time step, and by that switch themselves off. How often it showers therefore depends on the length of the time step. On the full globe the showers do the same, but they bring only a tenth of the tropical sea rain.
Whether the total rain changes with the time step stays open: a first short test hinted at 9 % less with a shorter step, a longer one shows no difference, but could miss one of up to 9 %. The heat radiated to space over the tropical sea does change, by about 4 W m⁻². Runs with the same time step can still be compared with each other.

## 2026-12-24 (convection-switch, 2) — Column test of the two switches: no common origin by the rule, but the trigger also chops up the mixing (question 289; branch `convection-switch`)

Plan, limits and all numbers: `docs/plans/convection-switch-test.md` (limits frozen after the unchanged model, before the changed columns). Three columns, 15 and 7.5 min; test code only, no 3-D run, no default changed.

- **By the rule: common origin REFUTED.** Trigger off: both shower columns rain at every step (as is: one step in 12 and in 16), BOMEX still sends no vapour above 1.6 km. Mixing on: BOMEX flux at 1605 m from 0.00 to 4.32 / 2.15 · 10⁻⁵ m/s (band 0.31–4.36), the shower columns stay the same to the bit.
- **Which exit:** the showers stop at the trigger in all pauses; BOMEX stops at "no rain" in all of hours 3–6. Nothing else acts.
- **Read after the result, no verdict:** the BOMEX cure is one-step pulses, 14–19 steps apart at 15 min and 12–20 at 7.5 min, because the trigger blocks the mixing in between; its mean flux halves with the step. With both changed the mixing is steady after hour 6 and agrees at both steps, but it rains before that and the rule says "does not cure". The rule had not asked for a steady flux.
- **Costs in the column:** the mixing dries the lowest 400 m further (16.72 → 16.13 g/kg, models 16.80–17.16). Trigger off with clouds: net balance +44 → −34 W m⁻², because convective cloud is then always there. Clouds from 3 h of rain: longwave −39, sunlight −92 W m⁻² at 15 min, showers unchanged.
- **Not blind:** the tool's own test had printed exits of the changed settings over 20 days before the freeze; no limit was touched after it.

**In plain words.** We asked whether one fault explains both the flickering showers and the missing small clouds. By our rule it does not: each has its own switch. But the first switch also spoils the cure of the second: if the missing mixing is turned on, it flickers in the same way. All this is a single column of air; it says nothing yet about the globe.

## 2026-12-24 (convection-switch) — Two switches stop the convection, neither as its source recommends; no common origin found (question 289; branch `convection-switch`)

A reading: code, records, papers. Nothing run, nothing changed, nothing proposed. All tables: `docs/plans/convection-switch.md`.

- **No or negative rain:** Frierson (2007, doi:10.1175/JAS3935.1, sect. 2c) goes on with a mixing that does not rain; to do nothing is his simplest comparison case. Our default does nothing (owner, 2026-11-22, because the Hadley cell collapsed over a prescribed sea; SPEC.md §9.4.4 gap still open).
- **Humidity trigger (85 %):** not in Frierson. It is SPEEDY's switch (eq. 8) without SPEEDY's strength (eqs. 12–13), which goes to zero at the threshold. Ours starts at full strength and dries away from the threshold. Built to cure dry winter sea air (it did not), switched on later for the cloud rows.
- **Common origin of the known limitations: not supported.** One-step showers and the cloud made from them: the trigger (shown in the column only). Missing shallow cumulus: the first switch. Air too dry at 10 m: neither, it was there before the trigger, and the paper's mixing would dry it further. Too moist at 850 hPa: the trigger a little (−1 of 18 points at 0.80). Storm index: open.
- **Convective cloud elsewhere:** the source of our logarithm (Slingo 1987) uses rain averaged over 3 h; we use one step. The Met Office (GA8, doi:10.5194/gmd-19-1473-2026) describes an on-off fault of the same kind, gave up the logarithm partly for that reason and smooths the heating over 45 min.
- **Cheapest test, prepared here; run since, see entry (convection-switch, 2)** (`docs/plans/convection-switch-test.md`)**:** the BOMEX column and the shower column, the two switches changed one at a time, noting which one acts. Expected (a guess): each fault answers to its own switch. The Hadley collapse of 2026-11-22 was seen with the mixing on and the trigger not yet built; the mixing with the trigger on has never run in 3-D.
- **Citation slip, corrected:** `docs/tuning.md`, row 2026-11-21, named `f07b.pdf`; Frierson's convection paper is `f07a.pdf`. A file name only, no number.

**In plain words.** The model's showers stop for two reasons. One is a humidity limit borrowed from another model, but without the part that lets the rain fade in gently; so it rains hard for one step and then not at all. The other is that where a shower would bring no rain, the model does nothing, while the paper it follows still stirs the air.
These are two gaps, not one. They explain the flickering showers and the missing fair-weather clouds. They do not explain why the air just above the sea is too dry.

## 2026-12-24 (time-step-convergence) — Does the column converge as the time step shrinks? Without clouds nearly, with clouds not proven; the showers never (question 285; branch `time-step-convergence`)

A reading; no scheme, constant or default changed, no 3-D run. Plan and limits committed before the numbers: `docs/plans/time-step-convergence.md` (results 8a–8c, list of per-step items 9, 3-D design 10). Test code `scm/tests_time_step.rs`, tool `tools/time_step_columns.py`, output `out/timestep` (not in git).
Eight columns, 300 days, last 200 read, 15 / 7.5 / 3.75 / 1.875 min, plain stepping (F) and the globe's leapfrog (L). Every way of stepping conserves energy to 1e-7 W m⁻².

- **The globe's "15 min" is 30 min for the physics** (leapfrog over 2 Δt): L at Δt equals F at 2 Δt within 0.25 W m⁻² of longwave without clouds.
- **Showers belong to the step.** One step long and a nearly fixed number of steps apart in every convecting column: 7.7, 15.3, 30.5, 60.8 showers per day (S5), each with half the water of the one before. Daily rain barely changes.
- **Means, 15 against 7.5 min (L):** dry, clear and gray columns: below 1 W m⁻². Two counted columns with clouds: fixed sea 0.2 to 0.5 W m⁻²; slab sea **longwave +4.7 ± 1.4, sunlight +2.8 ± 0.5, net −1.9 ± 1.1 W m⁻² at 7.5 min**, T_s −0.7 K: 15 min too coarse.
  Below 7.5 min the fixed-sea column with clouds does not converge (net changes 0.3, 1.0, 2.6), and in the gray column convection dies at the shortest steps (about 15 K warmer ground).
- **Cause:** the step of the physics, not leapfrog or filter (physics twice at 15 min gives 1.03 ± 0.03 of the change; the filter −0.20 ± 0.07). No single scheme can be named; boundary layer and convection both matter. "Condensation twice" cannot show anything, as it does all its work in the first call.
- **Found beside it (question 287):** convective cloud is made from the rain of the single step and so exists only in 6 to 8 % of the steps, at every step length. With the rain averaged over 2 h (test value) the fixed-sea column changes by −41 (longwave) and −98 W m⁻² (sunlight). A series over the step cannot show this. On the globe it should be smaller (11 % of the tropical sea rain is convective); not measured.
- **Weak points:** the first set of columns was not good enough (S1 leaves convection near day 220 to 260, H never convects); three steady ones were added after a pilot at 15 min, before the series. The 8 starts are nearly the same run, so the errors rest on the 20-day blocks. Part of the +4.7 is a change of state.
- **3-D design, not run:** one year at 7.5 min (30 + 365 days) from the gate's restart against its years 2–6; error ± 0.46 W m⁻²; "matters" if the net leaves the tuning's window (room upwards 1.18 W m⁻²). 5.5 to 7 h, crowded up to 22 h.

**In plain words:** we made the time step shorter and shorter in single columns of air, to see whether the answer settles. Without clouds it does, well enough. With clouds one column of two gives clearly different heat radiation at half the step, and at very short steps some columns tip into another state. Showers always last one step, however short it is.
The clouds of these showers blink on and off with them. How the clouds would look if they followed the rain of the last hours instead is a much larger question than the step itself. Whether the whole globe's balance depends on the step still needs one long run.

## 2026-12-24 (vegetation-tuning-reading) — Vegetation, land evaporation and the tuning: plants have no resistance in plan or code; vegetation makes the land evaporate more (question 290; branch `vegetation-tuning-reading`)

A reading: code, records, saved output, papers. Nothing built or run; steps 8–10 stay paused. All of it: `docs/plans/vegetation-tuning-reading.md`; tool `tools/vegetation_evaporation.py`.

- **Plan and code have no resistance of plants to evaporation.** The cover sets albedo, snow cover, roughness and the size of the water store.
- **With vegetation on, latent heat over pure land rises 62 → 73 W m⁻²** (X-BASE 39), rain 89 → 101 (GPCP 62). The evaporative fraction cannot be given: those runs did not save sensible heat.
- **Smallest published form:** r_a/(r_a + r_s) on Manabe's bucket (Milly & Shmakin 2002, eq. 25); one value for all plants, 67 s/m, fitted there to river runoff. By hand it takes 20 to 45 % off a wet surface at 10 to 20 °C, land of today to forest. What is left of that over a year is not known, because the soil re-wets.
- **Held map:** maps can be read today; holding one needs a trick (`years` longer than the run) or a small new switch. The map file does not exist. From the code, not tried.
- **What a tuning would feel** (records, the model's own map): net balance +2.6 W m⁻², cloud effect on sunlight −2.0, global rain 3.42–3.44 mm/day against the filter's upper limit 3.4.
- The four ways (without vegetation; held map; responding; resistance first) stand side by side in the plan, facts only. **The choice is the owner's.**

**In plain words.** In our model plants drink from a deeper store but never close their pores. So a green Earth evaporates even more than our bare one, and the bare one already evaporates too much. A simple published brake exists. How much it would help over a whole year, we do not know yet.

## 2026-12-24 (plant-resistance-year) — A resistance of plants would lower the year's evaporation of land, by 5 to 14 of an excess of 24 W m⁻²: by the rule "undecided" (question 292; branch `vegetation-tuning-reading`)

Offline bucket on the saved gate year; no model run, no model code. Plan with limits committed before the first number (f779fb1), tool reviewed: `docs/plans/plant-resistance-year.md`, `tools/plant_resistance_year.py`, `tools/europe_spring.py`.

- **Validation met** (r_s = 0, limits 5 % and 0.05 of question 254b, nine groups): all land 62.9 → 64.0 W m⁻², runoff share 0.28 → 0.29. Worst: 60–20° S, +5.0 %.
- **67 s/m, all land:** −8.2 W m⁻² with the air held, −4.6 with a rough answer of warmer, drier air; with r_a halved (day, unstable air) −13.7 and −6.0. Reading: a quarter (6) in all four = worth it, below a tenth (2.4) in all four = not. So **undecided**.
- **Runoff share of land rain** 0.29 → 0.34 to 0.44; reference 0.37. It falls on wet land (−8 to −23) and north of 50° N (−8 to −20), hardly on dry land (about −1 to −2).
- **Left out:** less recycled rain would enlarge the fall; a stronger pull of warmer, drier air would shrink it. No bound in either direction. No dormancy in winter.
- **Europe in April, 130 against 38:** net radiation is right (94 against 91). The bucket is full (β 0.95), from twice the observed winter rain, not from snowmelt. 82 of the wet demand of 133 come from the air: it is warmer than the ground and gives it 38 W m⁻², at 86 % relative humidity, so it is mild, not dry. The resistance takes 29 to 52 of the excess of 92 (r_a 75 s/m). Question 196 has the mild, wet winters.

**In plain words.** A brake on the plants would help, but it would not cure. Over a year it removes roughly a fifth to a half of the surplus evaporation, mostly on wet and northern land, and that water would run into the rivers as it should. In Europe's spring the larger part of the surplus comes from winters that are too mild and too wet, and a brake on plants does not repair those.

### 2026-12-31 — Vegetation side line, V4 and V5: a switch that holds a given cover; steps 8 to 10 ready to start, not started (branch `vegetation-side-line`)

Allowed by the owner on 30 December. No coupled run, nothing switched on, no default or criterion changed. Steps 8 to 10 stay paused.

- **V4, `[vegetation] coupling = "fixed"`:** holds the cover of `init` or of a restart that has vegetation. Refused: with `init = "diagnosed"` (gives no cover), a restart that still waits for its diagnosed start, a coupled run going on from a held run's restart.
- **Bit for bit** (measured, 1 thread): `scripts/regress --against origin/main` PASS, six cases and today's Earth against its anchor; vegetation on with the two old couplings, test world, 14 days on a 6-day orbit: 387 files each, all equal to main's but the git hash in `meta.json`.
- **Held:** 13 days on a 6-day orbit: the cover does not move by a bit, and the model state equals that of the old trick (`years` longer than the run); a restart goes on bit for bit.
- **V5:** `tools/veg_steps.py` makes the cases from the winner's own cases, runs them in yearly pieces, stops at 24 h of computing, applies either stopping rule; the plan `cases/bench/pv/steps8to10.plan.json` has every open place as `null` and is refused until they are filled. Expected results as ranges with their source, marked untuned: `docs/plans/vegetation-steps-8-to-10.md`. `tools/veg_compare.py --cover FILE` scores a cover from a file.
- **Trial with the real model, T21, a "year" of 3 days** (map 6, score 2, test world 6 pieces; 14 minutes on one thread): cover after each jump equals the rule on its own climate to 3e-16; the held cover equals the map's. Water closure in the 3-day windows up to 1.6e-3 mm/day on Earth and 5e-3 on the test world, of both signs, bare, moving and held alike; energy up to 0.09 W/m². *Says nothing about climate.*
- **Review (`/code-review` medium):** ten findings, all in `tools/veg_steps.py`, all mended and most with a test (a day cut to one decimal from year 28 on; a model left alone by a killed runner; the model's own end after 20 jumps; one plan for all jobs of a folder; files cut by a power failure). **None in `tools/veg_fixed_climate.py`; no number of V1 to V3 changes** (their logs repeat word for word).
- **Checks:** `scripts/check` OK (release, 1 thread); `tools/test_veg_steps.py` OK.
- **Not done:** no T42 trial; the rule `mean` was tried with the real model only up to its first true mean, going on from one is tested with the stand-in.

**In plain words.** The vegetation can now be held still, which the scoring of a green Earth needs. The big runs are prepared down to one command each. They wait for the tuned Earth, for the owner's word and for the owner's choice of when a map counts as settled.

## Open questions for the owner

320. **The search for the cloud top in the convection scheme stops at the first level without buoyancy, even after a rounding error of buoyancy near the ground** (known fault, `physics/convection.rs`, in every case with this convection; found 2026-12-26). In a column over 285 K sea it ends the showers at a CAPE of 4 · 10⁻¹³ J/kg.
     In 13 snapshots of the tropical sea another search (most cumulated buoyancy) would let a third fewer points convect (28.5 to 18.6 %, trigger off), which hold about a fifth of the convective rain. Not repaired by itself (it would change every planet); mended only inside the new design.
315. **The land's skin swings from step to step when the time step is long** (known fault of today's model, no repair now; found 2026-12-26, question 313). Ten days of drying in a column with held air: evaporation differs from that at 7.5 min by at most 0.2 % at 15 min, 2.1 % at 30 min, 7.2 % at 1 h.
     Probable cause, read in the code and not tested: the exchange coefficient is taken from the skin at the start of the step. With answering air not tried. **Who is touched:** no judged planet case that was looked at runs above 20 min (Ben 1's sensitivity run, item 7 at 54° and item 9 ran at 20 min by their output; item 1 at 10 to 20); 20 min measured later the same day: within 0.5 % of 7.5 min in all nine suns (branch `plant-resistance`, db7ed4a).
     3-D cases at 30 min are sea-only or dry-core tests (`ape_control_t21`, `f07_*`, `held_suarez_t21`, `tidally_locked_t21`); with land only the column tests `dry_land_diurnal`, `snow_melt` (30 min) and `stiff_land` (1 h).
     **Correction, 2026-12-26, 20:55:** the 3-D leapfrog solves the surface over **two** steps: an Earth run at 15 min works at 30, a T21 case at 20 min at 40. With the model's own stepping the column differs from 7.5 min by at most 0.77 % at 15 min and 0.99 % at 20 min (plain column at 30 min: 2.1 %). Of the judged planet cases only THAI Ben 1 has land; it runs at 20 min and is dry, so its evaporation is none and the size for its heat flux is not measured.
295. **The ozone heating of the high air is too weak** (known fault, nothing ordered; tied to a new longwave attempt.) At 7 hPa 0.44 against 2.71 K/day in RRTMG, at 14 hPa 0.76 against 1.71 (offline, `docs/progress/P6.md`, question 25, 3a). Today's weak longwave cooling probably hides it; the longwave information year does not contradict that.
**Radiation less often than every step (2026-12-24, `radiation-interval`; plan `docs/plans/radiation-interval.md`; answers to 243b):**
- **270. Build the extended key (off by default, about 165 lines)?** The other choices: test the key as it is (it skews mornings and afternoons), or leave radiation at every step. *Recommended: build the extension, columns first.* **Coordinator, 2026-12-24, after the advisor: yes, build and columns; no 3-D run yet.** Conditions: plan, section 7.
- **271. Tie the interval to model steps and to the sun's travel (at most 15°), not to hours?** On Earth at 15-minute steps that is one hour; with a 6 h day it is every step. SPEC.md already says `every = N`; the code says `interval`.
  *Recommended: yes; the old key stays readable.* A line in SPEC.md would need the owner, only after a pass. **Coordinator, 2026-12-24: yes; no SPEC.md text now.**
- **272. Are the limits accepted as written (plan, section 4), and may the runs take about 30 h at 4 threads?** Several limits are my own choice and marked so. *Recommended: yes, columns first; the 3-D runs only after a second go.*
  **Coordinator, 2026-12-24: yes, with a row more (power at the call periods, ratio ≤ 1.5) and a list of rows that must be judgeable** (plan, 7.3 and 7.4).
- **273. Turn the diagnostic `cre_split` off in long coupled runs?** It changes no climate and solves the cloudy radiation a second time. *Recommended: yes, for new long runs; gates keep it.*
  **Coordinator, 2026-12-24: not decided here.** Most of our readings need the cloud effects. Noted only as a way to save time in long coupled runs.
  Fact from the code, for that decision: the total cloud effects (`olr_cs`, `asr_cs`) do not need the key; only the split into convective and layer cloud (`olr_nc`, `asr_nc`) does.
- **274. Correct the cost statement in the longwave plan (× 2.7) now, or after the measurement on a quiet machine?** *Recommended: name both base steps now, the final number after the measurement.*
  **Coordinator, 2026-12-24: yes,** through the longwave plan's own worker, not on this branch.

Latest ruling each; history in [open-questions.md](progress/open-questions.md), closed ones in
[closed-questions.md](progress/closed-questions.md).

248. **The least roughness for the wind's push, 1.5e-5 m, is an Earth length** (for the owner, not urgent). Sources use 0.11 ν/u*, ten times more at 0.1 bar. It changes momentum, which this repair must not. *Recommended:* record it; no change now.
     **Ruled 2026-12-24 (coordinator): recorded, for the owner, later.**
249. **Too little heat in light wind and unstable air** (for the coordinator). The Louis function, not the roughness, is the larger part. *Recommended:* record it as a limit of this repair; no second repair in this line.
     **Ruled 2026-12-24 (coordinator): recorded as an open item under 238;** this repair removes only a part.
253. **Are the Bushland lysimeter files to be used as they are?** (for the owner.) They are published as CC0, but a sheet inside asks those who use them "for scientific research" to contact the authors and invite them as coauthors. **Proposed:** use them for this internal test, cite them, commit no data; if a paper is ever written, contact them first. Nobody was contacted. **Ruled 2026-12-24 (coordinator): internal use, cited, no data committed; contacting the authors is for the owner.**
265. **Is the land's one roughness of 0.1 m right for bare ground?** (for the owner; entry "2026-12-24 (bare-ground-roughness)".) Finding only: too rough for heat by the sources read (10 mm in the model, 0.13 mm in ECMWF's table for deserts), open for wind because of unresolved hills. It lowers the land's sensible heat by up to 6 W m⁻² (2 if the skin answers) and does not explain the missing day-night range. A change would be a change of a default, so it is the owner's; roughness by ground cover already belongs to the vegetation work. **Recorded as a known limitation (owner, 2026-12-24).** Open: whether to change it; proposed: with the vegetation work.
285. **Does the physics converge as the time step shrinks?** (coordinator; entry "2026-12-24 (time-step-convergence)".) Read in the column, result accepted by the coordinator. Without clouds nearly, with clouds not proven; the length and number of showers never. *Open:* the reading on the globe (one year at 7.5 min, designed in `docs/plans/time-step-convergence.md`, section 10): **done 2026-12-25 (section 12): the net at the top does not matter (−0.35 ± 0.46 W m⁻²); longwave (+1.3 ± 0.5) and sunlight (+0.9 ± 0.9) undecided, in the tropics the longwave changes (+3.0 ± 0.9).** *Open:* a third step length, for the coordinator to decide. The rain forms are not read again at 7.5 min (question 278).
287. **Convective cloud is made from the rain of a single time step.** (entry "2026-12-24 (time-step-convergence)"; `physics/clouds/mod.rs` 240 and 375.) It exists only in the steps in which convection is on, 6 to 8 % of them in the column, at every step length. With the rain averaged over 2 h (a test value) a column over a fixed sea changes by −41 W m⁻² in longwave and −98 in absorbed sunlight. **Globe, 2026-12-25** (`docs/plans/time-step-convergence.md`, 12): the present convective cloud changes the net by −0.5 W m⁻² at 15 min and −0.3 at 7.5; made from the 2 h mean rain it would push by a further −1.7 at once (sunlight −2.4, longwave +0.65), without any answer of the model. No proposal.
     The size on the globe is not measured. **Open, reading only, no repair proposed.**
235. **P7, question 168 (a): is the clouds' longwave contrast the cause of the warm poles at 54°, or their consequence?** (for the coordinator; entry
    2026-12-22 (4)). In the annual-mean account of the 54° run (not equilibrated) insolation, albedo and transport do not favour warm poles; the clouds' longwave effect (+27 W m⁻²,
    estimate) and the drier equator (+11) do. Not excluded: the seasonal distribution of the sunlight, which may drive both. Deciding measurement: one 54° run in which the longwave radiation sees the same clouds at every latitude (a diagnostic
    key, off by default, to be built; or an existing one if there is one), to equilibrium. A cheaper first step, no new code: one more year per case from the day-7200 restarts with the
    clear-sky and surface fluxes as monthly maps (about 25 minutes each at 4 threads), which turns the estimates of the entry into measurements. Neither is started. Nothing waits on it.

198. **Information: below-ground extrapolation and a near-surface lapse rate along terrain** (entry 2026-12-21 (2),
    coordinator rulings 2 and 3). Opened 2026-12-21. Read the sources before any change.
    - (a) The sea-level reduction follows the model's own Γ. Over the winter ice sheets that Γ is an inversion,
      filled in from the surrounding cells, so the "sea-level" temperature differs from the old 6.5 K/km display by
      up to **41 K (Greenland, January)** and **38 K (Antarctica, July)**.
      - Wanted: a sourced method for extrapolating below the ground surface, for example the reductions used for
        sea-level pressure and temperature in operational analyses. Read it before changing anything.
    - (b) The model's free-air Γ (tas to 850 hPa) makes the station bias worse: rms 2.42 → 2.69 K over 35 stations, and
      2.68 → 3.51 K at the 12 with |Δz| > 300 m.
      - A single fitted 2.09 K/km would do better (2.31 / 2.50 K). It is reported only and never used: using it would
        be tuning to Earth.
      - The surface temperature lapse rate along terrain differs from the free-air one. A sourced near-surface scheme
        is the candidate for the next Earth tuning, not now.
202. **P10 G2: speckle where the coasts' warp folds** (entry 2026-12-19 (2)). With moves of up to a cell, the
    displacement δ changes faster than a pixel per pixel in places, and the relief near margins gets pixel-scale
    speckle (heights taken from up to a cell apart). Options: **(a)** limit the warp to fold-free (|∇δ| ≤ 0.5 per
    pixel, by clipping the noise's finest octaves where the cap is large), which may change the fitted level, refitted
    once; **(b)** leave it to steps b and c (erosion smooths part of it); **(c)** smooth the displaced heights by one
    pixel. My recommendation: (a).
    **Closed on 2026-12-31 (question 447):** obsolete for the new `--fine`, whose shift cannot fold (steepness at most 0.88 on nine seeds); it remains for `world remap --coasts` on the older form.
182. **PV: the glacier criterion never fires on a cold start** (entry "2026-12-20 — PV in 3-D", R8 correction of
    2026-12-21). The snow cap of 5000 kg/m² is not reached in decades (Antarctica 454 kg/m² at day 1440); a remedy would be
    general physics from a sourced paper, never an observed map. Recorded, not fixed. Open.
181. **PV: snow-covered forest too dark; ground snow through canopy gaps not modelled. First-ranked limitation of the
    PV scheme** (entry 2026-12-20 "PV in 3-D: …", ruling 3 and ruling 4). The model's visible albedo of snow-covered
    forest cells is 0.128 (from its formulas on monthly means). MODIS gives 0.36 for evergreen needleleaf and 0.39 for
    mixed forest at 0.47 µm (Moody et al. 2007, RSE 111, 337). The tree part sees snow only on the canopy,
    d/(10 z₀ₜ + d) (BATS p. 45). Snow masking carries +1.54 of the +4.53 W m⁻² of clear-sky SW over land (ruling 5).
    **Ruled (coordinator for the owner, 2026-12-20):** no fix and no tuning now. The remedy comes later as its own step:
    a design note from published schemes, not invented. Candidates to read and transcribe (PDFs into
    `/home/blue-whale/Projects/ToyClimateModel/out/papers`):
    - Essery (2013), GRL 40, 5521–5525, doi:10.1002/grl.51008 (forest snow-albedo masking fitted to MODIS);
    - Roesch et al. (2001), Clim. Dyn. 17, 933–946, doi:10.1007/s003820100153 (ECHAM's snow cover fraction and forest
      masking);
    - the CLM technical note (canopy snow interception, gap fraction).

    Nothing built. **Design note written 2026-12-21** (`docs/plans/q181-snow-masking-note.md`, from the CLM5 technical
    note) and **updated 2026-12-21 (3)** with Essery (2013) and Roesch et al. (2001), supplied by the owner: options
    ranked G (gap fraction / sky view, Roesch eqs. 8–10, 16 = Essery eq. 2; unfitted bias 0.02, RMS 0.07, r 0.88 against
    MODIS, Essery Table 2) > A (CLM two-stream) > I (interception store) > F (fitted α_s) > E4 (ECHAM4). **Proposed:** G
    with canopy snow off, as a future step, off by default, after column tests; k and LAI from an opened source, labelled,
    never fitted to MODIS while Earth is frozen. One-general-model check passes (no Earth-only input).
    **Ruled (coordinator, on the owner's delegation, 2026-12-21):** (1) design chosen: **option G** (sky view / gap
    fraction, Roesch eqs. 8–10 and 16 = Essery eq. 2), canopy snow off: best unfitted skill in Essery Table 2 (bias
    0.02, RMS 0.07, r 0.88), no new state, two bands kept; I and A only as later add-ons if G's residual needs them; F
    (an Earth fit by construction) and E4 (the scheme Roesch replaced) rejected. (2) When: built after the PV verdict
    (jumps 5–6), as its own PR, behind a key off by default and bitwise neutral when off; single-column tests first;
    switching it on is an Earth-retune decision (it changes the energy balance). (3) k·LAI sets the answer (0.06–0.32 in
    the hand calculations): a sourced, general value is needed before any build; open Verseghy 1991 (CLASS) and Roesch
    & Roeckner 2006 for k and LAI per tree type and label the choice; never fit to MODIS; if no general value can be
    sourced, G stays a design. (4) Ruling 7's check closed as information (PV-off land 0.227 brighter than every
    snow-free forest class; the model's tree type 0.03–0.06 above evergreen needleleaf; tropical grass darker than Gao):
    all to the Earth retune list, item 4 (land surface); no default changes. **Ruled.**
168. **P7 item 7: two points left by the obliquity series** (entry 2026-12-22 (3)). (a) Physics, open: at 54° equator and poles absorb the same sunlight,
    yet the poles are 16 K warmer under 3.6 times the water vapour; the equator at 60° and 90° is 14–16 K colder than in Linsenmeier et al. Next step:
    a budget of the longwave and the heat transport on the saved runs, before any change. (b) SPEC.md §9.5.2, **for the owner, nothing waits on it:** a world whose
    sea ice sits at the 3 m cap exports heat steadily through the cap (0.48 W m⁻² at 0°), so the ±0.3 W m⁻² test may never pass however settled
    the climate is. The rule was applied as written; should that flux count as known when the test is made?
124. **P8 step 6: the Holdridge chart** (entry 2026-12-18 (2), step 6). Holdridge (1966, Adansonia 6, 199–203; fetched)
  gives the biotemperature rule but not the chart's numbers. These are the guide lines of biotemperature, annual
  precipitation and PET ratio, the PET constant (58.93 from memory) and the life-zone names. The 1947 paper (Science 105,
  367–368) returned 403, and *Life Zone Ecology* (1967) was not found. *Asked:* put Holdridge 1947 or 1967 into
  `out/papers`. Until then `holdridge` is "not available" and `biotemperature` is written.
125. **P8 step 6: the Whittaker polygons are a secondary digitisation** (same entry). They come from plotbiomes (MIT),
  after Ricklefs (2008), Fig. 5.5, after Whittaker (1975), with the source and licence in `tools/whittaker_biomes.json`.
  *Asked:* accept them, or supply Whittaker (1975) or Ricklefs (2008) to digitise from.
126. **P8 step 6: the tolerance of "at the cap" for `glacier`** (same entry). SPEC §9.4 says "at the cap in every month
  of the climatology", but monthly means of snow water stay just below the 5000 kg m⁻² cap wherever some snow melts in
  summer. On eq6 the count is 14 cells at 4999.9, 128 at 4999.5, 330 at 4995, 415 at 4950 (1 %, the default; 412 on
  land) and 497 at 4500. *Asked:* confirm 1 %, or give another tolerance (`--glacier-tolerance`).
127. **P8 rivers: the routing misses the Congo and the Lena stations** (entry 2026-12-18 (6)). Dai & Trenberth find each
  river by its farthest downstream station, and two of those stations are not on the model's river:
  - **Congo:** the 0.25° routing on the averaged relief fills the Cuvette Centrale as one depression and spills it at its
    lowest rim, to the northwest. The model's Congo (93,698 m³/s) reaches the sea in Gabon at 1.1°S, 9.4°E. Kinshasa
    lies on a side basin of 1,461 m³/s.
  - **Lena:** the routed main stem reaches the sea at 120.4°E, west of the real delta. Kusur (127.4°E) lies on a stream
    of 73 m³/s.
  - At the heightmap's own 1/12° the Congo is still diverted (Kinshasa 1,709 m³/s), so resolution alone does not fix it.

  This is the relief and the routing, not the model's climate: the climate's runoff reaches the sea, by another way.
  The row passes (7 of 10, SPEC needs 7).

  Options:
  - (a) Leave it (recorded).
  - (b) "Stream burning": lower the relief along an observed river network before routing. This needs a network dataset
    (for example HydroSHEDS; not fetched, licence to check) and works on Earth only, so other worlds would keep plain
    routing.
  - (c) Breach rather than fill depressions (Lindsay 2016; from memory, not fetched): a published variant of
    Priority-Flood that cuts through the lowest barrier instead of filling the basin behind it.

  Expected, not tested: (c) would route the Congo through its gorge if the gorge is the shallowest cut. Needs the
  owner.
192. **P8 step 9: the station rain is a sampled 15-minute rate, not an hourly mean** (`tools/step9_stations.py`
  docstring, 2026-12-19). `stations.rs` samples the state at each hour, so `precip` is the latest physics step's rate;
  the generator's fit absorbs the difference between that and a 60-minute mean. Recorded as a limitation of the
  station output; no change asked (an hourly accumulation in the station output would change the model's output code,
  owner rule 4). **Open, for information.**
118. **P8: which temperature mean the downscaling keeps** (entry 2026-12-18, P8 tools steps 1–3). The precipitation keeps
    every cell's mean exactly (SPEC.md P8 row, 1e-6 relative). For temperature the tool keeps the mean of the temperature
    *reduced to the model's height* (the guide's wording); the mean at the real relief then differs from the model's value
    by Γ times the cell's mean of (z_fine − z_model), up to 15 K at the Altiplano, because the model's orography is filtered.
    Keeping the mean at the real relief instead warmed the valleys (Po valley 28 °C in July). Proposal: accept the first as
    what "cell means preserved" means for temperature. Nothing waits on it.
2. **Station time series and a procedural-terrain milestone** (scoping answers in
   `docs/design-decisions.md`; both extend the SPEC). Owner (2026-11-23): no decision now.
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

## 2026-12-25 (globe-step-year) — One year of the globe at half the time step: the net holds, its parts shift (question 285; branch `globe-step-year`)
- **Run:** T42, gate's case with 7.5 min from the gate's restart, 30 days thrown away, one year read against the gate's years 2–6; 60-day twin at 15 min. Exit code 0 for both. New diagnostics, off by default, state bit for bit unchanged: `[climatology] step_stats`, `[clouds] conv_probe`, `[convection] exit_probe`. Limits and readings written before (`docs/plans/time-step-convergence.md`, 10 and 11), result there in 12.
- **Net at the top: 2.49 against 2.84, −0.35 ± 0.46 W m⁻²: does not matter.**
- **Longwave +1.27 ± 0.54, sunlight +0.95 ± 0.93: undecided** at the limit of 1; they cancel in part. 20° S–20° N: longwave +3.0 ± 0.9, changes. Air a little drier aloft, convective rain −20 %, all rain +1.9 %.
- **Showers:** over the tropical sea 1.55 and 1.54 steps long, so half as long in hours. **98 % of the stops there are made by the humidity trigger.** Over all steps "no rain" (P_q ≤ 0) keeps convection off 69 % of the time.
- **Convective cloud:** its part of the net is −0.49 (15 min) and −0.33 W m⁻² (7.5 min). From the 2 h mean rain: −1.7 more at once; a sketch, no proposal.
- **Finding beside it:** main no longer repeats the gate bit for bit from its cold start (round-off size at step 2, between e1153d64ab0a and 847eb37dba95). The vegetation folder's worker traces it.
- Rain forms are not read again at 7.5 min (coordinator, question 278).
- *In plain words:* We ran the model Earth for a year with a time step half as long. The heat balance at the top stays the same within the usual difference between years, so the balance does not hang on the step. But two changes cancel in part: more heat goes out and more sunlight comes in, mostly in the tropics. The rain showers of the tropics last one or two steps whatever the step is, so they are made by the calculation and not by the weather. What cuts them off is almost always the rule that the lowest air must be more than 85 % humid.

## 2026-12-28 (longwave-ozone) — Design of the last attempt at the longwave, with the ozone (questions 340–345; branch `longwave-ozone`)
- **Design only:** `docs/plans/longwave-ozone.md`, readings `longwave-ozone-readings.txt`. No physics code, no 3-D run, no unseen column opened, no default, criterion or tuning changed. The rule is a proposal; the coordinator freezes it. The form is still NOT PASSED.
- **Misses, causes (measured, seen columns):** CO₂ 1600 → 3200 ppm in moist tropical air +0.71 of 0.70 W/m²: one CO₂ strength per interval in 850–1080 cm⁻¹ (+0.35 and +0.55). Cooling above 50 hPa on the 104 design columns, 0.66 of 0.5 K/day: two thin, hot, wet columns carry 60 % of the squares, reason unknown.
- **Main finding:** the 54 terms are partly right by errors that cancel. Three CO₂ strengths in the window cure the doubling (−0.40) but show an error of −4.8 and −4.7 W/m² in 500–580 and 760–850 cm⁻¹; dry largest then 9.3 of 8 and 13.4 of 12.
- **Proposed:** finer only in those intervals, about 75 terms (cap 80), cuts from spectra alone, two candidates, no adjustment. First stop 4 January. Chance of passing all by 25 January about one in three (a guess). Cost 2.5 to 2.8 times today's step (estimate).
- **Ozone:** the sunlight heating at 7 hPa is 0.45 against 2.74 K/day in RRTMG. Place and strength are both wrong; eight published bands (Chou & Suarez 1999) at the real height give 2.67, nothing fitted. On the information year's own columns ozone in sunlight and longwave adds +0.52 K/day at 23 hPa, very roughly +14 K of the 19 K missing there, and about +2 K at 50 hPa.
- **For the owner before the rule is frozen:** SPEC P3 criterion 2 is missed by line by line itself, 8.35 of 8 W/m² (question 340); whether the 104 design columns may stop counting (341).
- *In plain words:* We looked for the reason why the new heat-radiation formula just failed its practice. Part of it is found: in one part of the spectrum the formula treats strong and weak carbon dioxide lines as if they were all alike. Mending only that shows a second error that it had been hiding, so both must be mended together, and the formula gets slower. The ozone in our model sits too low and absorbs too little ultraviolet light; a published table repairs that almost exactly. We propose one more week of work with a firm stop on 4 January. One limit in the plan is missed even by the exact calculation, and only the owner can decide about it.

## 2026-12-28 (longwave-ozone, 2) — Ozone lines, cuts from spectra, reviewed tools; the rule text ready to be frozen (questions 340–345 decided; branch `longwave-ozone`)
- **The rule is NOT frozen.** Text: `docs/plans/longwave-ozone.md`, section 6, with the advisor's decisions of 17:43. No column, seen or unseen, was read with the new cuts.
- **Ozone lines: here** (HITRAN2024, 950–1200 cm⁻¹, 67 152 lines, not in git). The first report was wrong that the download broke off: the file was complete.
- **Cuts of B1 (75 terms) and B2 (69), from spectra alone, 17:48** (`tools/lw_b_cuts.json`). The error of the CO₂ transmission falls from 1.39 / 1.13 / 0.52 to 0.18 / 0.16 / 0.13 W/m² in the window and from 1.44 / 1.07 to 0.24 / 0.20 in 500–580 and 760–850 cm⁻¹.
- **Do the first numbers repeat?** All tables digit for digit, but for what the code review repaired (six findings; plan, section 10). One row turned: three CO₂ strengths in the window miss the heat to the ground at 20–40 kg/m², −1.526 of 1.515 (before: −1.494, met).
- **Today's scheme against line by line on the 378 columns of P3:** 8.73 of 8 W/m² outgoing, missed; 6.83 down, met. The 54 terms 2.96 and 2.78.
- **On the 104 design columns the 54 terms are worse than today's scheme in 4 of 74 measures,** two of them real steps back (CO₂ 1600 → 3200 ppm), one where today's scheme is right by chance to 0.01 W/m².
- **Earth gate, one year, known runs:** today's scheme and the 54 terms both pass 17 of 19 rows of P5 (snow and cost missed). No counted row could be tripped by −2.5 W/m² at the top.
- **Ben 1 for ten "years":** 4026 days, about 21 h at 2 threads with 75 terms (estimate); fits before 22 January.
- *In plain words:* We now have what the next step needs: the ozone data, and the new division of the carbon dioxide lines, made without looking at a single test column. We ran all of today's first, hasty calculations again with cleaned and checked programs. Nearly every number came out the same; one that had just passed now just fails, and we say so. The rules for passing or stopping are written down and wait for the last look before they are fixed.

## 2026-12-28 (longwave-ozone, 3) — The last longwave attempt misses two counted entry rows: stop (rule frozen as 6fdcb37; branch `longwave-ozone`)
- **Read once for each candidate, B1 (75 terms) and B2 (69), tools and tables committed before (7457dc3), nothing adjusted.** Full table: `docs/plans/longwave-ozone.md`, section 11; output as it came: `docs/plans/longwave-ozone-entry/`. The unseen columns were not opened. No default, criterion or tuning changed.
- **Missed, E2:** in 46.1 % (B1) and 42.5 % (B2) of 2000 redrawn samples of the seen columns a row of the owner's four parts breaks; limit 15 %; the 54 terms 32.9 %. The rows are the heat to the ground at 20–40 kg/m² of vapour (B1 −0.91, B2 −1.45 of 1.515 W/m²) and above 40 (+2.01, +1.42 of 2.083).
- **Missed, O2:** longwave heating by ozone at 7 hPa, +0.17 K/day on the globe and +0.19 in the tropics against RRTMG, limit 0.15; the same for both. Cause not known (an explanation given here first is withdrawn, see entry 4).
- **Met by both:** all 110 rows of the judging on the seen columns (the doubling row now −0.29 of 0.70, was +0.71), K1 (0 of 71 missed), polar columns of the 54 degree planet, Ben 1's air (+0.63, −0.45 W/m²), air of 137 K. O1 met (largest 0.105 K/day). O3 not tested, no ozone in the program.
- **Tables** reach down to 116 K; the 54 terms' own values came out again at three states in each interval. On made-up air down to 125 K they change the heating by at most 0.019 K/day. Ozone from 67 152 lines, three classes; 892 lines had no width in air and got the mean one.
- **Code review (medium):** six findings, five repaired before the reading; the sixth (the judging tool cannot build B1 or B2 yet) matters only if a judging is ever ordered.
- **Known weakness:** thin, hot, very wet air above 50 hPa, 0.66 K/day rms, unchanged, cause unknown. **Open road:** a new form with few terms by the published method (Hogan & Matricardi 2022).
- *In plain words:* We tried the last repair of the heat-radiation formula. On our practice columns it now passes every single test, for the first time. But for the heat that moist air sends to the ground it passes so narrowly that with a slightly different set of practice columns it would fail almost every second time. The rule, fixed beforehand, allows one in seven. So we stop here and do not open the columns kept aside for the final judgment.

## 2026-12-28 (longwave-ozone, 4) — Final word of the longwave attempt; choice D read from the papers alone (branches `longwave-ozone`, `longwave-ozone-record`)
- **Final word** at the head of `docs/plans/longwave-ozone.md`: verdict, cured, cost, known weakness, changed rows, open road. The stop is confirmed; the unseen columns stay closed.
- **Choice D** (`docs/plans/longwave-choice-d.md`), Hogan & Matricardi 2022. No column of ours computed. From the paper: 32 terms give 0.11 K/day rms from the ground to 4 hPa and 1.38 W/m² rms for the heat sent to the ground; more terms gain little. Speed about 1.6 times today's step (estimate).
- **Found:** a finished table with 32 terms is published with ecRad (Apache 2.0). It ends at 1.1 bar and 32 g/kg of vapour, and is trained on Earth's air with CO₂ up to 2240 ppm.
- **Cost (estimates):** half a day to read that table on the seen columns; 2 to 3 worker days and 15 to 20 machine hours to have it in the model; a table for all our planets 6 to 10 days and 50 to 150 h more (guess). The authors' own data (700 GB) do not fit on our disk.
- **Correction (code review of `tools/lw_ozone_why.py`, three findings):** the statement that the miss of O2 is RRTMG's side and not the form's is withdrawn. The check behind it had the opposite sign (form 0.21 K/day below RRTMG in bare air; 0.19 above in row O2), so it looked at something else. The cause of the 0.17 K/day at 7 hPa is not known. The verdict does not change.
- **This record holds documents and readings only.** Tools, tables of strengths and four outputs stay on the branch `longwave-ozone`. The six branches with such tables carry a notice since today: sources, AER's terms word for word, research use only, not under the MIT licence.
- **For the owner:** wait or tune now. Proposal: read the published table for half a day first, then decide.
- *In plain words:* We closed the last attempt with a one-page verdict. Then we read how the European weather centre builds fast heat-radiation formulas. Its formula for the Earth is free to use and could be tried on our practice columns in half a day. It would not serve thick or very wet air, and a version for all our planets would take a week or two. The owner decides whether the tuning waits.

## 2026-12-28 (energy-smoothing-repair) — A temperature smoothing that keeps the energy: form found, pass rule written, nothing built (questions 332, 350–352; branch `energy-smoothing-repair`) — CHECKPOINT 1

Owner's decision 3 of 28 December. Papers and saved states only; no build, no run, no default changed. Plan and rule: `docs/plans/energy-smoothing-repair.md`; tool `tools/energy_smoothing_forms.py` (no code review yet), with `made_energy_restart.py` and `made_energy_read.py` from branch `investigation-dry-planet`.

- **Form:** the smoothing written as a flux weighted with surface pressure (Becker and Burkhardt 2007, eq. 38, p. 1443). Its extension from their ∇² to our ∇⁸ is ours. No constant, nothing of Earth, any smoothing time.
- **Offline, last smoothing step of saved states, energy made in W m⁻² (today / CAM's correction / flux form):** high land +0.320 / +0.598 / −0.0001; no land +0.103 / +0.003 / 0; rotation 4 +0.365 / +0.324 / 0; Earth T42 +0.016 and +0.028 / +0.130 and +0.200 / 0.
- **So CAM's pressure-surface correction, the one first named for this repair, does not keep energy** and would make high land worse.
- **The added term is small** (0.2 to 2 % of the smoothing) and the smoothing alone has no growing mode, from 1 s to 12 h and with relief × 3.
- **Expected on Earth T42:** −0.018 becomes −0.03 to −0.05 (estimated); two small faults partly cancel there today. The rest of the made energy stays unexplained.
- **Cost:** about +8 to 10 % time per step on Earth T42, +20 % for the dry core (estimated by counting; my "a few %" was too low).
- **Open:** 350 (this form in place of CAM's), 351 (one false word on the Earth sheet), 352 (owner, later: longer Earth runs and SPEC.md line before a default).

**In plain words.** Blurring the temperature made a little heat, because thin air was counted like thick air. In the new way the heat only moves from one place to its neighbour, so none can appear. On saved weather of all our worlds it works. Now it has to be built and tried inside the model.

## 2026-12-28 (energy-smoothing-repair, 2) — The flux form is built, switched off; stage A stopped at its first missed row, A0 (questions 350, 351, 353; branch `energy-smoothing-repair`)

Plan frozen first (10ef249). Numbers: `docs/plans/energy-smoothing-repair.md`, sections 6a and 6b. No 3-D run except the 5-day resting test. No code review, no `scripts/regress` yet.

- **Built:** `[diffusion] conserve_energy` (default off) in `primitive/tdiff.rs`.
- **Energy per level holds clearly:** 0.014 to 0.016 % of what today's form makes (12 h, 2.4 h, 10 min), 0.098 % on a CO₂ planet of 3 bar with steep relief; limit 1 %. Resting air over a mountain 0.553 m/s (today 0.555).
- **A0 missed: 2.3e-8 against 1e-9.** Measured reason: the sum over the model's grid is not exact for p_s. On a grid twice as fine it is 2e-16. The limit was mine and was wrong for this grid. Nothing was adjusted; the test is left failing. Question 353 to the coordinator.
- **Vapour:** Earth and the high-land world do not smooth it at all, so no water is made there. Test cases with humidity in waves make 0.0005 to 0.0007 mm/day (limit 1e-3).

**In plain words.** The new blurring is in the program, switched off, and in its energy test it does what it should. One of my checks asked for more digits than the coarse grid can give, so it failed. The rule says stop and ask, not change the check myself.

## 2026-12-28 (energy-smoothing-repair, 3) — The repair does what it should on four worlds: all rows of stages A and B hold except A0 as first written; A0b holds (questions 332, 353; branch `energy-smoothing-repair`) — CHECKPOINT 2

Rule changed before any test was touched (bd0b792): A0 stays missed, A0b and B11 added, no bare "PASSED" possible. All numbers: `docs/plans/energy-smoothing-repair.md`, section 6c. The key stays off by default; the Earth run (stage C) is not started.

- **Energy made in the air, W m⁻², before → with the repair (limit ±0.10):** high land +0.299 → −0.027; heights × 0.15 +0.087 → −0.022; no land +0.121 → +0.005; Earth T21 +0.110 → +0.006. As foreseen.
- **The smoothing's own share:** at most 0.0001 (limit 0.01; this row decides).
- **Dry core:** all SPEC.md M4 and M5 tests hold with the key on. Held–Suarez jets 32.4 and 33.0 m/s at 43°.
- **Key off:** bit for bit main (2225 files, today's Earth included); an older restart continues bit for bit.
- **High land stays calm:** no step above Courant 0.8 (largest 0.32), noise near steep land as before.
- **Cost:** +4 % per step on Earth T42.
- **Code review:** four findings in the reading tools, mended before the runs.
- **Not explained:** the small loss that is now visible on land worlds (−0.02 to −0.03).

**In plain words.** The air of our worlds no longer gets warm from the blurring. What is left is a loss about ten times smaller, whose reason we do not know. The usual tests of the bare air pass as before, and the program is hardly slower. The real Earth over three years comes next.

## 2026-12-28 (energy-smoothing-repair, 4) — The Earth years of stage C are ready and started; nothing read yet (question 332; branch `energy-smoothing-repair`)

Plan and all numbers: `docs/plans/energy-smoothing-repair.md`, section 6d, written before the run.
- **Key off, three days: bit for bit step 1's program** (615 files, 304 s and 284 s on one thread). Step 1's years 8 and 9 stay the control.
- Case: step 1's with the one key. Start script `tools/energy_smoothing_earth.sh`: three runs of one year, 4 threads, after the end of the hab1 run.
- Reading tool `tools/energy_smoothing_earth.py`, tried on three known runs; it finds the 12 h run's known rain change (+0.210) again. Code review (medium) of both: three findings in the start script, mended in a copy for any second start (`tools/energy_smoothing_earth_again.sh`); none in the reading tool, three own points mended there (B11 now counts in the final word).
- Not made: Held–Suarez with today's form (over an hour). Open, no search now: the small loss on worlds with land.
- One line of the log (23:17, "PROOF FAILED") is void: compared before the second run had ended. The script now refuses that.

## 2026-12-29 (energy-smoothing-repair, 5) — Stage C read: on three Earth years all rows hold except A0 as first written; A0b holds (questions 332, 352; branch `energy-smoothing-repair`) — CHECKPOINT 3

Numbers: `docs/plans/energy-smoothing-repair.md`, sections 6e and 6f; whole sheet `docs/plans/energy-smoothing-earth-reading.txt`. Read once, no row changed.
- **Made energy with the key:** −0.032, −0.032, −0.033 W m⁻² in years 7, 8, 9 (limit ±0.10; step 1 −0.018 and −0.020).
- **13 rows of the plant years: 13 times "no change seen".** Runoff share only just (0.95 of its allowance). Largest Courant number 0.7987 (limit 0.8); today's model has reached 0.826.
- Rows of P4 and P5: 24 of 24 kept. Water 5.6e-6 mm/day at most. Last waves of the wind as before. Left over 0.147 %.
- *Information only:* net heat into the sea, 40° to 50° N −0.6 against +4.5 W m⁻² (1.5 chance errors, reads as weather); 50° to 60° S 19.8 against 17.9 (1.6 chance errors, but above all comparable years on disk: open).
- **Question 396, decided:** years 10 and 11 of both runs, rule fixed before the start (section 6g). The key-on run began at 08:09, the control follows by itself. The long smoothing test starts only after its word.
- **The key stays off.** Switching on is the owner's (question 352); what it would change is in section 6f. Branch taken up to origin/main (1adceb8), whose changes are documents only.

## 2026-12-29 (tuning-screen) — The offline radiation takes the droplet size (branch `tuning-screen`; plan and list on branch `tuning-plan`)

First piece of the screen tool for the Earth tuning (`docs/plans/earth-tuning-screen.md` on `tuning-plan`, limits pushed there before, 4cf3618). No default changed, nothing tuned.
- **New input:** a column of `toyclim radiation` may carry `r_liquid` (µm), as `[clouds] r_liquid` in the model. Absent = 10 µm. Outside the fit of Slingo (1989), 4.2 to 16 µm, it is refused; the model clamps it.
- **S1, same bits:** 1000 saved cloudy columns (5 snapshots of `out/q53/t42_base_both`), program before (440afa3) and after, with the code's default shortwave form and with that of today's Earth (`star_bands` + `separate`): the printed fluxes are identical, without the input and with 10.0.
- **S2 to S4** (test `droplet_size`, a made-up column, both shortwave forms): reflected sunlight falls from 8 to 10 to 14 µm, longwave fluxes keep their bits; 4.0, 17.0 and NaN are refused, also in a clear column; at 8 and 14 µm the optics equal those the model builds from its own key.
- **Model runs unchanged:** `scripts/regress --against 440afa3 --threads "1 2"`: all six cases and today's Earth identical, file by file, on 1 and 2 threads (run in full after the restart; the run cut at 17:59 does not count). `scripts/check` OK. `/code-review` (medium): no findings.
- **Trap for tools:** a program older than this ignores `r_liquid` without a word. A tool must first check that 17 µm is refused.
- *In plain words:* The small calculation that tries cloud settings before a model run could not change the size of the cloud droplets. Now it can. The model itself computes exactly as before.

## 2026-12-29 (tuning-screen-tool) — Score and screen tools of the Earth tuning are written; two checks of today's constants are missed (branch `tuning-screen-tool`; limits: `docs/plans/earth-tuning-screen.md` on `tuning-plan`)

`tools/tuning_score.py`, `tools/tuning_screen.py`, `tools/test_tuning.py`. On saved Earth states only a run's own constants and today's were computed; no candidate. **Not yet through a code review, no PR.** Limits unchanged.
- **Hold:** S5 (December's screen repeated, own set and today's constants: largest difference 1.8e-15), S6 (no change at all), S8, S9, S10 (step 3a: J 16.98, without C 13.90, E4n 3.99, exact net +2.70, maps +3.02), S11 (years 8 and 9 of step 1 joined: 62 maps, 73 + 74 snapshots). S11 was written expecting 73 + 73 and maps to 2e-6; the run also saves its last step, and a mean near zero (omega) carries the rounding of larger numbers. Both expectations were corrected after the first try, for these reasons.
- **MISSED, S7** (offline cloud water within 5 % of the saved, every area): worst +8.7 % (5 snapshots, not all snapshots) and, over 37 snapshots, four of 15 areas: ice 15–40° N +7.0 %, ice in the tropics +8.0 %, ice 15–40° S +6.5 %, tropical rainy sea +5.3 %. The five areas that enter J (clear of rain) are within −0.7 to +2.8 %.
- **MISSED, trial of the check on 3a, year 8:** albedo +0.0062 (limit 0.005), cloud effect on sunlight −2.18 W/m² (limit 2); heat −0.35 holds. The maps are those of years 8 and 9 together.
- **What was looked at:** (1) Cover is 2.3 % and water 4.4 % too large when diagnosed from the saved air; with the saved cover the water fits to −0.8 %. (2) That is not the reason for the sunlight: with the snapshots' own clouds the miss is larger (−2.69). (3) Nor is it the one mean angle of the sun: with its path over the day −2.16 instead of −2.47 (19 snapshots). (4) Against maps of the same years, all snapshots: 3a −2.01, step 1 year 8 −1.69, year 9 −1.87; December −1.31. Half a year's snapshots scatter by about ±0.6 around that. **So the offline sunlight is about 1.3 to 2 W/m² too bright in every state tried, and chance decides whether 37 snapshots pass. Cause still unknown.**
- *In plain words:* The tools for trying cloud settings are there and repeat December's numbers exactly. But when they compute today's Earth, its clouds come out a little too bright, by about as much as the rule allows. For comparing settings with each other this mostly drops out, but by the rule the screen would stop here, so it has to be settled first.

## 2026-12-29 (tuning-screen-tool, 2) — The offline sunlight: cause found in the tool and mended; the check holds (questions 411, 412; branch `tuning-screen-tool`)

Whole search with the expectations written beforehand: `docs/plans/earth-tuning-offset.md`; tool `tools/tuning_offset.py`. Only the runs' own constants on Earth states; no limit changed.
- **Not the radiation:** column by column with the sun of the moment the clear sky over sea agrees to 0.003 W/m² (rms 0.022), all sky with the saved clouds to +0.31 on average.
- **Cause:** the screen shines the day's mean sun on clouds that all snapshots see at 0 h UTC. In the model the cover is 3.1 to 3.2 % lower while the sun shines (land 5, sea 2.5).
- **Mend:** the clouds' effect on sunlight is multiplied, by cell and month, by the run's own cover in sunshine over its cover at 0 h, from the hourly `clt_now`. Nothing fitted. **Check on 3a, year 8, repeated once: albedo +0.0032 (before +0.0062, limit 0.005), sunlight −1.13 (−2.18, limit 2), heat −0.35: holds.** About half of the offset is left and not explained in full. S5 repeats December as before.
- **Area test (411):** two faults, not one; the areas with too much water are not those with the offset (correlation −0.5; the tropical ice band carries −5.5 through its land). **412 is built in:** S7 stays recorded as missed; the five areas in J must hold and do; the ten others carry the mark "offline off by up to 8 %, steers nothing".
- Not tried: the same check on other states after the mend (ordered once).
- *In plain words:* Clouds thin out a little by day. Our small calculation did not know that and shone the average sun on midnight clouds as well, so they looked too bright. Now it uses the hours when the sun really shines, and today's Earth comes out within the allowed error.

## 2026-12-29 (tuning-screen-tool, 3) — Code review of the tuning tools: an error of mine in the mend, corrected and measured again (questions 411, 412; branch `tuning-screen-tool`)
- **Error:** in the mended screen the sun stood 3 to 4 hours off for a quarter of the year (`% 2 * math.pi`). The check numbers of the entry before (−1.13; and −0.79, −0.42 on step 1) are void. **With the right sun, the mend otherwise as written: 3a −0.87, step 1 −0.54 and −0.27 W/m² (limit 2); albedo +0.0024, +0.0009, −0.0001 (limit 0.005). All three checks hold.** By band the offset stays up to 3 W/m² (tropics −1.5 to −3.1): the screen's radiation is trusted as a global mean only.
- **`/code-review` (medium): seven findings.** Mended: the sun; the hourly stream of yearly pieces is joined too; a stream with gaps stops the tool; `compare` names lost cloud shape, N1 and sound-run rows. Measured and left: large factors (0.006 W/m²; now counted in the output); E5 of older runs also reads snapshots from before the window (J moves by −0.03 on 3a and +0.06 on step 1; a note is printed, the start run's pieces have none). Open and said in the caption: the factor is the run's own for every set.
- **New:** `compare --screen` prints the change of E1, E2, cloud effects and net the screen foretold beside the real one.
- Tests: all hold but S7, which stays missed as decided.
- *In plain words:* The review found that our correction used the wrong hour of the day in one season. We mended that and measured again; today's Earth now comes out even closer. In single zones the small calculation is still off by up to 3 W/m², so only its global mean is trusted.

## 2026-12-29 (tuning-screen-tool, 4) — Second code review of the tuning tools: three findings, none moves a measured number (branch `tuning-screen-tool`)
- `/code-review` (medium), asked to look at time and angles, month and year borders, units and the joining of pieces: nothing found there. Three others, mended:
  - **`conv_max up` cannot be computed** from the saved cloud cover, which is already cut at the run's own `conv_max`; the row would always have shown "no effect". It now says so. `conv_coef down` comes out too strong where the cover was cut (0.2–0.3 % of layer cells); the row carries a note. The candidates hold both constants and aren't touched.
  - **Made energy** (±0.10 W/m²) is now a row of the sound run: 3a −0.019, step 1 −0.018 and −0.020, holds. The smoothing's own share (≤ 0.01) has no source in a run's output: printed as NOT READ, to be read by hand.
  - **Round 2:** `--start` names the start run's score; H2 and the choice of picks are then read against the start run, not against the screened candidate.
- Repeated: all tests as before (S7 stays missed as decided); the three checks of today's constants give the same output to the last digit. The whole screen was run once from start to end with every set replaced by today's constants; no candidate was computed.
- *In plain words:* A second look at the tools found no further mistake in the calculations. One of the promised printouts can't be made from what a run saves, and the tool now says that instead of showing a false zero.

## 2026-12-29 (world-side-line-plan) — P10: a plan with prices for less blocky worlds and a plate-history mode; nothing built (branch `world-side-line-plan`, worktree `tcm-wt-worldplan`)

Plan: `docs/plans/world-side-line.md`. No code, SPEC.md, default or criterion changed; no climate run.
- **In plain words:** the owner's world looks blocky because `generate` stops at the plate model's 235 km tiles. The command for fine relief exists
  but is not joined to it. It helps the coasts; it does not give plains.
- **Measured** (binary of `tcm-wt-spec4`, sha256 57fb53ec…, same generator code as origin/main; 1 thread): seed 1, 500 Myr, with 99 earlier moments
  114 s, 54 MB of CSV; `remap --coasts` 37 s; land 0.2768, after the remap 0.2875. Median land slope 0.0087 (ETOPO at 0.25° 0.0022), land flatter
  than 10⁻³ 1.1 % (27.8 %). One-pixel islands: raster 0, after the coasts step 51, after the detail step 214, after erosion 207 (ETOPO 115).
  Land below 500 m: 43 % at 5 Myr, 3 % at 250 Myr, 5 % at 500 Myr (ETOPO 53 %).
- `run30_plates_s1` is no longer on this disk; today's seed 1 is another world (plate rules changed on 18 and 19 December).
- **Figures (opened), `docs/figures/P10/side-line/`:** `globe_today_and_fine.png`: hexagonal coasts and one-colour land on the left; with the fine relief
  irregular coasts and evenly bumpy land; 0.5° and 0.25° differ little at this distance. `closeup_today_and_fine.png`: the tiles, then single-pixel
  speckle spread over the whole plateau; Earth beside it has wide flat lowlands and joined ranges.
- **Not done:** the fine world was not opened in the viewer; the time for writing moments was not separated from the history; the counts come from one
  world and a script without review (`out/worldplan/look.py`, git-ignored).

## 2026-12-30 (tuning-start) — The start runs of the Earth tuning are ready; not started (branch `tuning-start`; plan: `docs/plans/earth-tuning.md` on `tuning-plan`, approved by the owner on 2026-12-30)
- **Four cases** in `cases/bench/tuning/`: T42 with 12 h and 10 min, its fallback with 2.4 h and 15 min, T21 with 12 h and with 2.4 h. The pairs differ in smoothing (and step) alone. Against the long T42 test: the drying of falling rain (3a) and more output. No default changed.
- **Run script** `cases/bench/tuning/run.sh start | stop | status`: yearly pieces, three lanes side by side, goes on after a stop, 24 h of computing at most without the owner's word (unfinished attempts count). Tried with a stand-in for the model: stop at nine moments, the model's own stop, a crash, a wrong record, the 24 h, a damaged restart; and with the real program at T21 for a minute, with a pause of 10 s by the coordinator's script.
- **Limits** `tools/tuning_limits.py`, the numbers of the plan. On the long test's years 9 and 10 it says HOLDS (200 hPa: 1.089, limit 1.14; the two rows of 3a left out, that test had no 3a). 76 made-up breaches of T42 are each caught, each for its own reason. At T21 it finds the known harm of 29 December again on the last five years (evaporation of land +2.4 W/m², bar 1.7); 16 made-up cases and 30 lost rows give the right word.
- **Start states** (`tools/tuning_start.py`): copies; at T42 as saved, at T21 with the energy repair set in the record. All four records are as the plan says. The saved restarts were only read.
- **Program:** main 0e78bc8, frozen, sha256 ba2f9068…
- **Trial, not read for results:** T42 10 days, 268 s on 4 threads with little else at work, so 163 min a year (the plan has 200 on a busy machine). T21 5 days, 56 s on one thread, so 1.1 h a year. Restarts accepted; every field of the list is there; step, smoothing and the three repairs are in the runs' own records.
- **Code review** (medium): six findings, mended: a stop between two years was lost; the 24 h forgot unfinished attempts; `stop` did not find a script started from another folder; at T21 the left-out year was not read for Courant numbers; the T42 word named 12 h whatever was run; a power cut could leave a year marked as done with damaged files. The mended lines were tried, not reviewed again.
- *In plain words:* Everything for the first long run of the tuning is built and tried. It has not been started.

## 2026-12-30 (world-tiles) — P10 G2: `generate --fine` is now made in the form of round three, not passed (owner, 22:41; branch `world-tiles`)

**In plain words:** `toyclim world generate --seed N --fine` now makes worlds without the hexagons of the plate model. The owner chose this on the pictures although the form failed its rule; what fails is written down and nothing was made easier.
Without `--fine` nothing changes. Worlds made before can be made again with one more key.

- **Known to be wrong** (in the help of `--fine`, in the README and in `world.json`): on two of three worlds the highest land is 400 to 580 m too low, and plateaus are raised by 6 to 7 % so that the land's volume stays exact; some lakes and islands of one cell are lost. All misses: `docs/plans/p10-g2-relief.md`, section 8f, "Decided".
- **Keys:** `--fine-form centres` (default with `--fine`) or `cells` (the form until today). `world.json` names it (`fine.form`). `--fine` and `--coasts` stay off by default.
- **Measured, seed 2, whole command:** without `--fine` the world folder is the one made before this work but for the run's own time and the folder's name in two text files. `--fine --fine-form cells`: `heightmap.npy`, `heightmap_cells.npy`, `moment.csv`, `plates.json` byte-identical to the fine world made on 29 December.
  `--fine`: all 14 maps byte-identical to round three's.
- **Test:** a small world in both forms: only the heightmap changes, the form is named, the map is the remap's with the form's settings; made again without the flag the world has the cells' map again.
- **Review of the whole branch, two findings, both mended:** a world of little land could be raised far, or lose all its land, without a word: a factor on the land heights beyond 15 % or a missed volume is now printed and stands in `world.json`; a history of 12 cells is refused with an error instead of a crash.
  Seed 1 with `--land 0.1` (measured): factor 1.104, no warning. The mends were not reviewed again.
- **Next:** the coast specks, then the plains; the lift of the land with the sea level (step d).

## 2026-12-31 (coordinator-rulings) — rulings, merge orders and answers from 31 December 07:40 on
Continues the coordinator's paragraphs in the investigation-week entry (in main by the same pull request as this entry). New paragraphs go at the end of this entry.

**31 Dec 07:40, merge order: #205, head 08740ae** (documents only: the coordinator's rulings until 31 December). Checked by me: every line of main's and of my own `docs/progress.md` is in the result; five files, all under `docs/`; both checks green. Coordinator's decision; merge commit, keep the branch.

**31 Dec 07:40, clean-up of the notes, the worker's plan (folder `tcm-wt-notes`): yes.** Layout, archive files by line of work, `docs/progress/index.md`, the rule for open entries (a branch not in main, an open question, the newest entry of a running line; in doubt it stays) and the proof by script are accepted. `scripts/progress_port` may go into the same pull request, with a self-test. `planet-item-rules` is not merged first: its six corrected lines go into the archive by hand, named. The new wording of CLAUDE.md and of SPEC.md §10 item 10 is covered by the owner's yes to both rules of 30 December. **SPEC.md §10 item 1 says "`docs/progress.md` in full" as well: the owner is asked for that one sentence; until then it stays as it is.**

**31 Dec 07:50, #205 is held by the merger, rightly:** some entries are reworded first. From now on decisions are recorded with their content, in our words.

**31 Dec 08:20, the notes' clean-up is ready locally, not pushed** (worker's report): progress.md 16,407 -> 1,801 lines, 209 finished entries in ten archive files, an index of every question and entry; 26,433 non-blank lines compared, none lost; `scripts/progress_port` tried on all unmerged branches. It is rebuilt once this text is in main. 15 questions have an unclear state (list in the worker's report): the coordinator rules on them then.

**31 Dec 10:29, FIVE DECISIONS OF THE OWNER (given through the advisor), each yes to the advice:**
1. **Rule for the land's height (438, 439, 440): YES.** Middle of the ten unseen worlds 411 to 420: land below 500 m at least 46 %, above 1000 m at most 28 %, T42 land below 500 m at least 42 %. Guards as corrected in 439 (all four together break by chance in one case of twenty; floor 25.5 % for the land's share), read on forty worlds 411 to 450 (440). The advisor's conditions in 438, 439, 440 belong to it. Known beforehand: row 1 is probably missed and the limit does not move; the guards are coarse. Still standing: no plate rule while the tuning needs the machine; machine hours told before the acceptance run (told: a little over an hour, plus 50 and 75 min for the forty).
2. **Shelf piece (437): not built here;** the shelf comes with the plate rules. Sediment is a THIRD change to the plate rules, needs its own source and its own yes; NOT given by this.
3. **`--fine` (435, replaces 432): 8i with 8j together** (`--plains --height --below-tops`) becomes the way `--fine` is made, recorded NOT PASSED with every miss; off by default. Known: highest 1 % worse on four seeds, smooth plateaus, the false-relief row met by construction.
4. **Radiation table (429): way B.** Test 4 stays recorded as missed twice. First the check of how far up the carried vapour holds, and the code review; then the combined form is read ONCE on the seen columns under C1's frozen stop. Any miss ends the line. Nothing changed in between except what these two force.
5. **Item 1 (425): YES to both.** The judged case is corrected to the published 98 Pa (lifts ruling 6 of 22 December); the slow case is marked "met with a wrong constant, to be judged again". Not decided: the other differences to the published version (slab 5 m, step 200 s, mixing ratio); anything that changes a judged case comes back to the owner.

Not decided by this: how the tuning goes on after the fallback run (441), the list of 5 January.

**31 Dec, about 10:45, decision of the owner (through the advisor): the notes go into main as one fresh commit** through the merger; #205 is closed unmerged and its three branches are removed from GitHub afterwards. A local copy is kept.

**31 Dec, decisions of the owner (directly to the coordinator):**
1. **Tuning (441): YES, it goes on with 2.4 h smoothing on both grids, provided the fallback run holds its limits** (T42 with 15 min step). If the run breaks a limit the plan's stop stands: no tuning, and the owner is told.
2. The three replaced branches may be removed from GitHub once the cleaned notes are in main (confirmed).
3. Item 1 (425) confirmed: the constant is corrected to 98 Pa and the slow case marked "to be judged again".

**31 Dec, 10:40, radiation table: both checks before C1's one reading are done** (local 6adca5b, longwave-table-stage-c1.md section 8). Carried vapour holds down to 7.3 hPa, the stated range ends there. The review found the carried vapour's slope unbounded (down to -10.9 at 18 points, 160 to 220 K); now held between -1 and +1, the ends of pressure broadening; nothing fitted, form, limits and stop unchanged. Outgoing against line by line on the fresh draw, table / before / mended: 1.76 / 1.83 / 1.50 W/m2; the numbers given for 429 carried the fault. Test 4 stays missed twice. **Question 442 (to the advisor):** does the bound count as forced by the checks? The reading waits.

**Question 442: answer of the advisor, 31 Dec (verbatim):**
> a) READ NOW. The condition "nothing changed in between except what those checks force" was mine in 429 and the owner took it with way B; reading it is mine. A slope of -10.9 where pressure broadening allows -1 to +1 is a programming fault, found by the review the owner ordered, mended with the physical ends and nothing fitted, with no seen column used. That is what "forced by the checks" was written for. Leaving a known fault in so as to read an untouched form would be the worse choice.
> 
> Conditions:
> - The commit with the bound is named in the record BEFORE the reading; only that form is read. No reading of the unmended form beside it, so there are not two results to choose from.
> - The record says in one line what speaks against: the bound's effect on the training numbers was seen before the reading (outgoing 1.17 -> 0.81).
> - Test 4 stays recorded missed twice, with the numbers as they were when judged; the mended numbers stand beside them, not instead.
> - The stated range ends at 7.3 hPa. Say in the record what the table does above that height in the model (which levels, how much mass, what is used there) and that no result is claimed there. If a judged row depends on layers above 7.3 hPa, tell me before the reading, not after.
> - C1's frozen stop decides as written; any miss ends the line.
> 
> I tell the owner now, with your correction to 429: against line by line the combined form is less bad in moist air than I told them (20-40 kg/m2 outgoing 1.95, not 3.27).

**31 Dec, 10:43, item 1 with the published 98 Pa, information run read once** (`item1-search` 95240ed, investigation-item1.md section 7; output and case files checked by the coordinator). By the limits fixed beforehand: **"the constant is the main cause"**. T42: ring 80 to 90 degrees 233.5 -> 240.7 K (+7.15 +- 1.70, limit +5; paper 240 to 250); night below 70 degrees 4.3 K from the paper's lines (limit 5; was 12.8). Not mended: night minimum 234.0 K (paper about 240, the criterion passes from 237), equatorial wind +10.6 m/s (paper -7.1), equator less pole 27.9 -> 32.3 K (paper estimated 19 to 29). T21 not read (halves differ by 0.39 K, limit 0.3). No verdict; the fast case stays NOT MET, the slow case is "met with a wrong constant, to be judged again". Cases corrected, old ones kept as `*_paper_980pa_*`. A judged pair: about 17 h on 6 threads. **Question 443 (to the advisor):** the remaining differences to the published version, and when item 1 is judged.

**Question 443: answer of the advisor, 31 Dec (verbatim); the changes of the case are the owner's, 5 January:**
> a) Agreed. Slab 5 m and the mixing ratio as published, before a judged run, so the case changes once. The paper wins over the case, so my advice to the owner is yes; it changes a judged case, so it is theirs (5 January is early enough, the run is after the 8th). The step stays ours, named, with one sentence on why it is method and not planet.
>    The 0.22: wait for the worker. Rule I would apply: if it is in neither the published paper nor a source the case names, it goes out with the other corrections; if it has a source, the source is named in the case and the owner sees it in the same question. Not a separate round.
>    Put all of item 1's corrections to the owner as ONE question with the list, beside Ben 1's star: both are "the judged case differs from its published protocol".
> b) Agreed: between 8 and 13 January, behind the tuning and the planet round. The corrected case is run for the first time AS the judged pair; no trial run of the same case beforehand, so there is one reading.
> c) Agreed, and add two things for the owner: which rows the criterion actually has (the night minimum from 237 K; say whether the equatorial wind, now +10.6 against the paper's -7.1, is a judged row or only printed), and that slab and mixing ratio were not tried, so the 234 K is not a forecast for the corrected case.
> 
> Noted: the row "equator less pole" was added after the reading and has no limit; keep it printed and marked so.
> I tell the owner now what the reading showed.

**31 Dec, 10:43, radiation table: stopped before the reading, as ordered; judged rows use air above 7.3 hPa** (local ee619c0, longwave-table-stage-c1.md section 9; from the scorer's code and pressures only, nothing read). P1 part 4 above 50, 0 to 5 and 5 to 10 hPa (5 rows), P2, P3 heating below sigma 0.05, P6 Ben 1 (without vapour), P7 at 7 hPa. The 7.3 hPa limit only the vapour carried on in 10 bands. **Question 444 (to the advisor):** read once as it stands, every row counting, these rows named?

Item 1, which rows count (SPEC.md P7 item 1; for the owner's question of 5 January): night and day extremes, rain maximum, superrotation at the equator in the fast case (judged in the middle troposphere), weak temperature gradients aloft in the slow case. The wind averaged over the depth (+10.6 against the paper's -7.1 m/s) is printed, not judged.

**Question 444: answer of the advisor, 31 Dec (verbatim):**
> a) READ ONCE AS IT STANDS. Every row counts, none excused, none left out; the form is not changed now. A miss in a named row ends the line like any other. This is the strict reading: the form carries the risk of its own unchecked range.
> 
> Conditions:
> - The named rows are listed in the record before the reading, as in your message, with the words "using air beyond the range checked for vapour".
> - If all is met: the record and any later text say that the vapour law above 7.3 hPa is NOT shown by this, only that the rows did not suffer from it; the 7.3 hPa stays the stated range of the table.
> - For worlds with thin air that goes into the hand-over as a named limitation: at 0.3 bar four layers (3 % of the air) lie beyond the checked range, and the one column known there was 4.3 K/day off in cooling. A check up there (more columns at 1 to 7 hPa against line by line) is put on the list of open work, not done now.
> - If a named row is missed, say in the record whether the carried vapour could be the cause (size against the 0.05 to 0.77 W/m2 you estimate), but the verdict does not wait for that and does not change with it.

**31 Dec, 10:50, tuning: the steps after the start run are ready, nothing started** (`tuning-rounds` e6b6108, earth-tuning-after-start.md; no result of the fallback run opened). The T21 state with 2.4 h exists (`t21_2p4h`, years 14 to 18). If the fallback run holds: check of the constants and screen on 9 threads, round 1 with 3 candidates of 3 years; everything on 3 January at the earliest, more likely the 4th. **Question 445 (to the advisor):** round 2 leaves out sets that round 1 already ran; the short planet runs beside the coupled run use all 12 threads.

**Question 445: answer of the advisor, 31 Dec (verbatim):**
> 1. YES. A set already run is not run again; its result from round 1 stands; no other set is put in its place; if no pick is left, stop and ask. It chooses nothing by hand and is fixed before any result exists. Print in the round's report which picks were left out for this reason.
> 2. YES. All 12 threads for about 10 h, the other lines rest; the tuning goes first by the owner's rule. The 30 h coupled run is in the plan the owner approved on 30 December, so it needs no new word; tell the owner the evening before it starts all the same, since the machine is then full for ten hours.

**31 Dec, 10:57, merge order: #206, head 39c7aa6** (documents only, one commit from main; replaces #205). Checks green, all changed lines read by the coordinator. Merge commit, keep the branch.

**31 Dec, 11:00, item 1, the open differences sized** (`item1-search` 8040a11; comments and documents only; merlis_schneider2010.md). The 0.22 in the sunlight comes from O'Gorman & Schneider (2008), p. 3817, eq. 3; the published eq. 2.2 prints no factor. By the printed equation the planet would absorb 294.0 W/m2 instead of 237.5; the paper's own Fig. 1 has no outgoing longwave of 290 anywhere (read by eye), so the factor is probably missing in print (inferred, not confirmed by the authors). By the rule of 443: it has a source, stays as a named difference, the owner sees it in the one question of 5 January. Slab 5 m: at most about 0.3 K at the coldest point (estimate). Mixing ratio: depth +0.9 % (measured), about 0.03 K (estimate). Neither would lift 234.0 K to 237 K.

**31 Dec, 11:07: #206 merged (main 7a192aa, main's check passed);** #205 closed, its three branches removed from GitHub. Next: the archive (one more documents-only pull request).

**31 Dec, 11:15, world generator: `--fine` in the new form and the land-height tool for forty worlds are ready** (`coast-specks` 5625a1a, checks green, no pull request yet; baseline not started, about 48 min on 2 threads). Named late, not part of the advice on 435: the coast falls off about twice as steeply as in round three (middle drop 819 to 1011 m against 425 to 654, Earth 87), shallow sea 0.5 to 0.9 % of the globe (0.9 to 1.4; Earth 5.4). The owner is told before the pull request is opened. **Question 446 (to the advisor):** with forty worlds the guard on the land's share (row 9) comes to about 28.75 %, above the 28.4 % expected from the sea-floor change alone.

**Question 446: advice of the advisor, 31 Dec (verbatim); the owner decides:**
> FIRST. It loosens a row the owner approved this morning, so it is THEIRS, as you say. My advice to them: b.
> Grounds: a guard must not fail the very change it was written to let through; the sea-floor change is meant to raise the sea, and a somewhat smaller land share is its expected and wanted effect. b ties the limit to that expectation by the committed script, before any of the worlds exists, and still stands 3 points above the drowned 24 %. c throws away what forty worlds give. a fails an honest change for a wrong reason.
> Conditions I attach: the expected middle is computed by the committed script on the baseline and written down before any trial is read; it is computed for the change that is actually tried (sea floor alone, or both), not the lower of all possibilities chosen afterwards; the floor of 25.5 % stays; the upper side of row 9 is unchanged.
> 
> SECOND. Right to tell them. I had told the owner the shallow sea of the new --fine (0.5 to 0.9 % against Earth's 5.4) with the shelf question, but NOT that it is less than in round three (0.9 to 1.4), and not the coast's drop (819 to 1011 m against 425 to 654; Earth 87). I tell them both now in my window as well. Holding the pull request until they have had the chance to object is right; their yes stands unless they do.

**31 Dec, 11:16, question 446 DECIDED by the owner (through the advisor): b, with the advisor's conditions.** Lower limit of row 9 = the smaller of today's middle and the middle expected from the change actually tried, less the same allowance, never below 25.5 %; the expected middle comes from the committed script on the baseline and is written down before any trial is read; the upper side is unchanged. Still open: the owner's word on the steeper coasts of the new `--fine`; the pull request is held.

**31 Dec, 11:20, land-height baseline: `--history 500` is added to its call** (coordinator; output only). Without it the worlds' start isn't saved and the expected middle of 446 b can't be computed. Proof first on a known seed: same world byte for byte with and without it.

**31 Dec, 11:20, the owner's yes to the new `--fine` stands** (through the advisor), given after hearing of the steeper coasts and the smaller shallow sea. Both numbers go into the recorded misses; the pull request need not be held for it.

**31 Dec, 11:30, merge order: #207, head ca84948** (the notes' archive: documents, CLAUDE.md first rule and SPEC.md §10 item 10 as the owner allowed on 30 December, `scripts/progress_port`). Checks green; the coordinator's own count: every non-blank line of the old progress.md and of the old archive is there as often as before, none missing. Merge commit, keep the branch. To be corrected afterwards on the front page: item 1's night minimum is 234 K, 3 K below what the criterion needs and about 6 K below the paper.

**Question 447 (state of fifteen old questions): the coordinator's proposals.** Close: 4 (thresholds stay as they are), 141, 234 (known fault), 254b, 278, 289 (known property), 290 and 292 (with 321: NOT PASSED, off), 296 (undecided, form put aside), 297 (what is left stands under item 7). Keep open: 23 (paper missing), 118, 125, 126 (ruled when P8 is taken up), 202 (a worker checks it with the new `--fine`). **Answer of the advisor, 31 Dec (verbatim):**
> CLOSE: yes to 4, 141, 290 and 292, 296, 297 as you write.
> - 234 and 289: yes, closed as known fault / known property, on condition that both stand in the list of known faults that goes into the hand-over of 16 January, each with one sentence and its number. Closed must not mean forgotten.
> - 254b: closed, but leave the words "not now"; do not turn it into "no". Nobody has decided against it; it is 4 % and not worth a round today. It may come back with any repair of land evaporation.
> - 278: closed for the readings made. I see no gap for the tuning as long as every candidate, the start run and the winner's years run at ONE step (15 min at T42 with 2.4 h, as the fallback run), and that step is printed in the tuning's report. If any tuning run differs in step from the others, tell me before it is read. For the planets the step is named per case, as you already do for item 1.
> 
> KEEP OPEN: yes to 23, 118, 125, 126 (P8, ruled when P8 is taken up) and 202 (checked against the new --fine; closed by the worker's finding if obsolete, no need to ask again).
> 
> None of this touches a criterion, a default or SPEC.md, so I do not send it to the owner; I tell them in two lines.

**31 Dec, 18:14, the machine stood still from 11:41 to 17:33.** No program was cut; the wall times of the running ones include it. The tuning's fallback run is in its last year and ends at about 18:50.

**31 Dec, 18:14, merge order: #208, head 41f4e67** (`coast-specks`: the new `--fine`, NOT PASSED with every miss named, off by default, the owner's decision of 31 December; the rule for the land's height and its tool). Checks green, changes read by the coordinator. Merge commit, keep the branch. Question 202: obsolete for the new `--fine` (it can't fold); it remains for `world remap --coasts` on the older form and is closed with that note.

**Question 448 (to the advisor), before the baseline:** the continental area alone, given back completely, would bring 32.5 % land, above row 9's upper side (31.3 %, and Earth's fixed 31.7 %).

**Question 448: answer of the advisor, 31 Dec (verbatim):**
> a) Leave the upper side as approved. Nothing is loosened, so the owner need not be asked; I tell them.
> Order for verdicts: sea floor alone, then both together. The continental-area change alone is information only and gets no verdict; write that into the rule's text now, before the baseline, so it is not a choice made after seeing numbers.
> One line more in the text: if "both together" comes out above 31.3 % after all, the guard decides as written and that comes to the owner; no adjusting then.
> 
> Laptop sleep noted (11:41 to 17:33); I tell the owner the times moved by about six hours.

**31 Dec, 18:15, the coordinator's word: the baseline of the land-height rule may start** (seeds 411 to 450, 2 threads, nice 19), once the order of the verdicts stands in the rule's text and is committed. No plate rule is touched.

**31 Dec, 18:55, the page on the ended radiation table is read and accepted** (`docs/plans/longwave-table-result.md`; its entry stands at the end of this file). A few single values of the water continuum stand in the archived text of question 423. They stay: values from the paper may be used with citation (owner, 30 December). They are Mlawer et al. 2024, doi:10.1029/2024JD041366.

**31 Dec, 18:49, the tuning's fallback run (2.4 h, 15 min step) has ended with code 0,** three whole years; it is being read once by the plan's limits.

**31 Dec, 18:55, THE TUNING STOPS: the fallback run (T42, 2.4 h, 15 min) does not hold its limits** (`tuning-rounds` 8da59ab; read once; the Courant number and the limits checked by the coordinator). Two of fourteen limits are broken:
- horizontal Courant number 0.858, limit 0.8 at any step: 38 steps, all on days 2 and 3 of the left-out first year, none after that above 0.75;
- humidity of the driest land on rainless days 0.3481, limit 0.347 (years 0.357 and 0.339; 12 h had 0.349, 3a 0.341).
Everything else holds: rain of the driest land 203 mm/yr (limit 210), no P4/P5 row lost, made energy -0.032 W/m2. J 17.01 (12 h: 15.63; 3a: 16.98). By the plan: "If that fails too: stop, no tuning." The owner's yes of today was tied to this run holding. No check of the constants, no screen, no candidate has been started, no limit is moved.
Named late by the worker: earlier T42 years with 2.4 h and 15 min had already reached 0.799, so the limit 0.8 left the fallback almost no room; that wasn't said when it was fixed. The humidity limit has no margin for chance. **Question 450 (advice of the advisor, decision of the owner):** what now.

**Question 450: advice of the advisor, 31 Dec (verbatim); the owner decides:**
> Not mine: a stop written beforehand and approved by the owner is lifted only by the owner.
> 
> MY ADVICE: C, with conditions, and with its weak points told as plainly as its grounds.
> 
> Why not A: the two misses do not say the start state is unfit to tune from. The Courant number was a two-day shock in the left-out year right after a switch (no step above 1, later never above 0.75, sound by the plan's own row). The humidity is at its limit to the third digit with years 0.018 apart. Ending the one tuning of January for these would be the rule obeyed and its purpose missed.
> Why not B: it writes a milder humidity limit right after a miss and costs 8 to 14 h plus half as much on every later run. That is the thing CLAUDE.md forbids, however cleanly it is written.
> Why C: the stop guarded against tuning from an unsound state; the limits guard the product. C keeps every limit on the product.
> 
> Your question, does "winner against start" suffer: no, as long as the winner is held to the limits as numbers and not to "no worse than the start". Check the plan's text for any row of the kind "not worse than the start run" and say which reading applies; where the start misses, the written limit decides, never the start's own value.
> 
> Flaws in C that the owner must hear:
> 1. A stop written beforehand is lifted after the result. It is the second time in two days (table, way B), and the table then failed anyway.
> 2. The two rows have no room. The start sits at the humidity limit (0.341, 0.349, 0.348 in three readings), and normal years had reached 0.799 of 0.8. So a good candidate can be thrown out by chance, and each candidate may get its own small shock when its constants are switched in. My guess: the chance that NO candidate holds every limit is somewhere between one in three and one in two. Then the tuning ends without a winner and today's constants stay.
> 3. If that happens it must be final for January. No third way then.
> 
> Conditions I attach to C:
> - Both misses stay recorded as misses of the start run.
> - Every limit as written for candidates and winner, 0.8 and 0.347 included, over the same days and years as the plan writes; nothing re-read, no margin added.
> - Written down NOW, before the screen runs: no winner means the tuning is ended, today's constants stay, and the planet round starts with the start state as in A.
> - The planet round's preparation goes on meanwhile so that A's path loses no day.
> - In the report, beside each candidate thrown out by one of the two rows, its distance from the limit against the scatter between years, so the owner sees whether it was chance. Printed only; it changes no verdict.

**31 Dec, 19:20, QUESTION 450 DECIDED BY THE OWNER (through the advisor): the tuning goes on tonight, with two limits corrected.** The owner: rules that were recommended may be changed; what counts is a model that works for Earth and for the exoplanets.
1. 2.4 h, 15 min at T42, from the end of year 14, as way C describes.
2. Two limits are corrected, for the start run, every candidate and the winner alike. **(a) Desert humidity on rainless days:** the limit stays 0.347; the row is missed only if the mean of the years read lies above it by more than its own uncertainty (standard deviation between years, from T42 years that exist tonight and are named, over the root of the number of years read; one such error, one-sided). The formula and its number are committed before the screen runs. **(b) Horizontal Courant number:** 0.8 for the years that are read, 1 in the left-out settling year. Every other limit and every value stays; nothing else is re-read.
3. **As it was:** the start run MISSED two limits under the wording of 30 December. The wording was corrected on 31 December, AFTER the result, by the owner, with the reasons: 0.001 against 0.018 between the years; two days in a year that no result reads; no step above 1. Under the corrected wording the start run holds. Not "it held".
4. Rules may change, but before the results they judge are seen. A row that looks badly written during the tuning goes to the advisor and the owner before the next thing it judges is read.
5. No winner: back to the owner with what was learned.
6. Known mild fault: with the allowance, desert air a hair too moist can pass (the three readings 0.341, 0.349, 0.348 sit at the limit).
7. Not reopened tonight: the 12 h smoothing (its miss in desert rain was within chance too, its score better). It gets a fair look later, with more years.
8. Planet tests start as soon as the winner is known, beside the coupled run; the owner's list of 5 January comes before anything of them is read.
9. Radiation, on paper only: what running the unshrunk table in the model would cost and need. Nothing is built or judged; a new attempt would be a new line with its own rule and the owner's word.

**31 Dec, 19:22, land-height rule: the baseline on seeds 411 to 450 has run once, 40 of 40 worlds** (`land-height-baseline` df29206; the limits committed first, f3eb7d3; no single world opened, no plate rule touched). Middle today and limit: highest 1 % from 5121 m, at most 5841; of it at the sea 44.2 %, at most 54.0; continental crust 34.3 %, at least 32.75; land 29.3 %, at most 31.0, at least 25.8 (sea floor tried; expected 27.5) or 27.2 (both; expected 28.9). Coarser than estimated for the highest ground and the land's share, sharper for the ground at the sea. Next: the plan of the first change (sea floor) on paper; no plate rule is touched while the tuning needs the machine.

**31 Dec, 19:30, the paper on the unshrunk radiation table is read and accepted** (`docs/plans/longwave-unshrunk-cost.md`; point 9 of question 450). Stage B's form (128 terms) would make a T42 year 4 to 6 times as long (7 to 11 h instead of 1.8, estimated from one timing with made-up numbers). It cured the moist Earth air on practice columns, but missed 3 of 42 rows at every CO2 amount; the form that might meet all of them has never been computed. With a new Earth tuning it would end on 16 to 20 January at the earliest and would replace the running tuning. Coordinator's advice: not begun now; the longwave stays the largest named fault in the hand-over. The advisor is told; a new line needs the owner's word.

**31 Dec, 19:30, open with the owner (put by the advisor):** is a climate at 4 to 6 times the price wanted at all if its longwave is accurate; and may steps 1 and 2 of the unshrunk-table paper (form written, made-up air, one practice reading; the sealed columns asked separately) start as a side piece. The coordinator's conditions: at most 2 threads, pausing for the coupled run and the planets; rule committed before any number, no repair after the reading; an end by the evening of 3 January; nothing in the model. Nothing starts before the answer.

**31 Dec, 19:47, order to the merger: #209** (land-height baseline, head 66ab349, checks green, documents and one tool; read by the coordinator).

**Question 451 (31 Dec, to the advisor), the first plate-rule change, plan on paper** (`plate-sea-floor-plan` 63ca98e): fourteen plates instead of seven (Bird 2003, plates above 0.1 sr). Earth's seven largest plates, the small ones joined to their neighbours, would make 2.13 km2/a of sea floor, fourteen 2.67, all 3.11; our worlds 2.12. Asked: (A) fourteen; (B) stop below 2.4 on the trial seeds; (C) does "both together" follow if the continental crust breaks its guard; (D) trials only for the sea floor alone and the forty worlds kept for both together, which would change the order of question 448. Advice: yes to all. Nothing is built.

**Question 451: answer of the advisor, 31 Dec (verbatim):**
> A) YES, fourteen, no second number if it misses. It is inside what the owner agreed to (more new sea floor at Earth's measured rate, with a published source); the plate count is the means. Conditions: the worker's joining script is reviewed and committed before the trial, as you say; and because twice as many plates also means about twice as much plate boundary, print beside the sea-floor rate what the change does to the things the owner sees: length of mountain belts, land above 1000 m, highest 1 % and its share at the sea, on the trial seeds. More boundaries may raise land as well as renew floor, and that must not come as a surprise in the verdict.
> B) YES. At least 2.4 on the middle of seeds 1 to 3 and less old floor than today; 3.04 printed, with your sentence on why 235 km cells cannot reach it.
> C) YES. If the sea floor alone breaks the crust guard, "both together" follows, the break recorded and the owner told first.
> D) YES, and I change my order of 448 accordingly: the sea floor alone gets trials on known seeds only (1 to 3, 401 to 406), no verdict; the forty stay closed for the ONE verdict on both together. One verdict on unseen worlds is worth more than two of which the second is on seen ones. Write into the plan now what "both together fails" leads to: the trials on the known seeds are then the only evidence on which half did it, named as such; no opening of the forty a second time.
> The land-share guard's lower side (446 b) is then computed for both together (the change actually judged); say so in the rule.
> 
> Viewer: the plate-history view (G5) will show fourteen plates; nothing to do, but tell the owner when they look.

**31 Dec, #209 is merged** (932509c, main's check passed). Correction to its record: the coordinator's word for the baseline is noted there as "18:25"; that was the coordinator's wrong clock time. By the machine's clock it reached the worker at about 18:15, before the start at 18:18.

**31 Dec, about 20:05, round 1 of the tuning: check passed, picks, word to start** (`tuning-rounds` 56840a0). Desert humidity limit with its uncertainty 0.3518 (two years), 0.3509 (three); s = 0.006809 from 34 years, rule and list committed before the number. Check of the constants met (albedo +0.0013 of 0.005; cloud effects -0.88 and +0.03 of 2 W/m2). Of 1024 sets 180 are allowed, 12 beat the start (J 17.01) in the screen.
**Question 452, decided by the advisor:** the third lane is x787 (third lowest J, 15.92, net +3.54). This changes the plan's pick rule after the screen's numbers were seen and before any run's, for this round only. The plan's rule would have given x706 (15.57, net +4.01), x596 (15.65, net +2.90) and x104 (16.94, nearest today's constants); x104's gain of 0.07 lies far below the 0.79 that counts. Every limit unchanged. Round 1 runs x706, x596, x787 overnight, 3 x 3 threads.

**31 Dec, 20:05: round 1 of the tuning has started** (x706, x596, x787; years 15 to 17; `tuning-rounds` a2c9911). **20:08: the sea-floor plan is complete on paper** (`plate-sea-floor-plan` b4cab12, question 451 written in): the tool refuses a verdict on the sea floor alone, trials on other than the known seeds and a second opening of the forty worlds. The random-sphere estimate is now 1.36 to 1.38 times the floor made (about 2.9 km2/a), Bird's numbers unchanged. Building waits for the coordinator's word after the tuning's long runs.

**31 Dec, 20:15, order to the merger: #210** (these notes, head 48edd46, checks green, documents only).

**31 Dec, #210 is merged** (5003e5d, main's check passed). The height rule's text in main still has the old order of verdicts; the change by question 451 is on `plate-sea-floor-plan` (b4cab12) and goes in with its pull request, before `tried_change` is named.

**31 Dec, 20:36, order to the merger: #211** (sea-floor plan and the rule's text by question 451, head b4cab12, checks green; no Rust file, no default).

**31 Dec, #211 is merged** (3f87be0, main's check passed). Single cited values from Bird's Tables 1 and 3 in the tool are fine; his data set stays out. Before the first trial the mends made after the tools' code review get a short review of their own.

**31 Dec, 21:03, the owner's yes to the radiation side piece** (through the advisor): steps 1 and 2 of `longwave-unshrunk-cost.md`, section 5, start now, outside the model: the form written, tested on made-up air, one practice reading. This lifts the ruling of 28 December (the table was the last attempt) for these two steps only. A slower and more accurate model is acceptable to the owner; that a slow model slows the feedback loop is to be weighed. **Not given:** the sealed columns, building it into the model, tuning with it, publishing anything beyond a description of errors.
Conditions: at most 2 threads, nice 19; pauses when the long runs need all 12; rule and limits committed before any number; no row repaired after the one reading; an end by the evening of 3 January, met or not. Local branch, not pushed. The coordinator reads the rule before the first number.

Addition of the advisor for the page of 3 January, if the reading is met: settle a planet with today's radiation, switch to the accurate one for the last years; what it saves, with its guards. Text only.

**31 Dec, 21:10, radiation side piece: rule committed before any number** (local f1a6f2b), read and accepted by the coordinator. **Question 453, decided by the advisor:** C1's stop for growth doesn't apply; it kept room for a shrinking to follow (the old rule's text doesn't state that reason), and nothing is shrunk here. P1 to P7 as written, 736 numbers, one miss is a miss, one reading. Left out knowingly: with the stop, the dry-air row (expected near 11.7 of 12) would very likely have ended the line. The growths are printed first, the narrow row is named as narrow; if the form is ever shrunk, the stop comes back.

**31 Dec, 22:13, radiation side piece: MISSED on made-up air,** 4 of 50 counted numbers, scored once (local 2be4aa0, checked in the raw output). The practice columns weren't read, the one repair wasn't used. Warm air aloft: largest heating error 58.9 K/day (limit 10.8, stage B 13.1); effect of the vapour aloft 1.51 W/m2 rms (limits 1.21 and 0.21, stage B 0.42). Hot wet air 0.559 of 0.556. Met: Earth-like air (at most 0.034 W/m2 at the ground), every wavelength interval. Cause: the vapour carried on is up to three times too strong above about 7 hPa; only part of it is explained. The limit "half of stage B's error" was almost out of reach for any such form; seen only afterwards, the coordinator had accepted it; two misses don't depend on it. **Question 454 (to the advisor):** end it now, or name a repair for one fresh draw. Advice: end it.

**Question 454, decided by the advisor, 31 Dec:** the radiation side piece ends now; no repair, no fresh draw, the practice columns stay unread. Two misses are far off and don't depend on the doubtful limit; that limit isn't changed after the fact. The result goes into main in words; the working branch stays local (449). For the hand-over: on practice columns the full table is good for the moist Earth; planets with much vapour high up need vapour data above about 100 hPa that the published table lacks; part of the cause isn't shown.
**On question 453 and owner rule 4** (a criterion's status is the owner's): decided by the advisor, owner informed on 31 December, not confirmed by the owner; without effect, nothing was read.

**31 Dec, 22:18:** the page on the side piece is read and accepted (section 9 of `longwave-table-result.md` and of `longwave-unshrunk-cost.md`). Taken into this branch; goes into main with the next pull request.

**Hab 1 and the longwave, a reading of saved columns (coordinator, 1 January 2027, 00:21).** The owner has decided that no radiation is built before our Hab 1 numbers have been seen against the THAI range. Ordered for that: Hab 1's own columns, day and night halves apart, information only. RRTMG can't be the reference: 38 % of the night half's air is colder than its absorption tables, the lowest layer everywhere (`planet-item-rules` cee658f, stopped before any flux). **So the earlier "-0.2 W/m2, right on average" for Hab 1 no longer counts as evidence that the longwave is right there.** Now ordered: heat by the line-by-line code, light by RRTMG on the day half if its tables reach. Limits fixed before any flux (ours less reference; plus = ours too warm): night half, heat down at the ground with clouds, 11 W/m2 or more "large enough for most of our excess over the models", 5 to 11 "a part", below 5 "not"; globe, heat kept at the top, 6 / 2 to 6 / 2. An instant error with air, vapour, clouds and motion held; one saved state.

**Hab 1 columns, the check of the reference missed; last attempt ordered (1 January 2027, 00:45).** Line by line against RRTMG on 12 warm Earth columns: heat lost 3.9 W/m2 (limit 2), heat down 6.1 (limit 5); no flux of Hab 1 was read (`planet-item-rules` c943a69). *Likely cause of the ground part, from the table's stage A:* RRTMG's older water continuum, not our code; the part at the top is not explained. **Ruling:** the reference of 24 December (`lbl_ref`, with self-broadening and both continua) replaces the simpler code. The check is changed after a miss, and that is said: same columns, same limits, but older continuum against RRTMG, like against like. Heat down held opens the night row, heat lost held the globe row; a part missed leaves its row unread for good. Then one reading with the newer continuum, limits as fixed, older less newer printed as the reference's own doubt. If both miss: "cannot be told with our tools".

**Tuning, round 1 read once: x787 is the winner (1 January 2027, 08:45; `tuning-rounds` 0cd258c, checked against the printed output and the score files).** T42, 2.4 h, 15 min, year 15 left out, 16 and 17 read; all nine years whole, code 0.

| | start | x706 | x596 | **x787** |
|---|---|---|---|---|
| J (lower is better) | 17.01 | 14.02 | 16.42 | **14.67** |
| change; chance | – | -2.99; 0.79 | -0.59; 1.25 | **-2.34; 0.79** |
| J without cloud water | 13.87 | 12.02 | 13.12 | 11.17 |
| N1, exact net, at most +4.02 W/m2 | +2.60 | **+4.18, not met** | +2.93 | +3.64 |
| H2, at most 4.40 W/m2 | -4.40 | -1.52 | -2.74 | -2.32 |
| limits | hold | hold | hold | hold |

x706 is out by N1, x596 is within chance. *To be known:* x787 was in the round through question 452; about 1.0 of its gain comes from terms the screen does not compute; its desert rain is near the limit (206 of 210 mm a year, one year 223); its net is 1.0 W/m2 above today's, so a free ocean would end about 0.7 K warmer (estimate). Next, by the plan: start and x787 three more years each (18 to 20), x787 at T21. No default changes before the owner's word. The machine stood idle from 04:16 to 08:42, because the connection of the sessions was down.

**Hab 1 columns read once (1 January 2027, 08:53; `planet-item-rules` f75afc1, checked against the printed output). Both rows "a part"; information, no verdict.** The new check of the reference held (older continuum against RRTMG: heat lost 0.18 clear, 0.60 with clouds, limit 2; heat down 0.63 and 0.22, limit 5). 256 columns of the one saved state of the information run, before the repairs and the tuning.

| ours less reference, W/m2; plus = ours too warm | number | class |
|---|---|---|
| night half, heat down at the ground, clouds in | +6.5 | a part (5 to 11) |
| globe, heat kept at the top | +4.3 | a part (2 to 6) |

- *Night half:* the top is right (+0.05), so the longwave moves heat from the air to the ground there and adds none. Worth about 2.3 K of the 5.9 K above the warmest model.
- *Globe:* longwave +1.4, about 0.5 K of the 3.0 K; light +2.9, about 1 K, nearly all of it in day-side clouds, which send back about 5 W/m2 too little there.
- *Not covered by any instant radiation error:* about 3.6 K at night and 1.5 K on the globe. All steps to kelvin are estimates with air, vapour, clouds and motion held.
- *Limits:* one saved state; the light rests on RRTMG alone; the reference was checked against a second code only in warm moist air.
- The earlier "-0.2 W/m2, right on average" does not hold line by line: the globe loses 1.4 too little, all of it on the day half.

*Correction to the entry on round 1 above:* the three further years are years 18 to 20 for x787 but 15 to 17 for the start run, which had ended with year 14. Running since 08:46.

**Two gaps in the rule for years 4 to 6, closed before any reading (1 January 2027, 08:57; `tuning-rounds` 8814ddf, `docs/plans/earth-tuning-years-4-6.md`).** (A) "Still better in J" means beyond chance, by the chance paragraph of the same section; better within chance reads "gain not confirmed". (B) Desert rain: the limit of 210 mm a year stays and gets no allowance. *Known beforehand:* the years scatter by 31.6 mm, x787 stood at 206, and a miss by chance alone has about 45 % likelihood (estimate); the allowance of question 450 would have made it 228. Not taken, because the wish arose from the winner's own place, and a miss only brings the case to the owner. The chance error is printed beside the row.

**Question 455, owner's decision, passed on by the advisor (1 January 2027, recorded before any result of years 4 to 6 was opened): desert rain is judged with its uncertainty.** The limit at T42 stays 210 mm a year; it is missed only if the mean of the n years read exceeds 210 + 31.637033/√n (three years: 228.2656). Strict 210 is printed beside it. This replaces point (B) above.
- *For the record:* changed after round 1 was seen (x787 at 206) and before years 4 to 6 were read.
- Under this wording the start run with 12 h smoothing at T42 (232.26, two years, limit 232.37) would have held every limit, by 0.1 mm. No earlier verdict is read again now. The 12 h setting gets a second look soon under the same wording, so the wording is not for years 4 to 6 only.
- *Known fault:* a desert really too wet by up to 18 mm a year can pass. T21 keeps 210.

**Question 456, owner's decision, passed on by the advisor (1 January 2027): no radiation building before 20 January; a paper test of one day is allowed.** It asks whether the published vapour tables of Chaverot and co-workers (CC BY 4.0) are fine enough above 99 hPa to complete stage B, for the hand-over notes only. Conditions: rule and limits committed before any number, one reading, no repair afterwards, about one worker day and under 2 machine hours, gives way to the tuning; the continuum permission of 422 holds for this offline test, and nothing with continuum values is pushed. Main risk, named beforehand: one pressure point per factor of ten, and 60 K between temperatures.

**Question 457, decided by the advisor (1 January 2027, recorded before years 4 to 6 were read): a second look at the 12 h smoothing tonight, only if x787 is confirmed.** With x787's constants: T42 four years from the end of year 16 of the 12 h start run, one left out, three read, against x787 with 2.4 h, years 18 to 20; T21 beside it, 6 years, on one thread. About 8 h on 5 threads (estimate from measured years). If x787 is not confirmed, nothing starts.
- *Rule, T42:* 12 h replaces 2.4 h only if every limit holds in the wording now in force (450, 455) and J is lower beyond chance.
- *Rule, T21, judged apart:* only if the row of clear harm of 31 December is not lost again and no other row is lost that 2.4 h keeps. Otherwise T21 keeps 2.4 h, whatever T42 shows. Anything less leaves 2.4 h in place.
- *Printed beside the verdict:* desert rain and humidity year by year with both wordings, and the Courant numbers.
- The run gives a verdict only. The smoothing of the coupled run and of the planet round is the owner's decision; both wait for it.

**1 January 2027, 15:22, question 456, paper test of the published vapour tables: NOT USABLE AS READ** (read once; 36 of 49 numbers met, 13 missed; checked in the raw output; `docs/plans/longwave-vapour-aloft-result.md`, its rule beside it, local commits 3518b72 and 50975aa). In very thin air the tables make vapour absorb far too strongly, even at their own points: an even layer sends out 90 to 240 % too much heat at 0.01 hPa, 34 to 57 % at 1 hPa, 1 to 10 % at 10 hPa, and is right within 2 % at 32 and 100 hPa. So the coarse pressure grid is not the main fault. Warm air aloft: largest heating error 17.2 K/day (limit 5.4). Hot wet, cold and very dry columns met every row. The cause was not searched. Nothing is built; the route left for the hand-over is to compute the vapour above 99 hPa with our own lines, a new line that needs the owner's word.

*Correction to the side piece of 31 December (454):* its largest miss, 58.9 K/day, lies above 0.5 hPa, where the line-by-line judge held its absorption constant; for one warm layer it is 11 % too high at 0.2 hPa and within 1 % from 0.5 to 50 hPa. The number should not be quoted without this. Inside the judge's range the largest miss is 32.5 K/day (limit 10.8), so the verdict stands.

**1 January 2027, 15:58, tuning, years 4 to 6 read once: GAIN NOT CONFIRMED** (rule at `tuning-rounds` adfa58f; checked in the raw output). All 12 years ended with code 0.

| T42, three years | today's constants | x787 |
|---|---|---|
| score J, lower is better | 16.07 | 15.51 (gain 0.56, chance 0.81) |
| J without cloud water | 12.95 | 11.88 (gain 1.08, chance 1.08) |
| exact net, W/m2 | +2.71 | +3.57 |
| clouds' sunlight error H2, W/m2 | -4.31 | -2.06 |

- x787 also loses a named row: storm index G 2.15 in year 18 (limit 2.0 in each year); the other years have 1.52. Every other limit holds. Desert rain 186 mm a year, kept under both wordings, so question 455 changed nothing in the verdict.
- Today's constants miss one limit too: desert humidity 0.3518 of 0.3509.
- Most of round 1's gain of 2.34 is gone. About 1.0 of it came from two terms (E6, E7), which now show none.
- T21, years 14 to 18: no row lost by x787 alone, but it is further off than today's constants in the net (+4.81 against +2.82 W/m2), land rain and land evaporation; the rain map is slightly better. *The tool for this T21 comparison was written during the reading and reviewed afterwards: its sizes in units of chance were 1.41 times too large and are corrected (net +3.7, land evaporation +2.8, rain of the driest class +2.7, all land rain +2.4, Amazon and Congo +2.05 allowances); every measured value is unchanged and the same five rows stay worse.*
- By the rule no other set moves up, no second round starts, no constant changes; the owner decides. The second look at 12 h (457) had x787's confirmation as its condition, so it isn't started. The independent rows weren't read.

**Question 458, open, for the owner: what follows?** *Coordinator's advice:* keep today's constants and end the tuning here.

**1 January 2027, after the reading, question 457 changed by the advisor: the 12 h smoothing gets its second look tonight with today's constants, T42 only.** Four years from the end of year 16 of the 12 h start run, 15 min step, one left out, three read alone, against years 15 to 17 of the start run (2.4 h). The T42 rule stays: every limit in the wording in force and J lower beyond chance, otherwise 2.4 h stays. *Known beforehand:* the start run's 16.07, and 15.63 for 12 h on two years with a 10 min step. T21 keeps 2.4 h without a run, since 12 h lost there with these constants. So the planet tests (T21) no longer wait for this look; the coupled run and the CO2 pair do.

**On 458, the advisor agrees with the coordinator's advice;** the owner has not decided yet.

**1 January 2027, 16:04: the 12 h look with today's constants runs** (`tuning-rounds` c93b16e, `docs/plans/earth-tuning-12h-own.md`; page and case checked before the start). About 7.7 h on 4 threads (estimate).

**Question 459, the planet questions of 5 January answered early (advisor, 1 January 2027).** Decided, because the paper wins over our case:
- Item 1: water layer 5 m and mixing ratio as published, before its judged pair (8 to 13 January). The factor 0.22 stays a named difference, the step stays 200 s. *Known beforehand:* a miss is likely, and the slow case may lose its "met".
- Ben 1: star spectrum BT-Settl as in the protocol; the case is judged anew.
- Item 7: the ends of its runs may be the spin-up of judged ones, if the judged run meets SPEC.md 9.5.2 on its own years; a fresh start at 0 degrees only if item 7 is judged. One run at 60 degrees as information (this changes 431 G); 0, 60 and 90 are compared with the paper, 23.5 and 54 are ours and named so. The case is checked against the paper first, the water layer's depth above all.
- Item 2: named "met with an older set-up, not judged again".
- Item 6: the paper's own run with 355 ppm CO2 beside the series without CO2, as information.
- Order: Hab 1, item 6, item 4, then the rest. The mend of the first step's rain (434) is sized now and comes before the judged runs of January if it is a day's work.

*Still with the owner:* today's constants and 2.4 h for the round (with 458); the round is information except Hab 1, Ben 1 and item 5, which would count as judged, with one named first day left out of the water closure; a single run over 24 h, if it can't be cut in two.

**Question 460, a place under the star for a locked world (owner's wish of 1 January 2027; plan accepted by the advisor; branch `star-overhead`, `docs/plans/star-overhead.md`).** Step 1: a page in the viewer that takes a world, a place, a star and its light and writes a case. Step 2: `toyclim world turn` makes a turned copy with the place on the equator. Conditions:
- First a trial without the viewer, 30 and then 200 days at T21: no locked run with both land and sea is on record. If it breaks down, it stops there and the advisor hears of it before any viewer code.
- Sea: 1 m as the default (quick look), 50 m as the second choice, each with a note on how long it needs to settle.
- An exception to the putting-off of 29 December for this page only. AD Leo only with a published luminosity and mass. Such a run is information, no benchmark.

**459, first step's rain (434):** the mend is about 2 h of work (estimate) and is built beside the planet round, in before item 1's judged pair, not before the round's freeze. Its use and a new reference for the six `scripts/regress` cases wait for the owner's yes. The question of a run over 24 h fell away: it was item 2, which isn't judged again.

**1 January 2027, 16:25, planet round ready up to the freeze** (`planet-tests-january` 24b570d, plan section 9; today's constants, 2.4 h; 568 thread-hours with items 4, 6 and 60 degrees, estimate). **Changes to 459, by the advisor:**
- *Order:* Hab 1; item 6 at 355 ppm CO2 and its partner at 1200 W/m2 without CO2; Ben 1; item 5; then 60 degrees and the rest. Last, and only if time is left: item 6 at 1600 and 2000 W/m2 and item 4, whose air has no CO2 (known longwave fault, 394). The coupled run goes before that last group.
- *Item 1* leaves this round and comes back with its published water layer and mixing ratio.
- *First day of items 4 and 6* (436 widened): excused in these information runs, though a little ice forms at the poles in the first step, and only where the check finds the exact missing sum; named in front of each row, until the mend.
- *No excused day for judged runs:* Ben 1 has no water, Hab 1 misses 0.005 mm and item 5 0.0005 mm, of 0.36 allowed (measured).
- *With the owner:* today's constants (458), and whether Hab 1, Ben 1 and both runs of item 5 are judged in this round.

**1 January 2027, 19:03, 460: trial held, step 1 accepted, merge of #212 ordered** (head edbe21f, green, contents checked; branch stays; merged as 799912a). The first locked world with land, mountains and sea held for 30 and 200 days at T21 by limits written beforehand, and for 30 days with today's constants. It had not settled: after 200 days it still lost 29 W/m2 at the top. The page "Locked world" also opens an imported world (tried by the coordinator). Step 2, turning the world, is ordered.

**1 January 2027, 19:30, 434: the mend is built and waits for the owner's yes** (`first-step-rain` 2883a89, checks green, medium review mended; no pull request, no new regress reference). In step 2 of a fresh start the ground and the books get twice that step's amounts less those of step 1. Water missing from the air's books after step 2 falls from up to 7.0 mm to 0.000 mm in all six cases tried (measured). Earth runs from a saved state are bit for bit unchanged, T21 one day and T42 six hours (measured). Every fresh start changes, so the six `scripts/regress` cases need a new reference. *To watch:* item 4 at 3000 K still misses 0.32 mm after two days (limit 0.36 over a first piece), read as the time stepping's own wobble and not checked; it stands in the round's last group.

**1 January 2027, evening, 459: the planet round's first group starts before the owner's answers, on the advisor's decision.** Reason: 8 threads stood idle. Today's constants, 2.4 h, today's program; nothing is switched. The answers on the constants (458) and on what is judged stand as "pending" in the frozen record; no answer was filled in for the owner. Nothing is opened or read before both are given, except health (running, exit codes, Courant number, disk). If the owner chooses more tuning, the runs pause; if the constants change, they are made again.

*Added to 459, coordinator, 1 January 2027:* for items 4 and 6 (information only) "nothing on the ground after step 2" means at most 1e-4 mm. The check found a trace of snow, 2e-9 to 1.4e-7 mm (measured); the zero noted on 31 December was a rounded print. The limit was chosen after these numbers were seen. Missing water and exact sum agree within 0.0001 mm in all 19 fresh cases (allowed 0.01).

**1 January 2027, 460: step 2, `toyclim world turn`, accepted; #213 merged as 47ebeb3** (head 936dfe2, green, contents checked). A turned test world held for 30 days. *Ruling on the tool's own third test:* "there and back" missed its limits as first worded (land share of the cells 0.016 and 0.027 rms at T21, limit 0.01). Cutting the coarse old map into 0.25 degree pixels without any turn gave the whole difference, so the test now compares maps with equal pixels, limits unchanged, and is met (0.0014). Changed after the numbers were seen; the miss stays on record.

**Question 461, open, known fault: a coarse map is shared out to the model's cells by whole pixels** (`box_average`, `crates/toyclim-core/src/grid.rs:294`): a pixel belongs to the cell its centre lies in, even where a cell's edge runs through it. Against sharing by exact area (measured by the worker, script not in git): test world with 1 degree pixels 0.014 rms in the land share at T21, 0.027 at T42, single cells up to 0.30; Earth's map (1/12 degree) 0.001 and 0.002. The globe's land is right to 0.001. Nothing is changed: a mend would alter every world's case, Earth's too. It waits until the judged runs are over.

**Owner's decisions of 1 January 2027, evening, passed on by the advisor (458, 459, 434):**
1. *458 closed:* the search for better constants ends. Today's constants stay; no more years, no second round. All planet tests at T21 use them with 2.4 h smoothing.
2. *459 closed:* the planet round is information, except Hab 1, Ben 1 and both runs of item 5, which count as judged. Named before any result was opened.
3. *434:* yes to the mend of the first step's rain and to a new reference for the six `scripts/regress` cases.

The smoothing at T42 stays open until the 12 h look is read (457).

**2027-01-01, 22:15, old results cleared (owner's decision, selection with the advisor).** Deleted: the worktree `tcm-wt-worldplan`
(its branch is in main); the build files of `tcm-wt-veg`, `-physfix`, `-physfix3`, `-screen`, `-column`, `-lowco2`; the field files and
programs of `maps/out/showers-design`, `hadley`, `info46_crash`, `veg/out/bitwise`, `physfix/out/infoyear`, `physfix3/out/radint`, whose
tables, logs, cases, scripts and figures stay; `out/regress` in seven worktrees (made anew by `scripts/regress`), except
`physfix/out/regress/kept-energy-smoothing-against-aa0e175a59d3`. Kept whole: `maps/out/ladder` and `physfix/out/energy_smoothing`, because
`tools/tuning_dry_spread.py` and `tools/ladder_sheet.py` read the weather files of these years; and everything else. 98 GB free.

**2027-01-01, 22:35, question 434: the mend waits.** The water closes in all moist cases, but the mend also corrects the land's heat, and the
land's surface after a fresh start is then worse for some hours (test world, against steps of 60 s: 7.8 K instead of 3.0 K after step 2, 0.55
instead of 0.40 K after 6 h; `first-step-rain` 97c95f4). Coordinator: no new reference and no pull request; a variant that corrects only the water
over land is built and tested, with limits for the land's first day set beforehand. The anchor of today's Earth in `scripts/regress`
is not touched: the owner's yes names the six cases only. Advisor, 22:36: the water-only variant is covered by the owner's yes if the limits are set before its first run
(land surface no worse than today at step 2, 80 min and 6 h beyond the twins' spread), its heat books of the first day are reported and stay
within today's closure limit, and the record names the harm of the first form. The new anchor of the T42 Earth goes to the owner as one question
after the measurement, by 5 January.

**2027-01-01, 23:35, question 434: the water-only variant is measured** (`first-step-rain` 8102b0e, limits in 308fd38 before its first run). The
land's first day is as today (at most 0.0004 K worse); dry case and saved-state runs are bit-identical. Heat missing over the first day: test world
0.001 W/m2 (today 0.13), T42 Earth 0.458 (today 0.429): the limit 0.5 is kept, "no larger than today" is **missed**, because two other errors no
longer hide part of the land's. With the advisor. Still to be explained: the air's water books over the first day are worse (0.016 mm against
0.002 in the test world). Until then no new reference and no pull request.

**2027-01-01, 23:57, question 457: read once, 2.4 h stays at T42** (`tuning-rounds` 8d0cc59, raw output checked by the coordinator). 12 h with a step
of 15 min, today's constants, years 18 to 20: every limit kept (horizontal Courant number 0.796 of 0.8), but J 16.62 (16.48, 16.43, 17.05) against
16.07 with 2.4 h; below 15.26 was needed. 12 h keeps the desert's humidity (0.3351), which 2.4 h misses (0.3518, limit 0.3509): that miss stays a
known fault. Nothing is switched. The cases of the coupled run (T42, 2.4 h, 15 min) and of the 400/800 ppm pair (T21, 2.4 h, 20 min), both with
today's constants (458), are prepared, not started.
Advisor, 2 January: agreed; the coupled run comes after the judged planet runs (Hab 1, item 6 twice, Ben 1, item 5) and before item 7.

**2027-01-02, 00:00, question 434: both mends are wrong in the long run; not merged** (`first-step-rain` 408462b). Books that close right after
step 2 close only the chain of even steps. What lasts is the gap of the mean of two time levels, settled at step 2: today -F1/2, both mends
F1/2 - F2 (F1, F2: evaporation less rain of steps 1 and 2; measured over 31 days, algebra checked by the coordinator). Today against the narrower
mend: test world 0.003 and 0.016 mm, T42 Earth 0.003 and 0.007, locked planet with a big first rain 1.157 and 0.317. So today's books
are right for a flux that runs on and miss half of a first rain that is a shock, once per fresh start. The yardstick "closed after step 2" was wrong;
the coordinator had accepted it. Coordinator's advice: no mend, the fault goes to the known faults. With the advisor.

**2027-01-02, 434 decided (advisor): no mend.** Main stays as it is; `first-step-rain` stays unmerged and is kept for its measurements. The fault goes
to the known faults: lasting gap = half of the first step's evaporation less rain, fixed at step 2, fresh starts only, its four measured sizes, the
largest first rain of the round (item 9 at 3 bar, half of it 6.9 mm), the wrong yardstick, and the formula F2 - F1/2 for rain alone as the candidate
with its condition. Every fresh start's record prints half of its first rain. No check is reworded to allow it; how item 1's pair is asked for water: next
paragraph (SPEC.md: 1e-3 mm/day, where a window is named the whole run). The T42 Earth anchor and the six references stay.

**2027-01-02, item 1's judged pair, water closure (coordinator's proposal, agreed by the advisor, before any run of the pair).**
1. Limit as in SPEC.md, 1e-3 mm/day, over the whole run from the first step **and** over the years read; both must hold, otherwise the run is not sound.
2. The first piece is printed by itself with half of the first rain beside it; if it misses, it says MISSED.
3. No exception. The run length and the years read are fixed in the commit that carries this rule to the pair's page, before the pair starts.
4. On record: the check of every saved piece (`tools/planet_round.py`) was our own and stricter than SPEC.md. The judging of this pair was moved to
SPEC.md's window on 2 January, before any run of it, because of the lasting gap of 434. Known then: 1.35 mm (slow) and 0.003 mm (fast) after step 2
with the old set-up (980 Pa, 1 m).

**2027-01-02, coupled run and 400/800 ppm pair prepared, not started** (`tuning-rounds` 0354efe; rules in `docs/plans/earth-coupled-after-tuning.md`
and `co2-pair-after-tuning.md` there). Known beforehand: the coupled run probably ends near 292.8 K, a miss of the 292 K. Advisor, 2 January: yes to K1 to K4 and
C1 to C4 as proposed: P6b and P4 criterion 4 are not judged anew; Courant number above 0.8 named, above 1 stops; one repeat of ten years for both
members of the pair together; the pair keeps December's smoothing form, which page and hand-over say plainly. A miss of 292 K is written down as
expected and recorded as MISSED if it comes. Second review and one
model day of each case done (87e92a7: code 0, finite, Courant number at most 0.55, repairs on); about 26 years in the 30 h, the pair about 12 h. Ready.

**2 January 2027, 02:37: Hab 1 (item 3, judged, T21) read once: UNDECIDED, because the run is not settled.**
All five rows lie inside their limits with their whole error: global 248.9 ± 0.4 K (224.6 to 252.6), day side 267.0 ± 0.2 (257.6 to 270.0),
night side 230.8 ± 0.6 (191.6 to 235.1), cloud cover 0.579, albedo 0.240. But the trend of the last ten years is −0.091 ± 0.038 K/yr (limit 0.02),
while ice on the dark side grows from 6.2 to 8.7 m; with its heat counted the balance passes (−0.03 W/m², limit 0.3). By the gate's count
"undecided" is not met. Against the four THAI models the planet is warm: 3.3 K above the warmest in the global mean, 6.6 K on the night side.
Checked by the coordinator from the daily output: yearly means fall from 249.46 K (year 11) to 248.47 K (year 20), trend −0.0912 K/yr.
Result page `docs/plans/planet-tests-january-result.md` on `planet-tests-january` (6da869a). The round's rule says no run is prolonged; whether this
one is, is asked of the advisor. The queue is held after item 5 (items 7, 9 and 2 passed over) so that the coupled run can go in.

**2 January 2027, 02:38: Hab 1 is prolonged once, by 30 years (advisor's decision; the owner is informed on 2 January).**
First reading after 20 years: UNDECIDED, not settled (trend −0.091 K/yr, limit 0.02). Plan rule 5 (no prolonging) was changed for this one run
**after the result had been seen**. Reason: the rule is there so that no run is lengthened until a row happens to pass; here every row is inside,
the cooling moves the planet away from the near limits, and only the settling is missing. Same program, case, rows and limits; 30 pieces of 366 days
in one go from the restart state, the last ten years read; the 20-year numbers stay beside the later ones. Still not settled: "undecided" stands,
no second prolonging. For every other run of the round rule 5 stands; an unsettled Ben 1 or item 5 is a question of its own. The coupled run waits for it.
*Noted for the land-and-sea run of a locked planet, to be offered to the owner afterwards:* start colder or with ice, since growing ice under a 1 m
water layer needs about 50 years to settle. Ordered beside it: a look inside the night side on years 11 to 20 (heat carried over, cold layer, clouds, ice).

**2 January 2027, 16:08: why Hab 1's night side is warm (information, years 11 to 20; `planet-item-rules` f9b004b, page `hab1-columns.md`).**
The air carries no more heat to the night side than in the warmest model at most (157.1 W/m²; models at most 131 to 159). The excess sits in the clear
air between air and ground: 152 W/m² come down there, 97 to 136 in the models, and the air at 850 hPa is 20 K warmer than the ground, 27 to 35 in theirs.
Of the 7.5 to 11.9 K of excess against the three warmer models, in the ground's emission temperature, clear air is 4.1 to 7.5 (of it about 2.2 the known fault of our longwave, an estimate),
growing ice about 1.5 (estimate), clouds under 1. **1.9 to 5.4 K stay without a proven cause.** Columns against line by line: 6.0 W/m² too much heat
down at the night ground (old run 6.5). Night budget closes to 0.01 W/m². No fix proposed; sent to the advisor.
After the restart of the machine (15:45) the queue goes on with item 5; 355 ppm, 1200 W/m² and Ben 1 have ended and are not read yet.

**2 January 2027, 16:14: Ben 1 (item 3, judged, T21) read once: UNDECIDED, not settled; one row lies outside. Question 462.**
T_s 228.1 ± 0.2 K, limit 209.5 to 223.5: **outside by 4.6 K**; albedo 0.266 inside (0.255 to 0.315); outgoing longwave 165.2 ± 0.3 W/m² inside (158 to 166;
166.2 in the old run with a blackbody star). Trend −0.036 ± 0.054 K/yr (limit 0.02), balance −0.14 W/m² (passes). Checked by the coordinator from the
daily output: the trend comes from the first year read alone (228.72 K in year 2; 227.91 to 228.07 K in years 3 to 11, trend +0.003 K/yr over these nine).
**462 (open, to the advisor):** prolong Ben 1 by one year, the last ten read, or leave it undecided? It would most probably turn "undecided" into "not met".

**The same reading, information only: item 6 at 1200 W/m².** Without CO₂ 240.8 ± 0.5 K, albedo 0.369 (paper 230 K, 0.45); with 355 ppm 246.3 ± 0.6 K, 0.403
(paper 237.5 K, 0.45). So CO₂ warms our planet by 5.5 ± 0.8 K, the paper's by 7.5 K; ours is 9 to 11 K warmer and darker in both. Neither is settled (−0.12 K/yr,
ice still growing). The run without CO₂ carries the known longwave fault (394). Pages on `planet-tests-january` (c803151, checks green).

**Hab 1's 30 more years run since 15:54** (length and years read fixed before, 9795cd2; 4 threads beside item 5's 8; first new piece 1190 s; end about 01:50 on 3 January).
**GABLS1:** measured on 26 December, as the list of known faults says; the coordinator's doubt of this afternoon was wrong. An information test of mixing under stable
air on Hab 1 (`ri_crit` 0.25, five years, no default touched) is being prepared; read only after the judged reading of Hab 1's new years.

**2 January 2027, 16:15: 462 decided (advisor): Ben 1 gets one more year, years 3 to 12 read once, same rows and limits.** First reading UNDECIDED, the trend coming
from year 2 alone. Plan rule 5 was changed for this run **after the result was seen**; the owner is informed on 2 January. The expected verdict, NOT MET for the
temperature, is named before the year is run: the change can only go against us. With the verdict stands the known cause, today's longwave in cold dry air
(the 54-term form gave 215.2 K on its branch, inside, but that run was itself undecided by its frozen rules, question 322:
"strongly supported, not established"), and no more than that. For the rest of the round, written before item 5 is read: a judged run whose first
read year still shows the start may have its read window moved one year later, once, fixed before the extra year is run (the coordinator adds how it is recognised:
the trend of the ten years read misses its limit, that of the last nine keeps it). Hab 1's prolongation stays without a second one. The year runs as soon as threads are free.

**2 January 2027, 16:26: Ben 1's extra year is armed, not run** (`planet-tests-january` 5d56c85; rule and expected NOT MET committed before, a078469). It starts with 2 threads
by itself once Hab 1 or a run of item 5 has ended. Five entries above had times ahead of the clock by up to 35 minutes; corrected to the commit times.

**2 January 2027, 16:30: the mixing test on Hab 1 is ready, not started** (`planet-item-rules` bec3080, page `hab1-columns.md`; rule committed at 00989ff before the trial days).
One key differs, `ri_crit` 0.25 instead of 1 (a published value); five years from day 7320, years 24 and 25 read beside the unchanged run's. Mixing "is a part" if the air at 850 hPa
less the ground, night half, grows by more than 0.86 K (ours 20.4 K, models 27 to 35 K). Accepted although the key also makes the layer shallower over warm ground by day: the test
gives a direction, not a size, and no default follows from it. The night ground's budget: touch, ice and the rest give 12.7 W/m² in ours, 1.4 to 18.9 in the models, so it shows
neither too strong a mixing nor the contrary. Read only after the judged reading of Hab 1's new years.
**Order of the night, by a small script that needs no session:** Ben 1's extra year when threads are free, then the mixing test (4 threads) once Hab 1 and Ben 1 are done,
and the coupled run (8 threads, 30 h) once both runs of item 5 have ended too. Never above 12 threads. The owner was told of the coupled run on 2 January.

## 2026-12-30 (coast-specks) — P10 G2: coast specks and frayed teeth: count, cause, form and limits written; nothing built (branch `coast-specks`, on `world-tiles`)

**In plain words:** we now have a count for small islands, ponds and frayed teeth along coasts, the same for Earth and for our worlds. Our coasts have 1.4 to 3.3 times too many. The cause is the fine bumpiness added everywhere: near sea level it is about three times stronger than on Earth, so it pushes land under water and sea floor above it. The plan is to use Earth's own measured strength there.

- **Tool:** `tools/g2_coast_specks.py`, reviewed (medium): three findings in the count (teeth of one pixel missed, slanting inlets cut into ponds, small pieces borrowing "wide" from the other coast) and two in the text, all mended before any limit was handed over; eleven made shapes as wanted. The mends were not reviewed again.
- **Per 1000 km of coast, seeds 1 / 2 / 3 against Earth:** islets 0.72 / 0.99 / 1.00 (0.45), teeth 3.16 / 4.31 / 3.59 (1.91), ponds 0.28 / 0.67 / 0.35 (0.20), notches 3.25 / 4.21 / 3.55 (1.89).
- **Texture near sea level (Earth's map):** 159 to 215 m rms between −200 and +200 m; Earth away from steps 53 to 90 m.
- **Waits:** form and limits, `docs/plans/p10-g2-relief.md`, section 8g, for the coordinator's yes.

## 2026-12-31 (coast-specks) — P10 G2: coast specks, the one round: not passed (branch `coast-specks`)

**In plain words:** near sea level the bumpiness now has the strength measured on Earth. Low flat coasts became calm, ponds became fewer by 29 to 42 %. But small islands did not become fewer: most of them are tops of the bumpiness on sea floor deeper than 500 m, which this change does not touch. By the limits it fails. It stays switched off.

- **Form and limits** approved by the coordinator before the round (30 Dec, 23:37). Texture fitted once on Earth, 0.970 / 1.162, settled. Seeds 1 to 3 once.
- **Per 1000 km, new, seeds 1 / 2 / 3 (limit; today):** islets 0.82 / 0.99 / 1.09 (0.562; 0.72 / 0.99 / 1.00) missed; teeth 2.85 / 3.35 / 3.36 (2.382; 3.16 / 4.31 / 3.59) missed; ponds 0.20 / 0.39 / 0.24 (0.253; 0.28 / 0.67 / 0.35) missed on seed 2; notches 3.14 / 3.57 / 3.51 (2.356; 3.25 / 4.21 / 3.55) missed; winding 2.11 / 2.42 / 2.28 (at most 2.216) missed on seeds 2 and 3.
- **The base without texture meets every one of these rows on every seed,** so all misses are the texture's.
- **Rows of round three:** none worse; land slopes 1 to 5 % steeper than today.
- **Cause of the islands left:** 59, 70, 65 % of them stand on a base deeper than 500 m, where the texture's table still holds the steps between continent and deep sea.
- Table, causes, pictures: `docs/plans/p10-g2-relief.md`, section 8g, "Coast specks, measured". Next: a text for the plains.

## 2026-12-31 (plains-text) — P10 G2: the plains: what is wrong, one form, limits written; nothing built (branch `coast-specks`)

**In plain words:** Earth has calm regions and rough regions. Ours are bumpy everywhere by the same amount, because the fine texture is spread evenly. On Earth, the difference in height between a tile and its neighbours tells best how rough the ground inside is; age and distance to a range tell almost nothing more. The plan is to add only as much bumpiness as Earth has at such a place, in patches, and none where the ground is already rough enough.

- **Tool:** `tools/g2_plains.py`, twelve checks on made maps; reviewed (medium): nine findings on the estimate and the options, all mended, none on the counts; the mends were not reviewed again.
- **Land, Earth against today's seeds 1 / 2 / 3:** roughness of the calmest tenth 18 m against 143 / 103 / 123; rough over calm places 16.4 against 2.6 / 2.8 / 2.7; land flatter than 1 in 1000: 28 % against 1.4 / 2.4 / 1.9 %. The base without texture: 51 / 63 / 64 %.
- **What explains Earth's roughness:** height differences to neighbour tiles of the same crust 0.58 (land and shelves), 0.36 (ocean floor); height 0.39 and 0.02; distance to a range 0.32 and 0.01; age of the ocean floor 0.05.
- **Expected (estimated):** flat land 34 / 47 / 47 %; the median slope on seeds 2 and 3 about 0.0012, below the owner's floor of 0.0022, so a miss there is expected beforehand.
- **Waits:** form, limits and two questions, `docs/plans/p10-g2-relief.md`, section 8h, for the coordinator. Picture: `docs/figures/P10/g2/plains_roughness.jpg`.

## 2026-12-31 (plains) — P10 G2: the plains, the one round: not passed, but the even bumps are gone (branch `coast-specks`)

**In plain words:** the fine bumpiness now goes where Earth has it. Plains are plains, rough regions are rough, on land and at sea, and small islands became as rare as on Earth. Three things fail: rough patches punch lakes into land a few hundred metres high, coasts still have too many teeth, and the plains of two worlds are flatter than Earth's, because their plate history made them so. By the limits it fails. It stays switched off.

- **Form and limits** as approved (`docs/plans/p10-g2-relief.md`, section 8h); expected miss written before any map. Law fitted on Earth, share of the texture corrected once there (0.63 to 0.5965, then settled, 0.992). Earth's own map in this form: flat land 29 % (28), median slope 0.0021 (0.0022).
- **Seeds 1 / 2 / 3, today → new:** land flatter than 1 in 1000: 1.4 / 2.4 / 1.9 → 26 / 40 / 41 %; calmest tenth of the land 143 / 103 / 123 → 15 / 12 / 11 m (Earth 18); islets 0.72 / 0.99 / 1.00 → 0.31 / 0.43 / 0.54 (limit 0.562). All seven new rows met on all seeds.
- **Missed:** teeth 2.99 / 3.23 / 3.48 (2.382), notches 2.90 / 2.96 / 3.34 (2.356), ponds 0.63 / 0.55 / 0.54 (0.253; worse than today on seeds 1 and 3); winding on seeds 2 and 3; median land slope on seeds 2 and 3, 0.0014 and 0.0015 (0.0022), as expected, about nine tenths of it the base's; on seed 3 also the spectrum at the tile's width (+0.141) and the lowest 1 %.
- **Cause of the ponds:** the law knows how much neighbouring tiles differ, but not how high the land stands.
- **Review (medium) before the seeds:** five findings in the table and in what is refused, all mended, not reviewed again. Without `--plains` nothing changes (seed 2 byte-identical).
- Next, not begun: the coordinator's reading. Table, causes, pictures: section 8h, "The plains, measured".

## 2026-12-31 (height-text) — P10 G2: height in the law of the plains (question 430): text only, nothing built (branch `coast-specks`)

**In plain words:** the plains form makes lakes in land a few hundred metres high, because it doesn't know how high the land stands. On Earth, land near the sea is calmer, high land rougher, and the lows of rough coastal land rarely reach below the water. The text adds both, measured on Earth and compared with the world's own sea level. The lakes should fall to about half or less. Whether that beats today's map on world 1 is a toss-up, and that decides the piece.

- **Form:** size times (height / relief / 2.302)^0.551, kept to 0.653 to 5.214; a 72.7 m, b 1.075, s 0.858; a low must be 1.8 times as deep as the land is high to be flooded (L 0.556). Continental crust only. Fitted once on Earth; the misfit over classes of relief and height falls from 0.30 to 0.21. A world without sea gets the law without height.
- **Earth's own map, 8h → proposed (ETOPO), per 1000 km:** ponds 1.17 → 0.42 (0.20), teeth 4.49 → 2.97 (1.91), notches 4.54 → 2.80 (1.89).
- **Expected, seeds 1 / 2 / 3 (estimated):** ponds 0.30 / 0.24 / 0.27 (limit 0.253; today 0.280 / 0.668 / 0.347); teeth 2.5 / 2.7 / 2.8, missed; notches 2.4 / 2.3 / 2.6; median slope missed on seeds 2 and 3.
- **Not meant to mend:** knobs without direction, too smooth high plateaus.
- **New seeds 401, 402, 403,** no use found in the record; printed beside 1 to 3, not judged, not made before the program is frozen.
- **Waits** for the coordinator: `docs/plans/p10-g2-relief.md`, section 8i. The trial scripts were not reviewed.

## 2026-12-31 (height) — P10 G2: height in the law, the one round: not passed, the ponds decide against it by seed 1 (branch `coast-specks`)

**In plain words:** the lakes that the plains form punched into the land fell to about half or less. On two of the three test worlds there are now fewer than on today's map, on the first one still more. The rule asked for all three, so the piece has not done its job. Plains stay plains, and coasts are calmer than in any form before. It stays switched off. Three worlds never seen before show the same as the old three.

- **No row is met on seeds 1 to 3 and missed on two of 401 to 403.**
- **Ponds per 1000 km, today → 8h → new** (limit 0.253): seeds 1 / 2 / 3: 0.280 → 0.628 → 0.333; 0.668 → 0.550 → 0.214; 0.347 → 0.544 → 0.256. New seeds 401 / 402 / 403: 0.261 → 0.463 → 0.259; 0.221 → 0.504 → 0.183; 0.317 → 0.481 → 0.258.
- **Still missed, seeds 1 / 2 / 3:** teeth 2.47 / 2.66 / 2.77 (2.382), notches 2.42 / 2.43 / 2.72 (2.356), median slope on 2 and 3 (0.0017, 0.0018; 0.0022), spectrum at the tile's width on land on 2 and 3 (0.113, 0.144; 0.08), lowest 1 % on 3. All plains rows and winding met on all six.
- **Cause on seed 1:** today's form makes 17 ponds of its own there, the new one 44 (8h 105), in the roughest patches.
- **Earth's check** 0.979 (within 5 %), nothing corrected; constants in `docs/tuning.md`. A world without sea gets the law without height (known limit); `relief/remap.json` says which form was used.
- **Review (medium)** before the seeds: four findings, three mended (not reviewed again), one left as approved. Without the key nothing changes.
- **Next, not begun:** the coordinator's reading, then the owner on the switch-over. Page: `docs/figures/P10/g2/height_owner_seeds2_3.jpg`; table and causes: `docs/plans/p10-g2-relief.md`, section 8i, "measured".

## 2026-12-31 (sea-level-text) — P10 G2, piece b: the water is exact already; the lift of the land could go below the summits (text only, branch `coast-specks`)

**In plain words:** when tiles become smooth land, every coast turns into a slope, and the slope eats 5 to 7 % of the land's volume. Today all land is stretched upwards to make up for it, summits too. The proposal fills in the ground between the summits instead. Water, land volume and coastline stay exact, and no summit gets higher than the plate history made it.

- **Today:** land before the holding 6.6 / 6.7 / 5.3 % short, water 1.0 / 0.6 / 0.7 %; all of the land's loss at the coast. The sea level is never moved.
- **Ways, base alone, seeds 1 / 2 / 3:** exact tops with the sea level solved: land volume −9.4 / −8.7 / −7.5 %, sea +41 / +32 / +34 m. Back at the coast alone: cliffs. Up to the highest tile beside it: everything exact, false relief 1.3 / 0.7 / 1.1 % → 0; highest 1 % 4537 / 3415 / 5247 → 4293 / 3466 / 5002 m.
- **Lows and means:** putting the means back after the lows adds 22 ponds on seed 1, −3 and 0 on 2 and 3. Right order: means first, then lows.
- **Expected (estimated):** ponds 0.23 / 0.16 / 0.23 (limit 0.253), false relief met for the first time; missed: highest 1 % on 1 (worse) and 2, teeth, steep land on seed 2. Holds from a tenth of the water to 1.5 times; with land under 5 % of the globe today's factor comes back.
- **Open faults named:** calmest tenth of high ground 66 m on seed 3 (Earth 189); the land spectrum at the tile's width on seed 403 isn't explained by the base.
- **Waits** for the coordinator: `docs/plans/p10-g2-relief.md`, section 8j. The trial scripts were not reviewed.

## 2026-12-31 (sea-level) — P10 G2, piece b: false relief gone, water exact; the piece has done its job, the form as a whole is not passed (branch `coast-specks`)

**In plain words:** no summit is stretched above what the plate history made any more, and the world keeps its water, its land volume and its coastline exactly. The small lakes are now as rare as asked on all nine test worlds, for the first time. The price: the highest ranges are lower. On six of nine worlds they are now lower than asked, on four of those today's map is high enough. The reason is that ranges at a coast are blended with the sea beside them; the old stretching hid it. High plateaus still look too smooth. Everything stays switched off.

- **No row is met on seeds 1 to 3 and missed on two of 404 to 406,** nor on two of 401 to 403.
- **Deciding row, seeds 1 / 2 / 3:** false relief 0.0128 / 0.0072 / 0.0109 → 0 (limit 0.005); water and land volume exact to 1e-10, continental area to 2e-6. It is met almost by construction.
- **Missed rows of 27, today → 8i → new:** 14 → 5 → 4, 17 → 7 → 5, 15 → 8 → 6; 401 to 403: 13 → 4 → 2, 13 → 3 → 1, 14 → 7 → 4; 404 to 406: 14 → 3 → 2, 15 → 5 → 4, 13 → 6 → 3.
- **Ponds** (limit 0.253) 0.246 / 0.179 / 0.243; met on all nine.
- **Highest 1 %, today → new [m]** (limit 4582 / 3671 / 4825): 4477 → 4274, 3390 → 3474, 5163 → 4966. Missed on 1, 2, 401, 403, 404, 406.
- **Other misses on seeds 1 to 3:** teeth 2.40 / 2.45 / 2.66 (2.382); notches on 1 and 3; median slope and the land spectrum at the tile's width on 2 and 3; lowest 1 % on 1 (by 10 m, met in 8i) and 3.
- **With today's texture** the piece works too, but steep land is then missed on seeds 1 and 3.
- **Review (medium)** before the freeze: three findings, all mended, not reviewed again. Without the key everything byte-identical (seed 2).
- **Next, not begun:** the coordinator's reading. Page: `docs/figures/P10/g2/tops_owner_seeds2_3.jpg`; tables and causes: `docs/plans/p10-g2-relief.md`, section 8j, "measured".

## 2026-12-31 (coast-text) — P10 G2, piece e: the coast's cross-section: the shelf can be mended, the ranges hardly (text only, branch `coast-specks`)

**In plain words:** our worlds have hardly any shallow sea along their coasts. The crust for it is there, but it lies several hundred metres too deep, because the sediment that covers it on Earth is missing. Filled up, our shelves get nearly as large as Earth's, and coasts stop plunging into the deep so abruptly. The price: the shelf pushes water away, and because the amount of water stays exact, the mid-ocean ridges sink by 220 to 340 m. The high ranges at the coast hardly gain. Even a cliff at every coast would not bring them back to the height asked for, because on our worlds many of the highest places touch the sea, on Earth almost none.

- **Shallow sea (0 to −200 m), % of the globe:** Earth 5.4, today 0.9 to 1.4, 8j 0.5 to 0.9, trial 3.8 to 5.3. Continental crust under water: 4.3 to 7.3 % of the globe, 255 to 783 m deep.
- **Drop at the coast, middle:** Earth 87 m per 28 km, today 425 to 654, 8j 819 to 1011, trial 362 to 429.
- **Highest 1 %, taken apart:** the blend with the sea takes 43 to 529 m, that with lower land 23 to 247 m. The sentence in 8j that the coast alone is the cause was too simple. 28 to 73 % of the highest tiles touch the sea, on Earth 1 %.
- **The advisor's deciding row (435) is expected to fail** on 401, 403, 404, 406 (short by 26, 110, 7, 79 m); a cliff at every coast leaves the three of them that were tried (401, 403, 406) short too. Nowhere lower than 8j: met, by 3 to 68 m.
- **Old rows get worse on the whole:** 31 → 42 missed of 243 on nine seeds, mostly notches, teeth and the tiles' own outlines. Expected verdict: not passed.
- **403's spectrum:** cause not found.
- **Waits** for the coordinator: `docs/plans/p10-g2-relief.md`, section 8k, three questions. Trial scripts not reviewed; new seeds 407 to 409 not made. Harris et al. (2014) not read in the original.

## 2026-12-31 (coast-specks) — P10: the pass rule for the land's height, text before any plate rule is touched (branch `coast-specks`)

**In plain words:** the owner wants a rule for how high the land may stand before the plate history is changed. It is written: three numbers decide, three must not get worse, two are only shown. The limits come from how much Earth's own continents differ from each other and from past sea levels.
Even if both agreed changes worked perfectly, the first number would probably be missed by a little. That is written down now, so that no limit moves later.

- **Text:** `docs/plans/p10-land-height-rule.md`, with a page for the owner at the top. Nothing built, no history run, no rule changed. Read from saved histories (nine worlds, by area) with unreviewed scripts; a reviewed tool comes before the first judged number.
- **Today, middle of nine worlds against Earth:** land below 500 m 8.8 % (54.9), above 1000 m 61.7 % (25.1), highest 1 % from 4815 m (3261), 50 % of it at the sea (3.7), at T42 22.2 % below 500 m (52.4). The low land is lost in the first 100 Myr. Ranges are not clearly too narrow (277 km; Earth without ice sheets 328).
- **Deciding limits:** ≥ 46 %, ≤ 28 %, T42 ≥ 42 % (Earth's worst reading among its ice-free continents and sea levels from −120 to +220 m).
- **Estimate, both causes taken away completely:** 41.5 %, 27.5 %, highest 1 % from 4219 m; one alone 13.0 or 16.6 % below 500 m.
- **Correction:** the sea floor to aim at is 3.04 km²/a (Bird 2003, ridges and ocean transforms); the 3.41 used on 30 December contains the continental rifts.
- **Machine:** 3 seeds 7 min, ten unseen seeds (411 to 420) 19 min, both at 2 threads, from saved times; the older acceptance 20 to 35 min at 3 threads from the test's note, not measured.
- **Sediment on thinned crust** is a third change and needs the owner's own yes: estimated shallow sea 4.4 to 7.5 % of the globe, sea level +11 to +50 m, high land not cured. The rule does not depend on it.

## 2026-12-31 (coast-specks) — P10: the height rule's tool, the guard on the land's share, the baseline prepared and not started (question 438; branch `coast-specks`)

**In plain words:** the rule had a hole: a sea that drowns the land would also have made it "low". A fourth guard now closes it. The tool that reads all the numbers exists and is reviewed. The run that measures today's worlds on the ten test seeds is ready, but it waits for the owner's yes.

- **Tool:** `tools/p10_land_height.py` (`table`, `earth`, `selftest`, `baseline`); limits, seeds and status only in `docs/plans/p10-land-height-limits.json`. The selftest repeats Earth's and the nine known worlds' numbers. `/code-review` medium: six findings, all mended (among them: a verdict or baseline before the owner's yes is now refused, and a verdict reads nothing unless all ten worlds are complete).
- **Land, share of the globe:** Earth 28.9 % (31.7 with the sea 120 m lower, 21.0 with it 220 m higher), the nine worlds 30.0 % (27.7 to 33.8).
- **Why the guard:** raising the sea alone by 575 to 1625 m gives 46 % low land on all nine, with only 24 % of the globe left as land (middle; 13 to 26). Earth's 21 % would let that pass; today's limit (about 29 % on the nine) does not.
- **Guards** (rows 4, 5, 6, 9) get their limits from today's rules on seeds 411 to 420, run once: 12 min at 2 threads (estimated from saved times). The script prints only the guards and shuts the folder. **Not started.**
- **Found on the way, for the advisor:** by chance alone a harmless change breaks at least one of the four guards in 46 % of the cases (12 to 14 % each), because the changed worlds scatter as well. And the wanted change itself lowers the land's share to about 28.4 to 29.4 % (estimate), near the limit.
- No history run, no plate rule touched, seeds 411 to 420 not made.

## 2026-12-31 (coast-specks) — P10: the height rule's guards widened so that chance does not break them; what they can see (question 439; branch `coast-specks`)

**In plain words:** the four "must not get worse" numbers would have failed every second time by pure chance. Now all four together fail by chance about once in twenty. The price: they only see a large worsening. The highest ground would have to rise by about 1500 metres before the rule surely notices.

- **Allowance** for the difference of two middles of ten, all four guards together, computed from the baseline's ten worlds (random seed 1, 200 000 draws). Tried on the nine known worlds: a harmless change breaks a guard in 4.9 to 5.6 % (before: 46 %), the fixed limits of the land's share included. Changed before any world of 411 to 420 existed.
- **Sizes on the nine:** highest 1 % +1159 m, its share at the sea +31 points, continental crust −2.8 points, land's share ±2.6 points. **Seen in 80 % of cases:** 1.5 km, 43 points, 3.7 points, 3.3 down / 2.4 up.
- **Land's share** never below 25.5 %; if today's middle lies outside 25.5 to 31.7 %, it must come between 28.9 % and the limit on that side.
- **Same seed, changed rule:** not comparable one by one at 500 Myr. One row of random numbers serves all events; in the saved trials of 17 December (12 variants, 3 seeds) the likeness is 0.11 for the continental area, 0.55 for the land's share, 0.45 for the middle height. Rows 4 and 5 were never saved in pairs.
- **Tool:** `chance` added, selftest passes, `/code-review` medium of the difference: two findings, mended (the chance now counts the fixed limits; an untried chance is refused). Baseline **not started**; it refuses until the rows are marked decided.

## 2026-12-31 (coast-specks) — P10: `generate --fine` made the new way, not passed; the height rule decided, its guards on forty worlds (questions 435, 438 to 440; branch `coast-specks`)

**In plain words:** the owner said yes to both. With `--fine`, generated worlds now get plains that are smooth and ranges that are rough, as on Earth, and water, land and continents keep their exact amounts. The form did not pass its rule, and every miss is written down. The rule for the land's height is in force; its four "must not get worse" numbers are read on forty worlds, so they notice a worsening half as large as before. Today's worlds are not measured yet; that waits for the machine.

- **`--fine`** (still off by default) is `remap --centres --plains --height --below-tops`; round three stays as `--fine-form centres`, the older one as `--fine-form cells`. Recorded **not passed**: 4 / 5 / 6 of 27 rows missed on seeds 1 to 3, 1 to 4 on 401 to 406; the highest 1 % on six of nine, on four of them (401, 403, 404, 406) round three met it. All misses: `docs/plans/p10-g2-relief.md`, section 8j, "Decided".
- **New limit of use:** the form is for histories of level 5 and the 0.25° map. `--fine` with another `--level` now refuses before the history starts and names `--fine-form centres`; before today it worked.
- **Checked on seed 404** (four whole runs, 2 threads, history 57 to 82 s): the map of `--fine` is byte-identical to the round's, `--fine-form centres` and `cells` to theirs; without `--fine` heightmap and `plates.json` are byte-identical to the ones made before. Tests: the keys and the form give the same settings; `plains` in full by `cargo test --release -p toyclim-terrain fine -- --ignored` (90 s, passed).
- **`/code-review` medium** of both parts: three findings, all mended (the records `world.json` and `relief/remap.json` still described the old way; row 8 of the height rule compared with the old form). Found with the third: the new way makes the coast fall off about twice as steeply as round three (middle drop 819 to 1011 m against 425 to 654; Earth 87). It is no row of the rule; written into the decision and into what `--fine` says of itself.
- **`scripts/check` passed** (2 threads, 11 min), and the long test of `plains` after the review's mends (88 s).
- **Not built:** the shelf (8k) comes with the plate rules; sediment is a third plate-rule change and not allowed yet.
- **Height rule:** rows 1 to 3 on 411 to 420 as written; guards on 411 to 450, all forty closed until the verdict. Allowances computed by `tools/p10_land_height.py`. Tried on the nine known worlds: asked for one in 40, a harmless change breaks a guard in 4.0 to 5.6 % of cases.
- **Sizes on the nine (estimate; ten worlds in brackets):** highest 1 % 534 m (1159), its share at the sea 23 points (31), continental crust 1.7 (2.8), land's share 1.25 (2.6 down). Seen in 80 % of cases: 0.7 km (1.5), 31 points, 2.3, 1.8.
- **Open before the baseline is read:** the sharper guard on the land's share would sit at about 28.75 %. The sea-floor change alone is estimated to bring 28.4 %, so it could break that guard by doing what it should. No limit moved.
- **Machine for the baseline:** about 48 min at 2 threads (1.6 thread-hours), a third more on a loaded machine; estimated from nine saved histories (72 s on average). A verdict with the older acceptance 90 to 105 min. **Baseline not started;** 411 to 450 not made; no plate rule touched.

## 2026-12-31 (coast-specks) — P10: the height rule's guard on the land's share counts from what the tried change should bring (question 446; branch `coast-specks`)

**In plain words:** one of the two agreed changes is meant to raise the sea, so there will be a little less land. The guard against drowned worlds would have punished exactly that. Now it counts from the amount of land the change should bring, and still stops a drowned world. Which change is tried must be written down before its worlds are made. Today's worlds are still not measured.

- **Lower limit of row 9** = the smaller of today's middle and the middle expected from the tried change, less the allowance, never below 25.5 %; upper side unchanged (owner, 31 December). The expected middles (sea floor alone, continental area alone, both) are computed on all forty baseline worlds, each from its own start, and go into the limits file with the baseline.
- **The baseline now runs with `--history 500`** (start and end kept, 0.7 MB a world). Proof on seed 404, one program, with and without: `moment.csv`, `plates.json` and `heightmap.npy` byte-identical. `world.json` differs in the record `history_every_myr` and the wall time; the case file in the run's own folder path only.
- **On the nine known worlds** (estimate): expected 28.4 / 32.5 / 29.4 % (as in section 2), row 9 then 27.2 / 28.75 / 28.1 to 31.3 %. A made-up sea-floor change passes, a drowned world (24 %) fails in all three (selftest).
- **A harmless change breaks a guard** in 3.7 to 4.5 % of cases (sea floor or both named), 4.6 to 5.6 % (area named).
- **Open:** the continental area alone, given back completely, would bring 32.5 % land, above the upper limit; that change alone would break guard 9 from above. No limit moved.
- **`tried_change`** in the limits file names the change; without it no trial and no verdict once the baseline exists, and neither on worlds begun before the commit that names it (by file times: a tripwire, not a proof). Only middles, worst worlds, limits and expected middles leave the closed folder.
- The coast's steeper drop and the smaller shallow sea of the new `--fine` stand now in the list of recorded misses (8j, "Decided"), marked as no row of the rule; the owner's yes stands after hearing of both.
- **`/code-review` medium:** four findings, all mended (the check of the name now also for trials, by the start of the history, and safe against a rebase; the selftest also runs with a name set).
- **Baseline not started;** 411 to 450 not made; no plate rule touched.
- **Question 202 (speckle where the coasts' warp folds), read only:** obsolete for `--fine`, which doesn't run the coasts step (`--coasts` is refused together with `--centres`); its own shift can't fold (steepness at most 0.77 to 0.88 on nine seeds in `relief/remap.json`, below 1; test `shift_does_not_fold`). It stays only for `world remap --coasts` on the older form.

**31 Dec, 18:46, OUR OWN RADIATION TABLE HAS FAILED: stage C1 read once, its frozen stop is reached, the line ends** (tcm-wt-lwtable, local 5eb8cd4; form of 6adca5b, tools committed before in ff5a295; the coordinator recomputed the misses from the raw numbers). Four of 736 numbers grow by more than allowed:

| row | at B | now | limit |
|---|---|---|---|
| heat to the ground, moist Earth air, vapour 20 to 40 kg/m2, mean | 0.01 | 1.55 | 1.51 W/m2 |
| the same, above 40 kg/m2 | 1.36 | 2.31 | 2.08 W/m2 |
| heat to the ground, dry air, largest error (grew 2.0, allowed 1.1) | 9.72 | 11.71 | 12 W/m2 |
| redraws of the columns with any row broken | 6.4 | 82.0 | 15 % |

The carried vapour above 7.3 hPa is not the cause; what remains is the adding of the gases itself. Better than before: every row at low CO2 is within its limits now, also the three that stage B missed (outgoing heat at 348 ppm, `adiabat` rms 9.27 -> 2.68 W/m2). The vapour law above 7.3 hPa is not shown by this. Consequences fixed on 30 December: the table is out, today's formula stays, no second tuning; the unseen columns stay sealed; C2 isn't started. Branch and raw numbers are kept, local only. **Question 449 (to the advisor):** what follows for the calendar and the record.

**Question 449: answer of the advisor, 31 Dec (verbatim):**
> The verdict stands as read: one reading, stop reached, the line is ended. Two of the four misses are narrow (1.55 against 1.51, 2.31 against 2.08); that changes nothing and nobody argues with it. No second reading, no repair of this form.
> 
> 1. YES. Branch stays local with its raw numbers; into main a page in words only, no table, no strengths. In that page please: what held (all low-CO2 rows, the three rows stage B missed), what failed and by how much, the cause as far as known (the adding of the gases), the 7.3 hPa range, the slope fault and its mend, and the licence position of the sources, so a later line starts from the facts. A new line is a new plan with its own rule and the owner's word.
> 2. YES. Calendar for "table out" as fixed. Freed worker and threads to item 1's judged pair from 8 January and to shelf and plate rules once the tuning is over; nothing new in the physics. Items 4 and 6 stay held; item 3 is judged on 14 to 15 January with today's longwave and its known fault named.
> 3. YES, the question to the owner on 5 January loses that condition.
> 
> For the hand-over of 16 January: the longwave stays the model's largest known fault (no ozone, faulty below 348 ppm, weak in hot moist air), with two ended attempts and what each showed. I tell the owner now in my window as well.

## 2026-12-31 (longwave-table-record) — Our own longwave table: read once, ended; the page for whoever comes next (question 449; branch `longwave-table-record`)

**In plain words:** we tried to make one radiation table for all planets out of a published one. It cured planets with a wet upper air and empty air, but over the moist Earth it sent slightly too much heat to the ground. By the rule fixed beforehand it is out, and today's formula stays.

- **Page:** `docs/plans/longwave-table-result.md` (words and errors only; no table, no strengths). The working branch and its raw output are kept locally.
- **Missed, 4 of 736 numbers:** heat at the ground in moist Earth air +1.55 W/m2 at 20-40 kg/m2 (limit 1.51) and +2.31 above 40 (limit 2.08); dry air's largest error grown by 1.99 of 1.14 allowed; 82 % of the redraws with a broken row (limit 15 %).
- **Held:** all 42 rows at each of seven CO2 amounts from 0 to 348 ppm, all outgoing heat, air without absorbers, ozone, the planets of P4 to P6. On seen columns only; the unseen ones stay sealed.
- **Cause:** by exclusion, the adding of the gases one by one. Which band isn't known.
- **Open:** a new try needs a new plan, its own rule and the owner's word. No code changed.

## 2026-12-31 (longwave-unshrunk-cost) — What an unshrunk heat-radiation table would cost: paper only (branch `longwave-unshrunk-cost`)

**In plain words:** using the published table in full would make an Earth year on the fine grid 4 to 6 times longer, and it could not be ready and tuned by 16 January. Page: [longwave-unshrunk-cost.md](plans/longwave-unshrunk-cost.md). Nothing built, nothing judged, no column read.

- **Measured** (one thread, busy machine, made-up numbers, 26 layers, three passes): 283 µs a column for 128 terms, 308 with vapour aloft, 923 for 826 terms.
- **Estimated, hours per model year on 4 threads:** T42 7.3 to 10.1, 7.8 to 10.8, 20 to 29 (today 1.8 measured); T21 1.4 to 1.9, 1.5 to 2.1, 3.8 to 5.5 (today 0.4 measured). The ended line's limit was 2.3 times today's step.
- **Stage B on the rows already read:** moist Earth air met; "nothing baked in" and 3 of 42 rows at each CO2 amount missed. Stage B with the vapour carried on aloft has never been computed.

## 2026-12-31 (land-height-baseline) — P10: the height rule before its baseline: no verdict on the continental area alone (question 448; branch `land-height-baseline`)

- **Row 9's upper side stays.** The continental area alone, given back completely, would leave 32.5 % land (estimate on nine worlds), more than the limit allows; so that change alone is information, and the tool refuses a verdict on it (selftest). Order of the verdicts: first the sea floor, then both together; if both together come out above the limit, the guard decides as written and that goes to the owner.

## 2026-12-31 (land-height-baseline) — P10: the height rule's baseline: today's plate rules on the forty worlds 411 to 450 (branch `land-height-baseline`)

**In plain words:** today's worlds are measured, once, on forty new worlds nobody has looked at. From this come the limits of the four numbers that must not get worse. They are written down before anything in the plate rules is changed. Today's highest ground is a little higher than on the nine worlds known before, and less of it stands at the sea.

- **Run:** 18:18 to 19:11 (word of the coordinator, "31 Dec 18:25"), 2 threads, nice 19, 40 of 40 worlds, return code 0. Paused 18:37 to 18:50 (and about 80 s before) because the tuning's fallback run had fallen from 5.3 to about 4 steps a second; paused it made 4.3, so most of that came from other programs. So about 39 min of computing.
- **Limits** (nine-world estimate in brackets): highest 1 % ≤ 5841 m (5349), of it at the sea ≤ 54.0 % (72.6), continental crust ≥ 32.75 % (33.10), land ≤ 31.0 % (31.3) and ≥ 25.8 % with the sea floor tried (27.2), ≥ 27.2 % with both (28.1).
- **Today's middles:** 5121 m, 44.2 %, 34.3 %, land 29.3 %. **Expected land:** sea floor 27.5 %, area 31.6 %, both 28.9 %. The special case (land outside 25.5 to 31.7 %) does not apply.
- **Not opened:** rows 1 to 3, any single world, the programs' words. The folder `out/worldtiles/baseline_411_450` is shut. The limits file was committed before any other step. No plate rule touched.
- **`/code-review` medium** of the changes since the last review: one finding, mended. The verdict's table would have shown the nine known worlds' middles in its column "today" beside limits that start from the baseline: 50.1 % at the sea instead of 44.2, so a worsening could have read as an improvement. The guards now show the baseline's middles; rows 1 to 3 and 7 keep the nine worlds'. No limit and no judgment changed; the selftest checks the column.

## 2026-12-31 (plate-sea-floor-plan) — P10: plan of the first plate-rule change, more new sea floor. On paper only (branch `plate-sea-floor-plan`)

**In plain words:** it is now known why our worlds make too little sea floor. They always have seven plates, as many as Earth has large ones. If Earth had only its seven large plates, it would make the same 2.1 million km² in a million years as our worlds do. With fourteen it would make 2.7. So the plan is one number, fourteen plates in place of seven, taken from the same paper. No plate gets faster. It will not bring the land down to Earth's heights by itself, and it may cost continental area. Nothing is built.

- **Plan:** `docs/plans/p10-sea-floor-change.md`. Read: Bird (2003), Tables 1 and 3, sections 6 to 8, and his published table of 5819 boundary steps (gives back Table 3: 3.04 km²/a at sea, 0.36 rifts).
- **Computed from his table** (small plates joined to their neighbours; script not reviewed): 2.13 / 2.61 / 2.67 / 2.72 / 3.11 km²/a for 7 / 10 / 14 / 20 / 52 plates.
- **Measured on the nine known worlds:** 1.71 to 2.28 km²/a, middle 2.12; edges 133 to 184 thousand km (Earth 260); opening speed 24 to 46 mm/a (46.6).
- **Expected (estimate):** 2.6 to 3.0 km²/a; rows 1 to 3 still missed; guard 6 (continental crust) in danger. Machine 2.4 to 3.7 h, 6 to 9 thread-hours, with the older acceptance and the forty worlds.
- **Correction:** 3.04 is Earth's with all 52 plates. Our cells cannot show the smallest ones, so fourteen plates should be compared with 2.67; 3.04 stays beside it.
- **Open:** fourteen or not; which number is the change's own check; what follows if guard 6 breaks; which worlds judge "both together". No rule touched, no world made, `tried_change` not set.

## 2026-12-31 (plate-sea-floor-plan) — P10: more sea floor: the plan decided, one verdict only, tools for the trials (question 451; branch `plate-sea-floor-plan`)

**In plain words:** fourteen plates it is. The change is first tried on worlds we already know, and that is no verdict. The forty new worlds stay closed for one single verdict, on both agreed changes together. If that fails, they are not opened again. A new printout shows, today beside tried, whether more plates also raise more mountains. Nothing is built yet.

- **Rule and plan:** no verdict on the sea floor alone; the lower limit for the land that judges is the one for both together (27.2 %). A break of the crust guard by the sea floor alone is recorded, the owner is told first, and "both together" follows. What a failed "both together" leads to is written down.
- **Own check, fixed before any trial:** middle of seeds 1 to 3 at least 2.4 km²/a and less floor older than 200 Myr than today, at 250 and at 500 Myr. Today: 2.08 km²/a, 30.2 and 29.2 %.
- **`tools/p10_land_height.py`:** refuses a verdict on the sea floor alone, trials on other seeds than 1 to 3 and 401 to 406, and a second verdict. The opening is written into the limits' file before the first closed world is read.
- **`tools/p10_bird_plates.py`** (new, cleaned from two scripts): its selftest gives back Bird's Table 3 (3.041 km²/a at sea) and areas of his Table 1. The joined Earths repeat: 2.13 / 2.61 / 2.67 / 2.72 / 3.11 km²/a for 7 / 10 / 14 / 20 / 52 plates.
- **One estimate changed:** random plates, now 300 draws each: fourteen make 1.36 to 1.38 times what seven make (before 1.30 to 1.44), so about 2.9 km²/a (before 2.75 to 3.05). The expectation of 2.6 to 3.0 stays.
- **`tools/p10_sea_floor_trial.py`** (new): today beside tried: floor made, old floor, length of young mountain belts and of the land above 2000 m, land above 1000 m, highest 1 % and its share at the sea, continental crust. Tried on the saved histories of seeds 1 to 3 against themselves, and on altered copies for the judging path.
  Today, seeds 1 / 2 / 3 at 500 Myr: young belts 28 / 20 / 38 thousand km; land above 2000 m 53 / 34 / 44 thousand km long, Earth 20.
- **`/code-review` medium:** four findings, all mended (an aborted verdict left no record; the record would have hidden when the change was named; the selftest would have stopped working after the verdict; the own check judged any difference of settings, now only 8 to 14 plates at the start and 7 to 14 kept). The mends were not reviewed again; all three selftests pass.
- No rule touched, no world made, `tried_change` not set.

## 2026-12-31 (longwave-side-piece) — The full heat-radiation table with vapour put back high up: tried on invented air, missed, ended (questions 453, 454; branch `longwave-side-piece`)

**In plain words:** the published table forgets most vapour high up. Put back by a simple law it gave far too much in very warm, thin air. The piece ended there; no known column was read, nothing went into the model.

- **Met 46 of 50 numbers and all exact tests; missed 4.** Largest heating error high up in warm air 58.9 K/day (limit 10.8, stage B 13.1); effect of the vapour aloft on outgoing heat there 1.51 W/m² rms (limits 1.21 and 0.21, stage B 0.42); in hot wet air 0.559 (limit 0.556, stage B 1.11).
- **Cause shown in part:** a constant slope with height is wrong above about 7 hPa. The excess above 1080 cm⁻¹ is not explained. The repair allowed was not used.
- **One limit was almost out of reach** (half of stage B's error), seen only afterwards and not changed; two of the misses have other limits.
- **Pages:** [longwave-table-result.md](plans/longwave-table-result.md), section 9; how to work with a slow, accurate radiation: [longwave-unshrunk-cost.md](plans/longwave-unshrunk-cost.md), section 9.
