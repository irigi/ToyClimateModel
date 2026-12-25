#!/usr/bin/env python3
"""ADDITION MADE AFTER THE START of the information year (advisor, 2026-12-25; docs/plans/lw-info-year.md): does holding the strengths of the 54-term
form at 150 K make a colder top layer cool too much or too little? Offline, on saved columns of the run itself; no sealed column is touched.

    OMP_NUM_THREADS=2 .rrtmg/bin/python tools/lw_info_edge.py TAB HITRAN RUN STEP,LAT_ROW,LON[;..] OUT.json

In each column only the top layer is set to several temperatures; everything else stays. Cooling of that layer line by line (tables from 130 K) and
by the form, clear sky, 400 ppm CO2, no CH4 and N2O (the reference has neither), one temperature per layer in both. The step from 150 K down shows
the edge; the step from 150 K up shows the form's ordinary error inside its range."""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import lw_info_predict as lp  # noqa: E402
from lbl_columns2 import Columns  # noqa: E402

TOP = (135.0, 140.0, 145.0, 150.0, 155.0, 160.0, 170.0)


def main(tab, hitran, run, places, out):
    run, res = pathlib.Path(run), []
    sig = np.array(json.loads((run / "meta.json").read_text())["sigma"])
    h, R = lp.halves(sig), Columns(tab, hitran)
    for x in places.split(";"):
        s, j, i = map(int, x.split(","))
        f = {n: np.load(run / f"fields/{n}_{s:06d}.npy").astype(float) for n in ("t", "q", "ps", "ts")}
        ph, t0, q, ts = h * f["ps"][j, i], f["t"][:, j, i], np.maximum(f["q"][:, j, i], 0), float(f["ts"][j, i])
        temps, r = sorted(set(TOP) | {float(t0[0])}), []
        for a in temps:
            t = np.concatenate([[a], t0[1:]])
            l = R.run(ph, t, q, ts, lp.G, {"c": dict(co2=4e-4)}, both=False)["c_iso"]
            m = lp.radiate([lp.column(ph, t, q, ts)], lp.BARE)[0]
            r.append([a] + [float(lp.cooling(y[None], ph[None])[0, 0]) for y in (l, m)] + [float(y[0, 0]) for y in (l, m)])
            print(x, "top %.1f K: cooling K/day line by line %+.3f, form %+.3f; outgoing %.3f, %.3f" % tuple(r[-1]), flush=True)
        at = {v[0]: v for v in r}[150.0]
        print("  relative to 150 K, line by line | form | form less line by line:", "; ".join("%.0f K %+.3f | %+.3f | %+.3f" % (v[0], v[1] - at[1], v[2] - at[2], v[2] - at[2] - v[1] + at[1]) for v in r), flush=True)
        res.append(dict(step=s, row=j, lon=i, t_top=float(t0[0]), rows=r))
    pathlib.Path(out).write_text(json.dumps(dict(columns="top layer K; cooling line by line, form [K/day]; outgoing line by line, form [W m-2]", places=res), indent=1) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
