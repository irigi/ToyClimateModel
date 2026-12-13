//! P6b: the wind-driven ocean inside the 3-D model, short runs (question 32, step 5).
//!
//! PASS RULES (stated 2026-12-12, before the first run), T21 L26, full physics, a made-up map
//! with an isthmus, 1.5 days from an ice-free and a partly frozen start:
//! 1. the heat of the surface (both ocean boxes, ice, land) changes by the surface flux to
//!    1e-3 W m⁻² (the 3-D rule of SPEC.md §9.6);
//! 2. a continued run equals the uninterrupted one bit by bit, and 1 thread equals 3;
//! 3. all sea and all land run.

use toyclim_core::config::Config;
use toyclim_core::io::npy;
use toyclim_core::model::Model;
use toyclim_core::primitive::{from_config, Primitive};

fn map(name: &str, f: impl Fn(f64, f64) -> f32) -> String {
    let (nh, mh) = (360usize, 720usize);
    let h: Vec<f32> = (0..nh * mh)
        .map(|k| {
            f(
                90.0 - (k / mh) as f64 * 0.5 - 0.25,
                (k % mh) as f64 * 0.5 + 0.25,
            )
        })
        .collect();
    // one file per call: tests run as threads of one process (review of question 34, step 4)
    static CALLS: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
    let k = CALLS.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
    let p = std::env::temp_dir().join(format!("toyclim_{}_{name}_{k}.npy", std::process::id()));
    npy::write(&p, &h, &[nh, mh]).unwrap();
    p.to_str().unwrap().to_string()
}

/// Two continents joined by a thin land bridge; polar land in the south.
fn continents() -> String {
    map("continents", |lat, lon| {
        let a = (60.0..120.0).contains(&lon) && (10.0..70.0).contains(&lat);
        let b = (70.0..110.0).contains(&lon) && (-45.0..-5.0).contains(&lat);
        let bridge = (89.0..91.0).contains(&lon) && (-5.0..10.0).contains(&lat);
        if a || b || bridge || lat < -72.0 {
            300.0
        } else {
            -3000.0
        }
    })
}

fn build(geography: &str, initial: &str) -> Primitive {
    build_with(geography, initial, "")
}

/// `extra`: more keys of `[surface.ocean]`.
fn build_with(geography: &str, initial: &str, extra: &str) -> Primitive {
    from_config(&Config::parse(&build_string(geography, initial, extra)).unwrap()).unwrap()
}

fn build_string(geography: &str, initial: &str, extra: &str) -> String {
    format!(
        r#"
schema = 2
description = "wind-driven ocean, short test"
model = "primitive"
truncation = 21
levels = "L26"
dt = "20min"
length = "2day"
output_every = "1day"
initial_condition = {{ case = "jw06", perturbed = true }}
[orbit]
semi_major_axis = 1.0
diurnal = true
[planet]
preset = "earth"
[moisture]
condensable = "water"
initial = "tj16"
[radiation]
scheme = "semigray"
[boundary_layer]
scheme = "kprofile"
[dynamics]
tracer_transport = "semi_lagrangian"
energy_fixer = true
[convection]
scheme = "sbm"
[surface]
geography = "{geography}"
[surface.ocean]
model = "wind_driven"
initial = {initial}
{extra}
[surface.sea_ice]
enabled = true
"#
    )
}

fn steps(m: &mut Primitive, n: usize) {
    for _ in 0..n {
        m.step();
    }
    assert!(m.is_finite() && m.failure().is_none());
}

fn diag(m: &Primitive, name: &str) -> f64 {
    let d = m.diagnostics();
    d.iter()
        .find(|x| x.0 == name)
        .unwrap_or_else(|| panic!("{name}"))
        .1
}

const AREA: f64 = 4.0 * std::f64::consts::PI * 6.37122e6 * 6.37122e6;

/// |Δ surface energy − (surface flux + ice cap)| over the steps \[W m⁻²\].
fn closure(m: &mut Primitive, n: usize) -> f64 {
    let get = |m: &Primitive| {
        diag(m, "surface_energy")
            - ["cum_sfc_net", "cum_qflux", "cum_ice_cap"]
                .iter()
                .map(|k| diag(m, k))
                .sum::<f64>()
    };
    let a = get(m);
    steps(m, n);
    (get(m) - a).abs() / (AREA * 1200.0 * n as f64)
}

#[test]
fn surface_heat_closes_and_water_moves() {
    let g = continents();
    for initial in ["\"tj16\"", "272.0"] {
        let mut m = build(&g, initial);
        let e = closure(&mut m, 108);
        let o = m.surface.as_ref().unwrap().wind_ocean.as_ref().unwrap();
        let umax = o.layer.u.iter().fold(0.0f64, |a, u| a.max(u.abs()));
        let heat = diag(&m, "ocean_transport_net");
        println!(
            "initial {initial}: closure {e:.1e} W/m2, max |u| {umax:.2e} m/s, transport into the \
             mixed layer {heat:.2} W/m2, max |eta| {:.2} m",
            o.health.max_eta
        );
        assert!(e < 1e-3, "{e:e}");
        assert!(umax > 1e-4);
        for f in ["uo", "vo", "zos", "ocean_psi", "ocean_td", "ocean_w"] {
            let x = m.field(f).unwrap_or_else(|| panic!("no field {f}"));
            assert!(x.data.iter().all(|v| v.is_finite()), "{f}");
        }
        // the stress on the water as an output (question 33, step 2): by name only, and the
        // very stress the ocean took
        let s = m.surface.as_ref().unwrap();
        for (f, want) in [("tauu_sea", &s.taux), ("tauv_sea", &s.tauy)] {
            assert!(
                !m.field_names().contains(&f),
                "{f} must not be in the default output"
            );
            let x = m.field(f).unwrap_or_else(|| panic!("no field {f}"));
            assert!(want.iter().any(|v| *v != 0.0), "{f}: no stress");
            for (a, b) in x.data.iter().zip(want.iter()) {
                assert_eq!(*a, *b as toyclim_core::Real, "{f}");
            }
        }
    }
}

#[test]
fn restart_and_threads_are_bitwise() {
    restart_and_threads(&continents(), "");
}

/// Question 34, step 2 (d): the same with each width of the scan.
#[test]
#[ignore]
fn restart_and_threads_are_bitwise_width_scan() {
    let g = continents();
    for cells in [1.0, 0.75, 0.5] {
        restart_and_threads(&g, &format!("stommel_cells = {cells}"));
        println!("width {cells}: restart and threads bitwise");
    }
}

fn restart_and_threads(g: &str, extra: &str) {
    let bits = |m: &Primitive| -> Vec<u64> {
        let (a, _) = m.restart_state();
        a.iter()
            .flat_map(|(_, x)| x.iter().flat_map(|c| [c.re, c.im]))
            .map(f64::to_bits)
            .collect()
    };
    let pool = |n| {
        rayon::ThreadPoolBuilder::new()
            .num_threads(n)
            .build()
            .unwrap()
    };
    let mut a = build_with(g, "\"tj16\"", extra);
    // an odd number of steps, so that the Coriolis parity matters
    pool(3).install(|| steps(&mut a, 7));
    let (arr, sc) = a.restart_state();
    let mut b = build_with(g, "\"tj16\"", extra);
    b.load_restart_state(&arr, &sc).unwrap();
    pool(3).install(|| steps(&mut a, 6));
    pool(1).install(|| steps(&mut b, 6));
    assert!(bits(&a) == bits(&b));
}

#[test]
fn no_land_and_no_sea() {
    let mut m = build("aquaplanet", "\"tj16\"");
    assert!(closure(&mut m, 20) < 1e-3);
    // without land the stress on the water is the cell's stress
    let (tauu, s) = (m.field("tauu").unwrap(), m.surface.as_ref().unwrap());
    let top = tauu.data.iter().fold(0.0f64, |a, x| a.max(x.abs()));
    for (a, b) in tauu.data.iter().zip(&s.taux) {
        assert!(top > 0.01 && (a - b).abs() < 1e-12, "{a} {b}");
    }
    let mut m = build(&map("land", |_, _| 100.0), "\"tj16\"");
    assert!(closure(&mut m, 20) < 1e-3);
}

#[test]
fn bad_settings_are_refused() {
    let base = std::fs::read_to_string("../../cases/bench/p6/earth_slab/earth_slab50_t21_s1.toml")
        .unwrap();
    for (key, ok) in [
        ("layer_depth = 500.0", true),
        ("layer_depth = 60.0", false),
        ("reduced_gravity = 0.0", false),
        ("initial_deep = 200.0", false),
    ] {
        let s = base
            .replace(
                "model = \"slab\"",
                &format!("model = \"wind_driven\"\n{key}"),
            )
            .replace("reference/derived/earth_heightmap.npy", "aquaplanet");
        let r = Config::parse(&s)
            .map_err(|e| e.to_string())
            .and_then(|c| from_config(&c).map(|_| ()));
        assert_eq!(r.is_ok(), ok, "{key}: {r:?}");
    }
}

/// `[surface.ocean] initial_state` (question 34, step 4). PASS RULES (stated before the first
/// run): (a) a state written from a model after 7 steps and read into a fresh one gives the
/// same mixed-layer temperature on the sea cells, thermocline temperature on the sea cells,
/// η, u and v, bit for bit; (b) the model's own starting state written and read back runs 6
/// steps bit for bit like the default start; (c) a missing file, a wrong shape, a value not
/// finite, a temperature in °C or 250 K, u without v and `initial_deep` beside the key are
/// refused.
fn write_state(m: &Primitive, dir: &std::path::Path) {
    std::fs::create_dir_all(dir).unwrap();
    let s = m.surface.as_ref().unwrap();
    let o = s.wind_ocean.as_ref().unwrap();
    let (nlat, nlon) = (o.grid.nlat, o.grid.nlon);
    let w = |n: &str, x: &[f64], rows: usize| npy::write(&dir.join(n), x, &[rows, nlon]).unwrap();
    w("tos.npy", &s.t_ml, nlat);
    w("ocean_td.npy", &o.t_deep, nlat);
    w("ocean_eta.npy", &o.layer.eta, nlat);
    w("ocean_u.npy", &o.layer.u, nlat);
    w("ocean_v.npy", &o.layer.v, nlat - 1);
}

fn ocean_bits(m: &Primitive) -> Vec<u64> {
    let s = m.surface.as_ref().unwrap();
    let o = s.wind_ocean.as_ref().unwrap();
    let sea = |q: &usize| o.grid.ocean[*q] > 0.0;
    let n = s.t_ml.len();
    (0..n)
        .filter(sea)
        .flat_map(|q| [s.t_ml[q], o.t_deep[q]])
        .chain(o.layer.eta.iter().copied())
        .chain(o.layer.u.iter().copied())
        .chain(o.layer.v.iter().copied())
        .map(f64::to_bits)
        .collect()
}

fn scratch(name: &str) -> std::path::PathBuf {
    std::env::temp_dir().join(format!("toyclim_ocean_state_{}_{name}", std::process::id()))
}

#[test]
fn initial_state_is_read_bit_for_bit() {
    let g = continents();
    // (a)
    let mut a = build(&g, "\"tj16\"");
    steps(&mut a, 7);
    let d = scratch("a");
    write_state(&a, &d);
    let b = build_with(
        &g,
        "\"tj16\"",
        &format!("initial_state = \"{}\"", d.display()),
    );
    assert!(ocean_bits(&a) == ocean_bits(&b), "(a) state differs");
    let o = a.surface.as_ref().unwrap().wind_ocean.as_ref().unwrap();
    assert!(
        o.layer.u.iter().any(|x| *x != 0.0),
        "(a) the ocean did not move"
    );
    // (b)
    let mut c = build(&g, "\"tj16\"");
    let d = scratch("b");
    write_state(&c, &d);
    let mut e = build_with(
        &g,
        "\"tj16\"",
        &format!("initial_state = \"{}\"", d.display()),
    );
    steps(&mut c, 6);
    steps(&mut e, 6);
    let all = |m: &Primitive| -> Vec<u64> {
        let (x, _) = m.restart_state();
        x.iter()
            .flat_map(|(_, v)| v.iter().flat_map(|z| [z.re, z.im]))
            .map(f64::to_bits)
            .chain(ocean_bits(m))
            .collect()
    };
    assert!(all(&c) == all(&e), "(b) run differs");
    for k in ["a", "b"] {
        std::fs::remove_dir_all(scratch(k)).ok();
    }
}

/// A change to a written state directory.
type Edit = Box<dyn Fn(&std::path::Path)>;

#[test]
fn bad_initial_states_are_refused() {
    let g = continents();
    let m = build(&g, "\"tj16\"");
    let (nlat, nlon) = (32usize, 64usize);
    let try_dir =
        |name: &str, edit: &dyn Fn(&std::path::Path), extra: &str| -> Result<(), String> {
            let d = scratch(name);
            write_state(&m, &d);
            edit(&d);
            let s = format!("initial_state = \"{}\"\n{extra}", d.display());
            let r = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                let cfg =
                    Config::parse(&build_string(&g, "\"tj16\"", &s)).map_err(|e| e.to_string())?;
                from_config(&cfg).map(|_| ())
            }))
            .unwrap_or_else(|_| Err("panic".into()));
            std::fs::remove_dir_all(&d).ok();
            r
        };
    let put = |n: &'static str, x: Vec<f64>, rows: usize| {
        move |d: &std::path::Path| npy::write(&d.join(n), &x, &[rows, nlon]).unwrap()
    };
    let sea = (0..nlat * nlon)
        .find(|&q| {
            m.surface
                .as_ref()
                .unwrap()
                .wind_ocean
                .as_ref()
                .unwrap()
                .grid
                .ocean[q]
                > 0.0
        })
        .unwrap();
    let mut cold = m
        .surface
        .as_ref()
        .unwrap()
        .wind_ocean
        .as_ref()
        .unwrap()
        .t_deep
        .clone();
    cold[sea] = 250.0;
    let celsius: Vec<f64> = (m.surface.as_ref().unwrap().t_ml.iter())
        .map(|t| t - 273.15)
        .collect();
    let mut nan = cold.clone();
    nan[sea] = f64::NAN;
    let cases: Vec<(&str, Edit, &str)> = vec![
        ("ok", Box::new(|_: &std::path::Path| {}), ""),
        (
            "missing",
            Box::new(|d: &std::path::Path| std::fs::remove_file(d.join("ocean_eta.npy")).unwrap()),
            "",
        ),
        ("celsius", Box::new(put("tos.npy", celsius, nlat)), ""),
        ("cold", Box::new(put("ocean_td.npy", cold, nlat)), ""),
        ("nan", Box::new(put("ocean_td.npy", nan, nlat)), ""),
        (
            "u_alone",
            Box::new(|d: &std::path::Path| std::fs::remove_file(d.join("ocean_v.npy")).unwrap()),
            "",
        ),
        (
            "deep",
            Box::new(|_: &std::path::Path| {}),
            "initial_deep = 280.0",
        ),
    ];
    for (name, edit, extra) in cases {
        let r = try_dir(name, edit.as_ref(), extra);
        println!("{name}: {r:?}");
        assert_eq!(r.is_ok(), name == "ok", "{name}: {r:?}");
    }
    // a wrong shape
    let r = try_dir(
        "rows",
        &|d: &std::path::Path| {
            npy::write(
                &d.join("ocean_td.npy"),
                &vec![280.0; (nlat - 1) * nlon],
                &[nlat - 1, nlon],
            )
            .unwrap()
        },
        "",
    );
    assert!(r.is_err(), "rows: {r:?}");
}
