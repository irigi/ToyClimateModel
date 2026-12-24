//! Sequential column physics driver (SPEC.md §9.3.3).
//!
//! For every column (latitude rows in parallel) the driver copies the n−1 state into a
//! [`ColumnState`], fills the surface tiles, runs the schemes in order, and collects
//! - the tendencies (final − initial)/Δt_p for the dynamics,
//! - the schemes' diagnostics (registry with typed ids),
//! - what the surface needs afterwards ([`Exchange`] slots: new tile temperatures, u*,
//!   precipitation, evaporation, and the energy-budget fluxes at the top and the surface).
//!
//! Buffers are allocated once; each rayon job owns its column scratch and [`Workspace`].

use super::column::{ColumnCtx, ColumnScheme, ColumnState, SurfaceExchange, Workspace};
use super::condensation::Condensable;
use crate::planet::Planet;
use crate::primitive::state::{Grid3, Grids, PeState};
use crate::primitive::vertical::SigmaLevels;
use crate::spectral::Transform;
use crate::surface::{Surface, MAX_TILES};
use crate::system::orbit::Orbit;
use crate::Real;
use rayon::prelude::*;
use std::ops::Range;
use std::sync::atomic::{AtomicU64, Ordering};

/// Typed handle of a registered diagnostic.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct DiagId(pub usize);

/// The diagnostics the schemes declare, in scheme order. Built once; consumers look
/// diagnostics up by [`DiagId`].
#[derive(Debug, Clone, Default)]
pub struct DiagRegistry {
    names: Vec<&'static str>,
    /// Slots of each scheme.
    ranges: Vec<Range<usize>>,
    /// Components of the total precipitation (names `precip_*`), in registry order.
    precip_parts: Vec<DiagId>,
    /// Outgoing longwave radiation (corrected by the surface solve's extra emission).
    olr: Option<DiagId>,
}

impl DiagRegistry {
    pub fn new(schemes: &[Box<dyn ColumnScheme>]) -> Self {
        let mut r = DiagRegistry::default();
        for s in schemes {
            let start = r.names.len();
            r.names.extend_from_slice(s.diagnostics());
            r.ranges.push(start..r.names.len());
        }
        r.precip_parts = (0..r.names.len())
            .filter(|&i| r.names[i].starts_with("precip_"))
            .map(DiagId)
            .collect();
        r.olr = r.id("olr");
        r
    }
    /// Number of diagnostics.
    pub fn len(&self) -> usize {
        self.names.len()
    }
    pub fn is_empty(&self) -> bool {
        self.names.is_empty()
    }
    /// All names, in slot order.
    pub fn names(&self) -> &[&'static str] {
        &self.names
    }
    /// The first diagnostic with this name.
    pub fn id(&self, name: &str) -> Option<DiagId> {
        self.names.iter().position(|n| *n == name).map(DiagId)
    }
    pub fn name(&self, id: DiagId) -> &'static str {
        self.names[id.0]
    }
    /// Components of the total precipitation.
    pub fn precip_parts(&self) -> &[DiagId] {
        &self.precip_parts
    }
}

/// Per-point exchange slots written by the driver (`[point][slot]`, f64).
pub struct Exchange;

impl Exchange {
    /// Per tile slot s (`crate::surface::SLOT_*`): new temperature `TS + s` \[K\], heat into
    /// the tile body `GROUND + s` and melt `MELT + s` \[W m⁻²\], evaporation `TEVAP + s`
    /// \[kg m⁻² s⁻¹\].
    pub const TS: usize = 0;
    pub const GROUND: usize = MAX_TILES;
    pub const TEVAP: usize = 2 * MAX_TILES;
    pub const MELT: usize = 3 * MAX_TILES;
    pub const USTAR: usize = 4 * MAX_TILES;
    /// Rain + snow and evaporation, cell means \[kg m⁻² s⁻¹\].
    pub const PRECIP: usize = 4 * MAX_TILES + 1;
    pub const EVAP: usize = 4 * MAX_TILES + 2;
    /// Net downward flux at the top of the atmosphere and the energy leaving the
    /// atmosphere at the bottom \[W m⁻²\]; their difference is the atmosphere's source.
    pub const TOA_NET: usize = 4 * MAX_TILES + 3;
    pub const SFC_NET: usize = 4 * MAX_TILES + 4;
    /// Rain and snow reaching the surface \[kg m⁻² s⁻¹\].
    pub const RAIN: usize = 4 * MAX_TILES + 5;
    pub const SNOW: usize = 4 * MAX_TILES + 6;
    /// Cell-mean surface stress on the surface (the momentum flux out of the atmosphere)
    /// \[N m⁻²\], for the Ekman transport of the ocean (P6a).
    pub const TAUX: usize = 4 * MAX_TILES + 7;
    pub const TAUY: usize = 4 * MAX_TILES + 8;
    /// Surface stress on the water part of the cell (open water and sea ice) \[N m⁻²\], for the
    /// wind-driven ocean (P6b); 0 without water.
    pub const TAUX_SEA: usize = 4 * MAX_TILES + 9;
    pub const TAUY_SEA: usize = 4 * MAX_TILES + 10;
    pub const N: usize = 4 * MAX_TILES + 11;
}

/// Physics tendencies per level: cos φ-weighted (du, dv), dT and tracer tendencies.
pub struct PhysTend {
    pub du: Grid3,
    pub dv: Grid3,
    pub dt: Grid3,
    /// One `[lev][point]` field per tracer.
    pub dq: Vec<Grid3>,
}

/// Read-only inputs of one physics call.
pub struct DriverCtx<'a> {
    pub tr: &'a Transform,
    pub planet: &'a Planet,
    pub cond: Option<&'a Condensable>,
    /// Surface geopotential on the grid \[m² s⁻²\].
    pub phis_grid: &'a [Real],
    pub surface: Option<&'a Surface>,
    pub orbit: Option<&'a Orbit>,
    /// Model time \[s\].
    pub time: f64,
    /// Length of the step the tendencies are applied over \[s\].
    pub dt: f64,
}

/// One row's output slices: (row, ((((tendencies, diagnostics), exchange), memory),
/// moisture budget), heat budget), vapour budget)).
type RowJob<'a> = (
    usize,
    (
        (
            (
                (
                    ((&'a mut [Real], &'a mut [Real]), &'a mut [f64]),
                    &'a mut [Real],
                ),
                &'a mut [f64],
            ),
            &'a mut [f64],
        ),
        &'a mut [f64],
    ),
);

/// Column scratch of one job.
struct ColumnScratch {
    st: ColumnState,
    sfc: SurfaceExchange,
    work: Workspace,
    p: Vec<f64>,
    dp: Vec<f64>,
    ph: Vec<f64>,
    diag: Vec<f64>,
    /// ω and the per-level scratch of its computation (empty unless needed).
    omega: Vec<f64>,
    div: Vec<f64>,
    vg: Vec<f64>,
    /// Moisture budget: tracer-0 tendency accumulated up to the previous scheme (empty
    /// unless the budget is on).
    qprev: Vec<f64>,
    /// Heat budget: temperature tendency and its shortwave part up to the previous scheme
    /// (empty unless the budget is on).
    tprev: Vec<f64>,
    swprev: Vec<f64>,
    /// Vapour budget: tracer-0 tendency up to the previous scheme (empty unless on).
    vprev: Vec<f64>,
}

/// The column physics of a model and everything it needs between calls.
pub struct PhysicsDriver {
    pub schemes: Vec<Box<dyn ColumnScheme>>,
    pub registry: DiagRegistry,
    /// Latest diagnostics, `[diagnostic][point]`.
    pub diag: Grid3,
    /// Latest tendencies.
    pub tend: PhysTend,
    /// Latest exchange slots `[point][Exchange::N]`.
    pub exchange: Vec<f64>,
    sigma: Vec<f64>,
    sigma_half: Vec<f64>,
    ntracers: usize,
    /// Grid fields of the state the physics sees.
    grids: Grids,
    /// Per-row column outputs `[row][lon][du | dv | dT | dq]`.
    row_out: Vec<Real>,
    /// Per-row diagnostics `[row][lon][diag]` (at least one slot per column).
    row_diag: Vec<Real>,
    insol: Vec<Real>,
    coszen: Vec<Real>,
    /// Per-column memory kept between physics steps (`[point][mem_len]`, at least one slot
    /// per point; see [`ColumnScheme::memory`]); part of the restart state.
    memory: Vec<Real>,
    mem_len: usize,
    /// Length of the held block of one scheme ([`ColumnScheme::held`]), stored after the
    /// shared memory in each point's slot (`[point][mem_len + held_len]`).
    held_len: usize,
    /// The σ levels, kept when a scheme needs ω ([`ColumnScheme::needs_omega`]).
    omega_levels: Option<SigmaLevels>,
    /// Profiling only: thread time per scheme, then the column set-up and copy-out \[ns\],
    /// summed over the rayon workers. Timing reads the clock only; the results are the same
    /// with profiling on or off.
    scheme_ns: Option<Vec<AtomicU64>>,
    /// Moisture budget (diagnostic only, [`Self::set_moisture_budget`]): per row, scheme and
    /// level the zonal sum Σ_i (∂q/∂t)_scheme Δp_i of tracer 0 \[Pa s⁻¹\] of the latest
    /// call, `[row][scheme][lev]`; one unused slot per row when off.
    pub row_qbudget: Vec<f64>,
    qb_len: usize,
    /// Heat budget (diagnostic only, [`Self::set_heat_budget`]): the temperature tendency
    /// \[K s⁻¹\] of the latest call, `[lat][scheme][lev][lon]`; a scheme's own part without
    /// shortwave heating, which is the last "scheme". One unused slot per row when off.
    pub row_tbudget: Vec<f64>,
    tb_len: usize,
    /// Vapour budget (diagnostic only, [`Self::set_vapour_budget`]): the tracer-0 tendency
    /// \[kg kg⁻¹ s⁻¹\] of each scheme in the latest call, `[lat][scheme][lev][lon]`. One unused
    /// slot per row when off.
    pub row_vbudget: Vec<f64>,
    vb_len: usize,
}

impl PhysicsDriver {
    pub fn new(
        schemes: Vec<Box<dyn ColumnScheme>>,
        tr: &Transform,
        levels: &SigmaLevels,
        ntracers: usize,
    ) -> Self {
        let (n, l) = (tr.ngrid(), levels.nlev);
        let registry = DiagRegistry::new(&schemes);
        let z = Grid3::filled(l, n, 0.0);
        let active = !schemes.is_empty();
        let w = (3 + ntracers) * l;
        let mem_len = schemes.iter().map(|s| s.memory(l)).max().unwrap_or(0);
        let held_len = schemes.iter().map(|s| s.held(l)).max().unwrap_or(0);
        PhysicsDriver {
            memory: vec![
                0.0;
                if active {
                    n * (mem_len + held_len).max(1)
                } else {
                    0
                }
            ],
            mem_len,
            held_len,
            diag: Grid3::filled(registry.len(), n, 0.0),
            tend: PhysTend {
                du: z.clone(),
                dv: z.clone(),
                dt: z.clone(),
                dq: vec![z; ntracers],
            },
            exchange: vec![0.0; if active { n * Exchange::N } else { 0 }],
            sigma: levels.full.clone(),
            sigma_half: levels.half.clone(),
            ntracers,
            grids: Grids::new(if active { l } else { 0 }, n, 0),
            row_out: vec![0.0; if active { n * w } else { 0 }],
            row_diag: vec![0.0; if active { n * registry.len().max(1) } else { 0 }],
            insol: vec![0.0; n],
            coszen: vec![0.0; n],
            registry,
            omega_levels: schemes
                .iter()
                .any(|s| s.needs_omega())
                .then(|| levels.clone()),
            schemes,
            scheme_ns: None,
            row_qbudget: vec![0.0; tr.nlat()],
            qb_len: 0,
            row_tbudget: vec![0.0; tr.nlat()],
            tb_len: 0,
            row_vbudget: vec![0.0; tr.nlat()],
            vb_len: 0,
        }
    }

    /// Record the temperature tendency of each scheme at every point
    /// ([`Self::row_tbudget`]); diagnostic only, the results are the same on or off.
    pub fn set_heat_budget(&mut self, nlat: usize) {
        let nlon = self.insol.len() / nlat.max(1);
        self.tb_len = (self.schemes.len() + 1) * self.sigma.len() * nlon;
        self.row_tbudget = vec![0.0; nlat * self.tb_len];
    }

    /// Record the tracer-0 tendency of each scheme at every point
    /// ([`Self::row_vbudget`]); diagnostic only, the results are the same on or off.
    pub fn set_vapour_budget(&mut self, nlat: usize) {
        let nlon = self.insol.len() / nlat.max(1);
        self.vb_len = self.schemes.len() * self.sigma.len() * nlon;
        self.row_vbudget = vec![0.0; nlat * self.vb_len.max(1)];
    }

    /// Record the tracer-0 tendency of each scheme as zonal sums per level
    /// ([`Self::row_qbudget`]); diagnostic only, the results are the same on or off.
    pub fn set_moisture_budget(&mut self, nlat: usize) {
        self.qb_len = self.schemes.len() * self.sigma.len();
        self.row_qbudget = vec![0.0; nlat * self.qb_len.max(1)];
    }

    /// Slots per row of [`Self::row_qbudget`] (schemes × levels; 0 when off).
    pub fn qbudget_len(&self) -> usize {
        self.qb_len
    }

    /// Turn the per-scheme timers on or off (see [`Self::scheme_profile`]).
    pub fn set_profiling(&mut self, on: bool) {
        self.scheme_ns = on.then(|| {
            (0..self.schemes.len() + 1)
                .map(|_| AtomicU64::new(0))
                .collect()
        });
    }

    /// Thread time per scheme and for the column set-up and copy-out (`"column io"`) \[s\],
    /// summed over the rayon workers; empty unless profiling is on.
    pub fn scheme_profile(&self) -> Vec<(&'static str, f64)> {
        let Some(ns) = &self.scheme_ns else {
            return Vec::new();
        };
        let names = self.schemes.iter().map(|s| s.name()).chain(["column io"]);
        names
            .zip(ns)
            .map(|(n, t)| (n, t.load(Ordering::Relaxed) as f64 * 1e-9))
            .collect()
    }

    pub fn is_empty(&self) -> bool {
        self.schemes.is_empty()
    }

    /// The per-column memory (`[point][slot]`), empty when no scheme keeps any.
    pub fn memory(&self) -> &[Real] {
        if self.mem_len + self.held_len == 0 {
            &[]
        } else {
            &self.memory
        }
    }

    /// (slots of the schemes' own memory per point, slots per point in [`Self::memory`]): the
    /// schemes' block comes first in each point's slot, then the held radiation's.
    pub fn memory_layout(&self) -> (usize, usize) {
        (self.mem_len, (self.mem_len + self.held_len).max(1))
    }

    /// Restore the per-column memory (restart); `m` must have the length of [`Self::memory`].
    /// One exception: a restart written without the diagnostic CRE-split block of the cloud
    /// memory (3·L slots per column where this run keeps 4·L) is accepted and the extra
    /// block starts at zero (it is rewritten in the first physics step).
    pub fn set_memory(&mut self, m: &[Real]) -> Result<(), String> {
        let n = self.insol.len();
        let l = self.sigma.len();
        let (ml, hl) = (self.mem_len, self.held_len);
        if self.other_held_slots().iter().any(|&s| m.len() == n * s) {
            log::info!("restart: held radiation of other settings dropped, it starts empty");
            let (old, slot) = (m.len() / n, (ml + hl).max(1));
            self.memory.fill(0.0);
            for p in 0..n {
                self.memory[p * slot..p * slot + ml].copy_from_slice(&m[p * old..p * old + ml]);
            }
            return Ok(());
        }
        if hl > 0 && n > 0 && m.len() != n * (ml + hl) && m.len().is_multiple_of(n) {
            // a restart from a run without the held block (e.g. radiation every step): the
            // shared memory is restored and the held block starts empty (flag 0), so the
            // scheme recomputes in its first step
            let old = m.len() / n;
            if old > ml {
                return Err(format!(
                    "physics memory: {old} values per point, expected {ml}"
                ));
            }
            log::info!("restart: physics memory without the held block, which starts empty");
            let mut padded = vec![0.0 as Real; n * ml];
            for p in 0..n {
                padded[p * ml..p * ml + old].copy_from_slice(&m[p * old..(p + 1) * old]);
            }
            let mut full = vec![0.0 as Real; n * (ml + hl)];
            for p in 0..n {
                full[p * (ml + hl)..p * (ml + hl) + ml]
                    .copy_from_slice(&padded[p * ml..(p + 1) * ml]);
            }
            if old == 3 * l && ml == 4 * l {
                log::info!("restart: cloud memory without the CRE-split block, padded with zeros");
            }
            self.memory.copy_from_slice(&full);
            return Ok(());
        }
        if self.mem_len == 4 * l && hl == 0 && n > 0 && m.len() == n * 3 * l {
            log::info!("restart: cloud memory without the CRE-split block, padded with zeros");
            for p in 0..n {
                let dst = &mut self.memory[p * 4 * l..(p + 1) * 4 * l];
                dst[..3 * l].copy_from_slice(&m[p * 3 * l..(p + 1) * 3 * l]);
                dst[3 * l..].fill(0.0);
            }
            return Ok(());
        }
        if m.len() != self.memory().len() {
            return Err(format!(
                "physics memory: {} values, expected {}",
                m.len(),
                self.memory().len()
            ));
        }
        if self.mem_len + self.held_len > 0 {
            self.memory.copy_from_slice(m);
        }
        Ok(())
    }

    /// Slots per point of restarts whose radiation was held with other settings, without those
    /// this run's own layouts already have.
    fn other_held_slots(&self) -> Vec<usize> {
        let (l, ml) = (self.sigma.len(), self.mem_len);
        let own = [ml + self.held_len, ml, 3 * l];
        let other = self.schemes.iter().flat_map(|s| s.other_held(l));
        other.map(|h| ml + h).filter(|s| !own.contains(s)).collect()
    }

    /// Lengths of a physics-memory restart array that [`Self::set_memory`] accepts: this
    /// run's layout, and those of a run without the held block or without the CRE-split
    /// block of the cloud memory.
    pub fn accepted_memory_lengths(&self) -> Vec<usize> {
        let n = self.insol.len();
        let l = self.sigma.len();
        let mut v = vec![self.memory().len()];
        if self.held_len > 0 {
            v.push(n * self.mem_len);
        }
        if self.mem_len == 4 * l {
            v.push(n * 3 * l);
        }
        v.extend(self.other_held_slots().iter().map(|s| n * s));
        v
    }

    /// Largest specific humidity (tracer 0) of the state the physics last saw.
    pub fn max_humidity(&self) -> f64 {
        self.grids.q.first().map_or(0.0, |q| {
            q.as_slice()
                .par_iter()
                .fold(|| 0.0f64, |m, &x| m.max(x as f64))
                .reduce(|| 0.0, f64::max)
        })
    }

    /// Evaluate all schemes on state `s`; results in [`Self::tend`], [`Self::diag`] and
    /// [`Self::exchange`].
    pub fn run(&mut self, cx: &DriverCtx, s: &PeState) {
        let tr = cx.tr;
        let (nlat, nlon) = (tr.nlat(), tr.nlon());
        let l = self.sigma.len();
        let ntr = self.ntracers;
        let w = (3 + ntr) * l;
        let ndiag = self.registry.len();
        let dslot = ndiag.max(1);
        let tref = cx.planet.t_ref as Real;
        let omega_levels = self.omega_levels.as_ref();
        // divergence only when ω is needed (vorticity comes along, unused)
        self.grids.fill_with(tr, s, omega_levels.is_some());
        if let Some(orbit) = cx.orbit {
            let sun = orbit.sun(cx.time);
            self.insol
                .par_chunks_mut(nlon)
                .zip(self.coszen.par_chunks_mut(nlon))
                .enumerate()
                .for_each(|(j, (ins, cz))| {
                    for i in 0..nlon {
                        let (la, lo) = (tr.grid.lat[j], tr.grid.lon[i]);
                        ins[i] = orbit.insolation(&sun, la, lo) as Real;
                        cz[i] = orbit.cos_zenith(&sun, la, lo) as Real;
                    }
                });
        }
        let sun_ahead: Option<(&Orbit, Vec<_>)> = cx.orbit.and_then(|o| {
            let times = self.schemes.iter().map(|s| s.sun_times(cx.time));
            let times = times.max_by_key(Vec::len).unwrap_or_default();
            (!times.is_empty()).then(|| (o, times.iter().map(|&t| o.sun(t)).collect()))
        });
        let g = &self.grids;
        let (sigma, sigma_half) = (&self.sigma, &self.sigma_half);
        let (insol, coszen) = (&self.insol, &self.coszen);
        let (schemes, ranges) = (&self.schemes, &self.registry.ranges);
        let olr = self.registry.olr;
        let surface = cx.surface;
        let dtp = cx.dt;
        let mem_len = self.mem_len;
        let held_len = self.held_len;
        let mslot = (mem_len + held_len).max(1);
        let prof = self.scheme_ns.as_deref();
        let qb_len = self.qb_len;
        let tb_len = self.tb_len;
        let vb_len = self.vb_len;
        let row = |sc: &mut ColumnScratch,
                   (j, ((((((out, diag), exch), mem), qb), tb), vb)): RowJob| {
            let coslat = (1.0 - tr.grid.mu[j] * tr.grid.mu[j]).sqrt() as Real;
            if qb_len > 0 {
                qb.fill(0.0);
            }
            if tb_len > 0 {
                tb.fill(0.0);
            }
            for i in 0..nlon {
                let t_col = prof.map(|_| std::time::Instant::now());
                let p = j * nlon + i;
                let st = &mut sc.st;
                st.begin(dtp);
                for k in 0..l {
                    st.u[k] = (g.u[k][p] / coslat) as f64;
                    st.v[k] = (g.v[k][p] / coslat) as f64;
                    st.t[k] = (g.t[k][p] + tref) as f64;
                }
                for (it, tq) in g.q.iter().enumerate() {
                    for k in 0..l {
                        st.q[it * l + k] = tq[k][p] as f64;
                    }
                }
                let ps = g.lnps[p].exp() as f64;
                for k in 0..l {
                    sc.p[k] = sigma[k] * ps;
                    sc.dp[k] = (sigma_half[k + 1] - sigma_half[k]) * ps;
                    sc.ph[k] = sigma_half[k] * ps;
                }
                sc.ph[l] = ps;
                if let Some(lev) = omega_levels {
                    let ic2 = tr.inv_cos2[j] as f64;
                    for k in 0..l {
                        let (u, v) = (g.u[k][p] as f64, g.v[k][p] as f64);
                        sc.vg[k] = (u * g.px[p] as f64 + v * g.py[p] as f64) * ic2;
                        sc.div[k] = g.div[k][p] as f64;
                    }
                    lev.omega_over_p(&sc.div, &sc.vg, &mut sc.omega);
                    for k in 0..l {
                        sc.omega[k] *= sc.p[k];
                    }
                }
                let sfc = &mut sc.sfc;
                sfc.begin();
                sfc.tiles.clear();
                sfc.cloud.clear();
                if mem_len > 0 {
                    let mm = &mem[i * mslot..i * mslot + mem_len];
                    sfc.cloud.extend(mm.iter().map(|&x| x as f64));
                }
                sfc.held.clear();
                if held_len > 0 {
                    let hh = &mem[i * mslot + mem_len..i * mslot + mem_len + held_len];
                    sfc.held.extend(hh.iter().map(|&x| x as f64));
                }
                if let Some(sf) = surface {
                    sf.tiles_at(p, dtp, &mut sfc.tiles);
                    sfc.ustar_prev = sf.ustar[p];
                }
                let ctx = ColumnCtx {
                    lat: tr.grid.lat[j] as Real as f64,
                    lon: tr.grid.lon[i] as Real as f64,
                    index: p,
                    sigma,
                    sigma_half,
                    ps,
                    p: &sc.p,
                    dp: &sc.dp,
                    p_half: &sc.ph,
                    phis: cx.phis_grid[p] as f64,
                    time: cx.time,
                    dt: dtp,
                    planet: cx.planet,
                    cond: cx.cond,
                    insolation: insol[p] as f64,
                    cos_zenith: coszen[p] as f64,
                    omega: &sc.omega,
                    sun_ahead: sun_ahead.as_ref().map(|(o, s)| (*o, s.as_slice())),
                };
                sc.diag.fill(0.0);
                sc.qprev.fill(0.0);
                sc.tprev.fill(0.0);
                sc.swprev.fill(0.0);
                sc.vprev.fill(0.0);
                let mut in_schemes = 0u64;
                for (k, (ph, r)) in schemes.iter().zip(ranges).enumerate() {
                    let t_s = prof.map(|_| std::time::Instant::now());
                    ph.apply(&ctx, st, sfc, &mut sc.diag[r.clone()], &mut sc.work);
                    if qb_len > 0 && ntr > 0 {
                        let b = &mut qb[k * l..(k + 1) * l];
                        for m in 0..l {
                            let d = st.dq[m];
                            b[m] += (d - sc.qprev[m]) * sc.dp[m];
                            sc.qprev[m] = d;
                        }
                    }
                    if tb_len > 0 {
                        for m in 0..l {
                            let (d, s) = (st.dt[m] - sc.tprev[m], st.dt_sw[m] - sc.swprev[m]);
                            tb[(k * l + m) * nlon + i] = d - s;
                            tb[(schemes.len() * l + m) * nlon + i] += s;
                            (sc.tprev[m], sc.swprev[m]) = (st.dt[m], st.dt_sw[m]);
                        }
                    }
                    if vb_len > 0 && ntr > 0 {
                        for m in 0..l {
                            vb[(k * l + m) * nlon + i] = st.dq[m] - sc.vprev[m];
                            sc.vprev[m] = st.dq[m];
                        }
                    }
                    if let (Some(ns), Some(t_s)) = (prof, t_s) {
                        let d = t_s.elapsed().as_nanos() as u64;
                        ns[k].fetch_add(d, Ordering::Relaxed);
                        in_schemes += d;
                    }
                }
                // the surface's extra linearised emission leaves at the top
                if let Some(id) = olr {
                    sc.diag[id.0] += sfc.lw_up_change;
                }
                let toa_net = sfc.toa_net - sfc.lw_up_change;
                let o = &mut out[i * w..(i + 1) * w];
                for k in 0..l {
                    o[k] = st.du[k] as Real * coslat;
                    o[l + k] = st.dv[k] as Real * coslat;
                    o[2 * l + k] = st.dt[k] as Real;
                }
                for (x, &y) in o[3 * l..].iter_mut().zip(&st.dq) {
                    *x = y as Real;
                }
                for (x, &y) in diag[i * dslot..i * dslot + ndiag].iter_mut().zip(&sc.diag) {
                    *x = y as Real;
                }
                let e = &mut exch[i * Exchange::N..(i + 1) * Exchange::N];
                e.fill(0.0);
                for t in sfc.tiles.iter().take(MAX_TILES) {
                    e[Exchange::TS + t.slot] = t.ts_new;
                    e[Exchange::GROUND + t.slot] = t.ground;
                    e[Exchange::TEVAP + t.slot] = t.evap;
                    e[Exchange::MELT + t.slot] = t.melt;
                }
                e[Exchange::RAIN] = sfc.rain;
                e[Exchange::SNOW] = sfc.snow;
                e[Exchange::USTAR] = sfc.ustar;
                e[Exchange::TAUX] = sfc.taux;
                e[Exchange::TAUY] = sfc.tauy;
                [e[Exchange::TAUX_SEA], e[Exchange::TAUY_SEA]] = sfc.tau_sea;
                e[Exchange::PRECIP] = sfc.rain + sfc.snow;
                e[Exchange::EVAP] = sfc.evap;
                e[Exchange::TOA_NET] = toa_net;
                // energy leaving the atmosphere at the bottom: the net flux into the surface
                // and the latent-heat deficit of the snow that reaches it
                let lf = cx.cond.map_or(0.0, |c| c.latent_heat_fusion);
                e[Exchange::SFC_NET] = sfc.sfc_net - lf * sfc.snow;
                if mem_len > 0 {
                    let mm = &mut mem[i * mslot..i * mslot + mem_len];
                    for (x, &y) in mm.iter_mut().zip(&sfc.cloud) {
                        *x = y as Real;
                    }
                }
                if held_len > 0 {
                    let hh = &mut mem[i * mslot + mem_len..i * mslot + mem_len + held_len];
                    for (x, &y) in hh.iter_mut().zip(&sfc.held) {
                        *x = y as Real;
                    }
                }
                if let (Some(ns), Some(t_col)) = (prof, t_col) {
                    let d = t_col.elapsed().as_nanos() as u64;
                    ns[schemes.len()].fetch_add(d.saturating_sub(in_schemes), Ordering::Relaxed);
                }
            }
        };
        let jobs = self
            .row_out
            .par_chunks_mut(nlon * w)
            .zip(self.row_diag.par_chunks_mut(nlon * dslot))
            .zip(self.exchange.par_chunks_mut(nlon * Exchange::N))
            .zip(self.memory.par_chunks_mut(nlon * mslot))
            .zip(self.row_qbudget.par_chunks_mut(qb_len.max(1)))
            .zip(self.row_tbudget.par_chunks_mut(tb_len.max(1)))
            .zip(self.row_vbudget.par_chunks_mut(vb_len.max(1)))
            .enumerate();
        let scratch = || ColumnScratch {
            st: ColumnState::new(l, ntr),
            sfc: SurfaceExchange {
                tiles: Vec::with_capacity(MAX_TILES),
                ..Default::default()
            },
            work: Workspace::new(l),
            p: vec![0.0; l],
            dp: vec![0.0; l],
            ph: vec![0.0; l + 1],
            diag: vec![0.0; ndiag],
            omega: vec![0.0; if omega_levels.is_some() { l } else { 0 }],
            div: vec![0.0; if omega_levels.is_some() { l } else { 0 }],
            vg: vec![0.0; if omega_levels.is_some() { l } else { 0 }],
            qprev: vec![0.0; if qb_len > 0 { l } else { 0 }],
            tprev: vec![0.0; if tb_len > 0 { l } else { 0 }],
            swprev: vec![0.0; if tb_len > 0 { l } else { 0 }],
            vprev: vec![0.0; if vb_len > 0 { l } else { 0 }],
        };
        jobs.for_each_init(scratch, row);
        // Scatter the column-major buffers (`[point][du | dv | dT | dq]`) to
        // `[lev][point]`, in parallel over levels.
        let n = nlat * nlon;
        let row_out = &self.row_out;
        let gather = |off: usize, dst: &mut [Real]| {
            for p in 0..n {
                dst[p] = row_out[p * w + off];
            }
        };
        let t = &mut self.tend;
        let mut dsts: Vec<(usize, &mut [Real])> = Vec::with_capacity((3 + ntr) * l);
        for (f, field) in [&mut t.du, &mut t.dv, &mut t.dt]
            .into_iter()
            .chain(t.dq.iter_mut())
            .enumerate()
        {
            for (k, lvl) in field.levels_mut().enumerate() {
                dsts.push((f * l + k, lvl));
            }
        }
        dsts.into_par_iter().for_each(|(off, dst)| gather(off, dst));
        let row_diag = &self.row_diag;
        self.diag
            .levels_mut()
            .collect::<Vec<_>>()
            .into_par_iter()
            .enumerate()
            .for_each(|(d, dst)| {
                for p in 0..n {
                    dst[p] = row_diag[p * dslot + d];
                }
            });
    }
}
