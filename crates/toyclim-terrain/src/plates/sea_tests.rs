//! Sea level and land fraction (design section 6, acceptance row 2); the suite's notes are in
//! `tests.rs`.

use super::tests::{three_plates, CAP_N, Z};
use super::*;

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
                rest: None,
                under: None,
                plume: 0.0,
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
