//! Single-column tests of the evaporation of falling rain from the physics of drops.
use super::*;
use crate::physics::column::testing::Geometry;
use crate::physics::column::{ColumnScheme, ColumnState, SurfaceExchange, Workspace};
use crate::physics::rain_evaporation::tests::{budgets, dry_below, run_form, water, DT};
use crate::physics::rain_evaporation::{EvaporationForm, RainEvaporation};
use crate::planet::Planet;

const IFS: Option<EvaporationForm> = Some(EvaporationForm::IfsCy41r2);

fn small() -> Planet {
    Planet {
        gravity: 3.7,
        gas_constant: 188.9,
        cp: 850.0,
        ..Planet::earth()
    }
}

/// The closed forms are the integrals of the printed equations over the drops: with the Λ that
/// belongs to a flux, ∫ N m v dD is that flux and (1/ρ) ∫ N dm/dt dD is the rate.
#[test]
fn rate_is_the_integral_over_drops() {
    let w = water();
    for (t, p) in [(255.0, 5e4), (285.0, 1e5), (300.0, 1e4), (320.0, 1e6)] {
        for flux in [1e-8, 1e-6, 1e-4, 1e-2] {
            let (rho, sw, esw) = (
                p / (287.04 * t),
                0.4,
                w.esat_over(SaturationOver::Liquid, t),
            );
            let rate = rain_rate(&w, flux, sw, esw, t, p, rho);
            let s = (t / 273.0f64).powf(1.5) * 393.0 / (t + 120.0);
            let a2 = 2.5e6 / (0.024 * s * t) * (2.5e6 / (461.5 * t) - 1.0);
            let b2 = 461.5 * t / (2.21 / p * esw);
            let (m, v) = (
                |d: f64| std::f64::consts::PI / 6.0 * 1000.0 * d.powi(3),
                |d: f64| 386.8 * d.powf(0.67) * (1.0 / rho).sqrt(),
            );
            let dmdt = |d: f64| {
                let re = v(d) * d * rho / (1.717e-5 * s);
                let f = 0.78 + 0.31 * 0.6f64.powf(1.0 / 3.0) * re.sqrt();
                4.0 * std::f64::consts::PI * (0.5 * d) * (1.0 - sw) * f / (a2 + b2)
            };
            // midpoint rule in x = ln D over the drops of a trial Λ
            let sums = |lam: f64| {
                let (n, lo, hi) = (4000, (1e-7 / lam).ln(), (60.0 / lam).ln());
                let h = (hi - lo) / n as f64;
                (0..n).fold((0.0, 0.0), |acc, i| {
                    let d = (lo + (i as f64 + 0.5) * h).exp();
                    let nd = 0.22 * lam.powf(2.2) * (-lam * d).exp() * d * h;
                    (acc.0 + nd * m(d) * v(d), acc.1 + nd * dmdt(d) / rho)
                })
            };
            // Λ by bisection: the flux falls with Λ
            let (mut lo, mut hi) = (1e1f64, 1e8f64);
            for _ in 0..80 {
                let mid = (lo * hi).sqrt();
                if sums(mid).0 > flux {
                    lo = mid;
                } else {
                    hi = mid;
                }
            }
            let want = sums(lo).1;
            assert!(
                (rate / want - 1.0).abs() < 1e-5,
                "{t} {p} {flux}: {rate} {want}"
            );
        }
    }
}

/// Two layers by hand, with the precipitation fraction: cloud over the rain, none below it.
#[test]
fn layers_by_hand() {
    let (planet, w) = (Planet::earth(), water());
    let geo = Geometry::new(&[0.0, 0.9, 0.95, 1.0], 1e5);
    let t = [285.0, 290.0, 290.0];
    let rate = |flux: f64, k: usize| {
        let (p, esw) = (geo.p[k], w.esat_over(SaturationOver::Liquid, 290.0));
        let (eps, q) = (w.epsilon(&planet), 0.4 * w.qsat(&planet, 290.0, p));
        let sw = q * p / (eps + (1.0 - eps) * q) / esw;
        assert!((sw - 0.4).abs() < 0.005);
        rain_rate(
            &w,
            flux,
            sw,
            esw,
            290.0,
            p,
            p / (planet.gas_constant * 290.0),
        )
    };
    for (cloud, a1, clear1) in [
        (vec![], 0.1, 0.1),
        (vec![0.5, 0.0, 0.0], 0.5, 0.5),
        // maximum overlap of touching clouds, random against the clear layer
        (vec![0.5, 0.2, 0.0], 0.5, 0.3),
        (vec![0.2, 0.6, 0.0], 0.6, 0.0),
        (vec![0.8, 0.0, 0.0], 0.8, 0.8),
    ] {
        let c = run_form((&planet, &w, &geo), &t, &[1.1, 0.4, 0.4], &cloud, None, IFS);
        let f0 = c.formed;
        let e1 = clear1 * rate(f0 / a1, 1);
        let f1 = f0 - e1 * 5e3 / planet.gravity;
        let a2 = (a1 - clear1 * (1.0 - f1 / f0)).max(0.1);
        let above = cloud.get(1).copied().unwrap_or(0.0);
        let a2 = (1.0 - (1.0 - a2) * (1.0 - above) / (1.0 - above)).max(0.1);
        let e2 = a2 * rate(f1 / a2, 2);
        let got = [1, 2].map(|k| (c.st.q[k] - c.q0[k]) / DT);
        assert!((got[0] - e1).abs() < 1e-9 * e2, "{cloud:?} {got:?} {e1}");
        assert!((got[1] / e2 - 1.0).abs() < 1e-9, "{cloud:?} {got:?} {e2}");
    }
}

/// Snow by hand: Kessler's form with the deficit to ice in the clear part of the cell, and L_v + L_f.
#[test]
fn snow_by_hand() {
    let (planet, w) = (Planet::earth(), water());
    let geo = Geometry::new(&[0.0, 0.4, 0.5, 1.0], 1e5);
    let t = [240.0, 250.0, 260.0];
    let c = run_form(
        (&planet, &w, &geo),
        &t,
        &[1.5, 0.3, 0.3],
        &[1.0, 0.25, 0.0],
        None,
        IFS,
    );
    // T = 250 K is all ice; a_P = 1 below the full cloud, clear part 0.75
    let qi = w
        .saturation(SaturationOver::Ice, &planet, 250.0, geo.p[1])
        .0;
    let env = (0.3 * qi - 0.25 * qi) / 0.75;
    let want = 0.75
        * 5.44e-4
        * (qi - env)
        * ((geo.p[1] / 1e5f64).sqrt() * c.formed / 5.09e-3).powf(0.5777);
    let got = (c.st.q[1] - c.q0[1]) / DT;
    assert!((got / want - 1.0).abs() < 1e-9, "{got} {want}");
    let l = w.latent_heat + w.latent_heat_fusion;
    let cooling = -(c.st.t[1] - c.t0[1]) / DT * planet.cp;
    assert!((cooling / (l * got) - 1.0).abs() < 1e-9);
}

/// Water and energy close (1e-9 kg m⁻² s⁻¹, 1e-6 W m⁻²) from 0.1 to 10 bar, at two gravities, with
/// rain, melting snow, snow at the ground and convective precipitation beside it.
#[test]
fn water_and_energy_close() {
    let w = water();
    let (mut worst, mut cases) = ((0.0f64, 0.0f64), 0);
    for planet in [Planet::earth(), small()] {
        for ps in [1e4, 1e5, 1e6] {
            for ts in [255.0, 281.0, 300.0, 320.0] {
                let geo = Geometry::new(&crate::primitive::vertical::L26_HALF, ps);
                let (t, mut rh) = dry_below(&geo, ts, 0.5);
                rh.iter_mut().filter(|x| **x > 1.0).for_each(|x| *x = 1.05);
                let cloud: Vec<f64> = rh
                    .iter()
                    .map(|x| if *x > 1.0 { 0.9 } else { 0.1 })
                    .collect();
                for conv in [None, Some((8, 3e-5, 0.7))] {
                    let c = run_form((&planet, &w, &geo), &t, &rh, &cloud, conv, IFS);
                    let extra = conv.map_or((0.0, 0.0), |(_, m, i)| (m, i * m));
                    let (water, energy) = budgets(&planet, &w, &geo, &c);
                    let ground = c.sfc.rain + c.sfc.snow;
                    let what = format!("g {} ps {ps} ts {ts} conv {conv:?}", planet.gravity);
                    assert!(
                        c.evaporated > 0.0 && c.evaporated <= c.formed * (1.0 + 1e-13),
                        "{what}"
                    );
                    let dw = (water + ground - extra.0).abs();
                    let de = (energy - w.latent_heat_fusion * (c.sfc.snow - extra.1)).abs();
                    worst = (worst.0.max(dw), worst.1.max(de));
                    cases += 1;
                    assert!(dw < 1e-9 && de < 1e-6, "{what}: {dw} {de}");
                    assert!((c.formed + extra.0 - c.evaporated - ground).abs() < 1e-13);
                    assert!(c.sfc.rain >= 0.0 && c.sfc.snow >= 0.0, "{what}");
                    assert!(ground >= extra.0 * (1.0 - 1e-12), "{what}");
                }
            }
        }
    }
    eprintln!(
        "{cases} columns, worst: water {:.1e} kg m-2 s-1, energy {:.1e} W m-2",
        worst.0, worst.1
    );
}

/// The evaporation alone on a column at relative humidity `rh`, for `m` \[kg m⁻² s⁻¹\] formed in level 8.
fn fall(
    (planet, w, geo): (&Planet, &Condensable, &Geometry),
    t: &[f64],
    rh: f64,
    m: f64,
    cloud: &[f64],
    dt: f64,
    form: EvaporationForm,
) -> (ColumnState, f64) {
    let ctx = geo.ctx(planet, Some(w), dt);
    let mut st = ColumnState::new(t.len(), 1);
    st.begin(dt);
    st.t.copy_from_slice(t);
    for k in 0..t.len() {
        st.q[k] = rh * w.qsat(planet, t[k], geo.p[k]);
    }
    let e = pass(&ctx, w, &mut st, m, cloud, form);
    (st, e)
}

fn pass(
    ctx: &ColumnCtx,
    w: &Condensable,
    st: &mut ColumnState,
    m: f64,
    cloud: &[f64],
    form: EvaporationForm,
) -> f64 {
    let fi = w.ice_fraction(st.t[8]);
    st.produce(8, m, fi);
    st.ls_rain[8] = (1.0 - fi) * m;
    st.ls_snow[8] = fi * m;
    let mut sfc = SurfaceExchange {
        cloud: cloud.to_vec(),
        ..Default::default()
    };
    let (cond, mut d) = (w.clone(), [0.0]);
    let s = RainEvaporation { cond, form };
    s.apply(ctx, st, &mut sfc, &mut d, &mut Workspace::new(st.nlev));
    -d[0]
}

/// Never above saturation nor above the threshold humidity, never more than falls, never negative water, for any
/// rain, humidity, pressure, gravity and saturation curve; and the bounds do act.
#[test]
fn bounds() {
    let (mut at_bound, mut gone) = (0, 0);
    for planet in [Planet::earth(), small()] {
        for w in [water(), Condensable::water()] {
            for ps in [1e4, 1e5, 1e6] {
                let geo = Geometry::new(&crate::primitive::vertical::L26_HALF, ps);
                for ts in [250.0, 275.0, 290.0, 310.0] {
                    for rh in [0.0, 0.5, 0.95, 0.999] {
                        for m in [1e-12, 1e-6, 1e-3, 1.0, 100.0] {
                            for a in [0.0, 0.4, 1.0] {
                                let (t, _) = dry_below(&geo, ts, rh);
                                let mut cloud = vec![0.0; 26];
                                cloud[8] = a;
                                let (st, e) = fall(
                                    (&planet, &w, &geo),
                                    &t,
                                    rh,
                                    m,
                                    &cloud,
                                    DT,
                                    EvaporationForm::IfsCy41r2,
                                );
                                assert!((0.0..=m * (1.0 + 1e-13)).contains(&e), "{e} {m}");
                                gone += usize::from(e >= m * (1.0 - 1e-13));
                                for k in 0..26 {
                                    let r = st.q[k] / w.qsat(&planet, st.t[k], geo.p[k]);
                                    assert!(
                                        r <= 1.0 + 1e-9 && st.q[k] >= 0.0,
                                        "{ts} {rh} {m} {k}: {r}"
                                    );
                                    at_bound += usize::from(rh < 0.999 && r > 0.9999);
                                }
                                let left: f64 = st.prod_rain.iter().chain(&st.prod_snow).sum();
                                assert!(left >= -1e-13 * m, "{left}");
                            }
                        }
                    }
                }
            }
        }
    }
    assert!(at_bound > 100 && gone > 100, "{at_bound} {gone}");
    // one tenth of the cell in rain: humidity stops at 0.7 + 0.3 × 0.1
    let (planet, w, geo) = (Planet::earth(), Condensable::water(), Geometry::l26());
    let t = vec![290.0; 26];
    let (st, _) = fall(
        (&planet, &w, &geo),
        &t,
        0.6,
        100.0,
        &[],
        1e6,
        EvaporationForm::IfsCy41r2,
    );
    let r = st.q[20] / w.qsat(&planet, st.t[20], geo.p[20]);
    assert!(r > 0.72 && r <= 0.73 + 1e-9, "{r}");
}

/// Saturated air, a cloudy column, air above the threshold and no rain: nothing changes, bitwise.
#[test]
fn nothing_where_nothing_can_evaporate() {
    let (planet, w, geo) = (Planet::earth(), water(), Geometry::l26());
    let (t, _) = dry_below(&geo, 290.0, 0.3);
    for (rh, m, cloud) in [
        (1.0, 1e-4, vec![]),
        (0.3, 1e-4, vec![1.0; 26]),
        (0.74, 1e-4, vec![]),
        (0.3, 0.0, vec![]),
    ] {
        let (st, e) = fall(
            (&planet, &w, &geo),
            &t,
            rh,
            m,
            &cloud,
            DT,
            EvaporationForm::IfsCy41r2,
        );
        assert_eq!((e, &st.t), (0.0, &t), "{rh} {m}");
        assert!((0..26).all(|k| st.q[k] == rh * w.qsat(&planet, t[k], geo.p[k])));
    }
}

/// Two hours of steady rain with steps of 3600 s down to 112.5 s: the total converges.
#[test]
fn step_size() {
    let (planet, w, geo) = (Planet::earth(), water(), Geometry::l26());
    let (t, _) = dry_below(&geo, 298.0, 0.4);
    let mut cloud = vec![0.0; 26];
    cloud[8] = 1.0;
    let total = |dt: f64| {
        let ctx = geo.ctx(&planet, Some(&w), dt);
        let mut st = ColumnState::new(26, 1);
        st.t.copy_from_slice(&t);
        for k in 0..26 {
            st.q[k] = 0.7 * w.qsat(&planet, t[k], geo.p[k]);
        }
        (0..(7200.0 / dt).round() as usize)
            .map(|_| {
                st.begin(dt);
                dt * pass(&ctx, &w, &mut st, 3e-3, &cloud, EvaporationForm::IfsCy41r2)
            })
            .sum::<f64>()
    };
    let r: Vec<f64> = [3600.0, 1800.0, 900.0, 450.0, 112.5].map(total).to_vec();
    eprintln!("evaporated in 2 h [kg m-2] at dt 3600, 1800, 900, 450, 112.5 s: {r:.4?}");
    assert!((r[1] / r[4] - 1.0).abs() < 0.1);
    assert!((r[3] - r[4]).abs() <= (r[1] - r[4]).abs());
}

/// Both forms beside each other (a record, printed): the share of a steady rain lost between its level (σ 0.35) and
/// the ground, in unchanging air of one temperature and 80 % humidity.
#[test]
fn beside_the_first_form() {
    let w = water();
    let mut full = vec![0.0; 26];
    full[8] = 1.0;
    let share = |ps: f64, g: f64, ts: f64, m: f64, a: &[f64], form| {
        let planet = Planet {
            gravity: g,
            ..Planet::earth()
        };
        let geo = Geometry::new(&crate::primitive::vertical::L26_HALF, ps);
        // one step short enough that the air does not change
        fall((&planet, &w, &geo), &[ts; 26], 0.8, m, a, 1e-3, form).1 / m
    };
    let (cam, ifs) = (EvaporationForm::Cam3, EvaporationForm::IfsCy41r2);
    eprintln!("lost at 1, 10, 100 mm/day");
    for ts in [255.0, 285.0, 320.0] {
        for g in [9.80616, 3.7] {
            for ps in [1e4, 1e5, 1e6] {
                let s = |f| [1.0, 10.0, 100.0].map(|m| share(ps, g, ts, m / 86400.0, &full, f));
                eprintln!(
                    "T {ts} K, g {g}, {} bar: cam3 {:.3?}, ifs_cy41r2 {:.3?}",
                    ps / 1e5,
                    s(cam),
                    s(ifs)
                );
            }
        }
    }
    let r = |f, ps| share(ps, 9.80616, 285.0, 3e-2, &full, f);
    eprintln!(
        "0.03 kg m-2 s-1, 0.1, 1, 10 bar: {:.4?} {:.4?}",
        [1e4, 1e5, 1e6].map(|p| r(cam, p)),
        [1e4, 1e5, 1e6].map(|p| r(ifs, p))
    );
    // the first form grows with the mass of the air, the drops much less
    assert!(r(cam, 1e5) > 8.0 * r(cam, 1e4));
    assert!(r(ifs, 1e5) < 4.0 * r(ifs, 1e4));
}

/// One mixed column (snow, melting, rain, cloud) whose evaporated flux per layer is held here and in
/// tools/test_rain_evap_general.py, computed there by separate code: the offline estimate and the
/// model are the same scheme.
#[test]
fn same_as_the_offline_tool() {
    let (planet, w) = (Planet::earth(), water());
    let half = [0.0, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0];
    let geo = Geometry::new(&half, 1e5);
    let t = [235.0, 245.0, 258.0, 268.0, 276.0, 283.0, 289.0, 294.0];
    let rh = [1.0, 0.6, 0.4, 0.5, 0.5, 0.6, 0.55, 0.6];
    let cloud = [0.7, 0.3, 0.0, 0.0, 0.2, 0.1, 0.0, 0.0];
    let ctx = geo.ctx(&planet, Some(&w), DT);
    let mut st = ColumnState::new(8, 1);
    st.begin(DT);
    st.t.copy_from_slice(&t);
    for k in 0..8 {
        st.q[k] = rh[k] * w.qsat(&planet, t[k], geo.p[k]);
    }
    let formed = [2e-3, 0.0, 1e-5, 0.0, 1e-5, 0.0, 0.0, 0.0];
    // as in the tool, all snow melts at once above 273.15 K
    let mut cover = Cover::default();
    let (mut r, mut s, mut got) = (0.0, 0.0, vec![]);
    for k in 0..8 {
        let (er, es) = cover.evaporate(&w, &ctx, k, (t[k], st.q[k], cloud[k]), (r, s));
        got.push(er + es);
        let ice = w.ice_fraction(t[k]);
        r += (1.0 - ice) * formed[k] - er;
        s += ice * formed[k] - es;
        if t[k] > 273.15 {
            (r, s) = (r + s, 0.0);
        }
    }
    let tool = [
        0.0,
        5.488377e-05,
        0.0002884917,
        0.0003202516,
        0.0005321086,
        0.0003352569,
        0.0003431805,
        0.0001025616,
    ];
    for k in 0..8 {
        assert!(
            (got[k] - tool[k]).abs() <= 1e-5 * tool[k] + 1e-15,
            "{k}: {got:?}"
        );
    }
}

/// With the dilute curve (`saturation = "liquid"`, q_sat = ε e_sat/p) the saturation ratio of a drop is the
/// relative humidity of the model, so that the rate vanishes where the model's air is saturated.
#[test]
fn saturation_ratio_follows_the_curve() {
    let planet = Planet::earth();
    let geo = Geometry::new(&[0.0, 0.8, 0.9, 1.0], 1e5);
    let (t, m) = (310.0, 1e-2);
    let mixed = water();
    let exact = Condensable {
        exact_q: true,
        ..Condensable::water()
    };
    for (w, dilute) in [(Condensable::water(), true), (mixed, false), (exact, false)] {
        // a step so short that no bound acts
        let ctx = geo.ctx(&planet, Some(&w), 1e-3);
        let (p, esw) = (geo.p[1], w.esat_over(SaturationOver::Liquid, t));
        let rho = p / (planet.gas_constant * t);
        for rh in [0.5, 0.95] {
            let q = rh * w.qsat(&planet, t, p);
            let eps = w.epsilon(&planet);
            let sw = if dilute {
                rh
            } else {
                q * p / (eps + (1.0 - eps) * q) / esw
            };
            // full cloud above: rain over the whole cell
            let mut cover = Cover::default();
            cover.evaporate(&w, &ctx, 0, (t, q, 1.0), (0.0, 0.0));
            let (er, _) = cover.evaporate(&w, &ctx, 1, (t, q, 0.0), (m, 0.0));
            let want = rain_rate(&w, m, sw, esw, t, p, rho) * geo.dp[1] / planet.gravity;
            assert!((er / want - 1.0).abs() < 1e-9, "{dilute} {rh}: {er} {want}");
        }
    }
}

/// Thin hot air, where e_sat passes p/2 and the curve is capped: rain over a tenth of the cell still
/// stops at the threshold humidity 0.73 of the cooled layer, not at saturation.
#[test]
fn threshold_holds_where_the_curve_is_capped() {
    let (planet, w) = (Planet::earth(), water());
    let geo = Geometry::new(&[0.0, 0.8, 0.9, 1.0], 9.5e3);
    let ctx = geo.ctx(&planet, Some(&w), DT);
    let (t, p) = (311.0, geo.p[1]);
    assert!(w.esat_over(SaturationOver::Liquid, t) > 0.5 * p);
    let q = 0.2 * w.qsat(&planet, t, p);
    let mut cover = Cover::default();
    cover.evaporate(&w, &ctx, 0, (t, q, 0.0), (0.0, 0.0));
    let (er, es) = cover.evaporate(&w, &ctx, 1, (t, q, 0.0), (1.0, 0.0));
    let e = (er + es) * planet.gravity / geo.dp[1] * DT;
    let r = (q + e) / w.qsat(&planet, t - w.latent_heat / planet.cp * e, p);
    assert!(r > 0.7 && r <= 0.73 + 1e-9, "{r}");
}

/// Just below freezing in very thin air only the curve over liquid is capped, the mixed-phase curve is not: the
/// threshold holds there too.
#[test]
fn threshold_holds_where_only_the_liquid_curve_is_capped() {
    let (planet, w, t) = (Planet::earth(), water(), 268.0);
    let half = [0.0, 0.8, 0.9, 1.0];
    let sigma = Geometry::new(&half, 1.0).p[1];
    let geo = Geometry::new(&half, 825.0 / sigma);
    let ctx = geo.ctx(&planet, Some(&w), DT);
    let p = geo.p[1];
    let slope = |s| w.saturation(s, &planet, t, p).1;
    assert_eq!(slope(SaturationOver::Liquid), 0.0);
    assert!(w.dqsat_dt(&planet, w.qsat(&planet, t, p), t, p) > 0.0);
    let q = 0.65 * w.qsat(&planet, t, p);
    let mut cover = Cover::default();
    cover.evaporate(&w, &ctx, 0, (t, q, 0.0), (0.0, 0.0));
    let (er, es) = cover.evaporate(&w, &ctx, 1, (t, q, 0.0), (1.0, 0.0));
    let e = (er + es) * planet.gravity / geo.dp[1] * DT;
    let r = (q + e) / w.qsat(&planet, t - w.latent_heat / planet.cp * e, p);
    assert!(r > 0.65 && r <= 0.73 + 1e-9, "{r}");
}
