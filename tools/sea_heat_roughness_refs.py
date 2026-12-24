#!/usr/bin/env python3
"""Published roughness lengths for heat and vapour over water, side by side (docs/plans/sea-heat-roughness.md).

  neutral              10 m neutral coefficients of the published forms on the model's own momentum
                       roughness, at 0.1, 1 and 10 bar, and their distance from COARE 3.0.
  a4 COAREDIR          pass rule A4 and A5: the model's present and "smooth" laws beside COARE 3.0,
                       COARE 3.5 (NOAA PSL's code in COAREDIR) and CAM 3.0, same air at 10 m.

  storms               C_H/C_D and C_E/C_D at 10-40 m/s.
  predict K N          both laws on the saved hourly air of the gate year (part K of N), open sea;
  predict-report N     its table: change of sensible heat and evaporation with the air held.

Only `predict` reads model output (saved data). Nothing is fitted.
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


def model_ch(us, ts, d, qs, ps, z, law, m):
    """C_H and |V| of the model over open water (surface_flux.rs) for winds `us`; sea - air = d in
    potential temperature, air humidity 0.8 qs. law: "momentum" (present) or "smooth"."""
    q = 0.8 * qs
    tl = ts - d - G * z / m.CP
    w = np.sqrt(us * us + 1)
    tv = tl * (1 + 0.608 * q)
    sva, svs = m.CP * tv + G * z, m.CP * ts * (1 + 0.608 * qs)
    ri = G * z * (sva - svs) / (svs * w * w)
    n = nu(tl, ps, m.RD * (1 + 0.608 * q))
    u = 0.03 * w
    for _ in range(401):
        z0 = np.maximum(1.5e-5, 0.018 * u * u / G)
        lm = np.log(z / z0)
        cn = (K / lm) ** 2
        cd = cn * m.louis(ri, cn, z / z0, 7.4)
        u = 0.5 * u + 0.5 * np.sqrt(cd * w * us)
    film = n / np.maximum(np.sqrt(cd) * w, K / lm)
    lh = np.log(z / (0.40 * film)) if law == "smooth" else lm
    return K * K / (lm * lh) * m.louis(ri, cn, z / z0, 5.3), w


def coare_variant(src, z0h):
    """NOAA's coare35vn with another rule for the scalar roughness; the rest is untouched."""
    old = "np.minimum(1.6e-4, 5.8e-5/rr**0.72)"
    assert src.count(old) == 1
    c = importlib.util.module_from_spec(importlib.util.spec_from_loader("c", None))
    exec(src.replace(old, z0h), c.__dict__)
    return c.coare35vn


def a4(coaredir):
    """Pass rule A4 and A5: the present and the smooth law beside COARE 3.0, COARE 3.5 and CAM 3.0."""
    sys.path[:0] = [coaredir, os.path.dirname(os.path.abspath(__file__))]
    import coare35vn
    import meteo
    import surface_heat_split as m

    src = open(coare35vn.__file__).read()
    c30 = coare_variant(src, "np.minimum(1.1e-4, 5.5e-5/rr**0.6)")  # eq. 28 of the paper
    c_smooth = coare_variant(src, "0.40*visa/usr")
    us, ts, ps, z = np.array([2, 3, 5, 8, 10, 15, 20.0]), 285.0, 101325.0, 10.0
    qs = 0.98 * float(m.qsat(np.array([ts]), ps)[0])
    q = 0.8 * qs
    print(f"q_s {qs!r}; for the_tool_holds_this_law: U, sea - air, C_H momentum, C_H smooth")
    for u, d in ((2, -5.0), (5, -1.0), (15, -2.0), (3, 1.0), (10, 2.0), (20, 5.0)):
        v = [float(model_ch(np.array([float(u)]), ts, d, qs, ps, z, law, m)[0][0]) for law in ("momentum", "smooth")]
        print(f"    ({u}.0, {d}, {v[0]!r}, {v[1]!r}),")
    print("transfer velocity / U10 x 1000: present, smooth, smooth with COARE's stability | COARE 3.0, COARE 3.5, CAM 3.0 | ln distance outside the three")
    ok = {}
    for sign, name in ((-1, "stable"), (1, "unstable")):
        dist = []
        for d in (1.0, 2.0, 5.0):
            d *= sign
            one = np.ones_like(us)
            tl = ts - d - G * z / m.CP
            own = [c * w for c, w in (model_ch(us, ts, d, qs, ps, z, law, m) for law in ("momentum", "smooth"))]
            ta, pmb = tl * one, ps / 100
            rh = 100 * q * pmb / (0.622 + 0.378 * q) / meteo.qsat(ta - 273.15, pmb)
            rho = ps / (287.1 * ta * (1 + 0.61 * q))
            kw = dict(P=pmb, Rs=0, Rl=350, zu=z, zt=z, zq=z, jcool=0)
            own_c, *r = [f(us, ta - 273.15, rh, ts * one - 273.15, **kw)[:, 2] / (rho * 1004.67 * d) for f in (c_smooth, c30, coare35vn.coare35vn)]
            own.append(own_c)
            r.append(m.cam3_law(ts * one, ta, q * one, us, z, ps)[0] / (ps / (m.RD * ta * (1 + 0.608 * q)) * m.CP * d))
            r = np.array(r)
            x = np.array([np.maximum(0, np.maximum(np.log(a / r.max(0)), np.log(r.min(0) / a))) for a in own])
            dist.append(x)
            print(f" sea - air {d:+.0f} K")
            for i, v in enumerate(us):
                f = lambda a: " ".join(f"{y / v * 1e3:5.2f}" for y in a[:, i])
                print(f"  U {v:3.0f} | {f(np.array(own))} | {f(r)} | " + " ".join(f"{y:4.2f}" for y in x[:, i]))
        x = np.array(dist)[:, :, 2:]  # 5-20 m/s
        mean, worst = x.mean((0, 2)), (x[:, 1] - x[:, 0]).max()
        ok[name] = mean[1] <= 0.10 and worst <= 0.05
        ok[name + ", COARE's stability"] = mean[2] <= 0.10
        print(f" {name}, U 5-20: mean distance present {mean[0]:.3f}, smooth {mean[1]:.3f}, smooth with COARE's stability {mean[2]:.3f}; smooth farther out than present by at most {worst:+.3f}")
    print("A4", "PASS" if ok["stable"] and ok["unstable"] else "FAIL", {k: bool(v) for k, v in ok.items()})


OUT = f"{os.path.dirname(os.path.dirname(os.path.abspath(__file__)))}/out/sea-heat-roughness"
FIELDS = ["h0", "e0", "h1", "e1", "h0_stable", "h1_stable", "stable", "u10"]


def predict(k, n):
    """Both laws on the gate year's saved hourly air (every fifth hour), open sea; part k of n."""
    sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
    import surface_heat_split as m

    run = "gate"
    t0, t1 = m.RUNS[run][1:]
    sel = np.arange(0, m.n_records(run), 5)[k::n]
    sea, orog = m.classes(run)["sea"], m.static(run, "orog")
    acc, cnt = np.zeros((len(FIELDS), 12, 64, 128)), np.zeros((12, 64, 128))
    for part in np.array_split(sel, max(1, len(sel) // 40)):
        tas, days = m.weather(run, "tas", part)
        ok = (days > t0) & (days <= t1)
        if not ok.any():
            continue
        part, tas, days = part[ok], tas[ok], days[ok]
        huss, u, v, psl = (m.weather(run, x, part)[0] for x in ("huss", "uas", "vas", "psl"))
        mon = np.minimum(((days / m.YEAR) % 1 * 12).astype(int), 11)
        o = sea[mon]
        idx = np.nonzero(o)
        ts, ta, q, w10 = m.sst_at(run, days)[o], tas[o], huss[o], np.hypot(u, v)[o]
        ps = psl[o] * np.exp(-m.G * orog[idx[1], idx[2]] / (m.RD * ta))
        s = m.model_law(ts, ta, q, w10, ps)
        # the smooth lengths on the lowest level that the present law attaches to the saved air
        tl = s["thl"] - m.G * s["za"] / m.CP
        tv = tl * (1 + 0.608 * s["ql"])
        w = np.sqrt(s["ul"] ** 2 + 1)
        qs = m.SALT * m.qsat(ts, ps)
        sva, svs = m.CP * tv + m.G * s["za"], m.CP * ts * (1 + 0.608 * qs)
        ri = m.G * s["za"] * (sva - svs) / (svs * w * w)
        z0 = np.maximum(1.5e-5, 0.018 * s["us"] ** 2 / m.G)
        lm = np.log(s["za"] / z0)
        cn = (K / lm) ** 2
        rho = ps * m.SIGMA_L / (m.RD * tv)
        us = np.maximum(np.sqrt(cn * m.louis(ri, cn, s["za"] / z0, 7.4)) * w, K / lm)
        film = nu(tl, ps * m.SIGMA_L, m.RD * tv / tl) / us
        a = rho * w * K * K / lm * m.louis(ri, cn, s["za"] / z0, 5.3)
        st = (s["il"] > 0) * 1.0
        h1 = a / np.log(s["za"] / (0.40 * film)) * m.CP * (ts - s["thl"])
        e1 = a / np.log(s["za"] / (0.62 * film)) * m.LV * (qs - s["ql"])
        r = [s["h"], s["le"], h1, e1, s["h"] * st, h1 * st, st, w10]
        good = np.all(np.isfinite(r), axis=0)
        f = np.ravel_multi_index((mon[idx[0]], idx[1], idx[2]), cnt.shape)[good]
        cnt += np.bincount(f, minlength=cnt.size).reshape(cnt.shape)
        for i, x in enumerate(r):
            acc[i] += np.bincount(f, x[good], cnt.size).reshape(cnt.shape)
    os.makedirs(OUT, exist_ok=True)
    np.savez_compressed(f"{OUT}/predict_{k}of{n}.npz", acc=acc, cnt=cnt)


def predict_report(n):
    sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
    import surface_heat_split as m

    d = [np.load(f"{OUT}/predict_{k}of{n}.npz") for k in range(n)]
    acc, cnt = sum(x["acc"] for x in d), sum(x["cnt"] for x in d)
    with np.errstate(all="ignore"):
        r = dict(zip(FIELDS, acc / cnt))
    lat, _ = m.latlon()
    wt, sea = m.weights() / 12, m.classes("gate")["sea"]
    shf, lhf = m.clim("gate", "shf"), m.clim("gate", "lhf")
    print("open sea, gate year, saved air held; W m-2: saved | present law | smooth | change")
    for nm, a, b in [("all", -90, 90), ("60S-60N", -60, 60), ("60S-40S", -60, -40), ("40S-20S", -40, -20), ("20S-20N", -20, 20), ("20N-40N", 20, 40), ("40N-60N", 40, 60)]:
        w = wt * sea * ((lat > a) & (lat < b))[None, :, None] * (cnt > 0)
        M = lambda x: m.mean(x, w)
        h, e = (M(r[x + "0"]) for x in "he")
        print(f"{nm:8s} share {w.sum():.3f} wind {M(r['u10']):4.1f} stable {M(r['stable']):.2f} | H {M(shf):6.1f} | {h:6.1f} | {M(r['h1']):6.1f} | {M(r['h1']) - h:+5.1f} (stable air {M(r['h1_stable'] - r['h0_stable']):+5.1f})"
              f" || LE {M(lhf):6.1f} | {e:6.1f} | {M(r['e1']):6.1f} | {M(r['e1']) - e:+5.1f} ({100 * (M(r['e1']) / e - 1):+5.1f} %)")
    w = wt * sea * (cnt > 0)
    glob, mm = np.sum(lhf * wt), 86400 / m.LV
    de, dh = (np.nansum((r[x + "1"] - r[x + "0"]) * w) for x in "eh")
    print(f"globe: latent {glob:.1f} W m-2 ({glob * mm:.2f} mm/day); the open sea changes it by {de:+.1f} W m-2 ({de * mm:+.2f} mm/day, {100 * de / glob:+.1f} %), sensible {dh:+.1f}")
    ratio = m.mean(r["e1"], w) / m.mean(r["e0"], w)
    dc = np.sum(lhf * wt * m.classes("gate")["coast"] * (1 - m.static("gate", "land"))) * (ratio - 1)
    print(f"water in coastal cells, NOT computed, only scaled by the open sea's ratio {ratio:.3f}: {dc:+.1f} W m-2 ({dc * mm:+.2f} mm/day)")


def storms():
    n = nu(300.0, 1e5)
    print("neutral, 10 m, 300 K, 1000 hPa, x 1000: U10 | C_D = present C_H = C_E | smooth C_H, C_E | C_H/C_D, C_E/C_D (present: 1)")
    for u10 in (10, 15, 20, 25, 30, 35, 40):
        z, u = momentum(u10, n)
        c = coef(z, z)
        h, q = (coef(z, x) for x in FORMS["smooth"](z, u, n))
        print(f"  {u10} | {c:.2f} | {h:.2f} {q:.2f} | {h / c:.2f} {q / c:.2f}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["neutral"]:
        neutral()
    elif sys.argv[1:2] == ["a4"] and len(sys.argv) == 3:
        a4(sys.argv[2])
    elif sys.argv[1:2] == ["predict"] and len(sys.argv) == 4:
        predict(int(sys.argv[2]), int(sys.argv[3]))
    elif sys.argv[1:2] == ["predict-report"] and len(sys.argv) == 3:
        predict_report(int(sys.argv[2]))
    elif sys.argv[1:] == ["storms"]:
        storms()
    else:
        sys.exit(__doc__)
