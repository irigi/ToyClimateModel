//! Tests of the hotspots (design 5.7, ruling 7 of question 107):
//!
//! - (a) a hotspot under a plate turning at a constant rate leaves a chain: the cell that took crust
//!   at time t lies, at the end T, where the plate carried the hotspot's point in T − t, within a
//!   cell; the age of the sea floor (`made`) is not changed;
//! - (b) the crust made is the sourced rates times the time, to 1e-9, all of it kept (on ocean as
//!   `PlateCrust::plume`, on continents as the budget's `plume`, row 10 to 1e-9);
//! - (c) plume crust on a cell that turns continental is booked as `plume`, not as arc;
//! - (d) sea floor with no crust beyond 7.1 km stands at the depth–age law.

use super::edge::angle;
use super::tests::run;
use super::*;
use crate::elevation::{depth_age, ocean_elevation, NEW_OCEAN_CRUST_THICKNESS};

const Y: V3 = [0.0, 1.0, 0.0];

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

/// Two hemispheres split at the plane y = 0, both turning about y at `w`: the split stays where it
/// is, nothing opens or closes. Plate 0 (y > 0) is sea floor, plate 1 continent 35 km thick.
fn turning(level: usize, w: f64) -> Plates {
    let mut h = Plates::new(
        Icosphere::new(level),
        &[(Y, w), (Y, w)],
        |p, x| if p == 0 { x[1] } else { -x[1] },
        |p, _| {
            if p == 0 {
                crust(false, NEW_OCEAN_CRUST_THICKNESS)
            } else {
                crust(true, 35_000.0)
            }
        },
        2,
    );
    h.settings.belt_decay_myr = None;
    h.settings.margin_share = 0.0;
    h.settings.arc_yield_m = 0.0;
    h
}

#[test]
fn hotspots_leave_a_chain_and_keep_their_volume() {
    let w = 0.005;
    let mut h = turning(5, w);
    let ocean = normalize([1.0, 1.0, 0.0]);
    let land = normalize([1.0, -1.0, 0.2]);
    h.evolution.hotspots = vec![ocean, land];
    // rates small enough that no cell reaches h_max under this slow plate (the sourced 1.1 km³/a from
    // one hotspot would; that crust is booked as capped)
    h.settings.plume_ocean_km3_per_yr = 0.02;
    h.settings.plume_continent_km3_per_yr = 0.01;
    let (dt, steps) = (1.0, 60);
    // the cell of plate 0 above the ocean hotspot after each step (the crust is added at the end of
    // the step, after the motion), and the time
    let mut chain = Vec::new();
    let mut ok_cover = 0;
    for _ in 0..steps {
        run("hotspots", &mut h, dt, 1);
        let q = (0..h.plates.len())
            .find(|&q| h.psi_at(q, ocean) < 0.0)
            .expect("piece");
        ok_cover += usize::from(q == 0);
        chain.push((h.grid.nearest(h.plates[q].to_plate(ocean)), h.time));
    }
    assert_eq!(ok_cover, steps, "the ocean hotspot left plate 0");
    let t_end = h.time;
    let r_m = h.settings.radius_km * 1e3;
    let per = 1e9 * 1e6 / (r_m * r_m);
    let made =
        (h.settings.plume_ocean_km3_per_yr + h.settings.plume_continent_km3_per_yr) * per * t_end;
    let b = &h.budget;
    // (b): made and kept
    let on_ocean: f64 = (0..h.grid.len())
        .filter_map(|k| h.plates[0].crust[k].map(|c| c.plume * h.grid.area[k]))
        .sum();
    eprintln!(
        "hotspots: made {:.6e} vs {made:.6e} sr·m, on ocean {on_ocean:.6e}, continental plume {:.6e}, \
         capped {:.1e}",
        b.plume_made, b.plume, b.plume_capped
    );
    assert!((b.plume_made / made - 1.0).abs() < 1e-9);
    assert!(b.plume_capped == 0.0);
    let ocean_rate = h.settings.plume_ocean_km3_per_yr * per * t_end;
    assert!((on_ocean / ocean_rate - 1.0).abs() < 1e-9);
    assert!((b.plume + on_ocean - made).abs() / made < 1e-9);
    assert!(h.budget_error().abs() < 1e-9);
    // (a): each cell of the chain is where the plate carried the hotspot's point, within a cell
    let spacing = (4.0 * std::f64::consts::PI / h.grid.len() as f64).sqrt();
    let mut worst = 0.0f64;
    for &(k, t) in &chain {
        let at = h.plates[0].to_world(h.grid.pos[k]);
        let expect = rotate(Y, w * (t_end - t), ocean);
        worst = worst.max(angle(at, expect));
        assert!(h.plates[0].crust[k].is_some_and(|c| c.plume > 0.0));
    }
    eprintln!(
        "hotspots: chain of {} cells over {:.3} rad, worst {worst:.4} rad (spacing {spacing:.4})",
        chain.len(),
        w * t_end
    );
    assert!(worst < spacing, "{worst} vs {spacing}");
    // only the chain's cells carry plume crust
    let on: Vec<usize> = chain.iter().map(|c| c.0).collect();
    assert!((0..h.grid.len())
        .all(|k| on.contains(&k) || h.plates[0].crust[k].is_none_or(|c| c.plume == 0.0)));
    for pl in &h.plates {
        assert!(pl.crust.iter().flatten().all(|c| c.made == -100.0));
    }
}

/// (c): an ocean cell carrying 3 km beyond 7.1 km, 2 km of it plume crust, turned by a margin:
/// 2 km are booked as `plume`, 1 km as `arc`.
#[test]
fn plume_crust_turned_is_booked_as_plume() {
    let mut h = turning(4, 0.0);
    let k = (0..h.grid.len())
        .find(|&k| h.inside(h.plates[0].psi[k]))
        .expect("an ocean cell");
    let c = h.plates[0].crust[k].as_mut().expect("crust");
    c.thickness = NEW_OCEAN_CRUST_THICKNESS + 3000.0;
    c.plume = 2000.0;
    h.strip_ocean(0, k);
    let a = h.grid.area[k];
    let b = &h.budget;
    assert!((b.plume - 2000.0 * a).abs() < 1e-9 * a);
    assert!((b.arc - 1000.0 * a).abs() < 1e-9 * a);
    let c = h.plates[0].crust[k].expect("crust");
    assert!(c.plume == 0.0 && (c.thickness - 3000.0).abs() < 1e-9);
}

/// (c′) an arc that turns a plume-bearing ocean cell books the plume crust as `plume` and only the rest
/// as turned and arc; row 10 to 1e-9.
#[test]
fn arc_turning_plume_crust_books_plume() {
    let mut h = turning(4, 0.0);
    for c in h.plates[0].crust.iter_mut().flatten() {
        c.thickness = NEW_OCEAN_CRUST_THICKNESS + 2000.0;
        c.plume = 2000.0;
    }
    let hc = h.settings.margin_thickness * h.budget.reference_thickness;
    h.settings.arc_yield_m = hc;
    let x = h.plates[0].to_world(normalize([1.0, 1.0, 0.0]));
    h.arc(0, x, h.grid.area[0]);
    let turned: Vec<usize> = (0..h.grid.len())
        .filter(|&k| h.plates[0].crust[k].is_some_and(|c| c.continental))
        .collect();
    assert_eq!(turned.len(), 1);
    let k = turned[0];
    let (a, c) = (h.grid.area[k], h.plates[0].crust[k].expect("crust"));
    let b = &h.budget;
    assert!((b.plume - 2000.0 * a).abs() < 1e-9 * a);
    assert!(c.plume == 0.0);
    assert!(((b.plume + b.turned + b.arc) - c.thickness * a).abs() < 1e-9 * c.thickness * a);
    assert!(h.budget_error().abs() < 1e-9);
}

/// (e) sea floor that goes under: its plume crust sinks (`plume_sunk`), and only the arc magma beside
/// it is carried to the arc (accreted or sunk).
#[test]
fn plume_crust_sinks_and_is_no_arc_magma() {
    let z = [0.0, 0.0, 1.0];
    let mut h = Plates::new(
        Icosphere::new(5),
        &[(z, 0.02), (z, -0.02)],
        |p, x| if p == 0 { x[1] } else { -x[1] },
        |p, x| {
            if p == 0 && x[0] < -0.9 {
                crust(true, 41_000.0)
            } else if p == 1 {
                PlateCrust {
                    plume: 1000.0,
                    ..crust(false, NEW_OCEAN_CRUST_THICKNESS + 3000.0)
                }
            } else {
                crust(false, NEW_OCEAN_CRUST_THICKNESS)
            }
        },
        2,
    );
    h.settings.belt_decay_myr = None;
    h.settings.margin_share = 0.0;
    h.settings.arc_yield_m = 0.0;
    run("plume sinks", &mut h, 0.5, 60);
    let b = &h.budget;
    // 2 km of arc magma and 1 km of plume crust on every sunk cell
    let carried = 2000.0 * b.arc_area;
    eprintln!(
        "plume sinks: sunk {:.4e}, arc magma carried {carried:.4e} (accreted {:.4e}, sunk {:.4e})",
        b.plume_sunk, b.arc_accreted, b.arc_sunk
    );
    assert!((b.plume_sunk / (1000.0 * b.arc_area) - 1.0).abs() < 1e-9);
    assert!(((b.arc_accreted + b.arc_sunk) / carried - 1.0).abs() < 1e-9);
    assert!(b.plume == 0.0 && h.budget_error().abs() < 1e-9);
}

/// (f) with the sourced rates over a slow plate, no sea floor stands above continental crust at h_max.
#[test]
fn plume_sea_floor_stays_below_the_highest_continent() {
    let mut h = turning(5, 0.002);
    h.evolution.hotspots = vec![normalize([1.0, 1.0, 0.0])];
    run("plume cap", &mut h, 1.0, 30);
    let top = crate::elevation::continental_elevation(h.settings.max_thickness_m);
    let m = h.moment_at_datum();
    let high = (0..h.grid.len())
        .filter(|&w| !m.continental[w])
        .map(|w| m.elevation[w])
        .fold(f64::MIN, f64::max);
    let b = &h.budget;
    eprintln!(
        "plume cap: highest sea floor {high:.0} m (datum) vs {top:.0}, capped {:.3} of made",
        b.plume_capped / b.plume_made
    );
    assert!(b.plume_capped > 0.0);
    assert!(high <= top + 1e-6);
}

/// (d): new crust is the depth–age law; thicker crust stands higher, never above the datum by more
/// than its part above the datum allows.
#[test]
fn ocean_elevation_is_the_depth_law_for_new_crust() {
    for t in [0.0, 10.0, 80.0, 200.0] {
        assert_eq!(ocean_elevation(t, NEW_OCEAN_CRUST_THICKNESS), -depth_age(t));
        let mut last = -depth_age(t);
        for extra in [1000.0, 5000.0, 20_000.0, 40_000.0] {
            let e = ocean_elevation(t, NEW_OCEAN_CRUST_THICKNESS + extra);
            assert!(e > last && e < extra);
            last = e;
        }
    }
}
