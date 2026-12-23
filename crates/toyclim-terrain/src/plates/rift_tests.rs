//! Rifting (design 5.6) and plate motions (5.8), PR E2. Written before the code was run
//! (2026-12-17). Every run checks row 9 and the crust budget at every step (`tests::run`).
//!
//! - `cut_keeps_every_cell` (5.6 a): one plate with a continent is cut by 5.6's rule: every crust
//!   cell before is in exactly one half after, unchanged; the continental volume, summed cell by
//!   cell, is bitwise the same; 40 Myr of opening keep row 9.
//! - `new_ridge_age_20_myr` (5.6 b): the same cut without wander, opening at 0.02 rad/Myr: 20 Myr
//!   later every new sea-floor cell has the age at which, traced back with its own plate, it
//!   crossed the path, within one longest cell edge over the local half-speed plus one step (the
//!   tolerance of row 11), and the depth of the depth–age law.
//! - `suture_split_follows_it_exactly` (5.6 c): the two discs of `two_discs_collide` (the second
//!   of radius 30°) are joined;
//!   200 Myr later the plate splits along the suture: the leaving plate has exactly the pieces of
//!   the joined plate, no ψ and no crust changes, and 40 Myr of opening keep row 9.
//! - `net_rotation_removed` (5.8 a): drawn motions on a generated start: after the correction the
//!   net rotation is below 1e-12 rad/Myr and the relative motions are unchanged.
//! - *Question 105 (owner's fix, 2026-12-17):* `stuck_cell_is_repaired`: on two converging ocean
//!   plates, one cell of the lower plate beside its edge is set to the cap of ψ: the rule reaches
//!   it, after one step it is within half a cell edge of the line (the renewal's clamp alone gives
//!   one edge: found in review), and 30 steps keep row 9. Without the fix the cell kept
//!   the cap and the plates overlapped there.
//! - *Review of PR E2:* `cut_extends_the_join` (a cut half stays on its side of a suture);
//!   `old_save_draws_once` (a save without the rifting state draws once, then every 10 Myr).
//! - *Question 115 (b), the collapsing transform:* `transform_follows_the_age_step` (an ocean
//!   plate on x > 0, 300 Myr old sea floor where y < 0 and 20 Myr where y > 0: the cut runs along y = 0
//!   within the step of the directions tried, every cell is in one half, the halves converge at
//!   `closing`, and after 20 Myr the young half is the upper plate and sea floor has gone under,
//!   row 9 and the budget at every step); `no_transform_below_old_age` (the old side 150 Myr:
//!   none, and the split to keep the number is a cut); `keep_number_collapses_a_transform` (plate 0
//!   with a wing off the path, the larger); a path round most of a circle (one plate over the whole sphere) is
//!   refused, since part of it would open (review);
//!   `transform_meets_no_continent` (a continental band along the step: none). Review:
//!   `transform_closes_along_its_whole_path` (the old piece is the hemisphere x > 0: the path's
//!   centre is the middle of its half circle, so every cell of the path converges; centred on the
//!   oldest cell, at one end, the far end opened). `transform_only_on_the_plate_that_splits`: old
//!   sea floor on a smaller plate makes no transform; the largest plate is cut (a first version
//!   cut the plate with the oldest sea floor wherever it was: on world 1 one plate then held 0.82
//!   of the sphere and 0.90 of the land at 500 Myr). `no_transform_without_an_age_step`: sea floor
//!   all 250 Myr old makes no transform (less than `min_step_myr` across every circle).
//! - `evolve_restart_and_threads` (row 12 with rifting and motions): a short generated history on
//!   1 and 2 threads, and continued from a save half-way, gives bitwise the same save.

use super::edge::angle;
use super::rift::RiftKind;
use super::tests::run;
use super::*;
use crate::elevation::depth_age;
use crate::generate::{start, time_step, GenerateSettings};
use crate::grid::cross;

/// One plate at rest covering the sphere, with a continental cap of 35 km and radius 35° at +x.
fn one_plate(level: usize) -> Plates {
    let mut h = Plates::new(
        Icosphere::new(level),
        &[([0.0, 0.0, 1.0], 0.0)],
        |_, _| 0.0,
        |_, x| {
            let land = angle(x, [1.0, 0.0, 0.0]) < 35f64.to_radians();
            PlateCrust {
                continental: land,
                thickness: if land {
                    35_000.0
                } else {
                    NEW_OCEAN_CRUST_THICKNESS
                },
                made: -50.0,
                belt: None,
                rest: None,
                under: None,
                plume: 0.0,
            }
        },
        2,
    );
    h.evolution.rift.rest_myr = 0.0;
    h.evolution.rift.min_plates = 0;
    h
}

/// Continental volume summed cell by cell over all pieces, in cell order.
fn volume_by_cell(h: &Plates) -> f64 {
    let mut v = 0.0;
    for k in 0..h.grid.len() {
        for pl in &h.plates {
            if let Some(c) = pl.crust[k].filter(|c| c.continental && h.inside(pl.psi[k])) {
                v += h.grid.area[k] * c.thickness;
            }
        }
    }
    v
}

#[test]
fn cut_keeps_every_cell() {
    let mut h = one_plate(4);
    let before = h.plates[0].crust.clone();
    let v0 = volume_by_cell(&h);
    let new = h.split(0, false).expect("a cut");
    let r = h.evolution.rifts[0].clone();
    assert_eq!((r.kind, r.for_number, r.new), (RiftKind::Cut, false, new));
    assert_eq!(h.plates.len(), 2);
    for (k, b) in before.iter().enumerate() {
        let after: Vec<_> = h.plates.iter().filter_map(|p| p.crust[k]).collect();
        assert_eq!(after.len(), 1, "cell {k} in {} halves", after.len());
        assert_eq!(Some(after[0]), *b);
    }
    assert_eq!(volume_by_cell(&h).to_bits(), v0.to_bits());
    eprintln!(
        "cut: continental shares {:.3} / {:.3}",
        r.continental.0, r.continental.1
    );
    assert!(r.continental.0.min(r.continental.1) >= 0.15);
    let dt = 0.9 * h.longest_step();
    run("cut opening", &mut h, dt, (40.0 / dt) as usize);
}

#[test]
fn new_ridge_age_20_myr() {
    let mut h = one_plate(5);
    h.evolution.rift.wander_edges = 0.0;
    h.evolution.rift.opening = 0.02;
    let new = h.split(0, false).expect("a cut");
    let (_, n) = h.evolution.rifts[0].path;
    let spin = |h: &Plates, p: u64| h.spin(p);
    let (wa, wb) = (spin(&h, 0), spin(&h, new));
    let dt = 0.9 * h.longest_step();
    let m = run("new ridge", &mut h, dt, (20.0 / dt).ceil() as usize);
    let (t, e) = (h.time, h.grid.max_edge());
    let (mut checked, mut worst) = (0, 0.0f64);
    for w in 0..h.grid.len() {
        let (x, p) = (h.grid.pos[w], h.plates[m.owner[w]].plate);
        // the path's far half converges (the plate went all round the sphere): not a ridge
        if dot(h.evolution.rifts[0].path.0, x) <= 0.0 {
            continue;
        }
        let (wp, side) = if p == new { (wb, 1.0) } else { (wa, -1.0) };
        let l = dot(wp, wp).sqrt();
        let back = |a: f64| rotate(wp.map(|c| c / l), -l * a, x);
        let fine = 2000;
        let Some(i) = (0..=fine).find(|&i| side * dot(n, back(t * i as f64 / fine as f64)) <= 0.0)
        else {
            continue; // crust of the plate before the split
        };
        let a = t * i as f64 / fine as f64;
        let y = back(a);
        let half = 0.5 * dot(cross([0, 1, 2].map(|i| wb[i] - wa[i]), y), n).abs();
        let tol = e / half + dt;
        if half <= 0.0 || tol > t / 3.0 || a >= t - e / half {
            continue;
        }
        let err = (m.age[w] - a).abs() / tol;
        worst = worst.max(err);
        assert_eq!(m.depth[w], depth_age(m.age[w]));
        checked += 1;
    }
    eprintln!(
        "new ridge after {t:.1} Myr: {checked} cells, worst age error {worst:.3} of the tolerance"
    );
    assert!(checked > 100);
    assert!(worst <= 1.0);
}

#[test]
fn suture_split_follows_it_exactly() {
    let deg = std::f64::consts::PI / 180.0;
    let at = |lon: f64| [(lon * deg).cos(), (lon * deg).sin(), 0.0];
    let (ca, cb) = (at(-50.0), at(50.0));
    let w = 0.01;
    let z = [0.0, 0.0, 1.0];
    // level 5 as `two_discs_collide`: at level 4 the first step of this set-up leaves holes of 1.2 %
    // of the sphere along the fresh ridge (0.6 % at level 5)
    let mut h = Plates::new(
        Icosphere::new(5),
        &[(z, w), (z, -w)],
        |p, x| if p == 0 { -x[1] } else { x[1] },
        |p, x| {
            // the joined plate's disc larger, so that it keeps continent after the collision
            let land = angle(x, if p == 0 { ca } else { cb }) < [20.0, 30.0][p] * deg;
            PlateCrust {
                continental: land,
                thickness: if land {
                    35_000.0
                } else {
                    NEW_OCEAN_CRUST_THICKNESS
                },
                made: -100.0,
                belt: None,
                rest: None,
                under: None,
                plume: 0.0,
            }
        },
        2,
    );
    h.evolution.rift.min_plates = 0;
    let dt = 1.0;
    while h.joins.is_empty() {
        run("suture", &mut h, dt, 1);
        assert!(h.time < 200.0, "no join");
    }
    let j = h.joins[0].clone();
    // the joined plate rests (its motion is the area-weighted mean, about zero) for 200 Myr
    run("suture, joined", &mut h, dt, 200);
    let before = h.plates.clone();
    h.evolution.rift.rest_myr = 150.0;
    let new = h.split(j.plate, false).expect("a split");
    let r = h.evolution.rifts.last().unwrap().clone();
    assert_eq!(r.kind, RiftKind::Suture);
    let mut leaving: Vec<u64> = h
        .plates
        .iter()
        .filter(|p| p.plate == new)
        .map(|p| p.id)
        .collect();
    leaving.sort_unstable();
    let mut joined = j.pieces.clone();
    joined.retain(|id| h.plates.iter().any(|p| p.id == *id));
    joined.sort_unstable();
    eprintln!(
        "suture split at {} Myr: leaving pieces {leaving:?}, joined {:?}",
        h.time, j.pieces
    );
    assert_eq!(leaving, joined);
    assert_eq!(before.len(), h.plates.len());
    for (a, b) in before.iter().zip(&h.plates) {
        assert_eq!(a.id, b.id);
        assert_eq!(a.crust, b.crust);
        assert!(a
            .psi
            .iter()
            .zip(&b.psi)
            .all(|(x, y)| x.to_bits() == y.to_bits()));
    }
    run("suture opening", &mut h, dt, 40);
}

#[test]
fn net_rotation_removed() {
    let s = GenerateSettings {
        level: 4,
        ..Default::default()
    };
    let mut h = start(5, &s, 2);
    for p in h.plate_numbers() {
        let (pole, omega) = (h.rng.unit_vector(), 0.01 * h.rng.uniform());
        h.set_motion(p, pole, omega);
    }
    let before: Vec<V3> = h.plate_numbers().iter().map(|&p| h.spin(p)).collect();
    let w0 = h.net_rotation();
    h.remove_net_rotation();
    let w1 = h.net_rotation();
    let after: Vec<V3> = h.plate_numbers().iter().map(|&p| h.spin(p)).collect();
    let rel = |v: &[V3], i: usize| [0, 1, 2].map(|c| v[i][c] - v[0][c]);
    let drift = (1..before.len())
        .flat_map(|i| (0..3).map(move |c| (i, c)))
        .map(|(i, c)| (rel(&before, i)[c] - rel(&after, i)[c]).abs())
        .fold(0.0, f64::max);
    eprintln!(
        "net rotation {:.2e} -> {:.2e} rad/Myr; relative motions changed by {drift:.1e}; slowed {}",
        dot(w0, w0).sqrt(),
        dot(w1, w1).sqrt(),
        h.evolution.slowed
    );
    assert!(dot(w1, w1).sqrt() < 1e-12);
    assert_eq!(h.evolution.slowed, 0);
    assert!(drift < 1e-15);
}

#[test]
fn evolve_restart_and_threads() {
    let s = GenerateSettings {
        level: 4,
        ..Default::default()
    };
    let go = |h: &mut Plates, steps: usize, dt: f64| {
        for _ in 0..steps {
            h.evolve(dt);
        }
    };
    let mut a = start(9, &s, 1);
    let dt = time_step(&a, &s);
    let n = (400.0 / dt).round() as usize;
    go(&mut a, n, dt);
    let mut b = start(9, &s, 2);
    go(&mut b, n / 2, dt);
    let saved = serde_json::to_string(&b.save()).unwrap();
    let mut b = Plates::load(serde_json::from_str(&saved).unwrap(), 2);
    go(&mut b, n - n / 2, dt);
    let (sa, sb) = (
        serde_json::to_string(&a.save()).unwrap(),
        serde_json::to_string(&b.save()).unwrap(),
    );
    eprintln!(
        "evolve 400 Myr: {} joins, {} rifts ({} for number), {} plates, {} pieces",
        a.joins.len(),
        a.evolution.rifts.len(),
        a.evolution.rifts.iter().filter(|r| r.for_number).count(),
        a.plate_numbers().len(),
        a.plates.len()
    );
    assert!(sa == sb, "restart or threads differ");
    assert!(!a.evolution.rifts.is_empty() && !a.joins.is_empty());
}

#[test]
fn cut_extends_the_join() {
    let mut h = one_plate(3);
    h.joins.push(Join {
        time: 0.0,
        plate: 0,
        joined: 7,
        shortening_km: 0.0,
        pieces: vec![0],
    });
    let b = h.cut(0, |x| x[0]);
    assert_eq!(h.joins[0].pieces, vec![0, h.plates[b].id]);
}

#[test]
fn old_save_draws_once() {
    let s = GenerateSettings {
        level: 3,
        ..Default::default()
    };
    let mut h = start(4, &s, 1);
    let dt = time_step(&h, &s);
    for _ in 0..(100.0 / dt).round() as usize {
        h.evolve(dt);
    }
    let mut saved = h.save();
    saved.evolution.next_rift = 0.0;
    let mut h = Plates::load(saved, 1);
    h.evolve(dt);
    assert!(
        (h.evolution.next_rift - 110.0).abs() < 1e-9,
        "{}",
        h.evolution.next_rift
    );
}

#[test]
fn stuck_cell_is_repaired() {
    let z = [0.0, 0.0, 1.0];
    let w = 0.01;
    let mut h = Plates::new(
        Icosphere::new(5),
        &[(z, w), (z, -w)],
        |p, x| if p == 0 { -x[1] } else { x[1] },
        |_, _| PlateCrust {
            continental: false,
            thickness: NEW_OCEAN_CRUST_THICKNESS,
            made: -50.0,
            belt: None,
            rest: None,
            under: None,
            plume: 0.0,
        },
        2,
    );
    let dt = 0.9 * h.longest_step();
    run("stuck, before", &mut h, dt, 3);
    // a cell of plate 1 inside, beside its edge, on the converging side (x > 0)
    let (e, cap) = (h.grid.max_edge(), h.band());
    let pl = &h.plates[1];
    let k = (0..h.grid.len())
        .filter(|&k| pl.psi[k] < 0.0 && pl.to_world(h.grid.pos[k])[0] > 0.3)
        .find(|&k| h.grid.neighbours[k].iter().any(|&j| pl.psi[j] > 0.0))
        .expect("a cell beside the edge");
    h.plates[1].psi[k] = -cap;
    // the rule reaches it (its neighbours are not at the cap)
    assert!(h.others(1, k).is_some());
    h.step(dt);
    let after = h.plates[1].psi[k];
    eprintln!(
        "stuck cell: set to {:.2} edges, after one step {:.3}",
        -cap / e,
        after / e
    );
    // the rule's value, not the renewal's clamp at one edge alone (which gives -1.000 edge)
    assert!(after.abs() < 0.5 * e);
    run("stuck, after", &mut h, dt, 30);
}

/// One ocean plate at rest: sea floor `old` Myr old where y < 0 and 20 Myr where y > 0, the step
/// along the great circle y = 0; a continental band |y| < `land` (none if 0).
fn two_ages(level: usize, old: f64, land: f64) -> Plates {
    let mut h = Plates::new(
        Icosphere::new(level),
        &[([0.0, 0.0, 1.0], 0.0)],
        |_, _| 0.0,
        |_, x| {
            let continental = x[1].abs() < land;
            PlateCrust {
                continental,
                thickness: if continental {
                    35_000.0
                } else {
                    NEW_OCEAN_CRUST_THICKNESS
                },
                made: if x[1] < 0.0 { -old } else { -20.0 },
                belt: None,
                rest: None,
                under: None,
                plume: 0.0,
            }
        },
        2,
    );
    h.evolution.rift.rest_myr = 0.0;
    h.evolution.rift.min_plates = 0;
    h
}

/// Two ocean plates at rest: plate 0 where x > 0 (and, if `wing`, a wing where 2x + y > 0.5 off
/// the path, so that it is the larger) with sea floor `old(x)` Myr old where
/// y < 0 and 20 Myr where y > 0 (the step along y = 0), plate 1 the rest, 20 Myr; a continental
/// band |y| < `land` on plate 0 (none if 0).
fn step_on_half(level: usize, wing: bool, land: f64, old: impl Fn(V3) -> f64 + Sync) -> Plates {
    let mut h = Plates::new(
        Icosphere::new(level),
        &[([0.0, 0.0, 1.0], 0.0), ([0.0, 0.0, 1.0], 0.0)],
        |p, x| match (p, wing) {
            (0, true) => x[0].max(x[0] + x[1] - 0.5),
            (0, false) => x[0],
            _ => -x[0],
        },
        |p, x| PlateCrust {
            continental: p == 0 && x[1].abs() < land,
            thickness: if p == 0 && x[1].abs() < land {
                35_000.0
            } else {
                NEW_OCEAN_CRUST_THICKNESS
            },
            made: if p == 0 && x[1] < 0.0 { -old(x) } else { -20.0 },
            belt: None,
            rest: None,
            under: None,
            plume: 0.0,
        },
        2,
    );
    h.evolution.rift.rest_myr = 0.0;
    h.evolution.rift.min_plates = 0;
    h
}

#[test]
fn transform_follows_the_age_step() {
    let mut h = step_on_half(4, false, 0.0, |_| 300.0);
    let before: Vec<_> = (0..h.grid.len())
        .map(|k| h.plates[0].crust[k].filter(|_| h.inside(h.plates[0].psi[k])))
        .collect();
    let new = h.transform_split(0).expect("a collapsing transform");
    let r = h.evolution.rifts[0].clone();
    assert_eq!(
        (r.kind, r.for_number, r.new),
        (RiftKind::Transform, true, new)
    );
    let (c, n) = r.path;
    // the directions are 10° apart: the path is within 5° of y = 0, its centre within a cell
    eprintln!("transform: n = {n:?}, c = {c:?}");
    assert!(n[1].abs() > 5f64.to_radians().cos(), "n = {n:?}");
    assert!(c[1].abs() < h.grid.max_edge() && c[0] > 0.5);
    // every cell of plate 0 is in exactly one of its halves, unchanged
    let halves = [0, h.plates.len() - 1];
    for (k, b) in before.iter().enumerate() {
        let after: Vec<_> = (halves.iter())
            .filter_map(|&p| h.plates[p].crust[k].filter(|_| h.inside(h.plates[p].psi[k])))
            .collect();
        assert_eq!(after.len(), usize::from(b.is_some()), "cell {k}");
        assert_eq!(after.first(), b.as_ref());
    }
    // the new plate moves towards the other at the path's centre, at `closing`
    let (wa, wb) = (h.spin(r.plate), h.spin(new));
    let v = cross([0, 1, 2].map(|i| wb[i] - wa[i]), c);
    assert!(
        (dot(v, n) + h.evolution.rift.closing).abs() < 1e-12,
        "{v:?}"
    );
    let dt = 0.9 * h.longest_step();
    run("transform closing", &mut h, dt, (20.0 / dt).ceil() as usize);
    // the young half (y > 0) is on top; the old half's sea floor went under
    let np = h.plates.len();
    let young = (halves.iter().copied())
        .find(|&p| (0..h.grid.len()).any(|k| h.plates[p].crust[k].is_some_and(|c| c.made == -20.0)))
        .expect("young half");
    let old = halves[0] + halves[1] - young;
    assert_eq!(h.upper[old.min(young) * np + old.max(young)], Some(young));
    eprintln!(
        "transform: subducted {:.4} sr",
        h.budget.subducted_ocean_area
    );
    assert!(h.budget.subducted_ocean_area > 0.0);
}

#[test]
fn no_transform_below_old_age() {
    let mut h = two_ages(4, 150.0, 0.0);
    assert!(h.transform_split(0).is_none());
    h.evolution.rift.min_plates = 2;
    h.keep_plate_number();
    let kinds: Vec<_> = h.evolution.rifts.iter().map(|r| r.kind).collect();
    assert_eq!(kinds, [RiftKind::Cut]);
}

#[test]
fn keep_number_collapses_a_transform() {
    // plate 0 the larger (a wing off the path), so it is the one that splits
    let mut h = step_on_half(4, true, 0.0, |_| 300.0);
    assert!(h.plate_areas(0).0 > h.plate_areas(1).0);
    h.evolution.rift.min_plates = 3;
    h.keep_plate_number();
    let r: Vec<_> = h
        .evolution
        .rifts
        .iter()
        .map(|r| (r.kind, r.plate))
        .collect();
    assert_eq!(r, [(RiftKind::Transform, 0)]);
    assert_eq!(h.visible_plates(), 3);
}

#[test]
fn transform_meets_no_continent() {
    // plate 0 (x > 0) has a continental band along the step: every circle through its old sea
    // floor that leaves a fifth on each side crosses it; without the band there is one
    assert!(step_on_half(4, false, 0.0, |_| 300.0)
        .transform_split(0)
        .is_some());
    let mut h = step_on_half(4, false, 0.1, |_| 300.0);
    assert!(h.transform_split(0).is_none());
}

#[test]
fn transform_closes_along_its_whole_path() {
    // oldest at the plate's edge x = 0, so the through-points lie at one end of the path
    let mut h = step_on_half(4, false, 0.0, |x| 300.0 + 100.0 * (1.0 - x[0]));
    let piece: Vec<V3> = (0..h.grid.len())
        .filter(|&k| h.inside(h.plates[0].psi[k]))
        .map(|k| h.grid.pos[k])
        .collect();
    let new = h.transform_split(0).expect("a collapsing transform");
    let r = h.evolution.rifts[0].clone();
    let (c, n) = r.path;
    let (wa, wb) = (h.spin(r.plate), h.spin(new));
    let rel = [0, 1, 2].map(|i| wb[i] - wa[i]);
    let path: Vec<&V3> = (piece.iter())
        .filter(|x| dot(n, **x).abs() < h.grid.max_edge())
        .collect();
    let worst = (path.iter())
        .map(|x| dot(cross(rel, **x), n))
        .fold(f64::NEG_INFINITY, f64::max);
    eprintln!(
        "transform path: c = {c:?}, {} cells, slowest closing {worst:e}",
        path.len()
    );
    assert!(path.len() > 10);
    assert!(worst < 0.0, "a part of the path opens: {worst:e}");
}

#[test]
fn transform_only_on_the_plate_that_splits() {
    // plate 0 a cap x > 0.3 with old sea floor, plate 1 the rest, young
    let mut h = Plates::new(
        Icosphere::new(4),
        &[([0.0, 0.0, 1.0], 0.0), ([0.0, 0.0, 1.0], 0.0)],
        |p, x| if p == 0 { x[0] - 0.6 } else { -x[0] },
        |p, x| PlateCrust {
            continental: false,
            thickness: NEW_OCEAN_CRUST_THICKNESS,
            made: if p == 0 && x[1] < 0.0 { -300.0 } else { -20.0 },
            belt: None,
            rest: None,
            under: None,
            plume: 0.0,
        },
        2,
    );
    h.evolution.rift.rest_myr = 0.0;
    h.evolution.rift.min_plates = 3;
    assert!(h.plate_areas(1).0 > h.plate_areas(0).0);
    h.keep_plate_number();
    let r: Vec<_> = h
        .evolution
        .rifts
        .iter()
        .map(|r| (r.kind, r.plate))
        .collect();
    assert_eq!(r, [(RiftKind::Cut, 1)]);
}

#[test]
fn no_transform_without_an_age_step() {
    let mut h = two_ages(4, 250.0, 0.0);
    for pl in &mut h.plates {
        for c in pl.crust.iter_mut().flatten() {
            c.made = -250.0;
        }
    }
    assert!(h.transform_split(0).is_none());
}
