//! `[boundary_layer] ri_crit_depth` (experimental, question 323): the column tests before any 3-D
//! run. Off is today's scheme bit for bit; on, energy, water and momentum close over stable and
//! unstable ground; bad values are refused.

use super::*;

const LAND: &str = include_str!("../../../../cases/scm/dry_land_diurnal.toml");
const OCEAN: &str = include_str!("../../../../cases/scm/ocean_diurnal.toml");
const ICE: &str = include_str!("../../../../cases/scm/sea_ice.toml");
const KEY: &str = "ri_crit_depth = 0.25";

fn with(text: &str, line: &str) -> String {
    assert!(text.contains("[boundary_layer]\n"));
    text.replace("[boundary_layer]\n", &format!("[boundary_layer]\n{line}\n"))
}

fn build(text: &str) -> Result<Scm, String> {
    Scm::from_config(&Config::parse(text).map_err(|e| e.to_string())?)
}

/// Sea warmer and colder than the air, partly open ice, moist land, half land beside half sea.
fn columns(line: &str) -> Vec<(&'static str, Scm)> {
    let sea = |t: &str| {
        let text = OCEAN.replace("t_initial = 300.0", &format!("t_initial = {t}"));
        assert!(text.contains(&format!("t_initial = {t}")));
        build(&with(&text, line)).unwrap()
    };
    let open_ice = ICE.replace("ice_thickness = 1.0", "ice_thickness = 0.3");
    let land = LAND.replace("beta = 0.0", "beta = 0.5").replace(
        "[convection]\nscheme = \"dry\"",
        "[convection]\nscheme = \"sbm\"\n\n[moisture]\ncondensable = \"water\"",
    );
    let mut coast = sea("300.0");
    coast.surface.set_land(&[0.5], 0.0);
    coast.surface.bucket[0] = 80.0;
    vec![
        ("unstable sea", sea("303.0")),
        ("stable sea", sea("290.0")),
        ("ice", build(&with(&open_ice, line)).unwrap()),
        ("land", build(&with(&land, line)).unwrap()),
        ("coast", coast),
    ]
}

fn bits(s: &Scm, r: &ScmRecord) -> Vec<u64> {
    [&s.state.t, &s.state.q, &s.state.u, &s.state.v, &r.diag]
        .iter()
        .flat_map(|v| v.iter().map(|x| x.to_bits()))
        .collect()
}

fn run(s: &mut Scm, steps: usize) -> ScmRecord {
    let mut r = ScmRecord::default();
    for _ in 0..steps {
        r = s.step();
    }
    r
}

/// Ten days: absent, 1, and the scheme's own `ri_crit` named twice agree bit for bit; 0.25 does not.
/// Against `ri_crit = 0.25` (depth and brake) the key (depth only) differs over the cold sea and is the
/// same, bit for bit, over the warm one, where the brake never acts.
#[test]
fn off_is_bitwise_the_single_value() {
    let both = "ri_crit = 0.25";
    for (a_line, b_line, same) in [
        ("", "ri_crit_depth = 1.0", [true; 5]),
        (both, "ri_crit = 0.25\nri_crit_depth = 0.25", [true; 5]),
        ("", KEY, [false; 5]),
        (both, KEY, [true, false, false, false, false]),
    ] {
        for (((name, mut a), (_, mut b)), same) in
            columns(a_line).into_iter().zip(columns(b_line)).zip(same)
        {
            let (ra, rb) = (run(&mut a, 480), run(&mut b, 480));
            let equal = bits(&a, &ra) == bits(&b, &rb);
            assert_eq!(equal, same, "{name}: {a_line:?} against {b_line:?}");
        }
    }
}

/// Two days with the key: every scheme and the chain close energy and water (SPEC.md §9.5.1), with
/// and without the heat of friction (without it the wind energy lost is added by hand); the boundary
/// layer alone changes the column's momentum by the surface stress.
#[test]
fn conserves_energy_water_and_momentum() {
    for line in [
        KEY.to_string(),
        format!("{KEY}\nfrictional_heating = false"),
    ] {
        let heats = !line.contains("false");
        for (name, mut s) in columns(&line) {
            s.planet.rotation_rate = 0.0; // the column's turning of the wind is not under test
            let bl = s
                .schemes
                .iter()
                .position(|x| x.name() == "kprofile_boundary_layer")
                .unwrap();
            let [tu, tv] = ["tauu", "tauv"].map(|n| s.diag_index(n).unwrap());
            let (g, dt) = (s.planet.gravity, s.settings.dt);
            for step in 0..96 {
                for i in 0..=s.schemes.len() {
                    let (u0, v0) = (s.state.u.clone(), s.state.v.clone());
                    let r = if i < s.schemes.len() {
                        s.step_with(&[i])
                    } else {
                        s.step()
                    };
                    let sum = |f: &dyn Fn(usize) -> f64| {
                        (0..s.state.nlev).map(|k| f(k) * s.dp[k]).sum::<f64>() / g / dt
                    };
                    let lost = if heats || (i != bl && i < s.schemes.len()) {
                        0.0
                    } else {
                        let e = |u: f64, v: f64| 0.5 * (u * u + v * v);
                        sum(&|k| e(u0[k], v0[k]) - e(s.state.u[k], s.state.v[k]))
                    };
                    assert!(
                        (r.energy_residual + lost).abs() < 1e-6 && r.water_residual.abs() < 1e-9,
                        "{name} {line:?} step {step} scheme {i}: {:.2e} W/m2, {:.2e} kg/m2/s",
                        r.energy_residual + lost,
                        r.water_residual
                    );
                    if i == bl {
                        let (x, y) = (
                            sum(&|k| s.state.u[k] - u0[k]) + r.diag[tu],
                            sum(&|k| s.state.v[k] - v0[k]) + r.diag[tv],
                        );
                        assert!(
                            x.abs() < 1e-10 && y.abs() < 1e-10,
                            "{name}: {x:.2e} {y:.2e} Pa"
                        );
                    }
                }
            }
        }
    }
}

/// The key makes the layer shallower over stable and unstable ground and leaves the surface exchange
/// of the first step as it was.
#[test]
fn acts_on_the_depth_only() {
    for ((name, mut a), (_, mut b)) in columns("").into_iter().zip(columns(KEY)).take(2) {
        let i = a
            .schemes
            .iter()
            .position(|x| x.name() == "kprofile_boundary_layer")
            .unwrap();
        let (ra, rb) = (a.step_with(&[i]), b.step_with(&[i]));
        let d = |s: &Scm, r: &ScmRecord, n: &str| r.diag[s.diag_index(n).unwrap()];
        assert!(d(&b, &rb, "pblh") < d(&a, &ra, "pblh"), "{name}");
        assert_eq!(d(&a, &ra, "shf") < 0.0, name == "stable sea", "{name}");
    }
}

/// Absent, 1 and 0.25 load; the start says something only where the two values differ; numbers that
/// are not above 0 and other types are refused.
#[test]
fn loads_warns_and_refuses() {
    let note = |line: &str| {
        let cfg = Config::parse(&with(OCEAN, line)).unwrap();
        crate::physics::experimental_notes(cfg.physics.as_ref().unwrap())
    };
    assert!(note("").is_empty() && note("ri_crit_depth = 1.0").is_empty());
    assert!(note("ri_crit = 0.25").is_empty());
    assert!(note("ri_crit = 0.25\nri_crit_depth = 1").len() == 1);
    let n = note(KEY);
    assert!(
        n.len() == 1 && n[0].contains("not accepted") && n[0].contains("0.25"),
        "{n:?}"
    );
    for bad in [
        "0", "0.0", "-0.25", "nan", "inf", "\"0.25\"", "[0.25]", "true",
    ] {
        let text = with(OCEAN, &format!("ri_crit_depth = {bad}"));
        assert!(build(&text).is_err(), "accepted {bad}");
    }
}
