//! The idealized scheme bundles of `[forcing] type = ...` (Held–Suarez, tidally locked, TJ16
//! moist Held–Suarez, the schema-1 gray aquaplanet alias) and the simplified Betts–Miller
//! builder shared with the world physics. Moved unchanged from `physics/mod.rs` (cleanup of
//! 2026-12-05).

use super::*;

fn damping(t: &toml::Table) -> Result<Damping, String> {
    let d = Damping::default();
    Ok(Damping {
        kf: rate(t, "tau_friction", d.kf)?,
        ka: rate(t, "tau_free", d.ka)?,
        ks: rate(t, "tau_surface", d.ks)?,
        sigma_b: num(t, "sigma_b", d.sigma_b)?,
    })
}

const HS_KEYS: &[&str] = &[
    "type",
    "tau_friction",
    "tau_free",
    "tau_surface",
    "sigma_b",
    "delta_ty",
    "delta_theta_z",
    "t_surface",
    "t_min",
    "p0",
];
const TL_KEYS: &[&str] = &["t_night", "delta_td", "substellar_lon"];
const TJ16_KEYS: &[&str] = &[
    "c_h",
    "c_e",
    "sst_delta",
    "sst_min",
    "sst_width",
    "sst_uniform",
    "p_pbl",
    "p_strato",
    "convection",
    "tau_convection",
    "rh_convection",
    "deep_requires_pt",
    "deep_closure",
    "bl_trigger_rh",
    "release_cape",
];
const GRAY_FORCING_KEYS: &[&str] = &[
    "type",
    "tau_eq",
    "tau_pole",
    "latitude_dependence",
    "f_linear",
    "tau_q",
    "tau_sw",
    "albedo",
    "sst_uniform",
    "convection",
    "tau_convection",
    "rh_convection",
    "clouds",
    "cloud_rh_crit",
    "cloud_sw_reflect",
    "cloud_lw_tau",
];

/// Shallow convection: Frierson's (2007) "shallower" or "qref" scheme with
/// `shallow = "shallower" | "qref"`; off by default (`"none"`). It was the default for `[convection] scheme = "sbm"` on 2026-11-21
/// and was switched off on 2026-11-22 after the untuned scores (P4 question 13: APE T21
/// Hadley cell 16.3 → 4.9 ×10¹⁰ kg s⁻¹, Earth zonal precipitation correlation
/// 0.82 → 0.66). The SPEC.md §9.4.4 shallow-convection gap stays open.
pub(super) fn sbm(
    cond: &Condensable,
    t: &toml::Table,
    tau_key: &str,
    rh_key: &str,
) -> Result<SimplifiedBettsMiller, String> {
    let shallow = match t.get("shallow") {
        None => Shallow::None,
        Some(v) => match v.as_str() {
            Some("shallower") => Shallow::Shallower,
            Some("qref") => Shallow::Qref,
            Some("none") => Shallow::None,
            _ => {
                return Err(format!(
                    "[convection] shallow = {v}: expected \"shallower\", \"qref\" or \"none\""
                ))
            }
        },
    };
    let deep_requires_pt = boolean(t, "deep_requires_pt", true)?;
    let deep_closure = match t.get("deep_closure") {
        None => DeepClosure::ShiftT,
        Some(v) => match v.as_str() {
            Some("shift_t") => DeepClosure::ShiftT,
            Some("lengthen_tau_q") if deep_requires_pt => DeepClosure::LengthenTauQ,
            Some("lengthen_tau_q") => {
                // P_T <= 0 leaves no positive time scale for the humidity
                return Err("[convection] deep_closure = \"lengthen_tau_q\" needs \
                            deep_requires_pt = true"
                    .into());
            }
            _ => {
                return Err(format!(
                    "[convection] deep_closure = {v}: expected \"shift_t\" or \"lengthen_tau_q\""
                ))
            }
        },
    };
    let keep = num(t, "keep_lowest", 0.0)?;
    if keep < 0.0 || keep.fract() != 0.0 {
        return Err(format!(
            "[convection] keep_lowest = {keep}: expected 0, 1, 2, ..."
        ));
    }
    if keep > 0.0 && shallow != Shallow::None {
        return Err("[convection] keep_lowest needs shallow = \"none\"".into());
    }
    let release = num(t, "release_cape", 0.0)?;
    if !(release.is_finite() && release >= 0.0) {
        return Err(format!(
            "[convection] release_cape = {release}: expected 0 (off) or a CAPE in J/kg"
        ));
    }
    if release > 0.0 && keep > 0.0 {
        // the release mixes down to the surface; keep_lowest is a diagnostic switch
        return Err("[convection] release_cape cannot be combined with keep_lowest".into());
    }
    let cloud_top = match t.get("cloud_top") {
        None => CloudTop::Scan,
        Some(v) => match v.as_str() {
            Some("scan") => CloudTop::Scan,
            Some("most_buoyancy") => CloudTop::MostBuoyancy,
            _ => {
                return Err(format!(
                    "[convection] cloud_top = {v}: expected \"scan\" or \"most_buoyancy\""
                ))
            }
        },
    };
    if cloud_top == CloudTop::MostBuoyancy {
        if shallow != Shallow::None || keep > 0.0 || release > 0.0 {
            // none of them is defined for a part of a layer
            return Err(
                "[convection] cloud_top = \"most_buoyancy\" needs shallow = \"none\", \
                        keep_lowest = 0 and release_cape = 0"
                    .into(),
            );
        }
        log::warn!("[convection] cloud_top = \"most_buoyancy\": experimental, not accepted");
    }
    Ok(SimplifiedBettsMiller {
        cond: cond.clone(),
        tau: 1.0 / rate(t, tau_key, 1.0 / 7200.0)?,
        rh_ref: num(t, rh_key, 0.7)?,
        shallow,
        deep_closure,
        deep_requires_pt,
        keep_lowest: keep as usize,
        release_cape: release,
        exit_probe: boolean(t, "exit_probe", false)?,
        cloud_top,
        bl_trigger_rh: {
            let r = num(t, "bl_trigger_rh", 0.85)?;
            if !(0.0..1.0).contains(&r) {
                return Err(format!(
                    "[convection] bl_trigger_rh = {r}: expected 0 (off) or 0 < x < 1"
                ));
            }
            r
        },
        substeps: 1,
    })
}

/// Build the idealized bundle named in the `[forcing]` block (none → adiabatic).
///
/// `type = "held_suarez"`: optional `delta_ty`, `delta_theta_z`, `t_surface`, `t_min`,
/// `p0` and damping times `tau_friction` (1 day), `tau_free` (40 days), `tau_surface`
/// (4 days), `sigma_b` (0.7).
/// `type = "tidally_locked"`: as above plus `t_night` (250 K), `delta_td` (70 K),
/// `substellar_lon` (degrees, default 180).
///
/// `type = "moist_held_suarez"` (Thatcher & Jablonowski 2016): Held–Suarez with
/// `t_surface` = 294 K and `delta_ty` = 65 K by default, large-scale condensation,
/// surface fluxes (`c_h`, `c_e` = 0.0044; SST `sst_delta` 29 K, `sst_min` 271 K,
/// `sst_width` 26° or `sst_uniform`) and boundary-layer mixing (`p_pbl` 850 hPa,
/// `p_strato` 100 hPa), sequential in the paper's order. Needs a `[moisture]` block.
/// Optional `convection = "sbm"` (simplified Betts–Miller, `tau_convection` 2 h,
/// `rh_convection` 0.7; before the condensation, TJ16 Sect. 6.1); `deep_requires_pt` and
/// `bl_trigger_rh` as in `[convection]`, with the model defaults (P5 freeze, 2026-12-03).
///
/// `type = "gray_aquaplanet"` (schema 1): an alias for the world physics with gray
/// radiation (`tau_eq`, `tau_pole`, `f_linear`, `tau_q`, `tau_sw`, `albedo`, `sst_uniform`),
/// the K-profile boundary layer, SBM (`convection`, `tau_convection`, `rh_convection`) and the
/// experimental clouds (`clouds = true`, `cloud_rh_crit`, `cloud_sw_reflect`,
/// `cloud_lw_tau`). Needs a `[surface]`.
pub fn build(
    forcing: Option<&toml::Table>,
    planet: &Planet,
    moisture: Option<&Condensable>,
) -> Result<Schemes, String> {
    let Some(f) = forcing else {
        return Ok(Vec::new());
    };
    let kind = f.get("type").and_then(|v| v.as_str()).unwrap_or("none");
    let p0 = |f: &toml::Table| num(f, "p0", planet.p0);
    match kind {
        "none" => {
            check_keys("[forcing]", f, &["type"])?;
            Ok(Vec::new())
        }
        "held_suarez" => {
            check_keys("[forcing]", f, HS_KEYS)?;
            let d = HeldSuarez::default();
            Ok(vec![Box::new(HeldSuarez {
                damping: damping(f)?,
                delta_ty: num(f, "delta_ty", d.delta_ty)?,
                delta_theta_z: num(f, "delta_theta_z", d.delta_theta_z)?,
                t_surface: num(f, "t_surface", d.t_surface)?,
                t_min: num(f, "t_min", d.t_min)?,
                p0: p0(f)?,
            })])
        }
        "tidally_locked" => {
            check_keys("[forcing]", f, &[HS_KEYS, TL_KEYS].concat())?;
            let d = TidallyLocked::default();
            Ok(vec![Box::new(TidallyLocked {
                damping: damping(f)?,
                t_night: num(f, "t_night", d.t_night)?,
                delta_td: num(f, "delta_td", d.delta_td)?,
                delta_theta_z: num(f, "delta_theta_z", d.delta_theta_z)?,
                t_min: num(f, "t_min", d.t_min)?,
                p0: p0(f)?,
                substellar_lon: num(f, "substellar_lon", 180.0)?.to_radians(),
            })])
        }
        "moist_held_suarez" => {
            check_keys("[forcing]", f, &[HS_KEYS, TJ16_KEYS].concat())?;
            let cond = &moisture
                .ok_or("forcing moist_held_suarez needs a [moisture] block")?
                .without_fusion();
            let d = HeldSuarez::default();
            let c_e = num(f, "c_e", 0.0044)?;
            let sst = match f.get("sst_uniform") {
                Some(_) => SurfaceTemperature::Uniform(num(f, "sst_uniform", 300.0)?),
                None => SurfaceTemperature::Gaussian {
                    delta_t: num(f, "sst_delta", 29.0)?,
                    t_min: num(f, "sst_min", 271.0)?,
                    width: num(f, "sst_width", 26.0)?.to_radians(),
                },
            };
            let mut schemes: Schemes = Vec::new();
            match f.get("convection").and_then(|v| v.as_str()).unwrap_or("none") {
                "none" => {}
                "sbm" | "simplified_betts_miller" => {
                    schemes.push(Box::new(sbm(cond, f, "tau_convection", "rh_convection")?))
                }
                other => return Err(format!("unknown convection {other:?} (none, sbm)")),
            }
            schemes.push(Box::new(LargeScaleCondensation { cond: cond.clone() }));
            schemes.push(Box::new(Tj16SurfaceFluxes {
                cond: cond.clone(),
                sst,
                c_h: num(f, "c_h", 0.0044)?,
                c_e,
            }));
            schemes.push(Box::new(Tj16BoundaryLayer {
                c_e,
                p_pbl: num(f, "p_pbl", 85000.0)?,
                p_strato: num(f, "p_strato", 10000.0)?,
                p0: p0(f)?,
            }));
            schemes.push(Box::new(HeldSuarez {
                damping: damping(f)?,
                delta_ty: num(f, "delta_ty", 65.0)?,
                delta_theta_z: num(f, "delta_theta_z", d.delta_theta_z)?,
                t_surface: num(f, "t_surface", 294.0)?,
                t_min: num(f, "t_min", d.t_min)?,
                p0: p0(f)?,
            }));
            Ok(schemes)
        }
        "gray_aquaplanet" => {
            for k in f.keys() {
                if !GRAY_FORCING_KEYS.contains(&k.as_str()) {
                    return Err(format!(
                        "forcing key {k:?} is not used by gray_aquaplanet any more: the \
                         prototype TJ16 boundary layer and Rayleigh drag were replaced by \
                         the K-profile boundary layer in P1 (known keys: {GRAY_FORCING_KEYS:?})"
                    ));
                }
            }
            let cond = moisture.ok_or("forcing gray_aquaplanet needs a [moisture] block")?;
            let mut rad = toml::Table::new();
            // an Earth-like idealized bundle: the Earth-shaped τ₀(φ) unless switched off
            rad.insert(
                "latitude_dependence".into(),
                f.get("latitude_dependence")
                    .cloned()
                    .unwrap_or(toml::Value::Boolean(true)),
            );
            for (from, to) in [
                ("tau_eq", "tau_eq"),
                ("tau_pole", "tau_pole"),
                ("f_linear", "f_linear"),
                ("tau_q", "tau_q"),
                ("tau_sw", "tau_sw"),
                ("albedo", "albedo"),
                ("sst_uniform", "t_surface_default"),
            ] {
                if let Some(v) = f.get(from) {
                    rad.insert(to.into(), v.clone());
                }
            }
            let mut conv = toml::Table::new();
            for (from, to) in [("tau_convection", "tau"), ("rh_convection", "rh_ref")] {
                if let Some(v) = f.get(from) {
                    conv.insert(to.into(), v.clone());
                }
            }
            let mut clouds = toml::Table::new();
            for (from, to) in [
                ("cloud_rh_crit", "rh_crit"),
                ("cloud_sw_reflect", "sw_reflect"),
                ("cloud_lw_tau", "lw_tau"),
            ] {
                if let Some(v) = f.get(from) {
                    clouds.insert(to.into(), v.clone());
                }
            }
            let pc = PhysicsConfig {
                radiation: SchemeConfig::new("gray", rad),
                boundary_layer: SchemeConfig::new("kprofile", toml::Table::new()),
                convection: Some(SchemeConfig::new(
                    f.get("convection").and_then(|v| v.as_str()).unwrap_or("sbm"),
                    conv,
                )),
                condensation: None,
                clouds: boolean(f, "clouds", false)?
                    .then(|| SchemeConfig::new("rh_prototype", clouds)),
            };
            build_world(&pc, None, Some(cond), &RadiationEnv::default())
        }
        other => Err(format!(
            "unknown forcing type {other:?} (none, held_suarez, tidally_locked, moist_held_suarez, gray_aquaplanet)"
        )),
    }
}
