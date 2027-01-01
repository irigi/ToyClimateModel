#!/usr/bin/env python3
"""The limits of the smoothing on trial, with the numbers fixed on 2026-12-30 before any start run (docs/plans/earth-tuning.md, sections 1
and 6, branch tuning-plan; approved by the owner the same day).
TWO LIMITS WERE CORRECTED BY THE OWNER ON 2026-12-31, AFTER THE START RUNS WERE READ (question 450; docs/plans/earth-tuning-amendment-c.md):
- horizontal Courant number, T42: 0.8 in the years that are read, 1 in the left-out settling year (30 December: 0.8 in all three);
- humidity of the driest land on rainless days, T42: missed only if the mean of the n years read is above 0.347 + 0.006809 / sqrt(n)
  (docs/plans/earth-tuning-dry-spread.md; 30 December: above 0.347).
Rain of the driest land, T42: missed only if the mean of the n years read is above 210 + 31.637033 / sqrt(n) mm/yr (question 455, owner,
2027-01-01; until then 210; docs/plans/earth-tuning-years-4-6.md; switch RAIN_ALLOWANCE in tools/tuning_score.py). Strict 210 is printed beside it.
Under the wording of 30 December the start run with 2.4 h MISSED both. Everything else, all of T21 included, is as fixed on 30 December.

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/tuning_limits.py t42 LEFT_OUT YEAR1 YEAR2 --score S.json    # a T42 run: "HOLDS" or "DOES NOT HOLD", with its smoothing and step
    $P tools/tuning_limits.py t42 YEAR4 YEAR5 YEAR6 --all-read --score S3.json  # years 4 to 6 of winner and start: nothing left out
    $P tools/tuning_limits.py t42 LEFT_OUT YEAR1 YEAR2 YEAR3 --score S.json     # one left out, three read (question 457, docs/plans/earth-tuning-12h-again.md)
    $P tools/tuning_limits.py t21 DIR_12H DIR_2P4H                       # 12 h at T21 against 2.4 h: years 14 to 18 (13 is left out)
    $P tools/tuning_limits.py trial YEAR... --score S.json --t21 DIR_12H DIR_2P4H   # saved years, then every limit broken on made-up numbers

S.json: tools/tuning_score.py score NAME YEAR1 YEAR2 --joined DIR --json S.json. The same T42 limits hold for every candidate and the winner.
--all-read (docs/plans/earth-tuning-years-4-6.md): S3.json is the score of all three years; horizontal Courant number 0.8 in every step of them,
the waves over all 36 months, named rows on the mean of the three, humidity with n = 3. `trial` takes --all-read too. N1 is not among these
limits; tools/tuning_score.py gives it.
T42: the last three waves (l 40 to 42) against the power law of l 14 to 28 by rule (A) of tools/earth_smoothing.py, on the 24 monthly means
of the two read years; the left-out year is read for the Courant numbers, temperatures and finite values alone.
T21: the frozen rule for "clear harm" of tools/earth_smoothing_t21.py (`summary`) with its old allowances
(docs/plans/earth-smoothing-t21-limits.json), and the named rows of the plan that 2.4 h keeps.
earth_smoothing_t21.py, earth_smoothing_long.py and that file are unchanged copies from the branch earth-smoothing.
Return codes: 0 holds, 3 does not hold, 1 a limit could not be read.
"""
import argparse
import copy
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ladder_sheet as ls  # noqa: E402  first: it limits the threads
import numpy as np  # noqa: E402

import earth_smoothing as es  # noqa: E402
import earth_smoothing_long as el  # noqa: E402

SE = 2.8
LIMIT = {"horizontal": 0.8, "vertical": 1.0, "level 200": 1.14, "skin": (180.7, 340.1), "air": (158.1, 323.4), "made": 0.10, "share": 0.01}
SETTLING = 1.0  # horizontal Courant number in the left-out year
DRY = {"rain": 210.0, "humidity": 0.347}
NOT_COUNTED = ("NH snow Feb/Aug", "cost ≤ 30 min/yr")  # failing already (plan, section 1)
P4 = {"albedo": (0.27, 0.33), "olr": (228, 250), "net_toa": (-8, 8), "sw_cre": (-60, -30), "lw_cre": (15, 35), "cover": (0.5, 0.75)}


# ---- T42 --------------------------------------------------------------------------------------------------------------
def year(p, waves):
    """What the limits need of one year."""
    h = el.health(p)
    air = [(float(x.min()), float(x.max())) for x in (np.load(f) for f in (p / "fields").glob("t_[0-9]*.npy"))]
    o = {"horizontal": h["courant_max"]["value"], "above 0.8": h["steps_above_warn"], "above 1": h["steps_above_limit"], "vertical": h["vertical_courant_max"]["value"], "not finite": el.not_finite(p),
         "skin": (h["tested_range"]["cell_ts_min"]["value"], h["tested_range"]["cell_ts_max"]["value"]), "air": (min(a for a, _ in air), max(b for _, b in air))}
    if waves:
        for q in (200, 850):
            r, up = es.tail(es.monthly_spectra([p], q))
            if len(r) != 12:
                raise SystemExit(f"NOT READ: {p} has {len(r)} months of wind at {q} hPa")
            o[f"r {q}"], o[f"up {q}"] = r.tolist(), up.tolist()
    return o


def named(s, dry=True):
    """{named row the start run must keep: (kept, value)} from the score of the read years."""
    import p5_rows
    import tuning_score
    p5 = s["p5"]
    o = {k: (a <= p5["p4"][k] <= b, p5["p4"][k]) for k, (a, b) in P4.items()}
    o["cloud maxima and minima by latitude"] = (bool(p5["p4"]["shape"]), "")
    o |= {k: (bool(ok), v) for k, ok, v in zip(p5_rows.SHORT, p5["p5_pass"], p5["p5_value"]) if k not in NOT_COUNTED}
    for i, part in enumerate(s["sound"]):
        o |= {f"year {i + 1}, {k}": (ok, v) for k, (ok, v) in part.items() if "own share" not in k}
    if dry:
        o |= {f"driest land, {k}": (None if s["driest"][k] is None else s["driest"][k] <= lim, s["driest"][k])
              for k, lim in (("rain", tuning_score.dry_rain(len(s["pieces"]))), ("humidity", tuning_score.dry_humidity(len(s["pieces"]))))}
    return o


def share(p):
    """The temperature smoothing's own share of the made energy at the last instant [W m-2] (tools/energy_smoothing_forms.py)."""
    import energy_smoothing_forms as ef
    return float(ef.forms(p)["flux"][0])


def judge(years, rows, own, left=1):
    """[(limit, broken, text)] of the years; the first `left` of them (1 or 0) are left out as settling."""
    read = years[left:]
    out = []
    add = lambda n, broken, text: out.append((n, bool(broken), text))  # noqa: E731
    x = max(y["horizontal"] for y in read)
    n = sum(y["above 0.8"] for y in read)
    add("horizontal Courant number above 0.8 in the years read", x > LIMIT["horizontal"] or n, f"{x:.3f}, {n} steps")
    for y in years[:left]:
        add("horizontal Courant number above 1 in the left-out year", y["horizontal"] > SETTLING or y["above 1"], f"{y['horizontal']:.3f}, {y['above 1']} steps (above 0.8: {y['above 0.8']})")
    x = max(y["vertical"] for y in years)
    add("vertical Courant number above 1", x > LIMIT["vertical"], f"{x:.3f}")
    r, up = (np.array([y[f"{k} 200"] for y in read]) for k in ("r", "up"))
    x = float(np.exp(r.mean()))
    add("last three waves at 200 hPa / power law above 1.14", x > LIMIT["level 200"], f"{x:.3f}; by year " + ", ".join(f"{np.exp(q.mean()):.3f}" for q in r))
    u = up.ravel()
    add("hook at 200 hPa", u.mean() > SE * u.std(ddof=1) / len(u) ** 0.5, f"last three / the three before {np.exp(u.mean()):.2f}")
    s, e = el.slope(r)
    add("growth at 200 hPa", s > SE * e, f"{100 * s:+.1f} +- {100 * e:.1f} % a year (one standard error)")
    a, b = (np.concatenate([y[f"{k} 850"] for y in read]) for k in ("r", "up"))
    w = es.word(a, b)
    add('"energy piles up" at 850 hPa', w == "energy piles up", f'{np.exp(a.mean()):.2f}, "{w}"')
    for k in ("skin", "air"):
        lo, hi = min(y[k][0] for y in years), max(y[k][1] for y in years)
        add(f"{k} temperature outside {LIMIT[k][0]} to {LIMIT[k][1]} K", lo < LIMIT[k][0] or hi > LIMIT[k][1], f"{lo:.1f} to {hi:.1f}")
    bad = [f for y in years for f in y["not finite"]]
    add("a value not finite", bad, ", ".join(bad[:5]) or "none")
    if any(ok is None for ok, _ in rows.values()):
        raise SystemExit("NOT READ: " + ", ".join(k for k, (ok, _) in rows.items() if ok is None))
    lost = [f"{k} ({v})" for k, (ok, v) in rows.items() if not ok]
    add("a named row lost", lost, ", ".join(lost) or f"none of {len(rows)}")
    add("the smoothing's own share of the made energy above 0.01 W m-2", abs(own) > LIMIT["share"], f"{own:+.4f}")
    return out


def settings(paths):
    """What was run: "12 h, 10 min step". Refused if the three repairs are not on or the pieces differ."""
    out = set()
    for p in paths:
        c = json.loads((p / "meta.json").read_text())["config"]
        q = c["physics"]
        if not (c["diffusion"].get("conserve_energy") and (q.get("condensation") or {}).get("reevaporation") and q["boundary_layer"].get("ocean_scalar_roughness") == "smooth"):
            raise SystemExit(f"NOT READ: {p} does not have the three repairs on")
        out.add((c["diffusion"]["tau"], c["dt"]))
    if len(out) != 1 or (one := out.pop()) not in ((43200.0, 600.0), (8640.0, 900.0), (43200.0, 900.0)):
        raise SystemExit(f"NOT READ: smoothing and step are not those of the plan: {out or one}")
    return f"{one[0] / 3600:g} h WITH A STEP OF {one[1] / 60:g} min AT T42"


def pieces(paths, left):
    """The years follow each other, all ended with code 0: three, or four of which the first is left out."""
    paths = [pathlib.Path(p).resolve() for p in paths]
    end = [el.health(p)["model_day"] for p in paths]
    if len(paths) not in ((3, 4) if left else (3,)) or any(el.code(p) != "0" for p in paths) or any(abs(b - a - ls.YEAR) > 1e-6 for a, b in zip(end, end[1:])):
        raise SystemExit(f"NOT READ: not three finished years in a row (or one left out and three read): {[(p.name, el.code(p)) for p in paths]}, last days {end}")
    return paths


def say(out, what):
    for n, broken, text in out:
        print(f"  {'BROKEN' if broken else 'kept  '}  {n}: {text}")
    bad = [n for n, broken, _ in out if broken]
    print(f"{what}: " + (f"DOES NOT HOLD: {'; '.join(bad)}" if bad else "HOLDS"))
    return 3 if bad else 0


def t42(paths, score, dry=True, left=1):
    for p in map(pathlib.Path, paths):
        if el.code(p.resolve()) not in (None, "0"):
            print(f"  BROKEN  a stop by the model itself: {p.name}, code {el.code(p.resolve())}\nTHIS T42 RUN DOES NOT HOLD: a stop by the model itself")
            return 3, None
    paths = pieces(paths, left)
    if (paths[0] / "weather/precip").is_dir() == bool(left):  # only a left-out year has no hourly stream of the rain (tools/tuning_start.py)
        raise SystemExit(f"NOT READ: {paths[0]} is " + ("not a left-out year: three read years are judged with --all-read" if left else "a left-out year: it is judged without --all-read"))
    what, s = settings(paths) if dry else "SAVED YEARS WITHOUT 3a AT T42", json.loads(pathlib.Path(score).read_text())
    if what.startswith("12 h WITH A STEP OF 15 min") and (left, len(paths)) != (1, 4):
        raise SystemExit("NOT READ: 12 h with 15 min is judged on one left-out and three read years (question 457)")
    print(f"  {len(paths) - left} years read, {left} left out")
    if s["pieces"] != [str(p) for p in paths[left:]]:
        raise SystemExit(f"NOT READ: the score is of {s['pieces']}")
    x = [year(p, i >= left) for i, p in enumerate(paths)], named(s, dry), share(paths[-1])
    if dry:
        import tuning_score
        print("  both readings: " + tuning_score.both_rain(s["driest"]["rain"], len(s["pieces"])))
    return say(judge(*x, left), what + ("" if left else ", THREE READ YEARS")), x


# ---- T21 --------------------------------------------------------------------------------------------------------------
def arm21(paths, rainless="24 h", before=()):
    """Everything the T21 rule needs of one run. `before`: the left-out year, read for the Courant numbers alone ("any step"). The pair of 29 December has no hourly rain: "proxy", the rain at the snapshot."""
    import earth_smoothing_t21 as e2
    import water_budget as wb
    y = [e2.load(p) for p in paths]
    s = e2.scores(y)
    gate, air = e2.gate_rows(paths)
    h = e2.stability([*before, *paths])
    wt = wb.level_weights(np.load(paths[0] / "climatology/monthly_ps.npy").astype(float).mean(0))
    rh = [v["rh"] for p in paths for k, v in wb.rainless(p, {"d": e2.REF["driest"]}, e2.W2, wt, rainless == "24 h").items() if k == f"{int(p.name[1:])}|{rainless}|d"]
    if len(rh) != len(paths):
        raise SystemExit(f"NOT READ: humidity on rainless days in {len(rh)} of {len(paths)} years")
    made = [float(q["numbers"][2]) for q in y]
    keep = {f"P4/P5 row lost: {k}": ok for k, ok in gate.items() if "snow" not in k.lower()}
    keep |= {"energy closure <= 0.5": air["energy closure"] <= 0.5, "water closure <= 1e-3": air["water closure"] <= 1e-3, "humidity fixer <= 1 % a day": air["fixer"] <= 1,
             "storm index G <= 2": s["G"] <= 2, "largest Courant number < 1": h["largest Courant number"] < 1, "largest vertical number < 1": h["largest vertical number"] < 1,
             "made energy within 0.10": max(map(abs, made)) <= LIMIT["made"], "the smoothing's own share within 0.01": abs(share(paths[-1])) <= LIMIT["share"],
             "driest land, rain <= 210 mm/yr": s["rain driest mm"] <= DRY["rain"], "driest land, humidity <= 0.347": float(np.mean(rh)) <= DRY["humidity"]}
    return {"scores": s, "keep": {k: bool(v) for k, v in keep.items()}, "steps above 1": [h["steps above 1"], h["vertical steps above 1"]],
            "extra": {"made energy": made, f"humidity on rainless days, {rainless}": rh, "largest Courant number": h["largest Courant number"]}}


def judge21(a, c, frozen):
    """a: 12 h, c: 2.4 h. Returns the harm by the frozen rule and what is only told."""
    import earth_smoothing_t21 as e2
    lim, unsure = frozen["rows"], frozen["P4/P5 rows that change within the 2.4 h run"]
    change = {k: a["scores"][k] - c["scores"][k] for k in lim}
    lost = [k if k.startswith("P4/P5") else f"named row lost: {k}" for k, ok in c["keep"].items() if ok and not a["keep"][k]]
    weak = [k for k in lost if any(k.endswith(u) for u in unsure)]
    steps = [f"more steps above Courant number 1: {n} against {m}" for n, m in zip(a["steps above 1"], c["steps above 1"]) if n > m]
    # `summary` gives gain and harm in one line; the harm alone decides, so gains are taken out
    keys = [k for k, *_ in e2.ERRORS if k != "T summer"]
    worse = {k: max(change[k], 0.0) if k in keys else change[k] for k in change}
    word = e2.summary(worse, lim, [k for k in lost if k not in weak], [], steps)
    return word, change, weak


def t21(dirs):
    import earth_smoothing_t21 as e2
    arms = []
    for d, tau in zip(map(pathlib.Path, dirs), (43200.0, 8640.0)):
        paths = [d.resolve() / f"y{y}" for y in range(13, 19)]
        for p in paths:
            if el.code(p) not in (None, "0"):
                if tau == 43200.0:
                    print(f"12 h AT T21: DOES NOT HOLD: the model stopped itself in {p.name}, code {el.code(p)}")
                    return 3
                raise SystemExit(f"NOT READ: the 2.4 h run stopped itself in {p.name}")
            if el.code(p) is None or json.loads((p / "meta.json").read_text())["config"]["diffusion"]["tau"] != tau:
                raise SystemExit(f"NOT READ: {p} is not finished or not the run of the plan")
        arms.append(arm21(paths[1:], before=paths[:1]))
    return tell21(*arms)


def tell21(a, c):
    import earth_smoothing_t21 as e2
    frozen = json.loads((ls.ROOT / "docs/plans/earth-smoothing-t21-limits.json").read_text())
    word, change, weak = judge21(a, c, frozen)
    print("| error row | 2.4 h | 12 h | change | old allowance | share |\n|---|---|---|---|---|---|")
    for k, w, u, n in e2.ERRORS:
        al = frozen["rows"][k]["allowance"]
        print(f"| {w}{', ' + u if u else ''} | {c['scores'][k]:.{n}f} | {a['scores'][k]:.{n}f} | {change[k]:+.{n}f} | {al:.{n + 1}f} | {change[k] / al:+.2f} |")
    for n, x in (("2.4 h", c), ("12 h", a)):
        print(f"{n}: named rows not met: {', '.join(k for k, ok in x['keep'].items() if not ok) or 'none'}; steps above 1: {x['steps above 1']}; {x['extra']}")
    if weak:
        print("weak evidence by the frozen rule, not counted: " + "; ".join(weak))
    harm = word.startswith("CLEAR HARM")
    print(f"12 h AT T21: {'DOES NOT HOLD: ' + word if harm else 'HOLDS (no clear harm)'}")
    return 3 if harm else 0


# ---- trials -----------------------------------------------------------------------------------------------------------
def broken42(x, left=1):
    """Every T42 limit broken on made-up numbers, one at a time: each must fire, and it alone."""
    years, rows, own = x
    n_read = len(years) - left
    cases = {"vertical Courant": ("vertical", 1.01), "skin too cold": ("skin", (180.6, 330.0)), "skin too warm": ("skin", (190.0, 340.2)),
             "air too cold": ("air", (158.0, 310.0)), "air too warm": ("air", (165.0, 323.5)), "not finite": ("not finite", ["shf"])}
    made = {}
    tries = [(f"horizontal Courant 0.801, read, year {i}", i, "horizontal", 0.801) for i in range(left, len(years))] + [(f"a step above 0.8, read, year {i}", i, "above 0.8", 1) for i in range(left, len(years))]
    for n, i, k, v in tries + [("horizontal Courant 1.001, left out", 0, "horizontal", 1.001), ("a step above 1, left out", 0, "above 1", 1)] * left:
        y = copy.deepcopy(years)
        y[i][k] = v
        made[n] = (y, rows, own)
    for n, (k, v) in cases.items():
        for i in range(len(years)):  # also in the left-out year
            y = copy.deepcopy(years)
            y[i][k] = v
            made[f"{n}, year {i}"] = (y, rows, own)
    lift = lambda k, by: [*years[:left], *({**y, k: (np.array(y[k]) + d).tolist()} for y, d in zip(years[left:], by, strict=True))]  # noqa: E731
    now = float(np.mean([y["r 200"] for y in years[left:]]))
    own_slope = float(el.slope([y["r 200"] for y in years[left:]])[0])
    made["200 hPa steady at 1.15"] = (lift("r 200", [np.log(1.15) - now] * n_read), rows, own)
    made["200 hPa steady at 1.5"] = (lift("r 200", [np.log(1.5) - now] * n_read), rows, own)
    made["200 hPa growth of 12 % a year, mean unchanged"] = (lift("r 200", ((0.12 - own_slope) * (np.arange(n_read) - (n_read - 1) / 2)).tolist()), rows, own)
    to = lambda k, goal: [goal - float(np.mean([y[k] for y in years[left:]]))] * n_read  # noqa: E731  lift that brings the mean there, whatever the run has
    made["hook"] = (lift("up 200", to("up 200", 0.3)), rows, own)
    made["850 hPa above the power law"] = (lift("r 850", to("r 850", 0.5)), rows, own)
    for k in rows:
        made[f"row: {k}"] = (years, rows | {k: (False, "made up")}, own)
    made["own share"] = (years, rows, 0.011)
    bad = 0
    for n, z in made.items():
        hit = [q for q, b, _ in judge(*z, left) if b]
        bad += len(hit) != 1
        if len(hit) != 1 or not n.startswith("row: "):
            print(f"  {n}: {'; '.join(hit) or 'SILENT'}")
    edge = (lift("r 200", [np.log(1.139) - now] * n_read), rows, own)
    bad += any(b for _, b, _ in judge(*edge, left))
    y = copy.deepcopy(years)
    if left:
        y[0] |= {"horizontal": 0.999, "above 0.8": 500}
    y[1]["horizontal"] = 0.8
    bad += any(b for _, b, _ in judge(y, rows, own, left))  # kept: just below 1 in the left-out year, just 0.8 in a read one
    print(f"{len(made)} made-up breaches of T42, {len(rows)} of them named rows; not caught alone, or 1.139, 0.999 in the left-out year, 0.8 in a read year not kept: {bad}")
    return bad


def broken21(a, c):
    frozen = json.loads((ls.ROOT / "docs/plans/earth-smoothing-t21-limits.json").read_text())
    lim, bad = frozen["rows"], 0
    same = copy.deepcopy(c)

    def one(n, x, harm):
        nonlocal bad
        word = judge21(x, c, frozen)[0]
        bad += word.startswith("CLEAR HARM") != harm
        print(f"  {n}: {word}")

    one("2.4 h against itself", same, False)
    import earth_smoothing_t21 as e2
    keys = [k for k, *_ in e2.ERRORS if k != "T summer"]
    shift = lambda d: {**copy.deepcopy(c), "scores": c["scores"] | {k: c["scores"][k] + v for k, v in d.items()}}  # noqa: E731
    one("the old harm: land evaporation +2.7", shift({"LE excess": 2.7}), True)
    one("the old harm: rain of all land +0.045", shift({"rain land": 0.045}), True)
    one("both just inside, 1.7 and 0.042", shift({"LE excess": 1.7, "rain land": 0.042}), False)
    for k in keys:
        one(f"{k} worse by 2.05 allowances", shift({k: 2.05 * lim[k]["allowance"]}), True)
    one("three rows worse by 1.5", shift({k: 1.5 * lim[k]["allowance"] for k in keys[:3]}), False)
    one("four rows worse by 1.5", shift({k: 1.5 * lim[k]["allowance"] for k in keys[:4]}), True)
    one("a gain alone", shift({"rain regions": -0.108}), False)
    one("more steps above 1", {**same, "steps above 1": [n + 1 for n in c["steps above 1"]]}, True)
    for k, ok in c["keep"].items():
        if ok:
            weak = any(k.endswith(u) for u in frozen["P4/P5 rows that change within the 2.4 h run"])
            word = judge21({**same, "keep": c["keep"] | {k: False}}, c, frozen)[0]
            bad += word.startswith("CLEAR HARM") == weak
    print(f"every named row that 2.4 h keeps, lost one at a time ({sum(c['keep'].values())}); wrong words in all of T21: {bad}")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("t42", "trial"):
        s = sub.add_parser(n)
        s.add_argument("years", nargs="+", help="three years, or four: the first is left out (not with --all-read)")
        s.add_argument("--score", required=True)
        s.add_argument("--all-read", action="store_true", help="years 4 to 6: no year is left out")
        if n == "trial":
            s.add_argument("--t21", nargs=2, required=True)
    sub.add_parser("t21").add_argument("dirs", nargs=2)
    a = ap.parse_args()
    if a.cmd == "t42":
        raise SystemExit(t42(a.years, a.score, left=0 if a.all_read else 1)[0])
    if a.cmd == "t21":
        raise SystemExit(t21(a.dirs))
    print("T42, saved years without 3a: the two rows of the driest land are left out here")
    word, x = t42(a.years, a.score, dry=False, left=0 if a.all_read else 1)
    bad = broken42((x[0], x[1] | {f"driest land, {k}": (True, 0) for k in DRY}, x[2]), 0 if a.all_read else 1)
    print("\nT21, the pair of 29 December, without the repairs")
    arms = [arm21([pathlib.Path(d).resolve() / f"y{y:02d}" for y in range(8, 13)], "proxy") for d in a.t21]
    tell21(*arms)
    bad += broken21(*arms)
    raise SystemExit(1 if bad or word else 0)


if __name__ == "__main__":
    main()
