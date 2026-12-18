//! Tests of G3a (P10 rows 6, ETOPO part, and 7), written before the import code ran.

use crate::import::{self, Format, Heightmap, Layout};
use crate::world::{self, ImportRequest};
use std::path::{Path, PathBuf};
use toyclim_core::surface::geography;
use toyclim_core::Transform;

fn tmp(tag: &str) -> PathBuf {
    let d = std::env::temp_dir().join(format!("toyclim_terrain_{tag}_{}", std::process::id()));
    std::fs::remove_dir_all(&d).ok();
    std::fs::create_dir_all(&d).unwrap();
    d
}

fn root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..")
}

/// A synthetic world, 90 × 180, metres: two continents with a range, ocean basins, whole
/// metres (so that int16 and float32 hold it exactly).
fn synthetic() -> Heightmap {
    let (nlat, nlon) = (90, 180);
    let mut data = Vec::with_capacity(nlat * nlon);
    for j in 0..nlat {
        let lat = 90.0 - (j as f64 + 0.5) * 2.0;
        for i in 0..nlon {
            let lon = (i as f64 + 0.5) * 2.0;
            let c1 = ((lat - 30.0) / 25.0).powi(2) + ((lon - 60.0) / 40.0).powi(2);
            let c2 = ((lat + 20.0) / 30.0).powi(2) + ((lon - 250.0) / 30.0).powi(2);
            let mut h = -4000.0 + 300.0 * (lon.to_radians() * 3.0).sin();
            if c1 < 1.0 {
                h = 800.0 * (1.0 - c1) + 3000.0 * (-((lon - 70.0) / 4.0).powi(2)).exp();
            }
            if c2 < 1.0 {
                h = 1500.0 * (1.0 - c2);
            }
            data.push(h.round() as f32);
        }
    }
    Heightmap { data, nlat, nlon }
}

fn write_npy_f64(path: &Path, h: &Heightmap) {
    let d: Vec<f64> = h.data.iter().map(|&x| x as f64).collect();
    toyclim_core::io::npy::write(path, &d, &[h.nlat, h.nlon]).unwrap();
}

/// Geography of a heightmap file at truncation `m` (as `primitive::setup` builds it).
fn geography_of(path: &Path, m: usize) -> (Vec<f64>, Vec<toyclim_core::Real>) {
    let tr = Transform::new(m, 6.371e6);
    let (h, nlat, nlon) = toyclim_core::io::heightmap::read(path).unwrap();
    let g = geography::from_heightmap(&tr, 9.81, &h, nlat, nlon, 0.1);
    (g.land_fraction, g.phis)
}

fn request(
    dir: &Path,
    name: &str,
    source: PathBuf,
    format: Format,
    layout: Layout,
) -> ImportRequest {
    ImportRequest {
        name: name.into(),
        source,
        format,
        layout,
        vertical: import::Vertical::default(),
        template: root().join("cases/worlds/testworld_t21.toml"),
        worlds_dir: dir.to_path_buf(),
        force: false,
    }
}

fn bits<T: Copy + Into<f64>>(v: &[T]) -> Vec<u64> {
    v.iter().map(|&x| x.into().to_bits()).collect()
}

/// Row 7: the imported world gives, at T21 and T42, the land fraction and orography that
/// `geography.rs` gives for the source file directly, bitwise; also from a south-first,
/// 180°-west int16 file of the same map.
#[test]
fn import_reproduces_the_geography_of_the_source() {
    let dir = tmp("row7");
    let h = synthetic();
    let src = dir.join("src.npy");
    write_npy_f64(&src, &h);
    let w = world::import_world(&request(
        &dir,
        "syn",
        src.clone(),
        Format::Npy,
        Layout::default(),
    ))
    .unwrap();
    // the same map stored south-first, column 0 at 180° W, as little-endian int16
    let raw = dir.join("src.i16");
    let mut bytes = Vec::new();
    for j in (0..h.nlat).rev() {
        for i in 0..h.nlon {
            let x = h.data[j * h.nlon + (i + h.nlon / 2) % h.nlon] as i16;
            bytes.extend_from_slice(&x.to_le_bytes());
        }
    }
    std::fs::write(&raw, bytes).unwrap();
    let layout = Layout {
        south_first: true,
        lon0: -180.0,
    };
    let fmt = Format::parse("i16le:90x180").unwrap();
    let w2 = world::import_world(&request(&dir, "syn_raw", raw, fmt, layout)).unwrap();
    for m in [21, 42] {
        let (lf0, ph0) = geography_of(&src, m);
        for path in [&w.heightmap, &w2.heightmap] {
            let (lf, ph) = geography_of(path, m);
            assert_eq!(
                bits(&lf),
                bits(&lf0),
                "land fraction T{m} {}",
                path.display()
            );
            assert_eq!(bits(&ph), bits(&ph0), "orography T{m} {}", path.display());
        }
        let lf_mean = lf0.iter().sum::<f64>() / lf0.len() as f64;
        assert!(lf_mean > 0.05 && lf_mean < 0.6, "T{m} land {lf_mean}");
    }
    std::fs::remove_dir_all(&dir).ok();
}

#[test]
fn orientation() {
    let h = Heightmap {
        data: vec![1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0],
        nlat: 2,
        nlon: 4,
    };
    let flip = import::orient(
        h.clone(),
        Layout {
            south_first: true,
            lon0: 0.0,
        },
    )
    .unwrap();
    assert_eq!(flip.data, vec![5.0, 6.0, 7.0, 8.0, 1.0, 2.0, 3.0, 4.0]);
    // column 0 at 90° W (= 270° E): source column 0 goes to column 3
    let turn = import::orient(
        h.clone(),
        Layout {
            south_first: false,
            lon0: -90.0,
        },
    )
    .unwrap();
    assert_eq!(turn.data, vec![2.0, 3.0, 4.0, 1.0, 6.0, 7.0, 8.0, 5.0]);
    assert_eq!(
        import::orient(
            h.clone(),
            Layout {
                south_first: false,
                lon0: 360.0
            }
        )
        .unwrap(),
        h
    );
    assert!(import::orient(
        h,
        Layout {
            south_first: false,
            lon0: 45.0
        }
    )
    .is_err());
}

#[test]
fn formats_parse() {
    assert_eq!(Format::parse("npy").unwrap(), Format::Npy);
    assert_eq!(Format::parse("etopo5").unwrap(), Format::ETOPO5);
    assert_eq!(
        Format::parse("i16be:2160x4320").unwrap(),
        Format::RawI16Be {
            nlat: 2160,
            nlon: 4320
        }
    );
    // G3b: the image formats (PNG was refused before G3b)
    for (s, f) in [
        ("png", Format::Png),
        ("tiff", Format::Tiff),
        ("geotiff", Format::GeoTiff),
        ("auto", Format::Auto),
    ] {
        assert_eq!(Format::parse(s).unwrap(), f);
        assert_eq!(f.name(), s);
    }
    for bad in ["gif", "i16be:2160", "i16le:ax4", "f32:2x2"] {
        assert!(Format::parse(bad).is_err(), "{bad}");
    }
    assert_eq!(Format::ETOPO5.name(), "etopo5");
}

/// Same source, same files, byte for byte; an existing world is not replaced without force;
/// a bad name is refused.
#[test]
fn import_is_deterministic_and_careful() {
    let dir = tmp("det");
    let src = dir.join("src.npy");
    write_npy_f64(&src, &synthetic());
    let a = world::import_world(&request(
        &dir,
        "a",
        src.clone(),
        Format::Npy,
        Layout::default(),
    ))
    .unwrap();
    let read = |w: &world::WorldFiles| {
        (
            std::fs::read(&w.heightmap).unwrap(),
            std::fs::read(&w.json).unwrap(),
            std::fs::read_to_string(&w.case).unwrap(),
        )
    };
    let first = read(&a);
    assert!(world::import_world(&request(
        &dir,
        "a",
        src.clone(),
        Format::Npy,
        Layout::default()
    ))
    .is_err());
    let mut r = request(&dir, "a", src.clone(), Format::Npy, Layout::default());
    r.force = true;
    let again = world::import_world(&r).unwrap();
    assert_eq!(read(&again), first);
    assert!(
        world::import_world(&request(&dir, "../x", src, Format::Npy, Layout::default())).is_err()
    );
    let bad = dir.join("bad.npy");
    toyclim_core::io::npy::write(&bad, &[0.0f32, 1.0, 2.0e6, 0.0], &[2, 2]).unwrap();
    assert!(import::read(&bad, Format::Npy, Layout::default()).is_err());
    let json: serde_json::Value = serde_json::from_slice(&first.1).unwrap();
    assert_eq!(json["shape"], serde_json::json!([90, 180]));
    assert_eq!(json["source"]["format"], "npy");
    std::fs::remove_dir_all(&dir).ok();
}

#[test]
fn hypsometry_of_a_half_land_planet() {
    // northern hemisphere land at 1000 m, southern ocean at 4000 m depth
    let (nlat, nlon) = (6, 4);
    let data = (0..nlat * nlon)
        .map(|p| if p / nlon < 3 { 1000.0 } else { -4000.0 })
        .collect();
    let y = import::hypsometry(&Heightmap { data, nlat, nlon });
    assert!((y.land_fraction - 0.5).abs() < 1e-12);
    assert!((y.mean_land_m - 1000.0).abs() < 1e-9);
    assert!((y.mean_ocean_depth_m - 4000.0).abs() < 1e-9);
    assert_eq!(
        (y.min_m, y.max_m, y.histogram_from_m),
        (-4000.0, 1000.0, -4000.0)
    );
    assert_eq!(y.histogram_500m.len(), 11);
    assert!(
        (y.histogram_500m[0] - 0.5).abs() < 1e-12 && (y.histogram_500m[10] - 0.5).abs() < 1e-12
    );
}

/// The world TOML: geography set, the rest of the template kept, Earth-only templates refused.
#[test]
fn world_case_from_template() {
    let template = std::fs::read_to_string(root().join("cases/worlds/testworld_t21.toml")).unwrap();
    let case = world::world_case(&template, "w", Path::new("worlds/w/heightmap.npy")).unwrap();
    let t: toml::Table = case.parse().unwrap();
    let orig: toml::Table = template.parse().unwrap();
    assert_eq!(
        t["surface"]["geography"].as_str(),
        Some("worlds/w/heightmap.npy")
    );
    for key in [
        "truncation",
        "levels",
        "dt",
        "radiation",
        "clouds",
        "convection",
    ] {
        assert_eq!(t.get(key), orig.get(key), "{key}");
    }
    assert_eq!(t["surface"]["ocean"], orig["surface"]["ocean"]);
    let earth =
        std::fs::read_to_string(root().join("cases/bench/p5_gate/t21_gate_a.toml")).unwrap();
    assert!(world::world_case(&earth, "w", Path::new("h.npy")).is_err());
    assert!(
        world::world_case("schema = 1\nmodel = \"primitive\"", "w", Path::new("h.npy")).is_err()
    );
}

/// Row 6, ETOPO part: ETOPO5 imported with all edits off is the model's Earth heightmap
/// (`reference/derived/earth_heightmap.npy`, from `tools/fetch_reference.py`) bit for bit, so
/// the geography at T21 and T42 is the same. Needs the git-ignored reference data.
#[test]
#[ignore = "needs reference/raw/etopo5/ETOPO5.DAT and reference/derived/earth_heightmap.npy"]
fn etopo5_import_is_the_earth_heightmap() {
    let dir = tmp("etopo");
    let src = root().join("reference/raw/etopo5/ETOPO5.DAT");
    let w = world::import_world(&request(
        &dir,
        "earth",
        src,
        Format::ETOPO5,
        Layout::default(),
    ))
    .unwrap();
    let reference = root().join("reference/derived/earth_heightmap.npy");
    let (a, sa) = toyclim_core::io::npy::read::<f32>(&w.heightmap).unwrap();
    let (b, sb) = toyclim_core::io::npy::read::<f32>(&reference).unwrap();
    assert_eq!(sa, sb);
    assert_eq!(bits(&a), bits(&b));
    for m in [21, 42] {
        let (lf0, ph0) = geography_of(&reference, m);
        let (lf, ph) = geography_of(&w.heightmap, m);
        assert_eq!(bits(&lf), bits(&lf0));
        assert_eq!(bits(&ph), bits(&ph0));
    }
    std::fs::remove_dir_all(&dir).ok();
}
