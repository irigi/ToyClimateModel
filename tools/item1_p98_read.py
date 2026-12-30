#!/usr/bin/env python3
"""Reads the information run of question 425 once, by the limits of docs/plans/investigation-item1.md, section 6.1.

  tools/item1_p98_read.py OUT/item1_p98 CONTROL_T42 CONTROL_T21 PAPER_ARXIV.pdf

T42 counts: ring (80-90 degrees, both hemispheres) T_s of days 4500-5000 in five blocks less the control's five blocks (days 4000-4500),
se in quadrature, significant beyond 2.8 se; and our T_s less the paper's along the lines of Fig. 1, night below 70 degrees, within
5 K. T21 beside it, without a word. No verdict on item 1. A run is not read if a rule of section 6.1 is broken.
"""
import json
import sys
from pathlib import Path

import numpy as np

from item1_fig1 import contours, sample, zones
from item1_p98_check import compare, stop_rules

DAYS = [4600, 4700, 4800, 4900, 5000]


def word(d, se, night):
    """The word of section 6.1 from the ring's change, its se and the night's distance from the paper's lines."""
    sig = abs(d) > 2.8 * se
    if sig and d < 0:
        return "the wrong way"
    if sig and d >= 5 and abs(night) <= 5:
        return "the constant is the main cause"
    if sig and d >= 2:
        return "a share"
    return "not shown"


class Run:
    def __init__(self, dirs):
        self.dirs = [Path(d) for d in dirs]
        self.meta = json.loads((self.dirs[0] / "meta.json").read_text())
        g = self.meta["grid"]
        self.lat, self.lon, self.w = np.degrees(g["lat"]), np.degrees(g["lon"]), np.array(g["weights"])
        self.dsig = np.diff(json.loads((self.dirs[0] / "restart/restart.json").read_text())["config"]["sigma_half"])
        c = np.cos(np.radians(self.lat))[:, None] * np.cos(np.radians(self.lon - self.meta["config"]["orbit"]["substellar_lon"]))
        self.dark = c <= 1e-9

    def each(self, n):
        shape = (-1, self.lat.size) if n.startswith("zonal") else (self.lat.size, self.lon.size)
        return np.array([np.load(d / "climatology" / f"{n}.npy").astype(float).reshape(shape) for d in self.dirs])

    def ring(self, x, lo=80, hi=90):
        w = self.w * ((np.abs(self.lat) >= lo) & (np.abs(self.lat) <= hi))
        return (x.mean(-1) * w).sum(-1) / w.sum()

    def night(self, x):
        w = self.w[:, None] * self.dark
        return (x * w).sum() / w.sum()

    def equator(self, u):
        """Zonal-mean wind on the rows next to the equator, mean over the mass."""
        a = np.abs(self.lat)
        return float((u[:, a <= a.min() + 1e-6].mean(1) * self.dsig).sum() / self.dsig.sum())


def se(x):
    return float(np.std(x, ddof=1) / np.sqrt(len(x))) if len(x) > 1 else float("nan")


def usable(dirs, control):
    """Every block finished, checked, with the one changed setting, and the last 500 days steady."""
    for d in dirs:
        if not (d / "OK").exists() or (d / "BROKEN").exists():
            raise SystemExit(f"{d}: not a finished, checked block; the run is not read")
        cfg = lambda p, f: json.loads((p / f).read_text())["config"]
        compare(cfg(d, "meta.json"), cfg(control, "meta.json"))
        compare(cfg(d, "restart/restart.json"), cfg(control, "restart/restart.json"))
        if not stop_rules(d):
            raise SystemExit(f"{d}: a stop rule is broken; the run is not read")
    x = np.concatenate([np.genfromtxt(d / "diagnostics.csv", delimiter=",", names=True)[["time_s", "ts"]] for d in dirs[5:]])
    day, ts = x["time_s"] / 86400, x["ts"]
    if len(ts) != 500 or not (abs(day[0] - 4501) < 0.01 and abs(day[-1] - 5000) < 0.01):
        raise SystemExit(f"daily rows of days 4500-5000: {len(ts)}, from {day[0]:.2f} to {day[-1]:.2f}")
    drift = ts[250:].mean() - ts[:250].mean()
    print(f"T_s of the two halves of the last 500 days differs by {drift:+.2f} K (limit 0.3)")
    if abs(drift) > 0.3:
        raise SystemExit("not steady; the run is not read")


def lines(r, pts):
    q = pts[pts[:, 0] == 0]
    d = sample(r, r.each("mean_ts").mean(0), q[:, 2], q[:, 3]) - q[:, 1]
    sel, wt = zones(q)
    return {n: float((d * wt)[s].sum() / wt[s].sum()) for n, s in sel.items()}


def main(out, c42, c21, pdf):
    pts = contours(pdf)
    ctl42 = sorted(p for p in Path(c42).glob("b[0-9][0-9][0-9][0-9]") if p.is_dir())
    if [p.name for p in ctl42] != ["b4100", "b4200", "b4300", "b4400", "b4500"]:
        raise SystemExit(f"{c42}: not the control's five blocks")
    for g, control in (("t42", ctl42), ("t21", [Path(c21)])):
        dirs = [Path(out) / f"ms10_fast_p98_{g}" / f"b{e}" for e in range(4100, 5001, 100)]
        print(f"\n== {g}" + (" (beside it, decides nothing)" if g == "t21" else ""))
        try:
            usable(dirs, control[-1])
        except (SystemExit, OSError) as e:
            print(f"NOT READ: {e}")
            continue
        new, old = Run(dirs[5:]), Run(control)
        a, b = (r.ring(r.each("mean_ts")) for r in (new, old))
        d, s = a.mean() - b.mean(), float(np.hypot(se(a), se(b)))
        la, lb = lines(new, pts), lines(old, pts)
        print(f"ring T_s, 98 Pa {a.mean():.2f} ({se(a):.2f}), 980 Pa {b.mean():.2f} ({se(b):.2f}), change {d:+.2f} ({s:.2f}), significant from {2.8 * s:.2f} K")
        for n in la:
            print(f"along the lines of Fig. 1, {n:<15} 98 Pa {la[n]:+6.1f}  980 Pa {lb[n]:+6.1f} K")
        if g == "t42":
            print(f"IN THE WORDS OF SECTION 6.1: {word(d, s, la['night below 70'])}")
        print("beside it, no limit (98 Pa / 980 Pa):")
        for n, f in {"planet T_s, K": lambda r: r.ring(r.each("mean_ts").mean(0), 0, 90),
                     "night T_s, K": lambda r: r.night(r.each("mean_ts").mean(0)),
                     "night minimum, K, not judged": lambda r: r.each("mean_ts").mean(0)[r.dark].min(),
                     "outgoing longwave, planet, W/m2": lambda r: r.ring(r.each("mean_olr").mean(0), 0, 90),
                     "outgoing longwave, night": lambda r: r.night(r.each("mean_olr").mean(0)),
                     "outgoing longwave, ring": lambda r: r.ring(r.each("mean_olr").mean(0)),
                     "column water, ring, kg/m2": lambda r: r.ring(r.each("mean_pw").mean(0)),
                     "column water, planet": lambda r: r.ring(r.each("mean_pw").mean(0), 0, 90),
                     "equatorial wind over the depth, m/s (paper -7.1)": lambda r: r.equator(r.each("zonal_u").mean(0))}.items():
            print(f"  {n:<50} {f(new):8.2f} {f(old):8.2f}")


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
