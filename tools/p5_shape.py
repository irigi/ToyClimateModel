#!/usr/bin/env python3
"""Stage E of the joint P5 sweep: the shape row of P4 criterion 3 per model year.

    .venv/bin/python -I tools/p5_shape.py NAME=out/<run> [...] [--json f]

For each run and each model year: the zonal-mean total cover from the `clt` snapshots of that
year, the shape test of `tools/q13_cap_report.py` (= `scorecard.earth_energy`), and the
area-weighted cover at 57–80°N. Year 1 includes the spin-up from the jw06 state; the
climatology window of the 1 + 1 runs is year 2. The same test is applied to CERES EBAF cover
regridded to the run's grid (`tools/cre_bands.py`).

Runs without `clt` snapshots (the T21 sweep cases) use the `cl` snapshots with the model's
maximum-random overlap (`q13_v4.total_cover`). The model's `clt` comes from the radiation step and
lags the `cl` snapshot, but on t42_d7, which has both, the yearly zonal means of the two agree to
0.0023 with the same shape verdicts (P5 step 3, 2026-12-03). The source is recorded per run.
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
from q13_v4 import total_cover  # noqa: E402


def band_mean(lat, z, lo, hi):
    m = (lat >= lo) & (lat <= hi)
    w = np.cos(np.radians(lat[m]))
    return float(np.sum(w * z[m]) / np.sum(w))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--json")
    ap.add_argument("--years", type=int, default=2,
                    help="model years to report (6 for the stage-F gate, 1 + 5); with more than "
                         "two, also the mean of years 2..N (the gate's climatology window)")
    a = ap.parse_args()
    res = {}
    for s in a.runs:
        name, path = s.split("=", 1)
        run = Run(ROOT / path)
        lat = np.asarray(run.lat)
        years = {}
        src = "clt" if run.snaps("clt") else "cl"
        for t, f in run.snaps(src):
            if t <= 0:
                continue  # the initial state
            y = int((t - 1) // run.year)  # a snapshot on the year boundary closes that year
            if y >= a.years:
                continue  # the half day after the last year
            x = np.load(f).astype(float)
            if src == "cl":
                x = total_cover(x.reshape(x.shape[0], -1))
            z = x.reshape(run.nlat, run.nlon).mean(axis=1)
            years.setdefault(y, []).append(z)
        out = {"source": src}
        if a.years > 2:
            years[f"2-{a.years}"] = [z for y in range(1, a.years) for z in years.get(y, [])]
        for y, zs in sorted(years.items(), key=lambda kv: (isinstance(kv[0], str), str(kv[0]))):
            z = np.mean(zs, axis=0)
            ok, notes = shape_test(lat, z)
            key = f"years {y}" if isinstance(y, str) else f"year {y + 1}"
            out[key] = {"n": len(zs), "shape": bool(ok), "notes": notes,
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
        print(f"  (from {out['source']} snapshots)")
        for y, r in out.items():
            if y == "source":
                continue
            print(f"  {y}: shape {'pass' if r['shape'] else 'FAIL'}; cover {r['cover']:.3f}; "
                  f"57–80°N {r['cover_57_80N']:.3f}; " + " / ".join(r["notes"]))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
