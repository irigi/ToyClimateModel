//! Column tests of docs/plans/plant-resistance.md, section 7 (limits fixed there before this code).
//!
//! One land point under prescribed weather, through the model's own surface solve
//! ([`KProfile`]) and land step. "Held air": the layers' masses are made 10⁹ times larger inside the
//! boundary layer, so the air does not answer within a step; else the air answers as in the model.

use super::*;
use crate::physics::boundary_layer::KProfile;
use crate::physics::column::testing::Geometry;
use crate::physics::column::{ColumnScheme, ColumnState, SurfaceExchange, Workspace};
use crate::physics::condensation::Condensable;
use crate::physics::driver::Exchange as X;
use crate::physics::radiation::STEFAN_BOLTZMANN;
use crate::planet::Planet;
use std::f64::consts::TAU;

const DAY: f64 = 86400.0;

fn water() -> Condensable {
    Condensable {
        ifs_mixed: true,
        ..Condensable::water()
    }
}

/// Weather at the lowest level (about 63 m): temperature, relative humidity, wind; radiation.
#[derive(Debug, Clone, Copy)]
struct Weather {
    t: f64,
    rh: f64,
    wind: f64,
    sw: f64,
    lw: f64,
}

impl Weather {
    fn new(t: f64, rh: f64, sw: f64) -> Self {
        let lw = 0.8 * STEFAN_BOLTZMANN * t.powi(4);
        Weather {
            t,
            rh,
            wind: 5.0,
            sw,
            lw,
        }
    }
    /// Clear sky at `time`: temperature `t` ± `a`, humidity `rh` at the mean, noon sun `sun`.
    fn clear(time: f64, t: f64, a: f64, rh: f64, sun: f64) -> Self {
        let (planet, c) = (Planet::earth(), water());
        let now = t + a * (TAU * (time / DAY - 0.6)).cos();
        let mut w = Self::new(
            now,
            rh * c.qsat(&planet, t, 1e5) / c.qsat(&planet, now, 1e5),
            sun * (TAU * (time / DAY - 0.5)).cos().max(0.0),
        );
        w.lw = 0.8 * STEFAN_BOLTZMANN * t.powi(4);
        w
    }
}

struct Column {
    sfc: Surface,
    planet: Planet,
    cond: Condensable,
    air: Geometry,
    scheme: KProfile,
}

impl Column {
    fn new(t: f64, w: f64, snow: f64, ps: f64, held: bool) -> Self {
        let params = SurfaceParams {
            soil: SoilColumn::layered(2.0e6, 1.0, Some(TAU / DAY)),
            ..Default::default()
        };
        let mut sfc = Surface::aquaplanet(params, vec![t]);
        sfc.set_land(&[1.0], 0.0);
        sfc.bucket[0] = w;
        sfc.snow[0] = snow;
        let mut air = Geometry::new(&crate::primitive::vertical::L26_HALF, ps);
        if held {
            air.dp.iter_mut().for_each(|d| *d *= 1e9);
        }
        Column {
            sfc,
            planet: Planet::earth(),
            cond: water(),
            air,
            scheme: KProfile::default(),
        }
    }

    /// The tiles after the surface solve of one step under `w`; the exchange with it.
    fn solve(&self, w: &Weather, dt: f64) -> SurfaceExchange {
        let ctx = self.air.ctx(&self.planet, Some(&self.cond), dt);
        let l = self.air.p.len();
        let mut st = ColumnState::new(l, 1);
        st.begin(dt);
        for k in 0..l {
            // a well-mixed boundary layer below 850 hPa, 6.5 K/km above
            let s = self.air.sigma[k];
            let dry = (s / self.air.sigma[l - 1]).powf(self.planet.gas_constant / self.planet.cp);
            st.t[k] = w.t * dry.max((s / 0.85).powf(0.19) * 0.954);
            st.q[k] = w.rh * self.cond.qsat(&self.planet, w.t, self.air.ps) * s.powi(3);
            st.u[k] = w.wind;
        }
        let q = w.rh * self.cond.qsat(&self.planet, w.t, self.air.ps);
        (st.t[l - 1], st.q[l - 1]) = (w.t, q);
        let mut sfc = SurfaceExchange::default();
        self.sfc.tiles_at(0, dt, &mut sfc.tiles);
        (sfc.sw_down, sfc.lw_down) = (w.sw, w.lw);
        let mut diag = vec![0.0; self.scheme.diagnostics().len()];
        self.scheme
            .apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(l));
        sfc
    }

    /// One step with `rain` \[kg m⁻² s⁻¹\]; the evaporation \[kg m⁻² s⁻¹\].
    fn step(&mut self, w: &Weather, rain: f64, snow: f64, dt: f64) -> f64 {
        let s = self.solve(w, dt);
        let t = &s.tiles[0];
        let mut ex = [0.0; X::N];
        ex[X::TS + SLOT_LAND] = t.ts_new;
        ex[X::GROUND + SLOT_LAND] = t.ground;
        ex[X::TEVAP + SLOT_LAND] = t.evap;
        ex[X::MELT + SLOT_LAND] = t.melt;
        ex[X::RAIN] = rain;
        ex[X::SNOW] = snow;
        self.sfc.apply_physics(&ex, 1.0, dt);
        t.evap
    }
}

/// E: one 15 min step over fine rows of soil water, snow and air humidity (air answering): when the
/// row is made twice as fine, the largest difference between neighbours, in the evaporation and in
/// the new skin temperature, falls to 0.4–0.6 of itself.
#[test]
fn e_no_jump() {
    type Row = (&'static str, usize, fn(f64) -> (Column, Weather));
    let rows: [Row; 4] = [
        ("soil water 0 to 150, sun", 100, |x| {
            let c = Column::new(295.0, 150.0 * x, 0.0, 1e5, false);
            (c, Weather::new(295.0, 0.5, 600.0))
        }),
        ("snow 20 to 0, sun, melting", 100, |x| {
            let c = Column::new(272.5, 100.0, 20.0 * (1.0 - x), 1e5, false);
            (c, Weather::new(278.0, 0.6, 500.0))
        }),
        ("snow 20 to 0, night, frost", 100, |x| {
            let c = Column::new(265.0, 100.0, 20.0 * (1.0 - x), 1e5, false);
            (c, Weather::new(268.0, 0.7, 0.0))
        }),
        ("humidity 0.5 to 1.3, night", 100, |x| {
            let c = Column::new(285.0, 100.0, 0.0, 1e5, false);
            (c, Weather::new(285.0, 0.5 + 0.8 * x, 0.0))
        }),
    ];
    let mut bad = Vec::new();
    for (name, n, make) in rows {
        let largest = |n: usize| {
            let v: Vec<[f64; 2]> = (0..=n)
                .map(|i| {
                    let (c, w) = make(i as f64 / n as f64);
                    let t = c.solve(&w, 900.0).tiles[0];
                    [t.evap * DAY, t.ts_new]
                })
                .collect();
            let d = |k: usize| {
                v.windows(2)
                    .map(|w| (w[1][k] - w[0][k]).abs())
                    .fold(0.0, f64::max)
            };
            ([d(0), d(1)], v[0], v[n])
        };
        let (a, first, last) = largest(n);
        let (b, ..) = largest(2 * n);
        let r = [b[0] / a[0], b[1] / a[1]];
        eprintln!(
            "E {name}: evaporation {:.2} to {:.2} mm/day, skin {:.2} to {:.2} K; largest \
             difference {:.4} mm/day, {:.4} K; ratio when halved {:.3}, {:.3}",
            first[0], last[0], first[1], last[1], a[0], a[1], r[0], r[1]
        );
        if r.iter().any(|x| !(0.4..=0.6).contains(x)) {
            bad.push(name);
        }
    }
    assert!(bad.is_empty(), "missed: {bad:?}");
}

/// F: ten days of drying with daily sun under held air, from 100 kg m⁻²: evaporation with 7.5 min,
/// 15 min and 1 h steps within 2 % of each other.
#[test]
fn f_time_step() {
    let mut bad = Vec::new();
    for sun in [300.0, 600.0, 900.0] {
        let sum = |dt: f64| {
            let mut c = Column::new(295.0, 100.0, 0.0, 1e5, true);
            (0..(10.0 * DAY / dt) as usize)
                .map(|i| {
                    let w = Weather::clear((i as f64 + 0.5) * dt, 295.0, 6.0, 0.5, sun);
                    c.step(&w, 0.0, 0.0, dt) * dt
                })
                .sum::<f64>()
        };
        let x = [450.0, 900.0, 3600.0].map(sum);
        let spread = x.iter().copied().fold(0.0, f64::max)
            / x.iter().copied().fold(f64::INFINITY, f64::min)
            - 1.0;
        eprintln!(
            "F sun {sun}: {:.3}, {:.3}, {:.3} mm at 7.5 min, 15 min, 1 h; spread {spread:.4}",
            x[0], x[1], x[2]
        );
        if spread > 0.02 {
            bad.push(sun);
        }
    }
    assert!(bad.is_empty(), "missed: {bad:?}");
}

/// Why F was missed by today's model (docs/plans/plant-resistance.md, section 7a): prints the sums for
/// more suns and steps, and the first day's hours at 1 h against 7.5 min. Judges nothing.
#[test]
#[ignore = "prints a diagnosis"]
fn f_diagnosis() {
    let run = |sun: f64, dt: f64| -> Vec<[f64; 2]> {
        let mut c = Column::new(295.0, 100.0, 0.0, 1e5, true);
        (0..(10.0 * DAY / dt) as usize)
            .map(|i| {
                let w = Weather::clear((i as f64 + 0.5) * dt, 295.0, 6.0, 0.5, sun);
                let e = c.step(&w, 0.0, 0.0, dt) * dt;
                [e, c.sfc.soil_t[0][0]]
            })
            .collect()
    };
    for sun in [
        300.0, 400.0, 500.0, 550.0, 600.0, 650.0, 700.0, 800.0, 900.0,
    ] {
        let x = [450.0, 900.0, 1200.0, 1800.0, 3600.0]
            .map(|dt| run(sun, dt).iter().map(|v| v[0]).sum::<f64>());
        eprintln!("sun {sun}: {x:.3?} mm at 7.5, 15, 20, 30, 60 min");
    }
    let (a, b) = (run(600.0, 450.0), run(600.0, 3600.0));
    for h in 7..18 {
        let e: f64 = a[8 * h..8 * h + 8].iter().map(|v| v[0]).sum();
        eprintln!(
            "hour {h}: {e:.3} mm, {:.1} K at 7.5 min; {:.3} mm, {:.1} K at 1 h",
            a[8 * h + 7][1],
            b[h][0],
            b[h][1]
        );
    }
}
