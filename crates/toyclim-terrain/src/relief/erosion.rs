//! G2 step c: stream-power incision, hillslope diffusion, depression filling, rivers, lakes and catchments
//! (design `docs/plans/p10-g2-relief.md`, section 4).
//!
//! Per step of Δt, on the fine grid:
//! 1. **Outlets.** The ocean is the largest 8-connected set of pixels below sea level (0 m); its pixels are base
//!    level at the sea level (a river ends at the coast, not at the ocean floor) and are not eroded. Pixels of
//!    kept closed basins (settings) are base level at their own height.
//! 2. **Filling.** The surface of Planchon & Darboux (2002) computed by Priority-Flood+ε (Barnes et al. 2014,
//!    Alg. 3): a priority queue ordered by (filled height, insertion counter) seeded with the outlets; a
//!    neighbour not above the popped height gets the next larger float (ε of one ulp), so every pixel that is
//!    not an outlet has a strictly lower neighbour. Deterministic (total order).
//! 3. **Routing.** Each land pixel's receiver is its steepest-descent neighbour on the filled surface among 8
//!    (great-circle distances between pixel centres; longitude wraps; the first and last rows have
//!    neighbours across the pole): the single-flow-direction of Braun & Willett (2013) §2.
//! 4. **Order and area.** Ascending filled height puts every receiver before its donors (B&W's stack order,
//!    obtained by a sort); the drainage area A \[m²\] is accumulated in the reverse order (B&W eq. 16) from the
//!    pixel areas (times the rain weight of step e).
//! 5. **Incision**, implicit, n = 1 (B&W eq. 22): h_i ← (h_i + F h_r) / (1 + F), F = K A^m Δt / Δx, in the
//!    ascending order (h_r already updated). Applied only where the pixel is not under a lake surface (filled
//!    = raw) and its receiver is lower on the raw surface: a pixel in a lake (filled above raw) routes its area over the spill but is neither eroded nor raised (B&W
//!    §6: the sill link "is not used in the solution of the stream power equation").
//! 6. **Hillslope diffusion** ∂h/∂t = D ∇²h on land (finite-volume Laplacian on the sphere, ocean pixels
//!    fixed), explicit, in sub-steps with D Δt' / Δx² ≤ 0.2 at the narrowest pixel.
//! 7. **Uplift.** The per-cell mean is restored on land pixels (`means`: the correction spread linearly over
//!    the icosphere triangles until the remainder is below 1 cm, **then that remainder added as one constant
//!    per cell** — a step at cell edges, a known source of question 123, to be replaced by a smooth field in
//!    "step b, second pass"; the moment is a steady state of uplift and erosion, owner's ruling 3 of question 120).
//!
//! After the last step: the drainage once more, then lakes (filled − raw where > 0, outside kept basins),
//! catchments (the outlet each pixel drains to), flow length (the longest path upstream, for Hack's law).

use super::means::{hold_volumes, KeepReport, Regions, VolumeReport};
use super::FineGrid;
use std::cmp::Ordering;
use std::collections::BinaryHeap;

/// The depth below which a filled pixel is not counted as a lake \[m\] **[choice]**: Priority-Flood+ε
/// raises every flat by at least one ulp, so a depth of 0+ is a flat, not a lake.
pub const LAKE_MIN_DEPTH: f64 = 1.0;

/// Earth's mean radius \[m\] (the default planet radius of the remap).
pub const EARTH_RADIUS_M: f64 = 6.371e6;

/// Settings of step c.
#[derive(Debug, Clone, PartialEq, serde::Serialize)]
pub struct ErosionSettings {
    /// Erodibility K \[a⁻¹ for m = 0.5, n = 1\] **[earth]** (fitted on Earth, `docs/tuning.md`).
    pub k: f64,
    /// Area exponent m (n = 1) **[source]** Harel et al. (2016) m/n = 0.51 ± 0.12.
    pub m: f64,
    /// Hillslope diffusivity \[m² a⁻¹\] **[source]** Richardson et al. (2019), median of Table DR1.
    pub d: f64,
    /// Time step and run length \[a\] **[choice]**.
    pub dt: f64,
    pub length: f64,
    /// Points (latitude, longitude in degrees) whose closed basins are kept: the lowest pixel of the
    /// depression holding each is an outlet.
    pub keep_basins: Vec<[f64; 2]>,
    /// Restore the cell means on land after each step (default). Off only as a diagnostic: where the
    /// cell grid in the relief comes from (owner's order of 2026-12-18, question 123).
    pub restore_means: bool,
    /// Planet radius \[m\].
    pub radius: f64,
}

impl Default for ErosionSettings {
    fn default() -> Self {
        ErosionSettings {
            // fitted on Earth (docs/tuning.md, 2026-12-18): concavity θ of Earth's moment through a–c equal to
            // ETOPO's at 0.25° (0.189 against 0.187) for the run length below
            k: 1.5e-8,
            m: 0.5,
            d: 4.5e-3,
            dt: 1.0e5,
            length: 1.0e7,
            keep_basins: Vec::new(),
            restore_means: true,
            radius: EARTH_RADIUS_M,
        }
    }
}

/// The 8 neighbours of a pixel and their great-circle distances, on the fine grid.
pub struct Neighbours {
    nlat: usize,
    nlon: usize,
    /// Distance \[m\] of each of the 8 directions, per row.
    dist: Vec<[f64; 8]>,
}

/// Directions: N, NE, E, SE, S, SW, W, NW as (row step, column step).
const DIRS: [(i64, i64); 8] = [
    (-1, 0),
    (-1, 1),
    (0, 1),
    (1, 1),
    (1, 0),
    (1, -1),
    (0, -1),
    (-1, -1),
];

impl Neighbours {
    pub fn new(fine: FineGrid, radius: f64) -> Self {
        let (nlat, nlon) = (fine.nlat, fine.nlon());
        let mut n = Neighbours {
            nlat,
            nlon,
            dist: Vec::new(),
        };
        n.dist = (0..nlat)
            .map(|i| {
                let p = fine.pos(i, 0);
                let mut d = [0.0; 8];
                for (k, dk) in d.iter_mut().enumerate() {
                    let q = n.at(i * nlon, k);
                    let qp = fine.pos(q / nlon, q % nlon);
                    let c = (p[0] * qp[0] + p[1] * qp[1] + p[2] * qp[2]).clamp(-1.0, 1.0);
                    *dk = radius * c.acos();
                }
                d
            })
            .collect();
        n
    }

    /// The neighbour of pixel `w` in direction `k` (across the pole for the first and last rows).
    #[inline]
    pub fn at(&self, w: usize, k: usize) -> usize {
        let (nlat, nlon) = (self.nlat as i64, self.nlon as i64);
        let (i, j) = ((w / self.nlon) as i64, (w % self.nlon) as i64);
        let (mut ii, mut jj) = (i + DIRS[k].0, j + DIRS[k].1);
        if ii < 0 || ii >= nlat {
            // across the pole: the same row, half a turn around
            ii = i;
            jj += nlon / 2;
        }
        (ii * nlon + jj.rem_euclid(nlon)) as usize
    }

    #[inline]
    pub fn dist(&self, w: usize, k: usize) -> f64 {
        self.dist[w / self.nlon][k]
    }
}

#[derive(PartialEq)]
struct Item {
    f: f64,
    n: u64,
    w: u32,
}
impl Eq for Item {}
impl Ord for Item {
    fn cmp(&self, o: &Self) -> Ordering {
        // reversed: BinaryHeap is a max-heap, we pop the lowest (f, n)
        o.f.total_cmp(&self.f).then(o.n.cmp(&self.n))
    }
}
impl PartialOrd for Item {
    fn partial_cmp(&self, o: &Self) -> Option<Ordering> {
        Some(self.cmp(o))
    }
}

/// The ocean: the largest 8-connected set of pixels below 0 (by area). Ties by the lowest pixel index.
pub fn ocean_mask(z: &[f64], nb: &Neighbours, row_area: &[f64]) -> Vec<bool> {
    let n = z.len();
    let nlon = nb.nlon;
    let mut label = vec![u32::MAX; n];
    let mut best = (0.0f64, u32::MAX);
    let mut stack = Vec::new();
    let mut next = 0u32;
    for s in 0..n {
        if z[s] >= 0.0 || label[s] != u32::MAX {
            continue;
        }
        let mut area = 0.0;
        label[s] = next;
        stack.push(s);
        while let Some(w) = stack.pop() {
            area += row_area[w / nlon];
            for k in 0..8 {
                let q = nb.at(w, k);
                if z[q] < 0.0 && label[q] == u32::MAX {
                    label[q] = next;
                    stack.push(q);
                }
            }
        }
        if area > best.0 {
            best = (area, next);
        }
        next += 1;
    }
    label
        .iter()
        .map(|&l| l == best.1 && l != u32::MAX)
        .collect()
}

/// The drainage of a surface: filled heights, receivers, order, area.
pub struct Drainage {
    /// Filled surface (Priority-Flood+ε); outlets: the sea level (ocean) or their own height (kept basins).
    pub filled: Vec<f64>,
    /// Receiver of each pixel (itself for an outlet).
    pub receiver: Vec<u32>,
    /// Land pixels (not outlets) in ascending filled height: receivers before donors.
    pub order: Vec<u32>,
    /// Drainage area \[m²\].
    pub area: Vec<f64>,
}

/// Outlets: the ocean, and for each kept point the lowest pixel of the closed depression that holds it.
/// The depression is found on the surface filled from the ocean alone: from the point down the filled
/// surface (steepest descent) to the first pixel under a lake surface (filled above raw); the lake is the
/// 8-connected set of such pixels around it, and its lowest pixel (ties: lowest index) becomes an outlet at
/// its own height. A point that drains to the sea without crossing a lake keeps nothing. Returns the
/// outlets and the number of basins kept.
pub fn outlets(
    z: &[f64],
    ocean: &[bool],
    fine: FineGrid,
    nb: &Neighbours,
    keep: &[[f64; 2]],
) -> (Vec<bool>, usize) {
    let mut out = ocean.to_vec();
    if keep.is_empty() {
        return (out, 0);
    }
    let filled = fill(z, ocean, ocean, nb);
    let lake = |w: usize| !ocean[w] && filled[w] > z[w];
    let mut kept = 0;
    for &[lat, lon] in keep {
        let i = (((90.0 - lat) / 180.0 * fine.nlat as f64).floor() as usize).min(fine.nlat - 1);
        let j = ((lon.rem_euclid(360.0) / 360.0 * fine.nlon() as f64).floor() as usize)
            .min(fine.nlon() - 1);
        let mut w = i * fine.nlon() + j;
        // down the filled surface to a lake or the sea
        while !ocean[w] && !lake(w) {
            let mut best = (0.0, w);
            for k in 0..8 {
                let q = nb.at(w, k);
                let s = (filled[w] - filled[q]) / nb.dist(w, k);
                if s > best.0 {
                    best = (s, q);
                }
            }
            if best.1 == w {
                break;
            }
            w = best.1;
        }
        if !lake(w) {
            continue;
        }
        // the lake around w and its lowest pixel
        let mut seen = std::collections::HashSet::new();
        let mut stack = vec![w];
        seen.insert(w);
        let mut low = w;
        while let Some(v) = stack.pop() {
            if z[v] < z[low] || (z[v] == z[low] && v < low) {
                low = v;
            }
            for k in 0..8 {
                let q = nb.at(v, k);
                if lake(q) && seen.insert(q) {
                    stack.push(q);
                }
            }
        }
        if !out[low] {
            out[low] = true;
            kept += 1;
        }
    }
    (out, kept)
}

/// The filled surface (Priority-Flood+ε, Barnes et al. 2014): outlets at the sea level (ocean) or their
/// own height; pixels no outlet reaches keep their height.
pub fn fill(z: &[f64], outlet: &[bool], ocean: &[bool], nb: &Neighbours) -> Vec<f64> {
    let n = z.len();
    let mut filled = vec![f64::NAN; n];
    let mut done = vec![false; n];
    let mut heap = BinaryHeap::new();
    let mut count = 0u64;
    for w in 0..n {
        if outlet[w] {
            done[w] = true;
            filled[w] = if ocean[w] { 0.0 } else { z[w] };
            // only outlets next to land enter the queue
            if (0..8).any(|k| !outlet[nb.at(w, k)]) {
                heap.push(Item {
                    f: filled[w],
                    n: count,
                    w: w as u32,
                });
                count += 1;
            }
        }
    }
    while let Some(Item { f, w, .. }) = heap.pop() {
        let w = w as usize;
        for k in 0..8 {
            let q = nb.at(w, k);
            if done[q] {
                continue;
            }
            done[q] = true;
            filled[q] = if z[q] <= f { f.next_up() } else { z[q] };
            heap.push(Item {
                f: filled[q],
                n: count,
                w: q as u32,
            });
            count += 1;
        }
    }
    for w in 0..n {
        if !done[w] {
            filled[w] = z[w];
        }
    }
    filled
}

/// Fill, route, order and accumulate (steps 2–4 of the module doc). `rain` weights the pixel areas (None:
/// 1).
pub fn drainage(
    z: &[f64],
    outlet: &[bool],
    ocean: &[bool],
    nb: &Neighbours,
    pixel_area: &[f64],
    rain: Option<&[f64]>,
) -> Drainage {
    let n = z.len();
    let nlon = nb.nlon;
    let filled = fill(z, outlet, ocean, nb);
    let mut receiver: Vec<u32> = (0..n as u32).collect();
    let mut order: Vec<u32> = Vec::with_capacity(n);
    for w in 0..n {
        if outlet[w] {
            continue;
        }
        let mut best = (0.0, w);
        for k in 0..8 {
            let q = nb.at(w, k);
            let s = (filled[w] - filled[q]) / nb.dist(w, k);
            if s > best.0 {
                best = (s, q);
            }
        }
        receiver[w] = best.1 as u32;
        order.push(w as u32);
    }
    order.sort_by(|&a, &b| {
        filled[a as usize]
            .total_cmp(&filled[b as usize])
            .then(a.cmp(&b))
    });
    let mut area: Vec<f64> = (0..n)
        .map(|w| pixel_area[w / nlon] * rain.map_or(1.0, |r| r[w]))
        .collect();
    for &w in order.iter().rev() {
        let r = receiver[w as usize] as usize;
        if r != w as usize {
            area[r] += area[w as usize];
        }
    }
    Drainage {
        filled,
        receiver,
        order,
        area,
    }
}

/// What step c did.
#[derive(Debug, Clone, PartialEq, serde::Serialize)]
pub struct ErosionReport {
    pub settings: ErosionSettings,
    pub steps: usize,
    pub diffusion_substeps: usize,
    /// Largest |change| of a land pixel in the last step, after the means were restored \[m\].
    pub last_change_max: f64,
    /// Mean incision depth per step on land in the first and last step, before the restore \[m\].
    pub incision_first: f64,
    pub incision_last: f64,
    /// The mean keeping of the last step.
    pub keep_last: KeepReport,
    pub ocean_share: f64,
    pub lake_share: f64,
    pub kept_basins: usize,
    pub volumes: Option<VolumeReport>,
}

/// The fields step c writes.
pub struct Eroded {
    pub z: Vec<f64>,
    /// Land pixels whose receiver is an outlet: the mouth of each river.
    pub mouth: Vec<bool>,
    pub ocean: Vec<bool>,
    pub slope: Vec<f64>,
    pub drainage: Drainage,
    pub lakes: Vec<f64>,
    pub basin: Vec<u32>,
    pub flow_length: Vec<f64>,
    pub report: ErosionReport,
}

/// The slope to the receiver on the raw surface \[m/m\] (0 where the receiver is not lower: outlets and
/// lakes), for the slope–area relation.
pub fn receiver_slope(z: &[f64], d: &Drainage, ocean: &[bool], nb: &Neighbours) -> Vec<f64> {
    (0..z.len())
        .map(|w| {
            let r = d.receiver[w] as usize;
            if r == w {
                return 0.0;
            }
            let base = if ocean[r] { 0.0 } else { z[r] };
            let k = (0..8).find(|&k| nb.at(w, k) == r).unwrap_or(0);
            ((z[w] - base) / nb.dist(w, k)).max(0.0)
        })
        .collect()
}

/// Land pixels whose receiver is an outlet (each a river's mouth).
pub fn mouths(d: &Drainage, outlet: &[bool]) -> Vec<bool> {
    (0..outlet.len())
        .map(|w| !outlet[w] && outlet[d.receiver[w] as usize])
        .collect()
}

/// Lakes, catchments and the flow length of a drainage.
pub fn products(
    z: &[f64],
    d: &Drainage,
    outlet: &[bool],
    nb: &Neighbours,
) -> (Vec<f64>, Vec<u32>, Vec<f64>) {
    let n = z.len();
    let lakes: Vec<f64> = (0..n)
        .map(|w| {
            if outlet[w] {
                0.0
            } else {
                (d.filled[w] - z[w]).max(0.0)
            }
        })
        .collect();
    let mut basin: Vec<u32> = (0..n as u32).collect();
    for &w in &d.order {
        basin[w as usize] = basin[d.receiver[w as usize] as usize];
    }
    // flow length: longest path upstream, in reverse order (donors first)
    let mut len = vec![0.0f64; n];
    for &w in d.order.iter().rev() {
        let w = w as usize;
        let r = d.receiver[w] as usize;
        if r != w {
            let k = (0..8).find(|&k| nb.at(w, k) == r).unwrap_or(0);
            let l = len[w] + nb.dist(w, k);
            if l > len[r] {
                len[r] = l;
            }
        }
    }
    (lakes, basin, len)
}

/// Step c on the relief `z0` (after step b), keeping the region means `target` with `reg`.
/// Check the settings: a positive finite step, a run of at least one step, finite K, m, D.
pub fn check(s: &ErosionSettings) -> Result<(), String> {
    if !(s.dt.is_finite() && s.dt > 0.0) {
        return Err(format!(
            "erosion: dt must be positive and finite, not {}",
            s.dt
        ));
    }
    if !(s.length.is_finite() && s.length >= s.dt) {
        return Err(format!(
            "erosion: length must be finite and at least dt, not {}",
            s.length
        ));
    }
    if !(s.k.is_finite() && s.k >= 0.0 && s.m.is_finite() && s.d.is_finite() && s.d >= 0.0) {
        return Err("erosion: k, m, d must be finite, k and d not negative".into());
    }
    Ok(())
}

/// Step c (settings checked by [`check`]; panics otherwise).
pub fn erode(
    z0: &[f64],
    fine: FineGrid,
    reg: &Regions,
    target: &[f64],
    s: &ErosionSettings,
    rain: Option<&[f64]>,
    volumes: Option<(f64, f64)>,
) -> Eroded {
    check(s).expect("erosion settings");
    let nb = Neighbours::new(fine, s.radius);
    let (nlat, nlon) = (fine.nlat, fine.nlon());
    let r2 = s.radius * s.radius;
    let pixel_area: Vec<f64> = (0..nlat).map(|i| fine.row_area(i) * r2).collect();
    let ocean = ocean_mask(z0, &nb, &reg.row_area);
    let (outlet, kept) = outlets(z0, &ocean, fine, &nb, &s.keep_basins);
    let land: Vec<bool> = outlet.iter().map(|&o| !o).collect();
    // diffusion: explicit sub-steps, D Δt' / Δx² ≤ 0.2 at the narrowest pixel
    let dlat = std::f64::consts::PI / nlat as f64 * s.radius;
    let dlon_min = (0..nlat)
        .map(|i| fine.lat(i).cos() * 2.0 * std::f64::consts::PI / nlon as f64 * s.radius)
        .fold(f64::INFINITY, f64::min);
    let dx_min = dlat.min(dlon_min);
    let sub = ((s.d * s.dt / (dx_min * dx_min)) / 0.2).ceil().max(1.0) as usize;
    let steps = (s.length / s.dt).round().max(0.0) as usize;
    let mut z = z0.to_vec();
    let mut rep = ErosionReport {
        settings: s.clone(),
        steps,
        diffusion_substeps: sub,
        last_change_max: 0.0,
        incision_first: 0.0,
        incision_last: 0.0,
        keep_last: KeepReport::default(),
        ocean_share: reg.global_mean(
            &ocean
                .iter()
                .map(|&o| f64::from(u8::from(o)))
                .collect::<Vec<_>>(),
        ),
        lake_share: 0.0,
        kept_basins: kept,
        volumes: None,
    };
    let land_area: f64 = (0..z.len())
        .filter(|&w| land[w])
        .map(|w| pixel_area[w / nlon])
        .sum();
    let mut lap = vec![0.0; z.len()];
    for step in 0..steps {
        let before = z.clone();
        let d = drainage(&z, &outlet, &ocean, &nb, &pixel_area, rain);
        // incision, receivers first
        for &w in &d.order {
            let w = w as usize;
            let r = d.receiver[w] as usize;
            // a receiver under a lake: the base is the lake's surface, not its floor
            let base = if ocean[r] { 0.0 } else { d.filled[r].max(z[r]) };
            if d.filled[w] > z[w] || base >= z[w] {
                continue; // under a lake surface, or above no lower receiver: routed, not eroded
            }
            let k = (0..8).find(|&k| nb.at(w, k) == r).unwrap_or(0);
            let f = s.k * d.area[w].powf(s.m) * s.dt / nb.dist(w, k);
            z[w] = (z[w] + f * base) / (1.0 + f);
        }
        // hillslope diffusion on land
        if s.d > 0.0 {
            let dt = s.dt / sub as f64;
            for _ in 0..sub {
                for i in 0..nlat {
                    let c = fine.lat(i).cos();
                    let dx = c * 2.0 * std::f64::consts::PI / nlon as f64 * s.radius;
                    let cn = (fine.lat(i) + 0.5 * std::f64::consts::PI / nlat as f64)
                        .cos()
                        .max(0.0);
                    let cs = (fine.lat(i) - 0.5 * std::f64::consts::PI / nlat as f64)
                        .cos()
                        .max(0.0);
                    for j in 0..nlon {
                        let w = i * nlon + j;
                        if !land[w] {
                            lap[w] = 0.0;
                            continue;
                        }
                        let e = z[i * nlon + (j + 1) % nlon];
                        let we = z[i * nlon + (j + nlon - 1) % nlon];
                        let mut l = (e + we - 2.0 * z[w]) / (dx * dx);
                        if i > 0 {
                            l += cn * (z[w - nlon] - z[w]) / (c * dlat * dlat);
                        }
                        if i + 1 < nlat {
                            l += cs * (z[w + nlon] - z[w]) / (c * dlat * dlat);
                        }
                        lap[w] = l;
                    }
                }
                for w in 0..z.len() {
                    z[w] += s.d * dt * lap[w];
                }
            }
        }
        let inc: f64 = (0..z.len())
            .filter(|&w| land[w])
            .map(|w| (before[w] - z[w]) * pixel_area[w / nlon])
            .sum::<f64>()
            / land_area;
        if step == 0 {
            rep.incision_first = inc;
        }
        rep.incision_last = inc;
        if s.restore_means {
            rep.keep_last = reg.keep_means(&mut z, target, Some(&land));
        }
        rep.last_change_max = (0..z.len())
            .filter(|&w| land[w])
            .map(|w| (z[w] - before[w]).abs())
            .fold(0.0, f64::max);
    }
    // the history's land and water volumes (rule Smooth; means::hold_volumes), before the products
    if let Some(v) = volumes {
        let row_area: Vec<f64> = (0..nlat).map(|i| fine.row_area(i)).collect();
        rep.volumes = Some(hold_volumes(&mut z, &row_area, nlon, v));
    }
    let d = drainage(&z, &outlet, &ocean, &nb, &pixel_area, rain);
    let (lakes, basin, flow_length) = products(&z, &d, &outlet, &nb);
    let slope = receiver_slope(&z, &d, &ocean, &nb);
    let mouth = mouths(&d, &outlet);
    let lake_mask: Vec<f64> = lakes
        .iter()
        .map(|&l| f64::from(u8::from(l > LAKE_MIN_DEPTH)))
        .collect();
    rep.lake_share = reg.global_mean(&lake_mask);
    Eroded {
        z,
        mouth,
        ocean,
        slope,
        drainage: d,
        lakes,
        basin,
        flow_length,
        report: rep,
    }
}
