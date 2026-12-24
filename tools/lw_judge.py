"""The judging of the longwave repair: every row of the pass rule (docs/plans/lw-dry-repair.md, section 4 with 10.2, 10.3, 10.5, 10.6, 10.9).

    .rrtmg/bin/python tools/lw_judge.py selftest                      made-up errors must give the verdicts they should
    .rrtmg/bin/python tools/lw_judge.py trial FIT.npz FULL_DIR LIMIT.npz REF_DIR      today's scheme on `fit` columns, to try the tool
    .rrtmg/bin/python tools/lw_judge.py judge CONSTANTS.json COLUMNS_DIR REF_DIR      ONCE, on `held` + `earth`, by the coordinator's word

Error = scheme - line-by-line, layers of one temperature in both; `solver` beside it = the same number for (one temperature - temperature
varying inside the layer) of the line-by-line code itself. Today's scheme is compared with MT_CKD 4.1.1 plus RRTMG's effect of CH4 and N2O
in part 2 and in addition D (its constants hold both), the new one with MT_CKD 4.3."""
import json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import earth_dry_lw as old
from lw_fewband import CP, GROUPS, NAMES, SB, Form, cooling, forcing

FIRST = "recipe chosen in three steps after seeing errors on the practice (`fit`) columns"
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

    def __init__(self, c):
        self.c = np.array([c[n] for n in NAMES])

    def fluxes(self, z, co2, **k):
        return Form(z["ph"], z["t"], z["q"], z["ts"], z["g"]).fluxes(self.c, co2, **k)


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

    def add(self, part, name, value, limit, solver=np.nan, ref_error=0.0, n=0, own=True, ok=None):
        """own: counts for the verdict; ref_error above the limit: cannot be judged. ok: for rows that are no plain |value| <= limit."""
        good = (abs(value) <= limit) if ok is None else bool(ok)
        state = "missing" if n == 0 or not np.isfinite(value) else "cannot be judged" if ref_error > limit else "ok" if good else "MISS"
        self.r.append(dict(part=part, name=name, value=float(value), limit=float(limit), solver=float(solver), state=state, n=int(n), own=own))

    def show(self):
        last = None
        for r in self.r:
            if r["part"] != last:
                print(f"--- {r['part']}")
                last = r["part"]
            print("  %-74s n %4d  %+8.3f  limit %7.3f  solver %+6.2f  %s%s" % (r["name"], r["n"], r["value"], r["limit"], r["solver"], r["state"], "" if r["own"] else " (reported)"))

    def misses(self, part, state="MISS"):
        return [r for r in self.r if r["part"].startswith(part) and r["own"] and r["state"] == state]


def stat(rows, part, name, err, sol, m, f, limit, **k):
    m = np.asarray(m)
    if not m.any():
        return rows.add(part, name, np.nan, limit, n=0, **k)
    rows.add(part, name, f(err[m]), limit, f(sol[m]) if np.isfinite(sol[m]).all() else np.nan, n=m.sum(), **k)


def pressures(ps):
    return (("0.3-1 bar", ps <= 1.0001e5), ("1-3 bar", ps > 1.0001e5))


def part1(rows, z, E, S, ref, m, part="1 dry air [owner]", own=True, amounts=(0, 400, 1600)):
    dry, bet, falls, ps = m & (z["pw"] < 0.01), m & (z["pw"] >= 0.01) & (z["pw"] < 3), z["kind"] != "iso", z["ph"][:, -1]
    olr, dn = (np.stack([x[c][:, a, b] for c in amounts], 1) for x in (E,) for a, b in ((0, 0), (1, -1)))
    so, sd = (np.stack([S[c][:, a, b] for c in amounts], 1) for a, b in ((0, 0), (1, -1)))
    big = lambda x: float(np.max(np.abs(x)))
    for q, e, s, mm, lim, r in (("OLR", olr, so, dry & falls, (3, 2, 8, 4), 2), ("down", dn, sd, dry, (5, 3, 12, 7), 5)):
        for n, f, l in (("rms", rms, lim[0]), ("mean", mean, lim[1]), ("largest", big, lim[2])):
            stat(rows, part, f"dry {q} {n}, CO2 {'/'.join(map(str, amounts))}", e, s, mm, f, l, ref_error=r, own=own)
        for n, sub in pressures(ps):
            stat(rows, part, f"dry {q} rms, {n}", e, s, mm & sub, rms, lim[3], ref_error=r, own=own)
        for i, c in enumerate(amounts):
            stat(rows, part, f"dry {q} rms, CO2 {c}", e[:, i], s[:, i], mm, rms, lim[3], ref_error=r, own=own)
    stat(rows, "1 addition: between", "between OLR rms", olr, so, bet, rms, 4, ref_error=2, own=own)
    stat(rows, "1 addition: between", "between down rms", dn, sd, bet, rms, 6, ref_error=5, own=own)


def part2(rows, z, R, new, today, m):
    moist = m & (z["pw"] >= 3)
    k = np.nonzero(moist)[0]
    if not len(k):
        return
    y, part = {a: v[k] for a, v in z.items()}, "2 moist air no worse than today [owner]"
    w = warmer(y, y["q1"])
    r = {n: R[n][k] for n in ("c400_iso", "c400_lev", "c400_411_iso", "warm_43_iso", "warm_411_iso")}
    tr, trw = trace_effect(y, 4e-4), trace_effect(w, 4e-4)
    en, et = new.fluxes(y, 4e-4) - r["c400_iso"], today.fluxes(y, 4e-4) - r["c400_411_iso"] - tr
    wn, wt = new.fluxes(w, 4e-4) - r["warm_43_iso"] - en, today.fluxes(w, 4e-4) - r["warm_411_iso"] - trw - et
    sol = r["c400_iso"] - r["c400_lev"]
    for s in np.unique(y["set"]):
        a = y["set"] == s
        for q, i, j in (("OLR", 0, 0), ("down", 1, -1)):
            lim = rms(et[a, i, j]) + 0.2
            stat(rows, part, f"{s} {q} rms (today {lim - 0.2:.2f} + 0.2)", en[:, i, j], sol[:, i, j], a, rms, lim, ref_error=1.5)
        lim = rms(wt[a, 0, 0]) + 0.02
        stat(rows, part, f"{s} OLR change for +1 K rms (today {lim - 0.02:.3f} + 0.02)", wn[:, 0, 0], np.full(len(k), np.nan), a, rms, lim)
        for lo, hi in ((3, 5), (5, 10), (10, 20), (20, 40), (40, 1e9)) if s != "held" else ():
            b = a & (y["pw"] >= lo) & (y["pw"] < hi)
            for q, i, j in (("OLR", 0, 0), ("down", 1, -1)):
                if b.any():
                    lim = abs(mean(et[b, i, j])) + 1
                    stat(rows, part, f"{s} {q} mean, vapour {lo}-{hi if hi < 1e9 else ''} (|today| {lim - 1:.2f} + 1)", en[:, i, j], sol[:, i, j], b, mean, lim)
    p, dp = 0.5 * (y["ph"][:, 1:] + y["ph"][:, :-1]), np.diff(y["ph"], axis=1)
    h = lambda e: np.sqrt((cooling(e, y["ph"], y["g"]) ** 2 * dp * (p >= 50e2)).sum(1) / (dp * (p >= 50e2)).sum(1))
    lim = mean(h(et)) + 0.02
    stat(rows, "D heating below 50 hPa [added]", f"moist, mean of the columns' rms (today {lim - 0.02:.3f} + 0.02)", h(en), h(sol), np.ones(len(k), bool), mean, lim)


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
                        stat(rows, part, f"{g}{w}: 400 to {c}, {lev}, {n}", e, s, k, f, lim, ref_error=0.35, own=own and not w and g != "all columns")


def part4(rows, z, F, R, m, part="4 cooling above 50 hPa [owner]", own=True, reading=""):
    p = 0.5 * (z["ph"][:, 1:] + z["ph"][:, :-1]) / 100
    a = m & ((p < 50).sum(1) >= 3)
    e, r = cooling(F - R, z["ph"], z["g"]), cooling(R, z["ph"], z["g"])
    s = a[:, None] & (p < 50)
    if not a.any():
        return rows.add(part, f"{reading}rms", np.nan, 0.5, n=0, own=own)
    rows.add(part, f"{reading}rms over layers and columns", rms(e[s]), 0.5, n=a.sum(), ref_error=0.1, own=own)
    for lo, hi in GROUPS:
        b = a[:, None] & (p >= lo) & (p < hi)
        if b.any():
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
            b = b & np.isfinite(r[:, 0, 0])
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
    worst = max(np.max(np.abs(x[:, 0, 0] / (SB * z["ts"] ** 4) - 1)), np.max(np.abs(x[:, 1])))
    rows.add("A' nothing baked in [added]", "all absorbers zero: OLR = sigma Ts^4, nothing down", worst, 1e-9, n=len(z["ts"]))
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
                    b = k & (np.abs(np.nan_to_num(ro)) > 0.5)
                    total, wrong = total + b.sum(), wrong + (b & (np.sign(no) != np.sign(ro))).sum()
            rows.add("E doublings [added]", f"{g}, {lev}: vapour taken out, wrong sign in ({total} cases)", wrong, 0, n=max(total, 1))


def moist_limit(rows, new, cols, ref):
    z, R = load(cols, pathlib.Path(ref) / "limit", "limit")
    x, r, ts = new.fluxes(z, 4e-4)[:, 0, 0], R["c400_iso"][:, 0, 0], z["ts"]
    for i in range(len(ts) - 1):
        if abs(ts[i + 1] - ts[i] - 5) < 1e-6:
            rows.add("F moist limit [added]", f"OLR step {ts[i]:.0f} to {ts[i + 1]:.0f} K (reference {r[i + 1] - r[i]:+.2f})", (x[i + 1] - x[i]) - (r[i + 1] - r[i]), 3, n=1, own=ts[i + 1] <= 310.01)


def run(new, today, z, R, limit=None):
    rows, ps = Rows(), z["ph"][:, -1]
    F = {c: new.fluxes(z, c * 1e-6) for c in AMOUNTS}
    ref = {c: R[f"c{c}_iso"] for c in AMOUNTS}
    E, S = {c: F[c] - ref[c] for c in AMOUNTS}, {c: ref[c] - R[f"c{c}_lev"] for c in AMOUNTS}
    m = (ps >= 0.3e5 * 0.9999) & (ps <= 3e5 * 1.0001)
    part1(rows, z, E, S, ref, m)
    part2(rows, z, R, new, today, m)
    part3(rows, z, F, ref, S, m)
    part4(rows, z, F[400], ref[400], m)
    part4(rows, z, F[400], R["c400_lev"], m, own=False, reading="against the true reference: ")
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
            a = m & np.isfinite(R[f"c{c}_iso"][:, 0, 0])
            f, r, s = new.fluxes(z, c * 1e-6), R[f"c{c}_iso"], R[f"c{c}_iso"] - R[f"c{c}_lev"]
            part1(rows, z, {c: f - r}, {c: s}, None, a, f"B block CO2 {c} ppm: part 1", own=False, amounts=(c,))
            for lev, l in (("top", np.zeros(len(ps), int)), ("tropopause", np.where(z["trop"] > 0, z["trop"], 0))):
                k = a & ((lev == "top") | (z["trop"] > 0))
                stat(rows, f"B block CO2 {c} ppm: part 3", f"400 to {c}, per doubling, {lev}, mean", (forcing(F[400], f, l) - forcing(ref[400], r, l)) / np.log2(c / 400), forcing(S[400], s, l) / np.log2(c / 400), k, mean, 0.5, own=False)
            part4(rows, z, f, r, a, f"B block CO2 {c} ppm: part 4", own=False)
    return rows


def verdict(rows, exact=True):
    owner, lines = ("1 dry", "2 ", "3 ", "4 "), []
    extra = ("1 addition", "A ", "A' ", "D ", "E ", "F ")
    lost = {p: rows.misses(p) for p in owner + extra}
    gone = [r for r in rows.r if r["own"] and r["state"] == "missing"]
    unjudged = [r for r in rows.r if r["own"] and r["state"] == "cannot be judged"]
    if any(lost[p] for p in owner) or not exact:
        head = "FAILED: owner's part(s) missed: " + ", ".join(p.strip() for p in owner if lost[p])
    elif gone:
        head = "NOT COMPLETE: rows without numbers"
    elif any(lost[p] for p in extra):
        head = "OWNER'S PARTS PASSED, ADDITIONS NOT: " + ", ".join(p.strip() for p in extra if lost[p])
    else:
        head = "PASSED" + (" where it could be judged" if unjudged else "")
    low, high = ([r for r in rows.r if r["part"].startswith("3 ") and w in r["name"] and r["state"] == "MISS"] for w in ("up to 1.1 bar", "above 1.1 bar"))
    if bool(low) != bool(high):
        head += f" | part 3 differs: up to 1.1 bar {'missed' if low else 'met'}, above 1.1 bar {'missed' if high else 'met'}"
    lines += [f"({FIRST})", head] + ["  MISS: %s | %s: %+.3f, limit %.3f" % (r["part"], r["name"], r["value"], r["limit"]) for v in lost.values() for r in v]
    lines += ["  cannot be judged: %s | %s: %+.3f, limit %.3f" % (r["part"], r["name"], r["value"], r["limit"]) for r in unjudged] + ["  without numbers: %s | %s" % (r["part"], r["name"]) for r in gone]
    lines.append("  above 1.1 bar the reference's CO2 error is an estimate scaled from 1 bar; no independent code checks it (plan, 10.6)")
    return lines


def trial(cols, full, limit, ref):
    z, R = load(cols, full, "fit", only=True)
    t = Today()
    rows = run(t, t, z, R, (limit, ref))
    rows.show()
    print("\n".join(["TRIAL OF THE TOOL, today's scheme on `fit` columns; no verdict on the repair"] + verdict(rows)[1:]))


def judge(const, cols, ref):
    c, d = json.load(open(const)), pathlib.Path(cols)
    z, R = join([load(d / f"{s}.npz", pathlib.Path(ref) / s, s) for s in ("held", "earth")])
    rows = run(New(c["constants"]), Today(), z, R, (d / "limit.npz", ref))
    print("\n".join(verdict(rows)))
    rows.show()


class Fake:
    """A scheme that is the reference plus a chosen error."""
    def __init__(self, z, R, f):
        self.z, self.R, self.f = z, R, f

    def fluxes(self, z, co2, h2o=1.0, n2=1.0, **k):
        c = int(round(co2 * 1e6))
        if k or (h2o == 0 and n2 == 0):  # ozone, CH4 + N2O: no made-up reference; no absorber at all
            o = np.zeros((len(z["ts"]), 2, z["ph"].shape[1]))
            o[:, 0] = SB * z["ts"][:, None] ** 4
            return o
        key = "warm_43_iso" if z["ts"][0] != self.z["ts"][self.pos(z)][0] else f"nh2o{c}_iso" if h2o == 0 else "nn2_400_iso" if n2 == 0 else f"c{c}_iso"
        return self.R[key][self.pos(z)] + self.f(z, co2, h2o, n2)

    def pos(self, z):
        return z["index"]


def selftest():
    """Reference = the few-band form itself; made-up errors must hit exactly the rows they belong to."""
    from lw_fewband import WILLIAMS
    import calibrate_radiation as cal
    rng, n = np.random.default_rng(3), 90
    ps, ts = np.exp(rng.uniform(np.log(0.31e5), np.log(2.9e5), n)), np.concatenate([rng.uniform(200, 312, 60), rng.uniform(200, 249, 15), rng.uniform(296, 312, 15)])
    ph = cal.l26_half() * ps[:, None]
    p = 0.5 * (ph[:, 1:] + ph[:, :-1])
    t = np.maximum(ts[:, None] * (p / ps[:, None]) ** 0.2, 190.0)
    q = np.minimum(np.where(np.arange(n) % 3 == 0, 0, 0.8)[:, None] * cal.qsat(t, p), 0.05)
    q[p < 100e2] = np.minimum(q[p < 100e2], 3e-6)
    q[(p < 100e2) & (np.arange(n) % 3 == 0)[:, None]] = 0
    z = dict(ph=ph, t=t, q=q, ts=ts, g=np.full(n, 9.81), trop=np.full(n, 8), kind=np.full(n, "moist"), pw=(q * np.diff(ph, axis=1)).sum(1) / 9.81, index=np.arange(n), set=np.where(np.arange(n) % 2 == 0, "held", "earth"))
    z["q1"] = q * cal.qsat(t + 1, p) / cal.qsat(t, p)
    c, R = New(dict(zip(NAMES, WILLIAMS))), {}
    for s in ("iso", "lev"):
        for a in AMOUNTS:
            R[f"c{a}_{s}"] = c.fluxes(z, a * 1e-6)
            R[f"nh2o{a}_{s}"] = c.fluxes(z, a * 1e-6, h2o=0.0)
        R[f"nn2_400_{s}"], R[f"c400_411_{s}"] = c.fluxes(z, 4e-4, n2=0.0), R[f"c400_{s}"]
        R[f"warm_43_{s}"] = R[f"warm_411_{s}"] = c.fluxes(warmer(z, z["q1"]), 4e-4)
    # today's stand-in: 3 W m-2 too much OLR and 3 too little down in moist air, after its trace-gas term
    today = Fake(z, R, lambda y, *a: np.stack([np.full(ph.shape, 3.0), np.full(ph.shape, -3.0)], 1)[: len(y["ts"])] + trace_effect(y, 4e-4))
    skip = lambda rows: {r["part"].split()[0] for r in rows.r if r["own"] and r["state"] == "MISS" and " O3 " not in r["name"]}
    flat = lambda up, dn, when=lambda y, *a: True: (lambda y, *a: np.stack([np.full((len(y["ts"]), 27), up), np.full((len(y["ts"]), 27), dn)], 1) * np.asarray(when(y, *a), float).reshape(-1, 1, 1))
    exact = run(Fake(z, R, flat(0, 0)), today, z, R)
    assert skip(exact) == set(), skip(exact)
    assert max(abs(r["value"]) for r in exact.r if r["own"] and " O3 " not in r["name"] and "ratio" not in r["name"]) < 1e-9
    assert {r["part"].split()[0] for r in exact.r} >= {"1", "2", "3", "4", "A", "A'", "D", "E", "CH4"}
    dry, wet = (lambda y, *a: y["pw"] < 0.01), (lambda y, *a: y["pw"] >= 3)
    cases = [("dry OLR + 3.5", flat(3.5, 0, dry), {"1"}), ("dry down - 6", flat(0, -6, dry), {"1"}), ("moist OLR + 3.1, inside today + 0.2", flat(3.1, 0, wet), set()), ("moist OLR + 3.3", flat(3.3, 0, wet), {"2"}),
             ("CO2 warming + 0.6 per doubling", lambda y, co2, h2o, n2: flat(-0.6 * max(np.log2(max(co2, 1e-9) / 4e-4), 0), 0)(y), {"3"}),
             ("cooling + 0.8 K/day above 50 hPa", lambda y, *a: np.stack([np.zeros((len(y["ts"]), 27)), 0.8 / 86400 * CP / 9.81 * np.minimum(50e2, y["ph"]) * np.minimum(1, (y["ph"][:, -1:] - y["ph"]) / (y["ph"][:, -1:] - 50e2))], 1), {"4"}),
             ("CO2 taken out wrongly by 5", lambda y, co2, h2o, n2: flat(-5.0 * (co2 == 0), 0)(y), {"1", "A"}), ("N2-N2 effect wrong by 5", lambda y, co2, h2o, n2: flat(-5.0 * (n2 == 0), 0)(y), {"A"})]
    for name, f, want in cases:
        r = run(Fake(z, R, f), today, z, R)
        got = skip(r)
        assert want <= got and not (got & {"1", "2", "3", "4"}) - want, (name, want, got)
        print("%-44s misses %s | %s" % (name, sorted(got), verdict(r)[1][:90]))
    # a pass and a fail of the verdict itself
    r = Rows()
    r.add("1 dry", "x", 1, 2, n=1), r.add("A x", "y", 3, 2, n=1)
    assert verdict(r)[1].startswith("OWNER'S PARTS PASSED, ADDITIONS NOT")
    r.add("3 x", "above 1.1 bar", 3, 2, n=1)
    assert verdict(r)[1].startswith("FAILED") and "part 3 differs" in verdict(r)[1]
    r = Rows()
    r.add("1 dry", "x", 1, 2, n=1), r.add("1 dry", "y", 1, 2, ref_error=3, n=1)
    assert verdict(r)[1] == "PASSED where it could be judged"
    r.add("4 x", "z", np.nan, 2, n=0)
    assert verdict(r)[1].startswith("NOT COMPLETE")
    print("judging tool: all made-up cases as expected")


if __name__ == "__main__":
    {"selftest": selftest, "trial": trial, "judge": judge}[sys.argv[1]](*sys.argv[2:])
