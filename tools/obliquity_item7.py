#!/usr/bin/env python3
"""P7 item 7 (obliquity): the case-header tests of cases/bench/linsenmeier2015/lin15_def_o*_t21.toml.

  tools/obliquity_item7.py EPS=RUN EPS=RUN ... [--fig out.png]

From each run's climatology (T_s): pole - equator = mean of the two outermost Gaussian rows minus the mean of
the two equatorial rows; the obliquity where it changes sign, by linear interpolation between neighbours;
the annual range (max - min) of the monthly zonal means on the outermost rows and area-weighted poleward of 60 deg.
Prints numbers only. Equilibrium is tested by tools/equilibrium.py, not here.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import planet_gate


def crossing(eps, d):
    """Obliquities where d changes sign between neighbours, linear interpolation."""
    return [e0 + (e1 - e0) * d0 / (d0 - d1) for e0, e1, d0, d1 in zip(eps, eps[1:], d, d[1:]) if d0 * d1 < 0]


def load(run):
    run = Path(run)
    g = json.loads((run / "meta.json").read_text())["grid"]
    lat, w = np.degrees(np.array(g["lat"])), np.array(g["weights"])
    ts = np.load(run / "climatology/mean_ts.npy").astype(float).mean(-1)
    mon = np.load(run / "climatology/monthly_ts.npy").astype(float).mean(-1)
    sic = np.load(run / "climatology/mean_sic.npy").astype(float).mean(-1)
    return lat, w, ts, mon, sic


def main():
    planet_gate.argv()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+", metavar="EPS=RUN")
    ap.add_argument("--fig")
    a = ap.parse_args()
    assert abs(crossing([0.0, 10.0], [-1.0, 3.0])[0] - 2.5) < 1e-12
    cases = sorted((float(e), load(r)) for e, r in (x.split("=", 1) for x in a.runs))
    diff = []
    print("  eps  global  equator    pole  (N / S)            pole-eq | range, outer rows N / S | range >60deg N / S | mean ice cover")
    for e, (lat, w, ts, mon, sic) in cases:
        eq, n, s = ts[np.argsort(abs(lat))[:2]].mean(), ts[lat.argmax()], ts[lat.argmin()]
        d = (n + s) / 2 - eq
        diff.append(d)
        r = [np.ptp(mon[:, i]) for i in (lat.argmax(), lat.argmin())]
        c = [np.ptp((mon[:, m] * w[m]).sum(1) / w[m].sum()) for m in (lat > 60, lat < -60)]
        print(f"{e:5.1f} {(ts * w).sum() / w.sum():7.2f} {eq:8.2f} {(n + s) / 2:7.2f} ({n:.2f} / {s:.2f}) {d:+9.2f} | "
              f"{r[0]:.1f} / {r[1]:.1f} | {c[0]:.1f} / {c[1]:.1f} | {(sic * w).sum() / w.sum():.3f}")
    print("sign change at obliquity:", " ".join(f"{x:.1f}" for x in crossing([e for e, _ in cases], diff)) or "none")
    if a.fig:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        f, (p, q) = plt.subplots(1, 2, figsize=(11, 4.2), constrained_layout=True)
        for i, (e, (lat, w, ts, mon, sic)) in enumerate(cases):
            p.plot(lat, ts, color=plt.cm.viridis(i / max(len(cases) - 1, 1) * 0.9), label=f"{e:g}°")
        p.set(xlabel="latitude [°]", ylabel="annual-mean surface temperature [K]", xticks=range(-90, 91, 30))
        p.legend(title="obliquity")
        q.axhline(0, color="0.6", lw=0.8)
        q.axvspan(48, 60, color="0.9", label="accepted range of the sign change, 54 ± 6°")
        q.plot([e for e, _ in cases], diff, "o-", color="C0", label="model")
        q.set(xlabel="obliquity [°]", ylabel="pole − equator [K]")
        q.legend()
        f.savefig(a.fig, dpi=90)


if __name__ == "__main__":
    main()
