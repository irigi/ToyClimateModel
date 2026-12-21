//! PV in 3-D, guide step 2 (`docs/plans/guides/vegetation-3d.md`): the vegetation hook in the
//! 3-D model, run through the binary. All ignored (release, about a minute each).
//!
//! The world is the test world at T21 (`cases/worlds/testworld_t21.toml`, gray radiation, 20 m
//! slab, seasons, diurnal cycle) with `[vegetation] mode = "prognostic"` added.
//!
//! Pass rules, written before the first run:
//!
//! - `vegetation_fixed_fractions_closure`: 6 days, Earth's year, `init = "forest"` (the
//!   fractions cannot move: the first climatology ends after 2 orbits). The energy closure of
//!   the atmosphere and the system water closure of `run_health.json` with vegetation on are
//!   within the P2 limits (0.5 W m⁻², 1e-3 mm/day) and no worse than the same run with
//!   vegetation off: |on| ≤ max(2 |off|, |off| + 0.01 W m⁻²) for energy and
//!   |on| ≤ max(2 |off|, |off| + 1e-5 mm/day) for water. Both are printed.
//! - `vegetation_threads_and_restart_bitwise`: a 6-day orbit (`year = "6day"`, so climatologies
//!   complete inside the run), `init = "diagnosed"`, `years = 1`, 20 days: the diagnosed start at
//!   day 6 and accelerated steps at days 12 and 18. Every output file and the restart arrays of
//!   the vegetation are byte-identical for 1 and 4 threads, and for 10 days + a restart to day
//!   20 against 20 days uninterrupted; the vegetation record of `run_health.json` is equal; the
//!   record has the diagnosed start and two steps.
//! - `vegetation_restart_before_diagnosed_start_bitwise` (coordinator ruling R9, 2026-12-20): the
//!   same run restarted at day 4, while the diagnosed start still waits (`diagnose = true` in
//!   the restart): every output file and the vegetation arrays of the restart are byte-identical
//!   to the uninterrupted 20 days, the vegetation record is equal and has its diagnosed start at
//!   day 6.
//! - `vegetation_synchronous_restart_bitwise` (ruling R9): `coupling = "synchronous"`, a 6-day
//!   orbit, `init = "forest"`, 20 days, restarted at day 10 (an output time), after the first orbit's climatology
//!   (`veg_last` in the restart) and while the daily relaxation moves the fractions: byte-identical
//!   to the uninterrupted run as above; the day-10 restart holds `veg_last` and its tree fraction
//!   differs from the day-5 restart's (the relaxation has moved it).

use std::path::{Path, PathBuf};
use std::process::Command;

fn root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..")
}

fn tmp(name: &str) -> PathBuf {
    std::env::temp_dir().join(format!("toyclim_veg_{}_{name}", std::process::id()))
}

/// The test world at T21 with `length`, outputs every 2 days, the climatology from day 1, an
/// optional orbit `year` override and a `[vegetation]` block (None: no block).
fn config(length: &str, year: Option<&str>, veg: Option<&str>) -> String {
    let base = std::fs::read_to_string(root().join("cases/worlds/testworld_t21.toml")).unwrap();
    let hm = root().join("worlds/testworld.npy");
    let mut s = base
        .replace("length = \"455day\"", &format!("length = \"{length}\""))
        .replace("output_every = \"15day\"", "output_every = \"2day\"")
        .replace("start = \"90day\"", "start = \"1day\"")
        .replace(
            "geography = \"worlds/testworld.npy\"",
            &format!("geography = \"{}\"", hm.display()),
        );
    assert!(s.contains(&format!("length = \"{length}\"")));
    if let Some(y) = year {
        s = s.replace(
            "year = \"365.25day\"",
            &format!("year = \"{y}\"\nallow_inconsistent = true"),
        );
        assert!(s.contains("allow_inconsistent"));
    }
    if let Some(v) = veg {
        s.push_str("\n[vegetation]\n");
        s.push_str(v);
        s.push('\n');
    }
    s
}

fn run(cfg: &Path, out: &Path, threads: &str, extra: &[&str]) {
    let st = Command::new(env!("CARGO_BIN_EXE_toyclim"))
        .env("RUST_LOG", "warn")
        .env("RAYON_NUM_THREADS", threads)
        .args(["run", "--config"])
        .arg(cfg)
        .arg("--out")
        .arg(out)
        .args(extra)
        .status()
        .unwrap();
    assert!(st.success());
}

fn health(dir: &Path) -> serde_json::Value {
    serde_json::from_str(&std::fs::read_to_string(dir.join("run_health.json")).unwrap()).unwrap()
}

/// Output files compared byte for byte: fields, stations, climatology, diagnostics, and the
/// vegetation arrays of the restart.
fn files(dir: &Path) -> Vec<PathBuf> {
    let mut v = Vec::new();
    for sub in ["fields", "stations", "climatology", "restart"] {
        let Ok(rd) = std::fs::read_dir(dir.join(sub)) else {
            continue;
        };
        let mut fs: Vec<PathBuf> = rd
            .map(|e| e.unwrap().path())
            .filter(|p| {
                sub != "restart" || p.file_name().unwrap().to_string_lossy().contains("veg")
            })
            .collect();
        fs.sort();
        v.extend(fs);
    }
    v.push(dir.join("diagnostics.csv"));
    v
}

fn assert_same(a: &Path, b: &Path) {
    let (fa, fb) = (files(a), files(b));
    assert_eq!(fa.len(), fb.len(), "different file sets");
    let veg = fa
        .iter()
        .filter(|p| p.to_string_lossy().contains("restart"))
        .count();
    assert!(veg > 0, "no vegetation arrays in the restart");
    for (x, y) in fa.iter().zip(&fb) {
        assert_eq!(x.file_name(), y.file_name());
        assert!(
            std::fs::read(x).unwrap() == std::fs::read(y).unwrap(),
            "{} differs",
            x.display()
        );
    }
    eprintln!("{} files identical ({veg} vegetation arrays)", fa.len());
}

#[test]
#[ignore]
fn vegetation_fixed_fractions_closure() {
    let (cfg_off, cfg_on) = (tmp("off.toml"), tmp("on.toml"));
    std::fs::write(&cfg_off, config("6day", None, None)).unwrap();
    std::fs::write(
        &cfg_on,
        config(
            "6day",
            None,
            Some("mode = \"prognostic\"\ninit = \"forest\""),
        ),
    )
    .unwrap();
    let (a, b) = (tmp("closure_off"), tmp("closure_on"));
    run(&cfg_off, &a, "4", &[]);
    run(&cfg_on, &b, "4", &[]);
    let get = |d: &Path, k: &str| health(d)["closure"][k].as_f64().unwrap();
    let (e0, e1) = (get(&a, "energy_atm_W_m2"), get(&b, "energy_atm_W_m2"));
    let (w0, w1) = (
        get(&a, "water_system_mm_day"),
        get(&b, "water_system_mm_day"),
    );
    eprintln!(
        "energy closure off {e0:+.3e} on {e1:+.3e} W m-2; water off {w0:+.3e} on {w1:+.3e} mm/day"
    );
    let veg = &health(&b)["vegetation"];
    eprintln!("vegetation record: {veg}");
    assert!(veg["steps"].as_array().unwrap().is_empty());
    assert!(e1.abs() <= 0.5 && w1.abs() <= 1e-3);
    assert!(e1.abs() <= (2.0 * e0.abs()).max(e0.abs() + 0.01));
    assert!(w1.abs() <= (2.0 * w0.abs()).max(w0.abs() + 1e-5));
    for d in [&a, &b] {
        std::fs::remove_dir_all(d).ok();
    }
}

#[test]
#[ignore]
fn vegetation_threads_and_restart_bitwise() {
    let cfg = tmp("bitwise.toml");
    std::fs::write(
        &cfg,
        config(
            "20day",
            Some("6day"),
            Some("mode = \"prognostic\"\ninit = \"diagnosed\"\nyears = 1"),
        ),
    )
    .unwrap();
    let (a, b, c) = (tmp("t1"), tmp("t4"), tmp("restart"));
    run(&cfg, &a, "1", &[]);
    run(&cfg, &b, "4", &[]);
    assert_same(&a, &b);
    run(&cfg, &c, "4", &["--length", "10day"]);
    let r = c.join("restart");
    run(&cfg, &c, "2", &["--restart", r.to_str().unwrap()]);
    assert_same(&a, &c);
    let (va, vb, vc) = (
        health(&a)["vegetation"].clone(),
        health(&b)["vegetation"].clone(),
        health(&c)["vegetation"].clone(),
    );
    eprintln!("vegetation record: {va}");
    assert_eq!(va, vb);
    assert_eq!(va, vc);
    assert!(va["diagnosed_day"].as_f64().is_some());
    assert_eq!(va["steps"].as_array().unwrap().len(), 2);
    for d in [&a, &b, &c] {
        std::fs::remove_dir_all(d).ok();
    }
}

/// 20 days of `veg` on a 6-day orbit, once uninterrupted and once restarted at `at`; returns
/// the two output folders (the caller removes them) after checking that they are identical.
fn restart_pair(name: &str, veg: &str, at: &str) -> (PathBuf, PathBuf) {
    let cfg = tmp(&format!("{name}.toml"));
    std::fs::write(&cfg, config("20day", Some("6day"), Some(veg))).unwrap();
    let (a, c) = (tmp(&format!("{name}_a")), tmp(&format!("{name}_c")));
    run(&cfg, &a, "4", &[]);
    run(&cfg, &c, "4", &["--length", at]);
    let r = c.join("restart");
    let keep = tmp(&format!("{name}_r"));
    std::fs::create_dir_all(&keep).unwrap();
    for e in std::fs::read_dir(&r).unwrap() {
        let e = e.unwrap().path();
        std::fs::copy(&e, keep.join(e.file_name().unwrap())).unwrap();
    }
    run(&cfg, &c, "2", &["--restart", keep.to_str().unwrap()]);
    assert_same(&a, &c);
    let (va, vc) = (
        health(&a)["vegetation"].clone(),
        health(&c)["vegetation"].clone(),
    );
    eprintln!("vegetation record: {va}");
    assert_eq!(va, vc);
    (a, c)
}

#[test]
#[ignore]
fn vegetation_restart_before_diagnosed_start_bitwise() {
    let (a, c) = restart_pair(
        "diag_early",
        "mode = \"prognostic\"\ninit = \"diagnosed\"\nyears = 1",
        "4day",
    );
    let r = tmp("diag_early_r");
    let ctl = std::fs::read(r.join("veg_ctl.npy")).unwrap();
    assert!(!ctl.is_empty());
    let va = health(&a)["vegetation"].clone();
    assert_eq!(va["diagnosed_day"].as_f64(), Some(6.0));
    assert_eq!(va["steps"].as_array().unwrap().len(), 2);
    for d in [&a, &c, &r] {
        std::fs::remove_dir_all(d).ok();
    }
}

#[test]
#[ignore]
fn vegetation_synchronous_restart_bitwise() {
    let veg = "mode = \"prognostic\"\ninit = \"forest\"\ncoupling = \"synchronous\"";
    let (a, c) = restart_pair("sync", veg, "10day");
    let r10 = tmp("sync_r");
    assert!(r10.join("veg_last.npy").exists(), "no veg_last at day 10");
    let cfg = tmp("sync.toml");
    let d = tmp("sync_d");
    run(&cfg, &d, "4", &["--length", "5day"]);
    assert!(
        !d.join("restart/veg_last.npy").exists(),
        "veg_last before the first orbit"
    );
    let tree = |dir: &Path| std::fs::read(dir.join("grid_veg_tree.npy")).unwrap();
    assert!(
        tree(&r10) != tree(&d.join("restart")),
        "the daily relaxation did not move the tree fraction by day 10"
    );
    for x in [&a, &c, &d, &r10] {
        std::fs::remove_dir_all(x).ok();
    }
}
