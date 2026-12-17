//! Acceptance of PR E2 (owner's order of 2026-12-17, step 7), written before the runs: generated
//! histories ([`crate::generate`], default settings: level 5, 1 Gyr, 8 plates, continental area
//! 0.41, motions of Bird 2003, rifting) on ten seeds not used before (301–310):
//!
//! - row 9 and the budget (row 10, 1e-9) at every tenth step and the last (`tests::check_cover`);
//! - never fewer than 4 plates at any check after the first 100 Myr; nothing above h_max (the
//!   thickest crust, and no deposit past it counted);
//! - row 2: the land fraction of the last moment within 0.01 of the target on the icosphere and
//!   the heightmap (`generate::finish`);
//! - *pits (owner's order of 2026-12-17, PR F1, step 6, replacing PR E2's check of thin cells):*
//!   continental cells whose neighbours are all continental and which lie more than 1.5 km below
//!   the lowest of them: at most 0.2 % of the continental cells;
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
    let r = &h.evolution.rifts;
    let count = |f: &dyn Fn(&super::rift::Rift) -> bool| r.iter().filter(|x| f(x)).count();
    let line = format!(
        "seed {seed}: gap {gap:.3} overlap {lap:.3}; {cover}; plates ≥ {fewest} after 100 Myr, {} at the end; \
         pieces ≤ {most_pieces}, {} at the end; {} joins; rifts {} (for number {}, along sutures {}); thickest {:.1} km; \
         slowed {} steps; {:.0} s",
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

/// Pits of the moment `m`: continental cells whose neighbours are all continental and which lie more
/// than 1.5 km below the lowest of them. Returns (pits, continental cells).
pub(super) fn pits(h: &Plates, m: &PlateMoment) -> (usize, usize) {
    let land: Vec<usize> = (0..h.grid.len()).filter(|&w| m.continental[w]).collect();
    let pits = land
        .iter()
        .filter(|&&w| {
            let nb = &h.grid.neighbours[w];
            nb.iter().all(|&j| m.continental[j])
                && m.elevation[w]
                    < nb.iter().map(|&j| m.elevation[j]).fold(f64::MAX, f64::min) - 1500.0
        })
        .count();
    (pits, land.len())
}

/// The crust budget of the history and the land of the moment, for the record: continental volume
/// and its terms as shares of the start, median height of the land, continent under the sea.
pub(super) fn crust_line(h: &Plates, m: &PlateMoment) -> String {
    let b = &h.budget;
    let v0 = b.continental_start;
    let mut land: Vec<f64> = (0..h.grid.len())
        .filter(|&w| m.elevation[w] > 0.0)
        .map(|w| m.elevation[w])
        .collect();
    land.sort_by(f64::total_cmp);
    let sphere: f64 = h.grid.area.iter().sum();
    let flooded: f64 = (0..h.grid.len())
        .filter(|&w| m.continental[w] && m.elevation[w] <= 0.0)
        .map(|w| h.grid.area[w])
        .sum();
    let dry_sea: f64 = (0..h.grid.len())
        .filter(|&w| !m.continental[w] && m.elevation[w] > 0.0)
        .map(|w| h.grid.area[w])
        .sum();
    format!(
        "volume {:.3} of the start (eroded {:.3}, returned {:.3}, arcs {:.3}, turned {:.3}, arc capped {:.1e}); \
         median land {:.0} m; continent under the sea {:.3}, sea floor above it {:.3} of the sphere",
        h.continental_volume() / v0,
        b.eroded / v0,
        b.returned / v0,
        b.arc / v0,
        b.turned / v0,
        b.arc_capped / v0,
        land.get(land.len() / 2).copied().unwrap_or(f64::NAN),
        flooded / sphere,
        dry_sea / sphere
    )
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
        let (pit, land) = pits(&h, &m);
        let line = format!("{line}; {}; pits {pit} of {land}", crust_line(&h, &m));
        eprintln!("{line}");
        assert!(pit * 500 <= land, "seed {seed}: pits");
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

/// Record (question 107): budget, sea floor made and land for settings from the environment:
/// SEEDS, KEEP=1 (joins keep the time to the next motion), MINP, ACC (share of arcs accreted),
/// TURN0=1 (no ocean crust turned), MYR. Land both for the land target and for a fixed amount of
/// water (Earth's, 1.335e9 km3, and the start's own for the land target).
#[test]
#[ignore = "record"]
fn activity() {
    let env = |k: &str| std::env::var(k).ok().and_then(|v| v.parse::<f64>().ok());
    let seeds = std::env::var("SEEDS").unwrap_or("1,2,3".into());
    let mut s = GenerateSettings::default();
    s.motion.join_keeps_time = env("KEEP") == Some(1.0);
    s.rift.min_plates = env("MINP").unwrap_or(5.0) as usize;
    s.collision.arc_accretion = env("ACC").unwrap_or(0.0);
    s.collision.no_turned_ocean = env("TURN0") == Some(1.0);
    s.collision.stretch_km = env("STRETCH").unwrap_or(0.0);
    s.myr = env("MYR").unwrap_or(1000.0);
    for seed in seeds.split(',').map(|x| x.parse::<u64>().unwrap()) {
        let mut h = start(seed, &s, 2);
        let water0 = h.ocean_volume_for_land_fraction(s.land_fraction).0;
        let dt = time_step(&h, &s);
        let n = (s.myr / dt).round() as usize;
        let mut rms = 0.0;
        for i in 0..n {
            h.evolve(dt);
            let (mut a, mut v2) = (0.0, 0.0);
            for p in h.plate_numbers() {
                let w = h.spin(p);
                let ar = h.plate_areas(p).0;
                a += ar;
                v2 += ar * dot(w, w) * 2.0 / 3.0;
            }
            rms += (v2 / a).sqrt() * 6371.0 / n as f64;
            if (i + 1) % (n / 4).max(1) != 0 {
                continue;
            }
            let b = h.budget.clone();
            let t = h.time;
            let r2 = 6371.0f64 * 6371.0;
            let km3 = |v: f64| v * r2 / 1000.0 / (t * 1e6);
            let mut out = format!(
                "seed {seed} {t:.0} Myr: stretched {:.3} collided {:.3} made {:.2} subducted {:.2} km2/a; eroded {:.2} returned {:.2} arcs {:.2} (magma {:.2}) turned {:.2} km3/a; volume {:.3}; rms {:.1}; joins {} rifts {};",
                b.stretched_area * r2 / (t * 1e6),
                b.collision_volume / b.reference_thickness * r2 / (t * 1e6),
                b.new_ocean_area * r2 / (t * 1e6),
                b.subducted_ocean_area * r2 / (t * 1e6),
                km3(b.eroded), km3(b.returned), km3(b.arc), km3(b.arc_made), km3(b.turned),
                h.continental_volume() / b.continental_start,
                rms * n as f64 / (i + 1) as f64, h.joins.len(), h.evolution.rifts.len()
            );
            let keep = h.ocean_volume;
            let target = h.ocean_volume_for_land_fraction(s.land_fraction).0;
            for (name, v) in [
                ("target", target),
                ("earth water", 1.335e9 / r2 * 1000.0),
                ("start water", water0),
            ] {
                h.ocean_volume = v;
                let m = h.moment();
                let sphere: f64 = h.grid.area.iter().sum();
                let land: f64 = (0..h.grid.len())
                    .filter(|&w| m.elevation[w] > 0.0)
                    .map(|w| h.grid.area[w])
                    .sum();
                let cont: f64 = (0..h.grid.len())
                    .filter(|&w| m.continental[w])
                    .map(|w| h.grid.area[w])
                    .sum();
                let (pit, _) = pits(&h, &m);
                if name == "target" {
                    out += &format!(" area {:.3}, pits {pit};", cont / sphere);
                }
                let mut z: Vec<f64> = m.elevation.iter().copied().filter(|&e| e > 0.0).collect();
                z.sort_by(f64::total_cmp);
                out += &format!(
                    " {name}: land {:.3} median {:.0} m,",
                    land / sphere,
                    z.get(z.len() / 2).copied().unwrap_or(0.0)
                );
            }
            h.ocean_volume = keep;
            eprintln!("{out}");
        }
    }
}
