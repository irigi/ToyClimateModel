#!/usr/bin/env python3
"""Hab 1 with weaker mixing in stable air beside the unchanged run: night half, the last two of five years. Information only, never a tuning.
What counts was written before the run: docs/plans/hab1-columns.md, "Is mixing a part?".

  .venv/bin/python tools/hab1_mixing.py limit     the spread of years 11 to 20 of the unchanged run -> the limits (docs/plans/hab1-mixing-limits.json)
  .venv/bin/python tools/hab1_mixing.py read      years 24 and 25 of both, only with the line "hab1 mixing: open" in the coordinator's file

Limit: each run gives the mean of two years. If nothing but weather lies between the runs, the difference of two such means has the variance
v (1 + r), v = variance of single years, r = correlation from one year to the next. v is the sample's s^2 x (n - 1) / (n - f),
f = 1 + 2 sum (1 - k/n) r^k, because ten correlated years show too little of it. Limit = t(95 %, 9) x sqrt(v (1 + r)).
"""
import json
import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from thai_hab1 import Grid, t975  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
PRICES = pathlib.Path("/home/blue-whale/Projects/tcm-wt-prices/out")
OLD, LONG, WEAK = PRICES / "planets_jan/i3_hab1", PRICES / "planets_jan_hab1_long/i3_hab1", ROOT / "out/hab1_mixing"
LIMITS = ROOT / "docs/plans/hab1-mixing-limits.json"
DOOR = pathlib.Path(os.environ.get("PLANET_DOOR", "/home/blue-whale/Projects/tcm-mail/planet-round-open.txt"))
MAIN = "night: air at 850 hPa less ground [K]"


def year(p):
    """The numbers of one piece (366 days): means of its maps, and the depth of the mixed layer from its daily rows."""
    meta = json.loads((p / "meta.json").read_text())
    clim = json.loads((p / "climatology/sums.json").read_text())
    if clim["count"] * clim["every_steps"] * meta["config"]["dt"] != 366 * 86400:
        raise SystemExit(f"{p}: its means do not cover 366 days")
    g = Grid(meta)

    def m(name, half=None):
        x = np.load(p / "climatology" / f"mean_{name}.npy").astype(float).reshape(len(meta["grid"]["lat"]), -1)
        if not np.isfinite(x).all():
            raise SystemExit(f"{p}: {name} not finite")
        return g.mean(x, half)

    d = np.genfromtxt(p / "diagnostics.csv", delimiter=",", names=True)
    return {MAIN: m("t850", "night") - m("ts", "night"), "night: ground [K]": m("ts", "night"), "night: air at 850 hPa [K]": m("t850", "night"),
            "night: heat down at the ground [W/m2]": m("rlds", "night"), "night: heat up [W/m2]": m("rlus", "night"), "night: sensible, air to ground [W/m2]": -m("shf", "night"),
            "night: vapour, air to ground [W/m2]": -m("lhf", "night"), "night: from ice and snow [W/m2]": -m("sfc_net", "night"), "night: cloud cover": m("clt", "night"),
            "day: ground [K]": m("ts", "day"), "day: sensible, ground to air [W/m2]": m("shf", "day"), "day: evaporation, heat [W/m2]": m("lhf", "day"),
            "day: cloud cover": m("clt", "day"), "planet: ground [K]": m("ts"), "planet: depth of the mixed layer [m]": float(d["pblh"][-366:].mean())}


def spread(x):
    """s, r and the limit of the module's head."""
    n, e = len(x), x - x.mean()
    r = min(max(float(e[1:] @ e[:-1] / (e @ e)), 0.0), 0.9)
    f = 1 + 2 * sum((1 - k / n) * r**k for k in range(1, n))
    s = float(x.std(ddof=1))
    return s, r, t975(n - 1) * s * ((n - 1) / (n - f) * (1 + r)) ** 0.5


def limit():
    rows = [year(OLD / f"y{n}") for n in range(11, 21)]
    out = {}
    print(f"{'years 11 to 20 of the unchanged run':44}{'mean':>10}{'s':>9}{'r':>7}{'limit':>9}{'max |2 y - 2 y|':>17}")
    for k in rows[0]:
        x = np.array([r[k] for r in rows])
        s, r, lim = spread(x)
        two = x.reshape(5, 2).mean(1)
        out[k] = {"mean": float(x.mean()), "s": s, "r": r, "limit": lim}
        print(f"{k:44}{x.mean():10.3f}{s:9.3f}{r:7.2f}{out[k]['limit']:9.3f}{two.max() - two.min():17.3f}")
    return out


def same_but_one_key(a, b):
    """The two runs' own records may differ only in the key, the description, the length and the health record."""
    def flat(x, p=""):
        o = {}
        for k, v in x.items():
            o.update(flat(v, f"{p}{k}.") if isinstance(v, dict) else {p + k: v})
        return o

    a, b = (flat({k: v for k, v in json.loads((p / "meta.json").read_text()).items() if k != "run_health"}) for p in (a, b))
    diff = {k for k in set(a) | set(b) if a.get(k) != b.get(k)} - {"config.description", "config.length"}
    if {k.split(".")[-1] for k in diff} != {"ri_crit"}:
        raise SystemExit(f"the runs differ in more than the one key: {sorted(diff)}")
    return [str(b.get(k)) for k in diff]


def piece(p):
    """Do its books close, is it stable, and is it the unchanged run's settings but for the key? Prints no climate number."""
    h = json.loads((p / "meta.json").read_text())["run_health"]
    e, w, c = h["closure"]["energy_atm_W_m2"], h["closure"]["water_system_mm_day"], h["courant_max"]["value"]
    print(f"{p.parent.name}/{p.name}: energy {e:+.3f} W/m2 (0.5), water {w:+.1e} mm/day (1e-3), Courant {c:.2f} (0.8)")
    if not (abs(e) <= 0.5 and abs(w) <= 1e-3 and c <= 0.8):  # also false for a number that is not finite
        raise SystemExit("NOT SOUND: no reading")
    if WEAK in p.parents:
        same_but_one_key(OLD / "y20", p)


def read():
    door = [x.strip() for x in DOOR.read_text().splitlines()] if DOOR.exists() else []
    for x in ("hab1 long: open", "hab1 mixing: open"):  # the unchanged run's years are closed until its own judged reading
        if x not in door:
            raise SystemExit(f'CLOSED: {DOOR} has no line "{x}"')
    if not list(LONG.glob("reading_*.txt")):
        raise SystemExit(f"CLOSED: the judged reading of the unchanged run is not there ({LONG}/reading_*.txt)")
    lim = json.loads(LIMITS.read_text())
    for p in [LONG / f"y{n}" for n in (24, 25)] + [WEAK / f"y{n}" for n in range(21, 26)]:
        if not (p / "finished").exists():
            raise SystemExit(f"{p} is not finished")
        piece(p)
    print("the one key that differs, in the changed run:", *(same_but_one_key(LONG / f"y{n}", WEAK / f"y{n}") for n in (24, 25)))
    a, b = ([year(r / f"y{n}") for n in (24, 25)] for r in (LONG, WEAK))
    print(f"\n{'years 24 and 25':44}{'unchanged':>10}{'weak':>10}{'change':>9}{'limit':>8}   beyond the spread?")
    d = {}
    for k in a[0]:
        x, y = (np.mean([r[k] for r in z]) for z in (a, b))
        d[k] = float(y - x)
        print(f"{k:44}{x:10.3f}{y:10.3f}{d[k]:+9.3f}{lim[k]['limit']:8.3f}   {'yes' if abs(d[k]) > lim[k]['limit'] else 'no'}")
    big = lim[MAIN]["limit"]
    word = "MIXING (ri_crit, by day and night) IS A PART" if d[MAIN] > big else "THE WRONG WAY" if d[MAIN] < -big else "NOT SHOWN"
    print(f"\n{word} (850 hPa less ground {d[MAIN]:+.2f} K, limit {big:.2f}); of it the ground {-d['night: ground [K]']:+.2f}, the air at 850 hPa {d['night: air at 850 hPa [K]']:+.2f}")
    k, e = "planet: ground [K]", "day: evaporation, heat [W/m2]"
    if abs(d[k]) > max(1.0, lim[k]["limit"]) or abs(d[e]) > max(0.1 * abs(np.mean([r[e] for r in a])), lim[e]["limit"]):
        print("PLANET CHANGED: the day half changed too (planet's ground by more than 1 K or evaporation by more than 10 %, and beyond the spread), so this is not the night's mixing alone")


if __name__ == "__main__":
    if sys.argv[1:] == ["limit"]:
        LIMITS.write_text(json.dumps(limit(), indent=1, ensure_ascii=False) + "\n")
    elif sys.argv[1:2] == ["piece"] and len(sys.argv) == 3:
        piece(WEAK / f"y{int(sys.argv[2])}")
    elif sys.argv[1:] == ["read"]:
        read()
    else:
        raise SystemExit(__doc__)
