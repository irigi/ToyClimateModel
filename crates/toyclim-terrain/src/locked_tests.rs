//! The writer of locked cases: what it writes loads and says what was asked for.

use super::*;
use toyclim_core::config::Config;

fn root() -> PathBuf {
    std::fs::canonicalize(Path::new(env!("CARGO_MANIFEST_DIR")).join("../..")).unwrap()
}

fn tmp(name: &str) -> PathBuf {
    let d = std::env::temp_dir().join(format!("toyclim-locked-{}-{name}", std::process::id()));
    let _ = std::fs::remove_dir_all(&d);
    std::fs::create_dir_all(&d).unwrap();
    d
}

fn asked(star: StarChoice, light: f64) -> Locked {
    Locked {
        lat: 35.0,
        lon: -145.0,
        star,
        light,
        sea: Sea::Quick,
    }
}

/// A world outside the repository (full paths in the case): the file loads, builds a model, and the star, the light, the
/// year, the sea and the longitude are those asked for; the latitude is only named.
#[test]
fn the_written_case_loads_and_builds() {
    let d = tmp("loads");
    let map = std::fs::read(root().join("worlds/testworld.npy")).unwrap();
    std::fs::create_dir_all(d.join("w")).unwrap();
    std::fs::write(d.join("w/heightmap.npy"), map).unwrap();
    std::fs::write(d.join("w/w.toml"), "the world's own case").unwrap();
    let w = worlds_in(&d);
    assert_eq!(w.len(), 1);
    for (star, light, days) in [
        (StarChoice::Sun, 1361.0, 365.256),
        (BLACK_BODY, 1300.0, 8.8),
    ] {
        let path = asked(star, light).write(&w[0], &root(), &root()).unwrap();
        let text = std::fs::read_to_string(&path).unwrap();
        assert!(
            text.contains("35.0° N, 215.0° E") && text.contains("55° above"),
            "{text}"
        );
        let cfg = Config::from_file(&path).unwrap();
        let o = cfg.orbit.as_ref().unwrap();
        assert!(o.tidally_locked && o.obliquity == 0.0 && o.eccentricity == 0.0);
        assert_eq!(o.substellar_lon, 215.0);
        assert!((o.instellation - light).abs() < 1e-9 * light);
        assert!(
            (o.year.0 / 86400.0 / days - 1.0).abs() < 0.01,
            "{}",
            o.year.0
        );
        let rate = cfg.planet.resolve().unwrap().rotation_rate;
        assert!((rate * o.year.0 / std::f64::consts::TAU - 1.0).abs() < 1e-12);
        assert_eq!(cfg.surface.as_ref().unwrap().mixed_layer_depth, 1.0);
        let m = toyclim_core::build::build_model(&cfg).unwrap();
        assert!(m.field_names().contains(&"tas"));
    }
    assert_eq!(
        std::fs::read_to_string(d.join("w/w.toml")).unwrap(),
        "the world's own case"
    );
    let _ = std::fs::remove_dir_all(&d);
}

/// TRAPPIST-1 at Hab 1's light turns in 6 days; its case names the file, and without the file it is refused with the
/// file's name, not run with a black body.
#[test]
fn a_missing_spectrum_is_refused_by_name() {
    let (a, year) = orbit(&StarChoice::Trappist1, 900.0).unwrap();
    assert!(
        (a - 0.0289).abs() < 1e-4 && (year / 86400.0 - 6.0).abs() < 0.05,
        "{a} {year}"
    );
    let empty = tmp("empty");
    let text = asked(StarChoice::Trappist1, 900.0)
        .case("w", "h.npy", &empty)
        .unwrap();
    let e = Config::parse(&text).unwrap_err().to_string();
    assert!(e.contains("trappist1_btsettl_2600.txt"), "{e}");
    let _ = std::fs::remove_dir_all(&empty);
}

#[test]
fn what_cannot_be_is_refused() {
    let case = |l: Locked| l.case("w", "h.npy", Path::new(""));
    let e = case(asked(StarChoice::AdLeo, 900.0)).unwrap_err();
    assert!(e.contains("luminosity and mass"), "{e}");
    for light in [0.0, 100.0, 3000.0, f64::NAN] {
        assert!(case(asked(StarChoice::Sun, light)).is_err(), "{light}");
    }
    for (t_eff, luminosity, mass) in [
        (1000.0, 0.001, 0.1),
        (3000.0, -1.0, 0.1),
        (3000.0, 0.001, 0.0),
        (f64::NAN, 1.0, 1.0),
        (3000.0, 1e-7, 1.0), // a year below 6 h
    ] {
        let star = StarChoice::BlackBody {
            t_eff,
            luminosity,
            mass,
        };
        assert!(case(asked(star, 900.0)).is_err(), "{star:?}");
    }
    let mut l = asked(StarChoice::Sun, 1361.0);
    l.lat = 91.0;
    assert!(case(l).is_err());
}

/// Same wish: same file. Another wish under the same name: a file beside it, the old one kept.
#[test]
fn no_case_is_overwritten() {
    let d = tmp("keep");
    std::fs::write(d.join("bare.npy"), "x").unwrap();
    std::fs::write(d.join(".hidden.npy"), "x").unwrap();
    std::fs::create_dir_all(d.join("no_map")).unwrap();
    let w = worlds_in(&d);
    assert_eq!(w.len(), 1);
    assert_eq!((w[0].name.as_str(), &w[0].dir), ("bare", &d.join("bare")));
    let mut l = asked(BLACK_BODY, 900.0);
    let a = l.write(&w[0], &d, &d).unwrap();
    assert_eq!(
        a.file_name().unwrap(),
        "bare_locked_215E_blackbody3000_900W_1m.toml"
    );
    assert!(std::fs::read_to_string(&a)
        .unwrap()
        .contains("geography = \"bare.npy\""));
    assert_eq!(l.write(&w[0], &d, &d).unwrap(), a);
    l.lat = -10.0;
    let b = l.write(&w[0], &d, &d).unwrap();
    assert_ne!(a, b);
    assert!(std::fs::read_to_string(&a).unwrap().contains("35.0° N"));
    assert!(std::fs::read_to_string(&b).unwrap().contains("10.0° S"));
    // just west of the meridian the name does not say 360
    l.lon = -0.2;
    assert!(l
        .write(&w[0], &d, &d)
        .unwrap()
        .to_string_lossy()
        .contains("_0E_"));
    let _ = std::fs::remove_dir_all(&d);
}
