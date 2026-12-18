//! Hotspots (design 5.7, PR 3 of question 107): points fixed in the world frame that add crust to the
//! cell above them on whichever piece covers them.
//!
//! **Volume rates** (owner's ruling 7: sourced), Clift, Vannucchi & Phipps Morgan (2009), Earth-Sci.
//! Rev. 97, 80–104: oceanic plateaus 1.1 km³/a (section 7.1: 152 × 10⁶ km³ of the largest plateaus
//! over 140 Ma), continental flood basalts 0.12 km³/a with their intrusive roots (abstract and section
//! 7.2). The oceanic rate is shared among the hotspots under ocean crust at a step, the continental rate
//! among those under continental crust, so the totals are the published ones whenever a hotspot is under
//! each. Plume crust on an ocean cell is kept apart (`PlateCrust::plume`): it sinks with the cell (Clift
//! 2009, section 7.1: how much of a plateau a continent keeps is not known, and seamounts are "mostly
//! subducted"), and counts as continental `plume` only if its cell turns continental.

use super::Plates;
use crate::elevation::{continental_elevation, ocean_thickness_at};

impl Plates {
    /// Crust from the hotspots over `dt` \[Myr\] (see the module).
    pub(super) fn plumes(&mut self, dt: f64) {
        if self.evolution.hotspots.is_empty() {
            return;
        }
        // the cell above each hotspot: (piece, cell, continental)
        let above: Vec<Option<(usize, usize, bool)>> = self
            .evolution
            .hotspots
            .iter()
            .map(|&x| {
                let q = (0..self.plates.len())
                    .filter(|&q| self.psi_at(q, x) < 0.0)
                    .min_by(|&a, &b| {
                        self.psi_at(a, x)
                            .total_cmp(&self.psi_at(b, x))
                            .then(a.cmp(&b))
                    })?;
                let pl = &self.plates[q];
                let k = self.grid.nearest(pl.to_plate(x));
                let c = pl.crust[k].filter(|_| self.inside(pl.psi[k]))?;
                Some((q, k, c.continental))
            })
            .collect();
        let count = |land: bool| above.iter().flatten().filter(|a| a.2 == land).count();
        let (n_ocean, n_land) = (count(false), count(true));
        // km³/a → sr·m per Myr
        let r_m = self.settings.radius_km * 1e3;
        let per = 1e9 * 1e6 / (r_m * r_m);
        let hmax = self.settings.max_thickness_m;
        // sea floor no higher than continental crust at h_max (the highest a world allows)
        let top = continental_elevation(hmax);
        let time = self.time;
        for (q, k, land) in above.into_iter().flatten() {
            let (rate, n) = if land {
                (self.settings.plume_continent_km3_per_yr, n_land)
            } else {
                (self.settings.plume_ocean_km3_per_yr, n_ocean)
            };
            let v = rate * per * dt / n as f64;
            let a = self.grid.area[k];
            let c = self.plates[q].crust[k]
                .as_mut()
                .expect("crust above a hotspot");
            let want = v / a;
            let cap = if land {
                hmax
            } else {
                ocean_thickness_at(time - c.made, top).min(hmax)
            };
            let add = want.min((cap - c.thickness).max(0.0));
            c.thickness += add;
            self.budget.plume_made += v;
            self.budget.plume_capped += (want - add) * a;
            if land {
                self.budget.plume += add * a;
            } else {
                c.plume += add;
            }
        }
    }
}
