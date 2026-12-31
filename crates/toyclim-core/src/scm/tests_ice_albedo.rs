//! `[surface] ice_albedo` and `snow_albedo` (Shields et al. 2013, p. 719) in one column, under
//! the Sun and under a 3400 K star with the semi-gray scheme: energy and water conservation of
//! every scheme and the chain, bitwise equality with the absent keys when today's values are
//! written out, and the sunlight taken up at the ground.

use super::*;

const ICE: &str = include_str!("../../../../cases/scm/sea_ice.toml");
const TODAY: &str = "ice_albedo = [0.73, 0.33]\nsnow_albedo = [0.96, 0.68]";
const SHIELDS: &str = "ice_albedo = [0.67, 0.30]\nsnow_albedo = [0.80, 0.68]";

/// Sea ice at 60°N under the star; `snow` on it in kg m⁻².
fn column(star: f64, snow: f64, keys: &str) -> Scm {
    let text = ICE
        .replace("lat = 80.0", "lat = 60.0")
        .replace("t_eff = 5772.0", &format!("t_eff = {star:.1}"))
        .replace("ice_snow = 30.0", &format!("ice_snow = {snow:.1}\n{keys}"))
        .replace("scheme = \"gray\"", "scheme = \"semigray\"")
        .replace("latitude_dependence = true\n", "");
    Scm::from_config(&Config::parse(&text).unwrap()).unwrap()
}

/// Two days, each scheme alone and then the chain; returns the state's bits.
fn run(s: &mut Scm, what: &str) -> Vec<u64> {
    for step in 0..96 {
        for i in 0..=s.schemes.len() {
            let r = if i < s.schemes.len() {
                s.step_with(&[i])
            } else {
                s.step()
            };
            assert!(
                r.energy_residual.abs() < 1e-6 && r.water_residual.abs() < 1e-9,
                "{what} step {step} scheme {i}: energy {:.3e} W/m2, water {:.3e} kg/m2/s",
                r.energy_residual,
                r.water_residual
            );
        }
    }
    let f = &s.surface;
    let surface = [f.ice_h[0], f.ice_snow[0], f.ice_ts[0], f.t_ml[0]];
    let air = s.state.t.iter().chain(&s.state.q).chain(&s.state.u);
    air.chain(&surface).map(|x| x.to_bits()).collect()
}

#[test]
fn conserves_and_todays_values_give_todays_bits() {
    for star in [5772.0, 3400.0] {
        for snow in [0.0, 30.0] {
            let what = format!("{star} K, snow {snow}");
            let off = run(&mut column(star, snow, ""), &what);
            let same = run(&mut column(star, snow, TODAY), &what);
            assert_eq!(off, same, "{what}: today's values written out");
            let mut paper = column(star, snow, SHIELDS);
            assert_ne!(off, run(&mut paper, &what), "{what}: the keys act");
        }
    }
}

/// The ground's albedo is the paper's two values weighted with the star's own share of visible
/// light, bare and under deep snow, and today's values with the keys off.
#[test]
fn albedo_follows_the_star() {
    let ground = |star: f64, snow: f64, keys: &str| {
        let s = column(star, snow, keys);
        let vis = s.surface.params.albedo.visible_fraction;
        let mut t = Vec::new();
        s.surface.tiles_at(0, 1800.0, &mut t);
        assert_eq!(t.len(), 1, "only ice");
        (t[0].albedo, t[0].albedo_bands, vis)
    };
    for star in [5772.0, 3400.0] {
        let (a, b, vis) = ground(star, 0.0, SHIELDS);
        assert_eq!(b, [0.67, 0.30]);
        assert!((a - (vis * 0.67 + (1.0 - vis) * 0.30)).abs() < 1e-14);
        assert_eq!(ground(star, 0.0, "").1, [0.73, 0.33]);
        let (_, b, _) = ground(star, 1e6, SHIELDS);
        assert!(
            (b[0] - 0.80).abs() < 1e-5 && (b[1] - 0.68).abs() < 1e-5,
            "{b:?}"
        );
    }
    let gain = |star| ground(star, 1e6, "").0 - ground(star, 1e6, SHIELDS).0;
    assert!(gain(5772.0) > 3.0 * gain(3400.0), "mostly visible light");
}
