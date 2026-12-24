//! Vegetation, two plant types (PV, SPEC.md §9.4.10; design: docs/pv-vegetation-design.md,
//! sources: docs/papers/vecode.md).
//!
//! **State** per land point, after VECODE (Brovkin et al. 2002, Global Biogeochem. Cycles 16,
//! 1139, Appendix A, eqs. A8–A10): tree fraction f and vegetated fraction v of the land, f ≤ v;
//! grass g = v − f, bare 1 − v.
//!
//! **Equilibrium** from one orbit's climatology ([`AnnualClimate`]):
//! - trees, Brovkin, Ganopolski & Svirezhev (1997, Ecol. Model. 101, 251), eq. (2), p. 255:
//!   f_B = f_max (1 − e^{−β(T−T_min)}) P^α / (P^α + a e^{γ(T−T_min)}), T the mean annual
//!   temperature \[°C\], P the annual precipitation \[mm/yr\]; p. 257: f_max = 0.95, α = 3,
//!   T_min = −15 °C, a = 2.6e6, β = 0.45, γ = 0.155;
//! - vegetated fraction, VECODE as given by Bathiany, Claussen & Fraedrich (2012, Clim. Dyn.
//!   38, 1775), eq. (1), p. 1777: v* = 1 − d*, d* = 1 for P < P₁, 0 for P > P₂, else
//!   1.03 / (1 + α_d ((P − P₁)/e^{γδ})²) − 0.03, P₁ = β_d e^{γδ/2},
//!   P₂ = P₁ + e^{γδ}/√(0.03 α_d), δ = GDD₀ − 900 K d; α_d = 0.0011, β_d = 28 mm/yr,
//!   γ = 1.7e-4 (K d)⁻¹;
//! - trees, alternative (`[vegetation] tree_form = "gdd_a11"`, off by default; owner decision on
//!   questions 43, 46 and 47, ruling 5): the structure of Brovkin et al. (2002) eq. (A11) in the
//!   growing degree-days G = GDD₀ \[K d\]: f_G = f_max (1 − e^{−c(G−G_min)}) P^a /
//!   (P^a + a_for (G−G_min)² e^{b(G−G_min)}) for G > G_min, else 0; f_max = 0.95 and
//!   G_min = 800 K d published (Table 3). **c, a, a_for, b are an assumption:** the paper lists them
//!   as "const." without values, and they were fitted to the 1997 form over Earth's present land
//!   (`tools/fit_tree_gdd.py`, `docs/papers/tree_gdd_fit.json`, `docs/tuning.md`): c = 1.0 sits
//!   at the fit's upper bound, a = 3.148, a_for = 34.18, b = 3.73e-5 (K d)⁻¹. The area-weighted
//!   rms difference to the 1997 form over Earth's land, 0.158, is accepted as the intended effect
//!   of G_min (owner, question 47 (a)): no trees where the summer is too short, whatever the
//!   annual mean, and trees where a cold mean comes with a warm summer;
//! - f* = min(f_tree, v*) (keeps grass ≥ 0; the two forms come from different fits);
//! - f* = v* = 0 where the climatology has no snow-free time (owner, question 36 (d): no
//!   vegetation under permanent snow or ice, from the model's own state). Neither form gives
//!   zero there by itself: f_B needs only T̄ > −15 °C, and v* has no temperature cut-off at all
//!   (GDD₀ only moves its precipitation thresholds; at GDD₀ = 0, P₁ = 26 mm/yr), because VECODE
//!   treats ice as a land type of its own (CLIMBER-2: glaciers beside trees, grass, desert).
//!
//! **Dynamics** (Brovkin et al. 2002, A8–A10): df/dt = (f* − f)/τ_t, dv/dt = (v* − v)/τ_v with
//! τ_v = τ_g for v ≥ v_min = 0.1, τ_t below; integrated exactly over a step, then f ← min(f, v).
//! τ_t = 100 yr, τ_g = 10 yr **[knobs]**: VECODE derives τ from NPP and publishes no fixed value;
//! these are the ends of the ranges of Claussen et al. (1999, GRL 26, 2037), p. 2039. They are in
//! physical time (seconds; a "year" here is 365.25 days of 86 400 s), never in the planet's own
//! orbits (owner, question 36 (b)).
//!
//! Surface parameters from the fractions: [`cover`]. Climatology and the asynchronous
//! iteration: [`climate`].

pub mod climate;
pub mod cover;
#[cfg(test)]
mod restart_tests;
#[cfg(test)]
mod tests;
#[cfg(test)]
mod tree_form_tests;

pub use climate::{AnnualClimate, ClimateAccumulator};
pub use cover::Cover;

use super::albedo::{blend, Bands};
use super::Surface;

/// Seconds per day and days per "year" for the calendar-free conversions (design note §2):
/// plants count time in days, so P is in mm per 365.25 days and GDD₀ is normalised to 365.25
/// days on every planet.
pub const DAY: f64 = 86_400.0;
pub const DAYS_PER_YEAR: f64 = 365.25;
/// Seconds per "year" of [`DAYS_PER_YEAR`] days.
pub const YEAR: f64 = DAY * DAYS_PER_YEAR;

/// Smoothing constants of Bathiany et al. (2012) eq. (1) (d* = 1.03/(…) − 0.03).
const VEG_SMOOTH_NUM: f64 = 1.03;
const VEG_SMOOTH_OFF: f64 = 0.03;

/// Vegetation knobs (sources in the module doc and docs/papers/vecode.md).
#[derive(Debug, Clone)]
pub struct VegetationParams {
    /// Brovkin et al. (1997) eq. (2): f_max, α, T_min \[°C\], a \[(mm/yr)^α\], β, γ \[K⁻¹\].
    pub tree_fmax: f64,
    pub tree_alpha: f64,
    pub tree_t_min: f64,
    pub tree_a: f64,
    pub tree_beta: f64,
    pub tree_gamma: f64,
    /// Which tree form ([`TreeForm`]; the 1997 form by default).
    pub tree_form: TreeForm,
    /// GDD form (module doc): f_max is `tree_fmax`; G_min \[K d\] published, c \[(K d)⁻¹\],
    /// a, a_for \[(mm/yr)^a (K d)⁻²\], b \[(K d)⁻¹\] fitted (an assumption).
    pub tree_g_min: f64,
    pub tree_gdd_c: f64,
    pub tree_gdd_a: f64,
    pub tree_gdd_a_for: f64,
    pub tree_gdd_b: f64,
    /// Bathiany et al. (2012) eq. (1): α_d \[(mm/yr)⁻²\], β_d \[mm/yr\], γ \[(K d)⁻¹\], GDD offset
    /// \[K d\].
    pub veg_alpha: f64,
    pub veg_beta: f64,
    pub veg_gamma: f64,
    pub veg_gdd_min: f64,
    /// Relaxation times of trees and grass \[s\] and the v threshold of the τ switch.
    pub tau_tree: f64,
    pub tau_grass: f64,
    pub v_min: f64,
    /// Snow-free albedo \[visible, near-IR\] of trees and grass (BATS, Dickinson et al. 1993,
    /// NCAR/TN-387, Table 2, types 3 and 2: 0.05 / 0.23 and 0.10 / 0.30). Bare soil takes the
    /// cell's bare-land albedo.
    pub albedo_tree: Bands,
    pub albedo_grass: Bands,
    /// Momentum roughness \[m\]: trees 1.0, grass 0.02 (BATS Table 2, types 3 and 2), bare 0.004
    /// (Brovkin et al. 1998, JGR 103, 31613, Table 2, desert).
    pub z0_tree: f64,
    pub z0_grass: f64,
    pub z0_bare: f64,
    /// Bucket capacity per type \[kg m⁻²\]: 250 / 150 / 100 (LOVECLIM bucket depths 0.25 / 0.15 /
    /// 0.10 m, Goosse et al. 2010, GMD 3, 603, Table 3).
    pub bucket_tree: f64,
    pub bucket_grass: f64,
    pub bucket_bare: f64,
    /// Snow masking by the canopy: fraction of the trees covered by snow d/(k z₀ₜ + d), d the
    /// snow depth, k = 10 (BATS p. 45, F_sn).
    pub canopy_snow_factor: f64,
}

impl Default for VegetationParams {
    fn default() -> Self {
        VegetationParams {
            tree_fmax: 0.95,
            tree_alpha: 3.0,
            tree_t_min: -15.0,
            tree_a: 2.6e6,
            tree_beta: 0.45,
            tree_gamma: 0.155,
            tree_form: TreeForm::Brovkin1997,
            tree_g_min: 800.0,
            // as fitted (docs/papers/tree_gdd_fit.json), full precision; c at the bound 1.0
            tree_gdd_c: 0.9999999999717322,
            tree_gdd_a: 3.147661493771708,
            tree_gdd_a_for: 34.18444511117607,
            tree_gdd_b: 3.726830288086632e-05,
            veg_alpha: 0.0011,
            veg_beta: 28.0,
            veg_gamma: 1.7e-4,
            veg_gdd_min: 900.0,
            tau_tree: 100.0 * YEAR,
            tau_grass: 10.0 * YEAR,
            v_min: 0.1,
            albedo_tree: [0.05, 0.23],
            albedo_grass: [0.10, 0.30],
            z0_tree: 1.0,
            z0_grass: 0.02,
            z0_bare: 0.004,
            bucket_tree: 250.0,
            bucket_grass: 150.0,
            bucket_bare: 100.0,
            canopy_snow_factor: 10.0,
        }
    }
}

impl VegetationParams {
    /// Equilibrium tree fraction of Brovkin et al. (1997) eq. (2) for the mean annual
    /// temperature `t_c` \[°C\] and precipitation `p_mm` \[mm/yr\] (0 at or below T_min).
    pub fn tree_equilibrium(&self, t_c: f64, p_mm: f64) -> f64 {
        let x = t_c - self.tree_t_min;
        if x <= 0.0 || p_mm <= 0.0 {
            return 0.0;
        }
        let f1 = 1.0 - (-self.tree_beta * x).exp();
        let pa = p_mm.powf(self.tree_alpha);
        let f2 = self.tree_a * (self.tree_gamma * x).exp();
        self.tree_fmax * f1 * pa / (pa + f2)
    }

    /// Equilibrium tree fraction of the GDD form (module doc) for growing degree-days `gdd0`
    /// \[K d\] and precipitation `p_mm` \[mm/yr\] (0 at or below G_min).
    pub fn tree_equilibrium_gdd(&self, gdd0: f64, p_mm: f64) -> f64 {
        let x = gdd0 - self.tree_g_min;
        if x <= 0.0 || p_mm <= 0.0 {
            return 0.0;
        }
        let f1 = 1.0 - (-self.tree_gdd_c * x).exp();
        let pa = p_mm.powf(self.tree_gdd_a);
        let f2 = self.tree_gdd_a_for * x * x * (self.tree_gdd_b * x).exp();
        self.tree_fmax * f1 * pa / (pa + f2)
    }

    /// Equilibrium vegetated fraction of Bathiany et al. (2012) eq. (1) for growing degree-days
    /// `gdd0` \[K d\] and precipitation `p_mm` \[mm/yr\].
    pub fn vegetated_equilibrium(&self, gdd0: f64, p_mm: f64) -> f64 {
        let delta = gdd0 - self.veg_gdd_min;
        let e = (self.veg_gamma * delta).exp();
        let p1 = self.veg_beta * (0.5 * self.veg_gamma * delta).exp();
        let p2 = p1 + e / (VEG_SMOOTH_OFF * self.veg_alpha).sqrt();
        let d = if p_mm < p1 {
            1.0
        } else if p_mm > p2 {
            0.0
        } else {
            let r = (p_mm - p1) / e;
            (VEG_SMOOTH_NUM / (1.0 + self.veg_alpha * r * r) - VEG_SMOOTH_OFF).max(0.0)
        };
        1.0 - d
    }

    /// Equilibrium (f*, v*) for one orbit's climate: bare under permanent snow or ice (a
    /// snow-free season of zero length; owner, question 36 (d)), else the two forms.
    pub fn equilibrium(&self, c: &AnnualClimate) -> (f64, f64) {
        if c.snow_free <= 0.0 {
            return (0.0, 0.0);
        }
        let p_mm = c.precip_mm_per_year();
        let v = self.vegetated_equilibrium(c.gdd0, p_mm);
        let f = match self.tree_form {
            TreeForm::Brovkin1997 => self.tree_equilibrium(c.t_mean - 273.15, p_mm),
            TreeForm::GddA11 => self.tree_equilibrium_gdd(c.gdd0, p_mm),
        }
        .min(v);
        (f, v)
    }

    /// Relaxation time of v at vegetated fraction `v` \[s\].
    pub fn tau_vegetated(&self, v: f64) -> f64 {
        if v >= self.v_min {
            self.tau_grass
        } else {
            self.tau_tree
        }
    }
}

/// Tree equilibrium form (`[vegetation] tree_form`).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TreeForm {
    /// Brovkin et al. (1997) eq. (2) in the mean annual temperature (`"brovkin1997"`, default).
    Brovkin1997,
    /// The Brovkin et al. (2002) A11 structure in GDD₀, fitted constants (`"gdd_a11"`).
    GddA11,
}

impl TreeForm {
    pub fn parse(s: &str) -> Result<Self, String> {
        match s {
            "brovkin1997" => Ok(TreeForm::Brovkin1997),
            "gdd_a11" => Ok(TreeForm::GddA11),
            o => Err(format!(
                "[vegetation] tree_form = \"{o}\": expected \"brovkin1997\" or \"gdd_a11\""
            )),
        }
    }
}

/// Start state of the fractions (`[vegetation] init`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Init {
    /// f = v = 1 on land that is not glacier.
    Forest,
    /// f = v = 0.
    Desert,
    /// Bare during the first orbit, then f*, v* of its climatology.
    Diagnosed,
    /// Observed or generated map (3-D only).
    Map(String),
}

impl Init {
    pub fn parse(s: &str) -> Result<Self, String> {
        match s {
            "forest" => Ok(Init::Forest),
            "desert" => Ok(Init::Desert),
            "diagnosed" => Ok(Init::Diagnosed),
            _ => match s.strip_prefix("map:") {
                Some(f) if !f.is_empty() => Ok(Init::Map(f.to_string())),
                _ => Err(format!(
                    "[vegetation] init = \"{s}\": expected \"forest\", \"desert\", \
                     \"diagnosed\" or \"map:<file>\""
                )),
            },
        }
    }
}

/// Vegetation state of every grid point (zeros where there is no land).
#[derive(Debug, Clone)]
pub struct Vegetation {
    pub params: VegetationParams,
    /// Tree fraction f and vegetated fraction v of the land.
    pub tree: Vec<f64>,
    pub vegetated: Vec<f64>,
}

impl Vegetation {
    /// `n` points, all bare.
    pub fn new(params: VegetationParams, n: usize) -> Self {
        Vegetation {
            params,
            tree: vec![0.0; n],
            vegetated: vec![0.0; n],
        }
    }

    /// Fractions (trees, grass, bare) of point p.
    pub fn cover(&self, p: usize) -> Cover {
        Cover::from_state(self.tree[p], self.vegetated[p])
    }

    /// Evaporating snow fraction and soil β of point p for ground snow cover `s_ground`, snow
    /// `snow` \[kg m⁻²\], bucket water `bucket` \[kg m⁻²\] and snow density \[kg m⁻³\].
    pub fn land_cover(
        &self,
        p: usize,
        s_ground: f64,
        snow: f64,
        bucket: f64,
        rho_snow: f64,
    ) -> (f64, f64) {
        let c = self.cover(p);
        (
            self.params.snow_fraction(&c, s_ground, snow, rho_snow),
            self.params.beta(&c, bucket),
        )
    }

    /// Set the state of point p (clamped to 0 ≤ f ≤ v ≤ 1).
    pub fn set(&mut self, p: usize, f: f64, v: f64) {
        let v = v.clamp(0.0, 1.0);
        self.vegetated[p] = v;
        self.tree[p] = f.clamp(0.0, v);
    }

    /// One exact step of length `dt` \[s\] towards the equilibrium (f*, v*) (synchronous
    /// coupling): x ← x* + (x − x*) e^{−Δt/τ}, τ_v from v at the start; then f ← min(f, v).
    pub fn relax(&mut self, p: usize, target: (f64, f64), dt: f64) {
        let pr = &self.params;
        let (fs, vs) = target;
        let (f, v) = (self.tree[p], self.vegetated[p]);
        let tv = pr.tau_vegetated(v);
        let v1 = vs + (v - vs) * (-dt / tv).exp();
        let f1 = fs + (f - fs) * (-dt / pr.tau_tree).exp();
        self.vegetated[p] = v1;
        self.tree[p] = f1.min(v1);
    }

    /// The accelerated step of the asynchronous coupling: x ← x + w (x* − x) for f and v, then
    /// f ← min(f, v). Returns max(|Δf|, |Δv|).
    pub fn jump(&mut self, p: usize, target: (f64, f64), w: f64) -> f64 {
        let (f, v) = (self.tree[p], self.vegetated[p]);
        let v1 = v + w * (target.1 - v);
        let f1 = (f + w * (target.0 - f)).min(v1);
        self.vegetated[p] = v1;
        self.tree[p] = f1;
        (f1 - f).abs().max((v1 - v).abs())
    }
}

impl Surface {
    /// Bucket capacity of the land of point p \[kg m⁻²\] (from the vegetation when it is on).
    pub fn bucket_capacity(&self, p: usize) -> f64 {
        match &self.vegetation {
            Some(v) => v.params.bucket_capacity(&v.cover(p)),
            None => self.params.bucket_capacity,
        }
    }

    /// Albedo \[visible, near-IR\] and roughness \[m\] of the land tile of point p for the snow
    /// albedo `snow_albedo` and the land snow fraction `fs` of [`Surface::land_cover`]. Without
    /// vegetation: the bare-land albedo blended with snow, and `land_z0`. With
    /// [`Surface::snow_roughness`] the snow smooths the ground without trees.
    pub fn land_albedo_z0(&self, p: usize, snow_albedo: Bands, fs: f64) -> (Bands, f64) {
        let Some(v) = &self.vegetation else {
            let z0 = match &self.snow_roughness {
                Some(r) => r.bare_land(p, self.land_z0[p], fs),
                None => self.land_z0[p],
            };
            return (blend(self.land_albedo[p], snow_albedo, fs), z0);
        };
        let s = self.snow[p];
        let sg = s / (s + self.params.albedo.snow_cover_land);
        let c = v.cover(p);
        let (a, _) = v.params.albedo(
            &c,
            self.land_albedo[p],
            snow_albedo,
            sg,
            s,
            self.params.rho_snow,
        );
        let z0 = v.params.roughness(&c);
        let z0 = match &self.snow_roughness {
            Some(r) => {
                let open = [(c.grass, v.params.z0_grass), (c.bare, v.params.z0_bare)];
                r.apply(z0, sg, &open)
            }
            None => z0,
        };
        (a, z0)
    }
}
