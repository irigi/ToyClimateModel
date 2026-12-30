#!/usr/bin/env python3
"""Tests of docs/plans/investigation-item1.md (P7 item 1, fast rotation) on saved runs; reads only, one pass.

  tools/item1_search.py ROOT_PHYSFIX3 ROOT_PHYSFIX PAPER.pdf      (needs pdftocairo)

C1 mean zonal wind against the paper's Fig. 6 and superrotation against the ring's T_s; C2 T21 against T42; C3 the contours
of Fig. 1 (from the drawing's coordinates) against T_s at the same points, and the printed grey longwave for the night air
of Fig. 9a; C4 virtual temperature; C5 history of the ring and of the angular momentum; C6 vapour. Ring = 80-90 degrees.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

SB, LV, DAY = 5.670374419e-8, 2.5e6, 86400.0
A, B, PDF = Path(sys.argv[1]) / "out", Path(sys.argv[2]) / "out", sys.argv[3]


class Run:
    """Mean over the block folders (or the one run folder) of climatology maps [lat][lon] and sections [lev][lat]."""

    def __init__(self, dirs):
        self.dirs = [Path(d) for d in dirs]
        self.meta = json.loads((self.dirs[0] / "meta.json").read_text())
        g = self.meta["grid"]
        self.lat, self.lon = np.degrees(g["lat"]), np.degrees(g["lon"])
        self.w, self.sig = np.array(g["weights"]), np.array(self.meta["sigma"])
        self.ny, self.nx = self.lat.size, self.lon.size

    def each(self, n):
        shape = (-1, self.ny) if n.startswith("zonal") else (self.ny, self.nx)
        f = [d / "climatology" / (n + ".npy") for d in self.dirs]
        return np.array([np.load(x).astype(float).reshape(shape) for x in f]) if f[0].exists() else None

    def m(self, n):
        x = self.each(n)
        return None if x is None else x.mean(0)

    def ring(self, x, lo=80, hi=90):
        z = x.mean(-1) if x.shape[-1] == self.nx and x.shape[-2] == self.ny else x
        a = np.abs(self.lat)
        w = self.w * ((a >= lo) & (a <= hi))
        return (z * w).sum(-1) / w.sum()

    def area(self, x, mask):
        w = self.w[:, None] * mask
        return (x * w).sum() / w.sum()

    def night(self):
        c = np.cos(np.radians(self.lat))[:, None] * np.cos(np.radians(self.lon - 270))[None]
        return c <= 1e-12


def se(x):
    return np.std(x, ddof=1) / len(x) ** 0.5 if len(x) > 1 else float("nan")


def blocks(name, drop=0):
    return Run(sorted((A / "polar_air/runs" / name).glob("b[0-9]*[0-9]/"))[drop:])


ctl = blocks("ms10_fast_polar_t42")
runs = {
    "T21 old set-up": Run([B / "bench/ms10_fast_lwms"]),
    "T21 paper set-up": Run([A / "item1_paper/ms10_fast_paper_t21"]),
    "T42 paper set-up, 3500-4000": Run([A / "item1_paper/ms10_fast_paper_t42"]),
    "T42 control, 4000-4500": ctl,
    "T42 shallower layer": blocks("ms10_fast_ric_t42", 1),
    "T42 smoothing 12 h": blocks("ms10_fast_tau12_t42", 1),
}


def s_eq(r, u):
    """Largest equatorial wind: the two rows next to the equator, sigma 0.1 to 0.9 (as in ms10_paper.py)."""
    j = np.argsort(np.abs(r.lat))[:2]
    k = (r.sig >= 0.1) & (r.sig <= 0.9)
    p = u[k][:, j].mean(1)
    return p.max(), r.sig[k][p.argmax()]


def wind_at(r, u, where, s):
    row = r.ring(u, 0, 10) if where == 0 else r.ring(u, where - 4, where + 4)
    return np.interp(s, r.sig, row)


print("== C1 wind")
PAPER = {(0, 0.28): -22, (0, 0.43): -8, (0, 0.54): 0, (0, 0.993): 2, (65, 0.28): 32, (65, 0.43): 25, (65, 0.54): 22, (65, 0.993): 8}
for n, r in runs.items():
    ue = r.each("zonal_u")
    print(n, [d.name for d in r.dirs])
    print("   points (lat, sigma): ours / paper", {k: (round(float(wind_at(r, ue.mean(0), *k)), 1), v) for k, v in PAPER.items()})
    s = np.array([s_eq(r, u)[0] for u in ue])
    t = np.array([r.ring(x) for x in r.each("mean_ts")])
    print("   S blocks", s.round(1), "mean %.1f se %.1f at sigma %.2f" % (s.mean(), se(s), s_eq(r, ue.mean(0))[1]),
          "| ring T_s", t.round(1), "mean %.2f se %.2f" % (t.mean(), se(t)))
    if len(s) > 2:
        print("   correlation of S and ring T_s over blocks %.2f" % np.corrcoef(s, t)[0, 1])
    m = ue.mean(0)
    p = r.ring(m, 0, 10)
    print("   equator 0-10 by level", dict(zip(r.sig.round(2).tolist(), p.round(0).tolist())))
    for sg in (0.226, 0.51, 0.993):
        k = np.abs(r.sig - sg).argmin()
        z = 0.5 * (m[k] + m[k][::-1])[: r.ny // 2]
        print("   u at sigma %.2f, lat:m/s" % r.sig[k], dict(zip(r.lat[: r.ny // 2].round(0).tolist()[:: max(1, r.ny // 32)], z.round(0).tolist()[:: max(1, r.ny // 32)])))
    # eddy kinetic energy J/m2: deviations from the zonal-mean time-mean flow (all) and from the zonal mean at each time
    ps = r.m("zonal_ps").ravel()[: r.ny] if r.m("zonal_ps") is not None else np.full(r.ny, 1e5)
    half = np.array(r.meta.get("sigma_half") or json.loads((ctl.dirs[0] / "climatology/heat_budget.json").read_text())["sigma_half"])
    col = lambda x: ((x * np.diff(half)[:, None]).sum(0) * ps / 9.80616 * r.w).sum() / r.w.sum()
    uu, vv, v = r.m("zonal_uu"), r.m("zonal_vv"), r.m("zonal_v")
    print("   eddy KE [1e6 J/m2]: from the mean flow %.2f; eddy_uu+eddy_vv as saved %.2f; paper 1.0"
          % (col(0.5 * (uu - m * m + vv - v * v)) / 1e6, col(0.5 * (r.m("zonal_eddy_uu") + r.m("zonal_eddy_vv"))) / 1e6))

print("== C2 grid")
for n, r in runs.items():
    ts, olr, asr = r.m("mean_ts"), r.m("mean_olr"), r.m("mean_asr")
    nt = r.night()
    print("%-30s ring T_s %.2f  heat brought (OLR-ASR) %.1f  60-80: T_s %.2f heat %.1f | night T_s %.2f OLR %.1f"
          % (n, r.ring(ts), r.ring(olr - asr), r.ring(ts, 60, 80), r.ring(olr - asr, 60, 80), r.area(ts, nt), r.area(olr, nt)))

print("== C3a contours of Fig. 1")
with tempfile.TemporaryDirectory() as d:
    subprocess.run(["pdftocairo", "-svg", "-f", "4", "-l", "4", PDF, d + "/f.svg"], check=True)
    svg = open(d + "/f.svg").read()
LEVEL = {"0,12.5,100": 250, "0,68.75,100": 260, "25,100,75": 270, "81.25,100,18.75": 280, "100,62.5,0": 290, "100,6.25,0": 300}
pts = []
for p in re.findall(r"<path ([^>]*?)/>", svg, re.S):
    st, dd = re.search(r'stroke="rgb\(([^"]*)\)"', p), re.search(r'(?<![a-z])d="([^"]*)"', p)
    if "matrix(0.1, 0, 0, -0.1, 0, 792)" not in p or not st or not dd:
        continue
    lev = LEVEL.get(",".join("%g" % float(x.strip().rstrip("%")) for x in st.group(1).split(",")))
    if lev:
        a = np.array([float(x) for x in re.findall(r"-?\d+\.?\d*", dd.group(1))]).reshape(-1, 2) / 10
        mid, length = a.mean(0), np.hypot(*np.diff(a, axis=0).T).sum()
        slow = mid[0] < 322
        lon = (mid[0] - (128.8 if slow else 328.9)) / 187.25 * 360
        pts.append((slow, lev, lon, (mid[1] - 598.7) / 83.7 * 180 - 90, length))
pts = np.array(pts, float)


def sample(r, x, lon, lat):
    la, xx = r.lat[::-1], np.concatenate([x[::-1], x[::-1, :1]], 1)
    lo = np.append(r.lon, r.lon[0] + 360)
    i = np.clip(np.searchsorted(la, lat) - 1, 0, la.size - 2)
    k = np.clip(np.searchsorted(lo, lon % 360, side="right") - 1, 0, lo.size - 2)
    f, g = np.clip((lat - la[i]) / (la[i + 1] - la[i]), 0, 1), ((lon % 360) - lo[k]) / (lo[k + 1] - lo[k])
    return (1 - f) * ((1 - g) * xx[i, k] + g * xx[i, k + 1]) + f * ((1 - g) * xx[i + 1, k] + g * xx[i + 1, k + 1])


slowrun = blocks("ms10_slow_polar_t42")
for n, r, s in [(n, r, 0) for n, r in runs.items() if n != "T42 paper set-up, 3500-4000"] + [("slow T42", slowrun, 1)]:
    q = pts[pts[:, 0] == s]
    x = r.m("mean_ts")
    d = sample(r, x, q[:, 2], q[:, 3]) - q[:, 1]
    al, night, wt = np.abs(q[:, 3]), q[:, 2] <= 180, q[:, 4] * np.cos(np.radians(q[:, 3]))
    out = {}
    for name, sel in (("night 0-40", night & (al < 40)), ("night 40-70", night & (al >= 40) & (al < 70)), ("night below 70", night & (al < 70)),
                      ("night 70-80", night & (al >= 70)), ("day below 70", ~night & (al < 70)), ("day 70-80", ~night & (al >= 70))):
        if sel.any():
            out[name] = "%+.1f (%d)" % ((d * wt)[sel].sum() / wt[sel].sum(), sel.sum())
    print("%-24s ours - paper [K] (pieces of line):" % n, out)
    z = sample(r, x, np.array([90.0, 90, 90, 90, 45, 45]), np.array([0.0, 25, 55, 85, 57, 85]))
    print("      our T_s at 90E: 0, 25, 55, 85N; 45E: 57, 85N:", z.round(1))
q = pts[(pts[:, 0] == 0) & (pts[:, 1] == 250)]
hi = q[np.abs(q[:, 3]) > 65]
print("paper's outermost 250 K line: |lat| max %.1f, mean poleward line, night %.1f, day %.1f" % (np.abs(q[:, 3]).max(),
      np.abs(hi[(hi[:, 2] < 140)][:, 3]).mean(), np.abs(hi[hi[:, 2] > 200][:, 3]).mean()))

print("== C3b grey longwave, printed formulas")
hb = json.loads((slowrun.dirs[0] / "climatology/heat_budget.json").read_text())
half, sig = np.array(hb["sigma_half"]), np.array(hb["sigma"])


def grey(t, ts, wcol, ps=1e5):
    """Fluxes with tau = 1.2 p/p0 + 0.01001 W (p/p0)^4, layers of constant temperature: (downward at the ground, OLR)."""
    p = half * ps / 1e5
    e = np.exp(-np.diff(1.2 * p + 0.01001 * wcol * p**4))
    dn = 0.0
    for k in range(t.size):
        dn = dn * e[k] + SB * t[k] ** 4 * (1 - e[k])
    up = SB * ts**4
    for k in range(t.size)[::-1]:
        up = up * e[k] + SB * t[k] ** 4 * (1 - e[k])
    return dn, up


t3 = np.mean([np.load(d / "climatology/heat_t.npy").astype(float) for d in slowrun.dirs], 0).reshape(sig.size, slowrun.ny, slowrun.nx)
box = (np.abs(slowrun.lat)[:, None] < 90) & (np.abs(slowrun.lon - 90) <= 5)[None]
mean = lambda x: slowrun.area(x, box)
tm, ts, wc = np.array([mean(x) for x in t3]), mean(slowrun.m("mean_ts")), mean(slowrun.m("mean_pw"))
dn, up = grey(tm, ts, wc, mean(slowrun.m("mean_ps")))
print("ours, slow, 90E: T_s %.1f, water %.2f kg/m2, rlds saved %.1f by hand %.1f, OLR saved %.1f by hand %.1f" % (ts, wc,
      mean(slowrun.m("mean_rlds")), dn, mean(slowrun.m("mean_olr")), up))
FIG9A = ([0.0, 0.06, 0.2, 0.265, 0.325, 0.395, 0.595, 0.68, 0.765, 0.89, 0.955, 1.0], [215, 220, 230, 240, 250, 260, 270, 272, 270, 260, 250, 244])
tp = np.interp(sig, *FIG9A)
print("level: ours / paper", {float(round(s, 2)): (round(a, 0), round(b, 0)) for s, a, b in zip(sig, tm, tp) if s > 0.19})
for lab, w in (("our water", wc), ("no water", 0.0), ("twice our water", 2 * wc)):
    dn = grey(tp, 247.0, w)[0]
    tsr = (dn / SB) ** 0.25
    print("paper's air, %-16s: down %.1f -> ground in balance %.1f K, OLR %.1f (paper's Fig. 10: 221)" % (lab, dn, tsr, grey(tp, tsr, w)[1]))

print("== C4 virtual temperature")
r = ctl
t, pw, ps = r.m("zonal_t"), r.m("mean_pw").mean(1), r.m("mean_ps").mean(1)
tcol = (t * np.diff(half)[:, None]).sum(0)
dtv = 0.608 * t[r.sig > 0.5].mean(0) * pw * 9.80616 / ps
a, b = r.ring(tcol, 30, 50) - r.ring(tcol, 70, 90), r.ring(dtv, 30, 50) - r.ring(dtv, 70, 90)
k = 1 + b / a
print("contrast of column T %.2f K, of T_v-T %.2f K: r %.3f r^2 %.3f r^4 %.3f (needed 1.23)" % (a, b, k, k**2, k**4))

print("== C5 history")
for n, d in (("T21 paper", A / "item1_paper/ms10_fast_paper_t21"), ("T42 paper", A / "item1_paper/ms10_fast_paper_t42"), ("T21 old", B / "bench/ms10_fast_lwms")):
    r = Run([d])
    f = sorted((d / "fields").glob("ts_[0-9]*.npy"))
    day = np.array([int(x.stem.split("_")[1]) for x in f]) * r.meta["config"]["dt"] / DAY
    z = np.array([r.ring(np.load(x).astype(float).reshape(r.ny, r.nx)) for x in f])
    c = np.genfromtxt(d / "diagnostics.csv", delimiter=",", names=True)
    cd, am = c["time_s"] / DAY, c["angular_momentum"]
    print(n, "days %.0f-%.0f" % (day[0], day[-1]))
    for lo in range(0, int(cd[-1]) - 100, 500 if cd[-1] > 2000 else 250):
        hi_ = lo + (500 if cd[-1] > 2000 else 250)
        s, q_ = (day > lo) & (day <= hi_), (cd > lo) & (cd <= hi_)
        if s.any() and q_.any():
            print("   day %4d-%4d ring T_s %.1f (sd of instants %.1f, %d), angular momentum / that of day 0: %.5f" % (lo, hi_, z[s].mean(), z[s].std(), s.sum(), am[q_].mean() / am[0]))

print("== C6 vapour")
r = ctl
pr, ev = r.ring(r.m("mean_precip")), r.ring(r.m("mean_evap"))
tt = r.ring(np.mean(np.load(ctl.dirs[0] / "climatology/zonal_t.npy").reshape(-1, r.ny)[(r.sig > 0.65) & (r.sig < 0.95)], 0))
es = lambda x: np.exp(LV / 461.5 * (1 / 273.16 - 1 / x))
g = es(tt + 9) / es(tt)
print("ring rain %.3e evaporation %.3e as saved; column water %.2f; lower air %.1f K; saturation grows by %.2f for +9 K" % (pr, ev, r.ring(r.m("mean_pw")), tt, g))
print("units note: planet's mean rain as saved %.3e (record: 3.17 mm/day)" % r.area(r.m("mean_precip"), np.ones((r.ny, r.nx))))

print("== section 4: p1 = 98 Pa against 980 Pa")


def grey2(t, ts, wcol, tq, ps=1e5):
    p = half * ps / 1e5
    e = np.exp(-np.diff(1.2 * p + tq * wcol * p**4))
    dn = 0.0
    for k in range(t.size):
        dn = dn * e[k] + SB * t[k] ** 4 * (1 - e[k])
    up = SB * ts**4
    for k in range(t.size)[::-1]:
        up = up * e[k] + SB * t[k] ** 4 * (1 - e[k])
    return dn, up


for p1 in (980.0, 98.0):
    for f in (0.5, 1.0, 2.0):
        d = grey2(tp, 250.0, f * wc, 9.80616 / p1)[0]
        g = (d / SB) ** 0.25
        print("paper's slow night air, p1 %4.0f Pa, water %.1f kg/m2: down %.1f, ground %.1f K, OLR %.1f" % (p1, f * wc, d, g, grey2(tp, g, f * wc, 9.80616 / p1)[1]))
tf = np.mean([np.load(d / "climatology/heat_t.npy").astype(float) for d in ctl.dirs], 0).reshape(sig.size, ctl.ny, ctl.nx)
W, TS, PS = ctl.m("mean_pw"), ctl.m("mean_ts"), ctl.m("mean_ps")
out = {p1: np.array([[grey2(tf[:, j, i], TS[j, i], W[j, i], 9.80616 / p1, PS[j, i]) for i in range(ctl.nx)] for j in range(ctl.ny)]) for p1 in (980.0, 98.0)}
al = np.abs(ctl.lat)[:, None] * np.ones(ctl.nx)
nt = ctl.night()
for n, mask in (("planet", al < 91), ("night", nt), ("night below 70", nt & (al < 70)), ("ring", al >= 80)):
    q0, q1 = [[ctl.area(out[k][..., i], mask) for i in (0, 1)] for k in (980.0, 98.0)]
    print("our fast T42 state held, %-15s water %.1f kg/m2, down %.1f (saved %.1f) -> %.1f, OLR %.1f (saved %.1f) -> %.1f" % (n, ctl.area(W, mask), q0[0],
          ctl.area(ctl.m("mean_rlds"), mask), q1[0], q0[1], ctl.area(ctl.m("mean_olr"), mask), q1[1]))
m = ctl.m("zonal_u")
for n, r in runs.items():
    u = r.m("zonal_u")
    j = np.abs(r.lat) <= 3
    j = j if j.any() else np.abs(r.lat) == np.abs(r.lat).min()
    print("mass-weighted equatorial wind (paper, final Fig. 14: -7.1 m/s) %-30s %.1f" % (n, (u[:, j].mean(1) * np.diff(half)).sum()))
