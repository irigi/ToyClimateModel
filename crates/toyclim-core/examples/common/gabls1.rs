//! The published stable boundary layer case GABLS1 on the single-column model (docs/plans/stable-column.md;
//! Cuxart et al. 2006, Boundary-Layer Meteorol. 118, 273–303, section 2; Beare et al. 2006, same volume,
//! 247–272, section 2). What the `[scm]` keys cannot say is set from outside through the column's public
//! fields: the initial profile, the falling ground temperature, the exact Coriolis parameter. Shared by
//! `examples/gabls1.rs` and `tests/gabls1.rs`. Another mixing rule: [`Case::use_rule`].

use toyclim_core::config::Config;
use toyclim_core::primitive::vertical::L26_HALF;
use toyclim_core::scm::Scm;

#[path = "stable_law.rs"]
pub mod stable_law;
use stable_law::{Rule, StableLaw};

/// Case constants (Cuxart et al. 2006, pp. 276–277).
pub const U_GEO: f64 = 8.0;
pub const CORIOLIS: f64 = 1.39e-4;
pub const T_START: f64 = 265.0;
/// Cooling of the ground \[K/s\].
pub const COOLING: f64 = 0.25 / 3600.0;
pub const HOURS: f64 = 9.0;
/// Reference temperature of the Obukhov length \[K\].
pub const THETA_REF: f64 = 263.5;
/// Top of the well-mixed layer \[m\] and gradient above \[K/m\].
const MIXED: f64 = 100.0;
const GRADIENT: f64 = 0.01;
/// Height up to which the fine layers are equal \[m\].
const DOMAIN: f64 = 400.0;

const CASE: &str = r#"
schema = 2
description = "GABLS1 driver"
model = "scm"
truncation = 21
levels = "L26"
length = "9h"
output_every = "1h"
[scm]
lat = 73.0
dt = "10s"
t_air = 265.0
wind = [8.0, 0.0]
wind_mode = "geostrophic"
[scm.surface]
kind = "ocean"
fixed = true
t_initial = 265.0
[star]
t_eff = 5772.0
luminosity = 1.0
mass = 1.0
[orbit]
semi_major_axis = 1.0
eccentricity = 0.0
obliquity = 0.0
spin = "free"
[planet]
preset = "earth"
gravity = 9.81
[atmosphere]
surface_pressure = 101320.0
composition = { N2 = 0.7808, O2 = 0.2095, Ar = 0.0093, CO2 = 0.0004 }
gas_constant = 287.04
cp = 1004.64
[radiation]
scheme = "none"
[convection]
scheme = "none"
[boundary_layer]
scheme = "kprofile"
z0_ocean = [0.1, 0.1]
"#;

/// Potential temperature of the start, against the surface pressure.
pub fn theta0(z: f64) -> f64 {
    T_START + GRADIENT * (z - MIXED).max(0.0)
}

/// (p/p_s)^κ at height `z` in the initial state, from dΠ/dz = −g/(c_p θ).
fn exner(z: f64, g_cp: f64) -> f64 {
    1.0 - g_cp * (z.min(MIXED) / T_START + (theta0(z) / T_START).ln() / GRADIENT)
}

/// Inverse of [`exner`].
fn height(pi: f64, g_cp: f64) -> f64 {
    let i = (1.0 - pi) / g_cp;
    let low = MIXED / T_START;
    if i <= low {
        i * T_START
    } else {
        MIXED + T_START * (((i - low) * GRADIENT).exp() - 1.0) / GRADIENT
    }
}

/// Equal layers of `dz` up to 400 m, then layers that grow by a constant factor of at most 1.2 until
/// they meet a half level of L26 (the second above 400 m), then L26. From the ground up, \[m\].
fn fine_heights(dz: f64, meet: f64) -> Vec<f64> {
    let n = (DOMAIN / dz).round() as usize;
    let mut z: Vec<f64> = (0..=n).map(|i| i as f64 * dz).collect();
    let span = meet - z[n];
    let sum = |r: f64, m: i32| (1..=m).map(|i| dz * r.powi(i)).sum::<f64>();
    let m = (1..)
        .find(|&m| sum(1.2, m) >= span)
        .expect("a number of layers");
    let (mut lo, mut hi) = (0.5, 1.2);
    for _ in 0..80 {
        let r = 0.5 * (lo + hi);
        if sum(r, m) < span {
            lo = r;
        } else {
            hi = r;
        }
    }
    for i in 1..m {
        z.push(z[n] + sum(hi, i));
    }
    z.push(meet);
    z
}

/// Means over the ninth hour, one entry per layer (top first).
#[derive(Default, Clone)]
pub struct Means {
    pub theta: Vec<f64>,
    pub u: Vec<f64>,
    pub v: Vec<f64>,
    /// Kinematic fluxes through the lower limit of the layer \[m²/s²\], \[K m/s\], positive upward.
    pub uw: Vec<f64>,
    pub vw: Vec<f64>,
    pub wth: Vec<f64>,
}

/// One step's surface values.
#[derive(Debug, Clone, Copy, Default)]
pub struct Surface {
    /// End of the step \[s\], ground temperature \[K\].
    pub time: f64,
    pub ts: f64,
    /// Depth by the 5 % rule and the scheme's own \[m\].
    pub h: f64,
    pub pblh: f64,
    pub ustar: f64,
    pub wth: f64,
    /// Surface stress \[m²/s²\] along and across the geostrophic wind.
    pub tau: [f64; 2],
    /// Energy of the step not accounted for \[W/m²\]. With `frictional_heating = false` the scheme drops
    /// the wind energy it destroys; that known loss is added back here.
    pub residual: f64,
}

pub struct Case {
    pub m: Scm,
    /// Half-level heights in the initial state, from the ground up (all but the infinite top) \[m\].
    pub z_half: Vec<f64>,
    pub z_full: Vec<f64>,
    kappa: f64,
    /// The scheme warms the air by what friction takes from the wind.
    friction: bool,
    index: [usize; 4],
}

impl Case {
    /// `dz`: layers below 400 m \[m\]; None = the model's own L26. `keys`: lines for [boundary_layer].
    pub fn new(dz: Option<f64>, dt: f64, keys: &str) -> Case {
        let text = CASE.replace("dt = \"10s\"", &format!("dt = \"{dt}s\"")) + keys + "\n";
        let mut cfg = Config::parse(&text).expect("case");
        let mut m = Scm::from_config(&cfg).expect("column");
        let kappa = m.planet.kappa();
        let g_cp = m.planet.gravity / m.planet.cp;
        let z_of = |s: f64| height(s.powf(kappa), g_cp);
        if let Some(dz) = dz {
            let above: Vec<usize> = (1..L26_HALF.len())
                .rev()
                .filter(|&k| z_of(L26_HALF[k]) > DOMAIN)
                .collect();
            let join = above[1];
            let mut half = L26_HALF[..join].to_vec();
            half.extend(
                fine_heights(dz, z_of(L26_HALF[join]))
                    .iter()
                    .rev()
                    .map(|&z| exner(z, g_cp).powf(1.0 / kappa)),
            );
            cfg.sigma_half = Some(half);
            m = Scm::from_config(&cfg).expect("fine column");
        }
        m.settings.lat = (CORIOLIS / (2.0 * m.planet.rotation_rate)).asin();
        let l = m.state.nlev;
        for k in 0..l {
            // mean of the printed profile over the layer's mass
            let (a, b) = (m.sigma_half[k], m.sigma_half[k + 1]);
            let n = 4000;
            let mean = (0..n)
                .map(|i| theta0(z_of(a + (b - a) * (i as f64 + 0.5) / n as f64)))
                .sum::<f64>()
                / n as f64;
            m.state.t[k] = mean * m.sigma[k].powf(kappa);
            m.state.u[k] = U_GEO;
            m.state.v[k] = 0.0;
        }
        let index = ["shf", "tauu", "tauv", "pblh"].map(|n| m.diag_index(n).expect("diagnostic"));
        let z_half = m.sigma_half[1..].iter().rev().map(|&s| z_of(s)).collect();
        let z_full = m.sigma.iter().map(|&s| z_of(s)).collect();
        Case {
            m,
            z_half,
            z_full,
            kappa,
            friction: !keys.contains("frictional_heating = false"),
            index,
        }
    }

    /// Put [`StableLaw`] in the place of the model's boundary layer, with the same `keys`.
    pub fn use_rule(&mut self, rule: Rule, keys: &str) {
        let block = CASE.split("[boundary_layer]\n").nth(1).expect("block");
        let mut t: toml::Table = format!("{block}{keys}\n").parse().expect("keys");
        t.remove("scheme");
        let base = toyclim_core::physics::kprofile(&t).expect("boundary layer");
        let i = self
            .m
            .schemes
            .iter()
            .position(|s| s.name() == "kprofile_boundary_layer");
        self.m.schemes[i.expect("the boundary layer")] = Box::new(StableLaw { base, rule });
    }

    pub fn theta(&self) -> Vec<f64> {
        let m = &self.m;
        (0..m.state.nlev)
            .map(|k| m.state.t[k] / m.sigma[k].powf(self.kappa))
            .collect()
    }

    /// Upward fluxes through the lower limit of every layer in the step that led from `old` to the
    /// present state: momentum \[Pa\] and heat \[W/m²\], summed from the top; and
    /// the wind energy lost for good \[W/m²\]. The column has turned the
    /// wind after the mixing; the turn is undone. The heat of friction stays in its layer and is no flux.
    fn fluxes(&self, old: &toyclim_core::physics::column::ColumnState) -> ([Vec<f64>; 3], f64) {
        let m = &self.m;
        let (dt, cp, g) = (m.settings.dt, m.planet.cp, m.planet.gravity);
        let (s, c) = (CORIOLIS * dt).sin_cos();
        let mut out = [vec![], vec![], vec![]];
        let (mut sum, mut lost) = ([0.0; 3], 0.0);
        for k in 0..old.nlev {
            let (a, b) = (m.state.u[k] - U_GEO, m.state.v[k]);
            let (u, v) = (U_GEO + c * a - s * b, s * a + c * b);
            let kinetic = 0.5 * (u * u + v * v - old.u[k] * old.u[k] - old.v[k] * old.v[k]);
            lost -= if self.friction {
                0.0
            } else {
                kinetic * m.dp[k] / g / dt
            };
            let warm = cp * (m.state.t[k] - old.t[k]) + if self.friction { kinetic } else { 0.0 };
            for (i, x) in [u - old.u[k], v - old.v[k], warm].into_iter().enumerate() {
                sum[i] += x * m.dp[k] / g / dt;
                out[i].push(sum[i]);
            }
        }
        (out, lost)
    }

    /// Set the ground to its temperature at the end of the step and take the step.
    pub fn step(&mut self, mut means: Option<(&mut Means, f64)>) -> Surface {
        let old = self.m.state.clone();
        let dt = self.m.settings.dt;
        self.m.surface.t_ml[0] = T_START - COOLING * (self.m.time + dt);
        let r = self.m.step();
        let m = &self.m;
        let l = old.nlev;
        let (rd, cp) = (m.planet.gas_constant, m.planet.cp);
        let ([fu, fv, fh], lost) = self.fluxes(&old);
        let t_at = |k: usize| {
            if k + 1 == l {
                r.ts
            } else {
                0.5 * (m.state.t[k] + m.state.t[k + 1])
            }
        };
        let rho: Vec<f64> = (0..l).map(|k| m.ph[k + 1] / (rd * t_at(k))).collect();
        // depth: from the ground up, where the stress first falls to 5 % of its surface value
        let tau: Vec<f64> = (0..l).rev().map(|k| fu[k].hypot(fv[k]) / rho[k]).collect();
        let limit = 0.05 * tau[0];
        let i = (1..l)
            .find(|&i| tau[i] <= limit)
            .expect("no stress at the top");
        let x = (tau[i - 1] - limit) / (tau[i - 1] - tau[i]);
        let h = (self.z_half[i - 1] + x * (self.z_half[i] - self.z_half[i - 1])) / 0.95;
        let [shf, tx, ty, blh] = self.index.map(|i| r.diag[i]);
        let ground = rho[l - 1];
        if let Some((a, w)) = &mut means {
            let add = |x: &mut Vec<f64>, f: &dyn Fn(usize) -> f64| {
                x.resize(l, 0.0);
                for (k, y) in x.iter_mut().enumerate() {
                    *y += *w * f(k);
                }
            };
            // the state counts as the mean of the step's two ends
            let pi = |k: usize| m.sigma[k].powf(self.kappa);
            add(&mut a.theta, &|k| 0.5 * (old.t[k] + m.state.t[k]) / pi(k));
            add(&mut a.u, &|k| 0.5 * (old.u[k] + m.state.u[k]));
            add(&mut a.v, &|k| 0.5 * (old.v[k] + m.state.v[k]));
            add(&mut a.uw, &|k| fu[k] / rho[k]);
            add(&mut a.vw, &|k| fv[k] / rho[k]);
            add(&mut a.wth, &|k| {
                fh[k] / (rho[k] * cp * m.sigma_half[k + 1].powf(self.kappa))
            });
        }
        Surface {
            time: r.time,
            ts: r.ts,
            h,
            pblh: blh,
            ustar: (tx.hypot(ty) / ground).sqrt(),
            wth: shf / (ground * cp),
            tau: [tx / ground, ty / ground],
            residual: r.energy_residual + lost,
        }
    }

    /// The nine hours. Returns every step and the means of the ninth hour.
    pub fn run(&mut self) -> (Vec<Surface>, Means) {
        let dt = self.m.settings.dt;
        let (n, hour) = ((HOURS * 3600.0 / dt).round() as usize, 3600.0 / dt);
        assert!((hour - hour.round()).abs() < 1e-9, "whole steps per hour");
        let mut means = Means::default();
        let steps = (0..n)
            .map(|i| {
                let last = i >= n - hour.round() as usize;
                self.step(last.then_some((&mut means, 1.0 / hour)))
            })
            .collect();
        (steps, means)
    }
}
