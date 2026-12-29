//! Cloud optical properties (SPEC.md §9.4.7) from in-cloud liquid and ice water paths.
//!
//! Shortwave, per Slingo band i: τ = W (a_i + b_i / r_e) with W in g m⁻², 1 − ω = c_i + d_i r_e,
//! g = e_i + f_i r_e (r_e in µm).
//! - Liquid: Slingo, A. (1989), J. Atmos. Sci. 46, 1419–1427, Table 1, the four-band rows
//!   ("values for version 10, 6, 5 and 3": 0.25–0.69, 0.69–1.19, 1.19–2.38 and 2.38–4.00 µm);
//!   valid for r_e 4.2–16 µm (§2).
//! - Ice: Ebert, E. E. and Curry, J. A. (1992), J. Geophys. Res. 97, 3831–3836, Table 2, valid for
//!   r_e 13–130 µm, in the four-band form of NCAR CCM3/CAM: bands 1, 2 and 4 here are E&C bands 1
//!   (0.25–0.7), 2 (0.7–1.3) and 5 (2.5–3.5 µm); band 3 here (1.19–2.38 µm) is the mean of E&C
//!   bands 3 (1.3–1.9) and 4 (1.9–2.5 µm) weighted by E&C's solar weights w_3 = 0.1149 and
//!   w_4 = 0.0372 (recomputed from Table 2: c 1.861e-2, d 8.328e-4, e 0.794, f 7.267e-4).
//! - **Checked against both papers** (owner decision on questions 43, 46 and 47, ruling 1; the
//!   owner's copies in `out/papers`, read 2026-12-15): every constant below equals the papers'
//!   tables. First transcribed (2026-11-18) from the NCAR CAM source (`slingo_liq_optics.F90`,
//!   `ebert_curry_ice_optics.F90`). The CAM 3.0 technical note (Collins et al. 2004,
//!   NCAR/TN-464+STR, §4.8.4, eqs. 4.190–4.197, p. 109–110) names the same forms and four
//!   intervals but does not print the coefficients.
//!
//! Longwave: absorption optical depth k W, the same in every band (gray clouds). Liquid
//! k = 0.090361 m² g⁻¹ and ice k = 0.005 + 1/r_e m² g⁻¹ (r_e in µm), both as printed in the CAM
//! 3.0 note (§4.9.5, eqs. 4.362–4.364, p. 136). These are vertical optical depths: the solver
//! applies the diffusivity 1.66, so the liquid flux coefficient is 0.150 m² g⁻¹ (SPEC.md §9.4.1
//! quotes k_lw ≈ 0.14).
//!
//! The model's shortwave bands map onto these by their surface-albedo band: the visible
//! band uses Slingo band 1, the near-IR bands use bands 2–4 combined with weights equal to
//! the star's flux in each (τ, τω and τωg averaged), unless `[radiation] cloud_nir_bands =
//! "separate"` keeps the three near-IR bands apart ([`super::cloud_bands`]).

use super::spectrum::Spectrum;

/// Slingo (1989) liquid coefficients `[a, b, c, d, e, f]` per band (a in m² g⁻¹, b in
/// µm m² g⁻¹, d and f in µm⁻¹).
const SLINGO: [[f64; 6]; 4] = [
    [2.817e-2, 1.305, -5.62e-8, 1.63e-7, 0.829, 2.482e-3],
    [2.682e-2, 1.346, -6.94e-6, 2.35e-5, 0.794, 4.226e-3],
    [2.264e-2, 1.454, 4.64e-4, 1.24e-3, 0.754, 6.560e-3],
    [1.281e-2, 1.641, 0.201, 7.56e-3, 0.826, 4.353e-3],
];

/// Ebert & Curry (1992) ice coefficients in the CCM3/CAM four-band form.
const EBERT_CURRY: [[f64; 6]; 4] = [
    [3.448e-3, 2.431, 1.00e-5, 0.0, 0.7661, 5.851e-4],
    [3.448e-3, 2.431, 1.10e-4, 1.405e-5, 0.7730, 5.665e-4],
    [3.448e-3, 2.431, 1.861e-2, 8.328e-4, 0.794, 7.267e-4],
    [3.448e-3, 2.431, 0.46658, 2.05e-5, 0.9595, 1.076e-4],
];

/// Band edges of the four Slingo bands \[m\].
pub const EDGES: [f64; 5] = [0.25e-6, 0.69e-6, 1.19e-6, 2.38e-6, 4.0e-6];

/// Range of the liquid effective radius the Slingo (1989) fit is valid for \[µm\] (§2).
pub const R_LIQUID_FIT: [f64; 2] = [4.2, 16.0];

/// Mass extinction \[m² kg⁻¹\], single-scattering albedo and asymmetry of one band.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct BandOptics {
    pub k_ext: f64,
    pub ssa: f64,
    pub g: f64,
}

/// Cloud optics for fixed effective radii: per surface-albedo band (0 visible, 1 near-IR)
/// for liquid and ice, and the longwave absorption coefficients \[m² kg⁻¹\].
#[derive(Debug, Clone)]
pub struct CloudOpticsParams {
    pub liquid: [BandOptics; 2],
    pub ice: [BandOptics; 2],
    /// The four Slingo bands apart (for `cloud_nir_bands = "separate"`).
    pub liquid_bands: [BandOptics; 4],
    pub ice_bands: [BandOptics; 4],
    pub k_lw_liquid: f64,
    pub k_lw_ice: f64,
}

fn band(c: &[f64; 6], r: f64) -> BandOptics {
    BandOptics {
        // per g m⁻² → per kg m⁻²
        k_ext: 1000.0 * (c[0] + c[1] / r),
        ssa: (1.0 - c[2] - c[3] * r).min(1.0 - 1e-9),
        g: c[4] + c[5] * r,
    }
}

/// τ-, τω- and τωg-weighted mean of bands with weights `w`.
fn combine(bands: &[BandOptics], w: &[f64]) -> BandOptics {
    let (mut t, mut ws, mut wsg, mut sum) = (0.0, 0.0, 0.0, 0.0);
    for (b, &x) in bands.iter().zip(w) {
        t += x * b.k_ext;
        ws += x * b.k_ext * b.ssa;
        wsg += x * b.k_ext * b.ssa * b.g;
        sum += x;
    }
    BandOptics {
        k_ext: t / sum,
        ssa: ws / t,
        g: wsg / ws,
    }
}

/// τ, ω, g of a layer with liquid and ice paths `lwp`, `iwp` \[kg m⁻²\] in one band.
fn mix(l: &BandOptics, i: &BandOptics, lwp: f64, iwp: f64) -> (f64, f64, f64) {
    let (tl, ti) = (lwp * l.k_ext, iwp * i.k_ext);
    let t = tl + ti;
    if t <= 0.0 {
        return (0.0, 0.0, 0.0);
    }
    let ws = tl * l.ssa + ti * i.ssa;
    let wsg = tl * l.ssa * l.g + ti * i.ssa * i.g;
    (t, ws / t, wsg / ws)
}

impl CloudOpticsParams {
    /// Optics for liquid and ice effective radii `r_liquid`, `r_ice` \[µm\] (clamped to
    /// the ranges of the fits), liquid longwave coefficient `k_lw_liquid` \[m² g⁻¹\] and a
    /// star of this spectrum (near-IR band weights).
    ///
    /// **Known limitation under cool stars** (question 44; docs/progress.md, entry 2026-12-16):
    /// the three near-IR bands are averaged into one set (τ, τω, τωg weighted by the star's
    /// flux), and a thick cloud's reflectance falls steeply with 1 − ω. The absorbing
    /// 2.38–4.0 µm band has 6 % of the near-IR weight under the Sun (combined liquid ω 0.979)
    /// but 19 % at 2600 K (ω 0.938), so the averaged set reflects far less than the three bands
    /// would separately: in RRTMG with the same clouds, ×1.13 less cloud effect under the Sun,
    /// ×1.44 at 3400 K, ×2.54 at 2600 K (`tools/cloud_optics_cause.py`). The repair is separate
    /// near-IR cloud bands, `[radiation] cloud_nir_bands = "separate"` ([`super::cloud_bands`]).
    pub fn new(r_liquid: f64, r_ice: f64, k_lw_liquid: f64, spectrum: &Spectrum) -> Self {
        let rl = r_liquid.clamp(R_LIQUID_FIT[0], R_LIQUID_FIT[1]);
        let ri = r_ice.clamp(13.0, 130.0);
        let w: Vec<f64> = (1..4)
            .map(|i| spectrum.fraction_between(EDGES[i], EDGES[i + 1]).max(1e-12))
            .collect();
        let liq: Vec<BandOptics> = SLINGO.iter().map(|c| band(c, rl)).collect();
        let ice: Vec<BandOptics> = EBERT_CURRY.iter().map(|c| band(c, ri)).collect();
        CloudOpticsParams {
            liquid: [liq[0], combine(&liq[1..], &w)],
            ice: [ice[0], combine(&ice[1..], &w)],
            liquid_bands: [liq[0], liq[1], liq[2], liq[3]],
            ice_bands: [ice[0], ice[1], ice[2], ice[3]],
            k_lw_liquid: 1000.0 * k_lw_liquid,
            k_lw_ice: 1000.0 * (0.005 + 1.0 / ri),
        }
    }

    /// Shortwave optical depth, single-scattering albedo and asymmetry of a layer with
    /// in-cloud liquid and ice paths `lwp`, `iwp` \[kg m⁻²\] in surface-albedo band `ab`.
    pub fn shortwave(&self, ab: usize, lwp: f64, iwp: f64) -> (f64, f64, f64) {
        mix(&self.liquid[ab], &self.ice[ab], lwp, iwp)
    }

    /// As [`Self::shortwave`] in Slingo band `j` (0–3) alone.
    pub fn shortwave_band(&self, j: usize, lwp: f64, iwp: f64) -> (f64, f64, f64) {
        mix(&self.liquid_bands[j], &self.ice_bands[j], lwp, iwp)
    }

    /// Longwave absorption optical depth (vertical) of a layer.
    pub fn longwave(&self, lwp: f64, iwp: f64) -> f64 {
        lwp * self.k_lw_liquid + iwp * self.k_lw_ice
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn liquid_cloud_values() {
        let c = CloudOpticsParams::new(10.0, 30.0, 0.090361, &Spectrum::Blackbody(5772.0));
        // visible: τ per 100 g m⁻² at 10 µm = 100 (0.02817 + 0.1305) = 15.9, ω ≈ 1, g ≈ 0.854
        let (t, w, g) = c.shortwave(0, 0.1, 0.0);
        assert!((t - 15.867).abs() < 1e-3, "{t}");
        assert!(w > 0.99999 && w < 1.0);
        assert!((g - 0.85382).abs() < 1e-5, "{g}");
        // near-IR absorbs: ω below 1, still conservative to ~1 %
        let (_, wn, _) = c.shortwave(1, 0.1, 0.0);
        assert!(wn < 0.999 && wn > 0.95, "{wn}");
        // longwave: 20 g m⁻² gives emissivity 1 − exp(−1.66 τ) ≈ 0.95
        let tl = c.longwave(0.02, 0.0);
        assert!((1.0 - (-1.66 * tl).exp() - 0.95).abs() < 0.01, "{tl}");
    }

    #[test]
    fn ice_and_mixtures() {
        let c = CloudOpticsParams::new(10.0, 30.0, 0.090361, &Spectrum::Blackbody(5772.0));
        let (ti, wi, gi) = c.shortwave(0, 0.0, 0.01);
        assert!((ti - 10.0 * (3.448e-3 + 2.431 / 30.0)).abs() < 1e-9, "{ti}");
        assert!(wi > 0.9999 && gi > 0.77 && gi < 0.80);
        let (t, w, g) = c.shortwave(1, 0.05, 0.01);
        let (tl, wl, gl) = c.shortwave(1, 0.05, 0.0);
        let (tj, wj, gj) = c.shortwave(1, 0.0, 0.01);
        assert!((t - tl - tj).abs() < 1e-12);
        assert!((w * t - wl * tl - wj * tj).abs() < 1e-9);
        assert!((g * w * t - gl * wl * tl - gj * wj * tj).abs() < 1e-9);
        assert_eq!(c.shortwave(0, 0.0, 0.0), (0.0, 0.0, 0.0));
        // a cooler star puts more of its near-IR in the absorbing long-wave bands
        let m = CloudOpticsParams::new(10.0, 30.0, 0.090361, &Spectrum::Blackbody(3000.0));
        assert!(m.liquid[1].ssa < c.liquid[1].ssa);
    }
}
