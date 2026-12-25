//! Drives the single-column model through the trade-wind case BOMEX (Siebesma et al. 2003, J. Atmos.
//! Sci. 60, 1201–1219, Table B1, eqs. B1–B2 and the text of appendix B), which the `[scm]` keys cannot
//! describe: given initial profiles, subsidence, prescribed cooling and drying, a geostrophic wind that
//! changes with height, prescribed surface fluxes. A measurement (docs/plans/sea-air-dryness.md, reading
//! B): the forcing is added between the steps of the unchanged column through its public fields.
//!
//! ```text
//! cargo run --release -p toyclim-core --example bomex -- OUT.csv [options]
//!   --dt SECONDS (900)   --hours H (24)   --fine      100 m layers below 3 km (else L26)
//!   --own-fluxes         the model's own exchange law over the sea at 300.4 K (else as printed)
//!   --dry                dry adjustment only (else the gate's convection)
//!   --no-physics         forcing alone (run B0)
//!   --keys "A = 1; B = 2"  lines for [convection] (docs/plans/convection-switch-test.md)
//!   --exits FILE         which exit the convection takes in every step (not with --dry, --fine, --no-physics)
//! ```
//!
//! Printed surface fluxes: before each step the lowest layer receives the difference between the printed
//! flux and the flux the model's law gave in the step before, plus what is still owed from earlier steps, so
//! that the sums agree. Subsidence acts as −w ∂x/∂z on θ, q, u and v, as printed: in each half of a layer with the
//! gradient to the neighbour on that side and the mean of w over that half, so that its sum over the column
//! does not depend on where the coarse levels lie. Cooling and drying are means over the layer.
//! Output, one row per hour and layer: height of the layer's lower limit \[m\], mean height, p, layer Δp,
//! q, θ, u, v at the end of the hour; the upward vapour flux through the lower limit \[kg m⁻² s⁻¹\], mean of
//! the hour, by all physics (total) and by the boundary-layer scheme alone (from a second column that takes
//! only that step from the same state); then the hour's mean surface vapour and heat flux into the air, the
//! model's u*, boundary-layer height and rain.

use std::io::Write;
use toyclim_core::config::Config;
use toyclim_core::scm::{Scm, ScmRecord};

#[path = "common/exits.rs"]
mod exits;

const CASE: &str = r#"
schema = 2
description = "BOMEX driver"
model = "scm"
truncation = 21
levels = "L26"
length = "1day"
output_every = "1h"
[scm]
lat = 14.941
lon = -56.5
dt = "15min"
t_air = 299.0
wind = [0.0, 0.0]
wind_mode = "geostrophic"
[scm.surface]
kind = "ocean"
fixed = true
t_initial = 300.4
salinity = 0.98
[star]
t_eff = 5772.0
luminosity = 1.0
mass = 1.0
[orbit]
semi_major_axis = 1.0
eccentricity = 0.0
obliquity = 0.0
spin = "free"
diurnal = true
[planet]
preset = "earth"
[atmosphere]
surface_pressure = 101500.0
composition = { N2 = 0.7808, O2 = 0.2095, Ar = 0.0093, CO2 = 0.0004 }
gas_constant = 287.04
cp = 1004.64
[radiation]
scheme = "none"
[boundary_layer]
scheme = "kprofile"
[convection]
scheme = "sbm"
[moisture]
condensable = "water"
saturation = "ifs_mixed"
"#;

/// Piecewise linear through `pts` (constant outside).
fn lin(pts: &[(f64, f64)], z: f64) -> f64 {
    if z <= pts[0].0 {
        return pts[0].1;
    }
    for w in pts.windows(2) {
        if z <= w[1].0 {
            return w[0].1 + (w[1].1 - w[0].1) * (z - w[0].0) / (w[1].0 - w[0].0);
        }
    }
    pts[pts.len() - 1].1
}

// Table B1. Above 3 km the paper prints nothing: θ keeps its gradient of 3.65 K/km, q falls to 0 at 5.5 km.
fn theta0(z: f64) -> f64 {
    lin(
        &[
            (0.0, 298.7),
            (520.0, 298.7),
            (1480.0, 302.4),
            (2000.0, 308.2),
            (3000.0, 311.85),
            (60_000.0, 311.85 + 57.0 * 3.65),
        ],
        z,
    )
}
fn q0(z: f64) -> f64 {
    1e-3 * lin(
        &[
            (0.0, 17.0),
            (520.0, 16.3),
            (1480.0, 10.7),
            (2000.0, 4.2),
            (3000.0, 3.0),
            (5500.0, 0.0),
        ],
        z,
    )
}
fn u0(z: f64) -> f64 {
    lin(&[(700.0, -8.75), (3000.0, -4.61)], z)
}
/// Geostrophic wind u_g = −10 + 1.8e-3 z, held above 3 km.
fn ug(z: f64) -> f64 {
    -10.0 + 1.8e-3 * z.min(3000.0)
}
fn subsidence(z: f64) -> f64 {
    lin(&[(0.0, 0.0), (1500.0, -0.0065), (2100.0, 0.0)], z)
}
/// Radiative cooling \[K/s\] of θ and drying \[1/s\].
fn cooling(z: f64) -> f64 {
    lin(&[(1500.0, -2.0), (3000.0, 0.0)], z) / 86400.0
}
fn drying(z: f64) -> f64 {
    lin(&[(300.0, -1.2e-8), (500.0, 0.0)], z)
}

/// No forcing is printed above this height \[m\].
const FORCED_BELOW: f64 = 3000.0;

/// Mean of `f` between two heights (midpoint rule, 50 parts).
fn mean(f: fn(f64) -> f64, lo: f64, hi: f64) -> f64 {
    (0..50)
        .map(|i| f(lo + (hi - lo) * (i as f64 + 0.5) / 50.0))
        .sum::<f64>()
        / 50.0
}

/// Pressure on a 10 m grid from the printed θ and q in hydrostatic balance, up to 10 Pa (a θ that rises
/// linearly has its last air near 46 km).
fn pressure(ps: f64, g: f64, rd: f64, kappa: f64) -> Vec<f64> {
    let mut p = vec![ps];
    for i in 0..6000 {
        if p[i] < 10.0 {
            break;
        }
        let z = 10.0 * i as f64 + 5.0;
        let mut pm = p[i];
        for _ in 0..3 {
            let tv = theta0(z) * (pm / 1e5_f64).powf(kappa) * (1.0 + 0.608 * q0(z));
            pm = p[i] * (-g * 5.0 / (rd * tv)).exp();
        }
        p.push(pm * pm / p[i]);
    }
    p
}

/// Heights \[m\] of half and full levels from the present state.
fn heights(m: &Scm) -> (Vec<f64>, Vec<f64>) {
    let l = m.state.nlev;
    let (rd, g) = (m.planet.gas_constant, m.planet.gravity);
    let (mut zh, mut zf) = (vec![0.0; l + 1], vec![0.0; l]);
    for k in (0..l).rev() {
        let h = rd * m.state.t[k] * (1.0 + 0.608 * m.state.q[k]) / g;
        zf[k] = zh[k + 1] + h * (m.ph[k + 1] / m.p[k]).ln();
        zh[k] = if k > 0 {
            zh[k + 1] + h * (m.ph[k + 1] / m.ph[k]).ln()
        } else {
            f64::INFINITY
        };
    }
    (zh, zf)
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let has = |k: &str| args.iter().any(|a| a == k);
    let num = |k: &str, d: f64| {
        args.iter()
            .position(|a| a == k)
            .map_or(d, |i| args[i + 1].parse().expect("a number"))
    };
    let out = args.first().expect("an output file").clone();
    let dt = num("--dt", 900.0);
    let hours = num("--hours", 24.0) as usize;
    let text = CASE.replace("dt = \"15min\"", &format!("dt = \"{dt}s\""));
    let text = if has("--dry") {
        text.replace("scheme = \"sbm\"", "scheme = \"dry\"")
    } else {
        text
    };
    let word = |k: &str| {
        let i = args.iter().position(|a| a == k)?;
        Some(args.get(i + 1).expect("a word").clone())
    };
    let keys = word("--keys").unwrap_or_default().replace(';', "\n");
    let mut asker = word("--exits").map(|f| {
        assert!(!has("--dry") && !has("--fine") && !has("--no-physics"));
        let mut f = std::io::BufWriter::new(std::fs::File::create(f).expect("exits"));
        writeln!(f, "time,exit,cape,precip_conv,precip_ls").unwrap();
        (exits::Asker::new(&text, &keys), f)
    });
    let text = if keys.is_empty() {
        text
    } else {
        exits::with_keys(&text, &keys)
    };
    let mut cfg = Config::parse(&text).expect("case");
    let mut m = Scm::from_config(&cfg).expect("column");
    let (g, rd, cp) = (m.planet.gravity, m.planet.gas_constant, m.planet.cp);
    let kappa = m.planet.kappa();
    let grid = pressure(m.ps, g, rd, kappa);
    if has("--fine") {
        let mut half: Vec<f64> = m
            .sigma_half
            .iter()
            .copied()
            .filter(|s| s * m.ps < grid[300] - 500.0)
            .collect();
        half.extend((0..=30).rev().map(|i| grid[10 * i] / m.ps));
        cfg.sigma_half = Some(half);
        m = Scm::from_config(&cfg).expect("fine column");
    }
    let mut bl = Scm::from_config(&cfg).expect("second column");
    let l = m.state.nlev;
    // layer means of the printed profiles over each layer's pressure range
    for k in 0..l {
        let (mut w, mut s) = (0.0, [0.0; 3]);
        for i in 0..grid.len() - 1 {
            let (a, b) = (grid[i].min(m.ph[k + 1]), grid[i + 1].max(m.ph[k]));
            if a > b {
                let z = 10.0 * i as f64 + 5.0;
                w += a - b;
                for (x, y) in s.iter_mut().zip([theta0(z), q0(z), u0(z)]) {
                    *x += (a - b) * y;
                }
            }
        }
        if w == 0.0 {
            // above the grid
            (w, s) = (1.0, [theta0(60_000.0), 0.0, u0(60_000.0)]);
        }
        m.state.t[k] = s[0] / w * (m.p[k] / 1e5).powf(kappa);
        m.state.q[k] = s[1] / w;
        m.state.u[k] = s[2] / w;
        m.state.v[k] = 0.0;
    }
    let index = |n: &str| m.diag_index(n).unwrap_or_else(|| panic!("no {n}"));
    let (ie, ih, iu, ib) = (index("evap"), index("shf"), index("ustar"), index("pblh"));
    let asked = asker
        .as_ref()
        .map(|_| ["cape", "precip_conv", "precip_ls"].map(index));
    let rains: Vec<usize> = ["precip_conv", "precip_ls"]
        .iter()
        .filter_map(|n| m.diag_index(n))
        .collect();
    assert!(!rains.is_empty());
    let ibl = m
        .schemes
        .iter()
        .position(|s| s.name() == "kprofile_boundary_layer")
        .expect("boundary layer");
    let rho = m.ps / (rd * 300.4 * (1.0 + 0.608 * 0.017));
    let (ep, hp) = (rho * 5.2e-5, rho * cp * 8e-3);
    let (own, still) = (has("--own-fluxes"), has("--no-physics"));
    m.surface.ustar[0] = 0.28;
    let coriolis = 2.0 * m.planet.rotation_rate * m.settings.lat.sin();
    let steps = (3600.0 / dt).round() as usize;
    let (mut last, mut owed) = ([ep, hp], [0.0; 2]);
    if !own && !still {
        bl.state = m.state.clone();
        bl.surface = m.surface.clone();
        let r = bl.step_with(&[ibl]);
        last = [r.diag[ie], r.diag[ih]];
    }
    let mut f = std::io::BufWriter::new(std::fs::File::create(&out).expect("output"));
    writeln!(
        f,
        "hour,k,z_low,z_mid,p,dp,q,theta,u,v,flux,flux_bl,evap,shf,ustar,pblh,rain"
    )
    .unwrap();
    let mut write = |hour: usize, m: &Scm, a: &[Vec<f64>; 2], d: &[f64; 5]| {
        let (zh, zf) = heights(m);
        for k in 0..l {
            let s = &m.state;
            let th = s.t[k] * (1e5 / m.p[k]).powf(kappa);
            write!(
                f,
                "{hour},{k},{},{},{},{},",
                zh[k + 1],
                zf[k],
                m.p[k],
                m.dp[k]
            )
            .unwrap();
            write!(
                f,
                "{},{th},{},{},{},{}",
                s.q[k], s.u[k], s.v[k], a[0][k], a[1][k]
            )
            .unwrap();
            writeln!(f, ",{},{},{},{},{}", d[0], d[1], d[2], d[3], d[4]).unwrap();
        }
    };
    let zero = || [vec![0.0; l], vec![0.0; l]];
    write(0, &m, &zero(), &[0.0; 5]);
    let water = |m: &Scm| (0..l).map(|k| m.state.q[k] * m.dp[k] / g).sum::<f64>();
    let heat = |m: &Scm| (0..l).map(|k| cp * m.state.t[k] * m.dp[k] / g).sum::<f64>();
    let (w0, h0, mut forced, mut worst) = (water(&m), heat(&m), [0.0; 2], [0.0f64; 2]);
    for hour in 1..=hours {
        let (mut acc, mut d) = (zero(), [0.0; 5]);
        for _ in 0..steps {
            // the printed large-scale forcing, all from the state at the start of the step
            let (zh, z) = heights(&m);
            let s = m.state.clone();
            let theta: Vec<f64> = (0..l)
                .map(|k| s.t[k] * (1e5 / m.p[k]).powf(kappa))
                .collect();
            for k in 0..l {
                let (lo, hi) = (zh[k + 1], zh[k].min(FORCED_BELOW));
                if lo >= FORCED_BELOW {
                    continue;
                }
                // the layer's share above and below its middle, each with the gradient to that neighbour
                let depth = zh[k] - lo;
                let mid = z[k].min(hi);
                let (a, b) = (k.saturating_sub(1), (k + 1).min(l - 1));
                let w = [
                    mean(subsidence, mid, hi) * (hi - mid) / depth,
                    mean(subsidence, lo, mid) * (mid - lo) / depth,
                ];
                let sink = |x: &[f64]| {
                    let grad = |i: usize, j: usize| {
                        if i == j {
                            0.0
                        } else {
                            (x[i] - x[j]) / (z[i] - z[j])
                        }
                    };
                    -w[0] * grad(a, k) - w[1] * grad(k, b)
                };
                let over = |f: fn(f64) -> f64| mean(f, lo, hi) * (hi - lo) / depth;
                let exner = (m.p[k] / 1e5).powf(kappa);
                let dt_k = dt * exner * (over(cooling) + sink(&theta));
                let dq_k = dt * (over(drying) + sink(&s.q));
                m.state.t[k] += dt_k;
                m.state.q[k] += dq_k;
                m.state.u[k] += dt * sink(&s.u);
                m.state.v[k] += dt * sink(&s.v);
                forced[0] += dq_k * m.dp[k] / g;
                forced[1] += cp * dt_k * m.dp[k] / g;
            }
            let mut given = [0.0; 2];
            if !own && !still {
                for i in 0..2 {
                    given[i] = ([ep, hp][i] - last[i]) * dt + owed[i];
                }
                let c = g / m.dp[l - 1];
                m.state.q[l - 1] += given[0] * c;
                m.state.t[l - 1] += given[1] * c / cp;
            }
            let before = m.state.q.clone();
            if still {
                m.step_with(&[]);
            } else {
                bl.state = m.state.clone();
                bl.surface = m.surface.clone();
                bl.time = m.time;
                bl.step_with(&[ibl]);
                if let Some((a, _)) = &mut asker {
                    a.look(&m, |_| ()); // no radiation, no clouds: nothing kept between steps
                }
                let r = m.step();
                if let Some((a, f)) = &mut asker {
                    let [cape, conv, ls] = asked.expect("indices").map(|i| r.diag[i]);
                    let exit = exits::EXITS[a.exit(&r)];
                    writeln!(f, "{},{exit},{cape},{conv},{ls}", r.time).unwrap();
                }
                worst[0] = worst[0].max(r.water_residual.abs());
                worst[1] = worst[1].max(r.energy_residual.abs());
                let (e, h) = (r.diag[ie], r.diag[ih]);
                last = [e, h];
                if !own {
                    for i in 0..2 {
                        owed[i] += ([ep, hp][i] - last[i]) * dt - given[i];
                    }
                }
                let rain = rains.iter().map(|&i| r.diag[i]).sum();
                for (x, y) in d.iter_mut().zip([
                    e + given[0] / dt,
                    h + given[1] / dt,
                    r.diag[iu],
                    r.diag[ib],
                    rain,
                ]) {
                    *x += y / steps as f64;
                }
                for (a, new) in acc.iter_mut().zip([&m.state.q, &bl.state.q]) {
                    let mut above = 0.0;
                    for k in 0..l {
                        above += (new[k] - before[k]) * m.dp[k] / g;
                        a[k] += above / dt / steps as f64;
                    }
                }
            }
            // the column has turned the whole wind; put the geostrophic part back (exact rotation about u_g)
            let (c, sn) = ((coriolis * dt).cos(), (coriolis * dt).sin());
            for (k, &h) in z.iter().enumerate() {
                m.state.u[k] += ug(h) * (1.0 - c);
                m.state.v[k] += ug(h) * sn;
            }
        }
        write(hour, &m, &acc, &d);
    }
    let t = hours as f64 * 3600.0;
    println!(
        "{out}: {l} layers; water change {:.9} kg/m2, forcing {:.9}; heat change {:.3} J/m2, forcing {:.3}; \
         mean change without the forcing: {:.6e} kg/m2/s; worst residual of a step {:.1e} kg/m2/s, {:.1e} W/m2; printed fluxes {ep:.4e} kg/m2/s, {hp:.3} W/m2",
        water(&m) - w0, forced[0], heat(&m) - h0, forced[1], (water(&m) - w0 - forced[0]) / t, worst[0], worst[1]
    );
}
