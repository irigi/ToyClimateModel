//! Column tests of the tabulated stellar spectrum (`[star] spectrum`; owner decision on
//! questions 48–52, ruling 3). Rules written before the first run:
//!
//! 1. Blackbody bitwise: `Spectrum::Blackbody(T)` gives the same bits as `planck::fraction_below`
//!    and `planck::fraction_between` (edges 0.1–20 µm and ∞, T 2500–7000 K).
//! 2. Table arithmetic on a three-bin table with a gap: the fraction below each bin edge is the
//!    exact cumulative share (1e-15); linear inside a bin; 0 below the first bin, 1 above the
//!    last, nothing in the gap; fractions of adjacent intervals add up.
//! 3. A table of 1 nm bins sampled from a 5772 K blackbody (0.1–100 µm) gives the blackbody's
//!    share of every RRTMG band and every Slingo band within 1e-4 (the sampling, not the code).
//! 4. Reader: comments and blank lines are skipped; refused are a line without three numbers,
//!    a non-number, no bins, lower ≥ upper, bins out of order or overlapping, a negative
//!    irradiance, a zero total; a missing file is an error naming the path.
//! 5. The Sun's file (`cases/data/spectra/sun_tsis1_hsrs.txt`): the fraction of 0–∞ is 1; the
//!    RRTMG band shares are each ≥ 0 and within 0.01 summed absolute difference of RRTMG_SW's
//!    own (Kurucz) solar band irradiances (`tools/redstar_sw.py`, `KURUCZ`), the blackbody's
//!    difference being printed beside it.
//! 6. Energy: TOA net = atmospheric heating + surface absorption to 1e-6 W m⁻² with the Sun's
//!    table, clear and cloudy, for the two-term and the `star_bands` gas forms, each with the
//!    near-IR cloud bands combined and separate; the shortwave weights are ≥ 0 and sum to 1.
//! 7. Config: `[star] spectrum` is read with the system block; a missing file is refused at
//!    load; without the key the echoed star has no `spectrum` entry (meta unchanged).
//! 8. (Code review, added before the fix.) A table must reach the model's whole shortwave
//!    range, the RRTMG band edges 0.2–12.1951 µm (50 000–820 cm⁻¹), which hold every other
//!    shortwave edge, and carry flux inside it; otherwise it is refused when it is read, with a
//!    message naming the file, instead of renormalising the band shares over what it covers.

use std::sync::Arc;

use super::cloud_optics::{CloudOpticsParams, EDGES};
use super::semigray::SemiGray;
use super::spectrum::{Spectrum, SpectrumTable};
use super::star_bands::{StarBands, RRTMG_BANDS};
use super::tests::moist_adiabat;
use super::*;
use crate::physics::column::testing::Geometry;
use crate::planet::Planet;
use crate::surface::{Tile, TileKind};

const SUN_FILE: &str = concat!(
    env!("CARGO_MANIFEST_DIR"),
    "/../../cases/data/spectra/sun_tsis1_hsrs.txt"
);

/// RRTMG_SW's solar band irradiances (Kurucz) in `RRTMG_BANDS` order \[W m⁻²\], as transcribed
/// in `tools/redstar_sw.py` (sum 1368.22).
const KURUCZ: [f64; 14] = [
    12.11, 20.36, 23.73, 22.43, 55.63, 102.93, 24.29, 345.74, 218.19, 347.20, 129.49, 50.15, 3.08,
    12.89,
];

fn sun() -> Spectrum {
    crate::io::spectrum::read(std::path::Path::new(SUN_FILE)).unwrap()
}

#[test]
fn blackbody_is_planck_bitwise() {
    let edges = [
        0.1e-6, 0.25e-6, 0.69e-6, 0.7e-6, 0.75e-6, 1.19e-6, 2.38e-6, 4e-6, 20e-6,
    ];
    for t in [2500.0, 2600.0, 3400.0, 5772.0, 7000.0] {
        let s = Spectrum::Blackbody(t);
        for &a in &edges {
            assert_eq!(
                s.fraction_below(a).to_bits(),
                planck::fraction_below(a, t).to_bits()
            );
            for b in edges.iter().copied().chain([f64::INFINITY]) {
                if b > a {
                    assert_eq!(
                        s.fraction_between(a, b).to_bits(),
                        planck::fraction_between(a, b, t).to_bits()
                    );
                }
            }
        }
    }
}

#[test]
fn table_arithmetic() {
    // energies 1 × 1, 2 × 2 (after a gap 2–3), 1 × 0.5: total 5.5
    let t = SpectrumTable::new(
        &[
            (1.0e-6, 2.0e-6, 1e6),
            (3.0e-6, 5.0e-6, 2e6),
            (5.0e-6, 6.0e-6, 0.5e6),
        ],
        "test",
    )
    .unwrap();
    let s = Spectrum::Table(Arc::new(t));
    let tot = 5.5;
    for (l, want) in [
        (0.5e-6, 0.0),
        (1.0e-6, 0.0),
        (2.0e-6, 1.0 / tot),
        (2.5e-6, 1.0 / tot),
        (3.0e-6, 1.0 / tot),
        (5.0e-6, 5.0 / tot),
        (6.0e-6, 1.0),
        (9.0e-6, 1.0),
    ] {
        assert!(
            (s.fraction_below(l) - want).abs() < 1e-15,
            "{l}: {}",
            s.fraction_below(l)
        );
    }
    // linear inside a bin
    assert!((s.fraction_below(1.25e-6) - 0.25 / tot).abs() < 1e-15);
    assert!((s.fraction_below(4.0e-6) - 3.0 / tot).abs() < 1e-15);
    assert_eq!(s.fraction_between(2.0e-6, 3.0e-6), 0.0);
    assert!((s.fraction_between(0.0, f64::INFINITY) - 1.0).abs() < 1e-15);
    let (a, b, c) = (1.3e-6, 3.7e-6, 5.4e-6);
    assert!(
        (s.fraction_between(a, b) + s.fraction_between(b, c) - s.fraction_between(a, c)).abs()
            < 1e-15
    );
}

/// 1 nm bins sampled from a blackbody at `t`, 0.1–100 µm.
fn sampled_blackbody(t: f64) -> Spectrum {
    let bins: Vec<(f64, f64, f64)> = (100..100_000)
        .map(|n| {
            let (l, h) = (n as f64 * 1e-9, (n + 1) as f64 * 1e-9);
            (l, h, planck::fraction_between(l, h, t) / (h - l))
        })
        .collect();
    Spectrum::Table(Arc::new(SpectrumTable::new(&bins, "sampled").unwrap()))
}

#[test]
fn sampled_blackbody_reproduces_band_shares() {
    let t = 5772.0;
    let (bb, tab) = (Spectrum::Blackbody(t), sampled_blackbody(t));
    let mut worst: f64 = 0.0;
    for &(lo, hi) in &RRTMG_BANDS {
        let (a, b) = (1e-2 / hi, 1e-2 / lo);
        worst = worst.max((bb.fraction_between(a, b) - tab.fraction_between(a, b)).abs());
    }
    for w in EDGES.windows(2) {
        worst =
            worst.max((bb.fraction_between(w[0], w[1]) - tab.fraction_between(w[0], w[1])).abs());
    }
    println!("sampled blackbody: largest band-share difference {worst:.2e}");
    assert!(worst < 1e-4, "{worst}");
    let (sb, st) = (StarBands::band_shares(&bb), StarBands::band_shares(&tab));
    assert!(sb.iter().zip(&st).all(|(x, y)| (x - y).abs() < 1e-4));
}

#[test]
fn reader_rules() {
    use crate::io::spectrum::parse;
    let ok = parse("# a comment\n\n0.3 0.4 1.0  # trailing\n0.4 0.5 2\n", "t").unwrap();
    let s = Spectrum::Table(Arc::new(ok));
    assert!((s.fraction_below(0.4e-6) - 1.0 / 3.0).abs() < 1e-15);
    for bad in [
        "0.3 0.4\n",
        "0.3 0.4 x\n",
        "# nothing\n",
        "0.4 0.3 1\n",
        "0.3 0.4 1\n0.2 0.25 1\n",
        "0.3 0.5 1\n0.4 0.6 1\n",
        "0.3 0.4 -1\n",
        "0.3 0.4 0\n0.4 0.5 0\n",
        "0 0.4 1\n",
    ] {
        assert!(parse(bad, "t").is_err(), "accepted: {bad:?}");
    }
    let e = crate::io::spectrum::read(std::path::Path::new("no/such/spectrum.txt")).unwrap_err();
    assert!(e.contains("no/such/spectrum.txt"), "{e}");
}

#[test]
fn sun_file_against_rrtmg_bands() {
    let s = sun();
    assert!((s.fraction_between(0.0, f64::INFINITY) - 1.0).abs() < 1e-12);
    let shares = StarBands::band_shares(&s);
    assert!(shares.iter().all(|&x| x >= 0.0));
    let ksum: f64 = KURUCZ.iter().sum();
    let d_tab: f64 = shares
        .iter()
        .zip(&KURUCZ)
        .map(|(a, k)| (a - k / ksum).abs())
        .sum();
    let bb = StarBands::band_shares(&Spectrum::Blackbody(5772.0));
    let d_bb: f64 = bb
        .iter()
        .zip(&KURUCZ)
        .map(|(a, k)| (a - k / ksum).abs())
        .sum();
    let vis = s.fraction_below(0.7e-6);
    println!(
        "Sun table: Σ|share − Kurucz| {d_tab:.4} (5772 K blackbody {d_bb:.4}); flux below 0.7 µm \
         {vis:.4} (blackbody {:.4})",
        planck::fraction_below(0.7e-6, 5772.0)
    );
    assert!(d_tab < 0.01, "{d_tab}");
}

fn forms() -> Vec<(&'static str, SemiGray)> {
    let mut v = Vec::new();
    for (name, star) in [("two_term", false), ("star_bands", true)] {
        for separate in [false, true] {
            let sg = SemiGray {
                sw_star_bands: star.then(StarBands::fitted),
                ..SemiGray::default()
            }
            .with_cloud_nir_bands(separate);
            v.push((name, sg));
        }
    }
    v
}

#[test]
fn sun_table_energy_closes() {
    let spec = sun();
    let geo = Geometry::l26();
    let l = geo.dp.len();
    let planet = Planet::earth();
    for (name, sg) in forms() {
        let separate = sg.cloud_split.is_some();
        let mut w = vec![0.0; sg.sw_bands()];
        sg.sw_weights(&spec, &mut w);
        assert!(w.iter().all(|&x| x >= 0.0), "{name}");
        assert!(
            (w.iter().sum::<f64>() - 1.0).abs() < 1e-12,
            "{name}: {}",
            w.iter().sum::<f64>()
        );
        for ts in [260.0, 300.0] {
            for cloudy in [false, true] {
                let (t, q) = moist_adiabat(&geo, ts, 0.8);
                let mut scheme = TwoStream::new(Box::new(sg.clone()), &spec);
                let mut sfc = SurfaceExchange::default();
                let mut tile = Tile::new(TileKind::Ocean, 1.0, ts, f64::INFINITY, 0.06);
                tile.albedo_bands = [0.06, 0.25];
                sfc.tiles.push(tile);
                scheme.clouds = Some(CloudOpticsParams::new(10.0, 30.0, 0.090361, &spec));
                if cloudy {
                    let mut m = vec![0.0; 3 * l];
                    for k in [8, 18, 22] {
                        m[k] = 0.6;
                        m[l + k] = 0.05;
                        m[2 * l + k] = if k == 8 { 0.02 } else { 0.0 };
                    }
                    sfc.cloud = m;
                }
                let mut st = ColumnState::new(l, 1);
                st.begin(1800.0);
                st.t.copy_from_slice(&t);
                st.q.copy_from_slice(&q);
                let mut ctx = geo.ctx(&planet, None, 1800.0);
                ctx.insolation = 900.0;
                ctx.cos_zenith = 0.6;
                let mut diag = vec![0.0; 10];
                scheme.apply(&ctx, &mut st, &mut sfc, &mut diag, &mut Workspace::new(l));
                let atm: f64 = (0..l)
                    .map(|k| st.dt[k] * planet.cp * geo.dp[k] / planet.gravity)
                    .sum();
                let sfc_net = sfc.sw_down * (1.0 - sfc.albedo()) + sfc.lw_down - sfc.lw_emission();
                let toa = diag[2] - diag[1];
                assert!(
                    (toa - atm - sfc_net).abs() < 1e-6,
                    "{name} separate {separate}, T_s {ts}, cloudy {cloudy}: {toa} vs {atm} + {sfc_net}"
                );
            }
        }
    }
}

#[test]
fn star_spectrum_config() {
    let base = r#"
schema = 2
model = "primitive"
truncation = 21
levels = "L26"
length = "1day"
output_every = "1day"
[orbit]
semi_major_axis = 1.0
[planet]
radius = 6.37122e6
gravity = 9.80616
rotation_period = "23.9345h"
"#;
    let with = format!(
        "{base}\n[star]\nt_eff = 5772.0\nluminosity = 1.0\nmass = 1.0\nspectrum = \"{SUN_FILE}\"\n"
    );
    let cfg = crate::config::Config::parse(&with).unwrap();
    let env = crate::physics::RadiationEnv::from_system(cfg.system.as_ref()).unwrap();
    assert!(matches!(env.spectrum, Spectrum::Table(_)));
    let missing = with.replace(SUN_FILE, "no/such/spectrum.txt");
    assert!(crate::config::Config::parse(&missing).is_err());
    let plain = format!("{base}\n[star]\nt_eff = 5772.0\nluminosity = 1.0\nmass = 1.0\n");
    let cfg = crate::config::Config::parse(&plain).unwrap();
    let echo = serde_json::to_string(&cfg.system.as_ref().unwrap().star).unwrap();
    assert!(!echo.contains("spectrum"), "{echo}");
    let env = crate::physics::RadiationEnv::from_system(cfg.system.as_ref()).unwrap();
    assert_eq!(env.spectrum, Spectrum::Blackbody(5772.0));
}

#[test]
fn table_must_cover_the_shortwave() {
    let dir = std::env::temp_dir().join(format!("toyclim_spectrum_{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let write = |name: &str, text: &str| {
        let p = dir.join(name);
        std::fs::write(&p, text).unwrap();
        p
    };
    let ok = write("ok.txt", "0.2 1 1\n1 12.2 1\n");
    assert!(crate::io::spectrum::read(&ok).is_ok());
    for (name, text) in [
        ("short.txt", "0.1 2.5 1\n"),
        ("late.txt", "0.21 20 1\n"),
        ("dark.txt", "0.1 0.2 1\n0.2 12.2 0\n12.2 20 1\n"),
    ] {
        let p = write(name, text);
        let e = crate::io::spectrum::read(&p).unwrap_err();
        assert!(e.contains(name) && e.contains("shortwave"), "{e}");
    }
    std::fs::remove_dir_all(&dir).ok();
}
