#!/usr/bin/env python3
"""Item 7 at 54 degrees with the wind-driven ocean: drift by decade and where the leftover heat goes (information only).

Usage: tools/tilt_wind_drift.py DIR CONTROL      DIR holds lin15_wind_o54_t21_y01 ... y50 (tools/tilt_wind_ocean.sh)
Contrast, winter pole, bands as in tools/tilt_wind_ocean.py. Uptake of the two layers from the yearly restart states, heat
counted from 293 K. Written after the limits and after the first reading: it prints numbers, no word depends on it.
"""
import sys
from pathlib import Path

import numpy as np

import tilt_budget as tb
from tilt_low_cloud import contrast
from tilt_wind_ocean import DEPTH, EQ, POLE, T_REF, Side, after_solstice

d, c = Path(sys.argv[1]), Side(sys.argv[2])
year = lambda n: d / f"lin15_wind_o54_t21_y{n:02d}"  # noqa: E731
start = next(d.glob("TEST_ONLY_wind_ocean*"))
lat, w, a = c.lat, c.w, c.a
b = lambda x, k: tb.band(x, lat, w, *k)  # noqa: E731
m = lambda n, v: np.load(year(n) / "climatology" / f"{v}.npy").astype(float).mean(-1)  # noqa: E731
N = 50


def state(p):
    g = lambda n: np.load(p / "restart" / f"grid_{n}.npy").reshape(-1)[:2048].reshape(32, 64)  # noqa: E731
    return c.cap * (g("t_ml") - T_REF), tb.RHO_C * (DEPTH + g("ocean_eta")) * (g("ocean_td") - T_REF), g("ocean_td"), g("ocean_eta")


S = [state(start)] + [state(year(n)) for n in range(1, N + 1)]
ts = np.array([m(n, "mean_ts") for n in range(1, N + 1)])
X = np.array([contrast(x) for x in ts]) - contrast(c.ann["ts"])
W = np.array([after_solstice(m(n, "monthly_tas"), 0) for n in range(1, N + 1)]) - after_solstice(c.mon["tas"], 0)
net = np.array([c.gm(m(n, "mean_asr") - m(n, "mean_olr")) for n in range(1, N + 1)])
T = 10 * c.year
names = [f"{lo}-{hi}" for lo, hi in tb.BANDS]
print("years    contrast  winter  T_s glob | net TOA (maps) mixed  lower [W m-2] | lower layer by band " + " ".join(f"{n:>7}" for n in names) + " | T_d change [K] equator, poles")
for i in range(0, N, 10):
    up, lo = [((S[i + 10][k] - S[i][k]).mean(-1)) / T for k in (0, 1)]
    dt = (S[i + 10][2] - S[i][2]).mean(-1)
    print(f"{i + 1:2d}-{i + 10:2d}   {X[i:i + 10].mean():+7.2f} {W[i:i + 10].mean():+7.2f} {c.gm(ts[i:i + 10]).mean():9.2f} | {net[i:i + 10].mean():+10.3f} {c.gm(up):+10.3f} {c.gm(lo):+7.3f}      | "
          + " " * 20 + " ".join(f"{b(lo, k):+7.2f}" for k in tb.BANDS) + f" | {b(dt, EQ):+.2f} {b(dt, POLE):+.2f}")
print("by row, lower layer's uptake in years 41-50 [W m-2], both hemispheres together, equator to pole:")
lo = (S[50][1] - S[40][1]).mean(-1) / T
print("  " + " ".join(f"{abs(lat[16 + j]):.0f}:{0.5 * (lo[16 + j] + lo[15 - j]):+.2f}" for j in range(16)))
share = [0.5 * (S[50][1] - S[40][1]).mean(-1)[(abs(lat) >= k[0]) & (abs(lat) < k[1])] @ w[(abs(lat) >= k[0]) & (abs(lat) < k[1])] / T for k in tb.BANDS]
print("  share of the globe's lower-layer uptake: " + ", ".join(f"{n} {100 * s / sum(share):.0f} %" for n, s in zip(names, share)))
x = np.arange(1, N + 1)
for n, y, lim in (("contrast", X, -4.05), ("winter pole", W, -2.25)):
    for lo_, hi_ in ((21, 50), (31, 50)):
        k, v = np.polyfit(x[lo_ - 1:hi_], y[lo_ - 1:hi_], 1, cov=True)
        far = y[40:].mean() - lim
        print(f"{n}: trend years {lo_}-{hi_} {10 * k[0]:+.2f} +- {10 * v[0, 0] ** 0.5:.2f} K per ten years; {far:.2f} K left to {lim}")
# parts of the yearly transport, years 41-50: diffusion of both layers from the mean temperatures, overturning, the rest
r = Side(d / "window_y41_c1")
t1, t2 = r.ann["ts"], np.load(r.path / "climatology/mean_ocean_td.npy").astype(float).mean(-1)
F = tb.transport(-r.sea, w, a)[::-1]  # row edges, north first
mid = np.radians(0.5 * (lat[1:] + lat[:-1]))
dif = -tb.RHO_C * 3125.0 * 2 * np.pi * np.cos(mid) * -(50 * np.diff(t1) + DEPTH * np.diff(t2)) / -np.diff(np.radians(lat))
over = 0.5 * (r.over.mean(0)[1:] + r.over.mean(0)[:-1])
print("yearly heat transport of the sea at the row edges [PW, + away from the equator], years 41-50, both hemispheres")
sym = lambda y: 0.5 * (y[:15] - y[::-1][:15]) / 1e15  # noqa: E731
print("  lat      " + " ".join(f"{np.degrees(x):6.0f}" for x in mid[:15]))
for n, y in (("all", F[1:-1]), ("diffusion", dif), ("overturn", over), ("the rest", F[1:-1] - dif - over)):
    print(f"  {n:<9}" + " ".join(f"{v:+6.2f}" for v in sym(y)))
air = tb.transport(-(r.conv - r.sea), w, a)[::-1], tb.transport(-c.conv, w, a)[::-1]
for n, y in (("air, run", air[0]), ("air, slab", air[1])):
    print(f"  {n:<9}" + " ".join(f"{v:+6.2f}" for v in sym(y[1:-1])))
