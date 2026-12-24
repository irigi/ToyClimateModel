//! `[boundary_layer] ocean_scalar_roughness`: the column tests of the pass rule of
//! docs/plans/sea-heat-roughness.md (section 4: B1, B3, B4, B5, C4), fixed before the code, and
//! the refused combinations.

use super::*;

const LAND: &str = include_str!("../../../../cases/scm/dry_land_diurnal.toml");
const OCEAN: &str = include_str!("../../../../cases/scm/ocean_diurnal.toml");
const ICE: &str = include_str!("../../../../cases/scm/sea_ice.toml");
const SMOOTH: &str = "ocean_scalar_roughness = \"smooth\"";

fn with(text: &str, line: &str) -> String {
    assert!(text.contains("[boundary_layer]\n"));
    text.replace("[boundary_layer]\n", &format!("[boundary_layer]\n{line}\n"))
}

fn build(text: &str) -> Result<Scm, String> {
    Scm::from_config(&Config::parse(text).map_err(|e| e.to_string())?)
}

fn at_pressure(text: &str, pa: &str) -> String {
    let t = text.replace(
        "surface_pressure = 100000.0",
        &format!("surface_pressure = {pa}"),
    );
    assert!(t.contains(&format!("surface_pressure = {pa}")));
    t
}

/// Open sea, partly open ice, moist land, and half land beside half sea, with `line` in the
/// boundary-layer block.
fn columns(line: &str) -> Vec<(&'static str, Scm)> {
    let open_ice = ICE.replace("ice_thickness = 1.0", "ice_thickness = 0.3");
    let land = LAND.replace("beta = 0.0", "beta = 0.5").replace(
        "[convection]\nscheme = \"dry\"",
        "[convection]\nscheme = \"sbm\"\n\n[moisture]\ncondensable = \"water\"",
    );
    let mut coast = build(&with(OCEAN, line)).unwrap();
    coast.surface.set_land(&[0.5], 0.0);
    coast.surface.bucket[0] = 80.0;
    vec![
        ("sea", build(&with(OCEAN, line)).unwrap()),
        ("ice", build(&with(&open_ice, line)).unwrap()),
        ("land", build(&with(&land, line)).unwrap()),
        ("coast", coast),
    ]
}

fn bits(s: &Scm, r: &ScmRecord) -> Vec<u64> {
    [
        &s.state.t,
        &s.state.q,
        &s.state.u,
        &s.state.v,
        &r.diag,
        &s.surface.t_ml,
        &s.surface.ice_h,
    ]
    .iter()
    .flat_map(|v| v.iter().map(|x| x.to_bits()))
    .collect()
}

fn run(s: &mut Scm, days: usize) -> ScmRecord {
    let n = (days as f64 * 86400.0 / s.settings.dt).round() as usize;
    let mut r = ScmRecord::default();
    for _ in 0..n {
        r = s.step();
    }
    r
}

/// B1: 30 days over sea, ice, land and a mixed cell: the key absent and `"momentum"` agree bit
/// for bit. The printed sums of the bits are compared by hand with the code before the key
/// (docs/progress.md).
#[test]
fn off_is_bitwise_the_absent_key() {
    let named = columns("ocean_scalar_roughness = \"momentum\"");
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

/// B3, B5: one step from the same state: stress, u* and boundary-layer height bitwise as
/// without the option, and so are ice and land tiles, alone and beside water; only the water
/// tile's fluxes change.
#[test]
fn one_step_leaves_momentum_and_other_tiles() {
    let mut water = 0;
    for ((name, mut a), (_, mut b)) in columns("").into_iter().zip(columns(SMOOTH)) {
        for s in [&mut a, &mut b] {
            s.surface.ustar[0] = 0.3;
        }
        let (ra, rb) = (a.step(), b.step());
        for d in ["tauu", "tauv", "ustar", "pblh"] {
            let i = a.diag_index(d).unwrap();
            assert_eq!(ra.diag[i].to_bits(), rb.diag[i].to_bits(), "{name} {d}");
        }
        for (x, y) in a.sfc.tiles.iter().zip(&b.sfc.tiles) {
            assert_eq!(x.kind, y.kind);
            let same =
                x.ts_new.to_bits() == y.ts_new.to_bits() && x.evap.to_bits() == y.evap.to_bits();
            assert_eq!(
                same,
                x.kind != crate::surface::TileKind::Ocean,
                "{name} {:?}",
                x.kind
            );
            water += usize::from(!same);
        }
        assert_eq!(
            a.sfc.tiles.len(),
            if name == "ice" || name == "coast" {
                2
            } else {
                1
            },
            "{name}"
        );
    }
    assert_eq!(water, 3, "sea, ice and coast hold open water");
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
                e < 1e-6 && w < 1e-9,
                "{name} step {step} scheme {i}: {e:.2e} W/m2, {w:.2e} kg/m2/s"
            );
            assert!(
                r.ts.is_finite() && s.state.t.iter().all(|t| t.is_finite()),
                "{name} step {step}"
            );
            most = [most[0].max(e), most[1].max(w)];
        }
    }
    most
}

/// B4: every scheme and the chain close energy and water with the option, two days, four
/// surfaces at 1 bar, open sea at 0.1 and 10 bar.
#[test]
fn conserves_energy_and_water() {
    let mut all = columns(SMOOTH);
    for (name, pa) in [("sea 0.1 bar", "1.0e4"), ("sea 10 bar", "1.0e6")] {
        all.push((name, build(&at_pressure(&with(OCEAN, SMOOTH), pa)).unwrap()));
    }
    for (name, mut s) in all {
        let r = conserves(name, &mut s, 96, true);
        eprintln!("B4 {name}: {:.1e} W/m2, {:.1e} kg/m2/s", r[0], r[1]);
    }
}

/// C4: 30 days over the sea at 0.1, 1 and 10 bar, calm and with 30 m/s held: no stop, all
/// finite, closure as in B4.
#[test]
fn thirty_days_calm_and_storm_at_three_pressures() {
    for pa in ["1.0e4", "1.0e5", "1.0e6"] {
        for (wind, mode) in [("0.0", "geostrophic"), ("30.0", "fixed")] {
            let text = at_pressure(&with(OCEAN, SMOOTH), pa)
                .replace("wind = [5.0, 0.0]", &format!("wind = [{wind}, 0.0]"))
                .replace(
                    "wind_mode = \"geostrophic\"",
                    &format!("wind_mode = \"{mode}\""),
                );
            let mut s = build(&text).unwrap();
            let name = format!("{pa} Pa, {wind} m/s");
            let r = conserves(&name, &mut s, 1440, false);
            let last = s.step();
            let d = |n: &str| last.diag[s.diag_index(n).unwrap()];
            eprintln!(
                "C4 {name}: {:.1e} W/m2, {:.1e} kg/m2/s; T_s {:.1} K, H {:.1}, LE {:.1} W/m2",
                r[0],
                r[1],
                last.ts,
                d("shf"),
                d("lhf")
            );
        }
    }
}

/// Refused at load: an unknown word, fixed lengths beside the option, no gustiness, and a
/// planet whose air is so thin that a length would reach 2 m.
#[test]
fn contradictions_are_refused() {
    assert!(build(&with(OCEAN, SMOOTH)).is_ok());
    for bad in [
        with(OCEAN, "ocean_scalar_roughness = \"rough\""),
        with(OCEAN, "ocean_scalar_roughness = 1"),
        with(OCEAN, &format!("{SMOOTH}\nz0_ocean = [5e-3, 1e-5]")),
        with(OCEAN, &format!("{SMOOTH}\ngustiness = 0.0")),
        at_pressure(&with(OCEAN, SMOOTH), "10.0"),
    ] {
        assert!(build(&bad).is_err(), "accepted:\n{bad}");
    }
}
