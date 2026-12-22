//! Tests of the heating budget (written with the rule, before any model run was read).
use super::super::tests::{pe, run_days};
use super::super::{from_config, Primitive};
use super::*;
use crate::config::Config;
use crate::physics::column::{ColumnCtx, ColumnScheme, ColumnState, SurfaceExchange, Workspace};
use crate::primitive::tendencies;

fn close(got: f64, want: f64, scale: f64, what: &str) {
    let tol = if cfg!(feature = "f32") { 1e-4 } else { 1e-9 };
    assert!(
        (got - want).abs() <= tol * scale,
        "{what}: {got} against {want}"
    );
}

struct Out {
    names: Vec<String>,
    terms: Vec<f64>,
    storage: Vec<f64>,
    n3: usize,
}

fn out(m: &Primitive) -> Out {
    let a = m.heat_budget_arrays().unwrap();
    let names: Vec<String> = serde_json::from_value(a.description["terms"].clone()).unwrap();
    let get = |n: &str| a.arrays.iter().find(|x| x.0 == n).unwrap().2.clone();
    let (terms, storage) = (get("terms"), get("storage"));
    let n3 = storage.len();
    assert_eq!(terms.len(), names.len() * n3);
    Out {
        names,
        terms,
        storage,
        n3,
    }
}

impl Out {
    fn term(&self, name: &str) -> &[f64] {
        let i = self.names.iter().position(|n| n == name).unwrap();
        &self.terms[i * self.n3..(i + 1) * self.n3]
    }
    /// Largest |storage − Σ terms| and largest |term| \[K day⁻¹\].
    fn residual(&self) -> (f64, f64) {
        let mut r = 0.0f64;
        for p in 0..self.n3 {
            let s: f64 = self.terms.iter().skip(p).step_by(self.n3).sum();
            r = r.max((self.storage[p] - s).abs() * 86400.0);
        }
        let big = self.terms.iter().fold(0.0f64, |a, x| a.max(x.abs()));
        (r, big * 86400.0)
    }
}

/// Heats level k at (k + 1)·1e-6 K/s, of which the fraction `sw` is shortwave.
struct Heater(f64);
impl ColumnScheme for Heater {
    fn name(&self) -> &'static str {
        "heater"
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
            let r = (k + 1) as f64 * 1e-6;
            st.add_t(k, r);
            st.note_shortwave(k, self.0 * r);
        }
    }
}

const REST: &str = "{ case = \"rest\", temperature = 250.0 }";

/// Column with a known answer: air at rest heated uniformly over the globe. The heating is the
/// whole budget, split as the scheme declares, and the storage equals it.
#[test]
fn uniform_heating_at_rest() {
    let mut m = pe(21, "levels = 10", "30min", REST, "preset = \"earth\"");
    m.physics = crate::physics::driver::PhysicsDriver::new(
        vec![Box::new(Heater(0.25))],
        &m.tr,
        &m.levels,
        0,
    );
    m.enable_heat_budget(0.0);
    run_days(&mut m, 0.5);
    let o = out(&m);
    let a = m.heat_budget_arrays().unwrap();
    assert_eq!(a.description["end_day"], 0.5);
    let ps = &a.arrays.iter().find(|x| x.0 == "ps").unwrap().2;
    let want = (m.tr.synthesis(&m.curr.lnps)[0] as f64).exp();
    assert!(ps.iter().all(|x| (x / want - 1.0).abs() < 1e-5));
    let n = m.tr.ngrid();
    for p in 0..o.n3 {
        let r = (p / n + 1) as f64 * 1e-6;
        close(o.term("heater")[p], 0.75 * r, 1e-5, "heater");
        close(o.term("shortwave")[p], 0.25 * r, 1e-5, "shortwave");
        close(o.storage[p], r, 1e-5, "storage");
        for d in DYNAMICS {
            close(o.term(d)[p], 0.0, 1e-5, d);
        }
    }
}

/// Dynamics terms with a known answer at every column: no pressure gradient, divergence δ in
/// the lowest layer only, temperature a function of σ only. Then −v·∇T = 0;
/// σ̇_{k+1/2} = σ_{k+1/2} Δσ_L δ; ω/p = 0 above and −α_L δ in the lowest layer.
#[test]
fn vertical_terms_of_a_divergent_layer() {
    let mut m = pe(21, "levels = 10", "30min", REST, "preset = \"earth\"");
    let l = m.nlev();
    let i = m.tr.layout.idx(2, 1);
    m.curr.div[l - 1][i] = Complex::new(2e-6, 1e-6);
    let tk = |k: usize| 220.0 + 7.0 * k as f64;
    for k in 0..l {
        m.curr.tmp[k].fill(Complex::new(0.0, 0.0));
        let c = (tk(k) - m.planet.t_ref) * std::f64::consts::SQRT_2;
        m.curr.tmp[k][0] = Complex::new(c as Real, 0.0);
    }
    m.enable_heat_budget(0.0);
    m.heat_physics(1.0);
    let cx = tendencies::DynCtx {
        tr: &m.tr,
        consts: &m.consts,
        si: &m.si,
        coriolis_row: &m.coriolis_row,
        phis: &m.phis,
        dsigma: &m.dsigma,
        dt: m.settings.dt,
    };
    tendencies::explicit(&cx, &m.curr, None, &mut m.work, &mut m.ntend, None);
    m.heat_dynamics(1.0);
    let o = out(&m);
    let delta = m.tr.synthesis(&m.curr.div[l - 1]);
    let (lev, n) = (&m.levels, m.tr.ngrid());
    assert!(delta.iter().any(|d| d.abs() > 1e-7));
    for (p, d) in delta.iter().enumerate() {
        let d = *d as f64;
        let sdot = |k: usize| {
            if k == l {
                0.0
            } else {
                lev.half[k] * lev.dsigma[l - 1] * d
            }
        };
        for k in 0..l {
            let mut v = 0.0;
            if k + 1 < l {
                v -= sdot(k + 1) * (tk(k + 1) - tk(k));
            }
            if k > 0 {
                v -= sdot(k) * (tk(k) - tk(k - 1));
            }
            v /= 2.0 * lev.dsigma[k];
            let a = if k == l - 1 {
                -m.planet.kappa() * tk(k) * lev.alpha[k] * d
            } else {
                0.0
            };
            close(o.term("advection_h")[k * n + p], 0.0, 1e-3, "advection_h");
            close(o.term("advection_v")[k * n + p], v, 1e-3, "advection_v");
            close(o.term("adiabatic")[k * n + p], a, 1e-3, "adiabatic");
        }
    }
}

const TIDAL: &str = r#"
schema = 2
model = "primitive"
truncation = 21
levels = "L26"
length = "4day"
output_every = "4day"
initial_condition = { case = "jw06", perturbed = true }
[orbit]
semi_major_axis = 0.0090674
spin = "synchronous"
substellar_lon = 270.0
eccentricity = 0.0
obliquity = 0.0
instellation = 1367.0
[star]
t_eff = 3000.0
luminosity = 8.258e-5
mass = 0.1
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

/// A moist run from the first step on and from a later start: the terms sum to the temperature
/// change at every point within 1e-6 K/day (double precision; 0.05 K/day in single), and the
/// state is bitwise that of a run without the budget.
#[test]
fn moist_run_closes_and_is_unchanged() {
    let cfg = Config::parse(TIDAL).unwrap();
    let mut plain = from_config(&cfg).unwrap();
    run_days(&mut plain, 2.0);
    for start in [0.0, 86400.0] {
        let mut m = from_config(&cfg).unwrap();
        m.enable_heat_budget(start);
        run_days(&mut m, 2.0);
        assert!(
            m.curr == plain.curr && m.prev == plain.prev,
            "state changed"
        );
        let o = out(&m);
        let a = m.heat_budget_arrays().unwrap();
        assert_eq!(a.description["start_day"], start / 86400.0);
        let (r, big) = o.residual();
        eprintln!("heat budget from {start} s: residual {r:.2e}, largest term {big:.2e} K/day");
        assert!(big > 10.0);
        assert!(r < if cfg!(feature = "f32") { 0.05 } else { 1e-6 }, "{r}");
        for t in [
            "gray_radiation",
            "shortwave",
            "adiabatic",
            "hyperdiffusion",
            "energy_fixer",
        ] {
            assert!(o.term(t).iter().any(|x| *x != 0.0), "{t} is empty");
        }
    }
}
