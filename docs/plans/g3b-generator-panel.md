# Design note: the world generator panel in the viewer (P10 G3b)

Date: 2026-12-18. Branch `p10-g3b-paint`. **Design only: no code, no run.** The viewer (`godot/`,
`crates/toyclim-godot/`) is Opus 2's code; this note says what the generator side offers and what
a panel would need, so that the owner and Opus 2 can decide. It refines
`explorer-worlds-vegetation.md` §3.6 ("the Godot generator panel": preview in under a second,
bake in the background, painting tools, "run this world").

## 1. What exists on the generator side (measured on this branch)

All three modes are plain functions of `toyclim-terrain` with serde settings, each writing a world
folder (`heightmap.npy`, `world.json`, a schema-2 TOML) that remakes itself from `world.json`:

| Mode | Settings type | Function | CLI | Time at 0.25° (2 threads free) |
|---|---|---|---|---|
| import (G3a/G3b PR 1) | `world::ImportRequest` + `import::Vertical` | `world::import_world` | `toyclim world import` | PNG 4.2 s (TropoPlate), GeoTIFF 1 arc-min 38 s |
| alternative Earth (PR 2) | `edit::earth::EarthSettings` | `edit::earth::earth_world` | `toyclim world earth` | a few s (ETOPO5 read dominates) |
| painted (PR 3) | `edit::paint::PaintSettings` | `edit::paint::paint_world` | `toyclim world paint` | 5.1 s (mask, ridges), 6.6 s (sketch) |
| generated (G1, Opus 4) | `generate::GenerateSettings` | `generate::…` | `toyclim world generate` | (not measured here) |

None of them needs Godot; none uses `unsafe`; all are single-threaded and deterministic.

## 2. What the panel would do

Four tabs, one per mode, sharing one preview and one "make world" button.

1. **Import:** a file picker (PNG, TIFF/GeoTIFF, `.npy`); the vertical options (scale, sea level,
   land fraction, or "estimate"); the estimate shown before baking (`import::estimate_vertical`
   reports the rule it used).
2. **Alternative Earth:** a list of edits in order (sea level, scale range, strait, move), each with
   its region drawn on the map (a box or polygon tool) or picked from the presets
   (`edit::earth::PRESETS`); the edit reports (`EditReport`) shown as text.
3. **Painted:** a canvas at the image's size (default 720 × 360, 2:1) with a land/sea brush, a grey
   brush (sketch mode), and a ridge-stroke tool (polylines with a height and width per stroke, which
   are exactly `RidgeLine` in the settings). Saving writes the PNG and the settings TOML.
4. **Generated:** the `[generator]` settings (Opus 4's).

**Preview.** The panel calls the same function at a coarse resolution: `resolution_deg = 2.0`
(90 × 180) for paint; a strided ETOPO for alternative Earth. The distance transform in
`edit::paint` is O(n) sweeps, so 90 × 180 takes milliseconds (to be measured when built). The
preview shows the map with the coast, the hypsometry against Earth's, and the land fraction.

**Bake.** The full resolution in a background thread (`std::thread::spawn` in `toyclim-godot`,
as the viewer already does for runs, `idle.rs`), with a cancel button; it writes `worlds/<name>/`.

**Run this world.** The written TOML goes into the viewer's run list (`catalog.rs` lists cases);
the panel offers "run 30 days at T21" with the same machine budget as the viewer's runs.

## 3. What it needs from each side

**From the generator (this session, small, additive):**

- a *preview* entry point per mode that returns the heightmap in memory instead of writing files
  (`edit::paint::paint` already does; `edit::earth::apply` does for an in-memory base);
- settings and reports are already serde: the panel can round-trip them as JSON through GDExtension
  without new types.

**From the viewer (Opus 2's code, not touched here):**

- GDExtension functions `world_preview(mode, settings_json, resolution) -> PackedFloat32Array` and
  `world_bake(mode, settings_json, name) -> job id`, plus a job-status call. They are a thin layer
  over the functions above (the same pattern as `catalog.rs` `list_cases`);
- a canvas painting tool (Godot `Image` + `ImageTexture`, brush ops in GDScript), saving a PNG;
- region tools on the existing map view (box, polygon) producing `[lon, lat]` lists.

## 4. Design choices to settle

- **Where paintings live:** under `worlds/<name>/paint/` beside the world (proposed), so that
  `world.json`'s hashes refer to files that travel with the world.
- **Undo:** the panel keeps the settings history; a world is always remade from settings, never
  edited in place.
- **The grey brush in sketch mode orders heights, it does not set them** (rank mapping to Earth's
  hypsometry). The panel must say so, or offer a "metres" mode that writes a 16-bit PNG and
  imports it with `--vscale` (the import path), so that a user who wants exact heights has them.

## 5. Questions for the owner (to be numbered when filed)

- Is the panel wanted in V2 (after P8), or earlier as a separate stage?
- Should "run this world" from the panel be limited to short runs (30 days at T21) while the machine
  is shared?

## 6. Measured, expected, not done

- **Measured:** the bake times in the table (this branch, release build, one thread each).
- **Expected, not checked:** preview at 2° in milliseconds; the GDExtension layer being as thin as
  `catalog.rs`.
- **Not done:** no viewer code, no GDExtension function, no change to `godot/` or
  `crates/toyclim-godot/`.
