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

**Vertical levels:** set beside the papers' as a fact, no run (P11).

## 6. Order and stops
Step 3: item 9 at 1 and 3 bar, then item 1 fast and slow, then (i) 1 and 3 bar, one after another on 4 threads. Checkpoint 1: step 3 started. Checkpoint 2: step 3 read, before (ii).
Stop and report: a program ends non-zero; the residual passes 0.01 K/day; the Courant number passes 0.8; free disk below 10 GB.
