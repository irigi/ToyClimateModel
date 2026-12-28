#!/usr/bin/env python3
"""Strength tables of the last longwave attempt (candidates B1, B2, docs/plans/longwave-ozone.md, section 2) down to 116 K. SPECTRA ALONE, no column.

    PY tools/lw_b_tables.py interval TAB LO WORK     one interval (lower end LO), written to WORK/LO.json; `all` in place of LO: all that are missing
    PY tools/lw_b_tables.py join WORK                tools/lw_strengths_fullB1.json, ..B2.json, and ..54x.json (the 54 terms' layout with the two cold temperatures)
    PY tools/lw_b_tables.py look                     the three files against plain faults: sign, unit, sum of the weights, order of the classes, steps in temperature
    PY tools/lw_b_tables.py between TAB              CO2 strengths half-way between the cold temperatures against direct computation

TAB: tables of tools/lbl_ref.py; $LWFIX_AER: the AER line files. Cuts from lw_b_cuts.json, nothing chosen here. Spectra, weights and kinds of average
are those of the 54 terms (lw_vapour_full.py, lw_strengths.py). CO2 in 500-850: the reference's tables from 130 K up, the lines themselves below; the
line coupling is given from 200 K up (AER) and is continued on a straight line below, in the reference as here.
Values of the 54 terms at 150 K and above are taken over where the layout did not change, after a check of three states by interval."""
import json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lw_vapour_full as v
from lbl_ref import planck
from lw_fewband import BANDS
from lw_strengths import Spectra, kappa, ranked
from lw_variants import AER, FIX, bounds, gas, grid

COLD = np.array([116.0, 133.0])
T = np.concatenate([COLD, v.TT])
CUTS = {(x["lo"], x["hi"]): x for x in json.load(open(HERE / "lw_b_cuts.json"))["cuts"]}
WINDOW = [b for b, (lo, _) in enumerate(BANDS) if 850 <= lo < 1250]
SPLIT = [b for b, (lo, _) in enumerate(BANDS) if lo in (500, 760)]
CHECK = ((2, 0), (10, 5), (16, 9))  # (pressure, temperature) of the frozen table computed once more


def of54(b, gas="h2o"):
    return [x for x in FULL54 if (x["lo"], x["hi"]) == BANDS[b] and x["gas"] == gas and (gas == "h2o" or x["variant"] == "r8")]


FULL54 = json.load(open(HERE / "lw_strengths_full54.json"))


class Source(v.Vapour):
    """The vapour's spectra; CO2 of 500-850 from the lines where the reference's tables end."""
    def __init__(self, tab):
        super().__init__(None, FIX / "hitran")
        self.co2 = Spectra(tab, FIX / "hitran", AER)

    def carbon(self, b, p, t):
        return self.co2(*BANDS[b], p, t, lines=t < 130.0)


def layouts(b):
    """name -> (shares of the CO2 classes, vapour cuts of each class), for an interval of 500-850."""
    s, cut = [x["share"] for x in v.co2_classes(b)], of54(b)[0]["cuts"]
    big = int(np.argmax(s))
    out = {"54": (s, [cut if i == big else [] for i in range(len(s))])}
    if b in SPLIT:
        c = CUTS[BANDS[b]]
        assert big == c["largest_class"] == len(s) - 1 and abs(s[big] - c["share"]) < 1e-9
        f = c["cut_of_largest"]
        out["B"] = ([*s[:-1], s[-1] * f, s[-1] * (1 - f)], [[]] * (len(s) - 1) + [cut, cut])
    return out


def inside(V, b, p, t, lays):
    """ln strengths at one state for several layouts: CO2 classes; vapour terms at vapour share 0 and XS."""
    kc = V.carbon(b, p, t)
    o, kv, out = np.argsort(-kc, kind="stable"), [V.lines(V.grid(b), p, t, x) for x in (0.0, v.XS)], {}
    for name, (shares, cuts) in lays.items():
        c = np.round(np.concatenate([[0.0], np.cumsum(shares)]) * kc.size).astype(int)
        assert c[-1] == kc.size and (np.diff(c) > 0).all()
        vap = []
        for k in kv:
            row = []
            for a, e, cut in zip(c, c[1:], cuts):
                y = k[o[a:e]]
                r, i = v.places(y, np.ones(y.size), [0.0, *cut, 1.0])
                row += [v.own(y[r[m:n]], np.ones(n - m)) for m, n in zip(i, i[1:])]
            vap.append(np.log(row))
        out[name] = np.log(ranked(kc, shares)), np.array(vap)
    return out


def window_strengths(G, nu, cut, p, t):
    k, w, ix = np.maximum(G.k(nu, t, p, 0.0).astype(float), 1e-40), planck(nu, v.TW), bounds(cut, nu.size)
    o = np.argsort(-k)
    return [v.own(k[o[m:n]], w[o[m:n]]) for m, n in zip(ix, ix[1:])]


def window_co2(G, lo, hi, cut):
    """CO2 classes of an interval of 850-1250: strength at the state's own ranking, share of the Planck function by temperature (as in lw_variants.co2_table)."""
    nu, e = grid(lo, hi), [0.0, *cut, 1.0]
    ix = bounds(cut, nu.size)
    tab = np.moveaxis(np.log([[window_strengths(G, nu, cut, float(np.exp(a)), t) for t in T] for a in v.LP]), 2, 0)
    em = np.zeros((len(ix) - 1, len(T)))
    for j, t in enumerate(T):
        B, o = planck(nu, t), np.argsort(-np.maximum(G.k(nu, t, v.PC, 0.0).astype(float), 1e-40))
        em[:, j] = [B[o[m:n]].sum() / B.sum() for m, n in zip(ix, ix[1:])]
    return [dict(gas="co2", variant="b", lo=lo, hi=hi, cls=n, share=e[n + 1] - e[n], emission=em[n].tolist(), ln_p=v.LP.tolist(), t=T.tolist(), table=x.tolist()) for n, x in enumerate(tab)]


def smooth(V, b, cuts):
    """Emission, ln self, ln foreign of an interval's vapour classes at the temperatures T, by the 54 terms' own routine."""
    keep, v.TT = v.TT, T
    try:
        return [np.array(x) for x in v.smooth(V, b, cuts, "mean")]
    finally:
        v.TT = keep


def entry(b, cls, co2, cuts, tab, em, s, f):
    return dict(gas="h2o", full=True, lo=BANDS[b][0], hi=BANDS[b][1], cls=cls, co2=co2, cuts=cuts, kind="mean", ln_p=v.LP.tolist(), t=T.tolist(),
                table=tab[0].tolist(), table_self=tab[1].tolist(), emission=np.asarray(em).tolist(), ln_self=s.tolist(), ln_foreign=f.tolist())


def same(new, old, what):
    d = float(np.max(np.abs(np.asarray(new) - np.asarray(old))))
    assert d < 1e-6, (what, d)


def interval_inside(V, b):
    P, lays, out = np.exp(v.LP), layouts(b), {}
    K = {n: np.full((2, sum(len(c) + 1 for c in y[1]), len(P), len(T)), np.nan) for n, y in lays.items()}
    C = {n: np.full((len(y[0]), len(P), len(T)), np.nan) for n, y in lays.items()}
    K["54"][..., 2:], C["54"][..., 2:] = [[x[k] for x in of54(b)] for k in ("table", "table_self")], [x["table"] for x in of54(b, "co2")]
    for i, j in CHECK:
        c, h = inside(V, b, P[i], v.TT[j], {"54": lays["54"]})["54"]
        same(c, C["54"][:, i, 2 + j], "CO2"), same(h, K["54"][:, :, i, 2 + j], "vapour")
    for i, p in enumerate(P):
        for j, t in enumerate(T):
            want = {n: y for n, y in lays.items() if n != "54" or j < 2}
            for n, (c, h) in (inside(V, b, p, t, want) if want else {}).items():
                C[n][:, i, j], K[n][:, :, i, j] = c, h
    _, s, f = smooth(V, b, of54(b)[0]["cuts"])
    assert (np.ptp(s, 0) == 0).all() and (np.ptp(f, 0) == 0).all()  # one continuum for all classes of an interval here
    same(s[0][2:], of54(b)[0]["ln_self"], "self"), same(f[0][2:], of54(b)[0]["ln_foreign"], "foreign")
    for name, (shares, cuts) in lays.items():
        res = []
        for q, (share, cut) in enumerate(zip(shares, cuts)):
            e = [0.0, *cut, 1.0]
            for u, w in zip(e, e[1:]):
                res.append(entry(b, len(res), q, cut, K[name][:, len(res)], np.full(len(T), share * (w - u)), s[0], f[0]))
        assert len(res) == K[name].shape[1]
        out[name] = res + [dict(gas="co2", variant="b", lo=BANDS[b][0], hi=BANDS[b][1], cls=q, share=x, emission=[x] * len(T), ln_p=v.LP.tolist(), t=T.tolist(), table=C[name][q].tolist()) for q, x in enumerate(shares)]
    return out


def interval_outside(V, b):
    P, old, out = np.exp(v.LP), of54(b), {}
    lays = {"54": old[0]["cuts"]}
    if b in WINDOW:
        assert CUTS[BANDS[b]]["vapour_B2"] == lays["54"]
        if CUTS[BANDS[b]]["vapour_B1"] != lays["54"]:
            lays["B1"] = CUTS[BANDS[b]]["vapour_B1"]
    both = lambda cut, p, t: np.array([np.log(v.strengths(V, b, cut, p, t, x)) for x in (0.0, v.XS)])
    for name, cut in lays.items():
        K = np.full((2, len(cut) + 1, len(P), len(T)), np.nan)
        if name == "54":
            K[..., 2:] = [[x[k] for x in old] for k in ("table", "table_self")]
            for i, j in CHECK:
                same(both(cut, P[i], v.TT[j]), K[:, :, i, 2 + j], "vapour")
        for i, p in enumerate(P):
            for j, t in enumerate(T):
                if name != "54" or j < 2:
                    K[:, :, i, j] = both(cut, p, t)
        em, s, f = smooth(V, b, cut)
        if name == "54":
            for x, n in ((em, "emission"), (s, "ln_self"), (f, "ln_foreign")):
                same(x[:, 2:], [y[n] for y in old], n)
        out[name] = [entry(b, n, 0, cut, K[:, n], em[n], s[n], f[n]) for n in range(len(cut) + 1)]
    if b in WINDOW:
        out["co2"] = window_co2(gas(), *BANDS[b], CUTS[BANDS[b]]["co2"])
    return out


def make(tab, lo, work):
    work = pathlib.Path(work)
    work.mkdir(parents=True, exist_ok=True)
    V = Source(tab)
    for b in range(14) if lo == "all" else [next(b for b, x in enumerate(BANDS) if x[0] == int(lo))]:
        f = work / f"{BANDS[b][0]}.json"
        if not f.exists():
            json.dump((interval_inside if b in v.INSIDE else interval_outside)(V, b), open(f.with_suffix(".part"), "w"))
            f.with_suffix(".part").rename(f)
            print("%d-%d done; the 54 terms' values repeated at three states" % BANDS[b], flush=True)


def join(work):
    W = [json.load(open(pathlib.Path(work) / f"{lo}.json")) for lo, _ in BANDS]
    trace = [x for x in FULL54 if x["gas"] in ("ch4", "n2o")]
    for name, want in (("54x", 54), ("B1", 75), ("B2", 69)):
        co2, wet = [], []
        for b, w in enumerate(W):
            u = w["54"] if name == "54x" else w["B"] if "B" in w else w["B1"] if name == "B1" and "B1" in w else w["54"]
            carbon = [x for x in u if x["gas"] == "co2"]
            if b in WINDOW:  # the 54 terms keep their one CO2 class there, a scaling law
                carbon = [x for x in FULL54 if x["gas"] == "co2" and x["variant"] == "A" and (x["lo"], x["hi"]) == BANDS[b]] if name == "54x" else w["co2"]
            co2 += carbon
            for x in (y for y in u if y["gas"] == "h2o"):  # window: CO2 classes and vapour classes as if independent, every pair is a term
                wet += [x | dict(co2=q) for q in range(len(carbon))] if b in WINDOW else [x]
        assert len(wet) == want, (name, len(wet))
        json.dump(trace + co2 + wet, open(HERE / f"lw_strengths_full{name}.json", "w"))
        json.dump(dict(note="docs/plans/longwave-ozone.md, section 2: no fitted constant; the nine numbers are not used", strengths=f"lw_strengths_full{name}.json", constants={k: 0.0 for k in v.NAMES}),
                  open(HERE / f"lw_vapour_full{name}.json", "w"), indent=1)
        print("written", name, len(wet), "terms")


def look():
    """Plain faults only. No flux, no heating, no column."""
    for name in ("54x", "B1", "B2"):
        r = json.load(open(HERE / f"lw_strengths_full{name}.json"))
        print(name)
        for b, band in enumerate(BANDS):
            c, h = ([x for x in r if x["gas"] == g and (x["lo"], x["hi"]) == band] for g in ("co2", "h2o"))
            table = bool(c) and "table" in c[0]
            assert len({(x["cls"], x["co2"]) for x in h}) == len(h), "a term twice"
            assert {x["co2"] for x in h} == set(range(max(len(c), 1)))
            split = table and b in WINDOW  # there the vapour's weight and the CO2's are factors; in 500-850 the vapour's weight holds the CO2 class' share
            em = np.array([np.array(x["emission"]) * (c[x["co2"]]["emission"] if split else 1.0) for x in h])
            assert abs(em.sum(0) - 1).max() < 1e-9 and (em > 0).all(), "sum of the weights"
            if table:
                assert abs(sum(np.array(x["emission"]) for x in c) - 1).max() < 1e-9
                if not split:
                    assert all(abs(sum(np.array(x["emission"]) for x in h if x["co2"] == q) - y["share"]).max() < 1e-9 for q, y in enumerate(c))
            for x in h + (c if table else []):
                assert x["t"] == T.tolist() and x["ln_p"] == v.LP.tolist()
                for k in ("table", "table_self") if x["gas"] == "h2o" else ("table",):
                    y = np.array(x[k])
                    assert y.shape == (len(v.LP), len(T)) and np.isfinite(y).all() and np.log(1e-40) <= y.min() and y.max() < np.log(1e-15), (band, x["gas"], k, y.min(), y.max())
            step = lambda y: "largest step of ln k: 116-133 K %.2f, 133-150 K %.2f, 150-167 K %.2f" % tuple(abs(np.diff(y, axis=2)[..., j]).max() for j in range(3))
            if table:
                y = np.array([x["table"] for x in c])
                assert (np.diff(y, axis=0) < 0).all(), "CO2 classes not in order"
                print("  %4d-%-4d CO2    %2d classes, ln k %.1f to %.1f |" % (*band, len(c), y.min(), y.max()), step(y))
            y = np.array([x["table"] for x in h])
            print("  %4d-%-4d vapour %2d terms,   ln k %.1f to %.1f |" % (*band, len(h), y.min(), y.max()), step(y))


def between(tab):
    V, G, r = Source(tab), gas(), json.load(open(HERE / "lw_strengths_fullB1.json"))
    for b in (4, 5, 6, 9):
        c = [x for x in r if x["gas"] == "co2" and (x["lo"], x["hi"]) == BANDS[b]]
        for t in (124.5, 137.0, 141.5):
            for p in (100.0, 1000.0, 5000.0):
                k = np.exp(np.log(ranked(V.carbon(b, p, t), [x["share"] for x in c]))) if b in v.INSIDE else window_strengths(G, grid(*BANDS[b]), CUTS[BANDS[b]]["co2"], p, t)
                print("  %4d-%-4d %5.1f K %3.0f hPa: table less direct, %%:" % (*BANDS[b], t, p / 100), " ".join("%+.1f" % (100 * (kappa(x, p, t) / y - 1)) for x, y in zip(c, k)), flush=True)


if __name__ == "__main__":
    what, a = sys.argv[1], sys.argv[2:]
    {"interval": make, "join": join, "look": look, "between": between}[what](*a)
