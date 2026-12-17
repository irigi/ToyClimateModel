//! Histories with rifting: rows 9 and 10 over 1 Gyr, and what the worlds look like.

use super::rift::RiftSettings;
use super::tests::measure_cover;
use crate::generate::{draw_motions, start, time_step, GenerateSettings};

#[test]
#[ignore = "histories of 1 Gyr, minutes"]
fn worlds_with_rifts() {
    let s = GenerateSettings {
        level: std::env::var("LEVEL").map_or(4, |v| v.parse().unwrap()),
        continental_area: 0.41,
        ..Default::default()
    };
    let rifts = std::env::var("NORIFT").is_err();
    let seeds = std::env::var("SEEDS").unwrap_or("1,2,3,201,202,203".into());
    for seed in seeds.split(',').map(|v| v.parse::<u64>().unwrap()) {
        let mut h = start(seed, &s, 3);
        let dt = time_step(&h, &s);
        let per = (s.motion_period_myr / dt).round() as usize;
        let every = (10.0 / dt).round() as usize;
        let steps = (s.myr / dt).round() as usize;
        let r = RiftSettings::default();
        let mut cover = 0.0f64;
        let (mut gap, mut lap, mut fewest, mut most) = (0.0f64, 0.0f64, usize::MAX, 0);
        let mut line = String::new();
        let t0 = std::time::Instant::now();
        for k in 0..steps {
            if k % per == 0 {
                draw_motions(&mut h, &s);
            }
            h.step(dt);
            if rifts && k % every == every - 1 {
                h.rift(&r, every as f64 * dt, s.omega_max);
            }
            if k % 5 == 4 {
                let (_, g, l, c) = measure_cover(&h);
                cover = cover.max((c - 1.0).abs());
                (gap, lap) = (gap.max(g), lap.max(l));
                fewest = fewest.min(h.plate_numbers().len());
                most = most.max(h.plates.len());
                if (k + 1) % (per * 2) < 5 {
                    let v = h.ocean_volume_for_land_fraction(0.3).0;
                    let keep = std::mem::replace(&mut h.ocean_volume, v);
                    let m = h.moment();
                    h.ocean_volume = keep;
                    let n = h.grid.len();
                    let sea: Vec<f64> = (0..n)
                        .filter(|&w| !m.continental[w])
                        .map(|w| m.age[w])
                        .collect();
                    let top = (0..n).map(|w| m.elevation[w]).fold(f64::MIN, f64::max);
                    let area = |f: &dyn Fn(usize) -> bool| {
                        (0..n)
                            .filter(|&w| f(w))
                            .map(|w| h.grid.area[w])
                            .sum::<f64>()
                            / 12.566
                    };
                    line += &format!(
                        "\n   t {:4.0}: plates {} pieces {:2}, sea floor mean age {:3.0}, top {:.0} m, above 1 km {:.3}, above 2 km {:.3}, continents {:.3}",
                        h.time, h.plate_numbers().len(), h.plates.len(),
                        sea.iter().sum::<f64>() / sea.len() as f64, top,
                        area(&|w| m.elevation[w] > 1000.0), area(&|w| m.elevation[w] > 2000.0),
                        area(&|w| m.continental[w])
                    );
                }
            }
        }
        eprintln!(
            "seed {seed}: budget {:.1e} turned {:.3} gap {gap:.3} overlap {lap:.3}, cover off by {cover:.4}, fewest plates {fewest}, most pieces {most}, {} joins, {} rifts ({} for number), moved {:.3}, resampled {:.4}, eroded {:.3}, past h_max {}, {:.0} s{line}",
            h.budget_error(), h.budget.turned / h.budget.continental_start, h.joins.len(), h.rifts.len(), h.rifts.iter().filter(|r| r.for_number).count(),
            h.budget.collision_volume / h.budget.continental_start, h.budget.resampled / h.budget.continental_start, h.budget.eroded / h.budget.continental_start, h.budget.over_max_thickness, t0.elapsed().as_secs_f64()
        );
        eprintln!(
            "   joins {:?}",
            h.joins
                .iter()
                .map(|j| (j.time.round(), j.plate, j.joined))
                .collect::<Vec<_>>()
        );
        eprintln!(
            "   rifts {:?}",
            h.rifts
                .iter()
                .map(|j| (
                    j.time.round(),
                    j.plate,
                    j.new,
                    (j.continental.0 * 100.0).round(),
                    (j.continental.1 * 100.0).round(),
                    j.for_number
                ))
                .collect::<Vec<_>>()
        );
    }
}
