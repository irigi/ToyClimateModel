//! M4 tests.
use super::*;
use crate::config::Config;

/// The dry core as the M4 tests were accepted with (the numerics defaults of 2026-12-12 off).
/// With TOYCLIM_TEST_CONSERVE_ENERGY=1 in the environment the same tests run with the
/// energy-keeping smoothing (row B1 of docs/plans/energy-smoothing-repair.md).
pub(crate) fn pe(t: usize, lev: &str, dt: &str, case: &str, planet: &str) -> Primitive {
    let keep = std::env::var("TOYCLIM_TEST_CONSERVE_ENERGY").is_ok_and(|v| v == "1");
    let toml = format!(
        "model = \"primitive\"\ntruncation = {t}\n{lev}\ndt = \"{dt}\"\nlength = \"1day\"\n\
         output_every = \"{dt}\"\ninitial_condition = {case}\n[planet]\n{planet}\n\
         [diffusion]\ntemperature = \"sigma\"\nconserve_energy = {keep}\n\
         [dynamics]\nenergy_fixer = false\ntracer_transport = \"spectral\"\n"
    );
    let m = from_config(&Config::parse(&toml).unwrap()).unwrap();
    assert_eq!(m.settings.diffusion_t_energy, keep);
    m
}

pub(crate) fn run_days(m: &mut Primitive, days: f64) {
    let n = (days * 86400.0 / m.settings.dt).round() as u64;
    for _ in 0..n {
        m.step();
    }
}

/// M4 test 1: an isothermal resting atmosphere stays at rest.
#[test]
fn resting_atmosphere() {
    let mut m = pe(
        21,
        "levels = 10",
        "30min",
        "{ case = \"rest\", temperature = 250.0 }",
        "preset = \"earth\"",
    );
    run_days(&mut m, 10.0);
    let umax = m.conservation()[3];
    eprintln!("M4.1 rest T21L10 10 days: max|u| = {umax:.2e}");
    assert!(umax < 1e-10);
}

fn gravity_wave_run(mode: usize, degree: usize, dt_min: f64) -> (f64, f64, f64) {
    let case = format!(
        "{{ case = \"gravity_wave\", mode = {mode}, degree = {degree}, amplitude = 0.01 }}"
    );
    let mut m = pe(
        21,
        "levels = 10",
        &format!("{dt_min}min"),
        &case,
        "preset = \"earth\"\nrotation_rate = 0.0",
    );
    let (ev, vecs) = cases::vertical_modes(&m.planet, &m.levels);
    let k = (0..10)
        .max_by(|&a, &b| vecs[mode][a].abs().total_cmp(&vecs[mode][b].abs()))
        .unwrap();
    let idx = m.tr.layout.idx(degree, 0);
    let a = m.planet.radius;
    let omega = ((degree * (degree + 1)) as f64 / (a * a) * ev[mode]).sqrt();
    let dt = m.settings.dt;
    let omega_discrete = (omega * dt).atan() / dt;
    let nsteps = (30.0 * 86400.0 / dt) as usize;
    let mut series = Vec::with_capacity(nsteps + 1);
    series.push(m.curr.div[k][idx].re as f64);
    for _ in 0..nsteps {
        m.step();
        series.push(m.curr.div[k][idx].re as f64);
    }
    // zero crossings (linear interpolation)
    let mut cross = Vec::new();
    for i in 1..series.len() {
        let (y0, y1) = (series[i - 1], series[i]);
        if y0 != 0.0 && y0.signum() != y1.signum() {
            cross.push((i as f64 - 1.0 + y0 / (y0 - y1)) * dt);
        }
    }
    let measured =
        std::f64::consts::PI * (cross.len() - 1) as f64 / (cross.last().unwrap() - cross[0]);
    // growth: max amplitude in the last 5 days vs the first 5 days
    let w = (5.0 * 86400.0 / dt) as usize;
    let amp = |s: &[f64]| s.iter().fold(0.0f64, |x, v| x.max(v.abs()));
    let growth = amp(&series[series.len() - w..]) / amp(&series[..w]);
    eprintln!(
        "M4.2 mode {mode} l={degree} dt={dt_min}min: omega {measured:.6e} vs normal mode {omega:.6e} \
         (time-discrete {omega_discrete:.6e}); rel err {:.2e} (vs continuous {:.2e}); growth {growth:.4}",
        measured / omega_discrete - 1.0,
        measured / omega - 1.0
    );
    (
        measured / omega_discrete - 1.0,
        measured / omega - 1.0,
        growth,
    )
}

/// Quick version of M4 test 2 (external mode only).
#[test]
fn linear_gravity_wave_external() {
    let (e, _, growth) = gravity_wave_run(0, 3, 20.0);
    assert!(e.abs() < 0.01 && growth <= 1.0 + 1e-6);
}

/// M4 test 2: linear gravity waves on a non-rotating planet oscillate at the discrete
/// normal-mode frequencies and do not grow (30 days, four modes).
#[test]
#[ignore]
fn linear_gravity_waves() {
    for (mode, degree) in [(0, 3), (1, 5), (2, 8), (4, 10)] {
        let (e, _, growth) = gravity_wave_run(mode, degree, 10.0);
        assert!(e.abs() < 0.01, "mode {mode}: {e:e}");
        assert!(growth <= 1.0 + 1e-6, "mode {mode}: growth {growth}");
    }
}

fn jw_levels() -> String {
    let h = cases::jw::sigma_half_l26();
    format!("sigma_half = {h:?}")
}

const JW_PLANET: &str = "preset = \"earth\"\nradius = 6.371229e6\nrotation_rate = 7.29212e-5\n\
                         gas_constant = 287.0\ncp = 1004.5\ngravity = 9.80616";

/// Max change of the zonal-mean zonal wind \[m/s\].
fn zonal_mean_u_change(m: &Primitive, u0: &[Real]) -> f64 {
    let u1 = m.field("u").unwrap().data;
    let nlon = m.tr.nlon();
    u0.chunks(nlon)
        .zip(u1.chunks(nlon))
        .map(|(a, b)| {
            let za: f64 = a.iter().map(|&x| x as f64).sum::<f64>() / nlon as f64;
            let zb: f64 = b.iter().map(|&x| x as f64).sum::<f64>() / nlon as f64;
            (za - zb).abs()
        })
        .fold(0.0, f64::max)
}

/// JW06 steady state, quick: T21 L26, 2 days.
#[test]
fn jw_steady_state_short() {
    let mut m = pe(
        21,
        &jw_levels(),
        "30min",
        "{ case = \"jw06\", perturbed = false }",
        JW_PLANET,
    );
    let u0 = m.field("u").unwrap().data;
    run_days(&mut m, 2.0);
    let d = zonal_mean_u_change(&m, &u0);
    eprintln!("JW T21 steady 2 days: max |d zonal-mean u| = {d:.3e}");
    assert!(d < 0.5);
}

/// M4 test 4 (criterion part): JW06 unperturbed at T85 L26 keeps the zonal-mean u within
/// 0.5 m/s for 10 days.
#[test]
#[ignore]
fn jw_steady_state_t85() {
    let mut m = pe(
        85,
        &jw_levels(),
        "10min",
        "{ case = \"jw06\", perturbed = false }",
        JW_PLANET,
    );
    let u0 = m.field("u").unwrap().data;
    run_days(&mut m, 10.0);
    let d = zonal_mean_u_change(&m, &u0);
    eprintln!("JW T85 steady 10 days: max |d zonal-mean u| = {d:.3e}");
    assert!(d < 0.5);
}

/// M4 test 3: adiabatic conservation over 30 days (JW06 perturbed, T42 L26): mass drift
/// < 1e-10; energy and angular momentum drifts recorded.
#[test]
#[ignore]
fn conservation_30_days() {
    let mut m = pe(
        42,
        &jw_levels(),
        "20min",
        "{ case = \"jw06\", perturbed = true }",
        JW_PLANET,
    );
    let c0 = m.conservation();
    run_days(&mut m, 30.0);
    let c1 = m.conservation();
    let rel = |i: usize| (c1[i] - c0[i]) / c0[i];
    eprintln!(
        "M4.3 30 days T42L26: mass {:.2e}, energy {:.2e}, angular momentum {:.2e}",
        rel(0),
        rel(1),
        rel(2)
    );
    assert!(rel(0).abs() < 1e-10);
}

/// Restart of the PE model is bitwise.
#[test]
fn pe_restart_is_bitwise() {
    let mk = || {
        pe(
            21,
            &jw_levels(),
            "30min",
            "{ case = \"jw06\", perturbed = true }",
            JW_PLANET,
        )
    };
    let mut a = mk();
    for _ in 0..4 {
        a.step();
    }
    let (arr, sc) = a.restart_state();
    let mut b = mk();
    b.load_restart_state(&arr, &sc).unwrap();
    for _ in 0..4 {
        a.step();
        b.step();
    }
    let bits = |s: &PeState| -> Vec<u64> {
        s.tmp
            .as_slice()
            .iter()
            .chain(s.lnps.iter())
            .flat_map(|c| [c.re.to_bits() as u64, c.im.to_bits() as u64])
            .collect()
    };
    assert_eq!(bits(&a.curr), bits(&b.curr));
}

/// Thread count does not change results (bitwise).
#[test]
fn pe_thread_independent() {
    let run = |threads: usize| {
        let pool = rayon::ThreadPoolBuilder::new()
            .num_threads(threads)
            .build()
            .unwrap();
        pool.install(|| {
            let mut m = pe(
                21,
                "levels = 8",
                "30min",
                "{ case = \"rest\", temperature = 260.0, noise = 0.5 }",
                "preset = \"earth\"",
            );
            for _ in 0..6 {
                m.step();
            }
            m.curr
                .tmp
                .as_slice()
                .iter()
                .flat_map(|c| [c.re.to_bits() as u64, c.im.to_bits() as u64])
                .collect::<Vec<_>>()
        })
    };
    assert_eq!(run(1), run(3));
}

/// Question 7 cold start (2026-11-24): `[surface.sea_ice] initial_snow` puts snow on the
/// initial ice (kg m⁻² over the ice), the mixed layer starts at freezing and the ice surface at
/// min(`surface.ocean.initial`, T_f); `initial_snow` without initial ice is refused.
#[test]
fn cold_start_snow_on_ice() {
    let src = include_str!("../../../../cases/bench/p4_retest/bistab_cold.toml");
    let m = from_config(&Config::parse(src).unwrap()).unwrap();
    let s = m.surface.as_ref().unwrap();
    let tf = s.params.t_freeze_sea;
    for p in 0..s.len() {
        assert_eq!(s.sic(p), 1.0);
        assert_eq!(s.ice_snow[p], 100.0);
        assert_eq!(s.t_ml[p], tf);
        assert_eq!(s.ice_ts[p], 240.0);
    }
    let bad = src.replace("initial_thickness = 3.0\n", "");
    assert!(from_config(&Config::parse(&bad).unwrap()).is_err());
}

/// A resting atmosphere over a mountain (T21 L26, no physics), horizontally uniform on
/// pressure surfaces with the reference profile T_ref(p) and in hydrostatic balance with the
/// orography, after `days` with the T diffusion on σ surfaces or with the pressure-surface
/// correction (τ_h = `tau_h` hours; 0 = no diffusion): max |u| \[m/s\].
fn mountain_rest_umax(pressure: bool, energy: bool, tau_h: f64, days: f64) -> f64 {
    let mut m = mountain_rest(pressure, tau_h);
    m.settings.diffusion_t_energy = energy;
    run_days(&mut m, days);
    m.conservation()[3]
}

/// The model of `mountain_rest_umax` at its initial state.
fn mountain_rest(pressure: bool, tau_h: f64) -> Primitive {
    let planet = Planet::earth();
    let levels = SigmaLevels::from_half(vertical::L26_HALF.to_vec());
    let tr = Transform::new(21, planet.radius);
    let (nlat, nlon) = (tr.nlat(), tr.nlon());
    // Gaussian mountain, 2500 m, half-width 1500 km, at 30°N 90°E; truncated to T21
    let mut phis = tr.grid_zeros();
    let (lat0, lon0) = (30f64.to_radians(), 90f64.to_radians());
    for j in 0..nlat {
        for i in 0..nlon {
            let (la, lo) = (tr.grid.lat[j], tr.grid.lon[i]);
            let c = la.sin() * lat0.sin() + la.cos() * lat0.cos() * (lo - lon0).cos();
            let d = planet.radius * c.clamp(-1.0, 1.0).acos();
            phis[j * nlon + i] = (planet.gravity * 2500.0 * (-(d / 1.5e6).powi(2)).exp()) as Real;
        }
    }
    let phis = tr.synthesis(&tr.analysis(&phis));
    // hydrostatic surface pressure under T = T0 (p/p0)^a: Φ_s = R T0/a (1 − (p_s/p0)^a)
    let (t0, p0, a): (f64, f64, f64) = (288.15, 101_325.0, 0.190_263);
    let lnps_g: Vec<Real> = phis
        .iter()
        .map(|&f| {
            let x = 1.0 - a * f as f64 / (planet.gas_constant * t0);
            (p0.ln() + x.ln() / a) as Real
        })
        .collect();
    let mut s = PeState::zeros(levels.nlev, tr.layout.len());
    s.lnps = tr.analysis(&lnps_g);
    let ps: Vec<f64> = tr
        .synthesis(&s.lnps)
        .iter()
        .map(|x| (*x as f64).exp())
        .collect();
    for k in 0..levels.nlev {
        let g: Vec<Real> = ps
            .iter()
            .map(|&p| (reference_temperature(levels.full[k] * p) - planet.t_ref) as Real)
            .collect();
        s.tmp[k].copy_from_slice(&tr.analysis(&g));
    }
    let settings = PeSettings {
        dt: 1800.0,
        diffusion_order: 4,
        diffusion_tau: tau_h * 3600.0,
        diffusion_t_pressure: pressure,
        diffusion_t_energy: false,
        filter: RawFilter {
            nu: 0.1,
            alpha: 0.53,
        },
        mass_fixer: true,
        energy_fixer: false,
    };
    let init = PeInitial {
        state: s,
        phis_grid: phis,
    };
    Primitive::new(tr, planet, settings, levels, init, Vec::new())
}

/// The shared-transform path of `reference_temperature_spec` (separable profile below the
/// reference tropopause, constant above) equals the per-level analysis of
/// `reference_temperature(σ p_s) − T̄` to round-off, on every level of L26 over a mountain.
#[test]
fn reference_temperature_spec_matches_per_level_analysis() {
    let m = mountain_rest(true, 2.4);
    let fast = m.reference_temperature_spec(&m.curr.lnps);
    let ps: Vec<f64> =
        m.tr.synthesis(&m.curr.lnps)
            .iter()
            .map(|x| (*x as f64).exp())
            .collect();
    let mut worst = 0.0f64;
    for (k, f) in fast.iter().enumerate() {
        let g: Vec<Real> = ps
            .iter()
            .map(|&p| (reference_temperature(m.levels.full[k] * p) - m.planet.t_ref) as Real)
            .collect();
        let slow = m.tr.analysis(&g);
        for (a, b) in f.iter().zip(&slow) {
            worst = worst.max((a - b).norm() as f64);
        }
    }
    eprintln!("reference temperature: largest coefficient difference {worst:.2e} K");
    assert!(worst < 1e-9, "{worst}");
}

/// SPEC.md §9.8 "Temperature diffusion over mountains" (owner decision of 2026-12-03, step
/// 3c): with the pressure-surface correction a resting atmosphere over a mountain stays at
/// rest (winds from the σ-coordinate pressure-gradient error only); with T diffused on σ
/// surfaces the diffusion itself drives a circulation.
#[test]
fn mountain_rest_with_pressure_surface_diffusion() {
    let none = mountain_rest_umax(false, false, 0.0, 5.0);
    let sig = mountain_rest_umax(false, false, 2.4, 5.0);
    let prs = mountain_rest_umax(true, false, 2.4, 5.0);
    let kept = mountain_rest_umax(true, true, 2.4, 5.0);
    eprintln!(
        "resting atmosphere over a 2500 m mountain, T21 L26, 5 days: max|u| without diffusion \
         {none:.3} m/s, T on sigma {sig:.3} m/s, pressure-surface correction {prs:.3} m/s, \
         energy kept {kept:.3} m/s"
    );
    assert!(
        kept < 0.25 * sig && kept < 1.5 * none,
        "sigma {sig}, none {none}, energy kept {kept}"
    );
    assert!(prs < 0.25 * sig, "sigma {sig}, pressure {prs}");
    assert!(prs < 1.5 * none, "no diffusion {none}, pressure {prs}");
}

/// A state for the energy of the T smoothing (T21 L26): the mountain of `mountain_rest` with
/// the logarithm of its surface pressure's deviation times `relief`, surface pressure times
/// `p_factor`, and weather: warm air goes with high pressure (up to about 5 K and 2 %).
fn smoothing_state(planet: Planet, relief: Real, p_factor: f64, tau_h: f64, on: bool) -> Primitive {
    let mut m = mountain_rest(true, tau_h);
    m.settings.diffusion_t_energy = on;
    m.planet = planet;
    let lay = m.tr.layout.clone();
    let mut seed = 1u64;
    for i in 1..lay.len() {
        let mut rnd = || {
            seed = seed
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            (seed >> 40) as Real / (1u64 << 24) as Real - 0.5
        };
        let l = lay.l_of[i] as Real;
        let im = if i < lay.m_range(0).end { 0.0 } else { rnd() };
        let w = Complex::new(rnd(), im) * (4.0 / (4.0 + l));
        m.curr.lnps[i] = m.curr.lnps[i] * relief + w * 0.01;
        for k in 0..m.nlev() {
            m.curr.tmp[k][i] += w * 4.0 * (1.0 + k as Real / 26.0);
        }
    }
    m.curr.lnps[0].re += (p_factor.ln() * std::f64::consts::SQRT_2) as Real;
    m
}

/// Energy the T smoothing makes per level in one step of 2Δt \[W m⁻²\]: sum over the levels and
/// sum of the sizes.
fn smoothing_energy(m: &Primitive) -> (f64, f64) {
    let mut t = m.curr.tmp.clone();
    m.diffuse_temperature(&m.curr.lnps, &m.diff_leap, &mut t);
    let ps: Vec<Real> =
        m.tr.synthesis(&m.curr.lnps)
            .iter()
            .map(|x| x.exp())
            .collect();
    let area = m.tr.integrate(&vec![1.0; ps.len()]);
    let f = m.planet.cp / m.planet.gravity / (2.0 * m.settings.dt) / area;
    let mut sum = (0.0, 0.0);
    for k in 0..m.nlev() {
        let d: Vec<Complex> = t[k]
            .iter()
            .zip(&m.curr.tmp[k])
            .map(|(a, b)| a - b)
            .collect();
        let g: Vec<Real> =
            m.tr.synthesis(&d)
                .iter()
                .zip(&ps)
                .map(|(x, p)| x * p)
                .collect();
        let e = f * m.levels.dsigma[k] * m.tr.integrate(&g);
        sum = (sum.0 + e, sum.1 + e.abs());
    }
    sum
}

/// |⟨p_s dT⟩| / ⟨|p_s dT|⟩ of one smoothing step, worst level: today's form and the flux form,
/// the means taken as sums over the grid of `tr` (the state's own or a finer one), the product
/// not cut at the truncation.
fn flux_identity(tr: Transform) -> (f64, f64) {
    let mut m = smoothing_state(Planet::earth(), 1.0, 1.0, 2.4, false);
    let mut t = m.curr.tmp.clone();
    m.diffuse_temperature(&m.curr.lnps, &m.diff_leap, &mut t);
    m.tr = tr;
    let ps: Vec<Real> =
        m.tr.synthesis(&m.curr.lnps)
            .iter()
            .map(|x| x.exp())
            .collect();
    let grad = m.tr.grad(&m.curr.lnps);
    let mut worst = (0.0f64, 0.0f64);
    for k in 0..m.nlev() {
        let d: Vec<Complex> = t[k]
            .iter()
            .zip(&m.curr.tmp[k])
            .map(|(a, b)| a - b)
            .collect();
        let old = m.tr.synthesis(&d);
        let e = m.energy_term_grid(&grad, &d);
        let new: Vec<Real> = old.iter().zip(&e).map(|(a, b)| a + b).collect();
        let ratio = |x: &[Real]| {
            let g: Vec<Real> = x.iter().zip(&ps).map(|(x, p)| x * p).collect();
            let size: Vec<Real> = g.iter().map(|x| x.abs()).collect();
            (m.tr.integrate(&g) / m.tr.integrate(&size)).abs()
        };
        worst = (worst.0.max(ratio(&old)), worst.1.max(ratio(&new)));
    }
    worst
}

/// The identity ⟨p_s (dT + ∇ln p_s · ∇G)⟩ = 0, ∇²G = dT (docs/plans/energy-smoothing-repair.md).
/// On the model's grid it is only printed: that was row A0, missed on 2026-12-28 (2.3e-8 against
/// 1e-9), because p_s = exp(ln p_s) has finer waves than that grid can sum exactly. Row A0b, on a
/// grid twice as fine, has the limit.
#[test]
fn smoothing_flux_identity() {
    let own = Transform::new(21, Planet::earth().radius);
    let (nlat, nlon) = (own.nlat(), own.nlon());
    let fine = crate::grid::GaussianGrid::new(2 * nlat, 2 * nlon);
    let (old, new) = flux_identity(own);
    eprintln!("mean of p_s dT over the mean of its size, worst level, model's grid (A0, no limit here): today {old:.1e}, flux form {new:.1e}");
    let (old, new) = flux_identity(Transform::with_grid(21, fine, Planet::earth().radius));
    eprintln!("the same on a grid twice as fine (A0b): today {old:.1e}, flux form {new:.1e}");
    assert!(new <= 1e-9 && old > 1e-4, "{old} {new}");
}

/// With an even surface pressure the energy-keeping term is zero (row A3).
#[test]
fn smoothing_term_zero_for_even_pressure() {
    let mut m = smoothing_state(Planet::earth(), 1.0, 1.0, 2.4, false);
    for c in m.curr.lnps.iter_mut().skip(1) {
        *c = Complex::new(0.0, 0.0);
    }
    let mut a = m.curr.tmp.clone();
    m.diffuse_temperature(&m.curr.lnps, &m.diff_leap, &mut a);
    m.settings.diffusion_t_energy = true;
    let mut b = m.curr.tmp.clone();
    m.diffuse_temperature(&m.curr.lnps, &m.diff_leap, &mut b);
    let far = (0..m.nlev())
        .flat_map(|k| {
            let d: Vec<Complex> = a[k].iter().zip(&b[k]).map(|(x, y)| x - y).collect();
            m.tr.synthesis(&d)
        })
        .fold(0.0, |w: f64, x| w.max(x.abs() as f64));
    eprintln!("even surface pressure, flux form less today's form: largest cell {far:.1e} K");
    assert!(far <= 1e-10, "{far}");
}

/// Row A6: with the energy-keeping form a run continued from its restart state, and a run on
/// three threads, are bit for bit the run without a break on one thread; and the form does
/// change the run.
#[test]
fn smoothing_flux_restart_and_threads() {
    let start = |on: bool| {
        let mut m = smoothing_state(Planet::earth(), 1.0, 1.0, 2.4, on);
        m.prev = m.curr.clone();
        m
    };
    let bits = |m: &Primitive| -> Vec<u64> {
        let s = &m.curr;
        s.tmp
            .as_slice()
            .iter()
            .chain(s.vor.as_slice())
            .chain(s.div.as_slice())
            .chain(s.lnps.iter())
            .flat_map(|c| [c.re.to_bits() as u64, c.im.to_bits() as u64])
            .collect()
    };
    let run = |threads: usize, on: bool, break_at: Option<usize>| {
        let pool = rayon::ThreadPoolBuilder::new()
            .num_threads(threads)
            .build()
            .unwrap();
        pool.install(|| {
            let mut m = start(on);
            for i in 0..8 {
                if break_at == Some(i) {
                    let (arr, sc) = m.restart_state();
                    m = start(on);
                    m.load_restart_state(&arr, &sc).unwrap();
                }
                m.step();
            }
            bits(&m)
        })
    };
    let one = run(1, true, None);
    assert!(one.iter().all(|b| f64::from_bits(*b).is_finite()));
    assert_eq!(one, run(3, true, None), "threads");
    assert_eq!(one, run(1, true, Some(4)), "restart");
    assert_ne!(one, run(1, false, None), "the key has no effect");
}

/// Rows A1 and A2 of docs/plans/energy-smoothing-repair.md: the flux form leaves at most 1 % of
/// the energy today's form makes, on Earth, on a dense CO₂ planet with high gravity and steep
/// relief, and for other smoothing times.
#[test]
fn smoothing_keeps_energy() {
    let mut co2 = Planet::earth();
    (co2.cp, co2.gas_constant, co2.gravity) = (844.0, 188.92, 20.0);
    for (name, planet, relief, p, tau) in [
        ("Earth, 2.4 h", Planet::earth(), 1.0, 1.0, 2.4),
        ("Earth, 12 h", Planet::earth(), 1.0, 1.0, 12.0),
        ("Earth, 10 min", Planet::earth(), 1.0, 1.0, 1.0 / 6.0),
        ("CO2 3 bar, 20 m/s2, relief x 3", co2.clone(), 3.0, 3.0, 2.4),
    ] {
        let old = smoothing_energy(&smoothing_state(planet.clone(), relief, p, tau, false));
        let new = smoothing_energy(&smoothing_state(planet, relief, p, tau, true));
        eprintln!(
            "{name}: energy made, W/m2: today {:+.4} (sizes {:.4}), flux form {:+.6} (sizes {:.6}), {:.3} %",
            old.0, old.1, new.0, new.1, 100.0 * new.1 / old.1
        );
        assert!(
            old.1 >= 0.1 && new.1 <= 0.01 * old.1,
            "{name}: {old:?} {new:?}"
        );
    }
}

/// Fine detail D1 (owner, 2026-12-17): cloud cover by pressure band (`cll`, `clm`, `clh`) and
/// of the latest clouds (`clt_now`), on request only. The radiation's `clt` of a step uses the
/// clouds of the step before: it equals the previous step's `clt_now`. That lag is one of the
/// two causes of cells that rain without cloud in the weather stream (docs/progress.md).
#[test]
fn cloud_cover_by_band_and_lag() {
    use crate::model::Model;
    let src = include_str!("../../../../cases/viewer/ocean_planet_t21.toml");
    let mut m = from_config(&Config::parse(src).unwrap()).unwrap();
    for _ in 0..4 {
        m.step();
    }
    let get = |m: &Primitive, n: &str| m.field(n).unwrap_or_else(|| panic!("{n}")).data;
    let (low, mid, high, now) = (
        get(&m, "cll"),
        get(&m, "clm"),
        get(&m, "clh"),
        get(&m, "clt_now"),
    );
    let mut cloudy = 0;
    for p in 0..now.len() {
        for c in [low[p], mid[p], high[p], now[p]] {
            assert!((0.0..=1.0).contains(&c), "{c}");
        }
        // overlap: the total covers at least each band and at most their sum
        let top = low[p].max(mid[p]).max(high[p]);
        assert!(now[p] >= top - 1e-6 && now[p] <= low[p] + mid[p] + high[p] + 1e-6);
        cloudy += usize::from(now[p] > 0.01);
    }
    assert!(cloudy > now.len() / 10, "{cloudy}");
    m.step();
    let clt = get(&m, "clt");
    let worst = clt
        .iter()
        .zip(&now)
        .map(|(a, b)| (*a as f64 - *b as f64).abs())
        .fold(0.0, f64::max);
    assert!(
        worst < 1e-5,
        "clt of a step = clt_now of the step before: {worst}"
    );
    assert!(get(&m, "clt_now") != now, "the clouds moved on");
    // also with the held radiation's memory after the clouds' (`[radiation] interval`)
    let held = src.replacen("[radiation]\n", "[radiation]\ninterval = \"1h\"\n", 1);
    assert_ne!(held, src);
    let mut h = from_config(&Config::parse(&held).unwrap()).unwrap();
    h.step();
    for n in ["cl", "cll", "clm", "clh", "clt_now"] {
        assert!(h.field(n).is_some(), "{n} with interval");
    }
    // only with clouds; never in the default weather fields
    let dry = pe(
        21,
        "levels = 10",
        "30min",
        "{ case = \"rest\", temperature = 250.0 }",
        "preset = \"earth\"",
    );
    assert!(dry.field("cll").is_none() && dry.field("clt_now").is_none());
    for n in [
        "cll",
        "clm",
        "clh",
        "clt_now",
        "clwvi",
        "precip_conv",
        "u200",
        "v200",
    ] {
        assert!(!crate::weather::DEFAULT_FIELDS.contains(&n), "{n}");
    }
}

/// The thickness field `thk900_600` [m] (Hart 2003's frontal test of the invented storms): in an
/// isothermal resting atmosphere it is R T / g · ln(900/600) (Φ is linear in ln p there), and it
/// is (phi600 − phi900) / g of the same state; malformed names are not fields.
#[test]
fn thickness_field() {
    use crate::model::Model;
    let m = pe(
        21,
        "levels = 10",
        "30min",
        "{ case = \"rest\", temperature = 250.0 }",
        "preset = \"earth\"",
    );
    let thk = m.field("thk900_600").expect("thk900_600").data;
    let (p9, p6) = (
        m.field("phi900").unwrap().data,
        m.field("phi600").unwrap().data,
    );
    let g = m.planet.gravity;
    let want = m.planet.gas_constant * 250.0 / g * (900.0f64 / 600.0).ln();
    let mut worst: f64 = 0.0;
    for q in 0..thk.len() {
        assert_eq!(thk[q], (p6[q] - p9[q]) / g as Real);
        worst = worst.max((thk[q] as f64 - want).abs() / want);
    }
    eprintln!(
        "thk900_600 isothermal 250 K: {:.2} m against {want:.2} m, worst {worst:.1e}",
        thk[0]
    );
    assert!(worst < 1e-9, "{worst}");
    for bad in [
        "thk600_900",
        "thk900",
        "thk900_",
        "thk_600",
        "thk900_600x",
        "thk2000_600",
    ] {
        assert!(m.field(bad).is_none(), "{bad}");
    }
}
