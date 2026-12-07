//! Time selections of the explorer and seasons as quarters of the orbit.

use crate::system::orbit::Orbit;

/// What period a map shows.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum TimeSel {
    /// The multi-year mean.
    Year,
    /// One of four seasons (see [`seasons`]), the mean of its calendar months.
    Season(usize),
    /// One calendar month of the climatology.
    Month(usize),
    /// One saved snapshot (by its step), optionally as the anomaly against the
    /// climatology of its calendar month.
    Snapshot { step: u64, anomaly: bool },
}

/// Season boundaries in solar longitude \[degrees\]: season k covers
/// [250° + 90° k, 340° + 90° k). On Earth this gives the meteorological seasons
/// Dec–Feb, Mar–May, Jun–Aug, Sep–Nov (mid-month solar longitudes 263°, 295°, 326° for
/// Dec, Jan, Feb), i.e. quarters of the orbit centred about 25° after each solstice and
/// equinox. Season 0 is northern winter.
pub const SEASON_START_LS: f64 = 250.0;

/// Calendar months of each season: month m belongs to the season that contains the
/// solar longitude at its middle. On a strongly eccentric orbit a season may get fewer
/// or more than three months; a season without any month takes the month whose
/// mid-point is nearest to the season's centre.
pub fn seasons(orbit: &Orbit, nmonths: usize) -> [Vec<usize>; 4] {
    let ls: Vec<f64> = (0..nmonths)
        .map(|m| {
            let t = (m as f64 + 0.5) * orbit.year / nmonths as f64;
            orbit.sun(t).solar_longitude.to_degrees()
        })
        .collect();
    let mut out: [Vec<usize>; 4] = Default::default();
    for (m, &l) in ls.iter().enumerate() {
        let k = (((l - SEASON_START_LS).rem_euclid(360.0)) / 90.0) as usize;
        out[k.min(3)].push(m);
    }
    for (k, months) in out.iter_mut().enumerate() {
        if months.is_empty() {
            let centre = SEASON_START_LS + 45.0 + 90.0 * k as f64;
            let dist = |l: f64| {
                let d = (l - centre).rem_euclid(360.0);
                d.min(360.0 - d)
            };
            let best = (0..nmonths)
                .min_by(|&a, &b| dist(ls[a]).total_cmp(&dist(ls[b])))
                .unwrap_or(0);
            months.push(best);
        }
        // keep the calendar order across the year boundary (Dec, Jan, Feb)
        if months.len() > 1 && months.contains(&0) && months.contains(&(nmonths - 1)) {
            let split = months.iter().position(|&m| m > months[0] + 1).unwrap_or(0);
            months.rotate_left(split);
        }
    }
    out
}

/// Label of a season from its months, e.g. "Dec–Feb".
pub fn season_label(months: &[usize], names: &[String]) -> String {
    match months {
        [] => String::new(),
        [m] => names[*m].clone(),
        _ => format!("{}–{}", names[months[0]], names[*months.last().unwrap()]),
    }
}

/// Mid-period time \[s since t = 0\] of a selection, for the sun position.
pub fn mid_time(sel: TimeSel, orbit: &Orbit, nmonths: usize, dt: f64) -> Option<f64> {
    let month_len = orbit.year / nmonths as f64;
    match sel {
        TimeSel::Year => None,
        TimeSel::Month(m) => Some((m as f64 + 0.5) * month_len),
        TimeSel::Season(k) => {
            let s = seasons(orbit, nmonths);
            let ms = &s[k.min(3)];
            // middle month of the season (calendar order)
            Some((ms[ms.len() / 2] as f64 + 0.5) * month_len)
        }
        TimeSel::Snapshot { step, .. } => Some(step as f64 * dt),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn names() -> Vec<String> {
        [
            "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
        ]
        .iter()
        .map(|s| s.to_string())
        .collect()
    }

    #[test]
    fn earth_seasons_are_meteorological() {
        let mut o = Orbit::earth_like(7.292e-5);
        // the Earth runs start on 1 January (solar longitude 280°)
        o.start_solar_longitude = 280f64.to_radians();
        let s = seasons(&o, 12);
        assert_eq!(s[0], vec![11, 0, 1]);
        assert_eq!(s[1], vec![2, 3, 4]);
        assert_eq!(s[2], vec![5, 6, 7]);
        assert_eq!(s[3], vec![8, 9, 10]);
        assert_eq!(season_label(&s[0], &names()), "Dec–Feb");
        assert_eq!(season_label(&s[2], &names()), "Jun–Aug");
    }

    #[test]
    fn every_season_gets_a_month() {
        let mut o = Orbit::earth_like(7.292e-5);
        o.eccentricity = 0.6;
        for n in [4, 6, 12] {
            let s = seasons(&o, n);
            for months in &s {
                assert!(!months.is_empty());
                assert!(months.iter().all(|&m| m < n));
            }
        }
    }
}
