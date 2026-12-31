#!/usr/bin/env python3
"""Contrasts of the information run of question 425, beside the one reading of tools/item1_p98_read.py.

  tools/item1_p98_contrast.py OUT/item1_p98 CONTROL_T42 CONTROL_T21 PAPER_ARXIV.pdf

ADDED after that reading, on request; no limit was fixed for it and it decides nothing. T_s of days 4500-5000 (98 Pa) and of the
control (980 Pa): the two rows next to the equator less the ring 80-90 degrees (both hemispheres), whole circle and night half;
day less night in the boxes of Fig. 15 (10 degrees of longitude about the substellar and antistellar points). The paper's value at the
equator is ESTIMATED: linear between the crossings of the lines of Fig. 1; the same estimate is made from our own map to show its error.
"""
import sys
from pathlib import Path

import numpy as np

from item1_fig1 import contours, sample
from item1_p98_check import Broken
from item1_p98_read import Run, se, window


def around(lon, t):
    """Mean over the circle and over the night half (0-180 degrees) of values known at some longitudes."""
    o = np.argsort(lon)
    x = np.arange(0.5, 360)
    y = np.interp(x, lon[o], t[o], period=360)
    return y.mean(), y[x < 180].mean()


def one(name, r):
    ts = r.each("mean_ts")
    a, eq = np.abs(r.lat), np.abs(r.lat) <= np.abs(r.lat).min() + 1e-6
    w = r.w * (a >= 80)
    night = (r.lon > 0) & (r.lon < 180)
    pick = lambda s: ((ts[:, :, s].mean(-1) * w).sum(-1) / w.sum(), ts[:, eq][:, :, s].mean((1, 2)))
    for n, s in (("whole circle", np.full(r.lon.size, True)), ("night half", night)):
        p, e = pick(s)
        print(f"  {name:7} {n:12}  equator {e.mean():.2f}  ring {p.mean():.2f}  equator - ring {np.mean(e - p):+.2f} (se {se(e - p):.2f})")
    print(f"  {name:7} coldest and warmest zonal mean: {ts.mean((0, 2)).min():.2f} at {r.lat[ts.mean((0, 2)).argmin()]:+.0f}, {ts.mean((0, 2)).max():.2f} at {r.lat[ts.mean((0, 2)).argmax()]:+.0f}")
    for n, s in (("0-30", a <= 30), ("30-60", (a > 30) & (a < 60))):
        box = lambda c: (ts.mean(0)[:, np.abs(r.lon - c) <= 5].mean(-1) * r.w * s).sum() / (r.w * s).sum()
        print(f"  {name:7} day - night, latitudes {n}: {box(270) - box(90):+.1f}")


def main(out, c42, c21, pdf):
    q = contours(pdf)
    q = q[(q[:, 0] == 0) & (np.abs(q[:, 3]) < 3)]
    print("paper, Fig. 1, equator, estimated from the lines (circle, night half): {:.1f} {:.1f}".format(*around(q[:, 2] % 360, q[:, 1])))
    for g, ctl in (("t42", sorted(p for p in Path(c42).glob("b4[1-5]00") if p.is_dir())), ("t21", [Path(c21)])):
        print("==", g)
        try:
            runs = [("98 Pa", window(Path(out) / f"ms10_fast_p98_{g}", ctl[-1], g == "t42"))]
        except (Broken, OSError, ValueError) as e:
            print(f"  98 Pa   NOT READ: {e}")
            runs = []
        for name, dirs in [*runs, ("980 Pa", ctl)]:
            r = Run(dirs)
            one(name, r)
            print("  {:7} the paper's estimate made from our map: {:.1f} {:.1f}".format(name, *around(q[:, 2] % 360, sample(r, r.each("mean_ts").mean(0), q[:, 2], q[:, 3]))))


if __name__ == "__main__":
    main(*sys.argv[1:])
