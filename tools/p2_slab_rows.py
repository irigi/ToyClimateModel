#!/usr/bin/env python3
"""P2 acceptance 5 on a test-world slab run (SPEC.md P2, as restated by the owner on
2026-11-18, closed question 8), from the run's climatology:

- G (SPEC.md §9.5): `tools/scorecard.py`'s storm index on the climatological precipitation;
- no Köppen EF over ice-free ocean: ocean cells whose warmest climatological month has
  T2m < 0 °C (EF) must have annual-mean sea ice > 0.15;
- perennial sea ice (annual-mean concentration ≥ 0.95) only where the annual-mean `tos`
  is within 0.1 K of freezing (T_f 271.35 K).

    .venv/bin/python -I tools/p2_slab_rows.py out/<run> [--json f]

The equilibrium part of the row is `tools/equilibrium.py`.
"""
import argparse
import glob
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from scorecard import storm_index  # noqa: E402

T_FREEZE = 271.35


def field(run, name):
    return np.load(sorted(glob.glob(str(run / f"fields/{name}_*.npy")))[0]).astype(float)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--json")
    a = ap.parse_args()
    run = pathlib.Path(a.run)
    m = json.loads((run / "meta.json").read_text())
    lat = np.degrees(m["grid"]["lat"])
    lon = np.degrees(m["grid"]["lon"])
    shp = (len(lat), len(lon))
    c = run / "climatology"
    p = np.load(c / "mean_precip.npy").astype(float).reshape(shp)
    orog = field(run, "orog").reshape(shp)
    land = field(run, "land").reshape(shp) > 0.5
    g, at = storm_index(p, orog)
    tas_m = np.load(c / "monthly_tas.npy").astype(float).reshape(12, *shp)
    sic = np.load(c / "mean_sic.npy").astype(float).reshape(shp)
    tos = np.load(c / "mean_tos.npy").astype(float).reshape(shp)
    ef = (tas_m.max(axis=0) < 273.15) & ~land
    ef_free = ef & (sic <= 0.15)
    per = (sic >= 0.95) & ~land
    warm = per & (tos > T_FREEZE + 0.1)
    r = {
        "G": float(g), "G_at": [float(lat[at[0]]), float(lon[at[1]])],
        "G_cell_mm_day": float(p[at] * 86400),
        "ef_ocean_cells": int(ef.sum()), "ef_ice_free_cells": int(ef_free.sum()),
        "perennial_cells": int(per.sum()),
        "perennial_tos_max_K": float(tos[per].max()) if per.any() else None,
        "perennial_above_tf_cells": int(warm.sum()),
    }
    r["pass"] = bool(r["G"] <= 2.0 and r["ef_ice_free_cells"] == 0
                     and r["perennial_above_tf_cells"] == 0)
    print(f"{run.name}: G {r['G']:.2f} at {r['G_at'][0]:.1f}°, {r['G_at'][1]:.1f}°E "
          f"({r['G_cell_mm_day']:.1f} mm/day); EF ocean cells {r['ef_ocean_cells']}, "
          f"ice-free {r['ef_ice_free_cells']}; perennial ice {r['perennial_cells']} cells, "
          f"tos max {r['perennial_tos_max_K']:.3f} K, above T_f + 0.1: "
          f"{r['perennial_above_tf_cells']} -> {'PASS' if r['pass'] else 'FAIL'}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()
