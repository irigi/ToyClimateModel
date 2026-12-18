"""Area, volume, median land height and flooded continent of a world's moments (P10, owner's order
of question 107: report them at 250, 500, 750 and 1000 Myr).

Usage: OMP_NUM_THREADS=1 python3 tools/p10_moments.py worlds/plates_s1 [...]
"""

import csv
import pathlib
import sys

import numpy as np


def stats(path):
    rows = list(csv.DictReader(open(path)))
    c = np.array([r["continental"] == "1" for r in rows])
    z = np.array([float(r["elevation_m"]) for r in rows])
    return c.mean(), (z > 0).mean(), np.median(z[z > 0]), (c & (z <= 0)).mean()


for d in map(pathlib.Path, sys.argv[1:]):
    files = sorted(d.glob("moment_*.csv"), key=lambda p: float(p.stem.split("_")[1]))
    out = []
    for f in files + [d / "moment.csv"]:
        t = f.stem.split("_")[1] if "_" in f.stem else "end"
        a, land, med, fl = stats(f)
        out.append(f"{t}: continental {a:.3f}, land {land:.3f}, median land {med:.0f} m, flooded {fl:.3f}")
    print(f"{d.name}: " + " | ".join(out))
