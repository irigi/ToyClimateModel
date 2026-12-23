//! Restart state of the primitive-equation model: both leapfrog levels (spectral, per
//! level), the surface, and scalar counters.

use super::state::PeState;
use super::Primitive;
use crate::model::RestartArray;
use crate::spectral::Complex;
use crate::Real;

impl Primitive {
    pub(crate) fn save_restart(&self) -> (Vec<RestartArray>, Vec<(String, f64)>) {
        let mut a = Vec::new();
        for (lvl, s) in [("prev", &self.prev), ("curr", &self.curr)] {
            for k in 0..self.nlev() {
                a.push((format!("{lvl}_vor_{k:03}"), s.vor[k].to_vec()));
                a.push((format!("{lvl}_div_{k:03}"), s.div[k].to_vec()));
                a.push((format!("{lvl}_tmp_{k:03}"), s.tmp[k].to_vec()));
                for (it, tq) in s.tracers.iter().enumerate() {
                    a.push((format!("{lvl}_tracer{it}_{k:03}"), tq[k].to_vec()));
                }
                for (it, gq) in s.gq.iter().enumerate() {
                    a.push((format!("{lvl}_gtracer{it}_{k:03}"), pack(&gq[k])));
                }
            }
            a.push((format!("{lvl}_lnps"), s.lnps.clone()));
        }
        if let Some(sf) = &self.surface {
            a.extend(sf.restart_arrays());
        }
        if let Some(g) = &self.vegetation {
            a.extend(
                g.save_arrays()
                    .into_iter()
                    .map(|(n, x)| (n.to_string(), pack_f64(&x))),
            );
        }
        let mem = self.physics.memory();
        if !mem.is_empty() {
            a.push(("physics_memory".to_string(), pack(mem)));
        }
        let mut sc = vec![
            ("steps".to_string(), self.steps as f64),
            ("mass_target".to_string(), self.mass_target),
        ];
        if self.has_budget() {
            let b = &self.budget;
            sc.extend([
                ("budget_toa_net".to_string(), b.toa_net),
                ("budget_sfc_net".to_string(), b.sfc_net),
                ("budget_precip".to_string(), b.precip),
                ("budget_evap".to_string(), b.evap),
                ("budget_diffusion_ke".to_string(), b.diffusion_ke),
                ("budget_fixer".to_string(), b.fixer),
                ("budget_runoff".to_string(), b.runoff),
                ("budget_ocean_uptake".to_string(), b.ocean_uptake),
                ("budget_ice_cap".to_string(), b.ice_cap),
                ("budget_qflux".to_string(), b.qflux),
            ]);
        }
        (a, sc)
    }

    pub(crate) fn load_restart(
        &mut self,
        arrays: &[RestartArray],
        scalars: &[(String, f64)],
    ) -> Result<(), String> {
        let len = self.tr.layout.len();
        let get = |name: &str| -> Result<&[Complex], String> {
            let a = arrays
                .iter()
                .find(|(n, _)| n == name)
                .ok_or_else(|| format!("restart lacks {name}"))?;
            if a.1.len() != len {
                return Err(format!("{name}: wrong truncation"));
            }
            Ok(&a.1)
        };
        // a restart with cloud water (`[clouds] condensate = "prognostic"`) holds tracer 1; without
        // the key it would be dropped and its water lost
        if !self.curr.gq.is_empty() {
            let more = format!("curr_gtracer{}_000", self.curr.gq.len());
            if arrays.iter().any(|(n, _)| *n == more) {
                return Err(format!(
                    "the restart holds {more}, a tracer this run does not carry (it was written \
                     with [clouds] condensate = \"prognostic\"): set the same key"
                ));
            }
        }
        for lvl in ["prev", "curr"] {
            let ntr = self.curr.tracers.len();
            let mut s = PeState::zeros_with_tracers(self.nlev(), len, ntr);
            s.gq = self.curr.gq.clone();
            for k in 0..self.nlev() {
                s.vor[k].copy_from_slice(get(&format!("{lvl}_vor_{k:03}"))?);
                s.div[k].copy_from_slice(get(&format!("{lvl}_div_{k:03}"))?);
                s.tmp[k].copy_from_slice(get(&format!("{lvl}_tmp_{k:03}"))?);
                for it in 0..ntr {
                    s.tracers[it][k].copy_from_slice(get(&format!("{lvl}_tracer{it}_{k:03}"))?);
                }
                for (it, gq) in s.gq.iter_mut().enumerate() {
                    let name = format!("{lvl}_gtracer{it}_{k:03}");
                    let a = match arrays.iter().find(|(n, _)| *n == name) {
                        Some(a) => a,
                        // further tracers (prognostic cloud water) start from zero when the
                        // restart was written without them
                        None if it > 0 => {
                            gq[k].fill(0.0);
                            continue;
                        }
                        None => return Err(format!("restart lacks {name}")),
                    };
                    if a.1.len() != gq[k].len().div_ceil(2) {
                        return Err(format!("{name}: wrong grid"));
                    }
                    unpack(&a.1, &mut gq[k]);
                }
            }
            s.lnps = get(&format!("{lvl}_lnps"))?.to_vec();
            if lvl == "prev" {
                self.prev = s;
            } else {
                self.curr = s;
            }
        }
        // PV: a restart written with the vegetation off has none of its arrays; only
        // `init_at_restart` lets the vegetation then start from `init` (guide step 4)
        let has_vegetation = arrays
            .iter()
            .any(|(n, _)| n == "grid_veg_tree" || n == "veg_ctl");
        if self.vegetation.is_none() && has_vegetation {
            return Err(
                "the restart holds vegetation (it was written with [vegetation] on); \
                        this run has it off and would drop it: set the same [vegetation] block"
                    .into(),
            );
        }
        let fresh_vegetation = self.vegetation.is_some() && !has_vegetation;
        if fresh_vegetation && !self.vegetation.as_ref().is_some_and(|g| g.init_at_restart) {
            return Err(
                "the restart has no vegetation (it was written with [vegetation] off); \
                        set [vegetation] init_at_restart = true to start it from `init`"
                    .into(),
            );
        }
        if let Some(sf) = self.surface.as_mut() {
            let kept = if fresh_vegetation {
                sf.vegetation.take()
            } else {
                None
            };
            let r = sf.load_restart(arrays);
            if kept.is_some() {
                sf.vegetation = kept;
            }
            r?;
            // the restart's snow decides the glaciers; its buckets (for the fixed capacity)
            // are rescaled to the vegetation's
            if let (true, Some(g)) = (fresh_vegetation, self.vegetation.as_ref()) {
                g.restart_from_init(sf)?;
            }
        }
        if let (true, Some(g)) = (!fresh_vegetation, self.vegetation.as_mut()) {
            g.load_arrays(|name| {
                let a = arrays
                    .iter()
                    .find(|(n, _)| n == name)
                    .ok_or_else(|| format!("restart lacks {name}"))?;
                Ok(unpack_f64(&a.1))
            })?;
        }
        let n = self.physics.memory().len();
        if n > 0 {
            let a = arrays
                .iter()
                .find(|(name, _)| name == "physics_memory")
                .ok_or("restart lacks physics_memory (the clouds of the last step)")?;
            // a restart without the diagnostic CRE-split block holds 3/4 of the memory
            // (see `PhysicsDriver::set_memory`, which checks the layout)
            let Some(stored) = self
                .physics
                .accepted_memory_lengths()
                .into_iter()
                .find(|&m| a.1.len() == m.div_ceil(2))
            else {
                return Err("physics_memory: wrong size".into());
            };
            let mut m = vec![0.0 as Real; stored];
            unpack(&a.1, &mut m);
            self.physics.set_memory(&m)?;
        }
        for (k, v) in scalars {
            match k.as_str() {
                "steps" => self.steps = *v as u64,
                "mass_target" => self.mass_target = *v,
                "budget_toa_net" => self.budget.toa_net = *v,
                "budget_sfc_net" => self.budget.sfc_net = *v,
                "budget_precip" => self.budget.precip = *v,
                "budget_evap" => self.budget.evap = *v,
                "budget_diffusion_ke" => self.budget.diffusion_ke = *v,
                "budget_fixer" => self.budget.fixer = *v,
                "budget_runoff" => self.budget.runoff = *v,
                "budget_ocean_uptake" => self.budget.ocean_uptake = *v,
                "budget_ice_cap" => self.budget.ice_cap = *v,
                "budget_qflux" => self.budget.qflux = *v,
                _ => {}
            }
        }
        if fresh_vegetation {
            let t = self.steps as f64 * self.settings.dt;
            if let Some(g) = self.vegetation.as_mut() {
                g.acc.restart(t);
                log::warn!(
                    "vegetation: the restart has none; started from `init` at day {:.2} \
                     (init_at_restart)",
                    t / 86400.0
                );
            }
        }
        Ok(())
    }
}

/// Grid values two per complex number (restart arrays are complex).
fn pack(x: &[Real]) -> Vec<Complex> {
    x.chunks(2)
        .map(|c| Complex::new(c[0], c.get(1).copied().unwrap_or(0.0)))
        .collect()
}

fn unpack(packed: &[Complex], out: &mut [Real]) {
    for (i, c) in packed.iter().enumerate() {
        out[2 * i] = c.re;
        if 2 * i + 1 < out.len() {
            out[2 * i + 1] = c.im;
        }
    }
}

/// f64 values two per complex number (exact in the f64 build), and back.
/// f64 values exactly in complex restart arrays: two per complex number when `Real` is f64;
/// in the f32 build one per complex number, its bits split over re (high 32) and im (low 32),
/// so the vegetation's climatology and clock survive a restart bit for bit in both builds.
fn pack_f64(x: &[f64]) -> Vec<Complex> {
    if std::mem::size_of::<Real>() == 8 {
        x.chunks(2)
            .map(|c| Complex::new(c[0] as Real, c.get(1).copied().unwrap_or(0.0) as Real))
            .collect()
    } else {
        x.iter()
            .map(|v| {
                let b = v.to_bits();
                Complex::new(
                    f32::from_bits((b >> 32) as u32) as Real,
                    f32::from_bits(b as u32) as Real,
                )
            })
            .collect()
    }
}

fn unpack_f64(packed: &[Complex]) -> Vec<f64> {
    if std::mem::size_of::<Real>() == 8 {
        packed
            .iter()
            .flat_map(|c| [c.re as f64, c.im as f64])
            .collect()
    } else {
        packed
            .iter()
            .map(|c| {
                let hi = (c.re as f32).to_bits() as u64;
                let lo = (c.im as f32).to_bits() as u64;
                f64::from_bits(hi << 32 | lo)
            })
            .collect()
    }
}

#[cfg(test)]
mod pack_tests {
    use super::*;

    /// Values of every kind come back bit for bit (both builds: `--features f32`).
    #[test]
    fn pack_f64_is_exact() {
        let x = [
            0.0,
            -0.0,
            1.0 / 3.0,
            365.2564 * 86400.0,
            1e-310,
            -2.5e300,
            f64::MAX,
            f64::MIN_POSITIVE,
            123_456_789.123_456_79,
        ];
        let y = unpack_f64(&pack_f64(&x));
        for (a, b) in x.iter().zip(&y) {
            assert_eq!(a.to_bits(), b.to_bits(), "{a}");
        }
    }
}

#[cfg(test)]
#[path = "cloud_water_tests.rs"]
mod cloud_water_tests;
