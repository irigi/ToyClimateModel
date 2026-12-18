//! TIFF and GeoTIFF reader for heightmaps.
//!
//! Written from the specifications (from memory; checked by the tests against files written by
//! Pillow's libtiff and against NOAA's GDAL-written ETOPO 2022 GeoTIFF):
//! - TIFF Revision 6.0 (Adobe, 1992): classic header, IFD, strips and tiles, compression 1
//!   (none), 5 (LZW, MSB-first codes with the early code-width change), 8 and 32946 (Deflate,
//!   from the TIFF Technical Notes of 1995), 32773 (PackBits); predictor 2 (horizontal);
//! - Adobe Photoshop TIFF Technical Note 3 (2005): predictor 3 (floating point: bytes split
//!   into planes, most significant first, then differenced);
//! - BigTIFF (version 43, 8-byte offsets; Aware Systems' design note, libtiff 4);
//! - GeoTIFF 1.0 (Ritter & Ruth, 1995) and OGC 19-008r4, GeoTIFF 1.1 (2019): ModelPixelScale
//!   (33550), ModelTiepoint (33922), ModelTransformation (34264), GeoKeyDirectory (34735),
//!   GeoDoubleParams (34736); keys GTModelType (1024: 1 projected, 2 geographic, 3
//!   geocentric), GTRasterType (1025: 1 PixelIsArea, 2 PixelIsPoint), GeographicType (2048),
//!   GeogAngularUnits (2054: 9102 degree), ProjectedCSType (3072), VerticalUnits (4099: 9001
//!   metre, 9002 foot, 9003 US survey foot); GDAL's nodata tag (42113, ASCII).
//!
//! Only the first image (IFD) is read; one sample per pixel; 8, 16, 32 or 64-bit integers or
//! 32/64-bit floats.

use super::inflate;

/// Sample type of the raster.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Sample {
    Unsigned(u8),
    Signed(u8),
    Float(u8),
}

/// The GeoTIFF georeference as stored.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct Geo {
    pub model_type: Option<u16>,
    pub raster_type: Option<u16>,
    pub geographic_type: Option<u16>,
    pub angular_units: Option<u16>,
    pub projected_cs: Option<u16>,
    pub vertical_units: Option<u16>,
    pub pixel_scale: Option<[f64; 3]>,
    pub tiepoint: Option<[f64; 6]>,
    pub transformation: Option<Vec<f64>>,
}

/// A decoded single-band raster: row 0 at the top of the file.
#[derive(Debug, Clone, PartialEq)]
pub struct Raster {
    pub width: usize,
    pub height: usize,
    pub sample: Sample,
    pub data: Vec<f64>,
    pub nodata: Option<f64>,
    /// `None` for a plain TIFF (no GeoKeyDirectory and no model tags).
    pub geo: Option<Geo>,
}

pub fn is_tiff(b: &[u8]) -> bool {
    b.len() >= 4 && (b[..4] == [b'I', b'I', 42, 0] || b[..4] == [b'M', b'M', 0, 42])
        || b.len() >= 4 && (b[..4] == [b'I', b'I', 43, 0] || b[..4] == [b'M', b'M', 0, 43])
}

struct Reader<'a> {
    b: &'a [u8],
    le: bool,
    big: bool,
}

impl Reader<'_> {
    fn bytes(&self, at: usize, n: usize) -> Result<&[u8], String> {
        at.checked_add(n)
            .and_then(|e| self.b.get(at..e))
            .ok_or_else(|| "TIFF: offset past the end of the file (truncated?)".to_string())
    }
    fn u16(&self, at: usize) -> Result<u16, String> {
        let s: [u8; 2] = self.bytes(at, 2)?.try_into().unwrap();
        Ok(if self.le {
            u16::from_le_bytes(s)
        } else {
            u16::from_be_bytes(s)
        })
    }
    fn u32(&self, at: usize) -> Result<u32, String> {
        let s: [u8; 4] = self.bytes(at, 4)?.try_into().unwrap();
        Ok(if self.le {
            u32::from_le_bytes(s)
        } else {
            u32::from_be_bytes(s)
        })
    }
    fn u64(&self, at: usize) -> Result<u64, String> {
        let s: [u8; 8] = self.bytes(at, 8)?.try_into().unwrap();
        Ok(if self.le {
            u64::from_le_bytes(s)
        } else {
            u64::from_be_bytes(s)
        })
    }
    fn off(&self, at: usize) -> Result<usize, String> {
        Ok(if self.big {
            self.u64(at)? as usize
        } else {
            self.u32(at)? as usize
        })
    }
}

/// One IFD entry's values.
#[derive(Debug, Clone)]
enum Value {
    Num(Vec<f64>),
    Ascii(String),
}

fn type_size(t: u16) -> Option<usize> {
    Some(match t {
        1 | 2 | 6 | 7 => 1,
        3 | 8 => 2,
        4 | 9 | 11 | 13 => 4,
        5 | 10 | 12 | 16 | 17 | 18 => 8,
        _ => return None,
    })
}

fn read_value(r: &Reader, t: u16, count: usize, at: usize) -> Result<Value, String> {
    let s = type_size(t).unwrap();
    if count.saturating_mul(s) > r.b.len().saturating_sub(at) {
        return Err("TIFF: a tag's values run past the end of the file (damaged?)".into());
    }
    if t == 2 {
        let raw = r.bytes(at, count)?;
        let end = raw.iter().position(|&c| c == 0).unwrap_or(raw.len());
        return Ok(Value::Ascii(String::from_utf8_lossy(&raw[..end]).into()));
    }
    let mut v = Vec::with_capacity(count);
    for k in 0..count {
        let p = at + k * s;
        v.push(match t {
            1 | 7 => r.bytes(p, 1)?[0] as f64,
            6 => r.bytes(p, 1)?[0] as i8 as f64,
            3 => r.u16(p)? as f64,
            8 => r.u16(p)? as i16 as f64,
            4 | 13 => r.u32(p)? as f64,
            9 => r.u32(p)? as i32 as f64,
            5 => r.u32(p)? as f64 / r.u32(p + 4)? as f64,
            10 => r.u32(p)? as i32 as f64 / r.u32(p + 4)? as i32 as f64,
            11 => f32::from_bits(r.u32(p)?) as f64,
            12 => f64::from_bits(r.u64(p)?),
            16 | 18 => r.u64(p)? as f64,
            _ => r.u64(p)? as i64 as f64,
        });
    }
    Ok(Value::Num(v))
}

/// Read the first IFD into (tag → value).
fn read_ifd(r: &Reader, first: usize) -> Result<std::collections::BTreeMap<u16, Value>, String> {
    let (n, entry, head) = if r.big {
        (r.u64(first)? as usize, 20, 8)
    } else {
        (r.u16(first)? as usize, 12, 2)
    };
    let inline = if r.big { 8 } else { 4 };
    let mut tags = std::collections::BTreeMap::new();
    for k in 0..n {
        let e = first + head + k * entry;
        let tag = r.u16(e)?;
        let t = r.u16(e + 2)?;
        let count = if r.big {
            r.u64(e + 4)? as usize
        } else {
            r.u32(e + 4)? as usize
        };
        let Some(size) = type_size(t) else {
            continue; // unknown type: skip the entry (TIFF 6.0, section 2)
        };
        let field = if r.big { e + 12 } else { e + 8 };
        let at = if count.saturating_mul(size) <= inline {
            field
        } else {
            r.off(field)?
        };
        tags.insert(tag, read_value(r, t, count, at)?);
    }
    Ok(tags)
}

fn nums(tags: &std::collections::BTreeMap<u16, Value>, tag: u16) -> Option<&[f64]> {
    match tags.get(&tag) {
        Some(Value::Num(v)) => Some(v),
        _ => None,
    }
}

fn one(
    tags: &std::collections::BTreeMap<u16, Value>,
    tag: u16,
    name: &str,
) -> Result<usize, String> {
    nums(tags, tag)
        .and_then(|v| v.first())
        .map(|&x| x as usize)
        .ok_or_else(|| format!("TIFF: required tag {name} ({tag}) missing"))
}

/// TIFF LZW (TIFF 6.0 section 13): codes MSB first, 9 to 12 bits, Clear 256, EOI 257; the
/// code width grows one code early (at 511, 1023, 2047).
pub fn lzw(data: &[u8], expected: usize) -> Result<Vec<u8>, String> {
    if data.len() >= 2 && data[0] == 0 && data[1] & 1 != 0 {
        return Err("TIFF: old-style (pre-6.0) LZW is not supported".into());
    }
    // table: (prefix code, last byte, first byte, length)
    let mut prefix = vec![0u16; 4096];
    let mut last = vec![0u8; 4096];
    let mut first = vec![0u8; 4096];
    let mut len = vec![0u32; 4096];
    for c in 0..256 {
        last[c] = c as u8;
        first[c] = c as u8;
        len[c] = 1;
    }
    let mut out = Vec::with_capacity(expected);
    let (mut acc, mut nbits, mut pos) = (0u32, 0u32, 0usize);
    let mut width = 9u32;
    let mut next = 258usize;
    let mut old: Option<usize> = None;
    let mut buf = Vec::new();
    loop {
        while nbits < width {
            let Some(&b) = data.get(pos) else {
                return Ok(out); // no EOI: accept what was decoded (libtiff does the same)
            };
            acc = (acc << 8) | b as u32;
            nbits += 8;
            pos += 1;
        }
        let code = ((acc >> (nbits - width)) & ((1 << width) - 1)) as usize;
        nbits -= width;
        acc &= (1u32 << nbits).wrapping_sub(1);
        if code == 257 {
            return Ok(out);
        }
        if code == 256 {
            width = 9;
            next = 258;
            old = None;
            continue;
        }
        match old {
            None => {
                if code > 255 {
                    return Err("TIFF LZW: first code after Clear is not a byte".into());
                }
                out.push(code as u8);
            }
            Some(o) => {
                let fb = if code < next {
                    first[code]
                } else if code == next {
                    first[o]
                } else {
                    return Err("TIFF LZW: code beyond the table (damaged data)".into());
                };
                if next < 4096 {
                    prefix[next] = o as u16;
                    last[next] = fb;
                    first[next] = first[o];
                    len[next] = len[o] + 1;
                    next += 1;
                }
                lzw_string(code, &prefix, &last, &len, &mut buf);
                out.extend_from_slice(&buf);
            }
        }
        old = Some(code);
        if next + 1 >= (1 << width) && width < 12 {
            width += 1;
        }
    }
}

/// The string of an LZW code, by walking its prefixes.
fn lzw_string(c: usize, prefix: &[u16], last: &[u8], len: &[u32], buf: &mut Vec<u8>) {
    buf.clear();
    let mut k = c;
    loop {
        buf.push(last[k]);
        if len[k] == 1 {
            break;
        }
        k = prefix[k] as usize;
    }
    buf.reverse();
}

/// PackBits (TIFF 6.0 section 9).
pub fn packbits(data: &[u8], expected: usize) -> Result<Vec<u8>, String> {
    let mut out = Vec::with_capacity(expected);
    let mut p = 0;
    while p < data.len() && out.len() < expected {
        let n = data[p] as i8;
        p += 1;
        if n >= 0 {
            let k = n as usize + 1;
            out.extend_from_slice(
                data.get(p..p + k)
                    .ok_or("TIFF PackBits: run past the end")?,
            );
            p += k;
        } else if n != -128 {
            let v = *data.get(p).ok_or("TIFF PackBits: run past the end")?;
            out.extend(std::iter::repeat_n(v, (1 - n as isize) as usize));
            p += 1;
        }
    }
    Ok(out)
}

fn compression_name(c: usize) -> &'static str {
    match c {
        2 => "CCITT RLE",
        3 | 4 => "CCITT fax",
        6 | 7 => "JPEG",
        34887 => "LERC",
        34925 => "LZMA",
        50000 => "ZSTD",
        50001 => "WebP",
        _ => "unknown",
    }
}

/// Largest raster read \[pixels\]: 2³⁰, a little more than a global 30″ grid (43200 × 21600);
/// the values are held as f64 (8 GB at this size).
pub const MAX_PIXELS: usize = 1 << 30;

/// Decode a TIFF file's bytes: the first image, one band.
pub fn decode(bytes: &[u8]) -> Result<Raster, String> {
    decode_checked(bytes, |_| Ok(()))
}

/// [`decode`], with `check` called on the raster's header (no pixel data yet) before any pixel
/// is decoded, so that a raster of the wrong shape or place is refused before it is read.
pub fn decode_checked(
    bytes: &[u8],
    check: impl FnOnce(&Raster) -> Result<(), String>,
) -> Result<Raster, String> {
    if !is_tiff(bytes) {
        return Err("not a TIFF file (header missing)".into());
    }
    let le = bytes[0] == b'I';
    let mut r = Reader {
        b: bytes,
        le,
        big: false,
    };
    let version = r.u16(2)?;
    let first = if version == 43 {
        r.big = true;
        if r.u16(4)? != 8 {
            return Err("BigTIFF: offset size other than 8".into());
        }
        r.u64(8)? as usize
    } else {
        r.u32(4)? as usize
    };
    let tags = read_ifd(&r, first)?;
    let width = one(&tags, 256, "ImageWidth")?;
    let height = one(&tags, 257, "ImageLength")?;
    if width == 0 || height == 0 {
        return Err("TIFF has no pixels".into());
    }
    match width.checked_mul(height) {
        Some(n) if n <= MAX_PIXELS => {}
        _ => {
            return Err(format!(
                "TIFF of {width} × {height} pixels: more than {MAX_PIXELS} are not read \
                 (damaged header, or resample it first)"
            ))
        }
    }
    let photometric = nums(&tags, 262)
        .and_then(|v| v.first())
        .copied()
        .unwrap_or(1.0) as u16;
    match photometric {
        1 => {}
        0 => return Err("TIFF is WhiteIsZero (inverted grey): save it as BlackIsZero grey".into()),
        3 => return Err("TIFF uses a palette: save it as greyscale, one band".into()),
        p => {
            return Err(format!(
                "TIFF photometric interpretation {p}: a grey band is read"
            ))
        }
    }
    let spp = nums(&tags, 277)
        .and_then(|v| v.first())
        .copied()
        .unwrap_or(1.0) as usize;
    if spp != 1 {
        return Err(format!(
            "TIFF has {spp} samples per pixel: give a single-band elevation raster (e.g. \
             gdal_translate -b 1)"
        ));
    }
    let bits = nums(&tags, 258)
        .and_then(|v| v.first())
        .copied()
        .unwrap_or(1.0) as u8;
    let fmt = nums(&tags, 339)
        .and_then(|v| v.first())
        .copied()
        .unwrap_or(1.0) as u8;
    let sample = match (fmt, bits) {
        (1, 8 | 16 | 32 | 64) => Sample::Unsigned(bits),
        (2, 8 | 16 | 32 | 64) => Sample::Signed(bits),
        (3, 32 | 64) => Sample::Float(bits),
        _ => {
            return Err(format!(
                "TIFF samples of {bits} bits with format {fmt}: 8 to 64-bit integers or \
                 32/64-bit floats are read"
            ))
        }
    };
    let bps = bits as usize / 8;
    let compression = nums(&tags, 259)
        .and_then(|v| v.first())
        .copied()
        .unwrap_or(1.0) as usize;
    if !matches!(compression, 1 | 5 | 8 | 32946 | 32773) {
        return Err(format!(
            "TIFF compression {compression} ({}) is not read: rewrite the file uncompressed or \
             with DEFLATE, LZW or PackBits (e.g. gdal_translate -co COMPRESS=DEFLATE)",
            compression_name(compression)
        ));
    }
    let predictor = nums(&tags, 317)
        .and_then(|v| v.first())
        .copied()
        .unwrap_or(1.0) as usize;
    match (predictor, sample) {
        (1, _) | (2, Sample::Unsigned(_) | Sample::Signed(_)) | (3, Sample::Float(_)) => {}
        _ => {
            return Err(format!(
                "TIFF predictor {predictor} does not fit {sample:?} samples"
            ))
        }
    }
    // the chunk layout: tiles or strips
    let (cw, ch, offsets, counts) = if let Some(off) = nums(&tags, 324) {
        let tw = one(&tags, 322, "TileWidth")?;
        let tl = one(&tags, 323, "TileLength")?;
        let cnt = nums(&tags, 325).ok_or("TIFF: TileByteCounts missing")?;
        (tw, tl, off, cnt)
    } else {
        let off = nums(&tags, 273).ok_or("TIFF: StripOffsets missing")?;
        let rps = nums(&tags, 278)
            .and_then(|v| v.first())
            .map(|&x| (x as usize).min(height))
            .unwrap_or(height);
        let cnt = nums(&tags, 279).ok_or("TIFF: StripByteCounts missing")?;
        (width, rps, off, cnt)
    };
    if cw == 0 || ch == 0 {
        return Err("TIFF: tile or strip of zero size".into());
    }
    let across = width.div_ceil(cw);
    let down = height.div_ceil(ch);
    if offsets.len() < across * down || counts.len() < across * down {
        return Err(format!(
            "TIFF lists {} chunks, the image needs {}",
            offsets.len(),
            across * down
        ));
    }
    let nodata = match tags.get(&42113) {
        Some(Value::Ascii(s)) => s.trim().parse::<f64>().ok(),
        _ => None,
    };
    let mut raster = Raster {
        width,
        height,
        sample,
        data: Vec::new(),
        nodata,
        geo: geo(&tags),
    };
    check(&raster)?;
    let mut data = vec![0f64; width * height];
    let row_bytes = cw * bps;
    for cj in 0..down {
        for ci in 0..across {
            let k = cj * across + ci;
            let rows = if nums(&tags, 324).is_some() {
                ch
            } else {
                ch.min(height - cj * ch)
            };
            let want = rows * row_bytes;
            let raw = r.bytes(offsets[k] as usize, counts[k] as usize)?;
            let mut buf = match compression {
                1 => raw.to_vec(),
                5 => lzw(raw, want)?,
                8 | 32946 => inflate::zlib(raw)?,
                _ => packbits(raw, want)?,
            };
            if buf.len() < want {
                return Err(format!(
                    "TIFF chunk {k} holds {} bytes, expected {want}",
                    buf.len()
                ));
            }
            for (rr, row) in buf[..want].chunks_exact_mut(row_bytes).enumerate() {
                let j = cj * ch + rr;
                if j >= height {
                    break;
                }
                let vals = row_values(row, sample, predictor, le);
                let i0 = ci * cw;
                let n = cw.min(width - i0);
                data[j * width + i0..j * width + i0 + n].copy_from_slice(&vals[..n]);
            }
        }
    }
    raster.data = data;
    Ok(raster)
}

/// The sample values of one row of a chunk, with the predictor undone.
fn row_values(row: &mut [u8], sample: Sample, predictor: usize, le: bool) -> Vec<f64> {
    let bits = match sample {
        Sample::Unsigned(b) | Sample::Signed(b) | Sample::Float(b) => b as usize,
    };
    let bps = bits / 8;
    let count = row.len() / bps;
    if predictor == 3 {
        // undo the byte differencing over the whole row, then join the planes (MSB first)
        for i in 1..row.len() {
            row[i] = row[i].wrapping_add(row[i - 1]);
        }
        let mut v = Vec::with_capacity(count);
        let mut be = [0u8; 8];
        for i in 0..count {
            for b in 0..bps {
                be[b] = row[b * count + i];
            }
            v.push(if bps == 4 {
                f32::from_be_bytes(be[..4].try_into().unwrap()) as f64
            } else {
                f64::from_be_bytes(be)
            });
        }
        return v;
    }
    let raw = |i: usize| -> u64 {
        let s = &row[i * bps..(i + 1) * bps];
        let mut x = 0u64;
        if le {
            for &b in s.iter().rev() {
                x = (x << 8) | b as u64;
            }
        } else {
            for &b in s {
                x = (x << 8) | b as u64;
            }
        }
        x
    };
    let mask = if bits == 64 {
        u64::MAX
    } else {
        (1u64 << bits) - 1
    };
    let mut acc = 0u64;
    (0..count)
        .map(|i| {
            let mut x = raw(i);
            if predictor == 2 {
                x = x.wrapping_add(acc) & mask;
                acc = x;
            }
            match sample {
                Sample::Unsigned(_) => x as f64,
                Sample::Signed(_) => ((x << (64 - bits)) as i64 >> (64 - bits)) as f64,
                Sample::Float(32) => f32::from_bits(x as u32) as f64,
                Sample::Float(_) => f64::from_bits(x),
            }
        })
        .collect()
}

/// The georeference, if the file has one.
fn geo(tags: &std::collections::BTreeMap<u16, Value>) -> Option<Geo> {
    let dir = nums(tags, 34735);
    let scale = nums(tags, 33550);
    let tie = nums(tags, 33922);
    let tr = nums(tags, 34264);
    if dir.is_none() && scale.is_none() && tie.is_none() && tr.is_none() {
        return None;
    }
    let mut g = Geo {
        pixel_scale: scale.filter(|s| s.len() >= 3).map(|s| [s[0], s[1], s[2]]),
        tiepoint: tie
            .filter(|t| t.len() >= 6)
            .map(|t| [t[0], t[1], t[2], t[3], t[4], t[5]]),
        transformation: tr.map(|t| t.to_vec()),
        ..Default::default()
    };
    if let Some(d) = dir.filter(|d| d.len() >= 4) {
        let n = d[3] as usize;
        for k in 0..n {
            let e = 4 + 4 * k;
            let Some(key) = d.get(e..e + 4) else { break };
            if key[1] != 0.0 {
                continue; // value in the double or ASCII params: none of the keys read here
            }
            let v = Some(key[3] as u16);
            match key[0] as u16 {
                1024 => g.model_type = v,
                1025 => g.raster_type = v,
                2048 => g.geographic_type = v,
                2054 => g.angular_units = v,
                3072 => g.projected_cs = v,
                4099 => g.vertical_units = v,
                _ => {}
            }
        }
    }
    Some(g)
}

/// Where a global equirectangular raster lies: north-first or south-first, and the longitude
/// of the western edge of column 0 \[°\].
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Placement {
    pub south_first: bool,
    pub lon0: f64,
    /// Metres per stored unit from VerticalUnits (1 if absent).
    pub vertical_m: f64,
}

/// Check that a GeoTIFF is a global latitude–longitude grid in degrees with cells as areas,
/// and place it. Projected or geocentric rasters, rotated transforms, regional rasters and
/// grid-registered (one row and column more) rasters are refused with the reason.
pub fn placement(r: &Raster) -> Result<Placement, String> {
    let g = r.geo.as_ref().ok_or(
        "TIFF has no georeference (GeoTIFF tags): give --lon0 and --south-first with the plain \
         TIFF format, or add the georeference",
    )?;
    match g.model_type {
        Some(2) | None => {}
        Some(1) => {
            return Err(format!(
                "GeoTIFF is in a projected coordinate system{}: only latitude–longitude \
                 rasters are read; reproject first (e.g. gdalwarp -t_srs EPSG:4326 -te -180 -90 \
                 180 90)",
                g.projected_cs
                    .map(|c| format!(" (EPSG {c})"))
                    .unwrap_or_default()
            ))
        }
        Some(3) => {
            return Err("GeoTIFF is geocentric: only latitude–longitude rasters are read".into())
        }
        Some(m) => return Err(format!("GeoTIFF model type {m} is unknown")),
    }
    if g.model_type.is_none() && g.projected_cs.is_some() {
        return Err(
            "GeoTIFF names a projected system: only latitude–longitude rasters are read".into(),
        );
    }
    if let Some(u) = g.angular_units {
        if u != 9102 {
            return Err(format!("GeoTIFF angular unit {u} is not the degree (9102)"));
        }
    }
    let vertical_m = match g.vertical_units {
        None | Some(9001) => 1.0,
        Some(9002) => 0.3048,
        Some(9003) => 1200.0 / 3937.0,
        Some(u) => return Err(format!("GeoTIFF vertical unit {u} is not metre or foot")),
    };
    // pixel (i, j) corner → (lon, lat): lon = a + i·dx, lat = b − j·dy
    let (a, b, dx, dy) = if let (Some(s), Some(t)) = (g.pixel_scale, g.tiepoint) {
        (t[3] - t[0] * s[0], t[4] + t[1] * s[1], s[0], s[1])
    } else if let Some(m) = &g.transformation {
        if m.len() < 8 || m[1] != 0.0 || m[4] != 0.0 {
            return Err(
                "GeoTIFF transformation is rotated or sheared: only north-up or \
                        south-up latitude–longitude grids are read"
                    .into(),
            );
        }
        (m[3], m[7], m[0], -m[5])
    } else {
        return Err("GeoTIFF has neither pixel scale and tiepoint nor a transformation".into());
    };
    // PixelIsPoint: the raster coordinates name pixel centres; shift to the corner
    let (a, b) = if g.raster_type == Some(2) {
        (a - dx / 2.0, b + dy / 2.0)
    } else {
        (a, b)
    };
    let (w, h) = (r.width as f64, r.height as f64);
    let tol = 1e-6 * dx.abs().max(dy.abs());
    if dx <= 0.0 {
        return Err(format!("GeoTIFF pixel width {dx}° is not positive"));
    }
    if ((w - 1.0) * dx - 360.0).abs() < tol || ((h - 1.0) * dy.abs() - 180.0).abs() < tol {
        return Err(format!(
            "GeoTIFF {}×{} is grid-registered (one more column or row than 360° / {dx}° or \
             180° / {}°): the import needs cells as areas (cell-registered), e.g. gdalwarp -te \
             -180 -90 180 90 -tr {dx} {} -r average",
            r.width,
            r.height,
            dy.abs(),
            dy.abs()
        ));
    }
    if (w * dx - 360.0).abs() > tol || (h * dy.abs() - 180.0).abs() > tol {
        return Err(format!(
            "GeoTIFF covers {:.6}° × {:.6}° (pixels {dx}° × {}°): the import needs the whole \
             globe, 360° × 180°",
            w * dx,
            h * dy.abs(),
            dy.abs()
        ));
    }
    let south_first = dy < 0.0;
    let top = if south_first { -90.0 } else { 90.0 };
    if (b - top).abs() > tol {
        return Err(format!(
            "GeoTIFF's first row starts at latitude {b}°, expected {top}° for a global grid"
        ));
    }
    Ok(Placement {
        south_first,
        lon0: a,
        vertical_m,
    })
}
