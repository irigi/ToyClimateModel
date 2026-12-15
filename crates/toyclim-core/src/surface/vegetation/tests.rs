//! PV item 1, the parts that need no column (SPEC.md PV; docs/pv-vegetation-design.md).
//! The column parts (energy and water closure, the synchronous coupling on the column) are in
//! `crate::scm::vegetation_tests`.
//!
//! Pass rules, written before the first run:
//!
//! - `pure_states_reproduce_knobs`: in each pure state (forest f = v = 1, grassland f = 0, v = 1,
//!   bare f = v = 0) the snow-free albedo, the snow-free tile albedo, roughness and bucket capacity
//!   equal the knobs, and β(W) equals Manabe's min(1, W/(0.75 C)) of that knob, **bitwise** (`==`);
//!   with snow, the bare state gives exactly the model's formula without vegetation
//!   (`albedo::blend(bare, snow, s)` and s_eff = s), and the forest state's s_eff equals BATS's
//!   d/(10 z₀ₜ + d) exactly.
//! - `parameters_continuous_in_fractions`: on a 41 × 41 grid of (f, v), 0 ≤ f ≤ v ≤ 1, a step
//!   h = 1e-7 in f or in v changes each parameter by at most L·h, with L = 1 for the albedo bands
//!   and s_eff, 6 m for z₀ (z₀ ≤ 1 m times |ln(1/0.004)| = 5.5), 150 kg m⁻² for W_max (largest
//!   difference of two capacities) and 5 for β (1 from the weights, ≤ 150/(0.75·100) = 2 through
//!   W_max, doubled for margin); at W = 20, 90, 140, 240 kg m⁻² and snow S = 0 and 20 kg m⁻².
//! - `equilibrium_forms_match_papers`: Brovkin et al. (1997) eq. (2): f = 0 at T ≤ −15 °C; at
//!   25 °C and P = (a e^{γ·40})^{1/3} (the half-saturation precipitation, 1086 mm) f equals
//!   f_max f₁/2 to 1e-12 relative; Fig. 1b shows the 0.5 isoline near 1100 mm at 25 °C.
//!   Bathiany et al. (2012) eq. (1) at GDD₀ = 10 000 K d against their Fig. 2 ("V* original"):
//!   v* = 0 at P = 60 mm, 0.40 < v* < 0.55 at 200 mm, 0.85 < v* < 0.97 at 500 mm; v* continuous at
//!   P₁ and P₂ (|v*(P ± 1e-9 mm) − v*(P)| < 1e-6).
//! - `relaxation_has_the_right_tau`: constant targets, daily exact steps; the e-folding time
//!   measured from the trajectory (log-linear interpolation between days) equals τ_t for trees,
//!   τ_g for v ≥ v_min and τ_t for v < v_min to 1e-3 relative; the state after 3600 days with
//!   30-day steps equals the state with daily steps to 1e-12. (First written as "10 years",
//!   which 30-day steps cannot reach: the first run compared 3630 with 3650 days and failed;
//!   corrected to equal durations, the tolerance unchanged.)
//! - `asynchronous_iteration_converges_on_fixed_climate`: a fixed climate on two land points and
//!   one ocean point (None). w = 1: converged after 2 iterations, state = (f*, v*) exactly, the
//!   ocean point untouched. w = 0.5, tolerance 1e-3, from forest: converged at the predicted
//!   iteration k (first k with w(1 − w)^{k−1} r₀ < tolerance, r₀ the initial distance) and the
//!   remaining distance ≤ tolerance (1 − w)/w.
//! - `permanent_snow_gives_no_vegetation` (owner, question 36 (d); written 2026-12-13 before its
//!   first run): a cold, wet climate (T̄ = −5 °C, GDD₀ = 200 K d, P = 300 mm) with no snow-free
//!   time gives f* = v* = 0 exactly, while the same climate with a snow-free fraction of 0.1 gives
//!   f* > 0 and v* > 0 (the forms alone do not give zero); the accumulator reports a snow-free
//!   fraction of exactly 0 when every step ends with snow and exactly 0.5 when half do.
//! - `climatology_from_inside_an_orbit` (code review, 2026-12-13; written before its first run):
//!   tas = 280 + 20 sin(2π t / year) K in daily steps of a 360-day orbit; a climatology restarted
//!   at day 100 completes after 620 days, and its T̄ and GDD₀ equal those of a climatology over
//!   one full orbit from day 0 to 1e-9 relative. (Corrected after its first run: the first
//!   version said it "holds the rest of that orbit and one full orbit"; with that content the
//!   part containing day 100 weights its days unevenly and missed by 1.3e-3. The criterion is
//!   unchanged; the code now skips the rest of the orbit after a restart.)
//! - `restart_on_a_boundary_reached_by_summed_steps` (review of PRs #29–#33, 2026-12-15;
//!   written before its first run): a 360-day orbit in steps of 86 400 / 7 s, the time a running
//!   sum of the steps as in the model; restarted at the time reached after one orbit of steps
//!   (one orbit up to round-off), the climatology completes after exactly one more orbit of
//!   steps (2520), not two orbits or one orbit and a step.
//! - `asynchronous_iteration_with_feedback_converges` (beyond item 1): a climate whose
//!   precipitation rises with v (P = 150 + 100 v mm/yr, GDD₀ 10 000 K d, as the conceptual model
//!   of Brovkin et al. 1998) converges within 20 iterations to a state with
//!   |x − equilibrium(climate(x))| < tolerance.

use super::climate::{async_step, iterate_asynchronous, AsyncSettings};
use super::*;
use crate::surface::albedo::blend;

fn pure_states() -> [(&'static str, f64, f64); 3] {
    [
        ("forest", 1.0, 1.0),
        ("grass", 0.0, 1.0),
        ("bare", 0.0, 0.0),
    ]
}

#[test]
fn pure_states_reproduce_knobs() {
    let pr = VegetationParams::default();
    let bare = [0.15, 0.30];
    let snow_alb = [0.9, 0.6];
    for (name, f, v) in pure_states() {
        let c = Cover::from_state(f, v);
        let (alb, z0, cap) = match name {
            "forest" => (pr.albedo_tree, pr.z0_tree, pr.bucket_tree),
            "grass" => (pr.albedo_grass, pr.z0_grass, pr.bucket_grass),
            _ => (bare, pr.z0_bare, pr.bucket_bare),
        };
        assert_eq!(
            pr.snow_free_albedo(&c, bare),
            alb,
            "{name} snow-free albedo"
        );
        assert_eq!(
            pr.albedo(&c, bare, snow_alb, 0.0, 0.0, 330.0),
            (alb, 0.0),
            "{name} albedo without snow"
        );
        assert_eq!(pr.roughness(&c), z0, "{name} z0");
        assert_eq!(pr.bucket_capacity(&c), cap, "{name} capacity");
        for w in [0.0, 10.0, 50.0, 0.75 * cap, cap, 1.2 * cap] {
            let manabe = (w / (0.75 * cap)).clamp(0.0, 1.0);
            assert_eq!(pr.beta(&c, w), manabe, "{name} beta at W = {w}");
        }
    }
    // with snow: bare = the model without vegetation; forest = BATS canopy masking
    let (s_kg, rho) = (20.0, 330.0);
    let sg = s_kg / (s_kg + 8.8);
    let c = Cover::from_state(0.0, 0.0);
    assert_eq!(
        pr.albedo(&c, bare, snow_alb, sg, s_kg, rho),
        (blend(bare, snow_alb, sg), sg)
    );
    let c = Cover::from_state(1.0, 1.0);
    let d = s_kg / rho;
    assert_eq!(pr.snow_fraction(&c, sg, s_kg, rho), d / (10.0 * 1.0 + d));
    eprintln!(
        "pure states: knobs reproduced bitwise; forest s_eff {:.4} vs ground {:.4} at S = 20",
        d / (10.0 + d),
        sg
    );
}

#[test]
fn parameters_continuous_in_fractions() {
    let pr = VegetationParams::default();
    let bare = [0.15, 0.30];
    let snow_alb = [0.9, 0.6];
    let h = 1e-7;
    let n = 40;
    // name, Lipschitz bound, parameter vector at (f, v)
    let params = |f: f64, v: f64, s: f64| -> Vec<f64> {
        let c = Cover::from_state(f, v);
        let sg = s / (s + 8.8);
        let (a, seff) = pr.albedo(&c, bare, snow_alb, sg, s, 330.0);
        let mut x = vec![a[0], a[1], seff, pr.roughness(&c), pr.bucket_capacity(&c)];
        for w in [20.0, 90.0, 140.0, 240.0] {
            x.push(pr.beta(&c, w));
        }
        x
    };
    let bound = [1.0, 1.0, 1.0, 6.0, 150.0, 5.0, 5.0, 5.0, 5.0];
    let names = [
        "alb_vis", "alb_nir", "s_eff", "z0", "W_max", "beta20", "beta90", "beta140", "beta240",
    ];
    let mut worst = vec![0.0f64; bound.len()];
    for s in [0.0, 20.0] {
        for i in 0..=n {
            for j in i..=n {
                let (f, v) = (i as f64 / n as f64, j as f64 / n as f64);
                let x0 = params(f, v, s);
                // steps that stay in 0 ≤ f ≤ v ≤ 1
                let mut moves = Vec::new();
                if f + h <= v {
                    moves.push((f + h, v));
                }
                if f - h >= 0.0 {
                    moves.push((f - h, v));
                }
                if v + h <= 1.0 {
                    moves.push((f, v + h));
                }
                if v - h >= f {
                    moves.push((f, v - h));
                }
                for (f1, v1) in moves {
                    let x1 = params(f1, v1, s);
                    for k in 0..bound.len() {
                        let r = (x1[k] - x0[k]).abs() / h;
                        worst[k] = worst[k].max(r);
                        assert!(
                            r <= bound[k],
                            "{}: |Δ|/h = {r} > {} at f = {f}, v = {v}, S = {s}",
                            names[k],
                            bound[k]
                        );
                    }
                }
            }
        }
    }
    for k in 0..bound.len() {
        eprintln!(
            "continuity: {} max |Δ|/h = {:.4} (bound {})",
            names[k], worst[k], bound[k]
        );
    }
}

#[test]
fn equilibrium_forms_match_papers() {
    let pr = VegetationParams::default();
    assert_eq!(pr.tree_equilibrium(-15.0, 1000.0), 0.0);
    assert_eq!(pr.tree_equilibrium(-20.0, 1000.0), 0.0);
    let x: f64 = 25.0 + 15.0;
    let p_half = (2.6e6 * (0.155 * x).exp()).powf(1.0 / 3.0);
    let half = 0.95 * (1.0 - (-0.45 * x).exp()) / 2.0;
    let f = pr.tree_equilibrium(25.0, p_half);
    assert!((f / half - 1.0).abs() < 1e-12, "{f} vs {half}");
    let g = 10_000.0;
    let v60 = pr.vegetated_equilibrium(g, 60.0);
    let v200 = pr.vegetated_equilibrium(g, 200.0);
    let v500 = pr.vegetated_equilibrium(g, 500.0);
    assert_eq!(v60, 0.0);
    assert!((0.40..0.55).contains(&v200), "v*(200 mm) = {v200}");
    assert!((0.85..0.97).contains(&v500), "v*(500 mm) = {v500}");
    let d = g - 900.0;
    let p1 = 28.0 * (0.5 * 1.7e-4 * d).exp();
    let p2 = p1 + (1.7e-4 * d).exp() / (0.03f64 * 0.0011).sqrt();
    for p in [p1, p2] {
        let a = pr.vegetated_equilibrium(g, p - 1e-9);
        let b = pr.vegetated_equilibrium(g, p + 1e-9);
        let c = pr.vegetated_equilibrium(g, p);
        assert!(
            (a - c).abs() < 1e-6 && (b - c).abs() < 1e-6,
            "jump at P = {p}: {a} {c} {b}"
        );
    }
    eprintln!(
        "equilibrium: P_half(25 °C) = {p_half:.1} mm, f = {f:.4}; v*(60, 200, 500 mm) = \
         {v60:.3}, {v200:.4}, {v500:.4}; P1 = {p1:.1}, P2 = {p2:.1} mm"
    );
}

/// e-folding time of a daily trajectory x(t_k), t_k = k days, towards `target` \[s\].
fn efold(xs: &[f64], target: f64) -> f64 {
    let d0 = (xs[0] - target).abs();
    let goal = d0 * (-1.0f64).exp();
    for k in 1..xs.len() {
        let (a, b) = ((xs[k - 1] - target).abs(), (xs[k] - target).abs());
        if b <= goal {
            let frac = (a.ln() - goal.ln()) / (a.ln() - b.ln());
            return (k as f64 - 1.0 + frac) * DAY;
        }
    }
    f64::NAN
}

#[test]
fn relaxation_has_the_right_tau() {
    let pr = VegetationParams::default();
    // trees and grass branch: v ≥ v_min throughout
    let mut veg = Vegetation::new(pr.clone(), 1);
    veg.set(0, 0.1, 0.2);
    let target = (0.6, 0.9);
    let days = (3.0 * pr.tau_tree / DAY) as usize;
    let (mut fs, mut vs) = (vec![veg.tree[0]], vec![veg.vegetated[0]]);
    for _ in 0..days {
        veg.relax(0, target, DAY);
        fs.push(veg.tree[0]);
        vs.push(veg.vegetated[0]);
    }
    let tf = efold(&fs, target.0);
    let tv = efold(&vs, target.1);
    // low branch: v < v_min, receding to 0
    let mut veg = Vegetation::new(pr.clone(), 1);
    veg.set(0, 0.0, 0.08);
    let mut ls = vec![veg.vegetated[0]];
    for _ in 0..days {
        veg.relax(0, (0.0, 0.0), DAY);
        ls.push(veg.vegetated[0]);
    }
    let tl = efold(&ls, 0.0);
    let yr = YEAR;
    eprintln!(
        "relaxation: tau trees {:.4} yr (knob {:.1}), v (>= v_min) {:.4} yr (knob {:.1}), \
         v (< v_min) {:.4} yr (knob {:.1})",
        tf / yr,
        pr.tau_tree / yr,
        tv / yr,
        pr.tau_grass / yr,
        tl / yr,
        pr.tau_tree / yr
    );
    for (got, want, what) in [
        (tf, pr.tau_tree, "trees"),
        (tv, pr.tau_grass, "v >= v_min"),
        (tl, pr.tau_tree, "v < v_min"),
    ] {
        eprintln!(
            "relaxation: {what}: relative error of tau {:.2e}",
            got / want - 1.0
        );
        assert!((got / want - 1.0).abs() < 1e-3, "{what}: {got} vs {want}");
    }
    // step-size independence over 3600 days
    let run = |dt_days: usize| {
        let mut v = Vegetation::new(pr.clone(), 1);
        v.set(0, 0.1, 0.2);
        for _ in 0..(3600 / dt_days) {
            v.relax(0, target, dt_days as f64 * DAY);
        }
        (v.tree[0], v.vegetated[0])
    };
    let (a, b) = (run(1), run(30));
    eprintln!(
        "relaxation: 3600 d, daily vs 30-day steps: Δf {:.2e}, Δv {:.2e}",
        (a.0 - b.0).abs(),
        (a.1 - b.1).abs()
    );
    assert!((a.0 - b.0).abs() < 1e-12 && (a.1 - b.1).abs() < 1e-12);
}

fn fixed_climate() -> AnnualClimate {
    // temperate, wet: both forms well inside (0, 1)
    AnnualClimate {
        t_mean: 273.15 + 10.0,
        gdd0: 3500.0,
        precip: 600.0 / YEAR,
        snow_free: 1.0,
    }
}

#[test]
fn asynchronous_iteration_converges_on_fixed_climate() {
    let pr = VegetationParams::default();
    let clim = fixed_climate();
    let (fstar, vstar) = pr.equilibrium(&clim);
    assert!(fstar > 0.05 && vstar - fstar > 0.05, "{fstar} {vstar}");
    let climates = vec![Some(clim), None, Some(clim)];
    // w = 1
    let mut veg = Vegetation::new(pr.clone(), 3);
    veg.set(0, 1.0, 1.0);
    let set = AsyncSettings {
        relaxation: 1.0,
        tolerance: 0.01,
        ..Default::default()
    };
    let rep = iterate_asynchronous(&mut veg, &set, |_| climates.clone(), |v| v);
    eprintln!("async w = 1: changes {:?}", rep.changes);
    assert!(rep.converged && rep.changes.len() == 2, "{rep:?}");
    for p in [0, 2] {
        assert_eq!((veg.tree[p], veg.vegetated[p]), (fstar, vstar));
    }
    assert_eq!((veg.tree[1], veg.vegetated[1]), (0.0, 0.0));
    // w = 0.5
    let (w, tol) = (0.5, 1e-3);
    let mut veg = Vegetation::new(pr.clone(), 3);
    veg.set(0, 1.0, 1.0);
    veg.set(2, 1.0, 1.0);
    let r0 = (1.0 - fstar).max(1.0 - vstar);
    let k_pred = (1..100)
        .find(|&k| w * (1.0f64 - w).powi(k - 1) * r0 < tol)
        .unwrap() as usize;
    let set = AsyncSettings {
        relaxation: w,
        tolerance: tol,
        max_iterations: 100,
        ..Default::default()
    };
    let rep = iterate_asynchronous(&mut veg, &set, |_| climates.clone(), |v| v);
    let rem = (veg.tree[0] - fstar)
        .abs()
        .max((veg.vegetated[0] - vstar).abs());
    eprintln!(
        "async w = 0.5: {} iterations (predicted {k_pred}), remaining distance {rem:.2e} \
         (bound {:.2e}); f* {fstar:.4}, v* {vstar:.4}",
        rep.changes.len(),
        tol * (1.0 - w) / w
    );
    assert!(rep.converged && rep.changes.len() == k_pred, "{rep:?}");
    assert!(rem <= tol * (1.0 - w) / w);
}

#[test]
fn asynchronous_iteration_with_feedback_converges() {
    let pr = VegetationParams::default();
    let climate = |v: f64| AnnualClimate {
        t_mean: 273.15 + 27.0,
        gdd0: 10_000.0,
        precip: (150.0 + 100.0 * v) / YEAR,
        snow_free: 1.0,
    };
    let set = AsyncSettings::default();
    for start in [0.0, 1.0] {
        let mut veg = Vegetation::new(pr.clone(), 1);
        veg.set(0, start, start);
        let rep = iterate_asynchronous(
            &mut veg,
            &set,
            |v: &mut Vegetation| vec![Some(climate(v.vegetated[0]))],
            |v| v,
        );
        let eq = pr.equilibrium(&climate(veg.vegetated[0]));
        let gap = (veg.tree[0] - eq.0)
            .abs()
            .max((veg.vegetated[0] - eq.1).abs());
        eprintln!(
            "async feedback from {start}: {:?}, v = {:.4}, gap {gap:.2e}",
            rep.changes, veg.vegetated[0]
        );
        assert!(rep.converged && gap < set.tolerance);
        // a further step changes less than the tolerance
        assert!(
            async_step(&mut veg.clone(), &[Some(climate(veg.vegetated[0]))], 1.0) < set.tolerance
        );
    }
}

#[test]
fn permanent_snow_gives_no_vegetation() {
    let pr = VegetationParams::default();
    let mut c = AnnualClimate {
        t_mean: 273.15 - 5.0,
        gdd0: 200.0,
        precip: 300.0 / YEAR,
        snow_free: 0.0,
    };
    let frozen = pr.equilibrium(&c);
    c.snow_free = 0.1;
    let thawing = pr.equilibrium(&c);
    eprintln!("permanent snow: equilibrium {frozen:?}; with a snow-free fraction 0.1: {thawing:?}");
    assert_eq!(frozen, (0.0, 0.0));
    assert!(thawing.0 > 0.0 && thawing.1 > 0.0);
    let year = 360.0 * DAY;
    let mut acc = ClimateAccumulator::new(year, 12, 1, 2);
    let mut out = None;
    let mut k = 0usize;
    while out.is_none() {
        let t = k as f64 * DAY;
        out = acc.add(
            t,
            DAY,
            &[260.0, 260.0],
            &[0.0, 0.0],
            &[false, k.is_multiple_of(2)],
        );
        k += 1;
    }
    let out = out.unwrap();
    eprintln!(
        "permanent snow: snow-free fractions {} and {} after {k} days",
        out[0].snow_free, out[1].snow_free
    );
    assert_eq!(out[0].snow_free, 0.0);
    assert_eq!(out[1].snow_free, 0.5);
}

#[test]
fn climatology_from_inside_an_orbit() {
    let year = 360.0 * DAY;
    let tas = |t: f64| 280.0 + 20.0 * (2.0 * std::f64::consts::PI * t / year).sin();
    let run = |start: usize| {
        let mut acc = ClimateAccumulator::new(year, 12, 1, 1);
        acc.restart(start as f64 * DAY);
        let mut k = start;
        loop {
            let t = k as f64 * DAY;
            let mid = t + 0.5 * DAY;
            if let Some(c) = acc.add(t, DAY, &[tas(mid)], &[1e-5], &[true]) {
                return (c[0], k + 1 - start);
            }
            k += 1;
        }
    };
    let (full, n_full) = run(0);
    let (inside, n_inside) = run(100);
    let rel = ((inside.t_mean - full.t_mean) / full.t_mean)
        .abs()
        .max(((inside.gdd0 - full.gdd0) / full.gdd0).abs());
    eprintln!(
        "inside an orbit: {n_full} and {n_inside} days; T {:.6} / {:.6} K, GDD0 {:.4} / {:.4}; \
         max relative difference {rel:.2e}",
        full.t_mean, inside.t_mean, full.gdd0, inside.gdd0
    );
    assert_eq!((n_full, n_inside), (360, 620));
    assert!(rel < 1e-9);
}

#[test]
fn restart_on_a_boundary_reached_by_summed_steps() {
    let year = 360.0 * DAY;
    let dt = DAY / 7.0;
    let per_orbit = 7 * 360;
    for orbits in 1..=5 {
        let mut t = 0.0;
        for _ in 0..orbits * per_orbit {
            t += dt;
        }
        let mut acc = ClimateAccumulator::new(year, 12, 1, 1);
        acc.restart(t);
        let mut n = 0;
        loop {
            n += 1;
            let done = acc.add(t, dt, &[280.0], &[1e-5], &[true]).is_some();
            t += dt;
            if done || n > 3 * per_orbit {
                break;
            }
        }
        eprintln!(
            "restart after {orbits} orbit(s) of summed steps (t / year − {orbits} = {:.2e}): {n} steps",
            (t - n as f64 * dt) / year - orbits as f64
        );
        assert_eq!(n, per_orbit, "after {orbits} orbit(s)");
    }
}
