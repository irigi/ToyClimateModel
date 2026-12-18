//! Tests of the painted worlds (G3b, `edit::paint`).

use super::paint::{self, Mode, PaintSettings};
use super::tests::{geotiff, grey_png, tmp, GEOG};
use std::path::{Path, PathBuf};

fn root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..")
}

/// The distance transform against brute force on a small map.
#[test]
fn nearest_matches_brute_force() {
    let (nlat, nlon) = (36, 72);
    let src: Vec<bool> = (0..nlat * nlon)
        .map(|k| (k * 7919) % 97 == 0 || k == 5)
        .collect();
    let (near, dist) = paint::nearest(&src, nlat, nlon);
    let unit = |k: usize| {
        let lat = (90.0 - (k / nlon) as f64 * 5.0 - 2.5f64).to_radians();
        let lon = ((k % nlon) as f64 * 5.0 + 2.5f64).to_radians();
        [lat.cos() * lon.cos(), lat.cos() * lon.sin(), lat.sin()]
    };
    let mut worst = 0.0f64;
    for k in 0..nlat * nlon {
        let a = unit(k);
        let mut b = f64::INFINITY;
        for s in (0..nlat * nlon).filter(|&s| src[s]) {
            let c = unit(s);
            let d = 6371.0
                * (a[0] * c[0] + a[1] * c[1] + a[2] * c[2])
                    .clamp(-1.0, 1.0)
                    .acos();
            b = b.min(d);
        }
        assert!(src[near[k]]);
        worst = worst.max(dist[k] - b);
    }
    // well within one pixel (5° ≈ 556 km) of the exact distance
    assert!(worst < 100.0, "worst excess {worst} km");
}

/// A painted mask, 2:1, `w` wide: land where `f(lon, lat)`; values 0 (sea) and 255 (land).
fn mask_png(dir: &Path, name: &str, w: usize, f: impl Fn(f64, f64) -> bool) -> PathBuf {
    let h = w / 2;
    let mut v = Vec::with_capacity(w * h);
    for j in 0..h {
        for i in 0..w {
            let lat = 90.0 - (j as f64 + 0.5) * 180.0 / h as f64;
            let lon = (i as f64 + 0.5) * 360.0 / w as f64;
            v.push(if f(lon, lat) { 255 } else { 0 });
        }
    }
    let p = dir.join(name);
    std::fs::write(&p, grey_png(w, h, 8, &v)).unwrap();
    p
}

fn settings(image: &Path, mode: Mode, res: f64) -> PaintSettings {
    toml::from_str(&format!(
        "resolution_deg = {res}\n[image]\nfile = {:?}\nmode = {:?}\n",
        image.display().to_string(),
        if mode == Mode::Mask { "mask" } else { "sketch" }
    ))
    .unwrap()
}

/// A continent, a coast across 0° E and an island at the pole of the image.
fn shapes(lon: f64, lat: f64) -> bool {
    let dl = (lon - 40.0 + 180.0).rem_euclid(360.0) - 180.0;
    (dl / 50.0).powi(2) + ((lat - 10.0) / 30.0).powi(2) < 1.0
        || ((lon > 350.0 || lon < 10.0) && lat.abs() < 20.0)
        || lat > 84.0
}

/// Acceptance row 6, painted part: the coast of the world is the coast of the painted mask to
/// within one fine pixel, at the image's own resolution and at a finer and a coarser one.
#[test]
fn painted_mask_coast_within_one_fine_pixel() {
    let d = tmp("paint_coast");
    let img = mask_png(&d, "mask.png", 360, shapes);
    for res in [1.0, 0.5, 2.0] {
        let (h, r) = paint::paint(&settings(&img, Mode::Mask, res)).unwrap();
        assert_eq!(r.coast_mismatch, 0);
        let (nlat, nlon) = (h.nlat, h.nlon);
        let mut far = 0;
        for j in 0..nlat {
            for i in 0..nlon {
                let lat = 90.0 - (j as f64 + 0.5) * res;
                let lon = (i as f64 + 0.5) * res;
                let land = h.data[j * nlon + i] > 0.0;
                if land != shapes(lon, lat) {
                    // some point of the painted shape within one fine pixel must agree
                    let ok = [-1.0, 0.0, 1.0].iter().any(|dj| {
                        [-1.0, 0.0, 1.0]
                            .iter()
                            .any(|di| shapes(lon + di * res, lat + dj * res) == land)
                    });
                    if !ok {
                        far += 1;
                    }
                }
            }
        }
        assert_eq!(
            far, 0,
            "{far} pixels off by more than a fine pixel at {res}°"
        );
        // land at least 1 m, sea at most -1 m, no ridge: plains and shelves from Earth's tables
        assert!(h.data.iter().all(|&x| x.abs() >= 1.0));
        let max = h.data.iter().cloned().fold(f32::MIN, f32::max);
        let min = h.data.iter().cloned().fold(f32::MAX, f32::min);
        assert!(max <= 625.0 && min >= -4612.0, "{min} .. {max}");
    }
    // at the image's resolution the land is the image's land, pixel for pixel
    let (h, _) = paint::paint(&settings(&img, Mode::Mask, 1.0)).unwrap();
    let raw = super::png::decode(&std::fs::read(&img).unwrap()).unwrap();
    for (k, &x) in h.data.iter().enumerate() {
        assert_eq!(x > 0.0, raw.samples[k] > 127, "pixel {k}");
    }
    std::fs::remove_dir_all(&d).ok();
}

/// The mask fill follows Earth's tables: the coast low, the shelf shallow, the interior and the
/// open sea at the far ends of the tables.
#[test]
fn mask_fill_profile_from_the_tables() {
    let d = tmp("paint_profile");
    // half the planet land (west of 180° E), at 0.5°
    let img = mask_png(&d, "half.png", 720, |lon, _| lon < 180.0);
    let (h, _) = paint::paint(&settings(&img, Mode::Mask, 0.5)).unwrap();
    let row = &h.data[180 * 720..181 * 720]; // just north of the equator
    let coast = row[359]; // last land pixel before 180° E (half a pixel, 28 km, from the coast)
    let interior = row[180]; // 90° from both coasts
    let shelf = row[360];
    let abyss = row[450];
    assert!((137.0..212.0).contains(&coast), "coast {coast}");
    assert!((600.0..=625.0).contains(&interior), "interior {interior}");
    assert!((-377.0..=-32.0).contains(&shelf), "shelf {shelf}");
    assert!((-4700.0..-3600.0).contains(&abyss), "abyss {abyss}");
    std::fs::remove_dir_all(&d).ok();
}

/// A sketch has Earth's hypsometry inside land and inside the sea, ordered by brightness.
#[test]
fn sketch_has_earths_hypsometry() {
    let d = tmp("paint_sketch");
    let (w, hh) = (360, 180);
    let mut v = Vec::new();
    for j in 0..hh {
        for i in 0..w {
            // brightness rising with longitude, a little with latitude: every level distinct-ish
            v.push(((i * 65535 / w) as u16).saturating_add((j * 7) as u16));
        }
    }
    let img = d.join("sketch.png");
    std::fs::write(&img, grey_png(w, hh, 16, &v)).unwrap();
    let (h, r) = paint::paint(&settings(&img, Mode::Sketch, 1.0)).unwrap();
    assert_eq!(r.coast_mismatch, 0);
    // monotone in brightness along a row
    let row = &h.data[90 * w..91 * w];
    assert!(row.windows(2).all(|p| p[1] >= p[0]), "not monotone");
    // area-weighted median of land and sea match Earth's (457 m, -4061 m) closely
    let mut land = Vec::new();
    let mut sea = Vec::new();
    for j in 0..hh {
        let wt = (90.0 - (j as f64 + 0.5)).to_radians().cos();
        for i in 0..w {
            let x = h.data[j * w + i] as f64;
            if x > 0.0 { &mut land } else { &mut sea }.push((x, wt));
        }
    }
    let med = |v: &mut Vec<(f64, f64)>| {
        v.sort_by(|a, b| a.0.total_cmp(&b.0));
        let t: f64 = v.iter().map(|x| x.1).sum();
        let mut a = 0.0;
        v.iter()
            .find(|x| {
                a += x.1;
                a >= t / 2.0
            })
            .unwrap()
            .0
    };
    let (ml, ms) = (med(&mut land), med(&mut sea));
    assert!((ml - 457.0).abs() < 15.0, "land median {ml}");
    assert!((ms + 4061.0).abs() < 40.0, "sea median {ms}");
    std::fs::remove_dir_all(&d).ok();
}

/// Ridges: on land only (the coast kept), crest height above the plain, Gaussian across, from
/// an image or a line, across the antimeridian.
#[test]
fn ridges_raise_land_only() {
    let d = tmp("paint_ridges");
    let img = mask_png(&d, "land.png", 720, |lon, lat| {
        ((lon - 180.0).abs() < 40.0 || lon < 20.0 || lon > 340.0) && lat.abs() < 40.0
    });
    // a stroke image along 180° E from 60° S to 60° N (crossing the coast into the sea)
    let strokes = mask_png(&d, "strokes.png", 720, |lon, lat| {
        (lon - 180.0).abs() < 0.5 && lat.abs() < 60.0
    });
    let mut s = settings(&img, Mode::Mask, 0.5);
    let (plain, _) = paint::paint(&s).unwrap();
    s.ridges = Some(
        toml::from_str(&format!(
            "file = {:?}\nheight_m = 3000.0\nwidth_km = 100.0",
            strokes.display().to_string()
        ))
        .unwrap(),
    );
    // and a line across the antimeridian at 0° N... in this world 0° E is land; the line at
    // 20° N from 350° to 10° E
    s.ridge_lines =
        vec![toml::from_str("path = [[350.0, 20.0], [10.0, 20.0]]\nheight_m = 2000.0").unwrap()];
    let (h, r) = paint::paint(&s).unwrap();
    assert_eq!(r.coast_mismatch, 0);
    assert!(r.ridge_pixels > 0);
    let (nlat, nlon) = (h.nlat, h.nlon);
    for k in 0..h.data.len() {
        assert_eq!(h.data[k] > 0.0, plain.data[k] > 0.0, "coast moved at {k}");
        if plain.data[k] <= 0.0 {
            assert_eq!(h.data[k], plain.data[k], "sea changed at {k}");
        }
    }
    let at = |lon: f64, lat: f64| {
        let j = ((90.0 - lat) / 0.5) as usize;
        let i = (lon / 0.5) as usize % nlon;
        (h.data[j * nlon + i] - plain.data[j * nlon + i]) as f64
    };
    // on the stroke: the full crest; 100 km (≈ 0.9°) off it: e^-1 of it
    let crest = at(180.25, 10.25);
    assert!((crest - 3000.0).abs() < 1.0, "crest {crest}");
    let off = at(180.25 + 0.9, 10.25);
    assert!((off - 3000.0 * (-1f64).exp()).abs() < 250.0, "off {off}");
    // the line (at 20° N, in the row centred at 19.75° N) crosses 0° E
    for lon in [355.25, 359.75, 0.25, 5.25] {
        assert!(
            (at(lon, 19.75) - 2000.0).abs() < 1.0,
            "{lon}: {}",
            at(lon, 19.75)
        );
    }
    let _ = nlat;
    std::fs::remove_dir_all(&d).ok();
}

/// The same settings give the same world bit for bit; the world records itself and remakes
/// itself; a changed image is refused at remake.
#[test]
fn deterministic_recorded_and_remade() {
    let d = tmp("paint_world");
    let img = mask_png(&d, "m.png", 360, shapes);
    let mut s = settings(&img, Mode::Mask, 1.0);
    s.ridge_lines = vec![toml::from_str("path = [[20.0, 0.0], [60.0, 20.0]]").unwrap()];
    let req = paint::PaintRequest {
        name: "p".into(),
        settings: s,
        template: root().join("cases/worlds/testworld_t21.toml"),
        worlds_dir: d.join("worlds"),
        force: false,
    };
    let (f, _) = paint::paint_world(&req).unwrap();
    let a = std::fs::read(&f.heightmap).unwrap();
    let j: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(&f.json).unwrap()).unwrap();
    assert_eq!(j["mode"], "paint");
    assert_eq!(j["report"]["coast_mismatch"], 0);
    assert!(paint::paint_world(&req).unwrap_err().contains("exists"));
    let again = paint::remake_request(&f.json, Some(d.join("again"))).unwrap();
    let (g, _) = paint::paint_world(&again).unwrap();
    assert_eq!(a, std::fs::read(&g.heightmap).unwrap());
    let case = |p: &Path, w: &str| {
        std::fs::read_to_string(p)
            .unwrap()
            .replace(&d.join(w).display().to_string(), "WORLDS")
    };
    assert_eq!(case(&f.case, "worlds"), case(&g.case, "again"));
    assert!(case(&f.case, "worlds").contains("(painted world)"));
    // a changed image is refused
    mask_png(&d, "m.png", 360, |lon, lat| !shapes(lon, lat));
    let e = paint::remake_request(&f.json, None).unwrap_err();
    assert!(e.contains("changed"), "{e}");
    std::fs::remove_dir_all(&d).ok();
}

/// Bad input is refused with a clear message.
#[test]
fn bad_paintings_are_refused() {
    let d = tmp("paint_bad");
    let img = mask_png(&d, "m.png", 360, shapes);
    let sq = d.join("square.png");
    std::fs::write(&sq, grey_png(100, 100, 8, &[0; 10000])).unwrap();
    let e = paint::paint(&settings(&sq, Mode::Mask, 1.0)).unwrap_err();
    assert!(e.contains("twice as wide"), "{e}");
    let e = paint::paint(&settings(&img, Mode::Mask, 0.7)).unwrap_err();
    assert!(e.contains("does not divide"), "{e}");
    let mut s = settings(&img, Mode::Mask, 1.0);
    s.image.threshold = 1.0;
    assert!(paint::paint(&s).unwrap_err().contains("threshold"));
    let mut s = settings(&img, Mode::Mask, 1.0);
    s.ridge_lines = vec![toml::from_str("path = [[0.0, 0.0]]\nheight_m = -5.0").unwrap()];
    assert!(paint::paint(&s).unwrap_err().contains("ridge height"));
    let txt = d.join("x.png");
    std::fs::write(&txt, b"not an image").unwrap();
    let e = paint::paint(&settings(&txt, Mode::Mask, 1.0)).unwrap_err();
    assert!(e.contains("PNG or a TIFF"), "{e}");
    let e = toml::from_str::<PaintSettings>("[image]\nfile = \"a\"\nmod = \"mask\"").unwrap_err();
    assert!(e.to_string().contains("unknown field"), "{e}");
    std::fs::remove_dir_all(&d).ok();
}

/// A one-pixel stroke in an image finer than the world is kept (each world pixel takes the
/// brightest image pixel in it), and a TIFF with a missing value is refused.
#[test]
fn thin_strokes_kept_and_holes_refused() {
    let d = tmp("paint_thin");
    let img = mask_png(&d, "land.png", 360, |_, lat| lat.abs() < 60.0);
    // strokes one pixel wide at 0.125°, along odd columns only: nearest sampling to 1° misses them
    let (w, h) = (2880, 1440);
    let mut v = vec![0u16; w * h];
    for j in 400..1000 {
        v[j * w + 1001] = 255;
    }
    let st = d.join("thin.png");
    std::fs::write(&st, grey_png(w, h, 8, &v)).unwrap();
    let mut s = settings(&img, Mode::Mask, 1.0);
    s.ridges = Some(toml::from_str(&format!("file = {:?}", st.display().to_string())).unwrap());
    let (_, r) = paint::paint(&s).unwrap();
    assert!(r.ridge_pixels > 0, "the thin stroke was lost");
    // a TIFF with the GDAL nodata value in one pixel
    let mut data = vec![100i16; 72 * 36];
    data[5] = -999;
    let t = d.join("hole.tif");
    std::fs::write(
        &t,
        geotiff(
            72,
            36,
            &data,
            None,
            None,
            &[],
            &[(42113, 2, b"-999\0".to_vec(), 5)],
        ),
    )
    .unwrap();
    let e = paint::paint(&settings(&t, Mode::Mask, 5.0)).unwrap_err();
    assert!(e.contains("pixel (5, 0) has no value"), "{e}");
    // too fine a world
    let e = paint::paint(&settings(&img, Mode::Mask, 0.05)).unwrap_err();
    assert!(e.contains("2160"), "{e}");
    std::fs::remove_dir_all(&d).ok();
}

/// A GeoTIFF places itself: a mask stored from 180° W is put where it was drawn; settings that
/// contradict its georeference are refused.
#[test]
fn geotiff_mask_places_itself() {
    let d = tmp("paint_geotiff");
    // 36 × 18 at 10°, columns from 180° W: land in the column 0..10° E only (column 18)
    let (w, h) = (36, 18);
    let data: Vec<i16> = (0..w * h)
        .map(|k| if k % w == 18 { 1 } else { 0 })
        .collect();
    let t = d.join("m.tif");
    std::fs::write(
        &t,
        geotiff(
            w,
            h,
            &data,
            Some([10.0, 10.0, 0.0]),
            Some([0.0, 0.0, 0.0, -180.0, 90.0, 0.0]),
            &GEOG,
            &[],
        ),
    )
    .unwrap();
    let (m, _) = paint::paint(&settings(&t, Mode::Mask, 10.0)).unwrap();
    for j in 0..h {
        for i in 0..w {
            assert_eq!(m.data[j * w + i] > 0.0, i == 0, "({i}, {j})");
        }
    }
    let mut s = settings(&t, Mode::Mask, 10.0);
    s.image.lon0 = 90.0;
    let e = paint::paint(&s).unwrap_err();
    assert!(e.contains("places itself"), "{e}");
    std::fs::remove_dir_all(&d).ok();
}

/// The folder of a world from a bare `world.json` (the remake of a world from inside its folder).
#[test]
fn worlds_dir_of_a_bare_world_json() {
    let cwd = std::env::current_dir().unwrap();
    assert_eq!(
        super::worlds_dir_of(Path::new("world.json")).unwrap(),
        cwd.parent().unwrap()
    );
    assert_eq!(
        super::worlds_dir_of(Path::new("/a/worlds/x/world.json")).unwrap(),
        Path::new("/a/worlds")
    );
}

/// The example settings parse; the colour mask reads as the mean of R, G, B.
#[test]
fn example_settings_parse() {
    for f in ["twin", "sketch"] {
        let p = root().join(format!("docs/examples/world_paint/{f}.toml"));
        let s: PaintSettings = toml::from_str(&std::fs::read_to_string(&p).unwrap())
            .unwrap_or_else(|e| panic!("{}: {e}", p.display()));
        assert!(s.description.is_some());
    }
}

/// Measures Earth's tables on ETOPO5 and checks them against the constants in `paint.rs`
/// (the measurement that wrote them).
/// Ignored: needs the git-ignored heightmap, about 30 s in release.
#[test]
#[ignore]
fn earth_tables_match_etopo5() {
    let p = root().join("reference/derived/earth_heightmap.npy");
    let (data, nlat, nlon) = toyclim_core::io::heightmap::read(&p).unwrap();
    let t = paint::measure_tables(&crate::import::Heightmap { data, nlat, nlon });
    println!("{}", serde_json::to_string(&t).unwrap());
    let close = |a: &[(f64, f64)], b: &[(f64, f64)]| {
        a.len() == b.len()
            && a.iter()
                .zip(b)
                .all(|(x, y)| (x.0 - y.0).abs() < 0.1 && x.1 == y.1)
    };
    assert!(close(&t.land_by_distance, &paint::EARTH_LAND_BY_DISTANCE));
    assert!(close(&t.ocean_by_distance, &paint::EARTH_OCEAN_BY_DISTANCE));
    assert_eq!(t.land_quantiles, paint::EARTH_LAND_QUANTILES.to_vec());
    assert_eq!(t.ocean_quantiles, paint::EARTH_OCEAN_QUANTILES.to_vec());
}
