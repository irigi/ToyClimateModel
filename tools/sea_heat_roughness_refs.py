#!/usr/bin/env python3
"""Published roughness lengths for heat and vapour over water, side by side (docs/plans/sea-heat-roughness.md).

  neutral              10 m neutral coefficients of the published forms on the model's own momentum
                       roughness, at 0.1, 1 and 10 bar, and their distance from COARE 3.0.
  stratified COAREDIR  the model's PRESENT law beside COARE 3.0, COARE 3.5 (NOAA PSL's code in COAREDIR)
                       and CAM 3.0, same air at 10 m. The proposed form is not in this part.

No model output is read, nothing is fitted.
"""
import importlib.util
import os
import sys

import numpy as np

K, G = 0.4, 9.80616


def nu(t, p, r=287.04):
    """mu(T)/rho; mu as in rain_evaporation_ifs.rs (ECMWF code dwarf-p-cloudsc)."""
    return 1.717e-5 * (t / 273) ** 1.5 * 393 / (t + 120) * r * t / p


# (z0m, u*, nu) -> (z0h, z0q)
FORMS = {
    "now": lambda z, u, n: (z, z),
    "smooth": lambda z, u, n: (0.40 * n / u, 0.62 * n / u),  # IFS Cy41r2 eq. 3.26
    "zeng": lambda z, u, n: (z * np.exp(2.57 - 2.67 * (z * u / n) ** 0.25),) * 2,  # Brunke et al. 2003, A36
    "f03_35": lambda z, u, n: (z * np.exp(3.4 - 3.5 * (z * u / n) ** 0.25),) * 2,  # Fairall et al. 2003, eq. 35
    "coare30": lambda z, u, n: (min(1.1e-4, 5.5e-5 * (z * u / n) ** -0.6),) * 2,  # eq. 28
    "coare35": lambda z, u, n: (min(1.6e-4, 5.8e-5 * (z * u / n) ** -0.72),) * 2,  # NOAA's code
}


def momentum(u10, n, alpha=0.018, viscous=False):
    """z0m, u* at neutral wind u10: the model's (floor 1.5e-5 m) or Smith's (0.11 nu/u*)."""
    u = 0.03 * u10
    for _ in range(200):
        z = alpha * u * u / G + 0.11 * n / u if viscous else max(1.5e-5, alpha * u * u / G)
        u = K * u10 / np.log(10 / z)
    return z, u


def coef(z0m, z0x):
    return 1e3 * K * K / np.log(10 / z0m) / np.log(10 / z0x)


def coare30(u10, n):
    z, u = momentum(u10, n, 0.011 + np.clip((u10 - 10) / 8, 0, 1) * 0.007, True)
    return coef(z, FORMS["coare30"](z, u, n)[1])


def neutral():
    for p in (1e4, 1e5, 1e6):
        n = nu(288.15, p)
        print(f"\n{p / 1e5:g} bar, nu {n:.3e}; C_H/C_E x 1000\n  U10  Rr       C_D  " + "  ".join(f"{k:>9}" for k in FORMS))
        for u10 in (1, 2, 3, 5, 8, 10, 13, 15, 18, 20, 25, 30):
            z, u = momentum(u10, n)
            c = ["%4.2f/%4.2f" % tuple(coef(z, x) for x in f(z, u, n)) for f in FORMS.values()]
            print(f"{u10:5} {z * u / n:7.2f} {coef(z, z):5.2f}  " + "  ".join(c))
    n = nu(288.15, 101325)
    print("\nper cent from COARE 3.0 (its own momentum roughness), 1013 hPa: heat | vapour")
    for k, f in FORMS.items():
        d = np.array([[100 * (coef(z, x) / coare30(u10, n) - 1) for x in f(z, u, n)] for u10 in range(1, 21) for z, u in [momentum(u10, n)]])
        r = [f"rms {np.sqrt((d[s, i] ** 2).mean()):5.1f} max {abs(d[s, i]).max():5.1f}" for i in (0, 1) for s in (slice(0, 10), slice(10, 20))]
        print(f"{k:>8}: 1-10 {r[0]}, 11-20 {r[1]} | 1-10 {r[2]}, 11-20 {r[3]}")


def stratified(coaredir):
    sys.path[:0] = [coaredir, os.path.dirname(os.path.abspath(__file__))]
    import coare35vn
    import meteo
    import surface_heat_split as m

    src = open(coare35vn.__file__).read()
    old = "np.minimum(1.6e-4, 5.8e-5/rr**0.72)"
    assert old in src
    c30 = importlib.util.module_from_spec(importlib.util.spec_from_loader("c30", None))
    exec(src.replace(old, "np.minimum(1.1e-4, 5.5e-5/rr**0.6)"), c30.__dict__)  # eq. 28 of the paper
    us, ts, ps, z = np.array([2, 3, 5, 8, 10, 15, 20.0]), 285.0, 101325.0, 10.0
    qs = 0.98 * m.qsat(np.array([ts]), ps)
    q = 0.8 * qs
    print("transfer velocity / U10 x 1000: present, COARE 3.0, COARE 3.5, CAM 3.0; ln distance of the present law outside them")
    for sign in (-1, 1):
        dist = []
        for d in (1.0, 2.0, 5.0):
            d *= sign
            one = np.ones_like(us)
            thl = ts - d
            tl = thl - G * z / m.CP
            w = np.hypot(us, 1)
            sva, svs = m.CP * tl * (1 + 0.608 * q) + G * z, m.CP * ts * (1 + 0.608 * qs)
            ri = G * z * (sva - svs) / (svs * w * w)
            u = 0.03 * w
            for _ in range(200):
                z0 = np.maximum(1.5e-5, 0.018 * u * u / G)
                cn = (K / np.log(z / z0)) ** 2
                u = 0.5 * u + 0.5 * np.sqrt(cn * m.louis(ri, cn, z / z0, 7.4) * w * us)
            a = cn * m.louis(ri, cn, z / z0, 5.3) * w
            ta, pmb = tl * one, ps / 100
            rh = 100 * q * pmb / (0.622 + 0.378 * q) / meteo.qsat(ta - 273.15, pmb)
            rho = ps / (287.1 * ta * (1 + 0.61 * q))
            kw = dict(P=pmb, Rs=0, Rl=350, zu=z, zt=z, zq=z, jcool=0)
            r = [f(us, ta - 273.15, rh, ts * one - 273.15, **kw)[:, 2] / (rho * 1004.67 * d) for f in (c30.coare35vn, coare35vn.coare35vn)]
            r.append(m.cam3_law(ts * one, ta, q * one, us, z, ps)[0] / (ps / (m.RD * ta * (1 + 0.608 * q)) * m.CP * d))
            r = np.array(r)
            x = np.maximum(0, np.maximum(np.log(a / r.max(0)), np.log(r.min(0) / a)))
            dist.append(x[2:])
            print(f" sea - air {d:+.0f} K")
            for i, v in enumerate(us):
                print(f"  U {v:3.0f} | {a[i] / v * 1e3:5.2f} | " + " ".join(f"{y / v * 1e3:5.2f}" for y in r[:, i]) + f" | {x[i]:4.2f}")
        print(" stable" if sign < 0 else " unstable", f"mean distance, U 5-20: {np.mean(dist):.3f}, largest {np.max(dist):.2f}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["neutral"]:
        neutral()
    elif sys.argv[1:2] == ["stratified"] and len(sys.argv) == 3:
        stratified(sys.argv[2])
    else:
        sys.exit(__doc__)
