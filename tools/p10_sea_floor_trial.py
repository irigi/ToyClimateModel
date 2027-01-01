#!/usr/bin/env python3
"""P10: the trial of more sea floor, today's worlds beside the tried ones (docs/plans/p10-sea-floor-change.md, section 5).

  python3 tools/p10_sea_floor_trial.py compare --today WORLD ... --tried WORLD ... [--earth EARTH]
      WORLD: folder of `toyclim world generate --history 2.5`; both sets have the same seeds, known ones only (`trial` in the
      limits' file). Prints, today beside tried, per seed and in the middle:
      - over the history: sea floor made; at 250 and 500 Myr: sea floor older than 200 Myr;
      - what more plate edges could raise: length of mountain belts, land above 1000 m, the highest 1 % and its share at the
        sea, continental crust.
      Then the change's own check, if exactly the check's seeds are given: middle of the sea floor made, and less old floor
      than today at every moment. It is no verdict on the land's height. Worlds of the same settings are compared too, as a
      test of this tool, without a check. EARTH: moment.csv of `toyclim world earth-moment`, for the numbers that need no history.
  python3 tools/p10_sea_floor_trial.py selftest

Belts, two ways, because the first one misses the arcs and the second one moves with the sea level:
- young belts: land where crust was piled up by a collision in the last 50 Myr (half the time in which a belt decays; a choice
  for this printout). The history marks no belt for an arc. Not known for Earth's moment.
- high land: land above 2000 m (a choice too).
Length of a patch of such tiles: that of the strip with the patch's area and outline. The outline follows the tiles' edges and
is about 1/0.81 too long; that is taken off. A patch too round for a strip counts with its diameter. A forked belt counts
with all its arms. Good to about a tenth on strips of two or more tiles' width, 235 km a tile (selftest); compare it only
between maps on these tiles.
"""
import argparse
import json
import pathlib
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import p10_land_height as height  # noqa: E402

KM = height.KM
ZIGZAG = 0.81  # length of a line / length of the tiles' edges along it; as for the width in p10_land_height.py
BELT_MYR, HIGH_M, OLD_MYR = 50.0, 2000.0, 200.0
ROWS = [("made", "sea floor made [km2/a]", 2), ("old", "... older than 200 Myr [%]", 1), ("belts", "young belts, length [1000 km]", 1),
        ("high", "land above 2000 m, length [1000 km]", 1), ("above_1000", "land above 1000 m [%]", 1), ("top_1", "highest 1 % starts at [m]", 0),
        ("top_1_at_sea", "... of it at the sea [%]", 1), ("continental", "continental crust [%]", 1)]


def length(t, on):
    """Length [km] of the patches of the tiles `on`."""
    if not on.any():
        return 0.0
    k = on[t.i] & on[t.j]
    n = len(on)
    patch = connected_components(coo_matrix((np.ones(k.sum()), (t.i[k], t.j[k])), (n, n)), directed=False)[1]
    area = np.bincount(patch, t.a * on, n) * 4 * np.pi * KM**2
    rim = np.zeros(n)
    for a, b in ((t.i, t.j), (t.j, t.i)):
        m = on[a] & ~on[b]
        rim += np.bincount(patch[a[m]], t.length[m], n)
    half = ZIGZAG * rim / 2  # length + width of the strip; length x width is the area
    strip = (half + np.sqrt(np.maximum(half**2 - 4 * area, 0))) / 2
    return float(np.where(half**2 > 4 * area, strip, 2 * np.sqrt(area / np.pi))[area > 0].sum())


def surface(t, z, continental, age=None, belt=None):
    """The numbers of one moment; without `age` and `belt` (Earth) those that need them are None."""
    n = height.numbers(t, z, continental)
    out = {k: n[k] for k in ("above_1000", "top_1", "top_1_at_sea", "continental")}
    out["high"] = length(t, z > HIGH_M) / 1000
    out["belts"] = None if belt is None else length(t, (z > 0) & (belt <= BELT_MYR)) / 1000  # no belt: NaN, not counted
    out["old"] = None if age is None else 100 * t.a[~continental & (age > OLD_MYR)].sum() / t.a[~continental].sum()
    return out


def world(folder, moments):
    """({time: numbers}, sea floor made over the history [km2/a]) of a generated world."""
    folder = pathlib.Path(folder)
    p = json.loads((folder / "plates.json").read_text())
    h = folder / "history"
    if not (h / "history.json").exists():
        sys.exit(f"{folder}: no saved history (generate with --history 2.5)")
    times = [m["time_myr"] for m in json.loads((h / "history.json").read_text())["moments"]]
    if lacks := [q for q in moments if q not in times]:
        sys.exit(f"{folder}: no moment at {lacks} Myr (generate with --history 2.5)")
    x, z, _ = height.moment(folder)
    f = {k: np.load(h / f"{k}.npy", mmap_mode="r") for k in ("elevation", "continental", "age", "belt")}
    if abs(p["time"] - times[-1]) > 1e-6 or np.abs(f["elevation"][-1] - z).max() > 0.1:
        sys.exit(f"{folder}: history, plates.json and moment.csv are not of one run")
    t = height.geometry(x)
    out = {}
    for q in moments:
        k = times.index(q)
        out[q] = surface(t, np.array(f["elevation"][k], float), np.array(f["continental"][k]) > 0, np.array(f["age"][k]), np.array(f["belt"][k]))
    return out, p["budget"]["new_ocean_area"] * KM**2 / p["time"] * 1e-6


def own_check(trial, today, tried):
    """What the change's own check says to the middles {(key, time or None): value}, today and tried."""
    made = tried["made", None]
    less = {q: tried["old", q] < today["old", q] for q in trial["moments_myr"]}
    says = [f"sea floor made {made:.2f} km2/a, at least {trial['made_at_least']:g}: {'met' if made >= trial['made_at_least'] else 'MISSED'}"]
    says += [f"less floor older than {OLD_MYR:g} Myr than today at {q:g} Myr: {'met' if ok else 'MISSED'}" for q, ok in less.items()]
    if made > trial["earth_made"]:
        says.append(f"more sea floor than Earth makes ({trial['earth_made']:g}): reported, not a success")
    return made >= trial["made_at_least"] and all(less.values()), says


def flat(d, name=""):
    """{"rift.min_plates": 7, ...} of nested settings."""
    return {k: v for a, b in d.items() for k, v in (flat(b, f"{name}{a}.") if isinstance(b, dict) else {name + a: b}).items()}


def changed(today, tried):
    """{name: [today, tried]} of the settings that differ."""
    a, b = flat(today), flat(tried)
    return {k: [a.get(k), b.get(k)] for k in sorted(a.keys() | b.keys()) if a.get(k) != b.get(k)}


def compare(limits, today, tried, earth=None, named=None):
    """`named`: when the tried change was committed; a function, asked if the tried worlds have other settings than today's."""
    trial = limits["trial"]
    known = {}
    for what, names in (("today", today), ("tried", tried)):
        known[what] = {height.report(n)["seed"]: n for n in names}
        if len(known[what]) != len(names):
            sys.exit(f"{what}: a seed is given twice")
        if wrong := sorted(set(known[what]) - set(trial["seeds"])):
            sys.exit(f"{what}: seeds {wrong} are not for trials; those are {trial['seeds']}")
        for n in names:
            height.right_kind(n, limits)
    if known["today"].keys() != known["tried"].keys():
        sys.exit("today and tried must have the same seeds")
    settings = {what: [json.loads((pathlib.Path(n) / "world.json").read_text())["source"]["settings"] for n in w.values()] for what, w in known.items()}
    if any(k != s[0] for s in settings.values() for k in s):
        sys.exit("the worlds of one set were not made with the same settings")
    differ = changed(settings["today"][0], settings["tried"][0])
    test = not differ
    if not test:
        if differ != trial["settings"]:
            sys.exit(f"the settings differ in {differ}, the change to be tried is {trial['settings']}")
        print("the change: " + ", ".join(f"{k} {a} > {b}" for k, (a, b) in differ.items()))
        if limits.get("tried_change") != "sea_floor":
            sys.exit("the limits' file does not name sea_floor as the tried change")
        when = named("sea_floor")
        if old := [str(n) for n in tried if height.begun(n) < when]:
            sys.exit(f"{len(old)} worlds were begun before the commit that names the tried change ({old[0]}, ...)")
    moments = trial["moments_myr"]
    seeds = sorted(known["today"])
    of = {what: {s: world(w[s], moments) for s in seeds} for what, w in known.items()}
    planet = surface(height.geometry(height.moment(earth)[0]), *height.moment(earth)[1:]) if earth else {}
    planet["made"] = trial["earth_made"]

    def said(v, digits):
        return "-" if v is None else f"{v:.{digits}f}"

    print("today > tried; the worlds of one seed are not the same world with a change, only the middles count")
    print("%-36s %4s" % ("", "Myr") + "".join(f"{f'seed {s}':>16}" for s in seeds) + f"{'MIDDLE':>16}{'Earth':>8}")
    middles = {"today": {}, "tried": {}}
    for key, name, digits in ROWS:
        for q in [None] if key == "made" else moments:
            v = {what: [of[what][s][1] if q is None else of[what][s][0][q][key] for s in seeds] for what in of}
            for what in v:
                middles[what][key, q] = float(np.median(v[what]))
            cells = [f"{said(a, digits)} > {said(b, digits)}" for a, b in zip(*v.values())] + [" > ".join(said(middles[w][key, q], digits) for w in v)]
            print(f"{name:36s} {'all' if q is None else f'{q:g}':>4}" + "".join(f"{c:>16}" for c in cells) + f"{said(planet.get(key), digits):>8}")
    print(f"Earth's {trial['earth_made']:g} km2/a: {trial['why_not_earth']}")
    if test:
        print("own check: none, both sets have the same settings (a test of this printout)")
        return middles, None
    if seeds != sorted(trial["check_seeds"]):
        print(f"own check: none, it is read on the seeds {trial['check_seeds']}")
        return middles, None
    ok, says = own_check(trial, middles["today"], middles["tried"])
    print("own check: " + "; ".join(says))
    print("own check " + ("MET" if ok else "MISSED: stop, no other plate number is tried") + ". No verdict on the land's height.")
    return middles, ok


def selftest():
    def near(what, got, want, tol):
        print(f"  {what}: {got:.4g}, known {want:.4g} (within {tol:g})")
        assert abs(got - want) <= tol, what

    t = height.geometry(height.icosphere(5))
    axis = height.AXIS
    side = np.cross(axis, [0, 0, 1.0])
    side /= np.linalg.norm(side)
    up = t.x @ axis
    turn = np.degrees(np.arctan2(t.x @ np.cross(axis, side), t.x @ side))
    print("length of strips on the tiles [km]")
    for width in (400, 600, 900):
        for part in (60, 150):
            want = np.radians(part) * KM
            near(f"{width} km wide, {part} degrees of a great circle", length(t, (np.abs(np.arcsin(up)) * KM < width / 2) & (np.abs(turn) < part / 2)), want, 0.12 * want)
    two = np.abs(np.arcsin(up)) * KM < 300
    near("two strips count together", length(t, two & (np.abs(np.abs(turn) - 90) < 30)), 2 * np.radians(60) * KM, 0.12 * 2 * np.radians(60) * KM)
    near("a round patch of 1000 km", length(t, np.arccos(up) * KM < 500), 1000, 120)
    one = np.zeros(len(t.x), bool)
    one[7] = True
    near("a single tile", length(t, one), 235, 40)
    near("nothing", length(t, ~one & one), 0, 0)
    print("a made-up world")
    c = up > 0.2
    z = np.where(c, 300.0, -4000.0)
    belt = np.full(len(z), np.nan)
    strip = c & (np.abs(turn) < 20) & (up < 0.5)
    z[strip], belt[strip] = 2500.0, 10.0
    late = c & (np.abs(turn - 100) < 20) & (up < 0.5)
    belt[late] = 80.0
    n = surface(t, z, c, np.where(up < -0.6, 250.0, 60.0), belt)
    near("old floor", n["old"], 100 * 0.4 / 1.2, 1)
    assert n["belts"] == n["high"] > 0, "an old belt was counted, or a young one was not"
    assert surface(t, z, c)["belts"] is None and surface(t, z, c)["old"] is None
    print("the settings that differ")
    was = {"plates": 8, "rift": {"min_plates": 7, "opening": 0.0073}}
    assert changed(was, {"plates": 14, "rift": {"min_plates": 14, "opening": 0.0073}}) == {"plates": [8, 14], "rift.min_plates": [7, 14]}
    assert changed(was, was) == {} and changed(was, {"plates": 8, "rift": {"min_plates": 7}}) == {"rift.opening": [0.0073, None]}
    print("the own check")
    trial = {"moments_myr": [250, 500], "made_at_least": 2.4, "earth_made": 3.04}
    was = {("made", None): 2.1, ("old", 250): 30, ("old", 500): 31}
    for made, early, late_, want in ((2.4, 20, 20, True), (2.39, 20, 20, False), (2.7, 30, 20, False), (2.7, 20, 32, False), (3.2, 20, 20, True)):
        ok, says = own_check(trial, was, {("made", None): made, ("old", 250): early, ("old", 500): late_})
        print(f"  {made}, {early} and {late_} % old: {ok}")
        assert ok is want and (made <= 3.04) == (len(says) == 3)
    print("selftest passed")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="what", required=True)
    a = s.add_parser("compare")
    a.add_argument("--today", nargs="+", required=True)
    a.add_argument("--tried", nargs="+", required=True)
    a.add_argument("--earth")
    a.add_argument("--limits", default=height.LIMITS)
    s.add_parser("selftest")
    o = p.parse_args()
    if o.what == "compare":
        compare(height.limits_of(o.limits), o.today, o.tried, o.earth, lambda c: height.named_when(o.limits, c))
    else:
        selftest()
