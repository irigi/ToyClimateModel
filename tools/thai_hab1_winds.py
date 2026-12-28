#!/usr/bin/env python3
"""THAI Hab 1: the winds of P7 item 4 in the four published models (INFORMATION, second source beside Haqq-Misra et al.
2018), from the same files as tools/thai_hab1_reference.py (Sergeev et al. 2022, Planet. Sci. J. 3, 212; data CC-BY, not in
git). Paper's own picture of the same quantity: Fig. 10 (p. 18, arXiv:2109.11459).

  python tools/thai_hab1_winds.py [folder]

Strongest wind: within 75 degrees of the equator, because LMD-G's two polar rows hold -57 and +59 m/s (no mark uses them).
Mean over pressure of the time-mean eastward wind in every column (levels joined by straight lines, nothing below the
ground), then over longitude, then over the area of the belt; substellar point at longitude 0. As tools/planet_items.py.
"""
import pathlib
import sys

import netCDF4
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from thai_hab1_reference import field  # noqa: E402

VARS = {"ExoCAM": ("U", "air_pressure"), "LMDG": ("u", "p"), "ROCKE3D": ("u", "p_3d"),
        "UM": ("STASH_m01s00i002", "STASH_m01s00i408")}


def column_mean(u, p, top, bottom):
    """u, p: (level, latitude, longitude), p in hPa."""
    out = np.full(u.shape[1:], np.nan)
    fine = np.linspace(top, bottom, 101)
    for j in range(u.shape[1]):
        for i in range(u.shape[2]):
            k = np.argsort(p[:, j, i])
            y = np.interp(fine, p[k, j, i], u[k, j, i])
            out[j, i] = (0.5 * (y[1:] + y[:-1])).mean()
    return out


def load(path, name):
    """Wind and pressure [hPa] on a sorted grid without a repeated longitude, latitude, longitude (-180 to 180)."""
    d = netCDF4.Dataset(path)
    uv, pv = VARS[name]
    u, p = field(d, uv), field(d, pv)
    lat, lon = field(d, "latitude"), (field(d, "longitude") + 180.0) % 360.0 - 180.0
    p = p / 100.0 if np.nanmax(p) > 5000 else p
    if not 900 < np.nanmax(p) < 1100:
        raise SystemExit(f"{name}: pressure not understood, largest {np.nanmax(p)}")
    _, keep = np.unique(np.round(lon, 6), return_index=True)
    order = np.argsort(lat)
    return u[:, order][:, :, keep], p[:, order][:, :, keep], lat[order], lon[keep]


def winds(u, p, lat, lon):
    edge = np.concatenate([[-90.0], 0.5 * (lat[1:] + lat[:-1]), [90.0]])
    w = np.diff(np.sin(np.radians(edge)))

    def belt(x, lo, hi):
        k = (abs(lat) >= lo) & (abs(lat) <= hi)
        return float((x[k] * w[k]).sum() / w[k].sum())

    high, middle, eq = (column_mean(u, p, a, b) for a, b in ((200, 300), (300, 400), (100, 250)))
    east = (lon > 0) & (lon < 180)
    west = (lon > -180) & (lon < 0)
    m = middle.mean(axis=1)
    return (belt(high.mean(axis=1), 0, 60), belt(high[:, east].mean(axis=1), 0, 60), belt(high[:, west].mean(axis=1), 0, 60),
            belt(m, 45, 75), belt(m, 0, 20), belt(eq.mean(axis=1), 0, 10), float(high.mean(axis=1)[abs(lat) <= 75].max()))


def main():
    folder = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "reference/thai_hab1")
    print("m/s       mark 2: whole   east   west | mark 3: 45-75   0-20   less | equator 100-250 | strongest 200-300")
    whole = []
    for name in VARS:
        x = winds(*load(folder / f"Hab1_time_mean_{name}.nc", name))
        whole.append(x[0])
        print(f"{name:9} {x[0]:13.1f} {x[1]:6.1f} {x[2]:6.1f} | {x[3]:13.1f} {x[4]:6.1f} {x[3] - x[4]:+6.1f} | {x[5]:15.1f} | {x[6]:8.1f}")
    print(f"spread of mark 2 (whole planet): {min(whole):.1f} to {max(whole):.1f}; item 4's limit 24")


if __name__ == "__main__":
    main()
