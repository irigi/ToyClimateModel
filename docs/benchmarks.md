# Exoplanet benchmarks (P7): cases, expected results, measured results

Living table of the P7 benchmark items (SPEC.md §9, P7; guide `docs/plans/guides/exoplanet-benchmarks.md`). Updated as runs
finish; every row names its case and the date measured. The expected result of each case is committed in the case file
header before its run. **No tuning on any benchmark** (CLAUDE.md, SPEC.md §10): a failure is recorded with its evidence.

Rules applied here:
- P-2 (SPEC.md): one model and other physics → ±30 %, ±6 K, ±6°; several models → their range widened by half its width on
  each side; sweeps → sign and monotony.
- More than two failed benchmarks block P8 (SPEC.md). The count is kept in the last column.
- Owner rulings of 2026-12-18: item 1 fast case is recorded NOT MET (224.0 K against ~240 K), no further change; THAI Ben 1
  counts only after its acceptance run; the 0.3 bar point of item 9 is outside the tested range (`docs/tested-range.md`) and
  is not a failure; items 3–8 (full physics) run as acceptance runs one at a time.
- Owner rulings of 2026-12-20 (entry "2026-12-20 — Owner rulings after the advisor's handover", ruling 3): a benchmark run
  that **completes and disagrees** with its paper is a failure of the model, whatever its final temperature; a run that
  **cannot be completed** (crash, humidity abort) outside the tested range is recorded as outside the range, not counted.
  Item 9 confirmed NOT MET on 1 and 3 bar (question 160); THAI Ben 1 counts as failed (question 163); g = 4 and S0 = 2000
  outside the tested range, not counted, and g = 4 is not run with `release_cape` (questions 162, 164); the S0 sweep is
  judged on 600 / 1000 / 1360; the full T42 4 Ω_E run is approved (question 165, option (a)). Three failures: **P8 cannot
  be declared accepted**; P8's tools are still built (owner rule 3).
- Analysis: `tools/gray_bench.py RUN --locked LON` (gray runs). "Rows" = the outermost Gaussian rows (the paper comparison).

## Status

Measured on T21 L26 (the papers use T85 L30 or similar), 2026-12-18 unless dated otherwise.

| Item | Case(s) | Measured | Paper | Verdict | Counts toward the P8 limit |
|---|---|---|---|---|---|
| 1 Merlis & Schneider, fast (Ω_E) | `merlis_schneider2010/ms10_fast_z0_t21` (C1); `ms10_fast_lwms_t21` (C1+C2, the paper's longwave form) | night min T_s 225.6 K (C1), **224.0 K** (C1+C2); night mean 245.4 → 242.3 K; global 263.0 → 260.7 K | night T_s "does not fall below ∼240 K" | **NOT MET** (owner ruling, 2026-12-18) | **yes (1)** |
| 1 Merlis & Schneider, slow (Ω_E/365) | `ms10_slow_z0_t21`; `ms10_slow_lwms_t21` | night min 245.4 K (C1), 244.2 K (C1+C2); night mean 246.0 → 244.9 K; precip max 13.1 → 12.1 mm/day at the substellar point | ≥ 240 K; ≥ 40 mm/day at the subsolar point | night criterion met; rain maximum low (T21) | no |
| 2 Kaspi & Showman, rotation, flux, gravity sweeps | `kaspi_showman2015/ks15_*_p2_t21` (nine cases). **9.5.2 not tested: run too short; settled by a weaker check:** T42 Ω_E (−0.017 K/yr, −0.003 W m⁻²), 2 Ω_E (−0.0055, −0.000), 4 Ω_E (−0.014, −0.018), T21 S0 600 (−0.019 ± 0.041, +0.001). **Not settled by a weaker check:** T21 reference (−0.026 ± 0.041, −0.001), g = 16 (−0.025 ± 0.009, −0.004), S0 1000 (−0.029 ± 0.091, +0.002); limits 0.02 and 0.3, only the trend is missed, from 4 single days | reference point of the three sweeps: Ω_E, g = 9.8, S0 1360 with SBM convection and a jw06 start (`ks15_rot1_p2_t21`, 2026-12-15, days 1500–3000, the binary of that date): eq − pole rows **40.4 K** (paper ≈ 40–42), one jet at ±36° (34 m/s), Hadley edge 24.9°. (`ks15_p1_iso_p2_t21`, 40.0 K, is item 9's 1 bar point, with no convection scheme and an isothermal start: not the reference here.) **g = 16** (`ks15_g16_p2_t21`, 2026-12-19, 1 thread, 47 264 s): eq − pole rows **46.1 K** (bands 42.1), global T_s 297.3, equatorial 309.8, one jet at 30.5° (33 m/s), Hadley edge 27.9°: rises from 40.4 K at g = 9.8 (+5.7 K), the paper's sign (42.5 → 49.5 K, Fig. 18a); **g = 4** (`ks15_g4_p2_t21`, p_s 0.408 bar to keep Earth's atmospheric mass): went non-finite on day 6.3 (step 454), vertical Courant number 3751 at σ 0.10, 13.8° latitude, the signature of the 0.3 bar crash of question 91; 0.408 bar is below the tested range (0.5–3 bar, `docs/tested-range.md`): stopped and reported (question 162), not counted until ruled. **2 Ω_E** (`ks15_rot2_p2_t21`, 2026-12-19, 2 threads, 7 576 s): eq − pole rows **54.1 K** (bands 49.5), global T_s 298.2, equatorial 308.2, one jet at 24.9° (20 m/s), Hadley edge 23.3°: rises from 40.4 K (+13.7 K; paper 40 → 47 K, Fig. 8a), the paper's sign. **S0 600** (`ks15_s600_p2_t21`, 2026-12-19, 2 threads, 7 681 s): eq − pole rows **52.0 K** (bands 47.9), global T_s 254.0, equatorial 268.6, one jet at 47.1° (21 m/s), Hadley edge 24.3°: above 40.4 K at S0 1360 (+11.6 K; paper 42 → 45.5 K, Fig. 11b), the paper's sign; the paper's curve is not monotonic (peak near S0 1000), so the S0 verdict waits for 1000 and 2000. **S0 1000** (`ks15_s1000_p2_t21`, 2026-12-19, 2 threads, 7 681 s): eq − pole rows **47.2 K** (bands 43.1), global T_s 281.3, equatorial 293.9, one jet at 36.0° (24 m/s), Hadley edge 24.4°. Along S0 600 → 1000 → 1360 we fall 52.0 → 47.2 → 40.4 K. The paper reads 45.5 → 46.5 → 42 K (peak near 750): 1000 → 1360 has the paper's sign; 600 → 1000 is +1 K in the paper against −4.8 K here, but the paper's step is smaller than its reading error (±1.5–2 K), so the paper's sign there is not resolved. My reading only, verdict after S0 2000. **S0 2000** (`ks15_s2000_p2_t21`, 2026-12-19, 2 threads): **humidity abort** (q > 0.1 kg/kg for 101 consecutive steps, the supported limit, SPEC.md §9.4.4) on day 199.2, 749 s; energy closure +0.14 W m⁻² over the 199 days; no output after day 0 (output every 500 days). The 200-day copy with output every 5 days (`ks15_s2000_p2_t21_abort200`, 730 s) stops at the same step (14 340): global T_s 298.9 / 304.1 / 309.3 / 310.9 / 312.4 / **312.5 K** on days 20 / 40 / 80 / 120 / 160 / 195, still rising (ASR 351, OLR 341 W m⁻² on day 195); global huss 0.042. It leaves the tested range of global T_s (285–302 K) near day 30. The S0 sweep is judged on 600 / 1000 / 1360 until ruled (question 164). **Ω_E/2** (`ks15_rot2nd_p2_t21`, 2026-12-19, 2 threads, 10 624 s): eq − pole rows **37.5 K** (bands 34.1), global T_s 294.6, equatorial 305.3, one jet at 41.5° (47 m/s), Hadley edge 34.5°. **Rotation sweep, equator − pole:** Ω_E/8 30.9 (2026-12-15 binary), Ω_E/4 35.9, Ω_E/2 37.5, Ω_E 40.4 (2026-12-15 binary), 2 Ω_E 54.1, 4 Ω_E 66.9 K, rising at every step; paper 29, 36, 35.5, 40, 47, 59 K: the same sign at every step the paper resolves (its Ω_E/4 → Ω_E/2 step, −0.5 K, is inside its reading error). Sign and monotony met on the temperature contrast, my reading; the jet count is not resolved at T21 (T42 timing queued). **Ω_E/4** (`ks15_rot4th_p2_t21`, 2026-12-19, 2 threads, 7 462 s): eq − pole rows **35.9 K** (bands 32.5), global T_s 294.4, equatorial 303.9, jets at 58.1° (51 m/s) and at the equator (2.8°, 25 m/s, superrotating), Hadley edge 42.6°: below 40.4 K at Ω_E (−4.5 K; paper 40 → 36 K, Fig. 8a), the paper's sign; with the scouting Ω_E/8 run of 2026-12-15 (30.9 K, paper ≈ 29) the slow side is monotonic so far (Ω_E/2 queued). **4 Ω_E** (`ks15_rot4_dt10_p2_t21`, dt 10 min, 2026-12-19, 1 thread, 70 624 s): eq − pole rows **66.9 K** (bands 62.4), global T_s 300.4, equatorial 311.2, Hadley edge 21.8°: 40.4 → 54.1 → 66.9 K at Ω_E, 2, 4 Ω_E, rising and monotonic (paper 40 → 47 → 59 K), the paper's sign. **Jet count:** one broad jet per hemisphere at 2 and 4 Ω_E (at σ 0.19, 4 Ω_E: u rises to 15 m/s at 25–30° and falls steadily poleward, no second maximum; at σ 0.87 one maximum near 36–42°). KS15 Fig. 5 shows the subtropical and eddy-driven jets separate at 2 Ω_E and several jets per hemisphere at 4 Ω_E (about three, my reading of the contours, no printed count). The jet count is recorded as **not resolved at T21** (owner, 2026-12-19), not as a failure; as the guide asks, the 4 Ω_E point is to be repeated at T42 after a 30-day timing (`ks15_rot4_dt5_p2_t42_time30`, dt 5 min, queued). **T42 timing** (`ks15_rot4_dt5_p2_t42_time30`, 2026-12-19, 2 threads, dt 5 min, climatology from day 10): 30 days in **1 572 s** (0.019 model days/s), largest Courant 0.35, no abort. A 3000-day T42 run would take ≈ 157 000 s ≈ **44 h on 2 threads** (≈ 22–25 h on 4 if it scales, not measured): over the 24-hour limit, so it waits for the owner's word (question 165). Item 2 is not judged until then. **Owner ruling 3 of 2026-12-20:**

**Item 1 with the paper's printed set-up (2026-12-23): judged by the coordinator, 2026-12-23.** T42 L26, 4000 days, the last 500 averaged; the T42 pair judges (ruling of 2026-12-22).
Entry "2026-12-23 (4)" in `docs/progress.md`; figure `docs/figures/P7/item1_paper_setup.png`; tool `tools/ms10_paper.py`.

| Item | Case | Measured (T42; T21 in brackets) | Paper | Verdict |
|---|---|---|---|---|
| 1 fast (Ω_E) | `ms10_fast_paper_t42` (10 min step). **9.5.2 not tested; settled by a weaker check** (last ten Earth years: −0.015 ± 0.014 K/yr, limit 0.02; top less residual +0.014 W m⁻², limit 0.3) | night min T_s **227.8 K** (213.6) at the pole row; night mean 240.3 (236.7); day max 306.2 (316.5); equatorial wind 32.7 m/s at σ 0.43 (93.6 at σ 0.10); rain max 51.6 mm/day at 15° (26.7 at 3°) | ≥ ~240 K (pass from 237 K); superrotation in the middle troposphere; rain maximum near 15° | **NOT MET** (night minimum); item 1 stays one counted failure |
| 1 slow (Ω_E/365) | `ms10_slow_paper_t42`. **9.5.2 not tested when judged; its saved rows pass it** (2026-12-28, information: +0.0001 K/yr, +0.000 W m⁻²) | night min T_s **238.5 K** (238.4); night mean 238.9 (238.9); day max 309.3 (308.7); rain max **71.4 mm/day** (71.9) beside the substellar point; T at 500 hPa: standard deviation 0.42 K (0.38) | ≥ ~240 K (pass from 237 K); ≥ 40 mm/day; weak free-troposphere gradients | **MET**, the night minimum only through the ±3 K tolerance |

Remaining printed differences, not named as causes: virtual temperature, finite-volume vapour advection, the cutoff filter, resolution (T85 L30). With the 10 min step of the fast case the physics call (15 → 10 min), the time
filter (96 → 144 times a day) and the Courant abort (6 → 4 h) change too; their effect was not measured.
**Correction of the slow row above (accepted 2026-12-23):** its 13.1 → 12.1 mm/day is the largest zonal mean, not a map value; the map maximum of `ms10_slow_lwms_t21` is 234 mm/day, so "rain maximum low" does not hold.
g = 4 and S0 = 2000 are outside the tested range, not counted (questions 162, 164); the S0 sweep is judged on 600 / 1000 /
1360; the full T42 run (option (a) of question 165) is approved: case `ks15_rot4_dt5_p2_t42` (2026-12-20, see below). S0 600 / 1000 / 2000 queued (their first start was refused at load, see below). **4 Ω_E at T42** (`ks15_rot4_dt5_p2_t42`, question 165, 2026-12-21, 4 threads, 85 523 s, binary 5ab9daf as the T21 sweep; days 1500–3000; section "Question 165" below): eq − pole rows **59.6 K** (bands 53.0; T21 66.9 / 62.4), global T_s 298.5, equatorial 310.1, **two jets per hemisphere** at σ 0.19 (15.3°, 18 m/s and 48.8°, 12 m/s; the same two on every level σ 0.16–0.51, both hemispheres), Hadley edge **14.9°** (T21 21.8°). Jet count Ω_E → 2 Ω_E → 4 Ω_E: 1 → 1 → 2 (Ω_E and 2 Ω_E at T21): rises; KS15 Fig. 5 about three at 4 Ω_E. The T21 record "jet count not resolved" is replaced: at T42 the count rises, the paper's sign | sign and monotony of each sweep | **MET** (owner, 2026-12-23, question 169), **on the generous reading: the jet result rests on a single step (1 → 1 → 2), and the jet position was not compared**; the trend with mass is counted in item 9 only. T42 sweep: Ω_E → 2 → 4 Ω_E equator − pole 41.6 → 48.1 → 59.6 K (paper ≈ 40 → 47 → 59), Hadley edge 25.2 → 17.9 → 14.9° (≈ 25 → 18 → 13°), jets at σ 0.19 1 → 1 → 2 (1 → 2 → ≈ 3); Earth values inside ±3 K / ±3° except the jet latitude (29.3° against 32° ± 4°), not comparable; `docs/progress.md`, entry "2026-12-23 (7)", figure `docs/figures/P7/ks15_t42_sweep.png`. Before that (question 166 ruled 2026-12-21: a mixed-resolution sweep does not close item 2; T42 runs at Ω_E and 2 Ω_E started). Written up 2026-12-21 as "proposed MET", withdrawn by that ruling; the mixed-resolution numbers, kept as record: rotation (equator − pole 30.9 → 35.9 → 37.5 → 40.4 → 54.1 → 59.6 K at T42, paper 29 → 36 → 35.5 → 40 → 47 → 59; jets 1 → 1 → 2; Hadley edge 24.9 → 23.3 → 14.9°, paper Fig. 6a ≈ 25 → 18 → 13°), g 9.8 → 16 and S0 1360 → 1000 → 600 right sign; Earth value 40.4 K against ≈ 40 (±3 K). Older record: open, jet count not resolved at T21 (2026-12-19). g = 4 and S0 = 2000 outside the tested range, not counted (owner, 2026-12-20). The mass trend of SPEC's item 2 text is item 9 (NOT MET), not counted twice. Earth values (ruling 166 (b)): equator − pole, jets (number and latitude) and Hadley edge, each against the paper's same quantity; judged on the T42 Ω_E run | — |
| 3 THAI Ben 1 | `thai/ben1_land_t21`. **9.5.2 not tested: run too short; not settled by a weaker check** (days 366–1098: −1.02 ± 0.19 K/yr, limit 0.02; top less residual −0.68 W m⁻², limit 0.3) | **acceptance run** 2026-12-19 on main 9938585 (`sw_form = star_bands`, the default since #58), 1098 d, mean days 366–1098, 2 threads, **3 829 s run + 65 s build**: global T_s **228.3 K**, planetary albedo **0.2635**, OLR **166.2 W m⁻²**, ASR 165.6, net TOA −0.63; day / night T_s 260.3 / 194.2 K (max 311.9, min 176.3); night side: sensible heat −9.2 W m⁻² (air to ground), LW down 71.9, LW up 81.7; energy closure −0.046 W m⁻². (Scouting with the old shortwave: 228.2 K, albedo 0.253.) | Turbet et al. (2022) Table 4, four models: T_s 213–220 K → widened 209.5–223.5; albedo 0.27–0.30 → 0.255–0.315; OLR 160–164 → 158–166 | T_s **4.8 K above** the widened range: **NOT MET**; albedo inside; OLR 0.2 W m⁻² above. Its global T_s (228 K) is far below the tested range of global T_s (285–302 K, `docs/tested-range.md`), which the model checks only at the start (warned on day 0.01 at 284.7 K): the owner ruled on 2026-12-20 (question 163, ruling 3) that it **counts as failed**: the run completed and disagrees | **yes (3)** (owner, 2026-12-20) |
| 3 THAI Hab 1 | `q46/hab1_keys_both` | scouting 246.8 K, albedo 0.197 (inside) | Sergeev et al. (2022) | open | — |
| 4–8 | — | not yet run as acceptance runs | — | open | — |
| 9 Kaspi & Showman, pressure (no convection scheme) | `ks15_p03_iso_p2_t21`, `ks15_p1_iso_p2_t21`, `ks15_p3_iso_p2_t21`. **9.5.2 not tested: run too short; settled by a weaker check** (1 bar +0.004 ± 0.027 K/yr, +0.012 W m⁻²; 3 bar −0.003 ± 0.026, −0.008; limits 0.02, 0.3; from 4 single days) | 0.3 bar: humidity abort (q > 0.1) on day 122.5. 1 → 3 bar (days 1500–3000): equator − pole rows 40.0 → 40.1 K (bands 36.0 → 36.1); equatorial T_s 306.0 → 311.5 K; global 296.8 → 302.8 K; jet 30.5° both (28 → 14 m/s) | equator − pole 46 / 42 / 37 K (Fig. 15c); equatorial T_s 295 / 301 / 305 K (Fig. 14b) | 0.3 bar outside the tested range, **not a failure** (owner ruling 4). 1 → 3 bar: equatorial T_s rises (sign right); equator − pole does not fall (+0.1 K against −5 K): **NOT MET** on its sign (measured 2026-12-18; confirmed by the owner 2026-12-20, question 160) | **yes (2)** |

Failed benchmarks: **3** (items 1, 9 and THAI Ben 1 of item 3), measured 2026-12-19, **confirmed by the owner on 2026-12-20**
(ruling 3; questions 160 and 163). The limit is two: **P8 cannot be declared accepted** (SPEC.md §9, P7 acceptance); P8's
tools are still built (owner rule 3). No fix, no tuning (owner rule 6): the three are ranked below for a later physics choice.

The instellation sweep cases (`ks15_s600/s1000/s2000_p2_t21`) declared `instellation` 32–47 % away from the value the Earth star and orbit give, and the configuration refuses that without `allow_inconsistent = true`: S0 2000 stopped at load on 2026-12-19 (0 s). The key was added to `[orbit]` of the three files (S0 is the swept quantity; nothing else changed); a one-day run of each of the five queued KS15 cases then loaded, and `meta.json` records instellation 2000 (derived 1360.006).

**Settling test of SPEC.md §9.5.2 (2026-12-28, question 329; no status changed).** Of all judged runs only item 7's (no row above; NOT MET, entry "2026-12-22 (3)") took it: 23.5°, 54°, 60°, 90° passed, 0° failed.
The notes "9.5.2 not tested" stand at the other gates. Full list, hours and the check's definition: `docs/plans/investigation-dry-planet.md`, section O. **Items 2 and 9 ran with slanted sunlight and with freezing;
Kaspi & Showman print sunlight straight down (eq. 10) and "only the vapor-liquid phase change" (p. 4).** Item 2 stays MET (coordinator, 2026-12-28): **judged with sunlight, phases and smoothing that differ from the paper; effect not measured.**

## Question 165: item 2 at T42, 4 Ω_E (2026-12-21; analysis of the finished run, no new run)

Run `tcm-wt-physfix/out/bench/ks15_rot4_dt5_p2_t42` (case `cases/bench/kaspi_showman2015/ks15_rot4_dt5_p2_t42.toml`,
expected result committed before the run): rc 0, 3000 days in 85 523 s on 4 threads (ended 2026-12-21 16:30), dt 5 min,
climatology days 1500–3000 every 6 h (6001 samples). Tools: `tools/gray_bench.py` (the definitions of the T21 sweep),
`tools/scorecard.py --no-write` (closure, net TOA), `run_health.json`; figure `tools/ks15_rotation_fig.py`.

**Model version.** `meta.json` git hash **5ab9daf** (the frozen bench binary of the T21 sweep), not origin/main (3029dcc).
Code read, not bit-checked (no model run allowed): of the 346 commits since, none changes this case's path. The `gray`
radiation path has a new `lw_form` key whose default (`frierson`) is the old code moved into a function; `sw_form`,
`cloud_nir_bands` and the x81 cloud knobs act only in `semigray` with `[clouds]` (this case has neither); the sun-longitude
change acts only at obliquity ≠ 0 (here 0, P2 insolation); vegetation is off; the tested-range note and health records are
output only. So 5ab9daf is taken as the current default for this case (rule R2 of 2026-12-20, adopted 2026-12-21).

**Run health** (`run_health.json`): spectral Courant max 0.243 (day 11, σ 0.007), 0.141 after day 1500; steps above the
limit 0, above the warning 0; vertical Courant max 0.52, 0 steps above its limit; energy closure (atmosphere, 3000 days)
+0.379 W m⁻², water +1.1×10⁻⁴ mm/day.

**Equilibrium.** `tools/equilibrium.py` cannot be applied: the case writes `diagnostics.csv` every 500 days (7 rows), and the
tool needs ≥ 12 rows per year (the T21 4 Ω_E case is the same, and no KS15 entry records a test with it). Its two tests
computed by its own arithmetic on the rows of days 1500–3000: net TOA −0.399 W m⁻², closure residual −0.381, **TOA − residual
−0.018 W m⁻²** (limit ±0.3); global T_s at days 1500 / 2000 / 2500 / 3000: 298.38 / 298.40 / 298.54 / 298.27 K (snapshots,
not annual means), **trend −0.014 K/yr** (limit 0.02). Net TOA in each 500-day interval after day 500: −0.37 to −0.41 W m⁻²,
equal to the closure leak. T21 by the same arithmetic: −0.009 W m⁻², −0.005 K/yr. Read as equilibrated (1 m slab).

**Measured** (`tools/gray_bench.py`; T21 re-measured by the same call and equal to the 2026-12-19 record):

| | T21 (`ks15_rot4_dt10_p2_t21`) | T42 (`ks15_rot4_dt5_p2_t42`) | KS15 (T42 L30, 4 Ω_E) |
|---|---|---|---|
| equator − pole, rows (K) | 66.9 (rows 2.8° / 85.8°) | **59.6** (rows 1.4° / 87.9°) | ≈ 59 (Fig. 8a, p. 9, ±1–2 K) |
| equator − pole, bands \|φ\| < 10° − \|φ\| > 70° (K) | 62.4 | 53.0 | – |
| global / equatorial T_s (K) | 300.4 / 311.2 | 298.5 / 310.1 | – |
| jets at σ 0.19 (hemisphere mean, > 5 m/s) | 1: 24.9° (16 m/s) | **2: 15.3° (18 m/s), 48.8° (12 m/s)** | ≈ 3 (Fig. 5, p. 7) |
| Hadley edge, ψ zero at σ 0.51 | 21.8° | **14.9°** | ≈ 13° (Fig. 6a, p. 8, black, ±1°) |
| ψ maximum (10¹⁰ kg s⁻¹) | 1.4 | 4.8 | 6 (Fig. 5 caption, p. 7) |

- The two T42 jets are the same on every level from σ 0.16 to 0.51 and in each hemisphere alone (N and S equal within 0.7 m/s).
- Surface westerlies (σ 0.99, hemisphere mean): two belts, 21–24° (3.2 m/s) and 49–52° (2.0 m/s). The eddy momentum flux
  convergence (σ < 0.6) peaks at 21–27° (+0.75 m/s/day) and at 49–52° (+0.55 m/s/day). So the 48.8° jet is eddy-driven;
  the 15.3° jet sits over the Hadley edge (14.9°) with an eddy-driven surface belt on its poleward flank (my reading).

**KS15 readings** (arXiv:1407.6349v2, rendered at 500 dpi): Fig. 5, p. 7, 4 Ω_E row, left: closed upper maxima at ≈ ±11°
(subtropical) and V-shaped lobes reaching ≈ 800 hPa at ≈ 22–28° and ≈ 40–41° each side: three jets per hemisphere, the two
outer eddy-driven (text p. 8: "multiple zonal jets … corresponding to areas where there is momentum flux convergence"; the
subtropical and eddy-driven jets "clearly separable for the cases with faster rotation rates"). No printed count; ±3°.
Fig. 6a, p. 8: Hadley cell width ≈ 25° (Ω_E), 18° (2 Ω_E), 13° (4 Ω_E); latitude of the maximum jet ≈ 27° (Ω_E), 11° (4 Ω_E).

**Expected (case header) against measured:** "more than one jet maximum per hemisphere (two or three)": two. "Equator − pole
within a few K of the T21 value (60–70 K), above the 2 Ω_E point (54.1 K)": 59.6 K, 7.3 K below T21, above 54.1.

**Verdict, proposed** (criterion as written: SPEC.md:726–727, "For trends across a parameter sweep the criterion is the
sign and monotonicity of the trend"; SPEC.md:1620–1624, item 2: "number of jets and equator-to-pole temperature difference
increase with rotation rate; Hadley cell narrows"): **MET** for the rotation sweep —
- equator − pole 40.4 → 54.1 → 59.6 K at Ω_E, 2, 4 Ω_E (paper 40 → 47 → 59), rising at every step;
- jets 1 → 1 → 2, rising (non-decreasing, and higher at 4 Ω_E than at Ω_E);
- Hadley edge 24.9 → 23.3 → 14.9°, narrowing (paper ≈ 25 → 18 → 13°).
With g and S0 (right sign, rows above) this made item 2 **proposed MET**; the status change is the owner's (rule 4),
question 166. The older record stays beside it: "jet count not resolved at T21" (2026-12-19) — at T42 it is resolved.

**Ruling on question 166** (coordinator, on the owner's delegation, 2026-12-21):
- The equilibrium substitute above (the tool's two tests by hand, T_s trend from 4 snapshots) is accepted. New runs write
  daily diagnostics so that `tools/equilibrium.py` runs.
- (a) Item 2 is **not closed on a mixed-resolution sweep**: at 4 Ω_E, T21 → T42 alone moved equator − pole by 7.3 K and
  turned one jet into two. The rotation trend is judged at one resolution. **Item 2 stays open** (neither MET nor NOT MET),
  waiting for T42 runs at Ω_E and 2 Ω_E (approved).
- (b) "Values at Earth parameters" covers every quantity item 2 names: equator − pole, the jets (number and latitude) and
  the Hadley edge, each against the paper's value for the same quantity, level and definition.

**(b) Which KS15 jet latitude is ours.** Our jet: local maximum of the hemisphere-mean [u] on the level nearest σ 0.2
(≈ 190 hPa). KS15's numbers:
- Fig. 6a (p. 8, blue), "the latitudinal location of the maximum jet", ≈ 27° at Ω_E: the level is not stated; it matches the
  core of the jet in Fig. 1b (p. 5, the reference simulation), whose darkest contour runs from ≈ 20° near 300 hPa to ≈ 41°
  near 120 hPa (tilted), centre ≈ 27° at 250–300 hPa. It is the location of the jet's overall maximum, not at 200 hPa.
- §2.2 text (p. 4), "wind velocities reaching about 30 m s⁻¹ at latitude 45° and 200 hPa": 45° lies outside Fig. 1b's
  maximum band at 200 hPa (23–41°). The sentence is a loose description beside the NCEP comparison, not a measured value.
- Neither is our quantity. The same quantity is read off **Fig. 1b at 200 hPa**: maximum band 23–41°, centre **≈ 32°**
  (my reading at 600 dpi, ±4°; contour interval 2.5 m s⁻¹, no printed value). Model T21 Ω_E: 36.0° (row spacing 5.5°).
  The difference, 4°, is beyond ±3° but inside the reading error; it is judged on the T42 Ω_E run (row spacing 2.8°).
  If the reading error is still larger than the remaining difference there, the jet latitude is recorded as **not
  comparable**, not as a pass.
- Jet number at Ω_E: p. 8, "the subtropical and eddy-driven jets appear almost merged": one. Hadley edge: Fig. 6a (black)
  ≈ 25° (definition not stated; ours ψ zero at σ 0.51); text p. 4 "nearly latitude 30°".

**T42 runs** (cases `ks15_rot1_dt5_p2_t42`, `ks15_rot2_dt5_p2_t42`, committed 80b6aac before the start, expected results
quoted from KS15 in the headers): copies of the 4 Ω_E T42 case with only the rotation, the description and daily
diagnostics. dt 5 min (KS15 state no time step). Binary `out/physfix/bin/toyclim_bench`, sha256 7908545e…b3f30b, file
dated 2026-12-18 11:12, unchanged since before the 4 Ω_E run started (no checksum was recorded then; the date is the
evidence). Dry check (1 day each, 2 threads, scratch folder, deleted): rc 0, 45 s each, git 5ab9daf, rotation rate
7.292e-5 and 1.4584e-4, spectral Courant 0.071, 0 steps above, daily diagnostics rows. Launcher
`tcm-wt-physfix/out/bench/ks15_t42_sweep.sh` (log `ks15_t42_sweep.log`, PID 982954, started 2026-12-21 17:14 with nohup)
waits until no `item7_launcher.sh` or `toyclim_main_abfcd17` process has existed for 10 min, checks the binary's sha256,
then runs Ω_E and 2 Ω_E, 4 threads, nice 10, timeout 30 h each, results in `done.txt`. Expected end (not measured): Ω_E
about 24 h after item 7 ends (the 4 Ω_E run took 85 523 s), 2 Ω_E about 24 h later; item 7 has o23p5 and o00 left
(≈ 4–5 h each from 16:17), so about 2026-12-23 00:00–04:00 and 2026-12-24 00:00–04:00.

Limits of the verdict, stated:
- Mixed resolution: Ω_E and 2 Ω_E are T21 points (Ω_E and Ω_E/8 on the 2026-12-15 binary), 4 Ω_E is T42. At 4 Ω_E, T42
  lowered equator − pole by 7.3 K; a T42 2 Ω_E point could be lower than 54.1 K too (not run).
- Jet count 2 against the paper's ≈ 3: the trend is the criterion, the count is not; recorded, not tuned.
- The "rows" use each grid's outermost and innermost rows (85.8° vs 87.9°), so T21 and T42 rows are not the same latitudes;
  bands (|φ| < 10° − |φ| > 70°) fall by 9.4 K, so the drop is not only the row latitudes.
- SPEC's "values at Earth parameters by the spread rule" has been applied to equator − pole only (40.4 K against ≈ 40, ±3 K).
  If the Ω_E jet latitude is also such a value, it fails either reading (36° against ≈ 27°, Fig. 6a, or 45°, text §2.2);
  which values the clause covers is asked in question 166.

Figure `docs/figures/P7/ks15_rot4_t21_t42.png` (mirrors KS15 Fig. 5, 4 Ω_E row, and Fig. 8a): top rows, T21 and T42 at 4 Ω_E,
[u] every 5 m/s (zero thick) on ψ, jets of the rule marked ▼; right, [T] 210–290 K with [u′v′] every 2 m² s⁻²; bottom,
equator − pole against rotation, KS15 Fig. 8a against T21 and the T42 point.

## Item 1: night-side diagnosis of the fast case (owner ruling 2 of 2026-12-18; evidence only, no new run)

Question: does the night-side air match the paper and only the ground is cold? Tool: `tools/ms10_night.py RUN`, from the
saved output only. Air temperature at 850 and 500 hPa and T_s are time means (days 365–1460); the lowest-level and 700 hPa
temperatures and the downward longwave are from the final saved state (day 1460, synthesised from the restart and checked
against the saved p_s to 0.004 Pa), and the downward longwave is recomputed there with the run's own gray scheme. The
sensible heat was not saved: it is the residual of the slab's time-mean balance (no ocean transport), σT_s⁴ + LE − LW↓,
which mixes a snapshot with time means. The paper prints no night-side air temperatures or surface fluxes; its figures were
read from arXiv:1001.5117v1 (Fig. 1 surface temperature, Fig. 13a antisolar temperature section, 10° of longitude, contour
interval 10 K), so the paper values below are ±5 K readings.

Antisolar section (mean of the T21 columns within 6° of the antisolar meridian), `ms10_fast_lwms_t21`:

| latitude | T_s | lowest level (σ 0.993) | 850 hPa | 700 hPa | 500 hPa | paper near surface (Fig. 13a) | paper σ 0.5–0.8 (Fig. 13a) |
|---|---|---|---|---|---|---|---|
| 2.8° | 245.3 | 248.7 | 253.2 | 285.5 | 275.5 | ~245–250 (inside a closed 250 K contour: inversion) | 260–270 (inside the 260 K contour) |
| 13.8° | 242.2 | 244.3 | 257.1 | 274.8 | 272.9 | ~250 | 260–270 |
| 36.0° | 236.2 | 236.0 | 252.9 | 252.2 | 260.8 | ~245–255 | ~260 |
| 47.1° | 234.3 | 235.6 | 253.2 | 255.0 | 255.8 | ~250–255 | ~255–260 |
| 69.2° | 250.5 | 252.0 | 256.9 | 259.0 | 254.9 | ~250 | ~250 |
| 85.8° | 230.5 | 233.5 | 248.5 | 236.6 | 237.7 | 240–250 | 240–250 |

Night-side means (cos zenith ≤ 0, area-weighted): T_s 242.1 K, lowest level 244.7, 850 hPa 255.7, 500 hPa 265.0.
The night minimum of the mean T_s, 224.2 K, is at the pole row (85.8° S, 5.6° E); there the lowest level is 226.4 K, 850 hPa
238.6 K. In the paper's Fig. 1 (fast) no 240 K contour appears near either pole: the polar surface lies between 240 and 250 K.

Surface energy, night-side means [W m⁻², downward positive into the surface where marked]:

| run | LW up (σT_s⁴) | LW down (final state) | latent (up) | sensible (down, residual) |
|---|---|---|---|---|
| `ms10_fast_lwms_t21` | 195.6 | 184.6 | 0.8 | 11.8 |
| `ms10_fast_z0_t21` | 205.8 | 193.9 | 1.0 | 12.9 |
| `ms10_slow_lwms_t21` | 203.7 | 204.1 | 0.0 | −0.4 |
| `ms10_slow_z0_t21` | 207.6 | 207.6 | 0.0 | 0.1 |

At the fast case's night minimum: LW up 143, LW down 114, latent −0.6, sensible (residual) +28.

**Record (accepted by the owner, 2026-12-18): the cold ground follows cold air.** Near-surface night air is 10–20 K colder
than the paper at 35–50° and at the poles, and 10–20 K warmer aloft at low latitudes. No fix, no tuning.

What is **measured** (model output, numbers above):
1. T_s is 1–4 K below the lowest-level air along the whole antisolar section, and 2.2 K below it at the night minimum.
2. Lowest-level air on the antisolar section: 233–236 K at 35–50° and at 86°, 249 K at the equator.
3. Low-latitude air aloft at the antisolar equator: 275 K at 500 hPa (time mean), 285 K at 700 hPa (final state).
4. C2 lowered the night-side downward longwave by 9.3 W m⁻² (193.9 → 184.6) and the lowest-level air by 4.7 K
   (249.4 → 244.7), both final states. The night-side sensible heat to the ground stays ~12 W m⁻², as a remainder.
5. Slow case: night-side LW up = LW down within 0.4 W m⁻², latent and sensible ~0 (remainder).

What is **my reading** (paper figures read by eye, ±5 K, no printed values; and interpretation):
1. Paper near-surface night air (Fig. 13a): ~245–255 K at |φ| < 60°, 240–250 K near the poles. Against item 2 of the
   measured list, the model is 10–20 K colder at 35–50° and at the poles (±5 K), and matches at the equator.
2. Paper air at σ 0.5–0.8 at low latitudes: 260–270 K. Against item 3, the model is 10–20 K warmer (±5 K).
3. Paper polar T_s (Fig. 1): 240–250 K (no 240 K contour near either pole).
4. Interpretation: since the ground stays within a few kelvin of the air, the cold ground is a cold-air problem, not a
   surface-exchange problem. A ground tens of kelvin below the air, which a missing sensible flux would give, is not seen.
5. Slow case: the section matches Fig. 9a near the surface (~245 against just under 250) and at 850 hPa (270 against
   260–270), within the reading error.

The paper prints and plots no night-side surface fluxes, so the surface terms are compared only through the
temperatures they imply. From 2026-12-18 the benchmark cases save `shf` (sensible, surface → air positive), `lhf`,
`rlus`, `rlds` and `sfc_net` as climatology maps (owner ruling 2), so later diagnoses need no remainder; the runs above
predate that.

## The three failures ranked for a later physics choice (owner rule 6; 2026-12-20, saved output only)

No run, no fix, no tuning. "Measured" = numbers from saved output (tools named); "reading" = paper figures read by eye or
my interpretation. New numbers in this section come from the saved climatologies with a short script (implied transport
from the zonal means of ASR − OLR and of L(E − P), Gaussian weights; 1 m slab, so the surface net is taken as zero).

**Rank 1 — item 1, Merlis & Schneider (2010) fast case** (`ms10_fast_lwms_t21`, `ms10_fast_z0_t21`).
- Measured against published: night minimum T_s 224.0 K (C1+C2) against "does not fall below ∼240 K" (M&S abstract; Fig. 1).
- Diagnosis made (2026-12-18, accepted by the owner): the ground follows the lowest-level air within 1–4 K; near-surface
  night air is 10–20 K colder than Fig. 13a at 35–50° and at the poles, and 10–20 K warmer aloft (σ 0.5–0.8) at low
  latitudes. The heat reaches the night side aloft but not the lowest kilometre: the night-side inversion is too strong.
  The slow case passes (weak gradients, no strong inversion).
- Most likely component: **the vertical exchange under a stable night-side layer** — the k-profile boundary layer's
  mixing in stable conditions, together with the gray longwave's vertical coupling of warm air aloft to the ground (C2
  lowered the night downward longwave by 9.3 W m⁻²). T21 against the paper's T85 is a third, smaller suspect (the
  stationary gyres that carry heat to the night side are coarse at T21).
- Deciding measurement: the night-side heating budget by level (dynamics, boundary-layer diffusion, longwave) from one
  rerun of `ms10_fast_lwms_t21` with level tendencies saved; and a single-column test of the boundary layer with a warm
  layer aloft over a radiatively cooling surface, against the paper's scheme (O'Gorman & Schneider 2008 §2, not yet
  transcribed). If the diffusion term near the ground is ~0 under the inversion, the boundary layer decides it.

**Rank 2 — item 9, Kaspi & Showman (2015) pressure sweep** (`ks15_p1_iso_p2_t21`, `ks15_p3_iso_p2_t21`).
- Measured against published: equator − pole rows 40.0 → 40.1 K at 1 → 3 bar against ≈ 42 → 37 K (KS15 Fig. 15c,
  read ±1–2 K); equatorial T_s 306.0 → 311.5 K against ≈ 301 → 305 K (Fig. 14b).
- New measurements (saved climatologies, outermost row / equator row, both hemispheres): polar T_s 266.6 → 270.7 K
  (+4.1), equatorial 306.3 → 311.9 K (+5.6). The paper implies the pole warms by ≈ 9 K and the equator by ≈ 4 K: here the
  pole warms too little and the equator too much. Polar column: +5.7 K at σ 0.99, +8.3 K at σ 0.51, +15.3 K at σ 0.31 —
  the extra heat stays aloft; no polar surface inversion in either run (T_s within 1 K of the lowest level). Equatorial
  column: +5.1 K at σ 0.99, −10.3 K at σ 0.31 (the tropical lapse rate steepens with no convection scheme). Implied
  poleward transport across 44.3° (a row edge; first written as "47°", corrected 2026-12-20): total 5.80 → 6.98 PW (+20 %),
  dry 2.76 → 4.99 PW (+81 %), latent 3.04 → 1.99 PW (−35 %); peak (33°) 6.18 → 7.50 PW (+21 %); across 72.0° (first
  written as "75°"): total 1.40 → 1.65 PW.
- Diagnosis (my reading): more transport does reach the polar column (+0.25 PW across 72°), but it warms the upper polar
  troposphere and is radiated from there; the surface follows less. As in item 1, heat carried horizontally does not
  reach the ground where there is no local convection. The equatorial excess (+1.5 K above the paper's step) is a
  separate tropical lapse-rate effect of running without a convection scheme, as the paper's mass sweep does.
- Most likely component: **the vertical coupling of transported heat to the surface** (boundary-layer mixing and the
  gray longwave's σ⁴ distribution of optical depth, fixed in σ as in KS15) — the same suspect as item 1. The
  dynamics' transport increase (+20 %) is the alternative.
- Deciding measurement: KS15's printed or plotted energy transport against mass (their transport figure, not yet
  transcribed; the note holds only Fig. 8b's eddy MSE peak for rotation) against the +20 % here. If the paper's
  transport rises much more, the dynamics decide it; if it rises similarly, the vertical coupling does (then the same
  level budget as item 1, at the pole of the 3-bar run).
- **Deciding measurement done (coordinator ruling R4, 2026-12-20; offline).** KS15 (arXiv:1407.6349v2, p. 13): Fig. 14a,
  poleward *eddy* MSE flux against latitude for 0.1–100 bar; Fig. 15a (blue), its maximum against p_s. No table; read
  off the rendered page at 400 dpi, reading error ±0.2 PW per value (±0.3 PW where curves cross). Readings:
  | | 1 bar | 3 bar | change |
  |---|---|---|---|
  | KS15 eddy MSE flux, maximum (Fig. 15a; Fig. 14a, at ≈ 33–35°) | 5.6 | 7.1 | +27 % (range +17 … +38 %) |
  | KS15, at 44° (Fig. 14a) | 4.9 | 5.5 | +12 % (range +3 … +22 %) |
  | KS15, at 55° (Fig. 14a) | 3.1 | 3.5 | +13 % (±10 %) |
  | KS15, at 72° (Fig. 14a) | 0.6 | 0.7 | ≈ +15 % (±40 %) |
  | model, total (ASR − OLR), peak at 33° | 6.18 | 7.50 | +21 % |
  | model, total, across 44.3° | 5.80 | 6.98 | +20 % |
  | model, total, across 55.4° | 4.26 | 5.09 | +19 % |
  | model, total, across 72.0° | 1.40 | 1.65 | +18 % |
  The paper splits no dry and latent part for the mass sweep (Fig. 9b does it only for the flux sweep), so our +81 % dry
  / −35 % latent has no published counterpart. Ours is the total (eddy + mean); KS15 state that the eddy part dominates
  in all mass cases (p. 13, "In all cases the mass flux is dominated by the eddy component").
  **Reading:** the relative increase 1 → 3 bar is the same within the reading error (+18 … +21 % against +12 … +27 %).
  The horizontal transport's *response* to mass is therefore not where the model departs from the paper, and the
  dynamics alternative is not supported. KS15 explain their surface warming by a *falling vertical* MSE flux at
  400–600 hPa (Fig. 15a red: ≈ 6.4 → 5.6 PW, 1 → 3 bar, ±0.2) that lets the surface "accumulate more heat" (p. 13); in
  the model the polar surface warms 4.1 K against the paper's ≈ 8 K (Fig. 14b: pole ≈ 259 → 267 K; equator ≈ 301 →
  304.5 K) with the same added transport. This is consistent with the shared-cause hypothesis (vertical coupling of
  transported heat to the surface) and does not prove it. A second difference, measured but not explained: at 1 bar the
  model carries about 1.4× (55°) to 2.3× (72°) the paper's eddy flux poleward of 50°, yet has the same equator − pole
  contrast (40.0 against ≈ 42 K); the polar surface is less sensitive to the heat it receives, the same pattern again.
  The measurement that would test the hypothesis directly: the model's vertical MSE flux at 400–600 hPa against Fig.
  15a red (needs ω and MSE output, a rerun of the 1 and 3 bar cases; not done).

**Rank 3 — item 3, THAI Ben 1** (`thai/ben1_land_t21`, `out/bench/thai_ben1_accept`).
- Measured against published: global T_s 228.3 K against 213–220 K, widened 209.5–223.5 (Turbet et al. 2022, Table 4):
  4.8 K above. Albedo 0.2635 (inside 0.255–0.315), OLR 166.2 W m⁻² (0.2 above 158–166).
- New measurements: surface emission (mean σT_s⁴) 186.0 W m⁻² against OLR 166.2: greenhouse 19.8 W m⁻² (normalised
  0.107); (mean T_s⁴)^¼ = 239.3 K against mean T_s 228.3 K; day / night T_s 260.3 / 194.2 K; night side: sensible
  heat 9.2 W m⁻² from air to ground, LW down 71.9, LW up 81.7.
- Diagnosis (my reading): with ASR ≈ OLR and both inside or at the edge of the models', a 4.8 K warmer mean T_s means
  either (a) a stronger greenhouse of the dry 1-bar N₂ + 400 ppm CO₂ column at 180–260 K (CO₂ band and N₂–N₂
  collision-induced absorption in the gas tables, fitted near Earth temperatures), or (b) a narrower spread of T_s,
  i.e. a night side warmer than the models' (more heat to the night ground). About 1.7 K of the 4.8 K follows from the
  albedo being 0.02 below the models' mean (ASR +3 %), within the albedo criterion. (b) is the opposite sign of item 1's
  night-side error, and Ben 1 uses band radiation, not gray: **probably not the same cause as items 1 and 9.**
- Most likely component: **the longwave gas absorption of a cold dry N₂–CO₂ atmosphere** (a), with the night-side
  heat supply (b) as the alternative.
- Deciding measurement: (a) offline, the model's longwave against a reference (RRTMG via climlab, as for question 39;
  N₂–N₂ CIA checked separately) for the saved day- and night-side mean profiles: OLR and surface downward LW. (b) the
  day / night mean T_s or the T_s maps of Turbet et al. (2022) (not transcribed; the note holds only Table 4) against
  260.3 / 194.2 K.

**Why this order** (accepted by the coordinator for the owner, ruling R1 of 2026-12-20; the shared cause of items 1 and 9
is a **hypothesis, not a finding**): item 1 is diagnosed best (vertical sections against Fig. 13a, same physics as the
paper) and may share its cause with item 9, so one physics choice could address two failures; item 9 points the same way but its deciding
number (the paper's transport) is not yet read; Ben 1 is the smallest miss (4.8 K beyond the widened range), uses other
radiation, and its two candidate causes are not yet separated.

*Added 2026-12-24 (no status changes; the four items stay as they are):*
- **The shared cause of items 1 and 9 is not supported** (`docs/progress.md`, entry "2026-12-23 (14)", night coupling). At item 1's coldest point the stable
  layer lets the ground gain 52 W m⁻² by turbulence and cold air is the larger part of the miss; at item 9's poles the ground is warmer than the air and loses heat to it, so no
  law of stable exchange matters there. The test run for item 1's exchange share (R3, entry "2026-12-24") is undecided.
- **Ben 1's main cause is measured: the longwave of dry air, cause (a) above** (entry "2026-12-24", run R2). With the dry longwave constants matched to a line-by-line
  calculation the globe goes from 228.3 to 212.9 K (−15.4 K; night −27.6, day −3.1), three times the 4.8 K. 212.9 K is at the cold end of the published 213–220 K; whether a smaller error of the other sign remains is open (coordinator, 2026-12-24). A sensitivity run:
  its constants are wrong for moist air and no candidate for a default, and Ben 1 stays outside its range at 228.3 K.
