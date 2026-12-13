//! P6b criterion 1 (SPEC.md §9.6): analytic tests of the reduced-gravity layer.
//!
//! PASS RULES (stated 2026-12-12, before the first run):
//! 1. **Stommel gyre.** Basin: a sector of the production grid, T42 (64 × 128), the rows between
//!    20° and 40°N, 60° of longitude, closed on all sides; default H, g′ and r (Stommel layer
//!    of 1.5 cells). At every streamfunction point farther than 3 r/β from the western wall,
//!    |ψ_model − ψ_Stommel| ≤ 0.10 ψ_Stommel, the local value, at the steady state (reached when
//!    ψ changes by less than 1e-4 of its maximum in a year).
//! 2. **Mass.** With random coasts and a time-varying random stress on the whole sphere, the
//!    volume anomaly stays below 1e-13 of Σ|η| area at every step: round-off.
//! 3. **Coasts.** In the same run the velocity on every closed face and η on every land cell are
//!    exactly 0.
//!
//! 4. **Sverdrup interior** (owner, question 34, step 1; stated 2026-12-13, before the first run).
//!    Basin: 20°–40°N as in rule 1, but 67.5° of longitude (12 cells at T21, 24 at T42), about three
//!    times wider (6500 km at 30°) than the gyre is tall (2200 km); closed; default H and g′, the
//!    same stress as rule 1; T21 and T42. At the steady state, in every row, the layer's ψ at the
//!    first ψ point at least 3 r/β and at least one cell east of the western wall is within 20 % of
//!    the Sverdrup ψ of the same stress at that point: curl τ / (ρ β) times the distance to the
//!    eastern wall along the row, with β = 2Ω cos φ / a and the curl at the latitude of the row
//!    edge (the analytic curl; its centred difference over a T21 row differs by 3 %). The 20 %
//!    is the tolerance of `tools/sverdrup.py` (question 33). **Expected, from the analytic Stommel
//!    solution in this basin (computed before the run):** the interior is friction-limited at
//!    every width the scan covers: Stommel / Sverdrup at 3 r/β is 0.15, 0.18, 0.22, 0.29 at T21
//!    and 0.22, 0.29, 0.36, 0.46 at T42 for widths 1.5, 1.0, 0.75, 0.5 cells; 20 % needs about
//!    0.1 cells at T42. With the present width the rule is expected to fail; that is recorded.
//! 5. **No grid-scale oscillation at the western boundary** (question 34, step 2 (c); stated
//!    before the run). In the basins of rules 1 and 4, along every row of the steady state, ψ
//!    rises from the western wall to one maximum and falls from it to the eastern wall: no step
//!    of ψ against that pattern exceeds 1e-3 of the row's largest |ψ|. A 2Δx wave at the
//!    boundary shows as a second extremum (v changes sign more than once).
//!
//! WIDTH SCAN (question 34, step 2; stated before the run). A Stommel width passes if, at 1.5,
//! 1.0, 0.75 and 0.5 cells: (a) rule 4 holds at T21 and T42; (b) rule 1 (10 %, T42, default g′,
//! the Stommel solution with the same r) holds; (c) rule 5 holds at T21 and T42; (d) the planet
//! and grid checks of `tests/ocean_heat.rs` rule 5 and the restart and thread test of
//! `tests/ocean_coupled.rs` pass with that width. The smallest width that passes all four is
//! adopted (owner, ruling 2); if none passes, none is adopted.
//!
//! Stommel (1948), eqs. (9), (10), (19), (20) (docs/papers/stommel1948.md), on a β-plane, f and β at the sector's middle latitude φ₀, x = a cos φ₀ (λ − λ_w),
//! y = a (φ − φ_s), 0 ≤ x ≤ L, 0 ≤ y ≤ b: r ∇²ψ + β ψ_x = −(F π / ρ b) sin(π y / b), ψ = 0 on the
//! walls, so ψ = (F b / ρ r π) sin(π y / b) [1 − p e^{Ax} − q e^{Bx}], A, B = −β/2r ± √((β/2r)² +
//! (π/b)²), p = (1 − e^{BL}) / (e^{AL} − e^{BL}), q = 1 − p. The stress is zonal and chosen so that
//! its curl **on the sphere** is that right-hand side exactly.

use std::f64::consts::{PI, TAU};
use toyclim_core::grid::GaussianGrid;
use toyclim_core::surface::ocean_wind::{row_edges, stommel_friction, CGrid, Layer, LayerParams};
use toyclim_core::util::SplitMix64;

const A: f64 = 6.37122e6;
const OMEGA: f64 = 7.292e-5;
const RHO: f64 = 1000.0;
const YEAR: f64 = 365.25 * 86400.0;

struct Gyre {
    /// Largest |ψ − ψ_S| / ψ_S beyond 3 r/β, and over the whole basin relative to max ψ_S.
    interior: f64,
    basin: f64,
    psi_max: f64,
    stommel_max: f64,
    periods: usize,
    /// Rule 4: per row (north to south), the layer's ψ and the Sverdrup ψ at the first point at
    /// least 3 r/β and one cell from the western wall; the largest |ψ / ψ_Sv − 1|.
    sverdrup_rows: Vec<(f64, f64)>,
    sverdrup: f64,
    /// Rule 5: the largest step of ψ against "rise to one maximum, then fall", over the rows,
    /// relative to each row's largest |ψ|; and the number of rows where v changes sign more
    /// than once.
    wiggle: f64,
    wiggle_rows: usize,
}

/// Spin the gyre up to its steady state; `speedup` multiplies g′ (the steady state does not
/// depend on g′, the spin-up time does) and divides the length of a period (a year). Rule 1's
/// basin: 20°–40°N, 60° of longitude, a Stommel width of 1.5 cells.
fn gyre(nlat: usize, speedup: f64) -> Gyre {
    gyre_in(nlat, speedup, 1.5, nlat * 2 / 6)
}

/// Rule 4's basin: 67.5° of longitude.
fn wide(nlat: usize, speedup: f64, cells: f64) -> Gyre {
    gyre_in(nlat, speedup, cells, nlat * 2 * 3 / 16)
}

/// The basin of 20°–40°N and `cols` columns, friction from a Stommel width of `cells` cells.
fn gyre_in(nlat: usize, speedup: f64, cells: f64, cols: usize) -> Gyre {
    let nlon = 2 * nlat;
    let g = GaussianGrid::new(nlat, nlon);
    let edge: Vec<f64> = row_edges(&g).iter().map(|m| m.asin()).collect();
    let (lo, hi) = (20f64.to_radians(), 40f64.to_radians());
    let rows: Vec<usize> = (0..nlat)
        .filter(|&j| g.lat[j] > lo && g.lat[j] < hi)
        .collect();
    let (j0, j1) = (rows[0], *rows.last().unwrap());
    let mut ocean = vec![false; nlat * nlon];
    for &j in &rows {
        for i in 1..=cols {
            ocean[j * nlon + i] = true;
        }
    }
    let cg = CGrid::new(&g, A, OMEGA, &ocean);
    let (south, north) = (edge[j1 + 1], edge[j0]);
    let mid = 0.5 * (south + north);
    let p = LayerParams {
        depth: 400.0,
        reduced_gravity: 0.03 * speedup,
        friction: stommel_friction(A, OMEGA, nlon, cells),
    };
    let (beta, r) = (2.0 * OMEGA * mid.cos() / A, p.friction);
    let (b, dl) = (A * (north - south), TAU / nlon as f64);
    let l = A * mid.cos() * dl * cols as f64;
    let f0 = 0.1; // N m⁻²

    // T(φ) = τ_x cos φ with curl = −(1 / a cos φ) dT/dφ = −(F π / b) sin k(φ − φ_s)
    let k = PI / (north - south);
    let prim = |x: f64| {
        -0.5 * (((k + 1.0) * x - k * south).cos() / (k + 1.0)
            + ((k - 1.0) * x - k * south).cos() / (k - 1.0))
    };
    let offset = 0.5 * (prim(south) + prim(north)); // a constant in T has no curl
    let taux: Vec<f64> = (0..nlat * nlon)
        .map(|q| {
            let x = g.lat[q / nlon];
            f0 * PI / b * A * (prim(x) - offset) / x.cos()
        })
        .collect();
    let tauy = vec![0.0; nlat * nlon];

    let h = -beta / (2.0 * r);
    let d = (h * h + (PI / b).powi(2)).sqrt();
    let (ea, eb) = (h + d, h - d);
    let pp = (1.0 - (eb * l).exp()) / ((ea * l).exp() - (eb * l).exp());
    let stommel = |x: f64, y: f64| {
        f0 * b / (RHO * r * PI)
            * (PI * y / b).sin()
            * (1.0 - pp * (ea * x).exp() - (1.0 - pp) * (eb * x).exp())
    };
    // ψ at the cell corners inside the basin, integrated from the western wall: ψ_x = H v
    let psi = |s: &Layer| -> Vec<(f64, f64, f64)> {
        let mut out = Vec::new();
        for j in j0..j1 {
            let mut t = 0.0;
            for i in 1..cols {
                t += p.depth * s.v[j * nlon + i] * cg.len_v[j];
                let x = A * mid.cos() * dl * i as f64;
                out.push((x, A * (edge[j + 1] - south), t));
            }
        }
        out
    };
    let mut s = Layer::at_rest(&cg);
    let mut old = psi(&s);
    let mut periods = 0;
    loop {
        for _ in 0..365 {
            s.step(&cg, &p, &taux, &tauy, YEAR / speedup / 365.0);
        }
        periods += 1;
        let new = psi(&s);
        let top = new.iter().fold(0.0f64, |m, x| m.max(x.2.abs()));
        let ch = (new.iter().zip(&old)).fold(0.0f64, |m, (a, b)| m.max((a.2 - b.2).abs()));
        old = new;
        if ch < 1e-4 * top {
            break;
        }
        assert!(periods < 200, "no steady state: {ch} of {top}");
    }
    // Rules 4 and 5, row by row; `old` holds cols − 1 points per row, west to east.
    let n = cols - 1;
    let (mut sverdrup_rows, mut sverdrup) = (Vec::new(), 0.0f64);
    let (mut wiggle, mut wiggle_rows) = (0.0f64, 0);
    let curl = |phi: f64| -f0 * PI / b * (k * (phi - south)).sin();
    for (jj, row) in old.chunks(n).enumerate() {
        let phi = edge[j0 + jj + 1];
        let beta_e = 2.0 * OMEGA * phi.cos() / A;
        let first = (1..=n)
            .find(|&i| A * mid.cos() * dl * i as f64 >= (3.0 * r / beta).max(A * mid.cos() * dl))
            .unwrap_or(n);
        let east = A * phi.cos() * dl * (cols - first) as f64;
        let sv = -curl(phi) / (RHO * beta_e) * east;
        let lay = row[first - 1].2;
        sverdrup_rows.push((lay, sv));
        sverdrup = sverdrup.max((lay / sv - 1.0).abs());
        // with the closing wall: 0, ψ_1 … ψ_n, 0
        let mut line = vec![0.0];
        line.extend(row.iter().map(|x| x.2));
        line.push(0.0);
        let top = line.iter().fold(0.0f64, |m, x| m.max(x.abs()));
        let peak = (0..line.len())
            .max_by(|&a, &c| line[a].abs().total_cmp(&line[c].abs()))
            .unwrap();
        let sign = line[peak].signum();
        let mut bad = 0.0f64;
        for i in 1..line.len() {
            let step = sign * (line[i] - line[i - 1]);
            bad = bad.max(if i <= peak { -step } else { step });
        }
        if top > 0.0 {
            wiggle = wiggle.max(bad / top);
        }
        let d: Vec<f64> = line.windows(2).map(|w| w[1] - w[0]).collect();
        let changes = d
            .windows(2)
            .filter(|w| w[0] != 0.0 && w[1] != 0.0 && w[0].signum() != w[1].signum())
            .count();
        wiggle_rows += usize::from(changes > 1);
    }
    let mut out = Gyre {
        interior: 0.0,
        basin: 0.0,
        psi_max: old.iter().fold(0.0f64, |m, x| m.max(x.2)),
        stommel_max: old
            .iter()
            .fold(0.0f64, |m, &(x, y, _)| m.max(stommel(x, y))),
        periods,
        sverdrup_rows,
        sverdrup,
        wiggle,
        wiggle_rows,
    };
    for &(x, y, v) in &old {
        let a = stommel(x, y);
        out.basin = out.basin.max((v - a).abs() / out.stommel_max);
        if x > 3.0 * r / beta {
            out.interior = out.interior.max((v - a).abs() / a);
        }
    }
    out
}

fn report(name: &str, g: &Gyre) {
    println!(
        "{name}: max local error beyond 3 r/β {:.2} %, anywhere {:.2} % of the maximum; \
         ψ max {:.2} Sv, Stommel {:.2} Sv; {} periods",
        100.0 * g.interior,
        100.0 * g.basin,
        g.psi_max / 1e6,
        g.stommel_max / 1e6,
        g.periods
    );
}

/// The gyre of rule 1 at T42 with 25 g′ (faster spin-up, same steady state), quick enough for
/// every check; the rule itself is tested below with the default g′.
#[test]
fn stommel_gyre_fast_spin_up() {
    let g = gyre(64, 25.0);
    report("T42, 25 g′", &g);
    assert!(g.interior <= 0.10);
}

/// Rule 1 as stated: T42, default parameters. T21 and T85 are recorded.
#[test]
#[ignore]
fn stommel_gyre() {
    let g = gyre(64, 1.0);
    report("T42 (rule: 10 %)", &g);
    for (n, name) in [(32, "T21"), (128, "T85")] {
        report(&format!("{name} (record)"), &gyre(n, 1.0));
    }
    assert!(g.interior <= 0.10);
}

fn report_wide(name: &str, g: &Gyre) {
    let rows: Vec<String> = (g.sverdrup_rows.iter())
        .map(|(l, s)| format!("{:.2}/{:.2}", l / 1e6, s / 1e6))
        .collect();
    println!(
        "{name}: layer / Sverdrup at the interior edge [Sv], north to south: {}; worst miss \
         {:.1} %; wiggle {:.1e}, rows with v changing sign more than once {}; {} periods",
        rows.join("  "),
        100.0 * g.sverdrup,
        g.wiggle,
        g.wiggle_rows,
        g.periods
    );
}

/// Rule 5 at the present width, with 25 g′ (the steady state does not depend on g′).
#[test]
fn no_grid_scale_wave_at_the_western_boundary() {
    for nlat in [32, 64] {
        let (a, b) = (gyre(nlat, 25.0), wide(nlat, 25.0, 1.5));
        report_wide(&format!("T{} rule 1 basin", (nlat * 2 - 1) / 3), &a);
        report_wide(&format!("T{} rule 4 basin", (nlat * 2 - 1) / 3), &b);
        assert!(a.wiggle <= 1e-3 && b.wiggle <= 1e-3);
    }
}

/// Rule 4 at the present width: expected to FAIL (see the rule); run with --ignored to record.
#[test]
#[ignore]
fn sverdrup_interior() {
    let (t21, t42) = (wide(32, 1.0, 1.5), wide(64, 1.0, 1.5));
    report_wide("T21 (rule: 20 %)", &t21);
    report_wide("T42 (rule: 20 %)", &t42);
    assert!(t21.sverdrup <= 0.2 && t42.sverdrup <= 0.2);
}

/// The width scan of question 34, step 2: (a) rule 4 and (c) rule 5 at T21 and T42 with 25 g′,
/// (b) rule 1 at T42 with the default g′, for each width. A record: prints, asserts nothing.
#[test]
#[ignore]
fn width_scan() {
    for cells in [1.5, 1.0, 0.75, 0.5] {
        for nlat in [32, 64] {
            let t = (nlat * 2 - 1) / 3;
            report_wide(
                &format!("width {cells} T{t} (a) rule 4 basin"),
                &wide(nlat, 25.0, cells),
            );
            report_wide(
                &format!("width {cells} T{t} (c) rule 1 basin"),
                &gyre_in(nlat, 25.0, cells, nlat * 2 / 6),
            );
        }
        report(
            &format!("width {cells} T42 (b) rule 1, default g′"),
            &gyre_in(64, 1.0, cells, 64 * 2 / 6),
        );
    }
}

/// Rules 2 and 3.
#[test]
fn mass_is_conserved_and_coasts_are_closed() {
    let (nlat, nlon) = (32, 64);
    let g = GaussianGrid::new(nlat, nlon);
    let mut rng = SplitMix64(7);
    let ocean: Vec<bool> = (0..nlat * nlon).map(|_| rng.symmetric() < 0.5).collect();
    let cg = CGrid::new(&g, A, OMEGA, &ocean);
    let p = LayerParams {
        depth: 400.0,
        reduced_gravity: 0.03,
        friction: stommel_friction(A, OMEGA, nlon, 1.5),
    };
    let mut s = Layer::at_rest(&cg);
    let mut worst = 0.0f64;
    let mut moved = false;
    for _ in 0..2000 {
        let tx: Vec<f64> = (0..nlat * nlon).map(|_| 0.3 * rng.symmetric()).collect();
        let ty: Vec<f64> = (0..nlat * nlon).map(|_| 0.3 * rng.symmetric()).collect();
        s.step(&cg, &p, &tx, &ty, 1200.0);
        let (v, a) = s.volume(&cg);
        // f64::max drops a NaN, so a layer that blew up would pass without this
        assert!(a.is_finite() && v.is_finite());
        if a > 0.0 {
            worst = worst.max(v.abs() / a);
        }
        for j in 0..nlat {
            for i in 0..nlon {
                let q = j * nlon + i;
                if !ocean[q] {
                    assert_eq!(s.eta[q], 0.0);
                }
                if !(ocean[q] && ocean[j * nlon + (i + 1) % nlon]) {
                    assert_eq!(s.u[q], 0.0);
                }
                if j + 1 < nlat && !(ocean[q] && ocean[q + nlon]) {
                    assert_eq!(s.v[q], 0.0);
                }
                moved |= s.u[q] != 0.0;
            }
        }
    }
    assert!(moved && worst > 0.0);
    println!("largest |volume| / Σ|η| area: {worst:.1e}");
    assert!(worst <= 1e-13, "{worst}");
}

/// Space discretisation (not one of the rules): free flow without friction neither gains nor
/// loses energy. The time scheme lets it oscillate, so the bound is loose; an energy source
/// would grow exponentially over 5000 steps.
#[test]
fn free_flow_keeps_its_energy() {
    let (nlat, nlon) = (32, 64);
    let g = GaussianGrid::new(nlat, nlon);
    let cg = CGrid::new(&g, A, OMEGA, &vec![true; nlat * nlon]);
    let p = LayerParams {
        depth: 400.0,
        reduced_gravity: 0.03,
        friction: 0.0,
    };
    let mut s = Layer::at_rest(&cg);
    for (q, e) in s.eta.iter_mut().enumerate() {
        let (la, lo) = (g.lat[q / nlon], (q % nlon) as f64 * TAU / nlon as f64);
        *e = 50.0 * (-(la - 0.5).powi(2) / 0.05 - (lo - 3.0).powi(2) / 0.2).exp();
    }
    let zero = vec![0.0; nlat * nlon];
    let e0 = s.energy(&cg, &p);
    for _ in 0..5000 {
        s.step(&cg, &p, &zero, &zero, 3600.0);
    }
    let e1 = s.energy(&cg, &p);
    println!("energy after 208 days / initial: {:.6}", e1 / e0);
    assert!((e1 / e0 - 1.0).abs() < 0.05);
}

/// `CGrid::gravity_limit` is a true limit (review of PR #24): 2 / ω_max of the discrete gravity
/// operator, found here by power iteration on the layer itself (one step of length 1 s from rest
/// with η gives η̈ = −ω² η for an eigenvector), is never below it, and at most 1 % above it on the
/// all-ocean sphere, where the polar rows decide.
#[test]
fn gravity_limit_bounds_the_discrete_waves() {
    let p = LayerParams {
        depth: 400.0,
        reduced_gravity: 0.03,
        friction: 0.0,
    };
    let (nlat, nlon) = (32, 64);
    let g = GaussianGrid::new(nlat, nlon);
    let zero = vec![0.0; nlat * nlon];
    let mut rng = SplitMix64(11);
    let coasts: Vec<bool> = (0..nlat * nlon).map(|_| rng.symmetric() < 0.6).collect();
    for (ocean, sphere) in [(vec![true; nlat * nlon], true), (coasts, false)] {
        let cg = CGrid::new(&g, A, 0.0, &ocean); // no rotation: gravity alone
        let mut eta: Vec<f64> = (0..nlat * nlon)
            .map(|q| if ocean[q] { rng.symmetric() } else { 0.0 })
            .collect();
        let mut w2 = 0.0;
        for _ in 0..4000 {
            let norm = eta.iter().map(|x| x * x).sum::<f64>().sqrt();
            eta.iter_mut().for_each(|x| *x /= norm);
            let mut s = Layer::at_rest(&cg);
            s.eta.copy_from_slice(&eta);
            s.step(&cg, &p, &zero, &zero, 1.0); // η unchanged, u = −g′ ∇η
            s.step(&cg, &p, &zero, &zero, 1.0); // η −= H ∇·u
            let next: Vec<f64> = eta.iter().zip(&s.eta).map(|(a, b)| a - b).collect();
            w2 = next.iter().map(|x| x * x).sum::<f64>().sqrt();
            eta = next;
        }
        let (exact, limit) = (2.0 / w2.sqrt(), cg.gravity_limit(&p));
        println!("sphere {sphere}: 2/ω_max {exact:.1} s, gravity_limit {limit:.1} s");
        assert!(limit <= exact * (1.0 + 1e-9), "{limit} above {exact}");
        assert!(!sphere || limit > 0.99 * exact);
    }
}

/// The date line and the poles (review of PR #24): turning coasts, stress and start by any number
/// of columns turns the result, bit for bit; and two basins separated by a wall of land each keep
/// their own volume.
#[test]
fn the_layer_knows_no_first_column_and_no_leak() {
    let (nlat, nlon) = (32, 64);
    let g = GaussianGrid::new(nlat, nlon);
    let mut rng = SplitMix64(5);
    // land: two meridional walls at columns 0 and 30, both poles included, and scattered islands
    let ocean: Vec<bool> = (0..nlat * nlon)
        .map(|q| q % nlon != 0 && q % nlon != 30 && rng.symmetric() < 0.8)
        .collect();
    let tx: Vec<f64> = (0..nlat * nlon).map(|_| 0.2 * rng.symmetric()).collect();
    let ty: Vec<f64> = (0..nlat * nlon).map(|_| 0.2 * rng.symmetric()).collect();
    let p = LayerParams {
        depth: 400.0,
        reduced_gravity: 0.03,
        friction: stommel_friction(A, OMEGA, nlon, 1.5),
    };
    let run = |shift: usize| -> (CGrid, Layer) {
        fn turn<T: Copy>(x: &[T], nlon: usize, k: usize) -> Vec<T> {
            (0..x.len())
                .map(|q| x[q / nlon * nlon + (q % nlon + k) % nlon])
                .collect()
        }
        let cg = CGrid::new(&g, A, OMEGA, &turn(&ocean, nlon, shift));
        let mut s = Layer::at_rest(&cg);
        let (x, y) = (turn(&tx, nlon, shift), turn(&ty, nlon, shift));
        for _ in 0..200 {
            s.step(&cg, &p, &x, &y, 14400.0);
        }
        (cg, s)
    };
    let (cg, s) = run(0);
    for k in [1, 17, 63] {
        let (_, t) = run(k);
        for q in 0..nlat * nlon {
            let o = q / nlon * nlon + (q % nlon + k) % nlon;
            assert_eq!(t.eta[q].to_bits(), s.eta[o].to_bits());
            assert_eq!(t.u[q].to_bits(), s.u[o].to_bits());
            if q < (nlat - 1) * nlon {
                assert_eq!(t.v[q].to_bits(), s.v[o].to_bits());
            }
        }
    }
    for basin in [1..30, 31..nlon] {
        let (mut v, mut a) = (0.0, 0.0);
        for q in (0..nlat * nlon).filter(|q| basin.contains(&(q % nlon))) {
            v += s.eta[q] * cg.area[q / nlon];
            a += (s.eta[q] * cg.area[q / nlon]).abs();
        }
        assert!(a > 0.0 && (v / a).abs() < 1e-13, "{v} of {a}");
    }
}
