# Progress archive: The coordinator's and the owner's rulings, 20 to 24 December

Moved unchanged from `docs/progress.md` on 2026-12-31 (its lines in commit a141e8d: 6943–7045, 7486–7590, 8743–8762, 9017–9117, 10102–10137, 10667–10684, 10685–10720, 10721–10741, 10742–10768, 10769–10785, 11550–11565, 11566–11573, 11574–11593, 11594–11605, 11606–11615, 11616–11629, 11630–11648, 11649–11660, 11661–11694, 11695–11703, 11704–11727, 11728–11738, 11739–11748, 11749–11785, 11786–11804, 11805–11816, 11817–11825, 11826–11836, 11837–11849, 11850–11887, 11888–11898, 11899–11908, 11909–11918, 11919–11939, 11940–11947, 11948–11955, 11956–11964, 11965–11970, 11971–11983, 11984–11993, 11994–11999, 12000–12009, 12010–12019, 12020–12028, 12029–12036, 12037–12056, 12057–12064, 12065–12076, 12077–12101, 12595–12610, 12742–12766, 12767–12779); newest at the bottom.
Links count from the folder `docs/`, as in the file the text comes from.

## 2026-12-20 — Owner rulings after the advisor's handover: the coupled drift, questions 160–165 and 170 (branch `owner-rulings-2026-12-20`)

The advising session (Fable) has ended; from today one working session runs at a time, coordinated by an Opus session
(`docs/handover-2026-12-18.md` stays the reference for each line of work). The rulings below were proposed by the
coordinating session from the evidence in the entries named and given by the owner on 2026-12-20. The questions
numbered 160–165 and 170 live on their branches (`bench-gray`, `release-cape-t42`, `p10-q170-note`); each line's
session marks them ruled there, quoting this entry. Docs only; no code, default, criterion or SPEC.md change.

- **Ruling 1, the coupled Earth's drift** (entry "2026-12-19 (Q56-6)", segment c3: years 71–80 above 292 K, final year
  292.38 K, +0.35 K/decade, net TOA +0.87 W m⁻², estimated equilibrium 293.2–293.4 K). Option (a) of the handover
  (section 5, item 2): **recorded as a known limitation**, with the same cause as the 4.91 K per doubling (ruling 1 of
  2026-12-19). No retuning; Earth stays frozen.
  - **Showcase Earth:** the gate Earth's viewer year `out/q56/gate_view` (prescribed SST). No viewer year is made from a
    coupled state that is still warming (the viewer shows only an equilibrated climate).
  - **The coupled run continues to equilibrium** (run over 24 h: approved). Same binary (`out/q56/toyclim_defaults`,
    e1153d6), same case, from c3's restart, in segments of 10 years like c1–c3, with **no stop on the 284–292 K band**;
    it stops when `tools/equilibrium.py` reports EQUILIBRATED at a segment's end, on a heat residual or an instability,
    or after 40 more years (segment c7), whichever comes first. The coupled viewer year then runs from the last restart,
    by the existing viewer cases (`coupled_t42_view{1,2,3}.toml`, the 44 stations). Its final T_s is recorded beside
    the band, which is not changed.
- **Ruling 2, question 161** (`release_cape` on the T42 Earth, entry 2026-12-19 on `release-cape-t42`): **agreed, the
  default stays 0 (off)** for every planet; the key stays available as ruled on question 91; the tested pressure range
  is unchanged. The optional 5-year release run is **not** made.
- **Ruling 3, the line between a failed benchmark and a range limit.** A benchmark run that **completes and disagrees**
  with its published result is a **failure of the model**, whatever its final temperature. A run that **cannot be
  completed** (crash, humidity abort) in a regime outside the tested range is recorded as **outside the tested range**,
  not counted. The tested range is defined by runs that passed, so it is not used to excuse a run that failed.
  - **Question 160:** item 9 (pressure sweep) **confirmed NOT MET** on the two points in range (1 and 3 bar).
  - **Question 163:** THAI Ben 1 **counts as failed** (228.3 K against 209.5–223.5 K; the run completed). With items 1
    and 9 that is **three failed benchmarks: P8 cannot be declared accepted** (SPEC.md §9, P7 acceptance). P8's tools
    are still built (owner rule 3). No fix and no tuning on the benchmarks (owner rule 6); the three failures are
    recorded and ranked for a later choice.
  - **Question 162 (g = 4) and question 164 (S0 = 2000):** **outside the tested range, not counted**, as the 0.3-bar
    point (ruling 4 of question 91). The g = 4 case is **not** run with `release_cape`. The S0 sweep is judged on
    600 / 1000 / 1360.
  - **Question 165:** option **(a), the full KS15 run at T42, 4 Ω_E, 3000 days** (spin-up 1500, mean 1500), approved
    over 24 h. Threads chosen by the session after timing a short stretch (the machine is otherwise lightly loaded);
    it gives way to the coupled Earth run if cores run short.
- **Ruling 4, question 170** (old sea floor, design note `docs/plans/p10-q170-old-margins.md` on `p10-q170-note`):
  **option (c)**, the trench that migrates into the old basin, **after** Baes et al. 2011, Duarte et al. 2013 and
  Chertova et al. 2014 have been read for a rate; option (e) is not built (its trigger has no source). Low priority:
  after the vegetation and maps lines are recorded.

**Order of work from today (one session at a time):** vegetation (write up the finished T21 `gdd_a11` trial and T42
segment 1, which reached Courant 1.41 near day 1410; independent review of #103), maps (step 9 on the gate year,
the box-step fault of `out/final/process_run.sh`, the PR for `p8-stations`), the merges, the Earth's continued
coupled run, then other planets (Q165 run), storms, plates and relief.

### Coordinator rulings later on 2026-12-20 (vegetation, entry "2026-12-20 — PV in 3-D" on `pv-3d`)

- Rulings 1–6 of that entry (segment 3 to day 3652.5; Antarctic start recorded; the net-TOA attribution; question 181
  snowy forest too dark; the PV-off land as an Earth limitation) were given by the coordinator and are recorded there.
- **Ruling 7, what the attribution means.** Of the +4.53 W m⁻² clear-sky SW over land with vegetation on (against the
  gate Earth), +2.99 is snow-free land darker than the PV-off land's single 0.15/0.30, +1.54 snow masking north of
  30°N (an estimate from monthly means). Two consequences:
  - the frozen Earth's energy balance was tuned with land that is too bright where it is forested, so **PV cannot become
    the default without a new Earth tuning**; that is an owner decision after the PV acceptance, not before;
  - **the PV acceptance is judged on the vegetation map** (guide, prescribed SST), as planned; the energy shift is
    reported beside it, not a criterion.
  - Before the acceptance is written, the model's snow-free broadband albedo per class is checked against a published,
    openly readable observational table (MODIS by land-cover class); if none can be opened, the session names the
    source it would need and records the check as not done.
- **For the owner (rule 4):** the PV-off Earth's land surface (one albedo everywhere, snow over the whole cell) is
  outside the observations both for snow-free forest (too bright) and snowy forest (0.79 against 0.36–0.39). It is a
  candidate cause of the P5 gate's failed northern-snow row. Nothing changes while Earth is frozen.

### Coordinator rulings later on 2026-12-20 (maps, entry "2026-12-20 — P8 step 9 on the gate Earth year" on `p8-stations`, PR #128)

- Rulings R1–R7 of that entry were given by the coordinator and are recorded there: question 129's correlation row
  NOT MET on the gate year (`--orographic` stays off); wind95 MET 13/17; DTR NOT MET and closed (model's near-surface
  diurnal range, −3.1 K at all 35 stations); rain rows NOT MET with only 2 of 17 held-out stations scorable; questions
  193 (another hourly-gauge source) and 194 (land-tile sampling, declared in advance, scored on the coupled viewer year).

### Coordinator rulings later on 2026-12-20 (other planets, entry "2026-12-20 — P7: owner rulings …" on `bench-gray`)

- R1–R4 there: the three failures ranked (item 1, item 9, Ben 1); a benchmark is judged on the current default model,
  older results kept beside it, both ways; item 7 (obliquity 0–90°) queued on main abfcd17 after the vegetation runs.
- **Item 9's transport check (KS15 Fig. 14a/15a):** the model's poleward MSE transport rises with mass as the paper's
  (+21 % against +27 %, reading error ±0.2 PW), but its pole warms half as much (4.1 against about 8 K). The dynamics'
  response is not where the model differs; heat reaching the polar column aloft but not the ground is the leading
  hypothesis for items 1 and 9 together. **Next deciding measurement, after item 7:** rerun the 1 and 3 bar cases
  with the vertical MSE flux at 400–600 hPa saved, against KS15 Fig. 15a (red); then the night-side level budget of
  item 1 against Merlis & Schneider. No fix before both are measured.

### The frozen Earth's known limitations, ranked by the coordinator (2026-12-20; for the owner's next physics choice)

Evidence only; nothing changes while Earth is frozen. Each item names the entry that measured it.
1. **Rain over dry land far too high.** Model ÷ GPCP at the station cells: median 1.47, Riyadh 5.3, Tamanrasset 4.7
   (P8 step 9 entry, `tcm-wt-maps/out/final/gate/gpcp_check.txt`); the Sahara 3× observed already on bare land (PV
   entry of 2026-12-19). It turns deserts green in PV and wets every downstream product (maps, rivers, stations).
2. **Climate sensitivity 4.91 K per doubling** (Q56-6), from the cloud terms; the coupled Earth settles about 1.3 K
   above 292 K (ruling 1 above).
3. **Cloud cover 0.567 against CERES about 0.67**, compensated in the longwave (handover section 8); PR #65 (cloud water)
   is the planned remedy, a new Earth tuning.
4. **Land surface without vegetation outside the observations** (ruling 7 above): too bright snow-free forest, snowy
   forest 0.79 against 0.36–0.39; candidate cause of the P5 northern-snow row.
5. **Near-surface diurnal temperature range too small**, −3.1 K at all 35 stations (P8 step 9). Causes ranked in
   "2026-12-21 — DTR: causes ranked against Lindvall & Svensson": 71 % of it is a too-low Tmax while the skin's range
   is already as large as the observed air's (the skin-to-2 m coupling), 29 % a too-high Tmin (stable night
   coupling); clouds and surface SW widen the range here, so it does not share a cause with item 3 (more cloud would
   deepen it) and at most partly with item 1 (desert evaporative fraction).
A next Earth tuning, if the owner orders one, should take these together, not one at a time.

## 2026-12-20 (late) — Coordinator rulings: Q203, the reviews of #120 and #103, R8 (land ice, corrected 2026-12-21), the Earth view4–7 cases

Coordinator (Opus, after the advisor's handover), under docs/owner-rules.md rule 3; nothing here
changes a default, a criterion's status or SPEC.md.

- **Q203 (relief, #120):** keep option (a), the global volume factor, now. A volume hold confined to
  the coastal band is infeasible on Earth (c 0.82, changes up to 3478 m against a band RMS of 882 m);
  the global factor moves Earth's peaks by at most −240 m. Next in this line: measure option (c), a
  wider smooth weight. The grid-convergence test stays NOT MET.
- **#120 review:** fixes done (cap is a bound, undo keeps the area, off is the path without the step,
  refit A 0.85 → 0.90 in docs/tuning.md); CI green; ready for the merger.
- **#103 review (vegetation), rulings R8–R12:** R9–R12 done on pv-3d (restart tests before the
  diagnosed start and for the synchronous path; ragged veg_steps refused, the f64 packing's single
  padding zero accepted; physics_step split out, primitive/mod.rs 730 → 662 lines; origin/main merged;
  `scripts/regress --against origin/main --threads "1 4"` PASS, 18 comparisons, at 52bf80c against
  6ef662f; the judged T42 map is labelled as produced by out/pv/toyclim_10a = vegetation on e1153d6).
- **R8 (land ice), corrected 2026-12-21 on the owner's word.** The model has no land-ice description, so
  a cold forest start vegetates all polar land (870 of 3568 land cells at T42). I first ruled option (a),
  an observed Earth ice map (ETOPO 2022 surface − bedrock, draft PR #129). **The owner pointed out that
  (a) breaks the first principle of the handover (§1, one general model: no Earth-only variant). It is
  withdrawn and #129 is closed unmerged.** Ruled instead: option (c). Glacier stays the model's own
  state as the accepted design defines it (snow ≥ snow_cap). The model's growing-degree rule removes the
  start's polar vegetation at the first jump (segment 1, jump 1), and the two-start test compares end
  states with this recorded. Question 182 records that the cap is never reached in runs of decades
  without ice-sheet physics. Any remedy is general, sourced physics as its own step, never a map.
- **Audit of my own rulings against the handover (owner's request, 2026-12-21):**
  - **Sources first:** my R8 reason ("PMIP prescribes ice sheets") was from memory, not from a paper I
    opened; it is withdrawn with the ruling.
  - **Second opinions:** a ruling that adds an input to the model should have gone to a fresh session
    without my answer (handover §7); I did not do that.
  - **Rulings written into the log at once:** these were batched several hours late. From now on each
    ruling goes into the log when it is given.
  - **What was followed:** prompts in the handover's format; evidence asked for, not conclusions; an
    independent review of #103 by a fresh session; criteria not weakened (Q129, DTR, rain and Ben 1
    stay NOT MET); exoplanet failures recorded, never tuned.
  - **Rule for coordinator rulings from now on:** before any ruling that adds an input, a key or a
    scheme, check it against handover §1 (one general model, Earth tuning only, sources first) and
    record that check in the ruling.
- **Review of my merged rulings (owner's request, 2026-12-21; PRs #127, #128, #111):**
  - **Criterion statuses that I closed without the owner.** Owner rule 4 gives any change of a criterion's status to
    the owner. Rule 1 lets a session only propose "record as NOT MET and close"; the closing waits for the owner. So
    the following, given by me in the maps entry (#128) and the planets entry (#111), are **proposals to the owner,
    not closed**:
    - question 129's correlation row NOT MET (R1);
    - wind95 MET 13/17 (R3);
    - DTR NOT MET (R4);
    - rain rows NOT MET (R5).
    The work built on them stands: `--orographic` stays off, which changes no default. These rows sit under "For the
    owner" below.
  - **Planets R2 (a benchmark is judged on the current default model, both ways).** The rule stays as my proposal.
    It is symmetric and was fixed before item 7 ran. But applying it changes a criterion's status: obliquity 90° NOT
    MET of 2026-12-15 would become MET if the rerun passes. So **each status change it implies goes to the owner**,
    with both numbers side by side.
  - **Ruling 3 (three failed benchmarks).** It was given by the owner. Its basis should have been quoted in full:
    - SPEC.md §9 P7 says "more than two failures block P8";
    - owner rule 2 says a failure blocks only where later work would build on a wrong number;
    - owner rule 3 allows P8's tools to be built.
    So "P8 is not accepted; its tools are built" rests on rules 2 and 3. **Whether P8 work may continue past its
    tools while P7 has three failures is the owner's question**, listed below.
  - **Item 9's hypothesis.** It was handed to the planets session as "the leading hypothesis". Per handover §7 the
    deciding rerun (vertical MSE flux at 400–600 hPa, 1 and 3 bar) is briefed with the measurement only, no
    expected answer, and the night-side budget of item 1 likewise.
  - **Checked and kept:** ruling 1 (coupled continuation, Earth unchanged); ruling 2 (default stays off); ruling 4
    (question 170 (c), papers first); ruling 7 and the ranked limitations (evidence only, nothing changed). None of
    them adds an Earth-only input. The obvious check stays honest: a range limit (g = 4 at 0.408 bar, S0 = 2000)
    is a run that could not finish, not one that disagreed.
- **For the owner (rule 4), from this review** (all four ruled below on the owner's delegation of 2026-12-21):
  1. Close or reopen, one by one: Q129 correlation NOT MET, wind95 MET, DTR NOT MET, rain rows NOT MET
     (P8 step 9 entry).
  2. Planets R2: may a benchmark's status follow the current default model, both ways?
  3. With three failed P7 benchmarks, does P8 continue past its tools (SPEC.md: "block P8"), or stop at its tools?
- **Owner, 2026-12-21: "it is your role to guide the agents through these decisions. Please decide and go
  ahead."** The owner delegated the four open points below to the coordinator. Each is ruled on its evidence and
  checked against handover §1: no criterion loosened, no Earth-only input, verdict rules fixed before results.
  1. **Question 183 (PV stopping rule).**
     - Two more jumps (5 and 6) on the same binary (`out/pv/toyclim_10a`) and case, from segment 3's restart.
       Each is about 4–5 h at 4 threads, niced, and starts after item 7 ends.
     - **PV map row MET only if the score is ≥ 60 % at each of jumps 4, 5 and 6; otherwise NOT MET.** This is fixed
       now, before jumps 5–6 exist.
     - The single-cell rule (largest < 0.01) is kept and reported as "not converged by the rule". The land-mean
       change, the 95th percentile and the oscillating cells are reported for every jump.
     - No tolerance is changed, and no more jumps are added after the result is seen.
  2. **P8 step 9 verdicts: closed as proposed (owner rule 1, causes measured).**
     - Q129's correlation row: NOT MET (1/4).
     - Wind95: MET (13/17).
     - DTR: NOT MET (the model's near-surface diurnal range is 3.1 K too small at all 35 stations; the cause lies in
       Earth physics, outside P8's code).
     - Rain rows: NOT MET (model/GPCP median 1.47 at the station cells: the excess is the model's climate, not the
       scoring; only 2 of 17 held-out stations scorable).
     - Questions 193 and 194 stay as recorded.
  3. **Planets R2: adopted.** A benchmark is judged on the current default model, both ways, with the older result
     kept beside it. One model for all planets means the benchmarks test the model as it is now.
  4. **P8 with three failed P7 benchmarks.**
     - P8 continues on Earth. Its rows score Earth against Earth observations and build on no exoplanet number
       (owner rule 2).
     - **P8 is not declared accepted while P7 has more than two failures** (SPEC.md §9 P7, "more than two failures
       block P8").
     - Any P8 product made for a non-Earth world carries the three failed regimes on its label: the night side of a
       tidally locked planet (item 1); the response to surface pressure (item 9); a dry nitrogen planet around an
       M dwarf (Ben 1).
     - SPEC.md is not edited.
- **Earth coupled run:** case files `coupled_t42_c{4..7}.toml` and `coupled_t42_view{4..7}.toml`
  (commit 2b67a29) accepted; view7 differs from view3 only in description, length, weather start and
  climatology start.

## 2026-12-22 — Coordinator rulings: questions 151 and 199; two additions to the known limitations; the >24 h approval (docs only)

- **Question 151, ruled: (b), with the published source.** Chavas & Knaff (2022) as printed (the owner's PDF, eq. 7 and Table 2, p. 570)
  gives b 0.699, β_V −0.00618, β_VfR −0.00210, the values of the authors' code. The published paper wins over the preprint. The size
  factor is re-derived on r12 = 197 km. Not built yet; question 133 stays NOT MET whatever the change gives.
- **Question 199, ruled:** the step line's label becomes `grid zonal Courant`, with the run-health number beside it as
  `spectral Courant`. Label only; no numerics. Not built yet.
- **Known limitations, added to the list of 2026-12-20** (evidence only; Earth stays frozen):
  6. **The coupled Southern Ocean is far too warm and has little ice.** Zonal-mean sea surface at 55–65°S 10.7 °C in the coupled year against
     1.3 °C observed (recomputed by the coordinator); sea ice there 0.23 / 0.50 million km² (March / September). It is the
     ocean of P6b, already recorded there; it belongs beside every coupled product, because it also feeds the winter storms at 53–66°S.
  7. **The coupled currents look weak.** The fastest cell of the annual-mean map is 10.7 cm/s (Drake Passage) and the Gulf Stream cells
     are 3–5 cm/s. No observed figure has been opened, so this is not yet scored; a sourced comparison is planned.
  *Added 2026-12-24 (question 278; entry "2026-12-24 (rain-bursts)"):*
  8. **Convective showers over the sea come in single-step events whose spacing follows the step** (half of them within 2.75 h at 15 min, 1.25 h at 7.5 min); cause in the column: the on/off humidity trigger of the convection. Convective rain is 11–15 % of the tropical sea rain here.
     Whether mean rain depends on the step: undecided, final (65 new days, January to March: +0.4 ± 9.3 % at 7.5 min; the 9 % less of the first 15 days did not come back). Outgoing longwave over the tropical sea does: +3.9 ± 1.8 W m⁻² at 7.5 min; convective rain there is a third less. Why the longwave changes is not known.
  9. **Column cases that never convect** (sea fixed at 295–305 K, wind 10 m/s): not looked into.
- **Runs over 24 h:** the owner approved on 2026-12-22 that both T42 rotation runs of benchmark item 2 (1 Ω_E and 2 Ω_E) go past 24 h,
  each up to its 30 h limit.

## 2026-12-21 (4) — P7 item 7 (obliquity): the five runs are not equilibrated; coordinator rulings; all five continued 10 years (branch `p7-item7`, worktree `tcm-wt-physfix2`)

Brief of the coordinating session. The five item 7 runs (`tcm-wt-physfix/out/bench/lin15_def_o{00,23p5,54,60,90}_t21`,
read only) ended rc 0 on 2026-12-21 (90° 07:16, 60° 11:26, 54° 16:17, 23.5° 19:29, 0° 21:43). No verdict in this entry.

**Measured: the runs.**
- One binary, `tcm-wt-physfix/out/physfix/bin/toyclim_main_abfcd17`: the launcher `item7_launcher.sh` names it, and
  `meta.json` gives `git_hash` abfcd17eeef1 in all five. sha256 432b7c7cb397cd6e312d362df03f9e7a7444891be5f1f2bef16dd9affa62f8d3
  (no checksum was recorded at the start; file dated 2026-12-20 16:51, before the launcher started).
- Same model apart from obliquity: the 110 keys of the configs in `meta.json` are equal except `orbit.obliquity`,
  `planet.name` and `description`. Aquaplanet, 50 m slab, sea ice on, ice and snow albedo 0.7, semigray, diagnostic
  clouds, 3600 days, climatology days 1800–3600.
- Health (`run_health.json`, 3600 days):

  | ε | energy closure, atmosphere [W m⁻²] | water [mm/day] | spectral Courant max / steps > 0.8 / > 1.0 | vertical Courant max / steps > 1.0 |
  |---|---|---|---|---|
  | 0 | +0.127 | −1.3e-6 | 0.571 / 0 / 0 | 0.593 / 0 |
  | 23.5 | +0.121 | −2.2e-6 | 0.562 / 0 / 0 | 0.549 / 0 |
  | 54 | +0.054 | −6.8e-7 | 0.586 / 0 / 0 | 0.764 / 0 |
  | 60 | +0.052 | −1.8e-6 | 0.681 / 0 / 0 | 0.882 / 0 |
  | 90 | +0.024 | +1.5e-6 | 0.871 / 643 / 0 | **1.154 / 12** |

  The earlier 90° run with `star_bands` (2026-12-16) had +0.029 W m⁻² and spectral Courant 0.862 (336 steps > 0.8).
- **o90's vertical Courant number** (ruling 6): 1.154 at day 1915.8 (σ 0.085, 69.2° N, 309.4° E). Daily maxima above
  1.0 on days 507, 1915 and 2872, 12 steps above 1.0 in all (54 above 0.8). The record is diagnostic only
  (`primitive/health.rs`): no limiter acts on the explicit vertical advection and nothing aborts on it. The semi-Lagrangian
  humidity transport splits its own sub-steps at 0.5, as on every step. No non-finite value: the run finished, and the
  daily maxima contain no NaN. The largest humidity-fixer correction was 2.0e-4 of the vapour mass (day 3490). Not a blocker by the ruling.
- **Equilibrium (SPEC.md §9.5.2): not shown for any run.** `tools/equilibrium.py` cannot run: `diagnostics.csv` has one
  row per year (no `diagnostics_every`) and the tool needs ≥ 12. By its own arithmetic on the year-boundary rows: over
  the last 10 years (the whole run, with spin-up) TOA − closure residual is +0.50 to +4.34 W m⁻², so all fail. Over years 6–10
  (the climatology), using the trend of the yearly snapshots (not annual means):

  | ε | net TOA [W m⁻²] | residual | TOA − residual (limit ±0.3) | snapshot trend [K/yr] (limit 0.02) |
  |---|---|---|---|---|
  | 0 | −0.838 | −0.130 | −0.709 | −0.120 |
  | 23.5 | +0.442 | −0.123 | +0.565 | +0.114 |
  | 54 | −0.144 | −0.049 | −0.095 | −0.036 |
  | 60 | +0.097 | −0.049 | +0.145 | +0.007 |
  | 90 | −0.157 | −0.013 | −0.144 | −0.010 |

  The net TOA of 0° is −0.8 to −1.3 W m⁻² in each of years 6–10, so that run is still cooling. 23.5° is still warming.

**Information, not equilibrated (no verdict may be drawn from it, ruling 2).** Climatology years 6–10, annual
zonal-mean T_s, cos-weighted; "rows" means the case header's pole − equator (outermost rows ±85.8° minus equatorial
rows ±2.8°); amplitude is max − min of the monthly zonal mean over |φ| > 60°.

| ε | T \|φ\|<10° | T \|φ\|>80° (N / S) | eq − pole | (\|φ\|<30°) − (\|φ\|>60°) | pole − eq, rows | amplitude N / S |
|---|---|---|---|---|---|---|
| 0 | 302.36 | 245.37 (245.23 / 245.50) | +56.99 | +45.75 | −59.80 | 1.7 / 4.1 |
| 23.5 | 300.39 | 257.04 (259.69 / 254.39) | +43.34 | +35.23 | −44.64 | 14.3 / 23.6 |
| 54 | 288.23 | 304.87 (304.60 / 305.15) | −16.64 | −14.49 | +16.62 | 13.9 / 14.0 |
| 60 | 285.73 | 306.26 (306.67 / 305.86) | −20.53 | −18.24 | +20.62 | 15.4 / 15.0 |
| 90 | 280.14 | 311.87 (311.79 / 311.95) | −31.73 | −27.84 | +32.16 | 17.8 / 18.4 |

**Coordinator rulings (2026-12-21 21:52), recorded.**
1. The case-header tests of 3fb6760, committed before the runs, decide (the coordinator's rule 2: tests declared
   earlier take precedence). They are: pole − equator < 0 at 0° and 23.5°, > 0 at 60° and 90°, and the crossing, by
   linear interpolation between neighbouring obliquities of opposite sign, within 54 ± 6°. The coordinator's tests
   2b–2d of the same day do not apply. The seasonal cycle is recorded against the header's "~15 K", with no pass or fail;
   the 2b numbers and the amplitudes are reported as information.
2. SPEC.md §9.5.2: climatologies only from equilibrated runs, so no verdict yet; the table above is information only.
3. All five continue 10 model years from their day-3600 restarts, with the same binary (checksum checked) and the same
   case, changing only `diagnostics_every = "1day"`, so that `equilibrium.py` runs unchanged. The continuation case sits
   beside the original case, which is not changed. First, a check that the change touches output only.
4. Two lanes, one run at a time each, 4 threads, nice 10, nohup, in the order o00, o23p5, o54, then o60, o90, with a new
   done file and a timeout of 2× the estimate. The vegetation segment 4 and the KS15 T42 sweep are not touched.
5. Verdict, fixed now: each case is judged on its 10 continuation years only if `equilibrium.py` passes on them.
   Item 7 is MET only if all the header's sign tests pass and the crossing lies within 48–60°. A case that still fails
   equilibrium is "not judged", and the coordinator then decides whether item 7 is NOT MET.
6. o90's vertical Courant number is recorded (above); it is not a blocker unless a NaN or a limiter appears.

**Done.**
- Continuation cases `cases/bench/linsenmeier2015/lin15_def_o{00,23p5,54,60,90}_t21_cont.toml`: a copy of each case with
  a header added and the line `diagnostics_every = "1day"`, nothing else.
- **Check that the cadence is output only (measured):** 5 days from o00's day-3600 restart, once with the original case and
  once with the continuation case, 4 threads each, in a scratch folder (deleted afterwards). Both rc 0. All 223 restart arrays,
  the 81 climatology files and the 5 field files are byte-identical, and so is the last diagnostics row. The only
  difference is the config echo in `restart.json` (`diagnostics_every` null against 86400). **Bitwise identical.**
- Lane script `tcm-wt-physfix/out/bench/item7_cont_lane.sh`, not in git (it lives in `out/`, like `item7_launcher.sh`).
  Each lane takes the next unclaimed case (an atomic `mkdir` claim) and checks the sha256. It refuses an existing output folder and runs
  `RAYON_NUM_THREADS=4 timeout <2× estimate> nice -n 10 toyclim_main_abfcd17 run --config <case>_cont.toml --restart
  <run>/restart --out <run>_c1 --length 7200day` (the length is the end day). Each finished run is appended to
  `out/bench/item7_cont_done.txt`, with a log in `out/bench/item7_cont.log`. The timeouts are 2× the first 10 years'
  wall time: 0° 4.5 h, 23.5° 6.4 h, 54° 9.7 h, 60° 8.4 h, 90° 7.5 h.
- Started with nohup after both other launchers had begun their runs (KS15 Ω_E 21:53:34, vegetation segment 4
  21:53:48). Both of those launchers wait for `toyclim_main_abfcd17` only before they start, so the lanes do not hold them.
  Lane A started 21:56:11 (PID 1016247, o00), lane B 21:56:13 (PID 1016264, o23p5). 16 threads in use in all.
- **Expected end (not measured):** from the first 10 years' wall times, with 0–30 % added for the fuller machine. Lane A:
  o00 about 00:10–00:50, o54 about 05:00–07:10, o90 about 08:50–11:50. Lane B: o23p5 about 01:10–02:10, o60 about
  05:20–07:30. All five done about 09:00–12:00 on 2026-12-22.

**Expected, not measured:** whether 0° and 23.5° settle within 10 more years. Both sit 0.4–1 W m⁻² from balance on a
50 m slab (heat capacity about 2×10⁸ J m⁻² K⁻¹), so the remaining drift is a few tenths of a kelvin. The 23.5°–54°
crossing on the information table lies near 45.5°.

**Not done:** no verdict; no tool `tools/obliquity_item7.py` and no figure yet (after the continuation); the papers not
opened in this session; no PR (it waits for the verdict). No code, default, criterion or SPEC.md change; nothing tuned.

**Files touched:** `docs/progress.md`; `cases/bench/linsenmeier2015/lin15_def_o{00,23p5,54,60,90}_t21_cont.toml` (new).

## 2026-12-22 (2) — Coordinator rulings: rain evaporation, scope and control fixed before the three test years; go given (branch `coord-rulings-2026-12-22b`, docs only)

### Question 143 and the go for the three test years (16:24; the run does not exist)
Built on branch `rain-evaporation` (86f7c03) by the owner's decision of 15:45; off by default. **Checked by the coordinator in the files:** the scheme's code against the formula the builder transcribed; the case against
its control (the one physics key; length, start of the averages and text besides); the limits in `tools/rain_evap_pair.py` against the recorded rule; the frozen binary's checksum; the expected number committed (da34a05,
15:57) before the first 3-D step with the scheme (16:05–16:07). Not repeated: the bitwise comparison, the column tests and the source's page.
- **Question 143, scope: large-scale rain and snow only, as built.** The convection scheme relaxes the layer to a reference humidity and pays for the moistening from its own rain, and the published convective constant
  belongs to another scheme and is printed with conflicting values. Choosing one would be fitting.
- **Written before the run, because of this scope:** in the 5-day test the convective rain of the globe rose from 0.48 to 0.97 mm/day. Rain that moves from the large-scale to the convective kind escapes the scheme.
  Convective and large-scale rain of the driest class are therefore reported beside the verdict. The verdict itself uses the total rain, as fixed.
- **Reference of the humidity limit: 0.328**, the mean of the two control years with hourly rain (0.331 and 0.325). The limit stays +0.024. This fills a gap in the rule; no limit is changed.
- **Expected number:** 57 % of the large-scale rain of the driest class evaporates on the way down (± 2, sampling only). It replaces the 42 % and 87 % above, which left out the source's factor (1 − cloud fraction).
  It is the loss of falling rain, not the expected drop at the ground.
- **Limit on other planets, stated in the code:** the constant holds the size and fall speed of water drops near 1 bar and 9.8 m s⁻². This has to be weighed before any default is considered.
- **Added after the advisor's answer (run started 16:24, no result):** beside the verdict, as records only: rain by latitude band and kind, and the P5 rain rows with the key on.
  The 5-day pair read by the coordinator, off → on: energy closure of the air −0.013 → −0.024 W m⁻², water −3.0e-4 → −1.8e-4 mm/day; global rain 3.206 → 3.000 mm/day, evaporation at the surface 3.251 → 3.053;
  formed large-scale 2.752 → 2.646, convective 0.455 → 0.962, evaporated on the way 0.608, which adds up to the rain at the ground. No sign of double counting. Five days are not a climate.
- **Go:** three years, 4 threads, limit 16 h, frozen binary. No further run after the result is seen. Switching it on by default is the owner's separate decision.

### Item 1: time step of the fast T42 run (16:27; that run does not exist)
Both T21 runs of the corrected case are finished; the slow T42 run has started as committed (15 min). **Ruled: the fast T42 run uses 10 min instead of 15 min; nothing else in its case changes.**
- Reason, numerical only: the largest spectral Courant number of the fast T21 run is 0.708 at 20 min (wind 175 m/s, day 1433). The same wind at T42 gives 1.05 at 15 min and 0.70 at 10 min (recomputed by the coordinator).
  SPEC.md §9.8 asks for a shorter step above 0.8, and the abort acts above 1.0.
- It is an exception to ruling 6 of 13:25 ("no further change to the case"), made after the T21 results exist. The coordinator has not been told and has not looked up how they compare with the paper. The slow run keeps 15 min (expected about 0.45).
- The step is not changed a second time. If the run is cut or not steady, item 1 keeps today's status, as ruled. Expected 22 h on 2 threads; 4 threads are given, limit 24 h.

- **What a shorter step brings with it (worker's list, before the start; accepted):** the physics and the gray radiation have no interval of their own and are called every step, so every 10 instead of 15 min; the time filter
  (ν 0.1, α 0.53) acts 144 instead of 96 times a day; the Courant abort acts after 4 instead of 6 h. Averaging window, sampling, output, diffusion and sponge are set in time and do not change. Keeping 15 min for the
  physics would need new code. The effect on the result is not measured; it is listed beside the verdict, as the fast and slow T42 runs now differ in it.

### Merge orders, continued
- 16:06: #145, #146, #147, #148 ordered in this sequence (heads 291b1ec, 8ea60a3, 07c5095, 1d1286f), all checks green.
  All four merged: ccd80ed, f650b16, daf1b56, 1ad83e6; main's check passed after each (the merger's report).
- 17:02: #149 ordered (head 10967b5, the budget code of #148 joined by its session; budget numbers bitwise unchanged by its own 5-day comparison) and merged: 85993cc.
- Next: this branch; then `rain-evaporation` as its own pull request, after the test years are scored.

## 2026-12-22 (5) — P7 item 2: the T42 run at Earth's rotation is finished; numbers only, no verdict (coordinator; branch `coord-rulings-2026-12-22c`)

Case `ks15_rot1_dt5_p2_t42`, started 2026-12-21 21:53, ended 2026-12-22 17:46: rc 0, 3000 days, 71 593 s on 4 threads, no warnings. Climatology days 1500–3000. `ks15_rot2_dt5_p2_t42` started by itself at 17:46
(limit 30 h). **The verdict waits for that run and follows the ruling on question 166, unchanged.**
- **Health:** spectral Courant 0.211 at most; energy closure +0.024 W m⁻² (4 Ω_E: +0.38), water −5e-7 mm/day.
- **Steady:** `tools/equilibrium.py --years 4` over the last four years (daily rows; the run covers 8.2 years, so the usual ten are not possible): T_s trend −0.017 K/yr (limit 0.02), net TOA − closure residual −0.003 W m⁻² (limit 0.3).
  The trend is close to its limit; the four 375-day means of T_s are 294.37, 294.35, 294.37, 294.31 K.
- **Measured** (`tools/gray_bench.py`, beside the finished 4 Ω_E run read by the same tool):

| T42 | equator − pole, rows / bands | global T_s | jets per hemisphere at σ 0.19 | Hadley edge | ψ max |
|---|---|---|---|---|---|
| Ω_E | 41.6 / 36.3 K | 294.3 K | one: 29.3°, 41.8 m/s | 25.2° | 16.9 × 10¹⁰ kg/s |
| 4 Ω_E | 59.6 / 53.0 K | 298.5 K | two: 15.3° 18.2 m/s, 48.8° 11.7 m/s | 14.9° | 4.8 × 10¹⁰ kg/s |

- **To be used by the verdict:** the paper's jet at 200 hPa read off Fig. 1b is about 32° ± 4° (question 166 (b)); at T21 the model had 36.0°.

**Not done:** no figure, no change to a case, a criterion or a default.

## 2026-12-23 — P7: evaporation of falling rain, the result checked and accepted: "Main cause"; the monsoon is mostly a shift (coordinator; branch `coord-rulings-2026-12-22c`)

Checked against `rain-evaporation` at bf0f09c, pushed: exit 0, 1095.75 days, no warnings; the scoring rule untouched since the start (the one later change before the start adds a printout). I ran the scoring again: the same numbers.

**Ruled: the verdict stands as the fixed rule gives it, "Main cause".** Rain of the driest class below 60° 181 mm/yr (limit 233), rainless-day humidity +0.017 (limit +0.024), 0.72 ± 0.11 of the excess gone. One run, two scored years, prescribed sea surface. The key stays off; the default is the owner's decision.

**The monsoon, looked at by me after the result (enters no rule).** June–August rain [mm/day], from the saved monthly maps:

| | test | control | saved years 2–3, 2–6 | GPCP |
|---|---|---|---|---|
| India, 10–25°N 70–90°E (the box of the P5 row) | 24.3 | 12.5 | 15.3, 15.4 | 8.8 |
| south of it, 0–10°N 60–100°E | 5.2 | 9.6 | 9.0, 9.3 | 5.0 |
| east of it, 10–25°N 90–112°E | 16.1 | 18.6 | 21.1, 19.9 | 10.8 |
| all of it, 0–30°N 60–112°E | 11.5 | 10.8 | 11.7, 11.5 | 6.7 |

- Over the whole region the rain hardly changes; it is 1.6 to 1.7 times GPCP in every run. With evaporation more of it falls over India and less south and east of it. So "the monsoon doubles" holds for the box, not for the region. The rain excess over South Asia is older than the key.
- Error of the global seasonal rain map against GPCP (rms, mm/day), test, control, saved years: June–August 2.40, 2.62, 2.41, 2.31; December–February 1.77, 2.11, 1.82, 1.79. The control is one year and the test two, so only the comparison with the saved years is fair: no clear change.
- The cause of the shift is not known.

**Next (worker of the rain line), no new 3-D run:** the PR of `rain-evaporation`, off by default; then, from the saved years only, why the summer rain moves onto India (new question 144 if one is needed).

**Ruled after the advisor's advice (same night):** the default of the key goes to the owner together with question 146, not alone: switching it on changes the whole Earth (albedo, outgoing radiation, clouds, convective share), so it would be the first step of a new Earth tuning. Before that question is put: the monsoon analysis above (with the
other summer monsoons, the moisture import and the daily rain), and a paragraph from the sources on which atmospheres the formula and its k_e are valid for. Neither needs a run. k_e is not adjusted outside a logged Earth tuning. No benchmark is run with the key on before the owner decides.

**Merge order, 2026-12-23:** #151 (`rain-evaporation`, head ab37336) to the merger session: merge commit, branch kept. Checked: both CI checks green; in the model only the new scheme, off by default; no default, criterion, SPEC.md or tuning file changed. The South Asia numbers above were reproduced by the worker with its own code.
#151 merged the same night as f2b86e5, main's check passed.

**Ruled, the summer rain over India (branch `south-asia-rain`, dcd1527; plan committed at 8f153b5 before the numbers): accepted, the saved years do not decide the cause.** The extra rain (+9.6 ± 1.3 mm/day) is imported moisture, not local recycling; an earlier onset is not supported (two dates on each side); no sign of storms of single cells; of the four other summer monsoons West Africa
gets clearly less rain, nearer to GPCP, Central America probably, and two are not separable: India is the exception. (Corrected 2026-12-23 after the code review of #152: before it, the onset stood here as excluded and Central America as clear.) The deciding runs (pairs from 1 May; the key on only inside or outside the box) are **not ordered**: the switch's verdict does not hang on them, and the monsoon belongs to a tuning, if the owner orders one. It is listed as an open cost of the key.

**Ruled, the range of the formula (same branch, ffd6d94, entry 2026-12-23 (3)): accepted; it goes into the text of question 146.** The bounds and budgets of the scheme hold on any planet; its rate is an Earth fit: by the worker's own estimate it evaporates about three times too little at 0.1 bar and about eight times too much at 10 bar (column loss, one drop size). At weak gravity
even the direction of the error is open: it depends on how the drop size changes (corrected after the code review of #152; "a quarter too little" stood here). Since there is one general model, a default "on" would also act on such planets. The owner is therefore to be shown, beside "on" and "off", that a published form with air density, diffusivity and heat conduction exists (Abel and Boutle, IFS documentation Cy41r2, part IV, eqs. 7.71–7.76). It is not ordered.
The "Main cause" verdict is about Earth and is not touched. Known slip, left in the log: the row of 2026-11-21 in `docs/tuning.md` links another paper of the same author for Frierson (2007); the paper is doi:10.1175/JAS3935.1.

**Merge order, 2026-12-23:** #152 (`south-asia-rain`, head b77875c) to the merger session: merge commit, branch kept. Checked: both CI checks green; a comment in one Rust file, two analysis scripts and progress entries; no code of the model, default, criterion, SPEC.md or tuning file changed. Merged the same night as 2a007f1, main's check passed.

## 2026-12-23 (5) — P7 item 1 judged with the paper's printed set-up: fast NOT MET, slow MET (coordinator; branch `coord-rulings-2026-12-22c`)

Four runs, branch `p7-item1-paper-setup` (e8ba0b5, #153), entry 2026-12-23 (4). The T42 pair judges, by the criteria fixed before the runs. All four ended with code 0 and are steady. I computed the deciding numbers again from the saved maps with my own few lines: the same.

| T42 | night minimum T_s (≥ ~240 K, ±3 K: pass from 237) | rain maximum (slow: ≥ 40 mm/day at the substellar point) | in kind | status |
|---|---|---|---|---|
| fast (Ω_E) | **227.8 K** | 51.6 mm/day near 15° (paper: near 15°) | superrotation aloft 32.7 m/s: yes | **NOT MET** |
| slow (Ω_E/365) | **238.5 K** | 71.4 mm/day beside the substellar point | weak temperature gradients aloft, 0.42 K at 500 hPa: yes | **MET** |

- **Item 1 stays one counted failure**, now with the paper's own set-up as far as small keys carry it, and at T42. The number of counted failures of P7 does not change.
- The slow case passes only through the tolerance: its whole night side is between 237 and 240 K. It is not to be quoted as "above 240 K".
- The fast case is not only a matter of the pole row: outside the polar caps the lowest value is 234.2 K, and 14 % of the night side is below 237 K.
- T21 is not good enough for the fast case (213.6 K against 227.8 K at T42; the time step differs too). The slow case is the same at both.
- Not known: the cause. Listed, not corrected: virtual temperature (P11, the owner's), finite-volume vapour advection, the filter, T85 L30. No further run is ordered.
- **The old slow row of `docs/benchmarks.md`, "rain maximum low", is withdrawn:** its 12–13 mm/day was a zonal mean, not a map maximum.

**Merge order, 2026-12-23:** #153 (`p7-item1-paper-setup`, head e8ba0b5) to the merger session: merge commit, branch kept. Checked: both CI checks green; the model's new keys (`sw_path`, `phases`, `liquid_exact`, `deep_closure`) are off by default, six regression cases byte-identical by the worker's run; no default, criterion, SPEC.md or tuning file changed.
The open status cells in its `docs/benchmarks.md` are filled from the ruling above (done). Merged as 6cb0fa2, main's check passed.

**Merge order, 2026-12-23:** #154 (`rain-evap-koeppen`, head a3be6d0) to the merger session: merge commit, branch kept. Checked: both CI checks green; two Python files, a figure and a progress entry; the numbers reproduced by me before the review, unchanged since. No code of the model, default, criterion, SPEC.md or tuning file changed.

## 2026-12-23 (7) — P7 item 2: the T42 rotation sweep is complete; measured, not closed: three gaps in the wording go to the owner (coordinator; branch `coord-rulings-2026-12-22c`)

`ks15_rot2_dt5_p2_t42` ended 2026-12-23 16:53: rc 0, 3000 days, 83 198 s on 4 threads by the clock (65 300 s by the program; the machine stood still 09:49–14:47), no warnings. Climatology days 1500–3000.
- **Health:** spectral Courant 0.192 at most, vertical 0.349, 0 steps above a limit; energy closure +0.13 W m⁻², water 4e-5 mm/day.
- **Steady:** `tools/equilibrium.py --years 4`: T_s trend −0.0055 K/yr (limit 0.02), net TOA − closure residual −0.000 W m⁻² (limit 0.3). Four years, not the usual ten, as at Ω_E; 4 Ω_E by the accepted substitute.
- **Measured** (`tools/gray_bench.py`; paper values are readings of KS15's figures, quoted in the case headers before the runs):

| T42 | equator − pole, rows (KS15) | jets per hemisphere, σ 0.19 (KS15) | Hadley edge (KS15) | ψ max, 10¹⁰ kg/s |
|---|---|---|---|---|
| Ω_E | 41.6 K (≈ 40) | 1: 29.3°, 41.8 m/s (1) | 25.2° (≈ 25°) | 16.9 |
| 2 Ω_E | 48.1 K (≈ 47) | 1: 20.9°, 30.0 m/s (2) | 17.9° (≈ 18°) | 10.1 |
| 4 Ω_E | 59.6 K (≈ 59) | 2: 15.3° and 48.8°, 18.2 and 11.7 m/s (≈ 3) | 14.9° (≈ 13°) | 4.8 |

**Ruled (coordinator, by question 166's rule):** equator − pole rises and the Hadley cell narrows at every step, at one resolution: both clauses MET. At Earth's rotation equator − pole (+1.6 K), the jet number and the Hadley edge are inside ±3 K / ±3°. The jet latitude is **not comparable**, as fixed before the run: 29.3° against 32° differs by 2.7°, less than the reading error of 4°.
**Not ruled: item 2 stays open**, neither MET nor NOT MET. A fresh reader who was not told my view found three places where the written rule does not decide; settling them words a criterion, which is the owner's (question 169).

**Weaknesses, whatever the answer.**
- The rise in jet number rests on one step. At 2 Ω_E our second jet is only a shoulder at σ 0.19; a separate maximum near 38° appears from σ 0.27 down. The level of the rule is not changed after the result.
- T42 covers 1 to 4 Ω_E. In the T21 run at Ω_E/4 the same tool counts two maxima (58.1°, and 2.8°, which is equatorial superrotation), so the raw count does not rise over the whole range 1/8 to 4.
- Our jet at Ω_E is 41.8 m/s; the paper's text says about 30. Speed is not among the values of ruling 166.
- T_s at Ω_E drifts −0.017 K/yr, close to the limit. Gravity and S0 were run at T21 only; S0 600 → 1000 falls 4.8 K where the paper's curve reads +1 K.

**Figure** `docs/figures/P7/ks15_t42_sweep.png`, opened: rows Ω_E, 2 Ω_E, 4 Ω_E. Left, the tropical cells narrow and weaken downwards, one jet marked per side in the first two rows and two in the third. Right, the poleward eddy momentum flux moves equatorward and weakens. Bottom, the three T42 points lie on KS15 Fig. 8a within 2 K; the T21 points lie above it at 2 and 4 Ω_E.

**Merge record:** #154 merged as 12581af, the main version's checks passed. **Merge order given:** this branch's own pull request (records and one figure only), to the merger session once its checks are green.
**Not done:** no further run, no change to a case, a criterion or a default.

## 2026-12-23 (8) — Owner's decisions on questions 169 and 146: item 2 MET on the generous reading; three days of preparation ordered (coordinator; branch `coord-rulings-2026-12-22c`)

**Question 169, owner: P7 item 2 is MET.** Jets 1, 1, 2 count as a rise (never falling, higher at the end). The jet latitude stays "not comparable" and the item may pass without it. The trend with atmospheric mass is counted once, in item 9 only.
**To stand beside the verdict, by the owner's order: this is the generous reading; the jet result rests on a single step, and the jet position was not compared.** Failed benchmarks stay four (items 1, 7, 9 and THAI Ben 1); P8 stays not accepted.

**Question 146, owner: option (a) starts.** At most three days, from 2026-12-23 17:00 to **2026-12-26 17:00**. Earth stays frozen, no default changes, nothing is tuned.
- **General rain evaporation:** judged on Earth by the same rule, limits and control as the finished pair, no constant adjusted. Which of its constants are still Earth fits is written down.
- **Cloud prototype #65** may join if it passes its column tests and a one-year Earth check inside the same three days. If not, it goes back to waiting and the tuning question comes to the owner without it. This replaces, for these three days, the ruling that it waits until after the final Earth run.
- **The tuning is a separate decision of the owner**, brought after the three days with whatever is ready. It is not started before.

**How it is carried out (coordinator).**
- Two workers, each in its own folder and branch from main: rain evaporation in `tcm-wt-maps` (questions 144, 145), cloud water in `tcm-wt-fable-cloudwater` on a new branch, #65's own branch untouched until the check is judged (questions 147, 148).
- Threads: 4 for each long run, 4 for each worker's builds and tests; never above 16 in all.
- The rain worker writes down, before any 3-D run, every constant with its source and whether it is an Earth fit; whether the fall speed contains gravity and air density; and whether the source's equations can be driven by a flux of rain without a closure of our own. **If a closure has to be invented, it stops and reports.** The verdict rule, its limits and the control year are those of "Question 142 (ii)", unchanged.
- The cloud worker brings the pass rule of the one-year check to the coordinator **before the year starts**; it is fixed here first. The untuned prototype is known to be too bright on Earth, so the rule has to say what counts as a pass without tuning.
- No run is added after a result is seen. Neither scheme is run on an exoplanet benchmark in these days. The two are not combined in one run without a ruling.

## 2026-12-23 (10) — Coordinator rulings on questions 144 and 145: the second form of rain evaporation accepted, go for its three years (branch `coord-rulings-2026-12-23`; written before the run exists)

Built on branch `rain-evap-general` (9734f7b, pushed), off by default; the worker's entry there is "2026-12-23 (9)".
**Checked by the coordinator in the files:** the source pages (IFS Cy41r2, part IV, pp. 104–107) against the code and its constants; the drop integral derived again by hand and done numerically with separate code (rain flux and evaporation agree to 1e-9 at 0.9, 8.6 and 86 mm/day); the case against the finished pair's case (one physics key and texts); `tools/rain_evap_pair.py`
unchanged from main, called by the new scorer; the frozen binary's checksum; the expected loss committed (da72cfa) with the code. Not repeated: the column tests, the bitwise comparison, the smoke runs.

- **Question 144, ruled: yes.** Eq. 7.76 cannot be right as printed: its first term is negative, and 1/ρ stands both there and in eq. 7.75. The integral of the printed eqs. 7.71–7.74 over the printed drops is used. It adds no constant.
- **ECMWF's own code multiplies the rate by 0.5 and differs elsewhere; none of that is documented.** It is not used, and it is not taken up after the result either: that would be choosing a constant by its effect. It is a listed uncertainty: the rate may be about twice what ECMWF itself runs.
- **Constants still fitted to Earth:** drop sizes, fall speed (it knows air density, **not gravity**), everything about snow, the least rain fraction 0.1 and the humidity limit 0.7. The gas properties are those of air. The form is more general in pressure and temperature, not free of Earth.
- **Question 145, ruled: go.** Three years, 4 threads, limit 16 h, frozen binary, scored on years 8 and 9 by the rule of "Question 142 (ii)", limits unchanged. No further run after the result is seen.
- **Expected, written before:** 87 % of the large-scale rain of the driest class evaporates on its way down (first form 57 expected, 51 measured). Known risks, also written before: more humidity (limit +0.024; the first form gave +0.017), deserts drier than observed, more convective rain, which this scheme does not touch.
- **Reported beside the verdict, as records only, the same as for the first form:** rain by kind and region, summer rain over India, the P5 rain and energy rows, climate classes against Beck et al. (2018), and each beside the first form's value. If the two forms get different verdicts, both stand; the choice belongs to the owner's tuning decision.
- **Added during the run, no result read (code review of the branch): the run goes on unchanged.** The review found that rain which forms where the previous step's cloud is 0 starts on a tenth of the cell, although this model condenses only in a saturated cell. The source prints exactly that value for rain without cloud (p. 105), so the code follows it;
  the mismatch comes from our cloud being one step old. If such rain covered the whole cell, the expected loss of the driest class would be 0.90 instead of 0.87, of all land 0.79 instead of 0.68 (offline, probably an upper estimate). Listed as an uncertainty of the form: **the run may evaporate too little over wetter land.** It is not changed after the result.
  Two faults that cannot act in this run (another saturation option; thin hot air) are to be repaired, with the Earth path shown bitwise unchanged against the frozen binary.

## 2026-12-23 (11) — Work folders deleted on the owner's order (coordinator; branch `coord-rulings-2026-12-23`)

The owner approved the list before it was carried out. Free disk 43 → 73 GB.
- **Deleted completely, raw output included:** `tcm-wt-plates`, `tcm-wt-relief`, `tcm-wt-worlds`, `tcm-wt-physfix2`; before them, without results in them, `tcm-wt-fable-gpu`, `tcm-wt-fable-guides`, `tcm-wt-q50-records`. Older entries that name files in these folders (for example `out/p10start`, `out/q203c`, `out/q168`, `out/readme`, `out/g3b`) now point to nothing; their numbers and committed figures stand.
- **Only the build folder `target` deleted:** `tcm-wt-physfix3`, `tcm-wt-physfix`, `tcm-wt-veg`, `tcm-wt-viewer`. Their `out/` folders are untouched.
- **Kept:** every branch (all were on main, except `q50-records`, whose three commits are only in the local repository); the papers and the sea-floor age file from the relief and plates folders, copied to `ToyClimateModel/out/papers` and compared byte for byte.
- A new session on one of the deleted lines makes a new worktree from its branch or from main.

## 2026-12-23 (12) — Coordinator rulings on questions 147 and 148 (cloud water, pass rule and go), and one record added for the second rain form (branch `coord-rulings-2026-12-23`; neither result exists)

After the advisor's answer of this evening. The advisor judged the cloud rule without being told the five-day numbers. **The coordinator had seen them** (cloud water 105 against 56 g m⁻², shortwave cloud effect −64 against −51 W m⁻²) when ruling. The rule was committed at 17:19 (344731b), before the first five-day output (18:04).

### Question 147, ruled: the proposed rule (branch `cloud-water-146`, b7fba44) stands, with one change and three things to print
Checked: the rule run on the control year passes; the limits come from SPEC.md, `docs/tuning.md` and saved runs of the present scheme; closure was the only thing added to the tool after 17:19.
- **A, C1, C2, C3: as proposed, no limit changed.** "Within reach" keeps its strict meaning: one single set of the five cover knobs, inside its ranges. An expected underestimate of the reach is not counted in the prototype's favour after the result. The prototype's own constants stay out of the reach: no published threshold below 0.25 g/kg is known.
- **B, changed before the run:** cloud water of **July to December** of year 8 against year 7, limit 2.3 % unchanged. Year 7 is the spin-up year with the soil still adjusting, and the limit is the range between spun-up years, so March to December could fail on the spin-up alone. March to December is printed beside it. A failure of B alone is read as "not shown steady".
- **Printed with the verdict:** (i) the share of knob sets that reach; (ii) the largest cloud cover among them. **If it is below the control's 0.566, the verdict reads "within reach only with less cloud than now"** (observed about 0.67); (iii) ice water, not judged.
- **Checked in the code by the coordinator, on the advisor's question:** the rain and snow thresholds are compared with the water inside the cloud (cell mean over cover, `clouds/water.rs`, `rates(x / a, …)`), as the source has it.
- PASS lets #65 join the tuning that is put to the owner. It is not a merge and not a default. NOT PASSED: #65 goes back to waiting.

### Question 148, ruled: two model years, the first discarded, the second scored
This is the owner's one-year check with its spin-up. **Go:** 4 threads, limit 14 h, frozen binary, once. No second run, no changed limit after the result.

### Second rain form: one record beside the verdict, defined before the result
The rule of "Question 142 (ii)" finds a cause and has no upper side: a form that leaves the driest land far too dry could still read "Main cause". Therefore, **without a limit and without a word in the verdict**, |ln(rain / GPCP)| is reported for the driest class below 60° and for all land, for the control, the first and the second form, from the same means as the verdict. Smaller is nearer to the observed rain.
- To the owner the form is called "more general in pressure and temperature; drops, fall speed and snow still Earth", not "the general one". With it goes the sentence that ECMWF's own code appears to run half the printed rate.
- Possible next steps, listed and not ordered: gravity in the fall speed (Loftus and Wordsworth 2021, doi:10.1029/2020JE006653), and gas properties from the planet's own gas.

## 2026-12-23 (13) — Owner's order: two measurements for the failed planet tests, beside the preparation (coordinator; branch `coord-rulings-2026-12-23`)

**Owner, 2026-12-23:** (step 3) how heat reaches the ground on the night side, and (step 4) the CO₂ warming in very cold air, may be measured now from saved data, or with short runs once tonight's two runs have finished, as long as no default, criterion or tuned constant changes. The findings come to the owner together with the tuning decision on 26 December.
**The choice of what to repair stays the owner's.** For step 3 also: does the same process explain why Earth's nights are too warm while the tidally locked night side is too cold? The signs are opposite; if one cause cannot explain both, it is said plainly.

**How it is carried out (coordinator).**
- Step 3 in `tcm-wt-physfix3`, new branch `night-coupling` from main, questions 233 and 234. Items 1 and 9 and the gate Earth's nights. Step 4 in `tcm-wt-physfix`, new branch `cold-co2` from main, questions 236 and 237. THAI Ben 1. Both finish by 2026-12-25 20:00.
- **Before the numbers:** each worker commits a short plan with the quantity, the reference, its reading error, and what each outcome would mean, "undecided" included. A comparison with a paper is made only for the same quantity.
- **Until both long runs have ended:** saved data only, at most 2 threads each, no builds of the model. After that: short runs, each at most 2 hours, at most 4 threads per worker, planned and committed before they start. Existing keys may be set in a case of its own; a new key may only write output. No new physics scheme, no change of a constant, no run chosen after a result to improve it.
- No benchmark changes its status by these measurements. Nothing is repaired or proposed as a default. A possible repair is named with its cost and what it would touch, not built.
- Known before the start: at Earth's stations 29 % of the missing day-night range is a night too warm, 71 % a day too cool (entry "2026-12-21 — DTR"). Items 1 and 9 use gray radiation, Ben 1 is dry with band radiation.

## 2026-12-23 (15) — Step 3 (heat to the ground at night) accepted as a measurement; ruling on question 233 (coordinator; branch `coord-rulings-2026-12-23`)

Worker's entry "2026-12-23 (14)" on branch `night-coupling` (55c1226); plan committed at a520e99, before any number.
**Checked by the coordinator from the raw maps:** item 1 at T42, coldest point 227.8 K with longwave down 99.7, up 153.1, turbulence +52.0 W m⁻²; item 9, the last row's ground warmer than its lowest air level by 0.6 K at 1 bar and 0.4 at 3 bar in both hemispheres and losing heat to it; its two poles warm by 4.1 (north) and 6.9 K (south). Not recomputed: the frozen-air estimates, the Earth station statistics.
- **Accepted:** items 1 and 9 do not share the suspected cause at the ground (hypothesis of 2026-12-20, `docs/benchmarks.md`, "Why this order"): **it is not supported.** No single exchange law depending on stability repairs both the locked night side and Earth's nights; the printed law of Frierson et al. warms both.
- **Read with care:** the shares in item 1 (cold air 0.38–0.89, exchange 0.13–0.32) are estimates with the air held fixed; "main cause" stays undecided. What makes Earth's nights too warm is not found. Why the polar air is too cold (item 1) or is warmed aloft (item 9) is not known.
- **Correction of the record:** "the pole warms by about 4 K" in item 9 is the north alone; the mean of both is 5.5 K against the paper's 8.5 ± 1.4. Item 9's verdict rests on the equator − pole difference and does not change here.
- **Question 233, ruled:** R2 (one column with a free ground at four winds) and R3 (item 1 fast at T21, stronger gustiness against a control, tests the frozen-air assumption): **yes**, after both long runs have ended, planned and committed first. R1 (GABLS1): **no**, it needs a key that is more than output. R4 (Earth, hourly lowest level): **no**, without observed fluxes it would show what the model does, not what is wrong.
  R3 changes a value in a case of its own to measure a sensitivity. It is not a candidate for the benchmark and does not count toward it.

## 2026-12-23 (16) — Step 4 (THAI Ben 1, longwave in dry air) accepted as a measurement; ruling on question 236 (coordinator; branch `coord-rulings-2026-12-23`)

Worker's entry "2026-12-23 — THAI Ben 1: the longwave in cold dry air …" on branch `cold-co2` (3dda412); plan committed at d77c862, before any number.
**Checked by the coordinator:** the run's means from the raw maps (T_s 228.3 K, night 194.2, longwave down at night 71.9 W m⁻²); the constants in the code (dry optical depths 0.53 and 7.8 over everything outside 8–14 µm). A rough estimate of my own from the Planck function: the CO₂ band at 580–760 cm⁻¹ holds 16–20 % of the emission at 180–300 K, so with N₂–N₂ about a quarter comes back, while our constants give about 0.56 at 180 K and 0.41 at 300 K. Both agree with the worker's 0.26–0.27 and 0.52–0.39. **Not recomputed:** the line-by-line calculation itself, the published models' files.
- **Accepted:** our longwave is far too opaque in air without vapour, at every temperature: **the fault is dryness, not cold.** +34 W m⁻² at the ground against a reference error of 5. The day side agrees with the published models; the night is 10 K above the warmest of them.
- **Undecided by the plan's own limits:** how much of the 4.8 K it explains (2.6 ± 0.8 K with the temperature pattern held).
- **Question 236, ruled:** the sensitivity run R2, **yes**, after both long runs have ended, by its reading fixed in the case header (globe ≤ −2.4 K main cause; > −1 K not; between undecided). It does not count toward the benchmark and its values are no candidate for a default.
- **Added, saved data only:** how large the same error is in Earth's own dry columns (polar winter, high and dry deserts), because the tuning decision of 26 December depends on it. Limits are committed before the numbers.
- **Question 237 stays with the owner.** Until it is answered nothing is refitted.

**Addition to (16), 2026-12-23 20:55, after the advisor's reply.** The dry-air fault can act on **item 7** too (band radiation, `scheme = "semigray"`, with clouds; cold dry winter pole); only items 1 and 9 are gray and untouched. The coordinator had told the owner that none of the other three was touched; corrected the same evening.
Added offline measurements, saved data only: the error on Earth by column water vapour (global mean and station nights), item 7's poles at 54° beside the clouds' +27 W m⁻² (question 235), the forcing of doubled CO₂ on Earth's columns. Open: our air absorbs 21.8 W m⁻² of Ben 1's starlight against 9.8–15.0 in the published models.
Advisor's advice for 26 December (advice, not a decision): the Earth tuning should wait for a repair of the dry longwave unless the error proves negligible on Earth; first a refit on generic dry columns with a pass rule fixed beforehand and the moist columns no worse than today; if that fails, the form is wrong and the owner chooses.

## 2026-12-23 (17) — The dry-air longwave on Earth, on the tilted planet and under doubled CO₂: accepted as measured (coordinator; branch `coord-rulings-2026-12-23`)

Worker's entry "2026-12-23 (2)" on branch `cold-co2` (3784dc8); limits committed before the numbers (dca1f05, 2fb0239, 24f5314). Read by the coordinator; the tables were **not** recomputed.
- **Earth:** in the global mean undecided by the fixed limits (columns below 5 kg m⁻² of vapour add −0.46 ± 0.20 W m⁻² at the top, −0.01 ± 0.30 at the ground). It matters at the top in Antarctic winter (−6.7 ± 2.0). At the ground a trace of vapour hides it. Too warm nights: undecided (+3.6 ± 4.9), and not through dry air.
- **Item 7:** the winter pole at 54° is warm and moist, so **the dry-air fault is not its cause**; the general clear-sky contrast (+5.9 of the clouds' +27 W m⁻²) is undecided. No saved midwinter column. This replaces the suspicion in the addition to (16).
- **Doubled CO₂, clear sky, at the top:** ours 4.32, RRTMG 3.39 W m⁻² (+27 %). **Not new in kind:** the calibration of P3 had 4.91 against 4.12 in one column, accepted by the owner in question 11 (2026-11-22, "+8 % cold / +29 % warm"). New is that it holds over Earth's columns. The records that book the 4.91 K on "the cloud terms" are incomplete: part belongs to the forcing, how much is not known.
  The value at the tropopause (12.7 against 5.3) is without adjustment of the stratosphere and is not a forcing.
- **Repair:** none of the existing options changes dry columns alone. Taking the dry constants away raises the outgoing longwave by 9 W m⁻² over the globe, so any repair means refitting the vapour terms and tuning Earth again.
- **Starlight of Ben 1:** our air absorbs about 12 W m⁻² too much, about 8 from our absorption formula and 4 from the blackbody star.
- Weak point: the line-by-line code sends 5–8 W m⁻² less to the ground than RRTMG in moist air, cause not tested.
- Nothing is repaired. R2 waits for the end of both long runs.

**Addition to (17), 2026-12-23 21:20: the CO₂ number recomputed by the coordinator, and the advisor's answer.**
- Doubled CO₂, clear sky, at the top, gate Earth: ours 4.29 W m⁻² with the older tool (`tools/co2_forcing.py`, 6 snapshots, 6144 columns); RRTMG 3.25, 3.42 and 3.45 on 3 snapshots with 64 columns each (own sampling, one per latitude, area-weighted). The worker had 4.32 and 3.39. **Confirmed: about 27 % too strong.** The tool's own RRTMG half was not finished: it timed out.
- The excess depends on the state: +9 % on the P4 ocean planet at 400 ppm, +29 % on its warmer 800 ppm state. "+8 %/+29 %" of question 11 was accepted from those.
- **No saved run gives the forcing with the stratosphere adjusted:** the slab pair does not start from a common state. The old pair with fixed sea surface (`cases/archive/bench/p4_review/fx_s400_c800_t21.toml`) belongs to defaults since replaced. A new one (one gate year with 800 ppm, about 3 h) is **not ordered**: it is outside the owner's order (cold air) and above the limit of 2 h.
- **Advisor (advice, not a decision):** the longwave repair before the tuning, as work of its own with Earth frozen; it moves the tuning by **about a week, not a day**. Pass rule in four parts, fixed before any fit: dry columns, moist columns no worse than today, doubled-CO₂ forcing at the top and at the tropopause, cooling above 50 hPa. Reference: RRTMG for moist columns inside its tables, line-by-line for dry ones, both between.
  The alternative named beside it: tune now, with a CO₂ response known to be wrong and a second tuning later. Tonight's rain and cloud verdicts hold either way.

## 2026-12-23 (18) — Cloud water (#65), the one-year check: NOT PASSED (C1); #65 goes back to waiting (coordinator; branch `coord-rulings-2026-12-23`)

Run `tcm-wt-fable-cloudwater/out/q146/year`, rc 0 at 23:54. Scored by the coordinator and by the worker with the tool unchanged since before the run (dc8563b): same numbers. Worker's entry on branch `cloud-water-146` (8526597).
- **A ok, B ok** (−0.31 %, limit 2.3), **C1 FAIL: E4 = 1.39, limit 1** (control 0.68), C2 ok (2 rows fail: zonal rain correlation 0.8497 of 0.85, northern snow), C3 in the bands as it is (cover 0.571; largest reaching cover 0.606).
- **By ruling 147 #65 does not join the tuning.** No second run, no changed limit. It stays unmerged; that needs the owner's own word in any case.
- **Caveat found after the result, without weight in the verdict:** E4 compares all liquid of the model with liquid seen from above (Cloud_cci; that it misses liquid under ice cloud is inferred, not stated). Liquid and ice together would give 0.40 (control 0.68), liquid not under ice cloud 1.33–1.50 (control 1.93–2.66). E4 probably favours the control.
- **Independent of E4:** shortwave cloud effect −54.7 W m⁻² (control −45.6, observed −45.3), net at the top −1.42 (+3.05, +1.02), India's summer rain 15.2 mm/day (12.5, 8.8). Nearer than the control: longwave cloud effect +27.5 (+23.2, +25.8) and global rain 3.12 (3.40, 2.69).
- **Question 149, for the owner, not urgent:** E4 is part of the tuning's score (`docs/tuning.md`); is it to be redefined before a later tuning?

**Addition to (18), 2026-12-24 00:00, the advisor's answer (advice, not a decision).** No objection to the verdict. "Not passed" is true, "worse than the present clouds" would not be. For question 149, options for the owner: E4 as all model liquid against microwave liquid water over the ice-free ocean, which sees through ice cloud (MAC-LWP, Elsaesser et al. 2017, doi:10.1175/JCLI-D-16-0902.1; **not opened yet**), or Cloud_cci with only the liquid a satellite sees (Bodas-Salcedo et al. 2011, doi:10.1175/2011BAMS2856.1; not opened).
If the owner orders the longwave repair first, a second judgment of #65 on the same saved year with a new E4 becomes possible; that is the owner's choice. The coordinator adds: such a judgment would not be blind, since the approximate results of two fairer versions are already known.

## 2026-12-24 (19) — Second form of rain evaporation, three years: "Moved, not removed" (coordinator; branch `coord-rulings-2026-12-23`)

Run `tcm-wt-maps/out/q146/years`, rc 0 at 00:25. Scored by the coordinator with the tool unchanged since before the run (da72cfa); the worker's entry (5174f3e, branch `rain-evap-general`) has the same numbers.
- **Verdict by the rule: "Moved, not removed".** Driest class below 60°: rain 232.7 mm/yr (limit 233, met by 0.3 with a chance error of 25), humidity on rainless days +0.051 (limit +0.024, passed in both years). Share of the excess that goes 0.50 ± 0.11. First form: 181 mm/yr, +0.017, "Main cause".
- |ln(rain/GPCP)|, control / first / second: driest class 1.00 / 0.44 / 0.69; all land 0.35 / 0.26 / 0.16. **The first form is nearer in the driest class, the second over all land.**
- Convective rain, which does not evaporate in either form, is 63 % of global rain (control 15 %, first form 33 %). Australia and southern Africa fall below every year without the key: too dry. Arabia (510) lies inside the range of those years (259–548): not repaired, not shown to be worse.
- India, June to August: 12.5 / 24.3 / 18.6 mm/day against 8.8. All P5 rain and energy rows pass.
- Both forms stay off by default. No second run, no changed constant. Which form, if any, joins a tuning is part of the owner's decision of 26 December.

**Addition to (19), 2026-12-24 00:35, the advisor's answer (advice, not a decision), and one reading fixed before its numbers.**
- Advice: **neither form into a tuning today**; both keys stay, off. Evaporation of convective rain: no (the scheme would rain it out again). The convection scheme is the place to look, as a measurement and later. The rain verdicts do not carry over to a repaired longwave: judge both forms again, same rule. Order recommended to the owner: longwave repair, rain forms again, question 149 meanwhile, then the tuning with whatever passed.
- **Reading, written before any number is computed:** heat budget of the air of the gate year 7 (saved climatology of `out/q56/gate_view`, global means): net longwave loss = OLR − (surface up − surface down); sunlight absorbed by the air = absorbed at the top − absorbed at the ground; sensible heat; latent heat. Beside the published budget with its printed errors (Stephens et al. 2012, doi:10.1038/ngeo1580; to be opened).
  *The longwave is a candidate for too much rain* if our longwave loss exceeds the published one by more than its error, combined from the printed terms in quadrature; *not a candidate* if ours is not larger; between: undecided. A too small absorption of sunlight by the air is named in the same way. The terms must close to 1 W m⁻², otherwise nothing is read.

### Heat budget of the air, gate year 7, beside Stephens et al. (2012) (coordinator; reading fixed at 0a37d96)
Paper opened (open copy at NOAA PSL, saved as `out/papers/stephens2012.pdf`), Fig. B1, period 2000–2010. The gate's sea surface and gases are not those years': levels, not trends.

| W m⁻², global | published | gate Earth | first rain form | second rain form |
|---|---|---|---|---|
| net longwave loss of the air | 187.9 ± 12.5 | **177.3** | 173.9 | 174.3 |
| sunlight absorbed by the air | 75 ± 10 | 71.9 | 72.5 | 72.7 |
| sensible heat | 24 ± 7 | **6.1** | 10.2 | 13.4 |
| latent heat | 88 ± 10 | 98.4 | 90.2 | 87.2 |

- The terms close to −0.9 to −1.0 W m⁻² (allowed 1).
- **By the reading fixed before: the longwave is not a candidate for too much rain.** Our air loses less heat than published, not more. The advisor's reason for "longwave first, then rain" falls away; the reason that a repair moves Earth's budget does not.
- **Noticed after the numbers, no limit was fixed for it:** sensible heat is a quarter of the published value, 18 W m⁻² below it and outside its error; latent heat is 10 above. The surface sends its heat up as vapour instead of as warmth, and that is rain. Evaporation of falling rain moves both towards the observed values (6 → 10 → 13 and 98 → 90 → 87).
- By surface, rough (land taken as cells with soil water, 0.39 of the globe, so coasts count as land): land 11.9 sensible and 75.6 latent, the rest 2.4 and 112.9. So the shortfall is over sea as well as land. Cause **not measured**.

**Order after the heat budget, 2026-12-24 00:40 (coordinator; saved data only, for the decision of 26 December).** Why does the gate Earth's surface give 6 W m⁻² of sensible heat where 24 ± 7 are published? Worker in `tcm-wt-veg`, new branch `surface-heat-split` from main, question 149 is taken, so its questions go into 238 and 239. Sea and land are read separately: over sea the bulk formula on the saved state (state or law), then the lowest layer's temperature and humidity; over land the evaporative fraction and the soil's wetness against an observation-based product. Limits before numbers.
**Nothing is repaired, even if an error in the code is found:** a correction changes the model for every planet, so it goes to the owner first (the advisor would repair a plain error at once; the coordinator does not follow that part).

**Merge order, 2026-12-24 (coordinator):** #156 (`rain-evap-general`, head f671b9a), second form of rain evaporation, off by default, no default, criterion, SPEC.md or `docs/tuning.md` touched; diff read by the coordinator, GitHub's checks green. Merge commit, branch kept. Known: the last review repair (very thin air near freezing) was not run in 3-D.

## 2026-12-24 (20) — Step 3 finished: the frozen-air estimate is not confirmed (R2, R3) (coordinator; branch `coord-rulings-2026-12-23`)

Worker's entry "2026-12-24" on branch `night-coupling` (9118232), by the plan committed before the runs (ad03136).
- **R3, by the fixed limits: undecided** (night side R = 0.59 [0.21, 0.97]; poleward of 80° 0.14 [−0.56, 0.84]). Both intervals exclude 1: with the air held fixed the effect of more exchange was overestimated, because the polar air cools when it gives up more heat. R2 (single columns) gives no single class.
- **What it does to entry (15):** item 1's exchange share (0.13–0.32) is not confirmed and probably too large; the larger fault stays the cold air. The statement that the printed law of Frierson et al. "warms both" the locked night side and Earth's nights is weaker for the locked side: the help may be small or none.
- **The answer to the owner's question stays no:** one stability-dependent exchange law does not explain both. More certain than before is only that the exchange is not the main lever at the locked pole.
- No further run on this. T21 only; T42 judges item 1. Why the polar air is too cold is not known.
- **#156 merged** as b48ff23.

## 2026-12-24 (21) — Why the surface gives too little sensible heat: accepted as a measurement; questions 238 and 239 go to the owner (coordinator; branch `coord-rulings-2026-12-23`)

Worker's entry "2026-12-24 (20) — Why the gate Earth's surface …" on branch `surface-heat-split` (ba75e31); limits committed before the numbers (c39a46e, 8b03a3d). No coding error found, nothing changed.
**Checked by the coordinator:** `z₀h = z₀m` over open water in `surface_flux.rs`, as SPEC.md §9.4.2 has it; land 50–70° N from the raw maps with a crude mask (coasts included): sensible −17, latent 56 W m⁻² (worker, pure land north of 50° N: −21, 55). Not recomputed: the published formulas, the reference products.
- **Land, the clearer finding:** evaporative fraction 0.76 against 0.44; 80 % of the excess is not from the rain. Manabe's bucket is coded as published and has no resistance of plants or soil: wet ground evaporates like open water, worst in spring. Dry land is right for the rain it gets. **Not separated:** the missing resistance and the warm air that feeds the evaporation north of 50° N.
- **Sea:** law 4.7 ± 1.1 of the 8.0 W m⁻² missing against ships, state 3.6 ± 3.2: undecided which is larger. The air over the sea is 0.9 g/kg too dry at every latitude; cause not known.
- About a third of the missing 17.9 W m⁻² is a disagreement between the published references (ships 10.8 over the sea, L'Ecuyer et al. 2015 19.1).
- All parts are offline estimates; none says what a repair would give.
- **Questions 238 (ocean roughness for heat) and 239 (resistance of wet land) are the owner's:** both change SPEC.md or add physics. No run and no build until then.

**Addition to (21), 2026-12-24 01:10: the advisor's order of work (advice, for the owner's decision), and one reading fixed before its numbers.**
- Build side by side, add to Earth one at a time. Stage 1, offline and in columns: longwave; heat roughness over sea (238, a change of SPEC.md); land resistance (239). Stage 2, gate years on the frozen sea surface, one change per step, each read with the same sheet: control, + longwave, + sea heat, + land resistance, + each rain form. Question 149 at any time. Then the tuning decision. Weeks, not days.
- For 239: a soil resistance alone cannot bring the evaporative fraction of all land to 0.44, because most of the difference is plants. To be judged on bare and sparse land only; the plants belong to the vegetation milestone. First to open: Sakaguchi and Zeng (2009), doi:10.1029/2008JD010834; Swenson and Lawrence (2014), doi:10.1002/2014JD022314. The bucket does have Manabe's own factor (full evaporation from three quarters of field capacity).
- **Reading, before the numbers:** the vapour budget of the lowest level and of the low layer over ice-free sea, 60° S–60° N, gate year 7, from the saved `mean_qlev1_*` and `mean_qlow_*` (boundary layer, convection, large-scale rain); the mean flow is the remainder. A process that takes out at least two thirds of what is removed is **named as the main remover**; below that, none stands out. It says who removes the vapour, **not** that this process is wrong: there is no observed budget beside it.

**Result of the reading (coordinator, 2026-12-24 01:15).** The saved maps are cumulative along the order of the schemes; the shares are their differences (`physics/budget.rs`). Ice-free sea 60° S–60° N, 10⁻⁶ kg m⁻² s⁻¹ (1 = 2.5 W m⁻²):

| | evaporation | mixing | convection | large-scale rain | mean flow (remainder) |
|---|---|---|---|---|---|
| lowest level | +51.1 | −49.3 | −0.2 | 0.0 | −1.6 |
| low layer (`budget_sigma`) | +51.1 | −36.3 | −2.5 | −0.6 | −11.8 |

**The boundary-layer mixing is the main remover** (96 % of what leaves the lowest level, 71 % of the low layer; limit two thirds); the same between 20° S and 20° N. The convection scheme is not the one that keeps the lowest sea air dry in this budget. Mixing carries vapour upward in nature too, so this does **not** show that it is too strong; there is no observed budget beside it. Next possible reading, not ordered: humidity by level over the sea against a reanalysis or soundings.

## 2026-12-24 (22) — THAI Ben 1: the dry-air longwave is the main cause (run R2) (coordinator; branch `coord-rulings-2026-12-23`)

Worker's entry "2026-12-24" on branch `cold-co2` (f18196a). **Checked from the raw maps:** globe 228.3 → 212.9 K, night 194.2 → 166.5 K, longwave down at night 72 → 39 W m⁻², absorbed starlight unchanged; the two configurations differ in the longwave keys only; the start of the unchanged case is bitwise the control (worker).
- **By the limit fixed before the run (≤ −2.4 K): main cause.** −15.4 K.
- **It overshoots:** three times the 4.8 K to be explained, and more than expected (213–225 K). The planet ends 3 to 8 K colder than ExoCAM, LMD-G and ROCKE-3D, so a smaller error of the other sign was hidden. Cause not known. The run still loses about 1 W m⁻² at the top.
- **Not a pass.** The values are wrong for moist air and no candidate for a default. Ben 1 stays failed at 228.3 K; four failures remain and P8 stays blocked. Were a real repair to bring Ben 1 inside, three would remain, still more than the two allowed.
- With this both measurements ordered on 2026-12-23 are finished, before their date. Question 237 (repair of the longwave) is the owner's.

**Addition to (22), 2026-12-24 01:20, the advisor's remarks.** "Overshoots" and "a smaller error of the other sign was hidden" are too strong: the paper's four globes are 213–220 K, the UM's 213 K among them, and R2 gives 212.9; the night (167 K) equals ROCKE-3D and the UM as printed (166). R2 is colder than three of the four models; whether a further error is hidden is **open**. Candidate, listed only: our air absorbs 21.8 W m⁻² of the starlight against 9.8–15.0 (entry (17): about 8 from our formula, 4 from the blackbody star).
Sea air: the 96 % of the lowest level says little, because vapour always leaves it by mixing; the 71 % of the layer below σ 0.87 is the useful number. Candidate for "too dry": depth and strength of the mixing at the top of the boundary layer; a column test belongs to stage 1, if the owner orders it.

## 2026-12-24 (23) — Two corrections to the night's measurements, ruled (coordinator; branch `coord-rulings-2026-12-23`)

Code review of the combined branch `p7-measurements-1224` found two errors in the measuring tools (not in the model): (a) the local clock used days of 86400 s while the model's solar day has 86401.37 s, so by the gate year it is about 0.9 h ahead of the model's sun; (b) the item 1 air test left out 8 W m⁻² of absorbed sunlight.
**Ruled: both repaired, dated corrections, old numbers kept.** Worker's first figures: error of the evening fall, calm / middle / windy −0.8 / −1.4 / −1.6 → −1.6 / −2.2 / −2.2 K; calm minus windy −0.72 → −0.84 K; station nights +3.6 → +4.0 W m⁻²; Frierson's law at 88° +1.2 → +0.8 K; the paper's air +5.9 → +6.0 K. No verdict changes.
**Question 240 (coordinator):** which older tools and published numbers use the same clock? To be listed first, not repaired. The day-night range at the stations (−3.0 K, −3.1 K) is a maximum minus a minimum over a day and should hardly depend on it; that is an expectation, not checked.

**Question 240, ruled 2026-12-24 (coordinator).** The worker's list (PR #157): the day-night range error at the stations moves from −3.08 to −3.03 K, at most 0.11 K at one station; `step9_stations.py`, `q194_sampling.py` and `rain_evap_climate.py` similar in size; `dry_rain.py` puts the hours of rain about 1 h late; the pass counts of `step9_stations.py` and the 00 UTC days of `scorecard.py` were not recomputed; the viewer is not affected. **Published numbers stand, with this note.** The clock is corrected in each tool before it is used for a new result; `step9_stations.py` before the next station table.

**Merge order, 2026-12-24 (coordinator):** #157 (`p7-measurements-1224`, head 099ac38): records, figures, cases and tools of the night's three measurements; no model code, default, criterion, SPEC.md or `docs/tuning.md`; all headings and questions of the three branches and main found again; GitHub's checks green. Merge commit, branch kept.

## 2026-12-24 (24) — Owner's decision: repair first, tune afterwards; three repairs, each switched off, each with its pass rule first (coordinator; branch `coord-rulings-2026-12-24`)

**What the owner decided (2026-12-24, ahead of the 26th):**
Decision 1: option A. Repair first, tune afterwards. Earth stays frozen meanwhile; vegetation steps 8-10 stay paused.

Decision 2: all three repairs, each built switched off, each with its pass rule written down before it is tested.
- Dry air and CO2 (heat radiation): yes, first. The pass rule covers dry air, moist air no worse than today, the CO2 warming at the top of the atmosphere and at the top of the weather layer, and the cooling of the high atmosphere. It is fitted to generic reference columns, never to the TRAPPIST-1e test.
- Heat over the sea: yes. The new formula may be added to the project plan as an option, switched off. The plan's default line changes only when the owner decides to switch it on.
- Wet land: yes, judged only on bare and sparsely covered ground. The plants' part waits for the vegetation work and is recorded as such.
The open check of why the air over the sea is too dry (the mixing at the top of the lowest layer) is included.

Then the repairs are added to Earth one at a time, in an order and with a reading sheet fixed before the first run: heat radiation, sea, land, then both rain versions judged again by the same rule. No two repairs in one run. No tuning. Whether anything is switched on for good, and the tuning itself, come back to the owner as separate decisions.

Decision 3: yes to a better cloud-water limit, fixed before anything is read again. Then the question whether #65 is judged once more on the saved year goes to the owner. No new cloud run until then.

Other planets: measurements may continue in the gaps, with no repairs and no changed defaults; findings are reported, not fixed.

Reports: a short status once a week with what passed, what failed and the current time estimate, and at once if any repair fails its own pass rule.

**What this answers:** 146 and 237 (option A; longwave repair yes), 238 (yes, as an option, off), 239 (yes, on bare and sparse land only). 149: a better limit yes; the second judgment of #65 stays open with the owner. 234: not mentioned, so no repair is started there.

**Stage 1, five lines, each on its own branch from main; every line stops at a checkpoint with its proposal and pass rule committed, before anything is built, fitted or tested:**

| line | branch | folder | questions |
|---|---|---|---|
| longwave of dry air and CO₂ | `lw-dry-repair` | `tcm-wt-physfix` | 242–246 |
| heat roughness over the sea | `sea-heat-roughness` | `tcm-wt-maps` | 247–250 |
| resistance of drying soil | `land-soil-resistance` | `tcm-wt-veg` | 251–254 |
| why the sea air is too dry (a check, no repair) | `sea-air-dryness` | `tcm-wt-physfix3` | 255–258 |
| cloud-water limit E4 (definition only, saved year not opened) | `cloud-water-limit` | `tcm-wt-fable-cloudwater` | 259–261 |

Stage 2 (Earth years) starts only after the columns have passed, with order and reading sheet committed before the first run. The advisor is consulted on each scheme and pass rule before the ruling.

**Question 241 (for the owner, not urgent, before the first Earth year): what does "no two repairs in one run" mean for the second step?** (a) A ladder: each run adds one repair to those already in, so the sea step is read against the longwave step; the rain forms are judged on the repaired model. (b) Each repair alone beside the unchanged control. The coordinator reads it as (a), because the rain forms are to be judged again on the repaired model.

**Merge order record:** #158 (`coord-rulings-2026-12-23`, head 2387157), this log only, merged on 2026-12-24 as 2095b6d.

## 2026-12-24 (25) — Stage 1, rulings on the proposals; the dry sea air: measured, cause not found (coordinator; branch `coord-rulings-2026-12-24`)

**Longwave** (branch `lw-dry-repair`, f7aeb70; questions 242–246; advisor consulted). Form: few bands placed in the spectrum (Williams 2026), but in the CO₂ intervals 500–850 cm⁻¹ two or three computed absorption strengths from the first round, because one strength per interval cannot cool thin air for a structural reason. Decided before any fit. At most three rounds and one judging, no second form behind it.
Reference outside RRTMG's temperature tables: line-by-line, after its error is measured, also against CIRC and Pincus et al. (2020). CH₄ and N₂O as gases of their own, amounts as inputs, zero unless a case sets them, computed, not fitted. Required range 0.3–3 bar. Moist limit judged to 310 K, reported to 325 K. A row the reference cannot judge counts neither way and is named; more than a third of an owner's part: that part is "not judged" and goes to the owner.
If only additions fail: to the owner, not automatically to Earth. The SPEC.md §9.4.1 option line is the owner's. Calling the radiation less often (it now runs every step) is a separate question, not part of this. Go given for repairing and checking the reference only.

**Soil** (branch `land-soil-resistance`, 932194c; questions 251–254; advisor consulted). Form and rule accepted with additions (vapour path tested alone, source of downward longwave named beforehand). `bare_fraction` is a required input of the key. **Expected by worker and advisor: next to no change of the year's evaporation on bare ground, because nearly all rain evaporates there anyway;** the later Earth year is read as "no harm". Go for the column stage. SPEC.md option line and the authors' wish for contact (lysimeter data, CC0): the owner's; no data committed, nobody contacted.
**A measurement added** (saved data only, no repair): Manabe's β is meant as a fraction of potential evaporation, while the model applies it to the exchange at the actual, warmer skin (cf. Milly 1992). How much of 0.76 against 0.44 is this, and what share of land rain runs off, ours against observed?

**Sea heat** (branch `sea-heat-roughness`, 412795a; questions 247–249): neutral coefficients recomputed by the coordinator and right; with the advisor. No new planet input for viscosity (beyond the owner's approval); the air formula in the code is used and the error for CO₂ and H₂ recorded.

**Dry sea air** (branch `sea-air-dryness`, da2d71a; questions 255–257: driver program yes, storm tracks "supported" only, no other Richardson numbers). **Accepted as measured. By the frozen rule both readings are undecided; the cause is not found, and the mixing at the top of the lowest layer is neither shown nor cleared.**
- *Checked by the coordinator:* reading B computed again (same file to the byte); the files' variable `wqt` is the total flux, not the resolved part (ruled before the column was compared); figure opened.
- *Corrected 2026-12-24 after a review of this log (before: "what holds with both references"):* too dry at 10 m in every region (−0.5 to −1.3 g/kg), against the ship data NOCS only; too moist at 850 hPa in every region with ERA5 beyond the error, with NCEP the same sign but inside the error in the deep tropics and southern trades. At 1000 hPa the references differ by 0.9–1.6 g/kg, which is why no verdict falls.
- *Shown beside, without weight:* in the trades the model stirs one layer about 1300–1400 m deep, passing vapour evenly through it, and nothing above 1600 m, where detailed models still have flux; no convection acts there. The rule had not foreseen "too dry below with too little flux above".
- *Disclosed by the worker:* a first run of reading A had wrong sounding units and its table was seen before the repair; the unit was settled without the model.
- Nothing follows automatically: no repair, no further run without a new order.
- **After the advisor's answer:** recorded as a limitation; candidate, not cause: a model without shallow cumulus whose mixing does that job as one deep stirred layer. No further measurement now. Humidity at 10 m and 850 hPa and temperature at 850 hPa over the ice-free sea (about 2 K too cold in the tropics, seen in the tables, not judged) go on the reading sheet of the Earth years; decided again after the longwave and sea steps.

## 2026-12-24 (26) — Sea heat: form and rule accepted; Manabe's factor measured: not the cause; new limitation: too little runoff (coordinator; branch `coord-rulings-2026-12-24`)

**Sea heat** (questions 247–249; advisor consulted, no serious objection): z₀h = 0.40 ν/u*, z₀q = 0.62 ν/u* accepted and frozen with its rule; no viscosity key. Go for building, columns, the option text in SPEC.md §9.4.2 (approved by the owner on 2026-12-24, off; the default line stays) and a prediction for the Earth year from saved air.
**It changes evaporation as much as heat:** the vapour coefficient at 10 m/s goes from 1.44 to 1.17 (× 10⁻³). It may be the largest single lever on the globe's rain on the ladder. Told to the owner. Heat per drag in storm wind (30 m/s) falls from 1.0 to 0.52: resolved storms will probably weaken, and storm counts of the frozen Earth will not carry over.
Open under 238: in light wind and unstable air Louis' function gives 25–40 % less heat than three published laws; this repair removes only part of that.

**Manabe's soil factor at the actual surface temperature** (branch `land-soil-resistance`, 86a6bbc; limits first, f7cbc97): the model is as published (Manabe 1969 evaluates potential evaporation at the actual temperature; Milly 1992 calls it the inconsistency). Upper limit 13.3 W m⁻² of the land's evaporation, but with the soil re-wetting under the saved rain 1.0 W m⁻² or 4 % of the excess: **"not"** (limit 10 %). Not recomputed by the coordinator. No key proposed.
**New known limitation of the frozen Earth:** runoff is 0.28 of land rain against 0.39 ± 0.04 (Rodell et al. 2015), too small on wet land and north of 50° N, because water leaves only from a full bucket. By arithmetic about 10 W m⁻², a third of the excess evaporation; not separable from the missing plants with these data.
**No wet bare land to judge at T42:** 142 cells with at least 80 % bare ground, one of them wet. The soil repair's verdict therefore rests on the single column; its Earth year can only show "no harm".

**Cloud-water limit** (branch `cloud-water-limit`, b670ffa, question 259): proposal E4n written blind; a second reviewer, also blind, checks it, because the coordinator knows #65's numbers. `docs/tuning.md` unchanged.

## 2026-12-24 (27) — Cloud-water limit E4n: reviewed blind, accepted with closing wording (coordinator; branch `coord-rulings-2026-12-24`)

Second reviewer, who knew no result: "adopt with changes"; all five regions' numbers came out the same with a script of their own. No limit changed; ten open choices in the reading procedure closed, three sentences corrected (among them: the half-microwave floor over rainy sea is our choice, not Elsaesser's). The coordinator knows #65's results and gave no opinion on any limit.
**Questions 259 yes, 260 yes (wide bounds over rainy sea and for ice), 261 no.** It takes effect with the frozen commit on branch `cloud-water-limit`. `docs/tuning.md` keeps the old E4; whether E4n replaces it in the tuning's score is the owner's.
Weak points, stated: the truth is assumed to lie between the two satellite products; over rainy tropical sea twice the microwave value would still pass; five regions give five chances of a false fail, so a fail by at most 15 % beyond a product is printed "narrow" and stays a fail.
**Next, for the owner, after the freeze and a check from code that both cloud schemes write the same quantities:** is #65 to be judged once more on its saved year?

**Merge order, 2026-12-24 (coordinator):** #159 (`sea-air-dryness`, head da2d71a): plan, figure, tools, an example program and one log entry; no library change, default, criterion, SPEC.md or `docs/tuning.md`; checks green, contents and reading B checked by the coordinator. Merge commit, branch kept.

## 2026-12-24 (28) — Two repairs miss a test of their own rule; the cloud-water limit is frozen (coordinator; branch `coord-rulings-2026-12-24`)

**Soil** (branch `land-soil-resistance`; worker's message, entry to follow): **NOT PASSED, "undecided".** The control D0 missed: with the soil held wet the column gives 1.87 times the lysimeters' first day (limit 0.80–1.20), so test D says nothing about the soil. D1 1.26 and D2 1.49 (0.83–1.17), D3 0.69 (0.71–1.40) missed as well, D4 met (rms 1.26 mm/day against 2.14 for today's bucket). B, C and E met; A to come. No constant changed, no second try. Ordered: a diagnosis of D0 only. Told to the owner the same hour.
**Sea heat** (branch `sea-heat-roughness`): **B6 MISSED**, 0.604 against 0.6 on its first run; the rule named no step; the present law gives the same 0.604 at the same place, and with finer steps both go to 0.50 (worker's numbers). Recorded as missed, not re-ruled afterwards; whether it counts is the owner's (question 250). The other tests so far are met, A4 to come.
**Cloud-water limit E4n frozen: 56bd08d (PR #160).** Accepted: the worker's three readings (a failed 5 % check means undecided; "narrow" only for the scored liquid; only the regular snapshots). From code, both cloud schemes write the same quantities with the same phase function, so a reading is possible.
**Fixed now, for a reading if the owner orders one:** #65: `tcm-wt-fable-cloudwater/out/q146/year`, model year 8, the window of its stored configuration (days 2556.75–2922). Beside it the control of the first verdict, `tcm-wt-maps/out/q141/year`, year 7, the window of its own configuration. Each gets its own verdict; nothing is ranked. The coordinator and the advisor know #65's earlier numbers, so the reading is blind only in its limits.

**Merge order, 2026-12-24 (coordinator):** #160 (`cloud-water-limit`, head 56bd08d): the frozen limit E4n, its tables, reading script and test; documents and tools only; `docs/tuning.md`, SPEC.md and every criterion in force unchanged; checks green, script test run again by the coordinator. Merge commit (the frozen commit must stay in the history), branch kept.

**Branches deleted on GitHub, 2026-12-24 (owner's yes; local copies kept):** 14 whose work is in main, with the commit each stood at: `cold-co2` f18196aba, `night-coupling` 911823290, `surface-heat-split` ba75e31c5, `p10-g2c` 88707f218, `detail-d2` 6c74721e6, `fable-detail-play` 4ce9bf326, `fable-detail-rain` 66463a9e4, `fable-plates-stuck` a6ef86b80, `fable-plates-suture` fa02b3bb0, `fable-storm` dbe2fa06f, `q56-coupled-viewer` 10ec2fbcb, `worktree-agent-a76f635ab53b57462` c7a6f2611, `q91-scratch` d323531bd, `review-29-33` 323f995c1. Merged branches with a pull request had been removed on GitHub earlier the same day, not by the coordinator. Kept without a pull request: `q56-view-binary`, `regress-ref-p5-freeze`, `cloud-water-146`, and four plate prototypes not in main (`fable-plates-activity`, `-cover`, `-crust`, `-rift`), whose deletion is the owner's choice.

## 2026-12-24 (29) — Owner's decisions: B6 accepted as a recorded miss; #65 read once more; plate branches kept (coordinator; branch `coord-rulings-2026-12-24`)

**What the owner decided:**
1. Yes. The narrow miss of the smoothness test B6 (0.604 against 0.600) is accepted as not blocking the sea repair, for these reasons: the present law gives the same 0.604 at the same place, so the repair did not cause it; with further halving the ratio settles at 0.50, so the formula is continuous; and the rule did not fix the step. The limit stays as written and the result stays recorded as a miss. The sea repair goes on if its remaining tests pass. The steep spot of the stability function in calm, slightly stable air is recorded as a known property of the present law.

2. Yes. #65 is judged once more on its saved year with the frozen limit E4n, with today's clouds read beside it, each with its own verdict. It is recorded as a second reading that is not blind. The first verdict "not passed" stays in the record. The result alone allows neither a merge of #65 nor a new cloud run; it goes to the owner together with the shortwave cloud effect and the net balance at the top, and the owner decides then.

3. The four plate prototype branches are kept.

**Known property of the present exchange law:** Louis' stability function is steep in calm, slightly stable air over water (sea about 0.3 K colder than the air): the largest jump of C_H falls only to 0.604 when a step of 0.033 K is halved, and to 0.50 with finer steps. Continuous, but steep. *Correction:* the coordinator had written to the owner "over slightly warmer water"; it is the other sign.
**The reading of #65,** written before it is made: script and tables of 56bd08d, runs and windows as fixed in entry (28), one call each, no other choice.
Windows in days, from the stored configurations: #65 2556.75–2922; today's clouds 2191.5–2556.75. One year each.

## 2026-12-24 (30) — Second reading of #65 with the limit E4n, not blind: UNDECIDED; today's clouds: FAIL (coordinator; branch `coord-rulings-2026-12-24`)

One call, script and tables of 56bd08d, runs and windows as written beforehand (entries 28, 29). Output: `tcm-wt-fable-cloudwater/out/cwlimit/reading/e4n_2026-12-24.txt` and `.json`. **Second reading, not blind** (the coordinator and advisor knew earlier numbers of #65); **the first verdict of #65, "not passed", stays.** Undecided is not a pass.

| g m⁻² | allowed | #65 | today's clouds |
|---|---|---|---|
| **liquid, sea with little rain (scored)** | | | |
| 40–60° N | 55.9–99.7 | 82.0 in | 47.3 fail |
| 15–40° N | 30.8–56.4 | 29.9 fail, narrow | 16.2 fail |
| 15° S–15° N | 26.6–53.1 | 41.5 in | 15.3 fail |
| 15–40° S | 36.2–69.5 | 32.0 fail | 12.9 fail |
| 40–60° S | 59.9–106.8 | 67.3 in | 45.3 fail |
| **largest s (limit 1)** | | 1.38 | 4.17 |
| liquid, rainy sea, five regions | brackets | 5 in | 1 in, 3 fail, 1 not settled |
| **ice, land and sea** | | | |
| 40–60° N | 61–149 | 44.2 between | 32.9 between |
| 15–40° N | 39–111 | 20.0 between | 13.1 fail |
| 15° S–15° N | 60–200 | 23.0 fail | 16.6 fail |
| 15–40° S | 39–107 | 17.5 fail | 11.3 fail |
| 40–60° S | 65–160 | 57.3 between | 42.5 between |

- **Why #65 is "undecided" and not "fail":** by the frozen rule the 5 % check comes first, and in three areas the 73 snapshots differ from the 6-hourly map by 5.1, 6.6 and 12.3 %. Its water varies more from day to day, so 73 snapshots are few (likely, not tested). **Without that check it would read FAIL:** four entries fail in all five variants (liquid 15–40° N narrowly and 15–40° S; ice in the tropics and 15–40° S). No other choice was tried.
- **Today's clouds hold far too little water:** liquid over the scored sea 0.26 to 0.63 of the observed centre, although their shortwave cloud effect is right. So the frozen Earth's clouds are bright enough for another reason than their water; that reason was not looked for here.
- **Both hold too little ice.**

**Beside it, from the first verdict (entry 18), as the owner asked:**

| global mean, W m⁻² | #65 | today | observed |
|---|---|---|---|
| shortwave cloud effect | −54.7 | −45.6 | −45.3 |
| net balance at the top | −1.42 | +3.05 | +1.02 |

#65 is about 9 W m⁻² too bright, untuned; in the balance it is about as far below the observed value as today's clouds are above it. **The result alone allows neither a merge nor a new run (owner). Question 262, for the owner: what follows for #65?** (a) It keeps waiting; looked at again once the longwave repair is done, since that shifts the balance the clouds must close (coordinator's proposal). (b) It is given up. (c) Work on its ice and brightness starts now, beside the repairs.

**Addition to (30), the advisor's answer (advice):** agrees with (a) for question 262 and with the reading. If #65 is ever read again, save 6-hourly snapshots for that year; the frozen rule is not changed.
**New known limitation of the frozen Earth, question 263 (candidate, cause not known):** today's clouds have the right shortwave effect with 0.26–0.63 of the observed liquid over the scored sea, so they reflect too much per unit of water, or cover too much. Droplet size, the optical-depth law and cloud cover are the candidates. The right brightness is therefore no evidence that the clouds are right, and on planets no tuning hides it. A cheap reading from saved data could separate the three (cover against observations, shortwave effect per g m⁻² of liquid, control and #65); planned when a worker is free, no run.
**For the owner, before the tuning decision and not inside it (question 264):** does E4n replace E4 in the tuning's score? By E4n the frozen Earth misses its cloud-water line by 4.17 against 1; by the old E4 it passes with 0.68.

## 2026-12-24 (31) — Soil repair: not passed ("undecided"), the reason for the missed control found (coordinator; branch `coord-rulings-2026-12-24`)

Branch `land-soil-resistance`, 98ed5c6 (plan sections 12–15, entry "(land-soil-resistance, 3)"). Verdict file read by the coordinator; judged once; the repeat after the code review gives the same D lines.
- **A, B, C1–C4, E met. D0 missed (1.87, limit 0.80–1.20), so D is undecided and the repair counts as NOT PASSED.** D1 1.26, D2 1.49, D3 0.69 missed, D4 met (1.26 mm against 2.14). Had D0 been met, D1 and D2 would have made it a fail.
- **Why D0 missed (limits first):** mainly the lysimeters: on the first day their surface gave only 0.63 of FAO-56's upper limit for wet bare soil (6.82 mm), the model held wet 1.17 of it. That side is 69 % of the gap (limit for "main" 50 %). The control asked the wrong thing; the verdict stands and the Bushland events, now seen, cannot judge again.
- **New known limitation (question 265):** at the land's default roughness of 0.1 m, wet bare soil in this weather evaporates 16.8 mm a day in the driver column, 2.5 times FAO's limit; the paper read gives bare soil 0.01–10 mm (Meier et al. 2022). In the full model the air would damp this; by how much is not measured. Nothing changed.
- **Question 254c is the owner's:** (a) key stays off, recorded as not passed, no Earth year for it (worker's and coordinator's proposal; one bare land cell of the grid is wet); (b) a new rule with other field data; (c) drop the key.

**Addition to (31), the advisor's answer and orders:** agrees: not passed, key off, no land step on the ladder. "Not passed" is partly the test's fault: with the ground at 0.63 of the potential rate no scheme could have met D0; a fair second test needs a new rule and other data, the owner's to order, not proposed now. The scheme stays on its branch, only plan, tools and records come to main (branch `soil-records`), because an option that did not pass invites use and its missed tests would sit in main.
Ordered, saved data only, no change: the bare-ground roughness (question 265; it acts on heat, drag and the day-night range of all bare land), and why today's clouds are bright enough with too little water (question 263, branch `cloud-brightness`, numbers 266–269).

## 2026-12-24 (32) — Longwave: reference accepted, rulings before the fit (coordinator; branch `coord-rulings-2026-12-24`)

Branch `lw-dry-repair`, fe1f8fe, plan sections 9 and 10; advisor consulted. Not recomputed by the coordinator; the three judges (RRTMG, LBLRTM in CIRC, six codes in RFMIP) agree with each other on the points used.
- **Reference sound.** The old gap in moist air (5–8 W m⁻² at the ground) is the vapour continuum: MT_CKD 4.3 (revision of December 2023, Mlawer et al. 2024) against the older version in RRTMG; with the older file the gap is +0.2, rms 0.7. CO₂ forcing: ours 1.31, six codes 1.37–1.42, RRTMG 1.47 (2 × CO₂, RFMIP definition). RRTMG is no judge of dry air without oxygen.
- **242b** the new form against 4.3, today's scheme against 4.1.1 in "no worse than today". The 3 W m⁻² clause is lifted, its cause being tested. **242c** the reference takes the solver's one-temperature layers; the solver's own error (OLR +1.0; up to 0.8 K/day in single layers above 50 hPa) is reported beside every verdict and is a **limitation of its own**.
- **245b, told to the owner before the fit:** the CO₂ warming in air thicker than about 1.1 bar will be **reported, not tested**, because no trustworthy reference exists there (line wings, about 0.8 W m⁻² per doubling open, limit 0.5; 67–108 of 400 columns). It follows from the rule fixed before. A published far-wing continuum is looked for first.
- **Form:** 22 terms, or 23 with a fourth, narrow class for the line centres in 630–700 cm⁻¹; chosen once between these two, by a criterion written first, on CO₂ alone in dry fit columns. 9 fitted constants (today 16), none for CO₂. Three rounds, one judging, then it ends.
- **Cost:** about × 2.7 per step at most (from records, not measured). A coupled century would need the radiation called less often: **question 243b becomes a line of its own**, on today's scheme, with a test that includes a locked planet and a fast day.
- **Go** for the reference columns, the strengths and that comparison; stop before the first fit.

## 2026-12-24 (33) — Sea heat: passed all its tests but B6; it changes evaporation, hardly heat (coordinator; branch `coord-rulings-2026-12-24`)

Branch `sea-heat-roughness`, PR #161. By its own rule ("any one fails: fail") the repair missed at B6; the coordinator told the owner within the hour, and the owner accepted that miss as not blocking (entry 29). **A4, the blind test, passed:** mean distance outside the three published laws 0.027 stable and 0.031 unstable (limit 0.10; today 0.269 and 0.233); its second clause narrowly (+0.045 of 0.05). All others met. Key off: bitwise as before. The option text is in SPEC.md §9.4.2 as the owner approved; the default line is unchanged (checked).
- **Gain only from 8 m/s up;** at 5 m/s and below in stable air the option is no nearer to the published laws, often farther. That part is Louis' function (question 249, open).
- **Prediction for the Earth year, on saved air held fixed** (written before any run): latent heat of the open sea 116.3 → 104.0 W m⁻² (−10.6 %), sensible 2.9 → 3.4; the globe's rain −7 to −8 %, probably less because the air answers. **So this repair does not cure the missing warmth over the sea for which it was ordered; it lowers evaporation and rain, which are too large.** Ships give 105.7 and 10.8 over 60° S–60° N. Told to the owner.
- Heat per drag in storm wind: 0.62 at 20, 0.53 at 30, 0.46 at 40 m/s (today 1): for the storm line.
- The scripts that run the ignored tests name B6 as a known miss instead of turning red.

**Corrections to entries 28 and 31 after the same review:** the soil rule has a "fail" clause as well; with D0 missed it reads "undecided" by the worker and the coordinator, and either way it is not passed. Standard errors of D1–D3: 0.07, 0.07, 0.10. **Open with the owner now:** 241 (ladder or single), 251 and the longwave option line (SPEC.md), 253 (lysimeter authors), 254c (soil), 262 (#65), 264 (E4n in the tuning's score).

## 2026-12-24 (34) — Owner's decisions: the ladder starts with the sea; the longwave option goes into SPEC.md; soil closed; #65 waits (coordinator; branch `coord-rulings-2026-12-24`)

**What the owner decided:**
Yes to all four, with these additions:

1. Ladder: yes. It does not wait for the heat-radiation formula; the sea year runs now against the frozen Earth, and the rule stays that each step is compared with the step before it. That the order of the steps changed, and why, is recorded.

2. Heat-radiation formula in the project plan as an option, switched off: yes. Its stated limits go into the same text: the vapour description it was fitted to, no oxygen absorption, CO2 warming above about 1.1 bar reported but not tested, and its cost per step once measured on a quiet machine.

3. Wet land: yes, off, recorded as not passed, no Earth year. The record says that the control test could not have been met by any scheme. The scheme's code stays on its branch; only the plan with its results, the measurement tool and the diagnosis are merged. The bare-ground roughness goes on the list of limitations with its own question number, and the cheap reading is done.

4. #65 waits until the heat-radiation repair is finished: yes.

Also: the missing heat from the sea in light winds stays open as its own item, and when the sea year is in the owner is told how the real drop in rain compares with the predicted 7 to 8 %.

- **Closed:** 241 (a ladder), 251 (no option line for the soil in SPEC.md; the scheme does not come to main), 254c (a), 262 (a). **243** may be built: the option line for SPEC.md §9.4.1 with the four stated limits is approved.
- **Order of the steps changed:** sea first, then heat radiation, then the rain forms; before: radiation, sea, land, rain. Reason: the sea option is ready, the radiation is not fitted yet, and the owner does not want the ladder to wait. The land step is dropped because the soil repair did not pass. Order, runs and reading sheet: [earth-ladder.md](plans/earth-ladder.md), written before the first run.
- **Soil, on the control test:** no scheme that lets wet ground evaporate at the potential rate could have met D0, because the lysimeters' surface was at 0.63 of that rate on the first day.
- **Question 249, open as its own item:** the missing heat from the sea in light wind and unstable air. Today's law gives 25–40 % less than three published laws at 2–3 m/s, mostly from Louis' function; the sea option removes only part of it.
- **Question 265:** the roughness of bare ground, limitation; reading under way.

## 2026-12-24 (35) — Why today's clouds are bright with little water: measured, corrected picture (coordinator; branch `coord-rulings-2026-12-24`)

Branch `cloud-brightness`, 8ad72d4, PR #162, question 263, limits first (ff647d0). Output files read by the coordinator, not recomputed.
- **Not the cause:** cloud cover (it is too small, so it works the other way) and the optical-depth law. The water the radiation sees is the water written out. **Undecided:** droplet size (fixed 10 µm, seen 12.2–14.5). **The largest share is a remainder that is not understood;** probably much of it comes from setting microwave water against other satellites' light (seen after the result, no weight).
- **Correction to entry 30 and question 263: "the right brightness" holds for the global mean only.** Shortwave cloud effect, model / CERES: 40–60° N −62.1 / −62.0, 40–60° S −69.2 / −68.6, but 15–40° S −28.0 / −47.7 (about 41 % too weak), 15–40° N −37.2 / −47.8, rainy tropics −55.9 / −47.0 (too strong). Regions balance each other. **Question 266, ruled yes:** the limitation is recorded in these words, with the fixed droplet radius named; no model change.
- #65's clouds have about twice the optical depth the satellites see where they hold water; 10–17 % of their cover in the tropics and subtropics holds none. For the time after the longwave repair.
- Question 243b (radiation less often) has its own worker now: branch `radiation-interval`, questions 270–274, plan and test only.

## 2026-12-24 (36) — Bare ground's roughness read; the model departs from its plan on snow-covered land (coordinator; branch `coord-rulings-2026-12-24`)

**Records of the soil line:** PR #163 (`soil-records`, 2b05f20), documents and tools only. The worker's review found that the site's weather file for 2011 has sunlight that does not follow the lysimeters' own (correlation 0.14; 1.00 in 2016 and 2019). It touches the longwave input of 4 of 11 wettings; verdict and diagnosis stand (without 2011: D0 1.74, D1 1.39, D2 1.54, D3 0.87).
**Question 265 (limits first, no value proposed):** every land cell carries 0.1 m for wind and 0.01 m for heat; 14 % of the land is bare or sparse. With 10 mm instead, three desert cells would give less heat: −5.7 W m⁻² on the land mean with everything held, −2.4 if the skin answers (limit 1.4): **relevant, and of the unhelpful sign**, since land already gives too little. Day-night range +0.13 K: not relevant in this estimate. Hills speak for a large value for wind, not for heat.
**Found beside it, checked by the coordinator in the code (question 275): SPEC.md §9.4.2 asks for 1e-3 m on snow; `surface_flux.rs` gives it to sea ice only, and snow-covered land keeps 0.1 m.** `docs/tuning.md` names the knob "sea-ice and snow roughness" too. It concerns Siberia, Canada, Greenland and Antarctica in every Earth run. Whether it was ever decided, and how much it matters for the heat the northern land takes out of the air (−21 W m⁻²) and for warm nights, is being read from saved data. **Nothing is repaired: a repair changes the frozen Earth and is the owner's.** Told to the owner the same hour. The ladder's sea step is not touched by it: both runs carry it alike.

**Merge order (2026-12-24):** #161 (head fa94186; the SPEC.md option text and the B6 miss are the owner's decisions of the same day; the two scripts name B6 and fail only if it gets worse than 0.605, read by the coordinator), then #162 (8ad72d4, documents and a tool). #163 waits for its checks.

## 2026-12-24 (37) — Radiation less often: plan in, the build waits for the advisor; snow split by surface (coordinator; branch `coord-rulings-2026-12-24`)

- **Question 243b:** plan and pass rule on branch `radiation-interval`, 11da344; no code, no run. Nobody uses today's key `interval`; it was never run in 3-D. Main faults by the plan: the sun's slant is that of the start of the interval, the air does not feel the ground's changed emission, the interval is in Earth hours. **Questions 270–272 wait for the advisor** (a new scheme). 273 (leave out the second, cloud-free solve): not decided, only noted for long coupled runs. **274, ruled:** the longwave plan names both base steps.
- **Correction of the cost told to the owner:** "up to 2.7 times" started from a step of 49 ms, before the costly shortwave. Against today's step (about 78 ms, estimate) it is **about 1.6 to 2.1 times**. Not measured; the measurement on a quiet machine is owed.
- **Recorded fault, single-column model only:** `is_call` (`radiation/held.rs:65`) looks back half a step, which is right for the 3-D leapfrog only; with an interval that is no multiple of the step the column misses calls. Reported by the worker; the line read by the coordinator, the effect not run. To be repaired with the build.
- **Question 275, advisor heard:** no reason to hold the sea run. The reading is split into ice sheets, open snow on low land, and snow on forest, because 1 mm is wrong under trees. If it proves relevant, a step of its own on the ladder, off by default; its place is the owner's.

**Added the same day, after the advisor read the plan in full:** questions 270–272, ruled: build and columns go ahead, off by default, no 3-D run yet. Changes to the plan, before any code: shares per absorption term; the exact Planck difference for the ground; N = 1 and "key absent" bitwise as today; a spectral row for false oscillations at the periods N dt and 2 N dt (ratio at most 1.5), because the first rows would have averaged them out; **energy, global fluxes, both oscillation rows, land's daily maximum and minimum and the locked world's terminator and day/night rows must be judgeable for a pass**; all columns, the locked world and one Earth are repeated if the new longwave comes. The SPEC.md line is the owner's, after a pass. `cre_split` stays on in every step of the ladder. #161 is merged (847eb37).

## 2026-12-24 (38) — The sea year starts (ladder step 1) (coordinator; branch `coord-rulings-2026-12-24`)

Go given after checking case, checksums, start script and code identity with main; the bitwise test with the key off is the worker's report. Sheet completed before the start ([earth-ladder.md](plans/earth-ladder.md), section 2). Folder `tcm-wt-maps/out/ladder/sea/years`, 4 threads, one run, limit raised from 9 h to 14 h before the start because the smoke test on a busy machine pointed to 7.8 h. The other lines together stay at 10 threads or fewer.

**Merged (2026-12-24):** #161 as 847eb37, #162 as 8274383. #163 conflicts in this file since then; its worker takes main in. The sea year runs since shortly after 11:05.

## 2026-12-24 (39) — Snow on land: a gap in the code since P2, minor for the known errors, large on the ice sheets (coordinator; branch `coord-rulings-2026-12-24`)

Branch `snow-roughness`, ba2b6b1, PR #165; saved data only, limits committed first (ea438ac). Order of commits checked by the coordinator, numbers not recomputed.
- **A gap, not a decision:** land got its snow in P2 (2026-11-16) without the 1 mm of SPEC.md §9.4.2; no record of a choice.
- **At most 7 % of the heat missing north of 50° N, 5 % of the warm nights, 0.3 % of the missing day-night range** if ice sheets and open snow were smooth and forest unchanged; 15, 6 and 0.6 % with all snow smooth. All "minor" (limit 20 %), all in the right direction.
- **Ice sheets:** +15 to +18 W m⁻² of heat left in the air and a surface colder by 3 to 4 K, with the air held; no reference read there, so whether that is better is not known.
- **Open with the owner, not urgent:** (a) leave it, recorded as a known departure from the plan; (b) ice sheets and open snow smooth, as an option off by default and a later step of its own, recommended by the worker; (c) all snow smooth, advised against, wrong under trees.
- The sheet's second closure check for the fluxes was written after the first numbers; stated in the plan.

**Sheet of the ladder, corrected before year 8 existed** (run at day 2280 at 11:39): r > 1.25 now has its own words, and step 2 runs over years 7 to 9 so that step 3 has its control. Both were found by a review of this branch.

**Merge order:** #163 (head 04beb45), then #165 (ba2b6b1, contains #163); documents and tools only, checks green. #164 conflicts; its worker takes main in later.

## 2026-12-24 (40) — Radiation every 4th step fails, every 2nd undecided; the sea column rains in bursts counted in steps (coordinator; branch `coord-rulings-2026-12-24`)

Branch `radiation-interval-build`, 3d461fc, off by default; reading rule committed before the columns ran (8a4567a). Failing rows read by the coordinator in `out/radint/columns.txt`; bitwise tests are the worker's report.
- **Every 4th step (one hour on Earth): FAILED, closed.** Clouds held for an hour: net sunlight −1.86 W m⁻² (limit 1.5), ground up to 2.7 K off under clouds that change every 1.5 h (limit 0.5), rain power at the call periods 4.1 times (limit 1.5). Clear air passes everywhere.
- **Every 2nd step (30 min): UNDECIDED.** No row fails; the row for false oscillations, which must be judgeable, cannot be judged. No 3-D run. **Question 277:** waits for the timing on a quiet machine and the advisor, then to the owner.
- **So the gain told to the owner (every fourth step, faster than today even with the new longwave) is not available.**
- **Question 278, found by this test, a property of today's model:** over sea the single column rains in single-step bursts of about 52 mm/day every 14 steps, whatever the step: 3.5 h at 15 min, 1.8 h at 7.5 min; outgoing longwave differs by 2 W m⁻² between them. Whether the 3-D tropics do the same is not known. A reading is ordered, no repair. All steps of the ladder use the same step length.

**Advisor on both (same day):** N = 2: no 3-D now; its gain is to be judged with the new longwave as well. The bursts are to be treated as numerical until shown otherwise. **If 3-D shows them, two readings hold for a step of 15 min only:** the absolute rain rows of the ladder, the convective share above all, and the verdicts on the two rain forms, the earlier "main cause" included, because rain in short bursts evaporates differently from steady rain. In that case the sheet gets, before step 3 runs, one more reading of the rain form at 7.5 min as information. The sea step is hardly touched.

## 2026-12-24 (41) — CO₂ warming in thick air can be judged after all (coordinator; branch `coord-rulings-2026-12-24`)

The longwave worker found that MT_CKD has a published CO₂ continuum for the far line wings, which our line-by-line reference lacked, and added it with pedestal and line coupling. At 1 bar the reference's warming now agrees better with the six RFMIP codes (2 × CO₂ −0.04 W m⁻², was −0.09; 4 × CO₂ −0.18, was −0.37). At 3 bar the estimated error falls from 0.8 to about 0.35 W m⁻² per doubling (worst column 0.6; scaled from 1 bar, no independent check). Numbers as reported, not recomputed.
- **Question 245b, ruled anew before any fit:** the rule fixed first applies, 0.35 is below 0.5, **so the columns up to 3 bar are judged.** That is the owner's original rule, and the stricter side. Results are shown apart for air up to and above 1.1 bar.
- **For the owner, before the option enters SPEC.md:** the ordered sentence "reported but not tested" would no longer be true; proposed: "tested up to 3 bar against our own reference only; above about 1.1 bar no independent check exists". The ordered sentence stands in the draft until the owner says otherwise.

## 2026-12-24 (42) — Early warning on the longwave repair: too few CO₂ strengths (coordinator; branch `coord-rulings-2026-12-24`)

**Not judged, nothing fitted.** On 60 dry `fit` columns with CO₂ alone (`docs/plans/lw-dry-repair.md`, 10.8, branch `lw-dry-repair`, 12cf403; tables read by the coordinator, not recomputed) the new form, variant B with 23 terms, warms by 0.55 W m⁻² per doubling too much at the tropopause (the owner's limit 0.5), by 1.03 in the ten columns most like a dry Earth (today's scheme is 7.6 too high on Earth columns); at the top +0.17. Cooling above 50 hPa: 1.06 K/day rms (limit 0.5), mostly above 5 hPa in warm air. Cause: two to four strengths per interval are too few; at 3 bar something else as well, not found. No CO₂ constant is fitted, so a fit cannot mend it.
- **Ruled: the owner's rule does not move, and the form is not fitted as it is.** Whether the recipe for the strengths changes, once and by a criterion written first, or the form stops: after the advisor's answer. `held` and `earth` stay unlooked at.
- Told to the owner the same hour. Merged: #163 (2560bb1), #165 (fe06d51).

**Ruling after the advisor's answer (same day):** the recipe for the CO₂ strengths is changed **once**. *This departs from the plan* (10.1 allowed only the one comparison before round 1): it is a second choice of recipe, made after errors were seen on `fit` columns; `held` and `earth` stay unlooked at, so the judging stays blind.
- Candidates fixed: classes equally spaced in the logarithm of the absorption, factor 16, 8 or 4; nothing fitted to fluxes. The cause at 3 bar is looked for first. Limit of terms 24 → 36 (the plan's own, not the owner's), roughly 1.9 to 2.9 times today's step at 36, an estimate.
- **A gate before any fit,** on dry `fit` columns: forcing at the tropopause within 0.3 in the mean, 0.4 in each pressure group, 0.5 in the ten Earth-like columns; at the top within 0.3; rms within 0.7; cooling above 50 hPa within 0.5 K/day rms, in the Earth-like and in all columns. The smallest number of terms that meets it is taken. None: the form stops and the owner is asked. **The owner's rule is unchanged.**

## 2026-12-24 (43) — Longwave repair: the gate before the fit is MISSED; CO₂ warming solved, cooling above 5 hPa not (coordinator; branch `coord-rulings-2026-12-24`)

Branch `lw-dry-repair`, 59f8458, plan 10.9 and 10.10; gate and candidates committed before the strengths (6d56899), strengths before the gate was read (5ab0e13). Tables read, not recomputed. **Nothing fitted; the owner's own rule not judged; `held` and `earth` unlooked at.**
- **CO₂ warming: all limits met,** already with 30 terms: tropopause −0.10 W m⁻² per doubling in the mean (gate 0.3), Earth-like −0.07, 3 bar −0.35. The earlier error at 3 bar was the path in the strength rule, not the continuum.
- **Cooling above 50 hPa: missed by every candidate.** rms in the Earth-like columns 0.67 (30 terms), 0.58 (36) K/day, limit 0.5; mean above 5 hPa about −1.0, limit 0.5. The other heights are met. Cause: wavenumbers that absorb alike at 100 hPa no longer do so above 5 hPa.
- *Where it sits:* on the gate Earth only the top layer (2.4 hPa); at 0.3 bar three layers; at 3 bar none.
- **Question 243c, with the owner (told the same hour):** (1) stop this form; (2) accept a stated miss above 5 hPa, which changes the owner's rule; (3) one more recipe, a third choice after seeing errors. The advisor has been asked first; the recommendation follows.

**Advisor's answer on 243c; put to the owner, nothing ordered:** recommended is (3), as the last try, with the standard cure of this family of schemes (correlated-k; sources named from memory, to be opened first): the classes keep their share of the interval, but their strengths are computed from the spectrum sorted anew at each pressure and temperature and kept in a small table. No new terms, nothing fitted. *It departs from the plan's "no tables in pressure and temperature".* Conditions: r = 16 and 8 only, the same gate with every row and unchanged numbers, `held` and `earth` unopened, a miss ends the changes for good, and the verdict's first lines say that the recipe was chosen in three steps after seeing errors on `fit` columns. If it misses: (1) or (2) to the owner. The error at the top is worth well under 1 W m⁻² for the climate below (estimate), against 7.6 of today's excess in CO₂ warming; it matters for thin atmospheres and for the top layers themselves.

## 2026-12-24 (44) — Rain bursts: cause found in the column, in 3-D for convective rain only; mean rain against the step undecided (coordinator; branch `coord-rulings-2026-12-24`)

Branch `rain-bursts`, 74e80dc, question 278; method and limits first (a3be491). Numbers as reported, not recomputed.
- **Cause in the column:** the on/off humidity trigger of the convection (both layers near the ground above 85 %). One step of convection dries them below it, then they refill. Nothing counts steps. Whether the trigger is the cause in 3-D as well was not tested.
- **3-D gate Earth, tropical sea, 15 January days:** 89 % of the convective rain falls in events of at most two steps, about 9.1 h apart at 15 min and 4.7 h at 7.5 min. **But convection makes only 11 % of the rain there;** the rest falls in long events.
- **Mean rain at 7.5 against 15 min: −0.39 ± 0.35 mm/day (about −9 %), limit 0.22: undecided.** Cloud cover and outgoing longwave undecided; convective share no dependence.
- **Ruled:** one longer pair of runs, final, judged on its new days only, limits unchanged. The limitation is entered now. No repair of the trigger proposed.
- *Until then:* absolute rain rows, the convective share, the verdicts on the rain forms and the cloud tuning hold for a step of 15 min. Differences between steps of the ladder stay valid. Comparisons across different steps (Merlis and Schneider T42 at 10 and 15 min; T21 at 20 against T42 at 15 min) are the most exposed.

## 2026-12-24 (45) — Scoring tools reviewed only during the runs; one small error found before the sea year is read (coordinator; branch `coord-rulings-2026-12-24`)

The owner asked whether code reviews came before the runs. **The model code of the sea option was reviewed before; the scoring tools of the sea year and of the rain bursts were not. That was the coordinator's omission.** A separate reviewer has now read both, without opening any result.
- **`ladder_sheet.py`: the control lost its first half day in the "every step" rows** (rain 3.3947 instead of 3.3989 mm/day; r of the rain 0.015 too low), and the net heat into the sea was not split into shortwave and longwave as the plan asks. Both are repaired and committed before anybody reads year 8. Limits, bounds and predictions stay unchanged. No other fault found.
- **Rain bursts, long pair: the tool computes what the rule says.** Its error will probably be too large for a clear answer (estimates of 2e: 0.17 to 0.34 mm/day against a limit of about 0.22). The rule is not changed.
- *For the reading:* the sea prediction itself may be off by about 1 W m⁻² (0.1 in r), because the offline law gives less latent heat than the model.
- **Rule from now on:** tools that score a run are reviewed before the run starts, like model code.

## 2026-12-24 (46) — Owner's decisions: a last attempt at the heat radiation, the CO₂ sentence, smooth open snow as an option (coordinator; branch `coord-rulings-2026-12-24`)

**What the owner decided:**
Yes to all three, snow (b). For the record:

1. Heat radiation: yes, one last attempt with the table of class strengths. Conditions: the recipe is written down before it runs; the same check and limits, every row passed again, the CO2 warming rows included; only the practice columns are used; there is no fourth attempt. If it misses, both remaining options go to the owner with the numbers of all three attempts. The final verdict says in its first lines that the recipe was chosen in three steps after seeing errors on the practice columns.

2. The CO2 sentence: yes, as proposed.

3. Snow: (b), ice sheets and open snow only, as an option switched off, with its own Earth year after the heat radiation and rain steps. Snow under forest stays as it is and is recorded as such.

- **243c: (3), ordered** on those conditions; "practice columns" are the dry `fit` columns, "the same check" the gate of plan 10.9. It departs from the plan's "no tables in pressure and temperature"; the owner knows.
- **245b, the sentence for SPEC.md §9.4.1:** "CO₂ warming tested up to 3 bar against our own reference only; above about 1.1 bar no independent check exists." It replaces "above about 1.1 bar reported but not tested" in the draft. The other limits ordered in entry (34) stay.
- **275: (b).** First a plan with its pass rule, then the option, off by default. The ladder gets a step 4: open snow and ice sheets smooth, after 3a and 3b.
- **Known limitation:** snow under forest keeps the land's roughness (0.1 m), against the words of SPEC.md §9.4.2, because 1 mm would be wrong under trees (owner, 2026-12-24).

**Snow option, plan in (branch `snow-smooth-option`, 12e866d; nothing built):** 1 mm for wind, 0.1 mm for heat on the snow-covered part of ground without trees; trees from the vegetation scheme, else from an optional map, else none. Questions 279–283 wait for the advisor. **Warning from a measurement, told to the owner:** at Summit, Greenland, about 20 W m⁻² are drawn from the air with the sun down (Miller et al. 2017, as reported by the worker); the gate year gives 24, the option would take away about half. There it may lead away from the measurement. The ladder's sheet needs rows for the ice sheets before step 4 starts.

**Rulings 279–283 after the advisor's answer (same day):** as proposed by the worker; mixing by logarithms is recorded as a convention with a known bias. The build may start, off by default, with a reading of the wind at which snow comes loose from the air, and one of Summit and South Pole in the dark, both without a verdict. **Advisor on Summit:** the roughness of open snow is a measured quantity and 100 mm is wrong by two orders; today's value may make up by accident for heat transport in very stable air that the model lacks. **So the option may make the fit at polar stations worse; that would be reported as such** (told to the owner). Its Earth year stays after the radiation step, which itself cools these surfaces. `ladder_sheet.py` was repaired in 0281e4b before year 8 was read; the repair is being reviewed.

## 2026-12-24 (47) — Longwave repair: the last recipe MEETS the gate with 36 terms; go for the vapour fit (coordinator; branch `coord-rulings-2026-12-24`)

**Recipe chosen in three steps after seeing errors on the practice (`fit`) columns.** Branch `lw-dry-repair`, a47b8d4, plan 10.11 and 10.12; recipe, reviewed tool and strengths were committed before the gate was read once (order checked by the coordinator; numbers not recomputed). Class strengths from the spectrum sorted anew at each pressure and temperature, kept in a table of 45 kB.
- **All rows met with 36 terms:** CO₂ warming per doubling at the tropopause −0.15 W m⁻² (limit 0.3), 3 bar −0.28 (0.4), top −0.11 (0.3); cooling above 50 hPa rms 0.37 K/day over all columns (0.5), above 5 hPa −0.42 in the mean (0.5). 30 terms missed three rows narrowly and were not taken.
- **Not yet a pass of the owner's rule:** vapour and its overlap with CO₂ are not in it; the flux to the ground in dry air is 1.2 W m⁻² too small in the mean, which part 1 will judge.
- **Cost, estimate:** 2.0 to 2.9 times today's step. **Limit of the table:** CO₂ as a trace gas in N₂ or air; another background gas needs a new table.
- **Ruled: go** for the 9 vapour constants, at most 3 rounds on `fit` columns, fit and judging tools reviewed first; stop before the one judging. Two judged columns of 101 so far have an estimated reference error above 0.5 (above 1.1 bar).

## 2026-12-24 (48) — Vapour fit done in three rounds; the high cooling would probably be missed where the high air is wet (coordinator; branch `coord-rulings-2026-12-24`)

Branch `lw-dry-repair`, 8469c62, plan 10.13 and 10.14; settings of each round committed before it, tools reviewed before round 1. Practice (`fit`) columns only; tables read, not recomputed. **`held` and `earth` not compared; nothing judged.**
- **Round 3 is the best.** In moist air the outgoing longwave is off by 2.2 W m⁻² rms (today 8.8), the flux to the ground by 5.0 (today 10.6). The CO₂ warming holds with vapour present: +0.24 per doubling at the tropopause. Parts 1 to 3 of the owner's rule would probably be met.
- **Cooling above 50 hPa: 3.1 K/day rms in moist practice columns, limit 0.5.** It is not CO₂: vapour has one strength per interval, and the strong line centres that cool thin air are missing. It is bad only where the high air is wet: 0.51 at 3–8 mg/kg (today 1.43), 4.74 above 120 (today 8.64). All 160 Earth columns have at most 2 mg/kg there.
- **Expected in the judging: about 0.8 against 0.5, so part 4 would probably be missed,** because of the 9 to 31 wettest generic columns. Written down before the judging.
- **Question 243d, for the owner after the advisor's answer:** (1) judge now and record the probable miss; (2) give vapour computed strengths for the line centres as well, with a gate of its own, more cost and new rounds: beyond the plan's three rounds; (3) a stated range with little vapour up high, which weakens part 4. Told to the owner the same hour.

**Advisor's answer on 243d; put to the owner, nothing ordered.** *Path A:* judge now, part 4 probably missed, the form "not passed"; the owner then says whether it may be offered with a stated range and take the ladder's radiation step. *Path B, recommended by advisor and coordinator:* one bounded change before the judging: one more class per interval for the strongest vapour lines, computed and tabulated by the rule used for CO₂, only in intervals without CO₂ classes; at most 44 terms in all (2.2 to 3.4 times today's step, estimate); its gate written first (the part 4 rows by the vapour groups below, all earlier gate rows, parts 1 to 3 on `fit`); at most two fit rounds; a missed gate means path A at once. *It is a further change of form after errors were seen, beyond the plan's three rounds and so only on the owner's word.*
- **Vapour groups for part 4, fixed now, before `held` is opened** (largest vapour above 50 hPa): up to 8, 8 to 120, above 120 mg/kg. Only the vapour amounts of `held` have been looked at.
- **"Dry, down, mean" cannot be judged:** limit 3 W m⁻², error of the reference 5. By the plan's own rule it counts neither for nor against and is named, with its value. The rms rows of the same columns are judged.

## 2026-12-24 (49) — Sea year read: rain −3.5 %, not −7 to −8 %; smooth open snow NOT PASSED by its own rule (coordinator; branch `coord-rulings-2026-12-24`)

**Earth ladder, step 1 (sea).** Run ended 16:06, exit 0; sheet as it came out: `docs/plans/earth-ladder-step1-sheet.md`, branch `ladder-sea`, 38f3efa (#166). Section 3 A all met. Rain and top balance recounted by the coordinator from the cumulative columns of both `diagnostics.csv`: 3.400 → 3.281 mm/day, 2.65 → 3.35 W m⁻²; agrees.

| year 8 of step 1 minus step 0 | change | predicted | r | reading |
|---|---|---|---|---|
| rain, globe, mm/day | −0.118 (−3.5 %) | −0.28 | 0.42 | the air makes up part of it |
| latent heat, open sea, W m⁻² | −4.6 | −12.3 | 0.38 | the same (range not known) |
| net heat into the open sea, W m⁻² | +0.9 | +11.8 | 0.08 | the air makes up most of it (range not known) |

- **Why:** the law alone takes off 12.6 W m⁻² of latent heat; drier air gives back 6.3, wind 1.4, temperature 0.5. Net heat by part, down: latent +4.6, sensible −2.4, longwave −2.3, sunlight +0.9.
- **Away from the observations:** net balance at the top 2.66 → 3.36 W m⁻² (CERES 1.02, marginal), 850 hPa colder by 0.24 K, low cloud −0.009. **Toward:** rain (now 22 % above GPCP, before 26 %), sensible and latent heat over the sea in every band, humidity at 850 hPa.
- One year, sea surface held. The expectation "r between 0.25 and 0.75" held for rain and latent heat, not for the net heat, which came out far smaller. Whether the option is switched on is the owner's decision.

**Smooth open snow (question 275 b):** branch `snow-smooth-option`, 40a8091. **Not passed:** C1 misses (skin up to 0.78 K below the written floor, limit 0.5; 8 of 15 runs; today's 100 mm misses too, 9 of 15, up to 1.14 K), and the mixed-cell part of B2 (water 6e-6 K, ice −0.019 K). C4 undecided in 2 of 15. The rest that was run passes. Told to the owner the same hour.
- **The rule is not reworded:** that is the owner's alone; the advisor was asked first. Ordered meanwhile: `scripts/regress`, the forest maps, a trial of the prediction tool, and the shortfall below the full floor for all 15 runs. No Earth year.

**Advisor's reading, about 16:33 (its file is stamped 17:00; advice, not a ruling).**
- *Snow:* let both misses stand; C1 with the reason beside it (two real fluxes left out, today's roughness misses more often, one steady state at every wind in the reading made before the rule). B2: offer the owner "same roughness and same exchange coefficient at given air", marked as reworded after the result. No reason against the Earth year. Goes to the owner when the worker's last numbers are in.
- *Sea:* the advisor's earlier concern (about 12 W m⁻² staying in the sea) is largely gone, by the measured +0.9; its own correction. Reading of step 1, marked as such: the year removes about a sixth of the rain excess; the air's heat budget decides the rain, and sensible heat into the air is 8 against 24 W m⁻² observed; about 8 of the missing 16 lie over land, where evaporation takes 0.735 of the heat against 0.445 observed. So the larger lever is the land's evaporation (plants), not the sea.
- **Standing step from now on (coordinator):** every row of a pass rule is run once on the unchanged model before the rule is frozen. A row the unchanged model fails is mended then, not after the result. Reason: B6, the soil's D0 and C1 here were all missed through the test.
- **Question 284, ordered as a reading only:** open sea 60–40° S, sensible heat −11.9 W m⁻² against +9.0 (NOCS), latent 77 against 47: the largest disagreement on the sheet. How do air and sea temperature, humidity and wind there compare with a reanalysis, and how good is NOCS there? No repair.

**Merge order, 16:35:** #166 at 38f3efa (sheet, script, case file, documents; checks green; nothing reserved to the owner).

## 2026-12-24 (50) — Evening: merges, machine stopped 16:44 to 19:10 (coordinator; branch `coord-rulings-2026-12-24b`)

- #166 merged (61631b0), main's checks passed. #167 (entries 24 to 49 and the ladder plan, documents only) ordered at 0d81688 and **withdrawn within minutes:** my merge had left the open-questions heading twice. Repaired in c74982d; ordered again when its checks are green.
- The machine stood still 16:44–19:10; no program was cut. The reference columns of the longwave judging are complete (`held` 336 of 336, `earth` 160); not compared with the fit. The last rain-burst pair ended at 19:13.
- **Rain bursts, last pair (question 278; branch `rain-bursts`, 0c6a18c; numbers compared with the tool's own table):** 65 new days per run, tropical sea, 7.5 against 15 min. **Rain +0.01 ± 0.37 mm/day (limit 0.20): undecided, final;** the 9 % less of the first 15 days did not come back. **Outgoing longwave +3.9 ± 1.8 W m⁻² (limit 1): depends on the step,** in both pairs; why is not known (shortwave, clear sky, cloud water not saved).
  - Ruled: limitations 8 and 9 accepted. The balance at the top is to be read at both steps **before any new Earth tuning;** time and form to be fixed, no run ordered, advisor asked. Whether the rain forms (step 3) are read at 7.5 min too stayed open here; ruled in entry (51): no. Differences between ladder steps stay valid, all use 15 min.
  - The timing of N = 2 (question 277) is prepared, not started: the machine is not quiet.
- **Question 285, ordered 19:25 after the advisor's answer: does the physics converge as the time step shrinks?** First in the column: 15, 7.5, 3.75, 1.875 min; dynamics and physics apart; each scheme alone called twice; a list of what is written per step instead of per second. Plan and limits before the numbers. No repair. For the 3-D balance at the top only a design. Then to the owner, with the cause.
  - The match of the outgoing longwave with CERES (240.5 against 240.4 W m⁻²) is a match at 15 min.
  - Other planets run at other steps, most T21 cases at 20 min, a few at 5 to 10 min (corrected; before: "at 5 to 10 min"): the model used there is not quite the one tuned on Earth at 15 min. To be put to the owner with the series.
- #167 merged (41511f1). **Merge order, about 19:40:** #168 at 37feea6 (rain bursts), then #164 at 6f3a47d (radiation interval, documents); green, nothing reserved to the owner.
- The timing of N = 2 needs about 2 h 45 min on a quiet machine on mains power (`radiation-interval-build`, 1056719); not started.
- **Smooth open snow, the rest (branch `snow-smooth-option`, 942f2da):** `scripts/regress` with the key absent bitwise in all six T21 cases, so B1 is met. In all 15 cold-night runs evaporation and heat given to the air make up the whole shortfall; that is so by construction and shows the cause, not that the exchange is right. Tree maps made, not committed. The prediction tool works.
  - Correction for the ladder's sheet: cells with forest change a little (trial on the gate year +1.9 W m⁻²), through their 23 % of ground without trees; "forest: 0" was wrong. The ice-sheet rows go into the ladder plan before step 4.
- **Question 286, for the owner (put to them this evening):** (1) C1 stands as missed with its cause beside it; may the option still take its Earth year (step 4) as "not passed"? (2) B2: may "bitwise beside snowy land" become "same roughness and same exchange coefficient at given air; bitwise where no open snowy land is in the cell", marked as reworded after the result? *Recommended by advisor and coordinator: yes to both.* Not urgent: step 4 comes after radiation and rain.

## 2026-12-24 (51) — The time step in the column; warm air over the Southern Ocean (coordinator; branch `coord-rulings-2026-12-24b`)

#167, #168, #164 merged, main's checks passed after each (2b2aaf8).

**Question 285, column series (branch `time-step-convergence`, db4d571): accepted.** The globe's "15 min" is 30 min for the physics (leapfrog). Showers go per step in every convecting column. Without clouds 15 against 7.5 min changes the radiation by less than 1 W m⁻²; with clouds not proven (slab column: longwave +4.7 ± 1.4, net −1.9 ± 1.1 W m⁻² at 7.5 min). Cause: the step of the physics, no single scheme.
- **Question 287, new:** convective cloud is made from the rain of the single step (`physics/clouds/mod.rs`, `convective`), so it exists only in the 6–8 % of steps with convection, at every step length. In one column an averaged rain changes sunlight by −98 W m⁻²; the globe is not measured. A reading only, no repair.
- The 3-D year at 7.5 min (5.5–7 h) is designed, **not ordered;** the advisor is asked first. The timing of N = 2 was ordered about 20:10 on the quiet machine.

**Question 284 (branch `southern-ocean-air`, 8bd784f, #169): accepted.** Open sea 60–40° S: the missing sensible heat is the model's error (NOCS, ERA5 and a moored buoy agree: about +9; model −18.4, with the sea repair −11.7 W m⁻²). About three quarters come from air 1.0 K too warm at 2 m; above 1.5 km the air is 2–4 K too cold. Too deep mixing is a candidate, not shown.
- **Question 288, new:** the model's mean surface pressure is 975 hPa, ERA5's 986 (air mass recounted by the coordinator: 5.069e18 kg). SPEC.md calls the key "global-mean dry surface pressure", set to 1000 hPa. Slip, limitation or intended: being read.

**Rulings, 20:11, after the advisor's answer.**
- **The 3-D year at 7.5 min is ordered** as designed (30 + 365 days, 5.5–7 h, after the timing), limits frozen, with three outputs more: how often convection and its cloud are there; the radiation without the convective cloud; and with that cloud made from the 2 h mean of the rain (instantaneous, a sketch). State unchanged, off by default.
- **Rain forms are not read again at 7.5 min:** the rate while it showers is the same at half the step (3-D: 63 against 61 mm/day; the amount of convective rain is a third less). Instead a condition is written into section 5 of the ladder plan.
- **Question 289, a reading of code, papers and records:** how the convection switches off, whether the published scheme does the same, and whether recorded limitations (no shallow cumulus, BOMEX, sea air dry below and moist at 850 hPa) could share that origin. The advisor's hypothesis, not a finding.
- For the owner: a limitation now; whether it becomes a fourth repair is put to them after the year.
- **Question 284, follow-ups (cc1140e):** the "−4.7 W m⁻² left at the top" is frictional heating, no heat is lost; the heat carried down through 900 hPa is 49 to 54 W m⁻² instead of "about 54". `u` is written from ladder step 2 on. A reading of the old T21 runs with a smaller critical Richardson number is planned, not started: can shallower mixing cool the lowest air there?
- **Question 288, answered (cc1140e; formula seen in `primitive/setup.rs`):** 1000 hPa is put at height zero, the mountains take 25 hPa away. The formula is intended, SPEC.md's description ("global-mean dry") is wrong. **For the owner, not urgent:** correct the description (*recommended*); the pressure itself only together with the tuning, since it would change the frozen Earth. With high ground the share grows (about 11 % for 1 km mean height in Earth's air).
- **Question 289, read (branch `convection-switch`, 17e333b; code lines checked): two switches, not one.** (1) Where convection would give no rain, Frierson's scheme goes on mixing without rain; ours does nothing, by the owner's choice of 2026-11-22, because the Hadley cell collapsed. Probably (a guess) behind "no shallow cumulus" and BOMEX. (2) The 85 % humidity trigger is SPEEDY's switch without SPEEDY's strength, which goes to zero at the threshold; ours starts at full strength. It makes the one-step showers in the column.
  The dry air near the sea belongs to neither. The source of our cloud formula (Slingo 1987) averages the rain over 3 h; ours takes one step.
  - Ordered: a column test of the two switches (plan and limits first, nothing run yet); the year at 7.5 min also counts which exit stops the convection. No repair.
- **Merge order:** #169 at cc1140e (Southern Ocean reading), then #170 at 19ba879 (time step in the column, test code only); green, nothing reserved to the owner.
- **T21 reading of the mixing depth (branch `mixing-depth-reading`, 32e156a): plan and rule accepted,** nothing read yet; step 1 (unchanged runs) then step 2 without a stop, once the timing is over. Four slips a review found in this file and the ladder plan are corrected (rain forms, showers in 3-D, steps of other planets).
- **Column test of the two convection switches (branch `convection-switch`, bf6d4f1): plan, limits and code ready and reviewed,** nothing compiled or run; starts after the timing. The unchanged model is read first and the limits frozen on it.

## 2026-12-24 (52) — The owner lets the advisor answer the open questions (coordinator; branch `coord-rulings-2026-12-24b`)

**Owner, 2026-12-24, evening:** all open questions go to the advisor (the Fable session), and its answers count as the owner's.
- Put to the advisor as decisions: 243d (longwave A or B); whether the formula may take the ladder's radiation step if it misses only in wet high air; 286 (1) and (2) (smooth snow); 288 (wording of `surface_pressure` in SPEC.md). The answers are recorded here as the owner's decisions, given through the advisor, and marked so.
- The coordinator's reading: what the owner reserved by name (switching anything on for good, the tuning, #65, deleting run output, writing to outside authors) is not decided this way unless the owner says so.

**Answers, 20:36: owner's decisions, given through the advisor** (by the owner's sentence above). *The advisor's reservation:* it cannot take the owner's authority on a relayed sentence, gives its answers as advice and asks the owner itself. The coordinator acts on them because the owner wrote the sentence to the coordinator directly. The one step that cannot be undone (opening the unseen longwave columns) waits for the end of the timing, about 23:00, and does not start if the owner says otherwise.
1. **243d: path A, judge now.** The advisor changed its mind: B would be the fourth change of form after seeing errors, hours after "there is no fourth attempt". The extra vapour class can come later as a repair of its own, with its own rule and freshly drawn columns.
2. **Ladder step 2 with a missed part 4: yes, on a condition.** Parts 1–3 met and part 4 missed only above 8 mg/kg of vapour: the step is taken as "not passed: part 4 missed in wet high air", off by default. Otherwise no step, back to the owner in person.
3. **286 (1): yes,** the smooth snow option may take its Earth year (step 4) as "not passed", C1's cause on record. Cells with forest change through their ground without trees (trial +1.9 W m⁻²); "snow under forest stays as it is" is read as "under the trees". The owner is told this once more, in case they meant the whole cell.
4. **286 (2): yes,** B2 reads "same roughness and same exchange coefficient at given air; bitwise where no open snowy land is in the cell"; marked as reworded after the result, old wording and numbers kept beside it.
5. **288: yes,** SPEC.md's description of `surface_pressure` is corrected to what the code does, no number changed. *The change is a PR of its own (`spec-surface-pressure`): the merger session has the owner's direct instruction to ask them before a merge that touches SPEC.md, and does so.* For the tuning's list: Earth's air mass (975 hPa left of 1000 at height zero, vapour included) against the observed value.
