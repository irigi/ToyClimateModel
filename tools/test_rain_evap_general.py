#!/usr/bin/env python3
"""Self-test of tools/rain_evap_general.py. python tools/test_rain_evap_general.py"""
import sys

import numpy as np

import rain_evap_general as g
import water_budget as wb

fails = 0


def check(name, ok):
    global fails
    fails += not ok
    print(("ok   " if ok else "FAIL ") + name)


# the integral over drops, done numerically
t, p, flux, sw = 285.0, 9e4, 1e-4, .4
esw, rho = float(g.sat(np.array(t), np.array(p), False)[0]), p / (287.04 * t)
s = (t / 273) ** 1.5 * 393 / (t + 120)
ab = 2.5e6 / (.024 * s * t) * (2.5e6 / (461.5 * t) - 1) + 461.5 * t * p / (2.21 * esw)
x = np.linspace(np.log(1e-9), np.log(.05), 40001)
D = np.exp(x)
v = 386.8 * D ** .67 * rho ** -.5
F = .78 + .31 * .6 ** (1 / 3) * (v * D * rho / (1.717e-5 * s)) ** .5
total = lambda y: float(((y[1:] + y[:-1]) / 2 * np.diff(x)).sum())  # noqa: E731
N = lambda lam: .22 * lam ** 2.2 * np.exp(-lam * D) * D  # noqa: E731
lo, hi = 1e2, 1e7
for _ in range(80):
    mid = (lo * hi) ** .5
    lo, hi = (mid, hi) if total(N(mid) * np.pi / 6 * 1000 * D ** 3 * v) > flux else (lo, mid)
want = total(N(lo) * 2 * np.pi * D * (1 - sw) * F / ab) / rho
check("rate is the integral over drops", abs(float(g.rain_rate(np.array(flux), sw, esw, t, p)) / want - 1) < 1e-4)

# the column of the Rust test `same_as_the_offline_tool`
col = lambda *a: np.array(a, float)[:, None]  # noqa: E731
half = np.array([0, .3, .4, .5, .6, .7, .8, .9, 1.]) * 1e5
alpha = np.array([np.log(2), *(1 - half[1:-1] / np.diff(half)[1:] * np.log(half[2:] / half[1:-1]))])
P, DP = col(*half[1:] * np.exp(-alpha)), col(*np.diff(half))  # full levels as in the model (Simmons and Burridge 1981)
T, RH = col(235, 245, 258, 268, 276, 283, 289, 294), col(1, .6, .4, .5, .5, .6, .55, .6)
cloud = col(.7, .3, 0, 0, .2, .1, 0, 0)
q = RH * wb.qsat(T, P)
formed = col(2e-3, 0, 1e-5, 0, 1e-5, 0, 0, 0)
e = g.fall(formed, T, q, P, DP, cloud)[:, 0]
print("     ", [float(f"{x:.6e}") for x in e])
MODEL = col(0, 5.488377e-05, 0.0002884917, 0.0003202516, 0.0005321086, 0.0003352569, 0.0003431805, 0.0001025616)[:, 0]
check("the same as the model", np.allclose(e, MODEL, rtol=1e-5, atol=1e-15))
check("never more than the rain", abs(g.fall(formed * 1e-4, T, q * .2, P, DP, cloud).sum() / formed.sum() / 1e-4 - 1) < 1e-12)
check("nothing in saturated air", g.fall(formed, T, wb.qsat(T, P) * 1.0001, P, DP, cloud).sum() == 0)
print(f"{fails} failed")
sys.exit(bool(fails))
