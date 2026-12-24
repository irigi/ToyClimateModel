#!/usr/bin/env python3
"""How much of the land's excess evaporation comes from beta at the actual surface temperature
(Milly 1992, J. Climate 5, 209-226)? Limits and method: docs/plans/land-soil-resistance.md, section 11.

Saved output of the gate year only. The bucket experiment is Milly's section 6: one bucket per
cell with the saved rain, once with the model's rule, once with beta against E_p(T_w), eqs. 22-23.

    potential_evaporation_share.py [--bare out/bare-soil/class60_t42.npz]
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import surface_heat_split as sh  # noqa: E402

LV, CP, RD, SB = 2.5e6, 1004.64, 287.04, 5.670374e-8
CAP, WK, SNOW = 150.0, 112.5, 8.8  # the model's bucket and snow-cover scale
RUN = "gate"
MONTHS = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]) / 365.25
CONTINENTS = {  # Rodell et al. (2015), Table 3, balanced P and Q [mm/day]
    "North America": (2.02, 0.90), "South America": (4.57, 1.90), "Eurasia": (1.98, 0.82),
    "Africa": (1.89, 0.35), "Australia": (1.42, 0.49)}


def continent(lat, lo):
    """Rough boxes; only pure land cells are counted."""
    na = (lo < -30) & (lat > 12.5)
    sa = (lo < -30) & (lat <= 12.5)
    af = (lo >= -20) & (lo < 52) & (lat < 37) & ~((lo > 33) & (lat > 12.5) & (lat > 30 - (lo - 33) * 1.75)) & ~((lat > 30.5) & (lo > 12) & (lat > 34))
    au = (lo > 110) & (lat < -10.5)
    eu = (lo > -20) & ~af & (lat > 5)
    return {"North America": na, "South America": sa, "Eurasia": eu & ~na, "Africa": af, "Australia": au}


def daily_water():
    """Daily water into the soil [kg m-2 day-1]: precipitation minus growth of the snow minus sublimation
    (added later); snow at the end of each day."""
    n = sh.n_records(RUN)
    p, days = sh.weather(RUN, "precip", np.arange(n))
    nd = len(p) // 24
    p = p[: nd * 24].reshape(nd, 24, 64, 128).mean(1) * 86400
    s, _ = sh.weather(RUN, "snw", np.arange(0, nd * 24, 24))
    return p, np.concatenate([np.diff(s, axis=0), (s[:1] - s[-1:]) * 0]), nd, days[0]


def bucket(inp, ep, zeta, potential, w0, ok):
    """Daily bucket, implicit in beta; `ep` = E_p(T_w), daily. Year repeated until W returns."""
    w = w0.copy()
    for year in range(60):
        start, e_sum, r_sum, wm = w.copy(), 0.0, 0.0, 0.0
        for d in range(len(inp)):
            z = zeta[d]
            for _ in range(8):  # sub-steps of 3 h
                b = np.clip(w / WK, 0, 1)
                f = 1.0 if potential else (1 + z) / (1 + z * b)
                e = np.minimum(b * f * ep[d] / 8, w)
                w = w - e + inp[d] / 8
                r = np.maximum(w - CAP, 0)
                w = np.maximum(w - r, 0)
                e_sum, r_sum = e_sum + e, r_sum + r
            wm = wm + w
        if np.abs(w - start)[ok].max() < 0.1:
            break
    return e_sum / len(inp), r_sum / len(inp), wm / len(inp), year + 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bare")
    ap.add_argument("--json")
    a = ap.parse_args()
    ref, m = sh.land_ref(), sh.land_state(RUN)
    lat, lon = sh.latlon()
    lo = (lon + 180) % 360 - 180
    LA, LO = np.meshgrid(lat, lo, indexing="ij")
    A = sh.weights()
    ok = (sh.static(RUN, "land") >= 0.99) & (LA > -60) & (ref["cov"].mean(0) > 0.5) & np.isfinite(ref["le"].mean(0))
    ts, ps, u = (sh.clim(RUN, k) for k in ("ts", "ps", "sfcwind"))
    evap = sh.clim(RUN, "evap") * 86400
    yr = lambda x: np.tensordot(MONTHS, x, 1)

    # month of each day; soil water from the 5-daily fields
    p, dsn, nd, day0 = daily_water()
    doy = (day0 + np.arange(nd)) % 365.25
    mon = np.minimum(np.searchsorted(np.cumsum(MONTHS) * 365.25, doy, side="right"), 11)
    ft = [(d, np.load(f).astype(float)) for d, f in sh.field_times(RUN, "mrso") if sh.RUNS[RUN][1] <= d <= sh.RUNS[RUN][2]]
    fm = np.minimum(np.searchsorted(np.cumsum(MONTHS) * 365.25, np.array([d for d, _ in ft]) % 365.25, side="right"), 11)
    beta5 = [np.clip(w / WK, 0, 1) for _, w in ft]
    fs = m["snw"] / (m["snw"] + SNOW)

    slope = (sh.qsat(ts + 0.5, ps) - sh.qsat(ts - 0.5, ps)) * LV / CP
    rho = ps / (RD * ts)
    ra = np.log(10 / 0.1) * np.log(10 / 0.01) / (0.4**2 * np.sqrt(u**2 + 1))
    z0 = slope
    z1 = slope / (1 + 4 * SB * ts**3 * ra / (rho * CP))
    beta = np.array([np.mean([b for b, k in zip(beta5, fm) if k == i], 0) for i in range(12)])
    beff = fs + (1 - fs) * beta
    soil = np.maximum(evap, 0) * np.where(beff > 0, (1 - fs) * beta / np.maximum(beff, 1e-9), 0)  # snow-free part
    fac = {}
    for n, z in (("r_a 0", z0), ("r_a neutral", z1)):
        g = np.array([np.mean([1 - (1 + z[i] * b) / (1 + z[i]) for b, k in zip(beta5, fm) if k == i], 0) for i in range(12)])
        fac[n] = soil * g * LV / 86400  # W m-2 above beta E_p(T_w)

    # the bucket experiment
    snowev = np.maximum(evap, 0) - soil
    inp = np.maximum(p - dsn - snowev[mon], 0) + np.maximum(-evap[mon], 0)
    f_now = np.array([np.mean([(1 + z0[i]) / (1 + z0[i] * b) * b for b, k in zip(beta5, fm) if k == i], 0) for i in range(12)])
    epw = np.where(f_now > 1e-4, soil / np.maximum(f_now, 1e-4), 0)
    out = {}
    for n, pot in (("today", False), ("potential", True)):
        out[n] = bucket(inp, epw[mon], z0[mon], pot, ft[0][1], ok)
        print(f"bucket {n}: {out[n][3]} years to return")
    le = lambda e: (e + yr(snowev) - yr(np.maximum(-evap, 0))) * LV / 86400

    y = {k: yr(m[k]) for k in ("le", "h", "p")}
    rn = y["le"] + y["h"]
    oro = np.minimum(yr(ref["le"]), yr(ref["p"]))
    dry = yr(ref["rn"]) / np.maximum(yr(ref["p"]), 0.5)
    bare = half = np.zeros_like(ok)
    if a.bare:
        z = np.load(a.bare)
        assert np.abs(z["lat"] - lat).max() < 1e-3, "row order"
        c = z["share"]
        bare, half = ok & (c >= 0.8), ok & (c >= 0.5) & (c < 0.8)
    veg = ok & ~bare & ~half
    cls = {"all land": ok, "bare": bare, "half bare": half, "dry > 3": veg & (dry > 3), "middle 1-3": veg & (dry <= 3) & (dry >= 1),
           "wet < 1": veg & (dry < 1), "north of 50 N": ok & (LA > 50), "south of 50 N": ok & (LA <= 50)}
    cont = continent(LA, LO)
    mrro = yr(sh.clim(RUN, "mrro")) * LV
    res = {}
    print("W m-2, year. upper limits: excess of evaporation over beta E_p(T_w); bounded: fall of evaporation in the bucket experiment")
    print("class             cells  share | beta  factor | LE   LEref  P    Pref | upper r_a0  neutral | bucket LE  bounded | s upper  s bounded | runoff/rain mod  bucket  pot.  ref | W mod bucket pot.")
    for n, k in cls.items():
        if not k.any():
            print(n, "no cell")
            continue
        M = lambda x: float(np.average(x[k], weights=A[k]))
        up, un = M(yr(fac["r_a 0"])), M(yr(fac["r_a neutral"]))
        l0, l1 = M(le(out["today"][0])), M(le(out["potential"][0]))
        P, Po = M(y["p"]), M(yr(ref["p"]))
        s = lambda d: d / M(rn) / 0.32
        q = res[n] = dict(cells=int(k.sum()), share=float(A[k].sum()), beta=M(yr(beta)), le=M(y["le"]), rn=M(rn), le_ref=M(oro), p=P, p_ref=Po, upper=up, upper_neutral=un, bucket=l0,
                          bounded=l0 - l1, s_upper=s(up), s_bounded=s(l0 - l1), ef=M(y["le"]) / M(rn), runoff=M(mrro) / P, runoff_bucket=M(out["today"][1]) * LV / 86400 / P,
                          runoff_pot=M(out["potential"][1]) * LV / 86400 / P, runoff_ref=1 - M(oro) / Po, w=[M(yr(m["w"])), M(out["today"][2]), M(out["potential"][2])])
        so = M(yr(soil)) * LV / 86400
        q["factor"] = so / max(so - up, 1e-9)
        print(f"{n:16s} {q['cells']:5d}  {q['share']:.4f} | {q['beta']:.2f}  {q['factor']:.2f} | {q['le']:5.1f} {q['le_ref']:5.1f} {P:5.1f} {Po:5.1f} | {up:5.1f} {un:5.1f} | {l0:5.1f} {q['bounded']:+5.2f} | {q['s_upper']:.2f} {q['s_bounded']:+.3f} | "
              f"{q['runoff']:.2f} {q['runoff_bucket']:.2f} {q['runoff_pot']:.2f} {q['runoff_ref']:.2f} | {q['w'][0]:.0f} {q['w'][1]:.0f} {q['w'][2]:.0f}")
    print("\nby month, all land and north of 50 N: LE, upper limit (r_a 0), beta")
    for n in ("all land", "north of 50 N"):
        k = cls[n]
        f = lambda x, d=0: " ".join(f"{v:5.{d}f}" for v in (x[:, k] * A[k]).sum(1) / A[k].sum())
        print(f"{n}\n  LE    {f(m['le'])}\n  upper {f(fac['r_a 0'])}\n  beta  {f(beta, 2)}")
    print("\nrunoff over rain by continent (pure land cells): model | reference P - E | Rodell et al. 2015")
    for n, (P, Q) in CONTINENTS.items():
        k = ok & cont[n]
        M = lambda x: float(np.average(x[k], weights=A[k]))
        res[n] = dict(cells=int(k.sum()), runoff=M(mrro) / M(y["p"]), p=M(y["p"]) / LV * 86400, runoff_ref=1 - M(oro) / M(yr(ref["p"])), rodell=Q / P)
        print(f"  {n:14s} {k.sum():4d} cells, rain {res[n]['p']:.2f} mm/day (Rodell {P:.2f}): {res[n]['runoff']:.2f} | {res[n]['runoff_ref']:.2f} | {Q / P:.2f}")
    q = res["all land"]
    c = (abs(q["bucket"] / q["le"] - 1) <= 0.05, abs(q["runoff_bucket"] - q["runoff"]) <= 0.05)
    print(f"\ncontrol: evaporation {q['bucket'] / q['le'] - 1:+.3f} (limit 0.05), runoff share {q['runoff_bucket'] - q['runoff']:+.3f} (limit 0.05): {'met' if all(c) else 'MISSED'}")
    s, short = q["s_bounded"], 0.39 - q["runoff"]
    v = "undecided" if not all(c) else "accounts for a relevant part" if s >= 0.25 and short > 0.04 else "not" if s < 0.1 or q["s_upper"] < 0.1 else "undecided"
    print(f"s bounded {s:+.3f}, upper {q['s_upper']:.2f}; runoff share short of 0.39 by {short:+.2f} -> {v}")
    if a.json:
        json.dump(res, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
