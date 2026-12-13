//! P6b: column and unit tests of the wind-driven ocean before any 3-D run (question 32, step 5;
//! `docs/p6b-coupling.md`, "Tests before any 3-D run").
//!
//! PASS RULES (stated 2026-12-12, before the first run):
//! 1. Heat: after N steps with a surface flux, |ΔQ − Σ flux| per sea area and elapsed time is
//!    below 1e-6 W m⁻² (the 3-D rule is 1e-3); volume anomaly below 1e-12 of the layer volume.
//! 2. Uniform temperature stays uniform to 1e-10 K; every temperature stays inside the initial
//!    range to 1e-9 K, with no surface flux.
//! 3. W closes the mixed layer (its sum over the sea is 0 to round-off) and q_s, U are exactly 0
//!    on closed faces.
//! 4. An isthmus narrower than a cell closes a face and a strait opens it by its share.
//! 5. Rules 1–2 hold for 4 Ω, a 10-day synchronous rotator, Ω = 0, half Earth's radius and T85,
//!    and with the thin-layer limiter active.
//! 6. No sea and no land both run.

use toyclim_core::grid::GaussianGrid;
use toyclim_core::surface::geography::sea_openings;
use toyclim_core::surface::ocean_heat::{Params, WindOcean};
use toyclim_core::surface::ocean_wind::{friction, CGrid, Layer, LayerParams};
use toyclim_core::util::SplitMix64;

const A: f64 = 6.37122e6;
const OMEGA: f64 = 7.292e-5;
const RHO_C: f64 = 4.0e6;

#[derive(Clone, Copy)]
struct World {
    nlat: usize,
    radius: f64,
    omega: f64,
    dt: f64,
    steps: usize,
    /// Stress amplitude \[N m⁻²\] and surface flux amplitude \[W m⁻²\].
    stress: f64,
    flux: f64,
    /// Share of land cells (0 = all sea, 1 = none).
    land: f64,
    /// Stommel width in grid cells (the friction; question 34 scans it).
    cells: f64,
    /// With a positive value: friction = "munk" with c = 1 and this floor \[s⁻¹\] instead of the
    /// Stommel friction (question 37, rule M7 of `tests/ocean_munk.rs`).
    munk_floor: f64,
}

const EARTH: World = World {
    nlat: 32,
    radius: A,
    omega: OMEGA,
    dt: 1200.0,
    steps: 2000,
    stress: 0.2,
    flux: 0.0,
    land: 0.3,
    cells: 1.5,
    munk_floor: 0.0,
};

struct Run {
    ocean: WindOcean,
    ts: Vec<f64>,
    /// Heat error per sea area and time \[W m⁻²\], relative volume error, range excess \[K\].
    heat: f64,
    volume: f64,
    excess: f64,
    range: (f64, f64),
}

/// Random partial coasts, winds of large scale with noise that change every 200 steps, and (for
/// `uniform`) one temperature everywhere.
fn run(w: World, uniform: bool) -> Run {
    let (nlat, nlon) = (w.nlat, 2 * w.nlat);
    let n = nlat * nlon;
    let g = GaussianGrid::new(nlat, nlon);
    let mut rng = SplitMix64(11);
    let mut u01 = move || 0.5 * (rng.symmetric() + 1.0);
    let frac: Vec<f64> = (0..n)
        .map(|_| {
            if u01() < w.land {
                0.0
            } else if w.land > 0.0 && u01() < 0.4 {
                0.05 + 0.95 * u01()
            } else {
                1.0
            }
        })
        .collect();
    let mut share = |k: usize| -> Vec<f64> {
        (0..k)
            .map(|_| {
                if w.land > 0.0 && u01() < 0.3 {
                    u01()
                } else {
                    1.0
                }
            })
            .collect()
    };
    let (wu, wv) = (share(n), share(n - nlon));
    let mut grid = CGrid::partial(&g, w.radius, w.omega, &frac, &wu, &wv);
    if w.munk_floor > 0.0 {
        grid = grid.with_munk(&g, w.radius, w.omega, 1.0);
    }
    let params = Params {
        layer: LayerParams {
            depth: 400.0,
            reduced_gravity: 0.03,
            friction: if w.munk_floor > 0.0 {
                w.munk_floor
            } else {
                friction(w.radius, w.omega, nlon, w.cells, 1e-6)
            },
        },
        mixed_depth: 50.0,
        diffusivity: 3125.0,
        kappa: 1e-5,
        epsilon: 1e-5,
    };
    let mut ts: Vec<f64> = (0..n)
        .map(|q| {
            if uniform {
                290.0
            } else {
                271.35 + 28.0 * g.lat[q / nlon].cos().powi(2) + 2.0 * u01()
            }
        })
        .collect();
    let td: Vec<f64> = ts
        .iter()
        .map(|t| {
            if uniform {
                *t
            } else {
                271.35 + 0.6 * (t - 271.35) + u01()
            }
        })
        .collect();
    let sea = |q: &usize| frac[*q] > 0.0;
    let (lo, hi) = (0..n)
        .filter(sea)
        .flat_map(|q| [ts[q], td[q]])
        .fold((f64::INFINITY, f64::NEG_INFINITY), |(a, b), t| {
            (a.min(t), b.max(t))
        });
    let mut o = WindOcean::new(grid, params, td);
    let area: f64 = (0..n).map(|q| o.grid.sea_area(q)).sum();
    let c = RHO_C * 50.0;
    // relative to 280 K, so that round-off of the sum stays small
    let heat = |o: &WindOcean, ts: &[f64]| -> f64 {
        (0..n)
            .map(|q| {
                o.grid.sea_area(q)
                    * (c * (ts[q] - 280.0) + RHO_C * o.deep_thickness(q) * (o.t_deep[q] - 280.0))
            })
            .sum()
    };
    let (h0, mut input, mut excess) = (heat(&o, &ts), 0.0, 0.0f64);
    let (mut tx, mut ty) = (vec![0.0; n], vec![0.0; n]);
    let (mut fl, mut di) = (vec![0.0; n], vec![0.0; n]);
    for k in 0..w.steps {
        if k % 200 == 0 {
            let phase = std::f64::consts::TAU * u01();
            for q in 0..n {
                let (lat, lon) = (g.lat[q / nlon], g.lon[q % nlon]);
                tx[q] =
                    w.stress * (-(3.0 * lat).cos() + 0.5 * (2.0 * lon + phase).sin() + u01() - 0.5);
                ty[q] = w.stress * (0.5 * (lon + phase).cos() + u01() - 0.5);
            }
        }
        o.advance(&ts, (&tx, &ty), w.dt, &mut fl, &mut di);
        assert_eq!(o.failure(), None);
        for q in (0..n).filter(sea) {
            let f = w.flux * ((q * 7 + k / 50) as f64).sin();
            ts[q] += w.dt * (fl[q] + di[q] + f) / c;
            input += w.dt * f * o.grid.sea_area(q);
            if w.flux == 0.0 {
                for t in [ts[q], o.t_deep[q]] {
                    excess = excess.max(lo - t).max(t - hi);
                }
            }
            assert!(ts[q].is_finite() && o.deep_thickness(q) > 49.999_999);
        }
    }
    let scale = (area * w.dt * w.steps as f64).max(1e-300);
    Run {
        heat: (heat(&o, &ts) - h0 - input).abs() / scale,
        volume: o.layer.volume(&o.grid).0.abs() / (400.0 * area).max(1e-300),
        excess,
        range: (lo, hi),
        ocean: o,
        ts,
    }
}

fn check(name: &str, w: World) -> Run {
    let r = run(w, false);
    let h = &r.ocean.health;
    println!(
        "{name}: heat {:.1e} W/m2, volume {:.1e}, range excess {:.1e} K, exchange {:.2}/step, \
         sub-steps heat {} layer {}, |eta| {:.0} m, limited {}",
        r.heat,
        r.volume,
        r.excess,
        h.max_exchange,
        h.max_heat_substeps,
        h.max_layer_substeps,
        h.max_eta,
        h.max_limited_cells
    );
    assert!(r.heat < 1e-6, "{name}: heat {:e} W/m2", r.heat);
    assert!(r.volume < 1e-12, "{name}: volume {:e}", r.volume);
    assert!(
        r.excess < 1e-9,
        "{name}: {:e} K outside {:?}",
        r.excess,
        r.range
    );
    r
}

#[test]
fn heat_changes_only_by_the_surface_flux() {
    let r = check("no flux", EARTH);
    // the run is not trivial: the flow moved heat
    assert!(r.ocean.layer.u.iter().any(|u| u.abs() > 0.01));
    check(
        "flux 200 W/m2",
        World {
            flux: 200.0,
            ..EARTH
        },
    );
}

#[test]
fn uniform_temperature_stays_uniform() {
    let r = run(EARTH, true);
    for q in (0..r.ts.len()).filter(|&q| r.ocean.grid.ocean[q] > 0.0) {
        assert!((r.ts[q] - 290.0).abs() < 1e-10, "{}", r.ts[q] - 290.0);
        assert!((r.ocean.t_deep[q] - 290.0).abs() < 1e-10);
    }
}

#[test]
fn closed_faces_carry_nothing_and_upwelling_closes_the_mixed_layer() {
    let o = run(
        World {
            steps: 300,
            ..EARTH
        },
        false,
    )
    .ocean;
    let g = &o.grid;
    let mut closed = 0;
    for q in 0..g.ocean.len() {
        if g.open_u[q] == 0.0 {
            closed += 1;
            assert_eq!((o.total.0[q], o.mixed.0[q]), (0.0, 0.0));
        }
        if q < g.open_v.len() && g.open_v[q] == 0.0 {
            closed += 1;
            assert_eq!((o.total.1[q], o.mixed.1[q]), (0.0, 0.0));
        }
        if g.ocean[q] == 0.0 {
            assert_eq!(o.upwelling[q], 0.0);
        }
    }
    assert!(closed > 100);
    let (s, m) = o
        .upwelling
        .iter()
        .fold((0.0, 0.0), |(s, m), w| (s + w, m + w.abs()));
    assert!(m > 0.0 && f64::abs(s) < 1e-12 * m, "{s:e} of {m:e}");
}

#[test]
fn other_planets_and_grids() {
    planets(1.5);
}

/// Question 34, step 2 (d): rule 5 with each width of the scan.
#[test]
#[ignore]
fn other_planets_and_grids_width_scan() {
    for cells in [1.0, 0.75, 0.5] {
        println!("width {cells} cells");
        planets(cells);
    }
}

/// Question 37, rule M7 (ii) of `tests/ocean_munk.rs`: rule 5 with friction = "munk", c = 1,
/// for each floor candidate. A record: prints pass or the failure of each.
#[test]
#[ignore]
fn other_planets_and_grids_munk_floor_scan() {
    for floor in [1e-9, 1e-8, 1e-7, 1e-6] {
        println!("munk floor {floor:e}");
        let r = std::panic::catch_unwind(|| {
            planets_of(World {
                munk_floor: floor,
                ..EARTH
            })
        });
        println!(
            "munk floor {floor:e}: {}",
            if r.is_ok() { "PASS" } else { "FAIL" }
        );
    }
}

fn planets(cells: f64) {
    planets_of(World { cells, ..EARTH });
}

fn planets_of(base: World) {
    let cells = base.cells;
    let short = World { steps: 600, ..base };
    check(
        "4 Omega",
        World {
            omega: 4.0 * OMEGA,
            ..short
        },
    );
    check(
        "synchronous, 10 days",
        World {
            omega: 0.1 * OMEGA,
            ..short
        },
    );
    check(
        "retrograde",
        World {
            omega: -OMEGA,
            ..short
        },
    );
    check(
        "no rotation",
        World {
            omega: 0.0,
            ..short
        },
    );
    check(
        "half radius",
        World {
            radius: 0.5 * A,
            ..short
        },
    );
    check(
        "half radius, 4 Omega",
        World {
            radius: 0.5 * A,
            omega: 4.0 * OMEGA,
            ..short
        },
    );
    check(
        "T85",
        World {
            nlat: 128,
            dt: 600.0,
            steps: 150,
            cells,
            ..base
        },
    );
    check(
        "T85, half radius",
        World {
            nlat: 128,
            dt: 600.0,
            radius: 0.5 * A,
            steps: 100,
            cells,
            ..base
        },
    );
}

/// Strong steady-ish winds on a slow rotator empty the thin side of the basins: the limiter acts,
/// and conservation and bounds hold all the same.
#[test]
fn thin_layer_limiter() {
    let r = check(
        "limiter",
        World {
            omega: 0.02 * OMEGA,
            stress: 3.0,
            steps: 3000,
            ..EARTH
        },
    );
    assert!(
        r.ocean.health.max_limited_cells > 0,
        "the limiter never acted"
    );
}

#[test]
fn all_sea_and_no_sea() {
    check(
        "all sea",
        World {
            land: 0.0,
            steps: 600,
            ..EARTH
        },
    );
    let r = run(
        World {
            land: 2.0,
            steps: 5,
            ..EARTH
        },
        false,
    );
    assert!(r.ocean.layer.eta.iter().all(|&e| e == 0.0));
}

/// Where the deep water is warmer, both boxes take the volume mean.
#[test]
fn convective_adjustment() {
    let g = GaussianGrid::new(32, 64);
    let n = 32 * 64;
    let grid = CGrid::partial(
        &g,
        A,
        OMEGA,
        &vec![1.0; n],
        &vec![0.0; n],
        &vec![0.0; n - 64],
    );
    let params = Params {
        layer: LayerParams {
            depth: 400.0,
            reduced_gravity: 0.03,
            friction: 1e-5,
        },
        mixed_depth: 50.0,
        diffusivity: 0.0,
        kappa: 0.0,
        epsilon: 1e-5,
    };
    let mut o = WindOcean::new(grid, params, vec![282.0; n]);
    let (mut f, mut d) = (vec![0.0; n], vec![0.0; n]);
    let z = vec![0.0; n];
    o.advance(&vec![274.0; n], (&z, &z), 1200.0, &mut f, &mut d);
    let ts = 274.0 + f[100] * 1200.0 / (RHO_C * 50.0);
    assert!((ts - 281.0).abs() < 1e-9 && (o.t_deep[100] - 281.0).abs() < 1e-9);
}

/// A continued run equals the uninterrupted one bit by bit.
#[test]
fn state_round_trip() {
    let mut a = run(
        World {
            steps: 201,
            ..EARTH
        },
        false,
    );
    let mut b = WindOcean::new(a.ocean.grid.clone(), a.ocean.params, vec![0.0; a.ts.len()]);
    let saved = a.ocean.state();
    b.load_state(|name, out| {
        let x = saved.iter().find(|(n, _)| *n == name).ok_or("missing")?;
        out.copy_from_slice(&x.1);
        Ok(())
    })
    .unwrap();
    let n = a.ts.len();
    let (tx, ty) = (vec![0.1; n], vec![-0.05; n]);
    for _ in 0..5 {
        let (mut f, mut d) = (vec![0.0; n], vec![0.0; n]);
        let (mut f2, mut d2) = (vec![0.0; n], vec![0.0; n]);
        a.ocean.advance(&a.ts, (&tx, &ty), 1200.0, &mut f, &mut d);
        b.advance(&a.ts, (&tx, &ty), 1200.0, &mut f2, &mut d2);
        assert!(f == f2 && d == d2 && a.ocean.t_deep == b.t_deep);
        assert!(a.ocean.layer.eta == b.layer.eta && a.ocean.layer.u == b.layer.u);
    }
}

/// A map of 24 × 24 pixels per cell: a wall one pixel wide closes the face it crosses, a gap of
/// a quarter of the cell opens it by a quarter, and two seas in one cell are not joined.
#[test]
fn isthmus_and_strait() {
    let (nlat, nlon) = (32usize, 64usize);
    let g = GaussianGrid::new(nlat, nlon);
    let (nh, mh) = (24 * nlat, 24 * nlon);
    let all_sea = vec![-100.0f32; nh * mh];
    let o = sea_openings(&g, &all_sea, nh, mh);
    assert!(o.east.iter().chain(&o.south).all(|&x| x == 1.0));
    // a meridional wall at pixel column 24 × 10 (the middle of cell column 10)
    let wall = 24 * 10;
    let mut h = all_sea.clone();
    for r in 0..nh {
        h[r * mh + wall] = 50.0;
    }
    let o = sea_openings(&g, &h, nh, mh);
    let q = |j: usize, i: usize| j * nlon + i;
    for j in 0..nlat {
        // the cell holds sea on both sides; only its larger part is joined to a neighbour
        let (w, e) = (o.east[q(j, 9)], o.east[q(j, 10)]);
        assert!((w == 0.0) != (e == 0.0), "row {j}: {w} {e}");
        assert_eq!(o.east[q(j, 5)], 1.0);
    }
    // land between cells 20 and 21 except for a strait of about a quarter of the rows of row 16
    let mut h = all_sea;
    let edge = 24 * 20 + 12;
    let rows: Vec<usize> = (0..nh)
        .filter(|&r| {
            let mu = (std::f64::consts::PI * (0.5 - (r as f64 + 0.5) / nh as f64)).sin();
            let e = g.mu_edges();
            mu < e[16] && mu > e[17]
        })
        .collect();
    let gap = rows.len() / 4;
    for r in 0..nh {
        if !rows[..gap].contains(&r) {
            h[r * mh + edge] = 10.0;
        }
    }
    let o = sea_openings(&g, &h, nh, mh);
    let want = gap as f64 / rows.len() as f64;
    assert!(
        (o.east[q(16, 20)] - want).abs() < 1e-12,
        "{}",
        o.east[q(16, 20)]
    );
    assert_eq!(o.east[q(15, 20)], 0.0);
}

fn default_params(friction: f64) -> Params {
    Params {
        layer: LayerParams {
            depth: 400.0,
            reduced_gravity: 0.03,
            friction,
        },
        mixed_depth: 50.0,
        diffusivity: 0.0,
        kappa: 0.0,
        epsilon: 1e-5,
    }
}

/// Signs (review of step 5). Trade-like easterlies: the mixed layer diverges from the equator
/// and cold water rises there; under northern mid-latitude westerlies it drifts south.
/// Retrograde rotation turns the drift round.
#[test]
fn ekman_flow_has_the_right_sign() {
    let g = GaussianGrid::new(32, 64);
    let n = 32 * 64;
    for (omega, sign) in [(OMEGA, 1.0), (-OMEGA, -1.0)] {
        let grid = CGrid::partial(
            &g,
            A,
            omega,
            &vec![1.0; n],
            &vec![1.0; n],
            &vec![1.0; n - 64],
        );
        let mut o = WindOcean::new(grid, default_params(1e-5), vec![280.0; n]);
        let tx: Vec<f64> = (0..n).map(|q| -0.1 * (3.0 * g.lat[q / 64]).cos()).collect();
        let (mut f, mut d) = (vec![0.0; n], vec![0.0; n]);
        o.advance(
            &vec![290.0; n],
            (&tx, &vec![0.0; n]),
            1200.0,
            &mut f,
            &mut d,
        );
        let row = |deg: f64| {
            (0..32)
                .min_by(|&a, &b| {
                    let e = |j: usize| (g.lat[j].to_degrees() - deg).abs();
                    e(a).total_cmp(&e(b))
                })
                .unwrap()
                * 64
        };
        let v = |deg: f64| sign * o.velocity(&o.mixed, 50.0, row(deg)).1;
        assert!(v(15.0) > 0.0 && v(-15.0) < 0.0 && v(45.0) < 0.0 && v(-45.0) > 0.0);
        // size at 45 deg: (H_d/H) tau / (rho f H_s)
        let want = 0.875 * 0.1 * (3.0 * g.lat[row(45.0) / 64]).cos().abs()
            / (1000.0 * 2.0 * OMEGA * g.lat[row(45.0) / 64].sin() * 50.0);
        assert!(
            (v(45.0).abs() / want - 1.0).abs() < 0.1,
            "{} {want}",
            v(45.0)
        );
        let eq = row(0.0);
        println!(
            "omega {omega:e}: W at the equator {:.2e} m/s, heating {:.2e} W/m2",
            o.upwelling[eq] / o.grid.sea_area(eq),
            f[eq]
        );
        assert!(sign * o.upwelling[eq] > 0.0);
        // rising water is 10 K colder than the uniform mixed layer; sinking water takes the mixed
        // layer's own temperature and changes nothing
        let want = -RHO_C * (o.upwelling[eq] / o.grid.sea_area(eq)).max(0.0) * 10.0;
        assert!(
            (f[eq] - want).abs() < 1e-3 * want.abs() + 1e-6,
            "{} {want}",
            f[eq]
        );
    }
}

/// Streamfunction and velocity: a clockwise northern gyre is positive, its western boundary
/// current flows north on the western side, and under the same winds the southern gyre mirrors it.
#[test]
fn gyres_have_the_right_sense() {
    let (nlat, nlon) = (32usize, 64usize);
    let n = nlat * nlon;
    let g = GaussianGrid::new(nlat, nlon);
    // one basin, 15 cells wide, 60S-60N
    let sea: Vec<f64> = (0..n)
        .map(|q| {
            f64::from(g.lat[q / nlon].to_degrees().abs() < 60.0 && (10..25).contains(&(q % nlon)))
        })
        .collect();
    let grid = CGrid::partial(&g, A, OMEGA, &sea, &vec![1.0; n], &vec![1.0; n - nlon]);
    let mut p = default_params(friction(A, OMEGA, nlon, 1.5, 1e-6));
    p.layer.reduced_gravity = 0.3; // faster spin-up, same steady state
    let mut o = WindOcean::new(grid, p, vec![280.0; n]);
    let tx: Vec<f64> = (0..n)
        .map(|q| -0.1 * (3.0 * g.lat[q / nlon]).cos())
        .collect();
    let (mut f, mut d) = (vec![0.0; n], vec![0.0; n]);
    for _ in 0..2000 {
        o.advance(
            &vec![290.0; n],
            (&tx, &vec![0.0; n]),
            21600.0,
            &mut f,
            &mut d,
        );
    }
    let psi = o.streamfunction();
    let at = |deg: f64, i: usize| {
        (0..nlat)
            .min_by(|&a, &b| {
                let e = |j: usize| (g.lat[j].to_degrees() - deg).abs();
                e(a).total_cmp(&e(b))
            })
            .unwrap()
            * nlon
            + i
    };
    println!(
        "psi at 30N {:.1} Sv, 30S {:.1} Sv",
        psi[at(30.0, 13)],
        psi[at(-30.0, 13)]
    );
    assert!(psi[at(30.0, 13)] > 3.0 && psi[at(-30.0, 13)] < -3.0);
    let v = |deg: f64, i: usize| o.velocity(&o.total, 400.0, at(deg, i)).1;
    assert!(v(30.0, 10) > 0.0 && v(30.0, 20) < 0.0 && v(-30.0, 10) < 0.0 && v(-30.0, 20) > 0.0);
    assert!(v(30.0, 10) > 2.0 * v(30.0, 20).abs());
}

/// Partial cells and faces keep the energy of the free, frictionless flow (the weights enter the
/// pressure gradient, the divergence and the Coriolis terms as adjoint pairs).
#[test]
fn partial_cells_keep_the_energy() {
    let (nlat, nlon) = (32usize, 64usize);
    let n = nlat * nlon;
    let g = GaussianGrid::new(nlat, nlon);
    let mut rng = SplitMix64(5);
    let mut w = |k: usize| -> Vec<f64> {
        (0..k)
            .map(|_| (0.75 + 0.75 * rng.symmetric()).clamp(0.0, 1.0))
            .collect()
    };
    let grid = CGrid::partial(&g, A, OMEGA, &w(n), &w(n), &w(n - nlon));
    let p = default_params(0.0).layer;
    let mut l = Layer::at_rest(&grid);
    let z = vec![0.0; n];
    let tx = w(n);
    l.step(&grid, &p, &tx, &z, 86400.0);
    let e0 = l.energy(&grid, &p);
    let (mut lo, mut hi) = (e0, e0);
    for _ in 0..400 {
        l.step(&grid, &p, &z, &z, 6.0 * 3600.0);
        let e = l.energy(&grid, &p);
        (lo, hi) = (lo.min(e), hi.max(e));
    }
    println!(
        "free flow, 100 days: energy {:.4} to {:.4} of the start",
        lo / e0,
        hi / e0
    );
    assert!(lo > 0.9 * e0 && hi < 1.1 * e0, "{} {}", lo / e0, hi / e0);
}
