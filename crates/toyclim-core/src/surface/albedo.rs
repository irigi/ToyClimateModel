//! Surface albedo per tile in two bands, visible (λ ≤ 0.7 µm) and near-IR (SPEC.md §9.4.6);
//! until P3 the broadband value is the mean of the two weighted by the star's visible
//! fraction (Planck spectrum at T_eff).
//!
//! Snow and sea ice: CAM6 Scientific Guide §8.3 (the CCSM3 two-band parameterization used by
//! Shields et al. 2013, Astrobiology 13, 715, §2.2):
//! - dry snow 0.96 / 0.68; melting snow (T_s ≥ T_melt − 1 K) loses 0.10 / 0.15 per K;
//! - bare dry sea ice (thicker than 0.5 m) 0.73 / 0.33; melting loses 0.075 / 0.075 per K;
//! - snow over ice covers f_s = h_s / (h_s + 0.02 m) (with ρ_s = 330 kg m⁻³:
//!   S / (S + 6.6 kg m⁻²)).
//!
//! Both are replaced by one prescribed value when `ice_snow_fixed` is set (case key B6).
//!
//! The cold values alone can be set per case (`[surface] ice_albedo`, `snow_albedo`; off = the
//! values above). Made for Shields et al. (2013), who used CCSM3's: "Default near-IR and visible
//! wavelength band albedos are 0.3 and 0.67 for cold bare ice and 0.68 and 0.8 for cold dry
//! snow", split at 0.7 µm (p. 719), so `ice_albedo = [0.67, 0.30]`, `snow_albedo = [0.80, 0.68]`.
//! They "decrease modestly as the surface approaches the melting temperature" (same page, no
//! number), so the losses per K above stay; the result is never below 0.
//!
//! Ocean 0.06 / 0.06 and bare land 0.15 / 0.30: SPEC.md §9.4.6 starting values **[knobs]**,
//! not from a paper. Snow on land covers f_snow = S / (S + 15 kg m⁻²) **[knob]**.

/// Two-band albedo \[visible, near-IR\].
pub type Bands = [f64; 2];

/// Albedo parameters.
#[derive(Debug, Clone)]
pub struct AlbedoParams {
    /// Fraction of the stellar flux at λ ≤ 0.7 µm.
    pub visible_fraction: f64,
    pub ocean: Bands,
    pub land: Bands,
    pub snow_dry: Bands,
    /// Loss per K above T_melt − 1 K.
    pub snow_melt: Bands,
    pub ice_dry: Bands,
    pub ice_melt: Bands,
    /// S_c of the snow cover fraction S / (S + S_c) on land and on sea ice \[kg m⁻²\].
    pub snow_cover_land: f64,
    pub snow_cover_ice: f64,
    /// Prescribed albedo of sea ice and of snow (on ice and on land), at every temperature, in
    /// place of the CAM6 form (case-fidelity key B6, owner decision on questions 39 and 42,
    /// ruling 6; `[surface] ice_snow_albedo`; off = None). Values come from the case's paper
    /// (THAI: 0.25 bolometric, Fauchez et al. 2020 Table 2).
    pub ice_snow_fixed: Option<Bands>,
}

impl Default for AlbedoParams {
    fn default() -> Self {
        AlbedoParams {
            visible_fraction: visible_fraction(5772.0),
            ocean: [0.06, 0.06],
            land: [0.15, 0.30],
            snow_dry: [0.96, 0.68],
            snow_melt: [0.10, 0.15],
            ice_dry: [0.73, 0.33],
            ice_melt: [0.075, 0.075],
            snow_cover_land: 8.8,
            snow_cover_ice: 0.02 * 330.0,
            ice_snow_fixed: None,
        }
    }
}

impl AlbedoParams {
    /// Broadband value of a two-band albedo.
    pub fn broadband(&self, a: Bands) -> f64 {
        self.visible_fraction * a[0] + (1.0 - self.visible_fraction) * a[1]
    }
    fn melt(dry: Bands, loss: Bands, ts: f64, t_melt: f64) -> Bands {
        let d = (ts - (t_melt - 1.0)).clamp(0.0, 1.0);
        [
            (dry[0] - loss[0] * d).max(0.0),
            (dry[1] - loss[1] * d).max(0.0),
        ]
    }
    pub fn snow(&self, ts: f64, t_melt: f64) -> Bands {
        match self.ice_snow_fixed {
            Some(a) => a,
            None => Self::melt(self.snow_dry, self.snow_melt, ts, t_melt),
        }
    }
    pub fn ice(&self, ts: f64, t_melt: f64) -> Bands {
        match self.ice_snow_fixed {
            Some(a) => a,
            None => Self::melt(self.ice_dry, self.ice_melt, ts, t_melt),
        }
    }
}

/// Blend of a bare surface and snow with cover fraction `f`.
pub fn blend(bare: Bands, snow: Bands, f: f64) -> Bands {
    [
        bare[0] * (1.0 - f) + snow[0] * f,
        bare[1] * (1.0 - f) + snow[1] * f,
    ]
}

/// Fraction of the star's flux below λ = 0.7 µm: [`visible_fraction`] for a blackbody (bitwise
/// as before), the table's own share for a tabulated spectrum (`[star] spectrum`).
pub fn visible_fraction_of(spectrum: &crate::physics::radiation::spectrum::Spectrum) -> f64 {
    use crate::physics::radiation::spectrum::Spectrum;
    match spectrum {
        Spectrum::Blackbody(t) => visible_fraction(*t),
        Spectrum::Table(_) => spectrum.fraction_below(0.7e-6),
    }
}

/// Fraction of a blackbody spectrum at temperature `t` \[K\] below λ = 0.7 µm, from the
/// series F(x) = 15/π⁴ Σₙ e^{−nx}/n (x³ + 3x²/n + 6x/n² + 6/n³), x = hc/(λkT).
pub fn visible_fraction(t: f64) -> f64 {
    let c2 = 1.438_776_877e-2; // hc/k [m K] (CODATA 2018)
    let x = c2 / (0.7e-6 * t);
    let mut s = 0.0;
    for n in 1..200 {
        let n = n as f64;
        let term = (-n * x).exp() / n
            * (x.powi(3) + 3.0 * x * x / n + 6.0 * x / (n * n) + 6.0 / n.powi(3));
        s += term;
        if term < 1e-15 {
            break;
        }
    }
    15.0 / std::f64::consts::PI.powi(4) * s
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn visible_fractions() {
        // the Sun: about half the flux below 0.7 µm; an M dwarf (3000 K) much less
        let sun = visible_fraction(5772.0);
        assert!((0.44..0.52).contains(&sun), "{sun}");
        assert!(visible_fraction(3000.0) < 0.2);
        // whole spectrum: x → 0 gives 1
        assert!((visible_fraction(1e7) - 1.0).abs() < 1e-3);
    }

    #[test]
    fn snow_and_ice_melt_darken() {
        let a = AlbedoParams::default();
        assert_eq!(a.snow(250.0, 273.15), [0.96, 0.68]);
        let m = a.snow(273.15, 273.15);
        assert!((m[0] - 0.86).abs() < 1e-12 && (m[1] - 0.53).abs() < 1e-12);
        let i = a.ice(273.15, 273.15);
        assert!((i[0] - 0.655).abs() < 1e-12 && (i[1] - 0.255).abs() < 1e-12);
    }

    /// A cold albedo below the loss of melting ends at 0, not below.
    #[test]
    fn dark_ice_stays_at_or_above_zero() {
        let a = AlbedoParams {
            ice_dry: [0.05, 0.5],
            ..AlbedoParams::default()
        };
        assert_eq!(a.ice(250.0, 273.15), [0.05, 0.5]);
        assert_eq!(a.ice(273.15, 273.15)[0], 0.0);
    }

    /// Case-fidelity key B6 (owner decision on questions 39 and 42, ruling 6), rule written
    /// before the code: with `ice_snow_albedo` set, bare sea ice and snow (on ice and on land)
    /// have exactly that two-band albedo at every surface temperature, so any blend of them is
    /// that value to 1 ulp; with it off (None), `ice` and `snow` equal **bitwise** the
    /// CAM6 two-band form of the code before the key.
    #[test]
    fn prescribed_ice_and_snow_albedo_and_off_state() {
        let before = |dry: Bands, loss: Bands, ts: f64| {
            let d = (ts - (273.15 - 1.0)).clamp(0.0, 1.0);
            [dry[0] - loss[0] * d, dry[1] - loss[1] * d]
        };
        let off = AlbedoParams::default();
        assert_eq!(off.ice_snow_fixed, None);
        let on = AlbedoParams {
            ice_snow_fixed: Some([0.25, 0.25]),
            ..AlbedoParams::default()
        };
        for ts in [230.0, 271.0, 272.6, 273.15, 290.0] {
            let (i, s) = (off.ice(ts, 273.15), off.snow(ts, 273.15));
            let (i0, s0) = (
                before([0.73, 0.33], [0.075, 0.075], ts),
                before([0.96, 0.68], [0.10, 0.15], ts),
            );
            assert_eq!(i.map(f64::to_bits), i0.map(f64::to_bits));
            assert_eq!(s.map(f64::to_bits), s0.map(f64::to_bits));
            assert_eq!(on.ice(ts, 273.15), [0.25, 0.25]);
            assert_eq!(on.snow(ts, 273.15), [0.25, 0.25]);
            for f in [0.0, 0.3, 1.0] {
                let b = blend(on.ice(ts, 273.15), on.snow(ts, 273.15), f);
                assert!((b[0] - 0.25).abs() <= f64::EPSILON && (b[1] - 0.25).abs() <= f64::EPSILON);
            }
        }
    }
}
