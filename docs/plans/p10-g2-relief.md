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

**Synthesis.** Sum of octaves of 3-D gradient noise evaluated at the pixel's unit vector (no seam, no pole distortion), each
octave a seeded random rotation of one lattice, octave amplitude falling by 2^−H per doubling of frequency so that the field's
spectrum has slope β = 2H + 2 **[earth]** (land and sea separately). Octaves from the cell scale down to the pixel scale (three
to four octaves). The noise is then made zero-mean in every cell region (subtract the region's area mean), so step b keeps the
means. Checked: the spectrum of the noise alone measured with the same tool gives back β within the patch spread (test and
record).

**Amplitude by setting.** σ(x) = σ_type(z̄) · g(t_belt), with z̄ the raster height and type continental / oceanic:

- σ_type(z̄) **[earth]**: the RMS of ETOPO5's own detail in the same band (ETOPO5 minus its raster through steps a on a
  level-5 moment of ETOPO) in bins of z̄, for land and for sea floor separately. This ties roughness to height (high ground is
  rough, shields and abyssal plains are smooth), measured on Earth, not chosen.
- g(t_belt): the belt-age factor. **Proposal:** g = 1 (the age acts only through the height, which the history already lowers
  with τ = 100 Myr). **Alternative, needs a ruling:** an explicit factor fitted on ETOPO over orogens of known age (Himalaya,
  Andes, Alps young; Urals, Appalachians, Caledonides old), which needs a source for each belt's age and a box for each belt —
  a small Earth calibration of six numbers, with the risk that height and age are not separable on Earth's few belts.

## 4. Step c: erosion, drainage, lakes

**Stream power, implicit** (Braun & Willett 2013, as restated by Braun & Deal 2023 §5 **[source]**): ∂h/∂t = U − K A^m S^n.
On the fine grid: receivers by steepest descent among the 8 neighbours (great-circle distances; longitude wraps; at the first
and last row the neighbours across the pole), the stack from the outlets (receivers before donors), the drainage area A in m²
accumulated in reverse stack order from the exact pixel areas (× rain in step e), then the implicit update in stack order:
n = 1: h_i = (h_i⁰ + F h_r)/(1 + F), F = Δt K A_i^m / Δx; n ≠ 1: Newton–Raphson (eqs. 24–26). Unconditionally stable.

- **Outlets:** sea pixels (below sea level and joined to the world ocean) and kept closed basins (below). They do not erode.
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
- **Hillslope diffusion** ∂h/∂t = D ∇²h, implicit (backward Euler, the same five-point form as step a), D = 4.5 × 10⁻³
  m² a⁻¹ **[source]** (median of the 114 sites of Richardson et al. 2019, Table DR1; Fernandes 1994 Table I: 4.4 × 10⁻⁴ to
  3.6 × 10⁻² m² a⁻¹). Expected: negligible at 28 km (D T / Δx² ≈ 6e-5 for T = 10 Myr); built because SPEC asks for it and
  for finer grids; its effect is reported, not tuned. The aridity dependence (D from 4.2 to 87 cm² a⁻¹) is for step e.
- **Depression filling:** the surface of Planchon & Darboux (2002, properties (A)–(C)) **[source]**, computed by Barnes et al.
  (2014) Priority-Flood+ε (Alg. 3) with a total order (ties by an insertion counter, so deterministic), ε one ulp of
  f64 (the paper's choice). Each erosion step routes on the filled surface; the raw surface is what is eroded.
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
| 14 time budget | history + remap within 10 h at 8 threads (expected minutes) |

## 8. Measured so far (step a)

Worlds of seeds 1–3 (`toyclim world generate --seed N`, default settings, 500 Myr, level 5; 122 / 89 / about 100 s on 2
threads), remapped at 0.25° on 2 threads (`toyclim world remap worlds/plates_sN`), 200 sweeps:

| | seed 1 | seed 2 | seed 3 |
|---|---|---|---|
| wall time of step a [s] (bounds off; f = 0 a few seconds more) | 5.6 | 5.5 | 5.7 |
| largest |region mean − cell value| [m], f = 0 | 9.5e-11 | 8.1e-11 | 1.7e-10 |
| largest change in the last sweep [m] (free / f = 0) | 3.4 / 4.1 | 2.6 / 4.8 | 3.2 / 8.3 |
| largest excess over the bounds after the last restoring [m], f = 0 | 0.019 | 0.077 | 0.076 |
| extremes of the moment [m] | −5760 / 5843 | −5565 / 6038 | −5900 / 5703 |
| extremes of the raster [m]: free / f = 0.25 / f = 0 | −10367 / 11547; −8658 / 8734; −5760 / 5843 | −9111 / 9816; −8448 / 8934; −5565 / 6038 | −9514 / 10753; −8792 / 8590; −5900 / 5703 |
| sea floor deeper than the moment's deepest cell, free | 9.8 % | 8.6 % | 9.3 % |
| land fraction: history's map (0.5°, nearest cell) / raster free / f = 0.25 / f = 0 | 0.272 / 0.277 / 0.277 / 0.280 | 0.304 / 0.306 / 0.307 / 0.311 | 0.290 / 0.292 / 0.293 / 0.296 |

The land fraction of the raster is not the history's: the coastline moves where a smooth surface crosses 0. Step d re-solves
the sea level for the world's water (row 2's water is kept, the land fraction is reported).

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
