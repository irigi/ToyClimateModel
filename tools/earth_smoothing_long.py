#!/usr/bin/env python3
"""The long T42 Earth test of 12 h smoothing against 2.4 h, step 10 min (docs/plans/earth-smoothing-t21.md, sections 5 and 7).

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/earth_smoothing_long.py case ARM YEAR FILE   the case of one model year (7 = the first): windows moved, less weather in years 7 and 8
    $P tools/earth_smoothing_long.py check YEAR           the stop rule after a year of both runs; code 0 goes on, 3 "NOT HELD"
    $P tools/earth_smoothing_long.py read                 once, after the last year
    $P tools/earth_smoothing_long.py trial [stop | read | bad]   the same rows and rules on the saved years with 15 min, and on spoilt numbers

Rows, allowances and words are those of tools/plant_resistance_rule.py, tools/earth_smoothing.py and tools/ladder_sheet.py, imported, not edited.
Set from outside, because the ladder's sheet takes it for granted: its folder, the run a year continues, and 96 steps a day (now the run's own).
Allowances there are for two years against two; here for n against m: x sqrt(1/n + 1/m).
"""
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAPS = ROOT.parent / "tcm-wt-maps"
if any(a in ("read", "trial") for a in sys.argv[1:2]):  # the station data of the sheet lie there
    sys.path.insert(0, str(MAPS / "tools"))
import ladder_sheet as ls  # noqa: E402  first: it limits the threads
import numpy as np  # noqa: E402

sys.path.insert(0, str(ROOT / "tools"))
import earth_smoothing as es  # noqa: E402

O = pathlib.Path(os.environ.get("TOYCLIM_LONG", ROOT / "out/smooth-t42"))  # the variable: trials of the script with a stand-in for the model
ARMS, FIRST, SPIN = ("2p4h", "12h"), 7, 2
CASE = "cases/bench/smooth_t42/TEST_ONLY_earth_t42_{}.toml"
STAGE_C = ROOT.parent / "tcm-wt-physfix/out/energy_smoothing/earth"
COMMIT, SE = "1f372f342b52", 2.8
LIMIT = {"horizontal": 0.8, "vertical": 1.0, "temperature": 5.0, "made": 0.10, "share": 0.01, "undecided": 1.5}
NOTE = ("step 10 min, with the repaired roughness of the sea and the energy repair (not today's defaults), without the drying of falling rain (3a), "
        "which will be on in the tuning; the tuning's start run is where 12 h and 3a first meet")
AIR = ("air, smallest", "air, largest")
_running, _before = ls.running, [None]
ls.running = lambda diag, day, given=None: _running(diag, day, given if _before[0] is None else _before[0])


def snaps(path, t0, t1):
    """ladder_sheet.snaps with the run's own number of steps a day."""
    n = 86400 / json.loads((path / "meta.json").read_text())["config"]["dt"]
    s = sorted(int(f.stem.split("_")[1]) for f in (path / "fields").glob("ts_[0-9]*.npy"))
    return [x for x in s if t0 < x / n <= t1]


ls.snaps = snaps


def health(p):
    return json.loads((p / "run_health.json").read_text())


# ---- the case of a year -----------------------------------------------------------------------------------------------
def case(arm, year, out):
    t = (ROOT / CASE.format(arm)).read_text()
    day = f"{(int(year) - 1) * ls.YEAR:g}day"
    t, n = re.subn('start = "2191.5day"', f'start = "{day}"', t)
    if n != 2:
        raise SystemExit("the case has not two windows")
    if int(year) < FIRST + SPIN:
        t, n = re.subn(r'(?m)^weather = \{ every = "1h", (start = "[^"]*"), fields = \[[^]]*\] \}$', r'weather = { every = "6h", \1, fields = ["u200", "v200", "u850", "v850"] }', t)
        if n != 1:
            raise SystemExit("the weather of the case is not as planned")
    pathlib.Path(out).write_text(f"# made by tools/earth_smoothing_long.py from {CASE.format(arm)}: model year {year}\n{t}")


# ---- the stop rule ----------------------------------------------------------------------------------------------------
def not_finite(p):
    d = np.genfromtxt(p / "diagnostics.csv", delimiter=",", names=True)
    bad = [k for k in d.dtype.names if not np.isfinite(d[k]).all()]
    # tos is empty over land by design
    files = [*(p / "climatology").glob("m[eo][an]*_*.npy"), *(p / "restart").glob("*.npy"), *(p / "fields").glob("t_[0-9]*.npy")]
    return bad + [f.name for f in files if not f.name.endswith("_tos.npy") and not np.isfinite(np.load(f)).all()]


def numbers(p):
    """What the stop rule needs of one year."""
    h, lo, hi = health(p), 1e9, -1e9
    for f in (p / "fields").glob("t_[0-9]*.npy"):
        x = np.load(f)
        lo, hi = min(lo, float(x.min())), max(hi, float(x.max()))
    r, up = es.tail(es.monthly_spectra([p], 200))
    return {"horizontal": h["courant_max"]["value"], "above 0.8": h["steps_above_warn"], "above 1": h["steps_above_limit"], "vertical": h["vertical_courant_max"]["value"],
            "vertical above 0.8": h["vertical_steps_above_warn"], "not finite": not_finite(p), "r": r.tolist(), "up": up.tolist(),
            "skin, smallest": h["tested_range"]["cell_ts_min"]["value"], "skin, largest": h["tested_range"]["cell_ts_max"]["value"], AIR[0]: lo, AIR[1]: hi}


def slope(r):
    """Growth of ln(last three waves / power law) a year and its standard error: monthly values less the mean of their calendar month, straight line in the year."""
    r = np.array(r)
    n = len(r)
    d, x = r - r.mean(0), np.arange(n) - (n - 1) / 2
    s = (d * x[:, None]).sum() / (12 * (x ** 2).sum())
    rest = ((d - s * x[:, None]) ** 2).sum() / (12 * n - 12 - 1)
    return s, (rest / (12 * (x ** 2).sum())) ** 0.5


def stop(test, control, judged):
    """test, control: `numbers` of all years so far; judged: how many of the last ones are judged. Returns what is not held, and what is only listed."""
    x, bad, seen = test[-1], [], []
    if x["above 1"] or x["horizontal"] > LIMIT["horizontal"] or x["above 0.8"]:
        bad.append(f"horizontal Courant number {x['horizontal']:.3f}, steps above 0.8: {x['above 0.8']}, above 1: {x['above 1']}")
    if x["vertical"] > LIMIT["vertical"]:
        bad.append(f"vertical Courant number {x['vertical']:.3f}")
    if x["vertical above 0.8"]:
        seen.append(f"vertical steps above 0.8: {x['vertical above 0.8']}")
    if x["not finite"]:
        bad.append(f"not finite: {', '.join(x['not finite'][:5])}")
    if len(x["r"]) != 12:
        raise SystemExit(f"NO WORD: {len(x['r'])} months of wind in place of 12")
    up = np.array(x["up"])
    if up.mean() > SE * up.std(ddof=1) / len(up) ** 0.5:
        bad.append(f"hook at 200 hPa: last three waves / the three before {np.exp(up.mean()):.2f}")
    if judged >= 2:
        s, e = slope([y["r"] for y in test[-judged:]])
        seen.append(f"last waves / power law grow by {100 * s:+.1f} +- {100 * e:.1f} % a year")
        if s > SE * e:
            bad.append(f"growth at 200 hPa: {100 * s:+.1f} +- {100 * e:.1f} % a year")
    for k in ("skin, smallest", AIR[0], "skin, largest", AIR[1]):
        side = -1 if "smallest" in k else 1
        far = max(side * y[k] for y in control)
        if side * x[k] > far + LIMIT["temperature"]:
            bad.append(f"{k} {x[k]:.1f} K, control {side * far:.1f} K")
    return bad, seen


def code(p):
    f = p.parent / f"{p.name}.done"
    c = f.read_text().strip() if f.exists() else ""
    return c if c.isdigit() else None  # an empty or broken file is no end of a year


def check(year):
    year = int(year)
    for a in ARMS:
        if code(O / a / f"y{year}") is None:
            raise SystemExit(f"NO WORD: {a}, year {year} has not ended")
    if code(O / "2p4h" / f"y{year}") != "0":
        raise SystemExit(f"NO WORD: the control stopped itself in year {year}, code {code(O / '2p4h' / f'y{year}')}")
    if code(O / "12h" / f"y{year}") != "0":
        bad, seen = [f"the model stopped itself, code {code(O / '12h' / f'y{year}')}"], []
    else:
        x = {}
        for a in ARMS:
            x[a] = []
            for y in range(FIRST, year + 1):
                f = O / a / f"y{y}.numbers.json"
                if not f.exists():
                    g = f.with_suffix(".tmp")
                    g.write_text(json.dumps(numbers(O / a / f"y{y}")))
                    g.replace(f)
                x[a].append(json.loads(f.read_text()))
        bad, seen = stop(x["12h"], x["2p4h"], year - FIRST - SPIN + 1)
        for a in ARMS:
            v = x[a][-1]
            print(f"  {a}: Courant {v['horizontal']:.3f}, vertical {v['vertical']:.3f}; last three waves / power law {np.exp(np.mean(v['r'])):.3g}, / the three before {np.exp(np.mean(v['up'])):.2f}; "
                  f"skin {v['skin, smallest']:.1f}-{v['skin, largest']:.1f}, air {v[AIR[0]]:.1f}-{v[AIR[1]]:.1f} K")
    print(f"year {year}: " + (f"NOT HELD: {'; '.join(bad)}" if bad else "the stop rule is silent") + (f" ({'; '.join(seen)})" if seen else ""))
    if bad:
        (O / "NOT_HELD").write_text(f"year {year}: {'; '.join(bad)}\n")
        raise SystemExit(3)
    (O / f"silent_y{year}").touch()


# ---- the reading ------------------------------------------------------------------------------------------------------
def sheet(p, prior):
    """The ladder's sheet of one year into our own folder. Storms and the 10 m air are not among the rows read and their streams not saved."""
    ls.OUT = O / "sheet"
    f = ls.OUT / f"{p.parent.name}_{p.name}.json"
    if f.exists():
        return
    ls.storms, ls.air_load = (lambda r: {}), (lambda r: None)
    _before[0] = ls.sc.load(prior)[3]
    ls.measure(p)
    _before[0] = None


def rows13(x, b, lim, pr, scale):
    """The 13 rows of stage C: (words, test, control, change, allowance, word, digits). Humidity has no better side: beyond its width either way is worse."""
    out = [(f"{w}{', ' + u if u else ''}", x[k], b[k], x[k] - b[k], lim["allowance"][k] * scale, n) for k, w, u, n in pr.HARM]
    out = [(*r[:5], "worse" if r[3] > r[4] else "better" if r[3] < -r[4] else "no change seen", r[5]) for r in out]
    d, a = x["humidity"] - b["humidity"], pr.HUMIDITY * scale
    out.append(("humidity on rainless days, driest class", x["humidity"], b["humidity"], d, a, "worse" if abs(d) > a else "no change seen", 3))
    e = [z["LE land"] - lim["reference LE land"] for z in (x, b)]
    d, a = abs(e[0]) - abs(e[1]), 2 * lim["chance error"] * scale
    return out + [("evaporation of land less the reference, W m-2", *e, d, a, "worse" if d > a else "better" if d < -a else "no change seen", 1)]


def false_word(rows):
    bad = [r for r in rows if r[5] == "worse"]
    if not bad:
        return "holds"
    return "UNDECIDED" if len(bad) == 1 and abs(bad[0][3]) <= LIMIT["undecided"] * bad[0][4] else "MISSED"


def final(c, piles):
    missed, open_ = ([k for k, v in c.items() if v == w] for w in ("MISSED", "UNDECIDED"))
    word = f"NOT PASSED: {', '.join(missed)}" if missed else "UNDECIDED: two more years of both runs decide the one row, once" if open_ else "held"
    return word + (f", with energy piling up at {' and '.join(piles)}" if piles else "")


def pair(test, control, names, prior):
    """All rows of section 5, test against control; prior(p): the run that p continues."""
    import energy_smoothing_forms as ef
    import plant_resistance_rule as pr
    lim, own = (json.loads((ROOT / f"docs/plans/{n}-limits.json").read_text()) for n in ("plant-resistance", "earth-smoothing"))
    for p in (*test, *control):
        sheet(p, prior(p))
    pr.SHEETS = O / "sheet"
    x, b, scale = pr.measure(*test), pr.measure(*control), (1 / len(test) + 1 / len(control)) ** 0.5
    print(f"years {x['years']} against {b['years']}; allowances of two years against two x {scale:.3f}")
    rows, c = rows13(x, b, lim, pr, scale), {}
    c["1 rows"] = false_word(rows)
    print(f"\n1. ROWS: {c['1 rows']}\n| row | {names[0]} | {names[1]} | change | allowance | share | word |\n|---|---|---|---|---|---|---|")
    for w, t, o, d, a, s, n in rows:
        print(f"| {w} | {t:.{n}f} | {o:.{n}f} | {d:+.{n}f} | {a:.{n + 1}f} | {abs(d) / a:.2f} | {s} |")
    sheets = [[json.loads((O / f"sheet/{p.parent.name}_{p.name}.json").read_text()) for p in q] for q in (test, control)]
    miss = [f"{k} ({x['A text'][k]})" for k, ok in x["A"].items() if ok is not True]
    c["1 section A"] = "MISSED" if miss else "holds"
    print(f"\nSection A missed: {'; '.join(miss) or 'none'}")
    was, now = pr.passed(b["gate rows"]), pr.passed(x["gate rows"])
    count = lambda k: "years passed " + " against ".join(f"{sum(s['gate rows'][k] for s in q)} of {len(q)}" for q in sheets)  # noqa: E731
    c["1 P4/P5"] = "MISSED" if was - now else "holds"
    print(f"P4/P5, a row counts as passed if it passes in every year ({len(was)} in the control): lost: {', '.join(f'{k} ({count(k)})' for k in sorted(was - now)) or 'none'}; gained: {', '.join(f'{k} ({count(k)})' for k in sorted(now - was)) or 'none'}")
    print("   not the same in all years: " + ("; ".join(f"{k}: {count(k)}" for k in sheets[0][0]["gate rows"] if len({s["gate rows"][k] for q in sheets for s in q}) > 1) or "none"))
    z, y = ([] for _ in range(2))
    for q, o in ((test, y), (control, z)):
        for p in q:
            _before[0] = ls.sc.load(prior(p))[3]
            o.append(es.beside([p]))
        _before[0] = None
    y, z = ({k: float(np.mean([v[k] for v in o])) for k in o[0]} for o in (y, z))
    print(f"\nVALUES, no weight\n| value | {names[0]} | {names[1]} | change | allowance | word |\n|---|---|---|---|---|---|")
    for k, w, u, n in es.BESIDE:
        a = own["allowance"][k]["allowance"] * scale
        print(f"| {w}{', ' + u if u else ''} | {y[k]:.{n}f} | {z[k]:.{n}f} | {y[k] - z[k]:+.{n}f} | {a:.{n + 1}f} | {es.say(y[k] - z[k], a).replace(' beyond the allowance', '')} |")
    print("\n3. LAST WAVES, rule (A) on monthly means")
    piles, wave = [], {}
    for level in (200, 850):
        E = [es.monthly_spectra(q, level) for q in (test, control)]
        t = [es.tail(e) for e in E]
        word = [es.word(*v) for v in t]
        print(f"  {level} hPa: " + "; ".join(f"{n}: / power law {np.exp(v[0].mean()):.3g}, / the three before {np.exp(v[1].mean()):.2f}, \"{w}\"" for n, v, w in zip(names, t, word)))
        wave[level] = [np.exp(np.log(e[:, 1:]).mean(0)) for e in E]
        print("     by l: " + " ".join(f"{l}:{q:.2f}" for l, q in enumerate(wave[level][0] / wave[level][1], 1) if l % 3 == 0))
        piles += [f"{level} hPa"] if word[0] == "energy piles up" else []
    c["4 made energy"] = "holds"
    print("\n4. MADE ENERGY, W m-2, by year; the smoothing's own share at the last instant")
    for n, q in zip(names, (test, control)):
        e, f = [health(p)["closure"]["energy_atm_W_m2"] for p in q], ef.forms(q[-1])[own_form(q[-1])][0]
        ok = max(map(abs, e)) <= LIMIT["made"] and abs(f) <= LIMIT["share"]
        c["4 made energy"] = c["4 made energy"] if ok else "MISSED"
        print(f"  {n}: {', '.join(f'{v:+.3f}' for v in e)}; own share {f:+.4f}: {'holds' if ok else 'MISSED'}")
    print("\n5. RAIN ON THE DRIEST LAND, mm a year (the gate's single years, from snapshots: 315 to 396): " + "; ".join(f"{n} {np.mean([s['rows']['rain driest'] for s in q]):.0f} ({', '.join(f'{s['rows']['rain driest']:.0f}' for s in q)})" for n, q in zip(names, sheets)))
    return c, piles


def own_form(p):
    return "flux" if json.loads((p / "meta.json").read_text())["config"]["diffusion"].get("conserve_energy") else "today"


def flat(d, at=""):
    return {k: v for n, y in d.items() for k, v in (flat(y, f"{at}{n}.") if isinstance(y, dict) else {at + n: y}).items()}


def planned(years):
    """What keeps the pair from being read."""
    why, cfg = [f"the stop rule was not read for year {y}" for y in years if not (O / f"silent_y{y}").exists()], {}
    for a in ARMS:
        for y in years:
            p = O / a / f"y{y}"
            if code(p) != "0":
                why.append(f"{a} y{y}: code {code(p)}")
                continue
            m = json.loads((p / "meta.json").read_text())
            if m["git_hash"] != COMMIT or health(p)["model_day"] != y * ls.YEAR:
                why.append(f"{a} y{y}: program {m['git_hash']}, last day {health(p)['model_day']}")
            cfg[a, y] = flat(m["config"])
    for y in years:
        if (ARMS[0], y) in cfg and (ARMS[1], y) in cfg:
            p, q = cfg[ARMS[0], y], cfg[ARMS[1], y]
            d = {k for k in p.keys() | q.keys() if p.get(k) != q.get(k)} - {"description"}
            if d != {"diffusion.tau"} or q["diffusion.tau"] != es.TAU or not (p["dt"] == q["dt"] == 600.0):
                why.append(f"y{y}: the runs differ in {sorted(d)}")
    return why


def read():
    if (O / "NOT_HELD").exists():
        raise SystemExit(f"12 h at T42, {NOTE}: NOT HELD, " + (O / "NOT_HELD").read_text())
    last = int((O / "LAST").read_text())  # written by the script at its first start
    if why := planned(range(FIRST, last + 1)):
        raise SystemExit("NOT READ: " + "; ".join(why))
    if (O / "READ").exists():
        print("!! this pair has been read before")
    (O / "READ").touch()
    years = range(FIRST + SPIN, last + 1)
    prior = lambda p: p.with_name(f"y{int(p.name[1:]) - 1}") if int(p.name[1:]) > FIRST or p.is_relative_to(STAGE_C) else ls.GATE  # noqa: E731
    t, k = ([O / a / f"y{y}" for y in years] for a in ("12h", "2p4h"))
    c, piles = pair(t, k, ("12 h", "2.4 h"), prior)
    print("\n6. SPEED, minutes of computing a year: " + "; ".join(f"{a}: " + ", ".join(f"{int((O / a / f'y{y}.seconds').read_text()) / 60:.0f}" for y in range(FIRST, last + 1)) for a in ARMS))
    print("\n" + "; ".join(f"{k}: {v}" for k, v in c.items()))
    print(f"\n12 h AT T42, {NOTE}: {final(c, piles)}")
    print("\n\nBESIDE IT: THE STEP'S OWN EFFECT, 2.4 h with 10 min against 2.4 h with 15 min (stage C, years 8 to 11). Information only.\n"
          "Years 10 and 11 were added after the decision and before any comparison (question 405).")
    pair(k, [STAGE_C / f"energy_on/y{y}" for y in (8, 9, 10, 11)], ("10 min", "15 min"), prior)


# ---- trials -----------------------------------------------------------------------------------------------------------
def saved():
    sea = MAPS / "out/ladder/sea"
    on = [STAGE_C / f"energy_on/y{y}" for y in (8, 9, 10, 11)]
    off = [sea / "years", sea / "year9", *(STAGE_C / f"energy_off/y{y}" for y in (10, 11))]
    before = dict(zip([*on, *off], [STAGE_C / "energy_on/y7", *on[:3], ls.GATE, sea / "years", sea / "year9", off[2]]))
    return on, off, before.get


def trial(what="stop"):
    on, off, prior = saved()
    if what == "read":
        c, piles = pair(on, off, ("key on", "key off"), prior)
        print("\n" + "; ".join(f"{k}: {v}" for k, v in c.items()) + f"\nTRIAL, unchanged smoothing time, 15 min: {final(c, piles)}")
        return
    f = O / "trial_numbers.json"
    if not f.exists():
        f.write_text(json.dumps([[numbers(p) for p in q] for q in (on, off)]))
    a, b = json.loads(f.read_text())
    if what == "stop":
        for n, x, y in (("key on against key off", a, b), ("key off against key on", b, a)):
            for i in range(4):
                for j in range(1, i + 2):
                    bad, seen = stop(x[: i + 1], y[: i + 1], j)
                    print(f"{n}, {i + 1} years, {j} judged: {'; '.join(bad) or 'silent'} ({'; '.join(seen)})")
        return
    fired = 0
    for n, change in (("horizontal 0.81", {"horizontal": 0.81}), ("one step above 0.8", {"above 0.8": 1}), ("a step above 1", {"above 1": 1}), ("vertical 1.01", {"vertical": 1.01}), ("not finite", {"not finite": ["shf"]}),
                      ("hook", {"up": (np.array(a[3]["up"]) + 1.0).tolist()}), ("growth, 20 % in the last year", {"r": (np.array(a[3]["r"]) + 0.2).tolist()}),
                      ("skin 6 K colder than the control's coldest", {"skin, smallest": min(y["skin, smallest"] for y in b) - 6}), ("skin 6 K warmer", {"skin, largest": max(y["skin, largest"] for y in b) + 6}),
                      ("air 6 K colder", {AIR[0]: min(y[AIR[0]] for y in b) - 6}), ("air 6 K warmer", {AIR[1]: max(y[AIR[1]] for y in b) + 6})):
        bad, _ = stop([*a[:3], a[3] | change], b, 4)
        fired += len(bad) == 1
        print(f"{n}: {'; '.join(bad) or 'SILENT'}")
    bad, _ = stop([*a[:3], a[3] | {"vertical": 0.95, "vertical above 0.8": 7, "horizontal": 0.799}], b, 4)
    print(f"vertical 0.95, horizontal 0.799: {'; '.join(bad) or 'silent, as it must be'}\n{fired} of 11 fire, each for its own reason")
    r = lambda d, w: ("x", 0, 0, d, 1.0, w, 1)  # noqa: E731
    assert fired == 11 and not bad
    assert [false_word(q) for q in ([r(1, "no change seen")], [r(1.4, "worse")], [r(1.6, "worse")], [r(1.1, "worse")] * 2, [r(-9, "better")])] == ["holds", "UNDECIDED", "MISSED", "MISSED", "holds"]
    assert final({"a": "holds"}, ["200 hPa"]) == "held, with energy piling up at 200 hPa" and final({"a": "UNDECIDED", "b": "MISSED"}, []) == "NOT PASSED: b"


if __name__ == "__main__":
    a = sys.argv[1:]
    f = {"case": case, "check": check, "read": read, "trial": trial}.get(a[0] if a else "")
    f(*a[1:]) if f else print(__doc__)
