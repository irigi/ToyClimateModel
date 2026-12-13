# Proposal: a scale-selective (lateral) viscosity for the wind-driven layer (P6b)

Status: **proposal only, not coded** (owner decision on question 34, step 2: no Stommel width passed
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
the interior is Sverdrupian at any A (eq. 22), and the western layer has the width (A/β)^{1/3} (eq. 24; its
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
