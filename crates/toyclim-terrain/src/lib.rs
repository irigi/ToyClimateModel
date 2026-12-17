//! World generator of P10 (SPEC.md §9, P10; `docs/plans/p10-tectonic-history.md`). No Godot
//! dependency, no `unsafe`.
//!
//! Built so far: **G3a, the import** (`import`): any heightmap becomes a world directory
//! `worlds/<name>/` with the heightmap in the model's convention, `world.json` and a schema-2
//! world TOML ready to run. **G1a** (`plates`, on `grid` and `elevation`): plates on an icosphere
//! moving about Euler poles, with sub-cell edges (`docs/plans/p10-plates-design.md`): spreading and
//! subduction, sea-floor depth from age, continents by isostasy, sea level from a conserved ocean
//! volume; acceptance rows 2, 8, 9, 11 and 12 (`plates::tests`). G1b, the remap (G2) and the editing
//! modes (G3b) follow in that order.

#![forbid(unsafe_code)]

pub mod elevation;
pub mod grid;
pub mod import;
pub mod plates;
pub mod world;

#[cfg(test)]
mod tests;
