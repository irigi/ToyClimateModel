//! Row 10 of docs/plans/showers-design.md on the globe: a restart in the middle with design A on, the
//! remembered rain in the restart. Cut after the first step (a forward one) and in the leapfrog.
use super::*;
use crate::config::Config;

const CASE: &str = r#"
schema = 2
model = "primitive"
truncation = 21
levels = "L26"
dt = "15min"
length = "4day"
output_every = "4day"
initial_condition = { case = "jw06", perturbed = true }
[orbit]
semi_major_axis = 1.0
eccentricity = 0.0
obliquity = 0.0
spin = "free"
[star]
t_eff = 5772.0
luminosity = 1.0
mass = 1.0
[planet]
preset = "earth"
[moisture]
condensable = "water"
initial = "tj16"
[radiation]
scheme = "semigray"
[boundary_layer]
scheme = "kprofile"
[convection]
scheme = "sbm"
bl_trigger_rh = 0.0
deep_closure = "lengthen_tau_q"
cloud_top = "most_buoyancy"
[clouds]
scheme = "diagnostic"
conv_rain_memory = "3h"
[surface]
geography = "aquaplanet"
"#;

#[test]
fn design_a_restarts_bit_for_bit() {
    let mk = || from_config(&Config::parse(CASE).unwrap()).unwrap();
    for cut in [1, 24] {
        let mut a = mk();
        for _ in 0..cut {
            a.step();
        }
        let (arrays, scalars) = a.restart_state();
        let mut b = mk();
        b.load_restart_state(&arrays, &scalars).unwrap();
        let l = a.levels.nlev;
        let (len, slots) = a.physics.memory_layout();
        assert_eq!(len, 5 * l);
        let shown = a.output_field_names();
        assert!(shown.contains(&"cl") && !shown.contains(&"cl_split"));
        let rain = |m: &Primitive| -> f64 {
            (m.physics.memory().chunks(slots))
                .flat_map(|c| &c[4 * l..5 * l])
                .map(|&x| x as f64)
                .sum()
        };
        assert!(rain(&a) > 0.0, "nothing remembered after {cut} steps");
        for _ in 0..12 {
            a.step();
            b.step();
        }
        let bits = |s: &PeState| -> Vec<u64> {
            (s.tmp.as_slice().iter().chain(s.lnps.iter()))
                .flat_map(|c| [c.re.to_bits() as u64, c.im.to_bits() as u64])
                .collect()
        };
        assert_eq!(bits(&a.curr), bits(&b.curr), "cut after {cut} steps");
        assert_eq!(bits(&a.prev), bits(&b.prev), "cut after {cut} steps");
        assert_eq!(a.physics.memory(), b.physics.memory());
        // a restart of a run without the memory: the rain starts at nothing, the clouds are kept
        let mut c = mk();
        let old: Vec<Real> = (a.physics.memory().chunks(slots))
            .flat_map(|c| c[..3 * l].to_vec())
            .collect();
        c.physics.set_memory(&old).unwrap();
        assert_eq!(rain(&c), 0.0);
        assert_eq!(c.physics.memory()[..3 * l], a.physics.memory()[..3 * l]);
    }
}
