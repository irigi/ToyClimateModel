#!/usr/bin/env python3
"""P10 G2: maps of a world's remap.

  tools/g2_relief_plot.py raster <world_dir> [<world_dir> ...] --out FIG
      per world: the history's map as written (heightmap.npy, nearest icosphere cell) beside the step-a
      raster (relief/raster.npy), a zoom of each, and the hypsometry of both (area-weighted, 100 m bins).
  tools/g2_relief_plot.py detail <world_dir> [...] --out FIG
      per world: the step-b relief (relief/detail.npy); a 40°x40° zoom, raster | detail (| ETOPO at
      0.25° for Earth's folder, etopo_q.npy); hypsometry of raster, detail (and ETOPO).
  tools/g2_relief_plot.py rivers NAME=DIR[:Z.npy] [...] --out FIG [--zoom LAT LON]
      per dataset (a step-c folder <world>/relief, or a `toyclim world drainage` folder with its heightmap):
      the relief with rivers (A >= 10^4 km^2, width by log area) and lakes, and a 40°x40° zoom.
  tools/g2_relief_plot.py coasts <world_dir> --out FIG [--zoom LAT LON]
      one world, before and after the coasts step: the whole map (relief/coast.npy) with the margin
      after (continental.npy, red); a 30°x30° zoom of the raster (relief/raster.npy) with the cells'
      margin (black), the same zoom after with the margin after (red) and the cells' margin (black,
      thin); for Earth's folder a third zoom of ETOPO at 0.25° (etopo_q.npy) with its margin depth.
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


def land_share(z):
    w = np.broadcast_to(area_weights(z.shape[0])[:, None], z.shape)
    return float((w * (z > 0)).sum() / w.sum())


def detail_fig(worlds, out, zoom=None):
    fig, axs = plt.subplots(len(worlds), 3, figsize=(17, 3.9 * len(worlds)), squeeze=False,
                            gridspec_kw=dict(width_ratios=[1.6, 1.6, 1]))
    for r, d in enumerate(worlds):
        name = os.path.basename(os.path.normpath(d))
        ras = np.load(os.path.join(d, "relief", "raster.npy")).astype(float)
        det = np.load(os.path.join(d, "relief", "detail.npy")).astype(float)
        ep = os.path.join(d, "etopo_q.npy")
        eto = np.load(ep).astype(float) if os.path.exists(ep) else None
        shaded(axs[r, 0], det, [0, 360, -90, 90], f"{name}: step b (raster + detail), 0.25°")
        nl = det.shape[0]
        s = int(40 * nl / 180)
        if zoom is not None:
            i = int((90 - zoom[0]) * nl / 180)
            j = int((zoom[1] % 360) * nl / 180)
        else:
            i, j = np.unravel_index(np.argmax(ras), ras.shape)
        i0 = int(np.clip(i - s // 2, 0, nl - s))
        cols = (np.arange(j - s // 2, j + s // 2) % det.shape[1])
        tiles = [ras, det] + ([eto] if eto is not None else [])
        z = np.concatenate([t[i0:i0 + s][:, cols] for t in tiles], axis=1)
        lat0 = 90 - i0 * 180 / nl
        lon0 = (j - s // 2) * 360 / det.shape[1]
        shaded(axs[r, 1], z, [lon0, lon0 + 40 * len(tiles), lat0 - 40, lat0],
               "zoom 40°×40°: raster | step b" + (" | ETOPO at 0.25°" if eto is not None else ""))
        x, ha = hyps(ras)
        _, hb = hyps(det)
        axs[r, 2].plot(x, ha, lw=0.8, label=f"raster (land {land_share(ras):.3f})")
        axs[r, 2].plot(x, hb, lw=0.8, label=f"step b (land {land_share(det):.3f})")
        if eto is not None:
            _, hc = hyps(eto)
            axs[r, 2].plot(x, hc, lw=0.8, color="k", label=f"ETOPO 0.25° (land {land_share(eto):.3f})")
        axs[r, 2].set_yscale("log")
        axs[r, 2].set_ylim(1e-5, 0.1)
        axs[r, 2].set_title("hypsometry (area share per 100 m)", fontsize=8)
        axs[r, 2].set_xlabel("height above sea level [m]", fontsize=7)
        axs[r, 2].tick_params(labelsize=6)
        axs[r, 2].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(out, dpi=100)


def rivers_fig(sets, out, zoom=None, a_c=1e4):
    fig, axs = plt.subplots(len(sets), 2, figsize=(19, 4.9 * len(sets)), squeeze=False,
                            gridspec_kw=dict(width_ratios=[2, 1]))
    for r, spec in enumerate(sets):
        name, rest = spec.split("=", 1)
        d, _, zp = rest.partition(":")
        z = np.load(zp if zp else os.path.join(d, "relief.npy")).astype(float)
        area = np.load(os.path.join(d, "area.npy")).astype(float)
        lakes = np.load(os.path.join(d, "lakes.npy")).astype(float)
        ocean = np.load(os.path.join(d, "ocean.npy")) > 0.5
        nl, nc = z.shape
        riv = (~ocean) & (area >= a_c)
        # global
        shaded(axs[r, 0], z, [0, 360, -90, 90], f"{name}: relief, rivers (A ≥ {a_c:.0e} km²) and lakes (> 50 m)")
        ii, jj = np.nonzero(riv)
        lw = np.log10(area[riv] / a_c) + 0.3
        axs[r, 0].scatter((jj + 0.5) * 360 / nc, 90 - (ii + 0.5) * 180 / nl, s=lw * 0.6, c="navy", lw=0)
        li, lj = np.nonzero((lakes > 50) & ~ocean)
        axs[r, 0].scatter((lj + 0.5) * 360 / nc, 90 - (li + 0.5) * 180 / nl, s=0.4, c="cyan", lw=0)
        axs[r, 0].set_xlim(0, 360)
        axs[r, 0].set_ylim(-90, 90)
        # zoom
        s = int(40 * nl / 180)
        if zoom is not None:
            i = int((90 - zoom[0]) * nl / 180)
            j = int((zoom[1] % 360) * nl / 180)
        else:
            big = np.where(riv, area, 0)
            i, j = np.unravel_index(np.argmax(big), big.shape)
        i0 = int(np.clip(i - s // 2, 0, nl - s))
        cols = (np.arange(j - s // 2, j + s // 2) % nc)
        zz = z[i0:i0 + s][:, cols]
        lat0 = 90 - i0 * 180 / nl
        lon0 = (j - s // 2) * 360 / nc
        shaded(axs[r, 1], zz, [lon0, lon0 + 40, lat0 - 40, lat0], "zoom 40°×40°: rivers, lakes")
        rz = riv[i0:i0 + s][:, cols]
        az = area[i0:i0 + s][:, cols]
        ii, jj = np.nonzero(rz)
        axs[r, 1].scatter(lon0 + (jj + 0.5) * 40 / s, lat0 - (ii + 0.5) * 40 / s,
                          s=(np.log10(az[rz] / a_c) + 0.3) * 6, c="navy", lw=0)
        lz = (lakes[i0:i0 + s][:, cols] > 50) & ~ocean[i0:i0 + s][:, cols]
        ii, jj = np.nonzero(lz)
        axs[r, 1].scatter(lon0 + (jj + 0.5) * 40 / s, lat0 - (ii + 0.5) * 40 / s, s=3, c="cyan", lw=0)
        axs[r, 1].set_xlim(lon0, lon0 + 40)
        axs[r, 1].set_ylim(lat0 - 40, lat0)
    fig.tight_layout()
    fig.savefig(out, dpi=100)


def coasts_fig(world, out, zoom=None):
    import csv
    rel = os.path.join(world, "relief")
    raster = np.load(os.path.join(rel, "raster.npy")).astype(float)
    after = np.load(os.path.join(rel, "coast.npy")).astype(float)
    cont_after = np.load(os.path.join(rel, "continental.npy")) > 0.5
    cell = np.load(os.path.join(rel, "cell.npy")).astype(int)
    cc = np.array([r["continental"] == "1" for r in csv.DictReader(open(os.path.join(world, "moment.csv")))])
    cont_before = cc[cell]
    etopo = os.path.join(world, "etopo_q.npy")
    etopo = np.load(etopo).astype(float) if os.path.exists(etopo) else None
    nlat, nlon = raster.shape
    step = 180 / nlat
    s = int(round(30 / step))
    if zoom is None:
        # the 30°x30° box (on a 5° lattice, 60 S - 60 N) with the most margin pixels after
        m = np.zeros_like(cont_after)
        m[:, :-1] |= cont_after[:, :-1] != cont_after[:, 1:]
        best = (-1, 0, 0)
        for lat0 in range(-45, 61, 5):
            for lon0 in range(0, 360, 5):
                i0 = int(round((90 - lat0) / step))
                j = (np.arange(int(round(lon0 / step)), int(round(lon0 / step)) + s)) % nlon
                c = m[i0:i0 + s][:, j].sum()
                if c > best[0]:
                    best = (c, lat0, lon0)
        lat0, lon0 = best[1], best[2]
    else:
        lat0, lon0 = zoom[0] + 15, zoom[1] - 15
    i0 = int(round((90 - lat0) / step))
    cols = (np.arange(int(round(lon0 / step)), int(round(lon0 / step)) + s)) % nlon
    ext = [lon0, lon0 + 30, lat0 - 30, lat0]
    zoom_of = lambda a: a[i0:i0 + s][:, cols]  # noqa: E731
    n = 4 if etopo is not None else 3
    fig, axs = plt.subplots(1, n, figsize=(5.2 * n + 3, 4.6), gridspec_kw=dict(width_ratios=[2] + [1] * (n - 1)))
    name = os.path.basename(os.path.normpath(world))
    shaded(axs[0], after, [0, 360, -90, 90], f"{name}: after the coasts step, crust margin after (red)")
    axs[0].contour(np.linspace(0, 360, nlon), np.linspace(90, -90, nlat), cont_after.astype(float), [0.5],
                   colors="r", linewidths=0.3)
    axs[0].add_patch(plt.Rectangle((lon0, lat0 - 30), 30, 30, fill=False, ec="k", lw=1))
    x = np.linspace(lon0, lon0 + 30, s)
    y = np.linspace(lat0, lat0 - 30, s)
    shaded(axs[1], zoom_of(raster), ext, "before (step a): cells' margin (black)")
    axs[1].contour(x, y, zoom_of(cont_before).astype(float), [0.5], colors="k", linewidths=0.8)
    shaded(axs[2], zoom_of(after), ext, "after: margin after (red), cells' (black)")
    axs[2].contour(x, y, zoom_of(cont_before).astype(float), [0.5], colors="k", linewidths=0.4)
    axs[2].contour(x, y, zoom_of(cont_after).astype(float), [0.5], colors="r", linewidths=0.8)
    if etopo is not None:
        w = np.cos(np.radians(90 - (np.arange(nlat) + 0.5) * step))[:, None] * np.ones((1, nlon))
        fc = (w * cont_before).sum() / w.sum()
        order = np.argsort(etopo.ravel(), kind="stable")[::-1]
        lev = etopo.ravel()[order][np.searchsorted(np.cumsum((w / w.sum()).ravel()[order]), fc)]
        shaded(axs[3], zoom_of(etopo), ext, f"ETOPO at 0.25°: {lev:.0f} m contour (red)")
        axs[3].contour(x, y, zoom_of(etopo), [lev], colors="r", linewidths=0.8)
    fig.tight_layout()
    fig.savefig(out, dpi=110)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["raster", "detail", "rivers", "coasts"])
    ap.add_argument("worlds", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--zoom", type=float, nargs=2, default=None, help="centre lat lon of the zoom")
    a = ap.parse_args()
    if a.what == "raster":
        raster_fig(a.worlds, a.out)
    elif a.what == "coasts":
        coasts_fig(a.worlds[0], a.out, a.zoom)
    elif a.what == "rivers":
        rivers_fig(a.worlds, a.out, a.zoom)
    else:
        detail_fig(a.worlds, a.out, a.zoom)


if __name__ == "__main__":
    main()
