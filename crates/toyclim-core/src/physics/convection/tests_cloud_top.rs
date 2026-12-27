//! `cloud_top = "most_buoyancy"` (docs/plans/showers-design.md, sections 6 row 7 and 9).
//!
//! The states are built from the buoyancy b(p) wanted: a parcel from (300 K, 90 % of saturation) is
//! lifted, the air is the parcel minus b, its humidity a share of saturation.

use super::*;
use crate::physics::column::testing::Geometry;

const T0: f64 = 300.0;

fn scheme(cloud_top: CloudTop, deep_closure: DeepClosure) -> SimplifiedBettsMiller {
    SimplifiedBettsMiller {
        cond: Condensable::water(),
        tau: 7200.0,
        rh_ref: 0.7,
        shallow: Shallow::None,
        deep_closure,
        deep_requires_pt: true,
        keep_lowest: 0,
        bl_trigger_rh: 0.0,
        release_cape: 0.0,
        exit_probe: false,
        cloud_top,
        substeps: 1,
    }
}
fn new_form() -> SimplifiedBettsMiller {
    scheme(CloudTop::MostBuoyancy, DeepClosure::LengthenTauQ)
}
fn today() -> SimplifiedBettsMiller {
    scheme(CloudTop::Scan, DeepClosure::ShiftT)
}

/// A pressure p / p_s and the buoyancy there \[K\]; linear in ln p between the points.
type Shape = Vec<(f64, f64)>;

fn at(shape: &Shape, s: f64) -> f64 {
    let (a, b) = (shape[0], shape[shape.len() - 1]);
    if s >= a.0 {
        return a.1;
    }
    if s <= b.0 {
        return b.1;
    }
    let i = shape.iter().position(|x| x.0 < s).unwrap();
    let (lo, hi) = (shape[i - 1], shape[i]);
    lo.1 + (hi.1 - lo.1) * (lo.0 / s).ln() / (lo.0 / hi.0).ln()
}

/// What one call did.
struct Done {
    rain: f64,
    exit: Exit,
    top: usize,
    share: f64,
    /// Heating \[K/s\] and moistening \[1/s\] of every level.
    dt: Vec<f64>,
    dq: Vec<f64>,
}

fn call(s: &SimplifiedBettsMiller, geo: &Geometry, planet: &Planet, b: &[f64], rh: f64) -> Done {
    let l = geo.p.len();
    let ctx = geo.ctx(planet, None, 1800.0);
    let q0 = 0.9 * s.cond.qsat(planet, T0, geo.p[l - 1]);
    let mut tp = vec![0.0; l];
    s.parcel(planet, &geo.p, T0, q0, &mut tp);
    let mut st = ColumnState::new(l, 1);
    st.begin(1800.0);
    for k in 0..l {
        st.t[k] = if k == l - 1 { T0 } else { tp[k] - b[k] };
        st.q[k] = rh * s.cond.qsat(planet, st.t[k], geo.p[k]);
    }
    st.q[l - 1] = q0;
    let (t0, q) = (st.t.clone(), st.q.clone());
    let mut sfc = SurfaceExchange::default();
    let mut diag = [0.0; 5];
    let exit = s.convect(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(l));
    let g = planet.gravity;
    let ls = |x: &[f64], y: &[f64], f: f64| -> f64 {
        (0..l).map(|k| f * (x[k] - y[k]) * geo.dp[k] / g).sum()
    };
    let water = ls(&st.q, &q, 1.0) / 1800.0 + sfc.rain + sfc.snow;
    let c = &s.cond;
    let energy = (ls(&st.t, &t0, planet.cp) + ls(&st.q, &q, c.latent_heat)) / 1800.0
        - c.latent_heat_fusion * sfc.snow;
    assert!(water.abs() < 1e-15, "water {water} kg/m²/s");
    assert!(energy.abs() < 1e-8, "energy {energy} W/m²");
    assert_eq!(diag[0], st.conv_precip);
    Done {
        rain: diag[0] * 86400.0,
        exit,
        top: st.conv_top,
        share: st.conv_top_share,
        dt: (0..l).map(|k| (st.t[k] - t0[k]) / 1800.0).collect(),
        dq: (0..l).map(|k| (st.q[k] - q[k]) / 1800.0).collect(),
    }
}

fn buoyancy(geo: &Geometry, shape: &Shape) -> Vec<f64> {
    geo.sigma.iter().map(|&s| at(shape, s)).collect()
}

/// Halves [a, b] until `kind` changes within rounding; returns the two sides.
fn border<K: PartialEq + std::fmt::Debug>(mut a: f64, mut b: f64, kind: impl Fn(f64) -> K) -> f64 {
    let ka = kind(a);
    assert_ne!(ka, kind(b), "nothing changes between {a} and {b}");
    for _ in 0..80 {
        let m = 0.5 * (a + b);
        if kind(m) == ka {
            a = m;
        } else {
            b = m;
        }
    }
    0.5 * (a + b)
}

/// The change of rain \[mm/day\] and of the heating and drying of the level that changes most, in
/// \[K/day\] and \[g/kg/day\], across x at the distances 1e-2 to 1e-6.
fn across(x: f64, f: impl Fn(f64) -> Done) -> Vec<[f64; 3]> {
    (2..=6)
        .map(|i| {
            let h = 10f64.powi(-i);
            let (a, b) = (f(x - h), f(x + h));
            let most = |x: &[f64], y: &[f64], c: f64| {
                x.iter()
                    .zip(y)
                    .fold(0.0f64, |m, (x, y)| m.max((x - y).abs()))
                    * c
            };
            [
                (a.rain - b.rain).abs(),
                most(&a.dt, &b.dt, 86400.0),
                most(&a.dq, &b.dq, 8.64e7),
            ]
        })
        .collect()
}

/// The rain has no jump: a hundred times nearer, at least thirty times less change, twice over.
fn smooth(d: &[[f64; 3]], what: &str) {
    println!("{what}: change of rain [mm/day], heating [K/day], drying [g/kg/day] at 1e-2..1e-6:");
    for x in d {
        println!("    {:.2e}  {:.2e}  {:.2e}", x[0], x[1], x[2]);
    }
    assert!(d[4][0] < 2e-3, "{what}: {d:?}");
    for i in [0, 2] {
        assert!(d[i + 2][0] <= d[i][0] / 30.0 + 1e-10, "{what}: {d:?}");
    }
}

/// Planet and column at a surface pressure \[bar\] and a gravity.
fn places() -> Vec<(String, Planet, Geometry)> {
    [(1.0, 1.0), (0.3, 1.0), (3.0, 1.0), (1.0, 0.5)]
        .map(|(ps, g)| {
            let mut planet = Planet::earth();
            planet.p0 = ps * 1e5;
            planet.gravity *= g;
            let geo = Geometry::new(&crate::primitive::vertical::L26_HALF, ps * 1e5);
            (format!("{ps} bar, gravity x{g}"), planet, geo)
        })
        .into()
}

/// An inhibited layer below, `up` K of buoyancy above it, stable from σ `end` on.
fn deep(up: f64, end: f64) -> Shape {
    vec![
        (0.95, 0.0),
        (0.85, -1.5),
        (0.7, up),
        (end + 0.1, up),
        (end, 0.0),
        (end - 0.1, -8.0),
    ]
}

/// Row 7, P_T = 0: warming aloft made weaker until the heating integral vanishes, in moist air.
/// The rain fades out; the heating profile does not ("the rain has no jump, the heating still has
/// one, as in the source"), which is printed and pinned here, not judged.
#[test]
fn no_jump_of_the_rain_where_the_heating_ends() {
    for (name, planet, geo) in places() {
        let f = |s: SimplifiedBettsMiller| {
            let (planet, geo) = (&planet, &geo);
            move |up: f64| call(&s, geo, planet, &buoyancy(geo, &deep(up, 0.3)), 0.95)
        };
        let new = f(new_form());
        let x = border(0.01, 6.0, |u| new(u).exit == Exit::Ran);
        assert_eq!(new(x - 1e-9).exit, Exit::Pt, "{name}");
        let d = across(x, &new);
        smooth(&d, &format!("P_T = 0, {name}"));
        assert!(d[4][1] > 0.1, "{name}: the heating was expected to jump");
        // today's scheme stops from full rain
        let old = f(today());
        let x = border(0.01, 6.0, |u| old(u).exit == Exit::Ran);
        let d = across(x, &old);
        println!("    today: {:.2e}", d[4][0]);
        assert!(d[4][0] > 0.5, "{name}: today's scheme was expected to jump");
    }
}

/// Row 7, P_q = 0: the air made drier.
#[test]
fn no_jump_where_the_drying_ends() {
    for (name, planet, geo) in places() {
        let b = buoyancy(&geo, &deep(3.0, 0.3));
        let s = new_form();
        let f = |rh: f64| call(&s, &geo, &planet, &b, rh);
        let x = border(0.05, 1.0, |r| f(r).exit == Exit::Ran);
        assert_eq!(f(x - 1e-9).exit, Exit::Pq, "{name}");
        smooth(&across(x, f), &format!("P_q = 0, {name}"));
    }
}

/// Row 7, a new top level: the height without buoyancy rises across layer edges and levels.
#[test]
fn no_jump_where_the_top_passes_a_level() {
    for (name, planet, geo) in places() {
        let f = |s: SimplifiedBettsMiller| {
            let (planet, geo) = (&planet, &geo);
            move |end: f64| call(&s, geo, planet, &buoyancy(geo, &deep(3.0, end)), 0.95)
        };
        let new = f(new_form());
        let (low, high) = (0.55, 0.2);
        let (a, b) = (new(low).top, new(high).top);
        assert!(a > b + 3, "{name}: levels {a} to {b}");
        for k in b + 1..=a {
            // the edge: layer k − 1 joins with a share of zero
            let x = border(low, high, |e| new(e).top >= k);
            assert!(new(x - 1e-7).share.min(new(x + 1e-7).share) < 1e-4);
            smooth(&across(x, &new), &format!("edge above level {k}, {name}"));
            // the level: the crossing passes its centre
            let c = (geo.ph[k + 1] - geo.p[k]) / geo.dp[k];
            let above = |e: f64| {
                let d = new(e);
                d.top < k || (d.top == k && d.share >= c)
            };
            if above(low) {
                continue;
            }
            let x = border(low, high, above);
            smooth(&across(x, &new), &format!("centre of level {k}, {name}"));
        }
        let old = f(today());
        let a = old(low).top;
        let x = border(low, high, |e| old(e).top >= a);
        assert!(across(x, &old)[4][0] > 1e-3, "{name}: whole levels jump");
    }
}

/// Row 7, air stirred to exactly the parcel's temperature near the ground: a rounding error there
/// (±1e-13 K) decides nothing, neither under a deep buoyant layer nor under a lid.
#[test]
fn a_rounding_error_near_the_ground_decides_nothing() {
    for (name, planet, geo) in places() {
        let l = geo.p.len();
        let noisy = |s: &SimplifiedBettsMiller, shape: &Shape, sign: usize| {
            let mut b = buoyancy(&geo, shape);
            for (k, x) in b.iter_mut().enumerate().take(l - 1) {
                if geo.sigma[k] > 0.8 {
                    *x = if (sign >> (k % 5)) & 1 == 1 {
                        1e-13
                    } else {
                        -1e-13
                    };
                }
            }
            call(s, &geo, &planet, &b, 0.95)
        };
        let open = vec![(0.8, 0.0), (0.6, 3.0), (0.3, 3.0), (0.2, -8.0)];
        let lid = vec![(0.8, 0.0), (0.6, -3.0), (0.2, -8.0)];
        for (shape, rains) in [(&open, true), (&lid, false)] {
            let mut r: Vec<f64> = (0..32).map(|i| noisy(&new_form(), shape, i).rain).collect();
            r.sort_by(f64::total_cmp);
            assert!(r[31] - r[0] < 1e-9, "{name}: rain {} to {}", r[0], r[31]);
            assert_eq!(r[0] > 1.0, rains, "{name}: rain {}", r[0]);
        }
        // today's search ends at the noise
        let r: Vec<f64> = (0..32).map(|i| noisy(&today(), &open, i).rain).collect();
        let (lo, hi) = r
            .iter()
            .fold((9e9f64, 0f64), |m, &x| (m.0.min(x), m.1.max(x)));
        println!("{name}: today's rain {lo:.2} to {hi:.2} mm/day by the sign of 1e-13 K");
        assert!(hi - lo > 1.0);
    }
}

/// The gap the design names: two buoyant layers with a lid between them, the upper one growing.
/// Where both hold the same cumulated buoyancy the top moves from one to the other at once. The size
/// is printed; the single columns judge whether it matters.
#[test]
fn two_layers_of_equal_buoyancy_still_jump() {
    for (name, planet, geo) in places() {
        let s = new_form();
        let f = |up: f64| {
            let shape = vec![
                (0.95, 0.0),
                (0.85, 2.0),
                (0.75, 2.0),
                (0.65, -2.0),
                (0.6, -2.0),
                (0.5, up),
                (0.3, up),
                (0.2, -8.0),
            ];
            call(&s, &geo, &planet, &buoyancy(&geo, &shape), 0.95)
        };
        let upper = |u: f64| geo.sigma[f(u).top] < 0.5;
        let x = border(0.1, 5.0, upper);
        let (a, b) = (f(x - 1e-9), f(x + 1e-9));
        println!(
            "{name}: rain {:.2} (top σ {:.2}) to {:.2} mm/day (top σ {:.2})",
            a.rain, geo.sigma[a.top], b.rain, geo.sigma[b.top]
        );
        assert!(upper(5.0) && !upper(0.1));
    }
}

/// With one buoyant layer whose crossing lies on a layer edge the two searches agree.
#[test]
fn agrees_with_the_scan_on_a_layer_edge() {
    let (geo, planet) = (Geometry::l26(), Planet::earth());
    let l = geo.p.len();
    for m in [12, 15, 19] {
        // b = 2 K down to level m, and above it so that the zero lies on the edge of layer m
        let x = (geo.p[m] / geo.ph[m]).ln() / (geo.p[m] / geo.p[m - 1]).ln();
        let b: Vec<f64> = (0..l)
            .map(|k| match k {
                _ if k >= m => 2.0,
                _ if k == m - 1 => 2.0 - 2.0 / x,
                _ => -20.0,
            })
            .collect();
        for c in [DeepClosure::ShiftT, DeepClosure::LengthenTauQ] {
            let new = call(&scheme(CloudTop::MostBuoyancy, c), &geo, &planet, &b, 0.95);
            let old = call(&scheme(CloudTop::Scan, c), &geo, &planet, &b, 0.95);
            assert!(old.rain > 0.1 && old.top == m);
            assert!((new.rain - old.rain).abs() < 1e-9 * old.rain);
            for k in 0..l {
                assert!((new.dt[k] - old.dt[k]).abs() < 1e-15, "level {k}");
                assert!((new.dq[k] - old.dq[k]).abs() < 1e-18, "level {k}");
            }
        }
    }
}

/// A lid with less inhibition than the buoyancy above it does not end the convecting layer, one
/// with more does.
#[test]
fn the_lid_is_weighed_against_the_buoyancy_above() {
    let (geo, planet) = (Geometry::l26(), Planet::earth());
    let top = |s: &SimplifiedBettsMiller, up: f64| {
        let shape = vec![
            (0.95, 0.0),
            (0.88, 0.5),
            (0.8, -1.0),
            (0.7, -1.0),
            (0.6, up),
            (0.3, up),
            (0.2, -8.0),
        ];
        geo.sigma[call(s, &geo, &planet, &buoyancy(&geo, &shape), 0.95).top]
    };
    assert!(top(&today(), 3.0) > 0.8);
    assert!(top(&new_form(), 3.0) < 0.35);
    assert!(top(&new_form(), 0.05) > 0.8);
}

/// Finer layers bring the rain nearer to that of the finest, and the parts of layers are what does it.
#[test]
fn converges_with_finer_layers() {
    let planet = Planet::earth();
    let half = crate::primitive::vertical::L26_HALF;
    let fine = |n: usize| {
        let mut h = vec![half[0]];
        for w in half.windows(2) {
            h.extend((1..=n).map(|i| w[0] + (w[1] - w[0]) * i as f64 / n as f64));
        }
        Geometry::new(&h, 1e5)
    };
    let spread = |s: &SimplifiedBettsMiller, n: usize| {
        let (a, b) = (fine(n), fine(16));
        (0..20)
            .map(|i| {
                let shape = deep(3.0, 0.25 + 0.01 * i as f64);
                let r = |g: &Geometry| call(s, g, &planet, &buoyancy(g, &shape), 0.95).rain;
                (r(&a) / r(&b) - 1.0).abs()
            })
            .sum::<f64>()
            / 20.0
    };
    let e = [1, 2, 4].map(|n| spread(&new_form(), n));
    println!("mean error of the rain against 16 parts: {e:?}");
    assert!(e[2] < e[1] && e[1] < e[0]);
}

/// Random columns: water and energy close (checked in `call`) and the rain is never negative.
#[test]
fn random_columns_conserve() {
    let mut x = 12345u64;
    let mut rnd = || {
        x = x
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        (x >> 33) as f64 / (1u64 << 31) as f64
    };
    let mut ran = 0;
    for (_, planet, geo) in places() {
        for _ in 0..500 {
            let b: Vec<f64> = geo.p.iter().map(|_| 8.0 * rnd() - 3.5).collect();
            let rh = 0.3 + 0.7 * rnd();
            for c in [DeepClosure::ShiftT, DeepClosure::LengthenTauQ] {
                let d = call(&scheme(CloudTop::MostBuoyancy, c), &geo, &planet, &b, rh);
                assert!(d.rain >= 0.0);
                ran += usize::from(d.exit == Exit::Ran);
            }
        }
    }
    println!("{ran} of 4000 rained");
    assert!(ran > 400);
}
