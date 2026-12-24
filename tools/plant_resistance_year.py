#!/usr/bin/env python3
"""Would a resistance of plants lower the year's evaporation of land? (question 292)
Method, limits and what is left out: docs/plans/plant-resistance-year.md.

Saved gate year only: the offline bucket of question 254b (potential_evaporation_share.py), with the transfer
factor beta replaced by k = beta [(1 - c) + c r_a/(r_a + r_s)], c the plant cover (Milly & Shmakin 2002a, eq. 25; the
weighting by cover is ours). Rain and net radiation held. "Air answers": the temperature and humidity near 850 hPa are
held instead of those of the lowest level, a resistance R in series, taken from the model's own humidity drop.

    plant_resistance_year.py            r_s = 0 only: the validation
    plant_resistance_year.py --rs 67    after the limits are committed
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import potential_evaporation_share as pe  # noqa: E402
import surface_heat_split as sh  # noqa: E402

LV, CP, RD, CAP, WK, M12 = pe.LV, pe.CP, pe.RD, pe.CAP, pe.WK, pe.MONTHS
D2W = LV / 86400
LIMIT_E, LIMIT_Q = 0.05, 0.05  # relative, evaporation; absolute, runoff share


def kprime(b, g, ra, rt):
    """Transfer factor between the skin and the held air: beta b, plant factor g, r_a, resistance above rt."""
    k = b * g
    return k * (ra + rt) / (ra + k * rt)


def bucket(inp, epw, zeta, g, ra, rt, mon, w0, ok):
    """Daily bucket in 3 h steps, the year repeated until the water returns; monthly evaporation, runoff, water."""
    w = w0.copy()
    for year in range(60):
        start = w.copy()
        e_m, r_m, w_m, n = np.zeros((12, *w.shape)), np.zeros((12, *w.shape)), np.zeros((12, *w.shape)), np.zeros(12)
        for d, m in enumerate(mon):
            for _ in range(8):
                k = kprime(np.clip(w / WK, 0, 1), g[m], ra[m], rt[m])
                e = np.minimum(k * (1 + zeta[m]) / (1 + zeta[m] * k) * epw[m] / 8, w)
                w = w - e + inp[d] / 8
                r = np.maximum(w - CAP, 0)
                w = w - r
                e_m[m] += e
                r_m[m] += r
            w_m[m] += w
            n[m] += 1
        if np.abs(w - start)[ok].max() < 0.1:
            break
    n = n[:, None, None]
    return e_m / n, r_m / n, w_m / n, year + 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rs", type=float, nargs="*", default=[])
    a = ap.parse_args()
    run = pe.RUN
    ref, m = sh.land_ref(), sh.land_state(run)
    lat, lon = sh.latlon()
    LA, LO = np.meshgrid(lat, (lon + 180) % 360 - 180, indexing="ij")
    A = sh.weights()
    ok = (sh.static(run, "land") >= 0.99) & (LA > -60) & (ref["cov"].mean(0) > 0.5) & np.isfinite(ref["le"].mean(0))
    ts, ps, u, huss = (sh.clim(run, k) for k in ("ts", "ps", "sfcwind", "huss"))
    evap = sh.clim(run, "evap") * 86400
    yr = lambda x: np.tensordot(M12, x, 1)

    # plant cover: 1 - bare or sparse - permanent ice, Copernicus 2019 (built-up land and lakes inside a cell count as covered)
    bare = np.load(f"{sh.ROOT}/out/bare-soil/class60_t42.npz")["share"]
    fo = np.load(f"{sh.ROOT}/out/bare-soil/forest_t42.npz")["counts"]
    ice = fo[..., 2] / np.maximum(fo.sum(-1), 1e-9)
    cover = np.clip(1 - bare - ice, 0, 1)

    p, dsn, nd, day0 = pe.daily_water()
    edges = np.cumsum(M12) * 365.25
    month = lambda d: np.minimum(np.searchsorted(edges, np.asarray(d) % 365.25, side="right"), 11)
    mon = month(day0 + np.arange(nd))
    inwin = lambda n: [(d, np.load(f).astype(float)) for d, f in sh.field_times(run, n) if sh.RUNS[run][1] <= d <= sh.RUNS[run][2]]
    ft = inwin("mrso")
    fm = month([d for d, _ in ft])
    beta5 = [np.clip(w / WK, 0, 1) for _, w in ft]
    bymon = lambda x: np.array([np.mean([v for v, k in zip(x, fm) if k == i], 0) for i in range(12)])
    beta = bymon(beta5)
    fs = m["snw"] / (m["snw"] + pe.SNOW)
    zeta = (sh.qsat(ts + 0.5, ps) - sh.qsat(ts - 0.5, ps)) * LV / CP
    beff = fs + (1 - fs) * beta
    soil = np.maximum(evap, 0) * np.where(beff > 0, (1 - fs) * beta / np.maximum(beff, 1e-9), 0)
    snowev = np.maximum(evap, 0) - soil
    dew = np.maximum(-evap, 0)
    inp = np.maximum(p - dsn - snowev[mon], 0) + dew[mon]

    # r_a between the ground and the lowest level, neutral, from the saved 10 m wind
    rho = ps / (RD * ts)
    z1 = 63.0
    u1 = np.sqrt((u * np.log(z1 / 0.1) / np.log(10 / 0.1)) ** 2 + 1)
    ra_n = np.log(z1 / 0.1) * np.log(z1 / 0.01) / (0.4**2 * u1)
    # the mixing above: humidity drop from 2 m to sigma 0.87 over the evaporation, model's own year
    q8 = bymon([q[22] for _, q in inwin("q")])
    drop, ev = np.maximum(huss - q8, 0), evap / 86400
    y_drop, y_ev = yr(rho * drop), yr(ev)
    rt_y = np.where(y_ev * LV > 10, y_drop / np.maximum(y_ev, 1e-9), np.nan)
    rt_med = float(np.nanmedian(rt_y[ok]))
    rt = np.broadcast_to(np.clip(np.where(np.isfinite(rt_y), rt_y, rt_med), 20, 1000), ts.shape)

    dry = yr(ref["rn"]) / np.maximum(yr(ref["p"]), 0.5)
    n_, s1, n1, w1, e1 = next(b for b in sh.BOXES if b[0] == "Europe")
    eu = ok & (LA >= s1) & (LA <= n1) & (LO >= w1) & (LO <= e1)
    cls = {"all land": ok, "wet < 1": ok & (dry < 1), "middle 1-3": ok & (dry >= 1) & (dry <= 3), "dry > 3": ok & (dry > 3),
           "50-90 N": ok & (LA > 50), "20-50 N": ok & (LA > 20) & (LA <= 50), "20 S-20 N": ok & (abs(LA) <= 20), "60-20 S": ok & (LA < -20), "Europe": eu}
    M = lambda x, k: float(np.average(x[k], weights=A[k]))
    MM = lambda x, k: (x[:, k] * A[k]).sum(1) / A[k].sum()
    mrro = sh.clim(run, "mrro") * 86400
    P = m["p"] / D2W
    print(f"plant cover, all land {M(cover, ok):.2f}; r_a neutral {M(yr(ra_n), ok):.0f} s/m; resistance above, median {rt_med:.0f} s/m, 10/90 % "
          f"{np.nanpercentile(rt_y[ok], 10):.0f}/{np.nanpercentile(rt_y[ok], 90):.0f}")

    one, zero = np.ones_like(ts), np.zeros_like(ts)
    airs = {"air held": (ra_n, zero), "air held, r_a halved": (ra_n / 2, zero), "air answers": (ra_n, rt), "air answers, r_a halved": (ra_n / 2, rt)}
    good, base = True, {}
    for name, (ra, rtop) in airs.items():
        f5 = []
        for b, i in zip(beta5, fm):
            k = kprime(b, 1.0, ra[i], rtop[i])
            f5.append(k * (1 + zeta[i]) / (1 + zeta[i] * k))
        f0 = bymon(f5)
        epw = np.where(f0 > 1e-4, soil / np.maximum(f0, 1e-4), 0)
        for rs in [0.0, *a.rs]:
            g = one if rs == 0 else (1 - cover) + cover * ra / (ra + rs)
            e, r, w, ny = bucket(inp, epw, zeta, g, ra, rtop, mon, ft[0][1], ok)
            le = (e + snowev - dew) * D2W
            if rs == 0:
                base[name] = (le, r)
            print(f"\n== {name}, r_s {rs:.0f} s/m ({ny} years to return)" + (": VALIDATION" if rs == 0 else f"; mean plant factor {M(yr(g), ok):.2f}"))
            print(f"{'group':12s} cells |  LE model  r_s=0   here   change     %  ref  | runoff/rain model  r_s=0  here  ref | water model here")
            for n, k in cls.items():
                L, L0, L1 = M(yr(m["le"]), k), M(yr(base[name][0]), k), M(yr(le), k)
                q = [M(yr(x), k) / M(yr(P), k) for x in (mrro, base[name][1], r)]
                oro = M(np.minimum(yr(ref["le"]), yr(ref["p"])), k)
                flag = ""
                if rs == 0:
                    bad = abs(L1 / L - 1) > LIMIT_E or abs(q[2] - q[0]) > LIMIT_Q
                    good &= not bad
                    flag = f"  E {L1 / L - 1:+.3f} runoff {q[2] - q[0]:+.3f} " + ("MISSED" if bad else "ok")
                print(f"{n:12s} {k.sum():5d} | {L:7.1f} {L0:7.1f} {L1:7.1f} {L1 - L0:+7.1f} {100 * (L1 / L0 - 1):+6.1f} {oro:5.1f} | {q[0]:9.2f} {q[1]:9.2f} {q[2]:6.2f} "
                      f"{1 - oro / M(yr(ref['p']), k):5.2f} | {M(yr(m['w']), k):5.0f} {M(yr(w), k):5.0f}{flag}")
            f = lambda x: " ".join(f"{v:6.1f}" for v in x)
            print(f"Europe by month: LE model {f(MM(m['le'], eu))}\n                 LE here  {f(MM(le, eu))}\n                 LE ref   {f(MM(ref['le'], eu))}\n                 W here   {f(MM(w, eu))}")
    print("\nvalidation:", "met" if good else "MISSED")


if __name__ == "__main__":
    main()
