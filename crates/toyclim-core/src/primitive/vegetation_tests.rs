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
//! - `ragged_veg_steps_refused` (coordinator ruling R10, 2026-12-20): a restart whose
//!   `veg_steps` holds one or two whole steps (7 or 14 values; an odd count comes back with the
//!   packing's one zero in the f64 build) loads them exactly; one whose `veg_steps` is cut inside
//!   a step is refused with a message naming `veg_steps`.
//! - `fixed_holds_the_cover` (V4 of the vegetation side line; written before the key): on a 6-day
//!   orbit with `years = 1` a run started from a map with `coupling = "fixed"` has bit for bit the
//!   map's fractions after 13 days, where the coupled twin has moved them twice; the whole model
//!   state equals bit for bit that of the coupled twin with `years` longer than the run (the trick
//!   the key replaces). `diagnosed` with `fixed` is refused.
//! - `fixed_restarts`: a fixed run takes the cover of a coupled run's restart, whatever its `init`
//!   and the restart's coupling; it refuses one that still waits for the diagnosed start; its own
//!   restart loads into a fixed run bit for bit and is refused by a coupled one (`"fixed"` in the
//!   message); from a vegetation-off restart it needs `init_at_restart` as every coupling does.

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
    PeVegetation::setup(&vc("forest"), &mut sfc, &rows, off.tr.nlon(), year).unwrap();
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

/// Tree and vegetated fractions, bit for bit.
fn cover_bits(m: &Primitive) -> Vec<u64> {
    let g = m.surface.as_ref().unwrap().vegetation.as_ref().unwrap();
    g.tree
        .iter()
        .chain(&g.vegetated)
        .map(|x| x.to_bits())
        .collect()
}

/// The restart arrays but for the vegetation controller's own.
fn state_without_controller(m: &Primitive) -> Vec<(String, Vec<crate::Complex>)> {
    let (a, _) = m.restart_state();
    a.into_iter()
        .filter(|(n, _)| !n.starts_with("veg_"))
        .collect()
}

#[test]
#[ignore]
fn fixed_holds_the_cover() {
    let off = world(None, None);
    let (nlat, nlon) = (off.tr.nlat(), off.tr.nlon());
    let n = nlat * nlon;
    let data: Vec<f64> = (0..2 * n).map(|i| if i < n { 0.3 } else { 0.7 }).collect();
    let file = tmp("held.npy");
    crate::io::npy::write(&file, &data, &[2, nlat, nlon]).unwrap();
    let block = |rest: &str| {
        format!(
            "mode = \"prognostic\"\ninit = \"map:{}\"\n{rest}",
            file.display()
        )
    };
    let mut held = world(
        Some(&block("coupling = \"fixed\"\nyears = 1")),
        Some("6day"),
    );
    let mut trick = world(Some(&block("years = 9")), Some("6day"));
    let mut moving = world(Some(&block("years = 1")), Some("6day"));
    let start = cover_bits(&held);
    assert!(start.iter().any(|&b| b == 0.7f64.to_bits()));
    let steps = (13.0 * 86400.0 / held.dt()).round() as usize;
    for _ in 0..steps {
        held.step();
        trick.step();
        moving.step();
    }
    assert_eq!(cover_bits(&held), start);
    assert_eq!(moving.vegetation.as_ref().unwrap().steps.len(), 2);
    assert_ne!(cover_bits(&moving), start);
    assert!(state_without_controller(&held) == state_without_controller(&trick));
    let r = held.vegetation.as_ref().unwrap().report();
    eprintln!("{r}");
    assert_eq!(r["coupling"], "fixed");
    assert!(held.vegetation.as_ref().unwrap().steps.is_empty());
    std::fs::remove_file(&file).ok();
}

#[test]
fn fixed_restarts() {
    let year = Some("6day");
    let block = "[vegetation]\nmode = \"prognostic\"\ncoupling = \"fixed\"\n";
    let base = std::fs::read_to_string(root().join("cases/worlds/testworld_t21.toml")).unwrap();
    let refused = Config::parse(&format!("{base}\n{block}"))
        .unwrap_err()
        .to_string();
    assert!(refused.contains("diagnosed"), "{refused}");
    let held = "mode = \"prognostic\"\ninit = \"desert\"\ncoupling = \"fixed\"";
    for coupling in ["asynchronous", "synchronous"] {
        let veg = format!("mode = \"prognostic\"\ninit = \"forest\"\ncoupling = \"{coupling}\"");
        let mut a = world(Some(&veg), year);
        for _ in 0..3 {
            a.step();
        }
        let (arrays, scalars) = a.restart_state();
        let mut b = world(Some(held), year);
        assert_ne!(cover_bits(&a), cover_bits(&b));
        b.load_restart_state(&arrays, &scalars).unwrap();
        assert_eq!(cover_bits(&a), cover_bits(&b));
        // its own restart: a fixed run goes on bit for bit, a coupled one refuses
        let (arrays, scalars) = b.restart_state();
        let mut c = world(Some(held), year);
        c.load_restart_state(&arrays, &scalars).unwrap();
        for _ in 0..3 {
            b.step();
            c.step();
        }
        assert!(b.restart_state().0 == c.restart_state().0);
        let err = world(Some(&veg), year)
            .load_restart_state(&arrays, &scalars)
            .unwrap_err();
        eprintln!("{coupling}: {err}");
        assert!(err.contains("\"fixed\""), "{err}");
    }
    let (arrays, scalars) = world(Some("mode = \"prognostic\""), year).restart_state();
    let err = world(Some(held), year)
        .load_restart_state(&arrays, &scalars)
        .unwrap_err();
    assert!(err.contains("diagnosed start"), "{err}");
    let (arrays, scalars) = world(None, year).restart_state();
    let err = world(Some(held), year)
        .load_restart_state(&arrays, &scalars)
        .unwrap_err();
    assert!(err.contains("init_at_restart"), "{err}");
}
