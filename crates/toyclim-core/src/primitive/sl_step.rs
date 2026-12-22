//! The model's steps of the grid-point (semi-Lagrangian) tracer transport and its mass fixer.

use super::{semi_lagrangian, PeState, Primitive};
use crate::Real;
use rayon::prelude::*;

impl Primitive {
    /// Semi-Lagrangian step of the grid-point tracers into `next`: Q* = q^{base} + τ·P
    /// (physics), carried to n+1 by the level-n winds of the dynamics workspace. Records
    /// the mass of Q* for the fixer; returns the water mass removed where Q* < 0 (round-off
    /// of the physics) \[Pa m²\].
    pub(super) fn sl_step(&mut self, first: bool, next: &mut PeState) -> f64 {
        let Some(sl) = &self.sl else {
            return 0.0;
        };
        let (base, tau) = if first {
            (&self.curr, self.settings.dt)
        } else {
            (&self.prev, 2.0 * self.settings.dt)
        };
        let phys = (!self.physics.is_empty()).then_some(&self.physics.tend);
        let mut targets = Vec::with_capacity(base.gq.len());
        let mut clipped0 = 0.0;
        // moisture budget (diagnostic): Q* before and after the clip
        let mut qb: Option<(Vec<Real>, Vec<Real>)> = None;
        let qb_on = self.water_budget_active();
        let ps: Vec<Real> = self
            .tr
            .synthesis(&base.lnps)
            .iter()
            .map(|x| x.exp())
            .collect();
        for it in 0..base.gq.len() {
            let mut qs = base.gq[it].clone();
            if let Some(ph) = phys {
                qs.as_mut_slice()
                    .par_iter_mut()
                    .zip(ph.dq[it].as_slice().par_iter())
                    .for_each(|(x, y)| *x += tau as Real * y);
            }
            let before = self.grid_tracer_mass_ps(&qs, &ps);
            let unclipped = (qb_on && it == 0).then(|| qs.as_slice().to_vec());
            qs.as_mut_slice()
                .par_iter_mut()
                .for_each(|x| *x = x.max(0.0));
            if let Some(u) = unclipped {
                qb = Some((u, qs.as_slice().to_vec()));
            }
            let after = self.grid_tracer_mass_ps(&qs, &ps);
            if it == 0 {
                clipped0 = after - before;
            }
            targets.push(after);
            semi_lagrangian::transport(
                sl,
                &qs,
                &self.work.grids.u,
                &self.work.grids.v,
                &self.work.sdl,
                &self.levels.full,
                &self.levels.dsigma,
                tau,
                &mut next.gq[it],
            );
        }
        self.sl_target = targets;
        if let Some((unclipped, clipped)) = qb {
            self.qbudget_add("sl_clip", &unclipped, &clipped, &ps);
            let after = next.gq[0].as_slice().to_vec();
            self.qbudget_add("sl_advection", &clipped, &after, &ps);
        }
        clipped0
    }

    /// Multiplicative global mass fixer of the grid-point tracers of the new state;
    /// returns the absolute mass correction of tracer 0 \[Pa m²\].
    pub(super) fn sl_fix_mass(&mut self) -> f64 {
        let mut moved0 = 0.0;
        for it in 0..self.sl_target.len() {
            let m = self.grid_tracer_mass(&self.curr.gq[it], &self.curr.lnps);
            let target = self.sl_target[it];
            if m > 0.0 {
                let scale = (target / m) as Real;
                self.curr.gq[it]
                    .as_mut_slice()
                    .iter_mut()
                    .for_each(|x| *x *= scale);
            }
            if it == 0 {
                moved0 = (target - m).abs();
            }
        }
        moved0
    }
}
