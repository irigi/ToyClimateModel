#!/usr/bin/env python3
"""Share of bare ground (Copernicus Global Land Cover 100 m, v3.0.1, 2019, class 60) in the model's T42 cells.

doi:10.5281/zenodo.3939050 (CC BY 4.0), the discrete map as one BigTIFF (deflate, 256 x 256 tiles). Every
fourth pixel of a row and a column is counted, weighted with cos(latitude). Definition of the class and of the
0.80 limit: docs/plans/land-soil-resistance.md, section 8.

    python3 -I tools/bare_ground_share.py MAP.tif OUT.npz        (needs numpy; three processes)
"""
import struct
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np

STEP, TILE = 4, 256


def header(path):
    with open(path, "rb") as f:
        b = f.read(16)
        assert b[:4] == b"II+\0"
        f.seek(struct.unpack("<Q", b[8:])[0])
        tag = {}
        for _ in range(struct.unpack("<Q", f.read(8))[0]):
            t, ty, n, v = struct.unpack("<HHQQ", f.read(20))
            tag[t] = (ty, n, v)
        assert tag[259][2] == 8 and tag[322][2] == tag[323][2] == TILE and tag[317][2] == 1
        nx, ny = tag[256][2], tag[257][2]

        def table(t):
            f.seek(tag[t][2])
            return np.frombuffer(f.read(8 * tag[t][1]), "<u8")

        f.seek(tag[33550][2])
        sx, sy, _ = struct.unpack("<3d", f.read(24))
        f.seek(tag[33922][2])
        p = struct.unpack("<6d", f.read(48))
        return nx, ny, table(324), table(325), sx, sy, p[3], p[4]


def gauss_edges(n=64):
    lat = np.degrees(np.arcsin(np.polynomial.legendre.leggauss(n)[0]))[::-1]
    return np.concatenate([[90], 0.5 * (lat[1:] + lat[:-1]), [-90]]), lat


def part(a):
    path, k, n = a
    nx, ny, off, cnt, sx, sy, x0, y0 = header(path)
    tx, ty = -(-nx // TILE), -(-ny // TILE)
    edge, _ = gauss_edges()
    out = np.zeros((64, 128, 4))  # bare, other land, ice, water or no data
    code = np.full(256, 1)
    code[[60, 70, 80, 200, 0, 255]] = [0, 2, 3, 3, 3, 3]
    px = np.arange(STEP // 2, TILE, STEP)
    with open(path, "rb") as f:
        for j in range(k, ty, n):
            lat = y0 - (j * TILE + px + 0.5) * sy
            row = np.searchsorted(-edge, -lat, side="right") - 1
            w = np.cos(np.radians(lat))
            for i in range(tx):
                t = j * tx + i
                if cnt[t] == 0:
                    continue
                f.seek(int(off[t]))
                d = np.frombuffer(zlib.decompress(f.read(int(cnt[t]))), np.uint8).reshape(TILE, TILE)[px][:, px]
                lon = x0 + (i * TILE + px + 0.5) * sx
                col = np.floor(((lon % 360) + 1.40625) / 2.8125).astype(int) % 128
                ok = (j * TILE + px < ny)[:, None] & (i * TILE + px < nx)[None]
                key = (row[:, None] * 128 + col[None]) * 4 + code[d]
                out += np.bincount(key[ok], weights=np.broadcast_to(w[:, None], d.shape)[ok], minlength=out.size).reshape(out.shape)
    return out


def main():
    path, dst = sys.argv[1:3]
    with ProcessPoolExecutor(3) as ex:
        c = sum(ex.map(part, [(path, k, 3) for k in range(3)]))
    land = c[..., 0] + c[..., 1]
    share = np.where(land > 0, c[..., 0] / np.maximum(land, 1e-9), np.nan)
    np.savez_compressed(dst, share=share, counts=c, lat=gauss_edges()[1])
    w = c[..., 0].sum() / land.sum()
    print(f"bare share of the ice-free land between 60 S and 80 N: {w:.3f}; cells >= 0.80: {(share >= 0.8).sum()}, 0.50-0.80: {((share >= 0.5) & (share < 0.8)).sum()}")


if __name__ == "__main__":
    main()
