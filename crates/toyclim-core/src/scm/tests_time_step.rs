//! Test-only stepping of the single column for docs/plans/time-step-convergence.md
//! (question 285): the globe's leapfrog, and single schemes called twice per step. The model
//! itself has none of this; with nothing asked for, a step here is [`Scm::step`] bit for bit.

use super::*;
use crate::physics::driver::Exchange as X;
use crate::physics::radiation::STEFAN_BOLTZMANN;
use rayon::prelude::*;

mod showers;

/// What a run does differently from the present column.
#[derive(Debug, Clone, Default)]
struct Way {
    /// Two time levels as in the globe: physics from n − 1 over 2 Δt, filter with (ν, α).
    leap: Option<(f64, f64)>,
    /// The whole physics twice per step.
    all_twice: bool,
    /// Schemes called twice per step, each over half of it.
    twice: Vec<String>,
    /// Clouds see the convective rain averaged over this time \[s\] (0 = the step's own).
    cloud_rain: f64,
}

impl Way {
    /// From words: `leap`, `nu=0.05`, `twice=all`, `twice=<scheme>`, `cloud_rain=7200`.
    fn parse(text: &str) -> Self {
        let mut w = Way::default();
        for x in text.split_whitespace() {
            match x.split_once('=') {
                None if x == "leap" => w.leap = Some((0.1, 0.53)),
                Some(("nu", v)) => w.leap.as_mut().expect("nu needs leap").0 = v.parse().unwrap(),
                Some(("twice", "all")) => w.all_twice = true,
                Some(("twice", v)) => w.twice.push(v.into()),
                Some(("cloud_rain", v)) => w.cloud_rain = v.parse().unwrap(),
                _ => panic!("unknown word {x:?}"),
            }
        }
        w
    }
}

/// One step's numbers.
struct Out {
    diag: Vec<f64>,
    energy: f64,
    water: f64,
    /// Heat the time filter puts into its two levels \[W m⁻²\] (0 without a filter).
    filter: f64,
    /// Temperature tendency of each scheme \[K s⁻¹\], `[scheme][lev]`.
    heating: Vec<Vec<f64>>,
}

struct Stepper {
    s: Scm,
    way: Way,
    /// The level n − 1 (leapfrog only; the column's own state is level n).
    prev: Option<ColumnState>,
    rain_mean: f64,
    rain_top: usize,
    /// Kinetic energy put in within the step where a prescribed wind is set back between two
    /// halves \[J m⁻²\].
    wind_energy: f64,
}

/// Sets a prescribed wind back, as the column does after every step. Returns the kinetic
/// energy this puts in \[J m⁻²\] (0 for a free wind, which is left alone).
fn reset_wind(st: &mut ColumnState, set: &ScmSettings, dp: &[f64], g: f64) -> f64 {
    if !set.fixed_wind {
        return 0.0;
    }
    let [u, v] = set.wind;
    let mut e = 0.0;
    for k in 0..st.nlev {
        e += 0.5 * (u * u + v * v - st.u[k] * st.u[k] - st.v[k] * st.v[k]) * dp[k] / g;
    }
    st.u.fill(u);
    st.v.fill(v);
    e
}

/// The fluxes handed to the ground, as `Scm::step_with` builds them.
fn exchange(sfc: &SurfaceExchange) -> [f64; X::N] {
    let mut ex = [0.0; X::N];
    for t in &sfc.tiles {
        ex[X::TS + t.slot] = t.ts_new;
        ex[X::GROUND + t.slot] = t.ground;
        ex[X::TEVAP + t.slot] = t.evap;
        ex[X::MELT + t.slot] = t.melt;
    }
    ex[X::USTAR] = sfc.ustar;
    ex[X::TAUX] = sfc.taux;
    ex[X::TAUY] = sfc.tauy;
    ex[X::RAIN] = sfc.rain;
    ex[X::SNOW] = sfc.snow;
    ex
}

fn half(a: f64, b: f64) -> f64 {
    0.5 * (a + b)
}

/// The mean of two half steps' exchange; states (temperatures, u*) are those of the second.
fn mean_exchange(a: &[f64; X::N], b: &[f64; X::N]) -> [f64; X::N] {
    let mut m = *b;
    for i in X::GROUND..X::USTAR {
        m[i] = half(a[i], b[i]);
    }
    for i in [X::TAUX, X::TAUY, X::RAIN, X::SNOW] {
        m[i] = half(a[i], b[i]);
    }
    m
}

/// What enters the column + ground at its boundaries besides the ground's own terms.
#[derive(Clone, Copy)]
struct Boundary {
    toa: f64,
    /// Net into the ground less the fusion heat of the snow (a prescribed sea takes it).
    sfc: f64,
}

impl Stepper {
    fn new(s: Scm, way: Way) -> Self {
        for n in &way.twice {
            assert!(s.schemes.iter().any(|x| x.name() == n), "no scheme {n}");
            assert!(n != "two_stream_radiation" && n != "diagnostic_clouds");
        }
        let l = s.state.nlev;
        Stepper {
            s,
            way,
            prev: None,
            rain_mean: 0.0,
            rain_top: l,
            wind_energy: 0.0,
        }
    }

    /// The scheme chain over `dtp` on `st`, over the ground `ground`. Returns the
    /// diagnostics, the exchange, the boundary fluxes and the heating of each scheme.
    #[allow(clippy::type_complexity)]
    fn chain(
        &mut self,
        st: &mut ColumnState,
        ground: &Surface,
        dtp: f64,
        since: f64,
    ) -> (Vec<f64>, [f64; X::N], Boundary, Vec<Vec<f64>>) {
        let s = &mut self.s;
        let set = &s.settings;
        let (insolation, cos_zenith) = match (&s.orbit, set.insolation) {
            (_, Some(x)) => x,
            (Some(o), None) => {
                let sun = o.sun(s.time);
                (
                    o.insolation(&sun, set.lat, set.lon),
                    o.cos_zenith(&sun, set.lat, set.lon),
                )
            }
            (None, None) => (0.0, 0.0),
        };
        let ctx = |dt: f64| ColumnCtx {
            lat: set.lat,
            lon: set.lon,
            index: 0,
            sigma: &s.sigma,
            sigma_half: &s.sigma_half,
            ps: s.ps,
            p: &s.p,
            dp: &s.dp,
            p_half: &s.ph,
            phis: 0.0,
            time: s.time,
            dt,
            planet: &s.planet,
            cond: s.cond.as_ref(),
            insolation,
            cos_zenith,
            omega: &[],
        };
        let (whole, part) = (ctx(dtp), ctx(0.5 * dtp));
        st.begin(dtp);
        let sfc = &mut s.sfc;
        sfc.begin();
        ground.tiles_at(0, dtp, &mut sfc.tiles);
        sfc.ustar_prev = ground.ustar[0];
        let mut diag = vec![0.0; s.names.len()];
        let mut heating = Vec::new();
        let mut off = 0;
        for sc in s.schemes.iter() {
            let n = sc.diagnostics().len();
            let d = &mut diag[off..off + n];
            let t0 = st.t.clone();
            if sc.name() == "diagnostic_clouds" && self.way.cloud_rain > 0.0 {
                let w = (since / self.way.cloud_rain).min(1.0);
                self.rain_mean += w * (st.conv_precip - self.rain_mean);
                if st.conv_top < st.nlev {
                    self.rain_top = st.conv_top;
                }
                let own = (st.conv_precip, st.conv_top);
                (st.conv_precip, st.conv_top) = (self.rain_mean, self.rain_top);
                sc.apply(&whole, st, sfc, d, &mut s.work);
                (st.conv_precip, st.conv_top) = own;
            } else if !self.way.twice.iter().any(|x| x == sc.name()) {
                sc.apply(&whole, st, sfc, d, &mut s.work);
            } else {
                // twice over half the step, on a state of its own with that step
                let mut sub = st.clone();
                sub.begin(0.5 * dtp);
                let before = sfc.clone();
                if sc.name() == "kprofile_boundary_layer" {
                    // the ground moves on between the halves, with the turbulent fluxes only
                    let tiles = |g: &Surface| {
                        let mut t = Vec::new();
                        g.tiles_at(0, 0.5 * dtp, &mut t);
                        for (x, y) in t.iter_mut().zip(&before.tiles) {
                            // radiation has replaced the albedo by the step's effective one
                            assert_eq!(x.slot, y.slot, "a tile came or went within the step");
                            x.albedo = y.albedo;
                        }
                        t
                    };
                    let mut a = before.clone();
                    a.tiles = tiles(ground);
                    sc.apply(&part, &mut sub, &mut a, d, &mut s.work);
                    let mut g = ground.clone();
                    g.apply_physics(&exchange(&a), 1.0, 0.5 * dtp);
                    let mut b = before.clone();
                    b.tiles = tiles(&g);
                    b.ustar_prev = a.ustar;
                    self.wind_energy += reset_wind(&mut sub, set, &s.dp, s.planet.gravity);
                    sc.apply(&part, &mut sub, &mut b, d, &mut s.work);
                    // the air was heated with the emission of the ground as it was at first;
                    // what the warmer ground emits more goes to space, as in the implicit solve
                    let extra: f64 = (a.tiles.iter().zip(&b.tiles))
                        .map(|(x, y)| x.frac * STEFAN_BOLTZMANN * (y.ts.powi(4) - x.ts.powi(4)))
                        .sum();
                    b.lw_up_change += extra;
                    for (x, y, o) in [
                        (a.shf, b.shf, &mut sfc.shf),
                        (a.evap, b.evap, &mut sfc.evap),
                        (a.lhf, b.lhf, &mut sfc.lhf),
                        (a.taux, b.taux, &mut sfc.taux),
                        (a.tauy, b.tauy, &mut sfc.tauy),
                        (a.lw_up_change, b.lw_up_change, &mut sfc.lw_up_change),
                        (a.sfc_net, b.sfc_net, &mut sfc.sfc_net),
                    ] {
                        *o = half(x, y);
                    }
                    sfc.ustar = b.ustar;
                    for ((t, x), y) in sfc.tiles.iter_mut().zip(&a.tiles).zip(&b.tiles) {
                        t.ts_new = y.ts_new;
                        t.ground = half(x.ground, y.ground);
                        t.melt = half(x.melt, y.melt);
                        t.evap = half(x.evap, y.evap);
                    }
                } else {
                    sc.apply(&part, &mut sub, sfc, d, &mut s.work);
                    sc.apply(&part, &mut sub, sfc, d, &mut s.work);
                    sfc.rain = before.rain + 0.5 * (sfc.rain - before.rain);
                    sfc.snow = before.snow + 0.5 * (sfc.snow - before.snow);
                }
                d.iter_mut().for_each(|x| *x *= 0.5);
                for k in 0..st.nlev {
                    st.set_t(k, sub.t[k]);
                    st.set_u(k, sub.u[k]);
                    st.set_v(k, sub.v[k]);
                    st.prod_rain[k] += 0.5 * sub.prod_rain[k];
                    st.prod_snow[k] += 0.5 * sub.prod_snow[k];
                    st.ls_rain[k] += 0.5 * sub.ls_rain[k];
                    st.ls_snow[k] += 0.5 * sub.ls_snow[k];
                }
                for (i, &q) in sub.q.iter().enumerate() {
                    st.set_q(i / st.nlev, i % st.nlev, q);
                }
                st.conv_precip += 0.5 * sub.conv_precip;
                st.conv_top = st.conv_top.min(sub.conv_top);
            }
            heating.push(st.t.iter().zip(&t0).map(|(a, b)| (a - b) / dtp).collect());
            off += n;
        }
        if let Some(i) = s.names.iter().position(|n| *n == "olr") {
            diag[i] += sfc.lw_up_change;
        }
        let lf = s.cond.as_ref().map_or(0.0, |c| c.latent_heat_fusion);
        let b = Boundary {
            toa: sfc.toa_net - sfc.lw_up_change,
            sfc: sfc.sfc_net - lf * sfc.snow,
        };
        (diag, exchange(sfc), b, heating)
    }

    fn step(&mut self) -> Out {
        let dt = self.s.settings.dt;
        let old = match (&self.way.leap, &self.prev) {
            (Some(_), Some(p)) => p.clone(),
            _ => self.s.state.clone(),
        };
        let dtp = if self.prev.is_some() { 2.0 * dt } else { dt };
        let mut new = old.clone();
        self.wind_energy = 0.0;
        let ground = self.s.surface.clone();
        // the ground after two half steps, one after the other (plain column only)
        let mut after: Option<(Surface, [f64; 4])> = None;
        let fluxes = |g: &Surface| {
            let f = &g.fluxes;
            [f.qflux[0], f.ice_cap[0], f.runoff[0], f.ocean_uptake[0]]
        };
        let (diag, ex, b, heating) = if self.way.all_twice {
            let (d1, e1, b1, h1) = self.chain(&mut new, &ground, 0.5 * dtp, 0.5 * dt);
            let mut g = ground.clone();
            g.apply_physics(&e1, 1.0, 0.5 * dtp);
            let f1 = fluxes(&g);
            let grav = self.s.planet.gravity;
            self.wind_energy += reset_wind(&mut new, &self.s.settings, &self.s.dp, grav);
            let (d2, e2, b2, h2) = self.chain(&mut new, &g, 0.5 * dtp, 0.5 * dt);
            if self.way.leap.is_none() {
                g.apply_physics(&e2, 1.0, 0.5 * dtp);
                let f2 = fluxes(&g);
                after = Some((g, std::array::from_fn(|i| half(f1[i], f2[i]))));
            }
            (
                d1.iter().zip(&d2).map(|(x, y)| half(*x, *y)).collect(),
                mean_exchange(&e1, &e2),
                Boundary {
                    toa: half(b1.toa, b2.toa),
                    sfc: half(b1.sfc, b2.sfc),
                },
                (h1.iter().zip(&h2))
                    .map(|(x, y)| x.iter().zip(y).map(|(p, q)| half(*p, *q)).collect())
                    .collect(),
            )
        } else {
            self.chain(&mut new, &ground, dtp, dt)
        };
        let s = &mut self.s;
        let [qflux, ice_cap, runoff, uptake] = match after {
            Some((g, f)) => {
                s.surface = g;
                f
            }
            None => {
                s.surface.apply_physics(&ex, dt / dtp, dt);
                fluxes(&s.surface)
            }
        };
        let lv = s.cond.as_ref().map_or(0.0, |c| c.latent_heat);
        let mut boundary = b.toa + qflux + ice_cap + self.wind_energy / dtp;
        if s.surface.params.fixed {
            boundary -= b.sfc;
        }
        let was = (&old.t[..], &old.u[..], &old.v[..], &old.q[..]);
        let d_col = column_energy_change(&new, &s.dp, &s.planet, lv, was);
        let d_sfc = s.surface.energy(0) - ground.energy(0);
        let energy = d_col / dtp + d_sfc / dt - boundary;
        let mut water = 0.0;
        if s.cond.is_some() {
            let dq: f64 = (0..new.nlev)
                .map(|k| (new.q[k] - old.q[k]) * s.dp[k] / s.planet.gravity)
                .sum();
            let dw = s.surface.water(0) - ground.water(0);
            water = dq / dtp + dw / dt + runoff + uptake;
        }
        let [ug, vg] = s.settings.wind;
        if s.settings.fixed_wind {
            new.u.fill(ug);
            new.v.fill(vg);
        } else {
            let f = 2.0 * s.planet.rotation_rate * s.settings.lat.sin();
            let (c, sn) = ((f * dtp).cos(), (f * dtp).sin());
            for k in 0..new.nlev {
                let (a, b) = (new.u[k] - ug, new.v[k] - vg);
                new.u[k] = ug + c * a + sn * b;
                new.v[k] = vg - sn * a + c * b;
            }
        }
        let mut filter = 0.0;
        if let Some((nu, alpha)) = self.way.leap {
            let mut mid = s.state.clone();
            let unfiltered = new.t.clone();
            if self.prev.is_some() {
                // the globe's filter; its humidity takes the classic form (α = 1)
                let run = |p: &[f64], c: &mut [f64], n: &mut [f64], a: f64| {
                    for ((p, c), n) in p.iter().zip(c).zip(n) {
                        let d = 0.5 * nu * (p - 2.0 * *c + *n);
                        *c += a * d;
                        *n -= (1.0 - a) * d;
                    }
                };
                run(&old.t, &mut mid.t, &mut new.t, alpha);
                run(&old.u, &mut mid.u, &mut new.u, alpha);
                run(&old.v, &mut mid.v, &mut new.v, alpha);
                let was = mid.q.clone();
                run(&old.q, &mut mid.q, &mut new.q, 1.0);
                // the globe restores the vapour mass the filter changed; here the column's
                let mass = |q: &[f64]| q.iter().zip(&s.dp).map(|(q, d)| q * d).sum::<f64>();
                let (m0, m1) = (mass(&was), mass(&mid.q));
                if m1 > 0.0 {
                    mid.q.iter_mut().for_each(|x| *x *= m0 / m1);
                }
                // what the filter does to the heat of the two levels, per step
                let heat = |a: &ColumnState, b: &[f64]| -> f64 {
                    (a.t.iter().zip(b).zip(&s.dp))
                        .map(|((x, y), d)| s.planet.cp * (x - y) * d / s.planet.gravity)
                        .sum()
                };
                filter = (heat(&mid, &s.state.t) + heat(&new, &unfiltered)) / dt;
            }
            self.prev = Some(mid);
        }
        s.state = new;
        s.time += dt;
        Out {
            diag,
            energy,
            water,
            filter,
            heating,
        }
    }
}

const RCE: &str = include_str!("../../../../cases/bench/p3_rce/rce_400.toml");
const TWICE: [&str; 8] = [
    "",
    "twice=all",
    "twice=simplified_betts_miller",
    "twice=large_scale_condensation",
    "twice=dry_adjustment",
    "twice=kprofile_boundary_layer",
    "cloud_rain=7200",
    "twice=simplified_betts_miller twice=large_scale_condensation twice=dry_adjustment \
     twice=kprofile_boundary_layer",
];

fn build(text: &str) -> Scm {
    Scm::from_config(&Config::parse(text).unwrap()).unwrap()
}

/// The moist sea column of the plan (S1): two-stream radiation with diagnostic clouds.
fn cloudy_sea() -> String {
    RCE.replace("planetary_albedo = 0.3\n", "")
        .replace("dt = \"30min\"", "dt = \"15min\"")
        + "\n[clouds]\nscheme = \"diagnostic\"\n"
}

/// Columns over sea, dry and moist land, melting snow and ice.
fn columns() -> Vec<(&'static str, String)> {
    let dry = include_str!("../../../../cases/scm/dry_land_diurnal.toml");
    let wet = dry.replace("beta = 0.0", "beta = 0.5\n").replace(
        "[convection]\nscheme = \"dry\"",
        "[convection]\nscheme = \"sbm\"\n\n[moisture]\ncondensable = \"water\"",
    );
    let sea = cloudy_sea();
    vec![
        ("cloudy sea", sea.clone()),
        (
            "fixed sea",
            sea.replace(
                "mixed_layer_depth = 2.0",
                "mixed_layer_depth = 2.0\nfixed = true",
            ),
        ),
        ("dry land", dry.into()),
        ("moist land", wet.replace("wind = ", "rh = 0.95\nwind = ")),
        (
            "ocean",
            include_str!("../../../../cases/scm/ocean_diurnal.toml").into(),
        ),
        (
            "snow",
            include_str!("../../../../cases/scm/snow_melt.toml").into(),
        ),
        (
            "ice",
            include_str!("../../../../cases/scm/sea_ice.toml").into(),
        ),
    ]
}

/// With nothing asked for, the test stepping is the present column bit for bit.
#[test]
fn plain_stepping_is_the_present_column() {
    for (name, text) in columns() {
        let (mut a, mut b) = (build(&text), Stepper::new(build(&text), Way::default()));
        for n in 0..300 {
            let (x, y) = (a.step(), b.step());
            assert_eq!(x.diag, y.diag, "{name}, step {n}");
            assert_eq!(a.state.t, b.s.state.t, "{name}, step {n}");
            assert_eq!(a.state.q, b.s.state.q, "{name}, step {n}");
            assert_eq!(a.surface.ts_cell(0), b.s.surface.ts_cell(0));
            assert!((x.energy_residual - y.energy).abs() < 1e-7, "{name}");
        }
    }
}

/// Every test stepping conserves the energy and water of column + ground in every step, by
/// the tolerances of SPEC.md §9.5.1.
#[test]
fn every_way_of_stepping_conserves() {
    for (name, text) in columns() {
        for lead in ["", "leap "] {
            for w in TWICE {
                let s = build(&text);
                let has = |x: &str| s.schemes.iter().any(|y| y.name() == x);
                let way = Way::parse(&format!("{lead}{w}"));
                if !way.twice.iter().all(|x| has(x)) {
                    continue;
                }
                // The ground gets the mean of the two halves' fluxes. Over snow and ice that is
                // not the same as one half after the other (what sublimates depends on the snow
                // there), so these ways are not for frozen ground; the plan has none.
                let frozen = s.surface.snow[0] > 0.0 || s.surface.ice_h[0] > 0.0;
                let mean = (way.all_twice && way.leap.is_some())
                    || way.twice.iter().any(|x| x == "kprofile_boundary_layer");
                if frozen && mean {
                    continue;
                }
                let mut r = Stepper::new(s, way);
                let (mut e, mut q) = (0.0f64, 0.0f64);
                for _ in 0..480 {
                    let o = r.step();
                    e = e.max(o.energy.abs());
                    q = q.max(o.water.abs());
                }
                println!("{name:12} {lead}{w:40} energy {e:.1e} W/m2, water {q:.1e} kg/m2/s");
                assert!(e < 1e-6, "{name}, {lead}{w}: energy {e:.3e} W/m²");
                assert!(q < 1e-9, "{name}, {lead}{w}: water {q:.3e} kg/m²/s");
            }
        }
    }
}

/// The whole physics twice in the plain column is the plain column at half the step.
#[test]
fn physics_twice_is_half_the_step() {
    let text = cloudy_sea();
    let mut a = Stepper::new(build(&text), Way::parse("twice=all"));
    let mut b = build(&text.replace("dt = \"15min\"", "dt = \"7.5min\""));
    for n in 0..200 {
        a.step();
        b.step();
        b.step();
        assert_eq!(a.s.state.t, b.state.t, "step {n}");
        assert_eq!(a.s.state.q, b.state.q, "step {n}");
    }
}

/// Without a filter and with the physics off, the leapfrog leaves a column at rest alone; with
/// physics it follows the plain column closely for a dry column that changes slowly.
#[test]
fn leapfrog_follows_the_plain_column() {
    let text = include_str!("../../../../cases/scm/dry_land_diurnal.toml")
        .replace("dt = \"30min\"", "dt = \"5min\"");
    let mut a = build(&text);
    let mut b = Stepper::new(build(&text), Way::parse("leap"));
    let mut worst = 0.0f64;
    for _ in 0..(5 * 288) {
        a.step();
        b.step();
        worst = worst.max((a.surface.ts_cell(0) - b.s.surface.ts_cell(0)).abs());
    }
    assert!(worst < 0.5, "ground temperature differs by {worst} K");
}

/// Not a test: runs every `*.toml` in the folder `STEP_DIR` (the way of stepping in `*.way`
/// beside it) and writes means over blocks of 20 days, without the first 100 days, to `*.f64`,
/// names in `*.names`.
#[test]
#[ignore = "runs the columns of docs/plans/time-step-convergence.md; needs STEP_DIR"]
fn columns_of_the_time_step() {
    let dir = std::path::PathBuf::from(std::env::var("STEP_DIR").unwrap());
    let mut cases: Vec<_> = std::fs::read_dir(&dir)
        .unwrap()
        .map(|e| e.unwrap().path())
        .filter(|p| p.extension().is_some_and(|x| x == "toml"))
        .filter(|p| !p.with_extension("names").exists())
        .collect();
    cases.sort();
    cases.par_iter().with_max_len(1).for_each(|p| {
        let cfg = Config::parse(&std::fs::read_to_string(p).unwrap()).unwrap();
        let way = Way::parse(&std::fs::read_to_string(p.with_extension("way")).unwrap());
        let mut r = Stepper::new(Scm::from_config(&cfg).unwrap(), way);
        let dt = r.s.settings.dt;
        let steps = (cfg.length.0 / dt).round() as usize;
        let block = (20.0 * 86400.0 / dt).round() as usize;
        let blocks = ((cfg.length.0 / 86400.0 - 100.0) / 20.0).round() as usize;
        assert!(blocks > 0 && blocks * block <= steps);
        let l = r.s.state.nlev;
        let ns = r.s.schemes.len();
        let nd = r.s.names.len();
        // diagnostics, 6 column numbers, 3 of showers, 5 profiles, heating of each scheme
        let len = nd + 9 + 5 * l + ns * l;
        let mut sum = vec![vec![0.0f64; len]; blocks];
        let (mut emax, mut wmax) = (0.0f64, 0.0f64);
        let conv = r.s.diag_index("precip_conv");
        let mut on_before = false;
        for n in 0..steps {
            let o = r.step();
            emax = emax.max(o.energy.abs());
            wmax = wmax.max(o.water.abs());
            let on = conv.is_some_and(|i| o.diag[i] > 0.0);
            let start = on && !on_before;
            on_before = on;
            let first = steps - blocks * block;
            if n < first {
                continue;
            }
            let x = &mut sum[(n - first) / block];
            let s = &r.s;
            let g = s.planet.gravity;
            let moist = s.cond.is_some();
            let mut i = 0;
            let mut add = |v: f64| {
                x[i] += v;
                i += 1;
            };
            o.diag.iter().for_each(|&v| add(v));
            let cloud = &s.sfc.cloud;
            let at = |j: usize| if cloud.len() >= 3 * l { cloud[j] } else { 0.0 };
            let path = |f: usize| (0..l).map(|k| at(k) * at(f * l + k)).sum::<f64>();
            add(s.surface.ts_cell(0));
            add(if moist {
                (0..l).map(|k| s.state.q[k] * s.dp[k] / g).sum()
            } else {
                0.0
            });
            add(path(1));
            add(path(2));
            add(o.energy);
            add(o.water);
            add(f64::from(u8::from(on)));
            add(f64::from(u8::from(start)));
            add(o.filter);
            for k in 0..l {
                add(s.state.t[k]);
            }
            for k in 0..l {
                add(if moist { s.state.q[k] } else { 0.0 });
            }
            for k in 0..l {
                add(s.cond.as_ref().map_or(0.0, |c| {
                    s.state.q[k] / c.qsat(&s.planet, s.state.t[k], s.p[k])
                }));
            }
            for k in 0..l {
                add(at(k));
            }
            for k in 0..l {
                add(s.dp[k]);
            }
            o.heating.iter().flatten().for_each(|&v| add(v));
            assert_eq!(i, len);
        }
        let out: Vec<u8> = (sum.iter())
            .flat_map(|b| b.iter().map(|v| v / block as f64))
            .flat_map(f64::to_le_bytes)
            .collect();
        std::fs::write(p.with_extension("f64"), out).unwrap();
        let mut n: Vec<String> = r.s.names.iter().map(|n| n.to_string()).collect();
        n.extend(
            [
                "ts", "pw", "liquid", "ice", "energy", "water", "on", "starts", "filter",
            ]
            .map(String::from),
        );
        for v in ["t", "q", "rh", "cloud", "dp"] {
            n.extend((0..l).map(|k| format!("{v}_{k}")));
        }
        // a scheme may stand twice in the chain (the moisture probes)
        for (j, s) in r.s.schemes.iter().enumerate() {
            n.extend((0..l).map(|k| format!("heat.{j}.{}_{k}", s.name())));
        }
        let sigma: Vec<String> = r.s.sigma.iter().map(|x| x.to_string()).collect();
        let text = format!("{}\n{emax:e} {wmax:e}\n{}\n", n.join(" "), sigma.join(" "));
        std::fs::write(p.with_extension("names"), text).unwrap();
    });
}
