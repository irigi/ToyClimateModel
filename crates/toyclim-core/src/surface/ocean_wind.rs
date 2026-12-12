//! Reduced-gravity upper ocean layer (SPEC.md §9.4.8, P6b): a linear 1.5-layer shallow-water
//! model of the wind-driven gyres on the ocean cells of the Gaussian grid.
//!
//!   ∂u/∂t − f v = −g′ ∂η/∂x + τ_x/(ρH) − r u
//!   ∂v/∂t + f u = −g′ ∂η/∂y + τ_y/(ρH) − r v
//!   ∂η/∂t + H ∇·(u, v) = 0
//!
//! **Status: the layer alone, for the analytic tests of P6b criterion 1 (owner decisions of
//! 2026-12-12). Nothing calls it: it is not coupled to the atmosphere or to the mixed layer and
//! has no configuration key.**
//!
//! - **Grid:** Arakawa C. η sits at the cell centres, u on the eastern face of a cell, v on its
//!   southern face. A face is open if both its cells are ocean; u and v are exactly zero on
//!   closed faces, so nothing crosses a coast. The poles have no face.
//! - **Conservation:** η changes by the difference of face transports, each of which enters one
//!   cell and leaves its neighbour. The pressure gradient is the adjoint of the divergence and
//!   the Coriolis averages are antisymmetric under the discrete energy product, so neither
//!   creates energy by its space discretisation.
//! - **Time step:** forward-backward for gravity (η first, then u and v with the new η), the
//!   Coriolis term alternating (u then v, then v then u), friction implicit. Each term alone is
//!   stable for ω_max Δt < 2 ([`CGrid::gravity_limit`]; on a uniform grid
//!   c Δt √(1/Δx² + 1/Δy²) < 1, c = √(g′H) ≈ 3.5 m s⁻¹) and f Δt < 2; [`Layer::step`]
//!   sub-cycles with a margin for the two together. This replaces the implicit gravity solve SPEC.md mentions: c is so small that no elliptic
//!   solve is needed.
//! - Serial, in a fixed order: deterministic.

use crate::grid::GaussianGrid;

/// Reference density of the layer \[kg m⁻³\], as in [`super::ocean_slab::heat_capacity`].
pub const RHO: f64 = 1000.0;

/// Constants of the layer.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct LayerParams {
    /// Layer depth H \[m\] (SPEC.md §9.4.8: 400).
    pub depth: f64,
    /// Reduced gravity g′ \[m s⁻²\] (0.03).
    pub reduced_gravity: f64,
    /// Linear friction r \[s⁻¹\].
    pub friction: f64,
}

/// Metric and mask of the C grid.
#[derive(Debug, Clone)]
pub struct CGrid {
    pub nlat: usize,
    pub nlon: usize,
    /// Cell area per row \[m²\].
    pub area: Vec<f64>,
    /// East faces, per row: length and distance between the centres \[m\].
    len_u: Vec<f64>,
    dx: Vec<f64>,
    /// South faces, between rows j and j + 1: length, distance between the centres \[m\] and
    /// Coriolis parameter \[s⁻¹\].
    pub len_v: Vec<f64>,
    dy: Vec<f64>,
    f_v: Vec<f64>,
    /// Open faces.
    open_u: Vec<bool>,
    open_v: Vec<bool>,
    ocean: Vec<bool>,
}

impl CGrid {
    /// The C grid of a Gaussian grid with the given ocean cells.
    pub fn new(g: &GaussianGrid, radius: f64, rotation_rate: f64, ocean: &[bool]) -> Self {
        let (nlat, nlon) = (g.nlat, g.nlon);
        assert_eq!(ocean.len(), nlat * nlon);
        let dl = std::f64::consts::TAU / nlon as f64;
        let mu = row_edges(g);
        let edge: Vec<f64> = mu.iter().map(|m| m.asin()).collect();
        let open_u = (0..nlat * nlon)
            .map(|p| {
                let (j, i) = (p / nlon, p % nlon);
                ocean[p] && ocean[j * nlon + (i + 1) % nlon]
            })
            .collect();
        let open_v = (0..(nlat - 1) * nlon)
            .map(|p| ocean[p] && ocean[p + nlon])
            .collect();
        CGrid {
            nlat,
            nlon,
            area: g.weights.iter().map(|w| radius * radius * dl * w).collect(),
            len_u: (0..nlat)
                .map(|j| radius * (edge[j] - edge[j + 1]))
                .collect(),
            dx: g.lat.iter().map(|p| radius * p.cos() * dl).collect(),
            len_v: (1..nlat).map(|j| radius * edge[j].cos() * dl).collect(),
            dy: (1..nlat)
                .map(|j| radius * (g.lat[j - 1] - g.lat[j]))
                .collect(),
            f_v: (1..nlat).map(|j| 2.0 * rotation_rate * mu[j]).collect(),
            open_u,
            open_v,
            ocean: ocean.to_vec(),
        }
    }

    /// Largest stable step of the gravity waves \[s\]: 2 / ω_max, with ω_max² bounded by
    /// Gershgorin's theorem on the discrete operator, 2 c² max_cells Σ_(open faces) length /
    /// (centre distance · area). The bound holds for any coasts and is within 0.1 % of ω_max² on
    /// the all-ocean sphere. (The uniform-grid formula 1 / (c √(1/Δx² + 1/Δy²)) is not a bound:
    /// it overstates the limit by 12 % at the polar rows.) Infinite without an open face.
    pub fn gravity_limit(&self, p: &LayerParams) -> f64 {
        let (nlat, nlon) = (self.nlat, self.nlon);
        let mut k2 = 0.0f64;
        for j in 0..nlat {
            for i in 0..nlon {
                let q = j * nlon + i;
                let west = j * nlon + (i + nlon - 1) % nlon;
                let x = f64::from(self.open_u[q]) + f64::from(self.open_u[west]);
                let mut s = x * self.len_u[j] / self.dx[j];
                if j > 0 && self.open_v[q - nlon] {
                    s += self.len_v[j - 1] / self.dy[j - 1];
                }
                if j + 1 < nlat && self.open_v[q] {
                    s += self.len_v[j] / self.dy[j];
                }
                k2 = k2.max(s / self.area[j]);
            }
        }
        2.0 / (2.0 * p.reduced_gravity * p.depth * k2).sqrt()
    }
}

/// μ at the row edges, north to south.
pub fn row_edges(g: &GaussianGrid) -> Vec<f64> {
    let mut mu = vec![1.0f64; g.nlat + 1];
    for j in 0..g.nlat {
        mu[j + 1] = (mu[j] - g.weights[j]).clamp(-1.0, 1.0);
    }
    mu[g.nlat] = -1.0;
    mu
}

/// Friction r for which the Stommel boundary layer r/β at 30° latitude is `cells` grid cells wide
/// (SPEC.md §9.4.8: 1.5) \[s⁻¹\].
pub fn stommel_friction(radius: f64, rotation_rate: f64, nlon: usize, cells: f64) -> f64 {
    let c30 = 30f64.to_radians().cos();
    let beta = 2.0 * rotation_rate.abs() * c30 / radius;
    cells * beta * radius * c30 * std::f64::consts::TAU / nlon as f64
}

/// State of the layer: thickness anomaly η \[m\] and velocities \[m s⁻¹\].
#[derive(Debug, Clone)]
pub struct Layer {
    pub eta: Vec<f64>,
    /// On the east face of cell p.
    pub u: Vec<f64>,
    /// On the south face of cell p (rows 0..nlat − 1).
    pub v: Vec<f64>,
    /// Parity of the Coriolis order.
    odd: bool,
}

impl Layer {
    pub fn at_rest(g: &CGrid) -> Self {
        Layer {
            eta: vec![0.0; g.nlat * g.nlon],
            u: vec![0.0; g.nlat * g.nlon],
            v: vec![0.0; (g.nlat - 1) * g.nlon],
            odd: false,
        }
    }

    /// Advance by `dt` \[s\] under the stress (`taux`, `tauy`) \[N m⁻²\] at the cell centres,
    /// in equal sub-steps of at most half the gravity-wave limit and 0.5 / max|f|.
    pub fn step(&mut self, g: &CGrid, p: &LayerParams, taux: &[f64], tauy: &[f64], dt: f64) {
        let fmax = g.f_v.iter().fold(0.0f64, |m, f| m.max(f.abs()));
        let lim = (0.5 * g.gravity_limit(p)).min(0.5 / fmax.max(1e-30));
        let n = (dt / lim).ceil().max(1.0) as usize;
        for _ in 0..n {
            self.substep(g, p, taux, tauy, dt / n as f64);
        }
    }

    fn substep(&mut self, g: &CGrid, p: &LayerParams, taux: &[f64], tauy: &[f64], dt: f64) {
        let (nlat, nlon) = (g.nlat, g.nlon);
        for j in 0..nlat {
            for i in 0..nlon {
                let q = j * nlon + i;
                if !g.ocean[q] {
                    continue;
                }
                let west = j * nlon + (i + nlon - 1) % nlon;
                let mut out = g.len_u[j] * (self.u[q] - self.u[west]);
                if j > 0 {
                    out += g.len_v[j - 1] * self.v[q - nlon];
                }
                if j + 1 < nlat {
                    out -= g.len_v[j] * self.v[q];
                }
                self.eta[q] -= dt * p.depth * out / g.area[j];
            }
        }
        if self.odd {
            self.update_v(g, p, tauy, dt);
            self.update_u(g, p, taux, dt);
        } else {
            self.update_u(g, p, taux, dt);
            self.update_v(g, p, tauy, dt);
        }
        self.odd = !self.odd;
    }

    fn update_u(&mut self, g: &CGrid, p: &LayerParams, taux: &[f64], dt: f64) {
        let (nlat, nlon) = (g.nlat, g.nlon);
        for j in 0..nlat {
            let au = g.len_u[j] * g.dx[j];
            for i in 0..nlon {
                let q = j * nlon + i;
                if !g.open_u[q] {
                    continue;
                }
                let e = j * nlon + (i + 1) % nlon;
                // f v averaged over the four v faces with the weights that make the Coriolis
                // force do no work: ¼ f A_v / A_u
                let mut fv = 0.0;
                if j > 0 {
                    let k = j - 1;
                    fv += g.f_v[k] * g.len_v[k] * g.dy[k] * (self.v[q - nlon] + self.v[e - nlon]);
                }
                if j + 1 < nlat {
                    fv += g.f_v[j] * g.len_v[j] * g.dy[j] * (self.v[q] + self.v[e]);
                }
                let a = 0.25 * fv / au - p.reduced_gravity * (self.eta[e] - self.eta[q]) / g.dx[j]
                    + 0.5 * (taux[q] + taux[e]) / (RHO * p.depth);
                self.u[q] = (self.u[q] + dt * a) / (1.0 + dt * p.friction);
            }
        }
    }

    fn update_v(&mut self, g: &CGrid, p: &LayerParams, tauy: &[f64], dt: f64) {
        let nlon = g.nlon;
        for j in 0..g.nlat - 1 {
            for i in 0..nlon {
                let q = j * nlon + i;
                if !g.open_v[q] {
                    continue;
                }
                let w = (i + nlon - 1) % nlon;
                let (s, sw, nw) = (q + nlon, (j + 1) * nlon + w, j * nlon + w);
                let fu = g.f_v[j] * 0.25 * (self.u[q] + self.u[nw] + self.u[s] + self.u[sw]);
                let a = -fu - p.reduced_gravity * (self.eta[q] - self.eta[s]) / g.dy[j]
                    + 0.5 * (tauy[q] + tauy[s]) / (RHO * p.depth);
                self.v[q] = (self.v[q] + dt * a) / (1.0 + dt * p.friction);
            }
        }
    }

    /// Volume of the thickness anomaly \[m³\] and the sum of its magnitudes.
    pub fn volume(&self, g: &CGrid) -> (f64, f64) {
        let mut s = (0.0, 0.0);
        for (p, e) in self.eta.iter().enumerate() {
            let x = e * g.area[p / g.nlon];
            s = (s.0 + x, s.1 + x.abs());
        }
        s
    }

    /// Energy \[J\]: kinetic ½ρH(u² + v²) and available potential ½ρg′η².
    pub fn energy(&self, g: &CGrid, p: &LayerParams) -> f64 {
        let mut e = 0.0;
        for j in 0..g.nlat {
            for i in 0..g.nlon {
                let q = j * g.nlon + i;
                e += p.reduced_gravity * self.eta[q].powi(2) * g.area[j];
                e += p.depth * self.u[q].powi(2) * g.len_u[j] * g.dx[j];
                if j + 1 < g.nlat {
                    e += p.depth * self.v[q].powi(2) * g.len_v[j] * g.dy[j];
                }
            }
        }
        0.5 * RHO * e
    }
}
