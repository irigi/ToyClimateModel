//! Reading the weather stream of a run (`weather/`, written by `crate::io::weather`):
//! 6-hourly 2-D fields stored as f16 in chunks of samples.

use crate::io::npy::{self, F16};
use crate::weather::f16_to_f32;
use serde_json::Value;
use std::collections::HashMap;
use std::path::{Path, PathBuf};

/// One chunk file (named by the step of its first sample).
#[derive(Debug, Clone)]
struct Chunk {
    file: String,
}

/// The weather stream of a run, opened read-only.
pub struct WeatherStream {
    dir: PathBuf,
    /// Field name → (offset, scale): `value = stored / scale + offset`.
    pub fields: Vec<(String, f64, f64)>,
    /// Sampling interval \[s\].
    pub every: f64,
    chunks: Vec<Chunk>,
    /// Sample times \[s\], all chunks in order.
    pub times: Vec<f64>,
    /// For each sample: chunk index and position in the chunk.
    index: Vec<(usize, usize)>,
    n: usize,
    /// Decoded chunks, keyed by (field, chunk); small (one or two chunks per field).
    cache: HashMap<(String, usize), Vec<f32>>,
}

impl WeatherStream {
    /// Open `<run>/weather`; `None` if the run has no weather stream.
    pub fn open(run: &Path, ngrid: usize) -> Option<Result<Self, String>> {
        let dir = run.join("weather");
        let meta_path = dir.join("weather.json");
        if !meta_path.exists() {
            return None;
        }
        Some(Self::read(dir, &meta_path, ngrid))
    }

    fn read(dir: PathBuf, meta_path: &Path, n: usize) -> Result<Self, String> {
        let err = |e: &dyn std::fmt::Display| format!("{}: {e}", meta_path.display());
        let meta: Value =
            serde_json::from_str(&std::fs::read_to_string(meta_path).map_err(|e| err(&e))?)
                .map_err(|e| err(&e))?;
        let fields = meta
            .get("fields")
            .and_then(Value::as_array)
            .ok_or_else(|| err(&"no fields"))?
            .iter()
            .filter_map(|f| {
                Some((
                    f.get("name")?.as_str()?.to_string(),
                    f.get("offset")?.as_f64()?,
                    f.get("scale")?.as_f64()?,
                ))
            })
            .collect();
        let every = meta.get("every_s").and_then(Value::as_f64).unwrap_or(0.0);
        let mut files: Vec<String> = std::fs::read_dir(dir.join("time"))
            .map_err(|e| err(&e))?
            .flatten()
            .map(|e| e.file_name().to_string_lossy().into_owned())
            .filter(|f| f.ends_with(".npy"))
            .collect();
        sort_chunk_names(&mut files);
        let mut chunks = Vec::new();
        let mut times = Vec::new();
        let mut index = Vec::new();
        for file in files {
            let (t, _) = npy::read::<f64>(&dir.join("time").join(&file))
                .map_err(|e| format!("weather/time/{file}: {e}"))?;
            for (k, &x) in t.iter().enumerate() {
                // a later chunk never repeats an earlier time (restart truncation), but be safe
                if times.last().is_some_and(|&l: &f64| x <= l) {
                    continue;
                }
                times.push(x);
                index.push((chunks.len(), k));
            }
            chunks.push(Chunk { file });
        }
        Ok(WeatherStream {
            dir,
            fields,
            every,
            chunks,
            times,
            index,
            n,
            cache: HashMap::new(),
        })
    }

    pub fn has(&self, v: &str) -> bool {
        self.fields.iter().any(|f| f.0 == v)
    }

    /// Index of the sample at time `t` (within a second), if any.
    pub fn sample_at(&self, t: f64) -> Option<usize> {
        let i = self.times.partition_point(|&x| x < t - 1.0);
        (i < self.times.len() && (self.times[i] - t).abs() <= 1.0).then_some(i)
    }

    fn chunk(&mut self, v: &str, c: usize) -> Result<&Vec<f32>, String> {
        let key = (v.to_string(), c);
        if !self.cache.contains_key(&key) {
            let &(_, off, sc) = self
                .fields
                .iter()
                .find(|f| f.0 == v)
                .ok_or_else(|| format!("weather stream has no {v}"))?;
            let p = self.dir.join(v).join(&self.chunks[c].file);
            let (d, shape) = npy::read::<F16>(&p).map_err(|e| format!("{}: {e}", p.display()))?;
            if shape.len() != 3 || shape[1] * shape[2] != self.n {
                return Err(format!("{}: unexpected shape {shape:?}", p.display()));
            }
            if self.cache.len() > 48 {
                self.cache.clear();
            }
            let vals = d
                .iter()
                .map(|h| (f16_to_f32(h.0) as f64 / sc + off) as f32)
                .collect();
            self.cache.insert(key.clone(), vals);
        }
        Ok(&self.cache[&key])
    }

    /// Field `v` at sample `i`, `[lat·lon]`, in model units.
    pub fn field(&mut self, v: &str, i: usize) -> Result<Vec<f32>, String> {
        let (c, k) = *self
            .index
            .get(i)
            .ok_or_else(|| format!("no weather sample {i}"))?;
        let n = self.n;
        let d = self.chunk(v, c)?;
        d.get(k * n..(k + 1) * n)
            .map(<[f32]>::to_vec)
            .ok_or_else(|| format!("weather {v}: sample {i} missing"))
    }

    /// Time series of `v` at the grid points `pts` with weights `w` (bilinear), for the
    /// samples `range`.
    pub fn series(
        &mut self,
        v: &str,
        range: std::ops::Range<usize>,
        pts: &[(usize, f64)],
    ) -> Result<Vec<f32>, String> {
        let n = self.n;
        let mut out = Vec::with_capacity(range.len());
        for i in range {
            let (c, k) = self.index[i];
            let d = self.chunk(v, c)?;
            let s: f64 = pts.iter().map(|&(p, w)| w * d[k * n + p] as f64).sum();
            out.push(s as f32);
        }
        Ok(out)
    }

    /// Number of samples.
    pub fn len(&self) -> usize {
        self.times.len()
    }

    pub fn is_empty(&self) -> bool {
        self.times.is_empty()
    }

    /// Chunk count (for tests).
    pub fn nchunks(&self) -> usize {
        self.chunks.len()
    }
}

/// Chunk files in step order: by the step number in the name, not as text (the names are
/// zero-padded to 8 digits and widen past step 99 999 999).
fn sort_chunk_names(files: &mut [String]) {
    files.sort_by_key(|f| {
        let stem = f.trim_end_matches(".npy");
        (stem.parse::<u64>().unwrap_or(u64::MAX), f.clone())
    });
}

#[cfg(test)]
mod chunk_order_tests {
    #[test]
    fn chunks_sort_by_step_past_eight_digits() {
        let mut f: Vec<String> = ["100000000.npy", "99999990.npy", "00000000.npy"]
            .iter()
            .map(|s| s.to_string())
            .collect();
        super::sort_chunk_names(&mut f);
        assert_eq!(f, ["00000000.npy", "99999990.npy", "100000000.npy"]);
    }
}
