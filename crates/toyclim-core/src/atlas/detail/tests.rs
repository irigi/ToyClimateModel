//! Tests of the drawn detail: the seven rules of `docs/plans/fine-detail.md` section 2 and the
//! work order's list (uniform field stays uniform, no seam, no pole bunching; retrograde,
//! slowly rotating, tidally locked and dry planets). The planets' winds below are test
//! inputs built from latitude and longitude; the module itself never sees either.
use super::*;

const R: f64 = 6.371e6;

/// Deterministic pseudo-random numbers in [0, 1) for test inputs.
fn rnd(i: usize, salt: u32) -> f64 {
    hash([i as i64, 7, 3], salt) as f64 / 2f64.powi(32)
}

fn grid(nlat: usize, nlon: usize) -> GaussianGrid {
    GaussianGrid::new(nlat, nlon)
}

/// Cell winds (u, v) of a 3-D wind field `f(r) -> vector` at the cell centres.
fn winds(g: &GaussianGrid, f: impl Fn([f64; 3]) -> [f64; 3]) -> (Vec<f64>, Vec<f64>) {
    let (mut u, mut v) = (Vec::new(), Vec::new());
    for j in 0..g.nlat {
        let (m, c) = (g.mu[j], (1.0 - g.mu[j] * g.mu[j]).sqrt());
        for i in 0..g.nlon {
            let (sl, cl) = g.lon[i].sin_cos();
            let w = f([c * cl, c * sl, m]);
            u.push(-sl * w[0] + cl * w[1]);
            v.push(-m * cl * w[0] - m * sl * w[1] + c * w[2]);
        }
    }
    (u, v)
}

/// A varied model moment: cover with clear and overcast cells, rain with dry cells and cells
/// that rain without cloud (as the model has them), water only under cloud.
fn weather(n: usize) -> (Vec<f64>, Vec<f64>, Vec<f64>) {
    let mut cover = Vec::new();
    let mut rain = Vec::new();
    let mut water = Vec::new();
    for i in 0..n {
        let c = match i % 7 {
            0 => 0.0,
            1 => 1.0,
            _ => rnd(i, 1),
        };
        let r = if c > 0.0 && rnd(i, 2) < 0.5 {
            30.0 * rnd(i, 3).powi(3)
        } else if c == 0.0 && i % 21 == 0 {
            0.4 // raining without cloud
        } else {
            0.0
        };
        cover.push(c);
        rain.push(r);
        water.push(c * 0.1 * rnd(i, 4));
    }
    (cover, rain, water)
}

fn cell_errors(dg: &DetailGrid, f: &[f64], target: &[f64]) -> f64 {
    dg.mean(f)
        .iter()
        .zip(target)
        .map(|(m, t)| (m - t).abs() / t.abs().max(1e-3))
        .fold(0.0, f64::max)
}

#[test]
fn port_of_the_prototype() {
    // values of tools/detail_prototype.py (noise3; pattern on Grid(8, 16, 2), u 10, v −3,
    // 7200 s, seed 1), computed with numpy on 2026-12-17
    let pts = [
        [0.1, 0.2, 0.3],
        [-1.7, 2.25, 5.5],
        [13.3, -7.9, 0.01],
        [100.5, -200.25, 3.75],
    ];
    let want = [
        (
            1,
            [
                -0.49210077966008176,
                0.6515682949268996,
                0.4462654459465614,
                0.5236172656538036,
            ],
        ),
        (
            12345,
            [
                0.47075514071364366,
                -0.033230259651005484,
                0.2932884014545735,
                0.1125413204442971,
            ],
        ),
    ];
    for (seed, vals) in want {
        for (p, w) in pts.iter().zip(vals) {
            assert!((noise3(*p, seed) - w).abs() < 1e-12, "{seed} {p:?}");
        }
    }
    let g = grid(8, 16);
    let dg = DetailGrid::straight(&g, 2);
    let (u, v) = (vec![10.0; 128], vec![-3.0; 128]);
    let p = pattern(
        &dg.positions(),
        &dg.velocities(&dg.positions(), &u, &v),
        &octaves(8, 2, R),
        R,
        7200.0,
        1,
    );
    let want = [
        (0, 0.19998979066521122),
        (17, -0.3872170412662392),
        (100, 0.1350581458052849),
        (255, 0.08122005298715973),
        (511, -0.3270930347236622),
    ];
    for (i, w) in want {
        assert!((p[i] - w).abs() < 1e-9, "{i}: {} vs {w}", p[i]);
    }
}

/// Rules 1 and 6: cell means of cover, rain and water are the model's (1e-6 relative); no
/// cloud where the cell has none, no rain where it has none.
#[test]
fn cell_means_are_kept() {
    let g = grid(32, 64);
    let dg = DetailGrid::new(&g, 4);
    let (cover, rain, water) = weather(g.len());
    let (u, v) = winds(&g, |r| [-12.0 * r[1], 12.0 * r[0], 0.0]);
    let w = CellWeather {
        cover: &cover,
        rain: &rain,
        water: Some(&water),
        u: &u,
        v: &v,
    };
    for t in [0.0, 3.7e5, 1.234e8] {
        let d = draw(&dg, &w, R, t, 7);
        assert!(cell_errors(&dg, &d.cover, &cover) < 1e-6);
        assert!(cell_errors(&dg, &d.rain, &rain) < 1e-6);
        assert!(cell_errors(&dg, d.water.as_ref().unwrap(), &water) < 1e-6);
        let (cs, rs) = (dg.spread(&cover), dg.spread(&rain));
        for p in 0..dg.len() {
            assert!((0.0..=1.0).contains(&d.cover[p]));
            assert!(d.rain[p] >= 0.0 && d.rain[p].is_finite());
            if cs[p] == 0.0 {
                assert_eq!(d.cover[p], 0.0, "cloud in a clear cell");
            }
            if rs[p] == 0.0 {
                assert_eq!(d.rain[p], 0.0, "rain in a dry cell");
            }
        }
    }
}

/// Rule 2: rain falls out of the drawn cloud and cloud water is thickest where the pattern is
/// highest (in cells that have cloud; cells that rain without cloud are the model's own).
#[test]
fn one_pattern_for_everything() {
    let g = grid(32, 64);
    let dg = DetailGrid::new(&g, 4);
    let (cover, rain, water) = weather(g.len());
    let (u, v) = (vec![5.0; g.len()], vec![0.0; g.len()]);
    let w = CellWeather {
        cover: &cover,
        rain: &rain,
        water: Some(&water),
        u: &u,
        v: &v,
    };
    let d = draw(&dg, &w, R, 1e5, 3);
    let cs = dg.spread(&cover);
    let (mut total, mut outside) = (0.0, 0.0);
    for p in 0..dg.len() {
        if cs[p] > 0.0 {
            total += d.rain[p];
            if d.cover[p] < 0.01 {
                outside += d.rain[p];
            }
        }
    }
    println!("rain outside the drawn cloud: {:.5}", outside / total);
    assert!(
        outside < 0.01 * total,
        "rain outside the drawn cloud: {}",
        outside / total
    );
    // the heaviest rain lies under the thickest cloud: in each cloudy, rainy cell, the point of
    // most rain has cloud water in the cell's top quarter (within a cell: the cell means
    // themselves are the model's, independent in these test inputs)
    let (cells, good) = rule2(&dg, &g, &d, &cover, &rain);
    assert!(
        cells > 100 && good as f64 >= 0.9 * cells as f64,
        "{good} of {cells} cells"
    );
}

fn correlation(pairs: &[(f64, f64)]) -> f64 {
    let n = pairs.len() as f64;
    let (ma, mb) = pairs
        .iter()
        .fold((0.0, 0.0), |s, p| (s.0 + p.0 / n, s.1 + p.1 / n));
    let (mut ab, mut aa, mut bb) = (0.0, 0.0, 0.0);
    for &(a, b) in pairs {
        ab += (a - ma) * (b - mb);
        aa += (a - ma) * (a - ma);
        bb += (b - mb) * (b - mb);
    }
    ab / (aa * bb).sqrt()
}

/// Rule 4: the same inputs give the same picture, also after a jump in time and back.
#[test]
fn same_inputs_same_picture() {
    let g = grid(16, 32);
    let dg = DetailGrid::new(&g, 4);
    let (cover, rain, water) = weather(g.len());
    let (u, v) = winds(&g, |r| [-20.0 * r[1], 20.0 * r[0], 0.0]);
    let w = CellWeather {
        cover: &cover,
        rain: &rain,
        water: Some(&water),
        u: &u,
        v: &v,
    };
    let a = draw(&dg, &w, R, 5e5, 11);
    let _jump = draw(&dg, &w, R, 5e5 + 18000.0, 11);
    let b = draw(&dg, &w, R, 5e5, 11);
    assert_eq!(a.cover, b.cover);
    assert_eq!(a.rain, b.rain);
    assert_eq!(a.water, b.water);
    let other = draw(&dg, &w, R, 5e5, 12);
    assert_ne!(a.cover, other.cover, "the seed matters");
}

/// Points on the equator, `n` per turn, moving east at `u` m/s.
fn ring(n: usize, u: f64) -> (Vec<[f64; 3]>, Vec<[f64; 3]>) {
    (0..n)
        .map(|i| {
            let l = std::f64::consts::TAU * i as f64 / n as f64;
            ([l.cos(), l.sin(), 0.0], [-u * l.sin(), u * l.cos(), 0.0])
        })
        .unzip()
}

/// The lag (in points, eastward positive) at which g(t + dt) best matches g(t).
fn best_lag(a: &[f64], b: &[f64], max: i64) -> i64 {
    let n = a.len() as i64;
    (-max..=max)
        .max_by(|&x, &y| {
            let c = |k: i64| -> f64 {
                (0..n)
                    .map(|i| a[i as usize] * b[(i + k).rem_euclid(n) as usize])
                    .sum()
            };
            c(x).total_cmp(&c(y))
        })
        .unwrap()
}

/// Rule 3, also retrograde: the pattern moves with the model's wind, either way round.
#[test]
fn moves_with_the_wind_either_way() {
    let n = 2048;
    let octs = octaves(32, 4, R);
    for u in [25.0, -25.0] {
        let (pos, vel) = ring(n, u);
        let dt = 3600.0 * 3.0;
        let a = pattern(&pos, &vel, &octs, R, 2e5, 5);
        let b = pattern(&pos, &vel, &octs, R, 2e5 + dt, 5);
        let want = u * dt / R / (std::f64::consts::TAU / n as f64);
        let lag = best_lag(&a, &b, 60) as f64;
        assert!(
            (lag - want).abs() <= 2.0,
            "u {u}: lag {lag}, wind {want:.1}"
        );
    }
}

/// Rule 3: small features live shorter than large ones (no wind).
#[test]
fn small_features_live_shorter() {
    let (pos, vel) = ring(4096, 0.0);
    let octs = octaves(32, 8, R);
    let one = |k: usize, t: f64| pattern(&pos, &vel, &octs[k..k + 1], R, t, 9);
    let keep = |k: usize| {
        let (a, b) = (one(k, 1e5), one(k, 1e5 + 4.0 * 3600.0));
        correlation(&a.into_iter().zip(b).collect::<Vec<_>>())
    };
    let (big, small) = (keep(0), keep(octs.len() - 1));
    assert!(octs[0].2 > 4.0 * octs[octs.len() - 1].2);
    assert!(
        big > small + 0.1,
        "after 4 h: largest {big:.3}, smallest {small:.3}"
    );
}

/// Rule 5, the work order's list: a uniform field stays statistically uniform: no seam at
/// any longitude and no bunching at the poles (the same spread and the same change over a
/// fixed distance in a polar cap as on the equator).
#[test]
fn uniform_without_seam_or_pole() {
    let g = grid(32, 64);
    let dg = DetailGrid::new(&g, 8);
    let octs = octaves(32, 8, R);
    let pos = dg.positions();
    let p = pattern(&pos, &vec![[0.0; 3]; pos.len()], &octs, R, 1e6, 2);
    let (rows, cols) = dg.shape();
    // seam: the step across the first column edge (−Δλ/2 of cell 0) as any other
    let step = |c0: usize, c1: usize| -> f64 {
        (0..rows)
            .map(|r| (p[r * cols + c0] - p[r * cols + c1]).abs())
            .sum::<f64>()
            / rows as f64
    };
    let seam = step(cols - 1, 0);
    let others: f64 = (0..cols - 1).map(|c| step(c, c + 1)).sum::<f64>() / (cols - 1) as f64;
    assert!(
        (seam / others - 1.0).abs() < 0.15,
        "seam {seam:.4} against {others:.4}"
    );
    // poles: spread and structure function at 100 km, polar cap against equator band
    let d = 1e5 / R;
    let stats = |centre: [f64; 3]| -> (f64, f64) {
        let (mut s2, mut sf, mut n) = (0.0, 0.0, 0.0);
        for i in 0..4000 {
            let a = random_near(centre, 0.3, i);
            let b = offset(a, d, rnd(i, 99) * std::f64::consts::TAU);
            let ga = pattern(&[a], &[[0.0; 3]], &octs, R, 1e6, 2)[0];
            let gb = pattern(&[b], &[[0.0; 3]], &octs, R, 1e6, 2)[0];
            s2 += ga * ga;
            sf += (ga - gb) * (ga - gb);
            n += 1.0;
        }
        ((s2 / n).sqrt(), sf / n)
    };
    let (sp, fp) = stats([0.0, 0.0, 1.0]);
    let (se, fe) = stats([1.0, 0.0, 0.0]);
    assert!(
        (sp / se - 1.0).abs() < 0.15,
        "spread pole {sp:.3} equator {se:.3}"
    );
    assert!(
        (fp / fe - 1.0).abs() < 0.2,
        "change over 100 km pole {fp:.4} equator {fe:.4}"
    );
}

/// A random unit vector within `radius` \[rad\] of `centre`.
fn random_near(centre: [f64; 3], radius: f64, i: usize) -> [f64; 3] {
    offset(
        centre,
        radius * rnd(i, 50).sqrt(),
        rnd(i, 51) * std::f64::consts::TAU,
    )
}

/// The point `dist` \[rad\] from `a` in direction `az` (any tangent frame).
fn offset(a: [f64; 3], dist: f64, az: f64) -> [f64; 3] {
    let helper = if a[2].abs() < 0.9 {
        [0.0, 0.0, 1.0]
    } else {
        [1.0, 0.0, 0.0]
    };
    let e1 = normalize(cross(helper, a));
    let e2 = cross(a, e1);
    let t: Vec<f64> = (0..3)
        .map(|k| az.cos() * e1[k] + az.sin() * e2[k])
        .collect();
    normalize([
        dist.cos() * a[0] + dist.sin() * t[0],
        dist.cos() * a[1] + dist.sin() * t[1],
        dist.cos() * a[2] + dist.sin() * t[2],
    ])
}

fn cross(a: [f64; 3], b: [f64; 3]) -> [f64; 3] {
    [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ]
}

fn normalize(a: [f64; 3]) -> [f64; 3] {
    let n = (a[0] * a[0] + a[1] * a[1] + a[2] * a[2]).sqrt();
    [a[0] / n, a[1] / n, a[2] / n]
}

/// A test wind field: position (unit vector) to wind (3-D, m/s).
type WindField = Box<dyn Fn([f64; 3]) -> [f64; 3]>;

/// The planets of the owner's order: retrograde rotation (westward jets), a slow rotator
/// (weak winds, one overturning cell from pole to pole), a tidally locked planet (outflow
/// from the substellar point at 137°E, 20°N). For each: rule 1, finite values, and the
/// pattern keeps its spread over 30 days of advection (nothing is stretched for long).
#[test]
fn other_planets() {
    let g = grid(32, 64);
    let dg = DetailGrid::new(&g, 4);
    let (cover, rain, water) = weather(g.len());
    let sub = {
        let (la, lo) = (20f64.to_radians(), 137f64.to_radians());
        [la.cos() * lo.cos(), la.cos() * lo.sin(), la.sin()]
    };
    let planets: Vec<(&str, WindField)> = vec![
        ("retrograde", Box::new(|r| [30.0 * r[1], -30.0 * r[0], 0.0])),
        (
            "slow rotator",
            Box::new(|r| {
                // northward at the surface everywhere between the poles: v ∝ cos φ
                let c = (1.0 - r[2] * r[2]).sqrt();
                [-3.0 * r[2] * r[0], -3.0 * r[2] * r[1], 3.0 * c * c]
            }),
        ),
        (
            "tidally locked",
            Box::new(move |r| {
                // away from the substellar point: −(s − (s·r) r), speed 15 m/s · sin(angle)
                let sr = sub[0] * r[0] + sub[1] * r[1] + sub[2] * r[2];
                let t = [sub[0] - sr * r[0], sub[1] - sr * r[1], sub[2] - sr * r[2]];
                [-15.0 * t[0], -15.0 * t[1], -15.0 * t[2]]
            }),
        ),
    ];
    for (name, f) in planets {
        let (u, v) = winds(&g, f);
        let w = CellWeather {
            cover: &cover,
            rain: &rain,
            water: Some(&water),
            u: &u,
            v: &v,
        };
        let sd = |x: &[f64]| (x.iter().map(|a| a * a).sum::<f64>() / x.len() as f64).sqrt();
        let first = draw(&dg, &w, R, 0.0, 4);
        for days in [1.0, 10.0, 30.0] {
            let d = draw(&dg, &w, R, days * 86400.0, 4);
            assert!(cell_errors(&dg, &d.cover, &cover) < 1e-6, "{name}");
            assert!(cell_errors(&dg, &d.rain, &rain) < 1e-6, "{name}");
            assert!(
                d.g.iter()
                    .chain(&d.cover)
                    .chain(&d.rain)
                    .all(|x| x.is_finite()),
                "{name}"
            );
            let ratio = sd(&d.g) / sd(&first.g);
            assert!(
                (0.8..1.25).contains(&ratio),
                "{name}, day {days}: spread ratio {ratio:.3}"
            );
        }
    }
}

/// Rule 6 and the work order: a planet with no water (no cover, no rain, no cloud water)
/// gets no detail at all.
#[test]
fn dry_planet_gets_no_detail() {
    let g = grid(16, 32);
    let dg = DetailGrid::new(&g, 4);
    let zero = vec![0.0; g.len()];
    let (u, v) = (vec![10.0; g.len()], vec![2.0; g.len()]);
    let w = CellWeather {
        cover: &zero,
        rain: &zero,
        water: Some(&zero),
        u: &u,
        v: &v,
    };
    let d = draw(&dg, &w, R, 1e6, 1);
    assert!(d.cover.iter().all(|&x| x == 0.0));
    assert!(d.rain.iter().all(|&x| x == 0.0));
    assert!(d.water.unwrap().iter().all(|&x| x == 0.0));
}

/// Rule 7: only the viewer's "Now" view may use the drawn detail: no source of the model,
/// the scores, the climate classes or the stations refers to it.
#[test]
fn never_goes_back_into_the_model() {
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("src");
    let mut stack = vec![root.clone()];
    let mut bad = Vec::new();
    while let Some(d) = stack.pop() {
        for e in std::fs::read_dir(&d).unwrap().flatten() {
            let p = e.path();
            if p.is_dir() {
                stack.push(p);
            } else if p.extension().is_some_and(|x| x == "rs") {
                let rel = p
                    .strip_prefix(&root)
                    .unwrap()
                    .to_string_lossy()
                    .replace('\\', "/");
                if rel.starts_with("atlas/detail") {
                    continue;
                }
                let s = std::fs::read_to_string(&p).unwrap();
                if s.contains("detail::")
                    || s.contains("detail::{")
                    || s.contains("use super::detail")
                {
                    bad.push(rel);
                }
            }
        }
    }
    assert!(bad.is_empty(), "the drawn detail is used in {bad:?}");
}

/// The numbers of the plan's stop rule on a real run (not part of `cargo test`): cell means
/// before the last correction, and the cells that rain without cloud with `clt` and with
/// `clt_now`. `TOYCLIM_DETAIL_RUN=<run> cargo test --release -p toyclim-core real_run --
/// --ignored --nocapture`.
#[test]
#[ignore]
fn real_run_numbers() {
    let Ok(run) = std::env::var("TOYCLIM_DETAIL_RUN") else {
        eprintln!("set TOYCLIM_DETAIL_RUN");
        return;
    };
    let dir = std::path::Path::new(&run);
    let mut a = crate::atlas::RunArchive::open(dir).unwrap();
    let meta: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(dir.join("meta.json")).unwrap()).unwrap();
    let radius = meta["planet"]["radius"].as_f64().unwrap_or(R);
    let g = a.grid.clone();
    let ws = a.weather.as_mut().expect("weather stream");
    let n = ws.len();
    let now = ws.has("clt_now");
    println!(
        "{run}: {n} samples, clt_now {now}, clwvi {}",
        ws.has("clwvi")
    );
    let dg = DetailGrid::new(&g, 8);
    for i in [0, n / 3, 2 * n / 3, n - 1] {
        let f = |ws: &mut crate::atlas::weather::WeatherStream, v: &str| -> Vec<f64> {
            ws.field(v, i).unwrap().iter().map(|&x| x as f64).collect()
        };
        let clt = f(ws, "clt");
        let cover = if now { f(ws, "clt_now") } else { clt.clone() };
        let rain: Vec<f64> = f(ws, "precip").iter().map(|x| x * 86400.0).collect();
        let water = ws.has("clwvi").then(|| f(ws, "clwvi"));
        let (u, v) = (f(ws, "u850"), f(ws, "v850"));
        let bare = |c: &[f64]| {
            (0..c.len())
                .filter(|&p| c[p] <= 0.0 && rain[p] > 0.1)
                .count()
        };
        let t0 = std::time::Instant::now();
        let d = draw(
            &dg,
            &CellWeather {
                cover: &cover,
                rain: &rain,
                water: water.as_deref(),
                u: &u,
                v: &v,
            },
            radius,
            i as f64 * 3600.0,
            1,
        );
        let ms = t0.elapsed().as_secs_f64() * 1e3;
        let (cs, mut all, mut out) = (dg.spread(&cover), 0.0, 0.0);
        for p in (0..dg.len()).filter(|&p| cs[p] > 0.0) {
            all += d.rain[p];
            if d.cover[p] < 0.01 {
                out += d.rain[p];
            }
        }
        println!("  rain outside the drawn cloud: {:.5}", out / all);
        // raw f64 fields for a figure, where a folder is given
        if let Ok(out) = std::env::var("TOYCLIM_DETAIL_OUT") {
            for (n, f) in [("cover", &d.cover), ("rain", &d.rain)] {
                let b: Vec<u8> = f.iter().flat_map(|x| x.to_le_bytes()).collect();
                std::fs::write(std::path::Path::new(&out).join(format!("{n}_{i}.bin")), b).unwrap();
            }
        }
        let cm = dg.mean(&d.cover_first);
        let ce: Vec<f64> = cm.iter().zip(&cover).map(|(a, b)| (a - b).abs()).collect();
        let rms = (ce.iter().map(|x| x * x).sum::<f64>() / ce.len() as f64).sqrt();
        let rm = dg.mean(&d.rain_first);
        let mut rel: Vec<f64> = (0..rain.len())
            .filter(|&p| rain[p] >= 1.0)
            .map(|p| (rm[p] - rain[p]).abs() / rain[p])
            .collect();
        let wsum: f64 = (0..rain.len())
            .filter(|&p| rain[p] >= 1.0)
            .map(|p| rain[p])
            .sum();
        let wrel: f64 = (0..rain.len())
            .filter(|&p| rain[p] >= 1.0)
            .map(|p| (rm[p] - rain[p]).abs())
            .sum::<f64>()
            / wsum;
        rel.sort_by(f64::total_cmp);
        let q = |x: f64| rel[((rel.len() - 1) as f64 * x) as usize];
        let over = rel.iter().filter(|&&x| x > 0.3).count();
        let (cells, good) = rule2(&dg, &g, &d, &cover, &rain);
        // the cells off by more than 30 %: next to a dry cell? how much rain?
        let nb = |p: usize| -> bool {
            let (j, i) = (p / g.nlon, p % g.nlon);
            let mut any = false;
            for (dj, di) in [(-1i64, 0i64), (1, 0), (0, -1), (0, 1)] {
                let jj = j as i64 + dj;
                if (0..g.nlat as i64).contains(&jj) {
                    let ii = (i as i64 + di).rem_euclid(g.nlon as i64) as usize;
                    any |= rain[jj as usize * g.nlon + ii] < 0.1;
                }
            }
            any
        };
        let bad: Vec<usize> = (0..rain.len())
            .filter(|&p| rain[p] >= 1.0 && (rm[p] - rain[p]).abs() / rain[p] > 0.3)
            .collect();
        let next_dry = bad.iter().filter(|&&p| nb(p)).count();
        let bad_rain: f64 = bad.iter().map(|&p| rain[p]).sum();
        let mut br: Vec<f64> = bad.iter().map(|&p| rain[p]).collect();
        br.sort_by(f64::total_cmp);
        let under: usize = bad.iter().filter(|&&p| rm[p] < rain[p]).count();
        println!(
            "  over 30 %: {} cells, {next_dry} next to a dry cell, {under} too little before closing; their rain \
             median {:.1} max {:.1} mm/day, {:.3} of the rain >= 1 mm/day",
            bad.len(),
            br.get(br.len() / 2).copied().unwrap_or(0.0),
            br.last().copied().unwrap_or(0.0),
            bad_rain / wsum
        );
        println!(
            "sample {i}: draw {ms:.0} ms; cover before closing rms {rms:.3} max {:.3}; rain >= 1 mm/day ({} cells) \
             before closing: rain-weighted {:.3}, median {:.3}, 90 % {:.3}, 99 % {:.3}, max {:.3}, over 30 %: {over}; \
             rain without cloud: clt {}, cover drawn {}; heaviest rain under the top quarter of cloud water \
             in {good} of {cells} cells",
            ce.iter().cloned().fold(0.0, f64::max),
            rel.len(),
            wrel,
            q(0.5),
            q(0.9),
            q(0.99),
            q(1.0),
            bare(&clt),
            bare(&cover)
        );
    }
}

/// Rule 2 within cells: of the cells with cover > 0.2 and rain > 1 mm/day, (number, number
/// whose point of most rain has cloud water in the cell's top quarter).
fn rule2(
    dg: &DetailGrid,
    g: &GaussianGrid,
    d: &Detail,
    cover: &[f64],
    rain: &[f64],
) -> (usize, usize) {
    let wt = d.water.as_ref().unwrap();
    let (s, cols) = (dg.sub, dg.nlon * dg.sub);
    let (mut cells, mut good) = (0, 0);
    for cell in 0..g.len() {
        if cover[cell] <= 0.2 || rain[cell] <= 1.0 {
            continue;
        }
        let (j, i) = (cell / g.nlon, cell % g.nlon);
        let pts: Vec<usize> = (0..s * s)
            .map(|k| (j * s + k / s) * cols + i * s + k % s)
            .collect();
        let top = *pts
            .iter()
            .max_by(|&&a, &&b| d.rain[a].total_cmp(&d.rain[b]))
            .unwrap();
        let mut ws: Vec<f64> = pts.iter().map(|&p| wt[p]).collect();
        ws.sort_by(f64::total_cmp);
        cells += 1;
        good += usize::from(wt[top] >= ws[3 * ws.len() / 4]);
    }
    (cells, good)
}

/// Mean jump between east-west neighbouring fine points across a cell edge, divided by the
/// same inside cells (1: the cell edges do not show; much more: they do). Over points where
/// either side is above `floor`.
pub(super) fn edge_ratio(dg: &DetailGrid, f: &[f64], floor: f64) -> f64 {
    edge_ratio_where(dg, f, floor, |_, _| true)
}

/// As [`edge_ratio`], over the east-west cell edges where `pair(cell a, cell b)` holds, against
/// the pairs inside the cells on either side of those edges.
pub(super) fn edge_ratio_where(
    dg: &DetailGrid,
    f: &[f64],
    floor: f64,
    pair: impl Fn(usize, usize) -> bool,
) -> f64 {
    let (rows, cols) = dg.shape();
    let cell = |r: usize, c: usize| (r / dg.sub) * dg.nlon + c / dg.sub;
    let mut near = vec![false; dg.nlat * dg.nlon];
    for j in 0..dg.nlat {
        for i in 0..dg.nlon {
            let (a, b) = (j * dg.nlon + i, j * dg.nlon + (i + 1) % dg.nlon);
            if pair(a, b) {
                near[a] = true;
                near[b] = true;
            }
        }
    }
    let (mut ea, mut en, mut ia, mut inn) = (0.0f64, 0.0f64, 0.0f64, 0.0f64);
    for r in 0..rows {
        for c in 0..cols {
            let (a, b) = (f[r * cols + c], f[r * cols + (c + 1) % cols]);
            if a.max(b) <= floor {
                continue;
            }
            if (c + 1) % dg.sub == 0 {
                if !pair(cell(r, c), cell(r, (c + 1) % cols)) {
                    continue;
                }
                ea += (a - b).abs();
                en += 1.0;
            } else if near[cell(r, c)] {
                ia += (a - b).abs();
                inn += 1.0;
            }
        }
    }
    (ea / en.max(1.0)) / (ia / inn.max(1.0)).max(1e-300)
}

/// Write one sample of a run's drawn detail as .npy for the figures (not part of `cargo
/// test`): `TOYCLIM_DETAIL_RUN=<run> TOYCLIM_DETAIL_DUMP=<dir> TOYCLIM_DETAIL_SAMPLE=<i>`.
#[test]
#[ignore]
fn dump_sample() {
    let (Ok(run), Ok(out)) = (
        std::env::var("TOYCLIM_DETAIL_RUN"),
        std::env::var("TOYCLIM_DETAIL_DUMP"),
    ) else {
        eprintln!("set TOYCLIM_DETAIL_RUN and TOYCLIM_DETAIL_DUMP");
        return;
    };
    let i: usize = std::env::var("TOYCLIM_DETAIL_SAMPLE")
        .ok()
        .and_then(|s| s.parse().ok())
        .unwrap_or(0);
    let dir = std::path::Path::new(&run);
    let out = std::path::Path::new(&out);
    std::fs::create_dir_all(out).unwrap();
    let mut a = crate::atlas::RunArchive::open(dir).unwrap();
    let g = a.grid.clone();
    let ws = a.weather.as_mut().unwrap();
    let f = |ws: &mut crate::atlas::weather::WeatherStream, v: &str| -> Vec<f64> {
        ws.field(v, i).unwrap().iter().map(|&x| x as f64).collect()
    };
    let cover = if ws.has("clt_now") {
        f(ws, "clt_now")
    } else {
        f(ws, "clt")
    };
    let rain: Vec<f64> = f(ws, "precip").iter().map(|x| x * 86400.0).collect();
    let water = ws.has("clwvi").then(|| f(ws, "clwvi"));
    let (u, v) = (f(ws, "u850"), f(ws, "v850"));
    let dg = DetailGrid::new(&g, 8);
    let d = draw(
        &dg,
        &CellWeather {
            cover: &cover,
            rain: &rain,
            water: water.as_deref(),
            u: &u,
            v: &v,
        },
        R,
        i as f64 * 3600.0,
        1,
    );
    let (rows, cols) = dg.shape();
    let w = |name: &str, x: &[f64], shape: &[usize]| {
        let x: Vec<f32> = x.iter().map(|&v| v as f32).collect();
        crate::io::npy::write(&out.join(format!("{name}.npy")), &x, shape).unwrap();
    };
    for (name, x) in [("rain", &d.rain), ("cover", &d.cover), ("g", &d.g)] {
        w(name, x, &[rows, cols]);
    }
    if let Some(x) = &d.water {
        w("water", x, &[rows, cols]);
    }
    w("cell_rain", &rain, &[g.nlat, g.nlon]);
    w("cell_cover", &cover, &[g.nlat, g.nlon]);
    w("fine_mu", &dg.fine_mu, &[rows]);
    let both_wet = |a: usize, b: usize| rain[a] > 0.0 && rain[b] > 0.0;
    println!(
        "cells with water but no cover: {} of {}; largest water there {:.3}",
        (0..g.len())
            .filter(|&k| cover[k] <= 0.0 && water.as_ref().is_some_and(|w| w[k] > 0.0))
            .count(),
        g.len(),
        (0..g.len())
            .filter(|&k| cover[k] <= 0.0)
            .map(|k| water.as_ref().map_or(0.0, |w| w[k]))
            .fold(0.0, f64::max)
    );
    println!(
        "edge ratio between two rainy cells: rain {:.2}, light rain {:.2}; water between a cell without cover and a cloudy one {:.2}",
        edge_ratio_where(&dg, &d.rain, 0.01, both_wet),
        edge_ratio_where(&dg, &d.rain.iter().map(|&x| x.min(1.0)).collect::<Vec<_>>(), 0.01, both_wet),
        d.water.as_ref().map_or(0.0, |x| edge_ratio_where(&dg, x, 0.0, |a, b| {
            let wa = water.as_ref().unwrap();
            (cover[a] <= 0.0 && wa[a] > 0.0 && cover[b] > 0.0) || (cover[b] <= 0.0 && wa[b] > 0.0 && cover[a] > 0.0)
        }))
    );
    println!(
        "edge ratio: rain {:.2} (light rain only, < 1 mm/day: {:.2}), cover {:.2}, water {:.2}",
        edge_ratio(&dg, &d.rain, 0.01),
        edge_ratio(
            &dg,
            &d.rain.iter().map(|&x| x.min(1.0)).collect::<Vec<_>>(),
            0.01
        ),
        edge_ratio(&dg, &d.cover, 0.0),
        d.water.as_ref().map_or(0.0, |x| edge_ratio(&dg, x, 0.0))
    );
}

/// The rain factor's interpolation: continuous across cell edges (a jump between neighbouring
/// fine points no larger than inside a cell), nowhere in a cell above the cell's own value, and
/// zero in a cell whose value is zero.
#[test]
fn smooth_min_is_continuous_and_bounded() {
    let g = grid(16, 32);
    let dg = DetailGrid::new(&g, 6);
    let k: Vec<f64> = (0..g.len())
        .map(|i| {
            if i % 7 == 3 {
                0.0
            } else {
                1.0 + (i * 37 % 11) as f64
            }
        })
        .collect();
    let f = dg.smooth_min(&k);
    let own = dg.spread(&k);
    for p in 0..dg.len() {
        assert!(
            f[p] >= 0.0 && f[p] <= own[p] + 1e-12,
            "above the cell's own value"
        );
        if own[p] == 0.0 {
            assert_eq!(f[p], 0.0);
        }
    }
    // largest jump between east-west neighbours across a cell edge against inside a cell: the
    // interpolation is linear over half a cell, so a step is at most (range of k) / (sub / 2)
    let (rows, cols) = dg.shape();
    let mut across: f64 = 0.0;
    for r in 0..rows {
        for c in (dg.sub - 1..cols).step_by(dg.sub) {
            across = across.max((f[r * cols + c] - f[r * cols + (c + 1) % cols]).abs());
        }
    }
    let range = k.iter().cloned().fold(0.0, f64::max);
    assert!(
        across <= range / (dg.sub as f64 / 2.0) + 1e-9,
        "jump across a cell edge {across}"
    );
}

/// Code review of D2, finding 1: a cell with cloud water but no cover (the lagged `clt`) gets
/// water shaped by the pattern, and its cloudy neighbours' water does not drop to zero along
/// the shared edges.
#[test]
fn water_without_cover() {
    let g = grid(16, 32);
    let dg = DetailGrid::new(&g, 8);
    let n = g.len();
    let mut cover = vec![0.6; n];
    let water = vec![100.0; n];
    let bare = 8 * 32 + 10;
    cover[bare] = 0.0;
    let (rain, u, v) = (vec![0.0; n], vec![5.0; n], vec![0.0; n]);
    let w = CellWeather {
        cover: &cover,
        rain: &rain,
        water: Some(&water),
        u: &u,
        v: &v,
    };
    let d = draw(&dg, &w, R, 1e5, 3);
    let wd = d.water.unwrap();
    let m = dg.mean(&wd);
    assert!((m[bare] - 100.0).abs() < 1e-6 * 100.0);
    let (_, cols) = dg.shape();
    let pts: Vec<usize> = (0..8)
        .flat_map(|r| (0..8).map(move |c| (8 * 8 + r) * cols + 10 * 8 + c))
        .collect();
    let mean = pts.iter().map(|&p| wd[p]).sum::<f64>() / 64.0;
    let sd = (pts.iter().map(|&p| (wd[p] - mean).powi(2)).sum::<f64>() / 64.0).sqrt();
    assert!(
        sd > 0.2 * mean,
        "the cell without cover is a uniform block: sd {sd}"
    );
    // the water factor (water / (cover e^{2g}), the factor fit to the cell means) in the western
    // neighbour: on the column next to the shared edge it does not fall towards zero
    let factor = |p: usize| wd[p] / (d.cover[p] * (2.0 * d.g[p]).exp()).max(1e-12);
    let col = |c: usize| (0..8).map(|r| factor((8 * 8 + r) * cols + c)).sum::<f64>() / 8.0;
    let (edge, centre) = (col(10 * 8 - 1), col(9 * 8 + 4));
    assert!(
        edge > 0.5 * centre,
        "the neighbour's water factor drops along the edge: {edge} against {centre}"
    );
}

/// Code review of D2, finding 2: between a cloudy rainy cell and a thinly clouded rainy one,
/// rain is not cut along the cell edge. A guard: the gate measured against the cell's own
/// largest cover (before the fix) gives the same ratio here (0.96 against 0.95), as on the T42
/// run; the fix makes the gate continuous by construction (`smooth_min`).
#[test]
fn rain_gate_is_continuous_between_rainy_cells() {
    let g = grid(16, 32);
    let dg = DetailGrid::new(&g, 8);
    let n = g.len();
    // cover 0.6 in the western half of the longitudes, thin cloud in the eastern half
    let cover: Vec<f64> = (0..n)
        .map(|k| if k % 32 < 16 { 0.6 } else { 0.1 })
        .collect();
    let rain = vec![2.0; n];
    let (u, v) = (vec![5.0; n], vec![0.0; n]);
    let w = CellWeather {
        cover: &cover,
        rain: &rain,
        water: None,
        u: &u,
        v: &v,
    };
    let d = draw(&dg, &w, R, 1e5, 3);
    let differ = |a: usize, b: usize| (cover[a] - cover[b]).abs() > 0.3;
    let ratio = edge_ratio_where(&dg, &d.rain, 0.01, differ);
    println!("rain edge ratio between cloudy and thinly clouded cells: {ratio:.2}");
    assert!(ratio < 2.0, "rain cut along the edge: {ratio:.2}");
}

/// The drawing evaluated at any point from the cell values ([`Detail::eval_at`], what the
/// viewer's shader computes) equals [`draw`] at its fine points, with and without cloud water,
/// on a moving pattern; and is continuous between fine points (no jump at cell edges larger
/// than between the fine points themselves).
#[test]
fn eval_at_matches_draw() {
    let g = grid(16, 32);
    let dg = DetailGrid::new(&g, 4);
    let (cover, rain, water) = weather(g.len());
    let u: Vec<f64> = (0..g.len())
        .map(|k| 10.0 * ((k % 7) as f64 - 3.0))
        .collect();
    let v: Vec<f64> = (0..g.len()).map(|k| 4.0 * ((k % 5) as f64 - 2.0)).collect();
    for wat in [Some(&water[..]), None] {
        let w = CellWeather {
            cover: &cover,
            rain: &rain,
            water: wat,
            u: &u,
            v: &v,
        };
        let d = draw(&dg, &w, R, 3.7e5, 11);
        let (_, cols) = dg.shape();
        let mut worst: f64 = 0.0;
        for p in 0..dg.len() {
            // the planet's point at which the fine point p is drawn
            let (mu, lon) = (dg.fine_mu[p / cols], dg.fine_lon[p % cols]);
            let c0 = (1.0f64 - mu * mu).sqrt();
            let x = dg.bend([c0 * lon.cos(), c0 * lon.sin(), mu]);
            let e = d.eval_at(&dg, x[2], x[1].atan2(x[0]));
            let rel = |a: f64, b: f64| (a - b).abs() / (1.0 + b.abs());
            worst = worst
                .max(rel(e.g, d.g[p]))
                .max(rel(e.cover, d.cover[p]))
                .max(rel(e.rain, d.rain[p]));
            if let (Some(x), Some(y)) = (e.water, &d.water) {
                worst = worst.max(rel(x, y[p]));
            }
            assert_eq!(e.water.is_some(), wat.is_some());
        }
        assert!(worst < 1e-9, "eval_at against draw: {worst:e}");
        // longitudes outside [0, 2π) and the poles
        let a = d.eval_at(&dg, 0.3, 1.0);
        let b = d.eval_at(&dg, 0.3, 1.0 + std::f64::consts::TAU);
        assert!((a.cover - b.cover).abs() < 1e-9);
        for mu in [1.0, -1.0] {
            let x = d.eval_at(&dg, mu, 0.5);
            assert!(x.cover.is_finite() && x.rain.is_finite());
        }
    }
}

/// Means of rain and cloud water over each bent cell, on `n` × `n` points per cell even in latitude
/// and longitude, weighted by area (midpoints: for n = 40 none of them is a point
/// [`Detail::settle`] uses, which are on grids of 16, 32, 64 and 128 per side).
fn region_means(d: &Detail, dg: &DetailGrid, n: usize) -> (Vec<f64>, Vec<f64>) {
    let dl = std::f64::consts::TAU / dg.nlon as f64;
    (0..dg.nlat * dg.nlon)
        .map(|k| {
            let (j, i) = (k / dg.nlon, k % dg.nlon);
            let (p0, p1) = (
                dg.mu_edges[j].clamp(-1.0, 1.0).asin(),
                dg.mu_edges[j + 1].clamp(-1.0, 1.0).asin(),
            );
            let (mut r, mut w, mut a) = (0.0, 0.0, 0.0);
            for p in 0..n * n {
                let phi = p0 + (p1 - p0) * ((p / n) as f64 + 0.5) / n as f64;
                let lon = (i as f64 - 0.5 + ((p % n) as f64 + 0.5) / n as f64) * dl;
                let c = phi.cos();
                let x = dg.bend([c * lon.cos(), c * lon.sin(), phi.sin()]);
                let e = d.eval_at(dg, x[2], x[1].atan2(x[0]));
                r += c * e.rain;
                w += c * e.water.unwrap_or(0.0);
                a += c;
            }
            (r / a, w / a)
        })
        .unzip()
}

/// Question 88: [`Detail::settle`] closes the cell totals of rain and cloud water over each cell's
/// region (measured on points it does not use), leaves dry cells, clear cells and the cover as
/// they are, and leaves the fine fields consistent with the cell values.
#[test]
fn settle_closes_cells_over_their_region() {
    let g = grid(8, 16);
    let dg = DetailGrid::new(&g, 4);
    let (cover, rain, water) = weather(g.len());
    let (u, v) = winds(&g, |r| [-12.0 * r[1], 12.0 * r[0], 0.0]);
    let w = CellWeather {
        cover: &cover,
        rain: &rain,
        water: Some(&water),
        u: &u,
        v: &v,
    };
    let before = draw(&dg, &w, R, 3.7e5, 5);
    let mut d = draw(&dg, &w, R, 3.7e5, 5);
    d.settle(&dg, &w);
    let (r0, w0) = region_means(&before, &dg, 40);
    let (r1, w1) = region_means(&d, &dg, 40);
    // relative errors in the cells whose rain is drawn from the pattern
    let errs = |m: &[f64], target: &[f64]| -> Vec<f64> {
        let mut e: Vec<f64> = (0..g.len())
            .filter(|&k| rain[k] > 0.0 && before.cells.rain_a[k] > 0.0 && target[k] > 0.0)
            .map(|k| (m[k] / target[k] - 1.0).abs())
            .collect();
        e.sort_by(|a, b| a.total_cmp(b));
        e
    };
    let (e0, e1) = (errs(&r0, &rain), errs(&r1, &rain));
    let (q0, q1) = (e0[e0.len() * 9 / 10], e1[e1.len() * 9 / 10]);
    let (we0, we1) = (errs(&w0, &water), errs(&w1, &water));
    println!(
        "rain over the cells' regions, 90th percentile / worst: {:.3} / {:.3} before, {:.3} / {:.3} after; water {:.3} / {:.3} before, {:.3} / {:.3} after ({} cells)",
        q0,
        e0[e0.len() - 1],
        q1,
        e1[e1.len() - 1],
        we0[we0.len() * 9 / 10],
        we0[we0.len() - 1],
        we1[we1.len() * 9 / 10],
        we1[we1.len() - 1],
        e1.len()
    );
    assert!(
        q1 < 0.03 && e1[e1.len() - 1] < 0.1,
        "rain not closed over the regions"
    );
    assert!(q1 < 0.5 * q0, "settle did not improve the rain");
    assert!(
        we1[we1.len() * 9 / 10] < 0.03 && we1[we1.len() - 1] < 0.1,
        "water not closed over the regions"
    );
    // dry cells and clear cells as they were: factors, and no rain anywhere in a dry cell
    let cp = (&before.cells, &d.cells);
    for k in 0..g.len() {
        if rain[k] <= 0.0 {
            assert_eq!(cp.0.rain_a[k], cp.1.rain_a[k]);
            assert_eq!(cp.0.rain_top[k], cp.1.rain_top[k]);
            assert_eq!(cp.0.water_a[k], cp.1.water_a[k]);
            assert_eq!(r1[k], 0.0, "rain in a dry cell");
        }
        if cover[k] <= 0.0 && rain[k] <= 0.0 {
            assert_eq!(w1[k], w0[k], "a clear cell changed");
        }
    }
    assert_eq!(d.cover, before.cover);
    assert_eq!(d.g, before.g);
    // the fine fields are those of the settled cell values
    let (_, cols) = dg.shape();
    let mut worst: f64 = 0.0;
    for p in 0..dg.len() {
        let (mu, lon) = (dg.fine_mu[p / cols], dg.fine_lon[p % cols]);
        let c0 = (1.0f64 - mu * mu).sqrt();
        let x = dg.bend([c0 * lon.cos(), c0 * lon.sin(), mu]);
        let e = d.eval_at(&dg, x[2], x[1].atan2(x[0]));
        let rel = |a: f64, b: f64| (a - b).abs() / (1.0 + b.abs());
        worst = worst
            .max(rel(e.rain, d.rain[p]))
            .max(rel(e.water.unwrap(), d.water.as_ref().unwrap()[p]));
    }
    assert!(
        worst < 1e-9,
        "fine fields against the cell values: {worst:e}"
    );
}

/// The drawing on a regular latitude-longitude grid with straight and with bent cell borders, for
/// figures: `TOYCLIM_DETAIL_RUN`, `TOYCLIM_DETAIL_DUMP`, `TOYCLIM_DETAIL_SAMPLE`.
#[test]
#[ignore]
fn dump_bends() {
    let get = |k: &str| std::env::var(k).ok();
    let (Some(run), Some(out)) = (get("TOYCLIM_DETAIL_RUN"), get("TOYCLIM_DETAIL_DUMP")) else {
        return;
    };
    let step: u64 = get("TOYCLIM_DETAIL_SAMPLE").map_or(248, |s| s.parse().unwrap());
    std::fs::create_dir_all(&out).unwrap();
    let mut a = crate::atlas::RunArchive::open(std::path::Path::new(&run)).unwrap();
    let g = a.grid.clone();
    let step = a.snapshot_steps(&["precip"])[step as usize];
    let w = SnapshotWeather::read(&mut a, step).unwrap();
    let (rows, cols) = (1800usize, 3600usize);
    for (name, dg) in [
        ("straight", DetailGrid::straight(&g, 8)),
        ("bent", DetailGrid::new(&g, 8)),
    ] {
        let d = draw(&dg, &w.cells(), R, step as f64 * a.dt, 1);
        let v: Vec<PointDetail> = {
            use rayon::prelude::*;
            (0..rows * cols)
                .into_par_iter()
                .map(|p| {
                    let lat = 90.0 - (p / cols) as f64 * 0.1 - 0.05;
                    let lon = (p % cols) as f64 * 0.1 + 0.05;
                    d.eval_at(&dg, lat.to_radians().sin(), lon.to_radians())
                })
                .collect()
        };
        // means over the straight model cells against the model
        let (mut cm, mut rm, mut ar) = (vec![0.0; g.len()], vec![0.0; g.len()], vec![0.0; g.len()]);
        let sg = DetailGrid::straight(&g, 8);
        for (p, x) in v.iter().enumerate() {
            let lat = (90.0 - (p / cols) as f64 * 0.1 - 0.05).to_radians();
            let l = sg.locate(lat.sin(), ((p % cols) as f64 * 0.1 + 0.05).to_radians());
            let k = l.j * g.nlon + l.i;
            cm[k] += x.cover * lat.cos();
            rm[k] += x.rain * lat.cos();
            ar[k] += lat.cos();
        }
        let total = |f: &dyn Fn(usize) -> f64| -> f64 {
            (0..g.len())
                .map(|k| f(k) * g.weights[k / g.nlon])
                .sum::<f64>()
                / (2.0 * g.nlon as f64)
        };
        eprintln!(
            "{name}: global rain {:.4} (model {:.4}), cover {:.4} ({:.4}); straight-cell means: cover mean |error| {:.4}, \
             rain mean |error| / mean rain {:.3}; max rain {:.0}",
            total(&|k| rm[k] / ar[k]),
            total(&|k| w.rain[k].max(0.0)),
            total(&|k| cm[k] / ar[k]),
            total(&|k| w.cover[k].clamp(0.0, 1.0)),
            total(&|k| (cm[k] / ar[k] - w.cover[k].clamp(0.0, 1.0)).abs()),
            total(&|k| (rm[k] / ar[k] - w.rain[k].max(0.0)).abs()) / total(&|k| w.rain[k].max(0.0)),
            v.iter().map(|x| x.rain).fold(0.0, f64::max)
        );
        for (n, f) in [
            (
                "cover",
                v.iter().map(|x| x.cover as f32).collect::<Vec<_>>(),
            ),
            ("rain", v.iter().map(|x| x.rain as f32).collect()),
            (
                "water",
                v.iter().map(|x| x.water.unwrap_or(0.0) as f32).collect(),
            ),
        ] {
            let file = std::path::Path::new(&out).join(format!("{name}_{n}.npy"));
            crate::io::npy::write(&file, &f, &[rows, cols]).unwrap();
        }
    }
}

/// Unit vector at latitude, longitude \[rad\].
fn unit(lat: f64, lon: f64) -> [f64; 3] {
    [lat.cos() * lon.cos(), lat.cos() * lon.sin(), lat.sin()]
}

fn dist(a: [f64; 3], b: [f64; 3]) -> f64 {
    ((a[0] - b[0]).powi(2) + (a[1] - b[1]).powi(2) + (a[2] - b[2]).powi(2)).sqrt()
}

/// Bent cell borders (question 86): bending and unbending cancel to 1e-12, everywhere,
/// the poles included.
#[test]
fn bend_and_unbend_cancel() {
    let dg = DetailGrid::new(&grid(32, 64), 8);
    assert_eq!(dg.bends.len(), 18);
    let mut worst: f64 = 0.0;
    for i in 0..20000 {
        let x = unit(
            (2.0 * rnd(i, 1) - 1.0).asin(),
            rnd(i, 2) * std::f64::consts::TAU,
        );
        worst = worst.max(dist(dg.unbend(dg.bend(x)), x));
        worst = worst.max(dist(dg.bend(dg.unbend(x)), x));
    }
    for x in [[0.0, 0.0, 1.0], [0.0, 0.0, -1.0]] {
        worst = worst.max(dist(dg.unbend(dg.bend(x)), x));
    }
    assert!(worst < 1e-12, "bend and unbend: {worst:e}");
}

/// Bending keeps every area: the Jacobian of the bending (the ratio of the areas of a tiny
/// patch after and before, by central differences, error of the order h²) is 1 to 1e-6 at
/// random places and at the poles. (A triangle drawn between three bent corners is no test:
/// the bent edges curve, and the bulge between them is of the order h·|F''| of the area.)
#[test]
fn bending_keeps_areas() {
    let dg = DetailGrid::new(&grid(32, 64), 8);
    let h = 1e-6;
    let mut worst: f64 = 0.0;
    for i in 0..20000 {
        let x = match i {
            0 => [0.0, 0.0, 1.0],
            1 => [0.0, 0.0, -1.0],
            _ => unit(
                (2.0 * rnd(i, 3) - 1.0).asin(),
                rnd(i, 4) * std::f64::consts::TAU,
            ),
        };
        let e1 = normalize(cross(
            if x[2].abs() < 0.9 {
                [0.0, 0.0, 1.0]
            } else {
                [1.0, 0.0, 0.0]
            },
            x,
        ));
        let e2 = cross(x, e1);
        let d = |e: [f64; 3]| -> [f64; 3] {
            let p = dg.bend(normalize([0, 1, 2].map(|k| x[k] + h * e[k])));
            let m = dg.bend(normalize([0, 1, 2].map(|k| x[k] - h * e[k])));
            [0, 1, 2].map(|k| (p[k] - m[k]) / (2.0 * h))
        };
        let n = cross(d(e1), d(e2));
        let jac = (n[0] * n[0] + n[1] * n[1] + n[2] * n[2]).sqrt();
        worst = worst.max((jac - 1.0).abs());
    }
    assert!(worst < 1e-6, "area changed by {worst:e}");
}

/// No seam at any longitude and nothing special at the poles: the bending moves points by the
/// same amount (statistically) in every band of longitude and in the polar caps as on the
/// equator, and continuously across longitude 0.
#[test]
fn bends_without_seam_or_pole() {
    let dg = DetailGrid::new(&grid(32, 64), 8);
    let cell = std::f64::consts::PI / 32.0;
    let moved = |x: [f64; 3]| dist(dg.bend(x), x) / cell;
    // continuity across longitude 0, at all latitudes
    for i in 0..200 {
        let lat = (2.0 * rnd(i, 6) - 1.0).asin();
        let (a, b) = (moved(unit(lat, -1e-9)), moved(unit(lat, 1e-9)));
        assert!((a - b).abs() < 1e-6, "jump at longitude 0: {a} {b}");
    }
    // mean displacement in 12 bands of longitude (equal-area sampling in each)
    let band = |lon0: f64, lon1: f64, lat_lo: f64, lat_hi: f64, seed: u32| -> f64 {
        let n = 3000;
        (0..n)
            .map(|i| {
                let (z0, z1) = (lat_lo.sin(), lat_hi.sin());
                let z = z0 + (z1 - z0) * rnd(i, seed);
                moved(unit(z.asin(), lon0 + (lon1 - lon0) * rnd(i, seed + 1)))
            })
            .sum::<f64>()
            / n as f64
    };
    let tau = std::f64::consts::TAU;
    let half = std::f64::consts::FRAC_PI_2;
    let all = band(0.0, tau, -half, half, 10);
    for k in 0..12 {
        let m = band(
            k as f64 * tau / 12.0,
            (k + 1) as f64 * tau / 12.0,
            -half,
            half,
            20 + k,
        );
        assert!(
            (m / all - 1.0).abs() < 0.25,
            "longitude band {k}: {m:.3} against {all:.3}"
        );
    }
    // the polar caps (0.5 rad, about five cells) against 400 caps of that size at random places:
    // the bending varies from cap to cap, so a pole must only lie within their spread. (At two
    // cells this drawing happens to have a quiet spot at the north pole, 0.12 cells against
    // 0.13-0.31 elsewhere; quiet spots of that size are somewhere in every drawing.)
    let cap = 0.5;
    let in_cap = |c: [f64; 3], seed: u32| -> f64 {
        (0..400)
            .map(|i| moved(random_near(c, cap, i + 7919 * seed as usize)))
            .sum::<f64>()
            / 400.0
    };
    let mut others: Vec<f64> = (0..400)
        .map(|k| {
            let c = unit(
                (2.0 * rnd(k, 60) - 1.0).asin(),
                rnd(k, 61) * std::f64::consts::TAU,
            );
            in_cap(c, k as u32 + 1)
        })
        .collect();
    others.sort_by(|a, b| a.total_cmp(b));
    let (lo, hi) = (others[4], others[395]);
    let north = in_cap([0.0, 0.0, 1.0], 9001);
    let south = in_cap([0.0, 0.0, -1.0], 9002);
    for (name, m) in [("north", north), ("south", south)] {
        assert!(
            m > lo && m < hi,
            "{name} polar cap {m:.3} outside the 1-99 % of caps elsewhere ({lo:.3}-{hi:.3})"
        );
    }
    println!("mean displacement {all:.3} cells; poles {north:.3} {south:.3}; caps elsewhere {lo:.3}-{hi:.3}");
}

/// The cell map of the viewer's texture: each cell covers its own area (bending keeps areas),
/// up to the texels along its border; and it names the cell `eval_at` draws at each texel.
#[test]
fn cell_map_keeps_cell_areas() {
    let g = grid(32, 64);
    let (w, h) = (2048, 1024);
    let mut means = Vec::new();
    for (name, dg) in [
        ("straight", DetailGrid::straight(&g, 8)),
        ("bent", DetailGrid::new(&g, 8)),
    ] {
        let map = dg.cell_map(w, h);
        let mut area = vec![0.0; g.len()];
        for (p, &k) in map.iter().enumerate() {
            let y = p / w;
            let (n, s) = (
                (90.0 - y as f64 * 180.0 / h as f64).to_radians().sin(),
                (90.0 - (y + 1) as f64 * 180.0 / h as f64)
                    .to_radians()
                    .sin(),
            );
            area[k as usize] += (n - s) / (2.0 * w as f64);
        }
        let mut err: Vec<f64> = (0..g.len())
            .map(|k| {
                let j = k / g.nlon;
                let own = (dg.mu_edges[j] - dg.mu_edges[j + 1]) / (2.0 * g.nlon as f64);
                (area[k] / own - 1.0).abs()
            })
            .collect();
        err.sort_by(|a, b| a.total_cmp(b));
        let mean = err.iter().sum::<f64>() / err.len() as f64;
        let max = err[err.len() - 1];
        println!("{name}: cell areas in the texture, mean |error| {mean:.4}, max {max:.4}");
        means.push(mean);
        // the cell named is the one eval_at draws (its Loc): every 97th texel
        for p in (0..w * h).step_by(97) {
            let (y, x) = (p / w, p % w);
            let lat = 90.0 - (y as f64 + 0.5) / h as f64 * 180.0;
            let lon = (x as f64 + 0.5) / w as f64 * 360.0 - 180.0;
            let l = dg.loc_at(lat.to_radians().sin(), lon.to_radians());
            assert_eq!(map[p] as usize, l.j * g.nlon + l.i);
        }
    }
    // the texture's rows do not fall on the cell edges (half a row of 32 in each cell: 1.6 %
    // with straight cells); bent cells must be no worse than that, the texels along their
    // longer, bent borders included
    assert!(
        means[1] < 1.5 * means[0] && means[0] < 0.02,
        "areas: straight {:.4}, bent {:.4}",
        means[0],
        means[1]
    );
}

/// The heaviest drawn rain (owner, step 5 of the order of 2026-12-17; not capped: the
/// calibration decides): per sample of `TOYCLIM_DETAIL_SAMPLES` (default 0, 248, 496, 743) the
/// model's heaviest cell, the drawn maximum at the drawing's own points and on a 0.1° grid, its
/// 99.99th percentile there, and the share of the area over 500 mm/day. Also rule 1 over the
/// picture (question 88): the drawing as the viewer has it, settled ([`Detail::settle`]; not with
/// `TOYCLIM_DETAIL_NO_SETTLE`), meets the owner's acceptance: in cells over 1 mm/day, the means on
/// the 0.1° grid are within 5 % of the model's at the 95th percentile and within 60 % everywhere.
#[test]
#[ignore]
fn rain_extremes() {
    let Ok(run) = std::env::var("TOYCLIM_DETAIL_RUN") else {
        return;
    };
    let samples: Vec<usize> = std::env::var("TOYCLIM_DETAIL_SAMPLES")
        .unwrap_or_else(|_| "0,248,496,743".into())
        .split(',')
        .map(|s| s.trim().parse().unwrap())
        .collect();
    let mut a = crate::atlas::RunArchive::open(std::path::Path::new(&run)).unwrap();
    let g = a.grid.clone();
    let steps = a.snapshot_steps(&["precip"]);
    let dg = DetailGrid::new(&g, VIEWER_SUB);
    for i in samples {
        let step = steps[i];
        let w = SnapshotWeather::read(&mut a, step).unwrap();
        let t0 = std::time::Instant::now();
        let mut d = draw(
            &dg,
            &w.cells(),
            a.planet.radius,
            step as f64 * a.dt,
            VIEWER_SEED,
        );
        let t_draw = t0.elapsed().as_secs_f64();
        // as the viewer draws it, unless asked for the drawing before `settle`
        let settled = std::env::var("TOYCLIM_DETAIL_NO_SETTLE").is_err();
        let t0 = std::time::Instant::now();
        if settled {
            d.settle(&dg, &w.cells());
        }
        println!(
            "sample {i}: draw {:.0} ms, settle {:.0} ms ({} threads)",
            t_draw * 1e3,
            t0.elapsed().as_secs_f64() * 1e3,
            rayon::current_num_threads()
        );
        let model_max = w.rain.iter().cloned().fold(0.0, f64::max);
        let fine_max = d.rain.iter().cloned().fold(0.0, f64::max);
        let (rows, cols) = (1800usize, 3600usize);
        use rayon::prelude::*;
        let pts: Vec<(f64, f64, f64, f64, usize)> = (0..rows * cols)
            .into_par_iter()
            .map(|p| {
                let lat = 90.0 - (p / cols) as f64 * 0.1 - 0.05;
                let lon = (p % cols) as f64 * 0.1 + 0.05;
                let (mu, l) = (lat.to_radians().sin(), lon.to_radians());
                let e = d.eval_at(&dg, mu, l);
                let c = dg.loc_at(mu, l);
                (
                    e.rain,
                    e.cover,
                    e.water.unwrap_or(0.0),
                    lat.to_radians().cos(),
                    c.j * g.nlon + c.i,
                )
            })
            .collect();
        // rule 1 over the continuous drawing (as the texture shows it): means over each bent
        // cell, by area, against the model
        let n = g.len();
        let (mut rs, mut cs, mut wts, mut ws) =
            (vec![0.0; n], vec![0.0; n], vec![0.0; n], vec![0.0; n]);
        for &(r, c, x, wgt, k) in &pts {
            rs[k] += r * wgt;
            cs[k] += c * wgt;
            wts[k] += x * wgt;
            ws[k] += wgt;
        }
        let total_w = |f: &dyn Fn(usize) -> f64| -> f64 {
            (0..n).map(|k| f(k) * g.weights[k / g.nlon]).sum::<f64>() / (2.0 * g.nlon as f64)
        };
        let rain_err = total_w(&|k| (rs[k] / ws[k] - w.rain[k].max(0.0)).abs())
            / total_w(&|k| w.rain[k].max(0.0));
        let cover_err = total_w(&|k| (cs[k] / ws[k] - w.cover[k].clamp(0.0, 1.0)).abs());
        let sorted = |f: &dyn Fn(usize) -> Option<f64>| -> Vec<f64> {
            let mut e: Vec<f64> = (0..n).filter_map(f).collect();
            e.sort_by(|a, b| a.total_cmp(b));
            e
        };
        let rel = sorted(&|k| (w.rain[k] > 1.0).then(|| (rs[k] / ws[k] / w.rain[k] - 1.0).abs()));
        let (p50, p95, worst) = (
            rel[rel.len() / 2],
            rel[rel.len() * 95 / 100],
            rel[rel.len() - 1],
        );
        println!(
            "sample {i}: means over the bent cells of the drawing on a 0.1° grid (about 780 points per cell): cover mean |error| {cover_err:.4}; rain mean |error| / mean rain {rain_err:.3}; cells with over 1 mm/day: median |error| {:.1} %, 95th percentile {:.1} %, worst {:.0} %",
            100.0 * p50,
            100.0 * p95,
            100.0 * worst
        );
        // cloud water in the cells that rain (settle leaves the others as draw made them)
        if let Some(wt) = w.water.as_ref() {
            let relw = sorted(&|k| {
                (w.rain[k] > 0.0 && wt[k] > 0.0).then(|| (wts[k] / ws[k] / wt[k] - 1.0).abs())
            });
            let kw = (0..n)
                .filter(|&k| w.rain[k] > 0.0 && wt[k] > 0.0)
                .max_by(|&a, &b| {
                    let e = |k: usize| (wts[k] / ws[k] / wt[k] - 1.0).abs();
                    e(a).total_cmp(&e(b))
                })
                .unwrap();
            println!(
                "sample {i}: worst water cell: row {} column {}, model water {:.3e}, rain {:.2} mm/day, cover {:.3}, drawn {:.3e}",
                kw / g.nlon,
                kw % g.nlon,
                wt[kw],
                w.rain[kw],
                w.cover[kw],
                wts[kw] / ws[kw]
            );
            println!(
                "sample {i}: cloud water in cells with rain: median |error| {:.1} %, 95th percentile {:.1} %, worst {:.0} %",
                100.0 * relw[relw.len() / 2],
                100.0 * relw[relw.len() * 95 / 100],
                100.0 * relw[relw.len() - 1]
            );
        }
        // the owner's acceptance of question 88 (2026-12-17)
        if settled {
            assert!(p95 <= 0.05, "sample {i}: 95th percentile {p95}");
            assert!(worst <= 0.60, "sample {i}: worst cell {worst}");
        }
        let mut v: Vec<(f64, f64)> = pts.iter().map(|x| (x.0, x.3)).collect();
        let total: f64 = v.iter().map(|x| x.1).sum();
        let over: f64 = v.iter().filter(|x| x.0 > 500.0).map(|x| x.1).sum();
        v.sort_by(|x, y| x.0.total_cmp(&y.0));
        let grid_max = v[v.len() - 1];
        let (mut acc, mut p9999) = (0.0, 0.0);
        for x in v.iter().rev() {
            acc += x.1;
            if acc >= 1e-4 * total {
                p9999 = x.0;
                break;
            }
        }
        // where the heaviest model cell is
        let km = (0..g.len())
            .max_by(|&x, &y| w.rain[x].total_cmp(&w.rain[y]))
            .unwrap();
        println!(
            "sample {i} (step {step}): model's heaviest cell {model_max:.0} mm/day (row {}, column {}); drawn: max at the drawing's points {fine_max:.0}, on the 0.1° grid {:.0} mm/day (99.99th percentile by area {p9999:.0}); area over 500 mm/day {:.2e} of the planet",
            km / g.nlon,
            km % g.nlon,
            grid_max.0,
            over / total
        );
    }
}

/// Rain near the poles (question 90): the drawing on fine points within 2 degrees of each pole.
#[test]
#[ignore]
fn polar_rain() {
    let Ok(run) = std::env::var("TOYCLIM_DETAIL_RUN") else {
        return;
    };
    let mut a = crate::atlas::RunArchive::open(std::path::Path::new(&run)).unwrap();
    let g = a.grid.clone();
    let steps = a.snapshot_steps(&["precip"]);
    let dg = DetailGrid::new(&g, VIEWER_SUB);
    for i in [0usize, 124, 248, 372, 496, 620, 743] {
        let step = steps[i];
        let w = SnapshotWeather::read(&mut a, step).unwrap();
        let mut d = draw(
            &dg,
            &w.cells(),
            a.planet.radius,
            step as f64 * a.dt,
            VIEWER_SEED,
        );
        d.settle(&dg, &w.cells());
        for (name, sgn, row) in [("N", 1.0, 0), ("S", -1.0, g.nlat - 1)] {
            let cells = &w.rain[row * g.nlon..(row + 1) * g.nlon];
            let mean = cells.iter().sum::<f64>() / g.nlon as f64;
            let top = cells.iter().cloned().fold(0.0, f64::max);
            let mut out = String::new();
            for (d0, d1) in [(0.0, 0.5), (0.5, 1.0), (1.0, 1.5), (1.5, 2.0), (2.0, 3.0)] {
                let (mut s, mut n, mut m) = (0.0, 0.0, 0.0f64);
                for r in 0..20 {
                    let colat = d0 + (d1 - d0) * (r as f64 + 0.5) / 20.0;
                    for c in 0..1440 {
                        let (mu, lon) = (
                            sgn * colat.to_radians().cos(),
                            (c as f64 * 0.25f64).to_radians(),
                        );
                        let e = d.eval_at(&dg, mu, lon).rain;
                        s += e * colat;
                        n += colat;
                        m = m.max(e);
                    }
                }
                out += &format!("  {d0}-{d1}: {:.2} / {m:.1}", s / n);
            }
            println!("sample {i} {name}: model row mean {mean:.2} max {top:.2}; drawn mean / max by distance from the pole:{out}");
        }
    }
}

/// Record: time of an hour's drawing with looser, warm-started fits, and what it changes.
#[test]
#[ignore]
fn play_speed() {
    let Ok(run) = std::env::var("TOYCLIM_DETAIL_RUN") else {
        return;
    };
    let mut a = crate::atlas::RunArchive::open(std::path::Path::new(&run)).unwrap();
    let g = a.grid.clone();
    let steps = a.snapshot_steps(&["precip"]);
    let dg = DetailGrid::new(&g, VIEWER_SUB);
    let mut prev: Option<CellParams> = None;
    for i in [247usize, 248, 249, 250] {
        let step = steps[i];
        let w = SnapshotWeather::read(&mut a, step).unwrap();
        let (r, t) = (a.planet.radius, step as f64 * a.dt);
        let n0 = ITERS.load(std::sync::atomic::Ordering::Relaxed);
        let t0 = std::time::Instant::now();
        let mut full = draw(&dg, &w.cells(), r, t, VIEWER_SEED);
        let t_full = t0.elapsed().as_secs_f64();
        let n1 = ITERS.load(std::sync::atomic::Ordering::Relaxed);
        let t0 = std::time::Instant::now();
        full.settle(&dg, &w.cells());
        let t_settle = t0.elapsed().as_secs_f64();
        for (name, from, tol) in [
            ("cold 1e-2", None, (1e-2, 1e-2)),
            ("warm 1e-2", prev.as_ref(), (1e-2, 1e-2)),
            ("cold 1e-3", None, (1e-3, 1e-3)),
        ] {
            let m0 = ITERS.load(std::sync::atomic::Ordering::Relaxed);
            let t0 = std::time::Instant::now();
            let mut d = draw_from(&dg, &w.cells(), r, t, VIEWER_SEED, from, tol);
            let dt = t0.elapsed().as_secs_f64();
            let m1 = ITERS.load(std::sync::atomic::Ordering::Relaxed);
            d.settle(&dg, &w.cells());
            let n = d.cover.len() as f64;
            let dc = (d
                .cover
                .iter()
                .zip(&full.cover)
                .map(|(a, b)| (a - b).powi(2))
                .sum::<f64>()
                / n)
                .sqrt();
            let mr = full.rain.iter().sum::<f64>() / n;
            let dr = d
                .rain
                .iter()
                .zip(&full.rain)
                .map(|(a, b)| (a - b).abs())
                .sum::<f64>()
                / n
                / mr;
            println!("hour {i} {name}: {:.0} ms, {} iterations (full {:.0} ms, {}; settle {:.0} ms); cover rms difference {dc:.4}, rain mean |difference| {:.3} of the mean", dt * 1e3, m1 - m0, t_full * 1e3, n1 - n0, t_settle * 1e3, dr);
        }
        prev = Some(full.cells.clone());
    }
}

/// Record: the picture between two prepared hours, three ways, against the drawing of that hour
/// itself: plain fade, fade with both pictures carried by the wind, and the pattern at its own
/// time with the cells' numbers interpolated.
#[test]
#[ignore]
fn play_between() {
    use rayon::prelude::*;
    let Ok(run) = std::env::var("TOYCLIM_DETAIL_RUN") else {
        return;
    };
    let mut a = crate::atlas::RunArchive::open(std::path::Path::new(&run)).unwrap();
    let g = a.grid.clone();
    let steps = a.snapshot_steps(&["precip"]);
    let dg = DetailGrid::new(&g, VIEWER_SUB);
    let r = a.planet.radius;
    let mut hour = |i: usize| {
        let w = SnapshotWeather::read(&mut a, steps[i]).unwrap();
        let t = steps[i] as f64 * a.dt;
        let mut d = draw_from(&dg, &w.cells(), r, t, VIEWER_SEED, None, (1e-2, 1e-2));
        d.settle(&dg, &w.cells());
        (d, t)
    };
    let (rows, cols) = (360usize, 720usize);
    for half in [1usize, 2, 3] {
        let mid = 248;
        let ((da, ta), (db, tb), (dm, tm)) = (hour(mid - half), hour(mid + half), hour(mid));
        let mut di = da.clone();
        let (x, y) = (&da.cells, &db.cells);
        di.cells = x.between(y, 0.5);
        di.waves = waves(&octaves(g.nlat, VIEWER_SUB, r), r, tm, VIEWER_SEED);
        let pts: Vec<[f64; 9]> = (0..rows * cols)
            .into_par_iter()
            .map(|p| {
                let phi = (90.0 - ((p / cols) as f64 + 0.5) * 0.5).to_radians();
                let lon = (((p % cols) as f64 + 0.5) * 0.5).to_radians();
                let l = dg.loc_at(phi.sin(), lon);
                let (u, v) = (dg.smooth_at(&l, &di.cells.u), dg.smooth_at(&l, &di.cells.v));
                let at = |d: &Detail, dt: f64| {
                    let la = (phi + v * dt / r).clamp(-1.57, 1.57);
                    let e = d.eval_at(&dg, la.sin(), lon + u * dt / (r * phi.cos().max(0.05)));
                    (e.cover, e.rain)
                };
                let m = at(&dm, 0.0);
                let (a0, b0) = (at(&da, 0.0), at(&db, 0.0));
                let (a1, b1) = (at(&da, ta - tm), at(&db, tb - tm));
                let i = at(&di, 0.0);
                [
                    phi.cos(),
                    m.0,
                    0.5 * (a0.0 + b0.0),
                    0.5 * (a1.0 + b1.0),
                    i.0,
                    m.1,
                    0.5 * (a0.1 + b0.1),
                    0.5 * (a1.1 + b1.1),
                    i.1,
                ]
            })
            .collect();
        let s: f64 = pts.iter().map(|p| p[0]).sum();
        let mean = |c: usize| pts.iter().map(|p| p[0] * p[c]).sum::<f64>() / s;
        let rms = |c: usize, t: usize| {
            (pts.iter()
                .map(|p| p[0] * (p[c] - p[t]).powi(2))
                .sum::<f64>()
                / s)
                .sqrt()
        };
        let sd = |c: usize| {
            let m = mean(c);
            (pts.iter().map(|p| p[0] * (p[c] - m).powi(2)).sum::<f64>() / s).sqrt()
        };
        for (n, c) in [
            ("plain fade", 2),
            ("carried fade", 3),
            ("pattern in time", 4),
        ] {
            println!(
                "{half} h before and after, {n}: cover mean {:.3} (true {:.3}), rms error {:.3}, contrast {:.3} (true {:.3}); rain mean {:.2} (true {:.2}), contrast {:.1} (true {:.1})",
                mean(c), mean(1), rms(c, 1), sd(c), sd(1), mean(c + 4), mean(5), sd(c + 4), sd(5)
            );
        }
    }
}

/// Cells between two hours: the ends are the hours themselves, bit for bit; a factor without a
/// shape at one end takes the other end's.
#[test]
fn cells_between_hours() {
    let a = CellParams {
        d: vec![0.1, -0.4],
        rain_k: vec![2.0, EMPTY_K],
        water_k: vec![EMPTY_K, EMPTY_K],
        u: vec![3.0, 4.0],
        ..Default::default()
    };
    let b = CellParams {
        d: vec![0.3, 0.2],
        rain_k: vec![0.0, 5.0],
        water_k: vec![1.0, EMPTY_K],
        u: vec![-1.0, 4.0],
        ..Default::default()
    };
    let m = a.between(&b, 0.25);
    assert_eq!(m.d, vec![0.1 + 0.25 * (0.3 - 0.1), -0.4 + 0.25 * 0.6]);
    assert_eq!(m.rain_k, vec![1.5, 5.0]);
    assert_eq!(m.water_k, vec![1.0, EMPTY_K]);
    let (s, e) = (a.between(&b, 0.0), a.between(&b, 1.0));
    assert_eq!((s.d, s.u), (a.d.clone(), a.u.clone()));
    assert_eq!((e.d, e.u), (b.d.clone(), b.u.clone()));
}

/// Record (owner, 2026-12-18): where an hour's drawing spends its time, on the threads of the
/// rayon pool (RAYON_NUM_THREADS): the fine points, the wind at them, the pattern, the fits and
/// closing (the rest of `draw`), and `settle`. Prints only.
#[test]
#[ignore]
fn play_profile() {
    let Ok(run) = std::env::var("TOYCLIM_DETAIL_RUN") else {
        return;
    };
    let mut a = crate::atlas::RunArchive::open(std::path::Path::new(&run)).unwrap();
    let g = a.grid.clone();
    let steps = a.snapshot_steps(&["precip"]);
    let dg = DetailGrid::new(&g, VIEWER_SUB);
    let ms = |t: std::time::Instant| t.elapsed().as_secs_f64() * 1e3;
    println!(
        "play_profile: {} threads, {} fine points",
        rayon::current_num_threads(),
        dg.len()
    );
    for i in [247usize, 248, 249] {
        let step = steps[i];
        let t0 = std::time::Instant::now();
        let w = SnapshotWeather::read(&mut a, step).unwrap();
        let t_read = ms(t0);
        let (r, t) = (a.planet.radius, step as f64 * a.dt);
        let cw = w.cells();
        let t0 = std::time::Instant::now();
        let pos = dg.positions();
        let t_pos = ms(t0);
        let t0 = std::time::Instant::now();
        let vel = dg.velocities(&pos, cw.u, cw.v);
        let t_vel = ms(t0);
        let t0 = std::time::Instant::now();
        let octs = octaves(dg.nlat, dg.sub, r);
        let _ = pattern(&pos, &vel, &octs, r, t, VIEWER_SEED);
        let t_pat = ms(t0);
        let t0 = std::time::Instant::now();
        let mut d = draw(&dg, &cw, r, t, VIEWER_SEED);
        let t_draw = ms(t0);
        let t0 = std::time::Instant::now();
        d.settle(&dg, &cw);
        let t_settle = ms(t0);
        println!(
            "play_profile: hour {i}: read {t_read:.0} ms; draw {t_draw:.0} ms = points {t_pos:.0} + wind {t_vel:.0} + pattern {t_pat:.0} + fits and closing {:.0}; settle {t_settle:.0} ms; total {:.0} ms",
            t_draw - t_pos - t_vel - t_pat,
            t_read + t_draw + t_settle
        );
    }
}

/// Every f64 of a drawing, bit for bit (fine points, cells, waves), as one hash.
fn detail_bits(d: &Detail) -> u64 {
    use std::hash::{Hash, Hasher};
    let mut h = std::collections::hash_map::DefaultHasher::new();
    for v in [&d.g, &d.cover, &d.rain, &d.cover_first, &d.rain_first] {
        v.len().hash(&mut h);
        v.iter().for_each(|x| x.to_bits().hash(&mut h));
    }
    if let Some(v) = &d.water {
        v.iter().for_each(|x| x.to_bits().hash(&mut h));
    }
    d.to_bytes().hash(&mut h);
    h.finish()
}

/// Record (owner, 2026-12-18): bit-for-bit hashes of three drawn and settled hours of a run, to
/// show that a change to the drawing's speed changes no saved hour's picture. Prints only.
#[test]
#[ignore]
fn play_exact() {
    let Ok(run) = std::env::var("TOYCLIM_DETAIL_RUN") else {
        return;
    };
    let mut a = crate::atlas::RunArchive::open(std::path::Path::new(&run)).unwrap();
    let g = a.grid.clone();
    let steps = a.snapshot_steps(&["precip"]);
    let dg = DetailGrid::new(&g, VIEWER_SUB);
    for i in [0usize, 248, 496, 743] {
        let Some(&step) = steps.get(i) else { continue };
        let w = SnapshotWeather::read(&mut a, step).unwrap();
        let (r, t) = (a.planet.radius, step as f64 * a.dt);
        let mut d = draw(&dg, &w.cells(), r, t, VIEWER_SEED);
        let drawn = detail_bits(&d);
        d.settle(&dg, &w.cells());
        println!(
            "play_exact: hour {i}: drawn {drawn:016x}, settled {:016x}",
            detail_bits(&d)
        );
    }
}

/// The viewer's disk cache keeps an hour exactly: cells and waves come back bit for bit, and the
/// picture drawn from them anywhere is the same.
#[test]
fn hour_bytes_round_trip() {
    let g = grid(16, 32);
    let dg = DetailGrid::new(&g, 4);
    let (cover, rain, water) = weather(g.len());
    let (u, v) = winds(&g, |r| [-12.0 * r[1], 12.0 * r[0], 0.0]);
    let w = CellWeather {
        cover: &cover,
        rain: &rain,
        water: Some(&water),
        u: &u,
        v: &v,
    };
    let mut d = draw(&dg, &w, R, 3600.0, VIEWER_SEED);
    d.settle(&dg, &w);
    let b = d.to_bytes();
    let e = Detail::from_bytes(&b).expect("read back");
    assert_eq!(e.to_bytes(), b);
    assert_eq!(e.waves.len(), d.waves.len());
    for (mu, lon) in [(0.3, 1.0), (-0.8, 4.0), (0.0, 0.0), (0.99, 2.5)] {
        assert_eq!(dg_eval(&d, &dg, mu, lon), dg_eval(&e, &dg, mu, lon));
    }
    // another version, a cut file or bytes after the end are refused
    let mut v = b.clone();
    v[4] ^= 1;
    assert!(Detail::from_bytes(&v).is_none());
    assert!(Detail::from_bytes(&b[..b.len() - 1]).is_none());
    let mut long = b.clone();
    long.push(0);
    assert!(Detail::from_bytes(&long).is_none());
}

fn dg_eval(d: &Detail, dg: &DetailGrid, mu: f64, lon: f64) -> [u64; 4] {
    let p = d.eval_at(dg, mu, lon);
    [
        p.g.to_bits(),
        p.cover.to_bits(),
        p.rain.to_bits(),
        p.water.map_or(0, f64::to_bits),
    ]
}

/// The picture of a small world, as numbers rounded to 8 digits (so that another libm's last bit
/// does not matter) and hashed, pinned with [`DRAW_VERSION`]: a change to the drawing fails here
/// until the version is raised (the viewer's disk cache of drawn hours is then made afresh) and
/// the new hash written below.
#[test]
fn drawing_version_pinned() {
    use std::hash::{Hash, Hasher};
    let g = grid(16, 32);
    let dg = DetailGrid::new(&g, 4);
    let (cover, rain, water) = weather(g.len());
    let (u, v) = winds(&g, |r| [-12.0 * r[1], 12.0 * r[0], 3.0 * r[2]]);
    let w = CellWeather {
        cover: &cover,
        rain: &rain,
        water: Some(&water),
        u: &u,
        v: &v,
    };
    let mut d = draw(&dg, &w, R, 5.0e5, VIEWER_SEED);
    d.settle(&dg, &w);
    let mut h = std::collections::hash_map::DefaultHasher::new();
    let mut put = |x: f64| format!("{x:.7e}").hash(&mut h);
    for f in cell_fields(&d.cells) {
        f.iter().for_each(|&x| put(x));
    }
    for wv in &d.waves {
        for x in [wv.fade, wv.back, wv.scale, wv.off] {
            put(x);
        }
    }
    for (mu, lon) in [(0.3, 1.0), (-0.8, 4.0), (0.0, 0.0), (0.99, 2.5)] {
        let p = d.eval_at(&dg, mu, lon);
        for x in [p.g, p.cover, p.rain, p.water.unwrap_or(-1.0)] {
            put(x);
        }
    }
    let pinned: (u32, u64) = (DRAW_VERSION, h.finish());
    assert_eq!(
        pinned,
        (1, 6441181272753309139),
        "the drawing changed: raise DRAW_VERSION and pin the new hash"
    );
}

/// The fits' fused means sum the same values in the same order as the plain ones: bit for bit.
#[test]
fn fused_means_are_exact() {
    for (nlat, nlon, sub) in [(16, 32, 4), (8, 16, 8)] {
        let g = grid(nlat, nlon);
        let dg = DetailGrid::new(&g, sub);
        let f: Vec<f64> = (0..g.len()).map(|i| rnd(i, 11) * 3.0 - 1.0).collect();
        let k: Vec<f64> = (0..g.len())
            .map(|i| if i % 5 == 0 { 0.0 } else { rnd(i, 12) * 2.0 })
            .collect();
        let fine: Vec<f64> = (0..dg.len()).map(|p| rnd(p, 13) - 0.4).collect();
        let shape = |p: usize, y: f64| ((fine[p] + y) / 0.3 + 0.5).clamp(0.0, 1.0);
        let plain: Vec<f64> = dg
            .smooth(&f)
            .iter()
            .enumerate()
            .map(|(p, &y)| shape(p, y))
            .collect();
        let bits = |v: Vec<f64>| v.iter().map(|x| x.to_bits()).collect::<Vec<_>>();
        assert_eq!(bits(dg.mean_smooth(&f, shape)), bits(dg.mean(&plain)));
        let sm = dg.smooth_min(&k);
        let plain: Vec<f64> = fine.iter().zip(&sm).map(|(a, b)| a * b).collect();
        assert_eq!(
            bits(dg.mean_smooth_min(&k, |p, x| fine[p] * x)),
            bits(dg.mean(&plain))
        );
    }
}

// ---------------------------------------------------------------------------------------------
// Invented storms (owner's order of 2026-12-18, question 114, step 2): the record tests.
// ---------------------------------------------------------------------------------------------

/// A storm of 45 m/s at (lat, lon) degrees with its table built against a calm model (the
/// model's own vortex adds nothing to subtract), as [`storms::storm`] builds it.
fn test_storm(id: u32, lat: f64, lon: f64, sense: f64) -> storms::Storm {
    let (p, l) = (lat.to_radians(), lon.to_radians());
    let centre = [p.cos() * l.cos(), p.cos() * l.sin(), p.sin()];
    let f = 2.0 * 7.292e-5 * p.sin();
    let r0 = 900e3;
    let prof = storms::Profile::cle15(45.0, r0, f).unwrap();
    let n = storms::Profile::N;
    let table = (0..=n)
        .map(|i| {
            let r = r0 * i as f64 / n as f64;
            let chi = storms::taper(r, r0);
            let vt = prof.v[i];
            [
                vt * chi,
                -storms::INFLOW.tan() * vt * chi,
                vt / storms::SURFACE_FACTOR * chi,
                -2000.0 * (-(r / 200e3).powi(2)).exp() * chi,
            ]
        })
        .collect();
    storms::Storm {
        id,
        centre,
        sense,
        vm: 45.0,
        rm: prof.rm,
        r0,
        psl: 98000.0,
        table,
    }
}

fn cell_points(dg: &DetailGrid, k: usize, sub: usize) -> Vec<([f64; 3], f64)> {
    let (j, i) = (k / dg.nlon, k % dg.nlon);
    let dl = std::f64::consts::TAU / dg.nlon as f64;
    let (p0, p1) = (dg.mu_edges[j].asin(), dg.mu_edges[j + 1].asin());
    let mut xs = Vec::new();
    let mut ws = Vec::new();
    for p in 0..sub * sub {
        let phi = p0 + (p1 - p0) * ((p / sub) as f64 + 0.5) / sub as f64;
        let lon = (i as f64 - 0.5 + ((p % sub) as f64 + 0.5) / sub as f64) * dl;
        xs.push([phi.cos() * lon.cos(), phi.cos() * lon.sin(), phi.sin()]);
        ws.push(phi.cos());
    }
    dg.bend_all(&mut xs);
    xs.into_iter().zip(ws).collect()
}

/// Rule 1 for storms (ruling 7): over every model cell's region the storms add no mean wind
/// (surface and 850 hPa) and no mean pressure. Exact on the closure's own points; on points
/// twice as dense, within a small part of the storm's wind.
#[test]
fn storms_keep_cell_means() {
    let g = grid(32, 64);
    let dg = DetailGrid::new(&g, 4);
    let mut l = storms::StormLayer {
        storms: vec![
            test_storm(1, 18.0, 40.0, 1.0),
            test_storm(2, -15.0, 200.0, -1.0),
        ],
        closure: Vec::new(),
    };
    l.close(&dg, R, storms::CLOSE_SUB);
    let (mut worst, mut worst_fine, mut cells) = (0.0f64, 0.0f64, 0);
    for k in 0..g.len() {
        for (sub, w) in [
            (storms::CLOSE_SUB, &mut worst),
            (2 * storms::CLOSE_SUB, &mut worst_fine),
        ] {
            let pts = cell_points(&dg, k, sub);
            let mut s = [0.0; 5];
            let mut n = 0.0;
            let mut any = false;
            for (x, a) in &pts {
                let v = l.at(*x, k, R);
                any |= v.chi > 0.0;
                for (c, y) in [v.sfc[0], v.sfc[1], v.w850[0], v.w850[1], v.psl / 100.0]
                    .iter()
                    .enumerate()
                {
                    s[c] += a * y;
                }
                n += a;
            }
            if any && sub == storms::CLOSE_SUB {
                cells += 1;
            }
            for x in s {
                *w = w.max((x / n).abs());
            }
        }
    }
    eprintln!(
        "storms_keep_cell_means: {cells} cells touched; largest mean added {worst:.2e} (m/s or hPa) on the closure's points, {worst_fine:.3} on points twice as dense"
    );
    assert!(cells > 20);
    assert!(worst < 1e-9, "{worst}");
    assert!(worst_fine < 1.5, "{worst_fine}");
}

/// Ruling 7: outside its outer radius a storm changes nothing (wind, pressure, pattern), bit
/// for bit; inside, it does.
#[test]
fn storms_change_nothing_outside_r0() {
    let g = grid(32, 64);
    let dg = DetailGrid::new(&g, 4);
    let s = test_storm(1, 18.0, 40.0, 1.0);
    let mut l = storms::StormLayer {
        storms: vec![s.clone()],
        closure: Vec::new(),
    };
    l.close(&dg, R, storms::CLOSE_SUB);
    let sw = [storms::Swirl::of(&s, 3.0e5, R)];
    let (mut outside, mut inside_changed) = (0, 0);
    for (p, x) in dg.positions().iter().enumerate() {
        let l0 = dg.loc_at(x[2], x[1].atan2(x[0]));
        let k = l0.j * dg.nlon + l0.i;
        let a = l.at(*x, k, R);
        let gx = 0.1 * (p % 17) as f64 - 0.8;
        if storms::angle(s.centre, *x) * R >= s.r0 {
            outside += 1;
            assert_eq!(a, storms::Added::default(), "added outside r0");
            assert_eq!(
                storms::swirl_g(gx, *x, &sw),
                gx,
                "pattern changed outside r0"
            );
        } else if a.sfc[0] != 0.0 || a.sfc[1] != 0.0 {
            inside_changed += 1;
        }
    }
    assert!(
        outside > 1000 && inside_changed > 20,
        "{outside} {inside_changed}"
    );
}

/// Switch off: with no storms the drawing is the previous one, bit for bit (and
/// `drawing_version_pinned` pins it); with storms the cell means of cover and rain stay exact
/// at the fine points and over the cells (after settling).
#[test]
fn storms_off_is_the_old_picture_and_on_keeps_totals() {
    let g = grid(16, 32);
    let dg = DetailGrid::new(&g, 4);
    let (cover, rain, water) = weather(g.len());
    let (u, v) = winds(&g, |r| [-12.0 * r[1], 12.0 * r[0], 3.0 * r[2]]);
    let w = CellWeather {
        cover: &cover,
        rain: &rain,
        water: Some(&water),
        u: &u,
        v: &v,
    };
    let a = draw(&dg, &w, R, 5.0e5, VIEWER_SEED);
    let none = storms::StormLayer::default();
    let b = draw_with(&dg, &w, R, 5.0e5, VIEWER_SEED, None, (0.0, 1e-12), &none);
    assert_eq!(a.to_bytes(), b.to_bytes());
    assert_eq!(a.g, b.g);
    assert_eq!(a.rain, b.rain);
    let mut s = test_storm(1, 18.0, 40.0, 1.0);
    s.r0 = 2.0e6; // a coarse test grid: a storm several cells wide
    let mut layer = storms::StormLayer {
        storms: vec![s],
        closure: Vec::new(),
    };
    layer.close(&dg, R, storms::CLOSE_SUB);
    let c = draw_with(&dg, &w, R, 5.0e5, VIEWER_SEED, None, (0.0, 1e-12), &layer);
    assert_ne!(a.g, c.g);
    assert!(cell_errors(&dg, &c.cover, &cover) < 1e-9);
    assert!(cell_errors(&dg, &c.rain, &rain) < 1e-9);
    // the saved hour keeps the swirls
    let back = Detail::from_bytes(&c.to_bytes()).unwrap();
    assert_eq!(back.swirls, c.swirls);
    assert_eq!(back.storms, c.storms);
    let p = (0.3f64, 0.7f64);
    assert_eq!(back.eval_at(&dg, p.0, p.1), c.eval_at(&dg, p.0, p.1));
}

/// Ruling 8: a storm never appears without a model vortex. A calm world has no vortex and so
/// no track; a warm-core low over a warm sea is found where it is.
#[test]
fn no_storm_without_a_model_vortex() {
    let g = grid(32, 64);
    let n = g.len();
    let geo = storms::Geo {
        nlat: g.nlat,
        nlon: g.nlon,
        radius: R,
        omega: 7.292e-5,
        lat: g.lat.clone(),
        lon: g.lon.clone(),
    };
    let calm = |step: u64| storms::Hour {
        step,
        psl: vec![101_000.0; n],
        uas: vec![3.0; n],
        vas: vec![0.0; n],
        u850: vec![3.0; n],
        v850: vec![0.0; n],
        t250: vec![225.0; n],
        t850: vec![290.0; n],
        uup: vec![5.0; n],
        vup: vec![0.0; n],
        tas: vec![300.0; n],
        sic: None,
        thick: None,
    };
    let land = vec![0.0; n];
    let hours: Vec<(u64, Vec<storms::Vortex>)> = (0..48)
        .map(|s| (s, storms::vortices(&geo, &calm(s), &land)))
        .collect();
    assert!(hours.iter().all(|h| h.1.is_empty()));
    assert!(storms::tracks(&geo, &hours, &mut [], 3600.0).is_empty());
    // a low at about 15°N 60°E: 25 hPa deep, cyclonic, warm aloft
    let (pc, lc) = (15f64.to_radians(), 60f64.to_radians());
    let c = [pc.cos() * lc.cos(), pc.cos() * lc.sin(), pc.sin()];
    let mut h = calm(0);
    for k in 0..n {
        let x = geo.xyz(k);
        let d = storms::angle(c, x) * R;
        let w = (-(d / 600e3).powi(2)).exp();
        h.psl[k] -= 2500.0 * w;
        h.t250[k] += 3.0 * w;
        h.t850[k] += 1.0 * w;
        // anticlockwise flow around the centre
        let t = [
            c[1] * x[2] - c[2] * x[1],
            c[2] * x[0] - c[0] * x[2],
            c[0] * x[1] - c[1] * x[0],
        ];
        let (e, nn) = storms::east_north(x);
        let sp = 20.0 * (d / 300e3) * (-(d / 400e3).powi(2)).exp() / (d / R).sin().max(1e-6);
        for (uu, vv) in [(&mut h.uas, &mut h.vas), (&mut h.u850, &mut h.v850)] {
            uu[k] += sp * (t[0] * e[0] + t[1] * e[1] + t[2] * e[2]);
            vv[k] += sp * (t[0] * nn[0] + t[1] * nn[1] + t[2] * nn[2]);
        }
    }
    let vs = storms::vortices(&geo, &h, &land);
    assert_eq!(vs.len(), 1, "{vs:?}");
    assert!(storms::angle(vs[0].centre, c) < 4f64.to_radians());
    assert_eq!(vs[0].sense, 1.0);
    // the listing's tracks (`toyclim storms`): the same low hour after hour is one track of 12
    // points; with no environment (no potential intensity) it is never drawn, so the viewer's
    // tracks leave it out and `all_tracks` keeps it
    let hours: Vec<(u64, Vec<storms::Vortex>)> = (0..12).map(|s| (s, vs.clone())).collect();
    let all = storms::all_tracks(&geo, &hours, &mut [], 3600.0);
    assert_eq!(all.len(), 1);
    assert_eq!(all[0].points.len(), 12);
    assert!((0..12).all(|i| !all[0].drawn(i)));
    assert!(storms::tracks(&geo, &hours, &mut [], 3600.0).is_empty());
}

/// Question 117 (ruling 2, owner 2026-12-18): a vortex that loses its warm core continues its
/// track but starts none (Bengtsson et al. 2007), and a track lost for less than
/// [`storms::GAP_MAX`] and found again within reach is the same track (TempestExtremes); lost
/// for longer, it is two.
#[test]
fn tracks_continue_on_a_weaker_test_and_bridge_gaps() {
    let g = grid(32, 64);
    let n = g.len();
    let geo = storms::Geo {
        nlat: g.nlat,
        nlon: g.nlon,
        radius: R,
        omega: 7.292e-5,
        lat: g.lat.clone(),
        lon: g.lon.clone(),
    };
    let land = vec![0.0; n];
    // a low at 15°N, `lon` °E, 25 hPa deep, cyclonic; warm aloft if `warm`
    let low = |lon: f64, warm: bool| {
        let (pc, lc) = (15f64.to_radians(), lon.to_radians());
        let c = [pc.cos() * lc.cos(), pc.cos() * lc.sin(), pc.sin()];
        let mut h = storms::Hour {
            step: 0,
            psl: vec![101_000.0; n],
            uas: vec![3.0; n],
            vas: vec![0.0; n],
            u850: vec![3.0; n],
            v850: vec![0.0; n],
            t250: vec![225.0; n],
            t850: vec![290.0; n],
            uup: vec![5.0; n],
            vup: vec![0.0; n],
            tas: vec![300.0; n],
            sic: None,
            thick: None,
        };
        for k in 0..n {
            let x = geo.xyz(k);
            let d = storms::angle(c, x) * R;
            let w = (-(d / 600e3).powi(2)).exp();
            h.psl[k] -= 2500.0 * w;
            if warm {
                h.t250[k] += 3.0 * w;
            }
            h.t850[k] += 1.0 * w;
            let t = [
                c[1] * x[2] - c[2] * x[1],
                c[2] * x[0] - c[0] * x[2],
                c[0] * x[1] - c[1] * x[0],
            ];
            let (e, nn) = storms::east_north(x);
            // broad enough for the 3 × 3 mean vorticity of this coarse grid
            let sp = 20.0 * (d / 600e3) * (-(d / 800e3).powi(2)).exp() / (d / R).sin().max(1e-6);
            for (uu, vv) in [(&mut h.uas, &mut h.vas), (&mut h.u850, &mut h.v850)] {
                uu[k] += sp * (t[0] * e[0] + t[1] * e[1] + t[2] * e[2]);
                vv[k] += sp * (t[0] * nn[0] + t[1] * nn[1] + t[2] * nn[2]);
            }
        }
        h
    };
    let cold = storms::trackable(&geo, &low(60.0, false), &land);
    assert_eq!(cold.len(), 1, "{cold:?}");
    assert!(!cold[0].full);
    assert!(storms::vortices(&geo, &low(60.0, false), &land).is_empty());
    let warm = storms::trackable(&geo, &low(60.0, true), &land);
    assert!(warm.len() == 1 && warm[0].full);
    // without a warm core it starts nothing
    let hours: Vec<(u64, Vec<storms::Vortex>)> = (0..12).map(|s| (s, cold.clone())).collect();
    assert!(storms::all_tracks(&geo, &hours, &mut [], 3600.0).is_empty());
    // with one first, it is followed on without
    let hours: Vec<(u64, Vec<storms::Vortex>)> = (0..24)
        .map(|s| (s, if s < 12 { warm.clone() } else { cold.clone() }))
        .collect();
    let all = storms::all_tracks(&geo, &hours, &mut [], 3600.0);
    assert_eq!(all.len(), 1);
    assert_eq!(all[0].points.len(), 24);
    // lost for 10 hours, found again 4° on: one track; lost for 20 hours: two
    let moved = storms::trackable(&geo, &low(64.0, true), &land);
    for (lost, count) in [(10u64, 1usize), (20, 2)] {
        let hours: Vec<(u64, Vec<storms::Vortex>)> = (0..12)
            .map(|s| (s, warm.clone()))
            .chain((12 + lost..24 + lost).map(|s| (s, moved.clone())))
            .collect();
        let all = storms::all_tracks(&geo, &hours, &mut [], 3600.0);
        assert_eq!(all.len(), count, "lost {lost} h");
    }
}
