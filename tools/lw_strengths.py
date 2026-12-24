"""Computed absorption strengths of the few-band longwave (docs/plans/lw-dry-repair.md, 10.1 and 10.2). Nothing here is fitted to a flux.

    .rrtmg/bin/python tools/lw_strengths.py make HITRAN AER OUT.json i/n     spectra and strengths (parts); then
    .rrtmg/bin/python tools/lw_strengths.py join OUT.json n                   one file, with the errors of the scaling laws
    .rrtmg/bin/python tools/lw_strengths.py compare OUT.json FIT.npz REF_DIR  the one comparison before fit round 1 (CO2 alone, dry columns)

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


def terms(r, variant):
    """CO2 terms of a variant: list of (lo, hi, share, parameters or None)."""
    out = [(lo, hi, 1.0, None) for lo, hi in REST]
    for lo, hi in OUTER + INNER + ONE:
        v = "B" if variant == "B" and lo == 630 else "A"
        out += [(lo, hi, x["share"], x) for x in r if x["gas"] == "co2" and x["lo"] == lo and x["variant"] == v]
    return out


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
            y = np.clip(t, 150, 320) - x["t_ref"]
            tau = D * u * x["k"] * (p / x["p_ref"]) ** x["m"] * np.exp(x["alpha"] * y + x["beta"] * y * y)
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
            print("  heating %4d-%4d hPa: error %+.3f / %.3f / %.3f, reference mean %+.3f [K/day], %d layers" % (a, b, *st(v[:, 0]), v[:, 1].mean(), len(v)))
    A, B = verdict["A"], verdict["B"]
    take = B[0] <= 0.9 * A[0] and B[1] - A[1] <= 0.1 and B[2] - A[2] <= 0.1
    print("criterion: cooling rms A %.3f B %.3f; forcing rms top A %.3f B %.3f, tropopause A %.3f B %.3f -> variant %s" % (A[0], B[0], A[1], B[1], A[2], B[2], "B" if take else "A"))


if __name__ == "__main__":
    {"make": make, "join": join, "compare": compare}[sys.argv[1]](*sys.argv[2:])
