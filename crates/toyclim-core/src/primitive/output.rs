//! Output of the primitive-equation model: named grid fields and global diagnostics.

use super::levels::PRESSURE_FIELDS;
use super::state::grids;
use super::Primitive;
use crate::model::GridField;
use crate::Real;

impl Primitive {
    /// Mass \[kg\], total energy ∫(c_p T + Φ_s + E) dm \[J\], axial angular momentum
    /// \[kg m² s⁻¹\], max |u| \[m/s\] and kinetic energy ∫E dm \[J\].
    pub fn conservation(&self) -> [f64; 5] {
        let tr = &self.tr;
        let g = grids(tr, &self.curr);
        let n = tr.ngrid();
        let nlon = tr.nlon();
        let grav = self.planet.gravity;
        let a = self.planet.radius;
        let om = self.planet.rotation_rate;
        let cp = self.planet.cp;
        let tref = self.planet.t_ref;
        let (mut mass, mut en, mut am) = (
            vec![0.0 as Real; n],
            vec![0.0 as Real; n],
            vec![0.0 as Real; n],
        );
        let mut kin_e = vec![0.0 as Real; n];
        let mut umax = 0.0f64;
        for j in 0..tr.nlat() {
            let c2 = 1.0 - tr.grid.mu[j] * tr.grid.mu[j];
            for p in j * nlon..(j + 1) * nlon {
                let ps = (g.lnps[p] as f64).exp();
                let dm = ps / grav;
                let (mut e, mut m, mut ke) = (self.phis_grid[p] as f64, 0.0, 0.0);
                for k in 0..self.nlev() {
                    let ds = self.levels.dsigma[k];
                    let (u, v) = (g.u[k][p] as f64, g.v[k][p] as f64);
                    let kin = 0.5 * (u * u + v * v) / c2;
                    e += ds * (cp * (g.t[k][p] as f64 + tref) + kin);
                    ke += ds * kin;
                    m += ds * (a * u + om * a * a * c2);
                    umax = umax.max(u.abs() / c2.sqrt());
                }
                mass[p] = dm as Real;
                en[p] = (dm * e) as Real;
                am[p] = (dm * m) as Real;
                kin_e[p] = (dm * ke) as Real;
            }
        }
        [
            tr.integrate(&mass),
            tr.integrate(&en),
            tr.integrate(&am),
            umax,
            tr.integrate(&kin_e),
        ]
    }

    /// Whether the run accumulates energy and water budgets (moist or with a surface).
    pub(crate) fn has_budget(&self) -> bool {
        self.surface.is_some() || self.condensable.is_some()
    }

    /// A per-point surface quantity as a grid field.
    fn surface_field(
        &self,
        f: impl Fn(&crate::surface::Surface, usize) -> f64,
    ) -> Option<GridField> {
        let s = self.surface.as_ref()?;
        Some(GridField {
            nlev: 1,
            data: (0..s.len()).map(|p| f(s, p) as Real).collect(),
        })
    }

    /// One slot of the physics exchange as a grid field.
    fn exchange_field(&self, slot: usize) -> Vec<Real> {
        use crate::physics::driver::Exchange as X;
        self.physics
            .exchange
            .chunks(X::N)
            .map(|e| e[slot] as Real)
            .collect()
    }

    /// Column water Σ q Δσ p_s / g of tracer `it` \[kg m⁻²\] (0 the vapour, 1 the prognostic
    /// cloud water), if the model carries it.
    fn column_water(&self, it: usize) -> Option<Vec<Real>> {
        if it >= self.curr.ntracers() {
            return None;
        }
        let tr = &self.tr;
        self.curr.tracer_level(tr, it, 0)?;
        let ps: Vec<Real> = tr
            .synthesis(&self.curr.lnps)
            .iter()
            .map(|x| x.exp())
            .collect();
        let mut w = vec![0.0 as Real; tr.ngrid()];
        for k in 0..self.nlev() {
            let q = self.curr.tracer_level(tr, it, k)?;
            let ds = self.levels.dsigma[k] as Real;
            for p in 0..w.len() {
                w[p] += q[p] * ds * ps[p] / self.planet.gravity as Real;
            }
        }
        Some(w)
    }

    pub(crate) fn output_field_names(&self) -> Vec<&'static str> {
        let mut v = vec![
            "u", "v", "t", "vor", "div", "phi", "ps", "phis", "orog", "tas", "uas", "vas",
            "sfcwind",
        ];
        v.extend_from_slice(PRESSURE_FIELDS);
        if self.curr.ntracers() > 0 {
            v.extend_from_slice(&["q", "rh", "pw"]);
        }
        // the cloud scheme's block of the per-column memory (3·L, or 4·L with the CRE split),
        // also with the held radiation's block after it (`[radiation] interval`)
        let (mlen, _) = self.physics.memory_layout();
        let nl = self.nlev();
        if mlen == 3 * nl || mlen == 4 * nl {
            v.extend_from_slice(&["cl", "cldwp"]);
        }
        if mlen == 4 * nl {
            // `[clouds] cre_split`: the fourth memory block
            v.push("cl_split");
        }
        v.extend_from_slice(&["t_low", "u_low", "v_low", "wind_low", "psl"]);
        if self.surface.is_some() {
            v.extend_from_slice(&[
                "ts",
                "tos",
                "sic",
                "sit",
                "snw",
                "mrso",
                "mrro",
                "ice_cap_flux",
                "surface_heat",
                "land",
                "bucket",
            ]);
            if self
                .surface
                .as_ref()
                .is_some_and(|s| !s.ocean_ekman.is_empty())
            {
                v.extend_from_slice(&["ocean_ekman_heat", "ocean_diff_heat", "uo", "vo"]);
            }
            if self
                .surface
                .as_ref()
                .is_some_and(|s| s.wind_ocean.is_some())
            {
                v.extend_from_slice(WIND_OCEAN_FIELDS);
            }
            if self
                .surface
                .as_ref()
                .is_some_and(|s| s.vegetation.is_some())
            {
                // PV: tree and vegetated fraction of the land, bucket capacity [kg m⁻²]
                v.extend_from_slice(&["treefrac", "vegfrac", "mrsofc"]);
            }
        }
        let reg = &self.physics.registry;
        if !reg.precip_parts().is_empty() {
            v.push("precip");
        }
        v.extend_from_slice(reg.names());
        v
    }

    pub(crate) fn output_field(&self, name: &str) -> Option<GridField> {
        let one = |data: Vec<Real>| Some(GridField { nlev: 1, data });
        let reg = &self.physics.registry;
        match name {
            "ps" => one(self
                .tr
                .synthesis(&self.curr.lnps)
                .iter()
                .map(|x| x.exp())
                .collect()),
            "phis" => one(self.phis_grid.clone()),
            // wind at the lowest model level [m/s] (≈ 60 m above the surface for L26)
            "u_low" | "v_low" | "wind_low" => {
                let tr = &self.tr;
                let k = self.nlev() - 1;
                let (u, v) = tr.uv_from_vort_div(&self.curr.vor[k], &self.curr.div[k]);
                let nlon = tr.nlon();
                let mut out = Vec::with_capacity(tr.ngrid());
                for j in 0..tr.nlat() {
                    let c = (1.0 / (1.0 - tr.grid.mu[j] * tr.grid.mu[j]).sqrt()) as Real;
                    for i in 0..nlon {
                        let (uu, vv) = (u[j * nlon + i] * c, v[j * nlon + i] * c);
                        out.push(match name {
                            "u_low" => uu,
                            "v_low" => vv,
                            _ => (uu * uu + vv * vv).sqrt(),
                        });
                    }
                }
                one(out)
            }
            // air temperature at the lowest model level [K]
            "t_low" => one(self
                .tr
                .synthesis(&self.curr.tmp[self.nlev() - 1])
                .iter()
                .map(|t| t + self.planet.t_ref as Real)
                .collect()),
            "land" => self.surface_field(|s, p| s.land_fraction[p]),
            // bucket water [kg m⁻²] (land part of the cell; also as "mrso")
            "bucket" | "mrso" => self.surface_field(|s, p| s.bucket[p]),
            // mixed-layer temperature [K], sea-ice concentration (fraction of the ocean area),
            // mean ice thickness per ocean area [m], land snow [kg m⁻²]
            "tos" => self.surface_field(|s, p| {
                if s.land_fraction[p] < 1.0 {
                    s.t_ml[p]
                } else {
                    s.ts_cell(p)
                }
            }),
            "sic" => self.surface_field(|s, p| s.sic(p)),
            // ocean transport heating per cell area [W m⁻²] (P6a; integrates to zero) and the
            // Ekman current M / (ρ_w H) [m s⁻¹] from the last step's stress
            "ocean_ekman_heat" | "ocean_diff_heat" | "uo" | "vo" => {
                let s = self.surface.as_ref()?;
                if s.wind_ocean.is_some() {
                    return self.wind_ocean_field(name);
                }
                let (g, tp) = (s.ocean_grid.as_ref()?, s.params.transport?);
                let h = s.params.ocean_c / crate::surface::ocean_transport::C_WATER; // ρ_w H
                self.surface_field(|s, p| {
                    let o = 1.0 - s.land_fraction[p];
                    match name {
                        "ocean_ekman_heat" => o * s.ocean_ekman[p],
                        "ocean_diff_heat" => o * s.ocean_diffusion[p],
                        _ => {
                            let (mx, my) = crate::surface::ocean_transport::ekman_mass(
                                s.taux[p],
                                s.tauy[p],
                                g.coriolis(p),
                                tp.epsilon,
                            );
                            o * if name == "uo" { mx } else { my } / h
                        }
                    }
                })
            }
            x if WIND_OCEAN_FIELDS.contains(&x) => self.wind_ocean_field(name),
            "sit" => self.surface_field(|s, p| s.ice_h[p]),
            "snw" => self.surface_field(|s, p| s.snow[p]),
            // runoff [kg m⁻² s⁻¹] and cap energy [W m⁻²] of the last step (cell means)
            "mrro" => self.surface_field(|s, p| s.fluxes.runoff[p]),
            "treefrac" | "vegfrac" => {
                let s = self.surface.as_ref()?;
                let g = s.vegetation.as_ref()?;
                let x = if name == "treefrac" {
                    &g.tree
                } else {
                    &g.vegetated
                };
                self.surface_field(|_, p| x[p])
            }
            "mrsofc" => {
                self.surface.as_ref()?.vegetation.as_ref()?;
                self.surface_field(|s, p| {
                    if s.land_fraction[p] > 0.0 {
                        s.bucket_capacity(p)
                    } else {
                        0.0
                    }
                })
            }
            "ice_cap_flux" => self.surface_field(|s, p| s.fluxes.ice_cap[p]),
            // filtered surface height Φ_s / g [m]
            "orog" => one(self
                .phis_grid
                .iter()
                .map(|p| p / self.planet.gravity as Real)
                .collect()),
            // area-mean skin temperature [K]
            "ts" => self.surface_field(|s, p| s.ts_cell(p)),
            // net energy flux into the surface [W m⁻²] (last physics step)
            "surface_heat" if !self.physics.exchange.is_empty() => {
                one(self.exchange_field(crate::physics::driver::Exchange::SFC_NET))
            }
            // stress on the water (open water and ice tiles, per sea area) [N m⁻²] of the last
            // physics step, the stress the wind-driven ocean takes (0 without sea). By name only:
            // not in the default output, so cases that write every field are unchanged.
            "tauu_sea" | "tauv_sea" if !self.physics.exchange.is_empty() => {
                use crate::physics::driver::Exchange as X;
                one(self.exchange_field(if name == "tauu_sea" {
                    X::TAUX_SEA
                } else {
                    X::TAUY_SEA
                }))
            }
            "psl" => one(self.sea_level_pressure()),
            // precipitable water [kg m⁻² = mm]
            "pw" => self.column_water(0).and_then(one),
            // Thickness between two pressure levels [m]: `thk<lower>_<upper>` in hPa, the lower
            // level first (higher pressure), (Φ_upper − Φ_lower) / g with Φ as `phi<hPa>` (the
            // same interpolation). `thk900_600` is the 900-600 hPa thickness of Hart's (2003)
            // frontal test of cyclones. Where a level lies below the surface its Φ is that of
            // the lowest model level (as `phi<hPa>`), so the thickness there is too small or 0.
            // On request only (weather stream, stations); output only.
            _ if thickness_levels(name).is_some() => {
                let (lo, hi) = thickness_levels(name)?;
                let phi = self.level_fields("phi")?;
                let (a, b) = (
                    self.to_pressure(&phi, lo * 100.0),
                    self.to_pressure(&phi, hi * 100.0),
                );
                let g = self.planet.gravity as Real;
                one(a.iter().zip(&b).map(|(a, b)| (b - a) / g).collect())
            }
            // Pressure-level fields: <name><hPa>, e.g. t850, u850, v250, phi500. The listed
            // ones are in the default output; any other level of u, v, t, vor, div, phi, q,
            // rh or omega can be asked for by name (weather stream, stations).
            _ if PRESSURE_FIELDS.contains(&name) || is_pressure_field(name) => {
                let split = name.find(|c: char| c.is_ascii_digit())?;
                let (base, hpa) = name.split_at(split);
                let hpa: f64 = hpa.parse().ok()?;
                let f3 = self.level_fields(base)?;
                one(self.to_pressure(&f3, hpa * 100.0))
            }
            // total precipitation = sum of all precip_* diagnostics
            "precip" if reg.id("precip").is_none() => {
                let mut acc: Option<Vec<Real>> = None;
                for &id in reg.precip_parts() {
                    let g = &self.physics.diag[id.0];
                    match acc.as_mut() {
                        None => acc = Some(g.to_vec()),
                        Some(a) => a.iter_mut().zip(g).for_each(|(x, y)| *x += *y),
                    }
                }
                acc.and_then(one)
            }
            // cloud cover by band, maximum-random overlap of the layer fractions `cl` (as the
            // radiation's total `clt`), in σ = p / p_s so that the bands mean low, middle and
            // high cloud on any planet: `cll` σ > 0.68, `clm` 0.44-0.68, `clh` σ < 0.44 (the
            // ISCCP bounds 680 and 440 hPa over a 1000 hPa surface; CMIP's cll, clm, clh use the
            // pressures themselves, so the two differ over high ground), and `clt_now`, all
            // layers. From the clouds of the latest physics step, whereas `clt`
            // comes from the radiation of that step, which uses the clouds of the step before
            // (see `physics::clouds`). On request only (not in any default list); output only.
            "cll" | "clm" | "clh" | "clt_now" if self.output_field_names().contains(&"cl") => {
                let cl = self.level_fields("cl")?;
                let (n, l) = (self.tr.ngrid(), self.nlev());
                let (lo, hi) = match name {
                    "cll" => (0.68, f64::INFINITY),
                    "clm" => (0.44, 0.68),
                    "clh" => (0.0, 0.44),
                    _ => (0.0, f64::INFINITY),
                };
                let mut col = Vec::with_capacity(l);
                one((0..n)
                    .map(|q| {
                        col.clear();
                        col.extend((0..l).filter_map(|k| {
                            let s = self.levels.full[k];
                            (s > lo && s <= hi).then(|| cl[k * n + q] as f64)
                        }));
                        crate::physics::radiation::solver::cloud_cover(&col) as Real
                    })
                    .collect())
            }
            _ => {
                if let Some(id) = reg.id(name) {
                    return one(self.physics.diag[id.0].to_vec());
                }
                self.level_fields(name).map(|data| GridField {
                    nlev: self.nlev(),
                    data,
                })
            }
        }
    }

    pub(crate) fn output_diagnostics(&self) -> Vec<(&'static str, f64)> {
        let [mass, energy, am, umax, ke] = self.conservation();
        let mut v = vec![
            ("mass", mass),
            ("energy", energy),
            ("angular_momentum", am),
            ("kinetic_energy", ke),
            ("max_u", umax),
            ("max_courant", self.last_courant),
        ];
        // global means of the physics diagnostics (e.g. olr, asr, precip, evap) and T_s
        let area = 4.0 * std::f64::consts::PI * self.planet.radius * self.planet.radius;
        for (name, grid) in self
            .physics
            .registry
            .names()
            .iter()
            .zip(self.physics.diag.levels())
        {
            v.push((name, self.tr.integrate(grid) / area));
        }
        if let Some(sf) = &self.surface {
            let ts: Vec<Real> = (0..sf.len()).map(|p| sf.ts_cell(p) as Real).collect();
            v.push(("ts", self.tr.integrate(&ts) / area));
            // surface energy and water content (global integrals) [J], [kg]
            let e: Vec<Real> = (0..sf.len()).map(|p| sf.energy(p) as Real).collect();
            let w: Vec<Real> = (0..sf.len()).map(|p| sf.water(p) as Real).collect();
            v.push(("surface_energy", self.tr.integrate(&e)));
            v.push(("surface_water", self.tr.integrate(&w)));
            if let Some(o) = &sf.wind_ocean {
                // heat of the thermocline box (global integral) [J]; with it, the mixed layer's
                // transport heating is minus its change
                let d: Vec<Real> = (0..sf.len())
                    .map(|p| ((1.0 - sf.land_fraction[p]) * o.deep_heat(p)) as Real)
                    .collect();
                v.push(("ocean_deep_energy", self.tr.integrate(&d)));
                v.push(("ocean_limited_cells", o.limited as f64));
            }
            // ocean transport (P6a): global mean of its heating [W m⁻²], zero to round-off
            if !sf.ocean_ekman.is_empty() {
                let h: Vec<Real> = (0..sf.len())
                    .map(|p| {
                        ((1.0 - sf.land_fraction[p]) * (sf.ocean_ekman[p] + sf.ocean_diffusion[p]))
                            as Real
                    })
                    .collect();
                v.push(("ocean_transport_net", self.tr.integrate(&h) / area));
            }
        }
        // fixed set of names for the whole run (the CSV header is written at step 0)
        if self.surface.is_some() || !self.physics.is_empty() {
            let sh = if self.physics.exchange.is_empty() {
                0.0
            } else {
                let x = self.exchange_field(crate::physics::driver::Exchange::SFC_NET);
                self.tr.integrate(&x) / area
            };
            v.push(("surface_heat", sh));
        }
        // time integrals of the global fluxes (energy and water budgets) [J], [kg]
        if self.has_budget() {
            let b = &self.budget;
            v.extend([
                ("cum_toa_net", b.toa_net),
                ("cum_sfc_net", b.sfc_net),
                ("cum_precip", b.precip),
                ("cum_evap", b.evap),
                ("cum_diffusion_ke", b.diffusion_ke),
                ("cum_fixer", b.fixer),
                ("cum_runoff", b.runoff),
                ("cum_ocean_uptake", b.ocean_uptake),
                ("cum_ice_cap", b.ice_cap),
                ("cum_qflux", b.qflux),
            ]);
        }
        // latent energy ∫ L q dm [J]
        if let (Some(cond), Some(w)) = (&self.condensable, self.column_water(0)) {
            v.push(("latent_energy", cond.latent_heat * self.tr.integrate(&w)));
        }
        // prognostic cloud water [kg] (`[clouds] condensate = "prognostic"` only): part of the
        // water budget, not of the energy (it counts as liquid, whose latent energy is zero)
        if let Some(w) = self.column_water(1) {
            v.push(("cloud_water", self.tr.integrate(&w)));
        }
        v
    }
}

impl Primitive {
    /// Fields of the wind-driven ocean (P6b); 0 (temperature: T_s of the cell) without sea.
    fn wind_ocean_field(&self, name: &str) -> Option<GridField> {
        let o = self.surface.as_ref()?.wind_ocean.as_ref()?;
        let (h, hs) = (o.params.layer.depth, o.params.mixed_depth);
        let psi = (name == "ocean_psi").then(|| o.streamfunction());
        self.surface_field(|s, p| {
            let sea = 1.0 - s.land_fraction[p];
            match name {
                "ocean_ekman_heat" => sea * s.ocean_ekman[p],
                "ocean_diff_heat" => sea * s.ocean_diffusion[p],
                "uo" => o.velocity(&o.mixed, hs, p).0,
                "vo" => o.velocity(&o.mixed, hs, p).1,
                "uo_layer" => o.velocity(&o.total, h, p).0,
                "vo_layer" => o.velocity(&o.total, h, p).1,
                // height of the free surface over a resting deep ocean
                "zos" => o.layer.eta[p] * o.params.layer.reduced_gravity / self.planet.gravity,
                "ocean_psi" => psi.as_ref().map_or(0.0, |x| x[p]),
                "ocean_td" if sea > 0.0 => o.t_deep[p],
                "ocean_td" => s.ts_cell(p),
                "ocean_w" if sea > 0.0 => o.upwelling[p] / o.grid.sea_area(p),
                _ => 0.0,
            }
        })
    }
}

/// Further fields of the wind-driven ocean: mean velocity of the layer \[m s⁻¹\], sea-surface
/// height \[m\], transport streamfunction \[Sv\], thermocline temperature \[K\], upwelling into the
/// mixed layer \[m s⁻¹\].
const WIND_OCEAN_FIELDS: &[&str] = &[
    "uo_layer",
    "vo_layer",
    "zos",
    "ocean_psi",
    "ocean_td",
    "ocean_w",
];

/// The two levels \[hPa\] of a thickness field `thk<lower>_<upper>` (e.g. `thk900_600`): both in
/// 1–1100 hPa, the first the higher pressure.
fn thickness_levels(name: &str) -> Option<(f64, f64)> {
    let (lo, hi) = name.strip_prefix("thk")?.split_once('_')?;
    let ok = |s: &str| !s.is_empty() && s.chars().all(|c| c.is_ascii_digit());
    if !ok(lo) || !ok(hi) {
        return None;
    }
    let (lo, hi): (u32, u32) = (lo.parse().ok()?, hi.parse().ok()?);
    ((1..=1100).contains(&hi) && lo <= 1100 && lo > hi).then_some((lo as f64, hi as f64))
}

/// `<base><hPa>` with a base field that has model levels, e.g. `v250`, `t300`.
fn is_pressure_field(name: &str) -> bool {
    let Some(split) = name.find(|c: char| c.is_ascii_digit()) else {
        return false;
    };
    let (base, hpa) = name.split_at(split);
    matches!(
        base,
        "u" | "v" | "t" | "vor" | "div" | "phi" | "q" | "rh" | "omega"
    ) && hpa.chars().all(|c| c.is_ascii_digit())
        && hpa.parse::<u32>().is_ok_and(|p| (1..=1100).contains(&p))
}
