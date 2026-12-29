//! Pictures of a plate history on a latitude–longitude raster, for the viewer's plate-history mode (SPEC.md
//! P10, G5): which cell each pixel shows, and the heights blended between cell centres.

use crate::grid::Icosphere;
use crate::history::{History, MomentMeta};
use crate::history_edges::{EdgeCell, Kind};
use crate::plates::edge::par_map;
use std::collections::HashMap;

/// A raster over the history's cells: row 0 is the north, column 0 begins at 0° E.
pub struct Raster {
    pub width: usize,
    pub height: usize,
    /// The cell whose centre is nearest to each pixel's centre.
    pub nearest: Vec<u32>,
    /// The three cells around each pixel's centre and their weights (0–1, sum 1).
    pub around: Vec<([u32; 3], [f32; 3])>,
}

/// The unit vector of a place \[deg\].
pub fn unit(lat: f64, lon: f64) -> [f64; 3] {
    let (p, l) = (lat.to_radians(), lon.to_radians());
    [p.cos() * l.cos(), p.cos() * l.sin(), p.sin()]
}

fn triple(a: [f64; 3], b: [f64; 3], c: [f64; 3]) -> f64 {
    a[0] * (b[1] * c[2] - b[2] * c[1])
        + a[1] * (b[2] * c[0] - b[0] * c[2])
        + a[2] * (b[0] * c[1] - b[1] * c[0])
}

/// The cells of the triangle of neighbouring centres that holds `p`, and the weight of each: the share of
/// its corner in `p` (`p` is a positive sum of the three centres), so a centre has its own value and the
/// weights are continuous across the triangles' sides. `v`: the cell nearest to `p`.
fn blend(grid: &Icosphere, p: [f64; 3], v: usize) -> ([u32; 3], [f32; 3]) {
    let nb = &grid.neighbours[v];
    let mut best = (f64::NEG_INFINITY, [v; 3], [1.0, 0.0, 0.0]);
    for (i, &a) in nb.iter().enumerate() {
        for &b in &nb[i + 1..] {
            if grid.neighbours[a].binary_search(&b).is_err() {
                continue;
            }
            let (pv, pa, pb) = (grid.pos[v], grid.pos[a], grid.pos[b]);
            let det = triple(pv, pa, pb);
            let w = [
                triple(p, pa, pb) / det,
                triple(pv, p, pb) / det,
                triple(pv, pa, p) / det,
            ];
            let least = w[0].min(w[1]).min(w[2]);
            if least > best.0 {
                best = (least, [v, a, b], w);
            }
        }
    }
    let w = best.2.map(|x: f64| x.max(0.0));
    let sum: f64 = w.iter().sum();
    (best.1.map(|c| c as u32), w.map(|x| (x / sum) as f32))
}

impl Raster {
    pub fn new(grid: &Icosphere, width: usize, height: usize, threads: usize) -> Self {
        let rows = par_map(height, threads, |j| {
            let lat = 90.0 - (j as f64 + 0.5) * 180.0 / height as f64;
            (0..width)
                .map(|i| {
                    let p = unit(lat, (i as f64 + 0.5) * 360.0 / width as f64);
                    let v = grid.nearest(p);
                    (v as u32, blend(grid, p, v))
                })
                .collect::<Vec<_>>()
        });
        let (nearest, around) = rows.into_iter().flatten().unzip();
        Raster {
            width,
            height,
            nearest,
            around,
        }
    }

    /// `field` blended between the cell centres.
    pub fn blended(&self, field: &[f32]) -> Vec<f32> {
        self.around
            .iter()
            .map(|(c, w)| (0..3).map(|k| w[k] * field[c[k] as usize]).sum())
            .collect()
    }

    /// One value per cell, drawn flat.
    pub fn flat(&self, cells: &[f32]) -> Vec<f32> {
        self.nearest.iter().map(|&c| cells[c as usize]).collect()
    }
}

/// The layers drawn as flat cells; one more, the relief, is [`Raster::blended`] of `elevation`.
pub const FLAT_LAYERS: [&str; 5] = ["plates", "crust", "crust_age", "seafloor_age", "belts"];
/// Colours for plates.
pub const PLATE_COLOURS: usize = 16;

/// The colour of every plate, by its number: kept for as long as the plate lives, and never that of another
/// plate present at the same moment (while there are at most [`PLATE_COLOURS`]). Colours are given in
/// turn, so that one freed by a joined plate rests as long as it can.
pub fn plate_colours(moments: &[MomentMeta]) -> HashMap<u64, usize> {
    // the last moment that has each plate
    let mut last = HashMap::new();
    for (t, m) in moments.iter().enumerate() {
        for p in &m.plates {
            last.insert(p.plate, t);
        }
    }
    let mut colour: HashMap<u64, usize> = HashMap::new();
    // the first moment at which each colour is free again
    let mut free_at = [0; PLATE_COLOURS];
    let mut next = 0;
    for (t, m) in moments.iter().enumerate() {
        for p in &m.plates {
            if colour.contains_key(&p.plate) {
                continue;
            }
            let k = (0..PLATE_COLOURS)
                .map(|i| (next + i) % PLATE_COLOURS)
                .find(|k| free_at[*k] <= t)
                .unwrap_or(next);
            colour.insert(p.plate, k);
            free_at[k] = last[&p.plate] + 1;
            next = (k + 1) % PLATE_COLOURS;
        }
    }
    colour
}

/// The colour class of every cell in a flat layer at moment `t`: plates, the plate's colour in
/// `colours` ([`plate_colours`]); crust, 0 sea floor and 1 continental; ages, the number of `edges` \[Myr\] not above
/// the age, and in `seafloor_age` one class more for continental crust; belts, the same for the time since the
/// last mountain building, then one class for other continental crust and one for sea floor.
pub fn classes(
    h: &History,
    colours: &HashMap<u64, usize>,
    layer: &str,
    t: usize,
    edges: &[f32],
) -> Option<Vec<f32>> {
    let class = |age: f32| edges.iter().filter(|e| age >= **e).count() as f32;
    let continental = h.field("continental", t)?;
    Some(match layer {
        "plates" => h
            .field("plate", t)?
            .iter()
            .map(|p| colours.get(&(*p as u64)).map_or(0.0, |k| *k as f32))
            .collect(),
        "crust" => continental.to_vec(),
        "crust_age" => h.field("age", t)?.iter().map(|a| class(*a)).collect(),
        "seafloor_age" => h
            .field("age", t)?
            .iter()
            .zip(continental)
            .map(|(a, c)| {
                if *c > 0.0 {
                    edges.len() as f32 + 1.0
                } else {
                    class(*a)
                }
            })
            .collect(),
        "belts" => h
            .field("belt", t)?
            .iter()
            .zip(continental)
            .map(|(b, c)| match (b.is_nan(), *c > 0.0) {
                (false, _) => class(*b),
                (true, true) => edges.len() as f32 + 1.0,
                (true, false) => edges.len() as f32 + 2.0,
            })
            .collect(),
        _ => return None,
    })
}

/// Width of the drawn plate edges \[rad\] (90 km on Earth).
const LINE_RAD: f64 = 90.0 / 6371.0;

/// The plates' edges as lines, RGBA bytes with the colour multiplied by the opacity: a pixel is on a line if
/// it lies within half a width of the side between two cells of different plates, and in the dark rim beside it
/// up to a whole width. `colours`: of each
/// [`Kind`], by its number. The kind is that of the two plates beside the side; its two cells may still differ,
/// then the lower cell number decides.
pub fn edge_lines(
    r: &Raster,
    grid: &Icosphere,
    plate: &[f32],
    edges: &[EdgeCell],
    colours: [[u8; 3]; 4],
) -> Vec<u8> {
    // the records of cell v are edges[first[v]..first[v + 1]]; most cells have none
    let mut first = vec![0; plate.len() + 1];
    for e in edges {
        first[e.cell + 1] += 1;
    }
    for v in 0..plate.len() {
        first[v + 1] += first[v];
    }
    let kind = |v: usize, other: usize| {
        edges[first[v]..first[v + 1]]
            .iter()
            .find(|e| e.other == plate[other] as u64)
            .map_or(Kind::None, |e| e.kind)
    };
    // between two centres the weights differ by twice the distance to the side over the spacing
    let near = (LINE_RAD / grid.max_edge()) as f32;
    let mut px = vec![0; 4 * r.around.len()];
    for (px, (c, w)) in px.as_chunks_mut::<4>().0.iter_mut().zip(&r.around) {
        let v = c[0] as usize;
        if first[v] == first[v + 1] {
            continue;
        }
        let across = (1..3)
            .filter(|&k| plate[c[k] as usize] != plate[v] && w[0] - w[k] < 2.0 * near)
            .max_by(|&a, &b| w[a].total_cmp(&w[b]));
        if let Some(k) = across {
            let u = c[k] as usize;
            let [red, green, blue] = colours[kind(v.min(u), v.max(u)) as usize];
            px.copy_from_slice(&if w[0] - w[k] < near {
                [red, green, blue, 255]
            } else {
                [0, 0, 0, 110]
            });
        }
    }
    px
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::grid::Rng;
    use crate::history::PlateMotion;

    #[test]
    fn edge_lines_lie_between_plates() {
        let grid = Icosphere::new(4);
        let r = Raster::new(&grid, 1440, 720, 2);
        // the equator: the north is plate 1; the southern cells spread, the northern slide
        let plate: Vec<f32> = grid
            .pos
            .iter()
            .map(|p| f32::from(u8::from(p[2] > 0.0)))
            .collect();
        let edges: Vec<EdgeCell> = (0..grid.len())
            .map(|cell| EdgeCell {
                cell,
                other: u64::from(plate[cell] == 0.0),
                kind: Kind::Spreading,
                speed: 1.0,
                angle: 90.0,
            })
            .collect();
        let px = edge_lines(
            &r,
            &grid,
            &plate,
            &edges,
            [[9; 3], [1, 2, 3], [9; 3], [9; 3]],
        );
        for i in 0..1440 {
            // every column crosses the edge, once, near the equator, in the kind's colour
            let on: Vec<usize> = (0..720)
                .filter(|j| px[4 * (j * 1440 + i) + 3] == 255)
                .collect();
            assert!(
                !on.is_empty() && on.iter().all(|j| (320..400).contains(j)),
                "{i}: {on:?}"
            );
            assert_eq!(px[4 * (on[0] * 1440 + i)..][..4], [1, 2, 3, 255]);
        }
    }

    /// Three plates that meet at the poles: every side has the kind of its own two plates, also in the cells that
    /// touch both others.
    #[test]
    fn a_side_has_the_kind_of_its_two_plates() {
        let grid = Icosphere::new(4);
        let r = Raster::new(&grid, 1440, 720, 2);
        let plate: Vec<f32> = grid
            .pos
            .iter()
            .map(|p| (p[1].atan2(p[0]).to_degrees().rem_euclid(360.0) / 120.0).floor() as f32)
            .collect();
        let mut edges = Vec::new();
        for cell in 0..grid.len() {
            for other in 0..3 {
                if plate[cell] != other as f32
                    && grid.neighbours[cell]
                        .iter()
                        .any(|&n| plate[n] == other as f32)
                {
                    edges.push(EdgeCell {
                        cell,
                        other,
                        kind: match plate[cell] as u64 + other {
                            1 => Kind::Spreading,
                            2 => Kind::Sinking,
                            _ => Kind::Sliding,
                        },
                        speed: 1.0,
                        angle: 0.0,
                    });
                }
            }
        }
        assert!(edges.windows(2).any(|e| e[0].cell == e[1].cell));
        let px = edge_lines(&r, &grid, &plate, &edges, [[0; 3], [1; 3], [2; 3], [3; 3]]);
        let mut seen = 0;
        for (px, (c, w)) in px.as_chunks::<4>().0.iter().zip(&r.around) {
            if px[3] != 255 {
                continue;
            }
            // where the corners know only two plates there is no doubt which two
            let mut p = c.map(|c| plate[c as usize] as u64);
            p.sort_unstable();
            assert!((1..=3).contains(&px[0]), "{px:?} {w:?}");
            if p[0] == p[1] || p[1] == p[2] {
                assert_eq!(u64::from(px[0]), p[0] + p[2], "{p:?}");
                seen += 1;
            }
        }
        assert!(seen > 1000);
    }

    #[test]
    fn plates_of_one_moment_differ_in_colour() {
        // eight plates; every moment the oldest but the first goes and a new one comes
        let mut now: Vec<u64> = (0..8).collect();
        let mut moments = Vec::new();
        for new in 8..100 {
            moments.push(MomentMeta {
                time_myr: 0.0,
                sea_level_m: 0.0,
                on_top: Vec::new(),
                plates: now
                    .iter()
                    .map(|p| PlateMotion {
                        plate: *p,
                        pole: [0.0, 0.0, 1.0],
                        omega: 0.0,
                    })
                    .collect(),
            });
            now.remove(1);
            now.push(new);
        }
        let c = plate_colours(&moments);
        for m in &moments {
            let mut k: Vec<usize> = m.plates.iter().map(|p| c[&p.plate]).collect();
            k.sort_unstable();
            k.dedup();
            assert_eq!(k.len(), 8);
        }
    }

    #[test]
    fn raster_shows_the_nearest_cell_and_blends_between_centres() {
        let grid = Icosphere::new(3);
        let r = Raster::new(&grid, 180, 90, 2);
        let nearest = |p: [f64; 3]| {
            let d = |q: &[f64; 3]| p[0] * q[0] + p[1] * q[1] + p[2] * q[2];
            (0..grid.len())
                .max_by(|&a, &b| d(&grid.pos[a]).total_cmp(&d(&grid.pos[b])))
                .unwrap()
        };
        let mut rng = Rng::new(3);
        for _ in 0..500 {
            let (i, j) = (
                (rng.uniform() * 180.0) as usize,
                (rng.uniform() * 90.0) as usize,
            );
            let p = unit(89.0 - 2.0 * j as f64, 1.0 + 2.0 * i as f64);
            assert_eq!(r.nearest[j * 180 + i] as usize, nearest(p));
            // the point is the weighted sum of its corners, up to its length
            let (c, w) = r.around[j * 180 + i];
            let mut q = [0.0; 3];
            for k in 0..3 {
                for (x, q) in q.iter_mut().enumerate() {
                    *q += f64::from(w[k]) * grid.pos[c[k] as usize][x];
                }
            }
            let len = q.iter().map(|x| x * x).sum::<f64>().sqrt();
            for x in 0..3 {
                assert!((q[x] / len - p[x]).abs() < 1e-6, "{q:?} {p:?}");
            }
        }
        // no new extremes, and a constant stays
        let z: Vec<f32> = grid.pos.iter().map(|p| p[2] as f32).collect();
        assert!(r.blended(&z).iter().all(|x| x.abs() <= 1.0));
        assert!(r
            .blended(&vec![5.0; grid.len()])
            .iter()
            .all(|x| (x - 5.0).abs() < 1e-5));
        // at a cell's centre the blend is the cell's own value
        for v in [0, 17, 300] {
            let (c, w) = blend(&grid, grid.pos[v], v);
            let k = c.iter().position(|x| *x as usize == v).unwrap();
            assert!(w[k] > 0.999_999);
        }
    }
}
