#!/usr/bin/env python3
"""Does a trial run of a locked world hold? The rows of docs/plans/star-overhead.md, "Trial before the viewer", and nothing else.

Usage: python3 -I tools/star_trial.py RUN DAYS RETURN_CODE     (exit 0: holds, 1: does not)
"""
import json
import math
import pathlib
import sys

import numpy as np

COURANT, ENERGY, WATER = 1.0, 0.5, 1e-3  # -, W/m2, mm/day
GROUND, AIR = (150.0, 350.0), (120.0, 350.0)  # K


def num(x):
    """The program writes what is not finite as null: nothing that can meet a limit."""
    return math.nan if x is None else float(x)


def main(run, days, rc):
    run = pathlib.Path(run)
    rows = [("return code", rc, rc == 0)]
    h = json.loads((run / "run_health.json").read_text())
    planet = json.loads((run / "meta.json").read_text())["planet"]
    d = np.atleast_1d(np.genfromtxt(run / "diagnostics.csv", delimiter=",", names=True))
    day = d["time_s"] / 86400
    rows.append(("last day", float(day[-1]), abs(day[-1] - days) < 1e-6))
    bad = [n for n in d.dtype.names if not np.isfinite(d[n]).all()]
    files = sorted((run / "fields").glob("*.npy")) + sorted((run / "climatology").glob("mean_*.npy"))
    bad += [f.name for f in files if not np.isfinite(np.load(f)).all()]
    rows.append((f"not finite, of {len(d.dtype.names)} columns and {len(files)} maps", bad[:5], not bad and len(files) > 0))
    for name in ("courant_max", "vertical_courant_max"):
        c = {k: num(v) for k, v in h[name].items()}
        rows.append((f"{name}, sigma {c['sigma']:.3f}, {c['lat']:.0f} N {c['lon']:.0f} E, day {c['day']:.1f}", c["value"], c["value"] <= COURANT))
    e = num(h["closure"].get("energy_atm_W_m2"))
    rows.append(("energy closure, W/m2", e, abs(e) <= ENERGY))
    area = 4 * math.pi * planet["radius"] ** 2
    water = (d["latent_energy"] / 2.5e6 + d["surface_water"] + d["cum_runoff"] + d["cum_ocean_uptake"]) / area  # mm
    one = int(np.argmin(abs(day - 1)))
    w = math.nan  # no row at the start and on day 1, or none after it: cannot be met
    if abs(day[0]) < 1e-6 and abs(day[one] - 1) < 1e-6:
        print(f"     first day's water, not judged (question 434): {water[one] - water[0]:+.4f} mm")
        if day[-1] > day[one]:
            w = float(water[-1] - water[one]) / float(day[-1] - day[one])
    rows.append(("water closure from day 1, mm/day", w, abs(w) <= WATER))
    t = h["tested_range"]
    t = {k: {i: num(v) for i, v in (t[k] or {"value": None, "lat": None, "lon": None, "day": None}).items()}
         for k in ("cell_ts_min", "cell_ts_max", "global_ts_min", "global_ts_max")}
    for k, ok in (("cell_ts_min", t["cell_ts_min"]["value"] >= GROUND[0]), ("cell_ts_max", t["cell_ts_max"]["value"] <= GROUND[1])):
        c = t[k]
        rows.append((f"ground {k[8:]}, {c['lat']:.0f} N {c['lon']:.0f} E, day {c['day']:.1f}, K", c["value"], ok))
    air = [np.load(f) for f in files if f.name.startswith("t_") and f.parent.name == "fields"]
    lo, hi = (min(a.min() for a in air), max(a.max() for a in air)) if air else (math.nan, math.nan)
    rows.append((f"air in {len(air)} snapshots, K", (float(lo), float(hi)), bool(lo >= AIR[0] and hi <= AIR[1])))
    print(f"     global ground, not judged: {t['global_ts_min']['value']:.1f} to {t['global_ts_max']['value']:.1f} K, last {d['ts'][-1]:.1f} K")
    print(f"     steps with spectral Courant above 0.8: {h['steps_above_warn']}; largest humidity repair in a step {h['fixer_max']['value']:.1e}")
    for name, value, ok in rows:
        print(f"{'ok  ' if ok else 'MISS'} {name}: {value}")
    holds = all(ok for _, _, ok in rows)
    print("HOLDS" if holds else "DOES NOT HOLD")
    return 0 if holds else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], float(sys.argv[2]), int(sys.argv[3])))
