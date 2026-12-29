//! Construction of the primitive-equation model from a run configuration.

use super::cases;
use super::state::PeInitial;
use super::vertical::SigmaLevels;
use super::{PeSettings, Primitive};
use crate::config::{Config, SurfaceConfig};
use crate::spectral::{Complex, Transform};
use crate::surface::{geography, ocean_slab, Surface};
use crate::time::leapfrog::RawFilter;
use crate::Real;

/// Global-mean surface pressure of a spectral ln p_s \[Pa\] (from the ℓ = 0 coefficient).
fn init_ps_mean(lnps: &[Complex]) -> f64 {
    ((lnps[0].re as f64) / std::f64::consts::SQRT_2).exp()
}

/// A zonally symmetric surface temperature profile on the grid.
fn zonal_grid(tr: &Transform, f: impl Fn(f64) -> f64) -> Vec<Real> {
    let mut v = Vec::with_capacity(tr.ngrid());
    for &lat in &tr.grid.lat {
        v.extend(std::iter::repeat_n(f(lat) as Real, tr.nlon()));
    }
    v
}

/// The TJ16 SST profile on the grid.
fn tj16_sst_grid(tr: &Transform) -> Vec<Real> {
    let sst = crate::physics::idealized::tj16::SurfaceTemperature::tj16();
    zonal_grid(tr, |lat| sst.at(lat, 0.0))
}

/// The "Control" SST of the Aqua-Planet Experiment (Neale & Hoskins 2000, Atmos. Sci.
/// Lett. 1, 101–107; APE SST specification, www.met.reading.ac.uk/~mike/APE):
/// T_s = 27 (1 − sin²(3φ/2)) °C for |φ| < π/3, 0 °C elsewhere \[K\].
pub fn ape_control_sst(lat: f64) -> f64 {
    let t = if lat.abs() < std::f64::consts::FRAC_PI_3 {
        27.0 * (1.0 - (1.5 * lat).sin().powi(2))
    } else {
        0.0
    };
    273.15 + t
}

/// `[surface.ocean] salinity` must be a factor in (0.9, 1] (IFS: 0.98).
pub fn check_salinity(sc: &SurfaceConfig) -> Result<(), String> {
    if sc.ocean_salinity > 0.9 && sc.ocean_salinity <= 1.0 {
        Ok(())
    } else {
        Err("surface.ocean.salinity must be a factor in (0.9, 1] (IFS 0.98)".into())
    }
}

/// Surface parameters of `sc`: `lf` the condensable's latent heat of fusion (0 = dry),
/// `spectrum` the star's spectrum (band weights of the albedo), `omega_day` the
/// solar-day angular frequency (None: no diurnal cycle; sets the top soil layer).
pub fn surface_params(
    sc: &SurfaceConfig,
    lf: f64,
    spectrum: &crate::physics::radiation::spectrum::Spectrum,
    omega_day: Option<f64>,
) -> crate::surface::SurfaceParams {
    use crate::surface::{albedo, soil::SoilColumn, SurfaceParams};
    let mut p = SurfaceParams {
        fixed: sc.fixed,
        ocean_c: ocean_slab::heat_capacity(sc.mixed_layer_depth),
        sea_ice: sc.sea_ice && !sc.fixed,
        t_freeze_sea: sc.sea_freeze,
        lf,
        ice_h0: sc.ice_h0,
        ice_h_max: sc.ice_h_max,
        bucket_capacity: sc.bucket_capacity,
        snow_cap: sc.snow_cap,
        ocean_qsat_factor: sc.ocean_salinity,
        soil: match sc.land_heat_capacity {
            Some(c) => SoilColumn::single(c),
            None => SoilColumn::layered(sc.soil_heat_capacity, sc.soil_conductivity, omega_day),
        },
        ..Default::default()
    };
    p.albedo.visible_fraction = albedo::visible_fraction_of(spectrum);
    p.albedo.snow_cover_land = sc.snow_cover_scale;
    if let Some(a) = sc.ocean_albedo {
        p.albedo.ocean = [a, a];
    }
    if let Some(a) = sc.land_albedo {
        p.albedo.land = [a, a];
    }
    if let Some(a) = &sc.ice_snow_albedo {
        if let [v, n] = a[..] {
            p.albedo.ice_snow_fixed = Some([v, n]);
        }
    }
    p
}

/// The case-fidelity keys of the surface block (owner decision on questions 39 and 42, ruling
/// 6): `ice_snow_albedo` two values in \[0, 1\]; `all_land` not with an ocean that needs sea.
pub fn check_surface_keys(sc: &SurfaceConfig) -> Result<(), String> {
    if let Some(a) = &sc.ice_snow_albedo {
        if a.len() != 2 || a.iter().any(|x| !(0.0..=1.0).contains(x)) {
            return Err(
                "[surface] ice_snow_albedo must be a number or [visible, near-IR], each in [0, 1]"
                    .into(),
            );
        }
    }
    if sc.all_land && (sc.wind_ocean.is_some() || sc.prescribed_sst.is_some()) {
        return Err("[surface] geography = \"all_land\" has no sea for this ocean model".into());
    }
    Ok(())
}

/// The smooth-snow option with its trees (docs/plans/snow-smooth-option.md, section 2): the
/// vegetation scheme's own, else the map, else none, which the log and the run health then say.
pub fn snow_roughness(
    cfg: &Config,
    sc: &SurfaceConfig,
    grid: Option<&crate::grid::GaussianGrid>,
) -> Result<Option<crate::surface::snow_roughness::SnowRoughness>, String> {
    use crate::surface::snow_roughness::{read_trees, NO_TREES};
    let option = match &cfg.physics {
        Some(pc) => crate::physics::snow_roughness(pc)?,
        None => None,
    };
    let Some(mut r) = option else {
        if sc.land_forest.is_some() {
            return Err("[surface.land] forest is only used by [boundary_layer] \
                        snow_roughness = \"smooth\""
                .into());
        }
        return Ok(None);
    };
    let vegetation = cfg.vegetation.as_ref().is_some_and(|v| v.prognostic());
    match (&sc.land_forest, grid) {
        (Some(_), _) if vegetation => {
            return Err(
                "[surface.land] forest and the vegetation scheme both say where trees are: \
                 give one of them"
                    .into(),
            )
        }
        (Some(path), Some(g)) => r.trees = read_trees(path, g.nlat, g.nlon)?,
        (Some(_), None) => return Err("[surface.land] forest needs the 3-D model".into()),
        (None, _) if !vegetation => log::warn!("[boundary_layer] snow_roughness: {NO_TREES}"),
        (None, _) => {}
    }
    Ok(Some(r))
}

/// The resistance of plants to evaporation with their cover (docs/plans/plant-resistance.md,
/// section 3); None: off. Without `grid` (single column) the cover must be a number.
pub fn plant_resistance(
    cfg: &Config,
    sc: &SurfaceConfig,
    grid: Option<&crate::grid::GaussianGrid>,
) -> Result<Option<crate::surface::plant_resistance::PlantResistance>, String> {
    use crate::surface::plant_resistance::{PlantResistance, STOMATAL_RESISTANCE};
    match sc.plant_resistance.as_deref().unwrap_or("none") {
        "none" => {
            return if sc.plant_cover.is_some() || sc.stomatal_resistance.is_some() {
                Err(
                    "[surface.land] plant_cover and stomatal_resistance need plant_resistance = \
                     \"constant\""
                        .into(),
                )
            } else {
                Ok(None)
            }
        }
        "constant" => {}
        other => {
            return Err(format!(
                "[surface.land] plant_resistance = \"{other}\": expected \"none\" or \"constant\""
            ))
        }
    }
    if cfg.moisture.is_none() {
        return Err("[surface.land] plant_resistance needs [moisture]".into());
    }
    if cfg.vegetation.as_ref().is_some_and(|v| v.prognostic()) {
        return Err(
            "[surface.land] plant_resistance and the vegetation scheme cannot be combined yet: \
             the plant cover would have two sources"
                .into(),
        );
    }
    let resistance = sc.stomatal_resistance.unwrap_or(STOMATAL_RESISTANCE);
    if !(resistance >= 0.0 && resistance.is_finite()) {
        return Err("[surface.land] stomatal_resistance must be a number >= 0 (s/m)".into());
    }
    let v = sc.plant_cover.as_ref().ok_or(
        "[surface.land] plant_resistance = \"constant\" needs plant_cover: a number (0 for a \
         planet without plants) or the path of a map",
    )?;
    let cover = match (v, grid) {
        (toml::Value::String(path), Some(g)) => {
            crate::surface::geography::read_share("plant_cover", path, g.nlat, g.nlon)?
        }
        (toml::Value::String(_), None) => {
            return Err("[surface.land] plant_cover as a map needs the 3-D model".into())
        }
        (v, g) => {
            let x = v
                .as_float()
                .or_else(|| v.as_integer().map(|i| i as f64))
                .ok_or("[surface.land] plant_cover must be a number or a path")?;
            if !(0.0..=1.0).contains(&x) {
                return Err("[surface.land] plant_cover must lie in [0, 1]".into());
            }
            vec![x; g.map_or(1, |g| g.nlat * g.nlon)]
        }
    };
    Ok(Some(PlantResistance { resistance, cover }))
}

/// The ocean transport settings of a surface block (None: off). Only a slab ocean can carry
/// them.
pub fn transport_params(
    sc: &SurfaceConfig,
) -> Result<Option<crate::surface::ocean_transport::Params>, String> {
    use crate::surface::ocean_transport::{Ekman, Params, ReturnCell};
    let ekman = match sc.ocean_ekman.as_str() {
        "none" => Ekman::None,
        "1.5layer" => Ekman::OnePointFive,
        other => {
            return Err(format!(
                "[surface.ocean] ekman = \"{other}\": expected \"none\" or \"1.5layer\""
            ))
        }
    };
    let return_cell = match sc
        .ocean_ekman_return
        .as_deref()
        .unwrap_or(crate::config::DEFAULT_EKMAN_RETURN)
    {
        "source" => ReturnCell::Source,
        "surface" => ReturnCell::Surface,
        other => {
            return Err(format!(
                "[surface.ocean] ekman_return = \"{other}\": expected \"source\" or \"surface\""
            ))
        }
    };
    if sc.ocean_diffusivity < 0.0 || sc.ocean_ekman_epsilon <= 0.0 {
        return Err("[surface.ocean] diffusivity must be ≥ 0 and ekman_epsilon > 0".into());
    }
    if !(0.0..=1.0).contains(&sc.ocean_ekman_alpha) {
        return Err("[surface.ocean] ekman_alpha must lie in [0, 1]".into());
    }
    if ekman == Ekman::None && sc.ocean_diffusivity == 0.0 {
        return Ok(None);
    }
    if sc.fixed {
        return Err("[surface.ocean] diffusivity and ekman need model = \"slab\"".into());
    }
    Ok(Some(Params {
        diffusivity: sc.ocean_diffusivity,
        ekman,
        epsilon: sc.ocean_ekman_epsilon,
        alpha: sc.ocean_ekman_alpha,
        return_cell,
    }))
}

/// Solar-day angular frequency of an orbit \[rad/s\] (None without a diurnal cycle).
pub fn solar_day_frequency(orbit: Option<&crate::system::orbit::Orbit>) -> Option<f64> {
    let o = orbit?;
    if !o.diurnal || o.tidally_locked {
        return None;
    }
    let w = (o.rotation_rate - std::f64::consts::TAU / o.year).abs();
    (w > 0.0).then_some(w)
}

/// Build the surface of `sc`. With a heightmap, also sets the orography of `init` and a
/// hydrostatically adjusted initial surface pressure.
fn build_surface(
    sc: &SurfaceConfig,
    params: crate::surface::SurfaceParams,
    tr: &Transform,
    planet: &crate::planet::Planet,
    init: &mut PeInitial,
    year: Option<f64>,
) -> Result<Surface, String> {
    let ts: Vec<f64> = match &sc.initial {
        None => tj16_sst_grid(tr),
        Some(toml::Value::String(s)) if s == "tj16" => tj16_sst_grid(tr),
        Some(toml::Value::String(s)) if s == "ape_control" => zonal_grid(tr, ape_control_sst),
        Some(v) => {
            let t = v
                .as_float()
                .or_else(|| v.as_integer().map(|i| i as f64))
                .ok_or("surface.initial must be \"tj16\", \"ape_control\" or a temperature")?;
            vec![t as Real; tr.ngrid()]
        }
    }
    .into_iter()
    .map(|x| x as f64)
    .collect();
    let mut sfc = Surface::aquaplanet(params, ts);
    let mut openings = None;
    if sc.all_land {
        if sc.heightmap.is_some() {
            return Err("[surface] all_land and a heightmap exclude each other".into());
        }
        // flat: Φ_s and the initial surface pressure stay the aquaplanet's
        sfc.set_land(&vec![1.0; tr.ngrid()], sc.initial_bucket);
    }
    if let Some(path) = &sc.heightmap {
        let (h, nlat_h, nlon_h) = crate::io::heightmap::read(std::path::Path::new(path))
            .map_err(|e| format!("heightmap {path}: {e}"))?;
        let geo =
            geography::from_heightmap(tr, planet.gravity, &h, nlat_h, nlon_h, sc.orography_filter);
        // hydrostatic initial surface pressure over the mountains (T ≈ 288 K)
        let ps_mean = init_ps_mean(&init.state.lnps);
        let lnps: Vec<Real> = geo
            .phis
            .iter()
            .map(|&ph| (ps_mean.ln() - ph as f64 / (planet.gas_constant * 288.0)) as Real)
            .collect();
        init.state.lnps = tr.analysis(&lnps);
        init.phis_grid = geo.phis;
        sfc.set_land(&geo.land_fraction, sc.initial_bucket);
        if sc.wind_ocean.is_some() {
            openings = Some(geography::sea_openings(&tr.grid, &h, nlat_h, nlon_h));
        }
    }
    if sc.ocean_heat_transport != 0.0 {
        ocean_slab::set_qflux(&mut sfc, tr, sc.ocean_heat_transport);
    }
    if let Some(path) = &sc.prescribed_sst {
        if !sc.fixed {
            return Err("surface.prescribed_sst needs fixed = true".into());
        }
        let year = year.ok_or("a prescribed ocean needs an [orbit] (its year)")?;
        let read = |p: &str| -> Result<Vec<f64>, String> {
            let (d, shape) = crate::io::npy::read::<f32>(std::path::Path::new(p))
                .map(|(d, s)| (d.iter().map(|&x| x as f64).collect::<Vec<_>>(), s))
                .or_else(|_| crate::io::npy::read::<f64>(std::path::Path::new(p)))
                .map_err(|e| format!("{p}: {e}"))?;
            if shape != [12, tr.grid.nlat, tr.grid.nlon] {
                return Err(format!(
                    "{p}: shape {shape:?}, expected [12, {}, {}]",
                    tr.grid.nlat, tr.grid.nlon
                ));
            }
            Ok(d)
        };
        let sst = read(path)?;
        let sic = sc.prescribed_sic.as_deref().map(read).transpose()?;
        let lat: Vec<f64> = (0..tr.ngrid())
            .map(|p| tr.grid.lat[p / tr.grid.nlon])
            .collect();
        let mut o = crate::surface::prescribed::PrescribedOcean::new(
            &sst,
            sic.as_deref(),
            &lat,
            sc.prescribed_ice_thickness,
            year,
        )?;
        if sc.prescribed_ice_snow.is_nan() || sc.prescribed_ice_snow < 0.0 {
            return Err("surface.ocean.snow_on_ice must be a depth >= 0 [m]".into());
        }
        o.snow_cap = sc.prescribed_ice_snow * sfc.params.rho_snow;
        sfc.set_prescribed(o);
    } else if sc.prescribed_sic.is_some() {
        return Err("surface.prescribed_sic needs prescribed_sst".into());
    }
    if sc.initial_ice > 0.0 && sfc.params.sea_ice {
        let tf = sfc.params.t_freeze_sea;
        for p in 0..sfc.len() {
            sfc.ice_h[p] = sc.initial_ice;
            sfc.t_ml[p] = tf;
            sfc.ice_ts[p] = sfc.ice_ts[p].min(tf);
            // cell mean; the tiles divide by the ice concentration
            sfc.ice_snow[p] = sc.initial_ice_snow * sfc.sic(p);
        }
    } else if sc.initial_ice_snow > 0.0 {
        return Err("surface.sea_ice.initial_snow needs initial_thickness > 0 and sea ice".into());
    }
    if let Some(wc) = &sc.wind_ocean {
        let o = build_wind_ocean(sc, wc, &sfc, tr, planet, openings)?;
        sfc.set_wind_ocean(o);
        if let Some(dir) = &wc.initial_state {
            if wc.initial_deep.is_some() || sc.initial_ice > 0.0 {
                return Err(
                    "[surface.ocean] initial_state excludes initial_deep and an initial \
                            sea-ice thickness"
                        .into(),
                );
            }
            load_ocean_state(&mut sfc, std::path::Path::new(dir), tr)?;
        }
    }
    Ok(sfc)
}

/// `[surface.ocean] initial_state` (question 34, step 4): the mixed-layer temperature of the sea
/// cells, the thermocline temperature and the layer from files; see `WindOceanConfig`.
fn load_ocean_state(
    sfc: &mut Surface,
    dir: &std::path::Path,
    tr: &Transform,
) -> Result<(), String> {
    let (nlat, nlon) = (tr.grid.nlat, tr.grid.nlon);
    let read = |name: &str, rows: usize| -> Result<Option<Vec<f64>>, String> {
        let p = dir.join(name);
        if !p.exists() {
            return Ok(None);
        }
        let (d, shape) = crate::io::npy::read::<f64>(&p)
            .or_else(|_| {
                crate::io::npy::read::<f32>(&p)
                    .map(|(d, s)| (d.iter().map(|&x| f64::from(x)).collect(), s))
            })
            .map_err(|e| format!("{}: {e}", p.display()))?;
        if shape != [rows, nlon] {
            return Err(format!(
                "{}: shape {shape:?}, expected [{rows}, {nlon}]",
                p.display()
            ));
        }
        if let Some(i) = d.iter().position(|x| !x.is_finite()) {
            return Err(format!("{}: value {i} is not finite", p.display()));
        }
        Ok(Some(d))
    };
    let need = |name: &str| -> Result<Vec<f64>, String> {
        read(name, nlat)?.ok_or_else(|| format!("{}: missing", dir.join(name).display()))
    };
    let (tos, td, eta) = (
        need("tos.npy")?,
        need("ocean_td.npy")?,
        need("ocean_eta.npy")?,
    );
    let (u, v) = match (read("ocean_u.npy", nlat)?, read("ocean_v.npy", nlat - 1)?) {
        (Some(u), Some(v)) => (Some(u), Some(v)),
        (None, None) => (None, None),
        _ => {
            return Err(format!(
                "{}: ocean_u.npy and ocean_v.npy go together",
                dir.display()
            ))
        }
    };
    let t0 = sfc.params.t_freeze_sea;
    let o = sfc.wind_ocean.as_mut().expect("wind-driven ocean");
    let (hs, hd) = (
        o.params.mixed_depth,
        o.params.layer.depth - o.params.mixed_depth,
    );
    for q in (0..nlat * nlon).filter(|&q| o.grid.ocean[q] > 0.0) {
        // a guard against wrong units (°C), not a physical bound: the model's own mixed layer
        // and thermocline can sit a little below freezing (tj16 start, mixing under ice)
        let bad = |t: f64| !(t0 - 10.0..=373.15).contains(&t);
        if bad(tos[q]) || bad(td[q]) {
            return Err(format!(
                "{}: cell {q}: tos {} K or ocean_td {} K outside {} to 373.15 K (units?)",
                dir.display(),
                tos[q],
                td[q],
                t0 - 10.0
            ));
        }
        // the layer's own bound is exactly hd + η = hs (ocean_heat.rs, eta_min = hs − hd), which
        // a limited cell reaches (review of question 34, step 4); 1e-6 m of rounding is allowed
        if hd + eta[q] < hs - 1e-6 {
            return Err(format!(
                "{}: cell {q}: the thermocline box ({} m) would be thinner than the mixed layer",
                dir.display(),
                hd + eta[q]
            ));
        }
    }
    for q in 0..nlat * nlon {
        let sea = o.grid.ocean[q] > 0.0;
        if sea {
            sfc.t_ml[q] = tos[q];
            o.t_deep[q] = td[q];
        }
        o.layer.eta[q] = if sea { eta[q] } else { 0.0 };
        o.layer.u[q] = match &u {
            Some(u) if o.grid.open_u[q] > 0.0 => u[q],
            _ => 0.0,
        };
        if q < (nlat - 1) * nlon {
            o.layer.v[q] = match &v {
                Some(v) if o.grid.open_v[q] > 0.0 => v[q],
                _ => 0.0,
            };
        }
    }
    Ok(())
}

/// The wind-driven ocean at rest (P6b, docs/p6b-coupling.md).
fn build_wind_ocean(
    sc: &SurfaceConfig,
    wc: &crate::config::WindOceanConfig,
    sfc: &Surface,
    tr: &Transform,
    planet: &crate::planet::Planet,
    openings: Option<geography::Openings>,
) -> Result<crate::surface::ocean_heat::WindOcean, String> {
    use crate::surface::{ocean_heat, ocean_wind};
    if sc.fixed || sfc.params.transport.is_some() || sc.ocean_heat_transport != 0.0 {
        return Err(
            "[surface.ocean] model = \"wind_driven\" excludes a fixed SST, the slab's \
             diffusivity and ekman keys, and a prescribed heat transport"
                .into(),
        );
    }
    let positive = [
        wc.reduced_gravity,
        wc.stommel_cells,
        wc.friction_min,
        wc.ekman_epsilon,
        sc.mixed_layer_depth,
    ];
    let not_negative = [wc.diffusivity, wc.vertical_diffusivity];
    if !positive.iter().all(|&x| x > 0.0 && x.is_finite())
        || !not_negative.iter().all(|&x| x >= 0.0 && x.is_finite())
        || !wc.layer_depth.is_finite()
        || wc.layer_depth <= 2.0 * sc.mixed_layer_depth
    {
        return Err(
            "[surface.ocean] reduced_gravity, stommel_cells, friction_min and ekman_epsilon must be \
             > 0, the diffusivities ≥ 0 and layer_depth > 2 × mixed_layer_depth"
                .into(),
        );
    }
    let (n, nlon) = (tr.ngrid(), tr.nlon());
    let sea: Vec<f64> = sfc.land_fraction.iter().map(|l| 1.0 - l).collect();
    let o = openings.unwrap_or_else(|| geography::Openings {
        east: vec![1.0; n],
        south: vec![1.0; n - nlon],
    });
    let grid = ocean_wind::CGrid::partial(
        &tr.grid,
        planet.radius,
        planet.rotation_rate,
        &sea,
        &o.east,
        &o.south,
    );
    let t0 = sfc.params.t_freeze_sea;
    let deep = match wc.initial_deep {
        Some(t) if t < t0 => {
            return Err("[surface.ocean] initial_deep is below the freezing point".into())
        }
        Some(t) => vec![t; n],
        None => sfc
            .t_ml
            .iter()
            .map(|t| t0 + 2.0 / 3.0 * (t - t0).max(0.0))
            .collect(),
    };
    let params = ocean_heat::Params {
        layer: ocean_wind::LayerParams {
            depth: wc.layer_depth,
            reduced_gravity: wc.reduced_gravity,
            friction: ocean_wind::friction(
                planet.radius,
                planet.rotation_rate,
                nlon,
                wc.stommel_cells,
                wc.friction_min,
            ),
        },
        mixed_depth: sc.mixed_layer_depth,
        diffusivity: wc.diffusivity,
        kappa: wc.vertical_diffusivity,
        epsilon: wc.ekman_epsilon,
    };
    Ok(ocean_heat::WindOcean::new(grid, params, deep))
}

/// Build the primitive-equation model from a run configuration.
pub fn from_config(cfg: &Config) -> Result<Primitive, String> {
    let planet = cfg.planet.resolve().map_err(|e| e.to_string())?;
    let levels = match (&cfg.sigma_half, cfg.levels) {
        (Some(h), _) => SigmaLevels::from_half(h.clone()),
        (None, Some(n)) => SigmaLevels::equal(n),
        (None, None) => return Err("primitive model needs `levels` or `sigma_half`".into()),
    };
    let tr = Transform::new(cfg.truncation, planet.radius);
    let mut init = cases::build(&tr, &planet, &levels, &cfg.initial_condition)?;
    let moisture = match &cfg.moisture {
        Some(m) => {
            let mut c = m.resolve().map_err(|e| e.to_string())?;
            // The idealized bundles are frozen regression physics (SPEC.md §9.1, P1
            // criterion 6): TJ16 prescribes its single liquid curve (TJ16 eq. 1), so the
            // world default "ifs_mixed" (question 30) does not reach them.
            if cfg.physics.is_none() {
                if m.saturation.as_deref() == Some("ifs_mixed") {
                    return Err(
                        "[moisture] saturation = \"ifs_mixed\" needs the typed world \
                                physics; the idealized bundles use TJ16 eq. 1"
                            .into(),
                    );
                }
                if c.exact_q {
                    return Err(
                        "[moisture] saturation = \"liquid_exact\" needs the typed world \
                                physics; the idealized bundles use TJ16 eq. 1"
                            .into(),
                    );
                }
                c.ifs_mixed = false;
            }
            Some(c)
        }
        None => None,
    };
    let sponge = cfg.dynamics.as_ref().and_then(|d| d.sponge.as_ref());
    let env =
        crate::physics::RadiationEnv::from_system(cfg.system.as_ref())?.with_step(cfg.dt.seconds());
    let physics = match &cfg.physics {
        Some(pc) => {
            crate::physics::check_exchange(pc, &planet, &levels.full)?;
            crate::physics::build_world(pc, sponge, moisture.as_ref(), &env)?
        }
        None => {
            if sponge.is_some() {
                return Err("[dynamics.sponge] needs the typed world physics".into());
            }
            crate::physics::build(cfg.forcing.as_ref(), &planet, moisture.as_ref())?
        }
    };
    let coupled = crate::physics::needs_surface(&physics);
    match (coupled, cfg.surface.is_some()) {
        (true, false) => return Err("the world physics (K-profile boundary layer) needs a [surface] block".into()),
        (false, true) if !physics.is_empty() => {
            return Err("a [surface] needs the world physics (the idealized bundles prescribe their own surface)".into())
        }
        _ => {}
    }
    if let Some(m) = &cfg.moisture {
        let q = cases::initial_humidity(&tr, &planet, &levels, &m.initial)?;
        init.state.tracers = vec![super::state::Spec3::from_levels(q)];
    }
    let transport = cfg
        .dynamics
        .as_ref()
        .and_then(|d| d.tracer_transport.as_deref())
        .unwrap_or("semi_lagrangian");
    match transport {
        "spectral" => {}
        "semi_lagrangian" => {
            // grid-point tracers (SPEC.md §9.8): synthesize the initial spectral fields
            let st = &mut init.state;
            st.gq = st
                .tracers
                .iter()
                .map(|t| {
                    let lv: Vec<Vec<crate::Real>> =
                        (0..t.nlev()).map(|k| tr.synthesis(&t[k])).collect();
                    let mut g = super::state::Grid3::from_levels(lv);
                    g.as_mut_slice().iter_mut().for_each(|x| *x = x.max(0.0));
                    g
                })
                .collect();
            st.tracers.clear();
        }
        other => {
            return Err(format!(
                "[dynamics] tracer_transport = \"{other}\": expected \"spectral\" or \"semi_lagrangian\""
            )
            )
        }
    }
    let diffusion_t_pressure = match cfg.diffusion.temperature.as_str() {
        "sigma" => false,
        "pressure" => true,
        other => {
            return Err(format!(
                "[diffusion] temperature = \"{other}\": expected \"sigma\" or \"pressure\""
            ))
        }
    };
    let settings = PeSettings {
        dt: cfg.dt.seconds(),
        diffusion_order: cfg.diffusion.order,
        diffusion_tau: cfg.diffusion.tau.seconds(),
        diffusion_t_pressure,
        diffusion_t_energy: cfg.diffusion.conserve_energy,
        filter: RawFilter {
            nu: cfg.time_filter.nu as Real,
            alpha: cfg.time_filter.alpha as Real,
        },
        mass_fixer: cfg.mass_fixer.unwrap_or(true),
        energy_fixer: cfg
            .dynamics
            .as_ref()
            .and_then(|d| d.energy_fixer)
            .unwrap_or(true),
    };
    let orbit = cfg.orbit.as_ref().map(|o| o.resolve(planet.rotation_rate));
    if let Some(o) = &orbit {
        o.check()?;
    }
    let surface = match &cfg.surface {
        None => None,
        Some(sc) => {
            let lf = moisture.as_ref().map_or(0.0, |c| c.latent_heat_fusion);
            let omega_day = solar_day_frequency(orbit.as_ref());
            let mut params = surface_params(sc, lf, &env.spectrum, omega_day);
            params.no_ice = cfg.moisture.as_ref().is_some_and(|m| m.no_ice());
            check_salinity(sc)?;
            check_surface_keys(sc)?;
            params.transport = transport_params(sc)?;
            let year = orbit.as_ref().map(|o| o.year);
            let mut sfc = build_surface(sc, params, &tr, &planet, &mut init, year)?;
            if let Some(p) = sfc.params.transport {
                let g = crate::surface::ocean_transport::OceanGrid::new(
                    &tr.grid,
                    planet.radius,
                    planet.rotation_rate,
                );
                let nu = g.diffusion_number(p.diffusivity, settings.dt);
                if nu > 0.25 {
                    return Err(format!(
                        "[surface.ocean] diffusivity {} m²/s is unstable at this resolution and \
                         time step (D Δt / Δx² = {nu:.3} > 0.25 at the smallest cell)",
                        p.diffusivity
                    ));
                }
                sfc.ocean_grid = Some(g);
            }
            sfc.snow_roughness = snow_roughness(cfg, sc, Some(&tr.grid))?;
            sfc.plant_resistance = plant_resistance(cfg, sc, Some(&tr.grid))?;
            if sfc.plant_resistance.is_some() {
                crate::surface::plant_resistance::warn_status(settings.dt);
            }
            Some(sfc)
        }
    };
    let mut m = Primitive::new(tr, planet, settings, levels, init, physics);
    m.orbit = orbit;
    m.surface = surface;
    m.mass_target = m.mass_of(&m.curr.lnps);
    m.condensable = moisture;
    if let Some(n) = cfg.dynamics.as_ref().and_then(|d| d.courant_abort) {
        m.health.abort_steps = n;
    }
    m.health.tested_range.start_notes = cfg.tested_range_notes();
    if let Some(vc) = cfg.vegetation.as_ref().filter(|v| v.prognostic()) {
        vc.validate()?;
        super::vegetation::setup(&mut m, vc)?;
    }
    Ok(m)
}

#[cfg(test)]
mod tests {
    use super::*;

    const TJ16: &str = r#"
model = "primitive"
truncation = 21
levels = 10
dt = "30min"
length = "1day"
output_every = "1day"
initial_condition = { case = "jw06", perturbed = true }
[moisture]
condensable = "water"
[planet]
preset = "earth"
[forcing]
type = "moist_held_suarez"
"#;

    /// Question 30: the world default "ifs_mixed" does not reach the TJ16 bundle, and an
    /// explicit "ifs_mixed" there is refused (the bundle prescribes TJ16 eq. 1).
    #[test]
    fn tj16_bundle_keeps_liquid_saturation() {
        let ok = Config::parse(TJ16).unwrap();
        assert!(from_config(&ok).is_ok());
        let mixed = TJ16.replace(
            "condensable = \"water\"",
            "condensable = \"water\"\nsaturation = \"ifs_mixed\"",
        );
        let err = from_config(&Config::parse(&mixed).unwrap()).err().unwrap();
        assert!(err.contains("TJ16 eq. 1"), "{err}");
    }
}
