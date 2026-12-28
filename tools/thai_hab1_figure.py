#!/usr/bin/env python3
"""Figure of a THAI Hab 1 run: temperatures against the four published models, the way to balance, heat going into ice.

  python tools/thai_hab1_figure.py RUN OUT.png      (no wind is read; models: docs/plans/planet-item-rules.md, "Hab 1")
"""
import json
import math
import pathlib
import sys

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from thai_hab1 import BLOCK, LF, RHO_ICE, Grid, summary  # noqa: E402

MODELS = {"night side": ((224.2, 219.6, 224.2, 202.4), (191.6, 235.1)), "whole planet": ((245.6, 242.2, 244.0, 231.6), (224.6, 252.6)),
          "day side": ((266.9, 264.8, 263.7, 260.7), (257.6, 270.0))}
BLUE, ORANGE, INK, SOFT = "#257de0", "#f47230", "#191919", "#666666"


def main():
    run, out = pathlib.Path(sys.argv[1]), sys.argv[2]
    meta = json.loads((run / "meta.json").read_text())
    g, dt = Grid(meta), float(meta["config"]["dt"])
    d = np.genfromtxt(run / "diagnostics.csv", delimiter=",", names=True)
    t = d["time_s"] / 86400.0
    n = int(t[-1] // BLOCK)
    area = 4 * math.pi * float(meta["planet"]["radius"]) ** 2

    def field(name, day):
        f = np.load(run / "fields" / f"{name}_{round(day * 86400 / dt):06d}.npy")
        return f.reshape(f.shape[-2:])

    ts, loss, ice, side = [], [], [], {"night side": [], "day side": [], "whole planet": []}
    for i in range(n):
        lo, hi = i * BLOCK, (i + 1) * BLOCK
        a, b, sec = int(np.argmin(abs(t - lo))), int(np.argmin(abs(t - hi))), BLOCK * 86400.0
        ts.append(d["ts"][(t > lo + 1e-6) & (t <= hi + 1e-6)].mean())
        loss.append(-(d["cum_toa_net"][b] - d["cum_toa_net"][a]) / area / sec)
        ice.append(RHO_ICE * LF * (g.mean(field("sit", hi)) - g.mean(field("sit", lo))) / sec
                   + (LF * (d["surface_water"][b] - d["surface_water"][a]) + d["cum_ice_cap"][b] - d["cum_ice_cap"][a]) / area / sec)
        if i >= n - 10:
            f = np.mean([field("ts", x) for x in np.arange(lo + 6, hi + 1, 6)], axis=0)
            for k, s in (("night side", "night"), ("day side", "day"), ("whole planet", None)):
                side[k].append(g.mean(f, s))
    year = np.arange(1, n + 1)
    plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
                         "axes.edgecolor": "#cccccc", "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(1, 3, figsize=(13, 4.2), constrained_layout=True)
    for y, (k, (m, (lo, hi))) in enumerate(MODELS.items()):
        ax[0].plot([lo, hi], [y, y], lw=10, color="#e4e4e4", solid_capstyle="butt", label="accepted range" if y == 0 else None)
        ax[0].plot(m, [y] * 4, "o", ms=8, mfc="white", mec=SOFT, mew=1.5, label="four published models" if y == 0 else None)
        v = summary(side[k])[0]
        ax[0].plot(v, y, "D", ms=9, color=BLUE, mec="white", mew=1.5, label="our run, last ten years" if y == 0 else None)
        ax[0].annotate(f"{v:.1f}", (v, y), (0, 11), textcoords="offset points", ha="center", color=INK)
    ax[0].set(yticks=range(3), yticklabels=list(MODELS), ylim=(-0.6, 3.1), xlabel="surface temperature [K]", title="Warmer than all four models")
    ax[0].legend(frameon=False, loc="upper left", fontsize=9)
    ax[1].plot(year, ts, lw=2, color=BLUE)
    ax[1].set(xlabel="model year (366 days)", ylabel="global surface temperature [K]", ylim=(247.5, 255), title="Still cooling slowly")
    ax[1].annotate("year 1: 266.8 K, off the scale", (2.4, 254.4), color=SOFT, fontsize=9)
    ax[2].plot(year, loss, lw=2, color=BLUE, label="lost to space")
    ax[2].plot(year, ice, lw=2, ls=(0, (4, 3)), color=ORANGE, label="set free by freezing (ice, snow, ice removed)")
    ax[2].set(xlabel="model year (366 days)", ylabel="heat flow [W/m²]", ylim=(0, 12), title="The loss is the heat of growing ice")
    ax[2].legend(frameon=False, fontsize=9)
    for a in ax:
        a.title.set_fontsize(11)
        a.set_axisbelow(True)
        a.grid(color="#eeeeee", lw=0.8)
    for a in ax[1:]:
        a.set_xticks([1, 5, 10, 15, 20])
    fig.savefig(out, dpi=130)
    for i in range(n):
        print(f"year {i + 1:2d}: T_s {ts[i]:.2f} K, lost {loss[i]:.2f}, set free by freezing {ice[i]:.2f} W/m2")


if __name__ == "__main__":
    main()
