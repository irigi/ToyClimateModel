#!/usr/bin/env python3
"""P7 item 7, 23.5 degrees after year 60: the tests and the figure of docs/plans/investigation-dry-planet.md, section L. Information only.

    python tools/item7_end.py C1 ... C7 --fig out.png      pieces of 10 years in order; the last two are compared"""
import argparse
import json
import pathlib

import numpy as np

from item7_drift import chance, exact, fit, years


def mean_err(y):
    """Mean and its error (1 s.e.), widened for the memory of neighbouring years."""
    e = y - y.mean()
    r = max(0.0, float((e[1:] * e[:-1]).sum() / (e @ e)))
    return y.mean(), y.std(ddof=1) / np.sqrt(len(y)) * np.sqrt((1 + r) / (1 - r))


def fall(name, a, b):
    (p, q), (u, v) = mean_err(a), mean_err(b)
    s = 2 * np.hypot(q, v)
    print(f"{name}: {p:.3f} +- {q:.3f} then {u:.3f} +- {v:.3f}, change {u - p:+.3f}, two errors {s:.3f}")
    return u - p, s


def ice(run):
    """Ice cover [share of the globe]: ten-year mean, and the snapshots at the end of each year."""
    run = pathlib.Path(run)
    g = json.loads((run / "meta.json").read_text())["grid"]
    w = np.array(g["weights"]) / np.sum(g["weights"])
    m = lambda f: float(w @ np.load(f).astype(float).mean(-1))
    snaps = sorted((run / "fields").glob("sic_*.npy"))[-10:]
    assert len(snaps) == 10
    return m(run / "climatology/mean_sic.npy"), [m(f) for f in snaps]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--fig", required=True)
    a = ap.parse_args()
    Y = [years(r) for r in a.runs]
    x, T = np.concatenate([y[0] for y in Y]), np.concatenate([y[1]["ts"] for y in Y])
    n, cap = exact(a.runs[-3:])  # first entry: second year of the first of the three
    n = n + cap
    assert len(n) == 29
    I = [ice(r) for r in a.runs]
    print("ice cover, ten-year means:", " ".join(f"{i[0]:.4f}" for i in I), "| snapshots of the last two pieces:", " ".join(f"{s:.4f}" for i in I[-2:] for s in i[1]))
    d, s = fall("net at the top less residual, with ice-cap heat, last piece but one and last [W m-2]", n[9:19], n[19:29])
    gone = I[-1][0] < 0.001
    print("2. EXPECTATION:", "not tested" if not gone else "borne out" if d < -s else "not borne out")
    t = T[-10:]
    b, e, _ = fit(np.arange(10.0), t)
    q, _ = chance(np.arange(10.0), t)
    d, s = fall("3. T_s of the last piece, first five years then last five [K]", t[:5], t[5:])
    first = q > 0.05 and abs(d) < s
    print(f"trend {b:+.4f} +- {e:.4f}, plus two errors {b + 2 * e:+.4f} K/yr, chance {100 * q:.0f} %")
    print("3. ROBUST?", "still drifting within the limit" if not first else "robust" if b + 2 * e < 0.02 else "settled by the rule, further drift not excluded")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    f, (p, q) = plt.subplots(2, 1, figsize=(8, 6), sharex=True, constrained_layout=True)
    p.plot(x, T, "o-", ms=3, color="C3")
    p.set(ylabel="annual mean surface\ntemperature, globe [K]", title="Tilt 23.5°, 50 m ocean, T21")
    q.plot(x + 0.5, [s for i in I for s in i[1]], "o", ms=3, color="C0", label="one moment at each year's end")
    for k, i in enumerate(I):
        q.plot([10 + 10 * k, 20 + 10 * k], [i[0]] * 2, color="k", lw=2, label="mean of ten years" if k == 0 else None)
    q.set(xlabel="model year", ylabel="ice cover [share of globe]", ylim=(-0.004, None))
    q.legend()
    for z in (p, q):
        z.grid(alpha=0.3)
        for k in range(20, 80, 10):
            z.axvline(k, color="0.8", lw=0.8)
    f.savefig(a.fig, dpi=110)


if __name__ == "__main__":
    main()
