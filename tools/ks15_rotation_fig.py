#!/usr/bin/env python3
"""Figure mirroring Kaspi & Showman (2015) Fig. 5 (4 Omega_E row) and Fig. 8a, for benchmark item 2
(question 165). Read-only: uses the online climatology of each run (window: climatology start to end).

Rows: one per run (e.g. T21 and T42 at 4 Omega_E). Left column: zonal-mean u, contours every 5 m/s
(zero thick), over the mean meridional mass streamfunction psi = 2 pi a cos(phi) (p_s/g) int_0^sigma [v] dsigma
(the definition of tools/gray_bench.py; red counter-clockwise, blue clockwise, as KS15). Right column: zonal-mean
T (210-290 K, as KS15) with the eddy momentum flux [u'v'] contoured every 2 m^2/s^2 (black positive, gray
negative). Vertical axis sigma * 1000 hPa. Bottom panel: equator - pole T_s (rows) against the rotation rate,
model values given on the command line against KS15 Fig. 8a (read off the figure, docs/papers/kaspi_showman2015.md).

Usage: tools/ks15_rotation_fig.py OUT.png --run LABEL=DIR [--run ...] --sweep "0.25:35.9,0.5:37.5,..."
       [--sweep-t42 "4:59.6"]
"""
import argparse
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

PAPER_8A = {1 / 8: 29, 1 / 4: 36, 1 / 2: 35.5, 1: 40, 2: 47, 4: 59}


def load(run):
    meta = json.load(open(os.path.join(run, "meta.json")))
    c = os.path.join(run, "climatology")
    lat = np.asarray(meta["grid"]["lat"])
    sigma = np.asarray(meta["sigma"])
    u = np.load(os.path.join(c, "zonal_u.npy"))
    v = np.load(os.path.join(c, "zonal_v.npy"))
    t = np.load(os.path.join(c, "zonal_t.npy"))
    uv = np.load(os.path.join(c, "zonal_eddy_uv.npy"))
    ps = np.load(os.path.join(c, "zonal_ps.npy")).reshape(-1)
    a = meta["planet"]["radius"]
    g = meta["planet"]["gravity"]
    dsig = np.diff(np.concatenate([[0.0], 0.5 * (sigma[1:] + sigma[:-1]), [1.0]]))
    psi = 2 * np.pi * a * np.cos(lat)[None, :] * ps[None, :] / g * np.cumsum(v * dsig[:, None], axis=0)
    return np.degrees(lat), sigma * 1000.0, u, t, uv, psi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--run", action="append", required=True, help="LABEL=DIR")
    ap.add_argument("--sweep", required=True, help="model T21 points 'omega:dT,...'")
    ap.add_argument("--sweep-t42", default="", help="model T42 points 'omega:dT,...'")
    args = ap.parse_args()
    runs = [r.split("=", 1) for r in args.run]
    n = len(runs)
    fig = plt.figure(figsize=(11, 3.0 * n + 3.4))
    gs = fig.add_gridspec(n + 1, 2, height_ratios=[1] * n + [1.15], hspace=0.45, wspace=0.18)
    for i, (label, run) in enumerate(runs):
        phi, p, u, t, uv, psi = load(run)
        ax = fig.add_subplot(gs[i, 0])
        lim = np.abs(psi).max()
        cf = ax.contourf(phi, p, psi / 1e10, levels=np.linspace(-lim, lim, 17) / 1e10, cmap="RdBu", extend="both")
        lev = np.arange(5, 60, 5)
        ax.contour(phi, p, u, levels=lev, colors="k", linewidths=0.7)
        ax.contour(phi, p, u, levels=-lev[::-1], colors="0.45", linewidths=0.7, linestyles="dashed")
        ax.contour(phi, p, u, levels=[0], colors="k", linewidths=1.8)
        # jet maxima by the rule of tools/gray_bench.py (level nearest sigma 0.2, hemisphere-averaged, > 5 m/s)
        k = int(np.argmin(np.abs(p - 200.0)))
        m = len(phi) // 2
        uh = 0.5 * (u[k] + u[k][::-1])[:m]
        for j in range(m):
            if uh[j] > 5 and (j == 0 or uh[j] >= uh[j - 1]) and (j == m - 1 or uh[j] >= uh[j + 1]):
                for sgn in (1, -1):
                    ax.plot(sgn * abs(phi[j]), p[k], "v", color="#f2c200", mec="k", ms=9, zorder=5)
                ax.annotate(f"{abs(phi[j]):.0f}°, {uh[j]:.0f} m/s", (abs(phi[j]), p[k]), xytext=(4, 6),
                            textcoords="offset points", fontsize=7)
        ax.set_ylim(1000, 100)
        ax.set_xlim(-80, 80)
        ax.set_xticks([-60, -30, 0, 30, 60])
        ax.set_ylabel("σ × 1000 (hPa)")
        ax.set_title(f"{label}: [u] every 5 m/s, ψ (10¹⁰ kg/s, max {lim / 1e10:.1f}); ▼ jets", fontsize=9)
        cb = fig.colorbar(cf, ax=ax, pad=0.01, fraction=0.04)
        cb.ax.tick_params(labelsize=7)
        ax2 = fig.add_subplot(gs[i, 1])
        cf2 = ax2.contourf(phi, p, t, levels=np.arange(210, 292.5, 5), cmap="magma", extend="both")
        lv = np.arange(2, 40, 2)
        ax2.contour(phi, p, uv, levels=lv, colors="k", linewidths=0.6)
        ax2.contour(phi, p, uv, levels=-lv[::-1], colors="0.75", linewidths=0.6)
        ax2.set_ylim(1000, 100)
        ax2.set_xlim(-80, 80)
        ax2.set_xticks([-60, -30, 0, 30, 60])
        ax2.set_title(f"{label}: [T] (K), [u'v'] every 2 m²/s² (black +, gray −)", fontsize=9)
        cb2 = fig.colorbar(cf2, ax=ax2, pad=0.01, fraction=0.04)
        cb2.ax.tick_params(labelsize=7)
        if i == n - 1:
            ax.set_xlabel("Latitude")
            ax2.set_xlabel("Latitude")
    ax = fig.add_subplot(gs[n, :])
    po = sorted(PAPER_8A)
    ax.plot(po, [PAPER_8A[o] for o in po], "o-", color="0.35", lw=2, ms=8, label="KS15 Fig. 8a (read, ±1–2 K)")
    sw = sorted((float(a), float(b)) for a, b in (x.split(":") for x in args.sweep.split(",")))
    ax.plot([a for a, _ in sw], [b for _, b in sw], "s-", color="#2a6fdb", lw=2, ms=8, label="model T21")
    if args.sweep_t42:
        s4 = [(float(a), float(b)) for a, b in (x.split(":") for x in args.sweep_t42.split(","))]
        ax.plot([a for a, _ in s4], [b for _, b in s4], "D", color="#d4552b", ms=10, label="model T42")
        for a, b in s4:
            ax.annotate(f"T42 {b:.1f} K", (a, b), xytext=(12, -4), textcoords="offset points", fontsize=8)
    ax.annotate(f"T21 {sw[-1][1]:.1f} K", sw[-1], xytext=(12, -4), textcoords="offset points", fontsize=8)
    ax.set_xscale("log")
    ax.set_xticks([1 / 8, 1 / 4, 1 / 2, 1, 2, 4])
    ax.set_xticklabels(["1/8", "1/4", "1/2", "1", "2", "4"])
    ax.set_xlabel("Rotation rate (Ω_E)")
    ax.set_ylabel("equator − pole T_s (K)")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8, loc="upper left", frameon=False)
    fig.savefig(args.out, dpi=130, bbox_inches="tight")


if __name__ == "__main__":
    main()
