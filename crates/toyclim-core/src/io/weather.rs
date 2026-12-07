//! Files of the weather stream (`crate::weather`):
//!
//! - `weather/weather.json`: fields, their `offset` and `scale` (`value = stored / scale +
//!   offset`), the sampling interval and the grid;
//! - `weather/<field>/<first step, 8 digits>.npy`: `<f2` `[time][lat][lon]`, one file per
//!   chunk of samples;
//! - `weather/time/<first step>.npy`: `<f8` sample times \[s\] of that chunk.
//!
//! A chunk file is rewritten while it fills (at every output step), so an interrupted run
//! keeps its samples up to the last output. Readers list `weather/time/` and concatenate.

use super::npy::{self, F16};
use crate::weather::WeatherRecorder;
use serde_json::json;
use std::path::Path;

fn other<E: std::fmt::Display>(e: E) -> std::io::Error {
    std::io::Error::other(e.to_string())
}

/// Write `weather.json` (once per run; safe to repeat).
pub fn write_meta(rec: &WeatherRecorder, dir: &Path, dt: f64) -> std::io::Result<()> {
    std::fs::create_dir_all(dir.join("time"))?;
    let fields: Vec<_> = rec
        .fields
        .iter()
        .zip(&rec.transforms)
        .map(|(n, (o, s))| json!({"name": n, "offset": o, "scale": s}))
        .collect();
    let meta = json!({
        "fields": fields,
        "every_s": rec.every as f64 * dt,
        "nlat": rec.nlat,
        "nlon": rec.nlon,
        "dtype": "<f2",
        "value": "stored / scale + offset",
    });
    std::fs::write(
        dir.join("weather.json"),
        serde_json::to_string_pretty(&meta)?,
    )
}

/// Write the buffered chunk (no-op when empty).
pub fn write_chunk(rec: &WeatherRecorder, dir: &Path) -> std::io::Result<()> {
    let Some(&first) = rec.steps.first() else {
        return Ok(());
    };
    let name = format!("{first:08}.npy");
    let nt = rec.times.len();
    let shape = [nt, rec.nlat, rec.nlon];
    for (f, data) in rec.fields.iter().zip(&rec.data) {
        let d = dir.join(f);
        std::fs::create_dir_all(&d)?;
        let v: Vec<F16> = data.iter().map(|&h| F16(h)).collect();
        npy::write(&d.join(&name), &v, &shape).map_err(other)?;
    }
    std::fs::create_dir_all(dir.join("time"))?;
    npy::write(&dir.join("time").join(&name), &rec.times, &[nt]).map_err(other)
}

/// Continuing from a restart into the same directory: drop samples after `t_resume`
/// (from a run that went further), so a resumed run does not duplicate them.
pub fn truncate_after(rec: &WeatherRecorder, dir: &Path, t_resume: f64) -> std::io::Result<()> {
    let tdir = dir.join("time");
    if !tdir.exists() {
        return Ok(());
    }
    for e in std::fs::read_dir(&tdir)? {
        let path = e?.path();
        let Some(file) = path.file_name().map(|s| s.to_owned()) else {
            continue;
        };
        let (times, _) = npy::read::<f64>(&path).map_err(other)?;
        let keep = times.iter().take_while(|&&t| t <= t_resume + 1e-6).count();
        if keep == times.len() {
            continue;
        }
        for f in &rec.fields {
            let p = dir.join(f).join(&file);
            if !p.exists() {
                continue;
            }
            if keep == 0 {
                std::fs::remove_file(&p)?;
            } else {
                let (d, shape) = npy::read::<F16>(&p).map_err(other)?;
                let n = shape[1] * shape[2];
                npy::write(&p, &d[..keep * n], &[keep, shape[1], shape[2]]).map_err(other)?;
            }
        }
        if keep == 0 {
            std::fs::remove_file(&path)?;
        } else {
            npy::write(&path, &times[..keep], &[keep]).map_err(other)?;
        }
    }
    Ok(())
}
