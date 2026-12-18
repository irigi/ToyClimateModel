//! Collision, mountain belts and their decay (design 5.2, 5.3), and row 10. Written before the code
//! (2026-12-17). Every run checks row 9 and the crust budget (to 1e-9 relative) at every step
//! (`tests::run`).
//!
//! - `two_discs_collide`: two continental discs (radius 20°, 35 km) on two plates that close at
//!   2 ω across an ocean. (a) Row 10: the continental volume + eroded − turned stays the start's to
//!   1e-9 at every step (*changed 2026-12-17*, owner's ruling 3: crust beyond 4 W_belt becomes new
//!   margin, booked as `turned`). (b) They are joined; from the step after the join no crust moves
//!   between pieces. (c) The thickest crust lies within W_belt (plus one cell) of the suture and
//!   never above h_max. (d) The join happens within one step of the time at which the shortening
//!   reaches S_join, the shortening integrated by the test from each step's contact under ruling
//!   2: dt × (closing speed summed over the continental contact) / (cells of the whole converging
//!   edge); and the edge's cell count agrees with one counted from the geometry (cells of both
//!   pieces within half an edge inside their edges on the converging side) within a factor 1.6.
//! - `belts_decay` (5.3 a, b): crust 60 km thick on a plate at rest, h_ref the start's mean: after
//!   one τ (the default and 150 Myr) the excess is 1/e of the start's to 1e-12 relative with dt = 1
//!   and dt = 5 Myr; volume +
//!   eroded is the start's to 1e-9 (the budget).
//! - `row_10_over_1_gyr`: eight wandering plates with continents (level 4), 1000 Myr: the budget
//!   closes to 1e-9 at every tenth step and at the end; collisions and joins happen.

use super::edge::angle;
use super::tests::{check_cover, run, wandering_plates, CoverRange, CAP_N, Z};
use super::*;
use std::f64::consts::PI;

#[test]
fn two_discs_collide() {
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
            let land = super::edge::angle(x, c) < radius;
            PlateCrust {
                continental: land,
                thickness: if land { 35_000.0 } else { 7100.0 },
                made: -100.0 - p as f64,
                belt: None,
                rest: None,
                under: None,
                plume: 0.0,
            }
        },
        2,
    );
    let s = h.settings.clone();
    let v0 = h.continental_volume();
    let (mut contact, mut joined) = (None, None);
    let mut moved_after_join = 0.0;
    let (mut short, mut expect) = (0.0, None);
    let (mut lo, mut hi) = (f64::MAX, 0.0f64);
    for _ in 0..200 {
        let before = h.budget.collision_volume;
        run("two discs", &mut h, dt, 1);
        // (a) row 10, written out
        let v = h.continental_volume() + h.pending_volume() + h.budget.eroded
            - h.budget.turned
            - h.budget.arc;
        assert!((v / v0 - 1.0).abs() < 1e-9, "t {}: {v} vs {v0}", h.time);
        // (d) the shortening of ruling 2, integrated here
        if joined.is_none() {
            for &(_, all, sum) in &h.last_contact {
                // the edge count checked from the geometry: cells of either piece within half an
                // edge inside its edge on the converging side (x > 0) under the other plate, a band
                // one edge wide, as the rule's band of half an edge on each side of the new edge
                let e = h.grid.max_edge();
                let geo = (0..2)
                    .map(|p| {
                        let pl = &h.plates[p];
                        (0..h.grid.len())
                            .filter(|&k| {
                                let x = pl.to_world(h.grid.pos[k]);
                                h.inside(pl.psi[k])
                                    && pl.psi[k] >= -0.5 * e
                                    && x[0] > 0.0
                                    && h.psi_at(1 - p, x) < 0.5 * e
                            })
                            .count()
                    })
                    .sum::<usize>() as f64;
                let ratio = all as f64 / geo;
                (lo, hi) = (lo.min(ratio), hi.max(ratio));
                short += dt * sum / all as f64 * s.radius_km;
            }
            if expect.is_none() && short >= s.join_shortening_km {
                expect = Some(h.time);
            }
        }
        if contact.is_none() && !h.shortening.is_empty() {
            contact = Some(h.time);
        }
        if let Some(tj) = joined {
            if h.time > tj + dt {
                moved_after_join += h.budget.collision_volume - before;
            }
        } else if !h.joins.is_empty() {
            joined = Some(h.time);
        }
        // (c) never above h_max
        for pl in &h.plates {
            for c in pl.crust.iter().flatten() {
                assert!(c.thickness <= s.max_thickness_m * (1.0 + 1e-12));
            }
        }
    }
    let (tc, tj) = (contact.expect("contact"), joined.expect("join"));
    let expect = expect.expect("shortening reaches S_join");
    eprintln!(
        "two discs: converging edge, cells counted by the rule / from the geometry {lo:.2}–{hi:.2}"
    );
    assert!(lo > 0.6 && hi < 1.6, "edge count off: {lo}–{hi}");
    eprintln!(
        "two discs: contact at {tc} Myr, joined at {tj} Myr (expected {expect:.2}); {:?}; moved {:.3e} of \
         the volume, eroded {:.3e}, turned {:.3e}",
        h.joins,
        h.budget.collision_volume / v0,
        h.budget.eroded / v0,
        h.budget.turned / v0
    );
    assert!((tj - expect).abs() <= dt, "join at {tj}, expected {expect}");
    assert_eq!(h.budget.over_max_thickness, 0);
    // (b) nothing moves once joined
    assert_eq!(moved_after_join, 0.0);
    // (c) the thickest crust near the suture: within W_belt + one cell of the other piece's edge
    let (mut best, mut at_best) = (0.0, (0, 0));
    for (p, pl) in h.plates.iter().enumerate() {
        for (k, c) in pl.crust.iter().enumerate() {
            if let Some(c) = c.filter(|c| c.continental && h.inside(pl.psi[k])) {
                if c.thickness > best {
                    (best, at_best) = (c.thickness, (p, k));
                }
            }
        }
    }
    let (p, k) = at_best;
    let x = h.plates[p].to_world(h.grid.pos[k]);
    let d = h.psi_at(1 - p, x).abs();
    let wb = s.belt_width_km / s.radius_km;
    eprintln!(
        "two discs: thickest {best:.0} m at {:.0} km from the suture",
        d * s.radius_km
    );
    assert!(best > 35_000.0);
    assert!(d <= wb + h.grid.max_edge(), "{d} > {wb}");
}

#[test]
fn belts_decay() {
    // the default τ and another; both whole multiples of the steps
    for (tau, dt) in [
        (None, 1.0),
        (None, 5.0),
        (Some(150.0), 1.0),
        (Some(150.0), 5.0),
    ] {
        let mut h = Plates::new(
            Icosphere::new(4),
            &[(Z, 0.0), (Z, 0.0)],
            |p, x| {
                let s = x[0] + 0.1 * x[1] + 0.05 * x[2];
                if p == 0 {
                    s
                } else {
                    -s
                }
            },
            |_, x| PlateCrust {
                continental: x[2] > 0.3,
                thickness: if x[2] > 0.8 { 60_000.0 } else { 35_000.0 },
                made: -100.0,
                belt: None,
                rest: None,
                under: None,
                plume: 0.0,
            },
            1,
        );
        if let Some(t) = tau {
            h.settings.belt_decay_myr = Some(t);
        }
        let tau = h.settings.belt_decay_myr.unwrap();
        let href = h.budget.reference_thickness;
        let (p, k) = (0..2)
            .flat_map(|p| (0..h.grid.len()).map(move |k| (p, k)))
            .find(|&(p, k)| {
                h.inside(h.plates[p].psi[k])
                    && h.plates[p].crust[k].is_some_and(|c| c.thickness == 60_000.0)
            })
            .unwrap();
        let excess0 = 60_000.0 - href;
        run("belts decay", &mut h, dt, (tau / dt).round() as usize);
        let excess = h.plates[p].crust[k].unwrap().thickness - href;
        let ratio = excess / excess0;
        eprintln!(
            "5.3: tau {tau}, dt {dt}: h_ref {href:.0} m, excess after one tau {ratio:.15} (1/e {:.15})",
            (-1f64).exp()
        );
        assert!((ratio / (-1f64).exp() - 1.0).abs() < 1e-12);
        assert!(h.budget.eroded > 0.0);
    }
}

#[test]
fn row_10_over_1_gyr() {
    let h = wandering_plates(11, 4, 2, 1000.0, 2.0);
    eprintln!(
        "row 10, 1 Gyr: budget error {:.2e}; moved by collisions {:.3} of the start's volume, eroded \
         {:.3}, turned {:.2e}; {} joins; {} pieces; deposits past h_max {}",
        h.budget_error(),
        h.budget.collision_volume / h.budget.continental_start,
        h.budget.eroded / h.budget.continental_start,
        h.budget.turned / h.budget.continental_start,
        h.joins.len(),
        h.plates.len(),
        h.budget.over_max_thickness
    );
    eprintln!(
        "row 10, 1 Gyr: ocean cells enclosed by continent at sutures {}",
        h.enclosed_ocean_cells()
    );
    assert!(h.budget_error().abs() < 1e-9);
    assert!(h.budget.collision_volume > 0.0);
    let m = h.moment();
    let land: f64 = (0..h.grid.len())
        .filter(|&w| m.continental[w])
        .map(|w| h.grid.area[w])
        .sum();
    eprintln!(
        "row 10, 1 Gyr: continental area {:.3} of the sphere",
        land / CAP_N
    );
}

/// Sutures stay where they are (design 5.1) and row 9 holds over 1 Gyr on seeds not used while the
/// suture rule was written. A cell counts as suture cell when the edge of its piece is within one
/// cell edge and every piece of another plate is out of reach (3 edges); the first step after a
/// change of the pieces or joins, in which the two readings of the suture settle, is counted apart.
#[test]
#[ignore = "ten histories of 1 Gyr, a minute or two"]
fn sutures_stay_over_1_gyr() {
    let (mut seen, mut flips, mut settled) = (0usize, 0usize, 0usize);
    for seed in 101..111 {
        let mut rng = crate::grid::Rng::new(seed);
        let centres: Vec<V3> = (0..8).map(|_| rng.unit_vector()).collect();
        let land: Vec<V3> = (0..5).map(|_| rng.unit_vector()).collect();
        let mut h = Plates::new(
            crate::grid::Icosphere::new(4),
            &[([0.0, 0.0, 1.0], 0.0); 8],
            |p, x| dot(centres[p], x),
            |_, x| PlateCrust {
                continental: land.iter().any(|&c| angle(x, c) < 0.45),
                // ocean crust of the new-crust thickness (only crust thinner than h_ref
                // becomes new margin, owner's ruling 3)
                thickness: if land.iter().any(|&c| angle(x, c) < 0.45) {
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
        let (mut gap, mut lap) = (0.0f64, 0.0f64);
        let mut cover = CoverRange::default();
        let (mut s0, mut f0) = (0usize, 0usize);
        for s in 0..500 {
            if s % 25 == 0 {
                for p in 0..8 {
                    let pole = rng.unit_vector();
                    h.set_motion(p, pole, 0.002 + 0.010 * rng.uniform());
                }
            }
            let before: Vec<(u64, Vec<f64>)> =
                h.plates.iter().map(|p| (p.id, p.psi.clone())).collect();
            let joins = h.joins.len();
            let fresh = h.joins.last().is_some_and(|j| j.time > h.time - 4.0);
            let mut sut: Vec<(usize, usize)> = Vec::new();
            for p in 0..h.plates.len() {
                for k in 0..h.grid.len() {
                    if h.plates[p].psi[k].abs() > h.grid.max_edge() {
                        continue;
                    }
                    let x = h.plates[p].to_world(h.grid.pos[k]);
                    let alone = (0..h.plates.len()).all(|q| {
                        h.plates[q].plate == h.plates[p].plate || h.psi_at(q, x) >= 0.99 * h.band()
                    });
                    if alone {
                        sut.push((p, k));
                    }
                }
            }
            h.step(2.0);
            let same = h.joins.len() == joins
                && h.plates.len() == before.len()
                && h.plates.iter().zip(&before).all(|(a, b)| a.id == b.0);
            if same {
                let f = sut
                    .iter()
                    .filter(|&&(p, k)| h.inside(before[p].1[k]) != h.inside(h.plates[p].psi[k]))
                    .count();
                if fresh {
                    settled += f;
                } else {
                    s0 += sut.len();
                    f0 += f;
                }
            }
            if s % 5 == 4 {
                let (_, g, l, c) = check_cover(&h);
                (gap, lap) = (gap.max(g), lap.max(l));
                cover.add(&c);
            }
        }
        let sliver = h.enclosed_ocean_cells();
        eprintln!("seed {seed}: gap {gap:.3} overlap {lap:.3}; {cover}; {} joins, {} pieces; suture cells x steps {s0}, flips {f0}; ocean cells enclosed by continent {sliver}", h.joins.len(), h.plates.len());
        seen += s0;
        flips += f0;
    }
    eprintln!("sutures: {flips} flips in {seen} suture cells x steps; while settling {settled}");
    assert!(seen > 100_000, "too few sutures to judge");
    // measured: 5 flips in 3.0 million (PR C); 1 flip in 1.8 million (PR E1, rulings 1-3: later joins)
    assert!(flips * 100_000 < seen, "sutures creep");
}

/// Figures of one collision (PR C checkpoint): the two discs of `two_discs_collide` written as CSV
/// before contact (40 Myr), during it (55 Myr) and after the join with decay (120 Myr), to the
/// folder in `P10_FIGURE_DIR` (default the system's temporary folder). `tools/p10_plates_plot.py`
/// draws them.
#[test]
#[ignore = "writes CSV files for figures"]
fn record_one_collision() {
    let dir = std::env::var("P10_FIGURE_DIR")
        .map(std::path::PathBuf::from)
        .unwrap_or_else(|_| std::env::temp_dir());
    let deg = PI / 180.0;
    let at = |lon: f64| [(lon * deg).cos(), (lon * deg).sin(), 0.0];
    let (ca, cb) = (at(-50.0), at(50.0));
    let w = 0.01;
    let mut h = Plates::new(
        Icosphere::new(5),
        &[(Z, w), (Z, -w)],
        |p, x| if p == 0 { -x[1] } else { x[1] },
        |p, x| {
            let c = if p == 0 { ca } else { cb };
            let land = super::edge::angle(x, c) < 20.0 * deg;
            PlateCrust {
                continental: land,
                thickness: if land { 35_000.0 } else { 7100.0 },
                made: -100.0 - p as f64,
                belt: None,
                rest: None,
                under: None,
                plume: 0.0,
            }
        },
        2,
    );
    let v0 = h.continental_volume();
    for (t, name) in [(40.0, "before"), (55.0, "during"), (120.0, "after")] {
        while h.time < t - 1e-9 {
            h.step(1.0);
        }
        let m = h.moment();
        let path = dir.join(format!("p10_collision_{name}.csv"));
        h.write_moment_csv(&m, &path).unwrap();
        let top = m.thickness.iter().copied().fold(0.0, f64::max);
        eprintln!(
            "collision {name}, {} Myr: {} pieces, {} joins, thickest {top:.0} m, highest {:.0} m, \
             sea level {:.0} m, budget error {:.1e} -> {}",
            h.time,
            h.plates.len(),
            h.joins.len(),
            m.elevation.iter().copied().fold(f64::MIN, f64::max),
            m.sea_level,
            (h.continental_volume() + h.pending_volume() + h.budget.eroded) / v0 - 1.0,
            path.display()
        );
    }
}

/// Review of PR C: a lone piece still decays (the step returns early with one piece), and a save
/// from before the belts (no h_ref) decays toward the continents' present mean, not toward 0.
#[test]
fn decay_alone_and_after_an_old_save() {
    let mut h = Plates::new(
        Icosphere::new(3),
        &[(Z, 0.01)],
        |_, _| 1.0,
        |_, x| PlateCrust {
            continental: x[2] > 0.0,
            thickness: if x[2] > 0.5 { 60_000.0 } else { 35_000.0 },
            made: -10.0,
            belt: None,
            rest: None,
            under: None,
            plume: 0.0,
        },
        1,
    );
    let href = h.budget.reference_thickness;
    let top = |h: &Plates| {
        h.plates[0]
            .crust
            .iter()
            .flatten()
            .map(|c| c.thickness)
            .fold(0.0, f64::max)
    };
    let before = top(&h);
    h.step(10.0);
    let tau = h.settings.belt_decay_myr.unwrap();
    let want = href + (before - href) * (-10.0 / tau).exp();
    eprintln!(
        "lone piece: thickest {before:.0} -> {:.0} m (expected {want:.0})",
        top(&h)
    );
    assert!((top(&h) - want).abs() < 1e-6 * want);
    // an old save: no reference thickness
    let mut s = serde_json::to_value(h.save()).unwrap();
    s["budget"]["reference_thickness"] = 0.0.into();
    let old = Plates::load(serde_json::from_value(s).unwrap(), 1);
    let mean = old.mean_continental_thickness();
    assert!(mean > 30_000.0);
    assert_eq!(old.budget.reference_thickness, mean);
}

/// Review of PR E1: ocean crust as thick as h_ref never becomes margin (it would turn continental
/// and take no volume, so that every ocean cell would turn). The two discs of `two_discs_collide`
/// on 35 km ocean crust: no cell of that old ocean turns continental (counted by its time of making,
/// −100 or −101 Myr); what the belt cannot take goes to new 7.1 km sea floor made at the ridge (its
/// ocean crust not counted, owner's ruling 4 of question 107), and
/// nothing passes h_max; the budget closes (checked at every step by `run`).
#[test]
fn ocean_as_thick_as_h_ref_takes_no_margin() {
    let deg = PI / 180.0;
    let at = |lon: f64| [(lon * deg).cos(), (lon * deg).sin(), 0.0];
    let (ca, cb) = (at(-50.0), at(50.0));
    let w = 0.01;
    let mut h = Plates::new(
        Icosphere::new(5),
        &[(Z, w), (Z, -w)],
        |p, x| if p == 0 { -x[1] } else { x[1] },
        |p, x| PlateCrust {
            continental: super::edge::angle(x, if p == 0 { ca } else { cb }) < 20.0 * deg,
            thickness: 35_000.0,
            made: -100.0 - p as f64,
            belt: None,
            rest: None,
            under: None,
            plume: 0.0,
        },
        2,
    );
    let old_land = |h: &Plates| -> usize {
        h.plates
            .iter()
            .flat_map(|p| p.crust.iter().flatten())
            .filter(|c| c.continental && c.made < 0.0)
            .count()
    };
    // the collision rules alone: an arc would turn this 35 km ocean at once (it is thicker than new margin)
    h.settings.arc_yield_m = 0.0;
    h.settings.margin_share = 0.0;
    let n0 = old_land(&h);
    for _ in 0..90 {
        run("thick ocean", &mut h, 1.0, 1);
        assert!(old_land(&h) <= n0, "t {}: old 35 km ocean turned", h.time);
        if !h.joins.is_empty() {
            break;
        }
    }
    eprintln!(
        "thick ocean: turned area {:.3e} (new sea floor), raised past h_max {} times, joined at {:?}",
        h.budget.turned_area,
        h.budget.over_max_thickness,
        h.joins.first().map(|j| j.time)
    );
    // no ocean crust counts as continental (owner's ruling 4 of question 107): the area, not `turned`
    assert!(h.budget.turned_area > 0.0 && h.budget.turned == 0.0);
    assert_eq!(h.budget.over_max_thickness, 0);
}
