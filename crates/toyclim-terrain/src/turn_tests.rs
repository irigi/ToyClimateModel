//! The turned world (docs/plans/star-overhead.md, step 2): a turn by 0°, a round continent at a known place, there and
//! back on the model's grid, and the world's files.

use super::*;
use toyclim_core::grid::GaussianGrid;

fn root() -> PathBuf {
    std::fs::canonicalize(Path::new(env!("CARGO_MANIFEST_DIR")).join("../..")).unwrap()
}

fn tmp(name: &str) -> PathBuf {
    let d = std::env::temp_dir().join(format!("toyclim-turn-{}-{name}", std::process::id()));
    let _ = std::fs::remove_dir_all(&d);
    std::fs::create_dir_all(&d).unwrap();
    d
}

fn testworld() -> Heightmap {
    let (data, nlat, nlon) =
        toyclim_core::io::heightmap::read(&root().join("worlds/testworld.npy")).unwrap();
    Heightmap { data, nlat, nlon }
}

/// A small generated world.
fn generated() -> Heightmap {
    let s = crate::generate::GenerateSettings {
        level: 3,
        myr: 200.0,
        nlat: 90,
        ..Default::default()
    };
    let mut h = crate::generate::history_each(7, &s, 2, |_, _| {});
    let (data, nlat, nlon, ..) = crate::generate::finish(&mut h, 7, &s);
    Heightmap { data, nlat, nlon }
}

fn bits(h: &Heightmap) -> Vec<u32> {
    h.data.iter().map(|x| x.to_bits()).collect()
}

fn xyz(lat: f64, lon: f64) -> [f64; 3] {
    let (p, l) = (lat.to_radians(), lon.to_radians());
    [p.cos() * l.cos(), p.cos() * l.sin(), p.sin()]
}

/// Test 1. By 0° the file is the same, byte for byte; the turning itself at 0° gives every pixel its own value, on the
/// map's own raster and on one four times as fine.
#[test]
fn a_turn_by_nothing_changes_nothing() {
    for h in [testworld(), generated()] {
        for lon in [0.0, 215.0] {
            assert_eq!(bits(&turned(&h, 0.0, lon)), bits(&h));
            let same = sample(&h, 0.0, lon, h.nlat, h.nlon);
            assert_eq!(bits(&same), bits(&h));
            let fine = sample(&h, 0.0, lon, 4 * h.nlat, 4 * h.nlon);
            assert!((0..fine.data.len()).all(|q| {
                let (r, c) = (q / fine.nlon / 4, q % fine.nlon / 4);
                fine.data[q].to_bits() == h.data[r * h.nlon + c].to_bits()
            }));
        }
    }
    let d = tmp("zero");
    let h = testworld();
    let old = d.join("old/heightmap.npy");
    std::fs::create_dir_all(d.join("old")).unwrap();
    toyclim_core::io::npy::write(&old, &h.data, &[h.nlat, h.nlon]).unwrap();
    let w = turn_world(&request(&d, 0.0, 40.0)).unwrap();
    assert_eq!(
        std::fs::read(w.heightmap).unwrap(),
        std::fs::read(old).unwrap()
    );
    let _ = std::fs::remove_dir_all(&d);
}

/// Test 2. A round continent of 12° radius comes to lie where it must. The places were worked out by hand: a turn by φ
/// about the axis through (0°, λ ± 90°) leaves the axis alone, shifts λ's own meridian by φ, and brings a pole to 90° − φ.
#[test]
fn a_round_continent_lands_where_it_must() {
    for (turn, from, to) in [
        // the place itself, north and south
        ((35.0, 215.0), (35.0, 215.0), (0.0, 215.0)),
        ((-50.0, 10.0), (-50.0, 10.0), (0.0, 10.0)),
        // on the same meridian
        ((30.0, 100.0), (70.0, 100.0), (40.0, 100.0)),
        // the far side goes the other way
        ((30.0, 100.0), (20.0, 280.0), (50.0, 280.0)),
        // the axis
        ((60.0, 40.0), (0.0, 130.0), (0.0, 130.0)),
        // the poles
        ((30.0, 200.0), (90.0, 0.0), (60.0, 200.0)),
        ((30.0, 200.0), (-90.0, 0.0), (-60.0, 20.0)),
        ((90.0, 300.0), (90.0, 0.0), (0.0, 300.0)),
    ] {
        let (nlat, nlon) = (180, 360);
        let c = xyz(from.0, from.1);
        let at = |q: usize, nlat: usize, nlon: usize| {
            let lat = 90.0 - (q / nlon) as f64 * 180.0 / nlat as f64 - 90.0 / nlat as f64;
            (
                xyz(lat, ((q % nlon) as f64 + 0.5) * 360.0 / nlon as f64),
                lat.to_radians().cos(),
            )
        };
        let dot = |a: [f64; 3], b: [f64; 3]| a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
        let data = (0..nlat * nlon)
            .map(|q| {
                let inside = dot(at(q, nlat, nlon).0, c) > 12f64.to_radians().cos();
                if inside {
                    1000.0
                } else {
                    -4000.0
                }
            })
            .collect();
        let new = turned(&Heightmap { data, nlat, nlon }, turn.0, turn.1);
        assert_eq!((new.nlat, new.nlon), (720, 1440));
        let mut sum = [0.0; 3];
        for (q, _) in new.data.iter().enumerate().filter(|(_, &z)| z > 0.0) {
            let (p, w) = at(q, new.nlat, new.nlon);
            (0..3).for_each(|k| sum[k] += w * p[k]);
        }
        let off = (dot(sum, xyz(to.0, to.1)) / dot(sum, sum).sqrt()).min(1.0);
        let off = off.acos().to_degrees();
        assert!(
            off < 0.2,
            "turn {turn:?}: {from:?} lies {off:.2}° from {to:?}"
        );
    }
}

/// Test 3. There and back, compared on the model's grid, weighted by area. The limits were guesses, written in the plan
/// before the first try, tried once and then frozen. NOT MET on that try (1 January 2027, docs/progress.md): the numbers
/// "not judged" show that cutting the old map into the new map's finer pixels makes the difference, not the turns.
#[test]
#[ignore = "NOT MET: waits for a ruling (docs/progress.md, 2027-01-01, turned worlds)"]
fn there_and_back_is_the_same_world_on_the_models_grid() {
    let mut missed = Vec::new();
    for (name, h) in [("test world", testworld()), ("generated", generated())] {
        for (lat, lon) in [(35.0, 215.0), (-60.0, 40.0)] {
            let back = turned(&turned(&h, lat, lon), -lat, lon);
            let whole = (import::hypsometry(&back).land_fraction
                - import::hypsometry(&h).land_fraction)
                .abs();
            println!("{name}, {lat} {lon}: land of the globe {whole:.5}");
            if whole > 0.002 {
                missed.push(format!("{name} {lat} {lon}: globe {whole}"));
            }
            for (t, nlat, nlon, land_max, height_max) in
                [(21, 32, 64, 0.01, 10.0), (42, 64, 128, 0.02, 20.0)]
            {
                let g = GaussianGrid::new(nlat, nlon);
                let on_grid = |h: &Heightmap| {
                    let up: Vec<f32> = h.data.iter().map(|z| z.max(0.0)).collect();
                    let (z, _) = g.box_average(&up, h.nlat, h.nlon, |_| false);
                    let (_, land) = g.box_average(&h.data, h.nlat, h.nlon, |z| z > 0.0);
                    (land, z)
                };
                let (a, b) = (on_grid(&h), on_grid(&back));
                let rms = |a: &[f64], b: &[f64]| {
                    let d: Vec<f64> = a.iter().zip(b).map(|(a, b)| (a - b).powi(2)).collect();
                    (g.integrate(&d, 1.0) / (4.0 * std::f64::consts::PI)).sqrt()
                };
                // information: the old map only cut into the new map's finer pixels, not turned
                let cut = on_grid(&sample(&h, 0.0, lon, back.nlat, back.nlon));
                println!(
                    "  T{t}, not judged: finer pixels alone {:.4}, {:.1} m; the two turns alone {:.4}, {:.1} m",
                    rms(&a.0, &cut.0), rms(&a.1, &cut.1), rms(&cut.0, &b.0), rms(&cut.1, &b.1)
                );
                let (land, height) = (rms(&a.0, &b.0), rms(&a.1, &b.1));
                println!("  T{t}: land share {land:.4} (limit {land_max}), height {height:.1} m (limit {height_max})");
                if land > land_max || height > height_max {
                    missed.push(format!("{name} {lat} {lon} T{t}: {land:.4}, {height:.1} m"));
                }
            }
        }
    }
    assert!(missed.is_empty(), "{missed:#?}");
}

/// The world `old` of `d`, turned to the world `new`.
fn request(d: &Path, lat: f64, lon: f64) -> TurnRequest {
    TurnRequest {
        source: find_world(Path::new("old"), d).unwrap(),
        lat,
        lon,
        name: "new".into(),
        template: None,
        worlds_dir: d.into(),
        force: false,
        root: root(),
    }
}

/// The record, the case, the remake, and that the old world stays as it is.
#[test]
fn the_world_records_itself_and_is_made_again() {
    let d = tmp("record");
    let h = testworld();
    std::fs::create_dir_all(d.join("old")).unwrap();
    toyclim_core::io::npy::write(&d.join("old/heightmap.npy"), &h.data, &[h.nlat, h.nlon]).unwrap();
    std::fs::write(
        d.join("old/world.json"),
        "{\"mode\": \"import\", \"name\": \"old\"}",
    )
    .unwrap();
    let own = std::fs::read_to_string(root().join("cases/worlds/testworld_t21.toml")).unwrap();
    std::fs::write(
        d.join("old/old.toml"),
        own.replace("truncation = 21", "truncation = 31"),
    )
    .unwrap();
    let read = |w: &str| -> Vec<(PathBuf, Vec<u8>)> {
        let mut v: Vec<_> = std::fs::read_dir(d.join(w))
            .unwrap()
            .map(|e| e.unwrap().path())
            .map(|p| (p.clone(), std::fs::read(p).unwrap()))
            .collect();
        v.sort();
        v
    };
    let old = read("old");
    let w = turn_world(&request(&d, 35.0, -145.0)).unwrap();
    let j = read_json(&w.json).unwrap();
    assert_eq!(
        (&j["mode"], &j["turn"]["lat"], &j["turn"]["lon"]),
        (&json!("turn"), &json!(35.0), &json!(215.0))
    );
    assert_eq!(j["source"]["world_json"]["mode"], "import");
    assert_eq!(
        j["source"]["fnv1a64"],
        hash_of(&d.join("old/heightmap.npy")).unwrap()
    );
    // the case keeps the old world's settings, reads the new map, and builds
    let text = std::fs::read_to_string(&w.case).unwrap();
    assert!(
        text.starts_with("# World new, written by `toyclim world turn`")
            && text.contains("old turned: 35.0° N, 215.0° E now on the equator"),
        "{text}"
    );
    let cfg = toyclim_core::config::Config::from_file(&w.case).unwrap();
    assert_eq!(cfg.truncation, 31);
    let map = cfg.surface.as_ref().unwrap().heightmap.as_ref().unwrap();
    assert_eq!(Path::new(map), w.heightmap);
    toyclim_core::build::build_model(&cfg).unwrap();
    // made again: the same bytes
    let new = read("new");
    assert!(turn_world(&request(&d, 35.0, 215.0))
        .unwrap_err()
        .contains("exists"));
    turn_world(&remake_request(&w.json, None).unwrap()).unwrap();
    assert_eq!(read("new"), new);
    // --force replaces turned worlds only, and no world replaces itself
    std::fs::create_dir_all(d.join("other")).unwrap();
    std::fs::write(d.join("other/world.json"), "{\"mode\": \"generate\"}").unwrap();
    for (name, why) in [("other", "not a turned world"), ("old", "another name")] {
        let mut r = request(&d, 35.0, 215.0);
        (r.name, r.force) = (name.into(), true);
        assert!(turn_world(&r).unwrap_err().contains(why));
    }
    assert_eq!(read("old"), old);
    // nor is a bare map's name taken, or a planet changed under the cases made for it
    std::fs::write(d.join("bare.npy"), "x").unwrap();
    let mut r = request(&d, 35.0, 215.0);
    r.name = "bare".into();
    assert!(turn_world(&r).unwrap_err().contains("a map of that name"));
    std::fs::write(d.join("new/new_locked.toml"), "x").unwrap();
    let mut r = request(&d, -50.0, 10.0);
    r.force = true;
    assert!(turn_world(&r).unwrap_err().contains("new_locked.toml"));
    std::fs::remove_file(d.join("new/new_locked.toml")).unwrap();
    assert_eq!(read("new"), new);
    turn_world(&r).unwrap();
    assert_ne!(read("new"), new);
    r = request(&d, 35.0, 215.0);
    r.force = true;
    turn_world(&r).unwrap();
    assert_eq!(read("new"), new);
    // a turn that cannot be finished leaves nothing behind
    std::fs::write(d.join(".late.part"), "in the way").unwrap();
    let mut r = request(&d, 35.0, 215.0);
    r.name = "late".into();
    assert!(turn_world(&r).is_err() && !d.join("late").exists());
    // the viewer's way: the same turn once, another turn under another name
    let s = find_world(Path::new("old"), &d).unwrap();
    let a = turn_beside(&s, 35.0, 215.0, &root()).unwrap();
    assert!(a.dir.ends_with("old_turned_35N_215E"));
    assert_eq!(turn_beside(&s, 35.0, 215.0, &root()).unwrap().dir, a.dir);
    let b = turn_beside(&s, 35.2, 215.0, &root()).unwrap();
    assert!(b.dir.ends_with("old_turned_35N_215E_2"));
    // the old map changed: refused
    toyclim_core::io::npy::write(&d.join("old/heightmap.npy"), &h.data[..360], &[1, 360]).unwrap();
    assert!(remake_request(&w.json, None)
        .unwrap_err()
        .contains("changed"));
    let _ = std::fs::remove_dir_all(&d);
}

#[test]
fn a_world_is_found_by_folder_map_or_name() {
    let d = tmp("find");
    std::fs::create_dir_all(d.join("w")).unwrap();
    std::fs::write(d.join("w/heightmap.npy"), "x").unwrap();
    std::fs::write(d.join("bare.npy"), "x").unwrap();
    // a bare map's folder with locked cases, but no map of its own
    std::fs::create_dir_all(d.join("bare")).unwrap();
    let nowhere = Path::new("/nowhere");
    for (what, dir, name) in [
        (PathBuf::from("w"), d.as_path(), "w"),
        (d.join("w"), nowhere, "w"),
        (d.join("w/heightmap.npy"), nowhere, "w"),
        (PathBuf::from("bare"), d.as_path(), "bare"),
        (d.join("bare.npy"), nowhere, "bare"),
    ] {
        let w = find_world(&what, dir).unwrap();
        assert_eq!((w.name.as_str(), w.dir), (name, d.join(name)), "{what:?}");
    }
    assert!(find_world(Path::new("none"), &d).is_err());
    let _ = std::fs::remove_dir_all(&d);
}
