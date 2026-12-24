//! Not a test: the columns of docs/plans/rain-bursts.md (question 278).

use super::*;
use rayon::prelude::*;

/// Runs every `*.toml` in the folder `BURST_DIR` and writes, for every step of the last 50 days,
/// the diagnostics and, after the step, the ground's temperature and T and q of all layers to
/// `*.f32` (little-endian, one row per step; names in `*.names`). A file `*.skip` beside the case
/// names the schemes that are left out.
#[test]
#[ignore = "runs the columns of docs/plans/rain-bursts.md; needs BURST_DIR"]
fn columns_of_the_rain_bursts() {
    let dir = std::path::PathBuf::from(std::env::var("BURST_DIR").unwrap());
    let mut cases: Vec<_> = std::fs::read_dir(&dir)
        .unwrap()
        .map(|e| e.unwrap().path())
        .filter(|p| p.extension().is_some_and(|x| x == "toml"))
        .collect();
    cases.sort();
    cases.par_iter().for_each(|p| {
        if p.with_extension("names").exists() {
            return;
        }
        let cfg = Config::parse(&std::fs::read_to_string(p).unwrap()).unwrap();
        let mut s = Scm::from_config(&cfg).unwrap();
        let skip = std::fs::read_to_string(p.with_extension("skip")).unwrap_or_default();
        let skip: Vec<&str> = skip.split_whitespace().collect();
        let names: Vec<&str> = s.schemes.iter().map(|x| x.name()).collect();
        assert!(
            skip.iter().all(|x| names.contains(x)),
            "{skip:?} not in {names:?}"
        );
        let which: Vec<usize> = (0..names.len())
            .filter(|&i| !skip.contains(&names[i]))
            .collect();
        let steps = (cfg.length.0 / s.settings.dt).round() as usize;
        let keep = (50.0 * 86400.0 / s.settings.dt).round() as usize;
        let l = s.state.nlev;
        let mut out: Vec<u8> = Vec::new();
        let (mut e, mut w) = (0.0f64, 0.0f64);
        for n in 0..steps {
            let r = s.step_with(&which);
            e = e.max(r.energy_residual.abs());
            w = w.max(r.water_residual.abs());
            if n + keep >= steps {
                let row = r
                    .diag
                    .iter()
                    .chain([&r.ts])
                    .chain(&s.state.t)
                    .chain(&s.state.q);
                out.extend(row.flat_map(|&x| (x as f32).to_le_bytes()));
            }
        }
        std::fs::write(p.with_extension("f32"), out).unwrap();
        let mut n: Vec<String> = s.names.iter().map(|n| n.to_string()).collect();
        n.push("ts".into());
        n.extend((0..l).map(|k| format!("t{k}")));
        n.extend((0..l).map(|k| format!("q{k}")));
        let sigma: Vec<String> = s.sigma.iter().map(|x| x.to_string()).collect();
        let dp: Vec<String> = s.dp.iter().map(|x| x.to_string()).collect();
        let text = format!(
            "{}\n{e:e} {w:e}\n{}\n{}\n",
            n.join(" "),
            sigma.join(" "),
            dp.join(" ")
        );
        std::fs::write(p.with_extension("names"), text).unwrap();
    });
}
