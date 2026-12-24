"""One more class for the strongest vapour lines of the few-band longwave, and its gate (docs/plans/lw-dry-repair.md, 10.18).

    .rrtmg/bin/python tools/lw_vapour_class.py selftest                              made-up spectra and gate rows (seconds, no tables)
    .rrtmg/bin/python tools/lw_vapour_class.py share TAB HITRAN SHARES.json          the share of each interval, from spectra alone
    .rrtmg/bin/python tools/lw_vapour_class.py tabulate TAB HITRAN SHARES.json OUT.json   strengths, added to the frozen file; tests of the table
    .rrtmg/bin/python tools/lw_vapour_class.py gate CONSTANTS.json[,CONSTANTS.json..]     every gate row on the practice columns, side by side (needs the strengths file each names)
    .rrtmg/bin/python tools/lw_vapour_class.py round5 ROUND4.json GATE.json OUT.json      settings of round 5 by the mechanical rule

Vapour as the reference has it (lbl_ref.py): lines cut at 25 cm-1 without pedestal, widths of air, its own grid of 0.0025 cm-1; below its lowest
pressure the direct computation. The continuum is not in the table. Nothing is fitted here and no column is read before `gate`."""
import contextlib, io, json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from lbl_ref import NA, PN, SEG, Gas
from lw_fewband import D, MW, NAMES, STRENGTHS, VAPOUR, WET, constants, exact_tests
from lw_strengths import kappa, own, ranked

SHARES = (0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2)
LEVELS = np.array([0.0, 0.5, 1, 2, 5, 10, 20, 50]) * 100  # Pa
AMOUNTS_Q, T0, G = (3e-6, 3e-5, 3e-4), 230.0, 9.81
PRESENT = "lw_fewband_round3.json"
LP, TT = np.linspace(np.log(0.1e2), np.log(3000e2), 19), np.linspace(150.0, 320.0, 11)  # the grid of the CO2 table


class Spectra:
    """Vapour lines [cm2 molecule-1] on the reference's grid of one interval; `step` other than None: computed directly on that step."""
    def __init__(self, tab, hitran):
        from lbl_ref import Ref
        self.R, self.gas = Ref(tab, hitran), Gas(hitran, "h")

    def __call__(self, lo, hi, p, t, step=None):
        out = []
        for s, (a, b, d, _) in enumerate(SEG):
            u, v = max(lo, a), min(hi, b)
            if u >= v:
                continue
            nu = self.R.nu[s]
            sl = slice(*np.searchsorted(nu, [u, v]))
            if step:
                out.append(self.gas.k(u + step * (np.arange(int(round((v - u) / step))) + 0.5), t, p))
            elif p < PN[0]:
                out.append(self.gas.k(nu[sl], t, p))
            else:
                out.append(self.R.lines(s, "h", t, p, 0.0, sl))
        return np.concatenate(out).astype(float)


def steps(tau, weight):
    """What each layer absorbs of the beam to space, weights = shares of the spectrum; tau (points, levels) from the top."""
    return -np.diff(weight @ np.exp(-tau))


def cost_of_share(k, s):
    """J(s): k = spectra (layers, points) of the layers between LEVELS."""
    u = np.diff(LEVELS) / G / MW * NA / 1e4 * D  # molecules cm-2 per unit of vapour, slant path
    two = np.array([ranked(x, [s, 1 - s]) for x in k])
    J = 0.0
    for q in AMOUNTS_Q:
        path = lambda a: np.concatenate([np.zeros((1, a.shape[1])), np.cumsum(a * (u * q)[:, None], 0)]).T
        J += np.sum((steps(path(two), np.array([s, 1 - s])) - steps(path(k), np.full(k.shape[1], 1 / k.shape[1]))) ** 2)
    return float(J)


def choose(J):
    """Smallest J; shares equal to it within 1 % count as equal, then the smallest share."""
    m = min(J)
    return next(s for s, x in zip(SHARES, J) if x <= 1.01 * m)


def share(tab, hitran, out):
    S, res = Spectra(tab, hitran), []
    mid = 0.5 * (LEVELS[1:] + LEVELS[:-1])
    for lo, hi in WET:
        k = np.array([S(lo, hi, p, T0) for p in mid])
        J = [cost_of_share(k, s) for s in SHARES]
        res.append(dict(lo=lo, hi=hi, share=choose(J), J=J, points=k.shape[1]))
        print("%4d-%4d share %.3f%s | J at %s: %s" % (lo, hi, res[-1]["share"], "  END OF THE LIST" if res[-1]["share"] in (SHARES[0], SHARES[-1]) else "", " ".join("%g%%" % (100 * s) for s in SHARES), " ".join("%.2e" % j for j in J)), flush=True)
    json.dump(res, open(out, "w"), indent=1)


def tabulate(tab, hitran, shares, out):
    S, res = Spectra(tab, hitran), json.load(open(HERE / STRENGTHS))
    pm, tm, mid, bad = 0.5 * (LP[1:] + LP[:-1]), 0.5 * (TT[1:] + TT[:-1]), [], []
    for c in json.load(open(shares)):
        lo, hi, s = c["lo"], c["hi"], c["share"]
        strong = lambda p, t, **k: ranked(S(lo, hi, p, t, **k), [s, 1 - s])[0]
        x = dict(gas="h2o", lo=lo, hi=hi, variant="top", share=s, ln_p=LP.tolist(), t=TT.tolist(), table=[[float(np.log(strong(np.exp(a), t))) for t in TT] for a in LP])
        for i, j in ((0, 0), (4, 5), (18, 10)):
            if abs(kappa(x, np.exp(LP[i]), TT[j]) / strong(np.exp(LP[i]), TT[j]) - 1) > 1e-9:
                bad.append(f"{lo}-{hi}: a grid point differs from the computation")
        for name, ps, ts in (("p", pm, TT[::5]), ("T", LP[::4], tm), ("both", pm[::3], tm[::3])):
            mid += [(name, float(kappa(x, np.exp(a), t) / strong(np.exp(a), t) - 1), lo, np.exp(a) / 100, t) for a in ps for t in ts]
        fine = [(p, strong(p * 100.0, T0) / strong(p * 100.0, T0, step=0.0005) - 1) for p in (1, 5, 20, 100)]
        print("%d-%d share %.3f strength at 1, 10, 100, 1000 hPa and 230 K: %s | reference's spectral grid against 0.0005 cm-1: %s" % (lo, hi, s, " ".join("%.2e" % kappa(x, p * 100.0, T0) for p in (1, 10, 100, 1000)), " ".join("%g hPa %+.1f%%" % (p, 100 * e) for p, e in fine)), flush=True)
        bad += [f"{lo}-{hi}: spectral grid, {p:g} hPa: {100 * e:+.1f} % (limit 10)" for p, e in fine if not abs(e) <= 0.1]
        res.append(x)
    for name in ("p", "T", "both"):
        e = [x for x in mid if x[0] == name]
        w = max(e, key=lambda x: abs(x[1]))
        print("half-way in %-4s: rms %.1f %%, largest %+.1f %% (interval %d, %.3g hPa, %.0f K), above 10 %%: %d of %d" % (name, 100 * np.sqrt(np.mean([x[1] ** 2 for x in e])), 100 * w[1], *w[2:], sum(abs(x[1]) > 0.1 for x in e), len(e)))
    if bad:
        sys.exit("TABLE NOT WRITTEN, a test of 10.18 is missed: stop and report\n  " + "\n  ".join(bad))
    json.dump(res, open(out, "w"), indent=0)
    print("written:", out, "terms", 36 + len([x for x in res if x["gas"] == "h2o"]))


def same_co2(strengths):
    new, old = (json.load(open(HERE / f)) for f in (strengths, STRENGTHS))
    return [x for x in new if x["gas"] != "h2o"] == old


def gate_rows(path):
    """Every row of the gate for one constants file: list of (block, part, name, value, limit text, met, columns). `met` None: the reference cannot judge it."""
    import lw_judge as j
    import lw_strengths
    from lw_fewband import score_rows
    c, strengths = constants(path)
    new, root, out, info = j.New(dict(zip(NAMES, c)), strengths), HERE.parent / "out/lwfix", [], []
    cols, ref = root / "columns/fit.npz", root / "ref"
    z = {k: v for k, v in np.load(cols).items()} | {"index": np.arange(104), "set": np.full(104, "fit")}
    assert len(z["ts"]) == 104
    R = {a: np.stack([np.load(ref / "fit" / f"{k}.npz")[f"c{a}_iso"] for k in range(104)]) for a in (0, 400, 1600, 10000)}
    F = {a: new.fluxes(z, a * 1e-6) for a in (0, 400, 1600)}
    every = np.ones(104, bool)

    zero = z["q"].max(1) == 0  # exactly no vapour: the new class and the nine constants cannot change these columns
    split = {}

    def halves(rows0, rows1, block, want=lambda r: True):
        """The same rows over the columns without any vapour and over the others: shown, and used by `decide`."""
        for i, rows in enumerate((rows0, rows1)):
            for r in rows.r:
                if want(r) and r["n"]:
                    split.setdefault((block, plain(r["name"])), [None, None])[i] = (float(r["value"]), None if r["state"] == "cannot be judged" else r["state"] == "ok", int(r["n"]))

    def take(rows, block, want=lambda r: True):
        for r in rows.r:
            if want(r):
                ratio = "ratio to the reference" in r["name"]
                met = None if r["state"] == "cannot be judged" else r["state"] == "ok"
                out.append((block, r["part"], r["name"], r["value"], "0.7-1.4" if ratio else "%.3f" % r["limit"], met, r["n"]))
    # G1: part 4, all columns and by vapour group
    q, groups = j.high_vapour(z), [("all", every)]
    groups += [(n, (q > a) & (q <= b)) for n, a, b in VAPOUR]
    for n, m in groups:
        rows = j.Rows()
        j.part4(rows, z, F[400], R[400], m, f"part 4, {n} ({m.sum()} columns)")
        take(rows, "G1 " + n)
        a, b = j.Rows(), j.Rows()
        for x, mm in ((a, m & zero), (b, m & ~zero)):
            if mm.any():
                j.part4(x, z, F[400], R[400], mm, "x")
        halves(a, b, "G1 " + n)
    m = np.nonzero(groups[-1][1])[0]
    for k in m:  # the small group with one column left out: shown only
        rows, a = j.Rows(), groups[-1][1].copy()
        a[k] = False
        j.part4(rows, z, F[400], R[400], a, "x")
        info.append(f"above 120 mg/kg without column {k}: " + ", ".join("%s %+.2f" % (r["name"].split(" (")[0].replace("rms over layers and columns", "rms"), r["value"]) for r in rows.r if "ratio" not in r["name"]))
    # G2: the CO2 gate, computed again with this strengths file
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        lw_strengths.gate(HERE / strengths, cols, ref, "r8")
    lines = [x for x in text.getvalue().splitlines() if "  limit " in x]
    assert len(lines) == 18, len(lines)
    dry, ps = z["pw"] < 0.01, np.round(z["ph"][:, -1] / 1e5, 1)
    trop, earth = z["trop"] > 0, (ps == 1.0) & (z["ts"] >= 230) & (z["ts"] <= 300)
    for x in lines:
        name, rest = x[2:46].strip(), x[46:].split()
        m = dry & (trop if "tropopause" in name else True) & (earth if "Earth-like" in name else True)
        m = m & (ps == float(name.split(", ")[1].split()[0]) if name.endswith("bar") else True)
        out.append(("G2", "CO2 gate", name, float(rest[0]), rest[2], rest[3] == "ok", int(m.sum())))
    out.append(("G2", "CO2 gate", "CO2 entries as in the frozen file", 0.0 if same_co2(strengths) else 1.0, "0", same_co2(strengths), 0))
    # G3: parts 1 to 3; part 1 on all practice columns, then all rows on the 40 columns with every variant
    rows, S = j.Rows(), {a: np.full_like(F[a], np.nan) for a in F}
    j.part1(rows, z, {a: F[a] - R[a] for a in F}, S, None, every)
    take(rows, "G3 part 1")
    a, b = j.Rows(), j.Rows()
    for x, mm in ((a, zero), (b, ~zero)):
        j.part1(x, z, {c: F[c] - R[c] for c in F}, S, None, mm)
    halves(a, b, "G3 part 1")
    s, _ = score_rows(c, z, R, ref / "fitfull", strengths)
    for n, v, lim in s:
        if "cooling" not in n and not n.startswith("between OLR") and not n.startswith("between down"):
            out.append(("G3 part 2" if "forcing" not in n else "G3 part 3", "moist and between apart", n, float(v), "%.3f" % lim, abs(v) <= lim, int(((z["pw"] >= 3 if n.startswith("moist") else (z["pw"] >= 0.01) & (z["pw"] < 3)) & (trop if "tropopause" in n else True)).sum())))
        elif "cooling" in n:
            info.append("%s %+.2f (limit %.1f; not in the gate)" % (n, v, lim))
    y, Q = j.load(cols, ref / "fitfull", "fit", only=True)
    assert len(y["ts"]) == 40
    rows = j.run(new, j.Today(), y, Q, (root / "columns/limit.npz", ref))
    want = lambda r: r["own"] and r["part"].startswith(("1 dry", "1 addition", "2 ", "3 "))
    take(rows, "G3, 40 columns", want)
    none = y["q"].max(1) == 0
    parts = [j.run(new, j.Today(), {k: v[a] for k, v in y.items()}, {k: v[a] for k, v in Q.items()}) for a in (none, ~none)]
    halves(*parts, "G3, 40 columns", want)
    for r in rows.r:
        if r["own"] and r["part"].startswith(("A ", "A' ", "D ", "E ", "F ")) and r["state"] != "ok":
            info.append("addition not met (not in the gate): %s | %s %+.2f, limit %.2f" % (r["part"], r["name"], r["value"], r["limit"]))
    # G4
    try:
        exact_tests(c, strengths)
        exact = "met"
    except AssertionError as x:
        exact = j.message(x)
    out.append(("G4", "exact tests", "exact tests of the form", 0.0 if exact == "met" else 1.0, "0", exact == "met", 0))
    info.insert(0, "exact tests: " + exact)
    out = [(*x[:3], float(x[3]), x[4], None if x[5] is None else bool(x[5]), int(x[6])) for x in out]  # plain numbers: `is False` must see a numpy False
    out = decide(out, split)
    return out, info, dict(split=split, zero=np.nonzero(zero)[0], F=F, constants=str(path), strengths=strengths, terms=36 + sum(x["gas"] == "h2o" for x in json.load(open(HERE / strengths))))


def plain(name):
    return name.split(" (reference")[0].split(" (today")[0].split(" (|today")[0]


def decide(rows, split):
    """The rule for rows that mix columns with exactly no vapour and others (10.18): a row missed as a whole but met over the columns with vapour is
    named and counts neither way (None); the dry rows of part 1 over the columns with a trace of vapour are rows of their own and count."""
    out, trace = [], []
    for r in rows:
        a, b = split.get((r[0], plain(r[2])), (None, None))
        only = a and not b and a[2] == r[6]  # every column of the row is without vapour
        if r[5] is False and a and a[1] is False and np.isfinite([r[3], a[0]]).all() and (only or (b and b[1] is True)):
            r = (*r[:5], None, r[6])
        out.append(r)
        if a and b and r[1].startswith("1 dry"):
            trace.append((r[0] + ", trace of vapour", r[1], r[2], b[0], r[4], b[1], b[2]))
    return out + trace


def result(rows):
    """'MET' or 'MISSED'; a row without a number is a miss; one the reference cannot judge is neither, but named."""
    assert all(r[5] in (True, False, None) and type(r[5]) in (bool, type(None)) for r in rows), "a row without a plain verdict"
    lost = [r for r in rows if r[5] is False]
    return ("MISSED: %d of %d rows" % (len(lost), len(rows)) if lost else "MET: %d rows" % len(rows)) + (", %d count neither way" % sum(r[5] is None for r in rows) if any(r[5] is None for r in rows) else "")


def gate(paths):
    paths = paths.split(",")
    if pathlib.Path(paths[0]).name != PRESENT:  # the present form is always the first column and the base of the equality test
        paths.insert(0, str(HERE / PRESENT))
    all_ = [gate_rows(p) for p in paths]
    key = lambda r: (r[0], r[1] if "part 4" not in r[1] else "", r[2].split(" (today")[0].split(" (|today")[0])
    assert all([key(r) for r in a[0]] == [key(r) for r in all_[0][0]] for a in all_), "the rows differ between the forms"
    for _, _, h in all_[1:]:  # columns without vapour: equal to the first form (give the present form first), or the tool is wrong
        d = float(np.max(np.abs(np.stack([h["F"][c][h["zero"]] - all_[0][2]["F"][c][h["zero"]] for c in h["F"]]))))  # NaN stays NaN and fails
        assert d < 1e-9, f"TOOL FAULT, stop: a column without vapour changed by {d:.2e} W m-2"
        print(f"columns without vapour ({len(h['zero'])}): fluxes equal to the first form's, largest difference {d:.1e} W m-2")
    if len(all_) > 1:
        two = [[r[3] for r in a[0] if r[0] == "G2"] for a in all_]
        assert all(x == two[0] for x in two), "TOOL FAULT, stop: the CO2 gate changed"
    print("GATE OF 10.18 ON THE PRACTICE COLUMNS; nothing here is the judging")
    print("columns: " + " | ".join(f"{h['constants']} ({h['terms']} terms)" for _, _, h in all_))
    last = None
    for rs in zip(*(a[0] for a in all_)):
        if rs[0][0] != last:
            last = rs[0][0]
            print("---", last, "|", rs[0][1])
        print("  %-78s n %3d  limit %8s | " % (rs[0][2][:78], rs[0][6], rs[0][4]) + " | ".join("%+9.3f %-6s" % (r[3], {True: "ok", False: "MISS", None: "(none)"}[r[5]]) for r in rs))
    for rows, info, h in all_:
        print("\nRows that mix columns without any vapour and others,", h["constants"] + ": value (columns)\n  %-24s %-60s %18s %18s" % ("", "", "no vapour", "with vapour"))
        cell = lambda x: "-" if x is None else "%+.3f (%d)%s" % (x[0], x[2], {True: "", False: " MISS", None: " n.j."}[x[1]])
        for (b, n), (x, y) in h["split"].items():
            if x and y:
                print("  %-24s %-60s %18s %18s" % (b, n[:60], cell(x), cell(y)))
        print("\nGATE,", h["constants"] + ":", result(rows))
        for r in rows:
            if r[5] is not True:
                print("  %s: %s | %s %+.3f, limit %s, %d columns" % ("MISS" if r[5] is False else "counts neither way (missed only without vapour, or beyond the reference)", r[0], r[2], r[3], r[4], r[6]))
        print("  shown only:\n    " + "\n    ".join(info))
        out = pathlib.Path(h["constants"]).with_suffix(".gate.json")
        json.dump(dict(result=result(rows), rows=[list(r) for r in rows]), open(out, "w"), indent=1)


def missed_groups(rows):
    """Groups and quantities of the fit that a missed gate row points to (plan, 10.18, round 5)."""
    out = set()
    for block, _, name, _, _, met, _ in rows:
        if met is not False:
            continue
        if block.startswith("G1"):
            out |= {f"{n}.cooling_high" for n, _, _ in VAPOUR if block[3:] in (n, "all")}
        elif "forcing" in name or ("400 to" in name and block.startswith("G3")):
            out |= {f"{g}.forcing_{'trop' if 'tropopause' in name else 'top'}" for g in ("between", "moist")}
        elif name.startswith("between"):
            out.add("between." + ("olr" if "OLR" in name else "down"))
        elif block.startswith("G3") and not name.startswith("dry"):
            out.add("moist." + ("olr" if "OLR" in name else "down"))
    return sorted(out)


def round5(round4, gate_file, out):
    cfg, g = json.load(open(round4)), json.load(open(gate_file))
    up = missed_groups(g["rows"])
    if g["result"].startswith("MET") or not up:
        sys.exit("no round 5: " + ("the gate is met" if g["result"].startswith("MET") else "only rows are missed that no weight can help"))
    cfg["weights"]["share"] = {k: 4.0 for k in up}
    cfg["note"] = "docs/plans/lw-dry-repair.md, 10.18, round 5: as round 4, these count 4 times: " + ", ".join(up)
    json.dump(cfg, open(out, "w"), indent=1)
    print(cfg["note"])


def selftest():
    k = lambda met, part="1 dry air [owner]": [("G3 part 1", part, "dry down largest", 30.9, "12.000", met, 60)]
    sp = lambda a, b: {("G3 part 1", "dry down largest"): [a, b]}
    a = decide(k(False), sp((30.9, False, 57), (5.2, True, 3)))
    assert [x[5] for x in a] == [None, True] and result(a).startswith("MET")
    a = decide(k(False), sp((30.9, False, 57), (13.0, False, 3)))
    assert [x[5] for x in a] == [False, False]
    assert [x[5] for x in decide(k(True), sp((1.0, True, 57), (13.0, False, 3)))] == [True, False]
    assert [x[5] for x in decide(k(False), sp((30.9, False, 57), (5.2, None, 3)))] == [False, None]
    assert [x[5] for x in decide(k(False), sp((np.nan, False, 57), (5.2, True, 3)))] == [False, True]  # no number: a miss
    assert [x[5] for x in decide(k(False, "4 cooling"), sp((30.9, False, 57), None))] == [False]  # 3 columns with vapour, but no row for them
    assert [x[5] for x in decide(k(False, "4 cooling"), sp((30.9, False, 60), None))] == [None]
    assert [x[5] for x in decide(k(False, "4 cooling"), sp(None, (13.0, False, 3)))] == [False]
    rng = np.random.default_rng(5)
    # the steps of the transmission: one gray absorption, by hand
    n = len(LEVELS) - 1
    k = np.full((n, 1000), 1e-20)
    u = np.concatenate([[0], np.cumsum(np.diff(LEVELS) / 9.81 / 18.015e-3 * 6.02214076e23 / 1e4 * 1.66)])
    got = steps((np.repeat(u[None], 1000, 0) * 1e-20 * 3e-4), np.full(1000, 1e-3))
    assert np.allclose(got, -np.diff(np.exp(-u * 3e-24)), rtol=1e-12) and len(got) == 7
    assert all(cost_of_share(k, s) < 1e-20 for s in SHARES)
    # two absorptions, the strong one on 5 % of the points, in any order: 5 % is exact, other shares are not
    base = np.repeat([1e-18, 1e-22], [500, 9500])
    k = np.array([rng.permutation(base) for _ in range(n)])
    k = np.sort(k, 1)  # (kept in rank from layer to layer: the assumption of the classes)
    J = [cost_of_share(k, s) for s in SHARES]
    assert choose(J) == 0.05 and J[SHARES.index(0.05)] < 1e-20 and min(x for s, x in zip(SHARES, J) if s != 0.05) > 1e-6
    assert choose([1.0, 0.500, 0.501, 0.5, 1, 1, 1]) == 0.005
    # the spectrum is ranked anew at each state: shuffling the points of a layer does not change the strengths
    assert np.allclose(ranked(rng.permutation(base), [0.05, 0.95]), [1e-18, 1e-22], rtol=1e-9)
    # intervals and segments: every interval is covered once
    for lo, hi in WET:
        assert abs(sum(max(0, min(hi, b) - max(lo, a)) for a, b, _, _ in SEG) - (hi - lo)) < 1e-9
        assert all(d == 0.0025 for a, b, d, _ in SEG if a < hi and b > lo)
    # gate result and the rule of round 5
    row = lambda b, n, met: (b, "x", n, 1.0, "0.5", met, 3)
    ok = [row("G1 all", "rms", True), row("G3 part 1", "dry down mean", None)]
    assert result(ok) == "MET: 2 rows, 1 count neither way" and result(ok + [row("G2", "top mean", False)]).startswith("MISSED: 1 of 3")
    try:
        result([row("G2", "x", np.bool_(False))])
    except AssertionError:
        pass
    else:
        raise AssertionError("a numpy False went through")
    assert missed_groups([row("G1 above 120", "rms", False), row("G1 up to 8", "rms", True)]) == ["above 120.cooling_high"]
    assert len(missed_groups([row("G1 all", "rms", False)])) == 3
    assert missed_groups([row("G3 part 3", "moist forcing x4 tropopause mean", False)]) == ["between.forcing_trop", "moist.forcing_trop"]
    assert missed_groups([row("G3, 40 columns", "all columns: 400 to 800, top, mean", False)]) == ["between.forcing_top", "moist.forcing_top"]
    assert missed_groups([row("G3 part 1", "between down rms", False), row("G3 part 2", "moist OLR rms (today 8.77 + 0.2)", False), row("G3, 40 columns", "fit down mean, vapour 5-10 (|today| 1.39 + 1)", False)]) == ["between.down", "moist.down", "moist.olr"]
    assert missed_groups([row("G2", "top mean", False), row("G3 part 1", "dry OLR rms", False), row("G4", "x", False)]) == []
    print("share, ranking, segments, gate result, round 5: made-up cases as expected")


if __name__ == "__main__":
    {"selftest": selftest, "share": share, "tabulate": tabulate, "gate": gate, "round5": round5}[sys.argv[1]](*sys.argv[2:])
