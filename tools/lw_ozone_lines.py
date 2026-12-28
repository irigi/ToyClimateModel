#!/usr/bin/env python3
"""Longwave strengths of ozone for the few-band form, from its lines alone (docs/plans/longwave-ozone.md, section 3, repair point 4). No column is read.

    PY tools/lw_ozone_lines.py where O3DIR           how the band's strength is spread over the form's intervals
    PY tools/lw_ozone_lines.py table O3DIR OUT.json  cuts, strengths and emission shares (about half an hour)
    PY tools/lw_ozone_lines.py again O3DIR OUT.json  the interval 1080-1250 alone, in an existing file

O3DIR: o3_950_1200.par (HITRAN2024, Gordon et al. 2026, doi:10.1016/j.jqsrt.2026.109807; isotopologues 666, 668, 686) and the partition sums q16, q17, q18.
Voigt lines in air, cut at 25 cm-1, no pedestal, for the cuts grid 0.0005 cm-1, for the tables 0.0025 (a line of ozone is 0.0015 cm-1 wide by heat motion alone).
980-1080: classes ranked at each state, as for CO2 in 850-1250. The number of classes, fixed before the first look: the fewest whose
transmission has an rms error below 0.25 W m-2 (the level reached by the CO2 cuts of 28 December) over ozone paths of 1/32 to 4 times 300 Dobson units
at three states of the high air. 1080-1250: one strength, exact at 300 Dobson units, added like methane's (the interval is thin there: optical depth 0.03; its error is printed).
892 lines of 668 come without a width in air (0.0000); they get the mean width of the others of that isotopologue, weighted by strength.
Lines below 980 cm-1 carry the rest; it is printed, not used."""
import itertools, json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lw_vapour_full as v
from lbl_ref import Gas, planck
from lw_b_tables import T
from lw_fewband import D
from lw_variants import bounds

MASS = {"1": (47.984745, "q16.txt"), "2": (49.988991, "q17.txt"), "3": (49.988991, "q18.txt")}
DU300 = 300 * 2.6867e16  # molecules cm-2
PATHS = DU300 * D * 2.0 ** np.arange(-5, 3)
STATES = ((10e2, 230.0), (50e2, 215.0), (150e2, 215.0))
CUTS, LIMIT = (0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9), 0.25


class Iso(Gas):
    """One isotopologue; the line shapes are those of Gas."""
    def __init__(self, d, digit):
        m, q = MASS[digit]
        rows = [(float(s[3:15]), float(s[15:25]), float(s[35:40]), float(s[40:45]), float(s[45:55]), float(s[55:59]), float(s[59:67]), m)
                for s in open(d / "o3_950_1200.par") if s[:3] == " 3" + digit]
        self.aer, self.gas, self.ln, self.q = None, "o3", np.array(rows), np.loadtxt(d / q).T
        none = self.ln[:, 2] <= 0
        self.without = none.sum(), self.ln[none, 1].sum()
        self.ln[none, 2] = np.average(self.ln[~none, 2], weights=self.ln[~none, 1])


class Ozone:
    def __init__(self, d):
        self.iso = [Iso(pathlib.Path(d), x) for x in MASS]

    def k(self, nu, t, p):
        return np.maximum(sum(g.k(nu, t, p) for g in self.iso), 1e-40)

    def total(self, lo, hi):
        """Sum of the line strengths at 296 K [cm per molecule]."""
        return sum(g.ln[(g.ln[:, 0] >= lo) & (g.ln[:, 0] < hi), 1].sum() for g in self.iso)


def grid(lo, hi):
    return np.arange(lo + 0.00025, hi, 0.0005)


def where(d):
    O = Ozone(d)
    s = {b: O.total(*b) for b in ((950, 980), (980, 1080), (1080, 1200))}
    print("lines by isotopologue:", [len(g.ln) for g in O.iso])
    print("lines without a width in air, and their share of all strength:", sum(g.without[0] for g in O.iso), "%.1e" % (sum(g.without[1] for g in O.iso) / sum(s.values())))
    print("sum of the strengths at 296 K:", {b: "%.3e (%.2f %%)" % (x, 100 * x / sum(s.values())) for b, x in s.items()})
    print("  unit: the 9.6 um band is known as about 1.4e-17 cm per molecule, 1000 to 1070 cm-1")
    for lo, hi in ((980, 1080), (1080, 1250)):
        nu = grid(lo, min(hi, 1200))
        a = O.k(nu, 296.0, 1e5).sum() * 0.0005
        print("  integral of the spectrum at 1 bar over %d-%d less the lines' sum: %+.2f %%" % (lo, hi, 100 * (a / O.total(lo, hi) - 1)))


def at_path(k, w, u):
    """The one strength with the transmission of the weighted spectrum at the path u."""
    return -np.log((w * np.exp(-k * u)).sum() / w.sum()) / u


def classes(k, w, cut):
    o, ix = np.argsort(-k), bounds(cut, k.size)
    return [o[a:b] for a, b in zip(ix, ix[1:])]


def weak(O):
    """The one strength of 1080-1250, grid 0.0025 cm-1."""
    nu = np.arange(1080.00125, 1250, 0.0025)
    w2 = planck(nu, v.TW)
    y = np.zeros((len(v.LP), len(T)))
    for i, a in enumerate(v.LP):
        for j, t in enumerate(T):
            y[i, j] = np.log(at_path(O.k(nu, t, float(np.exp(a))), w2, DU300 * D))
    x2 = np.linspace(1080, 1250, 400)
    for p, t in STATES:
        k = O.k(nu, t, p)
        k1 = at_path(k, w2, DU300 * D)
        e = [(np.exp(-k1 * u) - (w2 * np.exp(-k * u)).sum() / w2.sum()) * np.trapezoid(planck(x2, v.TW), x2) for u in PATHS]
        print("1080-1250 as one strength, error by path at %.0f hPa [W m-2]:" % (p / 100), np.round(e, 3), flush=True)
    return dict(gas="o3", lo=1080, hi=1250, cls=0, share=1.0, emission=[1.0] * len(T), ln_p=v.LP.tolist(), t=T.tolist(), table=y.tolist())


def again(d, out):
    """Only the interval 1080-1250 of an existing file."""
    r = json.load(open(out))
    r["res"][-1] = weak(Ozone(d))
    json.dump(r, open(out, "w"))


def table(d, out):
    O, lo, hi = Ozone(d), 980, 1080
    nu = grid(lo, hi)
    w, x = planck(nu, v.TW), np.linspace(lo, hi, 400)
    flux = lambda t: np.trapezoid(planck(x, t), x)
    sp = [O.k(nu, t, p) for p, t in STATES]
    true = np.array([[(w * np.exp(-k * u)).sum() / w.sum() for u in PATHS] for k in sp])
    # every segment between two cuts once
    e = (0.0, *CUTS, 1.0)
    order, ix = [np.argsort(-k) for k in sp], bounds(CUTS, nu.size)
    seg = {}
    for i, j in itertools.combinations(range(len(e)), 2):
        seg[i, j] = np.array([w[o[ix[i]:ix[j]]].sum() / w.sum() * np.exp(-v.own(k[o[ix[i]:ix[j]]], w[o[ix[i]:ix[j]]]) * PATHS) for k, o in zip(sp, order)])
    taken = None
    for n in range(1, 6):
        def err(c):
            y = (0, *c, len(e) - 1)
            return (sum(seg[a, b] for a, b in zip(y, y[1:])) - true) * flux(v.TW)
        c = min(itertools.combinations(range(1, len(e) - 1), n - 1), key=lambda c: (err(c) ** 2).mean())
        r = float(np.sqrt((err(c) ** 2).mean()))
        print("%d classes: rms %.3f W m-2, cuts %s, error by path at 50 hPa %s" % (n, r, [e[i] for i in c], np.round(err(c)[1], 2)), flush=True)
        if taken is None and r < LIMIT:
            taken = [e[i] for i in c]
    assert taken is not None, "five classes do not reach the limit"
    print("taken:", len(taken) + 1, "classes, cuts", taken)
    nu = np.arange(lo + 0.00125, hi, 0.0025)  # five times quicker; ln of the strengths equal within 0.001 at 218 K, 10 and 1000 hPa
    w = planck(nu, v.TW)
    tab, em = np.zeros((len(taken) + 1, len(v.LP), len(T))), np.zeros((len(taken) + 1, len(T)))
    for j, t in enumerate(T):
        B = planck(nu, t)
        em[:, j] = [B[y].sum() / B.sum() for y in classes(O.k(nu, t, 50e2), w, taken)]  # ranked where the ozone is
        for i, a in enumerate(v.LP):
            k = O.k(nu, t, float(np.exp(a)))
            tab[:, i, j] = np.log([v.own(k[y], w[y]) for y in classes(k, w, taken)])
        print("  %.0f K done" % t, flush=True)
    assert np.isfinite(tab).all() and (np.diff(tab, axis=0) < 0).all() and abs(em.sum(0) - 1).max() < 1e-9
    f = [0.0, *taken, 1.0]
    res = [dict(gas="o3", lo=lo, hi=hi, cls=n, share=f[n + 1] - f[n], emission=em[n].tolist(), ln_p=v.LP.tolist(), t=T.tolist(), table=y.tolist()) for n, y in enumerate(tab)]
    res.append(weak(O))
    json.dump(dict(note="tools/lw_ozone_lines.py; HITRAN2024, doi:10.1016/j.jqsrt.2026.109807; from spectra alone", cuts=taken, res=res), open(out, "w"))
    n = next(i for i, p in enumerate(np.exp(v.LP)) if p >= 5000)
    print("strengths at %.0f hPa, 218 K [cm2 per molecule]:" % (np.exp(v.LP[n]) / 100), ["%.2e" % np.exp(z["table"][n][6]) for z in res], "| in the strong band's units: mean over 100 cm-1 of the lines = %.2e" % (O.total(lo, hi) / 100))


if __name__ == "__main__":
    {"where": where, "table": table, "again": again}[sys.argv[1]](*sys.argv[2:])
