#!/usr/bin/env python3
"""Closed forest, open forest and permanent ice (Copernicus Global Land Cover 100 m, v3.0.1, 2019, classes 111-116, 121-126, 70) in the
model's T42 cells; reads the map as tools/bare_ground_share.py does. For docs/plans/snow-roughness.md.

    python3 -I tools/forest_share.py MAP.tif OUT.npz        (needs numpy; three processes)

OUT.npz: counts [lat, lon, (closed forest, open forest, ice, other land)], weighted with cos(latitude); lat.
"""
import importlib.util
import struct
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

spec = importlib.util.spec_from_file_location("share", Path(__file__).resolve().parent / "bare_ground_share.py")
bs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bs)


def part(a):
    path, k, n = a
    nx, ny, off, cnt, sx, sy, x0, y0 = bs.header(path)
    tx, ty = -(-nx // bs.TILE), -(-ny // bs.TILE)
    edge, _ = bs.gauss_edges()
    out = np.zeros((64, 128, 5))
    code = np.full(256, 3)
    code[111:117], code[121:127], code[70] = 0, 1, 2
    code[[80, 200, 0, 255]] = 4  # water, sea, no data
    px = np.arange(bs.STEP // 2, bs.TILE, bs.STEP)
    with open(path, "rb") as f:
        for j in range(k, ty, n):
            lat = y0 - (j * bs.TILE + px + 0.5) * sy
            row = np.searchsorted(-edge, -lat, side="right") - 1
            w = np.cos(np.radians(lat))
            for i in range(tx):
                t = j * tx + i
                if cnt[t] == 0:
                    continue
                f.seek(int(off[t]))
                d = np.frombuffer(zlib.decompress(f.read(int(cnt[t]))), np.uint8).reshape(bs.TILE, bs.TILE)[px][:, px]
                lon = x0 + (i * bs.TILE + px + 0.5) * sx
                col = np.floor(((lon % 360) + 1.40625) / 2.8125).astype(int) % 128
                ok = (j * bs.TILE + px < ny)[:, None] & (i * bs.TILE + px < nx)[None]
                key = (row[:, None] * 128 + col[None]) * 5 + code[d]
                out += np.bincount(key[ok], weights=np.broadcast_to(w[:, None], d.shape)[ok], minlength=out.size).reshape(out.shape)
    return out


def main():
    path, dst = sys.argv[1:3]
    with ProcessPoolExecutor(3) as ex:
        c = sum(ex.map(part, [(path, k, 3) for k in range(3)]))[..., :4]
    np.savez_compressed(dst, counts=c, lat=bs.gauss_edges()[1])
    print("shares of the land in the map: " + ", ".join(f"{n} {x:.3f}" for n, x in zip(("closed forest", "open forest", "permanent ice", "other"), c.sum((0, 1)) / c.sum())))


if __name__ == "__main__":
    main()
