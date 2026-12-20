//! PV in 3-D, guide steps 3–5 (`docs/plans/guides/vegetation-3d.md`): start modes, the start
//! from a restart written with the vegetation off, and the output fields. The test world at T21
//! (`cases/worlds/testworld_t21.toml`).
//!
//! Pass rules, written before the first run:
//!
//! - `start_modes`: `forest` gives f = v = 1 on every land point whose snow is below the snow cap
//!   and f = v = 0 on a land point at the cap (a glacier, set by hand before the set-up) and on
//!   every sea point; `desert` and `diagnosed` give 0 everywhere; every land bucket holds the
//!   same fraction of the vegetation's capacity as it held of the fixed 150 kg m⁻² before the
//!   set-up (to 1e-12 relative).
//! - `map_start`: a `.npy` map of shape [2, nlat, nlon] gives its values on land (f clamped to
//!   v) and zeros on the sea, from f64 and from f32 files; a map of another shape, one with a
//!   value above 1 and one with a NaN are refused with a message naming the file.
//! - `diagnosed_start_takes_first_climatology` (ignored): a 6-day orbit, `years = 1`: all land
//!   bare at every step before day 6; at day 6 every land point holds exactly the equilibrium of
//!   the climatology the controller kept, and some land is vegetated.
//! - `restart_without_vegetation`: a restart written by the same world with the vegetation off,
//!   loaded by a run with it on: refused (the message names `init_at_restart`) without the key;
//!   with it, loaded, the fractions are those of `init` (forest) on the restart's surface (a land
//!   point set to the snow cap before the restart was written stays bare), every land bucket
//!   holds the fraction of the vegetation's capacity that it held of the fixed 150 kg m⁻² (to
//!   1e-12), the climatology starts at the first orbit boundary after the restart time, and the
//!   run steps on. A restart with vegetation, loaded by a run without, is refused (the message
//!   says it was written with `[vegetation] on`); review findings of 2026-12-18.
//! - `output_fields_only_with_vegetation`: `treefrac`, `vegfrac`, `mrsofc` are absent from the
//!   field names with the vegetation off and present with it on; their values are the fractions
//!   and the bucket capacity (0 on the sea).
//! - `ice_map_glaciers` (coordinator ruling R8, 2026-12-20): with `[surface.land] ice` a land
//!   point with ice 1.0 or exactly 0.5 is glacier, f = v = 0, for `init` forest, desert,
//!   diagnosed and a map of ones; a land point with ice 0.4999 is not (forest 1); a sea point
//!   with ice 1 is not counted; the run-health record counts 2 glacier points (absent without the
//!   key); a restart keeps them bare, also one written without the map (forest there); a map of another shape and one with a value of 1.5 are
//!   refused naming the file. With an all-zero map every fraction, bucket and the record's
//!   steps equal those of the same world without the key (forest and diagnosed).
//! - `ice_glaciers_stay_bare_after_diagnosed_start` (ignored): the 6-day orbit of
//!   `diagnosed_start_takes_first_climatology` with the ice map: at day 6 the glaciers are still
//!   f = v = 0 while other land took its equilibrium.
//! - `earth_ice_map_glaciers_at_cold_start` (skips without `reference/derived/t21/land_ice.npy`):
//!   the Earth T21 trial case with `init = "forest"` and the Earth land-ice map: every land cell
//!   the map marks as ice (≥ 0.5) is glacier (f = v = 0) at the cold start; counts printed.
//! - `ragged_veg_steps_refused` (coordinator ruling R10, 2026-12-20): a restart whose
//!   `veg_steps` holds one or two whole steps (7 or 14 values; an odd count comes back with the
//!   packing's one zero in the f64 build) loads them exactly; one whose `veg_steps` is cut inside
//!   a step is refused with a message naming `veg_steps`.

use super::vegetation::{read_map, PeVegetation, VegStep};
use super::{from_config, Primitive};
use crate::config::Config;
use crate::model::Model;

fn root() -> std::path::PathBuf {
    std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..")
}

/// The test world at T21 with a `[vegetation]` block (None: none) and an optional year.
fn world(veg: Option<&str>, year: Option<&str>) -> Primitive {
    let base = std::fs::read_to_string(root().join("cases/worlds/testworld_t21.toml")).unwrap();
    let hm = root().join("worlds/testworld.npy");
    let mut s = base.replace(
        "geography = \"worlds/testworld.npy\"",
        &format!("geography = \"{}\"", hm.display()),
    );
    if let Some(y) = year {
        s = s.replace(
            "year = \"365.25day\"",
            &format!("year = \"{y}\"\nallow_inconsistent = true"),
        );
    }
    if let Some(v) = veg {
        s.push_str("\n[vegetation]\n");
        s.push_str(v);
        s.push('\n');
    }
    from_config(&Config::parse(&s).unwrap()).unwrap()
}

/// The test world at T21 with `[surface.land] ice = "<ice>"` (if given), a `[vegetation]` block
/// and an optional year; errors returned.
fn world_ice(
    veg: &str,
    year: Option<&str>,
    ice: Option<&std::path::Path>,
) -> Result<Primitive, String> {
    let base = std::fs::read_to_string(root().join("cases/worlds/testworld_t21.toml")).unwrap();
    let hm = root().join("worlds/testworld.npy");
    let mut s = base.replace(
        "geography = \"worlds/testworld.npy\"",
        &format!("geography = \"{}\"", hm.display()),
    );
    if let Some(y) = year {
        s = s.replace(
            "year = \"365.25day\"",
            &format!("year = \"{y}\"\nallow_inconsistent = true"),
        );
    }
    if let Some(f) = ice {
        assert!(s.contains("[surface.land]\n"));
        s = s.replace(
            "[surface.land]\n",
            &format!("[surface.land]\nice = \"{}\"\n", f.display()),
        );
    }
    s.push_str("\n[vegetation]\n");
    s.push_str(veg);
    s.push('\n');
    from_config(&Config::parse(&s).map_err(|e| e.to_string())?)
}

fn try_world(veg: &str) -> Result<Primitive, String> {
    let base = std::fs::read_to_string(root().join("cases/worlds/testworld_t21.toml")).unwrap();
    let hm = root().join("worlds/testworld.npy");
    let s = base.replace(
        "geography = \"worlds/testworld.npy\"",
        &format!("geography = \"{}\"", hm.display()),
    ) + "\n[vegetation]\n"
        + veg
        + "\n";
    from_config(&Config::parse(&s).unwrap())
}

fn tmp(name: &str) -> std::path::PathBuf {
    std::env::temp_dir().join(format!("toyclim_vegt_{}_{name}", std::process::id()))
}

#[test]
fn start_modes() {
    let off = world(None, None);
    let s0 = off.surface.as_ref().unwrap();
    let land: Vec<usize> = (0..s0.len())
        .filter(|&p| s0.land_fraction[p] > 0.0)
        .collect();
    let glacier = land[land.len() / 2];
    // forest with one glacier point, built by hand on the vegetation-off surface
    let mut sfc = s0.clone();
    sfc.snow[glacier] = sfc.params.snow_cap;
    let frac: Vec<f64> = land.iter().map(|&p| sfc.bucket[p] / 150.0).collect();
    let rows = off.tr.grid.weights.clone();
    let vc = |init: &str| {
        let text = format!("[vegetation]\nmode = \"prognostic\"\ninit = \"{init}\"\n");
        let c: toml::Value = toml::from_str(&text).unwrap();
        c["vegetation"]
            .clone()
            .try_into::<crate::config::VegetationConfig>()
            .unwrap()
    };
    let year = off.orbit.as_ref().unwrap().year;
    PeVegetation::setup(&vc("forest"), &mut sfc, &rows, off.tr.nlon(), year, None).unwrap();
    let g = sfc.vegetation.as_ref().unwrap();
    let mut forest = 0;
    for p in 0..sfc.len() {
        let want = if sfc.land_fraction[p] > 0.0 && p != glacier {
            1.0
        } else {
            0.0
        };
        assert_eq!((g.tree[p], g.vegetated[p]), (want, want), "point {p}");
        forest += (want == 1.0) as usize;
    }
    for (i, &p) in land.iter().enumerate() {
        let r = sfc.bucket[p] / sfc.bucket_capacity(p);
        assert!(
            (r - frac[i]).abs() <= 1e-12 * frac[i].max(1e-300),
            "bucket at {p}"
        );
    }
    eprintln!(
        "forest: {forest} of {} land points (one glacier); bucket fraction kept, e.g. {:.4} of {} kg m-2",
        land.len(),
        frac[0],
        sfc.bucket_capacity(land[0])
    );
    for init in ["desert", "diagnosed"] {
        let m = world(
            Some(&format!("mode = \"prognostic\"\ninit = \"{init}\"")),
            None,
        );
        let s = m.surface.as_ref().unwrap();
        let g = s.vegetation.as_ref().unwrap();
        assert!(
            g.tree.iter().chain(&g.vegetated).all(|&x| x == 0.0),
            "{init}"
        );
        for (i, &p) in land.iter().enumerate() {
            let r = s.bucket[p] / s.bucket_capacity(p);
            assert!((r - frac[i]).abs() <= 1e-12 * frac[i].max(1e-300));
        }
    }
}

#[test]
fn map_start() {
    let off = world(None, None);
    let (nlat, nlon) = (off.tr.nlat(), off.tr.nlon());
    let n = nlat * nlon;
    let mut data = vec![0.0f64; 2 * n];
    for p in 0..n {
        data[p] = (p % 7) as f64 / 6.0; // f
        data[n + p] = (p % 5) as f64 / 4.0; // v
    }
    let f64_file = tmp("map64.npy");
    crate::io::npy::write(&f64_file, &data, &[2, nlat, nlon]).unwrap();
    let f32_file = tmp("map32.npy");
    let d32: Vec<f32> = data.iter().map(|&x| x as f32).collect();
    crate::io::npy::write(&f32_file, &d32, &[2, nlat, nlon]).unwrap();
    for (file, tol) in [(&f64_file, 0.0), (&f32_file, 1e-7)] {
        let m = world(
            Some(&format!(
                "mode = \"prognostic\"\ninit = \"map:{}\"",
                file.display()
            )),
            None,
        );
        let s = m.surface.as_ref().unwrap();
        let g = s.vegetation.as_ref().unwrap();
        for p in 0..n {
            let (f, v) = if s.land_fraction[p] > 0.0 {
                (data[p].min(data[n + p]), data[n + p])
            } else {
                (0.0, 0.0)
            };
            assert!((g.tree[p] - f).abs() <= tol && (g.vegetated[p] - v).abs() <= tol);
        }
    }
    let wrong = tmp("map_wrong.npy");
    crate::io::npy::write(&wrong, &data[..n], &[1, nlat, nlon]).unwrap();
    let mut bad = data.clone();
    bad[3] = 1.5;
    let high = tmp("map_high.npy");
    crate::io::npy::write(&high, &bad, &[2, nlat, nlon]).unwrap();
    bad[3] = f64::NAN;
    let nan = tmp("map_nan.npy");
    crate::io::npy::write(&nan, &bad, &[2, nlat, nlon]).unwrap();
    for (file, why) in [(&wrong, "shape"), (&high, "outside"), (&nan, "outside")] {
        let err = try_world(&format!(
            "mode = \"prognostic\"\ninit = \"map:{}\"",
            file.display()
        ))
        .err()
        .unwrap();
        eprintln!("{why}: {err}");
        assert!(
            err.contains(why) && err.contains(&file.display().to_string()),
            "{err}"
        );
    }
    assert_eq!(
        read_map(&f64_file.display().to_string(), nlat, nlon)
            .unwrap()
            .0
            .len(),
        n
    );
    for f in [&f64_file, &f32_file, &wrong, &high, &nan] {
        std::fs::remove_file(f).ok();
    }
}

#[test]
#[ignore]
fn diagnosed_start_takes_first_climatology() {
    let mut m = world(
        Some("mode = \"prognostic\"\ninit = \"diagnosed\"\nyears = 1"),
        Some("6day"),
    );
    let steps = (6.0 * 86400.0 / m.dt()).round() as usize;
    for k in 0..steps {
        let g = m.surface.as_ref().unwrap().vegetation.as_ref().unwrap();
        assert!(
            g.vegetated.iter().all(|&x| x == 0.0),
            "vegetated before day 6, step {k}"
        );
        m.step();
    }
    let ctl = m.vegetation.as_ref().unwrap();
    assert_eq!(ctl.diagnosed_day, Some(6.0));
    let last = ctl.last.as_ref().unwrap();
    let s = m.surface.as_ref().unwrap();
    let g = s.vegetation.as_ref().unwrap();
    let mut vegetated = 0;
    for p in 0..s.len() {
        if s.land_fraction[p] > 0.0 {
            let (f, v) = g.params.equilibrium(&last[p]);
            assert_eq!(
                (g.tree[p], g.vegetated[p]),
                (f.min(v.clamp(0.0, 1.0)), v.clamp(0.0, 1.0))
            );
            vegetated += (v > 0.0) as usize;
        }
    }
    eprintln!("diagnosed at day 6: {vegetated} land points vegetated");
    assert!(vegetated > 0);
}

#[test]
fn restart_without_vegetation() {
    let mut off = world(None, None);
    for _ in 0..3 {
        off.step();
    }
    // one land point a glacier in the restart (not at the cold start of the loading run)
    let sf = off.surface.as_mut().unwrap();
    let land: Vec<usize> = (0..sf.len())
        .filter(|&p| sf.land_fraction[p] > 0.0)
        .collect();
    let glacier = land[land.len() / 3];
    sf.snow[glacier] = sf.params.snow_cap;
    let frac: Vec<f64> = land.iter().map(|&p| sf.bucket[p] / 150.0).collect();
    let (arrays, scalars) = off.restart_state();
    let t = off.time();
    let mut on = world(Some("mode = \"prognostic\"\ninit = \"forest\""), None);
    let err = on.load_restart_state(&arrays, &scalars).unwrap_err();
    eprintln!("without the key: {err}");
    assert!(err.contains("init_at_restart"), "{err}");
    let mut on = world(
        Some("mode = \"prognostic\"\ninit = \"forest\"\ninit_at_restart = true"),
        None,
    );
    on.load_restart_state(&arrays, &scalars).unwrap();
    assert_eq!(on.time(), t);
    let s = on.surface.as_ref().unwrap();
    let g = s.vegetation.as_ref().unwrap();
    for p in 0..s.len() {
        let want = (s.land_fraction[p] > 0.0 && p != glacier) as u8 as f64;
        assert_eq!((g.tree[p], g.vegetated[p]), (want, want), "point {p}");
    }
    for (i, &p) in land.iter().enumerate() {
        let r = s.bucket[p] / s.bucket_capacity(p);
        assert!(
            (r - frac[i]).abs() <= 1e-12 * frac[i].max(1e-300),
            "bucket at {p}"
        );
    }
    let acc = on.vegetation.as_ref().unwrap().acc.save_arrays();
    let clock = &acc.iter().find(|(n, _)| *n == "veg_acc_clock").unwrap().1;
    let year = on.orbit.as_ref().unwrap().year;
    eprintln!(
        "with the key: restart at day {:.4}, climatology counted from day {:.4}, ends after orbit {}",
        t / 86400.0,
        clock[1] / 86400.0,
        clock[0]
    );
    assert_eq!(clock[1], year * (t / year).ceil());
    assert_eq!(clock[0], (t / year).ceil() + 2.0);
    on.step();
    assert!(on.is_finite());
    // the other way: a restart with vegetation, loaded by a run with it off, is refused
    let (arrays, scalars) = on.restart_state();
    let mut off = world(None, None);
    let err = off.load_restart_state(&arrays, &scalars).unwrap_err();
    eprintln!("vegetation restart, run without: {err}");
    assert!(err.contains("[vegetation] on"), "{err}");
}

#[test]
fn output_fields_only_with_vegetation() {
    let off = world(None, None);
    let names = ["treefrac", "vegfrac", "mrsofc"];
    for n in names {
        assert!(!off.field_names().contains(&n));
        assert!(off.field(n).is_none());
    }
    let on = world(Some("mode = \"prognostic\"\ninit = \"forest\""), None);
    let s = on.surface.as_ref().unwrap();
    let g = s.vegetation.as_ref().unwrap();
    for n in names {
        assert!(on.field_names().contains(&n), "{n}");
        let x = on.field(n).unwrap().data;
        for p in 0..s.len() {
            let want = match n {
                "treefrac" => g.tree[p],
                "vegfrac" => g.vegetated[p],
                _ if s.land_fraction[p] > 0.0 => s.bucket_capacity(p),
                _ => 0.0,
            };
            assert_eq!(x[p], want as crate::Real, "{n} at {p}");
        }
    }
}

#[test]
fn ragged_veg_steps_refused() {
    let veg = "mode = \"prognostic\"\ninit = \"forest\"";
    let step = |k: f64| VegStep {
        day: 730.5 * k,
        largest: 0.5 / k,
        p95: 0.25 / k,
        mean: 0.125 / k,
        tree: 0.6,
        vegetated: 0.9,
        bucket_capacity: 200.0 + k,
    };
    let mut a = world(Some(veg), None);
    for n in [1, 2] {
        a.vegetation.as_mut().unwrap().steps = (1..=n).map(|k| step(k as f64)).collect();
        let (arrays, scalars) = a.restart_state();
        let mut b = world(Some(veg), None);
        b.load_restart_state(&arrays, &scalars).unwrap();
        assert_eq!(
            b.vegetation.as_ref().unwrap().steps,
            a.vegetation.as_ref().unwrap().steps,
            "{n} steps"
        );
    }
    // two steps, cut inside the second
    let (mut arrays, scalars) = a.restart_state();
    let st = arrays.iter_mut().find(|(n, _)| n == "veg_steps").unwrap();
    let keep = st.1.len() - 2;
    st.1.truncate(keep);
    let mut b = world(Some(veg), None);
    let err = b.load_restart_state(&arrays, &scalars).unwrap_err();
    eprintln!("ragged: {err}");
    assert!(
        err.contains("veg_steps") && err.contains("refused"),
        "{err}"
    );
}

/// An ice map for the test world: 1.0, 0.5 and 0.4999 on three land points and 1.0 on a sea
/// point; returns the file and the points (glacier, glacier, not, sea).
fn ice_map(name: &str) -> (std::path::PathBuf, [usize; 4]) {
    let probe = world(None, None);
    let s = probe.surface.as_ref().unwrap();
    let (nlat, nlon) = (probe.tr.nlat(), probe.tr.nlon());
    let land: Vec<usize> = (0..s.len()).filter(|&p| s.land_fraction[p] > 0.0).collect();
    let sea = (0..s.len()).find(|&p| s.land_fraction[p] == 0.0).unwrap();
    let pts = [land[0], land[land.len() / 2], land[land.len() - 1], sea];
    let mut ice = vec![0.0f64; nlat * nlon];
    ice[pts[0]] = 1.0;
    ice[pts[1]] = 0.5;
    ice[pts[2]] = 0.4999;
    ice[pts[3]] = 1.0;
    let f = tmp(name);
    crate::io::npy::write(&f, &ice, &[nlat, nlon]).unwrap();
    (f, pts)
}

#[test]
fn ice_map_glaciers() {
    let (file, pts) = ice_map("ice.npy");
    let probe = world(None, None);
    let (nlat, nlon) = (probe.tr.nlat(), probe.tr.nlon());
    let ones = tmp("ones.npy");
    crate::io::npy::write(&ones, &vec![1.0f64; 2 * nlat * nlon], &[2, nlat, nlon]).unwrap();
    let map = format!("map:{}", ones.display());
    for init in ["forest", "desert", "diagnosed", map.as_str()] {
        let veg = format!("mode = \"prognostic\"\ninit = \"{init}\"");
        let m = world_ice(&veg, None, Some(&file)).unwrap();
        let g = m.surface.as_ref().unwrap().vegetation.as_ref().unwrap();
        for p in &pts[..2] {
            assert_eq!(
                (g.tree[*p], g.vegetated[*p]),
                (0.0, 0.0),
                "{init}: glacier {p}"
            );
        }
        let want = if init == "forest" || init.starts_with("map:") {
            1.0
        } else {
            0.0
        };
        assert_eq!(
            (g.tree[pts[2]], g.vegetated[pts[2]]),
            (want, want),
            "{init}: ice 0.4999"
        );
        let r = m.vegetation.as_ref().unwrap().report();
        assert_eq!(r["ice_glacier_points"].as_u64(), Some(2), "{init}");
    }
    // without the key the record has no count
    let m = world(Some("mode = \"prognostic\"\ninit = \"forest\""), None);
    assert!(m
        .vegetation
        .as_ref()
        .unwrap()
        .report()
        .get("ice_glacier_points")
        .is_none());
    // a restart keeps the glaciers bare
    let veg = "mode = \"prognostic\"\ninit = \"forest\"";
    let mut a = world_ice(veg, None, Some(&file)).unwrap();
    a.step();
    let (arrays, scalars) = a.restart_state();
    let mut b = world_ice(veg, None, Some(&file)).unwrap();
    b.load_restart_state(&arrays, &scalars).unwrap();
    let g = b.surface.as_ref().unwrap().vegetation.as_ref().unwrap();
    for p in &pts[..2] {
        assert_eq!(
            (g.tree[*p], g.vegetated[*p]),
            (0.0, 0.0),
            "restart: glacier {p}"
        );
    }
    // a restart written without the map (forest on the glaciers) is set bare by a run with it
    let mut a = world(Some(veg), None);
    a.step();
    let ga = a.surface.as_ref().unwrap().vegetation.as_ref().unwrap();
    assert_eq!(ga.tree[pts[0]], 1.0);
    let (arrays, scalars) = a.restart_state();
    let mut b = world_ice(veg, None, Some(&file)).unwrap();
    b.load_restart_state(&arrays, &scalars).unwrap();
    let g = b.surface.as_ref().unwrap().vegetation.as_ref().unwrap();
    for p in &pts[..2] {
        assert_eq!(
            (g.tree[*p], g.vegetated[*p]),
            (0.0, 0.0),
            "restart without map: {p}"
        );
    }
    assert_eq!(g.tree[pts[2]], 1.0);
    b.step();
    assert!(b.is_finite());
    // refused maps
    let wrong = tmp("ice_wrong.npy");
    crate::io::npy::write(&wrong, &vec![0.0f64; nlat * nlon], &[1, nlat, nlon]).unwrap();
    let err = world_ice(veg, None, Some(&wrong)).err().unwrap();
    eprintln!("wrong shape: {err}");
    assert!(
        err.contains("shape") && err.contains("ice_wrong.npy"),
        "{err}"
    );
    let big = tmp("ice_big.npy");
    let mut x = vec![0.0f64; nlat * nlon];
    x[3] = 1.5;
    crate::io::npy::write(&big, &x, &[nlat, nlon]).unwrap();
    let err = world_ice(veg, None, Some(&big)).err().unwrap();
    eprintln!("value 1.5: {err}");
    assert!(
        err.contains("outside") && err.contains("ice_big.npy"),
        "{err}"
    );
    // an all-zero map changes nothing
    let zero = tmp("ice_zero.npy");
    crate::io::npy::write(&zero, &vec![0.0f64; nlat * nlon], &[nlat, nlon]).unwrap();
    for init in ["forest", "diagnosed"] {
        let veg = format!("mode = \"prognostic\"\ninit = \"{init}\"");
        let mut with = world_ice(&veg, None, Some(&zero)).unwrap();
        let mut without = world(Some(&veg), None);
        for _ in 0..3 {
            with.step();
            without.step();
        }
        let (sa, sb) = (
            with.surface.as_ref().unwrap(),
            without.surface.as_ref().unwrap(),
        );
        let (ga, gb) = (
            sa.vegetation.as_ref().unwrap(),
            sb.vegetation.as_ref().unwrap(),
        );
        assert_eq!(ga.tree, gb.tree, "{init}");
        assert_eq!(ga.vegetated, gb.vegetated, "{init}");
        assert_eq!(sa.bucket, sb.bucket, "{init}");
        assert_eq!(sa.snow, sb.snow, "{init}");
        assert_eq!(
            with.restart_state().0,
            without.restart_state().0,
            "{init}: restart arrays"
        );
    }
    for f in [&file, &ones, &wrong, &big, &zero] {
        std::fs::remove_file(f).ok();
    }
}

#[test]
#[ignore]
fn ice_glaciers_stay_bare_after_diagnosed_start() {
    let (file, pts) = ice_map("ice_diag.npy");
    let mut m = world_ice(
        "mode = \"prognostic\"\ninit = \"diagnosed\"\nyears = 1",
        Some("6day"),
        Some(&file),
    )
    .unwrap();
    let steps = (6.0 * 86400.0 / m.dt()).round() as usize;
    for _ in 0..steps {
        m.step();
    }
    assert!(m.vegetation.as_ref().unwrap().diagnosed_day.is_some());
    let g = m.surface.as_ref().unwrap().vegetation.as_ref().unwrap();
    for p in &pts[..2] {
        assert_eq!((g.tree[*p], g.vegetated[*p]), (0.0, 0.0), "glacier {p}");
    }
    let vegetated = g.vegetated.iter().filter(|&&v| v > 0.0).count();
    eprintln!("day 6: {vegetated} points vegetated, the 2 glaciers bare");
    assert!(vegetated > 0);
    std::fs::remove_file(file).ok();
}

#[test]
fn earth_ice_map_glaciers_at_cold_start() {
    for (t, case) in [(21, "t21_trial.toml"), (42, "t42_forest_start.toml")] {
        let ice = root().join(format!("reference/derived/t{t}/land_ice.npy"));
        if !ice.exists() {
            eprintln!(
                "SKIP: {} missing (tools/fetch_reference.py --landice)",
                ice.display()
            );
            continue;
        }
        let base = std::fs::read_to_string(root().join("cases/bench/pv").join(case)).unwrap();
        // paths of the case are relative to the repository root
        let r = root().display().to_string();
        let mut s = base
            .replace("\"reference/", &format!("\"{r}/reference/"))
            .replace("\"cases/", &format!("\"{r}/cases/"));
        if !s.contains("\nice = ") {
            assert!(s.contains("[surface.land]\n"));
            s = s.replace(
                "[surface.land]\n",
                &format!("[surface.land]\nice = \"{}\"\n", ice.display()),
            );
        }
        if let Some(i) = s.find("\n[vegetation]") {
            s.truncate(i);
        }
        s.push_str("\n[vegetation]\nmode = \"prognostic\"\ninit = \"forest\"\n");
        let m = from_config(&Config::parse(&s).unwrap()).unwrap();
        let (map, _) = crate::io::npy::read::<f32>(&ice).unwrap();
        let sf = m.surface.as_ref().unwrap();
        let g = sf.vegetation.as_ref().unwrap();
        let (mut ice_land, mut land, mut south, mut forest_south) = (0, 0, 0, 0);
        let nlon = m.tr.nlon();
        for p in 0..sf.len() {
            if sf.land_fraction[p] > 0.0 {
                land += 1;
                if map[p] >= 0.5 {
                    ice_land += 1;
                    assert_eq!(
                        (g.tree[p], g.vegetated[p]),
                        (0.0, 0.0),
                        "T{t} ice point {p}"
                    );
                }
                if m.tr.grid.lat[p / nlon] < (-60f64).to_radians() {
                    south += 1;
                    forest_south += (g.tree[p] > 0.0) as usize;
                }
            }
        }
        let r = m.vegetation.as_ref().unwrap().report();
        eprintln!(
            "Earth T{t}: {ice_land} of {land} land points glacier by the ice map; south of 60°S \
             {forest_south} of {south} land points start as forest"
        );
        assert_eq!(r["ice_glacier_points"].as_u64(), Some(ice_land as u64));
        assert!(ice_land > 0);
    }
}
