//! Heating budget by process, level and column (diagnostic only).
//!
//! With `[climatology] heat_budget = true` the model accumulates, from the climatology start on
//! and in every step, the change each process makes to the temperature on the σ levels. Output:
//! time means over the accumulated steps in K s⁻¹, `[term][lev][lat][lon]`, in this order:
//! - each column-physics scheme, without its shortwave heating (so a radiation scheme's own
//!   entry is its longwave heating), then `shortwave`;
//! - `advection_h` = −v·∇T on σ surfaces (computed as the model does: T'δ − ∇·(vT'));
//! - `advection_v` = −σ̇ ∂T/∂σ and `adiabatic` = κ T ω/p, both with the model's vertical
//!   discretisation (their sum is the vertical part; ω/p holds the small v·∇ln p_s);
//! - numerics: `truncation` (what the spectral truncation removes from the grid-point
//!   tendencies, physics included), `semi_implicit` (the implicit minus the explicit linear
//!   gravity-wave term), `hyperdiffusion` (with the pressure-surface correction),
//!   `energy_fixer`, `time_filter`.
//!
//! **Closure.** The leapfrog carries two time levels. The sum S = T^{n−1} + T^n changes in a
//! step by exactly the increments made in it (the step τ·tendency from n−1 to n+1, and what the
//! filter does to T^n and T^{n+1}). So `storage` = [S(end) − S(start)] / Σ τ (τ = 2Δt; Δt in
//! the first step of a run) equals the sum of the terms to round-off at every point. Every term
//! is computed on its own, none as a remainder; storage − Σ terms is a real test.
//!
//! Also kept, as means over the same steps: the temperature, the surface pressure (for fluxes per
//! area, c_p Δσ p_s/g times a rate; the covariance of p_s and the rate within the mean is not kept), every physics diagnostic (the
//! surface fluxes among them) and the surface temperature with its first and last value. Sums
//! are taken in every step because sampling an even number of steps apart sees one phase only
//! of the leapfrog's 2Δt noise.
//!
//! The accumulation is not part of the restart state: after a restart the budget covers the new
//! segment only (the runner refuses to overwrite an earlier segment's files). Nothing here changes the model state.

use super::state::{Grid3, Spec3};
use super::Primitive;
use crate::model::NamedArrays;
use crate::spectral::Complex;
use crate::Real;
use rayon::prelude::*;

/// Dynamics terms, after the physics schemes and `shortwave`.
pub const DYNAMICS: [&str; 8] = [
    "advection_h",
    "advection_v",
    "adiabatic",
    "truncation",
    "semi_implicit",
    "hyperdiffusion",
    "energy_fixer",
    "time_filter",
];

/// Terms accumulated as changes of the spectral temperature.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub(super) enum Spectral {
    Hyperdiffusion,
    EnergyFixer,
    TimeFilter,
}

/// Accumulated sums; see the module documentation.
pub struct HeatBudget {
    start: f64,
    /// Model time at the start of the first accumulated step \[s\].
    begun: f64,
    active: bool,
    steps: u64,
    /// Σ τ \[s\].
    seconds: f64,
    /// Σ τ·rate of each scheme and of the shortwave `[term][lev][point]` \[K\].
    physics: Vec<f64>,
    /// Σ τ·x of T'δ, σ-advection, κTω/p, the model's grid-point tendency, U T', V T' and T
    /// `[lev][point]`.
    t_div: Vec<f64>,
    adv_v: Vec<f64>,
    adiabatic: Vec<f64>,
    rest: Vec<f64>,
    ut: Vec<f64>,
    vt: Vec<f64>,
    t: Vec<f64>,
    /// Σ τ·p_s `[point]` \[Pa s\].
    ps: Vec<f64>,
    /// Σ τ (δ^n − ½(δ^{n−1} + δ^{n+1})), spectral.
    ddiv: Vec<[f64; 2]>,
    /// Σ of the spectral changes, per [`Spectral`].
    changes: [Vec<[f64; 2]>; 3],
    /// Temperature before the change being measured.
    mark: Vec<Complex>,
    /// T^{n−1} + T^n at the start.
    first: Vec<[f64; 2]>,
    /// Σ τ·diagnostic `[diagnostic][point]`; surface temperature: Σ τ·T_s, first, last.
    diag: Vec<f64>,
    ts: Vec<f64>,
    ts_first: Vec<f64>,
}

fn add(sum: &mut [f64], x: &[Real], w: f64) {
    for (s, x) in sum.iter_mut().zip(x) {
        *s += w * *x as f64;
    }
}

/// `sum += w (Σ_i c_i x_i)` over spectral fields.
fn add_spec(sum: &mut [[f64; 2]], x: &[Complex], w: f64) {
    for (s, x) in sum.iter_mut().zip(x) {
        s[0] += w * x.re as f64;
        s[1] += w * x.im as f64;
    }
}

impl Primitive {
    /// Switch the budget on from model time `start`.
    pub fn enable_heat_budget(&mut self, start: f64) {
        let (l, n, m) = (self.nlev(), self.tr.ngrid(), self.tr.layout.len());
        self.physics.set_heat_budget(self.tr.nlat());
        let grid = || vec![0.0; l * n];
        let spec = || vec![[0.0; 2]; l * m];
        self.heat_budget = Some(Box::new(HeatBudget {
            start,
            begun: start,
            active: false,
            steps: 0,
            seconds: 0.0,
            physics: vec![0.0; (self.physics.schemes.len() + 1) * l * n],
            t_div: grid(),
            adv_v: grid(),
            adiabatic: grid(),
            rest: grid(),
            ut: grid(),
            vt: grid(),
            t: grid(),
            ps: vec![0.0; n],
            ddiv: spec(),
            changes: [spec(), spec(), spec()],
            mark: Vec::new(),
            first: Vec::new(),
            diag: vec![0.0; self.physics.registry.len() * n],
            ts: vec![0.0; n],
            ts_first: Vec::new(),
        }));
    }

    /// Start of a step of length `tau`: decide whether it is accumulated and add the physics.
    pub(super) fn heat_physics(&mut self, tau: f64) {
        let Some(mut b) = self.heat_budget.take() else {
            return;
        };
        b.active = self.steps as f64 * self.settings.dt + 1e-6 >= b.start;
        if b.active {
            let surface = |m: &Self| -> Vec<f64> {
                m.surface
                    .as_ref()
                    .map_or_else(Vec::new, |s| (0..s.len()).map(|p| s.ts_cell(p)).collect())
            };
            let ts = surface(self);
            if b.steps == 0 {
                b.begun = self.steps as f64 * self.settings.dt;
                b.first = self.heat_two_levels();
                b.ts_first = ts.clone();
            }
            b.steps += 1;
            b.seconds += tau;
            let (l, nlat, nlon) = (self.nlev(), self.tr.nlat(), self.tr.nlon());
            let rows = &self.physics.row_tbudget;
            let per_row = rows.len() / nlat;
            b.physics
                .par_chunks_mut(nlat * nlon)
                .enumerate()
                .for_each(|(o, dst)| {
                    // o = term · L + level
                    for (j, x) in dst.chunks_mut(nlon).enumerate() {
                        let r = &rows[j * per_row + o * nlon..][..nlon];
                        x.iter_mut().zip(r).for_each(|(a, b)| *a += tau * b);
                    }
                });
            debug_assert_eq!(
                b.physics.len(),
                (self.physics.schemes.len() + 1) * l * nlat * nlon
            );
            add(&mut b.diag, self.physics.diag.as_slice(), tau);
            b.ts.iter_mut().zip(&ts).for_each(|(s, x)| *s += tau * x);
        }
        self.heat_budget = Some(b);
    }

    /// After the explicit tendencies: the grid-point terms of the dynamics.
    pub(super) fn heat_dynamics(&mut self, tau: f64) {
        let Some(b) = self.heat_budget.as_mut().filter(|b| b.active) else {
            return;
        };
        let (w, lev) = (&self.work, &self.levels);
        let g = &w.grids;
        let (l, n, nlon) = (lev.nlev, self.tr.ngrid(), self.tr.nlon());
        let (kappa, tref) = (self.planet.kappa(), self.planet.t_ref);
        for (sum, x) in [
            (&mut b.rest, &w.trest),
            (&mut b.ut, &w.tu),
            (&mut b.vt, &w.tv),
        ] {
            add(sum, x.as_slice(), tau);
        }
        (b.ps.iter_mut().zip(&g.lnps)).for_each(|(s, x)| *s += tau * (*x as f64).exp());
        let at = |x: &Grid3, k: usize, p: usize| x[k][p] as f64;
        for k in 0..l {
            for p in 0..n {
                let (o, t) = (k * n + p, at(&g.t, k, p));
                let below = if k + 1 < l {
                    at(&w.sdl, k, p) * (at(&g.t, k + 1, p) - t)
                } else {
                    0.0
                };
                let above = if k > 0 {
                    at(&w.sdl, k - 1, p) * (t - at(&g.t, k - 1, p))
                } else {
                    0.0
                };
                b.t_div[o] += tau * t * at(&g.div, k, p);
                b.adv_v[o] -= tau * (below + above) / (2.0 * lev.dsigma[k]);
                b.t[o] += tau * (tref + t);
            }
        }
        let (mut div, mut vg, mut omega) = (vec![0.0; l], vec![0.0; l], vec![0.0; l]);
        for p in 0..n {
            let ic2 = self.tr.inv_cos2[p / nlon] as f64;
            for k in 0..l {
                div[k] = at(&g.div, k, p);
                vg[k] = (at(&g.u, k, p) * g.px[p] as f64 + at(&g.v, k, p) * g.py[p] as f64) * ic2;
            }
            lev.omega_over_p(&div, &vg, &mut omega);
            for (k, w) in omega.iter().enumerate() {
                b.adiabatic[k * n + p] += tau * kappa * (tref + at(&g.t, k, p)) * w;
            }
        }
    }

    /// After the semi-implicit solve (`next` before diffusion).
    pub(super) fn heat_semi_implicit(&mut self, first: bool, tau: f64, next: &super::PeState) {
        let Some(b) = self.heat_budget.as_mut().filter(|b| b.active) else {
            return;
        };
        let minus = if first { &self.curr } else { &self.prev };
        add_spec(&mut b.ddiv, self.curr.div.as_slice(), tau);
        add_spec(&mut b.ddiv, minus.div.as_slice(), -0.5 * tau);
        add_spec(&mut b.ddiv, next.div.as_slice(), -0.5 * tau);
        b.mark.clear();
        b.mark.extend_from_slice(next.tmp.as_slice());
    }

    /// Add the change of `tmp` since the last mark to `term` and mark it again.
    pub(super) fn heat_add(&mut self, term: Spectral, tmp: &Spec3) {
        let Some(b) = self.heat_budget.as_mut().filter(|b| b.active) else {
            return;
        };
        let sum = &mut b.changes[term as usize];
        add_spec(sum, tmp.as_slice(), 1.0);
        add_spec(sum, &b.mark, -1.0);
        b.mark.copy_from_slice(tmp.as_slice());
    }

    /// Before the time filter: mark T^n + T^{n+1} (`centre` = T^n; T^{n+1} is `self.curr`).
    pub(super) fn heat_mark(&mut self, centre: &Spec3) {
        let Some(b) = self.heat_budget.as_mut().filter(|b| b.active) else {
            return;
        };
        let new = self.curr.tmp.as_slice();
        b.mark.clear();
        b.mark
            .extend(centre.as_slice().iter().zip(new).map(|(a, c)| *a + *c));
    }

    /// After the time filter.
    pub(super) fn heat_filter(&mut self, centre: &Spec3) {
        let Some(b) = self.heat_budget.as_mut().filter(|b| b.active) else {
            return;
        };
        let sum = &mut b.changes[Spectral::TimeFilter as usize];
        add_spec(sum, centre.as_slice(), 1.0);
        add_spec(sum, self.curr.tmp.as_slice(), 1.0);
        add_spec(sum, &b.mark, -1.0);
    }

    /// T^{n−1} + T^n, spectral.
    fn heat_two_levels(&self) -> Vec<[f64; 2]> {
        let mut s = vec![[0.0; 2]; self.curr.tmp.as_slice().len()];
        add_spec(&mut s, self.prev.tmp.as_slice(), 1.0);
        add_spec(&mut s, self.curr.tmp.as_slice(), 1.0);
        s
    }

    /// The budget as time means (module documentation), if on and any step was accumulated:
    /// `terms` \[K s⁻¹\], `storage` \[K s⁻¹\], `t` \[K\], `ps` \[Pa\], `diag` (the physics diagnostics in their
    /// units), `ts`, `ts_first`, `ts_last` \[K\].
    pub fn heat_budget_arrays(&self) -> Option<NamedArrays> {
        let b = self.heat_budget.as_ref().filter(|b| b.steps > 0)?;
        let (l, n, m) = (self.nlev(), self.tr.ngrid(), self.tr.layout.len());
        let (nlat, nlon) = (self.tr.nlat(), self.tr.nlon());
        let real = |x: &[f64]| -> Vec<Real> { x.iter().map(|&v| v as Real).collect() };
        let synth = |x: &[[f64; 2]]| -> Vec<f64> {
            let c: Vec<Complex> = x
                .iter()
                .map(|v| Complex::new(v[0] as Real, v[1] as Real))
                .collect();
            self.tr.synthesis(&c).iter().map(|&v| v as f64).collect()
        };
        let mean = |x: &[f64]| -> Vec<f64> { x.iter().map(|v| v / b.seconds).collect() };
        let levels = |f: &dyn Fn(usize) -> Vec<f64>| -> Vec<f64> { (0..l).flat_map(f).collect() };
        let grid = |k: usize| k * n..(k + 1) * n;
        let spec = |k: usize| k * m..(k + 1) * m;

        let mut terms = b.physics.clone();
        terms.extend(levels(&|k| {
            let fl = self.tr.div(&real(&b.ut[grid(k)]), &real(&b.vt[grid(k)]));
            let fl = self.tr.synthesis(&fl);
            let td = &b.t_div[grid(k)];
            td.iter().zip(&fl).map(|(a, f)| a - *f as f64).collect()
        }));
        terms.extend_from_slice(&b.adv_v);
        terms.extend_from_slice(&b.adiabatic);
        terms.extend(levels(&|k| {
            let rest = &b.rest[grid(k)];
            let kept = self.tr.synthesis(&self.tr.analysis(&real(rest)));
            kept.iter().zip(rest).map(|(a, r)| *a as f64 - r).collect()
        }));
        terms.extend(levels(&|k| {
            let mut s = vec![[0.0; 2]; m];
            for j in 0..=k {
                let c = self.si.tau[k * l + j] as f64;
                for (x, d) in s.iter_mut().zip(&b.ddiv[spec(j)]) {
                    x[0] += c * d[0];
                    x[1] += c * d[1];
                }
            }
            synth(&s)
        }));
        for x in &b.changes {
            terms.extend(levels(&|k| synth(&x[spec(k)])));
        }
        let now = self.heat_two_levels();
        let change: Vec<[f64; 2]> = now
            .iter()
            .zip(&b.first)
            .map(|(a, c)| [a[0] - c[0], a[1] - c[1]])
            .collect();
        let storage = levels(&|k| synth(&change[spec(k)]));

        let names: Vec<&str> = (self.physics.schemes.iter().map(|s| s.name()))
            .chain(["shortwave"])
            .chain(DYNAMICS)
            .collect();
        let diag = self.physics.registry.names();
        let mut arrays = vec![
            (
                "terms".to_string(),
                vec![names.len(), l, nlat, nlon],
                mean(&terms),
            ),
            ("storage".into(), vec![l, nlat, nlon], mean(&storage)),
            ("t".into(), vec![l, nlat, nlon], mean(&b.t)),
            ("ps".into(), vec![nlat, nlon], mean(&b.ps)),
        ];
        if !diag.is_empty() {
            arrays.push(("diag".into(), vec![diag.len(), nlat, nlon], mean(&b.diag)));
        }
        if let Some(s) = &self.surface {
            let last = (0..n).map(|p| s.ts_cell(p)).collect();
            for (name, x) in [
                ("ts", mean(&b.ts)),
                ("ts_first", b.ts_first.clone()),
                ("ts_last", last),
            ] {
                arrays.push((name.into(), vec![nlat, nlon], x));
            }
        }
        Some(NamedArrays {
            description: serde_json::json!({
                "description": "heating budget by process, time means; \
                                see crates/toyclim-core/src/primitive/heat_budget.rs",
                "terms": names,
                "terms_unit": "K s-1",
                "diag": diag,
                "sigma": self.levels.full,
                "sigma_half": self.levels.half,
                "lat_deg": self.tr.grid.lat.iter().map(|x| x.to_degrees()).collect::<Vec<_>>(),
                "lon_deg": self.tr.grid.lon.iter().map(|x| x.to_degrees()).collect::<Vec<_>>(),
                "start_day": b.begun / 86400.0,
                "end_day": self.steps as f64 * self.settings.dt / 86400.0,
                "steps": b.steps,
                "seconds": b.seconds,
                "dt": self.settings.dt,
            }),
            arrays,
        })
    }
}

#[cfg(test)]
#[path = "heat_budget_tests.rs"]
mod tests;
