//! The wind-driven ocean alone (both boxes, the coupled model's own code) under a repeated year of
//! ground temperature and stress: its steady state, to start a coupled run from (questions 363, 364;
//! docs/plans/investigation-dry-planet.md, section S). The mixed layer is held to the given
//! temperature, so only the lower layer and the flow adjust.
//!
//!     ocean_cycle CASE.toml FORCING_DIR OUT_DIR YEARS [STATE_DIR]
//!
//! FORCING_DIR: ts.npy [K], tauu.npy, tauv.npy [N m⁻²], float32 [time][lat][lon], equally spaced
//! samples of one year, the last at its end. Starts at rest with the lower layer at the year's lowest
//! ground temperature, or from STATE_DIR (an OUT_DIR). Writes ocean_td.npy, ocean_eta.npy, ocean_u.npy,
//! ocean_v.npy (state at the end of a year), and of the last year transport.npy [W], northward heat
//! transport through the south face of each row by twelfth of the year, [12][lat], and td_year.npy,
//! the mean lower layer. Prints one line per ten years.

use std::path::Path;
use toyclim_core::config::Config;
use toyclim_core::io::npy;

const RHO_C: f64 = 4.0e6; // as ocean_heat.rs: RHO * C_WATER
const T_REF: f64 = 293.0; // heat carried is counted from here, as in tools/tilt_wind_ocean.py

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let cfg = Config::parse(&std::fs::read_to_string(&a[1]).unwrap()).expect("case");
    let year = cfg.orbit.as_ref().expect("orbit").resolve(0.0).year;
    let m = toyclim_core::primitive::from_config(&cfg).expect("model");
    let mut o = m
        .surface
        .expect("surface")
        .wind_ocean
        .expect("wind-driven ocean");
    let (dir, out) = (Path::new(&a[2]), Path::new(&a[3]));
    std::fs::create_dir_all(out).unwrap();
    let rd = |n: &str| {
        let (x, s) = npy::read::<f32>(&dir.join(n)).expect(n);
        (x.iter().map(|&v| f64::from(v)).collect::<Vec<_>>(), s[0])
    };
    let ((ts, nt), (tx, _), (ty, _)) = (rd("ts.npy"), rd("tauu.npy"), rd("tauv.npy"));
    let (nlat, nlon) = (o.grid.nlat, o.grid.nlon);
    let nc = nlat * nlon;
    assert!(ts.len() == nt * nc && tx.len() == nt * nc && ty.len() == nt * nc);
    if let Some(d) = a.get(5) {
        let rd = |n: &str| npy::read::<f64>(&Path::new(d).join(n)).expect(n).0;
        o.t_deep = rd("ocean_td.npy");
        o.layer.eta = rd("ocean_eta.npy");
        o.layer.u = rd("ocean_u.npy");
        o.layer.v = rd("ocean_v.npy");
    } else {
        for q in 0..nc {
            o.t_deep[q] = (0..nt)
                .map(|k| ts[k * nc + q])
                .fold(f64::INFINITY, f64::min);
        }
    }
    let years: usize = a[4].parse().unwrap();
    let dt = cfg.dt.seconds();
    let steps = (year / dt).round() as usize;
    let at = |x: &[f64], n: usize, f: &mut [f64]| {
        // sample k stands at (k + 1) / nt of the year; the year repeats
        let p = n as f64 / steps as f64 * nt as f64;
        let (k, w) = (p.floor() as usize, p.fract());
        let (i, j) = ((k + nt - 1) % nt, k % nt);
        for (q, v) in f.iter_mut().enumerate() {
            *v = (1.0 - w) * x[i * nc + q] + w * x[j * nc + q];
        }
    };
    let (mut t, mut x, mut y) = (vec![0.0; nc], vec![0.0; nc], vec![0.0; nc]);
    let (mut flow, mut dif) = (vec![0.0; nc], vec![0.0; nc]);
    let area: f64 = (0..nc).map(|q| o.grid.sea_area(q)).sum();
    let heat = |o: &toyclim_core::surface::ocean_heat::WindOcean| -> f64 {
        (0..nc).map(|q| o.deep_heat(q) * o.grid.sea_area(q)).sum()
    };
    let row = |x: &[f64], j: usize| x[j * nlon..(j + 1) * nlon].iter().sum::<f64>() / nlon as f64;
    let mut q0 = heat(&o);
    let mut old = o.t_deep.clone();
    for n in 1..=years {
        let last = n == years;
        let mut trans = vec![0.0f64; 12 * nlat];
        let mut td = vec![0.0f64; nc];
        let mut limited = 0usize;
        for s in 0..steps {
            at(&ts, s, &mut t);
            at(&tx, s, &mut x);
            at(&ty, s, &mut y);
            o.advance(&t, (&x, &y), dt, &mut flow, &mut dif);
            if let Some(e) = o.failure() {
                panic!("year {n}, step {s}: {e}");
            }
            limited += o.limited;
            if last {
                let k = 12 * s / steps;
                for (a, b) in td.iter_mut().zip(&o.t_deep) {
                    *a += b / steps as f64;
                }
                for q in 0..nc - nlon {
                    let (qs, b) = (o.mixed.1[q], q + nlon);
                    let qd = o.total.1[q] - qs;
                    let c = o.params.diffusivity * o.grid.width_v(q) / o.grid.dist_v(q / nlon);
                    let (hs, hd) = (
                        o.params.mixed_depth,
                        o.params.layer.depth - o.params.mixed_depth,
                    );
                    // temperatures at the end of the step: a check of size, not of the budget
                    let f = qs * (if qs >= 0.0 { t[q] } else { t[b] } - T_REF)
                        + qd * (if qd >= 0.0 { o.t_deep[q] } else { o.t_deep[b] } - T_REF)
                        + c * (hs * (t[q] - t[b]) + hd * (o.t_deep[q] - o.t_deep[b]));
                    trans[k * nlat + q / nlon] -= RHO_C * f * 12.0 / steps as f64;
                }
            }
        }
        if n % 10 == 0 || last || n == 1 {
            let q1 = heat(&o);
            let span = if n == 1 {
                1.0
            } else if n % 10 == 0 {
                f64::min(10.0, (n - 1) as f64)
            } else {
                (n % 10) as f64
            };
            let d = |(a, b): (&f64, &f64)| (a - b).abs();
            let c = o.t_deep.iter().zip(&old).map(d).fold(0.0, f64::max);
            let (lo, hi) = o
                .layer
                .eta
                .iter()
                .fold((f64::MAX, f64::MIN), |(a, b), &e| (a.min(e), b.max(e)));
            println!(
                "year {n:4}  uptake {:+.3} W/m2  largest change of T_d {c:.3} K  T_d pole N/S {:.2} {:.2} equator {:.2}  eta {lo:.0} to {hi:.0} m  limited cells, mean {:.2}",
                (q1 - q0) / area / (span * year),
                row(&o.t_deep, 0) , row(&o.t_deep, nlat - 1), 0.5 * (row(&o.t_deep, nlat / 2) + row(&o.t_deep, nlat / 2 - 1)),
                limited as f64 / steps as f64,
            );
            q0 = q1;
            old.clone_from(&o.t_deep);
        }
        if last {
            let w = |n: &str, x: &[f64], s: &[usize]| npy::write(&out.join(n), x, s).unwrap();
            w("ocean_td.npy", &o.t_deep, &[nlat, nlon]);
            w("ocean_eta.npy", &o.layer.eta, &[nlat, nlon]);
            w("ocean_u.npy", &o.layer.u, &[nlat, nlon]);
            w("ocean_v.npy", &o.layer.v, &[nlat - 1, nlon]);
            w("td_year.npy", &td, &[nlat, nlon]);
            w("transport.npy", &trans, &[12, nlat]);
        }
    }
    println!("health {}", serde_json::to_string(&o.health).unwrap());
    println!("parity {}", o.layer.parity());
}
