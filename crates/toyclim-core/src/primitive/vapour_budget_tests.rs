//! Tests of the vapour budget (written with the rule, before any model run was read).
use super::super::tests::run_days;
use super::super::{from_config, Primitive};
use super::*;
use crate::config::Config;
use crate::model::Model;
use crate::physics::column::{ColumnCtx, ColumnScheme, ColumnState, SurfaceExchange, Workspace};
use crate::physics::driver::PhysicsDriver;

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
scheme = "gray"
[boundary_layer]
scheme = "kprofile"
[convection]
scheme = "sbm"
[surface]
geography = "aquaplanet"
[surface.ocean]
model = "slab"
mixed_layer_depth = 1.0
initial = "tj16"
"#;

fn moist() -> Primitive {
    from_config(&Config::parse(MOIST).unwrap()).unwrap()
}

fn array(a: &NamedArrays, name: &str) -> Vec<f64> {
    (a.arrays.iter().find(|x| x.0 == name).unwrap()).2.clone()
}

fn term(a: &NamedArrays, name: &str) -> Vec<f64> {
    let names: Vec<String> = serde_json::from_value(a.description["terms"].clone()).unwrap();
    let i = names.iter().position(|n| n == name).unwrap();
    let t = array(a, "terms");
    let n3 = t.len() / names.len();
    t[i * n3..(i + 1) * n3].to_vec()
}

fn largest(x: &[f64]) -> f64 {
    x.iter().fold(0.0, |a, v| a.max(v.abs()))
}

/// Removes vapour from level k at the rate `RATE[k % 3]`, whatever the humidity.
struct Dryer;
const RATE: [f64; 3] = [5.0e-9, 5.8e-8, 1.0e-6];
impl ColumnScheme for Dryer {
    fn name(&self) -> &'static str {
        "large_scale_condensation"
    }
    fn apply(
        &self,
        _: &ColumnCtx,
        st: &mut ColumnState,
        _: &mut SurfaceExchange,
        _: &mut [f64],
        _: &mut Workspace,
    ) {
        for k in 0..st.nlev {
            st.dq[k] -= RATE[k % 3];
        }
    }
}

/// A scheme with a known rate: its term is that rate at every point, and the condensate is in
/// the bin that holds the rate (an edge belongs to the bin above it).
#[test]
fn known_rate_and_its_bin() {
    let mut m = moist();
    let ntr = m.physics.tend.dq.len();
    m.physics = PhysicsDriver::new(vec![Box::new(Dryer)], &m.tr, &m.levels, ntr);
    m.enable_vapour_budget(0.0).unwrap();
    for _ in 0..3 {
        m.step();
    }
    let a = m.vapour_budget_arrays().unwrap();
    let (t, bins, n) = (
        term(&a, "large_scale_condensation"),
        array(&a, "ls_rate"),
        m.tr.ngrid(),
    );
    let n3 = t.len();
    for (p, x) in t.iter().enumerate() {
        let (r, bin) = (RATE[p / n % 3], [0, 3, 5][p / n % 3]);
        assert!((x + r).abs() < 1e-6 * r, "{x} {r}");
        for b in 0..=RATE_EDGES.len() {
            let want = if b == bin { r } else { 0.0 };
            assert!((bins[b * n3 + p] - want).abs() < 1e-6 * r, "bin {b}");
        }
    }
}

/// The centred advection of a humidity proportional to the temperature is that of the heating
/// budget, whose terms have a test with a known answer.
#[test]
fn centred_advection_is_that_of_the_heat_budget() {
    const C: f64 = 1e-5;
    let mut m = moist();
    run_days(&mut m, 0.25);
    for k in 0..m.nlev() {
        let t = m.tr.synthesis(&m.curr.tmp[k]);
        for (q, t) in m.curr.gq[0][k].iter_mut().zip(&t) {
            *q = (C * (m.planet.t_ref + *t as f64)) as Real;
        }
    }
    m.enable_heat_budget(0.0);
    m.enable_vapour_budget(0.0).unwrap();
    m.step();
    let (a, h) = (
        m.vapour_budget_arrays().unwrap(),
        m.heat_budget_arrays().unwrap(),
    );
    for name in ["advection_h", "advection_v"] {
        let (x, y) = (array(&a, name), term(&h, name));
        let big = largest(&y);
        assert!(big > 1e-6, "{name} {big}");
        let tol = if cfg!(feature = "f32") { 1e-2 } else { 1e-9 };
        for (x, y) in x.iter().zip(&y) {
            assert!((x / C - y).abs() < tol * big, "{name} {x} {y}");
        }
    }
}

/// A moist run from the first step on and from a later start: the terms sum to the change of the
/// humidity at every point to round-off, the state is bitwise that of a run without the budget,
/// the rate bins add up to the condensation, and the centred advection resembles the transport.
#[test]
fn moist_run_closes_and_is_unchanged() {
    let mut plain = moist();
    run_days(&mut plain, 2.0);
    for start in [0.0, 86400.0] {
        let mut m = moist();
        m.enable_vapour_budget(start).unwrap();
        run_days(&mut m, 2.0);
        assert!(
            m.curr == plain.curr && m.prev == plain.prev,
            "state changed"
        );
        let a = m.vapour_budget_arrays().unwrap();
        let (t, s) = (array(&a, "terms"), array(&a, "storage"));
        let n3 = s.len();
        let r: Vec<f64> = (0..n3)
            .map(|p| s[p] - t.iter().skip(p).step_by(n3).sum::<f64>())
            .collect();
        let (r, big) = (largest(&r), largest(&t));
        eprintln!("vapour budget from {start} s: residual {r:.2e}, largest term {big:.2e} /s");
        assert!(big > 1e-8);
        assert!(r < big * if cfg!(feature = "f32") { 1e-3 } else { 1e-9 });
        for x in ["kprofile_boundary_layer", "sl_advection", "sl_mass_fixer"] {
            assert!(largest(&term(&a, x)) > 0.0, "{x} is empty");
        }
        let (ls, bins) = (term(&a, "large_scale_condensation"), array(&a, "ls_rate"));
        assert!(largest(&ls) > 0.0);
        for (p, x) in ls.iter().enumerate() {
            let sum: f64 = bins.iter().skip(p).step_by(n3).sum();
            assert!((sum + x).abs() <= 1e-12 * largest(&ls), "{sum} {x}");
        }
        let (tr, h, v) = (
            term(&a, "sl_advection"),
            array(&a, "advection_h"),
            array(&a, "advection_v"),
        );
        let dot = |f: &dyn Fn(usize) -> f64| (0..n3).map(f).sum::<f64>();
        let c = dot(&|p| tr[p] * (h[p] + v[p]))
            / (dot(&|p| tr[p] * tr[p]) * dot(&|p| (h[p] + v[p]).powi(2))).sqrt();
        eprintln!("transport against centred advection: correlation {c:.3}");
        assert!(c > 0.8, "{c}");
    }
}

/// Evaporation of falling rain: with `reevaporation = false` the state is bitwise that of a case
/// without the key. With `true` it has its own term in both budgets, which still close: it adds the
/// vapour that its diagnostic takes from the precipitation, and cools by the latent heat of it.
#[test]
fn rain_evaporation_has_its_own_term() {
    let case = |on: bool| {
        let t = format!("{MOIST}[condensation]\nreevaporation = {on}\n");
        from_config(&Config::parse(&t).unwrap()).unwrap()
    };
    let (mut plain, mut off, mut m) = (moist(), case(false), case(true));
    run_days(&mut plain, 2.0);
    run_days(&mut off, 2.0);
    assert!(off.curr == plain.curr && off.prev == plain.prev);
    assert_eq!(off.physics.registry.names(), plain.physics.registry.names());

    run_days(&mut m, 1.0);
    m.enable_heat_budget(0.0);
    m.enable_vapour_budget(0.0).unwrap();
    m.step();
    let (v, h) = (
        m.vapour_budget_arrays().unwrap(),
        m.heat_budget_arrays().unwrap(),
    );
    for a in [&v, &h] {
        let (t, s) = (array(a, "terms"), array(a, "storage"));
        let n3 = s.len();
        let r: Vec<f64> = (0..n3)
            .map(|p| s[p] - t.iter().skip(p).step_by(n3).sum::<f64>())
            .collect();
        assert!(largest(&r) < largest(&t) * if cfg!(feature = "f32") { 1e-3 } else { 1e-9 });
    }
    let (dq, dt) = (term(&v, "rain_evaporation"), term(&h, "rain_evaporation"));
    assert!(largest(&dq) > 1e-9, "{}", largest(&dq));
    assert!(dq.iter().all(|x| *x >= 0.0));
    let w = crate::physics::Condensable::water();
    let (cp, tol) = (m.planet.cp, if cfg!(feature = "f32") { 1e-4 } else { 1e-9 });
    for (q, t) in dq.iter().zip(&dt) {
        let l = -t * cp;
        assert!(l >= w.latent_heat * q * (1.0 - tol) - 1e-12);
        assert!(l <= (w.latent_heat + w.latent_heat_fusion) * q * (1.0 + tol) + 1e-12);
    }
    // the ground gets what formed less what evaporated, and the output says the same
    let id = |n: &str| m.physics.registry.id(n).unwrap().0;
    let (n, x) = (m.tr.ngrid(), &m.physics.exchange);
    use crate::physics::driver::Exchange as X;
    for p in 0..n {
        let d = |n: &str| m.physics.diag[id(n)][p] as f64;
        let sum = d("precip_ls") + d("precip_conv") + d("precip_evap");
        assert!((x[p * X::N + X::PRECIP] - sum).abs() < 1e-9, "{sum}");
    }
}

/// The spectral humidity is refused.
#[test]
fn needs_the_grid_point_humidity() {
    let t = format!("{MOIST}[dynamics]\ntracer_transport = \"spectral\"\n");
    let mut m = from_config(&Config::parse(&t).unwrap()).unwrap();
    assert!(m.enable_vapour_budget(0.0).is_err());
}
