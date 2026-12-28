#!/usr/bin/env python3
"""Weaker settling check for runs too short for tools/equilibrium.py (question 329).

Definition: docs/plans/investigation-dry-planet.md, section O. Gives no status.
Usage: python tools/weaker_settling.py RUN [RUN ...]
"""
import json
import pathlib
import sys

import numpy as np

DAY = 86400.0
YEAR = 365.25 * DAY

for arg in sys.argv[1:]:
    run = pathlib.Path(arg)
    meta = json.loads((run / "meta.json").read_text())
    d = np.genfromtxt(run / "diagnostics.csv", delimiter=",", names=True)
    t = d["time_s"]
    spinup = (meta["config"].get("climatology") or {}).get("start") or 0.0
    ten = t[-1] - 10 * YEAR
    start = ten if ten >= t[0] else spinup
    i0 = int(np.searchsorted(t, start - 1.0))
    n = len(t) - i0
    if n < 4:
        print(f"{run.name}: {n} rows in the window: no check")
        continue
    span = t[-1] - t[i0]
    nyr = int(span / YEAR + 0.01)
    k = np.floor((t[i0 + 1:] - t[i0]) / YEAR).astype(int)
    counts = np.bincount(np.clip(k, 0, nyr - 1), minlength=nyr) if nyr else np.zeros(1)
    if nyr >= 4 and counts.min() >= 12:
        y = np.bincount(np.clip(k, 0, nyr - 1), weights=d["ts"][i0 + 1:]) / counts
        x, how = np.arange(nyr) + 0.5, f"{nyr} annual means"
    else:
        x, y, how = (t[i0:] - t[i0]) / YEAR, d["ts"][i0:], f"{n} snapshots"
    slope, icpt = np.polyfit(x, y, 1)
    res = y - slope * x - icpt
    se = np.sqrt(res @ res / (len(x) - 2) / ((x - x.mean()) @ (x - x.mean())))
    area = 4 * np.pi * meta["planet"]["radius"] ** 2

    def rate(c):
        return (d[c][-1] - d[c][i0]) / span / area if c in d.dtype.names else 0.0

    toa = rate("cum_toa_net")
    de = rate("energy") + rate("latent_energy") + rate("surface_energy")
    leak = toa + rate("cum_qflux") + rate("cum_ice_cap") - de
    ok = abs(slope) < 0.02 and abs(toa - leak) <= 0.3
    print(
        f"{run.name}: {len(t)} rows; days {t[i0] / DAY:.0f}-{t[-1] / DAY:.0f} ({span / YEAR:.1f} yr, {how}); "
        f"trend {slope:+.4f} +/- {se:.4f} K/yr (limit 0.02); top {toa:+.3f}, residual {leak:+.3f}, "
        f"top - residual {toa - leak:+.3f} W/m2 (limit 0.3): {'settled' if ok else 'NOT settled'} by the weaker check"
    )
