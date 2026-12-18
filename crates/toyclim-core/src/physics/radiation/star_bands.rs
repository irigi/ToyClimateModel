//! Star-following shortwave gas optics, the second form of the semi-gray shortwave
//! (`[radiation] sw_form = "star_bands"`; owner decision on questions 43–45 of 2026-12-16,
//! ruling 2: a scheme behind a key; the default since question 56, owner 2026-12-18).
//!
//! **Form.** The shortwave is a set of gray terms, each a band of the two-stream solver with
//! layer optical depth
//! Δτ = τ_R Δp/p₀ (9.81/g) + (k q Δp/g + d Δp/p₀ (9.81/g)) (p/p_ref)^n,
//! single-scattering albedo τ_R/Δτ and asymmetry 0, and a surface-albedo band (0 visible, 1
//! near-IR); n and p_ref are the scheme's `wv_n`, `wv_p_ref`. The visible terms carry the
//! Rayleigh scattering of their part of the spectrum, a weak water absorption (RRTMG absorbs by
//! water at 0.45–0.78 µm, which the two-term form leaves out) and, as the two-term visible band,
//! the scheme's ozone absorption (`ozone_tau`; none in the fit); the near-IR terms are a
//! k-distribution of water and the well-mixed gases. Clouds and aerosol act on each term as on
//! the two-term bands of the same albedo band.
//!
//! **Weights follow the star.** The reference, RRTMG_SW (Iacono et al. 2008, as in climlab
//! 0.9.2), has 14 bands. For each band b the fit gives weights w_bi ≥ 0 over the terms, Σ_i
//! w_bi = 1, with which the terms reproduce that band's response. A star of temperature T_eff
//! puts the blackbody share s_b(T_eff) of its flux in band b (the flux outside 820–50 000
//! cm⁻¹, 1–2 % at 3000 K, shared out in proportion), so term i gets w_i = Σ_b s_b w_bi. No
//! constant depends on the star or the planet: the same table serves every T_eff.
//!
//! **Fit.** `tools/fit_sw_star_bands.py q56 fit2`, to RRTMG_SW per band only (Earth air with
//! 400 ppm CO₂, no ozone), never to a climate: a radiation fit, logged in docs/tuning.md
//! (question 56, second decision, 2026-12-17; the 10-term table of 2026-12-16 it replaces is in
//! the git history). Fit columns: the 108 moist adiabats on L26 (T_s 250–330 K, RH 0.75 and 1,
//! cos zenith 0.25 / 0.5 / 0.87, surface albedo 0.06 / 0.25) and 150 real clear-sky columns of
//! an Earth T42 run, the two groups with equal weight, residuals in W m⁻². Candidates: 200
//! visible terms (Rayleigh, weak water, dry absorption) and 280 near-IR terms. Non-negative least
//! squares per band, backward elimination on a smooth measure of the pass rule's ratios, then
//! single-term replacement; the fewest terms that pass the rule fixed before the fit: 12 (5
//! visible, 7 near-IR; each term is one solver band). The rule, checked by
//! `star_bands_against_rrtmg` on the fixture written with the table: the Sun as the TSIS-1
//! spectrum on the adiabats and on 300 held-out real columns of two model years, rms ≤ 2.5 and
//! |mean| ≤ 1.5 W m⁻² for the reflected flux, the surface flux and the flux absorbed above
//! 500 hPa; 3400, 3000 and 2600 K no rms above the 10-term table's at 250–300 K and 310–330 K.
//! The table is in `star_bands_table.rs`, written by that tool.

use super::spectrum::Spectrum;

/// RRTMG_SW bands 16–29 \[cm⁻¹\] in climlab's order (`tools/redstar_sw.py`, `BANDS`).
pub const RRTMG_BANDS: [(f64, f64); 14] = [
    (2600.0, 3250.0),
    (3250.0, 4000.0),
    (4000.0, 4650.0),
    (4650.0, 5150.0),
    (5150.0, 6150.0),
    (6150.0, 7700.0),
    (7700.0, 8050.0),
    (8050.0, 12850.0),
    (12850.0, 16000.0),
    (16000.0, 22650.0),
    (22650.0, 29000.0),
    (29000.0, 38000.0),
    (38000.0, 50000.0),
    (820.0, 2600.0),
];

/// One gray term: surface-albedo band (0 visible, 1 near-IR), Rayleigh column optical depth at
/// p₀ (Earth gravity), vapour mass absorption k \[m² kg⁻¹\], dry column absorption d at p₀.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Term {
    pub albedo_band: usize,
    pub rayleigh: f64,
    pub k_wv: f64,
    pub dry_abs: f64,
}

/// The term table and the per-band weights (`weights[b][i]`, b over [`RRTMG_BANDS`]).
#[derive(Debug, Clone, PartialEq)]
pub struct StarBands {
    pub terms: Vec<Term>,
    pub weights: Vec<Vec<f64>>,
}

impl StarBands {
    /// The fitted table (`star_bands_table.rs`).
    pub fn fitted() -> Self {
        use super::star_bands_table::{TERMS, WEIGHTS};
        StarBands {
            terms: TERMS
                .iter()
                .map(|&[ab, r, k, d]| Term {
                    albedo_band: ab as usize,
                    rayleigh: r,
                    k_wv: k,
                    dry_abs: d,
                })
                .collect(),
            weights: WEIGHTS.iter().map(|w| w.to_vec()).collect(),
        }
    }

    /// A table from config arrays (`sw_terms`, `sw_term_weights`), checked.
    pub fn from_arrays(terms: &[[f64; 4]], weights: &[Vec<f64>]) -> Result<Self, String> {
        if terms.is_empty() {
            return Err("[radiation] sw_terms: at least one term".into());
        }
        let mut t = Vec::with_capacity(terms.len());
        for &[ab, r, k, d] in terms {
            if !(ab == 0.0 || ab == 1.0) || ![r, k, d].iter().all(|x| x.is_finite() && *x >= 0.0) {
                return Err(
                    "[radiation] sw_terms: [albedo band 0 or 1, rayleigh >= 0, k_wv >= 0, \
                     dry_abs >= 0] per term"
                        .into(),
                );
            }
            t.push(Term {
                albedo_band: ab as usize,
                rayleigh: r,
                k_wv: k,
                dry_abs: d,
            });
        }
        if weights.len() != RRTMG_BANDS.len()
            || weights.iter().any(|w| {
                w.len() != terms.len()
                    || w.iter().any(|x| !x.is_finite() || *x < 0.0)
                    || (w.iter().sum::<f64>() - 1.0).abs() > 1e-6
            })
        {
            return Err(format!(
                "[radiation] sw_term_weights: {} rows (one per RRTMG band) of {} weights >= 0 \
                 summing to 1",
                RRTMG_BANDS.len(),
                terms.len()
            ));
        }
        Ok(StarBands {
            terms: t,
            weights: weights.to_vec(),
        })
    }

    /// Share of each RRTMG band in the star's spectrum (its Planck shares for a blackbody),
    /// summing to 1.
    pub fn band_shares(spectrum: &Spectrum) -> [f64; 14] {
        let mut s = [0.0; 14];
        for (x, &(lo, hi)) in s.iter_mut().zip(&RRTMG_BANDS) {
            // wavenumber [cm⁻¹] → wavelength [m]
            *x = spectrum.fraction_between(1e-2 / hi, 1e-2 / lo);
        }
        let sum: f64 = s.iter().sum();
        s.iter_mut().for_each(|x| *x /= sum);
        s
    }

    /// Weights of the terms for a star of this spectrum (Σ = 1).
    pub fn term_weights(&self, spectrum: &Spectrum, out: &mut [f64]) {
        let s = Self::band_shares(spectrum);
        out.iter_mut().for_each(|x| *x = 0.0);
        for (sb, w) in s.iter().zip(&self.weights) {
            for (o, wi) in out.iter_mut().zip(w) {
                *o += sb * wi;
            }
        }
    }
}
