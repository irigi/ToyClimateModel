//! Pieces and plates (design 5.1), the crust budget (design section 7) and the generator's state in
//! the save. Written before the code (2026-12-17); the budget closes to 1e-9 relative and row 9 holds
//! at every step of every run here (`tests::run`).
//!
//! - `two_pieces_of_one_plate` (5.1 test a): one plate of two pieces with continents, 1000 steps on a
//!   pole drawn anew every 50 steps from the history's generator: crust bitwise unchanged, ψ within
//!   1e-9 of a cell edge (row 8's limit for plates moving together), budget unchanged.
//! - `join_then_split_along_suture` (5.1 test b): two plates converge for 50 steps, are joined (the
//!   area-weighted mean motion) and move together to step 100, then part along their suture: the cells
//!   inside each piece at step 100 are those at step 50, and nothing was made or removed meanwhile.
//! - `cut_a_piece` (5.6 test a, the cut of 5.1): crust cells before = the cells of both halves after,
//!   none twice, continental volume bitwise; a cut whose path misses the piece leaves an empty half,
//!   which is deleted at the next step; numbers are never reused.
//! - `merge_past_the_limit`: a plate cut into 30 pieces is merged back to [`MAX_PIECES`] in one step;
//!   the merges are counted and the budget closes with the resampling booked.
//! - *Added after the review of 2026-12-17:* `joined_plate_spreads`: a plate of two pieces (joined
//!   at the start) spreads away from a third plate: new sea floor is made on both sides of the ridge
//!   (on each the plate's share within 10 % of half), row 9 holds, the suture does not move.
//! - `restart_with_draws` (row 12 with the generator): motions drawn from the history's generator
//!   every 25 steps; 100 steps = 50, save, load, 50 bitwise.

use super::pieces::MAX_PIECES;
use super::tests::{check_cover, run, three_plates, Z};
use super::*;
use std::collections::BTreeSet;

fn inside_cells(h: &Plates, p: usize) -> BTreeSet<usize> {
    (0..h.grid.len())
        .filter(|&k| h.inside(h.plates[p].psi[k]))
        .collect()
}

/// Two plates split by the plane x = 0, continents on both sides of it.
fn two_halves(level: usize) -> Plates {
    Plates::new(
        Icosphere::new(level),
        &[(Z, 0.0), (Z, 0.0)],
        // a plane tilted so that no cell centre lies on it
        |p, x| {
            let s = x[0] + 0.1 * x[1] + 0.05 * x[2];
            if p == 0 {
                s
            } else {
                -s
            }
        },
        |_, x| {
            let land = x[2] > 0.3;
            PlateCrust {
                continental: land,
                thickness: if land {
                    35_000.0 + 5_000.0 * x[1]
                } else {
                    NEW_OCEAN_CRUST_THICKNESS
                },
                made: -80.0 + 20.0 * x[1],
                belt: None,
                rest: None,
                under: None,
                plume: 0.0,
            }
        },
        1,
    )
}

#[test]
fn two_pieces_of_one_plate() {
    let mut h = two_halves(4);
    // no event: the decay of belts is one
    h.settings.belt_decay_myr = None;
    h.rng = Rng::new(5);
    h.join(0, 1);
    assert_eq!(h.pieces_of(0), vec![0, 1]);
    let (before, budget) = (h.plates.clone(), h.budget.clone());
    for s in 0..1000 {
        if s % 50 == 0 {
            let pole = h.rng.unit_vector();
            let omega = 0.002 + 0.010 * h.rng.uniform();
            h.set_motion(0, pole, omega);
        }
        h.step(1.0);
        if s % 100 == 99 {
            check_cover(&h);
        }
    }
    let e = h.grid.max_edge();
    for (a, b) in before.iter().zip(&h.plates) {
        assert_eq!(a.crust, b.crust);
        let d = a.psi.iter().zip(&b.psi).map(|(x, y)| (x - y).abs());
        let d = d.fold(0.0, f64::max) / e;
        eprintln!(
            "5.1 a: two pieces of one plate, 1000 steps: edge moved by {d:.2e} of a cell edge"
        );
        assert!(d < 1e-9);
    }
    assert_eq!(h.budget, budget);
}

#[test]
fn join_then_split_along_suture() {
    // oceanic only, so that no collision joins the plates before the test does
    let mut h = two_halves(4);
    for pl in &mut h.plates {
        for c in pl.crust.iter_mut().flatten() {
            *c = PlateCrust {
                continental: false,
                thickness: NEW_OCEAN_CRUST_THICKNESS,
                ..*c
            };
        }
    }
    h.budget.continental_start = 0.0;
    // the two halves close on each other about the y axis
    h.set_motion(0, [0.0, 1.0, 0.0], 0.004);
    h.set_motion(1, [0.0, 1.0, 0.0], -0.004);
    h.set_motion(0, [0.0, 0.0, 1.0], 0.004);
    run("5.1 b, before the join", &mut h, 1.0, 50);
    let (pole, omega) = h.joined_motion(0, 1);
    h.join(0, 1);
    h.set_motion(0, pole, omega);
    let sets: Vec<_> = (0..2).map(|p| inside_cells(&h, p)).collect();
    let crust: Vec<_> = h.plates.iter().map(|p| p.crust.clone()).collect();
    let budget = h.budget.clone();
    run("5.1 b, joined", &mut h, 1.0, 50);
    for p in 0..2 {
        assert_eq!(
            inside_cells(&h, p),
            sets[p],
            "piece {p} changed while joined"
        );
        assert_eq!(h.plates[p].crust, crust[p]);
    }
    assert_eq!(h.budget, budget, "something made or removed while joined");
    let id = h.separate(&[1]);
    assert_eq!(h.pieces_of(0), vec![0]);
    assert_eq!(h.pieces_of(id), vec![1]);
    h.set_motion(id, [0.0, 0.0, 1.0], -0.004);
    run("5.1 b, parted", &mut h, 1.0, 20);
}

#[test]
fn cut_a_piece() {
    let mut h = two_halves(4);
    let before = h.continental_volume();
    let piece0: f64 = (0..h.grid.len())
        .filter_map(|k| {
            h.plates[0].crust[k]
                .filter(|c| c.continental && h.inside(h.plates[0].psi[k]))
                .map(|c| h.grid.area[k] * c.thickness)
        })
        .sum();
    let crust_cells: BTreeSet<usize> = (0..h.grid.len())
        .filter(|&k| h.plates[0].crust[k].is_some())
        .collect();
    // a great circle through the middle of piece 0 (the half x > 0)
    let b = h.cut(0, |x| x[1].asin());
    assert_eq!(b, 2);
    assert_eq!(h.plates[2].id, 2);
    assert_eq!(h.plates[2].plate, 0);
    let a_cells: BTreeSet<usize> = (0..h.grid.len())
        .filter(|&k| h.plates[0].crust[k].is_some())
        .collect();
    let b_cells: BTreeSet<usize> = (0..h.grid.len())
        .filter(|&k| h.plates[2].crust[k].is_some())
        .collect();
    assert!(a_cells.is_disjoint(&b_cells));
    assert_eq!(&a_cells | &b_cells, crust_cells);
    for p in [0, 2] {
        for k in 0..h.grid.len() {
            assert_eq!(
                h.plates[p].crust[k].is_some(),
                h.inside(h.plates[p].psi[k]) || {
                    // crust kept just outside the old edge stays with the half on its side
                    h.plates[p].crust[k].is_some()
                        && !h.inside(h.plates[0].psi[k].min(h.plates[2].psi[k]))
                }
            );
        }
    }
    // the same cells with the same crust: the volume summed in cell order is bitwise the same
    let cell_order = |h: &Plates, ps: &[usize]| -> f64 {
        (0..h.grid.len())
            .filter_map(|k| {
                ps.iter()
                    .find_map(|&p| {
                        h.plates[p].crust[k]
                            .filter(|c| c.continental && h.inside(h.plates[p].psi[k]))
                    })
                    .map(|c| h.grid.area[k] * c.thickness)
            })
            .sum()
    };
    assert_eq!(cell_order(&h, &[0, 2]).to_bits(), piece0.to_bits());
    assert!((h.continental_volume() / before - 1.0).abs() < 1e-14);
    run("cut, halves together", &mut h, 1.0, 10);
    // a path that misses piece 1 (the half x < 0) leaves an empty half: deleted
    let c = h.cut(1, |x| 0.5 - x[0]);
    assert_eq!(h.plates[c].id, 3);
    assert!(!h.plates[1].psi.iter().any(|&s| h.inside(s)));
    let ids_before: Vec<u64> = h.plates.iter().map(|p| p.id).collect();
    run("cut, after an empty half", &mut h, 1.0, 1);
    let ids: Vec<u64> = h.plates.iter().map(|p| p.id).collect();
    eprintln!("cut: pieces {ids_before:?} -> {ids:?}");
    assert_eq!(ids, vec![0, 2, 3]);
    let d = h.cut(0, |x| x[2].asin());
    assert_eq!(h.plates[d].id, 4);
}

#[test]
fn merge_past_the_limit() {
    let mut h = two_halves(5);
    // bands of latitude 3° wide cut from piece 1 (x < 0); those south of the continents are oceanic
    let mut p = 1;
    for i in 0..34 {
        let lat = (-85.0 + 3.0 * i as f64).to_radians();
        p = h.cut(p, move |x| x[2].clamp(-1.0, 1.0).asin() - lat);
    }
    let n = h.plates.len();
    let alive = (0..n)
        .filter(|&q| h.plates[q].psi.iter().any(|&s| h.inside(s)))
        .count();
    assert!(alive > MAX_PIECES, "{alive} pieces with cells");
    run("merge past the limit", &mut h, 1.0, 1);
    eprintln!(
        "merge: {n} pieces ({alive} with cells) -> {}, {} merges, resampled {:e} of the continental volume",
        h.plates.len(),
        h.budget.merges,
        h.budget.resampled / h.budget.continental_start
    );
    assert_eq!(h.plates.len(), MAX_PIECES);
    assert!(h.budget.merges >= alive - MAX_PIECES);
    run("after the merges", &mut h, 1.0, 10);
}

#[test]
fn restart_with_draws() {
    let json = |h: &Plates| serde_json::to_string(&h.save()).unwrap();
    let go = |h: &mut Plates, steps: usize| {
        for _ in 0..steps {
            if ((h.time / 2.0).round() as usize).is_multiple_of(25) {
                for p in 0..3 {
                    let pole = h.rng.unit_vector();
                    let omega = 0.002 + 0.004 * h.rng.uniform();
                    h.set_motion(p, pole, omega);
                }
            }
            h.step(2.0);
        }
    };
    let mut a = three_plates(4, 1);
    a.rng = Rng::new(42);
    let mut b = three_plates(4, 1);
    b.rng = Rng::new(42);
    go(&mut a, 100);
    go(&mut b, 50);
    let mut c = Plates::load(serde_json::from_str(&json(&b)).unwrap(), 1);
    go(&mut c, 50);
    assert!(json(&a) == json(&c), "restart with draws differs");
    assert_ne!(a.rng, Rng::new(42));
}

#[test]
fn joined_plate_spreads() {
    let seeds = [
        normalize([1.0, 0.3, 0.1]),
        normalize([-0.4, 1.0, -0.2]),
        normalize([-0.5, -0.8, 0.3]),
    ];
    let mut h = Plates::new(
        Icosphere::new(4),
        &[(Z, 0.0); 3],
        |p, x| dot(seeds[p], x),
        |_, _| PlateCrust {
            continental: false,
            thickness: NEW_OCEAN_CRUST_THICKNESS,
            made: -100.0,
            belt: None,
            rest: None,
            under: None,
            plume: 0.0,
        },
        2,
    );
    // pieces 0 and 1 are one plate; the plate turns one way about z, piece 2 the other
    h.join(0, 1);
    h.set_motion(0, Z, 0.006);
    h.set_motion(2, Z, -0.006);
    let sets: Vec<_> = (0..2).map(|p| inside_cells(&h, p)).collect();
    let young = |h: &Plates, ps: &[usize]| -> f64 {
        ps.iter()
            .map(|&p| {
                (0..h.grid.len())
                    .filter(|&k| {
                        h.inside(h.plates[p].psi[k])
                            && h.plates[p].crust[k].is_some_and(|c| c.made > 0.0)
                    })
                    .map(|k| h.grid.area[k])
                    .sum::<f64>()
            })
            .sum()
    };
    run("joined plate spreads", &mut h, 2.0, 40);
    let (a, b) = (young(&h, &[0, 1]), young(&h, &[2]));
    eprintln!(
        "joined plate spreads: young sea floor on the joined plate {a:.4}, on the third {b:.4} sr"
    );
    assert!(a > 0.0 && b > 0.0);
    assert!((a / (a + b) - 0.5).abs() < 0.05, "{a} {b}");
    // the suture: cells of piece 0 that were in piece 1 (or back) only where piece 2 met them
    let moved = (inside_cells(&h, 0).intersection(&sets[1]).count())
        + (inside_cells(&h, 1).intersection(&sets[0]).count());
    assert_eq!(moved, 0, "the suture moved");
}

/// Row 12 with collisions, joins and sutures: eight plates with continents (level 4) whose motions
/// are drawn from the history's own generator every 50 Myr; 300 Myr are bitwise the same as 150 Myr,
/// a save, a load and 150 more.
#[test]
fn restart_with_joins() {
    let json = |h: &Plates| serde_json::to_string(&h.save()).unwrap();
    let start = || {
        let mut rng = Rng::new(12);
        let centres: Vec<V3> = (0..8).map(|_| rng.unit_vector()).collect();
        let land: Vec<V3> = (0..5).map(|_| rng.unit_vector()).collect();
        let mut h = Plates::new(
            Icosphere::new(4),
            &[(Z, 0.0); 8],
            |p, x| dot(centres[p], x),
            |_, x| PlateCrust {
                continental: land.iter().any(|&c| super::edge::angle(x, c) < 0.45),
                // ocean crust of the new-crust thickness (only crust thinner than h_ref
                // becomes new margin, owner's ruling 3)
                thickness: if land.iter().any(|&c| super::edge::angle(x, c) < 0.45) {
                    35_000.0
                } else {
                    crate::elevation::NEW_OCEAN_CRUST_THICKNESS
                },
                made: -50.0,
                belt: None,
                rest: None,
                under: None,
                plume: 0.0,
            },
            2,
        );
        h.rng = rng;
        h
    };
    let go = |h: &mut Plates, steps: usize| {
        for _ in 0..steps {
            if ((h.time / 2.0).round() as usize).is_multiple_of(25) {
                for p in 0..8 {
                    let pole = h.rng.unit_vector();
                    let omega = 0.002 + 0.010 * h.rng.uniform();
                    h.set_motion(p, pole, omega);
                }
            }
            h.step(2.0);
        }
    };
    let (mut a, mut b) = (start(), start());
    go(&mut a, 150);
    go(&mut b, 75);
    assert!(!b.joins.is_empty(), "no join before the save");
    let mut c = Plates::load(serde_json::from_str(&json(&b)).unwrap(), 2);
    go(&mut c, 75);
    eprintln!(
        "restart with joins: {} joins ({} before the save), {} pieces",
        c.joins.len(),
        b.joins.len(),
        c.plates.len()
    );
    assert!(json(&a) == json(&c), "restart with joins differs");
    check_cover(&c);
}

/// A gap cell (no piece inside) where the piece lowest in ψ has no crust within two rings (a sliver
/// whose last cell sits on the inside line, as on seed 310 at 412.5 Myr): the cell goes to the next
/// piece, which has crust there, and no cell is shown without crust.
#[test]
fn gap_cell_goes_to_a_piece_with_crust() {
    let mut h = super::activity_tests::hemispheres(5, 0.0, |_, _| {
        super::activity_tests::crust(false, crate::elevation::NEW_OCEAN_CRUST_THICKNESS)
    });
    let e = h.grid.max_edge();
    let x = normalize([0.3, 0.6, 0.4]);
    let p1 = (0..2)
        .find(|&p| h.psi_at(p, x) < 0.0)
        .expect("x inside a piece");
    let p0 = 1 - p1;
    let w = h.grid.nearest(x);
    let x = h.grid.pos[w];
    // the cell opens to a gap: piece 1 just outside, piece 0 lower still, with no crust there
    let k1 = h.grid.nearest(h.plates[p1].to_plate(x));
    h.plates[p1].psi[k1] = 0.05 * e;
    let k0 = h.grid.nearest(h.plates[p0].to_plate(x));
    h.plates[p0].psi[k0] = 0.01 * e;
    h.plates[p0].crust[k0] = None;
    let m = h.moment();
    assert_eq!(m.filled, 0, "cells shown without crust");
    assert_eq!(m.owner[w], p1);
    assert!((m.psi[w] - 0.05 * e).abs() < 1e-12 && (m.psi_next[w] - 0.01 * e).abs() < 1e-12);
}
