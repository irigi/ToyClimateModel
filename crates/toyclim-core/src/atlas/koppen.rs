//! Köppen–Geiger classes after Peel, Finlayson & McMahon (2007, HESS 11, 1633–1644): a
//! port of `tools/koppen.py` (same rules, same codes, same generalisation to other
//! calendars: "summer" is the half of the year, in consecutive months, with the highest
//! mean temperature), and the 14 plain classes of the explorer legend (SPEC.md P9).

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

/// Köppen code of one place from its monthly mean temperature `t` \[°C\] and monthly
/// precipitation `p` \[mm per month\], both of the calendar's length (≥ 2 months).
pub fn classify(t: &[f64], p: &[f64]) -> usize {
    let nm = t.len();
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
    let map: f64 = p.iter().sum();
    let thot = t.iter().cloned().fold(f64::NEG_INFINITY, f64::max);
    let tcold = t.iter().cloned().fold(f64::INFINITY, f64::min);
    let tmon10 = t.iter().filter(|&&x| x > 10.0).count();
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
    let psum: f64 = sel(true).sum();
    let pwin: f64 = sel(false).sum();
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
    let second = if psdry < 40.0 && psdry < pwwet / 3.0 {
        "s"
    } else if pwdry < pswet / 10.0 {
        "w"
    } else {
        "f"
    };
    let third = if thot >= 22.0 {
        "a"
    } else if tmon10 >= 4 {
        "b"
    } else if first == "D" && tcold < -38.0 {
        "d"
    } else {
        "c"
    };
    code(&format!("{first}{second}{third}"))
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
        let dir = std::env::var("TOYCLIM_KOPPEN_RUN").expect("TOYCLIM_KOPPEN_RUN");
        let dir = std::path::Path::new(&dir);
        let (want, _) =
            crate::io::npy::read::<f64>(&dir.join("climatology/koppen_f64.npy")).unwrap();
        let mut a = RunArchive::open(dir).unwrap();
        let ms = a.orbit.year / a.nmonths() as f64;
        let t = a.monthly("tas").unwrap().clone();
        let p = a.monthly("precip").unwrap().clone();
        let mut differ = 0;
        for (i, w) in want.iter().enumerate() {
            let tt: Vec<f64> = t.iter().map(|m| m[i] as f64 - 273.15).collect();
            let pp: Vec<f64> = p.iter().map(|m| m[i] as f64 * ms).collect();
            if classify(&tt, &pp) as f64 != *w {
                differ += 1;
            }
        }
        assert_eq!(differ, 0, "{differ} of {} cells differ", want.len());
    }
}
