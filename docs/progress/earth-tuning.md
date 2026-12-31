# Progress archive: The tuned Earth: the tuning of 16 to 18 December, its long runs, the tools of the next one

Moved unchanged from `docs/progress.md` on 2026-12-31 (its lines in commit a141e8d: 1604–1653, 1709–1776, 1777–1864, 1865–1929, 3625–3698, 5860–5895, 6286–6336, 7333–7442); newest at the bottom.
Links count from the folder `docs/`, as in the file the text comes from.

## 2026-12-16/17 — Owner decision on questions 53–55: the Earth retuning with both keys, checkpoints 1 and 2 (branch `q53-retune`)

**Decision (owner, 2026-12-16, after PRs #45 and #46), recorded:** (1) question 53: the Sun's surface row recorded **NOT MET**
(4.55 against 4.52), the limit stays, no longer a stop; (2) question 54: G1a row 11 recorded **NOT MET**, the patch kept, no
more cover-rule work and no G1b this session; (3) question 55: the slower model accepted, the cost row stays as written and is
recorded **NOT MET** with the keys on; (4) Earth retuned with both keys and the TSIS-1 Sun, the seven cloud knobs within their
ranges, every radiation constant fixed, Earth targets only; (5) the coupled T42 rerun waits; (6) no default changes; at most 12
threads. **Answer to checkpoint 1 (2026-12-16):** the rule accepted with N1, the offline precipitation estimate, path N as the
reference, the noise rule and one second round (`docs/tuning.md`, "Earth retuning with both shortwave keys: the rule").

### Done
- The rule in `docs/tuning.md` before any screen (commits 8e82100, 7840c63); cases from path N with the Courant abort on
  (`cases/bench/q53/`); the gate case `t42_gate.toml` prepared, not run, with monthly `mrro`, `u850`, `v850`, `t850` (2-day T42
  check with and without the four maps: the 465 shared files identical).
- `tools/q53_screen.py` (b4dd4c7): the offline cloud screen with both keys and the spectrum, P_est, D_SW global and 20° S–20° N,
  H1/H2/N1 and the candidate choice. One trap fixed: path N's case sets no cloud knobs, so the screen takes the present values
  from the code (the P5 tool fell back to pre-freeze values).
- T42 runs of 1 + 2 years at 6 threads each, side by side (binary `out/q53/BINARY`): the **baseline** (both keys, TSIS-1, present
  knobs, `out/q53/t42_base_both`) and the **present default** (path N, `out/q53/t42_default`). Both healthy: spectral Courant max
  0.815 / 0.777, no step above 1.0, fixer ≤ 1.1e-4.

### Measured (years 2–3)
| | default (path N) | baseline (both keys) |
|---|---|---|
| P5 rows passed (cost row NOT MET in both: 52.0 and 80.8 min/yr, 6 threads, shared machine) | **17 / 19** | **16 / 19** |
| global precipitation (row 2.4–3.4 mm/day) | 3.35 | **3.64 (fails)** |
| albedo / OLR / net TOA [W m⁻²] | 0.296 / 240.4 / −0.64 | 0.315 / 239.2 / −6.14 (passes ±8, fails N1) |
| SW / LW CRE; cloud cover | −48.7 / 24.4; 0.666 | −55.4 / 24.5; 0.664 |
| J (E1…E8) | 17.79 (1.54, 2.08, 0.82, 0.93, 0.40, 3.00, 0.65, 0) | 23.55 (2.04, 2.78, 0.75, 0.91, 0.37, 3.13, 0.58, 0) |
| C_SW / D_SW / C_LW / D_LW against CERES [W m⁻²] | +1.73 / −3.29 / +1.33 / −1.33 | +1.75 / **−10.02** (fails H2) / +2.48 / −1.28 |
| monsoon / Köppen / land T2m RMSE | 15.80 / 0.738 / 2.43 K | 12.31 / 0.715 / 2.40 K |

The other P5 rows pass in both (NH snow fails in both: 30.8 / 29.3). Atmospheric energy budget, baseline − default (diagnostics
rows, years 2–3): latent heat +8.16, sensible heat +0.27, atmospheric radiative cooling **+8.81**, ASR −6.76, SW down at the
surface +5.66 W m⁻²; (ΔQ − ΔSH)/28.9 = +0.296 mm/day against the measured +0.298 (`out/q53/score/atm_budget.txt`).

**The screen** (37 snapshots of the baseline's year 2, 1028 sets): own set against the online run, albedo +0.003, SW CRE −1.3, LW
CRE −0.2 W m⁻² (rule 0.005 / 2 / 2: passes). **15 sets have P_est ≤ 3.4 mm/day, none is eligible**: all 15 fail albedo, net TOA,
SW CRE and H2 (SW CRE −61 to −76, albedo 0.33–0.38, net TOA −9 to −21); the 149 sets that pass the energy rows, H2 and the shape
test all have P_est ≥ 3.45. **Stopped before the candidate runs, by the rule** (section 8: no set eligible).

**Cause, clear sky** (`out/q53/score/clear_sw_vs_rrtmg.txt`, the 108 reference columns, T_s 250–300 K, model − RRTMG, reflected /
surface down / absorbed above 500 hPa): two-term with the blackbody Sun +1.61 / −0.72 / 0.00; star_bands with TSIS-1 +2.21 /
**+4.81** / −2.44 W m⁻². The keyed gas table lets too much sunlight through the atmosphere; the clouds could hide it only by
over-reflecting, which H2 forbids. Question 56.

### Not done
Candidates, the gate and the slab pair (stopped by the rule); the idle cost benchmark after the waste removal; the code review and
PRs of this branch (next session, question 56 step 1).

## 2026-12-17 — Owner decision on question 56: the star_bands refit failed its rule; stopped (branch `q53-retune`, PR #58)

**Stopped by the order's stop rule: the refit misses its pass rule. No second refit, no relaxed rule; the present table
stays. Steps 3–5 and 7 not done. Nothing is running.**

### Step 1
- The work of questions 48–55 committed in pieces (069c2ae progress 48–52, 259b488 closed 48–50, 68a76a7 P10 records tool and
  test-world cases, a67e16b `restart_regrid.py`, 39b2360 progress 53–55 and question 56). Not committed: `scratchpad/`, the
  TropoPlate cases and `docs/figures/P10/`. origin/main merged (7ffb666; one conflict in this file, both sides kept).
- `/code-review` (medium) on the branch: two findings, both in `tools/q53_screen.py`, both fixed (fe481a6).
  - The screen ran a fixed, untracked binary (`out/q53/toyclim`), so a screen "with the new table" could silently use the
    old one. The binary is now a required `--exe`, and its SHA-256 goes into the output.
  - When fewer than three sets met N1, the two extra picks could come from sets failing N1, against section 6 of the rule.
    They now come from the N1 sets only.
- PR: one, #58 (`q53-retune` → main). It carries the P10 records commits too. A separate records PR was planned, but a branch
  named `q50-records` already exists, unpushed, in the worktree `tcm-wt-q50-records` with other commits, and was left alone.

### Step 2: the refit (`tools/fit_sw_star_bands.py q56`)
- The pass rule, columns, candidates and choice were committed before the fit (2e46c34; `docs/tuning.md`, "star_bands refit,
  question 56"). Real columns: 150 clear-sky columns of `out/q53/t42_default` year 2 (fit; T_s 222–313 K, p_s 515–1039 hPa)
  and 150 of year 3 (held out; T_s 232–305 K), each with a random snapshot, row, longitude and hour angle, μ ≥ 0.1.
  RRTMG_SW per band took 1 min 51 s on 6 processes (`out/q56/real_per_band.npz`). The fit itself took about 2 minutes.
- 480 candidates: 200 visible, now with dry absorption {0, 0.01, 0.05, 0.4} and Rayleigh 0.01–4; 280 near-IR, with k_wv up to
  30 and dry up to 40. The full NNLS used 91 of them. The emulator (weights × single-term model runs) agrees with the model to
  9e-13 W m⁻² for the Sun and 6e-6 for the red stars.
- **Result: no table of ≤ 14 terms passes.** Largest value / limit over the rule's rows: 1.278 at 14 terms, 1.300 at 13,
  1.318 at 12; 1.100 at 17 terms (the best on the path, over the cap); 1.501 for the full 91-term set. Rows [W m⁻²],
  reflected / surface / absorbed above 500 hPa:

| Rows | limit | present table (10) | 14 terms | 12 terms |
|---|---|---|---|---|
| Sun (TSIS-1) adiabats rms | 2.5 | 2.50 / 4.07 / 3.66 | 1.81 / 1.31 / 2.19 | 1.99 / 1.24 / 2.23 |
| Sun adiabats mean | ±1.5 | +1.40 / +2.62 / −2.49 | +0.72 / −0.38 / −0.66 | +0.75 / +0.08 / −0.43 |
| Sun held-out real rms | 2.5 | 3.74 / 7.07 / 3.49 | **3.15** / 1.90 / 2.40 | **3.29** / 2.09 / 1.51 |
| Sun held-out real mean | ±1.5 | +3.32 / +6.32 / −2.68 | **+1.92** / +0.93 / −1.38 | **+1.93** / +1.34 / −0.79 |
| Sun fit-year real rms (not a rule row) | — | 3.19 / 6.29 / 2.84 | 2.50 / 1.68 / 1.86 | 2.61 / 1.91 / 1.23 |
| 3400 K, 310–330 K rms | present | 1.41 / 1.72 / 3.60 | 0.89 / 1.24 / 2.52 | 0.98 / 1.08 / **3.84** |
| 3000 K, 310–330 K rms | present | 1.25 / 1.54 / 3.75 | 0.75 / 1.45 / 2.34 | 0.88 / 1.18 / **3.99** |
| 2600 K, 310–330 K rms | present | 1.01 / 1.59 / 3.70 | 0.54 / **1.70** / 2.23 | 0.72 / 1.33 / **3.80** |
| 2600 K, 250–300 K rms | present | 1.47 / 4.23 / 13.17 | 0.92 / 3.07 / 4.56 | 1.44 / 3.20 / 6.31 |

  The 3400 K and 3000 K rows at 250–300 K pass at 12 and 14 terms.
- **Why the held-out rows fail** (diagnosis, nothing fitted; `out/q56/diag_held.txt`): the Sun's reflected error is
  proportional to the incident flux (correlation +0.98 fit, +0.99 held out), an over-reflection of a fixed fraction under high
  sun. It sits over dark surfaces: ocean +1.91 (fit year) / +2.86 (held out), land +1.10 / +2.02, ice and snow −0.47 / −0.53
  W m⁻². The held-out year samples more high-sun columns than the fit year.
- **PR #55's claims checked against this.** (i) Too few candidate terms: confirmed for the adiabats. With wider candidates
  every Sun row on the adiabats passes at 12–14 terms, where the present table misses most of them. (ii) Its 12-term
  real-column rms 1.63 / 1.85 / 1.32: not reproduced for the reflected flux (here 2.61 on the fit year, 3.29 held out). Its
  Sun was Kurucz and its fit and check columns came from one sample with ocean-like albedos; here the Sun is TSIS-1, the check is
  another year, and the albedos include ice and snow. (iii) Red-star aloft at 12 / 14 terms 3.76–4.27 / 1.95–2.00: here
  3.80–3.99 / 2.23–2.52, close. (iv) The cloudy-column absorption (+15.4 W m⁻² against RRTMG) and the rain estimates (−0.10
  mm/day refit, −0.13 aerosol): **not checked** (step 3 needs a new table).
- Table not written; `star_bands_table.rs`, its doc comment and the test fixture are unchanged, so no new column tests were
  needed. The default is untouched (no Rust change on this branch in this session).

### Step 6: near-surface winds and stress in the gate case
- `cases/bench/q53/t42_gate.toml` now saves monthly and mean `uas`, `vas`, `tauu`, `tauv` (the output code already could:
  read-only sampling of the boundary-layer diagnostics). A 2-day T42 run with and without them, 8 threads each: the 510 shared
  files are byte-identical apart from the map-name lists in three JSON headers (state, restart and fields identical). 2-day
  global means: uas +1.45, vas −0.12 m s⁻¹, tauu +0.024, tauv −0.004 N m⁻². No later coupled case exists yet in `cases/bench/q53/`;
  the four maps are to be added when it is built.

### Not done
Steps 3 (cloudy columns, prediction, the RRTMG comparison), 4 (screen with and without MACv2), 5 (T42 runs) and 7 (cost of a
new table): all need a new table, and the stop rule stops them. The idle bench after the waste removal (question 55) is
still not run.

## 2026-12-17 — Owner decision on question 56, second ruling: the corrected fit, the screen, checkpoint 3 (branch `q53-retune`, PR #58)

**Running at checkpoint 3:** the T42 queue of step 5 (`out/q56/queue_runs.sh`, two lanes of 4 threads = 8): the new baseline
and the four candidates, 1 + 2 years each, about 7.3 h a run; started 11:31, expected to end about 09:30 on 2026-12-18.

### Step 1: the rulings before the fit
Rulings 1–4 in `docs/tuning.md` (6e2bdde), with the details the prototype of PR #59 left open: M = (Σ r⁸)^(1/8) over every rule
ratio on the fit columns; replacement by any of the 480 candidates, to convergence, no time limit, at every size ≤ 14. New
held-out columns: 150 of year 2 (seed 5602) and 150 of year 3 (seed 5603), none in a (snapshot, row, longitude) cell of the fit
group (checked: 0 shared), RRTMG per band 1 min (6 processes).

### PR #59 checked
Its two causes hold: the first fit weighted residuals per unit flux, and pure elimination cannot replace a term (here: 14 terms
M 1.306 → 0.999 by replacement). Its 100 s limit on the replacement and its swaps inside the elimination are not used.
Its tables are not used: the fit was run here from the rulings.

### Step 2: the corrected fit — **passes, 12 terms**
`tools/fit_sw_star_bands.py q56 fit2 --write` (log `out/q56/fit2.log`). Largest rule ratio after replacement: 14 terms 0.892,
13 0.871, **12 0.997**, 11 1.076, 10 1.212, 9 1.368, 8 2.15, … 3 13.3. Rows of the 12-term table [W m⁻², reflected / surface /
aloft]:

| Rows | limit | 12 terms |
|---|---|---|
| Sun (TSIS-1), adiabats rms / mean | 2.5 / ±1.5 | 1.81 / 2.05 / 2.02; −0.73 / −0.52 / −0.13 |
| Sun, held-out year 2 rms / mean | 2.5 / ±1.5 | 1.80 / 2.38 / 1.78; −0.02 / +0.92 / +0.88 |
| Sun, held-out year 3 rms / mean | 2.5 / ±1.5 | 1.73 / 2.44 / 1.83; +0.11 / **+1.49** / +0.71 |
| 3400 K, 250–300 / 310–330 K rms | 1.70 / 4.54 / 7.99; 1.41 / 1.72 / 3.60 | 0.95 / 2.55 / 4.29; 0.56 / 1.20 / 3.07 |
| 3000 K | 1.54 / 4.36 / 10.13; 1.25 / 1.54 / 3.75 | 0.98 / 3.05 / 5.56; 0.44 / 1.10 / 2.84 |
| 2600 K | 1.47 / 4.23 / 13.17; 1.01 / 1.59 / 3.70 | 1.04 / 3.60 / 7.42; 0.56 / 1.28 / 2.59 |

The tightest row is the Sun's surface mean on year 3 (+1.49, limit 1.5). Written: `star_bands_table.rs` (12 terms, 5 visible),
the fixture (108 adiabats + 300 held-out columns, 0.42 MB) and the test `star_bands_against_rrtmg`, which now checks the
whole rule through the model (it passes). Energy closure now also under the TSIS-1 spectrum (passes, 1e-6 W m⁻²). Emulator
against the model ≤ 1.4e-12 W m⁻² (Sun). Default bitwise: a 2-day T42 run of `t42_default` with the old and the new binary,
466 data files identical. `/code-review` (medium): one finding (`--extra-knobs` cancelled without `--ref-exe`), fixed.
`scripts/check` OK; the check of PR #58 on GitHub green (see below).

### PR #58 check repaired (owner's message)
`catalog::tests::cases_of_the_repository` failed after the merge of #56: the two q53 cases name `[star] spectrum` relative to
the repository root, and the config reader opens it while parsing. Fix in the viewer (`inputs::read_case`): a relative
spectrum path is found by #56's rule for the other inputs before parsing, replaced only if the working folder does not hold
it (a run from the root reads the file exactly as before). The test names each case that does not parse. 46 lines.

### Step 3: the same cloudy columns, three radiations, RRTMG (`tools/q56_allsky.py`, `out/q56/allsky/allsky.json`)
19 snapshots of the baseline run's year 2, 17 888 sunlit columns (8 889 open ocean), the screen's own cloud diagnosis for the
present knobs. Global means [W m⁻², absorbed at the top / surface / atmosphere]:

| | all-sky | clear-sky |
|---|---|---|
| default (two-term, blackbody) | 239.51 / 159.26 / 80.25 | 289.71 / 226.46 / 63.25 |
| present table | 231.96 / 163.36 / 68.59 | 289.21 / 227.02 / 62.19 |
| new table | 233.54 / 161.78 / **71.76** | 290.31 / 225.18 / 65.13 |
| new + MACv2 (information) | 232.13 / 156.61 / 75.52 | 286.92 / 217.65 / 69.27 |

Open ocean, ozone off in both, minus RRTMG with the same clouds (RRTMG all-sky 255.43 / 188.59 / 66.85): default +5.18 / −3.59
/ **+8.76**; present −2.50 / +0.80 / **−3.30**; new −0.88 / −1.10 / **+0.21**; new + aerosol −2.99 / −7.04 / +4.06.
Clear-sky: default −3.81, present −4.61, new −1.51 in the atmosphere. PR #55's +15.4 (default) and −7.9 (present) are not
reproduced; here the columns are the screen's cloud diagnosis and RRTMG has the TSIS-1 Sun.

**Prediction for the new baseline** (clouds and temperatures held): atmosphere +3.17 W m⁻² → rain **−0.110 mm/day**, net TOA
**+1.59**. The screen's correction on its own 37 snapshots: +3.163 → −0.109 mm/day, all-sky reflected −1.581. So the baseline
is predicted at **P 3.53 mm/day** (3.64 − 0.11) and **net TOA −4.56 W m⁻²** (−6.14 + 1.58). PR #59 expected +3.4 to +3.6
and −0.12.

### Step 4: the screen with the new table, and with MACv2 (`out/q56/screen_new*.json`)
**How the rain estimate is corrected for the gas table** (`q53_screen.py --ref-exe`, `table_correction`): the sets are radiated
with the new binary, set 0 (the run's own knobs) and a clear-sky copy with the run's binary. Every difference is then set k
(new) minus the run's own radiation, so ΔQ, and with it P_est = P_run + ΔQ/28.9, contains the table's change of the atmosphere's
cooling. Net TOA and albedo also get the table's clear-sky change. Clouds are held at the run's state, as for the knobs.
Check: with the same binary on both sides the correction is 0 and the present knobs reproduce the run (identity test).

| | P_est ≤ 3.4 | eligible | eligible with N1 | new baseline (present knobs) |
|---|---|---|---|---|
| new table | 289 | **8** | **7** | P_est 3.527, net TOA −4.56, D_SW −9.53, J 22.96 |
| new table + MACv2 | 677 | 105 | 54 | P_est 3.422, net TOA −5.66, D_SW −7.57, J 21.25 |

Best five eligible sets by J, without the aerosol: x784 J 16.23 (net TOA +2.81, P_est 3.38, D_SW −1.01, N1 yes), x317 16.46 (+4.20,
3.35, +0.15, N1 **no**), x81 16.58 (+2.04, 3.37, −2.48), x527 16.77 (+1.79, 3.38, −2.77), x709 17.81 (+1.69, 3.35, −2.61).
With the aerosol: x110 15.14 (+1.55, 3.33, +0.88), x600 15.22 (+1.64, 3.35, +1.71), x957 15.44 (+1.68, 3.31, +1.07), x784 15.68
(+1.40, 3.29, +0.60), x74 15.70 (+0.94, 3.33, +0.78), all N1. Candidates by the rule (without aerosol): **x784, x81, x527** (lowest
J), **x804** (smallest |D_SW|, J 19.09, net +1.33, D_SW −0.98); the "nearest the present knobs" pick is one of these. The
aerosol is not adopted; its screen is information only.

### Step 5: running
Cases `cases/bench/q56/` (the q53 baseline case; the new table is compiled in): `t42_base_new` and `t42_cand_{x784,x81,x527,x804}`,
binary `out/q56/toyclim_new` (sha256 4f712c5e…). Stop rules: the baseline's rain more than 0.1 mm/day from 3.53, a crash or the
Courant abort.

## 2026-12-18 — Owner order on question 56, step 5: the T42 runs, the winner, the gate run; checkpoint 4 (branch `q53-retune`, PR #58)

**Running at checkpoint 4:** the gate run of x81 (`cases/bench/q56/t42_gate_x81.toml` = `cases/bench/q53/t42_gate.toml` with
x81's cloud knobs; binary `out/q56/toyclim_new`, the 12-term table, sha256 4f712c5e…; 8 threads, detached, log
`out/q56/t42_gate_x81.log`). T42 1 + 5 years, started 2026-12-18 05:23, about 39 s per 5 model days, so expected to end about
10:10 (about 4.8 h; the limit is 24 h). Not an adoption; no default changed.

### The runs
The queue of checkpoint 3 ran to its end untouched, all rc = 0 with a restart folder: base_new and x784 (ended 17:41 / 17:30),
x81 and x527 (01:03 / 01:22), x804 (05:21). Run health of every run: no fail row, no Courant abort; the largest spectral Courant
number 0.74–0.84 (warning band 0.8–1.0: base_new 0.805, 6 steps; x527 0.838, 32 steps; none above 1.0), atmospheric energy
closure ≤ 0.014 W m⁻², water ≤ 3.2e-6 mm/day.

### Step 1: the baseline against the prediction — met
base_new (present knobs, 12-term table): **P 3.545 mm/day against the predicted 3.527 (+0.018; the limit is 0.1), net TOA −4.55
against −4.56 W m⁻²**. Against the old table's baseline (out/q53/t42_base_both): ΔP −0.091 (predicted −0.110), Δnet +1.59
(predicted +1.59).

### Step 2: the scores (sections 3–5, years 2–3; `tools/q56_score.py`, `out/q56/score/q56_score.md`)

| run | P (screen) | net TOA (screen) | albedo | OLR | SW / LW CRE | D_SW global / 20°S–20°N | J | rows | H1 | H2 | H3 | N1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| default | 3.352 | −0.64 | 0.2956 | 240.4 | −48.7 / +24.4 | −3.29 / −16.01 | 17.79 | 17 / 19 | yes | yes | yes | yes |
| base_new | 3.545 (3.527) | −4.55 (−4.56) | 0.3111 | 239.0 | −55.0 / +24.5 | −9.65 / −22.72 | 24.17 | 16 / 19 | no (P) | no | yes | no |
| x784 | 3.403 (3.384) | +4.13 (+2.81) | 0.2787 | 241.3 | −44.0 / +22.7 | +1.20 / −5.57 | 17.05 | 16 / 19 | no (P) | yes | yes | no |
| **x81** | 3.383 (3.371) | +3.25 (+2.04) | 0.2844 | 240.3 | −45.7 / +23.5 | −0.41 / −7.06 | **16.94** | **17 / 19** | yes | yes | yes | yes |
| x527 | 3.411 (3.380) | +3.17 (+1.79) | 0.2832 | 240.7 | −45.5 / +23.3 | −0.20 / −6.24 | 16.20 | 16 / 19 | no (P) | yes | yes | yes |
| x804 | 3.379 (3.377) | +2.93 (+1.33) | 0.2780 | 242.8 | −43.7 / +21.0 | +1.56 / −5.80 | 19.21 | 16 / 19 | yes | yes | yes | yes |

E1…E8: default 1.54 2.08 0.82 0.93 0.40 3.00 0.65 0.00; base_new 2.06 2.78 0.82 0.94 0.53 3.16 0.66 0.00; x784 1.19 1.37 1.56 0.70
0.15 3.26 0.38 0.00; x81 1.11 1.45 1.51 0.70 0.21 3.26 0.41 0.00; x527 1.12 1.42 1.52 0.69 0.23 3.14 0.44 0.00; x804 1.31 1.59 1.90
0.74 0.38 3.24 0.42 0.00. Cover: default 0.666, x81 0.567, x804 0.532. Failing rows: default and x81 NH snow and cost; x804 also
named regions; x784, x527 and base_new also global P. Section 5 (energy_diag against CERES): C_SW default +1.73, x81 +2.52; K_SW
1.73 / 0.41; D_LW −1.33 / −2.31, C_LW +1.33 / +2.39.

**Years 2 and 3 separately** (`tools/q56_years.py`): only the difference between the years is used, because the 5-day snapshots
(the only output kept per year; `diagnostics.csv` is 5-daily too) bias the absolute values (default: SW CRE −53.7 against −48.7,
J 22.2 against 17.8). P / net TOA / J, year 2 and year 3: default 3.356 / −0.90 / 18.13 and 3.347 / −0.39 / 17.46; base_new
3.540 / −4.12 / 23.41 and 3.550 / −4.99 / 24.96; x784 3.407 / +4.01 / 17.32 and 3.399 / +4.26 / 16.80; **x81 3.377 / +3.24 /
17.18 and 3.389 / +3.27 / 16.75**; x527 3.417 / +3.34 / 16.13 and 3.405 / +3.01 / 16.29; x804 3.380 / +2.94 / 19.63 and 3.378 /
+2.92 / 18.83. x81 meets the rain row in both years. Rows per year are not counted (that needs the 6-hourly maps).

**The screen against the runs:** the rain estimate was low by +0.018 (base_new), +0.019 (x784), +0.012 (x81), +0.031 (x527) and
+0.002 (x804) mm/day, mean +0.016. The net TOA estimate was good for the baseline (+0.01) and low by 1.2–1.6 W m⁻² for every
candidate (not diagnosed here).

### Step 3: the winner — **x81**
Eligible (H1, H2, H3 online): x81 and x804. By section 7: x81 has more rows (17 against 16); the noise rule does not apply
(different row counts). **Against the default, x81 loses no row** (cost row left out; both fail NH snow and cost). Worse E terms:
**E3 cover 0.82 → 1.51** (cover 0.567, default 0.666) and **E6 winter RH 3.00 → 3.26**. Better: E1 band error 1.54 → 1.11, E2
tropical net CRE 2.08 → 1.45 (−35.2 → −28.9), E4, E5, E7. Knobs: rh_crit_surface 0.9474, rh_crit_upper 0.8762, water_ratio
0.04057, water_max 1.101e-4, conv_coef 0.1858, conv_max 0.5243, lts_intercept −0.5976. Its gate run started (above).

### Rulings recorded (owner order, step 5)
The aerosol stays off (its screen is information only); both shortwave keys stay on; the gate run is not an adoption. The Yang
et al. (2013) albedo gap and PR #65 (an unmerged draft until after the final Earth run) are in "READ THIS FIRST" (101ecc2).

### Recommendation
Score the gate run (years 2–6) by the same rule when it ends; if it keeps H1–H3 and N1, adopt x81 with both keys at the next
decision, then the slab pair (400 / 800 ppm) and the coupled run, which wait for the owner's answer to this checkpoint. Its
rain (3.38, 0.02 below the limit, with the screen's mean error +0.016) is the row nearest to failing.

### Not done
Step 4 (second screen): not needed. Step 7, the idle cost benchmark: still open (the gate run itself is a long job). The gate
run's score: after it ends. No figures were made in this step.

## 2026-12-18 (2) — Owner answer to checkpoint 4: the gate run passes; x81 and both keys are the defaults; slab pair and coupled run started (branch `q53-retune`, PR #58)

**Running at the end of this entry:** the 400 / 800 ppm slab pair (`out/q56/slab_pair.sh`, 4 threads each = 8, binary
`out/q56/toyclim_defaults` = e1153d6, sha256 a8949e9b…), started 12:51, about 26.5 min per model year (measured: 30 days in
133 s each), 30 years each, so about 13.2 h, expected end about 02:10 on 2026-12-19. Then, by itself, the coupled T42 chain
(`out/q56/coupled_chain.sh`, 8 threads; it does not start if a slab run failed): 10-year segments from the year-50 state of
2026-12-15, at most three, each under a 22 h timeout.

### Step 1: the gate run — **H1, H2, H3 and N1 kept** (`tools/q56_score.py --run path_n=out/q28/t42/path_n --run x81_gate=out/q56/t42_gate_x81`)
T42 1 + 5 years (rc 0, 6.2 h, ended 11:38), years 2–6 against path N (the reference of the rule) on the same window:

| run | P | net TOA | albedo | OLR | SW / LW CRE | cover | D_SW global / 20°S–20°N | J | rows | H1 / H2 / H3 / N1 |
|---|---|---|---|---|---|---|---|---|---|---|
| path N | 3.359 | −0.66 | 0.2961 | 240.2 | −48.9 / +24.5 | 0.666 | −3.50 / −16.33 | 18.52 | 17 / 19 | yes / yes / yes / yes |
| **x81 gate** | **3.386** | **+3.15** | 0.2844 | 240.4 | −45.7 / +23.4 | 0.567 | −0.46 / −7.12 | **16.61** | **17 / 19** | **yes / yes / yes / yes** |

- **Rain 3.386 mm/day, below the 3.4 limit** (owner ruling 1: recorded as it came out). Per year (snapshot differences, see
  `tools/q56_years.py`): 3.381, 3.393, 3.365, 3.389, **3.402**; the year-6 estimate is above the limit by 0.002, inside the
  estimate's own error, and the rule's measure is the window mean.
- Net TOA +3.15 W m⁻² per year +3.20, +3.23, +2.89, +3.41, +3.02 (N1 −1.98 to +4.02); accepted for fixed SST (ruling 3).
- No P5 row lost against path N (both fail NH snow and cost); P4 criteria 1, 2, 3 (cover 0.567, shape test passes) and 5 met.
  Section-8 gate failure clauses: none. Run health all pass: Courant max 0.778, 0 steps above 0.8, energy closure −0.015 W m⁻²,
  water −2.9e-7 mm/day. E terms worse than path N: E3 cover 0.82 → 1.52, E6 winter RH 3.06 → 3.20. K_SW 0.46 (path N 1.73),
  K_LW 2.33 (1.24): **the LW compensation is larger than the default's** (section 5.4, named).
- **Figure** `docs/figures/q56/gate_zonal.png` (opened): zonal annual means of rain, SW and LW cloud effect and cover, x81 and path
  N against GPCP and CERES EBAF. Rain: the two runs nearly coincide; both too wet in the storm tracks (about 4.7 against 3.0 mm/day
  at 45–50°S, 3.8 against 2.5 at 50°N) and at the ITCZ peak (7.0 against 5.8). SW CRE: x81 nearer CERES in the deep tropics (−72
  at the equator, path N −79, CERES −58) and globally (−45.7 against −45.3), too weak in the subtropics (−33 at 25°S, CERES −40).
  LW CRE: x81 weaker than path N in the subtropics (15 against 20 at 20°S), stronger in the storm tracks (36 at 50°S, 32 at
  55°N; CERES 30, 25). Cover: x81 lower everywhere; subtropical minima too deep (0.37 at 25°S against 0.57, 0.38 at 28°N against
  0.50); Southern Ocean 0.76 against 0.93 — the worse E3 term.

### Step 2: the default change (ruling 1)
- **Merged origin/main** (147 commits; add9e00): progress entries, tuning-log rows and closed questions of both sides kept; open
  question 80 closed on main, 48–52 closed here. **Main's low-cloud change keeps Earth bitwise:** the gate case 2 days at T42, the
  gate binary against the merged build: 498 files identical.
- **Defaults** (c7d21f0; `docs/tuning.md` change log and parameter table): `sw_form` "star_bands" (12-term table),
  `cloud_nir_bands` "separate", clouds `rh_crit_surface` 0.9473738955755964, `rh_crit_upper` 0.8761819654197203, `water_ratio`
  0.04057426202681413, `water_max` 1.1013853443072603e-4, `conv_coef` 0.18579130170456581, `conv_max` 0.5243114218124721,
  `lts_intercept` −0.5976315328184689 (written as the gate run read them). For every world, as the P5 freeze.
  **Check:** `cases/bench/q56/t42_earth_default.toml` (the gate case with both keys and the knobs left to the defaults) against
  the gate binary, 2 days at T42: 498 files identical.
- **The Sun stays a case input** (`[star] spectrum`, TSIS-1 HSRS). An Earth case without it runs a 5772 K blackbody with the new
  defaults, a combination not gated. Added to the Earth explorer cases `cases/bench/p9/t{21,42}_explorer.toml`, the slab pair
  and the coupled segments. The T42 explorer still starts from gate A's year-6 restart; a rerun for the viewer should start from
  `out/q56/t42_gate_x81/restart` (not done). Historical bench cases are left as their records.
- **Tests:** the key tests now check the new defaults (`sw_form` absent = the fitted table; `cloud_nir_bands` absent = "separate");
  two-term knobs (`vis_edge`, `nir_weak_share`, `rayleigh`, `dry_abs`, `k_wv`) under "star_bands" are refused instead of ignored
  (review finding); `tests_pressure.rs` (from main) pins the stratus intercept it was written for (−0.3655: with x81's −0.598 its
  285 K column sits at the law's zero clamp, where the pressure comparison no longer bites).
- **Offline tools** that meant the old defaults by passing no key now name them (`fit_sw_star_bands.py`,
  `cloud_bands_columns.py`, `q56_allsky.py`); `q56_score.py` takes a run's missing knobs from the defaults of the commit that
  built it.
- **Regression references:** `scripts/regress --against add9e00` (1 and 8 threads): **PASS, all six cases bit for bit** (they use
  gray radiation or no clouds), so no reference patch is needed. The ratchet's `--ignored` tests: 19 pass, **1 fails:
  `atlas::koppen::against_python`** (from main, viewer code) panics because `TOYCLIM_KOPPEN_RUN` is not set: it fails for every
  session that runs `--ignored`, independent of this change; not touched (Opus 2's area). The ratchet's Held–Suarez and APE runs
  were not repeated: both are outside the change (dry; gray radiation without clouds).
- `/code-review` (medium) on add9e00..HEAD: four findings, all fixed (above). `scripts/check` OK; GitHub check of PR #58 green
  (pushes at e1153d6); PR mergeable (CLEAN). **PR #58 is ready to merge; from the merge on, Earth is frozen for the other
  sessions.**

### Step 3: started (results at the next checkpoint)
- **Slab pair:** `cases/bench/q56/slab_t21_{400,800}.toml` = `cases/bench/p4_aquaplanet/gate_t21_*` (T21 aquaplanet, 20 m slab +
  sea ice) with the TSIS-1 Sun, continued from the question-30 year-45 restarts (equilibrated on the defaults of 2026-12-11:
  400 ppm 295.5 K) for 30 years (46–75); climatology and `tools/equilibrium.py` over years 66–75. The 24 h limit is kept (13.2 h).
- **Coupled run:** `cases/bench/q56/coupled_t42_c{1,2,3}.toml` = `cases/bench/p6/earth_wind/earth_wind_t42_b6.toml` with the
  TSIS-1 Sun, 10-year segments 50–60, 60–70, 70–80. Cost not measured yet (the slab pair holds the 8 threads); estimated from the
  gate run (1.04 h per model year, AMIP) at 10–14 h a segment.

### Not done
The idle cost benchmark (long jobs still running). The climate sensitivity and the drift: when the slab pair and the coupled
segments end (next checkpoint).

## 2026-12-18 (Q56-5) — PR #72 and the frozen Earth: the sunlight compared (branch `q56-sun72-record`)

Owner rulings of 2026-12-18 (#102, PR #72 and the frozen Earth; then the #72 sunlight comparison): #102 is merged and
`thk900_600` keeps its storage (offset 0, scale 1; the viewer binary is checked by checksum). The gate run, the slab pair, the
coupled chain and the viewer year **stay on `out/q56/toyclim_defaults` (e1153d6)**: no rerun, the chain untouched. Show that
#72 leaves the climate forcing alone.

**Method.** An offline program, one thread, each tree's own code: the coupled case's orbit and planet
(`cases/bench/q56/coupled_t42_c1.toml`, `Config::parse`, `OrbitConfig::resolve`), `orbit.sun(t)` and `orbit.insolation` at
every 900 s model step, at the 128 longitudes of each of the 64 T42 latitudes, as `physics::driver` evaluates them, through one
model year from day 18262.5 (the chain's year 50). The daily means are the means over the day's 96 steps and the 128
longitudes. It was built from e1153d6 and from main (with #72; the program was put in each tree for the run and removed).

| | e1153d6 against main (#72) |
|---|---|
| daily mean, largest \|difference\| | **0.0129 W/m²** (day 309, 9.8° latitude) |
| cells over 0.01 W/m² | 242 of 23 360 (365 days × 64 latitudes), scattered days, both signs |
| daily mean, mean \|difference\| | 0.0019 W/m² (largest relative 6.6e-4) |
| annual mean per latitude, largest \|difference\| | **7.0e-4 W/m²** |
| global annual mean | 299.3458 W/m² both; difference **−5.2e-5 W/m²** |
| instantaneous, equator at 0° longitude | up to 77.5 W/m² (mean 12.1): the sun's longitude moves |

**The confirming check (owner's ruling 1):** e1153d6's code with the sun's longitude moved by #72's angle
((right ascension − solar longitude) wrapped to ±π, minus its value at the start longitude; at most 2.47°, 9.9 min of time).
It reproduces the differences: against main, its daily means agree to 1.3e-11 W/m² and its instantaneous values to 1e-8 W/m².
Against unshifted e1153d6 it gives the same 242 cells over 0.01 W/m² and the same largest difference (0.012936 W/m², day 309,
same latitude). So #72 only moves the sun's longitude. The daily-mean differences come from sampling: a daily mean is a sum
over 96 steps × 128 longitudes, and moving the sun moves where those samples fall against the day-night edge. They have both
signs and cancel in the yearly and global means.

**The owner's 0.01 W/m² limit was too tight for a sampled daily mean** (owner, ruling 2): the daily means differ by up to
0.0129 W/m² from sampling alone. The evidence that the forcing is unchanged is the annual means: 7.0e-4 W/m² per latitude and
5e-5 W/m² globally. Recorded in "READ THIS FIRST".

**Runs:** the slab pair (year 55 of 75 at 20:00) and the waiting coupled chain were not touched.

## 2026-12-19 (Q56-6) — Slab checkpoint: the 400 / 800 ppm pair on the x81 defaults; the coupled chain started (branch `q56-slab-checkpoint`)

Owner's night order, item 1. Binary `out/q56/toyclim_defaults` (e1153d6), T21 aquaplanet, 20 m slab + sea ice, TSIS-1 Sun,
continued from the question-30 year-45 restarts for 30 years (46–75). Both runs ended rc 0 (02:42 and 02:43, 13.9 h). The
coupled chain started by itself at 02:45 (segment c1, 8 threads, from `out/q38/t42/b6`, whose last annual T_s is 290.50 K).
The chain was not touched. Numbers from `diagnostics.csv` (daily rows) and `tools/equilibrium.py` (net TOA from the
cumulative flux), years 66–75 unless stated.

| | 400 ppm | 800 ppm |
|---|---|---|
| global T_s, years 66–75 | **296.655 K** | **301.567 K** |
| global T_s, years 56–75 | 296.602 K | 301.600 K |
| near-surface air, years 66–75 | 296.387 K | 301.515 K |
| final year (75) | 296.758 K | 301.418 K |
| T_s drift, years 66–75 | −0.094 K/decade | **−0.442 K/decade** |
| T_s drift, years 56–75 | +0.098 K/decade | −0.070 K/decade |
| year-to-year SD of T_s (66–75) | 0.110 K | 0.149 K |
| net TOA (cumulative flux) | −0.032 W m⁻² | −0.083 W m⁻² |
| closure residual | −0.069 W m⁻² | −0.052 W m⁻² |
| TOA − residual (limit ±0.3) | +0.037 | −0.031 |
| `tools/equilibrium.py` | **EQUILIBRATED** | **NOT EQUILIBRATED** (trend −0.044 K/yr, limit 0.02) |
| ASR / OLR (daily rows) | 245.12 / 245.19 | 247.04 / 247.14 |
| planetary albedo | 0.2797 | 0.2741 |
| SW / LW / net CRE (daily rows) | −59.94 / +31.10 / −28.84 | −58.51 / +28.24 / −30.27 |
| sea-ice fraction (climatology, grid weights) | 0 | 0 |

Annual T_s, years 66–75: 400 ppm 296.71 296.79 296.82 296.59 296.56 296.51 296.55 296.59 296.69 296.76;
800 ppm 301.67 301.72 301.74 301.73 301.62 301.50 301.52 301.45 301.31 301.42.

- **2×CO₂ warming of T_s: 4.91 K** on years 66–75, 5.00 K on years 56–75, 4.90 K on years 46–75. Near-surface air:
  5.13 K. **Outside 2.5–4 K** (the owner's expectation); inside P4 criterion 4's recorded range 1.5–6 K. The question-30
  pair on the defaults of 2026-12-11 gave +3.53 K (800 ppm not equilibrated then).
- **The 800 ppm run fails the trend test.** Its energy balance passes (−0.031 W m⁻² against the residual), and its 20-year
  trend is −0.07 K/decade. It warmed to 301.74 K by year 68 and then fell by 0.3–0.4 K over years 69–74. The year-to-year
  SD is 0.15 K. For independent years that noise gives a 10-year trend a standard error of 0.017 K/yr, and −0.044 K/yr
  is 2.7 of those; slab years are not independent, so this is a rough guide. The run is not continued (no order to). The warming figure moves by 0.1 K with the window chosen.
- **400 ppm T_s 296.66 K is above P4 criterion 4's 283–293 K**, as the question-30 run was (297.1 K on r6). Recorded only.
- What makes the warming large (800 minus 400, daily rows): clear-sky ASR +0.49 W m⁻², clear-sky OLR −0.90 W m⁻², net
  CRE −1.42 W m⁻². The SW CRE weakens by 1.43 and the LW CRE by 2.86. No sea ice in either run, so no ice feedback.
- **Expectation for the coupled run.** At fixed SST the x81 gate's net TOA is +3.15 W m⁻², +3.81 more than path N's −0.66
  on the same SSTs. This is about the size of a CO₂ doubling's forcing. b6 equilibrated on the defaults before x81, so the
  coupled segments should warm from b6's 290.50 K. With this pair's sensitivity, several kelvin is possible. The chain
  logs STOP if T_s leaves 284–292 K for 10 years. This is an expectation, not a measurement; the segments will show it.

### Checks
Analysis only (Python, one thread). `scripts/check` before the push.

### Running
Coupled chain segment c1 (years 50–60, 8 threads, `timeout 22h`), then c2/c3 or the viewer year by itself. Night order,
items 2–3, follow in this entry.

## 2026-12-19 — Earth T42 with `release_cape = 8000`: the comparison and a proposal (branch `release-cape-t42`; worktree `tcm-wt-physfix`)

Owner brief of 2026-12-18 ("Earth is frozen", step 3 and the CHECKPOINT of step 5) and the overnight brief: Earth T42, the
gate case of x81 with only `[convection] release_cape = 8000` added, against the gate run `out/q56/t42_gate_x81` (read
only). **A proposal; no default changed.**

**Run.** `out/t42rel/t42_release8000` (worktree `tcm-wt-physfix`), 1095.75 days (3 years; climatology years 2–3, 6-hourly
samples). Binary `out/t42rel/bin/toyclim_q53_8e9c899`, which reproduces the gate run bitwise with the key off. 3 threads,
nice 5, **40 033 s wall (11.1 h)**, ended 2026-12-19 01:16. Health: energy closure −0.012 W/m², water −1.0e-6 mm/day, largest
Courant number 0.79 (gate 0.78), abort steps 24 (gate 24). Scored with `tools/q56_score.py --run gate=… --run release=…`
(output `tcm-wt-physfix2/out/q56/score_rel/`), plus the gate over years 2–3 only through `q56_years.build` and
`tools/p5_score.py` (`p5_y23.md`).

**Two windows, said plainly.** The gate run is 6 years long, so its 6-hourly climatology is years 2–6. The release run's is
years 2–3. The first two columns below compare different windows. The last two use the same years (2–3) for both runs, but
rebuilt from the 5-daily snapshots: those have no diurnal range, and their maps are biased (`q56_years.py`).

| P5 row | gate, years 2–6 (6-hourly) | release, years 2–3 (6-hourly) | gate, years 2–3 (snapshots) | release, years 2–3 (snapshots) |
|---|---|---|---|---|
| global P 2.4–3.4 mm/day | 3.39 ✓ | **3.40 ✗** (3.4006) | 3.37 ✓ | 3.37 ✓ |
| zonal P corr ≥ 0.85 | 0.898 ✓ | 0.898 ✓ | 0.903 ✓ | 0.888 ✓ |
| tropical peak 5–9 | 6.80 at 7° ✓ | 6.98 at 7° ✓ | 6.64 at 7° ✓ | 6.68 at 7° ✓ |
| subtropical minima < 2.5 | 2.20 / 2.26 ✓ | 2.36 / 2.27 ✓ | 1.89 / 2.42 ✓ | 2.29 / 2.33 ✓ |
| P map corr ≥ 0.60 | 0.804 ✓ | 0.784 ✓ | 0.725 ✓ | 0.715 ✓ |
| land T2m RMSE ≤ 4.5 K | 2.35 (bias +1.14) ✓ | 2.51 (bias +1.21) ✓ | 3.00 (bias +0.06) ✓ | 3.23 (bias +0.16) ✓ |
| Jul−Jan T2m corr ≥ 0.90 | 0.984 ✓ | 0.979 ✓ | 0.977 ✓ | 0.974 ✓ |
| Jul−Jan amplitude 0.75–1.3 | 0.905 ✓ | 0.934 ✓ | 0.912 ✓ | 0.936 ✓ |
| SLP DJF/JJA corr ≥ 0.60 | 0.914 / 0.963 ✓ | 0.933 / 0.944 ✓ | 0.897 / 0.967 ✓ | 0.934 / 0.942 ✓ |
| jets 200 hPa 30–55 m/s at 25–45° | 37.8 at 38°, 42.5 at −35° ✓ | 42.4 at 38°, 45.2 at −32° ✓ | 36.4 at 40°, 41.4 at −35° ✓ | 43.0 at 38°, 45.3 at −32° ✓ |
| monsoon ≥ 3 | 12.67 ✓ | 14.15 ✓ | 15.52 ✓ | 14.08 ✓ |
| Köppen main ≥ 60 % | 0.734 ✓ | 0.718 ✓ | 0.690 ✓ | 0.675 ✓ |
| named regions | all ✓ | all ✓ | central Australia wrong ✗ | central Australia wrong ✗ |
| diurnal range | 12.0 / 0.55 ✓ | 12.2 / 0.57 ✓ | not in snapshots ✗ | not in snapshots ✗ |
| NH snow Feb/Aug | 31.9 / 1.8 ✗ | 30.0 / 1.5 ✗ | 31.7 / 1.7 ✗ | 30.0 / 1.5 ✗ |
| G ≤ 2.0 | 1.44 ✓ | 1.44 ✓ | 2.41 ✗ | 1.81 ✓ |
| energy closure ≤ 0.5 | 0.02 ✓ | 0.02 ✓ | 0.02 ✓ | 0.02 ✓ |
| water closure ≤ 1e-3 | 1.5e-6 ✓ | 1.8e-6 ✓ | 1.6e-8 ✓ | 3.6e-8 ✓ |
| cost ≤ 30 min/yr | 62.4 ✗ (8 threads) | 222.4 ✗ (3 threads, shared machine) | — | — |
| **rows passed** | **17 / 19** | **16 / 19** | **14 / 19** | **15 / 19** |

The cost row is not comparable: the gate ran on 8 threads, the release run on 3 threads beside other runs.

**Globals** (q56_score: 6-hourly climatology, and per year through the snapshot difference in `diagnostics.csv`):

| | P mm/day | net TOA W/m² | albedo | OLR | SW / LW CRE | D_SW glob / 20S–20N | J | H1 | H2 | H3 | N1 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gate (years 2–6) | 3.386 | +3.15 | 0.2844 | 240.4 | −45.7 / +23.4 | −0.46 / −7.12 | 16.61 | yes | yes | yes | yes |
| release (years 2–3) | 3.401 | +3.09 | 0.2841 | 240.5 | −45.9 / +23.4 | −0.60 / −6.42 | 16.25 | **no (precip)** | **no** (\|D_SW\| 0.60 > 0.46) | yes | yes |

**Year-to-year spread** (one year at a time; P, net TOA and J by q56_score, rows from the snapshot maps; the snapshot row
counts lack the diurnal range row):

| year | gate P / net TOA / J / rows | release P / net TOA / J / rows |
|---|---|---|
| 2 | 3.381 / +3.20 / 16.68 / 15 | 3.391 / +2.77 / 16.31 / 14 |
| 3 | 3.393 / +3.23 / 16.25 / 14 | 3.410 / +3.42 / 16.21 / 15 |
| 4 | 3.365 / +2.89 / 16.95 / 15 | — |
| 5 | 3.389 / +3.41 / 16.49 / 15 | — |
| 6 | 3.402 / +3.02 / 16.80 / 15 | — |
| range | P 3.365–3.402, net TOA +2.89–+3.41, J 16.25–16.95, rows 14–15 | P 3.391–3.410, net TOA +2.77–+3.42, J 16.21–16.31, rows 14–15 |

**Tropical land rain, 20°S–20°N land** (land fraction > 0.5, Gaussian weights; `precip` maps):

| | 6-hourly climatology | years 2–3, snapshots | per year, snapshots |
|---|---|---|---|
| gate | 4.94 (years 2–6) | 5.26 | 5.38, 5.15, 5.13, 5.06, 5.11 (years 2–6) |
| release | 4.91 (years 2–3) | 5.03 | 4.96, 5.10 (years 2, 3) |

Tropical ocean (20°S–20°N): gate 4.38, release 4.34 (6-hourly).

**Where and how often the release acts** (`conv_release`, a 0/1 flag per column, mean over the 6-hourly samples of years
2–3):
- global, area-weighted: **5.7e-5** of column samples; land 2.0e-4, ocean 1.5e-6;
- **98 % of the events are on land** (28 % of the area); 324 of 8192 columns ever release;
- by band: 10°S–10°N 1.3e-4 (land 5.9e-4); 10–30°N 9.1e-5; 10–30°S 9.6e-5; 30–60°N 1.5e-5; 30–60°S 6e-7; poleward of
  60° none;
- the largest values (0.4–0.7 % of samples) are at tropical land points: Borneo (1.4°N, 112.5°E, 0.72 %), the Amazon (7°S,
  295°E; 18–21°S, 304°E), the Sahel (12.6°N, 25°E), Indochina (15°N, 104°E), the Congo (4°S, 22.5°E).

**Measured.** With release_cape = 8000 the Earth loses one row of the 6-hourly score: global rain 3.4006 mm/day against the
upper limit 3.4 (gate 3.386). That makes H1 fail on the precip filter, and H2 fails (\|D_SW\| 0.60 against 0.46). Every
other row passes in both runs. On the same years from snapshots the release run passes one row more than the gate (15
against 14, the G row). The release acts rarely, almost only over tropical land. Tropical land rain falls by 0.03 (6-hourly,
different windows) to 0.23 mm/day (same years, snapshots).

**My reading.** The differences between the means are smaller than the gate's year-to-year range:
- global rain differs by 0.015 mm/day against a range of 0.037;
- net TOA by 0.06 W/m² against 0.52;
- J by 0.36 against 0.70;
- rows by 1 against 1.

Single release years still fall just outside the gate's five yearly values:
- rain in year 3: 3.410 against the gate's highest 3.402;
- net TOA in year 2: +2.77 against the gate's lowest +2.89;
- J in both years: 16.21 and 16.31, against the gate's lowest 16.25 (lower is better);
- tropical land rain in year 2: 4.96 against the gate's 5.06–5.38.

The gate's year 6 is itself at 3.402 mm/day, over the rain limit. Two years of the release run cannot separate a small
drying of tropical land and a slight rise of global rain from noise.

**Proposal (no default changed).** The brief's condition for proposing the default (no row lost, rain inside its limit) is
**not met**: one row is lost and the rain is outside its limit, if only by 0.0006 mm/day. So I do **not** propose making
`release_cape = 8000` the default. Keep 0 (off), as the default, for every planet alike. The tested pressure range stays as
it is. The key stays available, as ruled on question 91, for the cases that need it (low-pressure planets). Question 161
asks whether you agree. A longer release run would show whether the lost row is noise: 5 years like the gate is ~18 h on 3
threads, under the 24-hour limit. It is not started without your word.

Files touched: `docs/progress.md` (this entry, question 161). Not touched: the gate run, any default, `SPEC.md`,
`docs/tested-range.md`.
