#!/usr/bin/env python3
"""P10: how high the land of generated worlds stands, against the pass rule of docs/plans/p10-land-height-rule.md.

  tools/p10_land_height.py table [--verdict] [--json OUT] WORLD [WORLD ...]
      WORLD: folder of `toyclim world generate` (moment.csv, world.json; with --history also history/).
      Rows 1 to 7 and 9 per world, their middle and their worst, and what the rule says. Without --verdict this is a
      trial on all worlds given, and the closed seeds are refused. With --verdict exactly the guards' seeds must be
      given; the deciding (and printed) rows are read on those of them that are the verdict's seeds, which need their
      history (row 1: the moment at 250 Myr), the guards on all. Row 8 (the fine map) is not read here.
  tools/p10_land_height.py baseline --word TEXT [--threads N] [--out DIR]
      NOT TO BE STARTED without the owner's yes to the rule and the coordinator's word (TEXT, kept in the record).
      Once, before any plate rule is touched: builds the program, makes the guards' seeds with today's rules, prints
      ONLY the guards' numbers, writes their limits into the limits' file and closes the folder. The program's own
      words go into log files in that folder, which are closed with it.
  tools/p10_land_height.py chance WORLD [WORLD ...]
      The guards tried out on known worlds: allowances, how often a harmless change breaks a guard, and how much worse
      a guard must get before it is seen in 80 % of cases.
  tools/p10_land_height.py earth EARTH
      The same numbers for Earth's moment (moment.csv of `toyclim world earth-moment`), and with its sea moved.
  tools/p10_land_height.py selftest [--earth EARTH] [--today WORLD ...]
      Made-up worlds with known answers, the verdict, the baseline with a stand-in for the program; with --earth Earth
      against the numbers in the limits' file; with --today the middles of the nine known worlds against those there.

All limits, seeds and their status come from one file (--limits, docs/plans/p10-land-height-limits.json); the code knows none.

On the tiles, by area (areas and common edges of the Voronoi cells of the tiles' centres). Heights are above the moment's sea.
- land: height > 0, share of the globe [%]; below_500, above_1000: share of the land [%];
- top_1: the height above which 1 % of the globe lies [m]; top_1_at_sea: share of that ground on tiles with a sea neighbour [%];
- continental: tiles of continental crust, share of the globe [%];
- width_top_tenth: 2 x area / outline of the highest tenth of the land [km]. The outline follows the tiles' edges, so a
  width comes out about a fifth too small; compare it only between maps on these tiles.
- t42_below_500: the map of the nearest tile on 0.25 degrees, cut to spherical harmonics up to degree 42; share of the
  land of the uncut map whose cut height is below 500 m [%].

Two sets of seeds: `verdict_seeds`, on which the deciding rows are read, and `guard_seeds`, which hold those and more
(question 440). All of them are closed until the verdict.

Limits from today's rules (guards; question 439): the middle of the baseline's worlds (as many as `guard_seeds`) plus an
allowance for the DIFFERENCE of two middles of so many. Two sets of so many whole worlds are drawn, with repeats, from the
baseline's, again and again; the allowances of all guarded sides have the same rank among their differences, and one draw
in `drawn_one_in_for` breaks any of them. That is rarer than the wanted chance (`one_in`) because worlds drawn from a set
scatter less than new ones will, and because fixed limits break too: `chance` tries it out.
Where a row has a fixed limit too, the stricter one holds. If today's middle itself lies outside the fixed limits,
today's limits fall away for that row, and it must come to lie between Earth's own number and the fixed limit there.
"""
import argparse
import csv
import datetime
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from scipy.spatial import SphericalVoronoi, cKDTree

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from g2_tiles_round import areas, quantile, truncated  # noqa: E402

LIMITS = ROOT / "docs/plans/p10-land-height-limits.json"
BASELINE = ROOT / "out/worldtiles/baseline_411_450"
KM = 6371.0
KEYS = {"below_500": ("land below 500 m [%]", 1), "above_1000": ("land above 1000 m [%]", 1),
        "t42_below_500": ("T42: land below 500 m [%]", 1), "top_1": ("highest 1 % starts at [m]", 0),
        "top_1_at_sea": ("... of it at the sea [%]", 1), "continental": ("continental crust [%]", 1),
        "width_top_tenth": ("width, highest tenth [km]", 0), "land": ("land, share of globe [%]", 1)}


class Tiles:
    """Geometry of the tiles: share of the sphere, common edges, nearest tile of every 0.25 degree pixel."""

    def __init__(self, x):
        self.x = x
        sv = SphericalVoronoi(x, threshold=1e-9)
        sv.sort_vertices_of_regions()
        a = sv.calculate_areas()
        assert abs(a.sum() / (4 * np.pi) - 1) < 1e-6, "areas of the tiles do not make the sphere"
        self.a = a / a.sum()
        sides = {}
        for k, r in enumerate(sv.regions):
            for p, q in zip(r, r[1:] + r[:1]):
                sides.setdefault((min(p, q), max(p, q)), []).append(k)
        e = [(*v, 2 * KM * np.arcsin(np.linalg.norm(sv.vertices[p] - sv.vertices[q]) / 2))
             for (p, q), v in sides.items() if len(v) == 2]
        e = [s for s in e if s[2] > 1.0]  # touching in a corner only
        self.i, self.j = (np.array([s[k] for s in e]) for k in (0, 1))
        self.length = np.array([s[2] for s in e])
        assert len(e) == 3 * len(x) - 6, "edges of the icosphere"
        la, lo = np.radians(90 - (np.arange(720) + 0.5) / 4), np.radians((np.arange(1440) + 0.5) / 4)
        la, lo = np.meshgrid(la, lo, indexing="ij")
        p = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1).reshape(-1, 3)
        self.cell = cKDTree(x).query(p)[1].reshape(720, 1440)
        self.w = areas(720)


def numbers(t, z, continental):
    """The rows of one moment; z in metres above its sea."""
    if not (np.isfinite(z).all() and (z > 0).any() and (z <= 0).any()):
        sys.exit("a moment without land, without sea, or with a missing height")
    a, land = t.a, z > 0
    s = a[land].sum()
    shore = np.zeros(len(z), bool)
    m = land[t.i] != land[t.j]
    shore[t.i[m]] = shore[t.j[m]] = True
    top = quantile(z, a, 0.99)
    hi = land & (z >= top)
    ten = land & (z >= quantile(z[land], a[land], 0.9))
    outline = t.length[ten[t.i] != ten[t.j]].sum()
    f = z[t.cell]
    cut, p = truncated(f, t.w), f > 0
    return {"land": 100 * s, "below_500": 100 * a[land & (z < 500)].sum() / s, "above_1000": 100 * a[z > 1000].sum() / s,
            "top_1": top, "top_1_at_sea": 100 * a[hi & shore].sum() / a[hi].sum(),
            "continental": 100 * a[continental].sum(),
            "width_top_tenth": 2 * a[ten].sum() * 4 * np.pi * KM**2 / outline,
            "t42_below_500": 100 * t.w[p & (cut < 500)].sum() / t.w[p].sum()}


def moment(world):
    """Tile centres, heights and continental crust of the last moment."""
    with open(pathlib.Path(world) / "moment.csv") as f:
        rows = list(csv.DictReader(f))
    la, lo = (np.radians([float(r[k]) for r in rows]) for k in ("lat_deg", "lon_deg"))
    x = np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]
    return x, np.array([float(r["elevation_m"]) for r in rows]), np.array([float(r["continental"]) > 0 for r in rows])


def geometry(x, known=[]):
    """The tiles of these centres; the last ones are kept, every world of a level has the same."""
    if not known or known[0].x.shape != x.shape or np.abs(known[0].x - x).max() > 1e-6:
        known[:] = [Tiles(x)]
    return known[0]


def report(world):
    return json.loads((pathlib.Path(world) / "world.json").read_text())["report"]


def right_kind(world, limits):
    """The rule is for one kind of world (size, water, length); a plate rule may differ, these may not."""
    s = json.loads((pathlib.Path(world) / "world.json").read_text())["source"]["settings"]
    for k, want in limits["worlds"].items():
        v = s
        for part in k.split("."):
            v = v[part]
        if v != want:
            sys.exit(f"{world}: {k} is {v}, the rule is for {want}")


def all_decided(limits):
    waits = [r["row"] for r in limits["rows"] if r["kind"] != "printed" and r["status"] != "decided"]
    if waits:
        sys.exit(f"rows {', '.join(waits)} are not decided: the verdict's seeds stay closed")


def saved_moments(world, last):
    h = pathlib.Path(world) / "history/history.json"
    return {last} | ({m["time_myr"] for m in json.loads(h.read_text())["moments"]} if h.exists() else set())


def read(world, times, last):
    """{time: numbers} of a world; a time that was not saved is left out."""
    world = pathlib.Path(world)
    end = report(world)["time_myr"]
    if abs(end - last) > 1e-6:
        sys.exit(f"{world}: ends at {end} Myr, the rule is for {last}")
    x, z, c = moment(world)
    t = geometry(x)
    out = {last: numbers(t, z, c)}
    h = world / "history"
    if (h / "history.json").exists():
        saved = [m["time_myr"] for m in json.loads((h / "history.json").read_text())["moments"]]
        e, cc = np.load(h / "elevation.npy", mmap_mode="r"), np.load(h / "continental.npy", mmap_mode="r")
        if abs(saved[-1] - last) > 1e-6 or np.abs(e[-1] - z).max() > 0.1:
            sys.exit(f"{world}: history and moment.csv are not of one run")
        for q in times:
            k = int(np.argmin(np.abs(np.array(saved) - q)))
            if q != last and saved[k] == q:
                out[q] = numbers(t, np.array(e[k], float), np.array(cc[k]) > 0)
    return out


def guarded(limits):
    """The sides with a limit from today, [(key, +1 bad above or -1 bad below)]."""
    return [(r["key"], 1 if s == "high" else -1) for r in limits["rows"] for s in r.get("from_today", [])]


def allowances(values, sides, a, seen=0.8):
    """[(allowance, extra worsening seen in `seen` of cases)] per side, from the worlds' numbers {key: [per world]}."""
    keys = sorted({k for k, _ in sides})
    v = np.array([values[k] for k in keys]).T
    asked = a["drawn_one_in_for"][str(a["one_in"])]
    r = np.random.default_rng(a["random_seed"])

    def middles():  # whole worlds are drawn, so that what goes together in a world stays together
        return np.median(v[r.integers(0, len(v), (a["draws"], a["worlds"]))], axis=1)

    d = middles() - middles()
    d = np.array([d[:, keys.index(k)] * g for k, g in sides]).T
    s = np.sort(d, axis=0)
    lo, hi = 0, len(d) - 1
    while lo < hi:  # the lowest common rank at which the sides together are broken no more often than asked
        m = (lo + hi) // 2
        if (d > s[m]).any(axis=1).mean() <= 1 / asked:
            hi = m
        else:
            lo = m + 1
    return [(float(s[lo, k]), float(s[lo, k] - np.quantile(d[:, k], 1 - seen))) for k in range(len(sides))]


def made_baseline(values, limits):
    """The baseline's block for the limits' file: per key and side the allowance; with it the limits as they now hold."""
    sides = guarded(limits)
    a = allowances(values, sides, limits["allowance"])
    b = {"values": values, "allowance": {k: {} for k, _ in sides}, "limits_now": {}}
    for (k, g), (x, _) in zip(sides, a):
        b["allowance"][k]["high" if g > 0 else "low"] = x
    for r in limits["rows"]:
        if "from_today" in r:
            lo, hi, _ = bounds(r, {"baseline": b})
            b["limits_now"][r["key"]] = {s: x for s, x in (("low", lo), ("high", hi)) if np.isfinite(x)}
    return b


def bounds(row, limits):
    """(low, high, why it waits) of a row: the fixed limits and, for guards, those from the baseline."""
    lo, hi = row.get("low", -np.inf), row.get("high", np.inf)
    if "from_today" not in row:
        return lo, hi, None
    b = limits.get("baseline")
    if not b:
        return lo, hi, "the baseline"
    today = float(np.median(b["values"][row["key"]]))
    if today > hi:
        return row["earth"], hi, None
    if today < lo:
        return lo, row["earth"], None
    if "low" in row["from_today"]:
        lo = max(lo, today - b["allowance"][row["key"]]["low"])
    if "high" in row["from_today"]:
        hi = min(hi, today + b["allowance"][row["key"]]["high"])
    return lo, hi, None


def judge(limits, middles, trial=None):
    """What the rule says to the middles {(key, time): value or None}: a line per row and time, and the verdict."""
    lines, decides, guards, missing = [], [], [], []
    for r in limits["rows"]:
        lo, hi, waits = bounds(r, limits)
        for q in r["moments_myr"]:
            v = middles.get((r["key"], q))
            if v is None or (waits and r["kind"] != "printed"):
                word = "not read" if v is None else f"waits for {waits}"
                if r["kind"] != "printed":
                    missing.append(f"row {r['row']} at {q} Myr {word}")
            elif r["kind"] == "printed":
                word = "printed"
            elif r["kind"] == "guard":
                guards.append(lo <= v <= hi)
                word = "held" if guards[-1] else "BROKEN"
            else:
                ok, now = lo <= v <= hi, r["today"].get(str(q))
                # nearer to Earth than today; a moment without a number for today does not count for "better"
                seen = round(v, KEYS[r["key"]][1])  # 'today' is written with these digits
                near = ok or (now is not None and (seen > now if "low" in r else seen < now))
                decides.append((ok, near))
                word = "met" if ok else "missed" + (", nearer to Earth than today" if near else "")
            lines.append((r, q, v, lo, hi, word))
    if trial:
        verdict = f"no verdict: {trial}"
    elif missing:
        verdict = "no verdict: " + "; ".join(missing)
    elif not all(guards):
        verdict = "NOT PASSED: a guard is broken"
    elif all(ok for ok, _ in decides):
        verdict = "PASSED (rows of this tool; the older acceptance is apart)"
    else:
        verdict = "better, not passed" if all(near for _, near in decides) else "NOT PASSED, not better"
    undecided = sorted({r["status"] for r in limits["rows"] if r["kind"] != "printed" and r["status"] != "decided"})
    return lines, verdict + (f"   [limits not decided yet: {'; '.join(undecided)}]" if undecided else "")


def limits_of(path):
    d = json.loads(pathlib.Path(path).read_text())
    for r in d["rows"]:
        if r["key"] not in KEYS or r["kind"] not in ("decides", "guard", "printed") or not set(r.get("from_today", [])) <= {"low", "high"}:
            sys.exit(f"{path}: row {r['row']}: unknown key, kind or side")
        if r["kind"] != "printed" and not ({"low", "high"} & r.keys() or r.get("from_today")):
            sys.exit(f"{path}: row {r['row']} judges without a limit")
        if r["kind"] == "decides" and (len({"low", "high"} & r.keys()) != 1 or "from_today" in r):
            sys.exit(f"{path}: row {r['row']}: a deciding row has one side, from Earth")
    if str(d["allowance"]["one_in"]) not in d["allowance"]["drawn_one_in_for"]:
        sys.exit(f"{path}: one in {d['allowance']['one_in']} was not tried out: find its number with 'chance' and add it to drawn_one_in_for")
    if not set(d["verdict_seeds"]) <= set(d["guard_seeds"]) or len(set(d["guard_seeds"])) != len(d["guard_seeds"]):
        sys.exit(f"{path}: the guards' seeds must hold the verdict's, each once")
    if d["allowance"]["worlds"] != len(d["guard_seeds"]):
        sys.exit(f"{path}: the allowance is for {d['allowance']['worlds']} worlds, the guards have {len(d['guard_seeds'])}")
    return d


def its_worlds(limits, row, worlds, verdict_run):
    """The worlds {seed: numbers} a row is read on: in a verdict the guards on all, the others on the verdict's seeds."""
    few = verdict_run and row["kind"] != "guard"
    return [w for s, w in worlds.items() if not few or s in limits["verdict_seeds"]]


def middles_of(limits, worlds, verdict_run):
    out = {}
    for r in limits["rows"]:
        its = its_worlds(limits, r, worlds, verdict_run)
        for q in r["moments_myr"]:
            v = [w[q][r["key"]] for w in its if q in w]
            # a row counts only when every one of its worlds has the moment
            out[r["key"], q] = float(np.median(v)) if len(v) == len(its) else None
    return out


def shown(key, v):
    d = KEYS[key][1]
    return "-" if v is None else f"{v:.{d + 1 if d else 0}f}"


def worst(row, v):
    """The world farthest on the bad side; both ends where both sides are bad or none is."""
    sides = {s for s in ("low", "high") if s in row} | set(row.get("from_today", []))
    if not v:
        return "-"
    if len(sides) == 1:
        return shown(row["key"], min(v) if "low" in sides else max(v))
    return f"{shown(row['key'], min(v))} / {shown(row['key'], max(v))}"


def table(limits, names, verdict_run):
    seeds = [report(n)["seed"] for n in names]
    if len(set(seeds)) != len(seeds):
        sys.exit("a seed is given twice")
    closed = sorted(set(seeds) & set(limits["guard_seeds"]))
    if verdict_run and sorted(seeds) != sorted(limits["guard_seeds"]):
        sys.exit(f"the verdict is for the seeds {limits['guard_seeds']}, all of them and no other; given {seeds}")
    if verdict_run and not limits.get("baseline"):
        sys.exit("no verdict before the baseline: the guards have no limits yet, the seeds stay closed")
    if verdict_run:
        all_decided(limits)
        same = [json.loads((pathlib.Path(n) / "world.json").read_text())["source"]["settings"] for n in names]
        if any(k != same[0] for k in same):
            sys.exit("the worlds were not made with the same settings")
        for s, n in zip(seeds, names):
            lacks = [q for r in limits["rows"] if r["kind"] == "guard" or s in limits["verdict_seeds"] for q in r["moments_myr"] if q not in saved_moments(n, limits["history_myr"])]
            if lacks:
                sys.exit(f"{n}: no moment at {sorted(set(lacks))} Myr; nothing was read (generate with --history 2.5)")
    if closed and not verdict_run:
        sys.exit(f"seeds {closed} are closed until the verdict (--verdict)")
    times = sorted({q for r in limits["rows"] for q in r["moments_myr"]})
    for n in names:
        right_kind(n, limits)
    worlds = {s: read(n, times, limits["history_myr"]) for s, n in zip(seeds, names)}
    middles = middles_of(limits, worlds, verdict_run)
    lines, verdict = judge(limits, middles, None if verdict_run else f"a trial on the seeds {seeds}")
    print("%-3s %-27s %4s %7s %7s %8s %17s  %-18s" % ("row", "", "Myr", "Earth", "today", "middle", "worst (low / high)", "limit"))
    for r, q, v, lo, hi, word in lines:
        its = its_worlds(limits, r, worlds, verdict_run)
        all_ = [w[q][r["key"]] for w in its if q in w]
        lim = " ".join(f"{s} {shown(r['key'], x)}" for s, x in ((">=", lo), ("<=", hi)) if np.isfinite(x))
        few = f" ({len(all_)} of {len(its)} worlds have it)" if len(all_) < len(its) else f" ({len(its)} worlds)"
        print(f"{r['row']:3s} {KEYS[r['key']][0]:27s} {q:4g} {r['earth']:7g} {r['today'].get(str(q), '-'):>7} {shown(r['key'], v):>8} "
              f"{worst(r, all_):>17}  {lim:18s} {word}{few} [{r['status']}]")
    print("the rule:", verdict)
    for n, w in zip(names, worlds.values()):
        for q in sorted(w):
            print("%-14s %3g Myr  " % (pathlib.Path(n).name, q) + "  ".join(f"{k} {w[q][k]:.{KEYS[k][1]}f}" for k in KEYS))
    return {"worlds": {str(n): {str(q): v for q, v in w.items()} for n, w in zip(names, worlds.values())}, "verdict": verdict,
            "middles": {f"{k} {q:g}": v for (k, q), v in middles.items()}}


def guards_said(limits):
    """The guards' middles, worst worlds, limits, and what they can see; nothing else of the baseline."""
    b = limits["baseline"]
    sides = guarded(limits)
    seen = dict(zip(sides, allowances(b["values"], sides, limits["allowance"])))
    for r in limits["rows"]:
        if "from_today" not in r:
            continue
        k, v = r["key"], b["values"][r["key"]]
        lo, hi, _ = bounds(r, limits)
        mid = float(np.median(v))
        lim = " ".join(f"{s} {shown(k, x)}" for s, x in ((">=", lo), ("<=", hi)) if np.isfinite(x))
        print(f"{r['row']:3s} {KEYS[k][0]:27s} middle {shown(k, mid)}, worst {worst(r, v)}; limit {lim}")
        if not r.get("low", -np.inf) <= mid <= r.get("high", np.inf):
            print("    today's middle lies OUTSIDE the fixed limits: today's allowance does not count here")
            continue
        for g, x, name in ((-1, lo, "fall"), (1, hi, "rise")):
            if (k, g) in seen:
                # allowance and scatter from the draw; the limit in force may be nearer
                more = seen[k, g][1] - seen[k, g][0] + abs(x - mid)
                print(f"    allowance {shown(k, seen[k, g][0])}; must {name} by {shown(k, more)} to be seen in 80 % of cases")


def chance(limits, names):
    if set(limits["guard_seeds"]) & {report(n)["seed"] for n in names}:
        sys.exit("the guards' and the verdict's seeds are closed")
    last = limits["history_myr"]
    for n in names:
        right_kind(n, limits)
    w = [read(n, [], last)[last] for n in names]
    sides = guarded(limits)
    keys = sorted({k for k, _ in sides})
    d = {**limits, "baseline": made_baseline({k: [x[k] for x in w] for k in keys}, limits)}
    print(f"the guards, if these {len(w)} worlds were the baseline")
    guards_said(d)
    print(f"a harmless change: baseline and new worlds both drawn, 1500 times; wanted {100 / limits['allowance']['one_in']:g} %")
    v = np.array([[x[k] for k in keys] for x in w])
    r = np.random.default_rng(limits["allowance"]["random_seed"])
    n = limits["allowance"]["worlds"]
    draws = {"these worlds": lambda: v[r.integers(0, len(v), n)],
             "a smooth spread like theirs": lambda: r.multivariate_normal(v.mean(0), np.cov(v.T), n)}
    rows = {q["key"]: q for q in limits["rows"]}
    out = {}
    for name, draw in draws.items():
        own, fixed, sizes = [], [], []
        for t in range(1500):
            a = dict(zip(keys, draw().T))
            few = {**limits["allowance"], "draws": 2000, "random_seed": t}
            m = dict(zip(keys, np.median(draw(), axis=0)))
            size = allowances(a, sides, few)
            sizes.append(size)
            own.append([g * (m[k] - np.median(a[k])) > x for (k, g), (x, _) in zip(sides, size)])
            fixed.append(any(not rows[k].get("low", -np.inf) <= m[k] <= rows[k].get("high", np.inf) for k in keys))
        own, fixed = np.array(own), np.array(fixed)
        each = ", ".join(f"{k} {'above' if g > 0 else 'below'} {100 * x:.1f}" for (k, g), x in zip(sides, own.mean(0)))
        out[name] = own.any(axis=1).mean()
        print(f"  drawn from {name}: any guard broken in {100 * out[name]:.1f} % ({each}); with the fixed limits {100 * (own.any(axis=1) | fixed).mean():.1f} %")
        for (k, g), (x, more) in zip(sides, np.median(sizes, axis=0)):
            print(f"    {k} {'above' if g > 0 else 'below'}: middle allowance {shown(k, x)}, seen in 80 % of cases from {shown(k, more)}")
    return out


def git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a], check=True, capture_output=True, text=True).stdout.strip()


def todays_rules(limits):
    """Refuses when the plate rules are no longer those of the limits' file."""
    paths = limits["todays_rules"]
    for p, want in paths.items():
        if git("rev-parse", f"HEAD:{p}") != want:
            sys.exit(f"{p} is not today's any more: the baseline is for the rules before any change")
    if git("status", "--porcelain", "--", *paths):
        sys.exit("the plate rules have changes that are not committed")


def baseline(path, word, out, threads, program=None):
    """Today's rules on the guards' seeds; only the guards are printed. `program`: a stand-in, for the selftest."""
    limits = limits_of(path)
    if limits.get("baseline"):
        sys.exit(f"{path} has its baseline already: it is made once")
    all_decided(limits)
    if not word.strip():
        sys.exit("--word: who gave the word to start, and when")
    out = pathlib.Path(out).resolve()  # the program runs in ROOT
    record = out / "baseline.json"
    nice = ["nice", "-n", "19"]
    if program is None:
        todays_rules(limits)
        if record.exists():  # an interrupted run goes on with the program it began with
            program = out / "toyclim"
        else:
            subprocess.run([*nice, "cargo", "build", "--release", "-q", "-j", str(threads), "-p", "toyclim-headless"], cwd=ROOT, check=True)
            target = json.loads(subprocess.run(["cargo", "metadata", "--no-deps", "--format-version", "1"], cwd=ROOT, check=True,
                                               capture_output=True, text=True).stdout)["target_directory"]
            out.mkdir(parents=True, exist_ok=True)
            shutil.copy2(pathlib.Path(target) / "release/toyclim", out / "toyclim.part")
            (out / "toyclim.part").replace(out / "toyclim")
            program = out / "toyclim"
    out.mkdir(parents=True, exist_ok=True)
    now = {"program_sha256": hashlib.sha256(pathlib.Path(program).read_bytes()).hexdigest(), "commit": git("rev-parse", "HEAD")}
    if record.exists():
        if json.loads(record.read_text())["program_sha256"] != now["program_sha256"]:
            sys.exit(f"{out}: begun with another program")
    else:
        record.write_text(json.dumps({**now, "word": word, "begun": datetime.datetime.now().isoformat(timespec="seconds")}, indent=1))
    names = []
    for s in limits["guard_seeds"]:
        w = out / f"plates_s{s}"
        if not (out / f"{s}.done").exists():
            with open(out / f"{s}.log", "a") as log:
                # --force: only a folder of an interrupted run can be there
                rc = subprocess.run([*nice, str(program), "world", "generate", "--seed", str(s), "--threads", str(threads), "--force",
                                     "--worlds-dir", str(out)], cwd=ROOT, stdout=log, stderr=log).returncode
            if rc:
                sys.exit(f"seed {s}: return code {rc}; its log stays closed, call the coordinator")
            (out / f"{s}.done").touch()
        if report(w)["seed"] != s:
            sys.exit(f"{w}: another seed")
        names.append(w)
        print(f"seed {s} made", flush=True)
    keys = {r["key"]: r["from_today"] for r in limits["rows"] if "from_today" in r}
    values = {k: [] for k in keys}
    for w in names:
        right_kind(w, limits)
        n = read(w, [], limits["history_myr"])[limits["history_myr"]]
        for k in keys:
            values[k].append(n[k])
    limits["baseline"] = {**json.loads(record.read_text()), "seeds": limits["guard_seeds"], **made_baseline(values, limits)}
    path = pathlib.Path(path)
    new = path.with_suffix(".new")
    new.write_text(json.dumps(limits, indent=1) + "\n")
    new.replace(path)
    print(f"today's rules on {len(names)} worlds, the guards' seeds, ONLY the guards")
    guards_said(limits)
    out.chmod(0)
    print(f"{path} has the limits: commit it before any plate rule is touched. {out} is closed; nothing in it is deleted.")


def icosphere(level):
    g = (1 + 5**0.5) / 2
    v = [np.array(p) / np.linalg.norm(p) for a in (-1, 1) for b in (-g, g) for p in ((0, a, b), (a, b, 0), (b, 0, a))]
    d = np.linalg.norm(np.array(v)[:, None] - np.array(v)[None], axis=2)
    near = d < 1.1 * d[d > 0].min()
    f = [(i, j, k) for i in range(12) for j in range(i) for k in range(j) if near[i, j] and near[j, k] and near[i, k]]
    for _ in range(level):
        mid, new = {}, []
        for i, j, k in f:
            m = []
            for p, q in ((i, j), (j, k), (k, i)):
                key = (min(p, q), max(p, q))
                if key not in mid:
                    c = v[p] + v[q]
                    mid[key] = len(v)
                    v.append(c / np.linalg.norm(c))
                m.append(mid[key])
            new += [(i, m[0], m[2]), (j, m[1], m[0]), (k, m[2], m[1]), tuple(m)]
        f = new
    return np.array(v)


# a round continent about a tilted axis on 30 % of the sphere: height falls evenly WITH AREA from the middle to its coast
AXIS = np.array([0.36, 0.48, 0.8])

STAND_IN = """import csv, json, pathlib, sys
a = sys.argv
s = int(a[a.index("--seed") + 1])
print("heights that must not be seen")
w = pathlib.Path(a[a.index("--worlds-dir") + 1]) / f"plates_s{s}"
w.mkdir(exist_ok=True)
x = json.loads(pathlib.Path(__file__).with_name("made.json").read_text())
c = 0.28 + 0.001 * (s - x["first"])
with open(w / "moment.csv", "w") as f:
    o = csv.writer(f)
    o.writerow(["lat_deg", "lon_deg", "continental", "elevation_m"])
    for la, lo, q in x["points"]:
        o.writerow([la, lo, int(q < c + 0.05), 4000 * (1 - q / c)])
(w / "world.json").write_text(json.dumps({"report": {"seed": s, "time_myr": x["myr"]}, "source": {"settings": x["settings"]}}))
"""


def selftest(limits, earth, today):
    def near(what, got, want, tol):
        print(f"  {what}: {got:.2f}, known {want:.2f} (within {tol:g})")
        assert abs(got - want) <= tol, what

    def refused(what, f, *a):
        try:
            f(*a)
        except SystemExit as e:
            print(f"  refused, {what}: {str(e)[:90]}")
        else:
            raise AssertionError(f"not refused: {what}")

    x = icosphere(5)
    assert len(x) == 10242
    t = geometry(x)
    share = (1 - x @ AXIS) / 2  # share of the sphere nearer to the axis than the point
    print("a cone: land 30 %, 2000 m in the middle")
    n = numbers(t, 2000 * (1 - share / 0.3), share < 0.36)
    near("land", n["land"], 30, 0.4)
    near("continental", n["continental"], 36, 0.4)
    near("below 500 m", n["below_500"], 25, 1)
    near("above 1000 m", n["above_1000"], 50, 1)
    near("highest 1 % from", n["top_1"], 2000 * (1 - 0.01 / 0.3), 15)
    near("of it at the sea", n["top_1_at_sea"], 0, 0)
    near("T42 below 500 m", n["t42_below_500"], 25, 1.5)
    c = 1 - 2 * 0.03  # the highest tenth is a cap of 3 % of the sphere
    cap = 2 * KM * (1 - c) / np.sqrt(1 - c * c)
    near("width of the highest tenth, against a round cap's", n["width_top_tenth"] / cap, 0.81, 0.08)
    print("a bowl: highest at the coast")
    n = numbers(t, np.where(share < 0.3, 10 + 1990 * share / 0.3, -4000.0), share < 0.3)
    near("of the highest 1 % at the sea", n["top_1_at_sea"], 100, 5)
    near("below 500 m", n["below_500"], 100 * 490 / 1990, 1)

    print("the limits: stricter of the fixed ones and today's; today outside the fixed ones")
    row = {"key": "land", "low": 25.5, "high": 31.7, "earth": 28.9, "from_today": ["low", "high"]}
    for v, lim, want in ((30, (1, 1), (29, 31)), (31, (1, 1), (30, 31.7)), (27, (2, 1), (25.5, 28)), (33, (1, 1), (28.9, 31.7)), (25, (1, 1), (25.5, 28.9))):
        got = bounds(row, {"baseline": {"values": {"land": [v]}, "allowance": {"land": dict(zip(("low", "high"), lim))}}})[:2]
        print(f"  today {v}, allowance {lim}: {got}")
        assert got == want
    al = {"draws": 100000, "worlds": 10, "random_seed": 1, "one_in": 20, "drawn_one_in_for": {"20": 20}}
    v = {"a": np.random.default_rng(5).normal(0, 1, 4000).tolist()}
    one, more = allowances(v, [("a", 1)], al)[0]
    # middles of ten from a normal spread have the deviation 0.372; their difference 0.526
    near("allowance for one side, one in twenty", one, 1.645 * 0.526, 0.05)
    near("... and seen in 80 %", more, (1.645 + 0.842) * 0.526, 0.07)
    two = allowances({**v, "b": v["a"]}, [("a", 1), ("b", 1)], al)
    near("a second row that says the same costs nothing", two[1][0], one, 0.03)
    near("both sides of one row, one in twenty together", allowances(v, [("a", 1), ("a", -1)], al)[1][0], 1.96 * 0.526, 0.06)

    print("the verdict, on made-up middles")
    base = {"values": {"land": [30]}, "allowance": {"land": {"low": 1, "high": 1}}}
    L = {"baseline": base, "rows": [
        {"row": "a", "key": "below_500", "moments_myr": [250, 500], "kind": "decides", "low": 46, "earth": 55, "today": {"250": 15, "500": 9}, "status": "decided"},
        {**row, "row": "b", "moments_myr": [500], "kind": "guard", "today": {}, "status": "decided"}]}
    for early, late, land, trial, want in ((46, 46, 30, None, "PASSED"), (45.99, 50, 30, None, "better"), (50, 40, 30, None, "better"),
                                           (50, 8, 30, None, "NOT PASSED, not"), (50, 50, 28.9, None, "NOT PASSED: a guard"), (50, 50, 31.1, None, "NOT PASSED: a guard"),
                                           (5, 50, 30, None, "NOT PASSED, not"), (50, 50, 30, "a trial", "no verdict"), (None, 50, 30, None, "no verdict")):
        got = judge(L, {("below_500", 250): early, ("below_500", 500): late, ("land", 500): land}, trial)[1]
        print(f"  {early} / {late}, land {land}, {trial or 'verdict'}: {got}")
        assert got.startswith(want)
    assert judge({**L, "baseline": None}, {("below_500", 250): 50, ("below_500", 500): 50, ("land", 500): 30})[1].startswith("no verdict")

    print("the baseline, with a stand-in for the program")
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        s = limits["guard_seeds"]
        la, lo_ = np.degrees(np.arcsin(x[:, 2])), np.degrees(np.arctan2(x[:, 1], x[:, 0]))
        settings = {}
        for k, v in limits["worlds"].items():
            at = settings
            for part in k.split(".")[:-1]:
                at = at.setdefault(part, {})
            at[k.split(".")[-1]] = v
        (d / "made.json").write_text(json.dumps({"first": s[0], "myr": limits["history_myr"], "settings": settings, "points": np.c_[la, lo_, share].tolist()}))
        (d / "made.py").write_text(STAND_IN)
        limits = {**limits, "rows": [{**k, "status": "decided"} for k in limits["rows"]]}
        (d / "program").write_text(f"#!/bin/sh\nexec '{sys.executable}' '{d}/made.py' \"$@\"\n")
        (d / "program").chmod(0o755)
        lf = d / "limits.json"
        lf.write_text(json.dumps({k: v for k, v in limits.items() if k != "baseline"}))
        undecided = {**limits, "rows": [{**k, "status": "with the owner"} for k in limits["rows"]]}
        (d / "undecided.json").write_text(json.dumps(undecided))
        refused("a baseline before the owner's yes", baseline, d / "undecided.json", "selftest", d / "b", 1, d / "program")
        (d / "untried.json").write_text(json.dumps({**limits, "allowance": {**limits["allowance"], "one_in": 10}}))
        refused("a chance that was not tried out", limits_of, d / "untried.json")
        refused("no word", baseline, lf, " ", d / "b", 1, d / "program")
        import contextlib
        import io
        said = io.StringIO()
        try:
            with contextlib.redirect_stdout(said):
                baseline(lf, "selftest", d / "b", 1, d / "program")
            said = said.getvalue()
            print("  | " + said.strip().replace("\n", "\n  | "))
            assert "must not be seen" not in said and "500 m" not in said and "1000 m" not in said and "tenth" not in said
            assert (d / "b").stat().st_mode & 0o777 == 0
            made = limits_of(lf)
            want = np.median([28 + 0.1 * k for k in range(len(s))])
            near("land of the baseline's worlds, middle", float(np.median(made["baseline"]["values"]["land"])), want, 0.3)
            assert made["baseline"]["limits_now"].keys() == made["baseline"]["values"].keys()
            assert set(made["baseline"]["values"]) == {r["key"] for r in limits["rows"] if "from_today" in r}
            refused("a second baseline", baseline, lf, "selftest", d / "c", 1, d / "program")
        finally:
            if (d / "b").exists():
                (d / "b").chmod(0o700)
        worlds = [d / "b" / f"plates_s{k}" for k in s]
        refused("closed seeds in a trial", table, limits, worlds[:2], False)
        refused("a closed seed that is only the guards'", table, limits, worlds[-1:], False)
        refused("closed seeds in 'chance'", chance, limits, worlds[-2:])
        refused("a verdict without one world", table, made, worlds[:-1], True)
        refused("a verdict on the verdict's seeds alone", table, made, [w for k, w in zip(s, worlds) if k in limits["verdict_seeds"]], True)
        refused("a verdict without the baseline", table, {**limits, "baseline": None}, worlds, True)
        refused("a verdict before the owner's yes", table, {**undecided, "baseline": made["baseline"]}, worlds, True)
        refused("a verdict without the moment at 250 Myr", table, made, worlds, True)
        refused("worlds with other water", table, {**limits, "guard_seeds": [0], "worlds": {**limits["worlds"], "land_fraction": 0.25}}, worlds[:1], False)
        refused("a seed twice", table, limits, [worlds[0], worlds[0]], False)
        (d / "seven.json").write_text(json.dumps({**limits, "allowance": {**limits["allowance"], "worlds": 7}}))
        refused("an allowance for another number of worlds", limits_of, d / "seven.json")
        # a whole verdict: histories for the verdict's seeds only
        times = sorted({q for r in limits["rows"] for q in r["moments_myr"]} | {limits["history_myr"]})
        for k, w in zip(s, worlds):
            if k in limits["verdict_seeds"]:
                _, z, c = moment(w)
                (w / "history").mkdir()
                (w / "history/history.json").write_text(json.dumps({"moments": [{"time_myr": q} for q in times]}))
                np.save(w / "history/elevation.npy", np.array([z] * len(times), "f4"))
                np.save(w / "history/continental.npy", np.array([c] * len(times), "u1"))
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            got = table(made, worlds, True)
        print("  | " + said.getvalue().split("plates_s")[0].strip().replace("\n", "\n  | "))
        w = list(got["worlds"].values())
        last = f"{limits['history_myr']:g}"
        of = {n: {k: float(np.median([x[str(limits["history_myr"])][k] for x in w[:n]])) for k in KEYS} for n in (len(limits["verdict_seeds"]), len(s))}
        ten, all_ = of.values()
        for r in limits["rows"]:
            assert got["middles"][f"{r['key']} {last}"] == (all_ if r["kind"] == "guard" else ten)[r["key"]], r["key"]
        assert ten["land"] != all_["land"] and ten["width_top_tenth"] != all_["width_top_tenth"]
        assert got["verdict"].startswith("NOT PASSED"), got["verdict"]

    def same(got, key, want):
        d = KEYS[key][1]
        print(f"  {key}: {got:.{d + 1}f}, in the file {want}")
        assert round(got, d) == want, key

    if earth:
        print("Earth against the limits' file")
        x, z, c = moment(earth)
        n = numbers(geometry(x), z, c)
        for r in limits["rows"]:
            same(n[r["key"]], r["key"], r["earth"])
    if today:
        print(f"{len(today)} known worlds against 'today' in the limits' file")
        w = [read(p, [250], limits["history_myr"]) for p in today]  # 250 Myr: those that have it
        for r in limits["rows"]:
            for q, want in r["today"].items():
                same(float(np.median([k[float(q)][r["key"]] for k in w if float(q) in k])), r["key"], want)
    print("selftest passed")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="what", required=True)
    a = s.add_parser("table")
    a.add_argument("worlds", nargs="+")
    a.add_argument("--verdict", action="store_true")
    a.add_argument("--json")
    e = s.add_parser("baseline")
    e.add_argument("--word", required=True)
    e.add_argument("--threads", type=int, default=2)
    e.add_argument("--out", default=BASELINE)
    g = s.add_parser("chance")
    g.add_argument("worlds", nargs="+")
    b = s.add_parser("earth")
    b.add_argument("folder")
    c = s.add_parser("selftest")
    c.add_argument("--earth")
    c.add_argument("--today", nargs="+")
    for q in (a, c, e, g):
        q.add_argument("--limits", default=LIMITS)
    o = p.parse_args()
    if o.what == "table":
        d = table(limits_of(o.limits), o.worlds, o.verdict)
        if o.json:
            pathlib.Path(o.json).write_text(json.dumps(d, indent=1))
    elif o.what == "baseline":
        os.umask(0o077)
        baseline(o.limits, o.word, o.out, o.threads)
    elif o.what == "chance":
        chance(limits_of(o.limits), o.worlds)
    elif o.what == "selftest":
        selftest(limits_of(o.limits), o.earth, o.today)
    else:
        x, z, c = moment(o.folder)
        for sea in (0, -120, 100, 156, 220):
            n = numbers(geometry(x), z - sea, c)
            print("sea %+4d m  " % sea + "  ".join(f"{k} {n[k]:.{KEYS[k][1]}f}" for k in KEYS))


if __name__ == "__main__":
    main()
