#!/usr/bin/env python3
"""A minimal GeoTIFF writer: uncompressed, single band, geographic (longitude/latitude) grid on a
sphere of the planet's radius (P8 guide step 7; no dependency beyond numpy).

    write_geotiff(path, array, radius_m, lon_left=0.0, lat_top=90.0, dlon=None, dlat=None,
                  nodata=None, description="", planet="Earth")

- `array` [row][col], row 0 at the north edge (`lat_top`), column 0 at `lon_left`; pixels are areas
  (GeoTIFF RasterPixelIsArea), dlon × dlat degrees each (default: the whole sphere).
- Data types: uint8, int8, uint16, int16, int32, uint32, float32, float64 (TIFF SampleFormat 1/2/3).
- The coordinate system is user-defined (GeoTIFF 1.0 code 32767): a sphere of semi-major = semi-minor
  = `radius_m`, Greenwich prime meridian, degrees. For Earth this is the model's sphere
  (6 371 220 m), not WGS84: the model has no ellipsoid. Other planets get their own radius.
- `description` goes into the TIFF ImageDescription (the product label: statistical downscaling or
  model output); `nodata` into the GDAL_NODATA tag (42113).

Tags written (TIFF 6.0 and GeoTIFF 1.0, from the specifications as known to me, checked by reading
the files back with GDAL through rasterio in tools/test_geotiff.py): ImageWidth 256, ImageLength 257,
BitsPerSample 258, Compression 259 (1), Photometric 262 (1, min-is-black), ImageDescription 270,
StripOffsets 273, SamplesPerPixel 277 (1), RowsPerStrip 278, StripByteCounts 279, PlanarConfig 284
(1), SampleFormat 339, ModelPixelScale 33550, ModelTiepoint 33922, GeoKeyDirectory 34735,
GeoDoubleParams 34736, GeoAsciiParams 34737, GDAL_NODATA 42113. Classic TIFF (files < 4 GiB).
"""
import pathlib
import struct

import numpy as np

_DTYPES = {  # numpy dtype -> (BitsPerSample, SampleFormat)
    np.dtype(np.uint8): (8, 1), np.dtype(np.int8): (8, 2), np.dtype(np.uint16): (16, 1),
    np.dtype(np.int16): (16, 2), np.dtype(np.int32): (32, 2), np.dtype(np.uint32): (32, 1),
    np.dtype(np.float32): (32, 3), np.dtype(np.float64): (64, 3),
}
SHORT, LONG, ASCII, DOUBLE = 3, 4, 2, 12
_SIZE = {SHORT: 2, LONG: 4, ASCII: 1, DOUBLE: 8}
_FMT = {SHORT: "H", LONG: "I", DOUBLE: "d"}


def geokeys(radius_m, planet):
    """GeoKeyDirectory, GeoDoubleParams and GeoAsciiParams of a geographic CRS on a sphere."""
    gcs = f"{planet} sphere, radius {radius_m:.1f} m|"
    cit = f"Geographic, {planet} sphere radius {radius_m:.1f} m (toyclim)|"
    ascii_params = cit + gcs
    keys = [  # (key, location tag, count, value or offset)
        (1024, 0, 1, 2),        # GTModelTypeGeoKey: geographic
        (1025, 0, 1, 1),        # GTRasterTypeGeoKey: pixel is area
        (1026, 34737, len(cit), 0),              # GTCitationGeoKey
        (2048, 0, 1, 32767),    # GeographicTypeGeoKey: user-defined
        (2049, 34737, len(gcs), len(cit)),      # GeogCitationGeoKey
        (2050, 0, 1, 32767),    # GeogGeodeticDatumGeoKey: user-defined
        (2051, 0, 1, 8901),     # GeogPrimeMeridianGeoKey: Greenwich
        (2054, 0, 1, 9102),     # GeogAngularUnitsGeoKey: degree
        (2056, 0, 1, 32767),    # GeogEllipsoidGeoKey: user-defined
        (2057, 34736, 1, 0),    # GeogSemiMajorAxisGeoKey
        (2058, 34736, 1, 1),    # GeogSemiMinorAxisGeoKey
    ]
    directory = [1, 1, 0, len(keys)]
    for k in keys:
        directory += list(k)
    return directory, [float(radius_m), float(radius_m)], ascii_params


def write_geotiff(path, array, radius_m, lon_left=0.0, lat_top=90.0, dlon=None, dlat=None,
                  nodata=None, description="", planet="Earth"):
    a = np.ascontiguousarray(array)
    if a.ndim != 2:
        raise ValueError("single band: a 2-D array")
    if a.dtype not in _DTYPES:
        raise ValueError(f"dtype {a.dtype} not supported")
    a = a.astype(a.dtype.newbyteorder("<"), copy=False)
    h, w = a.shape
    dlon = 360.0 / w if dlon is None else float(dlon)
    dlat = 180.0 / h if dlat is None else float(dlat)
    bits, fmt = _DTYPES[a.dtype]
    row_bytes = w * a.dtype.itemsize
    rows_per_strip = max(1, min(h, (1 << 20) // max(row_bytes, 1)))
    nstrip = (h + rows_per_strip - 1) // rows_per_strip
    gkd, gdp, gap = geokeys(radius_m, planet)
    entries = {
        256: (LONG, [w]), 257: (LONG, [h]), 258: (SHORT, [bits]), 259: (SHORT, [1]), 262: (SHORT, [1]),
        277: (SHORT, [1]), 278: (LONG, [rows_per_strip]), 284: (SHORT, [1]), 339: (SHORT, [fmt]),
        33550: (DOUBLE, [dlon, dlat, 0.0]), 33922: (DOUBLE, [0.0, 0.0, 0.0, float(lon_left), float(lat_top), 0.0]),
        34735: (SHORT, gkd), 34736: (DOUBLE, gdp), 34737: (ASCII, gap.encode("ascii") + b"\0"),
        273: (LONG, [0] * nstrip), 279: (LONG, [min(rows_per_strip, h - s * rows_per_strip) * row_bytes for s in range(nstrip)]),
    }
    if description:
        entries[270] = (ASCII, description.encode("utf-8") + b"\0")
    if nodata is not None:
        entries[42113] = (ASCII, (repr(float(nodata)) if np.isnan(nodata) else f"{nodata:g}").encode("ascii") + b"\0")
    tags = sorted(entries)
    # layout: header (8) | IFD | out-of-line values | image strips
    ifd_size = 2 + 12 * len(tags) + 4
    extra = bytearray()
    extra_base = 8 + ifd_size

    def payload(t):
        typ, vals = entries[t]
        if typ == ASCII:
            return typ, len(vals), bytes(vals)
        return typ, len(vals), struct.pack("<" + _FMT[typ] * len(vals), *vals)

    # first pass to place the image after the out-of-line values (strip offsets depend on it)
    sizes = {t: payload(t) for t in tags}
    extra_len = sum((len(p) + (len(p) & 1)) for (_, _, p) in sizes.values() if len(p) > 4)
    image_base = extra_base + extra_len
    image_base += image_base & 1
    entries[273] = (LONG, [image_base + s * rows_per_strip * row_bytes for s in range(nstrip)])
    ifd = bytearray(struct.pack("<H", len(tags)))
    for t in tags:
        typ, count, p = payload(t)
        if len(p) <= 4:
            ifd += struct.pack("<HHI", t, typ, count) + p.ljust(4, b"\0")
        else:
            ifd += struct.pack("<HHII", t, typ, count, extra_base + len(extra))
            extra += p
            if len(extra) & 1:
                extra += b"\0"
    ifd += struct.pack("<I", 0)
    assert len(ifd) == ifd_size and extra_base + len(extra) <= image_base
    with open(path, "wb") as f:
        f.write(b"II*\0" + struct.pack("<I", 8))
        f.write(ifd)
        f.write(extra)
        f.write(b"\0" * (image_base - extra_base - len(extra)))
        for r0 in range(0, h, 256):
            f.write(a[r0:r0 + 256].tobytes())
    return pathlib.Path(path)
