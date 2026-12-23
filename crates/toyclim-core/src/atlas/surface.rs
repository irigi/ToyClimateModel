//! Diagnostic surface colour of the live planet view (SPEC.md P9).
//!
//! Until the vegetation milestone (PV) the vegetation is **diagnosed from the climate**:
//! each land pixel takes the colour of its plain climate class (see
//! [`super::koppen::PLAIN`]), green in its growing season and dry or dormant otherwise.
//! A month counts as growing if it is warmer than 5 °C and not arid by the Walter–Lieth
//! convention (precipitation in mm at least twice the temperature in °C). Evergreen
//! classes (rainforest, taiga) and the bare ones (deserts, ice) do not change. Snow
//! brightens land by its cover fraction, less under forest (canopy masking); sea ice
//! brightens the ocean. Ocean colour deepens with depth. These colours are a display
//! assumption with an Earth palette, not model output; the legend says so.

use super::archive::RunArchive;
use super::relief::Relief;

/// Snow cover scale S_c \[kg m⁻²\] of the run (`config.surface.snow_cover_scale`), else
/// the SPEC.md §9.4.5 default 15.
pub fn snow_cover_scale(a: &RunArchive) -> f32 {
    let p = a.dir.join("meta.json");
    std::fs::read_to_string(p)
        .ok()
        .and_then(|s| serde_json::from_str::<serde_json::Value>(&s).ok())
        .and_then(|m| {
            m.pointer("/config/surface/snow_cover_scale")
                .and_then(|v| v.as_f64())
        })
        .unwrap_or(15.0) as f32
}

/// Colours per plain class: (growing season, dry or dormant season, canopy snow masking
/// 0–1), sRGB.
const CLASS_COLOURS: [([u8; 3], [u8; 3], f32); 14] = [
    ([28, 74, 30], [28, 74, 30], 0.6), // tropical rainforest (evergreen)
    ([44, 90, 38], [92, 100, 52], 0.5), // tropical monsoon
    ([104, 120, 56], [168, 148, 92], 0.2), // savanna
    ([214, 184, 132], [214, 184, 132], 0.0), // hot desert
    ([172, 152, 120], [172, 152, 120], 0.0), // cold desert
    ([146, 142, 82], [186, 166, 110], 0.1), // hot steppe
    ([136, 138, 92], [166, 152, 116], 0.1), // cold steppe
    ([92, 112, 58], [140, 128, 84], 0.3), // Mediterranean
    ([56, 100, 42], [96, 98, 60], 0.5), // humid subtropical
    ([62, 106, 52], [86, 98, 64], 0.4), // oceanic / highland
    ([52, 96, 44], [112, 102, 78], 0.5), // humid continental
    ([32, 62, 44], [32, 62, 44], 0.6), // subarctic (taiga, evergreen)
    ([112, 112, 78], [124, 114, 94], 0.0), // tundra
    ([236, 240, 245], [236, 240, 245], 0.0), // ice cap
];
const SNOW: [f32; 3] = [242.0, 245.0, 250.0];
const ICE: [f32; 3] = [222.0, 230.0, 238.0];
const OCEAN_SHALLOW: [f32; 3] = [36.0, 96.0, 116.0];
const OCEAN_DEEP: [f32; 3] = [10.0, 30.0, 70.0];
/// Land without a climate class (no monthly climatology): neutral by elevation.
const BARE_LOW: [f32; 3] = [120.0, 112.0, 86.0];
const BARE_HIGH: [f32; 3] = [150.0, 140.0, 128.0];

/// Inputs on the display grid (all optional except the relief).
pub struct Inputs<'a> {
    pub relief: &'a Relief,
    /// Plain class per pixel.
    pub plain: Option<&'a [f32]>,
    /// Temperature \[°C\] and precipitation \[mm per month\] of the month that sets the
    /// season; None: always the growing-season colour.
    pub month_t: Option<&'a [f32]>,
    pub month_p: Option<&'a [f32]>,
    /// Snow cover fraction.
    pub snow: Option<&'a [f32]>,
    /// Sea-ice fraction.
    pub sea_ice: Option<&'a [f32]>,
}

fn mix(a: [f32; 3], b: [f32; 3], w: f32) -> [f32; 3] {
    let w = w.clamp(0.0, 1.0);
    [0, 1, 2].map(|i| a[i] * (1.0 - w) + b[i] * w)
}

fn f3(c: [u8; 3]) -> [f32; 3] {
    c.map(|x| x as f32)
}

/// Optical depth over which a cloud reflects half the light, in [`cloud_reflection`] (as in
/// `tools/detail_prototype.py`).
pub const REFLECT_HALF: f64 = 7.7;

/// Visible optical depth per unit of condensed water path \[m² kg⁻¹\] for droplets of effective
/// radius `r_liquid` \[µm\]: τ = 3 W / (2 ρ_w r_e). Ice is counted as liquid (`clwvi` holds
/// both and does not tell them apart).
pub fn tau_per_water(r_liquid: f64) -> f64 {
    1.5 / (1000.0 * r_liquid * 1e-6)
}

/// The planet view's cloud reflection (display only): cover c times τ / (τ + 7.7), τ from the
/// cloud water W \[kg m⁻²\]: at a point of the drawn detail, or of a model cell in the smooth
/// view at "Now".
pub fn cloud_reflection(cover: f64, water: f64, r_liquid: f64) -> f64 {
    let tau = tau_per_water(r_liquid) * water.max(0.0);
    cover * tau / (tau + REFLECT_HALF)
}

/// Whether a month is in the growing season (warm enough, not arid).
pub fn growing(t: f32, p: f32) -> bool {
    t > 5.0 && p >= 2.0 * t
}

/// RGBA8 surface colour, row-major on the relief's grid (alpha 255).
pub fn colour(inp: &Inputs) -> Vec<u8> {
    let r = inp.relief;
    let n = r.width * r.height;
    let mut out = Vec::with_capacity(4 * n);
    for i in 0..n {
        let land_frac = r.land[i];
        let z = r.elev[i];
        // land
        let mut land = match inp.plain {
            Some(pl) => {
                let k = (pl[i].max(0.0) as usize).min(13);
                let (g, d, _) = CLASS_COLOURS[k];
                let grow = match (inp.month_t, inp.month_p) {
                    (Some(t), Some(p)) => growing(t[i], p[i]),
                    _ => true,
                };
                if grow {
                    f3(g)
                } else {
                    f3(d)
                }
            }
            None => mix(BARE_LOW, BARE_HIGH, z / 3000.0),
        };
        if let Some(s) = inp.snow {
            let mask = inp
                .plain
                .map_or(0.0, |pl| CLASS_COLOURS[(pl[i].max(0.0) as usize).min(13)].2);
            land = mix(land, SNOW, s[i] * (1.0 - mask));
        }
        // ocean: shelf (0–200 m) to deep (≥ 4000 m)
        let depth = (-z).max(0.0);
        let mut sea = mix(
            OCEAN_SHALLOW,
            OCEAN_DEEP,
            ((depth - 200.0) / 3800.0).max(0.0),
        );
        if let Some(ice) = inp.sea_ice {
            sea = mix(sea, ICE, ice[i]);
        }
        let c = mix(sea, land, land_frac);
        out.extend(c.map(|x| x.round().clamp(0.0, 255.0) as u8));
        out.push(255);
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn colours_follow_class_season_snow_and_ice() {
        let relief = Relief {
            width: 4,
            height: 1,
            elev: vec![200.0, 200.0, -4000.0, -100.0],
            land: vec![1.0, 1.0, 0.0, 0.0],
        };
        let plain = [2.0, 11.0, 0.0, 0.0]; // savanna, taiga, ocean, ocean
        let dry_t = [25.0, 25.0, 0.0, 0.0];
        let dry_p = [10.0, 10.0, 0.0, 0.0];
        let c = colour(&Inputs {
            relief: &relief,
            plain: Some(&plain),
            month_t: Some(&dry_t),
            month_p: Some(&dry_p),
            snow: None,
            sea_ice: None,
        });
        assert_eq!(&c[0..3], &CLASS_COLOURS[2].1); // savanna, dry season
        assert_eq!(&c[4..7], &CLASS_COLOURS[11].0); // taiga is evergreen
        assert_eq!(&c[8..11], &[10, 30, 70]); // deep ocean
        assert_eq!(&c[12..15], &[36, 96, 116]); // shelf
                                                // full snow: tundra-free savanna turns nearly white, taiga keeps its canopy
        let snow = [1.0, 1.0, 0.0, 0.0];
        let ice = [0.0, 0.0, 1.0, 0.0];
        let c = colour(&Inputs {
            relief: &relief,
            plain: Some(&plain),
            month_t: None,
            month_p: None,
            snow: Some(&snow),
            sea_ice: Some(&ice),
        });
        assert!(c[0] > 200 && c[4] < 160, "{} {}", c[0], c[4]);
        assert_eq!(&c[8..11], &[222, 230, 238]);
        assert!(growing(20.0, 50.0) && !growing(20.0, 30.0) && !growing(3.0, 100.0));
    }
}
