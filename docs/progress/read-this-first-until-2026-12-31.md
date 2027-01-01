# Progress archive: "READ THIS FIRST" as it stood until 31 December 2026

Moved unchanged from `docs/progress.md` on 2026-12-31 (its lines in commit a141e8d: 3–84); newest at the bottom.
Links count from the folder `docs/`, as in the file the text comes from.

## READ THIS FIRST — P6 closed on 2026-12-15; current work P7 (plan revised 2026-11-12)

**Start at P7** (question 39 and the scouting list, `docs/scouting/p7_scouting_2026-12-13.md`). The standing owner
rules are in [docs/owner-rules.md](owner-rules.md).

**Owner decision of 2026-12-24 (entry "2026-12-24 (24)"), the order of work:** repair first, tune afterwards; three repairs (longwave of dry air, heat over the sea, wet bare land), each off by default with its pass rule first; then Earth years one repair at a time. Earth stays frozen, no tuning. **Changed the same day (entry (34)):** the Earth years are a ladder that starts with the sea; wet land did not pass, stays off and gets no Earth year; #65 waits for the longwave repair. Order and reading sheet: [earth-ladder.md](plans/earth-ladder.md).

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
0.48) is not tuned. **PR #65** (clouds that carry their own water, key off) stays an unmerged draft until after the final Earth run
(owner, 2026-12-23: it may join the preparation of 23–26 December on its conditions, entry "2026-12-23 (8)").
**Owner answer to checkpoint 4 (2026-12-18):** the gate run of x81 kept H1–H3 and N1 (rain 3.386 mm/day, net TOA +3.15),
so **both shortwave keys and the x81 cloud knobs are the model defaults** (c7d21f0; the Sun stays a case input, TSIS-1 in the
Earth cases). Slab pair and coupled run running; checkpoint after the slab pair. **Earth is frozen for the other sessions
once PR #58 is merged.**
**The frozen Earth's runs are on e1153d6** (owner, 2026-12-18): the x81 gate run, the slab pair, the coupled chain and its
viewer year use `out/q56/toyclim_defaults` (e1153d6; the viewer year `out/q56/toyclim_view`, e1153d6 plus the `thk` output
field, bitwise equal). **Main differs from it by PR #72** (Sun longitude for oblique planets, merged 2026-12-18 16:24), which
moves the sun's longitude at a given moment by up to 2.47° (9.9 min) and leaves the daily, yearly and global sunlight
unchanged beyond sampling. Daily-mean top-of-atmosphere sunlight per T42 latitude through one year differs by at most
0.0129 W/m² (sampling of the 96 steps × 128 longitudes), 7.0e-4 W/m² in the annual mean per latitude, 5e-5 W/m² globally
(entry "2026-12-18 (Q56-5)"). No rerun.
**Known limitation (owner, 2026-12-19): the model Earth is more sensitive than Earth:** 2×CO₂ warms the T21 slab
aquaplanet by 4.91 K (400 ppm slab at 296.66 K), from the cloud terms (net CRE −1.42 W/m² per doubling); no retuning,
Earth stays frozen (entry "2026-12-19 (Q56-6)").
**Viewer year of the gate Earth (prescribed SST): `out/q56/gate_view`** (owner, 2026-12-19; ended rc 0, marker
`out/q56/gate_view.done`): year 7 after the x81 gate run, binary `out/q56/toyclim_view`, hourly weather (with
`thk900_600`), 5-daily profiles, monthly maps, the 44 stations; no ocean outputs (entry "2026-12-19 (Q56-7)"). The coupled
chain (`out/q56/coupled/c1`–`c3`, years 50–80) stopped on temperature on 2026-12-20 (ten years above 292 K; entry
"2026-12-19 (Q56-6)"); its viewer year did not run. **Continued (ruling 1 of 2026-12-20): c5 (years 90–100) is
EQUILIBRATED by the SPEC.md §9.5.2 rule** (2026-12-21; trend +0.0159 < 0.02 K/yr, TOA − residual +0.280 ≤ 0.3 W m⁻²),
final year 292.64 K, still rising +0.16 K/decade with the deep ocean taking 0.29 W m⁻²; equilibrium estimate about
292.9 K; heat residual 2.3e-10, 0 steps above the Courant limit. Its viewer year `out/q56/coupled/view` (view5)
ran 18:35–19:46 on 2026-12-21, rc 0 (entry "2026-12-21 (Q56-8)"): spectral Courant max 0.762, 0 steps above 1.0;
T_s 292.59 K, net TOA +0.32 W m⁻²; NH ice March 12.4 / September 0.1 million km²; it is the second run on the viewer's
start page (the one with ocean currents), with the note "surface still warming +0.16 K/decade at c5; estimated 0.2–0.3 K
still to come"; currents not compared with observations. Question 194 deferred (rule not yet declared), question 199.

**Owner rulings of 2026-12-20** (entry of that name): the coupled Earth's warming past 292 K is a known limitation, the run continues to equilibrium and the gate Earth's viewer year is the showcase; `release_cape` stays off; THAI Ben 1 counts as failed (three failed benchmarks: P8 cannot be accepted, its tools are still built); g = 4 and S0 = 2000 are outside the tested range; question 170: option (c) after the papers. One working session at a time from today.

**The plan is `SPEC.md`.** Part I (M0–M6) is accepted; Part II (§9) is milestones **P0–P11**.
P0–P6 are closed or accepted; PRs are merged by the owner. P0–P9 and PV are
authorised; P10 runs in parallel; P11 needs a go-ahead. The "M7–M11 first steps" are a **prototype** (SPEC.md
§9.1), not accepted results. `scripts/check` runs fmt + clippy + all tests (≈ 1 min in release).
This file holds the status, the milestone summaries, the latest entries and the
open questions. Older entries are archived unchanged in [docs/progress/](progress/); open the
archive only where a summary points to it.

Format per SPEC.md §10 item 10. Newest entry at the bottom.
