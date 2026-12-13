//! The jw06 start takes the planet's surface pressure (owner decision on question 34, ruling 5
//! and step 6; the defect was found by the P7 scouting of 2026-12-13).
//!
//! PASS RULES (stated before the first run): (1) at 1 bar the start is bit for bit the start of
//! the earlier code, whose ln p_s was ln 1e5 exactly: the spectral mean of ln p_s equals
//! √2 ln 1e5 in the model's precision and has no other coefficient (the whole state at 1 bar is
//! checked by `scripts/regress` against main, whose jw06 cases must stay identical); (2) with `surface_pressure` 0.3 and 3 bar the global mean surface pressure
//! of the start is that pressure to 1e-6, on a flat planet.

// `Real` is f32 in the f32 build, so the casts to f64 are not redundant there
#![allow(clippy::unnecessary_cast)]

use toyclim_core::config::Config;
use toyclim_core::model::Model;
use toyclim_core::primitive::from_config;

fn case(ps: Option<f64>) -> String {
    let atm = ps.map_or(String::new(), |p| {
        format!(
            "[atmosphere]\nsurface_pressure = {p:e}\ncomposition = {{ N2 = 0.78, O2 = 0.21, Ar = 0.01 }}\n"
        )
    });
    format!(
        r#"
schema = 2
description = "jw06 start, surface pressure"
model = "primitive"
truncation = 21
levels = "L26"
dt = "20min"
length = "1day"
output_every = "1day"
initial_condition = {{ case = "jw06", perturbed = true }}
[planet]
preset = "earth"
{atm}
"#
    )
}

fn mean_ps(s: &str) -> f64 {
    let m = from_config(&Config::parse(s).unwrap()).unwrap();
    let (arrays, _) = m.restart_state();
    let lnps = arrays
        .iter()
        .find(|(n, _)| n.contains("lnps"))
        .expect("lnps in the restart state")
        .1[0]
        .re as f64;
    (lnps / std::f64::consts::SQRT_2).exp()
}

#[test]
fn one_bar_is_unchanged() {
    let m = from_config(&Config::parse(&case(None)).unwrap()).unwrap();
    let (arrays, _) = m.restart_state();
    let lnps = &arrays.iter().find(|(n, _)| n.contains("lnps")).unwrap().1;
    let want = ((1.0e5f64.ln() * std::f64::consts::SQRT_2) as toyclim_core::Real) as f64;
    assert_eq!((lnps[0].re as f64).to_bits(), want.to_bits());
    assert!(lnps[1..].iter().all(|c| c.re == 0.0 && c.im == 0.0));
}

#[test]
fn other_pressures_are_taken() {
    for p in [3.0e4, 3.0e5] {
        let got = mean_ps(&case(Some(p)));
        println!("surface_pressure {p:e}: start {got:.3} Pa");
        assert!((got / p - 1.0).abs() < 1e-6, "{p}: {got}");
    }
}
