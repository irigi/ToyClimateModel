#!/usr/bin/env python3
"""P10 G2, coasts finer than the cells: the statistics of a margin or coastline (owner's ruling on
question 200, item 3, and the rulings of 2026-12-19).

Method (stated in docs/plans/p10-g2-relief.md, section 8e; no published method copied):
- the field is an indicator s = 1 where the crust is continental (or the height is above a level),
  0 elsewhere, on the 0.25 deg grid;
- the patches of tools/g2_etopo_spectrum.py (128 x 128 points at the map's spacing in latitude and
  spacing / cos(lat) in longitude, centres every 10 deg between 60 S and 60 N); a patch counts if
  15-85 % of it is 1 (so it holds a margin);
- the spectrum of each patch as in g2_etopo_spectrum.spectrum (plane removed, Hann window, radial
  bins), averaged over the patches;
- FITTED statistics (2): the slope of log10 P against log10 k over wavelengths 56-940 km, and the
  mean log10 P over 56-200 km (the level, P in the units of g2_etopo_spectrum: km^2 per unit);
- CHECK, not fitted: box-counting dimension of the margin pixels (a pixel whose right or lower
  neighbour differs) in the patches 5-95 % of 1, box sizes 1-16 pixels (28-445 km at 0.25 deg),
  least squares in log-log.
Earth's targets: the indicator of ETOPO above the depth whose area above equals the continental
share of Earth's moment (CRUST1.0), and of ETOPO above 0 m.

Usage:
  tools/g2_coast_stats.py etopo <earth world dir>         (etopo_q.npy, moment.csv, relief/cell.npy)
  tools/g2_coast_stats.py world <world dir>               (relief/: cell.npy, raster.npy, and with the
                                                           coasts step continental.npy, coast.npy)
Prints one JSON object.
"""
import csv
import json
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import g2_etopo_spectrum as gs  # noqa: E402

LAM_FIT = (56.0, 940.0)
LAM_LEVEL = (56.0, 200.0)
BOX_SIZES = [1, 2, 4, 8, 16]


def weights(nlat, nlon):
    lat = np.deg2rad(90 - (np.arange(nlat) + 0.5) * 180 / nlat)
    a = np.repeat(np.cos(lat)[:, None], nlon, 1)
    return a / a.sum()


def indicator_stats(s):
    """Fitted statistics of an indicator map s (0/1 float)."""
    spec = []
    k = None
    for _clat, _clon, p, dx in gs.patches(s):
        q = (p > 0.5).astype(float)
        f = q.mean()
        if f < 0.15 or f > 0.85:
            continue
        k, sp = gs.spectrum(q - f, dx)
        spec.append(sp)
    P = np.mean(spec, 0)
    lam = 1.0 / k
    sel = (lam >= LAM_FIT[0]) & (lam <= LAM_FIT[1])
    slope = float(np.polyfit(np.log10(k[sel]), np.log10(P[sel]), 1)[0])
    sub = (lam >= LAM_LEVEL[0]) & (lam <= LAM_LEVEL[1])
    level = float(np.log10(P[sub]).mean())
    return dict(patches=len(spec), slope=round(slope, 3), level=round(level, 3))


def box_dimension(s):
    counts = np.zeros(len(BOX_SIZES))
    n_p = 0
    dx = None
    for _clat, _clon, p, d in gs.patches(s):
        q = p > 0.5
        f = q.mean()
        if f < 0.05 or f > 0.95:
            continue
        dx = d
        c = np.zeros_like(q)
        c[:-1] |= q[:-1] != q[1:]
        c[:, :-1] |= q[:, :-1] != q[:, 1:]
        n = c.shape[0]
        for i, b in enumerate(BOX_SIZES):
            m = n // b * b
            counts[i] += c[:m, :m].reshape(m // b, b, m // b, b).any(axis=(1, 3)).sum()
        n_p += 1
    sl = np.polyfit(np.log(np.array(BOX_SIZES) * dx), np.log(counts), 1)[0]
    return dict(patches=n_p, D=round(float(-sl), 3), km=[round(BOX_SIZES[0] * dx), round(BOX_SIZES[-1] * dx)])


def both(s):
    return dict(**indicator_stats(s), box=box_dimension(s))


def continental_cells(world):
    return np.array([r["continental"] == "1" for r in csv.DictReader(open(f"{world}/moment.csv"))])


def main():
    mode, world = sys.argv[1], sys.argv[2]
    cell = np.load(f"{world}/relief/cell.npy").astype(int)
    cont = continental_cells(world)
    out = {}
    if mode == "etopo":
        e = np.load(f"{world}/etopo_q.npy").astype(float)
        a = weights(*e.shape)
        fc = float((a * cont[cell]).sum())
        order = np.argsort(e.ravel(), kind="stable")[::-1]
        cum = np.cumsum(a.ravel()[order])
        lev = float(e.ravel()[order][np.searchsorted(cum, fc)])
        out["continental_share"] = round(fc, 4)
        out["margin_depth_m"] = round(lev)
        out["margin"] = both((e > lev).astype(float))
        out["coast"] = both((e > 0).astype(float))
        out["cells_margin"] = both(cont[cell].astype(float))
    else:
        out["margin_before"] = both(cont[cell].astype(float))
        out["coast_before"] = both((np.load(f"{world}/relief/raster.npy") > 0).astype(float))
        try:
            out["margin_after"] = both(np.load(f"{world}/relief/continental.npy").astype(float))
            out["coast_after"] = both((np.load(f"{world}/relief/coast.npy") > 0).astype(float))
        except FileNotFoundError:
            pass
    print(json.dumps(out))


if __name__ == "__main__":
    main()
