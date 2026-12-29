//! SPEC.md P10, G5, acceptance rows (a) and (b), on a small world.

use super::*;
use crate::generate::GenerateSettings;
use crate::world::{generate_world, GenerateRequest};
use std::path::PathBuf;

fn tmp(tag: &str) -> PathBuf {
    let d = std::env::temp_dir().join(format!("toyclim_history_{tag}_{}", std::process::id()));
    std::fs::remove_dir_all(&d).ok();
    std::fs::create_dir_all(&d).unwrap();
    d
}

fn request(dir: &Path, name: &str, threads: usize, history_myr: Option<f64>) -> GenerateRequest {
    GenerateRequest {
        name: name.into(),
        seed: 7,
        settings: GenerateSettings {
            level: 3,
            myr: 200.0,
            nlat: 90,
            ..Default::default()
        },
        template: PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("../../cases/worlds/testworld_t21.toml"),
        worlds_dir: dir.into(),
        force: true,
        threads,
        snapshots_myr: vec![50.0],
        history_myr,
        fine: None,
    }
}

/// Every file of a history folder, by name.
fn files(world: &Path) -> Vec<(String, Vec<u8>)> {
    let mut v: Vec<_> = std::fs::read_dir(world.join(FOLDER))
        .unwrap()
        .map(|e| {
            let e = e.unwrap();
            (
                e.file_name().into_string().unwrap(),
                std::fs::read(e.path()).unwrap(),
            )
        })
        .collect();
    v.sort();
    v
}

/// The moment of a `moment*.csv` against moment `t` of the history: every stored number, printed as the CSV
/// prints it, is the CSV's text.
fn same_as_csv(h: &History, t: usize, csv: &Path) {
    let text = std::fs::read_to_string(csv).unwrap();
    let mut lines = text.lines();
    let head: Vec<&str> = lines.next().unwrap().split(',').collect();
    // column of the CSV, field, decimals printed
    let columns = [
        ("piece", "piece", 0),
        ("plate", "plate", 0),
        ("continental", "continental", 0),
        ("thickness_m", "thickness", 1),
        ("elevation_m", "elevation", 1),
        ("age_myr", "age", 3),
        ("belt_myr", "belt", 3),
    ];
    let mut n = 0;
    for (w, line) in lines.enumerate() {
        let row: Vec<&str> = line.split(',').collect();
        for (column, field, digits) in columns {
            let text = row[head.iter().position(|c| *c == column).unwrap()];
            let v = h.field(field, t).unwrap()[w];
            if text.is_empty() {
                assert!(v.is_nan(), "{column}, cell {w}: {v}, none in the CSV");
                continue;
            }
            assert_eq!(format!("{v:.digits$}"), text, "{column}, cell {w}");
        }
        n += 1;
    }
    assert_eq!(n, h.meta.cells);
}

/// Rows (a) and (b): the heightmap, the save and the last moment's CSV are the same bytes with and without
/// a history; the history's files are the same bytes on 1 and 8 threads; its moments are the start, the
/// multiples of the interval and the end; the last one, and one on the way, are those of the CSV files.
#[test]
fn history_changes_nothing_and_is_the_moments() {
    let dir = tmp("rows_ab");
    let (off, _) = generate_world(&request(&dir, "off", 1, None)).unwrap();
    let (on, report) = generate_world(&request(&dir, "on", 1, Some(30.0))).unwrap();
    let (on8, _) = generate_world(&request(&dir, "on8", 8, Some(30.0))).unwrap();
    for f in [
        "heightmap.npy",
        "plates.json",
        "moment.csv",
        "moment_50.csv",
    ] {
        let a = std::fs::read(off.dir.join(f)).unwrap();
        assert!(a == std::fs::read(on.dir.join(f)).unwrap(), "{f}");
        assert!(
            a == std::fs::read(on8.dir.join(f)).unwrap(),
            "{f}, 8 threads"
        );
    }
    assert!(!off.dir.join(FOLDER).exists());
    let (f1, f8) = (files(&on.dir), files(&on8.dir));
    assert_eq!(f1.len(), FIELDS.len() + 1);
    for (a, b) in f1.iter().zip(&f8) {
        assert_eq!(a.0, b.0);
        assert!(a.1 == b.1, "{}: 1 and 8 threads differ", a.0);
    }

    let h = History::read(&on.dir).unwrap();
    let times: Vec<f64> = h.meta.moments.iter().map(|m| m.time_myr).collect();
    // the first step to reach each multiple; the step is 10 Myr / n at any level
    assert_eq!(times[0], 0.0);
    assert_eq!(times.len(), 8, "{times:?}");
    for (k, t) in times[..7].iter().enumerate() {
        assert!((t - 30.0 * k as f64).abs() < 10.0 && *t >= 30.0 * k as f64 - 1e-6);
    }
    assert_eq!(times[7], report.time_myr);
    same_as_csv(&h, 7, &on.dir.join("moment.csv"));
    assert_eq!(h.meta.moments[7].sea_level_m, report.sea_level_m);
    assert_eq!(h.meta.joins.len(), report.joins);
    assert_eq!(h.meta.splits.len(), report.rifts);
    assert_eq!(h.meta.hotspots.len(), 10);
    // every plate drawn has a motion
    for (t, m) in h.meta.moments.iter().enumerate() {
        for p in h.field("plate", t).unwrap() {
            assert!(m.plates.iter().any(|q| q.plate as f32 == *p), "plate {p}");
        }
        // at the start too
        assert!(m.plates.iter().any(|q| q.omega > 0.0), "moment {t} at rest");
    }

    // made again without a history: the old one goes
    let mut again = request(&dir, "on", 1, None);
    again.settings.myr = 20.0;
    again.snapshots_myr.clear();
    generate_world(&again).unwrap();
    assert!(!on.dir.join(FOLDER).exists());
    std::fs::remove_dir_all(&dir).ok();
}

/// A moment on the way is that of `--snapshots` at the same time.
#[test]
fn a_moment_on_the_way_is_the_snapshot() {
    let dir = tmp("snapshot");
    let mut r = request(&dir, "w", 2, Some(25.0));
    r.settings.myr = 60.0;
    let (w, _) = generate_world(&r).unwrap();
    let h = History::read(&w.dir).unwrap();
    same_as_csv(&h, 2, &w.dir.join("moment_50.csv"));
    std::fs::remove_dir_all(&dir).ok();
}

/// Two pieces are on top of one another only where they belong to different plates, also at the moment
/// of a join; every moment of the history is looked at, and it has a join.
#[test]
fn joined_plates_do_not_converge() {
    let mut r = request(Path::new(""), "", 2, None).settings;
    r.level = 2;
    let mut rec = Recorder::new(1e-3, r.myr, r.level).unwrap();
    let h = crate::generate::history_each(7, &r, 2, |h, _| rec.observe(h));
    let hist = rec.finish(&h, 7);
    assert!(!hist.meta.joins.is_empty());
    let mut pairs = 0;
    for (t, m) in hist.meta.moments.iter().enumerate() {
        let (piece, plate) = (
            hist.field("piece", t).unwrap(),
            hist.field("plate", t).unwrap(),
        );
        // the plate of a piece, where the piece shows
        let of = |id: u64| piece.iter().position(|p| *p == id as f32).map(|w| plate[w]);
        for o in &m.on_top {
            pairs += 1;
            if let (Some(a), Some(b)) = (of(o.pieces.0), of(o.pieces.1)) {
                assert_ne!(a, b, "moment {t}: {o:?}");
            }
        }
    }
    assert!(pairs > 0);
}

/// Bad intervals are refused before the history runs; a damaged or foreign folder is refused.
#[test]
fn refusals() {
    for bad in [0.0, -1.0, f64::NAN, f64::INFINITY] {
        assert!(Recorder::new(bad, 500.0, 5).is_err(), "{bad}");
    }
    assert!(Recorder::new(2.5, 500.0, 5).is_ok());
    assert!(Recorder::new(1.0, 1000.0, 8).is_err(), "21 GB");
    let dir = tmp("refusals");
    assert!(History::read(&dir).is_err());
    let mut r = request(&dir, "w", 1, Some(10.0));
    r.settings.myr = 20.0;
    r.snapshots_myr.clear();
    let (w, _) = generate_world(&r).unwrap();
    assert!(History::read(&w.dir).is_ok());
    let p = w.dir.join(FOLDER).join("history.json");
    let good = std::fs::read_to_string(&p).unwrap();
    for (from, to) in [
        ("\"format\":1", "\"format\":2"),
        ("\"level\":3", "\"level\":4"),
    ] {
        assert!(good.contains(from));
        std::fs::write(&p, good.replacen(from, to, 1)).unwrap();
        assert!(History::read(&w.dir).is_err(), "{to}");
    }
    std::fs::write(&p, good).unwrap();
    std::fs::remove_file(w.dir.join(FOLDER).join("age.npy")).unwrap();
    assert!(History::read(&w.dir).is_err());
    std::fs::remove_dir_all(&dir).ok();
}
