#!/usr/bin/env python3
"""Closed forest, open forest and permanent ice (Copernicus Global Land Cover 100 m, v3.0.1, 2019, classes 111-116, 121-126, 70) in the
model's T42 cells; reads the map as tools/bare_ground_share.py does. For docs/plans/snow-roughness.md, and the tree maps for
`[surface.land] forest` (docs/plans/snow-smooth-option.md, section 2). The recipe is here, the maps are not committed.

    .venv/bin/python -I tools/forest_share.py MAP.tif OUT.npz [--maps reference/derived]      (needs numpy; three processes)

MAP.tif: https://zenodo.org/records/3939050, PROBAV_LC100_global_v3.0.1_2019-nrt_Discrete-Classification-map_EPSG-4326.tif,
md5 6898fbe3fb46a1110cd65e3a81ed7624 (1.7 GB). Buchhorn et al. (2020), doi:10.5281/zenodo.3939050, CC BY 4.0: name the source with any copy.
--maps DIR: writes DIR/t21/forest_lc100.npy and DIR/t42/forest_lc100.npy, float32 (nlat, nlon), rows north to south, column k centred at
2 pi k / nlon: closed and open forest over all land of the cell, 0 without land in the map; and DIR/forest_lc100_SOURCE.md.

OUT.npz: counts [lat, lon, (closed forest, open forest, ice, other land)], weighted with cos(latitude); lat.
"""
import argparse
import importlib.util
import struct
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

spec = importlib.util.spec_from_file_location("share", Path(__file__).resolve().parent / "bare_ground_share.py")
bs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bs)


# class code -> column of the counts; the last column (water, sea, no data) is dropped
FOREST = np.full(256, 3)
FOREST[111:117], FOREST[121:127], FOREST[70] = 0, 1, 2
FOREST[[80, 200, 0, 255]] = 4


def part(a):
    path, k, n, nlat, code = a
    nlon = 2 * nlat
    nx, ny, off, cnt, sx, sy, x0, y0 = bs.header(path)
    tx, ty = -(-nx // bs.TILE), -(-ny // bs.TILE)
    edge, _ = bs.gauss_edges(nlat)
    nc = int(code.max()) + 1
    out = np.zeros((nlat, nlon, nc))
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
                col = np.floor((lon % 360) * nlon / 360 + 0.5).astype(int) % nlon
                ok = (j * bs.TILE + px < ny)[:, None] & (i * bs.TILE + px < nx)[None]
                key = (row[:, None] * nlon + col[None]) * nc + code[d]
                out += np.bincount(key[ok], weights=np.broadcast_to(w[:, None], d.shape)[ok], minlength=out.size).reshape(out.shape)
    return out


def counts(path, nlat, code=FOREST, jobs=3):
    if jobs == 1:  # also for a caller that loads this file as a module: a pool could not find `part`
        return part((path, 0, 1, nlat, code))[..., :-1]
    with ProcessPoolExecutor(jobs) as ex:
        return sum(ex.map(part, [(path, k, jobs, nlat, code) for k in range(jobs)]))[..., :-1]


def trees(c):
    """Share of the land under closed or open forest; 0 where the map has no land."""
    land = c.sum(-1)
    return np.where(land > 0, (c[..., 0] + c[..., 1]) / np.where(land > 0, land, 1), 0).clip(0, 1).astype(np.float32)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("map")
    p.add_argument("out")
    p.add_argument("--maps", type=Path)
    a = p.parse_args()
    path, dst = a.map, a.out
    c = counts(path, 64)
    if a.maps:
        for t, x in ((21, counts(path, 32)), (42, c)):
            (a.maps / f"t{t}").mkdir(parents=True, exist_ok=True)
            np.save(a.maps / f"t{t}/forest_lc100.npy", trees(x))
        (a.maps / "forest_lc100_SOURCE.md").write_text(__doc__.strip() + "\n")
    np.savez_compressed(dst, counts=c, lat=bs.gauss_edges()[1])
    print("shares of the land in the map: " + ", ".join(f"{n} {x:.3f}" for n, x in zip(("closed forest", "open forest", "permanent ice", "other"), c.sum((0, 1)) / c.sum())))


if __name__ == "__main__":
    main()
