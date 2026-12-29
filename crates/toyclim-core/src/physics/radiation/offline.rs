//! Offline column evaluation of the semi-gray scheme for the calibration tool
//! (`toyclim radiation`, `tools/calibrate_radiation.py`): the same code as in the model.
//!
//! Optional clouds (P4 question 13, owner decision of 2026-11-27, step 1; diagnostic only): a
//! column may carry `cloud`, the cloud memory the diagnostic clouds leave for the radiation,
//! `[fraction | liquid path | ice path]` per layer (3 L values, paths in kg m⁻²), evaluated with
//! the cloud optics of the `[clouds]` defaults (r_liquid 10 µm, r_ice 30 µm, k_lw_liquid
//! 0.090361 m² g⁻¹, the values every P4 case uses; the column's `r_liquid` replaces the first) and the model's cloud overlap, so that the
//! cloud radiative effect of a layer group can be computed from saved snapshots. `mu_min`
//! overrides the offline floor of the cos zenith (1e-3; the model's is 0.05).

use super::cloud_optics::{CloudOpticsParams, R_LIQUID_FIT};
use super::semigray::SemiGray;
use super::solver::{CloudOptics, Fluxes};
use super::spectrum::Spectrum;
use super::TwoStream;
use crate::physics::clouds::R_LIQUID_DEFAULT;
use crate::physics::column::{ColumnCtx, ColumnState, SurfaceExchange};
use crate::planet::Planet;
use crate::surface::{Tile, TileKind};
use serde::{Deserialize, Serialize};

/// One column, clear sky unless `cloud` is given. Arrays from the top down.
#[derive(Debug, Clone, Deserialize)]
pub struct Column {
    /// Half-level pressures \[Pa\] (L + 1, top first, last = surface pressure).
    pub p_half: Vec<f64>,
    /// Layer temperature \[K\] and specific humidity \[kg/kg\] (L).
    pub t: Vec<f64>,
    pub q: Vec<f64>,
    /// Surface temperature \[K\] and albedo \[visible, near-IR\].
    pub ts: f64,
    pub albedo: [f64; 2],
    /// Stellar flux on a horizontal surface at the top \[W m⁻²\], cos zenith, star T_eff \[K\]
    /// (a blackbody unless `spectrum` is given).
    pub s0: f64,
    pub mu0: f64,
    pub t_eff: f64,
    pub co2_ppm: f64,
    /// Gravity \[m s⁻²\] (default Earth's).
    #[serde(default)]
    pub gravity: Option<f64>,
    /// Cloud memory `[fraction | liquid path | ice path]` (3 L values, top first, paths
    /// \[kg m⁻²\]); none = clear sky.
    #[serde(default)]
    pub cloud: Option<Vec<f64>>,
    /// Effective radius of the liquid droplets \[µm\], as `[clouds] r_liquid` (absent = its default,
    /// 10). It acts on the shortwave only. Outside the fit ([`R_LIQUID_FIT`]) it is an error; the
    /// model clamps it.
    #[serde(default)]
    pub r_liquid: Option<f64>,
    /// Floor of the cos zenith (default 1e-3).
    #[serde(default)]
    pub mu_min: Option<f64>,
    /// A tabulated star spectrum (file as `[star] spectrum`); absent = a blackbody at `t_eff`.
    #[serde(default)]
    pub spectrum: Option<String>,
}

/// Fluxes of a column \[W m⁻²\]; half-level arrays from the top down.
#[derive(Debug, Clone, Serialize)]
pub struct Result {
    pub olr: f64,
    pub lw_down_sfc: f64,
    pub sw_up_top: f64,
    pub sw_down_sfc: f64,
    pub sw_net_sfc: f64,
    pub sw_atm: f64,
    pub lw_up: Vec<f64>,
    pub lw_down: Vec<f64>,
    pub sw_net: Vec<f64>,
}

/// Evaluate `cols` with the semi-gray knobs of `knobs` (a `[radiation]` table without
/// `scheme`); each column's own CO₂ replaces the composition's.
pub fn evaluate(knobs: &toml::Table, cols: &[Column]) -> std::result::Result<Vec<Result>, String> {
    let base = crate::physics::semigray(knobs, 400.0)?;
    // fill the Planck tables once, so the per-column copies share them
    let mut frac = vec![0.0; super::Opacity::lw_bands(&base)];
    super::Opacity::lw_planck_fraction(&base, 250.0, &mut frac);
    // each spectrum file is read once
    let mut tables: std::collections::BTreeMap<&str, Spectrum> = Default::default();
    for c in cols {
        if let Some(path) = c.spectrum.as_deref() {
            if !tables.contains_key(path) {
                tables.insert(path, crate::io::spectrum::read(std::path::Path::new(path))?);
            }
        }
    }
    cols.iter()
        .map(|c| {
            let spectrum = match c.spectrum.as_deref() {
                Some(path) => tables[path].clone(),
                None => Spectrum::Blackbody(c.t_eff),
            };
            one(&base, c, &spectrum)
        })
        .collect()
}

/// The cloud optics of a column.
fn optics(c: &Column, spectrum: &Spectrum) -> std::result::Result<CloudOpticsParams, String> {
    let r = c.r_liquid.unwrap_or(R_LIQUID_DEFAULT);
    if !(R_LIQUID_FIT[0]..=R_LIQUID_FIT[1]).contains(&r) {
        return Err(format!(
            "r_liquid {r} µm: outside the fit, {} to {} µm",
            R_LIQUID_FIT[0], R_LIQUID_FIT[1]
        ));
    }
    Ok(CloudOpticsParams::new(r, 30.0, 0.090361, spectrum))
}

fn one(base: &SemiGray, c: &Column, spectrum: &Spectrum) -> std::result::Result<Result, String> {
    let l = c.t.len();
    if c.p_half.len() != l + 1 || c.q.len() != l {
        return Err(format!(
            "column shapes: {} half levels, {} t, {} q",
            c.p_half.len(),
            l,
            c.q.len()
        ));
    }
    let mut planet = Planet::earth();
    if let Some(g) = c.gravity {
        planet.gravity = g;
    }
    let ps = c.p_half[l];
    let sigma_half: Vec<f64> = c.p_half.iter().map(|p| p / ps).collect();
    let p: Vec<f64> = (0..l)
        .map(|k| 0.5 * (c.p_half[k] + c.p_half[k + 1]))
        .collect();
    let dp: Vec<f64> = (0..l).map(|k| c.p_half[k + 1] - c.p_half[k]).collect();
    let sigma: Vec<f64> = p.iter().map(|x| x / ps).collect();
    let ctx = ColumnCtx {
        lat: 0.0,
        lon: 0.0,
        index: 0,
        sigma: &sigma,
        sigma_half: &sigma_half,
        ps,
        p: &p,
        dp: &dp,
        p_half: &c.p_half,
        phis: 0.0,
        time: 0.0,
        dt: 1.0,
        planet: &planet,
        cond: None,
        insolation: c.s0,
        cos_zenith: c.mu0,
        omega: &[],
    };
    let mut st = ColumnState::new(l, 1);
    st.t.copy_from_slice(&c.t);
    st.q.copy_from_slice(&c.q);
    let mut sfc = SurfaceExchange::default();
    let mut tile = Tile::new(TileKind::Ocean, 1.0, c.ts, f64::INFINITY, c.albedo[0]);
    tile.albedo_bands = c.albedo;
    sfc.tiles.push(tile);
    let sg = SemiGray {
        co2_ppm: c.co2_ppm,
        ..base.clone()
    };
    let mut scheme = TwoStream::new(Box::new(sg), spectrum);
    scheme.mu_min = c.mu_min.unwrap_or(1e-3);
    let params = optics(c, spectrum)?; // also without clouds, so that a bad radius never passes
    let mut cl = CloudOptics::default();
    let mut cloudy = false;
    if let Some(m) = &c.cloud {
        if m.len() != 3 * l {
            return Err(format!("cloud memory: {} values for {} layers", m.len(), l));
        }
        scheme.clouds = Some(params);
        sfc.cloud = m.clone();
        cloudy = scheme.cloud_optics(&sfc, l, &mut cl);
    }
    let mut f = Fluxes::default();
    scheme.fluxes(&ctx, &st, &sfc, cloudy.then_some(&cl), &mut f);
    Ok(Result {
        olr: f.lw_up[0],
        lw_down_sfc: f.lw_down[l],
        sw_up_top: f.sw_up_top,
        sw_down_sfc: f.sw_down_sfc.iter().sum(),
        sw_net_sfc: f.sw_net[l],
        sw_atm: f.sw_net[0] - f.sw_net[l],
        lw_up: f.lw_up,
        lw_down: f.lw_down,
        sw_net: f.sw_net,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn column(cloud: Option<Vec<f64>>) -> Column {
        let l = 10;
        let p_half: Vec<f64> = (0..=l).map(|k| 1e5 * k as f64 / l as f64).collect();
        let t: Vec<f64> = (0..l).map(|k| 210.0 + 8.0 * k as f64).collect();
        let q: Vec<f64> = (0..l).map(|k| 1e-5 * 3f64.powi(k as i32 / 2)).collect();
        Column {
            p_half,
            t,
            q,
            ts: 295.0,
            albedo: [0.06, 0.06],
            s0: 400.0,
            mu0: 0.6,
            t_eff: 5772.0,
            co2_ppm: 400.0,
            gravity: None,
            cloud,
            r_liquid: None,
            mu_min: None,
            spectrum: None,
        }
    }

    /// Clouds in the offline column: none or zero fraction is the clear sky exactly; a low
    /// liquid cloud reflects (more SW up) and a high ice cloud traps LW (less OLR); doubling
    /// the water path of a cloud of the same fraction reflects more.
    #[test]
    fn offline_clouds() {
        let k = toml::Table::new();
        let l = 10;
        let mem = |k: usize, f: f64, lwp: f64, iwp: f64| {
            let mut m = vec![0.0; 3 * l];
            m[k] = f;
            m[l + k] = lwp;
            m[2 * l + k] = iwp;
            m
        };
        let r = evaluate(
            &k,
            &[
                column(None),
                column(Some(vec![0.0; 3 * l])),
                column(Some(mem(8, 0.5, 0.02, 0.0))),
                column(Some(mem(8, 0.5, 0.04, 0.0))),
                column(Some(mem(2, 0.5, 0.0, 0.02))),
            ],
        )
        .unwrap();
        assert_eq!(r[0].olr, r[1].olr);
        assert_eq!(r[0].sw_up_top, r[1].sw_up_top);
        assert!(
            r[2].sw_up_top > r[0].sw_up_top + 10.0,
            "{} {}",
            r[2].sw_up_top,
            r[0].sw_up_top
        );
        assert!(r[3].sw_up_top > r[2].sw_up_top);
        assert!(r[4].olr < r[0].olr - 5.0, "{} {}", r[4].olr, r[0].olr);
        assert!(evaluate(&k, &[column(Some(vec![0.0; 5]))]).is_err());
    }

    /// The droplet size of the offline column (docs/plans/earth-tuning-screen.md on branch
    /// `tuning-plan`, tests S1 to S4): absent is 10 µm, bit for bit; a liquid cloud of the same
    /// water with larger droplets reflects less, its longwave fluxes keep their bits; the optics
    /// are those the model builds from `[clouds] r_liquid`; a size outside the fit is refused.
    #[test]
    fn droplet_size() {
        let l = 10;
        let mut mem = vec![0.0; 3 * l];
        (mem[8], mem[l + 8]) = (0.6, 0.05);
        (mem[2], mem[2 * l + 2]) = (0.3, 0.01);
        let at = |r: Option<f64>| Column {
            r_liquid: r,
            ..column(Some(mem.clone()))
        };
        let bits = |x: &[f64]| x.iter().map(|v| v.to_bits()).collect::<Vec<_>>();
        for keys in [
            "",
            "sw_form = \"star_bands\"\ncloud_nir_bands = \"separate\"",
        ] {
            let k: toml::Table = toml::from_str(keys).unwrap();
            let r = evaluate(&k, &[None, Some(10.0), Some(8.0), Some(14.0)].map(at)).unwrap();
            let sw = |x: &Result| [&[x.sw_up_top, x.sw_down_sfc, x.sw_atm], &x.sw_net[..]].concat();
            assert_eq!(bits(&sw(&r[0])), bits(&sw(&r[1])));
            for x in &r {
                assert_eq!(bits(&x.lw_up), bits(&r[0].lw_up));
                assert_eq!(bits(&x.lw_down), bits(&r[0].lw_down));
            }
            let up = [2, 0, 3].map(|i: usize| r[i].sw_up_top);
            assert!(up[0] > up[1] && up[1] > up[2], "{keys}: {up:?}");
        }
        for r in [4.0, 17.0, f64::NAN] {
            let e = evaluate(&toml::Table::new(), &[at(Some(r))]).unwrap_err();
            assert!(e.contains("r_liquid"), "{e}");
            let clear = Column {
                r_liquid: Some(r),
                ..column(None)
            };
            assert!(evaluate(&toml::Table::new(), &[clear]).is_err());
        }
        let sun = Spectrum::Blackbody(5772.0);
        let env = crate::physics::RadiationEnv {
            spectrum: sun.clone(),
            ..Default::default()
        };
        let water = crate::physics::condensation::Condensable::water();
        for r in [None, Some(8.0), Some(14.0)] {
            let mut t = toml::Table::new();
            if let Some(r) = r {
                t.insert("r_liquid".into(), toml::Value::Float(r));
            }
            let model = crate::physics::clouds::diagnostic_clouds(&t, Some(&water), &env)
                .unwrap()
                .1;
            // the printed form of an f64 is its shortest exact one: equal text, equal bits
            let ours = optics(&at(r), &sun).unwrap();
            assert_eq!(format!("{ours:?}"), format!("{model:?}"));
        }
    }

    /// Shortwave cost per column call (owner decision on questions 48–52, step 3; no profiler
    /// is usable on this machine): the 8 cloudy columns of `testdata/cloud_bands_rrtmg.json`
    /// (26 levels), each key combination built once as the 3-D model does, then per call the
    /// cloud optics, the fluxes of a cloudy day column, of the same column without clouds and of
    /// a night column (longwave only). Single thread; run alone on an idle machine:
    /// `RAYON_NUM_THREADS=1 cargo test --release -p toyclim-core sw_cost_profile -- --ignored --nocapture --test-threads=1`
    #[test]
    #[ignore = "timing; run alone on an idle machine"]
    fn sw_cost_profile() {
        use std::time::Instant;
        #[derive(Deserialize)]
        struct Fx {
            columns: Vec<Column>,
        }
        let fx: Fx = serde_json::from_str(include_str!("testdata/cloud_bands_rrtmg.json")).unwrap();
        let reps = 4000;
        let sun = Spectrum::Blackbody(5772.0);
        for (form, sep) in [
            ("two_term", "combined"),
            ("star_bands", "combined"),
            ("two_term", "separate"),
            ("star_bands", "separate"),
        ] {
            let mut knobs = toml::Table::new();
            knobs.insert("sw_form".into(), toml::Value::String(form.into()));
            knobs.insert("cloud_nir_bands".into(), toml::Value::String(sep.into()));
            let base = crate::physics::semigray(&knobs, 400.0).unwrap();
            let mut scheme = TwoStream::new(Box::new(base), &sun);
            scheme.clouds = Some(CloudOpticsParams::new(10.0, 30.0, 0.090361, &sun));
            let nsw = crate::physics::radiation::Opacity::sw_bands(&*scheme.opacity);
            let mut t = [0.0f64; 4];
            for c in &fx.columns {
                let l = c.t.len();
                let planet = Planet::earth();
                let ps = c.p_half[l];
                let sigma_half: Vec<f64> = c.p_half.iter().map(|p| p / ps).collect();
                let p: Vec<f64> = (0..l)
                    .map(|k| 0.5 * (c.p_half[k] + c.p_half[k + 1]))
                    .collect();
                let dp: Vec<f64> = (0..l).map(|k| c.p_half[k + 1] - c.p_half[k]).collect();
                let sigma: Vec<f64> = p.iter().map(|x| x / ps).collect();
                let ctx = |insolation: f64| ColumnCtx {
                    lat: 0.0,
                    lon: 0.0,
                    index: 0,
                    sigma: &sigma,
                    sigma_half: &sigma_half,
                    ps,
                    p: &p,
                    dp: &dp,
                    p_half: &c.p_half,
                    phis: 0.0,
                    time: 0.0,
                    dt: 1.0,
                    planet: &planet,
                    cond: None,
                    insolation,
                    cos_zenith: c.mu0,
                    omega: &[],
                };
                let mut st = ColumnState::new(l, 1);
                st.t.copy_from_slice(&c.t);
                st.q.copy_from_slice(&c.q);
                let mut sfc = SurfaceExchange::default();
                let mut tile = Tile::new(TileKind::Ocean, 1.0, c.ts, f64::INFINITY, c.albedo[0]);
                tile.albedo_bands = c.albedo;
                sfc.tiles.push(tile);
                sfc.cloud = c.cloud.clone().unwrap();
                let mut cl = CloudOptics::default();
                let mut f = Fluxes::default();
                let (day, night) = (ctx(c.s0), ctx(0.0));
                let t0 = Instant::now();
                for _ in 0..reps {
                    std::hint::black_box(scheme.cloud_optics(&sfc, l, &mut cl));
                }
                t[0] += t0.elapsed().as_secs_f64();
                for (i, (cx, cloud)) in [(&day, true), (&day, false), (&night, true)]
                    .into_iter()
                    .enumerate()
                {
                    let t0 = Instant::now();
                    for _ in 0..reps {
                        scheme.fluxes(cx, &st, &sfc, cloud.then_some(&cl), &mut f);
                        std::hint::black_box(&f);
                    }
                    t[i + 1] += t0.elapsed().as_secs_f64();
                }
            }
            let n = (reps * fx.columns.len()) as f64 * 1e-6;
            eprintln!(
                "{form:>10} {sep:>8}: {nsw:2} SW bands; µs per column call: cloud optics {:.2}, \
                 cloudy day {:.2}, clear day {:.2}, night (LW only) {:.2}; SW of a cloudy day \
                 {:.2}, of a clear day {:.2}",
                t[0] / n,
                t[1] / n,
                t[2] / n,
                t[3] / n,
                (t[1] - t[3]) / n,
                (t[2] - t[3]) / n
            );
        }
    }
}
