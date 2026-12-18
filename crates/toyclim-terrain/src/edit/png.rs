//! PNG reader (ISO/IEC 15948:2004, W3C PNG second edition) for heightmaps and painted maps:
//! greyscale, grey + alpha, RGB and RGBA at 8 or 16 bits, not interlaced, all five row
//! filters, CRC-32 of every chunk and Adler-32 of the image data checked. Other kinds (palette,
//! fewer than 8 bits, Adam7) are refused with a message saying how to save the file instead.

use super::inflate;

/// A decoded image: `channels` samples per pixel, row 0 at the top, each sample as read (0 to
/// 255 or 0 to 65535).
#[derive(Debug, Clone, PartialEq)]
pub struct Image {
    pub width: usize,
    pub height: usize,
    pub channels: usize,
    pub bit_depth: u8,
    pub samples: Vec<u16>,
}

impl Image {
    /// One grey value per pixel: the grey channel, or the common value of R = G = B. A colour
    /// image is refused (a heightmap must be grey); the alpha channel is ignored.
    pub fn grey(&self) -> Result<Vec<u16>, String> {
        let c = self.channels;
        match c {
            1 | 2 => Ok(self.samples.chunks_exact(c).map(|p| p[0]).collect()),
            _ => {
                let mut out = Vec::with_capacity(self.width * self.height);
                for (k, p) in self.samples.chunks_exact(c).enumerate() {
                    if p[0] != p[1] || p[0] != p[2] {
                        return Err(format!(
                            "colour image: pixel ({}, {}) has R, G, B = {}, {}, {}; a heightmap \
                             must be greyscale (save it as grey, 8 or 16 bit)",
                            k % self.width,
                            k / self.width,
                            p[0],
                            p[1],
                            p[2]
                        ));
                    }
                    out.push(p[0]);
                }
                Ok(out)
            }
        }
    }
}

const SIGNATURE: [u8; 8] = [0x89, b'P', b'N', b'G', 0x0d, 0x0a, 0x1a, 0x0a];

/// CRC-32 (ISO 3309, as the PNG standard, annex D).
pub fn crc32(data: &[u8]) -> u32 {
    let mut c = 0xffff_ffffu32;
    for &b in data {
        c ^= b as u32;
        for _ in 0..8 {
            c = if c & 1 != 0 {
                0xedb8_8320 ^ (c >> 1)
            } else {
                c >> 1
            };
        }
    }
    !c
}

/// True if the bytes start with the PNG signature.
pub fn is_png(bytes: &[u8]) -> bool {
    bytes.starts_with(&SIGNATURE)
}

/// Decode a PNG file's bytes.
pub fn decode(bytes: &[u8]) -> Result<Image, String> {
    if !is_png(bytes) {
        return Err("not a PNG file (signature missing)".into());
    }
    let mut p = 8;
    let mut ihdr: Option<(usize, usize, u8, u8)> = None;
    let mut idat = Vec::new();
    let mut ended = false;
    while p + 12 <= bytes.len() {
        let len = u32::from_be_bytes(bytes[p..p + 4].try_into().unwrap()) as usize;
        let kind = &bytes[p + 4..p + 8];
        let end = p + 12 + len;
        if end > bytes.len() {
            return Err(format!(
                "PNG chunk {} runs past the end of the file (truncated?)",
                String::from_utf8_lossy(kind)
            ));
        }
        let body = &bytes[p + 8..p + 8 + len];
        let crc = u32::from_be_bytes(bytes[end - 4..end].try_into().unwrap());
        if crc32(&bytes[p + 4..p + 8 + len]) != crc {
            return Err(format!(
                "PNG chunk {} fails its CRC (damaged file)",
                String::from_utf8_lossy(kind)
            ));
        }
        match kind {
            b"IHDR" => {
                if len != 13 {
                    return Err("PNG: IHDR of wrong length".into());
                }
                let w = u32::from_be_bytes(body[0..4].try_into().unwrap()) as usize;
                let h = u32::from_be_bytes(body[4..8].try_into().unwrap()) as usize;
                let (depth, colour) = (body[8], body[9]);
                if body[10] != 0 || body[11] != 0 {
                    return Err("PNG: unknown compression or filter method".into());
                }
                if body[12] != 0 {
                    return Err("PNG is interlaced (Adam7): save it without interlacing".into());
                }
                if colour == 3 {
                    return Err(
                        "PNG uses a palette: save it as greyscale (or RGB), 8 or 16 bit".into(),
                    );
                }
                if !matches!(colour, 0 | 2 | 4 | 6) {
                    return Err(format!("PNG: unknown colour type {colour}"));
                }
                if depth != 8 && depth != 16 {
                    return Err(format!(
                        "PNG has {depth} bits per sample: only 8 and 16 bit are read"
                    ));
                }
                if w == 0 || h == 0 {
                    return Err("PNG has no pixels".into());
                }
                ihdr = Some((w, h, depth, colour));
            }
            b"IDAT" => idat.extend_from_slice(body),
            // a suggested palette is allowed in colour images (ISO 15948, 11.2.3); not in grey
            b"PLTE" => {
                if matches!(ihdr, Some((_, _, _, 0 | 4))) {
                    return Err("PNG: a palette in a greyscale image is not allowed".into());
                }
            }
            b"IEND" => {
                ended = true;
                break;
            }
            _ => {
                if kind[0] & 0x20 == 0 {
                    return Err(format!(
                        "PNG has an unknown critical chunk {}",
                        String::from_utf8_lossy(kind)
                    ));
                }
            }
        }
        p = end;
    }
    let (width, height, depth, colour) = ihdr.ok_or("PNG has no IHDR chunk")?;
    if !ended {
        return Err("PNG has no IEND chunk (truncated?)".into());
    }
    let channels = match colour {
        0 => 1,
        4 => 2,
        2 => 3,
        _ => 4,
    };
    let bpp = channels * depth as usize / 8; // bytes per pixel
    let stride = width * bpp;
    let raw = inflate::zlib(&idat).map_err(|e| format!("PNG image data: {e}"))?;
    if raw.len() != height * (stride + 1) {
        return Err(format!(
            "PNG image data holds {} bytes, expected {} for {width} × {height}",
            raw.len(),
            height * (stride + 1)
        ));
    }
    let mut prev = vec![0u8; stride];
    let mut cur = vec![0u8; stride];
    let mut samples = Vec::with_capacity(width * height * channels);
    for j in 0..height {
        let line = &raw[j * (stride + 1)..(j + 1) * (stride + 1)];
        let f = line[0];
        cur.copy_from_slice(&line[1..]);
        for i in 0..stride {
            let a = if i >= bpp { cur[i - bpp] as i16 } else { 0 };
            let b = prev[i] as i16;
            let c = if i >= bpp { prev[i - bpp] as i16 } else { 0 };
            let add = match f {
                0 => 0,
                1 => a,
                2 => b,
                3 => (a + b) / 2,
                4 => {
                    let p = a + b - c;
                    let (pa, pb, pc) = ((p - a).abs(), (p - b).abs(), (p - c).abs());
                    if pa <= pb && pa <= pc {
                        a
                    } else if pb <= pc {
                        b
                    } else {
                        c
                    }
                }
                _ => return Err(format!("PNG row {j}: unknown filter type {f}")),
            };
            cur[i] = cur[i].wrapping_add(add as u8);
        }
        if depth == 8 {
            samples.extend(cur.iter().map(|&x| x as u16));
        } else {
            // pairs by index (`as_chunks` needs Rust 1.88; the workspace's minimum is 1.87)
            samples
                .extend((0..stride / 2).map(|k| u16::from_be_bytes([cur[2 * k], cur[2 * k + 1]])));
        }
        std::mem::swap(&mut prev, &mut cur);
    }
    Ok(Image {
        width,
        height,
        channels,
        bit_depth: depth,
        samples,
    })
}
