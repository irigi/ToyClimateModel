//! Prognostic vegetation on the single column (PV item 1; docs/pv-vegetation-design.md).
//!
//! `[vegetation] mode = "prognostic"` on a land column builds a [`Vegetation`] for the one point.
//! After every step the column's `tas` (or the lowest level's temperature without a boundary
//! layer) and precipitation go into a [`ClimateAccumulator`]; its climatology spans one orbit
//! (synchronous) or `years` orbits (asynchronous).
//! - synchronous: at every day boundary the fractions take one exact daily step towards the
//!   equilibrium of the last completed orbit (none before the first is complete);
//! - asynchronous: the fractions stay fixed during [`Scm::step`]; [`Scm::iterate_vegetation`] runs
//!   the iteration of [`climate::iterate_asynchronous`];
//! - fixed: the fractions of `init` are held.
//!
//! `init = "diagnosed"` runs bare until the first climatology is complete, then sets f, v to its
//! equilibrium; `"map:<file>"` is refused (no map for one column).

use super::Scm;
use crate::config::{Coupling, VegetationConfig};
use crate::surface::vegetation::climate::{self, AsyncReport, AsyncSettings};
use crate::surface::vegetation::{AnnualClimate, ClimateAccumulator, Init, Vegetation, DAY};
use crate::surface::Surface;

/// Number of equal parts of the orbit for the growing degree-days (SPEC.md §9.4.9).
const PARTS: usize = 12;

/// The vegetation controller of a single column.
#[derive(Debug, Clone)]
pub struct ScmVegetation {
    pub coupling: Coupling,
    pub settings: AsyncSettings,
    pub acc: ClimateAccumulator,
    /// Climatology of the last completed span.
    pub last: Option<AnnualClimate>,
    /// Set when a climatology completes; cleared by whoever uses it.
    pub fresh: bool,
    /// `init = "diagnosed"` still waiting for its first climatology.
    pub diagnose: bool,
}

impl ScmVegetation {
    /// Build from the config for a land column; sets the surface's vegetation and refills the
    /// bucket to `beta` × 0.75 × the vegetation's capacity. `year` \[s\]: the orbital period.
    pub fn setup(
        vc: &VegetationConfig,
        surface: &mut Surface,
        land: bool,
        beta: f64,
        year: f64,
    ) -> Result<Self, String> {
        if !land {
            return Err("[vegetation] needs a land column ([scm.surface] kind = \"land\")".into());
        }
        let coupling = vc.coupling()?;
        let init = vc.init()?;
        let mut veg = Vegetation::new(vc.params()?, 1);
        match &init {
            Init::Forest if surface.snow[0] < surface.params.snow_cap => veg.set(0, 1.0, 1.0),
            Init::Forest | Init::Desert | Init::Diagnosed => veg.set(0, 0.0, 0.0),
            Init::Map(_) => {
                return Err("[vegetation] init = \"map:…\" needs the 3-D model".into());
            }
        }
        surface.vegetation = Some(veg);
        surface.bucket[0] = beta.clamp(0.0, 1.0) * 0.75 * surface.bucket_capacity(0);
        let settings = vc.async_settings();
        let span = match coupling {
            Coupling::Synchronous => 1,
            Coupling::Asynchronous | Coupling::Fixed => settings.years,
        };
        Ok(ScmVegetation {
            coupling,
            settings,
            acc: ClimateAccumulator::new(year, PARTS, span, 1),
            last: None,
            fresh: false,
            diagnose: init == Init::Diagnosed,
        })
    }
}

impl Scm {
    /// After a step from `t0` of length `dt` with surface air temperature `tas` \[K\] and
    /// precipitation `precip` \[kg m⁻² s⁻¹\]: accumulate, and move the fractions (synchronous).
    /// `snow_free`: no snow on the land at the end of the step.
    pub(super) fn vegetation_after_step(
        &mut self,
        t0: f64,
        dt: f64,
        tas: f64,
        precip: f64,
        snow_free: bool,
    ) {
        let Some(vc) = self.vegetation.as_mut() else {
            return;
        };
        let Some(veg) = self.surface.vegetation.as_mut() else {
            return;
        };
        if vc.coupling == Coupling::Fixed {
            return;
        }
        if let Some(c) = vc.acc.add(t0, dt, &[tas], &[precip], &[snow_free]) {
            vc.last = Some(c[0]);
            vc.fresh = true;
            if vc.diagnose {
                let (f, v) = veg.params.equilibrium(&c[0]);
                veg.set(0, f, v);
                vc.diagnose = false;
            }
        }
        if vc.coupling == Coupling::Synchronous {
            let days = ((t0 + dt) / DAY).floor() - (t0 / DAY).floor();
            if let (true, Some(c)) = (days > 0.0, vc.last) {
                let target = veg.params.equilibrium(&c);
                veg.relax(0, target, days * DAY);
            }
        }
    }

    /// Run full-chain steps until the next climatology is complete and return it.
    fn run_climatology(&mut self) -> Option<AnnualClimate> {
        self.vegetation.as_mut()?.fresh = false;
        loop {
            self.step();
            let vc = self.vegetation.as_mut()?;
            if vc.fresh {
                vc.fresh = false;
                return vc.last;
            }
        }
    }

    /// The asynchronous iteration on this column (design note §4): each iteration runs `years`
    /// orbits with the fractions fixed, then takes the accelerated step. A pending
    /// `init = "diagnosed"` first runs one climatology bare. Errors without prognostic
    /// vegetation or with another coupling.
    pub fn iterate_vegetation(&mut self) -> Result<AsyncReport, String> {
        let vc = self
            .vegetation
            .as_mut()
            .ok_or("no prognostic vegetation on this column")?;
        if vc.coupling != Coupling::Asynchronous {
            return Err("iterate_vegetation needs coupling = \"asynchronous\"".into());
        }
        let settings = vc.settings;
        vc.acc.restart(self.time);
        if vc.diagnose {
            self.run_climatology();
        }
        Ok(climate::iterate_asynchronous(
            self,
            &settings,
            |s| vec![s.run_climatology()],
            |s| s.surface.vegetation.as_mut().expect("vegetation"),
        ))
    }
}
