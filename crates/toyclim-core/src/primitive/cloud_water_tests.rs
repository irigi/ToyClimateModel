//! The prognostic cloud water (`[clouds] condensate = "prognostic"`) in the 3-D model beside the keys
//! added after it: what works with it is tested here, what is not defined is refused at load.
use super::super::tests::run_days;
use super::super::{from_config, Primitive};
use crate::config::Config;
use crate::model::Model;

const MOIST: &str = r#"
schema = 2
model = "primitive"
truncation = 21
levels = "L26"
length = "4day"
output_every = "4day"
initial_condition = { case = "jw06", perturbed = true }
[orbit]
semi_major_axis = 1.0
eccentricity = 0.0
obliquity = 0.0
spin = "free"
[star]
t_eff = 5772.0
luminosity = 1.0
mass = 1.0
[planet]
preset = "earth"
[moisture]
condensable = "water"
initial = "tj16"
[radiation]
scheme = "semigray"
[boundary_layer]
scheme = "kprofile"
[convection]
scheme = "sbm"
budget_sigma = 0.87
[surface]
geography = "aquaplanet"
[surface.ocean]
model = "slab"
mixed_layer_depth = 1.0
initial = "tj16"
[clouds]
scheme = "diagnostic"
cre_split = true
"#;
const KEY: &str = "condensate = \"prognostic\"\n";

fn build(extra: &str) -> Result<Primitive, String> {
    from_config(&Config::parse(&format!("{MOIST}{extra}")).map_err(|e| e.to_string())?)
}

/// Evaporation of falling rain together with the cloud water is not defined and refused at load;
/// each alone, and the key `reevaporation = false` with the cloud water, are accepted.
#[test]
fn rain_evaporation_with_cloud_water_is_refused() {
    let evap = |on: bool| format!("[condensation]\nreevaporation = {on}\n");
    let err = build(&format!("{KEY}{}", evap(true))).err().unwrap();
    assert!(
        err.contains("reevaporation") && err.contains("condensate"),
        "{err}"
    );
    let m = build(&format!("{KEY}{}", evap(false))).unwrap();
    let names: Vec<_> = m.physics.schemes.iter().map(|s| s.name()).collect();
    assert!(names.contains(&"cloud_water"));
    for x in [
        "large_scale_condensation",
        "diagnostic_clouds",
        "rain_evaporation",
    ] {
        assert!(!names.contains(&x), "{x}");
    }
    build(&evap(true)).unwrap();
}

/// Restarts: with the key a run continued from its restart is bitwise the uninterrupted run; a
/// restart without cloud water starts it from zero; one with cloud water is refused without the key.
#[test]
fn restarts_with_and_without_the_key() {
    let mut on = build(KEY).unwrap();
    run_days(&mut on, 1.0);
    let (arrays, scalars) = on.restart_state();
    let mut again = build(KEY).unwrap();
    again.load_restart_state(&arrays, &scalars).unwrap();
    for _ in 0..12 {
        on.step();
        again.step();
    }
    assert!(on.curr == again.curr && on.prev == again.prev);

    let mut off = build("").unwrap();
    let err = off.load_restart_state(&arrays, &scalars).unwrap_err();
    assert!(err.contains("prognostic"), "{err}");

    run_days(&mut off, 1.0);
    let (arrays, scalars) = off.restart_state();
    again.load_restart_state(&arrays, &scalars).unwrap();
    assert!(again.curr.gq[1].as_slice().iter().all(|&x| x == 0.0));
    assert!(again.curr.gq[0].as_slice() == off.curr.gq[0].as_slice());
    run_days(&mut again, 1.0);
    assert!(again.is_finite());
    assert!(again.curr.gq[1].as_slice().iter().any(|&x| x > 1e-6));
}

/// 3-D water: vapour and cloud water together change by evaporation less precipitation. The mean of
/// the two time levels takes up dt (E − P) per step.
#[test]
fn vapour_and_cloud_water_close_in_3d() {
    let mut m = build(KEY).unwrap();
    run_days(&mut m, 0.5);
    let water = |m: &Primitive| {
        let of = |s: &super::super::PeState| {
            (s.gq.iter())
                .map(|q| m.grid_tracer_mass(q, &s.lnps))
                .sum::<f64>()
        };
        0.5 * (of(&m.prev) + of(&m.curr)) / m.planet.gravity
    };
    let (w0, b0) = (water(&m), m.budget.evap - m.budget.precip);
    let clouds = m.grid_tracer_mass(&m.curr.gq[1], &m.curr.lnps);
    assert!(clouds > 0.0);
    let days = 2.0;
    run_days(&mut m, days);
    let area = 4.0 * std::f64::consts::PI * m.planet.radius * m.planet.radius;
    let rate = |x: f64| x / area / (days * 86400.0);
    let (dw, ep) = (
        rate(water(&m) - w0),
        rate(m.budget.evap - m.budget.precip - b0),
    );
    eprintln!(
        "d(vapour + cloud)/dt {dw:.6e}, E - P {ep:.6e}, residual {:.2e} kg/m2/s",
        dw - ep
    );
    assert!((dw - ep).abs() < 1e-9);
    // the diagnostics carry the cloud water, for the closure of the run-health record; without the
    // key the name is absent
    let get = |m: &Primitive, n: &str| {
        let d = m.diagnostics();
        d.iter().find(|x| x.0 == n).map(|x| x.1)
    };
    let mass = m.grid_tracer_mass(&m.curr.gq[1], &m.curr.lnps) / m.planet.gravity;
    assert!((get(&m, "cloud_water").unwrap() / mass - 1.0).abs() < 1e-6);
    assert_eq!(get(&build("").unwrap(), "cloud_water"), None);
}

/// The water and heat budgets by process with the key: `cloud_water` is one of the terms, both
/// close to round-off, the run is unchanged, and the rates of large-scale condensation, which the
/// scheme does not have, are left out.
#[test]
fn budgets_close_with_the_key() {
    let mut plain = build(KEY).unwrap();
    let mut m = build(KEY).unwrap();
    m.enable_heat_budget(0.0);
    m.enable_vapour_budget(0.0).unwrap();
    m.enable_moisture_budget(0.0).unwrap();
    for x in [&mut plain, &mut m] {
        run_days(x, 1.0);
    }
    assert!(m.curr == plain.curr && m.prev == plain.prev);
    let (v, h) = (
        m.vapour_budget_arrays().unwrap(),
        m.heat_budget_arrays().unwrap(),
    );
    assert!(v.arrays.iter().all(|a| a.0 != "ls_rate"));
    let largest = |x: &[f64]| x.iter().fold(0.0f64, |a, v| a.max(v.abs()));
    for a in [&v, &h] {
        let get = |n: &str| &(a.arrays.iter().find(|x| x.0 == n).unwrap()).2;
        let (t, s) = (get("terms"), get("storage"));
        let names: Vec<String> = serde_json::from_value(a.description["terms"].clone()).unwrap();
        let (i, n3) = (
            names.iter().position(|n| n == "cloud_water").unwrap(),
            s.len(),
        );
        assert!(largest(&t[i * n3..(i + 1) * n3]) > 1e-9);
        let r: Vec<f64> = (0..n3)
            .map(|p| s[p] - t.iter().skip(p).step_by(n3).sum::<f64>())
            .collect();
        assert!(largest(&r) < largest(t) * if cfg!(feature = "f32") { 1e-3 } else { 1e-9 });
    }
}

/// Radiation at an interval (`[radiation] interval`) keeps its own block of the memory after the
/// clouds': with the key a run continued from its restart is still bitwise the uninterrupted one.
#[test]
fn held_radiation_with_the_key() {
    let t = format!("{MOIST}{KEY}").replace("\"semigray\"", "\"semigray\"\ninterval = \"2h\"");
    let make = || from_config(&Config::parse(&t).unwrap()).unwrap();
    let mut a = make();
    for _ in 0..40 {
        a.step();
    }
    let (arrays, scalars) = a.restart_state();
    let mut b = make();
    b.load_restart_state(&arrays, &scalars).unwrap();
    for _ in 0..10 {
        a.step();
        b.step();
    }
    assert!(a.curr == b.curr && a.is_finite());
    assert!(a.curr.gq[1].as_slice().iter().any(|&x| x > 1e-6));
}
