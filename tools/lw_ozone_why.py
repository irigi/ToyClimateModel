#!/usr/bin/env python3
"""After row O2 was read: whose is the error at 7 hPa? One mean profile, ozone between 980 and 1080 cm-1 alone (no CO2, no vapour, black ground).
A reading without a verdict; it changes no strength and no class.

    PY tools/lw_ozone_why.py O3DIR

Mean of the saved tropical columns (20S-20N) and their ozone. Heating at 7, 20, 50 hPa and outgoing flux: lines one by one with four angles; the same
lines with the form's one slant (1.66); three classes as in the form; and RRTMG's band around 9.6 um in the same bare air."""
import json, sys
import numpy as np
import lw_entry as en
import lw_ozone_lines as oz
import lw_judge as j
from lbl_ref import NA, planck
from lw_fewband import D, cooling
from lw_strengths import kappa


def flux(tau, B, Bs, w, per):
    """up, down at the half levels, sum over the points; per: list of (slant, weight)."""
    L, out = len(tau), np.zeros((2, len(tau) + 1))
    for s, a in per:
        tr, i = np.exp(-tau * s), np.zeros(tau.shape[1])
        for l in range(L):
            i = i * tr[l] + B[l] * (1 - tr[l])
            out[1, l + 1] += a * (w * i).sum()
        i = Bs.copy()
        out[0, L] += a * (w * i).sum()
        for l in range(L - 1, -1, -1):
            i = i * tr[l] + B[l] * (1 - tr[l])
            out[0, l] += a * (w * i).sum()
    return out


def main(d):
    import radiation_attrib as ra
    cols, lat, w, p, _, g, _ = en.earth()
    s = np.abs(lat) <= 20
    m = lambda k: np.average([c[k] for c, a in zip(cols, s) if a], axis=0, weights=w[s])
    ph, t, ts = m("ph"), m("t"), float(m("ts"))
    o = np.average([ra.ozone_profile(c["lat"], a) for c, a, b in zip(cols, p, s) if b], axis=0, weights=w[s])
    pm = 0.5 * (ph[1:] + ph[:-1])
    u = np.diff(ph) / g / 28.965e-3 * NA / 1e4 * o
    O, nu = oz.Ozone(d), np.arange(980.00125, 1080, 0.0025)
    K = np.array([O.k(nu, a, b) for a, b in zip(t, pm)])
    B, Bs = np.array([planck(nu, a) for a in t]), planck(nu, ts)
    x, a = np.polynomial.legendre.leggauss(4)
    four, one = [(2 / (1 + y), b * (1 + y) / 2) for y, b in zip(x, a)], [(D, 1.0)]
    dn = np.full(nu.size, 0.0025)
    F = {"lines, four angles": flux(K * u[:, None], B, Bs, dn, four), "lines, one slant 1.66": flux(K * u[:, None], B, Bs, dn, one)}
    r = [y for y in json.load(open(oz.HERE / "lw_strengths_ozone.json"))["res"] if y["lo"] == 980]
    e = lambda q: np.array([np.interp(q, y["t"], y["emission"]) for y in r])
    tot, tots = B.sum(1) * 0.0025, Bs.sum() * 0.0025
    k3 = np.stack([kappa(y, pm, t) for y in r], 1)
    F["three classes, 1.66"] = flux(k3 * u[:, None], (e(t).T * tot[:, None]), e(ts) * tots, np.ones(3), one)
    # classes of the exact spectrum at every state, more of them: what does the number of classes alone do?
    for cut in ([0.2, 0.6], [0.1, 0.4, 0.7], [0.05, 0.2, 0.5, 0.7], list(np.arange(0.05, 1, 0.05))):
        k = np.zeros((len(t), len(cut) + 1))
        E = np.zeros_like(k)
        for l in range(len(t)):
            for c, y in enumerate(oz.classes(K[l], B[l], cut)):
                k[l, c], E[l, c] = oz.v.own(K[l, y], B[l, y]), B[l, y].sum() * 0.0025
        es = np.array([Bs[y].sum() * 0.0025 for y in oz.classes(K[np.argmin(abs(pm - 5e3))], Bs, cut)])
        F["%d classes at each state, 1.66" % (len(cut) + 1)] = flux(k * u[:, None], E, es, np.ones(len(cut) + 1), one)
    z = dict(ph=ph[None], t=t[None], q=0 * t[None], ts=np.array([ts]), g=np.array([g]))
    F["RRTMG, all bands, bare air"] = (j.rrtmg(z, 0.0, trace=False, o3=o[None]) - j.rrtmg(z, 0.0, trace=False))[0]
    print("mean tropical profile, ozone %.0f DU" % (u.sum() / 2.6867e16), "\n%-34s %9s   heating at 7, 20, 50 hPa [K/day]" % ("", "outgoing"))
    for n, f in F.items():
        h = en.at_heights(-cooling(f[None], ph[None], np.array([g])), pm[None] / 100)[0]
        base = 0 if "RRTMG" in n else tots
        print("%-34s %+9.2f   %s" % (n, f[0, 0] - base, " ".join("%+.3f" % v for v in h)))


if __name__ == "__main__":
    main(sys.argv[1])
