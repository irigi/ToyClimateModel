# toyclim

A laptop-scale, qualitatively plausible spectral general circulation model for
worldbuilding, including exoplanets (tidally locked, slow and fast rotators).
Rust core, Godot viewer. See [`SPEC.md`](SPEC.md) for the design and milestones and
[`docs/progress.md`](docs/progress.md) for the current state, and
[`docs/design-decisions.md`](docs/design-decisions.md) for the owner's scoping decisions.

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
