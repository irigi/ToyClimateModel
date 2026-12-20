//! Prognostic vegetation in the 3-D model (PV items 3–6; guide
//! `docs/plans/guides/vegetation-3d.md`, design `docs/pv-vegetation-design.md`).
//!
//! The pattern is the single column's (`scm/vegetation.rs`): after every physics step the land
//! points' `tas`, precipitation and "snow free" go into a [`ClimateAccumulator`]; when a
//! climatology is complete the fractions move, **between** steps (design note §7, guide trap
//! T5), so the next step sees one consistent set of surface parameters.
//! - **asynchronous** (default): the climatology spans `years` orbits. With `init =
//!   "diagnosed"` the first one is run bare and the fractions are then set to its equilibrium.
//!   Each later one gives the accelerated step x ← x + w (x* − x) of every land point. The
//!   iteration ends when the largest change over land is below `tolerance` (converged) or after
//!   `max_iterations` steps (not converged); after that the fractions stay fixed and the run
//!   goes on with them. Every step records the largest change, the 95th percentile and the
//!   area mean over land, each land point weighted by cell area × land fraction (traps T1, T6).
//! - **synchronous**: the climatology spans one orbit; at every day boundary the fractions take
//!   one exact daily step towards the equilibrium of the last completed orbit.
//!
//! The step length given to the accumulator is the model's Δt, not the physics' 2Δt (each
//! step advances the time by Δt). Precipitation is the exchange's rain + snow; "snow free"
//! means no snow on the land at the end of the step, as in the column model. Everything here
//! is restart state ([`PeVegetation::save_arrays`]).

use super::Primitive;
use crate::config::{Coupling, VegetationConfig};
use crate::physics::driver::Exchange as X;
use crate::surface::vegetation::climate::AsyncSettings;
use crate::surface::vegetation::{AnnualClimate, ClimateAccumulator, Init, Vegetation, DAY};
use crate::surface::Surface;
use serde::Serialize;

/// Number of equal parts of the orbit for the growing degree-days (SPEC.md §9.4.9).
const PARTS: usize = 12;

/// One step of the vegetation: when, and how much the fractions moved over land.
#[derive(Debug, Clone, Copy, PartialEq, Serialize)]
pub struct VegStep {
    /// Model time at the end of the climatology \[days\].
    pub day: f64,
    /// Largest max(|Δf|, |Δv|) over land points.
    pub largest: f64,
    /// Area-weighted 95th percentile and mean of max(|Δf|, |Δv|) over land.
    pub p95: f64,
    pub mean: f64,
    /// Land-area means of f, v and the bucket capacity \[kg m⁻²\] after the step.
    pub tree: f64,
    pub vegetated: f64,
    pub bucket_capacity: f64,
}

/// The vegetation controller of the 3-D model.
#[derive(Debug, Clone)]
pub struct PeVegetation {
    pub coupling: Coupling,
    pub settings: AsyncSettings,
    pub acc: ClimateAccumulator,
    /// Cell area × land fraction per point (0: no land) \[relative\].
    weight: Vec<f64>,
    /// Climatology of the last completed span (synchronous coupling).
    pub last: Option<Vec<AnnualClimate>>,
    /// `init = "diagnosed"` still waiting for its first climatology.
    pub diagnose: bool,
    /// Model time at which the diagnosed start took its equilibrium \[days\].
    pub diagnosed_day: Option<f64>,
    /// The accelerated steps so far (asynchronous) and whether the iteration has ended.
    pub steps: Vec<VegStep>,
    pub done: bool,
    pub converged: bool,
    /// `init_at_restart`: a restart without vegetation starts it from `init`.
    pub init_at_restart: bool,
    init: Init,
    /// Land points that are glacier by the `[surface.land] ice` map (None: no map).
    glacier: Option<Vec<bool>>,
    nlat: usize,
    nlon: usize,
    tas: Vec<f64>,
    precip: Vec<f64>,
    snow_free: Vec<bool>,
}

impl PeVegetation {
    /// Build for `n` points with area weights `row_weight` per latitude row (`nlon` points per
    /// row); sets the surface's vegetation from `init` and refills the land buckets to the
    /// same fraction of the vegetation's capacity. `year` \[s\]: the orbital period.
    pub fn setup(
        vc: &VegetationConfig,
        sfc: &mut Surface,
        row_weight: &[f64],
        nlon: usize,
        year: f64,
        glacier: Option<Vec<bool>>,
    ) -> Result<Self, String> {
        let n = sfc.len();
        let coupling = vc.coupling()?;
        let init = vc.init()?;
        sfc.vegetation = Some(Vegetation::new(vc.params()?, n));
        start(&init, sfc, row_weight.len(), nlon, glacier.as_deref())?;
        let settings = vc.async_settings();
        let span = match coupling {
            Coupling::Synchronous => 1,
            Coupling::Asynchronous => settings.years,
        };
        // a glacier of the ice map is no vegetation point: weight 0 (not stepped, not counted)
        let weight = (0..n)
            .map(|p| match &glacier {
                Some(g) if g[p] => 0.0,
                _ => row_weight[p / nlon] * sfc.land_fraction[p],
            })
            .collect();
        Ok(PeVegetation {
            coupling,
            settings,
            acc: ClimateAccumulator::new(year, PARTS, span, n),
            weight,
            last: None,
            diagnose: init == Init::Diagnosed,
            init,
            glacier,
            nlat: row_weight.len(),
            nlon,
            diagnosed_day: None,
            steps: Vec::new(),
            done: false,
            converged: false,
            init_at_restart: vc.init_at_restart,
            tas: vec![0.0; n],
            precip: vec![0.0; n],
            snow_free: vec![false; n],
        })
    }

    /// Start the fractions again from `init` on the surface as it is now (a restart written
    /// with the vegetation off: its snow decides the glaciers, its buckets are rescaled).
    pub fn restart_from_init(&self, sfc: &mut Surface) -> Result<(), String> {
        start(
            &self.init,
            sfc,
            self.nlat,
            self.nlon,
            self.glacier.as_deref(),
        )
    }

    /// Set f = v = 0 on the glaciers of the ice map that hold vegetation (after a restart
    /// written without this map); returns how many there were.
    pub fn clear_glaciers(&self, sfc: &mut Surface) -> usize {
        let (Some(g), Some(veg)) = (self.glacier.as_ref(), sfc.vegetation.as_mut()) else {
            return 0;
        };
        let mut n = 0;
        for p in 0..g.len() {
            if g[p] && (veg.tree[p] != 0.0 || veg.vegetated[p] != 0.0) {
                veg.set(p, 0.0, 0.0);
                n += 1;
            }
        }
        if n > 0 {
            log::warn!(
                "vegetation: the restart had vegetation on {n} glacier points of the ice map; \
                 set bare (their excess bucket water leaves as runoff)"
            );
        }
        n
    }

    fn is_land(&self, p: usize) -> bool {
        self.weight[p] > 0.0
    }

    /// Land-area means of f, v and the bucket capacity.
    fn land_means(&self, sfc: &Surface) -> (f64, f64, f64) {
        let veg = sfc.vegetation.as_ref().expect("vegetation");
        let (mut w, mut f, mut v, mut c) = (0.0, 0.0, 0.0, 0.0);
        for (p, &wp) in self.weight.iter().enumerate() {
            if wp > 0.0 {
                w += wp;
                f += wp * veg.tree[p];
                v += wp * veg.vegetated[p];
                c += wp * sfc.bucket_capacity(p);
            }
        }
        if w > 0.0 {
            (f / w, v / w, c / w)
        } else {
            (0.0, 0.0, 0.0)
        }
    }

    /// The accelerated step towards the climatology's equilibrium on every land point, with
    /// its statistics.
    fn async_step(&mut self, sfc: &mut Surface, clim: &[AnnualClimate], day: f64) {
        let w = self.settings.relaxation;
        let veg = sfc.vegetation.as_mut().expect("vegetation");
        let mut changes: Vec<(f64, f64)> = Vec::new();
        for (p, c) in clim.iter().enumerate() {
            if self.weight[p] > 0.0 {
                let target = veg.params.equilibrium(c);
                changes.push((veg.jump(p, target, w), self.weight[p]));
            }
        }
        let (tree, vegetated, bucket_capacity) = self.land_means(sfc);
        let s = change_stats(changes);
        let step = VegStep {
            day,
            largest: s.0,
            p95: s.1,
            mean: s.2,
            tree,
            vegetated,
            bucket_capacity,
        };
        log::info!(
            "vegetation step {} at day {day:.1}: largest change {:.4}, 95th percentile {:.4}, \
             land mean {:.4}; land means f {tree:.3}, v {vegetated:.3}, bucket {bucket_capacity:.1}",
            self.steps.len() + 1,
            step.largest,
            step.p95,
            step.mean
        );
        self.steps.push(step);
        if step.largest < self.settings.tolerance {
            self.converged = true;
            self.done = true;
        } else if self.steps.len() >= self.settings.max_iterations {
            self.done = true;
        }
    }

    /// Restart state: the accumulator, the last climatology, the flags and the steps so far.
    pub fn save_arrays(&self) -> Vec<(&'static str, Vec<f64>)> {
        let mut a = self.acc.save_arrays();
        a.push((
            "veg_ctl",
            vec![
                self.diagnose as u8 as f64,
                self.done as u8 as f64,
                self.converged as u8 as f64,
                self.diagnosed_day.unwrap_or(-1.0),
                self.last.is_some() as u8 as f64,
            ],
        ));
        let mut st = Vec::with_capacity(7 * self.steps.len());
        for s in &self.steps {
            st.extend([
                s.day,
                s.largest,
                s.p95,
                s.mean,
                s.tree,
                s.vegetated,
                s.bucket_capacity,
            ]);
        }
        a.push(("veg_steps", st));
        if let Some(last) = &self.last {
            let mut l = Vec::with_capacity(4 * last.len());
            for c in last {
                l.extend([c.t_mean, c.gdd0, c.precip, c.snow_free]);
            }
            a.push(("veg_last", l));
        }
        a
    }

    /// Restore from [`Self::save_arrays`].
    pub fn load_arrays(
        &mut self,
        mut get: impl FnMut(&str) -> Result<Vec<f64>, String>,
    ) -> Result<(), String> {
        self.acc.load_arrays(&mut get)?;
        let ctl = get("veg_ctl")?;
        if ctl.len() < 5 {
            return Err("veg_ctl: wrong length".into());
        }
        self.diagnose = ctl[0] != 0.0;
        self.done = ctl[1] != 0.0;
        self.converged = ctl[2] != 0.0;
        self.diagnosed_day = (ctl[3] >= 0.0).then_some(ctl[3]);
        let mut st = get("veg_steps")?;
        // the restart packs f64 values two per complex number in the f64 build, so an odd count
        // (an odd number of steps) comes back with one zero after it: that is not a ragged tail
        let whole = st.len() / 7 * 7;
        let pad = std::mem::size_of::<crate::Real>() == 8
            && st.len() == whole + 1
            && whole % 2 == 1
            && st[whole] == 0.0;
        if pad {
            st.truncate(whole);
        }
        if st.len() != whole {
            return Err(format!(
                "restart refused: veg_steps holds {} values, not a whole number of steps of 7 \
                 (day, largest, p95, mean, tree, vegetated, bucket capacity)",
                st.len()
            ));
        }
        self.steps = st
            .as_chunks::<7>()
            .0
            .iter()
            .map(|s| VegStep {
                day: s[0],
                largest: s[1],
                p95: s[2],
                mean: s[3],
                tree: s[4],
                vegetated: s[5],
                bucket_capacity: s[6],
            })
            .collect();
        self.last = if ctl[4] != 0.0 {
            let l = get("veg_last")?;
            let n = self.weight.len();
            if l.len() != 4 * n {
                return Err(format!(
                    "restart refused: veg_last holds {} values, not 4 per grid point ({})",
                    l.len(),
                    4 * n
                ));
            }
            Some(
                l.as_chunks::<4>()
                    .0
                    .iter()
                    .take(n)
                    .map(|c| AnnualClimate {
                        t_mean: c[0],
                        gdd0: c[1],
                        precip: c[2],
                        snow_free: c[3],
                    })
                    .collect(),
            )
        } else {
            None
        };
        Ok(())
    }

    /// The record for `run_health.json`.
    pub fn report(&self) -> serde_json::Value {
        let mut r = serde_json::json!({
            "coupling": match self.coupling {
                Coupling::Asynchronous => "asynchronous",
                Coupling::Synchronous => "synchronous",
            },
            "note": "equilibrium of the asynchronous coupling, not a transient (SPEC.md §9.4.10)",
            "tolerance": self.settings.tolerance,
            "relaxation": self.settings.relaxation,
            "diagnosed_day": self.diagnosed_day,
            "steps": self.steps,
            "done": self.done,
            "converged": self.converged,
        });
        // only with an ice map, so a run without one keeps its record unchanged
        if let Some(g) = &self.glacier {
            r["ice_glacier_points"] = g.iter().filter(|&&x| x).count().into();
        }
        r
    }
}

/// Set the fractions of `sfc.vegetation` (which must exist) from `init`: forest on land below
/// the snow cap, bare for desert and diagnosed, or a map; f = v = 0 on the glaciers of the
/// ice map (`glacier`, any `init`); then rescale every land bucket, which
/// holds water for the fixed capacity (`Surface::set_land`, or a vegetation-off restart), to the
/// same fraction of the vegetation's capacity.
fn start(
    init: &Init,
    sfc: &mut Surface,
    nlat: usize,
    nlon: usize,
    glacier: Option<&[bool]>,
) -> Result<(), String> {
    let n = sfc.len();
    let map = match init {
        Init::Map(file) => Some(read_map(file, nlat, nlon)?),
        _ => None,
    };
    let land: Vec<bool> = (0..n).map(|p| sfc.land_fraction[p] > 0.0).collect();
    let cap = sfc.params.snow_cap;
    let snow = sfc.snow.clone();
    let veg = sfc.vegetation.as_mut().expect("vegetation");
    for p in 0..n {
        let (f, v) = match (init, &map) {
            _ if !land[p] => (0.0, 0.0),
            _ if glacier.is_some_and(|g| g[p]) => (0.0, 0.0),
            (Init::Forest, _) if snow[p] < cap => (1.0, 1.0),
            (_, Some((f, v))) => (f[p], v[p]),
            _ => (0.0, 0.0),
        };
        veg.set(p, f, v);
    }
    let fixed = sfc.params.bucket_capacity;
    for p in 0..n {
        if land[p] && fixed > 0.0 {
            sfc.bucket[p] = sfc.bucket[p] / fixed * sfc.bucket_capacity(p);
        }
    }
    Ok(())
}

/// Land-ice fraction from which a land cell is glacier for the vegetation (ruling R8).
pub const ICE_GLACIER: f64 = 0.5;

/// The `[surface.land] ice` map: a `.npy` (f64 or f32) of shape \[nlat, nlon\] on the run's
/// Gaussian grid, the land-ice fraction of each cell's land, row 0 north, column 0 at 0° E.
/// Refuses another shape and values outside \[0, 1\] or not finite.
pub fn read_ice(file: &str, nlat: usize, nlon: usize) -> Result<Vec<f64>, String> {
    let path = std::path::Path::new(file);
    let (data, shape) = match crate::io::npy::read::<f64>(path) {
        Ok(x) => x,
        Err(_) => {
            let (d, s) = crate::io::npy::read::<f32>(path)
                .map_err(|e| format!("[surface.land] ice map {file}: {e}"))?;
            (d.into_iter().map(f64::from).collect(), s)
        }
    };
    if shape != [nlat, nlon] {
        return Err(format!(
            "[surface.land] ice map {file}: shape {shape:?}, expected [{nlat}, {nlon}] (land-ice \
             fraction on this run's grid)"
        ));
    }
    if let Some(x) = data.iter().find(|x| !(0.0..=1.0).contains(*x)) {
        return Err(format!(
            "[surface.land] ice map {file}: value {x} outside [0, 1]"
        ));
    }
    Ok(data)
}

/// A start map for `init = "map:<file>"`: a `.npy` array (f64 or f32) of shape
/// \[2, nlat, nlon\] on the run's Gaussian grid, tree fraction f then vegetated fraction v of the
/// land, row 0 north, column 0 at 0° E. Refuses another shape and values outside \[0, 1\] or
/// not finite; f > v is clamped to v (as every state is).
pub fn read_map(file: &str, nlat: usize, nlon: usize) -> Result<(Vec<f64>, Vec<f64>), String> {
    let path = std::path::Path::new(file);
    let (data, shape) = match crate::io::npy::read::<f64>(path) {
        Ok(x) => x,
        Err(_) => {
            let (d, s) = crate::io::npy::read::<f32>(path)
                .map_err(|e| format!("[vegetation] init map {file}: {e}"))?;
            (d.into_iter().map(f64::from).collect(), s)
        }
    };
    if shape != [2, nlat, nlon] {
        return Err(format!(
            "[vegetation] init map {file}: shape {shape:?}, expected [2, {nlat}, {nlon}] (tree and \
             vegetated fraction on this run's grid)"
        ));
    }
    if let Some(x) = data.iter().find(|x| !(0.0..=1.0).contains(*x)) {
        return Err(format!(
            "[vegetation] init map {file}: value {x} outside [0, 1]"
        ));
    }
    let n = nlat * nlon;
    Ok((data[..n].to_vec(), data[n..].to_vec()))
}

/// Largest, area-weighted 95th percentile and area-weighted mean of (change, weight) pairs.
fn change_stats(mut c: Vec<(f64, f64)>) -> (f64, f64, f64) {
    if c.is_empty() {
        return (0.0, 0.0, 0.0);
    }
    c.sort_by(|a, b| a.0.total_cmp(&b.0));
    let wt: f64 = c.iter().map(|x| x.1).sum();
    let mean = c.iter().map(|x| x.0 * x.1).sum::<f64>() / wt;
    let mut cum = 0.0;
    let mut p95 = c[c.len() - 1].0;
    for &(x, w) in &c {
        cum += w;
        if cum >= 0.95 * wt {
            p95 = x;
            break;
        }
    }
    (c[c.len() - 1].0, p95, mean)
}

impl Primitive {
    /// After the surface step of a physics step from `t0` of length `dt` (= Δt): accumulate
    /// the climate and move the fractions when a climatology completes (asynchronous) or at
    /// day boundaries (synchronous).
    pub(super) fn vegetation_after_step(&mut self, t0: f64, dt: f64) {
        let (Some(vc), Some(sfc)) = (self.vegetation.as_mut(), self.surface.as_mut()) else {
            return;
        };
        if vc.done {
            return;
        }
        let tas_id = self
            .physics
            .registry
            .id("tas")
            .expect("tas checked at set-up");
        let tas_grid = &self.physics.diag[tas_id.0];
        let ex = &self.physics.exchange;
        for p in 0..vc.weight.len() {
            if vc.is_land(p) {
                vc.tas[p] = tas_grid[p] as f64;
                vc.precip[p] = ex[p * X::N + X::PRECIP];
                vc.snow_free[p] = sfc.snow[p] <= 0.0;
            }
        }
        let PeVegetation {
            acc,
            tas,
            precip,
            snow_free,
            ..
        } = &mut *vc;
        let clim = acc.add(t0, dt, tas, precip, snow_free);
        let day = (t0 + dt) / DAY;
        if let Some(c) = clim {
            if vc.diagnose {
                let veg = sfc.vegetation.as_mut().expect("vegetation");
                for (p, cp) in c.iter().enumerate() {
                    if vc.weight[p] > 0.0 {
                        let (f, v) = veg.params.equilibrium(cp);
                        veg.set(p, f, v);
                    }
                }
                vc.diagnose = false;
                vc.diagnosed_day = Some(day);
                log::info!("vegetation: diagnosed start took its equilibrium at day {day:.1}");
            } else if vc.coupling == Coupling::Asynchronous {
                vc.async_step(sfc, &c, day);
            }
            vc.last = Some(c);
        }
        if vc.coupling == Coupling::Synchronous {
            let days = ((t0 + dt) / DAY).floor() - (t0 / DAY).floor();
            if let (true, Some(last)) = (days > 0.0, vc.last.as_ref()) {
                let veg = sfc.vegetation.as_mut().expect("vegetation");
                for (p, c) in last.iter().enumerate() {
                    if vc.weight[p] > 0.0 {
                        let target = veg.params.equilibrium(c);
                        veg.relax(p, target, days * DAY);
                    }
                }
            }
        }
    }
}

/// Set up prognostic vegetation for `m` from the config; checks that the model has a surface
/// with land, an orbit and a `tas` diagnostic.
/// `ice`: the `[surface.land] ice` map (land-ice fraction), if any.
pub fn setup(m: &mut Primitive, vc: &VegetationConfig, ice: Option<&str>) -> Result<(), String> {
    let year = m
        .orbit
        .as_ref()
        .map(|o| o.year)
        .ok_or("[vegetation] needs an [orbit] (the climatology spans orbits)")?;
    if m.physics.registry.id("tas").is_none() {
        return Err("[vegetation] needs the world physics (the boundary layer's `tas`)".into());
    }
    let nlon = m.tr.nlon();
    let rows: Vec<f64> = m.tr.grid.weights.clone();
    let sfc = m
        .surface
        .as_mut()
        .ok_or("[vegetation] needs a [surface] block")?;
    if !sfc.land_fraction.iter().any(|&f| f > 0.0) {
        return Err("[vegetation] needs land (the surface has none)".into());
    }
    let glacier = match ice {
        Some(file) => {
            let f = read_ice(file, rows.len(), nlon)?;
            let g: Vec<bool> = (0..sfc.len())
                .map(|p| sfc.land_fraction[p] > 0.0 && f[p] >= ICE_GLACIER)
                .collect();
            log::info!(
                "vegetation: {} of {} land points are glacier by the land-ice map {file}",
                g.iter().filter(|&&x| x).count(),
                sfc.land_fraction.iter().filter(|&&x| x > 0.0).count()
            );
            Some(g)
        }
        None => None,
    };
    m.vegetation = Some(PeVegetation::setup(vc, sfc, &rows, nlon, year, glacier)?);
    Ok(())
}
