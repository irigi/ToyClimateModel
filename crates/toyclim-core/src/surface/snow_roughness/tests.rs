//! The parts of the pass rule of docs/plans/snow-smooth-option.md (section 3) that need no
//! column: A1, A2, B3, B5 and the check that Earth cases name their trees.

use super::*;
use crate::physics::surface_flux::{coefficients, ExchangeParams};
use crate::surface::vegetation::{cover::Cover, VegetationParams};
use crate::surface::{Surface, SurfaceParams};

fn option(trees: Vec<f64>) -> SnowRoughness {
    let e = ExchangeParams::default();
    SnowRoughness {
        z0_snow: e.z0_ice,
        z0_land: e.z0_land,
        trees,
    }
}

/// A1: neutral coefficients at 10 m over full snow cover without trees. C_D between fresh snow
/// (Gromke et al. 2011, 0.24 mm) and CLM5 (2.4 mm); C_H within 15 % of ECMWF (1.3 / 0.13 mm)
/// and of Miller et al. 2017 (0.38 / 0.1 mm).
#[test]
fn neutral_coefficients_lie_among_the_sources() {
    let z0 = option(vec![]).bare_land(0, 0.0, 1.0);
    let ratio = ExchangeParams::default().z0h_ratio;
    let (cd, ch) = coefficients(10.0, z0, ratio * z0, 0.0);
    let of = |m: f64, h: f64| coefficients(10.0, m, h, 0.0);
    let (low, high) = (of(2.4e-4, 2.4e-4).0, of(2.4e-3, 2.4e-3).0);
    let (ifs, miller) = (of(1.3e-3, 1.3e-4).1, of(3.8e-4, 1e-4).1);
    eprintln!(
        "A1: C_D {:.3e} in {low:.3e}..{high:.3e}; C_H {ch:.3e}: {:+.1} % of ECMWF, {:+.1} % of Miller",
        cd,
        100.0 * (ch / ifs - 1.0),
        100.0 * (ch / miller - 1.0)
    );
    assert!(cd > low && cd < high);
    assert!((ch / ifs - 1.0).abs() <= 0.15 && (ch / miller - 1.0).abs() <= 0.15);
}

/// A2: C_D and C_H with 1 / 0.1 mm against values worked outside the code from Louis (1979):
/// (z \[m\], Ri, C_D, C_H).
#[test]
#[allow(clippy::excessive_precision)]
fn coefficients_match_values_worked_by_hand() {
    let table = [
        (10.0, -1.0, 3.1417623968628444e-03, 2.8731426781336282e-03),
        (10.0, -0.1, 2.2304556924165144e-03, 1.8660302353570531e-03),
        (10.0, 0.0, 1.8861169701161393e-03, 1.5088935760929117e-03),
        (10.0, 0.05, 1.2366155617145923e-03, 9.8929244937167411e-04),
        (10.0, 0.1, 8.7283861822210168e-04, 6.9827089457768143e-04),
        (10.0, 0.3, 3.2473906615177757e-04, 2.5979125292142208e-04),
        (10.0, 1.0, 5.8052230536046144e-05, 4.6441784428836921e-05),
        (60.0, -1.0, 1.8500419955110440e-03, 1.6928367914007488e-03),
        (60.0, -0.1, 1.4747883747286781e-03, 1.2614612796006510e-03),
        (60.0, 0.0, 1.3218093487400034e-03, 1.0930494406894416e-03),
        (60.0, 0.05, 8.6663236489042820e-04, 7.1664799664930838e-04),
        (60.0, 0.1, 6.1169390010643878e-04, 5.0583064495786096e-04),
        (60.0, 0.3, 2.2758033586542988e-04, 1.8819397749512604e-04),
        (60.0, 1.0, 4.0683574907356215e-05, 3.3642642064925865e-05),
    ];
    let z0 = option(vec![]).bare_land(0, 0.0, 1.0);
    let mut worst = 0.0f64;
    for (z, ri, cd, ch) in table {
        let (a, b) = coefficients(z, z0, ExchangeParams::default().z0h_ratio * z0, ri);
        worst = worst.max((a / cd - 1.0).abs()).max((b / ch - 1.0).abs());
    }
    eprintln!("A2: largest relative error {worst:.1e}");
    assert!(worst <= 1e-12);
}

/// B3: the roughness never rises with the snow cover and never exceeds the ground's; full cover
/// without trees gives the snow's 1 mm; no snow or all trees give the ground's own bits.
#[test]
fn snow_only_smooths() {
    for ground in [0.1, 0.02, 0.004, 0.0005] {
        for trees in [0.0, 0.3, 1.0] {
            let r = option(vec![trees]);
            let mut last = f64::INFINITY;
            for i in 0..=1000 {
                let z0 = r.bare_land(0, ground, f64::from(i) / 1000.0);
                assert!(z0 <= last && z0 <= ground && z0 > 0.0);
                last = z0;
                if i == 0 || trees == 1.0 || ground < r.z0_snow {
                    assert_eq!(z0.to_bits(), ground.to_bits());
                }
            }
            if trees == 0.0 && ground >= 1e-3 {
                assert!((last / 1e-3 - 1.0).abs() <= 1e-12, "{last}");
            }
        }
    }
    // the default ground (0 in `land_z0`) stays 0 where the snow changes nothing
    let r = option(vec![1.0]);
    assert_eq!(r.bare_land(0, 0.0, 1.0).to_bits(), 0.0f64.to_bits());
    assert_eq!(option(vec![]).bare_land(0, 0.0, 0.0).to_bits(), 0);
}

/// B5: the same tree cover from the map and from the vegetation scheme gives the same number
/// when the types without trees share one roughness and the trees have the land's.
#[test]
fn map_and_vegetation_agree() {
    let mut worst = 0.0f64;
    for trees in [0.0, 0.25, 0.7, 1.0] {
        for snow in [0.0, 0.5, 8.8, 60.0, 900.0] {
            let build = |map: Vec<f64>| {
                let mut s = Surface::aquaplanet(SurfaceParams::default(), vec![260.0]);
                s.set_land(&[1.0], 0.5);
                s.snow[0] = snow;
                s.snow_roughness = Some(option(map));
                s
            };
            let by_map = build(vec![trees]);
            let mut by_scheme = build(vec![]);
            let params = VegetationParams {
                z0_tree: 0.1,
                z0_grass: 0.1,
                z0_bare: 0.1,
                ..VegetationParams::default()
            };
            let mut v = crate::surface::vegetation::Vegetation::new(params, 1);
            v.set(0, trees, trees + 0.5 * (1.0 - trees));
            by_scheme.vegetation = Some(v);
            let z0 = |s: &Surface| {
                let fs = snow / (snow + s.params.albedo.snow_cover_land);
                let z = s.land_albedo_z0(0, [0.8, 0.6], fs).1;
                if z > 0.0 {
                    z
                } else {
                    0.1
                }
            };
            worst = worst.max((z0(&by_map) / z0(&by_scheme) - 1.0).abs());
        }
    }
    eprintln!("B5: map against scheme, largest relative difference {worst:.1e}");
    assert!(worst <= 1e-12);
}

/// Grass and bare ground each get the snow rule from their own roughness, with weights by area.
#[test]
fn each_ground_type_has_its_own_rule() {
    let p = VegetationParams::default();
    let c = Cover::from_state(0.2, 0.7);
    let open = [(c.grass, p.z0_grass), (c.bare, p.z0_bare)];
    let fs = 0.6;
    let ln = c.tree * p.z0_tree.ln()
        + c.grass * (fs * 1e-3f64.ln() + (1.0 - fs) * p.z0_grass.ln())
        + c.bare * (fs * 1e-3f64.ln() + (1.0 - fs) * p.z0_bare.ln());
    let z0 = option(vec![]).apply(p.roughness(&c), fs, &open);
    assert!((z0 / ln.exp() - 1.0).abs() < 1e-12);
}

/// B5: a map of the wrong shape or outside 0 to 1 (not-a-number included) is refused.
#[test]
fn bad_maps_are_refused() {
    let dir = std::env::temp_dir().join(format!("toyclim_trees_{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let file = dir.join("trees.npy");
    let path = file.to_str().unwrap();
    let write = |d: &[f64], shape: &[usize]| crate::io::npy::write(&file, d, shape).unwrap();
    write(&[0.0, 0.5, 1.0, 0.25, 0.0, 0.0], &[2, 3]);
    assert_eq!(read_trees(path, 2, 3).unwrap()[3], 0.25);
    assert!(read_trees(path, 3, 2).is_err());
    for bad in [-0.1, 1.1, f64::NAN] {
        write(&[0.0, 0.5, bad, 0.25, 0.0, 0.0], &[2, 3]);
        assert!(read_trees(path, 2, 3).is_err(), "{bad}");
    }
    assert!(read_trees(dir.join("absent.npy").to_str().unwrap(), 2, 3).is_err());
    std::fs::remove_dir_all(&dir).unwrap();
}

/// Question 281: a case on Earth's map that switches the option on says where the trees are.
#[test]
fn earth_cases_name_their_trees() {
    fn visit(dir: &std::path::Path, found: &mut usize) {
        for e in std::fs::read_dir(dir).unwrap() {
            let p = e.unwrap().path();
            if p.is_dir() {
                visit(&p, found);
            } else if p.extension().is_some_and(|x| x == "toml") {
                let Ok(t) = std::fs::read_to_string(&p).unwrap().parse::<toml::Table>() else {
                    continue;
                };
                *found += 1;
                assert!(says_where_trees_are(&t), "{}: no tree cover", p.display());
            }
        }
    }
    let mut found = 0;
    visit(
        &std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../cases"),
        &mut found,
    );
    assert!(found > 100);
    let case = |extra: &str| -> toml::Table {
        format!(
            "[surface]\ngeography = \"reference/derived/earth_heightmap.npy\"\n\
             [boundary_layer]\nsnow_roughness = \"smooth\"\n{extra}"
        )
        .parse()
        .unwrap()
    };
    assert!(!says_where_trees_are(&case("")));
    assert!(says_where_trees_are(&case(
        "[surface.land]\nforest = \"f.npy\""
    )));
    assert!(says_where_trees_are(&case(
        "[vegetation]\nmode = \"prognostic\""
    )));
}

fn says_where_trees_are(t: &toml::Table) -> bool {
    let get = |path: &[&str]| {
        let mut v = t.get(path[0])?;
        for k in &path[1..] {
            v = v.get(k)?;
        }
        v.as_str()
    };
    let earth = get(&["surface", "geography"]).is_some_and(|g| g.contains("earth"));
    let smooth = get(&["boundary_layer", "snow_roughness"]) == Some("smooth");
    !(earth && smooth)
        || get(&["surface", "land", "forest"]).is_some()
        || get(&["vegetation", "mode"]) == Some("prognostic")
}
