# The made energy: a temperature smoothing that keeps it (owner's decision 3 of 2026-12-28; questions 332, 350–354)

Branch `energy-smoothing-repair`, 2026-12-28. **Built, off by default; stages A and B done (section 6c), the Earth not yet.** Built and judged at today's 2.4 h, apart from the 12 h question (332).
Kinds of numbers: *measured* = from saved states or records; *estimated*; *guessed*. All offline numbers: `tools/energy_smoothing_forms.py` (no code review yet; it is due before it scores a run).

## 1. What is wrong today
The smoothing keeps the mean of T on every σ level. Energy is the mean of p_s · T. Where the smoothed-away part of T goes together with p_s, heat appears or is lost, and nothing gives it back (found on 2026-12-27; branch `investigation-dry-planet`, plan section H).
In formulas: per σ level the step adds dT = (D − 1)(T − R), R the fixed profile at σ p_s, D the damping factor. The energy made is c_p/g · Δσ · ⟨p_s dT⟩, and only ⟨dT⟩ is zero.

## 2. The form
**Source: Becker and Burkhardt (2007), Nonlinear Horizontal Diffusion for GCMs, Mon. Wea. Rev. 135, 1439–1454, doi 10.1175/MWR3348.1** (copy of the DLR repository, elib.dlr.de/48319; read; eqs. 36 and 38 checked on the page image).
- p. 1443, eq. (36): what must hold on every model layer, ∫ df Δp_l q_l = 0.
- p. 1443, eq. (38): it holds if the heat diffusion is written as **q_l = c_p Pr⁻¹ (Δp_l)⁻¹ ∇_η · (Δp_l K ∇_η T_l)**.
- p. 1444, eqs. (50), (51): against the usual form this adds one term, q₃ = c_p Pr⁻¹ (Δp_l)⁻¹ K Δb_l ∇T_l · ∇p_s. On σ levels Δb_l / Δp_l = 1/p_s, so it is K ∇T · ∇ln p_s.
- p. 1444: they call it similar to Gordon and Stern (1982, eqs. 49 and 56) for σ coordinates (not read; doi unknown to us). **And they warn:** it is "questionable whether application of any horizontal diffusion is reasonable in regions of steep orography".
- p. 1450: their runs without hyperdiffusion made about a hundredth of 2 W m⁻²; **with an ordinary hyperdiffusion added or in its place, 0.19 and 0.38 W m⁻²**, the size of ours.

**For our ∇⁸, written as a flux.** Every smoothing step is the divergence of some flux. Solve ∇²G = dT for G (a division by −l(l+1)/a², exact), then

  **dT_new = dT + ∇ln p_s · ∇G**, so p_s dT_new = ∇ · (p_s ∇G), and its global mean is zero on every level.

- **What is the paper's and what is ours.** The paper's: the weighting with Δp and the proof. **Ours: putting the flux ∇G of the hyperdiffusion in the place of K∇T, and keeping the reference profile R inside dT.** The paper has only the ordinary ∇² and lets it fade out between η = 0.5 and 0.75 because of mountains (section 4b); we smooth down to the ground, as today, and R takes care of the mountains. No model we read combines the two. The proof does not depend on what G is.
- **Any gas, gravity, relief, smoothing time and order:** the term contains only p_s and the step itself; no constant and nothing of Earth. It uses the damping factor as it is. *Limit:* σ levels (ours are; hybrid levels would need Δb/Δp).
- **Where:** after today's smoothing of T in `primitive/mod.rs`, with p_s of the same time level, before the wind's heat is returned.
- **Key:** `[diffusion] conserve_energy = true`, default `false`. It works with `temperature = "pressure"` and `"sigma"`.

**What it does not do**
- It does not touch the wind part: heat returned with p₀ in place of p_s (−0.005 to +0.04 W m⁻², largest at fast rotation). That is another repair.
- It does not explain the rest of −0.06 to +0.03 (land worlds to −0.12).
- A global fixer is not part of it.

## 3. The other form, CAM's, does not keep energy
The order named "the better pressure-surface correction". CAM 3.0 (NCAR/TN-464, p. 25, eqs. 3.80–3.84; p. 39–40, eqs. 3.193–3.196) takes the local dT/dp in place of a fixed profile. The text calls it "partial", names the neglected terms (eq. 3.79) and claims no conservation; CAM closes the sum with a fixer. Those neglected terms are as large as our made energy.
**Measured** by repeating the last smoothing step of saved states with each form, W m⁻², + = made:

| state | today | CAM's | **flux form** |
|---|---|---|---|
| high land, T21, 10 states (days 90–180) | +0.320 | **+0.598** | **−0.0001** |
| the same land × 0.15, 8 states | +0.102 | −0.055 | 0.0000 |
| no land, KS15 rotation 1, T21 | +0.103 | +0.003 | 0.0000 |
| no land, 3 bar, T21 | +0.267 | −0.063 | 0.0000 |
| no land, rotation 4, T21 / T42 | +0.365 / +0.366 | +0.324 / +0.222 | 0.0000 |
| Earth T42, prescribed sea, 2 states | +0.016, +0.028 | +0.130, +0.200 | 0.0000 |
| Earth slab T21, 2 runs | +0.107, +0.030 | +0.210, −0.011 | −0.0001, 0.0000 |
| Earth T42 with 12 h | +0.012 | +0.022 | 0.0000 |

- The flux form is not exactly zero because the product is cut at the model's truncation. The sum of the sizes over all levels is at most 0.0004.
- **The added term is small:** 0.2 to 2 % of today's smoothing (rms), at most 0.6 K per day in any cell, against 4 to 17.
- **Stability of the smoothing alone** (full matrix, p_s held; high land T21 and Earth T42): no growing mode at 12 h, 2.4 h, 10 min or 1 s, also with relief three times steeper (p_s ratio 8.5). Largest gain within one step 1.0002 at 2.4 h or 12 h and 1.04 at 1 s. The model as a whole is not tested by this.

**Expected in the model** (*estimated:* recorded closure less today's part): high land +0.30 → −0.03; no land +0.12 → +0.02; Earth T21 +0.11 → about 0; **Earth T42 −0.018 → −0.03 to −0.05.** So on Earth T42 the number gets a little *larger*: today two small faults partly cancel there.

## 4. Pass rule (written before the build)
**FROZEN 2026-12-28, before any build, with the coordinator's decisions on 350 and 351** (flux form; stability rows B10; B7 decides; one false word).
**Every row of A, B and C must hold. Otherwise NOT PASSED, with the numbers** (one exception, "UNDECIDED", in C2). A missed row is reported at once and nothing is adjusted.
**Since A0 was missed, the final word can never be a bare "PASSED".** If all else holds it reads: **"all rows hold except A0 as first written; A0b holds"** (coordinator, question 353, 2026-12-28). Even that switches nothing on; that is the owner's. Each stage starts only when the one before holds. No limit is changed later.
"Today" = the trial of the row on the unchanged model.

### A. Tests of the scheme, before any 3-D run
The smoothing has no column; the layer on the sphere takes the place of the column test.

| row | limit | today |
|---|---|---|
| A0 the identity as a test in the Rust code: on the grid, before the product is cut at the truncation, the mean of p_s · dT_new, over the mean of its size | ≤ 1e-9 | about 0.0067 with today's form, **fails** (own check of the coordinator: 6e-13 with the new one). **MISSED on 2026-12-28: 2.3e-8 (section 6a); stays as written and stays missed** |
| **A0b** the same identity on a grid twice as fine. *Added on 28 December after A0 was missed; A0 asked the model's grid for an exactness it cannot give* | ≤ 1e-9 | about 9e-3, **fails**; the flux form was known to give 2.1e-16 when this row was written |
| A1 energy per σ level in one smoothing step, land state with weather: sum of the sizes over the levels | ≤ 1 % of today's form in the same state, which must make ≥ 0.1 W m⁻² | 100 %, **fails** (offline, new form at most 0.3 %) |
| A2 the same with a CO₂ atmosphere of 3 bar, gravity 20 m s⁻² and relief × 3; and with 12 h and 10 min smoothing | the same | **fails** by construction, not computed |
| A3 even surface pressure: new form less today's form, largest cell | ≤ 1e-10 K | 0, holds |
| A4 resting air over a 2500 m mountain (existing test, key on) | its own limits: wind < 0.25 of the σ form and < 1.5 of no smoothing | holds |
| A5 key off | every file bit for bit (`scripts/regress` against main) | – |
| A6 key on: restart and thread count | bit for bit; a restart with the other setting is refused | holds |

### B. Short 3-D runs, key on

| row | limit | today |
|---|---|---|
| B1 dry core, SPEC.md M4: resting air; gravity waves; mass over 30 days; JW06 T85 steady | SPEC.md's: < 1e-10 m/s; 1 %; < 1e-10; < 0.5 m/s | holds (JW06 0.141 m/s; mass 9.8e-16) |
| B2 Held–Suarez T42 L20, 1200 days, SPEC.md M5 | SPEC.md's: jets 26–34 m/s at 38–50°, σ 0.15–0.35; asymmetry < 3 m/s; easterlies and westerlies; trend < 5 % | holds (33.7 and 32.2 at 43.3°, σ 0.225; 2.13; −1.5 %) |
| B3 made energy, high land T21, days 90–180, mean of 9 pieces | within ±0.10 W m⁻² | +0.299, **fails** |
| B4 the same, heights × 0.15 | ±0.10 | +0.087, holds |
| B5 no land, KS15 rotation 1, 1 bar, T21, 500 days from day 3000 | ±0.10 | +0.120 to +0.123 in 6 pieces, **fails** |
| B6 Earth T21, slab sea, 1 year | ±0.10 | +0.101 to +0.116 in 9 years, **fails** |
| B7 **decides:** the smoothing's own share, at the end state of B3 to B6. A miss is NOT PASSED whatever the total says | ≤ 0.01 each | 0.09 to 0.38, **fails** |
| B8 water of the air, B3 to B6 | ≤ 1e-3 mm/day (SPEC.md) | about 1e-6, holds |
| B9 B3 to B6 finish; largest Courant number | ≤ 0.8 | 0.34 in the pieces of B3, holds |
| B11 what the flux form leaves in the end state of B3 to B6 (and of C), sum of the sizes over the levels, as a share of today's form (`energy_smoothing_forms.py share`); **high land also with relief × 3** (ln p_s less its mean, times 3; offline, no run). *Added on 28 December with A0b* | ≤ 1 % each (A1's limit) | 100 % by construction. *The flux form on saved states, known when this was written:* high land 0.04 to 0.07 %, **with relief × 3 0.66 to 0.73 %, near the limit**; × 0.15 0.002 %; no land 0.001 %; Earth T21 0.23 %; Earth T42 0.19 % |
| B10 stability of the high-land world (B3, 9 pieces, days 90–180; `energy_smoothing_forms.py noise`) | the table below, every line | holds |

| B10, high land | limit | today, 9 pieces |
|---|---|---|
| steps above Courant 0.8; above the model's limit of 1 | 0; 0 | 0; 0 (largest 0.319) |
| largest vertical Courant number | ≤ 0.8 | 0.149 |
| largest wind anywhere | ≤ 89 m/s (today's largest + 3 scatters) | 78.8; pieces 67.7 to 78.8 |
| grid-scale noise near the steepest land, mean of the 9 end states: T less the profile R at σ 0.25; 0.5; 0.85, K | ≤ 0.87; 1.03; 1.67 | 0.775; 0.984; 1.407 |
| the same, divergence, 10⁻⁶ s⁻¹ | ≤ 3.01; 3.28; 3.76 | 2.603; 2.788; 3.338 |

*Noise* = rms of a cell less the mean of its eight neighbours, over the tenth of the cells between 60° S and 60° N with the steepest smoothed height. *Limit* = today's mean plus three chance errors of a difference of two means of 9 (1.41 scatters of one state). Tried on two near-equal variants of today's model with 3 states each (no mass fixer; step 10 min), limits widened for 3 states: no line missed; closest divergence at 0.85 with the short step, 3.88 against 3.94.

*Why 0.10:* a fifth of the model's own limit (0.5), and just above the known rest that this repair does not touch (−0.06 to +0.03). It is my choice, made with the offline numbers known. B5 and B6 fail today by little (0.12 and 0.11), so B7 is the sharper row.

### C. The Earth, T42, prescribed sea (rule of the coordinator, question 332)
Step 1 of the ladder plus the key; start from the gate's restart (labelled copy), year 7 dropped, years 8 and 9 against years 8 and 9 of step 1, once.
*Before it:* key off, three days bit for bit step 1's program, or the control is made anew.

| row | limit | today |
|---|---|---|
| C1 made energy, years 8 and 9 | ±0.10 W m⁻² | −0.019 and −0.020, holds |
| C2 the 13 rows of the plant years with their allowances (`plant-resistance-limits.json`, `tools/earth_smoothing.py` on branch `earth-smoothing`) | none "worse". **Wanted word: "no change seen"**; a "better" is reported as unexpected, not as a gain | see below |
| C3 section A of the ladder's sheet; rows of P4 and P5 | none missed or lost | holds |
| C4 water of the air; closure | 1e-3 mm/day | 2.6e-6, holds |
| C5 stability | finished; largest Courant number ≤ 0.8; no step above 1 | 0.732; 0 |
| C6 last waves of the wind, 200 and 850 hPa (rule A of `earth-smoothing.md`, section 3) | the same words as today | "neither", "neither" |

**False alarms.** With 13 rows at two chance errors, one or two false words must be expected (their estimate). Tried by the plant and smoothing lines on five pairs of unchanged years: two raised one false alarm each; four rows rest on two pairs of years only.
**One false word (question 351, decided):** exactly one "worse" of at most 1.5 allowances = **UNDECIDED**; then years 10 and 11 of test and control decide that row alone, once. More rows, or a larger one = NOT PASSED. A "better" beyond the allowance is printed and counts for nothing.
*Beside it, no weight:* the 18 values of jets, eddies, clouds and radiation (same tool); B5 at rotation 4 (today +0.36).

## 5. Costs
- **Time per step** (*estimated by counting transforms*): three more per level (gradient of G two, product back one) beside some 12 to 15 today; the gradient of ln p_s is taken once. Dry core about +20 %; Earth T42, where the physics is about 60 % of the step, about **+8 to 10 %**. My "a few %" of 28 December was too low. Measured after the build; above +15 % on Earth T42 I report before going on.
- **Work:** 3 to 5 h by the coordinator's scale of section K (estimated).
- **A and B:** about 4 h on 1 thread (estimated: Held–Suarez 1.2 h; high land 9 min each, measured; no land and Earth T21 about 1 h each).

| Earth runs | hours | when |
|---|---|---|
| C: T42, prescribed sea, 3 years | 7 to 8.5 on 4 threads (6.5 to 7.6 measured for equal runs, plus the cost above) | in this rule |
| T42 gate | 4.7 on 6 threads, measured | only before it becomes the default |
| T42 slab pair | 5.6, measured | the same |
| T42 coupled chain | 30 on 8 threads, in pieces of 11.1, 10.2 and 8.4, measured | the same |

No single run reaches 24 h. The long T42 test of 12 h runs on the repaired code later (question 332).

## 6. Open questions
- **350, 351:** decided by the coordinator on 2026-12-28: the flux form; the rule of section 4, C.
- **352** *(owner, later)*: if passed, which of the longer Earth runs come before a change of the default? A default would also need a line in SPEC.md (§9.8 names only the pressure-surface correction). Neither is needed for the build.

## 6a. Stage A, first part (2026-12-28, after the freeze): **row A0 is MISSED, work stopped there**
Code: `primitive/tdiff.rs`, key `[diffusion] conserve_energy`, off by default. Tests in `primitive/tests.rs`. No limit, test state or code was changed after the miss. The test of A0 was left failing until question 353 was decided.

| row | limit | today's form | flux form | |
|---|---|---|---|---|
| **A0 identity on the grid** | ≤ 1e-9 | 8.9e-3 | **2.3e-8** | **missed** |
| A1 energy per level, Earth 2.4 h | ≤ 1 % of today's | 15.1 W m⁻² | 0.015 % | holds |
| A2 12 h; 10 min; CO₂ 3 bar, 20 m s⁻², relief × 3 | ≤ 1 % | 3.5; 81; 17.6 W m⁻² | 0.016; 0.014; 0.098 % | holds |
| A3 even surface pressure | ≤ 1e-10 K | – | not reached: it stands behind A0 in the same test | open then; section 6c |
| A4 resting air over a mountain, m/s | < 0.25 of the σ form (2.438), < 1.5 of none (0.678) | 0.555 | 0.553 | holds |
| A5 key off bit for bit; A6 restart, threads | | | not run | open then; section 6c |

*The test state is far rougher than real weather:* it makes 15 W m⁻² with today's form, real states 0.1 to 0.4.

**Why A0 is missed (diagnosis, measured).** The mean is a sum over the grid, and p_s = exp(ln p_s) has finer waves than the model's grid can sum exactly. On a finer grid the remainder disappears:

| state (`tools/energy_smoothing_identity.py`; first line the Rust code, temporary test) | model's grid | 1.5 × finer | 2 × finer |
|---|---|---|---|
| test state, Rust | 2.3e-8 | 1.8e-13 | 2.1e-16 |
| high land T21, day 180 | 5.3e-7 | 1.6e-11 | 2.9e-15 |
| the same, heights × 0.15 | 1.4e-9 | 3.5e-15 | 1.1e-15 |
| Earth T42 | 9.2e-8 | 5.1e-12 | 2.1e-14 |

So the identity and the code are right, and **the limit was wrong for the model's grid: none of these states meets 1e-9 there.** I had set it without trying the new form on that grid. In the model the remainder is part of what A1 measures (0.015 %).
**Question 353, decided by the coordinator on 2026-12-28:** A0 stays as written and stays missed. A0b is added: the same identity on a grid twice as fine, limit 1e-9 unchanged. The test on the model's grid stays in the code as a printed number without a limit.
**Two faults behind it, named:** the limit was set without a trial on the model's grid (mine), and the 6e-13 of the coordinator's own check, on which it leaned, came from a grid twice as fine without saying so.

## 6b. Beside it: does the smoothing of the vapour keep the water? (reading, no repair)
**There is no such smoothing on Earth or on the high-land world: made water 0 mm/day by construction.** Their humidity is carried on the grid (`tracer_transport = "semi_lagrangian"`, the default) and never smoothed (`primitive/qbudget.rs`); their restarts hold no spectral humidity. No fault to register there.
- The time filter restores the water; its share in the gate's budget, Earth T42, is −0.000002 mm/day.
- **Cases that still carry humidity as waves** (`moist_held_suarez*`, test cases) do smooth it: +0.0005 and +0.0007 mm/day (one state each, T21), below 1e-3.
- *If humidity were ever smoothed like T:* −0.0002 and −0.0005 on Earth T42, but −0.001 to −0.010, mean −0.005 mm/day, on high land, above 1e-3. Then it would need the flux form too.

## 6c. Rest of stage A, and stage B (2026-12-28; read once against the frozen rows)
**All rows of A and B hold except A0 as first written; A0b holds.** Stage C (the Earth) is not started. Program of B2 to B6: `out/energy_smoothing/bin/toyclim_1f372f342b52`, sha256 fa7ebb49…; all return codes 0; one thread.

| row | limit | result |
|---|---|---|
| A0b identity, grid twice as fine | ≤ 1e-9 | 2.1e-16 |
| A3 even surface pressure | ≤ 1e-10 K | 0 |
| A5 key off | bit for bit | `scripts/regress`: 6 cases, 1727 files, and today's Earth T42 against its anchor, 498 files: identical. High land, 10 days continued from a restart older than the key: accepted, identical to the old program |
| A6 key on | bit for bit | restart and 1 against 3 threads the same bits; switching the key at a restart is refused both ways |
| B1 SPEC.md M4 | see section 4 | rest 0 m/s; gravity waves ≤ 5.7e-4; mass 7.9e-16; JW06 T85 0.141 m/s |
| B2 Held–Suarez T42 | SPEC.md M5 | jets 32.4 and 33.0 m/s at ±43.3°, σ 0.225; asymmetry 1.77 m/s; lowest level −5.6 and +4.4 m/s; trend 0.12 %. All five pass |
| **B3 high land** | ±0.10 W m⁻² | **−0.027** (pieces −0.020 to −0.035); before +0.299 |
| **B4 heights × 0.15** | ±0.10 | **−0.022**; before +0.087 |
| **B5 no land** | ±0.10 | **+0.005**; before +0.121 |
| **B6 Earth T21** | ±0.10 | **+0.006**; before +0.110 |
| **B7 the smoothing's own share (decides)** | ≤ 0.01 | −0.0001; 0.0000; 0.0000; −0.0001 |
| B8 water of the air | ≤ 1e-3 mm/day | −5.7e-5; −2.8e-5; −4.2e-6; −2.4e-5 (largest single 10-day piece 5.6e-4, as before) |
| B9 largest Courant number | ≤ 0.8 | 0.319; 0.304; 0.325; 0.429 |
| B10 steps above 0.8; above 1 | 0; 0 | 0; 0 |
| B10 vertical Courant number; largest wind | ≤ 0.8; ≤ 89 m/s | 0.151; 78.8 |
| B10 noise near the steepest land, T, K | ≤ 0.87; 1.03; 1.67 | 0.769; 0.965; 1.410 |
| B10 the same, divergence, 10⁻⁶ s⁻¹ | ≤ 3.01; 3.28; 3.76 | 2.757; 3.001; 3.331 |
| B11 left over, share of today's form | ≤ 1 % | 0.05; 0.002; 0.001; 0.09 %. **High land, relief × 3: 0.67 %** |

- **It came out as foreseen** (section 3): high land −0.03 expected, −0.027 found; no land +0.02 and +0.005; Earth T21 about 0 and +0.006. The drop of the record on high land, 0.326, is what the offline tool gave for today's form (0.32 to 0.33).
- **B7 is reckoned by the tool, not by the model itself.** That the model does the same follows from the fall of the records.
- **B5 and B6:** their controls ran on older programs, so other later changes of the model are in these two runs as well.
- **Time per step, Earth T42, one thread:** 75.4 → 78.6 s of processor time per day (3 runs each), **+4 %**, with a scatter of about 2 %. My estimate was 8 to 10 %.
- *Seen beside it, no row:* the drift of total energy in the 30-day dry test (recorded, no limit in SPEC.md) grows from −6.2e-5 to −7.3e-5: the energy that the smoothing made had covered a part of another loss. Held–Suarez reached a Courant number of 0.814 (the 0.8 of B9 is for B3 to B6; not compared with a run of today).
- **Code review** (medium, tool and code, before stage B): four findings, all in the reading tools, none in the model code; all mended. The gravest: `made_energy_restart.py` would have reported the full old made energy for a run with the new form. It now refuses such runs.

Figure `docs/figures/energy-smoothing/held_suarez_flux_form.png` (B2): one westerly jet in each hemisphere at 43° and σ 0.2, easterlies near the ground in the tropics, two Hadley cells to about 29°, storms' temperature variance at 40° in the lower air; north and south nearly alike.

## 6d. Stage C, prepared (2026-12-28, written before the run)
**The rows C1 to C6 of section 4 stand unchanged.** Start allowed by the coordinator.

- **Key off, the new program is step 1's, bit for bit.** Three days from the gate's restart, one thread, step 1's own case with its windows moved to the start: 615 files equal, `meta.json` differs in the commit alone (304 s and 284 s). So **step 1 stays the control**; no new control years.
- **Case.** The only change against step 1 (`diff` without comment lines):
  ```
  gate_sea_t42.toml    -> TEST_ONLY_C_years.toml    [diffusion]  + conserve_energy = true      (and the text of `description`)
  gate_sea_y9_t42.toml -> TEST_ONLY_C_year9.toml    [diffusion]  + conserve_energy = true      (and the text of `description`)
  ```
- **Start:** a labelled copy of the gate's restart, 224 files equal by checksum, the key added in its settings record.
- **Three runs of one year**, each from the restart of the last (`tools/energy_smoothing_earth.sh test`). Tried on half a day: the state after a break is the same bit for bit; only the sample at the very start of a window is missing in the means, one of about 1461 in a year. Year 9 of step 1 was made the same way, year 8 not.
- **Reading, once:** `tools/energy_smoothing_earth.py read`. It uses, unchanged, `tools/earth_smoothing.py` (a729e3e), `earth-smoothing-limits.json` (adb50f5), `tools/plant_resistance_rule.py` and `plant-resistance-limits.json` (3e509c7), all from branch `earth-smoothing`.
- **Fixed now, because the rows leave it open:**
  - *C2:* the 13 rows are the 11 errors, the humidity on rainless days and the evaporation of land. Humidity has no better side; beyond its width **either way counts as "worse"**, as in the rule of the plant years.
  - *C3:* a row of section A that could not be measured counts as missed.
  - *C5:* covers year 7 too.
- **Tried on known runs:**

| run against step 1 | what the tool says |
|---|---|
| step 1 itself | all changes 0, all rows hold |
| year 9 against years 8 and 9 | all rows hold |
| the 12 h run of question 326 | rain on the driest land +0.210, "worse", 1.10 allowances; C6 missed at 200 hPa ("energy piles up"). The same rain number as in that line's own record |

**Code review of the two tools** (medium, 28 December, before anything was read):
- *Start script:* three findings, all about starting again after a crash. (1) If only the script is killed, its model writes on, and a second start could put two models in one folder. (2) A year that ended with 0 but without a restart would count as finished at the next start. (3) A model ended by a signal could not be started again by the same command. The running script is not touched; the mended copy is `tools/energy_smoothing_earth_again.sh`, tried with a stand-in for the model. **Any second start uses the copy.** A run without interruption is not affected.
- *Second review* (29 December, the lines not seen before): two findings, both in how a stopped run is named, mended. A model stopped from outside (codes 129, 130, 137, 143) is made again and is no miss; a model that crashes keeps its code and counts as a miss of C5. The reading of stage C is the same.
- *Reading tool:* no finding of the review. Three points of my own, mended: B11 is now worked out by the tool and counts in the final word (it stood beside it, though section 4 asks for every row); other years than 8 and 9 stop the reading; a year that ended with another code than 0 is called a miss of C5, not only "not read". The three known readings give the same numbers as before; B11 on them 0.19, 0.14 and 0.19 %.

**Open, no search now:** the small loss of 0.02 to 0.03 W m⁻² that is left on worlds with land.

**Held–Suarez, Courant number 0.814:** the comparison run of today's form was **not made**. It would take over an hour on one thread (the run with the key took 1.47 h), and the order allowed it only below one hour. Saved runs help a little: at their rows every 10 days, the largest number was 0.733 and 0.709 with today's form (two older programs) and 0.765 with the key. Whether 0.814 between the rows is more than today's form reaches is **not known**.

## 6e. Stage C, read once (2026-12-29)
**All rows hold except A0 as first written; A0b holds.** No row is missed, none is "worse", none is undecided. The tool's whole sheet: `energy-smoothing-earth-reading.txt`. Years 7, 8 and 9 ended with code 0.

| row | limit | with the key | control (step 1) |
|---|---|---|---|
| C1 made energy, years 8 and 9, W m⁻² | ±0.10 | −0.032; −0.033 (year 7: −0.032) | −0.018 (years 7 and 8); −0.020 |
| C2 the 13 rows | none "worse" | 13 times "no change seen"; largest: runoff share **0.95 of its allowance**; the next two 0.36 | |
| C3 section A; rows of P4 and P5 | none missed or lost | none; 24 of 24 kept | 24 |
| C4 water, mm/day | 1e-3 | 5.3e-7; 5.6e-6 | 2.6e-6; 2.6e-6 |
| C5 largest Courant number; steps above 1 | ≤ 0.8; 0 | **0.7987**; 0.733; 0.769 (years 7, 8, 9); 0 | 0.732; 0.708; 0 |
| C6 last waves, 200 and 850 hPa | same words | "neither", "neither" | "neither", "neither" |
| B11 left over | ≤ 1 % | 0.147 % | |

- **Two rows hold only just.** *Courant 0.7987:* one jet of 133 m/s in year 7, day 2212.8, 43° N, 135° E. Today's model reaches such numbers too: 0.778 in the gate's six years and 0.826 in its viewer year. So one year's largest value says little about the key. *Runoff share:* the distance from the reference grew by 0.012, the allowance is 0.012.
- **Energy:** −0.032 lies in the −0.03 to −0.05 expected before the run. On Earth T42 the key does not bring the record nearer to zero: today two small errors partly cancel there, and the key takes away one of them. The gain is on the other worlds (B3 to B6).
- **Beside it, no weight:** all 18 values of jets, eddies, clouds and radiation "no change seen".
- **Also seen, information only, looked for after the reading.** Of the 102 rows of the ladder's sheet, 11 moved by more than twice the scatter of two pairs of equal years. Two of them stand out: the net heat into the sea at 40° to 50° N, −0.6 against +4.5 W m⁻², and at 50° to 60° S, 19.8 against 17.9. With 102 rows some must stand out by chance. Looked at here:
- **The heat into the sea** (`tools/energy_smoothing_sea_bands.py look`; saved years only; W m⁻²):

  | open sea | key on, years 8; 9 | step 1, years 8; 9 | near years: only the land changed | older roughness of the sea | scatter of one year | change in chance errors |
  |---|---|---|---|---|---|---|
  | 40° to 50° N | 0.9; −2.1 | 5.1; 3.8 | plants 1.2 (two years); snow 8.4 | 1.1; 0.6 | 3.4 | −1.5 |
  | 50° to 60° S | 20.8; 18.7 | 18.3; 17.4 | 18.1 (two years); 17.7 | 17.0; 17.1 | 1.2 | +1.6 |

  The scatter comes from the differences of equal months, months taken as independent; a chance error is that of two years against two.
  - *North: reads as weather.* Years without the key run from about 1 to 8.4. Of the −5.1, −3.0 is evaporation and −1.3 warm air; the Atlantic changes by −9.0, the eastern Pacific by −4.7.
  - *South: open.* Both years with the key lie above all these others, though by the scatter of the months this is 1.6 chance errors only. The +1.9 is less evaporation, with 0.2 m/s less wind. Section 6g goes on with it.
  - The 12 h run moves both bands the same way (−2.4 and 19.7). No common cause is shown.
  - None of the 13 rows would see this: in a global mean the two changes are −0.14 and +0.09 W m⁻².
- **Time per step:** 0.229, 0.269 and 0.280 s in the three years, on 4 threads; the control took 0.257 and 0.199 s. The load of the machine differed, so this run cannot give the cost. The measured value stays **+4 %** of processor time (section 6c).

## 6f. For the owner: switching it on
**A pull request with the key off changes no result:** bit for bit the same model (A5, section 6d).

**With the key on for good:**
- **Cases:** every case of the full atmosphere model changes in its bits: 442 of the 465 case files name that model. In size: Earth T42 no change seen; high land loses +0.30 W m⁻² of made heat, the planet without land and Earth T21 about 0.12. On a planet with its own (slab) sea that is some tenths of a degree at most (*estimated*, 1 to 2 W m⁻² per degree).
- **Restarts:** an older restart is then refused, so that no run changes its physics on the way. A chain that is to go on as it was needs `conserve_energy = false` in its case; a chain that is to change needs a labelled copy.
- **Earth control:** for the Earth with prescribed sea, years 8 and 9 of this run can serve as the new control of step 1. Not run with the key: the T42 gate from its start (4.7 h on 6 threads), the T42 pair with slab sea (5.6 h), the T42 coupled chain (30 h).
- **Earlier numbers:** all stay valid as records of the model with the key off. Earth T42 with prescribed sea can go on being compared, within the allowances. Verdicts on planets with high land or a slab sea are not transferred: such a row must be run again before it is called met with the key on. Dry-core tests were run with the key and hold (B1, B2).
- **SPEC.md** needs a line in §9.8.

**My proposal** *(the owner decides, question 352)*: merge with the key off now. Switch on once, together with the other repairs, just before the tuning, so that the new controls are made only once. Before that, the T42 gate and the slab pair with the key; the coupled chain after the tuning, which needs it anyway.

## 6g. Years 10 and 11: does the change of the heat into the sea come again? (question 396, decided 2026-12-29; written before the runs)
**Why:** in years 8 and 9 the net heat into the open sea was lower with the key at 40° to 50° N (−0.6 against +4.5 W m⁻²) and higher at 50° to 60° S (19.8 against 17.9). None of the 13 rows sees this.

**Rule, fixed:**
- Both runs go on by years 10 and 11, each from its own state at the end of year 9. **Only the new years count.** Read once, after all four years have ended; nothing of them is looked at before.
- Per band: the change is the mean of years 10 and 11 with the key less the same of the control. It is **"real"** if it has the same sign as in years 8 and 9 and is at least **1.65 chance errors**, by the scatter of the single months known today: **south +2.0 W m⁻²** (1.65 × 1.2), **north −5.6 W m⁻²** (1.65 × 3.4). Otherwise **"not seen again"**.
- No third pair of years.
- *Information beside it:* the mean of all four years and its chance error; the same two bands of the 12 h run.
- **"Not seen again" is not "no effect":** a true change of the size seen would be caught only about every second time. If the south reads so, the register keeps one line: "outside seven earlier years in years 8 and 9, not seen again in 10 and 11".
- The long smoothing test starts only after this word.

**Reading:** `tools/energy_smoothing_sea_bands.py read`; it refuses before all four years have ended. Tried on years 8 and 9 (`trial`): −5.1 and +1.9 stay just under the two limits. So a change of exactly the size seen would read "not seen again"; the rule asks for a little more than was seen. Code review of the tool (medium, 29 December, before the new years were read): no important findings.

**Runs:** `tools/energy_smoothing_earth_more.sh`, 4 threads each, one run a year. The key-on years first; the control starts by itself when the T21 pair of the smoothing line has ended. Programs as before: 1f372f3 with the key, step 1's own for the control. **Cases**, without comment lines and the text of `description`:
```
gate_sea_y9_t42.toml          -> TEST_ONLY_C_control_year10.toml   length 3287.25 -> 3652.5 day;  start of weather and climatology 2922 -> 3287.25 day
gate_sea_y9_t42.toml          -> TEST_ONLY_C_control_year11.toml   length 3287.25 -> 4017.75 day; start of weather and climatology 2922 -> 3652.5 day
TEST_ONLY_C_control_year10/11 -> TEST_ONLY_C_year10/11.toml        [diffusion] + conserve_energy = true
```
*Tried* (six hours of each year-10 case): both write the same 399 kinds of files as year 9, the surface fluxes among them.

## 6h. Question 396, read once (2026-12-29): **south "not seen again", north "not seen again"**
All four years ended with code 0 and hold the same files as year 9. Net heat into the open sea, W m⁻², key on less control:

| band | years 10; 11, key on | control | change | needed | word | *information:* years 8 and 9 | *all four years* |
|---|---|---|---|---|---|---|---|
| 50° to 60° S | 14.9; 17.5 | 18.0; 15.5 | **−0.58** | +2.0 | **not seen again** | +1.92 | +0.67 ± 0.8 |
| 40° to 50° N | 3.4; −0.0 | −1.6; 8.8 | **−1.86** | −5.6 | **not seen again** | −5.10 | −3.48 ± 2.4 |

± is one chance error. *Information:* the 12 h run, years 8 and 9: south 19.7, north −2.4.

- **South:** the sign turned round.
- **North:** the same sign, a third of the size. The control's own two new years differ by 10 W m⁻².
- **For the register:** south, "outside seven earlier years in years 8 and 9, not seen again in 10 and 11".
- "Not seen again" is a weak word (section 6g): it does not show that the key does nothing here.

| years 10; 11 | key on | control |
|---|---|---|
| made energy, W m⁻² | −0.032; −0.032 | −0.018; −0.018 |
| largest Courant number, horizontal | 0.680; 0.739 | 0.727; 0.727 |
| the same, vertical | 0.612; 0.742 | 0.714; 0.611 |
| steps above 0.8, both directions | 0; 0 | 0; 0 |
| runoff share of land rain | 0.271; 0.279 | 0.277; 0.274 |

*Runoff share, information only:* its distance from the reference over years 10 and 11 is 0.100 with the key and 0.099 without. In years 8 and 9 it was 0.102 against 0.090, 0.95 of the allowance.

## 7. In plain words
We blur the temperature a little at each step, to keep the model calm. Today's blurring treats thick and thin air alike, so it makes a little heat from nothing. The repair moves heat from place to place instead: what one place loses, its neighbour gains, counted by the weight of the air. A published paper shows that this keeps the energy; we carry it over to our stronger kind of blurring. On saved weather it works on all our worlds, and the correction CAM uses would have made mountains worse. Built and run on four worlds, it does so: on high land +0.30 watt per square metre became −0.03. One check of mine was set too strictly for the model's grid and stays on record as missed. On the real Earth, three years with the repair look like three years without it: jets, rain, clouds and temperatures stay within what the weather itself changes from year to year. The heat going into the sea moved in two bands of latitude. We ran two more years of both to see whether that comes again. It did not: in the south it even turned round. So it was most likely weather, though a small effect could still hide in it.
