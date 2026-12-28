#!/usr/bin/env python3
"""The entry rows of the last longwave attempt, once for each candidate: E1, E3, E4, E5, K1, K2, O1, O2, T of docs/plans/longwave-ozone.md, section 6
(rule frozen as 6fdcb37). Row E2 has its own tool, lw_redraw.py. The unseen columns have no path here.

    PY tools/lw_entry.py ozone                       O1, sunlight by ozone; hangs on no candidate
    PY tools/lw_entry.py all CONSTANTS.json          every other row
    PY tools/lw_entry.py selftest

Limits stand in the rule. "Counted" rows end in met or MISSED; a number that is missing is a miss.
$TAB = tables of tools/lbl_ref.py (row T). $TODAY = folder of the saved air and references of other lines (default: the paths used on 28 December). Readings chosen here, before any candidate was read:
E4 on tilt_lw's saved columns with its weights; E5 on both saved states of Ben 1 that have a reference (the control's, known +0.6 and -0.5 for the 54
terms, and R2's); O1, O2 at 7, 20 and 50 hPa interpolated in ln p, regions as in ozone_sunlight.py; T on the 8 cells of the 54-term run of Ben 1 with
the coldest layers: every layer below 140 K counts, the others below 150 K are printed."""
import contextlib, io, json, os, pathlib, re, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lw_b_form
import lw_fewband as fb
import lw_judge as j
import lw_practice as lp
from lw_fewband import cooling

BASE = pathlib.Path("/home/blue-whale/Projects")
OUT = pathlib.Path(os.environ.get("TODAY", BASE / "tcm-wt-physfix/out"))
TAB = os.environ.get("TAB", "")
T21, COLS = BASE / "ToyClimateModel/out/humid/t21/budget", BASE / "ToyClimateModel/out/q25/hr/t21_control_v2/heating_columns.npz"
LIST = HERE.parent / "docs/plans/longwave-ozone-k1.txt"
HEIGHTS = (7.0, 20.0, 50.0)
REGIONS = (("globe", -90, 90), ("20S-20N", -20, 20), ("65-90N", 65, 90), ("90-65S", -90, -65))
word = lambda ok: "met" if ok else "MISSED"
RESULT = {}


def say(row, ok, text):
    """A counted row; every one must come through here."""
    RESULT[row] = RESULT.get(row, True) and bool(ok)
    print("  %-3s %-90s %s" % (row, text, word(ok)))


def within(x, limit):
    return bool(np.isfinite(x) and abs(x) <= limit)


# ---- E1, E3 ------------------------------------------------------------------------------------------------------------------------
def e1(form, path):
    z, R, m = lp.seen()
    rows = j.run(form, j.Today(), z, R, (lp.FIX / "columns/limit.npz", lp.FIX / "ref"))
    own = [r for r in rows.r if r["own"]]
    print("E1. The judging's rows on the seen columns:", len(own), "counting rows")
    for r in own:
        print("    %-26s %-84s %+8.3f  limit %7.3f  %s" % (r["part"][:26], r["name"][:84], r["value"], r["limit"], r["state"]))
    bad = [r for r in own if r["state"] in ("MISS", "missing")]
    off = [r for r in own if r["state"] == "cannot be judged"]
    print("    not judged:", "; ".join("%s %+.3f, limit %.3f, error of the reference %.2f" % (r["name"], r["value"], r["limit"], r["ref_error"]) for r in off) or "none")
    say("E1", not bad, "rows missed: " + ("; ".join("%s | %s %+.3f of %.3f" % (r["part"][:2], r["name"], r["value"], r["limit"]) for r in bad) or "none"))
    _, s = lp.constants(path)
    try:
        lw_b_form.exact(s)
        say("E1", True, "exact tests on made-up air")
    except AssertionError as x:
        say("E1", False, "exact tests: " + j.message(x))
    x = form.fluxes(z, 1.6e-3) - R["c1600_iso"]
    print("E3, printed. Dry seen columns above 300 K at 1600 ppm, error out | down (largest allowed 8 | 12)")
    for i in np.nonzero(m & (z["pw"] < 0.01) & (z["ts"] > 300))[0]:
        print("    %-5s %3d  %.2f bar, ground %.0f K: %+6.1f | %+6.1f" % (z["set"][i], z["index"][i], z["ph"][i, -1] / 1e5, z["ts"][i], x[i, 0, 0], x[i, 1, -1]))
    z, R = lp.practice()
    i = np.nonzero(z["index"] == 73)[0]
    y = (form.fluxes({k: v[i] for k, v in z.items()}, 1.6e-3) - R["c1600_iso"][i])[0]
    print("    column 73 of the 104, %.2f bar, %.0f K: %+6.1f | %+6.1f" % (z["ph"][i[0], -1] / 1e5, z["ts"][i[0]], y[0, 0], y[1, -1]))


# ---- K -----------------------------------------------------------------------------------------------------------------------------
def k_list(text):
    """The frozen list: name -> (limit as text, today's value)."""
    out = {}
    for s in text.split("PRINTED, NOT COUNTED")[0].splitlines():
        g = re.match(r"  (?:104|40)\s+(\S.*?)\s+(0\.7-1\.4|\d+\.\d{3})\s+([+-]\d+\.\d+)\s*$", s)
        if g:
            assert g[1] not in out
            out[g[1]] = g[2], float(g[3])
    assert len(out) == 71, len(out)
    return out


def k_rows(text):
    """The practice tool's lines on the 104: name -> (limit, today, candidate)."""
    out = {}
    for s in text.splitlines():
        g = re.match(r"  of (?:104|40)\s+(.{92}) +(\S+) +(\S+) +(\S+) +(\S+)  ", s)
        if g and "(trace of vapour)" not in g[1]:
            assert g[1].strip() not in out
            out[g[1].strip()] = g[2], float(g[3]), float(g[5])
    return out


def k_exact(form):
    """The same three numbers without rounding, by the way of lw_practice.rows: name (as printed) -> (limit, today, candidate)."""
    z, R = lp.practice()
    sets = [(z, R), j.load(lp.FIX / "columns/fit.npz", lp.FIX / "ref/fitfull", "fit", only=True)]
    y, e = lp.errors(z, R, np.ones(104, bool), {})
    tod = {n.replace("earth", "fit"): x[0] for n, x in lp.part2_rows(y["pw"], np.ones(len(y["pw"]), bool), e["today"], e["today"], np.arange(len(y["pw"]))).items()}
    name = lambda r: r["part"] + " | " + lp.plain(r["name"])
    out = {}
    for s in sets:  # the 40 only for what the 104 do not have
        new, old = ({name(r): r for r in j.run(f, j.Today(), *s).r if r["own"]} for f in (form, j.Today()))
        for n, r in new.items():
            if r["state"] != "missing" and n[:92].strip() not in out:
                t = tod[lp.plain(r["name"])] if r["part"].startswith("2 ") else r["limit"] - 0.02 if "today" in r["name"] else old[n]["value"]
                out[n[:92].strip()] = r["limit"], t, r["value"]
    return out


def k_join(text, exact):
    """Printed names and limits with the unrounded numbers; both ways must agree."""
    out = {}
    for n, (limit, t, x) in text.items():
        l, t1, x1 = exact[n]
        assert abs(x - x1) < 6e-4 and (np.isnan(t) or abs(t - t1) < 6e-4) and (limit == "0.7-1.4" or abs(float(limit) - l) < 6e-4), (n, text[n], exact[n])
        out[n] = limit, t1, x1, l
    return out


def k_verdict(want, got):
    """[(name, today, candidate, step back, held by the rule)] of the measures where the candidate is worse than today's scheme; missing names miss."""
    out = []
    for n, (limit, today) in want.items():
        if n not in got:
            out.append((n, today, np.nan, np.nan, False))
            continue
        l, t, x, exact = got[n]
        assert l == limit and abs(t - today) < 1.5e-3, (n, l, limit, t, today)  # today's scheme on the same columns as in the list
        ratio = limit == "0.7-1.4"
        size = lambda v: abs(v - 1) if ratio else abs(v)
        if not size(x) <= size(t):
            out.append((n, t, x, size(x) - size(t), bool(0.7 <= x <= 1.4 if ratio else abs(x) <= exact)))
    return out


def k(path):
    keep, lp.exact_tests = lp.exact_tests, lambda c, s: lw_b_form.exact(s)
    f = io.StringIO()
    try:
        with contextlib.redirect_stdout(f):
            lp.rows(lp.FIX / "spread.json", path, co2_frozen=False)
    finally:
        lp.exact_tests = keep
    text = f.getvalue()
    print("K. Practice table of the 104 (and of the seen and warm columns; its own verdict words do not count here)")
    print("\n".join("    " + s for s in text.splitlines()))
    g = k_join(k_rows(text), k_exact(lp.form(path)))
    worse = k_verdict(k_list(LIST.read_text()), g)
    print("  worse than today's scheme in %d of 71 counted measures; largest step back %.3f" % (len(worse), max((x[3] for x in worse), default=0)))
    for n, t, x, d, ok in worse:
        print("    %-94s today %+.3f, candidate %+.3f: %s" % (n, t, x, "within the judging's limit" if ok else "MISSED"))
    say("K1", all(x[4] for x in worse), "no worse than today's scheme, or within the judging's limit; missed: %d" % sum(not x[4] for x in worse))
    a, b = (next(v for n, v in g.items() if n.startswith("4 cooling") and w in n) for w in ("rms over layers", "0-5 hPa mean"))
    print("  K2, no verdict. Known weakness: thin, hot, very wet air above 50 hPa, cause unknown: rms %.3f K/day, mean of 0-5 hPa %+.3f (54 terms 0.662, -0.649; limits 0.5)" % (a[2], b[2]))


# ---- E4, E5, T ---------------------------------------------------------------------------------------------------------------------
def fluxes(form, ph, t, q, ts, g, co2):
    n = len(ts)
    return form.fluxes(dict(ph=ph, t=t, q=q, ts=ts, g=np.full(n, float(g))), co2)


def outside(name, ph, t):
    dp, cold = np.diff(ph, axis=1), t < 116.0
    print("  T   printed, %-34s layers below 116 K: %d of %d, largest share of a column's air %.4f; coldest %.1f K, above 320 K: %d" % (name, cold.sum(), t.size, ((cold * dp).sum(1) / ph[:, -1]).max(), t.min(), (t > 320).sum()))


def e4(form):
    z = np.load(OUT / "tilt_lw/cols.npz")
    s = z["sample"].astype(bool) & (z["kind"] < 2)
    y = {k: z[k][s] for k in ("ph", "t", "q", "ts", "lat", "w")}
    L = np.array([(r["iso"][0, 0], r["iso"][1, -1]) for r in (np.load(OUT / f"tilt_lw/ref/{i}.npz") for i in np.nonzero(s)[0])])
    F = fluxes(form, *(y[k] for k in ("ph", "t", "q", "ts")), z["g"], 380e-6)
    e = np.stack([F[:, 0, 0], F[:, 1, -1]], 1) - L
    pole, eq = np.abs(y["lat"]) >= 80, np.abs(y["lat"]) < 10
    assert pole.sum() == eq.sum() == 64
    P, E = (np.average(e[a], axis=0, weights=y["w"][a]) for a in (pole, eq))
    print("E4. 54 degree planet, saved columns, clear sky, against line by line")
    say("E4", within(P[0] - E[0], 2), "outgoing, poles less equator %+.2f, limit 2" % (P[0] - E[0]))
    for n, x in (("poles", P), ("equator", E)):
        say("E4", within(x[0], 5) and within(x[1], 5), "%s: outgoing %+.2f, down %+.2f, limit 5" % (n, *x))
    outside("54 degree planet, saved columns", z["ph"], z["t"])


def e5(form):
    print("E5. Ben 1's saved air, globe, against line by line")
    for name, ours, parts in (("control", "cold_co2/ours.npz", ("cold_co2/pl0.npy", "cold_co2/pl1.npy")), ("R2", "ben1fb/ours_r2.npz", ("ben1fb/r2_pl0.npy", "ben1fb/r2_pl1.npy"))):
        z, x = np.load(OUT / ours), np.concatenate([np.load(OUT / f) for f in parts])
        c, f = x[:, 0].astype(int), x[:, 4:].reshape(len(x), 7, 27)
        assert len(np.unique(c)) == len(c) == 256 and np.abs(z["all_ts"][c] - x[:, 1]).max() < 1e-6
        ph, t = z["all_ph"][c], z["all_t"][c]
        fb.n2_table(), lw_b_form.n2_cold()  # tables of air first
        keep, fb.MA = fb.MA, 28.0134e-3  # this reference (lbl_dry.py) counts the molecules of a nitrogen air
        try:
            F, w = fluxes(form, ph, t, 0 * t, z["all_ts"][c], 9.12, 4e-4), z["all_w"][c]
        finally:
            fb.MA = keep
        o, d = (np.average(a, weights=w) for a in (F[:, 0, 0] - f[:, 3, 0], F[:, 1, -1] - f[:, 4, -1]))
        say("E5", within(o, 5) and within(d, 5), "%s's air: outgoing %+.2f, down %+.2f, limit 5" % (name, o, d))


def t_cold(form):
    from lbl_columns2 import Columns
    z = np.load(OUT / "ben1fb/ours_run.npz")
    outside("Ben 1, last state of the 54 terms", z["all_ph"], z["all_t"])
    c = np.argsort(z["all_t"].min(1))[:8]
    ph, t, ts = z["all_ph"][c], z["all_t"][c], z["all_ts"][c]
    F, R = fluxes(form, ph, t, 0 * t, ts, 9.12, 4e-4), Columns(TAB, lp.FIX / "hitran")
    ref = np.array([R.run(a, b, 0 * b, float(x), 9.12, {"a": dict(co2=4e-4)})["a_iso"] for a, b, x in zip(ph, t, ts)])
    g = np.full(8, 9.12)
    h, r = (-cooling(x, ph, g) for x in (F, ref))
    print("T. Heating of the coldest layers of Ben 1 [K/day], 8 cells; the reference's tables begin at 130 K")
    p = 0.5 * (ph[:, 1:] + ph[:, :-1]) / 100
    for i, l in zip(*np.nonzero(t < 150)):
        text = "%5.1f hPa, %.1f K: line by line %+.3f, form %+.3f, error %+.3f" % (p[i, l], t[i, l], r[i, l], h[i, l], h[i, l] - r[i, l])
        if t[i, l] < 140:
            say("T", within(h[i, l] - r[i, l], 0.1), text + ", limit 0.1")
        else:
            print("      " + text + " (printed)")


# ---- O -----------------------------------------------------------------------------------------------------------------------------
def at_heights(x, p):
    """Columns' profile x [n, L] at HEIGHTS, linear in ln p."""
    return np.array([[np.interp(np.log(h), np.log(b), a) for h in HEIGHTS] for a, b in zip(x, p)])


def regions(x, lat, w):
    return [(n, np.average(x[(lat >= lo) & (lat <= hi)], axis=0, weights=w[(lat >= lo) & (lat <= hi)])) for n, lo, hi in REGIONS]


def earth():
    import heating_rates as hr, radiation_attrib as ra
    run, z = ra.Run(T21), np.load(COLS)
    cols, lat, w = hr.build_columns(run, 8, 8)
    p = np.array([0.5 * (c["ph"][1:] + c["ph"][:-1]) for c in cols])
    assert np.allclose(p, z["p"]) and np.allclose(lat, z["lat"])
    return cols, lat, w / w.sum(), p / 100, z, *(float(run.meta["planet"][k]) for k in ("gravity", "cp"))


def o1():
    import ozone_sunlight as oz
    cols, lat, w, p, z, g, cp = earth()
    e = at_heights(np.array([oz.heat(oz.CS, oz.real(c, g), c, g, cp) for c in cols]) - (z["R_sw"] - z["R_sw_noO3"]), p)
    print("O1. Sunlight heating by ozone, eight bands, less RRTMG's, at 7, 20, 50 hPa [K/day], 2048 saved T21 columns")
    for n, x in regions(e, lat, w):
        say("O1", all(within(v, 0.15) for v in x), "%-8s %s, limit 0.15" % (n, " ".join("%+.3f" % v for v in x)))


def o2(form):
    import radiation_attrib as ra
    cols, lat, w, p, z, g, _ = earth()
    y = {k: np.array([c[k] for c in cols]) for k in ("ph", "t", "q", "ts")} | {"g": np.full(len(cols), g)}
    o = np.array([ra.ozone_profile(c["lat"], a) for c, a in zip(cols, p)])
    k = dict(ch4=1.65e-6, n2o=0.306e-6)  # what j.rrtmg gives RRTMG
    f = form.fluxes(y, 4e-4, o3=o, **k) - form.fluxes(y, 4e-4, **k)
    r = j.rrtmg(y, 4e-4, o3=o) - j.rrtmg(y, 4e-4)
    hf, hr = (-cooling(x, y["ph"], y["g"]) for x in (f, r))
    print("O2. Longwave by ozone, form less RRTMG; same columns, same ozone")
    print("    check: RRTMG's heating here less the saved one, largest regional difference %.3f K/day" % max(abs(v).max() for _, v in regions(at_heights(hr - (z["R_lw"] - z["R_lw_noO3"]), p), lat, w)))
    for (n, a), (_, b), (_, c), (_, d) in zip(regions(f[:, 0, 0] - r[:, 0, 0], lat, w), regions(r[:, 0, 0], lat, w), regions(at_heights(hf - hr, p), lat, w), regions(at_heights(hr, p), lat, w)):
        say("O2", within(a, 2), "%-8s outgoing %+.2f (RRTMG %+.2f), limit 2" % (n, a, b))
        say("O2", all(within(v, 0.15) for v in c), "%-8s heating at 7, 20, 50 hPa %s (RRTMG %s), limit 0.15" % (n, " ".join("%+.3f" % v for v in c), " ".join("%+.3f" % v for v in d)))


# --------------------------------------------------------------------------------------------------------------------------------------
def total(path):
    print("COUNTED ROWS OF THIS TOOL,", path, ":", ", ".join(f"{k} {word(v)}" for k, v in RESULT.items()))


def every(path):
    assert TAB and pathlib.Path(TAB, "c2_0_0.npy").exists() and lw_b_form.OZONE.exists() and LIST.exists() and T21.exists() and COLS.exists(), "$TAB or a saved input is missing"
    assert all((OUT / x).exists() for x in ("tilt_lw/cols.npz", "cold_co2/pl0.npy", "cold_co2/pl1.npy", "ben1fb/r2_pl0.npy", "ben1fb/r2_pl1.npy", "ben1fb/ours_run.npz"))
    lw_b_form.use()
    form = lp.form(path)
    print("ENTRY ROWS, rule 6fdcb37, candidate", path, "\n")
    for n, f in dict(E1=lambda: e1(form, path), K1=lambda: k(path), E4=lambda: e4(form), E5=lambda: e5(form), O2=lambda: o2(form), T=lambda: t_cold(form)).items():
        try:
            f()
        except Exception as x:  # a fault of the tool must not cost the other rows; no number is no pass
            import traceback
            traceback.print_exc(file=sys.stdout)
            say(n, False, f"BROKE OFF, a fault of the tool: {type(x).__name__}")
        print(flush=True)
    assert set(RESULT) == {"E1", "K1", "E4", "E5", "O2", "T"}
    total(path)


def selftest():
    want = {"a": ("0.700", 0.6), "b": ("0.700", -0.1), "c": ("0.7-1.4", 0.118), "d": ("0.700", 0.5), "e": ("0.000", 0.0), "f": ("0.7-1.4", 0.95)}
    got = {"a": ("0.700", 0.6, 1.04, 0.7), "b": ("0.700", -0.1, 0.5, 0.7), "c": ("0.7-1.4", 0.118, 1.5, 1.4), "d": ("0.700", 0.5, -0.5, 0.7), "e": ("0.000", 0.0, 1.0, 0.0)}
    assert not k_verdict({"a": want["a"]}, {"a": ("0.700", 0.6, 0.7004, 0.7)})[0][4]  # not rounded
    r = {x[0]: x for x in k_verdict(want, got)}
    assert set(r) == {"a", "b", "e", "f"} and not r["a"][4] and r["b"][4] and not r["e"][4] and not r["f"][4] and abs(r["a"][3] - 0.44) < 1e-9
    l = k_list(LIST.read_text())
    assert sum(v[0] == "0.7-1.4" for v in l.values()) == 4
    assert not within(np.nan, 1) and within(-1, 1) and not within(-1.01, 1)
    x = at_heights(np.array([[1.0, 2.0, 3.0]]), np.array([[7.0, 20.0, 50.0]]))
    assert np.allclose(x, [[1, 2, 3]])
    say("x", True, "a"), say("x", False, "b"), say("x", True, "c")
    assert RESULT == {"x": False}
    print("K1 rule, list, limits, heights: as expected")


if __name__ == "__main__":
    what, a = sys.argv[1], sys.argv[2:]
    if what == "ozone":
        o1(), total("no candidate")
    else:
        {"all": every, "selftest": selftest}[what](*a)
