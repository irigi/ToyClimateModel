//! Design A of docs/plans/showers-design.md in the single column: conservation and restart, forward
//! and with the globe's leapfrog, and the leapfrog columns of row 8.

use super::*;

/// Trigger off, the closure of O'Gorman & Schneider, the top of most buoyancy, rain remembered.
fn design_a(text: &str) -> String {
    let a = "scheme = \"sbm\"\nbl_trigger_rh = 0.0\ndeep_closure = \"lengthen_tau_q\"\n\
             cloud_top = \"most_buoyancy\"";
    assert_eq!(text.matches("scheme = \"sbm\"").count(), 1);
    text.replace("scheme = \"sbm\"", a).replace(
        "scheme = \"diagnostic\"",
        "scheme = \"diagnostic\"\nconv_rain_memory = \"3h\"",
    )
}

fn cases() -> Vec<(String, String)> {
    let mut v: Vec<(String, String)> = columns()
        .into_iter()
        .filter(|c| c.1.contains("scheme = \"sbm\""))
        .map(|(n, t)| (n.into(), design_a(&t)))
        .collect();
    for (name, ps) in [
        ("cloudy sea, 0.3 bar", "30000.0"),
        ("cloudy sea, 3 bar", "300000.0"),
    ] {
        let sea = design_a(&cloudy_sea());
        let line = "surface_pressure = 100000.0";
        assert!(sea.contains(line));
        v.push((
            name.into(),
            sea.replace(line, &format!("surface_pressure = {ps}")),
        ));
    }
    v
}

/// Row 6: energy and water of column and ground close in every step, forward and leapfrog.
#[test]
fn design_a_conserves() {
    let mut rained = 0;
    for (name, text) in cases() {
        for way in ["", "leap"] {
            let mut r = Stepper::new(build(&text), Way::parse(way));
            let i = r.s.diag_index("conv_active").unwrap();
            let (mut e, mut q, mut on) = (0.0f64, 0.0f64, 0.0);
            for _ in 0..2000 {
                let o = r.step();
                assert!(o.energy.is_finite() && o.water.is_finite(), "{name}, {way}");
                e = e.max(o.energy.abs());
                q = q.max(o.water.abs());
                on += o.diag[i];
            }
            println!("{name:20} {way:5} energy {e:.1e} W/m2, water {q:.1e} kg/m2/s, {on} steps");
            assert!(e < 1e-6, "{name}, {way}: energy {e:.3e} W/m²");
            assert!(q < 1e-9, "{name}, {way}: water {q:.3e} kg/m²/s");
            rained += usize::from(on > 0.0);
        }
    }
    assert!(rained >= 4, "{rained}");
}

/// The memory keeps its 3 h at the column's own step, also where the case gives no `dt` of its own.
#[test]
fn the_memory_uses_the_step_of_the_column() {
    let text = design_a(&cloudy_sea());
    assert_eq!(text.matches("dt = ").count(), 1); // the column's own only
    let mut s = build(&text);
    let i = s.diag_index("precip_conv").unwrap();
    let k = 4 * s.state.nlev + s.state.nlev - 1;
    let w = 1.0 - (-900.0f64 / 10800.0).exp();
    let (mut want, mut rained) = (0.0, false);
    for _ in 0..500 {
        let r = s.step();
        want += w * (r.diag[i] - want);
        rained |= want > 0.0;
        assert!((s.sfc.cloud[k] - want).abs() <= 1e-12 * want);
    }
    assert!(rained && s.settings.dt == 900.0);
}

/// Row 10 in the column: a new column that gets only what a restart holds (the air, the ground,
/// the time, the cloud memory, and in the leapfrog the level before) goes on bit for bit.
#[test]
fn design_a_restarts_bit_for_bit() {
    for (name, text) in cases() {
        for way in ["", "leap"] {
            let mut a = Stepper::new(build(&text), Way::parse(way));
            let mut remembered = 0.0f64;
            for _ in 0..701 {
                a.step();
            }
            let mut b = Stepper::new(build(&text), Way::parse(way));
            b.s.state = a.s.state.clone();
            b.s.surface = a.s.surface.clone();
            b.s.time = a.s.time;
            b.s.sfc.cloud = a.s.sfc.cloud.clone();
            b.prev = a.prev.clone();
            for n in 0..500 {
                let (x, y) = (a.step(), b.step());
                assert_eq!(x.diag, y.diag, "{name} {way}, step {n}");
                assert_eq!(a.s.state.t, b.s.state.t, "{name} {way}, step {n}");
                assert_eq!(a.s.state.q, b.s.state.q, "{name} {way}, step {n}");
                assert_eq!(a.s.sfc.cloud, b.s.sfc.cloud, "{name} {way}, step {n}");
                let l = a.s.state.nlev;
                if a.s.sfc.cloud.len() == 5 * l {
                    remembered += a.s.sfc.cloud[4 * l..].iter().sum::<f64>();
                }
            }
            if name == "cloudy sea" {
                assert!(remembered > 0.0, "{way}: nothing was remembered");
            }
        }
    }
}

/// Not a test: runs every `*.toml` in the folder `SHOWER_DIR` with the globe's leapfrog and writes the
/// numbers of `NAMES` for every step of the last 200 days to `*.f64` (one row per step), names and the
/// largest residuals of all steps to `*.names`.
#[test]
#[ignore = "runs the leapfrog columns of docs/plans/showers-design.md, row 8; needs SHOWER_DIR"]
fn leapfrog_columns_of_the_showers() {
    const NAMES: [&str; 6] = ["precip_conv", "precip_ls", "olr", "asr", "clt", "cc_conv"];
    let dir = std::path::PathBuf::from(std::env::var("SHOWER_DIR").unwrap());
    let mut cases: Vec<_> = std::fs::read_dir(&dir)
        .unwrap()
        .map(|e| e.unwrap().path())
        .filter(|p| p.extension().is_some_and(|x| x == "toml"))
        .filter(|p| !p.with_extension("names").exists())
        .collect();
    cases.sort();
    cases.par_iter().with_max_len(1).for_each(|p| {
        let cfg = Config::parse(&std::fs::read_to_string(p).unwrap()).unwrap();
        let mut r = Stepper::new(Scm::from_config(&cfg).unwrap(), Way::parse("leap"));
        let names: Vec<_> = (NAMES.iter())
            .filter_map(|n| r.s.diag_index(n).map(|i| (*n, i)))
            .collect();
        let dt = r.s.settings.dt;
        let steps = (cfg.length.0 / dt).round() as usize;
        let keep = (200.0 * 86400.0 / dt).round() as usize;
        assert!(steps > keep);
        let (mut e, mut w) = (0.0f64, 0.0f64);
        let mut out: Vec<u8> = Vec::with_capacity(8 * keep * names.len());
        for n in 0..steps {
            let o = r.step();
            assert!(
                o.energy.is_finite() && o.water.is_finite(),
                "{p:?}, step {n}"
            );
            e = e.max(o.energy.abs());
            w = w.max(o.water.abs());
            if n + keep >= steps {
                out.extend(names.iter().flat_map(|x| o.diag[x.1].to_le_bytes()));
            }
        }
        std::fs::write(p.with_extension("f64"), out).unwrap();
        let n: Vec<&str> = names.iter().map(|x| x.0).collect();
        std::fs::write(
            p.with_extension("names"),
            format!("{}\n{e:e} {w:e}\n", n.join(" ")),
        )
        .unwrap();
    });
}
