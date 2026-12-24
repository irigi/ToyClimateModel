//! Statistics from every step (`[climatology] step_stats`; diagnostic only, absent = off):
//! time means of chosen 2-D fields of the column physics, and the showers of each cell.
//!
//! A shower is a run of consecutive model steps whose convective precipitation
//! (`precip_conv`) is above zero. The leapfrog's two chains alternate, so a shower that rains in
//! both chains lasts at least two steps. The other statistics sample at an interval; a shower
//! one step long needs every step.
//!
//! The statistics are written in blocks of `every` ([`Block`]) and start anew with a restart.

use crate::model::Model;
use crate::Real;

/// Shower statistics, in the order they are written before the means. All are per step of the
/// block: shares of steps, and showers begun or ended (by length in steps) divided by the steps.
pub const SHOWERS: &[&str] = &[
    "conv_on",
    "conv_cloud_on",
    "showers_begun",
    "ended_1",
    "ended_2",
    "ended_3_4",
    "ended_5_8",
    "ended_9_up",
];

/// With `[convection] exit_probe`: steps without convection whose own leapfrog chain had it the
/// time before, two steps back, by the test that stopped it; and the diagnostic each is read
/// from. (The physics of a step starts from the level before last, so the step right after a
/// shower has not seen its effect yet; it belongs to the other chain.)
pub const STOPPED_BY: &[(&str, &str)] = &[
    ("stopped_by_cape", "conv_exit_cape"),
    ("stopped_by_pq", "conv_exit_pq"),
    ("stopped_by_pt", "conv_exit_pt"),
    ("stopped_by_rh", "conv_exit_rh"),
];

/// Largest length \[steps\] of the classes `ended_*` but the last.
const CLASSES: [u32; 4] = [1, 2, 4, 8];

pub struct StepStats {
    every: u64,
    /// [`SHOWERS`], [`STOPPED_BY`] if the model has the exits, then the means.
    names: Vec<String>,
    exits: bool,
    means: Vec<String>,
    /// `[field][point]`, in the order of `names`.
    sums: Vec<Vec<f64>>,
    /// Steps of the shower each cell is in (0 = none).
    run: Vec<u32>,
    /// Convection one and two steps back.
    before: [Vec<bool>; 2],
    steps: u64,
}

/// One written block: the last step, the number of steps, `[field][point]` means.
pub struct Block {
    pub last_step: u64,
    pub steps: u64,
    pub data: Vec<f32>,
}

impl StepStats {
    /// `every` in steps; `means` must be 2-D fields of the model.
    pub fn new(model: &dyn Model, every: u64, means: &[String]) -> Result<Self, String> {
        let n = model.grid().nlat * model.grid().nlon;
        let known = model.field_names();
        for f in ["precip_conv", "cc_conv"]
            .into_iter()
            .chain(means.iter().map(|x| x.as_str()))
        {
            // the field itself may not exist before the first step; its name does
            if !known.contains(&f) {
                return Err(format!("climatology step_stats: field {f:?} unknown"));
            }
        }
        if every == 0 {
            return Err("climatology step_stats: every must be at least one step".into());
        }
        let exits = STOPPED_BY.iter().all(|(_, f)| known.contains(f));
        let mut names: Vec<String> = SHOWERS.iter().map(|x| x.to_string()).collect();
        if exits {
            names.extend(STOPPED_BY.iter().map(|x| x.0.to_string()));
        }
        names.extend_from_slice(means);
        Ok(StepStats {
            every,
            sums: vec![vec![0.0; n]; names.len()],
            names,
            exits,
            means: means.to_vec(),
            run: vec![0; n],
            before: [vec![false; n], vec![false; n]],
            steps: 0,
        })
    }

    pub fn names(&self) -> &[String] {
        &self.names
    }

    /// Add the step just made; returns a block when one is full, or at the end (`last`).
    pub fn after_step(&mut self, model: &dyn Model, last: bool) -> Result<Option<Block>, String> {
        let get = |f: &str| {
            let x = model
                .field(f)
                .ok_or_else(|| format!("no field {f:?}"))?
                .data;
            if x.len() == self.run.len() {
                Ok(x)
            } else {
                Err(format!("climatology step_stats: {f:?} is not a 2-D field"))
            }
        };
        let (rain, cloud) = (get("precip_conv")?, get("cc_conv")?);
        let mut exits = Vec::new();
        if self.exits {
            for (_, f) in STOPPED_BY {
                exits.push(get(f)?);
            }
        }
        let fields = (self.means.iter().map(|f| get(f))).collect::<Result<Vec<_>, _>>()?;
        self.add(&rain, &cloud, &exits, &fields);
        if !last && !model.step_count().is_multiple_of(self.every) {
            return Ok(None);
        }
        let n = self.steps as f64;
        let data = self.sums.iter().flatten().map(|&x| (x / n) as f32);
        let block = Block {
            last_step: model.step_count(),
            steps: self.steps,
            data: data.collect(),
        };
        self.steps = 0;
        self.sums.iter_mut().for_each(|s| s.fill(0.0));
        Ok(Some(block))
    }

    fn add(
        &mut self,
        rain: &[Real],
        cloud: &[Real],
        exits: &[Vec<Real>],
        fields: &[Vec<Real>],
    ) {
        for (p, run) in self.run.iter_mut().enumerate() {
            if rain[p] > 0.0 {
                self.sums[0][p] += 1.0;
                if *run == 0 {
                    self.sums[2][p] += 1.0;
                }
                *run += 1;
            } else if *run > 0 {
                let class = CLASSES.iter().position(|&c| *run <= c);
                self.sums[3 + class.unwrap_or(CLASSES.len())][p] += 1.0;
                *run = 0;
            }
            let on = rain[p] > 0.0;
            if self.before[1][p] && !on {
                for (i, x) in exits.iter().enumerate() {
                    self.sums[SHOWERS.len() + i][p] += x[p] as f64;
                }
            }
            self.before[1][p] = std::mem::replace(&mut self.before[0][p], on);
            if cloud[p] > 0.0 {
                self.sums[1][p] += 1.0;
            }
        }
        for (s, f) in self.sums[SHOWERS.len() + exits.len()..].iter_mut().zip(fields) {
            for (a, &b) in s.iter_mut().zip(f) {
                *a += b as f64;
            }
        }
        self.steps += 1;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A cell with showers of 1, 2, 3 and 9 steps, and one still raining at the end.
    #[test]
    fn showers_are_counted_by_length() {
        let mut s = StepStats {
            every: 100,
            names: Vec::new(),
            exits: true,
            means: vec!["x".into()],
            sums: vec![vec![0.0; 1]; SHOWERS.len() + STOPPED_BY.len() + 1],
            run: vec![0],
            before: [vec![false], vec![false]],
            steps: 0,
        };
        let mut wet: Vec<bool> = Vec::new();
        for n in [1, 2, 3, 9] {
            wet.extend(std::iter::repeat_n(true, n));
            wet.push(false);
        }
        wet.push(true);
        for (i, &w) in wet.iter().enumerate() {
            // steps 4, 8 and 18 are dry with rain two steps before; the trigger stops the first
            let by: Vec<Vec<Real>> = [0.0, (i != 4) as u8 as Real, 0.0, (i == 4) as u8 as Real]
                .map(|x| vec![x])
                .to_vec();
            s.add(&[w as u8 as Real], &[0.0], &by, &[vec![i as Real]]);
        }
        let got: Vec<f64> = s.sums.iter().map(|x| x[0]).collect();
        let total = (0..wet.len()).sum::<usize>() as f64;
        let showers = [16.0, 0.0, 5.0, 1.0, 1.0, 1.0, 0.0, 1.0];
        assert_eq!(got[..8], showers);
        assert_eq!(got[8..], [0.0, 2.0, 0.0, 1.0, total]);
        assert_eq!(s.steps as usize, wet.len());
    }
}
