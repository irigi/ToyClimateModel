//! Earth's sea-floor area–age distribution, for the start of a generated world (owner's ruling 3 of
//! question 109, 2026-12-18).
//!
//! **Source:** the age grid of Müller, Sdrolias, Gaina & Roest (2008), Geochem. Geophys. Geosyst.
//! 9, Q04006, doi:10.1029/2007GC001743 (version 3, 6-arc-minute grid `age.3.6.xyz`, EarthByte):
//! area share of each 10-Myr bin, nodes weighted by cos(latitude), computed by
//! `tools/p10_ocean_ages.py` (area-weighted mean age 64.32 Myr, oldest 280 Myr; the ages above
//! 180 Myr, 0.22 % of the area, are the eastern Mediterranean's).

/// Width of a bin \[Myr\].
pub const BIN_MYR: f64 = 10.0;

/// Area share of the bins 0–10, 10–20, … 270–280 Myr (Müller et al. 2008, see the module).
pub const EARTH_OCEAN_AGE_SHARE: [f64; 28] = [
    0.097643, 0.101135, 0.104022, 0.081481, 0.073942, 0.071911, 0.063194, 0.059104, 0.054116,
    0.047726, 0.050918, 0.043027, 0.047711, 0.032491, 0.024918, 0.025327, 0.012413, 0.006738,
    0.000006, 0.000002, 0.000001, 0.000000, 0.000004, 0.000140, 0.000662, 0.000405, 0.000809,
    0.000155,
];

/// The oldest age of the distribution \[Myr\].
pub fn oldest() -> f64 {
    BIN_MYR * EARTH_OCEAN_AGE_SHARE.len() as f64
}

/// The age below which the share `q` (0–1) of Earth's sea floor lies: the inverse of the
/// cumulative distribution, linear within a bin.
pub fn age_at_share(q: f64) -> f64 {
    let total: f64 = EARTH_OCEAN_AGE_SHARE.iter().sum();
    let mut want = q.clamp(0.0, 1.0) * total;
    for (i, &s) in EARTH_OCEAN_AGE_SHARE.iter().enumerate() {
        if want <= s && s > 0.0 {
            return BIN_MYR * (i as f64 + want / s);
        }
        want -= s;
    }
    oldest()
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The inverse reproduces the table: the share below each bin edge, and the mean age.
    #[test]
    fn inverse_gives_the_table() {
        let total: f64 = EARTH_OCEAN_AGE_SHARE.iter().sum();
        assert!((total - 1.0).abs() < 1e-5, "{total}");
        let mut below = 0.0;
        for (i, &s) in EARTH_OCEAN_AGE_SHARE.iter().enumerate() {
            below += s;
            if s > 0.0 {
                // at the bin's upper edge, or (by rounding) at the start of the next bin with
                // area, with only empty bins between
                let (a, edge) = (age_at_share(below / total), BIN_MYR * (i + 1) as f64);
                let next = (a / BIN_MYR).floor() as usize;
                assert!(
                    (a - edge).abs() < 1e-9
                        || ((a - BIN_MYR * next as f64).abs() < 1e-6
                            && EARTH_OCEAN_AGE_SHARE[i + 1..next].iter().all(|&x| x == 0.0)),
                    "bin {i}: {a}"
                );
            }
        }
        let n = 100_000;
        let mean = (0..n)
            .map(|k| age_at_share((k as f64 + 0.5) / n as f64))
            .sum::<f64>()
            / n as f64;
        // the bins' midpoints give the grid's mean (64.32 Myr) to within the binning
        assert!((mean - 64.32).abs() < 0.3, "{mean}");
        assert_eq!(age_at_share(0.0), 0.0);
        assert!((age_at_share(1.0) - oldest()).abs() < 1e-6);
    }
}
