#!/usr/bin/env python3
"""Reading of stage C of docs/plans/energy-smoothing-repair.md: Earth years 8 and 9 with [diffusion] conserve_energy against the control.

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/energy_smoothing_earth.py sheet YEAR BEFORE   # the ladder's sheet of one year; BEFORE: the run it continues
    $P tools/energy_smoothing_earth.py read SET            # C1 to C6, B11 and the rows beside; SET: the folder that holds y7, y8, y9
    $P tools/energy_smoothing_earth.py trial WHAT          # the same rows on known runs: WHAT = same | 12h | year
    $P tools/energy_smoothing_earth.py selftest

Rows, allowances and formulas are those of tools/plant_resistance_rule.py, tools/earth_smoothing.py and tools/ladder_sheet.py, imported and not
changed. Two things are set from outside: the run a year continues (ladder_sheet knows only the ladder's own), and the check of the case
(earth_smoothing asks for 12 h). The control is step 1, from docs/plans/plant-resistance-limits.json.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAPS = ROOT.parent / "tcm-wt-maps"
if sys.argv[1:2] == ["sheet"]:  # station data and sheets lie there
    sys.path.insert(0, str(MAPS / "tools"))
import ladder_sheet as ls  # noqa: E402  first: it limits the threads
import numpy as np  # noqa: E402

LIMIT = {"C1": 0.10, "C4": 1e-3, "C5": 0.8, "B11": 1.0, "undecided": 1.5}
COMMIT = "1f372f342b52"
STOPPED = ("129", "130", "137", "143")  # hang-up, interrupt, kill, terminate: no word on the model
_running, before = ls.running, {"diag": None}
# the table of the run before is given by us, whichever one the caller took; `running` itself still checks that it fits
ls.running = lambda diag, day, given=None: _running(diag, day, given if before["diag"] is None else before["diag"])


def health(p):
    return json.loads((p / "run_health.json").read_text())


def code(p):
    f = p.parent / f"{p.name}.done"
    return f.read_text().split() if f.exists() else None


def sheet(year, prior):
    before["diag"] = ls.sc.load(pathlib.Path(prior).resolve())[3]
    ls.measure(year)


def flat(d, at=""):
    return {k: v for n, y in d.items() for k, v in (flat(y, f"{at}{n}.") if isinstance(y, dict) else {at + n: y}).items()}


def planned(runs, controls):
    """What keeps the years from being read."""
    why = []
    for p, day, c in zip(runs, (2556.75, 2922.0, 3287.25), controls):
        if code(p) != ["0"]:
            why.append(f"{p.name}: " + ("not ended" if code(p) is None else f"stopped from outside, code {code(p)}: make it again" if code(p) and code(p)[0] in STOPPED else f"return code {code(p)}: C5 MISSED, the run did not finish"))
            continue
        m = json.loads((p / "meta.json").read_text())
        if m["git_hash"] != COMMIT or health(p)["model_day"] != day:
            why.append(f"{p.name}: program {m['git_hash']}, last day {health(p)['model_day']}")
        old, new = flat(json.loads((c / "meta.json").read_text())["config"]), flat(m["config"])
        d = {k for k in old.keys() | new.keys() if old.get(k) != new.get(k)} - {"description", "length"}
        if d != {"diffusion.conserve_energy"} or new["diffusion.conserve_energy"] is not True:
            why.append(f"{p.name}: differs from step 1 in {sorted(d)}")
    return why


def plant_rows(x, b, lim, pr):
    """[(words, test, control, change, allowance, word, digits)]: the 13 rows. Humidity has no better side: beyond its width either way is worse."""
    out = []
    for k, w, u, n in pr.HARM:
        out.append((f"{w}{', ' + u if u else ''}", x[k], b[k], x[k] - b[k], lim["allowance"][k], n))
    out = [(*r[:5], "worse" if r[3] > r[4] else "better" if r[3] < -r[4] else "no change seen", r[5]) for r in out]
    d = x["humidity"] - b["humidity"]
    out.append(("humidity on rainless days, driest class", x["humidity"], b["humidity"], d, pr.HUMIDITY, "worse" if abs(d) > pr.HUMIDITY else "no change seen", 3))
    e = [z["LE land"] - lim["reference LE land"] for z in (x, b)]
    d, a = abs(e[0]) - abs(e[1]), 2 * lim["chance error"]
    out.append(("evaporation of land less the reference, W m-2", *e, d, a, "worse" if d > a else "better" if d < -a else "no change seen", 1))
    return out


def word_c2(rows):
    bad = [r for r in rows if r[5] == "worse"]
    if not bad:
        return "holds"
    if len(bad) == 1 and abs(bad[0][3]) <= LIMIT["undecided"] * bad[0][4]:
        return "UNDECIDED"
    return "MISSED"


def final(c):
    if "MISSED" in c.values():
        return "NOT PASSED: " + ", ".join(k for k, v in c.items() if v == "MISSED")
    if "UNDECIDED" in c.values():
        return "UNDECIDED: years 10 and 11 of test and control decide the one row, once"
    return "all rows hold except A0 as first written; A0b holds"


def compare(years, first, control=None, name="test"):
    """years: the runs judged; first: the ones only watched (year 7). control None: step 1 from the frozen file."""
    import earth_smoothing as es
    import plant_resistance_rule as pr
    lim, own = json.loads(pr.LIMITS.read_text()), json.loads(es.LIMITS.read_text())
    x = pr.measure(*years)
    old = control or pr.CONTROL
    b = lim["control"] if control is None else pr.measure(*control)
    if x["years"] != b["years"]:
        if name == "test":
            raise SystemExit(f"NOT READ: years {x['years']} against {b['years']}")
        print(f"!! years {x['years']} against {b['years']}")
    c, hold = {}, lambda ok: "holds" if ok else "MISSED"
    hs, h0 = [health(p) for p in years], [health(p) for p in old]
    e = [h["closure"]["energy_atm_W_m2"] for h in hs]
    c["C1"] = hold(all(abs(v) <= LIMIT["C1"] for v in e))
    print("C1 made energy, W m-2: " + ", ".join(f"{v:+.3f}" for v in e) + " (control " + ", ".join(f"{h['closure']['energy_atm_W_m2']:+.3f}" for h in h0) + f"; year 7 {', '.join('%+.3f' % health(p)['closure']['energy_atm_W_m2'] for p in first) or '-'}): {c['C1']}")
    rows = plant_rows(x, b, lim, pr)
    c["C2"] = word_c2(rows)
    print(f"\nC2: {c['C2']}\n| row | {name} | control | change | allowance | share | word |\n|---|---|---|---|---|---|---|")
    for w, t, o, d, a, s, n in rows:
        print(f"| {w} | {t:.{n}f} | {o:.{n}f} | {d:+.{n}f} | {a:.{n}f} | {abs(d) / a:.2f} | {s} |")
    miss = [f"{k} ({x['A text'][k]})" for k, ok in x["A"].items() if ok is not True]
    was, now = pr.passed(b["gate rows"]), pr.passed(x["gate rows"])
    c["C3"] = hold(not miss and not was - now)
    print(f"\nC3 section A missed: {'; '.join(miss) or 'none'}; rows of P4 and P5 ({len(was)} held) lost: {', '.join(sorted(was - now)) or 'none'}, gained: {', '.join(sorted(now - was)) or 'none'}: {c['C3']}")
    q = [max(abs(h["closure"]["water_atm_mm_day"]), abs(h["closure"]["water_system_mm_day"])) for h in hs]
    c["C4"] = hold(max(q) <= LIMIT["C4"])
    print("C4 water closure, mm/day: " + ", ".join(f"{v:.1e}" for v in q) + f": {c['C4']}")
    every = [*first, *years]
    co = [health(p)["courant_max"]["value"] for p in every]
    c["C5"] = hold(all(code(p) == ["0"] for p in every) and max(co) <= LIMIT["C5"] and not any(health(p)["steps_above_limit"] for p in every))
    print(f"C5 return codes {[code(p) for p in every]}, largest Courant " + ", ".join(f"{v:.3f}" for v in co) + f" (control {max(h['courant_max']['value'] for h in h0):.3f}), steps above 1: {sum(health(p)['steps_above_limit'] for p in every)}: {c['C5']}")
    same = True
    print("C6 last waves of the wind, rule (A) on monthly means:")
    for level in (200, 850):
        r = [es.tail(es.monthly_spectra(p, level)) for p in (years, old)]
        say = [es.word(*z) for z in r]
        same &= say[0] == say[1]
        print(f"  {level} hPa: " + "; ".join(f"{n}: last three / power law {np.exp(z[0].mean()):.3g}, / the three before {np.exp(z[1].mean()):.2f}, '{s}'" for n, z, s in zip((name, "control"), r, say)))
    c["C6"] = hold(same)
    print(f"  {c['C6']}")

    import energy_smoothing_forms as ef
    f = ef.forms(years[-1])
    q = 100 * f["flux"][1] / f["today"][1]
    c["B11"] = hold(q <= LIMIT["B11"])
    print(f"B11 left over by the flux form in the end state, share of today's form: {q:.3f} %: {c['B11']}")

    def values(runs, prior):
        if prior is None:
            return es.beside(runs)
        out = []
        for p, q in zip(runs, prior):
            before["diag"] = ls.sc.load(q)[3]
            out.append(es.beside([p]))
        before["diag"] = None
        return {k: float(np.mean([v[k] for v in out])) for k in out[0]}

    y = values(years, [*first[-1:], *years[:-1]] if first else None)
    z = own["control"] if control is None else es.beside(control)
    print(f"\nBESIDE, no weight\n| value | {name} | control | change | allowance | reading |\n|---|---|---|---|---|---|")
    for k, w, u, n in es.BESIDE:
        a = own["allowance"][k]["allowance"]
        print(f"| {w}{', ' + u if u else ''} | {y[k]:.{n}f} | {z[k]:.{n}f} | {y[k] - z[k]:+.{n}f} | {a:.{n + 1}f} | {es.say(y[k] - z[k], a)} |")
    return c


def read(folder):
    import plant_resistance_rule as pr
    runs = [pathlib.Path(folder).resolve() / y for y in ("y7", "y8", "y9")]
    if why := planned(runs, [pr.CONTROL[0], *pr.CONTROL]):
        raise SystemExit("NOT READ: " + "; ".join(why))
    c = compare(runs[1:], runs[:1])
    print("\nSTAGE C: " + final(c))


def trial(what):
    import plant_resistance_rule as pr
    if what == "same":
        c = compare(pr.CONTROL, [], name="step 1")
    elif what == "12h":
        c = compare([ROOT.parent / "tcm-wt-veg/out/earth-smoothing/years"], [], name="12 h")
    else:
        c = compare(pr.CONTROL[1:], [], pr.CONTROL[:1], "year 9")
    print("\nTRIAL: " + final(c))


def selftest():
    r = lambda d: ("x", 0, 0, d, 1.0, "worse" if d > 1 else "no change seen", 1)  # noqa: E731
    assert word_c2([r(0.5), r(1.0)]) == "holds" and word_c2([r(1.4), r(0)]) == "UNDECIDED"
    assert word_c2([r(1.6), r(0)]) == "MISSED" and word_c2([r(1.1), r(1.1)]) == "MISSED"
    assert final({"C1": "holds", "C2": "UNDECIDED", "C3": "MISSED"}).startswith("NOT PASSED: C3")
    assert final({"C1": "holds", "C2": "UNDECIDED"}).startswith("UNDECIDED") and "A0" in final({"C1": "holds"})
    print("selftest passed")


if __name__ == "__main__":
    a = sys.argv[1:]
    f = {"sheet": sheet, "read": read, "trial": trial, "selftest": selftest}.get(a[0] if a else "")
    f(*a[1:]) if f else print(__doc__)
