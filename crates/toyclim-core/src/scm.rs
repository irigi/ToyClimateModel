//! Single-column model (SPEC.md §9.5.1): the physics driver's scheme chain and one surface
//! tile on one column with prescribed large-scale conditions (no dynamics).
//!
//! A case is a schema-2 world config with `model = "scm"` and an `[scm]` block:
//!
//! ```toml
//! [scm]
//! lat = 20.0                 # degrees
//! lon = 0.0
//! dt = "1h"                  # physics step Δt_p
//! t_air = 300.0              # initial temperature of the lowest level [K]
//! lapse_rate = 6.5           # K/km up to t_tropopause, isothermal above
//! t_tropopause = 200.0
//! rh = 0.5                   # initial relative humidity (moist cases)
//! wind = [5.0, 0.0]          # [u, v] m/s
//! wind_mode = "geostrophic"  # or "fixed" (wind reset to `wind` after every step)
//! [scm.surface]
//! kind = "land"              # "land" | "ocean" (with sea ice)
//! heat_capacity = 2.0e5      # land as one layer [J m⁻² K⁻¹] (default: 5-layer soil)
//! mixed_layer_depth = 50.0   # ocean [m]
//! fixed = false              # prescribed SST
//! albedo = 0.3               # broadband bare-land or ocean albedo (default: band values)
//! beta = 1.0                 # initial wetness of the bucket (land)
//! t_initial = 300.0          # surface (soil, mixed layer, ice surface) temperature [K]
//! snow = 0.0                 # initial snow on land [kg m⁻²]
//! plant_resistance = "none"  # land: as [surface.land], with plant_cover (a number) and
//!                            # stomatal_resistance
//! salinity = 1.0             # ocean: factor on q_sat over open water (IFS 0.98; 1 = off)
//! ice_thickness = 0.0        # initial mean sea-ice thickness [m]
//! ice_snow = 0.0             # initial snow on the ice per ocean area [kg m⁻²]
//! ```
//!
//! The surface is the 3-D model's [`Surface`] on one point, so the conservation checks cover
//! soil, snowpack, bucket and sea ice.
//!
//! "geostrophic": after the physics, the ageostrophic wind (u − u_g, v − v_g) is rotated by
//! the Coriolis angle −f Δt_p (exact inertial rotation; the external pressure gradient is
//! the large-scale forcing). Insolation comes from the config's `[star]`/`[orbit]`.
//! Each step records the energy and water residuals of column + surface against the
//! boundary fluxes the schemes report (§9.5.1 conservation test).
//!
//! A land column may carry prognostic vegetation (`[vegetation] mode = "prognostic"`, PV):
//! [`vegetation`].

use crate::config::SurfaceConfig;
use crate::config::{Config, Duration, ModelKind};
use crate::physics::column::{ColumnCtx, ColumnState, SurfaceExchange, Workspace};
use crate::physics::{Condensable, Schemes};
use crate::planet::Planet;
use crate::primitive::vertical::SigmaLevels;
use crate::surface::Surface;
use crate::system::orbit::Orbit;

pub mod vegetation;
pub use vegetation::ScmVegetation;

/// Settings of the `[scm]` block.
#[derive(Debug, Clone)]
pub struct ScmSettings {
    pub lat: f64,
    pub lon: f64,
    pub dt: f64,
    pub t_air: f64,
    pub lapse_rate: f64,
    pub t_tropopause: f64,
    pub rh: f64,
    pub wind: [f64; 2],
    pub fixed_wind: bool,
    /// Land (else ocean).
    pub land: bool,
    /// The surface block as a world `[surface]` config.
    pub surface: SurfaceConfig,
    pub beta: f64,
    pub t_surface: f64,
    pub snow: f64,
    pub ice_thickness: f64,
    pub ice_snow: f64,
    /// Fixed stellar flux on a horizontal surface \[W m⁻²\] and cos zenith (e.g. global-mean
    /// conditions S/4 at 0.5); replaces the orbit's when given.
    pub insolation: Option<(f64, f64)>,
}

fn get_num(t: &toml::Table, k: &str, d: f64) -> Result<f64, String> {
    match t.get(k) {
        None => Ok(d),
        Some(v) => v
            .as_float()
            .or_else(|| v.as_integer().map(|i| i as f64))
            .ok_or_else(|| format!("scm.{k} must be a number")),
    }
}

impl ScmSettings {
    pub fn parse(t: &toml::Table) -> Result<Self, String> {
        const KEYS: &[&str] = &[
            "lat",
            "lon",
            "dt",
            "t_air",
            "lapse_rate",
            "t_tropopause",
            "rh",
            "wind",
            "wind_mode",
            "surface",
            "insolation",
            "cos_zenith",
        ];
        if let Some(k) = t.keys().find(|k| !KEYS.contains(&k.as_str())) {
            return Err(format!("unknown key {k:?} in [scm]"));
        }
        let dt = match t.get("dt") {
            Some(toml::Value::String(s)) => s.parse::<Duration>().map_err(|e| e.to_string())?.0,
            _ => get_num(t, "dt", 1800.0)?,
        };
        let wind = match t.get("wind") {
            None => [0.0, 0.0],
            Some(v) => {
                let a = v.as_array().ok_or("scm.wind must be [u, v]")?;
                let x = |i: usize| {
                    a.get(i)
                        .and_then(|v| v.as_float().or_else(|| v.as_integer().map(|i| i as f64)))
                        .ok_or("scm.wind must be [u, v]")
                };
                [x(0)?, x(1)?]
            }
        };
        let fixed_wind = match t.get("wind_mode").and_then(|v| v.as_str()) {
            None | Some("geostrophic") => false,
            Some("fixed") => true,
            Some(o) => return Err(format!("unknown scm.wind_mode {o:?} (geostrophic, fixed)")),
        };
        let empty = toml::Table::new();
        let s = match t.get("surface") {
            Some(toml::Value::Table(s)) => s,
            None => &empty,
            _ => return Err("[scm.surface] must be a table".into()),
        };
        const SKEYS: &[&str] = &[
            "kind",
            "heat_capacity",
            "mixed_layer_depth",
            "fixed",
            "albedo",
            "beta",
            "t_initial",
            "snow",
            "ice_thickness",
            "ice_snow",
            "salinity",
            "plant_resistance",
            "plant_cover",
            "stomatal_resistance",
        ];
        if let Some(k) = s.keys().find(|k| !SKEYS.contains(&k.as_str())) {
            return Err(format!("unknown key {k:?} in [scm.surface]"));
        }
        let land = match s.get("kind").and_then(|v| v.as_str()).unwrap_or("ocean") {
            "ocean" => false,
            "land" => true,
            o => return Err(format!("unknown scm.surface.kind {o:?} (ocean, land)")),
        };
        let mut sc = toml::Table::new();
        sc.insert(
            "fixed".into(),
            toml::Value::Boolean(s.get("fixed").and_then(|v| v.as_bool()).unwrap_or(false)),
        );
        sc.insert(
            "mixed_layer_depth".into(),
            toml::Value::Float(get_num(s, "mixed_layer_depth", 50.0)?),
        );
        if land && s.contains_key("heat_capacity") {
            sc.insert(
                "land_heat_capacity".into(),
                toml::Value::Float(get_num(s, "heat_capacity", 2.0e5)?),
            );
        }
        if s.contains_key("albedo") {
            let key = if land { "land_albedo" } else { "ocean_albedo" };
            sc.insert(key.into(), toml::Value::Float(get_num(s, "albedo", 0.3)?));
        }
        if !land && s.contains_key("salinity") {
            sc.insert(
                "ocean_salinity".into(),
                toml::Value::Float(get_num(s, "salinity", 1.0)?),
            );
        }
        for k in ["plant_resistance", "plant_cover", "stomatal_resistance"] {
            if let Some(v) = s.get(k) {
                if !land {
                    return Err(format!("[scm.surface] {k} needs kind = \"land\""));
                }
                sc.insert(k.into(), v.clone());
            }
        }
        let surface: SurfaceConfig = toml::Value::Table(sc)
            .try_into()
            .map_err(|e| format!("[scm.surface]: {e}"))?;
        let t_air = get_num(t, "t_air", 300.0)?;
        Ok(ScmSettings {
            lat: get_num(t, "lat", 0.0)?.to_radians(),
            lon: get_num(t, "lon", 0.0)?.to_radians(),
            dt,
            t_air,
            lapse_rate: get_num(t, "lapse_rate", 6.5)? * 1e-3,
            t_tropopause: get_num(t, "t_tropopause", 200.0)?,
            rh: get_num(t, "rh", 0.5)?,
            wind,
            fixed_wind,
            land,
            surface,
            insolation: match t.get("insolation") {
                None => None,
                Some(_) => Some((
                    get_num(t, "insolation", 0.0)?,
                    get_num(t, "cos_zenith", 0.5)?,
                )),
            },
            beta: get_num(s, "beta", 1.0)?,
            t_surface: get_num(s, "t_initial", t_air)?,
            snow: get_num(s, "snow", 0.0)?,
            ice_thickness: get_num(s, "ice_thickness", 0.0)?,
            ice_snow: get_num(s, "ice_snow", 0.0)?,
        })
    }
}

/// Column energy change Σ (c_p ΔT + Δ|v|²/2 + L Δq) Δp/g of `s` relative to (t0, u0, v0, q0),
/// level by level as differences \[J m⁻²\].
fn column_energy_change(
    s: &ColumnState,
    dp: &[f64],
    planet: &Planet,
    lv: f64,
    (t0, u0, v0, q0): (&[f64], &[f64], &[f64], &[f64]),
) -> f64 {
    let (cp, g) = (planet.cp, planet.gravity);
    (0..s.nlev)
        .map(|k| {
            let dq = if q0.is_empty() { 0.0 } else { s.q[k] - q0[k] };
            (cp * (s.t[k] - t0[k])
                + 0.5 * (s.u[k] * s.u[k] - u0[k] * u0[k] + s.v[k] * s.v[k] - v0[k] * v0[k])
                + lv * dq)
                * dp[k]
                / g
        })
        .sum()
}

/// Per-step record of the single-column model.
#[derive(Debug, Clone, Default)]
pub struct ScmRecord {
    pub time: f64,
    /// Surface temperature after the step \[K\].
    pub ts: f64,
    /// Diagnostics of the schemes (registry order).
    pub diag: Vec<f64>,
    /// Energy residual of column + surface against the reported boundary fluxes, and water
    /// residual \[W m⁻²\], \[kg m⁻² s⁻¹\].
    pub energy_residual: f64,
    pub water_residual: f64,
}

/// The single-column model.
pub struct Scm {
    pub settings: ScmSettings,
    pub planet: Planet,
    pub cond: Option<Condensable>,
    pub schemes: Schemes,
    pub names: Vec<&'static str>,
    pub orbit: Option<Orbit>,
    pub sigma: Vec<f64>,
    pub sigma_half: Vec<f64>,
    pub p: Vec<f64>,
    pub dp: Vec<f64>,
    pub ph: Vec<f64>,
    pub ps: f64,
    pub state: ColumnState,
    /// The surface (one point).
    pub surface: Surface,
    pub time: f64,
    /// Prognostic vegetation controller (None: `[vegetation]` off).
    pub vegetation: Option<ScmVegetation>,
    work: Workspace,
    sfc: SurfaceExchange,
}

impl Scm {
    /// Build from a parsed config with `model = "scm"`.
    pub fn from_config(cfg: &Config) -> Result<Self, String> {
        if cfg.model != ModelKind::Scm {
            return Err("not a single-column case (model = \"scm\")".into());
        }
        let mut st =
            ScmSettings::parse(cfg.scm.as_ref().ok_or("an scm case needs an [scm] block")?)?;
        if cfg.moisture.as_ref().is_some_and(|m| m.no_ice()) {
            if st.snow > 0.0 || st.ice_thickness > 0.0 || st.ice_snow > 0.0 {
                return Err(
                    "[moisture] phases = \"vapour_liquid\" has no ice phase, but the \
                            column starts with snow or ice"
                        .into(),
                );
            }
            // the single column has no key for sea ice: without an ice phase none forms
            st.surface.sea_ice = false;
        }
        let planet = cfg.planet.resolve().map_err(|e| e.to_string())?;
        let cond = cfg
            .moisture
            .as_ref()
            .map(|m| m.resolve())
            .transpose()
            .map_err(|e| e.to_string())?;
        let pc = cfg
            .physics
            .as_ref()
            .ok_or("an scm case needs the typed physics blocks")?;
        let sponge = cfg.dynamics.as_ref().and_then(|d| d.sponge.as_ref());
        let env = crate::physics::RadiationEnv::from_system(cfg.system.as_ref())?
            .with_step(cfg.dt.seconds());
        let schemes = crate::physics::build_world(pc, sponge, cond.as_ref(), &env)?;
        let levels = match (&cfg.sigma_half, cfg.levels) {
            (Some(h), _) => SigmaLevels::from_half(h.clone()),
            (None, Some(n)) => SigmaLevels::equal(n),
            (None, None) => return Err("scm needs `levels` or `sigma_half`".into()),
        };
        crate::physics::check_exchange(pc, &planet, &levels.full)?;
        let orbit = cfg.orbit.as_ref().map(|o| o.resolve(planet.rotation_rate));
        if let Some(o) = &orbit {
            o.check()?;
        }
        let lf = cond.as_ref().map_or(0.0, |c| c.latent_heat_fusion);
        let params = crate::primitive::setup::surface_params(
            &st.surface,
            lf,
            &env.spectrum,
            crate::primitive::setup::solar_day_frequency(orbit.as_ref()),
        );
        if let Some(m) = &cfg.moisture {
            m.check_no_ice(&st.surface)?;
        }
        crate::primitive::setup::check_salinity(&st.surface)?;
        crate::primitive::setup::check_surface_keys(&st.surface)?;
        if crate::primitive::setup::transport_params(&st.surface)?.is_some()
            || st.surface.wind_ocean.is_some()
        {
            return Err(
                "the ocean transport (diffusivity, ekman, wind_driven) needs the 3-D model".into(),
            );
        }
        let mut surface = Surface::aquaplanet(params, vec![st.t_surface]);
        surface.snow_roughness = crate::primitive::setup::snow_roughness(cfg, &st.surface, None)?;
        surface.plant_resistance =
            crate::primitive::setup::plant_resistance(cfg, &st.surface, None)?;
        if st.land {
            surface.set_land(&[1.0], 0.0);
            surface.bucket[0] = st.beta.clamp(0.0, 1.0) * 0.75 * surface.params.bucket_capacity;
            surface.snow[0] = st.snow;
        } else {
            surface.ice_h[0] = st.ice_thickness;
            surface.ice_snow[0] = st.ice_snow;
            if st.ice_thickness > 0.0 {
                surface.t_ml[0] = surface.params.t_freeze_sea;
            }
        }
        let veg = match cfg.vegetation.as_ref().filter(|v| v.prognostic()) {
            None => None,
            Some(vc) => {
                let year = orbit
                    .as_ref()
                    .map_or(crate::surface::vegetation::YEAR, |o| o.year);
                Some(ScmVegetation::setup(
                    vc,
                    &mut surface,
                    st.land,
                    st.beta,
                    year,
                )?)
            }
        };
        let mut scm = Self::new(st, planet, cond, schemes, levels, orbit, surface);
        scm.vegetation = veg;
        Ok(scm)
    }

    pub fn new(
        st: ScmSettings,
        planet: Planet,
        cond: Option<Condensable>,
        schemes: Schemes,
        levels: SigmaLevels,
        orbit: Option<Orbit>,
        surface: Surface,
    ) -> Self {
        let l = levels.nlev;
        let ps = planet.p0;
        let p: Vec<f64> = levels.full.iter().map(|s| s * ps).collect();
        let dp: Vec<f64> = levels.dsigma.iter().map(|d| d * ps).collect();
        let ph: Vec<f64> = levels.half.iter().map(|s| s * ps).collect();
        let ntr = usize::from(cond.is_some());
        let mut state = ColumnState::new(l, ntr);
        // initial profile: lapse rate from t_air at the lowest level, isothermal above the
        // tropopause; heights from the hydrostatic relation
        let (g, r) = (planet.gravity, planet.gas_constant);
        let mut z = 0.0;
        for k in (0..l).rev() {
            let t = (st.t_air - st.lapse_rate * z).max(st.t_tropopause);
            state.t[k] = t;
            if k > 0 {
                z += r * t / g * (p[k] / p[k - 1]).ln();
            }
            state.u[k] = st.wind[0];
            state.v[k] = st.wind[1];
            if let Some(c) = &cond {
                state.q[k] = st.rh * c.qsat(&planet, t, p[k]);
            }
        }
        let names = schemes
            .iter()
            .flat_map(|s| s.diagnostics().iter().copied())
            .collect();
        Scm {
            planet,
            cond,
            schemes,
            names,
            orbit,
            sigma: levels.full.clone(),
            sigma_half: levels.half.clone(),
            p,
            dp,
            ph,
            ps,
            state,
            surface,
            time: 0.0,
            vegetation: None,
            work: Workspace::new(l),
            sfc: SurfaceExchange::default(),
            settings: st,
        }
    }

    /// One physics step with `schemes` (indices into [`Self::schemes`]; all = the full
    /// chain). Returns the record.
    pub fn step_with(&mut self, which: &[usize]) -> ScmRecord {
        let st = &self.settings;
        let dt = st.dt;
        let (insolation, cos_zenith) = match (&self.orbit, st.insolation) {
            (_, Some(x)) => x,
            (Some(o), None) => {
                let sun = o.sun(self.time);
                (
                    o.insolation(&sun, st.lat, st.lon),
                    o.cos_zenith(&sun, st.lat, st.lon),
                )
            }
            (None, None) => (0.0, 0.0),
        };
        let ctx = ColumnCtx {
            lat: st.lat,
            lon: st.lon,
            index: 0,
            sigma: &self.sigma,
            sigma_half: &self.sigma_half,
            ps: self.ps,
            p: &self.p,
            dp: &self.dp,
            p_half: &self.ph,
            phis: 0.0,
            time: self.time,
            dt,
            planet: &self.planet,
            cond: self.cond.as_ref(),
            insolation,
            cos_zenith,
            omega: &[],
        };
        let s = &mut self.state;
        s.begin(dt);
        let (t0, u0, v0, q0) = (s.t.clone(), s.u.clone(), s.v.clone(), s.q.clone());
        let sfc = &mut self.sfc;
        sfc.begin();
        self.surface.tiles_at(0, dt, &mut sfc.tiles);
        sfc.ustar_prev = self.surface.ustar[0];
        let e_sfc0 = self.surface.energy(0);
        let w_sfc0 = self.surface.water(0);
        let mut diag = vec![0.0; self.names.len()];
        let mut off = 0;
        for (i, sc) in self.schemes.iter().enumerate() {
            let n = sc.diagnostics().len();
            if which.contains(&i) {
                sc.apply(&ctx, s, sfc, &mut diag[off..off + n], &mut self.work);
            }
            off += n;
        }
        if let Some(i) = self.names.iter().position(|n| *n == "olr") {
            diag[i] += sfc.lw_up_change;
        }
        // hand the fluxes to the surface as the 3-D driver does
        use crate::physics::driver::Exchange as X;
        let mut ex = [0.0; X::N];
        for t in &sfc.tiles {
            ex[X::TS + t.slot] = t.ts_new;
            ex[X::GROUND + t.slot] = t.ground;
            ex[X::TEVAP + t.slot] = t.evap;
            ex[X::MELT + t.slot] = t.melt;
            if let Some(g) = &t.plants {
                ex[X::SHARE_SNOW] = g.share_snow;
            }
        }
        ex[X::USTAR] = sfc.ustar;
        ex[X::TAUX] = sfc.taux;
        ex[X::TAUY] = sfc.tauy;
        ex[X::RAIN] = sfc.rain;
        ex[X::SNOW] = sfc.snow;
        let radiation = which.iter().any(|&i| {
            matches!(
                self.schemes[i].name(),
                "gray_radiation" | "two_stream_radiation"
            )
        });
        let coupled = which
            .iter()
            .any(|&i| self.schemes[i].name() == "kprofile_boundary_layer");
        let ustar_before = self.surface.ustar[0];
        self.surface.apply_physics(&ex, 1.0, dt);
        if !coupled {
            self.surface.ustar[0] = ustar_before;
        }
        let d_sfc = self.surface.energy(0) - e_sfc0;
        let f = &self.surface.fluxes;
        // energy entering through the top; without the surface solve, radiation's surface
        // absorption leaves the column; without radiation, the surface solve's radiative
        // input (from the given sw_down/lw_down, zero here) enters at the bottom
        let mut boundary = sfc.toa_net - sfc.lw_up_change + f.qflux[0] + f.ice_cap[0];
        let sfc_rad: f64 = sfc
            .tiles
            .iter()
            .map(|t| {
                t.frac
                    * (sfc.sw_down * (1.0 - t.albedo) + sfc.lw_down
                        - crate::physics::radiation::STEFAN_BOLTZMANN * t.ts.powi(4))
            })
            .sum();
        if radiation && !coupled {
            boundary -= sfc_rad;
        } else if coupled && !radiation {
            boundary += sfc_rad;
        }
        let lv = self.cond.as_ref().map_or(0.0, |c| c.latent_heat);
        let lf = self.cond.as_ref().map_or(0.0, |c| c.latent_heat_fusion);
        if self.surface.params.fixed {
            // a prescribed SST takes whatever leaves the atmosphere at the bottom
            boundary -= sfc.sfc_net - lf * sfc.snow;
        }
        let d_col = column_energy_change(s, &self.dp, &self.planet, lv, (&t0, &u0, &v0, &q0));
        let energy_residual = (d_col + d_sfc) / dt - boundary;
        // water: column + stores change by −(runoff + what the ocean reservoir takes)
        let mut water_residual = 0.0;
        if self.cond.is_some() {
            let dq: f64 = (0..s.nlev)
                .map(|k| (s.q[k] - q0[k]) * self.dp[k] / self.planet.gravity)
                .sum();
            let dw = self.surface.water(0) - w_sfc0;
            water_residual = (dq + dw) / dt + f.runoff[0] + f.ocean_uptake[0];
        }
        let [ug, vg] = st.wind;
        if st.fixed_wind {
            s.u.fill(ug);
            s.v.fill(vg);
        } else {
            let f = 2.0 * self.planet.rotation_rate * st.lat.sin();
            let (c, sn) = ((f * dt).cos(), (f * dt).sin());
            for k in 0..s.nlev {
                let (a, b) = (s.u[k] - ug, s.v[k] - vg);
                s.u[k] = ug + c * a + sn * b;
                s.v[k] = vg - sn * a + c * b;
            }
        }
        let t0 = self.time;
        self.time += dt;
        if self.vegetation.is_some() {
            // between steps: the next step sees the new fractions (design note §7). `tas` only
            // from a scheme that ran this step (a subset in `step_with` leaves its slot at 0 K);
            // else the lowest level's temperature.
            let tas_ran = self
                .schemes
                .iter()
                .position(|sc| sc.diagnostics().contains(&"tas"))
                .is_some_and(|i| which.contains(&i));
            let tas = match self.diag_index("tas") {
                Some(i) if tas_ran => diag[i],
                _ => self.state.t[self.state.nlev - 1],
            };
            let precip = self.sfc.rain + self.sfc.snow;
            let snow_free = self.surface.snow[0] <= 0.0;
            self.vegetation_after_step(t0, dt, tas, precip, snow_free);
        }
        ScmRecord {
            time: self.time,
            ts: self.surface.ts_cell(0),
            diag,
            energy_residual,
            water_residual,
        }
    }

    /// One step of the full chain.
    pub fn step(&mut self) -> ScmRecord {
        let all: Vec<usize> = (0..self.schemes.len()).collect();
        self.step_with(&all)
    }

    /// Diagnostic index by name.
    pub fn diag_index(&self, name: &str) -> Option<usize> {
        self.names.iter().position(|n| *n == name)
    }
}

#[cfg(test)]
mod tests;
#[cfg(test)]
mod tests_case_keys;
#[cfg(test)]
mod tests_convection_switch;
#[cfg(test)]
mod tests_ocean_roughness;
#[cfg(test)]
mod tests_rain_bursts;
#[cfg(test)]
mod tests_snow_roughness;
#[cfg(test)]
mod tests_time_step;
#[cfg(test)]
mod vegetation_tests;
