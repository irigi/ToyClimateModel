//! Köppen–Geiger classes after Peel, Finlayson & McMahon (2007, HESS 11, 1633–1644; Table 1,
//! and p. 1637 for a place that meets both the "s" and "w" criteria): a
//! port of `tools/koppen.py` (same rules, same codes, same generalisation to other
//! calendars: "summer" is the half of the year, in consecutive months, with the highest
//! mean temperature), and the 14 plain classes of the explorer legend (SPEC.md P9).
//!
//! The limits of Peel et al. are amounts per Earth year and per Earth month. On a planet
//! whose year is not Earth's, precipitation is therefore given as the amount per twelfth
//! of 365.25 days ([`EARTH_MONTH_S`]) in each month of the planet's calendar, and the
//! annual and half-year sums are taken per 365.25 days, whatever the number of months
//! (owner, 2026-12-17). A calendar of one month, and a planet without seasons, are
//! classified from annual values (SPEC.md §9.4.9; [`classify_place`]).

/// The year of the amounts \[s\]: 365.25 days.
pub const EARTH_YEAR_S: f64 = 365.25 * 86400.0;
/// The month of the monthly limits \[s\]: a twelfth of [`EARTH_YEAR_S`].
pub const EARTH_MONTH_S: f64 = EARTH_YEAR_S / 12.0;

/// Köppen codes in the order of `tools/koppen.py` (`CLASSES`); the index is the code.
pub const CLASSES: [&str; 30] = [
    "Af", "Am", "Aw", "BWh", "BWk", "BSh", "BSk", "Csa", "Csb", "Csc", "Cwa", "Cwb", "Cwc", "Cfa",
    "Cfb", "Cfc", "Dsa", "Dsb", "Dsc", "Dsd", "Dwa", "Dwb", "Dwc", "Dwd", "Dfa", "Dfb", "Dfc",
    "Dfd", "ET", "EF",
];

/// The explorer's plain classes (owner, 2026-12-07); see [`plain_class`].
pub const PLAIN: [&str; 14] = [
    "Tropical rainforest",
    "Tropical monsoon",
    "Savanna",
    "Hot desert",
    "Cold desert",
    "Hot steppe",
    "Cold steppe",
    "Mediterranean",
    "Humid subtropical",
    "Oceanic / highland",
    "Humid continental",
    "Subarctic (taiga)",
    "Tundra",
    "Ice cap",
];

/// Plain class of a Köppen code (index into [`CLASSES`]).
///
/// Af → rainforest; Am → monsoon; Aw (and As) → savanna; BWh, BWk, BSh, BSk one each;
/// Cs* → Mediterranean; Cfa, Cwa → humid subtropical; Cfb, Cfc, Cwb, Cwc → oceanic /
/// highland; Dfa, Dfb, Dwa, Dwb, Dsa, Dsb → humid continental; Dfc, Dfd, Dwc, Dwd, Dsc,
/// Dsd → subarctic; ET → tundra; EF → ice cap.
pub fn plain_class(code: usize) -> usize {
    match CLASSES[code] {
        "Af" => 0,
        "Am" => 1,
        "Aw" => 2,
        "BWh" => 3,
        "BWk" => 4,
        "BSh" => 5,
        "BSk" => 6,
        "Csa" | "Csb" | "Csc" => 7,
        "Cfa" | "Cwa" => 8,
        "Cfb" | "Cfc" | "Cwb" | "Cwc" => 9,
        "Dfa" | "Dfb" | "Dwa" | "Dwb" | "Dsa" | "Dsb" => 10,
        "Dfc" | "Dfd" | "Dwc" | "Dwd" | "Dsc" | "Dsd" => 11,
        "ET" => 12,
        _ => 13,
    }
}

fn code(name: &str) -> usize {
    CLASSES
        .iter()
        .position(|c| *c == name)
        .expect("Köppen code")
}

/// Köppen code of one place from its monthly mean temperature `t` \[°C\] and precipitation
/// `p` \[mm per twelfth of 365.25 days\] in each month of the calendar (any number of
/// months; one month is classified as an even year).
pub fn classify(t: &[f64], p: &[f64]) -> usize {
    let nm = t.len();
    if nm < 2 {
        return classify(&[t[0]; 12], &[p[0]; 12]);
    }
    // sums over the calendar's months, per 365.25 days (exactly 1 for 12 months)
    let per_year = 12.0 / nm as f64;
    let half = nm / 2;
    // summer = the `half` consecutive months with the highest mean temperature (first
    // start month on ties, as in the Python)
    let (mut best, mut start) = (f64::NEG_INFINITY, 0);
    for s in 0..nm {
        let m = (0..half).map(|i| t[(s + i) % nm]).sum::<f64>() / half as f64;
        if m > best {
            best = m;
            start = s;
        }
    }
    let mut summer = vec![false; nm];
    for i in 0..half {
        summer[(start + i) % nm] = true;
    }
    let mat = t.iter().sum::<f64>() / nm as f64;
    let map: f64 = p.iter().sum::<f64>() * per_year;
    let thot = t.iter().cloned().fold(f64::NEG_INFINITY, f64::max);
    let tcold = t.iter().cloned().fold(f64::INFINITY, f64::min);
    // months above 10 °C, counted in twelfths of the year
    let tmon10 = t.iter().filter(|&&x| x > 10.0).count() as f64 * per_year;
    let pdry = p.iter().cloned().fold(f64::INFINITY, f64::min);
    let sel = |s: bool| {
        p.iter()
            .zip(&summer)
            .filter(move |(_, &w)| w == s)
            .map(|(x, _)| *x)
    };
    let psdry = sel(true).fold(f64::INFINITY, f64::min);
    let pswet = sel(true).fold(f64::NEG_INFINITY, f64::max);
    let pwdry = sel(false).fold(f64::INFINITY, f64::min);
    let pwwet = sel(false).fold(f64::NEG_INFINITY, f64::max);
    let psum: f64 = sel(true).sum::<f64>() * per_year;
    let pwin: f64 = sel(false).sum::<f64>() * per_year;
    let pth = if pwin >= 0.7 * map {
        2.0 * mat
    } else if psum >= 0.7 * map {
        2.0 * mat + 28.0
    } else {
        2.0 * mat + 14.0
    };
    if thot < 10.0 {
        return code(if thot > 0.0 { "ET" } else { "EF" });
    }
    if map < 10.0 * pth {
        let first = if map < 5.0 * pth { "BW" } else { "BS" };
        let h = if mat >= 18.0 { "h" } else { "k" };
        return code(&format!("{first}{h}"));
    }
    if tcold >= 18.0 {
        if pdry >= 60.0 {
            return code("Af");
        }
        return code(if pdry >= 100.0 - map / 25.0 {
            "Am"
        } else {
            "Aw"
        });
    }
    let first = if tcold > 0.0 { "C" } else { "D" };
    let dry_s = psdry < 40.0 && psdry < pwwet / 3.0;
    let dry_w = pwdry < pswet / 10.0;
    let second = match (dry_s, dry_w) {
        // both: Peel et al. (2007) p. 1637, "Cw assigned if the summer precipitation was
        // greater than the winter precipitation" (also Ds/Dw); summer as above
        (true, true) => {
            if psum > pwin {
                "w"
            } else {
                "s"
            }
        }
        (true, false) => "s",
        (false, true) => "w",
        (false, false) => "f",
    };
    let third = if thot >= 22.0 {
        "a"
    } else if tmon10 >= 4.0 {
        "b"
    } else if first == "D" && tcold < -38.0 {
        "d"
    } else {
        "c"
    };
    code(&format!("{first}{second}{third}"))
}

/// [`classify`], or for a planet without seasons (`seasonless`) the class of its annual
/// mean temperature and precipitation (SPEC.md §9.4.9): month-to-month noise of such a
/// planet is not a season.
pub fn classify_place(t: &[f64], p: &[f64], seasonless: bool) -> usize {
    if !seasonless {
        return classify(t, p);
    }
    let tm = t.iter().sum::<f64>() / t.len() as f64;
    let pm = p.iter().sum::<f64>() / p.len() as f64;
    classify(&[tm; 12], &[pm; 12])
}

#[cfg(test)]
mod tests {
    use super::*;

    fn name(t: &[f64], p: &[f64]) -> &'static str {
        CLASSES[classify(t, p)]
    }

    #[test]
    fn textbook_places() {
        // equatorial rainforest: hot, wet every month
        assert_eq!(name(&[27.0; 12], &[250.0; 12]), "Af");
        // hot desert
        assert_eq!(name(&[30.0; 12], &[2.0; 12]), "BWh");
        // ice cap and tundra
        assert_eq!(name(&[-30.0; 12], &[10.0; 12]), "EF");
        let mut t = [-20.0; 12];
        t[6] = 5.0;
        assert_eq!(name(&t, &[30.0; 12]), "ET");
        // Mediterranean: dry, hot summer (northern months 5–7), wet mild winter
        let t = [
            10.0, 11.0, 13.0, 15.0, 19.0, 23.0, 26.0, 26.0, 22.0, 18.0, 14.0, 11.0,
        ];
        let p = [
            100.0, 90.0, 70.0, 50.0, 30.0, 10.0, 2.0, 5.0, 30.0, 80.0, 100.0, 110.0,
        ];
        assert_eq!(name(&t, &p), "Csa");
        // a southern-hemisphere Mediterranean climate is the same class (summer = warm half)
        let ts: Vec<f64> = (0..12).map(|m| t[(m + 6) % 12]).collect();
        let ps: Vec<f64> = (0..12).map(|m| p[(m + 6) % 12]).collect();
        assert_eq!(name(&ts, &ps), "Csa");
        // oceanic: mild, wet all year
        let t = [
            5.0, 5.0, 7.0, 9.0, 12.0, 15.0, 17.0, 17.0, 14.0, 11.0, 7.0, 5.0,
        ];
        assert_eq!(name(&t, &[80.0; 12]), "Cfb");
        // subarctic: cold winter below −38 °C → Dfd
        let t = [
            -45.0, -40.0, -30.0, -12.0, 2.0, 12.0, 15.0, 11.0, 3.0, -12.0, -32.0, -42.0,
        ];
        assert_eq!(name(&t, &[25.0; 12]), "Dfd");
    }

    /// Amounts per twelfth of 365.25 days: a calendar of 24 months with the same climate
    /// (each month twice) gives the same class as 12 months; a calendar of one month does
    /// not fail and is classified from annual values, as is a planet without seasons
    /// (SPEC.md §9.4.9; owner, 2026-12-17).
    /// Peel et al. (2007), Table 2 and p. 1637: Herberton Post Office meets both the Cs and
    /// the Cw criteria; over 70 % of its rain falls in summer, so it is Cw (Cwa, Thot 23.3).
    #[test]
    fn both_dry_seasons_go_to_the_wetter_half() {
        let p = [
            238.4, 229.7, 214.4, 86.0, 46.9, 33.3, 22.0, 18.2, 16.5, 25.3, 77.3, 137.9,
        ];
        let t = [
            23.2, 22.8, 21.9, 20.0, 17.9, 16.0, 15.5, 16.5, 18.6, 21.0, 22.4, 23.3,
        ];
        assert_eq!(name(&t, &p), "Cwa");
        // the same months with the rain in winter instead: Cs
        let mut pw = p;
        pw.rotate_left(6);
        assert_eq!(name(&t, &pw), "Csa");
    }

    #[test]
    fn any_number_of_months() {
        let places: [([f64; 12], [f64; 12]); 4] = [
            (
                [10., 11., 13., 15., 19., 23., 26., 26., 22., 18., 14., 11.],
                [100., 90., 70., 50., 30., 10., 2., 5., 30., 80., 100., 110.],
            ),
            (
                [5., 5., 7., 9., 12., 15., 17., 17., 14., 11., 7., 5.],
                [80.; 12],
            ),
            (
                [
                    -45., -40., -30., -12., 2., 12., 15., 11., 3., -12., -32., -42.,
                ],
                [25.; 12],
            ),
            (
                [24., 25., 26., 27., 27., 26., 25., 24., 24., 24., 24., 24.],
                [5., 5., 10., 40., 120., 200., 220., 200., 120., 30., 5., 5.],
            ),
        ];
        for (t, p) in &places {
            let t24: Vec<f64> = t.iter().flat_map(|x| [*x, *x]).collect();
            let p24: Vec<f64> = p.iter().flat_map(|x| [*x, *x]).collect();
            assert_eq!(name(&t24, &p24), name(t, p), "{t:?} {p:?}");
            let tm = t.iter().sum::<f64>() / 12.0;
            let pm = p.iter().sum::<f64>() / 12.0;
            let annual = name(&[tm; 12], &[pm; 12]);
            assert_eq!(name(&[tm], &[pm]), annual);
            assert_eq!(CLASSES[classify_place(t, p, true)], annual);
            assert_eq!(classify_place(t, p, false), classify(t, p));
        }
        // the seasonal places differ from their annual values (the test can fail)
        let (t, p) = &places[0];
        assert_ne!(classify_place(t, p, true), classify_place(t, p, false));
    }

    #[test]
    fn plain_classes_cover_all_codes() {
        let mut seen = [false; 14];
        for c in 0..CLASSES.len() {
            seen[plain_class(c)] = true;
        }
        assert!(seen.iter().all(|&s| s));
        assert_eq!(PLAIN[plain_class(code("BWh"))], "Hot desert");
        assert_eq!(PLAIN[plain_class(code("Dfc"))], "Subarctic (taiga)");
        assert_eq!(PLAIN[plain_class(code("Cwb"))], "Oceanic / highland");
    }
}

/// The port against `tools/koppen.py` on a real run: set `TOYCLIM_KOPPEN_RUN` to a run
/// directory where the Python tool wrote `climatology/koppen.npy`, converted to float64
/// as `climatology/koppen_f64.npy` (the npy reader has no integer types).
#[cfg(test)]
mod against_python {
    use super::*;
    use crate::atlas::RunArchive;

    #[test]
    #[ignore = "needs a run directory with koppen.npy (TOYCLIM_KOPPEN_RUN)"]
    fn identical_to_tools_koppen_py() {
        // without a run there is nothing to compare: skipped (with a message), not failed,
        // so that `cargo test -- --ignored` passes on a machine without that run
        let Ok(dir) = std::env::var("TOYCLIM_KOPPEN_RUN") else {
            eprintln!(
                "identical_to_tools_koppen_py: skipped: set TOYCLIM_KOPPEN_RUN to a run directory \
                 with climatology/koppen_f64.npy"
            );
            return;
        };
        let dir = std::path::Path::new(&dir);
        let (want, _) =
            crate::io::npy::read::<f64>(&dir.join("climatology/koppen_f64.npy")).unwrap();
        let mut a = RunArchive::open(dir).unwrap();
        let ms = EARTH_MONTH_S;
        let seasonless = a.orbit.obliquity.abs() < 1e-9 && a.orbit.eccentricity.abs() < 1e-9;
        let t = a.monthly("tas").unwrap().clone();
        let p = a.monthly("precip").unwrap().clone();
        let mut differ = 0;
        for (i, w) in want.iter().enumerate() {
            let tt: Vec<f64> = t.iter().map(|m| m[i] as f64 - 273.15).collect();
            let pp: Vec<f64> = p.iter().map(|m| m[i] as f64 * ms).collect();
            if classify_place(&tt, &pp, seasonless) as f64 != *w {
                differ += 1;
            }
        }
        assert_eq!(differ, 0, "{differ} of {} cells differ", want.len());
    }
}
