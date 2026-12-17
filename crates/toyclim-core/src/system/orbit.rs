//! Orbit and insolation geometry (SPEC.md §5.5, M8).
//!
//! Time t = 0 is the northern vernal equinox (solar longitude L_s = 0) unless
//! `start_solar_longitude` says otherwise. The substellar point moves west at the
//! synodic rate; for a synchronous planet on a circular orbit without obliquity it is fixed.
//!
//! ## The substellar longitude (physics review 2026-12, finding 3)
//!
//! Take an inertial frame with x toward the vernal equinox, z along the spin axis. Seen from
//! the planet the star lies at ecliptic longitude L_s, i.e. along the unit vector
//! (cos L_s, sin L_s, 0) in ecliptic coordinates, which is
//! (cos L_s, cos ε sin L_s, sin ε sin L_s) in the equatorial frame (rotation by the obliquity ε
//! about x). Its declination is δ = asin(sin ε sin L_s) and its right ascension
//! α = atan2(cos ε sin L_s, cos L_s). The planet's prime meridian has the inertial angle
//! θ(t) = θ₀ + Ω t (Ω sidereal, east positive), so the star's planet-fixed longitude is
//! λ_ss(t) = α(t) − θ(t). With λ_ss(0) = λ₀:
//!
//! λ_ss(t) = λ₀ − Ω t + [α(t) − α(0)] = λ₀ − Ω t + [L_s(t) − L_s(0)] + [A(t) − A(0)],
//!
//! with A = α − L_s ∈ (−π, π], the reduction to the equator (A ≡ 0 for ε = 0, ±2.5° on
//! Earth, two cycles per orbit). The code before 2026-12-17 left out A. For a synchronous
//! circular orbit Ω t = L_s(t) − L_s(0) (both advance at the mean motion), so
//! λ_ss = λ₀ + A(t) − A(0): together with δ(t) the substellar point traces a figure of eight,
//! crossing itself on the equator at L_s = 0 and π. For ε = 0, A is set to exactly 0, so the
//! result is bitwise the old one.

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
    /// Synchronous on a circular orbit: the substellar longitude is `substellar_lon` plus the
    /// reduction to the equator (fixed without obliquity; module doc).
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

    /// A(L_s) = α − L_s \[rad\], wrapped to (−π, π]: the right ascension of a star at solar
    /// longitude L_s minus L_s (module doc). Exactly 0 without obliquity.
    pub fn equator_reduction(&self, ls: f64) -> f64 {
        if self.obliquity == 0.0 {
            return 0.0;
        }
        let ra = (self.obliquity.cos() * ls.sin()).atan2(ls.cos());
        let d = (ra - ls).rem_euclid(TAU);
        if d > PI {
            d - TAU
        } else {
            d
        }
    }

    /// Sun position at time t \[s\].
    pub fn sun(&self, t: f64) -> SunPosition {
        let (ls, r) = self.kepler(t);
        let declination = (self.obliquity.sin() * ls.sin()).asin();
        // reduction to the equator A(t) − A(0) (module doc); without obliquity it is 0 and
        // the expressions are those of the code before, bitwise
        let tilted = self.obliquity != 0.0;
        let ra = self.equator_reduction(ls) - self.equator_reduction(self.start_solar_longitude);
        let substellar_lon = if self.tidally_locked {
            if tilted {
                (self.substellar_lon + ra).rem_euclid(TAU)
            } else {
                self.substellar_lon
            }
        } else {
            // planet turns east at Ω; the sun's right ascension advances by α(t) − α(0)
            let x =
                self.substellar_lon - self.rotation_rate * t + (ls - self.start_solar_longitude);
            if tilted { x + ra } else { x }.rem_euclid(TAU)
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

    /// Cosine of the stellar zenith angle, used for the slant path of shortwave absorption:
    /// instantaneous if `diurnal` (or tidally locked); otherwise the insolation-weighted daily
    /// mean ([`daily_mean_cos_zenith`], 0 in polar night); 0.5 with the prescribed P2 profile
    /// (`p2_insolation`, which has no sun geometry; key B8a).
    pub fn cos_zenith(&self, sun: &SunPosition, lat: f64, lon: f64) -> f64 {
        if self.diurnal || self.tidally_locked {
            (lat.sin() * sun.declination.sin()
                + lat.cos() * sun.declination.cos() * (lon - sun.substellar_lon).cos())
            .max(0.0)
        } else if self.p2_insolation.is_some() {
            0.5
        } else {
            daily_mean_cos_zenith(lat, sun.declination)
        }
    }
}

/// Insolation-weighted daily mean of the cosine of the zenith angle at latitude `lat` for
/// declination `decl` \[rad\]: μ̄ = ∫ μ² dh / ∫ μ dh over the sunlit hour angles |h| ≤ h₀, with
/// μ = a + b cos h, a = sin φ sin δ, b = cos φ cos δ and cos h₀ = −tan φ tan δ (h₀ = π in
/// polar day). Both integrals in closed form:
///
/// ∫ μ dh = 2 (a h₀ + b sin h₀), ∫ μ² dh = 2 [a² h₀ + 2 a b sin h₀ + b² (h₀ + sin h₀ cos h₀) / 2],
///
/// so μ̄ = [a² h₀ + 2 a b sin h₀ + b² (h₀ + sin h₀ cos h₀)/2] / (a h₀ + b sin h₀). Weighting by
/// μ (the flux on a horizontal surface) makes the daily-mean beam's slant path that of the
/// average photon of the day. Derived here, not transcribed. Equator at equinox: π/4 ≈ 0.785;
/// polar day: a + b²/(2a); polar night (no sunlit hours): 0.
///
/// Against the old fixed 0.5, high latitudes absorb more sunlight in total but their surface
/// cools: the longer slant path absorbs more in the air, so less reaches the ground and less is
/// reflected there (KS15 rot1, T21, days 60–120, 60–90°: air 20.9 → 36.9 W m⁻², surface
/// 78.4 → 68.0, reflected by the surface 42.2 → 36.6, top 99.3 → 104.9; T_s −1.5 K).
pub fn daily_mean_cos_zenith(lat: f64, decl: f64) -> f64 {
    let x = (-lat.tan() * decl.tan()).clamp(-1.0, 1.0);
    let h0 = x.acos();
    let (a, b) = (lat.sin() * decl.sin(), lat.cos() * decl.cos());
    let (sh, ch) = (h0.sin(), h0.cos());
    let flux = a * h0 + b * sh;
    if flux <= 0.0 {
        return 0.0;
    }
    let sq = a * a * h0 + 2.0 * a * b * sh + b * b * (h0 + sh * ch) / 2.0;
    (sq / flux).clamp(0.0, 1.0)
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
                        // the daily-mean cos zenith changed on purpose (physics review
                        // 2026-12, finding 2; `daily_mean_cos_zenith_against_numerical_mean`)
                        if diurnal {
                            assert_eq!(o.cos_zenith(&s, lat, lon).to_bits(), m0.to_bits());
                        }
                    }
                }
            }
        }
    }
    /// Physics review 2026-12, finding 2: with `diurnal = false` the cos zenith is the
    /// insolation-weighted daily mean, checked against a numerical average over the day
    /// (∫ μ² dh / ∫ μ dh by the midpoint rule, 200 000 hour angles) at latitudes from pole to
    /// pole and declinations from −30° to +30°, which includes polar day and polar night; the
    /// orbit's daily-mean insolation is the same integral's ∫ μ dh, so its flux matches too.
    #[test]
    fn daily_mean_cos_zenith_against_numerical_mean() {
        let n = 200_000;
        let mut cases = (0, 0, 0); // polar day, polar night, ordinary
        for decl_deg in [-30.0f64, -23.44, -10.0, 0.0, 5.0, 23.44, 30.0] {
            let decl = decl_deg.to_radians();
            for lat_deg in [
                -90.0f64, -85.0, -70.0, -50.0, -20.0, 0.0, 15.0, 45.0, 66.0, 75.0, 89.0, 90.0,
            ] {
                let lat = lat_deg.to_radians();
                let (mut s1, mut s2) = (0.0, 0.0);
                for i in 0..n {
                    let h = -PI + TAU * (i as f64 + 0.5) / n as f64;
                    let mu = (lat.sin() * decl.sin() + lat.cos() * decl.cos() * h.cos()).max(0.0);
                    s1 += mu;
                    s2 += mu * mu;
                }
                let want = if s1 > 0.0 { s2 / s1 } else { 0.0 };
                let got = daily_mean_cos_zenith(lat, decl);
                assert!(
                    (got - want).abs() < 1e-6,
                    "lat {lat_deg} decl {decl_deg}: {got} vs {want}"
                );
                let x = -lat.tan() * decl.tan();
                if x <= -1.0 {
                    cases.0 += 1;
                    assert!(got > 0.0);
                } else if x >= 1.0 && decl != 0.0 {
                    cases.1 += 1;
                    assert_eq!(got, 0.0);
                } else {
                    cases.2 += 1;
                }
                // the same day through the orbit (flux 1, a sun at this declination)
                let mut o = Orbit::earth_like(7.292e-5);
                o.diurnal = false;
                let sun = SunPosition {
                    solar_longitude: 0.0,
                    declination: decl,
                    flux: 1.0,
                    substellar_lon: 0.0,
                };
                assert_eq!(o.cos_zenith(&sun, lat, 1.0).to_bits(), got.to_bits());
                let mean_flux = s1 / n as f64;
                assert!((o.insolation(&sun, lat, 1.0) - mean_flux).abs() < 1e-6);
            }
        }
        assert!(cases.0 >= 4 && cases.1 >= 4 && cases.2 >= 20, "{cases:?}");
        // equator at equinox: π/4 (the review's 0.79)
        assert!((daily_mean_cos_zenith(0.0, 0.0) - PI / 4.0).abs() < 1e-15);
    }

    /// With a day–night cycle (or locked) nothing changes: cos zenith is the instantaneous
    /// value, bitwise as the code before (covered by `p2_insolation_profile_and_off_state`);
    /// with the P2 profile the daily-mean value stays 0.5 (key B8a).
    #[test]
    fn daily_mean_only_without_diurnal_cycle() {
        let mut o = Orbit::earth_like(7.292e-5);
        o.diurnal = false;
        let s = o.sun(o.year / 4.0);
        assert!(
            (o.cos_zenith(&s, 0.3, 0.0) - daily_mean_cos_zenith(0.3, s.declination)).abs() == 0.0
        );
        assert_ne!(o.cos_zenith(&s, 0.3, 0.0), 0.5);
        o.eccentricity = 0.0;
        o.obliquity = 0.0;
        o.p2_insolation = Some(1.2);
        assert_eq!(o.cos_zenith(&o.sun(0.0), 0.3, 0.0), 0.5);
    }

    /// The substellar longitude as computed before 2026-12-17 (copied from 5f795f7).
    fn substellar_before(o: &Orbit, t: f64) -> f64 {
        let ls = o.sun(t).solar_longitude;
        if o.tidally_locked {
            o.substellar_lon
        } else {
            (o.substellar_lon - o.rotation_rate * t + (ls - o.start_solar_longitude))
                .rem_euclid(TAU)
        }
    }

    /// Direct geometry (module doc, done with rotation matrices): the ecliptic unit vector of
    /// the star at solar longitude L_s, turned by ε about x into the equatorial frame, then by
    /// −θ(t) about z into the planet's frame, θ(t) = θ₀ + Ω t, with θ₀ chosen so that the
    /// longitude at t = 0 is λ₀. Returns (longitude, latitude) of the substellar point.
    fn geometry(o: &Orbit, omega: f64, t: f64) -> (f64, f64) {
        let eq = |ls: f64| {
            let (x, y, z) = (ls.cos(), ls.sin(), 0.0);
            let (ce, se) = (o.obliquity.cos(), o.obliquity.sin());
            (x, ce * y - se * z, se * y + ce * z)
        };
        let (x0, y0, _) = eq(o.start_solar_longitude);
        let theta0 = y0.atan2(x0) - o.substellar_lon;
        let (x, y, z) = eq(o.sun(t).solar_longitude);
        let th = theta0 + omega * t;
        let (xp, yp) = (th.cos() * x + th.sin() * y, -th.sin() * x + th.cos() * y);
        (yp.atan2(xp).rem_euclid(TAU), z.asin())
    }

    fn angle_diff(a: f64, b: f64) -> f64 {
        let d = (a - b).rem_euclid(TAU);
        d.min(TAU - d)
    }

    /// Finding 3: zero obliquity gives the old result bitwise (free, retrograde, resonant,
    /// eccentric, synchronous).
    #[test]
    fn sun_longitude_zero_obliquity_is_the_old_result() {
        for (rate, locked, e) in [
            (7.292e-5, false, 0.0167),
            (-3.0e-6, false, 0.1),
            (1.5 * TAU / (20.0 * 86400.0), false, 0.3),
            (TAU / (20.0 * 86400.0), true, 0.0),
        ] {
            let mut o = Orbit::earth_like(rate);
            o.year = 20.0 * 86400.0;
            o.obliquity = 0.0;
            o.eccentricity = e;
            o.tidally_locked = locked;
            o.start_solar_longitude = 0.7;
            for i in 0..500 {
                let t = i as f64 * 7919.0;
                assert_eq!(
                    o.sun(t).substellar_lon.to_bits(),
                    substellar_before(&o, t).to_bits()
                );
            }
        }
    }

    /// Finding 3: a synchronous oblique planet on a circular orbit. The substellar point
    /// matches direct geometry, and traces the figure of eight: λ − λ₀ = A(t) − A(0) has two
    /// cycles per orbit (equal at L_s and L_s + π, where δ changes sign), crosses λ₀ on the
    /// equator at L_s = 0 and π, and its largest excursion is |atan √cos ε − atan(1/√cos ε)|
    /// (at tan L_s = 1/√cos ε): 2.47°, 9.88°, 19.47° at ε = 23.44°, 45°, 60°, the review's
    /// table (whose 2.5° is for ε = 23.44°, not 23°); checked to 0.001°.
    #[test]
    fn sun_longitude_synchronous_figure_of_eight() {
        for eps in [23.44f64, 45.0, 60.0] {
            let c = eps.to_radians().cos().sqrt();
            let amp = (c.atan() - (1.0 / c).atan()).abs().to_degrees();
            assert!((amp - [2.4666, 9.8793, 19.4712][(eps as usize) / 30]).abs() < 1e-3);
            let year = 10.0 * 86400.0;
            let mut o = Orbit::earth_like(TAU / year);
            o.year = year;
            o.eccentricity = 0.0;
            o.obliquity = eps.to_radians();
            o.tidally_locked = true;
            o.start_solar_longitude = 0.0;
            o.substellar_lon = PI;
            let n = 3600;
            let mut max_dev = 0.0f64;
            for i in 0..n {
                let t = year * i as f64 / n as f64;
                let s = o.sun(t);
                let (lon, lat) = geometry(&o, TAU / year, t);
                assert!(angle_diff(s.substellar_lon, lon) < 1e-9, "ε {eps} t {t}");
                assert!((s.declination - lat).abs() < 1e-12);
                let dev = (s.substellar_lon - PI + PI).rem_euclid(TAU) - PI;
                max_dev = max_dev.max(dev.abs());
                // half an orbit later: the same longitude, the opposite declination
                let s2 = o.sun(t + year / 2.0);
                assert!(angle_diff(s.substellar_lon, s2.substellar_lon) < 1e-9);
                assert!((s.declination + s2.declination).abs() < 1e-9);
            }
            assert!(
                (max_dev.to_degrees() - amp).abs() < 1e-3,
                "ε {eps}: {}",
                max_dev.to_degrees()
            );
            for ls in [0.0, PI] {
                let s = o.sun(year * ls / TAU);
                assert!(angle_diff(s.substellar_lon, PI) < 1e-9 && s.declination.abs() < 1e-9);
            }
            // a quarter orbit after the equinox the longitude is back at λ₀ too, off the equator
            let q = o.sun(year / 4.0);
            assert!(angle_diff(q.substellar_lon, PI) < 1e-9 && q.declination > 0.1);
            let e = o.sun(year / 8.0);
            assert!(angle_diff(e.substellar_lon, PI) > 0.5 * amp.to_radians());
        }
    }

    /// Finding 3: slow rotators, prograde and retrograde, on an eccentric oblique orbit,
    /// against direct geometry; and the shift of Earth's noon stays below 10 minutes.
    #[test]
    fn sun_longitude_slow_rotator_against_geometry() {
        let year = 120.0 * 86400.0;
        for rate in [
            TAU / (50.0 * 86400.0),
            -TAU / (80.0 * 86400.0),
            3.0 * TAU / (2.0 * year),
        ] {
            let mut o = Orbit::earth_like(rate);
            o.year = year;
            o.eccentricity = 0.2;
            o.obliquity = 35f64.to_radians();
            o.perihelion_longitude = 100f64.to_radians();
            o.start_solar_longitude = 40f64.to_radians();
            o.substellar_lon = 1.0;
            for i in 0..2000 {
                let t = i as f64 * year / 700.0;
                let (lon, lat) = geometry(&o, rate, t);
                let s = o.sun(t);
                assert!(
                    angle_diff(s.substellar_lon, lon) < 1e-8,
                    "rate {rate} t {t}"
                );
                assert!((s.declination - lat).abs() < 1e-12);
            }
        }
        let o = Orbit::earth_like(7.292e-5);
        let worst = (0..3600)
            .map(|i| o.equator_reduction(TAU * i as f64 / 3600.0).abs())
            .fold(0.0, f64::max);
        let minutes = worst / TAU * 24.0 * 60.0;
        assert!(minutes > 9.0 && minutes < 10.0, "{minutes}");
    }
}
