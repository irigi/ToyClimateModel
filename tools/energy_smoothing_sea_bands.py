#!/usr/bin/env python3
"""Net heat into the open sea at 40-50N and 50-60S: key on against step 1 (docs/plans/energy-smoothing-repair.md, sections 6e and 6g).

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/energy_smoothing_sea_bands.py look     # years 8 and 9 beside the other Earth years on disk: parts, basins, scatter. No rule
    $P tools/energy_smoothing_sea_bands.py trial    # the rule of question 396 on years 8 and 9
    $P tools/energy_smoothing_sea_bands.py read     # the rule on years 10 and 11, once, after all four have ended
    $P tools/energy_smoothing_sea_bands.py selftest

Saved years only. Open sea: no land, sea ice below 0.01 in that month. Scatter of one year: from the differences of equal months between years of
equal or near models, months taken as independent; near = same physics over the sea, only the land changed."""
import json
import pathlib
import sys

import ladder_sheet as ls  # first: it limits the threads
import numpy as np

B = pathlib.Path(__file__).resolve().parents[2]
MAPS, VEG, EARTH = B / "tcm-wt-maps/out", B / "tcm-wt-veg/out", B / "tcm-wt-physfix/out/energy_smoothing/earth"
RUNS = {"key 8": EARTH / "energy_on/y8", "key 9": EARTH / "energy_on/y9", "step 1 8": MAPS / "ladder/sea/years", "step 1 9": MAPS / "ladder/sea/year9",
        "plants 8+9": VEG / "plant-resistance/year/years", "snow 8": MAPS / "ladder/snow/years", "old sea 7": MAPS / "q141/year",
        "old sea 7b": ls.DATA / "out/q56/gate_view", "12 h 8+9": VEG / "earth-smoothing/years"}
FIRST = ("key 8", "key 9", "step 1 8", "step 1 9")
NEW = {"key 10": EARTH / "energy_on/y10", "key 11": EARTH / "energy_on/y11", "step 1 10": EARTH / "energy_off/y10", "step 1 11": EARTH / "energy_off/y11"}
PARTS = ("net", "sunlight", "longwave", "evaporation", "warm air")
BANDS = {"40-50N": (40, 50), "50-60S": (-60, -50)}
RULE = {"40-50N": (-1, 5.6), "50-60S": (1, 2.0)}  # sign of years 8 and 9; 1.65 chance errors, W m-2. Fixed on 2026-12-29
CHANCE = {"40-50N": 3.4, "50-60S": 1.2}  # of two years against two
LON = ls.LON % 360
BASINS = {"Atlantic": (LON > 280) | (LON < 1), "western Pacific": (LON > 120) & (LON < 180), "eastern Pacific": (LON >= 180) & (LON < 250)}


def load(p):
    r = ls.Run(p)
    h, e, long = r.get("shf"), r.get("lhf"), r.get("rlds") - r.get("rlus")
    land = np.load(sorted((r.path / "fields").glob("land_*.npy"))[0]) > 0
    return {"net": r.get("surface_heat"), "sunlight": r.get("sfc_net") + h + e - long, "longwave": long, "evaporation": -e, "warm air": -h,
            "sea": ~land & (r.get("sic") < 0.01), "years": r.years}


def months(t, part, band, basin=None):
    """[12]: each month's share of the annual mean over the open sea of the band; their sum is that mean."""
    m = t["sea"] & ((ls.LAT > band[0]) & (ls.LAT <= band[1]))[:, None]
    w = ls.W * (m if basin is None else m & basin)
    return (t[part] * w).sum((1, 2)) / w.sum()


def scatter(x):
    """One year's scatter, one estimate per group of years: sum over the months of the variance of a single year."""
    c = (x["step 1 8"] + x["step 1 9"]) / 2
    v = [((x[a] - x[b]) ** 2 / 2).sum() for a, b in (("step 1 8", "step 1 9"), ("old sea 7", "old sea 7b"), ("key 8", "key 9"))]
    v += [((x["plants 8+9"] - c) ** 2).sum(), ((x["snow 8"] - c) ** 2 / 1.5).sum()]  # two years against two; one against two
    return np.sqrt(v), float(np.sqrt(np.mean(v)))


def look():
    T = {n: load(p) for n, p in RUNS.items()}
    for name, band in BANDS.items():
        two = lambda p, q=None: sum(s * months(T[n], p, band, q).sum() for n, s in zip(FIRST, (1, 1, -1, -1))) / 2  # noqa: B023, E731
        print(f"\n{name}, W m-2 into the sea\n{'':12s}" + "".join(f"{p:>13s}" for p in PARTS))
        for n, t in T.items():
            print(f"{n:12s}" + "".join(f"{months(t, p, band).sum():13.2f}" for p in PARTS))
        print(f"{'change':12s}" + "".join(f"{two(p):+13.2f}" for p in PARTS))
        for b, q in BASINS.items():
            print(f"  {b:16s}" + "  ".join(f"{p} {two(p, q):+.2f}" for p in PARTS))
        x = {n: months(t, "net", band) for n, t in T.items()}
        each, s = scatter(x)
        near = sum(x[n] * w for n, w in (("step 1 8", 1), ("step 1 9", 1), ("plants 8+9", 2), ("snow 8", 1))) / 5
        e = ((x["key 8"] + x["key 9"]) / 2 - near).sum()
        print(f"scatter of one year from months: {np.round(each, 2)}, together {s:.2f}\nchange {two('net'):+.2f} = {two('net') / s:+.1f} chance errors; against the five near years {e:+.2f} = {e / s / 0.7 ** 0.5:+.1f}")


def word(band, change):
    sign, least = RULE[band]
    return "real" if change * sign >= least else "not seen again"


def ready():
    """What keeps years 10 and 11 from being read."""
    why = []
    for n, p in NEW.items():
        done = p.parent / f"{p.name}.done"
        code = done.read_text().split() if done.exists() else None
        if code != ["0"]:
            why.append(f"{n}: return code {code}")
            continue
        m, key, year = json.loads((p / "meta.json").read_text()), n.startswith("key"), int(n.split()[-1])
        if m["git_hash"] != ("1f372f342b52" if key else "2f0b206c6131") or m["config"]["diffusion"].get("conserve_energy", False) is not key:
            why.append(f"{n}: program {m['git_hash']} or key not the plan's")
        if load(p)["years"] != [year]:
            why.append(f"{n}: not model year {year}")
    return why


def rule(names, runs):
    T = {n: load(p) for n, p in (RUNS | runs).items()}
    out = {}
    for band, box in BANDS.items():
        v = {n: months(t, "net", box).sum() for n, t in T.items()}
        d = lambda q: (v[q[0]] + v[q[1]] - v[q[2]] - v[q[3]]) / 2  # noqa: B023, E731
        out[band] = word(band, d(names))
        print(f"\n{band}, W m-2 into the sea: " + "; ".join(f"{n} {v[n]:.1f}" for n in names))
        print(f"  change {d(names):+.2f}, needed {RULE[band][0] * RULE[band][1]:+.1f} or beyond: {out[band].upper()}")
        if names != FIRST:
            print(f"  information: years 8 and 9 {d(FIRST):+.2f}; all four years {(d(FIRST) + d(names)) / 2:+.2f} +- {CHANCE[band] / 2 ** 0.5:.1f} (chance error)")
        print(f"  information: 12 h run, years 8 and 9: {v['12 h 8+9']:.1f}, change {v['12 h 8+9'] - (v['step 1 8'] + v['step 1 9']) / 2:+.2f}")
    if out["50-60S"] == "not seen again" and names != FIRST:
        print('\nregister: "outside seven earlier years in years 8 and 9, not seen again in 10 and 11"')


def selftest():
    assert word("50-60S", 2.0) == "real" and word("50-60S", 1.99) == word("50-60S", -5) == "not seen again"
    assert word("40-50N", -5.6) == "real" and word("40-50N", -5.5) == word("40-50N", 9) == "not seen again"
    print("selftest passed")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "read":
        if why := ready():
            raise SystemExit("NOT READ: " + "; ".join(why))
        rule(tuple(NEW), NEW)
    elif what == "trial":
        rule(FIRST, {})
        print("\nTRIAL on the years the question came from: no word on the key")
    elif what in ("look", "selftest"):
        {"look": look, "selftest": selftest}[what]()
    else:
        print(__doc__)
