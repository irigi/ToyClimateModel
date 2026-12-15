//! Orbit and insolation geometry (SPEC.md §5.5, M8).
//!
//! Time t = 0 is the northern vernal equinox (solar longitude L_s = 0) unless
//! `start_solar_longitude` says otherwise. The substellar point moves west at the
//! synodic rate; for a tidally locked planet it is fixed.

use serde::{Deserialize, Serialize};
use std::f64::consts::{PI, TAU};

/// Orbital and stellar parameters.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Orbit {
    /// Orbital period \[s\].
    pub year: f64,
    pub eccentricity: f64,
    /// Obliquity \[rad\].
    pub obliquity: f64,
    /// Solar longitude of perihelion ϖ \[rad\] (Earth ≈ 283°).
    pub perihelion_longitude: f64,
    /// Solar longitude at t = 0 \[rad\].
    pub start_solar_longitude: f64,
    /// Stellar flux at the semi-major axis \[W m⁻²\].
    pub instellation: f64,
    /// Tidally locked: substellar longitude fixed at `substellar_lon`.
    pub tidally_locked: bool,
    /// Substellar longitude at t = 0 (or always, if tidally locked) \[rad\].
    pub substellar_lon: f64,
    /// Resolve the diurnal cycle (instantaneous zenith angle); false = daily means.
    pub diurnal: bool,
    /// Sidereal rotation rate Ω \[s⁻¹\] (copied from the planet).
    pub rotation_rate: f64,
    /// Prescribed annual-mean insolation profile (case-fidelity key B8a, owner decision on
    /// questions 39 and 42, ruling 6; `[orbit] p2_insolation`, off = None): Δs of Kaspi &
    /// Showman (2015, ApJ 804, 60) eq. (10), whose top-of-atmosphere value is
    /// (S/4) \[1 + (Δs/4)(1 − 3 sin²φ)\] (KS15: S0 = 1360 W m⁻², Δs = 1.2; the factor
    /// exp(−τs σ²) of eq. (10) is the gray scheme's absorption, not part of this key). The same
    /// at every longitude and time; only for a perpetual-equinox orbit (no diurnal cycle,
    /// obliquity and eccentricity 0, not locked: [`Orbit::check`]). The slant path keeps the
    /// daily-mean cos zenith 0.5 (vertical absorption, B8c, is not approved).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub p2_insolation: Option<f64>,
}

/// Sun position at one time.
#[derive(Debug, Clone, Copy)]
pub struct SunPosition {
    /// Solar longitude L_s \[rad\].
    pub solar_longitude: f64,
    /// Declination δ \[rad\].
    pub declination: f64,
    /// Flux at the planet \[W m⁻²\] (instellation × (a/r)²).
    pub flux: f64,
    /// Substellar longitude \[rad\].
    pub substellar_lon: f64,
}

impl Orbit {
    /// Earth-like default orbit for a planet rotating at `rotation_rate`.
    pub fn earth_like(rotation_rate: f64) -> Self {
        Orbit {
            year: 365.25 * 86400.0,
            eccentricity: 0.0167,
            obliquity: 23.44f64.to_radians(),
            perihelion_longitude: 282.9f64.to_radians(),
            start_solar_longitude: 0.0,
            instellation: 1361.0,
            tidally_locked: false,
            substellar_lon: PI,
            diurnal: true,
            rotation_rate,
            p2_insolation: None,
        }
    }

    /// Consistency of the options: the P2 profile needs a perpetual equinox and
    /// 0 ≤ Δs ≤ 2 (no negative flux at the poles).
    pub fn check(&self) -> Result<(), String> {
        if let Some(d) = self.p2_insolation {
            if self.diurnal
                || self.tidally_locked
                || self.obliquity != 0.0
                || self.eccentricity != 0.0
            {
                return Err(
                    "[orbit] p2_insolation needs diurnal = false, obliquity 0, eccentricity 0 \
                            and a free spin (a perpetual-equinox annual mean)"
                        .into(),
                );
            }
            if !(0.0..=2.0).contains(&d) {
                return Err(format!(
                    "[orbit] p2_insolation = {d}: Δs must lie in [0, 2]"
                ));
            }
        }
        Ok(())
    }

    fn anomalies_from_solar_longitude(&self, ls: f64) -> f64 {
        // true anomaly ν = L_s − ϖ → mean anomaly
        let e = self.eccentricity;
        let nu = ls - self.perihelion_longitude;
        let ecc = 2.0 * (((1.0 - e) / (1.0 + e)).sqrt() * (nu / 2.0).tan()).atan();
        ecc - e * ecc.sin()
    }

    /// Solar longitude and r/a at time t.
    fn kepler(&self, t: f64) -> (f64, f64) {
        let e = self.eccentricity;
        let m0 = self.anomalies_from_solar_longitude(self.start_solar_longitude);
        let m = m0 + TAU * t / self.year;
        let mut ecc = m;
        for _ in 0..30 {
            let d = (ecc - e * ecc.sin() - m) / (1.0 - e * ecc.cos());
            ecc -= d;
            if d.abs() < 1e-14 {
                break;
            }
        }
        let nu = 2.0
            * ((1.0 + e).sqrt() * (ecc / 2.0).sin()).atan2((1.0 - e).sqrt() * (ecc / 2.0).cos());
        (
            (nu + self.perihelion_longitude).rem_euclid(TAU),
            1.0 - e * ecc.cos(),
        )
    }

    /// Sun position at time t \[s\].
    pub fn sun(&self, t: f64) -> SunPosition {
        let (ls, r) = self.kepler(t);
        let declination = (self.obliquity.sin() * ls.sin()).asin();
        let substellar_lon = if self.tidally_locked {
            self.substellar_lon
        } else {
            // planet turns east at Ω; the sun advances along its orbit by L_s(t) − L_s(0)
            (self.substellar_lon - self.rotation_rate * t + (ls - self.start_solar_longitude))
                .rem_euclid(TAU)
        };
        SunPosition {
            solar_longitude: ls,
            declination,
            flux: self.instellation / (r * r),
            substellar_lon,
        }
    }

    /// Length of the solar day \[s\] (infinite for a tidally locked planet).
    pub fn solar_day(&self) -> f64 {
        let n = TAU / self.year;
        let syn = self.rotation_rate - n;
        if self.tidally_locked || syn == 0.0 {
            f64::INFINITY
        } else {
            TAU / syn.abs()
        }
    }

    /// Top-of-atmosphere insolation \[W m⁻²\] at (lat, lon): instantaneous if `diurnal`
    /// (or tidally locked), otherwise the daily mean; the P2 profile when `p2_insolation` is set.
    pub fn insolation(&self, sun: &SunPosition, lat: f64, lon: f64) -> f64 {
        if let Some(d) = self.p2_insolation {
            let s2 = lat.sin() * lat.sin();
            return sun.flux / 4.0 * (1.0 + d / 4.0 * (1.0 - 3.0 * s2));
        }
        let (sd, cd) = (sun.declination.sin(), sun.declination.cos());
        if self.diurnal || self.tidally_locked {
            let mu = lat.sin() * sd + lat.cos() * cd * (lon - sun.substellar_lon).cos();
            sun.flux * mu.max(0.0)
        } else {
            let x = (-lat.tan() * sun.declination.tan()).clamp(-1.0, 1.0);
            let h0 = x.acos();
            sun.flux / PI * (h0 * lat.sin() * sd + lat.cos() * cd * h0.sin())
        }
    }

    /// Cosine of the stellar zenith angle (instantaneous; for daily means the
    /// insolation-weighted value) — used for the slant path of shortwave absorption.
    pub fn cos_zenith(&self, sun: &SunPosition, lat: f64, lon: f64) -> f64 {
        if self.diurnal || self.tidally_locked {
            (lat.sin() * sun.declination.sin()
                + lat.cos() * sun.declination.cos() * (lon - sun.substellar_lon).cos())
            .max(0.0)
        } else {
            0.5
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn circular_orbit_declination_and_flux() {
        let mut o = Orbit::earth_like(7.292e-5);
        o.eccentricity = 0.0;
        // quarter year after the equinox: northern solstice
        let s = o.sun(o.year / 4.0);
        assert!((s.declination - o.obliquity).abs() < 1e-9);
        assert!((s.flux - 1361.0).abs() < 1e-9);
        assert!(o.sun(0.0).declination.abs() < 1e-12);
    }

    #[test]
    fn kepler_perihelion_flux() {
        let o = Orbit::earth_like(7.292e-5);
        // flux varies by (1±e)^-2 over the year
        let fl: Vec<f64> = (0..365).map(|d| o.sun(d as f64 * 86400.0).flux).collect();
        let (mx, mn) = (
            fl.iter().cloned().fold(0.0, f64::max),
            fl.iter().cloned().fold(1e9, f64::min),
        );
        assert!((mx / 1361.0 - 1.0 / (1.0 - 0.0167f64).powi(2)).abs() < 1e-3);
        assert!((mn / 1361.0 - 1.0 / (1.0 + 0.0167f64).powi(2)).abs() < 1e-3);
    }

    #[test]
    fn daily_mean_matches_average_of_diurnal() {
        let mut o = Orbit::earth_like(7.292e-5);
        o.eccentricity = 0.0;
        let s = o.sun(o.year / 4.0);
        for lat in [-1.2f64, -0.3, 0.0, 0.5, 1.3] {
            let n = 2000;
            let mean: f64 = (0..n)
                .map(|i| o.insolation(&s, lat, TAU * i as f64 / n as f64))
                .sum::<f64>()
                / n as f64;
            let mut od = o.clone();
            od.diurnal = false;
            let dm = od.insolation(&s, lat, 0.0);
            assert!((mean - dm).abs() < 0.5, "lat {lat}: {mean} vs {dm}");
        }
    }

    /// The insolation and cos zenith as they were before the P2 key (copied from the code of
    /// fda7d84), for the bitwise check of the key's off state.
    fn insolation_before(o: &Orbit, sun: &SunPosition, lat: f64, lon: f64) -> (f64, f64) {
        let (sd, cd) = (sun.declination.sin(), sun.declination.cos());
        if o.diurnal || o.tidally_locked {
            let mu = lat.sin() * sd + lat.cos() * cd * (lon - sun.substellar_lon).cos();
            (sun.flux * mu.max(0.0), mu.max(0.0))
        } else {
            let x = (-lat.tan() * sun.declination.tan()).clamp(-1.0, 1.0);
            let h0 = x.acos();
            (
                sun.flux / PI * (h0 * lat.sin() * sd + lat.cos() * cd * h0.sin()),
                0.5,
            )
        }
    }

    /// Case-fidelity key B8a (owner decision on questions 39 and 42, ruling 6), rule written
    /// before the code: with `p2_insolation` = Δs the top-of-atmosphere flux is Kaspi & Showman
    /// (2015) eq. (10) at σ = 0, (S0/4)[1 + (Δs/4)(1 − 3 sin²φ)], the same at every longitude
    /// and time; its area mean is S0/4 to 1e-12; equator (S0/4)(1 + Δs/4), pole
    /// (S0/4)(1 − Δs/2) to 1e-12; the slant path keeps the daily-mean cos zenith 0.5. With the
    /// key off (None), insolation and cos zenith equal the code before the key **bitwise** for
    /// diurnal, daily-mean and tidally locked orbits.
    #[test]
    fn p2_insolation_profile_and_off_state() {
        let mut o = Orbit::earth_like(7.292e-5);
        o.eccentricity = 0.0;
        o.obliquity = 0.0;
        o.diurnal = false;
        o.instellation = 1360.0;
        o.p2_insolation = Some(1.2);
        let q = 1360.0 / 4.0;
        // area mean by Gauss–Legendre in μ = sin φ (exact for this polynomial)
        let g = crate::spectral::gauss::gauss_legendre(32);
        let mut mean = 0.0;
        for (&mu, &w) in g.0.iter().zip(&g.1) {
            let s = o.sun(123.4 * 86400.0);
            mean += w * o.insolation(&s, mu.asin(), 1.0) / 2.0;
        }
        assert!((mean / q - 1.0).abs() < 1e-12, "{mean}");
        for t in [0.0, 1e6, 3e7] {
            let s = o.sun(t);
            for lon in [0.0, 2.0, 5.0] {
                let eq = o.insolation(&s, 0.0, lon);
                let pole = o.insolation(&s, std::f64::consts::FRAC_PI_2, lon);
                assert!((eq / (q * 1.3) - 1.0).abs() < 1e-12, "{eq}");
                assert!((pole / (q * 0.4) - 1.0).abs() < 1e-12, "{pole}");
                assert_eq!(o.cos_zenith(&s, 0.7, lon), 0.5);
            }
        }
        // off: bitwise the code before the key
        for (diurnal, locked) in [(true, false), (false, false), (true, true)] {
            let mut o = Orbit::earth_like(7.292e-5);
            o.diurnal = diurnal;
            o.tidally_locked = locked;
            assert_eq!(o.p2_insolation, None);
            for t in [0.0, 4.4e6, 1.7e7] {
                let s = o.sun(t);
                for lat in [-1.3f64, -0.4, 0.0, 0.2, 1.1] {
                    for lon in [0.0, 1.0, 3.5] {
                        let (i0, m0) = insolation_before(&o, &s, lat, lon);
                        assert_eq!(o.insolation(&s, lat, lon).to_bits(), i0.to_bits());
                        assert_eq!(o.cos_zenith(&s, lat, lon).to_bits(), m0.to_bits());
                    }
                }
            }
        }
    }
}
