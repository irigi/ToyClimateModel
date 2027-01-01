# toyclim

toyclim is a climate model for invented worlds. It computes the weather and climate of a whole planet: winds,
clouds, rain and snow, sea ice and a wind-driven ocean. It runs on a laptop, and a viewer shows the results as maps,
a globe and climate charts. The aim is a climate that is plausible and agrees with published results of larger models,
not a forecast of Earth's weather.

The project is a work in progress. [What it can and cannot do](#what-it-can-and-cannot-do) says how far it has been
tested.

## Gallery

All pictures are screenshots of the viewer on `main` (commit c63fe86, 2026-12-18). Each caption names the run that
made it and says whether anything in it is **invented detail**. Invented detail is drawn for looks only: it is never used in the
climate maps, the scores or the values of a clicked place.

<table>
<tr>
<td width="50%"><img src="docs/readme/temperature.jpg" alt="Map of annual mean near-surface temperature on Earth"></td>
<td width="50%"><img src="docs/readme/rain_july.jpg" alt="Map of July rainfall on Earth"></td>
</tr>
<tr>
<td><b>Temperature, annual mean.</b> Earth at T42 (a grid of about 2.8°) with prescribed sea temperatures: year 7
of the Earth gate run (<code>out/p9/t42_explorer</code>, progress entry of 2026-12-07, P9 stage V1). Smooth view:
values are interpolated between model cells. No invented detail.</td>
<td><b>Rainfall in July.</b> Same run. The monsoon over India and South-East Asia and the rain band north of the
equator are the model's own. No invented detail.</td>
</tr>
<tr>
<td><img src="docs/readme/winds.jpg" alt="Map of surface winds with moving particles, isobars and highs and lows"></td>
<td><img src="docs/readme/ocean.jpg" alt="Map of ocean currents shown as moving dots"></td>
</tr>
<tr>
<td><b>Wind particles.</b> Same run, one 6-hour step (day 2216.8). The dots move with the 10 m wind; red air is warmer
than average for its latitude, blue colder. White lines are isobars. The particle speed is exaggerated for display.
No invented detail.</td>
<td><b>Ocean currents, annual mean.</b> Earth with its own wind-driven ocean at T42, years 45–50
(<code>out/q38/t42/eq6</code>, P6b). The dots move with the top 50 m of water; their speed is exaggerated. The
western boundary currents such as the Gulf Stream are about 30–60 times too slow and far too wide (progress, P9 viewer
entry of 2026-12-17). No invented detail.</td>
</tr>
<tr>
<td><img src="docs/readme/drawn_detail.jpg" alt="Globe with drawn clouds and an invented tropical storm in the Bay of Bengal"></td>
<td><img src="docs/readme/storm.gif" alt="Animation of the drawn rain of an invented tropical storm"></td>
</tr>
<tr>
<td><b>Drawn detail, INVENTED.</b> The Earth run continued for 31 days with an hourly output
(<code>out/viewer/t42_detail</code>, progress entry of 2026-12-17 on drawn detail), day 2569.3. The cloud pattern
inside each model cell and the storm in the Bay of Bengal are invented. Each model cell's mean cloud cover is the
model's own; the storm is drawn only where the model has a warm-core low that passes published genesis tests.</td>
<td><b>An invented storm, INVENTED detail.</b> Same run, days 2568.7–2570.0, one frame every 2 hours. The rain
inside each model cell and the storm's spiral are drawn; each cell's mean rain is the model's own. The storm is
drawn on a low of the model in the Bay of Bengal (track 67 of the run in the viewer session's storm listing).</td>
</tr>
<tr>
<td><img src="docs/readme/generated_world.jpg" alt="Relief of a world generated from a plate history, on a globe"></td>
<td><img src="docs/readme/painted_world.jpg" alt="Relief of a world painted from a grey sketch, on a globe"></td>
</tr>
<tr>
<td><b>A generated world.</b> Continents made by <code>toyclim world generate --seed 1</code> on <code>main</code>
from a 500-million-year history of moving plates, then run for 30 days at T21 (2 threads, 269 s, no abort; progress
entry 2026-12-18 (7)). The blocky edges are the cells of the plate model; with <code>--fine</code> the command
adds fine relief and erosion. It did not pass its own rule. Known to be wrong with <code>--fine</code>: on six of nine test
worlds the highest land is lower than the rule allows, by up to 7 %; high plateaus are too smooth, coasts a little too toothed and
steeper to deep water than before, and there are no shelves. Some lakes and islands of one plate cell are lost. Relief made by the generator's rules; no invented detail from the viewer.</td>
<td><b>A painted world.</b> Made by <code>toyclim world paint</code> from a grey sketch and two ridge lines
(<a href="docs/examples/world_paint/sketch.toml"><code>docs/examples/world_paint/sketch.toml</code></a>). The relief between the painted
coasts is filled in from Earth's statistics. It ran 30 days at T21 (2 threads, 421 s, no abort). Relief made by the
painter's rules; no invented detail from the viewer.</td>
</tr>
</table>

## Build and run the viewer

You need git, [Rust](https://rustup.rs) (stable, 1.97 or newer) and [Godot](https://godotengine.org/download) 4.3 or
newer. These commands were run on Linux, in a fresh clone, with the standard Godot 4.3 download and Rust 1.99. The first
build took about 5 minutes on 2 cores.

```bash
git clone https://github.com/irigi/ToyClimateModel.git
cd ToyClimateModel
export GODOT4_BINARY=/path/to/Godot_v4.3-stable_linux.x86_64
./run --single --build-only                          # builds the model and the viewer's extension
"$GODOT4_BINARY" --headless --path godot --import    # once after cloning, or the viewer cannot load the extension
./run --single                                       # opens the start page
```

`--single` is for the standard Godot download. Without it, `./run` builds for a double-precision Godot build.

On the start page, pick "Test world, live". The model then runs inside the viewer at T21. The globe may open on the
night side: drag it round. Space starts and pauses the model.

To make a saved run and look at it, run the model on its own first. 30 days of the test world took 8 minutes on 2
threads (including a 2.5-minute build):

```bash
cargo run --release --bin toyclim -- run --config cases/viewer/testworld_t21.toml --out out/testworld --length 30day
./run --single -- --run-dir=out/testworld --map-id=temperature --projection=map --scale=now --index=6
```

The run saves a snapshot every 5 days; `--index=6` is the last one, day 30. Near the start it prints a warning
that the global-mean temperature is just outside the range the model has been tested in (see below). This case saves no
monthly means, so the Year, Season and Month maps stay grey; 30 days are weather, not climate.

Drag to turn the globe, use the wheel to zoom, press M to switch between globe and map, and click a place for its
values. All viewer options are listed under [Viewer](#viewer) below.

## What it can and cannot do

**What has been tested**

- **Earth with prescribed sea temperatures** (milestone P5, accepted 2026-12-05): 18 of 19 rows of the Earth gate
  met; snow in the northern hemisphere is the one that fails.
- **Earth with its own wind-driven ocean** (P6, closed 2026-12-15): 11 of 15 rows met at T42. Not met: the size of
  the ocean gyres, the east–west contrast of the oceans, the equatorial Pacific contrast, and southern sea ice.
- **Model defaults changed on 2026-12-18** (new shortwave radiation and cloud settings). The final Earth run with
  them is still running, so the two results above are for the earlier defaults.
- **The tested range** ([docs/tested-range.md](docs/tested-range.md)): mean surface pressure 0.5–3 bar and
  global-mean surface temperature 285–302 K. A run outside it is not refused, but the model says so.
- **Cost**: one Earth year at T42 with every map took 27 minutes on 12 threads (the gallery run). One year of a
  generated world at T21 took 11–13 minutes on 4 threads.
- **Same input, same output**: a run gives bit-for-bit the same result for the same configuration and build,
  whatever the number of threads and across a restart (checked since milestone M6).

**Known limitations**

- **Other planets are not validated yet.** Tidally locked and other exoplanet cases run, and the comparison with
  published benchmarks (P7) is under way. Some rows are already recorded as not met:
  - the night side of a fast tidally locked planet is too cold (225.6 K against about 240 K, Merlis & Schneider
    2010);
  - a run of a planet whose axis is tilted by 90° stops when its summer pole reaches 328 K and the air there hits
    the model's humidity limit (the case of Linsenmeier et al. 2015);
  - the tidally locked planet of Yang et al. (2013) reflects too little sunlight (albedo about 0.40 against 0.48).
- **The ocean is one wind-driven layer** over a still deep ocean. There is no deep circulation, and the western
  boundary currents are far too slow (see the gallery).
- **Vegetation does not yet change the climate.** The vegetation scheme passes its single-column tests but is not
  coupled in 3-D.
- **Local statistics, downscaling and biomes** (P8) are started but not accepted.
- **Generated worlds** are not finished. The fine relief added to them still shows the edges of the coarser grid
  and has too few plains (both recorded as not met). Their land stands too high: in the one world counted, 5 % of it lies below
  500 m, against 53 % on Earth. The energy budget of a high-relief world closes less well than
  Earth's.
- **Not goals**: forecasting, reproducing Earth in detail, atmospheric chemistry, a carbon cycle, and atmospheres
  very different from Earth's (Mars-like or Venus-like) before milestone P11.

## The plan and the papers

- [SPEC.md](SPEC.md) is the plan: the design, the milestones and their acceptance criteria. Its §11 lists the
  references.
- [docs/progress.md](docs/progress.md) is the log of every session, with the measured numbers and the open questions.
  Older entries are in [docs/progress/](docs/progress/).
- [docs/design-decisions.md](docs/design-decisions.md) has the owner's scoping decisions, and
  [docs/tuning.md](docs/tuning.md) every tuning change.
- [docs/papers/](docs/papers/) has notes on the papers the model uses, with the transcribed equations and constants.
  The papers themselves are not in the repository. Reference data is fetched by `tools/fetch_reference.py`, which
  records each source's citation and licence.
- PlaSim, ExoPlaSim and Isca are GPL models: toyclim is compared against them but contains none of their code.

---

The rest of this file is the reference for working on the code.

## Layout

| Path | What |
|---|---|
| `crates/toyclim-core` | numerics, models, physics, I/O (no Godot) |
| `crates/toyclim-headless` | the `toyclim` binary: run cases, benchmarks |
| `crates/toyclim-godot` | GDExtension for the viewer |
| `godot/` | Godot project (viewer) |
| `cases/` | TOML run configs: `core/` (Part I tests), `idealized/` (Held–Suarez family, TJ16), `bench/` (published comparators, e.g. the APE aquaplanet gate), `worlds/`, `scm/` (single-column cases) |
| `tools/` | Python analysis and plotting |
| `docs/` | progress log and acceptance figures |

## Build and test

Requires a recent stable Rust toolchain (tested with 1.97).

```bash
cargo build --release
```

```bash
cargo test --workspace
```

```bash
cargo fmt --all --check && cargo clippy --workspace --all-targets -- -D warnings
```

Long acceptance tests are `#[ignore]`d:

```bash
cargo test --release -- --ignored
```

Single precision build: add `--features toyclim-core/f32`.

## Run a case

```bash
cargo run --release --bin toyclim -- list-cases
```

```bash
cargo run --release --bin toyclim -- run --config cases/core/dummy.toml --out out/dummy
```

Output goes to `out/<run>/`: `meta.json` (grid, planet, config echo, git hash),
`fields/<field>_<step:06>.npy` (float32, Gaussian grid, `[lat][lon]` or
`[lev][lat][lon]`, row 0 = northernmost) and `diagnostics.csv`.

## Single-column model and scorecards

```bash
cargo run --release --bin toyclim -- scm --config cases/scm/dry_land_diurnal.toml --out out/scm/dry_land
```

```bash
python tools/scm_plot.py out/scm/dry_land -o out/scm/dry_land.png
```

A gate run is scored with `tools/scorecard.py <run> --suite aquaplanet` (writes
`docs/scorecards/<milestone>_<suite>_<date>.json`).

## Plot

```bash
pip install -r tools/requirements.txt
```

```bash
python tools/plot_field.py out/dummy analytic --kind map
```

`--kind` is `map`, `polar` or `zonal`; `--step N` picks an output step (default: last).

## Make a world (current state)

```bash
python tools/make_planet.py worlds/myworld.npy --seed 7 --land 0.35
```

Copy `cases/worlds/testworld_t21.toml` (config schema 2, SPEC.md §9.3.2) to
`cases/worlds/myworld.toml`, point `[surface] geography` at your file, and adjust the
system:

- `[star]` (T_eff, luminosity, mass in solar units) and `[orbit]` (`semi_major_axis` in AU,
  eccentricity, obliquity, `spin = "free" | "synchronous" | "resonant"`): the instellation,
  the year and, for locked spins, the rotation rate are derived. Explicit `instellation`,
  `year` or `[planet] rotation_rate` values are accepted only within 1% of the derived ones
  (or with `allow_inconsistent = true`).
- `[planet]` (radius, gravity, `rotation_period` for free rotation, negative = retrograde)
  and `[atmosphere]` (surface pressure, gas composition → R_d and c_p).
- `[[stations]]` where you want weather statistics.
- `weather = { every = "6h" }` (optional `fields`, `chunk_days`, `start`): the weather stream
  for the explorer's "Now" maps, wind particles and meteogram: 2-D fields every 6 h, stored
  as f16 in `weather/` (about 25 MB per field and year at T42). Output only.

World physics (typed blocks): `[radiation] scheme = "gray"`, `[boundary_layer] scheme =
"kprofile"` (bulk surface fluxes with Louis stability and Charnock roughness, K-profile
boundary layer solved implicitly with the surface energy balance), `[convection] scheme =
"sbm" | "dry" | "none"`, large-scale condensation when `[moisture]` is present, and
`[dynamics] energy_fixer = true`. Near-surface fields `tas`, `huss`, `uas`, `vas`, `sfcwind`,
`gust` are true 2 m / 10 m diagnostics; `t_low`, `u_low`, `v_low`, `wind_low` are the lowest
model level; `psl` is sea-level pressure. `[dynamics] tracer_transport = "semi_lagrangian"`
carries humidity on the grid (the moist world cases use it). Precipitation has an ice phase:
`prsn` is snowfall, `melt` the snow melted on the way down. `[radiation] reflectance` reflects
a fraction of the incoming sunlight at the top (a stand-in for clouds until P4; 0.23 in the
world cases).

Surface (`[surface]`, `[surface.ocean]`, `[surface.land]`, `[surface.sea_ice]`): every cell has
fractions of open ocean, sea ice and land (from the heightmap). Slab ocean or fixed SST;
zero-layer sea ice (`initial_thickness` for an ice-covered start); 5-layer soil, bucket and
snowpack on land; albedos per tile in two bands. Fields: `ts` (cell-mean skin temperature),
`tos` (mixed layer), `sic` (ice concentration of the ocean part), `sit` (ice thickness per
ocean area, m), `snw` (land snow, kg m⁻²), `mrso` / `bucket` (soil water), `mrro` (runoff),
`ice_cap_flux`, `land`. `tools/scorecard.py out/<run>` prints global means and the energy and
water closures of atmosphere and surface.

Settings outside the supported envelope (SPEC.md §9.2 P-5) are logged as warnings. Then:

```bash
cargo run --release --bin toyclim -- run --config cases/worlds/myworld.toml --out out/myworld
```

```bash
python tools/station_stats.py out/myworld precip --scale 3600 --unit mm/h --thresholds 0.1,2,20 --by-month
```

```bash
python tools/koppen.py out/myworld
```

`tools/moist_stats.py` (precipitation/evaporation), `tools/zonal_mean.py` (circulation),
`tools/tidally_locked.py` and `tools/plot_field.py` give more views. Physics available so
far: dry Held–Suarez-type forcings, the TJ16 moist Held–Suarez bundle, and world physics
(gray radiation, K-profile boundary layer with the coupled surface solve, dry adjustment,
simplified Betts–Miller convection, large-scale condensation with ice and snowfall), slab or
fixed-SST ocean with sea ice, land with soil layers, a bucket and snow. See `docs/progress.md` for what is validated and what is not.

## Viewer

Needs Godot 4.3 or newer. By default `./run` targets a **double-precision** Godot build
(the owner's): it dumps that binary's API once, builds `toyclim-godot` against it, copies
the library to `godot/bin/` and opens the viewer. For a stock Godot download use
`./run --single`. The binary is `$GODOT4_BINARY`, else `~/.local/bin/godot4`, else
`godot4`/`godot` on `PATH`.

Plain `./run` opens the **start page**: first a short list of recommended runs and live
cases (`godot/recommended.json`; each says which maps it lacks; entries whose folder is
missing are left out), then, behind "All runs", the saved runs under `out/` that the
Explorer can show (name, grid, length, contents; `*` marks a planned length where the run
wrote no diagnostics) and, behind "All cases", the live cases with maps
(primitive-equation cases with a surface), the cases that cannot start here with the
missing input file named, and a button to the Expert view, which reaches every case under
`cases/` (the shallow-water and dynamical-core test cases too). The live cases for watching
the model are in `cases/viewer/` (test world, ocean planet, tidally locked planet; T21,
present physics, committed inputs only). `--runs-dir=<folder>` lists another runs folder,
and `--data-root=<folder>` names where the git-ignored input files of the cases
(`reference/derived/…`) are, e.g. the main checkout from a git worktree:

The start page also lists the worlds under `worlds/` (`--worlds-dir=<folder>`). Each opens the page **"Locked world"**:
click the place where the star shall stand overhead for good, choose the star, its light and the depth of the sea, and
"Make the case" writes a case into the world's folder and opens it, paused. Without tilt the star stands over the equator
only, so of the place clicked the longitude counts; the page says how high the star stands there. TRAPPIST-1 needs a
spectrum file that is not in git (`tools/star_spectra.py` makes it); without it the star is grey. Such a planet is for
information, not a tested climate. From the command line:
`./run -- --locked=testworld --star=sun --pick=35,215 --light=1361 --sea=1 [--turn] [--make-case]`.

To put the star over a place off the equator, turn the world: the page's button "Turn the world: place to the equator"
(`--turn`), or

```bash
cargo run --release --bin toyclim -- world turn testworld --lat 35 --lon 215 --name testworld_t35
```

Both write a new world beside the old one, which stays. The place moves along its meridian to the equator; each new
pixel takes the nearest old one. It is another planet: other land comes to lie at the poles. Plate history and saved runs
stay with the old world. `world turn --remake <world.json>` makes it again if the old map has not changed.

```bash
./run -- --runs-dir=/path/to/ToyClimateModel/out --data-root=/path/to/ToyClimateModel
./run -- --case=galewsky --field=vor --run
```

Viewer options after `--`: `--runs-dir=`, `--data-root=`, `--case=<name anywhere under cases/, or a path>`,
`--field=`, `--level=`, `--run`, `--sps=<steps per second>`, `--map`, `--expert`,
`--screenshot=<png> --after=<seconds>`. Keys: space run/pause, M map/globe, Tab
Explorer/Expert (only cases with near-surface temperature have Explorer maps); drag rotates,
wheel zooms; click a place for its climate chart (live: its present values) and the model
cell's value. Exactly one panel is shown on the left;
it scrolls when the window is short. Headless checks (after `./run --build-only`):
`godot4 --headless --path godot --quit-after 600` (the default case runs), and
`scripts/viewer_check <run> [runs folder] [data root]` (the left panel after start, Tab and
a change of case, at 1600 × 900 and 1280 × 720, for the start page, a case without
temperature, a full-physics case and the saved run; every map draws or is greyed out with
its reason; both views, the cell value of a click, no empty chart box, a case with a
missing input file; and the live maps of `cases/viewer/` after two model days).

**Explorer** (SPEC.md P9): named maps (live planet, rainfall, temperature, humidity,
climate classes, relief, cloud cover) with atlas legends, a timeline (year, season, month,
now) and a Walter–Lieth climate chart for a clicked place. It opens by itself for live
cases with near-surface temperature, and plays back saved runs. Maps that the run or the
live model has no data for are greyed out, with the reason under the map list; a live
model that has not run yet says so above the map. **Smooth / Model grid**: the maps are
drawn smooth by default (cubic interpolation between the model cells, never beyond the
values of the neighbouring cells; no finer detail is added), or with each model cell flat;
the caption says which. Climate classes are always drawn per class, without blending:

```bash
./run -- --run-dir=out/p5/H/gates/gate_a --map-id=climate --projection=equal-area
```

Other planets: a tidally locked planet opens centred on its substellar point (found from the
run's mean incoming sunshine `rsdt`; live, from the case's orbit), with the day-night line
(gold dashes) and a gold ring at the substellar point on every map and scale; "Turn to the
night side" turns the view by 180° (`--far-side`). The planet map keeps the star's light at
every scale there. "Reduced to sea level" is offered only where the world has relief.
Climate classes and rainfall amounts are per 365.25 days and per twelfth of that on every
planet (the class limits are Earth amounts); a planet without seasons (no obliquity,
circular orbit) and a one-month calendar are classified from annual values, and the caption
says so (`tools/koppen.py` and `tools/downscale.py` follow the same rules; test:
`.venv/bin/python -I tools/test_koppen.py`).

Explorer options: `--run-dir=`, `--map-id=`, `--scale=year|season|month|now`, `--index=`,
`--anomaly`, `--alt` (temperature reduced to sea level), `--projection=globe|map|equal-area`,
`--pick=<lat>,<lon>`, `--raw=<variable>` (Expert view of a saved run), `--view=smooth|grid`. Headless check of a
saved run (every map at every scale): `godot4 --headless --path godot -- --run-dir=<run>`.
Screenshots of a run: `scripts/explorer_screenshots <run> <dir>`.
