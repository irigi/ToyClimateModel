//! Tests of the owner's rulings 1 of question 113 (whole cells, held volume) and 2 of question 112
//! (sediment fills enclosed low cells first), [`super::pending`]:
//!
//! - deposits smaller than a cell drifting along one coast make no half-made cell after any
//!   deposit, and the cells and the held volume together gain exactly what was laid down (1e-9);
//!   the coast keeps one pool, less than a cell (owner's ruling of 2026-12-18, "#89 merged");
//! - a pool makes its cell at the place on the coast that received the most since the last cell;
//!   an entry whose coast is gone moves to its piece's nearest coast; one held in a pocket of plume
//!   sea floor closed by land (no cell there takes margin) walks over the land to the open coast;
//! - held volume follows its piece when the piece is cut, and passes to the piece over it when its
//!   piece is deleted, keeping its world point and volume; it is not taken across a continent;
//! - the decay's sediment fills an enclosed thin cell before it makes margin, and the volume of the
//!   cells and held plus what is eroded is the start's (1e-9).

use super::activity_tests::{crust, hemispheres};
use super::crust::Turn;
use super::*;
use crate::elevation::NEW_OCEAN_CRUST_THICKNESS;

/// A static continent where x > `x0` on two hemispheres (no decay, no margin, no arcs).
fn continent(x0: f64) -> Plates {
    hemispheres(5, 0.0, |_, x| {
        let land = x[0] > x0;
        crust(
            land,
            if land {
                41_000.0
            } else {
                NEW_OCEAN_CRUST_THICKNESS
            },
        )
    })
}

/// Continental cells inside their pieces.
fn cells(h: &Plates) -> usize {
    h.plates
        .iter()
        .flat_map(|pl| pl.crust.iter().zip(&pl.psi))
        .filter(|(c, s)| h.inside(**s) && c.is_some_and(|c| c.continental))
        .count()
}

fn held(h: &Plates) -> f64 {
    h.continental_volume() + h.pending_volume()
}

/// The coast x = 0.3 receives 70 deposits of a tenth of a margin cell, the point moving half a cell
/// along the coast each time (the case that left 31 unfinished cells before the ruling).
#[test]
fn small_deposits_make_only_whole_cells() {
    let mut h = continent(0.3);
    let hm = h.margin_h();
    let a = h.grid.area.iter().sum::<f64>() / h.grid.len() as f64;
    let cell = hm * a;
    let v0 = held(&h);
    let land0 = cells(&h);
    let (n, v) = (70, 0.1 * cell);
    let step = 0.5 * a.sqrt() / 0.954;
    for i in 0..n {
        let t = 0.1 + step * i as f64;
        let x = [0.3, 0.954 * t.cos(), 0.954 * t.sin()];
        let p = (0..h.plates.len())
            .find(|&p| h.psi_at(p, x) < 0.0)
            .expect("a plate");
        let y = h.plates[p].to_plate(x);
        let left = h.accrete_to(p, y, v, None, hm, Turn::Margin);
        assert_eq!(left, 0.0, "deposit {i}: crust left over");
        assert_eq!(h.half_made_cells(), 0, "deposit {i}: a half-made cell");
        let gained = (held(&h) - v0) / ((i + 1) as f64 * v);
        assert!((gained - 1.0).abs() < 1e-9, "deposit {i}: volume {gained}");
    }
    let land = cells(&h);
    eprintln!(
        "small deposits: {n} of {:.2} cell volumes, {} cells turned, {} entries holding {:.2} cell volumes",
        v / cell,
        land - land0,
        h.budget.pending.len(),
        h.pending_volume() / cell
    );
    assert!(land > land0, "no cell turned");
    // one coast, one pool (ruling of 2026-12-18, "#89 merged"): less than a cell held on it
    assert!(h.pending_volume() < cell, "a whole cell held on one coast");
}

/// A piece holding volume on both sides of a cut: each part goes with its half; then the half that
/// holds the northern part is deleted and its part passes to a kept piece, at the same world point.
#[test]
fn held_volume_follows_its_piece() {
    let mut h = continent(0.3);
    let unit = |v: V3| normalize(v);
    let (north, south) = (unit([0.2, 0.5, 0.6]), unit([0.2, 0.5, -0.6]));
    let p = (0..h.plates.len())
        .find(|&p| h.psi_at(p, north) < 0.0)
        .expect("a plate");
    let id = h.plates[p].id;
    for (x, v) in [(north, 1.0), (south, 2.0)] {
        let y = h.plates[p].to_plate(x);
        h.hold_pending(p, y, v);
    }
    let b = h.cut(p, |x| x[2]);
    let new = h.plates[b].id;
    let of = |h: &Plates, v: f64| *h.budget.pending.iter().find(|e| e.volume == v).unwrap();
    assert_eq!(
        of(&h, 1.0).piece,
        new,
        "the northern part goes with the northern half"
    );
    assert_eq!(of(&h, 2.0).piece, id, "the southern part stays");
    let keep: Vec<bool> = (0..h.plates.len()).map(|q| q != b).collect();
    let before = h.plates[b].to_world(of(&h, 1.0).at);
    h.rehome_pending(&keep);
    let e = of(&h, 1.0);
    let q = h.plates.iter().position(|pl| pl.id == e.piece).unwrap();
    assert_ne!(q, b);
    let after = h.plates[q].to_world(e.at);
    assert!((0..3).all(|i| (before[i] - after[i]).abs() < 1e-12));
    assert_eq!(h.pending_volume(), 3.0);
}

/// An interior cell at 25 km (its rest) among cells at 41 km, two cells from a belt at 60 km: the
/// decay's sediment fills it toward its neighbours before any goes to the coast.
#[test]
fn sediment_fills_an_enclosed_low_cell_first() {
    let mut h = continent(0.3);
    h.settings.belt_decay_myr = Some(50.0);
    h.settings.margin_share = 0.5;
    let x = normalize([0.8, 0.4, 0.3]);
    let p = (0..h.plates.len())
        .find(|&p| h.psi_at(p, x) < 0.0)
        .expect("a plate");
    let k = h.grid.nearest(h.plates[p].to_plate(x));
    let belt = {
        let ring: Vec<usize> = h.grid.neighbours[k].clone();
        let far = h.grid.neighbours[ring[0]]
            .iter()
            .copied()
            .find(|j| *j != k && !ring.contains(j))
            .unwrap();
        far
    };
    {
        let c = h.plates[p].crust[k].as_mut().unwrap();
        (c.thickness, c.rest) = (25_000.0, Some(25_000.0));
        let b = h.plates[p].crust[belt].as_mut().unwrap();
        b.thickness = 60_000.0;
    }
    let v0 = held(&h);
    let land0 = cells(&h);
    h.decay_belts(10.0);
    let c = h.plates[p].crust[k].unwrap();
    let land = cells(&h);
    eprintln!(
        "basin: 25 km cell now {:.0} m (rest {:?}), returned {:.3e}, eroded {:.3e}, cells turned {}",
        c.thickness,
        c.rest,
        h.budget.returned,
        h.budget.eroded,
        land - land0
    );
    assert!(c.thickness > 25_000.0, "the basin took nothing");
    assert_eq!(c.rest, Some(c.thickness));
    assert!(c.thickness <= 41_000.0 + 1e-6);
    assert_eq!(h.half_made_cells(), 0);
    let err = (held(&h) + h.budget.eroded - v0) / v0;
    assert!(err.abs() < 1e-9, "volume {err:e}");
}

/// Review: held volume is not taken across land. A strip of continent two cells wide (0.30 < x <
/// 0.38) holds 0.6 of a margin cell on its west coast; a deposit of 0.6 cell on its east coast
/// leaves the west entry (no cell turned there) and holds its own.
#[test]
fn held_volume_is_not_taken_across_a_continent() {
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
    let (west, east) = (normalize([0.27, 0.6, 0.75]), normalize([0.41, 0.6, 0.7]));
    let p = (0..h.plates.len())
        .find(|&p| h.psi_at(p, west) < 0.0 && h.psi_at(p, east) < 0.0)
        .expect("one plate under both");
    let cell = hm * h.grid.area[h.grid.nearest(west)];
    let y = h.plates[p].to_plate(west);
    h.hold_pending(p, y, 0.6 * cell);
    let v0 = held(&h);
    let y = h.plates[p].to_plate(east);
    let left = h.accrete_to(p, y, 0.6 * cell, None, hm, Turn::Margin);
    assert_eq!(left, 0.0);
    assert_eq!(h.budget.pending.len(), 2, "the west entry was taken");
    assert!(((held(&h) - v0) / (0.6 * cell) - 1.0).abs() < 1e-9);
}

/// Ruling of 2026-12-18 ("#89 merged"): six places along one coast, 60° apart, receive a tenth of
/// a cell each in turn, the fourth three tenths; the cell is made at the fourth, once the coast's
/// pool holds a whole cell, and what is left is held there.
#[test]
fn pool_makes_its_cell_where_most_arrived() {
    let mut h = continent(0.3);
    let hm = h.margin_h();
    let a = h.grid.area.iter().sum::<f64>() / h.grid.len() as f64;
    let cell = hm * a;
    let place = |i: usize| {
        let t = i as f64 * std::f64::consts::PI / 3.0;
        [0.3, 0.954 * t.cos(), 0.954 * t.sin()]
    };
    let v0 = held(&h);
    let land0 = cells(&h);
    let mut laid = 0.0;
    let mut made = None;
    'outer: for _ in 0..10 {
        for i in 0..6 {
            let x = place(i);
            let p = (0..h.plates.len())
                .find(|&p| h.psi_at(p, x) < 0.0)
                .expect("a plate");
            let v = if i == 3 { 0.3 * cell } else { 0.1 * cell };
            let before: Vec<Option<PlateCrust>> = h.plates[p].crust.clone();
            let left = h.accrete_to(p, h.plates[p].to_plate(x), v, None, hm, Turn::Margin);
            assert_eq!(left, 0.0);
            laid += v;
            assert_eq!(h.half_made_cells(), 0);
            if cells(&h) > land0 {
                let k = (0..h.grid.len())
                    .find(|&k| {
                        h.plates[p].crust[k].is_some_and(|c| c.continental)
                            && before[k].is_some_and(|c| !c.continental)
                    })
                    .expect("the new cell");
                made = Some(h.plates[p].to_world(h.grid.pos[k]));
                break 'outer;
            }
        }
    }
    let x = made.expect("a cell was made");
    let d = edge::angle(x, normalize(place(3)));
    eprintln!(
        "pool: cell made {:.3} rad from the place that received most (cell size {:.3}); {} entries left",
        d,
        a.sqrt(),
        h.budget.pending.len()
    );
    assert!(d < 1.5 * a.sqrt(), "cell made {d} rad from the place");
    assert!(((held(&h) - v0) / laid - 1.0).abs() < 1e-9);
}

/// An entry held far out at sea (its coast gone) moves to its piece's nearest coast cell over the sea
/// at the next settling, keeping its volume; one at a coast cell stays where it is.
#[test]
fn orphaned_entry_moves_to_the_nearest_coast() {
    let mut h = continent(0.3);
    let sea = normalize([-0.9, 0.3, 0.3]);
    let shore = [0.3, 0.954 * 0.3f64.cos(), 0.954 * 0.3f64.sin()];
    let p = (0..h.plates.len())
        .find(|&p| h.psi_at(p, sea) < 0.0 && h.psi_at(p, shore) < 0.0)
        .expect("one plate under both");
    let (ys, yc) = (h.plates[p].to_plate(sea), h.plates[p].to_plate(shore));
    let kc = h.coast_by_sea(p, h.grid.nearest(yc)).expect("a coast");
    h.hold_pending(p, ys, 0.01);
    h.hold_pending(p, h.grid.pos[kc], 0.02);
    h.settle_pending();
    let far = h.budget.pending.iter().find(|e| e.volume == 0.01).unwrap();
    let n = h.grid.nearest(far.at);
    let land = |k: usize| h.plates[p].crust[k].is_some_and(|c| c.continental);
    assert!(
        h.grid.neighbours[n].iter().any(|&j| land(j)),
        "the orphan is not on a coast"
    );
    let near = h.budget.pending.iter().find(|e| e.volume == 0.02).unwrap();
    assert_eq!(near.at, h.grid.pos[kc]);
    assert_eq!(h.pending_volume(), 0.03);
}

/// A pocket of plume sea floor closed by land (27 km, none of its coast takes margin) holding three
/// cells' worth (world 5 held 46 so at 500 Myr): the pocket stays sea floor, and the volume walks
/// over the land to the open coast, where it makes cells; the volume is kept (1e-9).
#[test]
fn closed_pocket_walks_out_to_the_open_coast() {
    let mut h = continent(0.3);
    let hm = h.margin_h();
    let x = normalize([0.9, 0.3, 0.3]);
    let p = (0..h.plates.len())
        .find(|&p| h.psi_at(p, x) < 0.0)
        .expect("a piece");
    let k = h.grid.nearest(h.plates[p].to_plate(x));
    let land = |h: &Plates, j: usize| {
        h.inside(h.plates[p].psi[j]) && h.plates[p].crust[j].is_some_and(|c| c.continental)
    };
    assert!(
        h.grid.neighbours[k].iter().all(|&j| land(&h, j)),
        "not closed"
    );
    let plume = 19_900.0;
    h.plates[p].crust[k] = Some(PlateCrust {
        plume,
        ..crust(false, NEW_OCEAN_CRUST_THICKNESS + plume)
    });
    assert!(!h.takes_margin(&h.plates[p].crust[k].unwrap(), hm));
    let cell = hm * h.grid.area[k];
    let v0 = held(&h);
    h.hold_pending(p, h.grid.pos[k], 3.0 * cell);
    h.settle_pending();
    assert!(
        !h.plates[p].crust[k].unwrap().continental,
        "the pocket turned"
    );
    let on_land = h
        .budget
        .pending
        .iter()
        .filter(|e| land(&h, h.grid.nearest(e.at)))
        .count();
    assert_eq!(on_land, 0, "held on land");
    assert!(
        h.pending_volume() < cell,
        "held {}",
        h.pending_volume() / cell
    );
    assert_eq!(h.half_made_cells(), 0);
    assert!((held(&h) - v0 - 3.0 * cell).abs() < 1e-9 * v0);
}

/// Review: a piece with no land (land only where y > 0.5, on the other piece) receives 20 deposits of
/// 0.15 cell near one point: they pool in its open sea and make whole cells (the first where a
/// deposit fell short, the rest on the coast it then has); no half-made cell, held < one cell,
/// volume to 1e-9.
#[test]
fn landless_piece_pools_its_deposits() {
    let mut h = hemispheres(5, 0.0, |_, x| {
        let land = x[1] > 0.5;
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
    let x = normalize([0.6, -0.7, 0.3]);
    let p = (0..h.plates.len())
        .find(|&p| h.psi_at(p, x) < 0.0)
        .expect("a piece");
    let own_land = |h: &Plates| {
        h.plates[p]
            .crust
            .iter()
            .zip(&h.plates[p].psi)
            .filter(|(c, s)| h.inside(**s) && c.is_some_and(|c| c.continental))
            .count()
    };
    assert_eq!(own_land(&h), 0);
    let (v0, n, v) = (held(&h), 20, 0.15 * cell);
    for i in 0..n {
        let left = h.accrete_to(p, h.plates[p].to_plate(x), v, None, hm, Turn::Arc);
        assert_eq!(left, 0.0);
        h.settle_pending();
        assert_eq!(h.half_made_cells(), 0, "deposit {i}: a half-made cell");
    }
    assert!(own_land(&h) >= 2, "{} cells made", own_land(&h));
    assert!(
        h.pending_volume() < cell,
        "held {}",
        h.pending_volume() / cell
    );
    assert!((held(&h) - v0 - n as f64 * v).abs() < 1e-9 * v0);
}
