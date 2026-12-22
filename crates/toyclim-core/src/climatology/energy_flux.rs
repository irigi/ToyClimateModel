//! Vertical and poleward fluxes of moist static energy m = c_p T + Φ + L q (Kaspi & Showman
//! 2015, eq. 17), accumulated online with the climatology's samples (diagnostic only, off by
//! default: `[climatology] energy_flux = { pressures_hpa = [...] }`).
//!
//! The products are kept separately for T, Φ and q, so that m, its dry part and its latent
//! part follow by linear combination with the planet's c_p and L, and no constant is fixed here.
//! Kept on two sets of surfaces:
//! - `sigma`: the model's full levels, with the meridional *mass* flux V = p_s v, so that the
//!   poleward transport across a latitude is 2πa cosφ Σ_k Δσ_k \[V x\]_k / g;
//! - `pressure`: chosen pressure surfaces, V = v, ω and x interpolated linearly in ln p (as the
//!   output fields; constant beyond the outermost full levels, so a surface below the ground
//!   carries the lowest level's values).
//!
//! On both, the upward flux through the surface is −\[ω x\] / g \[W m⁻²\]. Sums per surface:
//! - [`PRODUCTS`]: zonal means \[ω T\], \[ω Φ\], \[ω q\], \[V T\], \[V Φ\], \[V q\] (the total flux);
//! - [`MEANS`]: maps of ω, V, T, Φ, q. The flux of the time-mean flow is \[ω̄ x̄\]; the eddy flux
//!   of the paper (deviations from the time mean, eq. 18) is the total minus it.
//!
//! This is the transport by the resolved winds. Boundary-layer diffusion, convection schemes
//! and radiation are not in it. Without humidity q = 0. Only `Model::field` is read.

use super::Climatology;
use crate::model::Model;
use crate::Real;

/// Products with zonal sums, in storage order.
pub const PRODUCTS: [&str; 6] = ["w_t", "w_phi", "w_q", "v_t", "v_phi", "v_q"];
/// Fields with time-mean maps, in storage order (`v` is p_s v on the σ levels).
pub const MEANS: [&str; 5] = ["w", "v", "t", "phi", "q"];

/// Sums on one set of surfaces.
pub struct FluxSums {
    pub nsurf: usize,
    /// `[product][surface][lat]`: sums over samples of zonal means.
    pub zonal: Vec<f64>,
    /// `[field][surface][lat][lon]`: sums over samples.
    pub maps: Vec<f64>,
}

impl FluxSums {
    fn new(nsurf: usize, nlat: usize, nlon: usize) -> Self {
        FluxSums {
            nsurf,
            zonal: vec![0.0; PRODUCTS.len() * nsurf * nlat],
            maps: vec![0.0; MEANS.len() * nsurf * nlat * nlon],
        }
    }

    /// Add one point: `x` = ω, V, T, Φ, q on surface `s`.
    fn add(&mut self, s: usize, j: usize, i: usize, nlat: usize, nlon: usize, x: [f64; 5]) {
        let n = self.nsurf;
        for (f, v) in x.iter().enumerate() {
            self.maps[((f * n + s) * nlat + j) * nlon + i] += v;
        }
        for (w, flow) in x[..2].iter().enumerate() {
            for (c, tracer) in x[2..].iter().enumerate() {
                self.zonal[((w * 3 + c) * n + s) * nlat + j] += flow * tracer / nlon as f64;
            }
        }
    }
}

/// The accumulator; the number of samples is the climatology's `count`.
pub struct EnergyFlux {
    /// Full σ levels.
    pub levels: Vec<f64>,
    /// Pressure surfaces \[Pa\].
    pub pressures: Vec<f64>,
    pub sigma: FluxSums,
    pub pressure: FluxSums,
}

/// One sample: level-major grid fields and the surface pressure.
pub struct Sample<'a> {
    pub omega: &'a [Real],
    pub v: &'a [Real],
    pub t: &'a [Real],
    pub phi: &'a [Real],
    /// None for a dry model.
    pub q: Option<&'a [Real]>,
    pub ps: &'a [Real],
}

impl EnergyFlux {
    pub fn new(
        levels: Vec<f64>,
        pressures_hpa: &[f64],
        nlat: usize,
        nlon: usize,
    ) -> Result<Self, String> {
        let ok = pressures_hpa.iter().all(|p| p.is_finite() && *p > 0.0)
            && pressures_hpa.windows(2).all(|w| w[0] < w[1]);
        if !ok {
            return Err("energy_flux pressures_hpa must be positive and increasing".into());
        }
        Ok(EnergyFlux {
            sigma: FluxSums::new(levels.len(), nlat, nlon),
            pressure: FluxSums::new(pressures_hpa.len(), nlat, nlon),
            pressures: pressures_hpa.iter().map(|p| p * 100.0).collect(),
            levels,
        })
    }

    /// Add the model's current state.
    pub(super) fn sample(&mut self, model: &dyn Model) {
        let g = model.grid();
        let field = |n: &str| model.field(n).expect("checked when switched on").data;
        let q = model.field("q").map(|f| f.data);
        self.add(
            &Sample {
                omega: &field("omega"),
                v: &field("v"),
                t: &field("t"),
                phi: &field("phi"),
                q: q.as_deref(),
                ps: &field("ps"),
            },
            g.nlat,
            g.nlon,
        );
    }

    /// Add one sample.
    pub fn add(&mut self, s: &Sample, nlat: usize, nlon: usize) {
        let (l, n) = (self.levels.len(), nlat * nlon);
        let lnsig: Vec<f64> = self.levels.iter().map(|x| x.ln()).collect();
        for j in 0..nlat {
            for i in 0..nlon {
                let p = j * nlon + i;
                let ps = s.ps[p] as f64;
                let at = |k: usize| {
                    let o = k * n + p;
                    [
                        s.omega[o] as f64,
                        s.v[o] as f64,
                        s.t[o] as f64,
                        s.phi[o] as f64,
                        s.q.map_or(0.0, |q| q[o] as f64),
                    ]
                };
                for k in 0..l {
                    let mut x = at(k);
                    x[1] *= ps;
                    self.sigma.add(k, j, i, nlat, nlon, x);
                }
                for (m, &pr) in self.pressures.iter().enumerate() {
                    let target = (pr / ps).ln();
                    let x = if target <= lnsig[0] {
                        at(0)
                    } else if target >= lnsig[l - 1] {
                        at(l - 1)
                    } else {
                        let k = lnsig.partition_point(|&x| x < target) - 1;
                        let w = (target - lnsig[k]) / (lnsig[k + 1] - lnsig[k]);
                        let (a, b) = (at(k), at(k + 1));
                        std::array::from_fn(|f| a[f] * (1.0 - w) + b[f] * w)
                    };
                    self.pressure.add(m, j, i, nlat, nlon, x);
                }
            }
        }
    }
}

impl Climatology {
    /// Switch the energy fluxes on; they share the climatology's samples.
    pub fn enable_energy_flux(
        &mut self,
        model: &dyn Model,
        pressures_hpa: &[f64],
    ) -> Result<(), String> {
        for f in ["omega", "phi"] {
            if model.field(f).is_none() {
                return Err(format!("energy_flux needs field {f:?}"));
            }
        }
        let g = model.grid();
        self.energy_flux = Some(EnergyFlux::new(
            model.sigma(),
            pressures_hpa,
            g.nlat,
            g.nlon,
        )?);
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Two samples of a wave on a planet with p_s = 3 bar: ω = ±A + B cos λ, v = C + D cos λ
    /// (the ± is a transient), T linear in ln p plus a wave and the same transient, Φ and q
    /// constant. Zonal means of the products, the time means and the resulting eddy flux are
    /// known in closed form on a pressure surface between levels and on the σ levels.
    #[test]
    fn wave_and_transient_fluxes_are_exact() {
        let levels = vec![0.1, 0.3, 0.55, 0.8, 0.95];
        let (nlat, nlon, l) = (2usize, 16usize, levels.len());
        let ps = 3.0e5;
        let (a, b, c, d) = (0.02, 0.05, 3.0, 4.0);
        let (t1, e, h) = (2.0, 6.0, 40.0); // transient, wave, slope in ln σ
        let (phi0, q0) = (5.0e4, 0.004);
        let mut x = EnergyFlux::new(levels.clone(), &[500.0, 1500.0], nlat, nlon).unwrap();
        let cos = |i: usize| (std::f64::consts::TAU * i as f64 / nlon as f64).cos();
        for sign in [1.0, -1.0] {
            let make = |f: &dyn Fn(usize, usize) -> f64| -> Vec<Real> {
                (0..l * nlat * nlon)
                    .map(|o| f(o / (nlat * nlon), o % nlon) as Real)
                    .collect()
            };
            let omega = make(&|_, i| sign * a + b * cos(i));
            let v = make(&|_, i| c + d * cos(i));
            let t = make(&|k, i| 280.0 + h * levels[k].ln() + sign * t1 + e * cos(i));
            let (phi, q) = (make(&|_, _| phi0), make(&|_, _| q0));
            let psf = vec![ps as Real; nlat * nlon];
            x.add(
                &Sample {
                    omega: &omega,
                    v: &v,
                    t: &t,
                    phi: &phi,
                    q: Some(&q),
                    ps: &psf,
                },
                nlat,
                nlon,
            );
        }
        let close = |got: f64, want: f64, what: &str| {
            let tol = if cfg!(feature = "f32") { 1e-4 } else { 1e-11 };
            assert!(
                (got - want).abs() <= tol * want.abs().max(1.0),
                "{what}: {got} against {want}"
            );
        };
        let check = |s: &FluxSums, m: usize, tbar: f64, vs: f64| {
            let z = |p: usize, j: usize| 0.5 * s.zonal[(p * s.nsurf + m) * nlat + j];
            for j in 0..nlat {
                // time and zonal mean of (±A + B cos)(T̄ ± T₁ + E cos) = A T₁ + B E / 2
                close(z(0, j), a * t1 + 0.5 * b * e, "w T");
                close(z(1, j), 0.0, "w phi");
                close(z(2, j), 0.0, "w q");
                close(z(3, j), vs * (c * tbar + 0.5 * d * e), "v T");
                close(z(4, j), vs * c * phi0, "v phi");
                close(z(5, j), vs * c * q0, "v q");
                // the time-mean flow keeps the wave and loses the transient
                let map =
                    |f: usize, i: usize| 0.5 * s.maps[((f * s.nsurf + m) * nlat + j) * nlon + i];
                let mean = (0..nlon).map(|i| map(0, i) * map(2, i)).sum::<f64>() / nlon as f64;
                close(z(0, j) - mean, a * t1, "transient eddy w T");
            }
        };
        check(&x.pressure, 0, 280.0 + h * (0.5e5f64 / ps).ln(), 1.0);
        check(&x.pressure, 1, 280.0 + h * (1.5e5f64 / ps).ln(), 1.0);
        for (k, s) in levels.iter().enumerate() {
            check(&x.sigma, k, 280.0 + h * s.ln(), ps);
        }
    }

    #[test]
    fn pressures_must_increase() {
        assert!(EnergyFlux::new(vec![0.5], &[600.0, 400.0], 2, 4).is_err());
        assert!(EnergyFlux::new(vec![0.5], &[0.0], 2, 4).is_err());
        assert!(EnergyFlux::new(vec![0.5], &[], 2, 4).is_ok());
    }
}
