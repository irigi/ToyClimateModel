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

/// The tested range (question 111, ruled 2026-12-18): narrower than the supported envelope
/// above, it is where the model has actually been run and recorded. The limits and their
/// evidence live in one table, `docs/tested-range.md`; these constants must match it. A run
/// outside it is told, not refused (ruling 1): at the start for the surface pressure, on the
/// first step outside for the global-mean surface temperature, in the log and in the
/// run-health record. There is no per-cell limit and no start-time temperature estimate
/// (rulings 4 and 5).
///
/// Mean surface pressure \[bar\] (ruling 2). If `[convection] release_cape` becomes the
/// default, 0.3–3 bar, in the same change.
pub const TESTED_SURFACE_PRESSURE_BAR: (f64, f64) = (0.5, 3.0);
/// Global-mean surface (skin) temperature \[K\], any step (ruling 3). Only a run with the
/// full physics, recorded inside its benchmark's published spread, widens it (owner,
/// 2026-12-18); gray runs and failed benchmarks are listed but move nothing.
pub const TESTED_GLOBAL_TS_K: (f64, f64) = (285.0, 302.0);

/// The wording of every message (ruling 3): where the model has been tested, not a verdict.
pub const OUTSIDE: &str = "is outside the range this model has been tested in";

/// Notes for a configuration whose mean surface pressure is outside the tested range
/// ([`TESTED_SURFACE_PRESSURE_BAR`]); empty inside it.
pub fn tested_range_notes(cfg: &super::Config) -> Vec<String> {
    let Ok(p) = cfg.planet.resolve() else {
        return Vec::new();
    };
    let (lo, hi) = TESTED_SURFACE_PRESSURE_BAR;
    let bar = p.p0 / 1e5;
    let mut notes = if (lo..=hi).contains(&bar) {
        Vec::new()
    } else {
        vec![format!(
            "mean surface pressure {bar:.3} bar {OUTSIDE} ({lo}–{hi} bar, docs/tested-range.md)"
        )]
    };
    notes.extend(few_band_notes(cfg, p.p0));
    notes
}

/// The same for the stated range of the few-band longwave, if the case uses it (its limits are
/// in its table; those that need the state are watched during the run).
fn few_band_notes(cfg: &super::Config, surface_pressure: f64) -> Vec<String> {
    let Some(r) = cfg.physics.as_ref().map(|p| &p.radiation) else {
        return Vec::new();
    };
    if r.scheme != "semigray" {
        return Vec::new();
    }
    // a faulty table or key is reported where the scheme is built
    let Ok(Some(form)) = crate::physics::lw_form(&r.params) else {
        return Vec::new();
    };
    let co2 = crate::physics::co2_ppm(cfg.system.as_ref());
    form.start_notes(surface_pressure, co2)
}
