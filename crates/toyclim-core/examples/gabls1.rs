//! Runs the published stable boundary layer case GABLS1 on the single-column model
//! (docs/plans/stable-column.md, section 6). A measurement; the case is in `common/gabls1.rs`.
//!
//! ```text
//! cargo run --release -p toyclim-core --example gabls1 -- OUT [--dz METRES] [--dt SECONDS (10)] [--keys "A = 1"] [--rule NAME]
//! cargo run --release -p toyclim-core --example gabls1 -- OUT --surface-law A_LES.dat
//! ```
//! `--rule` replaces how the air is mixed (section 9 of the plan): `as_is`, `depth`, `height`, `local`.
//! Without `--dz` the model's own L26. Writes OUT/steps.csv (every step), OUT/profile.csv (means of the
//! ninth hour; fluxes through the lower limit of the layer) and OUT/summary.json. With `--surface-law` no
//! column runs: Louis (1979) as the model uses it and the law recommended by the case (Cuxart et al. 2006,
//! eqs. 1–2) are fed with the same published mean wind and temperature; OUT is then a csv file.

use std::io::Write;
use toyclim_core::physics::surface_flux as sf;

#[path = "common/gabls1.rs"]
#[allow(dead_code)]
mod gabls1;
use gabls1::stable_law::Rule;
use gabls1::{Case, COOLING, THETA_REF, T_START, U_GEO};

const G: f64 = 9.81;
const Z0: f64 = 0.1;
/// Critical Richardson number of the depth alone (Cuxart et al. 2006, Table VI, NCEP).
const DEPTH_RI: f64 = 0.25;
/// α of the local law: the slope 4.7 the model's surface law already has (Louis 1979, b′ = 4.7).
const ALPHA: f64 = 4.7;

fn mean(s: &[gabls1::Surface], f: impl Fn(&gabls1::Surface) -> f64) -> f64 {
    s.iter().map(f).sum::<f64>() / s.len() as f64
}

/// u* and −w'θ' of ∂u/∂z = u*/(κz)(1 + 4.8 z/L), ∂θ/∂z = θ*/(κz)(1 + 7.8 z/L), integrated from z₀.
fn recommended(z: f64, wind: f64, dtheta: f64) -> (f64, f64) {
    let ln = (z / Z0).ln();
    let at = |il: f64| {
        (
            sf::KARMAN * wind / (ln + 4.8 * (z - Z0) * il),
            sf::KARMAN * dtheta / (ln + 7.8 * (z - Z0) * il),
        )
    };
    // 1/L = κ g θ*/(θ₀ u*²), bracketed: the right side minus 1/L falls through one zero
    let excess = |il: f64| {
        let (us, ts) = at(il);
        sf::KARMAN * G * ts / (THETA_REF * us * us) - il
    };
    let (mut lo, mut hi) = (0.0, 1.0);
    assert!(
        excess(lo) > 0.0 && excess(hi) < 0.0,
        "stable, with one solution"
    );
    for _ in 0..100 {
        let x = 0.5 * (lo + hi);
        if excess(x) > 0.0 {
            lo = x;
        } else {
            hi = x;
        }
    }
    let (us, ts) = at(lo);
    (us, us * ts)
}

fn surface_law(out: &str, data: &str) {
    let text = String::from_utf8_lossy(&std::fs::read(data).expect("data")).into_owned();
    let rows: Vec<Vec<f64>> = text
        .lines()
        .filter_map(|l| l.split_whitespace().map(|x| x.parse().ok()).collect())
        .filter(|r: &Vec<f64>| r.len() == 4)
        .collect();
    let ts = T_START - COOLING * 8.5 * 3600.0;
    let mut f = std::fs::File::create(out).expect("output");
    writeln!(f, "z,wind,theta,ri,ustar_louis,wth_louis,ustar_louis_gust1,wth_louis_gust1,ustar_recommended,wth_recommended").unwrap();
    for z in [3.0, 10.0, 25.0, 58.0] {
        let j = rows.iter().position(|r| r[0] >= z).expect("height").max(1);
        let (a, b) = (&rows[j - 1], &rows[j]);
        let at = |i: usize| a[i] + (b[i] - a[i]) * (z - a[0]) / (b[0] - a[0]);
        let (wind, theta) = (at(1).hypot(at(2)), at(3));
        let louis = |gust: f64| {
            let w = wind.hypot(gust);
            let ri = G * z * (theta - ts) / (ts * w * w);
            let (cd, ch) = sf::coefficients(z, Z0, Z0, ri);
            // the model's stress is C_D |V| u, with |V| the wind with gustiness
            (ri, (cd * w * wind).sqrt(), ch * w * (theta - ts))
        };
        let ((ri, u0, h0), (_, u1, h1)) = (louis(0.0), louis(1.0));
        let (ur, hr) = recommended(z, wind, theta - ts);
        writeln!(f, "{z},{wind},{theta},{ri},{u0},{h0},{u1},{h1},{ur},{hr}").unwrap();
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let word = |k: &str| {
        let i = args.iter().position(|a| a == k)?;
        Some(args.get(i + 1).expect("a value").clone())
    };
    let num = |k: &str| word(k).map(|x| x.parse::<f64>().expect("a number"));
    let out = args.first().expect("an output").clone();
    for option in args[1..].iter().step_by(2) {
        let known = ["--dz", "--dt", "--keys", "--rule", "--surface-law"];
        assert!(known.contains(&option.as_str()), "unknown option {option}");
    }
    if let Some(data) = word("--surface-law") {
        return surface_law(&out, &data);
    }
    let (dz, dt) = (num("--dz"), num("--dt").unwrap_or(10.0));
    let keys = word("--keys").unwrap_or_default();
    let mut c = Case::new(dz, dt, &keys);
    let rule = word("--rule");
    if let Some(r) = &rule {
        c.use_rule(
            match r.as_str() {
                "as_is" => Rule::AsIs,
                "depth" => Rule::Depth(DEPTH_RI),
                "height" => Rule::Height,
                "local" => Rule::Local(ALPHA),
                _ => panic!("unknown rule {r}"),
            },
            &keys,
        );
    }
    let (steps, a) = c.run();
    std::fs::create_dir_all(&out).expect("output folder");
    let file = |n: &str| {
        std::io::BufWriter::new(std::fs::File::create(format!("{out}/{n}")).expect("output"))
    };
    let mut f = file("steps.csv");
    writeln!(f, "time_s,ts,h,pblh,ustar,wth,tau_x,tau_y,energy_residual").unwrap();
    for s in &steps {
        writeln!(
            f,
            "{},{},{},{},{},{},{},{},{}",
            s.time, s.ts, s.h, s.pblh, s.ustar, s.wth, s.tau[0], s.tau[1], s.residual
        )
        .unwrap();
    }
    let mut f = file("profile.csv");
    writeln!(f, "z_low,z_full,theta,u,v,uw,vw,wth").unwrap();
    let l = a.theta.len();
    for k in (0..l).rev() {
        writeln!(
            f,
            "{},{},{},{},{},{},{},{}",
            c.z_half[l - 1 - k],
            c.z_full[k],
            a.theta[k],
            a.u[k],
            a.v[k],
            a.uw[k],
            a.vw[k],
            a.wth[k]
        )
        .unwrap();
    }
    let last = &steps[steps.len() - (3600.0 / dt).round() as usize..];
    let (us, wth) = (mean(last, |s| s.ustar), mean(last, |s| s.wth));
    let angle = mean(last, |s| s.tau[1]).atan2(mean(last, |s| s.tau[0]));
    let worst = steps.iter().map(|s| s.residual.abs()).fold(0.0, f64::max);
    let text = format!(
        "{{\"dz\": {}, \"dt\": {dt}, \"keys\": {keys:?}, \"rule\": {:?}, \"u_geo\": {U_GEO}, \"layers\": {l}, \"h\": {}, \"wth\": {wth}, \"ustar\": {us}, \
         \"angle\": {}, \"obukhov\": {}, \"pblh\": {}, \"ts_end\": {}, \"worst_residual\": {worst}}}",
        dz.map_or("null".into(), |x| x.to_string()),
        rule.unwrap_or_default(),
        mean(last, |s| s.h),
        angle.to_degrees(),
        -us.powi(3) * THETA_REF / (sf::KARMAN * G * wth),
        mean(last, |s| s.pblh),
        steps[steps.len() - 1].ts,
    );
    writeln!(file("summary.json"), "{text}").unwrap();
    // to a log only that the run is whole; the numbers are in the files
    println!("{out}: {} steps, {l} layers, written", steps.len());
}
