//! Reduced-gravity upper ocean layer (SPEC.md §9.4.8, P6b): a linear 1.5-layer shallow-water
//! model of the wind-driven gyres on the ocean cells of the Gaussian grid.
//!
//!   ∂u/∂t − f v = −g′ ∂η/∂x + τ_x/(ρH) − r u [+ A ∇²u]
//!   ∂v/∂t + f u = −g′ ∂η/∂y + τ_y/(ρH) − r v [+ A ∇²v]
//!   ∂η/∂t + H ∇·(u, v) = 0
//!
//! The coupling to the mixed layer and the thermocline water is in [`super::ocean_heat`]
//! (design: `docs/p6b-coupling.md`).
//!
//! - **Grid:** Arakawa C. η sits at the cell centres, u on the eastern face of a cell, v on its
//!   southern face. A face is open if both its cells are ocean; u and v are exactly zero on
//!   closed faces, so nothing crosses a coast. The poles have no face.
//! - **Partial cells** ([`CGrid::partial`]): a cell holds its sea fraction of the area, a face is
//!   open over the share w of its length, at most the fraction of either cell. The weights enter
//!   the divergence, the energy product and the Coriolis averages alike, so the statements below
//!   hold with them. Weights 1 and 0 give the plain mask.
//! - **Conservation:** η changes by the difference of face transports, each of which enters one
//!   cell and leaves its neighbour. The pressure gradient is the adjoint of the divergence and
//!   the Coriolis averages are antisymmetric under the discrete energy product, so neither
//!   creates energy by its space discretisation.
//! - **Time step:** forward-backward for gravity (η first, then u and v with the new η), the
//!   Coriolis term alternating (u then v, then v then u), friction implicit. Each term alone is
//!   stable for ω_max Δt < 2 ([`CGrid::gravity_limit`]; on a uniform grid
//!   c Δt √(1/Δx² + 1/Δy²) < 1, c = √(g′H) ≈ 3.5 m s⁻¹) and f Δt < 2; [`Layer::step`]
//!   sub-cycles with a margin for the two together. This replaces the implicit gravity solve
//!   SPEC.md mentions: c is so small that no elliptic solve is needed.
//! - **Lateral viscosity** (bracketed terms): only with `friction = "munk"` ([`viscosity`],
//!   question 35); explicit, its tendency taken at the start of each velocity update.
//! - Serial, in a fixed order: deterministic.

use crate::grid::GaussianGrid;

pub mod viscosity;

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
    /// Coriolis parameter at the cell centres, per row \[s⁻¹\].
    pub f_c: Vec<f64>,
    /// Open share of the length of the east and south faces (0 = closed).
    pub open_u: Vec<f64>,
    pub open_v: Vec<f64>,
    /// Sea fraction of the cells.
    pub ocean: Vec<f64>,
    /// Lateral viscosity (Munk), absent with `friction = "stommel"` ([`viscosity`]).
    pub viscosity: Option<viscosity::Viscosity>,
}

impl CGrid {
    /// The C grid of a Gaussian grid with the given ocean cells.
    pub fn new(g: &GaussianGrid, radius: f64, rotation_rate: f64, ocean: &[bool]) -> Self {
        let frac: Vec<f64> = ocean.iter().map(|&o| f64::from(o)).collect();
        let n = frac.len();
        Self::partial(
            g,
            radius,
            rotation_rate,
            &frac,
            &vec![1.0; n],
            &vec![1.0; n - g.nlon],
        )
    }

    /// The C grid with the sea fraction `ocean` of the cells and the open shares `open_u` (east
    /// faces) and `open_v` (south faces), each limited to the fractions of its two cells.
    pub fn partial(
        g: &GaussianGrid,
        radius: f64,
        rotation_rate: f64,
        ocean: &[f64],
        open_u: &[f64],
        open_v: &[f64],
    ) -> Self {
        let (nlat, nlon) = (g.nlat, g.nlon);
        assert_eq!(ocean.len(), nlat * nlon);
        assert_eq!(open_u.len(), nlat * nlon);
        assert_eq!(open_v.len(), (nlat - 1) * nlon);
        let dl = std::f64::consts::TAU / nlon as f64;
        let mu = row_edges(g);
        let edge: Vec<f64> = mu.iter().map(|m| m.asin()).collect();
        let open_u = (0..nlat * nlon)
            .map(|p| {
                let (j, i) = (p / nlon, p % nlon);
                open_u[p]
                    .min(ocean[p])
                    .min(ocean[j * nlon + (i + 1) % nlon])
            })
            .collect();
        let open_v = (0..(nlat - 1) * nlon)
            .map(|p| open_v[p].min(ocean[p]).min(ocean[p + nlon]))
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
            f_c: g
                .lat
                .iter()
                .map(|p| 2.0 * rotation_rate * p.sin())
                .collect(),
            open_u,
            open_v,
            ocean: ocean.to_vec(),
            viscosity: None,
        }
    }

    /// This grid with Munk's lateral viscosity for a width of `cells` cells
    /// ([`viscosity::Viscosity::munk`]).
    pub fn with_munk(
        mut self,
        g: &GaussianGrid,
        radius: f64,
        rotation_rate: f64,
        cells: f64,
    ) -> Self {
        self.viscosity = Some(viscosity::Viscosity::munk(
            &self,
            g,
            radius,
            rotation_rate,
            cells,
        ));
        self
    }

    /// Open length of the east and of the south face of cell `q` \[m\].
    pub fn width_u(&self, q: usize) -> f64 {
        self.open_u[q] * self.len_u[q / self.nlon]
    }
    pub fn width_v(&self, q: usize) -> f64 {
        self.open_v[q] * self.len_v[q / self.nlon]
    }

    /// Full length of the east faces of row `j` \[m\].
    pub fn full_len_u(&self, j: usize) -> f64 {
        self.len_u[j]
    }

    /// Distance between the cell centres across the east and the south faces of row `j` \[m\].
    pub fn dist_u(&self, j: usize) -> f64 {
        self.dx[j]
    }
    pub fn dist_v(&self, j: usize) -> f64 {
        self.dy[j]
    }

    /// Sea area of cell `q` \[m²\].
    pub fn sea_area(&self, q: usize) -> f64 {
        self.ocean[q] * self.area[q / self.nlon]
    }

    /// Cells on the two sides of the east face of `q`: (`q`, eastern neighbour).
    pub fn east(&self, q: usize) -> usize {
        let j = q / self.nlon;
        j * self.nlon + (q % self.nlon + 1) % self.nlon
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
                if self.ocean[q] <= 0.0 {
                    continue;
                }
                let west = j * nlon + (i + nlon - 1) % nlon;
                let x = self.open_u[q] + self.open_u[west];
                let mut s = x * self.len_u[j] / self.dx[j];
                if j > 0 {
                    s += self.width_v(q - nlon) / self.dy[j - 1];
                }
                if j + 1 < nlat {
                    s += self.width_v(q) / self.dy[j];
                }
                k2 = k2.max(s / self.sea_area(q));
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

/// [`stommel_friction`], but at least `floor`: the Stommel width vanishes with Ω, and without
/// friction a slow rotator has no steady state (docs/p6b-coupling.md).
pub fn friction(radius: f64, rotation_rate: f64, nlon: usize, cells: f64, floor: f64) -> f64 {
    stommel_friction(radius, rotation_rate, nlon, cells).max(floor)
}

/// Mean volume transports of a step through the faces \[m³ s⁻¹\].
#[derive(Debug, Clone)]
pub struct Transport {
    /// Eastward through the east face of cell q.
    pub east: Vec<f64>,
    /// Southward through the south face of cell q (rows 0..nlat − 1).
    pub south: Vec<f64>,
    /// Largest number of cells whose outflow was limited in a sub-step.
    pub limited: usize,
    /// Sub-steps taken.
    pub substeps: usize,
}

/// Net outflow of cell `q` \[m³ s⁻¹\] for face transports `east` and `south`.
pub fn divergence(g: &CGrid, east: &[f64], south: &[f64], q: usize) -> f64 {
    let (n, i) = (g.nlon, q % g.nlon);
    let mut d = east[q] - east[q - i + (i + n - 1) % n];
    if q >= n {
        d -= south[q - n];
    }
    if q < south.len() {
        d += south[q];
    }
    d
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
        self.step_transport(g, p, taux, tauy, dt, f64::NEG_INFINITY);
    }

    /// [`Self::step`] that returns the mean volume transports over `dt` and keeps η above
    /// `eta_min`: a cell whose outflow would take η below it passes only the share that does not.
    /// η changes by exactly the divergence of the returned transports.
    pub fn step_transport(
        &mut self,
        g: &CGrid,
        p: &LayerParams,
        taux: &[f64],
        tauy: &[f64],
        dt: f64,
        eta_min: f64,
    ) -> Transport {
        let fmax = g.f_v.iter().fold(0.0f64, |m, f| m.max(f.abs()));
        let mut lim = (0.5 * g.gravity_limit(p)).min(0.5 / fmax.max(1e-30));
        if let Some(v) = &g.viscosity {
            lim = lim.min(1.0 / v.rate.max(1e-30));
        }
        let n = (dt / lim).ceil().max(1.0) as usize;
        let mut mean = Transport {
            east: vec![0.0; self.u.len()],
            south: vec![0.0; self.v.len()],
            limited: 0,
            substeps: n,
        };
        for _ in 0..n {
            self.substep(g, p, (taux, tauy), dt / n as f64, eta_min, &mut mean);
        }
        for x in mean.east.iter_mut().chain(mean.south.iter_mut()) {
            *x /= n as f64;
        }
        mean
    }

    fn substep(
        &mut self,
        g: &CGrid,
        p: &LayerParams,
        (taux, tauy): (&[f64], &[f64]),
        dt: f64,
        eta_min: f64,
        sum: &mut Transport,
    ) {
        let nlon = g.nlon;
        let (nc, nv) = (self.eta.len(), self.v.len());
        let mut east: Vec<f64> = (0..nc)
            .map(|q| p.depth * g.width_u(q) * self.u[q])
            .collect();
        // positive southward here (from q to q + nlon); v is northward
        let mut south: Vec<f64> = (0..nv)
            .map(|q| -p.depth * g.width_v(q) * self.v[q])
            .collect();
        let mut out = vec![0.0f64; nc];
        for q in 0..nc {
            out[if east[q] >= 0.0 { q } else { g.east(q) }] += east[q].abs();
        }
        for q in 0..nv {
            out[if south[q] >= 0.0 { q } else { q + nlon }] += south[q].abs();
        }
        let mut limited = 0;
        for (q, o) in out.iter_mut().enumerate() {
            let room = (self.eta[q] - eta_min).max(0.0) * g.sea_area(q) / dt;
            *o = if *o > room {
                limited += 1;
                room / *o
            } else {
                1.0
            };
        }
        if limited > 0 {
            for q in 0..nc {
                east[q] *= out[if east[q] >= 0.0 { q } else { g.east(q) }];
            }
            for q in 0..nv {
                south[q] *= out[if south[q] >= 0.0 { q } else { q + nlon }];
            }
            sum.limited = sum.limited.max(limited);
        }
        for q in 0..nc {
            if g.ocean[q] > 0.0 {
                self.eta[q] -= dt * divergence(g, &east, &south, q) / g.sea_area(q);
            }
        }
        for (s, x) in sum.east.iter_mut().zip(&east) {
            *s += x;
        }
        for (s, x) in sum.south.iter_mut().zip(&south) {
            *s += x;
        }
        // the viscous tendency of the velocities at the start of the velocity update (forward)
        let visc = g.viscosity.as_ref().map(|v| {
            let (mut tu, mut tv) = (vec![0.0; self.u.len()], vec![0.0; self.v.len()]);
            v.tendency(&self.u, &self.v, &mut tu, &mut tv);
            (tu, tv)
        });
        let (vu, vv) = match &visc {
            Some((tu, tv)) => (Some(tu.as_slice()), Some(tv.as_slice())),
            None => (None, None),
        };
        if self.odd {
            self.update_v(g, p, tauy, vv, dt);
            self.update_u(g, p, taux, vu, dt);
        } else {
            self.update_u(g, p, taux, vu, dt);
            self.update_v(g, p, tauy, vv, dt);
        }
        self.odd = !self.odd;
    }

    /// Parity of the Coriolis order (part of the state).
    pub fn parity(&self) -> bool {
        self.odd
    }
    pub fn set_parity(&mut self, odd: bool) {
        self.odd = odd;
    }

    fn update_u(
        &mut self,
        g: &CGrid,
        p: &LayerParams,
        taux: &[f64],
        visc: Option<&[f64]>,
        dt: f64,
    ) {
        let (nlat, nlon) = (g.nlat, g.nlon);
        for j in 0..nlat {
            let au = g.len_u[j] * g.dx[j];
            for i in 0..nlon {
                let q = j * nlon + i;
                if g.open_u[q] <= 0.0 {
                    continue;
                }
                let e = j * nlon + (i + 1) % nlon;
                // f v averaged over the four v faces with the weights that make the Coriolis
                // force do no work: ¼ f w_v A_v / A_u (w the open shares; w_u A_u weights u)
                let mut fv = 0.0;
                if j > 0 {
                    let k = j - 1;
                    fv += g.f_v[k]
                        * g.len_v[k]
                        * g.dy[k]
                        * (g.open_v[q - nlon] * self.v[q - nlon]
                            + g.open_v[e - nlon] * self.v[e - nlon]);
                }
                if j + 1 < nlat {
                    fv += g.f_v[j]
                        * g.len_v[j]
                        * g.dy[j]
                        * (g.open_v[q] * self.v[q] + g.open_v[e] * self.v[e]);
                }
                let mut a = 0.25 * fv / au
                    - p.reduced_gravity * (self.eta[e] - self.eta[q]) / g.dx[j]
                    + 0.5 * (taux[q] + taux[e]) / (RHO * p.depth);
                if let Some(t) = visc {
                    a += t[q];
                }
                self.u[q] = (self.u[q] + dt * a) / (1.0 + dt * p.friction);
            }
        }
    }

    fn update_v(
        &mut self,
        g: &CGrid,
        p: &LayerParams,
        tauy: &[f64],
        visc: Option<&[f64]>,
        dt: f64,
    ) {
        let nlon = g.nlon;
        for j in 0..g.nlat - 1 {
            for i in 0..nlon {
                let q = j * nlon + i;
                if g.open_v[q] <= 0.0 {
                    continue;
                }
                let w = (i + nlon - 1) % nlon;
                let (s, sw, nw) = (q + nlon, (j + 1) * nlon + w, j * nlon + w);
                let wu = |k: usize| g.open_u[k] * self.u[k];
                let fu = g.f_v[j] * 0.25 * (wu(q) + wu(nw) + wu(s) + wu(sw));
                let mut a = -fu - p.reduced_gravity * (self.eta[q] - self.eta[s]) / g.dy[j]
                    + 0.5 * (tauy[q] + tauy[s]) / (RHO * p.depth);
                if let Some(t) = visc {
                    a += t[q];
                }
                self.v[q] = (self.v[q] + dt * a) / (1.0 + dt * p.friction);
            }
        }
    }

    /// Volume of the thickness anomaly \[m³\] and the sum of its magnitudes.
    pub fn volume(&self, g: &CGrid) -> (f64, f64) {
        let mut s = (0.0, 0.0);
        for (p, e) in self.eta.iter().enumerate() {
            let x = e * g.sea_area(p);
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
                e += p.reduced_gravity * self.eta[q].powi(2) * g.sea_area(q);
                e += p.depth * self.u[q].powi(2) * g.width_u(q) * g.dx[j];
                if j + 1 < g.nlat {
                    e += p.depth * self.v[q].powi(2) * g.width_v(q) * g.dy[j];
                }
            }
        }
        0.5 * RHO * e
    }
}
