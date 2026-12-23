//! Vapour budget by process, level and column (diagnostic only); the counterpart of
//! [`super::heat_budget`] for the grid-point humidity (tracer 0 of the semi-Lagrangian
//! transport), with the same structure and output format.
//!
//! With `[climatology] vapour_budget = true` the model accumulates, from the climatology start
//! on and in every step, the change each process makes to q on the σ levels. Output: time means
//! over the accumulated steps in kg kg⁻¹ s⁻¹, `[term][lev][lat][lon]`, in this order: each
//! column-physics scheme, then [`super::qbudget::TRANSPORT`] (clip of negative values, transport,
//! mass fixer, time filter). The humidity has no horizontal diffusion.
//!
//! **Closure.** As for the heat: S = q^{n−1} + q^n changes in a step by exactly the increments
//! made in it, so `storage` = [S(end) − S(start)] / Σ τ equals the sum of the terms to round-off
//! at every point. No term is a remainder.
//!
//! Beside the sum, never part of it:
//! - `advection_h` = −v·∇q (qδ − ∇·(vq), spectral) and `advection_v` = −σ̇ ∂q/∂σ (centred), both
//!   of the time level n. The transport minus these two estimates the mixing by the
//!   semi-Lagrangian interpolation; it also holds the truncation error of the two;
//! - `ls_rate`: the large-scale condensation of each step sorted by its rate into the bins of
//!   [`RATE_EDGES`], `[bin][lev][lat][lon]`, positive for condensation;
//!   Left out with `[clouds] condensate = "prognostic"`: there the scheme `cloud_water` both
//!   condenses and evaporates, and its term is the net of the two, not a rate of rain;
//! - `q`: mean humidity of the time level n.
//!
//! The accumulation is not part of the restart state: after a restart the budget covers the new
//! segment only. Nothing here changes the model state.

use super::qbudget::TRANSPORT;
use super::Primitive;
use crate::model::NamedArrays;
use crate::Real;
use rayon::prelude::*;

/// Edges of the rates of large-scale condensation \[kg kg⁻¹ s⁻¹\]; the first and last bins are
/// open. 2.6e-8 and 5.8e-8 are c₀ q_crit (1 − 1/e) of Sundqvist's conversion of cloud water to
/// rain with c₀ = 1.67e-4 s⁻¹ and q_crit = 0.25 and 0.55 g/kg (IFS Cy41r2 Part IV, eqs. 7.49–7.52,
/// p. 103), 1.0e-8 the same for ice (eq. 7.55); the others spread the range.
pub const RATE_EDGES: [f64; 5] = [1.0e-8, 2.6e-8, 5.8e-8, 1.2e-7, 3.0e-7];

/// Accumulated sums; see the module documentation.
pub struct VapourBudget {
    start: f64,
    /// Model time at the start of the first accumulated step \[s\].
    begun: f64,
    active: bool,
    steps: u64,
    /// Σ τ \[s\].
    seconds: f64,
    names: Vec<&'static str>,
    /// Index of the large-scale condensation among the schemes.
    ls: Option<usize>,
    /// Σ of the changes `[term][lev][point]` \[kg/kg\].
    terms: Vec<f64>,
    /// Σ τ·rate per rate bin `[bin][lev][point]`.
    ls_rate: Vec<f64>,
    /// Σ τ·x of qδ, −σ̇ ∂q/∂σ, U q, V q and q `[lev][point]`.
    q_div: Vec<f64>,
    adv_v: Vec<f64>,
    uq: Vec<f64>,
    vq: Vec<f64>,
    q: Vec<f64>,
    /// q^{n−1} + q^n at the start.
    first: Vec<f64>,
}

impl Primitive {
    /// Switch the budget on from model time `start`. Fails without grid-point humidity.
    pub fn enable_vapour_budget(&mut self, start: f64) -> Result<(), String> {
        if self.curr.gq.is_empty() {
            return Err("vapour_budget needs the semi-Lagrangian humidity \
                        ([dynamics] tracer_transport = \"semi_lagrangian\")"
                .into());
        }
        let n3 = self.nlev() * self.tr.ngrid();
        self.physics.set_vapour_budget(self.tr.nlat());
        let names: Vec<&'static str> = (self.physics.schemes.iter().map(|s| s.name()))
            .chain(TRANSPORT)
            .collect();
        self.vapour_budget = Some(Box::new(VapourBudget {
            start,
            begun: start,
            active: false,
            steps: 0,
            seconds: 0.0,
            ls: names.iter().position(|n| *n == "large_scale_condensation"),
            terms: vec![0.0; names.len() * n3],
            names,
            ls_rate: vec![0.0; (RATE_EDGES.len() + 1) * n3],
            q_div: vec![0.0; n3],
            adv_v: vec![0.0; n3],
            uq: vec![0.0; n3],
            vq: vec![0.0; n3],
            q: vec![0.0; n3],
            first: Vec::new(),
        }));
        Ok(())
    }

    /// Whether the current step is accumulated.
    pub(super) fn vapour_active(&self) -> bool {
        self.vapour_budget.as_ref().is_some_and(|b| b.active)
    }

    /// Start of a step of length `tau`: decide whether it is accumulated and add the physics.
    pub(super) fn vapour_physics(&mut self, tau: f64) {
        let Some(mut b) = self.vapour_budget.take() else {
            return;
        };
        b.active = self.steps as f64 * self.settings.dt + 1e-6 >= b.start;
        if b.active {
            if b.steps == 0 {
                b.begun = self.steps as f64 * self.settings.dt;
                b.first = self.vapour_two_levels();
            }
            b.steps += 1;
            b.seconds += tau;
            let (nlat, nlon) = (self.tr.nlat(), self.tr.nlon());
            let (n, n3) = (nlat * nlon, self.nlev() * nlat * nlon);
            let rows = &self.physics.row_vbudget;
            let per_row = rows.len() / nlat;
            // o = scheme · L + level
            let row = |o: usize, j: usize| &rows[j * per_row + o * nlon..][..nlon];
            b.terms[..self.physics.schemes.len() * n3]
                .par_chunks_mut(n)
                .enumerate()
                .for_each(|(o, dst)| {
                    for (j, x) in dst.chunks_mut(nlon).enumerate() {
                        x.iter_mut().zip(row(o, j)).for_each(|(a, r)| *a += tau * r);
                    }
                });
            if let Some(ls) = b.ls {
                let l = self.nlev();
                b.ls_rate
                    .par_chunks_mut(n)
                    .enumerate()
                    .for_each(|(o, dst)| {
                        let (bin, k) = (o / l, o % l);
                        for (j, x) in dst.chunks_mut(nlon).enumerate() {
                            for (a, r) in x.iter_mut().zip(row(ls * l + k, j)) {
                                if RATE_EDGES.partition_point(|e| *e <= -r) == bin {
                                    *a -= tau * r;
                                }
                            }
                        }
                    });
            }
        }
        self.vapour_budget = Some(b);
    }

    /// After the explicit tendencies: the centred advection of the time level n.
    pub(super) fn vapour_dynamics(&mut self, tau: f64) {
        let Some(b) = self.vapour_budget.as_mut().filter(|b| b.active) else {
            return;
        };
        let (g, sdl, q) = (&self.work.grids, &self.work.sdl, &self.curr.gq[0]);
        let (l, n) = (self.levels.nlev, self.tr.ngrid());
        let dsigma = &self.levels.dsigma;
        (b.q_div.par_chunks_mut(n))
            .zip(b.adv_v.par_chunks_mut(n))
            .zip(b.uq.par_chunks_mut(n))
            .zip(b.vq.par_chunks_mut(n))
            .zip(b.q.par_chunks_mut(n))
            .enumerate()
            .for_each(|(k, ((((q_div, adv_v), uq), vq), mean))| {
                for p in 0..n {
                    let x = q[k][p] as f64;
                    let mut dq = 0.0;
                    if k + 1 < l {
                        dq += sdl[k][p] as f64 * (q[k + 1][p] as f64 - x);
                    }
                    if k > 0 {
                        dq += sdl[k - 1][p] as f64 * (x - q[k - 1][p] as f64);
                    }
                    q_div[p] += tau * x * g.div[k][p] as f64;
                    adv_v[p] -= tau * dq / (2.0 * dsigma[k]);
                    uq[p] += tau * x * g.u[k][p] as f64;
                    vq[p] += tau * x * g.v[k][p] as f64;
                    mean[p] += tau * x;
                }
            });
    }

    /// Add the change `after − before` of q to the transport term `name`.
    pub(super) fn vapour_add(&mut self, name: &str, before: &[Real], after: &[Real]) {
        let Some(b) = self.vapour_budget.as_mut().filter(|b| b.active) else {
            return;
        };
        let i = (b.names.iter().position(|n| *n == name)).expect("budget term");
        let n3 = before.len();
        b.terms[i * n3..(i + 1) * n3]
            .par_iter_mut()
            .zip(before.par_iter().zip(after))
            .for_each(|(s, (x, y))| *s += *y as f64 - *x as f64);
    }

    /// q^{n−1} + q^n.
    fn vapour_two_levels(&self) -> Vec<f64> {
        let (a, c) = (self.prev.gq[0].as_slice(), self.curr.gq[0].as_slice());
        a.iter()
            .zip(c)
            .map(|(x, y)| *x as f64 + *y as f64)
            .collect()
    }

    /// The budget as time means (module documentation), if on and any step was accumulated.
    pub fn vapour_budget_arrays(&self) -> Option<NamedArrays> {
        let b = self.vapour_budget.as_ref().filter(|b| b.steps > 0)?;
        let (l, n) = (self.nlev(), self.tr.ngrid());
        let (nlat, nlon) = (self.tr.nlat(), self.tr.nlon());
        let mean = |x: &[f64]| -> Vec<f64> { x.iter().map(|v| v / b.seconds).collect() };
        let real = |x: &[f64]| -> Vec<Real> { x.iter().map(|&v| v as Real).collect() };
        let mut adv_h = Vec::with_capacity(l * n);
        for k in 0..l {
            let r = k * n..(k + 1) * n;
            let flux = (self.tr).div(&real(&b.uq[r.clone()]), &real(&b.vq[r.clone()]));
            let flux = self.tr.synthesis(&flux);
            adv_h.extend(b.q_div[r].iter().zip(&flux).map(|(a, f)| a - *f as f64));
        }
        let storage: Vec<f64> = (self.vapour_two_levels().iter().zip(&b.first))
            .map(|(x, y)| x - y)
            .collect();
        let shape = vec![l, nlat, nlon];
        let with = |m: usize| vec![m, l, nlat, nlon];
        let mut arrays = vec![
            ("terms".into(), with(b.names.len()), mean(&b.terms)),
            ("storage".into(), shape.clone(), mean(&storage)),
            ("advection_h".into(), shape.clone(), mean(&adv_h)),
            ("advection_v".into(), shape.clone(), mean(&b.adv_v)),
            ("q".into(), shape, mean(&b.q)),
            (
                "ls_rate".into(),
                with(RATE_EDGES.len() + 1),
                mean(&b.ls_rate),
            ),
        ];
        if b.names.contains(&"cloud_water") {
            // no scheme `large_scale_condensation`: zeros would read as "no condensation"
            arrays.retain(|a| a.0 != "ls_rate");
        }
        Some(NamedArrays {
            description: serde_json::json!({
                "description": "vapour budget by process, time means; \
                                see crates/toyclim-core/src/primitive/vapour_budget.rs",
                "terms": b.names,
                "terms_unit": "kg kg-1 s-1",
                "ls_rate_edges": RATE_EDGES,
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
#[path = "vapour_budget_tests.rs"]
mod tests;
