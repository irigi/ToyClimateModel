//! The wind-driven ocean layer alone (no heat, no atmosphere) under a constant stress: the
//! coasts, depth, reduced gravity and friction of a case, from rest to steady state. Used to read
//! the sense and size of the gyres apart from spin-up and seasons (question 32, step 6).
//!
//!     ocean_steady CASE.toml STRESS_DIR OUT_DIR YEARS FRICTION_FACTOR
//!
//! STRESS_DIR holds mean_tauu.npy, mean_tauv.npy [N m⁻²] (stress on the surface; float32,
//! [lat][lon], north to south). Writes vo_layer.npy, uo_layer.npy [m s⁻¹], psi.npy [Sv] and
//! zos.npy [m]; the transports are means over the last year (or the whole run, if shorter)
//! and η is its final value. Also the final state of the layer in the form of
//! `[surface.ocean] initial_state`: ocean_eta.npy [m], ocean_u.npy (east faces) and ocean_v.npy
//! (south faces, nlat − 1 rows) [m s⁻¹], only when FRICTION_FACTOR is 1 (the coupled model's
//! friction). Prints the largest change of η over each tenth.
//!
//! The thin-layer bound is the coupled model's, η ≥ H_s − H_d (ocean_heat.rs). Until question 34,
//! step 4 (review) this example had no bound (η_min = −∞); the runs of questions 32 and 33 and the
//! width scan of question 34 were made that way.

use std::path::Path;
use toyclim_core::config::Config;
use toyclim_core::io::npy;

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let cfg = Config::parse(&std::fs::read_to_string(&a[1]).unwrap()).expect("case");
    let m = toyclim_core::primitive::from_config(&cfg).expect("model");
    let mut o = m
        .surface
        .expect("surface")
        .wind_ocean
        .expect("wind-driven ocean");
    let (dir, out) = (Path::new(&a[2]), Path::new(&a[3]));
    std::fs::create_dir_all(out).unwrap();
    let rd = |n: &str| -> Vec<f64> {
        let (x, _) = npy::read::<f32>(&dir.join(n)).expect(n);
        x.iter().map(|&v| f64::from(v)).collect()
    };
    let (tx, ty) = (rd("mean_tauu.npy"), rd("mean_tauv.npy"));
    let years: f64 = a[4].parse().unwrap();
    o.params.layer.friction *= a[5].parse::<f64>().unwrap();
    let (p, dt) = (o.params.layer, 1200.0);
    let eta_min = o.params.mixed_depth - (o.params.layer.depth - o.params.mixed_depth);
    let factor: f64 = a[5].parse().unwrap();
    let (steps, year) = ((years * 26298.0) as usize, 26298);
    assert!(steps > 0, "YEARS must cover at least one step of {dt} s");
    // Mean over the last year, or over the whole run when it is shorter than a year.
    let (window, tenth) = (year.min(steps), (steps / 10).max(1));
    let mut last = o.layer.eta.clone();
    let mut limited = 0usize;
    let (mut e, mut s) = (vec![0.0; o.total.0.len()], vec![0.0; o.total.1.len()]);
    for n in 1..=steps {
        let t = o.layer.step_transport(&o.grid, &p, &tx, &ty, dt, eta_min);
        if n > steps - window {
            limited = limited.max(t.limited);
            let add = |sum: &mut [f64], x: &[f64]| {
                sum.iter_mut()
                    .zip(x)
                    .for_each(|(a, b)| *a += b / window as f64);
            };
            add(&mut e, &t.east);
            add(&mut s, &t.south);
        }
        if n % tenth == 0 {
            let d = |(x, y): (&f64, &f64)| (x - y).abs();
            let c = o.layer.eta.iter().zip(&last).map(d).fold(0.0, f64::max);
            println!(
                "year {:6.1}  largest change of eta {c:.2e} m",
                n as f64 / year as f64
            );
            last.clone_from(&o.layer.eta);
        }
    }
    println!("friction {:.3e} 1/s", p.friction);
    o.total = (e, s);
    let shape = [o.grid.nlat, o.grid.nlon];
    let uv: Vec<(f64, f64)> = (0..tx.len())
        .map(|q| o.velocity(&o.total, p.depth, q))
        .collect();
    let w = |n: &str, x: Vec<f64>| npy::write(&out.join(n), &x, &shape).unwrap();
    w("uo_layer.npy", uv.iter().map(|x| x.0).collect());
    w("vo_layer.npy", uv.iter().map(|x| x.1).collect());
    w("psi.npy", o.streamfunction());
    w("zos.npy", o.layer.eta.clone());
    let low = o.layer.eta.iter().fold(f64::INFINITY, |m, &e| m.min(e));
    println!("lowest eta {low:.2} m (bound {eta_min} m), most cells limited in a step of the last year {limited}");
    if factor == 1.0 {
        w("ocean_eta.npy", o.layer.eta.clone());
        w("ocean_u.npy", o.layer.u.clone());
        npy::write(
            &out.join("ocean_v.npy"),
            &o.layer.v,
            &[o.grid.nlat - 1, o.grid.nlon],
        )
        .unwrap();
    }
}
