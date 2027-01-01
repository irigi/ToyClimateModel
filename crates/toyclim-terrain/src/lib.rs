//! World generator of P10 (SPEC.md §9, P10; `docs/plans/p10-tectonic-history.md`). No Godot
//! dependency, no `unsafe`.
//!
//! Built so far: **G3a, the import** (`import`): any heightmap becomes a world directory
//! `worlds/<name>/` with the heightmap in the model's convention, `world.json` and a schema-2
//! world TOML ready to run. **G1a** (`plates`, on `grid` and `elevation`): plates on an icosphere
//! moving about Euler poles, with sub-cell edges (`docs/plans/p10-plates-design.md`): spreading and
//! subduction, sea-floor depth from age, continents by isostasy, sea level from a conserved ocean
//! volume; acceptance rows 2, 8, 9, 11 and 12 (`plates::tests`). **G1b in part**: pieces and plates,
//! collisions, mountain belts, joins and their decay (row 10). **Generated worlds, short form**
//! (`generate`, `world::generate_world`): a seeded start of old continental cores on plates with
//! simple motions, the history, and its last moment written as a world. Missing: rifting, arcs,
//! hotspots. **G2 in part** (`relief`): step a, a moment rasterised to the fine grid keeping every cell's mean;
//! missing: fine detail, erosion and drainage, shelves. **G3b, in part** (`edit`): PNG and GeoTIFF input for the
//! import; alternative Earths (`edit::earth`). **G5 in part** (`history`): the moments of a history as
//! files for the viewer's plate-history mode.

#![forbid(unsafe_code)]

pub mod edit;
pub mod elevation;
pub mod fine;
pub mod generate;
pub mod grid;
pub mod history;
pub mod history_edges;
pub mod history_view;
pub mod import;
pub mod locked;
pub mod ocean_ages;
pub mod plates;
pub mod relief;
pub mod turn;
pub mod world;

#[cfg(test)]
mod tests;
