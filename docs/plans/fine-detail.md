# Drawn fine detail that agrees with the model: design

Fable, 2026-12-17, for the owner's wish of that day: "a self-consistent layer of interpolation that is adding
plausible details consistent with the model results (like storms, clouds, relief)". Design plus a prototype in Python
(`tools/detail_prototype.py`). The viewer and the model are unchanged. Figure:
`docs/figures/P9/fine_detail_prototype.png`.

## 1. What it is, and what it is not

A T42 cell is about 300 km wide. Inside it the model knows one number per quantity. Everything smaller is either
**derived** from something we do know at a finer scale (relief), or **invented**. The layer must never hide which.

| View | Content | Status |
|---|---|---|
| 1 Model grid | the cells as they are | model output |
| 2 Smooth | interpolated | model output, smoothed |
| 3 Relief detail | temperature and rain corrected for real mountains (SPEC.md §9.4.9, guide `maps-and-exports.md`) | derived, testable |
| 4 Drawn detail | clouds, rain cells, storm shapes | **invented**, labelled on screen and in every export |

Views 3 and 4 may be combined. Climate maps (month, season, year) stop at view 3: invented weather averages out, so
drawing it there would be false. View 4 exists only for "Now".

## 2. Eight rules

1. **Cell means are kept.** Cover, rain, snowfall and cloud water, totalled over a cell's **bent region**, equal the
   model's value (1e-6 relative). The bent region is the model cell moved by small turns of the sphere about random axes
   (bent borders); bending keeps every area, so the mean over the bent region is the model's too. Wind and pressure
   detail averages to zero over a cell. A clicked place still shows the model cell's own values. *(Owner, 2026-12-17,
   question 86: bent borders instead of straight cell edges. The price: averaged over the straight model cells instead,
   at step 248 of the T42 detail run, the drawn cover differs from the model's by 0.05 and the rain by 27 % on average.)*
   *(Owner, 2026-12-17, question 88: for rain, rule 1 holds over the picture, not only at the drawing's own points:
   accepted on a 0.1° grid, cells over 1 mm/day, 95th percentile of the error at most 5 %, no cell over 60 %. Cover stays
   as it is, closed at the drawing's points. Done by `Detail::settle`, §8.)*
2. **One hidden pattern for everything.** Clouds, rain and gusts come from the same field g, so rain falls out of
   clouds and the heaviest rain lies under the thickest cloud.
3. **It moves with the model's wind**, and small features live shorter than large ones.
4. **Same world, seed and time give the same picture**, also when the user jumps in time. No state is carried.
5. **No places, only conditions.** Statistics depend on model quantities (cover, rain rate, convective share, wind
   shear), never on latitude, longitude or "Earth". They are calibrated on Earth once, then fixed.
6. **Nothing is added that the model contradicts.** A drawn storm needs a storm in the model. This also holds over the
   bent regions: a clear cell's bent region stays clear (owner, 2026-12-17).
7. **It never goes back into the model**, a score, a climate class or a station statistic.
8. **One invented layer per moment** (owner, 2026-12-18). Everything invented at a moment comes from one source: the
   pattern g with its cells' numbers (clouds, rain, cloud water, brightness), and every invented object added later
   (tropical storms, fronts) is one object of that same layer. Every map of that moment reads the layer: wind particles,
   pressure lines, rain, clouds, the planet view and the values of a clicked place. No map may show an invented feature
   that another map of the same moment contradicts (a storm's spiral in the clouds needs its wind in the particles, its
   low in the pressure lines and its rain in the rain map, or none of them). Invented wind is labelled as invented, as
   the rest of the drawn detail is.

## 3. Method, as tested

- **Pattern g(x, t).** Noise on the sphere in octaves, from 4 cells down to the display grid. An octave of wavelength λ
  lives τ = 1 day (λ / 1000 km)^(2/3). Each is the sum of two copies half a lifetime apart, carried by the
  850 hPa wind from birth and faded by sin and cos of their age. So the variance stays constant, nothing is stretched
  for long, and any time can be computed directly.
- **Cloud.** Cloud where g + d > 0, with a soft edge. The shift d is one number per cell, interpolated between cells
  and adjusted until the cell means fit; a last small correction makes them exact.
- **Rain.** Same g, higher threshold, so it lies inside the cloud; plus weak drizzle. It is scaled by a factor that
  varies smoothly between cells. One factor per cell gives visible squares; this was tried.
- **Cloud brightness** needs thickness as well as cover: where cover is 100 % the cover map is a flat white sheet.
- **Tropical storms**: section 4.

Measured on `out/p9/t42_explorer` at steps 0, 400, 730 and 1086 (8 × 8 points per cell):

| Check | Result |
|---|---|
| Cell means of cloud and rain | exact to 1e-15 |
| Same before the last correction | cloud 0.02–0.03 rms; rain 13–21 % of the mean |
| Same call twice | identical |
| Drawn cloud after 3 min / 1 h / 6 h, correlation | 0.999 / 0.92 / 0.64 (model's own cover: 1.000 / 0.996 / 0.85) |
| Wet points without cloud, in cells that have cloud | 161 to 796, of tens of thousands wet |
| Largest rain, cell → drawn | 290 → 1020 mm/day |

**Known faults of the prototype:**

- 34 to 67 cells per step have rain but no cloud at that moment **in the model's own output**; they are drawn as plain squares.
  Find out why first (cloud and rain of different steps, or rain from evaporating cloud), then decide.
- The last rain correction is still large next to dry cells, and faint square edges remain there.
- Cloud water was **assumed** (80 g m⁻²), because the weather stream has none. It needs `clwvi`, better low and high
  cloud separately.
- Patterns look equally lumpy everywhere. Real decks, trade cumulus and fronts differ (section 5, step 5).
- The roughness of the pattern and the raining share were set by eye, not calibrated. The wind at 850 hPa moves all clouds.

## 4. Hurricanes

**What the model does.** SPEC.md §9.7 says "no tropical cyclones". That is too strong. One year of T42
(`tools/tropical_storms.py`) has **8** warm-core tropical storms, in the right seasons: five in the southern summer, one in
the Arabian Sea in May, two near the Philippines in autumn. The deepest has 957 hPa and 28 m/s and moves from 7°N 132°E to
24°N 118°E, as real typhoons do. Earth has roughly 80–90 a year (from memory).

**What is wrong with them.** Far too few (none in the Atlantic this year), far too wide, no eye, no hurricane-force wind
(33 m/s). A storm's core is some 50 km, a sixth of a cell. Published models improve in number and strength towards 25 km,
and winds remain too weak even there. T42 cannot be tuned out of this. One year and one set of limits: the number 8 is an
indication.

**What to draw (view 4).** Only the model's own storms, sharpened:

- Find the lows as in the prototype (pressure, warm core, spin from the model's vorticity, so the sense is right on any
  planet and for retrograde rotation). Follow the centre between steps.
- Replace g near the centre by a spiral with an eye. Rain and cloud then follow, with cell totals kept. Tested: the
  storm of step 1086 gets bands and an eye and still carries the model's rain.
- Wind: a published profile (Holland 1980, to be fetched) joined to the model's wind at about 500 km. The core wind is an
  estimate, limited by the potential intensity of the place, and labelled so.

**What to map (a new diagnosed map, "Hurricane conditions").** For the climate view, where storms could form is better
than drawing them: a genesis index from sea temperature, humidity aloft, wind shear and vorticity, and the potential
intensity (Emanuel; constants from the paper). It works from coarse fields, and has been used for tidally locked
planets: Komacek, Chavas and Abbot (2020, ApJ 898, 115) find the best conditions at rotation periods of 8–10 days;
Yan and Yang (2020, A&A) got storms directly at about 50 km. Its constants are fitted on Earth, so on other planets it
is shown as a relative map. Needs monthly temperature and humidity on levels, and winds at 200 and 850 hPa.

## 5. Work order for Opus (one PR each; after the viewer parts A–C)

1. **Weather stream:** add `clwvi`, low and high cloud, `precip_conv`, u and v at 200 hPa as optional fields, with monthly
   temperature and humidity on levels for the index. Output only; `scripts/regress` bitwise. Explain the cells that rain
   without cloud.
2. **Rust module `atlas/detail`**, written from this document, with tests: rules 1, 2 and 4; a uniform field stays statistically uniform (no
   seam at 0°E, no bunching at the poles); retrograde and slow rotators; a planet with no water gives no detail.
3. **Viewer:** the four views of section 1 and the label "drawn detail, invented". The GPU draws from the same pattern: upload
   the cell shifts d and factors as small textures and use one shared noise texture on both sides. GPU and CPU agree within
   0.02 in cover. This replaces the cloud noise now in `atlas.gdshaderinc`, which keeps the mean only where it does not
   clip.
4. **Storms** as in section 4, and the conditions map.
5. **Character of the clouds:** pattern size and stretching from model quantities: shear stretches along the shear,
   strong stability with low cloud gives decks with small cells, a high convective share gives isolated towers, strong
   temperature gradients at 850 hPa give bands along them.
6. **Calibration**, once, on Earth: size spectrum of clouds and share of a cell that rains, against one public satellite
   data set, with half the data held out. It shares the rain statistics of P8 (§9.4.9); the two must not become two
   different rain generators.
7. **Relief finer than the heightmap**, only for generated worlds with coarse maps: roughness continued from the map's
   own spectrum; cell means, coastlines and river directions unchanged. Earth and the TropoPlate worlds have fine maps
   already; show those at full resolution first.

Stop and report if: rule 1 fails after the smooth correction by more than 30 % of the mean anywhere that matters; view 4 costs
more than 10 ms per frame on the owner's machine; a step needs a change of the physics.

## 6. Decided by the owner, 2026-12-17: both as recommended

1. SPEC.md: add view 4 to P9 V2, and correct §9.7 to "T42 makes a few weak, too wide tropical storms and no hurricanes".
2. Whether drawn detail is on by default in the live planet view (recommended: yes, with its label) and off in all maps (recommended).

## 7. Decided by the owner, 2026-12-17 (questions 85 and 86)

1. **Bent cell borders** (question 86): rules 1 and 6 hold over each cell's bent region (§2), at the price stated
   there. The owner's prototype: 18 turns of the sphere about random axes, three sizes (wavelengths 3, 1.2 and 0.5 cells;
   displacements 0.16, 0.07 and 0.03 cells), by eye.
2. **One texture per hour** (question 85): the drawn detail is drawn once per "Now" step into a latitude-longitude
   texture (4096 × 2048 to start with), which the views sample; the 10 ms limit per frame stays, and so does the 0.02
   agreement of GPU and CPU in cover (at the texel centres).
3. **Cloud brightness from cloud water** in the planet view: optical depth from the drawn cloud water and the model's
   droplet size, reflection τ / (τ + 7.7) as in `tools/detail_prototype.py`; runs without `clwvi` keep the picture by
   cover, and the side text says so.

## 8. Decided by the owner, 2026-12-17 (questions 87 and 88)

1. **The shader's own sine and cosine** (question 87): `det_sincos` in `shaders/detail.gdshaderinc` replaces the built-in
   ones, which are too inexact on the owner's Intel GPU near the poles. The 0.02 limit stays.
2. **Rule 1 over the picture** (question 88; §2): `Detail::settle` sets the closing factors of rain and cloud water again
   from the means over each cell's region (16 × 16 points even in latitude and longitude, weighted by area, more where the
   factor has not settled); the viewer draws every hour with it. Acceptance as in §2. The heaviest drawn rain is not
   capped; it is calibrated in step 6 of §5.

## 9. Decided by the owner, 2026-12-17 (questions 89 and 90)

1. **GPU against CPU at steep places** (question 89): the 0.02 limit stays. A texel over it is accepted only if the GPU's
   value lies between the smallest and largest of the CPU's values at the texel and 1e-4° north, south, east and west
   (a steep place, where 32-bit rounding of the position, about 10 m, alone explains it); at most 5 such texels per
   sample, more is a failure. The check (`--detail-check`) prints each of them. No clamping of the place in the cell.
2. **The value at a pole** (question 90): in `smooth_min` the value beyond a polar row is the mean of that whole row
   (the cells that meet at the pole; cells with nothing to scale left out), and a cell still never uses more than its own
   value (the advisor's 693944e, `DetailGrid::pole_min`, shader `det_pole`). The smallest of the row was rejected: it
   leaves a dry hole at the pole. The rule is about the cells of the grid that meet at a pole, on any planet.
3. **Time per hour**: 3.8–4.5 s (draw and `settle`, 2 threads, busy machine) is accepted.

## 10. Decided by the owner, 2026-12-17 (question 108, the smooth planet)

1. **Cover at "Now"** (question 108, option (b)): the cloud map, the smooth planet and the values of a clicked place show
   `clt_now` (the cover of the step's own clouds) where the run has it, else `clt`; the caption says which. The drawn
   detail already averages to `clt_now`. The climate scales and the anomaly keep `clt` (the climatology is of `clt`).
2. **Brightness of the smooth planet at "Now"**: the drawing's formula, c τ / (τ + 7.7), from each model cell's cover
   and cloud water (`clwvi`), where the run saved cloud water; else by the cover alone. The formula lives with the
   planet's colours (`surface::cloud_reflection`), so the product code does not refer to the drawing (rule 7).

## 11. Smooth playback (owner, 2026-12-17, rulings 5 and 6; PR B)

1. **A light step.** While "Now" plays, no refresh: only the textures, the time label, the caption's note and the
   pressure marks change (`godot/explorer/play.gd`). Any other change (a map, the slider, the view) leaves the light
   step; it starts again on the next frame.
2. **Read-ahead** (`toyclim-godot/src/play.rs`, `ClimateArchive.play_*`): the hours after the play head are prepared
   by the same calls the explorer makes for a paused hour, on a pool of threads at nice 10 (all cores but two, or
   `--play-threads`), kept in RAM up to `--play-ram` MB (2048), the hours behind the head dropped. Drawn detail is drawn
   exactly as for a paused hour (`draw` and `settle`; the advisor's looser fits of `draw_from` are not used, so a pause
   takes the hour over as it is). Drawn hours are kept on disk (item 8).
3. **Between two saved hours** (ruling 6): the next hour's textures and the fraction of the way go to the shaders
   (`play_mix`, `*_next`, the particles' `flow_next` and `flow_mix`); at 0 the shaders take the paths of a paused
   picture. The planet's sun moves between the two hours. Drawn detail is drawn at times between the hours with the
   cells' numbers interpolated (`CellParams::between`: linear; a factor without a shape, `EMPTY_K`, takes the other
   hour's; a dry cell's factor 0 grows) and the pattern at its own time, one drawing per bake (16 strips), faded from
   one to the next (`det_prev`, `det_fade`; three detail textures while playing). Each drawing is made a bake's time
   ahead of the play at the wanted speed, over as many prepared hours as that takes (2026-12-18: before, the drawings'
   spacing followed the eased speed and held the play near 0.2–0.4 hours per second). Only neighbouring saved hours are
   interpolated (record test `play_between`: hours 4 or 6 apart give 30–70 % too much rain).
4. **Wind particles** move with the interpolated flow and are never restarted; their speed follows the play's (at
   normal speed as fast as when paused); the caption gives the exaggeration against the speed at which the wind
   would carry the air at that play speed. **Their look** (owner, 2026-12-18, ruling 1; `explorer/flow_layer.gd`,
   `shaders/flow_particles.gdshader`, `shaders/flow_dot.gdshader`), for winds and currents alike: soft round dots
   2 screen pixels wide, each frame drawn as a capsule over the way moved (Gaussian across, fading from tail to head by
   what the canvas keeps of a frame), so the trail is continuous; the canvas fades with a time constant of 0.3 s and a
   floor of 2/255 a frame (no 8-bit remainders), so trails taper and fade. Three times as many as before (21 000 over
   the planet at the default zoom and on a flat map). The canvas covers a longitude-latitude window around what is on
   the screen with about one canvas pixel per screen pixel (at most 4096 × 2048; dots at least 1.6 canvas pixels
   wide), chosen again when the view leaves it or needs a canvas 25 % finer or coarser; the particles then start
   afresh in it. On a globe zoomed in k times the default scale the particles move 1/√k as fast on the surface (the
   caption's factor includes it) and there are k^1.5 as many per area, so trails are not streaks and the screen is as
   covered as at the default zoom. Ocean currents' dots are hidden over the drawn land (the flow's coastal cells reach
   inland at a close zoom).
5. **Speed** slow, normal, fast: 2, 8, 24 saved steps per second. If preparation falls behind, the speed eases down
   (time constant 0.8 s) as the hours prepared ahead fall below 2 s of play, and the label says how many are ready;
   the play never passes an hour not prepared.
6. **Pause** on the nearest saved hour; with drawn detail that hour's own drawing is baked first (its own cells and
   pattern) and the play stands still meanwhile. `--play-check` compares the paused picture, pixel for pixel, with the
   same hour shown afresh.
7. **GPU.** `./run` renders on the NVIDIA GPU when its driver is loaded (PRIME offload); `--no-nvidia` or
   `TOYCLIM_NO_NVIDIA=1` keeps the default.
8. **Drawn hours on disk** (owner, 2026-12-18, ruling 2; `toyclim-godot/src/disk_cache.rs`): every drawn hour's cells
   and waves (`Detail::to_bytes`, exact; about 1.1 MB at T42) and the run's cell map (32 MB) are kept in
   `<run>/viewer-cache/drawn/`, derived data (run folders are under the ignored `out/`), read before drawing. The
   folder is made afresh when `detail::DRAW_VERSION`, the seed, the fineness, the texture size or any file of the run
   (name, size, time) changes; the test `drawing_version_pinned` fails on any change to the picture until the version
   is raised. `--play-disk=<MB>` limits it (2048 per run; 0: none); full, it stops keeping new hours. `--play-check
   --disk-check` plays drawn clouds twice (the cache removed first, the run opened again between) and checks that the
   second viewing shows its first hour within a second, that the paused hour is the same as a fresh drawing bit for
   bit, and pixel for pixel as shown afresh.
9. **The drawing's speed** (2026-12-18): the fits' means are summed in one pass without the fine fields
   (`DetailGrid::mean_smooth`, `mean_smooth_min`; the same sums in the same order, so every hour is bit for bit the
   same, record test `play_exact`): the fits take 0.55–0.75 s instead of about 2 s at T42. Not taken: single precision
   (it changes the saved hours' pictures), and settling only the hours shown paused (the pictures between hours are
   drawn from both hours' settled numbers, which keep rule 1 over each cell's region; unsettled, a pause would wait
   for `settle`, 0.5–1.3 s, and the disk would keep hours that are not the saved pictures).
10. **Idle read-ahead** (owner, 2026-12-18, question 114 ruling 7; `toyclim-godot/src/idle.rs`):
    - **When**: paused on a drawn map, with the hour shown and none being drawn for the window.
    - **What**: the following hours are drawn and kept on disk, at nice 10 on half of playback's threads (7 of 16),
      each exactly as a paused hour is drawn, until the run's hours are all there or the limit is reached.
    - **The mark**: a small label beside the timeline, "on disk n/N h", "all N h on disk", or "(full)".
    - **One worker per run**: it is moved to the hour shown and paused when the play starts (which prepares its own
      hours) or the map or view changes. It ends, after its hour under way, when the run changes, the cache is
      cleared or the cache's limit is set again.
    - **Each hour is placed on disk once**: a file linked into place, so the window and the idle drawing never
      count one hour twice.
    - **Not in the viewer's checks** or headless; `--no-idle` turns it off.
    - **Size**: an hour at T42 is 1.06 MiB on disk, so the default 2048 MB holds about 1930 hours (80 days of hourly
      output). A month fits, so the default stays.
    - **The check**: `--play-check --idle-check` empties the cache, pauses on a drawn hour, lets the idle drawing run,
      and checks one of its hours against a fresh drawing, bit for bit.

## 12. Tropical storms as objects of the invented layer (design 2026-12-18; built, question 114)

Design only, for the owner's go (rule 8 of §2; rulings 4–9 of 2026-12-18). The sources are in
`docs/papers/tropical_cyclones.md`; each dependence below names its paper and equation. **A** marks an assumption with
no source. It supersedes the drawing part of §4 (the "Hurricane conditions" map of §4 stays a separate idea).

### 12.1 What it is

**One object per storm.** A storm object S of the invented layer is a track of states, one per saved hour:
- the centre;
- the sense of rotation;
- the largest wind Vm and its radius rm;
- the outer radius r0;
- the age, and how strong it is drawn (0–1).

Every map of the moment reads S:
- wind particles and the values of a clicked place: S's wind;
- pressure lines and the H/L marks: S's pressure;
- rain, clouds, cloud water and the planet view: S's spiral in the pattern g.

S is computed from the saved run alone, so the same run and seed give the same storms at any time (rule 4). A track
needs the hours before and after, but these are the run's data, not state carried by the viewer. Tracks are derived
data kept beside the run, like the drawn hours (§11.8).

**Its own switch** (ruling 4): "Invented storms" on or off, separate from Smooth / Drawn detail, off by default until
the owner decides otherwise.
- **Off**: the drawn detail without any storm object.
- The **Smooth** and **Model grid** views never show storms.
- The caption names the state ("invented storms: on", with the number shown); screenshots and exports carry it in
  their caption or file name.
- Nothing of S goes back into the model, a score, a climate class or a station value (ruling 9, rule 7). Clicked values
  show S's wind and pressure **labelled invented**, beside the model cell's own.

### 12.2 Where and when one appears: only on the model's own vortex (ruling 8, rule 6)

**The model has storms of its own.** At T42 it makes a few weak, too-wide warm-core storms (§4: 8 in one year, the
deepest 957 hPa and 28 m/s). An invented storm only **sharpens a vortex the model already has**. It never draws one
where the model has none, and never a second one beside it. At most one object per model vortex.

**The vortex.** In each saved hour, from the hourly stream (psl, u/v and t at 850 and 250 hPa, uas/vas):
1. A local minimum of sea-level pressure.
2. Cyclonic relative vorticity at 850 hPa, ζ f > 0. The sense follows the sign of f = 2Ω sin φ, so it is right in
   either hemisphere and for retrograde rotation.
3. A warm core at 250 hPa against its surroundings, as the tracker of Yan & Yang 2020 (§2 there: ζ850 maximum, warm
   core ≥ 0.5 K at 850 hPa, psl minimum within 2°).
   - **A**: thresholds in the model's own units, relative to the planet. For example ζ ≥ 3.5 × 10⁻⁵ s⁻¹ is Earth's;
     a planet's own version would be a multiple of |f| at the place.
4. Followed from hour to hour, the nearest candidate in the direction of the steering wind.

**The environment must allow a storm** (genesis; Komacek et al. 2020, Table 1, after Hoogewind et al. 2020):
- **Absolute vorticity** |η| = |ζ + f| at 850 hPa ≥ 1.2 × 10⁻⁵ s⁻¹ (Komacek eq. 4).
- **Ventilation index** VI ≤ 0.145 (Komacek eqs. 1–2; Tang & Emanuel 2012). It needs:
  - the shear between 850 hPa and the tropopause (the stream has 850, 250 and 200 hPa);
  - the mid-level entropy deficit at 600 hPa, from the 5-daily T and q on levels (`fields/t`, `fields/q`) nearest in
    time.
- **Potential intensity** u_p ≥ 33 m/s (Bister & Emanuel 2002 eqs. 3–4, Ck/CD = 0.7 as in Komacek eq. 3).
  - From the SST (`ts`/`tos`), the surface pressure and the T and q profiles.
  - T0 is the temperature at the level of neutral buoyancy (Camargo et al. 2007, p. 4821).
  - Not over land (Bister & Emanuel ¶20).
  - Computed per 5-daily field and interpolated in time. **A**: the environment changes slowly against a storm's life.

These thresholds are Earth's 95th percentiles at genesis. On other planets they are **A**, though Garcia et al. 2024
found Earth's metrics work on tidally locked planets. Yan & Yang 2020 show they fail for H₂ or He atmospheres (moist air
lighter than the background). For such atmospheres the design draws **no** storms and says why: the virtual
temperature test of their eq. 3, from the run's composition.

**No latitude rule** (ruling 6). Every condition is in f, ζ, shear, humidity, PI and land.
- Chavas & Reed 2019: the genesis rate is one function of f, and the distance from the equator follows from the
  Rhines/deformation scale, not a fixed latitude.
- A planet with another rotation or tilt gets its own belts, or none. For example:
  - At f → 0 the |η| test fails unless the model's own vortex supplies ζ.
  - On slow rotators PI and f both fall (Komacek: none at P ≳ 16 d at Earth's flux and pressure).

### 12.3 Strength, size and life

**Largest wind.** The ventilated PI (Chavas 2017, as Komacek eqs. 5–8): Vm* = ũ u_p, where ũ³ − ũ + λ = 0 and
λ = 2 VI / (3√3 × 0.145).
- The drawn Vm starts from the model vortex's own largest wind and approaches Vm*.
  - At Emanuel's (2000) observed average rates, up 12 and down 8 m/s per day (question 134; before, **A**: an
    e-folding time of 1 day).
- Vm never exceeds Vm*.

**Outer radius r0.**
- **A, bounded by sources**: r0 = min(r_model, c V_p / |f|, R_Rh).
  - r_model is the radius at which the model vortex's azimuthal-mean tangential wind falls to the environment's, so
    the object stays inside the model's own vortex (ruling 7).
  - V_p/f is the f-plane scale (Chavas & Emanuel 2014; Khairoutdinov & Emanuel 2013).
  - R_Rh = √(Vm/(2πβ)) is the vortex Rhines scale (Lu & Chavas 2022, eq. 4), which caps size where f is small.
  - **c is not known** (no prefactor seen); 0.1 is a placeholder to be checked against Chavas & Emanuel 2010:
    Earth's median r0 is 423 km.
- **rm** follows from Vm and r0 through the profile below (CLE15: one radius and Vm determine the rest).

**The wind profile.** Chavas, Lin & Emanuel 2015:
- inner Emanuel & Rotunno 2011, (M/Mm)^{2−Ck/CD} = 2(r/rm)² / (2 − Ck/CD + (Ck/CD)(r/rm)²);
- outer Emanuel 2004, ∂M/∂r = (2 CD/W_cool)(rV)²/(r0² − r²);
- CD = 0.0015, W_cool = 0.002 m/s, Ck/CD = 1 (values as in Lu & Chavas 2022). **A** on other planets: W_cool is
  the radiative subsidence; the model's own clear-sky cooling rate could replace it.
- **Fallback**: Holland 1980 eq. 4, which has f explicitly, with B from eq. (8) for the given pressure drop (1 ≤ B ≤
  2.5).
- **Inflow**: a surface inflow angle **A** (about 20°; no paper was opened for it).
- **Asymmetry**: half the translation speed added (**A**).

**Moving and ending.** The centre is the model vortex's centre, interpolated between hours. The storm moves as the
model's vortex does (Yan & Yang: drift mainly with the environmental wind). It ends when the model's vortex is lost,
when VI exceeds the threshold, or when it moves over land.
- Over land, Vm and r0 decay over a transient period (Chen & Chavas 2023: towards near-zero potential size, over
  time, not at once). Vm falls at 20 m/s per day (Emanuel 2000, p. 1148; before, **A**: an e-folding time of 12 h).
- It fades out over 6 h (**A**).

**Slow rotators and tidally locked planets** (where the papers allow):
- f is small, so V_p/f is large and the Rhines scale caps r0: storms are larger and fewer (Garcia et al. 2024; Yan &
  Yang 2020: about 1500 km on the day side).
- They form near the substellar point, where PI is highest (Yan & Yang 40 d; Garcia et al. 2024). None form on the
  night side under an inversion (Garcia et al.); the VI test fails there.
- At P ≳ 16 d with Earth's flux and pressure, PI is too low for any (Komacek).
- A lower surface pressure helps and a higher one hinders (Komacek Table 2). The design takes this only through PI and
  VI, computed from the run's own fields. No direct pressure term (**A**: none is known).

### 12.4 Keeping the model's cell means (ruling 7, rule 1)

**Wind.**
- Let V_S(x) be the storm's wind and V_m(x) the model vortex's own azimuthal-mean wind around the same centre (from
  the smooth model field).
- Inside r0 the drawn wind is the model's smooth wind plus Δ = (V_S − V_m) χ(x), where χ is 1 inside r0 and 0
  outside, with a short taper to r0.
- Then, in every model cell (its bent region, as §2 rule 1), the cell mean of Δ is subtracted where χ > 0:
  Δ' = Δ − (mean_cell Δ / mean_cell χ) χ.
- Every cell's mean wind vector is therefore the model's. Outside r0 nothing changes. At r0 the two profiles meet, as
  r_model is where they agree.
- The correction is constant per cell inside r0, as the closing factors of the drawing are.

**Pressure.**
- The pressure of S comes from gradient-wind balance of its own profile (Holland 1980 eq. 4; Chavas, Reed & Knaff 2017
  eqs. 1, 11–13), with the model's surface density.
- Its cell means are closed in the same way.
- The isobars and the H/L marks read the sum, so they follow the same object.

**Rain, cloud and cloud water.**
- Near the centre g is replaced by a spiral with an eye (§4, tested at step 1086): bands as logarithmic spirals at the
  inflow angle (**A**), an eye of radius about rm/2 (**A**), and the eyewall at rm.
- Rain and cloud then follow from g with the cell totals kept, by the existing fits and closing factors (rules 1–2):
  the storm moves rain inside each cell and adds none.

**Not represented**:
- the far inflow beyond r0, which the model has only at its own resolution;
- the storm's effect on its environment (no feedback, rule 7);
- the secondary circulation aloft;
- the cold wake in the sea;
- eyewall replacement;
- extratropical transition (it simply ends when the warm core is lost).

### 12.5 What each map shows (switch on)

| Map | With an invented storm |
|---|---|
| Winds (particles) | the closed wind Δ' added inside r0, at the surface; at 850 and 250 hPa none (**A**: the profile is a surface one) |
| Pressure lines, H/L | psl with the storm's closed pressure; L at the storm's centre labelled invented, with no pressure while question 133 is open |
| Rain, clouds, planet | the spiral in g; brightness from its cloud water as now |
| Clicked place | model cell values, and below them "invented: wind … m/s, pressure … hPa" |
| Caption | "Invented storms: on (n shown); drawn, not the model's" |
| Smooth / Model grid view | no storms |

### 12.6 What I needed from the owner (answered: question 114, §12.7)

1. The go, and whether the switch is off by default.
2. **Ck/CD = 0.7** for PI (Komacek) or the 0.75–1.5 range of Emanuel 1995. And CD, W_cool for the profile (Lu & Chavas
   2022 values), or the model's own radiative cooling for W_cool.
3. **Earth's genesis thresholds** (VI 0.145, |η| 1.2 × 10⁻⁵ s⁻¹, PI 33 m/s) as fixed numbers on every planet, or
   relative ones (for example |η| against |f| of the place).
4. The prefactor c of r0 = c V_p/f: to be measured on the Earth run against r0 ≈ 423 km (Chavas & Emanuel 2010), once
   (a calibration on Earth, rule 5).
5. Whether storms need PI at hourly resolution (only 5-daily T and q profiles are saved; the weather stream would need T
   and q at 600 hPa, or a PI field, for hourly).
6. The assumptions marked **A**:
   - the intensification time;
   - the land decay time;
   - the inflow angle;
   - the eye size;
   - the translation asymmetry;
   - the fade-out time.
7. Full texts behind paywalls (`docs/papers/tropical_cyclones.md` §5): above all Chavas, Lin & Emanuel 2015, Chavas &
   Emanuel 2014, Tang & Emanuel 2012 and Hoogewind et al. 2020.


### 12.7 As built (owner's go, question 114, 2026-12-18)

The owner's rulings: go; the switch **on by default inside Drawn detail**, never in the Smooth view; Ck/CD = 0.7 for every
planet (an assumption, Komacek et al. 2020); Earth's genesis thresholds as physical numbers on every planet, no
rescaling, no latitude; size from the papers if they give it; PI and ventilation from the 5-daily profiles,
interpolated in time; the open assumptions proposed, marked and listed with a DOI. The constants and their sources
are in `docs/papers/tropical_cyclones.md` §7. Where the build differs from §12.1–12.5:

- **Code.** `toyclim-core/src/atlas/detail/storms.rs` (the physics, the tracker, the storm layer and its closure, the
  swirls); `detail::HourInputs` draws an hour with or without them (the one way an hour is drawn: paused, in
  playback, for the disk cache); `toyclim-godot` finds the run's tracks once, in the background, when a run opens with
  the switch on (8.8 s for a year of 6-hourly T42 output, 2.4 s for a month of hourly, when built; since the
  tracking of questions 116 and 117 a track also continues on weaker lows, whose potential intensity is computed too:
  36 s at 2 threads, 14–15 s at 16 threads on a loaded machine, after the potential intensity of each snapshot was made
  parallel).
- **The vortex** (A): a sea-level minimum at least 2 hPa below the mean of its 7 × 7 cells, cyclonic at 850 hPa
  (ζ f > 0), a warm core at 250 hPa (its 3 × 3 mean at least 0.5 K above its 7 × 7 mean, after Yan & Yang) and not a
  cold core at 850 hPa (a crude Hart 2003 phase test). Only such a vortex starts a track.
- **Tracking** (questions 116, 117; 2026-12-18): a track continues on any cyclonic sea-level minimum whose 3 × 3 mean
  |ζ850| is at least 0.5 × 10⁻⁵ s⁻¹ (Bengtsson et al. 2007, Tellus 59A, 539); it joins the nearest candidate within
  8° of great-circle distance per 6 h (41 m/s) and bridges gaps of up to 18 h (two missed 6-hourly steps; Ullrich &
  Zarzycki 2017, GMD 10, 1069, TempestExtremes). Identity and drawing are separate.
- **Drawn while tropical** (owner, 2026-12-18): the storm's whole addition is multiplied by smoothstep(0, 0.5 K) of
  the warm core (A), and, where the run saves `thk900_600` (or `phi600` and `phi900`) hourly, by a 2 m ramp below Hart's (2003) B = 10 m
  (900–600 hPa thickness across the motion, 500 km semicircles, 24 h mean). Tropical again within 18 h, it is drawn
  again with no genesis wait, drawn across the gap with its weight interpolated in time (as TempestExtremes bridges
  a gap, `--maxgap 2`; owner, step-2 ruling); after more than 18 h without, measured also on the point that ends
  it, the rest of the track is the model's own low (A).
- **Genesis** on 24-hour means of VI, |η| and PI at the vortex (Hoogewind's daily means), the PI and χ of the 7 × 7
  sea-cell mean column, interpolated linearly between the 5-daily snapshots. Over land or sea ice (sea fraction
  below 0.5) the storm decays.
- **Strength** (question 134, option b): Vm moves towards 0.85 × the ventilated PI at Emanuel's (2000) observed
  average rates, up 12 and down 8 m/s per day over sea (p. 1144), down 20 m/s per day towards 0 over land or ice
  (p. 1148); observed on Earth, an assumption on other planets. (Before: an e-folding time of 1 day, Hoogewind et
  al. 2020, and 12 h over land.) It is drawn while it is stronger than the model's own vortex.
- **Size**: 0.62 × (0.69 before 2026-12-22) the Chavas & Reed 2019 bound (r0 against r2), capped by the radius at which the model vortex's own
  azimuthal wind falls to 2 m/s; shrunk by 0.8 until the CLE15 profile joins. The factor is calibrated once on Earth,
  on the measured median radius of 12 m/s winds, 197 km (Chavas & Emanuel 2010; `docs/tuning.md`). The profile has
  CLE15's eye ((r/rm)^0.15 inside rm, p. 3657). From that first profile's radius of 17.5 m/s wind, Chavas & Knaff
  (2022, eqs. 2–4, 7, published constants) give the radius of largest wind (from 20 m/s, their data's range), and the drawn profile is
  CLE15's from (vm, rm): the outer radius follows. Drawn central pressures are too low (question 133, NOT MET also
  with this radius; the L shows no pressure, only "invented").
- **850 hPa**: the gradient wind (surface wind / 0.85) is added at 850 hPa too; 250 hPa: none.
- **Translation asymmetry**: not added (TE12 eq. 5 is not used for drawing): the model's own background wind under
  the storm already carries it.
- **Fade-out**: with the warm core (above); a storm also ends when it is no longer stronger than the model's vortex
  or the track is lost.
- **On the maps**: the storm's closed wind and pressure are added to the 720 × 360 wind and pressure images the
  shaders draw (particles, isobars), so a storm's eye is drawn at 0.5° there and finer in the cloud and rain
  drawing (the swirl in `detail.gdshaderinc`, the same formula as `storms::swirl_g`). The winds map has no drawn
  clouds: there the view menu's "Drawn detail (invented)" adds only the storms (default: Smooth, no storms).
  The L of a storm is orange and labelled "invented"; the model's own low under it is not drawn twice.
- **Playback** blends the hours' images as before: a storm moving fast between two 6-hourly hours can look doubled
  half-way; hourly output does not show this.
- **Clicked place**: a line of its own, "Invented storm here (drawn in, not the model's): adds … m/s of wind and …
  hPa; its strongest wind … m/s", below the model cell's value, which stays the model's.
- **Limits**: at most 16 storms at once in the shader (measured: at most 3 at one hour, in the Earth year and in the
  hourly month; beyond 16 the viewer counts those left out); without the 5-daily T and q profiles no storm is drawn
  and the caption says why.

- **Listing for records** (2026-12-18): `toyclim storms <run>` writes every point of every track of the model's vortices
  (`listing`, `all_tracks`), read by `tools/storm_stats.py`, which compares with IBTrACS (`docs/storm-statistics.md`).
  A record only; nothing in the rules is tuned to it.
