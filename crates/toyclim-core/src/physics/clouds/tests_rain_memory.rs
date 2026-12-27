//! `[clouds] conv_rain_memory` (docs/plans/showers-design.md, part A6).

use super::*;
use crate::config::Config;
use crate::physics::column::testing::Geometry;

const HOURS: f64 = 3.0;

fn clouds(dt: f64, cre_split: bool) -> DiagnosticClouds {
    DiagnosticClouds {
        cre_split,
        conv_rain_memory: 1.0 - (-dt / (HOURS * 3600.0)).exp(),
        ..DiagnosticClouds::new(Condensable::water())
    }
}

/// One step with convective rain \[mm/day\] from level `top` down, a share of it in that level.
fn step(s: &DiagnosticClouds, rain: f64, top: usize, share: f64, sfc: &mut SurfaceExchange) {
    let geo = Geometry::l26();
    let planet = crate::planet::Planet::earth();
    let ctx = geo.ctx(&planet, None, 900.0);
    let mut st = ColumnState::new(26, 1);
    st.begin(900.0);
    for k in 0..26 {
        st.t[k] = 295.0 - 70.0 * (1.0 - ctx.sigma[k]);
        st.q[k] = 0.3 * s.cond.qsat(ctx.planet, st.t[k], ctx.p[k]);
    }
    if rain > 0.0 {
        (st.conv_precip, st.conv_top, st.conv_top_share) = (rain / 86400.0, top, share);
    }
    let mut diag = vec![0.0; s.diagnostics().len()];
    s.apply(&ctx, &mut st, sfc, &mut diag, &mut Workspace::new(26));
}

/// Steady rain fills the memory and dry air empties it at the same speed at every step length.
#[test]
fn the_memory_keeps_the_same_time_at_every_step() {
    let mut cover = Vec::new();
    for dt in [900.0, 450.0, 225.0] {
        let s = clouds(dt, false);
        let mut sfc = SurfaceExchange::default();
        let n = (HOURS * 3600.0 / dt) as usize;
        for _ in 0..n {
            step(&s, 10.0, 8, 0.25, &mut sfc);
        }
        let full = 10.0 / 86400.0 * (1.0 - (-1.0f64).exp());
        let m = &sfc.cloud[4 * 26..];
        assert_eq!(sfc.cloud.len(), 5 * 26);
        assert!(m[..8].iter().all(|&x| x == 0.0));
        assert!((m[8] / (0.25 * full) - 1.0).abs() < 1e-12);
        assert!(m[9..].iter().all(|&x| (x / full - 1.0).abs() < 1e-12));
        // the clouds of the step are those of the memory
        for k in 8..25 {
            assert!(
                (sfc.cloud[k] - s.convective(m[k])).abs() < 1e-15,
                "level {k}"
            );
        }
        cover.push(sfc.cloud[12]);
        for _ in 0..n {
            step(&s, 0.0, 26, 1.0, &mut sfc);
        }
        let m = &sfc.cloud[4 * 26..];
        assert!((m[12] / (full * (-1.0f64).exp()) - 1.0).abs() < 1e-12);
        assert!(sfc.cloud[12] > 0.0, "the cloud outlives the rain");
    }
    assert!((cover[0] - cover[2]).abs() < 1e-12);
}

/// The split block changes nothing of the clouds; a memory of another length starts anew.
#[test]
fn the_split_block_changes_nothing() {
    let (a, b) = (clouds(900.0, false), clouds(900.0, true));
    let (mut x, mut y) = (SurfaceExchange::default(), SurfaceExchange::default());
    for i in 0..20 {
        let rain = if i % 3 == 0 { 25.0 } else { 0.0 };
        step(&a, rain, 9, 0.5, &mut x);
        step(&b, rain, 9, 0.5, &mut y);
        assert_eq!(x.cloud[..78], y.cloud[..78]);
        assert_eq!(x.cloud[104..], y.cloud[104..]);
        assert!(x.cloud[78..104].iter().all(|&v| v == 0.0));
    }
    let mut z = SurfaceExchange {
        cloud: vec![0.5; 78],
        ..Default::default()
    };
    step(&a, 0.0, 26, 1.0, &mut z);
    assert!(z.cloud[104..].iter().all(|&v| v == 0.0));
}

/// The keys read, and refused where they are not defined.
#[test]
fn keys() {
    let base = include_str!("../../../../../cases/bench/p3_rce/rce_400.toml")
        .replace("planetary_albedo = 0.3\n", "");
    let with = |conv: &str, clouds: &str| {
        let t = base.replace("scheme = \"sbm\"", &format!("scheme = \"sbm\"\n{conv}"))
            + &format!("\n[clouds]\nscheme = \"diagnostic\"\n{clouds}\n");
        Config::parse(&t)
            .map_err(|e| e.to_string())
            .and_then(|c| crate::scm::Scm::from_config(&c).map(|_| ()))
    };
    let top = "cloud_top = \"most_buoyancy\"";
    let mem = "conv_rain_memory = \"3h\"";
    with(top, mem).unwrap();
    with("cloud_top = \"scan\"", "").unwrap();
    for (c, k, word) in [
        ("cloud_top = \"high\"", "", "expected \"scan\""),
        (&format!("{top}\nshallow = \"qref\""), "", "shallow"),
        (&format!("{top}\nkeep_lowest = 1.0"), "", "keep_lowest"),
        (&format!("{top}\nrelease_cape = 8000.0"), "", "release_cape"),
        ("", "conv_rain_memory = 3.0", "duration"),
        ("", "conv_rain_memory = \"0h\"", "must be > 0"),
        (
            "",
            &format!("{mem}\nconv_probe = \"2h\"\ncre_split = true"),
            "conv_probe",
        ),
    ] {
        let e = with(c, k).unwrap_err();
        assert!(e.contains(word), "{c} {k}: {e}");
    }
}
