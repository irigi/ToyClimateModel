//! Display interpolation from the Gaussian grid: cubic Lagrange interpolation in latitude
//! (on the Gaussian nodes) and in longitude, separable, clamped to the range of the four
//! surrounding grid values so it never overshoots (no negative rain, no new extremes).
//! Smoother than bilinear for drawing contours of a coarse model; a display choice only.
//! [`CubicRegridder::cells`] draws the model grid instead: each display pixel takes the value
//! of the Gaussian cell it lies in (the viewer's "Model grid" view).

use crate::grid::GaussianGrid;

/// Indices and weights of one interpolation direction.
#[derive(Debug, Clone, Copy)]
struct Stencil {
    idx: [usize; 4],
    w: [f64; 4],
    /// Positions (within `idx`) of the two bracketing nodes, for the clamp.
    inner: [usize; 2],
}

fn lagrange(nodes: [f64; 4], x: f64) -> [f64; 4] {
    let mut w = [1.0; 4];
    for i in 0..4 {
        for m in 0..4 {
            if m != i {
                w[i] *= (x - nodes[m]) / (nodes[i] - nodes[m]);
            }
        }
    }
    w
}

/// Regular display grid as in [`crate::grid::LatLonRegridder`]: `height` rows from 90°N
/// to 90°S (cell centres), `width` columns from 0°E.
#[derive(Debug, Clone)]
pub struct CubicRegridder {
    pub width: usize,
    pub height: usize,
    nlon: usize,
    rows: Vec<Stencil>,
    cols: Vec<Stencil>,
}

impl CubicRegridder {
    pub fn new(grid: &GaussianGrid, width: usize, height: usize) -> Self {
        let nlat = grid.nlat;
        let lat = &grid.lat; // north to south
        let rows = (0..height)
            .map(|r| {
                let phi = std::f64::consts::FRAC_PI_2
                    - std::f64::consts::PI * (r as f64 + 0.5) / height as f64;
                if phi >= lat[0] {
                    return Stencil {
                        idx: [0; 4],
                        w: [1.0, 0.0, 0.0, 0.0],
                        inner: [0, 0],
                    };
                }
                if phi <= lat[nlat - 1] {
                    return Stencil {
                        idx: [nlat - 1; 4],
                        w: [1.0, 0.0, 0.0, 0.0],
                        inner: [0, 0],
                    };
                }
                // lat[j] ≥ φ > lat[j + 1]
                let j = (0..nlat - 1)
                    .find(|&j| lat[j + 1] < phi)
                    .unwrap_or(nlat - 2);
                if j == 0 || j + 2 >= nlat {
                    let t = (lat[j] - phi) / (lat[j] - lat[j + 1]);
                    return Stencil {
                        idx: [j, j + 1, j + 1, j + 1],
                        w: [1.0 - t, t, 0.0, 0.0],
                        inner: [0, 1],
                    };
                }
                let idx = [j - 1, j, j + 1, j + 2];
                Stencil {
                    idx,
                    w: lagrange(idx.map(|i| lat[i]), phi),
                    inner: [1, 2],
                }
            })
            .collect();
        let n = grid.nlon;
        let cols = (0..width)
            .map(|c| {
                let x = (c as f64 + 0.5) / width as f64 * n as f64;
                let k = x.floor() as isize;
                let t = x - k as f64;
                let idx = [-1isize, 0, 1, 2].map(|d| (k + d).rem_euclid(n as isize) as usize);
                Stencil {
                    idx,
                    w: lagrange([-1.0, 0.0, 1.0, 2.0], t),
                    inner: [1, 2],
                }
            })
            .collect();
        CubicRegridder {
            width,
            height,
            nlon: n,
            rows,
            cols,
        }
    }

    /// The model grid drawn flat: each display pixel takes the value of the Gaussian cell it
    /// lies in. Cell edges in latitude are halfway between the Gaussian latitudes (the poles
    /// for the first and last row); in longitude, halfway between the nodes.
    pub fn cells(grid: &GaussianGrid, width: usize, height: usize) -> Self {
        let one = |i: usize| Stencil {
            idx: [i; 4],
            w: [1.0, 0.0, 0.0, 0.0],
            inner: [0, 0],
        };
        let rows = (0..height)
            .map(|r| {
                let phi = std::f64::consts::FRAC_PI_2
                    - std::f64::consts::PI * (r as f64 + 0.5) / height as f64;
                one(grid_row(grid, phi))
            })
            .collect();
        let n = grid.nlon;
        let cols = (0..width)
            .map(|c| {
                let x = (c as f64 + 0.5) / width as f64 * n as f64;
                one((x.round() as usize) % n)
            })
            .collect();
        CubicRegridder {
            width,
            height,
            nlon: n,
            rows,
            cols,
        }
    }

    /// Interpolate one `[lat][lon]` field to a row-major `[height][width]` image.
    pub fn regrid(&self, f: &[f32]) -> Vec<f32> {
        let nlon = self.nlon;
        let mut out = Vec::with_capacity(self.width * self.height);
        for rs in &self.rows {
            for cs in &self.cols {
                let mut v = 0.0;
                for a in 0..4 {
                    if rs.w[a] == 0.0 {
                        continue;
                    }
                    let row = rs.idx[a] * nlon;
                    let mut s = 0.0;
                    for b in 0..4 {
                        s += cs.w[b] * f[row + cs.idx[b]] as f64;
                    }
                    v += rs.w[a] * s;
                }
                let mut lo = f64::INFINITY;
                let mut hi = f64::NEG_INFINITY;
                for &a in &rs.inner {
                    for &b in &cs.inner {
                        let x = f[rs.idx[a] * nlon + cs.idx[b]] as f64;
                        lo = lo.min(x);
                        hi = hi.max(x);
                    }
                }
                // all neighbours missing (NaN, e.g. a month a short run has no data for):
                // the value stays missing instead of a clamp between +∞ and −∞
                out.push(if lo <= hi { v.clamp(lo, hi) } else { v } as f32);
            }
        }
        out
    }
}

/// The Gaussian row whose cell holds latitude `phi` \[rad\]: edges halfway between rows.
pub fn grid_row(grid: &GaussianGrid, phi: f64) -> usize {
    let lat = &grid.lat; // north to south
    (0..grid.nlat - 1)
        .find(|&j| phi > 0.5 * (lat[j] + lat[j + 1]))
        .unwrap_or(grid.nlat - 1)
}

/// The Gaussian column whose cell holds longitude `lam` \[rad\] (any value).
pub fn grid_col(grid: &GaussianGrid, lam: f64) -> usize {
    let n = grid.nlon as f64;
    ((lam.rem_euclid(std::f64::consts::TAU) / std::f64::consts::TAU * n).round() as usize)
        % grid.nlon
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_for_smooth_fields_and_bounded() {
        let g = GaussianGrid::new(16, 32);
        let r = CubicRegridder::new(&g, 64, 32);
        // a field linear in latitude is reproduced away from the polar rows
        let f: Vec<f32> = (0..g.len()).map(|i| g.lat[i / 32] as f32).collect();
        let out = r.regrid(&f);
        for row in 2..30 {
            let phi =
                std::f64::consts::FRAC_PI_2 - std::f64::consts::PI * (row as f64 + 0.5) / 32.0;
            assert!((out[row * 64 + 5] as f64 - phi).abs() < 1e-5, "row {row}");
        }
        // a cubic in longitude is reproduced
        let f: Vec<f32> = (0..g.len())
            .map(|i| (2.0 * std::f64::consts::PI * (i % 32) as f64 / 32.0).sin() as f32)
            .collect();
        let out = r.regrid(&f);
        for c in 0..64 {
            let lam = 2.0 * std::f64::consts::PI * (c as f64 + 0.5) / 64.0;
            assert!(
                (out[10 * 64 + c] as f64 - lam.sin()).abs() < 2e-3,
                "col {c}"
            );
        }
        // the model grid view: every pixel is exactly one cell's value, the cell it lies in
        let f: Vec<f32> = (0..g.len()).map(|i| i as f32).collect();
        let c = CubicRegridder::cells(&g, 64, 32).regrid(&f);
        for (k, &v) in c.iter().enumerate() {
            let (row, col) = (k / 64, k % 64);
            let phi =
                std::f64::consts::FRAC_PI_2 - std::f64::consts::PI * (row as f64 + 0.5) / 32.0;
            let lam = std::f64::consts::TAU * (col as f64 + 0.5) / 64.0;
            let want = grid_row(&g, phi) * 32 + grid_col(&g, lam);
            assert_eq!(v, want as f32);
            // the nearest Gaussian latitude and node longitude
            let j = v as usize / 32;
            let near = (0..g.nlat)
                .min_by(|&a, &b| (g.lat[a] - phi).abs().total_cmp(&(g.lat[b] - phi).abs()))
                .unwrap();
            assert_eq!(j, near, "row {row}");
        }
        // a spike: no overshoot, no negative values next to it
        let mut f = vec![0.0f32; g.len()];
        f[8 * 32 + 10] = 1.0;
        let out = r.regrid(&f);
        assert!(out.iter().all(|&x| (0.0..=1.0).contains(&x)));
    }

    /// A field that is missing (NaN) everywhere, as a month a short run has no data for, is
    /// regridded to NaN, not a panic (the clamp between +∞ and −∞).
    #[test]
    fn missing_field_stays_missing() {
        let g = GaussianGrid::new(16, 32);
        let r = CubicRegridder::new(&g, 64, 32);
        let out = r.regrid(&vec![f32::NAN; g.len()]);
        assert!(out.iter().all(|x| x.is_nan()));
    }
}
