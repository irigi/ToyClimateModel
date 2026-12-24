//! `[boundary_layer] snow_roughness`: the column tests of the pass rule of
//! docs/plans/snow-smooth-option.md (section 3: B1, B2, B4, C1–C5 and the printed A4), fixed
//! before the code, and the refused combinations. **The option did not pass: C1 is missed.** B2
//! was reworded after the result (owner's decision, question 286; plan, section 3b).

use super::*;
use crate::physics::radiation::STEFAN_BOLTZMANN;
use crate::physics::surface_flux::{tile_exchange, ExchangeParams, LowestLevel, SnowOnLand};
use crate::surface::TileKind;

const SNOW: &str = include_str!("../../../../cases/scm/snow_melt.toml");
const OCEAN: &str = include_str!("../../../../cases/scm/ocean_diurnal.toml");
const ICE: &str = include_str!("../../../../cases/scm/sea_ice.toml");
const SMOOTH: &str = "snow_roughness = \"smooth\"";
const VEGETATION: &str = "\n[vegetation]\nmode = \"prognostic\"\ninit = \"forest\"\n\
                          coupling = \"synchronous\"\n";

fn with(text: &str, line: &str) -> String {
    assert!(text.contains("[boundary_layer]\n"));
    text.replace("[boundary_layer]\n", &format!("[boundary_layer]\n{line}\n"))
}

fn put(text: &str, from: &str, to: &str) -> String {
    assert!(text.contains(from), "{from}");
    text.replace(from, to)
}

fn build(text: &str) -> Result<Scm, String> {
    Scm::from_config(&Config::parse(text).map_err(|e| e.to_string())?)
}

/// Land with melting snow, the same with vegetation, open sea, partly open sea ice, and a mixed
/// cell of snowy land, water and ice; `line` in the boundary-layer block.
fn columns(line: &str) -> Vec<(&'static str, Scm)> {
    let mut veg = build(&with(&format!("{SNOW}{VEGETATION}"), line)).unwrap();
    veg.surface.vegetation.as_mut().unwrap().set(0, 0.3, 0.7);
    let open_ice = put(ICE, "ice_thickness = 1.0", "ice_thickness = 0.3");
    let mut mixed = build(&with(&open_ice, line)).unwrap();
    mixed.surface.set_land(&[0.5], 0.0);
    mixed.surface.bucket[0] = 80.0;
    mixed.surface.snow[0] = 40.0;
    vec![
        ("snow", build(&with(SNOW, line)).unwrap()),
        ("snow with vegetation", veg),
        ("sea", build(&with(OCEAN, line)).unwrap()),
        ("ice", build(&with(&open_ice, line)).unwrap()),
        ("mixed", mixed),
    ]
}

fn bits(s: &Scm, r: &ScmRecord) -> Vec<u64> {
    let f = &s.surface;
    let soil: Vec<f64> = f.soil_t.iter().flatten().copied().collect();
    [
        &s.state.t, &s.state.q, &s.state.u, &s.state.v, &r.diag, &f.t_ml, &f.ice_h, &f.snow,
        &f.bucket, &soil,
    ]
    .iter()
    .flat_map(|v| v.iter().map(|x| x.to_bits()))
    .collect()
}

fn run(s: &mut Scm, days: usize) -> ScmRecord {
    let n = (days as f64 * 86400.0 / s.settings.dt).round() as usize;
    (0..n).fold(ScmRecord::default(), |_, _| s.step())
}

/// B1: 30 days on five surfaces: the key absent and `"land"` agree bit for bit. The printed sums
/// of the bits are compared with the code before the key (docs/progress.md).
#[test]
fn off_is_bitwise_the_absent_key() {
    let named = columns("snow_roughness = \"land\"");
    for ((name, mut a), (_, mut b)) in columns("").into_iter().zip(named) {
        let (ra, rb) = (run(&mut a, 30), run(&mut b, 30));
        let x = bits(&a, &ra);
        assert_eq!(x, bits(&b, &rb), "{name}");
        let sum = x.iter().fold(0xcbf29ce484222325u64, |h, v| {
            (h ^ v).wrapping_mul(0x100000001b3)
        });
        eprintln!("B1 {name}: {sum:016x}");
    }
}

/// B2, second half of the wording of question 286 (plan, section 3b): bitwise as without the option
/// where no open snowy land is in the cell. Land without snow, land all under trees (by the map and
/// by the scheme), sea and sea ice over 10 days; the mixed cell with all its land under trees over
/// 10 days, and with the snow taken off its land before every step, 480 steps.
#[test]
fn bitwise_where_no_open_snowy_land_is() {
    type Prepare = fn(&mut Scm);
    let bare: Prepare = |s| s.surface.snow[0] = 0.0;
    let map: Prepare = |s| {
        if let Some(r) = s.surface.snow_roughness.as_mut() {
            r.trees = vec![1.0];
        }
    };
    let scheme: Prepare = |s| s.surface.vegetation.as_mut().unwrap().set(0, 1.0, 1.0);
    let nothing: Prepare = |_| {};
    let warm = put(SNOW, "t_air = 278.0", "t_air = 295.0");
    let warm = put(&warm, "t_initial = 272.0", "t_initial = 295.0");
    let veg = format!("{SNOW}{VEGETATION}");
    for (name, text, prepare, days) in [
        ("no snow", warm.as_str(), bare, 10),
        ("all trees, map", SNOW, map, 10),
        // the scheme's trees move with the climate: one day, too short to lose any
        ("all trees, scheme", veg.as_str(), scheme, 1),
        ("sea", OCEAN, nothing, 10),
        ("ice", ICE, nothing, 10),
    ] {
        let (mut a, mut b) = (build(text).unwrap(), build(&with(text, SMOOTH)).unwrap());
        prepare(&mut a);
        prepare(&mut b);
        assert!(b.surface.snow_roughness.is_some());
        let (ra, rb) = (run(&mut a, days), run(&mut b, days));
        assert_eq!(bits(&a, &ra), bits(&b, &rb), "{name}");
    }
    let (mut a, mut b) = mixed_cells();
    map(&mut b);
    let (ra, rb) = (run(&mut a, 10), run(&mut b, 10));
    assert_eq!(bits(&a, &ra), bits(&b, &rb), "mixed cell, all trees");
    // snow falls within two steps here; it is taken off the land again in both columns
    let (mut a, mut b) = mixed_cells();
    for step in 0..480 {
        bare(&mut a);
        bare(&mut b);
        let (ra, rb) = (a.step(), b.step());
        assert_eq!(
            bits(&a, &ra),
            bits(&b, &rb),
            "mixed cell, no snow on land, step {step}"
        );
    }
}

/// The mixed cell of [`columns`] without and with the option.
fn mixed_cells() -> (Scm, Scm) {
    let of = |line| columns(line).pop().unwrap().1;
    (of(""), of(SMOOTH))
}

/// B2, first half of the wording of question 286: beside open snowy land, water and ice keep the
/// same roughness and the same exchange coefficients *at given air* (the friction velocity kept from
/// the step before belongs to it: the water's Charnock roughness is made from it). Before the
/// rewording their temperatures had to stay bitwise too; they move through the shared lowest air, and
/// are printed here.
#[test]
fn water_and_ice_keep_their_exchange_at_given_air() {
    // the parameters the two cases give the scheme: they differ in the option alone
    let params = |text: &str| {
        let pc = Config::parse(text).unwrap().physics.unwrap();
        crate::physics::kprofile(&pc.boundary_layer.params)
            .unwrap()
            .exchange
    };
    let (off, on) = (params(ICE), params(&with(ICE, SMOOTH)));
    assert_eq!(on.snow_on_land, SnowOnLand::Smooth);
    let same = ExchangeParams {
        snow_on_land: off.snow_on_land,
        ..on.clone()
    };
    assert_eq!(format!("{off:?}"), format!("{same:?}"));

    // the boundary layer alone, from the same air and the same friction velocity kept
    let (mut a, mut b) = mixed_cells();
    let bl = |s: &Scm| {
        s.schemes
            .iter()
            .position(|x| x.name() == "kprofile_boundary_layer")
    };
    let i = bl(&a).expect("no boundary layer");
    assert_eq!(bl(&b), Some(i));
    for s in [&mut a, &mut b] {
        s.surface.ustar[0] = 0.3;
        s.settings.lat = 0.0; // no turning of the wind after the scheme: `drag` reads its own wind
        s.step_with(&[i]);
        assert_eq!((s.sfc.tiles.len(), s.sfc.ustar_prev), (3, 0.3));
    }
    // drag of water and ice in the scheme itself: their stress over the new wind, rho C_D |V|
    let drag = |s: &Scm| s.sfc.tau_sea[0] / s.state.u.last().unwrap();
    let (x, y) = (drag(&a), drag(&b));
    eprintln!("B2 mixed cell: drag of water and ice {x:.6e} and {y:.6e} kg/m2/s");
    assert!(x > 0.0 && (y / x - 1.0).abs() < 1e-12, "{x:e} {y:e}");
    assert_ne!(a.sfc.taux, b.sfc.taux, "the land did not change");

    let g = a.planet.gravity;
    for (x, y) in a.sfc.tiles.iter().zip(&b.sfc.tiles) {
        assert_eq!(x.kind, y.kind);
        let land = x.kind == TileKind::Land;
        for ri in [-1.0, -0.1, 0.0, 0.05, 0.3, 1.0] {
            for (wind, ustar) in [(1.0, 0.0), (6.0, 0.2), (20.0, 0.9)] {
                let air = LowestLevel {
                    z: 60.0,
                    wind,
                    t: 270.0,
                    rho: 1.3,
                };
                let p = tile_exchange(&off, x.kind, x.z0, ustar, g, air, ri);
                let q = tile_exchange(&on, y.kind, y.z0, ustar, g, air, ri);
                if land {
                    assert!(q.z0m < p.z0m && q.ch < p.ch, "the snow is not smoother");
                } else {
                    // exact: heat and vapour too, which the scheme does not give out by tile
                    assert_eq!(p, q, "{:?} at Ri {ri}, {wind} m/s", x.kind);
                }
            }
        }
        eprintln!(
            "B2 mixed cell, first step, {:?}: temperature {:+.1e} K",
            x.kind,
            y.ts_new - x.ts_new
        );
    }
}

/// SPEC.md §9.5.1 tolerances. Returns the largest residuals of energy and water.
fn conserves(name: &str, s: &mut Scm, steps: usize, alone: bool) -> [f64; 2] {
    let mut most = [0.0f64; 2];
    for step in 0..steps {
        let first = if alone { 0 } else { s.schemes.len() };
        for i in first..=s.schemes.len() {
            let r = if i < s.schemes.len() {
                s.step_with(&[i])
            } else {
                s.step()
            };
            let (e, w) = (r.energy_residual.abs(), r.water_residual.abs());
            assert!(
                e < 1e-6 && w < 1e-9 && r.ts.is_finite(),
                "{name} step {step} scheme {i}: {e:.2e} W/m2, {w:.2e} kg/m2/s"
            );
            most = [most[0].max(e), most[1].max(w)];
        }
    }
    most
}

/// B4: every scheme and the chain close energy and water with the option: the five surfaces at
/// 1 bar, melting snow at 0.1 and 10 bar, thin snow until the last of it goes, and snowfall.
#[test]
fn conserves_energy_and_water() {
    let mut all = columns(SMOOTH);
    let on = with(SNOW, SMOOTH);
    for (name, pa) in [("snow 0.1 bar", "1.0e4"), ("snow 10 bar", "1.0e6")] {
        let t = put(
            &on,
            "surface_pressure = 100000.0",
            &format!("surface_pressure = {pa}"),
        );
        all.push((name, build(&t).unwrap()));
    }
    // warm air and ground (some snow falls again later: the test asks that it was gone once)
    let warm = put(&on, "t_air = 278.0", "t_air = 290.0");
    let warm = put(&warm, "t_initial = 272.0", "t_initial = 285.0");
    let mut thin = build(&warm).unwrap();
    thin.surface.snow[0] = 1.0;
    all.push(("last snow", thin));
    let cold = put(&on, "t_air = 278.0", "t_air = 266.0");
    let cold = put(&cold, "t_initial = 272.0", "t_initial = 266.0");
    let mut falling = build(&cold).unwrap();
    falling.surface.snow[0] = 0.0;
    for k in 0..falling.state.nlev {
        let c = falling.cond.clone().unwrap();
        falling.state.q[k] = 1.1 * c.qsat(&falling.planet, falling.state.t[k], falling.p[k]);
    }
    all.push(("snowfall", falling));
    for (name, mut s) in all {
        let before = s.surface.snow[0];
        let (mut r, mut least) = ([0.0f64; 2], before);
        for _ in 0..96 {
            let x = conserves(name, &mut s, 1, true);
            r = [r[0].max(x[0]), r[1].max(x[1])];
            least = least.min(s.surface.snow[0]);
        }
        let after = s.surface.snow[0];
        eprintln!(
            "B4 {name}: {:.1e} W/m2, {:.1e} kg/m2/s; snow {before:.1} -> {after:.1} kg/m2",
            r[0], r[1]
        );
        match name {
            "last snow" => assert_eq!(least, 0.0),
            "snowfall" => assert!(after > 0.0),
            _ => {}
        }
    }
}

/// A night without end: no sun, the wind held, deep snow, air and ground at `t` \[K\] at start.
fn night(line: &str, t: f64, wind: f64, dt: &str, planet: &str) -> Scm {
    let mut c = with(SNOW, line);
    for (from, to) in [
        ("t_air = 278.0", format!("t_air = {t:.1}")),
        (
            "t_tropopause = 210.0",
            format!("t_tropopause = {:.1}", t.min(210.0)),
        ),
        ("t_initial = 272.0", format!("t_initial = {t:.1}")),
        ("snow = 40.0", "snow = 1000.0".into()),
        ("wind = [6.0, 0.0]", format!("wind = [{wind:.1}, 0.0]")),
        (
            "wind_mode = \"geostrophic\"",
            "wind_mode = \"fixed\"\ninsolation = 0.0".into(),
        ),
        ("dt = \"30min\"", format!("dt = \"{dt}\"")),
    ] {
        c = put(&c, from, &to);
    }
    let c = match planet.split_once('=') {
        Some(("p", pa)) => put(
            &c,
            "surface_pressure = 100000.0",
            &format!("surface_pressure = {pa}"),
        ),
        Some(("g", g)) => put(
            &c,
            "preset = \"earth\"",
            &format!("preset = \"earth\"\ngravity = {g}"),
        ),
        _ => c,
    };
    build(&c).unwrap()
}

/// What ten days of [`night`] say.
struct Night {
    /// Mean skin temperature of the last 5 days, and mean lowest-level temperature \[K\].
    skin: f64,
    air: f64,
    /// Largest shortfall of the skin below the temperature of radiation and ground heat \[K\].
    below: f64,
    /// The same with the evaporation and the heat exchanged with the air added (printed only:
    /// the cause of the misses, no test), and `below` over the last 5 days.
    below_all: f64,
    below_late: f64,
    /// Mean |second difference| of the skin over the last 5 days \[K\].
    flutter: f64,
    /// Heat drawn from the air, mean of the 10 days \[W m⁻²\].
    drawn: f64,
}

fn ten_days(s: &mut Scm, name: &str) -> Night {
    let n = (10.0 * 86400.0 / s.settings.dt).round() as usize;
    let (lw, h) = (s.diag_index("rlds").unwrap(), s.diag_index("shf").unwrap());
    let mut skin = Vec::with_capacity(n);
    let (mut below, mut drawn, mut air) = (f64::NEG_INFINITY, 0.0, 0.0);
    let (mut below_all, mut below_late) = (f64::NEG_INFINITY, f64::NEG_INFINITY);
    let le = s.diag_index("lhf").unwrap();
    for i in 0..n {
        let r = s.step();
        assert!(
            r.ts.is_finite() && r.energy_residual.abs() < 1e-6 && r.water_residual.abs() < 1e-9,
            "{name} step {i}: {} K, {:.1e} W/m2, {:.1e} kg/m2/s",
            r.ts,
            r.energy_residual,
            r.water_residual
        );
        let t = &s.sfc.tiles[0];
        let floor = ((r.diag[lw] - t.ground).max(0.0) / STEFAN_BOLTZMANN).powf(0.25);
        below = below.max(floor - t.ts_new);
        let all = r.diag[lw] - t.ground - r.diag[h] - r.diag[le] - t.fusion * t.evap;
        below_all = below_all.max((all.max(0.0) / STEFAN_BOLTZMANN).powf(0.25) - t.ts_new);
        if i >= n / 2 {
            below_late = below_late.max(floor - t.ts_new);
        }
        drawn -= r.diag[h] / n as f64;
        skin.push(t.ts_new);
        if i >= n / 2 {
            air += s.state.t[s.state.nlev - 1] / (n - n / 2) as f64;
        }
    }
    let late = &skin[n / 2..];
    let flutter = late
        .windows(3)
        .map(|w| (w[2] - 2.0 * w[1] + w[0]).abs())
        .sum::<f64>()
        / (late.len() - 2) as f64;
    Night {
        skin: late.iter().sum::<f64>() / late.len() as f64,
        air,
        below,
        below_all,
        below_late,
        flutter,
        drawn,
    }
}

const WINDS: [f64; 5] = [1.0, 3.0, 5.0, 8.0, 12.0];
const AIRS: [f64; 3] = [220.0, 250.0, 270.0];

/// **C1 is MISSED, and this test says so; it is no pass.** The rule: in no run may the skin lie more
/// than 0.5 K below the temperature at which its emission equals the longwave down plus the heat from
/// the ground. With the option 8 of 15 runs do, by up to 0.78 K. Cause: that floor leaves out what the
/// snow loses by evaporation and to colder air (with both the shortfall is zero, plan, section 3a);
/// today's 100 mm misses more often. The rule and its limit stand as written (owner's decision, question
/// 286), and the verdict on the option stays "not passed". The test fails if the miss changes, for better
/// or worse: then the record has to be changed with it.
#[test]
fn c1_stays_missed_as_recorded() {
    const LIMIT: f64 = 0.5;
    const RECORDED: [(f64, f64); 8] = [
        (250.0, 1.0),
        (250.0, 3.0),
        (250.0, 5.0),
        (270.0, 1.0),
        (270.0, 3.0),
        (270.0, 5.0),
        (270.0, 8.0),
        (270.0, 12.0),
    ];
    let (mut missed, mut worst) = (Vec::new(), f64::NEG_INFINITY);
    for t in AIRS {
        for u in WINDS {
            let below = ten_days(&mut night(SMOOTH, t, u, "15min", ""), "C1").below;
            worst = worst.max(below);
            if below > LIMIT {
                eprintln!("C1 MISSED at {t} K, {u} m/s: {below:.3} K below the floor");
                missed.push((t, u));
            }
        }
    }
    assert_eq!(
        missed, RECORDED,
        "the runs that miss C1 are not those on record"
    );
    assert!(
        (worst - 0.779).abs() < 0.005,
        "worst {worst:.3} K, on record 0.779"
    );
}

/// C2–C4: the cold night with the option on and off and with half the time step; what concerns C1 is
/// printed. **C4 is undecided by the rule, not failed** ("a miss is a finding …: undecided, not failed"),
/// in the two calm runs on record, where a smoother surface sends less heat up into colder air: 0.010 and
/// 0.039 W m⁻² more drawn. The test holds to that record; any other run or value fails.
#[test]
fn cold_night_on_deep_snow() {
    let (mut missed, mut undecided) = (Vec::new(), Vec::new());
    for t in AIRS {
        for u in WINDS {
            let go = |line, dt| ten_days(&mut night(line, t, u, dt, ""), &format!("{t} K {u} m/s"));
            let (on, off) = (go(SMOOTH, "15min"), go("", "15min"));
            let (on2, off2) = (go(SMOOTH, "450s"), go("", "450s"));
            let half = ((on2.skin - on.skin).abs(), (off2.skin - off.skin).abs());
            eprintln!(
                "C {t} K, {u:4.1} m/s: skin {:.2} (100 mm {:.2}), air {:.2} ({:.2}) K; below floor \
                 {:+.3} ({:+.3}) K; flutter {:.4} ({:.4}) K; half step {:.3} ({:.3}) K; drawn \
                 {:.2} ({:.2}) W/m2",
                on.skin, off.skin, on.air, off.air, on.below, off.below, on.flutter, off.flutter,
                half.0, half.1, on.drawn, off.drawn
            );
            eprintln!(
                "F {t} K, {u:4.1} m/s: below the rule's floor {:+.3} ({:+.3}) K, last 5 days {:+.3} \
                 ({:+.3}); below the floor with evaporation and air {:+.4} ({:+.4}) K",
                on.below, off.below, on.below_late, off.below_late, on.below_all, off.below_all
            );
            for (test, bad) in [
                ("C2", on.flutter > 0.1 && on.flutter > off.flutter),
                ("C3", half.0 > 0.5),
                ("C4, skin", on.skin > off.skin + 0.1),
            ] {
                if bad {
                    missed.push(format!("{test} at {t} K, {u} m/s"));
                }
            }
            if on.drawn > off.drawn {
                // to a thousandth
                let more = on.drawn - off.drawn;
                eprintln!("C4 UNDECIDED at {t} K, {u} m/s: {more:.5} W/m2 more drawn");
                undecided.push((t, u, (1000.0 * more).round()));
            }
        }
    }
    assert!(missed.is_empty(), "missed: {missed:?}");
    assert_eq!(
        undecided,
        [(220.0, 1.0, 10.0), (250.0, 1.0, 39.0)],
        "C4, heat drawn: (K, m/s, mW/m2) are not those on record"
    );
}

/// C5: the cold night at 0.1 and 10 bar and at g = 3.7 and 24 m s⁻²: finite, closed.
#[test]
fn cold_night_on_other_planets() {
    for planet in ["p=1.0e4", "p=1.0e6", "g=3.7", "g=24.0"] {
        for t in AIRS {
            for u in WINDS {
                let name = format!("{planet} {t} K {u} m/s");
                let r = ten_days(&mut night(SMOOTH, t, u, "15min", planet), &name);
                eprintln!(
                    "C5 {name}: skin {:.1} K, below floor {:+.2} K",
                    r.skin, r.below
                );
            }
        }
    }
}

/// A4, printed only: skin and lowest air against the wind, 1 to 14 m/s in steps of 0.5
/// (read by tools/snow_cold_night.py --column).
#[test]
#[ignore = "prints a table; no verdict"]
fn wind_at_which_the_snow_comes_loose() {
    for t in AIRS {
        for (z0, line) in [(100, ""), (1, SMOOTH)] {
            for i in 2..=28 {
                let u = 0.5 * f64::from(i);
                let mut s = night(line, t, u, "15min", "");
                let r = ten_days(&mut s, "A4");
                let last = s.step();
                let d = |n: &str| last.diag[s.diag_index(n).unwrap()];
                eprintln!(
                    "A4 {t} {z0} {u} {:.3} {:.3} {:.2} {:.2}",
                    r.skin,
                    r.air,
                    r.drawn,
                    d("rlds")
                );
            }
        }
    }
}

/// Refused at load: an unknown word, a snow or land length of zero, trees without the option,
/// a map beside the vegetation, a map in the column.
#[test]
fn contradictions_are_refused() {
    use crate::primitive::setup::snow_roughness;
    assert!(build(&with(SNOW, SMOOTH)).is_ok());
    for bad in [
        with(SNOW, "snow_roughness = \"rough\""),
        with(SNOW, "snow_roughness = 1"),
        with(SNOW, &format!("{SMOOTH}\nz0_ice = 0.0")),
        with(SNOW, &format!("{SMOOTH}\nz0_land = 0.0")),
    ] {
        assert!(build(&bad).is_err(), "accepted:\n{bad}");
    }
    let refused = |text: &str, why: &str| {
        let cfg = Config::parse(text).unwrap();
        let mut sc = ScmSettings::parse(cfg.scm.as_ref().unwrap())
            .unwrap()
            .surface;
        sc.land_forest = Some("trees.npy".into());
        let e = snow_roughness(&cfg, &sc, None).unwrap_err();
        assert!(e.contains(why), "{e}");
    };
    refused(SNOW, "only used by");
    refused(&with(&format!("{SNOW}{VEGETATION}"), SMOOTH), "one of them");
    refused(&with(SNOW, SMOOTH), "3-D");
}
