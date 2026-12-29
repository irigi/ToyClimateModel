//! Temperature hyperdiffusion with the pressure-surface correction (SPEC.md §9.8,
//! "Temperature diffusion over mountains"; `[diffusion] temperature = "pressure"`), and the
//! term that makes it keep the energy (`[diffusion] conserve_energy = true`, off by default).
//!
//! **The energy-keeping form** (docs/plans/energy-smoothing-repair.md). The smoothing changes T
//! on a σ level by dT with ⟨dT⟩ = 0, but the energy is ⟨p_s T⟩, so ⟨p_s dT⟩ ≠ 0 is heat from
//! nothing. With G from ∇²G = dT the step becomes
//!
//! dT + ∇ln p_s · ∇G, so that p_s (dT + ∇ln p_s · ∇G) = ∇ · (p_s ∇G), whose mean is zero.
//!
//! - *From the paper* (Becker and Burkhardt 2007, Mon. Wea. Rev. 135, 1439–1454,
//!   doi 10.1175/MWR3348.1): the condition on every layer, eq. (36), ∫ df Δp_l q_l = 0; the form
//!   that meets it, eq. (38), q_l = c_p Pr⁻¹ (Δp_l)⁻¹ ∇ · (Δp_l K ∇T_l) (both p. 1443); the added
//!   term, eq. (50), c_p Pr⁻¹ (Δp_l)⁻¹ K Δb_l ∇T_l · ∇p_s (p. 1444), on σ levels K ∇T · ∇ln p_s.
//!   Theirs is an ordinary ∇² diffusion, faded out towards the ground because of mountains.
//! - *Our own step:* the flux ∇G of the ∇⁸ smoothing in the place of K ∇T, with the reference
//!   profile kept inside dT, on all levels down to the ground. No text read does this.
//!
//! It holds for any gas, gravity, relief, order and smoothing time; there is no constant.

use super::state::Field3;
use super::Primitive;
use crate::spectral::ops::inv_laplacian;
use crate::spectral::Complex;
use crate::time::leapfrog::scale_by;
use crate::Real;
use rayon::prelude::*;

/// Reference temperature profile of the pressure-surface correction of the T diffusion
/// \[K\] at pressure `p` \[Pa\]: the U.S. Standard Atmosphere 1976 below 20 km (NOAA, NASA
/// and USAF 1976, Table 4): T = 288.15 K (p / 101 325 Pa)^(R Γ / g) with Γ = 6.5 K/km,
/// R = 287.053 J kg⁻¹ K⁻¹, g = 9.80665 m s⁻² (exponent 0.190263), and 216.65 K above the
/// tropopause (p < 22 632 Pa). Only its shape matters: the correction removes the part of T
/// on σ surfaces that follows the orography.
pub fn reference_temperature(p: f64) -> f64 {
    let (t0, p0, a, tt) = REF_ATMOSPHERE;
    (t0 * (p / p0).powf(a)).max(tt)
}

/// T₀ \[K\], p₀ \[Pa\], exponent R Γ / g and tropopause temperature \[K\] of
/// `reference_temperature`.
pub(crate) const REF_ATMOSPHERE: (f64, f64, f64, f64) = (288.15, 101_325.0, 0.190_263, 216.65);

impl Primitive {
    /// ∇ln p_s · ∇G on the grid with ∇²G = `dt`; `grad_lnps` = `Transform::grad` of ln p_s.
    pub(super) fn energy_term_grid(
        &self,
        grad_lnps: &(Vec<Real>, Vec<Real>),
        dt: &[Complex],
    ) -> Vec<Real> {
        let tr = &self.tr;
        let g = inv_laplacian(&tr.layout, dt, tr.radius);
        let (mut x, y) = tr.grad(&g);
        let nlon = tr.nlon();
        let (px, py) = grad_lnps;
        for (i, (a, b)) in x.iter_mut().zip(&y).enumerate() {
            // both gradients carry a factor cos φ
            *a = (*a * px[i] + b * py[i]) * tr.inv_cos2[i / nlon];
        }
        x
    }

    /// The implicit smoothing of T with the factors `diff`, T ← D T, or T ← T_ref + D (T − T_ref)
    /// with the pressure-surface correction, and the energy-keeping term if switched on.
    /// `lnps` is that of the same time level.
    pub(super) fn diffuse_temperature(
        &self,
        lnps: &[Complex],
        diff: &[Real],
        tmp: &mut Field3<Complex>,
    ) {
        let before = self.settings.diffusion_t_energy.then(|| tmp.clone());
        for k in 0..self.nlev() {
            scale_by(&mut tmp[k], diff);
        }
        if self.settings.diffusion_t_pressure {
            // T ← R + D (T − R) = D T + (1 − D) R with R the reference profile at σ p_s
            // (implicit diffusion of T − R; ℓ = 0 untouched since D = 1 there)
            let r = self.reference_temperature_spec(lnps);
            for (k, rk) in r.iter().enumerate() {
                for ((c, x), d) in tmp[k].iter_mut().zip(rk).zip(diff) {
                    *c += x * (1.0 - d);
                }
            }
        }
        if let Some(before) = before {
            self.keep_energy_of_t_diffusion(lnps, &before, tmp);
        }
    }

    /// Add ∇ln p_s · ∇G to `tmp`, which the smoothing has just changed from `before`; see the
    /// module documentation. `lnps` is that of the same time level.
    pub(super) fn keep_energy_of_t_diffusion(
        &self,
        lnps: &[Complex],
        before: &Field3<Complex>,
        tmp: &mut Field3<Complex>,
    ) {
        let grad = self.tr.grad(lnps);
        let extra: Vec<Vec<Complex>> = (0..self.nlev())
            .into_par_iter()
            .map(|k| {
                let dt: Vec<Complex> = tmp[k].iter().zip(&before[k]).map(|(a, b)| a - b).collect();
                self.tr.analysis(&self.energy_term_grid(&grad, &dt))
            })
            .collect();
        for (k, e) in extra.iter().enumerate() {
            for (c, x) in tmp[k].iter_mut().zip(e) {
                *c += x;
            }
        }
    }

    /// Spectral coefficients per level of `reference_temperature(σ_k p_s) − T̄` for the
    /// surface pressure of `lnps` (the pressure-surface correction of the T diffusion).
    /// Below the reference tropopause the profile separates, T₀ σ^a (p_s/p₀)^a, so those
    /// levels share one transform; levels entirely above it are constant (zero for ℓ > 0,
    /// where alone the correction acts); only levels the tropopause crosses get their own.
    pub(crate) fn reference_temperature_spec(&self, lnps: &[Complex]) -> Vec<Vec<Complex>> {
        let ps: Vec<f64> = self
            .tr
            .synthesis(lnps)
            .iter()
            .map(|x| (*x as f64).exp())
            .collect();
        let (pmin, pmax) = ps
            .iter()
            .fold((f64::MAX, f64::MIN), |(a, b), &p| (a.min(p), b.max(p)));
        let tbar = self.planet.t_ref;
        let tr = &self.tr;
        let (t0, p0, a, tt) = REF_ATMOSPHERE;
        let below = |p: f64| t0 * (p / p0).powf(a) >= tt;
        let shared = tr.analysis(
            &ps.iter()
                .map(|&p| (p / p0).powf(a) as Real)
                .collect::<Vec<_>>(),
        );
        let zero = tr.spec_zeros();
        self.levels
            .full
            .par_iter()
            .map(|&s| {
                if below(s * pmin) {
                    let f = (t0 * s.powf(a)) as Real;
                    let mut v: Vec<Complex> = shared.iter().map(|c| c * f).collect();
                    v[0] -= Complex::new((tbar * std::f64::consts::SQRT_2) as Real, 0.0);
                    v
                } else if !below(s * pmax) {
                    let mut v = zero.clone();
                    v[0] = Complex::new(((tt - tbar) * std::f64::consts::SQRT_2) as Real, 0.0);
                    v
                } else {
                    let g: Vec<Real> = ps
                        .iter()
                        .map(|&p| (reference_temperature(s * p) - tbar) as Real)
                        .collect();
                    tr.analysis(&g)
                }
            })
            .collect()
    }
}
