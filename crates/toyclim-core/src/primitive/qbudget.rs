//! Moisture budget by process (diagnostic only; owner decision of 2026-12-08, step 2c).
//!
//! With `[climatology] moisture_budget = true` the model accumulates, from the climatology
//! start on, the change of the grid-point humidity (tracer 0 of the semi-Lagrangian
//! transport) that each process makes in each step, as zonal sums per level and latitude of
//! Δq · Δσ_k p_s \[Pa\]:
//! - each column-physics scheme: τ · (∂q/∂t)_scheme (τ = 2Δt, the leapfrog physics step);
//! - `sl_clip`: setting Q* = q^{n−1} + τ P to zero where it is negative, before transport;
//! - `sl_advection`: the semi-Lagrangian transport of Q* to n+1 (interpolation included);
//! - `sl_mass_fixer`: the multiplicative global fixer of q^{n+1} (restores the mass of Q*);
//! - `time_filter`: the Robert–Asselin filter of q^n with its multiplicative mass restore.
//!
//! The leapfrog advances q^{n−1} to q^{n+1}; the filter changes q^n, which the next step
//! advances. Summed over N steps every increment therefore counts once per 2Δt, and the
//! time-mean tendency of a process is (Σ increments) / (2Δt N), mass-weighted zonal mean
//! = Σ Δq Δσ p_s / (2Δt Σ Δσ p_s) with the mass sum `mass` (Σ_i Δσ_k p_s of every step).
//! The weights use p_s of the level the increment is applied to; the ln p_s changes within
//! a step make the terms add up to the storage change only to O(Δp_s/p_s).
//!
//! The grid-point humidity is not hyperdiffused and the spectral negative-value fixer acts
//! only on spectral tracers, so neither appears. The accumulation is not part of the
//! restart state: a run continued into the same folder loads the sums of the file there
//! ([`Primitive::continue_moisture_budget`]) if they reach from `start` exactly to the restart;
//! in a new folder the budget covers the new segment only. Nothing here changes the model state.

use super::Primitive;
use crate::Real;
use rayon::prelude::*;

/// Names of the transport terms, after the physics schemes.
pub const TRANSPORT: [&str; 4] = ["sl_clip", "sl_advection", "sl_mass_fixer", "time_filter"];

/// Accumulated budget; see the module documentation.
pub struct MoistureBudget {
    pub start: f64,
    pub steps: u64,
    pub nlat: usize,
    pub nlev: usize,
    /// Process names: the physics schemes in order, then [`TRANSPORT`].
    pub names: Vec<&'static str>,
    /// Σ Δq Δσ p_s per process `[process][lev][lat]` \[Pa\].
    pub sums: Vec<f64>,
    /// Σ Δσ p_s per step `[lev][lat]` \[Pa\].
    pub mass: Vec<f64>,
    /// Whether the current step is accumulated.
    pub(super) active: bool,
}

impl MoistureBudget {
    fn slot(&mut self, proc_: usize) -> &mut [f64] {
        let m = self.nlev * self.nlat;
        &mut self.sums[proc_ * m..(proc_ + 1) * m]
    }
}

impl Primitive {
    /// Switch the budget on from model time `start`. Fails without grid-point humidity.
    pub fn enable_moisture_budget(&mut self, start: f64) -> Result<(), String> {
        if self.curr.gq.is_empty() {
            return Err("moisture_budget needs the semi-Lagrangian humidity \
                        ([dynamics] tracer_transport = \"semi_lagrangian\")"
                .into());
        }
        let nlat = self.tr.nlat();
        let nlev = self.nlev();
        self.physics.set_moisture_budget(nlat);
        let names: Vec<&'static str> = self
            .physics
            .schemes
            .iter()
            .map(|s| s.name())
            .chain(TRANSPORT)
            .collect();
        self.qbudget = Some(MoistureBudget {
            start,
            steps: 0,
            nlat,
            nlev,
            sums: vec![0.0; names.len() * nlev * nlat],
            mass: vec![0.0; nlev * nlat],
            names,
            active: false,
        });
        Ok(())
    }

    /// After a restart: go on with the sums `old` of the earlier segment (the JSON of
    /// [`Self::moisture_budget_json`]). They must have one entry for every step from `start` to the
    /// present one, and the same processes, grid and step; otherwise an error and nothing is loaded.
    /// Without an old file the budget begins here, with a warning if steps after `start` are missing.
    pub fn continue_moisture_budget(
        &mut self,
        old: Option<&serde_json::Value>,
    ) -> Result<(), String> {
        let (now, dt) = (self.steps as u64, self.settings.dt);
        let own = self.moisture_budget_json().ok_or("no moisture budget")?;
        let b = self.qbudget.as_mut().ok_or("no moisture budget")?;
        // the rule of `qbudget_physics`: a step counts if it begins at or after `start`
        let due = (0..now).filter(|&n| n as f64 * dt >= b.start).count() as u64;
        let Some(old) = old else {
            if due > 0 {
                log::warn!(
                    "moisture_budget: no sums of the {due} steps between its start and this \
                     restart; it covers the steps from here on only"
                );
            }
            return Ok(());
        };
        for key in ["names", "sigma", "lat_deg", "nlon", "start_day", "dt"] {
            if old[key] != own[key] {
                return Err(format!("its {key:?} is not that of this run"));
            }
        }
        let steps = old["steps"].as_u64().ok_or("it has no step count")?;
        if steps != due {
            return Err(format!(
                "it holds {steps} steps, but {due} lie between its start and this restart"
            ));
        }
        fn flat(v: &serde_json::Value, out: &mut Vec<f64>) -> Option<()> {
            match v.as_array() {
                Some(a) => a.iter().try_for_each(|x| flat(x, out)),
                None => v.as_f64().map(|x| out.push(x)),
            }
        }
        let read = |v: &serde_json::Value, n: usize| -> Result<Vec<f64>, String> {
            let mut out = Vec::with_capacity(n);
            flat(v, &mut out)
                .filter(|_| out.len() == n)
                .ok_or("its sums are incomplete")?;
            Ok(out)
        };
        let (sums, mass) = (
            read(&old["sums"], b.sums.len())?,
            read(&old["mass"], b.mass.len())?,
        );
        (b.sums, b.mass, b.steps) = (sums, mass, steps);
        Ok(())
    }

    /// Zonal sums Σ_i x_i Δσ_k p_s,i `[lev][lat]` of a flat level-major grid field
    /// (`None`: x = 1).
    pub(super) fn zonal_dsigma_ps(&self, x: Option<&[Real]>, ps: &[Real]) -> Vec<f64> {
        let (nlat, nlon, l) = (self.tr.nlat(), self.tr.nlon(), self.nlev());
        let ds = &self.levels.dsigma;
        let mut out = vec![0.0; l * nlat];
        out.par_chunks_mut(nlat).enumerate().for_each(|(k, row)| {
            for (j, o) in row.iter_mut().enumerate() {
                let mut s = 0.0f64;
                let n = nlat * nlon;
                for i in j * nlon..(j + 1) * nlon {
                    let xi = x.map_or(1.0, |x| x[k * n + i] as f64);
                    s += xi * ps[i] as f64;
                }
                *o = s * ds[k];
            }
        });
        out
    }

    /// Start of a step: decide whether it is accumulated; add the physics terms of the
    /// driver's latest call and the mass of the n−1 level.
    pub(super) fn qbudget_physics(&mut self, tau: f64) {
        let time = self.steps as f64 * self.settings.dt;
        let Some(b) = self.qbudget.as_ref() else {
            return;
        };
        if time < b.start {
            self.qbudget.as_mut().unwrap().active = false;
            return;
        }
        let ps: Vec<Real> = self
            .tr
            .synthesis(&self.prev.lnps)
            .iter()
            .map(|x| x.exp())
            .collect();
        let mass = self.zonal_dsigma_ps(None, &ps);
        let (l, nlat) = (self.nlev(), self.tr.nlat());
        let qb_len = self.physics.qbudget_len();
        let nsch = self.physics.schemes.len();
        let rows = std::mem::take(&mut self.physics.row_qbudget);
        let b = self.qbudget.as_mut().unwrap();
        b.active = true;
        b.steps += 1;
        for (m, x) in b.mass.iter_mut().zip(&mass) {
            *m += x;
        }
        for s in 0..nsch {
            let dst = b.slot(s);
            for j in 0..nlat {
                for k in 0..l {
                    dst[k * nlat + j] += tau * rows[j * qb_len + s * l + k];
                }
            }
        }
        self.physics.row_qbudget = rows;
    }

    /// Add a transport term to this budget and to the `vapour_budget`: `after − before` of a flat level-major grid field, weighted
    /// with Δσ_k p_s (`ps` on the grid).
    pub(super) fn qbudget_add(&mut self, name: &str, before: &[Real], after: &[Real], ps: &[Real]) {
        self.vapour_add(name, before, after);
        if !self.qbudget_active() {
            return;
        }
        let diff: Vec<Real> = before
            .par_iter()
            .zip(after.par_iter())
            .map(|(x, y)| y - x)
            .collect();
        let z = self.zonal_dsigma_ps(Some(&diff), ps);
        let b = self.qbudget.as_mut().unwrap();
        let idx = b
            .names
            .iter()
            .position(|n| *n == name)
            .expect("budget term");
        for (d, x) in b.slot(idx).iter_mut().zip(&z) {
            *d += x;
        }
    }

    /// Whether the current step is accumulated.
    pub(super) fn qbudget_active(&self) -> bool {
        self.qbudget.as_ref().is_some_and(|b| b.active)
    }

    /// Whether a budget of the humidity (this one or the `vapour_budget`) needs the current step.
    pub(super) fn water_budget_active(&self) -> bool {
        self.qbudget_active() || self.vapour_active()
    }

    /// The accumulated budget as JSON (`names`, `sigma`, `lat_deg`, `steps`, `dt`,
    /// `sums` `[process][lev][lat]` and `mass` `[lev][lat]` in Pa), if on.
    pub fn moisture_budget_json(&self) -> Option<serde_json::Value> {
        let b = self.qbudget.as_ref()?;
        let m = b.nlev * b.nlat;
        let grid = |v: &[f64]| -> Vec<Vec<f64>> { v.chunks(b.nlat).map(|r| r.to_vec()).collect() };
        let sums: Vec<Vec<Vec<f64>>> = (0..b.names.len())
            .map(|p| grid(&b.sums[p * m..(p + 1) * m]))
            .collect();
        Some(serde_json::json!({
            "description": "moisture budget by process, see crates/toyclim-core/src/primitive/qbudget.rs",
            "names": b.names,
            "sigma": self.levels.full,
            "lat_deg": self.tr.grid.lat.iter().map(|x| x.to_degrees()).collect::<Vec<_>>(),
            "nlon": self.tr.nlon(),
            "start_day": b.start / 86400.0,
            "steps": b.steps,
            "dt": self.settings.dt,
            "sums": sums,
            "mass": grid(&b.mass),
        }))
    }
}
