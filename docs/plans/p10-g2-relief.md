# P10 G2: the remap of a saved moment — fine relief, erosion and drainage (design)

Date: 2026-12-18. Branch `p10-g2` (worktree `tcm-wt-relief`). **Design for the owner's checkpoint**; step a (section 2) is
built and tested on the branch, nothing else is. Sources and what was read: `docs/papers/g2.md`. Marks:
**[source]** a number from a read paper; **[earth]** calibrated on ETOPO5 (logged in `docs/tuning.md`); **[choice]**
a numerical choice, no physics; **[assumption]** no source.

Scope: SPEC.md P10, stage G2 ("rasterise a saved moment to the fine grid; fractal detail with the spectral slope measured
on ETOPO and an amplitude set by the setting; stream-power incision solved implicitly (after Braun & Willett 2013), hillslope
diffusion, depression filling (Planchon & Darboux 2002) with endorheic basins kept where asked; optional second pass with a
model run's rain"), and the outputs it lists (fine heightmap and bathymetry, sub-grid orography variance, bare-soil albedo
hint). Code: a new module `toyclim-terrain/src/relief/`; `lib.rs` gets one line, the CLI one subcommand (`toyclim world
remap`). Nothing in `plates/` or in the import module changes.

## 1. From a saved moment to the fine grid, in order

Input: a moment of a history (`moment.csv` of a world, or `Plates::moment()` in memory): per icosphere cell the height above
the moment's sea level, crust type, thickness, crust age, time since the last mountain building. Output grid: equirectangular,
`nlat` rows from the north (default 720, 0.25°), twice as many columns from 0° E, pixel centres at half steps (the import's
convention), so the result goes through the G3a import path unchanged.

| Step | What | Keeps |
|---|---|---|
| a | raster: smooth interpolation of the cell heights | the area mean of every icosphere cell (to round-off) |
| b | fractal detail: zero-mean noise with ETOPO's spectral slope, amplitude by setting | the cell means (detail has zero mean per cell) |
| c | erosion to a steady state: stream-power incision (implicit), hillslope diffusion, uplift that restores the cell means; depression filling; rivers, lakes, catchments | the cell means (the uplift is the history's isostasy) |
| d | shelves and coasts; sea level for the world's water; sub-grid variance; bare-soil albedo hint | the world's water (ocean volume of the history) |
| e | optional: c again with a model run's runoff as the rain | labelled "second pass with model rain" |

The principle: **the history decides the large shapes (cell means), G2 only redistributes height inside a cell.** Every step
restores the cell means, so the climate model at T21/T42 (cells of 300–600 km, larger than the history's 235 km cells) sees the
history's geography, and the fine map is consistent with it by construction.

## 2. Step a: the raster (built)

Tobler (1979) smooth pycnophylactic interpolation **[source]**: start from the linear interpolation of the cell values in the
icosphere's triangles; repeat: one under-relaxed Jacobi sweep of Laplace's equation (δ = 0.25 (neighbour mean − z), Tobler's
factor, his section 5), here in the finite-volume form on the sphere (east–west weight 1/cos²φ, north–south cos φ_edge/cos φ,
so the poles need no special case); then add to every pixel of a region the difference between the cell's value and the
region's area mean (Tobler's additive correction; his rule against negative values off, as he allows for signed data). A region
is the set of pixels whose centre is nearest to the cell centre (`Icosphere::nearest`, exact); areas are exact pixel areas.

**Bounds [choice]** (Tobler's rule against negative values, his steps 3 and 5, generalised): a pixel stays within the
range of its cell's value and its neighbours' values, widened by a fraction f of that range; each sweep clamps and restores
the means four times, and after the last sweep until the largest correction is below 1 mm. Without bounds the smooth surface
overshoots: around a high cell in deep sea (an island) the mean of the neighbours is kept by a trough below them. Measured on
seeds 1–3 (section 8): free, the raster reaches −10.4 / +11.5 km against the moment's −5.8 / +5.8 km, with moats around every
island (`docs/figures/P10/g2/raster_s123_free.png`); f = 0.25 still shows the moats, extremes ±8.9 km
(`raster_s123_bound025.png`); **f = 0 (proposed default)** keeps the moment's extremes and its hypsometry, but a cell at a
local peak becomes a flat plateau of its own hexagonal shape (`raster_s123_bound0.png`), which step b's detail and step c's
valleys then cut. Question 120, item 1.

Number of sweeps: 200 **[choice]**, Tobler's own count. Measured (test `sweeps_converge`, level 3 on 1°, cells about 8 pixels
across as level 5 on 0.25°): the largest change in the last sweep is 22 / 2.6 / 0.89 m after 10 / 100 / 400 sweeps for cell
values spread over 3 km. Means kept to 5e-12 m; 1 and 2 threads bitwise equal. Cost and maps for seeds 1–3 in section 8.

## 3. Step b: fractal detail

**What the raster lacks** is relief between two pixels (56 km) and the history's cell (235 km at level 5, 470 km between
second neighbours). The detail adds exactly that band, and nothing at larger scales.

**Spectral slope [earth], measured here** (`tools/g2_etopo_spectrum.py`, figure `docs/figures/P10/g2/spectrum_etopo.png`):
ETOPO5, locally isotropic patches of 128 × 128 points (about 1190 km), plane removed, Hann window, radially averaged 2-D
periodogram, P(k) ∝ k^−β fitted over 56–470 km:

| class (≥ 90 % of a patch) | patches | β of the mean spectrum | β of single patches, 10 / 50 / 90 % |
|---|---|---|---|
| land | 69 | 3.26 | 2.54 / 3.18 / 3.59 |
| sea floor | 279 | 3.17 | 1.88 / 2.97 / 4.02 |

(20–1000 km: 3.45 and 3.48.) A 2-D β of 3.2 is a 1-D profile slope of 2.2 and a degree-variance slope of about 2.2
(Perron et al. 2008, p. 10: 2-D β = 3 is 1-D k⁻² and l⁻²). Published: Rapp (1989) Table 2, degree variance of
topography and bathymetry, β = 2.17 (degrees 31–180), 2.30 (31–100); Hirt & Rexer (2015) about n⁻². Our measure agrees.

**Synthesis (as built, 2026-12-18).** Sum of octaves of 3-D gradient noise (Perlin 2002's form; our hash) evaluated at the
pixel's unit vector (no seam, no pole distortion), each octave a seeded random rotation of one lattice, octave amplitude
falling by 2^−H per halving of the lattice, β = 2H + 2 **[earth]** (land and sea floor by the pixel's crust type). Lattice
spacing from twice the cells' largest spacing down to **one pixel** (five octaves at 0.25°; gradient noise of lattice L has
its power at wavelengths L–2L, so the two-pixel wavelength needs a one-pixel lattice: with the last lattice at two pixels the
56–90 km band lacked power and Earth's run had β 4.2). **Normalisation in the table's statistic:** the unit noise's own
region means are removed (smoothly, `means.rs`), its RMS inside the cells is brought to 1, then it is scaled by σ(z̄, type);
afterwards the cell means are restored smoothly: a continuous correction Σ_k φ_k x_k through the linear weights of the
icosphere triangles, x solved by BiCGSTAB so every region's area mean lands on its target to 10⁻⁸ m, with no per-cell
constant (since question 200; before, the remainder after 60 passes, up to 0.11 m, was added as one per region).
(A first version normalised the noise before removing its region means, which removed half its RMS: Earth's run had 0.51–0.56
of ETOPO's relief inside the cells in every bin.)

**Amplitude by setting.** σ(x) = σ_type(z̄) · g(t_belt), with z̄ the raster height and type continental / oceanic:

- σ_type(z̄) **[earth]**: the RMS of ETOPO5's own detail in the same band (ETOPO5 minus its raster through steps a on a
  level-5 moment of ETOPO) in bins of z̄, for land and for sea floor separately. This ties roughness to height (high ground is
  rough, shields and abyssal plains are smooth), measured on Earth, not chosen.
- g(t_belt): the belt-age factor. **Proposal:** g = 1 (the age acts only through the height, which the history already lowers
  with τ = 100 Myr). **Alternative, needs a ruling:** an explicit factor fitted on ETOPO over orogens of known age (Himalaya,
  Andes, Alps young; Urals, Appalachians, Caledonides old), which needs a source for each belt's age and a box for each belt —
  a small Earth calibration of six numbers, with the risk that height and age are not separable on Earth's few belts.

## 4. Step c: erosion, drainage, lakes

**Stream power, implicit** (Braun & Willett 2013 **[source]**; the equations were first taken from Braun & Deal's 2023
restatement and checked against the original on 2026-12-18: identical, `docs/papers/g2.md`): ∂h/∂t = U − K A^m S^n.
On the fine grid: receivers by steepest descent among the 8 neighbours (great-circle distances; longitude wraps; at the first
and last row the neighbours across the pole), the stack from the outlets (receivers before donors), the drainage area A in m²
accumulated in reverse stack order from the exact pixel areas (× rain in step e), then the implicit update in stack order:
n = 1: h_i = (h_i⁰ + F h_r)/(1 + F), F = Δt K A_i^m / Δx; n ≠ 1: Newton–Raphson (eqs. 24–26). Unconditionally stable.

- **Outlets:** sea pixels (the largest 8-connected set below sea level) and kept closed basins (below). They do not erode.
  **As built (2026-12-18):** an ocean outlet is base level **at sea level** (0 m), not at its own depth: a river ends at the
  coast and the coast is not cut below the sea.
- **Uplift U:** not drawn; it is what keeps the cell means. After each step, the per-region difference between the cell value
  and the region's mean is added to the region's land pixels (as in step a). In a steady state incision balances it: valleys
  cut into a region whose mean the history fixes. **[choice]** that this is the meaning of uplift in a remap; it is the same
  constraint as step a.
- **Constants:** m/n = 0.5 **[source]** (Harel et al. 2016: 0.51 ± 0.12, independent of climate and lithology; Whipple &
  Tucker 1999: 0.35–0.6). n = 1 **[choice]**: Harel finds n ≈ 2.6 from denudation rates, but K is then not comparable and
  n = 1 needs no Newton iteration; with the uplift tied to the cell means (below), n changes the valley shape only, and n is a
  setting. **K has no measured value for n = 1 in any paper read** (Whipple & Tucker's 2 × 10⁻⁵ m⁰ a⁻¹ is illustrative,
  their Table 2 footnote b; Stock & Montgomery 1999, quoted by Harel as 10⁻⁷–10⁻² for m = 0.4, not opened). At 28 km
  pixels K also absorbs everything below the pixel. **Proposal: K [earth]**, one number fitted so that the steady state of
  ETOPO's own level-5 moment through steps a–c has the hypsometry of ETOPO at 0.25° (the spread of land heights within cells,
  section 6), starting from 2 × 10⁻⁵ and logged in `docs/tuning.md`; drainage density and Hack's exponent are then checks, not
  targets. Never moved to make a generated world look better. By crust type: igneous rock erodes least (Harel Fig. 6, read
  off a figure); **not used** (no rock classes yet; one K).
- **Run length:** steps of Δt until the largest change per step is below 1 m (**[choice]**), at most a cap; reported.
  **As built:** a fixed run, T = 10 Myr in steps of Δt = 10⁵ a (**[choice]**), because with the means held the steady state
  does not depend on K and is reached only at θ = m/n = 0.5, far from Earth's θ (0.187 at 0.25°): what is fitted is K·T
  (`docs/tuning.md`: K = 1.5 × 10⁻⁸ a⁻¹ at T = 10 Myr).
- **Hillslope diffusion** ∂h/∂t = D ∇²h (**as built: explicit**, sub-stepped so that D Δt'/Δx² ≤ 0.2 at the narrowest
  pixel; one sub-step at 0.25° and Δt = 10⁵ a; the implicit form is not needed at these numbers), D = 4.5 × 10⁻³
  m² a⁻¹ **[source]** (median of the 114 sites of Richardson et al. 2019, Table DR1; Fernandes 1994 Table I: 4.4 × 10⁻⁴ to
  3.6 × 10⁻² m² a⁻¹). Expected: negligible at 28 km (D T / Δx² ≈ 6e-5 for T = 10 Myr); built because SPEC asks for it and
  for finer grids; its effect is reported, not tuned. The aridity dependence (D from 4.2 to 87 cm² a⁻¹) is for step e.
- **Depression filling:** the surface of Planchon & Darboux (2002, properties (A)–(C)) **[source]**, computed by Barnes et al.
  (2014) Priority-Flood+ε (Alg. 3) with a total order (ties by an insertion counter, so deterministic), ε one ulp of
  f64 (the paper's choice). Each erosion step routes on the filled surface (the drainage area); the incision is applied only where the receiver is
  lower on the raw surface, so lake floors are neither eroded nor raised: Braun & Willett (2013) §6, whose sill links
  carry "only ... the computation of the drainage area" and are "not used in the solution of the stream power equation"
  (corrected after reading the original; my first design eroded through the filled receivers).
- **Closed basins kept where asked:** the queue is seeded also with the lowest pixel of each kept basin (our extension, stated
  in the notes). Asked by: a list of points in the settings (`keep_basins = [[lat, lon], ...]`), and in step e by the model's
  water balance. Default: none (every depression fills, as on a humid planet). **Proposal for the owner:** whether a basin
  deeper than some depth should be kept by default (Earth's Caspian, Dead Sea); there is no climate in the first pass to decide
  it, so I propose no default rule.
- **Outputs:** lakes = filled minus raw height where > 0 in depressions that are not kept (depth map, and an id per lake);
  rivers = drainage area per pixel (the routing of P8 later uses the model's runoff on the same relief); catchments = the label
  of the outlet each pixel drains to (Barnes Alg. 5).

## 5. Step d: shelves, coasts, water, variance, albedo hint

- **Sea level for the world's water:** steps a–c keep cell means, not the ocean volume Σ area · max(−z, 0), which depends on
  how height is spread inside a cell. The sea level of the fine map is solved so that it holds the moment's water (the history's
  conserved volume, row 2), and the shift is reported (expected: metres to tens of metres).
- **Shelves and coasts:** continental crust below sea level is a shelf; the history gives it its isostatic depth, which for
  stretched margins is hundreds of metres. On Earth shelves are planed near the wave base. Needs a source (a global shelf-break
  depth and shelf width statistic, e.g. from a marine-geology compilation) before anything is built; then a profile from the
  coast to the shelf break and the continental slope to the sea-floor depth, within each cell's mean. **Not designed further
  until the source is read** (4d).
- **Sub-grid orography variance:** the variance of relief below the 0.25° pixel, from the measured spectrum extrapolated below
  the pixel scale (∫ P(k) dk from the pixel's Nyquist to 1 km) times the local amplitude of step b. A statistical estimate,
  labelled so in `world.json`; the model does not read it yet (SPEC §9.8 orographic drag would).
- **Bare-soil albedo hint (two bands):** classes from the crust (young volcanic: arcs and plume crust; old shield; sediment:
  basins filled by the history and lake floors; sea floor), each with a published soil or rock albedo per band (source to be
  read: e.g. a MODIS soil albedo study). The model's §9.4.6 soil map key would read it. **Not designed further until read** (4d).

## 6. Earth's ETOPO through the same steps (the comparison the owner asked for)

ETOPO5 → area means on the level-5 icosphere → a moment (crust type: sea floor below −1500 m, continental above, an
**[assumption]** in place of a crust map; belt age unknown, g = 1) → steps a–d → compared with **ETOPO5 at 0.25° itself**
(box-averaged, then filled and routed by the same step c code with no erosion). Measured on both:

- hypsometry (area-weighted, 100 m bins; modes of land and sea floor);
- spectral slope over 56–470 km (`tools/g2_etopo_spectrum.py`);
- drainage density: channel pixels (A above a threshold) per land area, for two thresholds;
- river length statistics: main-stem length of every basin reaching the sea, distribution and the ten longest; Hack's law
  L = c A^h fitted over all channel pixels' (A, upstream length), against h = 0.6 (Hack 1957 eq. 3, small basins) and 0.55
  (Mueller, 250 world basins of 0.25–7.8 × 10⁶ km², quoted by Sassolas-Serrayet et al. 2018), and against ETOPO's own.

The same numbers for worlds of seeds 1–3, beside Earth's.

## 7. Acceptance rows and how each is measured

| Row (SPEC P10) | What G2 measures |
|---|---|
| 1 determinism | the fine heightmap of one seed on 1 and 2 threads byte-identical (the machine allows 2; the code splits only rows, so any count gives the same result; an 8-thread run is left to the owner) |
| 2 land and water | land fraction of the fine map reported; water held = the history's to 1e-9 after step d |
| 3 hypsometry | modes of the fine map within ±1 km of ETOPO5's for Earth-like settings (seeds 1–3, default settings) |
| 4 *record* spectrum, Hack | β over 56–470 km of the fine map beside ETOPO5's (3.26 land); Hack's h beside the published value and ETOPO's |
| 5 robustness | the ten-seed T21 year (already passed with the coarse map) repeated with the remapped heightmap |
| 13 *record* | wall time of one remap (2 threads) |
| owner's ruling 1 (question 120) | **the history's grid is not visible** in the finished relief (after step c), two statistics against chance, ETOPO at 0.25° on the same cell map as the null (`tools/g2_grid_test.py`): (1) share of the steepest 5 % of pixels (land, sea floor apart, 60° S–60° N) lying on a cell edge, divided by the share of all pixels on an edge (1 = chance; ETOPO 1.02 / 1.03); (2) the spectrum against its power-law fit (56–940 km, windows left out) inside windows of ±15 % around the cells' wavelength d·√3/2 (d the mean neighbour distance, 236 km at level 5) and d/2, d/3, in decades (ETOPO within ±0.08) |
| 14 time budget | history + remap within 10 h at 8 threads (expected minutes) |

## 8. Measured so far (step a)

Worlds of seeds 1–3 (`toyclim world generate --seed N`, default settings, 500 Myr, level 5; 122 / 89 / about 100 s on 2
threads), remapped at 0.25° on 2 threads (`toyclim world remap worlds/plates_sN`), 200 sweeps:

| | seed 1 | seed 2 | seed 3 |
|---|---|---|---|
| wall time of step a [s] (bounds off; **f = 0: 23.5–25.3 s on seed 1, corrected 2026-12-18**, the final clamp-and-restore loop) | 5.6 | 5.5 | 5.7 |
| largest |region mean − cell value| [m], f = 0 | 9.5e-11 | 8.1e-11 | 1.7e-10 |
| largest change in the last sweep [m] (free / f = 0) | 3.4 / 4.1 | 2.6 / 4.8 | 3.2 / 8.3 |
| largest excess over the bounds after the last restoring [m], f = 0 | 0.019 | 0.077 | 0.076 |
| extremes of the moment [m] | −5760 / 5843 | −5565 / 6038 | −5900 / 5703 |
| extremes of the raster [m]: free / f = 0.25 / f = 0 | −10367 / 11547; −8658 / 8734; −5760 / 5843 | −9111 / 9816; −8448 / 8934; −5565 / 6038 | −9514 / 10753; −8792 / 8590; −5900 / 5703 |
| sea floor deeper than the moment's deepest cell, free | 9.8 % | 8.6 % | 9.3 % |
| land fraction: history's map (0.5°, nearest cell) / raster free / f = 0.25 / f = 0 | 0.272 / 0.277 / 0.277 / 0.280 | 0.304 / 0.306 / 0.307 / 0.311 | 0.290 / 0.292 / 0.293 / 0.296 |

The land fraction of the raster is not the history's: the coastline moves where a smooth surface crosses 0. Step d re-solves
the sea level for the world's water (row 2's water is kept, the land fraction is reported).

## 8b. Measured, step b (2026-12-18)

Same worlds and Earth's level-5 moment (`toyclim world earth-moment worlds/earth_l5`, then `toyclim world remap`), 0.25°, 2 threads.

| | seed 1 | seed 2 | seed 3 | Earth's moment | ETOPO at 0.25° |
|---|---|---|---|---|---|
| wall time of step b [s] (a: 25.3) | 0.85 | | | | |
| octaves (lattice 527 km → 33 km) | 5 | 5 | 5 | 5 | |
| largest cell-mean change by the noise before restoring [m] | 260 | 200 | 259 | 251 | |
| smooth passes; constant remainder [m]; error after [m] | 16; 0.007; 2e-11 | 16; 0.006; 2e-11 | 16; 0.006; 2e-11 | 16; 0.007; 1e-11 | |
| β land / sea floor, 56–470 km | 3.42 / 3.42 | 3.38 / 3.44 | 3.42 / 3.42 | 3.48 / 3.37 | 3.44 / 3.40 |
| RMS inside cells / ETOPO's, area-weighted, continental / oceanic | | | | 1.05 / 1.03 (bins 0.81–1.26) | 1 |
| land fraction: raster → step b | 0.280 → 0.283 | 0.311 → 0.313 | 0.296 → 0.299 | 0.293 → 0.287 | 0.286 |
| **grid test** steepest 5 % on cell edges / chance, land / sea | **2.04 / 2.01** | **1.99 / 2.13** | **2.11 / 2.17** | 1.23 / 1.22 | 1.02 / 1.03 |
| spectrum at d, d/2 [decades], sea floor | −0.11, −0.07 | −0.09, −0.07 | −0.15, −0.10 | +0.08, −0.03 | +0.08, +0.05 |

Determinism: seed 1's step b byte-identical on 1 and 2 threads. Seed 1 with the free raster (no bound): grid test 1.29 / 1.54.
**The grid is visible after step b** (question 123): coasts and plateau rims follow the hexagonal cell edges, island arcs are
chains of single cells; the steep pixels lie on edges twice as often as chance, and the sea-floor spectrum has a notch at the
cell wavelength. Causes, measured: (i) bound 0 flattens plateaus up to the edges (free raster: 2.04 → 1.29 on land); (ii)
exact per-cell means of a blocky moment put every step between two cells at their shared edge (free raster still 1.3–1.5;
Earth's smoother moment 1.2); (iii) removing the noise's own region means removes power at the cell scale (the notch). Step c
cannot remove (i) and (ii): incision cuts valleys but the means put the regions back.

## 8c. Measured, step c (2026-12-18, after the review fixes)

Earth's level-5 moment and seeds 1–3 through a–c (K = 1.5 × 10⁻⁸ a⁻¹, 100 steps of 10⁵ a; lake floors not eroded, incision base at a lake's surface; lakes counted deeper than 1 m), beside
ETOPO at 0.25° through the same routing (`toyclim world drainage`); rivers counted per mouth (a land pixel draining into an
outlet); `tools/g2_drainage_stats.py`, figure `docs/figures/P10/g2/drainage_stats_c.png`.

| | ETOPO 0.25° | Earth a–c | seed 1 | seed 2 | seed 3 |
|---|---|---|---|---|---|
| land share | 0.291 | 0.303 | 0.290 | 0.321 | 0.315 |
| land height 10 / 50 / 90 % [m] | 70 / 439 / 2141 | 60 / 441 / 2050 | 533 / 1466 / 3260 | 373 / 1334 / 3405 | 297 / 1450 / 3423 |
| land slope 50 / 90 % [m/m] | 0.0023 / 0.0127 | **0.0056** / 0.0132 | 0.0092 / 0.0263 | 0.0081 / 0.0237 | 0.0090 / 0.0270 |
| drainage density (A ≥ 10⁴ km²) [1/km] | 0.0061 | 0.0051 | 0.0052 | 0.0051 | 0.0052 |
| rivers (mouths, A ≥ 10⁴ km²); > 500 / 1000 / 2000 km | 814; 262 / 83 / 22 | 750; 212 / 87 / 34 | 677; 143 / 74 / 32 | 707; 155 / 61 / 27 | 707; 170 / 67 / 31 |
| longest river [km] | 9651 | 8164 | 11072 | 12720 | 8795 |
| Hack h | 0.533 | 0.590 | 0.577 | 0.570 | 0.566 |
| concavity θ | 0.187 | 0.189 (fitted) | 0.177 | 0.174 | 0.184 |
| lake share of land (deeper than 1 m) | 0.125 | 0.167 | 0.205 | 0.204 | 0.216 |
| step c wall time [s], 2 threads (serial code) | 0.4 (routing only) | 43 | 39 | 30 | 37 |
| grid test, steep on edges / chance, land / sea | 1.02 / 1.03 | 1.23 / 1.22 | 2.03 / 2.01 | 1.96 / 2.12 | 2.08 / 2.17 |

Largest basins of Earth's moment through a–c: mouths at 0° 311° E (Amazon, 8.0 × 10⁶ km²; ETOPO's routing 6.0 × 10⁶), the Kara
Sea (Ob, 7.0 × 10⁶), the Black Sea (6.3 × 10⁶), 44° N 132° E (5.6 × 10⁶), 13° N 43° E (4.9 × 10⁶), Río de la Plata (4.1 × 10⁶).
ETOPO's largest (11.9 × 10⁶ km² through the Dardanelles) is Central Asia's closed basins filled and routed (no closed basins in
the first pass). Seed 1's a–c outputs byte-identical on 1 and 2 threads.

**NOT MET:** (1) **the grid is visible after c** (question 123): steep pixels on cell edges 1.96–2.17 × chance on seeds 1–3,
1.22–1.23 on Earth's moment, ETOPO 1.02–1.03; (2) **no plains** (question 132): land slope median 0.0056 on Earth's moment
against ETOPO's 0.0023 (2.5 ×), slope at a given area 3–5 ×, almost no land below 10⁻³. Neither is adjusted by K or anything
else; one source of (1) is known: the mean restoring ends with the remainder (up to 0.11 m) as one constant per
cell after every erosion step; the owner's order of 2026-12-18 answers both in "step b, second pass". Also: near the poles the D8 routing on the
equirectangular grid prefers the short east–west steps (straight E–W flow lines above about 75°, ETOPO and the remap alike).

## 8d. Second pass, part 1: where the grid comes from; the per-cell constant removed (2026-12-18)

Question 200 (owner's ruling): step a keeps the rule cell with bound 0; the smooth (hat-mean) rule of the ruling on
question 123 was built, measured and **withdrawn** (commit 106f1df; it fitted ETOPO worse, rms 412–426 m against 374 m,
and overshot by up to 10 km). The per-cell constant of steps b and c is replaced by the continuous correction (section 3).
The grid test is reported as three edge ratios (`tools/g2_grid_test.py`): all edges, margin edges (the two cells differ in
crust type), interior edges. After step c, land / sea:

| | ETOPO (null) | seed 1 | seed 2 | seed 3 | Earth's moment |
|---|---|---|---|---|---|
| all edges | 1.02 / 1.03 | **2.03 / 2.01** | **1.96 / 2.12** | **2.08 / 2.17** | **1.23 / 1.22** |
| margin edges | 4.31 / 4.85 | 15.5 / 16.3 | 15.3 / 15.8 | 15.9 / 15.7 | 7.98 / 7.76 |
| interior edges | 0.94 / 0.72 | 1.06 / 0.86 | 1.10 / 0.76 | 1.14 / 0.67 | 1.04 / 0.69 |

**NOT MET** on all edges (the bound stays on all edges). The excess is the continental margins, which in the history are
cell edges; the next step ("coasts finer than the cells", question 200 item 3) moves them inside the cells.

## 8e. Coasts finer than the cells (2026-12-19; question 201 ruled the same day)

Rulings of 2026-12-19 on question 200 item 3. The crust type becomes χ, the cells' type smoothed by a normalised
Gaussian, σ = 0.75 cell spacing s (180 km at level 5) **[choice: the smallest without the cells' corners]**, plus a
narrow bump (width 0.35 s, to 0.5 ± 0.1) at thin cells (≤ 2 neighbours of their type) whose centre falls on the wrong
side, so the history's one-cell arms, islands and straits stay **[choice]**. Every pixel p takes the relief (bilinear)
and the χ of p' = p + δ n̂, n̂ = ∇χ/|∇χ| toward the continent, δ = τ A s n(p): n unit-RMS fractal gradient noise (octaves
from 2 × the largest cell edge down to one pixel, amplitude 2^(−H o), H = (β − 2)/2, seeded from the world's seed),
τ = 1 − fade(d/2s), d = |χ − 0.5|/|∇χ| **[choice: two cells]**, |δ| ≤ min(0.45 w, s) with w the width of sea or
land beyond the bare margin on the side the coast moves into, the nearest other margin over a fan of rays ±60° about
the normal **[owner, question 201; the fan after the code review]**, both caps smoothed over a few pixels and never
above the raw cap at any pixel (minimum over ±3 pixels, mean over ±3, min with the raw cap; ruling R1 of 2026-12-20).
Continental where χ(p') > ℓ, ℓ chosen so the continental area equals the history's **[owner]**; pieces that would join
two of the history's continents are undone and ℓ chosen again over the other pixels until none joins (R2); then water
volume and ∫z to G1's sums (two factors) **[owner]**. A hold confined to the taper band, z(1 − cτ), was measured
(R5): on land it needs c ≈ 0.8 (heights at the margin ×0.2, changes of up to 3.5 km against the band's RMS of 0.9 km),
so the two global factors stay (question 203). Steps b and c keep the cell means of the relief this step leaves.

Statistics (`tools/g2_coast_stats.py`): the indicator (continental, or above a height) in the patches of
`g2_etopo_spectrum.py` that are 15–85 % one; mean radial spectrum; fitted: slope of log10 P over 56–940 km and mean
log10 P over 56–200 km; check: box-counting D of the margin pixels, boxes 1–16 pixels (28–445 km), patches 5–95 %. Earth's
margin is ETOPO's −1344 m contour (area above = the continental share of Earth's moment, 0.3816): −2.495 / 1.512 / D
1.074; coastline −2.488 / 1.543 / D 1.121. First pass (fixed cap 0.45 s, σ 0.5): the fit lay beyond the cap and every
A > 0 raised Earth's rms (question 201; the rms check is withdrawn for this step). After the ruling and the code review: **β = 3.75, A = 0.85**
met both targets; after the review fixes of 2026-12-20 (the cap a strict bound) the fit was done once more:
**β = 3.75, A = 0.90** (`docs/tuning.md`); results for seeds 1–3 and Earth in `docs/progress.md`, entries 2026-12-19 (2)
and 2026-12-20. Off
by default until the owner has seen them.

## 8f. The plate tiles that show through (question 413): method, pass rule, trial (2026-12-30)

The owner saw the hexagons in the fine relief of generated worlds (`docs/figures/P10/hexagons_seed1_fine.png` on the coordinator's branch). Method, order,
pass rule and number of rounds are the advisor's answer to question 413 (30 Dec). **This section was committed before any number of the new method was computed.**

**Method.** 1. *Base:* the tiles' values are values at the tile centres, interpolated with positive weights that sum to one, about one tile wide. No mean of a tile
is kept, so there is no bound and no overshoot. 2. *Shift:* the position at which height and crust type are looked up is moved everywhere by a smooth
noise field, wavelengths from about three tiles down to one, size about 0.4 tile, steepness below one, so that nothing folds. 3. *(later)* Means are put back over
areas of about two tiles (470 km); water volume and sum of heights stay exact. 4. *(later)* The texture's mean is held over the same areas; its size is fitted once more on Earth.
What is steep stays steep: if the picture looks like soft blobs, the weights are made narrower. **No blur to meet the count.**

**Pass rule** (as answered; for the finished method, seeds 1 to 3, after a code review):

| row | limit |
|---|---|
| steep pixels on tile edges against chance (`tools/g2_grid_test.py`), all edges, land and sea | at most 1.10 |
| **added 2026-12-30 by the advisor (414):** the same count on the outlines the method itself draws, interior part (both sides the same crust type), land and sea | at most 1.10 |
| spectrum at the tile wavelength d and at d/2 | within 0.08 decades of its fit |
| land slope at 50 % and 90 %; slope of the spectrum over 56 to 470 km | not below today's value of the same seed by more than 10 % |
| highest and lowest 1 % of the heights | not pulled in by more than 300 m |
| heights cut to T42, before and after | rms difference and land fraction printed |
| means over the 470 km areas | within 1 m |
| Earth's tile means through the new steps, against ETOPO | printed as a record, no pass row |
| pictures at three fixed places a seed: old, new, Earth at the same scale | the owner's look decides the switch-over |

At most two rounds after the first trial, then stop and record; a third only if the second is below 1.3 with a named cause for the rest.

**Trial** (items 1 and 2 only, seed 1, key off by default): the picture above, old beside new, and the three edge counts. It goes on only if the count of all edges, land and sea, falls
well below 1.5. Steps b and c hold the tile means **of the new base**, as they do after the coasts step; items 3 and 4 are not built.

**Remarks of the worker, before the trial; they change nothing in the rule.**
- The count knows only the straight edges of the tiles. Tiles whose outlines merely wander would pass it and could still look like tiles. So the
  same count is printed for information on the *shifted* outlines (which tile the shifted position falls into); interior outlines should then be near 1.
- Today's land slope contains the cliffs on the tile edges, so the row "not below today's by more than 10 %" is strict for a method that removes them, not easy.

### Trial, measured (seed 1, after step c; `relief/centres.rs`, `world remap --centres`)
Weights w ∝ exp(−d²/2σ²); σ in tile spacings. A single shift with steepness below one (0.9) reaches 0.40 tile at most but only 0.12 rms. Twelve shifts in a row, each with its own noise and none
steeper than 0.9, reach 0.39 rms; none can fold, so neither can all together (but they can stretch a tile until its neck is thinner than a pixel, see the second form's table). That is an addition of the worker to item 2. Six combinations were computed; the sixth, σ 0.35 with 4 shifts (0.23 tile rms), gave 1.15 / 1.24. The best was picked on this one seed.

| | today | σ 0.50, 1 shift | σ 0.35, 1 | σ 0.25, 1 | σ 0.35, 12 | **σ 0.25, 12** |
|---|---|---|---|---|---|---|
| all edges, land / sea | 1.99 / 2.03 | 0.93 / 1.08 | 1.19 / 1.45 | 1.55 / 1.75 | 1.05 / 1.05 | **1.10 / 1.08** |
| margin edges | 15.6 / 16.9 | 7.6 / 8.2 | 10.8 / 13.1 | 12.2 / 16.0 | 6.2 / 8.2 | 6.0 / 8.8 |
| interior edges | 1.22 / 0.94 | 0.75 / 0.48 | 0.89 / 0.49 | 1.09 / 0.64 | 0.77 / 0.52 | 0.76 / 0.56 |
| base without texture, all edges | 2.03 / 2.07 | 0.98 / 1.21 | 1.22 / 1.53 | 1.57 / 1.79 | 1.05 / 1.05 | 1.09 / 1.09 |
| *shifted* outlines, all edges | – | 0.96 / 1.11 | 1.21 / 1.57 | 1.67 / 2.05 | 1.41 / 1.65 | 1.74 / 1.95 |
| *shifted* outlines, interior | – | 0.78 / 0.48 | 0.93 / 0.49 | 1.23 / 0.73 | 1.07 / 0.58 | 1.18 / 0.73 |
| land slope 50 / 90 % | 0.0088 / 0.0241 | 0.0080 / 0.0161 | 0.0085 / 0.0185 | 0.0086 / 0.0211 | 0.0086 / 0.0199 | 0.0087 / 0.0228 |
| heights at 1 / 99 % [m] | −6436 / 4882 | −6250 / 3525 | −6309 / 3987 | −6356 / 4353 | −6311 / 3970 | −6364 / 4301 |
| spectrum at d, d/2, land | −0.03, −0.05 | +0.11, −0.04 | +0.05, −0.06 | +0.06, −0.07 | +0.09, −0.03 | +0.08, −0.02 |
| spectrum at d, d/2, sea | −0.08, −0.07 | +0.08, −0.02 | +0.02, −0.04 | +0.03, −0.05 | +0.10, −0.03 | +0.11, −0.01 |
| land share; water [10⁹ km³] | 0.286; 1.632 | 0.270; 1.587 | 0.276; 1.601 | 0.279; 1.611 | 0.277; 1.599 | 0.280; 1.609 |
| one-pixel islands / all land pieces | 168 / 425 | 153 / 340 | 174 / 397 | 197 / 520 | 164 / 421 | 220 / 554 |

- **Wide weights meet the count by blur** (90 % slope −33 %, highest 1 % −1360 m). Narrow weights with one shift do not meet it: the shift is too small. Narrow weights with twelve shifts do both, on this seed: 90 % slope −5 %.
- **Not met yet, as information:** highest 1 % lower by 580 m (limit 300) and the sea-floor spectrum at d, +0.11 (limit 0.08). Items 3 and 4 are not built.
- **The steps are still tile outlines, now wandering:** on the shifted outlines the count is 1.74 / 1.95. The pass row cannot see that; the picture must be judged for it.
- Key off: all 11 output files of `world remap` are byte-identical to those made before.
- Figures `docs/figures/P10/g2/tiles_trial_seed1.jpg` (today and trial) and `tiles_trial_variants_seed1.jpg`, looked at: the hexagons are gone from ranges, margins and the plateau, and fronts stay sharp.
  New faults: the base looks crumpled in places, with crease-like spurs beside ranges; single tiles remain as blobs of tile size; the dimples of the texture are as before. σ 0.50 is soft blobs.

### Second form of the trial: noise on the distance (414), fixed before its first number (2026-12-30)
**Rows.** The row added above was set after the first trial and before this one; known when it was set: the picked variant (σ 0.25, 12 shifts) has 1.18 on land and 0.73 at sea. Margins are left out of it on purpose: a margin is a real step (Earth's own margins count
4.3 in this statistic). The limits of 300 m and 0.08 decades do not move; the picked variant misses both.

**Form.** Tile k is as far from a point p as d'_k(p) = |p − x_k| + b tanh(a n_k(p) / b), n_k gradient noise of its own for every tile, rms 1, taken at p; the tile with the smallest d' owns p. Cortial et al. (2019, section 3)
"warp the geodetic distances to the centroids using a simple noise function", without a formula or numbers; the form is mine. b = 0.45 of the smallest spacing of two centres, so that every tile keeps its own centre and none can
vanish. Heights and crust type from the same weights w_k ∝ exp(−d'_k² / 2σ²), Σ w = 1, σ = 0.25 tile as in the narrow variant. Noise: lattice 1.5 tiles (wavelengths up to three tiles) and three halvings, amplitudes falling by g each.

**Variants, no others will be computed:** A: a = 0.2 tile, g = 0.5. B: a = 0.3, g = 0.5. C: a = 0.4, g = 0.5. D: a = 0.3, g = 0.7 (more of the short waves).
**Which one is shown beside the twelve shifts:** the one with the smallest a (B before D) whose count of all edges is at most 1.10 on land and sea; if none, the one whose larger value is lowest. All four are reported.
**Also counted:** tiles whose owned area falls into several pieces, the area in the detached pieces, tiles without a pixel, the smallest owned area.

### Second form, measured (seed 1, after step c; all four variants)
| | today | 12 shifts, σ 0.25 | A | B | **C (shown)** | D |
|---|---|---|---|---|---|---|
| all edges, land / sea | 1.99 / 2.03 | 1.10 / 1.08 | 1.35 / 1.53 | 1.23 / 1.34 | **1.16 / 1.25** | 1.26 / 1.37 |
| margin edges | 15.6 / 16.9 | 6.0 / 8.8 | 10.3 / 13.5 | 8.8 / 11.6 | 7.9 / 10.6 | 9.2 / 11.9 |
| interior edges | 1.22 / 0.94 | 0.76 / 0.56 | 0.92 / 0.61 | 0.84 / 0.58 | 0.79 / 0.57 | 0.84 / 0.59 |
| base without texture, all edges | 2.03 / 2.07 | 1.09 / 1.09 | 1.38 / 1.55 | 1.25 / 1.36 | 1.18 / 1.26 | 1.28 / 1.38 |
| own outlines, all | – | 1.74 / 1.95 | 1.66 / 1.98 | 1.66 / 1.93 | 1.63 / 1.89 | 1.64 / 1.84 |
| **own outlines, interior (limit 1.10)** | – | **1.18** / 0.73 | 1.17 / 0.69 | 1.15 / 0.68 | **1.11** / 0.66 | 1.06 / 0.64 |
| land slope 50 / 90 % | 0.0088 / 0.0241 | 0.0087 / 0.0228 | 0.0086 / 0.0211 | 0.0086 / 0.0215 | 0.0087 / 0.0219 | 0.0087 / 0.0226 |
| heights at 1 / 99 % [m] | −6436 / 4882 | −6364 / 4301 | −6355 / 4248 | −6353 / 4200 | −6352 / 4164 | −6353 / 4196 |
| spectrum at d, d/2, land | −0.03, −0.05 | +0.08, −0.02 | +0.11, −0.05 | +0.12, −0.04 | +0.12, −0.03 | +0.08, −0.05 |
| spectrum at d, d/2, sea | −0.08, −0.07 | +0.11, −0.01 | +0.05, −0.03 | +0.06, −0.02 | +0.07, −0.02 | +0.04, −0.03 |
| one-pixel islands / all land pieces | 168 / 425 | 220 / 554 | 184 / 514 | 198 / 528 | 218 / 571 | 267 / 629 |
| tiles in several pieces; detached pieces; their area | 0 | 911; 1031; 0.15 % | 351; 370; 0.06 % | 1393; 1640; 0.42 % | 2562; 3339; 1.09 % | 4561; 6770; 1.56 % |
| smallest / largest owned area [mean tile]; tiles lost | – | 0.07 / 3.6; 0 | 0.18 / 2.1; 0 | 0.08 / 2.4; 0 | 0.03 / 2.6; 0 | 0.10 / 2.2; 0 |

- **No variant of the second form reaches 1.10 on all edges.** C is shown by the rule fixed before. More noise lowers the count but breaks tiles: at C a quarter of the 10 242 tiles own a detached piece (mostly a pixel or two), at D 45 %. More short waves (D)
  help the own-outline row and the slope, not the straight-edge count.
- **Own outlines, interior:** C misses the new row by 0.01 on land (1.11), D meets it (1.06), the twelve shifts miss it (1.18).
- Both forms miss the 300 m of the highest 1 % (−580 m shifts, −720 m C). The spectrum at d: the shifts miss at sea, C on land.
- Key off: 11 of 11 output files byte-identical; the twelve shifts repeat byte for byte with the new code.
- Figures `tiles_trial2_seed1.jpg` (today, twelve shifts, C) and `tiles_trial2_variants_seed1.jpg` (A, B, D), looked at: C has none of the creases and spurs of the shifts; fronts are sharp and frayed, the base
  looks the most natural of the three. Against it: the long front at the right still runs along the tiles' line, only ragged; the one-tile lake in the high plateau has nearly vanished (its tile lost area); D and B show grains at the fronts. The
  dimples of the texture are the same in all.
- Reading, not proven: the noise of the distance moves an outline only across, at most about half a tile, and an outline stays where it was on average; the shifts carry it further. That is why the straight-edge count stays higher.

### The finished method and round one (415), fixed before its first number (2026-12-30)
The distance form C (σ 0.25 tile, noise 0.4 tile, g 0.5) goes on; the twelve shifts are dropped, their numbers stay above and their code is taken out. The pass rule is unchanged. **One size of each thing, no picking; seeds 1 to 3 are judged together.**

**Order of the steps:** shift, distance form at the shifted place, means and spread over the areas (step a); texture (b); erosion (c).

1. **One long shift.** p' = p + δ(p), one octave of gradient noise, lattice 3.5 tiles (wavelengths 3.5 to 7 tiles), **0.35 tile rms**, no chain. Weights, owner, crust type and ages are taken at p'.
   *Does 0.35 fit under a steepness of 0.9?* Steepness grows as size / wavelength. Tried on the noise alone, twelve noise seeds, no world: with a lattice of 3 tiles 0.9 is reached at 0.32 to 0.34 tile rms (too short),
   with 3.5 tiles at 0.36 to 0.41, with 4 at 0.43 to 0.48. So 3.5 is the shortest lattice (in halves of a tile) that allows 0.35. If a world's noise allows less, the shift is made smaller there and that is reported.
2. **Item 3, mean and spread over the areas.** Areas: the pixels nearest to each centre of the icosphere one level coarser (2562 areas, 470 km apart). Wanted in every area: mean and standard deviation of the tiles' values over the area's
   pixels, each pixel with the value of its nearest tile. D = base minus a smooth field that takes the area means out; z = G D + a smooth field that puts the wanted means in. Smooth: linear in the triangles between the area centres, as `means.rs`
   does for tiles. The gain G is made of one number per area in the same way, each number between 1 and 3 and changed by (wanted / found) spread, 30 rounds. Then z is cut to the lowest and highest tile value of the world and the means are put
   back, in turn, until both hold to 0.001 m. An area that would need a gain below 1 or above 3 keeps its difference; how many is printed. The bound holds for the base; the texture lies on top, as today.
   *Sum of heights:* exact through all steps, as today. *Water:* today's fine map does not hold the water exactly either (measured on seeds 1 to 3: 0.6 % more than the tiles, 0.6 % after step c); that is the unbuilt step d, which solves the sea level. Printed beside the tiles' value, not mended here.
3. **Item 4, texture.** Its mean, and the means after erosion, are held over the same areas. Its first lattice is one tile, not two: with means held over 470 km the longer waves would no longer be taken out, and those are the tiles' own relief.
   **Size, fitted once on Earth:** one factor for continental and one for oceanic crust on the existing table (`EARTH_CONTINENTAL`, `EARTH_OCEANIC`), so that Earth's map after step b has ETOPO's power (both at 0.25°) at 56 to 235 km, in patches of 48 × 48 points
   that are at least 90 % land (continental factor) or sea (oceanic factor) in ETOPO. The map is linear in the factor, so two maps give the answer. *Settled* means: both factors between 0 and 2, and the run with them within 5 % of ETOPO's power. If not: stop and report.
4. **Three places a seed** (40° of latitude by 60° of longitude; centre latitude, longitude), chosen by a rule on the tile values alone: the window nearest to 75 % land (seed 1: the one shown so far); the one around the highest tile between 50° S and 50° N; the one with the most
   one-tile lakes and islands. Seed 1: (−5, 280), (0, 330), (20, 140). Seed 2: (0, 280), (−30, 240), (10, 210). Seed 3: (−30, 200), (40, 130), (30, 170). Earth: (−20, 290) Andes, (30, 90) Tibet, (0, 120) Malay Archipelago.
5. **Printed beside the rule.** *One-tile things:* a tile whose neighbours all lie on the other side of sea level (seed 1: 19 lakes, 20 islands; seed 2: 5, 28; seed 3: 8, 24). One survives if, among the pixels its tile owns, those on its own side of sea level make up at least a quarter of a
   mean tile. Also: one-pixel islands, tiles in several pieces, tiles without a pixel, heights cut to T42 (rms difference, land fraction), Earth's tile means against ETOPO.

### Round one, measured (seeds 1 to 3, after step c, one result; `tools/g2_tiles_round.py`)
**Not passed.** Every seed misses at least two rows, and item 3 as fixed above has a fault of its own (below). Texture on Earth: factors 0.528 (continental) and 0.972 (oceanic), settled (check 1.000 and 0.962 of ETOPO's power; `docs/tuning.md`).

| row | limit | seed 1: today, new | seed 2 | seed 3 |
|---|---|---|---|---|
| steep on tile edges, all, land | ≤ 1.10 | 1.99, 1.04 | 1.88, 1.02 | 1.92, 0.98 |
| same, sea | ≤ 1.10 | 2.03, 1.07 | 2.11, 1.06 | 2.07, 1.08 |
| own outlines, interior, land | ≤ 1.10 | 1.04 | 1.04 | 1.09 |
| same, sea | ≤ 1.10 | 0.74 | 0.77 | 0.61 |
| spectrum at d, land | within 0.08 | −0.03, +0.07 | +0.14, **+0.10 missed** | +0.11, **+0.14 missed** |
| spectrum at d, sea | within 0.08 | −0.08, +0.07 | −0.14, +0.07 | −0.14, +0.08 (0.077) |
| spectrum at d/2, land; sea | within 0.08 | −0.02; −0.01 | 0.00; +0.01 | 0.00; 0.00 |
| land slope, 50 % | ≥ 0.9 × today | 0.0088, **0.0057 missed** | 0.0069, **0.0041 missed** | 0.0076, **0.0045 missed** |
| land slope, 90 % | ≥ 0.9 × today | 0.0241, 0.0273 | 0.0179, 0.0194 | 0.0202, 0.0236 |
| slope of the spectrum, land; sea | ≥ 0.9 × today | 3.61, 4.03; 3.43, 3.72 | 3.38, 3.67; 3.51, 3.85 | 3.47, 3.85; 3.40, 3.75 |
| lowest 1 % [m] | ≤ today + 300 | −6436, −6435 | −6319, −6318 | −6932, −6902 |
| highest 1 % [m] | ≥ today − 300 | 4882, **4517 missed** (−364) | 3971, **3611 missed** (−359) | 5125, 5137 |
| means over 470 km, largest error [m] | ≤ 1 | < 0.0001 | < 0.0001 | < 0.0001 |

| printed | seed 1 | seed 2 | seed 3 |
|---|---|---|---|
| heights cut to T42: rms difference [m]; land share today, new | 188; 0.258, 0.257 | 172; 0.292, 0.290 | 184; 0.287, 0.285 |
| land share: tiles, today, new | 0.277, 0.286, 0.277 | 0.319, 0.328, 0.318 | 0.308, 0.319, 0.309 |
| water [m over the globe]: tiles, today, new | 3180, 3201, 3181 | 2955, 2974, 2962 | 3211, 3232, 3216 |
| one-tile lakes; islands of the history, still there | 17 of 19; 17 of 20 | 4 of 5; 24 of 28 | 7 of 8; 18 of 24 |
| one-pixel islands / all land pieces: today, new | 168 / 423, 79 / 265 | 237 / 557, 106 / 339 | 207 / 510, 90 / 349 |
| tiles in several pieces (share of the globe); without a pixel; smallest owned area [mean tile] | 2690 (1.1 %); 0; 0.015 | 2515 (1.1 %); 0; 0.037 | 2568 (1.1 %); 0; 0.019 |
| shift: rms, largest [tiles]; steepness | 0.35, 1.04; 0.88 | 0.35, 0.94; 0.80 | 0.35, 0.93; 0.82 |
| spread in the areas: wanted, before, after [m] | 1274, 1038, 1215 | 1223, 1016, 1188 | 1305, 1066, 1255 |

(The pieces of land are joined round the globe here; the earlier 425 of seed 1 did not do that. Sum of heights: kept to 10⁻⁶ m.)
Earth's tile means through the new steps against ETOPO (record): rms 335 m, median 142 m, 95 % 694 m, largest 3535 m; 366 of 10 242 tiles change sides of sea level; land 0.2865 in ETOPO, 0.2875 new.

**The fault of item 3 (found in the picture of seed 3, place 1: a dead straight step in the open sea along 180°).** The two smooth fields, the one that takes the means out and the one that puts the wanted ones in, are exact solutions and swing from area to area
where a front runs. They do not cancel. Along 20° S the base is a flat −5250 m; after item 3 it rises to −4503 m and then falls to the world's lowest value, −6111 m, within 1.5° of longitude, with a crease on the line between two area centres.
How much (base, before texture): on seeds 1, 2, 3 5.5, 6.2, 5.8 % of the globe lies more than 100 m outside the range of all tiles within two rings (above 2.9 to 3.5 %, below 2.3 to 3.0 %; *corrected* with the tool: 4.5, 5.0, 5.5 % stood here, a column misread); 7.7, 9.7, 11.0 % of the globe lies on the world's lowest value, against 1.2, 2.1, 5.3 % of the tiles.
Also, the promised 0.001 m on the bounds was not reached in 200 rounds: up to 24, 19, 19 m remain. So the rows met here are met by a map with false relief in it, and count as information only.
Behind it is a conflict in the order itself: the shift moves a coast by 0.35 tile, which changes the mean of a 470 km area by up to 2.6 to 3.5 km; put back exactly by a smooth field, that must lift or press the ground around the front.

**The other misses.** *Land slope at 50 %:* this is the texture. Today's median slope is 0.0069 to 0.0088, Earth's own at 0.25° is 0.0022, the new one 0.0041 to 0.0057. The fit on Earth halves the texture on land, the row asks for today's: both cannot be had. *Highest 1 %:* today's raster lies
above the tiles' own 99 % value (seed 1: tiles 4607, today's raster 4828, new raster 4507; seed 2: 3873, 4101, 3643); against the tiles the new base loses 100 and 230 m. *Spectrum at d on land:* today's own value on seeds 2 and 3 is +0.14 and +0.11.

**Figures** `docs/figures/P10/g2/tiles_round1_seed1.jpg`, `_seed2`, `_seed3` (today, new, Earth), looked at: the hexagon outlines are gone at all nine places; fronts and coasts look natural; the land between them is smoother than today, still rougher than Earth's plains. Faults: the straight step above; broad
false swells and pits beside fronts (counted above); spiky coasts in places (seed 2, place 1, west); ranges have no direction, unlike Earth's.

### Round two (416), fixed before its first number (2026-12-30); the second and last round
Ruling: the gain is dropped. The coasts go back sideways, by an offset on each tile's distance; only the remainder goes into the heights. Noise, σ, areas, places, and the shift's size (0.35 tile rms) and the texture's lattice stay as in round one; the texture's size is fitted once more on Earth, by the same statistic.

**Form of the offset.** The weights become w_k(p) ∝ exp(−d'_k(p)² / 2σ² + b_k + λ(p) z_k). The pixel belongs to the tile with the largest weight. Two parts:
- **b_k, one number a tile:** moves the outline of the tile outwards or inwards all round, until the tile owns its proper area: Σ over the pixels of w_k × pixel area = the area of the pixels nearest to its centre. Each round b_k grows by ln(proper / owned), the known fixed-point form for this problem (Sinkhorn's). It acts on the squared distance, so without noise the outlines stay straight lines parallel to the old ones.
- **λ(p), my addition, named here:** right areas are not enough. The long shift carries a coast across the border of a 470 km area with every tile whole, and the area's mean still changes. So the outlines between high and low tiles are moved a little further, smoothly from area to area: λ is linear in the triangles between the area centres, one number an area, each round grown by half of (wanted − found mean) / (area mean of the
  variance of z under the weights). It moves a coast towards the sea where an area is too low, and does nothing where all tiles are alike. |λ| × (standard deviation of the tiles in reach of the area) is at most 8 (about one tile's width of moving). It takes back part of the shift near fronts; that is what the 1 m row costs.
- Every height of the base is still a mean of tile values with positive weights that sum to one: this step cannot make false relief.

**Stop.** At most 400 rounds; earlier when every tile is within 2 % of its proper area and every 470 km area within 1 m of its mean. "Areas reached" means: at least 99 % of the tiles within 5 %. If not reached, or a tile without a pixel, or detached pieces above 1.15 % of the globe (round one: 1.07 to 1.15 %): stop, as ordered.
**A centre stays with its tile:** at the place whose shifted position is the centre x_k (found from the shift), tile k must have the largest weight. After every tenth round and at the end, b_k is raised where it does not, for all tiles until none is left; where that does not end in 200 passes, λ is halved in the areas around those tiles and it is tried again.
**Remainder.** One smooth field, as `means.rs` makes it, brings every 470 km area to its mean exactly. Its largest value and its rms are printed. No gain, no cut to the world's bounds.

**Amended before any map of the round (30 Dec, 17:30), after trials on made test worlds of 642 tiles with random heights (no generated world, no Earth):**
- *The shift gets no divergence:* δ = p × ∇ψ, ψ one octave of gradient noise, instead of noise per axis. The old shift squeezed some tiles to half their area; giving them their area back pushed neighbours off their centres (1.6 to 4.7 % of the tiles stayed more than 5 % off). The new one carries areas along unchanged; on two test worlds none and one of the 642 tiles stay more than 5 % off then.
  Size as before, 0.35 tile rms. Lattice 5 tiles instead of 3.5: with the noise alone, twelve seeds, a steepness of 0.9 allows 0.35 to 0.42 tile at 5, only 0.32 to 0.38 at 4.5.
- *Quiet centres:* within 0.3 tile of a centre the noise on the distances falls smoothly to nothing. So a centre has a full spacing of room before a neighbour can own it.
- *λ is needed, as expected:* with right tile areas alone the means on the test world stay off by up to 1030 m and the remainder is 224 m rms; with λ (limit 8) 573 m and 58 m rms. The 1 m of the stopping rule was not reached there: a remainder in the heights must be expected, and with it possibly a miss of the new row.
- *Solver:* a step of λ divides by at least 0.05 of the variance of the tiles in reach. The raising of b is given up after 30 passes, not 200; λ is then halved around the tiles raised most (above 0.9 of the largest raise), b starts again from where it was, and λ stays below that there.
- *After the code review:* the limit of λ of an area counts the largest spread its λ meets, also in the areas around; b changes by at most 2 a round; every weight falls to nothing between 1.2 and 1.6 tiles from its centre, inside the two rings
  looked at (else a tile could come and go on the old straight lines); the halving acts on the limit. The three stop conditions are rows of the tool.

**Rows.** All rows and limits as before. Two changes:
- *New:* false relief, at most 0.5 % of the globe more than 100 m outside the range of all tiles within two rings of the owner; base before texture. **Today's value, printed first: 0.0 % on seeds 1, 2 and 3** (today's raster is bounded by the neighbours' values). Round one: 5.5, 6.2, 5.8 %.
- *Land slope at 50 %, two rows:* the old one (≥ 0.9 × today), and the proposed one (at least Earth's own median, no further from Earth's than today's). **The owner has said yes to the new one (30 Dec, before round two was computed):** it is judged; the old one is printed beside it for good, and round one stays recorded as missed.

### Round two stopped before its maps (2026-12-30): with the noise as fixed, the offsets tear the tiles
**No map of seeds 1 to 3 was computed; round two is not used up.** The stop condition "tearing tiles more than today's 1.1 % of the area" is met already on Earth's moment, where the texture was to be fitted. Everything below was measured on Earth's heights (base, no texture), with one-off builds; the relief off by default is unchanged.
"False" is the share of the globe more than 100 m outside the tiles' range (limit 0.5 %); "off" are tiles more than 5 % from their proper area (limit 1 % = 102 tiles). No centre and no tile was lost in any run.

| on Earth | detached pieces (limit 1.15 %) | off | area mean before the remainder, worst [m] | remainder, largest / rms [m] | false |
|---|---|---|---|---|---|
| shift only, no offsets | 1.08 % | 9148 | 1409 | 2202 / 229 | 0.92 % |
| b alone (right areas, no λ), noise seeds 0 / 1 / 2 / 3 | 1.91 / 2.03 / 1.95 / 1.93 % | 0 / 0 / 1 / 0 | 1346 / 1234 / 2201 / 1993 | 2175 / 214, 1967 / 216, 3632 / 217, 3059 / 214 | 0.81, 0.76, 0.74, 0.83 % |
| λ limit 1; 2; 4 | 1.97; 1.99; 2.23 % | 0; 2; 18 | 1257; 1162; 966 | 2036 / 188; 1887 / 165; 1592 / 124 | 0.64; 0.49; 0.30 % |
| **λ limit 8, as fixed for the round** | **2.78 %** | **225** | 618 | 1019 / 72 | 0.12 % |
| λ 4, noise 0.3 tile instead of 0.4 | 0.89 % | 10 | 1009 | 1664 / 127 | 0.28 % |
| λ 8, noise 0.3 | 1.26 % | 150 | 636 | 1052 / 74 | 0.12 % |
| λ 4, noise 0.2 | 0.17 % | 1 | 1040 | 1713 / 130 | 0.27 % |
| λ 8, noise 0.2 | 0.36 % | 82 | 675 | 1132 / 76 | 0.12 % |

(The rows with noise 0.4 and λ 0, 4, 8 were also run without the quiet centres: 1.97, 2.33, 2.89 %, so these are not the cause.)

- **Cause:** with noise of 0.4 tile a tile's edge is a fringe. An offset that lets a small tile grow back, or a large one shrink, widens the fringe into islands. Right areas alone double the detached share, on every noise seed. λ adds to it.
- **Right areas alone do not bring the means back:** 214 m rms must still go into the heights, against 229 m with no offsets at all; the shift carries coasts across the borders of the areas with the tiles whole. λ does the work.
- **The 1 m row and the row against false relief go together on Earth** from a λ limit of 2 upwards (0.49 %, 0.30 %, 0.12 %).
- **What fits all three stop conditions on Earth:** noise 0.3 or 0.2 with λ limit 4 (also noise 0.2 with 8). That changes the noise, which the round keeps, so it needs a ruling. The price is not known: with less noise in the second trial (A, B) the count on the tile edges was higher (1.35 / 1.53 and 1.23 / 1.34 against 1.16 / 1.25), there without the long shift, which now carries fronts off the lines.
- *Texture:* the two maps for the fit were made (λ 8, noise 0.4): factors 0.756 and 1.125. Not checked, not adopted, not logged as a value; the base will change. The factors in the code are still those of round one and do not belong to this base.

### Round two goes on with one other pair (417), fixed before any seed was computed (2026-12-30)
**Noise on the distances 0.3 tile rms (was 0.4), limit of λ 4 (was 8).** Found on Earth's heights alone, by the stop conditions, not by the edge count. No other size is tried after it: if the edge count misses because of the smaller noise, that is round two's result.
All else as fixed in "Round two" and its amendment. The texture is fitted once more on Earth on this base, with one check run. If a stop condition breaks on a seed, the round is finished and that is reported as its result.
*Added by the advisor:* the place of the largest remainder in the heights is printed for each seed, with one further picture there (today, new), centred on the nearest whole degree; within 20° of a pole the window is moved to the pole's edge. The three fixed places stay.

### Round two, measured (seeds 1 to 3, after step c, one result; 2026-12-30)
**Not passed.** On every seed at least five judged rows are missed. The three stop conditions hold on every seed. Frozen binary `toyclim8` (sha256 1b529071…). Texture fitted once on Earth, 0.851 and 1.162, settled (check 1.000 and 0.968; `docs/tuning.md`).
Two reviews were run on this code (six and two findings, all mended). "Today, new" where today has a value.

| row | limit | seed 1 | seed 2 | seed 3 |
|---|---|---|---|---|
| steep on tile edges, all, land | <= 1.10 | 1.99, 1.14 **missed** | 1.88, 1.13 **missed** | 1.92, 1.09 |
| steep on tile edges, all, sea | <= 1.10 | 2.03, 1.15 **missed** | 2.11, 1.18 **missed** | 2.07, 1.20 **missed** |
| steep on own outlines, interior, land | <= 1.10 | 1.08 | 1.15 **missed** | 1.17 **missed** |
| steep on own outlines, interior, sea | <= 1.10 | 0.66 | 0.64 | 0.49 |
| spectrum at d/1, land | within 0.08 | -0.0292, 0.14 **missed** | 0.14, 0.09 **missed** | 0.11, 0.10 **missed** |
| spectrum at d/2, land | within 0.08 | -0.05, 0.0050 | -0.0240, -0.0176 | -0.05, -0.0077 |
| spectrum at d/1, sea | within 0.08 | -0.08, 0.07 | -0.14, 0.05 | -0.14, 0.07 |
| spectrum at d/2, sea | within 0.08 | -0.07, -0.0143 | -0.08, 0.0012 | -0.09, -0.0145 |
| land slope 50 %, old rule, printed only | >= 0.9 x today | 0.0088, 0.0070 **missed** | 0.0069, 0.0053 **missed** | 0.0076, 0.0059 **missed** |
| land slope 90 % | >= 0.9 x today | 0.0241, 0.0210 **missed** | 0.0179, 0.0151 **missed** | 0.0202, 0.0176 **missed** |
| land slope 50 %, the rule (owner, 30 Dec) | >= Earth's 0.0022, no further from it than today | 0.0088, 0.0070 | 0.0069, 0.0053 | 0.0076, 0.0059 |
| spectrum slope 56-470 km, land | >= 0.9 x today | 3.61, 3.84 | 3.38, 3.55 | 3.47, 3.57 |
| spectrum slope 56-470 km, sea | >= 0.9 x today | 3.43, 3.67 | 3.51, 3.77 | 3.40, 3.75 |
| lowest 1 % [m] | <= today + 300 | -6436, -6531 | -6319, -6416 | -6932, -7039 |
| highest 1 % [m] | >= today - 300 | 4882, 4175 **missed** | 3971, 3155 **missed** | 5125, 4935 |
| means over 470 km, largest error [m] | <= 1 | 0.0000 | 0.0000 | 0.0000 |
| false relief, share of the globe | <= 0.005 | 0.00, 0.0252 **missed** | 0.00, 0.0243 **missed** | 0.00, 0.0253 **missed** |
| stop: tiles more than 5 % off their area | <= 0.01 | 0.0035 | 0.0023 | 0.0019 |
| stop: tiles without a pixel or their centre | <= 0 | 0.00 | 0.00 | 0.00 |
| stop: detached pieces, share of the globe | <= 0.0115 | 0.0093 | 0.0097 | 0.0091 |

| printed | seed 1 | seed 2 | seed 3 |
|---|---|---|---|
| remainder in the heights, largest [m] and where (lat, lon) | −3929 at (−2.4, 332.4) | +3688 at (−7.6, 240.6) | +3118 at (−2.4, 221.9) |
| remainder, rms [m]; worst area mean before it [m] | 199; 2165 | 177; 2213 | 177; 1837 |
| false relief, above / below the tiles' range | 0.8 / 1.7 % | 0.5 / 1.9 % | 0.7 / 1.8 % |
| base outside the world's lowest or highest tile, at most [m] | 1892 | 1854 | 1668 |
| highest 1 % [m]: tiles, today, new | 4607, 4882, 4175 | 3873, 3971, 3155 | 5060, 5125, 4935 |
| one-tile lakes; islands still there | 17 of 19; 16 of 20 | 3 of 5; 23 of 28 | 6 of 8; 19 of 24 |
| one-pixel islands / land pieces: today, new | 168 / 423, 165 / 406 | 237 / 557, 241 / 554 | 207 / 510, 177 / 469 |
| tiles in several pieces | 2224 | 2307 | 2133 |
| heights cut to T42: rms difference [m]; land share today, new | 144; 0.258, 0.258 | 139; 0.292, 0.291 | 138; 0.287, 0.286 |
| land share: tiles, today, new | 0.277, 0.286, 0.278 | 0.319, 0.328, 0.316 | 0.308, 0.319, 0.307 |
| water [m over the globe]: tiles, today, new | 3180, 3201, 3157 | 2955, 2974, 2937 | 3211, 3232, 3191 |

Earth's tile means against ETOPO (record): rms 290 m, median 141 m, 95 % 627 m, largest 1891 m; 331 tiles change sides of sea level; land 0.286 in ETOPO, 0.284 new.

**Causes.**
- *The remainder is the price of the 1 m row, and it is high.* The generated worlds have ranges of 5 km beside sea floor of −6 km; Earth, on which the pair was found, is gentler (false relief 0.28 % there, 2.4 to 2.5 % here; the choice on Earth did not carry over). A front that the shift moves by 0.35 tile changes the mean of a 470 km area by up to 2 km. The outlines may not move back that far
  (λ at its limit in 1805 to 1864 of the 2562 areas), and what is left is put into the heights beside the front. Measured on Earth, not on the seeds: a higher limit of λ lowers the remainder but tears the tiles.
- *The 1 m row and the row against false relief are not both met.* As ordered, neither is moved.
- *Edge counts, 90 % slope, spectrum at d, own outlines:* the noise is smaller and the coasts are drawn back towards the tiles' lines (reading, not separated by a run): 1.09 to 1.20 on the straight edges, against 0.98 to 1.08 in round one with its false relief. In the pictures the outline of the tiles is weakened, but on several long coasts still to be guessed.
- *Highest 1 %:* also against the tiles' own values it now falls by 431, 718 and 125 m. The weights mix the edge of every high tile with its neighbours, and without the gain nothing gives that back.
- *Median land slope:* met by the owner's rule; closer to Earth than today, still more than twice Earth's.

**Figures** `docs/figures/P10/g2/tiles_round2_seed1.jpg`, `_seed2`, `_seed3`, and at the largest remainder `tiles_round2_worst_seed1.jpg`, `_seed2`, `_seed3`, looked at. Better than today: no clean hexagons, one-tile islands look less like cut-out discs. No straight step as in round one was seen. Against it: long coasts and the high range of seed 3, place 1, still run in tile-sized
bends; the texture's dimples are as before. At the three worst places nothing looks broken at a glance, but the false heights are real: seed 1, a strait beside the high range is filled to a shallow sea; seed 2, a white summit stands at the coast where the tiles have none; seed 3, a pale shoal lies in the deep sea beside the range, and a summit is raised.

### What the climate model would see (418), read from saved files (2026-12-30); a record, no pass row
Asked: round one's base **before** its item 3, against today's map. **That base was not saved**, and the frozen program (`toyclim5`) has no switch to leave item 3 out, so it could not be made without a change of code. Nothing was run.
What the files do hold is which tile owns every pixel there. Each pixel given its tile's height is that base with hard edges, a **stand-in**. Tested once where both exist (second trial C, seed 1, noise 0.4, no shift): T42 rms 233 m by the stand-in, 219 m true; largest −2701, −2227 m; area means rms 248, 231 m; ground 109 against 157 m. So its height numbers are about 6 % too
high in rms and about a fifth too high at the largest; its ground numbers are too low by about a third and are not used.
"Ground" is max(height, 0), what the model reads (before its own smoothing). Bases (no texture) are compared with today's base, finished maps with today's finished map. `tools/g2_tiles_seen.py`, not reviewed.

| against today | round one before item 3, stand-in [estimate] | round one, base | round two, base | round one, finished | round two, finished |
|---|---|---|---|---|---|
| heights at T42, rms [m], seeds 1 / 2 / 3 | **369 / 365 / 389** | 180 / 166 / 172 | 128 / 125 / 126 | 188 / 172 / 184 | 144 / 139 / 138 |
| largest [m], seed 1 (lat, lon) | −2885 (19, 151) | +1286 (28, 254) | +847 (−5, 332) | +1302 (28, 255) | +978 (−5, 333) |
| seed 2 | −3056 (−25, 242) | −1421 (70, 16) | −856 (−13, 183) | −1335 (70, 15) | +919 (−19, 183) |
| seed 3 | +2936 (−19, 186) | +968 (−69, 242) | −722 (−20, 336) | −1068 (−41, 121) | +764 (−3, 224) |
| the same over today's land, rms [m] | 432 / 372 / 412 | 215 / 170 / 180 | 151 / 124 / 134 | 220 / 174 / 188 | 161 / 131 / 141 |
| largest over land [m] | −2885 / −3056 / +2926 | −1208 / −1421 / −955 | −814 / −856 / −722 | −1250 / −1335 / −1068 | −871 / −891 / −710 |
| ground at T42 over land, rms [m] | (223 / 179 / 226, too low) | 191 / 144 / 171 | 196 / 158 / 172 | 192 / 145 / 174 | 203 / 163 / 177 |
| land share, today → new, seed 1 | 0.283 → 0.277 | → 0.276 | → 0.274 | 0.286 → 0.277 | → 0.278 |
| seed 2 | 0.328 → 0.318 | → 0.319 | → 0.315 | 0.328 → 0.318 | → 0.316 |
| seed 3 | 0.316 → 0.308 | → 0.307 | → 0.304 | 0.319 → 0.309 | → 0.307 |
| T42 cells (of 8192) that change between mostly land and mostly sea | 342 / 281 / 341 | 295 / 284 / 339 | 239 / 249 / 302 | 287 / 271 / 351 | 234 / 245 / 303 |
| means over 470 km against the tiles, rms [m] | 365 / 368 / 385 | 0 | 0 | 0 | 0 |
| largest [m] | −2940 / +2777 / +3565 | 0 | 0 | 0 | 0 |
| false relief [% of the globe] | 0 by construction | 5.5 / 6.2 / 5.8 | 2.5 / 2.4 / 2.5 | (base) | (base) |

- **Without any putting back the heights at T42 differ from today's about twice as much as in round one** (about 350 m rms after the correction for the stand-in, estimated from one map), and up to about 2.5 km at single places.
- **For the land and sea of the climate model it makes little difference:** 3.4 to 4.3 % of the globe changes sides at T42, against 2.7 to 3.5 % in rounds one and two. The land share is the tiles' own within 0.001 in the stand-in.
- The mean height of the world moves by +3, −6 and −2 m in the stand-in; "the world's sums stay exact" would still have to be built.
- *Today's map is itself not the tiles:* its area means differ from the tiles' by 82 to 84 m rms (base) and 97 to 100 m (finished), its land share is 0.006 to 0.009 above theirs (base).

**Figure** `docs/figures/P10/g2/tiles_rounds_side_by_side.jpg`: the first fixed place of each seed, today, round one, round two, Earth (finished maps; the base before item 3 cannot be shown). Looked at: round one leaves the tile lines most clearly and has the smoothest plains, but shows its false step on the left of seed 3; round two is closer to today, with the
tiles' bends still to be guessed.

### Round three, fixed before its first number (2026-12-30); the third and last round
Approved by the owner on 30 Dec 2026, evening, point 4: "without the rule that keeps the average height over areas of about 500 km. The world's totals (water, total height, continental area) stay exact, and the difference the climate model sees is printed." Whether the method becomes the standard the owner decides later, on the pictures. It stays off by default.

**Form.** Round one's base with round one's sizes: noise on the distances 0.4 tile rms (lattice 1.5 tiles, 4 octaves, gain 0.5), one shift of 0.35 tile rms, blend 0.25 tile. No area means put back, no gain on the spread, no offsets, no tilt (round two's `offsets.rs` is taken out).
**The shift is round one's** (noise per axis, lattice 3.5 tiles). For the later one (free of divergence, lattice 5) I have no reason that does not come from a result: it was made to help the offsets of round two, which are gone.
**The world's totals.** Wanted: the sums over the tiles' own values, every pixel with the value of its nearest tile (the regions today's map uses too; how far these sums are from those with the exact tile areas is printed).
- *Water and land volume,* ∫ max(−z, 0) and ∫ max(z, 0): one factor on all land heights and one on all sea depths (`means::hold_volumes`, as in the coasts step), after step a, after step b and after step c. The coastline does not move by it. Both volumes exact make the **sum of heights** exact. The factors are printed.
- *Continental area:* a pixel is continental where the weighted share of continental tiles lies above a level; the level (one half until now) is chosen so that the area is the tiles' (`choose_level` of the coasts step, to within one pixel).
- *Tolerances (judged, on the saved float32 maps, against the tiles):* water volume 10⁻⁶ of itself; land volume 10⁻⁶ of itself; mean height of the world 0.01 m; continental area 10⁻⁵ of itself (one pixel at the equator is about 4 · 10⁻⁶).

**Texture.** As in round one (item 4): first lattice one tile, its mean held over the 470 km areas. What is held there, in steps b and c, are the area means of the base itself, whatever they are. Its two factors are fitted once on Earth for this base, by the rule of item 4, and logged.
*Added after the code review, before any number:* the volume factors make the map no longer quite linear in the texture's factor, so the fit takes a third map of Earth (½, ½) in place of the mean of the other two. The frozen program gets the fitted factors on the command line.
*Also amended before any number:* the erosion holds the area means of the map that enters it, that is the base's as moved by the volume factors after the texture; the largest such move is printed. With the base's own means, as written above, it fails on a made test world: the erosion moves land only, so in an area that is
nearly all sea a sliver of land would have to make up for the change of the whole sea, a false height of the kind this round is to avoid.
**Saved before every step:** `base.npy` (before the totals), `raster.npy` (after them, before the texture), `detail.npy` (before erosion), `relief.npy`; also `shifted_cell.npy` and `continental.npy`.

**Rows.** All rows and limits as before, with these changes: the row "means over 470 km" falls away (its errors are printed); the land slope at 50 % is judged by the owner's rule of 30 Dec, the old rule printed beside it; false relief stays, at most 0.5 % of the globe (on `raster.npy`, that is with the totals' factors in it; `base.npy` beside it);
the three stop conditions of round two are no rows any more, torn tiles are printed; four new rows of the totals with the tolerances above.
**Printed:** heights at T42 against today's map (rms, largest with its place, also over land only); land share; T42 cells that change between land and sea; means over 470 km against the tiles; highest 1 % against today and against the tiles' own; one-tile and one-pixel counts; Earth against ETOPO.
**Pictures.** The same three places a seed; a fourth where the finished map differs most from today's at T42 (over the globe; the window's centre is that place, latitude cut to ±70°). One picture side by side: today, round one, round three, Earth, at the first place of each seed.
**Once.** Seeds 1 to 3 are computed once with the frozen program. No fourth round; what misses is recorded.

### Round three, measured (seeds 1 to 3, after step c, one result; 2026-12-30)
**Not passed.** Seeds 1, 2, 3 miss three, five and three judged rows. The world's totals are exact. Frozen program `toyclim9` (sha256 b99f2487…, commit fd3b9a8); texture fitted once on Earth, 0.912 and 1.165, settled (check 1.001 and 0.969; `docs/tuning.md`). No fourth round.

| row | limit | seed 1: today, new | seed 2 | seed 3 |
|---|---|---|---|---|
| steep on tile edges, all, land | ≤ 1.10 | 1.99, 1.05 | 1.88, 1.04 | 1.92, 0.99 |
| same, sea | ≤ 1.10 | 2.03, 1.04 | 2.11, 1.04 | 2.07, 1.05 |
| own outlines, interior, land | ≤ 1.10 | **1.103 missed** | **1.21 missed** | **1.25 missed** |
| same, sea | ≤ 1.10 | 0.66 | 0.67 | 0.54 |
| spectrum at d, land | within 0.08 | −0.03, +0.03 | +0.14, **+0.10 missed** | +0.11, **+0.10 missed** |
| spectrum at d, sea | within 0.08 | −0.08, +0.05 | −0.14, +0.05 | −0.14, +0.05 |
| spectrum at d/2, land; sea | within 0.08 | −0.04; −0.02 | −0.01; 0.00 | −0.03; −0.01 |
| land slope, 50 %, the owner's rule | ≥ Earth's 0.0022, no further from it than today | 0.0088, 0.0075 | 0.0069, 0.0058 | 0.0076, 0.0063 |
| the old rule, printed only | ≥ 0.9 × today | missed (0.85) | missed (0.83) | missed (0.83) |
| land slope, 90 % | ≥ 0.9 × today | 0.0241, 0.0220 | 0.0179, **0.0158 missed** | 0.0202, 0.0182 (just) |
| slope of the spectrum, land; sea | ≥ 0.9 × today | 3.61, 3.76; 3.43, 3.60 | 3.38, 3.52; 3.51, 3.75 | 3.47, 3.59; 3.40, 3.68 |
| lowest 1 % [m] | ≤ today + 300 | −6436, −6537 | −6319, −6388 | −6932, −7081 |
| highest 1 % [m] | ≥ today − 300 | 4882, **4477 missed** (−405) | 3971, **3390 missed** (−581) | 5125, 5163 |
| false relief [% of the globe] | ≤ 0.5 | 0, **1.28 missed** | 0, **0.72 missed** | 0, **1.09 missed** |
| water volume, relative error | ≤ 10⁻⁶ | 0.0065, 9 · 10⁻¹¹ | 0.0065, 2 · 10⁻¹¹ | 0.0065, 5 · 10⁻¹¹ |
| land volume, relative error | ≤ 10⁻⁶ | 0.047, 6 · 10⁻¹¹ | 0.053, 7 · 10⁻¹¹ | 0.046, 7 · 10⁻¹² |
| continental area, relative error | ≤ 10⁻⁵ | 0, 1.6 · 10⁻⁶ | 0, 1.9 · 10⁻⁶ | 0, 1.2 · 10⁻⁷ |
| mean height of the world, error [m] | ≤ 0.01 | < 10⁻⁶, < 10⁻⁶ | same | same |

| printed | seed 1 | seed 2 | seed 3 |
|---|---|---|---|
| heights at T42 against today, finished maps: rms; largest [m] (lat, lon) | 365; +2649 (−63, 328) | 361; −2850 (−25, 242) | 388; +3094 (−19, 186) |
| the same over today's land: rms; largest [m] | 424; +2649 | 371; −2850 | 414; +3080 |
| ground (max(height, 0)) at T42 over land: rms; largest [m] | 259; −1483 | 213; −1873 | 266; −1917 |
| land share: tiles, today, new | 0.277, 0.286, 0.278 | 0.319, 0.328, 0.315 | 0.308, 0.319, 0.307 |
| T42 cells (of 8192) that change between mostly land and mostly sea (share of the globe) | 315 (3.8 %) | 272 (3.4 %) | 340 (3.4 %) |
| means over 470 km against the tiles: rms; largest [m]; today's rms | 353; +2775; 98 | 356; +2810; 97 | 371; +3627; 100 |
| highest 1 % [m]: tiles, today, new | 4607, 4882, 4477 | 3873, 3971, 3390 | 5061, 5125, 5163 |
| the base before the totals: highest 1 % [m]; false relief | 4237; 0 | 3188; 0 | 4968; 0 |
| factors on land heights and sea depths after a; after b; after c | 1.071, 1.010; 0.995, 0.999; 1.001, 1.000 | 1.071, 1.006; 0.994, 0.999; 1.000, 1.000 | 1.056, 1.007; 0.996, 0.999; 1.000, 1.000 |
| largest lift of a height by the factor in a [m]; largest move of a 470 km mean by those in b [m] | 400; 31 | 411; 29 | 306; 23 |
| level of the continental share | 0.530 | 0.460 | 0.475 |
| one-tile lakes; islands of the history, still there | 13 of 19; 16 of 20 | 3 of 5; 20 of 28 | 7 of 8; 16 of 24 |
| one-pixel islands / all land pieces: today, new | 168 / 423, 154 / 423 | 237 / 557, 216 / 547 | 207 / 510, 182 / 520 |
| torn tiles (share of the globe in detached pieces); without a pixel | 2690 (1.15 %); 0 | 2515 (1.07 %); 0 | 2568 (1.08 %); 0 |
| shift: rms, largest [tiles]; steepness | 0.35, 1.04; 0.88 | 0.35, 0.94; 0.80 | 0.35, 0.93; 0.82 |

The tiles' sums over the pixels are within 0.013 % of those with the exact tile areas (volumes and continental area). Earth's tile means through the new steps against ETOPO (record): rms 402 m, median 170 m, 95 % 846 m, largest 3361 m; 420 of 10 242 tiles change sides of sea level; land 0.2865 in ETOPO, 0.2807 new.

**Causes.**
- *False relief* is wholly the land factor. The base before it has none on any seed; no sea bed is counted, only heights above the range. The blend between a land tile and a deep sea tile crosses sea level nearer to the land, so the base has 1.2 to 1.6 % less land than the tiles and its land is 4 to 5.5 % lower on average;
  one factor of 1.056 to 1.071 on all land makes up for it, and lifts high plateaus by up to 300 to 410 m. The exact totals and the row of false relief pull against each other here.
- *Highest 1 %:* without the area means nothing brings the ranges' height back but that factor. Against the tiles' own value seed 1 lies 130 m lower, seed 2 483 m lower, seed 3 103 m higher.
- *Own outlines on land* are worse than in round one (1.04, 1.04, 1.09). Not traced.

**Against rounds one and two.** Tile lines as faint as in round one (0.99 to 1.05); no false step in the open sea; false relief 0.7 to 1.3 % against 5.5 to 6.2 % and 2.4 to 2.5 %. The price is the one 418 foretold: heights at T42 differ from today's by 361 to 388 m rms (estimate there 365 to 389), about twice round one.

**Figures**, all looked at. `docs/figures/P10/g2/tiles_round3_seed1.jpg`, `_seed2`, `_seed3` (three fixed places; today, new, Earth): the hexagon outlines are gone at all nine places; coasts and fronts look natural, islands irregular instead of round discs. Faults: some coasts are frayed into short teeth (seed 2, places 1 and 3);
the great range of seed 3 has saw-toothed flanks; island arcs are thinner and more broken than today (seed 3, place 3); the texture's even dimples on the plains stay, far from Earth's smooth ones, and are stronger than in round one.
`tiles_round3_worst_seed1.jpg`, `_seed2`, `_seed3` (where T42 differs most): each time a coast beside high ground has moved, nothing looks false. Seed 1: a bay in a high coast becomes high land. Seed 2: the land bridge with a white summit between two seas becomes a strait with small remains. Seed 3: a bay behind a coastal strip becomes land.
`tiles_round3_side_by_side.jpg` (first place of each seed; today, round one, round three, Earth): round three has round one's outlines without the straight step on the left of seed 3, and rougher plains.

### Decided (owner, 30 Dec 2026, 22:41): round three is the way `world generate --fine` is made
*(Replaced on 31 December: 8i with 8j, see 8j, "Decided". This form stays as `--fine-form centres`.)*
**Recorded as NOT PASSED.** No limit is moved, there is no fourth round. The misses, all of them: own outlines on land (1.103, 1.21, 1.25; limit 1.10), spectrum at d on land on seeds 2 and 3 (+0.096, +0.098; limit 0.08), land slope at 90 % on seed 2 (0.879 of today's; limit 0.9), highest 1 % on seeds 1 and 2 (−405, −581 m; limit −300), false relief on all seeds (1.28, 0.72, 1.09 % of the globe; limit 0.5).
`--fine` itself stays off by default, and so do the finer coasts (`--coasts`, which works on the older form only). The older form stays as `--fine-form cells`; `world.json` names the form (`fine.form`), and a fine world without that entry was made before and has the older one. `world remap` keeps the older form unless `--centres` is given.
Next: the coast specks, then the plains. The lift of the land by 6 to 7 % is decided with the sea level (step d).

**From Cortial et al. (2019), Procedural Tectonic Planets, Comput. Graph. Forum 38(2), doi:10.1111/cgf.13614 (method only).** (1) They have no such tiles because the crust is sampled by up to 500 000 points (about
35 km) and read between the points with barycentric weights: positive weights that sum to one, as item 1 here. (2) Outlines of plates and rifts are made irregular by adding noise to the *distance*
that decides which centre owns a point; that is another way to do item 2. (3) Texture is chosen by what made the land: young ranges, plateaus and old ranges each have their own, turned along the stored fold direction;
sea floor gets oriented noise along the ridge direction, strong where the floor is young. Our history stores belt age and crust age, but no fold direction.

## 8g. Coast specks and teeth (piece a, after round three): text for the checkpoint, nothing built (2026-12-30)
In every table: measured on saved maps; "today" is the finished map of round three (`generate --fine`). No map in the proposed form has been made or estimated.

**What is counted** (`tools/g2_coast_specks.py`; pixels join over sides and corners, land and sea alike). *Core land* is farther than 40 km from any sea. Land is *wide* within 50 km of core land of its own piece; the rest is *thin* (narrower than about 80 km). The same for the sea.
- *Islet:* a piece of land without core, at most 300 km from wide land. *Pond:* the same for the sea. These are the **specks**.
- *Tooth:* thin land that touches wide land. *Notch:* thin sea that touches wide sea. These are the **frayed teeth** seen on seed 2; a tooth of a single pixel (28 km) counts. *Made exact after the second review; the count itself is unchanged:* the measure is in kilometres, so towards north and south one pixel counts everywhere, towards east and west only up to 26° of latitude (a pixel is shorter there, 14 km at 60°). It is the same for Earth and for our worlds.
- *Rates* are per 1000 km of the *smooth coast* (the land mask averaged over 100 km), 60° S to 60° N. The map's own coast can't be the measure, it grows with the fault: its length over that of the smooth coast is the *winding*.
- Made shapes with known counts are in the tool (`--shapes`): boxes, a disc, twenty teeth, a comb, an islet, a pond, a notch, a slanting inlet; all as wanted. A first form of the count was reviewed and changed before this text: it missed teeth of one pixel and cut slanting inlets into ponds.

| per 1000 km (number) | Earth (ETOPO, 0.25°) | seed 1: base, today | seed 2: base, today | seed 3: base, today | the older form, seeds 1 / 2 / 3 |
|---|---|---|---|---|---|
| islets | 0.450 (89) | 0.150, 0.721 (162) | 0.108, 0.994 (207) | 0.220, 0.996 (204) | 0.49 / 0.84 / 0.81 |
| teeth | 1.905 (377) | 2.11, 3.16 (710) | 2.23, 4.31 (898) | 2.32, 3.59 (734) | 1.65 / 3.04 / 2.17 |
| ponds | 0.202 (40) | 0.137, 0.280 (63) | 0.118, 0.668 (139) | 0.108, 0.347 (71) | 0.13 / 0.71 / 0.25 |
| notches | 1.885 (373) | 2.03, 3.25 (730) | 1.88, 4.21 (877) | 2.14, 3.55 (727) | 1.92 / 3.05 / 2.20 |
| winding | 1.773 | 1.75, 2.18 | 1.74, 2.74 | 1.78, 2.39 | 1.80 / 2.49 / 2.02 |

With 60 or 120 km in place of 80 today's maps still lie above Earth on every count on every seed.
*Earth's own scatter:* the four boxes of 60° of longitude with 30 000 km of coast or more give islets 0.23 to 0.82, teeth 1.36 to 2.86, ponds 0.13 to 0.26, notches 1.49 to 2.58, winding 1.50 to 2.31.
*At the fixed places of seed 2 where the teeth were seen* (1 and 3): teeth 39 and 71 in the base, 63 and 115 today; notches 41 and 60, 71 and 112.

**Cause.** The base alone has 1.1 to 1.2 times Earth's teeth, about its notches, and a quarter to a half of its islets. The **texture** makes the rest; the erosion takes away some ponds and changes little else. (The shift's folds, question 202, belong to `--coasts` and play no part here.)
Why the texture is too strong at sea level: its size comes from a table by height in steps of 500 m, "relief inside the cells", in which the steps between continent and deep sea and between plain and range are mixed in. The base now draws those steps itself. Measured on Earth, continental crust, ETOPO minus the raster of the cell means, only in cells that differ from all their neighbours, and these among each other, by less than 500 m (`--amplitude`):

| height of the raster [m] | −500 to −200 | −200 to −100 | −100 to −50 | −50 to 0 | 0 to 50 | 50 to 100 | 100 to 200 | 200 to 300 | 300 to 500 |
|---|---|---|---|---|---|---|---|---|---|
| Earth, all [m rms] | 347 | 226 | 164 | 187 | 165 | 139 | 143 | 163 | 174 |
| Earth, away from steps [m rms] | 75 | 90 | 56 | 53 | 61 | 59 | 64 | 77 | 88 |
| the texture there [m rms] | 242 | 215 | 203 | 192 | 182 | 173 | 159 | 147 | 170 |

So at sea level the texture is two and a half to three and a half times too strong. (The 500 m are the step of the old table, a choice. With another way of leaving the steps out, tried first, Earth's row was 67 to 116 m between −200 and +200 m.)

**Form (one, no variants).** Between −200 and +200 m of the base the texture's size is Earth's, away from steps: the row in the middle of the table, linear between the middles of its steps, for both kinds of crust (for oceanic crust an assumption: it has too little quiet ground at sea level to measure).
From ±200 to ±500 m it goes over linearly to the size used today; beyond ±500 m nothing changes. The two texture factors are then fitted once more on Earth by the old rule and logged; they do not apply to the measured part. Shift, noise, blend and totals stay as they are. Nothing is removed from a finished map: no filter, no deleting of small pieces.
The amplitude is measured with a reviewed tool, on Earth only. The counts of this section are **not** used to fit anything.
*Known limits of it:* the plains get smoother only within ±500 m of sea level; the rest belongs to the next piece. The 6 to 7 % lift is not touched.

**Limits, proposed, each tried on today's maps** (1.25 × Earth is the number of the plan of 29 December, `world-side-line.md`, section 4):

| row, seeds 1 to 3 (the limits decide with the digits given here) | limit | today, seed 1 / 2 / 3 |
|---|---|---|
| islets per 1000 km | ≤ 0.562 (1.25 × Earth) | 0.721 / 0.994 / 0.996: missed on all |
| teeth | ≤ 2.382 | 3.160 / 4.314 / 3.585: missed on all |
| ponds | ≤ 0.253 | 0.280 / 0.668 / 0.347: missed on all |
| notches | ≤ 2.356 | 3.249 / 4.213 / 3.551: missed on all |
| winding | 1.418 to 2.216 (0.8 to 1.25 × Earth) | 2.182 met / 2.739 / 2.387 missed |
| teeth and notches, against a coast made too smooth | ≥ 0.953 and ≥ 0.943 (half of Earth's) | met on all |
| the rows of round three | a row met today stays met; a missed one gets no worse by more than 2 % of its value | – |

- *No lower limit for islets and ponds:* the base has only 0.11 to 0.22 islets, because the plate history has few islands; texture must not make them up. Printed.
- *Printed:* the four counts on Earth's own map in the new form (today 1.73, 6.28, 1.76, 6.21 against 0.45, 1.91, 0.20, 1.89: far worse than on the seeds, because Earth has much low flat ground), one-pixel pieces, far pieces, T42 heights against today, land share.
- *Can the limits be met?* The rows of this section are all met by the base alone, so they don't ask for the impossible. That they can be met **together** with the slope rows of round three is not shown: the base alone fails those (90 % land slope 0.82, 0.71 and 0.77 of the older form's; median 0.0005 to 0.0010, Earth 0.0022).
- **Three risks known beforehand.** (1) *Teeth:* the base alone stands at 2.32 on seed 3 against 2.382, so very little texture is allowed at that coast. (2) *Land slope at 90 %* stands at 0.909 (seed 1) and 0.900 (seed 3) of the older form's, limit 0.9: smoother low ground can push both below. Either would be a miss and is recorded as one; no limit moves.
  (3) Earth's flat coasts are even smoother than their rms says (median size 11 to 35 m against 53 to 90 m rms): most of the ground is flat and a little of it rough.
  Evenly spread texture of the right rms may still make too many specks on very flat ground. The cure for that is the next piece (roughness by region), not a second round here.

**Once:** one form, one fit on Earth, seeds 1 to 3 once with a frozen program, pictures at the nine fixed places and one close-up of a coast per seed at the place with the most specks today. If it misses, it is recorded and the owner sees the pictures. **Price:** about 1 h of work **[e]**, under 15 minutes of computing at 2 threads.

### Coast specks, measured (seeds 1 to 3, one round; 2026-12-30)
**Not passed.** Seeds 1, 2, 3 miss three, five and four rows. Every one is the texture's miss: **the base alone meets every row on every seed.** Frozen program `toyclim11` (sha256 5de2bfbb…) and count tool (3efecbe3…); its twelve made shapes came out as wanted with the frozen version (the eleven, and an islet across 0° E added after the second review).
That review found: teeth of one pixel towards east and west count only up to 26° of latitude (words above made exact, count unchanged); pieces lying across 0° E could be lost (mended; none was, Earth's and today's numbers and so the limits are the same to the last digit); the close-ups were chosen by all four counts (now by specks, as written).
Texture factors, fitted once on Earth: 0.970 and 1.162, settled (check 0.999 and 0.975).

| per 1000 km (number) | limit | seed 1: base; today → new | seed 2: base; today → new | seed 3: base; today → new |
|---|---|---|---|---|
| islets | ≤ 0.562 | 0.150; 0.721 → **0.822 missed** (186) | 0.108; 0.994 → **0.993 missed** (204) | 0.220; 0.996 → **1.088 missed** (223) |
| teeth | ≤ 2.382 | 2.111; 3.160 → **2.854 missed** (646) | 2.228; 4.314 → **3.349 missed** (688) | 2.322; 3.585 → **3.361 missed** (689) |
| ponds | ≤ 0.253 | 0.137; 0.280 → 0.199 met (45) | 0.118; 0.668 → **0.389 missed** (80) | 0.108; 0.347 → 0.239 met (49) |
| notches | ≤ 2.356 | 2.034; 3.249 → **3.141 missed** (711) | 1.885; 4.213 → **3.568 missed** (733) | 2.141; 3.551 → **3.512 missed** (720) |
| winding | 1.418 to 2.216 | 1.748; 2.182 → 2.109 met | 1.739; 2.739 → **2.415 missed** | 1.776; 2.387 → **2.278 missed** |
| teeth and notches, lower limits | ≥ 0.953, ≥ 0.943 | met | met | met |
| rows of round three | none worse | met | met | met |

*Rows of round three against today:* all rows met stay met; own outlines on land of seed 1 go from 1.103 (missed) to 1.099 (met). No missed row gets worse by more than 0.8 % (own outlines on seed 3, 1.254 to 1.264).
*Land slope:* 90 % is 0.0223, 0.0160, 0.0184 (today 0.0220, 0.0158, 0.0182), 50 % is 0.0079, 0.0059, 0.0066 (0.0075, 0.0058, 0.0063). The feared conflict did not show: the slopes got slightly steeper, because the fit made the texture above 500 m 6 % stronger. But the coast limits are not met here, so it is still not shown that both can be had together.

| printed | seed 1 | seed 2 | seed 3 |
|---|---|---|---|
| one-pixel islets; teeth; ponds; notches | 77; 283; 17; 315 | 77; 317; 40; 323 | 84; 288; 22; 310 |
| far islets; far ponds: today → new | 47 → 51; 16 → 6 | 83 → 86; 57 → 45 | 41 → 49; 23 → 17 |
| heights at T42 against today: rms; largest [m] | 3; 26 | 4; 25 | 4; 25 |
| land share: today, new | 0.278, 0.277 | 0.315, 0.316 | 0.307, 0.307 |
| T42 cells that change side | 23 | 33 | 34 |

*Earth's own map in the new form against ETOPO:* islets 1.77 (0.45), teeth 4.37 (1.91; before 6.28), ponds 0.77 (0.20; before 1.76), notches 4.63 (1.89; before 6.21), winding 2.81 (1.77; before 3.59).

**Cause of what is left.** The form does its work where it applies: the area that the texture moves across sea level falls from 0.95, 1.39, 1.08 % of the globe to 0.59, 0.81, 0.69 %, and on low flat ground the clutter goes. But most islets do not come from there.
Of all islets, near and far, 59, 70 and 65 % (139, 205, 176) stand on a base **deeper than 500 m**, where the texture is unchanged by the form; today they were 104, 168, 138. There the table gives continental crust 560 to 880 m rms, for the same reason as at sea level: the steps between continent and deep sea are in it. Tops of such texture come out of the water.
That they grew fits with the higher land factor (0.912 to 0.970); not tested by itself. The text of the checkpoint had looked at the texture only between −500 and +500 m and did not foresee this.

**Figures**, all looked at. `docs/figures/P10/g2/specks_closeup_seed1.jpg`, `_seed2`, `_seed3` (20° × 30° where today has the most specks; today, new): seed 1 hardly changes (30 specks, 32), the small islands on the greenish slopes stay; seed 2, a low plain sprinkled with ponds and islands, becomes a smooth plain with a few lakes (64 to 34); seed 3, a frayed flat coast becomes one calm line (30 to 11).
`specks_closeup_seed2_teeth.jpg` (the west coast with the teeth): almost as before (21 teeth and notches, 20); these come from the base's own ragged step. `specks_seed1.jpg`, `_seed2`, `_seed3` (the nine fixed places; today, new, Earth): at this scale hardly a difference; the dimples on the plains stay.

**State:** `--near-sea` stays a trial key of `world remap`, off; `generate --fine` is unchanged. No second round.

## 8h. The plains (after the coast specks): text for the checkpoint, nothing built (2026-12-31)
"Base": the round-three map before texture. "Today": the finished map (`generate --fine`). All numbers measured on saved maps with `tools/g2_plains.py`, unless marked **[e]** estimated or **[g]** guessed. No map in the proposed form exists.

**What is counted.** *Place:* 12 000 points spread evenly over the globe and tied to no tile, those between 60° S and 60° N. *Roughness* of a place: rms of the heights within 120 km about their best plane. *Land place:* no sea within 120 km; *sea place:* no land.
- *Even:* the roughness of 90 % of the places over that of 10 %. Small means the same bumps everywhere.
- *Patchy:* the mean of |ln(roughness here / there)| for places 230 to 270 km apart.
- *Flat share:* the share of land with a slope below 1 in 1000.
- Checked on made maps (`--shapes`, twelve checks: even bumps, a tilt, two halves, patches, sparse bumps). The tool was reviewed (medium): no finding touched the counts; nine on the estimate and the options, all mended; the mends were not reviewed again.

| | Earth | base, seeds 1 / 2 / 3 | today, seeds 1 / 2 / 3 |
|---|---|---|---|
| land: roughness of 10 % [m] | 18.3 | 5.3 / 4.7 / 3.3 | 143 / 103 / 123 |
| land: 50 % [m] | 66 | 27 / 15 / 15 | 206 / 167 / 178 |
| land: 90 % [m] | 300 | 322 / 198 / 264 | 375 / 287 / 331 |
| land: even | 16.4 | 60 / 42 / 81 | 2.6 / 2.8 / 2.7 |
| land: patchy | 0.599 | 0.94 / 0.79 / 0.85 | 0.30 / 0.26 / 0.29 |
| sea: roughness of 10 %, 50 %, 90 % [m] | 28, 134, 509 | 6, 33, 411 / 2, 61, 573 / 2, 47, 553 | 180, 260, 483 / 182, 267, 575 / 191, 305, 565 |
| sea: even | 18.0 | 71 / 257 / 364 | 2.7 / 3.2 / 3.0 |
| sea: patchy | 0.767 | 0.85 / 1.06 / 1.00 | 0.28 / 0.33 / 0.30 |
| flat share of land | 0.278 | 0.51 / 0.63 / 0.64 | 0.014 / 0.024 / 0.019 |

*Earth's own scatter* (three thirds of longitude): land even 11 to 22, patchy 0.55 to 0.69, roughness of 10 % 15 to 21 m; sea 10 to 22, 0.75 to 0.80, 24 to 43 m.

**What is wrong.** The rough tenth of our land is about right; the calm places are 6 to 8 times too rough. The base has calm and rough regions, more strongly than Earth. **The texture covers them all with the same bumps.** The picture shows it: `docs/figures/P10/g2/plains_roughness.jpg` (roughness on Earth, on the base and today, seed 1; looked at: today is one green plane with only coasts and ranges standing out).
*A correction to 8g:* "most ground is flat and a little of it rough" holds between places, hardly within one. Inside a circle of 120 km the median distance from the plane is 0.680 of the rms on Earth's land; even bumps give 0.687 in the made map (sea 0.629). So patches are needed at 200 km and more, not inside a tile.

**What decides where Earth is rough.** Share of the variance of the logarithm of the roughness that a property explains, away from the borders between the crusts:

| property | continental crust, 2326 places | oceanic crust, 5472 places |
|---|---|---|
| **regional relief** (below) | **0.58** | **0.36** |
| height | 0.39 (with the relief 0.66) | 0.02 (0.37) |
| distance to a tile above 1500 m, "a range" | 0.32 (0.61) | 0.01 (0.37) |
| age of the ocean floor (Müller et al. 2008) | – | 0.05 (0.37) |

*Regional relief* of a tile: rms of the height differences to its neighbours **of the same crust**. The step between continent and deep sea, which the base draws itself, is thereby left out by a plate property and not by a threshold in metres. That also replaces the 500 m criterion of 8g, which left no quiet ground between −500 and −2000 m.
It needs only heights and crust, so it works on any planet. Age and distance to a range add next to nothing and are not used. The time since the last mountain building, which our worlds know, could not be tested: Earth's data here have no such map.

**Sources.**
- Gagnon, Lovejoy & Schertzer (2006), doi:10.5194/npg-13-541-2006, read: Earth's relief is patchy on all scales (multifractal), and their evenly spread random models (fBm, fLm) are not compatible with it. Sparseness C₁ 0.13 on continents, 0.15 in oceans, 0.12 at margins, α about 1.8 (2 would be log-normal). It supports drawing roughness as a random factor, near log-normal, and with similar spread on both crusts. Their constants are not used; ours are measured on the same map and scale as the texture.
- Landais, Schmidt & Lovejoy (arXiv:1805.11249, abstract read): rough and smooth ground side by side is found on Earth, Mars, Mercury and the Moon, at scales above about 10 km. So patches are not a peculiarity of the Earth; how strong they are elsewhere is not taken from there.
- Goff (2010), doi:10.1029/2010JB007867, and Goff & Arbic (2010): the height of abyssal hills falls with spreading rate and under sediment. **Only abstracts and search extracts seen, not the papers.** Not used: such hills are a few km wide, below our 28 km pixels, and age explains only 0.05 here.
- No published law was found that gives roughness at 30 to 240 km from regional relief. The law below is our own measurement on Earth.

**Form (one, no variants).** At every place Earth's roughness for this regional relief is wanted, and the texture supplies **only what the base lacks**:
1. Wanted roughness R = a · (relief / 300 m)^b · e^(s·n), per crust. Fitted on Earth: continental a = 66.8 m, b = 0.975, s = 0.910; oceanic a = 74.7 m, b = 0.966, s = 1.138. The misfit is 13 and 17 % over eight classes of relief.
2. n is random, smooth, with a spread of 1 and cut at ±2, drawn from the world's seed; places 230 to 300 km apart are alike by about a third, as measured on Earth (0.32 and 0.36). This makes the patches.
3. Texture rms = √(R² − B²) / 0.63, zero where the base's own roughness B is already larger; 0.63 is the share of the texture's rms that a circle of 120 km sees. The texture's shape (spectrum) stays as today; the table by height, both texture factors and `--near-sea` drop out of this form.
4. It holds for land and sea at all heights, with no special rule at sea level. Shift, noise, blend, totals and erosion stay.
5. After building, a, b, s and 0.63 are checked **once** on Earth's own map and logged in `docs/tuning.md`.

*Only choices, not measured:* the circle of 120 km; four nearest tiles; the power law; the cut at ±2; relief kept to 60 to 1469 m and R to at most 878 m (the upper ends are Earth's 98 % and 99 %; our ranges reach reliefs of 3500 m, where Earth has no data); the same law at the borders between the crusts, where Earth can't tell texture from a misplaced step.

**Limits, proposed.** The digits given decide. Tried on today's maps and on the base alone:

| row, each seed | limit | today, seeds 1 / 2 / 3 | base alone | expected **[e]** |
|---|---|---|---|---|
| calm land: roughness of 10 % [m] | 9.16 to 36.6 (½ to 2 × Earth) | 143 / 103 / 123 missed | 5.3 / 4.7 / 3.3 missed | 11.6 / 9.6 / 9.4, close |
| calm sea: the same [m] | 14.14 to 56.6 | 180 / 182 / 191 missed | 5.8 / 2.2 / 1.5 missed | 14.7 / 16.1 / **13.6**, close |
| land and sea: even | ≥ 8.19 and ≥ 8.99 (½ Earth) | all missed | met | met |
| land and sea: patchy | ≥ 0.449 and ≥ 0.575 (¾ Earth) | all missed | met | met |
| flat share of land | 0.139 to 0.556 (½ to 2 × Earth) | 0.014 / 0.024 / 0.019 missed | 0.508 met / 0.634 / 0.637 missed | 0.34 / 0.47 / 0.47 |
| coasts: the five rows of 8g and the lower limits | unchanged | 4 or 5 of 5 missed | met | not known, see below |
| land slope 50 % (owner's rule) | ≥ 0.00219, no further from Earth than the older form | met | 0.0010 / 0.0005 / 0.0005 missed | 0.0024 / **0.0011 / 0.0012 missed** |
| land slope 90 % | ≥ 0.9 × the older form: 0.0217 / 0.0161 / 0.0182 | met / missed / met | 0.0198 / 0.0128 / 0.0156 missed | 0.0256 / 0.0175 / 0.0206 |
| the other rows of round three | a met row stays met, a missed one no worse by more than 2 % | – | own outlines and spectrum worse, see below | at risk |

- The lower limit of the flat share is the plan's of 29 December; the other factors are my choice **[g]**. "Even" and "patchy" have no upper limit: too strong a contrast comes from the plate history, and the rows for calm ground and the flat share catch a map that is too smooth.
- *How far the estimate can be trusted:* made with independent random numbers at places and pixels, without erosion, eight draws. On Earth it gives a flat share of 0.333 (true 0.278), slopes of 0.0019 and 0.0117 (0.0022, 0.0126), and a roughness of 10 % of 17.4 m on land (18.3) and 35 m at sea (28.3). So it can be off by a fifth to a quarter. I saw these estimates before proposing the limits.
- *Printed:* all quantiles, "calm inside", the same counts and coasts on Earth's own map, T42 heights against today, land share.

**Rows that may fight each other.**
1. **Typical land slope against plains (expected miss on seeds 2 and 3).** Real plains lower the median slope to about 0.0012, below the owner's floor of 0.0022. Half of the land tiles of these seeds differ from their neighbours by less than 95 and 126 m (all neighbours, any crust), Earth's by less than 252 m: the plate history makes land that flat. Only bumps that Earth doesn't have there would lift the slope.
2. **Outlines of the tiles against less texture.** The base alone has more of its own outlines on land (1.18 / 1.32 / 1.36; today 1.10 / 1.21 / 1.25, limit 1.10) and more spectrum at the tile's width on seeds 2 and 3 (+0.118 and +0.144; today +0.096 and +0.098, limit 0.08). Today's texture hides part of it. These missed rows may get worse by more than 2 %.
3. **Coasts against patches.** The texture is estimated to move 0.55 / 0.61 / 0.53 % of the globe across sea level (today 0.99 / 1.47 / 1.13 % estimated the same way, 0.77 / 1.29 / 0.93 % counted). That halves the cause of the specks, but islets must fall by 22 to 44 %, and teeth on seed 3 may exceed the base's by only 2.6 %. Patches concentrate the rest in few places. Met or not: open.
4. **Calm sea against the base:** the base's sea floor is so smooth that the calmest tenth stays near the lower limit.

**Expected result [e].** Calm plains and rough regions side by side, on land and at sea; a third to a half of the land flatter than 1 in 1000 (Earth 28 %, today 1 to 2 %); fewer specks. **As the rules stand, I expect "not passed" on seeds 2 and 3**, at least by the median slope.
Not mended by this: too much flat land in the plate history itself, too high ranges, the 6 to 7 % lift, river plains (deposition).

**Once:** one form, one check of the law on Earth, seeds 1 to 3 once with a frozen program, pictures at the nine fixed places and the close-ups of 8g. The new form is a trial key of `world remap`, off; `generate --fine` stays as it is. A miss is recorded, no limit moves.
**Price [g]:** 1.5 to 2 h in all, at 2 threads, nice 19; of that about 20 minutes for the maps and counts and 20 for `scripts/check`. No single run above 5 minutes except `scripts/check`.

**Decided by the coordinator (31 December):** the round starts; no limit moves; outline and spectrum rows stay; the form is a trial key, off; one round.
- **Expected miss, written before any map was made:** land slope 50 % on seeds 2 and 3, about 0.0011 and 0.0012 against the owner's floor of 0.00219. If it comes, the part that is the base's is printed; that belongs to the plate rules. Close: calm sea on seed 3 (13.6 of at least 14.14).

**Fixed before any map was made** (`world remap --centres --plains`, `crates/toyclim-terrain/src/relief/plains.rs`):
- *Law and patches* as in "Form" above: a, b, s of both crusts, alike by a third, cut ±2, relief 60 to 1469 m, at most 878 m. They are not fitted again.
- *Two details of the code that the text left open.* (1) The tiles around a point are weighted by ((1.7 tiles − d) / d)² in place of "the four nearest by 1/d²": with four, the size would jump where the fourth changes, along lines between tiles. On Earth's places the logarithm of the relief changes by 0.05 rms and 0.001 in the mean, so the constants stay. (2) Relief and patches are looked up at the shifted position, like the base's heights and crust.
- *Check on Earth, one number.* Expected roughness of a place: the root mean square over its circle of the larger of R and B. Over the places away from the borders between the crusts where that is at least 1.5 times the base's own roughness, the median of (roughness after step b / expected) has to be within 5 % of 1. If it is not, the share 0.63 is corrected **once**, by that median, and the check is repeated; nothing else is changed. Logged in `docs/tuning.md`.
- *Result on Earth:* first 0.947, so 0.63 became 0.5965; then 0.992, settled. Earth's own map in the new form, finished, against ETOPO: flat share 0.294 (0.278), land slope 50 % 0.00213 (0.00219), 90 % 0.0121 (0.0126), roughness of 10 / 50 / 90 % on land 17 / 59 / 246 m (18 / 66 / 300), at sea 39 / 159 / 564 m (28 / 134 / 509), even 14.7 and 14.6 (16.4, 18.0), patchy 0.62 and 0.73 (0.60, 0.77).
- *One more risk, seen when the table of rows was tried on today's maps, before any seed was made:* the row "lowest 1 % of the heights" of round three is met today only through the texture; the base alone misses it on all three (−5984, −5862, −6154 m; limits −6136, −6019, −6632 m). Calmer deep sea can bring that miss back.
- *Earth's coasts in the new form, printed as a warning before the seeds:* islets 1.04, teeth 4.43, ponds 1.04, notches 4.57, winding 2.83; better than today's form on Earth (1.73, 6.28, 1.76, 6.21, 3.59) but above every limit. The spectrum at the tile's width at sea rises to +0.151 there (today's form +0.092).
- *Review (medium) of the difference, before any seed was made:* five findings, all mended: two rows scored in the wrong direction when today misses them, the table did not check that the folders are the same world and form, the world's totals had no verdict, and another grid than 0.25° was not refused. The mends were not reviewed again.
- Then the program and the tools are frozen, and seeds 1 to 3 are made once.

### The plains, measured (seeds 1 to 3, one round; 2026-12-31)
**Not passed.** Seeds 1, 2, 3 miss three, five and seven rows (coast rows and median slope below; the rows of round three that today misses too and that are not worse are not counted). Every new row on plains is met on every seed. Program `toyclim12` (sha256 ac43129d…) and tools (`g2_plains.py` bf04f9b6…) frozen before the first seed.

| row | limit | seed 1: base; today → new | seed 2 | seed 3 |
|---|---|---|---|---|
| land: roughness of 10 % [m] | 9.16 to 36.64 | 5.335; 143 → 15.1 met | 4.706; 103 → 11.9 met | 3.254; 123 → 11.0 met |
| land: even | ≥ 8.188 | 60.4; 2.614 → 28.2 met | 42.0; 2.790 → 21.9 met | 81.0; 2.696 → 34.0 met |
| land: patchy | ≥ 0.4494 | 0.942; 0.297 → 0.724 met | 0.794; 0.262 → 0.685 met | 0.846; 0.290 → 0.788 met |
| sea: roughness of 10 % [m] | 14.14 to 56.57 | 5.779; 180 → 19.1 met | 2.235; 182 → 23.8 met | 1.519; 191 → 18.1 met |
| sea: even | ≥ 8.993 | 71.0; 2.682 → 32.6 met | 257; 3.165 → 30.6 met | 364; 2.953 → 40.2 met |
| sea: patchy | ≥ 0.5753 | 0.853; 0.276 → 0.821 met | 1.064; 0.332 → 0.910 met | 1.003; 0.296 → 0.902 met |
| flat share of land | 0.139 to 0.5562 | 0.508; 0.01368 → 0.264 met | 0.634; 0.02426 → 0.403 met | 0.637; 0.01945 → 0.405 met |
| islets | ≤ 0.562 | 0.150; 0.721 → 0.310 met | 0.108; 0.994 → 0.431 met | 0.220; 0.996 → 0.544 met |
| teeth | 0.953 to 2.382 | 2.111; 3.160 → 2.994 **missed** | 2.228; 4.314 → 3.228 **missed** | 2.322; 3.585 → 3.480 **missed** |
| ponds | ≤ 0.253 | 0.137; 0.280 → 0.628 **missed** | 0.118; 0.668 → 0.550 **missed** | 0.108; 0.347 → 0.544 **missed** |
| notches | 0.943 to 2.356 | 2.034; 3.249 → 2.902 **missed** | 1.885; 4.213 → 2.960 **missed** | 2.141; 3.551 → 3.344 **missed** |
| winding | 1.418 to 2.216 | 1.748; 2.182 → 2.200 met | 1.739; 2.739 → 2.278 **missed** | 1.776; 2.387 → 2.260 **missed** |
| land slope 50 % | ≥ 0.00219, no further from it than the older form | 0.00095; 0.00750 → 0.00336 met | 0.00053; 0.00577 → 0.00144 **missed** | 0.00050; 0.00633 → 0.00147 **missed** |
| land slope 90 % | ≥ 0.02173 / ≥ 0.01615 / ≥ 0.01821 | 0.01981; 0.02195 → 0.02620 met | 0.01280; 0.01577 → 0.01756 met | 0.01556; 0.01821 → 0.02172 met |
| steep on tile edges, all, land | ≤ 1.1 | 1.037; 1.045 → 1.027 met | 1.054; 1.044 → 1.009 met | 0.986; 0.995 → 0.974 met |
| steep on own outlines, interior, land | ≤ 1.1 | 1.180; 1.103 → 1.069 met | 1.319; 1.208 → 1.113 missed, not worse | 1.355; 1.254 → 1.198 missed, not worse |
| spectrum at d, land | within 0.08 | 0.02902; 0.031 → 0.046 met | 0.118; 0.096 → 0.092 missed, not worse | 0.144; 0.098 → 0.141 **missed, worse** |
| spectrum at d/2, land | within 0.08 | 0.01751; −0.035 → 0.01124 met | 0.063; −0.00975 → 0.035 met | 0.02851; −0.02631 → −0.01909 met |
| spectrum slope 56-470 km, land | ≥ 3.252 / ≥ 3.042 / ≥ 3.123 | 4.041; 3.759 → 3.733 met | 4.051; 3.525 → 3.605 met | 4.037; 3.591 → 3.630 met |
| steep on tile edges, all, sea | ≤ 1.1 | 1.040; 1.037 → 1.032 met | 1.037; 1.039 → 1.024 met | 1.052; 1.053 → 1.038 met |
| steep on own outlines, interior, sea | ≤ 1.1 | 0.656; 0.660 → 0.698 met | 0.669; 0.666 → 0.710 met | 0.530; 0.540 → 0.608 met |
| spectrum at d, sea | within 0.08 | 0.050; 0.053 → 0.063 met | 0.056; 0.053 → 0.072 met | 0.050; 0.049 → 0.064 met |
| spectrum at d/2, sea | within 0.08 | 0.02624; −0.01599 → 0.00527 met | 0.041; 0.00116 → 0.00455 met | 0.02504; −0.00947 → 0.00967 met |
| spectrum slope 56-470 km, sea | ≥ 3.085 / ≥ 3.162 / ≥ 3.058 | 4.044; 3.600 → 3.735 met | 4.094; 3.750 → 3.757 met | 4.059; 3.676 → 3.766 met |
| lowest 1 % [m] | ≤ -6136 / ≤ -6019 / ≤ -6632 | −5984; −6537 → −6154 met | −5862; −6388 → −6163 met | −6154; −7081 → −6371 **missed, was met** |
| highest 1 % [m] | ≥ 4582 / ≥ 3671 / ≥ 4825 | 4537; 4477 → 4425 missed, not worse | 3415; 3390 → 3417 missed, not worse | 5247; 5163 → 5188 met |
| false relief, share of the globe | ≤ 0.005 | 0.01277; 0.01277 → 0.01277 missed, not worse | 0.00716; 0.00716 → 0.00716 missed, not worse | 0.01093; 0.01093 → 0.01093 missed, not worse |
| land: roughness of 50 % [m] | printed | 27.0; 206 → 77.3 | 15.0; 167 → 34.6 | 14.7; 178 → 35.2 |
| land: roughness of 90 % [m] | printed | 322; 375 → 427 | 198; 287 → 261 | 264; 331 → 374 |
| sea: roughness of 50 % [m] | printed | 33.2; 260 → 91.2 | 60.7; 266 → 150 | 47.2; 305 → 118 |
| sea: roughness of 90 % [m] | printed | 411; 483 → 622 | 573; 575 → 728 | 553; 565 → 730 |
| land share | printed | 0.273; 0.278 → 0.273 | 0.313; 0.315 → 0.313 | 0.303; 0.307 → 0.302 |
| one-pixel islands | printed | 28.0; 154 → 82.0 | 38.0; 216 → 108 | 33.0; 182 → 105 |

"Met" and "missed" judge the new map. The world's totals (water, land volume, continental area, mean height) are met on every seed. Heights at T42 against today: 54, 52, 59 m rms, largest 258, −254, −266 m.

**What it does.** Calm and rough regions stand side by side, on land and at sea; 26 / 40 / 41 % of the land is flatter than 1 in 1000 (Earth 28 %, today 1 to 2 %). Islets fall below the limit on all seeds (0.31 / 0.43 / 0.54; today 0.72 / 0.99 / 1.00). The tiles' own outlines show less than today on every seed. The 90 % land slope is met on all three.

**The expected miss came: median land slope on seeds 2 and 3** (0.00144 and 0.00147, floor 0.00219).
How much is the base's: with the same law, Earth's own map reaches 0.00213 from a base of 0.00097; these seeds start from 0.00053 and 0.00050. So of the gap of 0.00075 and 0.00072, 0.00069 and 0.00066 (92 %) come from the flatter plate history and 0.00006 (8 %) from the form. (An attribution by comparison, not a run.) That part belongs to the plate rules.

**The other misses and their causes.**
- *Ponds rise on seeds 1 and 3* (0.28 to 0.63, 0.35 to 0.54; seed 2 falls, 0.67 to 0.55). Only 11 to 14 % are in the base. They lie where the base is 575 / 385 / 460 m high (median) and the texture there has 860 / 550 / 780 m rms: holes of a rough patch that reach below the sea. On Earth rough ground of that height doesn't do that, since rivers cut no deeper than the sea (my reading, not tested). **The law knows the relief but not the height**; the text gave the height as the second best property (0.58 to 0.66 together with the relief).
- *Teeth, notches, winding:* better than today on every seed but for the winding of seed 1 (2.18 to 2.20, met); still 1.2 to 1.5 times the limit for teeth and notches. A half of them (50 to 57 %) stand in the base already; the rest comes from rough patches at coasts, where the texture reaches 1100 to 1300 m rms in the roughest tenth.
- *Seed 3, spectrum at the tile's width on land* +0.141 (today +0.098, base +0.144): foreseen as fight 2, the calm plains no longer hide the base's wave.
- *Seed 3, lowest 1 %* −6371 m (limit −6632, today −7081, base −6154): foreseen before the seeds; the older form's depths there were made by its texture.

**The estimate of the text** held within its fifth to a quarter for most rows, but not all: the flat share was given as 0.34 / 0.47 / 0.47 (now 0.26 / 0.40 / 0.41), the calmest tenth of the sea as 14.7 / 16.1 / 13.6 m (19 / 24 / 18), the median slope as 0.0024 / 0.0011 / 0.0012 (0.0034 / 0.0014 / 0.0015).

**Figures** (`docs/figures/P10/g2/`), all looked at.
- `plains_new_seed2.jpg`: the flattest place of seed 2 (25° S, 350° E: the window of 20° × 30° with the most flat land in its base) beside Earth's (5° S, 300° E, the Amazon), same scales; base, today, new, Earth. Today's plain is orange peel full of lakes; the new one is a plain with faint relief, close to Earth's in smoothness, with a dozen lakes at its low side that Earth's plain doesn't have, and without Earth's long valleys.
- `plains_seed1.jpg`, `_seed2`, `_seed3` (the nine fixed places; today, new, Earth): the even dimples are gone. Faults to be seen: rough patches look like clumps of pits and knobs, not like ranges with a direction; some stand alone in a plain; high plateaus are now too smooth beside Tibet.
- `plains_coast_seed3.jpg` (the coast of 8g with the most specks): on the flat right half one calm coast line in place of a frayed one; in the rough left half pits below sea level behind the coast (specks 30 to 24, teeth and notches 93 to 74).
- `plains_roughness_new.jpg` (roughness on Earth, base, today, new, seed 1): the new map looks like Earth's in kind; its rough regions are somewhat broader and rougher. In numbers: the roughest tenth of the sea starts at 622 / 728 / 730 m (Earth 509, today 483 / 575 / 565).

**Checks:** without `--plains` seed 2 is byte-identical to round three (all maps of the remap); with it, 1 and 2 threads give the same relief. 44 tests of the relief pass.

**State** (as of this round; part of `--fine` since the decision at the end of 8j's measurement): `--plains` is a trial key of `world remap`, off; `world generate --fine` is unchanged. No second round.

## 8i. Height in the law (question 430): text for the checkpoint, nothing built (2026-12-31)
"Today": `generate --fine`. "8h": the plains form as measured above. Measured on saved maps, unless marked **[e]** estimated or **[g]** guessed. No map of a seed exists in the proposed form. The new numbers come from trial scripts that were not reviewed and are not in the repository (the coast counts in them are the reviewed ones); in the round they move into `tools/g2_plains.py` and are reviewed before they serve.

**In one paragraph.** On Earth, ground that stands high compared with the relief around it is rougher than 8h makes it, and ground near sea level is calmer. And where rough ground does lie near the sea, its lows are held up: they rarely go below the water. The proposal adds both to the continental law. On the estimate it halves the ponds of 8h or better. **On seed 1 it is open whether that is enough to beat today, and that decides the piece.**

**1. What height is measured from.**
- *With a sea:* the world's own sea level. Height is the mean height of the base within 120 km, above or below that level, without its sign.
- *No threshold in metres.* The law uses only height / regional relief, both of the world itself. A pure number, the same for another sea level or a planet with higher mountains. (The limits of relief, 60 to 1469 m, and of roughness, 878 m, stay from 8h. They are Earth's, in metres, and not new.)
- *Without a sea* the named reference is **the place's own level: 2.30 × its regional relief below its mean height**, 2.30 being Earth's median ratio. The height factor is then exactly 1 and the second part (the lows) is off: there is no water to hold them up. In plain words: a dry world gets the law without height.
- *Tried and dropped as a stand-in:* the mean height of continental tiles that touch oceanic crust. It lies at −504 m on Earth and at +856 / +505 / +539 m on seeds 1 / 2 / 3, so it does not stand for a sea level.
- *Tried on Earth with the sea 150 m lower and higher,* same constants (after step b, before erosion), ponds per 1000 km: ETOPO 0.17 / 0.20 / 0.42 (−150, 0, +150 m); 8h 0.91 / 1.17 / 0.99; proposed 0.40 / 0.42 / 0.33. The gain holds at each level; the rise at +150 m is not followed.

**2. The form (one).** Continental crust only. On oceanic crust height explains 0.02 of the variance, so that law stays as in 8h.
1. *Size.* R = a · (relief / 300 m)^b · e^(s·n) · (H / 2.302)^c, H = |height| / relief, kept to 0.653 to 5.214 (Earth's 12.5 and 87.5 %). The last factor so runs from 0.50 to 1.57.
   Fitted on Earth (2326 places away from the borders between the crusts): **a = 72.7 m, b = 1.075, s = 0.858, c = 0.551.** Misfit over 19 classes of relief and height 0.21, with the law of 8h 0.30 (in the logarithm).
2. *Lows.* On land of the base, height h above the sea, a low of depth u·h in the texture becomes h · [1 − (1 − L·u)^(1/L)] deep while L·u < 1; beyond that it goes below the sea by (u − 1/L) · h. **L = 0.556:** a low must be 1.8 times as deep as the land is high before it is flooded; in 8h, once. Small lows and all highs stay as they are; there is no step at sea level.
   Measured on Earth: share of a circle of 120 km that lies under water, on land whose roughness is 0.2 to 1 times its mean height and whose tilt is less than its height: ETOPO 0.80 ± 0.10 %, 8h 2.03 %, the size factor alone 1.79 %, with L = 0.6 0.84 %, with L = 0.5 0.75 %. L is read off between the last two. ETOPO's heights lean the same way there (skewness +0.38 to +0.70; 8h about 0).
   That rivers cut no deeper than the sea is my reading of it, not tested.
3. Patches, share seen by the circle (0.5965), sea floor, shift, totals, erosion: as in 8h.

**Constants:** the five numbers (a, b, s, c, L), with 2.302 and the two ends of H, are fitted once, now, on Earth. They go into `docs/tuning.md` in the commit that puts them into the code, before any seed is made. After that they are never changed, on our seeds least of all. *One check on Earth:* the 5 % check of 8h is repeated and printed; if it fails, the round stops and I report; nothing is corrected.
*Not taken, so that it is known:* L near 0.3 would bring the ponds of Earth's map close to ETOPO's (0.27 against 0.20). But that would fit the row that judges the piece, so L comes from the flooded share instead.

**Earth's own map in this form** (after step b), per 1000 km: ETOPO; 8h → proposed: islets 0.45; 1.07 → 0.76. Teeth 1.91; 4.49 → 2.97. Ponds 0.20; 1.17 → 0.42. Notches 1.89; 4.54 → 2.80. Winding 1.77; 2.91 → 2.15. All better, and still above every limit but winding's. Flat share 31.2 → 31.5 % (27.8), median slope 0.00206 → 0.00199 (0.00219), 90 % 0.0124 → 0.0112 (0.0126: further away).

**3. Expected numbers [e], before the round.**

| row | limit | today, seeds 1 / 2 / 3 | 8h | expected |
|---|---|---|---|---|
| **ponds (decides)** | ≤ 0.253 | 0.280 / 0.668 / 0.347 | 0.628 / 0.550 / 0.544 | **0.30 / 0.24 / 0.27** (low end 0.25 / 0.20 / 0.21) |
| teeth | 0.953 to 2.382 | 3.160 / 4.314 / 3.585 | 2.994 / 3.228 / 3.480 | 2.5 / 2.7 / 2.8, missed |
| notches | 0.943 to 2.356 | 3.249 / 4.213 / 3.551 | 2.902 / 2.960 / 3.344 | 2.4 / 2.3 / 2.6, open / open / missed |
| islets | ≤ 0.562 | 0.721 / 0.994 / 0.996 | 0.310 / 0.431 / 0.544 | 0.26 / 0.34 / 0.44 |
| winding | 1.418 to 2.216 | 2.182 / 2.739 / 2.387 | 2.200 / 2.278 / 2.260 | about 2.0 on each |
| flat share of land | 0.139 to 0.556 | 0.014 / 0.024 / 0.019 | 0.264 / 0.403 / 0.405 | 0.22 / 0.35 / 0.34 |
| land: roughness of 10 % [m] | 9.16 to 36.6 | 143 / 103 / 123 | 15.1 / 11.9 / 11.0 | 20 / 14 / 14 |
| land slope 50 % | ≥ 0.00219 | 0.0075 / 0.0058 / 0.0063 | 0.0034 / 0.0014 / 0.0015 | 0.0039 / **0.0018 / 0.0019 missed** |
| land slope 90 % | ≥ 0.0217 / 0.0161 / 0.0182 | 0.0220 / 0.0158 / 0.0182 | 0.0262 / 0.0176 / 0.0217 | 0.025 / 0.017 / 0.020, seed 2 close |

- *How:* the chance that the texture carries a pixel of the saved base across sea level, in the new form over that in 8h, scales what 8h added to the base's count. On Earth this gives too large a gain: for ponds it leaves 0.21 of what 8h added, the map counted 0.31. So the expected column is multiplied up by Earth's ratio; the low end is without that. The error may still be a quarter, as in 8h.
- **The deciding row on seed 1 is a toss-up:** 0.25 to 0.30 against today's 0.280. Seeds 2 and 3 should beat today. By the rule, 0.281 on seed 1 alone means "has not done its job".
- *Which part does it:* with the size factor alone, 0.56 / 0.50 / 0.50 of the land's crossings of 8h stay; with the lows 0.23 / 0.19 / 0.24.
- **Expected verdict: not passed,** by teeth on all seeds and the median slope on seeds 2 and 3.
- *Plains rows met now must stay met.* On the estimate they do. Even and patchy were not estimated for the seeds; on Earth they move from 14.7 to 15.6 and from 0.65 to 0.63 (limits 8.19 and 0.449).
- *Not estimated:* spectrum, own outlines, highest and lowest 1 %. The lowest 1 % of seed 3 will most likely stay missed, as the sea floor's law doesn't change.

**4. What it is not meant to mend.**
- *Knobs and pits without direction.* They stay; the texture still has no valleys and no ranges.
- *High plateaus too smooth beside Tibet:* **no visible improvement is to be expected.** The factor does go up there, but only a little shows. On ground above 3000 m the wanted roughness of the calmest tenth goes from 124 / 235 / 25 m to 166 / 280 / 36 m, the median from 534 / 746 / 547 to 603 / 789 / 580 m. Earth has 184 and 293 m there, and Earth's own map in this form gets too rough (median 319 in 8h, 398 now). So a smooth plateau afterwards is no surprise, and a rougher one is no success of the piece.
- *Teeth and notches that stand in the base* (half of them), the flat land of the plate history, the 6 to 7 % lift, islets and the coast from the sea's side (the lows' rule works on land only).

**5. Rows, seeds, verdict.**
- Rows and limits of 8h unchanged. Judged are seeds 1, 2, 3. New rows met in 8h have to stay met.
- **Ponds decide:** if they are not below today (0.280 / 0.668 / 0.347) on all three seeds, the piece is recorded as not having done its job, whatever else it met.
- **New seeds: 401, 402, 403.** Searched for in the documents, tools and code of all work folders and in the 107 saved world and plate files found there: never used (saved worlds have seeds 0, 1, 2, 3, 7; tests go up to 320). Deleted runs can't be checked.
- From this round on every row is printed for them beside seeds 1 to 3, as information. They are made (base, today's form, new form) only after program and tools are frozen; until then nobody makes or looks at their maps. If a row is met on the old three and missed on two of the new three, the report says so in its first line.
- One form, one round, trial key, off. `generate --fine` and `--plains` without the new key stay byte-identical. Review (medium) before the first seed.

**Price [g]:** 1.5 to 2 h at 2 threads, nice 19: six seeds instead of three, and the three new worlds need their plate history first. No single run above 5 minutes is expected; if a plate history takes longer, I stop and report.

**For the coordinator:** (1) Is the reference for a dry world right as named, "no height there"? (2) Does the round start although the deciding row is a toss-up on seed 1?

**Decided by the coordinator (31 December):** approved as written. A dry world gets the law without height; that is a **known limit of the method**, and `relief/remap.json` says which form was used (`b_detail.plains.form`). The round starts although seed 1 is a toss-up; the pond rule stays; L stays at 0.556.

**Fixed before any seed was made** (`world remap --centres --plains --height`, `plains::HEIGHT`; program `toyclim13`, sha256 9e504416…, `tools/g2_plains.py` 12d9025f…):
- *Constants* as above, logged in `docs/tuning.md`. The tool, reviewed, gives the same fit. It isn't sharp: other random numbers give 77.7 m, 1.050, 0.785 and 0.507.
- *A sea* is there when the base lies below 0 anywhere. The program can't know if a map without any such ground was measured from some other level.
- *The lows' rule* works on land of continental crust, as the headline of "The form" says; the trial had used it on all land.
- *Review (medium),* four findings. Three mended, not reviewed again: the largest roughness was applied before the height factor and not only after it as in the fit; the table took maps with trial constants; the page took maps of different worlds. One left as it is, because totals and means are "as in 8h": after the lows are held up, the means of the areas are put back, which presses some lows under the sea again.
- *Check on Earth* (5 %): 0.979, passed (continental 0.906, oceanic 1.007). Rough low land under water: 0.94 ± 0.10 % (ETOPO 0.80 ± 0.10, 8h 1.95), so the program holds the lows up a little less than the trial did. Nothing corrected.
- *Earth's own map, finished,* 8h → new (ETOPO): ponds 1.04 → 0.45 (0.20), teeth 4.43 → 3.12 (1.91), notches 4.57 → 2.84 (1.89), islets 1.04 → 0.73 (0.45), winding 2.83 → 2.16 (1.77); flat share 0.294 → 0.297 (0.278); land slope 50 % 0.00213 → 0.00207 (0.00219), 90 % 0.0121 → 0.0111 (0.0126); land roughness 10 / 50 / 90 % 17 / 68 / 270 m (18 / 66 / 300).
- **The expectation for ponds gets worse by this.** On Earth's finished map 0.39 of what 8h added stays, not 0.31. The same reckoning gives **0.34 / 0.27 / 0.30** on seeds 1 / 2 / 3: seed 1 is now more likely above today's 0.280 than below, seed 3 close to today's 0.347.
- *Page for the owner:* four windows per world, found by a rule on the base alone, Earth's by the same rule: the flattest land; the roughest coast with 35 to 65 % land; the highest land; sea floor of middle roughness.

### Height in the law, measured (seeds 1 to 3, one round; 401 to 403 as information; 2026-12-31)
**No row is met on the old three seeds and missed on two of the new three. Not passed, and the piece has not done its job:** the ponds are fewer than today on seeds 2 and 3 (0.668 → 0.214, 0.347 → 0.256), but more on seed 1 (0.280 → 0.333). The rule asked for all three. Against 8h they fall to about a half on every seed. Program and tool as frozen above.

| row | limit | seed 1: base; today → 8h → new | seed 2 | seed 3 |
|---|---|---|---|---|
| land: roughness of 10 % [m] | 9.16 to 36.64 | 5.335; 143 → 15.1 → 20.2 met | 4.706; 103 → 11.9 → 13.7 met | 3.254; 123 → 11.0 → 14.4 met |
| land: even | ≥ 8.188 | 60.4; 2.614 → 28.2 → 22.3 met | 42.0; 2.790 → 21.9 → 20.3 met | 81.0; 2.696 → 34.0 → 27.9 met |
| land: patchy | ≥ 0.4494 | 0.942; 0.297 → 0.724 → 0.697 met | 0.794; 0.262 → 0.685 → 0.677 met | 0.846; 0.290 → 0.788 → 0.756 met |
| sea: roughness of 10 % [m] | 14.14 to 56.57 | 5.779; 180 → 19.1 → 19.1 met | 2.235; 182 → 23.8 → 23.8 met | 1.519; 191 → 18.1 → 18.2 met |
| sea: even | ≥ 8.993 | 71.0; 2.682 → 32.6 → 32.6 met | 257; 3.165 → 30.6 → 30.5 met | 364; 2.953 → 40.2 → 40.2 met |
| sea: patchy | ≥ 0.5753 | 0.853; 0.276 → 0.821 → 0.821 met | 1.064; 0.332 → 0.910 → 0.910 met | 1.003; 0.296 → 0.902 → 0.904 met |
| flat share of land | 0.139 to 0.5562 | 0.508; 0.014 → 0.264 → 0.219 met | 0.634; 0.024 → 0.403 → 0.353 met | 0.637; 0.019 → 0.405 → 0.348 met |
| islets | ≤ 0.562 | 0.150; 0.721 → 0.310 → 0.285 met | 0.108; 0.994 → 0.431 → 0.343 met | 0.220; 0.996 → 0.544 → 0.497 met |
| teeth | 0.953 to 2.382 | 2.111; 3.160 → 2.994 → 2.471 **missed** | 2.228; 4.314 → 3.228 → 2.657 **missed** | 2.322; 3.585 → 3.480 → 2.769 **missed** |
| ponds | ≤ 0.253 | 0.137; 0.280 → 0.628 → 0.333 **missed** | 0.118; 0.668 → 0.550 → 0.214 met | 0.108; 0.347 → 0.544 → 0.256 **missed** |
| notches | 0.943 to 2.356 | 2.034; 3.249 → 2.902 → 2.423 **missed** | 1.885; 4.213 → 2.960 → 2.433 **missed** | 2.141; 3.551 → 3.344 → 2.719 **missed** |
| winding | 1.418 to 2.216 | 1.748; 2.182 → 2.200 → 1.965 met | 1.739; 2.739 → 2.278 → 1.991 met | 1.776; 2.387 → 2.260 → 2.001 met |
| land slope 50 % | ≥ 0.00219, no further from it than the older form | 0.00095; 0.00750 → 0.00336 → 0.00379 met | 0.00053; 0.00577 → 0.00144 → 0.00173 **missed** | 0.00050; 0.00633 → 0.00147 → 0.00177 **missed** |
| land slope 90 % | ≥ 0.02173 / 0.01615 / 0.01821 | 0.020; 0.022 → 0.026 → 0.025 met | 0.013; 0.016 → 0.018 → 0.017 met | 0.016; 0.018 → 0.022 → 0.021 met |
| steep on tile edges, all, land | ≤ 1.1 | 1.037; 1.045 → 1.027 → 1.022 met | 1.054; 1.044 → 1.009 → 1.015 met | 0.986; 0.995 → 0.974 → 0.962 met |
| steep on own outlines, interior, land | ≤ 1.1 | 1.180; 1.103 → 1.069 → 1.062 met | 1.319; 1.208 → 1.113 → 1.145 missed as today | 1.355; 1.254 → 1.198 → 1.211 missed as today |
| spectrum at d, land | within 0.08 | 0.029; 0.031 → 0.046 → 0.047 met | 0.118; 0.096 → 0.092 → 0.113 **missed**, worse | 0.144; 0.098 → 0.141 → 0.144 **missed**, worse |
| spectrum at d/2, land | within 0.08 | 0.018; -0.035 → 0.011 → 0.00476 met | 0.063; -0.00975 → 0.035 → 0.021 met | 0.029; -0.026 → -0.019 → -0.013 met |
| spectrum slope 56-470 km, land | ≥ 3.252 / 3.042 / 3.123 | 4.041; 3.759 → 3.733 → 3.750 met | 4.051; 3.525 → 3.605 → 3.613 met | 4.037; 3.591 → 3.630 → 3.682 met |
| steep on tile edges, all, sea | ≤ 1.1 | 1.040; 1.037 → 1.032 → 1.032 met | 1.037; 1.039 → 1.024 → 1.025 met | 1.052; 1.053 → 1.038 → 1.038 met |
| steep on own outlines, interior, sea | ≤ 1.1 | 0.656; 0.660 → 0.698 → 0.698 met | 0.669; 0.666 → 0.710 → 0.707 met | 0.530; 0.540 → 0.608 → 0.601 met |
| spectrum at d, sea | within 0.08 | 0.050; 0.053 → 0.063 → 0.064 met | 0.056; 0.053 → 0.072 → 0.071 met | 0.050; 0.049 → 0.064 → 0.064 met |
| spectrum at d/2, sea | within 0.08 | 0.026; -0.016 → 0.00527 → 0.00535 met | 0.041; 0.00116 → 0.00455 → 0.00389 met | 0.025; -0.00947 → 0.00967 → 0.00963 met |
| spectrum slope 56-470 km, sea | ≥ 3.085 / 3.162 / 3.058 | 4.044; 3.600 → 3.735 → 3.736 met | 4.094; 3.750 → 3.757 → 3.757 met | 4.059; 3.676 → 3.766 → 3.768 met |
| lowest 1 % [m] | ≤ -6136 / -6019 / -6632 | -5984; -6537 → -6154 → -6157 met | -5862; -6388 → -6163 → -6166 met | -6154; -7081 → -6371 → -6375 **missed**, was met |
| highest 1 % [m] | ≥ 4582 / 3671 / 4825 | 4537; 4477 → 4425 → 4452 missed as today | 3415; 3390 → 3417 → 3411 missed as today | 5247; 5163 → 5188 → 5202 met |
| false relief, share of the globe | ≤ 0.005 | 0.013; 0.013 → 0.013 → 0.013 missed as today | 0.00716; 0.00716 → 0.00716 → 0.00716 missed as today | 0.011; 0.011 → 0.011 → 0.011 missed as today |
| land: roughness of 50 % [m] | printed | 27.0; 206 → 77.3 → 104 | 15.0; 167 → 34.6 → 45.1 | 14.7; 178 → 35.2 → 46.7 |
| land: roughness of 90 % [m] | printed | 322; 375 → 427 → 450 | 198; 287 → 261 → 279 | 264; 331 → 374 → 403 |
| sea: roughness of 50 % [m] | printed | 33.2; 260 → 91.2 → 91.3 | 60.7; 266 → 150 → 151 | 47.2; 305 → 118 → 119 |
| sea: roughness of 90 % [m] | printed | 411; 483 → 622 → 623 | 573; 575 → 728 → 727 | 553; 565 → 730 → 731 |
| land share | printed | 0.273; 0.278 → 0.273 → 0.274 | 0.313; 0.315 → 0.313 → 0.314 | 0.303; 0.307 → 0.302 → 0.303 |
| one-pixel islands | printed | 28.0; 154 → 82.0 → 76.0 | 38.0; 216 → 108 → 95.0 | 33.0; 182 → 105 → 82.0 |

"Met" and "missed" judge the new map; the world's totals are met on every seed. Heights at T42, new against today: 52, 52, 58 m rms (largest 257, −256, 262 m); against 8h: 12, 10, 11 m.

**New seeds, printed, not judged:**

| row | limit | seed 401: base; today → 8h → new | seed 402 | seed 403 |
|---|---|---|---|---|
| land: roughness of 10 % [m] | 9.16 to 36.64 | 4.207; 135 → 12.7 → 16.8 met | 3.609; 146 → 13.5 → 17.8 met | 3.043; 120 → 11.8 → 15.6 met |
| land: even | ≥ 8.188 | 84.3; 3.078 → 38.6 → 32.2 met | 78.4; 2.353 → 27.8 → 24.6 met | 84.0; 2.731 → 30.8 → 25.8 met |
| land: patchy | ≥ 0.4494 | 1.053; 0.348 → 0.812 → 0.761 met | 0.964; 0.279 → 0.728 → 0.700 met | 0.904; 0.286 → 0.747 → 0.705 met |
| sea: roughness of 10 % [m] | 14.14 to 56.57 | 1.027; 165 → 16.8 → 16.8 met | 2.638; 169 → 17.1 → 17.1 met | 9.097; 181 → 26.2 → 26.2 met |
| sea: even | ≥ 8.993 | 426; 3.162 → 40.1 → 40.1 met | 155; 3.054 → 36.7 → 36.7 met | 57.9; 3.091 → 27.0 → 26.9 met |
| sea: patchy | ≥ 0.5753 | 0.910; 0.294 → 0.866 → 0.868 met | 0.873; 0.291 → 0.860 → 0.860 met | 1.002; 0.309 → 0.860 → 0.862 met |
| flat share of land | 0.139 to 0.5562 | 0.564; 0.015 → 0.331 → 0.280 met | 0.549; 0.014 → 0.312 → 0.258 met | 0.602; 0.019 → 0.359 → 0.308 met |
| islets | ≤ 0.562 | 0.119; 0.703 → 0.339 → 0.229 met | 0.135; 0.667 → 0.356 → 0.279 met | 0.115; 0.886 → 0.413 → 0.308 met |
| teeth | 0.953 to 2.382 | 2.083; 3.023 → 2.753 → 2.359 met | 1.901; 2.927 → 2.842 → 2.331 met | 1.939; 2.948 → 3.029 → 2.391 **missed** |
| ponds | ≤ 0.253 | 0.159; 0.261 → 0.463 → 0.259 **missed** | 0.122; 0.221 → 0.504 → 0.183 met | 0.098; 0.317 → 0.481 → 0.258 **missed** |
| notches | 0.943 to 2.356 | 2.035; 3.170 → 2.764 → 2.422 **missed** | 1.744; 3.001 → 2.503 → 2.078 met | 1.854; 3.265 → 2.857 → 2.350 met |
| winding | 1.418 to 2.216 | 1.641; 2.051 → 1.967 → 1.802 met | 1.583; 1.971 → 1.973 → 1.751 met | 1.656; 2.216 → 2.138 → 1.881 met |
| land slope 50 % | ≥ 0.00219, no further from it than the older form | 0.00068; 0.00712 → 0.00232 → 0.00282 met | 0.00074; 0.00732 → 0.00245 → 0.00299 met | 0.00054; 0.00641 → 0.00188 → 0.00224 met |
| land slope 90 % | ≥ 0.02089 / 0.01895 / 0.01862 | 0.019; 0.021 → 0.025 → 0.025 met | 0.016; 0.018 → 0.022 → 0.022 met | 0.016; 0.019 → 0.023 → 0.022 met |
| steep on tile edges, all, land | ≤ 1.1 | 1.025; 1.020 → 1.023 → 1.018 met | 1.019; 1.018 → 1.016 → 1.024 met | 1.018; 1.024 → 1.020 → 1.028 met |
| steep on own outlines, interior, land | ≤ 1.1 | 1.300; 1.239 → 1.174 → 1.191 missed as today | 1.395; 1.270 → 1.110 → 1.134 missed as today | 1.254; 1.174 → 1.056 → 1.076 met |
| spectrum at d, land | within 0.08 | 0.066; 0.059 → 0.066 → 0.076 met | 0.079; 0.060 → 0.137 → 0.128 **missed**, was met | 0.029; 0.100 → 0.103 → 0.124 **missed**, worse |
| spectrum at d/2, land | within 0.08 | 0.039; -0.022 → -0.00641 → -0.010 met | 0.040; -0.029 → -0.041 → -0.037 met | 0.021; -0.040 → 0.00859 → -0.00590 met |
| spectrum slope 56-470 km, land | ≥ 3.218 / 3.102 / 3.037 | 4.043; 3.833 → 3.848 → 3.821 met | 4.062; 3.610 → 3.675 → 3.637 met | 4.012; 3.469 → 3.456 → 3.551 met |
| steep on tile edges, all, sea | ≤ 1.1 | 1.049; 1.040 → 1.041 → 1.041 met | 1.036; 1.028 → 1.014 → 1.016 met | 1.039; 1.035 → 1.023 → 1.024 met |
| steep on own outlines, interior, sea | ≤ 1.1 | 0.413; 0.446 → 0.503 → 0.500 met | 0.411; 0.438 → 0.492 → 0.485 met | 0.527; 0.542 → 0.585 → 0.582 met |
| spectrum at d, sea | within 0.08 | 0.031; 0.038 → 0.070 → 0.070 met | 0.042; 0.053 → 0.071 → 0.071 met | 0.079; 0.068 → 0.108 → 0.107 **missed**, was met |
| spectrum at d/2, sea | within 0.08 | 0.031; -0.013 → 0.00301 → 0.00341 met | 0.033; -0.00338 → 0.00559 → 0.00670 met | 0.037; -0.00367 → 0.014 → 0.014 met |
| spectrum slope 56-470 km, sea | ≥ 3.055 / 3.121 / 3.145 | 4.042; 3.564 → 3.614 → 3.607 met | 4.063; 3.627 → 3.686 → 3.686 met | 4.103; 3.708 → 3.751 → 3.754 met |
| lowest 1 % [m] | ≤ -5514 / -5674 / -6457 | -5436; -5915 → -5672 → -5673 met | -5627; -6052 → -5858 → -5862 met | -6140; -6836 → -6334 → -6337 **missed**, was met |
| highest 1 % [m] | ≥ 5408 / 3701 / 4571 | 5764; 5630 → 5606 → 5584 met | 3725; 3709 → 3779 → 3808 met | 4598; 4599 → 4512 → 4508 **missed**, was met |
| false relief, share of the globe | ≤ 0.005 | 0.014; 0.014 → 0.014 → 0.014 missed as today | 0.00790; 0.00790 → 0.00790 → 0.00790 missed as today | 0.00925; 0.00925 → 0.00925 → 0.00925 missed as today |
| land: roughness of 50 % [m] | printed | 19.0; 198 → 57.1 → 75.8 | 25.8; 203 → 65.4 → 92.1 | 14.3; 174 → 41.8 → 55.7 |
| land: roughness of 90 % [m] | printed | 355; 415 → 490 → 539 | 283; 343 → 374 → 438 | 256; 329 → 363 → 402 |
| sea: roughness of 50 % [m] | printed | 42.5; 234 → 108 → 109 | 42.4; 246 → 102 → 102 | 63.2; 280 → 147 → 147 |
| sea: roughness of 90 % [m] | printed | 438; 522 → 673 → 674 | 409; 516 → 627 → 628 | 526; 560 → 707 → 707 |
| land share | printed | 0.304; 0.309 → 0.305 → 0.305 | 0.292; 0.297 → 0.292 → 0.293 | 0.281; 0.285 → 0.281 → 0.282 |
| one-pixel islands | printed | 34.0; 195 → 110 → 88.0 | 32.0; 175 → 90.0 → 79.0 | 26.0; 218 → 104 → 74.0 |

Ponds there: 0.261 → 0.259, 0.221 → 0.183, 0.317 → 0.258: below today on all three, on 401 by a hair. T42 against today 53, 53, 55 m rms.

**What it does (seeds 1 / 2 / 3).**
- *Better than 8h on every seed, old and new:* islets, teeth, ponds, notches, winding. Winding is now met on all six. Teeth 2.47 / 2.66 / 2.77 and notches 2.42 / 2.43 / 2.72 stay above their limits (2.382, 2.356).
- *Plains rows:* all still met, on all six seeds. Flat land 22 / 35 / 35 % (Earth 28 %).
- *Median land slope:* 0.0038 / 0.0017 / 0.0018, missed on seeds 2 and 3 as expected (floor 0.0022). On 401 to 403 it is met (0.0028 / 0.0030 / 0.0022).
- *Worse than 8h:* the spectrum at the tile's width on land on seed 2, 0.092 → 0.113 (today 0.096): newly "missed, worse". On seed 3 0.141 → 0.144. The base alone has 0.118 and 0.144, so the texture hides less of the base's wave. The tiles' own outlines on land also rise a little on seeds 2 and 3 (1.113 → 1.145, 1.198 → 1.211), below today.
- *Lowest 1 % on seed 3* stays missed (−6375 m, limit −6632), as expected.

**Why seed 1 fails: ponds one by one** (centre of each pond against the base):

| seed | today: in the base / on continental land / on oceanic crust | 8h | new |
|---|---|---|---|
| 1 | 44 / 17 / 2 | 37 / 105 / 2 | 29 / 44 / 3 |
| 2 | 31 / 104 / 4 | 20 / 88 / 3 | 17 / 22 / 4 |
| 3 | 34 / 36 / 1 | 19 / 93 / 0 | 20 / 32 / 0 |

Today's form makes only 17 ponds of its own on seed 1; the new one makes 44 (8h 105). They lie where the base is 540 m high (median) and the wanted roughness is about as large as the height (1.2 times). So they come from the roughest patches, whose lows are deeper than 1.8 times the height. Nearly all (43 of 44) are there before the erosion.
Putting the areas' means back after the lows are held up presses some land under the sea again (review, finding 2). How many of the 44 that makes was **not** measured.

**The estimates** held: ponds 0.34 / 0.27 / 0.30 expected before the seeds, 0.33 / 0.21 / 0.26 measured; teeth 2.5 / 2.7 / 2.8 against 2.47 / 2.66 / 2.77; notches 2.4 / 2.3 / 2.6 against 2.42 / 2.43 / 2.72; flat share 0.22 / 0.35 / 0.34 against 0.22 / 0.35 / 0.35.

**Figures** (`docs/figures/P10/g2/`), all looked at; the windows were found by the rule, not chosen.
- `height_owner_seeds2_3.jpg` (page for the owner: plain, rough coast, mountains, sea floor; today, 8h, new, Earth). *Plain:* today's is a carpet of dimples and, on seed 2, of lakes; the new one is calm, with 3 to 4 small lakes there where 8h has about 15. *Rough coast:* calmer sea, fewer specks; 8h and new hardly differ. *Mountains:* the high plateau of seed 3 is **smoother than today and much smoother than Tibet**, as foreseen; only its edges are rough. *Sea floor:* new and 8h the same; calm ground with clumps of pits and knobs, without Earth's long ridge and its cross lines.
- *A fault of the page:* the rule picks, for Earth, the Gulf of Mexico as "rough coast", a rather calm one; and for our seeds the "mountains" are a range or a plateau beside flat land.
- `height_seed1.jpg`: a rough coast with a fringe of holes in 8h, mostly closed now; some ponds are left inland beside the high ground.
- `height_seed401.jpg` (new seed): the same picture as on the old ones, no new fault seen.

**Checks:** without `--height` seed 2 is byte-identical to 8h (16 maps), without `--plains` to today (14 maps); 1 and 2 threads give the same relief. 46 tests of the relief pass.
**Not smooth:** the new seeds were started once from the wrong folder and stopped before any world was made; then made once.

**State** (as of this round; part of `--fine` since the decision at the end of 8j's measurement): `--height` is a trial key of `world remap` (needs `--plains`), off; `world generate --fine` is unchanged. No second round.

## 8j. Piece b: the sea level that keeps the water, and the lift of the land: text for the checkpoint, nothing built (2026-12-31)
Measured on seeds 1 / 2 / 3 unless marked **[e]** estimated or **[g]** guessed. "Tiles": every pixel with the height of its plate tile. "Base": the map before texture. No map of a seed exists in the proposed form; the new numbers come from the saved bases and from trial scripts that were not reviewed. For two measurements (the parts of the base at a coast; the texture before and after the means) the frozen program was built once more with extra output. Its maps are byte-identical to the round's; that code is not in the repository.

**In one paragraph.** The water is already exact. What it costs is the lift: every coast becomes a slope, the slope eats 5 to 7 % of the land's volume, and one factor on all land puts it back, summits included. The proposal puts it back **below the summits**: ground is raised only as far as the highest tile beside it. Water, land volume and coastline stay as they are; the false relief goes from 1.3 / 0.7 / 1.1 % of the globe to none. The price is a lower highest 1 % on seeds 1 and 3.

**1. Today.**
- *Sea level:* the plate history solves it for its water; it is height 0. The fine map never moves it. The sentence of `world.json`, "the sea level is not solved again for the world's water", is out of date since round three.
- *Where the water is held:* three times (base, after the texture, after the erosion), by one factor on all depths and one on all land heights. Both volumes are exact to 1e-9; the coastline doesn't move.
- *Where it moves:* in the base. Before the factors it holds 1.0 / 0.6 / 0.7 % less water and **6.6 / 6.7 / 5.3 % less land** than the tiles. The sum of the heights changes by only +3 / −8 / −2 m: rock goes from the coast into the sea beside it. After texture and erosion the factors are only 0.996 to 1.0006.
- *Where the land is lost:* all of it within the strip where sea tiles mix into the land (16 to 22 % of the land) and where tile land became sea. The coast moves both ways, by 2.1 to 2.2 % of the globe to sea and 1.6 to 1.9 % to land.
- *The lift:* 1.071 / 1.071 / 1.056. The highest point becomes 6058 / 6177 / 5774 m; the highest tile has 5677 / 5769 / 5488.

**2. The ways.**

| base alone | water | land volume | highest [m] | highest 1 % [m] | false relief | |
|---|---|---|---|---|---|---|
| today: exact land volume | exact | exact | 6058 / 6177 / 5774 | 4537 / 3415 / 5247 | 0.0128 / 0.0072 / 0.0109 | tops too high |
| exact tops: no factor, the sea level solved | exact | **−9.4 / −8.7 / −7.5 %** | 5613 / 5741 / 5435 | 4193 / 3164 / 4936 | 0 | the sea rises 41 / 32 / 34 m; land 0.2 % of the globe less |
| volume put back at the coast, where it was lost | exact | exact / **−0.2 %** / exact | 5657 / 5768 / 5487 | 4348 / 3717 / 5009 | 0 | every coast a cliff of nearly the tile's height; on seed 2 even that is not enough |
| **third way: up to the highest tile beside it** | exact | exact | 5663 / 5766 / 5467 | 4293 / 3466 / 5002 | 0 | raises slopes and basins between the summits |

*The rule behind it:* a coast that is a slope, exact tops and an exact land volume can't all hold. The third way gives up none of the three, but the shape of the ground between: it is 30 m higher in the middle and 320 to 390 m at the 95 % mark than before the holding (today's factor gives the summits the most).
*The owner's words* (30 Dec: "water, total height, continental area stay exact") would allow the second way too: it keeps the total height and the water. It breaks the row for the land's volume, so it is not proposed.

**3. The lows and the means (finding of 8i).** Ponds after step b, before the erosion; information, no form is judged by it:

| | seed 1 | seed 2 | seed 3 |
|---|---|---|---|
| base | 32 | 24 | 22 |
| lows held up, means not yet put back | 77 | 60 | 61 |
| **as built: then the means** | **99** | 57 | 61 |
| the other order: means first, then the lows | 85 | 53 | 56 |
| after the erosion, as built | 76 | 43 | 52 |

- Putting the means back adds 22 ponds on seed 1, −3 and 0 on seeds 2 and 3. It presses 0.16 / 0.14 / 0.15 % of the globe under the sea and lifts 0.10 / 0.08 / 0.08 % out.
- **Right is: means first, then the lows.** The rule about the sea has to come last, or a later step breaks it. It costs nothing exact: the world's volumes are held afterwards anyway, by factors that don't move the coast, and the erosion takes the means it finds. The land then has 0.6 to 0.8 % too much volume before that factor (as built 0.3 to 0.4 %).
- It would not have saved the round by itself: 85 of 99 is about 0.29 on seed 1 after the erosion **[e]**, today 0.280.

**4. The form (one).**
1. *Land.* For a pixel of the base at height h > 0, M is the height of the highest tile among the nearest one and its neighbours, blended between the tiles with the smooth weights of 8h (never below h). New height: M · (h / M)^p. One p for the world, so that the land's volume is exact: 0.726 / 0.713 / 0.746. At h = 0 and h = M nothing changes.
2. *Sea.* The same with the depth and the deepest tile beside it: 0.884 / 0.950 / 0.933. A factor would do on our seeds, but not on a world with little water (below).
3. *Little land.* p is not taken below 0.5 **[choice]**, or coasts become cliffs. What is still missing is made up by today's factor and reported; beyond 15 % the program warns as today.
4. *No sea.* There is no land volume then. Only the sum of the heights is held, by adding one number (as above: −3 / +8 / +2 m). `remap.json` says which way was used.
5. *Means first, then the lows* (section 3), where `--height` is on.
6. After texture and erosion the small factors stay as they are. The outdated sentence in `world.json` is corrected **only for worlds made with the key**.

Nothing is fitted; p follows from the world's own volumes. No threshold in metres.

**More or less water,** tried on the three bases with the level solved on the tiles for 0.1 to 2 times the water:

| water | land share of the tiles | p land | p sea | rest factor | false relief: today's way → new |
|---|---|---|---|---|---|
| 0.1 × | 0.61 to 0.63 | 0.89 to 0.92 | 0.50 (floor) | sea 1.02 to 1.04 | 0.066 to 0.111 → 0 |
| 0.5 × | 0.34 to 0.39 | 0.73 to 0.79 | 0.74 to 0.79 | none | 0.061 to 0.087 → 0 |
| 1.2 × | 0.20 to 0.24 | 0.63 to 0.68 | 0.93 to 0.98 | none | 0.009 to 0.013 → 0 |
| 1.5 × | 0.04 to 0.05 | 0.50 (floor) | 0.96 to 1.00 | land 1.06 to 1.07 | 0.006 to 0.014 → 0.003 to 0.009 |
| 2 × | 0.01 to 0.03 | 0.50 (floor) | 0.98 to 1.00 | land 1.22 to 1.32, warned | 0.005 to 0.012 → 0.005 to 0.012 |

The volumes are exact in every case. **Known limit:** with land under about 5 % of the globe the factor comes back.

**5. Limits and expected numbers [e].** All rows of 8i, none wider. Judged: seeds 1 to 3 with `--plains --height` and the new key.

| row | limit | today's `--fine` | 8i | expected |
|---|---|---|---|---|
| water, land volume; continental area | 1e-6; 1e-5 | met | met | met |
| false relief | ≤ 0.005 | 0.0128 / 0.0072 / 0.0109 | the same | **0, met** (missed in every form so far) |
| highest 1 % [m] | ≥ 4582 / 3671 / 4825 | 4477 / 3390 / 5163 | 4452 / 3411 / 5202 | **4240** / 3450 / 4940: seed 1 **missed, worse**; 2 missed, better; 3 met |
| lowest 1 % [m] | ≤ −6136 / −6019 / −6632 | −6537 / −6388 / −7081 | −6157 / −6166 / −6375 | −6100 / −6130 / −6330: seed 1 **probably missed, was met**; 3 missed |
| ponds | ≤ 0.253 | 0.280 / 0.668 / 0.347 | 0.333 / 0.214 / 0.256 | **0.23 / 0.16 / 0.23**, met |
| teeth | ≤ 2.382 | 3.16 / 4.31 / 3.59 | 2.47 / 2.66 / 2.77 | 2.4 / 2.5 / 2.8, open / missed / missed |
| notches | ≤ 2.356 | 3.25 / 4.21 / 3.55 | 2.42 / 2.43 / 2.72 | 2.4 / 2.3 / 2.7, open / open / missed |
| land slope 50 % | ≥ 0.00219 | 0.0075 / 0.0058 / 0.0063 | 0.0038 / 0.0017 / 0.0018 | 0.0037 / 0.0017 / 0.0017, missed on 2 and 3 |
| land slope 90 % | ≥ 0.0217 / 0.0161 / 0.0182 | 0.0220 / 0.0158 / 0.0182 | 0.0251 / 0.0167 / 0.0206 | 0.0235 / **0.0157** / 0.0196: seed 2 **missed, was met in 8i** |

- *How:* the saved texture of 8i (means first, lows held up) on the new base, counted after step b, then scaled by what the erosion changed in 8i. The sea's part of the form is not in the coast rows. For ponds the error may be a quarter.
- *Which part helps the ponds:* on seed 1, of 99 before the erosion the order takes 14 and the new base another 17.
- *Heights at T42 against today's base:* 64 / 48 / 55 m rms (largest −487 m). The climate model sees lower ranges and higher ground beside them.
- **Expected verdict: not passed,** by the highest 1 %, teeth, and the slopes on seed 2.
- *The job of this piece,* proposed as its deciding row: **false relief ≤ 0.005 on all three seeds with exact water, land volume and continental area.** Ponds are listed, but not its purpose.

**What may fight.**
1. *False relief against the highest 1 %.* Today's lift hides that the blend lowers ranges at a coast: land above 3000 m in the tiles has a mean of 4423 m there, 3166 m in the base, 3404 m today, 3320 m in the new form (seed 1). Without lifting summits the row gets worse. The cause is the blend, not the water.
2. *Slopes against volume.* Raised ground between summits makes steep land less steep (90 %: 5 to 6 % lower).
3. *Deepest sea.* The factor deepened the abyss by 30 to 60 m; without it the row "lowest 1 %" loses that.

**6. Open faults, named, not work of this piece** (advisor, question 432):
- *High plateaus too smooth.* On ground above 3000 m the calmest tenth has a roughness of 66 m on seed 3, on Earth 189 m. On seeds 1 and 2 (191, 260) and in the median of all six seeds (407 to 614 m, Earth 324) it is not too smooth: the fault is flat patches inside plateaus, not high ground as a whole.
- *Land spectrum at the tile's width* (2, 3, 402, 403). Most likely not the hexagon: the tiles' own outlines are weaker than today on all four (403: 1.174 → 1.076). On seeds 2 and 3 it is the base's own step, no longer hidden (base 0.118 and 0.144, new 0.113 and 0.144). **On 403 that doesn't explain it:** the base has 0.029, today 0.100, new 0.124, so there it appears only together with a texture; cause not found. Earth's own map made from tiles has 0.084 too (its base 0.103, ETOPO 0.018).

**7. Seeds.** Judged 1 to 3; 401 to 403 printed beside them, their maps in the new form made only after the freeze. For the text only bases of seeds 1 to 3 were used. *Caution:* 401 to 403 have been seen in 8i (one page, all rows), so for a choice of forms they are no longer quite unseen.

**Price [g]:** 1 to 1.5 h at 2 threads, nice 19, review (medium) included; the histories of 401 to 403 exist. No single run above 5 minutes. Trial key, off, one round, `generate --fine` unchanged.

**For the coordinator:** (1) Is the third way right, although the highest 1 % gets worse on seed 1? (2) Is false relief with exact totals the deciding row? (3) Judged with the texture of 8i, as written: right, or with today's if the owner decides against the switch-over?

**Decided by the coordinator (31 December):** approved, one round. The third way, although the highest 1 % gets worse on seed 1; the row stays, a miss is recorded with its cause, the blend. **False relief ≤ 0.005 on all three seeds with exact water, land volume and continental area decides.** Judged with the texture of 8i; the same rows once with today's texture on seeds 1 to 3, as information. Means first, then the lows. 401 to 403 are now a second old group; **404, 405, 406 are the new seeds** (no use found in the work folders' documents, tools, code and output names), made only after the freeze.

**Fixed before any seed was made** (key `--below-tops`; program `toyclim14`, sha256 73599d1e…, `tools/g2_plains.py` 0d4431bb…):
- *Two details the text left open.* The highest and deepest tile are looked up at the shifted position, like the base's heights. A world without sea is one whose tiles all lie at 0 or above.
- *Review (medium),* three findings, all mended, not reviewed again; two concern dry worlds: holding the sum could push ground below 0, where later steps see a sea. The whole dry world is now raised by one number until its lowest ground is 0, in the base and after the later steps; `remap.json` gives the number. The third: the page refuses maps it can't place.
- *Water tested* on seed 1's tiles through all steps, largest relative error: half the water 5e-11, 1.2 times 1e-10. No sea: no water anywhere, sum of the heights right to 1e-6 m after the raising (4539 m, because the texture digs deep pits). Unit tests for the same.
- *Without the key* seed 2 is byte-identical, with 8i (16 maps and `remap.json` but for the times) and with today's form (14 maps).
- *Earth* (check of 8h 0.977, within 5 %). Earth's own map, 8i → new (ETOPO): ponds 0.45 → 0.42 (0.20), teeth 3.12 → 2.89 (1.91), notches 2.84 → 2.59 (1.89), highest 1 % 3318 → 3239 m (3322), false relief 0.0004 → 0. Land power 0.893: Earth's land needs far less putting back than our seeds'.
- *Page:* four windows by a rule on the base alone: the flattest land; the coast range with the most ground above 3000 m; the high plateau with the most smooth ground above 3000 m, not over the coast range; sea floor of middle roughness.

### Piece b, measured (seeds 1 to 3, one round; 401 to 406 as information; 2026-12-31)
**No row is met on seeds 1 to 3 and missed on two of 404 to 406, nor on two of 401 to 403. By its deciding row the piece has done its job:** false relief falls from 1.3 / 0.7 / 1.1 % of the globe to none (at most 2e-6; 2e-5 on the other six), with water, land volume (1e-10) and continental area (2e-6) exact. **The form as a whole is not passed:** 4 / 5 / 6 of the 27 rows are missed (8i 5 / 7 / 8, today 14 / 17 / 15).

*What that row proves and what not.* It is met almost by construction: the base can't rise above the highest tile beside it, and that is what the row counts. The round shows that texture and erosion don't bring it back, on nine seeds, and what it costs. It doesn't show that the summits have the right height.

**The price is larger than seed 1 let expect.** The highest 1 % is missed on 1, 2, 401, 403, 404 and 406; **on the last four today's map meets it.** The first-line rule doesn't catch this, because seeds 1 and 2 miss the row too.

| highest 1 % [m] | 1 | 2 | 3 | 401 | 402 | 403 | 404 | 405 | 406 |
|---|---|---|---|---|---|---|---|---|---|
| limit, at least | 4582 | 3671 | 4825 | 5408 | 3701 | 4571 | 4314 | 4734 | 5059 |
| today | 4477 | 3390 | 5163 | 5630 | 3709 | 4599 | 4440 | 5043 | 5155 |
| 8i | 4452 | 3411 | 5202 | 5584 | 3808 | 4508 | 4453 | 4985 | 5071 |
| new | **4274** | **3474** | 4966 | **5358** | 3721 | **4393** | **4294** | 4774 | **4952** |

- *Cause:* the blend between tiles lowers ranges at the coast; today's lift hid that. The new base alone already has 4294 / 3465 / 5002 m, and texture and erosion change it by −3 to +2 % (402: +5 %). Taken apart (blend alone, before any holding) only for seeds 1 to 3, section 2.
- *Against the expected numbers:* false relief, ponds, highest and lowest 1 % as written, to within 40 m and 0.02. Better than expected: steep land on seed 2 is met (0.0163, limit 0.0161, expected 0.0157), notches on seed 2 are met. As expected: the lowest 1 % on seed 1 now missed by 10 m (met in 8i).

**What got better against 8i.**
- *Ponds* are met on all nine seeds: 0.246 / 0.179 / 0.243; 0.222 / 0.175 / 0.181; 0.162 / 0.196 / 0.238 (limit 0.253). In 8i five of the nine missed. On seed 1 it is now below today's map (0.280), the row that decided against 8i; that verdict stays as recorded.
- *Teeth and notches* fall on every seed. Teeth still missed on 1, 2, 3, 405, 406 (2.397 to 2.661; limit 2.382), notches on 1 and 3 (2.362, 2.497; limit 2.356).
- *Which part did it* isn't separated here: the new base and the order "means first, then the lows" came together.

**Still missed for older reasons:** median slope on 2, 3 and 405 (their plate history); the land spectrum at the tile's width on 2, 3, 402 and 403, a little worse than 8i on 2, 402 and 403; at sea on 403 and 406 (0.110 and 0.090; limit 0.08); the lowest 1 % on 3, 403, 404, 405, as in 8i.

**With today's texture** (information, should the owner decide against the switch-over; seeds 1 / 2 / 3): false relief also 0, totals exact. Ponds 0.280 → 0.249, 0.668 → 0.631, 0.347 → 0.309; highest 1 % 4477 → 4299, 3390 → 3464, 5163 → 4919. **The steep land is then missed on 1 and 3, where today meets it.** Missed rows 14 / 17 / 15 → 12 / 16 / 15.

**For the climate model** (heights at T42): against today 84 / 71 / 82 m rms, largest −546 m (seed 1); against 8i 65 / 48 / 58 m, largest −489 m. On the new seeds against today 72 / 89 / 72 m, largest +676 m (405).

**Pictures** (today, 8i, new, Earth; plain, coast range, high plateau, sea floor). Owner's page, seeds 2 and 3: `docs/figures/P10/g2/tops_owner_seeds2_3.jpg`; seed 1: `tops_seed1.jpg`; a new one: `tops_seed404.jpg`. 8i and new look almost alike. What can be seen: coast ranges a shade lower (seed 1: white becomes light brown), the land at their foot higher (seed 404, seed 3: green becomes yellow), a few ponds gone. Plain and sea floor the same. **The high plateaus stay too smooth beside Tibet,** plainest in seed 3's coast range and plateau and in 404's range: a smooth top with a few rough patches. That is the open fault of section 6, and it is 8i's, not this piece's. By the page's rule the window "high plateau" of seeds 2 and 404 shows a high block at a coast and much low land: those worlds have no larger plateau left beside the coast range.

**Checks.** One and two threads give the same maps (seed 2, only the times in `remap.json` differ). No run above 5 minutes; no warning about the volume; p on land 0.68 to 0.82, at sea 0.89 to 0.96, never at the floor of 0.5. Not checked: the mends after the review by a second review; `scripts/check` (no pull request).

**What stays** (as of this round): the key `--below-tops` is off; `generate --fine` is unchanged. Changed since, next lines.

### Decided (owner, 31 Dec 2026, 10:29, question 435): 8i with 8j together is the way `world generate --fine` is made
**Recorded as NOT PASSED.** No limit is moved. It replaces round three (8f), whose decision of 30 December stays as recorded. `--fine` itself stays off by default.
`generate --fine` is `remap --centres --plains --height --below-tops`, bit for bit. Round three's form stays as `--fine-form centres`, the one before it as `--fine-form cells`; `world.json` names the form (`fine.form`: `plains` for the new one).
The new form is for a history of level 5 and the map of 0.25°, the ones its law is measured on; for others `--fine` refuses before the history starts and names `--fine-form centres`.

**The misses, all of them** (27 rows; nine seeds; numbers in the tables below):

| row (limit) | missed on seed: value |
|---|---|
| highest 1 % (within a limit from the tiles, the first table) | 1: 4274 of 4582 m; 2: 3474 of 3671; 401: 5358 of 5408; 403: 4393 of 4571; 404: 4294 of 4314; 406: 4952 of 5059. **On 401, 403, 404 and 406 round three met it: there the switch makes it worse** |
| lowest 1 % | 1: −6126 of −6136 m; 3: −6351 of −6632; 403: −6310 of −6457; 404: −6192 of −6278; 405: −6702 of −7186. Round three met all five |
| teeth (2.382) | 1: 2.397; 2: 2.453; 3: 2.661; 405: 2.448; 406: 2.417 |
| notches (2.356) | 1: 2.362; 3: 2.497 |
| steep on own outlines, land (1.1) | 2: 1.129; 3: 1.167; 401: 1.114; 405: 1.110 |
| spectrum at d, land (0.08) | 2: 0.117; 3: 0.141; 402: 0.138; 403: 0.132. On 402 round three met it |
| spectrum at d, sea (0.08) | 403: 0.110; 406: 0.090. Round three met both |
| land slope 50 % (0.00219) | 2: 0.00174; 3: 0.00180; 405: 0.00157 |
| *no row of the rule, unreviewed scripts:* drop at the coast across 28 km, middle | 819 to 1011 m on the nine seeds; round three 425 to 654, Earth 87. **Worse with the switch** |
| *no row of the rule, unreviewed scripts:* shallow sea, 0 to −200 m | 0.5 to 0.9 % of the globe; round three 0.9 to 1.4, Earth 5.4. **Worse with the switch** |

Rows missed per seed (1, 2, 3, 401 to 406): 4, 5, 6, 2, 1, 4, 2, 4, 3; round three on seeds 1 to 3: 14, 17, 15.
**Not rows, but wrong too:** high plateaus are too smooth beside Tibet. The false-relief row is met almost by construction and says little about the form. No shelves.
The owner's yes stands after hearing of the steeper coast and the smaller shallow sea (31 December).
**Not built here:** the shelf (8k) comes with the plate rules. Sediment on thinned crust would be a third change of the plate rules and is not allowed by this decision.

Seeds 1 to 3, judged:

| row | limit | seed 1: base; today → 8i → new | seed 2 | seed 3 |
|---|---|---|---|---|
| land: roughness of 10 % [m] | 9.16 to 36.64 | 5.151; 143 → 20.2 → 20.0 met | 4.213; 103 → 13.7 → 13.3 met | 2.939; 123 → 14.4 → 13.7 met |
| land: even | ≥ 8.188 | 50.4; 2.614 → 22.3 → 22.3 met | 37.2; 2.790 → 20.3 → 20.9 met | 74.0; 2.696 → 27.9 → 28.2 met |
| land: patchy | ≥ 0.4494 | 0.827; 0.297 → 0.697 → 0.680 met | 0.716; 0.262 → 0.677 → 0.673 met | 0.792; 0.290 → 0.756 → 0.746 met |
| sea: roughness of 10 % [m] | 14.14 to 56.57 | 5.335; 180 → 19.1 → 18.5 met | 2.129; 182 → 23.8 → 23.6 met | 1.430; 191 → 18.2 → 18.0 met |
| sea: even | ≥ 8.993 | 70.3; 2.682 → 32.6 → 32.6 met | 260; 3.165 → 30.5 → 30.5 met | 371; 2.953 → 40.2 → 40.0 met |
| sea: patchy | ≥ 0.5753 | 0.842; 0.276 → 0.821 → 0.827 met | 1.060; 0.332 → 0.910 → 0.910 met | 0.997; 0.296 → 0.904 → 0.908 met |
| flat share of land | 0.139 to 0.5562 | 0.498; 0.014 → 0.219 → 0.213 met | 0.645; 0.024 → 0.353 → 0.352 met | 0.645; 0.019 → 0.348 → 0.347 met |
| islets | ≤ 0.562 | 0.150; 0.721 → 0.285 → 0.259 met | 0.108; 0.994 → 0.343 → 0.304 met | 0.220; 0.996 → 0.497 → 0.451 met |
| teeth | 0.953 to 2.382 | 2.111; 3.160 → 2.471 → 2.397 **missed** | 2.228; 4.314 → 2.657 → 2.453 **missed** | 2.322; 3.585 → 2.769 → 2.661 **missed** |
| ponds | ≤ 0.253 | 0.137; 0.280 → 0.333 → 0.246 met | 0.118; 0.668 → 0.214 → 0.179 met | 0.108; 0.347 → 0.256 → 0.243 met |
| notches | 0.943 to 2.356 | 2.034; 3.249 → 2.423 → 2.362 **missed** | 1.885; 4.213 → 2.433 → 2.269 met | 2.141; 3.551 → 2.719 → 2.497 **missed** |
| winding | 1.418 to 2.216 | 1.748; 2.182 → 1.965 → 1.906 met | 1.739; 2.739 → 1.991 → 1.929 met | 1.776; 2.387 → 2.001 → 1.954 met |
| land slope 50 % | ≥ 0.00219, no further from it than the older form | 0.00101; 0.00750 → 0.00379 → 0.00381 met | 0.00051; 0.00577 → 0.00173 → 0.00174 **missed** | 0.00049; 0.00633 → 0.00177 → 0.00180 **missed** |
| land slope 90 % | ≥ 0.02173 / 0.01615 / 0.01821 | 0.018; 0.022 → 0.025 → 0.024 met | 0.011; 0.016 → 0.017 → 0.016 met | 0.014; 0.018 → 0.021 → 0.020 met |
| steep on tile edges, all, land | ≤ 1.1 | 1.033; 1.045 → 1.022 → 1.024 met | 1.057; 1.044 → 1.015 → 1.029 met | 0.986; 0.995 → 0.962 → 0.973 met |
| steep on own outlines, interior, land | ≤ 1.1 | 1.125; 1.103 → 1.062 → 0.994 met | 1.333; 1.208 → 1.145 → 1.129 missed as today | 1.343; 1.254 → 1.211 → 1.167 missed as today |
| spectrum at d, land | within 0.08 | 0.021; 0.031 → 0.047 → 0.053 met | 0.122; 0.096 → 0.113 → 0.117 **missed**, worse | 0.151; 0.098 → 0.144 → 0.141 **missed**, worse |
| spectrum at d/2, land | within 0.08 | 0.016; -0.035 → 0.00476 → 0.00785 met | 0.058; -0.00975 → 0.021 → 0.00912 met | 0.029; -0.026 → -0.013 → -0.015 met |
| spectrum slope 56-470 km, land | ≥ 3.252 / 3.042 / 3.123 | 3.979; 3.759 → 3.750 → 3.681 met | 4.053; 3.525 → 3.613 → 3.571 met | 4.033; 3.591 → 3.682 → 3.554 met |
| steep on tile edges, all, sea | ≤ 1.1 | 1.037; 1.037 → 1.032 → 1.037 met | 1.036; 1.039 → 1.025 → 1.026 met | 1.055; 1.053 → 1.038 → 1.036 met |
| steep on own outlines, interior, sea | ≤ 1.1 | 0.638; 0.660 → 0.698 → 0.678 met | 0.659; 0.666 → 0.707 → 0.702 met | 0.519; 0.540 → 0.601 → 0.597 met |
| spectrum at d, sea | within 0.08 | 0.044; 0.053 → 0.064 → 0.063 met | 0.054; 0.053 → 0.071 → 0.072 met | 0.050; 0.049 → 0.064 → 0.065 met |
| spectrum at d/2, sea | within 0.08 | 0.022; -0.016 → 0.00535 → 0.00299 met | 0.040; 0.00116 → 0.00389 → 0.00357 met | 0.023; -0.00947 → 0.00963 → 0.00797 met |
| spectrum slope 56-470 km, sea | ≥ 3.085 / 3.162 / 3.058 | 4.011; 3.600 → 3.736 → 3.712 met | 4.070; 3.750 → 3.757 → 3.746 met | 4.029; 3.676 → 3.768 → 3.750 met |
| lowest 1 % [m] | ≤ -6136 / -6019 / -6632 | -5924; -6537 → -6157 → -6126 **missed**, was met, met in 8i | -5829; -6388 → -6166 → -6151 met | -6111; -7081 → -6375 → -6351 **missed**, was met |
| highest 1 % [m] | ≥ 4582 / 3671 / 4825 | 4294; 4477 → 4452 → 4274 **missed**, worse | 3465; 3390 → 3411 → 3474 missed as today | 5002; 5163 → 5202 → 4966 met |
| false relief, share of the globe | ≤ 0.005 | 7.7e-07; 0.013 → 0.013 → 7.7e-07 met | 1.5e-06; 0.00716 → 0.00716 → 1.5e-06 met | 0; 0.011 → 0.011 → 0 met |
| land: roughness of 50 % [m] | printed | 26.8; 206 → 104 → 105 | 12.0; 167 → 45.1 → 45.2 | 11.9; 178 → 46.7 → 46.8 |
| land: roughness of 90 % [m] | printed | 259; 375 → 450 → 445 | 157; 287 → 279 → 277 | 218; 331 → 403 → 387 |
| sea: roughness of 50 % [m] | printed | 29.8; 260 → 91.3 → 89.9 | 57.8; 266 → 151 → 149 | 44.4; 305 → 119 → 117 |
| sea: roughness of 90 % [m] | printed | 375; 483 → 623 → 605 | 554; 575 → 727 → 718 | 530; 565 → 731 → 721 |
| land share | printed | 0.273; 0.278 → 0.274 → 0.275 | 0.313; 0.315 → 0.314 → 0.315 | 0.303; 0.307 → 0.303 → 0.304 |
| one-pixel islands | printed | 28.0; 154 → 76.0 → 68.0 | 38.0; 216 → 95.0 → 94.0 | 33.0; 182 → 82.0 → 79.0 |

Seeds 401 to 403, second old group, information:

| row | limit | seed 401: base; today → 8i → new | seed 402 | seed 403 |
|---|---|---|---|---|
| land: roughness of 10 % [m] | 9.16 to 36.64 | 3.703; 135 → 16.8 → 16.0 met | 3.892; 146 → 17.8 → 17.5 met | 2.671; 120 → 15.6 → 15.1 met |
| land: even | ≥ 8.188 | 77.5; 3.078 → 32.2 → 32.2 met | 59.5; 2.353 → 24.6 → 24.7 met | 73.2; 2.731 → 25.8 → 25.3 met |
| land: patchy | ≥ 0.4494 | 0.973; 0.348 → 0.761 → 0.739 met | 0.878; 0.279 → 0.700 → 0.692 met | 0.780; 0.286 → 0.705 → 0.696 met |
| sea: roughness of 10 % [m] | 14.14 to 56.57 | 0.930; 165 → 16.8 → 16.6 met | 2.403; 169 → 17.1 → 16.6 met | 8.562; 181 → 26.2 → 25.7 met |
| sea: even | ≥ 8.993 | 437; 3.162 → 40.1 → 39.8 met | 158; 3.054 → 36.7 → 37.0 met | 58.8; 3.091 → 26.9 → 26.9 met |
| sea: patchy | ≥ 0.5753 | 0.899; 0.294 → 0.868 → 0.872 met | 0.865; 0.291 → 0.860 → 0.865 met | 0.997; 0.309 → 0.862 → 0.864 met |
| flat share of land | 0.139 to 0.5562 | 0.560; 0.015 → 0.280 → 0.275 met | 0.540; 0.014 → 0.258 → 0.249 met | 0.606; 0.019 → 0.308 → 0.305 met |
| islets | ≤ 0.562 | 0.119; 0.703 → 0.229 → 0.256 met | 0.135; 0.667 → 0.279 → 0.262 met | 0.115; 0.886 → 0.308 → 0.290 met |
| teeth | 0.953 to 2.382 | 2.083; 3.023 → 2.359 → 2.258 met | 1.901; 2.927 → 2.331 → 2.146 met | 1.939; 2.948 → 2.391 → 2.259 met |
| ponds | ≤ 0.253 | 0.159; 0.261 → 0.259 → 0.222 met | 0.122; 0.221 → 0.183 → 0.175 met | 0.098; 0.317 → 0.258 → 0.181 met |
| notches | 0.943 to 2.356 | 2.035; 3.170 → 2.422 → 2.356 met | 1.744; 3.001 → 2.078 → 1.980 met | 1.854; 3.265 → 2.350 → 2.250 met |
| winding | 1.418 to 2.216 | 1.641; 2.051 → 1.802 → 1.771 met | 1.583; 1.971 → 1.751 → 1.703 met | 1.656; 2.216 → 1.881 → 1.837 met |
| land slope 50 % | ≥ 0.00219, no further from it than the older form | 0.00068; 0.00712 → 0.00282 → 0.00290 met | 0.00080; 0.00732 → 0.00299 → 0.00300 met | 0.00054; 0.00641 → 0.00224 → 0.00227 met |
| land slope 90 % | ≥ 0.02089 / 0.01895 / 0.01862 | 0.018; 0.021 → 0.025 → 0.024 met | 0.014; 0.018 → 0.022 → 0.021 met | 0.014; 0.019 → 0.022 → 0.021 met |
| steep on tile edges, all, land | ≤ 1.1 | 1.021; 1.020 → 1.018 → 1.022 met | 1.022; 1.018 → 1.024 → 1.019 met | 1.007; 1.024 → 1.028 → 1.018 met |
| steep on own outlines, interior, land | ≤ 1.1 | 1.234; 1.239 → 1.191 → 1.114 missed as today | 1.334; 1.270 → 1.134 → 1.079 met | 1.241; 1.174 → 1.076 → 1.029 met |
| spectrum at d, land | within 0.08 | 0.062; 0.059 → 0.076 → 0.071 met | 0.080; 0.060 → 0.128 → 0.138 **missed**, was met | 0.050; 0.100 → 0.124 → 0.132 **missed**, worse |
| spectrum at d/2, land | within 0.08 | 0.029; -0.022 → -0.010 → -0.026 met | 0.036; -0.029 → -0.037 → -0.038 met | 0.024; -0.040 → -0.00590 → -0.00254 met |
| spectrum slope 56-470 km, land | ≥ 3.218 / 3.102 / 3.037 | 3.988; 3.833 → 3.821 → 3.724 met | 4.061; 3.610 → 3.637 → 3.610 met | 3.958; 3.469 → 3.551 → 3.525 met |
| steep on tile edges, all, sea | ≤ 1.1 | 1.046; 1.040 → 1.041 → 1.035 met | 1.040; 1.028 → 1.016 → 1.017 met | 1.040; 1.035 → 1.024 → 1.022 met |
| steep on own outlines, interior, sea | ≤ 1.1 | 0.398; 0.446 → 0.500 → 0.490 met | 0.391; 0.438 → 0.485 → 0.474 met | 0.517; 0.542 → 0.582 → 0.574 met |
| spectrum at d, sea | within 0.08 | 0.023; 0.038 → 0.070 → 0.072 met | 0.045; 0.053 → 0.071 → 0.074 met | 0.080; 0.068 → 0.107 → 0.110 **missed**, was met |
| spectrum at d/2, sea | within 0.08 | 0.032; -0.013 → 0.00341 → 0.00169 met | 0.035; -0.00338 → 0.00670 → 0.00570 met | 0.034; -0.00367 → 0.014 → 0.014 met |
| spectrum slope 56-470 km, sea | ≥ 3.055 / 3.121 / 3.145 | 4.004; 3.564 → 3.607 → 3.586 met | 4.058; 3.627 → 3.686 → 3.672 met | 4.074; 3.708 → 3.754 → 3.729 met |
| lowest 1 % [m] | ≤ -5514 / -5674 / -6457 | -5384; -5915 → -5673 → -5648 met | -5571; -6052 → -5862 → -5834 met | -6093; -6836 → -6337 → -6310 **missed**, was met |
| highest 1 % [m] | ≥ 5408 / 3701 / 4571 | 5504; 5630 → 5584 → 5358 **missed**, was met, met in 8i | 3560; 3709 → 3808 → 3721 met | 4489; 4599 → 4508 → 4393 **missed**, was met |
| false relief, share of the globe | ≤ 0.005 | 1.5e-06; 0.014 → 0.014 → 1.5e-06 met | 1.4e-06; 0.00790 → 0.00790 → 1.4e-06 met | 0; 0.00925 → 0.00925 → 0 met |
| land: roughness of 50 % [m] | printed | 16.5; 198 → 75.8 → 77.1 | 25.4; 203 → 92.1 → 89.2 | 11.8; 174 → 55.7 → 56.9 |
| land: roughness of 90 % [m] | printed | 287; 415 → 539 → 516 | 231; 343 → 438 → 432 | 195; 329 → 402 → 381 |
| sea: roughness of 50 % [m] | printed | 38.3; 234 → 109 → 104 | 38.7; 246 → 102 → 101 | 59.1; 280 → 147 → 144 |
| sea: roughness of 90 % [m] | printed | 406; 522 → 674 → 659 | 380; 516 → 628 → 614 | 504; 560 → 707 → 691 |
| land share | printed | 0.304; 0.309 → 0.305 → 0.306 | 0.292; 0.297 → 0.293 → 0.293 | 0.281; 0.285 → 0.282 → 0.283 |
| one-pixel islands | printed | 34.0; 195 → 88.0 → 84.0 | 32.0; 175 → 79.0 → 74.0 | 26.0; 218 → 74.0 → 67.0 |

Seeds 404 to 406, new, information:

| row | limit | seed 404: base; today → 8i → new | seed 405 | seed 406 |
|---|---|---|---|---|
| land: roughness of 10 % [m] | 9.16 to 36.64 | 2.496; 129 → 15.9 → 15.1 met | 3.124; 112 → 14.6 → 13.9 met | 4.360; 132 → 16.9 → 16.9 met |
| land: even | ≥ 8.188 | 69.9; 2.416 → 22.8 → 22.4 met | 61.3; 2.995 → 24.0 → 24.4 met | 72.1; 3.246 → 31.4 → 30.7 met |
| land: patchy | ≥ 0.4494 | 0.835; 0.260 → 0.746 → 0.724 met | 0.686; 0.290 → 0.675 → 0.664 met | 0.793; 0.284 → 0.676 → 0.677 met |
| sea: roughness of 10 % [m] | 14.14 to 56.57 | 2.649; 179 → 22.0 → 21.9 met | 1.933; 194 → 19.9 → 19.7 met | 3.016; 178 → 19.3 → 19.0 met |
| sea: even | ≥ 8.993 | 220; 3.411 → 34.9 → 34.7 met | 281; 3.170 → 37.6 → 37.7 met | 178; 3.085 → 37.8 → 37.8 met |
| sea: patchy | ≥ 0.5753 | 1.077; 0.335 → 0.889 → 0.888 met | 0.996; 0.287 → 0.887 → 0.888 met | 1.046; 0.308 → 0.877 → 0.879 met |
| flat share of land | 0.139 to 0.5562 | 0.584; 0.017 → 0.301 → 0.298 met | 0.676; 0.021 → 0.379 → 0.371 met | 0.523; 0.015 → 0.260 → 0.253 met |
| islets | ≤ 0.562 | 0.114; 0.821 → 0.310 → 0.270 met | 0.176; 0.886 → 0.283 → 0.284 met | 0.117; 0.884 → 0.309 → 0.331 met |
| teeth | 0.953 to 2.382 | 2.049; 3.246 → 2.447 → 2.299 met | 2.181; 3.188 → 2.568 → 2.448 **missed** | 2.142; 3.335 → 2.557 → 2.417 **missed** |
| ponds | ≤ 0.253 | 0.103; 0.257 → 0.173 → 0.162 met | 0.088; 0.443 → 0.195 → 0.196 met | 0.146; 0.328 → 0.254 → 0.238 met |
| notches | 0.943 to 2.356 | 1.882; 3.221 → 2.203 → 2.087 met | 1.810; 3.130 → 2.256 → 2.091 met | 1.941; 3.239 → 2.396 → 2.311 met |
| winding | 1.418 to 2.216 | 1.627; 2.086 → 1.815 → 1.782 met | 1.657; 2.265 → 1.819 → 1.769 met | 1.615; 2.147 → 1.833 → 1.793 met |
| land slope 50 % | ≥ 0.00219, no further from it than the older form | 0.00062; 0.00669 → 0.00229 → 0.00230 met | 0.00043; 0.00617 → 0.00152 → 0.00157 **missed** | 0.00087; 0.00730 → 0.00315 → 0.00319 met |
| land slope 90 % | ≥ 0.01864 / 0.01695 / 0.02192 | 0.015; 0.019 → 0.022 → 0.021 met | 0.011; 0.017 → 0.018 → 0.017 met | 0.019; 0.022 → 0.025 → 0.025 met |
| steep on tile edges, all, land | ≤ 1.1 | 0.983; 0.991 → 0.982 → 0.972 met | 1.055; 1.054 → 1.055 → 1.058 met | 1.032; 1.028 → 1.016 → 1.017 met |
| steep on own outlines, interior, land | ≤ 1.1 | 1.259; 1.177 → 1.083 → 1.054 met | 1.310; 1.214 → 1.127 → 1.110 missed as today | 1.212; 1.156 → 1.140 → 1.092 met |
| spectrum at d, land | within 0.08 | 0.072; 0.125 → 0.072 → 0.041 met | -0.00776; 0.057 → 0.040 → 0.079 met | 0.080; 0.032 → 0.058 → 0.072 met |
| spectrum at d/2, land | within 0.08 | 0.029; -0.013 → -0.016 → -0.034 met | 0.029; -0.036 → 0.00115 → -0.011 met | 0.049; -0.00731 → 0.00932 → 0.018 met |
| spectrum slope 56-470 km, land | ≥ 3.036 / 3.02 / 3.038 | 3.926; 3.493 → 3.548 → 3.540 met | 4.025; 3.517 → 3.796 → 3.718 met | 4.042; 3.592 → 3.629 → 3.573 met |
| steep on tile edges, all, sea | ≤ 1.1 | 1.059; 1.053 → 1.047 → 1.051 met | 1.028; 1.022 → 1.023 → 1.024 met | 1.032; 1.034 → 1.034 → 1.033 met |
| steep on own outlines, interior, sea | ≤ 1.1 | 0.506; 0.513 → 0.583 → 0.577 met | 0.478; 0.499 → 0.532 → 0.528 met | 0.560; 0.588 → 0.622 → 0.605 met |
| spectrum at d, sea | within 0.08 | 0.058; 0.049 → 0.068 → 0.070 met | 0.070; 0.056 → 0.076 → 0.076 met | 0.066; 0.067 → 0.086 → 0.090 **missed**, was met |
| spectrum at d/2, sea | within 0.08 | 0.029; 0.00168 → 0.00834 → 0.00701 met | 0.015; -0.019 → 0.00160 → 0.00073 met | 0.044; -0.00254 → 0.00813 → 0.00712 met |
| spectrum slope 56-470 km, sea | ≥ 3.118 / 3.11 / 3.054 | 4.096; 3.718 → 3.751 → 3.734 met | 4.102; 3.602 → 3.736 → 3.725 met | 4.046; 3.611 → 3.653 → 3.634 met |
| lowest 1 % [m] | ≤ -6278 / -7186 / -6083 | -5972; -6634 → -6210 → -6192 **missed**, was met | -6467; -7594 → -6720 → -6702 **missed**, was met | -5881; -6499 → -6157 → -6126 met |
| highest 1 % [m] | ≥ 4314 / 4734 / 5059 | 4239; 4440 → 4453 → 4294 **missed**, was met, met in 8i | 4817; 5043 → 4985 → 4774 met | 4867; 5155 → 5071 → 4952 **missed**, was met, met in 8i |
| false relief, share of the globe | ≤ 0.005 | 7.1e-06; 0.010 → 0.010 → 7.1e-06 met | 1.6e-05; 0.017 → 0.017 → 1.6e-05 met | 0; 0.00868 → 0.00868 → 0 met |
| land: roughness of 50 % [m] | printed | 12.6; 181 → 54.2 → 54.7 | 9.989; 179 → 41.0 → 42.1 | 21.5; 204 → 82.8 → 82.5 |
| land: roughness of 90 % [m] | printed | 174; 311 → 361 → 339 | 191; 335 → 352 → 339 | 314; 428 → 532 → 518 |
| sea: roughness of 50 % [m] | printed | 57.1; 273 → 151 → 150 | 58.3; 350 → 137 → 136 | 48.5; 258 → 124 → 121 |
| sea: roughness of 90 % [m] | printed | 582; 610 → 767 → 759 | 544; 614 → 749 → 742 | 536; 548 → 728 → 719 |
| land share | printed | 0.285; 0.290 → 0.286 → 0.287 | 0.329; 0.330 → 0.329 → 0.330 | 0.298; 0.302 → 0.299 → 0.299 |
| one-pixel islands | printed | 29.0; 226 → 75.0 → 71.0 | 28.0; 180 → 57.0 → 50.0 | 22.0; 182 → 73.0 → 69.0 |

Seeds 1 to 3 with today's texture, information ("8i" stands for nothing here, today is printed twice):

| row | limit | seed 1: base; today → today → below the tops | seed 2 | seed 3 |
|---|---|---|---|---|
| land: roughness of 10 % [m] | 9.16 to 36.64 | 5.151; 143 → 143 → 141 **missed** | 4.213; 103 → 103 → 102 **missed** | 2.939; 123 → 123 → 122 **missed** |
| land: even | ≥ 8.188 | 50.4; 2.614 → 2.614 → 2.355 **missed** | 37.2; 2.790 → 2.790 → 2.646 **missed** | 74.0; 2.696 → 2.696 → 2.562 **missed** |
| land: patchy | ≥ 0.4494 | 0.827; 0.297 → 0.297 → 0.271 **missed** | 0.716; 0.262 → 0.262 → 0.249 **missed** | 0.792; 0.290 → 0.290 → 0.277 **missed** |
| sea: roughness of 10 % [m] | 14.14 to 56.57 | 5.335; 180 → 180 → 179 **missed** | 2.129; 182 → 182 → 179 **missed** | 1.430; 191 → 191 → 190 **missed** |
| sea: even | ≥ 8.993 | 70.3; 2.682 → 2.682 → 2.603 **missed** | 260; 3.165 → 3.165 → 3.139 **missed** | 371; 2.953 → 2.953 → 2.865 **missed** |
| sea: patchy | ≥ 0.5753 | 0.842; 0.276 → 0.276 → 0.272 **missed** | 1.060; 0.332 → 0.332 → 0.330 **missed** | 0.997; 0.296 → 0.296 → 0.295 **missed** |
| flat share of land | 0.139 to 0.5562 | 0.498; 0.014 → 0.014 → 0.014 **missed** | 0.645; 0.024 → 0.024 → 0.025 **missed** | 0.645; 0.019 → 0.019 → 0.019 **missed** |
| islets | ≤ 0.562 | 0.150; 0.721 → 0.721 → 0.644 **missed** | 0.108; 0.994 → 0.994 → 0.911 **missed** | 0.220; 0.996 → 0.996 → 0.985 **missed** |
| teeth | 0.953 to 2.382 | 2.111; 3.160 → 3.160 → 2.865 **missed** | 2.228; 4.314 → 4.314 → 4.102 **missed** | 2.322; 3.585 → 3.585 → 3.515 **missed** |
| ponds | ≤ 0.253 | 0.137; 0.280 → 0.280 → 0.249 met | 0.118; 0.668 → 0.668 → 0.631 **missed** | 0.108; 0.347 → 0.347 → 0.309 **missed** |
| notches | 0.943 to 2.356 | 2.034; 3.249 → 3.249 → 3.101 **missed** | 1.885; 4.213 → 4.213 → 4.006 **missed** | 2.141; 3.551 → 3.551 → 3.496 **missed** |
| winding | 1.418 to 2.216 | 1.748; 2.182 → 2.182 → 2.098 met | 1.739; 2.739 → 2.739 → 2.667 **missed** | 1.776; 2.387 → 2.387 → 2.314 **missed** |
| land slope 50 % | ≥ 0.00219, no further from it than the older form | 0.00101; 0.00750 → 0.00750 → 0.00740 met | 0.00051; 0.00577 → 0.00577 → 0.00570 met | 0.00049; 0.00633 → 0.00633 → 0.00628 met |
| land slope 90 % | ≥ 0.02173 / 0.01615 / 0.01821 | 0.018; 0.022 → 0.022 → 0.021 **missed**, met in today | 0.011; 0.016 → 0.016 → 0.015 **missed** | 0.014; 0.018 → 0.018 → 0.018 **missed**, met in today |
| steep on tile edges, all, land | ≤ 1.1 | 1.033; 1.045 → 1.045 → 1.044 met | 1.057; 1.044 → 1.044 → 1.050 met | 0.986; 0.995 → 0.995 → 0.990 met |
| steep on own outlines, interior, land | ≤ 1.1 | 1.125; 1.103 → 1.103 → 1.057 met | 1.333; 1.208 → 1.208 → 1.213 missed as today | 1.343; 1.254 → 1.254 → 1.242 missed as today |
| spectrum at d, land | within 0.08 | 0.021; 0.031 → 0.031 → 0.032 met | 0.122; 0.096 → 0.096 → 0.098 missed as today | 0.151; 0.098 → 0.098 → 0.096 missed as today |
| spectrum at d/2, land | within 0.08 | 0.016; -0.035 → -0.035 → -0.031 met | 0.058; -0.00975 → -0.00975 → -0.014 met | 0.029; -0.026 → -0.026 → -0.027 met |
| spectrum slope 56-470 km, land | ≥ 3.252 / 3.042 / 3.123 | 3.979; 3.759 → 3.759 → 3.699 met | 4.053; 3.525 → 3.525 → 3.513 met | 4.033; 3.591 → 3.591 → 3.548 met |
| steep on tile edges, all, sea | ≤ 1.1 | 1.037; 1.037 → 1.037 → 1.041 met | 1.036; 1.039 → 1.039 → 1.035 met | 1.055; 1.053 → 1.053 → 1.050 met |
| steep on own outlines, interior, sea | ≤ 1.1 | 0.638; 0.660 → 0.660 → 0.637 met | 0.659; 0.666 → 0.666 → 0.656 met | 0.519; 0.540 → 0.540 → 0.530 met |
| spectrum at d, sea | within 0.08 | 0.044; 0.053 → 0.053 → 0.052 met | 0.054; 0.053 → 0.053 → 0.053 met | 0.050; 0.049 → 0.049 → 0.049 met |
| spectrum at d/2, sea | within 0.08 | 0.022; -0.016 → -0.016 → -0.018 met | 0.040; 0.00116 → 0.00116 → 0.00148 met | 0.023; -0.00947 → -0.00947 → -0.00899 met |
| spectrum slope 56-470 km, sea | ≥ 3.085 / 3.162 / 3.058 | 4.011; 3.600 → 3.600 → 3.589 met | 4.070; 3.750 → 3.750 → 3.744 met | 4.029; 3.676 → 3.676 → 3.675 met |
| lowest 1 % [m] | ≤ -6136 / -6019 / -6632 | -5924; -6537 → -6537 → -6426 met | -5829; -6388 → -6388 → -6328 met | -6111; -7081 → -7081 → -6988 met |
| highest 1 % [m] | ≥ 4582 / 3671 / 4825 | 4294; 4477 → 4477 → 4299 **missed**, worse | 3465; 3390 → 3390 → 3464 missed as today | 5002; 5163 → 5163 → 4919 met |
| false relief, share of the globe | ≤ 0.005 | 7.7e-07; 0.013 → 0.013 → 7.7e-07 met | 1.5e-06; 0.00716 → 0.00716 → 1.5e-06 met | 0; 0.011 → 0.011 → 0 met |
| land: roughness of 50 % [m] | printed | 26.8; 206 → 206 → 201 | 12.0; 167 → 167 → 165 | 11.9; 178 → 178 → 175 |
| land: roughness of 90 % [m] | printed | 259; 375 → 375 → 333 | 157; 287 → 287 → 270 | 218; 331 → 331 → 313 |
| sea: roughness of 50 % [m] | printed | 29.8; 260 → 260 → 253 | 57.8; 266 → 266 → 261 | 44.4; 305 → 305 → 295 |
| sea: roughness of 90 % [m] | printed | 375; 483 → 483 → 466 | 554; 575 → 575 → 563 | 530; 565 → 565 → 545 |
| land share | printed | 0.273; 0.278 → 0.278 → 0.278 | 0.313; 0.315 → 0.315 → 0.315 | 0.303; 0.307 → 0.307 → 0.307 |
| one-pixel islands | printed | 28.0; 154 → 154 → 153 | 38.0; 216 → 216 → 212 | 33.0; 182 → 182 → 178 |

## 8k. Piece e: the coast's cross-section, both sides: text for the checkpoint, nothing built (2026-12-31)
**Decided (owner, 31 Dec): not built here; it comes with the plate rules.**
Measured unless marked **[e]** estimated, **[g]** guessed or **[p]** published. Seeds 1 to 3 and 401 to 406; 407 to 409 not made. The numbers of the new form come from trial scripts and a trial build that were not reviewed and are not in the repository; the trial went through all steps (texture, erosion) on nine seeds and on Earth's map. Its emulation of 8j's base agrees with the saved maps to 5 m in the highest 1 %. **All nine seeds were seen while the form was chosen,** so only 407 to 409 can surprise.

**In one paragraph.** At sea the piece works: our worlds have the crust of a shelf, but it lies 250 to 800 m deep; filled up to Earth's depth, the shelf goes from 1 % of the globe to about 4 (Earth 5.4), and the drop at the coast gets mostly a quarter to a third smaller than today (seed 2: a tenth). On land it hardly helps: the highest 1 % rises by 3 to 68 m against 8j. **The advisor's deciding row can't be reached, not even with a cliff at every coast.** The price at sea: the shelf pushes water away, and holding the water exactly makes the mid-ocean ridges 220 to 340 m deeper.

**1. The sea side today.**

| | Earth (ETOPO) | today | 8j |
|---|---|---|---|
| 0 to −200 m, % of the globe | **5.4** | 0.9 to 1.4 | 0.5 to 0.9 |
| −200 to −1000 m | 3.2 | 2.5 to 3.8 | 2.6 to 4.4 |
| distance from the coast to −200 m: quarter / middle / three quarters [km] | 28 / 77 / 216 | 0 / 0 to 19 / 26 to 28 | 0 / 0 / 16 to 26 |
| drop across the coast, per 28 km: middle / 90 % [m] | 87 / 625 | 425 to 654 / 2160 to 3149 | 819 to 1011 / 2931 to 3627 |

*0 km* means that the first sea pixel is already below −200 m. The break on Earth's wide shelves (over 75 km): middle −156 m, a quarter each beyond −92 and −270 (the knee of the profile; high latitudes, once under ice, included).

*Which margins are wide.* Published: passive 88 km, active 31 km (Harris et al. 2014, Marine Geology 352, 4, **[p]**; **not read in the original, quoted by others**); the continental slope is about 41 km wide, 46 passive and 36 active (same source, read on the page of its data set, bluehabitats.org). A negative correlation of width with active margins: Harris & Macmillan-Lawler (2016, abstract). Along the Americas tectonics decides first, by sediment thickness and earthquakes in the hinterland (Geomorphology 2023, doi:10.1016/j.geomorph.2023.108729, abstract). Break at 120 to 140 m in textbooks. My own count on ETOPO with Bird's (2003) boundaries: within 300 km of a convergent one the middle width is 36 km, farther than 500 km from any boundary 120 km. With the age of the sea floor beside it the width of quiet margins doesn't grow (98 / 56 / 77 / 99 km for 40 to 80 / to 120 / to 160 / older).

*What the plate history knows.* Crust type, piece, height, age.
- 4.3 to 7.3 % of the globe is **continental crust under water**, in the middle 255 to 783 m deep: thinned crust of 29 to 33 km without the sediment that fills it on Earth. That is our shelf.
- It lies at the right margins already: 40 to 51 % of all coast edges have it on the same piece (quiet), 2 to 4 % on another. So **no rule by kind of margin is needed**, and none by age.
- **About half of the coast (47 to 58 %) has no such crust:** land stands directly beside sea floor 5 to 6 km deep. On Earth a wedge of sediment lies there; the history doesn't know one. In the trial the middle width is 28 to 56 km on quiet and 28 to 39 km on other margins; Earth's 120 is out of reach without new crust.

**2. The land side, taken apart** (highest 1 %, m):

| seed | tiles | blended among land alone | with the sea too (before any holding) | 8j base | 8j final | limit |
|---|---|---|---|---|---|---|
| 1 | 4607 | 4360 | 4237 | 4294 | 4274 | 4582 |
| 2 | 3873 | 3717 | 3188 | 3465 | 3474 | 3671 |
| 3 | 5060 | 5011 | 4968 | 5002 | 4966 | 4825 |
| 401 | 5635 | 5530 | 5439 | 5504 | 5358 | 5408 |
| 402 | 3656 | 3607 | 3540 | 3560 | 3721 | 3701 |
| 403 | 4815 | 4740 | 4292 | 4489 | 4393 | 4571 |
| 404 | 4281 | 4258 | 4115 | 4239 | 4294 | 4314 |
| 405 | 5004 | 4911 | 4725 | 4817 | 4774 | 4734 |
| 406 | 5338 | 5159 | 4832 | 4867 | 4952 | 5059 |

- **The sea is only part of it:** it takes 43 to 529 m, neighbouring lower land 23 to 247 m; the holding gives back 20 to 277 m. **My sentence in 8j, "the cause is the blend at the coast", was too simple.**
- *Why it hurts us and not Earth:* 28 to 73 % of our highest tiles touch the sea, on Earth 1 %. That comes from the plate rules, not from this step.
- *Making the change at the coast steeper* (the simplest way) is the wrong one: it gains 9 to 121 m in the base (seeds 1, 403) and makes the drop at the coast 20 to 36 % larger (969 and 1073 m → 1176 to 1421).

**3. The form (one, for both sides).** Today a coast is a mean of land and deep sea. The new one looks up how far a pixel is from the edge between them (from the same weights, in km) and follows a profile:
1. *Shelf.* Continental crust under water with land beside it is raised to −63 m (mean of Earth's 0 to −200 m) where it lies deeper. Farther out it stays.
2. *Sea.* From the coast down to the shelf's depth over 20 km; then the slope, 41 km wide **[p]**. At a coast on the deep sea the shelf is a bench of these 20 km (published 31 for active margins; 20 because of the water, **[choice]**).
3. *Land.* From 0 at the coast to the full height of the land tiles within 30 km **[choice]**: 60 km cost seed 403 168 m in the base; 20 gain at most 23 and make the drop a third larger or more. The coast lies on the tile's edge and no longer inside the land.
4. *Volumes.* On land as 8j. At sea the same power, but only below −130 m, so that the shelf isn't pushed down again.
5. *Texture on the shelf.* Relief from the raised tiles, and the highs on the shelf held down as the lows on land are (L 0.556, **not measured at sea [assumption]**; to be measured on Earth before the freeze, as in 8i). Without this teeth and notches were 2.4 to 2.9.
6. *No sea:* the profile falls away and the blend of today is left (tried, equal to 1e-11 m).

**Why one piece and not two.** The two sides share the strip and the two volumes. The land side alone makes higher cliffs; the sea side alone leaves the land lowered. One form, one round, **but two deciding rows, read separately,** so that one can't hide the other.

**4. Limits (from Earth, fixed now) and expected numbers [e]** (= the trial). All rows of 8j stay, none wider.

*Deciding, land* (advisor, question 435, as written): highest 1 % at its limit on 3 and 401 to 406; nowhere lower than 8j; false relief ≤ 0.005.

| | 1 | 2 | 3 | 401 | 402 | 403 | 404 | 405 | 406 |
|---|---|---|---|---|---|---|---|---|---|
| limit | (4582) | (3671) | 4825 | 5408 | 3701 | 4571 | 4314 | 4734 | 5059 |
| 8j | 4274 | 3474 | 4966 | 5358 | 3721 | 4393 | 4294 | 4774 | 4952 |
| expected | 4311 | 3495 | 4980 | **5382** | 3724 | **4461** | **4307** | 4809 | **4980** |
| a cliff at every coast (trials with a bench of 30 km) | | | | 5373 | | 4536 | | | 4996 |
| narrower blend everywhere (σ 0.20 for 0.25) | | | | 5435 | | 4501 | | | 5024 |
| both | | | | | | 4607 | | | 5047 |

- **Expected: not met,** short by 26, 110, 7 and 79 m. The second half (nowhere lower) and the false relief (at most 1.3e-5) are met on all nine, but by as little as 3 m on 402.
- **Even cliffs don't reach it** (drop at the coast, middle: 710 to 823 m instead of 373 to 429). With both means together 406 still misses by 12 m, and the narrower blend brings the tiles' own outlines back (401: 1.19 → 1.33, seed 1: 1.06 → 1.14, limit 1.10, against 8i). (401 with σ 0.20 is from a trial without point 5.)
- I propose to leave the row as it is and to expect the miss.

*Deciding, sea* (proposed): **0 to −200 m between half and twice Earth's share, 2.7 to 10.8 % of the globe, on every judged seed.** Expected 4.1 / 3.9 / 4.5 on seeds 1 to 3, 3.8 to 5.3 on the others: met; today and 8j missed. Like the row of 8j it is nearly met by construction; what is open is whether texture and erosion leave the shelf under water.

| new rows | Earth | limit | today, 1 / 2 / 3 | expected, 1 / 2 / 3 | other six |
|---|---|---|---|---|---|
| middle distance to −200 m [km] | 77 | ≥ 38 | 0 / 19 / 0 | 28 / 39 / 53: 1 **missed**, 2 open | 28 to 47, five missed |
| drop at the coast, middle [m per 28 km] | 87 | ≤ 174 | 654 / 425 / 534 | 421 / 389 / 372 **missed**, better | 362 to 429 |
| the same, 90 % | 625 | ≤ 1250 | 3149 / 2160 / 2707 | 2520 / 1903 / 2045 **missed**, better | 1916 to 2271 |

*Old rows,* 8j → expected, seeds 1 / 2 / 3:

| row | limit | 8j | expected |
|---|---|---|---|
| ponds | ≤ 0.253 | 0.246 / 0.179 / 0.243 | 0.21 / 0.14 / 0.20 met, on all nine |
| islets | ≤ 0.562 | 0.26 / 0.30 / 0.45 | 0.37 / 0.41 / 0.42 met, more than in 8j |
| teeth | ≤ 2.382 | 2.40 / 2.45 / 2.66 | 2.49 / 2.52 / 2.44 missed |
| notches | ≤ 2.356 | 2.36 / 2.27 / 2.50 | 2.50 / **2.37** / 2.33: 1 missed, **2 missed, was met**, 3 met |
| land slope 50 % | ≥ 0.00219 | 0.0038 / 0.0017 / 0.0018 | 0.0034 / 0.0017 / 0.0017, 2 and 3 missed |
| land slope 90 % | ≥ 0.0217 / 0.01615 / 0.0182 | 0.0244 / 0.0163 / 0.0202 | 0.0237 / **0.0161** / 0.0195: 2 **missed by a hair, was met** |
| lowest 1 % [m] | ≤ −6136 / −6019 / −6632 | −6126 / −6151 / −6351 | −6201 / −6204 / −6426: **1 met again**, 3 missed |

**Missed old rows of 27, 8j → expected:** 4 → 3, 5 → 7, 6 → 5; 401 to 403: 2 → 2, 1 → 3, 4 → 7; 404 to 406: 2 → 6, 4 → 4, 3 → 5. **All in all more misses than 8j (31 → 42 of 243).** New ones are mostly notches, teeth and the tiles' own outlines, just beyond their limits. Expected verdict: **not passed.**

*Earth's own map in this form* (8j → new; ETOPO): shelf 3.1 → 6.0 % (5.4), middle width 28 → 97 km (77), drop at the coast 209 → 114 m (87), ponds 0.42 → 0.31 (0.20), teeth 2.89 → 2.80 (1.91), notches 2.59 → **2.82** (1.89), highest 1 % 3239 → 3240 m (3322).

**5. What fights.**
1. *Shelf against exact water.* Shelf, bench and slope take the place of deep water. The rest of the sea has to hold it: the power at sea goes from 0.89 to 0.96 down to **0.53 to 0.70**, the ridges get 216 to 337 m deeper (8j 36 to 58), the deep floor 32 to 97 m. The share between −1000 and −3000 m falls (seed 1: today 6.3, new 3.6; tiles 4.3; Earth 9.1). By a plain factor it would be about 4 %, some 200 m on the deepest floor **[e]**.
2. *Shelf against ranges.* Moving the coast 10 km inland would halve little of this and costs seed 2 58 m in the base: it would then be lower than 8j.
3. *Shallow sea against islets and notches.* Texture lifts 0.5 to 0.7 % of the globe out of the shelf (8j 0.2). The land grows by 0.6 to 1.1 % of the globe against 8j (seeds 1 to 3: 28.4 / 32.2 / 31.2; tiles 27.7 / 31.9 / 30.8). On seed 1 the erosion filled part of a shallow inland sea and made it land; that must be understood in the building.
4. *Ranges against slopes:* a full height within 30 km leaves the steepest land as steep as today.

**6. Little water, and none** (bases of seeds 1 to 3, level solved on the tiles, volumes exact in every case):

| water | 0 to −200 m, tiles → new [%] | power land / sea | left over at sea | false relief, land / sea [%] |
|---|---|---|---|---|
| 0.1 × | 2.6 to 4.7 → 6.2 to 7.0 | 0.80 to 0.84 / 0.50 | **1.11 to 1.15** | 0 / **6.9 to 13.8** |
| 0.5 × | 0.4 to 1.1 → 3.1 to 3.8 | 0.77 to 0.82 / 0.50 | 1.02 | 0 / 0 |
| 1.2 × | 1.4 to 3.6 → 7.8 to 9.3 | 0.70 to 0.77 / 0.50 to 0.60 | 1.00 to 1.01 | 0 / 0 |
| 1.5 × | 1.6 to 2.1 → 5.7 to 6.8 | 0.50 / 0.74 to 0.83 | none | 0.1 to **1.2** / 0 |
| 2 × | 0.1 → 1.8 to 3.1 | 0.50 / 0.82 to 0.90 | none | 0.2 to 0.5 / 0 |

These were made with a bench of 30 km and the slope wholly outside the shelf, which push away more water than the form above. For the form I add **one rule, not tried:** where more than 2 % would be left over at sea, the shelf's filling and the bench are made smaller by one number until 2 % are left; `remap.json` gives it. Without sea nothing changes. *Known limit:* with land under 5 % of the globe today's factor comes back, as in 8j.

**7. Seed 403, land spectrum at the tile's width:** the cause did not show. The new base has 0.05, with texture 0.17 (8j 0.13), with every variant between 0.17 and 0.18. So it stays with the texture, and gets worse. No search was made.

**8. Seeds.** Judged 1 to 3; 401 to 406 beside them; new **407, 408, 409** (no use found in the work folders' documents, tools, cases and outputs), made only after the freeze. The first-line rule as before, and in addition: a row that today's map meets and the new one misses on two of the new three goes into the first line too (8j showed the gap).

**Price [g]:** 1 to 1.5 h at 2 threads, nice 19, with tests, L at sea measured on Earth, and the review (medium). Machine time in it about 15 minutes, no run above 5. Trial key, off; `generate --fine` unchanged.

**Picture:** `docs/figures/P10/g2/coast_section_trial.jpg`. Rows: seeds 3, 404 and 1, today, 8j, trial, and a coast of Earth. The trial has a pale shelf along many coasts, but patchy and as wide as one tile; Earth's is a joined band. The ranges look the same as in 8j. Below, the middle height by the distance from the coast: at sea the trial stays near Earth for about 50 km and then drops far more steeply and deeply; on land all three rise to 1000 m within 60 km, Earth to 200.

**For the coordinator:**
1. *Is the shelf worth ridges 220 to 340 m deeper?* The other ways: a narrower bench and slope (15 and 30 km, coast 5 km inland: ridges 149 to 200 m deeper, the 90 % drop a quarter larger); no bench at coasts on the deep sea; or the sea level rises with the filling, which breaks "water exact with this coastline".
2. *Is it right to build although the deciding row for the land is expected to fail?* My advice: yes for the sea side, with the land row kept and its miss written beforehand. If the highest 1 % is what the piece is for, then no: its cause lies in where the plate rules put the high tiles.
3. *Are the sea's deciding row and the three new rows right,* with the misses on two of them expected?

## 9. Questions for the owner (at this checkpoint; question 120 in `docs/progress.md`)

1. The raster's bounds (section 2): f = 0 (no invented extremes; hexagonal plateaus at local peaks until steps b–c), free
   (Tobler's surface; troughs around islands, extremes ±10 km), or a value between?
2. The belt-age factor of step b: g = 1 (age only through height), or an explicit Earth fit over six orogens (section 3)?
3. Uplift as "what keeps the cell means" (section 4): accepted as the meaning of uplift in a remap?
4. K: no paper read gives K for n = 1. Fit one K on Earth (ETOPO's own moment through steps a–c must reproduce ETOPO's spread
   of heights within cells; drainage density and Hack's exponent as checks), logged in `docs/tuning.md` (section 4)?
5. Closed basins: none by default in the first pass (only listed points), as proposed?
6. Crust type of Earth's moment from the −1500 m contour (section 6), or fetch a crust map (CRUST1.0)?
7. Braun & Willett (2013) could not be opened (doi:10.1016/j.geomorph.2012.10.008); the algorithm is taken from the author's
   restatement in Braun & Deal (2023). Enough, or can you supply the paper?
