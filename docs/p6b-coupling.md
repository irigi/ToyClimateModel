# P6b: coupling of the wind-driven ocean (design, written before the code)

Question 32, step 4 (2026-12-12). SPEC.md §9.4.8 option 3, `[surface.ocean] model = "wind_driven"`.
The layer itself (`surface/ocean_wind.rs`) exists and passes criterion 1 at T42; this document fixes how it
is joined to the mixed layer, the thermocline water and the atmosphere. Nothing here is measured in 3-D yet;
statements marked *expected* are estimates.

## Sources

| Source | Read | Used for |
|---|---|---|
| Codron (2012), Clim. Dyn. 38, 379–389 | PDF, §2 | two-layer scheme (§2.3, §2.4, eq. 7): vertical flux upstream, convective adjustment, D ∝ 1/depth |
| Bhatnagar et al. (2026), GMD 19, 3285–3316 | §2.1–2.3, table A1 | current two-layer descendant of Codron: same structure (H_s 50, H_d 150 m, eqs. 6–7); no gyres |
| Cane, chapter 4.1.1 of *Climate System Modeling* (author's PDF) | ocean part, eqs. 1–2 | structure of the Zebiak & Cane (1987) ocean: reduced-gravity layer plus a frictional surface layer of fixed depth; upwelling = divergence of the surface-layer transport; temperature feels vertical advection only where water rises |
| Waterhouse et al. (2014), JPO 44, 1854–1872 | **abstract only** (PDF refused, 403) | diapycnal diffusivity O(10⁻⁵) m² s⁻¹ above 1000 m |

Not read: Zebiak & Cane (1987) itself (constants therefore not taken from it), McCreary & Yu (1992),
Ledwell et al. (1993). A GFDL thesis chapter on the same model could not be fetched (host not found).

## State, per ocean cell

| Quantity | Symbol | Box |
|---|---|---|
| mixed-layer temperature (`tos`) | T_s | fixed depth H_s = 50 m |
| thermocline temperature | T_d | h_d = H_d + η, H_d = H − H_s = 350 m |
| thickness anomaly, face velocities, Coriolis parity | η, u, v, `odd` | C grid |

**The lower box has the moving thickness H_d + η.** The flow of the layer is divergent while it adjusts
(∂η/∂t = −H ∇·u). In boxes of fixed depth that divergence would either create heat or push T_d outside the
range of its neighbours. With the moving base, the heat
Q = Σ A ρc [H_s T_s + (H_d + η) T_d] changes only by the surface flux, and a uniform temperature stays
uniform, both to rounding. The base of the layer is a material surface; the water below it is inert, as SPEC
says. Σ A η is constant.

**Thin layer.** The equations are linear, so η could in principle pass −H_d on a planet with strong wind.
The outflow of a cell is scaled down when it would leave h_d < H_s (50 m); the same scaled transport moves the mass
and the heat. *Expected* never active on Earth (η of order 100 m); the number of limited cells is reported.

## Who advects what

The total transport of the layer, U = H u, already contains the wind-driven (Ekman) transport: the stress is
in its momentum equation. Adding the whole Codron flux M on top would count part of it twice. Splitting the
momentum equation into two sublayers with the stress in the upper one and the drag ε on their velocity
difference u_s gives f k×u_s + ε u_s = τ/(ρ H_s), so H_s u_s = M/ρ with M the flux of Codron's eq. (3), and

- mixed layer: **q_s = (H_s/H) U + (H_d/H) M/ρ**
- thermocline: **q_d = (H_d/H) U − (H_d/H) M/ρ**, sum exactly U.

This is the Zebiak–Cane structure. The factor H_d/H = 0.875 is the difference from Codron, whose scheme has no
layer flow. Geostrophic, Ekman and Sverdrup flow near the equator need no special case (Bhatnagar et al. blend
in a Sverdrup formula there; here the layer solves it).

- **Upwelling:** W = ∇·q_s, through the interface at H_s: T_d where W > 0, T_s where W < 0.
- **Horizontal advection:** first-order upwind, each flow with its own upstream cell (as SPEC asks, and as the
  bounds test needs). Codron uses a centred scheme in latitude for two layers; not taken, it is not bounded.
  *Expected* cost: numerical diffusion |v|Δy/2, about 8 000–15 000 m² s⁻¹ at T21 for 3–5 cm s⁻¹, half at T42. To be
  remembered when the T21 result is read.
- **Horizontal diffusion:** both boxes with the same D, which follows Codron's rule D ∝ 1/total depth:
  25 000 × 50/400 = **3 125 m² s⁻¹**, default of this model only. (SPEC lists diffusion for the mixed layer; the paper has
  it in both, and the paper wins.)
- **Vertical mixing:** flux ρc κ (T_s − T_d)/(H/2), κ = **10⁻⁵ m² s⁻¹**, about 3 W m⁻² for 15 K. H/2 is the distance of
  the box centres. On its own it would need some 200 years; T_d is *expected* to adjust in 10–30 years
  through Ekman pumping (30 m/yr) and the gyres. Step 6 measures it.
- **Convective adjustment:** where T_d > T_s, both take their volume mean (Codron §2.3). Under sea ice this
  brings heat to the ice; there is no salinity to prevent it. A known limit, recorded.

Not included: the eddy (Gent–McWilliams) transport of Bhatnagar et al. (SPEC: no eddies); the mixing parameter γ of
Zebiak & Cane for entrained water.

## Coasts

A fraction threshold does not work: at T21 the cells of Central America are 5–95 % sea and any threshold up to
0.7 leaves the Atlantic open to the Pacific at 8–14° N. The faces are therefore taken from the heightmap itself:

- in each cell, the largest connected sea area (4-neighbour pixels);
- a face is open by the share of its length where the largest areas of both cells touch, at most the sea
  fraction of either cell. This weight w multiplies the face length everywhere: mass, heat, diffusion.
- cell areas are A × sea fraction. With w ≤ both fractions, a small fraction never tightens the time step by much, and
  the limits below are computed with the weights anyway.

Prototype on the Earth map (`out/q32/ocean_faces_prototype.py`), T21 and T42: no connection between the Atlantic
and the Pacific or Indian Ocean from 30° S to 60° N; Gulf of Mexico, Caribbean and Mediterranean joined to the
Atlantic; Black Sea closed; Drake Passage open (T21 one full row and one at 0.51; T42 three rows, two full).
No map is edited by hand and the rule needs no Earth knowledge. A cell without an open face is a slab
with its own T_d. P6a's transport keeps its old weights (bitwise).

## Stress

Codron and P6a use the cell-mean stress. In a coastal cell that includes the drag on rough land. This model
takes the stress on the water part (open water and ice tiles, ρ C_D |V| of those tiles times the same wind). Sea ice passes the
stress on unchanged, as in P6a.

## Friction when Ω is small

r follows the Stommel width (1.5 cells at 30°), so it vanishes with Ω and a non-rotating planet has no
steady state. Floor: **r ≥ 10⁻⁶ s⁻¹** (12 days). It bounds the speed at τ/(ρHr) = 0.25 m s⁻¹ for 0.1 N m⁻². On
Earth r is about 1.3 × 10⁻⁵ (T21), 6 × 10⁻⁶ (T42) and 3 × 10⁻⁶ (T85): the floor is inactive. A choice, not from a paper and not
a tuning knob.

## Order of operations, per atmosphere step Δt

1. Layer: η, u, v forward by Δt with the stress of the previous physics step, sub-steps from
   min(½ gravity limit, 0.5/max|f|); the mean face transports U over the step are kept (after the limiter).
2. q_s, q_d, W from U and M.
3. Heat: n equal sub-steps of advection + diffusion + vertical mixing, n the smallest number for which no box loses more
   than half its volume per sub-step (outflow plus all conductances). Every new temperature is then a weighted mean of old
   ones: bounds hold on any planet and grid, without a separate Courant check. n and the largest Courant number are reported; n > 200
   aborts. Then convective adjustment.
4. T_d and η are stored. The change of T_s is **not** applied; it becomes the heating
   ρcH_s ΔT_s/Δt of the mixed layer and enters by the path of the q-flux, under water and ice alike
   (`ocean_heat_in`), so freezing and melting see it.
5. Atmospheric physics with the old T_s and that heating; then the mixed layer takes surface flux + heating over the same Δt.

Steps 4 and 5 use the same number, so the sum over both boxes is exact. `Surface::energy` gains the T_d
box. The restart gains T_d, η, u, v and the parity.

## Initial state and keys

Start at rest, T_d = T₀ + α (T_s − T₀) with α = 2/3 (Codron's eq. 4), or a given temperature.

Keys of `[surface.ocean]`, refused unless `model = "wind_driven"`: `layer_depth` 400 m **[knob]**, `reduced_gravity` 0.03
m s⁻² **[knob]**, `stommel_cells` 1.5 **[knob]**, `friction_min` 10⁻⁶ s⁻¹, `vertical_diffusivity` 10⁻⁵ m² s⁻¹, `initial_deep`. Shared:
`depth`, `diffusivity` (default 3 125 here), `ekman_epsilon`. All resolved values appear in the config echo.

Outputs: `uo`, `vo` (q_s/H_s at cell centres), `zos` (η g′/g: the height of the free surface), `ocean_td`, `ocean_w`,
`ocean_psi` (streamfunction of U in Sv, zero on the southernmost row edge; not unique while the flow diverges), the heating split into
diffusion and the rest, the number of limited cells.

## Tests before any 3-D run (step 5)

1. Heat and volume conserved to rounding with random winds, coasts and fractions; with surface flux, the change equals the flux.
2. Uniform T stays uniform; all temperatures stay inside the initial range.
3. q_s + q_d = U on every face; nothing on closed faces; W closes the mixed layer's volume.
4. Face weights: an isthmus thinner than a cell closes the face, a strait opens it.
5. Stable and bounded for 4 Ω, a synchronous rotator (10 days), Ω = 0, half Earth's radius, T85; strong wind with the limiter
   active.
6. No ocean at all; no land at all.
7. Restart mid-run bitwise; cases without the key bitwise (`scripts/regress`).
8. The layer of criterion 1 unchanged (same Stommel numbers).
