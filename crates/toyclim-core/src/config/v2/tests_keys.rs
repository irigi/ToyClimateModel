//! Case-fidelity keys of the owner decision on questions 39 and 42 (2026-12-15, ruling 6), each
//! off by default: B6 `[surface] ice_snow_albedo`, B8a `[orbit] p2_insolation`, B8d
//! `[boundary_layer] z0_ocean`, B9 `[surface] geography = "all_land"`. Rules written before the
//! code. The off state of each is checked bitwise in its module (`albedo.rs`, `orbit.rs`,
//! `surface_flux.rs`) and on whole runs by `scripts/regress --against` (docs/progress.md).

use crate::config::Config;
use crate::model::Model;

fn base(extra: &str) -> String {
    format!(
        r#"
schema = 2
model = "primitive"
truncation = 21
levels = "L26"
length = "1day"
output_every = "1day"
initial_condition = {{ case = "jw06" }}
[moisture]
condensable = "water"
[radiation]
scheme = "semigray"
[clouds]
scheme = "diagnostic"
[boundary_layer]
scheme = "kprofile"
{extra}
"#
    )
}

const SUN: &str = r#"
[star]
t_eff = 5772.0
luminosity = 0.99927
mass = 1.0
[planet]
preset = "earth"
rotation_factor = 1.0
[atmosphere]
surface_pressure = 1.0e5
composition = { N2 = 0.7808, O2 = 0.2095, Ar = 0.0093, CO2 = 400e-6 }
"#;

fn ks15_orbit(extra: &str) -> String {
    format!(
        "{SUN}[orbit]\nsemi_major_axis = 1.0\neccentricity = 0.0\nobliquity = 0.0\nspin = \"free\"\n\
         diurnal = false\ninstellation = 1360.0\n{extra}\n[surface]\ngeography = \"aquaplanet\"\n"
    )
}

/// B8a. Rule: `p2_insolation = 1.2` reaches the model's orbit as Some(1.2) and the model's
/// insolation is (S0/4)(1 + 0.3) at the equator; absent, the orbit carries None. It is refused
/// with a diurnal cycle, an obliquity, an eccentricity, a synchronous spin, or Δs outside
/// [0, 2] (the pole flux (S0/4)(1 − Δs/2) must not be negative).
#[test]
fn p2_insolation_key() {
    let c = Config::parse(&base(&ks15_orbit("p2_insolation = 1.2"))).unwrap();
    let m = crate::primitive::from_config(&c).unwrap();
    let o = m.orbit.as_ref().unwrap();
    assert_eq!(o.p2_insolation, Some(1.2));
    let s = o.sun(0.0);
    assert!((o.insolation(&s, 0.0, 0.0) / (340.0 * 1.3) - 1.0).abs() < 1e-12);
    let off = Config::parse(&base(&ks15_orbit(""))).unwrap();
    let m = crate::primitive::from_config(&off).unwrap();
    assert_eq!(m.orbit.as_ref().unwrap().p2_insolation, None);
    for bad in [
        ks15_orbit("p2_insolation = 1.2").replace("diurnal = false", "diurnal = true"),
        ks15_orbit("p2_insolation = 1.2").replace("obliquity = 0.0", "obliquity = 23.4"),
        ks15_orbit("p2_insolation = 1.2").replace("eccentricity = 0.0", "eccentricity = 0.1"),
        ks15_orbit("p2_insolation = 1.2")
            .replace("spin = \"free\"", "spin = \"synchronous\"")
            .replace("diurnal = false\n", ""),
        ks15_orbit("p2_insolation = 2.5"),
        ks15_orbit("p2_insolation = -0.1"),
    ] {
        let built = Config::parse(&base(&bad))
            .ok()
            .and_then(|c| crate::primitive::from_config(&c).ok());
        assert!(built.is_none(), "accepted:\n{bad}");
    }
}

/// B8d. Rule: `[boundary_layer] z0_ocean = [5e-3, 1e-5]` gives the K-profile scheme exactly
/// those lengths; absent gives None; a non-positive length or a list that is not two numbers is
/// refused.
#[test]
fn z0_ocean_key() {
    let mut t = toml::Table::new();
    let k = crate::physics::kprofile(&t).unwrap();
    assert_eq!(k.exchange.z0_ocean, None);
    t.insert(
        "z0_ocean".into(),
        toml::Value::try_from([5e-3, 1e-5]).unwrap(),
    );
    let k = crate::physics::kprofile(&t).unwrap();
    assert_eq!(k.exchange.z0_ocean, Some([5e-3, 1e-5]));
    for bad in [
        toml::Value::try_from([5e-3, 0.0]).unwrap(),
        toml::Value::try_from([-1e-3, 1e-5]).unwrap(),
        toml::Value::try_from([5e-3]).unwrap(),
        toml::Value::Float(5e-3),
    ] {
        t.insert("z0_ocean".into(), bad.clone());
        assert!(crate::physics::kprofile(&t).is_err(), "accepted {bad:?}");
    }
    // through a whole case
    let c = Config::parse(&base(
        "z0_ocean = [5e-3, 1e-5]\n[surface]\ngeography = \"aquaplanet\"\n",
    ))
    .unwrap();
    assert!(crate::primitive::from_config(&c).is_ok());
}

/// B6. Rule: `[surface] ice_snow_albedo` = a number a gives [a, a], a pair gives the two
/// bands; absent gives None; a value outside [0, 1] is refused.
#[test]
fn ice_snow_albedo_key() {
    let fixed = |extra: &str| -> Result<Option<[f64; 2]>, String> {
        let c = Config::parse(&base(&format!(
            "[surface]\ngeography = \"aquaplanet\"\n{extra}"
        )))
        .map_err(|e| e.to_string())?;
        let m = crate::primitive::from_config(&c)?;
        Ok(m.surface.as_ref().unwrap().params.albedo.ice_snow_fixed)
    };
    assert_eq!(fixed("").unwrap(), None);
    assert_eq!(fixed("ice_snow_albedo = 0.25").unwrap(), Some([0.25, 0.25]));
    assert_eq!(
        fixed("ice_snow_albedo = [0.67, 0.3]").unwrap(),
        Some([0.67, 0.3])
    );
    for bad in [
        "ice_snow_albedo = 1.2",
        "ice_snow_albedo = [0.5, -0.1]",
        "ice_snow_albedo = [0.5]",
    ] {
        assert!(fixed(bad).is_err(), "accepted {bad}");
    }
}

/// `[surface] ice_albedo` and `snow_albedo`: each sets its own cold value and nothing else, a
/// number stands for both bands; absent keys leave the CAM6 values and don't appear in the
/// config echo; refused outside [0, 1] and together with `ice_snow_albedo`.
#[test]
fn ice_and_snow_albedo_keys() {
    let parse = |extra: &str| {
        Config::parse(&base(&format!(
            "[surface]\ngeography = \"aquaplanet\"\n{extra}"
        )))
        .map_err(|e| e.to_string())
    };
    let cold = |extra: &str| -> Result<([f64; 2], [f64; 2]), String> {
        let m = crate::primitive::from_config(&parse(extra)?)?;
        let a = &m.surface.as_ref().unwrap().params.albedo;
        assert_eq!(a.ice_snow_fixed, None);
        assert_eq!((a.ice_melt, a.snow_melt), ([0.075, 0.075], [0.10, 0.15]));
        Ok((a.ice_dry, a.snow_dry))
    };
    let (ice, snow) = ([0.73, 0.33], [0.96, 0.68]);
    assert_eq!(cold("").unwrap(), (ice, snow));
    let echo = serde_json::to_string(&parse("").unwrap()).unwrap();
    assert!(!echo.contains("ice_albedo") && !echo.contains("snow_albedo"));
    let (i, s) = (
        "ice_albedo = [0.67, 0.30]\n",
        "snow_albedo = [0.80, 0.68]\n",
    );
    assert_eq!(cold(i).unwrap(), ([0.67, 0.30], snow));
    assert_eq!(cold(s).unwrap(), (ice, [0.80, 0.68]));
    assert_eq!(cold(&format!("{i}{s}")).unwrap().0, [0.67, 0.30]);
    assert_eq!(cold("snow_albedo = 0.5").unwrap().1, [0.5, 0.5]);
    for bad in [
        "ice_albedo = 1.2".to_string(),
        "snow_albedo = [0.5, -0.1]".to_string(),
        "snow_albedo = [0.5]".to_string(),
        format!("ice_snow_albedo = 0.25\n{i}"),
        format!("ice_snow_albedo = 0.25\n{s}"),
    ] {
        assert!(cold(&bad).is_err(), "accepted {bad}");
    }
}

/// B9. Rule: `geography = "all_land"` makes every cell land (fraction exactly 1), leaves the
/// surface geopotential and the initial surface pressure as the aquaplanet's (bitwise; first
/// written as "Φ_s exactly 0", which the jw06 start does not have even on the aquaplanet), and a 2-day run stays finite with the land state evolving; it is refused with an
/// ocean model that needs sea (`wind_driven`, `prescribed`).
#[test]
fn all_land_geography() {
    let land = Config::parse(&base("[surface]\ngeography = \"all_land\"\n")).unwrap();
    let sea = Config::parse(&base("[surface]\ngeography = \"aquaplanet\"\n")).unwrap();
    let mut m = crate::primitive::from_config(&land).unwrap();
    let a = crate::primitive::from_config(&sea).unwrap();
    let s = m.surface.as_ref().unwrap();
    assert!(s.land_fraction.iter().all(|&f| f == 1.0));
    // corrected after the first run (rule's set-up, not the criterion): the jw06 start has a
    // Φ_s of its own (aquaplanet too), so "no orography added" is Φ_s bitwise the aquaplanet's
    assert_eq!(format!("{:?}", m.phis_grid), format!("{:?}", a.phis_grid));
    assert_eq!(format!("{:?}", m.phis), format!("{:?}", a.phis));
    assert_eq!(format!("{:?}", m.curr.lnps), format!("{:?}", a.curr.lnps));
    let soil0 = s.soil_t[0][0];
    for _ in 0..(2 * 72) {
        m.step();
    }
    let s = m.surface.as_ref().unwrap();
    assert!(s.soil_t.iter().all(|t| t[0].is_finite()));
    assert!(s.soil_t[0][0] != soil0);
    for ocean in [
        "model = \"wind_driven\"",
        "model = \"prescribed\"\nsst = \"x.npy\"",
    ] {
        let bad = base(&format!(
            "[surface]\ngeography = \"all_land\"\n[surface.ocean]\n{ocean}\n"
        ));
        let built = Config::parse(&bad)
            .ok()
            .and_then(|c| crate::primitive::from_config(&c).ok());
        assert!(built.is_none(), "accepted:\n{bad}");
    }
}
