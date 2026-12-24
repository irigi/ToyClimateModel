//! Radiation called less often than every step (`radiation/held.rs`): `[radiation] interval` and
//! `every`. The single-column tests of docs/plans/radiation-interval.md, sections 4.3 and 7.

use super::*;

const LAND: &str = include_str!("../../../../cases/scm/dry_land_diurnal.toml");
const OCEAN: &str = include_str!("../../../../cases/scm/ocean_diurnal.toml");
const SNOW: &str = include_str!("../../../../cases/scm/snow_melt.toml");

fn build(text: &str) -> Result<Scm, String> {
    Scm::from_config(&Config::parse(text).map_err(|e| e.to_string())?)
}

/// `text` with the two-stream radiation, a step of 15 min, clouds if it is moist, and `keys` in
/// the radiation block.
fn with(text: &str, keys: &str) -> String {
    let mut c: toml::Table = text.parse().unwrap();
    let mut r = toml::Table::new();
    r.insert("scheme".into(), "semigray".into());
    r.extend(keys.parse::<toml::Table>().unwrap());
    c.insert("radiation".into(), r.into());
    c["scm"].as_table_mut().unwrap()["dt"] = "15min".into();
    if c.contains_key("moisture") {
        let cl: toml::Table = "scheme = \"diagnostic\"\ncre_split = true".parse().unwrap();
        c.insert("clouds".into(), cl.into());
    }
    toml::to_string(&c).unwrap()
}

fn moist_land() -> String {
    LAND.replace("beta = 0.0", "beta = 0.5").replace(
        "[convection]\nscheme = \"dry\"",
        "[convection]\nscheme = \"sbm\"\n\n[moisture]\ncondensable = \"water\"",
    )
}

fn columns(keys: &str) -> Vec<(&'static str, Scm)> {
    [
        ("dry_land", LAND.to_string()),
        ("moist_land", moist_land()),
        ("ocean", OCEAN.to_string()),
        ("snow", SNOW.to_string()),
    ]
    .into_iter()
    .map(|(n, t)| (n, build(&with(&t, keys)).unwrap()))
    .collect()
}

fn bits(s: &Scm, r: &ScmRecord) -> Vec<u64> {
    let v = [&s.state.t, &s.state.q, &s.state.u, &s.state.v, &r.diag];
    let e = [r.ts, r.energy_residual, r.water_residual];
    v.into_iter()
        .flatten()
        .chain(&e)
        .map(|x| x.to_bits())
        .collect()
}

/// Times of the full calls in the first `n` steps (the held block is written only by a call).
fn call_times(s: &mut Scm, n: usize) -> Vec<f64> {
    let mut out = Vec::new();
    for _ in 0..n {
        let (t, before) = (s.time, s.sfc.held.clone());
        s.step();
        if s.sfc.held != before {
            out.push(t);
        }
    }
    out
}

/// `interval` in the column model: a call in the first step of each interval, also when the
/// interval is not a whole number of steps. The column's step is the whole Δt_p, not half of it
/// as in the 3-D leapfrog; before 2026-12-24 calls were missed here.
#[test]
fn interval_calls_in_the_column_model() {
    let mut s = build(&with(LAND, "interval = \"1000s\"")).unwrap();
    let calls = call_times(&mut s, 24);
    let expected: Vec<f64> = (0..24)
        .map(|n| n as f64 * 900.0)
        .filter(|t| *t == 0.0 || (t / 1000.0).floor() != ((t - 900.0) / 1000.0).floor())
        .collect();
    assert_eq!(calls, expected);
    let mut s = build(&with(LAND, "interval = \"1h\"")).unwrap();
    assert_eq!(call_times(&mut s, 12), [0.0, 3600.0, 7200.0]);
}

/// Steps between calls: `every`, shortened where the sun turns faster than `max_sun_angle`;
/// without a turning sun `every` alone.
#[test]
fn steps_between_calls() {
    let n = |text: &str, keys: &str| {
        let s = build(&with(text, keys)).unwrap();
        let n: usize = s.schemes.iter().map(|x| x.sun_times(0.0).len()).sum();
        n.max(1)
    };
    // solar day 24 h (86401 s): 15° = 1 h = 4 steps of 15 min
    assert_eq!(n(LAND, "every = 4"), 4);
    assert_eq!(n(LAND, "every = 100"), 4);
    assert_eq!(n(LAND, "every = 100\nmax_sun_angle = 7.5"), 2);
    assert_eq!(n(LAND, "every = 3"), 3);
    assert_eq!(n(LAND, "every = 1"), 1);
    let fast = LAND.replace(
        "preset = \"earth\"",
        "preset = \"earth\"\nrotation_rate = 2.91087e-4",
    );
    assert_eq!(n(&fast, "every = 4"), 1);
    let still = LAND.replace("diurnal = true", "diurnal = false");
    assert_eq!(n(&still, "every = 100"), 100);
    let mut s = build(&with(LAND, "every = 4")).unwrap();
    assert_eq!(call_times(&mut s, 12), [0.0, 3600.0, 7200.0]);
}

/// The slant of a call is the mean cos z of the sunlit steps up to the next call: a call before
/// sunrise lets the light of the later steps in as a full solve at that mean would, and a call
/// with only dark steps ahead keeps no sunlight at all.
#[test]
fn slant_of_a_call() {
    let mut s = build(&with(LAND, "every = 4")).unwrap();
    let rsds = s.diag_index("rsds").unwrap();
    let rsdt = s.diag_index("rsdt").unwrap();
    let nsw = 2 * s.state.nlev;
    let (mut mixed, mut dark) = (0, 0);
    for block in 0..48 {
        let o = s.orbit.clone().unwrap();
        let mu: Vec<f64> = (0..4)
            .map(|i| {
                o.cos_zenith(
                    &o.sun(s.time + 900.0 * i as f64),
                    s.settings.lat,
                    s.settings.lon,
                )
            })
            .collect();
        let lit: Vec<f64> = mu.iter().copied().filter(|z| *z > 0.0).collect();
        let share: Vec<f64> = (0..4)
            .map(|_| {
                let d = s.step().diag;
                if d[rsdt] > 0.0 {
                    d[rsds] / d[rsdt]
                } else {
                    0.0
                }
            })
            .collect();
        let held = &s.sfc.held[1 + nsw..1 + nsw + 2];
        if lit.is_empty() {
            dark += 1;
            assert!(
                held.iter().all(|x| *x == 0.0),
                "sunlight in a dark block {block}"
            );
        }
        // one transmissivity for all lit steps of the block
        let on: Vec<f64> = share.iter().copied().filter(|x| *x > 0.0).collect();
        assert_eq!(on.len(), lit.len(), "block {block}");
        assert!(on.iter().all(|x| (x - on[0]).abs() < 1e-12));
        mixed += usize::from(!lit.is_empty() && lit.len() < 4);
    }
    assert!(mixed > 0 && dark > 0, "{mixed} mixed, {dark} dark blocks");
}

/// A held block that does not cover the present step (a restart with other settings, or a block
/// carried over from another run) is not used: the first step calls.
#[test]
fn a_foreign_held_block_is_not_used() {
    let angle = "\nmax_sun_angle = 60.0";
    let run = |every: usize, steps: usize| {
        let mut s = build(&with(LAND, &format!("every = {every}{angle}"))).unwrap();
        for _ in 0..steps {
            s.step();
        }
        s
    };
    // written with 4 steps between calls, continued with 8 at step 12: the block ends there
    let (a, mut b) = (run(4, 12), run(8, 12));
    b.sfc.held = a.sfc.held.clone();
    assert_eq!(call_times(&mut b, 5), [12.0 * 900.0, 16.0 * 900.0]);
    // a block of step 0 at step 50, and one of step 50 at step 2
    for (from, to) in [(1, 50), (50, 2)] {
        let (a, mut b) = (run(8, from), run(8, to));
        b.sfc.held = a.sfc.held.clone();
        assert_eq!(call_times(&mut b, 1), [to as f64 * 900.0]);
    }
    // its own block is used
    assert!(call_times(&mut run(8, 12), 1).is_empty());
}

/// Key absent, `every = 1`, and an `every` that the sun's angle shortens to one step: bitwise the
/// same for ten days, and no held block.
#[test]
fn one_step_is_bitwise_the_default() {
    for keys in ["every = 1", "every = 4\nmax_sun_angle = 5.0"] {
        for ((name, mut a), (_, mut b)) in columns("").into_iter().zip(columns(keys)) {
            for step in 0..960 {
                let (ra, rb) = (a.step(), b.step());
                assert_eq!(bits(&a, &ra), bits(&b, &rb), "{name} {keys} step {step}");
            }
            assert!(b.sfc.held.is_empty());
        }
    }
}

/// Every step of ten days closes energy and water, with the snow melting under held fluxes.
#[test]
fn held_steps_conserve() {
    for keys in ["every = 4", "every = 12\nmax_sun_angle = 45.0"] {
        for (name, mut s) in columns(keys) {
            let (mut e, mut w) = (0.0f64, 0.0f64);
            let snow = s.surface.snow[0];
            for _ in 0..960 {
                let r = s.step();
                e = e.max(r.energy_residual.abs());
                w = w.max(r.water_residual.abs());
            }
            assert!(
                e < 1e-6 && w < 1e-9,
                "{name} {keys}: {e:.2e} W/m2, {w:.2e} kg/m2/s"
            );
            if name == "snow" {
                assert!(snow > 0.0 && s.surface.snow[0] < snow, "no snow melted");
            }
        }
    }
}

/// `heating_below_sigma` only adds its field.
#[test]
fn low_heating_is_output_only() {
    let mut a = build(&with(&moist_land(), "")).unwrap();
    let mut b = build(&with(&moist_land(), "heating_below_sigma = 0.8")).unwrap();
    let i = b.diag_index("rad_low").unwrap();
    for _ in 0..200 {
        let (ra, mut rb) = (a.step(), b.step());
        let low = rb.diag.remove(i);
        assert!(low != 0.0 && low.abs() < 200.0, "{low} K/day");
        assert_eq!(bits(&a, &ra), bits(&b, &rb));
    }
}

#[test]
fn refused_keys() {
    for (keys, word) in [
        ("every = 0", "whole number"),
        ("every = 2.5", "whole number"),
        ("max_sun_angle = 15.0", "needs `every`"),
        ("every = 4\ninterval = \"1h\"", "not both"),
        ("every = 4\nmax_sun_angle = 0.0", "max_sun_angle"),
        ("heating_below_sigma = 1.5", "heating_below_sigma"),
    ] {
        let e = build(&with(LAND, keys)).err().unwrap_or_default();
        assert!(e.contains(word), "{keys}: {e}");
    }
}

/// Not a test: the columns of docs/plans/radiation-interval.md (4.3, 7.2). Runs every `*.toml` in
/// the folder `RADINT_DIR` and writes, for every step, the time at its start, the diagnostics, and
/// after it the ground's and all layers' temperatures to `*.f64` (little-endian, one row per step;
/// the names in `*.names`). A file `*.deck` beside the case ('0' and '1', one per step) prescribes
/// one cloud deck, on or off; then only radiation and the boundary layer with the surface act.
#[test]
#[ignore = "runs the columns of the radiation-interval plan; needs RADINT_DIR"]
fn columns_of_the_plan() {
    use rayon::prelude::*;
    let dir = std::path::PathBuf::from(std::env::var("RADINT_DIR").unwrap());
    let mut cases: Vec<_> = std::fs::read_dir(&dir)
        .unwrap()
        .map(|e| e.unwrap().path())
        .filter(|p| p.extension().is_some_and(|x| x == "toml"))
        .collect();
    cases.sort();
    cases.par_iter().for_each(|p| {
        if p.with_extension("names").exists() {
            return;
        }
        let cfg = Config::parse(&std::fs::read_to_string(p).unwrap()).unwrap();
        let mut s = Scm::from_config(&cfg).unwrap();
        let deck = std::fs::read(p.with_extension("deck")).ok();
        let l = s.state.nlev;
        let few: Vec<usize> = (0..s.schemes.len())
            .filter(|&i| {
                ["two_stream_radiation", "kprofile_boundary_layer"].contains(&s.schemes[i].name())
            })
            .collect();
        let steps = (cfg.length.0 / s.settings.dt).round() as usize;
        let mut out = Vec::new();
        let (mut e, mut w) = (0.0f64, 0.0f64);
        for n in 0..steps {
            let t0 = s.time;
            let r = match &deck {
                None => s.step(),
                Some(d) => {
                    s.sfc.cloud = vec![0.0; 3 * l];
                    for k in 0..l {
                        if (0.75..0.85).contains(&s.sigma[k]) && d[n] == b'1' {
                            s.sfc.cloud[k] = 1.0;
                        }
                    }
                    let mass: f64 = (0..l).map(|k| s.sfc.cloud[k] * s.dp[k]).sum();
                    for k in 0..l {
                        // 50 g/m² in all, by mass
                        if s.sfc.cloud[k] > 0.0 {
                            s.sfc.cloud[l + k] = 0.05 * s.dp[k] / mass;
                        }
                    }
                    s.step_with(&few)
                }
            };
            e = e.max(r.energy_residual.abs());
            w = w.max(r.water_residual.abs());
            out.push(t0);
            out.extend(&r.diag);
            out.push(r.ts);
            out.extend(&s.state.t);
        }
        let bytes: Vec<u8> = out.iter().flat_map(|x: &f64| x.to_le_bytes()).collect();
        std::fs::write(p.with_extension("f64"), bytes).unwrap();
        let mut names = vec!["time".to_string()];
        names.extend(s.names.iter().map(|n| n.to_string()));
        names.push("ts".into());
        names.extend((0..l).map(|k| format!("t{k}")));
        let snow = s.surface.snow[0];
        let text = format!("{}\n{e:e} {w:e} {snow}\n", names.join(" "));
        std::fs::write(p.with_extension("names"), text).unwrap();
    });
}
