//! Tests of the G3b image input (PNG, TIFF, GeoTIFF) and the vertical setting of the import.
//! Fixtures: `tests/data/g3b/`, written by `tools/g3b_fixtures.py` (values from `value`).

use super::{inflate, png, tiff};
use crate::import::{self, Format, Layout, Vertical};
use crate::world::{self, ImportRequest};
use std::path::{Path, PathBuf};

const W: usize = 64;
const H: usize = 32;

fn value(i: usize, j: usize, bits: u32) -> u32 {
    let v = (i * 977 + j * 131 + ((i * j) % 17) * 1000) % 65536;
    if bits == 8 {
        (v % 256) as u32
    } else {
        v as u32
    }
}

fn expected(bits: u32) -> Vec<f64> {
    (0..H)
        .flat_map(|j| (0..W).map(move |i| value(i, j, bits) as f64))
        .collect()
}

fn fixture(name: &str) -> Vec<u8> {
    let p = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("tests/data/g3b")
        .join(name);
    std::fs::read(&p).unwrap_or_else(|e| panic!("{}: {e}", p.display()))
}

pub(super) fn tmp(tag: &str) -> PathBuf {
    let d = std::env::temp_dir().join(format!("toyclim_g3b_{tag}_{}", std::process::id()));
    std::fs::remove_dir_all(&d).ok();
    std::fs::create_dir_all(&d).unwrap();
    d
}

fn root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..")
}

// ------------------------------------------------------------------ codecs

#[test]
fn inflate_stored_fixed_and_dynamic_blocks() {
    // stored block: "abc"
    let stored = [0x01, 0x03, 0x00, 0xfc, 0xff, b'a', b'b', b'c'];
    assert_eq!(inflate::inflate(&stored).unwrap(), b"abc");
    // zlib.compress(b"hello hello hello", 9): fixed Huffman with a back-reference
    let z = [
        0x78, 0xda, 0xcb, 0x48, 0xcd, 0xc9, 0xc9, 0x57, 0xc8, 0x40, 0x90, 0x00, 0x3a, 0x2e, 0x06,
        0x7d,
    ];
    assert_eq!(inflate::zlib(&z).unwrap(), b"hello hello hello");
    let mut bad = z;
    bad[15] ^= 1;
    assert!(inflate::zlib(&bad).unwrap_err().contains("Adler-32"));
    assert!(inflate::zlib(&z[..8]).is_err());
}

#[test]
fn png_every_filter_depth_and_colour_type() {
    for (name, bits) in [
        ("grey16.png", 16),
        ("grey8.png", 8),
        ("rgb8_grey.png", 8),
        ("greyalpha16.png", 16),
        ("grey8_pillow.png", 8),
        ("grey16_pillow.png", 16),
    ] {
        let img = png::decode(&fixture(name)).unwrap_or_else(|e| panic!("{name}: {e}"));
        assert_eq!(
            (img.width, img.height, img.bit_depth as u32),
            (W, H, bits),
            "{name}"
        );
        let g: Vec<f64> = img.grey().unwrap().iter().map(|&x| x as f64).collect();
        assert_eq!(g, expected(bits), "{name}");
    }
    let e = png::decode(&fixture("rgb8_colour.png"))
        .unwrap()
        .grey()
        .unwrap_err();
    assert!(e.contains("colour image") && e.contains("(7, 5)"), "{e}");
}

#[test]
fn png_damage_and_unsupported_kinds_are_refused() {
    let good = fixture("grey8.png");
    let mut crc = good.clone();
    crc[20] ^= 0x40; // inside IHDR
    assert!(png::decode(&crc).unwrap_err().contains("CRC"));
    let cut = &good[..good.len() - 20];
    assert!(png::decode(cut).is_err());
    assert!(png::decode(b"GIF89a").unwrap_err().contains("not a PNG"));
    // headers of other kinds: palette, 4 bit, interlaced
    let ihdr = |depth: u8, colour: u8, interlace: u8| {
        let mut b = b"\x89PNG\r\n\x1a\n".to_vec();
        let body = [0, 0, 0, 4, 0, 0, 0, 2, depth, colour, 0, 0, interlace];
        b.extend_from_slice(&13u32.to_be_bytes());
        let mut c = b"IHDR".to_vec();
        c.extend_from_slice(&body);
        b.extend_from_slice(&c);
        b.extend_from_slice(&png::crc32(&c).to_be_bytes());
        b
    };
    assert!(png::decode(&ihdr(8, 3, 0)).unwrap_err().contains("palette"));
    assert!(png::decode(&ihdr(4, 0, 0)).unwrap_err().contains("4 bits"));
    assert!(png::decode(&ihdr(8, 0, 1))
        .unwrap_err()
        .contains("interlaced"));
}

#[test]
fn tiff_codecs_predictors_tiles_bigtiff_big_endian() {
    let signed: Vec<f64> = expected(16).iter().map(|v| v - 32768.0).collect();
    let floats: Vec<f64> = expected(16)
        .iter()
        .map(|v| (v * 0.25 - 4000.0) as f32 as f64)
        .collect();
    for (name, want, sample) in [
        (
            "u16_lzw_pillow.tif",
            expected(16),
            tiff::Sample::Unsigned(16),
        ),
        (
            "u8_packbits_pillow.tif",
            expected(8),
            tiff::Sample::Unsigned(8),
        ),
        (
            "f32_deflate_pillow.tif",
            floats.clone(),
            tiff::Sample::Float(32),
        ),
        (
            "i16_deflate_pred2.tif",
            signed.clone(),
            tiff::Sample::Signed(16),
        ),
        (
            "f32_deflate_pred3_be.tif",
            floats.clone(),
            tiff::Sample::Float(32),
        ),
        ("f64_tiled_big.tif", floats.clone(), tiff::Sample::Float(64)),
        (
            "geo_i16_tiled_deflate.tif",
            signed.clone(),
            tiff::Sample::Signed(16),
        ),
    ] {
        let r = tiff::decode(&fixture(name)).unwrap_or_else(|e| panic!("{name}: {e}"));
        assert_eq!((r.width, r.height, r.sample), (W, H, sample), "{name}");
        assert_eq!(r.data, want, "{name}");
    }
}

// ------------------------------------------------------------------ GeoTIFF placement

/// A minimal little-endian, uncompressed, one-strip TIFF of i16 with optional geo tags (for the
/// placement cases); `keys` are (key, value) pairs of the GeoKeyDirectory.
pub(super) fn geotiff(
    w: usize,
    h: usize,
    data: &[i16],
    scale: Option<[f64; 3]>,
    tie: Option<[f64; 6]>,
    keys: &[(u16, u16)],
    extra: &[(u16, u16, Vec<u8>, u32)],
) -> Vec<u8> {
    let pix: Vec<u8> = data.iter().flat_map(|v| v.to_le_bytes()).collect();
    let mut tags: Vec<(u16, u16, Vec<u8>, u32)> = vec![
        (256, 4, (w as u32).to_le_bytes().to_vec(), 1),
        (257, 4, (h as u32).to_le_bytes().to_vec(), 1),
        (258, 3, 16u16.to_le_bytes().to_vec(), 1),
        (259, 3, 1u16.to_le_bytes().to_vec(), 1),
        (273, 4, 8u32.to_le_bytes().to_vec(), 1),
        (277, 3, 1u16.to_le_bytes().to_vec(), 1),
        (278, 4, (h as u32).to_le_bytes().to_vec(), 1),
        (279, 4, (pix.len() as u32).to_le_bytes().to_vec(), 1),
        (339, 3, 2u16.to_le_bytes().to_vec(), 1),
    ];
    if let Some(s) = scale {
        tags.push((
            33550,
            12,
            s.iter().flat_map(|x| x.to_le_bytes()).collect(),
            3,
        ));
    }
    if let Some(t) = tie {
        tags.push((
            33922,
            12,
            t.iter().flat_map(|x| x.to_le_bytes()).collect(),
            6,
        ));
    }
    if !keys.is_empty() {
        let mut d = vec![1u16, 1, 0, keys.len() as u16];
        for &(k, v) in keys {
            d.extend_from_slice(&[k, 0, 1, v]);
        }
        tags.push((
            34735,
            3,
            d.iter().flat_map(|x| x.to_le_bytes()).collect(),
            d.len() as u32,
        ));
    }
    for x in extra {
        tags.retain(|t| t.0 != x.0);
        tags.push(x.clone());
    }
    tags.sort_by_key(|t| t.0);
    let ifd_at = 8 + pix.len() + pix.len() % 2;
    let mut extra_at = ifd_at + 2 + 12 * tags.len() + 4;
    let mut out = b"II".to_vec();
    out.extend_from_slice(&42u16.to_le_bytes());
    out.extend_from_slice(&(ifd_at as u32).to_le_bytes());
    out.extend_from_slice(&pix);
    out.resize(ifd_at, 0);
    let mut tail = Vec::new();
    out.extend_from_slice(&(tags.len() as u16).to_le_bytes());
    for (tag, t, body, count) in &tags {
        out.extend_from_slice(&tag.to_le_bytes());
        out.extend_from_slice(&t.to_le_bytes());
        out.extend_from_slice(&count.to_le_bytes());
        if body.len() <= 4 {
            let mut b = body.clone();
            b.resize(4, 0);
            out.extend_from_slice(&b);
        } else {
            out.extend_from_slice(&(extra_at as u32).to_le_bytes());
            tail.extend_from_slice(body);
            extra_at += body.len();
        }
    }
    out.extend_from_slice(&0u32.to_le_bytes());
    out.extend_from_slice(&tail);
    out
}

/// A 2:1 map of i16 with value = 100·column − row (for checking the turn and flip).
fn ramp(w: usize, h: usize) -> Vec<i16> {
    (0..h)
        .flat_map(|j| (0..w).map(move |i| (100 * i) as i16 - j as i16))
        .collect()
}

fn import_bytes(
    tag: &str,
    bytes: &[u8],
    format: Format,
    layout: Layout,
    v: Vertical,
) -> Result<import::Imported, String> {
    let d = tmp(tag);
    let p = d.join("src.bin");
    std::fs::write(&p, bytes).unwrap();
    let r = import::read_with(&p, format, layout, &v);
    std::fs::remove_dir_all(&d).ok();
    r
}

pub(super) const GEOG: [(u16, u16); 3] = [(1024, 2), (1025, 1), (2054, 9102)];

#[test]
fn geotiff_places_itself() {
    let (w, h) = (36, 18);
    let data = ramp(w, h);
    // north-up, 180° W at column 0, cells as areas: column c goes to (c + 18) mod 36
    let b = geotiff(
        w,
        h,
        &data,
        Some([10.0, 10.0, 0.0]),
        Some([0.0, 0.0, 0.0, -180.0, 90.0, 0.0]),
        &GEOG,
        &[],
    );
    let r = import_bytes(
        "gt1",
        &b,
        Format::Auto,
        Layout::default(),
        Vertical::default(),
    )
    .unwrap();
    assert_eq!(r.format, Format::GeoTiff);
    assert_eq!(
        r.layout,
        Layout {
            south_first: false,
            lon0: -180.0
        }
    );
    let hm = &r.heightmap;
    assert_eq!(hm.data[0], data[18] as f32); // 0° E came from source column 18
    assert_eq!(hm.data[w + 20], data[w + 2] as f32);
    // the same with PixelIsPoint: the tiepoint names the first pixel's centre
    let pt = [(1024, 2), (1025, 2), (2054, 9102)];
    let b = geotiff(
        w,
        h,
        &data,
        Some([10.0, 10.0, 0.0]),
        Some([0.0, 0.0, 0.0, -175.0, 85.0, 0.0]),
        &pt,
        &[],
    );
    let r2 = import_bytes(
        "gt2",
        &b,
        Format::GeoTiff,
        Layout::default(),
        Vertical::default(),
    )
    .unwrap();
    assert_eq!(r2.heightmap, r.heightmap);
    // south-up (negative y scale, first row at 90° S): flipped
    let b = geotiff(
        w,
        h,
        &data,
        Some([10.0, -10.0, 0.0]),
        Some([0.0, 0.0, 0.0, 0.0, -90.0, 0.0]),
        &GEOG,
        &[],
    );
    let r3 = import_bytes(
        "gt3",
        &b,
        Format::GeoTiff,
        Layout::default(),
        Vertical::default(),
    )
    .unwrap();
    assert!(r3.layout.south_first);
    assert_eq!(r3.heightmap.data[0], data[(h - 1) * w] as f32);
    // vertical unit foot
    let ft = [(1024, 2), (1025, 1), (4099, 9002)];
    let b = geotiff(
        w,
        h,
        &data,
        Some([10.0, 10.0, 0.0]),
        Some([0.0, 0.0, 0.0, 0.0, 90.0, 0.0]),
        &ft,
        &[],
    );
    let r4 = import_bytes(
        "gt4",
        &b,
        Format::GeoTiff,
        Layout::default(),
        Vertical::default(),
    )
    .unwrap();
    assert_eq!(r4.heightmap.data[5], (data[5] as f64 * 0.3048) as f32);
    assert_eq!(r4.vertical.scale_from, "vertical unit");
}

#[test]
fn geotiff_wrong_projection_or_extent_is_refused_clearly() {
    let (w, h) = (36, 18);
    let data = ramp(w, h);
    let s = Some([10.0, 10.0, 0.0]);
    let t = Some([0.0, 0.0, 0.0, -180.0, 90.0, 0.0]);
    let err = |b: Vec<u8>, l: Layout| {
        import_bytes("gte", &b, Format::GeoTiff, l, Vertical::default()).unwrap_err()
    };
    let e = err(
        geotiff(w, h, &data, s, t, &[(1024, 1), (3072, 32633)], &[]),
        Layout::default(),
    );
    assert!(
        e.contains("projected") && e.contains("32633") && e.contains("gdalwarp"),
        "{e}"
    );
    let e = err(
        geotiff(w, h, &data, s, t, &[(1024, 3)], &[]),
        Layout::default(),
    );
    assert!(e.contains("geocentric"), "{e}");
    let e = err(
        geotiff(w, h, &data, s, t, &[(1024, 2), (2054, 9101)], &[]),
        Layout::default(),
    );
    assert!(e.contains("angular unit 9101"), "{e}");
    // a regional raster
    let e = err(
        geotiff(w, h, &data, Some([1.0, 1.0, 0.0]), t, &GEOG, &[]),
        Layout::default(),
    );
    assert!(e.contains("whole globe"), "{e}");
    // grid-registered: 37 × 19 points at 10°
    let e = err(
        geotiff(
            37,
            19,
            &vec![0; 37 * 19],
            s,
            Some([0.0, 0.0, 0.0, -180.0, 90.0, 0.0]),
            &[(1024, 2), (1025, 2)],
            &[],
        ),
        Layout::default(),
    );
    assert!(e.contains("grid-registered"), "{e}");
    // first row not at a pole
    let e = err(
        geotiff(
            w,
            h,
            &data,
            s,
            Some([0.0, 0.0, 0.0, -180.0, 80.0, 0.0]),
            &GEOG,
            &[],
        ),
        Layout::default(),
    );
    assert!(e.contains("latitude 80"), "{e}");
    // no georeference given as geotiff
    let e = err(
        geotiff(w, h, &data, None, None, &[], &[]),
        Layout::default(),
    );
    assert!(e.contains("no georeference"), "{e}");
    // a layout with a GeoTIFF
    let e = err(
        geotiff(w, h, &data, s, t, &GEOG, &[]),
        Layout {
            south_first: true,
            lon0: 0.0,
        },
    );
    assert!(e.contains("places itself"), "{e}");
    // nodata present
    let mut d2 = data.clone();
    d2[7] = -32768;
    let nd = (42113u16, 2u16, b"-32768\0".to_vec(), 7u32);
    let e = err(geotiff(w, h, &d2, s, t, &GEOG, &[nd]), Layout::default());
    assert!(e.contains("1 pixels hold the nodata value -32768"), "{e}");
    // two bands, an unsupported compression (tags overridden)
    let spp = (277u16, 3u16, 2u16.to_le_bytes().to_vec(), 1u32);
    let e = err(geotiff(w, h, &data, s, t, &GEOG, &[spp]), Layout::default());
    assert!(e.contains("2 samples per pixel"), "{e}");
    let jpeg = (259u16, 3u16, 7u16.to_le_bytes().to_vec(), 1u32);
    let e = err(
        geotiff(w, h, &data, s, t, &GEOG, &[jpeg]),
        Layout::default(),
    );
    assert!(e.contains("compression 7 (JPEG)"), "{e}");
}

// ------------------------------------------------------------------ the import

/// A 2:1 grey PNG of `w` × `h` (8 or 16 bit), written uncompressed (stored deflate blocks).
pub(super) fn grey_png(w: usize, h: usize, bits: u8, v: &[u16]) -> Vec<u8> {
    let mut raw = Vec::new();
    for j in 0..h {
        raw.push(0u8);
        for &x in &v[j * w..(j + 1) * w] {
            if bits == 16 {
                raw.extend_from_slice(&x.to_be_bytes());
            } else {
                raw.push(x as u8);
            }
        }
    }
    let mut z = vec![0x78, 0x01];
    let blocks: Vec<&[u8]> = raw.chunks(65535).collect();
    for (k, c) in blocks.iter().enumerate() {
        z.push((k + 1 == blocks.len()) as u8);
        z.extend_from_slice(&(c.len() as u16).to_le_bytes());
        z.extend_from_slice(&(!(c.len() as u16)).to_le_bytes());
        z.extend_from_slice(c);
    }
    z.extend_from_slice(&inflate::adler32(&raw).to_be_bytes());
    let chunk = |kind: &[u8], body: &[u8], out: &mut Vec<u8>| {
        out.extend_from_slice(&(body.len() as u32).to_be_bytes());
        let mut c = kind.to_vec();
        c.extend_from_slice(body);
        out.extend_from_slice(&c);
        out.extend_from_slice(&png::crc32(&c).to_be_bytes());
    };
    let mut out = b"\x89PNG\r\n\x1a\n".to_vec();
    let mut ihdr = (w as u32).to_be_bytes().to_vec();
    ihdr.extend_from_slice(&(h as u32).to_be_bytes());
    ihdr.extend_from_slice(&[bits, 0, 0, 0, 0]);
    chunk(b"IHDR", &ihdr, &mut out);
    chunk(b"IDAT", &z, &mut out);
    chunk(b"IEND", &[], &mut out);
    out
}

/// A painted world in grey levels, 180 × 90: a flat sea at level 0 (about 70 % of the area)
/// and two continents rising to 200 and 255.
fn painted_grey() -> Vec<u16> {
    let (w, h) = (180, 90);
    let mut v = vec![0u16; w * h];
    for j in 0..h {
        let lat = 90.0 - (j as f64 + 0.5) * 2.0;
        for i in 0..w {
            let lon = (i as f64 + 0.5) * 2.0;
            let c1 = ((lat - 30.0) / 30.0).powi(2) + ((lon - 60.0) / 50.0).powi(2);
            let c2 = ((lat + 20.0) / 35.0).powi(2) + ((lon - 250.0) / 40.0).powi(2);
            if c1 < 1.0 {
                v[j * w + i] = 1 + (199.0 * (1.0 - c1)) as u16;
            } else if c2 < 1.0 {
                v[j * w + i] = 1 + (254.0 * (1.0 - c2)) as u16;
            }
        }
    }
    v
}

fn weighted_means(h: &[f32], nlat: usize, nlon: usize) -> (f64, f64, f64) {
    let (mut tw, mut lw, mut lh, mut ow, mut od) = (0.0, 0.0, 0.0, 0.0, 0.0);
    for j in 0..nlat {
        let w = (90.0 - (j as f64 + 0.5) * 180.0 / nlat as f64)
            .to_radians()
            .cos();
        for &x in &h[j * nlon..(j + 1) * nlon] {
            let x = x as f64;
            tw += w;
            if x > 0.0 {
                lw += w;
                lh += w * x;
            } else if x < 0.0 {
                ow += w;
                od -= w * x;
            }
        }
    }
    (lw / tw, lh / lw.max(1e-300), od / ow.max(1e-300))
}

#[test]
fn png_vertical_given_is_exact() {
    let v = painted_grey();
    let b = grey_png(180, 90, 16, &v);
    let given = Vertical {
        scale: Some(20.0),
        sea_level: Some(0.0),
        land_fraction: None,
    };
    let r = import_bytes("pv1", &b, Format::Auto, Layout::default(), given).unwrap();
    assert_eq!(r.format, Format::Png);
    let want: Vec<f32> = v.iter().map(|&x| (x as f64 * 20.0) as f32).collect();
    assert_eq!(r.heightmap.data, want);
    assert_eq!(
        (
            r.vertical.sea_level_from.as_str(),
            r.vertical.scale_from.as_str()
        ),
        ("given", "given")
    );
    // sea level and land fraction together are refused
    let both = Vertical {
        scale: None,
        sea_level: Some(3.0),
        land_fraction: Some(0.3),
    };
    assert!(
        import_bytes("pv2", &b, Format::Png, Layout::default(), both)
            .unwrap_err()
            .contains("not both")
    );
}

#[test]
fn png_vertical_estimated_from_earth() {
    // flat sea: the lowest level covers ~70 % → sea level 0; land scaled to Earth's mean height
    let v = painted_grey();
    let b = grey_png(180, 90, 8, &v);
    let r = import_bytes(
        "pe1",
        &b,
        Format::Png,
        Layout::default(),
        Vertical::default(),
    )
    .unwrap();
    assert_eq!(r.vertical.sea_level, 0.0);
    assert_eq!(r.vertical.sea_level_from, "flat sea at the lowest level");
    let (land, mean_land, _) = weighted_means(&r.heightmap.data, 90, 180);
    assert!(
        (mean_land - import::EARTH_MEAN_LAND_M).abs() < 1e-3,
        "{mean_land}"
    );
    assert!(r.heightmap.data.iter().all(|&x| x >= 0.0));
    // a smooth map with no flat sea → Earth's land fraction and both scales
    let smooth: Vec<u16> = (0..90)
        .flat_map(|j| {
            (0..180).map(move |i| {
                (30000.0 + 20000.0 * ((i as f64) * 0.07).sin() * ((j as f64) * 0.11).cos()) as u16
            })
        })
        .collect();
    let b = grey_png(180, 90, 16, &smooth);
    let r = import_bytes(
        "pe2",
        &b,
        Format::Png,
        Layout::default(),
        Vertical::default(),
    )
    .unwrap();
    assert_eq!(r.vertical.sea_level_from, "Earth's land fraction");
    let (land2, ml, mo) = weighted_means(&r.heightmap.data, 90, 180);
    assert!(
        (land2 - import::EARTH_LAND_FRACTION).abs() < 0.005,
        "{land2}"
    );
    assert!(
        (ml - import::EARTH_MEAN_LAND_M).abs() < 1e-2
            && (mo - import::EARTH_MEAN_OCEAN_DEPTH_M).abs() < 1e-1,
        "{ml} {mo}"
    );
    // a target land fraction
    let lf = Vertical {
        scale: Some(0.5),
        sea_level: None,
        land_fraction: Some(0.4),
    };
    let r = import_bytes("pe3", &b, Format::Png, Layout::default(), lf).unwrap();
    let (land3, _, _) = weighted_means(&r.heightmap.data, 90, 180);
    assert!((land3 - 0.4).abs() < 0.005, "{land3}");
    let _ = land;
}

#[test]
fn png_wrong_shape_is_refused() {
    let b = grey_png(100, 60, 8, &vec![5; 6000]);
    let e = import_bytes(
        "ps",
        &b,
        Format::Png,
        Layout::default(),
        Vertical::default(),
    )
    .unwrap_err();
    assert!(e.contains("100 × 60") && e.contains("twice as wide"), "{e}");
}

/// Row 7 for the image formats: the world made from a PNG (and from a GeoTIFF) gives at T21 the
/// land fraction and orography that `geography.rs` gives for the same heights as `.npy`,
/// bitwise; the import is deterministic (byte-identical files on a second run).
#[test]
fn image_worlds_match_geography_and_are_deterministic() {
    use toyclim_core::surface::geography;
    use toyclim_core::Transform;
    let d = tmp("row7");
    let v = painted_grey();
    let png_path = d.join("painted.png");
    std::fs::write(&png_path, grey_png(180, 90, 16, &v)).unwrap();
    let req = |name: &str, source: &Path, vertical: Vertical| ImportRequest {
        name: name.into(),
        source: source.to_path_buf(),
        format: Format::Auto,
        layout: Layout::default(),
        vertical,
        template: root().join("cases/worlds/testworld_t21.toml"),
        worlds_dir: d.join("worlds"),
        force: true,
    };
    let w1 = world::import_world(&req("painted", &png_path, Vertical::default())).unwrap();
    let first: Vec<Vec<u8>> = [&w1.heightmap, &w1.json, &w1.case]
        .iter()
        .map(|p| std::fs::read(p).unwrap())
        .collect();
    let w2 = world::import_world(&req("painted", &png_path, Vertical::default())).unwrap();
    let second: Vec<Vec<u8>> = [&w2.heightmap, &w2.json, &w2.case]
        .iter()
        .map(|p| std::fs::read(p).unwrap())
        .collect();
    assert_eq!(first, second);
    // the same heights written as npy by hand
    let rep = import::estimate_vertical(
        &v.iter().map(|&x| x as f64).collect::<Vec<_>>(),
        90,
        180,
        true,
        1.0,
        &Vertical::default(),
    )
    .unwrap();
    let h = import::apply_vertical(&v.iter().map(|&x| x as f64).collect::<Vec<_>>(), &rep);
    let npy = d.join("painted.npy");
    toyclim_core::io::npy::write(&npy, &h, &[90, 180]).unwrap();
    let tr = Transform::new(21, 6.371e6);
    let geo = |p: &Path| {
        let (h, nlat, nlon) = toyclim_core::io::heightmap::read(p).unwrap();
        let g = geography::from_heightmap(&tr, 9.81, &h, nlat, nlon, 0.1);
        (
            g.land_fraction
                .iter()
                .map(|x| x.to_bits())
                .collect::<Vec<_>>(),
            g.phis.iter().map(|&x| x.to_bits()).collect::<Vec<_>>(),
        )
    };
    assert_eq!(geo(&w1.heightmap), geo(&npy));
    let json: serde_json::Value = serde_json::from_slice(&first[1]).unwrap();
    assert_eq!(json["source"]["format"], "png");
    assert_eq!(
        json["vertical"]["sea_level_from"],
        "flat sea at the lowest level"
    );
    // a GeoTIFF of the same heights (rounded to whole metres as i16), 180° W at column 0
    let hi: Vec<i16> = h.iter().map(|&x| x.round() as i16).collect();
    let mut turned = vec![0i16; hi.len()];
    for j in 0..90 {
        for i in 0..180 {
            turned[j * 180 + (i + 90) % 180] = hi[j * 180 + i]; // source column c ↔ model column c + 90
        }
    }
    let gt = d.join("painted.tif");
    std::fs::write(
        &gt,
        geotiff(
            180,
            90,
            &turned,
            Some([2.0, 2.0, 0.0]),
            Some([0.0, 0.0, 0.0, -180.0, 90.0, 0.0]),
            &GEOG,
            &[],
        ),
    )
    .unwrap();
    let w3 = world::import_world(&req("painted_gt", &gt, Vertical::default())).unwrap();
    let hn = d.join("painted_i16.npy");
    toyclim_core::io::npy::write(
        &hn,
        &hi.iter().map(|&x| x as f32).collect::<Vec<_>>(),
        &[90, 180],
    )
    .unwrap();
    assert_eq!(geo(&w3.heightmap), geo(&hn));
    std::fs::remove_dir_all(&d).ok();
}

/// A real GDAL-written GeoTIFF (NOAA's ETOPO 2022, 60″, Deflate with the floating-point
/// predictor, 256-pixel tiles, nodata tag): read, placed (column 0 at 180° W) and close to
/// ETOPO5. Needs `tools/fetch_reference.py --only etopo2022_60s` and `etopo5` (ignored: data
/// not in git, about 40 s and 3 GB).
#[test]
#[ignore]
fn etopo2022_geotiff_reads_and_agrees_with_etopo5() {
    let p = root().join("reference/raw/etopo2022_60s/ETOPO_2022_v1_60s_N90W180_surface.tif");
    let e5 = root().join("reference/derived/earth_heightmap.npy");
    if !p.exists() || !e5.exists() {
        eprintln!("skipped: {} or {} missing", p.display(), e5.display());
        return;
    }
    let r = import::read_with(&p, Format::Auto, Layout::default(), &Vertical::default()).unwrap();
    assert_eq!(r.format, Format::GeoTiff);
    assert_eq!(
        r.layout,
        Layout {
            south_first: false,
            lon0: -180.0
        }
    );
    let h = &r.heightmap;
    assert_eq!((h.nlat, h.nlon), (10800, 21600));
    let hy = import::hypsometry(h);
    assert!(
        (hy.land_fraction - 0.2909).abs() < 1e-3,
        "{}",
        hy.land_fraction
    );
    // 5 × 5 block means against ETOPO5: same coasts in at least 98 % of the cells
    let (e, nlat, nlon) = toyclim_core::io::heightmap::read(&e5).unwrap();
    assert_eq!((nlat, nlon), (2160, 4320));
    let mut same = 0usize;
    for j in 0..nlat {
        for i in 0..nlon {
            let mut s = 0.0f64;
            for dj in 0..5 {
                for di in 0..5 {
                    s += h.data[(5 * j + dj) * h.nlon + 5 * i + di] as f64;
                }
            }
            same += ((s / 25.0 > 0.0) == (e[j * nlon + i] > 0.0)) as usize;
        }
    }
    let f = same as f64 / (nlat * nlon) as f64;
    eprintln!(
        "ETOPO 2022 land fraction {:.4}; coast agreement with ETOPO5 {f:.4}",
        hy.land_fraction
    );
    assert!(f > 0.98, "{f}");
}

// ------------------------------------------------------------------ review findings (2026-12-18)

#[test]
fn packbits_repeat_and_literal_runs() {
    // -2 → three copies of 7; 2 → three literal bytes; -128 is a no-op
    let out = tiff::packbits(&[0xfe, 7, 0x80, 0x02, 1, 2, 3, 0x81, 9], 134).unwrap();
    let mut want = vec![7u8, 7, 7, 1, 2, 3];
    want.extend(std::iter::repeat_n(9u8, 128));
    assert_eq!(out, want);
}

#[test]
fn explicit_tiff_is_not_promoted_and_given_scale_is_kept_with_feet() {
    let (w, h) = (36, 18);
    let data: Vec<i16> = (0..w * h).map(|k| (k % 50) as i16).collect();
    // stray tags of a projected system: --format tiff reads it as a plain TIFF
    let b = geotiff(
        w,
        h,
        &data,
        Some([10.0, 10.0, 0.0]),
        Some([0.0; 6]),
        &[(1024, 1)],
        &[],
    );
    let r = import_bytes(
        "pt",
        &b,
        Format::Tiff,
        Layout::default(),
        Vertical::default(),
    )
    .unwrap();
    assert_eq!(r.format, Format::Tiff);
    // auto reads the georeference and refuses the projection
    let e = import_bytes(
        "pa",
        &b,
        Format::Auto,
        Layout::default(),
        Vertical::default(),
    )
    .unwrap_err();
    assert!(e.contains("projected"), "{e}");
    // feet: a given scale is metres per stored unit, used as given
    let ft = [(1024, 2), (1025, 1), (4099, 9002)];
    let b = geotiff(
        w,
        h,
        &data,
        Some([10.0, 10.0, 0.0]),
        Some([0.0, 0.0, 0.0, 0.0, 90.0, 0.0]),
        &ft,
        &[],
    );
    let v = Vertical {
        scale: Some(0.3048),
        sea_level: None,
        land_fraction: None,
    };
    let r = import_bytes("pf", &b, Format::GeoTiff, Layout::default(), v).unwrap();
    assert_eq!(r.heightmap.data[7], (7.0 * 0.3048) as f32);
}

#[test]
fn tiff_header_damage_palette_and_inverted_grey_are_refused() {
    let (w, h) = (36, 18);
    let data = ramp(w, h);
    let s = Some([10.0, 10.0, 0.0]);
    let t = Some([0.0, 0.0, 0.0, -180.0, 90.0, 0.0]);
    // an absurd width: refused before any allocation
    let huge = (256u16, 4u16, u32::MAX.to_le_bytes().to_vec(), 1u32);
    let e = tiff::decode(&geotiff(w, h, &data, s, t, &GEOG, &[huge])).unwrap_err();
    assert!(e.contains("are not read"), "{e}");
    // a tag whose values run past the end
    let long = (33550u16, 12u16, vec![0u8; 8], 1_000_000u32);
    let mut b = geotiff(w, h, &data, s, t, &GEOG, &[long]);
    b.truncate(b.len() - 8);
    assert!(tiff::decode(&b).is_err());
    let pal = (262u16, 3u16, 3u16.to_le_bytes().to_vec(), 1u32);
    let e = tiff::decode(&geotiff(w, h, &data, s, t, &GEOG, &[pal])).unwrap_err();
    assert!(e.contains("palette"), "{e}");
    let inv = (262u16, 3u16, 0u16.to_le_bytes().to_vec(), 1u32);
    let e = tiff::decode(&geotiff(w, h, &data, s, t, &GEOG, &[inv])).unwrap_err();
    assert!(e.contains("WhiteIsZero"), "{e}");
    // a wrong shape is refused before the pixels are decoded (the check sees no data)
    let mut seen = None;
    let _ = tiff::decode_checked(&geotiff(w, h, &data, s, t, &GEOG, &[]), |r| {
        seen = Some(r.data.len());
        Err("stop".into())
    });
    assert_eq!(seen, Some(0));
}

#[test]
fn png_suggested_palette_is_allowed_in_colour_only() {
    // insert a PLTE chunk after IHDR of the RGB fixture: still decodes
    let good = fixture("rgb8_grey.png");
    let plte = |bytes: &[u8]| {
        let mut out = bytes[..33].to_vec(); // signature (8) + IHDR chunk (25)
        let mut c = b"PLTE".to_vec();
        c.extend_from_slice(&[0, 0, 0, 255, 255, 255]);
        out.extend_from_slice(&6u32.to_be_bytes());
        out.extend_from_slice(&c);
        out.extend_from_slice(&png::crc32(&c).to_be_bytes());
        out.extend_from_slice(&bytes[33..]);
        out
    };
    let img = png::decode(&plte(&good)).unwrap();
    assert_eq!(img.grey().unwrap().len(), W * H);
    let e = png::decode(&plte(&fixture("grey8.png"))).unwrap_err();
    assert!(e.contains("palette in a greyscale"), "{e}");
}
