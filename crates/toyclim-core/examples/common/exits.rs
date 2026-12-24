//! Which exit the convection takes in a step of the single column (docs/plans/convection-switch-test.md,
//! section 2). Nothing of the scheme is copied: the state that enters the convection is given to the same
//! scheme with its switches off, and what then acts tells the exit. Shared by `examples/bomex.rs` and
//! `src/scm/tests_convection_switch.rs`; `Config`, `Scm` and `ScmRecord` come from the file that includes it.

use super::{Config, Scm, ScmRecord};

/// The exits, by the number [`Asker::exit`] returns.
pub const EXITS: [&str; 6] = [
    "no buoyancy",
    "no rain",
    "mixed",
    "no warming",
    "trigger",
    "deep",
];

/// The case with `keys` (lines) added to its `[convection]` table.
pub fn with_keys(case: &str, keys: &str) -> String {
    let line = "scheme = \"sbm\"\n";
    assert_eq!(case.matches(line).count(), 1, "one line {line:?} expected");
    case.replace(line, &format!("{line}{keys}\n"))
}

pub struct Asker {
    /// The run's own column up to the convection; the scheme without trigger and warming
    /// condition; the scheme without trigger.
    before: Scm,
    dry: Scm,
    warm: Scm,
    first: Vec<usize>,
    conv: usize,
    cape: f64,
    dries: bool,
    warms: bool,
}

fn copy(from: &Scm, to: &mut Scm) {
    to.state = from.state.clone();
    to.surface = from.surface.clone();
    to.time = from.time;
}

impl Asker {
    /// For a run of `case` with `keys` in `[convection]`; `case` itself must name none of the switches.
    pub fn new(case: &str, keys: &str) -> Self {
        for k in ["bl_trigger_rh", "deep_requires_pt", "shallow =", "release"] {
            assert!(!case.contains(k), "the case itself sets {k}");
        }
        for line in keys.lines().map(str::trim).filter(|l| !l.is_empty()) {
            let known = line.starts_with("bl_trigger_rh") || line.starts_with("shallow");
            assert!(known, "{line:?}: the asked schemes would not know it");
        }
        let build = |k: &str| {
            let cfg = Config::parse(&with_keys(case, k)).expect("case");
            Scm::from_config(&cfg).expect("column")
        };
        let before = build(keys);
        let conv = before
            .schemes
            .iter()
            .position(|s| s.name() == "simplified_betts_miller")
            .expect("convection");
        Asker {
            dry: build("bl_trigger_rh = 0.0\ndeep_requires_pt = false"),
            warm: build("bl_trigger_rh = 0.0\ndeep_requires_pt = true"),
            before,
            first: (0..conv).collect(),
            conv,
            cape: 0.0,
            dries: false,
            warms: false,
        }
    }

    fn diag(&self, r: &ScmRecord, name: &str) -> f64 {
        r.diag[self.before.diag_index(name).expect("diagnostic")]
    }

    /// Asks about the step `run` is about to take; `run` is not changed. `memory` hands over what
    /// the schemes keep between steps besides the public state (the clouds the radiation sees).
    pub fn look(&mut self, run: &Scm, memory: impl FnOnce(&mut Scm)) {
        copy(run, &mut self.before);
        memory(&mut self.before);
        self.before.step_with(&self.first);
        copy(&self.before, &mut self.dry);
        copy(&self.before, &mut self.warm);
        let a = self.dry.step_with(&[self.conv]);
        let b = self.warm.step_with(&[self.conv]);
        self.cape = self.diag(&a, "cape");
        self.dries = self.diag(&a, "conv_active") > 0.0;
        self.warms = self.diag(&b, "conv_active") > 0.0;
    }

    /// The exit of the step just taken, from its record. Stops if the asked scheme and the run disagree.
    pub fn exit(&self, r: &ScmRecord) -> usize {
        let cape = self.diag(r, "cape");
        assert_eq!(cape, self.cape, "the asked scheme saw another state");
        let deep = self.diag(r, "conv_active") > 0.0;
        let mixed = self.diag(r, "conv_shallow") > 0.0;
        let exit = if cape <= 0.0 {
            0
        } else if !self.dries {
            1 + usize::from(mixed)
        } else if !self.warms {
            3
        } else if !deep {
            4
        } else {
            5
        };
        assert_eq!(deep, exit == 5, "raining convection at exit {exit}");
        assert_eq!(mixed, exit == 2, "mixing at exit {exit}");
        exit
    }
}
