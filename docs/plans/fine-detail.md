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

## 2. Seven rules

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
