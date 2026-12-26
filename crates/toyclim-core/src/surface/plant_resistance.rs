//! Resistance of plants to evaporation (`[surface.land] plant_resistance = "constant"`, off by
//! default; docs/plans/plant-resistance.md). **Its column stage is not passed** (row F2, the step
//! length at 1 h); untested with time steps above 20 min.
//!
//! Milly & Shmakin (2002a, J. Hydrometeorol. 3, 283–299), p. 287, eq. (25), for ground without snow:
//! E = ρ/(r_a + r_s) (q_sat(T_s) − q_a) min(W/(0.75 W_max), 1), the bucket of Manabe with a bulk
//! stomatal resistance r_s in series with that of the air, r_a = 1/(C_E|V|). Here one more factor on
//! Manabe's β, weighted by the plant cover c of the land (the weighting is ours; the paper counts a
//! cell as fully covered, p. 290):
//!
//! β_plants = β (1 − c y),  y = r_s C_E|V| / (1 + r_s C_E|V|).
//!
//! - r_s = 67 s m⁻¹: one value for all plants, fitted there to the runoff of 22 river basins (Milly &
//!   Shmakin 2002b, J. Hydrometeorol. 3, 301–310, p. 305). We take it at 1013.25 hPa (our choice of
//!   the reference pressure; Earth's covered land then has 62 s m⁻¹ in the mean) and let it grow with
//!   the surface pressure, since vapour leaves the pores by diffusion (CLM5 technical note, section
//!   9.3: r \[s m⁻¹\] = r_mol p/(R θ)). Not in the form: other gases, the temperature, CO₂, light,
//!   season.
//! - The snow-covered part keeps β = 1 (eq. 24). Dew and frost are not braked, a departure from eq.
//!   (25) read literally: water settling on leaves does not pass their pores.

use super::Tile;

/// r_s \[s m⁻¹\] at [`REFERENCE_PRESSURE`] (Milly & Shmakin 2002b, p. 305).
pub const STOMATAL_RESISTANCE: f64 = 67.0;
/// \[Pa\] at which [`STOMATAL_RESISTANCE`] is taken to hold (ours).
pub const REFERENCE_PRESSURE: f64 = 101_325.0;

/// Longest time step \[s\] of the column tests.
pub const LONGEST_TESTED_STEP: f64 = 1200.0;

/// Say what the column stage left open, for the time step `dt` \[s\].
pub fn warn_status(dt: f64) {
    log::warn!("[surface.land] plant_resistance: an option whose column stage is not passed");
    if dt > LONGEST_TESTED_STEP {
        log::warn!(
            "[surface.land] plant_resistance: untested with time steps above 20 min (here {:.0} min)",
            dt / 60.0
        );
    }
}

/// The option's data.
#[derive(Debug, Clone, PartialEq)]
pub struct PlantResistance {
    /// Resistance of covered ground at 1013.25 hPa \[s m⁻¹\].
    pub resistance: f64,
    /// Share of the land covered by plants, one value per point.
    pub cover: Vec<f64>,
}

impl PlantResistance {
    /// What the land tile of point `p` needs, for snow cover `snow`, Manabe's β `soil` and the latent
    /// heat of fusion `lf`.
    pub fn tile(&self, p: usize, snow: f64, soil: f64, lf: f64) -> PlantTile {
        PlantTile {
            resistance: self.resistance,
            cover: self.cover[p],
            snow,
            soil,
            lf,
            share_snow: 0.0,
        }
    }
}

/// Plants on one land tile during a physics step.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct PlantTile {
    pub resistance: f64,
    pub cover: f64,
    /// Snow cover, and β of the snow-free ground without plants.
    pub snow: f64,
    pub soil: f64,
    /// Latent heat of fusion \[J/kg\].
    pub lf: f64,
    /// Output: the snow's share of the tile's evaporation.
    pub share_snow: f64,
}

impl PlantTile {
    /// The factor on β for the conductance of the air `ce_v` = C_E|V| \[m s⁻¹\] at surface pressure
    /// `ps` \[Pa\]. Exactly 1 without cover or resistance.
    pub fn factor(&self, ce_v: f64, ps: f64) -> f64 {
        let x = self.resistance * (ps / REFERENCE_PRESSURE) * ce_v;
        1.0 - self.cover * (x / (1.0 + x))
    }
}

impl Tile {
    /// Set β and the latent heat of a land tile with plants for the conductance of the air `ce_v`
    /// \[m s⁻¹\]; `None`: dew, without the plants' resistance. No-op for every other tile.
    pub fn resist(&mut self, ce_v: Option<f64>, ps: f64) {
        if let Some(g) = &mut self.plants {
            let soil = g.soil * ce_v.map_or(1.0, |x| g.factor(x, ps));
            self.beta = g.snow + (1.0 - g.snow) * soil;
            g.share_snow = if self.beta > 0.0 {
                g.snow / self.beta
            } else {
                0.0
            };
            self.fusion = g.lf * g.share_snow;
        }
    }
}

#[cfg(test)]
mod tests;
