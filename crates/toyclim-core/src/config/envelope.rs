//! The supported envelope (SPEC.md §9.2 P-5): warnings for settings outside it.

/// Warnings for configurations outside the supported envelope (SPEC.md §9.2 P-5).
pub fn envelope_warnings(cfg: &super::Config) -> Vec<String> {
    let mut w = Vec::new();
    let Ok(p) = cfg.planet.resolve() else {
        return w;
    };
    let earth = crate::planet::Planet::earth();
    let mut check = |what: &str, v: f64, lo: f64, hi: f64| {
        if !(lo..=hi).contains(&v) {
            w.push(format!(
                "{what} = {v:.4} is outside the supported range {lo}–{hi} (SPEC.md §9.2 P-5)"
            ));
        }
    };
    check("radius / R_earth", p.radius / earth.radius, 0.5, 2.0);
    check("gravity [m/s²]", p.gravity, 3.0, 25.0);
    check("surface pressure [bar]", p.p0 / 1e5, 0.1, 10.0);
    if p.rotation_rate != 0.0 {
        check(
            "rotation period [h]",
            p.sidereal_day() / 3600.0,
            6.0,
            f64::INFINITY,
        );
    }
    if let Some(o) = &cfg.orbit {
        check("instellation / S_earth", o.instellation / 1361.0, 0.3, 1.5);
        check("obliquity [deg]", o.obliquity, 0.0, 90.0);
        check("eccentricity", o.eccentricity, 0.0, 0.4);
    }
    if let Some(s) = &cfg.system {
        check("stellar T_eff [K]", s.star.t_eff, 2500.0, 7000.0);
        if let Some(c) = &s.composition {
            let co2 = c.get("CO2").copied().unwrap_or(0.0);
            check("CO2 volume fraction", co2, 0.0, 0.01);
        }
    }
    w
}

/// The tested range (owner, 2026-12-18, question 111; the limits are a PROPOSAL until the
/// owner rules): narrower than the supported envelope above, it is where the full moist
/// physics has actually been run and looked at. A run outside it is not refused; it says so
/// at the start (surface pressure) or on the first step outside (surface temperature), in
/// the log and in the run-health record.
///
/// Mean surface pressure \[bar\]: 0.5, 1 and 3 bar aquaplanets ran 200–240 days (P7 entries
/// of 2026-12-17); 0.3 bar crashes on day 6 without `[convection] release_cape` and runs 200
/// days with it (question 91).
pub const TESTED_SURFACE_PRESSURE_BAR: (f64, f64) = (0.5, 3.0);
/// Global-mean surface (skin) temperature \[K\], any step: Earth T21 gate A (prescribed sea
/// surface) 286.4–291.6 at every step of year 2 (285.8–290.6 in the 5-daily rows of years
/// 1–4); the aquaplanets 286.3 (0.3–3 bar) and, with the sea 15 K warmer, 301.3.
pub const TESTED_GLOBAL_TS_K: (f64, f64) = (285.0, 302.0);
/// Surface temperature of any cell \[K\], any step: Earth T21 gate A 185.8–333.5 at every step
/// of year 2 (the warm end is the dry Sahara skin at noon). The humid warm end is guarded
/// separately (the dilute envelope, q ≤ 0.1 kg/kg, reached at a 328 K wet summer pole in
/// question 42), so this limit only marks surfaces hotter or colder than any tested.
pub const TESTED_CELL_TS_K: (f64, f64) = (180.0, 340.0);

/// Notes for a configuration whose mean surface pressure is outside the tested range
/// ([`TESTED_SURFACE_PRESSURE_BAR`]); empty inside it.
pub fn tested_range_notes(cfg: &super::Config) -> Vec<String> {
    let Ok(p) = cfg.planet.resolve() else {
        return Vec::new();
    };
    let (lo, hi) = TESTED_SURFACE_PRESSURE_BAR;
    let bar = p.p0 / 1e5;
    if (lo..=hi).contains(&bar) {
        Vec::new()
    } else {
        vec![format!(
            "mean surface pressure {bar:.3} bar is outside the tested range {lo}–{hi} bar \
             (question 111): the full physics has not been run there; read the results with care"
        )]
    }
}
