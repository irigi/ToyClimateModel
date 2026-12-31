# Progress archive: Closed owner questions, with their rulings

Moved unchanged from `docs/progress.md` on 2026-11-23 (old line ranges 2593–2593, 2597–2617, 2622–2631, 2632–2702, 2769–2789, 2790–2826, 2827–2852, 2853–2949, 2950–2966); newest at the bottom. Summary in `docs/progress.md`.

1. ~~License~~ — resolved: MIT (LICENSE added).
3. **f32 Held–Suarez asymmetry** (2026-11-12): in f32 the jets and surface winds meet the M5
   criteria, but the max hemispheric asymmetry of [u] is 3.19 m/s (f64: 2.13 m/s) against
   < 3 m/s. With a 1000-day window this is plausibly sampling variability rather than a
   precision bug. Criterion not weakened. Options: (a) accept as recorded, (b) rerun f32
   longer (e.g. 2200 days, ~30 min) or with another perturbation seed and report both.
   **P0 result (2026-11-15)**: 2200-day runs, seeds 1 and 2, f32 and f64 (statistics days
   200–2200, 6-hourly): asymmetry f64 1.52 / 1.79, f32 **4.24** / 0.87 m/s; all other M5
   criteria pass in all four. From 10-daily snapshots, single 1000-day windows reach 5.3 m/s
   in f64 (seed 2, days 200–1200) and 5.5 m/s in f32 (seed 2), so 1000-day means are not
   enough to resolve 3 m/s in either precision. Over 2000 days three runs fall to 1.1–1.6 m/s
   (snapshots), but f32 seed 1 stays asymmetric in both halves (3.7, 5.2): a persistent
   poleward broadening of its SH jet (max difference at σ 0.275, 52°). Reading: mostly
   sampling variability of a slow annular-mode-like fluctuation, with one f32 run in a long
   asymmetric excursion; a precision-induced bias cannot be excluded from four runs.
   Options: (a) accept f32 as recorded (f64 stays the default for acceptance, f32 only for
   speed); (b) define the M5 asymmetry criterion on ≥ 2000-day means or an ensemble mean of
   two seeds (a criterion change — owner's call); (c) four more seeds per precision (~3 h on
   the laptop) to test for a systematic f32 difference. Recommendation: (a) now, (c) only if
   f32 becomes a production mode. Figures: `docs/figures/P0/hs_t42l20_2200d_*.png`.
   **Owner decision (2026-11-18): (a).** f32 accepted as recorded; f64 stays the default for
   acceptance. Resolved.
5. **Courant trigger of SPEC.md §9.8** (2026-11-15): "max Courant number above 0.8 in the log →
   reduce Δt". The logged number is SPEC §4.5's u Δt / (a cos φ Δλ), which near the poles
   grows like 1/cos φ; the accepted HS T42 run (Δt 20 min, stable for 2200 days) logs up to
   3.78. For a spectral model the explicit limit is set by the total wavenumber, not the
   grid spacing at the pole. Proposed replacement: monitor |v|_max Δt √(M(M+1)) / a (or the
   same with the grid spacing at the equator) and set the trigger on that. Until decided,
   the trigger is not applied to Part I cases.
   **Owner decision (2026-11-18): replace it.** SPEC.md §9.8 now uses |v|_max Δt √(M(M+1)) / a
   > 0.8; `tools/scorecard.py` reports it as `spectral_courant_max` from the diagnostics
   rows (P3 aquaplanet 0.58, P2 test world 0.50). Resolved.
6. **APE Control: surface easterlies poleward of ~49°** (2026-11-16; P1 acceptance 5).
   - **What fails:** the gate requires lowest-level westerlies at every latitude from 35° to
     60°. At T42 the westerlies span 24°–48° (peak 7.8 m/s at 35°) and turn easterly
     from 49° (−4.2 m/s at 60°). At T21 the easterlies already begin at 41°. All other rows
     pass.
   - **Evidence:**
     - The whole eddy-driven circulation sits 10–15° equatorward of APE comprehensive
       models: a merged jet at 32°, storm-track variance near 40°, midlatitude rain at 33°.
     - The same pattern was present before P1: in the prototype gray aquaplanet and in TJ16
       moist HS (old and re-recorded M7), both with their own surface and BL schemes. The
       new PBL is therefore not the likely cause.
     - Going from T21 to T42 moves the turn to easterlies 8° poleward.
   - **Likely candidates:**
     - gray radiation with prescribed latitudinal optical depth (τ 6/1.5) and no clouds,
       which is replaced in P3–P4;
     - resolution: T63 is untested, about 2.5× the T42 cost;
     - the APE Control SST gradient is concentrated at 20–60° and falls to 0 °C at 60°.
   - **Options:**
     - (a) keep the row and expect it to be retested after P3/P4 radiation and clouds,
       continuing with P2 in the meantime. This needs the owner's go-ahead, because P2
       would start with a P1 row open.
     - (b) run T63 to test the resolution trend (~4 h).
     - (c) the owner revises the row for gray-radiation configurations (a criterion change,
       the owner's call).
   - **Recommendation:** (b) as data, then (a).
   - **Owner decision (2026-11-16): "Go ahead with b, then a".** T63 run started
     (`cases/bench/neale_hoskins2000/ape_control_t63.toml`, Δt 10 min). P2 may proceed with this
     row open; it is re-tested after P3/P4 and stays in the ratchet.
   - **Result of (b), with the transport change (2026-11-16):** years 2–4, NH; SH within 0.5°:

     | run | transport | westerlies | min u, 35–60° | u at 45° | Hadley edge | fixer |
     |---|---|---|---|---|---|---|
     | T21 | semi-Lagrangian | 19°–36° | −7.06 m/s at 47° | −6.05 | 16.8° | 0.17 %/day |
     | T42 | spectral | 27°–49° | −4.17 m/s at 60° | +3.45 | 23.6° | 2.29 %/day |
     | T42 | semi-Lagrangian | 27°–49° | −3.69 m/s at 60° | +4.17 | 24.3° | 0.12 %/day |
     | T63 (Δt 10 min) | spectral | 27°–51° | −2.55 m/s at 59° | +4.53 | 25.4° | 2.42 %/day |

     - Resolution moves the poleward edge of the surface westerlies 36° → 49° → 51° from
       T21 to T63 and weakens the 60° easterlies. The change from T42 to T63 is small, so
       the trend converges short of 60°: resolution alone does not close the row.
     - At T63 the jet (41 m/s at 34.5°), the storm-track eddy-variance maximum (~40°) and
       the Ferrel cell (~35°) are still 5–10° equatorward of comprehensive APE models.
     - The transport change does not move the circulation; it removes the §9.8 trigger
       (T42: 2.29 → 0.12 %/day).
     - Every other row passes in all four runs. Scorecards:
       `docs/scorecards/P1_aquaplanet_{t21_sl,t42_sl,t63}_2026-11-16.json`. Figures:
       `docs/figures/P1/ape_{t42_sl,t63}_{zonal_mean,moist}.png`.
     - Conclusion: per the owner's decision, the row stays open for the P3/P4 retest; P2
       proceeds.
   - **P3 retest (2026-11-18):** T42 semi-Lagrangian with the semi-gray radiation and the
     Earth ozone column, the top reflectance tuned to 0.165 (planetary albedo 0.256), years
     2–4 (`docs/scorecards/P1_aquaplanet_t42_semigray_2026-11-18.json`):
     - surface westerlies span 24°–46° (peak 8.5 m/s at 35°), easterlies from 49°, minimum
       −6.1 m/s at 60°. That is worse than gray (−3.69 m/s); the jet is at 32° (55 m/s)
       and the Hadley edge at 23.5°.
     - The other five rows pass (G 1.16, P = E to 0.03 %, energy closure 0.05 W m⁻²).
     - Radiation is therefore not the cause. Clear-sky semi-gray radiation sharpens the
       jet and keeps it equatorward. The row stays open for the P4 retest with clouds.
       Clouds are the last candidate named under "Likely candidates"; if they do not move
       the westerlies, the remaining option is (c).
   - **P4 note (2026-11-18):** the T21 slab aquaplanets with clouds have westerlies at every
     latitude 35–60° (minimum +4.1 m/s at 400 ppm). This is not the retest: the APE Control
     gate (T42, prescribed SST) has not been run with clouds. It is step 6 of the P4
     completion plan. The row stays open.
   - **Retest after P4 (2026-11-21):** APE Control T42 with the frozen P4 clouds
     (`cases/bench/p4_retest/ape_control_t42_clouds.toml`, 1 + 3 years) fails the same row.
     - Surface westerlies peak at 9.8 m/s at ±37.7° and end at 51°; easterlies poleward of
       that, −4.95 m/s at 62.8°.
     - The other five rows pass.
     - Clouds do not change it; still open.
   - **Owner decision (2026-11-23): closed as a known limitation** (question 14).
8. **P2 acceptance 5: G and seasonal sea ice in the test world** (2026-11-17).
   - **G = 2.18 against ≤ 2.0:** one dry ocean cell (0.8 mm/day against ~0.37 in its
     neighbours) at 18°N, off a desert coast. Every other cell is ≤ 1.76.
     - The criterion is a ratio, so it trips in near-dry regions without any storm.
     - Options:
       - (a) keep it, and retest after P3/P4 changes the subtropics;
       - (b) the owner adds a precipitation floor to G (e.g. only cells with neighbour
         mean > 1 mm/day).
   - **"Sea ice only where the annual-mean `tos` is at freezing":** seasonal ice breaks
     this wording, with 589 cells failing. Monthly, ice coexists with water above
     freezing only in the months it forms or melts (1.3 % of cell-months, ≤ 273.8 K).
     - Options:
       - (a) keep the wording;
       - (b) the owner restates it per month, or for perennial ice (annual ice ≥ 0.95,
         which passes).
   - I have not changed either criterion.
   - **Owner decision (2026-11-18): restate both.** SPEC.md §9.5 G now counts only cells
     whose neighbour mean is ≥ 1 mm/day; P2 acceptance 5 now reads "perennial sea ice
     (annual-mean concentration ≥ 0.95) only where the annual-mean `tos` is within 0.1 K of
     freezing". Re-evaluated on the same run: G 1.71 (4.2°N 149°E), perennial ice in 2804
     cells with `tos` ≤ 271.369 K (T_f 271.35 K). **P2 acceptance 5 met.** Resolved.
9. **P3 acceptance 1 and 2: spec ranges against the RRTMG reference** (2026-11-18).
   - **Test 4** (clear-sky OLR at 288 K, RH 75 %, 400 ppm: 260–275 W m⁻²) and **test 6**
     (Sun, global mean: planetary albedo 0.12–0.19):
     - RRTMG itself, on exactly these columns, gives 251.1 W m⁻² and 0.107. Both are
       outside the ranges, so a scheme that matched RRTMG perfectly would fail.
     - toyclim gives 246.2 W m⁻² (slope 1.72 ✓) and 0.116 (absorption 0.196 ✓).
     - The tests are in the code as ignored tests: `clear_sky_olr_spec_range`,
       `clear_sky_albedo_spec_range`.
     - Probable cause: SPEC.md §9.4.1 was written from memory (CLAUDE.md). The Koll &
       Cronin (2018) values it cites could not be fetched.
   - **Acceptance 2** ("within 8 W m⁻² and 10 %"):
     - met as rms at 0.3–1 bar: OLR 2.6–4.9, LW↓ 5.1–9.0 W m⁻², SW absorption 7–8 %;
     - not met as maxima: OLR 6.2–11.1, LW↓ 15.2–17.7 W m⁻², SW 30 %;
     - the worst columns sit at the edges of the set (310 K, 10000 ppm, 0.3 bar, very low
       sun);
     - at 2–3 bar the RRTMG reference is extrapolated beyond its tables (OLR max 23–37).
   - **Options:**
     - (a) keep the criteria; P3 stays open on 1 and 2, and more terms are added to the
       semi-gray scheme;
     - (b) the owner restates test 4 as "within 8 W m⁻² of RRTMG" and test 6 as "within
       0.015 of RRTMG" (both pass now), and acceptance 2 as rms over the set, with maxima
       recorded (passes at 0.3–1 bar);
     - (c) as (b), with the p_s range limited to where RRTMG is valid (≤ 1 bar fitted, 2–3
       bar recorded).
   - **Recommendation:** (c). The semi-gray scheme is a calibrated approximation. Its
     worst-case error at the edges of the envelope is the known price of three bands.
   - **Deviations from §9.4.1, for the owner's record:**
     - PIFM in place of δ-Eddington: RRTMG's default; it fits RRTMG at low sun;
     - pressure scaling on all terms, a CO₂ pressure exponent and curvature, the "rest"
       band split into weak and strong, and a dry near-IR absorber;
     - the gray scheme keeps its own solver;
     - `every > 1` is not implemented: the cost is 21 % of a step with `every = 1`.
   - I have not changed any criterion.
   - **Owner decision (2026-11-18): (b)/(c), compare to RRTMG.** SPEC.md §9.4.1 tests 4 and
     6 are now relative to RRTMG (8 W m⁻², 0.015), and P3 acceptance 2 is an rms over
     0.3–1 bar with maxima and 2–3 bar recorded. The two ignored spec-range tests are
     removed; the RRTMG-relative tests pass. **P3 acceptance 1 and 2 met.** Resolved.
10. **P3 acceptance 4: the aquaplanet is numerically stable but drifts to a snowball**
    (2026-11-18).
    - **Results:**
      - closure 0.13 W m⁻² and G 1.38 pass;
      - with the warm-start-balanced stand-in (ocean albedo 0.25), global T_s falls
        277 → 268 K between years 10 and 20, at −0.8 to −1.0 K/yr, with the ice edge
        moving from 41.5° to 30–36°;
      - with 0.38 the planet froze over in 10 years.
    - **Options:**
      - (a) "stable" means numerically stable (no blow-up, closures hold): acceptance 4
        passes;
      - (b) "stable" means a steady climate: acceptance 4 stays open, and is retested in
        P4 with real clouds replacing the albedo stand-in. Clouds over ice add little
        albedo but a longwave greenhouse effect, which the stand-in cannot represent;
      - (c) as (b), adding the test world's ocean heat transport (50 W m⁻²) to the
        aquaplanet case now.
    - **Recommendation:** (b). It is the same ice-edge sensitivity as question 7, and the
      stand-in is the weak part of the configuration.
    - I have not changed the criterion.
    - **Owner decision (2026-11-18): (b).** "Stable" means a steady climate; acceptance 4
      stays open and is retested in P4 with clouds.
    - **P4 retest (2026-11-18):** the T21 slab aquaplanet with clouds holds a steady climate for
      30 years: T_s 286.5 K, 20-year trend −0.004 K/yr, net TOA −0.17 W m⁻², closure
      0.10 W m⁻², G 1.21. **Proposal: the owner closes this question.** It rests on PR #8's
      clouds, so P3 alone does not show it. The formal §9.5.2 trend test is question 11.
    - **Owner decision (2026-11-23): closed.**
11. **P4 acceptance 4: 2×CO₂ warming 6.87 K, and the equilibrium trend test** (2026-11-18).
    - **Evidence:** the entry "P4 first full evaluation".
    - **Warming:** 6.87 K against the 1.5–6 K range. Sea ice is the largest amplifier, but the
      tropics also warm 5.9 K. The cause is not separated yet.
    - **Trend test:** both runs fail 0.02 K/yr over 5 years (−0.043 / −0.049 K/yr), probably
      because the test uses single-moment yearly values. Annual means may still miss the
      limit if interannual variability is large; that will be measured.
    - **Plan:** SPEC.md §9.6, P4 completion plan, steps 1–3. I have not changed either
      criterion and will not pick knob values to bring the warming into range.
    - **Owner decision needed only if** the warming is still above 6 K after step 3, or the
      trend test still fails with annual means. P5 may start in the first case; P6 waits for
      the ruling.
    - **Owner decision (2026-11-20, before the overnight session): "Proceed if cause found".**
      If the warming is still above 6 K after step 3 and no defect is found, P6 may start
      (when P5 allows it) provided the excess has a documented physical cause and no fault
      is found in the scheme. The row stays open and is listed as a known limitation; the
      criterion is unchanged. Recheck the warming once the P6 ocean exists.
    - **Steps 2–3 result (2026-11-21), old cloud knobs** (entry "P4 completion plan, steps 1–5"):
      - sea ice off (`cases/bench/p4_aquaplanet/noice_t21_{400,800}.toml`, 12 years,
        climatology years 9–12): 289.86 → 294.07 K, **+4.21 K**. With sea ice: +6.84 K
        (years 31–35). Sea ice adds about 2.6 K (ice cover 0.131 → 0.021).
      - Global clear-sky instantaneous 2×CO₂ forcing on 13 monthly states of the 400 ppm run
        (6656 columns, `tools/co2_forcing.py`): semi-gray **3.78**, RRTMG **3.45 W m⁻²**
        (+9 %); by band 0–30° 5.06 / 4.08 (+24 %), 30–60° 3.00 / 3.21, 60–90° 1.58 / 1.93.
        At the model's sensitivity the excess is worth roughly 0.6 K.
      - The sea-ice code matches SPEC.md §9.4.5 (Semtner zero-layer, CAM6 constants); no
        defect found. Documented cause: the ice–albedo feedback of a thermodynamic-only ice
        cover on a 20 m slab without ocean heat transport.
      - Not changed: the semi-gray CO₂ term. Its tropical forcing is 24 % too strong and the
        polar one 18 % too weak; the P3 calibration fits OLR to 8 W m⁻² rms and the forcing
        differences only with weight 1 W m⁻². A refit is a radiation change that would
        reopen P3 and the cloud tuning. **Owner:** refit the CO₂ term now (I would weight
        the forcing pairs more heavily and accept a slightly larger OLR rms), or leave it as
        a known limitation.
    - **Gate with the frozen knobs (2026-11-21):** warming **11.06 K** (800 ppm at years 51–55),
      implied equilibrium 11.7 K; total feedback −0.32 W m⁻² K⁻¹ (old knobs −0.50).
      - The extra warming is the tropical SW cloud term (+0.81 against +0.42), from the
        convective cloud diagnosis (question 13).
      - Sea ice now melts completely in each pair. Clear-sky SW is +0.9 W m⁻² K⁻¹, about
        +9.8 W m⁻² in total; it acts as a fixed push, so the 2.6 K from the old knobs does
        not transfer.
      - Diagnostic 1 (RRTMG on the 400 / 800 ppm states): the clear-sky response to warming
        agrees with RRTMG within 3 % (−1.51 against −1.56 W m⁻² K⁻¹). The 2×CO₂ forcing does
        not: semi-gray 3.85 → 5.99 W m⁻² from the cold to the warm state, RRTMG 3.57 → 4.66.
        The refit should weight the forcing at warm states (300–315 K) and its temperature
        dependence. Rough scaling: about 16 % less warming with RRTMG-like forcing.
      - With the larger excess, I treat the ruling "proceed if cause found" as not yet
        applicable. The cause is located but it is a scheme property, so it looks fixable.
        P5 is not started.
      - **Recommendation:** refit the semi-gray CO₂ term first, with forcing pairs over a range
        of states including 300–315 K surfaces weighted. It reopens the cloud tuning anyway.
    - **Owner decision (2026-11-21): refit the CO₂ term, first.** Fit forcing pairs across
      the whole state range, including 300–315 K surfaces, weighted so that the temperature
      dependence of the forcing matches RRTMG. Guard: the clear-sky response to warming
      (now within 3 % of RRTMG) must not degrade; report it before and after, with the P3
      tests. Expected effect about −16 %, so this alone will not pass criterion 4. If the
      warming is still above 6 K after questions 11 and 13 are done, with complete ice melt
      as the documented cause, the ruling above covers it. P5 stays unstarted until
      question 13 is settled (P5 must score frozen clouds).
    - **Refit result (2026-11-21 evening):** not adopted. Weighting the forcing pairs ×4
      fixes the warm-state forcing (4.90 against RRTMG 4.66; now 5.99) and keeps the
      clear-sky response at RRTMG's (−1.56), but breaks P3 criterion 2 (LW↓ 8.63 W m⁻² rms
      > 8). ×2 keeps criterion 2 but leaves the warm-state forcing at 5.64. The present CO₂
      term cannot do both. **Owner:** a structural change to the CO₂ term (water-vapour
      overlap), or accept the forcing error as a known limitation?
    - **Owner decision (2026-11-21, adopting a review):** check which term and whether
      overlap is the cause; if structural, a CO₂ band from a published form, adopt only if
      P3 tests and criterion 2 pass, state forcing within about 10 % and the clear-sky
      response within a few % of RRTMG; time box half a day, else accept the limitation.
    - **Result (2026-11-22; entry "Question 11: structural check and the CO₂ band"):** the
      cause is not overlap but stratospheric temperature: the P3 term's ln(CO₂/360)
      opacity makes the forcing 2.5× too sensitive to it, and the calibration set (fixed
      200 K stratosphere) never constrained it. The Jeevanjee et al. band, fitted with
      model-state columns, gets the state forcing within 7 % but no fit also keeps the
      clear-sky response (best −1.39 / −1.44 against −1.54) and criterion 2 (band5 LW↓
      9.57). Time box reached; nothing adopted; defaults unchanged.
    - **Owner, choose one:**
      - (i) accept the limitation (the rule as given): forcing +8 % cold / +29 % warm,
        clear-sky response −1.51;
      - (ii) adopt band3 with its clear-sky response 10 % weak (−1.39), i.e. relax the
        response guard to "within 10 %" — that is your criterion to change, not mine;
      - (iii) more time on the band: add calibration columns with a range of stratospheric
        temperatures (the blind spot) and refit, which may hold all three.
    - **Recommendation:** (iii), capped at another half day. The band is clearly the
      better physics for the state dependence (+33 % against RRTMG's +30 %, old term +56 %),
      and the remaining conflict appeared only after the state columns entered the fit.
    - **Owner decision (2026-11-22): (iii) with additions** (stratosphere varied in the
      calibration set, two-stage fit, SCM stratospheric check; adoption: P3 tests and
      criterion 2, forcing within 10 % on all four states, response within 5 %; if it fails
      again accept the limitation naming both the forcing error and the stratospheric
      cooling; not (ii)).
    - **Result (2026-11-22 afternoon):** two-stage fit ts1: forcing within 5.4 % on all four
      states, but criterion 2 fails (LW↓ rms 10.0, 0.3 bar 15.0) and the response is +5.2 %
      (−1.622 against −1.541). Not adopted. **Limitation accepted** (wording in the entry
      "Owner decisions on questions 11 and 13 carried out"): forcing +8 % cold / +29 % warm;
      stratospheric 2×CO₂ cooling SCM −7.5 K at 14 hPa against RRTMG −1.7 K, 3-D −31 K.
      **Settled.**
12. **Equilibrium test: the 5-year T_s trend is below the noise of a 20 m slab with sea ice**
    (2026-11-21; SPEC.md §9.5.2, P4 acceptance 4).
    - **Evidence:** daily diagnostics, annual means, years 31–35 of the P4 slab pair (old
      cloud knobs): trend +0.042 / +0.052 K/yr (limit 0.02); TOA − closure residual
      +0.015 / +0.107 W m⁻² (limit 1). Interannual standard deviation of annual-mean T_s
      0.080 / 0.094 K, so the standard error of a 5-point trend is 0.025 / 0.030 K/yr: the
      test fails about half the time in a perfectly equilibrated run. The 20-year trends of
      the same runs were −0.004 / +0.004 K/yr.
    - **Not done:** searching for a 5-year window that passes.
    - **Proposed replacement (owner to decide):** the trend over the last 10 years of annual
      means (standard error ≈ 0.009 K/yr) below 0.02 K/yr, or the 5-year trend below
      max(0.02, 2 × its standard error), keeping the TOA condition unchanged.
    - **Owner decision (2026-11-21): replace with the 10-year version, flux condition
      tightened.** Trend of the last 10 annual means below 0.02 K/yr, and the 10-year mean
      net TOA within ±0.3 W m⁻² of the closure residual (not "max(0.02, 2 × standard
      error)", which loosens as noise grows). Record the implied equilibrium warming next to
      the measured one. SPEC.md §9.5.2 updated; `tools/equilibrium.py` to follow.

7. **P2 bistability** — closed by the owner on 2026-11-24 (decision after step 7 of question 13).
   - The rerun from a properly cold start (2026-11-24) stays fully ice-covered for 12 years
     (208 K); the warm branch has no ice equatorward of 50°. Both branches hold at 1361 W m⁻².
   - The earlier melt came from a warm initial state.
   - The instellation sweep (record) runs once, after the cloud knobs are frozen.

Moved unchanged from `docs/progress.md` on 2026-12-05 (question 15, with its result appended).

15. **P5 step 4: the T21 check fails the shape row in year 2 by 0.003** (2026-12-04; entry
    2026-12-03/04, "Step 4 — T21 check" and "Leave-one-out"). Hard filters and P4 criteria 1–2
    pass. Removing any one of the three changes restores the shape row in both years, so no
    single change carries the failure; the 58–69°N plateau is within about 0.01 of failing in
    every run. The gate rerun was not started. Options:
    - (a) run the gate with all changes as stated. Its five years test the shape row on more
      than one year, and the T21 year-2 result is read as spread;
    - (b) gate without the pressure-surface T diffusion. That run has the best T21 J (19.56) and
      zonal P corr (0.883), but step 1b found the G hotspot orographic, so G likely stays a
      failing row (2.0–2.2 at T42);
    - (c) more T21 years of the check (for example 1 + 3) before the gate, to measure the
      year-to-year spread of the shape row: about 2 h on 2 threads.
    - (c) was run as a diagnostic (four T21 years each of the check and r1): r1 fails the shape
      row in one of four years and in its three-year mean, just as the check does. The T21
      shape row does not separate the settings.
    - Recommendation: (a). The T42 gate decides the shape row; each change has its own test
      (Courant number, G, snow).
    - **Owner (2026-12-04): option (a), with a control gate B without the pressure-surface T
      diffusion; the T21 shape row is no longer a stop condition (decided at T42, per year and
      in the 5-year mean).** Closed; rulings in the 2026-12-04/05 entry.
    - **Result (2026-12-05):** gates A and B both meet P4 criteria 1, 2, 3 and 5 with the shape
      row in every year and pass 18 of 19 P5 rows (snow fails); A is the result (2026-12-04/05
      entry, step 3).

Moved unchanged from `docs/progress.md` on 2026-12-05 (question 18, with the owner's ruling appended).

18. **P5 failing row: NH snow cover** (2026-12-05; P5 report in the 2026-12-04/05 entry).
    - **Evidence:** gate A February 27.9 million km² (35–58), August 0.9 (< 10, passes); gate B
      27.7; the stage-F gate 23.7 with S_c 15. S_c 8.8 is the lower end of the sourced range
      (ISBA, BATS; 2026-12-03 entry). The rest is snow mass: about 30 % of the area with Rutgers
      cover ≥ 0.5 has S < 5 kg m⁻² (step 1c of 2026-12-03), with warm winter margins (land T2m
      bias +3.0 K in gate A) and snowfall 1.6× GPCP.
    - **Ruled (2026-12-04, ruling 3):** a recorded limitation (snow mass). No further change.
    - **Open for the owner:** only whether the record is complete; P5 is met with this one row
      failing.
    - **Owner (2026-12-05, ruling 3):** closed; the record is complete.

Moved unchanged from `docs/progress.md` on 2026-12-05 (question 16, with the owner's ruling, cleanup step 1a).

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
    - **Result (2026-12-06, ruling 4):** 30 more years (c1–c3), **not equilibrated at the cap**.
      - c3: trend −0.026 K/yr, net TOA − residual −0.32 W m⁻² (limits 0.02 and 0.3); T_s about
        273.8 K, still falling slowly.
      - Rows at the end of c3: G 1.44, the EF and perennial-ice parts pass, as at year 15.
      - No flip, so the row stays as recorded. Open only for the owner to close.
    - **Owner (2026-12-06, ruling 6):** closed as recorded: not equilibrated by the 10-year test
      after 45 years (−0.026 K/yr, −0.32 W m⁻²); G, EF and the ice rule unchanged and passing.

## Closed with P6 (moved unchanged from `docs/progress.md` on 2026-12-15; question 40 with the owner's answer added)

40. **P6b: close, and the southern sea ice** (2026-12-15; entry "Owner decision on question 38, steps 2–5"; 39 is in PR #32, P7).
    The T42 run is in equilibrium at year 50 (TOA − residual −0.300 W m⁻², on the limit) and scores 11 of 15 rows. Not met: gyre size
    (North Atlantic 12.5 Sv), east–west contrast (3 of 5), equatorial Pacific (−0.24 K), southern sea ice (0.19 of 15.8 Mkm²).
    - Southern ice: the ocean brings about the observed heat; the atmosphere lets in about 24 W m⁻² too much sunlight south of
      55° S even over observed sea surface and ice (17 of it cloud). No offline cloud change closes it; the largest, switching the
      low-cloud ω rule off (planet-independent), gives about −5 W m⁻² there and costs about −8 W m⁻² of tropical cloud reflection.
    - For a ruling: (a) close P6b with the four rows recorded as not met (recommended); or (b) one tuning round with the ω rule off,
      followed by P4/P5 reruns, before closing.
    - **Owner (2026-12-15, decision on questions 39 and 40): (a).** P6b is closed; the four rows are recorded as not met, the
      southern sea ice caused by too much absorbed sunlight south of 30° S (missing cloud reflection), an atmosphere limitation;
      no cloud tuning, the low-cloud rule stays. Worked in the entry "Owner decision on questions 39 and 40".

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

35. **P6b, the T42 run and the viscosity** — answered 2026-12-13 (rulings 1–5 of questions 35/36); follow-up question 37.

34. **P6b, friction and the T42 plan** — answered 2026-12-13 (step-2 stop closed; width by a numerical rule; path B up to 40 years /
    24 h); worked in the entry "Owner decision on question 34"; follow-up question 35.

33. **P6b, the T21 run to equilibrium** — answered 2026-12-13 (yes to (a), (b), (c) on the owner's terms); worked in the entry "Owner
    decision on question 33"; follow-up question 34.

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

## Closed on 2026-12-15 by the owner decision on questions 39 and 42 (moved unchanged from `docs/progress.md`, the ruling added)

39. **P7: hot, convection-free atmospheres under red stars** (2026-12-14; entry "P7, first scouting item"). With the CO₂ defect fixed the M-star cases
    stay in the supported range, but the planetary albedo is 0.26 against 0.53 in Yang et al. (2013).
    - Seen: near-infrared starlight heats the vapour aloft, the column is stable, deep convection runs in about 1 % of columns or fewer, and no thick cloud forms over the substellar point.
    - Two suspects, neither tested: (i) the near-infrared absorption by well-mixed gases (`dry_abs`, 0.41) is Earth's O₂, CO₂ and CH₄ and does not follow the planet's
      composition, so it also acts in pure N₂; (ii) the near-infrared band shares are fitted to the Sun and the same for every star.
    - Recommended: size both offline against a line-by-line or correlated-k reference for a 3000–3400 K star before any change. This is a design matter, not a defect fix.
    - **Owner (2026-12-15):** size both offline; a planet-following term only on the terms of ruling 4; 0.53 a comparison, never a target.
    - **Sized (2026-12-15, entry "Owner decision on questions 39 and 40"):** neither explains a large part. Against RRTMG_SW with the star
      imposed per band (within 4.4 W m⁻² of the line-by-line values of Yang et al. 2016 at 250–340 K, 3400 K) the model's clear-sky
      albedo on the run's own day side is 0.040 against 0.041; (i) changes it by 0.0000, (ii) by −0.0013 (share 0.60, a deliberately large change); RRTMG puts more starlight above
      σ 0.5 (0.384 of the incident) than the model (0.354). No code written. The gap is cloud. Recorded besides: above 300 K the
      semi-gray scheme absorbs too much low down (320 K, 3400 K star: 80 W m⁻² at the surface against 137). **Open for the owner:**
      whether question 39 closes as sized, and whether the semi-gray fit is extended above 300 K (a refit, i.e. tuning on Earth columns).
    - **Owner (2026-12-15, decision on questions 39 and 42, ruling 1):** closed as sized: neither suspect; the gap is cloud. No code.
      Ruling 3: no change to the semi-gray scheme or its defaults above 300 K now, an offline proposal only; ruling 4: red-star
      cloud sized offline only, no cloud tuning.
42. **P7: the Linsenmeier obliquity-90° case leaves the dilute envelope** (2026-12-15; entry "Owner decision on questions 39 and 40", step 5).
    Reproduced: abort at day 1581.875. Not a defect: the summer pole reaches 327.5–328.1 K (paper ≈ 312–327 K) and its near-saturated
    surface air (RH 0.94) holds 0.1007 kg/kg, above the 0.1 of SPEC.md §9.4.4. Options, none taken: (a) record the case as outside the
    envelope and drop it from P7; (b) raise the envelope (a SPEC.md change); (c) run it at a lower instellation or a deeper slab as a
    labelled variant (a different experiment from the paper's). The polar summer being a degree too hot is scouting bias 15.
    - **Owner (2026-12-15, decision on questions 39 and 42, ruling 2):** option (a) in this form: recorded as **NOT MET** (leaves the
      dilute envelope at the summer pole, bias 15) and kept on the P7 list; the 0.1 kg/kg limit is not raised; no variant at another
      instellation or slab depth; a lower obliquity above the paper's critical one may be run as the obliquity benchmark if the paper
      reports one. Closed.
48. **The NCAR note for ruling 1**: the open CAM 3.0 note does not print the Slingo / Ebert & Curry shortwave coefficients;
    the CCM3 (NCAR/TN-420) and CAM 5 notes could not be fetched (bot check, HTTP 401). The constants were checked against both
    papers themselves (the owner's copies) and agree. Accept the papers as the check, or supply the note.
    - **Owner (2026-12-16, decision on questions 48–52, ruling 1):** closed: the two papers are the check.
49. **2600 K with star_bands** (ruling 2's check): aloft heating rms 10.96 W m⁻² against the rule's 10 (13.17 over 250–300 K);
    reflected 1.33, surface 3.58. Not refitted. Accept for the red-star cases, or extend the fit range to 2600 K?
    - **Owner (2026-12-16, ruling 2):** star_bands is used at 2600 K; the aloft row recorded **NOT MET** (10.96 against 10); no
      refit. Closed.
50. **The Sun under star_bands: blackbody against Kurucz** (step 3): the fit round failed (best Sun reflected 5.90 > 4.52).
    About 4 W m⁻² of the bias is the 5772 K blackbody weighting against RRTMG's Kurucz Sun. Option: weight the Sun by a tabulated
    solar spectrum (an input, not a fit), then refit once on the reference columns. Needs the owner.
    - **Owner (2026-12-16, ruling 3):** a star may be given a tabulated spectrum as an input; without one it stays a blackbody,
      bitwise; the Sun from a published, cited spectrum; pass rule with the table unchanged: reflected ≤ 4.52, surface and aloft
      ≤ 3.52 + 1.0 and 6.34 + 1.0. Built the same day (`[star] spectrum`, TSIS-1 HSRS); the rule failed on the surface row
      (4.55); follows in question 53. Closed.
55. **The P5 cost row with the shortwave keys** (entry 2026-12-16, questions 48–52, step 3). At T42, 8 threads, idle: keys off
    29.9 min per model year (row: ≤ 30), star_bands 40.3, cloud bands 35.3, both 56.8 before the waste removal (the idle benchmark after the waste removal is measured under question 56, step 7).
    The shortwave is linear in the solver bands (about 2 µs per band and column); what is left is the 22 bands themselves.
    Turning both keys on by default (part B) fails the cost row unless it is restated for them or the bands are cut (e.g. a
    star_bands table with fewer near-IR terms, which is a refit). Needs the owner before part B.
54. **P10 G1a row 11, after the fix round** (step 7, ruling 5; follows 52): the best cover-rule variant (accretion per plate
    cell, convergence from the local centres of each plate's owned cells) gives 26 of 665 cells over, worst 1.65× (was 42 /
    2.06×), the ridge stays at 0°, but **row 9 fails** (6 unowned cells at step 21, the rule rounds hit their cap). Kept as
    `docs/plans/q52-cover-rules-attempt.patch`, not merged; the present rules stay. Options: (a) another session on the
    variant, making row 9 hold (likely a round cap tied to the step's largest motion); (b) record row 11 NOT MET for G1a and
    move to G1b. Isostasy and sea level (row 2) were built the same session and pass.
53. **The Sun's spectrum: surface rms 4.55 against 4.52** (step 2, ruling 3). With TSIS-1 HSRS and the star_bands table unchanged
    the Sun's reflected rms falls 7.42 → 2.36 and aloft 6.34 → 3.81; surface rises 3.52 → 4.55 (limit 4.52; mean +3.25, the
    near-IR terms were fitted to the blackbody's band weights). Steps 4–6 stopped as ruled. Options: (a) accept the 0.03 and
    resume part A (both keys, the solar spectrum; 17 h of wall time measured); (b) one refit of the star_bands table with the
    Sun as its table (a fit on Earth columns, Earth targets), then the same rule; (c) part A without the spectrum (blackbody
    Sun), which the ruling did not ask for. **Recommendation: (a)** — the spectrum is the cited input, and the surface error is
    a property of the fitted table, which (b) would retune.
52. **P10 G1a row 11 (ridge age and depth) not met.** Owner (2026-12-16, decision on questions 48–52, ruling 5): correct the
    cover rules; row 11 and its tolerance stay. Done the same day: question 54.
    - **Owner (2026-12-16, decision on questions 53–55):** 53: the surface row recorded **NOT MET** (4.55 against 4.52), the limit
      stays. 54: row 11 recorded **NOT MET**, the patch kept, no more cover-rule work. 55: the slower model accepted; the cost row
      stays as written and is recorded **NOT MET** with the keys on. 52 follows 54. Closed.
80. **Viewer start page: which runs to list** (entry 2026-12-16, viewer repair): the main `out/` holds 1030 runs the explorer
    can show (149 more have nothing to show); most are short test and record runs. The page lists all, alphabetically, with a
    name filter. Keep that, or list only chosen folders (e.g. `out/p9/`) or the runs of at least a year first?
    - **Owner (2026-12-17, answer to the viewer checkpoint, item 5):** first a short recommended list from a committed file
      (`godot/recommended.json`), each entry saying which maps it lacks; everything else behind "All runs" and "All cases";
      names never cut off. Done in viewer part A (PR #56). Closed.
81. **The wind-driven ocean of `out/q38/t42/eq6` against observed currents** (entry 2026-12-17, viewer parts A–C, part C):
    western boundary currents about 30–60 times too slow and some 1300 km wide (Gulf Stream 3 cm/s, about 11 Sv at 29°N), the
    Antarctic Circumpolar Current at most 9.8 cm/s, and an eastward surface flow in the equatorial Atlantic under an eastward
    annual-mean wind stress (tauu +0.008 N/m² at 1.4°S 19.7°W). Shown as saved, not hidden. A physics item for P6b/P7, or
    accepted for a one-layer ocean at T42?
    - **Owner (2026-12-17, ruling 1 of the order "finish part C, then drawn detail"):** accepted as a limitation of a one-layer
      ocean at T42; no tuning. Open item: the eastward wind stress in the equatorial Atlantic is checked again with the final
      retuned Earth run. Closed.
102. **P10 plates: row 9 once plates join** (entry 2026-12-17, PR C). The two-round stop rule fired. Two pieces of one plate
    overlap up to 0.505 of a cell edge and growing (seed 11, 360 Myr). Options: (a) at a join, copy the joined piece onto its
    mate's grid once (one resampling per join, booked like a merge; no sutures as separate edges, the suture then recorded as a
    line of cells); (b) let plate-mates use the full rule with a fixed upper piece: the cut would bound their overlap as between plates
    (expected, not tested), but the suture creeps (measured: 1–2 cells in 25 steps before PR B's fix); (c) freeze sutures (round 1) and accept a crust cover of 0.988 instead
    of 0.99, a change of the test's limit, which needs you. Recommended: (a). PR D waits for this.
    **Owner ruling (2026-12-17):** none of the options; the first piece of a plate holds the suture, the later one
    takes its complement, gaps wider than half an edge are shared as at a ridge (commit fa02b3b, reviewed in PR C).
    No resampling, row 9 unchanged. Resolved.
101. **P10 row 2 on worlds with plateaus of equal height** (entry 2026-12-17, PR A). If old sea floor of one age covers more
    than 0.01 of the sphere, a sea level floods all of it or none: target 0.5 → 0.2996 (next reachable 0.5563) on the first G1a
    suite's set-up. The row is met (0.0996 / 0.3000 / 0.4999) where the sea-floor age varies with place. Accept that row 2 is
    checked on worlds without such plateaus (generated worlds get varying ages and thicknesses), or ask for a rule (for
    example, the nearest reachable fraction)?
    **Owner ruling (2026-12-17):** use the nearest reachable fraction and report target, result and reason; row 2
    keeps its tolerance and every generated world must meet it; the plateau test checks the nearest-value rule.
    Resolved.
82. **Drawn detail stopped in D2 on the 30 % rule** (entry 2026-12-17, drawn detail): before the last correction 7 % of
    the T42 cells with ≥ 1 mm/day carry more than 130 % of their rain (all too much, half next to a dry cell, up to 88 mm/day;
    5 % of their rain); rule 2 holds in 87–88 % of cells by the within-cell measure (the test asks 90 %). Options: (a) a
    second fix round on the rain factor (interpolate it in log space and let dry neighbours pull it down, or limit how far
    a cell's factor reaches into its neighbour), then measure again; (b) accept the last correction as it is, with its faint
    cell edges, and judge on the picture in D3; (c) change the rule's threshold (needs you). Recommended: (a), one round,
    stopping again if it fails.
    - **Owner (2026-12-17, order "rain fix, restart check, then D2 and D3", ruling 1):** the owner's fix (commit 66463a9,
      branch `fable-detail-rain`) is taken over: on the edge between two cells the rain factor is the smaller of the two,
      and cloud water is thicker where it rains; limits unchanged. Ruling 2: cells that rain without cloud in the model
      are drawn as rain without cloud. Closed.
83. **The T42 explorer restart and cloudless rain** (entry 2026-12-17, drawn detail, D1): the run continued from
    `out/p9/t42_explorer/restart` has 5 cells per hourly sample that rain without cloud on its first day, 57 on day 31,
    while the explorer year itself has 35–73 all year and 58 at its end. Something slow is not restored as it was (expected,
    not tested: a state the restart does not keep, or keeps from an older binary). No physics change was made; check the
    restart's completeness, or accept that a continued run needs a few weeks of spin-up?
    - **Checked (2026-12-17, owner order step 2):** 2 days in one run and 1 + 1 days through a restart, today's binary, T42
      explorer case: bitwise identical, cloud fields and all restart files included. The restart is complete; the likely cause
      is the physics changed on 2026-12-11 (fa6b91a) after the restart's state of 2026-12-07. Closed.
84. **D2: light rain at dry cells ends along the pattern, but some rain falls outside the drawn cloud** (entry 2026-12-17,
    drawn detail, D2 stopped again). With the edge rule, 1.45 % of the rain in cloudy cells falls where the drawn cover is
    below 0.01 (test limit 1 %; owner's fix alone 0.54 %); the light-rain edge measure falls from 1.55 to 1.12. Options:
    (a) one more round: let the cloud edge follow the same rule next to dry cells, so that cloud and rain end together
    (expected to bring the share under 1 %, not tested); (b) keep the owner's fix without the edge rule, open the D2 PR as it
    is and judge the edges in D3; (c) a looser limit for this test (needs you). Recommended: (a).
    - **Owner (2026-12-17, order "question 84 solved: finish D2, then D3", ruling 1):** none of (a)–(c): the owner's commit
      039438f is taken over (rain fades out where the drawn cover is below 5–20 % of the cell's largest cover; rain outside the
      cloud 1.45 % → 0.45 % in the test, at most 0.005 % on four T42 samples). The 1 % limit stays. Ruling 2: the few straight
      edges left in very light rain are accepted for now and judged in D3. Closed.
85. **D3: drawn detail costs about 10 ms per frame at full screen** (entry 2026-12-17, drawn detail, D3; the plan's limit
    is 10 ms). Intel UHD, map view, 1920 × 1002 window: 10.02 and 9.64 ms in two runs (globe 6.6–7.1 ms; 1600 × 900:
    5.5–6.6 ms). The shader evaluates ten
    octave copies of value noise (eight hashes each) per pixel per frame. Options: (a) draw the detail once per step
    into an equirectangular texture (the picture does not change between steps; expected well under 1 ms per frame and
    a few tens of ms per step change, not measured; the texture must be fine enough, about 8192 × 4096 for T42, for the
    0.02 agreement); (b) evaluate per pixel at half resolution; (c) a different limit (needs you). Recommended: (a).
    **Ruled (owner, 2026-12-17):** (a): draw once per "Now" step into a texture (4096 × 2048 to start with); the 10 ms
    limit stays. Done (entry 2026-12-17, "Questions 85 and 86 decided").
86. **D3: straight edges of drawn rain and cloud along the model cells** (entry 2026-12-17, drawn detail, D3). In the
    drawn rainfall map rain areas often end in straight lines along cell edges, next to dry cells and between a cell
    with much rain and one with very little: the rain factor of `smooth_min` ramps from one cell's value to the other's
    within the half cell next to the edge, so the class edges run along it (example: step 248, 38–48°N, 20–5°W). The
    drawn cloud ends straight where a cloudy cell meets a clear one (rule 6 cuts it at the edge). Owner to judge in D3;
    possible next steps: (a) let the pattern decide where rain ends between wet cells too (the edge rule with the ratio
    of the two cells' rain instead of wet or dry), and let the cloud recede before a clear cell; (b) accept.
    **Ruled (owner, 2026-12-17):** bent cell borders (the owner's prototype a4cdfa7, taken over); rules 1 and 6 hold over
    each cell's bent region (`docs/plans/fine-detail.md` §2, §7). Done (same entry).


103. **P10 plates: row 9's crust cover against the world grid** (entry 2026-12-17 (3), PR E1). Seed 103 of the suture
    test: the own-cell cover is 0.9888 at 450 Myr (limit 0.99), while holes and doubles on the world grid are 0.0037 and
    0.0036. The own-cell count is biased low at every edge (0.0135 in total at that step). Options: (a) measure the cover on
    the world grid (holes and doubles each below 1 %, and their difference), which is what row 9 states ("each world cell
    has exactly one owner"; the owned areas already sum to 4π to 1e-12); (b) keep the measure and look further for the cause
    of the bias (a renewal of ψ near edges might remove it, but moves sutures, against 5.1); (c) keep both and accept that
    seeds with long sutures fail. Recommended: (a). E2 (rifting, 5.8) waits for this, since its acceptance runs row 9.
    **Owner ruling (2026-12-17):** option (a), made stricter: row 9's whole-cell count is replaced by three checks at
    every checked step: the area inside the pieces' edge lines within 1 % of the sphere; world cells with no piece below
    1 %; world cells with more than one piece below 1 %, not cancelling the holes. Sutures are not recomputed. The cause
    (edges just outside nodes) was found on `fable-plates-cover` (8c7c70f). Done in PR E1: all plate tests pass;
    inside the lines 0.9978–1.0024, holes ≤ 0.0074, doubles ≤ 0.0084. Resolved.
87. **Intel GPU and CPU disagree by up to 0.2 in cover near the poles** (entry 2026-12-17, "Questions 85 and 86
    decided"). The texture against the CPU at its texel centres: under software GL (llvmpipe) all channels agree (cover
    max 0.0049, rain 0.0069, brightness 0.0011; 0 of 563 200 over 0.02); on the owner's Intel UHD the cover fails at 70
    texel centres (max 0.199 at 89.7°S), the rain at 21 (max 0.10, one at 1.3°S, 28.3°E) and the brightness at 2 (max
    0.023), nearly all within 1.3° of a pole; rms 0.0006. Not the cell borders (fixed by the cell map: round 1) and not the
    sine of large arguments in the unbending (range reduction: round 2, no change); the GPU is off by a steady amount over
    runs of neighbouring texels where the CPU's own values a hair away agree, so it is a precision loss in some step of
    the shader on Intel's hardware that is not yet found. Stopped here (two rounds; and "the 0.02 limit fails with the
    texture"). Options: (a) find the step (write intermediate values of the shader for the failing texels and compare
    them with the CPU's; perhaps half a day); (b) compute the texels within a few degrees of the poles on the CPU (about
    2 % of the texels: about 0.4 s per hour on 2 threads, not measured) and upload them; (c) accept with the numbers
    recorded. Recommended: (a), then (b) if the step cannot be made precise.
    **Ruled (owner, 2026-12-17):** use the shader's own sine and cosine (`det_sincos`, the advisor's 8f669de); the 0.02
    limit stays. Done (entry 2026-12-17, "Questions 87 and 88 solved"): sample 248 passes on the Intel GPU; samples 0 and
    496 fail at one texel each (question 89).
88. **Drawn rain keeps the cell totals only at the drawing's own points, not over the picture** (entry 2026-12-17,
    "Questions 85 and 86 decided"). Rule 1 (1e-6) is enforced at the 64 points per cell from which the factors are fitted.
    The texture and, before it, D3's per-pixel shader show the continuous drawing between them. Measured on a 0.1° grid
    (about 780 points per bent cell; T42 detail run, samples 0, 248, 496, 743): cover keeps the means (mean |error|
    0.002–0.004), rain does not: mean |error| 4–6 % of the mean rain; per cell (over 1 mm/day) median 3 %, 95th
    percentile 17–21 %, worst 130 %, 200 %, 30 861 % and 8 430 %. The worst cells are those where a large rain factor
    multiplies a pattern that peaks between the points (the drizzle term e^{3g}); they also give the heaviest drawn rain,
    2 084–27 838 mm/day on the 0.1° grid against 1 640–2 735 mm/day at the points (not capped, as ordered). Over 30 % in
    some cells: the plan's stop line. Options: (a) fit the factors on a finer set of points (sub 16 or 32: 4–16 times the
    CPU time per hour) so that the picture between points follows; (b) fit them on the texture itself (per hour, on the
    GPU: the texture's cell means, read back, then one correction pass); (c) make the pattern smoother at the finest
    octave so that points between the fitted ones cannot peak much higher; (d) accept with the numbers recorded.
    Recommended: measure (a) at sub 16 first (cheap), then decide.
    **Ruled (owner, 2026-12-17):** rule 1 holds over the picture; use `settle` (the advisor's f754995). Acceptance on the
    0.1° grid, four samples, cells over 1 mm/day: 95th percentile at most 5 %, no cell over 60 %; cover as it is; heaviest
    rain not capped. Done (same entry): 95th percentile 2.7–3.3 %, worst 10–20 %.
89. **Intel GPU: rain over 0.02 at one texel at samples 0 and 496** (entry 2026-12-17, "Questions 87 and 88 solved").
    0.0210 at 23.69°N, 152.45°E (GPU 1.296, CPU 1.338 mm/day) and 0.0205 at 89.69°S, 7.34°W (1.891 against 1.932);
    1 of 563 200 checked texels each; samples 248 and 743, and cover and brightness everywhere, pass. Not caused by
    `settle` (same texels without it: 0.0240, 0.0200). At both, the CPU's own values 1e-4° away differ from each other by
    up to 0.09 and 3.0 mm/day: steep places. A possible cause, not tested (stopped): in `det_locate` the cell is forced
    from the CPU's cell map but the place in the cell (px, py) is wrapped; a texel that f32 puts just across a border would
    take its `smooth_min` weights from the neighbour on the wrong side. Options: (a) clamp px and py towards the forced
    cell instead of wrapping and check the four samples again (one round); (b) a different limit for isolated texels
    (needs you). Recommended: (a).
    **Ruled (owner, 2026-12-17):** the 0.02 limit stays; a texel over it passes only if the GPU's value lies between the
    smallest and largest of the CPU's values at the texel and 1e-4° N, S, E and W; at most 5 such texels per sample, more
    is a failure; the check prints each; no clamping (option (a) was tested by the owner's advisor: no digit changes).
    Written in `docs/plans/fine-detail.md` §9. Done (entry 2026-12-17, "Questions 89 and 90 answered"): samples 0, 248,
    496 and 743 pass on the Intel GPU; one such texel in all (sample 0: GPU 0.6479 within the CPU's 0.6464–0.6916).
90. **A rain spot at the tip of the polar cells** (entry 2026-12-17, "Questions 87 and 88 solved"). At a pole all the
    polar cells meet; each has its own rain factor, fitted at points no nearer the pole than a quarter of the cell, while
    near the tip they all draw from the same small piece of the planet. A cell whose points saw little cloud gets a large
    factor, which multiplies the shared pattern at the tip: sample 496, a north polar cell, up to 47 mm/day at 0.3° from
    the pole against a cell mean of 0.9; half its rain in the eighth of the cell nearest the pole. `settle` keeps the cell
    mean right but not the shape. Not looked at by eye yet (step 6). It comes from the model grid (polar cells are
    wedges), not from a rule that depends on latitude. Options: (a) fit the factors in `draw` on points even in latitude
    weighted by area too (as `settle` integrates), so the tip is seen when the factor is set; (b) accept. Recommended:
    look at it first, then (a).
    **Ruled (owner, 2026-12-17):** take over the advisor's 693944e after review: at a pole `smooth_min` uses the mean of the
    whole polar row (cells with `EMPTY_K` left out), CPU and shader, never more than a cell's own value; record test
    `polar_rain`. Done (entry 2026-12-17, "Questions 89 and 90 answered"): taken over; rain within 0.5° of the pole 1.17
    times the row mean (was 1.39), at most 28 mm/day (was 47; advisor's numbers); the poles by eye at samples 496 and 620
    in `docs/figures/fine_detail/d3_poles.jpg`.
108. **Drawn cover against the Cloud cover map: `clt_now` or `clt`** (entry 2026-12-17, "Questions 89 and 90 answered",
    code review). The drawing averages per cell to `clt_now`, the cover of the step's own clouds (chosen in D1: with the
    radiation's `clt`, one step older, about 5 % of raining cell-samples had no cloud). The Cloud cover map, the planet's
    smooth view and a clicked place show `clt`. Where the clouds moved in one step the drawn cell and the smooth cell
    differ (e.g. 70 % against 40 %). The caption now names both. Options: (a) keep, as captioned; (b) show `clt_now` at
    Now in the map and the clicked values too, where the run has it (the climate scales keep `clt`); (c) draw with `clt`
    (rain without cloud comes back in those cells). Recommended: (b).
    **Ruled (owner, 2026-12-17):** option (b): at "Now" the cloud map, the smooth planet and clicked values show
    `clt_now` where the run has it, else `clt`, and the caption says which; written in `docs/plans/fine-detail.md` §10.
    Done (entry 2026-12-17, "#73 accepted as still pictures"): `Explorer::cover_var`, checked in `ui_check`.

104. **P10 plates: 5.6's own rifting cannot keep the plates** (entry 2026-12-17 (4), PR E2). With rest 150 Myr and wait 100
    Myr (both assumptions), the largest plate joins about every 40 Myr and never rests long enough: every split of seed 201
    and of worlds 1–3 is made to keep five plates, most at the step of a join; with that rule off, plates fall to 1–2. Options:
    (a) keep it so: the splits for the number now follow sutures (11–24 of 14–29 per world) and are the main rifting; (b) count
    the rest only from joins that add more than a fifth of the plate's continental area; (c) another rule you give. No
    tuning was done.
    **Owner ruling (2026-12-17):** option (a): the splits that keep five plates are the main rifting; written in design
    5.6a as a known simplification (the moment of a split follows joins elsewhere, not the age of the supercontinent).
    5.6's draw stays in the code; no new rule, no tuning. Resolved.

105. **P10 plates: a node at the ψ cap beside its own edge** (entry 2026-12-17 (4)). Seed 301 of the acceptance: overlap
    0.716 edges at 562.5 Myr. Proposed fix: a node next to a sign change of its own ψ is never out of the rule's reach
    (`others` computes for it), and the renewal does not keep a value beside the line larger than one cell edge. It touches
    the edge rule of G1a (rows 9, 11), so I did not make it. The acceptance ran only seed 301 (failed); seeds 302–310 not run.
    **Owner ruling (2026-12-17):** the owner's fix (`a6ef86b`, branch `fable-plates-stuck`) is taken over: the rule
    skips a cell only if its neighbours are at the same cap; the renewal keeps no value above one cell edge beside the
    line. Rows 9 and 11 and their limits unchanged. Test `stuck_cell_is_repaired`. Resolved.
106. **P10 F1: the share of eroded crust kept at margins, f_margin: the papers disagree by more than 2×** (entry 2026-12-17
    (6), design 5.5a). Clift et al. 2009 (closed global budget): 0.08–0.17 of the river export, 0.05–0.10 of the decay
    (export + delamination); Clift & Vannucchi 2004: 7–37 % of trench sediment accreted, 83 % subducted at accretionary
    margins; Stern & Scholl 2010: accretionary bodies keep ≈ 70 % of all sediment entering subduction zones. The arc yield
    agrees (0.59–1.19 km, proposed 0.9). Options: (a) Clift 2009's budget, f = 0.10 of the decay (my recommendation:
    the only closed global budget, and the one the arc yield balances against); (b) Stern & Scholl's 0.7; (c) build with
    (a) and report (b) as a sensitivity run. Expected with (a), from the prototype's shares: volume ≈ 0.6 of the start,
    area likely below 0.33 (the second stop rule).
    **Owner ruling (2026-12-17, "Correction to the crust budget order"):** the share is Clift's, about a tenth (river
    export 1.8 km³/a, 1.65 subducted: f = 0.083); the yield is Table 1's (net 847 m used, gross 1308 m a sensitivity run);
    chosen from the papers, never to reach an area. Built in PR F1. Resolved.

107. **P10 F1: plate activity, half of Bird's new sea floor** (entry 2026-12-17 (7), step 10). The model makes 1.57–1.91
    km²/a against Bird's 3.41; ridge length is Earth's, the opening speed 0.5–0.8 of Bird's 46.6 mm/a, and only 5 plates.
    Measured: min_plates 7–8 give +15 to +46 % sea floor, arcs +24 to +54 %, area −0.05 to +0.02; faster speeds alone
    nothing. Proposal (resting on Bird 2003): (a) **the smallest number of plates from Bird's plate areas**: as many plates
    as Bird's largest plates that cover a stated share of the surface (expected 7–8; needs Bird's Table 1 areas, so **the
    PDF, please**: Wiley and peterbird.name refuse the download); (b) then, if sea floor stays short, find why the opening
    speed at ridges stays below Bird's while the plate speeds are his (a check of the net-rotation removal and of the speed
    after joins), before any change to speeds; (c) or keep 5 and record the half. Not adopted; hotspots (5.7) wait for the
    answer.
    **Owner ruling (2026-12-17, "Question 107 answered"):** (1) a world keeps its water, set at the start; row 2 on the
    start, the end's water = the start's to 1e-9; (2) min_plates 7, Bird's plates > 1 sr; (3) joins keep the clock, splits
    start one; (4) turned cells keep no ocean crust, no partial pit; (5) stretching at opening coasts (sourced width, else
    300 km as assumption) and accretion of sunk arcs, share 0.88; (6) no parameter chosen to reach an area; (7) hotspots
    with sourced rates, plateau crust accreted only with a sourced share. Built in #80, #81 and PR 3 (entry 2026-12-18).
    Resolved.

110. **P10: width of stretched margins** (entry 2026-12-18, PR 2). Ruling 5 asks for a published width or stretching
    factor. Built: 100 km, half the mean of Clift et al. 2009's continent–ocean transitions (50 km volcanic, 150 km
    non-volcanic, p. 88); the review doubts a transition is the width of stretched crust. It makes 0.05–0.07 km²/a against
    Bird's 0.36 (one cell row at level 5). Options: (a) keep 100 km; (b) the fallback 300 km as an assumption; (c) a paper
    with rifted-margin widths or β (none in `out/papers`), e.g. a compilation of margin widths; send the PDF.
    **Owner ruling (2026-12-18, "#80, #81, #83 merged"):** keep 100 km, marked as an assumption, with the DOIs of papers on
    rifted-margin widths that would settle it (Brune et al. 2014, doi:10.1038/ncomms5014; Péron-Pinvidic et al. 2013,
    doi:10.1016/j.marpetgeo.2013.02.002); Bird's 0.36 km²/a also counts rifts inside continents, which the model does not
    have (design 5.6). Done on branch `p10-start` (entry 2026-12-18 (2)). Resolved.

109. **P10: a sourced start, and the default length** (entry 2026-12-18, step 4). With Earth's water land stands ≈ 2 km
    high already at 250 Myr. Diagnosis: the extra water is in deep, old basins (start mean age 86 Myr, later 171–218;
    Earth ≈ 60), not on drowned margins; the start has no thin margin band (continents a cliff, 37–45 km). Proposal:
    (a) an outer band of extended crust 30.5 km thick (Christensen & Mooney 1995, Table 3) over (0.41 − 0.29)/0.41 of
    the continental area (Cogley 1984: 41 % with submerged margins, 29 % land); (b) a start sea-floor age distribution
    like Earth's (needs a source, e.g. Müller et al. 2008, doi:10.1029/2007GC001743); (c) a default history of 250 Myr
    (area 0.38, median land 1.0 km) instead of 1 Gyr (0.29, 1.5 km), 1 Gyr kept as a setting. Not built.
    **Owner ruling (2026-12-18, "#80, #81, #83 merged"):** (a) yes, an outer band of extended crust if a paper gives the
    extended share (Christensen & Mooney 1995: 9 % of continental area, 30.5 ± 5.3 km); (b) yes, Earth's sea-floor age
    distribution, sourced (Müller et al. 2008's age grid); (c) default history 500 Myr, 1 Gyr a setting, acceptance on
    the default, one 1 Gyr record of three seeds kept. Built on branch `p10-start` (entry 2026-12-18 (2)). Resolved.
113. **P10: thin unfinished cells hold plate edges (row 9)** (entry 2026-12-18 (2), STOP). A margin cell begun by a
    deposit and never finished (2.6–5.3 km of "continental" crust, rest ≈ 28–30 km) at a plate's edge held an overlap of
    0.513 / 0.591 edge over another plate (`cover_wandering_plates` seed 15 in fix round 1; acceptance seed 305 at 462.5
    Myr in round 2). Fewer such cells (step 4's fix) did not remove them. Options: (a) an unfinished cell counts as sea
    floor for the edge rules and the elevation until it is full (its crust kept apart, like plume crust); (b) deposits
    smaller than a cell kept on the piece as a pending volume until a whole cell can be made (no unfinished cells; a new
    ledger in row 10); (c) find first why a thin continental cell stops the edge rule (one more diagnosis, no change).
    Recommended: (c), then (a). **Owner, 2026-12-18: (b)**: a deposit too small for a whole cell is held as a pending
    volume on its plate and coast, a row of the budget; a cell is sea floor or continental, never in between; the same
    rule for any other process that makes half-made cells; no further diagnosis. Built on branch `p10-start` (entry
    2026-12-18 (3)). Resolved.
112. **P10: the extended band and the pit check** (entry 2026-12-18 (2)). Band cells (30.5 ± 5.3 km) enclosed by
    collision crust at h_ref (≈ 40 km) stand 1.6–2.2 km below all neighbours and count as pits: seed 303 has 12 of 3459
    (limit 0.2 %, 6.9), 10 of them band cells; worlds 1–10 have 1–6. Options: (a) the pit check leaves out crust at its
    own start thickness (start crust is not an artefact); (b) collision overflow fills enclosed thinner cells to h_ref
    first (a new rule, no source); (c) the band without thickness variation (30.5 km; still 1.6 km below 40.4 km, so not
    enough alone). Needs the owner (the check is the owner's). **Owner, 2026-12-18: (b)**: sediment fills enclosed low
    cells first, as basins inside continents do; the pit check, its tolerance and the plate-cover limit unchanged. Built
    on branch `p10-start` (entry 2026-12-18 (3)). Resolved.
114. **Invented storms: the design's inputs** (entry 2026-12-18, `docs/plans/fine-detail.md` §12.6). Before building:
    (a) the go, and whether the switch is off by default; (b) Ck/CD (0.7, Komacek) and CD, W_cool (Lu & Chavas 2022) or
    the model's own radiative cooling; (c) Earth's genesis thresholds as fixed numbers on every planet, or relative to f;
    (d) the size prefactor c in r0 = c V_p/f, to be measured once on the Earth run against r0 ≈ 423 km; (e) PI from
    5-daily profiles, or T and q at 600 hPa added to the weather stream; (f) the marked assumptions (times, inflow angle,
    eye); (g) paywalled papers: Chavas, Lin & Emanuel 2015, Chavas & Emanuel 2014, Tang & Emanuel 2012, Hoogewind 2020.
    **Owner ruling (2026-12-18, "Storms: go (question 114)"):** (1) go; the switch on by default inside Drawn detail, never
    in Smooth; (2) Ck/CD = 0.7 for every planet, an assumption; (3) the genesis thresholds as physical or dimensionless
    quantities, as Komacek et al. 2020 and Garcia et al. 2024 apply them, no rescaling, no latitude; (4) size from the
    Chavas papers if they give it, else one calibration on Earth; (5) PI and ventilation from the 5-daily profiles; (6)
    the open assumptions proposed and marked with a DOI; (7) idle read-ahead. Built on branch `storms` (entry
    2026-12-18): size from Chavas & Reed 2019, no calibration. Resolved.
135. **P10: held crust pools per piece, not per plate** (entry 2026-12-18 (6)). Ruling 1 of the "#89 merged" order
    pools per plate and per continuous coast. Each piece keeps its own cells, so a coast that runs across two pieces of
    one plate is two pools, each making its own cells. Options: (a) keep pools per piece (as built; the pieces of a plate
    move together, and the held volume is below 0.5 % of the start in all but one run); (b) pool across the pieces of a
    plate in world coordinates (a coastline found over the cells the plate owns in the world). Proposal: (a). Numbered 127 at first;
    renumbered by the owner. **Owner, 2026-12-18 ("Ruling: seed 310, option (b)"):** pools per piece accepted; leftover
    collision crust at margin thickness accepted (row 2 passes on all seeds). Resolved.

117. **Invented storms: tracks cut short** (entry "2026-12-18 — Storm statistics against Earth";
    `docs/storm-statistics.md`, item 1). Storm lifetimes have a median of 12 h at ≥ 34 kt (observed 102 h). Each track
    waits 24 h for genesis, then ends a median 24 h later, 77 of 83 over open sea. 31 of 83 are followed within 12 h
    by a new track within 700 km, which then waits 24 h again. The hourly month shows the same (median 14 h, 4 of 11
    cut), so the 6-hourly sampling is not the cause. At its last point the model vortex is still near its peak (wind
    10.6 against 12.8 m/s, 2 hPa above its lowest pressure): it drops out of the detection (depth ≥ 200 Pa below the
    7 × 7 mean, warm core ≥ 0.5 K, both assumptions) or of the continuation reach, rather than dying. Options: (a) leave
    it (recorded); (b) first a diagnostic: for each ended track, which test the nearest candidate failed (no rule
    change); (c) then a weaker test to continue a track than to start one, as published trackers do (a paper to fetch
    first); (d) a cut track that restarts within 12 h and 700 km keeps its genesis. Expected for (c) or (d): longer
    lifetimes and fewer, longer storms. If the 31 cuts each join one storm, the year has 52–60 storms (below every
    observed year 1991–2020, 71–104). Not tested.
    **Owner, 2026-12-18:** (b) the diagnostic first, then the tracking by published practice: (a) a lower threshold to
    continue than to start, (b) a track that resumes within a stated distance and time is the same storm, no second
    genesis wait; thresholds from the literature or marked. Then ("three answers"): identity and drawing separate, drawn
    only while warm-cored with a smooth fade; statistics count the drawn part. Built on branch `storm-tracking` (entry
    "2026-12-18 — Questions 116 and 117 ruled"). Resolved.
116. **Invented storms: outer size is the Chavas & Reed bound, not a typical size** (entry "2026-12-18 — Storm
    statistics against Earth"; `docs/storm-statistics.md`, item 2). At 87 % of the drawn points r0 = min(PI/|f|,
    (π/2)√(U_β/β)) exactly (Chavas & Reed 2019, eq. 12), at 81 % the Rhines term: median r0 1056 km. Observed sizes:
    median r0 423 km (Chavas & Emanuel 2010), IBTrACS ROCI median 333 km. Through gradient-wind balance from r0 the
    pressure is too deep: median 943 hPa (observed 979), 876 hPa at 45–70 m/s, lowest 820 hPa, 9 of 83 storms below
    Earth's lowest observed 870 hPa, shown on the maps. Chavas & Reed (2019, read) say outer size "qualitatively
    follows" the smaller scale, compared with the zonal-median r2 of their CAM5 storms, not with observed sizes. So
    ruling 4's "if they give the scaling, use it" was applied to a scaling whose magnitude the paper does not claim.
    Options: (a) leave it (recorded); (b) keep the scaling and calibrate its prefactor once on Earth (median r0
    423 km), logged as a viewer constant in `docs/tuning.md` and never touched for another planet (ruling 4's
    fallback); (c) take the size from another paper that gives magnitudes (a fetch first). Expected for (b): a factor
    of about 0.4, pressures near the observed (not tested). Needs the owner.
    **Owner, 2026-12-18:** (b), calibrated once on Earth to 423 km; then replaced ("Size on r12"): the factor calibrated
    on the measured median r12, 197 km, because the r0 of Chavas & Emanuel is derived with their own outer-model
    constants. `SIZE_FACTOR` 0.69 (`docs/tuning.md`). Built on branch `storm-tracking`. Resolved; the pressures that
    remain too low are question 133.

131. **P10 G3b: an ice-age Earth needs ice sheets** (entry 2026-12-18 (5), PR 2). The example `earth_sl120` lowers the
    sea by 120 m but keeps today's ice; an LGM world would also need the Laurentide and Fennoscandian ice heights
    (and the albedo of land ice, which the model takes from snow). Options: (a) leave it, the example shows coasts only;
    (b) fetch a published LGM topography (for example ICE-6G_C, Peltier et al. 2015, cited from memory; licence and access to
    check first) as a palaeogeography base through `tools/fetch_reference.py`; (c) a `raise` edit (land in a region raised
    by a given height, faded out) so a user can add ice domes by hand. Needs the owner; nothing built.
    **Owner, 2026-12-18 ("Checkpoint answered: go for PR 3"):** numbered 118 at first, which was taken; renumbered 128, which Opus 6 holds; the owner renumbered it 131 (2026-12-18).
    Leave the −120 m world with today's ice, named and described as "sea level only, not an ice-age world" (settings
    file and `world.json`); a published ice-age topography is a palaeogeography file a user supplies; no hand-raise
    edit. Closed (done on branch `p10-g3b-paint`, entry 2026-12-18 (6)).
134. **Invented storms: how strong a storm gets (proposal from Emanuel 2000)** (entry "2026-12-18 — Questions 116 and 117
    ruled"; owner's ruling 4 of "three answers": not changed yet). Emanuel (2000, MWR 128, 1139, read): for hurricanes
    not limited by falling potential intensity, the lifetime maximum wind divided by PI has a nearly linear CDF, so any
    value up to about 0.9 is about equally likely (the intercept near 0.9 he reads as PI about 10 % too high); storms
    of tropical-storm strength have a CDF about twice as steep; hurricanes are about 40 % of his storms. Mean
    intensification about 12 m/s per day, decay about 8 m/s per day, with a sharp peak. The model (Earth year, 92
    storms; PI the 5-daily unventilated PI at the point of the lifetime maximum): lifetime maximum / PI 0.38 / 0.50 /
    0.68 / 0.78 / 0.81 (10/25/50/75/90th percentile), 47 of 92 between 0.6 and 0.8, none above 0.9; 78 % reach 33 m/s
    (IBTrACS 1991–2020: 54 %). The cause is the rule: Vm relaxes towards 0.85 × the ventilated PI with an e-folding
    time of 1 day (Hoogewind et al. 2020), which spins a storm up at about 35 m/s per day and holds it at a plateau.
    Options: (a) leave it (recorded); (b) Emanuel's rates in place of the e-folding: towards 0.85 × the ventilated PI
    at 12 m/s per day, and down at 8 m/s per day once the ventilated PI or the sea no longer supports it, so short
    lives give weaker storms without a statistic being matched; (c) as (b), and each storm's peak a fraction of the
    ventilated PI drawn evenly from 0 to 0.9 (from its track id, so the same on every run): this reproduces Emanuel's
    CDF by construction, so the strength record would no longer test anything. Both rates and the CDF come from North
    Atlantic and West Pacific storms normalised by PI; on another planet they would be the same assumption. I propose
    (b). Not built; nothing tested. **Owner, 2026-12-18 (storm checkpoint, ruling 3):** (b), not (c); the two rates are
    observed on Earth's oceans and an assumption elsewhere (say so in the code and the record, with what would settle
    it); log in `docs/tuning.md`; the strength statistics stay a record. Built 2026-12-18 on branch `storm-rmax` (entry 2026-12-18 (2)); land 20 m/s per day (Emanuel 2000, p. 1148; owner, step-2 ruling 4). Resolved.

## Closed until 2026-12-31

Moved unchanged from `docs/progress.md` on 2026-12-31 (its lines in commit a141e8d: 14982–14982, 14983–14984, 14989–14997, 15010–15019, 15030–15031, 15036–15038, 15039–15039, 15040–15040, 15041–15041, 15042–15042, 15043–15043, 15044–15049, 15050–15052, 15056–15056, 15057–15057, 15058–15058, 15059–15060, 15061–15061, 15062–15063, 15064–15074, 15075–15075, 15076–15076, 15078–15078, 15090–15090, 15093–15096, 15097–15101, 15102–15109, 15110–15121, 15122–15133, 15134–15138, 15151–15153, 15154–15167, 15168–15182, 15196–15201, 15202–15206, 15207–15218, 15219–15228, 15235–15249, 15250–15265, 15299–15313, 15314–15337, 15338–15346, 15347–15363, 15364–15376, 15377–15386, 15387–15396, 15397–15405, 15406–15419, 15425–15438, 15439–15481, 15482–15496, 15497–15506, 15507–15536, 15537–15545, 15546–15566, 15567–15584, 15585–15600, 15613–15622, 15645–15676, 15677–15698, 15699–15702, 15708–15712, 15713–15728, 15729–15735, 15736–15756, 15757–15763, 15770–15805, 15806–15827, 15828–15832, 15833–15853, 15854–15858, 15859–15865, 15866–15869, 15870–15872, 15873–15876, 15877–15884, 15885–15888, 15889–15893, 15972–15978), in the order they stood there.
Links count from the folder `docs/`, as in the file the text comes from.

294. **What is "the strength of the trigger as in the source" inside our convection, and is it still wanted?** (`docs/plans/convection-trigger.md`; entries "2026-12-25 (convection-trigger)".) **Decided 2026-12-25 by the advisor in the owner's place: the repair is NOT built, no form R1 to R3, no rule.** Reason: in the cloudy column the upper layer closes the trigger, and for that layer the source has an on/off too. **Read since (section 7, no switch proposed):** with the trigger off the cloudy column loses 105 W/m² of sunlight, and the convective cloud carries all of it; without that cloud nothing is lost (+9). Two published candidates are listed with their risks: a cover linear in the strength of convection (GA8), a slower boundary layer in convection (Betts & Miller 1993). **Decided 2026-12-25 (advisor in the owner's place): no repair now, neither of the two; "showers and convective cloud" goes to the owner with the tuning decision.** **Size on the globe (section 8, 60 days without the trigger):** convective cloud takes −14 W/m² of sunlight, the other clouds give +14 to +16 back; net −0.9 ± 1.4 and −0.5 ± 0.8 at 15 and 7.5 min, within chance. Convective rain 0.5 → 2.1 mm/day. Showers become hours long but still shorten with the time step.

293. **Did a shared build folder give a wrong program anywhere?** (coordinator; entries "2026-12-24 (bitwise-repeat, 2)", "(run-folder-guard)", "(moisture-budget-continue)".) No, in none of the 169 saved ones; `scripts/regress` repaired. **Closed 2026-12-24:** a restart into a folder that already goes past it is refused, and the moisture budget is continued.

288. **The model's air has 1 % less mass than the Earth's: mean surface pressure 975 hPa, ERA5 986** (open; found in question 284, 2026-12-24; nothing changed).
     **Decided 2026-12-24 (owner, through the advisor; entry (52)): (a), correct the description in SPEC.md, no number changed; own PR, merged after the owner's yes to the merger session.** The pressure itself goes on the list for the tuning.
     - *Where the 25 hPa go:* yes, `surface_pressure` is put at height zero and the mountains take air away. `primitive/setup.rs` starts with p_s = p₀ · exp(−gz/(R · 288 K)) and holds that mass for the whole run (`fix_mass`). With the model's own relief (mean height 235 m) the formula gives 974.548 hPa; the saved mean is 974.548. All of it is explained.
     - *Is it said anywhere?* Only in a comment in the code ("hydrostatic initial surface pressure over the mountains"), since 2026-11-04. SPEC.md §9 says "global-mean **dry** surface pressure", and no word was found in SPEC.md, `docs/design-decisions.md` or the progress files. The value is neither: with mountains it is the pressure at height zero, and the mass held fixed contains the vapour (2.3 hPa).
     - *Kind:* the formula is intended, its meaning is documented wrongly: **a slip in the description, and a limitation for Earth.** Besides, 1000 hPa is a round number: to reach ERA5's 986 with this formula, Earth's cases would need about 1011 hPa.
     - *Other planets:* without relief nothing changes (aquaplanets, flat land). With relief the loss is a fixed share, whatever the pressure: 2.5 % for Earth's relief, so 250 hPa at 10 bar. It grows with height, gravity and heavy or cold gas. By the formula, with 288 K: 1 km mean height takes about 11 % in Earth's air, 17 % in pure CO₂; 2 km about 21 and 30 %. It also depends on where the height map puts its zero. The 288 K are fixed, so on a hot or cold planet the share itself is off and the start is out of balance. Checks and warnings (0.1–10 bar) use the key, not the true mean.
     - *Effect on Earth now:* small and everywhere: 1 % less air and CO₂ above the ground, about 1 % higher saturation humidity over the sea. Not measured in a run.
     - *Choices, for later:* (a) correct the description only; (b) make the key the true mean, as SPEC.md says (every case with mountains changes; Earth would then need 985 hPa); (c) keep the meaning and give Earth 1011 hPa. (b) and (c) change the frozen Earth. *Recommended: (a) soon, with the owner's word because it is SPEC.md; (b) or (c) only together with the retuning.*

**Cloud-water limit, blind proposal (2026-12-24, `cloud-water-limit`; plan `docs/plans/cloud-water-limit.md`):**
- **259. Adopt E4n as the cloud-water limit?** The old E4 would stay in `docs/tuning.md` for the record.
  *Recommended: yes, before anything is read again.* **Coordinator, 2026-12-24: yes, frozen;
  `docs/tuning.md` changes only by the owner.** Whether #65 is judged once more is a separate question.
- **260. Accept wide bounds over rainy sea and for ice?** The satellites cannot do better there. The other choice is to
  leave both out; then too much ice or too much water in tropical rain clouds would go unseen. *Recommended: accept.*
  **Coordinator, 2026-12-24: accepted.**
- **261. Fetch the published microwave climatology (MAC-LWP) as well?** It needs a free NASA account, which only the owner
  can open. Its source data and correction are already used. *Recommended: no.* **Coordinator, 2026-12-24: no.**

247. **The form and its pass rule** (for the coordinator; entry "2026-12-24 (sea-heat-roughness)"). Is the smooth-surface form accepted, and the rule of `docs/plans/sea-heat-roughness.md` section 4? *Recommended:* yes. To decide with open eyes: a limit of 5 % on every single wind would be missed at 3 m/s (−5.1 %), so the rule uses the paper's own statistic (rms); this was known when it was written.
     **Ruled 2026-12-24 (coordinator): form and rule accepted and frozen**, without a planet key for the viscosity; the error in CO₂ (1.5 % of C_H) and H₂ (5 %) is a limit of the option.

250. **Does the miss of B6 count?** (for the owner; entry "2026-12-24 (sea-heat-roughness-2)".) The smoothness test of the new sea rule gave 0.604 against a limit of 0.6. The rule had not said which step to use; today's law gives the same number at the same place, and with finer steps both come to 0.50. **Coordinator, 2026-12-24:** recorded as missed, not turned into a pass afterwards.
     **Decided 2026-12-24 (owner): it does not block the sea repair, if the remaining tests pass.** The limit stays as written, the result stays a miss. Reasons: the present law gives the same number at the same place; with finer steps 0.50; the rule did not fix the step.

279. **Smooth snow: the key** `[boundary_layer] snow_roughness = "land" | "smooth"` and the map `[surface.land] forest`. (coordinator; entry "2026-12-24 (snow-smooth-option)", as 280–283)

280. **Smooth snow: how a partly covered cell is mixed.** Proposed: logarithms, by the albedo's snow cover. Other ways: mean of the coefficients (up to 20 % more exchange at half cover); burial by depth (acts far less).

281. **Smooth snow: a planet with neither vegetation nor a map has no trees.** Proposed, with a line in the log; Earth cases must name the map.

282. **Smooth snow: the forest map.** Proposed: only the recipe and the source line in the public repository, although CC BY 4.0 would allow the map.

283. **Smooth snow: polar stations as a reading beside the Earth year, not in the pass rule.** To fetch: PROMICE / GC-Net, Summit (licence to be looked up). Summit warns that the option may take away too much heat.

275. **Snow on land has the land's roughness of 0.1 m, SPEC.md §9.4.2 says 1 mm.** (for the owner; entry "2026-12-24 (snow-roughness)".) A gap since P2, not a decision. Minor for the known errors (at most 7 % of the winter heat
     error north of 50° N, 5 % of the warm nights with option (b)), large on the ice sheets (about 15 W m⁻², snow 3–4 K colder, air held).
     - (a) leave it, and record it as a known departure from the plan;
     - (b) **recommended, not urgent:** an option, off by default, that makes ice sheets and open snow 1 mm and leaves forest as it is; a step of its own on the ladder, after the present ones. It needs to know where forest is: from the
       vegetation scheme or a map, never from an Earth-only rule. SPEC.md's line would then say "snow on ground without trees above it";
     - (c) all snow 1 mm, as the words read: not advised, wrong under trees.

233. **Which short runs of the night measurement are still wanted?** (for the coordinator; entry "2026-12-23 (14)".) R1 (GABLS1) cannot be run with existing keys: may a key that prescribes a falling ground temperature in the single-column mode be added, off by default, although it is more than output?
     **Ruled 2026-12-23 (coordinator): R2 and R3 yes, R1 and R4 no** (entry "2026-12-23 (15)"). **Both run on 2026-12-24:** R3 undecided (R 0.59 [0.21, 0.97] on the night side), entry "2026-12-24".
     R2 and R3 are ready to be written and take under 2 hours. R4 (Earth, hourly lowest level) also looks at the day, outside the order. Proposed: R2 and R3, not R1; R4 only if the day is to be looked at.

255. **May the BOMEX column be driven by a small program of its own?** (for the coordinator; entry "2026-12-24 (sea-air-dryness)".) `crates/toyclim-core/examples/bomex.rs` would set the profile and add the printed forcing between the steps of the unchanged column. No key, no change of the model. The other ways are new keys for the single-column mode, or no column test. **Proposed: yes, the program.** **Ruled 2026-12-24 (coordinator): yes; no change of the library.**

256. **The storm tracks have no column case** (for the coordinator; same entry). BOMEX speaks for the trades only. **Proposed: accept that the finding for the storm tracks rests on the profiles alone and is called "supported", not "shown".** **Ruled 2026-12-24 (coordinator): yes, "supported by A only".**

257. **Should the column also be run with other values of the mixing's critical Richardson number (existing key), if B says "too deep"?** (for the coordinator; same entry.) It would show whether the depth is the lever, and it would also be the first step of choosing a constant by its effect. **Proposed: no, not in this check.** **Ruled 2026-12-24 (coordinator): no.**

266. **May the record of question 263 be reworded?** (for the coordinator; entry "2026-12-24 (cloud-brightness)".) It says today's clouds have the right shortwave effect with too little water. Read by region: right only at 40–60°, about 41 % too dim in the scored sea at 15–40° S, and too bright in the rainy tropics. **Proposed: add this to the known limitations, together with the fixed droplet radius of 10 µm; no change of the model.**

238. **For the owner: the ocean's roughness for heat** (entry "2026-12-24 (20)", A). The model uses the roughness of the waves for heat and vapour too (SPEC.md §9.4.2, not a coding error). Two published formulas on the same air give 3.6–5.7 W m⁻² more sensible heat over the sea. Options: **(a)** leave it, record it as a known limitation; **(b)** a separate roughness for heat and vapour behind a key, off by default, single-column tests, then one Earth year beside the gate; **(c)** the same as part of the next tuning. My recommendation: (b), since the size measured offline is an upper estimate.

239. **For the owner: wet land evaporates like open water** (entry "2026-12-24 (20)", C). Manabe's bucket is built as published; it has no resistance of plants or soil. Evaporative fraction 0.76 against 0.44, and 80 % of the excess is not from the rain. Options: **(a)** leave it; **(b)** first separate, from a run with hourly land output, the missing resistance from the warm air that feeds it; **(c)** a published surface resistance behind a key. My recommendation: (b) before (c).

240. **Other tools that turn model time into a local hour with days of 86 400 s: repair them?** (for the coordinator; entry "2026-12-23 (14)", correction of 2026-12-24.) The sun slips by 1.37 s per model day: 0.8–1.0 h in year 7, 1.0–1.3 h in years 8 and 9 (less than 1 h in runs shorter than 7 years).
    | place | published number that depends on it | likely size |
    |---|---|---|
    | `tools/dtr_causes.py:131` (local days), `:140` (night 0–5 h, midday 11–15 h) | entry "2026-12-21 — DTR" | tried on the gate year: range error −3.08 → −3.03 K, maximum −2.17 → −2.18, minimum +0.90 → +0.84, day's share 0.71 → 0.72, skin − 2 m at midday 2.34 → 2.43; at one station at most 0.11 K |
    | `tools/dtr_causes.py:238` (which stations have night at 00 UTC) | same entry, "16 stations" and their inversion | stations near the ends of 23–5 h may change; not computed |
    | `tools/step9_stations.py:264` (used at `:382`) | P8 step 9: diurnal range and its pass counts | up to 0.11 K per station in the annual mean; a station close to the limit could change; not computed |
    | `tools/q194_sampling.py:166`, `tools/rain_evap_climate.py:94` | question 194; station tables of the rain-evaporation runs | the same 0.1 K; both sides of a comparison are shifted alike |
    | `tools/dry_rain.py:348–353` (rain by local hour) | entry with "largest at 2 h local … 19 h" | these hours are about 1 h too late; amounts unchanged |
    | `tools/scorecard.py:429` (days cut at 00 UTC, no local hour) | diurnal range Sahara and tropical Pacific | the slip only moves the cut by about 1 h; not computed; the limits are wide (10–22 and 1.5 K) |
    Not affected: `tools/tilt_budget.py` and the Rust code (own orbit); the viewer (`godot/`), which shows no local hour. Observed series (ISD) are right as they are. **Proposed: repair `dtr_causes.py` and `step9_stations.py` with the shared function before their numbers are used again, and mark the entry of 2026-12-21; leave the rest.**

251. **May the option be written into SPEC.md §9.4.5?** (The option is on branch `land-soil-resistance` only, not in main.) (for the owner through the coordinator; entry "2026-12-24 (land-soil-resistance)".) The owner approved such a line for the sea, and the soil repair itself, but not in so many words a line for the soil. **Proposed: yes, as an option, off:** "`soil_evaporation = "drying_layer"`: on the bare share of the land tile β comes from a thin top store (FAO-56) and vapour diffusion through dry soil." The default line stays. **Closed. Owner, 2026-12-24: no soil line in SPEC.md; the scheme does not come to main.**

252. **Which land counts as bare while the vegetation is switched off?** (The option is on branch `land-soil-resistance` only, not in main.) (for the coordinator.) (a) *Proposed:* an input `bare_fraction`, a number or a map, that must be given when the key is on; the covered share keeps Manabe's β. Earth gets the Copernicus map, a planet without plants gets 1, and later the vegetation state replaces it. (b) All land is bare: forests would then dry like tilled soil, and the evaporative fraction of all land would improve for a wrong reason. Against the owner's ruling. **Ruled 2026-12-24 (coordinator): (a), required when the key is on, a number or a map, no default.**

254. **Is an Earth year worth spending on this repair, if little change is expected?** (for the owner, after the column test.) **Proposed:** build and test the column now. If it passes, run the year in the order already decided, read as "no harm" on bare ground and by the days after rain, not as a cure. **Ruled 2026-12-24 (coordinator): build and test; the Earth year is read as "no harm".** **Closed. Owner, 2026-12-24: no Earth year.**

254c. **What follows from the undecided soil test?** (for the owner; entry "2026-12-24 (land-soil-resistance, 3)".) (a) The scheme stays on branch `land-soil-resistance`, not in main, recorded as not passed; no Earth year. (b) A new test with a new rule on **other** lysimeter or field data, with a control that does not take day 1 for fully wet; the Bushland events are now seen and cannot judge again. (c) Drop the key. **My recommendation: (a) now, (b) only if bare ground becomes important**, since the globe has only one wet cell of bare ground at this grid. **Closed. Owner, 2026-12-24: (a).**

143. **Should convective rain evaporate as well?** (for the coordinator; entry "2026-12-22 — P7: evaporation of falling rain"). CAM 3.0 lets it evaporate with a smaller constant of its own. **Proposed: no, large-scale rain and snow only.** The simplified Betts–Miller scheme already takes the
    vapour for the layers it moistens from its own rain, so a second evaporation would count part of it twice; CAM's convective constant belongs to another convection scheme, and the report prints several values for it (0.2e-5 in the text, 1e-6 to 3e-6 in appendix C). In the driest class
    below 60° convective rain is 27 of 314 mm/yr, so the choice hardly matters for this test. **Ruled 2026-12-22 (coordinator, 5fc3c83, before the run): large-scale rain and snow only, as built.** The humidity rise is
    measured from 0.328, limit +0.024; convective and large-scale rain are reported separately beside the verdict.

142. **May the budget year be read, and what are the limits of the rain-evaporation pair?** (entry "2026-12-22 — P7: water and heat budget by process of the gate Earth"). (i) The year's rain lies outside the saved range in 8 of 12 regions (driest class
    below 60° 316 mm/yr against 342–367; Sahara 172 against 217–228); no fault found, and two of the three saved values are multi-year means. Options: **(a)** accept it as an ordinary year, the readings stand; **(b)** a second year
    (2 h 20 min on 4 threads), continued from this one, and read the mean; **(c)** reject it. (ii) This control's ratio to GPCP is 2.70, below the pair's limit of 2.8 before anything is changed, so the limits must be set again, relative to the control.
    My recommendation was: (b), and the same two years for the run with rain evaporation, with the limits as a fraction of the control's rain: two years also halve the variance of the pair's difference. **Ruled 2026-12-22 (coordinator, PR #145): (i) (a),
    an ordinary year, the readings are final; no second control year. (ii) The pair has a new rule: PR #145, section "Question 142 (ii)".**

169. **For the owner: how is item 2 (Kaspi & Showman rotation sweep) to be read in three places?** (entry "2026-12-23 (7)"; put to the owner on 2026-12-23.)
    (a) "Number of jets … increase with rotation rate": is 1 → 1 → 2 an increase (never falling, higher at the end), or must it rise at every step?
    (b) The jet latitude at Earth's rotation is "not comparable" by the rule fixed beforehand. May item 2 be closed without it?
    (c) SPEC.md's item 2 also asks that equator − pole falls with atmospheric mass. That fails (40.0 → 40.1 K at 1 → 3 bar) and is already counted as item 9. `docs/benchmarks.md` says it is not counted twice, but no owner ruling for that was found. Is it counted once, in item 9 only?
    Yes to all three: item 2 is MET, failures stay four (items 1, 7, 9 and THAI Ben 1). No to (a) or (c): NOT MET, five. No to (b): it stays open. P8 stays not accepted in every case (more than two failures).
    Coordinator's recommendation: yes to all three, with the weaknesses of the entry recorded beside the verdict.
    **Closed. Owner, 2026-12-23: yes to all three; item 2 MET, the generous reading, written beside the verdict** (entry "2026-12-23 (8)").

146. **For the owner: is a new Earth tuning to be ordered, and from which physics?** (entries 2026-12-23 on rain evaporation; the list is "The frozen Earth's known limitations"; put to the owner on 2026-12-23.)
    **What is known.** With evaporation of falling rain (published formula, three test years, nothing retuned): rain on the driest land below 60° 349 → 181 mm/yr (GPCP 116), verdict "Main cause". Desert area 18.8 million km² against 10.3 to 12.6 without it (28.0 in Beck et al. 2018; observed temperature and GPCP rain through the same code: 18.9); 59 %
    of the observed desert found against 36 to 43 %; 87 % of the model's desert in the right place against 95 to 99 %; main climate classes 0.756 against 0.711 to 0.738 (branch `rain-evap-koeppen`, c668ae1). The deserts of inner Asia stay missing. Day-night range unchanged (−3.0 K at 35 stations). Costs: far more summer rain on India
    (24 mm/day, 12 to 15 without, GPCP 9), convective rain doubled over the globe, Sahara and south-west US below GPCP on two years. The formula's rate is an Earth fit: by our own estimate about 3 times too little at 0.1 bar, 8 times too much at 10 bar.
    **Options.** **(a) Prepare first, then tune once (recommended by coordinator and advisor).** At most three days of preparation, Earth frozen meanwhile: a form of rain evaporation with air density, diffusivity and heat conduction, off by default, column tests, then three test years judged by the same rule, limits and control as the finished pair, no constant adjusted;
    which of its constants stay Earth fits is written down. Cloud water (#65) joins only if it passes its column tests and a one-year Earth check in the same three days; this sub-choice reopens the owner's ruling that #65 stays a draft until after the final Earth run. At the end the owner gets the tuning itself, with its rule, as a second
    decision, with whatever is ready. **(b) Tune now** with the present formula and the existing cloud knobs: the last tuning with its coupled runs took from 2026-12-16 to 2026-12-21; an Earth-only rate in the general model, and a second tuning when cloud water comes. **(c) Not now:** Earth stays frozen and scored, wet deserts a listed
    limitation, the machine free for the planets, vegetation steps 8–10 stay paused.
    A tuning, (a) or (b), makes these be done again: the coupled chain, the showcase year, the station tables, the vegetation jumps. Not part of it, recorded only: evaporation of convective rain or another convection scheme, land surface without vegetation, the day-night range. The climate sensitivity (4.91 K) is measured afterwards, not tuned.
    Added after the code review of #154: misplaced desert grows from 0.2–0.4 to 2.4 million km² (multi-year means; single years 0.5 and 0.6 to 1.9 and 2.6).
    **Owner, 2026-12-23: option (a), at most three days, #65 may join on its conditions; the tuning comes back as a separate decision** (entry "2026-12-23 (8)"). Open until then.

231. **P7 item 1: two printed differences are not small keys** (entry "2026-12-22 — P7: item 1, our case against the printed set-up").
    O'Gorman & Schneider (2008) print the virtual-temperature effect and a finite-volume scheme for water vapour; Merlis & Schneider refer to them for
    all details but the radiation. Ours has neither; the first is a change of the dynamical core that SPEC.md §9.6 puts under P11. Options:
    (a) correct the small differences together, list these two as known differences, and run the four runs as ruled (**proposed**; it amends
    ruling 1 of 2026-12-22, "all printed differences", and has to be fixed before any run); (b) the owner allows the virtual temperature as a key first,
    then one step with everything but the advection; (c) no paper case. In (a) and (b) the filter (D8) also needs a word: proposed as listed with
    the resolution, because its cutoff at wavenumber 40 cannot act at T21.
    **Ruled 2026-12-22 (coordinator): (a).** Corrected together: D1, D2, D3, D4, D5 (`bl_trigger_rh = 0`), D9 (4000 days, the last 500 averaged, for all
    four runs). Listed, not corrected: D6 (P11, owner only), D7, D8, D10. Keys general, off by default, bitwise neutral when off, each with
    a single-column conservation test before 3-D. If the closure of D4 cannot be written from the two papers it moves to the list (it can). A T42 run of more
    than 24 h is reported before it starts; the window is not shortened. The T42 pair judges, criteria unchanged; no change after the runs, no extra run.

232. **P7 item 1: how to read "an additive gustiness term of 1 m s⁻¹ in surface velocities"** (same entry). Ours adds it in squares, (u² + v² + 1)^½;
    the word "additive" may also mean |v| + 1, which raises the exchange speed by 41 % at 1 m/s and 9 % at 10 m/s. The papers print no formula.
    **Proposed:** keep ours and list it, since a form that is not printed is not matched; to be fixed before any run.
    **Ruled 2026-12-22 (coordinator): keep our gustiness form; list it.**

230. **Item 1's cases still make snow, though the paper has only vapour and liquid** (entry "2026-12-22 — P7: item 1, heating budget by level"). Measured on the night side: L_f times the snowfall is
    1.5 W m⁻² (fast), 0.3 (slow), 3.7 at 60–90° (fast); it warms the air aloft and cools the slab. There is no key to switch the ice phase off for water. Asked: should such a key be built (off by
    default, for any case whose paper has no ice phase)? Not proposed as the cause of the cold night side; nothing built.

140. **Coupled Earth: is the 0.02 K/yr trend gate tight enough for the products built from c5's state?** (for the
    coordinator; entry "2026-12-19 (Q56-6)", section "Coupled segment c5", 2026-12-21). Measured only, no threshold
    proposed: the rule (SPEC.md §9.5.2, owner 2026-11-21, question 12) passed at c5 by small margins: trend +0.0159
    ± 0.0050 K/yr (1 s.e., ten annual means) against < 0.02, i.e. +0.16 K/decade and 3 s.e. above zero; TOA − residual
    +0.280 against ≤ 0.3 W m⁻², with the deep ocean taking 0.286 W m⁻². A 10-year window passes any trend up to
    0.2 K/decade. The estimated warming still to come is about 0.2–0.3 K (equilibrium near 292.8–292.9 K; c4's estimate
    293.0–293.2). §9.5.2 also says "Climatologies for gates come from equilibrated runs only"; the viewer year view5 and
    any climatology from it start from this state. **Ruled (coordinator, 2026-12-21):** the gate is the owner's
    (§9.5.2); changing it would be a SPEC.md edit, which stays with the owner, so it is not changed here. c5 stays
    EQUILIBRATED by the rule fixed before the run. Every product built from c5's state (view5, any climatology,
    station table or map from it) carries this note: "surface still warming +0.16 K/decade at c5; estimated
    0.2–0.3 K still to come". No further segment is run for this question alone. Raised with the owner as a
    possible SPEC.md item (a longer window or a trend limit with its error), not proposed as a value. Closed for
    the coordinator.

197. **One height correction below the model grid** (entries 2026-12-21, part D, and 2026-12-21 (2)). **Ruled 2026-12-21
    (coordinator, on the owner's delegation); BUILT 2026-12-21 (2), branch `height-one-rule`.**
    - One shared Rust function `atlas/height.rs`: Γ per SPEC.md §9.4.9 and t − Γ (z − z_model). The viewer's "Drawn
      ground" view, the sea-level reduction, the step 9 tables' new column, `downscale.py` and `layers.py` all use it
      (Python through `toyclim lapse`). Identity with the former Python formula: ≤ 4.9e-17 K/m on three runs.
    - The 6.5 K/km display constants are gone; the scorecard's P5 row stays.
    - Station comparison, a record with no pass rule: rms bias 2.42 → 2.69 K (35 stations), 2.68 → 3.51 K
      (|Δz| > 300 m). Best single Γ 2.09 K/km, reported only.
    - **Accepted 2026-12-21 (coordinator)**, with three rulings:
      1. no 6.5 K/km fallback anywhere (done: `downscale.py` refuses, `layers.py` reports its snow line not available);
      2. sea level keeps the one rule, and its legend names the inversion over the winter ice sheets (done);
      3. the station comparison is recorded with no pass rule (question 198).
    - Further ruling (coordinator, 2026-12-21): `downscale.py --lapse K_PER_KM` removed; no tool has a second rule,
      even on request (done; no test or tool used it).
    - Live-planet snow is not a temperature and is left unchanged. Closed.

196. **Earth retune list: European precipitation seasonality and mild winters** (entry 2026-12-21, part C). **Ruled
    2026-12-21: recorded as the model's climate**, on the Earth retune list beside item 1 (rain).
    - Gate year: DJF rain 130 against GPCP 79 mm/month; driest summer month < 40 mm in 64 cells against 26; coldest
      month +0.9 against −2.9 °C.
    - Result: 49 Cs cells against 13 observed through the same code. The classification is not the cause.
    - Nothing changes while Earth is frozen.

195. **Köppen: Peel et al.'s Cs/Cw tie rule** (entry 2026-12-21, part C). **Ruled 2026-12-21: fix it; done.** The rule
    is now in `tools/koppen.py` and `atlas/koppen.rs`, with summer as the code's warm half-year.
    - Tests: the Herberton example (Cwa), Rust and Python.
    - Change: 128 of 8192 cells on the gate year and 13 on c4, mostly Cs→Cw and Ds→Dw; none in Europe.
    - The tool now reads in float64. Port identity: 0 cells differ on both runs. Closed.

204. **P10 G2: question 203 option (c) measured; proposal (c) with W = 3 cell spacings, as the default of `--coasts`'s
    volume hold** (entry 2026-12-21, question 203 (c)). By the rule stated before the runs: every width (3, 4, 6) keeps
    cell means and volumes, is feasible and no worse on the grid on Earth and seeds 301–310; the narrowest, W 3, leaves
    Earth's highest peak unchanged (0 against −240 m). Against it: on 8 of the 10 test worlds the highest peak is near a
    coast and (c) lowers it more than (a) (−629 to −1168 m against −251 to −527 m); Earth's margin at W 3 is 2 % (1014 m
    change against 1034 m band RMS). The grid test stays NOT MET either way. Options: **(a)** keep the global factor;
    **(b)** (c) with W 3 (the rule's result); **(c)** (c) with W 4 (32 % feasibility margin on Earth, peaks on the test
    worlds −551 to −978 m). Changing the default needs the owner (rule 4). Nothing waits on it.
    **Ruled 2026-12-21 (coordinator, owner's delegation): option (a), the default stays the global factor; the rule's pick
    (W 3) overridden because its peak test looked at Earth only (on 8 of 10 test worlds (c) lowers the highest peak more;
    Earth's feasibility margin 2 %). `--coast-hold-width` stays, off. Future relief rules test peaks and feasibility on
    Earth and all ten worlds together. Grid test NOT MET. Closed.**

203. **P10 G2: the coasts step's volume hold lowers every land height by 4–6 %** (entry 2026-12-20, ruling R5).
    The step holds G1's land volume with one factor on all land heights (Earth's moment 0.956, seeds 0.944–0.948): the
    highest peak drops 240 m on Earth, 298–331 m on the seeds. Confined to the coasts' taper band, z(1 − cτ), the hold
    needs c 0.82 on Earth (margin heights ×0.18, changes up to 3.5 km against the band's RMS of 0.9 km): not feasible;
    on the seeds c 0.34–0.35, changes ≤ 2.1 km against RMS 2.1–2.3 km. Of the 4.5 % excess on Earth 2.4 % comes from
    step a's raster (cell means kept, positive parts not) and 2.1 % from the move. Options: **(a)** keep the global
    factors (built; peaks −5 %); **(b)** hold only the move's own excess in the band and leave the raster's (needs the
    hold's target changed from G1's sums: an owner rule); **(c)** a wider smooth weight than the taper (e.g. τ over 4–6
    cells), measured the same way; **(d)** take the land excess off the shelves and lowlands only (weight by 1 − z/z_max),
    which keeps peaks. My recommendation: (a) now, (c) measured next if the peaks matter. Nothing waits on it. **(c) measured 2026-12-21: question 204. Ruled 2026-12-21 (coordinator, owner's delegation): (a) stays the default; (c) kept in the code, off. Closed.**

201. **P10 G2: coasts finer than the cells cannot meet both Earth checks** (entry 2026-12-19; STOP of the rulings of
    2026-12-19). Measured: any displacement not taken from ETOPO raises Earth's rms (374 m at A = 0, 384 m at A = 0.1,
    431 m at 0.3), because a random coast is compared pixel by pixel with Earth's own; and ETOPO's margin statistics
    (slope −2.495, level 1.512) need A ≳ 0.6 cell spacings, where the cap of 0.45 acts on > 14 % of the margin.
    Under the cap (A 0.3) the margin-edge ratio falls (Earth 7.98 → 6.27 land, 7.76 → 6.73 sea; seed 1 15.5 → 7.28,
    16.3 → 9.59) but the coasts keep the cells' outline. Options: **(a)** keep the step with the slope fitted alone
    and A at a value where the cap acts on ≤ 3 % (≈ 0.3), and replace the rms check for this step by A = 0 (the
    volume hold alone: 374.0 m) plus the statistics; **(b)** a larger move (cap ~1 cell spacing, joins still
    forbidden and counted, 0 so far), which could reach ETOPO's level but moves coasts across whole margin cells;
    **(c)** drop the step and accept the cell outline of margins (grid NOT MET stays). My recommendation: (a), the
    rms check being a test of systematic error that random detail cannot pass.
    **Owner (2026-12-19):** rms withdrawn for this step; a local cap (0.45 × distance to the other margin, ≤ ~1 cell);
    χ smoothed until the corners go; both targets fitted once; off by default until seen. **Done**, entry 2026-12-19 (2):
    σ 0.75 cell, β 3.75, A 0.85, both targets met, margin ratios near ETOPO's, all edges still NOT MET.

183. **PV step 7: the T42 map after jump 4 and the stopping rule** (entry "2026-12-21 — PV step 7: the T42 map after jump 4").
    Day 3652.5 (default `brovkin1997`, `out/pv/toyclim_10a`): agreement **60.70 %** of land (target ≥ 60 %); jumps 1–4
    59.81 / 61.84 / 60.10 / 60.70 %; largest change 1.0 at every jump (0.60 on the scored land at jump 4), 95th pct
    0.98 / 0.26 / 0.27 / 0.22, land mean 0.164 / 0.063 / 0.058 / 0.049; 5 % of land changes class per jump. **Proposed:**
    (1) step 7 **MET**, labelled "not converged by the rule", with the caveat that the margin (0.7 points) is below the
    jump-to-jump spread (2.0 points); (2) on convergence (guide trap T1, `docs/plans/guides/vegetation-3d.md:110-114`)
    one of: (a) an area-mean stopping rule with a threshold fixed by the owner before any further jump, (b) more years
    per climatology, (c) more jumps under the present rule (about 4.1–4.8 h per jump at 4 threads). All need a run.
    **Ruled (coordinator, on the owner's delegation of 2026-12-21; recorded in PR #130):** "Run two more jumps, 5 and 6,
    on the same binary (`out/pv/toyclim_10a`) and case (`cases/bench/pv/t42_acceptance.toml`), from
    out/pv/t42_acc_s3/restart, to day 5113.5, into `out/pv/t42_acc_s4`. Use 4 threads, nice 10, and a 14 h timeout.
    **The PV map row is MET only if the score is ≥ 60 % at each of jumps 4, 5 and 6; otherwise NOT MET.** This is fixed
    now, before jumps 5–6 exist. The single-cell rule stays reported as 'not converged by the rule'. Report the land
    mean, the 95th percentile and the oscillating cells per jump. No tolerance changes, and no extra jumps after the
    result is seen." Segment 4 ran on 2026-12-21/22. **Closed 2026-12-22: MET** — jumps 4, 5, 6 score 60.70, 60.17,
    61.43 %; still "not converged by the rule" (entry "2026-12-22 — PV step 7").

180. **PV T42 acceptance: what to judge at the 24 h limit** (entry 2026-12-20 "PV in 3-D: the T21 gdd_a11 trial ...").
    Segment 1 (8.15 h, day 0–1461, diagnosed start + jump 1) ran clean; segment 2 (to day 2922, jumps 2–3, about 8.1 h
    expected) is running. That leaves about 7.7 h of the 24 h: one more jump (day 3652.5, about 4.1 h). The stopping rule
    (largest change < 0.01) will almost certainly not be met by then (T21: largest 0.71 after two jumps; T42 jump 1: largest
    1.00, p95 0.98, mean 0.164). Options: (a) segment 3 to day 3652.5 inside the budget, then judge the map after jump 4 as
    "not converged by the rule", with largest / p95 / mean per jump and the class change between the last two jumps;
    (b) approve more time now (about 4.1 h per jump at 4 threads; to the 20-jump cap, day 15 340.5, about 86 h in all, i.e. about 62 h beyond the 24 h);
    (c) after segment 2, an area-mean rule or longer climatologies proposed with the numbers (ruling 130 (d)).
    **Recommendation: (a)**, and ask for (b) only if the area-mean change and the class change between jumps 3 and 4 are not
    settling. Also recorded, no change proposed: the diagnosed start vegetated Antarctica (v 0.90) for two years from the
    cold-start snow; jump 1 removed it.
    **Ruled (coordinator for the owner, 2026-12-20): option (a)**; segment 3 to day 3652.5 after segment 2, judged map at
    day 3652.5 "not converged by the rule"; per jump largest, p95, mean |Δ|, class-change fraction, agreement; no time
    beyond 24 h; continuation decided later. The Antarctic point recorded as a property of the cold-start diagnosis
    (ruling 2). **Closed.**

130. **PV in 3-D: decisions before the acceptance runs (guide `docs/plans/guides/vegetation-3d.md` §2; entry 2026-12-18 "PV in 3-D,
    guide steps 1–6", CHECKPOINT 1).** The 3-D coupling is built (PR #103, steps 1–6) and ran one Earth year at T21. Proposals:
    (a) **tree rule** for the Earth acceptance: `gdd_a11` (season-aware, the rule other worlds must use, ruling 6), with
    `brovkin1997` (the default) reported beside it; (b) **classes**: model forest if f ≥ 0.5, else desert if v < 0.2, else
    grass; reference as in `docs/papers/potveg_rf99.md` (Ramankutty & Foley classes 1–8 forest, 9–13 grass incl. open
    shrubland and tundra, 14 desert, 15 polar desert/rock/ice and permanent ice left out, scores with them printed
    beside); (c) **sea surface** for items 3–5: the prescribed OISST of the P5 gate (item 5 then understates global
    differences, said in the record); (d) **stopping rule**: keep largest < 0.01 and report largest / p95 / area mean
    each jump; if the mean settles and the largest does not, I return with numbers and an area-mean rule or more years per
    climatology to choose from (nothing loosened by me); (e) **the two further worlds of item 6**: the world generator now
    exists (`toyclim world generate --seed N`), so two generated seeds in place of `tools/make_planet.py`, plus the
    TropoPlate world; (f) **runs**: one T42 diagnosed start is about 8–20 model years (not measured: up to 43 at 20
    iterations), i.e. **10–25 h at 4 threads** (T42 measured 29.9 min per year at 8 threads idle, before the 30 % shortwave
    speed-up): I will run it in segments of ≤ 12 h and ask before going past 24 h; (g) may I run the unscored T21 trial of
    step 6 now (6–8 model years, 7–10 h at 4 threads)? Papers not opened: Ramankutty & Foley 1999
    (doi:10.1029/1999GB900046; data and README used), Claussen 1998 (doi:10.1046/j.1365-2486.1998.t01-1-00122.x) and
    Fraedrich et al. 1999 (doi:10.1175/1520-0442(1999)012<3156:AGPVAD>2.0.CO;2), both needed for step 9.
    **Owner, 2026-12-18:** (a) run and report both rules; judged on the default; if only `gdd_a11` passes, propose
    making it the default; (b) accepted, fixed before the runs, ice left out, thresholds sourced or marked as
    assumption (marked: no source found); (c), (d), (e) yes (no TropoPlate file committed); (f) not now: ask again
    when the Earth chain in the main folder has finished, with measured T21 hours; (g) yes, now, at 2 threads
    (running). The relaxed hand-change test rule accepted (own test, not a criterion). Papers fetched into
    `out/papers`. New questions of this work: 180–189.

164. **Ruled 2026-12-20 (ruling 3 of the entry "2026-12-20 — Owner rulings after the advisor's handover"): "outside the
    tested range, not counted … The S0 sweep is judged on 600 / 1000 / 1360."** Closed as ruled.
    **Item 2, S0 2000: humidity abort above the tested temperature range** (docs/benchmarks.md, item 2). The run
    stops on day 199.2 at the supported humidity limit (q > 0.1 for 101 steps; recorded, not raised); a copy with
    5-day output stops at the same step. Global T_s 312.5 K on day 195, still rising (net TOA +10 W/m²), above the
    tested range 285–302 K from about day 30. Do you rule it like item 9's 0.3 bar point (outside the tested range,
    not a failure; the S0 sweep judged on 600 / 1000 / 1360: 52.0 / 47.2 / 40.4 K against the paper's 45.5 / 46.5 /
    42 K), or count it?

166. **Ruled 2026-12-21 (coordinator, on the owner's delegation): (a) item 2 is not closed on a mixed-resolution
    sweep; it stays open, neither MET nor NOT MET, until T42 runs at Ω_E and 2 Ω_E (approved, started) judge the
    rotation trend at one resolution; (b) "values at Earth parameters" covers equator − pole, the jets (number and
    latitude) and the Hadley edge, each against the paper's same quantity; the equilibrium substitute is accepted, new
    runs write daily diagnostics.** The sweep is complete and item 2 closed as MET by the owner (2026-12-23, question 169). Jet latitude: the same quantity is KS15 Fig. 1b
    at 200 hPa, ≈ 32° (±4°), not Fig. 6a (≈ 27°, the jet core) or §2.2 (45°) (`docs/benchmarks.md`, section
    "Question 165").
    Asked: **Item 2 (Kaspi & Showman sweeps): proposed MET; may it be closed?** (entry "2026-12-21 — P7: question 165 written
    up"; `docs/benchmarks.md`, section "Question 165"). By the criterion as written (SPEC.md:726–727 sign and monotony;
    SPEC.md:1620–1624 jets and equator − pole rise, Hadley narrows): rotation 40.4 → 54.1 → 59.6 K, jets 1 → 1 → 2,
    Hadley edge 24.9 → 23.3 → 14.9° at Ω_E, 2, 4 Ω_E (4 Ω_E at T42, the others T21); g and S0 right sign; Earth value
    40.4 K against ≈ 40. Older record kept beside it: "jet count not resolved at T21". Two points to rule:
    (a) close item 2 as MET (failures stay 3), or keep it open until a T42 2 Ω_E point (≈ 22 h at 4 threads, not run)
    removes the mixed resolution; (b) does "values at Earth parameters by the spread rule" cover only equator − pole
    (as applied since 2026-12-15), or also the jet latitude? If the jet latitude, the Ω_E point fails it (36° against
    ≈ 27° in KS15 Fig. 6a, or 45° in §2.2), which would make item 2 NOT MET and the failures 4.

165. **Ruled 2026-12-20 (ruling 3): "option (a), the full KS15 run at T42, 4 Ω_E, 3000 days (spin-up 1500, mean
    1500), approved over 24 h."** Closed as ruled; the run is case `ks15_rot4_dt5_p2_t42` (entry "2026-12-20 — P7: owner
    rulings on questions 160–165 recorded").
    **Done 2026-12-21** (entry "2026-12-21 — P7: question 165 written up"): T42 equator − pole 59.6 K (paper ≈ 59), two
    jets per hemisphere (15.3°, 48.8°), Hadley edge 14.9°. Equilibrium substitute accepted (ruling on 166). Item 2 stays
    closed: MET on the generous reading (owner, 2026-12-23, question 169).
    **Item 2, 4 Ω_E at T42: the full run is ≈ 44 h** (docs/benchmarks.md, item 2). The jet count is not resolved at
    T21 (one jet per hemisphere; KS15 Fig. 5 several). The 30-day T42 timing (dt 5 min, 2 threads) took 1 572 s, no
    abort, largest Courant 0.35. 3000 days (spin-up 1500 + mean 1500, as KS15) would take ≈ 44 h on 2 threads,
    over the 24-hour limit. Options: (a) run it as is (≈ 44 h on 2 threads, or ≈ 22–25 h on 4, not measured);
    (b) a shorter run, e.g. 1500 d with the mean over 750–1500 (≈ 22 h on 2 threads), judged as a jet count only;
    (c) leave the jet count not resolved. Your word is needed for (a) or (b).

163. **Ruled 2026-12-20 (ruling 3): "THAI Ben 1 counts as failed (228.3 K against 209.5–223.5 K; the run completed).
    With items 1 and 9 that is three failed benchmarks: P8 cannot be declared accepted."** Closed as ruled.
    **THAI Ben 1 acceptance run: NOT MET — the third failed benchmark** (docs/benchmarks.md, item 3; STOP AND
    REPORT). Main 9938585 (star_bands default), 1098 d, mean 366–1098, 2 threads, 3 829 s. Measured: global T_s
    228.3 K against the widened 209.5–223.5 K (Turbet et al. 2022, four models 213–220): 4.8 K too warm; albedo
    0.2635 (inside 0.255–0.315); OLR 166.2 (0.2 above 158–166). With items 1 and 9 that makes three, and more than
    two block P8. One point for your ruling: 228 K is far below the tested range of global T_s (285–302 K), which the
    model checks only at the start (warned at day 0.01, 284.7 K). Do you count Ben 1 as failed (P8 blocked), or rule
    it outside the tested range like item 9's 0.3 bar point? No fix, no tuning until you answer.

162. **Ruled 2026-12-20 (ruling 3): "outside the tested range, not counted … The g = 4 case is not run with
    `release_cape`."** Closed as ruled.
    **Item 2, g = 4: below the tested pressure range** (docs/benchmarks.md, item 2). KS15 keep Earth's atmospheric
    mass, so g = 4 m/s² gives p_s = 0.408 bar, below the tested range 0.5–3 bar. The run (no release, the default) went
    non-finite on day 6.3: vertical Courant number 3751 at σ 0.10, 13.8° latitude, the same signature as the 0.3 bar
    crash of question 91. Getting this point needs `release_cape` in the case, which is not the default (question 161
    proposes keeping it off). Stopped, not counted. Do you rule it like item 9's 0.3 bar point (outside the tested
    range, not a failure; the gravity sweep judged on g 9.8 → 16 alone), or do you want it run with `release_cape =
    8000` in the case file as a record?

160. **Ruled 2026-12-20 (ruling 3): "item 9 (pressure sweep) confirmed NOT MET on the two points in range (1 and 3
    bar)."** Closed as ruled.
    **P7 item 9: the pressure sweep judged on 1 → 3 bar alone** (entry 2026-12-18 "P7 benchmarks, items 1, 2 and 9";
    `docs/benchmarks.md`). With 0.3 bar outside the tested range (ruling 4), two points remain. Measured (T21, days
    1500–3000): equator − pole rows 40.0 → 40.1 K (bands 36.0 → 36.1), paper 42 → 37 K; equatorial T_s 306.0 → 311.5 K,
    paper 301 → 305. Recorded **NOT MET** by P-2 (sweeps by sign): the contrast does not fall. That makes **two** failed
    benchmarks (items 1 and 9); one more blocks P8. No fix, no tuning; nothing waits on the answer.
    **Question:** do you confirm item 9 as not met on the two points in range?

161. **Earth T42 with `release_cape = 8000`: keep the default off?** (entry 2026-12-19 "Earth T42 with
    `release_cape = 8000`"). Measured against the gate run: one row lost (global rain 3.4006 mm/day against the limit
    3.4; gate 3.386), H1 (precip) and H2 (|D_SW| 0.60 against 0.46) fail; all else passes; the release acts in 5.7e-5 of
    column samples, 98 % of them over tropical land; tropical land rain 4.94 → 4.91 (6-hourly) or 5.26 → 5.03 (same
    years, snapshots). The mean differences are smaller than the gate's year-to-year range; single release years lie
    just outside it (rain year 3, net TOA year 2, tropical land rain year 2).
    The brief's condition for proposing the default is not met. **Proposal:** keep `release_cape = 0` (off) as the
    default for every planet, the key available as ruled on question 91; tested pressure range unchanged. Do you agree?
    Optional: a 5-year release run (~18 h, 3 threads) to see whether the lost row is noise.
    **Ruled 2026-12-20 (ruling 2 of the entry "2026-12-20 — Owner rulings after the advisor's handover: the coupled drift,
    questions 160–165 and 170", branch `owner-rulings-2026-12-20`): "agreed, the default stays 0 (off) for every planet;
    the key stays available as ruled on question 91; the tested pressure range is unchanged. The optional 5-year release
    run is not made."** Closed as ruled; nothing changed on this branch but this note.

167. **P7 item 9: what KS15's vertical MSE flux is, exactly** (entry 2026-12-22). The paper gives a caption, a sentence and an
    axis in PW, no equation (p. 13). Two points are open: (a) "400 and 600 hPa" at p_s ≠ 1 bar: fixed pressures or σ 0.4–0.6
    (both are computed, neither chosen); (b) the normalisation: read as a global integral, 6.4 PW over the Earth's area is
    12.5 W m⁻². If the model's absolute value differs by a large factor, the paper's integration may differ from ours, and only
    the 1 → 3 bar change would be comparable. **Question:** which reading counts for the record, or both side by side?
    **Ruled (coordinator, 2026-12-22 07:05, before either run reached its averaging period):** (1) the paper's literal words count,
    the fixed 400–600 hPa layer; σ 0.4–0.6 (1200–1800 hPa at 3 bar) stands beside it as information, and if the two disagree in
    sign the entry says so prominently. (2) The comparison is the relative change from 1 to 3 bar, which does not depend on
    the normalisation: KS15 5.6 against 6.4 PW, −12 % ± 4 % (reading error ± 0.2 PW each, combined). Absolute values are
    recorded in PW and W m⁻², not judged. (3) This is a measurement: item 9's status does not change, and agreement or
    disagreement is not by itself a cause. The surface budget and the poleward transport are reported with it. Checked against
    handover 2026-12-18 section 1: output only, no planet-specific term.
    **Closed 2026-12-22** (entry 2026-12-22 (2) of item 9): fixed layer 20.09 → −0.42 PW (−102 %), σ layer 20.09 → 12.10 PW (−40 %), KS15
    −12 % ± 4 %: same sign, size not reproduced in either reading. At 3 bar the fixed layer lies above the strong upward flux.

170. **P10: old sea floor still 20–36 % older than 200 Myr after option (b)** (entry 2026-12-19 (8)). The collapsing
    transform passes acceptance and lowers the share at 500 Myr from 0.33 to 0.28 (worlds 1–10; Earth 0.22 % older than 180 Myr), at 1 Gyr
    to 0.20–0.24. It fires only when the largest plate's largest piece has old floor and a clean path (0–9 times per
    500 Myr; never on worlds 8, 9). Where it fires instead of a suture split, continents part less: worlds 3 and 10 end
    with one plate of 0.40–0.45 of the sphere. Options: (a) accept (b) as built and stop here; (c) as ruled earlier:
    where a transform's trench reaches a continent, it migrates into the old basin (Stern & Gerya §6.4: STEP faults,
    Scotia, Gibraltar), which needs a new rule for moving a trench (design and sources first); (d) let a transform
    be its own event (not a split to keep the number), so continental rifting is untouched — it needs a rate, and none
    is read (Stern & Gerya give none). Proposal: (a) now; (c) or (d) only with a source for a rate. Nothing waits on it.
    **Ruled 2026-12-19:** not (a) yet, not (d); a design note on (c) and a new candidate (e), passive margin collapse, first.
    **Note written** (entry (9), [p10-q170-old-margins.md](plans/p10-q170-old-margins.md)). It recommends (c), after reading
    Baes et al. 2011, Duarte et al. 2013 and Chertova et al. 2014 for a rate. (c) would barely shrink the large plates of worlds 3
    and 10; (e) would, by an amount set by its unsourced trigger. Nothing built.
    **Ruled 2026-12-20** (ruling 4 of the entry "2026-12-20 — Owner rulings after the advisor's handover"): option (c)
    after the three papers are read for a rate; (e) not built; low priority. **Papers read 2026-12-21** (entry of that
    date): Chertova (full) and Baes (HTML) read; Duarte 2013 (doi:10.1130/G34100.1) needed from the owner. Rule C proposed.
    **Ruled 2026-12-21 (coordinator, on the owner's delegation):**
    1. Rule C is not built now. It waits for Duarte et al. 2013, which has been asked of the owner. The papers read show
       trenches tearing along weak margins and stalling at strong old lithosphere (Chertova p. 5895), which goes against
       the premise of (c). If Duarte 2013 gives no support and no rate for trenches invading wide old basins, question
       170 falls back to the state after (b): the old-floor share is recorded as a known limitation, not fixed.
    2. `roll_speed`, if built: 60 mm/yr, derived from Chertova, with 80 mm/yr as the model's upper bound. 0.1 × closing
       only if Stern 2004 is cited with a page.
    3. Pass line accepted: ocean older than 200 Myr ≤ 5 % on each of seeds 311–320 at 500 Myr. Earth is reported as
       0.22 % older than 180 Myr (Müller 2008).
    4. Corrections accepted: (c) adds an arc plate, and Earth's figure is for 180 Myr (fixed where it was quoted as 200).
    5. Any build is off by default behind a setting; switching it on is a later ruling.
    Nothing built.
    **Papers read 2026-12-22** (entry of that date; note, addendum 2): Duarte gives 3–6 mm/yr, decreasing, for one narrow arc, and no
    rate for a wide old basin. By arithmetic, 5 % on every seed is not reachable at that rate; at 60 mm/yr only with a trench width no
    paper supports. **Proposal: the known limitation; Rule C is not built.** Waits for the coordinator's ruling.
    **Closed (coordinator, 2026-12-22): Rule C is not built; the old sea floor is a known limitation of the generated worlds.**
    Duarte 2013 and Baes 2011 were supplied by the owner and read in full (addendum 2 of the design note). They support trenches
    entering old basins on narrow paths, not basin-wide. No observed speed applies to a basin-wide trench. The one observed rate
    (Gibraltar, 3-6 mm/yr, Duarte p. 839) cannot reach the 5 % line on every seed; 60 mm/yr reaches it only if every trench
    rolls without pause for 500 Myr, at 3.6 times the model's present subduction. A rule with those settings would be fitted
    to the wanted age, not sourced. Stated on products: 28-29 % of the ocean floor is older than 200 Myr at 500 Myr
    (median; Earth: 0.22 % older than 180 Myr, Mueller et al. 2008). **Unverified lead, for a later plates session:** whether the model's
    total subduction (1.9 km2/yr) is itself too low against a sourced figure for Earth; that is general plate speed and
    trench length, not a special rule for old floor.
    **Answered 2026-12-22** (entry "Coordinator rulings at the handover", ruling 1): sea floor made 2.14 km²/yr against 3.40
    (ridges 3.01, Bird 2003), subducted 1.94 against 2.89–2.96 (Clift et al. 2009; Bird): 63–71 % and 66–67 % of Earth's; a likely contributor, not a shown cause. Stays closed.

200. **P10 G2: the grid is the continental margins; the smooth rule is worse on Earth** (entry 2026-12-18 "P10 G2
    step b, second pass"; STOP of the ruling on question 123). Measured: the whole edge excess is on margin edges
    (13–20 × chance), interior edges at or below chance under both rules; the smooth (hat-mean) rule fits ETOPO worse
    (rms 412–426 m against 374 m) and overshoots by up to 10 km. Options: **(a)** keep rule cell with bound 0 for
    step a (it does not make a grid inside continents or oceans) and replace only the per-cell constant of steps b
    and c by a smooth correction (solvable: the same conjugate-gradient machinery on the area means); **(b)** let the
    margin itself be finer than the cells: crust type as a sample of a smooth field, the margin its 0.5 contour
    (moves continents' edges inside their cells; changes item 2 of the ruling, and is not noise); **(c)** accept
    the margins on the cell grid and test the grid on interior edges only (bound 1.10 there). My recommendation:
    (a) now, (b) as its own step if the polygonal coasts matter. Deposition and roughness wait for the answer, as
    they come after this step. **Owner (2026-12-18):** (a) now, the smooth-means ruling withdrawn; the grid test stays
    on all edges, reported in three numbers, NOT MET; (b) next as its own PR ("coasts finer than the cells": crust type
    a sample of a smooth field, margin on its 0.5 contour with fine detail measured on ETOPO; continental crust and
    water volumes held; Earth's rms ≤ 374 m and margin-edge ratio falling); then deposition and roughness. (a) done.

151. **Invented storms: which constants of Chavas & Knaff (2022)** (entry 2026-12-18 (2)). Built with the arXiv
    preprint's eq. 7 (b 0.608, β_V −0.00767, β_VfR −0.00183, EBT 2004–2019), as ruled. The authors' own code (MIT,
    github.com/drchavas/tcwindprofile) gives b 0.699, β_V −0.00618, β_VfR −0.00210 (EBTK 2004–2020, "Eq 7 / Table 2
    of CK22"), probably the published values; the journal itself could not be read. With them: the wind–pressure
    record the same (28 of 83), rm 45 / 26 / 16 km at 18–33 / 33–50 / 50–90 m/s, r12 229 km. Options: (a) keep the
    preprint; (b) the authors' code's values, cited as such, and the size factor re-derived on r12 = 197 km.
    **Still open (2026-12-22):** needs Chavas & Knaff 2022 as published, doi:10.1175/WAF-D-21-0103.1.
    **Ruled (coordinator, 2026-12-22): (b).** The published paper has been read and has the code's values (eq. 7, Table 2, p. 570).
    **Built 2026-12-22** (entry of that date, branch `storm-ck22`): size factor 0.69 → 0.62 (r12 195.8 km); 26 of 83 inside; question 133
    stays NOT MET.

150. **Invented storms: why the ring of strong wind is narrow** (entry 2026-12-18 (2); owner: evidence first,
    nothing changed). (1) Constants: drag CLE15 eq. 11 (Donelan et al. 2004; p. 3652), the same; W_cool 2 mm/s,
    CLE15's median fit (Fig. 5, p. 3654; Ivan's fit 2.5, p. 3652), the same; Ck/Cd 0.7 in the inner model, where CLE15
    find 0.4–0.6 below 40 m/s rising to about 1 in the strongest bin (Fig. 7, p. 3656; Fig. 2 uses 1, Ivan 0.8).
    Chavas & Lin (2016) is not in `out/papers`: not compared. (2) A 60 m/s storm at 20° (f 4.99 × 10⁻⁵), our profile at
    the median drawn r0 of 50–90 m/s points (757 km): rm 14.6 km, r17.5 135 km, r12 246 km (r17.5/r12 0.55); with Ck/Cd 1:
    the same r17.5 and r12 (Ck/Cd acts inside the merge only); with W_cool 2.5: 156 / 281 km; Cd 1.5 × 10⁻³
    constant: 103 / 168 km (0.62). The papers' own examples: CLE15 Fig. 2 (50 m/s, rm 30 km, x 1, Ck/Cd 1): r17.5
    164, r12 265 km (0.62); Ivan (Fig. 4: 48 m/s, rm 32.7 km, Ck/Cd 0.8, W_cool 2.5; at 20–25°): r17.5 220–225, r12
    400–409 km (0.55), and ours with Ivan's (vm, rm): 231–235 / 430–440 km (0.54). (3) So the ring's shape, r17.5/r12
    about 0.55, is CLE15's own with any of these constants, and the merge reproduces the paper's examples: the narrow
    ring comes from **how the size is applied**. One factor on Chavas & Reed's intensity-free scale, calibrated on the
    all-storm median r12, gives every storm about the same outer size (drawn r12 median 179 / 216 / 213 km at 18–33 /
    33–50 / 50–90 m/s), whereas in CLE15 an intense storm with a core of 30–46 km needs r12 570–920 km (ours from
    (60 m/s, rm)) and Ivan had 400 km. CLE15 also report (p. 3652, Ivan) that the model underestimates the wind just
    beyond the merge point (r/rm 2.3–5.4, up to 5.4 m/s), and a negative bias in r (p. 3658). Chavas & Knaff's radius,
    taken from the same small r17.5, cannot widen it. No change proposed yet.
    **2026-12-22** (entry of that date): the pressure error on two years does not decide it. Needs, before any fix: Chavas &
    Knaff 2022, doi:10.1175/WAF-D-21-0103.1; Chavas, Lin, Dong & Lin 2016, doi:10.1175/JCLI-D-15-0731.1; Chavas & Lin
    2016, doi:10.1175/JAS-D-15-0185.1 (abstracts only read).
    **Read 2026-12-22** (`docs/papers/tropical_cyclones.md`, section 8; nothing built): **no published law makes the outer size grow with intensity.**
    Chavas & Lin (p. 3094, 3102, 3109) hold it independent; Chavas et al. 2016 (p. 2928) measure r12 flat from 32 to 50 m/s. The
    published correction of the inner radius is Chavas & Knaff's, already built. What the reading adds: for storms of 32 m/s or more within 30° of the equator the
    observed median r12 is **303 km** (p. 2930), our drawn points have 224–244 km, and Chavas & Lin's own example with r12 218 km has a radius of largest
    wind of 13–16 km (p. 3099), as narrow as ours. **Options:** (a) leave it; (b) calibrate the one factor on the 303 km with the same limits on
    the sample; (c) Ck/Cd as a function of the wind (Chavas, Lin & Emanuel 2015, p. 3656), small effect; (d) a slowly relaxing size, needs Wang & Chavas
    2023, doi:10.1175/JAS-D-23-0088.1. **Open for the coordinator** (2026-12-22):
    which option; (b) changes the calibration target, so it is not taken without a ruling. Proposed: (b), judged on r12 alone.
    **Ruled (coordinator, 2026-12-22): (a), leave it.** One factor cannot meet both medians (197 km for all storms, 303 km for strong ones).
    To be looked at again if Wang & Chavas (2023) is read.

132. **P10 G2: the remap has no plains** (entry 2026-12-18 "P10 G2 step c"; design section 8c; figure
    `docs/figures/P10/g2/drainage_stats_c.png`). Earth's moment through a–c has ETOPO's hypsometry, Hack, river lengths and
    drainage density, but its land slopes are 2.5 × ETOPO's at the median, with almost no land below 10⁻³ (ETOPO: a large
    share); erosion at any K tried does not change it. Cause: the amplitude is an RMS per height bin, but Earth's relief inside
    cells is intermittent (flat and hilly cells at the same height); the noise spreads it evenly. **Proposal:** measure on
    ETOPO the distribution of the inside-cell RMS per height bin (not only its mean) and give each cell a seeded draw from it,
    spread smoothly between cells (never per-cell constant, ruling 1); the slope distribution then becomes the check. **Owner (2026-12-18):** answered in "step b, second pass": deposition (Davy & Lague 2009,
    Yuan et al. 2019) and roughness from the history, fitted on ETOPO (median land slope, share of flat land).

123. **P10 G2: the history's cell grid is visible in the relief** (ruling 1 of question 120; entry 2026-12-18 "P10 G2
    step b"; `docs/plans/p10-g2-relief.md` section 8b; figure `docs/figures/P10/g2/grid_test_b.png`). After step b the
    steepest pixels lie on cell edges 2.0–2.2 × chance on seeds 1–3 (ETOPO 1.02; Earth's own moment 1.2), coasts are
    polygonal, island arcs are chains of single hexagons; step c cannot change this (the means put the regions back).
    Causes: bound 0 (free raster: 1.3–1.5), exact per-cell means of a blocky moment, the per-cell noise means. Options:
    (a) **means over a smooth neighbourhood** (proposed): each cell's value held as the mean weighted by its hat function
    (the linear interpolation weight of the icosphere triangles, which sum to 1, so the world's mean and water are still
    exact), the raster without bound, the noise's cell-scale power kept; a cell's own area mean then differs from its value
    (to be measured and reported); (b) exact per-cell means with the free raster (halves the excess; the moats of question
    120 return); (c) accept the grid at 235 km. I build (a) as an option and measure it if you agree; step c goes on
    meanwhile. **After step c (2026-12-18):** unchanged, 1.96–2.17 × chance (NOT MET); one source known: the mean restoring
    ends with one constant per cell after every erosion step (≤ 0.11 m). **Owner (2026-12-18):** first
    measure where it comes from (edge ratio after b, after c, after c without the mean restoring); every correction that
    restores cell means is a smooth field, never a per-cell constant; erosion and filling have no per-cell term; proposed
    bound for the owner: edge ratio ≤ 1.10 (not yet confirmed; question 120's bound stays). In "step b, second pass".
    **Measured (2026-12-18, entry "step b, second pass"):** the ratio is already 1.97–2.22 × chance on the step-a
    raster and stays within ±0.03 through b and c, with or without the restoring: the source is the bound-0 Tobler
    raster, not the restoring. **Decision needed:** may the raster hold its means over a smooth (hat-weighted)
    neighbourhood instead of exactly per cell (option a)? The cell means of the finished relief would then hold to a
    tolerance I would measure and report, not to 2·10⁻¹¹ m.

133. **Invented storms: drawn central pressures too low (wind against pressure NOT MET)** (entry "2026-12-18 — Questions
    116 and 117 ruled"; `docs/storm-statistics.md`, "Wind against pressure"). The owner's test: each storm's (wind,
    lowest pressure) inside the scatter of a published relation, nothing below Earth's record. Knaff & Zehr (2007,
    eq. 7), with the model's environmental pressure and S from 0.18 to 0.83 ± 2 RMSE: 15 of 92 inside; drawn minus eq. 7
    at S 0.49: −84 / −38 / −14 hPa (10/50/90th percentile); lowest 803 hPa at 76 m/s (eq. 7: 912); 20 of 92 below
    870 hPa. The radius of largest wind is 2–4 times below their eq. 6 (13 against 46 km at 50–90 m/s). Checked and
    right: density, units, the Coriolis term (about 1 hPa), the start at the model's pressure at r0, no double count,
    CLE15's Fig. 2 (rm 30.0 km at an assumed f 5 × 10⁻⁵). Fixed: the r0 target (r12 now 197 km against 197) and
    CLE15's eye (p. 3657). What remains: the core of CLE15's merged profile is too small for its outer size (CLE15
    p. 3658 report the bias), so gradient balance makes it too deep. **Owner, 2026-12-18:** record it as NOT MET, the
    legend says drawn central pressures are too low, the check stays as a record test; next PR: the radius of largest
    wind from Chavas & Knaff (2022), if its formula has no latitude or basin term. **Owner, 2026-12-18 (step 2, ruling 1):**
    stays NOT MET with Chavas & Knaff's radius in place (28 of 83 inside; −73 / −26 / −9 hPa; 13 below 870 hPa;
    entry 2026-12-18 (2)); why the ring is narrow is question 150.
    **Last diagnostic round, 2026-12-22** (entry of that date): 19 of 62 (gate year) and 23 of 67 (coupled year) inside;
    the error is largest at the strongest winds in both. Recorded, stays NOT MET; no further diagnostic until there is a
    source for a size that depends on intensity.

120. **P10 G2: the design at its checkpoint** (`docs/plans/p10-g2-relief.md`, section 9; entry 2026-12-18 "P10 G2").
    (1) raster bounds f = 0 (proposed), free, or between; (2) belt age through height only (proposed) or an Earth fit over six
    orogens; (3) uplift in the remap = what keeps the history's cell means; (4) one K fitted on Earth (no K for n = 1 in any
    paper read); (5) no closed basins by default; (6) Earth's crust type from the −1500 m contour or CRUST1.0; (7) Braun &
    Willett (2013), doi:10.1016/j.geomorph.2012.10.008, not openable: its restatement by Braun & Deal (2023) used. Step a is
    built (PR); step b is next only after the answers.
    **Owner (2026-12-18, question 120 ruled):** (1) bound 0 kept; new acceptance test of my own design: the history's cell
    grid must not be visible in the finished relief (after step c), measured (excess power at the cell spacing and its
    harmonics against the fitted spectrum; share of slope maxima on cell edges against chance) and shown in a figure; if
    visible, report (option: means over a smooth neighbourhood), never hidden by more noise. (2) belt age only through
    height. (3) uplift = what keeps the cell means, accepted, written as an assumption (the moment a steady state of uplift
    and erosion). (4) one K fitted on Earth (and D if not sourced), each on a statistic named before the fit, logged in
    `docs/tuning.md`, placed in Stock & Montgomery's (1999) range; nothing fitted on a generated world. (5) first pass: no
    closed basins except listed points; second pass: a basin stays closed where its lake's evaporation balances the inflow
    before it spills (rule and source in the design). (6) CRUST1.0 through `tools/fetch_reference.py` if its licence
    allows, else the contour. Then steps b and c, one PR each, Earth beside ETOPO; CHECKPOINT after c.

121. **P8 rivers: the source of the river ranking** (entry 2026-12-18, P8 step 5). The guide names Dai & Trenberth
  (2002, J. Hydrometeor. 3, 660–687) "from memory". Neither AMS (403) nor the author's NCAR page (404) could be fetched. The
  ten rivers in `tools/rivers_reference.json` come from English Wikipedia, "List of rivers by discharge" (oldid
  1392095584), a secondary compilation. Ganges and Brahmaputra are merged there, tributaries excluded. The main-stem points
  are from memory. *Asked:* supply Dai & Trenberth 2002 (or another primary source) or accept the list for the record. The
  ranking decides the P8 Earth rivers row.
  **Owner, 2026-12-18 (ruling 4):** with the paper in the papers folder, the list is the paper's own ten largest by
  discharge, with its definitions and numbers, nothing added or merged; rescore and report the earlier scorings beside it.
  Mississippi, Amazon and Congo errors are the model's climate. **Done** (entry 2026-12-18 (6)): 7 of 10 with the paper's
  list, against 9 of 10 for both earlier scorings. The two misses are routing, question 127.

129. **P8 step 4: the orographic term fails the correlation test** (entry 2026-12-18 (8)). Built as SPEC says:
  Smith & Barstad (2004) with the model's monthly winds, the model's own moist stability, then the factor per cell.
  - The paper's ridge is within 2.4 %.
  - In the four boxes the windward/lee sign is right in all four, but the correlation with WorldClim beats plain
    interpolation in 1 of 4 (Alps 0.25 → 0.34; Cascades 0.52 → 0.49; southern Andes 0.59 → 0.46; Himalaya
    0.68 → 0.21; after the review's sea fix: 0.36, 0.40, 0.33, 0.21).
  - The theory is for a saturated flow event. Applied to the monthly-mean flow as if saturated all month, its term is
    far larger than the model's rain, and the factor then puts all of a cell's water on windward slopes.
  - Two things SPEC names do not exist in the model:
    - "the model's time scales": its condensate falls out in one step, so τ_c and τ_f are the paper's 1000 s;
    - a stable "moist stability" in most places: N_m² < 0 in 60–72 % of the windows, so N_m = 0 there.

  Options:
  - (a) Accept "not met" and keep `--orographic` opt-in.
  - (b) Apply the term to each saved weather step (6-hourly u850, v850, precip) and average, as the theory is meant
    to be used. This needs those fields in a run's weather stream; the explorer has none.
  - (c) Weight the term by a wet-time fraction from the model (e.g. the share of hours with rain at the stations or
    in the weather stream). This is a new choice, made after seeing WorldClim, so it would need fresh boxes or your
    approval.
  - (d) The guide's old fixed N_m = 0.005 s⁻¹, against SPEC's "the model's".

  Recommended: (b), when a run saves 6-hourly u850, v850 and precip; (a) until then.

  **Owner, 2026-12-18:** (b), per saved weather step, on the final Earth viewer year (`out/q56/coupled/view`); wait for
  it. Until then `--orographic` stays off and the correlation row stays NOT MET with this table; the boxes and the
  criterion do not change. τ_c, τ_f: the paper's 1000 s, cited, marked as taken from the paper. Unstable windows: apply
  the term only where the paper's stability is positive, report the share left out; no floor, no invented value.
  **Built** (entry 2026-12-18 (8), "Owner ruling on question 129"): 64.5–72.6 % of the windows left out on the
  explorer; the per-step term waits for the run (question 190).
  **Closed 2026-12-20** (coordinator for the owner, entry "2026-12-20 — P8 step 9 on the gate Earth year"): on the gate Earth's viewer year, with the term per 6-hourly
  step, the sign is right in 4 of 4 and the correlation beats plain interpolation in 1 of 4 (stable and all windows
  alike). The correlation row is **NOT MET**; `--orographic` stays off; no further variants.

190. **P8 step 4: the cost of the per-step orographic term** (entry 2026-12-18 (8)). The viewer year saves every hour.
  One window takes 6.1 ms. Applying the term at every hour of the year means 8760 × 1876 windows, about 28 h on 2
  threads.

  Options:
  - (a) Every hour: about 28 h, or about 9 h if only the stable windows are solved (about 30 % of them on the
    explorer's monthly means; per step the share is unknown).
  - (b) Every 6th hour: about 4.6 h, or about 1.5 h for the stable windows only. This is the 6-hourly cadence of the
    question 129 proposal.
  - (c) Every 3rd hour: about 9 h, or about 3 h for the stable windows only.

  The stable-only times are estimates from the monthly means. Each step's term is clipped with that step's model
  rain (P_∞ in (40)), then averaged per month, and the factor per cell keeps the model's monthly mean.

  Recommended: (b). Needs the owner, because every option runs over an hour on the shared machine.

  **Owner, 2026-12-18:** every 6th hour, on all windows and on stable windows only (two results side by side), on the
  final Earth viewer year; up to 6 h in total on 2 threads, to start only after the Earth chain in the main folder has
  finished. Boxes and criterion unchanged; if still not met: recorded so, the term off by default, SPEC's row reported
  as not met, no further variants. **Waiting for the chain** (entry 2026-12-18 (9)).
  **Run and closed as ruled, 2026-12-20** (entry "2026-12-20 — P8 step 9 on the gate Earth year"): 1 h 38 min on 2 threads on `out/q56/gate_view`; results under
  question 129.

191. **P8 step 9: the station list in the final Earth viewer cases** (2026-12-19). **Ruled 2026-12-19** (entry
  "2026-12-19 (Q56-7)", ruling 3, branch `q56-stations`): `cases/bench/q56/coupled_t42_view{1,2,3}.toml` replaced by this
  line's files (`out/q191`: 44 stations, 39 station fields, nine more monthly maps); the gate Earth's viewer year
  `out/q56/gate_view` was run with the same outputs less the ocean ones. **Closed.**

193. **P8 step 9: another hourly rain-gauge source** (entry "2026-12-20 — P8 step 9 on the gate Earth year"). NOAA ISD has 1-hour amounts at 8 of the 36 stations, so
  only 2 of 17 held-out stations can be scored on the rain rows. A sub-daily gauge collection such as GSDR / INTENSE
  (Lewis et al. 2019, Sci. Data 6, 1 — unread here; licence per country, not checked) could give more.
  **Coordinator for the owner, 2026-12-20:** recorded as a ranked option, not pursued now. If ever done, the stations
  are chosen by a coverage rule written before looking, and scored on the independent coupled Earth viewer year.

194. **P8 step 9: land-weighted station sampling** (entry "2026-12-20 — P8 step 9 on the gate Earth year"). The stations sample four cells bilinearly, sea cells
  included; coastal stations get a damped diurnal range (Miami, sampled land 0.25: DTR −4.6 K; Darwin 0.37: −6.1 K).
  **Coordinator for the owner, 2026-12-20:** not changed now (a method chosen after seeing the scores is not a test).
  A land-tile or land-weighted sampling may be declared in advance and scored first on an independent year (the
  coupled Earth's viewer year when it exists). **Closed 2026-12-22, see below.**
  **Coordinator, 2026-12-21 (entry "2026-12-21 (Q56-8)"):** deferred. Open: rule not yet declared; the year is still
  independent because no station row has been scored on it. Its rule is written and committed in its own session
  before any station row of view5 is computed.
  **Rule declared 2026-12-22, not scored** ([plans/q194-station-sampling.md](plans/q194-station-sampling.md)): bilinear over the cells with land
  fraction > 0.5. Approved 2026-12-22 with one more condition for "better" (plan section 9).
  **Scored once 2026-12-22 on the coupled viewer year: worse** (held-out diurnal-range row 1/17 → 0/17, by Tehran alone; D −0.355 K, 9 of 10
  stations better; entry 2026-12-22 (2)). By the rule C is not offered; the present sampling stays.
  **Closed (coordinator, 2026-12-22): verdict worse, the present sampling stays.** Before closing, the coordinator recomputed
  Tehran, Miami and Santiago with separate code and got the same diurnal ranges. The rule is not softened because one station decided it.
  Kept as information: land cells do shrink the coastal excess error (−0.84 → −0.11 K), so a new proposal needs a new rule
  and another independent year; none is planned.

199. **The log label "max Courant" names the wrong number** (entry "2026-12-21 (Q56-8)", step 1). The step line of
  `toyclim-headless` prints `max Courant` = `max_courant`, the grid-point zonal number |u|/cos φ · Δt/Δx from
  `primitive/tendencies.rs`, sampled at output steps; the stability limit and abort use the spectral number of
  `run_health.json`. view5: logged 1.230 (67 of 74 lines above 1.0, max 3.317) while the spectral max was 0.762 with 0
  steps above 1.0. Proposed label only, no code changed: `grid zonal Courant` (and the run-health number beside it as
  `spectral Courant`). **Ruled (coordinator, 2026-12-22): as proposed, label only. Built 2026-12-22** (branch `storm-ck22`); the
  spectral number shown is the largest of the run so far.

128. **P8 lakes: which filled depressions evaporate** (entry 2026-12-18 (7)). On the 0.25° Earth relief, Priority-Flood
  fills 17 million km² of depressions. Most of them are flats of the averaged relief that rivers cross, not lakes:
  the Congo's Cuvette Centrale, the Amazon, West Siberia.
  - If every filled depression evaporates (mode `all`), lakes take 21 % of the runoff (explorer, stand-in runoff).
  - Built as default, `closed`: only terminal lakes evaporate (inflow < area × PE), SPEC 9.4.9's "lakes in closed
    basins". That takes 3.2 %, with terminal lakes at Chad, Tarim, the Aral, Makgadikgadi and the Great Basin, and
    wrongly at the Great Lakes and Lake Malawi (bathymetry in the heightmap).

  Options:
  - (a) Keep `closed`.
  - (b) `all`.
  - (c) `closed`, plus open lakes only where the heightmap's water mask marks a lake. That needs a lake mask: not
    fetched.

  **Owner, 2026-12-18:** keep `closed`; a spilling depression is open water for drawing if deeper than 1 m, with no
  evaporation beyond its land; the 21 % is the reason. Great Lakes and Malawi: a limitation of the Earth heightmap
  (lake beds), recorded with a source with lake surfaces; the rule is unchanged. **Done** (entry 2026-12-18 (7),
  "Owner ruling on question 128"): open water 8.4 % of the explorer's land. **Owner, 2026-12-18 (second ruling):** the
  spilling part is named "filled depressions (floodplain or wetland, not lakes)", terminal lakes stay "lake"; 8.4 %
  beside a sourced lake area; the 1 m rule unchanged. **Done** (entry 2026-12-18 (9)): lake 1.22 % of land against
  1.8 % (Messager et al. 2016, HydroLAKES, read), filled depressions 7.18 %.

122. **P8 step 4: Smith & Barstad (2004) cannot be fetched** (entry 2026-12-18, P8 tools steps 1–3). J. Atmos. Sci. 61,
  1377–1391; AMS returned 403, and no free copy was found. The guide requires transcribing the constants (τ_c, τ_f, the moist
  stability, the condensation coefficient) from the paper. So the linear orographic rain is not built, and `downscale.py
  --orographic` exits with the reason. *Asked:* put the PDF in the repository (or a path I can read), or name another
  source.
  **Owner, 2026-12-18:** the PDF is in `out/papers/smith2004.pdf`. *Done:* built, entry 2026-12-18 (8) (the result
  is question 129).

119. **P8 step 9: the final Earth run lacks the station fields** (same entry). The coupled segments
    (`cases/bench/q56/coupled_t42_c*.toml`, running) keep 12 stations with `precip, tas, sfcwind, ts, ps`, hourly; the guide
    asks for at least 20 stations in different Köppen classes with `precip_conv, prsn, gust, clt, cape, pw` as well, and the
    monthly maps have no `ps` (estimated from `psl`, see the entry) and no `prsn`. Options: (a) a separate Earth run from the
    final state with the stations only (hourly, 2 years at T42 is about 2 × 1–1.5 h of the 8-thread machine, over the 1-hour
    limit, so it needs your go-ahead); (b) calibrate on what the run has (no convective share, CAPE or column water as
    predictors: the SPEC predictors cannot all be used). Recommended: (a), after the coupled segments end.
    **Owner, 2026-12-18:** the fields go into the final Earth year (Opus 1 adds them before it runs); the exact list, today:
    - **Stations** (hourly, `station_every = "1h"`): the 36 stations of `docs/plans/p8_step9_stations.toml` (a fragment to paste into the final Earth case; outside `cases/`, which the viewer parses as whole cases), in 20 Köppen
      classes, all on model land at T42. They were chosen, and split into fit and score halves, before any output at
      these points was looked at. The blocks paste as they are.
    - **Station fields** (39): every field of SPEC.md §9.3.4 that the code has (SPEC P8 item 1: "all fields of §9.3.4"),
      plus `cape` and `pw` for the generator's predictors:
      `tas, huss, uas, vas, sfcwind, gust, ts, ps, psl, precip, precip_ls, precip_conv, prsn, evap, shf, lhf, tauu, tauv,
      rsdt, olr, asr, rsds, rlds, rlus, clt, cl, snw, sic, sit, mrso, mrro, tos, uo, vo, zos, land, orog, cape, pw`.
      - The first list of the day had 16 fields. I corrected it the same day, after reading §9.3.4: it is a table of
        names, and "all fields" means all of them.
      - Not in the code, so not on the list: `rsut` (it is `rsdt − asr`), `rsus` and `snc`. This is a gap in the model
        output, not in the list.
      - `cl` is per level (26 values per station and hour).
    - **Monthly maps to add** to `[climatology] maps` (the final case's list has the rest): `ps, prsn, sfcwind, shf, rsds,
      rlds, rlus, sfc_net, t500`.
      - `ps`: the lapse rate (now estimated from `psl`) and the step 4 stability.
      - `prsn`: the snow line and the glacier mask.
      - `sfcwind`: the wind layer.
      - `shf`: with `lhf` (saved), the available energy for Priestley & Taylor over land. `sfc_net` is the flux into the
        ground, so Rn − G = shf + lhf.
      - `rsds, rlds, rlus, sfc_net`: a check of that balance.
      - `t500`: the moist stability between 850 and 500 hPa for Smith & Barstad.
    - Wind roses use the hourly `uas, vas` of the viewer's year (`weather.rs`), which is already planned.
    - **Checked** (2026-12-18): the final case with this list, at T21 for 2 days in a scratch folder, 39 s on 2 threads.
      It wrote all 39 station series at 36 stations and all 9 monthly maps, finite and in physical ranges (station ps
      657–1020 hPa, tas 233–309 K, gust ≤ 18 m/s; monthly t500 228–274 K). The station output is about 160 MB per
      model year. The first station record (t = 0, before the
      physics' first step) is zero for the physics diagnostics, so the tools drop it.
    - Not asked: `snc` (not in the code; the snow line uses `snw`).

115. **P10: a rule by which old sea floor sinks** (entry 2026-12-18 (2), step 3; numbered 111 there, renumbered by the
    owner: 111 was taken). **Owner, 2026-12-18:** build nothing yet; after the PR of questions 112 and 113, option (b)
    as its own PR, then measure the ages again; (c) only if more than 5 % of the sea floor is still older than 200 Myr,
    and ask first. At 500 Myr 23–32 % of the ocean is older than 200 Myr (Earth 0.22 % older than 180 Myr), 75–93 % of it on the plate of
    its nearest coast, half more than 1000 km from any boundary; at 1 Gyr the oldest is the start's (1090–1275 Myr).
    Sources: Stern & Gerya 2018 (Tectonophysics, doi:10.1016/j.tecto.2017.10.014, read): subduction starts by induced
    nucleation (polarity reversal after an arc collides) or spontaneously by transform collapse (Izu–Bonin–Mariana) or
    plume-head margin collapse; **passive-margin collapse is "not well supported by natural observations"**, no Cenozoic
    subduction zone began at a passive margin (one possible exception), and Cloetingh et al. 1989 (cited there): a
    margin not turned convergent in its first 20 Ma becomes ever less likely to. Wilson 1966 (doi:10.1038/211676a0)
    proposed oceans closing; Nikolaeva et al. 2010 (doi:10.1029/2009JB006549, abstract only) find passive margins
    stable, overthrust or subducting by thermal age and mantle density. Options for the split made to keep the number of
    plates: (a) the owner's example, along the oldest passive margin, closing (passive-margin collapse: the review's
    least supported mode); (b) **transform collapse**: a cut through the sea floor along its largest age step next to
    the oldest sea floor, the old side sinking under the young (the best-documented spontaneous mode); (c) (b), and
    where it reaches a continent, the trench then migrates into the old basin (as the review's STEP-fault examples,
    Scotia, Gibraltar). Expected (estimates, not run): removing the old 0.2 of the sphere over 150 Myr adds ≈ 0.7 km²/a
    subducted (+40 %) and as much sea floor made (toward Bird's 3.4); arcs +0.5 km³/a at today's 0.66 km³ per km²;
    continental area up through arcs (intra-oceanic arcs accreted later at 0.88) and down through more collisions; the
    mean sea-floor age down toward Earth's, so land lower with the same water. Not built.
    **Built 2026-12-19 (entry (8), branch `p10-transform-collapse`):** option (b); acceptance passes; at 500 Myr 0.28 of
    the ocean older than 200 Myr (was 0.33), at 1 Gyr 0.20–0.24: still above 5 %, so option (c) is asked as question 170.

91. **0.3-bar crash on day 6** (entry 2026-12-17 (8)). Ruled 2026-12-17: (a) as a diagnostic (#77) and the CAPE release
    as a key that is off (#78, 8000 J/kg an assumption, not tuned). Open only for ruling 3: whether the release becomes the
    default for every planet, decided after the Earth retuning of questions 53–56 is frozen. Earth T21 measured: global
    rain and cloud effects within the year-to-year spread; tropical land rain −0.21 mm/day and net TOA −0.43 W/m², one
    to two standard deviations, same sign in all three years.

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
    **Owner (2026-12-18, answer to checkpoint 4):** adopt x81 if the gate keeps H1-H3 and N1. **Result: kept (rain 3.386,
    net TOA +3.15); x81 and both keys are the defaults (c7d21f0).** Slab pair and coupled run started (entry 2026-12-18 (2)).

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

Closed: 1 License — MIT. 3 f32 HS asymmetry — accepted as recorded (2026-11-18). 5 Courant
trigger — replaced (2026-11-18). 6 APE westerlies — known limitation (2026-11-23). 7 P2 bistability — both branches hold at 1361 W m⁻² from a proper cold start (2026-11-24); sweep (record) once the knobs are frozen. 8 P2 G, sea ice
— restated, met (2026-11-18). 9 P3 ranges — vs RRTMG, met (2026-11-18). 10 P3 drift — closed
(2026-11-23). 11 CO₂ term — forcing error accepted, band off (2026-11-22). 12 Equilibrium test —
10-year version, ±0.3 W m⁻² (2026-11-21). 14 Decisions of 2026-11-23 — record, history file. 15 T21 shape row — option (a) with a
control gate (2026-12-04); both gates pass (2026-12-05). 16 P7 numerical safety — adopted as the first item of P7 (2026-12-05). 18 P5 NH snow row — recorded limitation, record complete (2026-12-05). 17 P2 slab50 equilibrium — closed as recorded, rows pass (2026-12-06). 19–22, 24–31 P6a and the energy balance — closed with P6a (2026-12-12) and P6 (2026-12-15). 33–35, 37, 38 P6b runs, friction and Munk — answered (2026-12-13/14). 40 P6b close — (a), closed with four rows not met (2026-12-15). 39 red-star suspects — closed as sized, the gap is cloud (2026-12-15). 42 Linsenmeier obliquity 90° — recorded NOT MET, stays on the P7 list, envelope unchanged (2026-12-15). 48–50 NCAR note, 2600 K, the Sun's spectrum — closed (2026-12-16). 52–55 G1a row 11, the Sun's surface row, the cover rules, cost — recorded NOT MET or accepted (2026-12-16). 92 zigzag aloft at 0.3 bar — (a) leave it, a known limitation (2026-12-18). 114 invented storms — go, built (2026-12-18). 111 the tested range — told, not refused; 0.5–3 bar (0.3–3 with the release as default), global-mean T_s 285–302 K, widened only by full-physics runs recorded inside the published spread (gray runs and failed benchmarks listed, not widening; owner correction the same day), no per-cell limit, no start-time estimate; one table `docs/tested-range.md` (2026-12-18).

## Closed on 2026-12-31 by question 447

Moved unchanged from `docs/progress.md`, each with its closing line; the answer in full stands in `docs/progress.md` under "Question 447".
Links count from the folder `docs/`, as in the file the text comes from.

292. **Would a resistance of plants lower the year's evaporation of land?** (coordinator; entry "2026-12-24 (plant-resistance-year)".) Offline: by 5 to 14 of the 24 W m⁻² excess at 67 s/m; "undecided" by the rule fixed before. *Open:* whether it becomes a repair of its own.
    **Closed (question 447, 31 December 2026):** built since; on Earth years NOT PASSED, off (question 321).

290. **What does the vegetation plan do about land evaporation, and could the tuning use a held vegetation map?** (for the owner, through the coordinator; entry "2026-12-24 (vegetation-tuning-reading)".) Read: no plant resistance planned or built; vegetation raises land evaporation, away from the reference; four ways set side by side in `docs/plans/vegetation-tuning-reading.md`, section 4, without a recommendation. *Open:* which way.
    **Closed (question 447, 31 December 2026):** closed together with 292 and 321 (plants' resistance on Earth years: NOT PASSED, off).

**Decided by the owner on 2026-12-24 (entry "2026-12-24 (24)"): option (a); 237, 238, 239 yes; 149 a better limit yes. Closed the same day: 241, 251, 254c, 262 (entry (34)). Open: 253 (lysimeter authors), 264 (E4n in the tuning's score), 265 and 275 (roughness of bare ground and of snow), 249 (heat from the sea in light wind), and later the switching on and the tuning.** The list as it was put to the owner:
- **Order of work (questions 146, 237).** (a) *Recommended by coordinator and advisor:* repair first, one change at a time, the tuning afterwards as a decision of its own; weeks. Stage 1, offline and single-column: longwave of dry air and doubled CO₂ (four-part pass rule fixed before the fit), and what is chosen under 238 and 239. Stage 2: gate years, one change per step, the two rain forms last, each judged again by the unchanged rule. (b) Tune now with the present physics; a second tuning after the repair. (c) Leave Earth frozen and work on the planets only.
- **238:** separate roughness for heat over the sea (changes SPEC.md §9.4.2). **239:** resistance of drying soil, judged on bare and sparse land only; the plants' part waits for the vegetation milestone.
- **149, not urgent:** a better definition of the cloud-water limit E4, and whether #65 may then be judged once more on its saved year (not blind).
- **234:** the exchange of heat with the ground at night: no repair proposed; it is not the main lever of item 1.
- Planets: Ben 1 has a measured cause (longwave). Items 1 and 9: cause in the air aloft, not found. Item 7: open. P8 stays blocked.

    **Closed (question 447, 31 December 2026):** a known fault, not repaired; it stands on the front page of `docs/progress.md` and goes into the list of known faults of the hand-over of 16 January. 149 and 238 were closed before.

234. **For the owner, with the tuning decision of 26 December: is anything to be repaired in how heat reaches the ground at night?** (entry "2026-12-23 (14)", table "Possible repairs".) Measured: no single exchange law can repair both the locked planet and Earth's nights; for items 1 and 9 the larger fault is in the air, not at the ground.
     No recommendation, as ordered.
    **Closed (question 447, 31 December 2026):** a known fault, not repaired; it stands on the front page of `docs/progress.md` and goes into the list of known faults of the hand-over of 16 January.

289. **Two switches stop the convection. Do the showers, the missing shallow cumulus and the BOMEX column share an origin in them?** (for the coordinator; entry "2026-12-24 (convection-switch)"; reading `docs/plans/convection-switch.md`, accepted by the coordinator.) **Column test done 2026-12-24** (`docs/plans/convection-switch-test.md`, 5b): **common origin refuted by the rule.** Trigger off ends the showers, not BOMEX; the mixing lifts vapour in BOMEX, leaves the showers. But the mixing alone comes in one-step pulses too, because the trigger blocks it in between. *Open:* is anything to follow? No repair is proposed.
     *Note beside it, size not estimated:* CAPE and the level where the parcel stops are taken from plain temperatures. Frierson (2007, sect. 2d) counts the vapour in the buoyancy. So moist air near the ground counts as less buoyant here than in the paper. The test does not touch this.
    **Closed (question 447, 31 December 2026):** a known property, nothing follows; it stands on the front page of `docs/progress.md` and goes into the list of known faults of the hand-over of 16 January.

278. **Convective rain comes in bursts whose period follows the time step. What next?** (for the coordinator, then the owner; entry "2026-12-24 (rain-bursts)".) The longer pair is done: mean rain undecided, final; recorded as limitation 8. No repair of the trigger is proposed. *Open:* the outgoing longwave over the tropical sea depends on the step (+3.9 ± 1.8 W m⁻² at 7.5 min).
     The frozen Earth's radiation balance was tuned at 15 min and may hold only at that step. Is a reading of the balance at the top ordered (both radiations, clear and cloudy sky, cloud water, at both steps)? *Proposed:* yes, before the next Earth tuning.
     **Coordinator, 2026-12-24: yes, before any tuning; time and form to be fixed, no run ordered.** Reason: the longwave repair replaces the radiation that would be read, so a reading now might have to be repeated.
     **Coordinator, 2026-12-24: whether the two forms of rain evaporation (ladder step 3) are read again at 7.5 min stays open** until the series of the step in the column is in (question 285, branch `time-step-convergence`). A ruling of the same evening, "not read again", is taken back.
     **Coordinator, 2026-12-24, after question 285: they are not read again at 7.5 min.** Reason: at half the step each shower keeps its rate and only lasts half as long (`docs/plans/time-step-convergence.md`, 8b), and the evaporation law works on the rate.
    **Closed (question 447, 31 December 2026):** closed for the readings made. Condition: every candidate, the start run and the winner's years of the tuning run at one step (15 min at T42 with 2.4 h), printed in the tuning's report; a run with another step is reported before it is read.

254b. **Is a key wanted that applies the soil factor to the potential evaporation (Milly 1992)?** (for the owner; entry "2026-12-24 (land-soil-resistance, 2)".) Measured: large at a given wetness (13 W m⁻²), 1 W m⁻² over the year. **My recommendation: not now.** It is not the cause of the wet land. The runoff, which comes only from a full bucket and is 0.28 of the rain against 0.39, is the larger candidate and could be looked at together with the vegetation work.
    **Closed (question 447, 31 December 2026):** not now. Nobody has decided against it; it may come back with any repair of land evaporation.

141. **Dry-land rain: which experiment for the next Earth tuning?** (entry "2026-12-22 — Why the model Earth rains too much over dry land"). Measured: the excess is large-scale rain formed
    aloft in imported air; the column is near saturation about three times as often as in ERA5. Not decided: air too humid and cold in general, or rain that never evaporates as it falls.
    Options: **(a)** write rain evaporation from a published scheme (key off, column tests first), then a pair of one-year T42 runs with and without it, the water budget by process saved for the land
    classes (about 2.8 h a run on 4 threads); **(b)** only the budget run with the present physics: shows what keeps the air humid, does not test the evaporation; **(c)** nothing until a new Earth tuning
    is ordered. My recommendation: (a), since it separates the two and the scheme is general physics; it should be judged together with the humidity, which it may make worse. **Open.**
    **Closed (question 447, 31 December 2026):** both parts were ruled and run under question 142.

4. **Earth-gate thresholds of P5/P6** (2026-11-12). Owner (2026-11-23): unchanged until a P5
   scorecard exists with the final physics.
    **Closed (question 447, 31 December 2026):** the thresholds stay as they are.

296. **THAI Ben 1 with the 54-term longwave.** (Subject only.) The text stands only on the branch `investigation-dry-planet` (not in main), `docs/plans/investigation-dry-planet.md`.
    **Closed (question 447, 31 December 2026):** read once, undecided (question 322); the form is put aside.

297. **Do the tilted planets settle, and where does the sign change.** (Subject only.) The text stands only on the branch `investigation-dry-planet` (not in main), `docs/plans/investigation-dry-planet.md`.
    **Closed (question 447, 31 December 2026):** what is left of it stands under P7 item 7 (question 168).
