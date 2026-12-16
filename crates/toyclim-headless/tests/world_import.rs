//! P10 row 7, second half: the world TOML written by `toyclim world import` runs.

use std::path::PathBuf;
use std::process::Command;

#[test]
fn imported_world_runs() {
    let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..");
    let dir = std::env::temp_dir().join(format!("toyclim_world_{}", std::process::id()));
    std::fs::remove_dir_all(&dir).ok();
    std::fs::create_dir_all(&dir).unwrap();
    // a small world, south-first, column 0 at 180° W: one continent with a ridge
    let (nlat, nlon) = (45usize, 90usize);
    let mut d = Vec::with_capacity(nlat * nlon);
    for j in 0..nlat {
        let lat = -90.0 + (j as f64 + 0.5) * 4.0;
        for i in 0..nlon {
            let lon = -180.0 + (i as f64 + 0.5) * 4.0;
            let r = (lat / 30.0f64).powi(2) + (lon / 50.0f64).powi(2);
            d.push(if r < 1.0 {
                600.0 + 2000.0 * (-(lon / 5.0f64).powi(2)).exp()
            } else {
                -3500.0
            });
        }
    }
    let src = dir.join("src.npy");
    toyclim_core::io::npy::write(&src, &d, &[nlat, nlon]).unwrap();
    let bin = env!("CARGO_BIN_EXE_toyclim");
    let out = Command::new(bin)
        .current_dir(&root)
        .env("RUST_LOG", "warn")
        .args(["world", "import"])
        .arg(&src)
        .args([
            "--name",
            "w",
            "--south-first",
            "--lon0",
            "-180",
            "--worlds-dir",
        ])
        .arg(&dir)
        .output()
        .unwrap();
    assert!(
        out.status.success(),
        "{}",
        String::from_utf8_lossy(&out.stderr)
    );
    let case = PathBuf::from(String::from_utf8(out.stdout).unwrap().trim());
    assert_eq!(case, dir.join("w/w.toml"));
    let json: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(dir.join("w/world.json")).unwrap()).unwrap();
    let lf = json["hypsometry"]["land_fraction"].as_f64().unwrap();
    assert!(lf > 0.05 && lf < 0.3, "{lf}");
    let st = Command::new(bin)
        .current_dir(&root)
        .env("RUST_LOG", "warn")
        .env("RAYON_NUM_THREADS", "2")
        .args(["run", "--config"])
        .arg(&case)
        .arg("--out")
        .arg(dir.join("run"))
        .args(["--length", "1day"])
        .status()
        .unwrap();
    assert!(st.success());
    let meta: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(dir.join("run/meta.json")).unwrap()).unwrap();
    assert_eq!(meta["truncation"], 21);
    std::fs::remove_dir_all(&dir).ok();
}
