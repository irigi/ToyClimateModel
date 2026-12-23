#!/usr/bin/env python3
"""Plate activity of a generated world's last moment (P10, diagnosis of the sea floor made): number
and sizes of plates, rms speed, boundary length by type (opening, closing, sliding) and the mean
opening speed at opening boundaries, beside the history's mean rate of new sea floor.

Usage: python tools/p10_plate_activity.py worlds/<name> [worlds/<name> ...]

Reads <world>/plates.json (pieces with their plate, pole and angular speed; budget; time) and
<world>/moment.csv (owning piece of each icosphere cell). A boundary is a pair of neighbouring cells
on different plates; its length is calibrated on a great circle of the same grid. The relative
velocity across a pair, projected on the line between the cells, gives opening (> +5 mm/a),
closing (< −5 mm/a) or sliding.
"""
import csv
import json
import pathlib
import sys

import numpy as np

R_KM = 6371.0


def unit(lat, lon):
    la, lo = np.radians(lat), np.radians(lon)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], axis=1)


def pairs(x):
    """Neighbour pairs (i < j): the five or six nearest cells."""
    out = set()
    for i0 in range(0, len(x), 512):
        d = x[i0 : i0 + 512] @ x.T
        nb = np.argsort(-d, axis=1)[:, 1:7]
        for r, row in enumerate(nb):
            i = i0 + r
            a5 = np.arccos(np.clip(d[r, row[4]], -1, 1))
            a6 = np.arccos(np.clip(d[r, row[5]], -1, 1))
            for j in row[:5] if a6 > 1.3 * a5 else row:
                out.add((min(i, j), max(i, j)))
    return np.array(sorted(out))


def world(path):
    p = json.load(open(path / "plates.json"))
    rows = list(csv.DictReader(open(path / "moment.csv")))
    x = unit(np.array([float(r["lat_deg"]) for r in rows]), np.array([float(r["lon_deg"]) for r in rows]))
    piece = np.array([int(r["piece"]) for r in rows])
    by_id = {pl["id"]: pl for pl in p["plates"]}
    plate = np.array([by_id[k]["plate"] for k in piece])
    # angular velocity vector of each cell's piece [rad/Myr], world frame
    w = np.array([np.array(by_id[k]["pole"]) * by_id[k]["omega"] for k in piece])
    v = np.cross(w, x) * R_KM  # km/Myr = mm/a
    n = len(rows)
    ij = pairs(x)
    # boundary length per pair: calibrated on the equator of this grid
    eq = ij[(x[ij[:, 0], 2] > 0) != (x[ij[:, 1], 2] > 0)]
    per_pair = 2 * np.pi * R_KM / len(eq)
    b = ij[plate[ij[:, 0]] != plate[ij[:, 1]]]
    i, j = b[:, 0], b[:, 1]
    t = x[j] - x[i]
    t /= np.linalg.norm(t, axis=1)[:, None]
    rel = np.einsum("ij,ij->i", v[j] - v[i], t)  # > 0: the cells part
    opening, closing = rel > 5.0, rel < -5.0
    ids, counts = np.unique(plate, return_counts=True)
    shares = np.sort(counts / n)[::-1]
    speed = np.linalg.norm(v, axis=1)
    bud = p["budget"]
    made = bud["new_ocean_area"] * R_KM**2 / p["time"]  # km²/Myr, history mean
    print(f"== {path.name}")
    print(
        f"plates {len(ids)} (pieces {len(by_id)}); area shares {', '.join(f'{s:.2f}' for s in shares)}; "
        f"rms speed {np.sqrt((speed**2).mean()):.1f} mm/a"
    )
    print(
        f"boundaries {len(b) * per_pair / 1e3:.0f} thousand km: opening {opening.sum() * per_pair / 1e3:.0f}, "
        f"closing {closing.sum() * per_pair / 1e3:.0f}, sliding {(~opening & ~closing).sum() * per_pair / 1e3:.0f}; "
        f"mean opening speed {rel[opening].mean():.1f} mm/a; "
        f"now opening × speed = {(rel[opening] * per_pair).sum() / 1e6:.2f} million km²/Myr; "
        f"history mean new sea floor {made / 1e6:.2f} million km²/Myr"
    )


if __name__ == "__main__":
    for a in sys.argv[1:]:
        world(pathlib.Path(a))
