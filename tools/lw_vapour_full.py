"""The few-band longwave with all vapour absorption computed, nothing fitted (docs/plans/lw-dry-repair.md, 10.23).

    .rrtmg/bin/python tools/lw_vapour_full.py selftest                               made-up spectra and tables (seconds)
    .rrtmg/bin/python tools/lw_vapour_full.py choose TAB HITRAN LAYOUT.json          shares and number of classes, from spectra of three made-up airs
    .rrtmg/bin/python tools/lw_vapour_full.py tabulate TAB HITRAN LAYOUT.json TERMS OUT.json i/n      strengths of one layout (parts)
    .rrtmg/bin/python tools/lw_vapour_full.py join OUT.json n CONSTANTS.json         one file, joined to the frozen CO2 table
    .rrtmg/bin/python tools/lw_vapour_full.py test TAB HITRAN OUT.json               the table against direct computation, between its grid points

Lines: HITRAN as in lbl_ref.py, cut at 25 cm-1 without pedestal. Continuum: MT_CKD 4.3 (Mlawer et al. 2012, doi:10.1098/rsta.2011.0295; 2024,
doi:10.1029/2024JD041366) from its file. No column set is read here. `Full` is the form; lw_fewband.Form hands over to it when the strengths file is of this kind."""
import itertools, json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from lbl_ref import C2, NA, Gas, planck
import lw_fewband as fb
from lw_fewband import BANDS, D, MC, MW, NAMES, STRENGTHS, Form
from lw_strengths import kappa

LP, TT = np.linspace(np.log(0.1e2), np.log(3000e2), 19), np.linspace(150.0, 320.0, 11)  # the grid of the CO2 table
CUTS = (0.0, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
TW, PC, XS, P0 = 260.0, 500e2, 0.1, 101300.0  # weights; pressure of the ranking for continuum and emission; vapour share of the second table; MT_CKD
INSIDE = [b for b, (lo, hi) in enumerate(BANDS) if 500 <= lo < 850]
EDGES = np.array([0, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950, 1000]) * 100.0
AIRS = ((250.0, 3e-6), (275.0, 3e-5), (300.0, 3e-4))
G, CP = 9.81, 1004.64


# ---- classes of a spectrum ---------------------------------------------------------------------------------------------------------
def own(k, w):
    """Strength with the transmission of the weighted spectrum at the path where its optical depth is one."""
    w, m = w / w.sum(), k.min()
    x = float(np.exp(np.sum(w * np.log(k))))
    for _ in range(200):
        y = float(m - np.log(np.sum(w * np.exp(-(k - m) / x))) * x)
        if abs(y / x - 1) < 1e-7:
            break
        x = y
    return y


def average(k, w, kind):
    return own(k, w) if kind == "own" else float(np.sum(w * k) / np.sum(w))


def places(k, w, cuts):
    """Order of the points, strongest first, and the index where each cumulative share of the weights is reached."""
    o = np.argsort(-k, kind="stable")
    c = np.concatenate([[0.0], np.cumsum(w[o])]) / w.sum()
    i = np.searchsorted(c, np.asarray(cuts) - 1e-12)
    i[-1] = k.size
    assert i[0] == 0 and (np.diff(i) > 0).all(), "a class without a point"
    return o, i


class Vapour:
    """Spectra of the vapour [cm2 molecule-1]."""
    def __init__(self, tab, hitran):
        import netCDF4
        self.gas = Gas(hitran, "h")
        d = netCDF4.Dataset(next(pathlib.Path(hitran).glob("ckd/*4.3/data/*.nc")))
        self.w, self.ckd = np.asarray(d["wavenumbers"][:], float), [np.asarray(d[x][:], float) for x in ("self_absco_ref", "for_absco_ref", "self_texp")]
        self.co2 = None
        if tab:
            from lw_strengths import Spectra
            self.co2 = Spectra(tab, hitran, pathlib.Path(hitran).parent / "aer")

    def grid(self, b, step=1):
        lo, hi = BANDS[b]
        if b in INSIDE:
            nu = self.co2.R.nu[2]
            return nu[slice(*np.searchsorted(nu, [lo, hi]))][::step]
        d = 0.0025
        return (lo + d * (np.arange(int(round((hi - lo) / d))) + 0.5))[::step]

    def lines(self, nu, p, t, x=0.0):
        return self.gas.k(nu, t, p, x)

    def continuum(self, nu, t):
        """Self (per unit of vapour share) and foreign (per unit of the rest) at 1013 hPa."""
        s, f, n = (np.interp(nu, self.w, y) for y in self.ckd)
        rad = nu * np.tanh(C2 * nu / (2 * t)) * (296.0 / t)
        return s * (296.0 / t) ** n * rad, f * rad

    def co2_places(self, b, p, t, shares, step=1):
        """Points of each CO2 class at this state, as the CO2 table has them."""
        k = self.co2(*BANDS[b], p, t)[::step]
        o = np.argsort(-k, kind="stable")
        c = np.round(np.concatenate([[0.0], np.cumsum(shares)]) * k.size).astype(int)
        assert c[-1] == k.size and (np.diff(c) > 0).all()
        return k, [o[a:e] for a, e in zip(c, c[1:])]


def co2_classes(b):
    r = json.load(open(HERE / STRENGTHS))
    return [x for x in r if x["gas"] == "co2" and x["variant"] == "r8" and (x["lo"], x["hi"]) == BANDS[b]]


# ---- shares and number of classes --------------------------------------------------------------------------------------------------
def airs():
    """The made-up airs: pressure of the layers, temperature, vapour share, vapour and CO2 [molecules cm-2]."""
    import calibrate_radiation as cal
    p, m = 0.5 * (EDGES[1:] + EDGES[:-1]), np.diff(EDGES) / G
    out = []
    for ts, high in AIRS:
        t = np.maximum(ts * (p / 1e5) ** 0.19, 200.0)
        q = 0.7 * cal.qsat(t, p)
        q = np.where(p < 200e2, np.minimum(q, high), q)
        out.append((p, t, q / 0.622 / (1 + q * (1 / 0.622 - 1)), m * q / MW * NA / 1e4, m * (1 - q) / ((1 - 4e-4) * fb.MA + 4e-4 * MC) * NA / 1e4 * 4e-4))
    return out


def ends(tau):
    """Transmission from every edge to space and to the ground: (2, edges, points); tau (layers, points)."""
    c = np.concatenate([np.zeros((1, tau.shape[1])), np.cumsum(tau, 0, dtype=float)])
    return np.stack([np.exp(-c), np.exp(-(c[-1] - c))])


def cost(err, b):
    """err (airs, 2, edges): error of the transmissions of one interval. The cost K of 10.23, and its two parts."""
    nu = np.linspace(*BANDS[b], 400)
    B = lambda t: np.trapezoid(planck(nu, t), nu)
    e1 = B(TW) * np.concatenate([err[:, 0, 1:].ravel(), err[:, 1, :-1].ravel()])
    high = np.nonzero(EDGES[1:] <= 50e2)[0]
    e2 = B(230.0) * -np.diff(err[:, 0], axis=1)[:, high] * G / CP / np.diff(EDGES)[high] * 86400
    a, c = np.sqrt(np.mean(e1**2)), np.sqrt(np.mean(e2**2))
    return (a / 2) ** 2 + (c / 0.5) ** 2, a, c


def candidates(V, b, kind):
    """For one interval: n -> (K, cuts, e1, e2), and the errors' own data."""
    A, step = airs(), 10 if b in INSIDE else 4
    nu = V.grid(b, step)
    w0 = planck(nu, TW) if b not in INSIDE else np.ones(nu.size)
    n, S = len(CUTS), {}
    seg = [(i, j) for i in range(n - 1) for j in range(i + 1, n)]
    truth, base, part = np.zeros((3, 2, len(EDGES))), np.zeros((3, 2, len(EDGES))), {s: np.zeros((3, 2, len(EDGES))) for s in seg}
    classes = [x["share"] for x in co2_classes(b)] if b in INSIDE else None
    big = int(np.argmax(classes)) if classes else None
    for a, (p, t, x, nw, nc) in enumerate(A):
        tau, L = np.zeros((len(p), nu.size)), len(p)
        ts, tb = {s: np.zeros((L, 1)) for s in seg}, np.zeros((L, len(classes or [])))
        for l in range(L):
            k = V.lines(nu, p[l], t[l], x[l])
            cs, cf = V.continuum(nu, t[l])
            mix = lambda s, f: (s * x[l] + f * (1 - x[l])) * p[l] / P0
            tau[l] = (k + mix(cs, cf)) * nw[l]
            if classes:
                kc, pts = V.co2_places(b, p[l], t[l], classes, step)
                tau[l] += kc * nc[l]
                S[a, l] = [kappa(y, p[l], t[l]) for y in co2_classes(b)]
                con = mix(average(cs, w0, kind), average(cf, w0, kind))
                for i, z in enumerate(pts):
                    tb[l, i] = (own(k[z], w0[z]) + con) * nw[l] + S[a, l][i] * nc[l]
                z = pts[big]
                o, c = places(k[z], w0[z], CUTS)
                for i, j in seg:
                    y = z[o[c[i]:c[j]]]
                    ts[i, j][l] = (own(k[y], w0[y]) + con) * nw[l] + S[a, l][big] * nc[l]
            else:
                o, c = places(k, w0, CUTS)
                o5, c5 = places(V.lines(nu, PC, t[l]), w0, CUTS)
                for i, j in seg:
                    y, y5 = o[c[i]:c[j]], o5[c5[i]:c5[j]]
                    ts[i, j][l] = (own(k[y], w0[y]) + mix(average(cs[y5], w0[y5], kind), average(cf[y5], w0[y5], kind))) * nw[l]
        truth[a] = ends(D * tau) @ (w0 / w0.sum())
        if classes:
            base[a] = sum(classes[i] * ends(D * tb[:, i:i + 1])[..., 0] for i in range(len(classes)) if i != big)
        for i, j in seg:
            part[i, j][a] = (CUTS[j] - CUTS[i]) * (classes[big] if classes else 1.0) * ends(D * ts[i, j])[..., 0]
    out = {}
    for m in range(1, 5):
        best = None
        for c in itertools.combinations(range(1, n - 1), m - 1):
            e = (0, *c, n - 1)
            K = cost(base + sum(part[i, j] for i, j in zip(e, e[1:])) - truth, b)
            if best is None or K[0] < best[0]:
                best = (K[0], [CUTS[i] for i in c], K[1], K[2])
        out[m] = best
    return out


def spread_terms(K, total):
    """K[b][m]: cost of interval b with m classes. One more class where the sum falls most, until `total` terms; returns the classes by interval."""
    m = [1] * len(K)
    for _ in range(total - 36):
        gain = [K[b][m[b]] - K[b][m[b] + 1] if m[b] < 4 else -np.inf for b in range(len(K))]
        b = int(np.argmax(gain))
        assert gain[b] > 0, "no class lowers the cost any more"
        m[b] += 1
    return m


def choose(tab, hitran, out):
    V, res = Vapour(tab, hitran), {}
    for kind in ("own", "mean"):
        res[kind] = [candidates(V, b, kind) for b in range(14)]
        json.dump(res, open(str(out) + ".all", "w"), indent=1)
        for b, r in enumerate(res[kind]):
            print("%-4s %4d-%4d" % (kind, *BANDS[b]), " | ".join("%d: K %.4f e1 %.2f e2 %.2f cuts %s" % (m, x[0], x[2], x[3], x[1]) for m, x in r.items()), flush=True)
    lay = {}
    for total in (54, 64):
        for kind, r in res.items():
            m = spread_terms([{a: x[0] for a, x in y.items()} for y in r], total)
            lay[total, kind] = (sum(r[b][m[b]][0] for b in range(14)), m)
            print(total, "terms,", kind, "K %.4f, classes by interval" % lay[total, kind][0], m)
    kind = min(("own", "mean"), key=lambda k: lay[54, k][0])
    print("kind of average for the continuum:", kind)
    json.dump(dict(kind=kind, **{str(t): [dict(lo=BANDS[b][0], hi=BANDS[b][1], cuts=res[kind][b][lay[t, kind][1][b]][1]) for b in range(14)] for t in (54, 64)}), open(out, "w"), indent=1)


# ---- tables ------------------------------------------------------------------------------------------------------------------------
def strengths(V, b, cuts, p, t, x, step=1):
    """Line strengths at one state: list over classes (outside), or over (CO2 class, part) (inside)."""
    nu = V.grid(b, step)
    k = V.lines(nu, p, t, x)
    e = [0.0, *cuts, 1.0]
    if b not in INSIDE:
        w = planck(nu, TW)
        o, c = places(k, w, e)
        return [own(k[o[i:j]], w[o[i:j]]) for i, j in zip(c, c[1:])]
    cl = [y["share"] for y in co2_classes(b)]
    out = []
    for i, z in enumerate(V.co2_places(b, p, t, cl, step)[1]):
        w = np.ones(z.size)
        o, c = places(k[z], w, e if i == int(np.argmax(cl)) else [0.0, 1.0])
        out += [own(k[z[o[u:v]]], w[u:v]) for u, v in zip(c, c[1:])]
    return out


def shares_inside(b, cuts):
    """(CO2 class, share) of every term of an interval inside 500-850."""
    cl, e = [y["share"] for y in co2_classes(b)], [0.0, *cuts, 1.0]
    big = int(np.argmax(cl))
    return [(i, s * (v - u)) for i, s in enumerate(cl) for u, v in (zip(e, e[1:]) if i == big else ((0.0, 1.0),))]


def smooth(V, b, cuts, kind):
    """By temperature: Planck share of the classes, and ln of self and foreign coefficient; (classes, 11) each."""
    nu = V.grid(b)
    F, S, R = [], [], []
    for t in TT:
        s, f = V.continuum(nu, t)
        if b in INSIDE:
            w = planck(nu, TW)
            pts = [slice(None)] * len(shares_inside(b, cuts))
            F.append([y for _, y in shares_inside(b, cuts)])
        else:
            w, B = planck(nu, TW), planck(nu, t)
            o, c = places(V.lines(nu, PC, t), w, [0.0, *cuts, 1.0])
            pts = [o[i:j] for i, j in zip(c, c[1:])]
            F.append([B[y].sum() / B.sum() for y in pts])
        S.append([np.log(average(s[y], w[y], kind)) for y in pts])
        R.append([np.log(average(f[y], w[y], kind)) for y in pts])
    return (np.array(x).T.tolist() for x in (F, S, R))


def tabulate(tab, hitran, layout, total, out, part):
    i, n = map(int, part.split("/"))
    pathlib.Path(f"{out}.{i}").unlink(missing_ok=True)
    V, L = Vapour(tab, hitran), json.load(open(layout))
    res = []
    order = sorted(range(14), key=lambda b: -(BANDS[b][1] - BANDS[b][0]) * (5 if b in INSIDE else 1))
    for b in order[i::n]:
        cuts = L[total][b]["cuts"]
        K = [np.log([[strengths(V, b, cuts, np.exp(a), t, x) for t in TT] for a in LP]) for x in (0.0, XS)]
        F, S, R = smooth(V, b, cuts, L["kind"])
        for c in range(K[0].shape[2]):
            res.append(dict(gas="h2o", full=True, lo=BANDS[b][0], hi=BANDS[b][1], cls=c, co2=shares_inside(b, cuts)[c][0] if b in INSIDE else 0, cuts=cuts, kind=L["kind"], ln_p=LP.tolist(), t=TT.tolist(),
                            table=K[0][..., c].tolist(), table_self=K[1][..., c].tolist()))
        for y, f, s, r in zip(res[-K[0].shape[2]:], F, S, R):
            y.update(emission=f, ln_self=s, ln_foreign=r)
        print("%d-%d, %d classes done" % (*BANDS[b], K[0].shape[2]), flush=True)
        json.dump(dict(total=int(total), layout=L[total], kind=L["kind"], res=res), open(f"{out}.{i}", "w"))


def join(out, n, const):
    parts = [json.load(open(f"{out}.{i}")) for i in range(int(n))]
    assert all({k: x[k] for k in ("total", "layout", "kind")} == {k: parts[0][k] for k in ("total", "layout", "kind")} for x in parts), "parts of different layouts"
    r = sorted(sum((x["res"] for x in parts), []), key=lambda x: (x["lo"], x["cls"]))
    assert len(r) == parts[0]["total"] and all(x["cuts"] == parts[0]["layout"][BANDS.index((x["lo"], x["hi"]))]["cuts"] for x in r), "not the layout"
    assert {(x["lo"], x["hi"]) for x in r} == set(BANDS)
    json.dump(json.load(open(HERE / STRENGTHS)) + r, open(out, "w"))
    json.dump(dict(note="docs/plans/lw-dry-repair.md, 10.23: no fitted constant; the nine numbers are not used", strengths=pathlib.Path(out).name, constants={k: 0.0 for k in NAMES}), open(const, "w"), indent=1)
    print("written:", out, len(r), "terms")


# ---- the form ----------------------------------------------------------------------------------------------------------------------

class Full(Form):
    """The few-band form with computed vapour. The constants `c` of the other form are taken and ignored."""
    def __init__(self, ph, t, q, ts, g, strengths):
        super().__init__(ph, t, q, ts, g, STRENGTHS)
        r = json.load(open(HERE / strengths))
        assert [x for x in r if x["gas"] != "h2o"] == json.load(open(HERE / STRENGTHS)), "the CO2 table is not the frozen one"
        h, co2, new = [x for x in r if x["gas"] == "h2o"], {}, []
        for b, s, k, _ in self.terms:
            co2.setdefault(b, []).append((s, k))
        at = lambda T, y: np.interp(np.clip(T, TT[0], TT[-1]), TT, y)
        assert all(x["t"] == TT.tolist() for x in h)
        for x in h:
            b = BANDS.index((x["lo"], x["hi"]))
            new.append((b, co2[b][x["co2"]][1], np.log(kappa(x, self.p, self.t)), np.log(kappa(x | dict(table=x["table_self"]), self.p, self.t)),
                        np.exp(at(self.t, x["ln_self"])), np.exp(at(self.t, x["ln_foreign"])), at(self.t, x["emission"]), at(self.ts, x["emission"])))
        assert all(abs(sum(np.array(x["emission"]) for x in h if (x["lo"], x["hi"]) == y) - 1).max() < 1e-9 for y in BANDS)
        assert all({x["co2"] for x in h if (x["lo"], x["hi"]) == BANDS[b]} == set(range(len(v))) for b, v in co2.items())
        self.vapour, self.layout, self.name = new, h, strengths

    def parts(self, co2, h2o=1.0, n2=1.0, ch4=0.0, n2o=0.0, o3=False):
        nd = self.air * (1 - self.q) / ((1 - co2) * fb.MA + co2 * MC) * NA / 1e4
        nw = self.air * self.q * h2o * NA / MW / 1e4
        gray = n2 * self.n2 * (nd * (1 - co2) ** 2)[:, None]
        for gas, amount in (("ch4", ch4), ("n2o", n2o)):
            for b, k in self.trace[gas]:
                gray[:, b] += k * nd * amount
        T, idx, F, Fs = [], [], [], []
        for b, kc, a, a1, s, f, e, es in self.vapour:
            x = gray[:, b] + (np.exp(a + (a1 - a) * self.vm / XS) + (s * self.vm * h2o + f * (1 - self.vm)) * self.p / P0) * nw + (0 if kc is None else kc * nd * co2)
            if o3 and BANDS[b] == (980, 1080):
                share, core, wing, p0, width = fb.OZONE
                w = np.exp(-0.5 * (np.log(self.p / p0) / width) ** 2) * np.diff(self.ph, axis=1) / self.p
                w /= w.sum(1, keepdims=True)
                T += [(x + core * w) * D, (x + wing * w) * D]
                idx, F, Fs = idx + [b, b], F + [e * share, e * (1 - share)], Fs + [es * share, es * (1 - share)]
            else:
                T, idx, F, Fs = T + [x * D], idx + [b], F + [e], Fs + [es]
        return np.stack(T, 1), np.array(idx), np.stack(F, 1), np.stack(Fs, 1)

    def tau(self, c, co2, **k):
        t, idx, _, s = self.parts(co2, **k)
        return t, idx, s

    def intervals(self, co2, **k):
        """OLR and down at the ground by interval (n, 2, 14)."""
        t, idx, F, Fs = self.parts(co2, **k)
        up, dn = self.sweep(t, idx, F, Fs, ends=True)
        return np.stack([np.stack([x[:, idx == b].sum(1) for b in range(14)], 1) for x in (up, dn)], 1)

    def sweep(self, tau, idx, F, Fs, ends=False):
        tr, B, i = np.exp(-tau), self.B[:, idx] * F, np.zeros(Fs.shape)
        n, _, L = tau.shape
        bs, out = self.Bs[:, idx] * Fs, np.zeros((n, 2, L + 1))
        for l in range(L):
            i = i * tr[..., l] + B[..., l] * (1 - tr[..., l])
            out[:, 1, l + 1] = i.sum(1)
        dn, i = i, bs.copy()
        out[:, 0, L] = i.sum(1)
        for l in range(L - 1, -1, -1):
            i = i * tr[..., l] + B[..., l] * (1 - tr[..., l])
            out[:, 0, l] = i.sum(1)
        out[:, 0] += (fb.SB * self.ts**4 - bs.sum(1))[:, None]
        return (i, dn) if ends else out

    def fluxes(self, c, co2, **k):
        return self.sweep(*self.parts(co2, **k))


# ---- tests -------------------------------------------------------------------------------------------------------------------------
def test(tab, hitran, file):
    V = Vapour(tab, hitran)
    h = [x for x in json.load(open(file)) if x["gas"] == "h2o"]
    pm, tm, E = 0.5 * (LP[1:] + LP[:-1]), 0.5 * (TT[1:] + TT[:-1]), []
    for b in range(14):
        x = [y for y in h if (y["lo"], y["hi"]) == BANDS[b]]
        val = lambda p, t, v: np.array([np.exp(np.log(kappa(y, p, t)) + (np.log(kappa(y | dict(table=y["table_self"]), p, t)) - np.log(kappa(y, p, t))) * v / XS) for y in x])
        for i, j in ((0, 0), (9, 5), (18, 10)):
            for v in (0.0, XS):
                assert abs(val(np.exp(LP[i]), TT[j], v) / strengths(V, b, x[0]["cuts"], np.exp(LP[i]), TT[j], v) - 1).max() < 1e-9, (b, i, j, v)
        for name, pts in (("p", [(a, TT[j], 0.0) for a in pm[::4] for j in (4, 8)]), ("T", [(LP[i], t, 0.0) for i in (6, 11, 15) for t in tm[::3]]), ("share", [(np.log(p), t, v) for p, t in ((9e4, 296.0), (5e4, 275.0)) for v in (0.02, 0.05, 0.15)])):
            for a, t, v in pts:
                r = val(np.exp(a), t, v) / strengths(V, b, x[0]["cuts"], np.exp(a), t, v) - 1
                E += [(name, float(y), b, c, np.exp(a) / 100, t, v) for c, y in enumerate(r)]
        print("%d-%d: grid points equal the computation; largest between them" % BANDS[b], " ".join("%s %+.1f %%" % (n, 100 * max((e[1] for e in E if e[0] == n and e[2] == b), key=abs)) for n in ("p", "T", "share")), flush=True)
    for n in ("p", "T", "share"):
        e = [x for x in E if x[0] == n]
        w = max(e, key=lambda x: abs(x[1]))
        print("between the points in %-5s: rms %.1f %%, largest %+.1f %% (interval %d, class %d, %.3g hPa, %.0f K, share %.2f), above 10 %%: %d of %d" % (n, 100 * np.sqrt(np.mean([x[1] ** 2 for x in e])), 100 * w[1], *w[2:], sum(abs(x[1]) > 0.1 for x in e), len(e)))


def selftest():
    rng = np.random.default_rng(3)
    k = np.array([1e-20, 1e-22, 1e-24])[np.repeat([0, 1, 2], [100, 300, 600])]
    w, o = np.ones(1000), rng.permutation(1000)
    a, c = places(k[o], w, [0.0, 0.1, 0.4, 1.0])
    assert np.allclose([own(k[o][a[i:j]], w[i:j]) for i, j in zip(c, c[1:])], [1e-20, 1e-22, 1e-24], rtol=1e-9)
    y = own(np.array([1.0, 3.0]), np.array([3.0, 1.0]))  # by hand: exp(-1) = .75 exp(-1/y) + .25 exp(-3/y)
    assert abs(0.75 * np.exp(-1 / y) + 0.25 * np.exp(-3 / y) - np.exp(-1)) < 1e-6
    w = np.where(np.arange(1000) < 500, 3.0, 1.0)  # weights: 10 % of the weight are fewer points where the weight is large
    a, c = places(np.arange(1000.0)[::-1] + 1, w, [0.0, 0.3, 1.0])
    assert c.tolist() == [0, 200, 1000]
    # one step of the transmissions, by hand
    t = np.array([[1.0], [2.0]])
    e = ends(t)[..., 0]
    assert np.allclose(e, [[1, np.exp(-1), np.exp(-3)], [np.exp(-3), np.exp(-2), 1]])
    assert cost(np.zeros((3, 2, len(EDGES))), 5)[0] == 0 and cost(np.full((3, 2, len(EDGES)), 0.01), 5)[2] == 0 and cost(np.full((3, 2, len(EDGES)), 0.01), 5)[1] > 0
    K = [{1: 10.0, 2: 1.0, 3: 0.5, 4: 0.4}] + [{1: 1.0, 2: 0.9, 3: 0.85, 4: 0.84}] * 13
    assert spread_terms(K, 38) == [3] + [1] * 13 and sum(spread_terms(K, 54)) == 32 and max(spread_terms(K, 54)) <= 4
    # the form with made-up tables: equal classes = one class; with all numbers by hand; air of one temperature; no vapour = the older form
    import tempfile
    d = pathlib.Path(tempfile.mkdtemp())
    def file(name, k0, split, k1=None):
        h = []
        for b in range(14):
            cuts = [0.1, 0.4] if split else []
            sh = shares_inside(b, cuts) if b in INSIDE else [(0, v - u) for u, v in zip([0, *cuts], [*cuts, 1])]
            for c, (i, s) in enumerate(sh):
                f = np.full(11, s) + (0 if b in INSIDE or not split else np.linspace(-0.03, 0.03, 11) * (1, -1, 0)[c])
                h.append(dict(gas="h2o", full=True, lo=BANDS[b][0], hi=BANDS[b][1], cls=c, co2=i, cuts=cuts, ln_p=LP.tolist(), t=TT.tolist(), table=np.full((19, 11), np.log(k0(b, c))).tolist(), table_self=np.full((19, 11), np.log((k1 or k0)(b, c))).tolist(),
                              emission=f.tolist(), ln_self=[np.log(2e-22)] * 11, ln_foreign=[np.log(3e-25)] * 11))
        (d / name).write_text(json.dumps(json.load(open(HERE / STRENGTHS)) + h))
        return str(d / name)
    import calibrate_radiation as cal
    ph = np.stack([cal.l26_half() * 1e5, cal.l26_half() * 0.3e5])
    p = 0.5 * (ph[:, 1:] + ph[:, :-1])
    t, q, ts = np.maximum(300 * (p / ph[:, -1:]) ** 0.2, 200.0), np.full(p.shape, 5e-3), np.array([302.0, 290.0])
    one, three = file("a_full.json", lambda b, c: 1e-22 * (b + 1), False), file("b_full.json", lambda b, c: 1e-22 * (b + 1), True)
    A, B = (Form(ph, t, q, ts, 9.81, f) for f in (one, three))
    assert type(A).__name__ == "Full" and len(A.vapour) == 36 and len(B.vapour) == 36 + 28 and type(Form(ph, t, q, ts, 9.81)) is Form
    zero = np.zeros(9)
    for k in (dict(), dict(h2o=0.0), dict(n2=0.0), dict(o3=True), dict(ch4=2e-6, n2o=3e-7)):
        x = A.fluxes(zero, 4e-4, **k)
        assert abs(x - B.fluxes(zero, 4e-4, **k)).max() < 1e-9, k
        assert np.allclose(A.intervals(4e-4, **k).sum(2)[:, 1], x[:, 1, -1], atol=1e-9)
    old = Form(ph, t, 0 * q, ts, 9.81)
    for f in (one, three):
        x = Form(ph, t, 0 * q, ts, 9.81, f)
        assert all(abs(x.fluxes(zero, c, **k) - old.fluxes(fb.WILLIAMS, c, **k)).max() < 1e-9 for c in (0.0, 4e-4, 1e-2) for k in (dict(), dict(o3=True)))
        x = Form(ph, np.full_like(t, 255.0), q, np.full(2, 255.0), 9.81, f).fluxes(zero, 4e-4)
        assert abs(x[:, 0] / (fb.SB * 255.0**4) - 1).max() < 1e-12
    C = Form(ph, t, q, ts, 9.81, file("c_full.json", lambda b, c: 1e-22 / (c + 1), True, lambda b, c: 3e-22 / (c + 1)))
    tau, idx, s = C.tau(zero, 0.0, n2=0.0)
    vm, l = 5e-3 / 0.622 / (1 + 5e-3 * (1 / 0.622 - 1)), 20
    nw = (ph[0, l + 1] - ph[0, l]) / 9.81 * 5e-3 / 0.018015 * 6.02214076e23 / 1e4
    for c in range(3):
        want = 1.66 * nw * (1e-22 / (c + 1) * 3 ** (vm / 0.1) + (2e-22 * vm + 3e-25 * (1 - vm)) * p[0, l] / 101300.0)
        assert abs(tau[0, np.nonzero(idx == 8)[0][c], l] / want - 1) < 1e-9
    assert np.allclose([s[0, idx == b].sum() for b in range(14)], 1)
    fb.exact_tests(zero, C.name)
    print("classes, weights, transmissions, count rule, the form with made-up tables, exact limits: as expected")


if __name__ == "__main__":
    {"selftest": selftest, "choose": choose, "tabulate": tabulate, "join": join, "test": test}[sys.argv[1]](*sys.argv[2:])
