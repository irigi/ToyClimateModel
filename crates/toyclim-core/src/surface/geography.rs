//! Geography from a heightmap: land fraction, model orography and the openings between the seas of
//! neighbouring cells on the Gaussian grid.

use crate::grid::GaussianGrid;
use crate::spectral::Transform;
use crate::Real;

/// Land fraction and filtered surface geopotential of a heightmap.
pub struct Geography {
    /// Land fraction per Gaussian cell (fraction of heightmap pixels above 0 m).
    pub land_fraction: Vec<f64>,
    /// Spectrally filtered surface geopotential Φ_s \[m² s⁻²\] on the grid.
    pub phis: Vec<Real>,
}

/// Box-average the heightmap `h` (`[lat][lon]`, row 0 north, metres; ≤ 0 is ocean) onto
/// the Gaussian cells: land fraction, and elevation as the mean of max(h, 0). The
/// geopotential g·z is filtered in spectral space against Gibbs ringing with
/// exp(−c (ℓ(ℓ+1)/(M(M+1)))²), c chosen so the factor at ℓ = M is `filter_at_m`.
pub fn from_heightmap(
    tr: &Transform,
    gravity: f64,
    h: &[f32],
    nlat_h: usize,
    nlon_h: usize,
    filter_at_m: f64,
) -> Geography {
    let (_, frac) = tr.grid.box_average(h, nlat_h, nlon_h, |v| v > 0.0);
    let hpos: Vec<f32> = h.iter().map(|&v| v.max(0.0)).collect();
    let (elev, _) = tr.grid.box_average(&hpos, nlat_h, nlon_h, |_| false);
    let phis_raw: Vec<Real> = elev.iter().map(|&z| (gravity * z) as Real).collect();
    let mut spec = tr.analysis(&phis_raw);
    let mm = (tr.mmax() * (tr.mmax() + 1)) as f64;
    let c = -filter_at_m.clamp(1e-6, 1.0).ln();
    for (x, &l) in spec.iter_mut().zip(&tr.layout.l_of) {
        *x *= (-c * ((l * (l + 1)) as f64 / mm).powi(2)).exp() as Real;
    }
    Geography {
        land_fraction: frac,
        phis: tr.synthesis(&spec),
    }
}

/// Open shares of the cell faces: `east` face of every cell, `south` face of every cell but the
/// last row.
pub struct Openings {
    pub east: Vec<f64>,
    pub south: Vec<f64>,
}

/// How far the sea of neighbouring cells is joined, from the heightmap itself (≤ 0 is sea;
/// `docs/p6b-coupling.md`, "Coasts"). In each cell only the largest connected sea area counts
/// (4-neighbour pixels); a face is open over the share of its pixels where the largest areas of
/// both cells touch. An isthmus narrower than a cell therefore closes the way between two seas,
/// which no threshold on the sea fraction does.
pub fn sea_openings(g: &GaussianGrid, h: &[f32], nlat_h: usize, nlon_h: usize) -> Openings {
    let (nlat, nlon) = (g.nlat, g.nlon);
    let edges = g.mu_edges();
    // heightmap rows and columns of each cell row and column (as in `box_average`); the first
    // column's cells reach across the date line of the map
    let mut rows = vec![Vec::new(); nlat];
    for r in 0..nlat_h {
        let mu = (std::f64::consts::PI * (0.5 - (r as f64 + 0.5) / nlat_h as f64)).sin();
        let j = edges.partition_point(|&e| e > mu).saturating_sub(1);
        rows[j.min(nlat - 1)].push(r);
    }
    let mut cols = vec![Vec::new(); nlon + 1];
    for c in 0..nlon_h {
        cols[((c as f64 + 0.5) / nlon_h as f64 * nlon as f64 + 0.5).floor() as usize].push(c);
    }
    let mut first = cols.pop().expect("nlon + 1 entries");
    first.append(&mut cols[0]);
    cols[0] = first;
    // a map coarser than the grid: the nearest pixel
    for (j, r) in rows.iter_mut().enumerate().filter(|(_, r)| r.is_empty()) {
        let x = (0.5 - g.lat[j] / std::f64::consts::PI) * nlat_h as f64;
        r.push((x as usize).min(nlat_h - 1));
    }
    for (i, c) in cols.iter_mut().enumerate().filter(|(_, c)| c.is_empty()) {
        c.push(i * nlon_h / nlon);
    }
    let sea: Vec<Vec<bool>> = (0..nlat * nlon)
        .map(|q| largest_sea(h, nlon_h, &rows[q / nlon], &cols[q % nlon]))
        .collect();
    let share = |n: usize, f: &dyn Fn(usize) -> bool| -> f64 {
        (0..n).filter(|&k| f(k)).count() as f64 / n as f64
    };
    let east = (0..nlat * nlon)
        .map(|q| {
            let (j, i) = (q / nlon, q % nlon);
            let e = (i + 1) % nlon;
            let (a, b) = (&sea[q], &sea[j * nlon + e]);
            let (wa, wb) = (cols[i].len(), cols[e].len());
            share(rows[j].len(), &|k| a[k * wa + wa - 1] && b[k * wb])
        })
        .collect();
    let south = (0..(nlat - 1) * nlon)
        .map(|q| {
            let w = cols[q % nlon].len();
            let (a, b) = (&sea[q], &sea[q + nlon]);
            let last = (rows[q / nlon].len() - 1) * w;
            share(w, &|k| a[last + k] && b[k])
        })
        .collect();
    Openings { east, south }
}

/// The largest 4-connected sea area among the pixels `rows` × `cols` (the first one found wins
/// a tie).
fn largest_sea(h: &[f32], nlon_h: usize, rows: &[usize], cols: &[usize]) -> Vec<bool> {
    let (nr, nc) = (rows.len(), cols.len());
    let wet = |k: usize| h[rows[k / nc] * nlon_h + cols[k % nc]] <= 0.0;
    let mut label = vec![0usize; nr * nc];
    let (mut n, mut best) = (0, (0, 0));
    let mut stack = Vec::new();
    for start in 0..nr * nc {
        if label[start] != 0 || !wet(start) {
            continue;
        }
        n += 1;
        label[start] = n;
        stack.push(start);
        let mut size = 0;
        while let Some(k) = stack.pop() {
            size += 1;
            let mut visit = |m: usize| {
                if label[m] == 0 && wet(m) {
                    label[m] = n;
                    stack.push(m);
                }
            };
            if k >= nc {
                visit(k - nc);
            }
            if k + nc < nr * nc {
                visit(k + nc);
            }
            if k % nc > 0 {
                visit(k - 1);
            }
            if k % nc + 1 < nc {
                visit(k + 1);
            }
        }
        if size > best.0 {
            best = (size, n);
        }
    }
    label.iter().map(|&l| l != 0 && l == best.1).collect()
}

/// Read a map of shares for the key `[surface.land] key`: `.npy`, `[nlat, nlon]` on the model grid,
/// north to south, 0 to 1.
pub fn read_share(key: &str, path: &str, nlat: usize, nlon: usize) -> Result<Vec<f64>, String> {
    let file = std::path::Path::new(path);
    let (d, shape) = crate::io::npy::read::<f32>(file)
        .map(|(d, s)| (d.iter().map(|&x| f64::from(x)).collect::<Vec<_>>(), s))
        .or_else(|_| crate::io::npy::read::<f64>(file))
        .map_err(|e| format!("[surface.land] {key} {path}: {e}"))?;
    if shape != [nlat, nlon] {
        return Err(format!(
            "[surface.land] {key} {path}: shape {shape:?}, expected [{nlat}, {nlon}]"
        ));
    }
    if d.iter().any(|x| !(0.0..=1.0).contains(x)) {
        return Err(format!(
            "[surface.land] {key} {path}: the share must lie in [0, 1] everywhere"
        ));
    }
    Ok(d)
}
