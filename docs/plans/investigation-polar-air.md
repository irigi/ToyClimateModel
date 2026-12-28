# Why is the polar air wrong in items 1 and 9? Plan of the measurement (2026-12-26)

Part b of the investigation week (`investigation-week.md`, branch `coord-rulings-2026-12-26`). Branch `investigation-polar-air`,
worktree `tcm-wt-physfix3`, 4 threads. **Written, committed and pushed before any budget of these runs is read.** Information only: no
verdict, no repair, no changed default, criterion or SPEC.md, nothing tuned. No limit below is changed after a number is seen.

**Questions.** Item 1 (Merlis & Schneider 2010, fast): why is the air over the pole too cold? Item 9 (Kaspi & Showman 2015, 1 and 3 bar):
why does the extra heat of the thicker air stay at σ 0.2–0.4 instead of warming the lower air and the ground?

**What a budget can say.** Neither paper prints a heating budget by level. A budget shows where heat goes *in our model*; it cannot say that a term is
wrong. Only a changed run can support a cause. "Cause still unknown" is an allowed answer for each item.

**Seen before this plan** (so the limits are not blind to it): the T21 budget of item 1 with the older set-up (entry "2026-12-22 — P7: item 1, heating budget by
level"), the saved temperatures, surface fluxes and transports of all four runs (entries "2026-12-22 (2)", "2026-12-23 (4)", "(14)", "2026-12-24").
The tool was tried once on another state, the spin-up of a new run (1 bar, T21, days 100–160 from the isothermal start, `out/polar_air/smoke`): split test within 0.13 K/day poleward of 80°, and there the eddies led the
warming at σ 0.4–0.9. None of the runs of section 1 has been read.
Known sizes: item 1's pole 227.8 K against 237, its air at σ 0.79 227 K against about 236 (± 3); item 9, 1 → 3 bar: polar air +12 to +15 K at σ 0.2–0.4, +4 to +6 K at σ 0.6–0.99,
equator − pole 40.0 → 40.1 K against 42 → 37 in the paper; the two poles warm by 4.1 and 6.9 K.

## 1. Runs of step 3

| case | from | days | program |
|---|---|---|---|
| `ms10_{fast,slow}_polar_t42.toml` | restart of `out/item1_paper/ms10_*_paper_t42`, day 4000 | 500, in 5 blocks of 100 | `out/polar_air/toyclim_polar`, main aa0e175, sha256 8f1fd430… |
| `ks15_p{1,3}_polar_t21.toml` | restart of `out/item9/ks15_p*_flux_t21`, day 3000 | 1500, in 5 blocks of 300 | the same |

- **Today's program and the old runs (step 2, done before this plan was committed):** 5 days from each of the four restarts with the old program and with today's:
  all 222 restart arrays bitwise equal in all four cases. So today's program *is* the old model for these cases.
- **Old means repeated:** night minimum and night mean T_s (item 1) and T_s of the two outermost and the two equatorial rows (item 9) of the new period against the old one. The scatter of
  halves = the largest difference between two halves among {old period (item 1 from daily rows only for the global mean), new period}. Inside twice that scatter: repeated. Outside: disclosed, and the state is called "not steady at the pole";
  since the program is bitwise the same, it is then the weather or a drift, not the program.
- A block is one continuation into a folder of its own, because the budget does not go on through a restart. The blocks give the scatter: **se = standard deviation of the 5 block means / √5**.
- `[climatology] heat_budget` and `energy_flux` are output only; both exist and were reviewed. **No Rust code is changed.**

## 2. Regions, layers, terms (`tools/polar_air_budget.py`)

- **Rings**, both hemispheres together: poleward of 80° (**the deciding ring**: item 1's coldest air; 3 rows at T42, 2 at T21), 60–90°, 30–60°, 0–20° (for comparison). Full latitude circles, because only
  there the heating by the winds can be split. Item 1's old night regions are printed with `tools/night_heat_budget.py` as a record.
- **Layers** by σ of the full level: above 0.2; 0.2–0.4 (levels 0.226, 0.266, 0.313, 0.368); 0.4–0.65 (0.433, 0.510, 0.600); 0.65–0.9 (0.696, 0.787, 0.867); below 0.9 (0.930, 0.971, 0.993); column.
- **Terms:** winds (horizontal + σ-advection + adiabatic); boundary layer; longwave; shortwave; convection (item 1 only); condensation; numerics, all together and each alone (truncation, semi-implicit,
  hyperdiffusion, energy fixer, time filter, sponge); storage; residual.
- **Winds split:** heating by the zonal- and time-mean flow (from [v], [T], [ω]), and eddies = winds − mean flow, so the split closes by definition. **Its test:** the eddy part estimated apart from it, from 6-hourly
  products (standing waves and passing eddies, horizontal and vertical). Where |eddies − estimate| exceeds **20 % of the layer's gross warming**, the split of the eddies into standing/passing and horizontal/vertical is not read in that layer; the sum stays.
- **Residual allowed:** 0.01 K/day at any level, as in the T21 budget.

## 3. How large a term must be to count

*Gross warming* of a layer = sum of all its warming terms among mean flow, eddies, boundary layer, longwave, shortwave, convection, condensation, numerics.
- A term **counts** in a layer if it is at least **10 %** of the gross warming and larger than **2.8 se** (95 %, 5 blocks). It **leads** if it is the largest of its sign and at least **50 %** of that sign's sum.
- **Size in kelvin, item 1.** If the ring's outgoing longwave goes with T⁴, warming its column by 9 K needs 9 · 4 OLR/T. With OLR about 150 W m⁻² and T about 235 K (guess, to be replaced by the run's values) that is
  about 23 W m⁻² more heat into the ring. A column total below a ninth of it (1 K) is called too small to matter by itself. Beside it: by what fraction the heat brought by the winds would have to rise.
- **Item 9 is read as the difference 3 bar − 1 bar**, W m⁻² per layer, se added in quadrature. "Gross warming" is then the sum of the terms that rise.

## 4. What each outcome points to (fixed now)

| in the ring poleward of 80° | then | points to |
|---|---|---|
| **N.** Hyperdiffusion alone, or all numerics together, counts in one of the four layers below σ 0.2 | step 4 (ii) | resolution or numerics; the changed run decides |
| N′. only the truncation counts | no run | resolution |
| **R.** Item 9: condensation is ≥ 50 % of the extra gross warming at σ 0.2–0.4 | nothing more, the T42 pair tests it | rain forming on the grid; resolution |
| **W.** The winds are ≥ 50 % of it (item 9), or lead the warming at σ > 0.65 (item 1) | no run; it is said which part leads (mean flow, standing waves, passing eddies) | dynamics; virtual temperature, a finer grid (P11) |
| **B.** Item 1: the boundary layer leads the cooling at σ 0.65–0.9 | no run (R3 of 2026-12-24 showed that more exchange cools the air) | what the ground takes from the air |
| none of them, or two at once | said so | "cause still unknown" |

**Why it does not come down (item 9):** the upward flux of heat by the eddies through σ 0.2, 0.4, 0.65 and 0.9, and the heating by the mean flow below σ 0.4, at 1 and 3 bar. If eddies carry heat *upwards* through
σ 0.65 and σ 0.4 at 3 bar more than at 1 bar (by more than 2.8 se), "lifted by the eddies" is written; if the difference is inside 2.8 se, "never reaches the lower air" (it arrives above it).
If the longwave of the lower layers takes up more than half of the extra heat, that is said too.

The slow case of item 1 is a contrast, not proof.

## 5. Changed runs

**(i) Item 9 at T42, 1 and 3 bar, whatever step 3 shows.** `ks15_p{1,3}_polar_t42.toml`: from the same isothermal start, 3000 days, averages from day 1500 (blocks of 300 days), smoothing time 2.4 h at the smallest scale as at T21.
- **Time step 15 min, both.** With the wind of the saved T42 run at 1 bar (`ks15_rot1_dt5_p2_t42`, 105 m/s: 0.21 at 5 min) the spectral Courant number is 0.84 at 20 min, above the limit of 0.8, and 0.63 at 15 min.
  **So two things change against T21: the grid and the step (20 → 15 min).** Physics and radiation are called every step.
- **Timing (measured, 4 threads, 20 days, without the budget):** 116 s at 1 bar, 126 s at 3 bar: 4.9 and 5.3 h for 3000 days, with the budget perhaps 6 each (estimate). Under the 24 h limit.
- **Read:** D = T_s of the equatorial rows − of the outermost rows (as judged; those rows lie at 85.8° at T21 and 87.9° at T42), and beside it, on equal areas, 0–10° − 80–90°. δ = D(3 bar) − D(1 bar): −5 K in the paper (± 2), +0.1 at T21.
  Error of δ: the larger of 2.8 se of the blocks and half the difference between north and south.

| δ at T42 on both readings | reading |
|---|---|
| ≤ −2.5 K, and the error is smaller than the distance to 0 | the grid (with its step) is a cause: "supported" |
| > −1 K, error below 1.5 K | the grid is not the cause at T42 |
| else | undecided |

  And the excess X = ΔT(σ 0.2–0.4) − ΔT(σ 0.65–1) of the polar ring, 3 minus 1 bar, at T21 and T42. Falls by half or more: the grid places the heat; by less than a quarter: it does not; between: undecided.
  The T42 run's own budget (days 1500–3000) is read with the same table as T21's.
  Which run is judged stays the owner's.

**(ii) Smoothing, only if N holds,** at most two runs, not started before checkpoint 2. One thing changed: `[diffusion] tau` 2.4 h → **12 h** (the value Kaspi & Showman print; five times weaker). SPEC.md §9.8 forbids stronger smoothing as a cure for instability;
weaker smoothing may let noise grow, so a run whose Courant number passes 0.8 or whose energy closure passes 0.3 W m⁻² is not read.
- N holds for item 1: the fast case at T42, 500 days from the restart of day 4000; **control = the step-3 run itself** (same restart, same program). Read on days 4200–4500 of both (3 blocks).
- N holds for item 9: 3 bar at T21, 1500 days from the restart of day 3000; control = the step-3 run; read on days 3300–4500 (4 blocks). If item 1 does not need its run, 1 bar as well. X needs both pressures: with 3 bar alone only the change of the 3-bar profile is read.
- **Reading:** ΔT of the polar ring at σ 0.65–1 between changed run and control. |ΔT| below 2.8 se (both added): not shown. Item 1: ΔT ≥ +2 K and significant: smoothing is part of the cause, share ΔT/9. ΔT ≤ −2 K: the wrong way.
  Item 9: X falls by a quarter or more: part of the cause.

*Added 2026-12-27, after step 3 was read and before any run (ii); the rule above is not changed.* N came out for item 9 only, narrowly, so both runs are item 9's, 3 bar and then 1 bar. The program refuses a restart whose recorded smoothing time differs from the case's, on purpose (overlooked above).
**Ruling on question 323 (coordinator): labelled copies.** `tools/polar_air_runs.sh copies` makes `out/polar_air/tau12/TEST_ONLY_tau12h_NOT_A_CASE_RESTART_ks15_p{1,3}_day3000`: the arrays unchanged (checksums against the originals), in `restart.json` only `config.diffusion.tau` 8640 → 43 200 s.
Originals and the program's check stay as they are; the copies are not in the repository. Cases `ks15_p{1,3}_tau12_t21.toml`; program and control: the frozen program and the blocks of step 3.

**Vertical levels:** set beside the papers' as a fact, no run (P11).

## 6. Order and stops
Step 3: item 9 at 1 and 3 bar, then item 1 fast and slow, then (i) 1 and 3 bar, one after another on 4 threads. Checkpoint 1: step 3 started. Checkpoint 2: step 3 read, before (ii).
Stop and report: a program ends non-zero; the residual passes 0.01 K/day; the Courant number passes 0.8; free disk below 10 GB.

## 7. A second changed run: a shallower boundary layer (added 2026-12-27, before the key exists and before any run)

**Departure from the frozen plan.** Sections 4 and 5 allow existing keys only and give no such run. It is added **by the advisor's decision for the owner, passed on by the coordinator on 2026-12-27**, because the test of a stable column by itself (branch `stable-column`, question 318) found our mixing
near the ground too strong and mostly too deep, and because step 3 showed (after the reading, not as a result) that the boundary layer takes 29 W m⁻² from the polar layer that is too cold in item 1. **Information only.**
**Written after step 3 was seen**, so neither the expectations nor the limits are blind to it.

**Rewritten on 2026-12-27, still before the key exists and before any run** (coordinator's ruling): item 1 runs at **T42 instead of T21**, because the fault and the resolution that is judged are there. The first version (4c0852d) had T21 with a control run of its own;
at T21 the ring's air at σ 0.787 has 234.1–234.5 K against about 236 ± 3 in the paper (its Fig. 13a) and 228.5 at T42, so the air is not too cold there and the fault sits at the ground (225 K). No T21 run, no T21 control. The size limits did not change.

**The change:** Ri_c 0.25 instead of 1 **in the depth of the boundary layer only** (rule H of `stable-column.md`); how fast the mixing weakens in stable air keeps 1. One key, off by default, built and tested in the column on branch `stable-column`, taken in from there. It acts everywhere on the planet, by day too, not only at the pole.
**Whatever comes out, 0.25 is not a repair and not a setting**, neither here nor for Earth. The judged numbers (item 1: night minimum and mean; item 9: equator − pole) are printed with the words "not judged".

**Two facts about the key, written on 2026-12-27 before any run** (from the coordinator, who checked its code):
1. `[boundary_layer] ri_crit_depth = 0.25` makes the layer shallower **also over ground that is warmer than the air**. So a planet's answer is not purely an answer of the night side or of stable air: the day side, the tropics and item 9's pole (ground warmer than its air) are changed as well.
   The whole-planet check below carries this, and **the result will say in these words: "a shallower layer everywhere on the planet", never "less mixing under stable air"**.
2. **A restart does not refuse a changed physics key** (unlike the smoothing time): the program goes on from the old state without a word, and the case file alone decides what runs. So the reading tool compares the settings records of the changed run and its control, and reads nothing unless `ri_crit_depth` (absent → 0.25) is the only difference.

**Program:** copied, not built: `out/polar_air/toyclim_ric` from branch `stable-column`, e098c22, sha256 30ab5918ec0feb8f9b03dddfdd0ef2c267f89ce194a834127eea6cf688f58a30. This branch has no model code of its own. Cases: `ms10_fast_ric_t42.toml`, `ks15_p{1,3}_ric_t21.toml`.

**Runs, one after another:**

| | case, start | days | control | spread of the control |
|---|---|---|---|---|
| 1 | item 1 fast, **T42**, restart of `out/item1_paper/ms10_fast_paper_t42`, day 4000 | 600, 6 blocks of 100, the first left out | step 3, `ms10_fast_polar_t42`, its five blocks | known |
| 2 | item 9, 3 bar, T21, day 3000 | 1500, 5 blocks of 300, the first left out | step 3, `ks15_p3_polar_t21`, blocks 2–5 | known |
| 3 | item 9, 1 bar, T21, day 3000 | the same | step 3, `ks15_p1_polar_t21`, blocks 2–5 | known |

Smoothing, time step, grid and everything else as in the controls. Before run 1 the new program, key off, must repeat the old one bitwise over 5 days from each of the three restarts.

**The windows of item 1 are shifted:** changed run days 4100–4600, control days 4000–4500. The control needs no days to settle, so its first block counts, and no control run is needed. If the planet drifted, the shift would enter Δ;
the control's global T_s differs by 0.05 K between its halves, but the old record of the polar row moves by about 1 K from one 500-day window to the next (night minimum 227.8 → 226.7 K), which is inside the se used here.

**Expectation** (mine unless said otherwise; a direction, no measurement):
- *Item 1:* air at σ 0.65–0.9 **warmer**, ground **colder** (as ordered by the coordinator, and mine too): less heat is taken from that layer and handed down.
- *Item 9:* the polar ground has no stable layer under it, but the scheme still takes heat from σ 0.65–0.9 (9.4 W m⁻² at 1 bar, 6.1 at 3 bar) and gives it to the air below 0.9. So at both pressures: σ 0.65–0.9 warmer, the lowest air and the ground colder, by less than 2 K (guess), more at 1 bar than at 3.
  Hence the difference 3 − 1 bar would hardly change at the ground (at most + 1 K), and the heat at σ 0.2–0.4 stays where it is: **no share expected**.

**What counts as "mixing carries a share".** Δ = changed run − control, ring poleward of 80°, both hemispheres; se from the blocks named above, both runs added in quadrature; significant = beyond 2.8 se.

| item | where | carries a share if | else |
|---|---|---|---|
| 1 | air σ 0.65–0.9 | ΔT ≥ **+2 K** and significant | |ΔT| not significant: "not shown". Significant but under 2 K: "acts, too small to count". ≤ −2 K and significant: "the wrong way" |
| 1 | ground, T_s | ΔT_s ≥ **+2 K** and significant | the same words |
| 9 | excess X = ΔT₃₋₁(σ 0.2–0.4) − ΔT₃₋₁(σ 0.65–1); control 9.0 K | X falls by a **quarter (2.3 K)** or more, significant | the same words |
| 9 | ground: rise of the ring's T_s from 1 to 3 bar; control 5.4 K, paper 8.5 ± 1.4 | it grows by **1 K** or more (a third of what is missing), significant | the same words |

- Air and ground are said separately; "in the air only" does not help the judged ground. For item 1 the size may be set beside the missing 9 K, as "ΔT of 9 K at T42".
- **Known spread of item 1's control** (se of five blocks of 100 days): 0.89 K in the air at σ 0.65–0.9, 0.78 K at the ground. If the changed run scatters alike, **only changes of about 3.5 K in the air and 3.1 K at the ground can be significant**. The 2 K limit is below that: **"not shown" does not mean "no share"**.
- **Known spread of item 9's controls, blocks 2–5** (se of the mean): 1 bar 0.29 K (σ 0.2–0.4), 0.55 (σ 0.65–1), 0.49 (T_s); 3 bar 0.05, 0.10, 0.03. If the changed runs scatter alike, only changes of about 1.9 K in the ground's rise and 1.9 K in X can be significant (X formed in each block first; 2.5 K stood here before, from layers taken as independent); the ground's limit of 1 K is then below what the runs can show, and there "not shown" does not mean "no share".
- After the 3-bar run alone only its own ΔT by layer is given; no share is read before the 1-bar run.
- **Not the pole alone:** if the global mean T_s moves by more than 1 K or evaporation by more than 10 %, the change at the pole cannot be put down to the mixing at the pole, and that is written beside any share.
- The heat budget of the changed runs is printed as in step 3, without a verdict of its own.

**Machine time on 4 threads:** smoothing pair 1.5 h (measured on the controls: 40 min at 3 bar, 49 at 1 bar). Ri_c: item 1 at T42 about 2.5 h for 600 days (measured on the control: 1350 to 1990 s per 100 days), item 9 1.5 h; together about 4 h.
**Reading tool, written before any of these runs:** `tools/polar_air_change.py` (windows, limits and words of sections 5 (ii) and 7). `tools/polar_air_runs.sh` stops after a block whose Courant number, budget residual or energy closure passes the limits of sections 5 and 6, and writes the program's checksum to `done.txt`.

## 8. Result of the T42 pair (item 9; read once on 2026-12-27, no rule above changed)

Runs `ks15_p{1,3}_polar_t42`, days 1500–3000 in five blocks of 300 days, days 0–1500 left out as planned. All 12 blocks rc 0, no stop rule broken (section 6; numbers in `docs/progress.md`, entry "investigation-polar-air, 3"). K; in brackets one se; 3 minus 1 bar:

| | T21 | T42 | error of the T42 value (larger of 2.8 se and half of north − south) | limit | reading |
|---|---|---|---|---|---|
| δ, outermost rows (as judged) | −0.06 (0.43) | **−2.58** (0.28) | 0.80 | ≤ −2.5, error < distance to 0 | met |
| δ, equal areas | −0.07 (0.40) | **−2.59** (0.23) | 0.65 | the same | met |
| excess X | +8.96 (0.39) | **+3.00** (0.32) | 0.90 | falls by half or more | falls by 67 %: met |

- **"The grid (with its step) is a cause: supported."** It passes the limit by only 0.08 K, less than one se: that δ is not zero is firm (9 se), that it is beyond −2.5 K is not. North alone gives −2.45 and −2.48, south −2.71 and −2.70.
- **"The grid places the heat."** This one is not narrow.
- **Table of section 4 on the T42 budget:** N no, N′ no (numerics at most 1.6 % of a layer's extra warming below σ 0.2), R no, **W yes** (eddies 98 % at σ 0.2–0.4, passing ones). One outcome, "dynamics"; the narrow N of T21 does not recur.
- **"Cause still unknown" for item 9** stays the reading of the T21 budget. It now holds for less: one cause is supported, for about half of the paper's −5 K (± 2). The other half has no cause named. Grid and step (20 → 15 min) changed together and cannot be told apart.
- No verdict on item 9; which run is judged stays the owner's.

## 9. Result of the smoothing pair (item 9 at T21; read once on 2026-12-27, no rule above changed)

Runs `ks15_p{1,3}_tau12_t21` (12 h) against `ks15_p{1,3}_polar_t21` (2.4 h), days 3300–4500, four blocks each. No stop rule broken; checks and all numbers in `docs/progress.md`, entry "investigation-polar-air, 4". K, one se in brackets:

| 3 minus 1 bar | control | 12 h | change | 2.8 se | limit | reading |
|---|---|---|---|---|---|---|
| excess X | +9.03 (0.49) | +4.11 (0.29) | **−4.92** (0.57) | 1.59 | falls by a quarter (2.26) | falls by 54 %: **"part of the cause"** |
| T_s of the ring | +5.42 (0.49) | +7.92 (0.23) | +2.50 (0.54) | 1.51 | none for this test | significant, no word of the plan |

- ΔT of the ring's air at σ 0.65–1, changed run minus control: +5.45 (0.23) at 3 bar, +2.88 (0.57) at 1 bar, both significant.
- The limit of 1 K for the ground's rise stands in section 7, for the mixing runs. It is not applied here.
- **It is an answer about the T21 model.** The T21 grid itself puts the heat too high (section 8). The share must not be added to that of the grid: a finer grid also smooths these waves less, so both runs may show one and the same effect.
- No verdict on item 9, and no proposal to change the smoothing.

## 10. One T42 pair with the paper's smoothing (question 325; written 2026-12-27, before any spectrum was looked at and before any run)

Asked by the coordinator: weaker smoothing at T21 brings equator − pole (3 minus 1 bar) to −2.71 K, T42 with its usual smoothing to −2.58. One effect or two, and does the missing half shrink further? **Information only. Neither the spectra nor the pair may be used to choose a setting.**

### 10.1 What the papers print, and what we have
| source | smoothing | time at the smallest scale |
|---|---|---|
| Kaspi & Showman 2015 (arXiv version), p. 4, end of sec. 2.1.2; T42 "mostly", 30 levels (p. 3) | ∇⁸ on vorticity, divergence, temperature | **12 h** |
| Frierson et al. 2006, p. 2552 (table of control values) and p. 2554 | "fourth-order", coefficient 10¹⁶ m⁴ s⁻¹ (so ∇⁴) | not printed; calculated from the coefficient 14 h at T42 |
| O'Gorman & Schneider 2008, p. 3817 | ∇⁸, T42 | not printed |
| Merlis & Schneider 2010 (arXiv version), p. 1–2; T85 | exponential cut-off filter on wavenumbers above 40, **not** ∇⁸ | 1 h |
| Held & Suarez 1994, p. 1828; T21 to T63 | Laplacian to the fourth power (∇⁸) | "always 0.1 days" = 2.4 h |

Ours: ∇⁸ (order 4), 2.4 h, in all cases of items 1 and 9, T21 and T42 alike; no case sets it, it is the default of the code since M0 (d89c8b4). SPEC.md §4.5 gives it "at T42"; `docs/tuning.md` names "HS94 practice", which the paper confirms.
So it comes from a dry test for an Earth-like planet, not from the papers of items 1 and 9, and not from tuning.

**Chosen setting: exactly the paper's, ∇⁸ and 12 h at T42**, by the existing keys `[diffusion] order = 4, tau = "12h"`. It is at the same time "five times weaker". Only the time differs from our control. The paper has 30 levels, we keep 26.

### 10.2 Spectra: how they are judged (`tools/polar_air_spectra.py`)
Data: vorticity and divergence of the restarts, one instant at each block end, 300 days apart (T21: days 3300–4500, 5 instants; T42: 1500–3000, 6). E(l) = kinetic energy of the eddies (m ≥ 1) per total wavenumber, mean over the mass. Checked before: its total repeats the model's own kinetic energy (160.16 against 160.18, 58.58 against 58.59 m² s⁻²). Nothing else was looked at.
- **(A) The tail, every run.** Last three waves against the power law fitted to the middle third of the spectrum (T21 l 7–14, T42 l 14–28), and against the three waves before them. "Energy piles up": above the power law, or higher than the three waves before (beyond 2.8 se). "Cut hard": below a tenth of the power law (with 2.8 se). Else "neither".
- **(B) T21 against T42 with 2.4 h, same pressure, waves l 15–21.** T42 smooths these waves about 230 times less than T21 does (calculated), so it serves as the yardstick; it is no truth. More than twice its energy (with 2.8 se): "too much energy"; less than half: "too little energy"; clearly inside: "within a factor of 2"; else "undecided".
- **Words for T21:** (B) too little and (A) not piling up: **"smoothing too strong"**; (B) too much and (A) not cut hard: **"smoothing too weak"**; (B) within a factor of 2 and (A) neither: "neither"; else "undecided". For T42 there is no finer run, so only the words of (A) are given.

### 10.3 The pair
`ks15_p{3,1}_tau12_t42.toml`, copies of the T42 pair's cases; from labelled copies `out/polar_air/tau12_t42/TEST_ONLY_…` of its restarts of day 3000 (as ruled for question 323); days 3000–4500, five blocks of 300 days, **the first left out**. Program: the frozen one of the control. The restart of each block is kept, so its spectrum can be read by rule (A).
**Control:** the T42 pair, days 1500–3000, five blocks. The control was not continued beyond day 3000, so the windows differ; it showed no drift.
Stop rules of section 6; a run that breaks one is not read.

**Limits.** D and δ as in section 5 (i). C = δ(12 h) − δ(2.4 h); δ(2.4 h) = −2.58 (0.28) K on the judged rows, −2.59 (0.23) on equal areas. Negative: further towards the paper. se from the block means, four runs in quadrature; significant: beyond 2.8 se. In this order, so that only one word can hold:

| C | word |
|---|---|
| not significant, and a change as large as the one at T21 (−2.76 rows, −2.59 areas) lies outside C ± 2.8 se | **"one effect"** |
| significant and C ≤ −1 K | **"more is hidden in the smoothing"** |
| significant, −1 K < C < 0, and smaller than the change at T21 by more than 2.8 se of both (T21: se 0.59, 0.55) | **"the finer grid needs less smoothing help"** |
| everything else, also a significant change away from the paper | "undecided" |

- The word must be the same on both readings (rows, equal areas); otherwise "undecided".
- **What can be significant at all:** if the new blocks scatter like those of the T21 run with 12 h (0.24) or like the control (0.28), se of C is 0.37 to 0.40: only changes from **about 1.0 to 1.1 K** on. So the third word can hardly be reached (it would need se below 0.36, and with the T21 change's own error C above about −0.9),
  and "one effect" cannot tell a change of nothing from one of up to about 1 K, in the lucky case, or nearly 2 K if C itself lies near the limit. The tool prints that range, and C minus the change at T21 with its se.
- **"One effect" is a word for the size, not a proof of the mechanism.**
- **X beside it** (3.00 at 2.4 h): falls by a quarter (0.75 K) or more and significant: "part of the cause at T42"; not significant: "not shown". With an se of about 0.43 only changes from 1.2 K on can be significant.
- Item 9's judged number is printed "not judged". Global T_s and evaporation are printed; no limit.

### 10.4 Spectra read by 10.2 (2026-12-27, after 10.1–10.3 were committed and pushed: 295099a, dc8c751)
| run | (A) last three waves / power law; word | (B) energy at l 15–21 against T42 | words |
|---|---|---|---|
| T21, 2.4 h, 1 / 3 bar | 0.042 / 0.013; cut hard | 0.14 / 0.06; too little energy | **"smoothing too strong"**, both |
| T21, 12 h, 1 / 3 bar | 0.25 / 0.11; neither | 0.80 / 0.64; within a factor of 2 | **"neither"**, both |
| T42, 2.4 h, 1 / 3 bar | 0.12 / 0.069; neither / cut hard | – | "neither" at 1 bar (close to the limit of 0.1), **"cut hard"** at 3 bar |

Energy piles up in no run. No limit of 10.3 and no part of the pair was changed after this. Details: `docs/progress.md`, entry "investigation-polar-air, 5".

### 10.5 Result of the pair (read once on 2026-12-28 by 10.3 and 10.2, no rule changed)
Checks passed: program 8f1fd430… and the cases as committed (295099a), start from the labelled copies, only the smoothing time differs, windows as in 10.3, no stop rule broken.

| C = δ(12 h) − δ(2.4 h), K | value (se) | significant from | word |
|---|---|---|---|
| rows, as judged (not judged here) | −3.56 − (−2.58) = **−0.99** (0.37) | 1.02 | "one effect" |
| equal areas | −3.50 − (−2.59) = **−0.92** (0.28) | 0.77 | "undecided": significant, under 1 K, and not smaller than the change at T21 by enough (1.67, needed 1.73) |
| **both together** | | | **"undecided"** (the words differ) |

- The change goes towards the paper on both readings and in both hemispheres (rows −0.76 north, −1.22 south). On the rows it misses significance by 0.03 K and the size of 1 K by 0.01.
- **X:** 3.00 → 1.13 K, −1.87 (0.35), a fall of 62 %, significant from 0.99: **"part of the cause at T42"**.
- **Spectra, rule (A):** T42 with 12 h: "neither" at both pressures (last three waves 0.82 and 0.63 of the power law). Energy does not pile up; with 2.4 h it was 0.12 ("neither") and 0.069 ("cut hard"). 10.2 names no days for these runs; the five instants of days 3300–4500 were used, as at T21.
- No verdict on item 9, and no setting may be chosen from this.

## 11. Result of the shallower boundary layer (section 7; read once on 2026-12-27, no rule above changed)

What was changed is **a shallower layer everywhere on the planet**. No stop rule broken, windows and controls as in section 7, `ri_crit_depth` (absent → 0.25) the only difference in the settings. Changed run minus control, K, one se in brackets:

| item | where | Δ | significant from | word |
|---|---|---|---|---|
| 1 | air σ 0.65–0.9 | **−6.56** (1.84) | 5.16 | **"the wrong way"** |
| 1 | ground, T_s | **−10.99** (1.16) | 3.24 | **"the wrong way"** |
| 9 | excess X (control 9.03) | −0.96 (0.63) | 1.77 | **"not shown"** |
| 9 | rise of the ground from 1 to 3 bar (control 5.42) | +0.05 (0.61) | 1.71 | **"not shown"** |

- "Not shown" does not mean "no share". For X the limit (2.26 K) could have been seen; for the ground (1 K) it could not.
- Whole planet within the limits (T_s 1 K, evaporation 10 %): item 1 +0.04 K, −6.5 %; item 9 +0.58 K, −4.5 % at 1 bar and +0.44 K, −5.6 % at 3 bar.
- **Expectations of section 7:** item 1's ground colder: yes; its air warmer: **no, colder**. Item 9: air at σ 0.65–0.9 warmer: yes; ground colder: **no, warmer** (+1.46 at 3 bar, significant); no share: none shown.
- No verdict on items 1 or 9; 0.25 is not a repair and not a setting. Item 1 and item 9 at T21 stay "cause still unknown" by section 4.

## 12. Item 1 with weaker smoothing (question 328; written 2026-12-28, before the run)

Decided through the advisor (28 Dec 04:25). **Information only: one run, no further value, no verdict on item 1, no setting.** It is written after item 9's answers (sections 9 and 10.5) and the mixing run (section 11) were seen.

**The change:** `[diffusion] tau` 2.4 h → 12 h at the smallest scale, order ∇⁸ as before; nothing else. Case `ms10_fast_tau12_t42.toml`, runner `tools/polar_air_smooth_item1.sh`, reading tool `tools/polar_air_smooth_item1.py`.
**12 h is not the paper's filter.** Merlis & Schneider 2010 (arXiv version, p. 2) use an exponential cut-off that acts on wavenumbers above 40 only, with 1 h at the smallest scale, at T85. At T42 it would touch almost no wave. **So "not shown" says nothing about the paper's own filter**, and "a share" would not say that the paper's filter gives the same.

**Run:** the frozen program of the control (sha256 8f1fd430…); start from a labelled copy of the control's restart of day 4000 (`out/polar_air/tau12_item1/TEST_ONLY_…`), 600 days in six blocks of 100, the first left out; 10 min step. **Control:** `ms10_fast_polar_t42`, days 4000–4500, five blocks.
**Windows as in section 7** (4100–4600 against 4000–4500). I see no reason against them: the slab is 1 m deep and settles in about three weeks (estimate), and the shift of 100 days is the one used there.
**Stop rules:** Courant number above 0.8, budget residual above 0.01 K/day, energy closure beyond 0.3 W m⁻², return code, checksum of program or case, less than 10 GB free. A run that breaks one is not read.

**Limits, taken over from section 7** (ring poleward of 80°, both hemispheres, Δ = changed − control, se of both in quadrature, significant beyond 2.8 se):

| rows: air σ 0.65–0.9; ground T_s | word |
|---|---|
| Δ ≥ +2 K and significant in the air **or** at the ground | **"a share"** |
| a significant cooling | **"the wrong way"** |
| else | **"not shown"** |

- Air and ground are also said separately, in the words of section 7 (there also "acts, too small to count" for a significant change under 2 K; the common word is then "not shown").
- *Mine, not in the order:* if one row is a share and the other the wrong way, both are named and no common word is chosen.
- **What can be significant:** if the new run scatters like the control (0.89 K air, 0.78 K ground), changes from 3.5 K in the air and 3.1 K at the ground; the mixing run needed 5.2 and 3.2. So **"not shown" does not mean "no share"**.
- If the planet's mean T_s moves by more than 1 K or evaporation by more than 10 %, that is written beside the word, as in section 7.

**Beside the rows, as information, no limit:** night-side mean and minimum ("not judged"), planet's mean T_s, equator, the winds' share of the ring's heat by layer, spectra by rule (A) of 10.2 (T42, no finer run; instants: block ends of days 4200–4600 against 4100–4500, five each),
energy made in the air with sign from the records and by `made_energy_restart.py` of branch `investigation-dry-planet`.

### 12.1 Result (read once on 2026-12-28, limits and tool as committed in 20a8c25)
No stop rule broken; checksums, start, windows and the one changed setting as planned. K, one se in brackets:

| row | 2.4 h | 12 h | Δ | significant from | word |
|---|---|---|---|---|---|
| **air** σ 0.65–0.9 | 229.35 (0.89) | 230.12 (0.34) | **+0.77** (0.95) | 2.67 | **"not shown"** |
| **ground** T_s | 233.54 (0.78) | 233.19 (0.61) | **−0.35** (0.99) | 2.78 | **"not shown"** |
| common word | | | | | **"not shown"** |

- **"Not shown" does not mean "no share":** not excluded are changes from −1.9 to +3.4 K in the air and from −3.1 to +2.4 K at the ground, so a share of 2 K is possible in both. A change as large as the missing 9 K is excluded.
- **12 h is not the paper's filter,** so this says nothing about that filter.
- Whole planet within the limits: T_s −0.30 K, evaporation 0.0 %.
- No verdict on item 1, no setting; "cause still unknown" stays.

## 13. The judged cases of items 1 and 9 against their papers (reading only, 2026-12-28)

No run, no build, nothing changed. "Ours" = the saved configuration (`meta.json`) of the judged runs, with the code where the configuration says nothing.
Papers: M&S = Merlis & Schneider 2010 (arXiv:1001.5117v1, its pages); OGS = O'Gorman & Schneider 2008 (journal pages), to which M&S p. 2 refers for everything but the radiation;
KS = Kaspi & Showman 2015 (arXiv:1407.6349v2, its pages). "Not stated" = not found in the paper. An earlier table for item 1 with code lines: [merlis_schneider2010.md](../papers/merlis_schneider2010.md).
Numbers in brackets (1.1 …) lead to the list of tests under each table. No size of effect is given for what was never tested.

### 13.1 Longwave: grey in both, as in the papers
**Both judged pairs use the papers' own grey longwave (`scheme = "gray"`), not the model's own.** So a new longwave would not touch these two gates while their cases stay as they are; SPEC.md §9 even prescribes `scheme = "gray"` for item 1.
(For item 9 SPEC.md does not name the scheme; the case follows the paper.)

### 13.2 Item 1: `out/item1_paper/ms10_{fast,slow}_paper_t42` (program fa0f6a2)

| what | paper | ours (judged case) | |
|---|---|---|---|
| longwave | grey, τ = τ0 (p/p0)⁴ + 1.2 (p/p0), τ0 = column vapour / 980 Pa, p0 10⁵ Pa (M&S p. 3, eqs. 2.2, 2.3) | the same form; vapour factor 0.01001 against g/980 = 0.010006 | same |
| shortwave at the top | 1367 W m⁻² · max(0, cos φ cos(λ − 270°)), no daily cycle (M&S p. 2, eq. 2.1) | the same | same |
| shortwave in the air | S exp(−0.22 σ²), no slant (OGS p. 3817, eq. 3) | the same | same |
| clouds | no radiative effect (M&S p. 2) | none | same |
| convection, scheme | relaxation to a moist adiabat, humidity 70 % (M&S p. 2); 2 h, "shallower", drying time lengthened where drying outweighs warming (OGS p. 3817) | the same | same |
| convection, buoyancy | the vapour's weight counts (Frierson 2007 p. 1962, the scheme M&S cite) | compares temperatures only | **differs** (1.1) |
| condensation | at 100 %, no re-evaporation, nothing kept in the air (OGS p. 3817, M&S p. 2) | the same | same |
| latent heat | vapour–liquid only, constant, 2.5·10⁶ J/kg; exact humidity–pressure relation (OGS p. 3816–3817) | the same | same |
| weight of water vapour in the dynamics | included (OGS p. 3817) | left out | **differs** (1.1) |
| transport of water vapour | finite-volume scheme (OGS p. 3817) | semi-Lagrangian, with a global correction | **differs** (1.2) |
| boundary layer, type | k-profile like Troen & Mahrt 1986, height computed (OGS p. 3817) | k-profile, height computed, after Frierson et al. 2006 | same type |
| — its critical Richardson number and surface-layer fraction | not stated | 1.0 and 0.1 | not stated (1.7) |
| surface exchange, roughness | 5·10⁻³ m wind, 10⁻⁵ m heat and vapour (M&S p. 2) | the same | same |
| — law with stability | "Monin–Obukhov", no formula (OGS p. 3817) | Louis 1979 | not stated (1.8) |
| — gustiness | "additive", 1 m/s, no formula (OGS p. 3817) | 1 m/s, added in squares | not decidable from print (1.8) |
| ocean | slab of 1 m, no heat transport (OGS p. 3816), albedo 0.38 (M&S p. 2) | the same | same |
| — heat capacity of its water | not stated | 4.0·10⁶ J m⁻³ K⁻¹ | not stated |
| ice, snow | only vapour–liquid; one albedo everywhere (M&S p. 2) | sea ice off, no snow | same |
| rotation | 7.292·10⁻⁵ s⁻¹ and 1/365 of it (M&S p. 3) | 7.29197·10⁻⁵ and 1/365 | same |
| orbit | eccentricity 0, obliquity 0 (M&S p. 2) | the same | same |
| gravity | 9.8 m s⁻² in an estimate only (M&S p. 3) | 9.80616 | same |
| radius, R_d, c_p, mean surface pressure | not stated | 6371.22 km, 287.04, 1004.8, 10⁵ Pa | not stated |
| grid | T85 (M&S p. 2) | T42 | **differs** (1.3) |
| levels | 30, unequal; their places not stated (M&S p. 2) | 26 | **differs** (1.4) |
| smoothing | exponential cut-off on wavenumbers above 40 only, 1 h at the smallest scale (M&S p. 2) | ∇⁸ on all wavenumbers, 2.4 h at the smallest scale | **differs** (1.5) |
| — during the run | adjusted in the first 3000 days (M&S p. 3) | constant | **differs** (1.6) |
| sponge at the top, energy fixer, time step | not stated | winds above σ 0.02 braked in 1 day; fixer on; 10 min (fast), 15 min (slow) | not stated |
| length, window | 4000 days, last 500 averaged (M&S p. 3) | the same | same |
| start | not stated for M&S (OGS p. 3817, for their own runs: isothermal at rest) | Jablonowski–Williamson state, disturbed | not stated |
| the judged number, night | "does not fall below ∼240 K" (M&S p. 1, abstract); how it was taken: not stated; Fig. 1 (p. 4) has contours every 10 K | coldest single grid point of the night side in the 500-day mean; pass from 237 K | not stated |
| the judged number, rain | slow: ≥ 40 mm/day around the subsolar point (M&S p. 4); fast: largest near 15° (p. 11) | largest grid point of the 500-day mean | not stated how taken |

**Were the differences tested?** Names are entries of `docs/progress.md`.
- **1.1 Weight of water vapour (dynamics and convection): never tested** (P11, the owner's).
- **1.2 Transport of vapour: never tested.**
- **1.3 T85: never tested.** T21 → T42 was run (2026-12-23 (4)): fast night minimum 213.6 → 227.8 K, slow 238.4 → 238.5 K; no word was fixed, and the fast pair's step changed too (20 → 10 min).
- **1.4 30 levels: never tested** in this case.
- **1.5 The paper's cut-off: never tested.** Another change, our ∇⁸ at 12 h, fast case: "not shown" (investigation-polar-air, 9).
- **1.6 Adjusting the smoothing during the run: never tested.**
- *Not stated in print, but looked at:* **1.7** shallower boundary layer (critical number 0.25, depth only), fast: "the wrong way" (investigation-polar-air, 6). **1.8** stronger gustiness (6.3 m/s), fast at T21: "undecided" (2026-12-24, runs R2 and R3); the additive form itself never;
  Frierson's exchange law, only by a calculation with the air held fixed, +0.8 K at the pole (2026-12-23 (14), corrected 2026-12-24), not confirmed with free air.

### 13.3 Item 9: `tcm-wt-physfix/out/bench/ks15_p{1,3}_p2` (program 5ab9daf; cases `ks15_p{1,3}_iso_p2_t21.toml`)

| what | paper | ours (judged case) | |
|---|---|---|---|
| longwave | grey, τ = [0.2 σ + 0.8 σ⁴][8.4 + (2.2 − 8.4) sin²θ] (KS p. 3, eq. 8), unchanged with pressure (p. 12) | the same | same |
| — Stefan–Boltzmann constant | 5.6734·10⁻⁸ (KS p. 3) | 5.670374·10⁻⁸ (−0.05 %) | **differs** (9.1) |
| shortwave at the top | S0/4 [1 + 1.2/4 (1 − 3 sin²θ)], S0 1360 (KS p. 4, eq. 10) | the same | same |
| shortwave in the air | factor exp(−0.08 σ²), straight down (KS p. 4, eq. 10) | exp(−0.08 σ²/0.5): a slanted path, twice as long | **differs** (9.2) |
| clouds | none (KS p. 3) | none | same |
| convection | none in the pressure runs (KS p. 12) | none | same |
| condensation | at 100 % (KS p. 4); re-evaporation not stated | at 100 %, none | same / not stated |
| saturation | q = R_d e/(R_v p), e with 2.5·10⁶, 461.5, 610.78 Pa, 273.16 K (KS p. 4, eq. 16) | the same | same |
| latent heat | vapour–liquid only (KS p. 4) | condensate below 0 °C partly ice, with the heat of freezing (3.34·10⁵ J/kg); snow is 1.1 % (1 bar) and 0.2 % (3 bar) of the global precipitation at the ground, measured | **differs** (9.3) |
| weight of water vapour in the dynamics | included (KS p. 3, eqs. 3 and 5) | left out | **differs** (9.4) |
| transport of water vapour | equation only (KS p. 4, eq. 15) | semi-Lagrangian | not stated |
| boundary layer | "similar to Frierson et al. (2006)" (KS p. 4) | k-profile after the same paper | same type |
| surface exchange, roughness | 5·10⁻³ m wind, 10⁻⁵ m heat and moisture (KS p. 4) | the same | same |
| — law with stability | "Monin–Obukhov", other papers cited, no formula (KS p. 4) | Louis 1979 | not stated (9.9) |
| — gustiness | "additive", 1 m/s, no formula (KS p. 4) | 1 m/s, added in squares | not decidable from print |
| ocean | slab of 1 m, no transport, albedo 0.35 (KS p. 4) | the same | same |
| — heat capacity of its water | 3989 · 1035 = 4.13·10⁶ J m⁻³ K⁻¹ (KS p. 4) | 4.0·10⁶ (−3 %) | **differs** (9.1) |
| ice, snow on the ground | none (KS p. 3) | sea ice off; falling snow melts in the slab and costs it heat | see latent heat (9.3) |
| surface pressure | 1 and 3 bar, all else as the reference (KS p. 12) | the same | same |
| R_d, c_p | 287, 1004 (KS p. 3) | 287.04, 1004.8 (+0.02 %, +0.08 %) | **differs** (9.1) |
| radius, rotation, gravity | Earth's; values not stated | 6371.22 km, 7.292·10⁻⁵ s⁻¹, 9.80616 | same |
| orbit | perpetual equinox, alike in both hemispheres (KS p. 3–4) | the same, no daily cycle | same |
| grid | "mostly" T42, finer for small eddies; not said run by run (KS p. 3) | T21 | **differs** (9.5) |
| levels | 30; middle of the top one at 0.46 % of the surface pressure (KS p. 3) | 26; at 0.24 % | **differs** (9.6) |
| smoothing | ∇⁸, 12 h at the smallest scale (KS p. 4) | ∇⁸, 2.4 h | **differs** (9.7) |
| sponge at the top | above the boundary layer ∇⁸ is "the only frictional process" (KS p. 4) | winds above σ 0.02 braked in 1 day | **differs** (9.8) |
| energy fixer, time step | not stated | fixer on, 20 min | not stated |
| length, window | at least 1500 days, then at least 1500 averaged (KS p. 3) | 3000 days, last 1500 | same |
| start | not stated | isothermal 280 K with small noise | not stated |
| the judged number | equator-to-pole difference of surface temperature against pressure (KS p. 13, Fig. 15c); which latitudes: not stated; no numbers printed, read off as 42 → 37 K (± 1–2) | two rows beside the equator (± 2.8°) minus the two last rows (± 85.8°), both hemispheres, 1500-day mean; judged by the sign of 3 minus 1 bar | not stated how taken |

**Were the differences tested?**
- **9.1 Constants (Stefan–Boltzmann, R_d, c_p, slab water): never tested.**
- **9.2 Path of the sunlight: never tested in item 9.** The changed input, by arithmetic, is not small: the air takes 14.8 % of the downward sunlight instead of 7.7 %, and the planet absorbs 238.6 instead of 230.1 W m⁻². What that does to the judged number is not known.
- **9.3 Freezing and snow: never tested in item 9.**
- **9.4 Weight of water vapour: never tested** (P11, the owner's).
- **9.5 Grid, T21 → T42** (with the step 20 → 15 min): "the grid (with its step) is a cause: supported", narrowly (investigation-polar-air, 3). 3 minus 1 bar: −0.06 → −2.58 K.
- **9.6 30 levels, height of the top: never tested** in this case.
- **9.7 Smoothing, 12 h.** At T21, excess heat high up: "part of the cause" (investigation-polar-air, 4). At T42: equator − pole "undecided" (−2.58 → −3.56 K), excess heat "part of the cause at T42" (investigation-polar-air, 7).
- **9.8 Sponge: never tested** in this case.
- *Not stated in print, but looked at:* **9.9** exchange law, by a calculation with the air held fixed: at most 0.4 K at the pole (2026-12-23 (14)); shallower boundary layer: "not shown" (investigation-polar-air, 6).

### 13.4 Two things seen while reading (for the coordinator; nothing changed)
- **9.2 and 9.3 could be set as printed by keys that exist now** (`sw_path = "vertical"`, `phases = "vapour_liquid"`). The same two differences were corrected in item 1 on 2026-12-22/23 (D1, D2 there). Item 9's runs are older (2026-12-18) and were not corrected.
- **Item 9's judged pair has no recorded equilibrium test.** SPEC.md §9.5.2 wants climatologies for gates from equilibrated runs only: trend of the last 10 annual means of T_s below 0.02 K/yr and net flux at the top within 0.3 W m⁻² of the closure residual. The runs are 8.2 years long with 7 saved rows, so `tools/equilibrium.py` cannot test them.
  By hand from the runs that repeat them exactly (`out/item9/ks15_p*_flux_t21`, a snapshot every 100 days) and their continuation to day 4500: net flux minus residual **−0.012** and **−0.011** W m⁻² (days 1500–3000, inside 0.3);
  trend **+0.012 ± 0.013** (1 bar) and **+0.022 ± 0.016** K/yr (3 bar) over days 1500–4500. So nothing shows that they are unsettled, but the trend part of the rule is **not shown** to be met. The south pole at 3 bar was already "not steady at the pole" (investigation-polar-air, 2).

## 14. Item 9 with the paper's sunlight (question 330; written 2026-12-28, before the runs)

Decided through the advisor (28 Dec 10:25). **Information only: no status, no re-judging, no setting, whatever the runs show.** Reason: section 13.3, rows 9.2 and 9.3.

**What this does to the week's earlier results.** Every difference found this week for item 9 (grid, smoothing, mixing; sections 8 to 11) was measured between two runs with the same wrong sunlight. **They hold as differences. The distance to the paper is known only after R2.** The −3.6 K of section 10.5 "inside the paper's range" was not in the paper's set-up.

### 14.1 The runs
| pair | runs, 1 and 3 bar | control | changed keys, nothing else |
|---|---|---|---|
| **R1** | `ks15_p{1,3}_sun_t21` (T21, 2.4 h) | `ks15_p{1,3}_polar_t21` | `sw_path = "vertical"` |
| **R2** | `ks15_p{1,3}_sunliq_t42` (T42, 12 h) | `ks15_p{1,3}_tau12_t42` | `sw_path = "vertical"` **and** `phases = "vapour_liquid"` |

- R2 changes two things at once: it says how far we are from the paper in the paper's set-up (still 26 levels, no weight of water vapour, our sponge), **not which change did it**.
- Program 8f1fd430…, the one of the controls. Days 3000–4500, five blocks of 300 days. Runner `tools/polar_air_sunlight.sh`, reading tool `tools/polar_air_sunlight.py`, checksums `tools/polar_air_sunlight.sha256`.
- **Start: the control's own start state of day 3000**, in labelled copies `out/polar_air/sunlight/TEST_ONLY_…`. For R2 that is the T42 state of day 3000 from which the 12 h control itself started, not the control's end (day 4500). Reason: new run and control then have the same start, the same days and the same blocks.
  The price: R2's first block must settle to the smoothing as well as to the sunlight; the control's first block did the same, and it is left out in both.
- **Checked before the start.** (a) The copies: 222 arrays equal by sha256, only the named keys differ in the settings record. (b) **Frozen water in the state: there is none.** The state holds vapour only; condensate falls out within the step, and snow on the ground, sea ice and snow on ice are 0 everywhere. So nothing has to be converted, and the program accepts the state (it refuses one with ice or snow).
  (c) Three days from each copy: rc 0; residual of the heat budget at most 9e-13 K/day; energy closure 0.14 / 0.20 (R1, control's usual size) and 0.05 / 0.06 W m⁻² (R2); snowfall exactly 0 in R2. (d) The saved settings of these tests against the controls': only the keys of the table differ. (e) Absorbed sunlight 230.15 W m⁻² in all four, as calculated from the paper's formula (control 238.6).
- **Stop rules as in section 12.** A run that breaks one is not read; its partner may end, the next pair is not started. No extension without asking.
- Code review of runner and reading tool before the start: two findings, both fixed (going on after an interruption; the ring's temperatures at each pressure, north and south apart). No limit was touched by it.

### 14.2 Settling rule (decided before the start)
- The first block is always left out. **The second is left out too** if its judged difference δ (rows, 3 minus 1 bar) lies more than two errors of the last three blocks from their mean. "Error" = standard error of the mean of the three (their scatter / √3), as everywhere in this plan. All five blocks are printed.
- The control is read over the same days as the new pair. *Mine:* the order does not say it.
- **R2: trend of the planet's mean T_s** over the kept blocks (straight line, each pressure alone) beyond ±0.02 K/yr in either run: **"not settled"**, numbers printed without a reading. For R1 the trend is printed, without a consequence.
- *Tried on the controls, which are settled:* the rule leaves out the second block in both, so it also fires by chance; it costs data and does no harm. With the control read as if new, R2's trend is −0.005 and +0.004 K/yr (se 0.004), so 0.02 can be seen.

### 14.3 Limits and words
δ = equator less pole, 3 minus 1 bar; C = δ(new) − δ(control); se from the block means, four runs in quadrature; significant beyond 2.8 se. Limits (1 K, a quarter of X) from section 10.3. Its words speak of smoothing, so C gets these:

| C, on rows and on equal areas alike | word |
|---|---|
| significant and ≤ −1 K | **"towards the paper"** |
| significant and ≥ +1 K | **"away from the paper"** |
| significant, under 1 K | "acts, too small to count" |
| not significant | **"not shown"** |
| the two readings give different words | "undecided" |

- **X, the excess heat high up:** falls by a quarter or more of the control's and significant: **"a share"** (rule of section 9; used for R2 as well); a rise as large: "the wrong way"; significant but smaller: "acts, too small to count"; else "not shown".
- **R2 only, δ against the paper's −5 (± 2):** δ ± 2.8 se wholly within −7 to −3: "inside the paper's range"; wholly outside: "outside"; else "at the edge". Both readings must agree, else "undecided". This is a distance, not a verdict.
- **What can be significant** if the new blocks scatter like the controls': C from about 1.9 to 2.2 K in R1 (with three blocks) and from 0.4 to 0.8 K in R2; X from about 2.4 K in R1 (a quarter is 2.2) and 0.7 K in R2 (a quarter is 0.3). So R1 is blind to changes of δ of 1 to 2 K, and **"not shown" does not mean "no effect"**.
- Beside it, no limit: planet's mean T_s, absorbed sunlight, sunlight at the ground, evaporation, ground and air of the ring, north and south apart.

### 14.4 Expectation (a guess, written before the runs)
- **The planet gets colder,** by about 2.6 K (estimate: 8.5 W m⁻² less absorbed, 3.2 W m⁻² per K), and by about the same at both pressures, because the change of the sunlight is the same in W m⁻² at 1 and 3 bar.
- **δ and X change little: "not shown" in R1,** for the same reason: what is equal at both pressures drops out of 3 minus 1 bar. In R2 also little; freezing concerns about 1 % of the precipitation.

### 14.5 Result of R1 (read once on 2026-12-28, tool and limits as in faafd0b; R2 not read)
No stop rule broken, checksums as committed, `sw_path` the only changed setting. The settling rule **kept** the second block: days 3300–4500, four blocks, in all four runs. K, one se in brackets; 3 minus 1 bar:

| | control | paper's sunlight | change | significant from | not excluded | word |
|---|---|---|---|---|---|---|
| δ, rows (not judged) | +0.06 (0.53) | +0.58 (0.74) | **+0.52** (0.91) | 2.55 | −2.0 to +3.1 | "not shown" |
| δ, equal areas | +0.04 (0.50) | +0.53 (0.65) | **+0.49** (0.82) | 2.29 | −1.8 to +2.8 | "not shown" |
| both together | | | | | | **"not shown"** |
| excess X | 9.03 (0.49) | 9.10 | **+0.07** (0.85) | 2.38 | −2.3 to +2.5 | **"not shown"** |

- **"Not shown" does not mean "no effect":** at T21 a fall of δ by up to 2.0 K, or of X by up to 2.3 K (a quarter), is not excluded. A fall of δ by the paper's whole 5 K through the sunlight alone is excluded.
- **Expectations of 14.4:** δ and X little changed: nothing against it, but R1 could not see 1 or 2 K. Colder at both pressures by about the same: yes, but by **0.94 K (3 bar) and 0.81 K (1 bar), not 2.6: my estimate was three times too large.**
- No verdict, no status, no setting. The distance to the paper waits for R2.

### 14.6 Result of R2 (read once on 2026-12-28, tool, cases and limits unchanged since faafd0b)
No stop rule broken, checksums as committed, `sw_path` and `phases` the only changed settings. The settling rule **kept** the second block (days 3300–4500, four blocks, all four runs). **Settled:** trend −0.014 (0.010) K/yr at 3 bar, +0.001 (0.011) at 1 bar (limit 0.02).
K, one se in brackets; 3 minus 1 bar:

| | control (12 h) | new | change | significant from | not excluded | word |
|---|---|---|---|---|---|---|
| δ, rows (not judged) | −3.56 (0.23) | **−3.08** (0.18) | **+0.48** (0.29) | 0.81 | −0.3 to +1.3 | "not shown" |
| δ, equal areas | −3.50 (0.15) | **−3.13** (0.11) | **+0.37** (0.18) | 0.52 | −0.1 to +0.9 | "not shown" |
| both together | | | | | | **"not shown"** |
| excess X | 1.13 (0.15) | 2.32 (0.19) | **+1.19** (0.24) | 0.67 | +0.5 to +1.9 | **"the wrong way"** |

- **Against the paper's −5 (± 2): "at the edge of the paper's range"** on both readings, 1.9 K from its middle. The control, by the same rule and as information only: rows "at the edge", equal areas "inside", so "undecided".
- **In the set-up nearest to the paper that we have, about three fifths of the paper's change is there** (−3.1 of −5, and the 5 is itself a reading with ± 2). The corrected sunlight and phases did not bring us nearer; a fall of δ by more than 0.3 K through them is excluded.
- **X doubles**, because the high polar air cools less at 3 bar (−1.57) than at 1 bar (−2.53). It stays far below the 9 K of T21.
- **Guess of 14.4 against the outcome.** Colder by about 2.6 K: **no, 0.90 (3 bar) and 0.73 (1 bar)**; about the same at both: nearly. δ little changed: yes, by the frozen word. **X little changed: no.** The reason I gave, that what is equal at both pressures drops out, does not hold for the high air.
- **R1 and R2 cannot be taken apart.** R1 changed the sunlight only, at T21 with 2.4 h; R2 the sunlight **and** the phases, at T42 with 12 h. Both changed δ by about +0.5 K, "not shown" in both. X: +0.07 (0.85) and +1.19 (0.24); they differ by 1.12 (0.88), not significant. Which part comes from sunlight, phases, grid or smoothing is not known.
- No verdict on item 9, no status, no setting.
