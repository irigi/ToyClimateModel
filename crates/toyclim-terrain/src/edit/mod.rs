//! G3b, the editing modes of the world generator (SPEC.md P10; `docs/plans/explorer-worlds-vegetation.md`
//! §3.2): image input for the import (`png`, `tiff` on `inflate`; no crate beyond SPEC.md §2).
//! Later in this module: alternative Earths from ETOPO and painted worlds.

pub mod inflate;
pub mod png;
pub mod tiff;

#[cfg(test)]
mod tests;
