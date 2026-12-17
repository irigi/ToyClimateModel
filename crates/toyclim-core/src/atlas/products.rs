//! The explorer's maps of a saved run on a regular display grid (SPEC.md P9, V0).
//!
//! Pointwise products (units, sea-level temperature, relative humidity) are computed on
//! the run's Gaussian grid and then interpolated to the display grid ([`super::regrid`]). Climate
//! classes are classified per display pixel from the interpolated monthly temperature and
//! precipitation, so class borders follow the interpolated climate instead of the model's
//! cells (a display choice, stated in the legend).

use super::archive::RunArchive;
use super::koppen;
use super::regrid::CubicRegridder;
use super::relief::Relief;
use super::surface;
use super::time::TimeSel;
use crate::grid::PointSampler;
use crate::physics::Condensable;
use std::path::Path;

/// Standard lapse rate used only to reduce temperature to sea level for display
/// \[K m⁻¹\] (the classic atlas convention; the model's own lapse rate comes with P8).
pub const DISPLAY_LAPSE: f64 = 0.0065;

/// One of the explorer's maps.
#[derive(Debug, Clone, PartialEq)]
pub enum Product {
    /// Precipitation: mm/yr (year), mm per month (season, month), mm/day (snapshot).
    Rainfall,
    /// Near-surface air temperature \[°C\], actual or reduced to sea level.
    Temperature { sea_level: bool },
    /// Near-surface relative humidity \[%\].
    Humidity,
    /// Total cloud cover \[%\].
    Clouds,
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
    /// Monthly precipitation \[mm per month\].
    pub p: Vec<f64>,
    pub koppen: usize,
    /// Model orography at the point \[m\].
    pub orography: f64,
}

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
        })
    }

    /// Seconds in one calendar month.
    fn month_seconds(&self) -> f64 {
        self.archive.orbit.year / self.archive.nmonths() as f64
    }

    /// Whether the product can be drawn for the selection.
    pub fn available(&self, p: &Product, sel: TimeSel) -> bool {
        let a = &self.archive;
        let snap = matches!(sel, TimeSel::Snapshot { .. });
        match p {
            Product::Rainfall => a.has("precip", sel),
            Product::Temperature { .. } => a.has("tas", sel),
            Product::Humidity => match sel {
                TimeSel::Snapshot { step, anomaly } => {
                    let s = TimeSel::Snapshot {
                        step,
                        anomaly: false,
                    };
                    !anomaly && (a.has("rh", s) || (a.has("huss", s) && a.has("tas", s)))
                }
                _ => a.has_monthly("huss") && a.has_monthly("tas"),
            },
            Product::Clouds => a.has("clt", sel),
            // covers, not anomalies: an anomaly of snow mass is not a cover fraction
            Product::SnowCover => !anomaly_sel(sel) && a.has("snw", sel),
            Product::SeaIce => !anomaly_sel(sel) && a.has("sic", sel),
            Product::Koppen | Product::PlainClass => {
                !snap && a.has_monthly("tas") && a.has_monthly("precip")
            }
            Product::Raw { var, .. } => a.has(var, sel),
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
        Ok(self.rh_from(&q, &t, psl.as_deref(), orog))
    }

    /// Relative humidity \[0–1\] from specific humidity, temperature and sea-level
    /// pressure (surface pressure from the hypsometric equation with the model orography).
    fn rh_from(&self, q: &[f32], t: &[f32], psl: Option<&[f32]>, orog: &[f32]) -> Vec<f32> {
        let planet = &self.archive.planet;
        let water = Condensable::water();
        (0..q.len())
            .map(|i| {
                let z = orog[i].max(0.0) as f64;
                let tk = t[i] as f64;
                let p0 = psl.map_or(planet.p0, |p| p[i] as f64);
                let tbar = tk + 0.5 * DISPLAY_LAPSE * z;
                let ps = p0 * (-planet.gravity * z / (planet.gas_constant * tbar)).exp();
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
        let nm = self.archive.nmonths();
        let t: Vec<Vec<f32>> = self.archive.monthly("tas")?.clone();
        let p: Vec<Vec<f32>> = self.archive.monthly("precip")?.clone();
        let td: Vec<Vec<f32>> = t.iter().map(|f| self.regrid_view(f)).collect();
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
                koppen::classify(&tt, &pp) as f32
            })
            .collect();
        self.koppen_cache = Some(codes.clone());
        Ok(codes)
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
                let c = koppen::classify(&t, &pr);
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
                    TimeSel::Year => (a.orbit.year, "mm/yr"),
                    TimeSel::Snapshot { .. } => (86400.0, "mm/day"),
                    _ => (a.orbit.year / a.nmonths() as f64, "mm/month"),
                };
                let g: Vec<f32> = g.iter().map(|x| (*x as f64 * k) as f32).collect();
                Ok((g, unit))
            }
            Product::Temperature { sea_level } => {
                let mut g = a.field("tas", sel, 0)?;
                let orog = a.orography();
                for (x, z) in g.iter_mut().zip(&orog) {
                    if !anomaly {
                        *x -= 273.15;
                    }
                    if *sea_level && !anomaly {
                        *x += (DISPLAY_LAPSE * z.max(0.0) as f64) as f32;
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
                        self.rh_from(&q, &t, psl.as_deref(), &orog)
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
                let g: Vec<f32> = a.field("clt", sel, 0)?.iter().map(|x| 100.0 * x).collect();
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
                let (t, p) = (self.regrid(&t), self.regrid(&p));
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
        let t: Vec<f64> = tm
            .iter()
            .map(|f| s.sample(&to_real(f), nlon) - 273.15)
            .collect();
        let p: Vec<f64> = pm
            .iter()
            .map(|f| (s.sample(&to_real(f), nlon) * ms).max(0.0))
            .collect();
        let orog = s.sample(&to_real(&self.archive.orography()), nlon);
        Ok(PointClimate {
            koppen: koppen::classify(&t, &p),
            t,
            p,
            orography: orog,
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
        assert_eq!(koppen::CLASSES[pt.koppen], "Cfb");
        let rgba = e.surface_rgba(TimeSel::Month(6)).unwrap();
        assert_eq!(rgba.len(), 32 * 16 * 4);
        let _ = std::fs::remove_dir_all(&dir);
    }
}
