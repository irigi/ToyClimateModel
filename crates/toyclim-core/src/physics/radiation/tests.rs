//! Offline tests 1–7 of SPEC.md §9.4.1 and the solver against the gray scheme.

use super::semigray::SemiGray;
use super::solver::{CloudOptics, Fluxes, LayerOptics};
use super::*;
use crate::physics::column::testing::Geometry;
use crate::physics::condensation::Condensable;
use crate::planet::Planet;
use crate::surface::{Tile, TileKind};

/// Deterministic pseudo-random numbers in [0, 1) (xorshift).
struct Rng(u64);
impl Rng {
    fn next(&mut self) -> f64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 >> 11) as f64 / (1u64 << 53) as f64
    }
}

/// Fixed optical properties (for the solver tests).
struct Fixed(LayerOptics, Vec<f64>);
impl Opacity for Fixed {
    fn sw_bands(&self) -> usize {
        self.0.nsw
    }
    fn lw_bands(&self) -> usize {
        self.0.nlw
    }
    fn layer_optics(&self, _: &ColumnCtx, _: &ColumnState, out: &mut LayerOptics) {
        *out = self.0.clone();
    }
    fn sw_weights(&self, _: &super::spectrum::Spectrum, out: &mut [f64]) {
        out.copy_from_slice(&self.1);
    }
    fn sw_albedo_band(&self, band: usize) -> usize {
        usize::from(band > 0)
    }
    fn lw_planck_fraction(&self, _: f64, out: &mut [f64]) {
        let n = out.len() as f64;
        out.fill(1.0 / n);
    }
}

fn random_optics(r: &mut Rng, l: usize, nsw: usize, nlw: usize, scale: f64) -> LayerOptics {
    let mut o = LayerOptics::new(l, nsw, nlw);
    for i in 0..nsw * l {
        o.sw_tau[i] = scale * r.next();
        o.sw_ssa[i] = r.next();
        o.sw_g[i] = 0.9 * r.next();
    }
    for i in 0..nlw * l {
        o.lw_tau[i] = scale * r.next();
    }
    o
}

fn ocean(ts: f64, albedo: [f64; 2]) -> SurfaceExchange {
    let mut sfc = SurfaceExchange::default();
    let mut t = Tile::new(TileKind::Ocean, 1.0, ts, f64::INFINITY, albedo[0]);
    t.albedo_bands = albedo;
    sfc.tiles.push(t);
    sfc
}

fn state(t: &[f64], q: Option<&[f64]>) -> ColumnState {
    let mut st = ColumnState::new(t.len(), usize::from(q.is_some()));
    st.begin(1800.0);
    st.t.copy_from_slice(t);
    if let Some(q) = q {
        st.q.copy_from_slice(q);
    }
    st
}

/// Run the scheme; returns (TOA net, atmospheric heating, surface net) \[W m⁻²\].
fn budget(
    scheme: &TwoStream,
    geo: &Geometry,
    st: &mut ColumnState,
    sfc: &mut SurfaceExchange,
    s0: f64,
    mu: f64,
) -> (f64, f64, f64) {
    let planet = Planet::earth();
    let mut ctx = geo.ctx(&planet, None, 1800.0);
    ctx.insolation = s0;
    ctx.cos_zenith = mu;
    let mut diag = vec![0.0; 5];
    scheme.apply(&ctx, st, sfc, &mut diag, &mut Workspace::new(st.nlev));
    let atm: f64 = (0..st.nlev)
        .map(|k| st.dt[k] * planet.cp * geo.dp[k] / planet.gravity)
        .sum();
    let sfc_net = sfc.sw_down * (1.0 - sfc.albedo()) + sfc.lw_down - sfc.lw_emission();
    (diag[2] - diag[1], atm, sfc_net)
}

/// Test 1: Energy: TOA net = atmospheric heating + surface absorption to 1e-6 W m⁻², random
/// columns with and without clouds.
#[test]
fn energy_closes_for_random_columns() {
    let mut r = Rng(0x9e37_79b9_7f4a_7c15);
    let geo = Geometry::l26();
    let l = geo.dp.len();
    for case in 0..40 {
        let (nsw, nlw) = (3, 2);
        let gas = random_optics(&mut r, l, nsw, nlw, 0.3);
        let w = [0.5, 0.3, 0.2];
        let scheme = TwoStream::new(
            Box::new(Fixed(gas.clone(), w.to_vec())),
            &super::spectrum::Spectrum::Blackbody(5772.0),
        );
        let t: Vec<f64> = (0..l).map(|_| 180.0 + 120.0 * r.next()).collect();
        let alb = [r.next(), r.next()];
        let mut sfc = ocean(250.0 + 50.0 * r.next(), alb);
        let mut st = state(&t, None);
        let s0 = 1361.0 * r.next();
        let mu = 0.05 + 0.95 * r.next();
        let (toa, atm, sn) = budget(&scheme, &geo, &mut st, &mut sfc, s0, mu);
        assert!(
            (toa - atm - sn).abs() < 1e-6,
            "case {case}: {toa} vs {atm} + {sn}"
        );
        // with clouds, through the solver directly
        let mut c = CloudOptics {
            frac: (0..l)
                .map(|_| if r.next() < 0.4 { r.next() } else { 0.0 })
                .collect(),
            optics: random_optics(&mut r, l, nsw, nlw, 5.0),
        };
        if case % 4 == 0 {
            c.frac.fill(0.0);
        }
        let planet = Planet::earth();
        let mut ctx = geo.ctx(&planet, None, 1800.0);
        ctx.insolation = s0;
        ctx.cos_zenith = mu;
        let st = state(&t, None);
        let mut f = Fluxes::default();
        scheme.fluxes(&ctx, &st, &sfc, Some(&c), &mut f);
        // shortwave: what is not reflected is absorbed (in layers + surface)
        assert!((f.sw_net[0] - (s0 - f.sw_up_top)).abs() < 1e-9 * s0.max(1.0));
        let sfc_abs: f64 = (0..nsw)
            .map(|b| f.sw_down_sfc[b] * (1.0 - alb[usize::from(b > 0)]))
            .sum();
        assert!(
            (f.sw_net[l] - sfc_abs).abs() < 1e-9 * s0.max(1.0),
            "{} {sfc_abs}",
            f.sw_net[l]
        );
        assert!(f.sw_net.iter().all(|x| *x >= -1e-9) && f.sw_up_top >= 0.0);
        for k in 0..l {
            assert!(
                f.sw_net[k] >= f.sw_net[k + 1] - 1e-9,
                "negative absorption, layer {k}"
            );
        }
    }
}

/// Test 2: A transparent atmosphere returns the surface albedo; a conservatively scattering
/// layer over a black surface conserves the flux.
#[test]
fn transparent_and_conservative_atmospheres() {
    let geo = Geometry::l26();
    let l = geo.dp.len();
    let planet = Planet::earth();
    let mut ctx = geo.ctx(&planet, None, 1800.0);
    ctx.insolation = 800.0;
    ctx.cos_zenith = 0.6;
    let st = state(&vec![250.0; l], None);
    let w = vec![0.5, 0.3, 0.2];
    let alb = [0.3, 0.5];
    let sfc = ocean(280.0, alb);
    let clear = TwoStream::new(
        Box::new(Fixed(LayerOptics::new(l, 3, 1), w.clone())),
        &super::spectrum::Spectrum::Blackbody(5772.0),
    );
    let mut f = Fluxes::default();
    clear.fluxes(&ctx, &st, &sfc, None, &mut f);
    let want = 800.0 * (0.5 * 0.3 + 0.5 * 0.5);
    assert!((f.sw_up_top - want).abs() < 1e-9, "{} {want}", f.sw_up_top);
    let mut o = LayerOptics::new(l, 3, 1);
    for k in 0..l {
        for b in 0..3 {
            o.sw_tau[b * l + k] = 0.5;
            o.sw_ssa[b * l + k] = 1.0;
            o.sw_g[b * l + k] = 0.7;
        }
    }
    let scat = TwoStream::new(
        Box::new(Fixed(o, w)),
        &super::spectrum::Spectrum::Blackbody(5772.0),
    );
    let black = ocean(280.0, [0.0, 0.0]);
    scat.fluxes(&ctx, &st, &black, None, &mut f);
    let reflected_plus_transmitted = f.sw_up_top + f.sw_down_sfc.iter().sum::<f64>();
    assert!(
        (reflected_plus_transmitted - 800.0).abs() < 1e-4,
        "{reflected_plus_transmitted}"
    );
    assert!(f.sw_up_top > 50.0 && f.sw_up_top < 750.0);
}

/// Test 3: Isothermal column at the surface temperature: OLR = σT⁴.
#[test]
fn isothermal_column_olr() {
    let geo = Geometry::l26();
    let l = geo.dp.len();
    let planet = Planet::earth();
    let ctx = geo.ctx(&planet, None, 1800.0);
    let q = vec![0.01; l];
    let st = state(&vec![260.0; l], Some(&q));
    let sfc = ocean(260.0, [0.06, 0.06]);
    let mut f = Fluxes::default();
    TwoStream::new(
        Box::<SemiGray>::default(),
        &super::spectrum::Spectrum::Blackbody(5772.0),
    )
    .fluxes(&ctx, &st, &sfc, None, &mut f);
    let b = STEFAN_BOLTZMANN * 260f64.powi(4);
    assert!((f.lw_up[0] - b).abs() < 1e-9 * b, "{} {b}", f.lw_up[0]);
    assert!(f.lw_down[l] > 0.5 * b && f.lw_down[l] < b);
}

/// The generic solver with the gray optical depths reproduces the gray scheme's
/// longwave (no sun).
#[test]
fn solver_reproduces_gray_longwave() {
    let half: Vec<f64> = (0..=20).map(|k| k as f64 / 20.0).collect();
    let geo = Geometry::new(&half, 1e5);
    let l = 20;
    let t: Vec<f64> = (0..l).map(|k| 200.0 + 4.0 * k as f64).collect();
    let planet = Planet::earth();
    let mut ctx = geo.ctx(&planet, None, 1800.0);
    ctx.lat = 0.6;
    for lat_dep in [false, true] {
        let gray = GrayRadiation {
            latitude_dependence: lat_dep,
            ..Default::default()
        };
        let mut st1 = state(&t, None);
        let mut s1 = ocean(290.0, [0.3, 0.3]);
        let mut d1 = vec![0.0; 5];
        gray.apply(&ctx, &mut st1, &mut s1, &mut d1, &mut Workspace::new(l));
        let two = TwoStream::new(
            Box::new(GrayOpacity {
                gray: GrayRadiation {
                    latitude_dependence: lat_dep,
                    ..Default::default()
                },
            }),
            &super::spectrum::Spectrum::Blackbody(5772.0),
        );
        let mut st2 = state(&t, None);
        let mut s2 = ocean(290.0, [0.3, 0.3]);
        let mut d2 = vec![0.0; 5];
        two.apply(&ctx, &mut st2, &mut s2, &mut d2, &mut Workspace::new(l));
        assert!((d1[1] - d2[1]).abs() < 1e-9, "OLR {} vs {}", d1[1], d2[1]);
        assert!((s1.lw_down - s2.lw_down).abs() < 1e-9);
        for k in 0..l {
            assert!((st1.dt[k] - st2.dt[k]).abs() < 1e-15, "level {k}");
        }
    }
}

/// The same with the Merlis & Schneider (2010) form (`lw_form`), humid, at p_s ≠ p₀.
#[test]
fn solver_reproduces_gray_longwave_merlis_schneider() {
    let half: Vec<f64> = (0..=20).map(|k| k as f64 / 20.0).collect();
    let geo = Geometry::new(&half, 0.97e5);
    let l = 20;
    let t: Vec<f64> = (0..l).map(|k| 200.0 + 4.0 * k as f64).collect();
    let q: Vec<f64> = (0..l)
        .map(|k| 0.015 * ((k as f64 + 0.5) / 20.0).powi(3))
        .collect();
    let planet = Planet::earth();
    let ctx = geo.ctx(&planet, None, 1800.0);
    let mk = || GrayRadiation {
        tau_eq: 1.2,
        f_linear: 1.0,
        tau_q: planet.gravity / 980.0,
        lw_form: super::LwForm::MerlisSchneider,
        ..Default::default()
    };
    let mut st1 = state(&t, Some(&q));
    let mut s1 = ocean(290.0, [0.3, 0.3]);
    let mut d1 = vec![0.0; 5];
    mk().apply(&ctx, &mut st1, &mut s1, &mut d1, &mut Workspace::new(l));
    let two = TwoStream::new(
        Box::new(GrayOpacity { gray: mk() }),
        &super::spectrum::Spectrum::Blackbody(5772.0),
    );
    let mut st2 = state(&t, Some(&q));
    let mut s2 = ocean(290.0, [0.3, 0.3]);
    let mut d2 = vec![0.0; 5];
    two.apply(&ctx, &mut st2, &mut s2, &mut d2, &mut Workspace::new(l));
    assert!((d1[1] - d2[1]).abs() < 1e-9, "OLR {} vs {}", d1[1], d2[1]);
    assert!((s1.lw_down - s2.lw_down).abs() < 1e-9);
    for k in 0..l {
        assert!((st1.dt[k] - st2.dt[k]).abs() < 1e-15, "level {k}");
    }
}

/// Moist-adiabatic column at surface temperature `ts` with relative humidity `rh` below a
/// 200 K isothermal stratosphere (as Koll & Cronin 2018), on L26 at 1000 hPa; the
/// humidity above the tropopause stays at its tropopause value.
pub(crate) fn moist_adiabat(geo: &Geometry, ts: f64, rh: f64) -> (Vec<f64>, Vec<f64>) {
    let planet = Planet::earth();
    let w = Condensable::water();
    let (rd, cp, lv, rv) = (planet.gas_constant, planet.cp, w.latent_heat, w.r_vapor);
    let l = geo.p.len();
    let mut t = vec![0.0; l];
    let mut q = vec![0.0; l];
    // integrate dT/dln p of the saturated pseudo-adiabat from the surface upward
    let mut tc = ts;
    let mut lp = geo.ps.ln();
    for k in (0..l).rev() {
        let target = geo.p[k].ln();
        let n = 200;
        let h = (target - lp) / n as f64;
        for _ in 0..n {
            let p = lp.exp();
            let qs = w.qsat(&planet, tc, p);
            let dt = rd * tc / cp * (1.0 + lv * qs / (rd * tc))
                / (1.0 + lv * lv * qs / (cp * rv * tc * tc));
            tc += dt * h;
            lp += h;
        }
        tc = tc.max(200.0);
        t[k] = tc;
        let qk = rh * w.qsat(&planet, tc, geo.p[k]);
        q[k] = qk;
    }
    // stratospheric humidity: the tropopause value
    let qmin = q
        .iter()
        .zip(&t)
        .filter(|(_, &tt)| tt > 200.0)
        .map(|(q, _)| *q)
        .fold(f64::INFINITY, f64::min);
    for k in 0..l {
        if t[k] <= 200.0 {
            q[k] = qmin.min(q[k]);
        }
    }
    (t, q)
}

fn olr(sg: &SemiGray, ts: f64) -> f64 {
    let geo = Geometry::l26();
    let (t, q) = moist_adiabat(&geo, ts, 0.75);
    let planet = Planet::earth();
    let ctx = geo.ctx(&planet, None, 1800.0);
    let st = state(&t, Some(&q));
    let sfc = ocean(ts, [0.06, 0.06]);
    let mut f = Fluxes::default();
    TwoStream::new(
        Box::new(sg.clone()),
        &super::spectrum::Spectrum::Blackbody(5772.0),
    )
    .fluxes(&ctx, &st, &sfc, None, &mut f);
    f.lw_up[0]
}

/// Clear-sky shortwave for the global-mean column (cos zenith 0.5, `pw` kg m⁻² of water,
/// ocean albedo): (atmospheric absorption fraction, planetary albedo).
fn sw_fractions(sg: &SemiGray, t_eff: f64, pw: f64) -> (f64, f64) {
    let geo = Geometry::l26();
    let (t, mut q) = moist_adiabat(&geo, 288.0, 0.75);
    let planet = Planet::earth();
    let col: f64 = (0..q.len())
        .map(|k| q[k] * geo.dp[k] / planet.gravity)
        .sum();
    for x in &mut q {
        *x *= pw / col;
    }
    let mut ctx = geo.ctx(&planet, None, 1800.0);
    ctx.insolation = 1000.0;
    ctx.cos_zenith = 0.5;
    let st = state(&t, Some(&q));
    let sfc = ocean(288.0, [0.06, 0.06]);
    let mut f = Fluxes::default();
    TwoStream::new(
        Box::new(sg.clone()),
        &super::spectrum::Spectrum::Blackbody(t_eff),
    )
    .fluxes(&ctx, &st, &sfc, None, &mut f);
    let atm = f.sw_net[0] - f.sw_net[q.len()];
    (atm / 1000.0, f.sw_up_top / 1000.0)
}

/// Test 4: Clear-sky OLR at 288 K (75 % RH, 400 ppm) within 8 W m⁻² of RRTMG for the same
/// column; slope 1.7–2.5 W m⁻² K⁻¹ between 265 and 300 K (SPEC.md §9.4.1 as restated by
/// the owner on 2026-11-18, open question 9).
#[test]
fn clear_sky_olr_slope_and_reference() {
    let sg = SemiGray::default();
    let o = olr(&sg, 288.0);
    let slope = (olr(&sg, 300.0) - olr(&sg, 265.0)) / 35.0;
    assert!((1.7..=2.5).contains(&slope), "dOLR/dTs = {slope}");
    // RRTMG (climlab 0.9.2) for the same column: 251.1 W m⁻², slope 1.93
    assert!((o - 251.1).abs() < 8.0, "OLR(288 K) = {o}");
}

/// Test 5: 400 → 800 ppm on the 288 K column reduces the OLR by 2.5–5 W m⁻².
#[test]
fn co2_doubling_forcing() {
    let sg = SemiGray::default();
    let d = olr(&sg, 288.0)
        - olr(
            &SemiGray {
                co2_ppm: 800.0,
                ..sg.clone()
            },
            288.0,
        );
    assert!((2.5..=5.0).contains(&d), "ΔOLR = {d}");
}

/// Little or no CO₂ (P7 humidity aborts, 2026-12-14): the clear-sky OLR never rises with added
/// CO₂, from none to 1 % by volume; from 0 to 100 ppm it is within 20 W m⁻² of RRTMG for the same
/// column (climlab 0.9.2, no ozone); from 100 ppm upwards the fitted L + κL² is kept bit for bit.
/// The limit of 20 was set after the form had been sized offline (worst −15 W m⁻², 290 K); with
/// the parabola at all amounts 0 ppm is off by −151 W m⁻² there.
#[test]
fn low_co2_is_transparent() {
    let with = |co2_ppm: f64| SemiGray {
        co2_ppm,
        ..SemiGray::default()
    };
    for ts in [230.0, 260.0, 288.0, 310.0] {
        let mut last = f64::INFINITY;
        for c in [
            0.0, 1e-9, 1e-6, 1e-3, 0.1, 1.0, 10.0, 39.0, 99.9, 100.0, 400.0, 1e4,
        ] {
            let o = olr(&with(c), ts);
            assert!(o <= last + 1e-9, "T_s {ts}, {c} ppm: {o} after {last}");
            last = o;
        }
    }
    for (c, rrtmg) in [
        (0.0, 282.16),
        (0.1, 281.20),
        (1.0, 277.69),
        (10.0, 268.58),
        (50.0, 261.14),
        (100.0, 258.11),
    ] {
        let o = olr(&with(c), 288.0);
        assert!((o - rrtmg).abs() < 20.0, "{c} ppm: {o} against {rrtmg}");
    }
    let k = SemiGray::default().lw_co2_curvature;
    for c in [100.0, 280.0, 348.0, 380.0, 400.0, 800.0, 2000.0, 1e4] {
        let l = (c / 360.0f64).ln();
        assert_eq!(with(c).co2_log().to_bits(), (l + k * l * l).to_bits());
    }
}

/// Longwave optical depths of a column (all bands, layer by layer).
fn lw_tau(sg: &SemiGray, ts: f64, rh: f64) -> Vec<f64> {
    let geo = Geometry::l26();
    let (t, q) = moist_adiabat(&geo, ts, rh);
    let planet = Planet::earth();
    let ctx = geo.ctx(&planet, None, 1800.0);
    let st = state(&t, Some(&q));
    let mut o = LayerOptics::new(q.len(), sg.sw_bands(), sg.lw_bands());
    sg.layer_optics(&ctx, &st, &mut o);
    o.lw_tau
}

/// `lw_low_co2 = "chord"` (question 390, docs/plans/longwave-low-co2.md): from 348 ppm up every
/// optical depth is today's bit for bit; below, no band of any layer loses opacity against today's
/// form or gains any as CO₂ falls, nothing jumps, and without CO₂ the vapour's own part is left
/// (up to the 0.0022 per unit of p/p₀ the window's CO₂ term is below zero at 348 ppm).
#[test]
fn chord_below_348_ppm() {
    let with = |co2_ppm: f64, on: bool| SemiGray {
        co2_ppm,
        lw_low_co2_chord: on,
        ..SemiGray::default()
    };
    for (ts, rh) in [
        (230.0, 0.0),
        (260.0, 0.75),
        (288.0, 0.0),
        (288.0, 0.75),
        (310.0, 0.9),
    ] {
        for c in [348.0, 348.0f64.next_up(), 400.0, 560.0, 800.0, 1e4, 1e6] {
            let (a, b) = (
                lw_tau(&with(c, false), ts, rh),
                lw_tau(&with(c, true), ts, rh),
            );
            assert!(a.iter().zip(&b).all(|(a, b)| a.to_bits() == b.to_bits()));
        }
        // no carbon dioxide: the vapour alone, as with the CO₂ and dry coefficients at zero
        let d = SemiGray::default();
        let vapour = SemiGray {
            lw_rest_strong: [0.0, d.lw_rest_strong[1], d.lw_rest_strong[2], 0.0],
            lw_window: [0.0, d.lw_window[1], d.lw_window[2], 0.0],
            ..with(0.0, false)
        };
        let (v, z) = (lw_tau(&vapour, ts, rh), lw_tau(&with(0.0, true), ts, rh));
        for (v, z) in v.iter().zip(&z) {
            assert!(*z <= v + 1e-12 && v - z < 0.0023, "{z} against {v}");
        }
        // the same with a CO₂ term in the weak band too (the constants of question 28 have one)
        let weak = |d: [f64; 4], on| SemiGray {
            lw_rest: d,
            ..with(0.0, on)
        };
        let [_, b, c, _] = d.lw_rest;
        let l = z.len() / 3;
        let v = lw_tau(&weak([0.0, b, c, 0.0], false), ts, rh);
        let z = lw_tau(&weak([d.lw_rest[0], b, c, 0.0089], true), ts, rh);
        for (v, z) in v[l..2 * l].iter().zip(&z[l..2 * l]) {
            assert!(*z >= v - 1e-12, "weak band: {z} under the vapour's {v}");
        }
        // downwards from the border in fine steps, then in decades to nothing
        let mut c = 348.0;
        let mut last = lw_tau(&with(c, true), ts, rh);
        while c > 0.0 {
            let next = if c > 0.25 {
                c - 0.25
            } else if c > 1e-12 {
                c / 3.0
            } else {
                0.0
            };
            let (now, old) = (
                lw_tau(&with(next, true), ts, rh),
                lw_tau(&with(next, false), ts, rh),
            );
            for ((n, l), o) in now.iter().zip(&last).zip(&old) {
                assert!(*n <= l + 1e-13, "{next} ppm: {n} after {l}");
                assert!(*n >= o - 1e-13, "{next} ppm: {n} under today's {o}");
                // no jump: the largest step seen is that of the first 0.25 ppm next to zero
                assert!(l - n < 0.02, "{next} ppm: jump from {l} to {n}");
            }
            last = now;
            c = next;
        }
    }
}

/// The same term alone, at every pressure from 0.001 Pa to 3 bar (the columns above end near 3 hPa):
/// D + lift falls or stays as CO₂ falls, is at least the chord, ends at zero (or at its value at
/// 348 ppm where that is below zero), and joins D(348 ppm) without a jump.
#[test]
fn chord_term_at_all_heights() {
    let sg = SemiGray::default();
    let f = |c: f64| {
        let with = SemiGray {
            co2_ppm: c,
            lw_low_co2_chord: true,
            ..sg.clone()
        };
        (with.co2_log(), with.chord_lift())
    };
    assert!(f(348.0).1.is_none());
    let f0 = f(348.0).0;
    for (a, d) in [
        (sg.lw_rest_strong[0], sg.lw_rest_strong[3]),
        (sg.lw_window[0], sg.lw_window[3]),
    ] {
        for i in 0..=85 {
            let p = 1e-3 * 10f64.powf(f64::from(i) * 0.1);
            let dry = a * (p / 1e5).powf(sg.lw_n);
            let d0 = dry + d * f0;
            let mut last = d0;
            for j in (0..34_800).rev() {
                let c = f64::from(j) * 0.01;
                let (fc, lift) = f(c);
                let now = dry + d * fc + lift.unwrap()(dry, d);
                assert!(now <= last + 1e-12, "{p} Pa, {c} ppm: {now} after {last}");
                assert!(
                    last - now < 0.01 * d0.max(d) + 1e-12,
                    "{p} Pa, {c} ppm: jump"
                );
                assert!(now >= d0.min(0.0) - 1e-12 && now >= d0 * c / 348.0 - 1e-12 || d0 < 0.0);
                last = now;
            }
            assert!(
                (last - d0.min(0.0)).abs() < 1e-12,
                "{p} Pa: {last} without CO2"
            );
        }
    }
}

/// The key of the same: "chord" or absent, nothing else.
#[test]
fn chord_key() {
    let get = |s: &str| crate::physics::world::semigray(&s.parse().unwrap(), 0.0);
    assert!(!get("").unwrap().lw_low_co2_chord);
    assert!(get("lw_low_co2 = \"chord\"").unwrap().lw_low_co2_chord);
    for bad in ["\"off\"", "true", "1.0"] {
        assert!(get(&format!("lw_low_co2 = {bad}")).is_err(), "{bad}");
    }
}

/// Test 6: Clear-sky shortwave, Sun, cos zenith 0.5, 25 kg m⁻² of water, ocean albedo:
/// atmospheric absorption 17–24 %, planetary albedo within 0.015 of RRTMG for the same
/// column (restated 2026-11-18, open question 9). Earth configuration: the calibrated
/// ozone on.
#[test]
fn clear_sky_shortwave_sun() {
    let (a, r) = sw_fractions(&earth_semigray(), 5772.0, 25.0);
    assert!((0.17..=0.24).contains(&a), "absorption {a}");
    // RRTMG (climlab 0.9.2) for the same column with ozone: absorption 0.214, albedo 0.107
    assert!((r - 0.107).abs() < 0.015, "albedo {r}");
}

/// Test 7: Under a 3000 K star the same column absorbs more and reflects less.
#[test]
fn red_star_absorbs_more() {
    for sg in [SemiGray::default(), earth_semigray()] {
        let (a5, r5) = sw_fractions(&sg, 5772.0, 25.0);
        let (a3, r3) = sw_fractions(&sg, 3000.0, 25.0);
        assert!(a3 > a5 && r3 < r5, "{a5} {r5} → {a3} {r3}");
    }
}

/// The Earth configuration of the semi-gray scheme (the calibrated ozone absorber on).
pub(crate) fn earth_semigray() -> SemiGray {
    SemiGray {
        ozone_tau: super::semigray::EARTH_OZONE_TAU,
        ozone_p: super::semigray::EARTH_OZONE_P,
        ..SemiGray::default()
    }
}

/// Print the numbers of tests 4–7 (`cargo test -- --ignored --nocapture radiation_report`).
#[test]
#[ignore]
fn radiation_report() {
    let sg = SemiGray::default();
    for ts in [265.0, 288.0, 300.0] {
        println!("OLR({ts}) = {:.2}", olr(&sg, ts));
    }
    let d = olr(&sg, 288.0)
        - olr(
            &SemiGray {
                co2_ppm: 800.0,
                ..sg.clone()
            },
            288.0,
        );
    println!("2xCO2 forcing {d:.2}");
    for (name, s) in [("default", sg.clone()), ("earth", earth_semigray())] {
        for te in [5772.0, 3000.0] {
            let (a, r) = sw_fractions(&s, te, 25.0);
            println!("{name} T_eff {te}: absorption {a:.3} albedo {r:.3}");
        }
    }
}

/// The optional CO₂ band (P4 question 11; Jeevanjee et al. 2021): off by default; on, the
/// Planck fractions still sum to 1, its fraction agrees with the exact fraction of
/// [ν₀ − W/2, ν₀ + W/2] (W = 2l ln(CO₂/c_ref)), the upper half comes out of the window and
/// the lower half out of the weak rest band, and a doubling reduces the OLR.
#[test]
fn co2_band() {
    let off = SemiGray::default();
    assert_eq!(off.lw_bands(), 3);
    let on = SemiGray {
        lw_co2_band: [10.2, 1.0, 50.0, 1.0],
        lw_rest_strong: [7.835, 30.93, 19261.6, 0.0],
        lw_window: [0.0, 346.4, 2046.9, 0.0],
        ..SemiGray::default()
    };
    assert_eq!(on.lw_bands(), 4);
    let mut f0 = [0.0; 3];
    let mut f = [0.0; 4];
    for t in [200.0, 250.0, 288.0, 320.0] {
        off.lw_planck_fraction(t, &mut f0);
        on.lw_planck_fraction(t, &mut f);
        assert!((f.iter().sum::<f64>() - 1.0).abs() < 1e-12, "{t}: {f:?}");
        let w = 2.0 * 10.2 * 400f64.ln();
        let frac = |a: f64, b: f64| super::planck::fraction_between(1e-2 / b, 1e-2 / a, t);
        let (up, low) = (frac(667.5, 667.5 + w / 2.0), frac(667.5 - w / 2.0, 667.5));
        assert!(
            (f0[0] - f[0] - up).abs() < 0.01 * up,
            "{t}: window {} {up}",
            f0[0] - f[0]
        );
        assert!(
            (f0[1] - f[1] - low).abs() < 0.01 * low,
            "{t}: weak {} {low}",
            f0[1] - f[1]
        );
        assert!((f0[2] - f[2]).abs() < 1e-15, "{t}: strong band changed");
        // c_win above c_ref: the core comes out of both rest bands, only the wings out of
        // the window and the weak band
        let split = SemiGray {
            lw_co2_band: [10.2, 1.0, 50.0, 100.0],
            ..on.clone()
        };
        let mut g = [0.0; 4];
        split.lw_planck_fraction(t, &mut g);
        assert!((g.iter().sum::<f64>() - 1.0).abs() < 1e-12, "{t}: {g:?}");
        let ww = 10.2 * 4f64.ln();
        let up = frac(667.5 + w / 2.0 - ww, 667.5 + w / 2.0);
        assert!(
            (f0[0] - g[0] - up).abs() < 0.01 * up,
            "{t}: wing {} {up}",
            f0[0] - g[0]
        );
        assert!(
            g[2] < f0[2] && (g[3] - f[3]).abs() < 0.02 * f[3],
            "{t}: {g:?} {f:?}"
        );
    }
    let d = olr(&on, 288.0)
        - olr(
            &SemiGray {
                co2_ppm: 800.0,
                ..on.clone()
            },
            288.0,
        );
    assert!(d > 0.5, "ΔOLR = {d}");
}

/// The second call of the CRE split (`fluxes_again`, which reuses the gas optics and the
/// clear-sky layers of the call before it on the same column) is bitwise the same as a
/// fresh call with those clouds, with and without sun and cloud-free layers.
#[test]
fn fluxes_again_is_bitwise_a_fresh_call() {
    let mut r = Rng(0x2545_f491_4f6c_dd1d);
    let geo = Geometry::l26();
    let l = geo.dp.len();
    let planet = Planet::earth();
    for case in 0..30 {
        let (nsw, nlw) = (3, 2);
        let gas = random_optics(&mut r, l, nsw, nlw, 0.3);
        let scheme = TwoStream::new(
            Box::new(Fixed(gas, vec![0.5, 0.3, 0.2])),
            &super::spectrum::Spectrum::Blackbody(5772.0),
        );
        let t: Vec<f64> = (0..l).map(|_| 180.0 + 120.0 * r.next()).collect();
        let sfc = ocean(250.0 + 50.0 * r.next(), [r.next(), r.next()]);
        let st = state(&t, None);
        let mut ctx = geo.ctx(&planet, None, 1800.0);
        ctx.insolation = if case % 3 == 0 {
            0.0
        } else {
            1361.0 * r.next()
        };
        ctx.cos_zenith = 0.05 + 0.95 * r.next();
        let optics = random_optics(&mut r, l, nsw, nlw, 5.0);
        let frac = |r: &mut Rng| -> Vec<f64> {
            (0..l)
                .map(|_| if r.next() < 0.4 { r.next() } else { 0.0 })
                .collect()
        };
        let a = CloudOptics {
            frac: frac(&mut r),
            optics: optics.clone(),
        };
        let b = CloudOptics {
            frac: frac(&mut r),
            optics,
        };
        let clouds_b = (case % 5 != 0).then_some(&b);
        let mut w = RadWork::default();
        let (mut fa, mut fb) = (Fluxes::default(), Fluxes::default());
        scheme.fluxes_with(&ctx, &st, &sfc, Some(&a), &mut fa, &mut w);
        scheme.fluxes_again(&ctx, clouds_b, &mut fb, &mut w);
        let mut fresh = Fluxes::default();
        scheme.fluxes(&ctx, &st, &sfc, clouds_b, &mut fresh);
        let bits = |f: &Fluxes| -> Vec<u64> {
            f.sw_net
                .iter()
                .chain(&f.lw_up)
                .chain(&f.lw_down)
                .chain(&f.sw_down_sfc)
                .chain([
                    &f.sw_up_top,
                    &f.cloud_cover,
                    &f.clear_sw_up_top,
                    &f.clear_olr,
                ])
                .map(|x| x.to_bits())
                .collect()
        };
        assert_eq!(bits(&fb), bits(&fresh), "case {case}");
    }
}

/// Radiation at an interval (`held.rs`): over 3 h of 15-min steps with a 1 h interval, the
/// sun rising and setting, the surface warming and its albedo changing between calls, every
/// step closes the column budget: TOA net = atmospheric heating + surface absorption, to
/// 1e-6 W m⁻². Also: calls happen once per hour, and between calls the shortwave follows the
/// incoming flux.
#[test]
fn held_radiation_closes_energy_between_calls() {
    let mut r = Rng(0x0123_4567_89ab_cdef);
    let geo = Geometry::l26();
    let l = geo.dp.len();
    let planet = Planet::earth();
    let (nsw, nlw) = (3, 2);
    let gas = random_optics(&mut r, l, nsw, nlw, 0.3);
    let mut scheme = TwoStream::new(
        Box::new(Fixed(gas, vec![0.5, 0.3, 0.2])),
        &super::spectrum::Spectrum::Blackbody(5772.0),
    );
    scheme.interval = 3600.0;
    let t: Vec<f64> = (0..l).map(|_| 190.0 + 100.0 * r.next()).collect();
    let mut sfc = ocean(285.0, [0.1, 0.2]);
    sfc.held.resize(scheme.held(l), 0.0);
    let dt = 900.0;
    let mut calls = 0;
    let mut last_flag_time = -1.0;
    for n in 0..12 {
        let time = n as f64 * dt;
        let mut st = state(&t, None);
        let mut ctx = geo.ctx(&planet, None, if n == 0 { dt } else { 2.0 * dt });
        ctx.time = time;
        // the sun rises after step 1 and sets after step 9
        let mu = if (2..10).contains(&n) {
            0.1 + 0.08 * n as f64
        } else {
            0.0
        };
        ctx.cos_zenith = mu;
        ctx.insolation = 1361.0 * mu;
        // the surface changes between calls
        sfc.tiles[0].ts = 285.0 + 0.7 * n as f64;
        sfc.tiles[0].albedo_bands = [0.1 + 0.03 * n as f64, 0.2 + 0.02 * n as f64];
        sfc.begin();
        let before = sfc.held.clone();
        let mut diag = vec![0.0; 5];
        scheme.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(l));
        if sfc.held != before {
            calls += 1;
            last_flag_time = time;
        }
        let atm: f64 = (0..l)
            .map(|k| st.dt[k] * planet.cp * geo.dp[k] / planet.gravity)
            .sum();
        let sfc_net = sfc.sw_down * (1.0 - sfc.albedo()) + sfc.lw_down - sfc.lw_emission();
        let toa = diag[2] - diag[1];
        assert!(
            (toa - (atm + sfc_net)).abs() < 1e-6,
            "step {n}: {toa} vs {atm} + {sfc_net}"
        );
        assert!((toa - sfc.toa_net).abs() < 1e-9);
        if mu > 0.0 {
            assert!(sfc.sw_down > 0.0, "step {n}: no shortwave after sunrise");
        } else {
            assert_eq!(sfc.sw_down, 0.0);
        }
    }
    // calls at 0, 1 h and 2 h
    assert_eq!(calls, 3);
    assert_eq!(last_flag_time, 7200.0);
}

/// Longwave ozone (`lw_ozone_tau`, owner decision of 2026-12-07): 0 leaves every optical depth
/// bitwise as without the key; a positive value adds window-band absorption only, placed like
/// the shortwave ozone, lowers the OLR of a moist column, keeps OLR = σT⁴ for an isothermal
/// column, and the column budget closes.
#[test]
fn lw_ozone_term() {
    let geo = Geometry::l26();
    let l = geo.dp.len();
    let planet = Planet::earth();
    let ctx = geo.ctx(&planet, None, 1800.0);
    let (t, q) = moist_adiabat(&geo, 290.0, 0.75);
    let st = state(&t, Some(&q));
    let optics = |sg: &SemiGray| {
        let mut o = LayerOptics::new(l, sg.sw_bands(), sg.lw_bands());
        sg.layer_optics(&ctx, &st, &mut o);
        o
    };
    let sw_oz = SemiGray {
        ozone_tau: super::semigray::EARTH_OZONE_TAU,
        ozone_p: super::semigray::EARTH_OZONE_P,
        ..SemiGray::default()
    };
    for base in [SemiGray::default(), sw_oz] {
        let zero = SemiGray {
            lw_ozone_tau: 0.0,
            ..base.clone()
        };
        let (a, b) = (optics(&base), optics(&zero));
        assert!(a.lw_tau == b.lw_tau && a.sw_tau == b.sw_tau && a.sw_ssa == b.sw_ssa);
        let on = SemiGray {
            lw_ozone_tau: 0.5,
            ozone_p: super::semigray::EARTH_OZONE_P,
            ..base.clone()
        };
        let (b0, c) = (
            optics(&SemiGray {
                ozone_p: super::semigray::EARTH_OZONE_P,
                ..base.clone()
            }),
            optics(&on),
        );
        // only the window band (index 0) changes, by 0.5 in the column, mostly in the stratosphere
        assert_eq!(b0.lw_tau[l..], c.lw_tau[l..]);
        assert_eq!(b0.sw_tau, c.sw_tau);
        let add: Vec<f64> = (0..l).map(|k| c.lw_tau[k] - b0.lw_tau[k]).collect();
        assert!(add.iter().all(|x| *x >= 0.0));
        assert!((add.iter().sum::<f64>() - 0.5).abs() < 1e-12);
        let strat: f64 = (0..l).filter(|&k| ctx.p[k] < 2e4).map(|k| add[k]).sum();
        assert!(strat > 0.8 * 0.5, "{strat}");
        assert!(olr(&on, 290.0) < olr(&base, 290.0) - 1.0);
    }
    // isothermal column: OLR = σT⁴ with the ozone on
    let q1 = vec![0.01; l];
    let st = state(&vec![260.0; l], Some(&q1));
    let sfc = ocean(260.0, [0.06, 0.06]);
    let mut f = Fluxes::default();
    let on = SemiGray {
        lw_ozone_tau: 0.5,
        ozone_p: super::semigray::EARTH_OZONE_P,
        ..SemiGray::default()
    };
    TwoStream::new(
        Box::new(on.clone()),
        &super::spectrum::Spectrum::Blackbody(5772.0),
    )
    .fluxes(&ctx, &st, &sfc, None, &mut f);
    let b = STEFAN_BOLTZMANN * 260f64.powi(4);
    assert!((f.lw_up[0] - b).abs() < 1e-9 * b, "{} {b}", f.lw_up[0]);
    // energy: TOA net = atmospheric heating + surface absorption
    let scheme = TwoStream::new(Box::new(on), &super::spectrum::Spectrum::Blackbody(5772.0));
    let mut st = state(&t, Some(&q));
    let mut sfc = ocean(290.0, [0.06, 0.06]);
    let (toa, atm, sn) = budget(&scheme, &geo, &mut st, &mut sfc, 800.0, 0.6);
    assert!((toa - atm - sn).abs() < 1e-6, "{toa} vs {atm} + {sn}");
}

/// The longwave ozone term's own placement (`lw_ozone_p`, `lw_ozone_width`; question 25 step
/// 3b): unset or equal to the shortwave values, bitwise the old term; set, the same column total
/// in the window band only, centred at its own pressure; the shortwave is untouched; energy
/// closes.
#[test]
fn lw_ozone_own_placement() {
    let geo = Geometry::l26();
    let l = geo.dp.len();
    let planet = Planet::earth();
    let ctx = geo.ctx(&planet, None, 1800.0);
    let (t, q) = moist_adiabat(&geo, 290.0, 0.75);
    let st = state(&t, Some(&q));
    let optics = |sg: &SemiGray| {
        let mut o = LayerOptics::new(l, sg.sw_bands(), sg.lw_bands());
        sg.layer_optics(&ctx, &st, &mut o);
        o
    };
    let base = SemiGray {
        ozone_tau: super::semigray::EARTH_OZONE_TAU,
        ozone_p: super::semigray::EARTH_OZONE_P,
        lw_ozone_tau: 0.0438,
        ..SemiGray::default()
    };
    let same = SemiGray {
        lw_ozone_p: Some(base.ozone_p),
        lw_ozone_width: Some(base.ozone_width),
        ..base.clone()
    };
    let (a, b) = (optics(&base), optics(&same));
    for (x, y) in a.lw_tau.iter().zip(&b.lw_tau) {
        assert!((x - y).abs() <= 1e-15 * x.abs().max(1e-300), "{x} {y}");
    }
    assert_eq!(a.sw_tau, b.sw_tau);
    let high = SemiGray {
        lw_ozone_p: Some(1000.0),
        lw_ozone_width: Some(0.5),
        ..base.clone()
    };
    let none = SemiGray {
        lw_ozone_tau: 0.0,
        ..base.clone()
    };
    let (c, z) = (optics(&high), optics(&none));
    assert_eq!(c.sw_tau, a.sw_tau);
    assert_eq!(c.lw_tau[l..], z.lw_tau[l..]);
    let add: Vec<f64> = (0..l).map(|k| c.lw_tau[k] - z.lw_tau[k]).collect();
    assert!(add.iter().all(|x| *x >= 0.0));
    assert!((add.iter().sum::<f64>() - 0.0438).abs() < 1e-12);
    let kmax = (0..l)
        .max_by(|&i, &j| (add[i] / geo.dp[i]).total_cmp(&(add[j] / geo.dp[j])))
        .unwrap();
    assert!(
        ctx.p[kmax] > 300.0 && ctx.p[kmax] < 3000.0,
        "{}",
        ctx.p[kmax]
    );
    let above: f64 = (0..l).filter(|&k| ctx.p[k] < 3000.0).map(|k| add[k]).sum();
    assert!(above > 0.8 * 0.0438, "{above}");
    // a placement far below the column underflows every weight: no term, never NaN
    let far = SemiGray {
        lw_ozone_p: Some(1e7),
        lw_ozone_width: Some(0.05),
        ..base.clone()
    };
    let f = optics(&far);
    assert!(f.lw_tau.iter().all(|x| x.is_finite()));
    assert_eq!(f.lw_tau, z.lw_tau);
    // the configuration rejects non-finite and degenerate placements
    for bad in [
        "lw_ozone_p = inf",
        "lw_ozone_p = 0.0",
        "lw_ozone_width = inf",
        "lw_ozone_width = 0.001",
    ] {
        let k: toml::Table = toml::from_str(bad).unwrap();
        let e = crate::physics::semigray(&k, 400.0).unwrap_err();
        assert!(e.contains("lw_ozone_p must be finite"), "{bad}: {e}");
    }
    let k: toml::Table = toml::from_str("lw_ozone_p = 7000.0\nlw_ozone_width = 0.8").unwrap();
    assert!(crate::physics::semigray(&k, 400.0).is_ok());
    let mut st = state(&t, Some(&q));
    let mut sfc = ocean(290.0, [0.06, 0.06]);
    let scheme = TwoStream::new(
        Box::new(high),
        &super::spectrum::Spectrum::Blackbody(5772.0),
    );
    let (toa, atm, sn) = budget(&scheme, &geo, &mut st, &mut sfc, 800.0, 0.6);
    assert!((toa - atm - sn).abs() < 1e-6, "{toa} vs {atm} + {sn}");
}

/// The numbers of tests 4–7 for the `[radiation]` knobs of a TOML file named by the
/// environment variable `TOYCLIM_RAD_KNOBS` (step 3a of the owner decision of 2026-12-08:
/// a refit evaluated against the P3 criteria). Run with
/// `TOYCLIM_RAD_KNOBS=<file> cargo test --release -- --ignored --nocapture radiation_report_knobs`.
#[test]
#[ignore]
fn radiation_report_knobs() {
    let Ok(path) = std::env::var("TOYCLIM_RAD_KNOBS") else {
        println!("TOYCLIM_RAD_KNOBS not set");
        return;
    };
    let k: toml::Table = toml::from_str(&std::fs::read_to_string(&path).unwrap()).unwrap();
    let sg = crate::physics::semigray(&k, 400.0).unwrap();
    let o288 = olr(&sg, 288.0);
    let slope = (olr(&sg, 300.0) - olr(&sg, 265.0)) / 35.0;
    let d2 = o288
        - olr(
            &SemiGray {
                co2_ppm: 800.0,
                ..sg.clone()
            },
            288.0,
        );
    println!("knobs {path}");
    println!(
        "test 4: OLR(288) {o288:.2} (RRTMG 251.1, within 8), slope 265-300 K {slope:.3} (1.7-2.5)"
    );
    println!("test 5: 2xCO2 dOLR {d2:.2} (2.5-5)");
    let earth = SemiGray {
        ozone_tau: super::semigray::EARTH_OZONE_TAU,
        ozone_p: super::semigray::EARTH_OZONE_P,
        ..sg.clone()
    };
    let (a, r) = sw_fractions(&earth, 5772.0, 25.0);
    println!("test 6: absorption {a:.3} (0.17-0.24), albedo {r:.3} (RRTMG 0.107 +- 0.015)");
    for (name, s) in [("no ozone", sg.clone()), ("earth", earth)] {
        let (a5, r5) = sw_fractions(&s, 5772.0, 25.0);
        let (a3, r3) = sw_fractions(&s, 3000.0, 25.0);
        println!(
            "test 7 ({name}): 5772 K {a5:.3}/{r5:.3} -> 3000 K {a3:.3}/{r3:.3}: {}",
            a3 > a5 && r3 < r5
        );
    }
}

/// `lw_n_window` (step 3b form option): unset or equal to `lw_n` leaves the OLR bitwise
/// unchanged; a larger exponent makes the window more transparent aloft (higher OLR).
#[test]
fn lw_n_window_option() {
    let sg = SemiGray::default();
    let o = olr(&sg, 288.0);
    let same = SemiGray {
        lw_n_window: Some(sg.lw_n),
        ..sg.clone()
    };
    assert_eq!(olr(&same, 288.0).to_bits(), o.to_bits());
    let steeper = SemiGray {
        lw_n_window: Some(sg.lw_n + 0.5),
        ..sg.clone()
    };
    assert!(olr(&steeper, 288.0) > o);
}

/// The longwave package of question 26 (`lw_co2_strat`, `lw_ozone_band`): band counts and
/// Planck fractions, the zero-amount limits, the isothermal limit and energy closure.
#[test]
fn lw_package_options() {
    let geo = Geometry::l26();
    let l = geo.dp.len();
    let planet = Planet::earth();
    let ctx = geo.ctx(&planet, None, 1800.0);
    let (t, q) = moist_adiabat(&geo, 290.0, 0.75);
    let st = state(&t, Some(&q));
    let base = SemiGray {
        ozone_tau: super::semigray::EARTH_OZONE_TAU,
        ozone_p: super::semigray::EARTH_OZONE_P,
        lw_n_window: Some(0.33),
        ..SemiGray::default()
    };
    let pkg = SemiGray {
        lw_co2_strat: Some([10.2, 50.0, 800.0]),
        lw_ozone_band: Some([0.5, 5.0, 0.03]),
        ..base.clone()
    };
    // off: three bands; on: three CO₂ sub-bands and two ozone sub-bands
    assert_eq!(base.lw_bands(), 3);
    assert_eq!(pkg.lw_bands(), 8);
    // Planck fractions: non-negative, sum 1, the window and rest only lose flux
    for tk in [120.0, 200.0, 250.0, 300.0, 330.0, 1200.0] {
        let (mut a, mut b) = (vec![0.0; 3], vec![0.0; 8]);
        base.lw_planck_fraction(tk, &mut a);
        pkg.lw_planck_fraction(tk, &mut b);
        assert!(b.iter().all(|x| *x >= 0.0), "{tk}: {b:?}");
        assert!((b.iter().sum::<f64>() - 1.0).abs() < 1e-12, "{tk}: {b:?}");
        assert!(b[0] <= a[0] && b[1] <= a[1] && b[2] <= a[2]);
        // the ozone band is 980-1080 cm⁻¹ of the window; the CO₂ sub-bands 621-713 cm⁻¹
        let o3 = crate::physics::radiation::planck::fraction_between(
            1.0 / 108_000.0,
            1.0 / 98_000.0,
            tk,
        );
        assert!((b[6] + b[7] - o3).abs() < 1e-6, "{tk}");
        assert!((a[0] - b[0] - o3).abs() < 1e-6, "{tk}");
    }
    let optics = |sg: &SemiGray, st: &ColumnState| {
        let mut o = LayerOptics::new(l, sg.sw_bands(), sg.lw_bands());
        sg.layer_optics(&ctx, st, &mut o);
        o
    };
    let (a, b) = (optics(&base, &st), optics(&pkg, &st));
    assert_eq!(a.sw_tau, b.sw_tau);
    assert_eq!(a.lw_tau[..3 * l], b.lw_tau[..3 * l]);
    // CO₂ sub-bands: the weak band's opacity plus a CO₂ part decreasing outward
    for k in 0..l {
        let (c0, c1, c2) = (
            b.lw_tau[3 * l + k],
            b.lw_tau[4 * l + k],
            b.lw_tau[5 * l + k],
        );
        assert!(c0 > c1 && c1 > c2 && c2 > a.lw_tau[l + k], "{k}");
    }
    // no CO₂: the sub-bands carry exactly the weak band's opacity
    let no_co2 = SemiGray {
        co2_ppm: 0.0,
        ..pkg.clone()
    };
    let c = optics(&no_co2, &st);
    for j in 3..6 {
        assert_eq!(c.lw_tau[j * l..(j + 1) * l], c.lw_tau[l..2 * l]);
    }
    // no ozone in the band: both sub-bands carry the window's opacity, and the fluxes equal
    // those of the package without the band (the flux is only split)
    let no_o3 = SemiGray {
        lw_ozone_band: Some([0.5, 0.0, 0.0]),
        ..pkg.clone()
    };
    let d = optics(&no_o3, &st);
    assert_eq!(d.lw_tau[6 * l..7 * l], d.lw_tau[..l]);
    assert_eq!(d.lw_tau[7 * l..8 * l], d.lw_tau[..l]);
    let only_co2 = SemiGray {
        lw_ozone_band: None,
        ..pkg.clone()
    };
    let sfc = ocean(290.0, [0.06, 0.06]);
    let lw = |sg: &SemiGray| {
        let mut f = Fluxes::default();
        TwoStream::new(
            Box::new(sg.clone()),
            &super::spectrum::Spectrum::Blackbody(5772.0),
        )
        .fluxes(&ctx, &st, &sfc, None, &mut f);
        f
    };
    let (f1, f2) = (lw(&no_o3), lw(&only_co2));
    for k in 0..=l {
        assert!((f1.lw_up[k] - f2.lw_up[k]).abs() < 1e-9, "{k}");
        assert!((f1.lw_down[k] - f2.lw_down[k]).abs() < 1e-9, "{k}");
    }
    // the package cools 10-40 hPa more than the base (the stratospheric CO₂ emission)
    let (fa, fb) = (lw(&base), lw(&pkg));
    let heat = |f: &Fluxes, k: usize| {
        let net = |i: usize| f.lw_down[i] - f.lw_up[i];
        (net(k) - net(k + 1)) * planet.gravity / (planet.cp * geo.dp[k]) * 86400.0
    };
    for k in 0..l {
        if ctx.p[k] > 1000.0 && ctx.p[k] < 4000.0 {
            assert!(
                heat(&fb, k) < heat(&fa, k) - 0.3,
                "{}: {} {}",
                ctx.p[k],
                heat(&fb, k),
                heat(&fa, k)
            );
        }
    }
    // isothermal column at the surface temperature: OLR = σT⁴
    let iso = state(&vec![260.0; l], Some(&vec![0.01; l]));
    let sfc_iso = ocean(260.0, [0.06, 0.06]);
    let mut f = Fluxes::default();
    TwoStream::new(
        Box::new(pkg.clone()),
        &super::spectrum::Spectrum::Blackbody(5772.0),
    )
    .fluxes(&ctx, &iso, &sfc_iso, None, &mut f);
    let bb = STEFAN_BOLTZMANN * 260f64.powi(4);
    assert!((f.lw_up[0] - bb).abs() < 1e-9 * bb, "{} {bb}", f.lw_up[0]);
    // energy: TOA net = atmospheric heating + surface net (Sun, with the package)
    let mut st2 = state(&t, Some(&q));
    let mut sfc2 = ocean(290.0, [0.06, 0.06]);
    let scheme = TwoStream::new(Box::new(pkg), &super::spectrum::Spectrum::Blackbody(5772.0));
    let (toa, atm, sn) = budget(&scheme, &geo, &mut st2, &mut sfc2, 800.0, 0.6);
    assert!((toa - atm - sn).abs() < 1e-6, "{toa} vs {atm} + {sn}");
}

/// The Earth-composition aerosol option (owner decision of 2026-12-09, ruling 4): neutral when
/// off, the column optical depths distributed exactly, more reflection and less sunlight at the
/// surface, isothermal limit, energy closure.
#[test]
fn aerosol_option() {
    let geo = Geometry::l26();
    let l = geo.dp.len();
    let planet = Planet::earth();
    let ctx = geo.ctx(&planet, None, 1800.0);
    let (t, q) = moist_adiabat(&geo, 290.0, 0.75);
    let st = state(&t, Some(&q));
    let base = SemiGray {
        ozone_tau: super::semigray::EARTH_OZONE_TAU,
        ozone_p: super::semigray::EARTH_OZONE_P,
        lw_ozone_band: Some([0.5, 5.0, 0.03]),
        ..SemiGray::default()
    };
    // off: other aerosol knobs set, both optical depths 0 -> identical optics
    let off = SemiGray {
        aerosol_ssa: [0.9, 0.95],
        aerosol_g: [0.7, 0.7],
        aerosol_exp: 2.0,
        ..base.clone()
    };
    let aer = SemiGray {
        aerosol_tau: [0.1346, 0.0809],
        aerosol_ssa: [0.9176, 0.9566],
        aerosol_g: [0.7136, 0.6942],
        aerosol_lw_tau: 0.02,
        aerosol_exp: 3.19,
        ..base.clone()
    };
    let optics = |sg: &SemiGray| {
        let mut o = LayerOptics::new(l, sg.sw_bands(), sg.lw_bands());
        sg.layer_optics(&ctx, &st, &mut o);
        o
    };
    let (a, b, c) = (optics(&base), optics(&off), optics(&aer));
    assert_eq!(a.sw_tau, b.sw_tau);
    assert_eq!(a.sw_ssa, b.sw_ssa);
    assert_eq!(a.sw_g, b.sw_g);
    assert_eq!(a.lw_tau, b.lw_tau);
    // column totals: τ per band group, the window and both ozone sub-bands; nothing else
    let col = |o: &LayerOptics, band: usize, v: &dyn Fn(&LayerOptics, usize) -> f64| {
        (0..l).map(|k| v(o, band * l + k)).sum::<f64>()
    };
    let tau = |o: &LayerOptics, i: usize| o.sw_tau[i];
    for (band, want) in [(0, 0.1346), (1, 0.0809), (2, 0.0809)] {
        let d = col(&c, band, &tau) - col(&a, band, &tau);
        assert!((d - want).abs() < 1e-12, "{band}: {d}");
        // the aerosol's scattering optical depth: τ ω added
        let sca = |o: &LayerOptics, i: usize| o.sw_tau[i] * o.sw_ssa[i];
        let ds = col(&c, band, &sca) - col(&a, band, &sca);
        let w = if band == 0 {
            0.1346 * 0.9176
        } else {
            0.0809 * 0.9566
        };
        assert!((ds - w).abs() < 1e-12, "{band}: {ds}");
    }
    for k in 0..l {
        for i in [k, l + k, 2 * l + k] {
            assert!((0.0..=1.0).contains(&c.sw_ssa[i]) && (0.0..=1.0).contains(&c.sw_g[i]));
        }
    }
    let ltau = |o: &LayerOptics, i: usize| o.lw_tau[i];
    let nb = aer.lw_bands();
    for band in 0..nb {
        let d = col(&c, band, &ltau) - col(&a, band, &ltau);
        let want = if band == 0 || band >= nb - 2 {
            0.02
        } else {
            0.0
        };
        assert!((d - want).abs() < 1e-12, "lw {band}: {d}");
    }
    // the profile: the share below each half level is 1 − σ^(m+1) (about 79 % below 3 km,
    // σ 0.70; MACv2 Table 3 gives 82 %)
    for h in 1..l {
        let low: f64 = (h..l).map(|k| c.sw_tau[k] - a.sw_tau[k]).sum();
        let want = 0.1346 * (1.0 - ctx.sigma_half[h].powf(4.19));
        assert!((low - want).abs() < 1e-12, "{h}: {low} {want}");
    }
    // with the Sun: less shortwave reaches the surface, the TOA net shortwave falls over a
    // dark ocean, and the energy closes
    let run = |sg: &SemiGray| {
        let mut s = state(&t, Some(&q));
        let mut sfc = ocean(290.0, [0.06, 0.06]);
        let scheme = TwoStream::new(
            Box::new(sg.clone()),
            &super::spectrum::Spectrum::Blackbody(5772.0),
        );
        let r = budget(&scheme, &geo, &mut s, &mut sfc, 1000.0, 0.6);
        (r, sfc.sw_down)
    };
    let ((toa0, _, _), sw0) = run(&base);
    let ((toa1, atm1, sn1), sw1) = run(&aer);
    assert!((toa1 - atm1 - sn1).abs() < 1e-6, "{toa1} vs {atm1} + {sn1}");
    assert!(sw1 < sw0 - 5.0, "{sw1} {sw0}");
    assert!(toa1 < toa0, "{toa1} {toa0}");
    // isothermal column at the surface temperature: OLR = σT⁴
    let iso = state(&vec![260.0; l], Some(&vec![0.01; l]));
    let sfc_iso = ocean(260.0, [0.06, 0.06]);
    let mut f = Fluxes::default();
    TwoStream::new(Box::new(aer), &super::spectrum::Spectrum::Blackbody(5772.0))
        .fluxes(&ctx, &iso, &sfc_iso, None, &mut f);
    let bb = STEFAN_BOLTZMANN * 260f64.powi(4);
    assert!((f.lw_up[0] - bb).abs() < 1e-9 * bb, "{} {bb}", f.lw_up[0]);
}
