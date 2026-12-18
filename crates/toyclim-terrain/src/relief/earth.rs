//! Earth through the same steps (design section 6): ETOPO5 as a moment of the history's grid, so that
//! the remap can be run on Earth and compared with ETOPO itself, and so the detail's amplitude can be
//! measured on Earth (step b, **[earth]**).
//!
//! - ETOPO5 (2160 × 4320, 5′, `reference/derived/earth_heightmap.npy`) is box-averaged 3 × 3 to the 0.25°
//!   grid: "ETOPO at 0.25°", the comparison;
//! - the moment: the area mean of that map over each icosphere cell's region (the regions of step a);
//! - crust type: CRUST1.0 (Laske et al. 2013), 1° cells, oceanic types A1, A0, B-, V1, Y3 and all other
//!   types continental (`tools/fetch_reference.py --crust1`); a cell is continental if most of its
//!   region's area is. Crust age, thickness and belt age are not known for Earth (NaN or 0): the detail
//!   uses only the height and the type (owner's ruling 2 of question 120).

use super::raster::{rasterise, Raster, RasterSettings};
use super::{par_rows, FineGrid, Moment};
use crate::grid::Icosphere;
use std::fmt::Write as _;

/// ETOPO5 box-averaged by `k` × `k` pixels (k = 3: 5′ → 0.25°).
pub fn box_average(h: &[f32], nlat: usize, nlon: usize, k: usize) -> (Vec<f64>, FineGrid) {
    assert!(nlat.is_multiple_of(k) && nlon == 2 * nlat);
    let fine = FineGrid { nlat: nlat / k };
    let (fl, fo) = (fine.nlat, fine.nlon());
    let mut z = vec![0.0; fl * fo];
    for i in 0..fl {
        // the k rows of a block have different areas: weight by cos(lat) of each row's centre
        let mut wsum = 0.0;
        let mut acc = vec![0.0; fo];
        for di in 0..k {
            let r = i * k + di;
            let w = (std::f64::consts::FRAC_PI_2
                - (r as f64 + 0.5) * std::f64::consts::PI / nlat as f64)
                .cos();
            wsum += w * k as f64;
            for (j, a) in acc.iter_mut().enumerate() {
                for dj in 0..k {
                    *a += w * h[r * nlon + j * k + dj] as f64;
                }
            }
        }
        for j in 0..fo {
            z[i * fo + j] = acc[j] / wsum;
        }
    }
    (z, fine)
}

/// Earth's moment on the icosphere of `level` from `etopo` on `fine`, with CRUST1.0's continental
/// mask `crust` (180 × 360, row 0 at 89.5° N, column 0 centred at 0.5° E).
pub fn earth_moment(
    etopo: &[f64],
    fine: FineGrid,
    crust: &[u8],
    level: usize,
    threads: usize,
) -> Moment {
    let g = Icosphere::new(level);
    let (nlat, nlon) = (fine.nlat, fine.nlon());
    let cell: Vec<usize> = par_rows(nlat, threads, |i| {
        (0..nlon)
            .map(|j| g.nearest(fine.pos(i, j)))
            .collect::<Vec<_>>()
    })
    .concat();
    let (mut sum, mut area, mut cont) =
        (vec![0.0; g.len()], vec![0.0; g.len()], vec![0.0; g.len()]);
    for i in 0..nlat {
        let a = fine.row_area(i);
        let lat = fine.lat(i).to_degrees();
        let ci = ((90.0 - lat).floor() as usize).min(179);
        for j in 0..nlon {
            let w = i * nlon + j;
            let lon = fine.lon(j).to_degrees();
            let cj = (lon.floor() as usize).min(359);
            sum[cell[w]] += a * etopo[w];
            area[cell[w]] += a;
            if crust[ci * 360 + cj] != 0 {
                cont[cell[w]] += a;
            }
        }
    }
    let n = g.len();
    Moment {
        level,
        elevation: (0..n).map(|c| sum[c] / area[c]).collect(),
        continental: (0..n).map(|c| cont[c] > 0.5 * area[c]).collect(),
        thickness: vec![f64::NAN; n],
        age: vec![0.0; n],
        belt_since: vec![f64::NAN; n],
    }
}

/// Earth's moment sampled by the rule Smooth (`means`): each cell's height is the hat-weighted mean of
/// ETOPO (corner weights cut at the margins of `m`'s crust types), not its region's area mean.
pub fn hat_sampled(etopo: &[f64], fine: FineGrid, m: &Moment, threads: usize) -> Moment {
    let r = rasterise(
        m,
        fine,
        RasterSettings {
            iterations: 0,
            ..Default::default()
        },
        threads,
    );
    let row_area: Vec<f64> = (0..fine.nlat).map(|i| fine.row_area(i)).collect();
    let h = super::means::Hats::new(&r.corners, row_area, fine.nlon(), m.continental.clone());
    Moment {
        elevation: h.means(etopo),
        ..m.clone()
    }
}

impl Moment {
    /// The moment as `moment.csv` (the columns of `Plates::moment_csv` that G2 reads; piece and plate
    /// are 0, thickness NaN where unknown).
    pub fn to_csv(&self) -> String {
        let g = Icosphere::new(self.level);
        let mut s = String::from(
            "lat_deg,lon_deg,piece,plate,continental,thickness_m,elevation_m,age_myr,belt_myr\n",
        );
        for (k, x) in g.pos.iter().enumerate() {
            let (lat, lon) = (x[2].clamp(-1.0, 1.0).asin(), x[1].atan2(x[0]));
            let belt = if self.belt_since[k].is_nan() {
                String::new()
            } else {
                format!("{:.3}", self.belt_since[k])
            };
            let _ = writeln!(
                s,
                "{:.6},{:.6},0,0,{},{:.1},{:.1},{:.3},{belt}",
                lat.to_degrees(),
                lon.to_degrees(),
                u8::from(self.continental[k]),
                self.thickness[k],
                self.elevation[k],
                self.age[k],
            );
        }
        s
    }
}

/// The amplitude of relief inside cells, measured on Earth (step b, **[earth]**): the area-weighted
/// RMS of ETOPO at 0.25° minus its own raster, in bins of the raster's height, for continental and
/// oceanic pixels apart. Returns (bin centres \[m\], RMS continental, RMS oceanic, area share of each
/// bin and type).
pub struct AmplitudeTable {
    pub bin_m: f64,
    pub lo_m: f64,
    pub continental: Vec<(f64, f64, f64)>,
    pub oceanic: Vec<(f64, f64, f64)>,
}

pub fn measure_amplitude(etopo: &[f64], r: &Raster, bin_m: f64) -> AmplitudeTable {
    let lo_m = -11_000.0;
    let nb = ((20_000.0) / bin_m) as usize;
    let mut acc = [vec![(0.0, 0.0); nb], vec![(0.0, 0.0); nb]];
    let (nlat, nlon) = (r.grid.nlat, r.grid.nlon());
    let mut total = 0.0;
    for i in 0..nlat {
        let a = r.grid.row_area(i);
        for j in 0..nlon {
            let w = i * nlon + j;
            let b = (((r.z[w] - lo_m) / bin_m).floor().max(0.0) as usize).min(nb - 1);
            let d = etopo[w] - r.z[w];
            let t = usize::from(!r.continental[w]);
            acc[t][b].0 += a * d * d;
            acc[t][b].1 += a;
            total += a;
        }
    }
    let rows = |t: usize| {
        acc[t]
            .iter()
            .enumerate()
            .filter(|(_, x)| x.1 > 0.0)
            .map(|(b, x)| {
                (
                    lo_m + (b as f64 + 0.5) * bin_m,
                    (x.0 / x.1).sqrt(),
                    x.1 / total,
                )
            })
            .collect()
    };
    AmplitudeTable {
        bin_m,
        lo_m,
        continental: rows(0),
        oceanic: rows(1),
    }
}

/// Earth's moment and its raster (step a with the default settings).
pub fn earth_raster(
    etopo: &[f64],
    fine: FineGrid,
    crust: &[u8],
    level: usize,
    threads: usize,
) -> (Moment, Raster) {
    let m = earth_moment(etopo, fine, crust, level, threads);
    let r = rasterise(&m, fine, RasterSettings::default(), threads);
    (m, r)
}
