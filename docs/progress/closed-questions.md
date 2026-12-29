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
    stay in the supported range, but the planetary albedo [run with the fault of the longwave at zero CO2] is 0.26 against 0.53 in Yang et al. (2013).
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
