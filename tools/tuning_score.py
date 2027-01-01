#!/usr/bin/env python3
"""Score of a finished T42 Earth run of the tuning (docs/plans/earth-tuning.md, sections 3 and 5; list of what was to be built:
docs/plans/earth-tuning-screen.md, point 3 and 4).

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P -I tools/tuning_score.py score NAME RUN --json out/NAME.json
    $P -I tools/tuning_score.py score NAME PIECE1 PIECE2 [...] --joined DIR --json out/NAME.json   # yearly pieces, in time order
    $P -I tools/tuning_score.py compare A.json B.json                                              # the chance rule, A is the reference

Every number comes from the tools that define it: E1 to E8, filters and P5 rows from tools/p5_score.py; E4n from
tools/cloud_water_limit.py (frozen, only imported); the split against CERES and the exact net (`cum_toa_net`) from tools/energy_diag.py;
the rows of a sound run from tools/ladder_sheet.py; rain and rainless humidity of the driest land from tools/water_budget.py.

J = E1^2 + E2^2 + E3^2 + C^2 + E5^2 + ... + E8^2. C replaces E4 (questions 401, 406): the root mean square over the five sea regions
of min(s, 2), s the distance of the cloud water clear of rain from the centre of its bracket, in allowances. The cap acts in J only.
E4n, the largest s, is given uncapped beside it, and J without C.

Pieces: every year is a run of its own with its own climatology, so every year has a true score. The joined folder is made by
tools/join_climatology.py, with two things put right here: `fields` holds links to the snapshots of ALL pieces (that tool links the last
piece's alone, and the scores of cloud water and winter low cloud would silently see one year), and the window in `meta.json` begins with the
first piece. `run_health` in the joined `meta.json` is the last piece's; the sound-run rows are therefore read on every piece.
Nothing is written into the runs.
"""
import argparse
import contextlib
import io
import json
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import water_budget as wb  # noqa: E402  first: it limits the threads
import numpy as np  # noqa: E402

import cloud_water_limit as cw  # noqa: E402
import energy_diag as ed  # noqa: E402
import join_climatology as jc  # noqa: E402

CAP = 2.0
NO_AEROSOL = "+2.1, what a model without aerosol should fairly keep (estimate)"
DRIEST = "driest <60°"
DRY_RAIN, DRY_RH = 210.0, 0.347  # rows of step 3a the start run must keep (plan, section 1)
DRY_S = 0.006809  # spread of that humidity between years at T42 (docs/plans/earth-tuning-dry-spread.md)
# THE SWITCH for the rain of the driest land at T42 (docs/plans/earth-tuning-years-4-6.md, second wording).
# True: missed only above 210 + DRY_RAIN_S / sqrt(n). IN FORCE since 2027-01-01 (question 455, owner; after round 1 was seen, before years 4 to 6
# were read). False: 210 mm/yr alone, the rule until then; it is still printed beside the other.
RAIN_ALLOWANCE = True
DRY_RAIN_S = 31.637033  # spread of that rain between years at T42, mm/yr (tools/tuning_dry_spread.py rain)
DAY, YEAR = 86400.0, 365.25


def capped(s):
    """C of the five regional misses s."""
    s = np.asarray(s, float)
    return float(np.sqrt(np.mean(np.minimum(s, CAP) ** 2)))


def totals(E, s):
    """(J with C, J without C) from the errors E1 to E8 (E4 is left out) and the regional misses."""
    rest = sum(v * v for k, v in E.items() if k != "E4")
    return rest + capped(s) ** 2, rest


@contextlib.contextmanager
def read_only():
    """tools/scorecard.py writes a class map into the run it reads: held back."""
    save, np.save = np.save, lambda *a, **k: None
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            yield
    finally:
        np.save = save


# ---- yearly pieces ------------------------------------------------------------------------------------------------------
def join(out, pieces):
    """One run folder from yearly pieces (module docstring). `out` must not exist."""
    out, pieces = pathlib.Path(out), [pathlib.Path(p).resolve() for p in pieces]
    if out.exists():
        raise SystemExit(f"{out} exists; give a new folder for the joined run")
    starts = [json.loads((p / "climatology/sums.json").read_text())["start_s"] for p in pieces]
    ends = [cw.seconds(json.loads((p / "meta.json").read_text())["config"]["length"]) for p in pieces]
    for a, b in zip(ends, starts[1:]):
        if abs(a - b) > 1.0:
            raise SystemExit(f"the pieces do not follow each other: one ends on day {a / DAY}, the next begins on day {b / DAY}")
    jc.join_diagnostics(out, pieces)
    jc.join_climatology(out, pieces)
    jc.join_stations(out, pieces)
    meta = json.loads((out / "meta.json").read_text())
    meta["config"]["climatology"]["start"] = starts[0]
    meta["joined_from"] = [str(p) for p in pieces]
    (out / "meta.json").write_text(json.dumps(meta))
    (out / "fields").mkdir()
    dt, every = float(meta["config"]["dt"]), float(meta["output_interval_s"])
    for i, p in enumerate(pieces):
        for f in sorted((p / "fields").iterdir()):
            step = f.stem.rsplit("_", 1)[-1]
            # the snapshot of the joint belongs to the piece that ends there; what lies before the first piece's window is no part of it
            if step.isdigit() and (int(step) * dt < starts[i] or (i and int(step) * dt <= starts[i])):
                continue
            # a run also saves its last step; off the 5-day beat, one long run would not have it in the middle
            if step.isdigit() and i < len(pieces) - 1 and int(step) * dt % every:
                continue
            to = out / "fields" / f.name
            if not to.exists():
                os.symlink(f, to)
    join_hours(out, pieces)
    return out


def join_hours(out, pieces):
    """The hourly stream of all pieces in one `weather` folder (links, in time order), if every piece has the same one."""
    have = [p / "weather/weather.json" for p in pieces]
    if not all(f.exists() for f in have):
        if any(f.exists() for f in have):
            raise SystemExit("some pieces have an hourly stream and some have not")
        return
    info = [json.loads(f.read_text()) for f in have]
    if any(i["fields"] != info[0]["fields"] or i["every_s"] != info[0]["every_s"] for i in info):
        raise SystemExit("the hourly streams of the pieces differ")
    (out / "weather").mkdir()
    (out / "weather/weather.json").write_text(json.dumps(info[0]))
    for n in ["time"] + [f["name"] for f in info[0]["fields"]]:
        (out / "weather" / n).mkdir()
        for i, p in enumerate(pieces):
            for f in (p / "weather" / n).glob("*.npy"):
                os.symlink(f, out / "weather" / n / f"{i:02d}_{f.name}")


# ---- one run ------------------------------------------------------------------------------------------------------------
def water(run):
    """E4n of the run over its own window: verdict, rows and the five s."""
    table, masks = cw.frozen()
    cfg = json.loads((run / "meta.json").read_text())["config"]
    d = cw.read(run, cw.seconds(cfg["climatology"]["start"]) / DAY, cw.seconds(cfg["length"]) / DAY, masks)
    verdict, rows, why = cw.judge(table, *cw.values(d))
    return {"verdict": verdict, "why": why, "rows": rows, "s": {r["region"]: r["s"] for r in rows if "s" in r}}


def energy(run):
    """Split of the net against CERES (maps), global and 20S-20N, and the exact net."""
    m, o = ed.fields_model(run / "climatology"), ed.fields_ceres(42)
    w = ed.weights(*m["S"].shape)
    lat = np.degrees(np.asarray(json.loads((run / "meta.json").read_text())["grid"]["lat"]))
    trop = np.repeat(((lat >= -20) & (lat < 20))[:, None], w.shape[1], 1)
    p = ed.parts(m, o)
    start = json.loads((run / "climatology/sums.json").read_text())["start_s"]
    return {"net_exact": ed.toa_rate(run, start)[0], "net_maps": ed.mean(m["S"] - m["R"] - m["OLR"], w),
            "ceres_net": ed.mean(o["S"] - o["R"] - o["OLR"], w), "split": {k: ed.mean(v, w) for k, v in p.items()},
            "d_sw": ed.mean(p["cre_sw"], w), "d_sw_trop": ed.mean(p["cre_sw"], w, trop)}


def sound(run):
    """Rows of a sound run (plan, section 1), as tools/ladder_sheet.py reads them."""
    import ladder_sheet as ls
    with read_only():
        rows, _ = ls.health(ls.Run(run))
    made = json.loads((run / "meta.json").read_text())["run_health"]["closure"]["energy_atm_W_m2"]
    rows["made energy within +-0.10 W m-2"] = (bool(abs(made) <= 0.10), f"{made:+.3f}")
    rows["the smoothing's own share <= 0.01 W m-2"] = (None, "NOT READ, no source in the run's output")
    return rows


def dry_humidity(n):
    """T42 limit for the mean of n read years (question 450, owner, 2026-12-31; s: docs/plans/earth-tuning-dry-spread.md)."""
    if n < 2:
        raise SystemExit("the humidity of the driest land is judged on two read years or more")
    return DRY_RH + DRY_S / n**0.5


def dry_rain(n, allowance=None):
    """T42 limit [mm/yr] for the mean of n read years: 210, or 210 + s / sqrt(n) with the switch on. `allowance` overrides the switch."""
    if n < 2:
        raise SystemExit("the rain of the driest land is judged on two read years or more")
    return DRY_RAIN + (DRY_RAIN_S / n**0.5 if (RAIN_ALLOWANCE if allowance is None else allowance) else 0.0)


def rain_limit(r):
    """Limit of a scored run; 210 for T21 and for single folders, as `humidity_limit`."""
    n = len(r.get("pieces", []))
    return dry_rain(n) if r["p5"].get("truncation") == 42 and n > 1 else DRY_RAIN


def both_rain(mean, n):
    """One line with both wordings for a T42 mean of n years; the one in force is named."""
    word = lambda lim: f"{'kept' if mean <= lim else 'LOST'} (limit {lim:.4f}, {mean - lim:+.4f})"  # noqa: E731
    return (f"driest land, rain {mean:.4f} mm/yr, mean of {n} years: 210 alone: {word(dry_rain(n, False))}; 210 + {DRY_RAIN_S:.6f}/sqrt({n}): {word(dry_rain(n, True))}; "
            f"in force: {'the second' if RAIN_ALLOWANCE else '210 alone'}")


def humidity_limit(r):
    """Limit of a scored run: with its allowance at T42, 0.347 as it was for T21 and for single folders."""
    n = len(r.get("pieces", []))
    return dry_humidity(n) if r["p5"].get("truncation") == 42 and n > 1 else DRY_RH


def driest(run):
    """Rain [mm/yr] on the driest land and, with hourly rain, the humidity there on rainless days."""
    _, _, w, _, _, reg = wb.observed()
    m = reg[DRIEST]
    rain = np.load(run / "climatology/mean_precip.npy").astype(float) * DAY * YEAR
    out = {"rain": float((rain * w)[m].sum() / np.broadcast_to(w, rain.shape)[m].sum()), "humidity": None}
    if (run / "weather/precip").is_dir():
        ps = np.load(wb.DATA / "out/q56/gate_view/climatology/monthly_ps.npy").astype(float).mean(0)
        rh = wb.rainless(run, {DRIEST: m}, w, wb.level_weights(ps), True)
        start = json.loads((run / "climatology/sums.json").read_text())["start_s"]
        first = round(start / DAY / YEAR) + 1
        out["humidity"] = float(np.mean([v["rh"] for k, v in rh.items() if k.split("|")[1] == "24 h" and int(k.split("|")[0]) >= first]))
    return out


def early(run):
    """Number of `cl` snapshots before the scoring window. tools/p5_score.py takes them into the winter low cloud (E5): it begins at model
    year 2 whatever the window is. The pieces of the start run and of the candidates have none; older runs do."""
    meta = json.loads((run / "meta.json").read_text())["config"]
    start = cw.seconds(meta["climatology"]["start"])
    return sum(YEAR * DAY <= int(f.stem.split("_")[1]) * float(meta["dt"]) < start for f in (run / "fields").glob("cl_[0-9]*.npy"))


def one(run):
    import p5_score
    run = pathlib.Path(run).resolve()
    with read_only():
        p5 = p5_score.score(run)
    e4n, en = water(run), energy(run)
    s = list(e4n["s"].values())
    with_c, without = totals(p5["E"], s)
    return {"run": str(run), "commit": json.loads((run / "meta.json").read_text())["git_hash"], "J": with_c, "J_without_C": without,
            "C": capped(s), "E4n": max(s), "early_snapshots": early(run), "e4n": e4n, "energy": en, "n1": bool(abs(en["net_exact"] - en["ceres_net"]) <= 3.0), "p5": p5}


def score(runs, joined=None):
    runs = [pathlib.Path(r).resolve() for r in runs]
    if len(runs) > 1 and not joined:
        raise SystemExit("yearly pieces need --joined, a new folder")
    r = one(join(joined, runs) if len(runs) > 1 else runs[0])
    r["pieces"] = [str(x) for x in runs]
    r["sound"] = [sound(x) for x in runs]
    dry = [driest(x) for x in runs]
    mean = lambda k: None if any(d[k] is None for d in dry) else float(np.mean([d[k] for d in dry]))  # noqa: E731
    r["driest"] = {"rain": mean("rain"), "humidity": mean("humidity")}
    r["years"] = []
    for x in runs if len(runs) > 1 else []:
        y = one(x)
        r["years"].append({"run": str(x), "J": y["J"], "J_without_C": y["J_without_C"], "C": y["C"], "E4n": y["E4n"], "E": y["p5"]["E"],
                           "net_exact": y["energy"]["net_exact"]})
    return r


def show(name, r):
    import p5_rows
    en, p5 = r["energy"], r["p5"]
    print(f"== {name} ({r['commit']}) ==")
    print(f"J with C {r['J']:.2f}   J without C {r['J_without_C']:.2f}   C {r['C']:.3f}")
    print("  " + "  ".join(f"{k} {v:.2f}" for k, v in p5["E"].items() if k != "E4") + f"   (old E4, no part of J: {p5['E']['E4']:.2f})")
    if r["early_snapshots"]:
        print(f"  NOTE: E5 also reads {r['early_snapshots']} snapshots from before the scoring window")
    print(f"E4n, uncapped, limit 1: {r['E4n']:.2f}, {r['e4n']['verdict']};  s: " + ", ".join(f"{k} {v:.2f}" for k, v in r["e4n"]["s"].items()))
    print(f"net at the top: exact {en['net_exact']:+.2f}, maps {en['net_maps']:+.2f}, CERES {en['ceres_net']:+.2f}; {NO_AEROSOL}; N1 (exact) {'met' if r['n1'] else 'NOT met'}")
    print("split against CERES: " + ", ".join(f"{k} {en['split'][k]:+.2f}" for k in ed.PARTS) + f";  H2 reads {en['d_sw']:+.2f}")
    print(f"cloud effect {p5['p4']['sw_cre']:.1f} / {p5['p4']['lw_cre']:.1f}, cover {p5['p4']['cover']:.3f}, rain {p5['precip']:.2f} mm/day")
    print(f"P5 rows {p5['p5_count']} of {p5['p5_rows_counted']}; failed: " + (", ".join(f"{p5_rows.SHORT[i]} ({p5['p5_value'][i]})" for i, ok in enumerate(p5["p5_pass"]) if not ok) or "none"))
    print("filters failed: " + (", ".join(k for k, v in p5["filters"].items() if not v) or "none") + f"; cloud shape {'kept' if p5['p4']['shape'] else 'LOST'}")
    d = r["driest"]
    print(f"driest land: rain {d['rain']:.0f} mm/yr (at most {rain_limit(r):.4f}), humidity on rainless days "
          + (f"{d['humidity']:.3f} (at most {humidity_limit(r):.4f})" if d["humidity"] is not None else "NOT READ: no hourly rain in the output"))
    for i, a in enumerate(r["sound"]):
        bad = [f"{k}: {t}" for k, (ok, t) in a.items() if ok is not True]
        print(f"sound run, part {i + 1}: " + ("all rows" if not bad else "not met or not known: " + "; ".join(bad)))
    for y in r["years"]:
        print(f"  year alone, {pathlib.Path(y['run']).name}: J {y['J']:.2f}, without C {y['J_without_C']:.2f}, C {y['C']:.2f}, E4n {y['E4n']:.2f}, exact net {y['net_exact']:+.2f}")


# ---- two runs -----------------------------------------------------------------------------------------------------------
def beyond_chance(a, b, years_a, years_b):
    """(b - a, own scatter, counts): a difference counts only if it is larger than the larger of the runs' own ranges between years."""
    if min(len(years_a), len(years_b)) < 2:
        raise SystemExit("the chance rule needs at least two single years of each run")
    own = max(max(y) - min(y) for y in (years_a, years_b))
    return b - a, own, abs(b - a) > own


def compare(a, b):
    """Rows (quantity, change, own scatter, counts) of run b against the reference a, and the named rows b has lost."""
    rows = []
    get = {"J": lambda r: r["J"], "J without C": lambda r: r["J_without_C"], "C": lambda r: r["C"], "exact net": lambda r: r["energy"]["net_exact"] if "energy" in r else r["net_exact"]}
    get |= {k: (lambda r, k=k: (r["p5"]["E"] if "p5" in r else r["E"])[k]) for k in ("E1", "E2", "E3", "E5", "E6", "E7", "E8")}
    for n, g in get.items():
        rows.append((n, *beyond_chance(g(a), g(b), [g(y) for y in a["years"]], [g(y) for y in b["years"]])))
    import p5_rows
    lost = [p5_rows.SHORT[i] for i, (x, y) in enumerate(zip(a["p5"]["p5_pass"], b["p5"]["p5_pass"])) if x and not y]
    lost += [k for k, v in a["p5"]["filters"].items() if v and not b["p5"]["filters"][k]]
    lost += ["cloud maxima and minima by latitude"] * (a["p5"]["p4"]["shape"] and not b["p5"]["p4"]["shape"]) + ["N1"] * (a["n1"] and not b["n1"])
    met = lambda r, k: all(x[k][0] is True for x in r["sound"])  # noqa: E731  in every piece
    lost += [f"sound run: {k}" + ("" if any(x[k][0] is False for x in b["sound"]) else " (not known)") for k in a["sound"][0] if met(a, k) and not met(b, k)]
    for k, own, lim in (("rain", rain_limit(a), rain_limit(b)), ("humidity", humidity_limit(a), humidity_limit(b))):
        x, y = a["driest"][k], b["driest"][k]
        if y is None or y > lim:  # the written number decides, also where the reference misses it (docs/plans/earth-tuning-amendment-c.md)
            lost.append(f"driest land, {k}" + (" (not read)" if y is None else "" if x is not None and x <= own else " (the reference does not keep it either)"))
    return rows, lost


def foretold(a, b, screen, name):
    """[(quantity, change the screen foretold, real change)]: set `name` of the screen made on run a, against run b with those constants."""
    if screen["run"] != a["run"]:
        raise SystemExit(f"the screen was made on {screen['run']}, not on {a['run']}")
    old, new = screen["sets"][0], next(e for e in screen["sets"] if e["name"] == name)
    rows = [(k, new["E"][k] - old["E"][k], b["p5"]["E"][k] - a["p5"]["E"][k]) for k in ("E1", "E2")]
    for k in ("sw_cre", "lw_cre"):
        rows.append((f"{k}, global", new[k] - old[k], b["p5"]["p4"][k] - a["p5"]["p4"][k]))
    rows.append(("exact net", new["net_exact"] - old["net_exact"], b["energy"]["net_exact"] - a["energy"]["net_exact"]))
    for n in a["p5"]["bands"]:
        if n in new["bands"]:
            rows.append((f"sunlight, {n}", new["bands"][n]["sw"] - old["bands"][n]["sw"], b["p5"]["bands"][n]["sw"] - a["p5"]["bands"][n]["sw"]))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("score")
    s.add_argument("name")
    s.add_argument("runs", nargs="+")
    s.add_argument("--joined")
    s.add_argument("--json", required=True)
    c = sub.add_parser("compare")
    c.add_argument("a")
    c.add_argument("b")
    c.add_argument("--screen", nargs=2, metavar=("JSON", "SET"), help="also print what the screen foretold for run B beside what came")
    a = ap.parse_args()
    if a.cmd == "score":
        r = score(a.runs, a.joined)
        pathlib.Path(a.json).write_text(json.dumps({"name": a.name} | r, indent=1, default=float))
        show(a.name, r)
        return
    x, y = (json.loads(pathlib.Path(p).read_text()) for p in (a.a, a.b))
    rows, lost = compare(x, y)
    print(f"{y['name']} against {x['name']}")
    for n, d, own, ok in rows:
        print(f"  {n:12s} {d:+.2f}   own scatter between years {own:.2f}   {'COUNTS' if ok else 'within chance'}")
    print("named rows lost: " + (", ".join(lost) or "none"))
    for r in (x, y):
        if r["p5"].get("truncation") == 42 and len(r["pieces"]) > 1:
            print(f"  {r['name']}: {both_rain(r['driest']['rain'], len(r['pieces']))}")
    if a.screen:
        print("change foretold by the screen, real change:")
        for n, f, r in foretold(x, y, json.loads(pathlib.Path(a.screen[0]).read_text()), a.screen[1]):
            print(f"  {n:22s} {f:+7.2f} {r:+7.2f}")


if __name__ == "__main__":
    main()
