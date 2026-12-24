//! The common interface of all models, used by the headless runner and the viewer.

use crate::grid::GaussianGrid;
use crate::spectral::Complex;
use crate::Real;

/// A grid-point field `[lev][lat][lon]` (nlev = 1 for 2D fields).
#[derive(Debug, Clone)]
pub struct GridField {
    pub nlev: usize,
    pub data: Vec<Real>,
}

/// A named spectral array in a restart file.
pub type RestartArray = (String, Vec<Complex>);

/// Diagnostic arrays with a description: (name, shape, values) each.
#[derive(Debug, Clone)]
pub struct NamedArrays {
    pub description: serde_json::Value,
    pub arrays: Vec<(String, Vec<usize>, Vec<f64>)>,
}

/// Model-independent interface.
pub trait Model: Send {
    /// Short model name ("shallow_water", "primitive").
    fn kind(&self) -> &'static str;
    /// Advance one time step.
    fn step(&mut self);
    /// Model time \[s\].
    fn time(&self) -> f64;
    /// Number of steps taken.
    fn step_count(&self) -> u64;
    /// Time step \[s\].
    fn dt(&self) -> f64;
    fn grid(&self) -> &GaussianGrid;
    /// Full σ levels (empty for 2D models).
    fn sigma(&self) -> Vec<f64> {
        Vec::new()
    }
    /// Names of fields available from [`Model::field`].
    fn field_names(&self) -> Vec<&'static str>;
    /// A grid field by name, or None.
    fn field(&self, name: &str) -> Option<GridField>;
    /// Scalar diagnostics (name, value) for the current state, in a fixed order.
    fn diagnostics(&self) -> Vec<(&'static str, f64)>;
    /// False if the state contains NaN or Inf.
    fn is_finite(&self) -> bool;
    /// Why the run must stop although the state is finite (e.g. outside the envelope).
    fn failure(&self) -> Option<String> {
        None
    }
    /// Run-health record (spectral Courant number, top wind, fixer; see
    /// `primitive::health`), if the model keeps one.
    fn health(&self) -> Option<serde_json::Value> {
        None
    }
    /// Switch on the moisture budget by process from model time `start` (diagnostic only;
    /// `primitive::qbudget`).
    fn enable_moisture_budget(&mut self, _start: f64) -> Result<(), String> {
        Err("moisture_budget needs the primitive-equation model".into())
    }
    /// Add the sums of an earlier segment (the file's JSON, or `None` without a file) after a
    /// restart. An error if they do not cover everything from the start to the present step.
    fn continue_moisture_budget(&mut self, _old: Option<&serde_json::Value>) -> Result<(), String> {
        Err("moisture_budget needs the primitive-equation model".into())
    }
    /// The accumulated moisture budget, if on.
    fn moisture_budget(&self) -> Option<serde_json::Value> {
        None
    }
    /// Switch on the heating budget by process and level from model time `start`
    /// (diagnostic only; `primitive::heat_budget`).
    fn enable_heat_budget(&mut self, _start: f64) -> Result<(), String> {
        Err("heat_budget needs the primitive-equation model".into())
    }
    /// The accumulated heating budget, if on.
    fn heat_budget(&self) -> Option<NamedArrays> {
        None
    }
    /// Switch on the vapour budget by process and level from model time `start`
    /// (diagnostic only; `primitive::vapour_budget`).
    fn enable_vapour_budget(&mut self, _start: f64) -> Result<(), String> {
        Err("vapour_budget needs the primitive-equation model".into())
    }
    /// The accumulated vapour budget, if on.
    fn vapour_budget(&self) -> Option<NamedArrays> {
        None
    }
    /// Spectral state for a restart (both leapfrog levels), plus scalar counters.
    fn restart_state(&self) -> (Vec<RestartArray>, Vec<(String, f64)>);
    /// Switch the per-phase wall-clock timers on or off (no effect on results).
    fn set_profiling(&mut self, _on: bool) {}
    /// Accumulated wall time per phase \[s\] since profiling was switched on.
    fn profile(&self) -> Vec<(&'static str, f64)> {
        Vec::new()
    }
    /// Thread time per column scheme \[s\], summed over workers (profiling only).
    fn physics_profile(&self) -> Vec<(&'static str, f64)> {
        Vec::new()
    }
    /// Restore from [`Model::restart_state`] output.
    fn load_restart_state(
        &mut self,
        arrays: &[RestartArray],
        scalars: &[(String, f64)],
    ) -> Result<(), String>;
}

/// Max over a slice (NaN-propagating to make blow-ups visible).
pub fn max_abs(x: &[Real]) -> f64 {
    let mut m = 0.0f64;
    for &v in x {
        let a = (v as f64).abs();
        if a.is_nan() {
            return f64::NAN;
        }
        m = m.max(a);
    }
    m
}
