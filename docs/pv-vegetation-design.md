# PV — vegetation: design (item 1, single column)

Written 2026-12-13 before the code, on branch `pv-vegetation`, for the owner's decision on question 34,
step 7: the single-column tests of PV (SPEC.md PV item 1) with `mode = "off"` bitwise identical to the
code before PV (item 2). No 3-D run of PV. Sources and their constants: [papers/vecode.md](papers/vecode.md).
Where this note departs from SPEC.md §9.4.10 the paper wins (project rule); every departure is listed
in the last section.

## 1. State

Per land point two fractions of the land area, as in VECODE (Brovkin et al. 2002, eqs. A8–A10):

- tree fraction f ∈ [0, 1];
- vegetated fraction v ∈ [0, 1], f ≤ v.

Grass g = v − f, bare b = 1 − v. SPEC.md writes the state as (f_t, f_g); (f, v) carries the same
information and is what the paper integrates. Ocean-only points hold zeros and are never touched.

## 2. Equilibrium f*, v*

Inputs: an *annual climate* per point (one orbit's climatology):

- T̄: mean surface air temperature (`tas`) \[K\];
- GDD₀: growing degree-days above 0 °C \[K d\];
- P: mean precipitation rate (rain + snow) \[kg m⁻² s⁻¹\], used as mm per 365.25 days.

Forms (paper wins; constants in papers/vecode.md):

- **Trees**, Brovkin et al. (1997) eq. (2), the paper SPEC.md cites:
  f_B(T, P) = f_max (1 − e^{−β(T−T_min)}) P^α / (P^α + a e^{γ(T−T_min)}) for T > T_min, else 0,
  with T = T̄ in °C, P in mm/yr. The GDD form of the tree equation (Brovkin et al. 2002, A11) cannot be
  used: its constants c, a, a_for, b are not published in any source that could be read.
- **Vegetated fraction**, VECODE as given by Bathiany et al. (2012) eq. (1), in GDD₀ and P:
  v* = 1 − d*, d* = 1 (P < P₁), 0 (P > P₂), else 1.03 / (1 + α_d ((P − P₁)/e^{γδ})²) − 0.03,
  P₁ = β_d e^{γδ/2}, P₂ = P₁ + e^{γδ}/√(0.03 α_d), δ = GDD₀ − 900 K d.
- **Combination:** f* = min(f_B, v*), v* as above. The min keeps g* = v* − f* ≥ 0; in VECODE f̂ and v̂
  come from one fitted family that keeps f̂ ≤ v̂, which two separately fitted forms do not guarantee.

**Calendar (rule 5).** Plants count time in days, not orbits. So:

- P is converted with 365.25 days per "year" whatever the orbital period;
- GDD₀ is computed from the climatology split into n = 12 equal parts of the orbit (the Köppen rule of
  SPEC.md §9.4.9): GDD₀ = (365.25 d / n) Σₖ max(T̄ₖ − 273.15 K, 0), T̄ₖ the mean `tas` of part k;
- a planet without seasons gets 12 equal parts and the same formula; a permanent day side at 20 °C has
  GDD₀ = 7305 K d on any orbit.

On Earth the monthly form gives a little less than a sum of daily means where months straddle 0 °C
(about the first and last month of the growing season). This is a labelled generalisation.

## 3. Dynamics

df/dt = (f* − f)/τ_t; dv/dt = (v* − v)/τ_v, τ_v = τ_g for v ≥ v_min, τ_t for v < v_min (Brovkin et al.
2002, A8–A10, v_min = 0.1). Integrated exactly over a step Δt with f*, v*, τ held:
x ← x* + (x − x*) e^{−Δt/τ} (stable for any Δt, the right τ by construction; τ_v chosen from v at the
start of the step). Then f ← min(f, v): when the vegetation recedes faster than the trees, the trees go
with it (grass cannot be negative). τ_t = 100 yr, τ_g = 10 yr: VECODE computes τ from NPP and publishes no
fixed value; these are the ends of Claussen et al. (1999)'s ranges ("years to a decade" for semidesert
vegetation, "a century for boreal forests"). Knobs, not tuned.

## 4. Coupling

- **synchronous**: every simulated day (Δt = 86 400 s) the fractions take one exact step with f*, v*
  from the climatology of the last completed orbit. Until the first orbit is complete they do not move.
- **asynchronous** (default for equilibrium experiments): iterate (a) run N orbits (default 2) with the
  fractions fixed, (b) f*, v* from that climatology, (c) x ← x + w (x* − x) for f and v (w = 1 by
  default: jump to the equilibrium, the "equilibrium mode" of Bathiany et al. 2012 and Claussen 1994),
  then f ← min(f, v), (d) stop when max |Δf|, |Δv| over land < tolerance (default 0.01), or report "not
  converged" after `max_iterations` (default 20). The result is an equilibrium, not a transient.
- Code: [`vegetation::iterate_asynchronous`] takes a closure "run with these fractions, return the
  climatology", so the single column, the tests and later the 3-D model use the same driver. In this
  branch the SCM implements both modes; **the 3-D model refuses `mode = "prognostic"`** (an error at
  set-up) until PV item 3 builds its coupling.

## 5. Config

```toml
[vegetation]
mode = "off"               # default; "prognostic"
init = "diagnosed"         # default; "forest" | "desert" | "map:<file>"
coupling = "asynchronous"  # or "synchronous" or "fixed" (the cover of `init` or of the restart is held; V4, 2026-12-30)
# optional, asynchronous only (defaults shown):
years = 2                  # orbits per iteration
relaxation = 1.0           # w of step (c)
tolerance = 0.01
max_iterations = 20
```

- `forest`: f = v = 1 on land that is not glacier (snow below the snow cap); 0 on glacier.
- `desert`: f = v = 0.
- `diagnosed`: the first orbit runs bare; then f, v = f*, v* of that orbit's climatology.
- `map:<file>`: 3-D only (not built); the single column refuses it.
- A config without `[vegetation]`, or with `mode = "off"`, builds no vegetation state.

## 6. Surface parameters from the fractions

Weights w = (f, g, b) = (f, v − f, 1 − v).

- **Snow-free albedo, per band:** α₀ = Σ wᵢ αᵢ; trees 0.05 / 0.23, grass 0.10 / 0.30 (BATS 1993, types 3 and
  2), bare the cell's bare-land albedo (`land_albedo`, default 0.15 / 0.30; a soil map can replace it).
- **Snow and canopy masking:** snow cover of grass and bare ground s = S/(S + S_c) (the model's existing
  rule); of the tree canopy s_t = d/(10 z₀ₜ + d), d = S/ρ_snow (BATS p. 45, F_sn). Albedo
  α = Σ wᵢ ((1 − sᵢ) α₀ᵢ + sᵢ α_snow). The snow fraction that evaporates as sublimation is
  s_eff = Σ wᵢ sᵢ (same partition rule as today, with s_eff in place of s).
- **Roughness:** ln z₀ = Σ wᵢ ln z₀ᵢ, trees 1.0 m, grass 0.02 m (BATS types 3, 2), bare 0.004 m (Brovkin et
  al. 1998, Table 2). A pure state returns its knob exactly (no exp∘ln round trip).
- **Bucket capacity:** W_max = Σ wᵢ Cᵢ, C = 250 / 150 / 100 kg m⁻² (LOVECLIM bucket depths 0.25 / 0.15 /
  0.10 m, Goosse et al. 2010 Table 3). The pure-grass value equals today's 150. The SPEC.md statement
  "the Earth land mean stays 150 kg m⁻²" is a property of the Earth equilibrium map (item 3); it cannot be
  checked in a single column and no scale factor is applied here.
- **β:** each type draws on the water within its own root depth, the bucket being stored from the bottom
  up (it drains downward): with Cᵢ' = min(Cᵢ, W_max), βᵢ = clamp((W − (W_max − Cᵢ'))/(0.75 Cᵢ'), 0, 1),
  β_soil = Σ wᵢ βᵢ. The deepest type has Cᵢ' = W_max and gets Manabe's β = min(1, W/(0.75 W_max)); a pure
  state is exactly Manabe's bucket with W_max = Cᵢ. The bare part only sees the top C_b = 100 kg m⁻²: this is
  how "the bare-soil part limited to a thin top layer" is realised. The bottom-up storage is this note's
  assumption, not a paper's; 100 kg m⁻² is LOVECLIM's desert bucket, which is not thin (BATS's upper soil
  layer is 0.1 m deep). Open question for the owner.
- Tile β = s_eff + (1 − s_eff) β_soil, as today.

All of these are continuous in (f, v) (sums, products, min/clamp and exp of continuous functions; the
only kink is min(Cᵢ, W_max), continuous) and reproduce the knobs exactly in the pure states.

## 7. Energy and water while the fractions change

- The fractions change **between** physics steps (after `apply_physics`), never inside the surface solve,
  so one step sees one consistent set of parameters.
- **Water:** a change of fractions changes W_max but not the stored water W or snow S. If W > W_max, the
  excess leaves as runoff (`mrro`) in the next land step through the existing overflow; the water budget
  counts runoff as a boundary flux, so nothing is created or destroyed. Test: a column whose bucket is
  full when the trees die back (W_max 250 → 100) must close to 1e-9 kg m⁻² s⁻¹ and show that runoff.
- **Energy:** `Surface::energy` (soil heat − L_f × snow) has no vegetation term: the model has no canopy
  heat capacity, and runoff carries no energy in the model's accounting (as today). A change of fractions
  changes only the fluxes of later steps, which the surface solve conserves.

## 8. `mode = "off"`

`Surface::vegetation` is `None`; every function that reads it takes the old code path with the old
arithmetic (the land bucket capacity is `params.bucket_capacity`, β and albedo the old expressions).
No new restart arrays, no new output fields, no config echo of an absent block (`skip_serializing_if`).
Checked with `scripts/regress --against main --threads 1`.

## 9. Departures from SPEC.md §9.4.10 and other points for the owner

Answered by the owner on 2026-12-13 (question 36 (a)–(e), rulings 6–10; recorded in
`docs/design-decisions.md`):

1. f* for trees uses the mean annual temperature (Brovkin et al. 1997, the cited paper), not GDD₀; GDD₀
   enters through v* (Bathiany et al. 2012). The GDD tree constants were not found. **Ruling 6:** accepted
   as a temporary departure; replaced by a form that sees the seasons before PV runs on any planet other
   than Earth.
2. The state is (f, v) and grass relaxes through v with τ_v = τ_g or τ_t (VECODE), not g with its own τ.
3. τ is fixed (100 / 10 yr) where VECODE derives it from NPP. **Ruling 7:** accepted as knobs in physical
   time (seconds), never in the planet's own years (test `time_scale_in_seconds_for_any_orbit`).
4. β of bare soil: bottom-up bucket and C_b = 100 kg m⁻² (section 6). **Ruling 8:** a labelled assumption
   and knob, not tuned.
5. The Earth mean bucket of 150 kg m⁻² is not enforced (needs the Earth map, item 3).
6. VECODE's constants are fitted to Earth's vegetation; using them on any planet is SPEC.md's premise.
   v* > 0 needs only P > P₁ ≈ 26 mm/yr when GDD₀ = 0, and f_B > 0 only T̄ > −15 °C: neither form gives
   zero under permanent snow, because CLIMBER-2 treats glaciers as a surface type of their own.
   **Ruling 9:** f* = v* = 0 where the model's climatology has a snow-free fraction of zero (snow on the
   land at the end of every step of the orbit; glacier cells at the snow cap included). Tests
   `permanent_snow_gives_no_vegetation`, `frozen_column_keeps_zero_vegetation`.
7. Keys beyond SPEC.md's three: `years`, `relaxation`, `tolerance`, `max_iterations`. **Ruling 10:**
   accepted.
