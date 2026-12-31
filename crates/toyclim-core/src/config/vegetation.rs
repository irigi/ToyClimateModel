//! `[vegetation]` block (PV, SPEC.md §9.4.10; docs/pv-vegetation-design.md §5).

use crate::surface::vegetation::{climate::AsyncSettings, Init, TreeForm};
use serde::{Deserialize, Serialize};

/// `[vegetation]`: `mode` "off" (default) | "prognostic"; `init` "forest" | "desert" |
/// "diagnosed" (default) | "map:<file>"; `coupling` "asynchronous" (default) | "synchronous" |
/// "fixed" (the cover of `init`, or of a restart that has vegetation, is held for the whole run);
/// for the asynchronous coupling `years` (2), `relaxation` (1), `tolerance` (0.01) and
/// `max_iterations` (20); `tree_form` "brovkin1997" (default) | "gdd_a11" (module doc of
/// `surface::vegetation`); `init_at_restart` (false; 3-D only, see the field).
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct VegetationConfig {
    #[serde(default = "default_mode")]
    pub mode: String,
    #[serde(default = "default_init")]
    pub init: String,
    #[serde(default = "default_coupling")]
    pub coupling: String,
    #[serde(default = "default_years")]
    pub years: usize,
    #[serde(default = "default_relaxation")]
    pub relaxation: f64,
    #[serde(default = "default_tolerance")]
    pub tolerance: f64,
    #[serde(default = "default_max_iterations")]
    pub max_iterations: usize,
    #[serde(default = "default_tree_form")]
    pub tree_form: String,
    /// 3-D only: a restart without vegetation (a run that had it off) starts the vegetation
    /// from `init` and a new climatology at the restart time. Off by default, so such a
    /// restart is refused rather than silently started bare (guide step 4).
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub init_at_restart: bool,
}

fn default_mode() -> String {
    "off".into()
}
fn default_init() -> String {
    "diagnosed".into()
}
fn default_coupling() -> String {
    "asynchronous".into()
}
fn default_years() -> usize {
    AsyncSettings::default().years
}
fn default_relaxation() -> f64 {
    AsyncSettings::default().relaxation
}
fn default_tolerance() -> f64 {
    AsyncSettings::default().tolerance
}
fn default_tree_form() -> String {
    "brovkin1997".into()
}
fn default_max_iterations() -> usize {
    AsyncSettings::default().max_iterations
}

/// Coupling of the vegetation to the climate.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Coupling {
    /// Daily exact steps with the real τ, towards the equilibrium of the last orbit.
    Synchronous,
    /// Iterate: N orbits with the fractions fixed, then an accelerated step.
    Asynchronous,
    /// The fractions never move: no climate is accumulated (V4 of the vegetation side line).
    Fixed,
}

impl VegetationConfig {
    /// Prognostic vegetation requested.
    pub fn prognostic(&self) -> bool {
        self.mode == "prognostic"
    }

    pub fn init(&self) -> Result<Init, String> {
        Init::parse(&self.init)
    }

    pub fn tree_form(&self) -> Result<TreeForm, String> {
        TreeForm::parse(&self.tree_form)
    }

    /// The vegetation constants with the chosen tree form.
    pub fn params(&self) -> Result<crate::surface::vegetation::VegetationParams, String> {
        Ok(crate::surface::vegetation::VegetationParams {
            tree_form: self.tree_form()?,
            ..Default::default()
        })
    }

    pub fn coupling(&self) -> Result<Coupling, String> {
        match self.coupling.as_str() {
            "synchronous" => Ok(Coupling::Synchronous),
            "asynchronous" => Ok(Coupling::Asynchronous),
            "fixed" => Ok(Coupling::Fixed),
            o => Err(format!(
                "[vegetation] coupling = \"{o}\": expected \"asynchronous\", \"synchronous\" \
                 or \"fixed\""
            )),
        }
    }

    pub fn async_settings(&self) -> AsyncSettings {
        AsyncSettings {
            years: self.years,
            relaxation: self.relaxation,
            tolerance: self.tolerance,
            max_iterations: self.max_iterations,
        }
    }

    /// Check every key.
    pub fn validate(&self) -> Result<(), String> {
        if !matches!(self.mode.as_str(), "off" | "prognostic") {
            return Err(format!(
                "[vegetation] mode = \"{}\": expected \"off\" or \"prognostic\"",
                self.mode
            ));
        }
        self.init()?;
        self.tree_form()?;
        if self.coupling()? == Coupling::Fixed && self.init()? == Init::Diagnosed {
            return Err(
                "[vegetation] coupling = \"fixed\" holds a given cover, and init = \"diagnosed\" (the \
                 default) gives none: set init = \"map:<file>\", \"forest\" or \"desert\" (a restart \
                 that has vegetation keeps its own cover, whatever init says)"
                    .into(),
            );
        }
        if self.years == 0 || self.max_iterations == 0 {
            return Err("[vegetation] years and max_iterations must be ≥ 1".into());
        }
        if !(self.relaxation > 0.0 && self.relaxation <= 1.0) {
            return Err("[vegetation] relaxation must be in (0, 1]".into());
        }
        if self.tolerance.partial_cmp(&0.0) != Some(std::cmp::Ordering::Greater) {
            return Err("[vegetation] tolerance must be > 0".into());
        }
        Ok(())
    }
}
