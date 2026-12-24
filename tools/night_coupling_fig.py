#!/usr/bin/env python3
"""Figure of the three ground budgets under night or polar air (progress entry "2026-12-23 (14)").  usage: night_coupling_fig.py OUT.png"""
import json
import sys

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import night_coupling as nc
from night_coupling_earth import MAPS, TCM
from night_coupling_gray import clim, regions

TERMS = ["longwave\nfrom the air", "emission", "turbulence\n(sensible)", "evaporation", "sunlight", "stored heat,\nsoil and snow"]
INK, INK2 = "#191919", "#666666"


def gray(run, locked, region):
    s = nc.State(run)
    w = regions(s, locked)[region]
    m = {k: nc.wmean(clim(run, "mean_" + k), w) for k in ("rlds", "rlus", "shf", "lhf", "sfc_net")}
    sun = m["sfc_net"] - m["rlds"] + m["rlus"] + m["shf"] + m["lhf"]
    return [m["rlds"], -m["rlus"], -m["shf"], -m["lhf"], sun, -m["sfc_net"]]


def earth():
    run = TCM / "out/q56/gate_view"
    rows = [r for r in json.loads((MAPS / "out/final/gate/dtr/rows.json").read_text()) if r["land"] > 0.99]
    names = [s["name"] for s in json.loads((run / "stations/stations.json").read_text())["stations"]]
    t, meta = np.load(run / "stations/time.npy").astype(float), json.loads((run / "meta.json").read_text())
    F = {k: np.load(run / f"stations/{k}.npy").astype(float) for k in ("rlds", "rlus", "shf", "lhf", "rsds")}
    b = []
    for r in rows:
        j, lh = names.index(r["name"]), nc.solar_hours(t, r["lon"], meta) % 24
        s = ((lh >= 21) | (lh < 5)) & (F["rsds"][:, j] < 1)
        d, u, sh, la = (F[k][s, j].mean() for k in ("rlds", "rlus", "shf", "lhf"))
        b.append([d, -u, -sh, -la, 0.0, u - d + sh + la])
    return np.mean(b, 0), len(b)


def main(out):
    e, n = earth()
    panels = [("Locked planet (item 1, fast, T42)\nnight, poleward of 80°; air 6 K warmer than ground", [("", gray("out/item1_paper/ms10_fast_paper_t42", True, "poleward of 80, night"), "#257de0")]),
              ("Pressure sweep (item 9), pole (86°)\nground 0.6 and 0.4 K warmer than air", [("1 bar", gray("out/item9/ks15_p1_flux_t21", False, "last row N+S"), "#257de0"),
                                                                                    ("3 bar", gray("out/item9/ks15_p3_flux_t21", False, "last row N+S"), "#f47230")]),
              (f"Earth, 21–5 h, {n} land stations\nair 2.5 K warmer than ground (all land cells)", [("", e, "#257de0")])]
    fig, ax = plt.subplots(1, 3, figsize=(13, 4.6), sharex=True, sharey=True)
    y = np.arange(len(TERMS))
    for a, (title, series) in zip(ax, panels):
        k = len(series)
        hgt = 0.62 / k
        for i, (name, v, c) in enumerate(series):
            yy = y + (i - (k - 1) / 2) * (hgt + 0.03)
            a.barh(yy, v, hgt, color=c, label=name or None)
            for p, x in zip(yy, v):
                a.text(x + (6 if x >= 0 else -6), p, f"{x:+.0f}" if abs(x) >= 0.5 else "0", va="center", ha="left" if x >= 0 else "right", fontsize=8.5, color=INK)
            print(title.split("\n")[0], name, " ".join(f"{x:+.1f}" for x in v))
        a.axvline(0, color=INK2, lw=0.8)
        a.set_title(title, fontsize=9.5, color=INK, loc="left")
        a.grid(axis="x", color="#e4e4e4", lw=0.6)
        a.set_axisbelow(True)
        a.tick_params(colors=INK2, labelsize=8.5, length=0)
        for s in a.spines.values():
            s.set_visible(False)
        if k > 1:
            a.legend(frameon=False, fontsize=8.5, loc="lower right")
    ax[0].set_yticks(y, TERMS)
    ax[0].invert_yaxis()
    ax[0].set_xlim(-460, 420)
    for a in ax:
        a.set_xlabel("W/m², + warms the ground", fontsize=8.5, color=INK2)
    fig.tight_layout()
    fig.savefig(out, dpi=130, facecolor="white")


if __name__ == "__main__":
    main(sys.argv[1])
