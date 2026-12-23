//! Single-column tests of the evaporation of falling precipitation.
use super::*;
use crate::physics::column::testing::Geometry;
use crate::physics::condensation::{LargeScaleCondensation, PrecipitationFall};
use crate::planet::Planet;

pub(in crate::physics) const DT: f64 = 1800.0;

pub(in crate::physics) fn water() -> Condensable {
    Condensable {
        ifs_mixed: true,
        ..Condensable::water()
    }
}

pub(in crate::physics) struct Column {
    pub st: ColumnState,
    pub sfc: SurfaceExchange,
    /// Precipitation formed, evaporated (positive) and melted \[kg m⁻² s⁻¹\].
    pub formed: f64,
    pub evaporated: f64,
    pub melted: f64,
    pub t0: Vec<f64>,
    pub q0: Vec<f64>,
}

/// Condensation, evaporation (if `on`) and fall over one step of a column at `t` with the relative
/// humidities `rh`; `convective` adds production before the condensation, taken from no vapour.
fn run(
    (planet, w, geo): (&Planet, &Condensable, &Geometry),
    t: &[f64],
    rh: &[f64],
    cloud: &[f64],
    convective: Option<(usize, f64, f64)>,
    on: bool,
) -> Column {
    let form = on.then_some(EvaporationForm::Cam3);
    run_form((planet, w, geo), t, rh, cloud, convective, form)
}

/// The same with a chosen form of the evaporation, or none.
pub(in crate::physics) fn run_form(
    (planet, w, geo): (&Planet, &Condensable, &Geometry),
    t: &[f64],
    rh: &[f64],
    cloud: &[f64],
    convective: Option<(usize, f64, f64)>,
    form: Option<EvaporationForm>,
) -> Column {
    let l = t.len();
    let ctx = geo.ctx(planet, Some(w), DT);
    let mut st = ColumnState::new(l, 1);
    st.begin(DT);
    st.t.copy_from_slice(t);
    for k in 0..l {
        st.q[k] = rh[k] * w.qsat(planet, t[k], geo.p[k]);
    }
    let (t0, q0) = (st.t.clone(), st.q.clone());
    if let Some((k, m, ice)) = convective {
        st.produce(k, m, ice);
    }
    let mut sfc = SurfaceExchange {
        cloud: cloud.to_vec(),
        ..Default::default()
    };
    let mut work = Workspace::new(l);
    let (mut a, mut b, mut c) = ([0.0], [0.0], [0.0; 2]);
    let cond = w.clone();
    LargeScaleCondensation { cond }.apply(&ctx, &mut st, &mut sfc, &mut a, &mut work);
    if let Some(form) = form {
        let cond = w.clone();
        RainEvaporation { cond, form }.apply(&ctx, &mut st, &mut sfc, &mut b, &mut work);
    }
    let cond = w.clone();
    PrecipitationFall { cond }.apply(&ctx, &mut st, &mut sfc, &mut c, &mut work);
    Column {
        st,
        sfc,
        formed: a[0],
        evaporated: -b[0],
        melted: c[1],
        t0,
        q0,
    }
}

/// A moist layer near 400 hPa over dry air, lowest levels at `ts`.
pub(in crate::physics) fn dry_below(
    geo: &Geometry,
    ts: f64,
    rh_below: f64,
) -> (Vec<f64>, Vec<f64>) {
    let t: Vec<f64> = (geo
        .p
        .iter()
        .map(|p| (ts * (p / geo.ps).powf(0.19)).max(200.0)))
    .collect();
    let rh = (geo.sigma.iter())
        .map(|&s| {
            if (0.35..0.5).contains(&s) {
                1.1
            } else {
                rh_below
            }
        })
        .collect();
    (t, rh)
}

/// Column water gained by the air \[kg m⁻² s⁻¹\] and Σ (c_p ΔT + L_v Δq) Δp/g \[W m⁻²\].
pub(in crate::physics) fn budgets(
    planet: &Planet,
    w: &Condensable,
    geo: &Geometry,
    c: &Column,
) -> (f64, f64) {
    let (mut water, mut energy) = (0.0, 0.0);
    for k in 0..c.t0.len() {
        let m = geo.dp[k] / planet.gravity / DT;
        let (dt, dq) = (c.st.t[k] - c.t0[k], c.st.q[k] - c.q0[k]);
        water += dq * m;
        energy += (planet.cp * dt + w.latent_heat * dq) * m;
    }
    (water, energy)
}

/// One layer by hand: rain of known rate from a layer above into dry air at 290 K.
#[test]
fn rate_of_one_layer_by_hand() {
    let (planet, w) = (Planet::earth(), water());
    let geo = Geometry::new(&[0.0, 0.7, 0.8, 1.0], 1e5);
    let t = [285.0, 290.0, 290.0];
    for cloud in [vec![], vec![0.9, 0.25, 0.0]] {
        let c = run(
            (&planet, &w, &geo),
            &t,
            &[1.02, 0.4, 0.4],
            &cloud,
            None,
            true,
        );
        let f0 = c.formed;
        let e1 = 1e-5 * (1.0 - cloud.get(1).unwrap_or(&0.0)) * 0.6 * f0.sqrt();
        let f1 = f0 - e1 * 1e4 / planet.gravity;
        let e2 = 1e-5 * 0.6 * f1.sqrt();
        let got = [1, 2].map(|k| (c.st.q[k] - c.q0[k]) / DT);
        assert!(f1 > 0.0 && f0 > 1e-4, "{f0} {f1}");
        assert!((got[0] / e1 - 1.0).abs() < 1e-10, "{} {e1}", got[0]);
        assert!((got[1] / e2 - 1.0).abs() < 1e-10, "{} {e2}", got[1]);
        // rain takes L_v only, and the forming layer does not evaporate its own rain
        let cooling = -(c.st.t[1] - c.t0[1]) / DT * planet.cp;
        assert!((cooling / (w.latent_heat * e1) - 1.0).abs() < 1e-9);
        let qs = w.qsat(&planet, c.st.t[0], geo.p[0]);
        assert!((c.st.q[0] / qs - 1.0).abs() < 1e-3);
    }
}

/// Water and energy close with rain, with melting snow and with snow at the ground, with convective
/// precipitation beside it, on Earth and on a small planet; precipitation only decreases.
#[test]
fn water_and_energy_close() {
    let w = water();
    let small = Planet {
        gravity: 3.7,
        gas_constant: 188.9,
        cp: 850.0,
        ..Planet::earth()
    };
    for planet in [Planet::earth(), small] {
        for (ts, ps, below) in [
            (300.0, 1e5, 0.8),
            (281.0, 1e5, 0.8),
            (255.0, 1e5, 0.97),
            (300.0, 3e4, 0.8),
        ] {
            let geo = Geometry::new(&crate::primitive::vertical::L26_HALF, ps);
            let (t, mut rh) = dry_below(&geo, ts, below);
            // enough of it that some reaches the ground
            for x in rh.iter_mut().filter(|x| **x > 1.0) {
                *x = 4.0;
            }
            for conv in [None, Some((8, 3e-5, 0.7))] {
                let c = run((&planet, &w, &geo), &t, &rh, &[], conv, true);
                let off = run((&planet, &w, &geo), &t, &rh, &[], conv, false);
                let extra = conv.map_or((0.0, 0.0), |(_, m, i)| (m, i * m));
                let (water, energy) = budgets(&planet, &w, &geo, &c);
                let ground = c.sfc.rain + c.sfc.snow;
                let scale = c.formed + extra.0;
                let what = format!("ts {ts} ps {ps} conv {conv:?}");
                assert!(c.evaporated > 0.01 * c.formed, "{what}");
                assert!((water + ground - extra.0).abs() < 1e-13 * scale, "{what}");
                assert!((c.formed + extra.0 - c.evaporated - ground).abs() < 1e-13 * scale);
                // the snow at the ground still holds its heat of fusion; the convective snow was
                // added from nothing and brought none
                let lf = w.latent_heat_fusion;
                let want = lf * (c.sfc.snow - extra.1);
                assert!(
                    (energy - want).abs() < 1e-9 * lf * scale,
                    "{what}: {energy} {want}"
                );
                assert!(c.sfc.rain >= 0.0 && c.sfc.snow >= 0.0, "{what}");
                assert!(c.sfc.snow <= off.sfc.snow * (1.0 + 1e-12) + 1e-30, "{what}");
                assert!(ground < off.sfc.rain + off.sfc.snow, "{what}");
                if conv.is_some() {
                    // the convective part itself does not evaporate
                    assert!(ground >= extra.0 * (1.0 - 1e-12), "{what}");
                }
                if ts == 281.0 {
                    assert!(
                        c.melted > 0.0,
                        "{what}: {} {} {}",
                        c.formed,
                        c.evaporated,
                        off.melted
                    );
                }
                if ts == 255.0 {
                    assert!(c.sfc.snow > 0.0, "{what}");
                }
            }
        }
    }
}

/// No layer is taken above saturation, however strong the rain and near saturation the air, on
/// both saturation curves; and the bound does act there.
#[test]
fn never_above_saturation() {
    let planet = Planet::earth();
    let geo = Geometry::l26();
    let mut bound = 0;
    for w in [water(), Condensable::water()] {
        for ts in [250.0, 265.0, 275.0, 290.0, 310.0] {
            for rh in [0.0, 0.5, 0.95, 0.999] {
                for m in [1e-6, 1e-3, 1.0, 100.0] {
                    let (t, _) = dry_below(&geo, ts, rh);
                    let ctx = geo.ctx(&planet, Some(&w), DT);
                    let mut st = ColumnState::new(26, 1);
                    st.begin(DT);
                    st.t.copy_from_slice(&t);
                    for k in 0..26 {
                        st.q[k] = rh * w.qsat(&planet, t[k], geo.p[k]);
                    }
                    let fi = w.ice_fraction(t[8]);
                    st.produce(8, m, fi);
                    st.ls_rain[8] = (1.0 - fi) * m;
                    st.ls_snow[8] = fi * m;
                    let mut d = [0.0];
                    let s = RainEvaporation {
                        cond: w.clone(),
                        form: EvaporationForm::Cam3,
                    };
                    let mut sfc = SurfaceExchange::default();
                    s.apply(&ctx, &mut st, &mut sfc, &mut d, &mut Workspace::new(26));
                    for k in 9..26 {
                        let r = st.q[k] / w.qsat(&planet, st.t[k], geo.p[k]);
                        assert!(r <= 1.0 + 1e-9, "ts {ts} rh {rh} rain {m} level {k}: {r}");
                        bound += usize::from(rh < 0.999 && r > 0.9999);
                    }
                    assert!(-d[0] <= m * (1.0 + 1e-14));
                }
            }
        }
    }
    assert!(bound > 100, "the bound acted in {bound} layers only");
}

/// Light rain into very dry air is gone before the ground, exactly; heavy rain is not.
#[test]
fn dry_air_below_cloud() {
    let (planet, w, geo) = (Planet::earth(), water(), Geometry::l26());
    let (t, mut rh) = dry_below(&geo, 305.0, 0.1);
    let wetter: Vec<f64> = (rh.iter().map(|x| if *x > 1.0 { 3.0 } else { 0.6 })).collect();
    let heavy = run((&planet, &w, &geo), &t, &wetter, &[], None, true);
    for x in rh.iter_mut().filter(|x| **x > 1.0) {
        *x = 1.0005;
    }
    let light = run((&planet, &w, &geo), &t, &rh, &[], None, true);
    assert!(light.formed > 0.0 && (light.sfc.rain, light.sfc.snow) == (0.0, 0.0));
    assert!((light.evaporated / light.formed - 1.0).abs() < 1e-14);
    let lost = heavy.evaporated / heavy.formed;
    eprintln!("lost: {lost:.2} of {:.1} mm/day", heavy.formed * 86400.0);
    assert!(lost > 0.05 && lost < 0.9 && heavy.sfc.rain > 0.0);
}

/// Saturated air, a fully cloudy column and a column without precipitation: nothing changes, bitwise.
#[test]
fn nothing_where_nothing_can_evaporate() {
    let (planet, w, geo) = (Planet::earth(), water(), Geometry::l26());
    let same = |a: &Column, b: &Column| {
        assert_eq!((&a.st.t, &a.st.q), (&b.st.t, &b.st.q));
        assert_eq!((a.sfc.rain, a.sfc.snow), (b.sfc.rain, b.sfc.snow));
        assert_eq!(a.evaporated, 0.0);
    };
    let (t, dry) = dry_below(&geo, 290.0, 0.3);
    // saturated below: every layer rains a little, so it stays at (or, by the linearised
    // condensation, a hair above) saturation
    let wet: Vec<f64> = dry.iter().map(|x| x.max(1.0) + 0.01).collect();
    let go = |rh: &[f64], cloud: &[f64], on| run((&planet, &w, &geo), &t, rh, cloud, None, on);
    let (a, b) = (go(&wet, &[], true), go(&wet, &[], false));
    let below = |c: &Column, k: usize| c.st.q[k] / w.qsat(&planet, c.st.t[k], geo.p[k]);
    assert!((0..26).all(|k| (below(&b, k) - 1.0).abs() < 1e-2));
    assert!(
        a.evaporated <= 5e-3 * a.formed,
        "{}",
        a.evaporated / a.formed
    );
    same(&go(&dry, &[1.0; 26], true), &go(&dry, &[1.0; 26], false));
    let none = vec![0.3; 26];
    same(&go(&none, &[], true), &go(&none, &[], false));
    // exactly saturated below the forming layer: zero, not small
    let ctx = geo.ctx(&planet, Some(&w), DT);
    let mut st = ColumnState::new(26, 1);
    st.begin(DT);
    st.t.copy_from_slice(&t);
    for k in 0..26 {
        st.q[k] = w.qsat(&planet, t[k], geo.p[k]);
    }
    st.produce(8, 1e-4, 0.0);
    st.ls_rain[8] = 1e-4;
    let before = st.clone();
    let mut d = [0.0];
    let s = RainEvaporation {
        cond: w.clone(),
        form: EvaporationForm::Cam3,
    };
    let mut sfc = SurfaceExchange::default();
    s.apply(&ctx, &mut st, &mut sfc, &mut d, &mut Workspace::new(26));
    assert_eq!((&st.t, &st.q, d[0]), (&before.t, &before.q, 0.0));
}

/// The key adds the scheme between condensation and fall; without it, or with `false`, the list is
/// the old one. Without moisture it is refused.
#[test]
fn key_adds_the_scheme() {
    use crate::physics::{build_world, RadiationEnv};
    let names = |key: Option<bool>, w: Option<&Condensable>| -> Result<Vec<&str>, String> {
        let mut pc = crate::config::PhysicsConfig {
            radiation: crate::config::SchemeConfig::new("none", toml::Table::new()),
            boundary_layer: crate::config::SchemeConfig::new("kprofile", toml::Table::new()),
            convection: None,
            condensation: None,
            clouds: None,
        };
        pc.condensation = key
            .map(|b| toml::Table::from_iter([("reevaporation".into(), toml::Value::Boolean(b))]));
        let s = build_world(&pc, None, w, &RadiationEnv::default())?;
        Ok(s.iter().map(|s| s.name()).collect())
    };
    let w = water();
    let (none, off, on) = (
        names(None, Some(&w)).unwrap(),
        names(Some(false), Some(&w)).unwrap(),
        names(Some(true), Some(&w)).unwrap(),
    );
    assert_eq!(none, off);
    let i = on.iter().position(|n| *n == "rain_evaporation").unwrap();
    assert_eq!(
        (on[i - 1], on[i + 1]),
        ("large_scale_condensation", "precipitation_fall")
    );
    assert_eq!(on.len(), off.len() + 1);
    assert!(names(Some(true), None).is_err());
}

/// `reevaporation_form` picks the form, `"cam3"` is the default, and wrong uses are refused.
#[test]
fn form_key() {
    use crate::config::{PhysicsConfig, SchemeConfig};
    use crate::physics::{build_world, RadiationEnv};
    let w = water();
    let with = |keys: &str, clouds: Option<&str>| {
        let pc = PhysicsConfig {
            radiation: SchemeConfig::new("semigray", toml::Table::new()),
            boundary_layer: SchemeConfig::new("kprofile", toml::Table::new()),
            convection: None,
            condensation: Some(keys.parse().unwrap()),
            clouds: clouds.map(|c| SchemeConfig::new(c, toml::Table::new())),
        };
        build_world(&pc, None, Some(&w), &RadiationEnv::default())
    };
    let build = |keys: &str| with(keys, Some("diagnostic"));
    // what each choice does to one column
    let after = |keys: &str| {
        let (planet, geo) = (Planet::earth(), Geometry::l26());
        let (t, rh) = dry_below(&geo, 290.0, 0.5);
        let ctx = geo.ctx(&planet, Some(&w), DT);
        let mut st = ColumnState::new(26, 1);
        st.begin(DT);
        st.t.copy_from_slice(&t);
        for k in 0..26 {
            st.q[k] = rh[k] * w.qsat(&planet, t[k], geo.p[k]);
        }
        let mut sfc = SurfaceExchange::default();
        for s in build(keys).unwrap() {
            if ["large_scale_condensation", "rain_evaporation"].contains(&s.name()) {
                let mut d = vec![0.0; s.diagnostics().len()];
                s.apply(&ctx, &mut st, &mut sfc, &mut d, &mut Workspace::new(26));
            }
        }
        st.q
    };
    let cam = after("reevaporation = true");
    assert_eq!(
        cam,
        after("reevaporation = true\nreevaporation_form = \"cam3\"")
    );
    let ifs = after("reevaporation = true\nreevaporation_form = \"ifs_cy41r2\"");
    assert!(cam != ifs && ifs != after("reevaporation = false"));
    for bad in [
        "reevaporation_form = \"cam3\"",
        "reevaporation = false\nreevaporation_form = \"ifs_cy41r2\"",
        "reevaporation = true\nreevaporation_form = \"kessler\"",
        "reevaporation = true\nreevaporation_form = 1",
    ] {
        assert!(build(bad).is_err(), "{bad}");
    }
    // the second form reads cloud fractions, which only the diagnostic scheme gives
    let ifs = "reevaporation = true\nreevaporation_form = \"ifs_cy41r2\"";
    for clouds in [None, Some("none")] {
        let e = with(ifs, clouds).err().expect("refused without clouds");
        assert!(e.contains("[clouds]"), "{e}");
        assert!(with("reevaporation = true", clouds).is_ok());
    }
}
