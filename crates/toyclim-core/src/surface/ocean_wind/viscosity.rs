//! Lateral (Laplacian) viscosity of the wind-driven layer in Munk's (1950) form (owner decision on
//! question 35, ruling 3; proposal `docs/p6b-lateral-viscosity-proposal.md`; paper notes
//! `docs/papers/munk1950.md`). Off unless `[surface.ocean] friction = "munk"`.
//!
//!   ∂u/∂t = … + ∇(A D) − k × ∇(A ζ),   D = ∇·u,   ζ = k·∇×u,
//!
//! the vector Laplacian A ∇²u = A (∇D − k × ∇ζ) with A inside the derivatives (the div–curl,
//! "vector-invariant" form). For constant A it is Munk's A ∇²u; Munk's vorticity equation (his
//! eq. 6) follows by taking the curl. **Departure from the proposal, labelled:** the proposal named
//! the stress-divergence form, which also conserves angular momentum; this form only guarantees
//! that the term never creates energy, which is what the tests need, and it is simpler on the C
//! grid with partial cells.
//!
//! **Discretisation (variational).** D lives at the cell centres, ζ at the cell corners (the
//! points between two rows on the meridian of an east face), each as a linear form of the face
//! velocities: D q · sea area = Σ ± open length · u over the four faces of q; ζ c · area c = the
//! circulation Σ ± centre distance · open share · u around the corner c. With
//! Φ = ½ Σ_q A_q (D_q a_q)² / a_q + ½ Σ_c A_c (ζ_c a_c)² / a_c, the tendency of a face velocity is
//! −(∂Φ/∂u_face) / E_face, E_face = open length × centre distance (the weight of that face in the
//! layer's energy, [`super::Layer::energy`]). Then dE/dt = −2 ρ H Φ ≤ 0 exactly, for any coasts
//! and any A ≥ 0, and on a uniform grid the tendency is the usual centred A (∂D/∂x − ∂ζ/∂y).
//!
//! **No slip** (Munk's eq. 7b): at a corner where one of the two faces along a direction is
//! closed and the other open, the closed one takes the ghost value minus the open one, so the
//! tangential velocity vanishes at the coast (ζ = 2u/Δ there). The normal velocity is already 0
//! on closed faces. Ghosts are linear in the velocities, so Φ stays a sum of squares.
//!
//! **A from a numerical rule** ([`munk_viscosity`]): A(φ) = β(φ) (c a cos φ Δλ)³, so that Munk's
//! width (A/β)^{1/3} is `c` grid cells at every latitude; β = 2|Ω| cos φ / a. A latitude-dependent
//! A is a labelled departure from Munk's constant A (the proposal, item 2).
//!
//! **Time step:** explicit (forward), inside the layer's sub-steps; [`Viscosity::rate`] bounds the
//! largest decay rate of the operator (Gershgorin on E^{-1/2} K E^{-1/2}), and the layer takes
//! sub-steps of at most 1 / rate (half the forward-Euler limit 2 / rate).

use super::CGrid;
use crate::grid::GaussianGrid;

/// Munk's A(φ) = β(φ) (c a cos φ Δλ)³ \[m² s⁻¹\] at latitude `lat` \[rad\].
pub fn munk_viscosity(radius: f64, rotation_rate: f64, nlon: usize, cells: f64, lat: f64) -> f64 {
    let beta = 2.0 * rotation_rate.abs() * lat.cos() / radius;
    let dx = radius * lat.cos() * std::f64::consts::TAU / nlon as f64;
    beta * (cells * dx).powi(3)
}

/// The viscous operator of a C grid: linear forms (stencils) of the face velocities, each with
/// its weight A / area. Faces are numbered u (east faces, 0..nlat·nlon), then v (south faces).
#[derive(Debug, Clone)]
pub struct Viscosity {
    weight: Vec<f64>,
    start: Vec<usize>,
    face: Vec<usize>,
    coef: Vec<f64>,
    energy: Vec<f64>,
    nu: usize,
    /// Upper bound of the operator's largest decay rate \[s⁻¹\].
    pub rate: f64,
}

impl Viscosity {
    /// The operator for viscosities `a_rows` at the cell centres (per row) and `a_edges` at the
    /// corners (per row edge between rows j and j + 1, length nlat − 1) \[m² s⁻¹\].
    pub fn new(g: &CGrid, a_rows: &[f64], a_edges: &[f64]) -> Self {
        Self::with_coasts(g, a_rows, a_edges, true)
    }

    /// [`Self::new`], with no slip along zonal coasts only if `zonal_no_slip` (free slip there
    /// otherwise; meridional coasts always no slip). A diagnostic: Munk's separable solution
    /// holds no slip only at the eastern and western walls.
    pub fn with_coasts(g: &CGrid, a_rows: &[f64], a_edges: &[f64], zonal_no_slip: bool) -> Self {
        let (nlat, nlon) = (g.nlat, g.nlon);
        assert_eq!(a_rows.len(), nlat);
        assert_eq!(a_edges.len(), nlat - 1);
        let nu = nlat * nlon;
        let mut energy = vec![0.0; nu + g.open_v.len()];
        for q in 0..nu {
            energy[q] = g.width_u(q) * g.dist_u(q / nlon);
        }
        for q in 0..g.open_v.len() {
            energy[nu + q] = g.width_v(q) * g.dist_v(q / nlon);
        }
        let mut v = Viscosity {
            weight: Vec::new(),
            start: vec![0],
            face: Vec::new(),
            coef: Vec::new(),
            energy,
            nu,
            rate: 0.0,
        };
        // divergence at the cell centres
        for j in 0..nlat {
            for i in 0..nlon {
                let q = j * nlon + i;
                if g.ocean[q] <= 0.0 || a_rows[j] <= 0.0 {
                    continue;
                }
                let west = j * nlon + (i + nlon - 1) % nlon;
                let mut e = vec![(q, g.width_u(q)), (west, -g.width_u(west))];
                if j + 1 < nlat {
                    e.push((nu + q, -g.width_v(q)));
                }
                if j > 0 {
                    e.push((nu + q - nlon, g.width_v(q - nlon)));
                }
                v.push(a_rows[j] / g.sea_area(q), &e);
            }
        }
        // vorticity at the corners, with the no-slip ghosts
        for j in 0..nlat - 1 {
            if a_edges[j] <= 0.0 {
                continue;
            }
            let (dxn, dxs, dy) = (g.dist_u(j), g.dist_u(j + 1), g.dist_v(j));
            let area = g.len_v[j] * dy;
            for i in 0..nlon {
                let (un, us) = (j * nlon + i, (j + 1) * nlon + i);
                let (vw, ve) = (j * nlon + i, j * nlon + (i + 1) % nlon);
                let (wn, ws) = (g.open_u[un], g.open_u[us]);
                let (ww, we) = (g.open_v[vw], g.open_v[ve]);
                if wn + ws + ww + we <= 0.0 {
                    continue;
                }
                if !zonal_no_slip && ((wn <= 0.0) != (ws <= 0.0)) {
                    continue; // free slip at a zonal coast: ζ = 0 there
                }
                // circulation, counter-clockwise: +v_e dy − u_n dx_n − v_w dy + u_s dx_s
                let (mut cn, mut cs) = (-dxn * wn, dxs * ws);
                let (mut cw, mut ce) = (-dy * ww, dy * we);
                if wn <= 0.0 && ws > 0.0 {
                    cs += dxn * ws; // ghost u_n = −u_s
                }
                if ws <= 0.0 && wn > 0.0 {
                    cn -= dxs * wn; // ghost u_s = −u_n
                }
                if ww <= 0.0 && we > 0.0 {
                    ce += dy * we; // ghost v_w = −v_e
                }
                if we <= 0.0 && ww > 0.0 {
                    cw -= dy * ww; // ghost v_e = −v_w
                }
                let e = [(un, cn), (us, cs), (nu + vw, cw), (nu + ve, ce)];
                v.push(a_edges[j] / area, &e);
            }
        }
        // Gershgorin bound of E^{-1/2} K E^{-1/2}, K = Σ_s w_s g_s g_sᵀ
        let mut row = vec![0.0f64; v.energy.len()];
        for s in 0..v.weight.len() {
            let r = v.start[s]..v.start[s + 1];
            let t: f64 = r
                .clone()
                .map(|k| v.coef[k].abs() / v.energy[v.face[k]].sqrt())
                .sum();
            for k in r {
                row[v.face[k]] += v.weight[s] * v.coef[k].abs() / v.energy[v.face[k]].sqrt() * t;
            }
        }
        v.rate = row.iter().fold(0.0f64, |m, x| m.max(*x));
        v
    }

    /// The operator with Munk's A(φ) for a width of `cells` grid cells ([`munk_viscosity`]).
    pub fn munk(
        g: &CGrid,
        grid: &GaussianGrid,
        radius: f64,
        rotation_rate: f64,
        cells: f64,
    ) -> Self {
        let a = |lat: f64| munk_viscosity(radius, rotation_rate, g.nlon, cells, lat);
        let rows: Vec<f64> = grid.lat.iter().map(|&p| a(p)).collect();
        let mu = super::row_edges(grid);
        let edges: Vec<f64> = (1..g.nlat).map(|j| a(mu[j].asin())).collect();
        Self::new(g, &rows, &edges)
    }

    /// Add a stencil, keeping only the entries on open faces (the others have no velocity).
    fn push(&mut self, weight: f64, entries: &[(usize, f64)]) {
        let n = self.face.len();
        for &(f, c) in entries {
            if c != 0.0 && self.energy[f] > 0.0 {
                self.face.push(f);
                self.coef.push(c);
            }
        }
        if self.face.len() > n {
            self.weight.push(weight);
            self.start.push(self.face.len());
        }
    }

    /// Tendencies of u (east faces) and v (south faces) \[m s⁻²\], written into `tu`, `tv`.
    pub fn tendency(&self, u: &[f64], v: &[f64], tu: &mut [f64], tv: &mut [f64]) {
        tu.iter_mut().for_each(|x| *x = 0.0);
        tv.iter_mut().for_each(|x| *x = 0.0);
        let nu = self.nu;
        let vel = |f: usize| if f < nu { u[f] } else { v[f - nu] };
        for s in 0..self.weight.len() {
            let r = self.start[s]..self.start[s + 1];
            let sum: f64 = r.clone().map(|k| self.coef[k] * vel(self.face[k])).sum();
            let w = self.weight[s] * sum;
            for k in r {
                let f = self.face[k];
                let t = -w * self.coef[k] / self.energy[f];
                if f < nu {
                    tu[f] += t;
                } else {
                    tv[f - nu] += t;
                }
            }
        }
    }

    /// 2Φ = Σ_s w_s (g_s · u)² ≥ 0: the viscous term changes the layer's energy
    /// ([`super::Layer::energy`]) at the rate −ρ H 2Φ \[W / (ρ H) = m⁴ s⁻³\].
    pub fn dissipation(&self, u: &[f64], v: &[f64]) -> f64 {
        let nu = self.nu;
        let vel = |f: usize| if f < nu { u[f] } else { v[f - nu] };
        (0..self.weight.len())
            .map(|s| {
                let sum: f64 = (self.start[s]..self.start[s + 1])
                    .map(|k| self.coef[k] * vel(self.face[k]))
                    .sum();
                self.weight[s] * sum * sum
            })
            .sum()
    }
}
