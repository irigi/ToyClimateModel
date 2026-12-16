//! Tabulated stellar spectra for `[star] spectrum` (owner decision on questions 48–52, ruling 3).
//!
//! Text file: `#` starts a comment; each other non-empty line holds three numbers, the lower
//! and upper edge of a bin \[µm\] and the mean spectral irradiance in it (any unit per µm; only
//! the shape is used). Bins sorted by wavelength, not overlapping. Example:
//! `cases/data/spectra/sun_tsis1_hsrs.txt` (`tools/solar_spectrum.py`).

use std::path::Path;
use std::sync::Arc;

use crate::physics::radiation::spectrum::{Spectrum, SpectrumTable};

/// Parse the text of a spectrum file; `source` names it in messages.
pub fn parse(text: &str, source: &str) -> Result<SpectrumTable, String> {
    let mut bins = Vec::new();
    for (n, line) in text.lines().enumerate() {
        let line = line.split('#').next().unwrap_or("").trim();
        if line.is_empty() {
            continue;
        }
        let v: Vec<f64> = line
            .split_whitespace()
            .map(|x| x.parse::<f64>())
            .collect::<Result<_, _>>()
            .map_err(|e| format!("spectrum {source}, line {}: {e}", n + 1))?;
        if v.len() != 3 {
            return Err(format!(
                "spectrum {source}, line {}: expected 3 numbers (lower edge µm, upper edge µm, \
                 irradiance), got {}",
                n + 1,
                v.len()
            ));
        }
        bins.push((v[0] * 1e-6, v[1] * 1e-6, v[2]));
    }
    SpectrumTable::new(&bins, source)
}

/// Read a spectrum file; refused if it does not cover the model's shortwave range
/// ([`SpectrumTable::check_shortwave`]).
pub fn read(path: &Path) -> Result<Spectrum, String> {
    let text =
        std::fs::read_to_string(path).map_err(|e| format!("spectrum {}: {e}", path.display()))?;
    let table = parse(&text, &path.display().to_string())?;
    table.check_shortwave()?;
    Ok(Spectrum::Table(Arc::new(table)))
}
