//! Separate near-infrared cloud bands (`[radiation] cloud_nir_bands = "separate"`; owner decision
//! on questions 43, 46 and 47, ruling 1: the repair of question 44, behind a key, no fitted
//! constant; the default since question 56, owner 2026-12-18, answer to checkpoint 4).
//!
//! **What it repairs.** With `"combined"` (the default before 2026-12-18), every near-IR shortwave band of the
//! semi-gray scheme sees one set of cloud properties, the three near-IR bands of Slingo (1989) /
//! Ebert & Curry (1992) (0.69–1.19, 1.19–2.38, 2.38–4.0 µm) averaged with the star's flux as
//! weights ([`super::cloud_optics`]). A thick cloud's reflectance falls steeply with 1 − ω, so the
//! averaged ω of the absorbing 2.38–4.0 µm band removes most of the near-IR reflection under a
//! cool star (question 44).
//!
//! **The form.** With `"separate"`, every near-IR term of the gas shortwave (the two pseudo-bands
//! of the two-term form, or each near-IR term of `sw_form = "star_bands"`) becomes three solver
//! bands, one per near-IR Slingo band j = 1, 2, 3, with the term's gas optics unchanged and the
//! cloud optics of band j alone. The visible terms keep Slingo band 0 as before. The weight of
//! sub-band (i, j) is the term's weight w_i times the share of the term's flux that lies in
//! Slingo band j, from the star's spectrum:
//! - two-term form: the share is the star's flux in band j over its flux in 0.69–4.0 µm, the same
//!   weights the combined set uses (so `"combined"` is exactly the flux-weighted average of the
//!   three bands that `"separate"` keeps apart);
//! - `star_bands`: the term's weight is Σ_b s_b W_bi over the 14 RRTMG bands b
//!   ([`super::star_bands`]); its share in band j is Σ_b s_b W_bi o_bj / Σ_b s_b W_bi, where o_bj
//!   is the Planck share of RRTMG band b (at the star's T_eff) that falls in Slingo band j. For
//!   the near-IR terms the outer Slingo bands are extended to the ends of the spectrum (band 1
//!   below 1.19 µm, band 3 above 2.38 µm), so every RRTMG band is shared out completely. A term
//!   whose weight sits in the water bands at 1.4, 1.9 and 2.7 µm thus meets the cloud of those
//!   bands, which the product of two independent shares would not give.
//!
//! The split is exact for the gas alone: the sub-bands of a term have the term's optics, so with
//! no cloud the fluxes are the unsplit term's to rounding. The cost of the shortwave grows with
//! the band count: 3 → 7 bands (two-term), 10 → 22 (`star_bands`).

use super::cloud_optics::EDGES;
use super::spectrum::Spectrum;
use super::star_bands::{StarBands, RRTMG_BANDS};

/// The split: per solver band, (gas term, Slingo cloud band 0–3).
pub type Split = Vec<(usize, usize)>;

/// The split of `n` gas terms with surface-albedo bands `albedo_band(i)`: visible terms keep one
/// band (cloud band 0), near-IR terms get three (cloud bands 1, 2, 3), in term order.
pub fn split(n: usize, albedo_band: impl Fn(usize) -> usize) -> Split {
    let mut s = Vec::with_capacity(3 * n);
    for i in 0..n {
        if albedo_band(i) == 0 {
            s.push((i, 0));
        } else {
            s.extend((1..4).map(|j| (i, j)));
        }
    }
    s
}

/// The star's near-IR flux shares of Slingo bands 1–3 (over 0.69–4.0 µm, as the combined set).
pub fn nir_shares(spectrum: &Spectrum) -> [f64; 3] {
    let w: Vec<f64> = (1..4)
        .map(|i| spectrum.fraction_between(EDGES[i], EDGES[i + 1]).max(1e-12))
        .collect();
    let s: f64 = w.iter().sum();
    [w[0] / s, w[1] / s, w[2] / s]
}

/// Share of the flux of each near-IR `star_bands` term in Slingo bands 1–3 for a star at
/// `t_eff` (`out[i]`, one row per term; rows of visible terms are not used).
pub fn star_band_shares(sb: &StarBands, spectrum: &Spectrum) -> Vec<[f64; 3]> {
    // near-IR Slingo bands extended to the ends of the spectrum [m]
    let ext = [0.0, EDGES[2], EDGES[3], f64::INFINITY];
    let s = StarBands::band_shares(spectrum);
    // o[b][j]: share of RRTMG band b's Planck flux in extended Slingo band j
    let o: Vec<[f64; 3]> = RRTMG_BANDS
        .iter()
        .map(|&(lo, hi)| {
            let (l1, l2) = (1e-2 / hi, 1e-2 / lo);
            let mut x = [0.0; 3];
            for (j, xj) in x.iter_mut().enumerate() {
                let (a, b) = (l1.max(ext[j]), l2.min(ext[j + 1]));
                if b > a {
                    *xj = spectrum.fraction_between(a, b);
                }
            }
            let tot: f64 = x.iter().sum();
            if tot > 0.0 {
                x.iter_mut().for_each(|v| *v /= tot);
            }
            x
        })
        .collect();
    let fallback = nir_shares(spectrum);
    (0..sb.terms.len())
        .map(|i| {
            let mut x = [0.0; 3];
            let mut w = 0.0;
            for (b, ob) in o.iter().enumerate() {
                let sw = s[b] * sb.weights[b][i];
                w += sw;
                for j in 0..3 {
                    x[j] += sw * ob[j];
                }
            }
            if w > 0.0 {
                x.map(|v| v / w)
            } else {
                fallback
            }
        })
        .collect()
}
