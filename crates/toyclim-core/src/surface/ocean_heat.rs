//! Wind-driven ocean (P6b, SPEC.md §9.4.8 `model = "wind_driven"`): heat of the mixed layer and
//! of the thermocline water, moved by the Ekman flow and the reduced-gravity layer
//! ([`super::ocean_wind`]). Design and sources: `docs/p6b-coupling.md`.
//!
//! - **Boxes:** T_s over the fixed depth H_s; T_d over H_d + η, H_d = H − H_s. The moving base
//!   makes heat and volume budgets exact while the layer adjusts.
//! - **Transports** through a face, with U the transport of the layer (which contains the
//!   wind-driven part, its momentum equation having the stress) and M the Ekman mass flux of
//!   Codron (2012, eq. 3): q_s = (H_s/H) U + (H_d/H) M/ρ, q_d = U − q_s. Two sublayers with the
//!   stress in the upper one and the drag ε on their velocity difference give this split; it is
//!   the structure of the Zebiak & Cane (1987) ocean as described by Cane.
//! - **Vertical:** W = ∇·q_s, upstream (Codron 2012 §2.3, eq. 7); mixing ρc κ (T_s − T_d)/(H/2);
//!   convective adjustment to the volume mean where T_d > T_s (§2.3).
//! - **Horizontal:** first-order upwind for each flow; diffusion D in both boxes.
//! - **Sub-steps:** so many that no box loses more than half its volume in one, counting the
//!   outflow and all conductances. Each new temperature is then a weighted mean of old ones, so
//!   none leaves the range of the old ones, on any planet and grid.
//! - The change of T_s is returned as a heating, which enters the mixed layer the way the
//!   q-flux does; T_d and the layer are advanced here. The two use the same numbers, so the
//!   heat of both boxes changes only by the surface flux.
//!
//! Serial in a fixed order: deterministic.

use super::ocean_transport::{ekman_mass, C_WATER};
use super::ocean_wind::{divergence, CGrid, Layer, LayerParams, RHO};

/// A run stops when one step needs more heat sub-steps than this.
pub const MAX_SUBSTEPS: usize = 200;

/// Constants of the coupling.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Params {
    pub layer: LayerParams,
    /// Mixed-layer depth H_s \[m\].
    pub mixed_depth: f64,
    /// Horizontal diffusivity D of both boxes \[m² s⁻¹\].
    pub diffusivity: f64,
    /// Vertical diffusivity κ \[m² s⁻¹\].
    pub kappa: f64,
    /// Drag ε of the Ekman flow \[s⁻¹\].
    pub epsilon: f64,
}

/// Largest values since the model was built, for the run-health record (not part of the state).
#[derive(Debug, Clone, Default, serde::Serialize)]
pub struct OceanHealth {
    /// Friction r \[s⁻¹\].
    pub friction: f64,
    /// Largest share of a box's volume that left it in one atmosphere step.
    pub max_exchange: f64,
    /// Largest sub-step counts of the heat and of the layer.
    pub max_heat_substeps: usize,
    pub max_layer_substeps: usize,
    /// Largest number of cells with limited outflow (thin layer) in a step.
    pub max_limited_cells: usize,
    /// Largest |η| \[m\].
    pub max_eta: f64,
}

/// The ocean below the mixed layer, and the flow.
#[derive(Debug, Clone)]
pub struct WindOcean {
    pub grid: CGrid,
    pub params: Params,
    pub layer: Layer,
    /// Thermocline temperature T_d \[K\] (every cell; meaningless without sea).
    pub t_deep: Vec<f64>,
    /// Volume transports of the last step \[m³ s⁻¹\]: the layer's total, and the mixed layer's
    /// (east faces, south faces positive southward), and the upwelling W.
    pub total: (Vec<f64>, Vec<f64>),
    pub mixed: (Vec<f64>, Vec<f64>),
    pub upwelling: Vec<f64>,
    /// Cells limited in the last step.
    pub limited: usize,
    pub health: OceanHealth,
    failure: Option<String>,
}

impl WindOcean {
    /// At rest with the thermocline temperature `t_deep`.
    pub fn new(grid: CGrid, params: Params, t_deep: Vec<f64>) -> Self {
        let (nc, nv) = (grid.ocean.len(), (grid.nlat - 1) * grid.nlon);
        assert_eq!(t_deep.len(), nc);
        assert!(params.mixed_depth > 0.0 && params.layer.depth > 2.0 * params.mixed_depth);
        WindOcean {
            layer: Layer::at_rest(&grid),
            t_deep,
            total: (vec![0.0; nc], vec![0.0; nv]),
            mixed: (vec![0.0; nc], vec![0.0; nv]),
            upwelling: vec![0.0; nc],
            limited: 0,
            health: OceanHealth {
                friction: params.layer.friction,
                ..Default::default()
            },
            failure: None,
            grid,
            params,
        }
    }

    /// Thickness of the thermocline box of cell `q` \[m\].
    pub fn deep_thickness(&self, q: usize) -> f64 {
        self.params.layer.depth - self.params.mixed_depth + self.layer.eta[q]
    }

    /// Heat of the thermocline box per sea area \[J m⁻²\].
    pub fn deep_heat(&self, q: usize) -> f64 {
        RHO * C_WATER * self.deep_thickness(q) * self.t_deep[q]
    }

    pub fn failure(&self) -> Option<String> {
        self.failure.clone()
    }

    /// Advance the flow and T_d by `dt` \[s\] under the stress on the water \[N m⁻²\]. Returns
    /// through `flow` and `diffusion` the heating of the mixed layer per sea area \[W m⁻²\]
    /// (everything else, horizontal diffusion); `t_s` itself is not changed.
    pub fn advance(
        &mut self,
        t_s: &[f64],
        (taux, tauy): (&[f64], &[f64]),
        dt: f64,
        flow: &mut [f64],
        diffusion: &mut [f64],
    ) {
        let p = self.params;
        let nc = t_s.len();
        let (h, hs) = (p.layer.depth, p.mixed_depth);
        let hd = h - hs;
        let deep_volume = |s: &Self| -> Vec<f64> {
            (0..nc)
                .map(|q| s.grid.sea_area(q) * s.deep_thickness(q))
                .collect()
        };
        let v0 = deep_volume(self);
        let tr = self
            .layer
            .step_transport(&self.grid, &p.layer, taux, tauy, dt, hs - hd);
        let v1 = deep_volume(self);
        self.mixed = self.mixed_transport(&tr.east, &tr.south, taux, tauy);
        let g = &self.grid;
        let sub =
            |a: &[f64], b: &[f64]| -> Vec<f64> { a.iter().zip(b).map(|(x, y)| x - y).collect() };
        let deep = (sub(&tr.east, &self.mixed.0), sub(&tr.south, &self.mixed.1));
        for q in 0..nc {
            self.upwelling[q] = divergence(g, &self.mixed.0, &self.mixed.1, q);
        }

        // faces as (from, to, q_s, q_d, diffusive conductance per depth) and the volume each box
        // exchanges per second
        let mut faces: Vec<Face> = Vec::with_capacity(2 * nc);
        for q in 0..nc {
            if g.open_u[q] > 0.0 {
                let k = p.diffusivity * g.width_u(q) / g.dist_u(q / g.nlon);
                faces.push(Face::new(q, g.east(q), self.mixed.0[q], deep.0[q], k));
            }
        }
        for q in 0..nc - g.nlon {
            if g.open_v[q] > 0.0 {
                let k = p.diffusivity * g.width_v(q) / g.dist_v(q / g.nlon);
                faces.push(Face::new(q, q + g.nlon, self.mixed.1[q], deep.1[q], k));
            }
        }
        let mix = p.kappa / (0.5 * h);
        let mut loss: Vec<[f64; 2]> = (0..nc)
            .map(|q| {
                let (w, m) = (self.upwelling[q], mix * g.sea_area(q));
                [m + (-w).max(0.0), m + w.max(0.0)]
            })
            .collect();
        for f in &faces {
            for (b, (flux, depth)) in [(f.qs, hs), (f.qd, hd)].into_iter().enumerate() {
                loss[f.a][b] += flux.max(0.0) + f.k * depth;
                loss[f.b][b] += (-flux).max(0.0) + f.k * depth;
            }
        }
        let mut share = 0.0f64;
        for q in (0..nc).filter(|&q| g.ocean[q] > 0.0) {
            share = share
                .max(dt * loss[q][0] / (hs * g.sea_area(q)))
                .max(dt * loss[q][1] / v0[q].min(v1[q]));
        }
        let n = (2.0 * share).ceil().max(1.0);
        if !share.is_finite() || n > MAX_SUBSTEPS as f64 {
            self.failure = Some(format!(
                "ocean: a box would exchange {share:.1} times its volume in one step"
            ));
            return;
        }
        let n = n as usize;

        // temperatures relative to the freezing-point scale, to keep rounding small
        const REF: f64 = 273.15;
        let mut ts: Vec<f64> = t_s.iter().map(|t| t - REF).collect();
        let mut td: Vec<f64> = self.t_deep.iter().map(|t| t - REF).collect();
        let mut diffused = vec![0.0f64; nc];
        let d = dt / n as f64;
        for m in 0..n {
            let mut gain = vec![[0.0f64; 2]; nc];
            for f in &faces {
                let (a, b) = (f.a, f.b);
                let dif = f.k * hs * (ts[a] - ts[b]);
                diffused[a] -= dif * d;
                diffused[b] += dif * d;
                let s = f.qs * if f.qs >= 0.0 { ts[a] } else { ts[b] } + dif;
                let e = f.qd * if f.qd >= 0.0 { td[a] } else { td[b] } + f.k * hd * (td[a] - td[b]);
                gain[a][0] -= s;
                gain[b][0] += s;
                gain[a][1] -= e;
                gain[b][1] += e;
            }
            let at = |k: usize, q: usize| v0[q] + (v1[q] - v0[q]) * k as f64 / n as f64;
            for q in 0..nc {
                let area = g.sea_area(q);
                if area <= 0.0 {
                    continue;
                }
                let w = self.upwelling[q];
                let up = w * if w >= 0.0 { td[q] } else { ts[q] } - mix * area * (ts[q] - td[q]);
                ts[q] += d * (gain[q][0] + up) / (hs * area);
                td[q] = (at(m, q) * td[q] + d * (gain[q][1] - up)) / at(m + 1, q);
            }
        }
        let c = RHO * C_WATER;
        for q in 0..nc {
            let area = g.sea_area(q);
            if area <= 0.0 {
                flow[q] = 0.0;
                diffusion[q] = 0.0;
                continue;
            }
            if td[q] > ts[q] {
                let vs = hs * area;
                let t = (vs * ts[q] + v1[q] * td[q]) / (vs + v1[q]);
                ts[q] = t;
                td[q] = t;
            }
            let total = c * hs * (ts[q] + REF - t_s[q]) / dt;
            diffusion[q] = c * diffused[q] / (area * dt);
            flow[q] = total - diffusion[q];
            self.t_deep[q] = td[q] + REF;
        }
        self.total = (tr.east, tr.south);
        self.limited = tr.limited;
        let r = &mut self.health;
        r.max_exchange = r.max_exchange.max(share);
        r.max_heat_substeps = r.max_heat_substeps.max(n);
        r.max_layer_substeps = r.max_layer_substeps.max(tr.substeps);
        r.max_limited_cells = r.max_limited_cells.max(tr.limited);
        r.max_eta = self.layer.eta.iter().fold(r.max_eta, |m, e| m.max(e.abs()));
    }

    /// q_s through the faces: the mixed layer's share of the layer transport plus (H_d/H) M/ρ,
    /// M the mean of the two cells' Ekman fluxes.
    fn mixed_transport(
        &self,
        east: &[f64],
        south: &[f64],
        taux: &[f64],
        tauy: &[f64],
    ) -> (Vec<f64>, Vec<f64>) {
        let (g, p) = (&self.grid, &self.params);
        let a = p.mixed_depth / p.layer.depth;
        let m: Vec<(f64, f64)> = (0..taux.len())
            .map(|q| {
                let (x, y) = ekman_mass(taux[q], tauy[q], g.f_c[q / g.nlon], p.epsilon);
                ((1.0 - a) * x / RHO, (1.0 - a) * y / RHO)
            })
            .collect();
        let e = (0..east.len())
            .map(|q| a * east[q] + g.width_u(q) * 0.5 * (m[q].0 + m[g.east(q)].0))
            .collect();
        let s = (0..south.len())
            .map(|q| a * south[q] - g.width_v(q) * 0.5 * (m[q].1 + m[q + g.nlon].1))
            .collect();
        (e, s)
    }

    /// Velocity (eastward, northward) at the centre of cell `q` \[m s⁻¹\] of the transports
    /// `f` (east faces, south faces) over the depth `h`: mean of the cell's two faces.
    pub fn velocity(&self, f: &(Vec<f64>, Vec<f64>), h: f64, q: usize) -> (f64, f64) {
        let (g, n, j) = (&self.grid, self.grid.nlon, q / self.grid.nlon);
        let west = j * n + (q % n + n - 1) % n;
        let u = 0.5 * (f.0[q] + f.0[west]) / (h * g.full_len_u(j));
        let mut v = 0.0;
        if q >= n {
            v -= 0.5 * f.1[q - n] / (h * g.len_v[j - 1]);
        }
        if j + 1 < g.nlat {
            v -= 0.5 * f.1[q] / (h * g.len_v[j]);
        }
        (u, v)
    }

    /// Streamfunction of the layer transport at the cell centres \[Sv\], positive for clockwise
    /// flow north of the zero at the South Pole (so a northern subtropical gyre is a maximum and
    /// an eastward circumpolar current lowers everything north of it): minus the eastward
    /// transport south of the point. Unique only where the flow is non-divergent.
    pub fn streamfunction(&self) -> Vec<f64> {
        let (g, n) = (&self.grid, self.grid.nlon);
        let mut psi = vec![0.0; self.total.0.len()];
        for i in 0..n {
            let w = (i + n - 1) % n;
            let mut below = 0.0;
            for j in (0..g.nlat).rev() {
                let here = 0.5 * (self.total.0[j * n + i] + self.total.0[j * n + w]);
                psi[j * n + i] = -(below + 0.5 * here) * 1e-6;
                below += here;
            }
        }
        psi
    }

    /// The state as arrays, for a restart: T_d, η, u, v, parity.
    pub fn state(&self) -> Vec<(&'static str, Vec<f64>)> {
        vec![
            ("grid_ocean_td", self.t_deep.clone()),
            ("grid_ocean_eta", self.layer.eta.clone()),
            ("grid_ocean_u", self.layer.u.clone()),
            ("grid_ocean_v", self.layer.v.clone()),
            (
                "grid_ocean_parity",
                vec![f64::from(u8::from(self.layer.parity()))],
            ),
        ]
    }

    /// Restore [`Self::state`]; `get` fills an array by name.
    pub fn load_state(
        &mut self,
        mut get: impl FnMut(&str, &mut Vec<f64>) -> Result<(), String>,
    ) -> Result<(), String> {
        get("grid_ocean_td", &mut self.t_deep)?;
        get("grid_ocean_eta", &mut self.layer.eta)?;
        get("grid_ocean_u", &mut self.layer.u)?;
        get("grid_ocean_v", &mut self.layer.v)?;
        let mut x = vec![0.0];
        get("grid_ocean_parity", &mut x)?;
        self.layer.set_parity(x[0] != 0.0);
        Ok(())
    }
}

/// One open face between cells `a` and `b`: transports from a to b \[m³ s⁻¹\] and the
/// diffusive conductance per depth \[m² s⁻¹\].
struct Face {
    a: usize,
    b: usize,
    qs: f64,
    qd: f64,
    k: f64,
}

impl Face {
    fn new(a: usize, b: usize, qs: f64, qd: f64, k: f64) -> Self {
        Face { a, b, qs, qd, k }
    }
}
