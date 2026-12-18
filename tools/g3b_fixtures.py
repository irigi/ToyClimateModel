#!/usr/bin/env python3
"""Small PNG and TIFF files for the tests of the G3b image readers (P10).

    .venv/bin/python -I tools/g3b_fixtures.py

Writes `crates/toyclim-terrain/tests/data/g3b/`. The pixel values follow `value(i, j, bits)`,
which the Rust tests (`crates/toyclim-terrain/src/edit/tests.rs`) compute the same way. The PNGs
are written here with zlib (every row filter in turn) and once by Pillow; the TIFFs once by
Pillow's libtiff (LZW, Deflate, PackBits) and otherwise by the small writer below (Deflate with
predictors 2 and 3, tiles, BigTIFF, big-endian). Deterministic: the same files on every run.
"""
import pathlib
import struct
import zlib

import numpy as np
from PIL import Image

OUT = pathlib.Path(__file__).resolve().parent.parent / "crates/toyclim-terrain/tests/data/g3b"
W, H = 64, 32


def value(i, j, bits):
    v = (i * 977 + j * 131 + ((i * j) % 17) * 1000) % 65536
    return v % 256 if bits == 8 else v


def grid(bits, dtype):
    return np.array([[value(i, j, bits) for i in range(W)] for j in range(H)], dtype=dtype)


def signed():
    return grid(16, np.int64).astype(np.int64) - 32768


def floats():
    return (grid(16, np.float64) * 0.25 - 4000.0).astype(np.float32)


# ------------------------------------------------------------------ PNG

def png_chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def png(path, rows, bits, colour, channels):
    """rows: (H, W*channels) array of samples."""
    bpp = channels * bits // 8
    raw = b""
    prev = bytes(W * bpp)
    for j, r in enumerate(rows):
        line = r.astype(">u2").tobytes() if bits == 16 else r.astype(np.uint8).tobytes()
        f = j % 5
        out = bytearray()
        for x in range(len(line)):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if f == 0:
                p = 0
            elif f == 1:
                p = a
            elif f == 2:
                p = b
            elif f == 3:
                p = (a + b) // 2
            else:
                q = a + b - c
                pa, pb, pc = abs(q - a), abs(q - b), abs(q - c)
                p = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
            out.append((line[x] - p) % 256)
        raw += bytes([f]) + bytes(out)
        prev = line
    ihdr = struct.pack(">IIBBBBB", W, H, bits, colour, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr)
    z = zlib.compress(raw, 9)
    # two IDAT chunks (the reader must join them) and an ancillary chunk
    data += png_chunk(b"tEXt", b"Comment\x00g3b fixture")
    data += png_chunk(b"IDAT", z[: len(z) // 2]) + png_chunk(b"IDAT", z[len(z) // 2:])
    data += png_chunk(b"IEND", b"")
    path.write_bytes(data)


# ------------------------------------------------------------------ TIFF writer

TYPES = {"H": 3, "I": 4, "d": 12, "Q": 16, "B": 1, "s": 2}


def tiff(path, arr, *, compression=1, predictor=1, tile=None, big=False, be=False, geo=None):
    """A one-band TIFF; geo = dict(scale=(dx, dy, 0), tie=(i, j, 0, lon, lat, 0), keys=[...])."""
    e = ">" if be else "<"
    h, w = arr.shape
    dt = arr.dtype
    bits = dt.itemsize * 8
    fmt = 3 if dt.kind == "f" else (2 if dt.kind == "i" else 1)
    cw, ch = tile if tile else (w, 8)
    chunks = []
    for cj in range(0, h, ch):
        for ci in range(0, w, cw):
            if tile:
                block = np.zeros((ch, cw), dtype=dt)
                part = arr[cj:cj + ch, ci:ci + cw]
                block[: part.shape[0], : part.shape[1]] = part
            else:
                block = arr[cj:cj + ch, :]
            if predictor == 2:
                block = block.copy()
                block[:, 1:] = np.diff(block, axis=1)
                raw = block.astype(dt.newbyteorder(e)).tobytes()
            elif predictor == 3:
                rows = []
                for r in block:
                    b = np.frombuffer(r.astype(dt.newbyteorder(">")).tobytes(), np.uint8)
                    b = b.reshape(len(r), dt.itemsize).T.reshape(-1)  # planes, MSB first
                    d = np.concatenate([[b[0]], np.diff(b.astype(np.int16)) % 256]).astype(np.uint8)
                    rows.append(d.tobytes())
                raw = b"".join(rows)
            else:
                raw = block.astype(dt.newbyteorder(e)).tobytes()
            chunks.append(zlib.compress(raw, 9) if compression == 8 else raw)
    tags = [(256, "I", [w]), (257, "I", [h]), (258, "H", [bits]), (259, "H", [compression]),
            (262, "H", [1]), (277, "H", [1]), (284, "H", [1]), (339, "H", [fmt])]
    if predictor != 1:
        tags.append((317, "H", [predictor]))
    if geo:
        tags += [(33550, "d", list(geo["scale"])), (33922, "d", list(geo["tie"])),
                 (34735, "H", [1, 1, 0, len(geo["keys"])] + [x for k in geo["keys"] for x in (k[0], 0, 1, k[1])])]
    # layout: header, chunk data, then the IFD with its out-of-line values
    head = 16 if big else 8
    data = b"".join(chunks)
    offs, p = [], head
    for c in chunks:
        offs.append(p)
        p += len(c)
    off_t = "Q" if big else "I"
    if tile:
        tags += [(322, "H", [cw]), (323, "H", [ch]), (324, off_t, offs), (325, off_t, [len(c) for c in chunks])]
    else:
        tags += [(273, off_t, offs), (278, "H", [ch]), (279, off_t, [len(c) for c in chunks])]
    tags.sort()
    ifd_at = p + (p % 2)
    entry, cnt_fmt, inline = (20, "Q", 8) if big else (12, "I", 4)
    n = len(tags)
    extra_at = ifd_at + (8 if big else 2) + n * entry + (8 if big else 4)
    ifd, extra = b"", b""
    for tag, t, vals in tags:
        body = struct.pack(e + t * len(vals), *vals)
        ifd += struct.pack(e + "HH" + cnt_fmt, tag, TYPES[t], len(vals))
        if len(body) <= inline:
            ifd += body + bytes(inline - len(body))
        else:
            ifd += struct.pack(e + ("Q" if big else "I"), extra_at + len(extra))
            extra += body + (b"\0" if len(body) % 2 else b"")
    ifd = struct.pack(e + ("Q" if big else "H"), n) + ifd + struct.pack(e + ("Q" if big else "I"), 0)
    if big:
        header = (b"MM" if be else b"II") + struct.pack(e + "HHHQ", 43, 8, 0, ifd_at)
    else:
        header = (b"MM" if be else b"II") + struct.pack(e + "HI", 42, ifd_at)
    path.write_bytes(header + data + bytes(ifd_at - p) + ifd + extra)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    g16, g8 = grid(16, np.uint16), grid(8, np.uint8)
    png(OUT / "grey16.png", g16, 16, 0, 1)
    png(OUT / "grey8.png", g8, 8, 0, 1)
    png(OUT / "rgb8_grey.png", np.repeat(g8, 3, axis=1), 8, 2, 3)
    ga = np.stack([g16, np.full_like(g16, 65535)], axis=2).reshape(H, W * 2)
    png(OUT / "greyalpha16.png", ga, 16, 4, 2)
    rgb = np.repeat(g8, 3, axis=1)
    rgb[5, 3 * 7 + 1] ^= 1  # one coloured pixel at (7, 5)
    png(OUT / "rgb8_colour.png", rgb, 8, 2, 3)
    Image.fromarray(g8, mode="L").save(OUT / "grey8_pillow.png", optimize=True)
    Image.fromarray(g16.astype(np.uint16)).save(OUT / "grey16_pillow.png")
    # Pillow + libtiff codecs
    Image.fromarray(g16).save(OUT / "u16_lzw_pillow.tif", compression="tiff_lzw")
    Image.fromarray(floats()).save(OUT / "f32_deflate_pillow.tif", compression="tiff_adobe_deflate")
    Image.fromarray(g8).save(OUT / "u8_packbits_pillow.tif", compression="packbits")
    # own writer: predictors, tiles, BigTIFF, big-endian, a georeference
    tiff(OUT / "i16_deflate_pred2.tif", signed().astype(np.int16), compression=8, predictor=2)
    tiff(OUT / "f32_deflate_pred3_be.tif", floats(), compression=8, predictor=3, be=True)
    tiff(OUT / "f64_tiled_big.tif", floats().astype(np.float64), tile=(16, 16), big=True)
    geo = dict(scale=(360.0 / W, 180.0 / H, 0.0), tie=(0, 0, 0, -180.0, 90.0, 0),
               keys=[(1024, 2), (1025, 1), (2048, 4326), (2054, 9102)])
    tiff(OUT / "geo_i16_tiled_deflate.tif", signed().astype(np.int16), compression=8, predictor=2,
         tile=(16, 16), geo=geo)
    for f in sorted(OUT.iterdir()):
        print(f"{f.name}: {f.stat().st_size} bytes")


if __name__ == "__main__":
    main()
