//! Tests of the crust budget beyond collisions (design 5.3 with the owner's ruling 4, 5.5, 5.5a).
//!
//! - 5.5 (a)–(c): a straight trench at a constant convergence: the arc's volume is y × the area swept
//!   within 5 %; the crest lies at d_arc within one cell; `arc` equals the volume added to 1e-9.
//! - Ruling 4: the decay conserves volume (lost + laid down = removed) to 1e-9; a cell at its rest
//!   thickness does not change; after the decay the continents keep their starting variation.

use super::edge::angle;
use super::tests::run;
use super::*;
use crate::elevation::NEW_OCEAN_CRUST_THICKNESS;
use std::f64::consts::PI;

const Z: V3 = [0.0, 0.0, 1.0];

/// Continental volume of the cells inside their pieces and held (row 10, [`Plates::pending_volume`]).
fn volume(h: &Plates) -> f64 {
    h.plates
        .iter()
        .flat_map(|p| p.psi.iter().zip(&p.crust).zip(&h.grid.area))
        .filter_map(|((s, c), a)| {
            c.filter(|c| c.continental && h.inside(*s))
                .map(|c| a * c.thickness)
        })
        .sum::<f64>()
        + h.pending_volume()
}

/// Two hemispheres split at the plane y = 0, turning about z in opposite senses: plate 0 (y < 0, all
/// continental, 35 km) overrides the ocean of plate 1 along the meridian half where they converge.
fn trench(w: f64) -> Plates {
    let mut h = Plates::new(
        Icosphere::new(5),
        &[(Z, w), (Z, -w)],
        |p, x| if p == 0 { x[1] } else { -x[1] },
        |p, _| PlateCrust {
            continental: p == 0,
            thickness: if p == 0 {
                35_000.0
            } else {
                NEW_OCEAN_CRUST_THICKNESS
            },
            made: -100.0,
            belt: None,
            rest: None,
            under: None,
            plume: 0.0,
        },
        2,
    );
    h.settings.belt_decay_myr = None;
    h.settings.margin_share = 0.0;
    h
}

/// Design 5.5 (a)–(c).
#[test]
fn arc_of_a_straight_trench() {
    // fast, so that the lag of the arc behind the geometric lune (the cell the trench lags, and the half
    // edge the sunk crust is kept before it feeds the arc) is small against it; a test yield small
    // enough that no receiver reaches h_max
    let w = 0.02;
    let mut h = trench(w);
    h.settings.arc_yield_m = 300.0;
    let y = h.settings.arc_yield_m;
    let v0 = volume(&h);
    let start: Vec<f64> = h.plates[0]
        .crust
        .iter()
        .map(|c| c.map_or(0.0, |c| c.thickness))
        .collect();
    let (dt, steps) = (0.5, 100);
    run("straight trench", &mut h, dt, steps);
    let b = h.budget.clone();
    // (a) the relative rotation 2 w about z sweeps a lune of angle 2 w T on the converging half:
    // area 2 × 2 w T [sr]; the arc gets y per area
    let swept = 4.0 * w * h.time;
    let want = y * swept;
    eprintln!(
        "straight trench: subducted {:.4}, fed arcs {:.4} of the lune; arc {:.4} of y × lune, capped {:.2e}",
        b.subducted_ocean_area / swept,
        b.arc_area / swept,
        b.arc / want,
        b.arc_capped
    );
    assert!((b.arc / want - 1.0).abs() < 0.05, "arc {} vs {want}", b.arc);
    assert_eq!(b.arc_capped, 0.0);
    // (c) the volume added is the booked arc (decay off, nothing collides: plate 1 has no continent)
    let v = volume(&h);
    assert!(
        ((v - v0) - b.arc).abs() / v0 < 1e-9,
        "added {} vs arc {}",
        v - v0,
        b.arc
    );
    assert!(h.budget_error().abs() < 1e-9);
    // (b) the crest: the cell of plate 0 that gained most lies at ψ = −d_arc within one cell
    let pl = &h.plates[0];
    let k = (0..h.grid.len())
        .filter(|&k| h.inside(pl.psi[k]))
        .max_by(|&a, &b| {
            let g = |k: usize| pl.crust[k].map_or(0.0, |c| c.thickness) - start[k];
            g(a).total_cmp(&g(b))
        })
        .unwrap();
    let d = h.settings.arc_distance_km / h.settings.radius_km;
    let e = h.grid.max_edge();
    eprintln!(
        "straight trench: crest at ψ {:.4} rad (−d_arc {:.4}, one cell {e:.4})",
        pl.psi[k], -d
    );
    assert!((pl.psi[k] + d).abs() <= e, "crest ψ {} vs −{d}", pl.psi[k]);
}

/// A continent of varying thickness on a resting plate, each cell's rest its own start, thickened
/// by 10 km in a band; ocean around it takes the margin.
fn varied_continent() -> (Plates, Vec<f64>) {
    let deg = PI / 180.0;
    let c0 = [1.0, 0.0, 0.0];
    let thick = |x: V3| 30_000.0 + 15_000.0 * x[2].abs();
    let mut h = Plates::new(
        Icosphere::new(4),
        &[(Z, 0.0)],
        |_, _| -1.0,
        |_, x| {
            let land = angle(x, c0) < 40.0 * deg;
            PlateCrust {
                continental: land,
                thickness: if land {
                    thick(x)
                } else {
                    NEW_OCEAN_CRUST_THICKNESS
                },
                made: -100.0,
                belt: None,
                rest: land.then(|| thick(x)),
                under: None,
                plume: 0.0,
            }
        },
        1,
    );
    let rest: Vec<f64> = h.plates[0]
        .crust
        .iter()
        .map(|c| c.map_or(0.0, |c| c.thickness))
        .collect();
    for (k, c) in h.plates[0].crust.iter_mut().enumerate() {
        if let Some(c) = c.as_mut().filter(|c| c.continental) {
            if h.grid.pos[k][1] > 0.0 {
                c.thickness += 10_000.0;
            }
        }
    }
    h.budget.continental_start = h.continental_volume();
    (h, rest)
}

/// Ruling 4: volume conserved, cells at rest unchanged (but enclosed low cells, which the sediment
/// fills: ruling 2 of question 112), the starting variation kept.
#[test]
fn decay_to_own_rest_thickness() {
    let (mut h, rest) = varied_continent();
    let v0 = volume(&h);
    let href = h.budget.reference_thickness;
    assert!(href > 0.0);
    let before = h.plates[0].crust.clone();
    for _ in 0..100 {
        h.decay_belts(10.0);
        // removed = lost + laid down, and what is laid down stays continental
        let v = volume(&h);
        let b = &h.budget;
        assert!(((v + b.eroded - b.turned) / v0 - 1.0).abs() < 1e-9);
        assert!(h.budget_error().abs() < 1e-9);
    }
    let b = &h.budget;
    let hm = h.settings.margin_thickness * href;
    let (mut same, mut worst, mut margin, mut filled) = (0, 0.0f64, 0, 0);
    for (k, c) in h.plates[0].crust.iter().enumerate() {
        let (Some(c), Some(c0)) = (c, before[k]) else {
            continue;
        };
        if !c0.continental {
            if c.continental {
                // new margin: its rest is the margin's thickness
                assert_eq!(c.rest, Some(hm));
                margin += 1;
            }
            continue;
        }
        if c.rest != c0.rest {
            // an enclosed low cell filled by sediment (ruling 2 of question 112): its rest with it
            assert!(c.thickness > rest[k] && c.rest == Some(c.thickness));
            filled += 1;
        } else if h.grid.pos[k][1] <= 0.0 {
            // at its rest thickness: bitwise unchanged
            assert_eq!(c.thickness, c0.thickness);
            same += 1;
        } else {
            // 10 km above its own rest, decayed for 10 τ: back to its own start
            worst = worst.max((c.thickness - rest[k]).abs());
        }
    }
    eprintln!(
        "decay to own rest: {same} cells at rest unchanged; others within {worst:.2} m of their start; \
         lost {:.4}, laid down {:.4} of the volume removed; {margin} margin cells; {filled} low cells filled",
        b.eroded / (b.eroded + b.returned),
        b.returned / (b.eroded + b.returned)
    );
    assert!(same > 0 && margin > 0);
    assert!(worst < 10_000.0 * (-10.0f64).exp() * 1.001);
    let share = b.returned / (b.eroded + b.returned);
    assert!(
        (share - h.settings.margin_share).abs() < 1e-9,
        "share {share}"
    );
}
