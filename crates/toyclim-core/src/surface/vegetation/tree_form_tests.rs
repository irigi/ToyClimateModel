//! Column stage of the season-aware tree form (`[vegetation] tree_form = "gdd_a11"`; owner
//! decision on questions 43, 46 and 47, ruling 5 and step 6). Rules written before the first run:
//!
//! 1. `no_trees_at_or_below_g_min`: with the GDD form, f* = 0 exactly for every GDD₀ from 0 to
//!    800 K d (steps of 10), every P in {0, 100, 500, 1000, 3000, 10 000} mm/yr and every mean
//!    temperature in {−30, −10, 0, 10, 30} °C; and f* > 0 at GDD₀ 900 K d, P 1000 mm/yr.
//! 2. `cold_mean_warm_summer_grows_trees`: a climate column built by the model's own accumulator
//!    (360-day orbit, daily steps, 12 parts) with tas = 256 K + 33 K cos(2π t / year), P 500 mm/yr,
//!    snow-free half the time: T̄ below the 1997 form's T_min (−15 °C), so the 1997 form gives
//!    f* = 0; GDD₀ above 800 K d, and the GDD form gives f* > 0.05 (both with f* ≤ v*).
//! 3. `earth_land_reproduces_the_fit` (ignored: needs the git-ignored `reference/derived/t42`
//!    and the P5 gate meta.json for the weights, as `tools/fit_tree_gdd.py`; `TOYCLIM_DATA_ROOT`
//!    may name another checkout that holds them): over Earth's land
//!    (land fraction ≥ 0.5) the GDD form with the default constants against the 1997 form gives
//!    the fit's recorded numbers (`docs/papers/tree_gdd_fit.json`): area-weighted rms 0.157939,
//!    means 0.485869 (1997) and 0.466868 (GDD), each to 1e-5, and the forest-class (f > 0.5)
//!    agreement 0.94185 to 1e-4.
//! 4. `tree_form_key` (added after 1-3 had run): see the test.

use super::*;
use crate::surface::vegetation::climate::ClimateAccumulator;

fn gdd_params() -> VegetationParams {
    VegetationParams {
        tree_form: TreeForm::GddA11,
        ..VegetationParams::default()
    }
}

#[test]
fn no_trees_at_or_below_g_min() {
    let pr = gdd_params();
    for g in (0..=80).map(|i| 10.0 * i as f64) {
        for p in [0.0, 100.0, 500.0, 1000.0, 3000.0, 10_000.0] {
            for t in [-30.0, -10.0, 0.0, 10.0, 30.0] {
                let c = AnnualClimate {
                    t_mean: 273.15 + t,
                    gdd0: g,
                    precip: p / YEAR,
                    snow_free: 1.0,
                };
                let (f, _) = pr.equilibrium(&c);
                assert_eq!(f, 0.0, "GDD0 {g}, P {p}, T {t}");
            }
        }
    }
    assert!(pr.tree_equilibrium_gdd(900.0, 1000.0) > 0.0);
}

#[test]
fn cold_mean_warm_summer_grows_trees() {
    let year = 360.0 * DAY;
    let mut acc = ClimateAccumulator::new(year, 12, 1, 1);
    let p = 500.0 / YEAR;
    let mut out = None;
    for d in 0..360 {
        let t = d as f64 * DAY;
        let mid = t + 0.5 * DAY;
        let tas = 256.0 + 33.0 * (2.0 * std::f64::consts::PI * mid / year).cos();
        if let Some(c) = acc.add(t, DAY, &[tas], &[p], &[d % 2 == 0]) {
            out = Some(c[0]);
        }
    }
    let c = out.expect("one orbit gives one climatology");
    let p97 = VegetationParams::default();
    let pg = gdd_params();
    let (f97, v97) = p97.equilibrium(&c);
    let (fg, vg) = pg.equilibrium(&c);
    eprintln!(
        "cold-mean column: T {:.2} °C, GDD0 {:.1} K d, P {:.1} mm/yr, snow-free {:.2}: \
         1997 (f, v) = ({f97:.4}, {v97:.4}), GDD (f, v) = ({fg:.4}, {vg:.4})",
        c.t_mean - 273.15,
        c.gdd0,
        c.precip_mm_per_year(),
        c.snow_free
    );
    assert!(c.t_mean - 273.15 < p97.tree_t_min);
    assert!(c.gdd0 > pg.tree_g_min);
    assert_eq!(f97, 0.0);
    assert!(fg > 0.05 && fg <= vg, "{fg} {vg}");
}

#[test]
#[ignore = "needs reference/derived/t42 and out/p5/H/gates/gate_a/meta.json (git-ignored); \
            TOYCLIM_DATA_ROOT names the checkout that holds them (default: this one)"]
fn earth_land_reproduces_the_fit() {
    use crate::io::npy;
    let root = std::env::var_os("TOYCLIM_DATA_ROOT")
        .map(std::path::PathBuf::from)
        .unwrap_or_else(|| std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../.."));
    let rd = |n: &str| -> (Vec<f32>, Vec<usize>) {
        npy::read::<f32>(&root.join("reference/derived/t42").join(n)).unwrap()
    };
    let (tas, sh) = rd("tas.npy");
    let (pr, _) = rd("pr.npy");
    let (land, _) = rd("land.npy");
    let (nm, nlat, nlon) = (sh[0], sh[1], sh[2]);
    let meta: serde_json::Value = serde_json::from_str(
        &std::fs::read_to_string(root.join("out/p5/H/gates/gate_a/meta.json")).unwrap(),
    )
    .unwrap();
    let w_lat: Vec<f64> = meta["grid"]["weights"]
        .as_array()
        .unwrap()
        .iter()
        .map(|x| x.as_f64().unwrap())
        .collect();
    assert_eq!(w_lat.len(), nlat);
    let (p97, pg) = (VegetationParams::default(), gdd_params());
    let (mut sw, mut s2, mut m97, mut mg, mut agree, mut n) = (0.0, 0.0, 0.0, 0.0, 0.0, 0);
    let np = nlat * nlon;
    for j in 0..nlat {
        for i in 0..nlon {
            let k = j * nlon + i;
            if (land[k] as f64) < 0.5 {
                continue;
            }
            let parts: Vec<f64> = (0..nm).map(|m| tas[m * np + k] as f64).collect();
            let p_day: f64 = (0..nm).map(|m| pr[m * np + k] as f64).sum::<f64>() / nm as f64;
            let c = AnnualClimate::from_parts(&parts, p_day / DAY, 1.0);
            let p_mm = DAYS_PER_YEAR * p_day;
            let f97 = p97.tree_equilibrium(c.t_mean - 273.15, p_mm);
            let fg = pg.tree_equilibrium_gdd(c.gdd0, p_mm);
            let w = w_lat[j];
            sw += w;
            s2 += w * (fg - f97).powi(2);
            m97 += w * f97;
            mg += w * fg;
            agree += w * f64::from(u8::from((fg > 0.5) == (f97 > 0.5)));
            n += 1;
        }
    }
    let (rms, m97, mg, agree) = ((s2 / sw).sqrt(), m97 / sw, mg / sw, agree / sw);
    eprintln!(
        "Earth land, {n} cells: rms {rms:.6}, mean 1997 {m97:.6}, mean GDD {mg:.6}, \
         forest class agreement {agree:.5}"
    );
    assert_eq!(n, 2622);
    assert!((rms - 0.157939).abs() < 1e-5, "{rms}");
    assert!((m97 - 0.485869).abs() < 1e-5, "{m97}");
    assert!((mg - 0.466868).abs() < 1e-5, "{mg}");
    assert!((agree - 0.94185).abs() < 1e-4, "{agree}");
}

/// 4. `tree_form_key`: absent gives the 1997 form, "brovkin1997" and "gdd_a11" are read,
///    anything else is refused by `validate`.
#[test]
fn tree_form_key() {
    use crate::config::VegetationConfig;
    let parse = |extra: &str| -> VegetationConfig {
        toml::from_str(&format!("mode = \"prognostic\"\n{extra}")).unwrap()
    };
    assert_eq!(parse("").params().unwrap().tree_form, TreeForm::Brovkin1997);
    let p = parse("tree_form = \"brovkin1997\"").params().unwrap();
    assert_eq!(p.tree_form, TreeForm::Brovkin1997);
    let p = parse("tree_form = \"gdd_a11\"").params().unwrap();
    assert_eq!(p.tree_form, TreeForm::GddA11);
    for bad in ["gdd", "1997", ""] {
        assert!(parse(&format!("tree_form = \"{bad}\"")).validate().is_err());
    }
}
