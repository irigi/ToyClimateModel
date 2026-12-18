//! Tests of the owner's rulings 3–5 of question 107 (design 5.5a, 5.6, 5.8):
//!
//! - stretching where a plate opens at its coast keeps the continental volume to 1e-9, makes
//!   continental area, and never thins a donor below the margin thickness;
//! - arc magma on sea floor that goes under is accreted (`arc_accretion`) or sinks, booked to 1e-9;
//! - a join leaves the joined plate's time to its next motion unchanged.

use super::tests::run;
use super::*;
use crate::elevation::NEW_OCEAN_CRUST_THICKNESS;
use std::f64::consts::PI;

const Z: V3 = [0.0, 0.0, 1.0];

/// Two hemispheres split at the plane y = 0, turning about z at ±`w`: they open along one half of
/// the split and close along the other. `crust` gives each cell's crust.
fn hemispheres(level: usize, w: f64, crust: impl Fn(usize, V3) -> PlateCrust + Sync) -> Plates {
    let mut h = Plates::new(
        Icosphere::new(level),
        &[(Z, w), (Z, -w)],
        |p, x| if p == 0 { x[1] } else { -x[1] },
        crust,
        2,
    );
    h.settings.belt_decay_myr = None;
    h.settings.margin_share = 0.0;
    h.settings.arc_yield_m = 0.0;
    h
}

fn crust(continental: bool, thickness: f64) -> PlateCrust {
    PlateCrust {
        continental,
        thickness,
        made: -100.0,
        belt: None,
        rest: None,
        under: None,
        plume: 0.0,
    }
}

/// Ruling 5, stretching: both plates wholly continental (41 km), so the opening half opens at a
/// coast all along. At the default width (Clift 2009's 100 km, below one cell at level 5) the cells
/// beside the gap give; at 1000 km those behind them too.
fn stretching_case(width_km: f64) -> f64 {
    let mut h = hemispheres(5, 0.01, |_, _| crust(true, 41_000.0));
    h.settings.stretch_km = width_km;
    let hm = h.margin_h();
    let v0 = h.continental_volume();
    // the thinnest continental cell after a step among those at or above the margin thickness before
    // it (donors; a cell of collision overflow left unfinished is thinner from the start)
    let mut thinnest = f64::MAX;
    let land = |h: &Plates| -> Vec<Vec<Option<f64>>> {
        h.plates
            .iter()
            .map(|pl| {
                (0..h.grid.len())
                    .map(|k| {
                        pl.crust[k]
                            .filter(|c| c.continental && h.inside(pl.psi[k]))
                            .map(|c| c.thickness)
                    })
                    .collect()
            })
            .collect()
    };
    for _ in 0..40 {
        let before = land(&h);
        run("stretching", &mut h, 1.0, 1);
        // decay, arcs and margins off: collisions and stretching only move crust
        let v = h.continental_volume();
        assert!((v / v0 - 1.0).abs() < 1e-9, "t {}: {v} vs {v0}", h.time);
        assert!(h.budget_error().abs() < 1e-9);
        let after = land(&h);
        if before.len() == after.len() {
            for (b, a) in before.iter().zip(&after) {
                for (b, a) in b.iter().zip(a) {
                    if let (Some(b), Some(a)) = (b, a) {
                        if *b >= hm * (1.0 - 1e-12) {
                            thinnest = thinnest.min(*a);
                        }
                    }
                }
            }
        }
    }
    let b = &h.budget;
    eprintln!(
        "stretching at {width_km} km: area made {:.4} sr, new sea floor {:.4} sr, thinnest continent \
         {thinnest:.1} m among those not thinner before (margin {hm:.1})",
        b.stretched_area, b.new_ocean_area
    );
    assert!(b.stretched_area > 0.0);
    assert!(thinnest >= hm * (1.0 - 1e-12), "{thinnest} < {hm}");
    b.stretched_area
}

#[test]
fn stretching_keeps_volume_and_makes_area() {
    let default = stretching_case(collide::Settings::default().stretch_km);
    let wide = stretching_case(1000.0);
    assert!(wide >= default);
}

/// Ruling 5, accreted arcs: the sea floor of plate 1 carries 2 km of arc magma and goes under the
/// ocean of plate 0 (a small continent on plate 0, far from the trench, gives h_ref). Of the magma
/// that sinks, `arc_accretion` is accreted to plate 0 and the rest sinks: the two add up to the
/// magma carried, and the volume added is the booked `arc`, both to 1e-9.
#[test]
fn accreted_arc_is_booked() {
    let magma = 2000.0;
    let mut h = hemispheres(5, 0.02, |p, x| {
        if p == 0 && x[0] < -0.9 {
            crust(true, 41_000.0)
        } else if p == 1 {
            crust(false, NEW_OCEAN_CRUST_THICKNESS + magma)
        } else {
            crust(false, NEW_OCEAN_CRUST_THICKNESS)
        }
    });
    let v0 = h.continental_volume();
    run("accreted arc", &mut h, 0.5, 60);
    let b = &h.budget;
    let carried = magma * b.arc_area;
    eprintln!(
        "accreted arc: carried {carried:.4e}, accreted {:.4e} ({:.4}), sunk {:.4e}",
        b.arc_accreted,
        b.arc_accreted / carried,
        b.arc_sunk
    );
    assert!(b.arc_accreted > 0.0);
    assert!(((b.arc_accreted + b.arc_sunk) / carried - 1.0).abs() < 1e-9);
    assert!(b.arc_accreted <= h.settings.arc_accretion * carried * (1.0 + 1e-9));
    let v = h.continental_volume();
    assert!(
        ((v - v0) - b.arc).abs() / v0 < 1e-9,
        "added {} vs arc {}",
        v - v0,
        b.arc
    );
    assert!(b.turned == 0.0 && h.budget_error().abs() < 1e-9);
}

/// Ruling 3: the two discs of `collide_tests::two_discs_collide` under `evolve`, with their times
/// set far ahead (no draw, no split): after they join, the joined plate keeps its time.
#[test]
fn join_keeps_the_clock() {
    let deg = PI / 180.0;
    let at = |lon: f64| [(lon * deg).cos(), (lon * deg).sin(), 0.0];
    let (ca, cb) = (at(-50.0), at(50.0));
    let mut h = Plates::new(
        Icosphere::new(5),
        &[(Z, 0.01), (Z, -0.01)],
        |p, x| if p == 0 { -x[1] } else { x[1] },
        |p, x| {
            let land = super::edge::angle(x, if p == 0 { ca } else { cb }) < 20.0 * deg;
            crust(land, if land { 35_000.0 } else { 7100.0 })
        },
        2,
    );
    h.evolution.rift.min_plates = 0;
    h.evolution.rift.every_myr = 1e9;
    h.evolution.next_rift = 1e9;
    let until = 1e6;
    h.evolution.holds = h.plates.iter().map(|p| (p.plate, until)).collect();
    for _ in 0..200 {
        h.evolve(1.0);
        if !h.joins.is_empty() {
            break;
        }
    }
    let j = h.joins.first().expect("the discs join");
    let hold = h
        .evolution
        .holds
        .iter()
        .find(|x| x.0 == j.plate)
        .map(|x| x.1);
    eprintln!(
        "join at {} Myr: plate {} holds until {hold:?}",
        j.time, j.plate
    );
    assert_eq!(hold, Some(until));
}

/// Review of this order (step 4, thin cells on the coasts): deposits smaller than a cell at a point
/// that drifts along one coast (half a cell per deposit, a tenth of a cell each) keep filling a cell
/// begun within the reach of a deposit (4 belt widths), so at most one cell per reach of the coast
/// drifted over stays unfinished (12 against the bound 14); nearest first alone began a new cell
/// whenever the point passed one (31 here; 140–230 per world at 500 Myr). The volume goes in whole.
#[test]
fn small_deposits_on_one_coast_finish_one_cell() {
    // a static continent where x > 0.3; its coast is the circle x = 0.3
    let mut h = hemispheres(5, 0.0, |_, x| {
        let land = x[0] > 0.3;
        crust(
            land,
            if land {
                41_000.0
            } else {
                NEW_OCEAN_CRUST_THICKNESS
            },
        )
    });
    let hm = h.margin_h();
    let a = h.grid.area.iter().sum::<f64>() / h.grid.len() as f64;
    let cell = hm * a;
    let v0 = h.continental_volume();
    let (n, v) = (70, 0.1 * cell);
    let step = 0.5 * a.sqrt() / 0.954;
    let mut most = 0;
    for i in 0..n {
        let t = 0.1 + step * i as f64;
        let y = [0.3, 0.954 * t.cos(), 0.954 * t.sin()];
        let p = (0..h.plates.len())
            .find(|&p| h.psi_at(p, y) < 0.0)
            .expect("a plate");
        let y = h.plates[p].to_plate(y);
        let left = h.accrete_to(p, y, v, None, hm, super::crust::Turn::Margin);
        assert_eq!(left, 0.0, "deposit {i}: crust left over");
        let unfinished = h
            .plates
            .iter()
            .flat_map(|p| p.crust.iter().flatten())
            .filter(|c| c.continental && c.rest.is_some_and(|r| c.thickness < r - 1.0))
            .count();
        most = most.max(unfinished);
    }
    let dv = h.continental_volume() - v0;
    eprintln!(
        "small deposits: {n} of {:.2} cell volumes drifting {:.2} cell each, most unfinished cells {most}, \
         volume {:.6} of the deposits",
        v / cell,
        step * 0.954 / a.sqrt(),
        dv / (n as f64 * v)
    );
    let bound =
        (step * 0.954 * n as f64 / (4.0 * h.rad(h.settings.belt_width_km))).ceil() as usize + 1;
    assert!(most <= bound, "{most} unfinished cells, bound {bound}");
    assert!((dv / (n as f64 * v) - 1.0).abs() < 1e-9);
}

/// Review of the step-4 fix: the preference for an unfinished cell does not reach across land. A
/// strip of continent two cells wide (0.30 < x < 0.38) with an unfinished cell on its west coast; a
/// deposit smaller than a cell on its east coast turns an east-coast cell and leaves the west one.
#[test]
fn unfinished_cell_across_a_narrow_continent_is_left() {
    let mut h = hemispheres(5, 0.0, |_, x| {
        let land = x[0] > 0.30 && x[0] < 0.38;
        crust(
            land,
            if land {
                41_000.0
            } else {
                NEW_OCEAN_CRUST_THICKNESS
            },
        )
    });
    let hm = h.margin_h();
    let unit = |v: V3| {
        let l = (v[0] * v[0] + v[1] * v[1] + v[2] * v[2]).sqrt();
        [v[0] / l, v[1] / l, v[2] / l]
    };
    let (west, east) = (unit([0.27, 0.6, 0.75]), unit([0.41, 0.6, 0.7]));
    let p = (0..h.plates.len())
        .find(|&p| h.psi_at(p, west) < 0.0)
        .expect("a plate");
    let kw = h.grid.nearest(west);
    {
        let c = h.plates[p].crust[kw].as_mut().expect("crust");
        assert!(!c.continental, "the west cell is sea floor");
        (c.continental, c.thickness, c.rest) = (true, 5000.0, Some(hm));
    }
    let cell = hm * h.grid.area[kw];
    let left = h.accrete_to(p, east, 0.3 * cell, None, hm, super::crust::Turn::Margin);
    assert_eq!(left, 0.0);
    let after = h.plates[p].crust[kw].expect("crust");
    assert_eq!(after.thickness, 5000.0, "the deposit crossed the continent");
}
