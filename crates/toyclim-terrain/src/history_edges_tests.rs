//! SPEC.md P10, G5, acceptance row (c): on two-plate test worlds every edge cell gets the known kind.

use super::*;
use crate::history::Recorder;
use crate::plates::{PlateCrust, Plates};

const OMEGA: f64 = 0.01;

/// Two plates of sea floor, the second where `side` > 0, turning against each other about `pole`.
fn world(level: usize, side: impl Fn([f64; 3]) -> f64, pole: [f64; 3]) -> Plates {
    Plates::new(
        Icosphere::new(level),
        &[(pole, -OMEGA / 2.0), (pole, OMEGA / 2.0)],
        |p, x| if p == 1 { side(x) } else { -side(x) },
        |_, _| PlateCrust {
            continental: false,
            thickness: 7100.0,
            made: -50.0,
            belt: None,
            rest: None,
            under: None,
            plume: 0.0,
        },
        2,
    )
}

/// `steps` steps of 2 Myr through the recorder, every moment kept.
fn run(mut h: Plates, steps: usize) -> History {
    let mut r = Recorder::new(2.0, 2.0 * steps as f64, h.grid.level).unwrap();
    r.observe(&h);
    for _ in 0..steps {
        h.step(2.0);
        r.observe(&h);
    }
    r.finish(&h, 0)
}

/// Turning about the axis of the great circle between them, the plates slide everywhere, at every
/// moment: every edge cell, none left out.
#[test]
fn row_c_sliding_everywhere() {
    for axis in [[1.0, 0.0, 0.0], [0.48, 0.6, 0.64]] {
        let h = run(world(5, |x| dot(x, axis), axis), 5);
        let (grid, n) = (h.grid(), h.meta.moments.len());
        let near = neighbourhoods(&grid, RINGS);
        assert_eq!(n, 6);
        for t in 0..n {
            let e = edges_at(&h, &grid, &near, t);
            assert!(e.len() > 200, "{}", e.len());
            for c in &e {
                assert_eq!(c.kind, Kind::Sliding, "moment {t}: {c:?}");
                assert!((c.speed - OMEGA).abs() < 0.01 * OMEGA);
            }
        }
    }
}

/// Two hemispheres turning about an axis in the plane between them: they part along one half of the
/// great circle and converge along the other. Left out: the cells nearest to the two poles of the
/// turning, where the plates do not move against each other.
#[test]
fn row_c_spreading_and_sinking() {
    let h = run(world(5, |x| x[0], [0.0, 0.0, 1.0]), 5);
    let grid = h.grid();
    let near = neighbourhoods(&grid, RINGS);
    let e1 = grid.max_edge();
    for t in 0..h.meta.moments.len() {
        let (mut spreading, mut sinking, mut left_out) = (0, 0, 0);
        for c in edges_at(&h, &grid, &near, t) {
            let x = grid.pos[c.cell];
            if x[2].abs().acos() < 3.0 * e1 {
                left_out += 1;
                continue;
            }
            // the plate at x > 0 turns about +z: at y > 0 it moves towards −x, onto the other
            let want = if x[1] > 0.0 {
                sinking += 1;
                Kind::Sinking
            } else {
                spreading += 1;
                Kind::Spreading
            };
            assert_eq!(c.kind, want, "moment {t}: {c:?} at {x:?}");
        }
        assert!(spreading > 80 && sinking > 80, "{spreading} {sinking}");
        println!("moment {t}: {spreading} spreading, {sinking} sinking, {left_out} left out");
        assert!(left_out < 40, "{left_out}");
    }
}

/// A round plate of 50° moving through the other: its front sinks, its back spreads, its flanks slide,
/// and the angle at which one becomes the other is Bird's. Every cell has the kind of the true circle at
/// that place, but for those where the true angle is within `SLACK` of the dividing one: cells cannot say the
/// direction of an edge better (over 3 rings of a hexagonal lattice, straight edges at random: 3.6° rms,
/// 13° at worst; over one ring 13° and 30°).
#[test]
fn row_c_all_three_around_a_round_plate() {
    const SLACK: f64 = 14.0;
    let centre = [1.0, 0.0, 0.0];
    let h = run(
        world(
            5,
            |x| {
                dot(x, centre)
                    .min(1.0)
                    .acos()
                    .mul_add(-1.0, 50f64.to_radians())
            },
            [0.0, 0.0, 1.0],
        ),
        1,
    );
    let grid = h.grid();
    let near = neighbourhoods(&grid, RINGS);
    let (mut count, mut close, mut worst, mut squares) = ([0; 4], 0, 0.0f64, 0.0);
    let e = edges_at(&h, &grid, &near, 0);
    for c in &e {
        let x = grid.pos[c.cell];
        let inside = dot(x, centre).min(1.0).acos() < 50f64.to_radians();
        // outwards from the round plate, and its velocity against the other
        let along = dot(centre, x);
        let out = [0, 1, 2].map(|i| along * x[i] - centre[i]);
        let v = cross([0.0, 0.0, 1.0], x);
        // moving outwards it closes on the other plate, on either side of the edge
        let sin = -dot(out, v) / (dot(out, out) * dot(v, v)).sqrt();
        let truth = sin.clamp(-1.0, 1.0).asin().to_degrees();
        worst = worst.max((c.angle - truth).abs());
        squares += (c.angle - truth).powi(2);
        if (truth.abs() - SLIDING_DEG).abs() < SLACK {
            close += 1;
            continue;
        }
        let want = if truth.abs() < SLIDING_DEG {
            Kind::Sliding
        } else if truth > 0.0 {
            Kind::Spreading
        } else {
            Kind::Sinking
        };
        assert_eq!(
            c.kind, want,
            "{c:?}, true angle {truth:.1}, inside {inside}"
        );
        count[want as usize] += 1;
    }
    println!(
        "{count:?} of {}, {close} close to the dividing angle; error of the angle {:.1} deg rms, {worst:.1} at worst",
        e.len(),
        (squares / e.len() as f64).sqrt()
    );
    assert!(count[1] > 50 && count[2] > 50 && count[3] >= 8, "{count:?}");
    assert!(worst < SLACK, "{worst}");
}

/// A plate without motion against the other has edges of no kind; a cell inside a plate is no edge.
#[test]
fn plates_at_rest_have_no_kind() {
    let grid = Icosphere::new(3);
    let near = neighbourhoods(&grid, RINGS);
    assert!(near.iter().all(|n| n.len() >= 30 && n.len() <= 36));
    let plate: Vec<f32> = grid
        .pos
        .iter()
        .map(|x| f32::from(u8::from(x[0] > 0.0)))
        .collect();
    let m = |plate, omega| PlateMotion {
        plate,
        pole: [0.0, 0.0, 1.0],
        omega,
    };
    let e = edge_cells(&grid, &near, &plate, &[m(0, 0.01), m(1, 0.01)]);
    assert!(!e.is_empty() && e.len() < grid.len() / 2);
    assert!(e.iter().all(|c| c.kind == Kind::None && c.speed == 0.0));
}

/// *Record:* how restless the kinds are in a real history. `TOYCLIM_WORLDS=<world>,<world> cargo test --release
/// -p toyclim-terrain record_flicker -- --ignored --nocapture`.
#[test]
#[ignore = "needs worlds made with --history"]
fn record_flicker() {
    let worlds = std::env::var("TOYCLIM_WORLDS").expect("TOYCLIM_WORLDS");
    for w in worlds.split(',') {
        let h = History::read(std::path::Path::new(w)).unwrap();
        let grid = h.grid();
        for rings in [1, RINGS] {
            let near = neighbourhoods(&grid, rings);
            let (back, n) = flicker(&h, &grid, &near);
            // changes of any sort between two moments
            let last = h.meta.moments.len() - 1;
            let mut all = [0; 4];
            for t in 0..=last {
                let mut e = edges_at(&h, &grid, &near, t);
                e.dedup_by_key(|e| e.cell);
                for e in e {
                    all[e.kind as usize] += 1;
                }
            }
            println!("{w}, {rings} rings: there and back within two moments {:.2} % of {n}; cells by kind {all:?}", 100.0 * back);
        }
    }
}
