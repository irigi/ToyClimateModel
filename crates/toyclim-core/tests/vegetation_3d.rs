//! PV in 3-D, guide step 2 (`docs/plans/guides/vegetation-3d.md`): the fractions changed by hand
//! between steps of the 3-D model, with full buckets (design note §7).
//!
//! Pass rule, written before the first run (`fractions_changed_by_hand_close_water`, ignored,
//! release): the test world at T21 (`cases/worlds/testworld_t21.toml`) with `[vegetation] mode =
//! "prognostic"`, `init = "forest"`; after 1 day every land point is set to forest (1, 1) with a
//! full bucket (250 kg m⁻²); 12 steps later every land point is set bare (0, 0), whose capacity is
//! 100 kg m⁻². Then:
//! - the system water closure (vapour + surface water + runoff + ocean uptake, as
//!   `run_health.json` computes it) over the window from the bucket fill to 1 day after the
//!   change is no worse than in the control run (the same run without the change):
//!   |changed| ≤ max(2 |control|, |control| + 1e-5 mm/day). *Corrected after the first run:* the
//!   rule first asked for 1e-3 mm/day (the P2 limit, a 3-year measure); the run gave −1.80e-3 and
//!   the control without any change −2.13e-3 over this one-day window in the first days of a
//!   cold start, so the limit measured the window, not the change;
//! - the runoff of the first step after the change is at least 0.95 of the water above the new
//!   capacity, ∫ f_land max(W − 100, 0) dA (the excess leaves as runoff);
//! - after that step no land bucket holds more than 100 kg m⁻² (+1e-9).

use toyclim_core::config::Config;
use toyclim_core::model::Model;
use toyclim_core::primitive::{from_config, Primitive};
use toyclim_core::Real;

fn root() -> std::path::PathBuf {
    std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..")
}

fn diag(m: &Primitive, k: &str) -> f64 {
    m.diagnostics()
        .iter()
        .find(|(n, _)| *n == k)
        .map(|x| x.1)
        .unwrap_or_else(|| panic!("no diagnostic {k}"))
}

/// System water storage and the cumulative outflows: (vapour + surface water) \[kg\],
/// runoff + ocean uptake \[kg\].
fn water(m: &Primitive) -> (f64, f64) {
    let l = m.condensable.as_ref().unwrap().latent_heat;
    (
        diag(m, "latent_energy") / l + diag(m, "surface_water"),
        diag(m, "cum_runoff") + diag(m, "cum_ocean_uptake"),
    )
}

/// The scenario; `change`: set the land bare after 12 steps (else the control: unchanged).
/// Returns (closure mm/day, excess kg, runoff of the step after the change kg, largest bucket).
fn scenario(change: bool) -> (f64, f64, f64, f64) {
    let base = std::fs::read_to_string(root().join("cases/worlds/testworld_t21.toml")).unwrap();
    let hm = root().join("worlds/testworld.npy");
    let text = base.replace(
        "geography = \"worlds/testworld.npy\"",
        &format!("geography = \"{}\"", hm.display()),
    ) + "\n[vegetation]\nmode = \"prognostic\"\ninit = \"forest\"\n";
    let cfg = Config::parse(&text).unwrap();
    let mut m = from_config(&cfg).unwrap();
    let per_day = (86400.0 / m.dt()).round() as usize;
    for _ in 0..per_day {
        m.step();
    }
    let land: Vec<usize> = {
        let s = m.surface.as_ref().unwrap();
        (0..s.len()).filter(|&p| s.land_fraction[p] > 0.0).collect()
    };
    {
        let s = m.surface.as_mut().unwrap();
        for &p in &land {
            s.vegetation.as_mut().unwrap().set(p, 1.0, 1.0);
            s.bucket[p] = 250.0;
        }
    }
    let (t0, (s0, o0)) = (m.time(), water(&m));
    for _ in 0..12 {
        m.step();
    }
    let excess = {
        let s = m.surface.as_mut().unwrap();
        if change {
            for &p in &land {
                s.vegetation.as_mut().unwrap().set(p, 0.0, 0.0);
            }
        }
        let x: Vec<Real> = (0..s.len())
            .map(|p| (s.land_fraction[p] * (s.bucket[p] - 100.0).max(0.0)) as Real)
            .collect();
        m.tr.integrate(&x)
    };
    let r0 = diag(&m, "cum_runoff");
    m.step();
    let ran_off = diag(&m, "cum_runoff") - r0;
    let wmax = land
        .iter()
        .map(|&p| m.surface.as_ref().unwrap().bucket[p])
        .fold(0.0, f64::max);
    for _ in 0..per_day - 1 {
        m.step();
    }
    let (t1, (s1, o1)) = (m.time(), water(&m));
    let a = m.planet.radius;
    let area = 4.0 * std::f64::consts::PI * a * a;
    let closure = ((s1 - s0) + (o1 - o0)) / (t1 - t0) / area * 86400.0;
    (closure, excess, ran_off, wmax)
}

#[test]
#[ignore]
fn fractions_changed_by_hand_close_water() {
    let (closure, excess, ran_off, wmax) = scenario(true);
    let (control, _, _, _) = scenario(false);
    eprintln!(
        "excess above the bare capacity {excess:.4e} kg, runoff of the next step {ran_off:.4e} kg \
         (ratio {:.4}); largest land bucket after it {wmax:.6} kg m-2; system water closure \
         {closure:+.3e} mm/day, control (no change) {control:+.3e} mm/day",
        ran_off / excess
    );
    assert!(excess > 0.0);
    assert!(closure.abs() <= (2.0 * control.abs()).max(control.abs() + 1e-5));
    assert!(ran_off >= 0.95 * excess);
    assert!(wmax <= 100.0 + 1e-9);
}
