#!/usr/bin/env python3
"""P10 G2: maps of a world's remap.

  tools/g2_relief_plot.py raster <world_dir> [<world_dir> ...] --out FIG
      per world: the history's map as written (heightmap.npy, nearest icosphere cell) beside the step-a
      raster (relief/raster.npy), a zoom of each, and the hypsometry of both (area-weighted, 100 m bins).
"""
import argparse
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LightSource, TwoSlopeNorm  # noqa: E402


def area_weights(nlat):
    lat = np.radians(90 - (np.arange(nlat) + 0.5) * 180 / nlat)
    return np.cos(lat)


def shaded(ax, z, extent, title):
    ls = LightSource(azdeg=315, altdeg=40)
    norm = TwoSlopeNorm(vmin=-7000, vcenter=0, vmax=6000)
    rgb = ls.shade(z, cmap=plt.get_cmap("terrain"), norm=norm, blend_mode="soft", vert_exag=0.02)
    ax.imshow(rgb, extent=extent, aspect="auto", interpolation="nearest")
    ax.set_title(title, fontsize=8)
    ax.tick_params(labelsize=6)


def hyps(z):
    w = np.broadcast_to(area_weights(z.shape[0])[:, None], z.shape)
    bins = np.arange(-8000, 9001, 100)
    h, _ = np.histogram(z, bins=bins, weights=w)
    return bins[:-1] + 50, h / w.sum()


def raster_fig(worlds, out):
    fig, axs = plt.subplots(len(worlds), 3, figsize=(15, 3.6 * len(worlds)), squeeze=False)
    for r, d in enumerate(worlds):
        name = os.path.basename(os.path.normpath(d))
        coarse = np.load(os.path.join(d, "heightmap.npy")).astype(float)
        fine = np.load(os.path.join(d, "relief", "raster.npy")).astype(float)
        # the coarse map to the fine shape (nearest), for one colour scale
        ci = (np.arange(fine.shape[0]) * coarse.shape[0]) // fine.shape[0]
        cj = (np.arange(fine.shape[1]) * coarse.shape[1]) // fine.shape[1]
        coarse_f = coarse[ci][:, cj]
        both = np.concatenate([coarse_f, fine], axis=0)
        shaded(axs[r, 0], both, [0, 360, -270, 90],
               f"{name}: history's map (top, nearest cell) and step-a raster (bottom)")
        axs[r, 0].axhline(-90, color="k", lw=0.5)
        # zoom on the largest land region: 40 x 40 degrees around the highest point of the raster
        i, j = np.unravel_index(np.argmax(fine), fine.shape)
        nl = fine.shape[0]
        s = int(40 * nl / 180)
        i0 = int(np.clip(i - s // 2, 0, nl - s))
        cols = (np.arange(j - s // 2, j + s // 2) % fine.shape[1])
        za = coarse_f[i0:i0 + s][:, cols]
        zb = fine[i0:i0 + s][:, cols]
        lat0 = 90 - i0 * 180 / nl
        lon0 = (j - s // 2) * 360 / fine.shape[1]
        shaded(axs[r, 1], np.concatenate([za, zb], axis=1), [lon0, lon0 + 80, lat0 - 40, lat0],
               "zoom 40°×40°: nearest cell (left) | raster (right)")
        x, ha = hyps(coarse)
        _, hb = hyps(fine)
        axs[r, 2].plot(x, ha, lw=0.8, label="history's map")
        axs[r, 2].plot(x, hb, lw=0.8, label="raster")
        land = lambda z: float((np.broadcast_to(area_weights(z.shape[0])[:, None], z.shape) * (z > 0)).sum()
                               / (area_weights(z.shape[0]).sum() * z.shape[1]))
        axs[r, 2].set_title(f"hypsometry; land {land(coarse):.3f} → {land(fine):.3f}", fontsize=8)
        axs[r, 2].set_xlabel("height above sea level [m]", fontsize=7)
        axs[r, 2].tick_params(labelsize=6)
        axs[r, 2].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(out, dpi=100)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["raster"])
    ap.add_argument("worlds", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    raster_fig(a.worlds, a.out)


if __name__ == "__main__":
    main()
