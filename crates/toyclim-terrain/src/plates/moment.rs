//! The present moment of a history on the world grid: owner, crust, sea-floor depth, elevation
//! above the sea level that holds the conserved ocean volume (design section 6), and a CSV form of
//! it for figures (`tools/p10_plates_plot.py`).

use super::edge::par_map;
use super::{PlateCrust, PlateMoment, Plates};
use crate::elevation::{
    continental_elevation, depth_age, ocean_elevation, ocean_volume_for_land_fraction, sea_level,
    NEW_OCEAN_CRUST_THICKNESS,
};
use std::fmt::Write as _;
use std::path::Path;

impl Plates {
    /// The present moment on the world grid.
    pub fn moment(&self) -> PlateMoment {
        let mut m = self.moment_at_datum();
        m.sea_level = sea_level(&m.elevation, &self.grid.area, self.ocean_volume);
        for e in &mut m.elevation {
            *e -= m.sea_level;
        }
        m
    }

    /// The present moment with heights above the datum (sea level 0). A world cell belongs to the
    /// piece lowest in ψ among those with crust within two rings of it ([`Plates::crust_at`]): a
    /// piece whose edge passes the cell with no crust behind it (a sliver narrower than a cell,
    /// its last cell on the inside line and not inside, as on seed 310 at 412.5 Myr) has nothing
    /// to show there. With no such piece, the lowest in ψ, and the cell is counted in `filled`.
    pub(super) fn moment_at_datum(&self) -> PlateMoment {
        let cells = par_map(self.grid.len(), self.threads, |w| {
            let x = self.grid.pos[w];
            let mut by: Vec<(f64, usize)> = (0..self.plates.len())
                .map(|p| (self.psi_at(p, x), p))
                .collect();
            by.sort_unstable_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
            let (own, crust) = by
                .iter()
                .find_map(|&(v, p)| self.crust_at(p, x).map(|c| ((v, p), Some(c))))
                .unwrap_or((by[0], None));
            let next = by
                .iter()
                .filter(|o| o.1 != own.1)
                .map(|o| o.0)
                .fold(f64::INFINITY, f64::min);
            (own, next, crust)
        });
        let mut m = PlateMoment {
            owner: Vec::new(),
            continental: Vec::new(),
            thickness: Vec::new(),
            age: Vec::new(),
            depth: Vec::new(),
            psi: Vec::new(),
            psi_next: Vec::new(),
            elevation: Vec::new(),
            sea_level: 0.0,
            filled: 0,
            belt: Vec::new(),
            plume: Vec::new(),
        };
        for ((psi, p), next, crust) in cells {
            // no piece has crust within two rings of the cell
            m.filled += usize::from(crust.is_none());
            let c = crust.unwrap_or(PlateCrust {
                continental: false,
                thickness: NEW_OCEAN_CRUST_THICKNESS,
                made: self.time,
                belt: None,
                rest: None,
                under: None,
                plume: 0.0,
            });
            let age = self.time - c.made;
            m.owner.push(p);
            m.belt.push(c.belt.unwrap_or(f64::NAN));
            m.continental.push(c.continental);
            m.thickness.push(c.thickness);
            m.plume.push(c.plume);
            m.age.push(age);
            m.depth.push(if c.continental {
                f64::NAN
            } else {
                depth_age(age)
            });
            m.psi.push(psi);
            m.psi_next.push(next);
            m.elevation.push(if c.continental {
                continental_elevation(c.thickness)
            } else {
                ocean_elevation(age, c.thickness)
            });
        }
        m
    }

    /// Height above the datum \[m\] of every world cell at the present moment.
    pub(super) fn heights(&self) -> Vec<f64> {
        self.moment_at_datum().elevation
    }

    /// The ocean volume \[sr·m\] that gives the present moment the land fraction nearest to `f`
    /// that a sea level can give, and that fraction (acceptance row 2: solved once, for the final
    /// moment; [`ocean_volume_for_land_fraction`]).
    pub fn ocean_volume_for_land_fraction(&self, f: f64) -> (f64, f64) {
        ocean_volume_for_land_fraction(&self.heights(), &self.grid.area, f)
    }

    /// Write a moment as CSV, one row per world cell: latitude and longitude \[deg\], piece and
    /// plate number, continental (0/1), thickness \[m\], elevation above sea level \[m\], age
    /// \[Myr\], time since the last mountain building \[Myr\] (empty where none).
    pub fn write_moment_csv(&self, m: &PlateMoment, path: &Path) -> std::io::Result<()> {
        std::fs::write(path, self.moment_csv(m))
    }

    /// The text of [`Plates::write_moment_csv`]; `m` must be a moment of the present state (the
    /// owners are indices of the present pieces).
    pub fn moment_csv(&self, m: &PlateMoment) -> String {
        let mut s = String::from(
            "lat_deg,lon_deg,piece,plate,continental,thickness_m,elevation_m,age_myr,belt_myr\n",
        );
        for w in 0..self.grid.len() {
            let x = self.grid.pos[w];
            let (lat, lon) = (x[2].clamp(-1.0, 1.0).asin(), x[1].atan2(x[0]));
            let belt = m.belt[w];
            let since = if belt.is_nan() {
                String::new()
            } else {
                format!("{:.3}", self.time - belt)
            };
            let p = m.owner[w];
            let _ = writeln!(
                s,
                "{:.6},{:.6},{},{},{},{:.1},{:.1},{:.3},{since}",
                lat.to_degrees(),
                lon.to_degrees(),
                self.plates[p].id,
                self.plates[p].plate,
                u8::from(m.continental[w]),
                m.thickness[w],
                m.elevation[w],
                m.age[w],
            );
        }
        s
    }
}
