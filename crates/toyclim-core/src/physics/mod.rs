//! Grid-point (column) physics (SPEC.md §9.3.3, §9.4).
//!
//! Every scheme implements [`column::ColumnScheme`] and updates the provisional column
//! state in order (sequential split). Two kinds of scheme lists exist:
//! - **idealized bundles** from `[forcing] type = ...` (Held–Suarez, tidally locked, TJ16
//!   moist Held–Suarez): frozen regression physics;
//! - **world physics** from the typed blocks of config schema 2 (`[radiation]`,
//!   `[boundary_layer]`, `[convection]`, `[condensation]`, `[clouds]`, `[dynamics.sponge]`),
//!   in the order of §9.3.3: radiation, surface fluxes + boundary layer + surface energy
//!   balance, dry adjustment, moist convection, large-scale condensation, evaporation of falling
//!   precipitation (off by default), precipitation fall, clouds, sponge.

pub mod boundary_layer;
pub mod budget;
pub mod clouds;
pub mod column;
pub mod condensation;
pub mod convection;
pub mod damping;
pub mod driver;
pub mod idealized;
pub mod radiation;
pub mod rain_evaporation;
pub mod rain_evaporation_ifs;
mod registry;
pub mod surface_flux;
mod world;

pub use clouds::CLOUD_KEYS;
pub use column::{ColumnCtx, ColumnScheme, ColumnState, SurfaceExchange, Workspace};
pub use condensation::Condensable;
pub use registry::build;
pub(crate) use world::lw_form;
pub use world::{build_world, check_exchange, kprofile, needs_surface, semigray, snow_roughness};

use crate::config::{Duration, PhysicsConfig, SchemeConfig};
use crate::planet::Planet;
use boundary_layer::KProfile;
use condensation::{LargeScaleCondensation, PrecipitationFall};
use convection::{DeepClosure, DryAdjustment, Shallow, SimplifiedBettsMiller};
use damping::Sponge;
use idealized::held_suarez::{Damping, HeldSuarez, TidallyLocked};
use idealized::tj16::{SurfaceTemperature, Tj16BoundaryLayer, Tj16SurfaceFluxes};
use radiation::cloud_optics::CloudOpticsParams;
use radiation::GrayRadiation;
use rain_evaporation::{EvaporationForm, RainEvaporation};
use surface_flux::{ExchangeParams, OceanScalarRoughness, SnowOnLand};

/// A list of schemes in call order.
pub type Schemes = Vec<Box<dyn ColumnScheme>>;

/// What the radiation needs from the star and the atmosphere.
#[derive(Debug, Clone, PartialEq)]
pub struct RadiationEnv {
    /// The star's spectrum: a blackbody at T_eff, or the `[star] spectrum` table.
    pub spectrum: radiation::spectrum::Spectrum,
    /// CO₂ volume mixing ratio \[ppm\].
    pub co2_ppm: f64,
    /// Interval between two physics calls \[s\] (the model step), where a scheme needs it.
    pub step: f64,
}

impl Default for RadiationEnv {
    /// The Sun as a 5772 K blackbody and 400 ppm (cases without `[star]` / `[atmosphere]`).
    fn default() -> Self {
        RadiationEnv {
            spectrum: radiation::spectrum::Spectrum::Blackbody(5772.0),
            co2_ppm: 400.0,
            step: 0.0,
        }
    }
}

impl RadiationEnv {
    /// From the derived system information of a schema-2 config: the star's spectrum (its
    /// table if `[star] spectrum` is set, else a blackbody at T_eff) and the CO₂ of the
    /// composition (0 if the composition has none). Fails only on an unreadable table.
    pub fn from_system(sys: Option<&crate::config::v2::SystemInfo>) -> Result<Self, String> {
        let d = RadiationEnv::default();
        let Some(s) = sys else { return Ok(d) };
        let spectrum = match &s.star.spectrum {
            Some(path) => crate::io::spectrum::read(std::path::Path::new(path))?,
            None => radiation::spectrum::Spectrum::Blackbody(s.star.t_eff),
        };
        Ok(RadiationEnv {
            spectrum,
            co2_ppm: co2_ppm(sys),
            step: d.step,
        })
    }

    /// The same with the model step \[s\].
    pub fn with_step(self, step: f64) -> Self {
        RadiationEnv { step, ..self }
    }
}

/// CO₂ \[ppm\] the radiation sees: of the composition (0 if it has none), 400 without one.
pub(crate) fn co2_ppm(sys: Option<&crate::config::v2::SystemInfo>) -> f64 {
    (sys.and_then(|s| s.composition.as_ref())).map_or(RadiationEnv::default().co2_ppm, |c| {
        c.get("CO2").copied().unwrap_or(0.0) * 1e6
    })
}

fn array<const N: usize>(
    t: &toml::Table,
    key: &str,
    default: [f64; N],
) -> Result<[f64; N], String> {
    match t.get(key) {
        None => Ok(default),
        Some(toml::Value::Array(a)) if a.len() == N => {
            let mut out = [0.0; N];
            for (o, v) in out.iter_mut().zip(a) {
                *o = v
                    .as_float()
                    .or_else(|| v.as_integer().map(|i| i as f64))
                    .ok_or_else(|| format!("{key} must be an array of {N} numbers"))?;
            }
            Ok(out)
        }
        Some(_) => Err(format!("{key} must be an array of {N} numbers")),
    }
}

fn num(t: &toml::Table, key: &str, default: f64) -> Result<f64, String> {
    match t.get(key) {
        None => Ok(default),
        Some(v) => v
            .as_float()
            .or_else(|| v.as_integer().map(|i| i as f64))
            .ok_or_else(|| format!("{key} must be a number")),
    }
}

fn boolean(t: &toml::Table, key: &str, default: bool) -> Result<bool, String> {
    match t.get(key) {
        None => Ok(default),
        Some(v) => v
            .as_bool()
            .ok_or_else(|| format!("{key} must be true or false")),
    }
}

/// A time given as a duration string (`"40day"`) or seconds.
fn seconds(t: &toml::Table, key: &str, default: f64) -> Result<f64, String> {
    match t.get(key) {
        None => Ok(default),
        Some(toml::Value::String(s)) => s
            .parse::<Duration>()
            .map(|d| d.0)
            .map_err(|e| format!("{key}: {e}")),
        Some(_) => num(t, key, default),
    }
}

/// A rate given as an e-folding time (`"40day"` or seconds) → s⁻¹.
fn rate(t: &toml::Table, key: &str, default_rate: f64) -> Result<f64, String> {
    if t.get(key).is_none() {
        return Ok(default_rate);
    }
    let x = seconds(t, key, 0.0)?;
    Ok(if x > 0.0 { 1.0 / x } else { 0.0 })
}

fn check_keys(block: &str, t: &toml::Table, known: &[&str]) -> Result<(), String> {
    match t.keys().find(|k| !known.contains(&k.as_str())) {
        Some(k) => Err(format!("unknown key {k:?} in {block} (known: {known:?})")),
        None => Ok(()),
    }
}
