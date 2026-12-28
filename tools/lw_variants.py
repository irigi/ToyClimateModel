#!/usr/bin/env python3
"""Trial changes of the 54-term longwave, one at a time, read on SEEN columns (docs/plans/longwave-ozone.md, section 1). No verdict, no fit.

    PY tools/lw_variants.py cuts                          CO2 classes of 850-1250 from spectra alone (no column); writes out/lwo/cuts.json
    PY tools/lw_variants.py rows ANGLES SPLIT             all practice rows
    PY tools/lw_variants.py intervals ANGLES SPLIT MEAN   errors of the moist seen columns and of the CO2 doublings by interval
    PY tools/lw_variants.py dry SPLIT                     errors of the dry seen columns by interval
    PY tools/lw_variants.py thin                          cooling above 50 hPa on the 104 design columns, by column and group, 54 and 64 terms

PY = .rrtmg/bin/python of the main folder; $TOYCLIM_BIN = the program with today's scheme (rows, thin).
ANGLES: D (one slant, 1.66), ir2 (two angles), gl4 (four). SPLIT, CO2 strengths in each interval of 850-1250: 1; 2, 3 (cuts of `cuts`);
hand2 (strongest 20 % apart), hand2_hitran (the same with
HITRAN lines, without line coupling and CO2 continuum: another line model, not only another continuum). With "p" at the end (2p, 3p, hand2p,
hand2_hitranp) a class emits by its share of the points, as on 28 December 2026; without it by its share of the Planck function, by temperature. MEAN: 0, or intervals by lower end, e.g. 850,980,1080: there
the vapour classes take their plain mean strength in place of the one at optical depth one.
The unseen folder is not opened. The cuts of the coming attempt (lw_b_cuts.json) are not known to this tool."""
import itertools, json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lw_vapour_full as v
from lbl_ref import Gas, planck
from lw_fewband import BANDS, D, cooling
from lw_strengths import kappa

FIX, OUT = HERE.parent / "out/lwfix", HERE.parent / "out/lwo"
AER = pathlib.Path(__import__("os").environ.get("LWFIX_AER", FIX / "aer"))
IV = [(850, 980), (980, 1080), (1080, 1250)]
CUTS = (0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8)
STATES = ((900e2, 290.0), (500e2, 260.0), (150e2, 215.0))
PATHS = 8.6e21 * D * np.array([0.25, 0.5, 1, 2, 4, 8, 16])  # CO2 [molecules cm-2] of a 1 bar column at 400 ppm = 8.6e21, slanted
SPLITS, ANGLES = ("2", "3", "hand2", "hand2_hitran"), ("D", "ir2", "gl4")


def gas(aer=True):
    """CO2 lines: the AER file with coupling and continuum, or plain HITRAN lines."""
    return Gas(FIX / "hitran", "c", AER if aer else None)


def grid(lo, hi):
    return np.arange(lo + 0.00125, hi, 0.0025)


def bounds(shares, n):
    """Index where each cumulative share of the points is reached."""
    return [int(round(x * n)) for x in (0.0, *shares, 1.0)]


def split_error(spectra, weight, flux, cut):
    """Error of the transmission [W m-2]: (states, paths), classes cut at the cumulative shares `cut` of the points, strongest first."""
    err = []
    for k in spectra:
        o, ix = np.argsort(-k), bounds(cut, k.size)
        true = np.array([(weight * np.exp(-k * u)).sum() for u in PATHS])
        got = sum(weight[o[a:b]].sum() * np.exp(-v.own(k[o[a:b]], weight[o[a:b]]) * PATHS) for a, b in zip(ix, ix[1:]))
        err.append((got - true) * flux)
    return np.array(err)


def cuts():
    G, out = gas(), {}
    for lo, hi in IV:
        nu, x = grid(lo, hi), np.linspace(lo, hi, 400)
        w = planck(nu, v.TW)
        w, flux = w / w.sum(), np.trapezoid(planck(x, v.TW), x)
        sp = [np.maximum(G.k(nu, t, p, 0.0).astype(float), 1e-40) for p, t in STATES]
        for n in (1, 2, 3):
            e = {c: split_error(sp, w, flux, c) for c in itertools.combinations(CUTS, n - 1)}
            c = min(e, key=lambda c: (e[c] ** 2).mean())
            out[f"{lo}_{n}"] = c
            print(lo, n, "classes: rms %.3f W/m2" % np.sqrt((e[c] ** 2).mean()), "cuts", c, "error at 900 hPa by path", np.round(e[c][0], 2), flush=True)
    OUT.mkdir(exist_ok=True)
    json.dump(out, open(OUT / "cuts.json", "w"))


def co2_table(split):
    """Strengths of the CO2 classes in IV; computed once and kept in out/lwo."""
    f, hand = OUT / f"co2_{split}.json", split.startswith("hand2")
    c = None if hand else json.load(open(OUT / "cuts.json"))
    made = [split, str(AER), {} if hand else {k: x for k, x in c.items() if k.endswith("_" + split)}]
    if f.exists() and json.load(open(f)).get("made") == made:
        return json.load(open(f))["classes"]
    G, out = gas(split != "hand2_hitran"), []
    for lo, hi in IV:
        nu, e = grid(lo, hi), [0.2] if hand else c[f"{lo}_{split}"]
        w, ix, e = np.ones(nu.size) if hand else planck(nu, v.TW), bounds(e, nu.size), [0.0, *e, 1.0]
        tab = np.zeros((len(ix) - 1, len(v.LP), len(v.TT)))
        for i, a in enumerate(v.LP):
            for j, t in enumerate(v.TT):
                k = np.maximum(G.k(nu, t, float(np.exp(a)), 0.0).astype(float), 1e-40)
                o = np.argsort(-k)
                tab[:, i, j] = np.log([v.own(k[o[p:q]], w[o[p:q]]) for p, q in zip(ix, ix[1:])])
        o = [np.argsort(-np.maximum(G.k(nu, t, v.PC, 0.0).astype(float), 1e-40)) for t in v.TT]
        em = [[float(planck(nu, t)[r[p:q]].sum() / planck(nu, t).sum()) for t, r in zip(v.TT, o)] for p, q in zip(ix, ix[1:])]
        out += [dict(lo=lo, hi=hi, share=e[n + 1] - e[n], emission=em[n], ln_p=v.LP.tolist(), t=v.TT.tolist(), table=x.tolist()) for n, x in enumerate(tab)]
    OUT.mkdir(exist_ok=True)
    json.dump(dict(made=made, classes=out), open(f, "w"))
    return out


def mean_table():
    """Plain mean line strength of the vapour classes of the 54 terms: interval -> (vapour share 0 and XS, pressure, temperature, class)."""
    f = OUT / "vapour_mean.json"
    if f.exists():
        return json.load(open(f))
    V, r, out = v.Vapour(None, FIX / "hitran"), json.load(open(HERE / "lw_strengths_full54.json")), {}
    for b, (lo, _) in enumerate(BANDS):
        if lo not in (850, 980, 1080):
            continue
        nu = V.grid(b, 4)
        w, cut = planck(nu, v.TW), [0.0, *next(y for y in r if y["gas"] == "h2o" and y["lo"] == lo)["cuts"], 1.0]
        def line(p, t, x):
            k = V.lines(nu, p, t, x)
            o, c = v.places(k, w, cut)
            return [float(np.log(v.average(k[o[a:e]], w[o[a:e]], "mean"))) for a, e in zip(c, c[1:])]
        out[str(lo)] = [[[line(float(np.exp(a)), float(t), x) for t in v.TT] for a in v.LP] for x in (0.0, v.XS)]
    OUT.mkdir(exist_ok=True)
    json.dump(out, open(f, "w"))
    return out


class Variant(v.Full):
    """The 54-term form with one or more trial changes; the class attributes are set by `use`."""
    angles, co2, points, mean = "D", None, False, {}

    def __init__(self, ph, t, q, ts, g, strengths):
        super().__init__(ph, t, q, ts, g, strengths)
        new, seen = [], {}
        for x in self.vapour:
            band = BANDS[x[0]]
            c = seen[band] = seen.get(band, -1) + 1  # number of the vapour class; one CO2 class only in IV
            if str(band[0]) in self.mean:
                a = np.array(self.mean[str(band[0])])[..., c]
                y = next(y for y in self.layout if (y["lo"], y["hi"], y["cls"]) == (*band, c))
                x = (*x[:2], *(np.log(kappa(y | dict(table=a[i].tolist()), self.p, self.t)) for i in (0, 1)), *x[4:])
            if self.co2 and band in IV:
                part = lambda k, t: k["share"] if self.points else np.interp(np.clip(t, v.TT[0], v.TT[-1]), v.TT, k["emission"])
                new += [(x[0], kappa(k, self.p, self.t), *x[2:6], x[6] * part(k, self.t), x[7] * part(k, self.ts)) for k in self.co2 if (k["lo"], k["hi"]) == band]
            else:
                new.append(x)
        self.vapour = new

    def sweep(self, tau, idx, F, Fs, ends=False):
        if self.angles == "D":
            return super().sweep(tau, idx, F, Fs, ends)
        if self.angles == "ir2":  # Hogan 2023, doi:10.1002/qj.4598, Table 1, Optimized-IR, N = 2
            mu, w = np.array([0.1828926897, 4 * 0.1828926897]), (0.1352478522, 0.8647521478)
        else:
            x, a = np.polynomial.legendre.leggauss(4)
            mu, w = 0.5 * (x + 1), 0.5 * a * (x + 1)
        r = [super(Variant, self).sweep(tau / D / m, idx, F, Fs, ends) for m in mu]
        return tuple(sum(a * y[i] for a, y in zip(w, r)) for i in (0, 1)) if ends else sum(a * y for a, y in zip(w, r))


def use(angles="D", split="1", mean="0"):
    name = split.removesuffix("p")
    assert angles in ANGLES and (split == "1" or name in SPLITS), "unknown variant"
    want = [] if mean == "0" else mean.split(",")
    assert set(want) <= {"850", "980", "1080"}
    Variant.angles, Variant.co2 = angles, None if split == "1" else co2_table(name)
    Variant.points = split.endswith("p")
    Variant.mean = {k: x for k, x in (mean_table().items() if want else ()) if k in want}
    print("variant:", angles, "| CO2 strengths in 850-1250:", split, "| vapour by plain mean:", mean)


def of(y, strengths="lw_strengths_full54.json"):
    return Variant(y["ph"], y["t"], y["q"], y["ts"], y["g"], strengths)


def seen():
    import lw_practice as lp
    z, _, m = lp.seen()
    f = [lp.FIX / f"ref/{s}/{k}.npz" for s, k in zip(z["set"], z["index"])]
    return z, m, lambda name, k: np.stack([np.load(f[i])[name + "_bands"] for i in k]), lambda k: {a: x[k] for a, x in z.items()}


def intervals():
    from lw_practice import BINS
    z, m, ref, sub = seen()
    k = np.nonzero(m & (z["pw"] >= 3))[0]
    y = sub(k)
    d, e = of(y).intervals(4e-4) - ref("c400", k), y["set"] == "earth"
    print("  intervals", BANDS)
    for lo, hi in BINS:
        b = e & (y["pw"] >= lo) & (y["pw"] < hi)
        print("  %5d down %+.2f" % (lo, d[b, 1].sum(1).mean()), d[b, 1].mean(0), " OLR %+.2f" % d[b, 0].sum(1).mean(), d[b, 0].mean(0))
    print("  earth rms OLR %.2f down %.2f; held %.2f %.2f" % tuple(np.sqrt((d[a, i].sum(1) ** 2).mean()) for a in (e, ~e) for i in (0, 1)))
    k = np.nonzero(m & (z["ts"] > 295) & (z["pw"] > 30))[0]
    f = of(sub(k))
    for c in (800, 1600):
        x = (f.intervals(c * 1e-6) - f.intervals(2 * c * 1e-6) - ref(f"c{c}", k) + ref(f"c{2 * c}", k))[:, 0]
        print("  E", c, "%+.3f" % x.sum(1).mean(), x.mean(0))


def dry():
    z, m, ref, sub = seen()
    k = np.nonzero(m & (z["pw"] < 0.05))[0]
    y = sub(k)
    for c in (400, 1600):
        d = of(y).intervals(c * 1e-6) - ref(f"c{c}", k)
        print("CO2", c, len(k), "columns; mean by interval OLR", d[:, 0].mean(0), "down", d[:, 1].mean(0))
        for i in np.argsort(-abs(d[:, 1].sum(1)))[:4]:
            print("  col", y["set"][i], y["index"][i], "ps %.2f ts %.0f" % (y["ph"][i, -1] / 1e5, y["ts"][i]), "OLR %+.1f" % d[i, 0].sum(), d[i, 0], "down %+.1f" % d[i, 1].sum(), d[i, 1])


def thin():
    import lw_judge as j
    z, R = j.load(FIX / "columns/fit.npz", FIX / "ref/fit", "fit")
    p = 0.5 * (z["ph"][:, 1:] + z["ph"][:, :-1]) / 100
    q = 1e6 * np.where(p < 50, z["q"], 0).max(1)
    for n in (54, 64):
        F = of(z, f"lw_strengths_full{n}.json").fluxes(None, 4e-4)
        e, high, top = cooling(F - R["c400_iso"], z["ph"], z["g"]), p < 50, p < 5
        ss = np.where(high, e**2, 0).sum(1)
        print(n, "terms, 104 columns: rms %.3f, 0-5 hPa mean %+.3f" % (np.sqrt(ss.sum() / high.sum()), e[top].mean()))
        for i in np.argsort(-ss)[:6]:
            print("  col %3d share %.2f ps %.2f ts %.0f vapour above 50 hPa %.0f mg/kg" % (i, ss[i] / ss.sum(), z["ph"][i, -1] / 1e5, z["ts"][i], q[i]), "error", e[i][:4])
        for lab, b in (("dry", z["pw"] < 0.01), ("< 8 mg/kg", (z["pw"] >= 0.01) & (q < 8)), ("8-120", (q >= 8) & (q < 120)), ("> 120", q >= 120)):
            print("  %-10s %3d columns rms %.3f 0-5 hPa mean %+.3f" % (lab, b.sum(), np.sqrt((e[high & b[:, None]] ** 2).mean()), e[top & b[:, None]].mean()))


def rows():
    import lw_practice as lp
    v.Full = Variant  # the practice tool builds its form through lw_vapour_full
    lp.rows(lp.FIX / "spread.json", HERE / "lw_vapour_full54.json", co2_frozen=Variant.co2 is None and Variant.angles == "D")


if __name__ == "__main__":
    np.set_printoptions(linewidth=220, precision=2, suppress=True)
    what, a = sys.argv[1], sys.argv[2:]
    if what == "rows":
        use(*a[:2]), rows()
    elif what == "intervals":
        use(*a[:3]), intervals()
    elif what == "dry":
        np.set_printoptions(linewidth=220, precision=1, suppress=True)
        use("D", a[0]), dry()
    else:
        {"cuts": cuts, "thin": thin}[what]()
