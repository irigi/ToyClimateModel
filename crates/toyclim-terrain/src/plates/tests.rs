//! Acceptance rows 2, 8, 9, 11 and 12 of SPEC.md P10 (stage G1a) in one suite, with the tolerances of
//! the first G1a suite (`history::tests`, removed 2026-12-17) unchanged. Written before the
//! prototype's first run (2026-12-16) unless marked:
//!
//! - **Row 8**, `rigid_motion`: one plate, 360 steps through a full circle about a tilted pole: ψ and
//!   crust bitwise unchanged, cell centres back to 1e-12. Two plates turning together (the rules
//!   on): nothing made or removed.
//! - **Row 9**, in every multi-plate run at every step: each cell has one owner (by construction) and,
//!   so that this is not empty, the two sides agree about their edge: no gap or overlap between the
//!   plates' ψ wider than half a cell; the owned areas sum to 4π to 1e-12 relative; the crust cells
//!   of all plates sum to 4π within 1 %. `cover_three_plates` is the set-up of the first suite's
//!   `cover_one_owner` (three plates, 400 Myr).
//! - **Row 11**, tolerance unchanged: every new sea-floor cell has the age distance / half-speed within one
//!   longest cell edge over the local half-speed, plus one step; its depth is the law's at its age.
//!   `spreading_ridge_age_and_depth` is the set-up of the first suite's test of that name (ignored
//!   there as not met), with the same cells and the same tolerance. `check_ridges` is the general form: the edge of two plates
//!   with scores linear in x is a great circle that moves with the mean of the two rotations; a cell is
//!   traced back with its own plate until it meets that circle.
//! - *Added after the first run:* `cover_wandering_plates`, ten seeds of eight plates with continents whose
//!   motions change every 50 Myr, the limits of row 9 unchanged (checked every tenth step). It found that
//!   the upper plate must be decided per pair, not per cell.
//! - **Row 12**, `restart_and_threads`: bitwise.
//! - **Row 2** and the sea level (moved from the first suite with the isostasy, 2026-12-17, rules
//!   unchanged): `sea_level_holds_the_ocean_volume`: three plates (level 4): the first moment has
//!   sea level 0 (|s| < 1e-6 m); after each of 50 steps of 2 Myr the basins below sea level hold the
//!   conserved volume to 1e-9 relative. `young_sea_floor_floods_continents`: the same continents with
//!   all sea floor 0 Myr old and 100 Myr old: the sea level is higher and the land fraction lower for
//!   the young sea floor. `land_fraction_at_final_moment` (row 2): three plates, 100 steps; the ocean
//!   volume solved for a target land fraction of 0.1, 0.3 and 0.5 gives that moment's land fraction
//!   (area with elevation > 0) within 0.01 of the target. *Changed 2026-12-17:* that world has sea
//!   floor whose age varies with place; on the first suite's set-up (one age per plate)
//!   `land_fraction_on_plateaus` records that the target 0.5 cannot be reached by any sea level
//!   (question 101).
//! - *Added in the review of 2026-12-17:* no world cell of any checked moment is shown without crust
//!   of its owner (`PlateMoment::filled` = 0), and no continental cell leaves its plate except under
//!   continental crust (`closing_ocean`).

use super::edge::{angle, sub};
use super::*;
use crate::grid::cross;
use std::f64::consts::PI;

pub(super) const Z: V3 = [0.0, 0.0, 1.0];
pub(super) const CAP_N: f64 = 4.0 * PI;

fn ocean(made: f64) -> PlateCrust {
    PlateCrust {
        continental: false,
        thickness: NEW_OCEAN_CRUST_THICKNESS,
        made,
        belt: None,
    }
}

/// Row 9 at the present step; returns the moment, the widest gap and the widest overlap \[edges\].
pub(super) fn check_cover(h: &Plates) -> (PlateMoment, f64, f64) {
    // the crust budget (design section 7), checked wherever the cover is
    assert!(
        h.budget_error().abs() < 1e-9,
        "t {}: crust budget off by {:e}",
        h.time,
        h.budget_error()
    );
    let m = h.moment();
    let e = h.grid.max_edge();
    let (mut gap, mut lap) = (0.0f64, 0.0f64);
    assert_eq!(m.filled, 0, "t {}: cells shown without crust", h.time);
    for w in 0..h.grid.len() {
        assert!(m.owner[w] < h.plates.len());
        assert!(m.age[w].is_finite() && m.age[w] >= 0.0);
        // a gap: no plate reaches the cell; an overlap: a second plate does
        gap = gap.max(m.psi[w] / e);
        lap = lap.max(-m.psi_next[w] / e);
    }
    let owned: f64 = (0..h.plates.len())
        .map(|p| {
            (0..h.grid.len())
                .filter(|&w| m.owner[w] == p)
                .map(|w| h.grid.area[w])
                .sum::<f64>()
        })
        .sum();
    assert!((owned / CAP_N - 1.0).abs() < 1e-12);
    let crust: f64 = h
        .plates
        .iter()
        .flat_map(|p| p.psi.iter().zip(&h.grid.area))
        .filter(|(s, _)| **s < 0.0)
        .map(|(_, a)| a)
        .sum();
    assert!(
        gap <= 0.5 && lap <= 0.5,
        "t {}: gap {gap:.3}, overlap {lap:.3} edges",
        h.time
    );
    assert!(
        (crust / CAP_N - 1.0).abs() < 0.01,
        "t {}: crust cells cover {} of the sphere",
        h.time,
        crust / CAP_N
    );
    (m, gap, lap)
}

/// Run `steps` of `dt` with row 9 at each; prints and returns the last moment.
pub(super) fn run(name: &str, h: &mut Plates, dt: f64, steps: usize) -> PlateMoment {
    assert!(dt <= h.longest_step(), "{name}: step too long");
    let (mut gap, mut lap) = (0.0f64, 0.0f64);
    let mut last = None;
    for _ in 0..steps {
        h.step(dt);
        let (m, g, l) = check_cover(h);
        (gap, lap) = (gap.max(g), lap.max(l));
        last = Some(m);
    }
    eprintln!(
        "{name}: widest gap {gap:.3}, overlap {lap:.3} of an edge; {:?}",
        h.budget
    );
    last.unwrap()
}

/// Row 11 for plates whose scores are `centres[p]`·x. Returns (cells checked, worst error / tolerance).
fn check_ridges(
    name: &str,
    h: &Plates,
    m: &PlateMoment,
    centres: &[V3],
    motion: &[(V3, f64)],
    dt: f64,
) -> (usize, f64) {
    let (t, e) = (h.time, h.grid.max_edge());
    let spin = |p: usize| motion[p].0.map(|c| c * motion[p].1);
    // normal of the edge of p and q at time s, positive on p's side
    let edge = |p: usize, q: usize, s: f64| {
        let (a, b) = (spin(p), spin(q));
        let w = [0, 1, 2].map(|i| 0.5 * (a[i] + b[i]));
        let l = dot(w, w).sqrt();
        let n = normalize(sub(centres[p], centres[q]));
        if l > 0.0 {
            rotate(w.map(|c| c / l), l * s, n)
        } else {
            n
        }
    };
    let (mut checked, mut worst, mut over, mut misplaced) = (0, 0.0f64, 0, 0.0f64);
    for w in 0..h.grid.len() {
        let (x, p) = (h.grid.pos[w], m.owner[w]);
        // the first edge met going back with the plate
        let depth = |a: f64| {
            let y = rotate(motion[p].0, -motion[p].1 * a, x);
            (0..centres.len())
                .filter(|&q| q != p)
                .map(|q| (dot(edge(p, q, t - a), y), q, y))
                .min_by(|a, b| a.0.total_cmp(&b.0))
                .unwrap()
        };
        let fine = 600;
        let Some(i) = (0..=fine).find(|&i| depth(t * i as f64 / fine as f64).0 <= 0.0) else {
            continue; // crust of the first moment
        };
        let a = t * i as f64 / fine as f64;
        let (_, q, y) = depth(a);
        let u = sub(cross(spin(p), y), cross(spin(q), y));
        let half = 0.5 * dot(u, edge(p, q, t - a));
        let tol = e / half + dt;
        // spreading only, where one cell is at most a third of the run, and not at the old margin
        if half <= 0.0 || tol > t / 3.0 || a >= t - e / half {
            continue;
        }
        if i == 0 {
            misplaced = misplaced.max(-depth(0.0).0.asin() / e);
        }
        let err = (m.age[w] - a).abs() / tol;
        worst = worst.max(err);
        over += usize::from(err > 1.0);
        assert_eq!(m.depth[w], depth_age(m.age[w]));
        checked += 1;
    }
    eprintln!(
        "{name}: {checked} ridge cells, worst age error {worst:.3} of the tolerance, {over} over; \
         edge misplaced by at most {misplaced:.3} of an edge"
    );
    assert!(checked > 100, "{name}");
    assert_eq!(over, 0, "{name}: cells over the tolerance");
    assert!(misplaced <= 1.0, "{name}");
    (checked, worst)
}

#[test]
fn rigid_motion() {
    let one = |x: V3| PlateCrust {
        continental: x[0] > 0.3,
        thickness: 7000.0 + 1000.0 * x[1],
        made: -50.0 * (1.0 + x[2]),
        belt: None,
    };
    let pole = normalize([0.3, -0.5, 0.8]);
    let steps = 360;
    let w = 2.0 * PI / steps as f64;
    for np in [1, 2] {
        let motion = vec![(pole, w); np];
        let mut h = Plates::new(
            Icosphere::new(4),
            &motion,
            |p, x| if p == 0 { x[0] } else { -x[0] },
            |_, x| one(x),
            1,
        );
        // row 8 has no event: the decay of belts is one
        h.settings.belt_decay_myr = None;
        let before = h.plates.clone();
        let budget = h.budget.clone();
        for _ in 0..steps {
            h.step(1.0);
        }
        for (a, b) in before.iter().zip(&h.plates) {
            assert_eq!(a.crust, b.crust);
            if np == 1 {
                assert!(a
                    .psi
                    .iter()
                    .zip(&b.psi)
                    .all(|(x, y)| x.to_bits() == y.to_bits()));
            } else {
                let d = a.psi.iter().zip(&b.psi).map(|(x, y)| (x - y).abs());
                let d = d.fold(0.0, f64::max) / h.grid.max_edge();
                eprintln!("row 8, two plates together: edge moved by {d:.2e} of a cell edge");
                assert!(d < 1e-9);
            }
            for &x in &h.grid.pos {
                let y = b.to_world(x);
                assert!((0..3).all(|i| (x[i] - y[i]).abs() < 1e-12));
            }
        }
        assert_eq!(h.budget, budget);
    }
}

#[test]
fn spreading_ridge_age_and_depth() {
    // a: the edge drawn as the line it is; b: from whole cells, as in the original test
    for whole_cells in [false, true] {
        let omega = 0.01;
        let motion = [(Z, omega), (Z, -omega)];
        let score = |p: usize, x: V3| {
            let s = if p == 0 { 1.0 } else { -1.0 };
            if whole_cells {
                if x[1] >= 0.0 {
                    s
                } else {
                    -s
                }
            } else {
                s * x[1]
            }
        };
        let mut h = Plates::new(Icosphere::new(5), &motion, score, |_, _| ocean(-200.0), 1);
        let (dt, steps) = (0.5, 60);
        let m = run("row 11, original", &mut h, dt, steps);
        let t = dt * steps as f64;
        let spacing = h.grid.max_edge();
        let (mut checked, mut worst, mut over) = (0, 0.0f64, 0);
        for k in 0..h.grid.len() {
            let x = h.grid.pos[k];
            let (lat, lon) = (x[2].asin(), x[1].atan2(x[0]));
            if lat.abs() > 50f64.to_radians() || lon.abs() >= omega * t - spacing / lat.cos() {
                continue;
            }
            let tol = spacing / (omega * lat.cos()) + dt;
            let err = (m.age[k] - lon.abs() / omega).abs() / tol;
            worst = worst.max(err);
            over += usize::from(err > 1.0);
            assert_eq!(m.depth[k], depth_age(m.age[k]));
            checked += 1;
        }
        eprintln!(
            "row 11, original set-up (first edge from whole cells: {whole_cells}): {checked} cells, \
             worst {worst:.3} of the tolerance, {over} over"
        );
        assert!(checked > 100);
        assert_eq!(over, 0);
    }
}

#[test]
fn ridges_of_other_shapes() {
    let a = normalize([0.2, 0.9, 0.4]);
    let minus = |v: V3| v.map(|c| -c);
    let tilted = normalize([0.3, -0.5, 0.8]);
    // (name, centres, motion): the ridge lies between the centres
    type Case = (&'static str, Vec<V3>, Vec<(V3, f64)>);
    let cases: [Case; 4] = [
        // the pole is 25° off the ridge's great circle, so the ridge opens obliquely
        (
            "oblique ridge",
            vec![a, minus(a)],
            vec![(Z, 0.01), (Z, -0.01)],
        ),
        // one plate at rest: the ridge itself moves
        (
            "one plate at rest",
            vec![a, minus(a)],
            vec![(Z, 0.0), (Z, -0.02)],
        ),
        // two unrelated poles
        (
            "two poles",
            vec![a, minus(a)],
            vec![(Z, 0.012), (tilted, -0.008)],
        ),
        // three plates leaving a triple junction at `tilted`, closing on the far side
        {
            let e1 = normalize(cross(tilted, Z));
            let e2 = cross(tilted, e1);
            let dir = |i: usize| {
                let f = 2.0 * PI * i as f64 / 3.0 + 0.4;
                [0, 1, 2].map(|c| e1[c] * f.cos() + e2[c] * f.sin())
            };
            (
                "triple junction",
                (0..3).map(dir).collect(),
                (0..3)
                    .map(|i| (normalize(cross(tilted, dir(i))), 0.01))
                    .collect(),
            )
        },
    ];
    for (name, centres, motion) in cases {
        for level in [4, 5] {
            let c = centres.clone();
            let mut h = Plates::new(
                Icosphere::new(level),
                &motion,
                |p, x| dot(c[p], x),
                |p, _| ocean(-200.0 - 10.0 * p as f64),
                2,
            );
            let m = run(name, &mut h, 0.5, 80);
            check_ridges(
                &format!("{name}, level {level}"),
                &h,
                &m,
                &centres,
                &motion,
                0.5,
            );
        }
    }
}

/// Two continents drift together across an ocean that goes under one of them.
#[test]
fn closing_ocean() {
    let deg = PI / 180.0;
    let at = |lon: f64| [(lon * deg).cos(), (lon * deg).sin(), 0.0];
    let (ca, cb) = (at(-50.0), at(50.0));
    let (w, dt, radius) = (0.01, 1.0, 20.0 * deg);
    let mut h = Plates::new(
        Icosphere::new(5),
        &[(Z, w), (Z, -w)],
        |p, x| if p == 0 { -x[1] } else { x[1] },
        |p, x| {
            let c = if p == 0 { ca } else { cb };
            PlateCrust {
                continental: angle(x, c) < radius,
                thickness: 35_000.0,
                made: -100.0 - p as f64,
                belt: None,
            }
        },
        2,
    );
    let volume = |h: &Plates| -> f64 {
        h.plates
            .iter()
            .flat_map(|p| p.psi.iter().zip(&p.crust).zip(&h.grid.area))
            .filter_map(|((s, c), a)| {
                c.filter(|c| c.continental && h.inside(*s))
                    .map(|c| a * c.thickness)
            })
            .sum()
    };
    let v0 = volume(&h);
    // the coasts are 60° apart on the equator and approach at 2 ω: they meet at 52.4 Myr
    let meet = 60.0 * deg / (2.0 * w);
    run("closing ocean, before contact", &mut h, dt, 48);
    assert!(h.time < meet);
    assert_eq!(volume(&h), v0, "continental crust lost before contact");
    assert_eq!(h.budget.collision_volume, 0.0);
    // the two plates overrun a lune of angle 2 ω t on the near side: area 2 (2 ω t)
    let lune = 4.0 * w * h.time;
    let gone = h.budget.subducted_ocean_area / lune;
    let made = h.budget.new_ocean_area / lune;
    eprintln!("closing ocean: consumed {gone:.4}, made {made:.4} of the swept lunes");
    assert!((gone - 1.0).abs() < 0.05 && (made - 1.0).abs() < 0.05);
    run("closing ocean, after contact", &mut h, dt, 30);
    // since PR C (design 5.2) the crust of a collision moves to the upper plate: volume + eroded
    // stays the start's (row 10)
    let b = &h.budget;
    let total = volume(&h) + b.eroded;
    eprintln!(
        "closing ocean: continental volume left {:.4}, moved {:.4}, eroded {:.4}",
        volume(&h) / v0,
        b.collision_volume / v0,
        b.eroded / v0
    );
    assert!(b.collision_volume > 0.0);
    assert!((total / v0 - 1.0).abs() < 1e-9);
    assert_eq!(b.continental_exits_uncut, 0);
    assert_eq!(b.continental_exits_under_ocean, 0);
}

/// The set-up of the first suite's `cover_one_owner`: three plates, different poles, 400 Myr.
pub(super) fn three_plates(level: usize, threads: usize) -> Plates {
    let seeds = [
        normalize([1.0, 0.2, 0.1]),
        normalize([-0.5, 0.8, -0.2]),
        normalize([-0.4, -0.7, 0.5]),
    ];
    Plates::new(
        Icosphere::new(level),
        &[
            (Z, 0.004),
            (normalize([1.0, 1.0, 0.0]), -0.006),
            (normalize([0.2, -1.0, 0.4]), 0.003),
        ],
        |p, x| dot(seeds[p], x),
        |p, x| PlateCrust {
            continental: p == 0 && x[2] > 0.5,
            thickness: if p == 0 && x[2] > 0.5 {
                35000.0
            } else {
                7000.0
            },
            made: -50.0 - 10.0 * p as f64,
            belt: None,
        },
        threads,
    )
}

#[test]
fn cover_three_plates() {
    let mut h = three_plates(4, 2);
    let m = run("row 9, three plates, 400 Myr", &mut h, 2.0, 200);
    let mut a = vec![0.0; 3];
    for (w, &p) in m.owner.iter().enumerate() {
        a[p] += h.grid.area[w] / CAP_N;
    }
    eprintln!("row 9: areas after 400 Myr {a:?}");
}

#[test]
fn restart_and_threads() {
    let json = |h: &Plates| serde_json::to_string(&h.save()).unwrap();
    let mut a = three_plates(4, 1);
    let mut b = three_plates(4, 1);
    let mut d = three_plates(4, 8);
    for _ in 0..100 {
        a.step(2.0);
        d.step(2.0);
    }
    for _ in 0..50 {
        b.step(2.0);
    }
    let mut c = Plates::load(serde_json::from_str(&json(&b)).unwrap(), 1);
    for _ in 0..50 {
        c.step(2.0);
    }
    assert!(json(&a) == json(&c), "restart differs");
    assert!(json(&a) == json(&d), "threads differ");
    // as text, because continents have depth NaN
    assert!(format!("{:?}", a.moment()) == format!("{:?}", d.moment()));
}

/// Eight plates with five continents; poles and speeds are drawn anew every 50 Myr.
pub(super) fn wandering_plates(
    seed: u64,
    level: usize,
    threads: usize,
    myr: f64,
    dt: f64,
) -> Plates {
    let mut rng = crate::grid::Rng::new(seed);
    let centres: Vec<V3> = (0..8).map(|_| rng.unit_vector()).collect();
    let land: Vec<V3> = (0..5).map(|_| rng.unit_vector()).collect();
    let mut h = Plates::new(
        Icosphere::new(level),
        &[(Z, 0.0); 8],
        |p, x| dot(centres[p], x),
        |_, x| PlateCrust {
            continental: land.iter().any(|&c| angle(x, c) < 0.45),
            thickness: 35_000.0,
            made: -50.0,
            belt: None,
        },
        threads,
    );
    let (steps, every) = ((myr / dt) as usize, (50.0 / dt) as usize);
    let (mut gap, mut lap, mut oldest) = (0.0f64, 0.0f64, 0.0f64);
    for s in 0..steps {
        if s % every == 0 {
            for p in 0..8 {
                let pole = rng.unit_vector();
                h.set_motion(p, pole, 0.002 + 0.010 * rng.uniform());
            }
        }
        h.step(dt);
        if s % 10 == 9 || s + 1 == steps {
            let (m, g, l) = check_cover(&h);
            (gap, lap) = (gap.max(g), lap.max(l));
            oldest = (0..m.age.len())
                .filter(|&w| !m.continental[w])
                .map(|w| m.age[w])
                .fold(0.0, f64::max);
        }
    }
    let alive = h
        .plates
        .iter()
        .filter(|p| p.psi.iter().any(|&s| h.inside(s)));
    eprintln!(
        "wandering plates, seed {seed}, level {level}, {myr} Myr: widest gap {gap:.3}, overlap {lap:.3} of an edge; \
         {} of 8 plates left, oldest sea floor {oldest:.0} Myr; {:?}",
        alive.count(),
        h.budget
    );
    h
}

#[test]
fn cover_wandering_plates() {
    for seed in 11..21 {
        wandering_plates(seed, 4, 2, 400.0, 2.0);
    }
}

/// Record, not a criterion: cost of a step and a long history at a finer grid.
#[test]
#[ignore = "record of cost, minutes"]
fn record_cost() {
    for (level, dt, myr) in [(5, 1.0, 1000.0), (7, 0.25, 10.0)] {
        let t = std::time::Instant::now();
        let h = wandering_plates(11, level, 2, myr, dt);
        let s = t.elapsed().as_secs_f64() / (myr / dt);
        eprintln!(
            "level {level}, {} cells, 2 threads: {s:.4} s per step with a check every 10",
            h.grid.len()
        );
    }
}

fn land_fraction(h: &Plates, m: &PlateMoment) -> f64 {
    m.elevation
        .iter()
        .zip(&h.grid.area)
        .filter(|(e, _)| **e > 0.0)
        .map(|(_, a)| a)
        .sum::<f64>()
        / CAP_N
}

/// Water held below sea level \[sr·m\].
fn held(h: &Plates, m: &PlateMoment) -> f64 {
    m.elevation
        .iter()
        .zip(&h.grid.area)
        .map(|(e, a)| a * (-e).max(0.0))
        .sum()
}

#[test]
fn sea_level_holds_the_ocean_volume() {
    let mut h = three_plates(4, 1);
    let m = h.moment();
    assert!(m.sea_level.abs() < 1e-6, "{}", m.sea_level);
    let v = h.ocean_volume;
    assert!(v > 0.0);
    for _ in 0..50 {
        h.step(2.0);
        let m = h.moment();
        assert!(
            ((held(&h, &m) - v) / v).abs() < 1e-9,
            "{} vs {v}",
            held(&h, &m)
        );
    }
    let m = h.moment();
    eprintln!(
        "sea level after 100 Myr: {:.1} m, land {:.3}",
        m.sea_level,
        land_fraction(&h, &m)
    );
}

#[test]
fn young_sea_floor_floods_continents() {
    let mut levels = Vec::new();
    for age in [0.0, 100.0] {
        let mut h = three_plates(4, 1);
        let v = h.ocean_volume;
        for pl in &mut h.plates {
            for c in pl.crust.iter_mut().flatten() {
                if !c.continental {
                    c.made = h.time - age;
                }
            }
        }
        h.ocean_volume = v;
        let m = h.moment();
        levels.push((m.sea_level, land_fraction(&h, &m)));
    }
    eprintln!("young / old sea floor: (sea level, land) {levels:?}");
    assert!(levels[0].0 > levels[1].0 && levels[0].1 < levels[1].1);
}

/// Row 2 on the three plates with sea floor whose age varies with place (40 Myr across each plate)
/// and continents 35–45 km thick. *Changed 2026-12-17, the tolerance unchanged:* in the set-up of the
/// first suite all sea floor of one plate has one age, so its depth is one value over a quarter of
/// the sphere, and a sea level floods all of it or none: land 0.2996 or 0.5563 for the target 0.5
/// (measured), whatever the method.
#[test]
fn land_fraction_at_final_moment() {
    let seeds = [
        normalize([1.0, 0.2, 0.1]),
        normalize([-0.5, 0.8, -0.2]),
        normalize([-0.4, -0.7, 0.5]),
    ];
    let mut h = Plates::new(
        Icosphere::new(4),
        &[
            (Z, 0.004),
            (normalize([1.0, 1.0, 0.0]), -0.006),
            (normalize([0.2, -1.0, 0.4]), 0.003),
        ],
        |p, x| dot(seeds[p], x),
        |p, x| {
            let land = p == 0 && x[2] > 0.5;
            PlateCrust {
                continental: land,
                thickness: if land {
                    35_000.0 + 20_000.0 * (x[2] - 0.5)
                } else {
                    7000.0
                },
                made: -50.0 - 10.0 * p as f64 - 20.0 * (1.0 + x[0]),
                belt: None,
            }
        },
        1,
    );
    for _ in 0..100 {
        h.step(2.0);
    }
    for target in [0.1, 0.3, 0.5] {
        let (v, reached) = h.ocean_volume_for_land_fraction(target);
        h.ocean_volume = v;
        let f = land_fraction(&h, &h.moment());
        eprintln!("row 2: target {target}, land {f:.4}");
        assert!(
            (f - reached).abs() < 1e-12,
            "{f} against the solver's {reached}"
        );
        assert!((f - target).abs() <= 0.01, "{target}: {f}");
    }
}

/// Row 2 on the set-up of the first suite, where each plate's old sea floor has one age: one
/// plateau of equal depth covers a quarter of the sphere, and a sea level floods all of it or none.
/// The owner's rule (question 101): the solver gives the reachable land fraction nearest to the
/// target and reports it; for the target 0.5 that is 0.5563, outside row 2's 0.01, which a
/// generated world must therefore not have (its ages and thicknesses vary with place).
#[test]
fn land_fraction_on_plateaus() {
    let mut h = three_plates(4, 1);
    for _ in 0..100 {
        h.step(2.0);
    }
    // every land fraction a sea level can give: the area above each distinct height
    let z = h.moment().elevation;
    let mut v: Vec<(f64, f64)> = z.iter().zip(&h.grid.area).map(|(a, b)| (*a, *b)).collect();
    v.sort_by(|a, b| b.0.total_cmp(&a.0));
    let mut reachable = vec![0.0];
    let mut acc = 0.0;
    for (i, &(z, a)) in v.iter().enumerate() {
        acc += a;
        if v.get(i + 1).is_none_or(|n| n.0 != z) {
            reachable.push(acc / CAP_N);
        }
    }
    for target in [0.1, 0.3, 0.5] {
        let (v, reached) = h.ocean_volume_for_land_fraction(target);
        h.ocean_volume = v;
        let f = land_fraction(&h, &h.moment());
        let below = reachable
            .iter()
            .copied()
            .filter(|&r| r <= target)
            .fold(0.0, f64::max);
        let above = reachable
            .iter()
            .copied()
            .filter(|&r| r > target)
            .fold(1.0, f64::min);
        let nearest = if target - below <= above - target {
            below
        } else {
            above
        };
        eprintln!(
            "row 2 on plateaus: target {target}, land {f:.4}; reachable around it {below:.4} and {above:.4}"
        );
        assert!(
            (f - nearest).abs() < 1e-9,
            "{target}: {f} against {nearest}"
        );
        assert!((reached - f).abs() < 1e-12);
    }
}
