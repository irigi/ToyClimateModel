//! Write/read climatology accumulators: `climatology/zonal_<name>.npy` (time means,
//! float64 `[lev][lat]`), `zonal_ps.npy` (`[lat]`), `mean_<field>.npy` (float32 maps),
//! `sums_eflux_*.npy` + `eflux.json` (energy fluxes, if on: sums only, divide by `count`),
//! `sums.json` (count, start) and `sums_*.npy` (raw f64 sums, for continuing after a restart).

use crate::climatology::energy_flux::{MEANS, PRODUCTS};
use crate::climatology::{Climatology, ZONAL};
use crate::model::Model;
use serde_json::json;
use std::path::Path;

/// One block of [`crate::climatology::step_stats`]: `block_<last step>.npy`
/// (`[field][lat][lon]`, float32) and `.json` with the names, the last step and the steps in it.
pub fn write_step_block(
    s: &crate::climatology::step_stats::StepStats,
    b: &crate::climatology::step_stats::Block,
    dir: &Path,
    grid: &crate::grid::GaussianGrid,
) -> std::io::Result<()> {
    std::fs::create_dir_all(dir)?;
    let names = s.names();
    let shape = [names.len(), grid.nlat, grid.nlon];
    let stem = format!("block_{:08}", b.last_step);
    super::npy::write(&dir.join(format!("{stem}.npy")), &b.data, &shape)
        .map_err(std::io::Error::other)?;
    let about = json!({"names": names, "last_step": b.last_step, "steps": b.steps});
    std::fs::write(dir.join(format!("{stem}.json")), about.to_string())
}

pub fn write(c: &Climatology, dir: &Path, nlon: usize) -> std::io::Result<()> {
    std::fs::create_dir_all(dir)?;
    let n = c.count.max(1) as f64;
    let shape = [c.nlev, c.nlat];
    for (name, sums) in ZONAL.iter().zip(&c.zonal) {
        let mean: Vec<f64> = sums.iter().map(|s| s / n).collect();
        super::npy::write(&dir.join(format!("zonal_{name}.npy")), &mean, &shape)
            .map_err(std::io::Error::other)?;
        super::npy::write(&dir.join(format!("sums_zonal_{name}.npy")), sums, &shape)
            .map_err(std::io::Error::other)?;
    }
    let psm: Vec<f64> = c.ps.iter().map(|s| s / n).collect();
    super::npy::write(&dir.join("zonal_ps.npy"), &psm, &[c.nlat]).map_err(std::io::Error::other)?;
    super::npy::write(&dir.join("sums_zonal_ps.npy"), &c.ps, &[c.nlat])
        .map_err(std::io::Error::other)?;
    for (name, nlev, sums) in &c.maps {
        let mean: Vec<f32> = sums.iter().map(|s| (s / n) as f32).collect();
        let shape: Vec<usize> = if *nlev == 1 {
            vec![c.nlat, nlon]
        } else {
            vec![*nlev, c.nlat, nlon]
        };
        super::npy::write(&dir.join(format!("mean_{name}.npy")), &mean, &shape)
            .map_err(std::io::Error::other)?;
        super::npy::write(
            &dir.join(format!("sums_mean_{name}.npy")),
            sums,
            &[sums.len()],
        )
        .map_err(std::io::Error::other)?;
    }
    if let Some(cal) = &c.calendar {
        let nm = cal.months.len();
        for (fi, (name, nlev, _)) in c.maps.iter().enumerate() {
            let per = c.monthly[fi][0].len();
            let mut mean = Vec::with_capacity(nm * per);
            for m in 0..nm {
                // months without samples are NaN, so incomplete years are visible
                let n = c.monthly_count[m] as f64;
                mean.extend(c.monthly[fi][m].iter().map(|s| {
                    if n > 0.0 {
                        (s / n) as f32
                    } else {
                        f32::NAN
                    }
                }));
            }
            let shape: Vec<usize> = if *nlev == 1 {
                vec![nm, c.nlat, nlon]
            } else {
                vec![nm, *nlev, c.nlat, nlon]
            };
            super::npy::write(&dir.join(format!("monthly_{name}.npy")), &mean, &shape)
                .map_err(std::io::Error::other)?;
            let flat: Vec<f64> = c.monthly[fi].iter().flatten().copied().collect();
            super::npy::write(
                &dir.join(format!("sums_monthly_{name}.npy")),
                &flat,
                &[flat.len()],
            )
            .map_err(std::io::Error::other)?;
        }
    }
    if let Some(e) = &c.energy_flux {
        for (set, x) in [("sigma", &e.sigma), ("p", &e.pressure)] {
            let n = x.nsurf;
            super::npy::write(
                &dir.join(format!("sums_eflux_{set}_zonal.npy")),
                &x.zonal,
                &[PRODUCTS.len(), n, c.nlat],
            )
            .map_err(std::io::Error::other)?;
            super::npy::write(
                &dir.join(format!("sums_eflux_{set}_map.npy")),
                &x.maps,
                &[MEANS.len(), n, c.nlat, nlon],
            )
            .map_err(std::io::Error::other)?;
        }
        let j = json!({"description": "sums over `count` samples, see climatology/energy_flux.rs",
                       "count": c.count, "products": PRODUCTS, "means": MEANS,
                       "sigma": e.levels, "pressures_pa": e.pressures});
        std::fs::write(dir.join("eflux.json"), serde_json::to_string_pretty(&j)?)?;
    }
    let meta = json!({"count": c.count, "start_s": c.start, "every_steps": c.every_steps,
                      "monthly_count": c.monthly_count,
                      "months": c.calendar.as_ref().map(|cal| cal.months.clone()),
                      "zonal": ZONAL, "maps": c.maps.iter().map(|m| &m.0).collect::<Vec<_>>()});
    std::fs::write(dir.join("sums.json"), serde_json::to_string_pretty(&meta)?)
}

/// Write the heating budget (`primitive::heat_budget`): `heat_<name>.npy` and
/// `heat_budget.json`.
pub fn write_heat_budget(b: &crate::model::NamedArrays, dir: &Path) -> std::io::Result<()> {
    for (name, shape, data) in &b.arrays {
        super::npy::write(&dir.join(format!("heat_{name}.npy")), data, shape)
            .map_err(std::io::Error::other)?;
    }
    std::fs::write(
        dir.join("heat_budget.json"),
        serde_json::to_string_pretty(&b.description)?,
    )
}

/// Write the vapour budget (`primitive::vapour_budget`): `vapour_<name>.npy` and
/// `vapour_budget.json`.
pub fn write_vapour_budget(b: &crate::model::NamedArrays, dir: &Path) -> std::io::Result<()> {
    for (name, shape, data) in &b.arrays {
        super::npy::write(&dir.join(format!("vapour_{name}.npy")), data, shape)
            .map_err(std::io::Error::other)?;
    }
    std::fs::write(
        dir.join("vapour_budget.json"),
        serde_json::to_string_pretty(&b.description)?,
    )
}

/// The heating and vapour budgets per calendar month (`[climatology] monthly = true`): one folder
/// `climatology/budget_<step>` per month, named by the first step it can hold, with both budgets
/// and `month.json` (`month` 0-based, `name`). A run that ends within a month writes what it has,
/// and a continuation from its restart opens a new folder, so the folders of a run add up:
/// Σ mean · `seconds` over the folders of a month.
pub struct BudgetMonths {
    calendar: crate::system::calendar::Calendar,
    /// Climatology start \[s\].
    start: f64,
    heat: bool,
    vapour: bool,
    month: usize,
    first_step: u64,
}

impl BudgetMonths {
    /// The budgets that are on, from the model's present time or `start` if later. Folders in
    /// `dir` that begin at or after the present step belong to an earlier run into the same
    /// place and are removed, so that nothing is counted twice; one that holds the present step
    /// in its middle is refused.
    pub fn new(
        model: &mut dyn Model,
        calendar: crate::system::calendar::Calendar,
        start: f64,
        (heat, vapour): (bool, bool),
        dir: &Path,
    ) -> Result<Self, String> {
        remove_later_budgets(dir, model.step_count())?;
        let mut b = BudgetMonths {
            calendar,
            start,
            heat,
            vapour,
            month: 0,
            first_step: 0,
        };
        b.open(model)?;
        Ok(b)
    }

    fn open(&mut self, model: &mut dyn Model) -> Result<(), String> {
        let t = model.time();
        (self.month, self.first_step) = (self.calendar.month(t), model.step_count());
        let start = self.start.max(t);
        if self.heat {
            model.enable_heat_budget(start)?;
        }
        if self.vapour {
            model.enable_vapour_budget(start)?;
        }
        Ok(())
    }

    /// After a step: write and start again when the month has ended (`last`: write in any case).
    pub fn after_step(
        &mut self,
        model: &mut dyn Model,
        dir: &Path,
        last: bool,
    ) -> std::io::Result<()> {
        if !last && self.calendar.month(model.time()) == self.month {
            return Ok(());
        }
        let (heat, vapour) = (model.heat_budget(), model.vapour_budget());
        if heat.is_some() || vapour.is_some() {
            let dir = dir.join(format!("budget_{:08}", self.first_step));
            std::fs::create_dir_all(&dir)?;
            if let Some(b) = &heat {
                write_heat_budget(b, &dir)?;
            }
            if let Some(b) = &vapour {
                write_vapour_budget(b, &dir)?;
            }
            let j = json!({"month": self.month, "name": self.calendar.months[self.month],
                           "first_step": self.first_step, "end_step": model.step_count()});
            std::fs::write(dir.join("month.json"), serde_json::to_string_pretty(&j)?)?;
        }
        self.open(model).map_err(std::io::Error::other)
    }
}

fn remove_later_budgets(dir: &Path, step: u64) -> Result<(), String> {
    let Ok(entries) = std::fs::read_dir(dir) else {
        return Ok(());
    };
    for path in entries.filter_map(|e| Some(e.ok()?.path())) {
        let first = path.file_name().and_then(|n| n.to_str());
        let Some(first) = first.and_then(|n| n.strip_prefix("budget_")?.parse::<u64>().ok()) else {
            continue;
        };
        if first >= step {
            std::fs::remove_dir_all(&path).map_err(|e| e.to_string())?;
            continue;
        }
        let end = std::fs::read_to_string(path.join("month.json"))
            .ok()
            .and_then(|s| serde_json::from_str::<serde_json::Value>(&s).ok()?["end_step"].as_u64());
        if end.is_none_or(|e| e > step) {
            return Err(format!(
                "{} holds steps after the present step {step} (or is incomplete): use a new --out",
                path.display()
            ));
        }
    }
    Ok(())
}

/// Load sums written by [`write`] into an accumulator with the same layout (restart).
pub fn read_into(c: &mut Climatology, dir: &Path) -> std::io::Result<()> {
    let p = dir.join("sums.json");
    if !p.exists() {
        return Ok(());
    }
    let meta: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(p)?).map_err(std::io::Error::other)?;
    c.count = meta["count"].as_u64().unwrap_or(0);
    for (name, sums) in ZONAL.iter().zip(c.zonal.iter_mut()) {
        let (d, _) = super::npy::read::<f64>(&dir.join(format!("sums_zonal_{name}.npy")))
            .map_err(std::io::Error::other)?;
        if d.len() != sums.len() {
            return Err(std::io::Error::other("climatology shape mismatch"));
        }
        *sums = d;
    }
    if let Some(e) = c.energy_flux.as_mut() {
        for (set, x) in [("sigma", &mut e.sigma), ("p", &mut e.pressure)] {
            for (kind, sums) in [("zonal", &mut x.zonal), ("map", &mut x.maps)] {
                let (d, _) =
                    super::npy::read::<f64>(&dir.join(format!("sums_eflux_{set}_{kind}.npy")))
                        .map_err(std::io::Error::other)?;
                if d.len() != sums.len() {
                    return Err(std::io::Error::other("energy flux shape mismatch"));
                }
                *sums = d;
            }
        }
    }
    if let Some(mc) = meta["monthly_count"].as_array() {
        if c.calendar.is_some() && mc.len() == c.monthly_count.len() {
            for (dst, v) in c.monthly_count.iter_mut().zip(mc) {
                *dst = v.as_u64().unwrap_or(0);
            }
            for (fi, (name, _, _)) in c.maps.iter().enumerate() {
                let (d, _) = super::npy::read::<f64>(&dir.join(format!("sums_monthly_{name}.npy")))
                    .map_err(std::io::Error::other)?;
                let per = c.monthly[fi][0].len();
                if d.len() != per * c.monthly[fi].len() {
                    return Err(std::io::Error::other("monthly climatology shape mismatch"));
                }
                for (m, chunk) in d.chunks(per).enumerate() {
                    c.monthly[fi][m].copy_from_slice(chunk);
                }
            }
        }
    }
    c.ps = super::npy::read::<f64>(&dir.join("sums_zonal_ps.npy"))
        .map_err(std::io::Error::other)?
        .0;
    for (name, _, sums) in c.maps.iter_mut() {
        let (d, _) = super::npy::read::<f64>(&dir.join(format!("sums_mean_{name}.npy")))
            .map_err(std::io::Error::other)?;
        if d.len() != sums.len() {
            return Err(std::io::Error::other("climatology map shape mismatch"));
        }
        *sums = d;
    }
    Ok(())
}
