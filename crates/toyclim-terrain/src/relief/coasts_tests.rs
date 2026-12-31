//! Tests of the coasts step (`coasts`).

use super::coasts::{
    level_and_undo, margin_distance, shift_coasts, shift_coasts_fields, CoastSettings, CAP_MAX,
};
use super::means::hold_volumes;
use super::raster::{rasterise, Raster, RasterSettings};
use super::raster_tests::moment;
use super::{FineGrid, Moment};

/// A small amplitude: few caps act.
fn on() -> CoastSettings {
    CoastSettings {
        on: true,
        amplitude: 0.15,
        ..CoastSettings::default()
    }
}

/// The fitted amplitude: on the test world the cap acts on a large share of the margin.
fn binding() -> CoastSettings {
    CoastSettings {
        on: true,
        ..CoastSettings::default()
    }
}

/// Margin pixels of `cont` (a 4-neighbour of the other type; longitude wrapped).
fn margin(cont: &[bool], nlat: usize, nlon: usize) -> Vec<bool> {
    (0..cont.len())
        .map(|w| {
            let (i, j) = (w / nlon, w % nlon);
            let mut nb = vec![i * nlon + (j + 1) % nlon, i * nlon + (j + nlon - 1) % nlon];
            if i > 0 {
                nb.push(w - nlon);
            }
            if i + 1 < nlat {
                nb.push(w + nlon);
            }
            nb.iter().any(|&v| cont[v] != cont[w])
        })
        .collect()
}

fn world() -> Moment {
    // two continents a few cells apart, sea floor at −4 km
    moment(3, |x, rng| {
        let a = x[2] + 0.3 * x[0] > 0.55;
        let b = x[2] < -0.5;
        if a || b {
            600.0 + 400.0 * rng.uniform()
        } else {
            -4000.0 + 300.0 * rng.uniform()
        }
    })
}

/// A strait about a cell wide (level 3: 8.6°) between a northern continent (north of 20° N) and a
/// southern one (12° N to 40° S, 0–180° E), which opens into the ocean: the sea's width caps there.
fn strait() -> Moment {
    moment(3, |x, rng| {
        let lat = x[2].asin().to_degrees();
        let lon = x[1].atan2(x[0]).to_degrees().rem_euclid(360.0);
        if lat > 20.0 || (lat < 12.0 && lat > -40.0 && lon < 180.0) {
            600.0 + 400.0 * rng.uniform()
        } else {
            -4000.0 + 300.0 * rng.uniform()
        }
    })
}

fn raster(m: &Moment) -> Raster {
    rasterise(
        m,
        FineGrid { nlat: 180 },
        RasterSettings {
            iterations: 200,
            bound: Some(0.0),
            ..Default::default()
        },
        2,
    )
}

/// At the fitted amplitude on the strait world, where the sea's width caps on more than 5 % of the
/// margin: the continental area
/// lands on the history's to within a pixel, the solid and water volumes on the history's to
/// round-off, no displacement at a margin pixel passes the largest cap (whether its side changed or
/// not), no join was needed or remains, and no sea larger than a cell is cut off.
#[test]
fn holds_area_and_volumes() {
    let m = strait();
    let mut r = raster(&m);
    let rep = shift_coasts(&m, &mut r, &binding(), 5, 2);
    assert!(rep.cap_sea_share > 0.05, "the cap does not bind: {rep:?}");
    let pixel = r.grid.row_area(r.grid.nlat / 2) / (4.0 * std::f64::consts::PI);
    assert!(
        (rep.continental_after - rep.continental_history).abs() <= pixel,
        "{rep:?}"
    );
    assert!(
        rep.volumes.land_error < 1e-12 && rep.volumes.water_error < 1e-12,
        "{rep:?}"
    );
    assert!(rep.coast_move_max <= CAP_MAX + 1e-12, "{rep:?}");
    assert!(rep.margin_move_max <= CAP_MAX + 1e-12, "{rep:?}");
    assert_eq!(rep.seas_cut_cell, 0, "{rep:?}");
    assert_eq!(rep.joined, 0, "{rep:?}");
    assert_eq!((rep.joined_undone, rep.undo_rounds), (0, 1), "{rep:?}");
    assert!(rep.pieces_before >= 2, "{rep:?}");
    assert!(rep.level > 0.3 && rep.level < 0.7, "{rep:?}");
}

/// The cap is a bound (ruling R1 of 2026-12-20): at the fitted amplitude on the strait world (the sea's
/// width caps on more than 5 % of the margin), at every margin pixel after
/// the step (whether its side changed or not) |δ| ≤ min(0.45 w, 1 cell) + one pixel, with w the raw
/// width of sea or land of the direction δ moves into (before any smoothing). The tolerance is one
/// pixel (the margin pixel lies up to a pixel from where its δ was taken); within the taper the
/// smoothed cap itself is not above the raw one (no tolerance).
#[test]
fn cap_is_a_bound() {
    let m = strait();
    let mut r = raster(&m);
    let (rep, f) = shift_coasts_fields(&m, &mut r, &binding(), 5, 2);
    let (nlat, nlon) = (r.grid.nlat, r.grid.nlon());
    let px = r.grid.step();
    let edge = margin(&r.continental, nlat, nlon);
    let mut checked = 0;
    for (w, &on_edge) in edge.iter().enumerate() {
        let raw = if f.delta[w] > 0.0 {
            f.raw_caps[w].0
        } else {
            f.raw_caps[w].1
        };
        if f.tau[w] > 0.0 {
            assert!(f.delta[w].abs() <= raw, "pixel {w}: {} > {raw}", f.delta[w]);
        }
        if on_edge {
            assert!(f.delta[w].abs() <= raw + px, "margin pixel {w}");
            checked += 1;
        }
    }
    assert!(
        checked > 100 && rep.cap_sea_share > 0.05,
        "{checked} {rep:?}"
    );
    assert!(rep.cap_excess_max <= 0.0, "{rep:?}");
}

/// A join is undone and ℓ chosen again (ruling R2): two continents and a bridge between them that ranks
/// above the rest. The first level takes the bridge (a join), the bridge is set back to sea and the
/// second level takes the same area elsewhere: the area is held exactly (unit pixels), nothing joins.
#[test]
fn undo_keeps_the_area() {
    let (nlat, nlon) = (20, 40);
    let mut before = vec![false; nlat * nlon];
    let mut x = vec![0.0; nlat * nlon];
    for i in 8..13 {
        for j in (5..11).chain(14..20) {
            before[i * nlon + j] = true;
            x[i * nlon + j] = 1.0;
        }
    }
    for i in 9..12 {
        for j in 11..14 {
            x[i * nlon + j] = 0.9;
        }
    }
    for i in 2..5 {
        for j in 25..36 {
            x[i * nlon + j] = 0.8 - 0.001 * (i * nlon + j) as f64;
        }
    }
    let target = 69.0; // the two continents (60) and the bridge's area (9)
    let lv = level_and_undo(&x, &before, nlat, nlon, &|_| 1.0, target);
    assert_eq!((lv.rounds, lv.joined_undone, lv.undone_pixels), (2, 1, 9));
    assert_eq!(lv.cont.iter().filter(|&&c| c).count(), 69);
    for i in 9..12 {
        for j in 11..14 {
            assert!(!lv.cont[i * nlon + j] && lv.undone[i * nlon + j]);
        }
    }
    assert!(before.iter().zip(&lv.cont).all(|(&b, &c)| !b || c));
}

/// The same seed remakes the same bytes on 1 and 2 threads; another seed gives other coasts.
#[test]
fn deterministic_at_any_thread_count() {
    let m = world();
    let r0 = raster(&m);
    let run = |seed: u64, threads: usize| {
        let mut r = r0.clone();
        shift_coasts(&m, &mut r, &on(), seed, threads);
        (r.z, r.continental)
    };
    let (z1, c1) = run(5, 1);
    let (z2, c2) = run(5, 2);
    assert!(z1.iter().zip(&z2).all(|(a, b)| a.to_bits() == b.to_bits()));
    assert_eq!(c1, c2);
    let (z3, _) = run(6, 2);
    assert!(z1.iter().zip(&z3).any(|(a, b)| a != b));
}

/// Without noise nothing moves: every height is the raster's times the volume factor of its sign. With
/// noise, every pixel beyond the taper (τ = 0, more than two cells from the bare margin; most of the
/// world) keeps the raster's height times the factor, and the margin gets longer.
#[test]
fn far_from_margins_unchanged() {
    let m = world();
    let r0 = raster(&m);
    let mut r = r0.clone();
    let rep = shift_coasts(
        &m,
        &mut r,
        &CoastSettings {
            amplitude: 0.0,
            ..on()
        },
        5,
        2,
    );
    for (a, b) in r0.z.iter().zip(&r.z) {
        let f = if *a > 0.0 {
            rep.volumes.land_factor
        } else {
            rep.volumes.water_factor
        };
        assert_eq!(a * f, *b);
    }
    assert_eq!(rep.coast_move_max, 0.0);
    // with noise
    let mut rn = r0.clone();
    let (repn, f) = shift_coasts_fields(&m, &mut rn, &on(), 5, 2);
    let mut far = 0;
    for w in 0..r0.z.len() {
        if f.tau[w] == 0.0 {
            let k = if r0.z[w] > 0.0 {
                repn.volumes.land_factor
            } else {
                repn.volumes.water_factor
            };
            assert_eq!(r0.z[w] * k, rn.z[w], "pixel {w}");
            assert_eq!(r0.continental[w], rn.continental[w], "pixel {w}");
            far += 1;
        }
    }
    assert!(far > r0.z.len() / 3, "{far}");
    assert!(
        repn.margin_pixels > rep.margin_pixels,
        "{} {}",
        repn.margin_pixels,
        rep.margin_pixels
    );
}

/// A world without continental crust stays without it, and its report is finite.
#[test]
fn ocean_world() {
    let m = moment(3, |_, rng| -4000.0 + 300.0 * rng.uniform());
    let mut r = raster(&m);
    let rep = shift_coasts(&m, &mut r, &on(), 5, 2);
    assert!(r.continental.iter().all(|&c| !c), "{rep:?}");
    assert_eq!(rep.continental_after, 0.0);
    assert!(rep.land_volume_before.is_finite() && rep.water_volume_before.is_finite());
    assert!(r.z.iter().all(|v| v.is_finite()));
}

/// Off by default (ruling R3 of 2026-12-20): the remap with the default settings writes no coasts
/// output, and every file of steps a–c is byte-identical to the path without the step (raster,
/// detail and erosion called directly on the moment, as before the step existed). With the step on,
/// the detail differs (the comparison can see a change).
#[test]
fn off_by_default_is_the_path_without_the_step() {
    use super::{detail, erosion, means, remap_world, Steps};
    use toyclim_core::io::npy;
    assert!(!CoastSettings::default().on);
    let m = world();
    let dir = std::env::temp_dir().join(format!("toyclim_coasts_off_{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    std::fs::write(dir.join("moment.csv"), m.to_csv()).unwrap();
    let fine = FineGrid { nlat: 90 };
    let rs = RasterSettings {
        iterations: 200,
        bound: Some(0.0),
        ..Default::default()
    };
    let es = erosion::ErosionSettings {
        length: 1.0e6,
        ..erosion::ErosionSettings::default()
    };
    let read = |f: &str| npy::read::<f32>(&dir.join("relief").join(f)).unwrap().0;
    let bits = |z: &[f64]| z.iter().map(|&v| (v as f32).to_bits()).collect::<Vec<_>>();
    let f32bits = |z: &[f32]| z.iter().map(|v| v.to_bits()).collect::<Vec<_>>();
    let json = remap_world(
        &dir,
        None,
        fine,
        rs,
        Steps::Abc,
        &CoastSettings::default(),
        &es,
        2,
    )
    .unwrap();
    assert!(json.get("a2_coasts").is_none());
    assert!(!dir.join("relief/coast.npy").exists());
    // the path without the step, on the moment as the remap reads it
    let mm = Moment::from_csv(&std::fs::read_to_string(dir.join("moment.csv")).unwrap()).unwrap();
    let r = rasterise(&mm, fine, rs, 2);
    let ds = detail::DetailSettings {
        seed: 0,
        beta_land: detail::BETA_LAND,
        beta_sea: detail::BETA_SEA,
        amplitude: detail::earth_amplitude(),
        first: 2.0,
        size: None,
        lows: None,
        lows_last: false,
    };
    let (z, _) = detail::add_detail(&mm, &r, &ds, 2);
    let reg = means::Regions::new(&r, mm.elevation.len());
    let e = erosion::erode(&z, fine, &reg, &mm.elevation, &es, None);
    assert_eq!(f32bits(&read("raster.npy")), bits(&r.z));
    assert_eq!(f32bits(&read("detail.npy")), bits(&z));
    assert_eq!(f32bits(&read("relief.npy")), bits(&e.z));
    assert_eq!(f32bits(&read("lakes.npy")), bits(&e.lakes));
    // with the step on, the detail is another
    remap_world(
        &dir,
        None,
        fine,
        rs,
        Steps::Ab,
        &CoastSettings {
            on: true,
            ..CoastSettings::default()
        },
        &es,
        2,
    )
    .unwrap();
    assert_ne!(f32bits(&read("detail.npy")), bits(&z));
    let _ = std::fs::remove_dir_all(&dir);
}

/// Question 203 (c) off (the default) is the global hold: the heights after the step are the heights
/// before the hold times the global factors, bit for bit, and the report has no `wide_hold` (its JSON
/// no such key).
#[test]
fn wide_hold_off_is_the_global_hold() {
    assert_eq!(CoastSettings::default().hold_width, None);
    let m = strait();
    let mut r = raster(&m);
    let (rep, f) = shift_coasts_fields(&m, &mut r, &binding(), 5, 2);
    assert!(rep.wide_hold.is_none());
    assert!(!serde_json::to_string(&rep).unwrap().contains("wide_hold"));
    let mut z = f.z_pre.clone();
    let row_area: Vec<f64> = (0..r.grid.nlat).map(|i| r.grid.row_area(i)).collect();
    let v = hold_volumes(
        &mut z,
        &row_area,
        r.grid.nlon(),
        (rep.volumes.land_target, rep.volumes.water_target),
    );
    assert_eq!(v, rep.volumes);
    assert!(z.iter().zip(&r.z).all(|(a, b)| a.to_bits() == b.to_bits()));
}

/// Question 203 (c) on: volumes held to round-off, no height changes sign, pixels at W cell spacings
/// or more from the bare margin keep their height bit for bit, the land type and area are the
/// global hold's, and the continental mask is unchanged by the hold.
#[test]
fn wide_hold_holds_volumes_and_signs() {
    let m = strait();
    let r0 = raster(&m);
    let mut ra = r0.clone();
    let rep_a = shift_coasts(&m, &mut ra, &binding(), 5, 2);
    let mut r = r0.clone();
    let s = CoastSettings {
        hold_width: Some(2.0),
        ..binding()
    };
    let (rep, f) = shift_coasts_fields(&m, &mut r, &s, 5, 2);
    let wh = rep.wide_hold.clone().expect("wide hold reported");
    assert!(wh.land_c < 1.0 && wh.water_c < 1.0, "{wh:?}");
    assert!(wh.land_error < 1e-12 && wh.water_error < 1e-12, "{wh:?}");
    assert_eq!(r.continental, ra.continental);
    assert_eq!(rep.land_after, rep_a.land_after);
    let sp = rep.spacing_km / 6371.0;
    let mut far = 0;
    for w in 0..r.z.len() {
        assert_eq!(f.z_pre[w] > 0.0, r.z[w] > 0.0, "pixel {w}");
        if f.distance[w] >= 2.0 * sp {
            assert_eq!(f.z_pre[w].to_bits(), r.z[w].to_bits(), "pixel {w}");
            far += 1;
        }
    }
    assert!(far > 0 && far < r.z.len(), "{far}");
    assert!(wh.band_area > 0.0 && wh.band_area < 1.0, "{wh:?}");
}

/// The propagated distance to the bare margin against a brute-force search over all margin pixels,
/// on a small grid: equal to within a hundredth of a pixel at all but a few pixels and never more
/// than half a pixel off (a nearest-source propagation can miss the true nearest source rarely).
#[test]
fn margin_distance_against_brute_force() {
    let m = world();
    let r = rasterise(
        &m,
        FineGrid { nlat: 60 },
        RasterSettings {
            iterations: 50,
            bound: Some(0.0),
            ..Default::default()
        },
        1,
    );
    let land = r.continental.clone();
    let (nlat, nlon) = (r.grid.nlat, r.grid.nlon());
    let d = margin_distance(&r, &land);
    let mg = margin(&land, nlat, nlon);
    let src: Vec<[f64; 3]> = (0..land.len())
        .filter(|&w| mg[w])
        .map(|w| r.grid.pos(w / nlon, w % nlon))
        .collect();
    assert!(!src.is_empty());
    let step = r.grid.step();
    let mut off = 0;
    for (w, &dw) in d.iter().enumerate() {
        let p = r.grid.pos(w / nlon, w % nlon);
        let b = src
            .iter()
            .map(|q| {
                let c = [p[0] - q[0], p[1] - q[1], p[2] - q[2]];
                2.0 * (0.5 * (c[0] * c[0] + c[1] * c[1] + c[2] * c[2]).sqrt()).asin()
            })
            .fold(f64::INFINITY, f64::min);
        assert!(
            dw >= b - 1e-12 && dw - b <= 0.5 * step,
            "pixel {w}: {dw} {b}"
        );
        if dw - b > 0.01 * step {
            off += 1;
        }
    }
    assert!(off * 100 <= land.len(), "{off} of {}", land.len());
}
