#!/usr/bin/env python3
"""Spread between years of the humidity of the driest land on rainless days, pooled within runs. Rule and list were written first:
docs/plans/earth-tuning-dry-spread.md (question 450).

    /home/blue-whale/Projects/ToyClimateModel/.venv/bin/python tools/tuning_dry_spread.py
    ... tools/tuning_dry_spread.py rain     # information only (docs/plans/earth-tuning-years-4-6.md): the same list and formula for the rain there
"""
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import water_budget as wb  # noqa: E402  first: it limits the threads
import numpy as np  # noqa: E402

import tuning_score as ts  # noqa: E402

P = pathlib.Path("/home/blue-whale/Projects")
MAPS, PHYS, VEG, START = P / "tcm-wt-maps/out", P / "tcm-wt-physfix/out/energy_smoothing/earth", P / "tcm-wt-veg/out", P / "tcm-wt-screen/out/tuning/start"
OWN = "start run, 2.4 h, 15 min"
RUNS = {
    "sea repair, 2.4 h, 15 min": {8: MAPS / "ladder/sea/years", 9: MAPS / "ladder/sea/year9", 10: PHYS / "energy_off/y10", 11: PHYS / "energy_off/y11"},
    "the same + energy repair": {y: PHYS / f"energy_on/y{y}" for y in range(8, 12)},
    "sea repair + rain 3a": {y: MAPS / "ladder/rain/cam3/years" for y in (8, 9)},
    "sea repair + rain form IFS": {y: MAPS / "ladder/rain/ifs/years" for y in (8, 9)},
    "rain 3a, old sea": {y: MAPS / "q142/years" for y in (8, 9)},
    "rain form IFS, old sea": {y: MAPS / "q146/years" for y in (8, 9)},
    "sea repair, 12 h, 15 min": {y: VEG / "earth-smoothing/years" for y in (8, 9)},
    "sea repair, plants' resistance": {y: VEG / "plant-resistance/year/years" for y in (8, 9)},
    "long test, 12 h, 10 min": {y: VEG / f"smooth-t42/12h/y{y}" for y in range(9, 14)},
    "long test, 2.4 h, 10 min": {y: VEG / f"smooth-t42/2p4h/y{y}" for y in range(9, 14)},
    "start run, 12 h, 10 min": {y: START / f"t42_12h/y{y}" for y in (15, 16)},
    OWN: {y: START / f"t42_2p4h/y{y}" for y in (13, 14)},
}


def pooled(values):
    """(s, degrees of freedom) of {run: [value of each year]}: each year against its own run's mean."""
    d = sum(len(v) - 1 for v in values.values())
    return math.sqrt(sum((x - np.mean(v)) ** 2 for v in values.values() for x in v) / d), d


def physics(run):
    c = json.loads((run / "meta.json").read_text())["config"]
    return json.dumps([c["physics"], c["dynamics"], c["diffusion"], c["dt"], c["system"], c["surface"], c.get("moisture"), c.get("truncation")], sort_keys=True)


def check(name, folders):
    """Rules 3 and 5 of the page: every folder ended with code 0, and all folders of a run have the same settings."""
    for r in folders:
        if (r.parent / f"{r.name}.done").read_text().split()[:1] != ["0"]:
            raise SystemExit(f"{r}: not ended with code 0")
    if len({physics(r) for r in folders}) != 1:
        raise SystemExit(f"{name}: the folders do not have the same settings")


def values(run, years):
    """{year: humidity} of the wanted years; every condition of the rule that can be read is checked."""
    dt = json.loads((run / "meta.json").read_text())["config"]["dt"]
    t = np.concatenate([np.load(f) for f in sorted((run / "weather/time").glob("*.npy"))]) / ts.DAY / ts.YEAR
    _, _, w, _, _, reg = wb.observed()
    ps = np.load(wb.DATA / "out/q56/gate_view/climatology/monthly_ps.npy").astype(float).mean(0)
    rh = wb.rainless(run, {ts.DRIEST: reg[ts.DRIEST]}, w, wb.level_weights(ps), True)
    out = {}
    for y in years:
        hours = int(((t > y - 1 + 1e-9) & (t <= y + 1e-9)).sum())
        v = rh[f"{y}|24 h|{ts.DRIEST}"]
        if hours not in (8766, 8765) or v["snapshots"] not in (73, 74):
            raise SystemExit(f"{run}, year {y}: {hours} hours, {v['snapshots']} snapshots (step {dt})")
        out[y] = v["rh"]
    return out


def rain(run, years):
    """{year: rain of the driest land, mm/yr} from the hourly stream (mm/day)."""
    _, _, w, _, _, reg = wb.observed()
    m = reg[ts.DRIEST]
    w = np.broadcast_to(w, m.shape)
    got = {y: [0.0, 0] for y in years}
    for f in sorted((run / "weather/time").glob("*.npy")):
        t = np.atleast_1d(np.load(f)) / ts.DAY / ts.YEAR
        x = (np.load(run / "weather/precip" / f.name).astype(float).reshape(len(t), *m.shape) * w)[:, m].sum(1) / w[m].sum()
        for y in years:
            k = (t > y - 1 + 1e-9) & (t <= y + 1e-9)
            got[y][0] += x[k].sum()
            got[y][1] += int(k.sum())
    if any(n not in (8766, 8765) for _, n in got.values()):
        raise SystemExit(f"{run}: not whole years {got}")
    return {y: a / n * ts.YEAR for y, (a, n) in got.items()}


def main_rain():
    v = {}
    for name, years in RUNS.items():
        check(name, set(years.values()))
        got = {}
        for r in dict.fromkeys(years.values()):
            got |= rain(r, [y for y, q in years.items() if q == r])
        v[name] = list(got.values())
        print(f"{name}: " + ", ".join(f"y{y} {x:.0f}" for y, x in sorted(got.items())), flush=True)
    for word, d in (("", v), ("without the start run's own two years: ", {k: x for k, x in v.items() if k != OWN})):
        s, n = pooled(d)
        print(f"{word}s = {s:.1f} mm/yr, {n} degrees of freedom; s/sqrt(3) = {s / math.sqrt(3):.1f}")


def main():
    v = {}
    for name, years in RUNS.items():
        check(name, set(years.values()))
        got = {}
        for r in dict.fromkeys(years.values()):
            got |= values(r, [y for y, q in years.items() if q == r])
        v[name] = list(got.values())
        print(f"{name}: " + ", ".join(f"y{y} {x:.4f}" for y, x in sorted(got.items())) + f"; mean {np.mean(v[name]):.4f}", flush=True)
    s, d = pooled(v)
    print(f"s = {s:.6f}, {sum(map(len, v.values()))} years, {len(v)} runs, {d} degrees of freedom")
    s1, d1 = pooled({k: x for k, x in v.items() if k != OWN})
    print(f"information only: without the start run's own two years {s1:.6f}, {d1} degrees of freedom")
    for n in (2, 3):
        print(f"limit for the mean of {n} years: 0.347 + s/sqrt({n}) = {0.347 + s / math.sqrt(n):.6f}")


if __name__ == "__main__":
    main_rain() if sys.argv[1:] == ["rain"] else main()
