//! Tests of the owner's rulings 1 of question 113 (whole cells, held volume) and 2 of question 112
//! (sediment fills enclosed low cells first), [`super::pending`]:
//!
//! - deposits smaller than a cell drifting along one coast make no half-made cell after any
//!   deposit, and the cells and the held volume together gain exactly what was laid down (1e-9);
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
