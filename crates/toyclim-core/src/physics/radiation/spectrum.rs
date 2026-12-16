//! The star's spectrum as the shortwave sees it (owner decision on questions 48–52, ruling 3).
//!
//! A star is a blackbody at its T_eff unless `[star] spectrum` names a tabulated spectrum
//! (any star, not only the Sun). The spectrum sets every shortwave weight that depends on the
//! star: the two-term visible fraction and the `star_bands` band shares (gas terms), the
//! near-IR cloud-band shares (combined and separate), and the visible fraction of the surface
//! albedo's broadband mean. It is an input, not a fit: only its shape is used, normalised to
//! its own integral; the instellation still comes from the star's luminosity and the orbit.
//!
//! [`Spectrum::Blackbody`] calls [`super::planck`] exactly as before, so a run without a table
//! is bitwise the earlier model.
//!
//! A table is a list of bins (lower and upper wavelength edge, mean spectral irradiance), sorted,
//! not overlapping; gaps between bins carry no flux. The flux is taken uniform within a bin, so
//! the fraction of an interval is exact at bin edges and linear inside a bin.

use std::sync::Arc;

use super::planck;

/// A tabulated spectrum, normalised: `cum[i]` is the fraction of the total below `lo[i]`.
#[derive(Debug, Clone, PartialEq)]
pub struct SpectrumTable {
    /// Lower and upper bin edges \[m\].
    lo: Vec<f64>,
    hi: Vec<f64>,
    /// Fraction of the total flux below `lo[i]`, and in bin i.
    cum: Vec<f64>,
    frac: Vec<f64>,
    /// Where the table came from (echoed in messages).
    pub source: String,
}

impl SpectrumTable {
    /// A table from bins `(lower edge, upper edge, mean spectral irradiance)`, edges in metres,
    /// irradiance in any unit per metre (only the shape is used). Refused: no bins, an edge
    /// that is not finite or not > 0, lower ≥ upper, bins out of order or overlapping, a
    /// negative or non-finite irradiance, a total of zero.
    pub fn new(bins: &[(f64, f64, f64)], source: &str) -> Result<Self, String> {
        let err = |m: String| Err(format!("spectrum {source}: {m}"));
        if bins.is_empty() {
            return err("no bins".into());
        }
        let mut prev_hi = 0.0;
        for (i, &(l, h, e)) in bins.iter().enumerate() {
            if !(l.is_finite() && h.is_finite() && l > 0.0) {
                return err(format!("bin {i}: edges must be finite and > 0"));
            }
            if l >= h {
                return err(format!("bin {i}: lower edge {l} ≥ upper edge {h}"));
            }
            if l < prev_hi {
                return err(format!(
                    "bin {i}: out of order or overlapping the bin before"
                ));
            }
            if !(e.is_finite() && e >= 0.0) {
                return err(format!("bin {i}: irradiance must be finite and ≥ 0"));
            }
            prev_hi = h;
        }
        let energy: Vec<f64> = bins.iter().map(|&(l, h, e)| e * (h - l)).collect();
        let total: f64 = energy.iter().sum();
        if total <= 0.0 {
            return err("the total flux is zero".into());
        }
        let frac: Vec<f64> = energy.iter().map(|x| x / total).collect();
        let mut cum = Vec::with_capacity(bins.len());
        let mut c = 0.0;
        for f in &frac {
            cum.push(c);
            c += f;
        }
        Ok(SpectrumTable {
            lo: bins.iter().map(|b| b.0).collect(),
            hi: bins.iter().map(|b| b.1).collect(),
            cum,
            frac,
            source: source.to_string(),
        })
    }

    /// Fraction of the flux at wavelengths below `lambda` \[m\] (0 below the first bin, 1 above
    /// the last).
    pub fn fraction_below(&self, lambda: f64) -> f64 {
        // last bin with lo ≤ lambda
        let n = self.lo.partition_point(|&l| l <= lambda);
        if n == 0 {
            return 0.0;
        }
        let i = n - 1;
        let f = if lambda >= self.hi[i] {
            self.cum[i] + self.frac[i]
        } else {
            self.cum[i] + self.frac[i] * (lambda - self.lo[i]) / (self.hi[i] - self.lo[i])
        };
        f.clamp(0.0, 1.0)
    }
}

/// The model's shortwave range \[m\]: the RRTMG band edges 50 000 and 820 cm⁻¹, which hold
/// every other shortwave edge (the two-term visible edge, the Slingo cloud bands).
pub const SHORTWAVE_RANGE: (f64, f64) = (1e-2 / 50000.0, 1e-2 / 820.0);

impl SpectrumTable {
    /// A table used as a star's spectrum must reach the whole [`SHORTWAVE_RANGE`] and carry
    /// flux in it; otherwise the band shares would be renormalised over what it covers, or be
    /// 0/0 (code review of ruling 3).
    pub fn check_shortwave(&self) -> Result<(), String> {
        let (a, b) = SHORTWAVE_RANGE;
        let (first, last) = (self.lo[0], self.hi[self.hi.len() - 1]);
        if first > a * (1.0 + 1e-9) || last < b * (1.0 - 1e-9) {
            return Err(format!(
                "spectrum {}: covers {:.4}–{:.4} µm; the shortwave needs {:.4}–{:.4} µm",
                self.source,
                first * 1e6,
                last * 1e6,
                a * 1e6,
                b * 1e6
            ));
        }
        if self.fraction_below(b) - self.fraction_below(a) <= 0.0 {
            return Err(format!(
                "spectrum {}: no flux in the shortwave range {:.4}–{:.4} µm",
                self.source,
                a * 1e6,
                b * 1e6
            ));
        }
        Ok(())
    }
}

/// The spectrum of a star.
#[derive(Debug, Clone, PartialEq)]
pub enum Spectrum {
    /// A blackbody at this temperature \[K\] (the default).
    Blackbody(f64),
    /// A tabulated spectrum (`[star] spectrum`).
    Table(Arc<SpectrumTable>),
}

impl Spectrum {
    /// Fraction of the star's flux below wavelength `lambda` \[m\].
    pub fn fraction_below(&self, lambda: f64) -> f64 {
        match self {
            Spectrum::Blackbody(t) => planck::fraction_below(lambda, *t),
            Spectrum::Table(s) => s.fraction_below(lambda),
        }
    }

    /// Fraction of the star's flux between wavelengths `l1` < `l2` \[m\] (`l2` may be ∞).
    pub fn fraction_between(&self, l1: f64, l2: f64) -> f64 {
        match self {
            Spectrum::Blackbody(t) => planck::fraction_between(l1, l2, *t),
            Spectrum::Table(s) => (s.fraction_below(l2) - s.fraction_below(l1)).max(0.0),
        }
    }
}
