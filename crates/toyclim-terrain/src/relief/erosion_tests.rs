//! Tests of G2 step c (`erosion`).

use super::erosion::{
    drainage, erode, ocean_mask, outlets, products, ErosionSettings, Neighbours, EARTH_RADIUS_M,
};
use super::means::Regions;
use super::raster::{rasterise, RasterSettings};
use super::raster_tests::moment;
use super::FineGrid;

fn pixel_area(fine: FineGrid) -> Vec<f64> {
    (0..fine.nlat)
        .map(|i| fine.row_area(i) * EARTH_RADIUS_M * EARTH_RADIUS_M)
        .collect()
}

fn row_area(fine: FineGrid) -> Vec<f64> {
    (0..fine.nlat).map(|i| fine.row_area(i)).collect()
}

/// A dome island (height falling with the angle from a centre) in an ocean, with a closed pit on it.
fn island(fine: FineGrid) -> Vec<f64> {
    let c = [0.6f64, 0.0, 0.8];
    let pit = fine.pos(fine.nlat / 5, 2);
    (0..fine.len())
        .map(|w| {
            let p = fine.pos(w / fine.nlon(), w % fine.nlon());
            let a = (p[0] * c[0] + p[1] * c[1] + p[2] * c[2])
                .clamp(-1.0, 1.0)
                .acos();
            let b = (p[0] * pit[0] + p[1] * pit[1] + p[2] * pit[2])
                .clamp(-1.0, 1.0)
                .acos();
            let dome = 3000.0 - 6000.0 * a;
            dome - 3000.0 * (-(b / 0.06).powi(2)).exp()
        })
        .collect()
}

/// Neighbours: opposite directions return to the pixel away from the poles; across the pole the neighbour
/// is half a turn around; distances are the great circles (E–W: R cos φ Δλ).
#[test]
fn neighbours_and_distances() {
    let fine = FineGrid { nlat: 36 };
    let nb = Neighbours::new(fine, EARTH_RADIUS_M);
    let nlon = fine.nlon();
    for w in nlon..fine.len() - nlon {
        for k in 0..8 {
            assert_eq!(nb.at(nb.at(w, k), (k + 4) % 8), w);
            assert!(nb.dist(w, k) > 0.0);
        }
    }
    assert_eq!(nb.at(3, 0), 3 + nlon / 2);
    let i = 10;
    let ew = EARTH_RADIUS_M * fine.lat(i).cos() * 2.0 * std::f64::consts::PI / nlon as f64;
    assert!((nb.dist(i * nlon, 2) / ew - 1.0).abs() < 1e-3);
}

/// The ocean is the largest connected set below sea level; a closed pit below sea level on land is not.
#[test]
fn ocean_is_the_largest_basin() {
    let fine = FineGrid { nlat: 60 };
    let z = island(fine);
    let nb = Neighbours::new(fine, EARTH_RADIUS_M);
    let o = ocean_mask(&z, &nb, &row_area(fine));
    let pit = (fine.nlat / 5) * fine.nlon() + 2;
    assert!(z[pit] < 0.0 && !o[pit], "the pit is not ocean");
    assert!(o[fine.len() - 1], "the far side is ocean");
}

/// Drainage: the filled surface is not below the raw one; every land pixel reaches an outlet along
/// receivers that fall strictly on the filled surface; the area arriving at outlets is the land area; the
/// pit becomes a lake unless it is kept.
#[test]
fn drainage_reaches_outlets_and_fills_the_pit() {
    let fine = FineGrid { nlat: 60 };
    let z = island(fine);
    let nb = Neighbours::new(fine, EARTH_RADIUS_M);
    let pa = pixel_area(fine);
    let o = ocean_mask(&z, &nb, &row_area(fine));
    let (out, _) = outlets(&z, &o, fine, &nb, &[]);
    let d = drainage(&z, &out, &o, &nb, &pa, None);
    let nlon = fine.nlon();
    let (mut land, mut arriving) = (0.0, 0.0);
    for w in 0..z.len() {
        assert!(d.filled[w] >= z[w] || out[w]);
        if out[w] {
            continue;
        }
        land += pa[w / nlon];
        let r = d.receiver[w] as usize;
        assert!(d.filled[r] < d.filled[w]);
        if out[r] {
            arriving += d.area[w];
        }
        let (mut v, mut n) = (w, 0);
        while !out[v] {
            v = d.receiver[v] as usize;
            n += 1;
            assert!(n < z.len());
        }
    }
    assert!((arriving / land - 1.0).abs() < 1e-12, "{arriving} {land}");
    let (lakes, basin, len) = products(&z, &d, &out, &nb);
    let pit = (fine.nlat / 5) * nlon + 2;
    assert!(lakes[pit] > 100.0, "{}", lakes[pit]);
    assert!(out[basin[pit] as usize]);
    assert!(len.iter().all(|l| l.is_finite() && *l >= 0.0));
    // kept: the pit is an outlet, no lake
    let p = fine.pos(fine.nlat / 5, 2);
    let (lat, lon) = (p[2].asin().to_degrees(), p[1].atan2(p[0]).to_degrees());
    let (out2, kept) = outlets(&z, &o, fine, &nb, &[[lat, lon]]);
    assert_eq!(kept, 1);
    let d2 = drainage(&z, &out2, &o, &nb, &pa, None);
    let (lakes2, ..) = products(&z, &d2, &out2, &nb);
    assert!(
        lakes2[pit] == 0.0
            && out2.iter().filter(|&&x| x).count() == out.iter().filter(|&&x| x).count() + 1
    );
}

/// A kept point on the slope of a basin with a small dimple between it and the floor: the outlet is the
/// basin's floor, not the dimple (review finding: steepest descent stopped in the first noise pit).
#[test]
fn kept_basin_outlet_is_the_floor() {
    let fine = FineGrid { nlat: 60 };
    let nlon = fine.nlon();
    let nb = Neighbours::new(fine, 1.0);
    // ocean in the south, land 1000 m in the north, a cone-shaped basin around (12, 30), floor 200 m
    let (ci, cj) = (12usize, 30usize);
    let mut z = vec![0.0; fine.nlat * nlon];
    for i in 0..fine.nlat {
        for j in 0..nlon {
            let r = ((i as f64 - ci as f64).powi(2) + (j as f64 - cj as f64).powi(2)).sqrt();
            z[i * nlon + j] = if i >= 40 {
                -3000.0
            } else if r < 8.0 {
                200.0 + 100.0 * r
            } else {
                1000.0
            };
        }
    }
    // a dimple at r = 3 on the way down from the point at r = 5: 350 m, below all its neighbours (≥ 400 m)
    let dimple = (ci - 3) * nlon + cj;
    z[dimple] = 350.0;
    let o: Vec<bool> = z.iter().map(|&h| h < 0.0).collect();
    let p = fine.pos(ci - 5, cj);
    let (lat, lon) = (p[2].asin().to_degrees(), p[1].atan2(p[0]).to_degrees());
    let (out, kept) = outlets(&z, &o, fine, &nb, &[[lat, lon]]);
    assert_eq!(kept, 1);
    let floor = ci * nlon + cj;
    assert!(out[floor] && !out[dimple]);
    // a point that drains to the sea keeps nothing
    let p = fine.pos(45, 3);
    let (lat, lon) = (p[2].asin().to_degrees(), p[1].atan2(p[0]).to_degrees());
    assert_eq!(outlets(&z, &o, fine, &nb, &[[lat, lon]]).1, 0);
}

/// Erosion on a small world: cell means kept on land, incision happens, ocean pixels unchanged, the same
/// result twice (bit for bit).
#[test]
fn erosion_keeps_means_and_is_deterministic() {
    let m = moment(3, |x, rng| {
        let base = if x[2] + 0.3 * x[0] > 0.2 {
            1500.0
        } else {
            -4000.0
        };
        base + 800.0 * (rng.uniform() - 0.5)
    });
    let fine = FineGrid { nlat: 90 };
    let r = rasterise(&m, fine, RasterSettings::default(), 2);
    let reg = Regions::new(&r, m.elevation.len());
    let s = ErosionSettings {
        k: 2e-5,
        length: 1e6,
        ..Default::default()
    };
    let e1 = erode(&r.z, fine, &reg, &m.elevation, &s, None, None);
    let e2 = erode(&r.z, fine, &reg, &m.elevation, &s, None, None);
    assert!(e1.z == e2.z);
    let rep = &e1.report;
    assert_eq!(rep.steps, 10);
    assert!(rep.incision_first > 0.0, "{rep:?}");
    assert!(rep.keep_last.after_max < 1e-6, "{rep:?}");
    let nb = Neighbours::new(fine, EARTH_RADIUS_M);
    let o = ocean_mask(&r.z, &nb, &row_area(fine));
    for (w, &ocean) in o.iter().enumerate() {
        if ocean {
            assert_eq!(e1.z[w], r.z[w]);
        }
    }
    assert!(e1.z != r.z);
}

/// Bad step settings are refused (a zero step would never end).
#[test]
fn settings_checked() {
    use super::erosion::check;
    let ok = ErosionSettings::default();
    assert!(check(&ok).is_ok());
    for (dt, length) in [
        (0.0, 1e6),
        (-1e5, 1e6),
        (f64::NAN, 1e6),
        (1e5, 1e4),
        (1e5, f64::INFINITY),
    ] {
        assert!(
            check(&ErosionSettings {
                dt,
                length,
                ..ok.clone()
            })
            .is_err(),
            "{dt} {length}"
        );
    }
}
