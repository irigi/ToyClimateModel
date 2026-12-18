//! G3b, the editing modes of the world generator (SPEC.md P10; `docs/plans/explorer-worlds-vegetation.md`
//! §3.2): image input for the import (`png`, `tiff` on `inflate`; no crate beyond SPEC.md §2).
//! Alternative Earths (`earth`): a base map and ordered edits, recorded in `world.json`.
//! Later in this module: painted worlds.

pub mod earth;
pub mod inflate;
pub mod paint;
pub mod png;
pub mod tiff;

#[cfg(test)]
mod earth_tests;
#[cfg(test)]
mod paint_tests;
#[cfg(test)]
mod tests;
