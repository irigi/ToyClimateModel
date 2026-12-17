//! A saved run opened for viewing: `meta.json`, `climatology/{mean,monthly}_*.npy` and
//! `fields/<name>_<step>.npy` snapshots, all on the run's Gaussian grid.

use super::time::{seasons, TimeSel};
use super::weather::WeatherStream;
use crate::grid::GaussianGrid;
use crate::io::npy;
use crate::planet::Planet;
use crate::system::orbit::Orbit;
use serde_json::Value;
use std::collections::{BTreeMap, HashMap};
use std::path::{Path, PathBuf};

/// A run directory opened read-only.
pub struct RunArchive {
    pub dir: PathBuf,
    pub truncation: usize,
    pub grid: GaussianGrid,
    pub planet: Planet,
    pub orbit: Orbit,
    /// Calendar month names (length = months per year).
    pub months: Vec<String>,
    /// Model time step \[s\] (snapshot time = step · dt).
    pub dt: f64,
    /// Variables with a monthly climatology (`climatology/monthly_<v>.npy`).
    pub monthly_vars: Vec<String>,
    /// Variables with a whole-run mean (`climatology/mean_<v>.npy`).
    pub mean_vars: Vec<String>,
    /// Snapshot steps per variable (`fields/<v>_<step>.npy`).
    pub snapshots: BTreeMap<String, Vec<u64>>,
    /// Heightmap of the run's surface, resolved to an existing file (None: aquaplanet or
    /// not found).
    pub heightmap: Option<PathBuf>,
    /// The heightmap the run's configuration names (`config.surface.heightmap`), found or
    /// not (None: the run names none, an aquaplanet).
    pub heightmap_named: Option<String>,
    /// The weather stream (6-hourly samples), if the run wrote one. Its samples are also
    /// listed in `snapshots` (as steps), so "Now" steps through them.
    pub weather: Option<WeatherStream>,
    /// The wind-driven ocean's whole moving layer H \[m\] (`config.surface.wind_ocean.
    /// layer_depth`); None without a wind-driven ocean (P6b). Its saved `uo`, `vo` are then
    /// the mixed layer's velocity; without it, a slab ocean's Ekman current (P6a).
    pub ocean_layer_depth: Option<f64>,
    /// The ocean's mixed layer (or slab) depth H_s \[m\] (`config.surface.mixed_layer_depth`),
    /// where the configuration names it.
    pub mixed_layer_depth: Option<f64>,
    /// Effective radius of the liquid cloud droplets \[µm\] (`config.physics.clouds.r_liquid`,
    /// else the model's default).
    pub r_liquid: f64,
    /// Calendar months the run covers (see [`month_coverage`]); a mean over months is shown
    /// only if every one of them is covered (owner, 2026-12-17: "a period without all its
    /// data is never shown as that period").
    pub covered: Vec<bool>,
    /// Monthly climatologies already read, `[month][lat·lon]`.
    cache: HashMap<String, Vec<Vec<f32>>>,
}

/// Which calendar months of a run hold data: a month counts if its monthly climatology
/// (`climatology/monthly_tas.npy`, else the first other monthly file) has a finite value in
/// every cell (a month the run never reached is written as NaN). Without a monthly
/// climatology, the months of the weather stream's samples (`month_of_time` of each sample
/// time); with neither, None (unknown: whole-run means only).
pub fn month_coverage(
    dir: &Path,
    nmonths: usize,
    weather_times: Option<&[f64]>,
    month_of_time: impl Fn(f64) -> usize,
) -> Option<Vec<bool>> {
    let clim = dir.join("climatology");
    let mut files: Vec<PathBuf> = std::fs::read_dir(&clim)
        .map(|rd| {
            rd.flatten()
                .map(|e| e.path())
                .filter(|p| {
                    p.file_name()
                        .and_then(|n| n.to_str())
                        .is_some_and(|n| n.starts_with("monthly_") && n.ends_with(".npy"))
                })
                .collect()
        })
        .unwrap_or_default();
    files.sort();
    let tas = clim.join("monthly_tas.npy");
    if let Some(k) = files.iter().position(|p| *p == tas) {
        files.swap(0, k);
    }
    for f in files {
        let Ok((d, shape)) = read_f32(&f) else {
            continue;
        };
        if shape.first() != Some(&nmonths) || d.is_empty() || d.len() % nmonths != 0 {
            continue;
        }
        let per = d.len() / nmonths;
        return Some(
            d.chunks(per)
                .map(|m| m.iter().all(|x| x.is_finite()))
                .collect(),
        );
    }
    let times = weather_times.filter(|t| !t.is_empty())?;
    let mut out = vec![false; nmonths];
    for &t in times {
        out[month_of_time(t).min(nmonths - 1)] = true;
    }
    Some(out)
}

/// "Jan and Feb", "Jan–Jun and Sep": the covered months as runs of consecutive months.
pub fn month_list(covered: &[bool], names: &[String]) -> String {
    let mut runs: Vec<String> = Vec::new();
    let mut m = 0;
    while m < covered.len() {
        if !covered[m] {
            m += 1;
            continue;
        }
        let a = m;
        while m + 1 < covered.len() && covered[m + 1] {
            m += 1;
        }
        runs.push(match m - a {
            0 => names[a].clone(),
            1 => format!("{} and {}", names[a], names[m]),
            _ => format!("{}–{}", names[a], names[m]),
        });
        m += 1;
    }
    match runs.len() {
        0 => "no month".into(),
        1 => runs.remove(0),
        n => format!("{} and {}", runs[..n - 1].join(", "), runs[n - 1]),
    }
}

fn read_f32(path: &Path) -> Result<(Vec<f32>, Vec<usize>), String> {
    npy::read::<f32>(path)
        .or_else(|_| {
            npy::read::<f64>(path).map(|(d, s)| (d.iter().map(|&x| x as f32).collect(), s))
        })
        .map_err(|e| format!("{}: {e}", path.display()))
}

fn num(v: &Value, key: &str) -> Option<f64> {
    v.get(key).and_then(Value::as_f64)
}

/// The run's orbit from `meta.json` (`config.orbit`, angles in degrees), else Earth-like.
fn orbit_from_meta(meta: &Value, rotation_rate: f64) -> Orbit {
    let mut o = Orbit::earth_like(rotation_rate);
    let Some(c) = meta.pointer("/config/orbit").filter(|v| v.is_object()) else {
        return o;
    };
    let deg = |k: &str, d: f64| num(c, k).map_or(d, f64::to_radians);
    o.year = num(c, "year")
        .or_else(|| meta.pointer("/calendar/year").and_then(Value::as_f64))
        .unwrap_or(o.year);
    o.eccentricity = num(c, "eccentricity").unwrap_or(o.eccentricity);
    o.obliquity = deg("obliquity", o.obliquity);
    o.perihelion_longitude = deg("perihelion_longitude", o.perihelion_longitude);
    o.start_solar_longitude = deg("start_solar_longitude", o.start_solar_longitude);
    o.instellation = num(c, "instellation").unwrap_or(o.instellation);
    o.tidally_locked = c
        .get("tidally_locked")
        .and_then(Value::as_bool)
        .unwrap_or(false);
    o.substellar_lon = deg("substellar_lon", o.substellar_lon);
    o.diurnal = c.get("diurnal").and_then(Value::as_bool).unwrap_or(true);
    o.p2_insolation = num(c, "p2_insolation");
    o
}

/// A relative input path of a case is relative to the repository root, where the
/// headless runner starts: look for it from the run directory and its ancestors.
fn resolve_input(dir: &Path, rel: &str) -> Option<PathBuf> {
    let p = Path::new(rel);
    if p.is_absolute() {
        return p.exists().then(|| p.to_path_buf());
    }
    let abs = std::path::absolute(dir).ok()?;
    abs.ancestors().map(|d| d.join(p)).find(|q| q.exists())
}

impl RunArchive {
    /// Open a run directory. Fails if `meta.json` is missing or has no Gaussian grid.
    pub fn open(dir: &Path) -> Result<Self, String> {
        let meta_path = dir.join("meta.json");
        let meta: Value = serde_json::from_str(
            &std::fs::read_to_string(&meta_path)
                .map_err(|e| format!("{}: {e}", meta_path.display()))?,
        )
        .map_err(|e| format!("{}: {e}", meta_path.display()))?;
        let nlat = meta.pointer("/grid/nlat").and_then(Value::as_u64);
        let nlon = meta.pointer("/grid/nlon").and_then(Value::as_u64);
        let (Some(nlat), Some(nlon)) = (nlat, nlon) else {
            return Err(format!("{}: no grid (not a 3-D run?)", meta_path.display()));
        };
        let grid = GaussianGrid::new(nlat as usize, nlon as usize);
        let planet: Planet = meta
            .get("planet")
            .cloned()
            .map(serde_json::from_value)
            .transpose()
            .map_err(|e| format!("meta.json planet: {e}"))?
            .unwrap_or_else(Planet::earth);
        let orbit = orbit_from_meta(&meta, planet.rotation_rate);
        let months: Vec<String> = meta
            .pointer("/calendar/months")
            .and_then(Value::as_array)
            .map(|a| {
                a.iter()
                    .filter_map(|m| m.as_str().map(String::from))
                    .collect()
            })
            .filter(|v: &Vec<String>| !v.is_empty())
            .unwrap_or_else(|| (1..=12).map(|m| format!("M{m}")).collect::<Vec<String>>());
        let dt = meta
            .pointer("/config/dt")
            .and_then(Value::as_f64)
            .unwrap_or(0.0);
        let heightmap_named = meta
            .pointer("/config/surface/heightmap")
            .and_then(Value::as_str)
            .map(String::from);
        let heightmap = heightmap_named
            .as_deref()
            .and_then(|h| resolve_input(dir, h));

        let mut monthly_vars = Vec::new();
        let mut mean_vars = Vec::new();
        if let Ok(rd) = std::fs::read_dir(dir.join("climatology")) {
            for e in rd.flatten() {
                let name = e.file_name().to_string_lossy().into_owned();
                let Some(stem) = name.strip_suffix(".npy") else {
                    continue;
                };
                if let Some(v) = stem.strip_prefix("monthly_") {
                    monthly_vars.push(v.to_string());
                } else if let Some(v) = stem.strip_prefix("mean_") {
                    mean_vars.push(v.to_string());
                }
            }
        }
        monthly_vars.sort();
        mean_vars.sort();
        let mut snapshots: BTreeMap<String, Vec<u64>> = BTreeMap::new();
        if let Ok(rd) = std::fs::read_dir(dir.join("fields")) {
            for e in rd.flatten() {
                let name = e.file_name().to_string_lossy().into_owned();
                let Some(stem) = name.strip_suffix(".npy") else {
                    continue;
                };
                let Some((v, step)) = stem.rsplit_once('_') else {
                    continue;
                };
                if let Ok(s) = step.parse::<u64>() {
                    snapshots.entry(v.to_string()).or_default().push(s);
                }
            }
        }
        let weather = WeatherStream::open(dir, grid.len()).transpose()?;
        if let (Some(w), true) = (&weather, dt > 0.0) {
            for (v, _, _) in &w.fields {
                let s = snapshots.entry(v.clone()).or_default();
                s.extend(w.times.iter().map(|t| (t / dt).round() as u64));
            }
        }
        for steps in snapshots.values_mut() {
            steps.sort_unstable();
            steps.dedup();
        }
        // Spin-up is not shown (owner, 2026-12-07: "I want to see the finished result, not
        // the process of equilibration"): "Now" starts where the climatology starts. A
        // variable saved only during spin-up (e.g. a one-off orography) keeps its steps.
        let spinup_end = meta
            .pointer("/config/climatology/start")
            .and_then(Value::as_f64)
            .filter(|&t| t > 0.0 && dt > 0.0);
        if let Some(t0) = spinup_end {
            let s0 = (t0 / dt).round() as u64;
            for steps in snapshots.values_mut() {
                if steps.iter().any(|&s| s >= s0) {
                    steps.retain(|&s| s >= s0);
                }
            }
        }
        let ocean_layer_depth = meta
            .pointer("/config/surface/wind_ocean/layer_depth")
            .and_then(Value::as_f64);
        let mixed_layer_depth = meta
            .pointer("/config/surface/mixed_layer_depth")
            .and_then(Value::as_f64);
        let nm = months.len();
        let year = orbit.year;
        let covered = month_coverage(dir, nm, weather.as_ref().map(|w| w.times.as_slice()), |t| {
            (((t / year).rem_euclid(1.0) * nm as f64) as usize).min(nm - 1)
        })
        .unwrap_or_else(|| vec![true; nm]);
        let r_liquid = meta
            .pointer("/config/physics/clouds/r_liquid")
            .and_then(Value::as_f64)
            .unwrap_or(crate::physics::clouds::R_LIQUID_DEFAULT);
        Ok(RunArchive {
            dir: dir.to_path_buf(),
            r_liquid,
            ocean_layer_depth,
            mixed_layer_depth,
            truncation: meta.get("truncation").and_then(Value::as_u64).unwrap_or(0) as usize,
            grid,
            planet,
            orbit,
            months,
            dt,
            monthly_vars,
            mean_vars,
            snapshots,
            heightmap,
            heightmap_named,
            weather,
            covered,
            cache: HashMap::new(),
        })
    }

    pub fn nmonths(&self) -> usize {
        self.months.len()
    }

    /// Calendar months of the four seasons.
    pub fn seasons(&self) -> [Vec<usize>; 4] {
        seasons(&self.orbit, self.nmonths())
    }

    pub fn has_monthly(&self, v: &str) -> bool {
        self.monthly_vars.iter().any(|x| x == v)
    }

    /// Whether the run covers every calendar month (see [`month_coverage`]).
    pub fn covers_year(&self) -> bool {
        self.covered.iter().all(|&c| c)
    }

    /// Whether every month of `months` is covered.
    pub fn covers(&self, months: &[usize]) -> bool {
        months
            .iter()
            .all(|&m| self.covered.get(m).copied().unwrap_or(false))
    }

    /// Whether `v` has a monthly climatology for every calendar month (what the climate
    /// classes, the vegetation colours and the climate chart's class need).
    pub fn has_climate(&self, v: &str) -> bool {
        self.has_monthly(v) && self.covers_year()
    }

    /// "" if the run covers every month, else e.g. "this run covers Jan and Feb only".
    pub fn coverage_note(&self) -> String {
        if self.covers_year() {
            String::new()
        } else {
            format!(
                "this run covers {} only",
                month_list(&self.covered, &self.months)
            )
        }
    }

    /// Whether `v` can be shown at `sel`: a mean over months only if the run covers every
    /// one of them (the year and the whole-run mean need every month).
    pub fn has(&self, v: &str, sel: TimeSel) -> bool {
        match sel {
            TimeSel::Year => {
                self.covers_year() && (self.has_monthly(v) || self.mean_vars.iter().any(|x| x == v))
            }
            TimeSel::Season(k) => self.has_monthly(v) && self.covers(&self.seasons()[k.min(3)]),
            TimeSel::Month(m) => self.has_monthly(v) && self.covers(&[m]),
            TimeSel::Snapshot { step, anomaly } => {
                self.snapshots.get(v).is_some_and(|s| s.contains(&step))
                    && (!anomaly
                        || (self.has_monthly(v) && self.covers(&[self.month_of_step(step)])))
            }
        }
    }

    /// Snapshot steps common to the given variables (the explorer's "Now" timeline).
    pub fn snapshot_steps(&self, vars: &[&str]) -> Vec<u64> {
        let mut it = vars.iter().filter_map(|v| self.snapshots.get(*v));
        let Some(first) = it.next() else {
            return Vec::new();
        };
        let mut out = first.clone();
        for s in it {
            out.retain(|x| s.binary_search(x).is_ok());
        }
        out
    }

    /// The monthly climatology of `v`, `[month][lat·lon]`.
    pub fn monthly(&mut self, v: &str) -> Result<&Vec<Vec<f32>>, String> {
        if !self.cache.contains_key(v) {
            let path = self
                .dir
                .join("climatology")
                .join(format!("monthly_{v}.npy"));
            let (d, shape) = read_f32(&path)?;
            let n = self.grid.len();
            if shape.len() != 3 || shape[1] * shape[2] != n || shape[0] != self.nmonths() {
                return Err(format!("{}: unexpected shape {shape:?}", path.display()));
            }
            let months = d.chunks(n).map(<[f32]>::to_vec).collect();
            self.cache.insert(v.to_string(), months);
        }
        Ok(&self.cache[v])
    }

    /// Mean of `v` over the selected period, `[lat·lon]` on the Gaussian grid. 3-D
    /// snapshot fields return the level `level` (0 = top; clamped to the last level).
    pub fn field(&mut self, v: &str, sel: TimeSel, level: usize) -> Result<Vec<f32>, String> {
        let n = self.grid.len();
        let mean_of = |months: &[Vec<f32>], idx: &[usize]| {
            let mut out = vec![0.0f32; n];
            for &m in idx {
                for (o, x) in out.iter_mut().zip(&months[m]) {
                    *o += x;
                }
            }
            let k = idx.len().max(1) as f32;
            out.iter_mut().for_each(|o| *o /= k);
            out
        };
        match sel {
            TimeSel::Year => {
                if self.mean_vars.iter().any(|x| x == v) {
                    let p = self.dir.join("climatology").join(format!("mean_{v}.npy"));
                    let (d, _) = read_f32(&p)?;
                    if d.len() == n {
                        return Ok(d);
                    }
                }
                let all: Vec<usize> = (0..self.nmonths()).collect();
                Ok(mean_of(self.monthly(v)?, &all))
            }
            TimeSel::Season(k) => {
                let idx = self.seasons()[k.min(3)].clone();
                Ok(mean_of(self.monthly(v)?, &idx))
            }
            TimeSel::Month(m) => {
                let m = m.min(self.nmonths() - 1);
                Ok(self.monthly(v)?[m].clone())
            }
            TimeSel::Snapshot { step, anomaly } => {
                let p = self.dir.join("fields").join(format!("{v}_{step:06}.npy"));
                let (d, shape) = match self.weather_sample(v, step) {
                    Some(i) if !p.exists() => {
                        let w = self.weather.as_mut().expect("weather_sample checked it");
                        (w.field(v, i)?, vec![n])
                    }
                    _ => read_f32(&p)?,
                };
                let nlev = d.len() / n;
                if nlev == 0 || d.len() % n != 0 {
                    return Err(format!("{}: unexpected shape {shape:?}", p.display()));
                }
                let l = level.min(nlev - 1);
                let mut f = d[l * n..(l + 1) * n].to_vec();
                if anomaly {
                    let m = self.month_of_step(step);
                    let clim = &self.monthly(v)?[m];
                    for (x, c) in f.iter_mut().zip(clim) {
                        *x -= c;
                    }
                }
                Ok(f)
            }
        }
    }

    /// The weather-stream sample of `v` at `step`, if the stream has it.
    pub fn weather_sample(&self, v: &str, step: u64) -> Option<usize> {
        let w = self.weather.as_ref()?;
        if !w.has(v) {
            return None;
        }
        w.sample_at(step as f64 * self.dt)
    }

    /// Number of levels of a snapshot variable (1 for 2-D fields, 0 if absent).
    pub fn snapshot_levels(&self, v: &str) -> usize {
        let Some(step) = self.snapshots.get(v).and_then(|s| s.first()) else {
            return 0;
        };
        if self.weather_sample(v, *step).is_some() {
            return 1;
        }
        let p = self.dir.join("fields").join(format!("{v}_{step:06}.npy"));
        read_f32(&p).map_or(0, |(d, _)| d.len() / self.grid.len())
    }

    /// Calendar month of a snapshot.
    pub fn month_of_step(&self, step: u64) -> usize {
        let f = (step as f64 * self.dt / self.orbit.year).rem_euclid(1.0);
        ((f * self.nmonths() as f64) as usize).min(self.nmonths() - 1)
    }

    /// Model orography \[m\] on the Gaussian grid: the run's `orog` snapshot (the
    /// spectrally filtered surface height the model used), else zero.
    pub fn orography(&self) -> Vec<f32> {
        let n = self.grid.len();
        self.snapshots
            .get("orog")
            .and_then(|s| s.first())
            .and_then(|step| {
                read_f32(&self.dir.join("fields").join(format!("orog_{step:06}.npy"))).ok()
            })
            .map(|(d, _)| d)
            .filter(|d| d.len() == n)
            .unwrap_or_else(|| vec![0.0; n])
    }
}

#[cfg(test)]
pub(crate) mod tests {
    use super::*;

    /// A small synthetic run directory in the system temp folder.
    pub(crate) fn fake_run(name: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("toyclim_atlas_{name}_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(dir.join("climatology")).unwrap();
        std::fs::create_dir_all(dir.join("fields")).unwrap();
        let meta = serde_json::json!({
            "truncation": 5,
            "grid": {"nlat": 8, "nlon": 16},
            "planet": {"name": "earth", "radius": 6.37122e6, "rotation_rate": 7.292e-5,
                       "gravity": 9.80616, "gas_constant": 287.04, "cp": 1004.64,
                       "p0": 1.0e5},
            "calendar": {"year": 31557600.0, "months":
                ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]},
            "config": {"dt": 1800.0, "orbit": {"start_solar_longitude": 280.0}},
        });
        std::fs::write(dir.join("meta.json"), meta.to_string()).unwrap();
        let n = 8 * 16;
        // monthly tas: 280 + month, uniform in space
        let tas: Vec<f32> = (0..12)
            .flat_map(|m| std::iter::repeat_n(280.0 + m as f32, n))
            .collect();
        npy::write(&dir.join("climatology/monthly_tas.npy"), &tas, &[12, 8, 16]).unwrap();
        let snap: Vec<f32> = vec![290.0; n];
        // step 1000 at dt 1800 s = day 20.8 → January
        npy::write(&dir.join("fields/tas_001000.npy"), &snap, &[8, 16]).unwrap();
        npy::write(&dir.join("fields/tas_002000.npy"), &snap, &[8, 16]).unwrap();
        npy::write(&dir.join("fields/precip_002000.npy"), &snap, &[8, 16]).unwrap();
        dir
    }

    #[test]
    fn spinup_snapshots_hidden() {
        let dir = fake_run("spinup");
        let m = dir.join("meta.json");
        let mut meta: Value = serde_json::from_str(&std::fs::read_to_string(&m).unwrap()).unwrap();
        // climatology from step 1500 (dt 1800 s): tas 1000 is spin-up, tas and precip 2000 not
        meta["config"]["climatology"] = serde_json::json!({"start": 1500.0 * 1800.0});
        std::fs::write(&m, meta.to_string()).unwrap();
        // a field saved only during spin-up keeps its step
        let n = 8 * 16;
        npy::write(
            &dir.join("fields/orog_000000.npy"),
            &vec![0.0f32; n],
            &[8, 16],
        )
        .unwrap();
        let a = RunArchive::open(&dir).unwrap();
        assert_eq!(a.snapshot_steps(&["tas"]), vec![2000]);
        assert_eq!(a.snapshot_steps(&["precip"]), vec![2000]);
        assert_eq!(a.snapshot_steps(&["orog"]), vec![0]);
    }

    #[test]
    fn open_and_select() {
        let dir = fake_run("open");
        let mut a = RunArchive::open(&dir).unwrap();
        assert_eq!(a.grid.len(), 128);
        assert_eq!(a.monthly_vars, vec!["tas"]);
        assert_eq!(a.snapshot_steps(&["tas"]), vec![1000, 2000]);
        assert_eq!(a.snapshot_steps(&["tas", "precip"]), vec![2000]);
        assert_eq!(a.field("tas", TimeSel::Month(3), 0).unwrap()[0], 283.0);
        // year = mean of the 12 months when there is no mean_ file
        assert!((a.field("tas", TimeSel::Year, 0).unwrap()[7] - 285.5).abs() < 1e-5);
        // Dec–Feb = (291 + 280 + 281) / 3
        let djf = a.field("tas", TimeSel::Season(0), 0).unwrap()[0];
        assert!((djf - 284.0).abs() < 1e-5, "{djf}");
        let anom = a
            .field(
                "tas",
                TimeSel::Snapshot {
                    step: 1000,
                    anomaly: true,
                },
                0,
            )
            .unwrap();
        assert_eq!(a.month_of_step(1000), 0);
        assert_eq!(anom[0], 10.0);
        assert!(a.has(
            "tas",
            TimeSel::Snapshot {
                step: 2000,
                anomaly: true
            }
        ));
        assert!(!a.has(
            "precip",
            TimeSel::Snapshot {
                step: 2000,
                anomaly: true
            }
        ));
        assert!(!a.has("precip", TimeSel::Year));
        let _ = std::fs::remove_dir_all(&dir);
    }
}
