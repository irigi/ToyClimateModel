#!/usr/bin/env python3
"""Item 7: temperatures and bands of the table of tools/tilt_budget.py, for the comparison with papers.

Usage: python tools/tilt_compare.py TABLE.csv [--turn 42.1]
Definitions: docs/plans/investigation-dry-planet.md, section P. Pole = outermost rows, equator = the two innermost,
both hemispheres in their local calendar. Summer / winter = 25 days after the solstice. The turn is interpolated.
"""
import argparse
import csv

import numpy as np

COLS = ["insolation", "asr", "albedo", "olr", "net", "air_brings", "storage", "t_s", "greenhouse", "vapour", "cloud", "ice_cover"]

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("table")
ap.add_argument("--turn", type=float)
a = ap.parse_args()
T = {(float(r["obliquity"]), r["zone"], r["month"]): r for r in csv.DictReader(open(a.table))}
tilts = sorted({k[0] for k in T})
rows = sorted({k[1] for k in T if k[1].startswith("row")}, key=lambda z: -float(z[4:]))
lat = np.array([float(z[4:]) for z in rows])
w = np.sort(np.polynomial.legendre.leggauss(lat.size)[0])[::-1]
assert abs(np.degrees(np.arcsin(w)) - lat).max() < 0.01
w = np.polynomial.legendre.leggauss(lat.size)[1]
n = lat.size


def local(e, i, col="t_s"):
    """Local months 1-12 of row i (north) and its mirror row (south, half a year later)."""
    north = np.array([float(T[e, rows[i], str(m)][col]) for m in range(1, 13)])
    south = np.array([float(T[e, rows[n - 1 - i], str(m)][col]) for m in range(1, 13)])
    return 0.5 * (north + np.roll(south, -6))


for e in tilts:
    y = np.array([float(T[e, z, "year"]["t_s"]) for z in rows])
    g = (y * w).sum() / w.sum()
    pole, eq = 0.5 * (y[0] + y[-1]), 0.5 * (y[n // 2 - 1] + y[n // 2])
    print(f"{e:g} deg: T_s global {g:.2f}, equator {eq:.2f}, pole {pole:.2f}, pole - equator {pole - eq:+.2f}; "
          f"less global: equator {eq - g:+.2f}, pole {pole - g:+.2f}")
    for name, i in (("pole", 0), ("equator", n // 2 - 1)):
        m = local(e, i)
        print(f"   {name:<8} summer {2 / 3 * m[3] + m[4] / 3:.1f}, winter {2 / 3 * m[9] + m[10] / 3:.1f}, months {m.min():.1f} to {m.max():.1f}")
    # January: summer hemisphere south, winter hemisphere north (both hemispheres used through the local calendar)
    s = [2 / 3 * m[3] + m[4] / 3 for m in (local(e, i) for i in range(n // 2))]
    v = [2 / 3 * m[9] + m[10] / 3 for m in (local(e, i) for i in range(n // 2))]
    print("   lat      " + " ".join(f"{x:6.1f}" for x in lat[: n // 2]))
    for name, x in (("year", 0.5 * (y[: n // 2] + y[: n // 2 - 1 : -1])), ("summer", s), ("winter", v)):
        print(f"   {name:<8} " + " ".join(f"{k:6.1f}" for k in x))

bands = sorted({k[1] for k in T if k[1].startswith("band")}, key=lambda z: float(z[5:].split("-")[0]))
B = {(e, z): np.array([float(T[e, z, "year"][c]) for c in COLS]) for e in tilts for z in bands}
show = [(f"{e:g}", {z: B[e, z] for z in bands}) for e in tilts]
if a.turn:
    lo, hi = max(e for e in tilts if e < a.turn), min(e for e in tilts if e > a.turn)
    f = (a.turn - lo) / (hi - lo)
    show.append((f"{a.turn:g} interpolated", {z: (1 - f) * B[lo, z] + f * B[hi, z] for z in bands}))
for name, b in show:
    print(f"\n{name:<18}" + " ".join(f"{c[:9]:>9}" for c in COLS))
    for z in bands:
        print(f"  {z:<16}" + " ".join(f"{x:9.3f}" if abs(x) < 1 else f"{x:9.2f}" for x in b[z]))
    d = b[bands[-1]] - b[bands[0]]
    print(f"  {'pole - equator':<16}" + " ".join(f"{x:+9.3f}" if abs(x) < 1 else f"{x:+9.2f}" for x in d))
