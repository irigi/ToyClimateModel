#!/usr/bin/env python3
"""Cloud water against rain, ice-free ocean columns: does the substellar deck hold as much water as Earth's rainy
columns at the same rain? Usage: python tools/cloud_deck_rain.py RUN [RUN ...] [--last N]. Reads snapshots only."""
import argparse, glob, json
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--last", type=int, default=72); a = ap.parse_args()
for run in a.runs:
    g = json.load(open(f"{run}/meta.json"))["grid"]; lat, lon, w = (np.array(g[k]) for k in ("lat", "lon", "weights"))
    S = sorted(f[-10:-4] for f in glob.glob(f"{run}/fields/cldwp_*.npy"))[1:][-a.last:]
    f = lambda v: np.stack([np.load(f"{run}/fields/{v}_{s}.npy") for s in S]).astype(float)
    P, sic, cl, wp = f("precip"), f("sic"), f("cl"), f("cldwp"); P = P * (86400 if P.max() < 0.5 else 1)
    ok = sic < .01
    if glob.glob(f"{run}/fields/land_*.npy"): ok &= f("land") <= 0
    if not glob.glob(f"{run}/fields/land_*.npy"): ok &= (np.cos(lat)[:, None] * np.cos(lon - np.pi)[None] > 0.05)[None]
    else: ok &= (np.abs(np.degrees(lat)) < 30)[None, :, None]
    W = np.broadcast_to(w[None, :, None], P.shape); path = 1e3 * (cl * wp).sum(1)
    print(run, f"{len(S)} snapshots; rain bin [mm/day]: share of area, cloud water path g/m2, highest layer cover")
    for lo, hi in ((0, .5), (.5, 2), (2, 5), (5, 10), (10, 20), (20, 1e9)):
        k = ok & (P >= lo) & (P < hi)
        if k.sum() > 3: print(f"  {lo:>4}-{hi:<6g} {W[k].sum()/W[ok].sum():5.2f} {np.average(path[k],weights=W[k]):6.0f} {np.average(cl.max(1)[k],weights=W[k]):5.2f}   n {k.sum()}")
