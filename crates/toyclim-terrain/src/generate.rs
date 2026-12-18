//! G1, short form (design `docs/plans/p10-plates-design.md`, PR G; owner's PR D of 2026-12-17): a
//! seeded start of old continental cores on plates with simple motions, a plate history
//! ([`crate::plates`]: spreading, subduction, collision, belts, joins, decay), and its last moment
//! rasterised to an equirectangular heightmap that `world::generate_world` writes through the
//! G3a import path.
//!
//! The history is driven by [`Plates::evolve`]: motions held for drawn times with the net rotation
//! removed (design 5.8), rifting (5.6) and at least [`RiftSettings::min_plates`] plates.
//!
//! New continental crust comes from volcanic arcs (design 5.5), from the share of eroded crust laid
//! down at the margins (5.5a) and from the ocean crust of cells turned continental (`turned`).
//!
//! **Missing** (said plainly, also in every `world.json`): hotspots, the crustal sinks other than the
//! decay (forearc erosion, delamination, subducted passive margins: design 5.5a), fine relief (the
//! map is nearest-cell, as coarse as the icosphere), erosion and drainage (G2).
//!
//! Every random draw comes from one generator ([`Rng`]) in a fixed order: the start from the
//! seed, the motions and rifts from the history's own generator, which the save keeps (row 12).

use crate::elevation::{continental_elevation, depth_age};
use crate::grid::{dot, Icosphere, Rng};
use crate::plates::motion::MotionSettings;
use crate::plates::rift::RiftSettings;
use crate::plates::{PlateCrust, PlateMoment, Plates, Settings, V3};
use serde::{Deserialize, Serialize};

/// What the generated world lacks (design PR G, short form).
pub const MISSING: &str = "crustal sinks other than the decay (forearc erosion, \
                           delamination), fine relief (nearest-cell map of the icosphere), erosion \
                           and drainage (G2)";

/// Settings of a generated world. Values marked *assumption* have no source read (ruling 3 of
/// 2026-12-17); they are settings, not tuned to make a world look better.
///
/// Unknown keys are refused (a key removed, such as `start_ocean_age_myr` before Earth's age
/// distribution, would else be ignored without a word).
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(default, deny_unknown_fields)]
pub struct GenerateSettings {
    /// Icosphere level of the history (5: 10242 cells of about 235 km on Earth).
    pub level: usize,
    /// Length of the history \[Myr\]: 500 by default, 1000 a setting (owner's ruling 4 of question
    /// 109).
    pub myr: f64,
    /// Number of plates at the start.
    pub plates: usize,
    /// Number of old continental cores at the start.
    pub cores: usize,
    /// Fraction of the sphere covered by continental crust at the start. **Source:** Cogley
    /// (1984), Rev. Geophys. 22, 101–122, doi:10.1029/RG022i002p00101, abstract: continents
    /// (with their submerged margins) 210.4 × 10⁶ km², 41 % of Earth's surface (only the abstract
    /// was read). The land target needs a margin of continental crust above it.
    pub continental_area: f64,
    /// Mean thickness of the cores inside their extended band \[m\]: the area-weighted mean of the
    /// other crust types of Christensen & Mooney (1995), Table 3 (69 % shields and platforms 41.5 km,
    /// 15 % orogens 46.3, 6 % arcs 38.7, 1 % rifts 36.2: 42.05 km), so that with the band the start's
    /// mean is their weighted average, 41.0 km (Table 3; 41.1 in the abstract).
    pub core_thickness_m: f64,
    /// Standard deviation of a smooth variation of the cores' thickness \[m\]. *Assumption* (the
    /// spread of all observations, 8.5 km, C&M 1995 p. 9763, includes orogens and rifts).
    pub core_thickness_sd_m: f64,
    /// Share of the continental area that is extended crust at the start, laid as the outer band of
    /// the cores (owner's ruling 2 of question 109). **Source:** Christensen & Mooney (1995), p. 9765
    /// and Table 3: 9 % of continental crust by area is extended crust (Basin and Range, much of
    /// western Europe). That it lies at the cores' edges is the model's (*assumption*).
    pub extended_share: f64,
    /// Mean and standard deviation of the extended crust's thickness \[m\]: 30.5 ± 5.3 km
    /// (Christensen & Mooney 1995, Table 3).
    pub extended_thickness_m: f64,
    pub extended_thickness_sd_m: f64,
    /// Plate motions (design 5.8; speeds from Bird 2003).
    pub motion: MotionSettings,
    /// Rifting (design 5.6) and the smallest number of plates (5.8).
    pub rift: RiftSettings,
    /// Land fraction of the **start** moment (acceptance row 2, owner's ruling 1 of question 107):
    /// it sets the world's water, which is constant afterwards; the last moment's land is reported.
    pub land_fraction: f64,
    /// Rows of the heightmap (columns: twice as many).
    pub nlat: usize,
    /// Collision, belts and their decay.
    pub collision: Settings,
    /// Number of hotspots, fixed in the world frame (design 5.7); their volume rates are sourced
    /// (`Settings::plume_ocean_km3_per_yr`). *Assumption* (a count of deep-rooted hotspots needs e.g.
    /// Courtillot et al. 2003, doi:10.1016/S0012-821X(02)01048-8, not read).
    pub hotspots: usize,
}

impl Default for GenerateSettings {
    fn default() -> Self {
        GenerateSettings {
            level: 5,
            myr: 500.0,
            plates: 8,
            cores: 6,
            continental_area: 0.41,
            core_thickness_m: 42_050.0,
            core_thickness_sd_m: 4000.0,
            extended_share: 0.09,
            extended_thickness_m: 30_500.0,
            extended_thickness_sd_m: 5300.0,
            motion: MotionSettings::default(),
            rift: RiftSettings::default(),
            land_fraction: 0.3,
            nlat: 360,
            collision: Settings::default(),
            hotspots: 10,
        }
    }
}

impl GenerateSettings {
    /// Refuse settings the history cannot run with.
    pub fn check(&self) -> Result<(), String> {
        let (c, m, r) = (&self.collision, &self.motion, &self.rift);
        // false also for NaN
        let pos = |x: f64| x > 0.0;
        let nonneg = |x: f64| x >= 0.0;
        let open_unit = |x: f64| x > 0.0 && x < 1.0;
        let bad = [
            (self.level > 8, "level above 8"),
            (!pos(self.myr), "myr must be positive"),
            (self.plates < 2, "at least 2 plates"),
            (
                !open_unit(self.continental_area),
                "continental_area in (0, 1)",
            ),
            (!open_unit(self.land_fraction), "land_fraction in (0, 1)"),
            (
                !(nonneg(m.continental_omega.0)
                    && m.continental_omega.0 <= m.continental_omega.1
                    && nonneg(m.oceanic_omega.0)
                    && m.oceanic_omega.0 <= m.oceanic_omega.1
                    && pos(m.cap)
                    && m.continental_omega.1.max(m.oceanic_omega.1) <= m.cap),
                "motion: ordered non-negative speed ranges, at most cap, cap positive",
            ),
            (
                !(pos(m.hold_myr.0) && m.hold_myr.0 <= m.hold_myr.1),
                "motion: 0 < hold_myr.0 <= hold_myr.1",
            ),
            (
                !(nonneg(r.share)
                    && nonneg(r.rest_myr)
                    && pos(r.wait_myr)
                    && pos(r.every_myr)
                    && nonneg(r.opening)),
                "rift: share, rest_myr, opening >= 0; wait_myr, every_myr > 0",
            ),
            (
                !((0.0..1.0).contains(&self.extended_share)
                    && self.extended_thickness_m >= 16_000.0
                    && self.extended_thickness_m <= self.collision.max_thickness_m
                    && nonneg(self.extended_thickness_sd_m)),
                "0 <= extended_share < 1, 16 km <= extended_thickness_m <= max_thickness_m, \
                 extended_thickness_sd_m >= 0",
            ),
            (
                !nonneg(self.core_thickness_sd_m),
                "core_thickness_sd_m must not be negative",
            ),
            (self.nlat < 2, "nlat at least 2"),
            (
                self.rift.min_plates > self.plates,
                "rift.min_plates at most plates",
            ),
            (
                !(c.max_thickness_m >= 16_000.0
                    && pos(self.core_thickness_m)
                    && self.core_thickness_m <= c.max_thickness_m),
                "0 < core_thickness_m <= collision.max_thickness_m, max_thickness_m >= 16 km",
            ),
            (
                !(pos(c.belt_width_km) && pos(c.join_shortening_km) && pos(c.radius_km)),
                "collision: belt_width_km, join_shortening_km and radius_km positive",
            ),
            (
                c.belt_decay_myr.is_some_and(|t| !pos(t)),
                "collision.belt_decay_myr positive",
            ),
            (
                !((0.0..=1.0).contains(&c.margin_share)
                    && c.margin_thickness > 0.0
                    && c.margin_thickness <= 1.0
                    && c.arc_yield_m >= 0.0
                    && pos(c.arc_distance_km)),
                "collision: 0 <= margin_share <= 1, 0 < margin_thickness <= 1, arc_yield_m >= 0, \
                 arc_distance_km positive",
            ),
        ];
        match bad.iter().find(|b| b.0) {
            Some((_, why)) => Err(format!("generate settings: {why}")),
            None => Ok(()),
        }
    }
}

/// Acceptance row 2: the land fraction of the start moment within this of the target.
pub const LAND_TOLERANCE: f64 = 0.01;

/// A smooth random field on the sphere with mean about 0 and standard deviation about 1: a sum
/// of plane waves of 2–6 cycles around the sphere.
struct Smooth(Vec<(V3, f64, f64)>);

impl Smooth {
    const WAVES: usize = 24;
    fn new(rng: &mut Rng) -> Self {
        Smooth(
            (0..Self::WAVES)
                .map(|_| {
                    let d = rng.unit_vector();
                    let k = 2.0 + 4.0 * rng.uniform();
                    let phase = 2.0 * std::f64::consts::PI * rng.uniform();
                    (d, k, phase)
                })
                .collect(),
        )
    }
    fn at(&self, x: V3) -> f64 {
        let s: f64 = self
            .0
            .iter()
            .map(|&(d, k, ph)| (k * dot(d, x) + ph).sin())
            .sum();
        s / (0.5 * Self::WAVES as f64).sqrt()
    }
}

/// The seeded start: plates as a weighted Voronoi diagram of random centres, cores as irregular
/// caps scaled until they cover `continental_area`, their outer band (`extended_share` of it)
/// extended crust, and sea floor with Earth's area–age distribution in a smooth random pattern.
pub fn start(seed: u64, s: &GenerateSettings, threads: usize) -> Plates {
    let mut rng = Rng::new(seed);
    let grid = Icosphere::new(s.level);
    let centres: Vec<(V3, f64)> = (0..s.plates)
        .map(|_| (rng.unit_vector(), 0.15 * (2.0 * rng.uniform() - 1.0)))
        .collect();
    let cores: Vec<(V3, f64)> = (0..s.cores)
        .map(|_| (rng.unit_vector(), 0.6 + 0.8 * rng.uniform()))
        .collect();
    let (outline, thick, age) = (
        Smooth::new(&mut rng),
        Smooth::new(&mut rng),
        Smooth::new(&mut rng),
    );
    // a core covers x if its angle is below scale × radius × (1 + 0.25 outline); the scale is
    // found by bisection on the grid's areas
    let reach = |x: V3| -> f64 {
        cores
            .iter()
            .map(|&(c, r)| {
                dot(c, x).clamp(-1.0, 1.0).acos() / (r * (1.0 + 0.25 * outline.at(x)).max(0.2))
            })
            .fold(f64::INFINITY, f64::min)
    };
    let r: Vec<f64> = grid.pos.iter().map(|&x| reach(x)).collect();
    let total: f64 = grid.area.iter().sum();
    let covered = |scale: f64| -> f64 {
        r.iter()
            .zip(&grid.area)
            .filter(|(r, _)| **r < scale)
            .map(|(_, a)| a)
            .sum::<f64>()
            / total
    };
    let (mut lo, mut hi) = (0.0, 4.0);
    for _ in 0..60 {
        let mid = 0.5 * (lo + hi);
        if covered(mid) < s.continental_area {
            lo = mid;
        } else {
            hi = mid;
        }
    }
    let scale = hi;
    // the outer band of extended crust: the cells between `inner` and `scale`, the share
    // `extended_share` of the continental area
    let inside = covered(scale);
    let (mut lo, mut hi) = (0.0, scale);
    for _ in 0..60 {
        let mid = 0.5 * (lo + hi);
        if covered(mid) < (1.0 - s.extended_share) * inside {
            lo = mid;
        } else {
            hi = mid;
        }
    }
    let inner = if s.extended_share > 0.0 { hi } else { scale };
    // sea-floor ages: the smooth field's rank among the ocean cells (by area) mapped onto Earth's
    // area–age distribution (owner's ruling 3 of question 109; `ocean_ages`)
    let mut sea: Vec<(f64, f64)> = grid
        .pos
        .iter()
        .zip(&grid.area)
        .filter(|(&x, _)| reach(x) >= scale)
        .map(|(&x, &a)| (age.at(x), a))
        .collect();
    sea.sort_by(|a, b| a.0.total_cmp(&b.0));
    let sea_total: f64 = sea.iter().map(|c| c.1).sum();
    let mut below = 0.0;
    let ranked: Vec<(f64, f64)> = sea
        .iter()
        .map(|&(u, a)| {
            let q = (below + 0.5 * a) / sea_total;
            below += a;
            (u, crate::ocean_ages::age_at_share(q))
        })
        .collect();
    let sea_age = |x: V3| -> f64 {
        let u = age.at(x);
        let i = ranked.partition_point(|r| r.0 < u).min(ranked.len() - 1);
        ranked[i].1
    };
    let motion: Vec<(V3, f64)> = vec![([0.0, 0.0, 1.0], 0.0); s.plates];
    let mut h = Plates::new(
        grid,
        &motion,
        |p, x| dot(centres[p].0, x) + centres[p].1,
        |_, x| {
            let r = reach(x);
            if r < scale {
                let (mean, sd) = if r < inner {
                    (s.core_thickness_m, s.core_thickness_sd_m)
                } else {
                    (s.extended_thickness_m, s.extended_thickness_sd_m)
                };
                let h = (mean + sd * thick.at(x)).clamp(16_000.0, s.collision.max_thickness_m);
                // each cell's belts decay toward its own starting thickness (owner's ruling 4)
                PlateCrust {
                    continental: true,
                    thickness: h,
                    made: -2000.0,
                    belt: None,
                    rest: Some(h),
                    under: None,
                    plume: 0.0,
                }
            } else {
                PlateCrust {
                    continental: false,
                    thickness: crate::elevation::NEW_OCEAN_CRUST_THICKNESS,
                    made: -sea_age(x),
                    belt: None,
                    rest: None,
                    under: None,
                    plume: 0.0,
                }
            }
        },
        threads,
    );
    h.settings = s.collision.clone();
    h.evolution.motion = s.motion.clone();
    h.evolution.rift = s.rift.clone();
    h.evolution.next_rift = s.rift.every_myr;
    // drawn from a stream of their own, so that the plates do not depend on their number
    let mut spots = Rng::new(seed ^ 0x6807_5f07);
    h.evolution.hotspots = (0..s.hotspots).map(|_| spots.unit_vector()).collect();
    h.rng = rng;
    set_water(&mut h, s);
    h
}

/// The world's water (owner's ruling 1 of question 107): the ocean volume that gives the start moment
/// the requested land fraction (the nearest reachable one, owner's rule of question 101); it is kept
/// for the whole history. The start's water and land are recorded in the budget (row 2 is checked on
/// them).
fn set_water(h: &mut Plates, s: &GenerateSettings) {
    let (v, reached) = h.ocean_volume_for_land_fraction(s.land_fraction);
    h.ocean_volume = v;
    let m = h.moment();
    let (_, land_map) = raster(h, &m, s.nlat);
    let land_cells = land_on_cells(&h.grid.area, &m);
    h.budget.ocean_volume_start = v;
    h.budget.land_start = [land_cells, land_map, reached];
    h.budget.continental_area_start = (0..h.grid.len())
        .filter(|&w| m.continental[w])
        .map(|w| h.grid.area[w])
        .sum();
}

/// Land fraction of a moment on the icosphere (area of cells above sea level).
fn land_on_cells(area: &[f64], m: &PlateMoment) -> f64 {
    let all: f64 = area.iter().sum();
    (0..area.len())
        .filter(|&w| m.elevation[w] > 0.0)
        .map(|w| area[w])
        .sum::<f64>()
        / all
}

/// A moment as a map: row 0 at the north, column 0 starting at 0° E, metres above sea level, nearest
/// cell centre; and its land fraction (cos-latitude weighted pixels above 0).
fn raster(h: &Plates, m: &PlateMoment, nlat: usize) -> (Vec<f32>, f64) {
    let nlon = 2 * nlat;
    let mut z = vec![0f32; nlat * nlon];
    let (mut land, mut total) = (0.0, 0.0);
    for i in 0..nlat {
        let lat =
            std::f64::consts::FRAC_PI_2 - (i as f64 + 0.5) * std::f64::consts::PI / nlat as f64;
        for j in 0..nlon {
            let lon = (j as f64 + 0.5) * 2.0 * std::f64::consts::PI / nlon as f64;
            let x = [lat.cos() * lon.cos(), lat.cos() * lon.sin(), lat.sin()];
            let e = m.elevation[h.grid.nearest(x)];
            z[i * nlon + j] = e as f32;
            total += lat.cos();
            if (e as f32) > 0.0 {
                land += lat.cos();
            }
        }
    }
    (z, land / total)
}

/// The time step \[Myr\]: the longest that moves no edge more than half a cell at the cap of
/// the speeds (`Plates::longest_step`), shortened so that a whole number of steps fills the interval
/// of the rift draws.
pub fn time_step(h: &Plates, s: &GenerateSettings) -> f64 {
    let longest = 0.5 * h.grid.max_edge() / s.motion.cap;
    let n = (s.rift.every_myr / longest).ceil().max(1.0);
    s.rift.every_myr / n
}

/// Run the history from [`start`] to `s.myr`.
pub fn history(seed: u64, s: &GenerateSettings, threads: usize) -> Plates {
    history_with(seed, s, threads, &[], |_| {})
}

/// Run the history from [`start`] to `s.myr`, calling `at_time` after the first step that reaches
/// each time of `times` \[Myr\] (in order).
pub fn history_with(
    seed: u64,
    s: &GenerateSettings,
    threads: usize,
    times: &[f64],
    mut at_time: impl FnMut(&mut Plates),
) -> Plates {
    let mut h = start(seed, s, threads);
    let dt = time_step(&h, s);
    let steps = (s.myr / dt).round() as usize;
    let mut next = 0;
    for _ in 0..steps {
        h.evolve(dt);
        while next < times.len() && h.time >= times[next] - 1e-6 {
            at_time(&mut h);
            next += 1;
        }
    }
    h
}

/// The last moment as a world.
#[derive(Debug, Clone, Serialize)]
pub struct Report {
    pub seed: u64,
    pub time_myr: f64,
    pub land_target: f64,
    /// Land fraction of the start moment, which the target sets (row 2): on the icosphere (area of
    /// cells above sea level) and on its map (cos-latitude weighted pixels above 0).
    pub start_land_icosphere: f64,
    pub start_land_heightmap: f64,
    /// Why the start's land fraction differs from the target, if it does by more than 1e-3.
    pub land_reason: Option<String>,
    /// Land fraction of the last moment with the world's water (reported, owner's ruling 1 of question
    /// 107): on the icosphere and on the heightmap written.
    pub land_icosphere: f64,
    pub land_heightmap: f64,
    /// |water the last moment holds (Σ area · depth below its sea level) − the start's| / the start's
    /// (row 2: at most 1e-9); for a history without a recorded start, against its own ocean volume.
    pub water_error: f64,
    pub sea_level_m: f64,
    pub highest_m: f64,
    pub lowest_m: f64,
    /// Bounds the settings allow: the thickest crust (h_max) as land, the oldest possible sea
    /// floor (start age + history) as depth, both less the sea level.
    pub highest_allowed_m: f64,
    pub lowest_allowed_m: f64,
    pub plates_left: usize,
    pub pieces: usize,
    pub joins: usize,
    pub budget_error: f64,
    /// Continental crust held until it makes whole cells, a share of the start's volume.
    pub held: f64,
    pub enclosed_ocean_cells: usize,
    pub continental_area: f64,
    /// Splits of plates: by 5.6's draw, and to keep the number of plates.
    pub rifts: usize,
    pub rifts_for_number: usize,
    pub missing: String,
}

/// The last moment with the world's water (kept since the start: [`set_water`]) as a map: row 0 at
/// the north, column 0 starting at 0° E, metres above sea level, nearest cell centre.
pub fn finish(
    h: &mut Plates,
    seed: u64,
    s: &GenerateSettings,
) -> (Vec<f32>, usize, usize, PlateMoment, Report) {
    let m = h.moment();
    let (nlat, nlon) = (s.nlat, 2 * s.nlat);
    let (z, land_map) = raster(h, &m, nlat);
    let land_ico = land_on_cells(&h.grid.area, &m);
    let cells: f64 = h.grid.area.iter().sum();
    let cont = (0..h.grid.len())
        .filter(|&w| m.continental[w])
        .map(|w| h.grid.area[w])
        .sum::<f64>()
        / cells;
    let mut plates: Vec<u64> = h.plates.iter().map(|p| p.plate).collect();
    plates.sort_unstable();
    plates.dedup();
    let r = Report {
        seed,
        time_myr: h.time,
        land_target: s.land_fraction,
        start_land_icosphere: h.budget.land_start[0],
        start_land_heightmap: h.budget.land_start[1],
        land_reason: {
            let (reached, map) = (h.budget.land_start[2], h.budget.land_start[1]);
            let mut why = Vec::new();
            if (reached - s.land_fraction).abs() > 1e-3 {
                why.push(format!(
                    "no sea level gives {} at the start: cells of equal height flood together; nearest \
                     reachable {reached:.4}",
                    s.land_fraction
                ));
            }
            if (map - h.budget.land_start[0]).abs() > 1e-3 {
                why.push(format!(
                    "the start map's nearest-cell pixels give {map:.4} against {:.4} on the icosphere",
                    h.budget.land_start[0]
                ));
            }
            (!why.is_empty()).then(|| why.join("; "))
        },
        land_icosphere: land_ico,
        land_heightmap: land_map,
        water_error: {
            // the water the last moment holds, from its heights (not the stored volume); a history
            // not made by the generator (no start water recorded) is compared with its own volume
            let held: f64 = (0..h.grid.len())
                .map(|w| h.grid.area[w] * (-m.elevation[w]).max(0.0))
                .sum();
            let start = if h.budget.ocean_volume_start > 0.0 {
                h.budget.ocean_volume_start
            } else {
                h.ocean_volume
            };
            (held - start).abs() / start.abs().max(1.0)
        },
        sea_level_m: m.sea_level,
        highest_m: m.elevation.iter().copied().fold(f64::MIN, f64::max),
        lowest_m: m.elevation.iter().copied().fold(f64::MAX, f64::min),
        highest_allowed_m: continental_elevation(s.collision.max_thickness_m) - m.sea_level,
        lowest_allowed_m: -depth_age(crate::ocean_ages::oldest() + h.time) - m.sea_level,
        plates_left: plates.len(),
        pieces: h.plates.len(),
        joins: h.joins.len(),
        budget_error: h.budget_error(),
        held: h.pending_volume() / h.budget.continental_start.max(1.0),
        enclosed_ocean_cells: h.enclosed_ocean_cells(),
        continental_area: cont,
        rifts: h.evolution.rifts.len(),
        rifts_for_number: h.evolution.rifts.iter().filter(|r| r.for_number).count(),
        missing: MISSING.into(),
    };
    (z, nlat, nlon, m, r)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A short history at level 3: deterministic on 1 and 2 threads, row 2 met, heights within the
    /// bounds of the settings, budget closed.
    #[test]
    fn short_history_is_a_world() {
        let s = GenerateSettings {
            level: 3,
            myr: 200.0,
            nlat: 90,
            ..Default::default()
        };
        let run = |threads| {
            let mut h = history(7, &s, threads);
            finish(&mut h, 7, &s)
        };
        let (z1, _, _, _, r) = run(1);
        let (z2, ..) = run(2);
        assert!(z1 == z2, "1 and 2 threads differ");
        eprintln!("{r:?}");
        assert!((r.start_land_icosphere - 0.3).abs() < 0.01, "{r:?}");
        assert!((r.start_land_heightmap - 0.3).abs() < 0.01, "{r:?}");
        assert!(r.water_error <= 1e-9, "{r:?}");
        assert!(r.highest_m <= r.highest_allowed_m && r.lowest_m >= r.lowest_allowed_m);
        assert!(r.budget_error.abs() < 1e-9);
        assert!((r.continental_area - s.continental_area).abs() < 0.05);
    }

    /// Rulings 2 and 3 of question 109 on the start: with no thickness noise, the cells at 30.5 km
    /// are 9 % of the continental area (to a cell), the mean continental thickness is
    /// Christensen & Mooney's 41.0 km (Table 3), and the sea floor's area–age distribution is Müller et al.'s.
    #[test]
    fn start_has_extended_band_and_earths_ages() {
        let s = GenerateSettings {
            core_thickness_sd_m: 0.0,
            extended_thickness_sd_m: 0.0,
            ..Default::default()
        };
        for seed in [1, 2, 3] {
            let h = start(seed, &s, 2);
            let m = h.moment();
            let a = &h.grid.area;
            let n = h.grid.len();
            let cont: f64 = (0..n).filter(|&w| m.continental[w]).map(|w| a[w]).sum();
            let band: f64 = (0..n)
                .filter(|&w| m.continental[w] && m.thickness[w] == s.extended_thickness_m)
                .map(|w| a[w])
                .sum();
            let mean = (0..n)
                .filter(|&w| m.continental[w])
                .map(|w| a[w] * m.thickness[w])
                .sum::<f64>()
                / cont;
            let cell = a.iter().cloned().fold(0.0, f64::max);
            eprintln!(
                "seed {seed}: band {:.4} of the continental area, mean thickness {mean:.0} m",
                band / cont
            );
            assert!((band / cont - 0.09).abs() < cell / cont, "seed {seed}");
            assert!((mean - 41_000.0).abs() < 50.0, "seed {seed}: {mean}");
            // the area-age distribution: share below each bin edge
            let sea: f64 = (0..n).filter(|&w| !m.continental[w]).map(|w| a[w]).sum();
            let mut earth = 0.0;
            let total: f64 = crate::ocean_ages::EARTH_OCEAN_AGE_SHARE.iter().sum();
            let mut worst: f64 = 0.0;
            for (i, sh) in crate::ocean_ages::EARTH_OCEAN_AGE_SHARE.iter().enumerate() {
                earth += sh / total;
                let edge = crate::ocean_ages::BIN_MYR * (i + 1) as f64;
                let below: f64 = (0..n)
                    .filter(|&w| !m.continental[w] && m.age[w] <= edge)
                    .map(|w| a[w])
                    .sum();
                worst = worst.max((below / sea - earth).abs());
            }
            eprintln!("seed {seed}: worst difference of the cumulative age share {worst:.2e}");
            assert!(worst <= cell / sea, "seed {seed}: {worst}");
        }
    }

    /// Review of PR D: a partial `[collision]` table keeps the other defaults (τ included), and
    /// settings the history cannot run with are refused.
    #[test]
    fn settings_parse_and_check() {
        let s: GenerateSettings =
            toml::from_str("level = 4\n[collision]\nbelt_width_km = 200.0\n").unwrap();
        assert_eq!(s.level, 4);
        assert_eq!(s.collision.belt_width_km, 200.0);
        assert_eq!(
            s.collision.belt_decay_myr,
            Settings::default().belt_decay_myr
        );
        assert!(s.check().is_ok());
        assert!(toml::from_str::<GenerateSettings>("start_ocean_age_myr = 100.0\n").is_err());
        for bad in [
            "[motion]\ncontinental_omega = [0.02, 0.01]",
            "[motion]\ncap = 0.01",
            "[rift]\nevery_myr = 0.0",
            "plates = 4",
            "plates = 0",
            "land_fraction = 1.0",
            "[collision]\nmax_thickness_m = 10000.0",
        ] {
            let s: GenerateSettings = toml::from_str(bad).unwrap();
            assert!(s.check().is_err(), "{bad} accepted");
        }
    }
}
