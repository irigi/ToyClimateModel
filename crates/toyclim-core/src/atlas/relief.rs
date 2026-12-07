//! A world's heightmap on the explorer's display grid: mean elevation and land fraction
//! per display pixel (equirectangular, row 0 at the north, column 0 at 0°E, as the
//! heightmap and the snapshot images).

use std::path::Path;

/// Elevation and land fraction on a `width` × `height` display grid.
#[derive(Debug, Clone)]
pub struct Relief {
    pub width: usize,
    pub height: usize,
    /// Mean height \[m\] (negative: ocean depth).
    pub elev: Vec<f32>,
    /// Fraction of heightmap pixels above 0 m.
    pub land: Vec<f32>,
}

impl Relief {
    /// A world without a heightmap: ocean everywhere, 4000 m deep (a display value only).
    pub fn aquaplanet(width: usize, height: usize) -> Self {
        Relief {
            width,
            height,
            elev: vec![-4000.0; width * height],
            land: vec![0.0; width * height],
        }
    }

    /// Average a `[lat][lon]` heightmap with `nlat` × `nlon` pixels onto the display grid
    /// (box mean where the heightmap is finer, nearest pixel where it is coarser).
    pub fn from_heights(h: &[f32], nlat: usize, nlon: usize, width: usize, height: usize) -> Self {
        let n = width * height;
        let mut elev = vec![0.0f64; n];
        let mut land = vec![0.0f64; n];
        let mut cnt = vec![0u32; n];
        if nlat >= height && nlon >= width {
            for r in 0..nlat {
                let rt = r * height / nlat;
                for c in 0..nlon {
                    let i = rt * width + c * width / nlon;
                    let z = h[r * nlon + c];
                    elev[i] += z as f64;
                    land[i] += (z > 0.0) as u8 as f64;
                    cnt[i] += 1;
                }
            }
        } else {
            for rt in 0..height {
                let r = ((rt as f64 + 0.5) * nlat as f64 / height as f64) as usize;
                for ct in 0..width {
                    let c = ((ct as f64 + 0.5) * nlon as f64 / width as f64) as usize;
                    let i = rt * width + ct;
                    let z = h[r.min(nlat - 1) * nlon + c.min(nlon - 1)];
                    elev[i] = z as f64;
                    land[i] = (z > 0.0) as u8 as f64;
                    cnt[i] = 1;
                }
            }
        }
        let k = |s: f64, n: u32| (s / n.max(1) as f64) as f32;
        Relief {
            width,
            height,
            elev: elev.iter().zip(&cnt).map(|(s, &n)| k(*s, n)).collect(),
            land: land.iter().zip(&cnt).map(|(s, &n)| k(*s, n)).collect(),
        }
    }

    /// Read a heightmap file (see [`crate::io::heightmap`]) onto the display grid.
    pub fn from_file(path: &Path, width: usize, height: usize) -> Result<Self, String> {
        let (h, nlat, nlon) = crate::io::heightmap::read(path)?;
        Ok(Self::from_heights(&h, nlat, nlon, width, height))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn box_mean_and_land_fraction() {
        // 4 × 8 heightmap: left half land (100 m), right half sea (−200 m)
        let h: Vec<f32> = (0..32)
            .map(|i| if i % 8 < 4 { 100.0 } else { -200.0 })
            .collect();
        let r = Relief::from_heights(&h, 4, 8, 4, 2);
        assert_eq!(
            r.elev,
            vec![100.0, 100.0, -200.0, -200.0, 100.0, 100.0, -200.0, -200.0]
        );
        assert_eq!(r.land[0], 1.0);
        assert_eq!(r.land[3], 0.0);
        let r = Relief::from_heights(&h, 4, 8, 2, 1);
        assert_eq!(r.elev, vec![100.0, -200.0]);
        // coarser source than target: nearest
        let r = Relief::from_heights(&h, 4, 8, 16, 8);
        assert_eq!(r.elev[0], 100.0);
        assert_eq!(r.elev[15], -200.0);
    }
}
