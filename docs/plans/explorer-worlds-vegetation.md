# Plan: climate explorer, live planet view, world generator, vegetation feedback

Draft of 2026-12-07, written for the owner. It answers the owner's request of 2026-12-07 and
the answers to the first brainstorm:

1. The viewer work that needs no new physics may start now. The rest is planned here in
   detail.
2. The viewer stays in Godot.
3. Climate classes use a plain-language legend over Köppen, with similar classes in similar
   colours.

New requests in the same message:

- a **live planet view**: relief as seen from space, with forests, deserts and mountains;
- a **continent generator** for alternative Earths and exoplanets, whose maps are the model's
  initial condition;
- **vegetation–climate feedback**, with different starting states (forest everywhere,
  desert everywhere), since the two can end in different climates.

> **Status (2026-12-07):** the owner accepted this plan (answers in section 6) and SPEC.md
> now holds it: §9.1 (order), §9.4.10 and milestone PV, P9 (V0/V1/V2) and P10. **Where
> this plan and SPEC.md differ, SPEC.md wins**; the acceptance criteria are SPEC.md's. The
> text below is kept as written for the ruling, so "draft" and "needs a ruling" describe the
> state before 2026-12-07.

As written for the ruling: nothing here changed SPEC.md, and three parts of the plan
collided with its text (section 6):

- **Vegetation dynamics are a non-goal** (§1). §9.4.5 says "no prognostic vegetation". Biome
  feedback sits in P11, "needs go-ahead".
- **Terrain generation is P10**: "needs go-ahead; write its own spec first". Section 3 is
  that spec, in draft.
- **The viewer is P9**, after P8. This plan splits it so that the parts needing no physics
  come first.

Citations marked *(from memory)* are not yet checked. Under the project rule, each paper is
fetched and its constants transcribed before anything is implemented from it.

---

## 0. Tracks and order

The work splits into four tracks:

| Track | Content | Depends on | Can start |
|---|---|---|---|
| **V** Viewer | Explorer and Expert modes, maps, timeline, point charts, live planet view | V0 none; V1 an output stream (I/O only); V2 P6b and P8 | **now** (V0, V1) |
| **G** Generator (P10) | plates, isostasy, erosion, rivers, alternative-Earth editing, image import | nothing in the physics | after the owner accepts section 3 |
| **B** Vegetation (new milestone) | prognostic tree/grass/bare fractions, surface parameters from them, start modes | P6b (accepted ocean), the Earth land albedo maps | after the ruling in section 6 |
| **P** Physics milestones | P6b, P7, P8 as in SPEC.md | | as now |

Proposed sequence:

```
now ── V0 ── V1 ───────────────────────────────── V2 (after P6b, P8, B)
now ── P6b ── P7 ── B (vegetation) ── P8 (biomes, rivers, atlas, downscaling)
after section 3 is accepted ── G1 ── G2 ── G3 (── G4 optional)
```

- **Why the vegetation goes before P8.** P8's biome maps, rivers and atlas should describe the
  equilibrium vegetation state, not a fixed one.
- **Why the generator can run in parallel.** It is a tool that writes a heightmap; the model
  already reads one (`[surface] geography`).
- **Threads stay at 16 in total.** Generator work is short CPU jobs. Physics runs keep
  priority.

---

## 1. Viewer (track V)

### 1.1 Principles (from the brainstorm, kept)

- **Two modes.**
  - **Explorer:** about nine named maps with plain legends.
  - **Expert:** today's field list, levels and diagnostics, plus cross-sections later.
  - Every Explorer map has a "show the underlying field" link into Expert.
- **One timeline for every map.**
  - Scales: Now (live model or weather playback), Month, Season (quarters of the orbit, so it
    works on any planet), Year (multi-year mean).
  - An anomaly toggle (against the climatology).
  - A scale that makes no sense for a map is greyed out, not hidden.
  - **A period without all its data is never shown as that period** (owner, 2026-12-17).
    Climate classes, the annual and seasonal means, the vegetation colours and the heat
    chart need every month they average. Missing ones are greyed out and the screen says
    which months the run covers ("this run covers Jan and Feb only"); the planet view then
    uses its neutral land colours. A month counts if its monthly climatology is finite in
    every cell (`month_coverage`). The rule holds for calendars of any length.
  - The ocean map without saved currents is named "Wind push on the sea (no currents
    saved)"; the start page says for each run which months it covers and whether it has
    currents, winds and a weather stream (owner, 2026-12-17).
- **Atlas cartography.**
  - Classed colour scales with isolines.
  - Relief shading under every layer, coastlines, a graticule.
  - A January/July pair view.
  - Temperature actual or reduced to sea level.
  - Projections: globe, equal-area, polar, and substellar coordinates for tidally locked
    worlds.
- **Explain, don't only show.** Detected features are annotated (ITCZ, subtropical highs,
  storm tracks, monsoon reversal, rain shadows, snow line). Captions give numbers in plain
  language.
- **Rust prepares, GDScript displays** (SPEC §7). All products are computed in
  `toyclim-godot`/`toyclim-core`: regridding, climatology products, classes, anomalies.
- **One data file per map** holds classes, colours, units and caption templates. The style
  stays consistent and can be changed without code.

### 1.2 Explorer maps

| # | Map | Content | V-stage |
|---|---|---|---|
| 0 | **Live planet** (default view) | section 2 | V0 diagnostic; B later prognostic |
| 1 | Rainfall | mm/month or mm/yr in classes; Now: mm/h, snow in its own hue; optional convective share | V0 |
| 2 | Temperature | 2 m air, sea surface over ocean; 5 K classes, isotherms, bold 0 °C line; actual or sea-level | V0 |
| 3 | Humidity | Now: relative humidity, dew point on click; climate: aridity index P/PET | V0 relative humidity; P/PET needs a potential-evaporation diagnostic (V1, no physics change) |
| 4 | Ocean currents | arrows or particles coloured warm or cold **relative to the zonal-mean SST at that latitude**; sea-ice edge at its maximum and minimum | V1 Ekman drift (labelled as such); V2 gyres after P6b |
| 5 | Climate classes | plain legend over Köppen (1.3); Whittaker and Holdridge as alternatives | V0 Köppen; others in P8 |
| 6 | Winds | particles at the surface, 850 hPa and 250 hPa; coloured by air temperature against the zonal mean (the heat they carry); climate mode: prevailing winds with arrow width = steadiness, isobars with H/L; side graph of poleward heat transport (atmosphere and ocean) | V1 |
| 7 | Relief and water | elevation tints with hillshade and bathymetry; rivers sized by discharge; lakes; salt flats in dry closed basins; glaciers | V0 relief; V2 rivers and lakes (P8 routing) |
| 8 | Clouds | synthetic satellite view: clouds over the surface, day and night | V0 (merged into map 0 as a toggle) |

### 1.3 Climate-class legend (owner answer 3)

There are 14 plain classes. Each family has one hue and shades within it, so all deserts read
as deserts. Hovering shows the Köppen code; Expert keeps all 30 codes in the Peel et al.
colours.

| Family (hue) | Plain class | Köppen |
|---|---|---|
| Tropical (greens) | Tropical rainforest | Af |
| | Tropical monsoon | Am |
| | Savanna | Aw, As |
| Dry (sand to orange) | Hot desert | BWh |
| | Cold desert | BWk |
| | Hot steppe | BSh |
| | Cold steppe | BSk |
| Temperate (yellow-green to olive) | Mediterranean | Csa, Csb, Csc |
| | Humid subtropical | Cfa, Cwa |
| | Oceanic / highland | Cfb, Cfc, Cwb, Cwc |
| Continental (blue to violet) | Humid continental | Dfa, Dfb, Dwa, Dwb, Dsa, Dsb |
| | Subarctic (taiga) | Dfc, Dfd, Dwc, Dwd, Dsc, Dsd |
| Polar (grey to white) | Tundra | ET |
| | Ice cap | EF |

- **Colour checks.** The palette is checked for colour-vision deficiency, and so that
  neighbouring families do not collide (savanna against hot steppe, for example).
- **Other calendars.** The generalised calendar of `tools/koppen.py` carries over: summer is
  the warm half of the orbit. A planet without seasons gets a legend note.

### 1.4 Point view

- **Climate scale:**
  - a Walter–Lieth climate chart (monthly temperature and rain, dry season shaded);
  - the plain class and the Köppen code;
  - a wind rose, the snow months, and the growing-season length (months above a temperature
    threshold with P/PET above a threshold; the thresholds are labelled).
- **Now:** a meteogram of temperature, rain, wind and cloud for the last days, plus the next
  days if live.
- **Compare:** a second point, or the most similar Earth stations ("climate like
  Lisbon"), using the P8 station set when it exists and the Earth run's grid cells before
  that.

### 1.5 V0: start now, no model change

1. **Mode split and layout.**
   - The Explorer panel (map list, timeline, legend, caption) and the current panel become
     Expert.
   - Pressing a key switches modes. The headless check of M3 keeps passing.
2. **Playback of saved output.**
   - Open a run directory: `meta.json`, `climatology/monthly_*` and `mean_*`, `fields/*`
     snapshots.
   - The timeline offers Month, Season and Year from the climatology, and Now from the
     snapshots (5-day spacing in existing runs; labelled).
   - The live model remains Now when a case is running.
3. **Rust products** (new functions in `toyclim-godot`, data handling only):
   - regrid to the display grid with bicubic smoothing;
   - classed colour mapping from the map definition files;
   - anomaly against the climatology;
   - Köppen classes computed in Rust from the monthly maps (a port of `tools/koppen.py`).
     The port is tested against the Python output on the Earth run: identical classes in
     every cell.
4. **Relief base.**
   - A hillshade from the world's heightmap (ETOPO for Earth, `worlds/*.npy`).
   - Coastlines from the land mask, a graticule.
5. **Maps:** 1, 2, 3 (relative humidity), 5 (Köppen, plain legend), 7 (relief only), 0/8
   (section 2, diagnostic version).
6. **Point view:** the climate chart, the class, and the monthly table.
7. **Projections:** globe and equirectangular (existing), plus equal-area (Mollweide) for the
   atlas look.
8. **Acceptance (proposed):**
   - The headless check passes for an Earth full-physics world and for a saved-run
     playback.
   - Screenshots of every map at Month and Year go to `docs/figures/P9/`. Each is
     opened and described.
   - The owner checks the visuals.

### 1.6 V1: start after V0, output only

1. **Weather stream.**
   - A light output (`[output] weather = { every = "6h", fields = [...] }`): about 10 surface
     fields (tas, precip, prsn, psl, u10, v10, clt, low and high cloud, snw) plus u, v and T
     at 850 and 250 hPa, stored as f16.
   - Size: about 25 MB per field per year at T42.
   - It must be bitwise neutral for the physics; `regress` is run.
2. **Meteogram** in the point view.
3. **Wind particles on the GPU** (Godot shader, wind texture), at three levels, coloured by
   the temperature anomaly the air carries.
4. **Climate wind map:** prevailing direction, steadiness, isobars with H/L markers.
5. **Heat-transport side graph** (atmosphere from the run's diagnostics; ocean from the P6a
   implied transport).
6. **Ocean map**, Ekman drift version, labelled "wind-driven surface drift only (no gyres)".
7. **P/PET.** A potential-evaporation diagnostic (Penman–Monteith reference or the
   Priestley–Taylor form, from the model's own fluxes; the form is chosen with a citation).
   It is a diagnostic, so it does not change the physics.
8. **Annotations, first set:** ITCZ (precipitation maximum by longitude), subtropical highs
   and lows of the mean sea-level pressure, monsoon regions (seasonal wind reversal with a
   rain contrast, following a published definition, e.g. Wang & Ding 2008 *(from memory)*).

### 1.7 V2: after P6b, P8 and track B

- Ocean gyres and boundary currents.
- Rivers and lakes, from P8 routing.
- Downscaled fine maps (P8, labelled "statistically downscaled").
- Whittaker and Holdridge classes.
- Prognostic vegetation in the live planet view.
- Atlas pages (January/July pairs, classes, physical, currents) produced by the viewer and by
  `make_atlas.py` alike.
- Side-by-side planets.
- Generated point descriptions ("travel guide"), built only from the numbers shown.
- The planet set-up panel that writes a schema-2 TOML (already in P9).

---

## 2. Live planet view

**Aim:** the planet as seen from space, in plausible true colour. Oceans, forests, deserts,
mountains, snow, sea ice and clouds, lit by the model's own sun, changing with the seasons.
It is the default Explorer view.

### 2.1 Layers, from the bottom up

1. **Surface colour (albedo-like RGB) per fine pixel.**
   - **Ocean:** deep blue, shallower and greener over shelves (from bathymetry).
   - **Sea ice:** the model's ice fraction, with the edge softened by sub-grid noise.
   - **Land, from the vegetation state.**
     - **Before track B:** a diagnostic biome from the climatology, a coarse mapping from the
       plain classes of 1.3 to forest, woodland, grass, shrub, desert or tundra.
     - **After track B:** the model's tree, grass and bare fractions.
     - Colours: forest dark green; grass and savanna olive to tan, browning in the dry
       season; desert sand to rust (a soil-colour map where one exists, otherwise from
       aridity); tundra brown-green; bare rock above the vegetation line and on steep slopes.
   - **Seasons.** Deciduous forests and grasses brown in the cold or dry season (from the
     monthly climatology). Snow cover is drawn from the model's monthly or live snow,
     downscaled with the snow line on the fine relief (P8 lapse rate; before P8 the model's
     cell value is used, with a fixed lapse rate labelled as such).
   - **Glaciers:** the `glacier` mask.
2. **Relief lighting.**
   - A normal map from the fine heightmap, lit by the model's sun direction.
   - The real terminator, and real seasonal sun angles on any planet (including tidally
     locked worlds and high obliquity).
   - Optional vertical exaggeration, labelled.
3. **Clouds.**
   - The model's low and high cloud fractions drive a cloud texture.
   - Sub-grid detail is procedural noise, advected by the 850 and 250 hPa wind in Now mode
     so that it moves with the weather.
   - The noise only redistributes within the cell: the cell-mean cover is kept, so the
     picture does not invent cloud.
4. **Atmosphere.**
   - A thin limb glow (a cheap single-scattering approximation, tinted by the star's
     temperature).
   - The night side is dark.
5. **Optional overlays:** the map layers of 1.2 at partial opacity.

### 2.2 Scientific care

- **Labels on everything not model output.** The procedural cloud detail, the
  snow-line downscaling and the soil colour are labelled as such. A small "what you see" note
  says which layers are model output.
- **Earth palette by default.** For exoplanets the palette is Earth's, with an optional
  per-world vegetation tint, labelled as an assumption. No pigment chemistry is modelled.
- **Check for Earth.** The Earth view is compared by eye with published true-colour
  composites (e.g. NASA Blue Marble, public domain) for the owner. Nothing is copied into the
  model.

### 2.3 Data needed

| Need | Source |
|---|---|
| Fine heightmap and bathymetry | ETOPO for Earth (already in `reference/raw/etopo5`); the generator (G) for new worlds |
| Soil colour (optional) | for Earth a published soil or background albedo map (to choose; e.g. Houldcroft et al. 2009 *(from memory)*); for generated worlds derived from aridity and lithology hints from G |

---

## 3. World generator (track G, draft spec for P10)

> **2026-12-13:** the stages of 3.3 are revised by
> [p10-tectonic-history.md](p10-tectonic-history.md): G1 becomes a simulated plate history,
> the heightmap import (G3a) is built first, and G4 becomes an optional force balance. That
> file wins where the two differ; the rest of this section stands.

### 3.1 Purpose and outputs

A deterministic generator (seed + parameters → world) for alternative Earths and
exoplanets. Outputs are the model's initial and boundary conditions, written to
`worlds/<name>/`:

- **Fine heightmap and bathymetry** (equirectangular, default 0.25°, 1440 × 720, metres;
  configurable).
- **Derived maps:**
  - land fraction (via the existing `geography.rs`);
  - sub-grid orography variance (for the effective roughness and the orographic drag of
    SPEC §9.8);
  - bare-soil albedo hint (from lithology classes: sand, rock, loam; per band);
  - an optional initial vegetation map (track B).
- **`world.json`:** seed, all parameters, generator version, and hypsometry statistics.
- **A schema-2 world TOML** that references the files and is ready to run.
- **The same world at any resolution.** The fine heightmap is the source; the model regrids
  it. The same world can therefore run at T21 and T42.

### 3.2 Modes

1. **New planet:** plate-based generation (3.3) with seed and parameters.
2. **Alternative Earth,** starting from ETOPO:
   - sea-level shift;
   - removing or scaling named ranges (masks drawn in the viewer);
   - mirroring or rotating continents;
   - closing or opening straits (Drake Passage, Panama, Bering);
   - user-supplied palaeogeography files (the user provides them; no dataset is bundled
     without checking its licence).
3. **Painted world** from an image:
   - A land/sea mask, or a grey-level sketch, plus optional ridge strokes.
   - The generator fills in plausible relief: shelves and slopes at coasts, mountain belts
     along strokes, erosion.
   - This is how most worldbuilders start, and it must be first-class.

### 3.3 New-planet pipeline (G1–G4)

**G1, plates and crust, single snapshot:**

1. **Grid:** an icosphere of about 160 k cells (about 60 km on an Earth-size planet),
   resampled at the end.
2. **Plates:** N seeds (parameter, default 12) on the sphere grow by randomised weighted
   flood fill into irregular plates. Each plate gets:
   - a type (continental or oceanic, by a target continental fraction);
   - an Euler pole and an angular speed.
3. **Isostatic elevation.**
   - Crust thickness per type gives a bimodal hypsometry (continents near +0.5 to +1 km,
     ocean floor near −4 km).
   - Ocean depth follows seafloor age, depth ∝ √age (Parsons & Sclater 1977 *(from
     memory)*), with the age from the distance to divergent boundaries and the plate speed.
4. **Boundaries,** classified by the relative velocity (convergent, divergent, transform)
   and stamped with profiles:
   - continent–continent: an orogen with a plateau;
   - ocean–continent: a trench, a coastal range and a volcanic arc;
   - ocean–ocean: an island arc and a trench;
   - divergent: a mid-ocean ridge, or a rift valley on a continent;
   - transform: offsets.
5. **Hotspots:** a few island chains along the plate motion.
6. **Detail:** fractal noise with a spectral slope in the range measured on Earth topography
   (measured on ETOPO here, not assumed), domain-warped for ridges. The amplitude scales with
   the tectonic setting.
7. **Sea level:** set to hit the requested land fraction.

**G2, erosion and drainage:**

- **Fluvial incision** by the stream-power law, solved implicitly in O(n), in the style of
  FastScape (Braun & Willett 2013 *(from memory)*). A uniform or latitude-dependent "rain"
  stands in for the climate in the first pass.
- **Hillslope diffusion.**
- **Depression filling** (Planchon & Darboux 2002 *(from memory)*). Endorheic basins are
  kept where the parameters ask for them.
- **The result** is valleys and a drainage network consistent with the P8 routing. P8 later
  routes the model's real runoff on this relief.
- **Optional second pass** with the model's climatological rain after a first climate run.
  This is a "climate–erosion" iteration, labelled; it is not a physics feedback.

**G3, editing and import:** the alternative-Earth and painted-world modes (3.2) reuse G1 and
G2 locally (relief infill, erosion).

**G4 (optional, later):** a short time-stepped plate simulation (plates move, collide, merge
and rift over a few steps) for more natural shapes, in the spirit of Cortial et al. (2019)
*(from memory)*. Only if G1 shapes look too artificial to the owner.

### 3.4 Parameters (first set)

```toml
[generator]
seed = 42
radius_km = 6371            # also gravity comes from the planet section
land_fraction = 0.29
plates = 12
continental_fraction = 0.35 # of the surface, before sea level
supercontinent = false      # cluster continental plates
max_elevation_m = 8000      # cap on orogens
mean_ocean_depth_m = 3700
erosion = 1.0               # scale on the stream-power erodibility
resolution_deg = 0.25
```

### 3.5 Acceptance (proposed, to be fixed by the owner)

1. **Deterministic:** the same seed and parameters give an identical heightmap on 1 and 8
   threads.
2. **Land fraction** within 0.01 of the target.
3. **Hypsometry is bimodal,** with modes within ±1 km of Earth's (Earth measured from ETOPO
   here) for Earth-like parameters. *Record* for other parameters.
4. **Topography power-spectrum slope** inside the range measured on ETOPO (*record* first,
   then a criterion).
5. **Drainage** follows Hack's law, with an exponent between 0.5 and 0.6 (*record*; the range
   is to be checked against a published value).
6. **Robustness, the criterion that matters most for the model:**
   - Ten random seeds, run as worlds at T21 with full physics for 1 year, all finish with
     the Courant abort on and no limiter firing.
   - Closures as in the P2 rows.
7. **The editing modes reproduce their input:**
   - Alternative Earth with all edits off returns ETOPO at the model's resolution exactly.
   - A painted mask is reproduced to within one fine pixel at the coast.

### 3.6 Code layout

- **A new crate `toyclim-terrain`** (no Godot, no `unsafe`), with its own tests and a CLI
  subcommand `toyclim world generate <params.toml>`. Splitting it out keeps `toyclim-core`
  focused; the dependency rule of SPEC §2 is respected (no new external crates expected).
- **The Godot generator panel:**
  - a preview at low resolution in under a second;
  - "bake" at full resolution in the background;
  - painting tools for masks and ridge strokes;
  - "run this world" writes the TOML.

---

## 4. Vegetation–climate feedback (track B, new milestone; needs the ruling in section 6)

### 4.1 Why, and what it must show

- **Two mechanisms.**
  - **Albedo and moisture (Charney 1975, *from memory*).** Vegetation lowers the albedo
    against bright desert, deepens the root-zone water store, raises evapotranspiration
    (moisture recycling) and increases roughness.
  - **Snow masking.** Boreal forest hides snow, so a forested snowy land is much darker than
    tundra.
- **Multiple equilibria.** These feedbacks can make the climate–vegetation system have more
  than one stable state. "Green start" and "desert start" can end differently: this is the
  owner's point. Published work on it:
  - Claussen (1998), Brovkin et al. (1998): a green or desert Sahara under the same forcing;
  - Fraedrich, Kleidon & Lunkeit (1999), Kleidon, Fraedrich & Heimann (2000): the
    "green planet vs desert world" extremes, with PlaSim's predecessor, giving the maximum
    vegetation effect on land climate. These are the natural reference experiments.

  All *from memory*; fetched before use.
- **A known model error this also addresses.** The model's bare land has one albedo
  everywhere (0.15 / 0.30, SPEC §9.4.6). Deserts are not brighter than steppe. The largest
  regional clear-sky shortwave error found in step 1b (about 10 W m⁻² near 18°N over the
  Sahara) sits where a uniform land albedo is furthest from the real surface.

### 4.2 Scheme (recommended form)

A **two-type continuous vegetation model in the style of VECODE** (Brovkin, Ganopolski &
Svirezhev 1997, *from memory*). It is chosen because it is small, climate-driven, uses only
quantities defined on any planet, and is the model used in the multiple-equilibrium studies
above.

**State per land tile:** tree fraction f_t and grass fraction f_g, with bare soil the rest,
1 − f_t − f_g.

**Equilibrium.**
- f_t* and f_g* are continuous functions of:
  - the growing degree-days above 0 °C (generalised to the planet's calendar as in Köppen);
  - the annual precipitation, or better the water availability P/PET (the published form
    uses precipitation; a P/PET variant would be our generalisation, labelled).
- The functions and their constants are transcribed from the paper.

**Dynamics.**
- df/dt = (f* − f)/τ, with τ_trees about decades and τ_grass about years (from the paper).
- Disturbance gives trees a minimum turnover, if the paper has it.

**Coupling.**
- **Synchronous:** the vegetation update every model day with the real τ. This is honest,
  but equilibrium takes centuries.
- **Asynchronous acceleration (the default for experiments):** run the atmosphere for N
  years (default 2 after a spin-up), compute f* from that climatology, relax f by an
  accelerated step, and repeat until the change per iteration falls below a tolerance.
  - This is the method of the coupled biome–GCM studies (Claussen 1994/1998, *from memory*).
  - Its result is the equilibrium, not the transient. That is stated wherever it is used.

**Surface parameters from the fractions.** Each is a mixture over trees, grass and bare,
weighted by the fractions, except roughness, which blends in log space. The values are
**[knobs]** with citations.

| Parameter | Trees | Grass | Bare |
|---|---|---|---|
| Snow-free albedo (visible / near-IR) | | | from the soil albedo map (Earth: a published background soil albedo; generated worlds: the generator's hint) |
| Snow-covered albedo | trees mask snow (snow albedo blends with a canopy-masking factor, so a snowy forest stays dark) | full snow | full snow |
| Roughness length | about 1 m | about 0.05 m | about 0.005 m |
| Bucket capacity (root zone) | larger | middle | small; 150 kg m⁻² stays the mixture's Earth mean |
| Evaporation efficiency β | the Manabe form, with the bare-soil part limited to a thin top layer (desert soil dries fast) | | |

**What stays fixed.** No carbon cycle, no CO₂ fertilisation, no fire model, no plant
functional types beyond trees and grass. These remain non-goals.

### 4.3 Start modes (owner request)

```toml
[vegetation]
mode = "prognostic"        # or "off" (today's behaviour, the default until accepted)
init = "diagnosed"         # "forest" | "desert" | "diagnosed" | "map:<file>"
coupling = "asynchronous"  # or "synchronous"
```

| `init` | Meaning |
|---|---|
| `forest` | f_t = 1 on every snow-free land cell (the "green planet" start) |
| `desert` | f_t = f_g = 0 everywhere |
| `diagnosed` | f* from a first climatology computed with a neutral mixture |
| `map:` | an observed map (Earth) or the generator's map |

- **The world generator writes `init` maps.** A new world can start green or bare, and the
  viewer shows both outcomes side by side. This is the owner's "forests everywhere vs deserts
  everywhere" comparison as a standard experiment.

### 4.4 Tests and acceptance (proposed, to be fixed by the owner)

**Single-column tests before 3-D (project rule):**
1. **Conservation:** with vegetation changing, the energy and water closure of the column and
   the surface hold to the P1 tolerances (1e-6 W m⁻², 1e-9 kg m⁻² s⁻¹).
2. **Continuity:** the surface parameters are continuous in f_t and f_g. Pure states
   reproduce the table values exactly.
3. **`mode = "off"` is bitwise identical** to today (`scripts/regress`).
4. **Relaxation:** f approaches f* with the right τ in an idealised forcing; an asynchronous
   iteration converges on a fixed climate.

**Earth, 3-D (T42 for acceptance, T21 beside it, as ruling 4 of 2026-12-06):**
5. **From the `diagnosed` start, the equilibrium forest / grass / desert map agrees with a
   published potential natural vegetation map** (e.g. Ramankutty & Foley 1999, *from
   memory*), aggregated to three classes, on at least X % of the land area. X is the
   owner's; I propose 60 %, as the Köppen main-group row.
6. **The Earth P5 rows are rerun with vegetation on.** A row that changes from pass to fail
   is a blocker, not a tuning target.
7. **The green and desert starts on Earth.**
   - *Record:* the global land temperature and precipitation difference, the regions that end
     differently (the hysteresis map), and the West Africa result, against Fraedrich et al.
     1999 and Claussen 1998.
8. **Tuning only on Earth targets** (vegetation knobs against the potential-vegetation map
   and the clear-sky land albedo against CERES), logged in `docs/tuning.md`. Never on the
   green or desert experiments, nor on any exoplanet.

**Worlds (*record*):** the test world and two generated worlds from both starts, as figures,
with the hysteresis map.

### 4.5 Cost

- **Example run length.** An asynchronous Earth run: spin-up 3 years, then about 8 iterations
  of 2 years, about 20 model years.
- **T21:** about 18 minutes per year on 8 threads (measured this session), so about 6 hours.
- **T42:** about 8× that (4× the cells, half the time step).
- **The acceptance set** (diagnosed, green, desert at T42, plus T21) is about 3–4 days of
  background running at 16 threads.

---

## 5. What changes in existing plans

| Place | Change proposed |
|---|---|
| SPEC §1 Non-goals | "vegetation dynamics" becomes "carbon cycle and vegetation carbon; plant types beyond trees and grass" |
| SPEC §9.4.5 | "No prognostic vegetation" becomes a reference to the new vegetation section |
| SPEC §9.4.6 | bare-land albedo from a soil albedo map, with the default as now |
| SPEC P11 | the "biome feedback" item moves to the new milestone |
| SPEC new milestone (B) | section 4, between P7 and P8 |
| SPEC P8 | biomes use the prognostic vegetation when on; rivers on generator relief; P/PET from V1 |
| SPEC P9 | split into V0/V1 (now) and V2 (after P8); the live planet view and the 14-class legend added |
| SPEC P10 | replaced by section 3 once accepted |
| SPEC §9.7 limits | add "vegetation equilibrium by accelerated asynchronous coupling" when B lands |

---

## 6. Questions for the owner

**Owner answers of 2026-12-07** (all six as recommended):

1. Vegetation becomes a milestone **between P7 and P8**.
2. The scheme is **trees / grass / bare** (VECODE-style), with asynchronous acceleration.
3. The acceptance threshold is **60 %** of land area against the potential natural
   vegetation map (three classes); the forest-start and desert-start runs are a record.
4. The generator spec (section 3) is **accepted**. G1–G3 are built in parallel with the
   physics, and physics runs keep thread priority. G4 only if G1 shapes look too artificial
   to the owner.
5. The V1 weather stream **counts as I/O**. It is done now, with `scripts/regress` showing
   the physics bitwise unchanged.
6. Exoplanet vegetation uses the **Earth palette with an optional per-world tint**, labelled
   as an assumption.

The SPEC.md edits of section 5 are the owner's. Until they are made, this file is the record
of the decision. The questions as asked:

1. **Vegetation as a milestone.** Lift the non-goal and place track B between P7 and P8 (my
   recommendation), or after P8?
2. **The vegetation scheme.** VECODE-style trees, grass and bare with asynchronous
   acceleration (recommended), or a dynamic leaf-area or carbon model of the SIMBA
   (PlaSim) kind (larger, and partly a stated non-goal)?
3. **The vegetation acceptance threshold** X for agreement with the potential natural
   vegetation map (proposed 60 %).
4. **The generator.** Accept section 3 as the P10 spec and give the go-ahead to run it in
   parallel with the physics? G1 → G3 first, G4 only on request?
5. **The weather stream** (V1) touches `toyclim-core` I/O, physics bitwise neutral. Is that
   inside "no physics"?
6. **Exoplanet vegetation colour:** Earth palette with an optional per-world tint (proposed),
   or always Earth?

## 7. Not fetched yet

All references marked *(from memory)*:

- Charney 1975;
- Brovkin, Ganopolski & Svirezhev 1997 (VECODE); Brovkin et al. 1998; Claussen 1994, 1998;
- Fraedrich, Kleidon & Lunkeit 1999; Kleidon, Fraedrich & Heimann 2000;
- Ramankutty & Foley 1999; Houldcroft et al. 2009;
- Parsons & Sclater 1977; Braun & Willett 2013; Planchon & Darboux 2002; Cortial et al. 2019;
- Wang & Ding 2008.

Also not looked at: windy.com and atlas examples (the brainstorm drew on general knowledge of
them).
