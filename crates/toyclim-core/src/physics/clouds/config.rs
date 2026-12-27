//! `[clouds] scheme = "diagnostic"`: knobs and their validation (docs/tuning.md).

use super::{DiagnosticClouds, LowCloud};
use crate::physics::condensation::Condensable;
use crate::physics::radiation::cloud_optics::CloudOpticsParams;
use crate::physics::{boolean, check_keys, num, RadiationEnv};

/// Effective radius of liquid droplets \[µm\] when `[clouds] r_liquid` is not set.
pub const R_LIQUID_DEFAULT: f64 = 10.0;

/// Knobs of `[clouds] scheme = "diagnostic"` (SPEC.md §9.4.7; docs/tuning.md).
pub const CLOUD_KEYS: &[&str] = &[
    "rh_crit_surface",
    "rh_crit_upper",
    "rh_crit_exponent",
    "conv_coef",
    "conv_max",
    "water_ratio",
    "water_max",
    "sigma_min",
    "freeze_dry_q",
    "freeze_dry_min",
    "freeze_dry_pressure",
    "r_liquid",
    "r_ice",
    "k_lw_liquid",
    "cre_split",
    "cre_split_low_sigma",
    "conv_probe",
    "conv_rain_memory",
    "low_cloud",
    "low_sigma",
    "low_omega",
    "inv_pressure",
    "lts_slope",
    "lts_intercept",
    "low_thickness",
    "low_thickness_pressure",
];

/// Knobs that only `low_cloud = "slingo_lts"` reads.
const LTS_LOW_KEYS: &[&str] = &[
    "low_sigma",
    "low_omega",
    "inv_pressure",
    "lts_slope",
    "lts_intercept",
];

/// A string option of `[clouds]` from `choices` (name, value); the first is the default and
/// must match `DiagnosticClouds::new`.
fn choice<T: Copy>(p: &toml::Table, key: &str, choices: &[(&str, T)]) -> Result<T, String> {
    match p.get(key) {
        None => Ok(choices[0].1),
        Some(v) => v
            .as_str()
            .and_then(|s| choices.iter().find(|c| c.0 == s))
            .map(|c| c.1)
            .ok_or_else(|| {
                let names: Vec<String> = choices.iter().map(|c| format!("\"{}\"", c.0)).collect();
                format!("[clouds] {key} = {v}: expected {}", names.join(" or "))
            }),
    }
}

/// The model step over the memory time of `[clouds] <key>` (a duration); None without the key.
fn step_over(p: &toml::Table, key: &str, env: &RadiationEnv) -> Result<Option<f64>, String> {
    let Some(v) = p.get(key) else {
        return Ok(None);
    };
    let d: crate::config::Duration = v
        .as_str()
        .ok_or_else(|| format!("[clouds] {key} must be a duration string, e.g. \"2h\""))?
        .parse()
        .map_err(|e| format!("[clouds] {key}: {e}"))?;
    if d.seconds() <= 0.0 {
        return Err(format!("[clouds] {key} must be > 0"));
    }
    if env.step <= 0.0 {
        return Err(format!("[clouds] {key} needs the model step"));
    }
    Ok(Some(env.step / d.seconds()))
}

pub(crate) fn diagnostic_clouds(
    p: &toml::Table,
    moisture: Option<&Condensable>,
    env: &RadiationEnv,
) -> Result<(DiagnosticClouds, CloudOpticsParams), String> {
    check_keys("[clouds]", p, CLOUD_KEYS)?;
    let cond = moisture.ok_or("[clouds] needs a [moisture] block")?;
    let d = DiagnosticClouds::new(cond.clone());
    let c = DiagnosticClouds {
        rh_crit_surface: num(p, "rh_crit_surface", d.rh_crit_surface)?,
        rh_crit_upper: num(p, "rh_crit_upper", d.rh_crit_upper)?,
        rh_crit_exponent: num(p, "rh_crit_exponent", d.rh_crit_exponent)?,
        conv_coef: num(p, "conv_coef", d.conv_coef)?,
        conv_max: num(p, "conv_max", d.conv_max)?,
        water_ratio: num(p, "water_ratio", d.water_ratio)?,
        water_max: num(p, "water_max", d.water_max)?,
        sigma_min: num(p, "sigma_min", d.sigma_min)?,
        freeze_dry_q: num(p, "freeze_dry_q", d.freeze_dry_q)?,
        freeze_dry_min: num(p, "freeze_dry_min", d.freeze_dry_min)?,
        freeze_dry_pressure: num(p, "freeze_dry_pressure", d.freeze_dry_pressure)?,
        cre_split: boolean(p, "cre_split", false)?,
        cre_split_low_sigma: num(p, "cre_split_low_sigma", 0.0)?,
        // the weight of the newest step in the running mean of the convective rain; 0 = off
        conv_probe: step_over(p, "conv_probe", env)?.map_or(0.0, |x| x.min(1.0)),
        conv_rain_memory: step_over(p, "conv_rain_memory", env)?.map_or(0.0, |x| 1.0 - (-x).exp()),
        low_cloud: choice(
            p,
            "low_cloud",
            &[("slingo_lts", LowCloud::SlingoLts), ("rh", LowCloud::Rh)],
        )?,
        low_sigma: num(p, "low_sigma", d.low_sigma)?,
        low_omega: num(p, "low_omega", d.low_omega)?,
        inv_pressure: num(p, "inv_pressure", d.inv_pressure)?,
        lts_slope: num(p, "lts_slope", d.lts_slope)?,
        lts_intercept: num(p, "lts_intercept", d.lts_intercept)?,
        low_thickness: num(p, "low_thickness", d.low_thickness)?,
        low_thickness_pressure: num(p, "low_thickness_pressure", d.low_thickness_pressure)?,
        ..d
    };
    if c.low_cloud != LowCloud::SlingoLts {
        if let Some(k) = LTS_LOW_KEYS.iter().find(|k| p.contains_key(**k)) {
            return Err(format!("[clouds] {k} needs low_cloud = \"slingo_lts\""));
        }
    }
    if c.lts_slope.is_nan() || c.lts_slope < 0.0 || c.lts_intercept.is_nan() {
        return Err("[clouds] lts_slope must be ≥ 0 and lts_intercept a number".into());
    }
    if !(0.0..=1.0).contains(&c.low_sigma) {
        return Err("[clouds] low_sigma must be in [0, 1]".into());
    }
    for (k, v) in [("low_omega", c.low_omega), ("inv_pressure", c.inv_pressure)] {
        if v.is_nan() || v <= 0.0 {
            return Err(format!("[clouds] {k} must be > 0"));
        }
    }
    if c.low_thickness.is_nan() || c.low_thickness < 0.0 {
        return Err("[clouds] low_thickness must be ≥ 0 (m; 0 = off)".into());
    }
    if c.low_thickness_pressure.is_nan() || c.low_thickness_pressure <= 0.0 {
        return Err("[clouds] low_thickness_pressure must be > 0".into());
    }
    if p.contains_key("low_thickness_pressure") && c.low_thickness <= 0.0 {
        return Err("[clouds] low_thickness_pressure needs low_thickness > 0".into());
    }
    for (k, v) in [
        ("rh_crit_surface", c.rh_crit_surface),
        ("rh_crit_upper", c.rh_crit_upper),
    ] {
        if !(0.0..1.0).contains(&v) {
            return Err(format!("[clouds] {k} must be in [0, 1)"));
        }
    }
    for (k, v) in [
        ("conv_coef", c.conv_coef),
        ("conv_max", c.conv_max),
        ("water_ratio", c.water_ratio),
        ("water_max", c.water_max),
        ("freeze_dry_q", c.freeze_dry_q),
        ("freeze_dry_min", c.freeze_dry_min),
    ] {
        if v.is_nan() || v < 0.0 {
            return Err(format!("[clouds] {k} must be ≥ 0"));
        }
    }
    if !(0.0..=1.0).contains(&c.cre_split_low_sigma) {
        return Err("[clouds] cre_split_low_sigma must be in [0, 1]".into());
    }
    if c.cre_split_low_sigma > 0.0 && !c.cre_split {
        return Err("[clouds] cre_split_low_sigma needs cre_split = true".into());
    }
    if c.conv_probe > 0.0 && !c.cre_split {
        return Err("[clouds] conv_probe needs cre_split = true".into());
    }
    if c.conv_rain_memory > 0.0 {
        if c.conv_probe > 0.0 {
            return Err("[clouds] conv_rain_memory cannot be combined with conv_probe".into());
        }
        log::warn!("[clouds] conv_rain_memory: experimental, not accepted");
    }
    if c.conv_max > 1.0 {
        return Err("[clouds] conv_max must be ≤ 1".into());
    }
    let optics = CloudOpticsParams::new(
        num(p, "r_liquid", R_LIQUID_DEFAULT)?,
        num(p, "r_ice", 30.0)?,
        num(p, "k_lw_liquid", 0.090361)?,
        &env.spectrum,
    );
    Ok((c, optics))
}
