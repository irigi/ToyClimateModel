//! Configuration blocks shared by both schemas (and the internal representation).

use super::{ConfigError, Duration};
use crate::planet::Planet;
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

/// Which model to run.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ModelKind {
    /// Writes analytic fields only; exercises the I/O pipeline (M0).
    Dummy,
    ShallowWater,
    Primitive,
    /// Single-column model (`toyclim scm`, SPEC.md §9.5.1).
    Scm,
}

impl ModelKind {
    pub fn as_str(self) -> &'static str {
        match self {
            ModelKind::Dummy => "dummy",
            ModelKind::ShallowWater => "shallow_water",
            ModelKind::Scm => "scm",
            ModelKind::Primitive => "primitive",
        }
    }
}

/// Initial condition: a named case plus free-form parameters.
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct InitialCondition {
    pub case: String,
    #[serde(flatten)]
    pub params: BTreeMap<String, toml::Value>,
}

/// Planet block: a preset with optional explicit overrides.
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct PlanetConfig {
    pub preset: Option<String>,
    pub name: Option<String>,
    /// \[m\]
    pub radius: Option<f64>,
    /// \[s⁻¹\]
    pub rotation_rate: Option<f64>,
    /// Alternative to `rotation_rate`: Ω as a multiple of Earth's.
    pub rotation_factor: Option<f64>,
    /// \[m s⁻²\]
    pub gravity: Option<f64>,
    /// \[J kg⁻¹ K⁻¹\]
    pub gas_constant: Option<f64>,
    /// \[J kg⁻¹ K⁻¹\]
    pub cp: Option<f64>,
    /// \[Pa\]
    pub p0: Option<f64>,
    /// Semi-implicit reference temperature T̄ \[K\].
    pub t_ref: Option<f64>,
}

impl PlanetConfig {
    /// Resolve to concrete constants: preset (default Earth), then overrides.
    pub fn resolve(&self) -> Result<Planet, ConfigError> {
        let mut p = match &self.preset {
            Some(name) => Planet::preset(name).ok_or_else(|| {
                ConfigError::Invalid(format!(
                    "unknown planet preset {name:?} (known: {:?})",
                    Planet::preset_names()
                ))
            })?,
            None => Planet::earth(),
        };
        if self.rotation_rate.is_some() && self.rotation_factor.is_some() {
            return Err(ConfigError::Invalid(
                "give either rotation_rate or rotation_factor, not both".into(),
            ));
        }
        if let Some(v) = &self.name {
            p.name = v.clone();
        }
        if let Some(v) = self.radius {
            p.radius = v;
        }
        if let Some(v) = self.rotation_rate {
            p.rotation_rate = v;
        }
        if let Some(v) = self.rotation_factor {
            p.rotation_rate = v * Planet::earth().rotation_rate;
        }
        if let Some(v) = self.gravity {
            p.gravity = v;
        }
        if let Some(v) = self.gas_constant {
            p.gas_constant = v;
        }
        if let Some(v) = self.cp {
            p.cp = v;
        }
        if let Some(v) = self.p0 {
            p.p0 = v;
        }
        if let Some(v) = self.t_ref {
            p.t_ref = v;
        }
        for (what, v) in [
            ("radius", p.radius),
            ("gravity", p.gravity),
            ("gas_constant", p.gas_constant),
            ("cp", p.cp),
            ("p0", p.p0),
            ("t_ref", p.t_ref),
        ] {
            if !(v.is_finite() && v > 0.0) {
                return Err(ConfigError::Invalid(format!("planet {what} must be > 0")));
            }
        }
        if !p.rotation_rate.is_finite() {
            return Err(ConfigError::Invalid(
                "planet rotation_rate must be finite".into(),
            ));
        }
        Ok(p)
    }
}

/// Implicit hyperdiffusion (SPEC.md §4.5).
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct DiffusionConfig {
    /// Power p of the Laplacian (∇^{2p}); default 4.
    #[serde(default = "default_diff_order")]
    pub order: u32,
    /// e-folding time τ_h at the truncation wavenumber; default 2.4 h.
    #[serde(default = "default_diff_tau")]
    pub tau: Duration,
    /// Surface along which temperature is diffused (SPEC.md §9.8, "Temperature diffusion over
    /// mountains"; owner decision of 2026-12-03, step 3c): "pressure" (default since
    /// 2026-12-12) diffuses T minus the reference profile T_ref(σ p_s), the pressure-surface
    /// correction (`primitive::reference_temperature`); "sigma" diffuses T on σ surfaces.
    #[serde(default = "default_diff_temperature")]
    pub temperature: String,
    /// Write the smoothing of T as a flux weighted with surface pressure, so that it keeps
    /// the mean of p_s T, the energy, on every level and not the mean of T
    /// (`primitive/tdiff.rs`; docs/plans/energy-smoothing-repair.md). Off by default; written
    /// to the config echo only when on, so older restarts continue unchanged.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub conserve_energy: bool,
}

fn default_diff_temperature() -> String {
    "pressure".into()
}
fn default_diff_order() -> u32 {
    4
}
fn default_diff_tau() -> Duration {
    Duration(2.4 * 3600.0)
}

impl Default for DiffusionConfig {
    fn default() -> Self {
        DiffusionConfig {
            order: default_diff_order(),
            tau: default_diff_tau(),
            temperature: default_diff_temperature(),
            conserve_energy: false,
        }
    }
}

/// Robert–Asselin–Williams filter parameters (SPEC.md §4.5).
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct TimeFilterConfig {
    #[serde(default = "default_nu")]
    pub nu: f64,
    #[serde(default = "default_alpha")]
    pub alpha: f64,
}

fn default_nu() -> f64 {
    0.1
}
fn default_alpha() -> f64 {
    0.53
}

impl Default for TimeFilterConfig {
    fn default() -> Self {
        TimeFilterConfig {
            nu: default_nu(),
            alpha: default_alpha(),
        }
    }
}

/// `[moisture]` block: the condensing species (preset plus optional overrides) and the
/// initial humidity.
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct MoistureConfig {
    /// Preset name ("water").
    #[serde(default = "default_condensable")]
    pub condensable: String,
    pub latent_heat: Option<f64>,
    pub r_vapor: Option<f64>,
    pub e0: Option<f64>,
    pub t0: Option<f64>,
    /// Initial humidity: "tj16" (Thatcher & Jablonowski 2016 eq. A1, default), "dry".
    #[serde(default = "default_initial_q")]
    pub initial: String,
    /// Saturation rule: "ifs_mixed" (water only; `physics::condensation` module doc) or
    /// "liquid" (the single liquid curve). Default (owner decision on question 30,
    /// 2026-12-11): "ifs_mixed" for water whose curve is not overridden (`latent_heat`,
    /// `r_vapor`, `e0`, `t0` absent), "liquid" otherwise. The idealized TJ16 bundle always uses
    /// "liquid" (TJ16 eq. 1; `primitive::setup`).
    /// "liquid_exact": the liquid curve with the exact relation between vapour pressure and
    /// humidity (any condensable; `physics::condensation` module doc).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub saturation: Option<String>,
    /// Phases of the condensable: "vapour_liquid_ice" (default) or "vapour_liquid": no snow and
    /// no latent heat of fusion anywhere, the surface included. With "vapour_liquid" the
    /// default saturation is "liquid"; "ifs_mixed" (a curve over ice) and sea ice are refused.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub phases: Option<String>,
}

fn default_condensable() -> String {
    "water".into()
}
fn default_initial_q() -> String {
    "tj16".into()
}

impl MoistureConfig {
    /// `phases = "vapour_liquid"`: no ice phase anywhere.
    pub fn no_ice(&self) -> bool {
        self.phases.as_deref() == Some("vapour_liquid")
    }

    /// Refuse a surface with sea ice (interactive, initial or prescribed) or snow when the
    /// condensable has no ice phase.
    pub fn check_no_ice(&self, sc: &SurfaceConfig) -> Result<(), String> {
        if !self.no_ice() {
            return Ok(());
        }
        let found = if sc.sea_ice {
            "[surface.sea_ice] enabled"
        } else if sc.initial_ice > 0.0 || sc.initial_ice_snow > 0.0 {
            "initial sea ice or snow"
        } else if sc.prescribed_sic.is_some() || sc.prescribed_ice_snow > 0.0 {
            "prescribed sea ice or snow"
        } else {
            return Ok(());
        };
        Err(format!(
            "[moisture] phases = \"vapour_liquid\" has no ice phase, but the case has {found}"
        ))
    }

    pub fn resolve(&self) -> Result<crate::physics::Condensable, ConfigError> {
        let mut c = crate::physics::Condensable::preset(&self.condensable).ok_or_else(|| {
            ConfigError::Invalid(format!("unknown condensable {:?}", self.condensable))
        })?;
        if let Some(v) = self.latent_heat {
            c.latent_heat = v;
        }
        if let Some(v) = self.r_vapor {
            c.r_vapor = v;
        }
        if let Some(v) = self.e0 {
            c.e0 = v;
        }
        if let Some(v) = self.t0 {
            c.t0 = v;
        }
        let liquid_only = match self.phases.as_deref() {
            None | Some("vapour_liquid_ice") => false,
            Some("vapour_liquid") => true,
            Some(other) => {
                return Err(ConfigError::Invalid(format!(
                    "[moisture] phases {other:?}: \"vapour_liquid_ice\" or \"vapour_liquid\""
                )))
            }
        };
        if liquid_only {
            if self.saturation.as_deref() == Some("ifs_mixed") {
                return Err(ConfigError::Invalid(
                    "[moisture] phases = \"vapour_liquid\" has no ice, saturation = \"ifs_mixed\" \
                     is a curve over ice: use \"liquid\" or \"liquid_exact\""
                        .into(),
                ));
            }
            c = c.without_fusion();
        }
        match self.saturation.as_deref() {
            None if liquid_only => {}
            None if c.name == "water"
                && self.latent_heat.is_none()
                && self.r_vapor.is_none()
                && self.e0.is_none()
                && self.t0.is_none() =>
            {
                c.ifs_mixed = true
            }
            None | Some("liquid") => {}
            Some("liquid_exact") => c.exact_q = true,
            Some("ifs_mixed") if c.name == "water" => c.ifs_mixed = true,
            Some(other) => {
                return Err(ConfigError::Invalid(format!(
                    "[moisture] saturation {other:?}: \"liquid\", \"liquid_exact\" or \
                     \"ifs_mixed\" (water only)"
                )))
            }
        }
        Ok(c)
    }
}

/// `[orbit]` block. Angles in degrees.
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct OrbitConfig {
    /// Orbital period (default 365.25 days).
    #[serde(default = "default_year")]
    pub year: Duration,
    #[serde(default)]
    pub eccentricity: f64,
    #[serde(default = "default_obliquity")]
    pub obliquity: f64,
    #[serde(default = "default_perihelion")]
    pub perihelion_longitude: f64,
    #[serde(default)]
    pub start_solar_longitude: f64,
    /// Stellar flux at the semi-major axis \[W m⁻²\].
    #[serde(default = "default_instellation")]
    pub instellation: f64,
    #[serde(default)]
    pub tidally_locked: bool,
    #[serde(default = "default_substellar")]
    pub substellar_lon: f64,
    /// Resolve the diurnal cycle (default true).
    #[serde(default = "default_true")]
    pub diurnal: bool,
    /// Calendar month names for statistics (default: 12 Earth months, equal length).
    /// Months start at t = 0, which is the vernal equinox unless `start_solar_longitude`
    /// is set (Earth's 1 January is ≈ 280°).
    #[serde(default)]
    pub months: Vec<String>,
    /// Δs of the prescribed P2 insolation profile (case-fidelity key B8a; off when absent):
    /// see [`crate::system::orbit::Orbit::p2_insolation`].
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub p2_insolation: Option<f64>,
}

fn default_year() -> Duration {
    Duration(365.25 * 86400.0)
}
fn default_obliquity() -> f64 {
    23.44
}
fn default_perihelion() -> f64 {
    282.9
}
fn default_instellation() -> f64 {
    1361.0
}
fn default_substellar() -> f64 {
    180.0
}
fn default_true() -> bool {
    true
}

impl OrbitConfig {
    pub fn resolve(&self, rotation_rate: f64) -> crate::system::orbit::Orbit {
        crate::system::orbit::Orbit {
            year: self.year.0,
            eccentricity: self.eccentricity,
            obliquity: self.obliquity.to_radians(),
            perihelion_longitude: self.perihelion_longitude.to_radians(),
            start_solar_longitude: self.start_solar_longitude.to_radians(),
            instellation: self.instellation,
            tidally_locked: self.tidally_locked,
            substellar_lon: self.substellar_lon.to_radians(),
            diurnal: self.diurnal,
            rotation_rate,
            p2_insolation: self.p2_insolation,
        }
    }
}

/// `[surface]` block: slab ocean or prescribed SST, sea ice, land (SPEC.md §9.4.5).
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct SurfaceConfig {
    /// Mixed-layer depth \[m\] (default 20).
    #[serde(default = "default_mld")]
    pub mixed_layer_depth: f64,
    /// Initial surface temperature: "tj16" (default), "ape_control" or a number in K.
    pub initial: Option<toml::Value>,
    /// Keep the SST fixed (prescribed SST; no sea ice).
    #[serde(default)]
    pub fixed: bool,
    /// Equirectangular heightmap (.npy, float32/64, `[lat][lon]`, row 0 north, metres; ≤ 0 is
    /// ocean). Path relative to the working directory. Absent → aquaplanet.
    pub heightmap: Option<String>,
    /// Every cell land, flat (case-fidelity key B9, owner decision on questions 39 and 42,
    /// ruling 6; schema 2: `[surface] geography = "all_land"`). Default false.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub all_land: bool,
    /// Land as one layer of this heat capacity \[J m⁻² K⁻¹\] instead of the 5-layer soil
    /// (prototype land; single-column stability tests).
    pub land_heat_capacity: Option<f64>,
    /// Soil volumetric heat capacity \[J m⁻³ K⁻¹\] and conductivity \[W m⁻¹ K⁻¹\].
    #[serde(default = "default_soil_cv")]
    pub soil_heat_capacity: f64,
    #[serde(default = "default_soil_k")]
    pub soil_conductivity: f64,
    /// Broadband bare-land albedo (default: 0.15 visible / 0.30 near-IR).
    pub land_albedo: Option<f64>,
    /// Share of the land covered by trees, 0 to 1: `.npy` of shape (nlat, nlon) on the model's
    /// Gaussian grid, rows north to south; for `[boundary_layer] snow_roughness = "smooth"`
    /// without the vegetation scheme. `[surface.land] forest`.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub land_forest: Option<String>,
    /// Resistance of plants to evaporation ([`crate::surface::plant_resistance`]): "none"
    /// (default) or "constant".
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub plant_resistance: Option<String>,
    /// Plant cover of the land, required with "constant": a number in \[0, 1\] or a map (`.npy`,
    /// as `land_forest`).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub plant_cover: Option<toml::Value>,
    /// Resistance of the covered ground at 1013.25 hPa \[s m⁻¹\] (default 67).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub stomatal_resistance: Option<f64>,
    /// Broadband ocean albedo (default 0.06).
    pub ocean_albedo: Option<f64>,
    /// Prescribed two-band albedo of sea ice and snow (case-fidelity key B6; default: the CAM6
    /// form). Checked by `primitive::setup::check_surface_keys`.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub ice_snow_albedo: Option<Vec<f64>>,
    /// Bucket capacity \[kg m⁻²\] (default 150).
    #[serde(default = "default_bucket")]
    pub bucket_capacity: f64,
    /// Initial bucket fill fraction (default 0.75 = fully wet).
    #[serde(default = "default_bucket_init")]
    pub initial_bucket: f64,
    /// Snow cover scale S_c of f_snow = S/(S + S_c) on land \[kg m⁻²\] (default 8.8) and the
    /// snow cap \[kg m⁻²\] (default 5000). The form is that of ISBA (Douville et al. 1995,
    /// S_c = 5 ρ_s z₀) and BATS (S_c = 10 z₀g ρ_s, z₀g = 0.01 m), as given by Essery (2007,
    /// ECMWF seminar) and Niu & Yang (2007, JGR 112, D21101, eq. 2); with z₀ 0.01–0.02 m and
    /// the bulk densities 176–318 kg m⁻³ of Niu & Yang (2007) the sources span 8.8–31.8. 8.8
    /// is the lower end, sized offline on the Rutgers NH extent (docs/tuning.md, 2026-12-03).
    #[serde(default = "default_snow_cover")]
    pub snow_cover_scale: f64,
    #[serde(default = "default_snow_cap")]
    pub snow_cap: f64,
    /// Spectral orography filter: damping factor at ℓ = M (default 0.1).
    #[serde(default = "default_oro_filter")]
    pub orography_filter: f64,
    /// Sea ice on/off (default on; always off with a fixed SST).
    #[serde(default = "default_true")]
    pub sea_ice: bool,
    /// Freezing point of sea water \[K\] (default 271.35).
    #[serde(default = "default_sea_freeze")]
    pub sea_freeze: f64,
    /// Sea-ice concentration scale h₀ \[m\] (default 0.5) and thickness cap \[m\] (50).
    #[serde(default = "default_ice_h0")]
    pub ice_h0: f64,
    #[serde(default = "default_ice_h_max")]
    pub ice_h_max: f64,
    /// Initial sea-ice thickness over all ocean \[m\] (default 0; e.g. a snowball start).
    #[serde(default)]
    pub initial_ice: f64,
    /// Initial snow on that ice \[kg m⁻² over the ice\] (default 0; needs `initial_ice` > 0).
    #[serde(default)]
    pub initial_ice_snow: f64,
    /// Amplitude Q0 \[W m⁻²\] of the prescribed ocean heat transport (q-flux)
    /// Q0 (1 − 2φ²/φ0²) exp(−φ²/φ0²)/cos φ with φ0 = 16° (Merlis et al. 2013). Typical
    /// Earth-like value 50; default 0 (off).
    #[serde(default)]
    pub ocean_heat_transport: f64,
    /// Horizontal diffusivity of the mixed-layer temperature \[m² s⁻¹\] (SPEC.md §9.4.8 slab
    /// "optional horizontal diffusion"; Codron 2012 §2.4: 25 000 for a 50 m slab). Default 0
    /// (off). `[surface.ocean] diffusivity`.
    #[serde(default)]
    pub ocean_diffusivity: f64,
    /// Ekman heat transport after Codron (2012): "none" (default) or "1.5layer" (§2.2).
    /// `[surface.ocean] ekman`.
    #[serde(default = "default_ocean_ekman")]
    pub ocean_ekman: String,
    /// Rayleigh drag ε of the Ekman balance \[s⁻¹\] (Codron 2012 §5.1: 1e-5).
    #[serde(default = "default_ekman_epsilon")]
    pub ocean_ekman_epsilon: f64,
    /// Return-flow coefficient α of Codron (2012) eq. (4) (2/3).
    #[serde(default = "default_ekman_alpha")]
    pub ocean_ekman_alpha: f64,
    /// Cell whose temperature T_d the Ekman return flow carries through an interface: "source"
    /// (default), the cell it comes from (Codron 2012 §2.4, upstream); "surface", the cell the
    /// surface flow comes from (the form used until 2026-12-12). `[surface.ocean] ekman_return`.
    /// [`super::Config::parse`] fills the default in when the Ekman transport is on, so that the
    /// config echo of such a run names its form; without the transport the key stays out of it.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub ocean_ekman_return: Option<String>,
    /// Prescribed monthly SST \[K\]: `.npy` of shape (12, nlat, nlon) on the model's
    /// Gaussian grid (rows north to south, column k at longitude 2πk/nlon), interpolated
    /// linearly between mid-months of the calendar. Needs `fixed = true`; replaces
    /// `initial` for the ocean.
    pub prescribed_sst: Option<String>,
    /// Prescribed monthly sea-ice concentration (fraction of the ocean area), same layout.
    /// Needs `prescribed_sst`.
    pub prescribed_sic: Option<String>,
    /// Floe thickness of prescribed sea ice \[m\], (northern, southern) hemisphere
    /// (default 2 and 1, the CICE prescribed-ice mode; see `surface::prescribed`).
    #[serde(default = "default_prescribed_ice_h")]
    pub prescribed_ice_thickness: [f64; 2],
    /// Snow on the prescribed ice: largest snow depth \[m\] of the CAM 3.0 rule (0.5 there;
    /// see `surface::prescribed`); 0 = off (default, snow falls into the ocean).
    /// `[surface.ocean] snow_on_ice`.
    #[serde(default, skip_serializing_if = "is_zero")]
    pub prescribed_ice_snow: f64,
    /// Salinity factor on the open-ocean saturation humidity (IFS Cy41r2 Part IV eq. 8.161:
    /// 0.98); 1 = off (default). `[surface.ocean] salinity`.
    #[serde(default = "one", skip_serializing_if = "is_one")]
    pub ocean_salinity: f64,
    /// The wind-driven ocean (P6b, SPEC.md §9.4.8); absent = off.
    /// `[surface.ocean] model = "wind_driven"`.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub wind_ocean: Option<WindOceanConfig>,
}

/// Keys of `[surface.ocean]` with `model = "wind_driven"` (docs/p6b-coupling.md).
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields, default)]
pub struct WindOceanConfig {
    /// Depth H of the moving layer, mixed layer included \[m\] (SPEC.md §9.4.8: 400, knob).
    pub layer_depth: f64,
    /// Reduced gravity g′ \[m s⁻²\] (0.03, knob).
    pub reduced_gravity: f64,
    /// Width of the Stommel boundary layer at 30° in grid cells, which sets the friction (1.5,
    /// knob), and the smallest friction \[s⁻¹\] (1e-6; a slow rotator needs one).
    pub stommel_cells: f64,
    pub friction_min: f64,
    /// Horizontal diffusivity of both boxes \[m² s⁻¹\]: Codron's (2012) 25 000 for 50 m, scaled
    /// inversely with the total depth as in §2.4 there (3125 for 400 m).
    pub diffusivity: f64,
    /// Vertical diffusivity \[m² s⁻¹\]: O(1e-5) above 1000 m (Waterhouse et al. 2014, JPO 44,
    /// 1854–1872).
    pub vertical_diffusivity: f64,
    /// Drag ε of the Ekman flow \[s⁻¹\] (Codron 2012: 1e-5).
    pub ekman_epsilon: f64,
    /// Initial thermocline temperature \[K\]; absent: T₀ + α (T_s − T₀), α = 2/3 (Codron 2012
    /// eq. 4).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub initial_deep: Option<f64>,
    /// Directory with the ocean state to start from (question 34, step 4); absent: the ocean
    /// starts at rest from `initial` and `initial_deep`. Arrays of the run's grid, north to
    /// south, f32 or f64: `tos.npy` (mixed layer, sea cells) \[K\], `ocean_td.npy` (thermocline)
    /// \[K\], `ocean_eta.npy` (layer interface) \[m\], each `[nlat, nlon]`, and optionally
    /// `ocean_u.npy` (east faces) `[nlat, nlon]` and `ocean_v.npy` (south faces) `[nlat − 1,
    /// nlon]` \[m s⁻¹\] (both or neither; absent: at rest). Land cells and closed faces are set
    /// to 0; temperatures outside freezing − 10 K to 373.15 K (wrong units) and a thermocline
    /// box thinner than the mixed layer are refused.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub initial_state: Option<String>,
}

impl Default for WindOceanConfig {
    fn default() -> Self {
        WindOceanConfig {
            layer_depth: 400.0,
            reduced_gravity: 0.03,
            stommel_cells: 1.5,
            friction_min: 1e-6,
            diffusivity: 3125.0,
            vertical_diffusivity: 1e-5,
            ekman_epsilon: 1e-5,
            initial_deep: None,
            initial_state: None,
        }
    }
}

fn one() -> f64 {
    1.0
}

fn is_one(x: &f64) -> bool {
    *x == 1.0
}

fn is_zero(x: &f64) -> bool {
    *x == 0.0
}

fn default_ocean_ekman() -> String {
    "none".into()
}
fn default_ekman_epsilon() -> f64 {
    1e-5
}
fn default_ekman_alpha() -> f64 {
    2.0 / 3.0
}

/// Default of `[surface.ocean] ekman_return`.
pub const DEFAULT_EKMAN_RETURN: &str = "source";

fn default_prescribed_ice_h() -> [f64; 2] {
    [2.0, 1.0]
}

fn default_soil_cv() -> f64 {
    2.0e6
}
fn default_soil_k() -> f64 {
    1.0
}
fn default_snow_cover() -> f64 {
    8.8
}
fn default_snow_cap() -> f64 {
    5000.0
}
fn default_sea_freeze() -> f64 {
    271.35
}
fn default_ice_h0() -> f64 {
    0.5
}
fn default_ice_h_max() -> f64 {
    50.0
}
fn default_bucket() -> f64 {
    150.0
}
fn default_bucket_init() -> f64 {
    0.75
}
fn default_oro_filter() -> f64 {
    0.1
}

fn default_mld() -> f64 {
    20.0
}

/// `[climatology]` block.
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ClimatologyConfig {
    /// Start accumulating at this model time (spin-up discarded).
    pub start: Duration,
    /// Sampling interval (multiple of dt).
    pub every: Duration,
    /// Fields whose full time-mean maps are kept.
    #[serde(default)]
    pub maps: Vec<String>,
    /// Also keep per-calendar-month means of the maps (needs an `[orbit]`).
    #[serde(default)]
    pub monthly: bool,
    /// Also accumulate the moisture budget by process from `start` on, written to
    /// `climatology/moisture_budget.json` (diagnostic only; `primitive::qbudget`).
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub moisture_budget: bool,
    /// Also accumulate the heating budget by process, level and column from `start` on,
    /// written to `climatology/heat_*.npy` + `heat_budget.json` (diagnostic only;
    /// `primitive::heat_budget`).
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub heat_budget: bool,
    /// The same for the grid-point humidity, written to `climatology/vapour_*.npy` +
    /// `vapour_budget.json` (diagnostic only; `primitive::vapour_budget`). With `monthly` both
    /// budgets are written per calendar month instead (`io::climatology::BudgetMonths`).
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub vapour_budget: bool,
    /// Also accumulate the vertical and poleward fluxes of moist static energy
    /// (`climatology::energy_flux`; diagnostic only, absent = off).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub energy_flux: Option<EnergyFluxConfig>,
    /// Showers and time means from every step, from the first step of the run on, in blocks
    /// (`climatology::step_stats`; diagnostic only, absent = off).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub step_stats: Option<StepStatsConfig>,
}

/// `[climatology] step_stats = { every = "5day", means = ["olr"] }`.
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct StepStatsConfig {
    /// Length of a block (multiple of dt).
    pub every: Duration,
    /// 2-D fields whose means over every step are kept beside the showers.
    #[serde(default)]
    pub means: Vec<String>,
}

/// `[climatology] energy_flux = { pressures_hpa = [400, 500, 600] }`.
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct EnergyFluxConfig {
    /// Pressure surfaces on which the fluxes are kept beside the model's sigma levels \[hPa\],
    /// increasing. Any planet's: the caller chooses them for its surface pressure.
    #[serde(default)]
    pub pressures_hpa: Vec<f64>,
}

/// The weather stream (SPEC.md P9 V1): `weather = { every = "6h" }`, optionally with
/// `fields = [...]` (2-D fields; default [`crate::weather::DEFAULT_FIELDS`]) and
/// `chunk_days` (samples per file, default 30 days) and `start` (first sample time).
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct WeatherConfig {
    pub every: Duration,
    #[serde(default)]
    pub fields: Vec<String>,
    #[serde(default = "default_chunk_days")]
    pub chunk_days: f64,
    /// No samples before this time (e.g. after a spin-up); default 0.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub start: Option<Duration>,
}

fn default_chunk_days() -> f64 {
    30.0
}

/// A point at which time series are recorded.
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct StationConfig {
    pub name: String,
    /// Latitude \[degrees north\].
    pub lat: f64,
    /// Longitude \[degrees east\].
    pub lon: f64,
}

/// A typed physics block: `scheme` plus that scheme's parameters (checked when the
/// physics is built).
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SchemeConfig {
    pub scheme: String,
    #[serde(flatten)]
    pub params: toml::Table,
}

impl SchemeConfig {
    pub fn new(scheme: &str, params: toml::Table) -> Self {
        SchemeConfig {
            scheme: scheme.into(),
            params,
        }
    }
}

/// World physics from the typed blocks of config schema 2 (SPEC.md §9.3.2).
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct PhysicsConfig {
    pub radiation: SchemeConfig,
    pub boundary_layer: SchemeConfig,
    pub convection: Option<SchemeConfig>,
    pub condensation: Option<toml::Table>,
    pub clouds: Option<SchemeConfig>,
}

/// Dynamical-core options of Phase 2 (`[dynamics]`). Defaults of the primitive-equation model
/// since 2026-12-12 (owner, question 32, ruling 6; docs/design-decisions.md): the numerics the Earth
/// gate was accepted with. [`super::Config::parse`] fills them in, so the config echo names them.
/// Older cases pin the earlier values (off, spectral, σ, no fixer, 30 min at T21).
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct DynamicsConfig {
    /// Return the kinetic energy removed by hyperdiffusion as a uniform heating
    /// (SPEC.md §9.4.3); default on.
    pub energy_fixer: Option<bool>,
    /// `[dynamics.sponge]`: `enabled` (false), `sigma_top` (0.02), `tau` ("1day"). A case with
    /// the typed world physics and no such table gets it on; the idealized bundles have none.
    pub sponge: Option<toml::Table>,
    /// Tracer (humidity) transport: `"semi_lagrangian"` (default; grid-point, SPEC.md
    /// §9.8) or `"spectral"` (Part I and the idealized comparators).
    pub tracer_transport: Option<String>,
    /// Stop the run when the spectral Courant number exceeds 1.0 on this many consecutive
    /// steps (run-health record, `primitive::health`); default 24, 0 = off.
    pub courant_abort: Option<u64>,
}
