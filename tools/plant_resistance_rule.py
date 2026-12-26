#!/usr/bin/env python3
"""The Earth-year rule of the plant resistance (docs/plans/plant-resistance.md, section 11), from saved output only.

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/plant_resistance_rule.py limits          # reference, control, scatter, limits; the rule on runs of the unchanged model
    $P tools/plant_resistance_rule.py score RUN       # one judged year of the test run against the frozen limits

Needs `tools/ladder_sheet.py measure` of the same run first (its section A, the rows of P4 and P5, humidity). Every row is a
score that is better when smaller; "worse" is a rise above the control by more than the row's allowance.

- Land: cells of land >= 0.99 north of 60S with X-BASE values (the mask of tools/surface_heat_split.py). Boxes: its 13.
- References: evaporation X-BASE 2003-2012, in a year's mean at most the rain; sensible heat CERES net radiation minus X-BASE;
  runoff share 1 - evaporation / GPCP rain; 2 m temperature the station maps, with the 6.5 K/km of tools/scorecard.py.
  Rain: GPCP on the T42 grid as every other sheet uses it.
- Scatter of one year: from pairs of years of the same model with another course of the weather, sqrt(sum d^2 / 2n), and where
  the gate's snapshots give the row, also the spread of its years 2-6; the larger one counts.
- Allowance and chance error belong to (one year) minus (mean of the control's two years): scatter * sqrt(1 + 1/2).
"""
import argparse
import json
import os
import pathlib

import ladder_sheet as ls  # first: it limits the threads
import numpy as np

import scorecard as sc
import surface_heat_split as shs
import water_budget as wb

MAPS = pathlib.Path(os.environ.get("LADDER_ROOT", wb.ROOT.parent / "tcm-wt-maps"))
SHEETS = MAPS / "out/ladder/sheet"
LIMITS = wb.ROOT / "docs/plans/plant-resistance-limits.json"
CONTROL = [MAPS / "out/ladder/sea/years", MAPS / "out/ladder/sea/year9"]
SAME = [CONTROL, [MAPS / "out/q141/year", ls.DATA / "out/q56/gate_view"]]  # pairs of years of one model
OTHER = [MAPS / "out/ladder/rain/cam3/years", MAPS / "out/ladder/rain/ifs/years"]  # known changed runs: do the rows react?
D2 = 86400 / shs.LV
A = shs.weights()
SEASONS = {"DJF": [11, 0, 1], "MAM": [2, 3, 4], "JJA": [5, 6, 7], "SON": [8, 9, 10]}
HUMIDITY = 0.024  # width of the rain rule of 2026-12-25 (docs/plans/earth-ladder.md, 5b)

# (key, words, unit, digits): the harm rows
HARM = [("LE months", "evaporation by region and month, error", "W m-2", 1), ("H regions", "sensible heat by region, error", "W m-2", 1),
        ("runoff", "runoff share of land rain, distance from the reference", "", 3), ("T months", "2 m temperature by region and month, error", "K", 2),
        ("T summer warm", "2 m temperature, local summer, all land, excess above the stations' map", "K", 2),
        ("rain land", "|ln(rain/GPCP)|, all land", "", 3), ("rain regions", "|ln(rain/GPCP)|, mean of the 13 boxes", "", 3), ("rain driest", "|ln(rain/GPCP)|, driest class below 60 deg", "", 3),
        ("rain map", "1 - map correlation of rain", "", 3), ("net top", "net balance at the top, distance from CERES", "W m-2", 2)]


def reference():
    r = shs.land_ref()
    lon = (ls.LON + 180) % 360 - 180
    ok = (np.load(sorted((CONTROL[0] / "fields").glob("land_*.npy"))[0]) >= 0.99) & (r["cov"].mean(0) > 0.5) & (ls.LAT > -60)[:, None] & np.isfinite(r["le"]).all(0)
    box = {n: ok & ((ls.LAT >= s) & (ls.LAT <= t))[:, None] & ((lon >= w) & (lon <= e))[None] for n, s, t, w, e in shs.BOXES}
    R = lambda n: np.load(ls.DATA / f"reference/derived/t42/{n}.npy").astype(float)  # noqa: E731
    top = float(((R("rsdt_ceres") - R("rsut_ceres") - R("rlut_ceres")).mean(0) * ls.W).sum())
    return dict(ok=ok, box=box, le=r["le"], p=r["p"], rn=r["rn"], pr=R("pr") / D2, tas=R("tas"), orog=R("orog_tas_ref"), top=top, driest=wb.observed()[5][ls.CLASS])


REF = reference()


def mean(x, k):
    """Area mean over the cells k of a map or of each month."""
    return np.average(x[..., k], weights=A[k], axis=-1)


def boxes(x):
    return np.stack([mean(x, k) for k in REF["box"].values()])


def rms(x):
    return float(np.sqrt(np.mean(x ** 2)))


def rows(p, t, le=None, h=None, ro=None, top=None, orog=None):
    """Scores and plain values from monthly maps [W m-2, K]; rain as latent heat."""
    ok, o = REF["ok"], {}
    oro = np.minimum(REF["le"].mean(0), REF["p"].mean(0))
    ln = lambda k: abs(float(np.log(mean(p.mean(0), k) / mean(REF["pr"].mean(0), k))))  # noqa: E731
    d = t + 0.0065 * (orog - REF["orog"]) - REF["tas"]
    o["T months"] = rms(boxes(d))
    north = (ls.LAT > 0)[:, None]
    summer = np.where(north, d[SEASONS["JJA"]].mean(0), d[SEASONS["DJF"]].mean(0))
    o["T summer"] = float(mean(summer, ok))
    o["T summer warm"] = max(o["T summer"], 0.0)
    o["rain land"], o["rain driest"] = ln(ok), ln(REF["driest"])
    o["rain regions"] = float(np.mean([ln(k) for k in REF["box"].values()]))
    o["rain map"] = 1 - sc.wcorr(p.mean(0), REF["pr"].mean(0), ls.W)
    o["P land"] = float(mean(p.mean(0), ok))
    if top is not None:
        o["net top value"], o["net top"] = top, abs(top - REF["top"])
    if le is not None:
        o["LE land"], o["H land"] = float(mean(le.mean(0), ok)), float(mean(h.mean(0), ok))
        o["LE months"] = rms(boxes(le) - boxes(REF["le"]))
        o["H regions"] = rms(boxes(h.mean(0)) - boxes(REF["rn"].mean(0) - oro))
        o["runoff share"] = float(mean(ro.mean(0), ok) / mean(p.mean(0), ok))
        o["runoff"] = abs(o["runoff share"] - (1 - mean(oro, ok) / mean(REF["p"].mean(0), ok)))
        o["regions"] = {n: {"LE": float(mean(le.mean(0), k)), "LE ref": float(mean(oro, k)), "H": float(mean(h.mean(0), k)), "P": float(mean(p.mean(0), k)), "P ref": float(mean(REF["pr"].mean(0), k)),
                            "T error": {s: float(mean(d[m].mean(0), k)) for s, m in SEASONS.items()}} for n, k in REF["box"].items()}
        e = REF["box"]["Europe"]
        o["Europe LE by month"], o["Europe LE ref"] = [float(x) for x in mean(le, e)], [float(x) for x in mean(REF["le"], e)]
    return {k: float(v) if isinstance(v, np.floating) else v for k, v in o.items()}


def measure(path):
    path = pathlib.Path(path).resolve()
    g = lambda n: np.load(path / f"climatology/monthly_{n}.npy").astype(float)  # noqa: E731
    sheet = json.loads((SHEETS / f"{path.parent.name}_{path.name}.json").read_text())
    meta = json.loads((path / "meta.json").read_text())
    if sheet["commit"] != meta["git_hash"] or abs(sheet["rows"]["LE globe"] - ls.gm(g("lhf"))) > 1e-9:
        raise SystemExit(f"{path}: the ladder sheet belongs to another version of this run; measure it again")
    oro = np.load(sorted((path / "fields").glob("orog_*.npy"))[0]).astype(float)
    o = rows(g("precip") * shs.LV, g("tas"), g("lhf"), g("shf"), g("mrro") * shs.LV, sheet["rows"]["net top"], oro)
    o["humidity"] = sheet["rows"]["rainless humidity"]
    o["A"] = {k: v[0] for k, v in sheet["A"].items()}
    o["gate rows"] = sheet["gate rows"]
    o["years"], o["plants"] = sheet["years"], meta["run_health"].get("plant_resistance")
    bad = [k for k in ("LE land", "humidity", *(h[0] for h in HARM)) if not np.isfinite(o[k])]
    if bad:
        raise SystemExit(f"{path}: not finite: {', '.join(bad)}; nothing is judged")
    for k in ("evaporation globe", "convective share", "stations maximum", "stations minimum", "T land winter", "snow February", "low"):
        o[f"info {k}"] = sheet["rows"].get(k)
    return o


def snapshot_years():
    """The rows that the gate's single years 2-6 give (73 snapshots each: wider than a run's own means)."""
    out = []
    for y in range(2, 7):
        r = ls.Year(y)
        oro = np.load(sorted((r.path / "fields").glob("orog_*.npy"))[0]).astype(float)
        out.append(rows(r.get("precip") * shs.LV, r.get("tas"), top=ls.totals(r)["net top"], orog=oro))
    return out


def passed(v):
    """Rows of P4 and P5 that pass, by name."""
    return {k for k, x in (v.items() if isinstance(v, dict) else ((q[0], q[1]) for q in v)) if x in (True, "pass")}


def judge(lim, x, base):
    """The rule: word on the excess, list of harms."""
    fall = lim["control"]["LE land"] - x["LE land"] if base is None else base["LE land"] - x["LE land"]
    b = lim["control"] if base is None else base
    word = "Main cause" if fall >= lim["main cause from"] else "Contributes" if fall >= lim["contributes from"] else "Not the main cause"
    harm = [k for k, *_ in HARM if x[k] - b[k] > lim["allowance"][k]]
    if abs(x["humidity"] - b["humidity"]) > HUMIDITY:
        harm.append("humidity")
    if x["LE land"] < lim["reference LE land"] - 2 * lim["chance error"]:
        harm.append("evaporation below the reference")
    harm += [f"A: {k}" for k, ok in x["A"].items() if ok is False]
    harm += [f"P4/P5: {k}" for k in sorted(passed(b["gate rows"]) - passed(x["gate rows"]))]
    return word, fall, harm


def average(a, b):
    if isinstance(a, dict):
        return {k: average(a[k], b[k]) for k in a}
    if isinstance(a, list):
        return [average(x, y) for x, y in zip(a, b)]
    if isinstance(a, bool) or a is None or isinstance(a, str):
        return a if a == b else False
    return 0.5 * (a + b)


def limits():
    pairs = [[measure(r) for r in p] for p in SAME]
    snap = snapshot_years()
    control = average(*pairs[0])
    ref = mean(np.minimum(REF["le"].mean(0), REF["p"].mean(0)), REF["ok"])
    e, scatter = control["LE land"] - float(ref), {}
    for k in ["LE land", "H land", "P land", "runoff share", "T summer", "net top value"] + [h[0] for h in HARM]:
        a = (sum((x[k] - y[k]) ** 2 for x, y in pairs) / (2 * len(pairs))) ** 0.5
        b = float(np.std([s[k] for s in snap], ddof=1)) if k in snap[0] else None
        scatter[k] = {"pairs": a, "gate years 2-6": b, "used": max(a, b or 0)}
    scatter["T summer warm"] = scatter["T summer"]  # cut off at 0, its own spread would be too small
    chance = scatter["LE land"]["used"] * 1.5 ** 0.5
    lim = {"control": control, "reference LE land": float(ref), "reference net top": REF["top"], "E": e, "chance error": chance, "judgeable": e / 5 >= 2 * chance,
           "contributes from": round(e / 5, 1), "main cause from": round(e / 2, 1), "scatter": scatter,
           "allowance": {k: 2 * scatter[k]["used"] * 1.5 ** 0.5 for k, *_ in HARM}}
    LIMITS.write_text(json.dumps(lim, indent=1, default=float) + "\n")
    print(f"land evaporation: control {control['LE land']:.1f}, reference {ref:.1f}, E {e:.1f}, chance error {chance:.2f}; contributes from {lim['contributes from']}, main cause from {lim['main cause from']}; judgeable {lim['judgeable']}")
    print("\n| row | control | scatter: pairs | gate years | allowance |\n|---|---|---|---|---|")
    for k, w, u, n in HARM:
        s = scatter[k]
        print(f"| {w}{', ' + u if u else ''} | {control[k]:.{n}f} | {s['pairs']:.{n + 1}f} | {'-' if s['gate years 2-6'] is None else format(s['gate years 2-6'], f'.{n + 1}f')} | {lim['allowance'][k]:.{n}f} |")
    print("\nUNCHANGED MODEL, one year against the other year")
    for p, m in zip(SAME, pairs):
        for i, j in ((0, 1), (1, 0)):
            show(f"{p[i].parent.name}/{p[i].name} against {p[j].parent.name}/{p[j].name}", lim, m[i], m[j])
    print("\nKNOWN CHANGED RUNS against the control (two years each)")
    for p in OTHER:
        show(f"{p.parent.name}/{p.name}", lim, measure(p), None)


def show(name, lim, x, base):
    b = base or lim["control"]
    word, fall, harm = judge(lim, x, base)
    print(f"{name}: evaporation falls by {fall:+.2f}: {word}; harm: {', '.join(harm) or 'none'}\n   " + "; ".join(f"{k} {x[k] - b[k]:+.3f}/{lim['allowance'][k]:.3f}" for k, *_ in HARM) + f"; humidity {x['humidity'] - b['humidity']:+.3f}/{HUMIDITY}")


def planned(x):
    """What keeps a run from being judged: another case than the plan's, or a row of section A not measured."""
    why = [f"section A, {k}: not known" for k, ok in x["A"].items() if ok is None]
    if x["years"] != [8]:
        why.append(f"judged years {x['years']}, not year 8 alone")
    if not x["plants"] or x["plants"]["stomatal_resistance"] != 67.0:
        why.append(f"plant resistance {x['plants']}, not 67 s/m")
    return why


def score(run):
    lim = json.loads(LIMITS.read_text())
    x, b = measure(run), lim["control"]
    if why := planned(x):
        raise SystemExit("NOT JUDGED: " + "; ".join(why))
    word, fall, harm = judge(lim, x, None)
    print(f"RULE: evaporation of land {x['LE land']:.1f} ({b['LE land']:.1f}), falls by {fall:.1f} +- {lim['chance error']:.1f} of {lim['E']:.1f}: {word}")
    print(f"HARM: {', '.join(harm) or 'none'}\nRESULT: {'PASSED' if word != 'Not the main cause' and not harm else 'NOT PASSED'}\n\n| row | test | control | change | allowance |\n|---|---|---|---|---|")
    for k, w, u, n in HARM:
        print(f"| {w}{', ' + u if u else ''} | {x[k]:.{n}f} | {b[k]:.{n}f} | {x[k] - b[k]:+.{n}f} | {lim['allowance'][k]:.{n}f} |")
    print(f"| humidity on rainless days, driest class | {x['humidity']:.3f} | {b['humidity']:.3f} | {x['humidity'] - b['humidity']:+.3f} | +-{HUMIDITY} |\n\nBESIDE IT")
    for k in ("LE land", "H land", "P land", "runoff share", "T summer", "net top value", *(k for k in x if k.startswith("info "))):
        if x[k] is not None and b[k] is not None:
            print(f"  {k}: {x[k]:.3f} ({b[k]:.3f})")
    print("  Europe, evaporation by month: " + " | ".join(" ".join(f"{v:.0f}" for v in q) for q in (x["Europe LE by month"], b["Europe LE by month"], x["Europe LE ref"])) + "  (test | control | X-BASE)")
    for n, r in x["regions"].items():
        c = b["regions"][n]
        print(f"  {n}: LE {r['LE']:.0f} ({c['LE']:.0f}, ref {r['LE ref']:.0f}), H {r['H']:.0f} ({c['H']:.0f}), rain {r['P']:.0f} ({c['P']:.0f}, ref {r['P ref']:.0f}), T error " + " ".join(f"{s} {v:+.1f} ({c['T error'][s]:+.1f})" for s, v in r["T error"].items()))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("limits")
    s.add_parser("score").add_argument("run")
    a = p.parse_args()
    limits() if a.cmd == "limits" else score(a.run)


if __name__ == "__main__":
    main()
