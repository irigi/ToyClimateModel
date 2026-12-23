//! Case-fidelity keys for published idealized set-ups (coordinator ruling on question 231,
//! 2026-12-22): `[moisture] phases`, `[moisture] saturation = "liquid_exact"`, `[radiation]
//! sw_path`, `[convection] deep_closure`. For each: energy and water conservation of every
//! scheme and the chain in one column (SPEC.md §9.5.1), the effect the key names, bitwise
//! equality of the named default and the absent key, and the refused combinations.

use super::*;

const DRY_LAND: &str = include_str!("../../../../cases/scm/dry_land_diurnal.toml");
const OCEAN: &str = include_str!("../../../../cases/scm/ocean_diurnal.toml");
const ICE: &str = include_str!("../../../../cases/scm/sea_ice.toml");

const ALL: [(&str, &str); 4] = [
    ("[moisture]", "phases = \"vapour_liquid\""),
    ("[moisture]", "saturation = \"liquid_exact\""),
    ("[radiation]", "sw_path = \"vertical\""),
    ("[convection]", "deep_closure = \"lengthen_tau_q\""),
];

/// `text` with every `(block, line)` put at the top of its block.
fn with(text: &str, keys: &[(&str, &str)]) -> String {
    keys.iter().fold(text.to_string(), |t, (block, line)| {
        assert!(t.contains(&format!("{block}\n")), "{block}");
        t.replace(&format!("{block}\n"), &format!("{block}\n{line}\n"))
    })
}

fn land_text() -> String {
    DRY_LAND.replace("beta = 0.0", "beta = 0.5").replace(
        "[convection]\nscheme = \"dry\"",
        "[convection]\nscheme = \"sbm\"\n\n[moisture]\ncondensable = \"water\"",
    )
}

/// An ocean column under air at 255 K near the surface.
fn cold_ocean_text() -> String {
    OCEAN.replace("t_air = 300.0", "t_air = 255.0")
}

fn build(text: &str) -> Result<Scm, String> {
    Scm::from_config(&Config::parse(text).map_err(|e| e.to_string())?)
}

/// A column that starts at the relative humidity `rh` of its own saturation rule.
fn moist(text: &str, rh: f64) -> Scm {
    let mut s = build(text).unwrap();
    let c = s.cond.clone().unwrap();
    for k in 0..s.state.nlev {
        s.state.q[k] = rh * c.qsat(&s.planet, s.state.t[k], s.p[k]);
    }
    s
}

fn columns(keys: &[(&str, &str)]) -> Vec<(&'static str, Scm)> {
    vec![
        ("moist_land", moist(&with(&land_text(), keys), 0.95)),
        ("warm_ocean", moist(&with(OCEAN, keys), 0.95)),
        ("cold_ocean", moist(&with(&cold_ocean_text(), keys), 1.1)),
    ]
}

/// Two days, each scheme alone and then the chain in every step: closure to SPEC.md §9.5.1.
/// Returns the sums of the named diagnostics over the steps of the chain.
fn conserve(name: &str, s: &mut Scm, sums: &[&str]) -> Vec<f64> {
    let mut out = vec![0.0; sums.len()];
    for step in 0..96 {
        for i in 0..=s.schemes.len() {
            let r = if i < s.schemes.len() {
                s.step_with(&[i])
            } else {
                s.step()
            };
            assert!(
                r.energy_residual.abs() < 1e-6 && r.water_residual.abs() < 1e-9,
                "{name} step {step} scheme {i}: energy {:.3e} W/m2, water {:.3e} kg/m2/s",
                r.energy_residual,
                r.water_residual
            );
            if i == s.schemes.len() {
                for (o, d) in out.iter_mut().zip(sums) {
                    *o += r.diag[s.diag_index(d).unwrap()];
                }
            }
        }
    }
    out
}

/// Each key alone and all four together conserve energy and water in a moist land column, a
/// warm ocean column and a cold, supersaturated ocean column; every column rains.
#[test]
fn each_key_conserves_energy_and_water() {
    let mut sets: Vec<Vec<(&str, &str)>> = ALL.iter().map(|k| vec![*k]).collect();
    sets.push(ALL.to_vec());
    for keys in sets {
        for (name, mut s) in columns(&keys) {
            let d = conserve(name, &mut s, &["precip_ls", "precip_conv"]);
            assert!(d[0] + d[1] > 0.0, "{name} {keys:?} rains");
        }
    }
}

/// With `phases = "vapour_liquid"` the cold column makes no snow and has no heat of fusion,
/// also at the surface; the same column with ice snows.
#[test]
fn no_ice_phase_means_no_snow() {
    let text = cold_ocean_text();
    let mut ice = moist(
        &with(&text, &[("[moisture]", "saturation = \"liquid\"")]),
        1.1,
    );
    let mut liq = moist(&with(&text, &ALL[..1]), 1.1);
    assert_eq!(liq.cond.as_ref().unwrap().latent_heat_fusion, 0.0);
    assert_eq!(liq.surface.params.lf, 0.0);
    assert!(!liq.cond.as_ref().unwrap().ifs_mixed);
    assert!(conserve("ice", &mut ice, &["prsn"])[0] > 0.0);
    let d = conserve("liquid", &mut liq, &["prsn", "melt", "precip_ls"]);
    assert_eq!(d[..2], [0.0, 0.0]);
    assert!(d[2] > 0.0);
}

/// The named defaults give bitwise the column of the absent keys.
#[test]
fn named_defaults_are_bitwise_the_absent_keys() {
    let defaults = [
        ("[moisture]", "phases = \"vapour_liquid_ice\""),
        ("[radiation]", "sw_path = \"slant\""),
        ("[convection]", "deep_closure = \"shift_t\""),
    ];
    for ((name, mut a), (_, mut b)) in columns(&[]).into_iter().zip(columns(&defaults)) {
        for _ in 0..96 {
            a.step();
            b.step();
        }
        let bits = |v: &[f64]| v.iter().map(|x| x.to_bits()).collect::<Vec<_>>();
        assert_eq!(bits(&a.state.t), bits(&b.state.t), "{name} T");
        assert_eq!(bits(&a.state.q), bits(&b.state.q), "{name} q");
    }
}

/// Contradictory settings are refused when the configuration is loaded.
#[test]
fn contradictions_are_refused() {
    let liq = ALL[0];
    let bad = [
        with(OCEAN, &[liq, ("[moisture]", "saturation = \"ifs_mixed\"")]),
        with(ICE, &[liq]),
        with(OCEAN, &[("[moisture]", "phases = \"ice\"")]),
        with(OCEAN, &[("[radiation]", "sw_path = \"up\"")]),
        with(OCEAN, &[("[radiation]", "sw_path = 1")]),
        with(OCEAN, &[("[convection]", "deep_closure = \"none\"")]),
        with(
            OCEAN,
            &[ALL[3], ("[convection]", "deep_requires_pt = false")],
        ),
        // the semi-gray scheme has its own beam geometry
        with(OCEAN, &[ALL[2]])
            .replace("scheme = \"gray\"", "scheme = \"semigray\"")
            .replace("latitude_dependence = true\n", ""),
    ];
    for t in &bad {
        assert!(build(t).is_err(), "accepted:\n{t}");
    }
    assert!(build(&with(OCEAN, &ALL)).is_ok());
    // the 3-D surface block: sea ice, on by default there, must be switched off by name
    const MS10: &str =
        include_str!("../../../../cases/bench/merlis_schneider2010/ms10_fast_lwms_t21.toml");
    let no_ice = with(MS10, &ALL[..1]);
    assert!(Config::parse(&no_ice).is_ok());
    let sea_ice = no_ice.replace("enabled = false", "enabled = true");
    assert_ne!(sea_ice, no_ice);
    let e = Config::parse(&sea_ice).unwrap_err().to_string();
    assert!(e.contains("no ice phase"), "{e}");
}

/// A restart with snow or sea ice is refused by a run without an ice phase, and loads otherwise.
#[test]
fn restart_with_ice_is_refused() {
    use crate::model::Model;
    const MS10: &str =
        include_str!("../../../../cases/bench/merlis_schneider2010/ms10_fast_lwms_t21.toml");
    let model = |text: &str| crate::primitive::from_config(&Config::parse(text).unwrap()).unwrap();
    let no_ice = with(MS10, &ALL[..1]);
    let mut from = model(MS10);
    let load = |from: &crate::primitive::Primitive, text: &str| {
        let (arrays, scalars) = from.restart_state();
        model(text).load_restart_state(&arrays, &scalars)
    };
    load(&from, &no_ice).unwrap();
    for k in 0..3 {
        let sf = from.surface.as_mut().unwrap();
        let field = |sf: &mut crate::surface::Surface, v: f64| match k {
            0 => sf.snow[5] = v,
            1 => sf.ice_h[5] = v,
            _ => sf.ice_snow[5] = v,
        };
        field(sf, 0.1);
        let e = load(&from, &no_ice).unwrap_err();
        assert!(e.contains("no ice phase"), "{e}");
        load(&from, MS10).unwrap();
        field(from.surface.as_mut().unwrap(), 0.0);
    }
}
