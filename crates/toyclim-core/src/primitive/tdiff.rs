//! Temperature hyperdiffusion with the pressure-surface correction (SPEC.md §9.8,
//! "Temperature diffusion over mountains"; `[diffusion] temperature = "pressure"`).

use super::Primitive;
use crate::spectral::Complex;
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
