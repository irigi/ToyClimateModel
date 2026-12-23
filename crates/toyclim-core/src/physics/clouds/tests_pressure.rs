//! Single-column tests of the low cloud at other surface pressures (module doc, "Other surface
//! pressures"; `docs/plans/low-cloud-pressure.md`, section 6 step 3). Default scheme
//! (`slingo_lts` with the thickness cap), the water preset (one saturation curve, q_sat ∝ 1/p).

use super::*;
use crate::physics::column::testing::Geometry;
use crate::planet::Planet;
use crate::primitive::vertical::L26_HALF;
use crate::surface::{Tile, TileKind};

/// The surface pressures of the design's tests, as s = p₀ / 1 bar.
const RATIOS: [f64; 4] = [0.3, 1.0, 3.0, 10.0];

fn planet(s: f64) -> Planet {
    Planet {
        p0: 1.0e5 * s,
        ..Planet::earth()
    }
}

fn ocean(sst: f64) -> Tile {
    Tile::new(TileKind::Ocean, 1.0, sst, f64::INFINITY, 0.07)
}

/// Run the default scheme on an L26 column under surface pressure `ps` of a planet with
/// reference pressure s · 1 bar, with temperature `t(σ)`, relative humidity `rh(σ)`, uniform ω
/// and the given tiles: (cloud memory, diagnostics `[clwvi, cl_lts, lts]`, q).
fn run(
    s: f64,
    ps: f64,
    t: impl Fn(f64) -> f64,
    rh: impl Fn(f64) -> f64,
    omega: f64,
    tiles: Vec<Tile>,
) -> (Vec<f64>, Vec<f64>, Vec<f64>) {
    // The stratus intercept these tests were written for (the P5 value, −0.3655): the defaults of
    // 2026-12-18 (x81, −0.598) put the SST-285 K column of test (c) at the law's zero clamp, where
    // a pressure-invariance comparison no longer bites. The rule tested does not depend on it.
    let sch = DiagnosticClouds {
        lts_intercept: -0.3655,
        ..DiagnosticClouds::new(Condensable::water())
    };
    let geo = Geometry::new(&L26_HALF, ps);
    let pl = planet(s);
    let w = vec![omega; 26];
    let mut ctx = geo.ctx(&pl, None, 1200.0);
    ctx.omega = &w;
    let mut st = ColumnState::new(26, 1);
    st.begin(1200.0);
    for k in 0..26 {
        st.t[k] = t(geo.sigma[k]);
        st.q[k] = rh(geo.sigma[k]) * sch.cond.qsat(&pl, st.t[k], geo.p[k]);
    }
    let q = st.q.clone();
    let mut sfc = SurfaceExchange {
        tiles,
        ..Default::default()
    };
    let mut diag = vec![0.0; sch.diagnostics().len()];
    sch.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(26));
    (sfc.cloud, diag, q)
}

/// A column that is warm at the surface (290 K, the water cap holds) and cold above
/// (268 K at σ 0.8, freeze-dry acts): 1.2 times the dry-adiabatic lapse in ln σ.
fn t_cool(sigma: f64) -> f64 {
    290.0 * sigma.powf(1.2 * Planet::earth().kappa())
}

fn rh_moist(sigma: f64) -> f64 {
    if sigma > 0.5 {
        0.93
    } else {
        0.88
    }
}

/// (a) At s = 1 the ratio is exactly 1, and the scaled knobs are the knobs.
#[test]
fn one_bar_is_the_identity() {
    let s = pressure_ratio(&Planet::earth());
    assert_eq!(s, 1.0);
    let d = DiagnosticClouds::new(Condensable::water());
    assert_eq!(d.water_max / s, d.water_max);
    assert_eq!(d.freeze_dry_q / s, d.freeze_dry_q);
    assert_eq!(d.inv_pressure * s, d.inv_pressure);
    assert_eq!(P_KNOBS * s, 1.0e5);
    for q in [1e-4, 1.5e-3, 5e-3] {
        for p in [5e4, 7.5e4, 9e4] {
            let old = if p < d.freeze_dry_pressure {
                1.0
            } else {
                (q / d.freeze_dry_q).clamp(d.freeze_dry_min, 1.0)
            };
            assert_eq!(d.freeze_dry(q, p, s).to_bits(), old.to_bits());
        }
    }
}

/// (b) The same T, RH and σ at 0.3, 1, 3 and 10 bar give the same humidity cloud, the same
/// freeze-dry factor and the same water per m² (where the cap holds and where it does not),
/// with the thickness cap on. No ocean, so no stratus; full ascent, so the gate is open.
#[test]
fn same_t_rh_sigma_same_humidity_cloud() {
    let d = DiagnosticClouds::new(Condensable::water());
    let (m1, diag1, q1) = run(1.0, 1.0e5, t_cool, rh_moist, -1.0, vec![]);
    // the column exercises both limits at 1 bar: freeze-dry and the water cap
    let geo = Geometry::l26();
    let fd: Vec<f64> = (0..26)
        .map(|k| d.freeze_dry(q1[k], geo.p[k], 1.0))
        .collect();
    assert!(
        fd.iter().any(|&f| f < 1.0 && f > d.freeze_dry_min),
        "{fd:?}"
    );
    let capped = (0..26).filter(|&k| {
        let qs = d
            .cond
            .qsat(&Planet::earth(), t_cool(geo.sigma[k]), geo.p[k]);
        m1[k] > 0.0 && d.water_ratio * qs > d.water_max
    });
    assert!(capped.count() > 0);
    assert!(m1[..26].iter().filter(|&&c| c > 0.0).count() > 10);
    assert!(diag1[0] > 0.0);
    for s in RATIOS {
        let (m, diag, q) = run(s, 1.0e5 * s, t_cool, rh_moist, -1.0, vec![]);
        for k in 0..26 {
            let fds = d.freeze_dry(q[k], geo.p[k] * s, s);
            assert!(
                (fds - fd[k]).abs() < 1e-12,
                "s {s} k {k}: {fds} vs {}",
                fd[k]
            );
        }
        for i in 0..m1.len() {
            let tol = 1e-12 + 1e-9 * m1[i].abs();
            assert!(
                (m[i] - m1[i]).abs() < tol,
                "s {s} i {i}: {} vs {}",
                m[i],
                m1[i]
            );
        }
        assert!((diag[0] / diag1[0] - 1.0).abs() < 1e-9, "s {s}: path");
    }
}

/// A column in convective neutrality over a sea at `sst`: dry adiabat from the sea to
/// σ 0.95, the moist adiabat above (fine integration of d ln T / d ln p = κ Γ, Γ as in
/// [`DiagnosticClouds::neutral_rise`]), at surface pressure `ps`; `inversion` \[K\] is added
/// to θ at σ ≤ 0.8.
fn neutral(sst: f64, ps: f64, inversion: f64) -> impl Fn(f64) -> f64 {
    let d = DiagnosticClouds::new(Condensable::water());
    let pl = Planet::earth();
    let kappa = pl.kappa();
    let (lv, rv, r, cp) = (d.cond.latent_heat, d.cond.r_vapor, pl.gas_constant, pl.cp);
    move |sigma: f64| {
        let base = 0.95_f64;
        let mut t = sst * sigma.max(base).powf(kappa);
        if sigma < base {
            let n = 4000;
            let dx = (sigma / base).ln() / n as f64;
            let mut x = base.ln();
            for _ in 0..n {
                // midpoint step in ln σ
                let g = |t: f64, x: f64| {
                    let p = ps * x.exp();
                    let q = d.cond.qsat(&pl, t, p);
                    kappa * t * (1.0 + lv * q / (r * t)) / (1.0 + lv * lv * q / (cp * rv * t * t))
                };
                let tm = t + 0.5 * dx * g(t, x);
                t += dx * g(tm, x + 0.5 * dx);
                x += dx;
            }
        }
        if sigma <= 0.8 {
            t += inversion * sigma.powf(kappa);
        }
        t
    }
}

fn rh_deck(sigma: f64) -> f64 {
    if sigma >= 0.75 {
        0.97
    } else {
        0.4
    }
}

/// (c) A column on the moist adiabat over the same sea gets the same stability stratus at
/// every pressure (within 0.03, from the 0.5 K of the one-step N), and one with a 5 K
/// inversion added gets more by the same amount.
#[test]
fn moist_adiabat_same_stratus_at_every_pressure() {
    for sst in [285.0, 300.0] {
        let strat = |s: f64, inv: f64| {
            let ps = 1.0e5 * s;
            let (_, diag, _) = run(
                s,
                ps,
                neutral(sst, ps, inv),
                rh_deck,
                0.05,
                vec![ocean(sst)],
            );
            (diag[1], diag[2])
        };
        let (c1, lts1) = strat(1.0, 0.0);
        let (c1i, _) = strat(1.0, 5.0);
        // the law inside its clamp and below the RH cap, so the comparison bites
        assert!(c1 > 0.1 && c1 < 0.9 && c1i < 0.97, "SST {sst}: {c1} {c1i}");
        assert!(
            (c1i - c1 - 0.057 * 5.0).abs() < 0.01,
            "SST {sst}: {c1} → {c1i}"
        );
        for s in RATIOS {
            let (c, lts) = strat(s, 0.0);
            let (ci, _) = strat(s, 5.0);
            assert!(
                (c - c1).abs() < 0.03,
                "SST {sst} s {s}: {c} vs {c1} (LTS {lts} vs {lts1})"
            );
            assert!(
                ((ci - c) - (c1i - c1)).abs() < 1e-6,
                "SST {sst} s {s}: inversion adds {} vs {}",
                ci - c,
                c1i - c1
            );
        }
    }
}

/// N(T_s, 1 bar) against a fine integration of the same profile (the design's 0.5 K), and its
/// trend with pressure (design table: less rise in thicker air).
#[test]
fn neutral_rise_against_integration() {
    let d = DiagnosticClouds::new(Condensable::water());
    let pl = Planet::earth();
    let kappa = pl.kappa();
    for sst in [275.0, 285.0, 300.0, 305.0] {
        let mut last = f64::INFINITY;
        for s in [0.1, 0.3, 1.0, 3.0, 10.0] {
            let p = 1.0e5 * s;
            let fine = neutral(sst, p, 0.0)(0.7) * 0.7_f64.powf(-kappa) - sst;
            let n = d.neutral_rise(&pl, sst, p);
            assert!((n - fine).abs() < 0.5, "SST {sst} s {s}: {n} vs {fine}");
            assert!(n < last);
            last = n;
        }
    }
}

/// (d) High ground at 1 bar: a column at 600 hPa on an Earth-pressure planet has no
/// stratus (700 hPa is not in the column) and no freeze-dry, as before.
#[test]
fn high_ground_at_one_bar_as_before() {
    let (m, diag, q) = run(1.0, 6.0e4, t_cool, rh_moist, -1.0, vec![ocean(290.0)]);
    assert_eq!(diag[1], 0.0);
    assert_eq!(diag[2], 0.0);
    let d = DiagnosticClouds::new(Condensable::water());
    let geo = Geometry::new(&L26_HALF, 6.0e4);
    for k in 0..26 {
        assert_eq!(d.freeze_dry(q[k], geo.p[k], 1.0), 1.0);
    }
    assert!(m[..26].iter().any(|&c| c > 0.0));
}
