//! Acceptance of PR E2 (owner's order of 2026-12-17, step 7), written before the runs: generated
//! histories ([`crate::generate`], default settings: level 5, 1 Gyr, 8 plates, continental area
//! 0.41, motions of Bird 2003, rifting) on ten seeds not used before (301–310):
//!
//! - row 9 and the budget (row 10, 1e-9) at every tenth step and the last (`tests::check_cover`);
//! - never fewer than 4 plates at any check after the first 100 Myr; nothing above h_max (the
//!   thickest crust, and no deposit past it counted);
//! - row 2: the land fraction of the last moment within 0.01 of the target on the icosphere and
//!   the heightmap (`generate::finish`);
//! - *added after the worlds of 2026-12-17:* at most 2 % of the continental cells are margin left
//!   at most h_ref / 2 thick by the overflow (seed 1 had 13 % before the fix);
//! - row 8: the largest piece of the last moment, alone, turned through a full circle: crust and
//!   ψ bitwise, cell centres back to 1e-12;
//! - row 11: every ocean cell of the last moment has the depth of the depth–age law and an age
//!   below the start's oldest plus the history (the spreading test itself is
//!   `rift_tests::new_ridge_age_20_myr` and `tests::spreading_ridge_age_and_depth`);
//! - row 12: the history on 1 thread and on 2 threads continued from a save at 500 Myr give
//!   bitwise the same save.
//!
//! `pieces_stop_growing` is the owner's test case for the number of pieces, seed 201 (the prototype:
//! 57 pieces, overlap 0.522). `rule_alone` is a record, not a test: 5.6's draw without the smallest
//! number of plates.

use super::rift::RiftKind;
use super::tests::{check_cover, CoverRange};
use super::*;
use crate::elevation::depth_age;
use crate::generate::{finish, start, time_step, GenerateSettings, LAND_TOLERANCE};

/// One history with the checks; returns it and a line for the record.
fn checked_history(seed: u64, s: &GenerateSettings, threads: usize) -> (Plates, String) {
    let t0 = std::time::Instant::now();
    let mut h = start(seed, s, threads);
    let dt = time_step(&h, s);
    let steps = (s.myr / dt).round() as usize;
    let (mut gap, mut lap, mut cover) = (0.0f64, 0.0f64, CoverRange::default());
    let (mut fewest, mut most_pieces) = (usize::MAX, 0);
    for i in 0..steps {
        h.evolve(dt);
        most_pieces = most_pieces.max(h.plates.len());
        if i % 10 == 9 || i + 1 == steps {
            let (_, g, l, c) = check_cover(&h);
            (gap, lap) = (gap.max(g), lap.max(l));
            cover.add(&c);
            if h.time > 100.0 {
                fewest = fewest.min(h.plate_numbers().len());
            }
        }
    }
    let thickest = h
        .plates
        .iter()
        .flat_map(|p| p.crust.iter().zip(&p.psi))
        .filter(|(_, s)| h.inside(**s))
        .filter_map(|(c, _)| c.map(|c| c.thickness))
        .fold(0.0, f64::max);
    // margin cells left thin by the overflow (found in the worlds of PR E2: 481 of 3647 in seed 1)
    let half = 0.5 * h.budget.reference_thickness;
    let (thin, land) = h
        .plates
        .iter()
        .flat_map(|p| p.crust.iter().zip(&p.psi))
        .filter(|(_, s)| h.inside(**s))
        .filter_map(|(c, _)| c.filter(|c| c.continental))
        .fold((0, 0), |(t, l), c| {
            (t + usize::from(c.thickness <= half), l + 1)
        });
    let r = &h.evolution.rifts;
    let count = |f: &dyn Fn(&super::rift::Rift) -> bool| r.iter().filter(|x| f(x)).count();
    let line = format!(
        "seed {seed}: gap {gap:.3} overlap {lap:.3}; {cover}; plates ≥ {fewest} after 100 Myr, {} at the end; \
         pieces ≤ {most_pieces}, {} at the end; {} joins; rifts {} (for number {}, along sutures {}); thickest {:.1} km; \
         slowed {} steps; continental cells at most h_ref / 2 thick {thin} of {land}; {:.0} s",
        h.plate_numbers().len(),
        h.plates.len(),
        h.joins.len(),
        r.len(),
        count(&|x| x.for_number),
        count(&|x| x.kind == RiftKind::Suture),
        thickest / 1000.0,
        h.evolution.slowed,
        t0.elapsed().as_secs_f64()
    );
    assert!(fewest >= 4, "{line}");
    assert!(thickest <= s.collision.max_thickness_m, "{line}");
    assert_eq!(h.budget.over_max_thickness, 0, "{line}");
    assert!(thin * 50 <= land, "{line}");
    (h, line)
}

/// Row 8 on the largest piece of `h`, alone.
fn row_8(h: &Plates) {
    let big = (0..h.plates.len())
        .max_by(|&a, &b| h.piece_area(a).total_cmp(&h.piece_area(b)))
        .unwrap();
    let mut s = h.save();
    s.plates = vec![s.plates[big].clone()];
    s.upper = vec![None];
    s.settings.belt_decay_myr = None;
    let mut one = Plates::load(s, 1);
    let before = one.plates[0].clone();
    let pole = normalize([0.3, -0.5, 0.8]);
    let steps = 360;
    one.set_motion(
        one.plates[0].plate,
        pole,
        2.0 * std::f64::consts::PI / steps as f64,
    );
    for _ in 0..steps {
        one.step(1.0);
    }
    let after = &one.plates[0];
    assert_eq!(before.crust, after.crust);
    assert!(before
        .psi
        .iter()
        .zip(&after.psi)
        .all(|(a, b)| a.to_bits() == b.to_bits()));
    for &x in &one.grid.pos {
        let y = after.to_world(before.to_plate(x));
        assert!((0..3).all(|i| (x[i] - y[i]).abs() < 1e-12));
    }
}

#[test]
#[ignore = "long: ten generated histories of 1 Gyr (about half an hour, 3 threads)"]
fn acceptance_ten_seeds() {
    let s = GenerateSettings::default();
    let mut lines = Vec::new();
    for seed in 301..=310 {
        // row 12: 1 thread, and 2 threads with a restart at 500 Myr, side by side
        let ((mut h, line), other) = std::thread::scope(|sc| {
            let b = sc.spawn(|| {
                let mut h = start(seed, &s, 2);
                let dt = time_step(&h, &s);
                let steps = (s.myr / dt).round() as usize;
                for _ in 0..steps / 2 {
                    h.evolve(dt);
                }
                let saved = serde_json::to_string(&h.save()).unwrap();
                let mut h = Plates::load(serde_json::from_str(&saved).unwrap(), 2);
                for _ in steps / 2..steps {
                    h.evolve(dt);
                }
                serde_json::to_string(&h.save()).unwrap()
            });
            let a = checked_history(seed, &s, 1);
            (a, b.join().unwrap())
        });
        assert!(
            serde_json::to_string(&h.save()).unwrap() == other,
            "seed {seed}: row 12"
        );
        row_8(&h);
        let (_, _, _, m, r) = finish(&mut h, seed, &s);
        // row 11 on the last moment
        let oldest = s.start_ocean_age_myr + h.time;
        for w in 0..h.grid.len() {
            if !m.continental[w] {
                assert_eq!(m.depth[w], depth_age(m.age[w]));
                assert!(m.age[w] <= oldest + 1e-9);
            }
        }
        let (sa, sw) = (0..h.grid.len())
            .filter(|&w| !m.continental[w])
            .map(|w| (m.age[w] * h.grid.area[w], h.grid.area[w]))
            .fold((0.0, 0.0), |a, b| (a.0 + b.0, a.1 + b.1));
        let sea_age = sa / sw;
        let line = format!(
            "{line}; land {:.4} / {:.4} (target {}); continental area {:.3}{}; sea floor mean age {sea_age:.0} Myr, \
             oldest {:.0} Myr; heights {:.0} to {:.0} m",
            r.land_icosphere,
            r.land_heightmap,
            r.land_target,
            r.continental_area,
            r.continent_warning.as_ref().map(|w| format!(" (WARNING: {w})")).unwrap_or_default(),
            (0..h.grid.len()).filter(|&w| !m.continental[w]).map(|w| m.age[w]).fold(0.0, f64::max),
            r.lowest_m,
            r.highest_m
        );
        eprintln!("{line}");
        for (what, f) in [
            ("icosphere", r.land_icosphere),
            ("heightmap", r.land_heightmap),
        ] {
            assert!(
                (f - r.land_target).abs() <= LAND_TOLERANCE,
                "seed {seed}: row 2 on the {what}"
            );
        }
        lines.push(line);
    }
    eprintln!("acceptance, ten seeds:\n{}", lines.join("\n"));
}

#[test]
#[ignore = "long: one generated history of 1 Gyr"]
fn pieces_stop_growing() {
    let s = GenerateSettings::default();
    let (h, line) = checked_history(201, &s, 2);
    eprintln!("{line}");
    for r in &h.evolution.rifts {
        eprintln!(
            "  rift {:.0} Myr: plate {} -> {}, {:?}, for number {}, continental {:.2} / {:.2}, {:.0} Myr after the last event",
            r.time, r.plate, r.new, r.kind, r.for_number, r.continental.0, r.continental.1, r.since_event_myr
        );
    }
    assert!(h.plates.len() <= pieces::MAX_PIECES);
}

#[test]
#[ignore = "record: 5.6's draw alone, three seeds"]
fn rule_alone() {
    let mut s = GenerateSettings::default();
    s.rift.min_plates = 0;
    for seed in 301..=303 {
        let mut h = start(seed, &s, 2);
        let dt = time_step(&h, &s);
        let mut counts = Vec::new();
        for i in 0..(s.myr / dt).round() as usize {
            h.evolve(dt);
            if i % 100 == 99 {
                counts.push((h.time.round(), h.plate_numbers().len()));
            }
        }
        eprintln!(
            "rule alone, seed {seed}: plates over time {counts:?}; {} joins, {} rifts",
            h.joins.len(),
            h.evolution.rifts.len()
        );
    }
}

/// PROTOTYPE record: where the continental crust goes. SEED, SHARE, YIELD, HCONT from the environment.
#[test]
#[ignore = "record: crust budget of one history"]
fn crust_budget() {
    let get = |k: &str, d: f64| {
        std::env::var(k)
            .ok()
            .and_then(|v| v.parse().ok())
            .unwrap_or(d)
    };
    let mut s = GenerateSettings::default();
    s.collision.margin_share = get("SHARE", 0.0);
    s.collision.margin_thickness = get("MARGIN", 1.0);
    s.collision.join_shortening_km = get("JOIN", 500.0);
    s.collision.arc_yield_m = get("YIELD", 0.0);
    s.collision.arc_continental_m = get("HCONT", 20_000.0);
    let seed = get("SEED", 301.0) as u64;
    let mut h = start(seed, &s, 1);
    let dt = time_step(&h, &s);
    let steps = (s.myr / dt).round() as usize;
    let tag = format!(
        "seed {seed} share {} y {}",
        s.collision.margin_share, s.collision.arc_yield_m
    );
    for i in 0..=steps {
        if i > 0 {
            h.evolve(dt);
        }
        if i == steps || i % (steps / 5) == 0 {
            let (mut area, mut vol, mut thick) = (0.0, 0.0, 0.0);
            let mut hs = Vec::new();
            for p in &h.plates {
                for (k, c) in p.crust.iter().enumerate() {
                    if let Some(c) = c.filter(|c| c.continental && h.inside(p.psi[k])) {
                        area += h.grid.area[k];
                        vol += h.grid.area[k] * c.thickness;
                        if c.thickness > 1.2 * h.budget.reference_thickness {
                            thick += h.grid.area[k];
                        }
                        hs.push(c.thickness);
                    }
                }
            }
            hs.sort_by(f64::total_cmp);
            let f = 4.0 * std::f64::consts::PI;
            let b = &h.budget;
            let v0 = b.continental_start;
            eprintln!(
                "joins {} collided {:.2} {tag} t {:.0}: area {:.3} vol/v0 {:.3} thick area {:.3} median h {:.1} km | eroded {:.3} arc {:.3} turned {:.3} | subducted {:.2} spheres, enclosed ocean {}",
                h.joins.len(), b.collision_volume / v0, h.time, area / f, vol / v0, thick / f, hs[hs.len() / 2] / 1e3, b.eroded / v0, b.arc / v0, b.turned / v0,
                b.subducted_ocean_area / f, h.enclosed_ocean_cells()
            );
        }
    }
    let (_, _, _, m, r) = finish(&mut h, seed, &s);
    let mut z: Vec<f64> = (0..h.grid.len())
        .filter(|&w| m.elevation[w] > 0.0)
        .map(|w| m.elevation[w])
        .collect();
    z.sort_by(f64::total_cmp);
    let wet = (0..h.grid.len())
        .filter(|&w| m.continental[w] && m.elevation[w] <= 0.0)
        .map(|w| h.grid.area[w])
        .sum::<f64>();
    let dry = (0..h.grid.len())
        .filter(|&w| !m.continental[w] && m.elevation[w] > 0.0)
        .map(|w| h.grid.area[w])
        .sum::<f64>();
    eprintln!("{tag} END: land {:.3} continental {:.3} sea level {:.0} median land height {:.0} m, shelf (wet continent) {:.3}, dry sea floor {:.3}",
        r.land_icosphere, r.continental_area, m.sea_level, z[z.len() / 2], wet / 12.566, dry / 12.566);
    if let Ok(f) = std::env::var("CSV") {
        h.write_moment_csv(&m, std::path::Path::new(&f)).unwrap();
    }
}
