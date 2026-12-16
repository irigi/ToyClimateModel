//! World generator of P10 (SPEC.md §9, P10; `docs/plans/p10-tectonic-history.md`). No Godot
//! dependency, no `unsafe`.
//!
//! Built so far: **G3a, the import** (`import`): any heightmap becomes a world directory
//! `worlds/<name>/` with the heightmap in the model's convention, `world.json` and a schema-2
//! world TOML ready to run. **G1a, first part** (`history`): plates on an icosphere moving about
//! Euler poles, the cover rules (spreading gaps, subduction in converging overlaps) and the
//! sea-floor depth from age; acceptance rows 8, 9 and 12 pass, row 11 does not yet (see
//! `history::tests`); isostasy of continents and the sea level are not built. G1b, the remap (G2)
//! and the editing modes (G3b) follow in that order.

#![forbid(unsafe_code)]

pub mod history;
pub mod import;
/// Prototype: plates with sub-cell edges (`docs/plans/p10-plates-design.md`).
pub mod plates;
pub mod world;

#[cfg(test)]
mod tests;
