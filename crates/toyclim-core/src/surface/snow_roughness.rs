//! Smooth snow on land without trees (`[boundary_layer] snow_roughness = "smooth"`, off by
//! default; docs/plans/snow-smooth-option.md).
//!
//! On the part of the land without trees ln z₀ = f_s ln min(z₀_snow, z₀_ground) +
//! (1 − f_s) ln z₀_ground, with f_s = S/(S + S_c), the snow cover of the albedo, and z₀_snow the
//! roughness of sea ice and snow (`z0_ice`, SPEC.md §9.4.2). The part with trees keeps its
//! roughness; the parts are joined by logarithms weighted by area, as in
//! [`super::vegetation`]. Over patchy ground the logarithms give somewhat too little exchange (a
//! convention, not a measured law). z₀ₕ stays `z0h_ratio` × z₀.
//!
//! Trees: the tree cover of the vegetation scheme, else a map, else none. Without snow, and
//! where trees cover all the land, the ground's own number is returned as it is, bit for bit.

/// The option's data: the two lengths of the boundary layer and the tree cover.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct SnowRoughness {
    /// Roughness of snow \[m\].
    pub z0_snow: f64,
    /// Default land roughness \[m\], for the cells whose `land_z0` is 0.
    pub z0_land: f64,
    /// Share of the land covered by trees, one value per point; empty = no trees anywhere.
    /// Not used with the vegetation scheme.
    pub trees: Vec<f64>,
}

impl SnowRoughness {
    /// Σ wᵢ (ln z₀ᵢ with snow − ln z₀ᵢ) over the ground types without trees (area share,
    /// roughness), for ground snow cover `cover`; 0 where nothing changes.
    fn change(&self, cover: f64, open: &[(f64, f64)]) -> f64 {
        open.iter()
            .map(|&(w, z0)| w * cover * (self.z0_snow.min(z0) / z0).ln())
            .sum()
    }

    /// Roughness of land of roughness `z0` (all types together) whose treeless types are `open`.
    pub fn apply(&self, z0: f64, cover: f64, open: &[(f64, f64)]) -> f64 {
        let d = self.change(cover, open);
        if d == 0.0 {
            z0
        } else {
            z0 * d.exp()
        }
    }

    /// Without the vegetation scheme: point `p` with roughness `land_z0` (0 = the default).
    pub fn bare_land(&self, p: usize, land_z0: f64, cover: f64) -> f64 {
        let ground = if land_z0 > 0.0 { land_z0 } else { self.z0_land };
        let open = 1.0 - self.trees.get(p).copied().unwrap_or(0.0);
        let z0 = self.apply(ground, cover, &[(open, ground)]);
        if z0 == ground {
            land_z0
        } else {
            z0
        }
    }
}

/// Read a tree-cover map: `.npy`, `[nlat, nlon]` on the model grid, north to south, 0 to 1.
pub fn read_trees(path: &str, nlat: usize, nlon: usize) -> Result<Vec<f64>, String> {
    let file = std::path::Path::new(path);
    let (d, shape) = crate::io::npy::read::<f32>(file)
        .map(|(d, s)| (d.iter().map(|&x| f64::from(x)).collect::<Vec<_>>(), s))
        .or_else(|_| crate::io::npy::read::<f64>(file))
        .map_err(|e| format!("[surface.land] forest {path}: {e}"))?;
    if shape != [nlat, nlon] {
        return Err(format!(
            "[surface.land] forest {path}: shape {shape:?}, expected [{nlat}, {nlon}]"
        ));
    }
    if d.iter().any(|x| !(0.0..=1.0).contains(x)) {
        return Err(format!(
            "[surface.land] forest {path}: the share of trees must lie in [0, 1] everywhere"
        ));
    }
    Ok(d)
}

/// What a run without a tree cover says of itself (log and run health).
pub const NO_TREES: &str = "no tree cover given: all snow on land is smooth";

#[cfg(test)]
mod tests;
