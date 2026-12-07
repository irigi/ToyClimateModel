# Progress archive: Full history of the owner questions still open (2, 4, 7, 13) and the 2026-11-23 decision record (14); the current ruling of each is summarised in docs/progress.md

Moved unchanged from `docs/progress.md` on 2026-11-23 (old line ranges 2591–2592, 2594–2596, 2618–2621, 2703–2768, 2967–3135, 3136–3278); newest at the bottom. Summary in `docs/progress.md`.

## Open questions for the owner

2. Owner scoping answers are in `docs/design-decisions.md`. Two of them extend the SPEC and
   need a go-ahead before implementation: station time-series output (proposed for M2,
   SPEC §6 addition) and a procedural terrain milestone (after M9).
4. **Earth-gate thresholds** (2026-11-12): the numbers in SPEC.md §9.6 P5/P6 were set from
   judgement of what intermediate-complexity models achieve, before any Earth run exists.
   They are binding for sessions; the owner may want to revise them after seeing the first
   `earth_amip` scorecard (recorded without thresholds at the end of P2).
7. **P2 bistability: one climate, with ice to ~45°** (2026-11-16; P2 acceptance 6).
   - **What fails:** the T21 aquaplanet (slab 20 m, sea ice, seasons, 1361 W/m², 12 years)
     reaches the same climate from both starts (`cases/bench/p2_bistability/`):
     - global T_s 279.3 K and global sea-ice cover 0.29 in both;
     - annual-mean sea ice reaches 42°N (concentration 0.2) and 47°S (0.55), full cover
       poleward of ~52°.
     - So the warm start does not stay ice-free equatorward of 50°, and the ice start does
       not stay ice-covered (it deglaciates in ~4 years).
     - T_s trend over the last 5 years is −0.13 / −0.07 K/yr (warm / ice start).
   - **Figures:** `docs/figures/P2/bistability_1361.png`, `bistability_1361_ts.png`.
   - **Likely candidates** (none tested yet):
     - the uniform TOA reflectance 0.23 (cloud stand-in) applies over sea ice too, on top of
       the ice albedo, so high latitudes absorb too little. Real clouds over ice add little
       to the albedo;
     - no ocean heat transport: the q-flux is zero in this case;
     - gray radiation with the Earth-shaped τ(φ) and no water-vapour feedback; P3 replaces
       it.
   - **Options:**
     - (a) keep the criterion and retest after P3/P4 (radiation, clouds), as for question 6;
     - (b) diagnostic runs, not adopted as a setting: the q-flux on, and the reflectance
       only over open ocean and land. This would be a physics change of the cloud
       stand-in, not tuning;
     - (c) the owner revises the criterion for the gray stand-in physics.
   - **Recommendation:** (b) as data, then (a).
   - **Owner decision (2026-11-18): (a), retest after P4 clouds.** The q-flux pair (below)
     ruled out the ocean heat transport.
   - **Instellation sweep** (acceptance 6 *record*): from the warm state (year 12) at 98, 96,
     94 and 92 % (luminosity scaled), 6 years each, climatology over years 15–18
     (`out/p2/sweep/`, binary f59dd7e). Ice edge = most equatorward latitude with
     annual-mean concentration ≥ 0.15:

     | Instellation | Global T_s | Global ice cover | Ice edge N / S | T_s trend, last 5 yr |
     |---|---|---|---|---|
     | 100 % (bistab_warm) | 279.3 K | 0.29 | 41.5° / 41.5° | −0.19 K/yr |
     | 98 % | 277.5 K | 0.30 | 41.5° / 41.5° | −0.01 K/yr |
     | 96 % | 275.4 K | 0.33 | 41.5° / 41.5° | −0.24 K/yr |
     | 94 % | 272.8 K | 0.37 | 36.0° / 36.0° | −0.44 K/yr |
     | 92 % | 270.3 K | 0.40 | 36.0° / 36.0° | −0.70 K/yr |

     - No run reaches a snowball within 6 years, and the tropics stay ice-free in all of
       them. The 94 % and 92 % runs are still cooling fast, so the freeze point is not
       found. It lies at or above 92 % if those runs keep going, and is undetermined
       otherwise.
     - Recording the transition would need longer runs (≥ 15 years) at 94–90 %. These are
       not started: question 7 is open and its physics may change.
   - **Update 2026-11-18, ocean heat transport on** (option (b), first half; 12 years,
     `out/p2/q7/`):
     - still one climate: warm / ice start 278.8 / 278.6 K, ice cover 0.283 / 0.287, edge
       41.5° in both;
     - the ice start deglaciates in ~4 years, as before;
     - the heat transport is ruled out as the cause.
     - Under semigray radiation without a top reflectance, the P3 aquaplanet has the same
       41.5° edge but then slides colder (question 10).
   - **P4 note (2026-11-18):** with clouds, the 400 ppm slab aquaplanet keeps its annual ice
     edge near 58°, which is what the warm branch needs. The ice-covered start has not been
     run with clouds, so acceptance 6 stays open until step 6 of the P4 completion plan.
   - **Retest after P4 (2026-11-21):** the ice-covered start with the frozen P4 physics
     (`cases/bench/p4_retest/bistab_ice.toml`, 12 years) deglaciates again.
     - The 3 m tropical ice melts in year 1; global T_s goes 248 K (month 7) → 287.3 K
       (year 12), still rising 0.3 K/yr.
     - Years 8–12: ice cover 0.153, edge at 58°N / 53°S.
     - Figure `docs/figures/P4/bistab_ice_start.png`.
     - Candidate cause: bare sea-ice albedo of about 0.5 (CAM6 band values) at low latitudes.
       No code defect found. Still open.
   - **Owner decision (2026-11-23):** the setup is suspect; rerun from a properly cold state
     before P6 (question 14). Not a P4 criterion.
13. **P4: the convective cloud diagnosis gives a strong positive tropical cloud feedback**
    (2026-11-21; P4 acceptance 3 and 4).
    - **Evidence:** entry "P4 completion plan, steps 1–5", diagnosis section, and figures
      `tropical_rh_cloud_vs_T.png` and `tropical_cl_cwp_vs_T.png`.
      - Under 2×CO₂ the tropical layer cloud is unchanged against temperature.
      - The convective cloud, 0.125 ln(1 + P) of each column's instantaneous precipitation,
        falls by half because convection becomes intermittent: median tropical
        precipitation 1.93 → 0.08 mm/day, 99th percentile 36 → 87, CAPE 508 → 1015 J kg⁻¹.
      - Tropical cover falls from 0.70 to 0.57, and the tropical SW CRE weakens by
        24 W m⁻².
    - **Options:**
      - (a) Base convective cloud on a time-averaged convective mass flux or precipitation,
        e.g. a running mean over a few hours kept in the cloud memory, so that it measures
        how often a column convects rather than single steps.
      - (b) Tie anvil and detrained cloud to convective detrainment (the convective top), and
        widen the RH window aloft (RH_c nearer 0.8), with the polar excess handled
        separately (freeze-dry, or a polar-specific term).
      - (c) Look first at why the SBM convection becomes intermittent: CAPE doubles, so the
        trigger or the relaxation time may be the deeper cause.
      - Whichever is chosen: single-column tests, screening with the fixed-SST +4 K pair
        (`cases/bench/p4_feedback/`, about 1 h at T21), then one tuning pass at T42 aiming
        for cover ≥ 0.55, then the gate with longer slab runs (≥ 25 years after a change).
    - **Recommendation:** after the LW refit (question 11): (c) as a diagnostic, then (a),
      which is the smallest change. (b) only if (a) leaves the cover/shape conflict at T42.
      Not choosing anything by its effect on the warming; screening uses the fixed-SST
      feedback as a diagnostic, and the tuning targets stay Earth-only.
    - **Owner decision (2026-11-21): (c) first, with a named suspect.**
      - SBM skips columns with CAPE > 0 where the adjustment would moisten (P_q ≤ 0).
        SPEC.md §9.4.4 asks for Frierson's shallow-convection treatment, which was never
        implemented. Such columns may build CAPE and then fire in bursts.
      - Test: the share of tropical column-steps with CAPE > 0 and P_q ≤ 0 at 400 and
        800 ppm, and the convective vs large-scale share of tropical rain.
      - If confirmed: implement the paper's shallow scheme (fetched, transcribed,
        single-column tests). That closes a spec gap; it is not tuning.
      - If not confirmed: (a), with the averaging time fixed on physical grounds (a few
        hours, anvil lifetime), not tuned.
      - Also compare the mean convective cloud between T21 and T42 Earth runs: a concave
        function of instantaneous rain depends on resolution and time step, which may
        explain part of the T42 cover loss (0.497).
      - (b) on hold; no tuning at T42 until this is settled.
      - Sequence: check that the fixed-SST +4 K pair reproduces the tropical SW cloud term
        (otherwise it cannot serve as the screen); refit CO₂ (question 11); intermittency
        test and the convection fix; screen with the +4 K pair; tune once at T42; gate with
        slab pairs of ≥ 25 years.
    - **Result (2026-11-21/22):** confirmed (P_q ≤ 0 skips 0.66 → 0.81 of tropical
      column-steps, CAPE doubles); Frierson (2007) "shallower" implemented with an SCM
      test, default on (commit 7a78d63). Untuned, it degrades accepted behaviour: APE
      Hadley maximum 16.3 → 4.9 ×10¹⁰ kg s⁻¹ and the equatorial rain peak flattened; Earth
      T42 zonal precipitation correlation 0.820 → 0.663, storm index G 1.90 → 2.04 (fail),
      cover 0.497 → 0.450, net TOA +11.3 W m⁻². It also leaves 17 % of warm-state tropical
      column-steps skipped and tropical cover still falls 0.12 under 2×CO₂.
    - **Owner, choose:** (i) keep shallow on and re-tune (the shallow scheme has no free
      parameters in the paper beyond τ, so the re-tune would be the cloud knobs only, and
      the Hadley/ITCZ change would remain); (ii) shallow off by default and go to (a), the
      running-mean convective cloud with a physical averaging time; (iii) both, judged by
      the +4 K screen rebuilt at about +10 K (the review's suggestion, to reach 300–310 K).
    - **Recommendation:** (ii) now, with (a) and the +10 K screen; keep the shallow scheme
      as an option. Not chosen by its effect on the warming: the reason is the APE and Earth
      precipitation regression.
    - **Owner decision (2026-11-22):** shallow off by default now; test (a) offline first;
      try the reference-humidity treatment on APE; check against the paper; if both fail,
      stop and report.
    - **Result (2026-11-22 afternoon):** shallow "none" by default, regress identical to the
      pre-shallow code. (a) fails offline: a 3–6 h running mean keeps 66–79 % of the
      convective-cloud fall (0–15°: −34 % instantaneous, −21 to −27 % with 3–6 h, −13 to
      −19 % with 24 h). "qref" on APE T21: Hadley 5.5 against 15.6 (shallower 4.7). In the
      paper's slab setup our shallower/qref reproduce Table 1 (Hadley ×0.73 against ×0.74,
      equatorial P ×0.78 against ×0.75), also at T21: the APE collapse comes with prescribed
      SST, not from the implementation, resolution or the boundary layer.
    - **Owner, choose:** (b) anvil/detrained cloud tied to the convective top (with shallow
      off), or tuning the convection knobs (τ, RH_SBM) with shallow on. **Recommendation:**
      (b). The shallow scheme is correct but its prescribed-SST effect on the Hadley cell
      (−70 %) would have to be tuned away through the very knobs that set the ITCZ, and the
      offline test shows the cloud fall is a property of the instantaneous closure on
      intermittent convection, which (b) replaces with a detrainment-based measure. Not
      chosen by its effect on the warming.
    - **Owner decision (2026-11-22 evening):** (b) after a diagnosis; shallow off.
    - **Result (2026-11-22/23):**
      - *Diagnosis held:*
        - tropical net CRE −43.1 against CERES EBAF −14.4 W m⁻²;
        - the convective part carried 85 % of the tropical 2×CO₂ net CRE change;
        - convective in-cloud path 1.3–2.2 kg m⁻².
      - *Scheme:* the Slingo (1987) core + anvil geometry with a capped convective water
        path, implemented as `convective = "anvil"`, off by default.
      - *T21 Earth tuning:* tropical net CRE at best −41.0 (from −51.6). The remaining
        excess is in the RH-based tropical cloud, and the shape row still fails.
      - *+10 K fixed-SST pair:* does not reproduce the tropical cloud loss.
      - *Slab pair with the best variant (25 years, not equilibrated by the trend test):*
        - ΔT 9.61 K against 11.06;
        - but tropical SW cloud term +1.08 against +0.81;
        - the smaller ΔT comes from the 400 ppm state being 6.6 K warmer and ice-free.
      - **The redesign did not reduce the tropical cloud feedback.**
    - **Owner, choose:**
      - (i) measure the convective/stratiform split of the anvil pair (1 year
        `cre_split` from the year-70 restarts, about 20 min) before deciding anything;
      - (ii) treat the RH-based tropical cloud: its 2×CO₂ loss and its too-thick
        present-day state (tropical SW CRE −70 against −44) are now the larger part;
      - (iii) accept the tropical cloud feedback as a limitation of the diagnostic cloud
        scheme, keep "column", and go to the T42 re-tune and the gate with the frozen knobs.
    - **Recommendation:** (i) first, because it is cheap and tells whether (ii) is the right
      target. Then (iii) unless (i) points at a single, published fix: a diagnostic RH
      cloud scheme cannot be expected to produce a well-constrained cloud feedback. Not
      chosen by its effect on the warming.
    - **Owner decision (2026-11-23, review adopted):** (i) plus a diagnostic round (fixed-SST
      factorial on the slab SSTs, Earth low-cloud split, slab pair with ocean heat
      transport); stop and propose.
    - **Result (2026-11-23, entry "review round"):**
      - anvil pair: the stratiform cloud carries 58 % of the tropical net CRE change;
      - frozen pair against its equilibrated 800 ppm state: 51 % stratiform; step 1.3's 85 %
        convective came from an unequilibrated 800 ppm state (rule (ii) would have failed);
      - fixed-SST factorial reproduces 86 % of the slab loss; SST change 79 % (convective
        cloud), CO₂ alone 16–21 % (boundary-layer stratiform cloud);
      - Earth T42: the boundary-layer stratiform cloud (σ ≥ 0.7, mostly σ 0.87, peak at
        5–20°) has a tropical net CRE of −27.7 W m⁻², equal to the excess against CERES (27.9).
      - Heat-transport pair: 400 ppm 306.5 K, not equilibrated; 800 ppm stopped at the humidity envelope (next entry).
    - **Owner, choose:**
      - (iv) implement the Slingo (1987) low cloud (eqs. 6–9: RH cloud suppressed under
        subsidence, inversion-strength boundary-layer cloud), which needs ω in the column
        context; SCM tests; screen with the factorial S400 C400 / S800 C800 and Earth T21
        against the CERES bands; T42 re-tune with the CERES bands as targets;
      - (iii) accept as a limitation, with this attribution, and go to the T42 re-tune and gate
        with the frozen knobs (CERES bands added as targets);
      - optional first, either way: the SST warming/pattern separation run (S400 + uniform
        12.2 K, 400 ppm, ≈ 1.3 h), and the subsidence share of the 5–20° low cloud on saved
        states.
    - **Recommendation:** (iv). It is a published treatment, it targets the cloud layer that
      carries the whole Earth excess, and the paper names this subtropical excess as what
      its ω dependence removes. It is a physics change justified by the Earth CERES bands,
      not by the warming. The convective cloud's SST response stays as it is, and (iv) will not
      remove it: the 2×CO₂ row may stay outside 1.5–6 K. Wait for item 4 before deciding.
    - **Owner decision (2026-11-23, closing the review session): (iv), Slingo (1987) low cloud**
      (eqs. 6–9, option off by default, ω passed to the column physics, SCM tests; L26
      inversion check before tuning; T21 exploratory tuning on the CERES bands and criteria
      1–3, revisiting `rh_crit_surface`; T42 pass aiming at cover ≥ 0.55; then freeze and gate).
      Shallow convection stays off by default. `deep_requires_pt` stays off, recorded as a
      deviation with negligible effect. "anvil" stays off and enters the T42 re-tune only if
      the tropical LW CRE is still short of CERES after the low-cloud change; it is not
      adopted (its 400 ppm aquaplanet, 295.1 K, is outside 283–293 K). The separating run is
      done first, record only. Interpretation adopted: the Earth tropical error is the
      boundary-layer stratiform cloud (an Earth-target defect, hidden in P4's global means by
      too little cloud elsewhere); the tropical 2×CO₂ cloud loss is an SST response; the low
      cloud fix is justified by CERES, not by the warming.
    - **Result (2026-11-23 afternoon, entry "Owner steps 1–3"):** steps 1–2 done (separating
      run: the slab SST pattern carries 85 % of the SST-driven loss, through the stratiform
      cloud; Slingo low cloud implemented, off by default, byte-identical). **Step 3 fails, so
      stopped:** L26 does not resolve the trade inversion (5–20° most stable layer −0.06 K/hPa,
      as over the warm pool); in the stratocumulus decks the ≈ 14 K inversion is spread over
      two layers (σ 0.93 → 0.79), each just past Slingo's zero point, so eq. (8) gives a deck
      cover of 0.09–0.19 at T42 (0.04–0.09 with eq. 9) and none in the trades. The eq. (7)
      subsidence gate is resolved (ω ≥ 0 in 55–91 % of snapshots over the decks).
    - **Owner, choose:**
      - (v) keep Slingo's form and re-derive the eq. (8) constants for L26 — the paper says
        they depend on vertical resolution (p. 923) and gives a second set for another model
        (Slingo 1980, not fetched) — by an Earth target (CERES bands and deck cover); this
        rescales a stability the model barely resolves, so the deck cloud would rest on a
        fitted threshold;
      - (vi) replace eq. (8) by a bulk-stability stratus law (Klein & Hartmann 1993, stratus
        amount linear in θ700 − θ_s; as I recall, NCAR CCM3/CAM3 use it for marine stratus — not verified): LTS is resolved at
        L26 (20–22 K in the decks against 10.5–12 K elsewhere). Needs the paper (HTTP 403 from
        AMS; the owner may have a copy) or the CAM source for the constants; eqs. (6)–(7) stay;
      - (vii) add boundary-layer levels (e.g. 3–4 more between σ 0.75 and 0.95) so that the
        inversion falls in one layer: a dynamical-core and regression change, all accepted
        gates rerun;
      - (viii) eqs. (6)–(7) only (ω-gated RH low cloud, no inversion cloud) as a screen of how
        much of the tropical excess the subsidence gate removes; the subtropical cover, already
        0.33 against about 0.6, would fall further.
    - **Recommendation:** (vi) with eqs. (6)–(7): it uses the stability measure L26 does
      resolve and is the published successor used at similar resolutions; (v) as the fallback
      if the paper cannot be obtained. Not (vii) in P4. Nothing implemented.
14. **Owner decisions of 2026-11-23 closing the review session** (recorded before starting).
    - **Q6** (APE westerlies end at 51°): closed as a known limitation; criterion unchanged.
      It fails the same way with gray, semi-gray, clouds and T63. The Earth jet and
      sea-level pressure rows of P5 are the binding circulation test. No more retests in P4.
    - **Q7** (ice-covered start melts): the test setup is suspect. Verify the initial state
      of `cases/bench/p4_retest/bistab_ice.toml` (3 m bare ice; ocean and atmosphere appear
      to start warm), restart from a properly cold state (mixed layer at freezing, cold
      atmosphere, snow-covered ice) and rerun 12 years when the machine has room. Not a P4
      criterion; does not block P4 or P5; must be settled before P6.
    - **Q10** (aquaplanet drift): closed; the slab aquaplanet with clouds was steady for 30
      years.
    - **Q11** (CO₂ forcing): stays closed as an accepted limitation; the band stays off.
    - **Q12** (equilibrium test): as restated; slab pairs run ≥ 30 years after any scheme
      change.
    - **Q13**: (iv), above.
    - **Criterion 4** (2×CO₂ warming): P4 closes with this row open; the criterion is not
      weakened and its configuration is not changed. P4 is closed when (a) criteria 1, 2, 3
      and 5 pass at T42 after the re-tune, with the CERES zonal bands as added targets;
      (b) the 400 ppm slab aquaplanet is within 283–293 K; (c) the warming is measured once
      with the final settings and recorded with its attribution (convective cloud loss on
      warm SST from the idle-column intermittency of the convection scheme; complete sea-ice
      melt on a slab without ocean heat transport; the semi-gray CO₂ forcing, +8 % / +29 %).
      Nothing is tuned to move the warming. P5 may then start.
    - **Heat-transport slab pair:** record only, into the attribution. It does not change the
      configuration of criterion 4, which is revisited with the P6 ocean together with a
      recheck of the warming.
    - **Convection intermittency and the Hadley collapse with shallow convection:** first
      work item of P5 (its precipitation row already fails, 0.82 vs 0.85); must be resolved
      before P6.
    - **Q4** (P5/P6 thresholds): unchanged until a P5 scorecard exists with the final physics.
    - **Q2** (station series, procedural terrain): no decision now.
    - **Stop and report (do not work around) if:** the L26 inversion check fails; no T21
      variant brings the tropical net CRE within 15 W m⁻² of CERES while keeping P4 criteria
      1–2 and cover ≥ 0.5; the T42 pass cannot meet criteria 1, 2, 3 and 5 together; the 400
      ppm slab aquaplanet leaves 283–293 K with the frozen T42 knobs; anything accepted
      regresses in `scripts/regress`. Machine budget: ≤ 16 threads in total.
    - **Owner decision on the low cloud (2026-11-23 evening, follows 446131e):**
      - Heat-transport pair closed, record only (400 ppm 306.5 K, ice-free, not equilibrated;
        800 ppm failed): no warming estimate, no further heat-transport runs in P4; criterion
        4 keeps its configuration and stays open as decided.
      - Separating run recorded (85 % of the cloud loss follows the slab SST pattern, uniform
        warming +2.2 W m⁻²); it goes to the P5 convection item and the P6 ocean; nothing in
        P4 acts on it.
      - Stopping at the inversion check was correct; eq. (8) is not used.
      - **Option (vi) chosen:** keep the eq. (7) subsidence gate on the RH low cloud; replace
        eq. (8) by the lower-tropospheric-stability stratus law of Klein & Hartmann (1993, J.
        Climate 6, 1587–1606) as a new option value (`low_cloud = "slingo_lts"`), off by
        default, byte-identical when off; the eq. (8) variant stays in the code, off, with a
        doc note that L26 does not resolve it. Rejected: (v); (vii) noted as a candidate for a
        later milestone; (viii) is run as one diagnostic variant.
      - Source: the CAM3 description (Collins et al. 2004, NCAR/TN-464+STR), Rasch &
        Kristjánsson (1998) if needed, and one more try at the 1993 paper. The owner's
        remembered form, min(1, max(0, 0.057·LTS − 0.5573)), is not to be used unverified.
        Transcribe constants, surface θ, ocean-only restriction, vertical placement, humidity
        factor; state which document they come from. If neither source can be fetched, stop.
      - Implementation: maximum with the RH cloud in the same layer; in-cloud water as other
        stratiform cloud; freeze-dry and sigma_min unchanged; SCM tests; knobs in
        docs/tuning.md (published values as defaults, moved only inside a stated range and
        only against CERES). Offline check on the T42 Earth output first; **stop if the decks
        come out under 0.3**.
      - Recorded fact, not a criterion: this law makes low cloud rise with stability, which
        generally rises under warming; its effect on the 2×CO₂ warming is measured once at
        the gate and plays no role in tuning.
      - Then steps 4–8 of the earlier plan: step 4 T21 variants (a) frozen, (b) gate only
        (diagnostic), (c) gate + LTS law with published constants, (d) as (c) with
        `rh_crit_surface` lowered from 0.95 in steps; step 5 the two matching factorial cases
        (diagnostic); step 6 one T42 pass, cover aiming ≥ 0.55, then freeze; step 7 gate;
        step 8 closing entry, then stop. Q7 rerun when the machine has room. Stop conditions as
        above (with the offline deck check replacing the inversion check).
      - **Readings adopted (mine, flagged to the owner):** in (b)–(d) the gated RH low cloud
        uses the existing Sundqvist RH_c profile (`low_rh = "sundqvist"`), so that
        `rh_crit_surface` in (d) acts on the low cloud (with `low_rh = "slingo"` the σ ≥ 0.8
        cloud uses `low_rh_crit` instead); (b) is the new option with the LTS cloud switched
        off by a flag; "the two matching factorial cases" are S400/C400 and S800/C800.
    - **Result of the offline check (2026-11-23 evening): stop condition reached, owner
      choice needed.** Sources: the CAM3 technical note could not be fetched (cesm.ucar.edu
      redirects to www2, HTTP 401 / TLS error; opensky.ucar.edu serves a bot check); the AMS
      PDF of Klein & Hartmann (1993) returned 403 again. **Fetched and read:** the CAM
      implementation, ESCOMP/CAM tag `cam_cesm2_2_rel`, `src/physics/cam/cloud_fraction.F90`
      (`cldfrc`) and `bld/namelist_files/namelist_defaults_cam.xml` (no licence file found
      in the repository; no code copied, constants transcribed). It states
      strat = min(1, max(0, ocnfrac·((θ(k700) − θ_s)·0.057 − 0.5573))) — the owner's
      remembered constants are confirmed — with θ_s = (SST − Γφ_s/g)(p₀/p_s)^κ, only where
      ocnfrac > 0.01 (ocean without sea ice), k700 the level nearest 700 hPa by reference
      pressure; **and a trigger**: the cloud exists only where the most stable adjacent pair
      with the lower level at p ≥ `premib` (750 hPa for CAM4 physics, 700 for CAM5/6) has
      Δθ/Δp < −0.125 K/hPa ("nothing triggers unless a stability greater than this minimum
      threshold is found"; surface pair tried if no level pair qualifies); it is placed in
      the lower layer of that pair, limited by max(RH_k, RH_{k+1}), and combined with the RH
      cloud by maximum. The 1993 paper itself was not read.
    - Offline on the T42 Earth output (`tools/lts_check.py`, `out/p4/slingo/earth_inv_t42`,
      74 snapshots; figure `docs/figures/P4/lts_check_inv_t42.png`, T21 in `…_base_t21.png`):

      | region (T42) | LTS [K] all / peak | law alone all / peak | trigger fires all / peak | CAM form (trigger + RH) all / peak | without trigger (+ RH) all / peak |
      |---|---|---|---|---|---|
      | Peru | 18.6 / 21.7 | 0.50 / 0.68 | 0.29 / 0.54 | 0.17 / 0.37 | 0.50 / 0.67 |
      | Namibia | 18.3 / 19.6 | 0.49 / 0.56 | 0.38 / 0.60 | 0.22 / 0.36 | 0.47 / 0.53 |
      | California | 17.7 / 20.8 | 0.45 / 0.63 | 0.23 / 0.32 | 0.12 / 0.22 | 0.45 / 0.62 |
      | Canary | 16.1 / 19.7 | 0.36 / 0.57 | 0.17 / 0.32 | 0.09 / 0.20 | 0.36 / 0.56 |
      | Australia | 13.3 / 15.9 | 0.22 / 0.35 | 0.14 / 0.12 | 0.03 / 0.05 | 0.22 / 0.35 |
      | trades 5–20N / 5–20S | 12.1 / 12.6 | 0.14 / 0.16 | 0.15 / 0.11 | 0.03 / 0.03 | 0.14 / 0.16 |
      | warm pool | 10.9 | 0.07 | 0.04 | 0.01 | 0.07 |

      T21 is weaker (law alone at peak 0.52–0.58 in the four main decks; CAM form 0.04–0.23).
      Figures (opened): the law alone has clear maxima along the west coasts of the Americas
      and Africa, sharper at T42, and a weaker band at 40–60°N over the oceans; the trigger
      fires mostly over the Southern Ocean (shares 0.6–0.9 at 45–60°S) and in thin coastal
      strips, rarely inside the deck boxes; so the CAM form puts its stratus there and leaves
      the decks at 0.1–0.4. The RH limit barely binds (without trigger ≈ law alone).
    - **Reading:** the law itself gives the expected deck cover (0.5–0.68 at peak, owner's
      expectation about 0.6; trades 0.14–0.16, slightly above the expected 0.05–0.13), but the
      published implementation gates it with a Δθ/Δp threshold of the same kind as Slingo's
      eq. (8), which L26 does not reach in the decks (mean most stable layer −0.11 to −0.126
      at peak). As transcribed, the decks come out under 0.3 (all seasons 0.09–0.22; peak
      0.20–0.37): **stop condition, nothing implemented in the model.**
    - **Owner, choose:** (A) the law without CAM's trigger (cloud placed in the most stable
      layer below 750 hPa as transcribed, RH limit, ocean only) — a stated deviation from the
      CAM implementation, justified by the same resolution argument that set eq. (8) aside;
      recommended. (B) keep a trigger but at a value L26 reaches (e.g. −0.07 K/hPa) — a fitted
      threshold, rejected for the same reason as (v). (C) the CAM form as published — decks
      0.1–0.4; would not reach the owner's expected deck cover.
    - **Owner decision on the form of the law (2026-11-23 evening, follows 6789a02): (A).**
      The stratus law without the stability trigger, everything else as in the CAM source:
      θ_s from the SST, open ocean only (no land, no sea ice), placed in the most stable layer
      below 750 hPa, capped by the humidity there, combined with the RH cloud by maximum; the
      Slingo subsidence gate on the RH low cloud stays. Rejected: (B) fitted threshold, as
      (v); (C) decks at 0.1–0.4. **Stated deviation:** the −0.125 K/hPa trigger is omitted
      because L26 does not resolve layer inversions (same argument as for eq. 8). The
      constants were read from the CAM source and a forum quotation; neither the 1993 paper
      nor the CAM3 technical note was read. CAM is a reference for the formula and constants
      only: code written independently, no source copied. Defaults slope 0.057, intercept
      −0.5573; no trigger knob. Before 3-D: extend the offline check (law alone) to the
      Southern Ocean 45–60°S, North Pacific and North Atlantic 40–60°N, open ocean poleward
      of 60°, and the zonal low cloud against CERES cover by band; stop only if the law gives
      more than 0.8 year-round over a whole band. Then steps 4–8 as before; the deck stop
      condition refers to the law alone and is satisfied. Known limitations for the P4
      closing entry: (1) L26 does not resolve boundary-layer inversions, low cloud rests on a
      bulk-stability regression fitted to Earth's oceans, more boundary-layer levels a
      candidate for later (owner decides); (2) for non-Earth cases the law is an
      extrapolation: from the first exoplanet benchmark on, each benchmark is run with
      low_cloud on and off, both reported, nothing tuned on them; (3) the law is tied to SST
      and open ocean, recheck when the P6 ocean replaces prescribed SST.

    - **Owner decision after step 4 (2026-11-24, follows 852ca60)**, recorded under 13/14:
      (1) the stop was correct; the low-cloud change is adopted for the remaining work: the
      subsidence gate and the stability law with the published constants (slope 0.057,
      intercept −0.5573); the intercept range set by Claude has no source, the −0.65 variant
      is not carried forward. (2) The remaining error is brightness, not amount: clouds less
      bright per unit cover, and more cover. (3) Carry forward only variants with T21 cover
      ≥ 0.56 (frozen knobs gave 0.534 at T21 and 0.50 at T42). Step 4b: a diagnostic on
      variant (c) — (a) the 10°S–10°N SW and LW CRE split by layer group and convective /
      stratiform, LW CRE against CERES; (b) liquid and ice water path by zonal band against
      a fetched observed climatology (tropics, subtropics, Southern Ocean); (c) the cloud
      optics' effective radii and any sub-grid inhomogeneity reduction. Lever by rule: water
      path above about 1.5× observed → extend the `water_max` range downward or add a separate
      cap for convective cloud, the observed water path the stated target; within about 1.5×
      → the plane-parallel inhomogeneity reduction (Cahalan et al. 1994), fetched, off by
      default, byte-identical when off, SCM test; tropical LW CRE short of CERES by more than
      8 W m⁻² → the anvil option may enter. Then one T21 round (Earth AMIP 1 + 1 years, at
      most 8 variants, all logged) from gate + law with the lever, restoring cover with
      `rh_crit_surface`, `rh_crit_upper` downward and a weaker gate within Slingo's values;
      targets CERES bands, criteria 1–2, T21 cover ≥ 0.56. The 15 W m⁻² line is retired:
      after the round, the variant meeting criteria 1–2 with cover ≥ 0.56 and the smallest
      CERES band error goes on to steps 5–8; if none has cover ≥ 0.56, the best-cover
      variant meeting criteria 1–2 goes to T42 and the T42 stop condition decides. Remaining
      tropical excess goes into the closing entry as a known limitation for the P5
      convection item. Unchanged stops: T42 cannot meet 1, 2, 3 and 5 together; 400 ppm slab
      aquaplanet outside 283–293 K; any regression in `scripts/regress`; a source that cannot
      be fetched. Q7: run now in the background (cold start, 12 years). progress.md at 556
      lines is fine (500 was a cleanup target). Rules unchanged; nothing is chosen by its
      effect on the 2×CO₂ warming.

    - **Result of step 4b and steps 5–7 (2026-11-24 evening)** (progress.md entry "Question 13
      after step 4"): diagnostic → water path 2.5× Cloud_cci in 10°S–10°N, rule case 1
      (`water_max` range extended to 1e-4); LW CRE short by 7.5 (< 8, no anvil). T21 round of 8:
      r6 (`water_max` 1e-4, `rh_crit_upper` 0.75) qualified (cover 0.567, band error 9.99).
      Step 5 factorial: tropical net CRE change −14.4 (frozen +18.5), recorded. Step 6 T42 pass:
      cover 0.566, shape row fails. Step 7 gate: T42 criteria 1, 2, 5 and cover met, **shape row
      fails** (no northern storm-track maximum); 400 ppm slab **297.1 K**, ice-free, outside
      283–293 K; 2×CO₂ +3.53 K (800 ppm not equilibrated), recorded with its attribution
      (net CRE −3.73, no sea ice in either state). `scripts/regress`: no regression (APE
      westerlies row −6.85 as before). **Stopped at step 7 on two stop conditions;** options
      in progress.md question 13. Q7 rerun: both branches hold at 1361 W m⁻².
    - **Owner decision after step 7 (2026-11-24, follows 923fb1c):**
      - The stop was correct; r6 is not adopted.
      - "slingo_lts" with the published constants, and the lower water cap, stay as the basis.
      - The T21 cover ≥ 0.56 rule is withdrawn; the +3.53 K is recorded only; Q7 is closed.
      - Option 4 as a screen: A, the polar profile; B, r1, r3 and r5 at T42 1 + 1 years and in
        the 400 ppm slab for years 46–60 from the frozen gate restart; C, the gate with the best
        passer; D, otherwise stop and propose with fetched sources.
      **Result (2026-11-25): none passes, stopped at D.**
      - T42: r3 passes (cover 0.548, shape met, band error 10.19); r1 and r5 fail the shape row.
      - Slab: all three lose their ice and end at 295.6–297.4 K.
      - Step A: the r6 polar increase is upper and middle tropospheric; 8–22 % is above the
        tropopause.
      - At fixed SST the new low cloud adds +14.8 W m⁻² of global net CRE, mostly as tropical
        and subtropical SW.
      - Proposals: EIS (Wood & Bretherton 2006) and a cloud-only −10 to −40 °C phase ramp
        (CAM3); or close with the frozen knobs; or an owner ruling on 283–293 K for this scheme.
    - **Owner decision after the screen (2026-11-25, follows ad03af1), recorded under 13:**
      - Interpretation: the frozen aquaplanet's 288.5 K rested on a tropical net cloud effect of
        −64 W m⁻² against −14 on Earth; the Earth run is the anchor. Nothing is tuned to cool
        the aquaplanet. Criterion 4's 283–293 K is unchanged and not marked met.
      - r3 (`slingo_lts`, `water_max` 1.5e-4, `rh_crit_upper` 0.80) is the candidate. The
        closing condition "400 ppm slab within 283–293 K" is withdrawn; row 4 stays open with
        the owner and is revisited with P6. P4 closes when the T42 Earth AMIP 1 + 5 year gate
        with r3 passes criteria 1, 2, 3 and 5 and row 4 has been measured once on an
        equilibrated pair and recorded.
      - Option 1 (EIS, Wood & Bretherton 2006) is a P5 candidate after the convection item,
        justified by the Southern Ocean cover (0.61 against 0.87); read the paper directly
        before then. Option 3 cannot close P4.
      - Steps: 1 gate with r3 (T42 1 + 5 years; 400 ppm slab continued to the equilibrium
        test, ≥ 30 years after the change; 800 ppm from the same restart; `tools/feedbacks.py`;
        `scripts/regress`); 2 TRACMIP (Voigt et al. 2016) aquaplanet-control T_s across models;
        3 completion-plan step 6 with r3, record only (APE T42, bistability pair, instellation
        sweep); 4 closing evaluation if criteria 1, 2, 3 and 5 hold (r3 as default, closing
        entry, new open question on 283–293 K). Stop and report if the T42 run fails 1, 2, 3 or
        5 (shape row: profile and margin, no further variants), a slab fails or does not
        equilibrate within 45 years, or regress regresses.
      **Result (2026-11-25 afternoon): stopped at step 1 — the T42 shape row fails.**
      - T42 1 + 5 years: criteria 1, 2, 5 and cover (0.545) met. Northern 40–70° maximum
        0.668 at 68.4°, the band's poleward row (0.005 above 65.6°); cover rises monotonically
        from 40°N and stays at 0.65–0.67 to 80°N. In single years the maximum is local at 65.6°
        in 2 of 5 years. The screen's pass (1 + 1 years) rested on year 2 alone.
      - Slab pair (both equilibrated, ice-free): 400 ppm 295.62 K, 800 ppm 298.57 K, 2×CO₂
        +2.96 K (implied 2.84 K); cloud terms negative (SW CRE −1.11 W m⁻² K⁻¹, mostly 30–60°).
      - `scripts/regress`: no regression. TRACMIP AquaControl 290.4–300.7 K, median 295.1 K.
      - Step 3: cold start stays ice-covered (record); APE T42 not run; sweep stopped after
        about one model year. Step 4 not done; code defaults unchanged.
    - **Owner decision after the r3 gate (2026-11-25 evening, follows a526a57), recorded under
      13 on 2026-11-26:**
      - Interpretation: the stop was correct; the shape row fails as measured and is not ruled
        met (northern maximum on the edge row, local in 2 of 5 years). Row 4 with r3 is
        recorded, not marked met: 400 ppm 295.62 K (ice-free, equilibrated), 2×CO₂ +2.96 K;
        TRACMIP's 290.4–300.7 K (median 295.1 K) goes into the open question on 283–293 K with
        the setup differences; nothing is chosen by these numbers.
      - Owner's reading of the shape failure: the northern polar cap (0.65–0.67) is not the
        outlier; the mid-latitudes are too clear (0.47 at 40.5°N), as is the Southern Ocean
        (0.62 against 0.87). A polar-air treatment would lower the cap and leave both deficits.
      - **Decision: option 3, the EIS law (Wood & Bretherton 2006), brought into P4** (deferred
        to P5 on 2026-11-25). Completion-plan step 4 (polar air) not authorised now; fallback.
      - Step A (existing output only): (a) zonal-mean cover of the r3 T42 run against an
        observed climatology, 30–90° both hemispheres: where short, and whether the northern
        cap is above, at or below the observations; (b) EIS law offline next to the LTS law on
        the r3 T42 output, seasonal and annual, for the five decks, trades, warm pool, N
        Pacific and N Atlantic 40–60°N, Southern Ocean 45–65°S, open ocean poleward of 65°,
        then the implied zonal-mean cover change at 45–65°N against 68–80°N. Stop if (a) shows
        the cap, not the mid-latitudes, is the error, or if (b) does not raise 45–65°N
        relative to the cap.
      - Step B: new option value (e.g. `low_cloud = "slingo_eis"`), off by default,
        byte-identical when off; EIS definition, fit and constants transcribed from the paper
        (verify 0.14 + 0.060 EIS); otherwise as "slingo_lts"; SCM tests as for LTS; knobs with
        source and range in docs/tuning.md, published constants as defaults.
      - Step C: T21 Earth AMIP 1 + 1 years, ≤ 6 variants, from r3 with EIS; rebalance only
        with `water_max` and `rh_crit_upper` within range; targets criteria 1–2, cover, CERES
        bands; shape row not judged at T21.
      - Step D: T42 Earth AMIP 1 + 3 years for the best one or two; screen: both storm-track
        maxima interior local maxima on the 3-year mean and in ≥ 2 of 3 single years;
        criteria 1, 2, cover and closure hold.
      - Step E: if a variant passes, the full gate once (T42 1 + 5; slab 400/800 ppm from a
        common restart to the equilibrium test, ≥ 30 years; feedbacks; `scripts/regress`),
        then APE Control T42, bistability pair, instellation sweep (record), closing
        evaluation and entry as specified on 2026-11-25; row 4 re-measured once.
      - Stop and report if: step A fails as described; no T21 variant meets criteria 1–2 with
        cover ≥ 0.51; no T42 variant passes the screen, or the 5-year gate fails 1, 2, 3 or 5
        (then zonal profile, margin and a read polar-air source as the next option; no further
        variants); a slab fails or does not equilibrate in 45 years; regress regresses.
      - Record for P5 (no action): tropical net CRE −41.4 against −14.4 with r3; tropical cloud
        phase liquid 4.1× and ice 0.17× Cloud_cci with the right total (goes with the
        convection item, phase of convective condensate).
      **Result (2026-11-26): stopped at step A, (b) fails.** W&B (2006) read in full (author's
      copy); CF = 0.14 + 0.060 EIS verified; RH0 0.8 is the paper's assumption. (a): r3 short
      against CERES EBAF Ed4.1 from 30° to 77° in both hemispheres (−0.14 to −0.17 at 32–57°N,
      −0.24 to −0.30 over the Southern Ocean); northern cap also below CERES (−0.03 to −0.09);
      (a) passes. (b): EIS raises the 68–80°N cover by +0.013 and 45–65°N by +0.006 (law
      +0.053 / +0.039), robust to the estimate and to +1.2 K in EIS; cause: small Γ_m over the
      cold summer Arctic Ocean (EIS 15.6 K). Southern Ocean law 0.18 → 0.35 but cover +0.02
      against a 0.25 deficit. Options in docs/progress.md (polar air; EIS with a waiver;
      diagnose the mid-latitude deficit, incl. freeze-dry; ruling).
      **Owner decision after step A (2026-11-26, follows ee43b8e), recorded before starting:**
      - Interpretation: the stop was correct. EIS is not adopted in P4 (option 2 refused): it
        does not fix the shape row and moves zonal cover by ≤ 0.02; it stays a P5 candidate
        for the Southern Ocean and the trades; `tools/eis_check.py` is kept. The polar-air
        fallback (option 1) is refused for now (the cap is below CERES; lowering it would pass
        the row by adding an error). What matters: cover is short by 0.14–0.30 over 30–77° in
        both hemispheres, a deficit of the humidity-based cloud, not of the stratus law.
        Lowering `rh_crit_surface` 0.95 → 0.80 changed nothing (step 4, variants d), so
        something else removes the low cloud. Suspects, both untested: freeze-dry
        (mid-latitude winter air near 3 g/kg; CAM's level never verified) and the subsidence
        gate (removes RH low cloud wherever air sinks, including cold air behind fronts).
      - **Decision: option 3, diagnosis, with limited authority to act.**
        Step 1: fetch a low/middle/high cover climatology (CALIPSO-GOCCP or ISCCP; name exactly
        what was fetched or say nothing could be); compare with r3 by band over 30–77° using
        `cl_split`; if nothing can be fetched, continue. Step 2: verify freeze-dry against
        CAM's `cloud_fraction.F90` (threshold, floor, levels, surface types) next to our code;
        compare only. Step 3: toggle runs, T21 Earth AMIP 1 + 1 years from r3, saving humidity
        and cloud by level, ≤ 6 runs, diagnostics only: a r3; b freeze-dry off; c subsidence
        gate off (stability law kept); d both off; e as (c) or (d), whichever restores more,
        with `rh_crit_surface` 0.85; f free if steps 1–2 point elsewhere (reason stated first).
        Report per run: zonal cover vs CERES by band; cloud fraction by level at 40–60°N,
        40–60°S, 68–80°N, winter and summer; criteria 1–2; tropical net CRE. Step 4: act only
        within limits — correct freeze-dry to its source if it departs (a correction, SCM test,
        tuning-log entry); knob values inside logged ranges for the CERES cover and band
        targets. Anything else (switching freeze-dry or the gate off, restricting either by
        latitude or surface, new ranges, new schemes) needs the owner. With a variant inside
        the limits that brings 32–57°N cover within 0.08 of CERES at T21 and meets criteria
        1–2: T42 1 + 3 year screen (step D, same rule), then if it passes the full gate and
        closing (step E).
      - Stop and report if: no toggle restores mid-latitude cover (report level profiles and
        the RH distribution at 40–60° against RH_c); the lever that works is outside the step 4
        limits; the T42 screen or gate fails as before; a slab run fails; regress fails.
      - ≤ 16 threads. Nothing chosen by the 2×CO₂ warming or the aquaplanet temperature.
      **Result (2026-11-26 day): stopped at step 3, no toggle restores mid-latitude cover.**
      Step 1: CALIPSO-GOCCP v3.1.2 (`MapLowMidHigh330m_200606-201803_avg`, fetched): the
      deficit is low cloud (raw model low below GOCCP in every band, 32–57°N 0.25 vs 0.34,
      45–60°S 0.43 vs 0.60); middle and high cloud at or above GOCCP poleward of 45°. Step 2:
      freeze-dry departed from CAM `cldfrc` (also reduced the stratus; σ 0.75 instead of
      p ≥ `premib` 750 hPa); corrected, SCM tests, tuning log. Step 3 (T21, 32–57°N cover −
      CERES): a −0.170, b −0.166, c −0.147, d −0.136, e −0.123 (fails criterion 1), f
      (corrected freeze-dry + `rh_crit_surface` 0.75) −0.152. Winter boundary layer at 40–60°
      sub-saturated (median RH 0.67–0.73 at σ ≥ 0.93, 1–11 % above RH_c); freeze-dry acts
      mostly poleward of 68°; the gate costs 16 W m⁻² of tropical net CRE. Options in
      docs/progress.md (BL humidity diagnosis; subgrid-variability low-cloud scheme; gate
      restriction; ruling).
      **Owner decision after the diagnosis (2026-11-26, follows 71aa0a8), recorded before
      starting:**
      - Push the branch first (done).
      - Interpretation: the stop was correct; the freeze-dry correction to the source is
        accepted; the frozen-knob gate numbers of 2026-11-21 predate it, are marked so and not
        rerun. The mid-latitude deficit is low cloud (GOCCP) and its cause is not in the cloud
        scheme: the boundary layer is too dry (winter median RH 0.67–0.73 at σ 0.93–0.99;
        lowest-level ocean RH 0.70 ± 0.08 against 0.80 ± 0.07); no cloud knob or switch
        reaches it. Two facts point below the clouds: global precipitation 3.2 mm/day against
        about 2.7 (verify against GPCP), and the lowest-level RH equals `rh_ref` = 0.7.
        Hypothesis (untested): convection fires often in mid-latitude winter air over the
        ocean and relaxes the boundary layer toward 0.7, drying it and driving extra
        evaporation. Alternative: boundary-layer mixing too deep or strong.
      - Decisions: options 2 and 3 refused (a scheme making cloud at lower RH would cover a
        humidity error; the gate restriction gains ≤ 0.034). Option 4: the shape row is not
        ruled met and P4 does not close with it open. Option 1 taken and widened. **Plan
        change:** the convection work item that was to be the first item of P5 is done now,
        inside P4; P5 starts only after P4 closes with the final convection and clouds;
        recorded in the P4 state section and the status table; SPEC.md not edited, criteria
        unchanged. r3 with the corrected freeze-dry is the working cloud configuration; no more
        cloud tuning until the humidity question is answered.
      - Next step, diagnosis only, then report. Step 1: fetch and name a near-surface ocean RH
        climatology, GPCP and an ocean evaporation / latent-heat climatology; compare with r3
        by band (tropics, subtropics, 40–60° both hemispheres, by season): near-surface RH,
        evaporation, precipitation, convective share; say what was not fetched. Step 2:
        moisture budget of σ ≥ 0.87 at 40–60°N and 40–60°S in winter and in the trade belts
        from one T21 Earth AMIP year with the tendencies saved (evaporation, mixing,
        convection, large-scale condensation, advection), plus convection frequency,
        skipping, parcel start level and mean boundary-layer depth. Step 3: T21 Earth AMIP
        1 + 1 year toggles, ≤ 5, logged: a reference; b `rh_ref` 0.8; c convection not
        allowed to modify the lowest one or two levels (or the nearest switch; say which);
        d mixing weakened or depth capped (one change, stated); e free with the reason stated
        first. Report per run: near-surface RH by band against step 1, E and P, low cover
        against GOCCP and CERES, criteria 1–2, tropical net CRE, Hadley strength, P5
        precipitation pattern correlation. Step 4: reread Frierson (2007) on the reference
        humidity and the boundary layer; find how at least one other published simplified-
        physics model treats this (compare only); list candidate fixes with a read source and
        their rerun cost for accepted milestones (P1–P3). Then stop: implement no fix, change
        no default.
      - ≤ 16 threads; rules unchanged; nothing chosen by the 2×CO₂ warming or the aquaplanet
        temperature.
      **Result (2026-11-26 afternoon): diagnosis done, stopped as instructed.** Observations:
      ICOADS 2° `rhum` (1991–2020), NCEP σ 0.995 RH, NCEP LHF, `prate`, `cprat`, GPCP v2.3;
      OAFlux not reachable; no observed convective share. Global P: GPCP 2.69, model 2.92 (T21)
      / 3.20 (T42). Near-surface ocean RH 0.05–0.15 below ICOADS, worst in winter at 40–60°
      (0.700 / 0.673 vs 0.802 / 0.819); winter E +33 % / +62 % vs NCEP; convective share at
      40–60° 0.57–0.68 vs NCEP 0.16–0.29. Budget σ ≥ 0.87, 40–60° winter: E +3.6 / +3.0,
      mixing −3.7 / −3.9, convection +0.3 / +0.9 (moistens), active 53–61 %, tops 650–680 hPa,
      PBL 1.9–2.1 km. Toggles (32–57°N cover − CERES): a −0.159; b `rh_ref` 0.8 −0.091 (fails
      criterion 2, SW −60.9; Hadley S −33 %); c `keep_lowest` 2 −0.156; d `ri_crit` 0.25
      −0.191; e `deep_requires_pt` −0.149. Hypothesis half right: RH held at `rh_ref` through
      frequent convection above the boundary layer and the mixing, not by direct drying.
      Options in docs/progress.md (raise `rh_ref`; SPEEDY-type boundary-layer trigger and
      closure; P_T criterion; other).
      **Owner decision after the humidity diagnosis (2026-11-26, follows 819e9de), recorded
      before starting:**
      - Interpretation: accepted as stated; the hypothesis was half right. The defect: "deep"
        convection active in 53–61 % of mid-latitude winter samples with tops near 650–680 hPa,
        making 57–68 % of the precipitation there (NCEP 16–29 %, itself a model product),
        holding the air above σ 0.87 at `rh_ref` and raining out what the mixing brings up;
        evaporation 33–62 % too high, near-surface RH 0.10–0.15 too low. Run b shows the
        direction, not the fix (a third of the southern Hadley cell, lower precipitation
        correlation): convection fires too often, more than what it relaxes to. Choice between
        changing what convection relaxes to (option 1) and when it fires (option 2), decided
        by a screen on Earth targets.
      - Step 1: build, off by default, byte-identical when off, SCM tests first (energy and
        water conservation, no adjustment when the trigger is not met): T, a boundary-layer
        humidity trigger after SPEEDY's description (deep convection only where boundary-layer
        RH exceeds a threshold; transcribe the rule and value 0.9 with the citation; state the
        mapping onto our levels; knob range 0.80–0.90, sources SPEEDY and ICOADS; relaxation
        profile otherwise unchanged; compare only, copy no source). If a primary source for the
        Betts–Miller shallow/deep distinction by cloud depth or top can be read (Betts 1986,
        Betts & Miller 1986, Janjić 1994), report it; do not build it.
      - Step 2: Hadley strength reference (both cells, annual and by season) from NCEP v.
      - Step 3: screen, T21 Earth AMIP 1 + 1 years, cloud knobs at r3, ≤ 6 runs, logged as
        diagnostics: s1 reference; s2 trigger 0.90; s3 trigger 0.80; s4 `rh_ref` 0.8 with
        `deep_requires_pt`; s5 the better trigger with `deep_requires_pt`; s6 free, reason
        stated first. Report: near-surface ocean RH by band and season vs ICOADS; E vs NCEP;
        global P vs GPCP; convective share and convection frequency at 40–60° winter and in the
        tropics; Hadley vs step 2; P pattern correlation; low cover vs GOCCP, total vs CERES;
        tropical net CRE; criteria 1–2 reported, not required.
      - Step 4, the bar (not to be adjusted), at T21: winter ocean RH at 40–60° within 0.05 of
        ICOADS in both hemispheres; global P within 10 % of GPCP; P pattern correlation not
        more than 0.01 below s1; each Hadley cell closer to the reference than s1, or within
        10 % of its s1 value; stable through both years. One passer: continue with it; several:
        highest P correlation; none: stop and report.
      - Step 5, only with an adopted variant, in order: a rerun P1 criterion 5, P2 criteria 2,
        3, 5, 6, P3 criterion 4 (any failure: stop, no cloud work); b cloud rebalance at T21,
        ≤ 6 variants, knobs in logged ranges, targets criteria 1–2, CERES bands and cover,
        GOCCP low cover, Cloud_cci water path; c T42 1 + 3 for the best one or two with the
        2026-11-25 screen rule for the shape row; d if it passes: defaults, new regress
        references, full P4 gate and closing as specified on 2026-11-25.
      - Stop and report if: no variant meets the bar; an accepted P1–P3 criterion fails; no
        cloud rebalance meets criteria 1–2, or the T42 screen or gate fails; a slab run fails or
        does not equilibrate in 45 years. ≤ 16 threads; Earth targets only, every change
        logged; nothing chosen by the 2×CO₂ warming or the aquaplanet temperature; say what
        was not fetched or read.
      - Result (2026-11-26 evening): no variant meets the bar; stopped at step 4.
        - Winter RH 40–60°N DJF / 40–60°S JJA and P correlation:
          s1 0.700 / 0.673, 0.704; s2 0.709 / 0.662, 0.664; s3 0.683 / 0.671, 0.644;
          s4 0.725 / 0.724, 0.630; s5 0.686 / 0.659, 0.622; s6 (trigger 0.90 + `ri_crit`
          0.25) 0.782 / 0.797, 0.627.
        - The trigger cuts winter convection to ≤ 1.3 % with no RH gain, and switches off
          tropical convection (share 0.12).
        - Options in docs/progress.md question 13.
    - Owner decision after the convection screen (2026-11-26, follows 8b0c923):
      - Interpretation:
        1. The stop was correct, and so was the change to the Hadley measure. The bar stays.
        2. The SPEEDY-style trigger is not adopted and stays off. Firing frequency is not the
           cause of the dry boundary layer, and 0.9 does not map onto our levels. `rh_ref`
           stays at 0.7; `deep_requires_pt` stays off. No further convection variants for
           now.
        3. Established: only the mixing depth moves the winter near-surface RH (run d, s6),
           and with it global precipitation comes within 10 % of GPCP. Not explained: why
           low cloud does not follow the moisture, and why every variant moves summer rain
           into 10–30°N.
        4. Vertical resolution has now limited six separate results (trade inversion, Slingo
           eq. 8, CAM trigger, the identical gate variant, EIS placement, cloud forming above
           the moist layer). It is tested directly below, as a diagnostic.
      - Step 1, analysis of existing output only (s1–s6, run d, r3 T42):
        a. Precipitation: JJA and DJF maps of each variant minus s1 and minus GPCP. For
           10–30°N in summer: land against ocean, convective against large-scale, and whether
           the extra rain is fed by local evaporation or by moisture convergence. Is it the
           same regions in every variant? The year-to-year spread of the pattern correlation
           from the multi-year runs available, so that differences of 0.04–0.08 after one
           year can be judged.
        b. Humidity profile: fetch NCEP (or another named reanalysis) RH on pressure levels
           and compare s1, d and s6 at 40–60°N and 40–60°S in winter and in the trade belts:
           RH and q at each of our levels up to 600 hPa. Where does the model leave the
           observations: at the surface, at 925, at 850?
        c. Boundary-layer depth: model mean and distribution by band and season against a
           published climatology that can be read (name it; say if none was found).
        d. The current `ri_crit` default and its source, and which published values exist
           (sources read).
      - Step 2, diagnostic runs, T21 Earth AMIP 1 + 1 years, at most 5, all logged. Cloud
        knobs at r3 with the corrected freeze-dry; convection at defaults.
        - v1 `ri_crit` at the intermediate published value between the default and 0.25
          (skip if there is none);
        - v2 more boundary-layer levels: about twice the levels below σ 0.8, the levels
          above unchanged; if the level set is not configurable without code changes, do not
          build it, report what it would take, and skip v2 and v3;
        - v3 v2 with `ri_crit` 0.25;
        - v4 and v5 free, reason stated before running, informed by step 1.
        - Report the same table as the screen, plus low cover by band against GOCCP, cloud
          fraction by level at 40–60° in winter, and the step 1b profile for each run. For
          v2 and v3 also the time step used and the run time against s1.
      - Then stop and report: the tables, what explains the precipitation shift, whether
        resolution or mixing depth controls the low cloud, and for each candidate route the
        list of accepted criteria that would have to be rerun (for more levels: all of them,
        with an estimate of the machine time). Implement no fix and change no default.
      - Not in this step: no T42 runs, no slab runs, no cloud tuning, no gate. Row 4 and the
        shape row stay as recorded. At most 16 threads; rules unchanged; end with a
        docs/progress.md entry with the measured numbers.
      - Result (2026-11-26 late evening): step 1 done and v1–v5 run; stopped as instructed.
        - The summer rain shift is north-west Pacific ocean rain fed by convergence, growing
          with near-surface moistening and reversed at L32.
        - Single-year P correlation noise is estimated at std 0.011.
        - Near-surface RH is set by `ri_crit`, not by the levels.
        - Low cloud follows neither.
        - L32 tropical net CRE is −26.8 (net TOA +11).
        - Options in docs/progress.md question 13.
    - **Owner decision after the level and mixing runs (2026-11-27, follows b8f6d65), as given:**
      - Interpretation:
        1. Route A (`ri_crit`) is not adopted. It fixes near-surface RH and the precipitation
           total, but removes cloud at 690–780 hPa, strengthens the monsoon shift and loses
           pattern correlation in every run. `ri_crit` stays at 1. It may return later in
           combination; not now.
        2. Route B is not adopted yet, but v4 is the first run that moves two long-standing
           errors the right way at once: tropical net cloud effect −26.8 (s1 −39.8, CERES
           −14.6) and precipitation correlation 0.722 (s1 0.704), with the monsoon shift
           reversed. Its net TOA of +11 is expected when the tropics get dimmer and nothing is
           rebalanced; it also leaves room for the mid-latitude cloud that the albedo limit
           blocked before (runs c–e of 2026-11-26).
        3. Two things must be known before 35 hours of reruns and a SPEC amendment: why v4
           works, and whether it holds at T42.
        4. Option 1 (offline check of the near-surface cloud thresholds) is authorised.
           Option 4 (park) is the fallback if the steps below do not confirm v4.
      - Step 1 — why v4 works, from existing output (s1, v2, v4): tropical cloud by level,
        cloud water path, SW and LW cloud effect by layer group and by convective /
        stratiform, s1 against v4. Is the gain physical (cloud and humidity placed
        differently, convection tops, the 787 hPa layer resolved into moist and dry parts) or
        arithmetic (the same single-layer cloud now sits in a thinner layer and so carries
        less water)? State which, with the numbers. Humidity and temperature profile
        600–900 hPa in the trade belts and the north-west Pacific in summer, s1 against v4
        against NCEP. State the L30 and L32 level sets and how they were chosen.
      - Step 2 — offline cloud-threshold check (existing output, no runs): for 40–60°N and
        40–60°S in winter, with the model's RH and q at each low level, and again with the
        NCEP profile substituted: the low cover the scheme gives as a function of
        `rh_crit_surface` (0.75–0.95), with freeze-dry on and off, and with the gate on and
        off. Against GOCCP low cover. Answer: with observed humidity, would the scheme as it
        stands make the observed low cloud? If not, which threshold prevents it?
      - Step 3 — confirmation runs, in parallel: a. T42 L32, Earth AMIP 1 + 1 years, r3
        clouds with the corrected freeze-dry, nothing rebalanced. Report against the r3 T42
        L26 run (first year after spin-up of that run, for a like-for-like comparison):
        criteria 1, 2, 3 and 5, zonal cover and the shape row, CERES bands, tropical net cloud
        effect, the precipitation correlation against GPCP, Hadley cells, jets, near-surface
        RH, stability and run time. b. T21 L32, Earth AMIP 1 + 1 years, at most 4 cloud
        variants within the logged ranges, aimed at using the TOA room for mid- and
        high-latitude low cloud (informed by step 2). Targets: criteria 1–2, cover by band
        against CERES, low cover against GOCCP, tropical net cloud effect. Diagnostics;
        nothing adopted.
      - Then stop and report: tables for steps 1–3, and a recommendation on route B with the
        proposed level set and its justification; the exact SPEC.md wording that would have
        to change ("T42 L26" in P1 criterion 5 and the P4 gate, and anywhere else), as a
        proposal only (do not edit SPEC.md); the list and machine time of the reruns. Change
        no default.
      - Stop early and report if step 1 shows the v4 gain is arithmetic only, or the T42 L32
        run is unstable or needs a shorter time step.
      - At most 16 threads. Rules unchanged; nothing is chosen by the 2×CO₂ warming or the
        aquaplanet temperature. End with a docs/progress.md entry with the measured numbers.
      - Result (2026-11-27): stopped early as the decision's first stop condition requires.
        - The v4 tropical CRE gain is arithmetic. Halving the low-layer cloud water of s1
          (what an L32 layer carries) reproduces 93 % of it. The cause is the
          thickness-proportional water of the single-layer stratus, plus the LTS level moving
          from σ 0.696 to 0.721.
        - Step 2: with NCEP daily humidity the r3 scheme makes 0.21 / 0.22 winter low cover at
          40–60°N / S (model humidity 0.34 / 0.37, GOCCP 0.50 / 0.58). Only freeze-dry off,
          gate off and RH_c,s 0.75 together reach 0.42 / 0.48.
        - The T42 L32 and L26 runs were stopped at days 105 / 110; 3b was not run; route B is
          not recommended.
        - Options in docs/progress.md question 13.

---

Moved unchanged from `docs/progress.md` on 2026-12-01 (old line range 2717–3109): question 13 with all its rulings and results from 2026-11-23 to 2026-12-01, before the owner decision of 2026-12-01 that hands P4 over to P5.

13. **P4: tropical cloud response and the Earth low-cloud excess.** Latest rulings (2026-11-23):
    low cloud by option (vi)/(A), `low_cloud = "slingo_lts"` (Slingo eqs. 5–7 gate + the Klein &
    Hartmann stability stratus without CAM's trigger), then T21 variants (a)–(d), diagnostic
    factorial cases, one T42 pass, freeze, gate, closing entry, stop. P4 closes with criterion 4
    open when criteria 1, 2, 3 and 5 pass at T42, the 400 ppm slab aquaplanet is within 283–293 K
    and the warming is measured once and recorded with its attribution; nothing is tuned to move
    the warming. Stop and report if: no T21 variant brings the tropical net CRE within 15 W m⁻² of
    CERES while keeping criteria 1–2 and cover ≥ 0.5; the T42 pass cannot meet criteria 1, 2, 3
    and 5; the 400 ppm slab aquaplanet leaves 283–293 K; `scripts/regress` regresses. Convection
    intermittency is the first work item of P5. Known limitations for the closing entry are in
    question 14 of the history file.
    **Result after step 4b (2026-11-24 evening): stopped at step 7** (entry above). r6 met
    criteria 1–2 with T21 cover 0.567 and went through steps 5–7 unchanged. T42 gate: criteria
    1, 2, 5 and cover met, band error 8.72 (frozen 11.48), tropical net CRE −36.3 (CERES −14.4);
    **the shape row fails**: northern cover rises monotonically to the pole, with no storm-track
    maximum. **The 400 ppm slab ends at 297.1 K** (ice-free; frozen knobs 288.5 K with ice to
    58°), mainly from +7.1 W m⁻² of LW CRE, largest at the poles. 2×CO₂ +3.53 K, recorded only.
    `scripts/regress` shows no regression. Both failures sit at high latitude and come with the
    extra upper cloud of `rh_crit_upper` 0.75 (not separated by a run). **Owner, choose:**
    (1) one separating T21 slab + Earth pair, r6 with `rh_crit_upper` back at 0.90
    (diagnostic), then decide; (2) authorise the completion-plan step 4 physics change (a
    published treatment of cold, dry polar air, SCM tests) and rerun steps 6–7 with r6;
    (3) close P4 with the frozen 2026-11-21 knobs (cover 0.497) as decided before;
    (4) take a round variant with less upper cloud (r1/r3, T21 cover 0.527/0.543) to T42,
    which needs the ≥ 0.56 rule relaxed.
    **Owner decision after step 7 (2026-11-24, follows 923fb1c):** the stop was correct; r6
    not adopted; the low-cloud scheme and the lower water cap stay as the basis; the T21
    cover ≥ 0.56 rule is withdrawn; the +3.53 K is recorded only; Q7 closed. Option (4) as a
    screen: A polar profile (record); B r1, r3, r5 at T42 1 + 1 years and in the 400 ppm slab
    for years 46–60. Pass = T42 criteria 1, 2, cover ≥ 0.51 and the shape row, plus a slab that
    keeps ice, 283–293 K and no melting trend. C: gate with the passer that has the smallest
    band error. D: if none passes, stop and propose with fetched sources. No new variants.
    **Result (2026-11-25, entry above): none passes, stopped at D.**
    - **T42:** r3 alone passes (cover 0.548, shape met, band error 10.19). r1 and r5 fail the
      shape row.
    - **Slab:** r1, r3 and r5 all lose their sea ice and end at 296.0, 295.6 and 297.4 K.
    - **Step A:** the r6 polar increase is 60–69 % upper-tropospheric and 14–27 % middle;
      8–22 % is above the tropopause (170–190 hPa).
    - **Cause of the slab warming:** at fixed SST the new low cloud itself adds +14.8 W m⁻² of
      global net CRE, of which SW +10.0 is in the tropics and subtropics and the poles add only
      +3.5 to +4.5. The frozen aquaplanet's 288.5 K rested on a tropical net CRE of −64.
    **Owner, choose:**
    (1) EIS in place of LTS in the stability law (Wood & Bretherton 2006, fetched;
    CF = 0.14 + 0.060 EIS). It adds midlatitude and Southern Ocean low cloud below σ 0.8 only,
    with SCM tests and a T21 round.
    (2) A cloud-only liquid/ice ramp of −10 to −40 °C (CAM3, Collins et al. 2004 Eq. 4.132,
    fetched). It brightens cold low and middle cloud without adding cover.
    (3) Close P4 with the frozen 2026-11-21 knobs (cover 0.497) as decided before.
    (4) Rule on criterion 4's 283–293 K for this scheme: with Earth's tropical CRE moved toward
    CERES, every variant of this scheme tested so far puts the aquaplanet above 293 K.
    No published rule removing cloud above the tropopause was found (CAM3, ECHAM5).
    **Owner decision after the screen (2026-11-25, follows ad03af1):**
    - The Earth run is the anchor: the frozen aquaplanet's 288.5 K rested on a tropical net CRE
      of −64 against −14 on Earth. Nothing is tuned to cool the aquaplanet; criterion 4's
      283–293 K is unchanged and not marked met.
    - r3 is the candidate. The closing condition "400 ppm slab within 283–293 K" is withdrawn;
      row 4 stays open with the owner (revisit with P6). P4 closes when the T42 1 + 5 year gate
      with r3 passes criteria 1, 2, 3 and 5 and row 4 is measured once on an equilibrated pair.
    - EIS (option 1; Wood & Bretherton 2006) is a P5 candidate after the convection item
      (Southern Ocean cover 0.61 against 0.87); read the paper directly before then. Option 3
      cannot close P4.
    **Result (2026-11-25 afternoon, entry above): stopped at step 1, the T42 shape row fails.**
    - Criteria 1, 2, 5 and cover (0.545) are met.
    - The northern 40–70° maximum, 0.668, sits on the band's poleward row (68.4°), 0.005 above
      65.6°. Cover is flat at 0.65–0.67 from 65° to 80°N. The maximum is local in 2 of 5 single
      years, and the screen's pass rested on one of them.
    - Slab pair, both equilibrated and ice-free: 400 ppm **295.62 K**; 2×CO₂ **+2.96 K**; cloud
      feedback negative (SW CRE −1.11 W m⁻² K⁻¹, mostly 30–60°).
    - Regress: no regression. TRACMIP AquaControl: median 295.1 K (290.4–300.7).
    - Step 3: the cold start stays ice-covered; the APE T42 run and the sweep were not done.
      Step 4 was not done.
    **Owner, choose:**
    (1) Rule on the shape row for r3 as measured. The rule and the criterion are unchanged
    here; I made no variant.
    (2) Authorise a physics change for the northern high-latitude cloud (completion-plan step
    4, a published treatment of cold, dry polar air, with SCM tests), then rerun the gate with
    r3.
    (3) Another route of the owner's choosing.
    **Owner decision after the r3 gate (2026-11-25 evening, follows a526a57; full text in the
    history file):** the stop was correct, the shape row is not ruled met; row 4 with r3 is
    recorded (295.62 K, +2.96 K) and TRACMIP's 290.4–300.7 K goes into the 283–293 K question.
    Owner's reading: the mid-latitudes (0.47 at 40.5°N) and the Southern Ocean (0.62 against
    0.87) are too clear, not the northern cap. **Option 3, the EIS law (Wood & Bretherton
    2006), now in P4**; polar air is the fallback, not authorised. Steps: A offline check
    (cover vs observations 30–90°; EIS vs LTS law on r3 output), B `low_cloud = "slingo_eis"`
    with SCM tests, C T21 round ≤ 6 variants (`water_max`, `rh_crit_upper` only), D T42 1 + 3
    years with a stricter shape screen, E full gate and closing. Stops as listed there.
    Record for P5: tropical net CRE −41.4 (CERES −14.4); tropical liquid 4.1×, ice 0.17×
    Cloud_cci.
    **Result (2026-11-26, entry above): stopped at step A, (b) fails.**
    - Wood & Bretherton (2006) read in full; CF = 0.14 + 0.060 EIS verified (± 0.06,
      ± 0.010 K⁻¹, r = 0.92); RH0 = 0.8 is the paper's own assumption.
    - (a) passes. Against CERES, r3 is short from 30° to 77° in both hemispheres: by 0.14–0.17
      at 32–57°N and 0.24–0.30 over the Southern Ocean. The northern cap is below CERES too
      (−0.03 to −0.09 at 65–80°N). CERES peaks at 57°N (0.759) and dips at 65.6°N.
    - (b) fails. In the zonal mean, EIS raises 68–80°N by +0.013 and 45–65°N by +0.006 (law
      alone +0.053 and +0.039). This holds for the lower estimate and with EIS shifted by
      +1.2 K. Cause: Γ_m is small over cold surfaces, so the summer Arctic Ocean gets the
      largest EIS (15.6 K). The Southern Ocean law doubles (0.18 → 0.35), but its total cover
      rises only 0.02 against a deficit of 0.25.
    - Also seen: one low layer per column moves zonal cover by ≤ 0.02 anywhere, while the
      mid-latitude deficits are 0.15–0.30 of total cover.
    **Owner, choose:**
    (1) The polar-air fallback (completion-plan step 4). It would put the northern maximum
    inside the band, but (a) shows that the cap is already below CERES, so this moves away from
    the observations. A source would be fetched and read before anything is built.
    (2) Take EIS forward anyway, for the Southern Ocean and the trades/warm pool, with the shape
    row still expected to fail. This needs your waiver of the step A rule.
    (3) A diagnostic step on the mid-latitude deficit itself, from existing or 1-year T21
    output: which levels and which cloud types are missing at 40–60° against CERES, and whether
    freeze-dry (q < 3 g/kg at σ ≥ 0.75, which is common in mid-latitude winter) removes
    boundary-layer cloud there. This is a hypothesis, not tested, because r3 saved no
    humidity.
    (4) Rule on the shape row as measured, or close P4 another way.
    **Owner decision after step A (2026-11-26, follows ee43b8e; full text in the history file):**
    the stop was correct; EIS not adopted in P4 (P5 candidate, tool kept); polar air refused for
    now (the cap is below CERES). The shape row fails because the mid-latitudes are too clear, a
    deficit of the RH cloud. **Option 3, diagnosis:** step 1 observed low/middle/high split
    (CALIPSO-GOCCP or ISCCP) against r3; step 2 freeze-dry against CAM's `cloud_fraction.F90`;
    step 3 T21 toggle runs (r3; freeze-dry off; gate off; both; best with `rh_crit_surface`
    0.85; one free), diagnostics only; step 4 act only by correcting freeze-dry to its source or
    by knob values inside logged ranges; with 32–57°N cover within 0.08 of CERES at T21 and
    criteria 1–2, T42 1 + 3 screen, then gate and closing. Stops as listed there.
    **Result (2026-11-26 day, entry above): stopped at step 3, no toggle restores mid-latitude
    cover.**
    - Step 1: against CALIPSO-GOCCP (fetched), the missing cloud is low cloud. The model's raw
      low cover is below GOCCP in every band (32–57°N 0.25 against 0.34; 45–60°S 0.43 against
      0.60), while middle and high cloud poleward of 45° are at or above it.
    - Step 2: freeze-dry departed from CAM in two ways. It also reduced the stability stratus
      (CAM: RH cloud only), and its bound was σ 0.75 instead of p 750 hPa. **Corrected**, with
      SCM tests and a tuning-log entry.
    - Step 3, T21, 32–57°N cover minus CERES: a r3 −0.170, b freeze-dry off −0.166, c gate off
      −0.147, d both −0.136, e d + RH_s 0.85 −0.123 (fails criterion 1), f corrected freeze-dry +
      RH_s 0.75 (inside the limits) −0.152. Every switch adds more at 60–77°N than at 32–57°N.
    - Cause, as far as measured: the mid-latitude boundary layer is sub-saturated. In winter the
      median RH at σ 0.93–0.99 is 0.67–0.73 and only 1–11 % of points exceed RH_c. Freeze-dry
      acts mostly poleward of 68°. The gate halves the potential low cloud everywhere but costs
      16 W m⁻² of tropical net CRE.
    **Owner, choose:**
    (1) A diagnostic step on the boundary-layer humidity itself (no tuning). The model's
    lowest-level ocean RH, 0.70 ± 0.08, against an observed near-surface climatology (fetched;
    W&B quote COADS 0.80 ± 0.07), plus the evaporation and the K-profile mixing at 40–60°.
    (2) A published low-cloud scheme that forms cloud below RH_c from subgrid humidity
    variability, for the mid-latitude boundary layer (e.g. a PDF/statistical scheme; source
    fetched and read first). New scheme, needs your decision.
    (3) Restrict the subsidence gate to the tropics/subtropics or to the trade regime. This is a
    restriction by latitude or regime, which your limits exclude; c/d show it would add ≤ 0.034
    at 32–57°N.
    (4) Rule on the shape row as measured (r3, with the corrected freeze-dry recorded), or close
    P4 another way.
    **Owner decision after the diagnosis (2026-11-26, follows 71aa0a8; full text in the history
    file):** the stop was correct; the freeze-dry correction is accepted (frozen-knob gate numbers
    of 2026-11-21 predate it, marked, not rerun). The low-cloud deficit is a too-dry boundary
    layer, not the cloud scheme. Options 2 and 3 refused; option 4 not ruled (P4 does not close
    with the shape row open). Option 1 taken and widened; **plan change**: the P5 convection item
    is done inside P4, P5 starts after P4 closes (SPEC.md not edited). r3 with the corrected
    freeze-dry is the working configuration; no cloud tuning until the humidity question is
    answered. Steps: 1 observations (near-surface ocean RH, GPCP, evaporation, convective share)
    by band and season; 2 budget of σ ≥ 0.87 at 40–60° winter and the trades; 3 ≤ 5 T21 toggles
    (reference; `rh_ref` 0.8; convection off the lowest levels; weaker/shallower mixing; free);
    4 sources and candidate fixes with costs. Then stop; no fix, no default changed.
    **Result (2026-11-26 afternoon, entry above): diagnosis done, stopped as instructed.**
    - Observations (ICOADS, NCEP σ 0.995, NCEP LHF and cprat, GPCP; OAFlux not reachable):
      near-surface ocean RH is 0.05–0.15 below ICOADS in every band, worst in the winter
      mid-latitudes (0.700 / 0.673 against 0.802 / 0.819); winter evaporation +33 % (N) and
      +62 % (S) over NCEP; global P 2.92 (T21) and 3.20 (T42) against GPCP 2.69; convective
      share at 40–60° 0.57–0.68 against NCEP 0.16–0.29.
    - Budget (σ ≥ 0.87, 40–60° winter): E +3.6 / +3.0, mixing export −3.7 / −3.9, convection
      **+0.3 / +0.9 (moistens)**; deep convection active in 53–61 % of samples, tops 650–680
      hPa; boundary layer 1.9–2.1 km; parcels start at the lowest level. Trades: convection
      −0.7, dynamics −1.0.
    - Toggles (32–57°N cover − CERES; ocean lowest-level RH): a −0.159, 0.723; b `rh_ref` 0.8
      **−0.091**, 0.757, but SW CRE −60.9 (criterion 2 fails), Hadley S −33 %, P corr −0.035;
      c convection off the lowest two levels −0.156 (no effect); d `ri_crit` 0.25 −0.191, 0.781
      (moister lowest level, less cloud); e `deep_requires_pt` −0.149 (small).
    - Hypothesis: half right. The RH is held at `rh_ref`, and convection is far too frequent in
      the mid-latitude winter, but it acts through the levels above the boundary layer, which
      convection holds at `rh_ref` and the mixing drains into; not by drying the boundary layer
      directly (c). Mixing depth sets where the moisture sits, not how much there is.
    **Owner, choose** (each needs reruns of P1 criterion 5, P2 criteria 2, 3, 5, 6, P3
    criterion 4, new regress references, then the P4 gate; details in the entry):
    (1) Raise `rh_ref` (Frierson 2007 §4b tested 0.5–0.8; logged knob), alone or with (3),
    then reset the cloud knobs inside their ranges for criteria 1–2. Evidence: b.
    (2) A boundary-layer trigger and closure for deep convection as in SPEEDY (Molteni &
    Kucharski, v41 description, eqs. 8, 12–13: convect only where boundary-layer RH exceeds
    RH_cnv = 0.9, relax it toward that threshold). New scheme variant, SCM tests first;
    untested here.
    (3) `deep_requires_pt = true` (the paper's deep criterion), small on its own (e).
    (4) Another route of the owner's choosing.
    **Owner decision after the humidity diagnosis (2026-11-26, follows 819e9de; full text in the
    history file):** accepted as stated. The defect: deep convection fires too often in the
    mid-latitude winter (53–61 %, tops 650–680 hPa, 57–68 % of the precipitation), holds the air
    above σ 0.87 at `rh_ref` and rains out what the mixing brings up. Run b shows the direction,
    not the fix. Choose between what convection relaxes to (1) and when it fires (2) by a
    screen on Earth targets. Step 1: build T, a boundary-layer humidity trigger after SPEEDY
    (0.9; knob range 0.80–0.90; off by default, byte-identical, SCM tests first); report what a
    primary Betts–Miller source says on shallow vs deep by cloud depth (do not build). Step 2:
    Hadley reference from NCEP v (both cells, annual and by season). Step 3: T21 screen ≤ 6:
    s1 reference; s2 trigger 0.90; s3 trigger 0.80; s4 `rh_ref` 0.8 + `deep_requires_pt`; s5
    better trigger + `deep_requires_pt`; s6 free (reason first). Step 4 bar (unchanged, all at
    T21): winter ocean RH at 40–60° within 0.05 of ICOADS in both hemispheres; global P within
    10 % of GPCP; P pattern correlation ≥ s1 − 0.01; each Hadley cell closer to the reference
    than s1 or within 10 % of s1; stable. One passer: continue; several: highest correlation;
    none: stop. Step 5 with an adopted variant: a rerun P1 criterion 5, P2 criteria 2, 3, 5, 6,
    P3 criterion 4 (stop on failure); b cloud rebalance at T21 ≤ 6 variants in logged ranges;
    c T42 1 + 3 for the best one or two (2026-11-25 screen rule); d defaults, regress
    references, full gate and closing as of 2026-11-25. Stops: no variant meets the bar; a
    P1–P3 criterion fails; no rebalance meets 1–2, or the T42 screen or gate fails; a slab fails
    or does not equilibrate in 45 years. ≤ 16 threads.
    **Result (2026-11-26 evening): no variant meets the bar; stopped at step 4.**
    - Trigger T (SPEEDY eq. 8, mapped onto σ ≥ 0.9 and 0.77–0.9) is built, tested and off.
    - The NCEP Hadley reference is N 6.24, S 8.16 (annual cells by sign).
    - Winter RH 40–60°N DJF / 40–60°S JJA (ICOADS 0.802 / 0.819) and P correlation (≥ 0.694):
      - s1: 0.700 / 0.673, corr 0.704;
      - s2 (trigger 0.90): 0.709 / 0.662, 0.664;
      - s3 (0.80): 0.683 / 0.671, 0.644;
      - s4 (`rh_ref` 0.8 + pt): 0.725 / 0.724, 0.630;
      - s5 (0.90 + pt): 0.686 / 0.659, 0.622;
      - s6 (0.90 + `ri_crit` 0.25): 0.782 / 0.797, 0.627 (RH and P met; correlation and
        northern cell 4.58 fail).
    - How often convection fires does not set the winter RH: the trigger cuts it from 53–61 %
      to ≤ 1.3 % with no RH gain.
    - SPEEDY's 0.9 also switches off tropical convection on our levels (share 0.12 against
      NCEP 0.99).
    - Only the boundary-layer depth reaches the RH condition.
    - All variants lose 0.04–0.08 of correlation, with summer rain moved into 10–30°N.
    **Options:**
    (1) Diagnose the correlation loss common to all variants (JJA rain 5.2–6.6 against GPCP
        3.44 at 10–30°N), diagnostics only, before choosing a route.
    (2) The boundary-layer route (`ri_crit` toward 0.25, logged range), the only one meeting
        the RH condition; it would need the correlation and the northern cell recovered.
    (3) Accept the near-surface humidity deficit as a limitation and return to r3 (T42 shape
        row open).
    (4) Another route of the owner's choosing.
    Trigger T is not proposed in its SPEEDY form: thresholds below 0.80 are outside the
    logged range.
    **Owner decision after the convection screen (2026-11-26, follows 8b0c923; full text in the
    history file):**
    - The stop was correct, and so was the change to the Hadley measure; the bar stays.
    - Trigger T is not adopted and stays off. `rh_ref` stays 0.7 and `deep_requires_pt` off.
      No further convection variants for now.
    - Established: only the mixing depth moves the winter near-surface RH (d, s6), and with it
      global P comes within 10 % of GPCP.
    - Not explained: why low cloud does not follow the moisture, and why every variant moves
      summer rain into 10–30°N.
    - Vertical resolution has limited six results, so it is tested directly, as a diagnostic.
    - Step 1, existing output only (s1–s6, d, r3 T42):
      - a. P maps by season against s1 and GPCP; 10–30°N summer land/ocean,
        convective/large-scale, evaporation or convergence; the same regions in every variant?
        Year-to-year spread of the pattern correlation.
      - b. RH and q profiles against a named reanalysis (s1, d, s6; 40–60° winter, trades) at
        our levels up to 600 hPa.
      - c. Boundary-layer depth, mean and distribution, against a published climatology.
      - d. `ri_crit` default, its source and the published values (sources read).
    - Step 2, T21 Earth AMIP 1 + 1, at most 5 runs, cloud knobs r3, convection defaults:
      - v1 `ri_crit` at the intermediate published value;
      - v2 about twice the levels below σ 0.8 (skip v2 and v3 if code changes are needed);
      - v3 v2 with `ri_crit` 0.25;
      - v4 and v5 free, reason first.
      - Report: the screen table, low cover by band against GOCCP, cloud fraction by level at
        40–60° in winter, the step 1b profiles; time step and run time for v2 and v3.
    - Then stop and report: the precipitation shift, whether resolution or mixing depth
      controls low cloud, and for each route the accepted criteria to rerun (more levels: all,
      with machine time).
    - No fix, no default change, no T42, slab, cloud tuning or gate. ≤ 16 threads.
    **Result (2026-11-26 late evening): step 1 done, v1–v5 run; stopped as instructed.**
    - **Precipitation shift:** the extra 10–30°N summer rain is ocean rain over the north-west
      Pacific, fed by convergence (ΔE ≈ 0). It is the same region in every variant.
      - It grows with near-surface moistening: v1 +0.64, d +0.76, v3 +1.05 mm/day in that sector.
      - L32 (v4) reverses it.
      - Single-year noise in the P correlation is estimated at std 0.011 (r3 T42, corrected for
        sampling), so the 0.04–0.08 losses are not noise.
    - **Profiles (NCEP R1):** in the winter mid-latitudes the model is 0.09–0.20 too dry from
      920 hPa down and 0.10–0.15 too moist from 870 hPa up.
      - In the trades it shows no inversion: RH 0.78–0.82 at 860–930 hPa against 0.62–0.74.
      - A shallower mixing moistens the surface but leaves the excess.
    - **Boundary-layer depth:** s1 1.9–2.1 km in winter (Ri_c 1). The only readable climatology
      is Seidel et al. 2012: over ocean "generally < 1.5 km" at Ri 0.25.
    - **`ri_crit`:** default 1 (Frierson et al. 2006 Table 1); 0.5 (Holtslag & Boville 1993);
      0.25 (Seidel et al. 2012 after Vogelezang & Holtslag 1996).
    - **Runs**, winter RH N / S, P, P correlation, low 32–57°N, tropical net CRE:
      - v1 (0.5): 0.734 / 0.737, 2.85, 0.679, 0.236, −38.2;
      - v2 (L30): 0.694 / 0.663, 3.12, 0.726, 0.268, −40.6;
      - v3 (L30, 0.25): 0.762 / 0.748, 2.92, 0.681, 0.236, −36.5;
      - v4 (L32): 0.692 / 0.667, 3.14, 0.722, 0.244, −26.8 (net TOA +11.0);
      - v5 (L32, 0.25): 0.764 / 0.749, 2.96, 0.665, 0.212, −26.0 (net TOA +12.3).
    - **Near-surface RH is set by Ri_c, not by the levels.**
    - **Low cloud is controlled by neither:** the moisture does not cross the scheme's
      near-surface RH_c (0.94–0.95) and freeze-dry, and shallower mixing removes 690–780 hPa
      cloud.
    **Options:**
    (1) Diagnose the cloud scheme's near-surface thresholds (RH_c profile, Sundqvist form,
        freeze-dry) against the measured humidity distribution, offline. This is cloud work,
        so it needs the owner's go-ahead.
    (2) Route A, `ri_crit` 0.5 or 0.25 as default: RH toward ICOADS, but P correlation −0.02
        to −0.08. Reruns in the entry, about 30 h of runs.
    (3) Route B, more levels (L30 / L32): P correlation +0.02 and, at L32, tropical CRE −13 W m⁻²
        closer to CERES, but no RH or low-cloud gain, and global P and net TOA fail. It
        reopens every Part II criterion (about 35 h of runs) and SPEC.md's "T42 L26".
    (4) Accept the near-surface humidity and mid-latitude low-cloud deficits as a recorded
        limitation and return to r3.
    (5) Another route of the owner's choosing.
    **Owner decision after the level and mixing runs (2026-11-27, follows b8f6d65; full text in
    the history file):**
    - Route A (`ri_crit`) is not adopted: it fixes near-surface RH and the P total but removes
      690–780 hPa cloud, strengthens the monsoon shift and loses P correlation. `ri_crit` stays 1.
    - Route B is not adopted yet. v4 is the first run to move two long-standing errors the right
      way at once (tropical net CRE −26.8, P correlation 0.722, monsoon shift reversed); its net
      TOA +11 is expected with nothing rebalanced.
    - Before 35 h of reruns and a SPEC amendment: why v4 works, and whether it holds at T42.
    - Option 1 (offline near-surface cloud-threshold check) is authorised; option 4 (park) is the
      fallback if v4 is not confirmed.
    - Step 1 (s1, v2, v4 output): tropical cloud by level, water path, SW/LW CRE by layer group
      and by convective/stratiform; physical or arithmetic gain? 600–900 hPa profiles in the
      trades and the NW Pacific summer against NCEP; the L30/L32 level sets and how chosen.
    - Step 2 (offline): 40–60°N/S winter low cover as a function of `rh_crit_surface`
      0.75–0.95, freeze-dry on/off, gate on/off, with model and with NCEP humidity, against GOCCP.
    - Step 3, in parallel: a. T42 L32 Earth AMIP 1 + 1, r3 with the corrected freeze-dry, nothing
      rebalanced, against the r3 T42 L26 run (first year after spin-up): criteria 1, 2, 3, 5,
      zonal cover and shape, CERES bands, tropical net CRE, P correlation, Hadley cells, jets,
      near-surface RH, stability and run time. b. T21 L32, at most 4 cloud variants within the
      logged ranges, using the TOA room for mid/high-latitude low cloud. Diagnostics only.
    - Then stop and report, with a route B recommendation (level set, the SPEC.md wording that
      would change, as a proposal only, and the reruns with machine time). Change no default.
    - Stop early if step 1 shows the gain is arithmetic only, or if T42 L32 is unstable or needs
      a shorter time step. ≤ 16 threads; nothing chosen by the 2×CO₂ warming or the aquaplanet
      temperature.
    **Result (2026-11-27): stopped early, the v4 gain is arithmetic** (entry 2026-11-27).
    - Tropical net CRE (offline, the model's radiation): s1 −44.9, v4 −32.3. s1's own clouds with
      the low-layer water halved (what an L32 layer carries) give −33.2, 93 % of the change.
      The gain is the stratiform low cloud only (−29.9 → −16.1); the convective part is
      unchanged.
    - Cause: in-cloud water r Δp / g with r at the cap, so a single-layer stratus in a half-thick
      layer carries half the water. The 787 hPa stratus fills one half-layer at a time
      (c·Δp 19.0 → 9.7 hPa). In addition, L32 moves the LTS level from σ 0.696 to 0.721
      (LTS 10.3 → 8.8 K, `cl_lts` 0.106 → 0.050).
    - Step 2: with NCEP daily humidity the r3 scheme gives 40–60°N / S winter ocean low cover
      0.208 / 0.220, less than with the model's humidity (0.342 / 0.369); GOCCP 0.497 / 0.584.
      Only freeze-dry off + gate off + RH_c,s 0.75 together reach 0.424 / 0.484.
    - Step 3: T42 L32 and L26 control stopped at days 105 / 110 (stable, dt 15 min); 3b not run.
      Route B not recommended.
    **Options:**
    (1) The low stratus water as the tropical lever: `water_max` below its range (owner) or
        stratus water independent of layer thickness (scheme change); T21 diagnostic first.
    (2) One T21 L26 run with the low-cloud water reduced, to test whether v4's precipitation
        gain is radiative.
    (3) Mid-latitude low cloud needs a scheme decision on the gate depth and the freeze-dry
        bound, not knobs.
    (4) Park: record the deficits as a limitation and return to r3.
    (5) Another route of the owner's choosing.
    **Owner decision after the v4 analysis (2026-11-29, follows bd61061 and 5e079e5; full text
    in the history file):** the early stop was correct; route B closed (SPEC.md keeps L26). The
    level-dependent stratus water (r Δp / g with the layer filled) is a defect: give low
    stratiform cloud a physical thickness (scheme fix, not a lower `water_max`), Earth target the
    observed liquid water path by band. Option 3 not taken: gate depth and freeze-dry stay as
    published; convection stays at the defaults (`ri_crit` 1, `rh_ref` unchanged, trigger T off)
    and the convection item closes with "no variant met the bar"; the mid-latitude low-cloud and
    near-surface humidity deficits are limitations and P5 candidates (EIS, gate depth, freeze-dry
    bound, `ri_crit` in combination). Goal: close P4 under the ruling of 2026-11-25. Steps: 1
    source and offline sizing (forms (i) stratus only, (ii) all low stratiform); 2 option off by
    default with a layer-splitting column test; 3 T21: (a) r3 + cap, (b) the same at L32
    (tropical net CRE within 3 W m⁻² of (a)), c–f ≤ 4 in-range variants from an offline screen on
    (a); fixed selection rule; 4 T42 1 + 1 screen of the candidate and r3; 5 gate and closing.
    Stops: no source or no cap moving the tropical net CRE by 5 W m⁻² offline; the splitting
    test cannot be met; (b) − (a) > 3 W m⁻² in the tropics; shape row or criteria 1, 2, 5 fail
    at T42; instability; regress.
    **Result (2026-12-01, entry above): stopped at step 3, (b) differs from (a) by 7.2 W m⁻².**
    - Step 1: Wood (2012) read; median 320 m (majority 200–500 m). Offline on s1, (ii) 320 m
      moves the tropical net CRE by +16.3 W m⁻² ((i) +6.1); global liquid path to Cloud_cci
      (×1.0), tropics ×3.8 → ×2.6, Southern Ocean ×0.65 → ×0.26. Form (ii), 320 m, chosen before
      any run. MAC-LWP not fetched (Earthdata login).
    - Step 2: `low_thickness`, off and byte-identical; splitting test met for water (≤ 2.3 %) and
      SW (≤ 1 %), and for LW within 3 W m⁻²: that LW difference (up to 2.9 W m⁻² for an
      overcast opaque deck) is there without the cap at identical water. It comes from the
      radiation's isothermal layers, and the cap adds nothing to it.
    - (a): tropical net CRE −39.8 → −26.4, band error 10.93 → 8.27, P correlation 0.704 →
      0.747 (the correlation gain follows the dimmer cloud; v4's reversed NW Pacific monsoon
      shift does not, it is a level effect). Net TOA +12.4 (criterion 1 fails, nothing
      rebalanced yet); shape row fails; Southern Ocean liquid ×0.3.
    - (b): −19.2. The remaining level dependence is cover, not water: the stability law's
      "σ nearest 0.7" level moves to 0.721 at L32 (`cl_lts` 0.114 → 0.049, LTS 10.5 → 8.7 K), and
      a per-half-layer RH fraction covers less than the whole layer did (stratiform 0.188 at
      787 hPa → 0.096 / 0.057). Not separated.
    **Owner, choose:**
    (1) Take θ for the stability law at 700 hPa (interpolated in ln p) instead of at the level
        nearest σ 0.7. Klein & Hartmann define LTS with θ at 700 hPa; the code follows CAM's
        "level nearest 700 hPa". That would be a correction to the definition, not a knob.
        Then repeat (b), or first measure offline on b's state how much of the 7.2 it removes.
    (2) Rule that (b) has served its diagnostic purpose: the water dependence that the decision
        named is gone, and the remaining cover dependence comes from the RH fraction per layer at
        a level set SPEC.md no longer allows. Then continue with c–f on (a).
    (3) Park the cap: record it as off and close question 13's tropical item as a limitation.
    (4) Another route of the owner's choosing.

### Question 22 as posed (2026-12-07), answered by the owner decision of 2026-12-07 (option (a) with a longwave ozone term)

22. **Step 1a: the longwave scheme's bias depends on the reference; refit not started**
    (2026-12-07; entry 2026-12-07, step 1a).
    - **Evidence:** on 24 576 clear-sky columns of T42 gate A the scheme's share of the
      +6.76 W m⁻² clear-sky OLR term (CERES − model) depends on the reference.
      - Against RRTMG **without ozone** (the P3 fit target): **+4.59 (68 %)**.
      - Against RRTMG **with Earth ozone** (what CERES sees; the scheme has no ozone):
        **−2.29 (−34 %)**: the scheme's OLR is too *high*.
      - The model's state against NCEP explains +3.74: humidity +2.70, mostly tropical (the
        free troposphere is 12 % too moist there and 30–40 % at high latitudes), temperature
        +1.14 (1–3 K too cold poleward of 40°).
      - CERES itself sits +7.8 above RRTMG on the NCEP state: the clear-sky sampling of CERES
        and NCEP's humidity are candidates, not quantified.
      - On the P3 check column: OLR 250.0 against 255.1 (no ozone) and 247.0 (ozone).
        dOLR/dT_s is 1.68 against 1.92 / 1.82, and the 2×CO₂ change 4.91 against 4.12 / 3.87:
        these two are scheme errors under either reference.
    - **Not done:** step 2. A refit to the reference without ozone would raise the clear-sky
      OLR by about 4.6 W m⁻² by leaving out the ozone absorption that the Earth column has:
      the compensating error that ruling 2(iii) rejects.
    - **Options:**
      - (a) Refit against RRTMG **with ozone** for Earth columns (APE ozone, as in the
        calibration's shortwave). The mean-residual, slope and 2×CO₂ requirements of step 2 are
        kept. Two parts to choose:
        - the LW form needs an ozone term, which is a new term and needs a ruling: an Earth
          ozone column in the window band, analogous to the shortwave `ozone_tau`;
        - or the composition is fitted into the existing terms for Earth only.
      - (b) Refit against RRTMG without ozone as the step text reads, accepting the
        compensating error.
      - (c) No refit of the level. Correct only the slope and the CO₂ terms (scheme errors
        under both references) and treat the remaining net TOA as a state error (the
        humidity, a convection question under ruling 8).
    - **Recommendation:** (a) with a window-band ozone term. It removes a known missing
      absorber rather than fitting a compensating bias. By the numbers above it would leave the
      Earth net TOA about 2 W m⁻² *further* from CERES, so the humidity (+2.7 W m⁻²) and the
      CERES clear-sky comparison become the next items.
