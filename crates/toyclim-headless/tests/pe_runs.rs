//! M6: determinism across thread counts and bitwise restarts for the primitive-equation
//! model with physics, stations and climatology.

use std::path::{Path, PathBuf};
use std::process::Command;

const CFG: &str = r#"
model = "primitive"
truncation = 21
levels = 10
dt = "30min"
length = "10day"
output_every = "2day"
output_fields = ["u", "t", "ps", "t850"]
initial_condition = { case = "rest", temperature = 300.0, noise = 0.1, seed = 7 }
station_every = "3h"
station_fields = ["ps", "t850", "u"]
[[stations]]
name = "a"
lat = 45.0
lon = 10.0
[[stations]]
name = "b"
lat = -20.0
lon = 200.0
[diffusion]
temperature = "sigma"
[dynamics]
energy_fixer = false
tracer_transport = "spectral"
[planet]
preset = "earth"
[forcing]
type = "held_suarez"
[climatology]
start = "4day"
every = "6h"
maps = ["ps", "t850"]
"#;

fn tmp(name: &str) -> PathBuf {
    std::env::temp_dir().join(format!("toyclim_pe_{}_{name}", std::process::id()))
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

/// All files under `dir` except meta.json (it echoes the run options) and restart dirs.
fn files(dir: &Path) -> Vec<PathBuf> {
    let mut v = Vec::new();
    for sub in ["fields", "stations", "climatology"] {
        let d = dir.join(sub);
        let Ok(rd) = std::fs::read_dir(&d) else {
            continue;
        };
        let mut fs: Vec<PathBuf> = rd.map(|e| e.unwrap().path()).collect();
        fs.sort();
        v.extend(fs);
    }
    v.push(dir.join("diagnostics.csv"));
    v
}

fn assert_same(a: &Path, b: &Path) {
    let fa = files(a);
    let fb = files(b);
    assert_eq!(fa.len(), fb.len(), "different file sets");
    for (x, y) in fa.iter().zip(&fb) {
        assert_eq!(x.file_name(), y.file_name());
        assert!(
            std::fs::read(x).unwrap() == std::fs::read(y).unwrap(),
            "{} differs",
            x.display()
        );
    }
}

#[test]
fn pe_bitwise_across_threads_and_restart() {
    let cfg = tmp("cfg.toml");
    std::fs::write(&cfg, CFG).unwrap();
    let (a, b, c) = (tmp("a"), tmp("b"), tmp("c"));
    run(&cfg, &a, "1", &[]);
    run(&cfg, &b, "4", &[]);
    assert_same(&a, &b);
    // restart: 6 days, then continue to 10
    run(&cfg, &c, "3", &["--length", "6day"]);
    let r = c.join("restart");
    run(&cfg, &c, "2", &["--restart", r.to_str().unwrap()]);
    assert_same(&a, &c);
    for d in [&a, &b, &c] {
        std::fs::remove_dir_all(d).ok();
    }
    std::fs::remove_file(&cfg).ok();
}

/// Question 293: a restart into a folder that already goes past it would count days twice in the
/// climatology: refused before anything is written. Without a climatology it only warns. The true
/// continuation is `pe_bitwise_across_threads_and_restart`.
#[test]
fn restart_into_a_folder_with_later_output() {
    let text = CFG
        .replace("\"10day\"", "\"2day\"")
        .replace("output_every = \"2day\"", "output_every = \"1day\"")
        .replace("start = \"4day\"", "start = \"0day\"");
    let bare = text[..text.find("[climatology]").unwrap()].to_string();
    let snapshot = |d: &Path| -> Vec<(PathBuf, Vec<u8>)> {
        let mut v = files(d);
        v.push(d.join("meta.json"));
        v.into_iter()
            .map(|f| (f.clone(), std::fs::read(&f).unwrap()))
            .collect()
    };
    for (tag, text, refused) in [("clim", &text, true), ("bare", &bare, false)] {
        let cfg = tmp(&format!("again_{tag}.toml"));
        std::fs::write(&cfg, text).unwrap();
        let (first, full) = (
            tmp(&format!("again_{tag}_first")),
            tmp(&format!("again_{tag}_full")),
        );
        run(&cfg, &first, "2", &["--length", "1day"]);
        run(&cfg, &full, "2", &[]);
        let before = snapshot(&full);
        let again = Command::new(env!("CARGO_BIN_EXE_toyclim"))
            .env("RUST_LOG", "warn")
            .args(["run", "--config", cfg.to_str().unwrap()])
            .args(["--out", full.to_str().unwrap()])
            .args(["--restart", first.join("restart").to_str().unwrap()])
            .output()
            .unwrap();
        let err = String::from_utf8_lossy(&again.stderr).to_string();
        assert!(
            err.contains("already holds output up to day 2.000"),
            "{err}"
        );
        if refused {
            assert!(!again.status.success());
            assert!(err.contains("use a new --out"), "{err}");
            assert!(before == snapshot(&full), "the refused run wrote something");
            // a line cut by a kill does not count as output: the rows before it decide
            let csv = full.join("diagnostics.csv");
            let mut cut = std::fs::read(first.join("diagnostics.csv")).unwrap();
            cut.extend_from_slice(b"96,172800,1.0");
            std::fs::write(&csv, cut).unwrap();
            run(
                &cfg,
                &full,
                "2",
                &["--restart", first.join("restart").to_str().unwrap()],
            );
        } else {
            assert!(again.status.success(), "{err}");
        }
        for d in [&first, &full] {
            std::fs::remove_dir_all(d).ok();
        }
        std::fs::remove_file(&cfg).ok();
    }
}

const MOIST: &str = r#"
model = "primitive"
truncation = 21
levels = 12
dt = "30min"
length = "6day"
output_every = "2day"
output_fields = ["q", "t", "precip", "pw"]
initial_condition = { case = "jw06", perturbed = true }
station_every = "1h"
station_fields = ["precip", "pw"]
[[stations]]
name = "eq"
lat = 0.0
lon = 30.0
[moisture]
condensable = "water"
[diffusion]
temperature = "sigma"
[dynamics]
energy_fixer = false
tracer_transport = "spectral"
[planet]
preset = "earth"
[forcing]
type = "moist_held_suarez"
convection = "sbm"
[climatology]
start = "2day"
every = "6h"
maps = ["precip", "evap"]
"#;

/// Moist model (tracer, fixer, SBM): bitwise across thread counts and restarts; physical
/// sanity (it rains, precipitable water stays finite and positive).
#[test]
fn moist_bitwise_and_sane() {
    moist_case(MOIST, "m");
}

/// The same with grid-point semi-Lagrangian humidity transport (SPEC.md §9.8): its grid
/// tracers are restart state, and the departure-point search and the vertical step do not
/// depend on the thread count.
#[test]
fn moist_semi_lagrangian_bitwise_and_sane() {
    let text = MOIST.replace("\"spectral\"", "\"semi_lagrangian\"");
    moist_case(&text, "s");
}

fn moist_case(text: &str, tag: &str) {
    let cfg = tmp(&format!("moist_{tag}.toml"));
    std::fs::write(&cfg, text).unwrap();
    let (a, b, c) = (
        tmp(&format!("{tag}a")),
        tmp(&format!("{tag}b")),
        tmp(&format!("{tag}c")),
    );
    run(&cfg, &a, "1", &[]);
    run(&cfg, &b, "4", &[]);
    assert_same(&a, &b);
    run(&cfg, &c, "2", &["--length", "4day"]);
    let r = c.join("restart");
    run(&cfg, &c, "3", &["--restart", r.to_str().unwrap()]);
    assert_same(&a, &c);
    let (p, _) = toyclim_core::io::npy::read::<f32>(&a.join("fields/precip_000288.npy")).unwrap();
    let (pw, _) = toyclim_core::io::npy::read::<f32>(&a.join("fields/pw_000288.npy")).unwrap();
    assert!(p.iter().all(|x| x.is_finite() && *x >= 0.0));
    assert!(p.iter().any(|x| *x > 0.0), "no precipitation at all");
    assert!(pw.iter().all(|x| x.is_finite() && *x > 0.0 && *x < 200.0));
    for d in [&a, &b, &c] {
        std::fs::remove_dir_all(d).ok();
    }
    std::fs::remove_file(&cfg).ok();
}

/// Land, orography, soil, bucket, snow, slab ocean and sea ice, gray radiation, the K-profile
/// boundary layer with the coupled surface solve (carried state: u*) and orbit together: the model runs, stays
/// finite and keeps the bucket within its bounds; restart is bitwise and the output does
/// not depend on the thread count.
#[test]
fn land_world_runs_and_restarts() {
    let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..");
    let hm = root.join("worlds/testworld.npy");
    let cfg_text = format!(
        r#"
model = "primitive"
truncation = 21
levels = 10
dt = "30min"
length = "4day"
output_every = "2day"
output_fields = ["ts", "bucket", "precip", "orog", "land", "snw", "sic", "sit", "tos", "mrro"]
initial_condition = {{ case = "rest", temperature = 265.0 }}
[moisture]
condensable = "water"
[orbit]
diurnal = true
[surface]
heightmap = "{}"
[diffusion]
temperature = "sigma"
[dynamics]
energy_fixer = false
tracer_transport = "spectral"
[planet]
preset = "earth"
[forcing]
type = "gray_aquaplanet"
"#,
        hm.display()
    );
    let cfg = tmp("land.toml");
    std::fs::write(&cfg, cfg_text).unwrap();
    let (a, a5, c) = (tmp("la"), tmp("lb"), tmp("lc"));
    run(&cfg, &a, "2", &[]);
    run(&cfg, &a5, "5", &[]);
    assert_same(&a, &a5);
    run(&cfg, &c, "2", &["--length", "2day"]);
    let r = c.join("restart");
    run(&cfg, &c, "2", &["--restart", r.to_str().unwrap()]);
    for f in [
        "ts_000192.npy",
        "bucket_000192.npy",
        "precip_000192.npy",
        "snw_000192.npy",
        "sic_000192.npy",
        "sit_000192.npy",
        "tos_000192.npy",
        "mrro_000192.npy",
    ] {
        let x = std::fs::read(a.join("fields").join(f)).unwrap();
        let y = std::fs::read(c.join("fields").join(f)).unwrap();
        assert!(x == y, "{f} differs after restart");
    }
    let (b, _) = toyclim_core::io::npy::read::<f32>(&a.join("fields/bucket_000192.npy")).unwrap();
    let (land, _) = toyclim_core::io::npy::read::<f32>(&a.join("fields/land_000000.npy")).unwrap();
    let (ts, _) = toyclim_core::io::npy::read::<f32>(&a.join("fields/ts_000192.npy")).unwrap();
    assert!(b.iter().all(|&w| (0.0..=150.0).contains(&w)));
    assert!(land.iter().any(|&f| f >= 0.5) && land.iter().any(|&f| f < 0.5));
    assert!(ts.iter().all(|&t| t.is_finite() && t > 150.0 && t < 350.0));
    // a cold start makes snow and sea ice somewhere: the new surface state is exercised
    let (snw, _) = toyclim_core::io::npy::read::<f32>(&a.join("fields/snw_000192.npy")).unwrap();
    let (sic, _) = toyclim_core::io::npy::read::<f32>(&a.join("fields/sic_000192.npy")).unwrap();
    assert!(snw.iter().any(|&s| s > 0.0), "no snow anywhere");
    assert!(sic.iter().any(|&s| s > 0.0), "no sea ice anywhere");
    for d in [&a, &a5, &c] {
        std::fs::remove_dir_all(d).ok();
    }
    std::fs::remove_file(&cfg).ok();
}

/// Global energy budget of the coupled moist/radiative model: the change of atmospheric
/// energy (c_p T + Φ_s + E + L q) over 30 days equals the time integral of
/// (absorbed solar − OLR − net flux into the surface) within a few W m⁻². Catches sign and
/// accounting errors between radiation, surface fluxes, condensation and the slab.
#[test]
fn coupled_energy_budget_closes() {
    energy_budget("", "plain");
}

/// Same with the experimental diagnostic clouds.
#[test]
fn coupled_energy_budget_closes_with_clouds() {
    energy_budget("clouds = true\nalbedo = 0.1\n", "clouds");
}

fn energy_budget(extra_forcing: &str, tag: &str) {
    let cfg_text = r#"
model = "primitive"
truncation = 21
levels = 10
dt = "30min"
length = "30day"
output_every = "30min"
output_fields = []
initial_condition = { case = "rest", temperature = 270.0, noise = 0.1 }
[moisture]
condensable = "water"
[orbit]
diurnal = true
[surface]
mixed_layer_depth = 20.0
[diffusion]
temperature = "sigma"
[dynamics]
energy_fixer = false
tracer_transport = "spectral"
[planet]
preset = "earth"
[forcing]
type = "gray_aquaplanet"
"#;
    let cfg = tmp(&format!("energy_{tag}.toml"));
    let text = cfg_text.replace("output_fields = []", "output_fields = [\"ts\"]") + extra_forcing;
    std::fs::write(&cfg, text).unwrap();
    let out = tmp(&format!("energy_{tag}"));
    run(&cfg, &out, "4", &[]);
    let text = std::fs::read_to_string(out.join("diagnostics.csv")).unwrap();
    let mut lines = text.lines();
    let header: Vec<&str> = lines.next().unwrap().split(',').collect();
    let col = |n: &str| header.iter().position(|h| *h == n).unwrap();
    let rows: Vec<Vec<f64>> = lines
        .map(|l| l.split(',').map(|x| x.parse().unwrap()).collect())
        .collect();
    let (it, ie, il) = (col("time_s"), col("energy"), col("latent_energy"));
    let (ia, io, is) = (col("asr"), col("olr"), col("surface_heat"));
    let area = 4.0 * std::f64::consts::PI * 6.37122e6f64.powi(2);
    // skip the first 5 days (adjustment from rest; physics diagnostics lag one step)
    let start = rows.iter().position(|r| r[it] >= 5.0 * 86400.0).unwrap();
    let (r0, r1) = (&rows[start], rows.last().unwrap());
    let dt = r1[it] - r0[it];
    let de = ((r1[ie] + r1[il]) - (r0[ie] + r0[il])) / dt / area; // W m⁻²
    let forcing: f64 = rows[start + 1..]
        .iter()
        .map(|r| r[ia] - r[io] - r[is])
        .sum::<f64>()
        / (rows.len() - start - 1) as f64;
    eprintln!("[{tag}] atmospheric energy tendency {de:.2} W/m², net forcing {forcing:.2} W/m²");
    assert!(
        (de - forcing).abs() < 3.0,
        "energy budget residual {:.2} W/m²",
        de - forcing
    );
    std::fs::remove_dir_all(&out).ok();
    std::fs::remove_file(&cfg).ok();
}

const CLOUDY: &str = r#"
schema = 2
model = "primitive"
truncation = 21
levels = 10
dt = "30min"
length = "4day"
output_every = "2day"
output_fields = ["ts", "precip", "clt", "clwvi", "olr", "olr_cs", "asr", "asr_cs"]
initial_condition = { case = "jw06", perturbed = true }
[star]
t_eff = 5772.0
luminosity = 1.0
mass = 1.0
[orbit]
semi_major_axis = 1.0
eccentricity = 0.0167
obliquity = 23.44
perihelion_longitude = 282.9
spin = "free"
diurnal = true
year = "365.25day"
instellation = 1361.0
[planet]
preset = "earth"
[atmosphere]
surface_pressure = 100000.0
composition = { N2 = 0.7808, O2 = 0.2095, Ar = 0.0093, CO2 = 0.0004 }
[moisture]
condensable = "water"
initial = "tj16"
[radiation]
scheme = "semigray"
[clouds]
scheme = "diagnostic"
[boundary_layer]
scheme = "kprofile"
[convection]
scheme = "sbm"
[diffusion]
temperature = "sigma"
[dynamics.sponge]
enabled = false
[dynamics]
energy_fixer = false
tracer_transport = "semi_lagrangian"
[surface]
geography = "aquaplanet"
[surface.ocean]
model = "slab"
mixed_layer_depth = 20.0
initial = "tj16"
[surface.sea_ice]
enabled = true
"#;

/// Prescribed monthly SST and sea ice (AMIP-style ocean) with land: bitwise across thread
/// counts and restarts, and the output concentration and SST are the files' values
/// interpolated linearly between mid-months.
/// P4: semi-gray radiation with the diagnostic clouds on a slab aquaplanet with sea ice.
/// The clouds are carried between physics steps (driver memory, restart array
/// `physics_memory`): output identical across thread counts and through a restart; the
/// clouds exist and stay within bounds.
#[test]
fn clouds_run_and_restart() {
    use toyclim_core::io::npy;
    let cfg_text = CLOUDY;
    let cfg = tmp("clouds.toml");
    std::fs::write(&cfg, cfg_text).unwrap();
    let (a, a5, c) = (tmp("ca"), tmp("cb"), tmp("cc"));
    run(&cfg, &a, "2", &[]);
    run(&cfg, &a5, "5", &[]);
    assert_same(&a, &a5);
    run(&cfg, &c, "2", &["--length", "2day"]);
    let r = c.join("restart");
    run(&cfg, &c, "2", &["--restart", r.to_str().unwrap()]);
    for f in ["ts", "precip", "clt", "clwvi", "olr"] {
        let name = format!("{f}_000192.npy");
        let x = std::fs::read(a.join("fields").join(&name)).unwrap();
        let y = std::fs::read(c.join("fields").join(&name)).unwrap();
        assert!(x == y, "{name} differs after restart");
    }
    let rd = |f: &str| {
        npy::read::<f32>(&a.join("fields").join(format!("{f}_000192.npy")))
            .unwrap()
            .0
    };
    let (clt, clwvi) = (rd("clt"), rd("clwvi"));
    assert!(clt.iter().all(|&x| (0.0..=1.0 + 1e-6).contains(&x)));
    assert!(clwvi.iter().all(|&x| x >= 0.0));
    let mean = |v: &[f32]| v.iter().map(|&x| x as f64).sum::<f64>() / v.len() as f64;
    assert!(mean(&clt) > 0.05, "cloud cover {}", mean(&clt));
    assert!(mean(&clwvi) > 1e-3, "water path {}", mean(&clwvi));
    // clouds trap longwave: all-sky OLR below clear-sky on average
    assert!(mean(&rd("olr")) < mean(&rd("olr_cs")));
    for d in [&a, &a5, &c] {
        std::fs::remove_dir_all(d).ok();
    }
    std::fs::remove_file(&cfg).ok();
}

#[test]
fn prescribed_ocean_runs_and_restarts() {
    use toyclim_core::io::npy;
    let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..");
    let hm = root.join("worlds/testworld.npy");
    let (nlat, nlon) = (32usize, 64usize);
    let (x, _) = gauss_mu(nlat);
    // SST: 300 K at the equator falling to 271 K at the poles, +2 K × month index in the
    // north; sea ice: full poleward of 65° in month 0, none in month 6 (linear in between)
    let mut sst = Vec::new();
    let mut sic = Vec::new();
    for m in 0..12 {
        for mu in &x {
            let lat = mu.asin();
            let s = 271.0 + 29.0 * lat.cos().powi(2) + if lat > 0.0 { 2.0 * m as f64 } else { 0.0 };
            let ph = (m as f64 / 6.0 * std::f64::consts::PI).cos() * 0.5 + 0.5;
            let a = if lat.abs() > 65f64.to_radians() {
                ph
            } else {
                0.0
            };
            for _ in 0..nlon {
                sst.push(s as f32);
                sic.push(a as f32);
            }
        }
    }
    let (fs, fi) = (tmp("p_sst.npy"), tmp("p_sic.npy"));
    npy::write(&fs, &sst, &[12, nlat, nlon]).unwrap();
    npy::write(&fi, &sic, &[12, nlat, nlon]).unwrap();
    let cfg_text = format!(
        r#"
model = "primitive"
truncation = 21
levels = 10
dt = "30min"
length = "4day"
output_every = "2day"
output_fields = ["ts", "tos", "sic", "sit", "precip", "snw", "land"]
initial_condition = {{ case = "rest", temperature = 280.0 }}
[moisture]
condensable = "water"
[orbit]
diurnal = true
[surface]
heightmap = "{}"
fixed = true
prescribed_sst = "{}"
prescribed_sic = "{}"
[diffusion]
temperature = "sigma"
[dynamics]
energy_fixer = false
tracer_transport = "spectral"
[planet]
preset = "earth"
[forcing]
type = "gray_aquaplanet"
"#,
        hm.display(),
        fs.display(),
        fi.display()
    );
    let cfg = tmp("presc.toml");
    std::fs::write(&cfg, cfg_text).unwrap();
    let (a, b, c) = (tmp("pa"), tmp("pb"), tmp("pc"));
    run(&cfg, &a, "1", &[]);
    run(&cfg, &b, "4", &[]);
    assert_same(&a, &b);
    run(&cfg, &c, "2", &["--length", "2day"]);
    let r = c.join("restart");
    run(&cfg, &c, "3", &["--restart", r.to_str().unwrap()]);
    assert_same(&a, &c);
    // the fields of step 192 (4 days) were set by the last physics step, at step 191
    let t: f64 = 191.0 * 1800.0;
    let xm = (t / 31_557_600.0) * 12.0 - 0.5;
    let w = xm - xm.floor(); // weight of January (m1 = 0, m0 = 11)
    let (out_sic, _) = npy::read::<f32>(&a.join("fields/sic_000192.npy")).unwrap();
    let (out_tos, _) = npy::read::<f32>(&a.join("fields/tos_000192.npy")).unwrap();
    let (land, _) = npy::read::<f32>(&a.join("fields/land_000000.npy")).unwrap();
    for p in 0..nlat * nlon {
        if land[p] >= 1.0 {
            continue; // tos is the skin temperature there
        }
        let e_sic = (1.0 - w) * sic[11 * nlat * nlon + p] as f64 + w * sic[p] as f64;
        let e_sst = (1.0 - w) * sst[11 * nlat * nlon + p] as f64 + w * sst[p] as f64;
        assert!((out_sic[p] as f64 - e_sic).abs() < 1e-5, "sic at {p}");
        assert!(
            (out_tos[p] as f64 - e_sst).abs() < 1e-3,
            "tos at {p}: {} {e_sst}",
            out_tos[p]
        );
    }
    assert!(out_sic.iter().any(|&s| s > 0.5), "no prescribed ice");
    let (ts, _) = npy::read::<f32>(&a.join("fields/ts_000192.npy")).unwrap();
    assert!(ts.iter().all(|&t| t.is_finite() && t > 150.0 && t < 350.0));
    for d in [&a, &b, &c] {
        std::fs::remove_dir_all(d).ok();
    }
    for f in [&cfg, &fs, &fi] {
        std::fs::remove_file(f).ok();
    }
}

/// Gaussian latitudes μ, north to south, and weights.
fn gauss_mu(n: usize) -> (Vec<f64>, Vec<f64>) {
    let g = toyclim_core::grid::GaussianGrid::new(n, 2 * n);
    (g.lat.iter().map(|l| l.sin()).collect(), vec![])
}

/// `[climatology] energy_flux` reads the state and changes nothing: a moist run with it on has
/// the outputs, the other climatology files and the restart of the run without it, bit for bit;
/// and its sums continue bitwise through a restart.
#[test]
fn energy_flux_is_neutral_and_restarts() {
    let (off, on) = (tmp("ef_off.toml"), tmp("ef_on.toml"));
    std::fs::write(&off, MOIST).unwrap();
    std::fs::write(
        &on,
        format!("{MOIST}energy_flux = {{ pressures_hpa = [400, 500, 600] }}\n"),
    )
    .unwrap();
    let (a, b, c) = (tmp("ef_a"), tmp("ef_b"), tmp("ef_c"));
    run(&off, &a, "4", &[]);
    run(&on, &b, "4", &[]);
    let same = |x: &Path, y: &Path| {
        assert!(
            std::fs::read(x).unwrap() == std::fs::read(y).unwrap(),
            "{} differs",
            y.display()
        );
    };
    for f in files(&a) {
        same(&f, &b.join(f.strip_prefix(&a).unwrap()));
    }
    let mut n = 0;
    for e in std::fs::read_dir(a.join("restart")).unwrap() {
        let f = e.unwrap().path();
        if f.extension().is_some_and(|x| x == "npy") {
            same(&f, &b.join(f.strip_prefix(&a).unwrap()));
            n += 1;
        }
    }
    assert!(n > 0, "no restart arrays compared");
    run(&on, &c, "4", &["--length", "4day"]);
    let r = c.join("restart");
    run(&on, &c, "4", &["--restart", r.to_str().unwrap()]);
    assert_same(&b, &c);
    for d in [&a, &b, &c] {
        std::fs::remove_dir_all(d).ok();
    }
    std::fs::remove_file(&off).ok();
    std::fs::remove_file(&on).ok();
}

/// Question 293: a true continuation goes on with the sums of `moisture_budget.json`. One day and
/// one more against two days in one run: every sum equal to 1e-12 of the largest (round-off). A file
/// that does not end at the restart is refused before anything is written.
#[test]
fn moisture_budget_continues() {
    let cfg = tmp("qb.toml");
    let text = MOIST
        .replace("\"6day\"", "\"2day\"")
        .replace("output_every = \"2day\"", "output_every = \"1day\"")
        .replace("\"spectral\"", "\"semi_lagrangian\"")
        .replace("start = \"2day\"", "start = \"6hour\"");
    std::fs::write(&cfg, text + "moisture_budget = true\n").unwrap();
    let (a, c, keep) = (tmp("qb_a"), tmp("qb_c"), tmp("qb_r"));
    let file = |d: &Path| d.join("climatology/moisture_budget.json");
    let read = |d: &Path| -> serde_json::Value {
        serde_json::from_str(&std::fs::read_to_string(file(d)).unwrap()).unwrap()
    };
    run(&cfg, &a, "2", &[]);
    run(&cfg, &c, "2", &["--length", "1day"]);
    let first = std::fs::read(file(&c)).unwrap();
    assert_eq!(read(&c)["steps"], 36);
    std::fs::rename(c.join("restart"), &keep).unwrap();

    // an old file that stops before the restart
    let mut short = read(&c);
    short["steps"] = 30.into();
    std::fs::write(file(&c), short.to_string()).unwrap();
    let time = |f: &str| std::fs::metadata(c.join(f)).unwrap().modified().unwrap();
    let before = (time("meta.json"), time("diagnostics.csv"));
    let refused = Command::new(env!("CARGO_BIN_EXE_toyclim"))
        .args(["run", "--config", cfg.to_str().unwrap()])
        .args(["--out", c.to_str().unwrap()])
        .args(["--restart", keep.to_str().unwrap()])
        .output()
        .unwrap();
    let err = String::from_utf8_lossy(&refused.stderr);
    assert!(!refused.status.success());
    assert!(err.contains("it holds 30 steps, but 36 lie"), "{err}");
    assert_eq!(before, (time("meta.json"), time("diagnostics.csv")));

    // the true continuation
    std::fs::write(file(&c), first).unwrap();
    run(&cfg, &c, "2", &["--restart", keep.to_str().unwrap()]);
    let (x, y) = (read(&a), read(&c));
    assert_eq!((&x["steps"], &y["steps"]), (&84.into(), &84.into()));
    fn numbers(v: &serde_json::Value) -> Vec<f64> {
        match v.as_array() {
            Some(a) => a.iter().flat_map(numbers).collect(),
            None => vec![v.as_f64().unwrap()],
        }
    }
    for key in ["sums", "mass"] {
        let (p, q) = (numbers(&x[key]), numbers(&y[key]));
        assert_eq!(p.len(), q.len());
        let big = p.iter().fold(0.0f64, |m, v| m.max(v.abs()));
        let worst = p
            .iter()
            .zip(&q)
            .fold(0.0f64, |m, (u, v)| m.max((u - v).abs()));
        eprintln!(
            "{key}: largest difference {:.1e} of the largest value",
            worst / big
        );
        assert!(
            big > 0.0 && worst <= 1e-12 * big,
            "{key}: {worst:e} of {big:e}"
        );
    }
    for d in [&a, &c, &keep] {
        std::fs::remove_dir_all(d).ok();
    }
    std::fs::remove_file(&cfg).ok();
}

/// `[climatology] heat_budget` changes nothing: a moist run with it on has every output and
/// restart array of the run without it, bit for bit, and writes its arrays.
#[test]
fn heat_budget_is_neutral() {
    let (off, on) = (tmp("hb_off.toml"), tmp("hb_on.toml"));
    std::fs::write(&off, MOIST).unwrap();
    std::fs::write(&on, format!("{MOIST}heat_budget = true\n")).unwrap();
    let (a, b) = (tmp("hb_a"), tmp("hb_b"));
    run(&off, &a, "4", &[]);
    run(&on, &b, "4", &[]);
    let arrays = |d: &Path| -> Vec<PathBuf> {
        std::fs::read_dir(d.join("restart"))
            .unwrap()
            .map(|e| e.unwrap().path())
            .filter(|p| p.extension().is_some_and(|x| x == "npy"))
            .collect()
    };
    let restart = arrays(&a);
    assert!(!restart.is_empty(), "no restart arrays compared");
    for f in files(&a).into_iter().chain(restart) {
        let g = b.join(f.strip_prefix(&a).unwrap());
        assert!(
            std::fs::read(&f).unwrap() == std::fs::read(&g).unwrap(),
            "{} differs",
            g.display()
        );
    }
    for f in ["heat_terms.npy", "heat_storage.npy", "heat_budget.json"] {
        assert!(b.join("climatology").join(f).exists(), "{f}");
        assert!(!a.join("climatology").join(f).exists(), "{f}");
    }
    // a restart into the same directory would lose the first segment's budget: refused
    let restart = b.join("restart");
    let changed = |f: &str| std::fs::metadata(b.join(f)).unwrap().modified().unwrap();
    let before = (changed("meta.json"), changed("diagnostics.csv"));
    let again = Command::new(env!("CARGO_BIN_EXE_toyclim"))
        .args(["run", "--config", on.to_str().unwrap()])
        .args(["--out", b.to_str().unwrap()])
        .args(["--restart", restart.to_str().unwrap()])
        .output()
        .unwrap();
    assert!(!again.status.success());
    assert!(String::from_utf8_lossy(&again.stderr).contains("earlier segment"));
    assert_eq!(before, (changed("meta.json"), changed("diagnostics.csv")));
    for d in [&a, &b] {
        std::fs::remove_dir_all(d).ok();
    }
    for f in [&off, &on] {
        std::fs::remove_file(f).ok();
    }
}

/// The sums (mean · seconds) of a run's monthly budget folders, per month and array.
fn budget_sums(dir: &Path) -> std::collections::BTreeMap<(u64, String), Vec<f64>> {
    let json = |p: PathBuf| -> serde_json::Value {
        serde_json::from_str(&std::fs::read_to_string(p).unwrap()).unwrap()
    };
    let mut out = std::collections::BTreeMap::new();
    for e in std::fs::read_dir(dir.join("climatology")).unwrap() {
        let d = e.unwrap().path();
        if !d.is_dir() {
            continue;
        }
        let month = json(d.join("month.json"))["month"].as_u64().unwrap();
        for kind in ["heat", "vapour"] {
            let s = json(d.join(format!("{kind}_budget.json")))["seconds"]
                .as_f64()
                .unwrap();
            for a in ["terms", "storage"] {
                let f = d.join(format!("{kind}_{a}.npy"));
                let (x, _) = toyclim_core::io::npy::read::<f64>(&f).unwrap();
                let o = out
                    .entry((month, format!("{kind}_{a}")))
                    .or_insert_with(|| vec![0.0; x.len()]);
                o.iter_mut().zip(&x).for_each(|(o, x)| *o += s * x);
            }
        }
    }
    out
}

/// `[climatology] heat_budget` and `vapour_budget` with `monthly`: the run is bitwise that
/// without them, one folder is written per month, and a run interrupted within a month and
/// continued adds up to the uninterrupted one.
#[test]
fn monthly_budgets_are_neutral_and_restart() {
    let base = MOIST.replace("\"spectral\"", "\"semi_lagrangian\"")
        + "monthly = true\n[orbit]\nyear = \"24day\"\n";
    let (off, on) = (tmp("mb_off.toml"), tmp("mb_on.toml"));
    std::fs::write(&off, &base).unwrap();
    let keys = "monthly = true\nheat_budget = true\nvapour_budget = true\n";
    std::fs::write(&on, base.replace("monthly = true\n", keys)).unwrap();
    let (a, b, c) = (tmp("mb_a"), tmp("mb_b"), tmp("mb_c"));
    run(&off, &a, "4", &[]);
    run(&on, &b, "4", &[]);
    let restart = std::fs::read_dir(a.join("restart"))
        .unwrap()
        .map(|e| e.unwrap().path())
        .filter(|p| p.extension().is_some_and(|x| x == "npy"));
    let compared: Vec<PathBuf> = files(&a).into_iter().chain(restart).collect();
    assert!(compared.len() > 20);
    for f in compared {
        let g = b.join(f.strip_prefix(&a).unwrap());
        assert!(
            std::fs::read(&f).unwrap() == std::fs::read(&g).unwrap(),
            "{} differs",
            g.display()
        );
    }
    run(&on, &c, "4", &["--length", "3day"]);
    let r = c.join("restart");
    run(&on, &c, "4", &["--restart", r.to_str().unwrap()]);
    // a second run from the start into the same place leaves no folder of the first behind
    let again = tmp("mb_d");
    run(&on, &again, "4", &["--length", "3day"]);
    let r = again.join("restart");
    run(&on, &again, "4", &["--restart", r.to_str().unwrap()]);
    run(&on, &again, "4", &[]);
    let folders = |d: &Path| std::fs::read_dir(d.join("climatology")).unwrap();
    let count = |d: &Path| {
        folders(d)
            .filter(|e| e.as_ref().unwrap().path().is_dir())
            .count()
    };
    assert_eq!((count(&b), count(&c), count(&again)), (2, 3, 2));
    std::fs::remove_dir_all(&again).ok();
    let (x, y) = (budget_sums(&b), budget_sums(&c));
    // months of two days; the climatology starts on day 2
    let months: std::collections::BTreeSet<u64> = x.keys().map(|k| k.0).collect();
    assert_eq!(months.into_iter().collect::<Vec<_>>(), [1, 2]);
    assert_eq!(x.keys().collect::<Vec<_>>(), y.keys().collect::<Vec<_>>());
    for (k, x) in &x {
        let big = x.iter().fold(0.0f64, |a, v| a.max(v.abs()));
        for (u, v) in x.iter().zip(&y[k]) {
            assert!((u - v).abs() <= 1e-9 * big, "{k:?}: {u} {v}");
        }
    }
    for d in [&a, &b, &c] {
        std::fs::remove_dir_all(d).ok();
    }
    for f in [&off, &on] {
        std::fs::remove_file(f).ok();
    }
}

/// The few-band longwave (`docs/plans/lw-few-band-rust.md`, part E) with clouds, ozone, trace gases and
/// a calling interval: bitwise across thread counts and restarts.
#[test]
fn few_band_longwave_bitwise() {
    let text = r#"
schema = 2
model = "primitive"
truncation = 21
levels = "L26"
dt = "20min"
length = "1day"
output_every = "12h"
output_fields = ["t", "q", "precip", "olr", "olr_cs", "clt", "ts"]
initial_condition = { case = "jw06", perturbed = true }
[star]
t_eff = 5772.0
luminosity = 1.0
mass = 1.0
[orbit]
semi_major_axis = 1.0
obliquity = 23.44
spin = "free"
diurnal = true
[planet]
preset = "earth"
[atmosphere]
surface_pressure = 100000.0
composition = { N2 = 0.7808, O2 = 0.2095, Ar = 0.0093, CO2 = 0.0004 }
[moisture]
condensable = "water"
initial = "tj16"
[radiation]
scheme = "semigray"
lw_form = "few_band"
ch4_ppm = 1.9
n2o_ppm = 0.33
ozone_tau = 0.02425
ozone_p = 6429.6
lw_ozone_band = [0.121, 10.38, 0.2386]
interval = "1h"
[clouds]
scheme = "diagnostic"
[boundary_layer]
scheme = "kprofile"
[convection]
scheme = "sbm"
[surface.ocean]
model = "slab"
mixed_layer_depth = 50.0
"#;
    let cfg = tmp("few.toml");
    std::fs::write(&cfg, text).unwrap();
    let (a, b, c) = (tmp("fa"), tmp("fb"), tmp("fc"));
    run(&cfg, &a, "1", &[]);
    run(&cfg, &b, "3", &[]);
    assert_same(&a, &b);
    run(&cfg, &c, "2", &["--length", "12h"]);
    let r = c.join("restart");
    run(&cfg, &c, "3", &["--restart", r.to_str().unwrap()]);
    assert_same(&a, &c);
    for d in [&a, &b, &c] {
        std::fs::remove_dir_all(d).ok();
    }
    std::fs::remove_file(&cfg).ok();
}

/// `[clouds] conv_probe` and `[climatology] step_stats` change nothing: a cloudy run with both on
/// has every output and restart array of the run without them, bit for bit, but for the physics
/// memory, whose first four blocks are the same and which only gains the probe's. A restart
/// without the probe's blocks is accepted, and gives the same outputs. The probe finds a
/// convective cloud, and the showers add up.
#[test]
fn conv_probe_and_step_stats_are_neutral() {
    use toyclim_core::io::npy;
    const CLOUDS: &str = "[clouds]\nscheme = \"diagnostic\"\n";
    let split = format!("{CLOUDS}cre_split = true\n");
    let base = CLOUDY.replace(CLOUDS, &split) + "[climatology]\nstart = \"1day\"\nevery = \"6h\"\n";
    let probed = base.replace(CLOUDS, &format!("{CLOUDS}conv_probe = \"2h\"\n"));
    let sbm = "scheme = \"sbm\"\n";
    assert_eq!(probed.matches(sbm).count(), 1);
    let probed = probed.replace(sbm, &format!("{sbm}exit_probe = true\n"));
    let means = [
        "olr",
        "olr_call",
        "olr_noconv",
        "asr_noconv",
        "olr_cmean",
        "clt_cmean",
        "precip_conv",
        "conv_active",
        "conv_exit_cape",
        "conv_exit_pq",
        "conv_exit_pt",
        "conv_exit_rh",
    ];
    let probed = format!("{probed}step_stats = {{ every = \"1day\", means = {means:?} }}\n");
    let (off, on) = (tmp("cp_off.toml"), tmp("cp_on.toml"));
    std::fs::write(&off, &base).unwrap();
    std::fs::write(&on, &probed).unwrap();
    let (a, b, c) = (tmp("cp_a"), tmp("cp_b"), tmp("cp_c"));
    run(&off, &a, "4", &["--length", "4day"]);
    run(&on, &b, "4", &["--length", "4day"]);
    let same = |x: &Path, y: &Path| {
        assert!(
            std::fs::read(x).unwrap() == std::fs::read(y).unwrap(),
            "{} differs",
            y.display()
        );
    };
    // the table of global diagnostics gains columns; the others must not move
    let table = |d: &Path| -> Vec<Vec<String>> {
        let t = std::fs::read_to_string(d.join("diagnostics.csv")).unwrap();
        t.lines()
            .map(|l| l.split(',').map(String::from).collect())
            .collect()
    };
    let (ta, tb) = (table(&a), table(&b));
    assert_eq!(ta.len(), tb.len());
    for (i, name) in ta[0].iter().enumerate() {
        let j = tb[0].iter().position(|x| x == name).unwrap();
        for (x, y) in ta.iter().zip(&tb) {
            assert_eq!(x[i], y[j], "{name}");
        }
    }
    let mut n = 0;
    for e in std::fs::read_dir(a.join("restart")).unwrap() {
        let f = e.unwrap().path();
        let g = b.join(f.strip_prefix(&a).unwrap());
        if f.extension().is_none_or(|x| x != "npy") || f.ends_with("physics_memory.npy") {
            continue;
        }
        same(&f, &g);
        n += 1;
    }
    assert!(n > 90, "{n} restart arrays compared");
    for f in files(&a).iter().filter(|f| !f.ends_with("diagnostics.csv")) {
        same(f, &b.join(f.strip_prefix(&a).unwrap()));
    }
    // a restart from the run without the probe: the outputs of the run without it
    let r = a.join("restart");
    run(
        &off,
        &a,
        "4",
        &["--restart", r.to_str().unwrap(), "--length", "6day"],
    );
    let r = b.join("restart");
    run(&off, &c, "4", &["--length", "4day"]);
    run(
        &on,
        &c,
        "4",
        &[
            "--restart",
            c.join("restart").to_str().unwrap(),
            "--length",
            "6day",
        ],
    );
    run(
        &on,
        &b,
        "4",
        &["--restart", r.to_str().unwrap(), "--length", "6day"],
    );
    for f in files(&a).iter().filter(|f| f.starts_with(a.join("fields"))) {
        same(f, &b.join(f.strip_prefix(&a).unwrap()));
        same(f, &c.join(f.strip_prefix(&a).unwrap()));
    }
    // the statistics of day 4
    let steps = std::fs::read_dir(b.join("step_stats")).unwrap();
    let mut blocks: Vec<PathBuf> = steps
        .map(|e| e.unwrap().path())
        .filter(|p| p.extension().is_some_and(|x| x == "npy"))
        .collect();
    blocks.sort();
    assert_eq!(blocks.len(), 6);
    let (x, shape) = npy::read::<f32>(&blocks[3]).unwrap();
    assert_eq!(shape[0], 12 + means.len());
    let m = shape[1] * shape[2];
    let get = |i: usize| &x[i * m..(i + 1) * m];
    let sum = |i: usize| get(i).iter().map(|&v| v as f64).sum::<f64>();
    assert!(
        sum(0) > 0.0 && sum(1) > 0.0,
        "no convection in the test run"
    );
    let ended: f64 = (3..8).map(sum).sum();
    assert!((ended - sum(2)).abs() < 0.2 * sum(2), "{ended} {}", sum(2));
    // without convective cloud less longwave is held back
    let names = std::fs::read_to_string(blocks[3].with_extension("json")).unwrap();
    let names: serde_json::Value = serde_json::from_str(&names).unwrap();
    let of = |f: &str| {
        let list = names["names"].as_array().unwrap();
        get(list.iter().position(|x| x == f).unwrap())
    };
    let total = |f: &str| of(f).iter().map(|&v| v as f64).sum::<f64>();
    assert!(total("olr_noconv") > total("olr_call"));
    // every step leaves the convection in exactly one way
    for p in 0..m {
        let ways = [
            "conv_active",
            "conv_exit_cape",
            "conv_exit_pq",
            "conv_exit_pt",
            "conv_exit_rh",
        ];
        assert!(
            (ways.map(|f| of(f)[p]).iter().sum::<f32>() - 1.0).abs() < 1e-5,
            "{p}"
        );
        let stopped: f32 = (8..12).map(|i| get(i)[p]).sum();
        assert!(stopped <= 1.0 - of("conv_active")[p] + 1e-5, "{p}");
    }
    assert!((8..12).map(sum).sum::<f64>() > 0.0);
    for d in [&a, &b, &c] {
        std::fs::remove_dir_all(d).ok();
    }
    std::fs::remove_file(&off).ok();
    std::fs::remove_file(&on).ok();
}
