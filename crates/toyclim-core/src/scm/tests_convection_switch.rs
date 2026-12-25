//! The shower columns of docs/plans/convection-switch-test.md (question 289): which exit the convection
//! takes at every step, and clouds made from the convective rain of the last hours. Test code only.

use super::*;
use rayon::prelude::*;
use std::collections::VecDeque;

#[path = "../../examples/common/exits.rs"]
mod exits;
use exits::{with_keys, Asker, EXITS};

/// The column with the clouds diagnosed from the convective rain of the last `steps` steps: its mean, and
/// the highest top (Slingo 1987, p. 904). With one step this is [`Scm::step`] bit for bit.
struct CloudFromPast {
    steps: usize,
    past: VecDeque<(f64, usize)>,
}

impl CloudFromPast {
    fn new(steps: usize) -> Self {
        assert!(steps > 0);
        CloudFromPast {
            steps,
            past: VecDeque::new(),
        }
    }

    fn step(&mut self, m: &mut Scm) -> ScmRecord {
        let last = m.schemes.len() - 1;
        assert_eq!(m.schemes[last].name(), "diagnostic_clouds");
        let time = m.time;
        let others: Vec<usize> = (0..last).collect();
        let mut r = m.step_with(&others);
        if self.past.len() == self.steps {
            self.past.pop_front();
        }
        self.past.push_back((m.state.conv_precip, m.state.conv_top));
        let n = self.past.len() as f64;
        m.state.conv_precip = self.past.iter().map(|x| x.0).sum::<f64>() / n;
        m.state.conv_top = self.past.iter().map(|x| x.1).min().expect("a step");
        let set = &m.settings;
        let ctx = ColumnCtx {
            lat: set.lat,
            lon: set.lon,
            index: 0,
            sigma: &m.sigma,
            sigma_half: &m.sigma_half,
            ps: m.ps,
            p: &m.p,
            dp: &m.dp,
            p_half: &m.ph,
            phis: 0.0,
            time,
            dt: set.dt,
            planet: &m.planet,
            cond: m.cond.as_ref(),
            insolation: 0.0, // not read by the clouds, like the zenith angle
            cos_zenith: 0.0,
            omega: &[],
        };
        let n = m.schemes[last].diagnostics().len();
        let from = r.diag.len() - n;
        m.schemes[last].apply(
            &ctx,
            &mut m.state,
            &mut m.sfc,
            &mut r.diag[from..],
            &mut m.work,
        );
        r
    }
}

fn build(text: &str) -> Scm {
    Scm::from_config(&Config::parse(text).unwrap()).unwrap()
}

/// S2 of the plan, or S5 without the clouds.
fn sea(clouds: bool) -> String {
    let text = include_str!("../../../../cases/bench/p3_rce/rce_400.toml")
        .replace("planetary_albedo = 0.3\n", "")
        .replace("dt = \"30min\"", "dt = \"15min\"")
        .replace(
            "mixed_layer_depth = 2.0",
            "mixed_layer_depth = 2.0\nfixed = true",
        );
    if clouds {
        text + "\n[clouds]\nscheme = \"diagnostic\"\n"
    } else {
        text
    }
}

const KEYS: [&str; 4] = [
    "",
    "bl_trigger_rh = 0.0",
    "shallow = \"shallower\"",
    "bl_trigger_rh = 0.0\nshallow = \"shallower\"",
];

/// Clouds from a single step's rain, called apart, are the present column bit for bit; from 3 h of rain
/// they are not.
#[test]
fn clouds_called_apart_are_the_present_column() {
    let text = sea(true);
    let (mut a, mut b, mut c) = (build(&text), build(&text), build(&text));
    let (mut one, mut many) = (CloudFromPast::new(1), CloudFromPast::new(12));
    let mut rained = false;
    for n in 0..2000 {
        let (x, y) = (a.step(), one.step(&mut b));
        many.step(&mut c);
        assert_eq!(x.diag, y.diag, "step {n}");
        assert_eq!(a.state.t, b.state.t, "step {n}");
        assert_eq!(a.state.q, b.state.q, "step {n}");
        assert_eq!(a.sfc.cloud, b.sfc.cloud, "step {n}");
        rained |= a.state.conv_precip > 0.0;
    }
    assert!(rained, "no convection: the test shows nothing");
    assert_ne!(a.state.t, c.state.t);
}

/// Asking changes nothing in the run, agrees with its indicators at every step (checked in
/// [`Asker::exit`]), and each switch closes only its own exit.
#[test]
fn exits_agree_with_the_convection() {
    for clouds in [true, false] {
        for keys in KEYS {
            let case = sea(clouds);
            let text = with_keys(&case, keys);
            let (mut m, mut plain) = (build(&text), build(&text));
            let mut ask = Asker::new(&case, keys);
            let mut seen = [0usize; EXITS.len()];
            for n in 0..2000 {
                ask.look(&m, |b| b.sfc = m.sfc.clone());
                let r = m.step();
                seen[ask.exit(&r)] += 1;
                assert_eq!(r.diag, plain.step().diag, "step {n}");
            }
            println!("clouds {clouds}, {keys:?}: {EXITS:?} {seen:?}");
            if keys.contains("bl_trigger_rh") {
                assert_eq!(seen[4], 0, "the trigger is off");
            }
            if !keys.contains("shallow") {
                assert_eq!(seen[2], 0, "the mixing is off");
            }
            assert!(seen[5] > 0, "no raining convection");
        }
    }
}

/// Not a test: runs every `*.toml` in the folder `SWITCH_DIR`. Beside it stands `*.way`: in its first line the
/// time \[s\] over which the clouds see the convective rain (0 = the step's own), then lines for `[convection]`.
/// Writes the last 200 days, one row per step, to `*.f32`, names and the largest residuals to `*.names`.
#[test]
#[ignore = "runs the columns of docs/plans/convection-switch-test.md; needs SWITCH_DIR"]
fn columns_of_the_convection_switch() {
    let dir = std::path::PathBuf::from(std::env::var("SWITCH_DIR").unwrap());
    let mut cases: Vec<_> = std::fs::read_dir(&dir)
        .unwrap()
        .map(|e| e.unwrap().path())
        .filter(|p| p.extension().is_some_and(|x| x == "toml"))
        .filter(|p| !p.with_extension("names").exists())
        .collect();
    cases.sort();
    cases.par_iter().with_max_len(1).for_each(|p| {
        let start = std::time::Instant::now();
        let case = std::fs::read_to_string(p).unwrap();
        let way = std::fs::read_to_string(p.with_extension("way")).unwrap();
        let (over, keys) = way.split_once('\n').expect("two parts");
        let over: f64 = over.parse().unwrap();
        let text = with_keys(&case, keys);
        let cfg = Config::parse(&text).unwrap();
        let mut m = Scm::from_config(&cfg).unwrap();
        let mut ask = Asker::new(&case, keys);
        let dt = m.settings.dt;
        let mut past = (over > 0.0).then(|| CloudFromPast::new((over / dt).round() as usize));
        let steps = (cfg.length.0 / dt).round() as usize;
        let keep = (200.0 * 86400.0 / dt).round() as usize;
        assert!(keep < steps);
        let wanted: Vec<(&str, usize)> = ["precip_conv", "precip_ls", "olr", "asr", "clt"]
            .into_iter()
            .filter_map(|n| Some((n, m.diag_index(n)?)))
            .collect();
        let mut out: Vec<u8> = Vec::new();
        let (mut e, mut w) = (0.0f64, 0.0f64);
        for n in 0..steps {
            ask.look(&m, |b| b.sfc = m.sfc.clone());
            let r = match &mut past {
                Some(c) => c.step(&mut m),
                None => m.step(),
            };
            let exit = ask.exit(&r);
            e = e.max(r.energy_residual.abs());
            w = w.max(r.water_residual.abs());
            if n + keep >= steps {
                let g = m.planet.gravity;
                let pw = m.state.q.iter().zip(&m.dp).map(|(q, d)| q * d / g);
                // the rain the clouds were made from: the step's own, or its mean
                let own = [exit as f64, m.state.conv_precip, pw.sum()];
                let row = own.into_iter().chain(wanted.iter().map(|x| r.diag[x.1]));
                out.extend(row.flat_map(|x| (x as f32).to_le_bytes()));
            }
        }
        std::fs::write(p.with_extension("f32"), out).unwrap();
        let names: Vec<&str> = ["exit", "cloud_rain", "pw"]
            .into_iter()
            .chain(wanted.iter().map(|x| x.0))
            .collect();
        let secs = start.elapsed().as_secs_f64();
        let text = format!("{}\n{e:e} {w:e} {secs:.0}\n", names.join(" "));
        std::fs::write(p.with_extension("names"), text).unwrap();
    });
}

/// Not a test: on the unchanged model, which of the trigger's two layers is too dry, step by step, and how
/// fast the scheme dries the lowest layer against eq. 12 of the trigger's source
/// (docs/plans/convection-trigger.md). Prints the last 200 of 300 days.
#[test]
#[ignore = "a reading for docs/plans/convection-trigger.md"]
fn which_layer_closes_the_trigger() {
    for clouds in [false, true] {
        for dt in ["15min", "7.5min"] {
            let text = sea(clouds).replace("dt = \"15min\"", &format!("dt = \"{dt}\""));
            let (mut m, mut before) = (build(&text), build(&text));
            let conv = m
                .schemes
                .iter()
                .position(|s| s.name() == "simplified_betts_miller")
                .unwrap();
            let first: Vec<usize> = (0..conv).collect();
            let dts = m.settings.dt;
            let (steps, skip) = (
                (300.0 * 86400.0 / dts) as usize,
                (100.0 * 86400.0 / dts) as usize,
            );
            let mut dry = [0usize; 4];
            let mut lag = vec![[0.0f64; 3]; 24];
            let (mut since, mut wet, mut own, mut src) = (usize::MAX, 0usize, 0.0, 0.0);
            for n in 0..steps {
                before.state = m.state.clone();
                before.surface = m.surface.clone();
                before.time = m.time;
                before.sfc = m.sfc.clone();
                before.step_with(&first);
                let layer = |s: &Scm| {
                    let (mut q, mut qs) = ([0.0; 2], [0.0; 2]);
                    for k in 0..s.sigma.len() {
                        let i = match s.sigma[k] {
                            x if x >= 0.9 => 0,
                            x if x >= 0.77 => 1,
                            _ => continue,
                        };
                        q[i] += s.state.q[k] * s.dp[k];
                        let c = s.cond.as_ref().unwrap();
                        qs[i] += c.qsat(&s.planet, s.state.t[k], s.p[k]) * s.dp[k];
                    }
                    (q, qs)
                };
                let (q, qs) = layer(&before);
                let rh = [q[0] / qs[0], q[1] / qs[1]];
                before.step_with(&[conv]);
                let (after, _) = layer(&before);
                let r = m.step();
                let on = r.diag[m.diag_index("conv_active").unwrap()] > 0.0;
                if n < skip {
                    continue;
                }
                if on {
                    since = 0;
                    wet += 1;
                    own += (q[0] - after[0]) / qs[0] / dts;
                    src += (rh[0] - 0.85) / 21600.0;
                } else {
                    since = since.saturating_add(1);
                    dry[usize::from(rh[0] <= 0.85) + 2 * usize::from(rh[1] <= 0.85)] += 1;
                }
                if since < lag.len() {
                    lag[since][0] += 1.0;
                    lag[since][1] += rh[0];
                    lag[since][2] += rh[1];
                }
            }
            println!("clouds {clouds} {dt}: rain in {wet} of {} steps; dry steps: neither/lowest/upper/both layers at or below 0.85: {dry:?}", steps - skip);
            println!("  drying of the lowest layer in a rain step [1/day of saturation]: ours {:.2}, eq. 12 with 0.85 {:.3}", own / wet as f64 * 86400.0, src / wet as f64 * 86400.0);
            for (i, x) in lag.iter().enumerate().filter(|x| x.1[0] > 0.0) {
                println!(
                    "  {i:2} steps after rain: RH lowest {:.4}, upper {:.4}",
                    x[1] / x[0],
                    x[2] / x[0]
                );
            }
        }
    }
}

/// Not a test: on the unchanged model, by existing keys, what carries the sunlight that column S2 loses
/// with the trigger off (docs/plans/convection-trigger.md, section 7). Means of the last 200 of 300 days
/// over four starts 0.01 K apart, and profiles of the first start.
#[test]
#[ignore = "a reading for docs/plans/convection-trigger.md"]
fn what_carries_the_lost_sunlight() {
    let names = [
        "asr",
        "asr_cs",
        "asr_noconv",
        "olr",
        "olr_cs",
        "olr_noconv",
        "clt",
        "clt_noconv",
        "clwvi",
        "precip_conv",
        "precip_ls",
        "conv_active",
    ];
    let sigma = build(&sea(true)).sigma.clone();
    println!("{:44} {}", "", names.map(|n| format!("{n:>11}")).concat());
    for dt in ["15min", "7.5min"] {
        for (what, trigger, coef) in [
            ("as is", "", ""),
            ("T: trigger off", "bl_trigger_rh = 0.0", ""),
            ("as is, no convective cloud", "", "conv_coef = 0.0"),
            (
                "T, no convective cloud",
                "bl_trigger_rh = 0.0",
                "conv_coef = 0.0",
            ),
        ] {
            let runs: Vec<(Vec<f64>, Vec<[f64; 6]>)> = (0..4)
                .into_par_iter()
                .map(|i| {
                    let keys = format!("cre_split = true\nconv_probe = \"2h\"\n{coef}\n");
                    let text = with_keys(&sea(true), trigger)
                        .replace("dt = \"15min\"", &format!("dt = \"{dt}\""))
                        .replace(
                            "t_air = 290.0",
                            &format!("t_air = {}", 290.0 + 0.01 * i as f64),
                        )
                        .replace(
                            "scheme = \"diagnostic\"\n",
                            &format!("scheme = \"diagnostic\"\n{keys}"),
                        );
                    let mut m = build(&text);
                    let at = names.map(|n| m.diag_index(n).unwrap_or_else(|| panic!("{n}")));
                    let l = m.sigma.len();
                    let steps = (300.0 * 86400.0 / m.settings.dt) as usize;
                    let (mut sum, mut prof) = (vec![0.0; names.len()], vec![[0.0; 6]; l]);
                    for n in 0..steps {
                        let r = m.step();
                        if 3 * n < steps {
                            continue;
                        }
                        for (s, &j) in sum.iter_mut().zip(&at) {
                            *s += r.diag[j];
                        }
                        let c = &m.sfc.cloud;
                        let none = 4 * l + 2;
                        for (k, p) in prof.iter_mut().enumerate() {
                            let qs = m
                                .cond
                                .as_ref()
                                .unwrap()
                                .qsat(&m.planet, m.state.t[k], m.p[k]);
                            let x = [
                                m.state.t[k],
                                m.state.q[k] / qs,
                                c[k],
                                c[none + k],
                                1e3 * c[k] * (c[l + k] + c[2 * l + k]),
                                1e3 * c[none + k] * (c[none + l + k] + c[none + 2 * l + k]),
                            ];
                            for (a, b) in p.iter_mut().zip(x) {
                                *a += b;
                            }
                        }
                    }
                    let n = (steps - steps.div_ceil(3)) as f64;
                    sum.iter_mut().for_each(|x| *x /= n);
                    prof.iter_mut().flatten().for_each(|x| *x /= n);
                    (sum, prof)
                })
                .collect();
            let col = |j: usize| runs.iter().map(move |r| r.0[j]);
            let scale = |n: &str| match n {
                "clwvi" => 1e3,
                n if n.starts_with("precip") => 86400.0,
                _ => 1.0,
            };
            let mean = |j: usize| scale(names[j]) * col(j).sum::<f64>() / 4.0;
            let half = |j: usize| {
                let (lo, hi) = col(j).fold((f64::MAX, f64::MIN), |a, x| (a.0.min(x), a.1.max(x)));
                scale(names[j]) * (hi - lo) / 2.0
            };
            let row = |f: &dyn Fn(usize) -> f64| {
                (0..names.len())
                    .map(|j| format!("{:11.3}", f(j)))
                    .collect::<String>()
            };
            println!("{:44} {}", format!("{dt} {what}"), row(&mean));
            println!("{:44} {}", "   half range of the four starts", row(&half));
            if dt == "15min" {
                println!(
                    "   sigma      T     RH  cloud  without conv.  water [g/m2]  without conv."
                );
                for (k, p) in runs[0].1.iter().enumerate().filter(|x| sigma[x.0] > 0.1) {
                    println!(
                        "   {:.3} {:6.1} {:6.3} {:6.3} {:9.3} {:12.2} {:12.2}",
                        sigma[k], p[0], p[1], p[2], p[3], p[4], p[5]
                    );
                }
            }
        }
    }
}
