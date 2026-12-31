//! PV item 1 on the single column (SPEC.md PV; docs/pv-vegetation-design.md §7) and the
//! `mode = "off"` check of item 2 on the column.
//!
//! Pass rules, written before the first run:
//!
//! - `conservation_with_vegetation_changing`: a moist land column (the P1 `moist_land` case) and
//!   the snowmelt column, each with `[vegetation] mode = "prognostic"`; before every step the
//!   fractions are set to a new point of a sequence that sweeps 0 ≤ f ≤ v ≤ 1 (pure states
//!   included) and changes every step; 96 rounds of every scheme alone and the full chain, as P1
//!   criterion 1. Every step: |energy residual| < 1e-6 W m⁻², |water residual| < 1e-9 kg m⁻² s⁻¹
//!   (SPEC.md §9.5.1).
//! - `shrinking_bucket_water_leaves_as_runoff`: a forest column with a full bucket (250 kg m⁻²)
//!   turns bare (capacity 100) between two steps. The step after the change: energy and water
//!   residuals within the P1 tolerances, bucket ≤ 100 kg m⁻² afterwards, and runoff × Δt ≥
//!   W_before − 100 − 1 kg m⁻² (the excess leaves as runoff; 1 kg m⁻² covers one step's P − E).
//! - `synchronous_coupling_relaxes_with_tau`: a dry land column, synchronous coupling, test
//!   knobs τ_t = 20 d, τ_g = 5 d, the last orbit's climate injected (equilibrium f* ≈ 0.60,
//!   v* = 1), start f = 0.05, v = 0.2; over 10 days of 30-min steps the fractions move at each of
//!   the 10 day boundaries and equal x* + (x₀ − x*) e^{−t/τ} (t = whole days elapsed) to 1e-12.
//! - `asynchronous_iteration_on_the_column` (several model years, about 2 s): the moist land
//!   column, `init = "diagnosed"`, `coupling = "asynchronous"`, `years = 1`: the iteration
//!   converges (change < 0.01) within 20 iterations.
//! - `frozen_column_keeps_zero_vegetation` (owner, question 36 (d); written 2026-12-13 before its
//!   first run): the snowmelt column made cold (80°N, air and surface 250 K, 500 kg m⁻² of snow),
//!   `init = "diagnosed"`, synchronous, two orbits: snow on the land at the end of every step,
//!   the climatology's snow-free fraction exactly 0, and f = v = 0 at every step.
//! - `time_scale_in_seconds_for_any_orbit` (owner, question 36 (b); written 2026-12-13 before its
//!   first run): the synchronous test above on two columns whose orbits differ only by the star
//!   mass (1 and 4 M☉: the year halves, the instellation stays): the two years differ by more than
//!   1 %, and at each of the 10 day boundaries the fractions of the two columns are bitwise equal
//!   and equal the analytic curve with τ in seconds to 1e-12.
//! - `mode_off_is_unchanged`: the dry and the moist land columns with `[vegetation] mode =
//!   "off"` (with and without the other keys) build no vegetation and give records (T_s, every
//!   diagnostic, residuals) bitwise equal to the same case without the block over 48 steps.
//! - `single_scheme_steps_feed_no_zero_tas` (review of PRs #29–#33, 2026-12-15; written before
//!   its first run): the moist land column with synchronous vegetation; 4 steps of each scheme
//!   alone (`step_with`); the accumulated mean temperature is above 150 K for every scheme (a
//!   scheme that does not write `tas` left its slot at 0 K, and that went into the climatology).
//! - `three_d_builds_prognostic` (replaces `three_d_refuses_prognostic` of PV item 1, which
//!   asked that the 3-D model refuse `mode = "prognostic"` until PV item 3 built the coupling;
//!   built 2026-12-18, `primitive/vegetation.rs`): the T21 test world with the synchronous
//!   vegetation block builds, with a vegetation controller and the surface's fractions.

use super::*;
use crate::surface::vegetation::{AnnualClimate, DAY, YEAR};

const DRY_LAND: &str = include_str!("../../../../cases/scm/dry_land_diurnal.toml");
const SNOW: &str = include_str!("../../../../cases/scm/snow_melt.toml");
/// SPEC.md §9.5.1 tolerances.
const ENERGY_TOL: f64 = 1e-6; // W m⁻²
const WATER_TOL: f64 = 1e-9; // kg m⁻² s⁻¹

fn scm(text: &str) -> Scm {
    Scm::from_config(&Config::parse(text).unwrap()).unwrap()
}

/// The P1 `moist_land` column (scm/tests.rs) with `extra` appended to its config.
fn moist_land_with(extra: &str) -> Scm {
    let text = DRY_LAND.replace("beta = 0.0", "beta = 0.5").replace(
        "[convection]\nscheme = \"dry\"",
        "[convection]\nscheme = \"sbm\"\n\n[moisture]\ncondensable = \"water\"",
    );
    let mut s = scm(&format!("{text}{extra}"));
    for k in 0..s.state.nlev {
        let c = s.cond.clone().unwrap();
        s.state.q[k] = 0.95 * c.qsat(&s.planet, s.state.t[k], s.p[k]);
    }
    s
}

fn check(r: &ScmRecord, what: &str) {
    assert!(
        r.energy_residual.abs() < ENERGY_TOL,
        "{what}: energy residual {:.3e} W/m²",
        r.energy_residual
    );
    assert!(
        r.water_residual.abs() < WATER_TOL,
        "{what}: water residual {:.3e} kg/m²/s",
        r.water_residual
    );
}

const VEG_SYNC: &str = "\n[vegetation]\nmode = \"prognostic\"\ninit = \"forest\"\n\
                        coupling = \"synchronous\"\n";

/// A sequence of states sweeping 0 ≤ f ≤ v ≤ 1, a new state every call.
fn sweep(k: usize) -> (f64, f64) {
    let t = k as f64;
    let v = 0.5 + 0.5 * (2.0 * std::f64::consts::PI * t / 37.0).cos();
    let r = 0.5 + 0.5 * (2.0 * std::f64::consts::PI * t / 23.0).sin();
    (v * r, v)
}

fn set_fractions(s: &mut Scm, k: usize) {
    let (f, v) = sweep(k);
    s.surface.vegetation.as_mut().unwrap().set(0, f, v);
}

#[test]
fn conservation_with_vegetation_changing() {
    for (name, mut s) in [
        ("moist_land", moist_land_with(VEG_SYNC)),
        ("snow_melt", scm(&format!("{SNOW}{VEG_SYNC}"))),
    ] {
        assert!(s.surface.vegetation.is_some());
        let (mut emax, mut wmax, mut k) = (0.0f64, 0.0f64, 0);
        let mut runoff = 0.0;
        for step in 0..96 {
            for i in 0..=s.schemes.len() {
                set_fractions(&mut s, k);
                k += 1;
                let (r, what) = if i < s.schemes.len() {
                    (s.step_with(&[i]), s.schemes[i].name())
                } else {
                    (s.step(), "chain")
                };
                check(&r, &format!("{name} step {step} {what}"));
                emax = emax.max(r.energy_residual.abs());
                wmax = wmax.max(r.water_residual.abs());
                runoff += s.surface.fluxes.runoff[0] * s.settings.dt;
            }
        }
        eprintln!(
            "{name} with vegetation changing every step ({k} states): max |energy residual| \
             {emax:.2e} W/m², max |water residual| {wmax:.2e} kg/m²/s, runoff {runoff:.3} kg/m²"
        );
    }
}

#[test]
fn shrinking_bucket_water_leaves_as_runoff() {
    let mut s = moist_land_with(VEG_SYNC);
    s.surface.bucket[0] = 250.0;
    let r = s.step();
    check(&r, "forest step");
    let w_before = s.surface.bucket[0];
    s.surface.vegetation.as_mut().unwrap().set(0, 0.0, 0.0);
    let r = s.step();
    check(&r, "step after the change to bare");
    let off = s.surface.fluxes.runoff[0] * s.settings.dt;
    eprintln!(
        "shrinking bucket: W before {w_before:.3}, after {:.3} kg/m², runoff {off:.3} kg/m², \
         residuals {:.2e} W/m², {:.2e} kg/m²/s",
        s.surface.bucket[0], r.energy_residual, r.water_residual
    );
    assert!(s.surface.bucket[0] <= 100.0);
    assert!(off >= w_before - 100.0 - 1.0);
}

#[test]
fn synchronous_coupling_relaxes_with_tau() {
    let mut s = scm(&format!("{DRY_LAND}{VEG_SYNC}"));
    let clim = AnnualClimate {
        t_mean: 273.15 + 10.0,
        gdd0: 3500.0,
        precip: 600.0 / YEAR,
        snow_free: 1.0,
    };
    let (f0, v0) = (0.05, 0.2);
    let target = {
        let veg = s.surface.vegetation.as_mut().unwrap();
        veg.params.tau_tree = 20.0 * DAY;
        veg.params.tau_grass = 5.0 * DAY;
        veg.set(0, f0, v0);
        veg.params.equilibrium(&clim)
    };
    s.vegetation.as_mut().unwrap().last = Some(clim);
    let per_day = (DAY / s.settings.dt).round() as usize;
    let (mut err, mut moves) = (0.0f64, 0);
    let mut prev = (f0, v0);
    for day in 1..=10 {
        for _ in 0..per_day {
            s.step();
        }
        let veg = s.surface.vegetation.as_ref().unwrap();
        let now = (veg.tree[0], veg.vegetated[0]);
        if now != prev {
            moves += 1;
        }
        prev = now;
        let t = day as f64 * DAY;
        let fa = target.0 + (f0 - target.0) * (-t / (20.0 * DAY)).exp();
        let va = target.1 + (v0 - target.1) * (-t / (5.0 * DAY)).exp();
        err = err.max((now.0 - fa).abs()).max((now.1 - va).abs());
    }
    eprintln!(
        "synchronous: target f* {:.4}, v* {:.4}; after 10 days f {:.6}, v {:.6}; max error vs \
         analytic {err:.2e}; {moves} day steps",
        target.0, target.1, prev.0, prev.1
    );
    assert!(err < 1e-12 && moves == 10);
}

#[test]
fn asynchronous_iteration_on_the_column() {
    let mut s = moist_land_with(
        "\n[vegetation]\nmode = \"prognostic\"\ninit = \"diagnosed\"\n\
         coupling = \"asynchronous\"\nyears = 1\n",
    );
    let rep = s.iterate_vegetation().unwrap();
    let veg = s.surface.vegetation.as_ref().unwrap();
    let c = s.vegetation.as_ref().unwrap().last.unwrap();
    eprintln!(
        "async on the column: changes {:?}, converged {}; f {:.4}, v {:.4}; climate T {:.2} K, \
         GDD0 {:.0} K d, P {:.1} mm/yr; {:.1} model years",
        rep.changes,
        rep.converged,
        veg.tree[0],
        veg.vegetated[0],
        c.t_mean,
        c.gdd0,
        c.precip_mm_per_year(),
        s.time / YEAR
    );
    assert!(rep.converged && *rep.changes.last().unwrap() < 0.01);
}

#[test]
fn mode_off_is_unchanged() {
    let off = [
        "\n[vegetation]\nmode = \"off\"\n",
        "\n[vegetation]\nmode = \"off\"\ninit = \"forest\"\ncoupling = \"synchronous\"\n",
    ];
    for name in ["dry_land", "moist_land"] {
        for o in off {
            let mut a = base_clone(name);
            let mut b = if name == "dry_land" {
                scm(&format!("{DRY_LAND}{o}"))
            } else {
                moist_land_with(o)
            };
            assert!(b.surface.vegetation.is_none() && b.vegetation.is_none());
            for step in 0..48 {
                let (ra, rb) = (a.step(), b.step());
                assert!(
                    ra.ts.to_bits() == rb.ts.to_bits()
                        && ra.energy_residual.to_bits() == rb.energy_residual.to_bits()
                        && ra.water_residual.to_bits() == rb.water_residual.to_bits()
                        && ra
                            .diag
                            .iter()
                            .zip(&rb.diag)
                            .all(|(x, y)| x.to_bits() == y.to_bits()),
                    "{name} differs at step {step} with {o:?}"
                );
            }
        }
        eprintln!("mode off: {name} bitwise equal over 48 steps (2 variants)");
    }
}

#[test]
fn fixed_cover_is_held_on_the_column() {
    let block = |c: &str| {
        format!("\n[vegetation]\nmode = \"prognostic\"\ninit = \"forest\"\ncoupling = \"{c}\"\n")
    };
    let clim = AnnualClimate {
        t_mean: 283.15,
        gdd0: 3500.0,
        precip: 100.0 / YEAR,
        snow_free: 1.0,
    };
    let end = |c: &str| {
        let mut s = moist_land_with(&block(c));
        s.vegetation.as_mut().unwrap().last = Some(clim);
        for _ in 0..(3.0 * DAY / s.settings.dt).ceil() as usize {
            s.step();
        }
        let v = s.surface.vegetation.as_ref().unwrap();
        (v.tree[0], v.vegetated[0])
    };
    assert_eq!(end("fixed"), (1.0, 1.0));
    assert!(end("synchronous") != (1.0, 1.0));
    let err = moist_land_with(&block("fixed"))
        .iterate_vegetation()
        .unwrap_err();
    assert!(err.contains("asynchronous"), "{err}");
}

fn base_clone(name: &str) -> Scm {
    if name == "dry_land" {
        scm(DRY_LAND)
    } else {
        moist_land_with("")
    }
}

#[test]
fn three_d_builds_prognostic() {
    let text = format!(
        "{}{VEG_SYNC}",
        include_str!("../../../../cases/worlds/testworld_t21.toml")
    )
    .replace(
        "geography = \"worlds/testworld.npy\"",
        concat!(
            "geography = \"",
            env!("CARGO_MANIFEST_DIR"),
            "/../../worlds/testworld.npy\""
        ),
    );
    let cfg = Config::parse(&text).unwrap();
    let m = crate::primitive::setup::from_config(&cfg).unwrap();
    assert!(m.vegetation.is_some());
    assert!(m.surface.as_ref().unwrap().vegetation.is_some());
}

#[test]
fn frozen_column_keeps_zero_vegetation() {
    let text = SNOW
        .replace("lat = 55.0", "lat = 80.0")
        .replace("t_air = 278.0", "t_air = 250.0")
        .replace("t_initial = 272.0", "t_initial = 250.0")
        .replace("snow = 40.0", "snow = 500.0");
    let mut s = scm(&format!(
        "{text}\n[vegetation]\nmode = \"prognostic\"\ninit = \"diagnosed\"\n\
         coupling = \"synchronous\"\n"
    ));
    let year = s.vegetation.as_ref().unwrap().acc.year;
    let steps = (2.0 * year / s.settings.dt).ceil() as usize;
    let (mut min_snow, mut vmax, mut climates) = (f64::INFINITY, 0.0f64, Vec::new());
    for _ in 0..steps {
        s.step();
        min_snow = min_snow.min(s.surface.snow[0]);
        let veg = s.surface.vegetation.as_ref().unwrap();
        vmax = vmax.max(veg.vegetated[0]).max(veg.tree[0]);
        let vc = s.vegetation.as_mut().unwrap();
        if vc.fresh {
            vc.fresh = false;
            climates.push(vc.last.unwrap());
        }
    }
    let pr = &s.surface.vegetation.as_ref().unwrap().params;
    for c in &climates {
        let free = AnnualClimate {
            snow_free: 1.0,
            ..*c
        };
        eprintln!(
            "frozen column: T {:.2} K, GDD0 {:.1}, P {:.1} mm/yr, snow-free {}; without the rule \
             the equilibrium would be {:?}",
            c.t_mean,
            c.gdd0,
            c.precip_mm_per_year(),
            c.snow_free,
            pr.equilibrium(&free)
        );
    }
    eprintln!("frozen column: {steps} steps, min snow {min_snow:.1} kg/m², max f, v {vmax}");
    assert!(min_snow > 0.0 && vmax == 0.0 && climates.len() == 2);
    assert!(climates.iter().all(|c| c.snow_free == 0.0));
}

#[test]
fn time_scale_in_seconds_for_any_orbit() {
    let clim = AnnualClimate {
        t_mean: 273.15 + 10.0,
        gdd0: 3500.0,
        precip: 600.0 / YEAR,
        snow_free: 1.0,
    };
    let (f0, v0) = (0.05, 0.2);
    let mut cols = Vec::new();
    for mass in ["1.0", "4.0"] {
        let text = DRY_LAND.replace("mass = 1.0", &format!("mass = {mass}"));
        let mut s = scm(&format!("{text}{VEG_SYNC}"));
        let veg = s.surface.vegetation.as_mut().unwrap();
        veg.params.tau_tree = 20.0 * DAY;
        veg.params.tau_grass = 5.0 * DAY;
        veg.set(0, f0, v0);
        s.vegetation.as_mut().unwrap().last = Some(clim);
        cols.push(s);
    }
    let years: Vec<f64> = cols
        .iter()
        .map(|s| s.vegetation.as_ref().unwrap().acc.year)
        .collect();
    let target = cols[0]
        .surface
        .vegetation
        .as_ref()
        .unwrap()
        .params
        .equilibrium(&clim);
    let per_day = (DAY / cols[0].settings.dt).round() as usize;
    let (mut err, mut same) = (0.0f64, true);
    for day in 1..=10 {
        let mut now = Vec::new();
        for s in cols.iter_mut() {
            for _ in 0..per_day {
                s.step();
            }
            let veg = s.surface.vegetation.as_ref().unwrap();
            now.push((veg.tree[0], veg.vegetated[0]));
        }
        same &=
            now[0].0.to_bits() == now[1].0.to_bits() && now[0].1.to_bits() == now[1].1.to_bits();
        let t = day as f64 * DAY;
        let fa = target.0 + (f0 - target.0) * (-t / (20.0 * DAY)).exp();
        let va = target.1 + (v0 - target.1) * (-t / (5.0 * DAY)).exp();
        err = err.max((now[0].0 - fa).abs()).max((now[0].1 - va).abs());
    }
    eprintln!(
        "time scale: years {:.3} and {:.3} days; fractions bitwise equal {same}; max error vs \
         analytic {err:.2e}",
        years[0] / DAY,
        years[1] / DAY
    );
    assert!((years[0] / years[1] - 1.0).abs() > 0.01);
    assert!(same && err < 1e-12);
}

#[test]
fn single_scheme_steps_feed_no_zero_tas() {
    let n = moist_land_with(VEG_SYNC).schemes.len();
    for i in 0..n {
        let mut s = moist_land_with(VEG_SYNC);
        for _ in 0..4 {
            s.step_with(&[i]);
        }
        let name = s.schemes[i].name();
        let c = s.vegetation.as_mut().unwrap().acc.finish()[0];
        eprintln!("{name} alone: climatology T {:.2} K", c.t_mean);
        assert!(c.t_mean > 150.0, "{name} alone: T {}", c.t_mean);
    }
}
