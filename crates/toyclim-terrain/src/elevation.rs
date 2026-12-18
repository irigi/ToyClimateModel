//! Elevation of the plate history (P10 G1a; sources in `docs/papers/g1a.md`): sea-floor depth from
//! its age (Parsons & Sclater 1977), continents by Airy isostasy, and the sea level that holds a
//! conserved ocean volume. Moved unchanged in value from the first G1a module (PR #45).

/// Age \[Myr\] at which the two depth relations of Parsons & Sclater (1977) are equal; the depth
/// switches from eq. (21) to eq. (22) there (an implementation choice, `docs/papers/g1a.md`).
pub const DEPTH_SWITCH_MYR: f64 = 26.268_197_500_085_876;

/// Sea-floor depth below the sea surface \[m\] at age `t` \[Myr\]: Parsons & Sclater (1977,
/// J. Geophys. Res. 82, 803), p. 819, eq. (21) d = 2500 + 350 √t m (0 < t < 70 Myr) and eq. (22)
/// d = 6400 − 3200 e^{−t/62.8} m (t > 20 Myr), switching where they are equal.
pub fn depth_age(t: f64) -> f64 {
    let t = t.max(0.0);
    if t < DEPTH_SWITCH_MYR {
        2500.0 + 350.0 * t.sqrt()
    } else {
        6400.0 - 3200.0 * (-t / 62.8).exp()
    }
}

/// Thickness given to new oceanic crust \[m\]: the mean igneous oceanic crust away from fracture
/// zones and hotspots, 7.1 ± 0.8 km (White, McKenzie & O'Nions 1992, J. Geophys. Res. 97, 19683,
/// abstract; `docs/papers/g1a.md`).
pub const NEW_OCEAN_CRUST_THICKNESS: f64 = 7100.0;

/// Mantle and sea-water density \[kg m⁻³\]: the values of Stein & Stein (1992, Nature 359, 123,
/// p. 125), kept from Parsons & Sclater's plate model.
pub const RHO_MANTLE: f64 = 3330.0;
pub const RHO_WATER: f64 = 1000.0;
/// Mean density of the continental crust \[kg m⁻³\] (Christensen & Mooney 1995, J. Geophys. Res.
/// 100, 9761, abstract and p. 9778).
pub const RHO_CONTINENTAL_CRUST: f64 = 2830.0;
/// Density of oceanic crust \[kg m⁻³\]: 2.8 g cm⁻³ as in White et al. (1992), Fig. 8 caption
/// (d = 2.8 d_m / 3.3 + d_w / 3.3).
pub const RHO_OCEANIC_CRUST: f64 = 2800.0;
/// Water depth of the reference ocean column of the Airy balance \[m\]: old sea floor, the
/// asymptote of [`depth_age`] (Parsons & Sclater 1977 eq. 22). An assumption, stated in
/// `docs/papers/g1a.md`: continental lithosphere is old and cold, so its column is balanced
/// against old oceanic lithosphere rather than the hot ridge.
pub const REFERENCE_OCEAN_DEPTH: f64 = 6400.0;

/// Elevation \[m\] above the datum (the sea surface the depth–age law refers to) of continental
/// crust `thickness` \[m\] thick, by Airy isostasy: equal pressure at a compensation depth with
/// the reference ocean column (water [`REFERENCE_OCEAN_DEPTH`], oceanic crust
/// [`NEW_OCEAN_CRUST_THICKNESS`], mantle below). Hydrostatic balance, no fitted constant:
/// e = h (1 − ρ_c/ρ_m) − d_ref (1 − ρ_w/ρ_m) − h_o (1 − ρ_o/ρ_m).
pub fn continental_elevation(thickness: f64) -> f64 {
    thickness * (1.0 - RHO_CONTINENTAL_CRUST / RHO_MANTLE)
        - REFERENCE_OCEAN_DEPTH * (1.0 - RHO_WATER / RHO_MANTLE)
        - NEW_OCEAN_CRUST_THICKNESS * (1.0 - RHO_OCEANIC_CRUST / RHO_MANTLE)
}

/// Elevation \[m\] above the datum of sea floor of age `t` \[Myr\] whose crust is `thickness` \[m\]
/// thick (design 6): the depth–age law, raised by Airy isostasy of the crust beyond 7.1 km (arc magma,
/// plume crust) against water, (h − 7.1 km)(ρ_m − ρ_o)/(ρ_m − ρ_w); a part above the datum displaces no
/// water and stands by (ρ_m − ρ_w)/ρ_m of that. New crust 7.1 km thick is exactly the depth–age law.
pub fn ocean_elevation(t: f64, thickness: f64) -> f64 {
    let extra = (thickness - NEW_OCEAN_CRUST_THICKNESS).max(0.0);
    let e = -depth_age(t) + extra * (RHO_MANTLE - RHO_OCEANIC_CRUST) / (RHO_MANTLE - RHO_WATER);
    if e > 0.0 {
        e * (RHO_MANTLE - RHO_WATER) / RHO_MANTLE
    } else {
        e
    }
}

/// Crust thickness \[m\] at which sea floor of age `t` \[Myr\] stands at `e` \[m above the datum\]: the
/// inverse of [`ocean_elevation`] (at least 7.1 km).
pub fn ocean_thickness_at(t: f64, e: f64) -> f64 {
    let wet = if e > 0.0 {
        e * RHO_MANTLE / (RHO_MANTLE - RHO_WATER)
    } else {
        e
    };
    NEW_OCEAN_CRUST_THICKNESS
        + ((wet + depth_age(t)) * (RHO_MANTLE - RHO_WATER) / (RHO_MANTLE - RHO_OCEANIC_CRUST))
            .max(0.0)
}

/// Sea level \[m above the datum\] at which cells of heights `z` \[m\] and areas `area` hold
/// `volume` \[sr·m\] of water below it: the root of Σ area · max(0, s − z) = volume, exact on the
/// piecewise-linear curve (cells sorted by height, ties by index).
pub fn sea_level(z: &[f64], area: &[f64], volume: f64) -> f64 {
    let mut idx: Vec<usize> = (0..z.len()).collect();
    idx.sort_by(|&a, &b| z[a].total_cmp(&z[b]).then(a.cmp(&b)));
    let (mut a_sum, mut az_sum) = (0.0, 0.0);
    for (n, &i) in idx.iter().enumerate() {
        a_sum += area[i];
        az_sum += area[i] * z[i];
        // water held at the next cell's height (or without bound past the last)
        let next = idx.get(n + 1).map_or(f64::INFINITY, |&j| z[j]);
        if a_sum * next - az_sum >= volume {
            return (volume + az_sum) / a_sum;
        }
    }
    f64::INFINITY
}

/// The ocean volume \[sr·m\] that gives cells of heights `z` \[m above the datum\] and areas `area`
/// the land fraction `f` (plan §5.4, acceptance row 2: solved once for the final moment), and the
/// land fraction it gives. Cells of equal height are flooded together, so only some fractions can be
/// reached (a plateau of sea floor of one age floods all at once); the nearest reachable one to `f`
/// is used (owner, question 101; ties: the lower), with the sea level halfway between the lowest
/// land height and the highest flooded one. The lowest group of cells is always sea. Cells with a height that is not finite are left out.
pub fn ocean_volume_for_land_fraction(z: &[f64], area: &[f64], f: f64) -> (f64, f64) {
    let total: f64 = area.iter().sum();
    let mut idx: Vec<usize> = (0..z.len()).filter(|&i| z[i].is_finite()).collect();
    idx.sort_by(|&a, &b| z[b].total_cmp(&z[a]).then(a.cmp(&b)));
    // the reachable fractions: land above the first n cells, at the ends of the groups of equal height
    let mut best = (f.abs(), 0usize, 0.0);
    let mut land = 0.0;
    for (n, &i) in idx.iter().enumerate() {
        land += area[i];
        let end = idx.get(n + 1).is_none_or(|&j| z[j] != z[i]);
        // all land is not offered: a volume of 0 puts the sea level on the lowest cells, which
        // then count as sea (elevation 0)
        if end && n + 1 < idx.len() {
            let d = (land / total - f).abs();
            if d < best.0 {
                best = (d, n + 1, land / total);
            }
        }
    }
    let (_, m, reached) = best;
    let s = match (m, idx.get(m)) {
        (0, _) => z[idx[0]] + 1.0,
        (_, Some(&j)) => 0.5 * (z[idx[m - 1]] + z[j]),
        (_, None) => z[idx[m - 1]] - 1.0,
    };
    let volume = z
        .iter()
        .zip(area)
        .filter(|(z, _)| z.is_finite())
        .map(|(z, a)| a * (s - z).max(0.0))
        .sum();
    (volume, reached)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// d(0) = 2500 m, d(16) = 3900 m (eq. 21), d(100) = 6400 − 3200 e^{−100/62.8} (eq. 22),
    /// continuous at the switch to 1e-9 m, increasing.
    /// Review of PR C: the target 1 (all land) gives the largest fraction a sea level can show,
    /// with the lowest cells as sea, and the moment shows the fraction reported.
    #[test]
    fn all_land_is_not_reported() {
        let z = [-10.0, -10.0, 5.0, 7.0, 7.0, 9.0];
        let area = [1.0; 6];
        for (f, want) in [
            (1.0, 4.0 / 6.0),
            (0.9, 4.0 / 6.0),
            (0.0, 0.0),
            (0.4, 3.0 / 6.0),
        ] {
            let (v, reached) = ocean_volume_for_land_fraction(&z, &area, f);
            let s = sea_level(&z, &area, v);
            let land = z.iter().filter(|&&z| z - s > 0.0).count() as f64 / 6.0;
            assert!((reached - want).abs() < 1e-12, "{f}: {reached} vs {want}");
            assert!(
                (land - reached).abs() < 1e-12,
                "{f}: shown {land}, reported {reached}"
            );
        }
    }

    #[test]
    fn depth_age_law() {
        assert_eq!(depth_age(0.0), 2500.0);
        assert!((depth_age(16.0) - 3900.0).abs() < 1e-9);
        assert!((depth_age(100.0) - (6400.0 - 3200.0 * (-100.0f64 / 62.8).exp())).abs() < 1e-9);
        let t = DEPTH_SWITCH_MYR;
        assert!((depth_age(t - 1e-9) - depth_age(t + 1e-9)).abs() < 1e-6);
        let mut last = -1.0;
        for i in 0..3000 {
            let d = depth_age(0.1 * i as f64);
            assert!(d > last);
            last = d;
        }
    }

    /// For continental crust 20, 35, 41.1 and 60 km thick, the pressure at a compensation depth of
    /// 100 km below the datum, summed layer by layer, equals that of the reference ocean column
    /// (water to the reference depth, oceanic crust, mantle) to 1e-6 relative.
    #[test]
    fn airy_balance() {
        let g = 9.81;
        let d = 100_000.0;
        let p_ocean = g
            * (RHO_WATER * REFERENCE_OCEAN_DEPTH
                + RHO_OCEANIC_CRUST * NEW_OCEAN_CRUST_THICKNESS
                + RHO_MANTLE * (d - REFERENCE_OCEAN_DEPTH - NEW_OCEAN_CRUST_THICKNESS));
        for h in [20_000.0, 35_000.0, 41_100.0, 60_000.0] {
            let e = continental_elevation(h);
            // crust from +e down to e - h, mantle from there to -d
            let p_cont = g * (RHO_CONTINENTAL_CRUST * h + RHO_MANTLE * (d + e - h));
            assert!(
                ((p_cont - p_ocean) / p_ocean).abs() < 1e-6,
                "{h}: {p_cont} vs {p_ocean}"
            );
            eprintln!("airy: crust {h} m -> elevation {e:.1} m above the datum");
        }
    }
}
