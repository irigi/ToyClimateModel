//! Viewer products from saved runs and live snapshots (SPEC.md §9.6 P9, stage V0).
//!
//! No Godot dependency: `toyclim-godot` wraps these for the explorer. Everything here is
//! display-side post-processing of model output; nothing feeds back into the model.
//!
//! - [`archive`]: open a run directory (`meta.json`, `climatology/`, `fields/`).
//! - [`detail`]: drawn fine detail for the live planet view, **invented** and labelled,
//!   with the model's cell means kept (`docs/plans/fine-detail.md`).
//! - [`time`]: the explorer's time scales (year, season, month, snapshot) and seasons as
//!   quarters of the orbit.
//! - [`flow`]: winds, Ekman drift, pressure centres, heat transport, meteogram (V1).
//! - [`height`]: the one height correction below the model cell, t − Γ (z − z_model) with the
//!   model's own lapse rate per cell and month (question 197).
//! - [`koppen`]: Köppen–Geiger classes (port of `tools/koppen.py`, Peel et al. 2007) and
//!   the 14 plain classes of the explorer legend.
//! - [`products`]: the explorer's maps on a regular display grid.
//! - [`regrid`]: smooth, non-overshooting interpolation to the display grid.
//! - [`relief`]: a heightmap averaged to the display grid (elevation and land fraction).
//! - [`surface`]: the diagnostic surface colour of the live planet view.
//! - [`weather`]: the run's 6-hourly weather stream (V1).

pub mod archive;
pub mod detail;
pub mod flow;
pub mod height;
pub mod koppen;
pub mod products;
pub mod regrid;
pub mod relief;
pub mod surface;
pub mod time;
pub mod weather;

pub use archive::RunArchive;
pub use products::{Product, ProductImage};
pub use relief::Relief;
pub use time::TimeSel;
