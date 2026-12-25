"""The judging of the longwave repair: every row of the pass rule (docs/plans/lw-dry-repair.md, section 4 with 10.2, 10.3, 10.5, 10.6, 10.9).

    .rrtmg/bin/python tools/lw_judge.py selftest                      made-up errors must give the verdicts they should
    .rrtmg/bin/python tools/lw_judge.py trial FIT.npz FULL_DIR LIMIT.npz REF_DIR      today's scheme on `fit` columns, to try the tool
    .rrtmg/bin/python tools/lw_judge.py selftest quick                the same, first cases only (seconds)
    .rrtmg/bin/python tools/lw_judge.py judge tools/lw_judge_freeze.json      ONCE, on `held` + `earth`, by the coordinator's word

`judge` starts only if the verdict file named in the freeze file does not exist, every frozen file has its frozen sha256, every reference column
has every ordered variant with finite numbers (`census`), and the outside codes answer (`preflight`); otherwise it stops before any scheme is
compared. Then it takes the verdict file, so that a second run is refused. After that no row leaves a column out because of a
missing or failed number: such a row has no value, is named, and the verdict cannot be a pass.

Error = scheme - line-by-line, layers of one temperature in both; `solver` beside it = the same number for (one temperature - temperature
varying inside the layer) of the line-by-line code itself. Today's scheme is compared with MT_CKD 4.1.1 plus RRTMG's effect of CH4 and N2O
in part 2 and in addition D (its constants hold both), the new one with MT_CKD 4.3."""
import hashlib, json, pathlib, sys, traceback
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import earth_dry_lw as old
from lw_fewband import CP, GROUPS, NAMES, SB, STRENGTHS, VAPOUR, Form, constants, cooling, exact_tests, forcing
from lw_fewband import high_vapour as largest_above
import lw_vapour_full  # the form with computed vapour: loaded here so that the check of the frozen files sees it

FIRST = "(first lines of the verdict: from the freeze file; plan, 10.18)"
AMOUNTS = (0, 200, 400, 800, 1600, 3200)
rms = lambda x: float(np.sqrt(np.mean(np.square(x))))
mean = lambda x: float(np.mean(x))


class Today:
    name, needs = "today's scheme", ()

    def fluxes(self, z, co2, h2o=1.0, n2=1.0, o3=False, ch4=0.0, n2o=0.0):
        out = np.full((len(z["ts"]), 2, z["ph"].shape[1]), np.nan)
        if n2 != 1.0 or o3 or ch4 or n2o:
            return out  # it has no such term to take out or put in
        for g in np.unique(z["g"]):
            m = z["g"] == g
            u, d = old.ours(z["ph"][m], z["t"][m], z["q"][m] * h2o, z["ts"][m], co2 * 1e6, float(g))
            out[m] = np.stack([u, d], 1)
        return out


class New:
    name = "few-band form"

    def __init__(self, c, strengths=None):
        self.c, self.strengths = np.array([c[n] for n in NAMES]), strengths

    def fluxes(self, z, co2, **k):
        return Form(z["ph"], z["t"], z["q"], z["ts"], z["g"], self.strengths).fluxes(self.c, co2, **k)


def rrtmg(z, co2, **k):
    n = len(z["ts"])
    p = [old.rrtmg(z["ph"][s], z["t"][s], z["q"][s], z["ts"][s], co2 * 1e6, k.get("trace", True), k["o3"][s] if k.get("o3") is not None else None) for s in (slice(a, a + 512) for a in range(0, n, 512))]
    return np.stack([np.concatenate([x[i] for x in p]) for i in (0, 1)], 1)


def trace_effect(z, co2):
    return rrtmg(z, co2) - rrtmg(z, co2, trace=False)


def warmer(z, q1):
    return z | dict(t=z["t"] + 1, q=q1, ts=z["ts"] + 1)


def load(cols, ref, kind, only=None):
    """Columns with the line-by-line variants, `iso` and `lev`; NaN where a variant was not computed."""
    z = np.load(cols)
    z = {k: z[k] for k in z.files}
    files = [pathlib.Path(ref) / f"{k}.npz" for k in range(len(z["ts"]))]
    k = np.array([i for i, f in enumerate(files) if f.exists()])
    if only is None:
        assert len(k) == len(files), f"{len(files) - len(k)} reference columns of {ref} are missing"
    z = {a: v[k] for a, v in z.items()} | {"index": k, "set": np.full(len(k), kind)}
    data, R = [np.load(files[i]) for i in k], {}
    names = {n for d in data for n in d.files if n.endswith(("_iso", "_lev"))}
    for n in names:
        R[n] = np.stack([d[n] if n in d.files else np.full((2, z["ph"].shape[1]), np.nan) for d in data])
    z["q1"] = np.stack([d["warm_q"] if "warm_q" in d.files else np.full(z["t"].shape[1], np.nan) for d in data])
    return z, R


def join(parts):
    names = set().union(*(R for _, R in parts))
    z = {k: np.concatenate([p[0][k] for p in parts]) for k in parts[0][0]}
    return z, {n: np.concatenate([R[n] if n in R else np.full((len(p["ts"]), 2, p["ph"].shape[1]), np.nan) for p, R in parts]) for n in names}


class Rows:
    def __init__(self):
        self.r = []

    def add(self, part, name, value, limit, solver=np.nan, ref_error=0.0, n=0, own=True, ok=None, cols=None):
        """own: counts for the verdict; ref_error above the limit: cannot be judged. ok: for rows that are no plain |value| <= limit."""
        good = (abs(value) <= limit) if ok is None else bool(ok)
        state = "missing" if n == 0 or not np.isfinite([value, limit, ref_error]).all() else "cannot be judged" if ref_error > limit else "ok" if good else "MISS"
        self.r.append(dict(part=part, name=name, value=float(value), limit=float(limit), solver=float(solver), state=state, n=int(n), own=own, ref_error=float(ref_error), cols=frozenset() if cols is None else frozenset(np.nonzero(cols)[0].tolist())))

    def lines(self):
        last, out = None, []
        for r in self.r:
            if r["part"] != last:
                out.append(f"--- {r['part']}")
                last = r["part"]
            out.append("  %-74s n %4d  %+8.3f  limit %7.3f  solver %+6.2f  %s%s" % (r["name"], r["n"], r["value"], r["limit"], r["solver"], r["state"], "" if r["own"] else " (reported)"))
        return out

    def show(self):
        print("\n".join(self.lines()))

    def misses(self, part, state="MISS"):
        return [r for r in self.r if r["part"].startswith(part) and r["own"] and r["state"] == state]


def stat(rows, part, name, err, sol, m, f, limit, **k):
    m, k = np.asarray(m), dict(k)
    e = k.pop("ref_error", 0.0)  # one value per column
    if not m.any():
        return rows.add(part, name, np.nan, limit, n=0, **k)
    e = rms(np.broadcast_to(e, m.shape)[m])  # one error per column: the row's is their rms
    rows.add(part, name, f(err[m]), limit, f(sol[m]) if np.isfinite(sol[m]).all() else np.nan, n=m.sum(), ref_error=e, cols=k.pop("cols", m), **k)


def ref_error(z):
    """Error of the reference per column (plan, 9.2 and 10.6): OLR and down [W m-2], CO2 warming per doubling."""
    dry, wet, thick = z["pw"] < 0.01, z["pw"] >= 20, z["ph"][:, -1] > 1.1e5
    olr = np.where(dry | thick, 2.0, 1.0)
    down = np.where(dry | thick, 5.0, np.where((z["pw"] >= 3) & ~wet, 1.5, 1.0))
    return dict(olr=olr, down=down, forcing=np.where(thick, 0.35, 0.3))


def pressures(ps):
    return (("0.3-1 bar", ps <= 1.0001e5), ("1-3 bar", ps > 1.0001e5))


def part1(rows, z, E, S, ref, m, part="1 dry air [owner]", own=True, amounts=(0, 400, 1600)):
    dry, bet, falls, ps = m & (z["pw"] < 0.01), m & (z["pw"] >= 0.01) & (z["pw"] < 3), z["kind"] != "iso", z["ph"][:, -1]
    olr, dn = (np.stack([x[c][:, a, b] for c in amounts], 1) for x in (E,) for a, b in ((0, 0), (1, -1)))
    so, sd = (np.stack([S[c][:, a, b] for c in amounts], 1) for a, b in ((0, 0), (1, -1)))
    big = lambda x: float(np.max(np.abs(x)))
    err = ref_error(z)
    for q, e, s, mm, lim, r in (("OLR", olr, so, dry & falls, (3, 2, 8, 4), err["olr"]), ("down", dn, sd, dry, (5, 3, 12, 7), err["down"])):
        for n, f, l in (("rms", rms, lim[0]), ("mean", mean, lim[1]), ("largest", big, lim[2])):
            stat(rows, part, f"dry {q} {n}, CO2 {'/'.join(map(str, amounts))}", e, s, mm, f, l, ref_error=r, own=own)
        for n, sub in pressures(ps):
            stat(rows, part, f"dry {q} rms, {n}", e, s, mm & sub, rms, lim[3], ref_error=r, own=own)
        for i, c in enumerate(amounts):
            stat(rows, part, f"dry {q} rms, CO2 {c}", e[:, i], s[:, i], mm, rms, lim[3], ref_error=r, own=own)
    stat(rows, "1 addition: between" if own else part + ", between", "between OLR rms", olr, so, bet, rms, 4, ref_error=err["olr"], own=own)
    stat(rows, "1 addition: between" if own else part + ", between", "between down rms", dn, sd, bet, rms, 6, ref_error=err["down"], own=own)


def part2(rows, z, R, new, today, m):
    moist = m & (z["pw"] >= 3)
    k = np.nonzero(moist)[0]
    part = "2 moist air no worse than today [owner]"
    if not len(k):
        return rows.add(part, "no moist column", np.nan, 0, n=0)
    y = {a: v[k] for a, v in z.items()}
    w = warmer(y, y["q1"])
    r = {n: R[n][k] for n in ("c400_iso", "c400_lev", "c400_411_iso", "warm_43_iso", "warm_411_iso")}
    tr, trw = trace_effect(y, 4e-4), trace_effect(w, 4e-4)
    en, et = new.fluxes(y, 4e-4) - r["c400_iso"], today.fluxes(y, 4e-4) - r["c400_411_iso"] - tr
    wn, wt = new.fluxes(w, 4e-4) - r["warm_43_iso"] - en, today.fluxes(w, 4e-4) - r["warm_411_iso"] - trw - et
    sol, err = r["c400_iso"] - r["c400_lev"], ref_error(y)
    for s in np.unique(y["set"]):
        a = y["set"] == s
        for q, i, j in (("OLR", 0, 0), ("down", 1, -1)):
            lim = rms(et[a, i, j]) + 0.2
            stat(rows, part, f"{s} {q} rms (today {lim - 0.2:.2f} + 0.2)", en[:, i, j], sol[:, i, j], a, rms, lim, ref_error=err[q.lower()])
        lim = rms(wt[a, 0, 0]) + 0.02
        stat(rows, part, f"{s} OLR change for +1 K rms (today {lim - 0.02:.3f} + 0.02)", wn[:, 0, 0], np.full(len(k), np.nan), a, rms, lim)
        for lo, hi in ((3, 5), (5, 10), (10, 20), (20, 40), (40, 1e9)) if s != "held" else ():
            b = a & (y["pw"] >= lo) & (y["pw"] < hi)
            for q, i, j in (("OLR", 0, 0), ("down", 1, -1)):
                if not b.any():
                    rows.add(part, f"{s} {q} mean, vapour {lo}-{hi if hi < 1e9 else ''}: no column", np.nan, 1, n=0)
                else:
                    lim = abs(mean(et[b, i, j])) + 1
                    stat(rows, part, f"{s} {q} mean, vapour {lo}-{hi if hi < 1e9 else ''} (|today| {lim - 1:.2f} + 1)", en[:, i, j], sol[:, i, j], b, mean, lim, ref_error=err[q.lower()])
    p, dp = 0.5 * (y["ph"][:, 1:] + y["ph"][:, :-1]), np.diff(y["ph"], axis=1)
    h = lambda e: np.sqrt((cooling(e, y["ph"], y["g"]) ** 2 * dp * (p >= 50e2)).sum(1) / (dp * (p >= 50e2)).sum(1))
    lim = mean(h(et)) + 0.02
    stat(rows, "D heating below 50 hPa [added]", f"moist, mean of the columns' rms (today {lim - 0.02:.3f} + 0.02)", h(en), h(sol), np.ones(len(k), bool), mean, lim)
    e = y["set"] == "earth"  # `earth` alone: decides nothing in the verdict, but a miss comes before ladder step 2 (plan, 10.15)
    if e.any():
        lim = mean(h(et)[e]) + 0.02
        stat(rows, "D heating below 50 hPa [added]", f"earth alone: moist, mean of the columns' rms (today {lim - 0.02:.3f} + 0.02)", h(en), h(sol), e, mean, lim, own=False)


def part3(rows, z, F, R, S, m, part="3 CO2 warming [owner]", own=True, three_ways=True):
    zero, trop, low = np.zeros(len(z["ts"]), int), np.where(z["trop"] > 0, z["trop"], 0), z["ph"][:, -1] <= 1.1e5
    groups = [(f"{next(s for s in z['set'] if s != 'held')} columns", m & (z["set"] != "held"))] if (z["set"] != "held").any() else []
    if (z["set"] == "held").any():
        groups += [("dry held", m & (z["set"] == "held") & (z["pw"] < 0.01)), ("moist held", m & (z["set"] == "held") & (z["pw"] >= 3))]
    ways = [("", np.ones(len(low), bool))] + ([(", up to 1.1 bar", low), (", above 1.1 bar", ~low)] if three_ways else [])
    for g, a in groups + [("all columns", m)]:
        for w, b in ways:
            if w and not (a & b).any():
                continue
            for lev, l in (("top", zero), ("tropopause", trop)):
                k = a & b & ((lev == "top") | (z["trop"] > 0))
                for c, x in ((800, 1), (1600, 2)):
                    e = forcing(F[400], F[c], l) - forcing(R[400], R[c], l)
                    s = forcing(S[400], S[c], l)
                    for n, f, lim in (("mean", mean, 0.5 * x), ("rms", rms, 0.7 * x)):
                        # by group: the rule's rows; pooled and three ways: shown, and named in the verdict if they differ
                        stat(rows, part, f"{g}{w}: 400 to {c}, {lev}, {n}", e, s, k, f, lim, ref_error=x * ref_error(z)["forcing"], own=own and not w and g != "all columns")


def part4(rows, z, F, R, m, part="4 cooling above 50 hPa [owner]", own=True, reading=""):
    p = 0.5 * (z["ph"][:, 1:] + z["ph"][:, :-1]) / 100
    a = m & ((p < 50).sum(1) >= 3)
    e, r = cooling(F - R, z["ph"], z["g"]), cooling(R, z["ph"], z["g"])
    s = a[:, None] & (p < 50)
    if not a.any():
        return rows.add(part, f"{reading}rms", np.nan, 0.5, n=0, own=own)
    rows.add(part, f"{reading}rms over layers and columns", rms(e[s]), 0.5, n=a.sum(), ref_error=0.1, own=own, cols=a)
    for lo, hi in GROUPS:
        b = a[:, None] & (p >= lo) & (p < hi)
        if not b.any():
            rows.add(part, f"{reading}{lo}-{hi} hPa mean: no layer", np.nan, 0.5, n=0, own=own)
        else:
            rows.add(part, f"{reading}{lo}-{hi} hPa mean (reference {mean(r[b]):+.2f})", mean(e[b]), 0.5, n=b.any(1).sum(), ref_error=0.1, own=own)
            if mean(r[b]) > 0.5:
                q = 1 + mean(e[b]) / mean(r[b])
                rows.add(part, f"{reading}{lo}-{hi} hPa ratio to the reference (0.7-1.4)", q, 1.4, n=b.any(1).sum(), own=own, ok=0.7 <= q <= 1.4)


def additions(rows, z, F, R, S, new, m):
    for s in np.unique(z["set"]):
        a = m & (z["set"] == s)
        cases = [("H2O", "nh2o400", dict(co2=4e-4, h2o=0.0), a & (z["pw"] > 0)), ("CO2", "c0", dict(co2=0.0), a), ("N2-N2", "nn2_400", dict(co2=4e-4, n2=0.0), a)]
        for n, key, k, b in cases:
            k = dict(k)
            x = F[400] - new.fluxes(z, k.pop("co2"), **k)
            if key + "_iso" not in R:
                rows.add("A absorbers one by one [added]", f"{s} {n}", np.nan, 0, n=0)
                continue
            r, sl = R["c400_iso"] - R[key + "_iso"], R["c400_iso"] - R["c400_lev"] - R[key + "_iso"] + R[key + "_lev"]
            for q, i, j, lim in (("OLR", 0, 0, 2.0), ("down", 1, -1, 4.0)):
                ref = mean(r[b, i, j]) if b.any() else np.nan
                stat(rows, "A absorbers one by one [added]", f"{s} {n}, effect on {q} (reference {ref:+.2f})", (x - r)[:, i, j], sl[:, i, j], b, mean, max(lim, 0.15 * abs(ref)))
    e = m & (z["set"] != "held")
    y = {k: v[e] for k, v in z.items()}
    if e.any():
        o3 = old.ozone_profile(y["ph"])
        base, r = rrtmg(y, 4e-4, trace=False), rrtmg(y, 4e-4, trace=False, o3=o3)
        x, r = new.fluxes(y, 4e-4, o3=True) - F[400][e], r - base
        t = rrtmg(y, 4e-4, trace=True) - base
        xt = new.fluxes(y, 4e-4, ch4=1.65e-6, n2o=0.306e-6) - F[400][e]
        no = np.full(e.sum(), np.nan)
        for q, i, j, lim in (("OLR", 0, 0, 2.0), ("down", 1, -1, 4.0)):
            stat(rows, "A absorbers one by one [added]", f"earth O3 against RRTMG, effect on {q} (reference {mean(r[:, i, j]):+.2f})", (x - r)[:, i, j], no, np.ones(e.sum(), bool), mean, max(lim, 0.15 * abs(mean(r[:, i, j]))))
            stat(rows, "CH4 + N2O (missing unless given; 10.2)", f"earth, joint effect on {q} (RRTMG {mean(t[:, i, j]):+.2f})", (xt - t)[:, i, j], no, np.ones(e.sum(), bool), mean, max(1.0, 0.3 * abs(mean(t[:, i, j]))), own=False)
    x = new.fluxes(z, 0.0, h2o=0.0, n2=0.0)
    far = lambda a: max(np.max(np.abs(x[a, 0, 0] / (SB * z["ts"][a] ** 4) - 1)), np.max(np.abs(x[a, 1])))
    worst, e = far(m), m & (z["set"] == "earth")
    if e.any():
        rows.add("A' nothing baked in [added]", "earth alone: all absorbers zero", far(e), 1e-9, n=e.sum(), own=False)
    rows.add("A' nothing baked in [added]", "all absorbers zero: OLR = sigma Ts^4, nothing down", worst, 1e-9, n=m.sum())
    p, dp = 0.5 * (z["ph"][:, 1:] + z["ph"][:, :-1]), np.diff(z["ph"], axis=1)
    h = lambda q: np.sqrt((cooling(q, z["ph"], z["g"]) ** 2 * dp * (p >= 50e2)).sum(1) / (dp * (p >= 50e2)).sum(1))
    stat(rows, "D heating below 50 hPa [added]", "dry, mean of the columns' rms", h(F[400] - R["c400_iso"]), h(S[400]), m & (z["pw"] < 0.01), mean, 0.3)
    zero, trop = np.zeros(len(z["ts"]), int), np.where(z["trop"] > 0, z["trop"], 0)
    for g, a in (("dry polar (ground < 250 K, w < 2)", (z["ts"] < 250) & (z["pw"] < 2)), ("moist tropical (ground > 295 K, w > 30)", (z["ts"] > 295) & (z["pw"] > 30))):
        a = a & m
        dry = {c: new.fluxes(z, c * 1e-6, h2o=0.0) for c in AMOUNTS[1:]}
        for lev, l in (("top", zero), ("tropopause", trop)):
            k = a & ((lev == "top") | (z["trop"] > 0))
            wrong = total = 0
            for c in AMOUNTS[1:-1]:
                fo = lambda q: forcing(q[c], q[2 * c], l)
                rr = {x: R[f"c{x}_iso"] for x in (c, 2 * c)}
                stat(rows, "E doublings [added]", f"{g}: {c} to {2 * c}, {lev}, mean", fo(F) - fo(rr), fo(S), k, mean, 0.7)
                if f"nh2o{c}_iso" in R and f"nh2o{2 * c}_iso" in R:
                    ro, no = fo(rr) - fo({x: R[f"nh2o{x}_iso"] for x in (c, 2 * c)}), fo(F) - fo(dry)
                    if not np.isfinite((ro + no)[k & (z["pw"] > 0)]).all():
                        wrong = np.nan  # a number is missing: the row has no value (a column without vapour has no such case)
                    b = k & (z["pw"] > 0) & (np.abs(ro) > 0.5)
                    total, wrong = total + b.sum(), wrong + (b & (np.sign(no) != np.sign(ro))).sum()
            rows.add("E doublings [added]", f"{g}, {lev}: vapour taken out, wrong sign in ({total} cases)", wrong, 0, n=max(total, 1))


def moist_limit(rows, new, cols, ref):
    z, R = load(cols, pathlib.Path(ref) / "limit", "limit")
    x, r, ts = new.fluxes(z, 4e-4)[:, 0, 0], R["c400_iso"][:, 0, 0], z["ts"]
    if not {280, 285, 290, 295, 300, 305, 310} <= set(np.round(ts).astype(int)):
        rows.add("F moist limit [added]", "a step between 280 and 310 K is missing", np.nan, 3, n=0)
    for i in range(len(ts) - 1):
        if abs(ts[i + 1] - ts[i] - 5) < 1e-6:
            rows.add("F moist limit [added]", f"OLR step {ts[i]:.0f} to {ts[i + 1]:.0f} K (reference {r[i + 1] - r[i]:+.2f})", (x[i + 1] - x[i]) - (r[i + 1] - r[i]), 3, n=1, own=ts[i + 1] <= 310.01)


def high_vapour(z):
    return largest_above(0.5 * (z["ph"][:, 1:] + z["ph"][:, :-1]), z["q"])


def hot_co2(z):
    """The corner where the present form is not shown to be good (10.18): air at the ground above 300 K and, at 1600 ppm, more than 25 kg m-2 of CO2.
    Fixed from the practice columns; no column leaves the judging because of it."""
    return (z["t"][:, -1] > 300) & (z["ph"][:, -1] / z["g"] * 1.6e-3 * 44.0095 / 28.97 > 25)


def run(new, today, z, R, limit=None):
    rows, ps = Rows(), z["ph"][:, -1]
    F = {c: new.fluxes(z, c * 1e-6) for c in AMOUNTS}
    ref = {c: R[f"c{c}_iso"] for c in AMOUNTS}
    E, S = {c: F[c] - ref[c] for c in AMOUNTS}, {c: ref[c] - R[f"c{c}_lev"] for c in AMOUNTS}
    m = (ps >= 0.3e5 * 0.9999) & (ps <= 3e5 * 1.0001)
    part1(rows, z, E, S, ref, m)
    a = hot_co2(z) & (z["pw"] < 3)
    names = ", ".join(f"{s} {i}" for s, i in zip(z["set"][m & a], z["index"][m & a])) or "none"
    part1(rows, z, E, S, ref, m & ~a, f"C part 1 WITHOUT the hot corner with much CO2 (columns {names})", own=False)
    if (m & a).any():
        part1(rows, z, E, S, ref, m & a, "C part 1, the hot corner alone", own=False)
    part2(rows, z, R, new, today, m)
    part3(rows, z, F, ref, S, m)
    part4(rows, z, F[400], ref[400], m)
    part4(rows, z, F[400], R["c400_lev"], m, own=False, reading="against the true reference: ")
    old400 = np.full(ref[400].shape, np.nan)  # today's scheme only where it is shown: in the judged range
    old400[m] = today.fluxes({k: v[m] for k, v in z.items()}, 4e-4)
    part4(rows, z, old400, ref[400], m, "T today's scheme, part 4", own=False)
    q = high_vapour(z)
    for n, lo, hi in VAPOUR:
        a = m & (q > lo) & (q <= hi)
        part4(rows, z, F[400], ref[400], a, f"G part 4, vapour above 50 hPa {n} mg/kg", own=False)
        part4(rows, z, F[400], R["c400_lev"], a, f"G part 4, vapour above 50 hPa {n} mg/kg", own=False, reading="against the true reference: ")
        part4(rows, z, old400, ref[400], a, f"T today's scheme, part 4, {n} mg/kg", own=False)
    additions(rows, z, F, R, S, new, m)
    if limit:
        moist_limit(rows, new, *limit)
    for n, a in (("0.1-0.3 bar", ps < 0.3e5 * 0.9999), ("3-10 bar", ps > 3e5 * 1.0001)):
        if a.any():
            part1(rows, z, E, S, ref, a, f"B block {n}: part 1", own=False)
            part3(rows, z, F, ref, S, a, f"B block {n}: part 3", own=False, three_ways=False)
            part4(rows, z, F[400], ref[400], a, f"B block {n}: part 4", own=False)
    for c in (10000, 30000, 100000):
        if f"c{c}_iso" in R:
            a = m & (z["set"] != "earth")  # not ordered for `earth` (tools/lbl_columns.py)
            f, r, s = new.fluxes(z, c * 1e-6), R[f"c{c}_iso"], R[f"c{c}_iso"] - R[f"c{c}_lev"]
            part1(rows, z, {c: f - r}, {c: s}, None, a, f"B block CO2 {c} ppm: part 1", own=False, amounts=(c,))
            d = np.log2(c / 400)
            for g, b in (("earth", z["set"] != "held"), ("dry held", (z["set"] == "held") & (z["pw"] < 0.01)), ("moist held", (z["set"] == "held") & (z["pw"] >= 3)), ("all", np.ones(len(ps), bool))):
                for lev, l in (("top", np.zeros(len(ps), int)), ("tropopause", np.where(z["trop"] > 0, z["trop"], 0))):
                    k = a & b & ((lev == "top") | (z["trop"] > 0))
                    for n, fun, lim in (("mean", mean, 0.5), ("rms", rms, 0.7)):
                        if k.any():
                            stat(rows, f"B block CO2 {c} ppm: part 3", f"{g}: 400 to {c}, per doubling, {lev}, {n}", (forcing(F[400], f, l) - forcing(ref[400], r, l)) / d, forcing(S[400], s, l) / d, k, fun, lim, own=False)
            part4(rows, z, f, r, a, f"B block CO2 {c} ppm: part 4", own=False)
    return rows


OWNER, ADDED = ("1 dry", "2 ", "3 ", "4 "), ("1 addition", "A ", "A' ", "D ", "E ", "F ")
OPEN = "exact tests in the model, offline tests 2, 4, 5 and the 8 W m-2 of SPEC.md P3 (part 2) still open"


def absent(rows, parts=OWNER + ADDED):
    """Parts of the rule without a single row."""
    return [p.strip() for p in parts if not any(r["own"] and r["part"].startswith(p) for r in rows.r)]


def blind_parts(rows):
    """Owner's parts of which more than a third of the columns are in no judged row: the part is not judged (10.3)."""
    out = []
    for p in OWNER:
        mine = [r for r in rows.r if r["own"] and r["part"].startswith(p)]
        every, seen = (frozenset().union(*(r["cols"] for r in mine if r["state"] in w)) for w in (("ok", "MISS", "cannot be judged"), ("ok", "MISS")))
        if every and 3 * len(every - seen) > len(every):
            out.append(p.strip())
    return out


def verdict(rows, exact):
    """exact: None, or the message of the exact test that failed (any text, also an empty one, is a failure)."""
    owner, extra, lines = OWNER, ADDED, []
    lost = {p: rows.misses(p) for p in owner + extra}
    gone = [r for r in rows.r if r["own"] and r["state"] == "missing"]
    unjudged = [r for r in rows.r if r["own"] and r["state"] == "cannot be judged"]
    blind, no = blind_parts(rows), absent(rows)
    holes = "; ".join([f"{len(gone)} rows without numbers"] * bool(gone) + ["parts without any row: " + ", ".join(no)] * bool(no))
    failed = ["owner's part(s) missed: " + ", ".join(p.strip() for p in owner if lost[p])] * any(lost[p] for p in owner) + [f"exact test missed: {exact}"] * (exact is not None)
    if failed:
        head = "FAILED: " + "; ".join(failed + [f"and NOT COMPLETE: {holes}"] * bool(holes))
    elif holes:
        head = "NOT COMPLETE: " + holes
    elif any(lost[p] for p in extra):
        head = "OWNER'S PARTS PASSED, ADDITIONS NOT: " + ", ".join(p.strip() for p in extra if lost[p]) + f" (as far as run here; {OPEN})"
    else:
        head = f"PASSED AS FAR AS RUN HERE ({OPEN})"
    if blind:
        head += " | where it could be judged; NOT JUDGED, more than a third of the columns: part " + ", ".join(blind)
    low, high = ([r for r in rows.r if r["part"].startswith("3 ") and w in r["name"] and r["state"] == "MISS"] for w in ("up to 1.1 bar", "above 1.1 bar"))
    if bool(low) != bool(high):
        head += f" | part 3 differs: up to 1.1 bar {'missed' if low else 'met'}, above 1.1 bar {'missed' if high else 'met'}"
    lines += [FIRST, head] + ["  MISS: %s | %s: %+.3f, limit %.3f" % (r["part"], r["name"], r["value"], r["limit"]) for v in lost.values() for r in v]
    lines += ["  cannot be judged (error of the reference %.2f): %s | %s: %+.3f, limit %.3f%s" % (r["ref_error"], r["part"], r["name"], r["value"], r["limit"], "" if abs(r["value"]) <= r["limit"] else "  <- OUTSIDE THE LIMIT") for r in unjudged]
    lines += ["  without numbers: %s | %s" % (r["part"], r["name"]) for r in gone]
    lines += ["  exact tests of the form (Python): " + ("met" if exact is None else f"MISSED: {exact}"), f"  not run here, need the Rust key: {OPEN}; addition H",
              "  above 1.1 bar the reference's CO2 error is an estimate scaled from 1 bar; no independent code checks it (plan, 10.6)"]
    return lines


def consequence(rows, exact):
    """What follows for the Earth ladder; fixed by the coordinator before the judging (plan, 10.15). It rests on parts 1 to 4 only."""
    own = [r for r in rows.r if r["own"] and r["part"].startswith(("1 dry", "2 ", "3 ", "4 "))]
    lost = sorted({r["part"][0] for r in own if r["state"] == "MISS"})
    group = {n: [r for r in rows.r if r["part"] == f"G part 4, vapour above 50 hPa {n} mg/kg" and not r["name"].startswith("against")] for n, _, _ in VAPOUR}
    bad = {n: any(r["state"] == "MISS" for r in g) for n, g in group.items()}
    dry, wet = VAPOUR[0][0], [n for n, _, _ in VAPOUR[1:]]
    holes = sum(r["state"] == "missing" for r in own + [r for g in group.values() for r in g]) + sum(not g for g in group.values()) + len(absent(rows))
    holes += sum(r["own"] and r["part"].startswith(ADDED) and r["state"] == "missing" and not r["name"].startswith("earth") for r in rows.r)  # `earth`: below
    if exact is not None or set(lost) & set("123"):
        return "NO STEP: " + "; ".join([f"part(s) {', '.join(x for x in lost if x in '123')} missed"] * bool(set(lost) & set("123")) + ["exact test missed"] * (exact is not None) + [f"and {holes} rows without numbers"] * bool(holes)) + "; back to the owner"
    if holes:
        return "NO STEP: rows without numbers; back to the coordinator"
    if blind_parts(rows):
        return "NO STEP: more than a third of the columns not judged in part " + ", ".join(blind_parts(rows)) + "; back to the owner"
    if bad[dry]:
        return "NO STEP: part 4 missed in the group with up to 8 mg/kg; back to the owner"
    if "4" in lost and not any(bad[n] for n in wet):
        return "NO STEP: part 4 missed over all columns but in no single group, a case the ruling does not name; back to the coordinator"
    # additions do not block the step, but A, A' or D missed on the `earth` columns goes to the coordinator first
    text = lambda r: f"{r['part'].split(' [')[0]}: {r['name']} {r['value']:+.2f} (limit {r['limit']:.2f})"
    added = [text(r) for r in rows.r if r["own"] and r["part"].startswith(ADDED) and r["state"] != "ok"]
    first = [text(r) for r in rows.r if r["part"].startswith(("A ", "A' ", "D ")) and r["name"].startswith("earth") and r["state"] != "ok"]
    named = "; additions not met, named and not blocking the step: " + "; ".join(added) if added else ""
    if first:
        return "LADDER STEP 2 WAITS FOR THE COORDINATOR: addition not met on the `earth` columns: " + "; ".join(first) + ("; part 4 missed in wet high air" if "4" in lost else "; parts 1 to 4 met as far as run here") + named
    if "4" not in lost:
        return f"parts 1 to 4 met as far as run here: the step is not blocked; whether the option is offered follows section 4 ({OPEN})" + named
    unjudged = [f"{r['part'][0]}: {r['name']} {r['value']:+.2f}" for r in own if r["state"] == "cannot be judged"]
    return 'LADDER STEP 2 ALLOWED as "not passed: part 4 missed in wet high air", off by default (missed in: ' + ", ".join(n for n in wet if bad[n]) + f" mg/kg), PROVIDED the tests that need the Rust key are met too ({OPEN})" + ("; not judged: " + "; ".join(unjudged)) * bool(unjudged) + named


def sha(path):
    """sha256 of a file, or of a folder's *.npz files: that of the lines `name sha256`, sorted by name."""
    path = pathlib.Path(path)
    if path.is_dir():
        return hashlib.sha256("".join(f"{f.name} {sha(f)}\n" for f in sorted(path.glob("*.npz"))).encode()).hexdigest()
    return hashlib.sha256(path.read_bytes()).hexdigest()


def census(cols, ref):
    """Every column of the three sets has every ordered variant, right in shape and finite. Returns (lines to print, faults); compares nothing."""
    from lbl_columns import variants
    lines, faults = [], []
    for s in ("held", "earth", "limit"):
        z = np.load(pathlib.Path(cols) / f"{s}.npz")
        z = {k: z[k] for k in z.files}
        n, half, count = len(z["ts"]), z["ph"].shape[1], 0
        for k in range(n):
            f = pathlib.Path(ref) / s / f"{k}.npz"
            bad = [a for a in ("ph", "t", "q", "ts", "g", "pw") if not np.isfinite(z[a][k]).all()]
            if bad:
                faults.append(f"{s} {k}: not finite in the column itself: {', '.join(bad)}")
            if not f.exists():
                faults.append(f"{s} {k}: no file")
                continue
            w, want = float(z["pw"][k]), set()
            for v in variants(s, w, float(z["ts"][k])):
                want |= {f"{v}_iso", f"{v}_lev"}
            if s != "limit" and w >= 3:
                want |= {"warm_43_iso", "warm_43_lev", "warm_411_iso", "warm_411_lev", "warm_q"}
            try:
                with np.load(f) as d:
                    for v in sorted(want):
                        shape = (half - 1,) if v == "warm_q" else (2, half)
                        x = d[v] if v in d.files else None
                        if x is None or x.shape != shape or not np.isfinite(x).all():
                            faults.append(f"{s} {k}: {v} " + ("missing" if x is None else f"has shape {x.shape}" if x.shape != shape else "not finite"))
            except Exception as x:
                faults.append(f"{s} {k}: cannot be read ({type(x).__name__})")
            count += len(want)
        extra = sorted(f.name for f in (pathlib.Path(ref) / s).glob("*.npz") if f.name not in {f"{k}.npz" for k in range(n)})
        faults += [f"{s}: file {x} belongs to no column" for x in extra]
        line = f"{s}: {n} columns, {count} ordered variants"
        if s != "limit":
            p, ps, pw = 0.5 * (z["ph"][:, 1:] + z["ph"][:, :-1]), z["ph"][:, -1], z["pw"]
            m = (ps >= 0.3e5 * 0.9999) & (ps <= 3e5 * 1.0001)
            q = high_vapour(z)
            deep = m & ((p < 50e2).sum(1) >= 3)
            line += (f"; judged (0.3-3 bar) {m.sum()}: dry {(m & (pw < 0.01)).sum()}, between {(m & (pw >= 0.01) & (pw < 3)).sum()}, moist {(m & (pw >= 3)).sum()}; the other {(~m).sum()} only in the blocks outside the range"
                     f"; left out by the rule itself: {(m & (z['trop'] <= 0)).sum()} without a tropopause (its rows only), {(m & ~deep).sum()} with fewer than 3 layers above 50 hPa (part 4 only), {(m & (pw < 0.01) & (z['kind'] == 'iso')).sum()} dry of one temperature (OLR of part 1 only)"
                     f"; part 4 by vapour: " + ", ".join(f"{(deep & (q > a) & (q <= b)).sum()} {n}" for n, a, b in VAPOUR) + " mg/kg")
        lines.append(line)
    return lines, faults


def trial(cols, full, limit, ref):
    z, R = load(cols, full, "fit", only=True)
    t = Today()
    rows = run(t, t, z, R, (limit, ref))
    rows.show()
    print("\n".join(["TRIAL OF THE TOOL, today's scheme on `fit` columns; no verdict on the repair"] + verdict(rows, None)[1:]))


# what the judging reads, all of it to be in the freeze file: paths in the repository, or full paths outside it
TOOLS = ["tools/" + f for f in ("lw_judge.py", "lw_fewband.py", "lw_vapour_full.py", "lw_strengths.py", "lw_strengths3.json", "earth_dry_lw.py", "ben1_lbl.py", "lbl_columns.py", "lbl_ref.py", "lbl_dry.py", "calibrate_radiation.py",
                               "ben1_columns.py", "ben1_budget.py", "restart_regrid.py")] + ["crates/toyclim-core/src/primitive/vertical.rs"]
SITE = old.ROOT / ".rrtmg/lib/python3.12/site-packages"
OUTSIDE = [str(old.BIN), *(str(SITE / f) for f in ("climlab_rrtmg/rrtmg_lw/_rrtmg_lw.cpython-312-x86_64-linux-gnu.so", "climlab/radiation/radiation.py", "climlab/radiation/rrtm/rrtmg_lw.py")),
           str(pathlib.Path.home() / ".cache/pooch/0e7ac27a9b97c3a843dcfdd7cd89a9b7-apeozone_cam3_5_54.nc")]


def needed(fr):
    c, r = fr["columns"], fr["ref"]
    return [*TOOLS, fr["constants"], *(f"{c}/{s}.npz" for s in ("held", "earth", "limit")), *(f"{r}/{s}" for s in ("held", "earth", "limit")), "out/lwfix/hitran/N2-N2_2021.cia", *OUTSIDE]


def not_as_frozen(fr, root):
    f = fr["files"]
    return [f"{x} (not in the freeze file)" for x in needed(fr) if x not in f] + [f"{x} (other sha256)" for x, h in f.items() if not (root / x).exists() or sha(root / x) != h]


def loaded_unlisted():
    """Modules of this repository that are loaded but not in the list."""
    f = {pathlib.Path(m.__file__).resolve() for m in list(sys.modules.values()) if getattr(m, "__file__", None)}
    return sorted(str(x.relative_to(HERE.parent)) for x in f if x.is_relative_to(HERE) and str(x.relative_to(HERE.parent)) not in TOOLS)


def message(x):
    """Text of a failed test; a bare assert has none."""
    return str(x) or "see exact_tests in lw_fewband.py"


def made_up():
    ph = old_half()[None] * 1e5
    p = 0.5 * (ph[:, 1:] + ph[:, :-1])
    t = 285.0 * (p / 1e5) ** 0.19
    return dict(ph=ph, t=np.maximum(t, 200.0), q=np.full(t.shape, 1e-3), ts=np.array([288.0]), g=np.array([9.81]))


def old_half():
    import calibrate_radiation as cal
    return cal.l26_half()


def preflight(z=None):
    """The outside codes (today's binary, RRTMG, ozone) answer with finite numbers on one made-up column and on the judged columns of `z`,
    the moist ones 1 K warmer too. The new form is not computed and no number is shown."""
    def finite(x):
        x = np.isfinite(x).all((1, 2))
        if not x.all():
            raise ValueError(f"not finite in {(~x).sum()} columns: {', '.join(map(str, np.nonzero(~x)[0][:20]))}")
    sets = [("a made-up column", made_up(), True)]
    if z is not None:
        cut = lambda y, m: {k: v[m] for k, v in y.items()}
        ps = z["ph"][:, -1]
        m = (ps >= 0.3e5 * 0.9999) & (ps <= 3e5 * 1.0001)
        k = m & (z["pw"] >= 3)
        sets += [("judged columns, today's scheme only", cut(z, m), None), ("moist columns", cut(z, k), False), ("moist columns, 1 K warmer", cut(warmer(z, z["q1"]), k), False), ("earth columns", cut(z, m & (z["set"] == "earth")), True)]
    out = []
    for n, y, o3 in sets:
        jobs = [("today's scheme", lambda: Today().fluxes(y, 4e-4))]
        if o3 is not None:
            jobs += [("RRTMG", lambda: rrtmg(y, 4e-4)), ("RRTMG without CH4, N2O", lambda: rrtmg(y, 4e-4, trace=False))]
        if o3:
            jobs += [("RRTMG with ozone", lambda: rrtmg(y, 4e-4, trace=False, o3=old.ozone_profile(y["ph"])))]
        for name, f in jobs:
            try:
                finite(f())
            except Exception as x:
                out.append(f"{name}, {n}: {type(x).__name__} {x}")
    return out


def form_nan(new, z, limit=None):
    """Columns in which the form itself gives no finite number: (inside 0.3-3 bar, outside), over all the variants the rule asks of it."""
    w = warmer(z, z["q1"])
    bad = np.zeros(len(z["ts"]), bool)
    for a in AMOUNTS:
        bad |= ~np.isfinite(new.fluxes(z, a * 1e-6)).all((1, 2)) | ~np.isfinite(new.fluxes(z, a * 1e-6, h2o=0.0)).all((1, 2))
    for a, k in ((4e-4, dict(n2=0.0)), (4e-4, dict(o3=True)), (4e-4, dict(ch4=1.65e-6, n2o=0.306e-6)), (0.0, dict(h2o=0.0, n2=0.0))):
        bad |= ~np.isfinite(new.fluxes(z, a, **k)).all((1, 2))
    moist = z["pw"] >= 3
    bad[moist] |= ~np.isfinite(new.fluxes({k: v[moist] for k, v in w.items()}, 4e-4)).all((1, 2))
    ps = z["ph"][:, -1]
    m = (ps >= 0.3e5 * 0.9999) & (ps <= 3e5 * 1.0001)
    name = lambda a: [f"{z['set'][k]} {z['index'][k]}" for k in np.nonzero(a)[0]]
    inside, outside = name(bad & m), name(bad & ~m)
    if limit is not None:  # the moist limit: judged up to 310 K
        x, hot = ~np.isfinite(new.fluxes(limit, 4e-4)).all((1, 2)), limit["ts"] > 310.01
        inside, outside = inside + [f"limit {t:.0f} K" for t in limit["ts"][x & ~hot]], outside + [f"limit {t:.0f} K" for t in limit["ts"][x & hot]]
    return inside, outside


def judge(freeze):
    """freeze: {"files": {path: sha256}, "constants", "columns", "ref", "verdict": paths in the repository, "first": the first lines of the verdict}."""
    fr, root = json.load(open(freeze)), HERE.parent
    out = root / fr["verdict"]
    if out.exists():
        sys.exit(f"NOT STARTED: the judging is done once, and {out} exists; its first line: {out.read_text().splitlines()[0]}")
    if wrong := not_as_frozen(fr, root) + [f"{x} (loaded, but not in the list)" for x in loaded_unlisted()]:
        sys.exit("NOT STARTED: not as frozen:\n  " + "\n  ".join(wrong))
    d, ref = root / fr["columns"], root / fr["ref"]
    seen, faults = census(d, ref)
    if faults:
        sys.exit("NOT STARTED, no scheme compared: reference columns not complete\n  " + "\n  ".join(faults))
    if not fr.get("first") or not all(isinstance(x, str) and x.strip() for x in fr["first"]):
        sys.exit("NOT STARTED: the freeze file has no first lines for the verdict")
    c, strengths = constants(root / fr["constants"])
    if f"tools/{strengths}" not in fr["files"]:
        sys.exit(f"NOT STARTED: not as frozen:\n  tools/{strengths} (not in the freeze file)")
    z, R = join([load(d / f"{s}.npz", ref / s, s) for s in ("held", "earth")])
    lim, new = load(d / "limit.npz", ref / "limit", "limit")[0], New(dict(zip(NAMES, c)), strengths)
    if faults := preflight(z):
        sys.exit("NOT STARTED, no scheme compared: outside codes do not answer\n  " + "\n  ".join(faults))
    with open(out, "x") as f:
        f.write("STARTED, NOT FINISHED (still running, or killed)\n")
    try:
        exact = None
        try:
            exact_tests(c, strengths)
        except AssertionError as x:
            exact = message(x)
        inside, outside = form_nan(new, z, lim)
        if inside:  # the form's own failure is a miss, not a missing number
            exact = "; ".join([exact] * (exact is not None) + [f"NaN from the form in {len(inside)} columns: " + ", ".join(inside)])
        rows = run(new, Today(), z, R, (d / "limit.npz", ref))
        v = verdict(rows, exact)
        lines = [*fr["first"], v[1], "WHAT FOLLOWS (fixed before): " + consequence(rows, exact), "", *v[2:], *[f"  NaN from the form outside the judged range: {', '.join(outside)}"] * bool(outside), "",
                 "Columns (all complete, none left out for a missing number):", *("  " + x for x in seen), "", *rows.lines(), "", "Frozen files (sha256):", *(f"  {h}  {f}" for f, h in fr["files"].items())]
    except Exception:
        out.write_text("BROKE OFF, NO NUMBER WAS SHOWN. A new start needs the coordinator's word: this file is then renamed, not deleted.\n\n" + traceback.format_exc())
        sys.exit(f"the judging broke off, no number was shown; cause in {out}")
    tmp = out.with_suffix(".tmp")  # file first, screen second
    try:
        tmp.write_text("\n".join(lines) + "\n")
        tmp.replace(out)
    except OSError as x:  # the result must not be lost with the file
        lines.append(f"THE VERDICT FILE COULD NOT BE WRITTEN ({x}); this print is the only copy, and {out} still reads STARTED")
    print("\n".join(lines), flush=True)


class Fake:
    """A scheme that is a line-by-line variant plus a chosen error f(z, co2, h2o, n2, warm); `baked`: absorption left with every gas taken out."""
    baked = 0.0

    def __init__(self, z, R, f, ckd="", trace=False):
        self.z, self.R, self.f, self.ckd, self.trace = z, R, f, ckd, trace

    def fluxes(self, z, co2, h2o=1.0, n2=1.0, o3=False, ch4=0.0, n2o=0.0):
        c, i = int(round(co2 * 1e6)), z["index"]
        warm = z["ts"][0] != self.z["ts"][i[0]]
        if h2o == 0 and n2 == 0:
            o = np.zeros((len(i), 2, z["ph"].shape[1]))
            o[:, 0] = SB * z["ts"][:, None] ** 4
            return o - self.baked
        if o3:
            return self.R["c400_iso"][i] + rrtmg(z, 4e-4, trace=False, o3=old.ozone_profile(z["ph"])) - rrtmg(z, 4e-4, trace=False) + self.f(z, co2, "o3", n2, warm)
        if ch4:
            return self.R["c400_iso"][i] + trace_effect(z, 4e-4)
        key = ("warm_411_iso" if self.ckd else "warm_43_iso") if warm else f"nh2o{c}_iso" if h2o == 0 else "nn2_400_iso" if n2 == 0 else "c400_411_iso" if self.ckd else f"c{c}_iso"
        return self.R[key][i] + self.f(z, co2, h2o, n2, warm) + (trace_effect(z, co2) if self.trace else 0)


def small_tests():
    """Census, frozen files, consequence: made-up cases, less than a second."""
    import tempfile
    from lbl_columns import variants
    d = pathlib.Path(tempfile.mkdtemp())
    ph = np.linspace(0, 1e5, 28)[None, 1:] * np.ones((3, 1))
    good = dict(ph=ph, t=np.full((3, 26), 250.0), q=np.full((3, 26), 1e-6), ts=np.array([240.0, 300.0, 280.0]), g=np.full(3, 9.81), pw=np.array([0.0, 40.0, 1.0]), trop=np.array([5, 5, -1]), kind=np.array(["iso", "a", "a"]))
    for s in ("held", "earth", "limit"):
        np.savez(d / f"{s}.npz", **good)
        (d / "ref" / s).mkdir(parents=True)
    def fill(s, k, drop=None, change=None):
        w = float(good["pw"][k])
        x = {f"{v}_{a}": np.ones((2, 27)) for v in variants(s, w, float(good["ts"][k])) for a in ("iso", "lev")}
        if s != "limit" and w >= 3:
            x |= {f"warm_{v}_{a}": np.ones((2, 27)) for v in ("43", "411") for a in ("iso", "lev")} | {"warm_q": np.ones(26)}
        x.pop(drop, None)
        np.savez(d / "ref" / s / f"{k}.npz", **(x | (change or {})))
    def whole():
        for s in ("held", "earth", "limit"):
            for k in range(3):
                fill(s, k)
    whole()
    assert census(d, d / "ref")[1] == [] and "judged (0.3-3 bar) 3: dry 1, between 1, moist 1" in census(d, d / "ref")[0][0]
    hole = np.ones((2, 27))
    hole[1, 3] = np.nan
    for do, want in ((lambda: (d / "ref/held/1.npz").unlink(), "held 1: no file"), (lambda: fill("held", 1, "nh2o3200_iso"), "held 1: nh2o3200_iso missing"), (lambda: fill("earth", 1, "c400_411_iso"), "earth 1: c400_411_iso missing"),
                     (lambda: fill("held", 0, change={"c100000_lev": hole}), "held 0: c100000_lev not finite"), (lambda: fill("earth", 1, "warm_q"), "earth 1: warm_q missing"), (lambda: fill("limit", 2, change={"c400_iso": np.ones((2, 5))}), "limit 2: c400_iso has shape (2, 5)"),
                     (lambda: (d / "ref/earth/0.npz").write_bytes(b"x"), "earth 0: cannot be read"), (lambda: np.savez(d / "ref/earth/7.npz", a=1), "earth: file 7.npz belongs to no column")):
        whole()
        do()
        got = census(d, d / "ref")[1]
        assert len(got) == 1 and got[0].startswith(want), (want, got)
    a = sha(d / "ref/held")
    fill("held", 2, change={"c0_iso": 2 * np.ones((2, 27))})
    assert sha(d / "ref/held") != a
    # the freeze list: a file left out or changed is refused
    fr = dict(constants="c.json", columns="held_dir", ref="ref", files={})
    assert len(not_as_frozen(fr, d)) == len(needed(fr)) == len(TOOLS) + 8 + len(OUTSIDE)
    (d / "c.json").write_text("{}")
    fr["files"] = {"c.json": sha(d / "c.json")}
    assert not any("c.json" in x for x in not_as_frozen(fr, d))
    (d / "c.json").write_text("{ }")
    assert "c.json (other sha256)" in not_as_frozen(fr, d)
    # a bare assert is a failure too; a limit without a number is no miss
    try:
        assert False
    except AssertionError as x:
        assert message(x)
    r = Rows()
    r.add("2 moist", "x", 1.0, np.nan, n=1)
    assert r.r[0]["state"] == "missing"
    def table(miss, group, gone=False):
        r = Rows()
        for p in ADDED:
            r.add(p, "x", 1, 2, n=1)
        for p in ("1 dry air", "2 moist", "3 CO2", "4 cooling"):
            r.add(p, "x", 9 if p[0] in miss else 1, 2, n=1)
        for n, _, _ in VAPOUR:
            r.add(f"G part 4, vapour above 50 hPa {n} mg/kg", "rms", 9 if n in group else 1, 2, n=1, own=False)
            r.add(f"G part 4, vapour above 50 hPa {n} mg/kg", "against the true reference: rms", 9, 2, n=1, own=False)
        if gone:
            r.add("2 moist", "y", np.nan, 2, n=1)
        return r
    dry, mid, wet = (n for n, _, _ in VAPOUR)
    for miss, group, exact, gone, want in (("", (), None, 0, "parts 1 to 4 met"), ("4", (wet,), None, 0, "LADDER STEP 2 ALLOWED"), ("4", (mid, wet), None, 0, "LADDER STEP 2 ALLOWED"), ("4", (dry, wet), None, 0, "NO STEP: part 4 missed in the group"),
                                           ("", (dry,), None, 0, "NO STEP: part 4 missed in the group"), ("34", (wet,), None, 0, "NO STEP: part(s) 3 missed"), ("1", (), None, 0, "NO STEP: part(s) 1 missed"), ("4", (wet,), "NaN", 0, "NO STEP: exact"),
                                           ("4", (), None, 0, "NO STEP: part 4 missed over all"), ("4", (wet,), None, 1, "NO STEP: rows without")):
        assert consequence(table(miss, group, gone), exact).startswith(want), (miss, group, consequence(table(miss, group, gone), exact))
    assert "NOT COMPLETE: 1 rows" in verdict(table("4", (wet,), True), None)[1]
    assert verdict(table("", ()), "")[1].startswith("FAILED: exact") and consequence(table("4", (wet,)), "").startswith("NO STEP: exact") and verdict(table("", ()), None)[1].startswith("PASSED AS FAR AS RUN HERE")
    r = table("", ())
    r.r = [x for x in r.r if not x["part"].startswith("F ")]
    assert verdict(r, None)[1] == "NOT COMPLETE: parts without any row: F"
    r = table("4", (wet,))
    r.r = [x for x in r.r if not x["part"].startswith("2")]
    assert consequence(r, None).startswith("NO STEP: rows without")
    r = table("4", (wet,))
    r.add("1 dry air", "z", 1, 2, ref_error=3, n=5, cols=np.arange(5) >= 0)
    assert loaded_unlisted() == [], loaded_unlisted()
    both = table("4", (wet,), True)
    assert consequence(both, "NaN").startswith("NO STEP: exact test missed; and 1 rows") and "PROVIDED" in consequence(table("4", (wet,)), None)
    assert consequence(r, None).startswith("NO STEP: more than a third") and "NOT JUDGED" in verdict(r, None)[1]
    r = table("4", (wet,))
    r.add("E doublings", "moist tropical", 9, 2, n=1), r.add("D heating", "moist", 9, 2, n=1), r.add("CH4 + N2O", "earth, joint", 9, 2, n=1, own=False), r.add("A absorbers", "held CO2", 9, 2, n=1)
    assert consequence(r, None).startswith("LADDER STEP 2 ALLOWED") and "not blocking the step: E doublings: moist tropical +9.00" in consequence(r, None)
    for part, own in (("A absorbers", True), ("A' nothing", False), ("D heating", False)):
        for miss, value, want in (("4", 9, "LADDER STEP 2 WAITS"), ("", np.nan, "LADDER STEP 2 WAITS"), ("3", 9, "NO STEP")):
            r = table(miss, (wet,) if miss == "4" else ())
            r.add(part, "earth x", value, 2, n=1, own=own)
            assert consequence(r, None).startswith(want), (part, miss, consequence(r, None))
    r = Rows()
    stat(r, "1 dry air [owner]", "empty group", np.ones(3), np.ones(3), np.zeros(3, bool), rms, 1, ref_error=np.ones(3))
    assert r.r[0]["state"] == "missing"
    z = dict(t=np.array([[200, 320.0], [200, 320.0], [200, 299.0], [200, 320.0]]), ph=np.array([[0, 1.5e5], [0, 1.5e5], [0, 3e5], [0, 1e5]]), g=np.array([4.0, 25.0, 9.81, 9.81]))
    assert hot_co2(z).tolist() == [True, False, False, False]  # 91, 15, 74 (not hot), 24.8 kg m-2
    r = table("4", (wet,))
    r.add("E doublings", "moist tropical", np.nan, 2, n=1)
    assert consequence(r, None) == "NO STEP: rows without numbers; back to the coordinator"
    r = table("4", (wet,))
    r.r = [x for x in r.r if not x["part"].startswith("D ")]
    assert consequence(r, None) == "NO STEP: rows without numbers; back to the coordinator"
    print("census, frozen files, consequence: all made-up cases as expected")


def selftest(quick=""):
    """`quick`: only the first cases. Made-up reference with a known offset in every variant; one made-up error per row of the rule must hit the rows it belongs to and no other."""
    import tempfile
    from lw_fewband import WILLIAMS
    small_tests()
    import calibrate_radiation as cal
    rng, n = np.random.default_rng(3), 120
    ps = np.exp(rng.uniform(np.log(0.31e5), np.log(2.9e5), n))
    ts = np.concatenate([rng.uniform(200, 312, 60), rng.uniform(200, 249, 30), rng.uniform(296, 312, 30)])
    ph = cal.l26_half() * ps[:, None]
    p = 0.5 * (ph[:, 1:] + ph[:, :-1])
    t = np.maximum(ts[:, None] * (p / ps[:, None]) ** 0.2, 190.0)
    q = np.minimum(np.where(np.arange(n) % 3 == 0, 0, 0.8)[:, None] * cal.qsat(t, p), 0.05)
    q[p < 100e2] = np.minimum(q[p < 100e2], 3e-6)
    q[(p < 100e2) & (np.arange(n) % 7 == 1)[:, None]] = 5e-5  # wet high air: 50 and 500 mg/kg
    q[(p < 100e2) & (np.arange(n) % 7 == 2)[:, None]] = 5e-4
    q[(p < 100e2) & (np.arange(n) % 3 == 0)[:, None]] = 0
    z = dict(ph=ph, t=t, q=q, ts=ts, g=np.full(n, 9.81), trop=np.full(n, 8), kind=np.full(n, "moist"), pw=(q * np.diff(ph, axis=1)).sum(1) / 9.81, index=np.arange(n), set=np.where(np.arange(n) % 2 == 0, "held", "earth"))
    z["q1"] = q * cal.qsat(t + 1, p) / cal.qsat(t, p)
    c, R = New(dict(zip(NAMES, WILLIAMS))), {}
    shift = lambda up, dn: np.array([up, dn])[None, :, None]
    x = ph / ph[:, -1:]
    bend = lambda up, dn: np.stack([up * (1 - x), dn * x], 1)  # OLR and the flux to the ground, linear in pressure
    for a in AMOUNTS:
        R[f"c{a}_iso"], R[f"nh2o{a}_iso"] = c.fluxes(z, a * 1e-6), c.fluxes(z, a * 1e-6, h2o=0.0)
    R["nn2_400_iso"], R["warm_43_iso"] = c.fluxes(z, 4e-4, n2=0.0), c.fluxes(warmer(z, z["q1"]), 4e-4)
    for a in list(R):
        R[a[:-3] + "lev"] = R[a] - shift(0.7, -0.4) + 0.9 * np.stack([np.zeros(ph.shape), CP / 9.81 / 86400 * np.minimum(ph, 150e2)], 1)
    R["c400_411_iso"], R["warm_411_iso"] = R["c400_iso"] + shift(-11.0, 13.0), R["warm_43_iso"] + shift(-11.0, 13.0) + shift(0.5, 0)
    zero = lambda *a: 0.0
    # today's stand-in: against its own reference 3 W m-2 too much OLR, 3 too little down, warmed 0.3 more; it carries the trace gases
    today = Fake(z, R, lambda y, co2, h2o, n2, warm: shift(3.0 + 0.3 * warm, -3.0), ckd="411", trace=True)
    d = pathlib.Path(tempfile.mkdtemp())
    lt = np.arange(280.0, 330.0, 5.0)
    lim = {k: np.concatenate([v[:1]] * len(lt)) for k, v in z.items() if k not in ("q1", "index", "set")} | dict(ts=lt, t=lt[:, None] * (p[:1] / ps[0]) ** 0.2)
    np.savez(d / "limit.npz", **lim)
    (d / "limit").mkdir()
    lf = c.fluxes(lim, 4e-4)
    for k in range(len(lt)):
        np.savez(d / "limit" / f"{k}.npz", c400_iso=lf[k])

    class Limited(Fake):
        slope = 0.0
        def fluxes(self, y, co2, **k):
            if len(y["ts"]) == len(lt) and y["set"][0] == "limit":
                return lf + self.slope * (lt - 280)[:, None, None] * shift(1.0, 0.0)
            return super().fluxes(y, co2, **k)

    def misses(f, slope=0.0, baked=0.0):
        s = Limited(z, R, f)
        s.slope, s.baked = slope, baked
        rows = run(s, today, z, R, (d / "limit.npz", d))
        return rows, [(r["part"].split()[0], r["name"]) for r in rows.r if r["own"] and r["state"] == "MISS"]

    rows, got = misses(zero)
    assert not got and not [r for r in rows.r if r["state"] == "missing" and r["own"]], got
    assert max(abs(r["value"]) for r in rows.r if r["own"] and "ratio" not in r["name"]) < 1e-9
    find = lambda part, *w: [r for r in rows.r if r["part"].startswith(part) and all(a in r["name"] for a in w)]
    # the numbers behind it: today's own reference (4.1.1 and trace gases), the solver's column, the second reading of part 4
    for a in ("earth", "held"):
        assert abs(find("2", f"{a} OLR rms")[0]["limit"] - 3.2) < 1e-9 and abs(find("2", f"{a} down rms")[0]["limit"] - 3.2) < 1e-9 and abs(find("2", f"{a} OLR change")[0]["limit"] - 0.32) < 1e-9
    assert all(abs(r["limit"] - 4) < 1e-9 for r in find("2", "vapour")) and len(find("2", "vapour")) == 10
    assert abs(find("2", "earth OLR rms")[0]["solver"] - 0.7) < 1e-9
    assert abs(find("4", "true reference", "rms")[0]["value"] - 0.9) < 1e-6 and not find("4", "true reference")[0]["own"]
    # one error per row; `want` = every part it must hit, and a word that the names of all its misses in the owner's parts share
    pw, dry, wet = z["pw"], (lambda y: (y["pw"] < 0.01)[:, None, None]), (lambda y: (y["pw"] >= 3)[:, None, None])
    dbl = lambda co2: np.log2(max(co2, 1e-12) / 4e-4)
    k_day = 1 / 86400 * CP / 9.81
    high = lambda y, a, b: k_day * (np.clip(y["ph"], a, b) - a) * np.minimum(1, (y["ph"][:, -1:] - y["ph"]) / (y["ph"][:, -1:] - 50e2))
    wave = lambda y: np.stack([np.zeros(y["ph"].shape), k_day * 0.8 * 300 * np.sin(np.arange(27) * np.pi / 2)[None] ** 2 * (y["ph"] > 60e2) * (np.arange(27) < 26)], 1)
    # (the cooling error above 50 hPa must leave the flux again below, which D sees)
    cases = [
        ("dry OLR + 3.5", lambda y, *a: shift(3.5, 0) * dry(y), 0, {"1"}, "dry OLR"),
        ("dry down - 6", lambda y, *a: shift(0, -6) * dry(y), 0, {"1"}, "dry down"),
        ("between OLR + 5", lambda y, *a: shift(5, 0) * ((y["pw"] >= 0.01) & (y["pw"] < 3))[:, None, None], 0, {"1"}, "between OLR"),
        ("moist OLR + 3.1: inside today + 0.2", lambda y, *a: shift(3.1, 0) * wet(y), 0, set(), ""),
        ("moist OLR + 3.3", lambda y, *a: shift(3.3, 0) * wet(y), 0, {"2"}, "OLR rms"),
        ("moist down + 3.3", lambda y, *a: shift(0, 3.3) * wet(y), 0, {"2"}, "down rms"),
        ("+ 1 K: OLR 0.4 more", lambda y, co2, h2o, n2, warm: shift(0.4 * warm, 0), 0, {"2"}, "change for +1 K"),
        ("one vapour bin + 4.5", lambda y, *a: shift(4.5, 0) * ((y["pw"] >= 5) & (y["pw"] < 10))[:, None, None], 0, {"2"}, "vapour 5-10"),
        ("CO2 warming + 0.6 per doubling", lambda y, co2, h2o, n2, warm: shift(-0.6 * max(dbl(co2), 0), 0), 0, {"3"}, "400 to"),
        ("the same only in dry held", lambda y, co2, h2o, n2, warm: shift(-0.6 * max(dbl(co2), 0), 0) * (dry(y) & (y["set"] == "held")[:, None, None]), 0, {"3"}, "dry held"),
        ("cooling + 0.7 above 50 hPa", lambda y, *a: np.stack([np.zeros(y["ph"].shape), 0.7 * high(y, 0, 50e2)], 1), 0, {"4", "D"}, ""),
        ("cooling + 3 above 50 hPa where vapour > 8 mg/kg", lambda y, *a: np.stack([np.zeros(y["ph"].shape), 3.0 * high(y, 0, 50e2)], 1) * (high_vapour(y) > 8)[:, None, None], 0, {"4", "D"}, ""),
        ("cooling + 0.8 only at 10-20 hPa", lambda y, *a: np.stack([np.zeros(y["ph"].shape), 0.8 * high(y, 10e2, 20e2)], 1), 0, {"4"}, "10-20"),
        ("CO2 taken out wrongly by 20, moist", lambda y, co2, h2o, n2, warm: shift(-20.0 * (co2 == 0 and h2o == 1), 0) * wet(y), 0, {"A"}, ""),
        ("vapour taken out wrongly by 40", lambda y, co2, h2o, n2, warm: shift(-40.0 * (isinstance(h2o, float) and h2o == 0), 0), 0, {"A"}, ""),
        ("N2-N2 taken out wrongly by 5", lambda y, co2, h2o, n2, warm: shift(-5.0 * (n2 == 0 and h2o == 1), 0), 0, {"A"}, ""),
        ("ozone wrong by 5", lambda y, co2, h2o, n2, warm: shift(-5.0 * (h2o == "o3"), 0), 0, {"A"}, ""),
        ("something baked in", zero, 0, {"A'"}, ""),
        ("heating zigzag below 50 hPa", lambda y, *a: wave(y), 0, {"D"}, ""),
        ("200 to 400 ppm + 0.8 in moist tropical air", lambda y, co2, h2o, n2, warm: shift(0.8 * (abs(co2 - 2e-4) < 1e-9), 0) * ((y["ts"] > 295) & (y["pw"] > 30))[:, None, None], 0, {"E"}, ""),
        ("vapour raises the CO2 warming (wrong sign)", lambda y, co2, h2o, n2, warm: shift(9.0 * max(dbl(co2), -1) * (isinstance(h2o, float) and h2o == 0 and n2 == 1), 0) * wet(y), 0, {"E"}, ""),
        ("moist limit: OLR rises 0.7 per K more", zero, 0.7, {"F"}, "")]
    if quick:
        cases = [c for c in cases if c[0].startswith("cooling")]
    step = {"cooling + 0.7 above 50 hPa": "NO STEP: part 4 missed in the group", "cooling + 3 above 50 hPa where vapour > 8 mg/kg": "LADDER STEP 2 WAITS"}
    for name, f, slope, want, word in cases:
        rows, got = misses(f, slope, 0.01 * (name == "something baked in"))
        parts = {a for a, _ in got}
        assert parts == want, (name, want, got)
        assert all(word in b for a, b in got if a in "1234") and (not want or got), (name, word, got)
        assert consequence(rows, None).startswith(step.get(name, "")), (name, consequence(rows, None))
        print("%-46s misses %-12s %2d rows | %s" % (name, sorted(parts), len(got), verdict(rows, None)[1][:70]))
    # the verdict itself
    a, b = np.arange(10) < 5, np.arange(10) >= 5
    r = Rows()
    for p in ("2 x", "3 x", "4 x", *ADDED):
        r.add(p, "x", 1, 2, n=1)
    r.add("1 dry", "x", 1, 2, n=5, cols=a), r.add("1 dry", "y", 1, 2, ref_error=3, n=5, cols=a)
    assert verdict(r, None)[1].startswith("PASSED AS FAR") and "NOT JUDGED" not in verdict(r, None)[1] and any("cannot be judged" in v for v in verdict(r, None)) and verdict(r, "NaN")[1] == "FAILED: exact test missed: NaN"
    r.add("1 dry", "z", 9, 2, ref_error=3, n=5, cols=b)
    assert verdict(r, None)[1].endswith("NOT JUDGED, more than a third of the columns: part 1 dry") and any("OUTSIDE" in v for v in verdict(r, None))
    r.add("A x", "y", 3, 2, n=1)
    assert verdict(r, None)[1].startswith("OWNER'S PARTS PASSED, ADDITIONS NOT: A")
    r.add("3 x", "above 1.1 bar", 3, 2, n=1)
    assert verdict(r, None)[1].startswith("FAILED: owner's part(s) missed: 3") and "part 3 differs" in verdict(r, None)[1]
    # the form's own NaN: inside the range a miss, outside named only
    class Broken(Limited):
        def fluxes(self, y, co2, **k):
            x = super().fluxes(y, co2, **k)
            x[y["index"] == self.at] = np.nan
            return x
    w = Broken(z, R, zero)
    z3 = z | dict(ph=np.where(np.arange(n)[:, None] == 4, ph * 5e5 / ps[:, None], ph))
    w.at = 4
    assert form_nan(w, z)[0] == ["held 4"] and form_nan(w, z)[1] == [] and form_nan(w, z3)[1] == ["held 4"] and form_nan(w, z3)[0] == []
    # a verdict without today's numbers is not complete, not a miss
    y = Fake(z, R, lambda *a: np.nan, ckd="411", trace=True)
    rows = run(Limited(z, R, zero), y, z, R, (d / "limit.npz", d))
    assert not rows.misses("2 ") and verdict(rows, None)[1].startswith("NOT COMPLETE") and consequence(rows, None).startswith("NO STEP: rows without")
    assert preflight() == []
    print("judging tool: all made-up cases as expected")


if __name__ == "__main__":
    {"selftest": selftest, "trial": trial, "judge": judge}[sys.argv[1]](*sys.argv[2:])
