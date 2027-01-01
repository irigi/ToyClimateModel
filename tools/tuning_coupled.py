#!/usr/bin/env python3
"""The two runs after the Earth tuning: the coupled run (T42, 8 threads, 30 h) and the 400/800 ppm pair (T21, 4 + 4 threads).
Rules: docs/plans/earth-coupled-after-tuning.md and docs/plans/co2-pair-after-tuning.md. Nothing here starts a run.

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/tuning_coupled.py plan coupled|co2pair        # out/tuning/SET: program, start states, checksums, a trial of every case
    $P tools/tuning_coupled.py compare CASE_A CASE_B       # two resolved cases (meta.json), every key that differs
    $P tools/tuning_coupled.py join SET LANE YEAR1 YEAR2   # finished yearly pieces in one folder, for equilibrium.py and scorecard.py;
                                                           # its run health is that of all years, not of the last
    then, ONLY on the coordinator's word, with TUNING_TOOL=tools/tuning_coupled.py in front:
    TUNING_SET=coupled TUNING_DAY=108000 bash cases/bench/tuning/run.sh start      # 108000 s = 30 h
    TUNING_SET=co2pair bash cases/bench/tuning/run.sh start

It uses tools/tuning_rounds.py and tools/tuning_start.py for the state (copied, `conserve_energy = true` added to its record, nothing else),
the checksums and the checks of step, smoothing, repairs, constants and last day. Added here, after every piece, the stops of December's chain
(out/q56/coupled_continue.sh): a step above Courant number 1, a value that is not finite, and for the coupled run a heat residual of the
sea above 1e-3 W/m2 (SPEC.md P6a). The global temperature stops nothing.
"""
import json
import os
import pathlib
import re
import sys

import numpy as np

import tuning_rounds as tr
import tuning_score as score
import tuning_start as ts

DEC = ts.ROOT.parent / "ToyClimateModel/out/q56"
# lane: case, saved state, its last model year, number of years at most, threads, step [s]
SETS = {
    "coupled": {"coupled_t42": ("coupled_t42", DEC / "coupled/c5/restart", 100, 40, 8, 900.0)},
    "co2pair": {f"pair_{c}": (f"pair_t21_{c}", DEC / "slab_t21_400/restart", 75, 30, 4, 1200.0) for c in (400, 800)},
}
HEAT = 1e-3  # W/m2
FINAL = 3  # the code by which the run script knows a stop that is a result: the year is never computed again
rounds_lanes = tr.lanes


def make(name):
    return {k: tr.lane((case, 8640.0, dt), src, last, n, False, threads, None) for k, (case, src, last, n, threads, dt) in SETS[name].items()}


def lanes(name):
    """As tuning_rounds.lanes; the December states have no energy repair in their record yet."""
    d = rounds_lanes(name)
    ts.LANES = {k: (*v[:5], False) for k, v in ts.LANES.items()}
    return d


def case(d, name, year, file):
    """The case with the dates of one model year; nothing else changes. Replaces tuning_rounds.case, which wants an hourly stream."""
    v, year = d[name], int(year)
    if not v["years"][0] <= year <= v["years"][1]:
        raise SystemExit(f"{name}: year {year} is not in the plan")
    t = (ts.ROOT / f"cases/bench/tuning/{v['case']}.toml").read_text()
    for key, day in (("start", year - 1), ("length", year)):
        t, n = re.subn(rf'(?m)^{key} = "[0-9.]+day"', f'{key} = "{day * ts.YEAR:.2f}day"', t)
        if n != 1:
            raise SystemExit(f"{v['case']}: {n} lines with {key}")
    pathlib.Path(file).write_text(f"# made by tools/tuning_coupled.py from cases/bench/tuning/{v['case']}.toml: model year {year}\n{t}")


def after(d, piece, name, year):
    """Step, repairs, constants, files (as in the tuning), then the stops."""
    tr.after(d, piece, name, year)
    piece = pathlib.Path(piece)
    meta, h = json.loads((piece / "meta.json").read_text()), json.loads((piece / "run_health.json").read_text())
    x = np.genfromtxt(piece / "diagnostics.csv", delimiter=",", names=True)
    bad = [f"{h[k]} {k.replace('_', ' ')} 1.0" for k in ("steps_above_limit", "vertical_steps_above_limit") if h[k]]
    bad += [f"{k} not finite" for k in ("ts", "energy", "surface_energy", "cum_toa_net") if not np.isfinite(x[k]).all()]
    if meta["config"]["surface"].get("wind_ocean"):
        seconds, area = x["time_s"][-1] - x["time_s"][0], 4 * np.pi * meta["planet"]["radius"] ** 2
        gain = {k: (x[k][-1] - x[k][0]) / seconds / area for k in ("surface_energy", "cum_sfc_net", "cum_qflux", "cum_ice_cap")}
        heat = gain["surface_energy"] - gain["cum_sfc_net"] - gain["cum_qflux"] - gain["cum_ice_cap"]
        if not abs(heat) <= HEAT:
            bad.append(f"heat residual of the sea and land {heat:.2e} W/m2, limit {HEAT:g}")
    if bad:
        print(f"{piece}: STOP: {'; '.join(bad)}")
        sys.exit(FINAL)


def plan(name):
    tr.case, tr.lanes = case, lanes
    tr.plan(name, lambda: make(name))
    files = ["tools/tuning_coupled.py", "cases/bench/tuning/run.sh", *(f"cases/bench/tuning/{v[0]}.toml" for v in SETS[name].values())]
    with open(tr.out(name) / "run.sha256", "a") as f:
        f.writelines(f"{ts.sha(ts.ROOT / p)}  {p}\n" for p in files)


def compare(a, b):
    def flat(x, p=""):
        return {k2: v2 for k, v in x.items() for k2, v2 in (flat(v, f"{p}{k}.") if isinstance(v, dict) else {p + k: v}).items()}
    a, b = (flat(json.loads((pathlib.Path(f) / "meta.json").read_text())["config"]) for f in (a, b))
    for k in sorted(a.keys() | b.keys()):
        if a.get(k) != b.get(k):
            print(f"{k} | {str(a.get(k, 'not named'))[:110]} | {str(b.get(k, 'not named'))[:110]}")
    print(f"{sum(a.get(k) == b.get(k) for k in a.keys() | b.keys())} keys equal")


def join(name, lane, first, last):
    first, last = int(first), int(last)
    tr.finished(tr.out(name) / lane, range(first, last + 1))
    pieces = [tr.out(name) / lane / f"y{y}" for y in range(first, last + 1)]
    o = score.join(tr.out(name) / f"joined/{lane}_y{first}_{last}", pieces)
    meta = json.loads((o / "meta.json").read_text())
    meta["run_health"] = health([json.loads((p / "run_health.json").read_text()) for p in pieces])
    (o / "meta.json").write_text(json.dumps(meta))
    print(o)


def health(years):
    """One record for all years: largest values, sums of steps, the closures of the worst year. The join alone would keep the last year's."""
    h = dict(years[-1])
    for k in ("courant_max", "vertical_courant_max", "fixer_max", "top_wind_max"):
        h[k] = max((y[k] for y in years), key=lambda x: x["value"])
    for k in ("steps", "steps_above_warn", "steps_above_limit", "vertical_steps_above_warn", "vertical_steps_above_limit"):
        h[k] = sum(y[k] for y in years)
    for k in ("warn", "limit"):
        h[f"fraction_above_{k}"] = h[f"steps_above_{k}"] / h["steps"]
    for k in ("daily_courant_max", "daily_vertical_courant_max"):  # one value a day; a day cut by the end of a year stands in both
        days = {}
        for y in years:
            for i, x in enumerate(y[k], int(y["first_day"])):
                days[i] = max(x, days.get(i, 0.0))
        h[k] = [days[i] for i in sorted(days)]
    h["longest_above_limit"], h["first_day"] = max(y["longest_above_limit"] for y in years), years[0]["first_day"]
    h["closure"] = {k: max((y["closure"][k] for y in years), key=abs) for k in h["closure"]}
    return h


if __name__ == "__main__":
    a, name = sys.argv[1:], os.environ.get("TUNING_SET", "")
    if len(a) == 2 and a[0] == "plan" and a[1] in SETS:
        plan(a[1])
    elif len(a) == 3 and a[0] == "compare":
        compare(*a[1:])
    elif len(a) == 5 and a[0] == "join" and a[1] in SETS:
        join(*a[1:])
    elif a == ["lanes"] and name in SETS:
        for k, v in lanes(name).items():
            print(k, *v["years"], v["threads"])
    elif len(a) == 4 and a[0] == "case" and name in SETS:
        case(lanes(name), *a[1:])
    elif len(a) == 4 and a[0] == "after" and name in SETS:
        after(lanes(name), *a[1:])
    else:
        raise SystemExit(__doc__)
