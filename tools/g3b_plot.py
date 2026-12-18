#!/usr/bin/env python3
"""Figures of the G3b world editing (P10): imported, edited and painted worlds.

    .venv/bin/python -I tools/g3b_plot.py import  --out docs/figures/P10/g3b/image_import.png \
        WORLD_DIR[:label] ...        # maps and hypsometry of imported worlds
    .venv/bin/python -I tools/g3b_plot.py compare --out FIG BASE_DIR EDIT_DIR[:label[:W,E,S,N]] ...
                                     # edited worlds beside the base: map, difference, coasts;
                                     # W,E,S,N zooms both panels (degrees, -180..180)
    .venv/bin/python -I tools/g3b_plot.py paint --out FIG EARTH_NPY WORLD_DIR[:label[:LAT]] ...
                                     # painted worlds: the image, the world, a profile along
                                     # latitude LAT, hypsometry against Earth's

A world directory holds `heightmap.npy` (row 0 north, column 0 at 0° E) and `world.json`.
Maps are drawn from -180° to 180° (turned), thinned to at most 1440 columns for the figure.
"""
import argparse
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def load(d, full=False):
    d = pathlib.Path(d)
    h = np.load(d / "heightmap.npy", mmap_mode="r")
    step = 1 if full else max(1, h.shape[1] // 1440)
    h = np.asarray(h[::step, ::step], dtype=np.float32)
    h = np.roll(h, h.shape[1] // 2, axis=1)  # -180 .. 180
    return h, json.loads((d / "world.json").read_text())


def extent():
    return [-180, 180, -90, 90]


def topo(ax, h, title):
    im = ax.imshow(h, extent=extent(), cmap="terrain", vmin=-7000, vmax=7000, interpolation="nearest")
    ax.contour(np.linspace(-180, 180, h.shape[1]), np.linspace(90, -90, h.shape[0]), h, [0.0],
               colors="k", linewidths=0.4)
    ax.set_title(title, fontsize=9)
    ax.set_xticks(range(-180, 181, 60))
    ax.set_yticks(range(-90, 91, 30))
    ax.tick_params(labelsize=7)
    return im


def hyps(ax, worlds):
    for h, label in worlds:
        nlat = h.shape[0]
        w = np.cos(np.radians(90 - (np.arange(nlat) + 0.5) * 180 / nlat))[:, None] * np.ones_like(h)
        bins = np.arange(-11000, 9001, 250)
        f, _ = np.histogram(h, bins, weights=w)
        ax.plot(0.5 * (bins[1:] + bins[:-1]) / 1000, f / w.sum() * 100, label=label, lw=1)
    ax.set_xlabel("elevation [km]", fontsize=8)
    ax.set_ylabel("area per 250 m [%]", fontsize=8)
    ax.tick_params(labelsize=7)
    ax.legend(fontsize=7)


def cmd_import(a):
    worlds = []
    for spec in a.worlds:
        d, _, label = spec.partition(":")
        h, j = load(d)
        hy = j["hypsometry"]
        label = label or j["name"]
        worlds.append((h, label, j, hy))
    n = len(worlds)
    fig = plt.figure(figsize=(11, 3.0 * ((n + 1) // 2) + 3.0))
    gs = fig.add_gridspec((n + 1) // 2 + 1, 2)
    for k, (h, label, j, hy) in enumerate(worlds):
        ax = fig.add_subplot(gs[k // 2, k % 2])
        v = j.get("vertical", {})
        topo(ax, h, f"{label}: land {hy['land_fraction']:.3f}, mean land {hy['mean_land_m']:.0f} m, "
                    f"ocean {hy['mean_ocean_depth_m']:.0f} m\n{j['source']['format']}; sea level: "
                    f"{v.get('sea_level_from', '?')}\nscale: {v.get('scale_from', '?')}")
    ax = fig.add_subplot(gs[-1, :])
    hyps(ax, [(h, label) for h, label, _, _ in worlds])
    fig.tight_layout()
    fig.savefig(a.out, dpi=110)


def cmd_compare(a):
    base, bj = load(a.base, full=True)
    edits = []
    for spec in a.edits:
        d, _, rest = spec.partition(":")
        label, _, zoom = rest.partition(":")
        h, j = load(d, full=True)
        z = [float(x) for x in zoom.split(",")] if zoom else [-180, 180, -90, 90]
        edits.append((h, label or j["name"], j, z))
    n = len(edits)
    fig, axes = plt.subplots(n, 2, figsize=(12, 3.4 * n), squeeze=False)
    nlat, nlon = base.shape
    lon = -180 + (np.arange(nlon) + 0.5) * 360 / nlon
    lat = 90 - (np.arange(nlat) + 0.5) * 180 / nlat
    for k, (h, label, j, (w, e, s_, n_)) in enumerate(edits):
        cols = (lon >= w) & (lon <= e)
        rows = (lat >= s_) & (lat <= n_)
        step = max(1, int(cols.sum() // 1440))
        sub = lambda x: x[rows][:, cols][::step, ::step]
        hb, he, lo, la = sub(base), sub(h), lon[cols][::step], lat[rows][::step]
        ext = [lo[0], lo[-1], la[-1], la[0]]
        hy = j["hypsometry"]
        ax = axes[k, 0]
        im = ax.imshow(he, extent=ext, cmap="terrain", vmin=-7000, vmax=7000, interpolation="nearest",
                       aspect="auto" if (e - w) < 300 else "equal")
        ax.contour(lo, la, he, [0.0], colors="k", linewidths=0.4)
        ax.set_title(f"{label}: land {hy['land_fraction']:.4f} (base {bj['hypsometry']['land_fraction']:.4f})",
                     fontsize=9)
        d = he - hb
        nz = np.abs(d[d != 0])
        lim = max(100.0, float(np.percentile(nz, 99))) if nz.size else 100.0
        ax = axes[k, 1]
        ax.imshow(d, extent=ext, cmap="RdBu_r", vmin=-lim, vmax=lim, interpolation="nearest",
                  aspect="auto" if (e - w) < 300 else "equal")
        ax.contour(lo, la, hb, [0.0], colors="0.45", linewidths=0.5)
        ax.contour(lo, la, he, [0.0], colors="k", linewidths=0.6)
        ax.set_title(f"minus base (±{lim:.0f} m, red up); grey: base coast, black: new coast", fontsize=9)
        for ax in axes[k]:
            ax.tick_params(labelsize=7)
    fig.colorbar(im, ax=axes[:, 0], shrink=0.6, label="m")
    fig.savefig(a.out, dpi=110, bbox_inches="tight")


def cmd_paint(a):
    from PIL import Image

    e = np.load(a.earth, mmap_mode="r")
    e = np.asarray(e[::3, ::3], dtype=np.float32)
    worlds = []
    for spec in a.worlds:
        d, _, rest = spec.partition(":")
        label, _, lat = rest.partition(":")
        h, j = load(d)
        worlds.append((h, label or j["name"], j, float(lat or 0)))
    n = len(worlds)
    fig = plt.figure(figsize=(14, 3.2 * n + 3.0))
    gs = fig.add_gridspec(n + 1, 3, width_ratios=[1, 1, 0.8])
    root = pathlib.Path(a.root)
    for k, (h, label, j, lat) in enumerate(worlds):
        s = j["settings"]
        img = Image.open(root / s["image"]["file"]).convert("RGB")
        img = np.roll(np.asarray(img), img.size[0] // 2, axis=1)
        ax = fig.add_subplot(gs[k, 0])
        ax.imshow(img, extent=extent(), interpolation="nearest")
        if s.get("ridges"):
            r = np.asarray(Image.open(root / s["ridges"]["file"]).convert("L"))
            r = np.roll(r, r.shape[1] // 2, axis=1)
            ax.contour(np.linspace(-180, 180, r.shape[1]), np.linspace(90, -90, r.shape[0]), r, [0.5],
                       colors="r", linewidths=0.8)
        for rl in s.get("ridge", []):
            p = np.array(rl["path"])
            ax.plot((p[:, 0] + 180) % 360 - 180, p[:, 1], "r-", lw=1)
        ax.axhline(lat, color="w", lw=0.6, ls="--")
        ax.set_title(f"{label}: painted image ({s['image']['mode']}), strokes red", fontsize=9)
        ax.tick_params(labelsize=7)
        r = j["report"]
        hy = j["hypsometry"]
        topo(fig.add_subplot(gs[k, 1]), h,
             f"world {r['nlat']}×{r['nlon']}: land {hy['land_fraction']:.3f} (image {r['land_image']:.3f}), "
             f"coast mismatch {r['coast_mismatch']}\nmean land {hy['mean_land_m']:.0f} m, "
             f"ocean {hy['mean_ocean_depth_m']:.0f} m, max {hy['max_m']:.0f} m")
        ax = fig.add_subplot(gs[k, 2])
        jj = int((90 - lat) / 180 * h.shape[0])
        ax.plot(np.linspace(-180, 180, h.shape[1]), h[jj] / 1000, lw=0.8)
        ax.axhline(0, color="k", lw=0.4)
        ax.set_title(f"profile at {lat:.0f}°", fontsize=9)
        ax.set_xlabel("longitude", fontsize=8)
        ax.set_ylabel("height [km]", fontsize=8)
        ax.tick_params(labelsize=7)
    ax = fig.add_subplot(gs[-1, :])
    hyps(ax, [(e, "Earth (ETOPO5)")] + [(h, label) for h, label, _, _ in worlds])
    fig.tight_layout()
    fig.savefig(a.out, dpi=100)


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("import")
    p.add_argument("--out", required=True)
    p.add_argument("worlds", nargs="+")
    p = sp.add_parser("compare")
    p.add_argument("--out", required=True)
    p.add_argument("base")
    p.add_argument("edits", nargs="+")
    p = sp.add_parser("paint")
    p.add_argument("--out", required=True)
    p.add_argument("--root", default=".")
    p.add_argument("earth")
    p.add_argument("worlds", nargs="+")
    a = ap.parse_args()
    {"import": cmd_import, "compare": cmd_compare, "paint": cmd_paint}[a.cmd](a)


if __name__ == "__main__":
    main()
