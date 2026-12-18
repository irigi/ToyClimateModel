//! Tests of the alternative Earths (G3b, `edit::earth`): each edit on a synthetic map, row 6
//! (no edits = the base), the remake from `world.json`, the example settings.

use super::earth::{self, EarthRequest, EarthSettings, Edit, PathSpec, Region, StraitAction};
use crate::import::Heightmap;
use std::path::PathBuf;

fn root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..")
}

fn tmp(tag: &str) -> PathBuf {
    let d = std::env::temp_dir().join(format!("toyclim_earth_{tag}_{}", std::process::id()));
    std::fs::remove_dir_all(&d).ok();
    std::fs::create_dir_all(&d).unwrap();
    d
}

/// 1° map: ocean at −4000 m with a shelf, a continent (lon 20–60, lat 10–50) with a range
/// along lon 40, an island at lon 200, lat −20, a strait-like gap at lon 100.
fn synthetic() -> Heightmap {
    let (nlat, nlon) = (180, 360);
    let mut data = vec![0f32; nlat * nlon];
    for j in 0..nlat {
        let lat = 90.0 - (j as f64 + 0.5);
        for i in 0..nlon {
            let lon = i as f64 + 0.5;
            let mut h = -4000.0 + 10.0 * ((i * 7 + j * 3) % 11) as f64;
            if (20.0..60.0).contains(&lon) && (10.0..50.0).contains(&lat) {
                h = 300.0 + 3000.0 * (-((lon - 40.0) / 3.0).powi(2)).exp();
            } else if (15.0..65.0).contains(&lon) && (5.0..55.0).contains(&lat) {
                h = -150.0; // shelf
            }
            if ((lon - 200.0).powi(2) + (lat + 20.0).powi(2)).sqrt() < 4.0 {
                h = 500.0;
            }
            // two land masses with a 2° sea gap at lon 100–102, lat −10..10
            if (90.0..100.0).contains(&lon) && (-10.0..10.0).contains(&lat) {
                h = 200.0;
            }
            if (102.0..112.0).contains(&lon) && (-10.0..10.0).contains(&lat) {
                h = 200.0;
            }
            data[j * nlon + i] = h as f32;
        }
    }
    Heightmap { data, nlat, nlon }
}

fn at(h: &Heightmap, lon: f64, lat: f64) -> f32 {
    let j = ((90.0 - lat) / 180.0 * h.nlat as f64).floor() as usize;
    let i = (lon.rem_euclid(360.0) / 360.0 * h.nlon as f64).floor() as usize;
    h.data[j * h.nlon + i]
}

fn bx(w: f64, e: f64, s: f64, n: f64) -> Region {
    Region {
        bbox: Some([w, e, s, n]),
        ..Default::default()
    }
}

#[test]
fn no_edits_is_the_base_exactly() {
    let b = synthetic();
    let (h, r) = earth::apply(&b, &[]).unwrap();
    assert!(r.is_empty());
    assert_eq!(
        h.data.iter().map(|x| x.to_bits()).collect::<Vec<_>>(),
        b.data.iter().map(|x| x.to_bits()).collect::<Vec<_>>()
    );
    // a sea-level shift of 0 and a factor of 1 change nothing either
    let (h, r) = earth::apply(
        &b,
        &[
            Edit::SeaLevel { shift_m: 0.0 },
            Edit::ScaleRange {
                region: bx(20.0, 60.0, 10.0, 50.0),
                factor: 1.0,
                base_m: None,
                taper_deg: 2.0,
            },
        ],
    )
    .unwrap();
    assert_eq!(h, b);
    assert_eq!((r[0].pixels_changed, r[1].pixels_changed), (0, 0));
}

#[test]
fn sea_level_shift() {
    let b = synthetic();
    let (h, r) = earth::apply(&b, &[Edit::SeaLevel { shift_m: -120.0 }]).unwrap();
    for (x, y) in b.data.iter().zip(&h.data) {
        assert_eq!(*y, (*x as f64 + 120.0) as f32);
    }
    // the shelf at −150 m stays sea, the continent and island stay land: land unchanged here
    assert_eq!(r[0].land_before, r[0].land_after);
    let (_, r) = earth::apply(&b, &[Edit::SeaLevel { shift_m: -200.0 }]).unwrap();
    assert!(r[0].land_after > r[0].land_before + 0.005, "{:?}", r[0]);
}

#[test]
fn scale_range_removes_the_range_with_a_taper() {
    let b = synthetic();
    let e = Edit::ScaleRange {
        region: bx(30.0, 50.0, 15.0, 45.0),
        factor: 0.0,
        base_m: Some(300.0),
        taper_deg: 2.0,
    };
    let (h, r) = earth::apply(&b, &[e]).unwrap();
    assert_eq!(r[0].settled["base_m"], 300.0);
    // inside: flattened to the base exactly
    assert_eq!(at(&h, 40.5, 30.5), 300.0);
    assert_eq!(at(&h, 35.5, 20.5), 300.0);
    // within the taper (1° outside): between the base and the original
    let (o, n) = (at(&b, 29.5, 30.5) as f64, at(&h, 29.5, 30.5) as f64);
    assert!(n >= 300.0 && n <= o, "{o} {n}");
    // beyond the taper, and the ocean: unchanged
    assert_eq!(at(&h, 25.5, 30.5), at(&b, 25.5, 30.5));
    assert_eq!(at(&h, 40.5, 52.5), at(&b, 40.5, 52.5));
    // half the relief kept with factor 0.5
    let e = Edit::ScaleRange {
        region: bx(30.0, 50.0, 15.0, 45.0),
        factor: 0.5,
        base_m: Some(300.0),
        taper_deg: 0.0,
    };
    let (h, _) = earth::apply(&b, &[e]).unwrap();
    let x = at(&b, 40.5, 30.5) as f64;
    assert_eq!(
        at(&h, 40.5, 30.5),
        (x + (300.0 + 0.5 * (x - 300.0) - x)) as f32
    );
    // the base from the rim: the rim of the continent's middle is its plain at ~300 m
    let e = Edit::ScaleRange {
        region: bx(36.0, 44.0, 8.0, 52.0),
        factor: 0.0,
        base_m: None,
        taper_deg: 3.0,
    };
    let (_, r) = earth::apply(&b, &[e]).unwrap();
    let base = r[0].settled["base_m"].as_f64().unwrap();
    assert!((300.0..700.0).contains(&base), "{base}");
}

#[test]
fn straits_open_and_close() {
    let b = synthetic();
    let close = Edit::Strait {
        action: StraitAction::Close,
        region: Some(bx(99.0, 103.0, -5.0, 5.0)),
        path: None,
        width_km: 300.0,
        depth_m: 1000.0,
        height_m: 150.0,
    };
    let (h, r) = earth::apply(&b, &[close]).unwrap();
    assert_eq!(at(&h, 100.5, 0.5), 150.0); // the gap is closed
    assert_eq!(at(&h, 99.5, 0.5), 200.0); // land untouched
    assert_eq!(at(&h, 100.5, 7.5), at(&b, 100.5, 7.5)); // outside the region
    assert!(r[0].land_after > r[0].land_before);
    // open a channel across the western land mass along lat 0
    let open = Edit::Strait {
        action: StraitAction::Open,
        region: None,
        path: Some(PathSpec::Points(vec![[89.0, 0.0], [101.0, 0.0]])),
        width_km: 250.0,
        depth_m: 800.0,
        height_m: 200.0,
    };
    let (h, _) = earth::apply(&b, &[open]).unwrap();
    for lon in [90.5, 95.5, 99.5] {
        assert_eq!(at(&h, lon, 0.5), -800.0, "{lon}");
        assert_eq!(at(&h, lon, -0.5), -800.0, "{lon}");
    }
    // 250 km wide: ±1.12° of latitude
    assert_eq!(at(&h, 95.5, 3.5), 200.0);
    // deeper sea stays as deep
    assert_eq!(at(&h, 88.5, 0.5), at(&b, 88.5, 0.5).min(-800.0));
}

#[test]
fn move_is_rigid() {
    let b = synthetic();
    // the island, turned about the north pole by 10° (ten whole columns): shifted exactly
    let mv = |angle: f64| Edit::Move {
        region: bx(194.0, 206.0, -26.0, -14.0),
        pole: Some([0.0, 90.0]),
        angle_deg: Some(angle),
        to: None,
        shelf_m: 0.0,
        gap_depth_m: 4000.0,
    };
    let (h, r) = earth::apply(&b, &[mv(10.0)]).unwrap();
    for j in 0..b.nlat {
        for i in 0..b.nlon {
            let src = b.data[j * b.nlon + (i + b.nlon - 10) % b.nlon];
            let lon = i as f64 + 0.5;
            let lat = 90.0 - (j as f64 + 0.5);
            let was_island = ((lon - 10.0 - 200.0).powi(2) + (lat + 20.0).powi(2)).sqrt() < 4.0;
            let old_island = ((lon - 200.0).powi(2) + (lat + 20.0).powi(2)).sqrt() < 4.0;
            let got = h.data[j * b.nlon + i];
            if was_island {
                assert_eq!(got, src, "({lon}, {lat})");
            } else if old_island {
                assert_eq!(got, -4000.0, "gap at ({lon}, {lat})");
            } else {
                assert_eq!(got, b.data[j * b.nlon + i]);
            }
        }
    }
    assert_eq!(r[0].land_before, r[0].land_after);
    // a full turn returns the map unchanged
    let (h, _) = earth::apply(&b, &[mv(360.0)]).unwrap();
    assert_eq!(h, b);
    // to a point: the centroid lands within a pixel of it, the heights carried unchanged
    let to = Edit::Move {
        region: bx(194.0, 206.0, -26.0, -14.0),
        pole: None,
        angle_deg: None,
        to: Some([160.0, 30.0]),
        shelf_m: 0.0,
        gap_depth_m: 4000.0,
    };
    let (h, r) = earth::apply(&b, &[to]).unwrap();
    let c = r[0].settled["centroid_to"].as_array().unwrap();
    assert!(
        (c[0].as_f64().unwrap() - 160.0).abs() < 1e-9
            && (c[1].as_f64().unwrap() - 30.0).abs() < 1e-9
    );
    assert_eq!(at(&h, 160.5, 30.5), 500.0);
    assert_eq!(at(&h, 200.5, -20.5), -4000.0);
    let island = |m: &Heightmap| m.data.iter().filter(|&&x| x == 500.0).count();
    let (n0, n1) = (island(&b), island(&h));
    assert!(
        (n1 as f64 - n0 as f64 * (20f64.to_radians().cos() / 30f64.to_radians().cos())).abs()
            < 0.1 * n0 as f64,
        "{n0} {n1}"
    );
}

#[test]
fn bad_settings_are_refused() {
    let b = synthetic();
    let two = Region {
        preset: Some("panama".into()),
        bbox: Some([0.0, 1.0, 0.0, 1.0]),
        polygon: None,
    };
    let e = Edit::ScaleRange {
        region: two,
        factor: 0.0,
        base_m: None,
        taper_deg: 1.0,
    };
    assert!(earth::apply(&b, &[e]).unwrap_err().contains("exactly one"));
    assert!(Region::parse("alps")
        .unwrap_err()
        .contains("unknown preset"));
    assert!(Region::parse("box:1,2,3").is_err());
    // regions of 180° of longitude or more, or none, are refused; a box across 180° works
    for b in [
        "box:-180,180,-90,-60",
        "box:10,10,0,5",
        "box:-90,180,0,5",
        "box:0,360,0,5",
    ] {
        let e = Region::parse(b).unwrap().polygon().unwrap_err();
        assert!(e.contains("less than 180"), "{b}: {e}");
    }
    let wide = Region {
        polygon: Some(vec![[0.0, 0.0], [100.0, 0.0], [200.0, 10.0]]),
        ..Default::default()
    };
    assert!(wide.polygon().unwrap_err().contains("spans"));
    let across = Edit::Strait {
        action: StraitAction::Close,
        region: Some(Region::parse("box:170,-170,-5,5").unwrap()),
        path: None,
        width_km: 300.0,
        depth_m: 1000.0,
        height_m: 150.0,
    };
    let (h, _) = earth::apply(&b, &[across]).unwrap();
    assert_eq!(at(&h, 175.5, 0.5), 150.0);
    assert_eq!(at(&h, 185.5, 0.5), 150.0);
    assert_eq!(at(&h, 165.5, 0.5), at(&b, 165.5, 0.5));
    let e = Edit::Move {
        region: bx(194.0, 206.0, -26.0, -14.0),
        pole: Some([0.0, 90.0]),
        angle_deg: Some(1.0),
        to: Some([0.0, 0.0]),
        shelf_m: 0.0,
        gap_depth_m: 4000.0,
    };
    assert!(earth::apply(&b, &[e]).unwrap_err().contains("not both"));
    let e = Edit::Strait {
        action: StraitAction::Close,
        region: None,
        path: Some(PathSpec::Preset("panama".into())),
        width_km: 300.0,
        depth_m: 1000.0,
        height_m: 200.0,
    };
    assert!(earth::apply(&b, &[e])
        .unwrap_err()
        .contains("needs a region"));
    let e = Edit::ScaleRange {
        region: bx(0.0, 0.1, 0.0, 0.1),
        factor: 0.0,
        base_m: None,
        taper_deg: 0.0,
    };
    assert!(earth::apply(&b, &[e])
        .unwrap_err()
        .contains("no pixel centre"));
}

/// The example settings parse, and a world made from settings is made again from its
/// `world.json` byte for byte; a changed base is refused.
#[test]
fn settings_examples_and_remake() {
    for f in [
        "earth_sea_level_only_m120",
        "earth_no_tibet",
        "earth_panama_open",
    ] {
        let p = root().join(format!("docs/examples/world_edits/{f}.toml"));
        let s: EarthSettings = toml::from_str(&std::fs::read_to_string(&p).unwrap())
            .unwrap_or_else(|e| panic!("{}: {e}", p.display()));
        assert_eq!(s.edits.len(), 1, "{f}");
        assert!(s.description.is_some(), "{f}");
    }
    // the −120 m world says what it is (owner, question 128)
    let p = root().join("docs/examples/world_edits/earth_sea_level_only_m120.toml");
    let s: EarthSettings = toml::from_str(&std::fs::read_to_string(&p).unwrap()).unwrap();
    assert!(s
        .description
        .unwrap()
        .starts_with("Sea level only, not an ice-age world"));
    let d = tmp("remake");
    let base = d.join("base.npy");
    let b = synthetic();
    toyclim_core::io::npy::write(&base, &b.data, &[b.nlat, b.nlon]).unwrap();
    let settings: EarthSettings = toml::from_str(&format!(
        r#"
description = """A "test" world \\ with a backslash
and a second line"""
[base]
file = "{}"
[[edit]]
kind = "scale_range"
region = {{ box = [30.0, 50.0, 15.0, 45.0] }}
factor = 0.2
[[edit]]
kind = "move"
region = {{ box = [194.0, 206.0, -26.0, -14.0] }}
to = [150.0, -35.0]
shelf_m = 0.0
[[edit]]
kind = "strait"
action = "open"
path = [[89.0, 0.0], [101.0, 0.0]]
[[edit]]
kind = "sea_level"
shift_m = -50.0
"#,
        base.display()
    ))
    .unwrap();
    let req = EarthRequest {
        name: "alt".into(),
        settings,
        template: root().join("cases/worlds/testworld_t21.toml"),
        worlds_dir: d.join("worlds"),
        force: false,
    };
    let (w, reports) = earth::earth_world(&req).unwrap();
    assert_eq!(reports.len(), 4);
    let read = |w: &crate::world::WorldFiles| -> Vec<Vec<u8>> {
        [&w.heightmap, &w.json, &w.case]
            .iter()
            .map(|p| std::fs::read(p).unwrap())
            .collect()
    };
    let first = read(&w);
    assert!(earth::earth_world(&req).unwrap_err().contains("exists"));
    let again = earth::remake_request(&w.json, None).unwrap();
    let (w2, _) = earth::earth_world(&again).unwrap();
    assert_eq!(read(&w2), first);
    let j: serde_json::Value = serde_json::from_slice(&first[1]).unwrap();
    assert_eq!(j["mode"], "earth");
    let desc = "A \"test\" world \\ with a backslash\nand a second line";
    assert_eq!(j["description"], desc);
    assert_eq!(j["edits"][1]["kind"], "move");
    let case = String::from_utf8(first[2].clone()).unwrap();
    assert!(
        case.starts_with("# World alt, written by `toyclim world earth`"),
        "{case}"
    );
    let t: toml::Table = toml::from_str(&case).unwrap();
    let td = t["description"].as_str().unwrap();
    assert!(
        td.starts_with(&format!("World alt ({desc}); from template:")),
        "{td}"
    );
    // the base changed: refused
    let mut b2 = b.clone();
    b2.data[0] += 1.0;
    toyclim_core::io::npy::write(&base, &b2.data, &[b2.nlat, b2.nlon]).unwrap();
    assert!(earth::remake_request(&w.json, None)
        .unwrap_err()
        .contains("changed"));
    std::fs::remove_dir_all(&d).ok();
}

/// Row 6 on ETOPO: the alternative Earth with no edits gives the ETOPO5 heightmap exactly, so
/// the same geography at every truncation (ignored: data not in git).
#[test]
#[ignore]
fn etopo5_with_no_edits_is_etopo5() {
    let p = root().join(earth::ETOPO5_HEIGHTMAP);
    if !p.exists() {
        eprintln!("skipped: {} missing", p.display());
        return;
    }
    let d = tmp("row6");
    let mut settings = EarthSettings::default();
    settings.base.file = p.clone();
    let req = EarthRequest {
        name: "etopo5_none".into(),
        settings,
        template: root().join("cases/worlds/testworld_t21.toml"),
        worlds_dir: d.clone(),
        force: true,
    };
    let (w, _) = earth::earth_world(&req).unwrap();
    let (a, _, _) = toyclim_core::io::heightmap::read(&w.heightmap).unwrap();
    let (e, _, _) = toyclim_core::io::heightmap::read(&p).unwrap();
    assert!(a.iter().zip(&e).all(|(x, y)| x.to_bits() == y.to_bits()));
    std::fs::remove_dir_all(&d).ok();
}

/// Found in the 30-day runs: a path changed pixels near its antimeridian (the ends of a segment
/// were unwrapped one by one). Only pixels near the path may change.
#[test]
fn edits_stay_local_at_the_antimeridian_of_the_path() {
    let b = synthetic();
    let open = Edit::Strait {
        action: StraitAction::Open,
        region: None,
        path: Some(PathSpec::Points(vec![[-79.95, 9.75], [-79.5, 8.6]])),
        width_km: 300.0,
        depth_m: 1000.0,
        height_m: 200.0,
    };
    let (h, _) = earth::apply(&b, &[open]).unwrap();
    for j in 0..b.nlat {
        for i in 0..b.nlon {
            if h.data[j * b.nlon + i] != b.data[j * b.nlon + i] {
                let lon = i as f64 + 0.5;
                assert!((lon - 280.0).abs() < 3.0, "pixel at lon {lon} changed");
            }
        }
    }
    let e = Edit::ScaleRange {
        region: bx(30.0, 50.0, 15.0, 45.0),
        factor: 0.0,
        base_m: Some(300.0),
        taper_deg: 2.0,
    };
    let (h, _) = earth::apply(&b, &[e]).unwrap();
    for j in 0..b.nlat {
        for i in 0..b.nlon {
            if h.data[j * b.nlon + i] != b.data[j * b.nlon + i] {
                let lon = i as f64 + 0.5;
                assert!((27.0..53.0).contains(&lon), "pixel at lon {lon} changed");
            }
        }
    }
}
