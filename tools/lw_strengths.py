"""Computed absorption strengths of the few-band longwave (docs/plans/lw-dry-repair.md, 10.1 and 10.2). Nothing here is fitted to a flux.

    .rrtmg/bin/python tools/lw_strengths.py make HITRAN AER OUT.json i/n     spectra and strengths (parts); then
    .rrtmg/bin/python tools/lw_strengths.py join OUT.json n                   one file, with the errors of the scaling laws
    .rrtmg/bin/python tools/lw_strengths.py compare OUT.json FIT.npz REF_DIR  the one comparison before fit round 1 (CO2 alone, dry columns)
    .rrtmg/bin/python tools/lw_strengths.py spaced TAB HITRAN AER FROZEN.json OUT.json   second recipe (10.9): classes spaced by r = 16, 8, 4 in absorption
    .rrtmg/bin/python tools/lw_strengths.py tabulate TAB HITRAN AER SHARES.json OUT.json [halve_p halve_t]   third recipe (10.11): strengths tabulated in p and T
    .rrtmg/bin/python tools/lw_strengths.py selftest OUT.json TAB HITRAN AER   tests of the table
    .rrtmg/bin/python tools/lw_strengths.py gate OUT.json FIT.npz REF_DIR [VARIANT,..]   the gate of 10.9 on the dry fit columns (exit code 0 always; prints the choice)

Rule: a class of wavenumbers gets the strength k with exp(-k u) = mean of exp(-k_nu u), u = the gas in the air above the reference
pressure times 1.66 (molecules per cm2). Law: k = k_ref (p/p_ref)^m exp(a (T - T_ref) + b (T - T_ref)^2), T clamped to 150-320 K."""
import json, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from lbl_ref import NA, SB, Gas, planck, read_aer

G0, D = 9.80616, 1.66
WEAK, MID, STRONG, TOP, BROAD = (300e2, 250.0), (100e2, 230.0), (30e2, 230.0), (5e2, 230.0), (500e2, 260.0)
INNER = [(580, 630), (630, 700), (700, 760)]
OUTER = [(500, 580), (760, 850)]
ONE = [(850, 980), (980, 1080), (1080, 1250)]
REST = [(10, 200), (200, 350), (350, 500), (1250, 1450), (1450, 1700), (1700, 3000)]
C3, C2_, C4 = [(0.60, WEAK), (0.30, MID), (0.10, STRONG)], [(0.80, WEAK), (0.20, STRONG)], [(0.60, WEAK), (0.30, MID), (0.08, STRONG), (0.02, TOP)]
SORT = (100e2, 230.0)
TS = np.arange(150.0, 321.0, 10.0)
PS = np.array([1, 3, 10, 30, 100, 300, 1000, 3000]) * 100.0
CO2 = 4e-4


def path(p_ref, vmr):
    """Molecules per cm2 of a gas above p_ref, slanted."""
    return D * p_ref / G0 / 28.965e-3 * NA / 1e4 * vmr


def strength(k, u):
    m = k.min()
    return float(m - np.log(np.mean(np.exp(-(k - m) * u))) / u)


def make(hitran, aer, out, part):
    i, n = map(int, part.split("/"))
    gas = {"co2": Gas(hitran, "c", aer)}
    for g, f, iso in (("ch4", "06_CH4", dict.fromkeys("1234", 16.03)), ("n2o", "04_N2O", dict.fromkeys("12345", 44.0))):
        x = Gas(hitran, "h")
        x.gas, x.aer, x.ln = "x", None, read_aer(pathlib.Path(aer) / f, iso=iso, smin=1e-25)
        gas[g] = x
        t = np.arange(100.0, 401.0)
        x.q = np.array([t, partition(g, t)])
    jobs = []
    for lo, hi in OUTER:
        jobs.append(("co2", lo, hi, {"A": C2_}, CO2, 0.0005))
    for lo, hi in INNER:
        jobs.append(("co2", lo, hi, {"A": C3} | ({"B": C4} if lo == 630 else {}), CO2, 0.0005))
    for lo, hi in ONE:
        jobs.append(("co2", lo, hi, {"A": [(1.0, BROAD)]}, CO2, 0.0025))
    jobs += [("n2o", 500, 580, {"A": [(1.0, BROAD)]}, 0.33e-6, 0.0025), ("n2o", 580, 630, {"A": [(1.0, BROAD)]}, 0.33e-6, 0.0025)]
    jobs += [(g, lo, hi, {"A": [(1.0, BROAD)]}, v, 0.0025) for g, v in (("ch4", 1.9e-6), ("n2o", 0.33e-6)) for lo, hi in ((1080, 1250), (1250, 1450))]
    res = []
    for g, lo, hi, var, vmr, d in jobs[i::n]:
        nu = lo + d * (np.arange(int(round((hi - lo) / d))) + 0.5)
        K = {}
        def k(p, t):
            if (p, t) not in K:
                K[p, t] = gas[g].k(nu, t, p)
            return K[p, t]
        order = np.argsort(k(*SORT))
        for name, classes in var.items():
            a = 0.0
            for share, (p0, t0) in classes:
                ix = order[int(round(a * nu.size)):int(round((a + share) * nu.size))]
                a += share
                full = D * 101325.0 / G0 / 28.965e-3 * NA / 1e4 * vmr
                u = full if len(classes) == 1 else path(p0, vmr)
                s = lambda p, t: strength(k(p, t)[ix], u)
                k0 = s(p0, t0)
                y = np.array([np.log(s(p0, t) / k0) for t in TS])
                x = TS - t0
                al, be = np.linalg.lstsq(np.stack([x, x * x], 1), y, rcond=None)[0]
                m = np.log(s(3 * p0, t0) / s(p0 / 3, t0)) / np.log(9.0)
                res.append(dict(gas=g, lo=lo, hi=hi, variant=name, share=share, p_ref=p0, t_ref=t0, u=u, k=k0, m=m, alpha=al, beta=be,
                                err_t=[float(v) for v in np.exp(al * x + be * x * x - y) - 1], err_p=[float((p / p0) ** m * k0 / s(p, t0) - 1) for p in PS]))
                print(g, lo, hi, name, share, "k %.3e m %.3f a %.4f b %.2e" % (k0, m, al, be), flush=True)
        json.dump(res, open(f"{out}.{i}", "w"))


def partition(g, t):
    """Total internal partition sum relative to 296 K, rigid rotor and harmonic oscillator (standard expressions; fundamentals from NIST/Shimanouchi)."""
    vib = {"ch4": [(1306.0, 3), (1534.0, 2), (2917.0, 1), (3019.0, 3)], "n2o": [(588.8, 2), (1284.9, 1), (2223.8, 1)]}[g]
    f = lambda t: t ** (1.5 if g == "ch4" else 1.0) * np.prod([(1 - np.exp(-1.4387769 * v / t)) ** -n for v, n in vib], axis=0)
    return f(t)


def join(out, n):
    r = sum((json.load(open(f"{out}.{i}")) for i in range(int(n))), [])
    r.sort(key=lambda x: (x["gas"], x["variant"], x["lo"], x["p_ref"] * -1))
    json.dump(r, open(out, "w"), indent=1)
    print("gas interval variant share p_ref[hPa] T_ref | k[cm2] m alpha beta | largest error of the T law 150-320 K | error of the p law at", PS / 100)
    for x in r:
        print("%-3s %4d-%4d %s %.2f %3.0f %3.0f | %.3e %.3f %+.4f %+.2e | %.2f | %s" % (x["gas"], x["lo"], x["hi"], x["variant"], x["share"], x["p_ref"] / 100, x["t_ref"], x["k"], x["m"], x["alpha"],
              x["beta"], max(map(abs, x["err_t"])), " ".join("%+.2f" % v for v in x["err_p"])))


def t_ref(p):
    return 230.0 + 18.2 * max(np.log(p / 100e2), 0.0)


def own(k):
    """Strength of a class that is exact at the path where its optical depth is one."""
    m = k.min()
    x = float(np.exp(np.mean(np.log(k))))
    for _ in range(60):
        y = m - np.log(np.mean(np.exp(-(k - m) / x))) * x
        if abs(y / x - 1) < 1e-6:
            break
        x = y
    return y


def spaced(tab, hitran, aer, frozen, out):
    from lbl_ref import PN, Ref
    R = Ref(tab, hitran)
    direct, res = Gas(hitran, "c", aer), [x for x in json.load(open(frozen)) if not (x["gas"] == "co2" and x["hi"] <= 850)]
    for lo, hi in sorted(OUTER + INNER):
        nu = R.nu[2]
        sl = slice(*np.searchsorted(nu, [lo, hi]))
        memo = {}
        def k(p, t):
            if (p, t) not in memo:
                memo[p, t] = (R.lines(2, "c", t, p, 0.0, sl) if p >= PN[0] else direct.k(nu[sl], t, p)).astype(float)
            return memo[p, t]
        ks = k(*SORT)
        load = D * 3e5 / 9.81 / 28.965e-3 * NA / 1e4 * 3.2e-3
        for r in (16, 8, 4):
            n = np.floor(np.log(ks.max() / ks) / np.log(r) * (1 - 1e-12)).astype(int)
            groups = [np.nonzero(n == j)[0] for j in range(n.max() + 1)]
            groups = [g for g in groups if len(g)]
            weak = [g for g in groups if own(ks[g]) * load < 0.3]
            groups = [g for g in groups if own(ks[g]) * load >= 0.3] + ([np.concatenate(weak)] if weak else [])
            for ix in groups:
                f = lambda x: np.log(own(k(np.exp(x), t_ref(np.exp(x)))[ix]) * path(np.exp(x), CO2))
                a, b = np.log(1e2), np.log(1e5)
                if f(a) >= 0:
                    b = a
                elif f(b) <= 0:
                    a = b
                while b - a > 0.01:
                    c = 0.5 * (a + b)
                    a, b = (a, c) if f(c) > 0 else (c, b)
                    memo.pop((np.exp(c), t_ref(np.exp(c))), None)
                p0 = float(np.exp(0.5 * (a + b)))
                t0 = float(t_ref(p0))
                s = lambda p, t: own(k(p, t)[ix])
                k0, x = s(p0, t0), TS - t0
                y = np.array([np.log(s(p0, t) / k0) for t in TS])
                al, be = np.linalg.lstsq(np.stack([x, x * x], 1), y, rcond=None)[0]
                m = np.log(s(3 * p0, t0) / s(p0 / 3, t0)) / np.log(9.0)
                res.append(dict(gas="co2", lo=lo, hi=hi, variant=f"r{r}", share=len(ix) / nu[sl].size, p_ref=p0, t_ref=t0, u=1 / k0, k=k0, m=m, alpha=al, beta=be,
                                err_t=[float(v) for v in np.exp(al * x + be * x * x - y) - 1], err_p=[float((p / p0) ** m * k0 / s(p, t0) - 1) for p in PS]))
                print("%d-%d r%-2d share %.5f p_ref %6.1f hPa T_ref %.0f k %.3e m %.3f a %+.4f b %+.2e | T law %.2f | p law %s" % (lo, hi, r, res[-1]["share"], p0 / 100, t0, k0, m, al, be, max(map(abs, res[-1]["err_t"])),
                      " ".join("%+.2f" % v for v in res[-1]["err_p"])), flush=True)
                memo = {SORT: ks}
    json.dump(res, open(out, "w"), indent=1)
    for r in (16, 8, 4):
        n = len(terms(res, f"r{r}"))
        print(f"r = {r}: {n} terms", [sum(1 for x in res if x["variant"] == f"r{r}" and x["lo"] == lo) for lo, _ in sorted(OUTER + INNER)],
              "cost x%.1f-%.1f on 78 ms, x%.1f-%.1f on 49 ms per step (estimates)" % tuple(1 + (n - 3) * c / b for b in (78, 49) for c in (2.3, 4.5)))


def terms(r, variant):
    """CO2 terms of a variant: list of (lo, hi, share, parameters or None)."""
    out = [(lo, hi, 1.0, None) for lo, hi in REST]
    if variant[0] == "r":
        return out + [(x["lo"], x["hi"], x["share"], x) for x in r if x["gas"] == "co2" and x["variant"] == (variant if x["hi"] <= 850 else "A")]
    for lo, hi in OUTER + INNER + ONE:
        v = "B" if variant == "B" and lo == 630 else "A"
        out += [(lo, hi, x["share"], x) for x in r if x["gas"] == "co2" and x["lo"] == lo and x["variant"] == v]
    return out


def kappa(x, p, t):
    """Strength of a term at p [Pa] and t [K]: by the table (third recipe) or by the scaling law."""
    if "table" in x:
        lp, tt, y = np.array(x["ln_p"]), np.array(x["t"]), np.array(x["table"])
        a, b = np.clip(np.log(p), lp[0], lp[-1]), np.clip(t, tt[0], tt[-1])
        i, j = (np.clip(np.searchsorted(g, v, "right") - 1, 0, len(g) - 2) for g, v in ((lp, a), (tt, b)))
        f, h = (a - lp[i]) / (lp[i + 1] - lp[i]), (b - tt[j]) / (tt[j + 1] - tt[j])
        return np.exp((1 - f) * ((1 - h) * y[i, j] + h * y[i, j + 1]) + f * ((1 - h) * y[i + 1, j] + h * y[i + 1, j + 1]))
    d = np.clip(t, 150, 320) - x["t_ref"]
    return x["k"] * (p / x["p_ref"]) ** x["m"] * np.exp(x["alpha"] * d + x["beta"] * d * d)


class Spectra:
    """Absorption of CO2 in N2 on the 0.0005 cm-1 grid of one interval: the reference's tables, below their lowest pressure the lines."""
    def __init__(self, tab, hitran, aer):
        from lbl_ref import PN, Ref
        self.R, self.pmin, self.gas = Ref(tab, hitran), PN[0], Gas(hitran, "c", aer)

    def __call__(self, lo, hi, p, t, lines=False):
        nu = self.R.nu[2]
        sl = slice(*np.searchsorted(nu, [lo, hi]))
        if lines or p < self.pmin:
            return self.gas.k(nu[sl], t, p).astype(float)
        return self.R.lines(2, "c", t, p, 0.0, sl).astype(float)


def ranked(k, shares):
    """Strengths of the classes with the given shares, strongest first, from the spectrum ranked at its own state."""
    k = np.sort(k)[::-1]
    cut = np.round(np.concatenate([[0.0], np.cumsum(shares)]) * k.size).astype(int)
    assert cut[-1] == k.size and (np.diff(cut) > 0).all()
    return np.array([own(k[a:b]) for a, b in zip(cut, cut[1:])])


def tabulate(tab, hitran, aer, shares, out, halve_p=0, halve_t=0):
    S, src = Spectra(tab, hitran, aer), json.load(open(shares))
    lp = np.linspace(np.log(0.1e2), np.log(3000e2), 19 if int(halve_p) else 10)
    tt = np.linspace(150.0, 320.0, 11 if int(halve_t) else 6)
    res = [x for x in src if not (x["gas"] == "co2" and x["hi"] <= 850)]
    mid = {}
    for lo, hi in sorted(OUTER + INNER):
        cl = {v: [x for x in src if x["gas"] == "co2" and x["variant"] == v and x["lo"] == lo] for v in ("r16", "r8")}
        strengths = lambda p, t: {v: np.log(ranked(k, [x["share"] for x in c])) for k in [S(lo, hi, p, t)] for v, c in cl.items()}
        G = [[strengths(np.exp(a), t) for t in tt] for a in lp]
        new = {v: [dict(gas="co2", lo=lo, hi=hi, variant=v, share=x["share"], ln_p=lp.tolist(), t=tt.tolist(), table=[[float(G[i][j][v][q]) for j in range(len(tt))] for i in range(len(lp))])
                   for q, x in enumerate(c)] for v, c in cl.items()}
        res += new["r16"] + new["r8"]
        pm, tm = 0.5 * (lp[1:] + lp[:-1]), 0.5 * (tt[1:] + tt[:-1])
        for name, ps, ts in (("p", pm, tt), ("T", lp, tm), ("both", pm, tm)):
            for a in ps:
                for t in ts:
                    e = strengths(np.exp(a), t)
                    for v in new:
                        for q, x in enumerate(new[v]):
                            mid.setdefault((name, v), []).append((float(kappa(x, np.exp(a), t) / np.exp(e[v][q]) - 1), lo, q, np.exp(a) / 100, t))
        print(lo, hi, "done", flush=True)
        json.dump(res, open(out, "w"), indent=0)
    for (name, v), e in sorted(mid.items()):
        w = max(e, key=lambda x: abs(x[0]))
        print("interpolation half-way in %-4s %-3s: rms %.1f %%, largest %+.1f %% (interval %d, class %d, %.3g hPa, %.0f K), above 10 %%: %d of %d" % (
            name, v, 100 * np.sqrt(np.mean([x[0] ** 2 for x in e])), 100 * w[0], *w[1:], sum(abs(x[0]) > 0.1 for x in e), len(e)))
    for v in ("r16", "r8"):
        print(v, len(terms(res, v)), "terms")


def selftest(f, tab, hitran, aer):
    r, S = json.load(open(f)), Spectra(tab, hitran, aer)
    for v in ("r16", "r8"):
        for lo, hi in sorted(OUTER + INNER):
            c = [x for x in r if x["variant"] == v and x["lo"] == lo and x["gas"] == "co2"]
            lp, tt = c[0]["ln_p"], c[0]["t"]
            assert abs(sum(x["share"] for x in c) - 1) < 1e-9
            worst = line = 0.0
            for i, j in ((0, 0), (1, len(tt) - 1), (4, 0), (len(lp) // 2, len(tt) // 2), (len(lp) - 1, len(tt) - 1)):  # 0 and 1 lie below the reference's tables
                got = np.array([kappa(x, np.exp(lp[i]), tt[j]) for x in c])
                worst = max(worst, abs(got / ranked(S(lo, hi, np.exp(lp[i]), tt[j]), [x["share"] for x in c]) - 1).max())
                line = max(line, abs(got / ranked(S(lo, hi, np.exp(lp[i]), tt[j], lines=True), [x["share"] for x in c]) - 1).max())
            for x in c:  # outside the grid: the value at the edge
                assert abs(kappa(x, 1.0, 100.0) / np.exp(x["table"][0][0]) - 1) < 1e-9 and abs(kappa(x, 1e7, 400.0) / np.exp(x["table"][-1][-1]) - 1) < 1e-9
            assert worst < 1e-9, worst
            assert line < 0.05, line  # the reference's interpolated tables against the lines themselves: same spectroscopy
            print(v, lo, hi, "grid points equal the computation (%.0e)" % worst, "; against the lines themselves %.2f %%" % (100 * line), flush=True)
    # one gray absorption: every class gets it, and the fluxes are those of one gray interval
    k0 = 3e-22
    got = ranked(np.full(100000, k0), [0.01, 0.09, 0.9])
    assert abs(got / k0 - 1).max() < 1e-12
    mixed = ranked(np.repeat([1e-24, 1e-20, 1e-22], [90000, 1000, 9000]), [0.01, 0.09, 0.9])  # three values in any order: strongest first, each its own
    assert abs(mixed / [1e-20, 1e-22, 1e-24] - 1).max() < 1e-12
    lp, tt = np.linspace(np.log(10.0), np.log(3e5), 10), np.linspace(150, 320, 6)
    one = [(630, 700, s, dict(ln_p=lp, t=tt, table=np.full((10, 6), np.log(x)))) for s, x in zip((0.01, 0.09, 0.9), got)]
    ph, t, ts = np.linspace(0, 1e5, 27), np.linspace(180, 285, 26), 290.0
    up, dn = scheme(one, ph, t, ts, 9.81, 4e-4)
    nu = np.linspace(630, 700, 200)
    B, tau = np.array([np.trapezoid(planck(nu, x), nu) for x in t]), D * k0 * np.diff(ph) / 9.81 / ((1 - 4e-4) * 28.965e-3 + 4e-4 * 44.0095e-3) * NA / 1e4 * 4e-4
    c = np.concatenate([[0], np.cumsum(tau)])
    exact = sum(B[i] * (np.exp(-(c[-1] - c[i + 1])) - np.exp(-(c[-1] - c[i]))) for i in range(26))
    top = np.trapezoid(planck(nu, ts), nu) * np.exp(-c[-1]) + sum(B[i] * (np.exp(-c[i]) - np.exp(-c[i + 1])) for i in range(26))
    assert abs(dn[-1] - exact) < 1e-9 and abs(up[0] - (top + SB * ts**4 - np.trapezoid(planck(nu, ts), nu))) < 1e-9
    print("one gray absorption: exact")


def scheme(ter, ph, t, ts, g, co2):
    """Fluxes of CO2 alone in the form's own way: one temperature per layer, diffusivity 1.66. Returns up, dn."""
    L, p = len(t), 0.5 * (ph[1:] + ph[:-1])
    u = np.diff(ph) / g / ((1 - co2) * 28.965e-3 + co2 * 44.0095e-3) * NA / 1e4 * co2
    up, dn, tot = np.zeros(L + 1), np.zeros(L + 1), 0.0
    memo = {}
    for lo, hi, share, x in ter:
        if (lo, hi) not in memo:
            nu = np.linspace(lo, hi, 200)
            memo[lo, hi] = np.array([np.trapezoid(planck(nu, v), nu) for v in t]), np.trapezoid(planck(nu, ts), nu)
        B, bs = memo[lo, hi][0] * share, memo[lo, hi][1] * share
        tau = np.zeros(L)
        if x is not None and co2 > 0:
            tau = D * u * kappa(x, p, t)
        tr = np.exp(-tau)
        i = 0.0
        for k in range(L):
            i = i * tr[k] + B[k] * (1 - tr[k])
            dn[k + 1] += i
        i = bs
        up[L] += i
        for k in range(L - 1, -1, -1):
            i = i * tr[k] + B[k] * (1 - tr[k])
            up[k] += i
        tot += bs
    return up + SB * ts**4 - tot, dn


GROUPS = [(0, 5), (5, 10), (10, 20), (20, 50), (50, 200), (200, 500), (500, 5000)]


def compare(f, fit, ref):
    r, z = json.load(open(f)), np.load(fit)
    dry = [k for k in range(len(z["ts"])) if z["pw"][k] < 0.01]
    st = lambda v: (np.mean(v), np.sqrt(np.mean(np.square(v))), np.max(np.abs(v))) if len(v) else (0, 0, 0)
    verdict = {}
    for variant in "AB":
        ter = terms(r, variant)
        olr, dn, ft, fp, high, by = [], [], [], [], [], {x: [] for x in GROUPS}
        for k in dry:
            ph, t, ts, g, tr = z["ph"][k], z["t"][k], float(z["ts"][k]), float(z["g"][k]), int(z["trop"][k])
            l = np.load(pathlib.Path(ref) / "fit" / f"{k}.npz")
            p, R, S = 0.5 * (ph[1:] + ph[:-1]) / 100, {}, {}
            for c in (400, 1600):
                R[c], S[c] = l[f"only{c}_iso"], np.array(scheme(ter, ph, t, ts, g, c * 1e-6))
            olr.append(S[400][0, 0] - R[400][0, 0])
            dn.append(S[400][1, -1] - R[400][1, -1])
            F = lambda X, m: ((X[1600][1] - X[1600][0]) - (X[400][1] - X[400][0]))[m] / 2
            ft.append(F(S, 0) - F(R, 0))
            if tr > 0:
                fp.append(F(S, tr) - F(R, tr))
            h = lambda X: g / 1004.64 * np.diff(X[400][1] - X[400][0]) / np.diff(ph) * 86400
            e = h(S) - h(R)
            if (p < 50).sum() >= 3:
                high += list(e[p < 50])
            for a, b in GROUPS:
                by[a, b] += list(zip(e[(p >= a) & (p < b)], h(R)[(p >= a) & (p < b)]))
        verdict[variant] = st(high)[1], st(ft)[1], st(fp)[1]
        print(f"variant {variant}: {sum(1 for x in ter if x[3]) + len(REST)} terms, {len(dry)} columns; mean / rms / largest")
        for n, v in (("OLR 400 ppm [W/m2]", olr), ("down 400 ppm", dn), ("forcing per doubling 400-1600, top", ft), ("the same, tropopause", fp), ("cooling above 50 hPa [K/day]", high)):
            print("  %-36s %+.2f / %.2f / %.2f" % (n, *st(v)))
        for (a, b), v in by.items():
            v = np.array(v)
            print("  cooling %4d-%4d hPa: error %+.3f / %.3f / %.3f, reference mean %+.3f [K/day], %d layers" % (a, b, *st(v[:, 0]), v[:, 1].mean(), len(v)))
    A, B = verdict["A"], verdict["B"]
    take = B[0] <= 0.9 * A[0] and B[1] - A[1] <= 0.1 and B[2] - A[2] <= 0.1
    print("criterion: cooling rms A %.3f B %.3f; forcing rms top A %.3f B %.3f, tropopause A %.3f B %.3f -> variant %s" % (A[0], B[0], A[1], B[1], A[2], B[2], "B" if take else "A"))


def gate(f, fit, ref, variants=None):
    r, z = json.load(open(f)), np.load(fit)
    have = [v for v in ("r16", "r8", "r4") if all(any(x["gas"] == "co2" and x["variant"] == v and x["lo"] == lo for x in r) for lo, _ in OUTER + INNER)]
    variants = variants or ",".join(have)
    assert set(variants.split(",")) <= set(have), "a candidate without strengths in all five CO2 intervals"
    dry = [k for k in range(len(z["ts"])) if z["pw"][k] < 0.01]
    ms, rm = lambda v: float(np.mean(v)), lambda v: float(np.sqrt(np.mean(np.square(v))))
    ok = {}
    for v in variants.split(","):
        ter, T = terms(r, v), []
        for k in dry:
            ph, t, ts, g, tr = z["ph"][k], z["t"][k], float(z["ts"][k]), float(z["g"][k]), int(z["trop"][k])
            l, p, X = np.load(pathlib.Path(ref) / "fit" / f"{k}.npz"), 0.5 * (ph[1:] + ph[:-1]) / 100, {}
            for c in (400, 1600):
                X[c] = np.array(scheme(ter, ph, t, ts, g, c * 1e-6)) - l[f"only{c}_iso"]
            F = lambda m: ((X[1600][1] - X[1600][0]) - (X[400][1] - X[400][0]))[m] / 2
            h = g / 1004.64 * np.diff(X[400][1] - X[400][0]) / np.diff(ph) * 86400
            T.append(dict(k=k, ps=round(ph[-1] / 1e5, 1), earth=abs(ph[-1] - 1e5) < 1 and 230 <= ts <= 300, top=F(0), trop=F(tr) if tr > 0 else None, p=p, h=h, tt=t[0],
                          olr=X[400][0][0], dn=X[400][1][-1]))
        tp = lambda q: [x["trop"] for x in T if x["trop"] is not None and q(x)]
        lines = [("tropopause mean, all", ms(tp(lambda x: 1)), 0.3)] + [(f"tropopause mean, {q} bar", ms(tp(lambda x: x["ps"] == q)), 0.4) for q in (0.3, 1.0, 3.0)]
        lines += [("tropopause mean, Earth-like (%d)" % len(tp(lambda x: x["earth"])), ms(tp(lambda x: x["earth"])), 0.5), ("tropopause rms", rm(tp(lambda x: 1)), 0.7),
                  ("top mean", ms([x["top"] for x in T]), 0.3), ("top rms", rm([x["top"] for x in T]), 0.7)]
        cold = []
        for n, S in (("Earth-like", [x for x in T if x["earth"]]), ("all", T)):
            w = lambda a, b: np.concatenate([x["h"][(x["p"] >= a) & (x["p"] < b)] for x in S if (x["p"] < 50).sum() >= 3])
            c = [(f"cooling > 50 hPa rms, {n} ({len(S)})", rm(w(0, 50)), 0.5)] + [(f"cooling {a}-{b} hPa mean, {n}", ms(w(a, b)), 0.5) for a, b in GROUPS[:4]]
            lines += c
            cold += c if n == "all" else []
        ok[v] = [n for n, x, m in lines if abs(x) > m]
        print(f"--- {v}: {len(ter)} terms")
        for n, x, m in lines:
            print("  %-44s %+.2f  limit %.1f  %s" % (n, x, m, "ok" if abs(x) <= m else "MISS"))
        print("  reported: OLR %+.2f / %.2f, down %+.2f / %.2f (mean / rms)" % (ms([x["olr"] for x in T]), rm([x["olr"] for x in T]), ms([x["dn"] for x in T]), rm([x["dn"] for x in T])))
        e = [(x["h"][x["p"] < 50] ** 2, x["tt"]) for x in T]
        print("  share of the summed squared cooling error above 50 hPa from columns above 280 K at the top layer: %.0f %% (%d columns)" % (100 * sum(a.sum() for a, t in e if t >= 280) / sum(a.sum() for a, t in e), sum(t >= 280 for a, t in e)))
        if not ok[v] and len(ter) <= 36:
            print(f"GATE MET with the fewest terms: {v}")
            ok["taken"] = v
        elif all(n in [c[0] for c in cold] for n in ok[v]):
            print("  misses ONLY the cooling over all columns: not passed")
        if len(ter) > 36:
            print("  more than 36 terms: not admissible")
    if not any(k == "taken" for k in ok):
        print("NO CANDIDATE MEETS THE GATE")


if __name__ == "__main__":
    {"make": make, "join": join, "compare": compare, "spaced": spaced, "gate": gate, "tabulate": tabulate, "selftest": selftest}[sys.argv[1]](*sys.argv[2:])
