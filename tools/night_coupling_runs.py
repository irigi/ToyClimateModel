#!/usr/bin/env python3
"""Evaluation of the short runs R2 and R3 (docs/plans/night-coupling-plan.md, "R2 and R3"; limits fixed there).

  night_coupling_runs.py r3 CONTROL GUST
  night_coupling_runs.py r2 DIR        DIR/<case>/scm.csv (20 days) and DIR/<case>_d<N>/profiles.csv (the same run cut at day N)
"""
import csv
import glob
import json
import os
import sys

import numpy as np

import night_coupling as nc
from night_coupling_gray import Z0H, Z0M, clim, regions

G0, G1 = 1.0, 6.3
T4 = 2.776


def frozen(t, q, u2, ps, sig, rl, rd, cp, g):
    """T_s with air frozen for the two gust values; u2 = |v|^2 of the lowest level."""
    return [nc.frozen_air_ts(t, q, np.sqrt(np.maximum(u2 + w * w - 1, 0)), 0 * u2, ps, sig, rl, 0.0, Z0M, Z0H, rd, cp, g, "louis") for w in (G0, G1)]


def verdict(r, lo, hi):
    if lo >= 0.7 and hi <= 1.3:
        return "0.7 to 1.3: holds"
    if hi < 0.7:
        return "below 0.7: frozen air too large" + (" (below 0.3: of no use)" if hi < 0.3 else "")
    if lo > 1.3:
        return "above 1.3: frozen air too small"
    return "undecided"


def r3(c, h):
    s = nc.State(c)
    reg = regions(s, True)
    x = np.where(reg["night"] > 0, clim(c, "mean_ts"), 1e9)
    one = np.zeros(s.shape)
    one[np.unravel_index(x.argmin(), x.shape)] = 1
    reg["coldest point of control"] = one
    F = lambda run, n, k: np.load(os.path.join(run, "fields", f"{n}_{k}.npy")).astype(float)
    dt = float(s.meta["config"]["dt"])
    start = float(s.meta["config"]["climatology"]["start"])
    keys = sorted(os.path.basename(f)[3:-4] for f in glob.glob(os.path.join(c, "fields/ts_*.npy")))
    keys = [k for k in keys if int(k) * dt > start + 1]
    if len(keys) % 5:
        sys.exit(f"{len(keys)} snapshots after the start of the means: the five blocks need a multiple of 5")
    print("snapshots", len(keys), "days", int(keys[0]) * dt / 86400, "to", int(keys[-1]) * dt / 86400)
    fz, dts, base = [], [], []
    for k in keys:
        t, q, ps = F(c, "t", k), F(c, "q", k), F(c, "ps", k)
        rl = nc.rlds_gray(t, nc.tau_ms10(s.half, ps, (q * np.diff(s.half)[:, None, None] * ps).sum(0) / s.g))
        a, b = frozen(t[-1], q[-1], F(c, "u_low", k) ** 2 + F(c, "v_low", k) ** 2, ps, s.sig[-1], rl, s.rd, s.cp, s.g)
        fz.append(b - a)
        base.append(a - F(c, "ts", k))
        dts.append(F(h, "ts", k) - F(c, "ts", k))
    fz, dts, base = map(np.array, (fz, dts, base))
    for n, sc in (("ts", 1), ("t_low", 1), ("rlds", 1), ("shf", 1), ("evap", 86400), ("asr", 1), ("olr", 1), ("wind_low", 1)):
        a, b = (nc.wmean(clim(r, "mean_" + n), s.w[:, None] * np.ones(s.shape)) * sc for r in (c, h))
        print(f"  global {n:8s} control {a:8.3f} gust {b:8.3f} change {b - a:+.3f} ({100 * (b / a - 1):+.1f} %)")
    m = lambda r, n, w: nc.wmean(clim(r, "mean_" + n), w)
    one = s.w[:, None] * np.ones(s.shape)
    changed = abs(m(h, "ts", one) - m(c, "ts", one)) > 1 or abs(m(h, "evap", one) / m(c, "evap", one) - 1) > 0.1  # the plan's limits
    for name, w in reg.items():
        d = {n: m(h, n, w) - m(c, n, w) for n in ("ts", "t_low", "rlds", "rlus", "shf", "wind_low")}
        f = np.array([nc.wmean(z, w) for z in fz])
        e = np.array([nc.wmean(z, w) for z in dts])
        fb, eb = f.reshape(5, -1).mean(1), e.reshape(5, -1).mean(1)
        R = eb / fb
        hw = T4 * R.std(ddof=1) / 5 ** 0.5
        r = d["ts"] / f.mean()
        print(f"  {name:24s} Ts control {m(c, 'ts', w):6.2f} gust {m(h, 'ts', w):6.2f} | dTs {d['ts']:+.2f} (snapshots {e.mean():+.2f}) dT_L {d['t_low']:+.2f} dLWdown {d['rlds']:+.1f} d(-H) {-d['shf']:+.1f}"
              f" | -H control {-m(c, 'shf', w):.1f} | frozen dTs {f.mean():+.2f} (offset of the frozen balance {np.mean([nc.wmean(z, w) for z in base]):+.2f})"
              f" | R {r:+.2f}, blocks {' '.join('%+.2f' % v for v in R)}, mean {R.mean():+.2f} [{R.mean() - hw:+.2f}, {R.mean() + hw:+.2f}]: {'undecided: planet changed' if changed else verdict(r, R.mean() - hw, R.mean() + hw)}")
    night = regions(s, True)["night"] > 0
    for n, r in (("control", c), ("gust", h)):
        d = np.genfromtxt(os.path.join(r, "diagnostics.csv"), delimiter=",", names=True)
        he = json.load(open(os.path.join(r, "run_health.json")))
        print(f"  {n}: night minimum {np.where(night, clim(r, 'mean_ts'), 1e9).min():.1f} K; health {json.dumps(he)[:700]}")


def prof(p):
    a = np.genfromtxt(p, delimiter=",", names=True)
    return a


def r2(d):
    rd, cp, g = 287.0448, 1004.8134, 9.80616
    print("wind gust days |  Ts    T_L-Ts  Ri  C_H*1e3 | LWdown  -H  -LWup | turbulent share | frozen dTs   real dTs   R")
    for w in (2, 4, 8, 16):
        real, fz = {}, {}
        for gi, gv in ((1, G0), (6, G1)):
            n = f"free_ground_u{w:02d}_g{gi}"
            c = np.genfromtxt(os.path.join(d, n, "scm.csv"), delimiter=",", names=True)
            for lab, days in (("3-10", range(3, 11)), ("15-20", range(15, 21))):
                k = (c["time_s"] > days[0] * 86400 - 1) & (c["time_s"] <= days[-1] * 86400)
                T = lambda x: c[x][k].mean()
                v = []
                for day in days:
                    a = prof(os.path.join(d, f"{n}_d{day}", "profiles.csv"))
                    i = np.abs(c["time_s"] - day * 86400).argmin()
                    ts, tl, ul, vl = c["ts"][i], a["t"][-1], a["u"][-1], a["v"][-1]
                    ri, za, rho, wind = nc.richardson(tl, 0.0, ul, vl, ts, 0.0, 1e5, a["sigma"][-1], rd, cp, g, gv)
                    ch = nc.coefficients("louis", za, Z0M, Z0H, ri)[1]
                    f = [0.0, 0.0]
                    if gi == 1:
                        one = lambda x: np.array([x])
                        f = [float(x[0]) for x in frozen(one(tl), one(0.0), one(ul ** 2 + vl ** 2), one(1e5), a["sigma"][-1], one(c["rlds"][i]), rd, cp, g)]
                    v.append([tl - ts, ri, 1e3 * float(ch), f[1] - f[0], rho * cp * float(ch) * wind * (tl + g * za / cp - ts) / -c["shf"][i]])
                v = np.mean(v, 0)
                share = -T("shf") / (T("rlds") - T("shf"))
                real[gi, lab] = T("ts")
                if gi == 1:
                    fz[lab] = v[3]
                cls = "decoupled" if share < 0.05 else "coupled" if share > 0.2 else "weakly coupled"
                line = f"{w:4d} {gv:4.1f} {lab:6s}| {T('ts'):6.1f} {v[0]:+6.2f} {v[1]:6.2f} {v[2]:6.3f} | {T('rlds'):6.1f} {-T('shf'):5.1f} {-T('rlus'):7.1f} | {share:5.3f} {cls:14s} H check {v[4]:.2f}"
                if gi == 6:
                    x = real[6, lab] - real[1, lab]
                    line += f" | frozen {fz[lab]:+.2f} real {x:+.2f} R {x / fz[lab]:+.2f}"
                print(line)


if __name__ == "__main__":
    {"r3": r3, "r2": r2}[sys.argv[1]](*sys.argv[2:])
