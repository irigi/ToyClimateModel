//! The world physics of config schema 2 (SPEC.md §9.3.2), built from the typed blocks in the
//! order of §9.3.3, and the block parsers it shares (`kprofile`, `semigray`). Moved unchanged
//! from `physics/mod.rs` (cleanup of 2026-12-05).

use super::registry::sbm;
use super::*;

const GRAY_KEYS: &[&str] = &[
    "reflectance",
    "tau_eq",
    "tau_pole",
    "latitude_dependence",
    "f_linear",
    "tau_q",
    "lw_form",
    "tau_sw",
    "sw_path",
    "albedo",
    "t_surface_default",
];
const KPROFILE_KEYS: &[&str] = &[
    "ri_crit",
    "surface_layer_fraction",
    "background_k",
    "frictional_heating",
    "gustiness",
    "charnock",
    "z0_ocean_min",
    "z0_land",
    "z0_ice",
    "z0h_ratio",
    "gust_unstable",
    "gust_stable",
    "z0_ocean",
    "ocean_scalar_roughness",
    "snow_roughness",
];

/// The K-profile boundary layer of a `[boundary_layer] scheme = "kprofile"` block.
pub fn kprofile(t: &toml::Table) -> Result<KProfile, String> {
    check_keys("[boundary_layer]", t, KPROFILE_KEYS)?;
    let d = KProfile::default();
    let e = ExchangeParams::default();
    let ocean_scalars = match t.get("ocean_scalar_roughness").map(|v| v.as_str()) {
        None | Some(Some("momentum")) => OceanScalarRoughness::Momentum,
        Some(Some("smooth")) => OceanScalarRoughness::Smooth,
        _ => {
            return Err(
                "[boundary_layer] ocean_scalar_roughness must be \"momentum\" or \"smooth\"".into(),
            )
        }
    };
    let snow_on_land = match t.get("snow_roughness").map(|v| v.as_str()) {
        None | Some(Some("land")) => SnowOnLand::Land,
        Some(Some("smooth")) => SnowOnLand::Smooth,
        _ => return Err("[boundary_layer] snow_roughness must be \"land\" or \"smooth\"".into()),
    };
    if ocean_scalars == OceanScalarRoughness::Smooth {
        if t.contains_key("z0_ocean") {
            return Err(
                "[boundary_layer] z0_ocean fixes the ocean's roughness lengths; it cannot be \
                 combined with ocean_scalar_roughness = \"smooth\""
                    .into(),
            );
        }
        let gustiness = num(t, "gustiness", e.gustiness)?;
        if gustiness.is_nan() || gustiness <= 0.0 {
            return Err(
                "[boundary_layer] ocean_scalar_roughness = \"smooth\" needs gustiness > 0 (it bounds \
                 the lengths in calm air)"
                    .into(),
            );
        }
    }
    Ok(KProfile {
        exchange: ExchangeParams {
            gustiness: num(t, "gustiness", e.gustiness)?,
            charnock: num(t, "charnock", e.charnock)?,
            z0_ocean_min: num(t, "z0_ocean_min", e.z0_ocean_min)?,
            z0_land: num(t, "z0_land", e.z0_land)?,
            z0_ice: num(t, "z0_ice", e.z0_ice)?,
            z0h_ratio: num(t, "z0h_ratio", e.z0h_ratio)?,
            gust_unstable: num(t, "gust_unstable", e.gust_unstable)?,
            gust_stable: num(t, "gust_stable", e.gust_stable)?,
            z0_ocean: match t.get("z0_ocean") {
                None => None,
                Some(_) => {
                    let z = array(t, "z0_ocean", [0.0; 2])?;
                    if z.iter().any(|&x| x.is_nan() || x <= 0.0) {
                        return Err("[boundary_layer] z0_ocean must be two lengths > 0 [m]".into());
                    }
                    Some(z)
                }
            },
            ocean_scalars,
            snow_on_land,
        },
        ri_crit: num(t, "ri_crit", d.ri_crit)?,
        surface_layer_fraction: num(t, "surface_layer_fraction", d.surface_layer_fraction)?,
        background_k: num(t, "background_k", d.background_k)?,
        frictional_heating: boolean(t, "frictional_heating", d.frictional_heating)?,
    })
}

/// The smooth-snow option of the world's boundary layer, without its trees; None = off.
pub fn snow_roughness(
    pc: &PhysicsConfig,
) -> Result<Option<crate::surface::snow_roughness::SnowRoughness>, String> {
    if pc.boundary_layer.scheme != "kprofile" {
        return Ok(None);
    }
    let e = kprofile(&pc.boundary_layer.params)?.exchange;
    if e.snow_on_land == SnowOnLand::Land {
        return Ok(None);
    }
    if !(e.z0_ice > 0.0 && e.z0_land > 0.0) {
        return Err(
            "[boundary_layer] snow_roughness = \"smooth\" needs z0_ice > 0 and z0_land > 0".into(),
        );
    }
    Ok(Some(crate::surface::snow_roughness::SnowRoughness {
        z0_snow: e.z0_ice,
        z0_land: e.z0_land,
        trees: Vec::new(),
    }))
}

/// The boundary layer's checks that need the planet and its full levels.
pub fn check_exchange(
    pc: &PhysicsConfig,
    planet: &crate::planet::Planet,
    sigma_full: &[f64],
) -> Result<(), String> {
    match sigma_full.last() {
        Some(&s) if pc.boundary_layer.scheme == "kprofile" => {
            super::surface_flux::check_smooth_lengths(
                &kprofile(&pc.boundary_layer.params)?.exchange,
                planet,
                s,
            )
        }
        _ => Ok(()),
    }
}

/// The semi-gray opacities of a `[radiation] scheme = "semigray"` block.
pub fn semigray(p: &toml::Table, co2_ppm: f64) -> Result<radiation::semigray::SemiGray, String> {
    check_keys("[radiation]", p, radiation::semigray::KEYS)?;
    let d = radiation::semigray::SemiGray::default();
    let sg = radiation::semigray::SemiGray {
        vis_edge: num(p, "vis_edge", d.vis_edge)?,
        nir_weak_share: num(p, "nir_weak_share", d.nir_weak_share)?,
        rayleigh: array(p, "rayleigh", d.rayleigh)?,
        k_wv: array(p, "k_wv", d.k_wv)?,
        dry_abs: array(p, "dry_abs", d.dry_abs)?,
        wv_p_ref: num(p, "wv_p_ref", d.wv_p_ref)?,
        wv_n: num(p, "wv_n", d.wv_n)?,
        ozone_tau: num(p, "ozone_tau", d.ozone_tau)?,
        ozone_p: num(p, "ozone_p", d.ozone_p)?,
        ozone_width: num(p, "ozone_width", d.ozone_width)?,
        lw_ozone_tau: num(p, "lw_ozone_tau", d.lw_ozone_tau)?,
        lw_ozone_p: p
            .contains_key("lw_ozone_p")
            .then(|| num(p, "lw_ozone_p", 0.0))
            .transpose()?,
        lw_ozone_width: p
            .contains_key("lw_ozone_width")
            .then(|| num(p, "lw_ozone_width", 0.0))
            .transpose()?,
        lw_rest: array(p, "lw_rest", d.lw_rest)?,
        lw_window: array(p, "lw_window", d.lw_window)?,
        lw_rest_strong: array(p, "lw_rest_strong", d.lw_rest_strong)?,
        lw_strong_share: num(p, "lw_strong_share", d.lw_strong_share)?,
        window: d.window,
        lw_n: num(p, "lw_n", d.lw_n)?,
        lw_p_ref: num(p, "lw_p_ref", d.lw_p_ref)?,
        lw_n_window: p
            .contains_key("lw_n_window")
            .then(|| num(p, "lw_n_window", d.lw_n))
            .transpose()?,
        lw_n_co2: num(p, "lw_n_co2", d.lw_n_co2)?,
        lw_co2_curvature: num(p, "lw_co2_curvature", d.lw_co2_curvature)?,
        lw_co2_band: array(p, "lw_co2_band", d.lw_co2_band)?,
        lw_co2_strat: p
            .contains_key("lw_co2_strat")
            .then(|| array(p, "lw_co2_strat", [0.0; 3]))
            .transpose()?,
        lw_ozone_band: p
            .contains_key("lw_ozone_band")
            .then(|| array(p, "lw_ozone_band", [0.0; 3]))
            .transpose()?,
        aerosol_tau: array(p, "aerosol_tau", d.aerosol_tau)?,
        aerosol_ssa: array(p, "aerosol_ssa", d.aerosol_ssa)?,
        aerosol_g: array(p, "aerosol_g", d.aerosol_g)?,
        aerosol_lw_tau: num(p, "aerosol_lw_tau", d.aerosol_lw_tau)?,
        aerosol_exp: num(p, "aerosol_exp", d.aerosol_exp)?,
        co2_ppm,
        ..d
    };
    if !(0.0..=1.0).contains(&sg.lw_strong_share) {
        return Err("[radiation] lw_strong_share must be in [0, 1]".into());
    }
    if sg.lw_co2_band[0] < 0.0
        || sg.lw_co2_band[1] <= 0.0
        || sg.lw_co2_band[2] < 0.0
        || sg.lw_co2_band[3] <= 0.0
    {
        return Err("[radiation] lw_co2_band = [l >= 0, c_ref > 0, kappa0 >= 0, c_win > 0]".into());
    }
    if sg.lw_ozone_tau < 0.0 {
        return Err("[radiation] lw_ozone_tau must be >= 0".into());
    }
    if sg.lw_ozone_p.is_some_and(|x| !x.is_finite() || x <= 0.0)
        || sg
            .lw_ozone_width
            .is_some_and(|x| !x.is_finite() || x < 0.01)
    {
        return Err(
            "[radiation] lw_ozone_p must be finite and > 0, lw_ozone_width finite and >= 0.01"
                .into(),
        );
    }
    if let Some([l, kappa0, p_d]) = sg.lw_co2_strat {
        // the upper side of the band stays below the window edge (714.3 cm⁻¹) up to l 10.4
        if !(l > 0.0
            && l <= 10.4
            && kappa0.is_finite()
            && kappa0 >= 0.0
            && p_d.is_finite()
            && p_d >= 0.0)
        {
            return Err(
                "[radiation] lw_co2_strat = [l in (0, 10.4] cm-1, kappa0 >= 0, p_D >= 0 Pa]".into(),
            );
        }
        if sg.lw_co2_band[0] > 0.0 {
            return Err("[radiation] lw_co2_strat and lw_co2_band are exclusive".into());
        }
    }
    if let Some([f, t_core, t_wing]) = sg.lw_ozone_band {
        if !((0.0..=1.0).contains(&f)
            && t_core.is_finite()
            && t_core >= 0.0
            && t_wing.is_finite()
            && t_wing >= 0.0)
        {
            return Err(
                "[radiation] lw_ozone_band = [f in [0, 1], tau_core >= 0, tau_wing >= 0]".into(),
            );
        }
        if sg.lw_ozone_tau > 0.0 {
            return Err("[radiation] lw_ozone_band and lw_ozone_tau > 0 are exclusive".into());
        }
    }
    let fin = |x: f64| x.is_finite();
    if !(sg.aerosol_tau.iter().all(|&t| fin(t) && t >= 0.0)
        && sg.aerosol_ssa.iter().all(|s| (0.0..=1.0).contains(s))
        && sg.aerosol_g.iter().all(|g| (-1.0..=1.0).contains(g))
        && fin(sg.aerosol_lw_tau)
        && sg.aerosol_lw_tau >= 0.0
        && fin(sg.aerosol_exp)
        && sg.aerosol_exp > -1.0)
    {
        return Err(
            "[radiation] aerosol_tau >= 0, aerosol_ssa in [0, 1], aerosol_g in [-1, 1], \
             aerosol_lw_tau >= 0, aerosol_exp > -1"
                .into(),
        );
    }
    if !(0.0..=1.0).contains(&sg.nir_weak_share) {
        return Err("[radiation] nir_weak_share must be in [0, 1]".into());
    }
    let sw_star_bands = sw_form(p)?;
    let lw_few_band = lw_form(p)?;
    let separate =
        match p.get("cloud_nir_bands") {
            None => true,
            Some(v) => match v.as_str() {
                Some("combined") => false,
                Some("separate") => true,
                _ => return Err(
                    "[radiation] cloud_nir_bands: expected \"separate\" (default) or \"combined\""
                        .into(),
                ),
            },
        };
    Ok(radiation::semigray::SemiGray {
        sw_star_bands,
        lw_few_band,
        ..sg
    }
    .with_cloud_nir_bands(separate))
}

/// `lw_form` ("semigray", the default, or "few_band", off until the owner decides) with the trace
/// gases of the latter. Constants of the other form are refused, not ignored.
pub(crate) fn lw_form(p: &toml::Table) -> Result<Option<radiation::few_band::FewBand>, String> {
    const SEMIGRAY_KEYS: [&str; 12] = [
        "lw_rest",
        "lw_rest_strong",
        "lw_strong_share",
        "lw_window",
        "lw_n",
        "lw_n_window",
        "lw_n_co2",
        "lw_p_ref",
        "lw_co2_curvature",
        "lw_co2_band",
        "lw_co2_strat",
        "lw_ozone_tau",
    ];
    const FEW_BAND_KEYS: [&str; 2] = ["ch4_ppm", "n2o_ppm"];
    let form = match p.get("lw_form") {
        None => "semigray",
        Some(v) => v.as_str().ok_or("[radiation] lw_form must be a string")?,
    };
    match form {
        "semigray" => match FEW_BAND_KEYS.iter().find(|k| p.contains_key(**k)) {
            None => Ok(None),
            Some(k) => Err(format!(
                "[radiation] {k} needs lw_form = \"few_band\" (the constants of \"semigray\" \
                 already hold the CH4 and N2O of their reference)"
            )),
        },
        "few_band" => {
            if let Some(k) = SEMIGRAY_KEYS.iter().find(|k| p.contains_key(**k)) {
                return Err(format!(
                    "[radiation] {k} belongs to lw_form = \"semigray\"{}",
                    if *k == "lw_ozone_tau" {
                        "; with \"few_band\" ozone is lw_ozone_band"
                    } else {
                        ""
                    }
                ));
            }
            let amount = |k: &str| match num(p, k, 0.0)? {
                x if (0.0..=1e6).contains(&x) => Ok(x),
                x => Err(format!("[radiation] {k} = {x} must be in 0-1e6 ppm")),
            };
            Ok(Some(radiation::few_band::FewBand::new(
                radiation::few_band::Table::built_in()?,
                amount("ch4_ppm")?,
                amount("n2o_ppm")?,
            )))
        }
        other => Err(format!(
            "[radiation] lw_form {other:?}: expected \"semigray\" (default) or \"few_band\""
        )),
    }
}

/// `sw_form` ("star_bands", the default since question 56 (owner, 2026-12-18), or "two_term") and,
/// for "star_bands", an optional
/// table in place of the fitted one (`sw_terms`, `sw_term_weights`; used by
/// `tools/fit_sw_star_bands.py`).
fn sw_form(p: &toml::Table) -> Result<Option<radiation::star_bands::StarBands>, String> {
    let form = match p.get("sw_form") {
        None => "star_bands",
        Some(v) => v.as_str().ok_or("[radiation] sw_form must be a string")?,
    };
    let table = p.contains_key("sw_terms") || p.contains_key("sw_term_weights");
    // The two-term form's own knobs: unused by "star_bands", which is the default since
    // 2026-12-18, so a case setting them without naming the form is refused, not ignored.
    const TWO_TERM_KEYS: [&str; 5] = ["vis_edge", "nir_weak_share", "rayleigh", "dry_abs", "k_wv"];
    if form == "star_bands" {
        if let Some(k) = TWO_TERM_KEYS.iter().find(|k| p.contains_key(**k)) {
            return Err(format!(
                "[radiation] {k} belongs to sw_form = \"two_term\" (the default is \"star_bands\" \
                 since 2026-12-18); name the form"
            ));
        }
    }
    match form {
        "two_term" if table => {
            Err("[radiation] sw_terms / sw_term_weights need sw_form = \"star_bands\"".into())
        }
        "two_term" => Ok(None),
        "star_bands" if !table => Ok(Some(radiation::star_bands::StarBands::fitted())),
        "star_bands" => {
            let rows = |key: &str| -> Result<Vec<Vec<f64>>, String> {
                let err = || format!("[radiation] {key} must be an array of arrays of numbers");
                p.get(key)
                    .and_then(|v| v.as_array())
                    .ok_or_else(err)?
                    .iter()
                    .map(|r| {
                        r.as_array()
                            .ok_or_else(err)?
                            .iter()
                            .map(|x| {
                                x.as_float()
                                    .or_else(|| x.as_integer().map(|i| i as f64))
                                    .ok_or_else(err)
                            })
                            .collect()
                    })
                    .collect()
            };
            let terms = rows("sw_terms")?
                .into_iter()
                .map(|r| {
                    <[f64; 4]>::try_from(r.as_slice())
                        .map_err(|_| "[radiation] sw_terms: four numbers per term".to_string())
                })
                .collect::<Result<Vec<_>, _>>()?;
            let weights = rows("sw_term_weights")?;
            radiation::star_bands::StarBands::from_arrays(&terms, &weights).map(Some)
        }
        other => Err(format!(
            "[radiation] sw_form = {other:?}: expected \"two_term\" or \"star_bands\""
        )),
    }
}

/// Build the world physics of the typed blocks (SPEC.md §9.3.2) in the order of §9.3.3.
/// `sponge`: the `[dynamics.sponge]` table if enabled.
pub fn build_world(
    pc: &PhysicsConfig,
    sponge: Option<&toml::Table>,
    moisture: Option<&Condensable>,
    env: &RadiationEnv,
) -> Result<Schemes, String> {
    let mut schemes: Schemes = Vec::new();
    // 1. radiation (with the experimental clouds inside the gray scheme)
    let mut diagnostic: Option<(clouds::DiagnosticClouds, CloudOpticsParams)> = None;
    let clouds = match &pc.clouds {
        None => None,
        Some(c) => match c.scheme.as_str() {
            "none" => None,
            "rh_prototype" => {
                check_keys("[clouds]", &c.params, &["rh_crit", "sw_reflect", "lw_tau"])?;
                let cond = moisture.ok_or("[clouds] needs a [moisture] block")?;
                Some(radiation::Clouds {
                    cond: cond.clone(),
                    rh_crit: num(&c.params, "rh_crit", 0.8)?,
                    sw_reflect: num(&c.params, "sw_reflect", 0.25)?,
                    lw_tau: num(&c.params, "lw_tau", 3.0)?,
                })
            }
            "diagnostic" => {
                diagnostic = Some(clouds::diagnostic_clouds(&c.params, moisture, env)?);
                None
            }
            other => {
                return Err(format!(
                    "unknown clouds scheme {other:?} (none, diagnostic, rh_prototype)"
                ))
            }
        },
    };
    let r = &pc.radiation;
    match r.scheme.as_str() {
        "gray" => {
            check_keys("[radiation]", &r.params, GRAY_KEYS)?;
            if diagnostic.is_some() {
                return Err(
                    "[clouds] scheme \"diagnostic\" needs [radiation] scheme \"semigray\"".into(),
                );
            }
            let d = GrayRadiation::default();
            schemes.push(Box::new(GrayRadiation {
                tau_eq: num(&r.params, "tau_eq", d.tau_eq)?,
                tau_pole: num(&r.params, "tau_pole", d.tau_pole)?,
                latitude_dependence: boolean(
                    &r.params,
                    "latitude_dependence",
                    d.latitude_dependence,
                )?,
                f_linear: num(&r.params, "f_linear", d.f_linear)?,
                tau_q: num(&r.params, "tau_q", d.tau_q)?,
                lw_form: match r.params.get("lw_form") {
                    None => d.lw_form,
                    Some(v) => crate::physics::radiation::LwForm::parse(
                        v.as_str().ok_or("[radiation] lw_form: expected a string")?,
                    )?,
                },
                tau_sw: num(&r.params, "tau_sw", d.tau_sw)?,
                sw_path: match r.params.get("sw_path") {
                    None => d.sw_path,
                    Some(v) => crate::physics::radiation::SwPath::parse(
                        v.as_str().ok_or("[radiation] sw_path: expected a string")?,
                    )?,
                },
                reflectance: num(&r.params, "reflectance", d.reflectance)?,
                albedo: num(&r.params, "albedo", d.albedo)?,
                t_surface_default: num(&r.params, "t_surface_default", d.t_surface_default)?,
                clouds,
            }))
        }
        "none" => {
            if clouds.is_some() || diagnostic.is_some() {
                return Err("[clouds] needs radiation".into());
            }
        }
        "semigray" => {
            if clouds.is_some() {
                return Err("the rh_prototype clouds work only inside the gray scheme".into());
            }
            let sg = semigray(&r.params, env.co2_ppm)?;
            let p = &r.params;
            let mut ts = radiation::TwoStream::new(Box::new(sg), &env.spectrum);
            let a = num(p, "albedo", ts.albedo[0])?;
            ts.albedo = [a, a];
            ts.t_surface_default = num(p, "t_surface_default", ts.t_surface_default)?;
            ts.reflectance = num(p, "reflectance", 0.0)?;
            if let Some(a) = p.get("planetary_albedo") {
                let a = a
                    .as_float()
                    .ok_or("[radiation] planetary_albedo must be a number")?;
                if !(0.0..1.0).contains(&a) {
                    return Err("[radiation] planetary_albedo must be in [0, 1)".into());
                }
                ts.planetary_albedo = Some(a);
            }
            if !(0.0..1.0).contains(&ts.reflectance) {
                return Err("[radiation] reflectance must be in [0, 1)".into());
            }
            ts.clouds = diagnostic.as_ref().map(|d| d.1.clone());
            ts.cre_split = diagnostic.as_ref().is_some_and(|d| d.0.cre_split);
            ts.conv_probe = diagnostic.as_ref().is_some_and(|d| d.0.conv_probe > 0.0);
            if let Some(v) = p.get("interval") {
                // radiation called at an interval (radiation/held.rs); off by default
                let d: crate::config::Duration = v
                    .as_str()
                    .ok_or("[radiation] interval must be a duration string, e.g. \"1h\"")?
                    .parse()
                    .map_err(|e| format!("[radiation] interval: {e}"))?;
                ts.interval = d.seconds();
                if ts.interval < 0.0 {
                    return Err("[radiation] interval must not be negative".into());
                }
                if ts.interval > 0.0 && ts.conv_probe {
                    return Err("[clouds] conv_probe needs radiation at every step".into());
                }
            }
            schemes.push(Box::new(ts));
        }
        other => {
            return Err(format!(
                "unknown radiation scheme {other:?} (gray, semigray, none)"
            ))
        }
    }
    // 2. surface fluxes + boundary layer + surface energy balance
    let b = &pc.boundary_layer;
    match b.scheme.as_str() {
        "kprofile" => schemes.push(Box::new(kprofile(&b.params)?)),
        "tj16" => {
            return Err(
                "boundary_layer scheme \"tj16\" (with Rayleigh drag) was replaced by \"kprofile\" \
                 in P1; the TJ16 scheme remains inside [forcing] type = \"moist_held_suarez\""
                    .into(),
            )
        }
        other => {
            return Err(format!(
                "unknown boundary_layer scheme {other:?} (kprofile)"
            ))
        }
    }
    // 3.–4. convection
    let conv = pc
        .convection
        .clone()
        .unwrap_or_else(|| SchemeConfig::new("dry", toml::Table::new()));
    // diagnostic moisture-budget probes (budget.rs), only with `budget_sigma`
    let mut conv_params = conv.params.clone();
    let probe_sigma = match conv_params.remove("budget_sigma") {
        None => None,
        Some(v) => {
            let t = toml::Table::from_iter([("budget_sigma".to_string(), v)]);
            let s = num(&t, "budget_sigma", 0.0).map_err(|e| format!("[convection] {e}"))?;
            // the layer is σ_k ≥ budget_sigma; every full level has σ_k < 1
            if !(0.0..1.0).contains(&s) {
                return Err(format!(
                    "[convection] budget_sigma must be in [0, 1), got {s}"
                ));
            }
            Some(s)
        }
    };
    let conv = SchemeConfig::new(&conv.scheme, conv_params);
    let probe = |stage| -> Result<Box<dyn ColumnScheme>, String> {
        Ok(Box::new(budget::MoistureProbe {
            cond: moisture
                .ok_or("[convection] budget_sigma needs a [moisture] block")?
                .clone(),
            sigma_min: probe_sigma.unwrap_or(0.0),
            stage,
        }))
    };
    if probe_sigma.is_some() {
        schemes.push(probe(budget::ProbeStage::BoundaryLayer)?);
    }
    match conv.scheme.as_str() {
        "none" => check_keys("[convection]", &conv.params, &[])?,
        "dry" => {
            check_keys("[convection]", &conv.params, &[])?;
            schemes.push(Box::new(DryAdjustment::default()));
        }
        "sbm" | "simplified_betts_miller" => {
            check_keys(
                "[convection]",
                &conv.params,
                &[
                    "tau",
                    "rh_ref",
                    "shallow",
                    "deep_requires_pt",
                    "deep_closure",
                    "keep_lowest",
                    "bl_trigger_rh",
                    "release_cape",
                    "exit_probe",
                ],
            )?;
            let cond = moisture.ok_or("convection \"sbm\" needs a [moisture] block")?;
            schemes.push(Box::new(DryAdjustment::default()));
            schemes.push(Box::new(sbm(cond, &conv.params, "tau", "rh_ref")?));
        }
        other => {
            return Err(format!(
                "unknown convection scheme {other:?} (sbm, dry, none)"
            ))
        }
    }
    // 5. large-scale condensation
    let reevaporation = match &pc.condensation {
        None => None,
        Some(c) => {
            check_keys(
                "[condensation]",
                c,
                &["reevaporation", "reevaporation_form"],
            )?;
            let form = match c.get("reevaporation_form") {
                None => None,
                Some(v) => Some(EvaporationForm::parse(
                    v.as_str()
                        .ok_or("[condensation] reevaporation_form must be a string")?,
                )?),
            };
            match boolean(c, "reevaporation", false)? {
                true => Some(form.unwrap_or_default()),
                false if form.is_some() => {
                    return Err(
                        "[condensation] reevaporation_form needs reevaporation = true".into(),
                    )
                }
                false => None,
            }
        }
    };
    if reevaporation.is_some() && moisture.is_none() {
        return Err("[condensation] reevaporation needs a [moisture] block".into());
    }
    if reevaporation == Some(EvaporationForm::IfsCy41r2) && diagnostic.is_none() {
        return Err(
            "[condensation] reevaporation_form \"ifs_cy41r2\" needs [clouds] scheme \"diagnostic\" \
             (it spreads rain over the cloud fraction above)"
                .into(),
        );
    }
    if probe_sigma.is_some() {
        schemes.push(probe(budget::ProbeStage::Convection)?);
    }
    if let Some(cond) = moisture {
        schemes.push(Box::new(LargeScaleCondensation { cond: cond.clone() }));
        if let Some(form) = reevaporation {
            let cond = cond.clone();
            schemes.push(Box::new(RainEvaporation { cond, form }));
        }
        // the last probe sees all of the physics' humidity change (the fall scheme makes none)
        if probe_sigma.is_some() {
            schemes.push(probe(budget::ProbeStage::Condensation)?);
        }
        schemes.push(Box::new(PrecipitationFall { cond: cond.clone() }));
    }
    // 6. cloud diagnosis (for the next radiation call)
    if let Some((d, _)) = diagnostic {
        schemes.push(Box::new(d));
    }
    // 7. sponge
    if let Some(s) = sponge {
        check_keys("[dynamics.sponge]", s, &["enabled", "sigma_top", "tau"])?;
        if boolean(s, "enabled", false)? {
            let d = Sponge::default();
            schemes.push(Box::new(Sponge {
                sigma_top: num(s, "sigma_top", d.sigma_top)?,
                tau: seconds(s, "tau", d.tau)?,
            }));
        }
    }
    Ok(schemes)
}

/// Whether `schemes` couple to a surface model (the K-profile surface solve).
pub fn needs_surface(schemes: &Schemes) -> bool {
    schemes
        .iter()
        .any(|s| s.name() == "kprofile_boundary_layer")
}
