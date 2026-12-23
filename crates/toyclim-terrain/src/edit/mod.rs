//! G3b, the editing modes of the world generator (SPEC.md P10; `docs/plans/explorer-worlds-vegetation.md`
//! §3.2): image input for the import (`png`, `tiff` on `inflate`; no crate beyond SPEC.md §2).
//! Alternative Earths (`earth`): a base map and ordered edits, recorded in `world.json`.
//! Painted worlds (`paint`): a mask or grey sketch and ridge strokes, relief from Earth's
//! hypsometry.

pub mod earth;
pub mod inflate;
pub mod paint;
pub mod png;
pub mod tiff;

use std::path::{Path, PathBuf};

/// The world TOML of [`crate::world::world_case`] relabelled for an editing mode: the header's
/// command and the description's "(imported heightmap)" replaced by `command` and `label`. The
/// description is changed as a TOML value (any text is escaped by the serialiser), not as text.
pub(crate) fn relabel_case(case: &str, command: &str, label: &str) -> Result<String, String> {
    let split = case
        .lines()
        .take_while(|l| l.starts_with('#'))
        .map(|l| l.len() + 1)
        .sum::<usize>();
    let (head, body) = case.split_at(split);
    let mut t: toml::Table = body.parse().map_err(|e| format!("world TOML: {e}"))?;
    if let Some(toml::Value::String(d)) = t.get_mut("description") {
        *d = d.replacen("(imported heightmap)", &format!("({label})"), 1);
    }
    let body = toml::to_string(&t).map_err(|e| e.to_string())?;
    Ok(head.replacen("`toyclim world import`", command, 1) + &body)
}

/// The parent folder of a world, from its `world.json` path (made absolute first, so that a
/// bare `world.json` in the world's own folder gives that folder's parent).
pub(crate) fn worlds_dir_of(world_json: &Path) -> Result<PathBuf, String> {
    let abs =
        std::path::absolute(world_json).map_err(|e| format!("{}: {e}", world_json.display()))?;
    abs.parent()
        .and_then(Path::parent)
        .map(Path::to_path_buf)
        .ok_or_else(|| format!("{}: world.json has no folder", world_json.display()))
}

#[cfg(test)]
mod earth_tests;
#[cfg(test)]
mod paint_tests;
#[cfg(test)]
mod tests;
