//! Horizontal heat transport of the slab ocean (P6a, SPEC.md §9.4.8): Ekman transport after
//! Codron (2012, Clim. Dyn. 38, 379–389; notes and the transcribed constants in
//! `docs/papers/codron2012.md`) and horizontal diffusion of the mixed-layer temperature.
//!
//! - **Ekman mass transport**, eq. (3) of the paper, per unit width \[kg m⁻¹ s⁻¹\]:
//!   M_x = (ε τ_x + f τ_y) / (ε² + f²), M_y = (ε τ_y − f τ_x) / (ε² + f²), with the surface
//!   stress τ on the ocean and the Rayleigh drag ε (paper: 10⁻⁵ s⁻¹), which keeps M finite at
//!   the equator.
//! - **1.5-layer scheme** (§2.2, eqs. 4–6): the Ekman flow carries the mixed-layer temperature
//!   T_s, and an equal and opposite return flow carries T_d = α T_s + (1 − α) T₀ (α = 2/3, T₀ the
//!   freezing point of sea water). The heat flux through an interface is c_w M_n L (T_s − T_d),
//!   with both temperatures upstream (§2.4: "upstream advection scheme"). Upstream is meant per
//!   flow ([`ReturnCell`]): the return flow runs the other way, so its T_d is that of the cell the
//!   surface flow enters, and the flux is c_w M_n L [T_s,from − α T_s,into − (1 − α) T₀]. §2.4
//!   implies it: "the temperature of the advected deep water could become higher than the surface
//!   one in the case of a strong surface temperature gradient", which cannot happen when both
//!   come from one cell. The earlier form (until 2026-12-12) took both from the cell the surface
//!   flow leaves, c_w M_n L (1 − α)(T_s,from − T₀); it stays selectable. A divergent Ekman flux
//!   cools the cell, which stands in for upwelling.
//! - **Diffusion** (§2.4): flux −C_ml D ∂T_s/∂n through each interface, C_ml = ρ c_w H the
//!   mixed-layer heat capacity; D = 25 000 m² s⁻¹ for 50 m in the paper. (Eq. 6 prints
//!   "−D ΔT_s"; read as down-gradient diffusion, see the notes.)
//!
//! **Finite volumes on the Gaussian grid.** Cell (j, i) has the area 2π a² w_j / N_lon (w_j the
//! Gaussian weight), so that the sum of the cell heatings, weighted as
//! [`crate::spectral::Transform::integrate`] weights them, is zero to round-off: every
//! interface flux leaves one cell and enters its neighbour. Row edges lie at
//! μ = 1 − Σ_{k ≤ j} w_k (north to south). An interface between two cells carries the flux
//! times the smaller of their ocean fractions, so nothing crosses a coast (the paper sets the
//! mass flux to zero at ocean–continent boundaries). The heating is per ocean area and enters
//! the mixed layer the way the prescribed q-flux does, under open water and ice alike.
//!
//! The stress is the cell-mean stress of the previous physics step (on open water and on sea
//! ice: the ice is taken to pass the stress on, a choice the paper does not state).

use crate::grid::GaussianGrid;

/// Specific heat of the mixed layer's water \[J kg⁻¹ K⁻¹\], as in
/// [`super::ocean_slab::heat_capacity`].
pub const C_WATER: f64 = 4000.0;

/// The Ekman part of the transport.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Ekman {
    /// No Ekman transport.
    None,
    /// Codron (2012) §2.2: return-flow temperature diagnosed from T_s (eq. 4).
    OnePointFive,
}

/// The cell whose T_d the return flow carries through an interface (`[surface.ocean]`
/// `ekman_return`; owner decision on question 31, 2026-12-12, on the reading of §2.4).
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum ReturnCell {
    /// "source" (default): the cell the return flow comes from, i.e. upstream of the return
    /// flow.
    Source,
    /// "surface": the cell the surface flow comes from (the form used until 2026-12-12).
    Surface,
}

/// Settings of the transport (`[surface.ocean]` keys `diffusivity`, `ekman`, `ekman_epsilon`,
/// `ekman_alpha`, `ekman_return`).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Params {
    /// Horizontal diffusivity D \[m² s⁻¹\].
    pub diffusivity: f64,
    pub ekman: Ekman,
    /// Rayleigh drag ε \[s⁻¹\].
    pub epsilon: f64,
    /// Return-flow coefficient α of eq. (4).
    pub alpha: f64,
    /// Where the return flow takes its temperature.
    pub return_cell: ReturnCell,
}

/// Geometry of the finite volumes (built once from the Gaussian grid).
#[derive(Debug, Clone)]
pub struct OceanGrid {
    pub nlat: usize,
    pub nlon: usize,
    /// Cell area per row \[m²\].
    area: Vec<f64>,
    /// Coriolis parameter per row \[s⁻¹\].
    f: Vec<f64>,
    /// Length of a zonal-flux interface (a meridian segment) per row \[m\], and the distance
    /// between neighbouring centres along the row \[m\].
    len_x: Vec<f64>,
    dx: Vec<f64>,
    /// Length of the meridional-flux interface between rows j and j + 1 (a latitude-circle
    /// segment) \[m\], and the centre distance \[m\]; `nlat − 1` entries.
    len_y: Vec<f64>,
    dy: Vec<f64>,
}

impl OceanGrid {
    pub fn new(g: &GaussianGrid, radius: f64, rotation_rate: f64) -> Self {
        let (nlat, nlon) = (g.nlat, g.nlon);
        let dl = 2.0 * std::f64::consts::PI / nlon as f64;
        // μ at the row edges, north to south: 1, 1 − w_0, …, −1
        let mut mu_edge = vec![1.0f64; nlat + 1];
        for j in 0..nlat {
            mu_edge[j + 1] = mu_edge[j] - g.weights[j];
        }
        mu_edge[nlat] = -1.0;
        let area = (0..nlat)
            .map(|j| radius * radius * dl * g.weights[j])
            .collect();
        let f = g
            .lat
            .iter()
            .map(|&p| 2.0 * rotation_rate * p.sin())
            .collect();
        let len_x = (0..nlat)
            .map(|j| {
                radius
                    * (mu_edge[j].clamp(-1.0, 1.0).asin() - mu_edge[j + 1].clamp(-1.0, 1.0).asin())
            })
            .collect();
        let dx = g.lat.iter().map(|&p| radius * p.cos() * dl).collect();
        let len_y = (1..nlat)
            .map(|j| radius * (1.0 - mu_edge[j] * mu_edge[j]).max(0.0).sqrt() * dl)
            .collect();
        let dy = (0..nlat - 1)
            .map(|j| radius * (g.lat[j] - g.lat[j + 1]))
            .collect();
        OceanGrid {
            nlat,
            nlon,
            area,
            f,
            len_x,
            dx,
            len_y,
            dy,
        }
    }

    /// Coriolis parameter at grid point `p` \[s⁻¹\].
    pub fn coriolis(&self, p: usize) -> f64 {
        self.f[p / self.nlon]
    }

    /// Largest explicit diffusion number D Δt / Δx² over the grid (stable up to 1/4 in 2-D).
    pub fn diffusion_number(&self, d: f64, dt: f64) -> f64 {
        let mn = self
            .dx
            .iter()
            .chain(self.dy.iter())
            .fold(f64::INFINITY, |m, &x| m.min(x));
        d * dt / (mn * mn)
    }
}

/// The transport heating of one step.
pub struct Heating<'a> {
    /// Heating by the Ekman transport and by diffusion, per ocean area \[W m⁻²\].
    pub ekman: &'a mut [f64],
    pub diffusion: &'a mut [f64],
}

/// Ekman mass transport (eq. 3) \[kg m⁻¹ s⁻¹\] from the stress on the ocean \[N m⁻²\].
pub fn ekman_mass(taux: f64, tauy: f64, f: f64, eps: f64) -> (f64, f64) {
    let d = eps * eps + f * f;
    ((eps * taux + f * tauy) / d, (eps * tauy - f * taux) / d)
}

/// Compute the heatings from the mixed-layer temperature `t` \[K\], the stress (`taux`,
/// `tauy`), the ocean fraction `ocean` per cell, the mixed-layer heat capacity `c_ml`
/// \[J m⁻² K⁻¹\] and the freezing point `t0` \[K\]. Deterministic and serial in a fixed order.
#[allow(clippy::too_many_arguments)]
pub fn heating(
    g: &OceanGrid,
    p: &Params,
    t: &[f64],
    taux: &[f64],
    tauy: &[f64],
    ocean: &[f64],
    c_ml: f64,
    t0: f64,
    out: Heating,
) {
    let (nlat, nlon) = (g.nlat, g.nlon);
    // net heat into each cell [W], Ekman and diffusion separately
    let mut ek = vec![0.0f64; nlat * nlon];
    let mut di = vec![0.0f64; nlat * nlon];
    let ekman_on = p.ekman == Ekman::OnePointFive;
    let mass = |q: usize, j: usize| ekman_mass(taux[q], tauy[q], g.f[j], p.epsilon);
    // heat carried by a unit Ekman mass flux from cell `from` into cell `into` (1.5-layer:
    // T_s − T_d, T_d of eq. 4)
    let carried = |from: usize, into: usize| match p.return_cell {
        ReturnCell::Source => {
            C_WATER * ((1.0 - p.alpha) * (t[from] - t0) + p.alpha * (t[from] - t[into]))
        }
        ReturnCell::Surface => C_WATER * (1.0 - p.alpha) * (t[from] - t0),
    };
    // zonal interfaces: between (j, i) and (j, i + 1), periodic
    for j in 0..nlat {
        for i in 0..nlon {
            let a = j * nlon + i;
            let b = j * nlon + (i + 1) % nlon;
            let w = ocean[a].min(ocean[b]);
            if w <= 0.0 {
                continue;
            }
            let l = g.len_x[j] * w;
            if ekman_on {
                let mn = 0.5 * (mass(a, j).0 + mass(b, j).0); // eastward
                let (up, dn) = if mn >= 0.0 { (a, b) } else { (b, a) };
                let fl = mn * l * carried(up, dn);
                ek[a] -= fl;
                ek[b] += fl;
            }
            if p.diffusivity > 0.0 {
                let fl = -c_ml * p.diffusivity * (t[b] - t[a]) / g.dx[j] * l;
                di[a] -= fl;
                di[b] += fl;
            }
        }
    }
    // meridional interfaces: between (j, i) (north) and (j + 1, i) (south)
    for j in 0..nlat - 1 {
        for i in 0..nlon {
            let n = j * nlon + i;
            let s = (j + 1) * nlon + i;
            let w = ocean[n].min(ocean[s]);
            if w <= 0.0 {
                continue;
            }
            let l = g.len_y[j] * w;
            if ekman_on {
                let mn = 0.5 * (mass(n, j).1 + mass(s, j + 1).1); // northward
                let (up, dn) = if mn >= 0.0 { (s, n) } else { (n, s) };
                let fl = mn * l * carried(up, dn);
                ek[s] -= fl;
                ek[n] += fl;
            }
            if p.diffusivity > 0.0 {
                let fl = -c_ml * p.diffusivity * (t[n] - t[s]) / g.dy[j] * l; // northward
                di[s] -= fl;
                di[n] += fl;
            }
        }
    }
    for j in 0..nlat {
        for i in 0..nlon {
            let q = j * nlon + i;
            let oa = ocean[q] * g.area[j];
            let (e, d) = if oa > 0.0 {
                (ek[q] / oa, di[q] / oa)
            } else {
                (0.0, 0.0)
            };
            out.ekman[q] = e;
            out.diffusion[q] = d;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn setup(nlat: usize, nlon: usize) -> (GaussianGrid, OceanGrid) {
        let g = GaussianGrid::new(nlat, nlon);
        let og = OceanGrid::new(&g, 6.371e6, 7.292e-5);
        (g, og)
    }

    /// The paper's settings (ε 1e-5 s⁻¹, α 2/3, D 25 000 m² s⁻¹) with either return flow.
    fn params(return_cell: ReturnCell) -> Params {
        Params {
            diffusivity: 25_000.0,
            ekman: Ekman::OnePointFive,
            epsilon: 1e-5,
            alpha: 2.0 / 3.0,
            return_cell,
        }
    }

    /// Area-weighted global sum of a heating per ocean area, as `Transform::integrate` and the
    /// budget weight it, against the sum of its magnitudes.
    fn global(g: &GaussianGrid, og: &OceanGrid, h: &[f64], ocean: &[f64]) -> (f64, f64) {
        let (mut s, mut a) = (0.0, 0.0);
        for j in 0..g.nlat {
            for i in 0..g.nlon {
                let q = j * g.nlon + i;
                s += h[q] * ocean[q] * og.area[j];
                a += (h[q] * ocean[q] * og.area[j]).abs();
            }
        }
        (s, a)
    }

    #[test]
    fn areas_sum_to_the_sphere_and_edges_close() {
        let (g, og) = setup(32, 64);
        let total: f64 = og.area.iter().sum::<f64>() * g.nlon as f64;
        let a = 6.371e6f64;
        assert!((total / (4.0 * std::f64::consts::PI * a * a) - 1.0).abs() < 1e-12);
        // meridian segments add up to pole-to-pole
        let lx: f64 = og.len_x.iter().sum();
        assert!((lx / (std::f64::consts::PI * a) - 1.0).abs() < 1e-12);
    }

    #[test]
    fn ekman_mass_is_the_classic_drift_away_from_the_equator() {
        // eq. (3): for ε ≪ f, M = (τ_y / f, −τ_x / f); at the equator M = τ / ε
        let (mx, my) = ekman_mass(0.1, 0.0, 1e-4, 1e-5);
        assert!((my - (-0.1 / 1e-4)).abs() / 1e3 < 0.011);
        // the down-wind part is ε/f of the cross-wind drift
        assert!((mx / -my - 0.1).abs() < 1e-12);
        let (mx, my) = ekman_mass(-0.05, 0.02, 0.0, 1e-5);
        assert_eq!((mx, my), (-0.05 / 1e-5, 0.02 / 1e-5));
    }

    /// Heat conservation of the transport (P6a: 1e-3 W m⁻²): with random temperatures,
    /// stresses and a land mask, the global integral of the heating vanishes to round-off.
    #[test]
    fn transport_conserves_heat_with_coasts() {
        let (g, og) = setup(32, 64);
        let n = g.nlat * g.nlon;
        let mut x = 12345u64;
        let mut rnd = || {
            x ^= x << 13;
            x ^= x >> 7;
            x ^= x << 17;
            (x >> 11) as f64 / (1u64 << 53) as f64
        };
        let t: Vec<f64> = (0..n).map(|_| 271.35 + 30.0 * rnd()).collect();
        let tx: Vec<f64> = (0..n).map(|_| 0.3 * (rnd() - 0.5)).collect();
        let ty: Vec<f64> = (0..n).map(|_| 0.3 * (rnd() - 0.5)).collect();
        let ocean: Vec<f64> = (0..n)
            .map(|_| {
                let r = rnd();
                if r < 0.2 {
                    0.0
                } else if r < 0.3 {
                    r
                } else {
                    1.0
                }
            })
            .collect();
        for p in [params(ReturnCell::Source), params(ReturnCell::Surface)] {
            let (mut e, mut d) = (vec![0.0; n], vec![0.0; n]);
            heating(
                &og,
                &p,
                &t,
                &tx,
                &ty,
                &ocean,
                super::super::ocean_slab::heat_capacity(50.0),
                271.35,
                Heating {
                    ekman: &mut e,
                    diffusion: &mut d,
                },
            );
            let area = 4.0 * std::f64::consts::PI * 6.371e6f64.powi(2);
            for h in [&e, &d] {
                let (s, a) = global(&g, &og, h, &ocean);
                assert!(a > 0.0);
                // global-mean residual in W m⁻² of the planet's area
                assert!((s / area).abs() < 1e-9, "residual {} W/m²", s / area);
            }
            // no heating on land
            for q in 0..n {
                if ocean[q] == 0.0 {
                    assert_eq!((e[q], d[q]), (0.0, 0.0));
                }
            }
        }
    }

    /// Easterly trades on both sides of the equator drive a divergent Ekman flow: the
    /// equatorial cells cool and the transport out of the tropics is poleward (Codron 2012 §2.2,
    /// Fig. 4); diffusion of a warm-equator profile is poleward and cools the equator.
    #[test]
    fn trades_cool_the_equator_and_carry_heat_poleward() {
        let (g, og) = setup(32, 64);
        let n = g.nlat * g.nlon;
        let mut t = vec![0.0; n];
        let mut tx = vec![0.0; n];
        for j in 0..g.nlat {
            let lat = g.lat[j];
            for i in 0..g.nlon {
                t[j * g.nlon + i] = 271.35 + 30.0 * lat.cos().powi(2);
                // easterlies within 30°, westerlies beyond
                tx[j * g.nlon + i] = -0.08 * (3.0 * lat).cos();
            }
        }
        let ty = vec![0.0; n];
        let ocean = vec![1.0; n];
        for p in [params(ReturnCell::Source), params(ReturnCell::Surface)] {
            let (mut e, mut d) = (vec![0.0; n], vec![0.0; n]);
            heating(
                &og,
                &p,
                &t,
                &tx,
                &ty,
                &ocean,
                super::super::ocean_slab::heat_capacity(50.0),
                271.35,
                Heating {
                    ekman: &mut e,
                    diffusion: &mut d,
                },
            );
            let eq = g.nlat / 2; // first row south of the equator
            assert!(
                e[(eq - 1) * g.nlon] < 0.0 && e[eq * g.nlon] < 0.0,
                "equator cools"
            );
            assert!(d[(eq - 1) * g.nlon] < 0.0, "diffusion cools the equator");
            // implied northward transport across 20°N: heat lost by everything south of it
            let mut s = 0.0;
            for j in 0..g.nlat {
                if g.lat[j] < 20f64.to_radians() {
                    s -= e[j * g.nlon] * og.area[j] * g.nlon as f64;
                }
            }
            assert!(s > 0.0, "poleward Ekman heat transport at 20°N: {s} W");
            // symmetric forcing: hemispheres mirror
            let r = e[(eq - 3) * g.nlon] / e[(eq + 2) * g.nlon];
            assert!((r - 1.0).abs() < 1e-9);
        }
    }

    /// Where the two forms of the return flow differ: one meridional interface, two ocean cells,
    /// the north one 6 K colder. With T_d from the cell the return flow comes from, the flux
    /// differs from the single-cell form by c_w M L α (T_from − T_into): more heat when the
    /// surface flow runs from warm to cold (trades), less when it runs from cold to warm
    /// (westerlies). With equal temperatures the forms agree.
    #[test]
    fn return_flow_cell_changes_the_flux_with_the_expected_sign() {
        let (g, og) = setup(32, 64);
        let n = g.nlat * g.nlon;
        let (j, i) = (10, 5); // rows 10 (north) and 11 (south), near 30°N
        let (nn, ss) = (j * g.nlon + i, (j + 1) * g.nlon + i);
        let mut ocean = vec![0.0; n];
        ocean[nn] = 1.0;
        ocean[ss] = 1.0;
        let ty = vec![0.0; n];
        let northward = |taux: f64, dt: f64, rc: ReturnCell| {
            let mut t = vec![285.0; n];
            t[ss] += dt;
            let (mut e, mut d) = (vec![0.0; n], vec![0.0; n]);
            heating(
                &og,
                &params(rc),
                &t,
                &vec![taux; n],
                &ty,
                &ocean,
                super::super::ocean_slab::heat_capacity(50.0),
                271.35,
                Heating {
                    ekman: &mut e,
                    diffusion: &mut d,
                },
            );
            e[nn] * og.area[j] // W into the north cell through the only open interface
        };
        let (src, srf) = (ReturnCell::Source, ReturnCell::Surface);
        for (taux, sign) in [(-0.05, 1.0), (0.05, -1.0)] {
            let m = 0.5
                * (ekman_mass(taux, 0.0, og.f[j], 1e-5).1
                    + ekman_mass(taux, 0.0, og.f[j + 1], 1e-5).1);
            assert!(m * sign > 0.0, "easterlies drive the surface flow north");
            let diff = northward(taux, 6.0, src) - northward(taux, 6.0, srf);
            // α (T_from − T_into) = ±(2/3) 6 K; the product with M is northward in both cases
            let expect = C_WATER * m.abs() * og.len_y[j] * (2.0 / 3.0) * 6.0;
            assert!(
                (diff / expect - 1.0).abs() < 1e-12,
                "{diff} against {expect}"
            );
            let magnitude = northward(taux, 6.0, src).abs() - northward(taux, 6.0, srf).abs();
            assert!(magnitude * sign > 0.0);
            let (a, b) = (northward(taux, 0.0, src), northward(taux, 0.0, srf));
            assert!((a / b - 1.0).abs() < 1e-12);
        }
    }

    /// Coasts, the date line and the hemispheres (review of PR #24), for both return flows:
    /// heat in each of two basins separated by walls of land is conserved by itself; turning the
    /// planet by some columns turns the heating; mirroring it about the equator (τ_y odd) mirrors
    /// the heating.
    #[test]
    fn transport_respects_walls_turning_and_mirror() {
        let (g, og) = setup(32, 64);
        let (nlat, nlon) = (g.nlat, g.nlon);
        let n = nlat * nlon;
        let mut rng = crate::util::SplitMix64(3);
        let mut field =
            |a: f64, b: f64| -> Vec<f64> { (0..n).map(|_| a + b * rng.symmetric()).collect() };
        let (t, tx, ty) = (field(286.0, 14.0), field(0.0, 0.15), field(0.0, 0.15));
        // walls at columns 0 and 30, partial coasts elsewhere
        let ocean: Vec<f64> = field(0.8, 0.5)
            .iter()
            .enumerate()
            .map(|(q, x)| match q % nlon {
                0 | 30 => 0.0,
                _ => x.clamp(0.0, 1.0),
            })
            .collect();
        let run = |rc, at: &dyn Fn(usize) -> usize, sy: f64| {
            let v = |x: &[f64], s: f64| -> Vec<f64> { (0..n).map(|q| s * x[at(q)]).collect() };
            let (mut e, mut d) = (vec![0.0; n], vec![0.0; n]);
            let out = Heating {
                ekman: &mut e,
                diffusion: &mut d,
            };
            let (t, x, y, o) = (v(&t, 1.0), v(&tx, 1.0), v(&ty, sy), v(&ocean, 1.0));
            heating(&og, &params(rc), &t, &x, &y, &o, 2e8, 271.35, out);
            [e, d]
        };
        let turn = |q: usize| q / nlon * nlon + (q % nlon + 23) % nlon;
        let mirror = |q: usize| (nlat - 1 - q / nlon) * nlon + q % nlon;
        for rc in [ReturnCell::Source, ReturnCell::Surface] {
            let base = run(rc, &|q| q, 1.0);
            for h in &base {
                for basin in [1..30, 31..nlon] {
                    let (mut s, mut a) = (0.0, 0.0);
                    for q in (0..n).filter(|q| basin.contains(&(q % nlon))) {
                        let x = h[q] * ocean[q] * og.area[q / nlon];
                        s += x;
                        a += x.abs();
                    }
                    assert!(a > 0.0 && (s / a).abs() < 1e-12, "leak {s} of {a}");
                }
            }
            for (at, sy) in [(&turn as &dyn Fn(usize) -> usize, 1.0), (&mirror, -1.0)] {
                for (h, b) in run(rc, at, sy).iter().zip(&base) {
                    let top = b.iter().fold(0.0f64, |m, x| m.max(x.abs()));
                    for q in 0..n {
                        assert!((h[q] - b[at(q)]).abs() <= 1e-10 * top, "cell {q}");
                    }
                }
            }
        }
    }
}
