//! The physics step of the primitive-equation model: the column physics on the n−1 level, the
//! surface step, the vegetation hook and the global budgets (moved out of `mod.rs` unchanged,
//! coordinator ruling R10 of 2026-12-20).

use super::Primitive;
use crate::physics::driver::DriverCtx;
use crate::Real;

impl Primitive {
    /// Run the column physics on the n−1 level, advance the surface with its fluxes and
    /// accumulate the global budgets.
    pub(super) fn physics_step(&mut self) {
        let dtp = if self.steps == 0 {
            self.settings.dt
        } else {
            2.0 * self.settings.dt
        };
        if let Some(sfc) = self.surface.as_mut() {
            sfc.prescribe(self.steps as f64 * self.settings.dt);
            sfc.update_transport(self.settings.dt);
        }
        let cx = DriverCtx {
            tr: &self.tr,
            planet: &self.planet,
            cond: self.condensable.as_ref(),
            phis_grid: &self.phis_grid,
            surface: self.surface.as_ref(),
            orbit: self.orbit.as_ref(),
            time: self.steps as f64 * self.settings.dt,
            dt: dtp,
        };
        self.physics.run(&cx, &self.prev);
        let dt = self.settings.dt;
        let real = self.first_step_books();
        if let Some(sfc) = self.surface.as_mut() {
            sfc.apply_physics(&self.physics.exchange, dt / dtp, dt);
            if real.is_some() {
                sfc.no_negative_water(dt);
            }
        }
        self.vegetation_after_step(self.steps as f64 * dt, dt);
        if let Some(sfc) = &self.surface {
            let int = |x: &[f64]| {
                let g: Vec<Real> = x.iter().map(|&v| v as Real).collect();
                self.tr.integrate(&g) * dt
            };
            let f = &sfc.fluxes;
            self.budget.runoff += int(&f.runoff);
            self.budget.ocean_uptake += int(&f.ocean_uptake);
            self.budget.ice_cap += int(&f.ice_cap);
            self.budget.qflux += int(&f.qflux);
        }
        use crate::physics::driver::Exchange as X;
        let mut sums = [0.0f64; 4];
        let ex = &self.physics.exchange;
        if !ex.is_empty() {
            let nlon = self.tr.nlon();
            for j in 0..self.tr.nlat() {
                let w = self.tr.grid.weights[j];
                let mut row = [0.0f64; 4];
                for p in j * nlon..(j + 1) * nlon {
                    let e = &ex[p * X::N..(p + 1) * X::N];
                    row[0] += e[X::TOA_NET];
                    row[1] += e[X::SFC_NET];
                    row[2] += e[X::PRECIP];
                    row[3] += e[X::EVAP];
                }
                for (s, r) in sums.iter_mut().zip(row) {
                    *s += w * r;
                }
            }
        }
        // ∫ x dA = a² · 2π/nlon · Σ_j w_j Σ_i x
        let a = self.planet.radius;
        let area = a * a * std::f64::consts::TAU / self.tr.nlon() as f64 * dt;
        self.budget.toa_net += sums[0] * area;
        self.budget.sfc_net += sums[1] * area;
        self.budget.precip += sums[2] * area;
        self.budget.evap += sums[3] * area;
        if let Some(real) = real {
            self.physics.exchange = real;
        }
    }
}
