//! Column tests of the drying bare soil: the pass rule of docs/plans/land-soil-resistance.md,
//! sections 7 and 10 (written down before this code). A (bitwise off) is `scripts/regress`; D needs
//! the Bushland files (`tools/bare_soil_forcing.py`) and is `#[ignore]`d.

use super::*;
use crate::physics::boundary_layer::{step_under_weather, Weather};
use crate::physics::driver::Exchange as X;
use crate::physics::surface_flux::ExchangeParams;
use crate::surface::{Surface, SurfaceParams, Tile, TileKind, SLOT_LAND};
use std::f64::consts::TAU;

const DAY: f64 = 86400.0;

fn water() -> Condensable {
    Condensable {
        ifs_mixed: true,
        ..Condensable::water()
    }
}

/// One land point under prescribed weather.
#[derive(Clone)]
struct Column {
    sfc: Surface,
    planet: Planet,
    cond: Condensable,
    ex: ExchangeParams,
    /// Prescribed C_H in place of the model's (diagnosis of D0).
    ch: Option<f64>,
    /// Largest energy \[W m⁻²\] and water \[kg m⁻² s⁻¹\] residual so far.
    residual: [f64; 2],
    runoff: f64,
}

impl Column {
    /// Bucket water `w`; `bare`: the drying layer with this bare share and top store, else Manabe.
    fn new(t: f64, w: f64, bare: Option<(DryingParams, f64, f64)>) -> Self {
        let params = SurfaceParams {
            soil: crate::surface::soil::SoilColumn::layered(2.0e6, 1.0, Some(TAU / DAY)),
            ..Default::default()
        };
        let mut sfc = Surface::aquaplanet(params, vec![t]);
        sfc.set_land(&[1.0], 0.0);
        sfc.bucket[0] = w;
        sfc.land_z0[0] = 0.004; // the vegetation's bare ground, z0_bare
        sfc.drying = bare.map(|(params, b, m)| DryingLayer {
            params,
            bare: vec![b],
            top: vec![m],
        });
        Column {
            sfc,
            planet: Planet::earth(),
            cond: water(),
            ex: ExchangeParams::default(),
            ch: None,
            residual: [0.0; 2],
            runoff: 0.0,
        }
    }

    fn top(&self) -> f64 {
        self.sfc.drying.as_ref().map_or(0.0, |d| d.top[0])
    }

    /// One step with `rain` and `snow` \[kg m⁻² s⁻¹\]; `albedo`: of the snow-free ground. Returns the
    /// evaporation \[kg m⁻² s⁻¹\].
    fn step(&mut self, w: &Weather, rain: f64, snow: f64, dt: f64) -> f64 {
        let (e0, w0) = (self.sfc.energy(0), self.sfc.water(0));
        let mut tiles = Vec::new();
        self.sfc.tiles_at(0, dt, &mut tiles);
        let t = &mut tiles[0];
        let (_, net) = step_under_weather(&self.ex, &self.planet, &self.cond, t, w, dt, self.ch);
        let mut ex = [0.0; X::N];
        ex[X::TS + SLOT_LAND] = t.ts_new;
        ex[X::GROUND + SLOT_LAND] = t.ground;
        ex[X::TEVAP + SLOT_LAND] = t.evap;
        ex[X::MELT + SLOT_LAND] = t.melt;
        if let Some(b) = &t.bare {
            ex[X::SHARE_SNOW] = b.share_snow;
            ex[X::SHARE_TOP] = b.share_top;
        }
        ex[X::RAIN] = rain;
        ex[X::SNOW] = snow;
        self.sfc.apply_physics(&ex, 1.0, dt);
        let f = &self.sfc.fluxes;
        let lf = self.sfc.params.lf;
        let de = (self.sfc.energy(0) - e0) / dt - (net - lf * snow + f.ice_cap[0]);
        let dw = (self.sfc.water(0) - w0) / dt - (rain + snow - t.evap - f.runoff[0]);
        self.residual[0] = self.residual[0].max(de.abs());
        self.residual[1] = self.residual[1].max(dw.abs());
        self.runoff += f.runoff[0] * dt;
        if let Some(d) = &self.sfc.drying {
            let (m, w) = (d.top[0], self.sfc.bucket[0]);
            assert!(m >= 0.0 && m <= d.params.tew.min(w), "m = {m}, W = {w}");
        }
        assert!(self.sfc.bucket[0] >= 0.0, "W = {}", self.sfc.bucket[0]);
        t.evap
    }
}

/// A day of clear weather: mean temperature `t` with ± `a`, relative humidity `rh` at the mean.
fn clear_day(time: f64, t: f64, a: f64, rh: f64, sun: f64) -> Weather {
    let (planet, c) = (Planet::earth(), water());
    let ps = 1.0e5;
    let h = (TAU * (time / DAY - 0.5)).cos();
    Weather {
        t: t + a * (TAU * (time / DAY - 0.6)).cos(),
        q: rh * c.qsat(&planet, t, ps),
        wind: 3.0,
        ps,
        sw: sun * h.max(0.0),
        lw: 0.8 * STEFAN_BOLTZMANN * t.powi(4),
        z: 2.0,
    }
}

fn soil(bare: f64, m: f64) -> Option<(DryingParams, f64, f64)> {
    Some((DryingParams::default(), bare, m))
}

/// B: water and energy through wet, drying, exhausted, snow, melt, frost and dew, for a bare, a
/// half-covered and a covered cell and three time steps.
#[test]
fn b_budgets_close_in_all_states() {
    let mut seen = [false; 6]; // dew, exhausted, snow, melt, frost, dry layer
    for bare in [1.0, 0.5, 0.0] {
        for dt in [900.0, 1800.0, 3600.0] {
            let mut c = Column::new(290.0, 5.0, soil(bare, 0.0));
            for i in 0..(120.0 * DAY / dt) as usize {
                let time = i as f64 * dt;
                let day = time / DAY;
                // dry until the bucket is empty, 250 mm of rain in 5 days (the bucket runs over),
                // 35 dry days, a dull cold spell with snow, melt, warm moist air
                let (t, a, rh) = match day {
                    d if d < 60.0 => (303.0, 8.0, 0.3),
                    d if d < 80.0 => (262.0, 4.0, 0.9),
                    d if d < 95.0 => (281.0, 5.0, 0.8),
                    _ => (293.0, 9.0, 0.97),
                };
                let sun = if (60.0..80.0).contains(&day) {
                    100.0
                } else {
                    700.0
                };
                let wx = clear_day(time, t, a, rh, sun);
                let rain = if (20.0..25.0).contains(&day) {
                    50.0 / DAY
                } else {
                    0.0
                };
                let snow = if (60.0..70.0).contains(&day) {
                    10.0 / DAY
                } else {
                    0.0
                };
                let s0 = c.sfc.snow[0];
                let e = c.step(&wx, rain, snow, dt);
                let s1 = c.sfc.snow[0];
                seen[0] |= e < 0.0 && s1 == 0.0;
                seen[1] |= c.sfc.bucket[0] < 0.1;
                seen[2] |= s1 > 20.0;
                seen[3] |= s1 < s0 && day > 80.0;
                seen[4] |= e < 0.0 && s1 > 0.0;
                seen[5] |= c.top() < 0.01 && bare > 0.0 && c.sfc.bucket[0] > 5.0;
            }
            eprintln!(
                "B: bare {bare}, dt {dt}: residuals {:.2e} W/m2, {:.2e} kg/m2/s, W {:.2}, m {:.2}, runoff {:.1}",
                c.residual[0], c.residual[1], c.sfc.bucket[0], c.top(), c.runoff
            );
            assert!(c.residual[0] <= 1e-6 && c.residual[1] <= 1e-9);
            assert!(c.runoff > 0.0);
        }
    }
    assert_eq!(seen, [true; 6], "a state was not reached");
}

/// B: six days of drying after a wetting, 15 min against 1 h steps within 2 %. In strong sun the store
/// is empty by then, so weaker suns are run too.
#[test]
fn b_time_step() {
    for sun in [150.0, 400.0, 800.0] {
        let six = |dt: f64| {
            let mut c = Column::new(295.0, 60.0, soil(1.0, 20.0));
            let mut sum = 0.0;
            for i in 0..(6.0 * DAY / dt) as usize {
                let w = clear_day((i as f64 + 0.5) * dt, 295.0, 8.0, 0.5, sun);
                sum += c.step(&w, 0.0, 0.0, dt) * dt;
            }
            sum
        };
        let (a, b) = (six(900.0), six(3600.0));
        let d = b / a - 1.0;
        eprintln!("B: sun {sun}: six days {a:.3} mm at 15 min, {b:.3} mm at 1 h: {d:+.4}");
        assert!(d.abs() <= 0.02);
    }
}

/// B: the sun can turn dew into evaporation within one step. What then leaves an empty top store
/// must be the dry soil's rate and not that of a wet surface (found by the Bushland weather: m =
/// −0.002). And dew itself is taken up as by a wet surface, whatever the store holds.
#[test]
fn b_dew_is_decided_by_the_flux() {
    let cond = water();
    let ts = 285.0;
    let mut w = clear_day(0.0, ts + 1.0, 0.0, 0.5, 0.0);
    w.q = 1.02 * cond.qsat(&Planet::earth(), ts, w.ps); // the skin starts below the dew point
    w.sw = 900.0;
    let mut c = Column::new(ts, 75.0, soil(1.0, 0.0));
    let e = c.step(&w, 0.0, 0.0, 900.0) * DAY;
    assert!(e > 0.0 && e < 0.5, "{e} mm/day from dry soil");
    assert_eq!(c.top(), 0.0);
    w.sw = 0.0;
    let dew = |m: f64| Column::new(ts, 75.0, soil(1.0, m)).step(&w, 0.0, 0.0, 900.0);
    assert!(dew(0.0) < 0.0);
    assert!((dew(0.0) / dew(20.0) - 1.0).abs() < 0.01);
    // ground without any water: β is 0 before the dew is seen
    let mut dry = Column::new(ts, 0.0, soil(1.0, 0.0));
    let e = dry.step(&w, 0.0, 0.0, 900.0);
    assert!((e / dew(20.0) - 1.0).abs() < 0.01, "dew on dry ground: {e}");
    assert!((dry.sfc.bucket[0] + e * 900.0).abs() < 1e-12);
    let mut sunny = w;
    sunny.sw = 900.0;
    let e = Column::new(ts, 0.0, soil(1.0, 0.0)).step(&sunny, 0.0, 0.0, 900.0);
    assert_eq!(e, 0.0);
}

/// B: the smallest store the keys allow is not overdrawn by hourly steps in strong sun.
#[test]
fn b_the_smallest_store_is_not_overdrawn() {
    let p = DryingParams {
        tew: 5.0,
        rew: 2.0,
        ..DryingParams::default()
    };
    assert!(p.check(150.0).is_ok());
    assert!(DryingParams { rew: 4.9, ..p }.check(150.0).is_err());
    let mut c = Column::new(300.0, 3.01, Some((p, 1.0, 3.01)));
    for i in 0..240 {
        let w = clear_day((i as f64 + 12.0) * 3600.0, 300.0, 8.0, 0.2, 900.0);
        c.step(&w, 0.0, 0.0, 3600.0); // asserts 0 ≤ m ≤ W
    }
    assert!(c.residual[0] <= 1e-6 && c.residual[1] <= 1e-9);
}

/// B: the coupled single column (surface solve, implicit air, rain of the model) closes too.
#[test]
fn b_coupled_column_closes() {
    use crate::config::Config;
    let base = include_str!("../../../../cases/scm/dry_land_diurnal.toml");
    let moist = base.replace(
        "[convection]\nscheme = \"dry\"",
        "[convection]\nscheme = \"sbm\"\n\n[moisture]\ncondensable = \"water\"",
    );
    assert_ne!(base, moist);
    for (snow, m) in [(0.0, 15.0), (0.0, 0.0), (3.0, 5.0)] {
        let mut s = crate::scm::Scm::from_config(&Config::parse(&moist).unwrap()).unwrap();
        s.surface.bucket[0] = 40.0;
        s.surface.snow[0] = snow;
        s.surface.drying = Some(DryingLayer {
            params: DryingParams::default(),
            bare: vec![0.7],
            top: vec![m],
        });
        let (mut e, mut w) = (0.0f64, 0.0f64);
        let n = (20.0 * DAY / s.settings.dt) as usize;
        for _ in 0..n {
            let r = s.step();
            e = e.max(r.energy_residual.abs());
            w = w.max(r.water_residual.abs());
            let top = s.surface.drying.as_ref().unwrap().top[0];
            assert!(top >= 0.0 && top <= s.surface.bucket[0].min(20.0));
        }
        eprintln!("B: coupled column, snow {snow}, m {m}: residuals {e:.2e} W/m2, {w:.2e} kg/m2/s");
        assert!(e <= 1e-6 && w <= 1e-9);
    }
}

/// The keys: off by default, the bare share required and checked, vegetation and dry models refused.
#[test]
fn keys_are_checked() {
    use crate::config::Config;
    let case = |land: &str, tail: &str| {
        let t = format!(
            r#"
schema = 2
model = "primitive"
truncation = 21
levels = 10
dt = "30min"
length = "1hour"
output_every = "1hour"
initial_condition = {{ case = "jw06", perturbed = true }}
[planet]
preset = "earth"
[radiation]
scheme = "gray"
[boundary_layer]
scheme = "kprofile"
[surface]
geography = "all_land"
[surface.land]
{land}
{tail}
"#
        );
        Config::parse(&t)
            .map_err(|e| e.to_string())
            .and_then(|c| crate::primitive::setup::from_config(&c))
    };
    let water = "[moisture]\ncondensable = \"water\"";
    let on = "soil_evaporation = \"drying_layer\"";
    assert!(case("", water).unwrap().surface.unwrap().drying.is_none());
    assert!(case("soil_evaporation = \"bucket\"", water)
        .unwrap()
        .surface
        .unwrap()
        .drying
        .is_none());
    let m = case(
        &format!("{on}\nbare_fraction = 1\nevaporable_water = 15.0"),
        water,
    )
    .unwrap();
    let d = m.surface.unwrap().drying.unwrap();
    assert_eq!(
        (d.params.tew, d.params.rew, d.bare[0], d.top[0]),
        (15.0, 9.0, 1.0, 15.0)
    );
    for (land, tail, say) in [
        (on.to_string(), water, "needs bare_fraction"),
        (format!("{on}\nbare_fraction = 1.5"), water, "[0, 1]"),
        (
            format!("{on}\nbare_fraction = \"/no/such.npy\""),
            water,
            "no/such",
        ),
        (
            format!("{on}\nbare_fraction = 1.0\nevaporable_water = 5.0"),
            water,
            "readily_evaporable",
        ),
        (format!("{on}\nbare_fraction = 1.0"), "", "[moisture]"),
        ("bare_fraction = 1.0".into(), water, "need soil_evaporation"),
        ("soil_evaporation = \"mud\"".into(), water, "mud"),
    ] {
        let e = case(&land, tail)
            .err()
            .unwrap_or_else(|| panic!("accepted: {land}"));
        assert!(e.contains(say), "{e}");
    }
}

/// The top store is in the restart only with the key on, comes back bit for bit, and starts from the
/// bucket where the restart has none.
#[test]
fn restart_of_the_top_store() {
    let mut a = Column::new(290.0, 30.0, soil(1.0, 7.123_456_789)).sfc;
    let arrays = a.restart_arrays();
    a.drying.as_mut().unwrap().top[0] = 0.0;
    a.load_restart(&arrays).unwrap();
    assert_eq!(a.drying.as_ref().unwrap().top[0], 7.123_456_789);
    for (w, m) in [(30.0, 20.0), (4.0, 4.0)] {
        let off = Column::new(290.0, w, None).sfc.restart_arrays();
        assert!(!off.iter().any(|(n, _)| n == "grid_soil_top"));
        a.load_restart(&off).unwrap();
        assert_eq!(a.drying.as_ref().unwrap().top[0], m);
    }
}

/// C1: the store alone returns FAO-56 Example 31, evaporation K_e ET_o of ten days, 0.05 mm.
#[test]
fn c1_fao56_example_31() {
    let fao = [4.73, 4.73, 4.53, 2.59, 1.47, 0.84, 0.48, 0.27, 0.16, 0.09];
    let mut d = DryingLayer {
        params: DryingParams::default(),
        bare: vec![1.0],
        top: vec![20.0],
    };
    for (i, x) in fao.iter().enumerate() {
        let e = d.params.wetness(d.top[0]) * 1.05 * 4.5;
        d.advance(0, e, 0.0, 150.0);
        eprintln!("C1: day {}: {e:.3} mm, FAO-56 {x}", i + 1);
        assert!((e - x).abs() <= 0.05);
    }
}

/// A tile without ground heat and with almost no heat capacity.
fn thin_tile(t: f64, params: DryingParams, m: f64) -> Tile {
    let mut s = Tile::new(TileKind::Land, 1.0, t, 1.0, 0.2);
    s.z0 = 0.004;
    s.bare = Some(BareTile {
        params,
        snow: 0.0,
        bare: 1.0,
        beta_cover: 1.0,
        top: m,
        bucket: 1e6,
        lf: 0.0,
        dew: false,
        share_snow: 0.0,
        share_top: 0.0,
    });
    s
}

/// C2: at the same available energy evaporation is K times the potential evaporation, 0.03.
#[test]
fn c2_fraction_of_potential_evaporation() {
    let (planet, cond, ex) = (Planet::earth(), water(), ExchangeParams::default());
    let dry = DryingParams {
        diffusivity: 1e-30, // vapour path off
        ..Default::default()
    };
    let mut worst: f64 = 0.0;
    for tc in [10.0, 20.0, 30.0] {
        let mut w = clear_day(0.0, tc + 273.15, 0.0, 0.5, 0.0);
        w.sw = 600.0;
        let steady = |m: f64, ch: Option<f64>| {
            let mut t = thin_tile(w.t, dry, m);
            let mut out = (0.0, 0.0);
            for _ in 0..400 {
                let (chv, _) = step_under_weather(&ex, &planet, &cond, &mut t, &w, 900.0, ch);
                t.ts = 0.5 * (t.ts + t.ts_new);
                out = (t.evap, chv);
            }
            assert!((t.ts - t.ts_new).abs() < 1e-6);
            (out, t.ts)
        };
        for k in [0.25, 0.5, 0.75] {
            let m = k * (dry.tew - dry.rew);
            let ch = 0.004;
            let ((e, _), ts) = steady(m, Some(ch));
            let ((ep, _), tw) = steady(20.0, Some(ch));
            let ((ef, _), _) = steady(m, None);
            let ((epf, _), _) = steady(20.0, None);
            eprintln!(
                "C2: {tc} C, K {k}: E/E_p {:.4} ({:.0} W/m2 potential, skin {ts:.1} K, wet {tw:.1} K); own C_H {:.4}",
                e / ep,
                ep * cond.latent_heat,
                ef / epf
            );
            worst = worst.max((e / ep - k).abs());
        }
    }
    eprintln!("C2: largest difference {worst:.4}");
    assert!(worst <= 0.03);
}

/// C3: K = 1 gives β = 1 exactly, r ∝ p, β within 0–1.
#[test]
fn c3_limits() {
    let (planet, cond) = (Planet::earth(), water());
    let p = DryingParams::default();
    for t in [230.0, 260.0, 273.15, 290.0, 310.0, 330.0] {
        let r = p.resistance(t, 1e5) / 1e5;
        for ps in [1e4, 1e5, 1e6] {
            assert!((p.resistance(t, ps) / ps / r - 1.0).abs() < 1e-14);
            for chv in [1e-4, 1e-2, 0.3] {
                for rh in [0.0, 0.5, 0.99, 1.2] {
                    let x = Exchange {
                        planet: &planet,
                        cond: &cond,
                        ps,
                        rho: ps / (287.0 * t),
                        chv,
                        qa: rh * cond.qsat(&planet, t, ps),
                        dt: 900.0,
                    };
                    for m in [0.0, 1e-3, 1.0, 5.0, 10.9, 11.0, 15.0, 20.0] {
                        let mut b = thin_tile(t, p, m).bare.unwrap();
                        let beta = b.tile_beta(&x, t);
                        assert!(
                            (0.0..=1.0).contains(&beta),
                            "{t} {ps} {chv} {rh} {m}: {beta}"
                        );
                        if p.tew - m <= p.rew {
                            assert_eq!(beta, 1.0);
                        }
                    }
                }
            }
        }
    }
}

/// C4: the vapour path alone: skin 25 °C, air 25 °C and 50 %, m = 0: the hand value within 2 %, all
/// of it from below the top store.
#[test]
fn c4_vapour_path_alone() {
    let (planet, cond, ex) = (Planet::earth(), water(), ExchangeParams::default());
    let ts = 298.15;
    for (ps, r) in [(1e4, 483.0), (1e5, 4835.0), (1e6, 48350.0)] {
        let qs = cond.qsat(&planet, ts, ps);
        let w = Weather {
            t: ts,
            q: 0.5 * qs,
            wind: 3.0,
            ps,
            z: 2.0,
            ..Default::default()
        };
        let mut t = thin_tile(ts, DryingParams::default(), 0.0);
        t.heat_capacity = f64::INFINITY;
        let (chv, _) = step_under_weather(&ex, &planet, &cond, &mut t, &w, 900.0, None);
        let rho = ps / (planet.gas_constant * ts * (1.0 + 0.608 * w.q));
        let hand = rho * (qs - w.q) / (r + 1.0 / chv);
        eprintln!(
            "C4: {ps:.0e} Pa: {:.4} mm/day, by hand {:.4}",
            t.evap * DAY,
            hand * DAY
        );
        assert!((t.evap / hand - 1.0).abs() <= 0.02);
        assert_eq!(t.bare.unwrap().share_top, 0.0);
    }
    let mut c = Column::new(ts, 100.0, soil(1.0, 0.0));
    let mut sum = 0.0;
    for i in 0..960 {
        sum += c.step(
            &clear_day(i as f64 * 900.0, ts, 0.0, 0.5, 0.0),
            0.0,
            0.0,
            900.0,
        ) * 900.0;
        assert_eq!(c.top(), 0.0);
    }
    eprintln!(
        "C4: ten days {sum:.3} mm from below, W {:.3}",
        c.sfc.bucket[0]
    );
    assert!(sum > 0.0 && (100.0 - sum - c.sfc.bucket[0]).abs() < 1e-9);
    assert!(c.residual[0] <= 1e-6 && c.residual[1] <= 1e-9);
}

/// E: dry land keeps evaporating its rain: 100 mm a year in ten showers, third year.
#[test]
fn e_dry_land_is_not_worse() {
    let dt = 900.0;
    let run = |bare: Option<(DryingParams, f64, f64)>| {
        let mut c = Column::new(298.0, 0.0, bare);
        let (mut e, mut r, mut q) = (0.0, 0.0, 0.0);
        for i in 0..(3.0 * 365.0 * DAY / dt) as usize {
            let time = i as f64 * dt;
            let d = time % (36.5 * DAY);
            let rain = if d < 3.0 * 3600.0 {
                10.0 / (3.0 * 3600.0)
            } else {
                0.0
            };
            let before = c.runoff;
            let ev = c.step(&clear_day(time, 298.0, 8.0, 0.25, 900.0), rain, 0.0, dt);
            if time >= 2.0 * 365.0 * DAY {
                e += ev * dt;
                r += rain * dt;
                q += c.runoff - before;
            }
        }
        (e / r, q, c.residual)
    };
    let (bucket, q0, _) = run(None);
    let (layer, q1, res) = run(soil(1.0, 0.0));
    eprintln!("E: evaporation/rain, third year: bucket {bucket:.4} (runoff {q0:.2} mm), drying layer {layer:.4} (runoff {q1:.2} mm)");
    assert!(layer >= bucket - 0.02);
    assert!(q1 <= q0);
    assert!(res[0] <= 1e-6 && res[1] <= 1e-9);
}

/// One drying event of a lysimeter: first dry day, observed evaporation of the dry days \[mm\].
struct Event {
    file: String,
    day: usize,
    et: Vec<f64>,
}

/// What is held fixed in a run over the Bushland weather.
#[derive(Clone, Copy, PartialEq)]
enum Hold {
    Nothing,
    Wet,
    /// Top store empty: the vapour path alone.
    Dry,
}

/// Daily evaporation \[mm\] (sum of the upward steps, as the lysimeters count it) by day of year.
fn bushland_run(
    weather: &[(Weather, f64, usize)],
    w0: f64,
    bare: Option<DryingParams>,
    hold: Hold,
) -> std::collections::BTreeMap<usize, f64> {
    let n = 960.min(weather.len());
    let t0 = weather[..n].iter().map(|x| x.0.t).sum::<f64>() / n as f64;
    let mut c = Column::new(t0, w0, bare.map(|p| (p, 1.0, 0.0)));
    c.sfc.land_albedo[0] = [0.0; 2]; // the sunlight of the files is the absorbed part
    let mut out = std::collections::BTreeMap::new();
    for (w, water, day) in weather {
        if let Some(d) = &mut c.sfc.drying {
            match hold {
                Hold::Nothing => {}
                Hold::Wet => {
                    c.sfc.bucket[0] = 150.0;
                    d.top[0] = d.params.tew;
                }
                Hold::Dry => {
                    c.sfc.bucket[0] = 100.0;
                    d.top[0] = 0.0;
                }
            }
        }
        let e = c.step(w, water / 900.0, 0.0, 900.0);
        *out.entry(*day).or_insert(0.0) += e.max(0.0) * 900.0;
    }
    assert!(c.residual[0] <= 1e-6 && c.residual[1] <= 1e-9);
    out
}

fn mean(x: &[f64]) -> f64 {
    x.iter().sum::<f64>() / x.len() as f64
}

/// D: drying bare soil at Bushland, Texas. Needs `BUSHLAND` = the folder written by
/// tools/bare_soil_forcing.py. Prints the verdict of the pass rule; fails only when it cannot run.
#[test]
#[ignore = "needs the Bushland files (BUSHLAND=folder)"]
fn d_bushland() {
    let dir = std::path::PathBuf::from(std::env::var("BUSHLAND").expect("BUSHLAND=folder"));
    let text = std::fs::read_to_string(dir.join("events.txt")).unwrap();
    let events: Vec<Event> = text
        .lines()
        .map(|l| {
            let f: Vec<&str> = l.split_whitespace().collect();
            Event {
                file: f[0].into(),
                day: f[1].parse().unwrap(),
                et: f[4..].iter().map(|x| x.parse().unwrap()).collect(),
            }
        })
        .collect();
    let mut weather = std::collections::BTreeMap::new();
    for e in &events {
        weather.entry(e.file.clone()).or_insert_with(|| {
            std::fs::read_to_string(dir.join(&e.file))
                .unwrap()
                .lines()
                .map(|l| {
                    let x: Vec<f64> = l.split_whitespace().map(|v| v.parse().unwrap()).collect();
                    let w = Weather {
                        t: x[0],
                        q: x[1],
                        wind: x[2],
                        ps: x[3],
                        sw: x[4],
                        lw: x[5],
                        z: 2.0,
                    };
                    (w, x[6], x[7] as usize)
                })
                .collect::<Vec<_>>()
        });
    }
    // wettings: events of one year that start within a day of each other
    let mut order: Vec<usize> = (0..events.len()).collect();
    order.sort_by_key(|&i| (events[i].file[..4].to_string(), events[i].day));
    let mut wettings: Vec<Vec<usize>> = Vec::new();
    for i in order {
        match wettings.last_mut() {
            Some(g)
                if events[g[0]].file[..4] == events[i].file[..4]
                    && events[i].day - events[g[0]].day <= 1 =>
            {
                g.push(i)
            }
            _ => wettings.push(vec![i]),
        }
    }
    // days `a`..`b` of the dry spell, one value per wetting
    let of = |v: &dyn Fn(usize) -> Vec<f64>, a: usize, b: usize| -> Vec<f64> {
        wettings
            .iter()
            .map(|g| {
                mean(
                    &g.iter()
                        .map(|&i| v(i)[a..b].iter().sum())
                        .collect::<Vec<f64>>(),
                )
            })
            .collect()
    };
    let run = |w0: f64, p: Option<DryingParams>, hold: Hold| -> Vec<Vec<f64>> {
        let days: std::collections::BTreeMap<_, _> = weather
            .iter()
            .map(|(f, w)| (f.clone(), bushland_run(w, w0, p, hold)))
            .collect();
        events
            .iter()
            .map(|e| {
                (0..e.et.len())
                    .map(|k| days[&e.file][&(e.day + k)])
                    .collect()
            })
            .collect()
    };
    let rms = |m: &[Vec<f64>]| {
        let d: Vec<f64> = events
            .iter()
            .zip(m)
            .flat_map(|(e, x)| e.et.iter().zip(x).map(|(a, b)| (a - b) * (a - b)))
            .collect();
        mean(&d).sqrt()
    };
    let obs = |i: usize| events[i].et.clone();
    // model over observed, and the standard error of the difference over the wettings
    let ratio = |m: &[Vec<f64>], a: usize, b: usize| {
        let (x, y) = (of(&|i| m[i].clone(), a, b), of(&obs, a, b));
        let d: Vec<f64> = x.iter().zip(&y).map(|(x, y)| x - y).collect();
        let (n, md) = (d.len() as f64, mean(&d));
        let se = (d.iter().map(|v| (v - md) * (v - md)).sum::<f64>() / (n - 1.0) / n).sqrt();
        (mean(&x), mean(&y), mean(&x) / mean(&y), se / mean(&y))
    };
    let p = DryingParams::default();
    let line = |name: &str, m: &[Vec<f64>]| {
        eprint!("D: {name:34}");
        for (a, b) in [(0, 1), (0, 6), (0, 2), (4, 6)] {
            let (x, y, r, se) = ratio(m, a, b);
            eprint!(" | days {}-{b} {x:5.2}/{y:5.2} = {r:.2} ±{se:.2}", a + 1);
        }
        eprintln!(" | daily rms {:.2}", rms(m));
    };
    eprintln!(
        "D: {} events, {} wettings; model/observed [mm]",
        events.len(),
        wettings.len()
    );
    let wet = run(150.0, Some(p), Hold::Wet);
    let layer = run(75.0, Some(p), Hold::Nothing);
    let (full, half) = (
        run(150.0, None, Hold::Nothing),
        run(75.0, None, Hold::Nothing),
    );
    line("held wet (D0: day 1)", &wet);
    line("DRYING LAYER (judged)", &layer);
    line("today's bucket, from full", &full);
    line("today's bucket, from half full", &half);
    let other = |tew, rew, diffusivity| DryingParams {
        tew,
        rew,
        diffusivity,
        ..p
    };
    line(
        "record: from a full bucket",
        &run(150.0, Some(p), Hold::Nothing),
    );
    line(
        "record: liquid alone",
        &run(75.0, Some(other(20.0, 9.0, 1e-30)), Hold::Nothing),
    );
    line("record: vapour alone", &run(100.0, Some(p), Hold::Dry));
    line(
        "record: TEW 22, REW 8",
        &run(75.0, Some(other(22.0, 8.0, p.diffusivity)), Hold::Nothing),
    );
    line(
        "record: TEW 27, REW 11",
        &run(75.0, Some(other(27.0, 11.0, p.diffusivity)), Hold::Nothing),
    );
    for g in &wettings {
        let e = &events[g[0]];
        let s = |v: &dyn Fn(usize) -> Vec<f64>| {
            let n = g.iter().map(|&i| events[i].et.len()).min().unwrap();
            (0..n)
                .map(|k| {
                    format!(
                        "{:4.1}",
                        mean(&g.iter().map(|&i| v(i)[k]).collect::<Vec<_>>())
                    )
                })
                .collect::<Vec<_>>()
                .join(" ")
        };
        eprintln!(
            "D: {} day {:3} ({} lysimeters) observed {}",
            &e.file[..4],
            e.day,
            g.len(),
            s(&obs)
        );
        eprintln!("D: {:32} model {}", "", s(&|i| layer[i].clone()));
    }
    // the rule
    let d0 = (ratio(&wet, 0, 1).2 - 1.0).abs() <= 0.20;
    let best = rms(&full).min(rms(&half));
    let d4 = rms(&layer) <= best;
    let mut met = d0 && d4;
    let mut failed = d0 && !d4;
    eprintln!(
        "D0 {}: {:.3} (0.80-1.20)",
        if d0 { "met" } else { "MISSED" },
        ratio(&wet, 0, 1).2
    );
    for (n, a, b, lo, hi) in [
        ("D1", 0, 6, 0.83, 1.17),
        ("D2", 0, 2, 0.83, 1.17),
        ("D3", 4, 6, 1.0 / 1.4, 1.4),
    ] {
        let (_, _, r, se) = ratio(&layer, a, b);
        let out = (lo - r).max(r - hi).max(0.0);
        met &= out == 0.0;
        failed |= d0 && out > se;
        let say = if out == 0.0 { "met" } else { "MISSED" };
        eprintln!(
            "{n} {say}: {r:.3} ({lo:.2}-{hi:.2}), outside by {out:.3}, standard error {se:.3}"
        );
    }
    eprintln!(
        "D4 {}: {:.3} mm against {best:.3} of today's bucket",
        if d4 { "met" } else { "MISSED" },
        rms(&layer)
    );
    eprintln!(
        "D verdict: {}",
        if met {
            "PASS"
        } else if failed {
            "FAIL"
        } else {
            "UNDECIDED"
        }
    );
}

/// Why does D0 miss? The wet rate of the first dry day with one term replaced at a time
/// (docs/plans/land-soil-resistance.md, section 14; limits fixed there). Needs `BUSHLAND` with the
/// files of tools/bare_soil_forcing.py and tools/bare_soil_day1.py.
#[test]
#[ignore = "needs the Bushland files (BUSHLAND=folder)"]
fn d0_diagnosis() {
    #[derive(Clone, Copy, PartialEq, Debug)]
    enum Term {
        AsInD0,
        NetRadiation,
        Longwave,
        Albedo,
        Roughness(f64),
        HeatRoughness,
        NoGusts,
        Neutral,
        WetFromDay1,
    }
    struct First {
        file: String,
        day: usize,
        eto: f64,
        rn: Vec<f64>,
        et: Vec<f64>,
    }
    let dir = std::path::PathBuf::from(std::env::var("BUSHLAND").expect("BUSHLAND=folder"));
    let numbers =
        |l: &str| -> Vec<f64> { l.split_whitespace().map(|v| v.parse().unwrap()).collect() };
    let text = std::fs::read_to_string(dir.join("day1.txt")).unwrap();
    let lines: Vec<&str> = text.lines().collect();
    let firsts: Vec<First> = lines
        .chunks(97)
        .map(|c| {
            let head: Vec<&str> = c[0].split_whitespace().collect();
            let rows: Vec<Vec<f64>> = c[1..].iter().map(|l| numbers(l)).collect();
            First {
                file: head[0].into(),
                day: head[1].parse().unwrap(),
                eto: head[2].parse().unwrap(),
                rn: rows.iter().map(|r| r[0]).collect(),
                et: rows.iter().map(|r| r[1]).collect(),
            }
        })
        .collect();
    // evaporation of the 96 quarter hours of day 1 [mm]; means of net radiation, sensible heat, ground
    let run = |f: &First, term: Term| -> (Vec<f64>, [f64; 3]) {
        let p = DryingParams::default();
        let weather: Vec<Vec<f64>> = std::fs::read_to_string(dir.join(&f.file))
            .unwrap()
            .lines()
            .map(numbers)
            .collect();
        let n = 960.min(weather.len());
        let t0 = weather[..n].iter().map(|x| x[0]).sum::<f64>() / n as f64;
        let mut c = Column::new(t0, 75.0, Some((p, 1.0, 0.0)));
        c.sfc.land_albedo[0] = [0.0; 2];
        if let Term::Roughness(z0) = term {
            c.sfc.land_z0[0] = z0;
        }
        if term == Term::NoGusts {
            c.ex.gustiness = 0.0;
        }
        let (mut out, mut mean) = (Vec::new(), [0.0; 3]);
        for x in weather.iter().take_while(|x| x[7] as usize <= f.day) {
            let first_day = x[7] as usize == f.day;
            let mut w = Weather {
                t: x[0],
                q: x[1],
                wind: x[2].max(0.1),
                ps: x[3],
                sw: x[4],
                lw: x[5],
                z: 2.0,
            };
            let z0 = c.sfc.land_z0[0];
            match term {
                Term::Longwave => w.lw -= 18.2,
                Term::Albedo => w.sw *= (1.0 - 0.155) / (1.0 - 0.170),
                Term::HeatRoughness => {
                    let us = 0.4 * w.wind.hypot(1.0) / (2.0 / z0).ln();
                    c.ex.z0h_ratio = (-0.13 * (us * z0 / 1.5e-5).powf(0.45)).exp();
                }
                Term::Neutral => {
                    c.ch =
                        Some(crate::physics::surface_flux::coefficients(2.0, z0, 0.1 * z0, 0.0).1)
                }
                _ => {}
            }
            if term != Term::WetFromDay1 || first_day {
                c.sfc.bucket[0] = 150.0;
                c.sfc.drying.as_mut().unwrap().top[0] = p.tew;
            }
            let net = |c: &Column, w: &Weather| {
                w.sw + w.lw - STEFAN_BOLTZMANN * c.sfc.soil_t[0][0].powi(4)
            };
            if term == Term::NetRadiation && first_day {
                for _ in 0..12 {
                    let mut trial = c.clone();
                    trial.step(&w, x[6] / 900.0, 0.0, 900.0);
                    w.lw += f.rn[out.len()] - net(&trial, &w);
                }
            }
            let e0 = c.sfc.energy(0);
            let e = c.step(&w, x[6] / 900.0, 0.0, 900.0);
            if first_day {
                out.push(e.max(0.0) * 900.0);
                let (rn, g) = (net(&c, &w), (c.sfc.energy(0) - e0) / 900.0);
                for (m, v) in mean.iter_mut().zip([rn, rn - g - 2.5e6 * e, g]) {
                    *m += v / 96.0;
                }
            }
        }
        assert!(c.residual[0] <= 1e-6 && c.residual[1] <= 1e-9);
        assert_eq!(out.len(), 96);
        (out, mean)
    };
    // mean over the wettings of the mean over the lysimeters
    let mut wettings: Vec<Vec<usize>> = Vec::new();
    let mut order: Vec<usize> = (0..firsts.len()).collect();
    order.sort_by_key(|&i| (firsts[i].file[..4].to_string(), firsts[i].day));
    for i in order {
        match wettings.last_mut() {
            Some(g)
                if firsts[g[0]].file[..4] == firsts[i].file[..4]
                    && firsts[i].day - firsts[g[0]].day <= 1 =>
            {
                g.push(i)
            }
            _ => wettings.push(vec![i]),
        }
    }
    let over = |v: &dyn Fn(usize) -> f64, only: &dyn Fn(usize) -> bool| {
        let g: Vec<f64> = wettings
            .iter()
            .map(|g| {
                g.iter()
                    .filter(|&&i| only(i))
                    .map(|&i| v(i))
                    .collect::<Vec<_>>()
            })
            .filter(|g| !g.is_empty())
            .map(|g| mean(&g))
            .collect();
        (mean(&g), g.len())
    };
    let all = |_: usize| true;
    let sum = |x: &[f64]| x.iter().filter(|v| v.is_finite()).sum::<f64>();
    let runs = |t: Term, only: &dyn Fn(usize) -> bool| -> Vec<(Vec<f64>, [f64; 3])> {
        (0..firsts.len())
            .map(|i| {
                if only(i) {
                    run(&firsts[i], t)
                } else {
                    (vec![], [0.0; 3])
                }
            })
            .collect()
    };
    let base = runs(Term::AsInD0, &all);
    let model = over(&|i| sum(&base[i].0), &all).0;
    let obs = over(&|i| sum(&firsts[i].et), &all).0;
    let r = 1.2 * over(&|i| firsts[i].eto, &all).0;
    let gap = model - obs;
    eprintln!("1: model {model:.2}, R {r:.2}, lysimeter {obs:.2} mm (sum of the quarter hours); gap {gap:.2}");
    eprintln!(
        "1: model/R {:.2}, lysimeter/R {:.2}; model - R {:.2}, R - lysimeter {:.2}",
        model / r,
        obs / r,
        model - r,
        r - obs
    );
    for g in &wettings {
        let m = |v: &dyn Fn(usize) -> f64| mean(&g.iter().map(|&i| v(i)).collect::<Vec<_>>());
        eprintln!(
            "1: {} day {:3}: model {:5.2}, R {:5.2}, lysimeter {:5.2}",
            &firsts[g[0]].file[..4],
            firsts[g[0]].day,
            m(&|i| sum(&base[i].0)),
            1.2 * m(&|i| firsts[i].eto),
            m(&|i| sum(&firsts[i].et))
        );
    }
    for (name, parts) in [
        ("6-10", [24..40, 0..0]),
        ("10-14", [40..56, 0..0]),
        ("14-18", [56..72, 0..0]),
        ("night", [0..24, 72..96]),
    ] {
        let part = |x: &[f64]| parts.iter().map(|p| sum(&x[p.clone()])).sum::<f64>();
        let (a, b) = (
            over(&|i| part(&firsts[i].et), &all).0,
            over(&|i| part(&base[i].0), &all).0,
        );
        eprintln!(
            "1: {name:6} lysimeter {a:.2}, model {b:.2} mm: {:.2}",
            a / b
        );
    }
    for (k, n) in ["net radiation", "sensible heat (up)", "ground"]
        .iter()
        .enumerate()
    {
        eprintln!("4: model, {n}: {:.0} W/m2", over(&|i| base[i].1[k], &all).0);
    }
    let have = |i: usize| firsts[i].rn.iter().all(|v| v.is_finite());
    let (a, n) = over(&|i| base[i].1[0], &have);
    let b = over(&|i| mean(&firsts[i].rn), &have).0;
    eprintln!("2: net radiation model {a:.0}, measured {b:.0} W/m2 ({n} wettings)");
    for term in [
        Term::NetRadiation,
        Term::Longwave,
        Term::Albedo,
        Term::Roughness(0.001),
        Term::Roughness(0.01),
        Term::Roughness(0.1),
        Term::HeatRoughness,
        Term::NoGusts,
        Term::Neutral,
        Term::WetFromDay1,
    ] {
        let only: &dyn Fn(usize) -> bool = if term == Term::NetRadiation {
            &have
        } else {
            &all
        };
        let x = runs(term, only);
        let (new, n) = over(&|i| sum(&x[i].0), only);
        let old = over(&|i| sum(&base[i].0), only).0;
        let gap = old - over(&|i| sum(&firsts[i].et), only).0;
        eprintln!(
            "2-4: {:18} {old:.2} -> {new:.2} mm, removes {:+.2} of {gap:.2} ({:+.0} %), {n} wettings",
            format!("{term:?}"),
            old - new,
            100.0 * (old - new) / gap
        );
    }
}
