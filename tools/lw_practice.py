"""Practice rows of the last few-band version (docs/plans/lw-dry-repair.md, 10.23, points 3 and 4). Seen columns only; nothing here is the judging.

    .rrtmg/bin/python tools/lw_practice.py selftest
    .rrtmg/bin/python tools/lw_practice.py spread SPREAD.json                        sampling spread of part 2 from round 5, and today's numbers; before try 1
    .rrtmg/bin/python tools/lw_practice.py rows SPREAD.json CONSTANTS.json           every counting row: today, round 5, the new form
    .rrtmg/bin/python tools/lw_practice.py margin CONSTANTS.json[,CONSTANTS.json..]  how safely the rows near the line would hold; part 4 by layer
    .rrtmg/bin/python tools/lw_practice.py p3 CONSTANTS.json                         P3 criterion 2, against RRTMG and against line by line

Columns: seen `held` + `earth` with the rows of the judging tool, the 104 (`fit`) with the same rows and the rule of 10.18 for columns without any vapour, and
`warm` (out/lwfix/practice). The unseen folder is not opened."""
import json, pathlib, sys, warnings
import numpy as np
warnings.simplefilter("ignore", RuntimeWarning)
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lw_judge as j
from lw_diagnose import p3_columns, practice
from lw_fewband import NAMES, constants, exact_tests
from lw_vapour_class import decide, plain

FIX = HERE.parent / "out/lwfix"
ROUND5 = HERE / "lw_fewband_round5.json"
BINS = ((3, 5), (5, 10), (10, 20), (20, 40), (40, 1e9))
SEED, DRAWS = 20261329, 2000
label = lambda lo, hi: "%d-%s" % (lo, hi if hi < 1e9 else "")
rms, mean = j.rms, j.mean


def form(path):
    c, s = constants(path)
    return j.New(dict(zip(NAMES, c)), s)


def seen():
    h, e = (j.load(FIX / f"columns/{s}.npz", FIX / f"ref/{s}", s) for s in ("held", "earth"))
    z, R = j.join([h, e])
    ps = z["ph"][:, -1]
    return z, R, (ps >= 0.3e5 * 0.9999) & (ps <= 3e5 * 1.0001)


def errors(z, R, m, forms):
    """Per moist column of part 2: name -> (OLR, down, OLR for +1 K), today's scheme first; as part2 of the judging tool takes them."""
    k = np.nonzero(m & (z["pw"] >= 3))[0]
    y = {a: v[k] for a, v in z.items()}
    w = j.warmer(y, y["q1"])
    r = {n: R[n][k] for n in ("c400_iso", "c400_411_iso", "warm_43_iso", "warm_411_iso")}
    ends = lambda e: np.stack([e[:, 0, 0], e[:, 1, -1]], 1)
    t = j.Today()
    et = ends(t.fluxes(y, 4e-4) - r["c400_411_iso"] - j.trace_effect(y, 4e-4))
    wt = ends(t.fluxes(w, 4e-4) - r["warm_411_iso"] - j.trace_effect(w, 4e-4)) - et
    out = {"today": np.concatenate([et, wt[:, :1]], 1)}
    for n, f in forms.items():
        en = ends(f.fluxes(y, 4e-4) - r["c400_iso"])
        out[n] = np.concatenate([en, (ends(f.fluxes(w, 4e-4) - r["warm_43_iso"]) - en)[:, :1]], 1)
    return y, out


def part2_rows(pw, earth, new, today, k):
    """Rows of part 2 on the drawn columns k: name -> (value, limit)."""
    out = {}
    for s, a in (("earth", k[earth[k]]), ("held", k[~earth[k]])):
        if not len(a):
            continue
        for q, i, add in (("OLR rms", 0, 0.2), ("down rms", 1, 0.2), ("OLR change for +1 K rms", 2, 0.02)):
            out[f"{s} {q}"] = rms(new[a, i]), rms(today[a, i]) + add
        for lo, hi in BINS if s == "earth" else ():
            b = a[(pw[a] >= lo) & (pw[a] < hi)]
            for q, i in (("OLR", 0), ("down", 1)):
                out[f"{s} {q} mean, vapour {label(lo, hi)}"] = mean(new[b, i]), abs(mean(today[b, i])) + 1
    return out


def draw(rng, pw, earth):
    """One sample with repetition: inside each vapour bin for `earth`, over all for `held`."""
    groups = [np.nonzero(earth & (pw >= lo) & (pw < hi))[0] for lo, hi in BINS] + [np.nonzero(~earth)[0]]
    return np.concatenate([rng.choice(g, len(g)) for g in groups if len(g)])


def spreads(pw, earth, new, today, draws=DRAWS):
    """name -> 95th percentile over the draws of |row| - limit, less its value on the set."""
    rng, over = np.random.default_rng(SEED), lambda r: {n: abs(v) - l for n, (v, l) in r.items()}
    base, all_ = over(part2_rows(pw, earth, new, today, np.arange(len(pw)))), {}
    for _ in range(draws):
        for n, x in over(part2_rows(pw, earth, new, today, draw(rng, pw, earth))).items():
            all_.setdefault(n, []).append(x)
    return {n: float(np.percentile(x, 95) - base[n]) for n, x in all_.items()}


def spread(out):
    z, R, m = seen()
    y, E = errors(z, R, m, {"round 5": form(ROUND5)})
    earth = y["set"] == "earth"
    rows, S = part2_rows(y["pw"], earth, E["round 5"], E["today"], np.arange(len(earth))), spreads(y["pw"], earth, E["round 5"], E["today"])
    want = j.Rows()  # the same numbers as the judging tool gives
    j.part2(want, z, R, form(ROUND5), j.Today(), m)
    got = {plain(r["name"]): (r["value"], r["limit"]) for r in want.r if r["part"].startswith("2 ")}
    assert set(got) == set(rows) and all(np.allclose(got[n], rows[n], atol=1e-9) for n in rows), "not the rows of the judging tool"
    today = part2_rows(y["pw"], earth, E["today"], E["today"], np.arange(len(earth)))
    print("PART 2 on the seen columns: today's scheme, limit, spread of 2000 draws (from round 5), limit less spread, round 5")
    for n, (v, l) in rows.items():
        print("  %-42s today %+7.3f  limit %6.3f  spread %6.3f  asked on practice %6.3f%s | round 5 %+7.3f" % (n, today[n][0], l, S[n], l - S[n], "  NOT REACHABLE" if l - S[n] <= 0 else "", v))
    c = (R["c400_411_iso"] - R["c400_iso"])[m & (z["pw"] >= 3)]
    print("beside it, no allowance: MT_CKD 4.1.1 - 4.3, `earth`, OLR | down by bin:", "  ".join("%s %+.2f | %+.2f" % (label(*b), *(mean(c[earth & (y["pw"] >= b[0]) & (y["pw"] < b[1]), i, q]) for i, q in ((0, 0), (1, -1)))) for b in BINS))
    json.dump(dict(spread=S, limit={n: l for n, (_, l) in rows.items()}), open(out, "w"), indent=1)


def state(value, limit, spread=0.0):
    a = abs(value)
    return "MISSED" if not a <= limit else "near the line" if a > limit - spread else "met"


def rows(spread_file, path, co2_frozen=True):
    """co2_frozen=False: a trial form with another CO2 table or other slants of the rays (tools/lw_variants.py); columns without vapour may then change."""
    sp = json.load(open(spread_file))
    new, r5 = form(path), form(ROUND5)
    forms = {"today": j.Today(), "round 5": r5, "new": new}
    bad, near, aside, lines = [], [], [], []
    def line(block, name, limit, vals, st, note=""):
        lines.append("  %-9s %-92s %8s " % (block, name[:92], limit) + " ".join("%+9.3f" % v for v in vals) + f"  {st}{note}")
        if st not in ("met", "MISSED", "near the line"):
            st += "" if not limit[0].isdigit() or "-" in limit or abs(vals[-1]) <= float(limit) else ", OUTSIDE THE LIMIT"
            st += note if "OUTSIDE" not in st else ""
            aside.append(f"{block}: {name} {vals[-1]:+.3f}, limit {limit}: {st}")
            return
        (bad if st == "MISSED" else near if st == "near the line" else []).append(f"{block}: {name} {vals[-1]:+.3f}, limit {limit}{note}")
    # (a) the rows of the judging on seen held + earth
    z, R, m = seen()
    y, E = errors(z, R, m, {"new": new})
    own = spreads(y["pw"], y["set"] == "earth", E["new"], E["today"])
    lim = (FIX / "columns/limit.npz", FIX / "ref")
    tod = part2_rows(y["pw"], y["set"] == "earth", E["today"], E["today"], np.arange(len(y["pw"])))
    A = [j.run(f, j.Today(), z, R, lim).r for f in forms.values()]
    for a, b, c in zip(*A):
        n = plain(c["name"])
        if not c["own"]:
            continue
        two = c["part"].startswith("2 ")
        base = tod[n][0] if two else c["limit"] - 0.02 if "today" in c["name"] else a["value"]  # today's own error against its own reference
        s = max(sp["spread"][n], own[n], 0.0) if two else 0.0
        assert not two or abs(sp["limit"][n] - c["limit"]) < 1e-9
        ratio = "ratio to the reference" in n
        st = {"cannot be judged": "not judged", "missing": "MISSED"}.get(c["state"]) or (("met" if c["state"] == "ok" else "MISSED") if ratio else state(c["value"], c["limit"], s))
        line("seen", c["part"][:26] + " | " + n, "0.7-1.4" if ratio else "%.3f" % c["limit"], [base, b["value"], c["value"]], st, " (limit less spread %.3f)" % (c["limit"] - s) if s else "")
    lines.append("  not counting, part 4 by vapour group on seen columns:")
    lines += ["    %-88s %8.2f " % ((c["part"][22:] + " | " + c["name"])[:88], c["limit"]) + " ".join("%+9.3f" % x["value"] for x in (a, b, c)) + f"  {c['state']}" for a, b, c in zip(*A) if c["part"].startswith("G ") and "against the true" not in c["name"]]
    # (b) the same rows on the 104, with the rule of 10.18 for columns without any vapour
    z, R = practice()
    none = z["q"].max(1) == 0
    F, O = (np.stack([f.fluxes({k: v[none] for k, v in z.items()}, c * 1e-6) for c in (0, 400, 1600, 10000)]) for f in (new, r5))
    assert none.sum() == 57 and (not co2_frozen or abs(F - O).max() < 1e-9), "a column without vapour changed"
    name = lambda r: r["part"] + " | " + plain(r["name"])
    # rows that need amounts computed for 40 of the 104 only (200, 800, 3200 ppm, no N2-N2) are taken on those 40
    z40, R40 = j.load(FIX / "columns/fit.npz", FIX / "ref/fitfull", "fit", only=True)
    assert len(z40["ts"]) == 40
    sets = {"104": (z, R), "40": (z40, R40)}
    B = {n: [j.run(f, j.Today(), *zr).r for f in (r5, new)] for n, zr in sets.items()}
    y, e = errors(z, R, np.ones(104, bool), {})
    tod = {k.replace("earth", "fit"): v[0] for k, v in part2_rows(y["pw"], np.ones(len(y["pw"]), bool), e["today"], e["today"], np.arange(len(y["pw"]))).items()}
    dry_today = {n: {name(r): r for r in j.run(j.Today(), j.Today(), *zr).r} for n, zr in sets.items()}
    J, old, split, take = [], {}, {}, {}
    few = [{name(x): x for x in f if x["own"]} for f in B["40"]]
    assert [name(x) for x in B["104"][0] if x["own"]] == [name(x) for x in B["104"][1] if x["own"]]
    for a, b in zip(*([x for x in f if x["own"]] for f in B["104"])):
        n, was, x = ("104", a, b) if a["state"] != "missing" else ("40", few[0][name(a)], few[1][name(a)])
        assert was["state"] != "missing", "a counting row without a number for round 5: " + name(x)
        take[name(x)] = n
        t = tod[plain(x["name"])] if x["part"].startswith("2 ") else x["limit"] - 0.02 if "today" in x["name"] else dry_today[n][name(x)]["value"]
        old[name(x)] = t, was["value"]
        J.append((n, x["part"], name(x), float(x["value"]), "0.7-1.4" if "ratio to the reference" in x["name"] else "%.3f" % x["limit"], None if x["state"] == "cannot be judged" else x["state"] == "ok", int(x["n"])))
    for n, (zz, RR) in sets.items():
        none = zz["q"].max(1) == 0
        for i, a in enumerate((none, ~none)):
            for x in j.run(new, j.Today(), {k: v[a] for k, v in zz.items()}, {k: v[a] for k, v in RR.items()}).r:
                if x["own"] and x["n"] and take.get(name(x)) == n:
                    split.setdefault((n, name(x)), [None, None])[i] = (float(x["value"]), None if x["state"] == "cannot be judged" else x["state"] == "ok", int(x["n"]))
    first = {x[2]: x[5] for x in J}
    for r in decide(J, split):
        trace = "trace" in r[0]
        st = "met" if r[5] is True else "MISSED" if r[5] is False else "not judged" if trace or first[r[2]] is None else "missed only without vapour, counts neither way"
        line("of " + r[0].split(",")[0], r[2] + (" (trace of vapour)" if trace else ""), r[4], [*((np.nan, np.nan) if trace else old[r[2]]), r[3]], st)
    # (c) warm
    z, R = j.load(FIX / "practice/warm.npz", FIX / "practice/ref/warm", "earth")
    y, E = errors(z, R, np.ones(len(z["ts"]), bool), {"round 5": r5, "new": new})
    for lo, hi in BINS[3:]:
        b = (y["pw"] >= lo) & (y["pw"] < hi)
        assert b.sum() == 20
        for q, i in (("OLR", 0), ("down", 1)):
            n = f"earth {q} mean, vapour {label(lo, hi)}"
            s = max(sp["spread"][n], own[n], 0.0)
            line("warm", n.replace("earth ", ""), "%.3f" % sp["limit"][n], [mean(E[f][b, i]) for f in E], state(mean(E["new"][b, i]), sp["limit"][n], s), " (limit less spread %.3f)" % (sp["limit"][n] - s))
    lines.append("  warm, rms over the 40, not counting: " + ", ".join("%s OLR %.2f down %.2f" % (n, rms(e[:, 0]), rms(e[:, 1])) for n, e in E.items()))
    # (d)
    c, s = constants(path)
    try:
        exact_tests(c, s)
    except AssertionError as x:
        bad.append("exact tests: " + j.message(x))
    print("PRACTICE, seen columns, no judging:", path, "\n  %-102s %8s %9s %9s %9s" % ("", "limit", "today", "round 5", "new"))
    print("\n".join(lines))
    print("\nPRACTICE LIMITS " + ("MET, where the reference can judge" if not bad and not near else f"NOT MET: {len(bad)} rows missed, {len(near)} near the line") + f"; {len(aside)} count neither way, {sum('OUTSIDE' in x for x in aside)} of them outside their limit (listed)")
    print("\n".join(["  missed        " + x for x in bad] + ["  near the line " + x for x in near] + ["  counts neither way: " + x for x in aside]))


def p3(path):
    z, L = p3_columns(), {}
    for f in (FIX / "practice/ref/p3").glob("*.npz"):
        L |= {int(k): v for k, v in np.load(f).items()}
    low = np.nonzero(z["low"])[0]
    assert set(L) == set(low.tolist()) and len(low) == 378 and all(np.isfinite(v).all() for v in L.values())
    lbl = np.array([[L[k][0, 0], L[k][1, -1]] for k in low])
    rr, hot = np.stack([z["olr"], z["down"]], 1)[low], z["hot"][low]
    val = {"today's scheme": np.stack([z["old_olr"], z["old_down"]], 1)[low], "line by line": lbl, "RRTMG": rr}
    x = {k: v[low] for k, v in z.items()}
    for n, f in (("round 5", form(ROUND5)), ("new", form(path))):
        for t, tr in (("", {}), (" with CH4, N2O", dict(ch4=1.9e-6, n2o=0.33e-6))):
            F = np.zeros((len(low), 2))
            for c in np.unique(x["co2"]):
                m = x["co2"] == c
                y = f.fluxes({k: v[m] for k, v in x.items()}, float(c), **tr)
                F[m] = np.stack([y[:, 0, 0], y[:, 1, -1]], 1)
            val[n + t] = F
    print("P3 CRITERION 2 (378 columns, 0.3-1 bar): rms [W m-2], OLR | down. The criterion is the first pair, limit 8; the rest stands beside it")
    print("  %-26s %22s %22s %22s %22s" % ("", "against RRTMG", "RRTMG, without the 12", "against line by line", "lbl, without the 12"))
    for n, v in val.items():
        print("  %-26s" % n + "".join("%22s " % ("%.2f | %.2f" % (rms(v[a, 0] - r[a, 0]), rms(v[a, 1] - r[a, 1]))) for r in (rr, lbl) for a in (np.ones(378, bool), ~hot)))
    print("  the 12 alone, mean, against line by line:", ", ".join("%s %+.1f | %+.1f" % (n, *(v - lbl)[hot].mean(0)) for n, v in val.items()))


def margin(paths):
    """How safely the counting rows of part 2 would hold in another sample, and part 4 on the seen columns by layer, for several forms."""
    forms = {"round 5": form(ROUND5)} | {pathlib.Path(p).stem: form(p) for p in paths.split(",")}
    z, R, m = seen()
    y, E = errors(z, R, m, forms)
    earth, pw = y["set"] == "earth", y["pw"]
    print("PART 2, seen columns, %d draws: value | limit | spread (95th percentile of |row| - limit, less its value) | (limit - |value|) / spread | share of draws beyond the limit, limit redrawn too / limit held" % DRAWS)
    for f in forms:
        rng, base, over, held = np.random.default_rng(SEED), part2_rows(pw, earth, E[f], E["today"], np.arange(len(pw))), {}, {}
        for _ in range(DRAWS):
            for n, (v, l) in part2_rows(pw, earth, E[f], E["today"], draw(rng, pw, earth)).items():
                over.setdefault(n, []).append(abs(v) - l)
                held.setdefault(n, []).append(abs(v) > base[n][1])
        for n in ("earth down mean, vapour 20-40", "earth down mean, vapour 40-", "earth down rms", "earth down mean, vapour 3-5", "earth down mean, vapour 5-10", "earth OLR mean, vapour 20-40"):
            v, l = base[n]
            s = np.percentile(over[n], 95) - (abs(v) - l)
            print("  %-18s %-32s %+7.3f | %.3f | %.3f | %+5.2f | %5.1f %% / %5.1f %%" % (f, n, v, l, s, (l - abs(v)) / s, 100 * np.mean(np.array(over[n]) > 0), 100 * np.mean(held[n])))
    p = 0.5 * (z["ph"][:, 1:] + z["ph"][:, :-1]) / 100
    a = m & ((p < 50).sum(1) >= 3)
    ref = R["c400_iso"]
    h = lambda f: j.cooling(f.fluxes({k: v[a] for k, v in z.items()}, 4e-4) - ref[a], z["ph"][a], z["g"][a])
    H = {"today": h(j.Today())} | {n: h(f) for n, f in forms.items()}
    print("\nPART 4, seen `earth` + `held`, %d columns, cooling error [K/day]: rms | mean; limits: rms over all 0.5, mean 0.5 in each layer" % a.sum())
    print("  %-14s" % "" + "".join("%20s" % n for n in H))
    for lo, hi in ((0, 50), *j.GROUPS):
        b = (p[a] >= lo) & (p[a] < hi)
        print("  %2d-%-2d hPa     " % (lo, hi) + "".join("%20s" % ("%.3f | %+.3f" % (rms(x[b]), mean(x[b]))) for x in H.values()))


def selftest():
    assert state(1.0, 2.0, 0.5) == "met" and state(-1.6, 2.0, 0.5) == "near the line" and state(2.1, 2.0) == "MISSED" and state(np.nan, 2.0) == "MISSED"
    pw = np.repeat([4.0, 7.0, 15.0, 30.0, 50.0, 10.0], 20)
    earth, rng = np.arange(120) < 100, np.random.default_rng(1)
    k = draw(rng, pw, earth)
    assert len(k) == 120 and all((pw[k[earth[k]]] == v).sum() == 20 for v in (4, 7, 15, 30, 50)) and (~earth[k]).sum() == 20
    new, today = np.full((120, 3), 2.0), np.full((120, 3), -3.0)
    r = part2_rows(pw, earth, new, today, np.arange(120))
    assert len(r) == 16 and r["earth down mean, vapour 40-"] == (2.0, 4.0) and np.allclose(r["held OLR rms"], (2, 3.2)) and np.allclose(r["earth OLR change for +1 K rms"], (2, 3.02))
    assert max(abs(x) for x in spreads(pw, earth, new, today, 50).values()) < 1e-12  # no scatter, no spread
    e = new + rng.normal(size=new.shape)
    s = spreads(pw, earth, e, today, 2000)["earth down mean, vapour 40-"]  # mean of 20 with scatter 1: 1.645 / sqrt(20) = 0.37, sample scatter aside
    assert 0.25 < s < 0.5, s
    print("states, draws, rows, spread: as expected")


if __name__ == "__main__":
    {"selftest": selftest, "spread": spread, "rows": rows, "p3": p3, "margin": margin}[sys.argv[1]](*sys.argv[2:])
