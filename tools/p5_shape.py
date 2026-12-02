#!/usr/bin/env python3
"""Stage E of the joint P5 sweep: the shape row of P4 criterion 3 per model year.

    .venv/bin/python -I tools/p5_shape.py NAME=out/<run> [...] [--json f]

For each run and each model year: the zonal-mean total cover from the `clt` snapshots of that
year, the shape test of `tools/q13_cap_report.py` (= `scorecard.earth_energy`), and the
area-weighted cover at 57–80°N. Year 1 includes the spin-up from the jw06 state; the
climatology window of the 1 + 1 runs is year 2. The same test is applied to CERES EBAF cover
regridded to the run's grid (`tools/cre_bands.py`).
"""
import argparse
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import cre_bands  # noqa: E402
from q13_cap_report import shape_test  # noqa: E402
from q13_step1 import Run  # noqa: E402


def band_mean(lat, z, lo, hi):
    m = (lat >= lo) & (lat <= hi)
    w = np.cos(np.radians(lat[m]))
    return float(np.sum(w * z[m]) / np.sum(w))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--json")
    a = ap.parse_args()
    res = {}
    for s in a.runs:
        name, path = s.split("=", 1)
        run = Run(ROOT / path)
        lat = np.asarray(run.lat)
        years = {}
        for t, f in run.snaps("clt"):
            if t <= 0:
                continue  # the initial state
            y = int((t - 1) // run.year)  # a snapshot on the year boundary closes that year
            if y >= 2:
                continue  # the half day after year 2
            z = np.load(f).astype(float).reshape(run.nlat, run.nlon).mean(axis=1)
            years.setdefault(y, []).append(z)
        out = {}
        for y, zs in sorted(years.items()):
            z = np.mean(zs, axis=0)
            ok, notes = shape_test(lat, z)
            out[f"year {y + 1}"] = {"n": len(zs), "shape": bool(ok), "notes": notes,
                                    "cover_57_80N": band_mean(lat, z, 57, 80),
                                    "cover": band_mean(lat, z, -90, 90)}
        cz = np.asarray(cre_bands.zonal_ceres(run.meta["truncation"], len(lat))["clt"])
        ok, notes = shape_test(lat, cz)
        out["CERES"] = {"shape": bool(ok), "notes": notes,
                        "cover_57_80N": band_mean(lat, cz, 57, 80),
                        "cover": band_mean(lat, cz, -90, 90)}
        res[name] = out
    for name, out in res.items():
        print(f"\n{name}")
        for y, r in out.items():
            print(f"  {y}: shape {'pass' if r['shape'] else 'FAIL'}; cover {r['cover']:.3f}; "
                  f"57–80°N {r['cover_57_80N']:.3f}; " + " / ".join(r["notes"]))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
