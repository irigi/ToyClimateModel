//! Evaporation of drying bare soil (`[surface.land] soil_evaporation = "drying_layer"`, off by
//! default; docs/plans/land-soil-resistance.md).
//!
//! On the bare share b of the land tile a thin top store m \[kg m⁻²\] replaces Manabe's β. It is a
//! **part of the bucket W**, not extra water (0 ≤ m ≤ min(TEW, W)).
//!
//! - **Liquid** (FAO-56, Allen et al. 1998, ch. 7, eqs. 72–74): with the depletion D = TEW − m the
//!   evaporation is the fraction K of the potential evaporation, K = 1 for D ≤ REW, else
//!   (TEW − D)/(TEW − REW). TEW = 20, REW = 9 mm (loam, Example 31; Table 19: 16–22 and 8–10).
//! - **K is defined against potential evaporation**, the model's β against the exchange at the
//!   actual, warmer skin. At the same available energy (radiation less ground heat)
//!   β_l = K / (1 + ε′(1 − K)), ε′ = (L/c_p)(Δq_sat/ΔT) / (1 + 4σT_s³/(ρ c_p C_H|V|)); compare Milly
//!   (1992), eqs. 18 and 23. Δq_sat/ΔT is the slope between the skin and the wet surface of the
//!   same energy.
//! - **Vapour** through the dry layer (CLM5 technical note, eqs. 5.76–5.81):
//!   β_v = (1 − K)/(1 + r C_H|V|), r = δ/(D_v τ), δ = 15 mm, D_v = 2.12e-5 (T/273.15)^1.75 (p₀/p)
//!   m² s⁻¹, τ = Φ_a² (Φ_a/Φ)^(3/B). The factor p₀/p is not in CLM5 (diffusion in a gas; the
//!   SURFEX documentation has it). Texture: loam, 43 % sand and 18 % clay.
//!
//! The depths are fits to Earth's farm soils with liquid water at 1 g; at another gravity they are
//! wrong by an unknown amount. Limits: no soil ice, one texture for all land.

use crate::physics::condensation::Condensable;
use crate::physics::radiation::STEFAN_BOLTZMANN;
use crate::planet::Planet;

/// Reference pressure of the vapour diffusivity \[Pa\].
const P0: f64 = 101_325.0;
/// Texture of the dry layer: sand and clay \[%\] (loam).
const SAND: f64 = 43.0;
const CLAY: f64 = 18.0;

/// Parameters, the same for every cell.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct DryingParams {
    /// Total evaporable water TEW and its readily evaporable part REW \[kg m⁻²\].
    pub tew: f64,
    pub rew: f64,
    /// Thickness of the dry layer δ \[m\].
    pub depth: f64,
    /// Vapour diffusivity in the air at 273.15 K and 1013.25 hPa \[m² s⁻¹\].
    pub diffusivity: f64,
}

impl Default for DryingParams {
    fn default() -> Self {
        DryingParams {
            tew: 20.0,
            rew: 9.0,
            depth: 0.015,
            diffusivity: 2.12e-5,
        }
    }
}

/// Tortuosity τ of the dry layer (CLM5 eqs. 5.78–5.80, 7.x for the texture): saturated water content
/// Φ = 0.489 − 0.00126 sand, B = 2.91 + 0.159 clay, suction at saturation
/// 10^(1.88 − 0.0131 sand) cm, air-dry at 10⁷ mm.
pub fn tortuosity() -> f64 {
    let phi = 0.489 - 0.00126 * SAND;
    let b = 2.91 + 0.159 * CLAY;
    let psi_sat = 10.0 * 10f64.powf(1.88 - 0.0131 * SAND);
    let air = phi - phi * (psi_sat / 1e7).powf(1.0 / b);
    air * air * (air / phi).powf(3.0 / b)
}

/// Smallest TEW − REW \[kg m⁻²\]: the ground evaporates like water down to this store, so it must
/// hold more than one step can take (1000 W m⁻² for an hour are 1.4 kg m⁻² of water).
const MIN_FALLING: f64 = 3.0;

impl DryingParams {
    /// 0 < REW, REW + [`MIN_FALLING`] ≤ TEW ≤ the bucket's capacity, δ and D_v positive.
    pub fn check(&self, capacity: f64) -> Result<(), String> {
        let ok = self.rew > 0.0
            && self.tew - self.rew >= MIN_FALLING
            && self.tew <= capacity
            && self.depth > 0.0
            && self.diffusivity > 0.0
            && self.depth.is_finite()
            && self.diffusivity.is_finite();
        if ok {
            Ok(())
        } else {
            Err(
                "[surface.land] drying_layer needs 0 < readily_evaporable, evaporable_water at \
                 least 3 kg/m2 above it and not above bucket_capacity, and positive dry_layer and vapour_diffusivity"
                    .into(),
            )
        }
    }

    /// K of FAO-56 eq. 74 for the top store `m`; exactly 1 while D ≤ REW.
    pub fn wetness(&self, m: f64) -> f64 {
        if self.tew - m <= self.rew {
            1.0
        } else {
            (m / (self.tew - self.rew)).clamp(0.0, 1.0)
        }
    }

    /// Resistance r of the dry layer \[s m⁻¹\] at temperature `t` and pressure `p`.
    pub fn resistance(&self, t: f64, p: f64) -> f64 {
        let dv = self.diffusivity * (t / 273.15).powf(1.75) * (P0 / p);
        self.depth / (dv * tortuosity())
    }
}

/// The scheme's state on the grid.
#[derive(Debug, Clone)]
pub struct DryingLayer {
    pub params: DryingParams,
    /// Bare share b of each cell's land.
    pub bare: Vec<f64>,
    /// Water of the top store m \[kg m⁻² of bare ground\].
    pub top: Vec<f64>,
}

impl DryingLayer {
    /// Fill the top store from the bucket: m = min(TEW, W).
    pub fn fill(&mut self, bucket: &[f64]) {
        self.top.clear();
        self.top
            .extend(bucket.iter().map(|w| w.min(self.params.tew)));
    }

    /// Water balance of the top store of point `p` over a step: `liquid` \[kg m⁻² of land\] left it
    /// from the bare share, `inflow` \[kg m⁻²\] of rain, melt and dew came in; `bucket` is W after
    /// the step. What the vapour path and the covered share took came from below m while there was
    /// any.
    pub fn advance(&mut self, p: usize, liquid: f64, inflow: f64, bucket: f64) {
        let b = self.bare[p];
        let out = if b > 0.0 { liquid / b } else { 0.0 };
        self.top[p] = (self.top[p] - out + inflow)
            .min(self.params.tew)
            .min(bucket);
    }
}

/// What the surface solve needs of a land tile with drying bare soil.
#[derive(Debug, Clone, Copy)]
pub struct BareTile {
    pub params: DryingParams,
    /// Snow cover of the land, bare share of the rest, Manabe's β of the covered share.
    pub snow: f64,
    pub bare: f64,
    pub beta_cover: f64,
    /// Top store and bucket \[kg m⁻²\].
    pub top: f64,
    pub bucket: f64,
    /// Latent heat of fusion of the condensable \[J/kg\].
    pub lf: f64,
    /// Vapour condenses on the ground in this step: β = 1. Set by the surface solve from the sign
    /// of the flux it finds, which does not depend on β.
    pub dew: bool,
    /// Outputs: shares of the tile's β that belong to the snow and to the liquid of the top store.
    pub share_snow: f64,
    pub share_top: f64,
}

/// The air and the exchange a tile sees.
#[derive(Debug, Clone, Copy)]
pub struct Exchange<'a> {
    pub planet: &'a Planet,
    pub cond: &'a Condensable,
    /// Surface pressure \[Pa\], air density \[kg m⁻³\], C_H|V| \[m s⁻¹\], humidity of the air.
    pub ps: f64,
    pub rho: f64,
    pub chv: f64,
    pub qa: f64,
    /// Physics step \[s\].
    pub dt: f64,
}

impl BareTile {
    /// (β_l, β_v) of the bare ground at skin temperature `ts`.
    pub fn bare_beta(&self, x: &Exchange, ts: f64) -> (f64, f64) {
        let qs = x.cond.qsat(x.planet, ts, x.ps);
        let k = self.params.wetness(self.top);
        // wet ground holds at least TEW − REW, more than a step can take (`check`)
        if self.dew || k >= 1.0 {
            return (1.0, 0.0);
        }
        // slope of q_sat between the skin and the wet surface of the same available energy
        let cp = x.planet.cp;
        let lcp = x.cond.latent_heat / cp;
        let rad = if x.chv > 0.0 {
            1.0 + 4.0 * STEFAN_BOLTZMANN * ts.powi(3) / (x.rho * cp * x.chv)
        } else {
            f64::INFINITY
        };
        let mut slope = x.cond.dqsat_dt(x.planet, qs, ts, x.ps);
        for _ in 0..3 {
            // E/(ρ C_H|V|) per K: E_p − E = (1 − K) E_p
            let ep = (qs - x.qa) / (1.0 + lcp * slope / rad * (1.0 - k));
            let cooler = (1.0 - k) * ep * lcp / rad;
            if cooler > 1e-6 {
                slope = (qs - x.cond.qsat(x.planet, ts - cooler, x.ps)) / cooler;
            }
        }
        let bl = k / (1.0 + lcp * slope / rad * (1.0 - k));
        let bv = (1.0 - k) / (1.0 + self.params.resistance(ts, x.ps) * x.chv);
        // at most a quarter of a store in one step, for a saturated skin over dry air
        let most = 4.0 * x.rho * x.chv * qs * x.dt;
        if most > 0.0 {
            (bl.min(self.top / most), bv.min(self.bucket / most))
        } else {
            (bl, bv)
        }
    }

    /// β of the whole tile; sets the shares of the snow and of the top store.
    pub fn tile_beta(&mut self, x: &Exchange, ts: f64) -> f64 {
        let (bl, bv) = self.bare_beta(x, ts);
        let free = 1.0 - self.snow;
        let beta = self.snow + free * (self.bare * (bl + bv) + (1.0 - self.bare) * self.beta_cover);
        let share = |s: f64| if beta > 0.0 { s / beta } else { 0.0 };
        self.share_snow = share(self.snow);
        self.share_top = share(free * self.bare * bl);
        beta
    }
}

#[cfg(test)]
#[path = "drying_layer_tests.rs"]
mod tests;
