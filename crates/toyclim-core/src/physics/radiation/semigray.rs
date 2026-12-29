//! Semi-gray opacities (SPEC.md §9.4.1), the default radiation for worlds.
//!
//! Every optical depth is per layer of mass dm = Δp/g, written for Earth as a function of
//! Δp/p₀ (p₀ = 1e5 Pa) and scaled by (9.81/g), so a heavier or lighter atmosphere scales
//! with its column mass.
//!
//! **Shortwave**, three bands: `vis` (λ < 0.75 µm), `nir_weak` and `nir_strong` (λ > 0.75 µm,
//! split into two pseudo-bands so that water-vapour absorption saturates; the share of the
//! weak band is a **knob**). Band weights from the Planck function at the star's T_eff
//! ([`super::planck`]).
//! - Rayleigh scattering (ω = 1, g = 0): τ_R = τ_R0,band Δp/p₀ (9.81/g) **[knobs]**.
//! - Water vapour (near-IR bands, absorbing): Δτ = k_band q (p/p_ref)^n Δp/g **[knobs]**.
//! - Well-mixed absorbers of the near-IR (O₂, CO₂, CH₄ bands; not in SPEC.md, added
//!   because the RRTMG reference absorbs 15–25 W m⁻² more than water vapour alone in cold,
//!   dry columns): Δτ = τ_dry,band (p/p_ref)^n Δp/p₀ (9.81/g) **[knobs]**, pressure-broadened
//!   like the vapour lines.
//! - Optional ozone-like visible absorber: total column τ_O₃ (0 = off, the default),
//!   distributed in ln p as a Gaussian of width `ozone_width` around `ozone_p`.
//!
//! **Longwave ozone** (`lw_ozone_tau`, owner decision of 2026-12-07 on question 22): an
//! Earth-composition term like the shortwave `ozone_tau`, 0 by default, so a world without
//! ozone has no ozone absorption. The 9.6 µm ozone band lies inside the 8–14 µm window, so the
//! term is a gray absorption optical depth (vertical, column total `lw_ozone_tau`) of the
//! window band, distributed in the layers with the same ln-p Gaussian as the shortwave ozone
//! (`ozone_p`, `ozone_width`). Its value is fitted to the OLR change that ozone makes in RRTMG
//! on Earth columns (`tools/calibrate_lw_ozone.py`). Optionally (owner decision on question 25,
//! 2026-12-08, step 3b: an offline refit of its vertical placement; nothing adopted) the term
//! has its own Gaussian, `lw_ozone_p` \[Pa\] and `lw_ozone_width` (each unset = the shortwave
//! value), fitted with `tools/fit_lw_ozone_profile.py`.
//!
//! **Longwave**, two bands after Geen, Czaja & Haigh (2016, GRL 43, 8314): the 8–14 µm
//! `window` and the `rest`; the rest may be split into two pseudo-bands, weak and strong
//! (share `lw_strong_share` of its Planck flux in the strong one, coefficients `lw_rest`
//! and `lw_rest_strong`), as the near-IR in the shortwave: one gray band cannot hold both
//! the optically thick line centres and the thin wings (the two-band fit to RRTMG leaves
//! 12–13 W m⁻² errors at 1 bar). Share 0 is the two-band form. Flux optical depths per
//! Δp/p₀ (Earth):
//! - rest: dτ/d(p/p₀) = (p/p_ref)^n [a + b ln(1 + c q)] + (p/p_ref)^n_c d ln(CO₂/360 ppm);
//! - window: dτ/d(p/p₀) = (p/p_ref)^n [a_w + b_w q] + (p/p_ref)^n_c d_w ln(CO₂/360 ppm)
//!   + c_w q² (p/p_ref);
//! - ln(CO₂/360) stands for L + κL² (`lw_co2_curvature`, 0 in Geen's form) from 100 ppm, the
//!   lowest CO₂ of the fit, upwards, and for its tangent at 100 ppm below (the parabola turns
//!   at L = −1/(2κ), 39 ppm, and gave a planet without CO₂ an opaque CO₂ greenhouse; 2026-12-14);
//! - optionally (`lw_low_co2 = "chord"`, absent = off; question 390, docs/plans/longwave-low-co2.md)
//!   the well-mixed part D(c) = (p/p_ref)^n a + (p/p_ref)^n_c d (L + κL²) of each of
//!   the three bands (the weak one has d = 0 by default, so nothing to hold) is held up below c₀ = 348 ppm ([`CO2_CHORD`]), where the form above turns
//!   negative and is paid for with the vapour's opacity. The effective optical depth of a
//!   well-mixed gas, −ln of the band-mean transmission, is concave in the amount and 0 without
//!   the gas (Hölder's inequality), so it lies above its chord: D(c) ≥ D(c₀) c/c₀. Used is
//!   max(D(c), D(c₀) c/c₀), and max(D(c), D(c₀)) where D(c₀) ≤ 0. No fitted constant; nothing
//!   changes from c₀ upwards;
//! - each clamped at ≥ 0, divided by the diffusivity 1.66 (the solver's τ is vertical).
//!
//! The pressure factors extend Geen's Earth form (n = 0, no p in the q² term) to other
//! surface pressures: line absorption per unit mass is pressure-broadened, (p/p_ref)^n
//! (SPEC.md §9.4.1 puts the knob n on the dry term; the calibration across 0.3–1 bar
//! needs it on the vapour lines too, and a separate exponent n_c on the CO₂ term), and the water-vapour self-continuum in the
//! window scales with the vapour pressure e ∝ q p, hence q² p per unit mass.
//!
//! The defaults are the fit of `tools/calibrate_radiation.py` to RRTMG (2026-11-17,
//! docs/radiation/calibration.md). Geen's two-band starting values, from the Isca
//! documentation of this scheme
//! ("two_stream_gray_rad", Geen scheme, written with R. Geen; the paper's Supporting
//! Information was not accessible): a = 0.1, b = 23.8, c = 254, d = 0.2023; a_w = 0.2150,
//! b_w = 147.11, c_w = 1.0814e4, d_w = 0.0954. They were fitted to SBDART there. The
//! pressure exponent n (pressure broadening of the dry term, for the envelope) is 0 in that
//! form. Geen use a fixed window fraction 0.3732; here the window carries the exact
//! Planck fraction of 8–14 µm at the layer temperature (0.366 at 288 K).
//!
//! **Optional CO₂ band** (`lw_co2_band`, off when its first entry is 0; P4 question 11):
//! a fourth longwave band carved out of the rest, after the analytical forcing model of
//! Jeevanjee, Seeley, Paynter & Fueglistaler (2021, J. Climate 34, 9463; read from the
//! published PDF). There the mass absorption coefficient of the 667 cm⁻¹ band is
//! κ(ν) = κ₀ exp(−|ν − ν₀|/l) at (p_ref, T_ref) = (100 hPa, 250 K), eq. (1), with
//! ν₀ = 667.5 cm⁻¹, κ₀ = 50 m² kg⁻¹, l = 10.2 cm⁻¹ (Table 1), pressure-broadened linearly,
//! τ_ν(p) = D κ(ν) q p²/(2 g p_ref) with D = 1.5, eq. (2); the band widens by
//! Δν = l ln(q_f/q_i) on each side, eq. (6), and the forcing is a swap of the emission that
//! the widened band blocks (surface, or H₂O emission where vapour overlaps: T_em of
//! eqs. 8–9) for emission from the CO₂ emission level p₀ ≈ 16 hPa (τ_em = 0.5, eq. 3),
//! F = 2l ln(q_f/q_i) [πB(ν₀, T_em) − πB(ν₀, T_strat)], eqs. (7) and (13). Here the band is
//! gray: its width is W = 2l ln(CO₂/c_ref) (≥ 0) and its Planck fraction W πB(ν, T)/σT⁴
//! (eq. 7 takes B at ν₀; here at the centre of each piece). In the paper the wavenumbers
//! that switch under a CO₂ change are the band's outer edges, near 585 and 750 cm⁻¹, where
//! the blocked emission is that of the H₂O lines and of the window continuum; the gray
//! band's core sits in the rest bands' spectrum. So the band is split: two wings of width
//! l ln(CO₂/c_win) (≥ 0, at most W/2 each), the upper one taken from the window and the lower
//! one from the weak rest pseudo-band, and a core (the remaining width) taken from the two
//! rest pseudo-bands in proportion. A CO₂ change above c_win moves only wing flux. The band's optical
//! depth is that of the band centre, dτ_flux = D κ₀ q (p/p_ref) dp/g (q the CO₂ mass mixing
//! ratio), so a doubling moves 2l ln 2 of Planck flux from the window and weak-band emission
//! levels (where H₂O sets them, the overlap of the paper) to the CO₂ emission level. Knobs:
//! l, c_ref [ppm], κ₀, c_win [ppm]; the paper's values are the starting point of the fit. No water vapour in the
//! band: at the band-centre opacity (τ_flux ≈ 1600 at the surface) it would not change the
//! emission. Turning the band on adds a fourth longwave band to the solve.
//!
//! **Optional stratospheric CO₂ term** (`lw_co2_strat = [l, κ₀, p_D]`, absent = off; owner decision
//! on question 26, 2026-12-09): the exponential band of Jeevanjee et al. (2021), eqs. (1)–(2),
//! κ(ν) = κ₀ exp(−|ν − ν₀|/l), cut into three gray sub-bands, |ν − ν₀| in
//! [0, 1), [1, 2.5), [2.5, 4.5) × l on both sides of ν₀ = 667.5 cm⁻¹ (the upper side cut at the
//! window edge). Sub-band j absorbs with κ₀ exp(−m_j) (m_j the midpoint of its edges in units of
//! l, the geometric mean of κ over it), pressure-broadened linearly as in eq. (2):
//! dτ_flux = D κ₀ e^(−m_j) q_c (max(p, p_D)/p_ref) dp/g, D = 1.5, p_ref = 100 hPa, q_c the CO₂ mass
//! mixing ratio; to it is added the weak rest band's own optical depth of the layer (the water
//! lines and continuum that overlap the CO₂ band; the paper's H₂O emission level, eqs. 8–9).
//! Each sub-band emits from its own level (τ ∝ κ p²), so the CO₂ cooling spreads over ln p
//! instead of one layer (the single gray band above). p_D (0 = the paper's linear form) stops the
//! pressure broadening where the lines become Doppler-broadened: the Lorentz half-width of CO₂
//! lines, about 0.07 cm⁻¹ atm⁻¹, falls to the Doppler half-width, (ν/c)√(2 ln2 kT/m) ≈ 5e-4 cm⁻¹ at
//! 667 cm⁻¹ and 220 K, near 8 hPa (my estimate from these standard expressions; p_D is fitted).
//! Planck fractions: the integral of πB_ν
//! over the two intervals, out of the two rest pseudo-bands in proportion. Exclusive with
//! `lw_co2_band`.
//!
//! **Optional two-part ozone band** (`lw_ozone_band = [f, τ_core, τ_wing]`, absent = off;
//! question 26): the 980–1080 cm⁻¹ interval (RRTMG longwave band 7, key absorbers H₂O and O₃;
//! climlab `rrtmg_lw.py` band limits) carved out of the window as two sub-bands with the ozone
//! weights w_k (Σ w_k = 1; the Gaussian of `lw_ozone_p` / `lw_ozone_width`, each unset = the
//! shortwave value): a core (share f of the interval's Planck flux, vertical column optical
//! depth τ_core) and wings (share 1 − f, τ_wing), each on top of the window band's own layer
//! optical depth. An opaque core emits to space from the top of the ozone layer (cooling the
//! upper stratosphere); thin wings absorb the upwelling window radiance below (warming
//! 30–100 hPa); one gray term can do only the second. Exclusive with `lw_ozone_tau` > 0.
//!
//! **Optional Earth-composition aerosol** (`aerosol_tau`, `aerosol_ssa`, `aerosol_g` = [visible,
//! near-IR], `aerosol_lw_tau`, `aerosol_exp`; owner decision of 2026-12-09, ruling 4): column
//! extinction optical depth, single-scattering albedo and asymmetry per shortwave band group
//! (both near-IR bands take the near-IR values), added to each layer's gas optics with ω and g
//! weighted by scattering; and a non-scattering absorption optical depth in the window (and in
//! the ozone band carved from it). Each layer gets the column fraction σ_{k+½}^{m+1} −
//! σ_{k−½}^{m+1} (dτ/dσ ∝ σ^m, m = `aerosol_exp`). Earth values (`tools/macv2_aerosol.py`) are
//! global annual means of the MACv2 climatology (Kinne 2019, Tellus B 71,
//! doi:10.1080/16000889.2019.1623639; data ftp-projects.mpimet.mpg.de/aerocom/climatology/
//! MACv2_2018): τ 0.1346 / 0.0809, ω 0.9176 / 0.9566, g 0.7136 / 0.6942 (5772 K flux-weighted
//! over the bands), window absorption τ 0.0200, m 3.19 from the ECHAM-HAM height fractions of
//! its Table 3. Off (bitwise) when both optical depths are 0, the default.
//!
//! All knobs are refitted to RRTMG clear-sky fluxes by `tools/calibrate_radiation.py`;
//! the fitted values and residuals are in `docs/radiation/` and these defaults.

use super::cloud_bands;
use super::planck;
use super::solver::{LayerOptics, DIFFUSIVITY};
use super::spectrum::Spectrum;
use super::star_bands::StarBands;
use super::Opacity;
use crate::physics::column::{ColumnCtx, ColumnState};

/// Reference column: p₀ \[Pa\] and g \[m s⁻²\] of the Earth-fitted constants.
const P0: f64 = 1e5;
const G0: f64 = 9.81;

/// Ozone column optical depth and centre pressure \[Pa\] of the Earth configuration
/// (visible band; Earth cases set `ozone_tau` and `ozone_p` to them), fitted to RRTMG with
/// climlab's ozone profile (docs/radiation/calibration.md).
pub const EARTH_OZONE_TAU: f64 = 0.02425;
pub const EARTH_OZONE_P: f64 = 6429.6;

/// Window Planck fraction tabulated in temperature (the series of [`planck`] per layer
/// and step is a large share of the radiation cost): 50–1000 K every 0.25 K, linear
/// interpolation (error < 1e-7), direct evaluation outside.
#[derive(Debug, Clone, Default)]
struct WindowTable {
    edges: [f64; 2],
    values: Vec<f64>,
}

const TABLE_T0: f64 = 50.0;
const TABLE_DT: f64 = 0.25;
const TABLE_N: usize = 3801;

impl WindowTable {
    fn new(edges: [f64; 2]) -> Self {
        WindowTable {
            edges,
            values: (0..TABLE_N)
                .map(|i| {
                    planck::fraction_between(edges[0], edges[1], TABLE_T0 + i as f64 * TABLE_DT)
                })
                .collect(),
        }
    }
    fn get(&self, t: f64) -> f64 {
        let x = (t - TABLE_T0) / TABLE_DT;
        if x >= 0.0 && x < (TABLE_N - 1) as f64 {
            let i = x as usize;
            let w = x - i as f64;
            (1.0 - w) * self.values[i] + w * self.values[i + 1]
        } else {
            planck::fraction_between(self.edges[0], self.edges[1], t)
        }
    }
}

/// Planck fraction of a set of wavelength intervals \[m\], tabulated like [`WindowTable`].
#[derive(Debug, Clone)]
struct IntervalTable {
    intervals: Vec<[f64; 2]>,
    values: Vec<f64>,
}

impl IntervalTable {
    fn direct(intervals: &[[f64; 2]], t: f64) -> f64 {
        intervals
            .iter()
            .map(|e| planck::fraction_between(e[0], e[1], t))
            .sum()
    }
    fn new(intervals: Vec<[f64; 2]>) -> Self {
        let values = (0..TABLE_N)
            .map(|i| Self::direct(&intervals, TABLE_T0 + i as f64 * TABLE_DT))
            .collect();
        IntervalTable { intervals, values }
    }
    fn get(&self, t: f64) -> f64 {
        let x = (t - TABLE_T0) / TABLE_DT;
        if x >= 0.0 && x < (TABLE_N - 1) as f64 {
            let i = x as usize;
            let w = x - i as f64;
            (1.0 - w) * self.values[i] + w * self.values[i + 1]
        } else {
            Self::direct(&self.intervals, t)
        }
    }
}

/// Cache of the window Planck fractions (filled on first use; not a knob), and of the
/// sub-bands of the optional stratospheric CO₂ term and ozone band.
#[derive(Debug, Clone, Default)]
pub struct PlanckCache(
    std::sync::OnceLock<WindowTable>,
    std::sync::OnceLock<Vec<IntervalTable>>,
);

/// Knobs of the semi-gray scheme (`[radiation]` keys of the same names).
#[derive(Debug, Clone)]
pub struct SemiGray {
    /// Edge between `vis` and the near-IR bands \[m\].
    pub vis_edge: f64,
    /// Share of the near-IR flux in `nir_weak`.
    pub nir_weak_share: f64,
    /// Rayleigh column optical depth per band at p₀, Earth gravity.
    pub rayleigh: [f64; 3],
    /// Column absorption optical depth of the well-mixed gases in the two near-IR bands at
    /// p₀, Earth gravity.
    pub dry_abs: [f64; 2],
    /// Water-vapour mass absorption coefficients of the two near-IR bands \[m² kg⁻¹\].
    pub k_wv: [f64; 2],
    /// Pressure scaling of the shortwave vapour absorption: reference pressure \[Pa\] and
    /// exponent.
    pub wv_p_ref: f64,
    pub wv_n: f64,
    /// Ozone-like visible absorber: column optical depth, centre pressure \[Pa\], width in
    /// ln p.
    pub ozone_tau: f64,
    pub ozone_p: f64,
    pub ozone_width: f64,
    /// Longwave ozone: column absorption optical depth of the window band (vertical), placed
    /// like the shortwave ozone (`ozone_p`, `ozone_width`); 0 = no ozone (the default).
    pub lw_ozone_tau: f64,
    /// Own centre pressure \[Pa\] and ln-p width of the longwave ozone term; None = the
    /// shortwave `ozone_p` / `ozone_width` (the default).
    pub lw_ozone_p: Option<f64>,
    pub lw_ozone_width: Option<f64>,
    /// Longwave `rest` band (weak part): a, b, c, d; the strong part and its share of the
    /// rest band's Planck flux.
    pub lw_rest: [f64; 4],
    pub lw_rest_strong: [f64; 4],
    pub lw_strong_share: f64,
    /// Longwave `window` band: a_w, b_w, c_w, d_w.
    pub lw_window: [f64; 4],
    /// Window edges \[m\].
    pub window: [f64; 2],
    /// Pressure exponent n of the line terms and its reference pressure \[Pa\].
    pub lw_n: f64,
    pub lw_p_ref: f64,
    /// Pressure exponent of the window band's line term (a_w + b_w q); None = `lw_n` (the
    /// default). A form option of step 3b of the owner decision of 2026-12-08 (offline fit
    /// only; nothing adopted).
    pub lw_n_window: Option<f64>,
    /// Pressure exponent of the CO₂ terms and the curvature κ of their amount dependence.
    pub lw_n_co2: f64,
    pub lw_co2_curvature: f64,
    /// Below [`CO2_CHORD`] ppm the well-mixed part of each band stays above
    /// its chord to zero CO₂ (`lw_low_co2 = "chord"`, see the module doc); false = off (the default).
    pub lw_low_co2_chord: bool,
    /// Optional CO₂ band (see the module doc): l \[cm⁻¹\] (0 = off), c_ref \[ppm\],
    /// κ₀ \[m² kg⁻¹\], c_win \[ppm\].
    pub lw_co2_band: [f64; 4],
    /// Optional stratospheric CO₂ term (see the module doc): l \[cm⁻¹\], κ₀ \[m² kg⁻¹\],
    /// p_D \[Pa\]; None = off (the default).
    pub lw_co2_strat: Option<[f64; 3]>,
    /// Optional two-part ozone band (see the module doc): core share f, τ_core, τ_wing;
    /// None = off (the default).
    pub lw_ozone_band: Option<[f64; 3]>,
    /// Optional Earth-composition aerosol (see the module doc): extinction optical depth,
    /// single-scattering albedo and asymmetry of the column in the visible and the near-IR
    /// bands, the absorption optical depth of the window, and the profile exponent m
    /// (dτ/dσ ∝ σ^m). Off when both optical depths are 0 (the default).
    pub aerosol_tau: [f64; 2],
    pub aerosol_ssa: [f64; 2],
    pub aerosol_g: [f64; 2],
    pub aerosol_lw_tau: f64,
    pub aerosol_exp: f64,
    /// CO₂ volume mixing ratio \[ppm\] (from the atmosphere composition).
    pub co2_ppm: f64,
    /// The star-following shortwave form (`sw_form = "star_bands"`, [`super::star_bands`]);
    /// None = the two-term form (`sw_form = "two_term"`; the default before 2026-12-18). The
    /// longwave is the same in both.
    pub sw_star_bands: Option<StarBands>,
    /// Separate near-IR cloud bands (`cloud_nir_bands = "separate"`, [`super::cloud_bands`]):
    /// per solver band, (gas term, Slingo cloud band); None = `"combined"`, one
    /// solver band per gas term. Set with [`SemiGray::with_cloud_nir_bands`].
    pub cloud_split: Option<cloud_bands::Split>,
    /// Window Planck fractions for `window` (built on first use).
    pub table: PlanckCache,
}

impl Default for SemiGray {
    fn default() -> Self {
        SemiGray {
            vis_edge: 0.75e-6,
            nir_weak_share: 0.717843,
            rayleigh: [0.18658, 0.0, 0.02],
            dry_abs: [0.0, 0.405527],
            k_wv: [0.00246404, 0.237921],
            wv_p_ref: P0,
            wv_n: 0.372311,
            ozone_tau: 0.0,
            ozone_p: 1000.0,
            ozone_width: 1.0,
            lw_ozone_tau: 0.0,
            lw_ozone_p: None,
            lw_ozone_width: None,
            lw_rest: [0.532771, 24.6202, 518.083, 0.0],
            lw_rest_strong: [7.83502, 30.9345, 19261.6, 3.83602],
            lw_strong_share: 0.426911,
            lw_window: [0.0, 346.427, 2046.88, 0.0658702],
            window: [8e-6, 14e-6],
            lw_n: 0.453076,
            lw_p_ref: P0,
            lw_n_window: None,
            lw_n_co2: 0.0,
            lw_co2_curvature: 0.223756,
            lw_low_co2_chord: false,
            lw_co2_band: [0.0, 1.0, 50.0, 1.0],
            lw_co2_strat: None,
            lw_ozone_band: None,
            aerosol_tau: [0.0; 2],
            aerosol_ssa: [1.0; 2],
            aerosol_g: [0.0; 2],
            aerosol_lw_tau: 0.0,
            aerosol_exp: 3.19,
            co2_ppm: 400.0,
            sw_star_bands: None,
            cloud_split: None,
            table: PlanckCache::default(),
        }
    }
}

impl SemiGray {
    /// The scheme with the near-IR cloud bands kept apart (`separate`) or combined (the
    /// default); call after `sw_star_bands` is set.
    pub fn with_cloud_nir_bands(self, separate: bool) -> Self {
        let cloud_split = separate.then(|| {
            let n = self.gas_sw_bands();
            cloud_bands::split(n, |i| self.gas_albedo_band(i))
        });
        SemiGray {
            cloud_split,
            ..self
        }
    }

    /// Number of gas shortwave terms (solver bands without the cloud split).
    fn gas_sw_bands(&self) -> usize {
        self.sw_star_bands.as_ref().map_or(3, |s| s.terms.len())
    }

    /// Surface-albedo band of gas term `band`.
    fn gas_albedo_band(&self, band: usize) -> usize {
        match &self.sw_star_bands {
            Some(sb) => sb.terms[band].albedo_band,
            None => usize::from(band > 0),
        }
    }

    /// Fraction of the star's flux in each gas term (without the cloud split).
    fn gas_sw_weights(&self, spectrum: &Spectrum, out: &mut [f64]) {
        if let Some(sb) = &self.sw_star_bands {
            sb.term_weights(spectrum, out);
            return;
        }
        let vis = spectrum.fraction_below(self.vis_edge);
        out[0] = vis;
        out[1] = (1.0 - vis) * self.nir_weak_share;
        out[2] = (1.0 - vis) * (1.0 - self.nir_weak_share);
    }

    /// Copy each gas term's shortwave layer optics into its solver bands of the cloud split
    /// (in place, from the last band down, so no source is overwritten before it is read).
    fn spread_split(&self, l: usize, out: &mut LayerOptics) {
        let Some(split) = &self.cloud_split else {
            return;
        };
        for (e, &(i, _)) in split.iter().enumerate().rev() {
            if e != i {
                for a in [&mut out.sw_tau, &mut out.sw_ssa, &mut out.sw_g] {
                    a.copy_within(i * l..(i + 1) * l, e * l);
                }
            }
        }
    }

    /// The CO₂ amount term: L + κL² with L = ln(CO₂/360 ppm). The curvature κ lets the
    /// forcing per doubling grow with the amount, as in the RRTMG reference (about 3.4,
    /// 4.1 and 5.1 W m⁻² per doubling at 100–280, 400–800 and 2000–10000 ppm for the
    /// 290 K column). The parabola holds in the range of the fit; below [`CO2_FIT_MIN`] it goes
    /// on along its tangent there, so less CO₂ never adds opacity.
    pub(super) fn co2_log(&self) -> f64 {
        self.co2_log_at(self.co2_ppm)
    }
    fn co2_log_at(&self, ppm: f64) -> f64 {
        let l = (ppm.max(1e-9) / 360.0).ln();
        let k = self.lw_co2_curvature;
        if ppm >= CO2_FIT_MIN {
            return l + k * l * l;
        }
        let l1 = (CO2_FIT_MIN / 360.0).ln();
        l1 + k * l1 * l1 + (1.0 + 2.0 * k * l1).max(0.0) * (l - l1)
    }
    /// What `lw_low_co2 = "chord"` adds to a band whose well-mixed part is
    /// D = `dry` + `d_pc` · F(CO₂); `None` (nothing is added, bit for bit) when off or from
    /// [`CO2_CHORD`] upwards. Never negative.
    pub(super) fn chord_lift(&self) -> Option<impl Fn(f64, f64) -> f64> {
        if !self.lw_low_co2_chord || self.co2_ppm >= CO2_CHORD {
            return None;
        }
        let (f, f0) = (self.co2_log(), self.co2_log_at(CO2_CHORD));
        let share = (self.co2_ppm / CO2_CHORD).max(0.0);
        Some(move |dry: f64, d_pc: f64| {
            let d0 = dry + d_pc * f0;
            let floor = if d0 > 0.0 { d0 * share } else { d0 };
            (floor - (dry + d_pc * f)).max(0.0)
        })
    }
    fn co2_band_on(&self) -> bool {
        self.lw_co2_band[0] > 0.0
    }
    /// Width of each wing of the CO₂ band \[m⁻¹\]: l ln(CO₂/c_win), at least 0.
    fn co2_wing_width(&self) -> f64 {
        let [l, _, _, c_win] = self.lw_co2_band;
        (l * (self.co2_ppm.max(1e-9) / c_win.max(1e-9)).ln()).max(0.0) * 100.0
    }
    /// Width of the CO₂ band \[m⁻¹\]: 2l ln(CO₂/c_ref), at least 0.
    fn co2_band_width(&self) -> f64 {
        let [l, c_ref, _, _] = self.lw_co2_band;
        (2.0 * l * (self.co2_ppm.max(1e-9) / c_ref.max(1e-9)).ln()).max(0.0) * 100.0
    }
}

/// Sub-band edges of the stratospheric CO₂ term, |ν − ν₀| in units of l.
pub const CO2_STRAT_EDGES: [f64; 4] = [0.0, 1.0, 2.5, 4.5];
/// Interval of the two-part ozone band \[m⁻¹\]: RRTMG longwave band 7, 980–1080 cm⁻¹.
pub const OZONE_BAND: [f64; 2] = [98_000.0, 108_000.0];

impl SemiGray {
    fn n_co2_strat(&self) -> usize {
        if self.lw_co2_strat.is_some() {
            CO2_STRAT_EDGES.len() - 1
        } else {
            0
        }
    }
    fn n_ozone_band(&self) -> usize {
        if self.lw_ozone_band.is_some() {
            2
        } else {
            0
        }
    }
    /// First band index of the stratospheric CO₂ sub-bands.
    fn co2_strat_first(&self) -> usize {
        3 + usize::from(self.co2_band_on())
    }
    /// Wavelength intervals \[m\] of the stratospheric CO₂ sub-bands (two per sub-band; the
    /// upper side cut at the window's long-wave edge) and of the ozone band.
    fn extra_intervals(&self) -> Vec<Vec<[f64; 2]>> {
        let mut out = Vec::new();
        if let Some([l, _, _]) = self.lw_co2_strat {
            let l = l * 100.0; // m⁻¹
            let nu_win = 1.0 / self.window[1];
            for j in 0..CO2_STRAT_EDGES.len() - 1 {
                let (a, b) = (CO2_STRAT_EDGES[j] * l, CO2_STRAT_EDGES[j + 1] * l);
                let lo = [CO2_NU0 - b, CO2_NU0 - a];
                let hi = [CO2_NU0 + a, (CO2_NU0 + b).min(nu_win)];
                let mut v = vec![[1.0 / lo[1], 1.0 / lo[0]]];
                if hi[1] > hi[0] {
                    v.push([1.0 / hi[1], 1.0 / hi[0]]);
                }
                out.push(v);
            }
        }
        if self.lw_ozone_band.is_some() {
            out.push(vec![[1.0 / OZONE_BAND[1], 1.0 / OZONE_BAND[0]]]);
        }
        out
    }
    /// Planck fractions of the extra intervals at temperature t.
    fn extra_fractions(&self, t: f64) -> Vec<f64> {
        let iv = self.extra_intervals();
        let tabs = self
            .table
            .1
            .get_or_init(|| iv.iter().cloned().map(IntervalTable::new).collect());
        iv.iter()
            .enumerate()
            .map(|(i, v)| match tabs.get(i) {
                Some(tb) if tb.intervals == *v => tb.get(t),
                _ => IntervalTable::direct(v, t),
            })
            .collect()
    }
    /// The ozone weights of the layers (Σ = 1; zeros if every weight underflows).
    fn aerosol_on(&self) -> bool {
        self.aerosol_tau.iter().any(|&t| t > 0.0) || self.aerosol_lw_tau > 0.0
    }
    fn ozone_weights(&self, ctx: &ColumnCtx, l: usize) -> Vec<f64> {
        let p0 = self.lw_ozone_p.unwrap_or(self.ozone_p);
        let w0 = self.lw_ozone_width.unwrap_or(self.ozone_width);
        let wk: Vec<f64> = (0..l)
            .map(|k| {
                let x = (ctx.p[k] / p0).ln() / w0;
                (-0.5 * x * x).exp() * ctx.dp[k] / ctx.p[k]
            })
            .collect();
        let sum: f64 = wk.iter().sum();
        if sum > 0.0 && sum.is_finite() {
            wk.into_iter().map(|w| w / sum).collect()
        } else {
            vec![0.0; l]
        }
    }
}

/// Lowest CO₂ \[ppm\] of the columns the longwave was fitted to (SPEC.md P3 acceptance 2;
/// `tools/calibrate_radiation.py`).
const CO2_FIT_MIN: f64 = 100.0;
/// Amount \[ppm\] below which `lw_low_co2 = "chord"` acts: the lowest CO₂ of the Earth cases, the
/// border set in question 390 (not fitted).
pub(super) const CO2_CHORD: f64 = 348.0;
/// Band centre of the CO₂ band \[m⁻¹\] (Jeevanjee et al. 2021, Table 1: 667.5 cm⁻¹).
const CO2_NU0: f64 = 66_750.0;
/// Reference pressure of κ₀ \[Pa\] and the paper's diffusivity factor (Table 1, eq. 2).
const CO2_P_REF: f64 = 1e4;
const CO2_D: f64 = 1.5;
/// Molar mass of CO₂ \[kg mol⁻¹\] and the molar gas constant \[J mol⁻¹ K⁻¹\].
const M_CO2: f64 = 44.0095e-3;
const R_MOLAR: f64 = 8.314_462_618;

/// πB_ν(ν, T) / σT⁴ per unit wavenumber \[m\] at wavenumber `nu` \[m⁻¹\].
fn planck_density(nu: f64, t: f64) -> f64 {
    let (h, c) = (6.626_070_15e-34, 2.997_924_58e8);
    let b = 2.0 * h * c * c * nu.powi(3) / ((planck::C2 * nu / t).exp_m1());
    std::f64::consts::PI * b / (super::STEFAN_BOLTZMANN * t.powi(4))
}

impl Opacity for SemiGray {
    fn sw_bands(&self) -> usize {
        self.cloud_split
            .as_ref()
            .map_or_else(|| self.gas_sw_bands(), |s| s.len())
    }
    fn lw_bands(&self) -> usize {
        let base = if self.co2_band_on() { 4 } else { 3 };
        base + self.n_co2_strat() + self.n_ozone_band()
    }
    fn layer_optics(&self, ctx: &ColumnCtx, st: &ColumnState, out: &mut LayerOptics) {
        let l = st.nlev;
        let g = ctx.planet.gravity;
        let q = st.humidity();
        let lc = self.co2_log();
        let lift = self.chord_lift();
        let [a, b, c, d] = self.lw_rest;
        let [aw, bw, cw, dw] = self.lw_window;
        let [a2, b2, c2, d2] = self.lw_rest_strong;
        // ozone weights (Gaussian in ln p), normalised over the column
        let oz = |k: usize| {
            let x = (ctx.p[k] / self.ozone_p).ln() / self.ozone_width;
            (-0.5 * x * x).exp() * ctx.dp[k] / ctx.p[k]
        };
        let oz_sum: f64 = if self.ozone_tau > 0.0 || self.lw_ozone_tau > 0.0 {
            (0..l).map(oz).sum()
        } else {
            0.0
        };
        // the longwave term's own placement (step 3b option); None: the shortwave weights
        let own = (self.lw_ozone_tau > 0.0
            && (self.lw_ozone_p.is_some() || self.lw_ozone_width.is_some()))
        .then(|| {
            let (p0, w0) = (
                self.lw_ozone_p.unwrap_or(self.ozone_p),
                self.lw_ozone_width.unwrap_or(self.ozone_width),
            );
            let wk: Vec<f64> = (0..l)
                .map(|k| {
                    let x = (ctx.p[k] / p0).ln() / w0;
                    (-0.5 * x * x).exp() * ctx.dp[k] / ctx.p[k]
                })
                .collect();
            let sum: f64 = wk.iter().sum();
            // a placement far outside the column underflows every weight: no term, not 0/0
            if sum > 0.0 && sum.is_finite() {
                wk.into_iter()
                    .map(|w| self.lw_ozone_tau * w / sum)
                    .collect::<Vec<f64>>()
            } else {
                vec![0.0; l]
            }
        });
        let oz_band = self.lw_ozone_band.map(|v| (v, self.ozone_weights(ctx, l)));
        let s0 = self.co2_strat_first();
        let o0 = s0 + self.n_co2_strat();
        let qc = self.co2_ppm * 1e-6 * M_CO2 * ctx.planet.gas_constant / R_MOLAR;
        let aer = self.aerosol_on().then(|| {
            let e = self.aerosol_exp + 1.0;
            (0..l)
                .map(|k| ctx.sigma_half[k + 1].powf(e) - ctx.sigma_half[k].powf(e))
                .collect::<Vec<f64>>()
        });
        for k in 0..l {
            let qk = q.map_or(0.0, |q| q[k].max(0.0));
            let x = ctx.dp[k] / P0 * (G0 / g); // Δp/p₀ of an Earth column of equal mass
            let m = ctx.dp[k] / g; // layer mass [kg m⁻²]
                                   // shortwave
            let mut abs_vis = 0.0;
            let mut win_o3 = 0.0;
            if oz_sum > 0.0 {
                // the shortwave expression as before the longwave term (bitwise neutral)
                abs_vis = self.ozone_tau * oz(k) / oz_sum;
                win_o3 = self.lw_ozone_tau * oz(k) / oz_sum;
            }
            if let Some(w) = &own {
                win_o3 = w[k];
            }
            let pw = (ctx.p[k] / self.wv_p_ref).powf(self.wv_n);
            if let Some(sb) = &self.sw_star_bands {
                // the star-following form (star_bands.rs): gray terms of either albedo band
                for (band, t) in sb.terms.iter().enumerate() {
                    let ray = t.rayleigh * x;
                    let vis_o3 = if t.albedo_band == 0 { abs_vis } else { 0.0 };
                    let tau = ray + vis_o3 + (t.k_wv * qk * m + t.dry_abs * x) * pw;
                    let i = band * l + k;
                    out.sw_tau[i] = tau;
                    out.sw_ssa[i] = if tau > 0.0 { ray / tau } else { 0.0 };
                    out.sw_g[i] = 0.0;
                }
            } else {
                let absorb = [
                    abs_vis,
                    (self.k_wv[0] * qk * m + self.dry_abs[0] * x) * pw,
                    (self.k_wv[1] * qk * m + self.dry_abs[1] * x) * pw,
                ];
                for band in 0..3 {
                    let ray = self.rayleigh[band] * x;
                    let t = ray + absorb[band];
                    let i = band * l + k;
                    out.sw_tau[i] = t;
                    out.sw_ssa[i] = if t > 0.0 { ray / t } else { 0.0 };
                    out.sw_g[i] = 0.0;
                }
            }
            // longwave (flux optical depths → vertical)
            let pr = ctx.p[k] / self.lw_p_ref;
            let pd = pr.powf(self.lw_n);
            let pc = pr.powf(self.lw_n_co2) * lc;
            let mut rest = pd * (a + b * (c * qk).ln_1p()) + d * pc;
            let mut strong = pd * (a2 + b2 * (c2 * qk).ln_1p()) + d2 * pc;
            let pdw = self.lw_n_window.map_or(pd, |n| pr.powf(n));
            let mut win = pdw * (aw + bw * qk) + dw * pc + cw * qk * qk * pr;
            if let Some(lift) = &lift {
                let pn = pr.powf(self.lw_n_co2);
                rest += lift(pd * a, d * pn);
                strong += lift(pd * a2, d2 * pn);
                win += lift(pdw * aw, dw * pn);
            }
            let (rest, strong, win) = (rest.max(0.0), strong.max(0.0), win.max(0.0));
            out.lw_tau[k] = win * x / DIFFUSIVITY + win_o3;
            out.lw_tau[l + k] = rest * x / DIFFUSIVITY;
            out.lw_tau[2 * l + k] = strong * x / DIFFUSIVITY;
            if self.co2_band_on() {
                let tau = CO2_D * self.lw_co2_band[2] * qc * (ctx.p[k] / CO2_P_REF) * m;
                out.lw_tau[3 * l + k] = tau / DIFFUSIVITY;
            }
            if let Some([_, kappa0, p_d]) = self.lw_co2_strat {
                let pb = ctx.p[k].max(p_d);
                let base = CO2_D * kappa0 * qc * (pb / CO2_P_REF) * m / DIFFUSIVITY;
                let weak = out.lw_tau[l + k];
                for j in 0..CO2_STRAT_EDGES.len() - 1 {
                    let mid = 0.5 * (CO2_STRAT_EDGES[j] + CO2_STRAT_EDGES[j + 1]);
                    out.lw_tau[(s0 + j) * l + k] = base * (-mid).exp() + weak;
                }
            }
            if let Some(([_, t_core, t_wing], w)) = &oz_band {
                let bg = win * x / DIFFUSIVITY;
                out.lw_tau[o0 * l + k] = t_core * w[k] + bg;
                out.lw_tau[(o0 + 1) * l + k] = t_wing * w[k] + bg;
            }
            if let Some(w) = &aer {
                // shortwave: extinction added to the gas layer, ω and g weighted by scattering
                for band in 0..self.gas_sw_bands() {
                    let j = self.gas_albedo_band(band);
                    let i = band * l + k;
                    let ta = self.aerosol_tau[j] * w[k];
                    let t = out.sw_tau[i] + ta;
                    let s_gas = out.sw_tau[i] * out.sw_ssa[i];
                    let s_aer = ta * self.aerosol_ssa[j];
                    let s = s_gas + s_aer;
                    out.sw_g[i] = if s > 0.0 {
                        (s_gas * out.sw_g[i] + s_aer * self.aerosol_g[j]) / s
                    } else {
                        0.0
                    };
                    out.sw_ssa[i] = if t > 0.0 { s / t } else { 0.0 };
                    out.sw_tau[i] = t;
                }
                // longwave: absorption in the window and the ozone band carved from it
                let ta = self.aerosol_lw_tau * w[k];
                out.lw_tau[k] += ta;
                if oz_band.is_some() {
                    out.lw_tau[o0 * l + k] += ta;
                    out.lw_tau[(o0 + 1) * l + k] += ta;
                }
            }
        }
        self.spread_split(l, out);
    }
    fn sw_weights(&self, spectrum: &Spectrum, out: &mut [f64]) {
        if let Some(split) = &self.cloud_split {
            // the gas terms' weights, shared out over the Slingo near-IR bands by the star
            let mut gas = vec![0.0; self.gas_sw_bands()];
            self.gas_sw_weights(spectrum, &mut gas);
            let shares = match &self.sw_star_bands {
                Some(sb) => cloud_bands::star_band_shares(sb, spectrum),
                None => vec![cloud_bands::nir_shares(spectrum); gas.len()],
            };
            for (o, &(i, j)) in out.iter_mut().zip(split) {
                *o = if j == 0 {
                    gas[i]
                } else {
                    gas[i] * shares[i][j - 1]
                };
            }
            return;
        }
        self.gas_sw_weights(spectrum, out);
    }
    fn sw_albedo_band(&self, band: usize) -> usize {
        match &self.cloud_split {
            Some(split) => self.gas_albedo_band(split[band].0),
            None => self.gas_albedo_band(band),
        }
    }
    fn sw_cloud_band(&self, band: usize) -> Option<usize> {
        self.cloud_split.as_ref().map(|split| split[band].1)
    }
    fn lw_planck_fraction(&self, t: f64, out: &mut [f64]) {
        let tab = self.table.0.get_or_init(|| WindowTable::new(self.window));
        let w = if tab.edges == self.window {
            tab.get(t)
        } else {
            planck::fraction_between(self.window[0], self.window[1], t)
        };
        // CO₂ band: the widening beyond c_win, l ln(CO₂/c_win) on each side, comes out of the
        // window (upper wing) and the weak rest band (lower wing); the core that remains out
        // of the two rest pseudo-bands in proportion. B at the centre of each piece.
        let (cw, cweak, ccore) = if self.co2_band_on() {
            let width = self.co2_band_width();
            let wing = self.co2_wing_width().min(0.5 * width);
            let core = width - 2.0 * wing;
            let cw = (wing * planck_density(CO2_NU0 + 0.5 * width - 0.5 * wing, t)).min(w);
            let weak = (1.0 - w) * (1.0 - self.lw_strong_share);
            let cweak = (wing * planck_density(CO2_NU0 - 0.5 * width + 0.5 * wing, t)).min(weak);
            let ccore = (core * planck_density(CO2_NU0, t)).min(1.0 - w - cweak);
            (cw, cweak, ccore)
        } else {
            (0.0, 0.0, 0.0)
        };
        out[0] = w - cw;
        out[1] = (1.0 - w - ccore) * (1.0 - self.lw_strong_share) - cweak;
        out[2] = (1.0 - w - ccore) * self.lw_strong_share;
        if self.co2_band_on() {
            out[3] = cw + cweak + ccore;
        }
        if self.lw_co2_strat.is_some() || self.lw_ozone_band.is_some() {
            let fr = self.extra_fractions(t);
            let n = self.n_co2_strat();
            if n > 0 {
                // out of the two rest pseudo-bands in proportion (at most all of them)
                let rest = out[1] + out[2];
                let total: f64 = fr[..n].iter().sum();
                let scale = if total > rest { rest / total } else { 1.0 };
                let keep = if rest > 0.0 {
                    (rest - total * scale) / rest
                } else {
                    0.0
                };
                out[1] *= keep;
                out[2] *= keep;
                let s0 = self.co2_strat_first();
                for j in 0..n {
                    out[s0 + j] = fr[j] * scale;
                }
            }
            if let Some([f, _, _]) = self.lw_ozone_band {
                let o3 = fr[n].min(out[0]);
                out[0] -= o3;
                let o0 = self.co2_strat_first() + n;
                out[o0] = f * o3;
                out[o0 + 1] = (1.0 - f) * o3;
            }
        }
    }
}

/// `[radiation]` keys of the semi-gray scheme.
pub const KEYS: &[&str] = &[
    "vis_edge",
    "nir_weak_share",
    "rayleigh",
    "k_wv",
    "dry_abs",
    "wv_p_ref",
    "wv_n",
    "ozone_tau",
    "ozone_p",
    "ozone_width",
    "lw_ozone_tau",
    "lw_ozone_p",
    "lw_ozone_width",
    "lw_rest",
    "lw_window",
    "lw_rest_strong",
    "lw_strong_share",
    "lw_n",
    "lw_n_window",
    "lw_n_co2",
    "lw_co2_curvature",
    "lw_low_co2",
    "lw_co2_band",
    "lw_co2_strat",
    "lw_ozone_band",
    "aerosol_tau",
    "aerosol_ssa",
    "aerosol_g",
    "aerosol_lw_tau",
    "aerosol_exp",
    "lw_p_ref",
    "sw_form",
    "sw_terms",
    "sw_term_weights",
    "cloud_nir_bands",
    "albedo",
    "t_surface_default",
    "reflectance",
    "planetary_albedo",
    "interval",
];
