"""The few-band form of the last longwave attempt: more CO2 classes, tables from 116 K, ozone from the case (docs/plans/longwave-ozone.md, sections 2 to 4).

`FullB` reads the files made by tools/lw_b_tables.py; `use()` puts it in the place of lw_vapour_full.Full, so that the judging tools, which are
frozen and stay as they are, build it for these files and the old form for the old ones.

    PY tools/lw_b_form.py test       the form with the 54 terms' own tables against the old form, on made-up air; cold air; ozone; exact tests

o3: ozone as a mixing ratio by volume in dry air, (columns, layers), from the case; None or False: none. True (only the judging tool says so): the
climatology that tool gives to RRTMG as well. Strengths from tools/lw_ozone_lines.py; in 980-1080 every ozone class is a factor to the terms there."""
import json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lw_fewband as fb
import lw_vapour_full as v
from lbl_ref import NA, planck
from lw_fewband import BANDS, D, KB, MC, MW, PR, Form
from lw_strengths import kappa

OLD, OZONE = v.Full, HERE / "lw_strengths_ozone.json"
N2T = np.arange(110.0, 321.0, 10.0)
_n2 = {}


def n2_cold():
    """fb.n2_table continued from 150 to 110 K; the measured absorption goes down to 78 K."""
    if not _n2:
        from lbl_dry import cia_on, read_cia
        rot, _ = read_cia(pathlib.Path(fb.HITRAN) / "N2-N2_2021.cia")
        t0, k0 = fb.n2_table()
        K, n = np.zeros((14, len(N2T))), D * 1e5 / 9.81 / fb.MA * NA / 1e4
        assert N2T[4:].tolist() == t0.tolist()
        for b, (lo, hi) in enumerate(BANDS):
            nu = np.arange(lo + 0.25, hi, 0.5)
            tc, kc = cia_on(rot, nu)
            for j, t in enumerate(N2T[:5]):  # 150 K once more, as a check; the fundamental near 2330 cm-1 is without weight in cold air: edge value
                k = np.array([np.interp(t, tc, kc[:, i]) for i in range(nu.size)]) if kc.any() and lo < 1500 else np.zeros(nu.size)
                u, w = n * PR / (KB * t) / 1e6, planck(nu, t)
                K[b, j] = max(-np.log(np.sum(w * np.exp(-k * u)) / w.sum()) / u, 0) if k.any() else 0.0
            if lo < 1500:
                assert abs(K[b, 4] - k0[b, 0]) <= 1e-9 * max(k0[b, 0], 1e-60), (b, K[b, 4], k0[b, 0])
            else:
                K[b, :4] = k0[b, 0]
        K[:, 4:] = k0
        _n2["k"] = K
    return N2T, _n2["k"]


def of_case(o3, ph):
    if o3 is None or o3 is False:
        return None
    if o3 is True:
        from lw_judge import old
        return old.ozone_profile(ph)
    return np.asarray(o3, float)


class FullB(v.Full):
    """Layout and temperatures from the file; everything that is not here is the 54 terms' form."""
    def __init__(self, ph, t, q, ts, g, strengths):
        Form.__init__(self, ph, t, q, ts, g, fb.STRENGTHS)
        r = json.load(open(HERE / strengths))
        h, carbon, new = [x for x in r if x["gas"] == "h2o"], {}, []
        for x in r:
            if x["gas"] == "co2":
                carbon.setdefault(BANDS.index((x["lo"], x["hi"])), []).append(x)
        assert [x for x in r if x["gas"] in ("ch4", "n2o")] == [x for x in json.load(open(HERE / fb.STRENGTHS)) if x["gas"] in ("ch4", "n2o")]
        k = {b: [kappa(x, self.p, self.t) for x in c] for b, c in carbon.items()}
        total, one = np.zeros((14, len(h[0]["t"]))), np.ones(len(h[0]["t"]))
        for x in h:
            b, T = BANDS.index((x["lo"], x["hi"])), np.array(x["t"])
            assert x["t"] == h[0]["t"]
            at = lambda y, z: np.interp(np.clip(z, T[0], T[-1]), T, y)
            c = carbon[b][x["co2"]] if b in carbon else None
            f = np.array(c["emission"]) if c and c["lo"] >= 850 and "emission" in c else one  # in 500-850 the vapour's share holds the CO2 class' already
            total[b] += f * x["emission"]
            both = lambda z: at(x["emission"], z) * at(f, z)
            new.append((b, k[b][x["co2"]] if c else None, np.log(kappa(x, self.p, self.t)), np.log(kappa(x | dict(table=x["table_self"]), self.p, self.t)),
                        np.exp(at(x["ln_self"], self.t)), np.exp(at(x["ln_foreign"], self.t)), both(self.t), both(self.ts)))
        assert abs(total - 1).max() < 1e-9 and all({x["co2"] for x in h if (x["lo"], x["hi"]) == BANDS[b]} == set(range(len(c))) for b, c in carbon.items())
        tn, kn = n2_cold()
        tc = np.clip(self.t, tn[0], tn[-1])
        self.n2 = np.stack([np.interp(tc, tn, y) for y in kn], 1) * (self.p * (1 - self.vm) / (KB * self.t) / 1e6)[:, None]
        self.vapour, self.layout, self.name = new, h, strengths

    def parts(self, co2, h2o=1.0, n2=1.0, ch4=0.0, n2o=0.0, o3=None):
        T, idx, F, Fs = super().parts(co2, h2o, n2, ch4, n2o)
        o = of_case(o3, self.ph)
        if o is None:
            return T, idx, F, Fs
        u = self.air * (1 - self.q) / ((1 - co2) * fb.MA + co2 * MC) * NA / 1e4 * o * D  # ozone molecules, slanted
        res = json.load(open(OZONE))["res"]
        T, out = T.copy(), []
        for x in res:
            if (x["lo"], x["hi"]) != (980, 1080):
                T[:, idx == BANDS.index((x["lo"], x["hi"]))] += (kappa(x, self.p, self.t) * u)[:, None]
        b = idx == BANDS.index((980, 1080))
        out = [(T[:, ~b], idx[~b], F[:, ~b], Fs[:, ~b])]
        for x in (y for y in res if (y["lo"], y["hi"]) == (980, 1080)):
            e = lambda t: np.interp(np.clip(t, x["t"][0], x["t"][-1]), x["t"], x["emission"])
            out.append((T[:, b] + (kappa(x, self.p, self.t) * u)[:, None], idx[b], F[:, b] * e(self.t)[:, None], Fs[:, b] * e(self.ts)[:, None]))
        return np.concatenate([y[0] for y in out], 1), np.concatenate([y[1] for y in out]), np.concatenate([y[2] for y in out], 1), np.concatenate([y[3] for y in out], 1)


class Chooser(FullB):
    """Old files get the old form, whatever builds it."""
    def __init__(self, ph, t, q, ts, g, strengths):
        self.__class__ = OLD if strengths in ("lw_strengths_full54.json", "lw_strengths_full64.json") else FullB
        self.__class__.__init__(self, ph, t, q, ts, g, strengths)


def use():
    """The judging tools take the class from lw_vapour_full at the moment a form is built."""
    v.Full = Chooser


def carbon_alone(r, ph, t, ts, g, co2):
    """CO2 alone by a second, plain solver: up and down of one column, class by class with their own weights by temperature."""
    p, air = 0.5 * (ph[1:] + ph[:-1]), np.diff(ph) / g
    u = air / ((1 - co2) * fb.MA + co2 * MC) * NA / 1e4 * co2 * D
    up, dn = np.zeros(len(ph)), np.zeros(len(ph))
    for band in BANDS:
        nu = np.linspace(*band, 400)
        B, Bs = np.array([np.trapezoid(planck(nu, x), nu) for x in t]), np.trapezoid(planck(nu, ts), nu)
        for x in [y for y in r if y["gas"] == "co2" and (y["lo"], y["hi"]) == band] or [None]:
            w = (lambda z: np.interp(np.clip(z, x["t"][0], x["t"][-1]), x["t"], x["emission"])) if x and "emission" in x else (lambda z: np.ones(np.shape(z)))
            tr = np.exp(-(kappa(x, p, t) * u if x else 0 * p))
            i = 0.0
            for l in range(len(p)):
                i = i * tr[l] + w(t[l]) * B[l] * (1 - tr[l])
                dn[l + 1] += i
            i = float(w(ts)) * Bs
            up[-1] += i
            for l in range(len(p) - 1, -1, -1):
                i = i * tr[l] + w(t[l]) * B[l] * (1 - tr[l])
                up[l] += i
    return up + fb.SB * ts**4 - up[-1], dn


def exact(strengths):
    """fb.exact_tests with the plain solver above in the place of the one that knows only the frozen CO2 classes."""
    import lw_strengths as ls
    if not any(x.get("variant") == "b" for x in json.load(open(HERE / strengths))):
        return fb.exact_tests([0.0] * 9, strengths)  # a file of the older forms: their own test
    keep = ls.scheme, ls.terms
    ls.terms, ls.scheme = (lambda r, variant: r), (lambda r, ph, t, ts, g, co2: carbon_alone(r, ph, t, ts, g, co2))
    try:
        fb.exact_tests([0.0] * 9, strengths)
    finally:
        ls.scheme, ls.terms = keep


def air(n=6, coldest=155.0):
    """Made-up columns, no saved air: pressure, temperature with a cold top, some vapour."""
    import calibrate_radiation as cal
    ph = cal.l26_half() * np.geomspace(0.3e5, 3e5, n)[:, None]
    p = 0.5 * (ph[:, 1:] + ph[:, :-1])
    ts = np.linspace(230.0, 310.0, n)
    t = np.maximum(ts[:, None] * (p / ph[:, -1:]) ** 0.2, coldest)
    q = np.linspace(0, 0.9, n)[:, None] * cal.qsat(t, p)
    q[p < 100e2] = np.minimum(q[p < 100e2], 3e-6)
    return ph, t, q, ts, 9.81


def test():
    """With the 54 terms' tables, and with made-up ozone; no saved column. B1 and B2: only the exact tests, on their made-up air."""
    a = air()
    use()
    new, old = Form(*a, "lw_strengths_full54x.json"), Form(*a, "lw_strengths_full54.json")
    assert type(new) is FullB and type(old) is OLD
    for k in (dict(co2=4e-4), dict(co2=0.0), dict(co2=1.6e-3, ch4=2e-6, n2o=3e-7), dict(co2=0.1, h2o=0.0, n2=0.0)):
        x, y = new.fluxes(None, **k), old.fluxes(None, **k)
        assert abs(x - y).max() < 1e-6, (k, abs(x - y).max())
    c = air(coldest=125.0)
    x, y = (fb.cooling(Form(*c, f"lw_strengths_full{n}.json").fluxes(None, 4e-4), c[0], 9.81) for n in ("54x", "54"))
    p = 0.5 * (c[0][:, 1:] + c[0][:, :-1])
    print("54 terms, made-up air down to 125 K: tables to 116 K less edge held at 150 K, largest change of the heating %.4f K/day, at %.1f K" % (abs(x - y).max(), c[1].ravel()[abs(x - y).argmax()]))
    if OZONE.exists():
        o = np.where(p < 100e2, 5e-6, 5e-8)
        f0, f1, f2 = (new.fluxes(None, 4e-4, o3=k) for k in (None, 1e-30 * o, o))
        assert (new.fluxes(None, 4e-4, o3=False) == f0).all() and (new.fluxes(None, 4e-4) == f0).all() and abs(f1 - f0).max() < 1e-9
        assert (f2[:, 0, 0] < f0[:, 0, 0]).all() and (f2[:, 1, -1] > f0[:, 1, -1]).all()
        i = air()
        iso = Form(i[0], np.full_like(i[1], 255.0), i[2], np.full(6, 255.0), 9.81, "lw_strengths_full54x.json").fluxes(None, 4e-4, o3=o)
        assert abs(iso[:, 0] / (fb.SB * 255.0**4) - 1).max() < 1e-12
        print("made-up ozone lowers the outgoing longwave by", np.round(f0[:, 0, 0] - f2[:, 0, 0], 2), "W m-2; terms", new.parts(4e-4)[0].shape[1], "->", new.parts(4e-4, o3=o)[0].shape[1])
    for n in ("54x", "B1", "B2"):
        exact(f"lw_strengths_full{n}.json")
    print("form with the 54 terms' tables = old form within 1e-6 W m-2; exact tests of 54x, B1, B2 passed")


if __name__ == "__main__":
    import lw_b_form  # one module only, not a second copy as __main__
    lw_b_form.test()
