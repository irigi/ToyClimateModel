# Proposal: a scale-selective (lateral) viscosity for the wind-driven layer (P6b)

**The line ended on 2026-12-14 (owner decision on question 38): not adopted, the only friction is "stommel". The code, its keys
and its tests are not in the tree; they are at the tag `munk-record-2026-12-14`.** This file is the record.

Status of 2026-12-13, superseded by the line above: coded behind `friction = "munk"` (question 35); the no-slip scheme fails its
tests (M1, M2), and so does free slip ("Question 37, step 2", at the end). Originally: proposal only, not coded (owner decision on question 34, step 2: no Stommel width passed
(a)–(d), so none is adopted and this proposal is written instead). Any change of a default needs the owner.

## Why

The layer's only friction is linear (Rayleigh) friction r on the velocity, set by a Stommel width of 1.5
cells at 30° (SPEC.md §9.4.8 [knob]). In Stommel's (1948) solution the interior transport reaches the
Sverdrup value only within about βb²/(π² r) of the eastern coast (b the meridional size of the gyre); farther
west it saturates. The width scan of question 34 measured this directly:

| width [cells] | rule 4, T21: layer / Sverdrup, worst row | rule 4, T42 | Stommel test (T42) | grid wave | planets, restart |
|---|---|---|---|---|---|
| 1.5 | 0.12 (miss 88 %) | 0.22 (miss 78 %) | 6.2 % | none | pass |
| 1.0 | 0.15 (85 %) | 0.29 (72 %) | 7.6 % | none | pass |
| 0.75 | 0.18 (82 %) | 0.37 (63 %) | 8.5 % | none | pass |
| 0.5 | 0.23 (77 %) | 0.49 (51 %) | 9.3 % | none | pass |

(rule 4: 20 %; Stommel test: 10 %.) The analytic Stommel solution itself predicts these ratios (0.15–0.46);
a 20 % interior needs r/β ≲ 0.45 b²/(π² L), about 30 km in a 2200 × 6500 km basin, i.e. ≈ 0.1 cell at T42
and ≈ 0.05 cell at T21: far below the grid, where a linear-friction boundary layer cannot be represented.
**Linear friction cannot give both a resolved western boundary layer and a Sverdrup interior at T21–T42.**

## The scheme proposed (Munk 1950, `docs/papers/munk1950.md`)

Munk replaces bottom friction by lateral friction A ∇²u (vertically integrated: (A ∇⁴ − β ∂/∂x) ψ = −curl τ,
eq. 6), with no slip at the coasts (eq. 7). The ∇⁴ term is negligible at the scale of the wind pattern, so
the interior is Sverdrupian (eq. 22) **when δ = (A/β)^{1/3} ≪ (b⁴ / π⁴ L)^{1/3}, not at any A** (corrected
2026-12-13, question 35 step 2, below), and the western layer has the width (A/β)^{1/3} (eq. 24; its
transport is 1.17 times the interior's, independent of A, eq. 26).

1. **Momentum:** add A ∇²u to the layer's momentum equations on the C grid (u and v points), in the
   stress-divergence form on the sphere that conserves angular momentum and only removes kinetic energy;
   no slip on closed faces (Munk's eq. 7b): the tangential velocity at a coast is 0, through ghost values of
   opposite sign.
2. **A from a numerical rule, the same for every planet and grid:** the Munk width (A/β)^{1/3} equals c grid
   cells at every latitude: **A(φ) = β(φ) (c · a cos φ · Δλ)³**, β = 2|Ω| cos φ / a, with c a [knob] chosen
   by the same kind of rule as ruling 2 (the smallest c that passes the tests below). Munk took A constant;
   a latitude-dependent A is a labelled departure, needed because a constant A that resolves the layer at 30°
   would limit an explicit step to about 20 s at the polar rows of T21 (Δx ≈ 23 km there), while
   A ∝ cos⁴ φ keeps the explicit limit Δx²/(8A) = 1/(8 β Δx) ≥ 8700 s at T21 and ≥ 17 000 s at T42 (worst at
   the equator; the meridional spacing gives the same order). Estimates for c = 1: A ≈ 3 × 10⁶ m² s⁻¹ at 30°
   at T21, 4 × 10⁵ at T42 (Munk's own 5 × 10³ m² s⁻¹ is for 60 km layers).
3. **Linear friction lowered to a floor:** r = `friction_min` alone (no Stommel width). With r/β above about
   30 km the interior is again friction-limited (rule 4), so the floor would have to fall from 1e-6 to about
   5e-7 s⁻¹ on Earth (r/β ≈ 25 km at 30°; e-folding 23 days). A slow rotator (β → 0, so A → 0) keeps the floor,
   which gives it a steady state as now.
4. **Keys** (`[surface.ocean]`, model = "wind_driven"): `friction = "stommel" | "munk"` (default "stommel"
   until the owner rules), `munk_cells` (c), `friction_min`. "stommel" stays bitwise the present code.

## Tests before any 3-D run (to be stated in the test file before the first run)

- **Munk gyre:** the basins of rules 1 and 4 (`tests/ocean_layer.rs`), steady state against Munk's western
  solution (eqs. 20W, 21W) and interior (eq. 22): ψ within 10 % beyond the first countercurrent, the
  boundary-current transport 1.17 times the interior's within 10 %, at T21, T42, T85.
- **Sverdrup interior:** rule 4 (20 %) at T21 and T42.
- **Grid-scale waves:** rule 5 adapted: ψ along each row against Munk's profile, which itself has one
  countercurrent (v changes sign twice); no further extremum above 1e-3 of the row's maximum.
- **Energy:** without wind, the viscous term never adds kinetic energy (step by step), and with A = 0 the
  free-flow test is unchanged.
- **Planets, restart, threads:** `tests/ocean_heat.rs` rule 5 and `tests/ocean_coupled.rs` bitwise tests.
- **Off:** "stommel" bitwise identical (`scripts/regress`).
- Then the steady Earth layers of question 33 step 2 at T21 and T42 with the model and ERA5 stress, and only
  after that a coupled run.

## Expected (not measured)

At T42 the interior would carry the Sverdrup transport of the model's stress (North Atlantic about 34 Sv at
32° N, North Pacific about 52 Sv; ERA5 stress 23 and 43 Sv; `docs/progress.md`, question 33 step 2) plus the
17 % of the countercurrent in the boundary current; the 15–70 Sv size row would then be decided by the winds,
not by the friction. At T21 the North Atlantic Sverdrup transport is 14–16 Sv.

## Not read

Bryan, Manabe & Pacanowski (1975) and Griffies (2004) on resolving the Munk layer in coarse models: not
fetched; no number here comes from them. Munk (1950) sections 5–10 (pages 85–93) not read.

## Question 35, step 2: analytic estimate (before coding; `out/q35/munk_estimate.py`, output `munk_estimate.txt`)

For a gyre ψ = Ψ(x) sin(πy/b) in a basin of width L, the interior equation (d/dx ≪ π/b) is
β Ψ_x = F + ε β Ψ, ε = (A k⁴ + r k²)/β, k = π/b, so Ψ / Ψ_Sverdrup = (1 − e^{−R})/R with R = ε (L − x). The viscous
term at the gyre's scale against β/L is **R_A = A k⁴ L / β**, and with the proposal's A = β (c Δx)³,
**R_A = (π/b)⁴ L (c Δx)³**, independent of β. Rule 4 (20 %) needs R ≤ 0.464. So Munk's statement holds only when
δ ≪ (b⁴/(π⁴ L))^{1/3}, 340 km in rule 4's basin (2224 × 6500 km): Munk's own δ was about 60 km; ours is c × 271 km
at T42 and c × 542 km at T21. The proposal's "Sverdrupian at any A" was wrong and is corrected above.

| rule 4 basin, r = 0 | c = 0.5 | 0.75 | 1.0 | 1.25 | 1.5 | largest c passing |
|---|---|---|---|---|---|---|
| T42, at the wall | 0.97 | 0.90 | 0.78 | — | 0.47 | 0.97 |
| T42, at 6δ from the wall | 0.97 | 0.92 | 0.83 | 0.72 | 0.61 | 1.07 |
| T21, at 6δ | 0.83 | 0.61 | 0.42 | 0.32 | 0.28 | 0.54 |

With the proposal's floor r = 5e-7 alone R_r = 0.33 (r/β = 25 km), which leaves little for A: the largest passing c at
T42 falls to 0.79; hence the Munk friction default 1e-7 (R_r ≈ 0.05). Earth's basins are taller (15°–45°N): North
Atlantic passes for c ≤ 2.25 (T42) and 1.13 (T21), North Pacific ≤ 1.54 and 0.77.

**The smallest c the grid resolves.** Griffies and Hallberg (2000), Mon. Wea. Rev. 128, 2935–2946, §2e (p. 2938;
GFDL copy https://www.gfdl.noaa.gov/bibliography/related_files/smg0002.pdf, read): "With Laplacian friction, the Munk
boundary layer L_bdy has a width proportional to (A/β)^{1/3} … if the boundary layer is not resolved by the model grid,
that is, if Δx > L_bdy, then the model's circulation will be noisy (e.g., Bryan et al. 1975) … A common practice is to
allow at least two grid points within the Munk layer." Read as (A/β)^{1/3} ≥ Δx: **c ≥ 1**. (The MOM5 manual, chapter 25,
read in part, gives no number; Bryan, Manabe and Pacanowski 1975 refused, 403.)

**Expected before coding:** at T42, c = 1 passes rule 4 (0.83 at 6δ) only with r ≲ 1.6e-7; at T21 no resolved c passes.
So a resolved c was expected to pass at T42, and the scheme was coded (step 3).
**What the estimate missed:** no slip on a zonal coast makes a sidewall layer of width ℓ ≈ (A L / β)^{1/4} =
(c³ Δx³ L)^{1/4} (Pedlosky; balance of A ∂⁴ψ/∂y⁴ against β ψ_x): about 600 km at T42 with c = 1 (b = 2224 km), 1000 km
at T21. The estimate above has no zonal walls.

## Question 35, step 3: the no-slip scheme fails M1 and M2 (STOP)

Coded as above (`surface/ocean_wind/viscosity.rs`, keys `friction`, `munk_cells`, `munk_friction`), tests in
`tests/ocean_munk.rs` stated before the first run (M1–M5). Measured (25 g′, steady):

- M4 (energy) passes: Σ E u·t = −2Φ to rounding, one step of 1/rate keeps 0.71 of the energy, A = 0 bitwise.
- The exact row solution reproduces Stommel (A → 0) to 1e-3 and Munk's overshoot 1.160 (1 + e^{−π/√3} = 1.163).
- **M1 fails:** T42 ψ max 13.8 Sv against 27.9 exact, interior error 50 %, boundary current 59 %; T85 51 % / 47 %.
- **M2 fails at every c at T42** (no slip, production A): worst row 64 % (c = 0.5), 77 %, 86 %, 92 %, 94 % (c = 0.5 … 1.5).
- M3 (no grid wave): no extra reversal except 1 row (c = 0.5, T42) and 2 rows (M1 T85).
- **Diagnostic (not a rule):** the same M1 basin with **free slip at the zonal walls** (no slip at the meridional walls,
  as the separable reference): boundary current within 7 % (T42) and 2 % (T85) of the exact solution, rule 4's worst row
  14 % (T42) and 7 % (T85), interior error 14 % / 26 % (largest near the eastern wall, where ψ → 0). So the operator
  reproduces Munk's solution when the boundary conditions agree; the failure is the zonal no-slip layer, which the
  analytic estimate and the test's reference left out. Not a coding error found; no independent check of the no-slip
  case exists.
- Per the owner's stop condition, no steady Earth layers were run with it.

## Question 37: the free-slip reference (derivation; written 2026-12-13 before the run)

Owner ruling 1 on question 37: free slip at every coast. Ruling 2: M1 is restated against the
free-slip reference, from a fetched, cited source, or a derivation written here.

**Fetched and read:** R. Farneti, *Physical Oceanography* lecture notes, ICTP 2023, ch. 5–6
(`PDO_notes_2023_ch5_6.pdf`, ictp.it), §6.3.1, eq. 6.95 and p. 66. It defines the two conditions
for the Munk model, quoted: "1. Zero vorticity (ζ = 0). Since ψ = 0 along the boundary, this is
equivalent to ∂²ψ/∂n² = 0 … At x = 0, this condition becomes ∂v/∂x = 0: there is no horizontal shear
at the boundary. This is called a 'free-slip' condition. 2. No flow along the boundary … ∂ψ/∂n = 0
… a 'no-slip' condition. Either could be used, and we will solve the 'no-slip' problem." It solves
only the no-slip case (its eq. 6.102).

**Not found or not read:** a fetched source that gives the free-slip Munk solution. Pedlosky
(*Ocean Circulation Theory*, 1996) and Vallis (*AOFD*) were not fetched. Three other lecture notes
returned no usable text: UBC EOSC 512 ch. 5 and EOSC 579 "lecture_munk" (the free-slip case is not
in either), and Trieste "CD notes ch6–7" (over 10 MB, not fetched).
The solution below is derived here.

**Problem.** On the β-plane, 0 ≤ x ≤ L, 0 ≤ y ≤ b, with Munk's eq. 6 plus linear friction r:

  A ∇⁴ψ − r ∇²ψ − β ψ_x = −curl τ / ρ, with curl τ = −F sin(π y / b).

Take ψ = Ψ(x) sin(k y), k = π / b. Then ψ = 0 and ψ_yy = −k² ψ = 0 on y = 0 and y = b. On a zonal wall
ψ_yy = 0 is ζ = 0 (ψ_xx vanishes along the wall because ψ does). So the separable form holds free
slip on the north and south walls exactly. Ψ satisfies

  A Ψ'''' − (2Ak² + r) Ψ'' − β Ψ' + (Ak⁴ + rk²) Ψ = G, with G = F/ρ,

with free slip on the east and west walls: Ψ = 0 and Ψ'' = 0 at x = 0 and at x = L.

The solution is a constant, G / (Ak⁴ + rk²), plus four exponentials e^{μx}. The μ are the roots of
A μ⁴ − (2Ak² + r) μ² − β μ + (Ak⁴ + rk²) = 0. The four boundary conditions fix the four
coefficients. The test code solves this 4 × 4 system exactly (`exact_row`, `free = true`). The
no-slip version (`free = false`) replaces Ψ'' = 0 by Ψ' = 0.

**Western layer, δ ≪ b, L, r = 0.** Write ξ = x/δ with δ = (A/β)^{1/3}. At leading order,
φ'''' − φ' = 0 for φ = Ψ − Ψ_I. The roots decaying to the east are λ = −1/2 ± i√3/2. With
φ = Re(C e^{λξ}):
- Ψ(0) = 0 gives Re C = −Ψ_I;
- Ψ''(0) = 0 gives Re(C λ²) = 0, with λ² = −1/2 − i√3/2, so Im C = Re C / √3.

Hence

  Ψ = Ψ_I [1 − e^{−ξ/2} (cos(√3ξ/2) − sin(√3ξ/2)/√3)].

(No slip, Ψ'(0) = 0, gives the + sign: Munk's layer.) The free-slip ψ has its maximum where
v ∝ Ψ' = 0, at ξ = 4π/(3√3) = 2.418. There ψ = (1 + e^{−2π/(3√3)}) Ψ_I = 1.298 Ψ_I. Munk's no-slip
value is 1 + e^{−π/√3} = 1.163 at ξ = 2π/√3. On the wall v = Ψ'(0) = Ψ_I/(√3 δ), a jet against the
coast instead of v = 0. The test `exact_row_solution_free_slip_layer` checks the exact row solution
against this formula and against 1.298.

## Question 37, step 2: free slip, one round, result (2026-12-13): STOP

The tests were restated and committed first (ce7a797). Then the coasts were changed to free slip
(a corner that touches a closed face carries no ζ term), and the tests ran once. Logs:
`out/q37/munk_ignored.log`, `out/q37/planets_floor.log`, `out/q37/regress.log` (git-ignored).

| Rule | Case | Measured | Limit | Expected before the run | Result |
|---|---|---|---|---|---|
| free-slip reference | exact row vs layer formula | 2.9e-3 off; maximum 1.300 | 0.01; 1.298 | — | pass |
| M1 | T42, constant A, δ = 1 cell | interior **10.82 %**, boundary current 9.43 %, ψ max 35.36 / 32.38 Sv | 10 %, 10 % | pass | **FAIL** (interior) |
| M1 | T85 | interior 3.78 %, boundary current 7.15 % | 10 %, 10 % | pass | pass |
| M1 | T21 (record) | no point qualifies: 4πδ/√3 and 2δ from the walls leave none | — | — | vacuous |
| M2 | T42, c = 1, r = 1e-7 | worst row 0.78 of Sverdrup (**22.0 %** short; 16 columns beyond) | 20 % | 0.83 (17 %) | **FAIL** |
| M2 | T21, c = 1 (record) | 73 % short | — | 58 % short | record |
| M3 | every basin, T21 and T42, every floor | 0 rows with extra reversals (except c = 0.5 at T42: 6 rows) | 0 | — | pass at c ≥ 0.75 |
| M4 | energy | Σ E u·t = −2Φ = −6.243e9; energy kept 0.784 after one step of 1/rate | — | — | pass |
| M6 | solid body, T42, c = 1 | largest \|−t_u/u\| **3.43e-8 s⁻¹** at 1.4°; −2.69e-8 at 54° | 0.1 × floor | 3.45e-8 (analytic) | **FAIL** at every candidate floor up to 1e-7 |
| M7 | floor scan | M3 and the planet and grid checks pass at 1e-9, 1e-8, 1e-7 and 1e-6 | — | — | floor = **1e-9** (smallest candidate) |

Notes:
- **M6 against the floor of M7.** The rule picks the floor 1e-9, so the false drag is 343 times
  the allowed tenth (1e-10). Even the old floor 1e-7 gives 0.34 of it, so ruling 4 is broken
  either way. The discrete operator matches the analytic (2A/a²)(1 − 4 tan²φ) to 1 % in every row.
  So the false drag comes from the form (div–curl with A ∝ cos⁴φ), not from a bug.
- **M1 at T42** misses by 0.8 points; at T85 it passes with room (3.8 %). The error falls with
  resolution, as a discretisation error of a layer one cell wide would.
- **M2 at T42.** Measured 0.78 of Sverdrup against 0.83 expected. The analytic estimate was
  0.05 too optimistic.
- The width scan (M2 at T42) passes only for c ≤ 0.75 (13.1 %; 3.1 % at c = 0.5). Those widths are
  below one cell, which Griffies & Hallberg (2000) call unresolved, and c = 0.5 shows grid
  reversals in 6 rows.

**Stop (owner rules for question 37):** M1 and rule 4 still fail with free slip after this one
round, and the false drag breaks ruling 4. Steps 3–5 (review, steady Earth layers, proposal) are
not done. The code stays behind `friction = "munk"`. "stommel" is checked bitwise by the
regression in the progress entry.
