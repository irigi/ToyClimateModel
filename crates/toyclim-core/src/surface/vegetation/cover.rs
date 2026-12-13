//! Land-surface parameters from the tree, grass and bare fractions (design note §6).
//!
//! - snow-free albedo per band: Σ wᵢ αᵢ (trees, grass from BATS; bare = the cell's bare land);
//! - snow: grass and bare ground are covered by s = S/(S + S_c) (the model's rule), the tree
//!   canopy by s_t = d/(k z₀ₜ + d), d = S/ρ_snow (BATS p. 45); albedo Σ wᵢ blend(αᵢ, α_snow, sᵢ);
//!   the evaporating snow fraction is s_eff = Σ wᵢ sᵢ;
//! - roughness: ln z₀ = Σ wᵢ ln z₀ᵢ;
//! - bucket capacity W_max = Σ wᵢ Cᵢ;
//! - β = Σ wᵢ βᵢ, βᵢ = clamp((W − (W_max − Cᵢ'))/(0.75 Cᵢ'), 0, 1), Cᵢ' = min(Cᵢ, W_max): each type
//!   draws on the water within its own root depth of a bucket filled from the bottom; the bare
//!   part only sees the top C_b. A pure state gives Manabe's β with W_max = Cᵢ.
//!
//! Every function is continuous in the fractions and returns the knob exactly in a pure state.

use super::VegetationParams;
use crate::surface::albedo::{blend, Bands};

/// Fractions of the land: trees, grass, bare (sum 1).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Cover {
    pub tree: f64,
    pub grass: f64,
    pub bare: f64,
}

impl Cover {
    /// From the tree fraction f and the vegetated fraction v (0 ≤ f ≤ v ≤ 1).
    pub fn from_state(f: f64, v: f64) -> Self {
        Cover {
            tree: f,
            grass: v - f,
            bare: 1.0 - v,
        }
    }

    fn weights(&self) -> [f64; 3] {
        [self.tree, self.grass, self.bare]
    }
}

/// Σ wᵢ xᵢ.
fn mix(w: [f64; 3], x: [f64; 3]) -> f64 {
    w[0] * x[0] + w[1] * x[1] + w[2] * x[2]
}

impl VegetationParams {
    /// Snow cover fractions of the three types for snow `snow` \[kg m⁻²\], ground cover `s_ground`
    /// (S/(S + S_c)) and snow density `rho_snow` \[kg m⁻³\].
    fn snow_covers(&self, s_ground: f64, snow: f64, rho_snow: f64) -> [f64; 3] {
        let d = snow / rho_snow;
        let s_tree = if d > 0.0 {
            d / (self.canopy_snow_factor * self.z0_tree + d)
        } else {
            0.0
        };
        [s_tree, s_ground, s_ground]
    }

    /// The evaporating snow fraction s_eff = Σ wᵢ sᵢ.
    pub fn snow_fraction(&self, c: &Cover, s_ground: f64, snow: f64, rho_snow: f64) -> f64 {
        mix(c.weights(), self.snow_covers(s_ground, snow, rho_snow))
    }

    /// Albedo \[visible, near-IR\] of the land and the evaporating snow fraction s_eff.
    pub fn albedo(
        &self,
        c: &Cover,
        bare: Bands,
        snow_albedo: Bands,
        s_ground: f64,
        snow: f64,
        rho_snow: f64,
    ) -> (Bands, f64) {
        let w = c.weights();
        let s = self.snow_covers(s_ground, snow, rho_snow);
        let a = [
            blend(self.albedo_tree, snow_albedo, s[0]),
            blend(self.albedo_grass, snow_albedo, s[1]),
            blend(bare, snow_albedo, s[2]),
        ];
        (
            [
                mix(w, [a[0][0], a[1][0], a[2][0]]),
                mix(w, [a[0][1], a[1][1], a[2][1]]),
            ],
            mix(w, s),
        )
    }

    /// Snow-free albedo \[visible, near-IR\].
    pub fn snow_free_albedo(&self, c: &Cover, bare: Bands) -> Bands {
        let w = c.weights();
        [
            mix(w, [self.albedo_tree[0], self.albedo_grass[0], bare[0]]),
            mix(w, [self.albedo_tree[1], self.albedo_grass[1], bare[1]]),
        ]
    }

    /// Momentum roughness \[m\], blended in log space.
    pub fn roughness(&self, c: &Cover) -> f64 {
        let z = [self.z0_tree, self.z0_grass, self.z0_bare];
        let w = c.weights();
        // a pure state returns its knob exactly (no exp∘ln round trip)
        if let Some(i) = w.iter().position(|&x| x == 1.0) {
            return z[i];
        }
        mix(w, [z[0].ln(), z[1].ln(), z[2].ln()]).exp()
    }

    /// Bucket capacity \[kg m⁻²\].
    pub fn bucket_capacity(&self, c: &Cover) -> f64 {
        mix(
            c.weights(),
            [self.bucket_tree, self.bucket_grass, self.bucket_bare],
        )
    }

    /// Evaporation efficiency of the soil for bucket water `w` \[kg m⁻²\].
    pub fn beta(&self, c: &Cover, w: f64) -> f64 {
        let wmax = self.bucket_capacity(c);
        let b = |ci: f64| {
            let ci = ci.min(wmax);
            ((w - (wmax - ci)) / (0.75 * ci)).clamp(0.0, 1.0)
        };
        mix(
            c.weights(),
            [
                b(self.bucket_tree),
                b(self.bucket_grass),
                b(self.bucket_bare),
            ],
        )
    }
}
