# Progress archive: PV Plants and climate (milestone open)

Moved unchanged from `docs/progress.md` on 2026-12-31 (its lines in commit a141e8d: 601–671, 672–731, 4603–4807, 6337–6915, 7728–7752, 8861–8917, 14945–14957); newest at the bottom.
Links count from the folder `docs/`, as in the file the text comes from.

## 2026-12-13 — Owner decision on question 34, step 7: PV item 1, the single-column tests (branch `pv-vegetation`)

Worktree of its own (rule 8); files touched: `crates/toyclim-core/src/surface/vegetation/` (new),
`surface/mod.rs`, `surface/land.rs`, `scm.rs`, `scm/vegetation.rs` and `scm/vegetation_tests.rs` (new),
`config/vegetation.rs` (new), `config/mod.rs`, `config/v2.rs`, `primitive/setup.rs`, `docs/papers/vecode.md`,
`docs/pv-vegetation-design.md`, this entry. **No 3-D run of PV**: the 3-D model refuses
`mode = "prognostic"` at set-up until item 3. No default changed, nothing tuned.

**Papers** ([docs/papers/vecode.md](papers/vecode.md), every constant with its page). Read: Brovkin,
Ganopolski & Svirezhev (1997) (scan, all pages); Brovkin et al. (2002, GBC); Goosse et al. (2010, LOVECLIM);
Bathiany, Claussen & Fraedrich (2012); Brovkin et al. (1998, JGR); Claussen et al. (1999, GRL); Brovkin et al.
(2003, Clim. Change); BATS 1e (Dickinson et al. 1993); Petoukhov et al. (2000) §4. Findings that change the
plan of SPEC.md §9.4.10 (the paper wins):
- Brovkin et al. (1997) fit trees to the **mean annual temperature** and precipitation (eq. 2, all constants
  given); GDD₀ and a desert fraction appear only in the later VECODE (2002), whose tree constants c, a, a_for,
  b are not published in any source that could be opened. Used: trees from eq. (2) of 1997; the vegetated
  fraction v* in GDD₀ and P from Bathiany et al. (2012) eq. (1) (constants given); f* = min(f_B, v*).
- VECODE integrates f and v (grass = v − f), with τ_v = τ_g for v ≥ 0.1 and τ_t below; τ comes from NPP, no
  fixed value is published. τ_t = 100 yr, τ_g = 10 yr from the ranges in Claussen et al. (1999): knobs.
- Surface knobs: albedo trees 0.05 / 0.23, grass 0.10 / 0.30, roughness 1.0 / 0.02 m (BATS Table 2), bare
  roughness 0.004 m (Brovkin et al. 1998), canopy snow masking d/(10 z₀ + d) (BATS), buckets 250 / 150 / 100
  kg m⁻² (LOVECLIM Table 3).

**Design** ([docs/pv-vegetation-design.md](pv-vegetation-design.md)): state (f, v) per land point; GDD₀ from
12 equal parts of the orbit, normalised to 365.25 days, and P in mm per 365.25 days (calendar-free, rule 5);
exact exponential steps; synchronous (daily) and asynchronous (N orbits, accelerated step, tolerance)
couplings; β per type over its own root depth of a bottom-filled bucket (the bare part sees the top 100
kg m⁻²); the fractions change only between steps, water above a shrunken capacity leaves as runoff.
Keys: `[vegetation] mode` ("off" default | "prognostic"), `init` ("diagnosed" default | "forest" | "desert" |
"map:<file>", the last 3-D only), `coupling` ("asynchronous" default | "synchronous"), and `years` (2),
`relaxation` (1), `tolerance` (0.01), `max_iterations` (20).

**Tests** (rules in the files' doc comments, written before the first run; `cargo test -p toyclim-core`,
optimized test profile):

| Test | Rule | Measured |
|---|---|---|
| closure, moist land column, fractions changed before every step (672 states), every scheme + chain, 96 rounds | \|ΔE\| < 1e-6 W m⁻², \|ΔW\| < 1e-9 kg m⁻² s⁻¹ every step | max 9.1e-11 W m⁻², 1.1e-17 kg m⁻² s⁻¹; 14.2 kg m⁻² ran off from shrinking buckets |
| same, snowmelt column (canopy masking) | same | max 4.0e-10 W m⁻², 1.8e-17 kg m⁻² s⁻¹ |
| full forest bucket turns bare between steps | closure; W ≤ 100 after; runoff ≥ W₀ − 101 | W 249.96 → 100.00, runoff 149.96 kg m⁻², residuals −3.7e-11 W m⁻², 0 |
| pure states | knobs reproduced bitwise | all `==` (albedo, z₀, W_max, β; bare + snow = the model without PV) |
| continuity, 41 × 41 grid in (f, v), h = 1e-7 | \|Δ\|/h ≤ 1 (albedo, s_eff), 6 (z₀), 150 (W_max), 5 (β) | max 0.60, 0.28, 0.69; 3.91; 100; 1.31 |
| equilibrium forms against the papers' figures | Brovkin 1997 half point; Bathiany Fig. 2 ranges; v* continuous at P₁, P₂ | P_half(25 °C) 1086 mm, f = f_max f₁/2; v*(60, 200, 500 mm) = 0, 0.507, 0.933 |
| relaxation, daily exact steps | e-folding = τ_t, τ_g, τ_t (v < 0.1) to 1e-3 | 100.0000, 10.0000, 100.0000 yr; 3600 d with 30-day vs daily steps: 2.5e-14 |
| synchronous coupling on the column (test τ 20 d / 5 d) | analytic to 1e-12, a step at each of 10 day boundaries | 1.1e-16, 10 steps |
| asynchronous iteration, fixed climate | w = 1: 2 iterations, exact; w = 0.5: predicted count, remainder ≤ tol (1−w)/w | 2 iterations, exact; 9 = 9, 7.8e-4 ≤ 1e-3 |
| asynchronous with a P(v) feedback (beyond item 1) | converges, gap < 0.01 | 5 iterations from desert and from forest, gaps 2.8e-3, 1.6e-3 |
| asynchronous on the moist land column, `diagnosed`, 1 orbit per iteration | converges within 20 | 7 iterations, last change 3.7e-3; f 0.004, v 0.47 (T̄ 324 K, GDD₀ 18 697, P 698 mm); 8 model years in 1.6 s |
| `mode = "off"` on the column (2 variants) | records bitwise equal over 48 steps | equal |
| 3-D with `prognostic` | refused at set-up naming PV item 3 | refused |

One rule was corrected after its first run: the step-size check compared 3630 with 3650 days (30-day steps
cannot make 10 years); now 3600 days on both sides, tolerance unchanged.

**Item 2:** `scripts/regress --against main --threads 1 --jobs 1` (reference 4e1502418dbd, the four
standing sed patches applied to the reference copies as usual): **PASS**, all six cases identical
(held_suarez_t21 120 files, moist_held_suarez_t21 309, moist_held_suarez_sbm_t21 309, gray_aquaplanet_t21 329,
testworld_t21 348, tidally_locked_gray_t21 312). Only one thread count was run (the thread budget of this
session), so the t1-vs-t8 check of the script was not made.

**Only expected, not measured:** the effect of vegetation on any 3-D climate; the Earth land-mean bucket
(150 kg m⁻²) of item 3; how the monthly GDD₀ compares with daily sums on Earth.

**Questions for the owner: question 36 (a)–(e), answered 2026-12-13 (rulings 6–10; entry below):** (a) trees on mean annual temperature (1997) and v* on GDD₀
(Bathiany 2012) in place of SPEC.md's all-GDD form, until the GDD tree constants are found; (b) fixed τ
100 / 10 yr in place of VECODE's NPP-based τ; (c) bare-soil β: bottom-filled bucket, bare part limited to the
top 100 kg m⁻² (LOVECLIM's desert bucket, not thin); (d) v* > 0 on frozen land (GDD₀ = 0 needs only
P > 26 mm/yr): exclude glacier cells? (e) the four keys beyond SPEC.md's three.

Next: PV item 3 (3-D coupling, the Earth equilibrium map) needs the owner's go-ahead for its runs.

## 2026-12-13 — Owner decision on questions 35/36: vegetation rulings 6–10, review (branch `pv-vegetation`)

The five vegetation questions of the entry above are question 36 (a)–(e); rulings 6–10 (2026-12-13).
Files touched: `surface/vegetation/{mod,climate,tests}.rs`, `scm.rs`, `scm/vegetation.rs`,
`scm/vegetation_tests.rs`, `docs/design-decisions.md`, `docs/papers/vecode.md`, `docs/pv-vegetation-design.md`,
this entry. `surface/mod.rs` not touched (700 lines, ruling 11). No 3-D run, nothing tuned, SPEC.md not edited.

- **Rulings 6 and 8** recorded in `docs/design-decisions.md` ("Vegetation (PV)"): trees on T̄ as a temporary
  departure, replaced by a seasonal form before PV runs on any planet other than Earth; the bare-soil water
  rule a labelled assumption and knob, not tuned. Rulings 7, 9, 10 recorded there too.
- **Ruling 7** (τ in physical time): τ was already in seconds (`YEAR` = 365.25 × 86 400 s); the doc says so.
- **Ruling 9** (no vegetation under permanent snow or ice, from the model state): the climatology carries the
  snow-free fraction of the time (steps that end with no land snow); f* = v* = 0 when it is 0. A glacier cell
  (snow at the cap) is a case of this. **Why the forms do not give zero by themselves:** f_B of 1997 needs only
  T̄ > −15 °C, and v* (Bathiany 2012) has no temperature cut-off at all: GDD₀ only moves its precipitation
  thresholds (GDD₀ = 0 gives P₁ = 26 mm/yr). CLIMBER-2 keeps glaciers as a surface type of its own, so VECODE
  never had to.

| Test (rule written before its first run) | Rule | Measured |
|---|---|---|
| `permanent_snow_gives_no_vegetation` (module) | T̄ −5 °C, GDD₀ 200, P 300 mm: no snow-free time gives (0, 0) exactly, snow-free 0.1 gives f*, v* > 0; accumulator 0 and 0.5 | (0, 0); (0.646, 1.0); 0 and 0.5 |
| `frozen_column_keeps_zero_vegetation` (column) | 80°N, 250 K, 500 kg m⁻² snow, diagnosed, synchronous, 2 orbits: snow at every step end, snow-free 0, f = v = 0 every step | 35 065 steps, min snow 500.0 kg m⁻², max f, v 0, snow-free 0 and 0 |
| `time_scale_in_seconds_for_any_orbit` (column) | star mass 1 and 4 M☉ (years differ > 1 %): fractions bitwise equal at 10 day boundaries, analytic in seconds to 1e-12 | years 365.256 and 182.628 d; bitwise equal; 1.1e-16 |

  The frozen column is also too dry for vegetation without the rule (T̄ 193 / 177 K, P 1.1 / 0.0 mm/yr: the
  forms give (0, 0) there as well); the module test is the one that shows the rule bite.
- **Step (c), the GDD tree constants: not found** (second search; details in `docs/papers/vecode.md`). Read:
  Brovkin et al. (2002, GBC) again, Brovkin et al. (1999, Global Ecol. Biogeogr. 8, 509; words only), Clim.
  Past 18, 1897 (2022) §2.1 (points to Brovkin 2002). Not open: Cramer et al. (2001) (HAL bot check, no file on
  PIK PuRe), Brovkin et al. (2006, Clim. Dyn.) (HTML instead of the PDF). The form is not switched.
  **Proposed seasonal form:** keep the published structure of Brovkin et al. (2002) eq. (A11) in G₀ =
  GDD₀ with its published f_max = 0.95 and G_min = 800 K d, and obtain the four unpublished constants (c, a,
  a_for, b) by a least-squares fit to the 1997 T̄-form over Earth's present land climatology (an Earth-only
  fit, logged in `docs/tuning.md`). Trees then vanish wherever the growing season is below 800 K d whatever
  the annual mean, and a cold-mean planet with a warm summer can grow them.
- **Step (d):** `scripts/regress --against main --threads "1 8" --jobs 1` (reference 4e1502418dbd, the four
  standing sed patches): **PASS**, all 18 comparisons identical (old vs new at 1 and at 8 threads, new 1 vs 8):
  held_suarez_t21 120 files, moist_held_suarez_t21 309, moist_held_suarez_sbm_t21 309, gray_aquaplanet_t21 329,
  testworld_t21 348, tidally_locked_gray_t21 312. Run on commit 3e3c713 + the docs commit; the review fix below
  touches only the climate accumulator, which `mode = "off"` never builds.
- **Step (e), review of the branch diff against main.** One fix: a climatology restarted inside an orbit
  (`iterate_vegetation` at a time that is not on an orbit boundary) pooled the rest of that orbit with the
  next, weighting the seasons unevenly. Now the rest of the orbit is skipped and T̄, GDD₀ weight the parts
  equally (as `from_parts`). New test `climatology_from_inside_an_orbit` (sinusoidal tas, restart at day
  100 of 360): relative difference to a full orbit 0 (its first run, with the rest of the orbit kept, missed
  by 1.3e-3; the rule's description was corrected, its criterion unchanged). The column numbers are
  unchanged to the printed digits (asynchronous column: 7 iterations, f 0.0043, v 0.4717, T̄ 324.34 K).
  Noted, not changed: with vegetation on, a pure bare state takes `z0_bare` = 0.004 m, not the cell's
  `land_z0` (the albedo takes the cell's bare-land albedo); the accumulator is not in the restart file
  (needed for item 3).
- Checks: `cargo fmt --check` OK; `cargo clippy --all-targets -- -D warnings` OK; `cargo test -p toyclim-core`
  194 + 4 + 12 + 5 passed (4 test threads).
- PR #28 was then merged; origin/main merged into `pv-vegetation` (docs/progress.md resolved, both sides kept).
- **After the merge (question 37, step 1):** one conflict, `docs/progress.md` (main's entries for questions 33 and 34 and the
  PV entries both kept, main's first; the vegetation questions numbered 36 (a)–(e), answered, also in the list of open questions).
  `scripts/regress --against origin/main --threads "1 4" --jobs 1` (reference f081cc77858f, the four standing sed patches): **PASS**,
  18 of 18 identical (120 / 309 / 309 / 329 / 348 / 312 files). Vegetation and column tests 16 of 16; `cargo test -p toyclim-core`
  194 lib + 2 + 6 + 12 + 6 passed; fmt and clippy clean. Ruling 7 of question 37: the seasonal tree form is not switched; the
  proposal is in the pull request, to be decided at PV item 3.

## 2026-12-18 — PV in 3-D, guide steps 1–6: the coupling built, the reference map (branch `pv-3d`, worktree `tcm-wt-veg`)

Plan: `docs/plans/guides/vegetation-3d.md` (its "wait for the Earth retuning" notes lifted by the owner's brief of
2026-12-18). Files: `primitive/vegetation.rs` (new: the controller), `primitive/{mod,setup,restart,output}.rs`,
`surface/vegetation/climate.rs` (accumulator save/load), `config/vegetation.rs` (`init_at_restart`), tests
`primitive/vegetation_tests.rs`, `surface/vegetation/restart_tests.rs`, `tests/vegetation_3d.rs` (core),
`toyclim-headless/tests/vegetation_runs.rs`; `tools/fetch_reference.py` (`--potveg`); `docs/papers/potveg_rf99.md`;
`cases/bench/pv/t21_trial.toml`; figure `docs/figures/PV/potveg_reference.png`. **No default changed, nothing tuned;
`mode = "off"` stays the default.** Not read: `docs/progress.md` lines ~1909–3557 (viewer, P10 plates, physics-fix and
storm entries; nothing in them names vegetation).

### What was built
- **Step 1.** `ClimateAccumulator::save_arrays` / `load_arrays` (shape, clock and the four sums; another orbit, number
  of parts, span or number of points is refused, naming which).
- **Step 2.** `Primitive::vegetation_after_step` after `sfc.apply_physics` in `physics_step` (fractions change only
  between steps, trap T5): `tas` from the boundary layer's diagnostic, precipitation from the exchange, snow-free where
  the land snow is 0; on each completed climatology the diagnosed start sets the equilibrium, the asynchronous coupling
  jumps x ← x + w(x* − x) and records the largest, area-weighted 95th percentile and mean change (weights: Gaussian
  weight × land fraction, trap T6) with the land means of f, v and the bucket capacity; the synchronous coupling relaxes
  daily. Its state (climatology, steps, last climate, control flags) is in the restart. `run_health.json` carries a
  `"vegetation"` record, with the note "equilibrium of the asynchronous coupling, not a transient (SPEC.md §9.4.10)".
  The stopping rule is the module's (largest < tolerance) and is **not** loosened (trap T1).
- **Step 3.** Start modes `forest` (f = v = 1 on land below the snow cap), `desert`, `diagnosed` (bare until the first
  climatology, trap T2), `map:<file.npy>` ([2, nlat, nlon] on the run's grid, f64 or f32, refused if another shape or
  outside [0, 1]); every land bucket rescaled to the same fraction of the vegetation's capacity.
- **Step 4.** `[vegetation] init_at_restart = true` (default false): a restart written with the vegetation off starts it
  from `init` on the restart's surface and a new climatology at the next orbit boundary. Without the key such a restart
  is refused; a restart with vegetation loaded by a run without it is refused too (no silent drop).
- **Step 5.** Fields `treefrac`, `vegfrac`, `mrsofc` (bucket capacity) only when the vegetation is on; `mrro` already
  existed as a climatology map and is in the trial case's list.

### Tests (all pass; measured)
| test | rule | result |
|---|---|---|
| accumulator save/load (cuts at steps 1000, 6000; with a restart at day 100, 1500 and 4000) | bitwise | identical |
| accumulator refuses another shape | message names orbit / parts / span / points | yes |
| T21 test world, 6 days, forest, fractions fixed (headless, 4 threads) | closure as off | energy off +1.163e-1, on +1.182e-1 W m⁻²; water system off −8.168e-4, on −5.682e-4 mm/day |
| 1 vs 4 threads; 10 days + restart vs 20 days (6-day toy orbit, vegetation moving) | bitwise | 189 files identical, 11 vegetation arrays |
| fractions set to (0, 0) by hand with full buckets (core, release) | runoff of the next step ≥ 0.95 × excess; buckets ≤ 100; closure no worse than the control | ratio 1.0003; largest bucket 100.000000; closure −1.803e-3 against −2.130e-3 mm/day without the change |
| start modes | as written in the test file | forest 785 of 786 land points (one glacier by hand); bucket fraction kept to 1e-12 |
| map start; wrong shape, 1.5, NaN | values; refusals name the file | yes (f64 and f32) |
| diagnosed start, 6-day orbit | bare before day 6; equilibrium of the kept climate at day 6 | 576 land points vegetated at day 6 |
| restart without vegetation | refused without the key; with it, init on the restart's glacier and buckets | yes |
| f64 restart values in the f32 build | bitwise for 0, −0, subnormal, MAX, … | yes |

*Corrected rule:* the hand-change test first asked for a closure within 1e-3 mm/day (the P2 3-year limit); the run gave
−1.80e-3 and the same run without the change −2.13e-3 over the one-day window of a cold start, so the limit measured the
window. Rule now: no worse than the control (2 × or + 1e-5 mm/day). This was my own test rule, not an acceptance
criterion; the owner accepted the change (question 130, 2026-12-18). The old 3-D refusal test (`three_d_refuses_prognostic`
of PV item 1) is replaced by `three_d_builds_prognostic`.

Review (`/code-review`, medium): three findings, all fixed (vegetation restart into an off run silently dropped; glaciers
of an `init_at_restart` start taken from the cold start, buckets not rescaled; f64 restart values rounded in the f32
build).

### Step 6: the reference map
Ramankutty & Foley (1999) potential vegetation, SAGE, 0.5° (`vegtype_0.5.nc`), downloaded 2026-12-18 without an account
through `tools/fetch_reference.py --potveg`. **The paper could not be opened** (Wiley 403): the class table
(`docs/papers/potveg_rf99.md`, written before any model map) rests on the archive's README legend. Proposed: classes 1–8
forest, 9–13 grass (savanna, grassland, dense and open shrubland, tundra), 14 desert, 15 (polar desert/rock/ice) left out;
sensitivity with open shrubland as desert. Class shares of land (forest / grass / desert):

| | source 0.5° | T21 majority | T42 majority | largest difference |
|---|---|---|---|---|
| proposed | 0.4361 / 0.4467 / 0.1171 | 0.4559 / 0.4303 / 0.1138 | 0.4472 / 0.4366 / 0.1162 | T21 0.0198, T42 0.0110 (≤ 0.02: pass) |
| open shrubland as desert | 0.4361 / 0.3551 / 0.2088 | 0.4560 / 0.3462 / 0.1978 | 0.4527 / 0.3424 / 0.2049 | T21 0.0198, T42 0.0166 (pass) |

T21 passes with 0.0002 to spare: the majority rule favours forest in mixed coarse cells.
**Figure** `docs/figures/PV/potveg_reference.png`: majority class per cell, T21 and T42, both tables. Forest over the
Amazon, Congo, South-East Asia, eastern North America and the boreal belt; desert over the Sahara, Arabia and the
Iranian and central-Asian deserts; grass on the prairies, steppe, Sahel, southern Africa, Australia, Patagonia and the
tundra; Greenland and Antarctica white (left out). With open shrubland as desert the Great Basin, the Kalahari margin,
Patagonia's east and most of interior Australia turn desert.

### Papers not opened (DOIs for the owner)
- Ramankutty & Foley 1999, doi:10.1029/1999GB900046 (Wiley 403; data used, legend from its README).
- Claussen 1998, doi:10.1046/j.1365-2486.1998.t01-1-00122.x (Wiley 403, MPG.PuRe 403). Needed for step 9.
- Fraedrich, Kleidon & Lunkeit 1999, doi:10.1175/1520-0442(1999)012<3156:AGPVAD>2.0.CO;2 (AMS 403). Needed for step 9.

### Checks
`scripts/regress --against origin/main --threads "1 4"` (main at a938dc9, which differs from this branch's base
only in the viewer and a test skip): **PASS**, 6 cases × 2 thread counts identical to main, 1 vs 4 threads identical.
The binary was built before the review fixes (restart loading only; no regress case loads a restart).
`scripts/check` (fmt, clippy with 1.96 and 1.99, all release tests): OK at 10a500a + lint fix.

### CHECKPOINT 1: the 3-D driver runs one Earth year at T21
`cases/bench/pv/t21_trial.toml` (Earth on the defaults of 2026-12-18, T21 L26, dt 20 min, T21 OISST, vegetation at its
default keys: diagnosed start, asynchronous, 2-year climatologies, Brovkin 1997 trees), 365.25 days in 4349 s wall at 4
threads (72 min per model year, machine shared). `run_health.json`: no abort step above the limit or the warning, largest
Courant 0.473 (day 164, 36°S, σ 0.10), vertical 0.369 (day 0.1); closure over the year **energy +0.111 W m⁻², water
−2.04e-5 mm/day** (atmosphere and system). The vegetation record has no step, as it should: the diagnosed start keeps
the land bare (f = v = 0, capacity 100 kg m⁻²) until the first 2-year climatology ends at day 730.5 (trap T2). Land
means of the year (land fraction × area, ice included): 2 m temperature 285.01 K (NCEP 1991–2020 281.91 K), precipitation
2.606 mm/day (GPCP 2.130), runoff 0.698 mm/day, bucket 51.5 kg m⁻². A spin-up year of bare land: these are orientation,
not a score.
**Figure** `docs/figures/PV/t21_year1_bare.png` (annual means on land): temperature with the deserts and the tropics
warmest and Antarctica below −40 °C; rain and runoff highest over the Amazon, the Congo and South-East Asia (> 10 mm/day
in the maritime continent); buckets nearly empty (< 10 kg m⁻²) over the Sahara, Arabia, central Asia, Australia and the
south-western US, full in the boreal belt; over Antarctica the bucket is full along about 75°S and empty in the polar
row, a feature of the land-ice surface, not of the vegetation (bare there by ruling 9 once the cap is reached).

**Not done:** steps 7–10 (question 130 first, then the second checkpoint); the step 6 trial of 2–3 iterations: with
`years = 2` the first jump comes at day 1461 and the third at day 2191.5, so the trial needs 6–8 model years, **7–10 h at
4 threads** (inside the 12 h limit; question 130 (g)).

### Owner rulings on question 130 (2026-12-18), and what followed
(a) both tree rules run and reported; the acceptance is judged on the model's default (`brovkin1997`); if only
`gdd_a11` passes, a proposal to make it the default comes back (the rule is not chosen by which passes). (b) classes
accepted as fixed before the runs, ice left out; the two thresholds need a source or the label "assumption".
**Done:** no paper read gives them; marked as assumptions in `docs/papers/potveg_rf99.md` with what the papers do
give (Claussen 1998 Table 2: c_F forest 0.75 / grassland 0.05, c_v forest 0.9 / grassland 0.6 / desert 0.2; Brovkin
et al. 1997: f = 0.01 as the desert line) and what would settle them; they are not changed. (c) prescribed OISST, yes.
(d) stopping rule as it is, yes. (e) two generator seeds and the TropoPlate world; no TropoPlate file is committed,
only numbers and figures. (f) the T42 acceptance run waits until the Earth chain in the main folder has finished;
ask again with measured T21 hours. (g) the T21 trial now at 2 threads: **started** from the year-1 restart to day
2191.5 (the diagnosed start at day 730.5 and two jumps at days 1461 and 2191.5), the same binary as year 1.
The three papers are now in `out/papers` (read so far: Ramankutty & Foley 1999 pp. 997–1002, the potential
vegetation part, which gives no cover thresholds; Claussen 1998 pp. 549–552). No step 9 constant is written before
they are read in full. **Later the same day:** Claussen 1998 and Fraedrich et al. 1999 read in full; their set-ups and
results with pages in `docs/papers/vegetation_equilibria.md` (Claussen: ECHAM-3 T21–BIOME, prescribed SST, 4 starts × 9
iterations of 6 years, two solutions, North Africa Exp1 − Exp4 forest +4.8, grass +2.5, desert +1.2, sand desert −8.5 ×
10⁶ km²; Fraedrich: fixed green planet vs desert world, not an equilibrium, land 2 m T −1.2 K, P × 2, E × 3). Neither
gives model constants; they are what the item 5 record is set beside.
**Owner rulings on that report (2026-12-18):** (1) thresholds stay assumptions; (2) the accepted table (savanna as grass)
is judged; Claussen's grouping added to `tools/veg_compare.py` as a third variant, **reported only** — done before any
model vegetation map (savanna and dense shrubland, taken for Claussen's xerophytic woods/shrub, as forest;
`potveg_class_claussen.npy`; its T21 regridding misses the 2 % class-area check, 0.0283, T42 0.0152, which applies to the
judged table only); (3) the step 9 cases `cases/bench/pv/t42_{forest,desert}_start.toml` written with their EXPECTED
RESULTS in the header before either is run: two solutions differing in North Africa (Claussen 1998), with the note that
our bare albedo (about 0.22 broadband) is near Claussen's desert (0.20), whose start went to the small-Sahara solution,
so one solution is possible and would be reported, not tuned; Fraedrich et al. 1999 as the bound. Both cases build and
step (2 steps checked); not run (T42 waits, ruling 130 (f)). (4) the T21 trial is reported when it ends.
`tools/veg_compare.py` (step 7's score; written 2026-12-18 before any model vegetation map, rules of 130 (b) in its
doc string, continent boxes fixed there): self-test passes (identical maps 100 %, threshold edges, area × land weights);
on the bare year 1 it gives 11.5 % (the reference's desert share of the compared land, as an all-desert map must).

### T21 trial ended (2026-12-19; step 6's 2–3 iterations, fault-finding only, not scored)
From the year-1 restart to day 2191.5 at **2 threads**, same binary: **18 026 s wall = 5.01 h for 5 model years
(60 min per model year at 2 threads**, machine full, load ≈ 17 on 16 cores). With year 1 (4349 s at 4 threads) the whole
trial took **6.22 h** for 6 model years. rc = 0. `run_health.json` over the 5 years: **energy +0.080 W m⁻², water
+6.8e-7 mm/day** (atmosphere and system), no abort step, largest Courant 0.495 (day 1645, 42°S, σ 0.14, wind 122 m/s).
Vegetation record (asynchronous, w = 1, tolerance 0.01; changes per land point, max over f and v):

| event | day | largest | 95th pct | land mean | land-mean f | land-mean v | bucket capacity (kg m⁻²) |
|---|---|---|---|---|---|---|---|
| diagnosed start (from the bare years 1–2) | 730.5 | – | – | – | – | – | – |
| jump 1 | 1461.0 | 1.000 | 0.945 | 0.159 | 0.575 | 0.864 | 200.7 |
| jump 2 | 2191.5 | 0.709 | 0.248 | 0.065 | 0.565 | 0.863 | 199.7 |

Not converged by the rule (largest 0.71 ≫ 0.01), as expected after two jumps; the area mean shrinks by 2.4× per jump,
the largest by 1.4×. Class changes between snapshots (points with land fraction > 0.5, Gaussian weights): day 750 →
1470 13.9 % of land, 1470 → 2191.5 6.2 %. No fault found: closure is as good as with vegetation off (CHECKPOINT 1 and the
headless closure test), the run restarts and continues, the output fields are there.
`tools/veg_compare.py` on day 2191.5, **for orientation, not a score** (T21, not converged): 61.7 % agreement (with
ice 63.0 %, open shrubland as desert 56.6 %, Claussen grouping, reported only, 65.3 %); shares model / reference:
forest 66.6 / 45.3, grass 31.5 / 43.2, desert 1.9 / 11.5 %; largest off-diagonal entries reference grass → model forest
23.2 % and reference desert → model grass 9.8 %; Africa 41.2 %, Australia 88.7 %; land-mean capacity 199.7 kg m⁻²
against the fixed 150.
**Figure** `docs/figures/PV/t21_trial_unscored.png` (model classes | Ramankutty & Foley | agree/differ): the model has
forest over the whole boreal belt up to the Arctic coast (rows at 70–85°N: annual 2 m temperature −9 to +6 °C, f 0.7–0.9,
v = 1.0), where the reference has tundra and grassland (counted as grass), and over the prairies, the steppes and the
Argentine pampas; the Sahara and Arabia are grass instead of desert, the only desert cells are a few in the Sahara and
the Atacama. Two coastal Antarctic cells near 70°S, 230–265°E have forest (annual −9 to −11 °C, not snow-covered all
year). These follow from the rules as accepted, not from a 3-D fault: the Brovkin (1997) tree form needs only an annual
mean above −15 °C and enough rain, and v* has no temperature cut-off (module doc, questions 36 (d), 43–47); the model's
land is warm (+3.1 K on the bare year 1) and wet (+0.48 mm/day), so it is on the forest side; and bare land at 0.22
broadband is darker than the Sahara (trap T3). **Expected for the T42 run:** the same two errors (too much boreal and
steppe forest, a green Sahara), with Africa the weakest continent.

### Plan for the T42 acceptance (written 2026-12-19, before it starts)
Cases `cases/bench/pv/t42_acceptance.toml` (default `brovkin1997`, judged) and `t42_acceptance_gdd.toml` (`gdd_a11`,
reported), with expected results in their headers, committed in cd87dd0 before any T42 vegetation run. Owner,
2026-12-19: start when `out/q56/queue.log` shows "done coupled view" with rc = 0 (not after "coupled STOP"), 4 threads,
segments of at most 12 h, at most 24 h in all, then ask. Measured speeds for the estimate: main's T42 gate run (8 threads)
6 years in 6.24 h; T21 here 60 min per year at 2 threads. So 24 h at 4 threads gives about 12–14 model years: the
diagnosed start (2 years) and 5–6 jumps of the **default rule only**. The `gdd_a11` run and any continuation past 24 h
need the owner; the stopping rule (20 jumps = 42 years) is not reachable in 24 h.

### Owner rulings after the T21 trial (2026-12-19), and what followed
(1) the same T21 trial with `tree_form = "gdd_a11"` (`cases/bench/pv/t21_trial_gdd.toml`), 2 threads, unscored: **started**
from the shared year-1 restart (bare until day 730.5 whatever the rule), same binary `out/pv/toyclim_10a` (10a500a on the
defaults of e1153d6). (2) the T42 acceptance run (default rule, judged) starts when `out/q56/gate_view.done` exists, 4
threads, ≤ 12 h a segment, 24 h in all; the watch on "done coupled view" is cancelled. A launcher
(`out/pv/scripts/t42_seg1.sh`) waits for that file **and** for the end of the gdd trial (4 threads at most in all), then
runs segment 1 to day 1461 (the diagnosed start and the first jump) under `timeout 12h`; its wall time sets the length
of segment 2. (3) both T21 maps are reported when the gdd trial ends; a proposal only if gdd_a11 is clearly better; no
T42 gdd run before the owner decides. (4) the Sahara as grass, evidence below.

**Which input makes the Sahara grass (point 4).** `tools/veg_desert_inputs.py` evaluates the model's v* rule (Bathiany
et al. 2012 eq. 1, the code's constants) on the reference's desert cells in the box 15–32°N, 20°W–40°E (32 T21 cells,
Gaussian weights), from monthly climatologies, with the model's and the observed (GPCP `pr.npy`, NCEP `tas.npy`) inputs
swapped one at a time:

| climatology | P model / obs (mm/yr) | v* with model P, model T | obs P, model T | model P, obs T | obs P, obs T |
|---|---|---|---|---|---|
| trial, days 365–2191.5 (vegetated from day 730.5) | 249 / 82 | 0.62 (6 % of cells < 0.2) | 0.13 (79 %) | 0.71 (6 %) | 0.17 (70 %) |
| year 1, bare land | 272 / 82 | 0.71 (3 %) | 0.14 (70 %) | 0.77 (0 %) | 0.17 (70 %) |

**The rain decides:** the model rains 3× the observed amount on the Sahara, already on bare land (year 1: 272 mm/yr),
so the excess is the atmosphere's, not a vegetation feedback; with the observed rain and the model's own temperature
v* falls below the desert line on 70–79 % of the cells, while swapping the temperature changes little (GDD₀ is far above
the rule's 900 K d everywhere). The rule's share: with both observed inputs 30 % of these cells still have v* ≥ 0.2,
almost all on the northern edge (30.5°N, observed 100–180 mm/yr, the rule's P₁ ≈ 53 mm/yr), so the rule draws the
desert border somewhat south of Ramankutty & Foley's even with the observed climate. Evidence only; nothing changed.

## 2026-12-20 — PV in 3-D: the T21 gdd_a11 trial beside the default, T42 acceptance segment 1, the logged Courant number; segment 2 started (branch `pv-3d`, worktree `tcm-wt-veg`)

New working session on this line (the earlier one ended with its login; coordinated by an Opus session, owner rulings of
2026-12-20, PR #127: one working session at a time; Earth frozen). Read: `CLAUDE.md`, `docs/owner-rules.md`, SPEC.md
§9.4.10 and PV, the guide, handover 2026-12-18 §1, 3.5, 5.10, 7, this file's "READ THIS FIRST", the entry "2026-12-18 —
PV in 3-D, guide steps 1–6" and question 130. Not read: the rest of the log. **No default, criterion or SPEC.md changed;
nothing tuned; no code of the model changed.** New: `tools/veg_compare_pair.py` (imports `veg_compare.py`, same rules),
figure `docs/figures/PV/t21_trials_rules.png`, launcher `out/pv/scripts/t42_seg2.sh` (not committed: `out/`).
State found: branch clean and pushed (6dc8eea), no stash, nothing running; `scripts/check` OK. Two runs had ended
after the last commit and were not recorded; they are below.

### T21 trial with `tree_form = "gdd_a11"` (owner ruling (3) of 2026-12-19; unscored, not converged)
`out/pv/t21_trial_gdd`, from the shared bare year-1 restart to day 2191.5, 2 threads, binary `out/pv/toyclim_10a`:
1826.25 days in **16 152 s (53 min per model year)**, ended 2026-12-19 14:34 local, log ends with "done", rc not
captured (the launcher's echo went to the old session). `run_health.json`: energy +0.083 W m⁻², water +5.7e-6 mm/day
(atmosphere and system), largest Courant 0.487 (day 594), no step above 0.8, no abort.

| event | rule | largest | 95th pct | land mean | land-mean f | land-mean v | capacity (kg m⁻²) |
|---|---|---|---|---|---|---|---|
| jump 1, day 1461 | brovkin1997 | 1.000 | 0.945 | 0.159 | 0.575 | 0.864 | 200.7 |
| | gdd_a11 | 1.000 | 0.959 | 0.160 | 0.547 | 0.860 | 197.7 |
| jump 2, day 2191.5 | brovkin1997 | 0.709 | 0.248 | 0.065 | 0.565 | 0.863 | 199.7 |
| | gdd_a11 | 1.000 | 0.230 | 0.057 | 0.552 | 0.849 | 197.6 |

`tools/veg_compare.py` and `tools/veg_compare_pair.py` on day 2191.5, **for orientation, not a score** (T21, two jumps,
not converged):

| | brovkin1997 | gdd_a11 |
|---|---|---|
| agreement (ice left out) / with ice / open shrubland as desert | 61.7 / 63.0 / 56.6 % | 62.5 / 64.5 / 57.6 % |
| Claussen grouping (reported only) | 65.3 % | 67.3 % |
| reference forest (45.3 % of land) got right | 93.2 % | 94.2 % |
| reference grass (43.2 %) got right | 43.7 % | 41.3 % |
| reference desert (11.5 %) got right | 4.6 % | 17.0 % |
| model shares forest / grass / desert | 66.6 / 31.5 / 1.9 % | 68.4 / 28.6 / 3.1 % |
| Africa / Asia / Australia / Europe / N. America / S. America | 41.2 / 66.6 / 88.7 / 78.8 / 61.9 / 71.5 | 44.7 / 65.4 / 82.7 / 84.2 / 63.7 / 71.8 |

The two maps differ on **6.6 % of the compared land**: brovkin grass → gdd forest 3.03 %, grass → desert 1.71 %,
forest → grass 1.31 %, desert → grass 0.52 %. By latitude (agreement brovkin / gdd): 50–90°N 77.7 / 80.5 %,
30–50°N 53.1 / 53.2 %, 10–30°N 44.1 / 47.4 %, 10°S–10°N 71.7 / 71.4 %, 30–10°S 60.8 / 58.0 %, south of 30°S 61.7 / 62.2 %.
**Figure** `docs/figures/PV/t21_trials_rules.png` (opened): top the two model maps, bottom left Ramankutty & Foley, bottom
right where they differ. gdd_a11 turns the Arctic coast rows (about 75°N, Canada and Siberia) from forest to grass, as
the reference (tundra); it makes a few desert cells in the western Sahara and Arabia (still mostly grass); it puts forest
on part of the central-Asian steppe (about 45°N, 75–100°E) and on a few cells of Australia and South America, where the
reference and the default rule have grass. Both keep forest over the whole boreal belt and the prairies, and a green
Sahara (the rain, entry 2026-12-18 point 4). **Not clearly better:** +0.8 points, smaller than what changed between the
two jumps of one rule (6.2 % of land changed class, 2026-12-18 entry), on unconverged maps; it gains in the north and in
the desert and loses on the steppe. **No proposal to change the default** (ruling (3)); recorded only.

### T42 acceptance, segment 1 (default rule `brovkin1997`, judged run; not converged)
`out/pv/t42_acc_s1`, launcher `out/pv/scripts/t42_seg1.sh`, 4 threads, `timeout 12h`: day 0 → 1461, **29 324 s =
8.15 h** (20.1 s per model day, 2.04 h per model year), started 2026-12-19 14:36, ended 22:44 local. Log ends with
"done: 1461.00 model days", restart written at step 140 256 (day 1461); rc not captured (as above). No non-finite value in
`diagnostics.csv` (49 rows). `run_health.json`: closure **energy −0.012 W m⁻², water −4.3e-6 mm/day** (atmosphere and
system, 1461 days); spectral Courant max **0.767** (day 236, 40.5°S, σ 0.139, wind 128 m/s), **0 steps above 0.8 or
1.0**, longest run above 1.0: 0 (abort at 24); vertical Courant max 0.822 (day 491.8, 4.2°S, σ 0.19), 6 steps above
0.8, none above 1.0; humidity-fixer max 8e-5 of the vapour mass.

Vegetation (`run_health.json` and the 30-day snapshots, land means weighted by Gaussian weight × land fraction, ice
included):

| | day | f | v | capacity (kg m⁻²) | bucket (kg m⁻²) | largest / p95 / mean change |
|---|---|---|---|---|---|---|
| bare (diagnosed start waits) | 720 | 0 | 0 | 100.0 | 56.2 | – |
| diagnosed start (climate of days 0–730.5) | 730.5 (snapshot 750) | 0.576 | 0.951 | 205.2 | 73.1 | – |
| before jump 1 | 1440 | 0.576 | 0.951 | 205.2 | 114.6 | – |
| jump 1 (climate of days 730.5–1461) | 1461 | 0.589 | 0.876 | 202.7 | 114.4 | 1.000 / 0.980 / 0.164 |

**Where jump 1 changed most** (|Δf| or |Δv| > 0.5 on 9.9 % of land): v fell by > 0.5 on 8.7 % of land, almost all of it
**Antarctica**: the diagnosed start had given the land south of 60°S (8.6 % of land) f 0.058, v 0.897, and jump 1 took it
to f 0.023, v 0.029. Antarctic snow was still building from the cold start (land-mean snow south of 60°S 246 kg m⁻² at
day 720, 454 at day 1440). Likely cause, **not measured**: during the bare years 1–2 the Antarctic land was snow-free for
part of the time, so its equilibrium was not "bare" (v* has no temperature cut-off, question 36 (d)); by years 3–4 it no
longer was. Antarctica is left out of the score, but its surface was vegetated for two years. Also: v rose by > 0.5 on
0.7 % of land (15–27°N, the western Sahara and Sahel: greener), f fell on 0.5 % (mostly the Antarctic coast).

Global means from the cumulative columns of `diagnostics.csv` (net TOA, P, E) and the monthly rows (T_s), beside the T42
gate run of x81 (`/home/blue-whale/Projects/ToyClimateModel/out/q56/t42_gate_x81`, vegetation off, rows every 5 days):

| days | T_s (K) seg 1 / gate | net TOA (W m⁻²) seg 1 / gate | P (mm/day) seg 1 / gate |
|---|---|---|---|
| 0–360 (bare) | 288.49 / 288.17 | +1.80 / +2.33 | 3.370 / 3.374 |
| 360–720 (bare) | 288.22 / 288.11 | +2.34 / +2.72 | 3.356 / 3.386 |
| 720–1080 (vegetated) | 288.40 / 287.99 | **+5.34** / +2.91 | 3.405 / 3.381 |
| 1080–1440 (vegetated) | 288.41 / 288.08 | **+5.15** / +2.81 | 3.428 / 3.383 |

Land means of the 12 snapshots per year (instantaneous, so only rough): 2 m temperature 283.33, 282.60, 283.08, 282.99 K;
precipitation 3.12, 2.94, 3.26, 3.25 mm/day. With the vegetation the net TOA rose by about 3 W m⁻² against the bare years
and about 2.4 against the gate (prescribed SST: the ocean takes it). **Not attributed**: the 30-day snapshots are
instantaneous and do not resolve where the absorbed sunlight changed; a darker vegetated land (boreal forest over snow,
f 0.81 north of 60°N) is the expected cause, not measured. Orientation only, **not the acceptance score** (one jump):
`veg_compare.py --trunc 42` on day 1461 gives 59.8 % (with ice 62.4 %, open shrubland as desert 53.4 %, Claussen
grouping 65.9 %), model forest / grass / desert 70.7 / 28.8 / 0.5 % against 44.2 / 44.1 / 11.7 %, Africa 36.0 %,
land-mean capacity 202.7 kg m⁻².

### The Courant numbers above 1 in the log (asked by the coordinator: 1.281 at day 1380, 1.414 at day 1410)
The log line's "max Courant" is **not** the run-health number. It is `last_courant` from `primitive/tendencies.rs`
(`column_row` returns max |U| / cos² φ = |u| / cos φ, times Δt / (a · 2π / nlon)): the zonal grid-point Courant number,
whose Δx shrinks towards the poles. The spectral model's stability limit is the run-health number C = |v| Δt √(M(M+1)) / a
(`primitive/health.rs`), which carries the abort. Measured: in segment 1 **all 49 log lines** have the grid number between
0.825 and 2.161 (above 1.0 on 42; 2.07 at day 690 and 2.16 at day 1290, so before and after the vegetation start alike; the spectral daily maximum over days 1375–1415 is 0.605),
while the spectral number never exceeded 0.767. The T42 gate run of x81 shows the same: 378 of 439 log lines above 1.0,
up to 3.73 (day 915), spectral max 0.778, 0 steps above 0.8. **Explained, not an excursion; it does not coincide with the
vegetation change** (the values at days 1380 and 1410 are ordinary for the grid number). The model's own limits did not
flag anything.

### CHECKPOINT and segment 2
Rule (coordinator): rc 0, no non-finite values, Courant excursion under the abort limit and explained → start segment 2.
All met (rc read from the log's "done" line and the restart). **Segment 2 started 2026-12-20 14:22 local** in the background
(`out/pv/scripts/t42_seg2.sh`, `nohup`, `RAYON_NUM_THREADS=4 timeout 12h nice`, same binary `out/pv/toyclim_10a`, never
rebuilt), from `out/pv/t42_acc_s1/restart` to day 2922 (`--length` is the total model time; the restart keeps the step
count) into `out/pv/t42_acc_s2`: jumps 2 (day 2191.5) and 3 (day 2922). Expected, from segment 1's speed: 8.1 h, end
about 22:30 local; `timeout` at 02:22. The owner's T42 budget (ruling 2 of 2026-12-19, 24 h): 8.15 h used, about 8.1 h for
segment 2, then about 7.7 h left, enough for one more jump (day 3652.5, about 4.1 h). Question 180.

### Rulings (coordinator for the owner, 2026-12-20)
The advisor's role is now held by the coordinating Opus session, which rules for the owner (owner, 2026-12-20).
- **Ruling 1, question 180: option (a).** Segment 3 from segment 2's restart to day 3652.5, 4 threads, `timeout 12h nice`,
  after segment 2 ends; its launcher (`out/pv/scripts/t42_seg3.sh`) waits for segment 2's model process to exit and starts
  only if segment 2's log ends with "done", its restart exists, `run_health.json` has `steps_above_limit` 0 and
  `diagnostics.csv` has no non-finite value, else it writes the reason to `out/pv/t42_seg3.skip`. The judged map is the
  one at day 3652.5, labelled "not converged by the rule (largest change < 0.01)"; reported per jump: largest change,
  95th percentile, area-mean |Δ|, the fraction of land cells changing class, and the agreement score. No time beyond
  the 24 h in all; continuing to convergence is decided later on those numbers.
- **Ruling 2, Antarctic vegetation at the diagnosed start:** recorded as a property of the cold-start diagnosis (snow and
  ice not yet built); no rerun, no change; Antarctica stays out of the score. To be named in the guide's limitations
  when the acceptance is written.
- **Ruling 3, the rise of about 3 W m⁻² in net TOA once vegetation is on:** to be attributed before PV can be judged
  (with an ocean it would warm the planet). Analysis only from saved output, one thread, no new run: clear-sky SW/LW and
  SW/LW CRE over land and ocean; land albedo by vegetation class against a published observational table (MODIS by IGBP
  class, Gao et al. 2005); land evaporation, bucket, cloud cover and low cloud; what the PV-off land surface uses, with
  file:line. No tuning, no default or code change.

- **Ruling 4 (second set, 2026-12-20), snow-covered forest:** no fix and no tuning now. "Snow-covered forest too dark
  (visible 0.128 against MODIS 0.36–0.39, Moody et al. 2007), ground snow through canopy gaps not modelled" is the
  **first-ranked limitation of the PV scheme** (question 181). The remedy comes later as its own step: a design note
  from published schemes, not an invented one.
- **Ruling 5:** compute the split of the clear-sky SW change over land now (offline, the model's formulas, saved monthly
  snow, one thread). Done below.
- **Ruling 6:** the vegetation-off Earth's land is recorded as an **Earth-model limitation**: one albedo 0.15 / 0.30, snow
  over the whole cell, snowy forest about 0.79 in the visible. No change while Earth is frozen; the coordinator raises it
  with the owner. It sits beside the known failure of the P5 gate's Northern Hemisphere snow row as a **candidate cause,
  not a shown one**.

Third set (coordinator for the owner, 2026-12-20, after the independent review of PR #103, verdict "merge-ready after
the listed fixes"):
- **R8, glaciers for vegetation:** a cell is glacier (f = v = 0, not scored) where the model's own description of the
  planet says land ice (surface input, land-ice fraction or albedo map, ice data in the Earth case; file:line). A case
  file describing a planet's ice sheets is allowed (owner rule 5); no Earth-only code. Snow ≥ snow_cap stays as a second,
  dynamic criterion. Vegetation on only. **If the model has no land-ice description at all, stop and report the options
  instead of building one.** The running judged T42 segments are not restarted (their Antarctic vegetation is recorded;
  Antarctica is out of the score); the rule applies to the forest/desert starts of step 9 and every later run. Test: on
  the Earth surface input every cell the model marks as land ice is glacier at a cold start.
- **R9, restart tests:** a bitwise restart test with `diagnose = true` restarting before the diagnosed start, and one
  for the synchronous path (`veg_last` and the daily relaxation); ignored/release tests allowed; run them.
- **R10:** a ragged `veg_steps` tail in a restart is an error (restart refused with a clear message), with a test; split
  `primitive/mod.rs` below 700 lines without changing behaviour.
- **R11:** merge `origin/main` into `pv-3d` (all entries and questions of both sides kept); at the merged HEAD
  `scripts/check`, `scripts/regress --against origin/main --threads "1 4"` (PASS/FAIL and run time recorded), and the
  ignored vegetation tests; fix what fails, never weaken a test.
- **R12, label:** step 7's judged T42 map is produced by `out/pv/toyclim_10a` (10a500a = vegetation on the frozen
  Earth's physics e1153d6); stated in the PR text and in the acceptance when written; the PR's regress statement names
  the commit at which it was measured.

**Done for ruling 1:** `out/pv/scripts/t42_seg3.sh` started with `nohup` on 2026-12-20 at 14:55 local (PID 3504118). It
waits for segment 2's model (PID 3458575), then checks that the log ends with "done:", that `restart/restart.json`
exists, that `run_health.json` has `steps_above_limit` 0 and `model_day` 2922, and that `diagnostics.csv` has no
non-finite value. If all pass, it runs to day 3652.5 into `out/pv/t42_acc_s3`; otherwise it writes the reason to
`out/pv/t42_seg3.skip`. Segment 2 runs at about 13.8 s per model day, so it should end at about 20:00 local and segment 3
at about 23:00 (expected, not measured). Total T42 time then about 8.15 + 5.6 + 2.8 ≈ 16.6 h of the 24 h.

### Ruling 3: where the extra 3 W m⁻² of net TOA comes from (analysis of saved output, one thread, no run)
Tool `tools/veg_toa_attrib.py` (new), output `out/pv/veg_toa_attrib.json`, figure `docs/figures/PV/t42_toa_attribution.png`.
**Periods.** G is the T42 gate run of x81 (vegetation off), its climatology over years 2–6. V is a copy of segment 2's
climatology after its first year (`out/pv/t42_veg_year5`, days 1461–1830, jump 1's fractions; copied while segment 2
ran on). B is the bare years 1–2 of segment 1, **estimated** as 2 × (segment 1's climatology) − V, because segment 1 kept
one climatology over days 0–1461. Annual means are the mean of the 12 calendar months, sampled every 6 h.
**Checks against the exact cumulative net TOA** of `diagnostics.csv`:

| quantity | climatology | exact cumulative |
|---|---|---|
| V − B | +3.27 W m⁻² | +3.21 (5.28 − 2.07) |
| V − G | +2.57 | +2.56 (gate years 2–6: 2.72) |
| B − G | −0.69 | −0.65 |

The global totals hold. The **maps of V − B do not**: the 6-hourly sampling leaves stripes along longitude over the ocean
of ±30 W m⁻² in V − B and ±5 in V − G (figure, opened). So the place-by-place reading below uses **V − G** (two clean
climatologies). Contributions to the global mean are in W m⁻². Land is cells with land fraction > 0.5; "other" is the
rest.

| term | V − G land | V − G other | V − G total | V − B total (estimate) |
|---|---|---|---|---|
| net TOA | +2.46 | +0.12 | **+2.57** | +3.27 |
| clear-sky SW | **+4.53** | +0.73 | +5.26 | +4.32 |
| clear-sky LW | −0.56 | −0.22 | −0.78 | +0.34 |
| SW CRE | −1.75 | −0.25 | −1.99 | −1.45 |
| LW CRE | +0.24 | −0.15 | +0.09 | +0.06 |

Clear-sky SW of V − G over land, by latitude band:

| band | 60–90°N | 30–60°N | 0–30°N | 30°S–0 | 60–30°S | 90–60°S |
|---|---|---|---|---|---|---|
| contribution (W m⁻²) | +0.87 | **+2.09** | +0.89 | +0.62 | +0.08 | −0.02 |

The 0.73 W m⁻² over "other" cells is about the size of the sampling artefact.
**Reading (measured):** the extra net TOA is **absorbed sunlight over land, under clear skies**: +4.5 W m⁻² against the
vegetation-off Earth. Two thirds of it (+3.0) comes from land north of 30°N, and the largest part from snow-covered
forest (below). The rest (+1.5) is tropical and subtropical land, where trees (0.05 / 0.23, broadband 0.14) and grass
(0.10 / 0.30, 0.20) are darker than the bare 0.15 / 0.30 (0.22). Clouds take back 1.75 W m⁻² over land: land cloud cover
53.0 → 53.4 %, so this is probably mostly cloud masking over a darker ground; not separated.
Clear-sky TOA albedo of land cells (measured, 1 − asr_cs/rsdt), by the class of V's map, ice left out:

| class | annual G → V | DJF G → V (north of 20°N) | JJA G → V |
|---|---|---|---|
| forest | 0.232 → **0.152** | 0.407 → **0.210** | 0.204 → 0.147 |
| grass | 0.200 → 0.177 | 0.227 → 0.199 | 0.195 → 0.174 |
| desert | 0.194 → 0.191 | 0.210 → 0.207 | 0.188 → 0.186 |

**Against observations.** Gao et al. (2005, doi:10.1029/2004JD005190) **could not be opened** (Wiley 403), and neither
could an open copy. I used the abstract of Moody et al. (2007, Remote Sens. Environ. 111, 337–345,
doi:10.1016/j.rse.2007.03.026; abstract read on espo.nasa.gov/atom/node/9183). Its numbers are MODIS 2000–2004, Northern
Hemisphere, white-sky albedo at 0.47 µm:
- snow-free winter evergreen needleleaf forest 0.03, rising to **0.36** with snow;
- snow-covered mixed forest **0.39**;
- barren 0.87; croplands 0.04 → 0.76.

The model's visible-band surface albedo of forest cells with snow > 10 kg m⁻² in DJF north of 20°N comes from the
model's own formulas on monthly means (an estimate). It is **0.128 with the vegetation on and 0.788 with it off**,
against 0.36–0.39 observed. With the vegetation on, the snow-covered forest is **too dark by about 0.25**. With it off
(the accepted Earth), it is too bright by about 0.4. The vegetated cells see snow on the canopy only by
s_t = d/(10 z₀ₜ + d) (BATS p. 45), which is 0.02–0.03 for 0.2–0.3 m of snow at z₀ₜ = 1 m. The model has no ground snow
seen through canopy gaps (`surface/vegetation/cover.rs:49–55`). Snow-free trees in the visible band: model 0.05,
observed 0.03 for evergreen needleleaf; no other class checked. **The snow-free broadband values per class are not
checked against observations** (no table opened).
**Ruling 5: the split of the clear-sky SW change over land** (`tools/veg_sw_split.py`, new; **an estimate from monthly
means**). Method:
- Surface albedo comes from the model's formulas on each run's monthly f, v, snow and T_s.
- (i) snow masking is the change of the snow's albedo effect: (a_V − a_V without snow) − (a_G − a_G without snow).
- (ii) is the snow-free land being darker: a_V without snow − a_G without snow.
- Each part becomes a TOA change as −k · rsdt · Δa per cell and month. k is one clear-sky two-way factor, fitted by least
  squares over all land cell-months: **k = 0.587, R² = 0.89**.
- (iii) is the remainder: measured − (i) − (ii).

Contribution to the global mean from land cells (W m⁻²):

| part | 90–60°S | 60–30°S | 30°S–0 | 0–30°N | 30–60°N | 60–90°N | total |
|---|---|---|---|---|---|---|---|
| measured | −0.02 | +0.08 | +0.62 | +0.89 | +2.09 | +0.87 | **+4.53** |
| (i) snow masking | 0.00 | 0.00 | 0.00 | +0.03 | +0.88 | +0.63 | **+1.54** |
| (ii) snow-free land darker | 0.00 | +0.09 | +0.77 | +0.81 | +1.05 | +0.26 | **+2.99** |
| (iii) remainder | −0.03 | −0.01 | −0.15 | +0.04 | +0.16 | −0.03 | −0.01 |

At the surface alone (k = 1), (i) is 2.63 and (ii) 5.09. This **corrects the reading above**: the larger part (two
thirds) is the **snow-free land being darker** than the bare 0.15 / 0.30. That holds from 30°S to 60°N: trees at 0.14
broadband and grass at 0.20, against 0.22. **Snow masking is one third**, all of it north of 30°N. The remainder is
small, but k was fitted to the same data, so a small remainder is partly built in. The snow-free broadband albedo per
class is still not checked against observations (no table opened).

**Hydrology and cloud, land means (area × land fraction), G / B (estimate) / V:**
- evaporation 2.170 / 2.035 / 2.466 mm/day;
- precipitation 3.011 / 2.969 / 3.305 mm/day;
- latent heat 62.8 / 58.9 / 71.4 W m⁻²;
- soil water 75.0 / 48.3 / 104.1 kg m⁻²;
- bucket capacity 150 (fixed) / 100 (bare) / 202.7 kg m⁻²;
- total cloud 53.0 / 53.3 / 53.4 %;
- low cloud (σ > 0.68, random overlap, from the 00 UTC snapshots, so only comparable with each other) 0.336 gate /
  0.352 bare (segment 1, days 0–720) / 0.337 vegetated (days 750–1440).

**What the vegetation-off land uses** (the gate Earth; `meta.json` has `land_albedo` None and `snow_cover_scale` 8.8):
- albedo: 0.15 / 0.30 everywhere (`surface/albedo.rs:47`, set in `surface/mod.rs:280`);
- snow: blended over the whole cell by S/(S + 8.8) (`surface/albedo.rs:52`; `surface/vegetation/mod.rs:367`), with
  no canopy masking;
- roughness: `land_z0` is 0, so the default z₀ = 0.1 m applies (`surface/mod.rs:283`,
  `physics/surface_flux.rs:79,134`);
- bucket: 150 kg m⁻² (`cases/bench/q56/t42_earth_default.toml:170`, `surface/mod.rs:189`).

With the vegetation on:
- albedo: trees 0.05 / 0.23 and grass 0.10 / 0.30 (BATS; `surface/vegetation/mod.rs:145–146`);
- roughness: z₀ 1.0 / 0.02 / 0.004 m (147–149);
- buckets: 250 / 150 / 100 kg m⁻² (150–152);
- canopy snow: k = 10 (153).

So the gate Earth, whose cloud knobs were tuned with this land, has snow-covered forests as bright as snow-covered
bare ground.
**Measured vs expected.** Expected: a darker land and snow masking would raise the absorbed sunlight. Measured: it is
+4.5 W m⁻² clear-sky over land, net +2.6 against the gate Earth and +3.2 against the bare years. Not measured: the split
between snow masking and snow-free darkening, made by recomputing the albedo; and the cloud-masking part of the SW CRE
change. Nothing tuned or changed.

### Rulings R8–R12 (third set): what was done
Same session, evening of 2026-12-20, after the independent review. The T42 segments in `out/pv/` were not touched.
- **R8: STOPPED, as the ruling says, because the model has no land-ice description.** On Earth the surface input is
  one heightmap, `[surface] geography = "reference/derived/earth_heightmap.npy"` (ETOPO5, the top of the ice sheets
  with no ice/rock distinction; `cases/bench/pv/t42_forest_start.toml:174`). Land albedo is one pair for every land
  cell (`surface/mod.rs:280` `land_albedo: vec![params.albedo.land; n]`; the case key `[surface.land] albedo` is a
  scalar, `config/blocks.rs:362`, `primitive/setup.rs:86`); no albedo map is read. Land snow starts at zero
  (`surface/mod.rs:290`) and no key sets it (`config/v2/physics.rs:158–176`, the land keys). The only "glacier" in the
  model is the snow cap (5000 kg m⁻², `surface/mod.rs:190`) and SPEC.md §9.4's diagnostic mask (at the cap in every
  month, `tools/layers.py:26`). So at a cold start **0 Earth cells are glacier** at T21 and T42; the forest start of
  step 9 would set f = v = 1 on all land south of 60°S (233 of 1044 land cells at T21, 870 of 3568 at T42, from
  `reference/derived/t*/land.npy`) and on Greenland (about 49 / 154 cells in a 59–84°N, 285–350°E box, Canadian
  islands included). Options for the coordinator (nothing built): (a) a planet-description input `[surface.land]
  ice = "<map>"` (land-ice fraction, any planet; owner rule 5), used only with vegetation on as glacier (f = v = 0, not
  scored) beside snow ≥ snow_cap; for Earth from a published ice mask, e.g. ETOPO1 ice-surface minus bedrock
  (Amante & Eakins 2009, the ETOPO family of the geography) or the "permanent snow and ice" class of the MODIS land
  cover; Ramankutty & Foley class 15 is not one (polar desert, rock and ice together); (b) the same map also as land
  snow at the cap at a cold start, which changes the vegetation-off Earth (owner rule 4, Earth frozen); (c) no input:
  let the first jump remove the start's polar vegetation, as jump 1 did in segment 1, and record it (Antarctica is out
  of the score). Step 9 (forest and desert starts) waits for this choice.
  ~~Ruled (coordinator, 2026-12-20): option (a)~~ **withdrawn 2026-12-21 (owner's correction): (a) breaks "one
  general model"** (handover §1: no Earth-only variant). An observed Earth ice map is data no invented planet has, and
  it would decide where vegetation may grow from outside the model. **Ruled instead: option (c).** Glacier stays as
  the accepted design defines it, the model's own state (snow ≥ snow_cap; `docs/pv-vegetation-design.md`, guide step
  3). A cold forest start vegetates polar land, and the model's own growing-degree rule removes it at the first jump
  (seen in segment 1, jump 1). The two-start test compares end states, and the polar start is recorded beside them.
  Draft PR #129 (`pv-r8-landice`) is closed unmerged. **Question 182 (recorded, not fixed):** the snow cap of
  5000 kg/m² is never reached in runs of decades (Antarctica 454 kg/m² at day 1440), because the model has no
  ice-sheet growth. So the glacier criterion never fires on a cold start on any planet. A remedy would be general
  physics (an ice-sheet or perennial-snow scheme from a sourced paper), proposed as its own step, never an observed
  map.
- **R9: done.** New ignored tests in `crates/toyclim-headless/tests/vegetation_runs.rs`:
  `vegetation_restart_before_diagnosed_start_bitwise` (restart at day 4, `diagnose = true` in the restart; diagnosed
  start at day 6, two steps) and `vegetation_synchronous_restart_bitwise` (`coupling = "synchronous"`, `init =
  "forest"`, restart at day 10 with `veg_last` in it; the day-10 tree fraction differs from the day-5 one, so the daily
  relaxation ran). Both pass: every output file and the restart's vegetation arrays byte-identical to the uninterrupted
  20 days, run-health vegetation records equal. (A first try restarted the synchronous run at day 9, not an output
  time: the restarted run then has 9 more files, the extra end-of-run snapshot, 189 against 198; not a vegetation
  matter, day 10 used.)
- **R10: done.** `PeVegetation::load_arrays` refuses a `veg_steps` that is not whole steps of 7 ("restart refused:
  veg_steps holds N values …"), and `veg_last` must have exactly 4 values per point. Found on the way: the restart packs
  f64 values two per complex number, so an **odd number of steps comes back with one zero after it** (segment 1's
  restart, one step, is such a file); that one padding zero is accepted (f64 build, odd count, value 0), anything else
  is refused. Test `ragged_veg_steps_refused` (one and two steps load exactly; two steps cut inside the second are
  refused). `physics_step` moved unchanged from `primitive/mod.rs` into `primitive/physics_step.rs`: 730 → 662 lines.
- **R11: done.** `origin/main` (6ef662f, 66 commits) merged; conflicts only in `docs/progress.md` (status
  table: this branch's PV row and main's P8 row; entries and open questions of both sides kept). At the merged HEAD:
  `scripts/check` OK (6 min); ignored tests `vegetation_threads_and_restart_bitwise`,
  `vegetation_fixed_fractions_closure`, `fractions_changed_by_hand_close_water` and the two new ones pass; `scripts/regress --against origin/main --threads "1 4"` at 52bf80c against 6ef662f: **PASS**, 6 cases
  × 2 thread counts, every output identical to main and 1 vs 4 threads identical (18 comparisons), 67 min 26 s wall
  (nice, one run at a time, machine loaded by the T42 segment).
- **R12:** the PR text now says that step 7's judged T42 map comes from `out/pv/toyclim_10a` (10a500a: vegetation on
  the frozen Earth's physics e1153d6), and at which commit the regress was measured.
- `/code-review` (high) on the new code: no findings.

### Not done
The independent review of #103 (another session); the T42 `gdd_a11` run (needs the owner); steps 8–10 of the guide;
the split of the clear-sky SW change into snow masking and snow-free darkening; a check of the snow-free fraction behind the Antarctic vegetation of the diagnosed
start (the diagnosed climate is not kept in the restart).

### Checks
`origin/main` (abfcd17) taken into `pv-3d`: conflicts in `docs/progress.md` (both sides' entries and questions kept) and
`tools/fetch_reference.py` (both `--potveg` and `--crust1` kept). `scripts/check` after the merge (with segment 2 running): OK.

### Coupled segment c1 (years 50–60): done, not equilibrated, warming
`out/q56/coupled/c1`, from `out/q38/t42/b6` (last annual T_s 290.50 K). It ended rc 0 at 13:53 (11.1 h wall, 8 threads;
for 3 h of it the gate viewer year ran beside it on 4 threads). Numbers from the chain's checks (`out/q56/coupled/chain.log`)
and `tools/equilibrium.py`:
- **Annual global T_s, years 51–60:** 290.74 290.97 291.07 291.06 291.15 291.21 291.30 291.40 291.49 291.59 K.
  **Final year 291.59 K.**
- **Drift +0.83 K/decade** (trend +0.0833 K/yr; limit 0.02). The warming is steady: +1.09 K above b6's last year, not
  slowing.
- **Net TOA +1.92 W m⁻²** (cumulative flux), closure residual +0.021, so TOA − residual is +1.90 (limit ±0.3).
  Deep-ocean uptake 1.54 W m⁻². **NOT EQUILIBRATED.**
- **Surface heat residual 3.4e-10 W m⁻²** (largest over a row interval 1.4e-8; the stop limit is 1e-3).
- Courant max 0.78, 0 steps above 0.8. Ocean health: largest η 264, no limited cells.
- **Sea ice** (climatology of years 51–60, cell areas from the grid weights):

  | | annual mean | min / max |
  |---|---|---|
  | NH | 8.51 million km² | 0.49 (Sep) / 16.82 (Mar) |
  | SH | 0.43 million km² | 0.25 (Mar) / 0.70 (Sep) |

  b6's climatology had NH 10.95 (1.69 / 18.83) and SH 0.53 (0.25 / 0.87).
- Years outside 284–292 K: 0. The chain stops on temperature only after 10 years running outside the band. At this
  drift T_s passes 292 K about 5 years into c2, so a STOP would come in c3 if the warming goes on.
- Segment c2 (years 60–70) started by itself at 13:53.

### Coupled segment c2 (years 60–70): done, not equilibrated, the warming slowing
`out/q56/coupled/c2`, from c1's restart. It ended rc 0 at 00:05 on 2026-12-20 (10.2 h wall, 8 threads).
- **Annual global T_s, years 61–70:** 291.63 291.65 291.77 291.74 291.80 291.94 291.88 291.89 291.99 291.995 K.
  **Final year 291.995 K.**
- **Drift +0.42 K/decade** (trend +0.0416 K/yr; limit 0.02), half of c1's +0.83.
- **Net TOA +1.20 W m⁻²** (c1 +1.92), closure residual +0.020, so TOA − residual is +1.18 (limit ±0.3). Deep-ocean
  uptake 1.11 W m⁻² (c1 1.54). **NOT EQUILIBRATED.**
- **Surface heat residual 2.9e-10 W m⁻²** (largest over a row interval 1.7e-8).
- Courant max 0.80, 0 steps above 0.8. Ocean health: largest η 266, no limited cells.
- **Sea ice** (climatology of years 61–70):

  | | annual mean | min / max |
  |---|---|---|
  | NH | 7.54 million km² | 0.26 (Sep) / 15.50 (Mar) |
  | SH | 0.38 million km² | 0.25 (Mar) / 0.58 (Sep) |

  Both are below c1's (8.51 and 0.43).
- Years outside 284–292 K: 0. The last year is 0.005 K under the upper bound. A STOP on temperature needs 10 years
  running above 292 K, so in c3 it comes only if all ten of c3's years are above 292 K (the count runs across
  segments and is 0 now).
- Segment c3 (years 70–80) started by itself at 00:05.

### Coupled segment c3 (years 70–80): done; **coupled STOP T_s** (08:26 on 2026-12-20)
`out/q56/coupled/c3`, from c2's restart. It ended rc 0 at 08:26 (8.4 h wall, 8 threads). The chain then logged
`coupled STOP T_s`: all ten years were above 292 K (`OUTSIDE_RUN 10`), so the chain exited. **The coupled viewer year
did not run** (`out/q56/coupled/view` does not exist), and nothing was restarted (owner, ruling 2 of 2026-12-19).
- **Annual global T_s, years 71–80:** 292.08 292.12 292.16 292.17 292.19 292.22 292.27 292.37 292.36 292.38 K.
  **Final year 292.38 K.** The first year above 292 K was year 71 (292.075), 0.08 K over the bound.
- **Drift +0.35 K/decade** (trend +0.0349 K/yr; c2 +0.42, c1 +0.83).
- **Net TOA +0.87 W m⁻²** (c2 +1.20, c1 +1.92), closure residual +0.020, so TOA − residual is +0.85. Deep-ocean
  uptake 0.82 W m⁻². `tools/equilibrium.py`: **NOT EQUILIBRATED**.
- **Surface heat residual 2.5e-10 W m⁻²** (largest over a row interval 1.1e-8). Courant max 0.80, 0 steps above 0.8.
  Ocean health: largest η 264, no limited cells. The run is healthy; the stop is the temperature bound alone.
- **Sea ice** (climatology of years 71–80):

  | | annual mean | min / max |
  |---|---|---|
  | NH | 6.76 million km² | 0.21 (Sep) / 14.55 (Apr) |
  | SH | 0.36 million km² | 0.25 (Feb) / 0.53 (Sep) |

  The three segments' NH means were 8.51, 7.54 and 6.76.
- **Where it is heading (an estimate, not a measurement).** Between the segment means, the net TOA fell by 1.11 W m⁻²
  per K (c1 to c2) and then by 0.83 (c2 to c3). With +0.87 W m⁻² left, that gives about 1 K more warming: an
  equilibrium near 293.2–293.4 K, about 1.3 K above the chain's bound. Net TOA fell by a factor of 0.63, then 0.73,
  per 10 years, an e-folding time of about 30 years. On that pace the ±0.3 test would pass in about 30–40 more years.

| segment | years | T_s first → last (K) | drift (K/decade) | net TOA (W m⁻²) | deep-ocean uptake | NH / SH ice (million km²) |
|---|---|---|---|---|---|---|
| b6 (start) | 50 | 290.50 | — | — | — | 10.95 / 0.53 |
| c1 | 51–60 | 290.74 → 291.59 | +0.83 | +1.92 | 1.54 | 8.51 / 0.43 |
| c2 | 61–70 | 291.63 → 291.995 | +0.42 | +1.20 | 1.11 | 7.54 / 0.38 |
| c3 | 71–80 | 292.08 → 292.38 | +0.35 | +0.87 | 0.82 | 6.76 / 0.36 |

Waiting for the owner. Nothing is running.

### Continuation (ruling 1 of 2026-12-20)
Started **2026-12-20 16:28** (CET) by `out/q56/coupled_continue.sh` (nohup): script PID 3732150, model PID 3732167
(under `timeout` 3732166). Log lines in `out/q56/queue.log` and `out/q56/coupled/chain.log` as before.
- **What runs:** segments c4–c7 (years 80–90 … 110–120) with the frozen binary `out/q56/toyclim_defaults` (e1153d6,
  sha256 a8949e9b930ebc0f… checked by the script), 8 threads, each under `timeout 22h`, c4 from `out/q56/coupled/c3/restart`.
- **Case files:** `cases/bench/q56/coupled_t42_c{4,5,6,7}.toml` are `coupled_t42_c3.toml` with only `length` (the end
  day: the binary counts it absolutely), the climatology `start`, the segment number and years in the comment and
  description changed. No physics key differs.
- **Stop rules:** after a segment, on `tools/equilibrium.py` EQUILIBRATED; on a non-zero exit (Courant abort); on a
  surface heat residual above 1e-3 W m⁻² (as the chain); on a non-finite annual T_s, or steps above the Courant limit in
  `run_health.json` (new, from the ruling); after c7. **No stop on the 284–292 K band**; the annual T_s are still logged.
- **The viewer year** (not after a STOP): as the chain, one year after the last segment with `out/q56/toyclim_view`
  (cb8981c, checksum checked) and `cases/bench/q56/coupled_t42_view<last>.toml`. The chain did not run view1–view3 in
  sequence: it ran the single file of the segment it ended on (view1 = year 60–61, view3 = year 80–81). For an end at
  c4–c7, `coupled_t42_view{4,5,6,7}.toml` were made from `view3` by changing only `length`, the weather-stream and
  climatology `start`, and the comment/description (the 44 stations, 39 station fields, `thk900_600` unchanged).
  Disk: 105 GB free at the start; the gate's viewer year took 4.1 GB, a segment about 0.2 GB.
- **Dry check (measured):** the c4 case from c3's restart, 2 threads, `--length 29221day` into a scratch folder: rc 0,
  restarted at step 2805120, ran to day 29221.0 in 28 s, global T_s 290.77 K for that day (c3's last day 290.81), 0 steps
  above the Courant limit. The scratch folder was deleted. (A first try with `--length 1day` ran 0 days: the override
  is an end day, not a duration.)
- **Expected, not measured:** c1–c3 took 11.1, 10.2 and 8.4 h, so about 9–11 h per segment (vegetation runs use 4 more
  threads until about 23:00): c4 ends about 01:30–03:30 on 2026-12-21; c7 at the latest about 2026-12-22 evening, then
  6 h at most for the viewer year. From c3's numbers the ±0.3 W m⁻² test is expected to pass in 30–40 years, so in c6
  or c7, at about 293.2–293.4 K, if the estimate holds.

### Coupled segment c4 (years 80–90): done, not equilibrated, the warming slowing (recorded 2026-12-21)
`out/q56/coupled/c4`, from c3's restart. It ended rc 0 at 05:17 on 2026-12-21 (46 119 s = **12.8 h wall**, 8 threads).
The script went on to c5 at 05:17 (running, not touched). Numbers from `out/q56/coupled/chain.log` and
`tools/equilibrium.py` (run again on c4 for this entry: same output as in the log), sea ice as for c1–c3.

**Measured:**
- **Annual global T_s, years 81–90:** 292.376 292.470 292.447 292.374 292.419 292.477 292.530 292.539 292.486 292.489 K.
  **Final year 292.49 K** (c3's last 292.38). Segment mean 292.46 K (c3 292.23).
- **Drift +0.13 K/decade** (trend +0.0128 K/yr; limit 0.02, **met**; c3 +0.35, c2 +0.42, c1 +0.83).
- **Net TOA +0.596 W m⁻²** (c3 +0.873), closure residual +0.020, so TOA − residual is +0.575 (limit ±0.3, **not met**).
  Deep-ocean uptake 0.53 W m⁻² (c3 0.82). The tool's verdict, quoted:
  `TOA − residual     +0.575 W/m²  (|·| ≤ 0.3: no)` / `NOT EQUILIBRATED`.
- **Surface heat residual 2.3e-10 W m⁻²** (largest over a row interval 6.4e-9; c1–c3 2.5e-10 to 3.4e-10; stop limit 1e-3).
- **Run health** (`run_health.json`): spectral Courant max 0.795, **0 steps above the limit**, 0 above the warning level;
  vertical Courant max 0.849, 0 steps above the limit, 11 above the warning level. Ocean: largest η 263, no limited cells.
- **Sea ice** (climatology of years 81–90; the same quantity as c1–c3, Σ sic × cell area, Gaussian weights; it reproduces
  c3's 6.76 / 0.36 exactly):

  | | annual mean | min / max |
  |---|---|---|
  | NH | 6.12 million km² | 0.10 (Sep) / 14.02 (Mar) |
  | SH | 0.34 million km² | 0.24 (Feb) / 0.50 (Sep) |

  For reference, the extent (cells with sic ≥ 0.15) is NH 7.70 (0.17 Sep / 15.65 Mar), SH 0.37; c3's was NH 8.11, SH 0.39.
  The four segments' NH area means: 8.51, 7.54, 6.76, 6.12.
- Years outside 284–292 K: all 10 (logged only; no band stop in the continuation).

| segment | years | T_s first → last (K) | drift (K/decade) | net TOA (W m⁻²) | deep-ocean uptake | NH / SH ice (million km²) |
|---|---|---|---|---|---|---|
| c1 | 51–60 | 290.74 → 291.59 | +0.83 | +1.92 | 1.54 | 8.51 / 0.43 |
| c2 | 61–70 | 291.63 → 291.995 | +0.42 | +1.20 | 1.11 | 7.54 / 0.38 |
| c3 | 71–80 | 292.08 → 292.38 | +0.35 | +0.87 | 0.82 | 6.76 / 0.36 |
| c4 | 81–90 | 292.38 → 292.49 | +0.13 | +0.60 | 0.53 | 6.12 / 0.34 |

**Expected (an estimate, not a measurement), by the c3 method.** The method: the fall of net TOA per kelvin between
consecutive segment means (means of the ten annual T_s) gives a feedback λ; the equilibrium is the last year's T_s plus
the net TOA left divided by λ, over the range of the last two λ. With three-decimal means, λ was 1.14 (c1→c2), 0.81
(c2→c3) and **1.20 W m⁻² K⁻¹ (c3→c4**: TOA −0.277 for +0.230 K). With +0.596 W m⁻² left and λ 0.81–1.20: **0.50–0.73 K
more, an equilibrium near 293.0–293.2 K** (c3's estimate 293.2–293.4 K; lower by about 0.2 K). A straight line of net TOA
against the four segment means gives slope −1.03 and 293.04 K. Net TOA fell by a factor of 0.68 in this decade (0.63,
0.73 before), an e-folding time of about 26 years; TOA − residual would reach 0.3 W m⁻² about 17 years after c4's
window centre, so the 10-year test is expected to pass in c6 or c7, as expected at the start. The trend test already passes.

**Not done:** no figure, no maps beyond the global numbers and the sea-ice sums; the 12.8 h wall (c1–c3: 8.4–11.1 h) was
not looked into (vegetation runs were expected beside it until about 23:00, not checked). Analysis only, Python niced
with at most 2 threads; no program in `out/q56` and no running process was touched.

### Coupled segment c5 (years 90–100): done, EQUILIBRATED by the fixed rule, still warming (recorded 2026-12-21)
`out/q56/coupled/c5`, from c4's restart. It ended rc 0 at 18:35:15 on 2026-12-21 (47 880 s = **13.3 h wall**, 8 threads;
`c5.log`: 3652.50 model days in 47 879.64 s). `tools/equilibrium.py` returned EQUILIBRATED, so the script ended the chain
(`EQUILIBRATED at segment 5`) and started the viewer year `view5` (`out/q56/coupled/view`, `coupled_t42_view5.toml`) at
18:35:16; it is running (day 36 600 at 18:50, no error or warning line in `view.log`; not touched). Numbers from
`out/q56/coupled/chain.log`, and `out/q34/t42/check.py`, `ts_years.py` and `tools/equilibrium.py` run again on c5 for this
entry (same output as in the log, line for line); sea ice as for c1–c4 (the script reproduces c4's 6.12 / 0.34 exactly).

**The rule, as fixed before the run.** SPEC.md §9.5.2: "equilibrated when the trend of the last 10 annual means of
global-mean T_s is below 0.02 K/yr and the 10-year mean net top-of-atmosphere flux is within ±0.3 W m⁻² of the
energy-closure residual" (owner, 2026-11-21, open question 12; commit 662f27f of 2026-11-21 set the SPEC text and the
`tools/equilibrium.py` defaults). The continuation script (`out/q56/coupled_continue.sh`, ruling 1 of 2026-12-20) stops on
that tool's verdict. The label stands as the rule gives it (coordinator ruling 1 of 2026-12-21).

**Measured:**
- **Annual global T_s, years 91–100:** 292.525 292.467 292.549 292.480 292.558 292.617 292.656 292.550 292.611 292.639 K.
  **Final year 292.64 K** (c4's last 292.49). Segment mean 292.57 K (c4 292.46).
- **Drift +0.16 K/decade** (trend +0.0159 K/yr; limit 0.02, **met**, by 0.004; c4 +0.13, c3 +0.35). The T_s is **still
  rising**: an ordinary least-squares fit of the ten annual means gives +0.0159 ± 0.0050 K/yr (1 s.e.; residual standard
  deviation 0.045 K, lag-1 autocorrelation of the residuals −0.25), about 3 s.e. above zero and 0.8 s.e. below the limit.
- **Net TOA +0.301 W m⁻²** (c4 +0.596), closure residual +0.020, so **TOA − residual is +0.280** (limit ±0.3, **met**, by
  0.020). Deep-ocean uptake **0.286 W m⁻²** (c4 0.53): the TOA imbalance is matched by the heat going into the deep ocean,
  which is **still taking heat**. The tool's verdict, quoted: `T_s trend +0.0159 K/yr (|·| < 0.02: yes)` /
  `TOA − residual +0.280 W/m² (|·| ≤ 0.3: yes)` / `EQUILIBRATED`. Both tests pass by small margins.
- **Surface heat residual 2.30e-10 W m⁻²** (largest over a row interval 1.13e-8; c4 2.26e-10 and 6.4e-9; stop limit 1e-3).
  Atmosphere energy closure in `run_health.json` −0.020 W m⁻², water 2.7e-7 mm/day (c4 −0.020, −2.4e-7).
- **Run health** (`run_health.json`): spectral Courant max **0.814**, **6 steps above the warning level 0.8**, **0 above the
  limit 1.0** (longest run above 1.0: 0; the abort needs 24 in a row). All six are on one model day, day 35 404 (year 97,
  day 340): the daily maxima are above 0.8 on that day only; the peak at day 35 404.09, 43.3° S 47.8° E, level 10
  (σ 0.139), wind 135.6 m s⁻¹. The daily maxima otherwise have median 0.548 and 99th percentile 0.696 (c4 0.544, 0.686).
  `c5.log` has no line for these six steps (the model logs only the vertical warnings); they are in `run_health.json`.
  Vertical Courant max **0.851** (day 35 975.94, 9.8° N 75.9° E, level 11, σ 0.163), 35 steps above 0.8 (c4 11), 0 above
  the limit; the days above 0.8 are 35 973, 35 975, 35 976 and 36 345 (`c5.log` warns of 32 and 3 such steps at its
  last two lines). No limiter acted: ocean limited cells 0 (`max_limited_cells` 0, `ocean_limited_cells` max 0.0), heat and
  layer substeps 1; humidity-fixer largest step 6.1e-5 of the vapour (c4 5.5e-5); top-level wind max 27.2 m s⁻¹; every
  annual T_s finite. Ocean: largest η **271.8** (c4 262.6, c1–c3 263.7–266.1), largest exchange 0.064.
  The logged `max Courant` of the `c5.log` step lines (a grid-point number from the explicit tendencies, a different quantity; entry "2026-12-07 — P9 stage V1", health note)
  reached 3.092 at day 35 429.25 (c4.log at most 1.720); the spectral daily maximum that day was 0.541.
- **Sea ice** (climatology of years 91–100; Σ sic × cell area, Gaussian weights):

  | | annual mean | min / max |
  |---|---|---|
  | NH | 6.04 million km² | 0.12 (Sep) / 13.67 (Mar) |
  | SH | 0.33 million km² | 0.23 (Feb) / 0.48 (Oct) |

  The extent (cells with sic ≥ 0.15) is NH 7.49 (0.19 Sep / 15.35 Apr), SH 0.36 (0.25 Jan / 0.55 Oct); c4's was NH 7.70,
  SH 0.37. The five segments' NH area means: 8.51, 7.54, 6.76, 6.12, 6.04.
- Years outside 284–292 K: all 10 (logged only; no band stop in the continuation).

| segment | years | T_s first → last (K) | drift (K/decade) | net TOA (W m⁻²) | deep-ocean uptake | NH / SH ice (million km²) |
|---|---|---|---|---|---|---|
| c1 | 51–60 | 290.74 → 291.59 | +0.83 | +1.92 | 1.54 | 8.51 / 0.43 |
| c2 | 61–70 | 291.63 → 291.995 | +0.42 | +1.20 | 1.11 | 7.54 / 0.38 |
| c3 | 71–80 | 292.08 → 292.38 | +0.35 | +0.87 | 0.82 | 6.76 / 0.36 |
| c4 | 81–90 | 292.38 → 292.49 | +0.13 | +0.60 | 0.53 | 6.12 / 0.34 |
| c5 | 91–100 | 292.52 → 292.64 | +0.16 | +0.30 | 0.29 | 6.04 / 0.33 |

**Expected (an estimate, not a measurement): about 0.3 K more warming, an equilibrium near 292.9 K.** Method: a straight
line of the ten-year net TOA against the ten-year mean T_s of the five segments (291.196, 291.827, 292.231, 292.461,
292.565 K; +1.919, +1.201, +0.873, +0.596, +0.301 W m⁻²): slope **−1.11 ± 0.08 W m⁻² K⁻¹** (1 s.e., r = −0.992), zero
crossing **292.94 ± 0.08 K** (delta method; a bootstrap over the five points gives 292.79–293.10 at 5–95 %, a rough range
from five points). With λ = 1.11, the net TOA left gives TOA/λ = 0.301 / 1.11 = **0.27 K** (0.25–0.30 for λ ± 1 s.e.): over
the c5 mean that is 292.84 K, over the final year 292.91 K. So the remaining warming over the final year (292.64 K) is
**about 0.2–0.3 K**, an equilibrium near **292.8–292.9 K**, about **0.1–0.4 K below the c4 estimate of 293.0–293.2 K**.
The c4 method (last year plus TOA over the last two consecutive λ, 1.21 for c3→c4 and **2.82 for c4→c5**) gives 0.11–0.25 K,
292.75–292.89 K. From c4 to c5 the net TOA fell by 0.295 W m⁻² for +0.104 K (a factor of 0.51, the largest fall yet: 0.63,
0.73, 0.68 before), about 0.18 W m⁻² more than λ = 1.11 accounts for; not diagnosed (no maps of the TOA change were made).
The same line through the 50 annual points gives the same slope, −1.11 ± 0.05, and 292.94 ± 0.05 K, but the annual points
are not independent (their s.e. is too small). The ten c5 years alone do **not** support a fit (r = −0.47, slope −0.9 ± 0.6).

**Not done:** no figure (c4 made none); no maps of where the TOA or the deep-ocean uptake changed; the 13.3 h wall (c4 12.8 h)
not looked into; the six steps above 0.8 not examined beyond `run_health.json`. Analysis only (script in the session
scratchpad, `gregory.py`, niced, 2 threads); no program in `out/q56` and no running process was touched. Question 140 opened.

## 2026-12-21 (2) — PV: question 183 ruled; segment 4 (jumps 5–6) launcher waiting (branch `pv-3d`, worktree `tcm-wt-veg`)

The ruling is quoted under question 183 (rule fixed before jumps 5–6 exist: the map row is MET only if the score is
≥ 60 % at each of jumps 4, 5 and 6, otherwise NOT MET; jump 4 scored 60.70 %). No code, default, criterion or SPEC.md
changed.

- **Launcher** `out/pv/scripts/t42_seg4.sh` (not committed: `out/`), started with `nohup` on 2026-12-21 at 09:23
  local, **PID 4140637**, log `out/pv/scripts/t42_seg4.out`. It waits until no process runs `item7_launcher.sh` or
  `toyclim_main_abfcd17` (checked every 5 min; at launch: PIDs 3826175, 4135550, 4135551), waits 10 min more, checks the
  sha256 of `out/pv/toyclim_10a` against segment 3's (`f27c0baa727b45c7…`; this is the binary of segments 1–3: the git
  hash embedded in it, cc986af356a5, is the `git_hash` in the three segments' `meta.json`, and the file is dated
  2026-12-18 16:59, before segment 3 started), refuses if `out/pv/t42_acc_s4` exists or the restart is missing (reason
  to `out/pv/t42_seg4.skip`), then runs `RAYON_NUM_THREADS=4 timeout 14h nice -n 10 out/pv/toyclim_10a run --config
  cases/bench/pv/t42_acceptance.toml --restart out/pv/t42_acc_s3/restart --out out/pv/t42_acc_s4 --length 5113.5day`
  and appends rc, wall time and date to `out/pv/t42_seg4.done`.
- **Dry check (measured):** the same command, `--length 3653.5day` (the override is the end day, so one model day),
  4 threads, nice 10, into a scratch folder: **rc 0 in 28 s**, "restarted from out/pv/t42_acc_s3/restart at step
  350640", ran to day 3653.5; its `run_health.json` carried the 4 vegetation steps (not done, not converged) and 0 steps
  above the Courant limit. The scratch folder was deleted.
- **Expected, not measured:** start when item 7 ends (about midday to afternoon of 2026-12-21) plus 10 min; jumps 5
  (day 4383) and 6 (day 5113.5) about 8–10 h later (segment 2 took 8.19 h for the same 1461 days). T42 time then about
  21.1 + 8–10 h, past the 24 h of ruling 2 of 2026-12-19; the extra time is given by this ruling.
- **On completion:** score jumps 5 and 6 with the same tools and masks as jumps 1–4 (largest, 95th percentile, land mean,
  class change, oscillating cells, score), apply the fixed rule, nothing else.

## 2026-12-22 — PV step 7: jumps 5 and 6 scored; the map row MET by the rule fixed beforehand; not converged (branch `pv-step7-verdict`, worktree `tcm-wt-veg`)

**Verdict: MET.** Agreement at jumps 4, 5 and 6: **60.70, 60.17, 61.43 %** of land, each ≥ 60 % (rule of question 183, written before jumps 5–6
existed). It stays labelled "not converged by the rule". Analysis of saved output by the coordinator, with the script, masks and
thresholds of jumps 1–4 (it reproduces their five scores). No code, default, criterion, tolerance or SPEC.md changed.

### Segment 4 (measured)
`out/pv/t42_acc_s4`, `out/pv/toyclim_10a`, days 3652.5 → 5113.5, 35 627 s = 9.90 h at 4 threads, rc 0. Closure (atmosphere) −0.021 W m⁻²,
+1.7e-7 mm/day; spectral Courant max 0.775 (day 4626), 0 steps above 0.8. T42 time of the four segments: 31.0 h.

### Score per jump (measured)
| state | day | largest (all / compared land) | 95th pct | land mean | class change (all / compared) | agreement (judged) | with ice | open shrubland as desert | Claussen grouping (reported only) | capacity (kg m⁻²) |
|---|---|---|---|---|---|---|---|---|---|---|
| jump 4 | 3652.5 | 1.000 / 0.60 | 0.2205 | 0.0494 | 5.0 / 5.5 % | 60.70 % | 63.21 | 53.99 | 68.60 | 202.2 |
| **jump 5** | 4383 | 1.000 / 0.68 | 0.2189 | 0.0522 | 6.1 / 6.7 % | **60.17 %** | 62.74 | 53.65 | 68.01 | 202.2 |
| **jump 6** | 5113.5 | 1.000 / 0.78 | 0.2360 | 0.0559 | 5.9 / 6.5 % | **61.43 %** | 63.87 | 54.54 | 67.15 | 201.1 |

No snapshot falls on day 4383 itself; jump 5 is scored on the next one (step 423360). The fractions are bit for bit constant from there
to step 489600, and the recomputed largest and mean changes equal the model's own log at both jumps.

- **The iteration is not settling further:** the land-mean change rose, 0.049 → 0.052 → 0.056. The entry of jump 4 read a slow settling; jumps 5–6
  do not bear that out. The map moves about 5–6 % of land between classes per jump, on two-year climates.
- **Oscillating cells** (v changes > 0.3 with opposite signs in jumps 5 and 6): 12, 0.63 % of land. Six are in the south-western US (29–35°N, 242–248°E;
  reference grass), six in the Sahara and Arabia/Iran (21–27°N; reference desert). Tree fraction: 1 cell. Class back to its jump-4 value: 2.4 % of land.
- Same class at jumps 4, 5 and 6: 90.4 % of land; agreement on those compared cells 62.2 %.

**Jump 6, 3 × 3 table** (rows reference, columns model, % of compared land):

| | model forest | model grass | model desert |
|---|---|---|---|
| reference forest (44.2 %) | 42.4 | 1.8 | 0.0 |
| reference grass (44.1 %) | 25.8 | 18.2 | 0.1 |
| reference desert (11.7 %) | 0.7 | 10.2 | 0.8 |

### What the MET does not say
- **The model has almost no desert:** 0.9 % of compared land against 11.7 %; only 0.8 of those 11.7 points agree. The Sahara and Arabia are grass. The
  measured companion is the rain over dry land (Sahara 3× observed, known limitation 1).
- **Too much forest:** 69.0 % against 44.2 %. Tundra, steppe and African savanna are forest. Africa agrees on 40.1 % only (Australia 86.1, Europe
  77.7, North America 69.8, South America 67.6, Asia 63.2).
- The margin (0.17 points at jump 5) is smaller than the spread between jumps (1.3 points over jumps 4–6). With open shrubland counted as
  desert, the score would be 53.7–54.5 %; the accepted table counts it as grass.

Net TOA over days 3652.5–5113.5: +5.27 W m⁻² (prescribed SST; +5.39 in the two years before); precipitation 3.43 mm/day.

**Figure** `docs/figures/PV/t42_acceptance_jump6.png` (opened), same panels as jump 4's: forest over the boreal belt to the Arctic coast, the eastern US, Europe,
eastern Asia, the Amazon, the Congo and south-east Africa; grass over the Sahara, Arabia, central Asia, the south-western US and Australia, and a
patch in the Canadian prairies new at this jump; desert in a few cells of the western Sahara, the Namib, and the ice of
Greenland and Antarctica. Red (differs): tundra, central Asia, the Sahara and Arabia, the African savanna, the cerrado.

### Rulings (coordinator, 2026-12-22)
- **Question 183 closed:** map row MET. No further jump and no new stopping rule: the fixed rule excludes extra jumps after the result.
- **Steps 8–10 go next.** Since the iteration wanders, a vegetated equilibrium is always quoted with its jump number and the ±1 point spread.

### Not done
- Steps 8 (P5 scorecard with vegetation), 9 (forest and desert starts) and 10 (other worlds). T21 beside the T42 map to the same day.
- `scripts/check` was not run locally: docs and one figure only; CI runs it.

### 2026-12-30 — Vegetation against a fixed climate, V1 to V3: the deserts return with evaporating rain, the rule can do it, the map only trembles with the weather (branch `vegetation-side-line`)

Allowed by the owner on 30 December. Text with limits committed before the first number (0e9e09c), results there: `docs/plans/vegetation-fixed-climate.md`. Tool `tools/veg_fixed_climate.py`. No model run, no default, criterion or verdict changed. **All model numbers: untuned Earth, plants without effect on the climate.**

- **Test of the tool passed:** the six saved maps of the coupled runs repeat to 2e-16; by monthly means 99.2 % of the land in the same class.
- **V1, limits met ("they return"):** desert found 10.9 → **74.8 %** of the reference's, 81 % of the model's in the right place, desert share 1.6 → 10.9 % (reference 11.7), score 61.0 → 68.2 %. Carries: smooth sea surface and 3a. The 12 h and 2.4 h years without 3a have no deserts (2 to 3 % found). The Sahara is too dry now (35 mm a year, observed 54); inner Asia stays without desert.
- **V2 ("the rule can do it"):** with the observed climate 74.1 % score, 58.3 % found. The rain decides, not the temperature. Too much forest is mostly the rule's (61 % against 44 with the real climate).
- **V3 ("weather alone"):** two-year means of unchanged plants differ by 0.056 of the land mean, the coupled jumps by 0.049 to 0.056; ratio 1.07. It falls with the root of the years. The rule "largest change < 0.01" can't be met. A stopping rule is proposed in the plan; the owner's.
- **Figure** `docs/figures/PV/fixed_climate_deserts.png`, opened, described in the plan.
- V4 and V5: next entry.

**In plain words.** The missing deserts of December came from too much rain. With the repaired rain the Sahara is a desert again. The plant rule is good enough for a fair map, with too much forest. And the December map had settled as far as two-year means allow; the rest was weather.
