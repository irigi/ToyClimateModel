//! The explorer's maps of a saved run on a regular display grid (SPEC.md P9, V0).
//!
//! Pointwise products (units, sea-level temperature, relative humidity) are computed on
//! the run's Gaussian grid and then interpolated to the display grid ([`super::regrid`]). Climate
//! classes are classified per display pixel from the interpolated monthly temperature and
//! precipitation, so class borders follow the interpolated climate instead of the model's
//! cells (a display choice, stated in the legend).

use super::archive::RunArchive;
use super::height;
use super::koppen;
use super::regrid::CubicRegridder;
use super::relief::Relief;
use super::surface;
use super::time::TimeSel;
use crate::grid::PointSampler;
use crate::physics::Condensable;
use std::path::Path;

/// One of the explorer's maps.
#[derive(Debug, Clone, PartialEq)]
pub enum Product {
    /// Precipitation: mm/yr (year), mm per month (season, month), mm/day (snapshot); a year
    /// is 365.25 days and a month a twelfth of that on every planet (the atlas limits are
    /// Earth amounts).
    Rainfall,
    /// Near-surface air temperature \[°C\], actual or reduced to sea level (with the model's
    /// own lapse rate, [`height`]). "Actual" is at the model's surface, or at the drawn
    /// ground with [`Explorer::set_ground`].
    Temperature { sea_level: bool },
    /// Near-surface relative humidity \[%\].
    Humidity,
    /// Total cloud cover \[%\]: at "Now" `clt_now` (the cover of the step's own clouds) where
    /// the run has it, else `clt` (the cover the radiation used, one step older; owner,
    /// 2026-12-17, question 108). See [`Explorer::cover_var`].
    Clouds,
    /// The planet view's cloud reflection \[%\] at "Now" where the run saved cloud water:
    /// c τ / (τ + 7.7) of each model cell's cover and cloud water `clwvi`, the drawn detail's
    /// formula ([`surface::cloud_reflection`]; owner, 2026-12-17).
    CloudBrightness,
    /// Snow cover fraction S / (S + S_c).
    SnowCover,
    /// Sea-ice fraction.
    SeaIce,
    /// Köppen–Geiger code (index into [`koppen::CLASSES`]); the climate, not a period.
    Koppen,
    /// Plain class (index into [`koppen::PLAIN`]).
    PlainClass,
    /// A stored variable as it is, at a level of a 3-D snapshot field.
    Raw { var: String, level: usize },
}

impl Product {
    /// Parse the names the viewer uses: "rainfall", "temperature", "temperature_sl",
    /// "humidity", "clouds", "snow", "sea_ice", "koppen", "plain", or "raw:<var>".
    pub fn parse(name: &str, level: usize) -> Option<Self> {
        Some(match name {
            "rainfall" => Product::Rainfall,
            "temperature" => Product::Temperature { sea_level: false },
            "temperature_sl" => Product::Temperature { sea_level: true },
            "humidity" => Product::Humidity,
            "clouds" => Product::Clouds,
            "cloud_brightness" => Product::CloudBrightness,
            "snow" => Product::SnowCover,
            "sea_ice" => Product::SeaIce,
            "koppen" => Product::Koppen,
            "plain" => Product::PlainClass,
            _ => Product::Raw {
                var: name.strip_prefix("raw:")?.to_string(),
                level,
            },
        })
    }
}

/// A map on the display grid.
#[derive(Debug, Clone)]
pub struct ProductImage {
    pub width: usize,
    pub height: usize,
    /// `[row][col]`, row 0 at the north.
    pub data: Vec<f32>,
    pub unit: String,
    /// Finite minimum and maximum.
    pub range: (f32, f32),
}

/// Monthly climate at one point (the point view's climate chart).
#[derive(Debug, Clone)]
pub struct PointClimate {
    /// Monthly mean near-surface temperature \[°C\].
    pub t: Vec<f64>,
    /// Monthly precipitation \[mm per twelfth of 365.25 days\] in each calendar month.
    pub p: Vec<f64>,
    /// None if the run does not cover every month (the class needs all of them).
    pub koppen: Option<usize>,
    /// Model orography at the point \[m\].
    pub orography: f64,
    /// The drawn ground's height \[m\] that `t` (and the class) is corrected to with
    /// [`Explorer::set_ground`]; None: `t` is at the model's surface.
    pub ground: Option<f64>,
}

/// Γ, the model's surface height and the drawn ground's height on the display grid.
type GroundTerms = Result<(Vec<f32>, Vec<f32>, Vec<f64>), String>;

/// A saved run prepared for the explorer.
pub struct Explorer {
    pub archive: RunArchive,
    /// Clamped cubic regridder of the flows, the isobars and the planet colours (always
    /// smooth: the view switch does not apply to them).
    pub regridder: CubicRegridder,
    /// Regridder of the product maps and climate classes: `regridder`'s cubic or the
    /// model cells, after [`Explorer::set_smooth`].
    view: CubicRegridder,
    pub relief: Relief,
    koppen_cache: Option<Vec<f32>>,
    /// Values at the drawn ground ([`Explorer::set_ground`]).
    ground: bool,
}

fn to_real(v: &[f32]) -> Vec<crate::Real> {
    v.iter().map(|&x| x as crate::Real).collect()
}

fn anomaly_sel(sel: TimeSel) -> bool {
    matches!(sel, TimeSel::Snapshot { anomaly: true, .. })
}

fn range(d: &[f32]) -> (f32, f32) {
    d.iter()
        .filter(|x| x.is_finite())
        .fold((f32::INFINITY, f32::NEG_INFINITY), |(a, b), &x| {
            (a.min(x), b.max(x))
        })
}

impl Explorer {
    /// Open a run for display on a `width` × `height` grid. The relief comes from the
    /// run's heightmap if it is found, else the world is drawn as ocean.
    pub fn open(dir: &Path, width: usize, height: usize) -> Result<Self, String> {
        let archive = RunArchive::open(dir)?;
        let regridder = CubicRegridder::new(&archive.grid, width, height);
        let relief = match &archive.heightmap {
            Some(p) => Relief::from_file(p, width, height)?,
            None => Relief::aquaplanet(width, height),
        };
        Ok(Explorer {
            archive,
            view: regridder.clone(),
            regridder,
            relief,
            koppen_cache: None,
            ground: false,
        })
    }

    /// Whether values can be shown at the drawn ground: the run has a heightmap and the
    /// model's lapse rate ([`RunArchive::lapse`], computed here once if it was not yet).
    pub fn ground_possible(&self) -> bool {
        self.archive.heightmap.is_some() && self.archive.lapse().is_ok()
    }

    /// Temperature, climate classes, the point view, the meteogram and the planet's growing
    /// season at the drawn ground (on) or at the model's surface (off, the default): one
    /// correction, t − Γ (z_ground − z_model) with the model's lapse rate of the calendar month
    /// ([`height`]; question 197). Display only; a clicked cell's value stays the model's.
    pub fn set_ground(&mut self, on: bool) {
        let on = on && self.ground_possible();
        if on != self.ground {
            self.ground = on;
            self.koppen_cache = None;
        }
    }

    pub fn ground(&self) -> bool {
        self.ground
    }

    /// The calendar months of a selection (a snapshot: its own month).
    fn months_at(&self, sel: TimeSel) -> Vec<usize> {
        match sel {
            TimeSel::Snapshot { step, .. } => vec![self.archive.month_of_step(step)],
            s => self.months_of(s),
        }
    }

    /// The model's lapse rate of month `m` on the display grid (the view's regridding), and
    /// the model's surface height and the drawn ground's there.
    fn ground_terms(&self, gamma: &[f64]) -> GroundTerms {
        let g: Vec<f32> = gamma.iter().map(|&x| x as f32).collect();
        let zm = self.regrid_view(&self.archive.orography());
        let zt = self
            .relief
            .elev
            .iter()
            .zip(&self.relief.land)
            .map(|(&e, &l)| height::drawn_height(e, l))
            .collect();
        Ok((self.regrid_view(&g), zm, zt))
    }

    /// Correct a display-grid temperature \[K or °C\] of month(s) with Γ to the drawn ground.
    fn to_ground(&self, t: &mut [f32], gamma: &[f64]) -> Result<(), String> {
        let (g, zm, zt) = self.ground_terms(gamma)?;
        for (((x, g), zm), zt) in t.iter_mut().zip(&g).zip(&zm).zip(&zt) {
            *x = height::t_at(*x as f64, *zm as f64, *zt, *g as f64) as f32;
        }
        Ok(())
    }

    /// The drawn ground's height at (lat, lon) \[degrees\]: the display pixel that holds it.
    pub fn ground_height_at(&self, lat: f64, lon: f64) -> f64 {
        let r = &self.relief;
        let row = (((90.0 - lat) / 180.0 * r.height as f64) as usize).min(r.height - 1);
        let col = ((lon.rem_euclid(360.0) / 360.0 * r.width as f64) as usize).min(r.width - 1);
        let i = row * r.width + col;
        height::drawn_height(r.elev[i], r.land[i])
    }

    /// Seconds of the monthly amounts: a twelfth of 365.25 days on every planet (the atlas
    /// limits are Earth amounts; owner, 2026-12-17), not the calendar's own month.
    fn month_seconds(&self) -> f64 {
        koppen::EARTH_MONTH_S
    }

    /// Whether the product can be drawn for the selection.
    pub fn available(&self, p: &Product, sel: TimeSel) -> bool {
        let a = &self.archive;
        let snap = matches!(sel, TimeSel::Snapshot { .. });
        match p {
            Product::Rainfall => a.has("precip", sel),
            Product::Temperature { sea_level: false } => a.has("tas", sel),
            // reduced with the model's lapse rate: needs it (no fixed 6.5 K/km; question 197)
            Product::Temperature { sea_level: true } => a.has("tas", sel) && a.lapse().is_ok(),
            Product::Humidity => match sel {
                TimeSel::Snapshot { step, anomaly } => {
                    let s = TimeSel::Snapshot {
                        step,
                        anomaly: false,
                    };
                    !anomaly && (a.has("rh", s) || (a.has("huss", s) && a.has("tas", s)))
                }
                // every month the mean needs (a.has checks that the run covers them)
                _ => a.has_monthly("huss") && a.has_monthly("tas") && a.has("tas", sel),
            },
            Product::Clouds => a.has("clt", sel) || Self::cover_var(a, sel) == "clt_now",
            // "Now" only, with cloud water at the step
            Product::CloudBrightness => {
                matches!(sel, TimeSel::Snapshot { anomaly: false, .. })
                    && self.available(&Product::Clouds, sel)
                    && a.has("clwvi", sel)
            }
            // covers, not anomalies: an anomaly of snow mass is not a cover fraction
            Product::SnowCover => !anomaly_sel(sel) && a.has("snw", sel),
            Product::SeaIce => !anomaly_sel(sel) && a.has("sic", sel),
            Product::Koppen | Product::PlainClass => {
                // classes need every month of the year
                !snap && a.has_climate("tas") && a.has_climate("precip")
            }
            Product::Raw { var, .. } => a.has(var, sel),
        }
    }

    /// The cloud cover shown for a selection: `clt_now` at a "Now" step that has it (not
    /// as an anomaly: the climatology is of `clt`), else `clt`.
    pub fn cover_var(a: &RunArchive, sel: TimeSel) -> &'static str {
        match sel {
            TimeSel::Snapshot {
                step,
                anomaly: false,
            } if a.has(
                "clt_now",
                TimeSel::Snapshot {
                    step,
                    anomaly: false,
                },
            ) =>
            {
                "clt_now"
            }
            _ => "clt",
        }
    }

    fn regrid(&self, g: &[f32]) -> Vec<f32> {
        self.regridder.regrid(g)
    }

    /// Regrid for a product map, in the chosen view.
    fn regrid_view(&self, g: &[f32]) -> Vec<f32> {
        self.view.regrid(g)
    }

    fn image(&self, data: Vec<f32>, unit: &str) -> ProductImage {
        ProductImage {
            width: self.regridder.width,
            height: self.regridder.height,
            range: range(&data),
            data,
            unit: unit.to_string(),
        }
    }

    /// Near-surface relative humidity \[0–1\] on the Gaussian grid for one calendar month,
    /// from the monthly mean specific humidity, temperature and sea-level pressure (the
    /// surface pressure from the hypsometric equation with the model orography).
    fn rh_month(&mut self, m: usize, orog: &[f32]) -> Result<Vec<f32>, String> {
        let q = self.archive.monthly("huss")?[m].clone();
        let t = self.archive.monthly("tas")?[m].clone();
        let psl = if self.archive.has_monthly("psl") {
            Some(self.archive.monthly("psl")?[m].clone())
        } else {
            None
        };
        Ok(self.rh_from(&q, &t, psl.as_deref(), orog, m))
    }

    /// Relative humidity \[0–1\] from specific humidity, temperature and sea-level
    /// pressure (surface pressure from the hypsometric equation with the model orography and
    /// the model's lapse rate of calendar month `m`; isothermal where the run has none).
    fn rh_from(
        &self,
        q: &[f32],
        t: &[f32],
        psl: Option<&[f32]>,
        orog: &[f32],
        m: usize,
    ) -> Vec<f32> {
        let planet = &self.archive.planet;
        let water = Condensable::water();
        let gamma = self.archive.lapse().ok().map(|l| &l.gamma[m]);
        (0..q.len())
            .map(|i| {
                let z = orog[i].max(0.0) as f64;
                let tk = t[i] as f64;
                let p0 = psl.map_or(planet.p0, |p| p[i] as f64);
                let ps = height::ps_from_psl(p0, tk, z, gamma.map_or(0.0, |g| g[i]), planet);
                (q[i] as f64 / water.qsat(planet, tk, ps)).clamp(0.0, 1.0) as f32
            })
            .collect()
    }

    /// Months of a climatological selection.
    fn months_of(&self, sel: TimeSel) -> Vec<usize> {
        match sel {
            TimeSel::Month(m) => vec![m.min(self.archive.nmonths() - 1)],
            TimeSel::Season(k) => self.archive.seasons()[k.min(3)].clone(),
            _ => (0..self.archive.nmonths()).collect(),
        }
    }

    /// Köppen codes on the display grid (computed once per run).
    fn koppen_display(&mut self) -> Result<Vec<f32>, String> {
        if let Some(k) = &self.koppen_cache {
            return Ok(k.clone());
        }
        let ms = self.month_seconds();
        let seasonless = self.seasonless();
        let nm = self.archive.nmonths();
        let t: Vec<Vec<f32>> = self.archive.monthly("tas")?.clone();
        let p: Vec<Vec<f32>> = self.archive.monthly("precip")?.clone();
        let mut td: Vec<Vec<f32>> = t.iter().map(|f| self.regrid_view(f)).collect();
        if self.ground {
            let l = self.archive.lapse()?.gamma.clone();
            for (m, f) in td.iter_mut().enumerate() {
                self.to_ground(f, &l[m])?;
            }
        }
        let pd: Vec<Vec<f32>> = p.iter().map(|f| self.regrid_view(f)).collect();
        let n = self.regridder.width * self.regridder.height;
        let mut tt = vec![0.0; nm];
        let mut pp = vec![0.0; nm];
        let codes: Vec<f32> = (0..n)
            .map(|i| {
                for m in 0..nm {
                    tt[m] = td[m][i] as f64 - 273.15;
                    pp[m] = (pd[m][i] as f64 * ms).max(0.0);
                }
                koppen::classify_place(&tt, &pp, seasonless) as f32
            })
            .collect();
        self.koppen_cache = Some(codes.clone());
        Ok(codes)
    }

    /// A planet without seasons: no obliquity and a circular orbit, so every month of the
    /// year has the same insolation. Its climate classes come from annual values (SPEC.md
    /// §9.4.9).
    pub fn seasonless(&self) -> bool {
        let o = &self.archive.orbit;
        o.obliquity.abs() < 1e-9 && o.eccentricity.abs() < 1e-9
    }

    /// The substellar point (latitude, longitude) \[degrees\] from the run's own annual mean
    /// incoming sunshine `rsdt`: the direction of the rsdt- and area-weighted mean position
    /// of the cells, which for sunshine ∝ cos(angle to the star) points at the star. None
    /// without `rsdt`, or where the sunshine has no single centre (a planet that turns: the
    /// mean points at a pole or nowhere).
    pub fn substellar(&mut self) -> Option<(f64, f64)> {
        let r = self.archive.field("rsdt", TimeSel::Year, 0).ok()?;
        let g = &self.archive.grid;
        let (mut x, mut y, mut z, mut tot) = (0.0, 0.0, 0.0, 0.0);
        for j in 0..g.nlat {
            let (sl, cl) = g.lat[j].sin_cos();
            for i in 0..g.nlon {
                let w = g.weights[j] * r[j * g.nlon + i].max(0.0) as f64;
                let (so, co) = g.lon[i].sin_cos();
                x += w * cl * co;
                y += w * cl * so;
                z += w * sl;
                tot += w;
            }
        }
        let h = (x * x + y * y).sqrt();
        // a cos-law day side gives |mean| = 2/3 of the weight; a zonal band gives h ≈ 0
        if tot <= 0.0 || h < 0.2 * tot {
            return None;
        }
        Some((
            z.atan2(h).to_degrees(),
            y.atan2(x).to_degrees().rem_euclid(360.0),
        ))
    }

    /// The display view: the smooth view (clamped cubic interpolation, the default) or the
    /// model grid (each model cell drawn flat), for the product maps and climate classes;
    /// flows, isobars and the planet colours stay smooth. Display only; the data are
    /// unchanged.
    pub fn set_smooth(&mut self, smooth: bool) {
        let (w, h) = (self.regridder.width, self.regridder.height);
        self.view = if smooth {
            self.regridder.clone()
        } else {
            CubicRegridder::cells(&self.archive.grid, w, h)
        };
        self.koppen_cache = None;
    }

    /// Draw a product for a selection.
    pub fn product(&mut self, p: &Product, sel: TimeSel) -> Result<ProductImage, String> {
        if !self.available(p, sel) {
            return Err(format!("{p:?} is not available for {sel:?}"));
        }
        match p {
            Product::Koppen => {
                let k = self.koppen_display()?;
                Ok(self.image(k, "class"))
            }
            Product::PlainClass => {
                let k = self.koppen_display()?;
                let p = k
                    .iter()
                    .map(|c| koppen::plain_class(*c as usize) as f32)
                    .collect();
                Ok(self.image(p, "class"))
            }
            Product::Temperature { sea_level: false } if self.ground && !anomaly_sel(sel) => {
                let (g, unit) = self.product_grid(p, sel)?;
                let mut d = self.regrid_view(&g);
                let gamma = self.archive.lapse()?.mean_of(&self.months_at(sel));
                self.to_ground(&mut d, &gamma)?;
                Ok(self.image(d, unit))
            }
            _ => {
                let (g, unit) = self.product_grid(p, sel)?;
                Ok(self.image(self.regrid_view(&g), unit))
            }
        }
    }

    /// The value of a product in the model cell that holds (`lat`, `lon`) \[degrees\], with
    /// its unit and the cell centre \[degrees\]: what the model computed there, in either view.
    pub fn cell_value(
        &mut self,
        p: &Product,
        sel: TimeSel,
        lat: f64,
        lon: f64,
    ) -> Result<(f64, String, f64, f64), String> {
        if !self.available(p, sel) {
            return Err(format!("{p:?} is not available for {sel:?}"));
        }
        let g = &self.archive.grid;
        let j = super::regrid::grid_row(g, lat.to_radians());
        let i = super::regrid::grid_col(g, lon.to_radians());
        let (clat, clon) = (g.lat[j].to_degrees(), g.lon[i].to_degrees());
        let k = j * g.nlon + i;
        match p {
            Product::Koppen | Product::PlainClass => {
                let ms = self.month_seconds();
                let t: Vec<f64> = self
                    .archive
                    .monthly("tas")?
                    .iter()
                    .map(|f| f[k] as f64 - 273.15)
                    .collect();
                let pr: Vec<f64> = self
                    .archive
                    .monthly("precip")?
                    .iter()
                    .map(|f| (f[k] as f64 * ms).max(0.0))
                    .collect();
                let c = koppen::classify_place(&t, &pr, self.seasonless());
                let v = if matches!(p, Product::PlainClass) {
                    koppen::plain_class(c)
                } else {
                    c
                };
                Ok((v as f64, "class".into(), clat, clon))
            }
            _ => {
                let (f, unit) = self.product_grid(p, sel)?;
                Ok((f[k] as f64, unit.to_string(), clat, clon))
            }
        }
    }

    /// A product on the model's Gaussian grid with its unit (not the climate classes, which
    /// are classified on the display grid).
    fn product_grid(
        &mut self,
        p: &Product,
        sel: TimeSel,
    ) -> Result<(Vec<f32>, &'static str), String> {
        let anomaly = matches!(sel, TimeSel::Snapshot { anomaly: true, .. });
        let a = &mut self.archive;
        match p {
            Product::Rainfall => {
                let g = a.field("precip", sel, 0)?;
                let (k, unit) = match sel {
                    TimeSel::Year => (koppen::EARTH_YEAR_S, "mm/yr"),
                    TimeSel::Snapshot { .. } => (86400.0, "mm/day"),
                    _ => (koppen::EARTH_MONTH_S, "mm/month"),
                };
                let g: Vec<f32> = g.iter().map(|x| (*x as f64 * k) as f32).collect();
                Ok((g, unit))
            }
            Product::Temperature { sea_level } => {
                let mut g = a.field("tas", sel, 0)?;
                if !anomaly {
                    g.iter_mut().for_each(|x| *x -= 273.15);
                }
                if *sea_level && !anomaly {
                    // to 0 m with the model's lapse rate of the selection's months
                    let months = match sel {
                        TimeSel::Snapshot { step, .. } => vec![a.month_of_step(step)],
                        s => self.months_of(s),
                    };
                    let a = &self.archive;
                    let gamma = a.lapse()?.mean_of(&months);
                    for ((x, z), gm) in g.iter_mut().zip(a.orography()).zip(gamma) {
                        *x = height::t_at(*x as f64, z as f64, 0.0, gm) as f32;
                    }
                }
                Ok((g, "°C"))
            }
            Product::Humidity => {
                let g = if let TimeSel::Snapshot { step, .. } = sel {
                    if a.snapshots.get("rh").is_some_and(|s| s.contains(&step)) {
                        // lowest model level of the snapshot's relative humidity
                        a.field("rh", sel, usize::MAX)?
                            .iter()
                            .map(|x| x.clamp(0.0, 1.0))
                            .collect()
                    } else {
                        // weather stream: near-surface humidity, temperature, pressure
                        let q = a.field("huss", sel, 0)?;
                        let t = a.field("tas", sel, 0)?;
                        let psl = if a.has("psl", sel) {
                            Some(a.field("psl", sel, 0)?)
                        } else {
                            None
                        };
                        let orog = a.orography();
                        let m = a.month_of_step(step);
                        self.rh_from(&q, &t, psl.as_deref(), &orog, m)
                    }
                } else {
                    let orog = a.orography();
                    let months = self.months_of(sel);
                    let mut acc = vec![0.0f32; self.archive.grid.len()];
                    for &m in &months {
                        for (s, x) in acc.iter_mut().zip(self.rh_month(m, &orog)?) {
                            *s += x;
                        }
                    }
                    acc.iter()
                        .map(|s| s / months.len() as f32)
                        .collect::<Vec<f32>>()
                };
                let g: Vec<f32> = g.iter().map(|x| 100.0 * x).collect();
                Ok((g, "%"))
            }
            Product::Clouds => {
                let v = Self::cover_var(a, sel);
                let g: Vec<f32> = a.field(v, sel, 0)?.iter().map(|x| 100.0 * x).collect();
                Ok((g, "%"))
            }
            Product::CloudBrightness => {
                let c = a.field(Self::cover_var(a, sel), sel, 0)?;
                let w = a.field("clwvi", sel, 0)?;
                let rl = a.r_liquid;
                let g: Vec<f32> = c
                    .iter()
                    .zip(&w)
                    .map(|(&c, &w)| {
                        (100.0 * surface::cloud_reflection(c.clamp(0.0, 1.0) as f64, w as f64, rl))
                            as f32
                    })
                    .collect();
                Ok((g, "%"))
            }
            Product::SnowCover => {
                let g = a.field("snw", sel, 0)?;
                let sc = surface::snow_cover_scale(a);
                let g: Vec<f32> = g.iter().map(|s| s.max(0.0) / (s.max(0.0) + sc)).collect();
                Ok((g, "fraction"))
            }
            Product::SeaIce => {
                let g = a.field("sic", sel, 0)?;
                Ok((g, "fraction"))
            }
            Product::Koppen | Product::PlainClass => {
                Err("climate classes are classified on the display grid".into())
            }
            Product::Raw { var, level } => {
                let g = a.field(var, sel, *level)?;
                Ok((g, ""))
            }
        }
    }

    /// The live planet view's surface colour (RGBA8, row-major) for a selection: the
    /// diagnostic vegetation of [`surface`] under the selection's snow and sea ice.
    pub fn surface_rgba(&mut self, sel: TimeSel) -> Result<Vec<u8>, String> {
        let plain = if self.available(&Product::PlainClass, TimeSel::Year) {
            Some(self.product(&Product::PlainClass, TimeSel::Year)?.data)
        } else {
            None
        };
        // the month that sets the season of the vegetation
        let month = match sel {
            TimeSel::Month(m) => Some(m),
            TimeSel::Season(k) => {
                let s = self.archive.seasons()[k.min(3)].clone();
                Some(s[s.len() / 2])
            }
            TimeSel::Snapshot { step, .. } => Some(self.archive.month_of_step(step)),
            TimeSel::Year => None,
        };
        let state_sel = match sel {
            TimeSel::Snapshot { step, .. } => TimeSel::Snapshot {
                step,
                anomaly: false,
            },
            s => s,
        };
        let (green_t, green_p) = match (month, plain.is_some()) {
            (Some(m), true) => {
                let t = self.archive.monthly("tas")?[m].clone();
                let p = self.archive.monthly("precip")?[m].clone();
                let (mut t, p) = (self.regrid(&t), self.regrid(&p));
                if self.ground {
                    // the growing season at the drawn ground (the planet is always smooth)
                    let gm: Vec<f32> = self.archive.lapse()?.gamma[m]
                        .iter()
                        .map(|&x| x as f32)
                        .collect();
                    let (g, zm) = (self.regrid(&gm), self.regrid(&self.archive.orography()));
                    for (i, x) in t.iter_mut().enumerate() {
                        let zt = height::drawn_height(self.relief.elev[i], self.relief.land[i]);
                        *x = height::t_at(*x as f64, zm[i] as f64, zt, g[i] as f64) as f32;
                    }
                }
                let ms = self.month_seconds();
                (
                    Some(t.iter().map(|x| x - 273.15).collect::<Vec<f32>>()),
                    Some(
                        p.iter()
                            .map(|x| (*x as f64 * ms) as f32)
                            .collect::<Vec<f32>>(),
                    ),
                )
            }
            _ => (None, None),
        };
        let snow = if self.available(&Product::SnowCover, state_sel) {
            Some(self.product(&Product::SnowCover, state_sel)?.data)
        } else {
            None
        };
        let ice = if self.available(&Product::SeaIce, state_sel) {
            Some(self.product(&Product::SeaIce, state_sel)?.data)
        } else {
            None
        };
        Ok(surface::colour(&surface::Inputs {
            relief: &self.relief,
            plain: plain.as_deref(),
            month_t: green_t.as_deref(),
            month_p: green_p.as_deref(),
            snow: snow.as_deref(),
            sea_ice: ice.as_deref(),
        }))
    }

    /// Monthly climate at (lat, lon) \[degrees\] for the point view.
    pub fn point(&mut self, lat: f64, lon: f64) -> Result<PointClimate, String> {
        let s = PointSampler::new(
            &self.archive.grid,
            lat.to_radians(),
            lon.to_radians().rem_euclid(std::f64::consts::TAU),
        );
        let nlon = self.archive.grid.nlon;
        let ms = self.month_seconds();
        let tm = self.archive.monthly("tas")?.clone();
        let pm = self.archive.monthly("precip")?.clone();
        let mut t: Vec<f64> = tm
            .iter()
            .map(|f| s.sample(&to_real(f), nlon) - 273.15)
            .collect();
        let ground = if self.ground {
            // the one correction at the point: Γ and z_model with the weights of the samples
            let pl = height::at_point(&self.archive, lat, lon)?;
            let zt = self.ground_height_at(lat, lon);
            for (x, g) in t.iter_mut().zip(&pl.gamma) {
                *x = height::t_at(*x, pl.z_model, zt, *g);
            }
            Some(zt)
        } else {
            None
        };
        let p: Vec<f64> = pm
            .iter()
            .map(|f| (s.sample(&to_real(f), nlon) * ms).max(0.0))
            .collect();
        let orog = s.sample(&to_real(&self.archive.orography()), nlon);
        Ok(PointClimate {
            koppen: self
                .archive
                .covers_year()
                .then(|| koppen::classify_place(&t, &p, self.seasonless())),
            t,
            p,
            orography: orog,
            ground,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::io::npy;

    #[test]
    fn rainfall_units_and_classes() {
        let dir = super::super::archive::tests::fake_run("products");
        let n = 8 * 16;
        // 1e-4 kg m-2 s-1 every month = 8.64 mm/day
        let p: Vec<f32> = vec![1.0e-4; 12 * n];
        npy::write(
            &dir.join("climatology/monthly_precip.npy"),
            &p,
            &[12, 8, 16],
        )
        .unwrap();
        let mut e = Explorer::open(&dir, 32, 16).unwrap();
        let y = e.product(&Product::Rainfall, TimeSel::Year).unwrap();
        assert_eq!(y.unit, "mm/yr");
        assert!((y.data[0] - 3155.76).abs() < 0.01, "{}", y.data[0]);
        let m = e.product(&Product::Rainfall, TimeSel::Month(0)).unwrap();
        assert!((m.data[5] - 262.98).abs() < 0.01, "{}", m.data[5]);
        let t = e
            .product(
                &Product::Temperature { sea_level: false },
                TimeSel::Month(2),
            )
            .unwrap();
        assert!((t.data[0] - (282.0 - 273.15)).abs() < 1e-4);
        // tas 7–18 °C, 263 mm every month: oceanic, Cfb
        let k = e.product(&Product::Koppen, TimeSel::Year).unwrap();
        assert!(k.data.iter().all(|&c| koppen::CLASSES[c as usize] == "Cfb"));
        let pl = e.product(&Product::PlainClass, TimeSel::Month(3)).unwrap();
        assert!(pl.data.iter().all(|&c| c == 9.0));
        assert!(!e.available(
            &Product::Koppen,
            TimeSel::Snapshot {
                step: 2000,
                anomaly: false
            }
        ));
        assert!(!e.available(&Product::Humidity, TimeSel::Year));
        let pt = e.point(45.0, 10.0).unwrap();
        assert_eq!(pt.t.len(), 12);
        assert!((pt.p[0] - 262.98).abs() < 0.01);
        assert_eq!(koppen::CLASSES[pt.koppen.unwrap()], "Cfb");
        let rgba = e.surface_rgba(TimeSel::Month(6)).unwrap();
        assert_eq!(rgba.len(), 32 * 16 * 4);
        let _ = std::fs::remove_dir_all(&dir);
    }

    /// A run that covers January and February only (owner, 2026-12-17): no year, no season
    /// that needs other months, no classes, no class at a point, no heat chart; the covered
    /// months and "Now" still draw. At "Now" the cloud cover is the step's own `clt_now`, and
    /// the planet's cloud brightness is c τ / (τ + 7.7) of each cell (the drawing's formula).
    #[test]
    fn missing_months_and_cover_now() {
        let dir = super::super::archive::tests::fake_run("missing");
        let n = 8 * 16;
        let tas: Vec<f32> = (0..12)
            .flat_map(|m| std::iter::repeat_n(if m < 2 { 280.0 } else { f32::NAN }, n))
            .collect();
        npy::write(&dir.join("climatology/monthly_tas.npy"), &tas, &[12, 8, 16]).unwrap();
        npy::write(
            &dir.join("climatology/monthly_precip.npy"),
            &tas,
            &[12, 8, 16],
        )
        .unwrap();
        for v in ["asr", "olr", "tas"] {
            npy::write(
                &dir.join(format!("climatology/mean_{v}.npy")),
                &vec![240.0f32; n],
                &[8, 16],
            )
            .unwrap();
        }
        // step 2000 at dt 1800 s: clt 0.4 (one step old), clt_now 0.7, cloud water 0.05 kg m-2
        npy::write(
            &dir.join("fields/clt_002000.npy"),
            &vec![0.4f32; n],
            &[8, 16],
        )
        .unwrap();
        npy::write(
            &dir.join("fields/clt_now_002000.npy"),
            &vec![0.7f32; n],
            &[8, 16],
        )
        .unwrap();
        npy::write(
            &dir.join("fields/clwvi_002000.npy"),
            &vec![0.05f32; n],
            &[8, 16],
        )
        .unwrap();
        let mut e = Explorer::open(&dir, 32, 16).unwrap();
        let a = &e.archive;
        assert_eq!(a.coverage_note(), "this run covers Jan and Feb only");
        assert!(
            !a.has("tas", TimeSel::Year),
            "a whole-run mean is not the year's"
        );
        assert!(a.has("tas", TimeSel::Month(1)) && !a.has("tas", TimeSel::Month(2)));
        // Dec-Feb needs December
        assert!(!a.has("tas", TimeSel::Season(0)));
        assert!(!e.available(&Product::Koppen, TimeSel::Year));
        assert!(!e.heat_transport_available());
        assert_eq!(e.point(45.0, 10.0).unwrap().koppen, None);
        let now = TimeSel::Snapshot {
            step: 2000,
            anomaly: false,
        };
        assert_eq!(Explorer::cover_var(&e.archive, now), "clt_now");
        let (c, ..) = e.cell_value(&Product::Clouds, now, 10.0, 10.0).unwrap();
        assert!((c - 70.0).abs() < 1e-4, "{c}");
        let (b, ..) = e
            .cell_value(&Product::CloudBrightness, now, 10.0, 10.0)
            .unwrap();
        let want = 100.0 * super::surface::cloud_reflection(0.7, 0.05, e.archive.r_liquid);
        assert!((b - want).abs() < 1e-3 && b < 70.0, "{b} {want}");
        // the climatology is of clt: an anomaly keeps clt
        let anom = TimeSel::Snapshot {
            step: 2000,
            anomaly: true,
        };
        assert_eq!(Explorer::cover_var(&e.archive, anom), "clt");
        assert!(!e.available(&Product::CloudBrightness, anom));
        let _ = std::fs::remove_dir_all(&dir);
    }

    /// The drawn-ground view is the one correction t − Γ (z_ground − z_model) of
    /// [`height`] (question 197): on land at 1500 m over a model surface at 500 m the
    /// temperature is Γ × 1000 m colder, over the sea (drawn at 0 m) Γ × 500 m warmer; where
    /// the ground is at the model's height nothing changes; the point view and the class
    /// follow; with the view off every product is bit for bit what it was; a run without
    /// t850 has no drawn ground and no sea-level reduction (no fixed 6.5 K/km).
    #[test]
    fn ground_view_is_one_correction() {
        let dir = super::super::archive::tests::fake_run("ground");
        let n = 8 * 16;
        let rate = |mm: f64| (mm / (365.25 * 86400.0 / 12.0)) as f32;
        npy::write(
            &dir.join("climatology/monthly_precip.npy"),
            &vec![rate(60.0); 12 * n],
            &[12, 8, 16],
        )
        .unwrap();
        // tas 280 + m; t850 colder by 3 + m/2 K; p_s 1000 hPa
        let t850: Vec<f32> = (0..12)
            .flat_map(|m| std::iter::repeat_n(280.0 + m as f32 - 3.0 - 0.5 * m as f32, n))
            .collect();
        npy::write(
            &dir.join("climatology/monthly_t850.npy"),
            &t850,
            &[12, 8, 16],
        )
        .unwrap();
        npy::write(
            &dir.join("climatology/monthly_ps.npy"),
            &vec![100000.0f32; 12 * n],
            &[12, 8, 16],
        )
        .unwrap();
        npy::write(
            &dir.join("fields/orog_000000.npy"),
            &vec![500.0f32; n],
            &[8, 16],
        )
        .unwrap();
        // heightmap 16 x 32: the northern half land at 1500 m, the southern half sea 1000 m deep
        let h: Vec<f32> = (0..16 * 32)
            .map(|k| if k / 32 < 8 { 1500.0 } else { -1000.0 })
            .collect();
        npy::write(&dir.join("heightmap.npy"), &h, &[16, 32]).unwrap();
        let m = dir.join("meta.json");
        let mut meta: serde_json::Value =
            serde_json::from_str(&std::fs::read_to_string(&m).unwrap()).unwrap();
        meta["config"]["surface"] =
            serde_json::json!({"heightmap": dir.join("heightmap.npy").to_string_lossy()});
        std::fs::write(&m, meta.to_string()).unwrap();

        let mut e = Explorer::open(&dir, 32, 16).unwrap();
        assert!(e.ground_possible());
        let t = Product::Temperature { sea_level: false };
        let sel = TimeSel::Month(3);
        let off = e.product(&t, sel).unwrap().data;
        let koff = e.product(&Product::Koppen, TimeSel::Year).unwrap().data;
        let poff = e.point(45.0, 10.0).unwrap();
        let soff = e.surface_rgba(sel).unwrap();
        let gamma = e.archive.lapse().unwrap().gamma[3][0];
        assert!(gamma > 0.0 && gamma < 0.0098, "{gamma}");
        e.set_ground(true);
        assert!(e.ground());
        let on = e.product(&t, sel).unwrap().data;
        let (land, sea) = (5 * 32 + 3, 12 * 32 + 3);
        let want_land = height::t_at(off[land] as f64, 500.0, 1500.0, gamma);
        let want_sea = height::t_at(off[sea] as f64, 500.0, 0.0, gamma);
        assert!(
            (on[land] as f64 - want_land).abs() < 1e-4,
            "{} {want_land}",
            on[land]
        );
        assert!(
            (on[sea] as f64 - want_sea).abs() < 1e-4,
            "{} {want_sea}",
            on[sea]
        );
        assert!(on[land] < off[land] && on[sea] > off[sea]);
        // the point view: every month by its own Γ; the class from the corrected climate
        let pon = e.point(45.0, 10.0).unwrap();
        assert_eq!(pon.ground, Some(1500.0));
        assert_eq!(poff.ground, None);
        let l = e.archive.lapse().unwrap().clone();
        for mo in 0..12 {
            let want = height::t_at(poff.t[mo], 500.0, 1500.0, l.gamma[mo][0]);
            assert!((pon.t[mo] - want).abs() < 1e-9, "month {mo}");
        }
        assert_eq!(
            pon.koppen,
            Some(koppen::classify_place(&pon.t, &pon.p, e.seasonless()))
        );
        let kon = e.product(&Product::Koppen, TimeSel::Year).unwrap().data;
        assert_ne!(kon, koff, "a kilometre colder changes the class somewhere");
        // a cell value stays the model's
        let (cv, ..) = e.cell_value(&t, sel, 45.0, 10.0).unwrap();
        assert!((cv - (283.0 - 273.15)).abs() < 1e-4);
        // off again: bit for bit what it was
        e.set_ground(false);
        assert_eq!(e.product(&t, sel).unwrap().data, off);
        assert_eq!(
            e.product(&Product::Koppen, TimeSel::Year).unwrap().data,
            koff
        );
        assert_eq!(e.surface_rgba(sel).unwrap(), soff);
        assert_eq!(e.point(45.0, 10.0).unwrap().t, poff.t);
        // sea level: t + Γ z_model with the selection's Γ
        let sl = e
            .cell_value(&Product::Temperature { sea_level: true }, sel, 45.0, 10.0)
            .unwrap()
            .0;
        assert!((sl - (cv + gamma * 500.0)).abs() < 1e-4, "{sl}");
        // without t850: no drawn ground, no sea-level reduction
        std::fs::remove_file(dir.join("climatology/monthly_t850.npy")).unwrap();
        let mut e = Explorer::open(&dir, 32, 16).unwrap();
        assert!(!e.ground_possible());
        e.set_ground(true);
        assert!(!e.ground());
        assert!(!e.available(&Product::Temperature { sea_level: true }, sel));
        assert_eq!(e.product(&t, sel).unwrap().data, off);
        // the fields are there but no cell has 850 hPa in the lower troposphere (a 0.6-bar
        // planet): no Γ, so neither the drawn ground nor sea level is offered (code review)
        npy::write(
            &dir.join("climatology/monthly_t850.npy"),
            &t850,
            &[12, 8, 16],
        )
        .unwrap();
        npy::write(
            &dir.join("climatology/monthly_ps.npy"),
            &vec![60000.0f32; 12 * n],
            &[12, 8, 16],
        )
        .unwrap();
        let mut e = Explorer::open(&dir, 32, 16).unwrap();
        assert!(e.archive.lapse().is_err());
        assert!(!e.ground_possible());
        e.set_ground(true);
        assert!(!e.ground());
        assert!(!e.available(&Product::Temperature { sea_level: true }, sel));
        let _ = std::fs::remove_dir_all(&dir);
    }

    /// The limits of the classes are amounts per Earth year (Peel et al. 2007): the same
    /// climate (temperatures and precipitation rates) gets the same class on a 6.1-day, a
    /// 365.25-day and a 700-day year (owner, 2026-12-17). The rates span desert to wet,
    /// so the test sees the year length if the amounts follow the planet's own year.
    #[test]
    fn classes_per_earth_year() {
        let n = 8 * 16;
        let rates = [3.0e-7, 1.0e-6, 3.0e-6, 1.0e-5, 1.0e-4];
        let mut by_year = Vec::new();
        for (k, days) in [6.1, 365.25, 700.0].into_iter().enumerate() {
            let dir = super::super::archive::tests::fake_run(&format!("peryear{k}"));
            let m = dir.join("meta.json");
            let mut meta: serde_json::Value =
                serde_json::from_str(&std::fs::read_to_string(&m).unwrap()).unwrap();
            meta["calendar"]["year"] = serde_json::json!(days * 86400.0);
            std::fs::write(&m, meta.to_string()).unwrap();
            let mut classes = Vec::new();
            for r in rates {
                let p: Vec<f32> = vec![r as f32; 12 * n];
                npy::write(
                    &dir.join("climatology/monthly_precip.npy"),
                    &p,
                    &[12, 8, 16],
                )
                .unwrap();
                let mut e = Explorer::open(&dir, 32, 16).unwrap();
                let k = e.product(&Product::Koppen, TimeSel::Year).unwrap();
                let pt = e.point(45.0, 10.0).unwrap();
                let (c, ..) = e
                    .cell_value(&Product::Koppen, TimeSel::Year, 45.0, 10.0)
                    .unwrap();
                let pk = pt.koppen.unwrap();
                assert_eq!(pk as f64, c);
                assert_eq!(k.data[0] as usize, pk);
                classes.push(koppen::CLASSES[pk]);
            }
            let _ = std::fs::remove_dir_all(&dir);
            by_year.push(classes);
        }
        assert_eq!(by_year[0], by_year[1], "6.1-day year");
        assert_eq!(by_year[2], by_year[1], "700-day year");
        // desert at the lowest rate, Cfb at the highest (as on Earth)
        assert_eq!(by_year[1][0], "BWk");
        assert_eq!(by_year[1][4], "Cfb");
    }

    /// The substellar point from the run's own sunshine: a cos-law day side centred at
    /// 135°E, 0° is found within a degree (T5 grid); zonally even sunshine gives none.
    #[test]
    fn substellar_point_from_rsdt() {
        let dir = super::super::archive::tests::fake_run("substellar");
        let a = RunArchive::open(&dir).unwrap();
        let g = a.grid.clone();
        let (lat0, lon0) = (0.0f64, 135f64.to_radians());
        let r: Vec<f32> = (0..g.nlat * g.nlon)
            .map(|k| {
                let (lat, lon) = (g.lat[k / g.nlon], g.lon[k % g.nlon]);
                let c = lat.sin() * lat0.sin() + lat.cos() * lat0.cos() * (lon - lon0).cos();
                (900.0 * c.max(0.0)) as f32
            })
            .collect();
        npy::write(&dir.join("climatology/mean_rsdt.npy"), &r, &[8, 16]).unwrap();
        let mut e = Explorer::open(&dir, 32, 16).unwrap();
        let (lat, lon) = e.substellar().unwrap();
        assert!(lat.abs() < 1.0 && (lon - 135.0).abs() < 1.0, "{lat} {lon}");
        let even: Vec<f32> = (0..g.nlat * g.nlon)
            .map(|k| (400.0 * g.lat[k / g.nlon].cos()) as f32)
            .collect();
        npy::write(&dir.join("climatology/mean_rsdt.npy"), &even, &[8, 16]).unwrap();
        let mut e = Explorer::open(&dir, 32, 16).unwrap();
        assert!(e.substellar().is_none());
        let _ = std::fs::remove_dir_all(&dir);
    }

    /// A planet without seasons (no obliquity, circular orbit) is classified from its
    /// annual values (SPEC.md §9.4.9), and says so.
    #[test]
    fn seasonless_planet_from_annual_values() {
        let dir = super::super::archive::tests::fake_run("seasonless");
        let m = dir.join("meta.json");
        let mut meta: serde_json::Value =
            serde_json::from_str(&std::fs::read_to_string(&m).unwrap()).unwrap();
        meta["config"]["orbit"]["obliquity"] = serde_json::json!(0.0);
        meta["config"]["orbit"]["eccentricity"] = serde_json::json!(0.0);
        std::fs::write(&m, meta.to_string()).unwrap();
        let n = 8 * 16;
        // dry summer: 2 mm in months 5–8, 150 mm otherwise (per twelfth of 365.25 days)
        let r = |mm: f64| (mm / (365.25 * 86400.0 / 12.0)) as f32;
        let p: Vec<f32> = (0..12)
            .flat_map(|mo| {
                std::iter::repeat_n(r(if (5..9).contains(&mo) { 2.0 } else { 150.0 }), n)
            })
            .collect();
        npy::write(
            &dir.join("climatology/monthly_precip.npy"),
            &p,
            &[12, 8, 16],
        )
        .unwrap();
        let mut e = Explorer::open(&dir, 32, 16).unwrap();
        assert!(e.seasonless());
        let pt = e.point(45.0, 10.0).unwrap();
        let tm: f64 = (0..12).map(|mo| 280.0 + mo as f64 - 273.15).sum::<f64>() / 12.0;
        let pm = (8.0 * 150.0 + 4.0 * 2.0) / 12.0;
        assert_eq!(pt.koppen, Some(koppen::classify(&[tm; 12], &[pm; 12])));
        let _ = std::fs::remove_dir_all(&dir);
    }
}
