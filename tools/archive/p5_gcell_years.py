#!/usr/bin/env python3
"""P5 step 1b: per-year storm index G and the G cell's (4.2°S 67.5°W) ratio to its 8
neighbours, from the precipitation snapshots of T42 gates (fields/precip_*.npy).

    .venv/bin/python -I tools/p5_gcell_years.py LABEL=RUN_DIR [...]
"""
import glob
import json
import re
import sys
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from scorecard import storm_index  # noqa: E402


def main():
    out = {}
    for spec in sys.argv[1:]:
        label, run = spec.split("=", 1)
        d = ROOT / run
        m = json.loads((d / "meta.json").read_text())
        lat = np.degrees(m["grid"]["lat"])
        lon = np.degrees(m["grid"]["lon"])
        nlat, nlon = len(lat), len(lon)
        o = np.load(sorted(glob.glob(str(d / "fields/orog_*.npy")))[0]).astype(float)
        o = o.reshape(nlat, nlon)
        yr = m["calendar"]["year"]
        dtm = float(m["config"]["dt"]) if not isinstance(m["config"]["dt"], str) else 900.0
        Y = {}
        for f in glob.glob(str(d / "fields/precip_*.npy")):
            t = int(re.findall(r"_(\d+)\.npy", f)[0]) * dtm
            if t <= 0:
                continue
            Y.setdefault(int((t - 1) // yr), []).append(np.load(f).astype(float).reshape(nlat,
                                                                                     nlon))
        j = int(np.argmin(abs(lat + 4.186)))
        i = int(np.argmin(abs(lon - 292.5)))
        rows = []
        for y in sorted(Y):
            if len(Y[y]) < 20:
                continue
            p = np.mean(Y[y], axis=0)
            g, w = storm_index(p, o)
            nb = np.mean([p[j + a, (i + b) % nlon] for a in (-1, 0, 1) for b in (-1, 0, 1)
                          if (a, b) != (0, 0)])
            rows.append({"year": y + 1, "n": len(Y[y]), "G": float(g),
                         "G_at": [float(lat[w[0]]), float(lon[w[1]])],
                         "cell_ratio": float(p[j, i] / nb)})
        out[label] = rows
        print(label)
        for r in rows:
            print(f"   year {r['year']} ({r['n']} snapshots): G {r['G']:.2f} at "
                  f"{r['G_at'][0]:.1f}, {r['G_at'][1]:.1f}E; cell ratio {r['cell_ratio']:.2f}")
    return out


if __name__ == "__main__":
    main()
