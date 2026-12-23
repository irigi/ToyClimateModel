//! Flow products of the explorer (SPEC.md §9.6 P9, stage V1): winds at three levels, the
//! wind-driven (Ekman) ocean drift, sea-level pressure with its highs and lows, the
//! poleward heat transport and the meteogram of a point. Display-side diagnostics of saved
//! output; nothing here feeds back into the model.
//!
//! Climatological winds come from the monthly climatology when the run kept the wind
//! components there, else from the weather stream averaged over the selected months (only
//! where the stream has samples in them).
//! **Steadiness** is |mean wind vector| / mean wind speed (1 = always from the same
//! direction, 0 = no prevailing direction), from the weather stream (or, at the surface,
//! from the climatology of the wind speed `sfcwind`).

use super::products::{Explorer, ProductImage};
use super::time::TimeSel;
use crate::grid::PointSampler;

/// The three wind levels of the explorer.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum WindLevel {
    Surface,
    P850,
    P250,
}

impl WindLevel {
    pub fn parse(s: &str) -> Option<Self> {
        match s {
            "surface" | "sfc" => Some(WindLevel::Surface),
            "850" => Some(WindLevel::P850),
            "250" => Some(WindLevel::P250),
            _ => None,
        }
    }

    /// Model field names of (u, v, T).
    pub fn vars(self) -> [&'static str; 3] {
        match self {
            WindLevel::Surface => ["uas", "vas", "tas"],
            WindLevel::P850 => ["u850", "v850", "t850"],
            WindLevel::P250 => ["u250", "v250", "t250"],
        }
    }
}

/// A flow field on the display grid: per pixel `[u, v, value, weight]` (m/s, m/s, the
/// colouring value, 0–1 weight: steadiness for climatological winds, 1 for snapshots,
/// 0 where there is no flow to draw).
pub struct FlowImage {
    pub width: usize,
    pub height: usize,
    pub data: Vec<f32>,
    /// Range of the colouring value, for the legend.
    pub value_range: (f32, f32),
}

/// The longest window of the mean pressure the H and L marks are found on \[s\]: two Earth
/// days (see [`Explorer::centre_window`]).
pub const CENTRE_WINDOW_MAX_S: f64 = 2.0 * 86400.0;

/// Highs and lows of a sea-level pressure field `psl` \[hPa\] on the Gaussian grid: cells
/// that are the strict maximum (minimum) within 1500 km (at least 1.6 grid spacings) and at
/// least 1 hPa above (below) the mean of that neighbourhood; not over model orography `orog`
/// above 1000 m (where the reduction to sea level is unreliable) and not poleward of 75°.
pub fn find_centres(
    psl: &[f32],
    g: &crate::grid::GaussianGrid,
    orog: &[f32],
    radius: f64,
) -> Vec<PressureCentre> {
    // 1500 km, but never less than 1.6 grid spacings (coarse grids)
    let maxang = (1.5e6 / radius).max(1.6 * std::f64::consts::PI / g.nlat as f64);
    let cosmax = maxang.cos();
    let mut centres = Vec::new();
    // unit vectors of the cell centres, once (the same values as computed per pair)
    let pts: Vec<[f64; 3]> = (0..g.nlat * g.nlon)
        .map(|i| {
            let (la, lo) = (g.lat[i / g.nlon], g.lon[i % g.nlon]);
            [la.cos() * lo.cos(), la.cos() * lo.sin(), la.sin()]
        })
        .collect();
    let xyz = |j: usize, k: usize| pts[j * g.nlon + k];
    for j in 0..g.nlat {
        if g.lat[j].abs() > 75f64.to_radians() {
            continue;
        }
        let dj = ((maxang / (std::f64::consts::PI / g.nlat as f64)).ceil() as usize).max(1);
        for k in 0..g.nlon {
            let i = j * g.nlon + k;
            if orog[i] > 1000.0 {
                continue;
            }
            let p0 = xyz(j, k);
            let x = psl[i];
            let (mut is_max, mut is_min) = (true, true);
            let (mut s, mut n) = (0.0f64, 0usize);
            for jj in j.saturating_sub(dj)..(j + dj + 1).min(g.nlat) {
                for kk in 0..g.nlon {
                    if jj == j && kk == k {
                        continue;
                    }
                    let p = xyz(jj, kk);
                    if p0[0] * p[0] + p0[1] * p[1] + p0[2] * p[2] < cosmax {
                        continue;
                    }
                    let y = psl[jj * g.nlon + kk];
                    is_max &= x > y;
                    is_min &= x < y;
                    s += y as f64;
                    n += 1;
                }
            }
            if n == 0 || !(is_max || is_min) {
                continue;
            }
            let d = x as f64 - s / n as f64;
            if d.abs() >= 1.0 {
                centres.push(PressureCentre {
                    lat: g.lat[j].to_degrees(),
                    lon: g.lon[k].to_degrees(),
                    hpa: x as f64,
                    high: is_max,
                });
            }
        }
    }
    centres
}

/// A centre of high or low sea-level pressure.
#[derive(Debug, Clone, Copy)]
pub struct PressureCentre {
    pub lat: f64,
    pub lon: f64,
    pub hpa: f64,
    pub high: bool,
}

/// Northward energy transport \[PW\] at the Gaussian latitudes' edges.
pub struct HeatTransport {
    /// Latitudes \[deg\] of the band edges, north to south (interior edges only).
    pub lat: Vec<f64>,
    pub total: Vec<f64>,
    /// Implied by the surface energy flux (prescribed or slab ocean, sea ice, land); None
    /// when the run kept no climatology of `surface_heat`.
    pub ocean: Option<Vec<f64>>,
    /// Total minus ocean (None with the ocean).
    pub atmosphere: Option<Vec<f64>>,
}

/// Time series at a point from the weather stream.
pub struct Meteogram {
    /// Sample times \[days since the start of the run\].
    pub days: Vec<f64>,
    /// Index of the sample shown on the map.
    pub now: usize,
    /// (key, unit, values): t °C, precip mm/day, snow mm/day, psl hPa, wind m/s,
    /// dir degrees (direction the wind blows from), clt %.
    pub series: Vec<(String, String, Vec<f32>)>,
    /// The drawn ground's height \[m\] that "t" is corrected to ([`Explorer::set_ground`],
    /// with Γ of each sample's calendar month); None: "t" is at the model's surface.
    pub ground: Option<f64>,
}

/// Zonal-mean anomaly on the Gaussian grid (`mask[i]` false: excluded from the mean and
/// set to 0).
fn zonal_anomaly(f: &[f32], nlon: usize, mask: Option<&[bool]>) -> Vec<f32> {
    let mut out = vec![0.0f32; f.len()];
    for j in 0..f.len() / nlon {
        let ok = |k: usize| mask.is_none_or(|m| m[j * nlon + k]);
        let row = &f[j * nlon..(j + 1) * nlon];
        let (s, n) = (0..nlon)
            .filter(|&k| ok(k))
            .fold((0.0f64, 0usize), |(s, n), k| (s + row[k] as f64, n + 1));
        if n == 0 {
            continue;
        }
        let mean = (s / n as f64) as f32;
        for k in (0..nlon).filter(|&k| ok(k)) {
            out[j * nlon + k] = row[k] - mean;
        }
    }
    out
}

/// Mean fields over weather samples, and the mean wind speed when asked for.
type StreamMean = (Vec<Vec<f32>>, Option<Vec<f32>>);

impl Explorer {
    fn months_for(&self, sel: TimeSel) -> Vec<usize> {
        let a = &self.archive;
        match sel {
            TimeSel::Month(m) => vec![m.min(a.nmonths() - 1)],
            TimeSel::Season(k) => a.seasons()[k.min(3)].clone(),
            _ => (0..a.nmonths()).collect(),
        }
    }

    /// Whether the weather stream has all of `vars`.
    fn stream_has(&self, vars: &[&str]) -> bool {
        self.archive
            .weather
            .as_ref()
            .is_some_and(|w| !w.is_empty() && vars.iter().all(|v| w.has(v)))
    }

    /// Whether the weather stream has all of `vars` and samples in every month of `months`
    /// (a mean over months is shown only with all of them: owner, 2026-12-17).
    fn stream_covers(&self, vars: &[&str], months: &[usize]) -> bool {
        if !self.stream_has(vars) {
            return false;
        }
        let a = &self.archive;
        let w = a.weather.as_ref().expect("checked");
        let have: Vec<usize> = w
            .times
            .iter()
            .map(|t| a.month_of_step((t / a.dt).round() as u64))
            .collect();
        months.iter().all(|m| have.contains(m))
    }

    /// Means over the weather samples of the selected calendar months: per var, the mean
    /// field; plus the mean speed of the first two vars (u, v) when `speed`.
    fn stream_mean(
        &mut self,
        vars: &[&str],
        months: &[usize],
        speed: bool,
    ) -> Result<StreamMean, String> {
        let n = self.archive.grid.len();
        let dt = self.archive.dt;
        let mut sums = vec![vec![0.0f64; n]; vars.len()];
        let mut sp = vec![0.0f64; n];
        let mut count = 0usize;
        let steps: Vec<(usize, u64)> = {
            let w = self.archive.weather.as_ref().ok_or("no weather stream")?;
            w.times
                .iter()
                .enumerate()
                .map(|(i, t)| (i, (t / dt).round() as u64))
                .collect()
        };
        for (i, step) in steps {
            if !months.contains(&self.archive.month_of_step(step)) {
                continue;
            }
            let w = self.archive.weather.as_mut().expect("checked");
            let fs: Vec<Vec<f32>> = vars
                .iter()
                .map(|v| w.field(v, i))
                .collect::<Result<_, _>>()?;
            for (s, f) in sums.iter_mut().zip(&fs) {
                for (a, &x) in s.iter_mut().zip(f) {
                    *a += x as f64;
                }
            }
            if speed {
                for (q, a) in sp.iter_mut().enumerate() {
                    *a += (fs[0][q] as f64).hypot(fs[1][q] as f64);
                }
            }
            count += 1;
        }
        if count == 0 {
            return Err("no weather samples in the selected months".into());
        }
        let k = count as f64;
        let means = sums
            .iter()
            .map(|s| s.iter().map(|x| (x / k) as f32).collect())
            .collect();
        let sp = speed.then(|| sp.iter().map(|x| (x / k) as f32).collect());
        Ok((means, sp))
    }

    /// Fields of `vars` for the selection, from the climatology if all are there, else the
    /// weather stream (climatological selections) or the snapshot.
    fn fields_for(&mut self, vars: &[&str], sel: TimeSel) -> Result<Vec<Vec<f32>>, String> {
        if vars.iter().all(|v| self.archive.has(v, sel)) {
            return vars.iter().map(|v| self.archive.field(v, sel, 0)).collect();
        }
        let months = self.months_for(sel);
        if !matches!(sel, TimeSel::Snapshot { .. }) && self.stream_covers(vars, &months) {
            return Ok(self.stream_mean(vars, &months, false)?.0);
        }
        Err(format!("{} not available for this period", vars.join(", ")))
    }

    pub fn wind_available(&self, level: WindLevel, sel: TimeSel) -> bool {
        let v = level.vars();
        let a = &self.archive;
        if v.iter().all(|x| a.has(x, sel)) {
            return true;
        }
        !matches!(sel, TimeSel::Snapshot { .. }) && self.stream_covers(&v, &self.months_for(sel))
    }

    /// Wind at `level` for `sel`, coloured by the temperature's departure from its zonal
    /// mean (the heat the air carries), weighted by steadiness for climatological means.
    pub fn wind(&mut self, level: WindLevel, sel: TimeSel) -> Result<FlowImage, String> {
        let vars = level.vars();
        let nlon = self.archive.grid.nlon;
        let snap = matches!(sel, TimeSel::Snapshot { .. });
        // the climatology first (fields_for), the stream where the climatology lacks them
        let f = self.fields_for(&vars, sel)?;
        let ratio = |u: &[f32], v: &[f32], sp: &[f32]| -> Vec<f32> {
            (0..sp.len())
                .map(|q| {
                    let mv = (u[q] as f64).hypot(v[q] as f64);
                    (mv / (sp[q] as f64).max(1e-6)).clamp(0.0, 1.0) as f32
                })
                .collect()
        };
        // steadiness: from the stream where it covers the months, else (surface) sfcwind
        let steady = if snap {
            None
        } else {
            let months = self.months_for(sel);
            if self.stream_covers(&vars[..2], &months) {
                let (m, sp) = self.stream_mean(&vars[..2], &months, true)?;
                Some(ratio(&m[0], &m[1], &sp.expect("asked for speed")))
            } else if level == WindLevel::Surface && self.archive.has("sfcwind", sel) {
                let sp = self.archive.field("sfcwind", sel, 0)?;
                Some(ratio(&f[0], &f[1], &sp))
            } else {
                None
            }
        };
        let mut it = f.into_iter();
        let (u, v, t) = (it.next().unwrap(), it.next().unwrap(), it.next().unwrap());
        let ta = zonal_anomaly(&t, nlon, None);
        let w = steady.unwrap_or_else(|| vec![1.0; u.len()]);
        Ok(self.flow_image(&u, &v, &ta, &w))
    }

    fn flow_image(&self, u: &[f32], v: &[f32], val: &[f32], w: &[f32]) -> FlowImage {
        let r = &self.regridder;
        let (u, v, val, w) = (r.regrid(u), r.regrid(v), r.regrid(val), r.regrid(w));
        let mut data = Vec::with_capacity(u.len() * 4);
        let mut lo = f32::INFINITY;
        let mut hi = f32::NEG_INFINITY;
        for i in 0..u.len() {
            data.extend_from_slice(&[u[i], v[i], val[i], w[i]]);
            if w[i] > 0.0 {
                lo = lo.min(val[i]);
                hi = hi.max(val[i]);
            }
        }
        FlowImage {
            width: r.width,
            height: r.height,
            data,
            value_range: (lo, hi),
        }
    }

    pub fn ocean_available(&self, sel: TimeSel) -> bool {
        let a = &self.archive;
        a.planet.rotation_rate.abs() > 0.0
            && a.has("tauu", sel)
            && a.has("tauv", sel)
            && a.has("tos", sel)
    }

    /// Wind-driven surface drift: the Ekman transport (τ × k̂)/(ρ₀ f) spread over an
    /// assumed 50 m mixed layer, ocean cells only (land fraction < 0.5 and sea-ice cover
    /// < 0.5); |f| is held at its 5° value nearer the equator, where Ekman theory fails.
    /// Coloured by the SST departure from the zonal-mean SST of the ocean. Labelled in the
    /// viewer as wind-driven drift only (no gyres or boundary currents before P6b).
    ///
    /// Source of the relation: R. H. Stewart, *Introduction to Physical Oceanography*,
    /// §9.3 "Ekman Mass Transport" (LibreTexts edition, read 2026-12-07):
    /// f M_Ey = −T_xz(0), f M_Ex = T_yz(0), M_E in kg m⁻¹ s⁻¹, "to the right of the wind in
    /// the northern hemisphere". The page gives no density, layer depth or equatorial limit:
    /// ρ₀ = 1025 kg m⁻³ (a standard seawater value), the 50 m layer that turns the transport
    /// into a drift speed, and the 5° floor on |f| are display choices of this viewer, not
    /// from the source. No drift on a non-rotating planet (f = 0).
    pub fn ocean_drift(&mut self, sel: TimeSel) -> Result<FlowImage, String> {
        const RHO0: f64 = 1025.0;
        const DEPTH: f64 = 50.0;
        let g = self.archive.grid.clone();
        let tx = self.archive.field("tauu", sel, 0)?;
        let ty = self.archive.field("tauv", sel, 0)?;
        let sst = self.archive.field("tos", sel, 0)?;
        let sic = if self.archive.has("sic", sel) {
            self.archive.field("sic", sel, 0)?
        } else {
            vec![0.0; g.len()]
        };
        let land = self.land_fraction();
        let f5 = self.archive.planet.coriolis(5f64.to_radians()).abs();
        if f5.is_nan() || f5 <= 1e-12 {
            return Err("no Ekman drift on a non-rotating planet".into());
        }
        let mut u = vec![0.0f32; g.len()];
        let mut v = vec![0.0f32; g.len()];
        let mut w = vec![0.0f32; g.len()];
        let ocean: Vec<bool> = (0..g.len())
            .map(|i| land[i] < 0.5 && sic[i] < 0.5)
            .collect();
        for j in 0..g.nlat {
            let f = self.archive.planet.coriolis(g.lat[j]);
            let f = f.signum() * f.abs().max(f5);
            for k in 0..g.nlon {
                let i = j * g.nlon + k;
                if !ocean[i] {
                    continue;
                }
                u[i] = (ty[i] as f64 / (RHO0 * f * DEPTH)) as f32;
                v[i] = (-tx[i] as f64 / (RHO0 * f * DEPTH)) as f32;
                w[i] = 1.0;
            }
        }
        let anom = zonal_anomaly(&sst, g.nlon, Some(&ocean));
        Ok(self.flow_image(&u, &v, &anom, &w))
    }

    /// Whether the run saved the ocean's own currents: the mixed layer's (`uo`, `vo`) or, with
    /// `layer`, the whole moving layer's depth mean (`uo_layer`, `vo_layer`).
    pub fn ocean_currents_available(&self, sel: TimeSel, layer: bool) -> bool {
        let a = &self.archive;
        let (u, v) = if layer {
            ("uo_layer", "vo_layer")
        } else {
            ("uo", "vo")
        };
        a.has(u, sel) && a.has(v, sel)
    }

    /// The ocean's own currents as the run saved them (wind-driven ocean, P6b): the velocity
    /// of the mixed layer (top H_s, the Ekman drift and the layer flow) or, with `layer`, the
    /// depth mean of the whole moving layer (top H, the gyres and boundary currents).
    /// Ocean cells only (land fraction < 0.5 and sea-ice cover < 0.5); coloured by the SST
    /// departure from the zonal-mean SST of the ocean, where the run saved `tos`.
    pub fn ocean_currents(&mut self, sel: TimeSel, layer: bool) -> Result<FlowImage, String> {
        let g = self.archive.grid.clone();
        let (un, vn) = if layer {
            ("uo_layer", "vo_layer")
        } else {
            ("uo", "vo")
        };
        let u0 = self.archive.field(un, sel, 0)?;
        let v0 = self.archive.field(vn, sel, 0)?;
        let sic = if self.archive.has("sic", sel) {
            self.archive.field("sic", sel, 0)?
        } else {
            vec![0.0; g.len()]
        };
        let land = self.land_fraction();
        let ocean: Vec<bool> = (0..g.len())
            .map(|i| land[i] < 0.5 && sic[i] < 0.5)
            .collect();
        let keep = |f: &[f32]| -> Vec<f32> {
            (0..g.len())
                .map(|i| if ocean[i] { f[i] } else { 0.0 })
                .collect()
        };
        let (u, v) = (keep(&u0), keep(&v0));
        let w: Vec<f32> = ocean.iter().map(|&o| if o { 1.0 } else { 0.0 }).collect();
        let anom = if self.archive.has("tos", sel) {
            zonal_anomaly(&self.archive.field("tos", sel, 0)?, g.nlon, Some(&ocean))
        } else {
            vec![0.0; g.len()]
        };
        Ok(self.flow_image(&u, &v, &anom, &w))
    }

    /// Land fraction on the Gaussian grid: the run's `land` snapshot, else 0.
    pub fn land_fraction(&self) -> Vec<f32> {
        let n = self.archive.grid.len();
        self.archive
            .snapshots
            .get("land")
            .and_then(|s| s.first().copied())
            .and_then(|step| {
                crate::io::npy::read::<f32>(
                    &self
                        .archive
                        .dir
                        .join("fields")
                        .join(format!("land_{step:06}.npy")),
                )
                .ok()
            })
            .map(|(d, _)| d)
            .filter(|d| d.len() == n)
            .unwrap_or_else(|| vec![0.0; n])
    }

    pub fn pressure_available(&self, sel: TimeSel) -> bool {
        self.archive.has("psl", sel)
    }

    /// Window of the mean sea-level pressure the H and L marks of a snapshot are found on
    /// \[s\]: one solar day, so that the atmospheric tide averages out, where the day is at
    /// most [`CENTRE_WINDOW_MAX_S`]; else (a slow or tidally locked rotator)
    /// [`CENTRE_WINDOW_MAX_S`] / 2 = 24 h. A display choice for the marks only (owner's
    /// complaint of 2026-12-21: the marks of the hourly search pulsed).
    pub fn centre_window(&self) -> f64 {
        let d = self.archive.orbit.solar_day();
        if d.is_finite() && d > 0.0 && d <= CENTRE_WINDOW_MAX_S {
            d
        } else {
            CENTRE_WINDOW_MAX_S / 2.0
        }
    }

    /// The snapshot steps whose sea-level pressure enters the marks of `step`: the n saved
    /// `psl` around it that span one [`Explorer::centre_window`], n = window / sampling
    /// interval (rounded; the interval is the nearest neighbour's), from n/2 before it to
    /// n/2 − 1 after it, moved inside the run at its ends, and none farther than one window
    /// from `step` (a gap in the saved hours). At least `step` itself.
    pub fn centre_steps(&self, step: u64) -> Vec<u64> {
        let dt = self.archive.dt;
        let window = self.centre_window();
        let all = self
            .archive
            .snapshots
            .get("psl")
            .map(Vec::as_slice)
            .unwrap_or(&[]);
        let Ok(i) = all.binary_search(&step) else {
            return vec![step];
        };
        let gap = |a: u64, b: u64| (b - a) as f64 * dt;
        let iv = match (i.checked_sub(1).map(|j| all[j]), all.get(i + 1)) {
            (Some(a), Some(&b)) => gap(a, step).min(gap(step, b)),
            (Some(a), None) => gap(a, step),
            (None, Some(&b)) => gap(step, b),
            (None, None) => return vec![step],
        };
        let n = (window / iv).round().max(1.0) as usize;
        if n <= 1 {
            return vec![step];
        }
        let lo = i.saturating_sub(n / 2).min(all.len().saturating_sub(n));
        let hi = (lo + n).min(all.len());
        all[lo..hi]
            .iter()
            .copied()
            .filter(|&s| (s as f64 - step as f64).abs() * dt <= window)
            .collect()
    }

    /// Sea-level pressure \[hPa\] on the display grid and its centres (see
    /// [`find_centres`]). The image is the selection's own pressure (at "Now" the saved
    /// hour). The centres of a snapshot are found on the mean pressure of
    /// [`Explorer::centre_steps`] (one solar day of saved hours around it), not on the hour
    /// alone: on the
    /// hourly pressure of the gate Earth year 16–19 % of the marks appeared or vanished
    /// from one hour to the next, 3.5 % on the daily mean (docs/progress.md, 2026-12-21).
    /// Their `hpa` is that mean.
    pub fn pressure(
        &mut self,
        sel: TimeSel,
    ) -> Result<(ProductImage, Vec<PressureCentre>), String> {
        let (img, centres, _) = self.pressure_with_samples(sel)?;
        Ok((img, centres))
    }

    /// [`Explorer::pressure`] and the number of saved pressures its centres were found on.
    pub fn pressure_with_samples(
        &mut self,
        sel: TimeSel,
    ) -> Result<(ProductImage, Vec<PressureCentre>, usize), String> {
        let psl: Vec<f32> = self
            .archive
            .field("psl", sel, 0)?
            .iter()
            .map(|x| x / 100.0)
            .collect();
        let (base, samples) = match sel {
            TimeSel::Snapshot { step, .. } => {
                let steps = self.centre_steps(step);
                if steps.len() <= 1 {
                    (psl.clone(), 1)
                } else {
                    let mut sum = vec![0.0f64; psl.len()];
                    for &s in &steps {
                        let f = self.archive.field(
                            "psl",
                            TimeSel::Snapshot {
                                step: s,
                                anomaly: false,
                            },
                            0,
                        )?;
                        for (a, x) in sum.iter_mut().zip(&f) {
                            *a += *x as f64 / 100.0;
                        }
                    }
                    let k = steps.len() as f64;
                    (sum.iter().map(|a| (a / k) as f32).collect(), steps.len())
                }
            }
            _ => (psl.clone(), 1),
        };
        let centres = find_centres(
            &base,
            &self.archive.grid,
            &self.archive.orography(),
            self.archive.planet.radius,
        );
        let img = self.regridder.regrid(&psl);
        let range = img
            .iter()
            .fold((f32::INFINITY, f32::NEG_INFINITY), |(a, b), &x| {
                (a.min(x), b.max(x))
            });
        Ok((
            ProductImage {
                width: self.regridder.width,
                height: self.regridder.height,
                data: img,
                unit: "hPa".into(),
                range,
            },
            centres,
            samples,
        ))
    }

    pub fn heat_transport_available(&self) -> bool {
        let a = &self.archive;
        let has = |v: &str| a.has(v, TimeSel::Year);
        has("asr") && has("olr")
    }

    /// Northward energy transport implied by the annual-mean net top-of-atmosphere
    /// radiation (total) and the net surface energy flux (ocean, including sea ice and
    /// land, whose annual net is near zero), each corrected by its global mean so the
    /// transport vanishes at both poles.
    pub fn heat_transport(&mut self) -> Result<HeatTransport, String> {
        let g = self.archive.grid.clone();
        let r = self.archive.planet.radius;
        let asr = self.archive.field("asr", TimeSel::Year, 0)?;
        let olr = self.archive.field("olr", TimeSel::Year, 0)?;
        let sfc = if self.archive.has("surface_heat", TimeSel::Year) {
            Some(self.archive.field("surface_heat", TimeSel::Year, 0)?)
        } else {
            None
        };
        let zonal = |f: &dyn Fn(usize) -> f64| -> Vec<f64> {
            (0..g.nlat)
                .map(|j| (0..g.nlon).map(|k| f(j * g.nlon + k)).sum::<f64>() / g.nlon as f64)
                .collect()
        };
        let integrate = |z: &[f64]| -> Vec<f64> {
            // band areas 2π r² w_j; remove the global mean, accumulate from the south pole
            let area: Vec<f64> = g
                .weights
                .iter()
                .map(|w| 2.0 * std::f64::consts::PI * r * r * w)
                .collect();
            let tot: f64 = z.iter().zip(&area).map(|(a, b)| a * b).sum();
            let mean = tot / area.iter().sum::<f64>();
            let mut acc = 0.0;
            let mut out = vec![0.0; g.nlat - 1];
            for j in (1..g.nlat).rev() {
                acc += (z[j] - mean) * area[j];
                out[j - 1] = acc / 1e15;
            }
            out
        };
        let total = integrate(&zonal(&|i| asr[i] as f64 - olr[i] as f64));
        let ocean = sfc.as_ref().map(|s| integrate(&zonal(&|i| s[i] as f64)));
        let atmosphere = ocean
            .as_ref()
            .map(|o| total.iter().zip(o).map(|(t, o)| t - o).collect());
        let lat = (0..g.nlat - 1)
            .map(|j| {
                // band edge between rows j and j+1: μ = 1 − Σ_{i≤j} w_i
                let mu: f64 = 1.0 - g.weights[..=j].iter().sum::<f64>();
                mu.clamp(-1.0, 1.0).asin().to_degrees()
            })
            .collect();
        Ok(HeatTransport {
            lat,
            total,
            ocean,
            atmosphere,
        })
    }

    pub fn meteogram_available(&self) -> bool {
        self.stream_has(&["tas", "precip"])
    }

    /// The weather at a point for `days` either side of the snapshot `step`.
    pub fn meteogram(
        &mut self,
        lat: f64,
        lon: f64,
        step: u64,
        days: f64,
    ) -> Result<Meteogram, String> {
        let g = self.archive.grid.clone();
        let s = PointSampler::new(
            &g,
            lat.to_radians(),
            lon.to_radians().rem_euclid(std::f64::consts::TAU),
        );
        // the sampler's four points and weights, from a unit impulse per point
        let mut pts: Vec<(usize, f64)> = Vec::new();
        {
            let mut probe = vec![0.0 as crate::Real; g.len()];
            let near = s.neighbours(g.nlon);
            for q in near {
                probe[q] = 1.0;
                let w = s.sample(&probe, g.nlon);
                probe[q] = 0.0;
                if w > 0.0 && !pts.iter().any(|p| p.0 == q) {
                    pts.push((q, w));
                }
            }
        }
        let t_now = step as f64 * self.archive.dt;
        let ground = if self.ground() {
            let pl = super::height::at_point(&self.archive, lat, lon)?;
            Some((pl, self.ground_height_at(lat, lon)))
        } else {
            None
        };
        let (year, nm) = (self.archive.orbit.year, self.archive.nmonths());
        let w = self.archive.weather.as_mut().ok_or("no weather stream")?;
        let i0 = w.times.partition_point(|&t| t < t_now - days * 86400.0);
        let i1 = w.times.partition_point(|&t| t <= t_now + days * 86400.0);
        if i0 >= i1 {
            return Err("no weather samples near this time".into());
        }
        let now = w.times[i0..i1]
            .iter()
            .enumerate()
            .min_by(|a, b| (a.1 - t_now).abs().total_cmp(&(b.1 - t_now).abs()))
            .map_or(0, |x| x.0);
        let day_list: Vec<f64> = w.times[i0..i1].iter().map(|t| t / 86400.0).collect();
        let times: Vec<f64> = w.times[i0..i1].to_vec();
        let mut series = Vec::new();
        let mut get = |v: &str| -> Result<Option<Vec<f32>>, String> {
            if !w.has(v) {
                return Ok(None);
            }
            w.series(v, i0..i1, &pts).map(Some)
        };
        if let Some(t) = get("tas")? {
            let t: Vec<f32> = match &ground {
                // the one correction, Γ of the sample's calendar month (question 197)
                Some((pl, zt)) => t
                    .iter()
                    .zip(&times)
                    .map(|(&x, &ts)| {
                        let m = super::height::month_of_time(ts, year, nm);
                        super::height::t_at(x as f64, pl.z_model, *zt, pl.gamma[m]) as f32
                    })
                    .collect(),
                None => t,
            };
            series.push((
                "t".into(),
                "°C".into(),
                t.iter().map(|x| x - 273.15).collect(),
            ));
        }
        if let Some(p) = get("precip")? {
            series.push((
                "precip".into(),
                "mm/day".into(),
                p.iter().map(|x| (x * 86400.0).max(0.0)).collect(),
            ));
        }
        if let Some(p) = get("prsn")? {
            series.push((
                "snow".into(),
                "mm/day".into(),
                p.iter().map(|x| (x * 86400.0).max(0.0)).collect(),
            ));
        }
        if let Some(p) = get("psl")? {
            series.push((
                "psl".into(),
                "hPa".into(),
                p.iter().map(|x| x / 100.0).collect(),
            ));
        }
        if let (Some(u), Some(v)) = (get("uas")?, get("vas")?) {
            let sp = u.iter().zip(&v).map(|(a, b)| a.hypot(*b)).collect();
            // meteorological direction: where the wind blows from, clockwise from north
            let dir = u
                .iter()
                .zip(&v)
                .map(|(a, b)| ((-a).atan2(-b).to_degrees()).rem_euclid(360.0))
                .collect();
            series.push(("wind".into(), "m/s".into(), sp));
            series.push(("dir".into(), "°".into(), dir));
        }
        // the cover of each sample's own clouds where the stream has it (as the map at "Now")
        let cover = match get("clt_now")? {
            Some(c) => Some(c),
            None => get("clt")?,
        };
        if let Some(c) = cover {
            series.push((
                "clt".into(),
                "%".into(),
                c.iter().map(|x| 100.0 * x).collect(),
            ));
        }
        Ok(Meteogram {
            days: day_list,
            now,
            series,
            ground: ground.map(|g| g.1),
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::atlas::archive::tests::fake_run;
    use crate::grid::GaussianGrid;
    use crate::io::npy;
    use crate::weather::{f16_from_f32, transform, WeatherRecorder};

    /// Write a weather stream into a fake run: `f(var, sample, cell)` gives the values.
    fn write_stream(
        dir: &std::path::Path,
        vars: &[&str],
        n_samples: usize,
        f: &dyn Fn(&str, usize, usize) -> f32,
    ) {
        let (nlat, nlon) = (8, 16);
        let mut rec = WeatherRecorder {
            fields: vars.iter().map(|s| s.to_string()).collect(),
            transforms: vars.iter().map(|v| transform(v)).collect(),
            every: 12,
            chunk: 4,
            start: 0.0,
            nlat,
            nlon,
            times: Vec::new(),
            steps: Vec::new(),
            data: vec![Vec::new(); vars.len()],
        };
        let wdir = dir.join("weather");
        crate::io::weather::write_meta(&rec, &wdir, 1800.0).unwrap();
        for s in 0..n_samples {
            let step = 12 * s as u64;
            for (vi, v) in vars.iter().enumerate() {
                let (o, sc) = rec.transforms[vi];
                for c in 0..nlat * nlon {
                    rec.data[vi].push(f16_from_f32(((f(v, s, c) as f64 - o) * sc) as f32));
                }
            }
            rec.times.push(step as f64 * 1800.0);
            rec.steps.push(step);
            if rec.times.len() == rec.chunk {
                crate::io::weather::write_chunk(&rec, &wdir).unwrap();
                rec.clear();
            }
        }
        crate::io::weather::write_chunk(&rec, &wdir).unwrap();
    }

    /// The H and L marks at "Now" come from the pressure averaged over one solar day
    /// (owner's complaint of 2026-12-21, "the letters pulsate"): a ripple that makes a low
    /// at one hour and a high at the next leaves no mark, a fixed low keeps its mark at
    /// every hour, while the isobar image stays the hour's own; a single snapshot is used
    /// alone.
    #[test]
    fn centres_on_the_daily_mean() {
        let dir = fake_run("flow_centres");
        let nlon = 16;
        let low = 3 * nlon + 4;
        let ripple = 4 * nlon + 12;
        // 8 samples 6 h apart: a fixed low of 15 hPa; ±3 hPa alternating at another cell
        write_stream(&dir, &["psl"], 8, &|_, s, c| {
            if c == low {
                101325.0 - 1500.0
            } else if c == ripple {
                101325.0 + if s % 2 == 0 { -300.0 } else { 300.0 }
            } else {
                101325.0
            }
        });
        let mut e = Explorer::open(&dir, 32, 16).unwrap();
        assert!((e.centre_window() - e.archive.orbit.solar_day()).abs() < 1e-6);
        assert_eq!(e.centre_steps(36), vec![12, 24, 36, 48]);
        assert_eq!(e.centre_steps(0), vec![0, 12, 24, 36]);
        let at = |s: u64| TimeSel::Snapshot {
            step: 12 * s,
            anomaly: false,
        };
        // the hour alone: the ripple is a centre, a low at even and a high at odd hours
        let g = e.archive.grid.clone();
        let orog = e.archive.orography();
        let hour = |e: &mut Explorer, s: u64| {
            let p: Vec<f32> = e
                .archive
                .field("psl", at(s), 0)
                .unwrap()
                .iter()
                .map(|x| x / 100.0)
                .collect();
            find_centres(&p, &g, &orog, e.archive.planet.radius)
        };
        let (c2, c3) = (hour(&mut e, 2), hour(&mut e, 3));
        assert_eq!((c2.len(), c3.len()), (2, 2));
        assert!(c2.iter().any(|c| !c.high) && c3.iter().filter(|c| c.high).count() == 1);
        // the daily mean: only the fixed low, at every hour, with the mean's pressure
        let mut images = Vec::new();
        for s in 0..8 {
            let (img, c, n) = e.pressure_with_samples(at(s)).unwrap();
            // 6-hourly samples, a day of 24 h: four, moved inside the run at its ends
            assert_eq!(n, 4, "hour {s}");
            assert_eq!(c.len(), 1, "hour {s}: {c:?}");
            assert!(!c[0].high && (c[0].hpa - 998.25).abs() < 0.01, "{c:?}");
            assert!((c[0].lat - g.lat[3].to_degrees()).abs() < 1e-9);
            images.push(img.data);
        }
        // the isobars stay the hour's own
        assert_ne!(images[2], images[3]);
        // a single saved pressure is used alone (as before)
        let dir1 = fake_run("flow_centres_one");
        let mut p = vec![1013.25e2f32; 8 * nlon];
        p[low] -= 1500.0;
        npy::write(&dir1.join("fields/psl_001000.npy"), &p, &[8, 16]).unwrap();
        let mut e1 = Explorer::open(&dir1, 32, 16).unwrap();
        let (_, c, n) = e1
            .pressure_with_samples(TimeSel::Snapshot {
                step: 1000,
                anomaly: false,
            })
            .unwrap();
        assert_eq!((n, c.len()), (1, 1));
        let _ = std::fs::remove_dir_all(&dir);
        let _ = std::fs::remove_dir_all(&dir1);
    }

    #[test]
    fn stream_snapshots_winds_and_meteogram() {
        let dir = fake_run("flow_stream");
        // 10 samples (6 h apart, January): u alternates ±5 in the south, steady 5 in the
        // north; v = 0; tas = 270 + sample; precip 1 mm/day
        let nlon = 16;
        write_stream(
            &dir,
            &["uas", "vas", "tas", "precip"],
            10,
            &|v, s, c| match v {
                "uas" if c / nlon < 4 => 5.0,
                "uas" => {
                    if s % 2 == 0 {
                        5.0
                    } else {
                        -5.0
                    }
                }
                "vas" => 0.0,
                "tas" => 270.0 + s as f32,
                _ => 1.0 / 86400.0,
            },
        );
        let mut e = Explorer::open(&dir, 32, 16).unwrap();
        let w = e.archive.weather.as_ref().unwrap();
        assert_eq!((w.len(), w.nchunks()), (10, 3));
        // the stream's samples are "Now" steps; values come back from f16
        let steps = e.archive.snapshot_steps(&["tas"]);
        assert!(steps.contains(&108) && steps.contains(&1000));
        let t = e
            .archive
            .field(
                "tas",
                TimeSel::Snapshot {
                    step: 108,
                    anomaly: false,
                },
                0,
            )
            .unwrap();
        assert!((t[5] - 279.0).abs() < 0.01, "{}", t[5]);
        // climatological wind from the stream (January only has samples)
        assert!(e.wind_available(WindLevel::Surface, TimeSel::Month(0)));
        // the stream has January only: no June winds (and no error from a "true" answer)
        assert!(!e.wind_available(WindLevel::Surface, TimeSel::Month(5)));
        assert!(e.wind(WindLevel::Surface, TimeSel::Month(5)).is_err());
        let f = e.wind(WindLevel::Surface, TimeSel::Month(0)).unwrap();
        let px = |row: usize| &f.data[(row * 32 + 3) * 4..(row * 32 + 3) * 4 + 4];
        assert!(
            (px(1)[0] - 5.0).abs() < 1e-3 && (px(1)[3] - 1.0).abs() < 1e-3,
            "{:?}",
            px(1)
        );
        assert!(
            px(14)[0].abs() < 1e-3 && px(14)[3].abs() < 1e-3,
            "{:?}",
            px(14)
        );
        // meteogram: all samples within ±2 days of step 60 (day 1.25)
        let m = e.meteogram(30.0, 45.0, 60, 2.0).unwrap();
        assert_eq!(m.days.len(), 10);
        assert_eq!(m.now, 5);
        let t = &m.series.iter().find(|s| s.0 == "t").unwrap().2;
        assert!((t[3] - (-0.15)).abs() < 0.02, "{}", t[3]);
        let p = &m.series.iter().find(|s| s.0 == "precip").unwrap().2;
        assert!((p[0] - 1.0).abs() < 2e-3);
        let dir_ = &m.series.iter().find(|s| s.0 == "dir").unwrap().2;
        assert!(
            (dir_[0] - 270.0).abs() < 1e-3,
            "westerly wind blows from 270°: {}",
            dir_[0]
        );
        let _ = std::fs::remove_dir_all(&dir);
    }

    /// Part C (owner, 2026-12-17): the ocean's own currents where the run saved them (the
    /// mixed layer's uo, vo; the whole layer's uo_layer, vo_layer), and the surface winds
    /// from monthly uas, vas, tas alone (no weather stream), at every climate scale.
    #[test]
    fn ocean_currents_and_monthly_winds() {
        let dir = fake_run("flow_currents");
        let g = GaussianGrid::new(8, 16);
        let n = g.len();
        let put = |name: &str, f: &dyn Fn(usize) -> f32| {
            let d: Vec<f32> = (0..12).flat_map(|_| (0..n).map(f)).collect();
            npy::write(
                &dir.join(format!("climatology/monthly_{name}.npy")),
                &d,
                &[12, 8, 16],
            )
            .unwrap();
        };
        let e = Explorer::open(&dir, 32, 16).unwrap();
        assert!(!e.ocean_currents_available(TimeSel::Year, false));
        assert!(!e.wind_available(WindLevel::Surface, TimeSel::Year));
        put("uo", &|_| 0.1);
        put("vo", &|_| 0.0);
        put("uo_layer", &|_| 0.0);
        put("vo_layer", &|i| if i / 16 < 4 { 0.05 } else { -0.05 });
        put("uas", &|_| -5.0);
        put("vas", &|_| 2.0);
        let mut e = Explorer::open(&dir, 32, 16).unwrap();
        for sel in [TimeSel::Year, TimeSel::Season(2), TimeSel::Month(7)] {
            assert!(e.ocean_currents_available(sel, false));
            assert!(e.ocean_currents_available(sel, true));
            let m = e.ocean_currents(sel, false).unwrap();
            let px = |f: &FlowImage, row: usize, c: usize| f.data[(row * 32 + 8) * 4 + c];
            assert!((px(&m, 3, 0) - 0.1).abs() < 1e-6 && px(&m, 3, 1).abs() < 1e-6);
            assert_eq!(px(&m, 3, 3), 1.0);
            let l = e.ocean_currents(sel, true).unwrap();
            assert!(px(&l, 1, 1) > 0.04 && px(&l, 14, 1) < -0.04);
            assert!(e.wind_available(WindLevel::Surface, sel));
            let w = e.wind(WindLevel::Surface, sel).unwrap();
            assert!((px(&w, 5, 0) + 5.0).abs() < 1e-4 && (px(&w, 5, 1) - 2.0).abs() < 1e-4);
        }
        assert!(!e.ocean_currents_available(
            TimeSel::Snapshot {
                step: 2000,
                anomaly: false
            },
            false
        ));
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn ekman_heat_transport_and_centres() {
        let dir = fake_run("flow_clim");
        let g = GaussianGrid::new(8, 16);
        let n = g.len();
        let put = |name: &str, f: &dyn Fn(usize) -> f32| {
            let d: Vec<f32> = (0..12).flat_map(|_| (0..n).map(f)).collect();
            npy::write(
                &dir.join(format!("climatology/monthly_{name}.npy")),
                &d,
                &[12, 8, 16],
            )
            .unwrap();
        };
        let lat = |i: usize| g.lat[i / 16];
        put("tauu", &|_| 0.1);
        put("tauv", &|_| 0.0);
        put("tos", &|i| {
            300.0 - 20.0 * lat(i).sin().powi(2) as f32 + if i % 16 == 3 { 2.0 } else { 0.0 }
        });
        // net TOA heating in the tropics, cooling at high latitudes
        put("asr", &|i| (300.0 * lat(i).cos().powi(2)) as f32);
        put("olr", &|_| 150.0);
        put("surface_heat", &|i| {
            (50.0 * (lat(i).cos().powi(2) - 0.6)) as f32
        });
        // a high centred on row 2, column 4
        put("psl", &|i| {
            let (j, k) = (i / 16, i % 16);
            let d2 = ((j as f64 - 2.0).powi(2) + (k as f64 - 4.0).powi(2)) as f32;
            101000.0 + 1500.0 * (-d2 / 2.0).exp()
        });
        let mut e = Explorer::open(&dir, 32, 16).unwrap();
        // eastward stress: transport to the right of the wind (south in the NH, north in the SH)
        let f = e.ocean_drift(TimeSel::Year).unwrap();
        {
            // a non-rotating planet has no Ekman drift (f = 0): unavailable, not inf/NaN
            let omega = e.archive.planet.rotation_rate;
            e.archive.planet.rotation_rate = 0.0;
            assert!(!e.ocean_available(TimeSel::Year));
            assert!(e.ocean_drift(TimeSel::Year).is_err());
            e.archive.planet.rotation_rate = omega;
        }
        let v_at = |row: usize| f.data[(row * 32 + 8) * 4 + 1];
        assert!(v_at(3) < 0.0 && v_at(12) > 0.0, "{} {}", v_at(3), v_at(12));
        // from monthly fields alone (no weather stream, no whole-run means), as the runs of
        // cases/bench/q53 save them: the drift at every scale (owner, 2026-12-17, part C)
        for sel in [TimeSel::Year, TimeSel::Season(1), TimeSel::Month(4)] {
            assert!(e.ocean_available(sel));
            assert!(e.ocean_drift(sel).is_ok());
        }
        assert_eq!(f.data[(3 * 32 + 8) * 4], 0.0);
        // the warm column is a positive SST anomaly
        let anom_max = f.data.chunks(4).map(|p| p[2]).fold(f32::MIN, f32::max);
        assert!(anom_max > 1.5 && anom_max <= 2.0 + 1e-3, "{anom_max}");
        // transport: northward in the NH, southward in the SH, antisymmetric, ~0 at the poles
        let h = e.heat_transport().unwrap();
        let k = h.lat.len();
        assert_eq!(k, 7);
        assert!(h.total[1] > 0.0 && h.total[k - 2] < 0.0);
        assert!((h.total[1] + h.total[k - 2]).abs() < 1e-6 * h.total[1].abs().max(1.0));
        assert!(h.total[k / 2].abs() < 1e-6 * h.total[1]);
        let (atm, oc) = (h.atmosphere.unwrap(), h.ocean.unwrap());
        assert!((atm[1] - (h.total[1] - oc[1])).abs() < 1e-9);
        assert!(h.lat[0] > 0.0 && h.lat[k - 1] < 0.0 && h.lat[k / 2].abs() < 1e-9);
        // pressure: one high, at the bump
        let (img, centres) = e.pressure(TimeSel::Year).unwrap();
        assert_eq!(img.unit, "hPa");
        assert!(img.range.1 > 1020.0);
        let highs: Vec<_> = centres.iter().filter(|c| c.high).collect();
        assert_eq!(highs.len(), 1, "{centres:?}");
        assert!(
            (highs[0].lat - g.lat[2].to_degrees()).abs() < 1e-9,
            "{:?} {}",
            highs[0],
            g.lat[2].to_degrees()
        );
        assert!((highs[0].lon - 90.0).abs() < 1e-9);
        let _ = std::fs::remove_dir_all(&dir);
    }
}
