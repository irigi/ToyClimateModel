"""Drawn rain near dry cells, before and after (fine-detail D2, docs/figures/fine_detail/d2_rain_edges.png).

The dumps come from the ignored test `atlas::detail::tests::dump_sample`.

Usage: python tools/fig_detail_rain_edges.py <dump_before> <dump_after> <out.png> [j0 i0]
The region (16 x 24 model cells) is the one with the most edges between cells of light rain
(0 < r < 1 mm/day) and dry cells in the "before" dump, unless j0 i0 are given.
"""
import pathlib
import sys

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm

b, a = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
cell = np.load(b / "cell_rain.npy")
nlat, nlon = cell.shape
sub = np.load(b / "rain.npy").shape[0] // nlat
H, W = 16, 24
if len(sys.argv) > 5:
    j0, i0 = int(sys.argv[4]), int(sys.argv[5])
else:
    light = (cell > 0) & (cell < 1)
    dry = cell <= 0
    edges = np.zeros_like(cell)
    for d in (1, -1):
        edges += light & np.roll(dry, d, 1)
        edges[1:-1] += (light & np.roll(dry, d, 0))[1:-1]
    best, j0, i0 = -1, 0, 0
    for j in range(0, nlat - H):
        for i in range(0, nlon, 4):
            s = np.take(edges[j:j + H], range(i, i + W), axis=1, mode="wrap").sum()
            if s > best:
                best, j0, i0 = s, j, i
    print("region: rows", j0, "cols", i0, "edges", best)
lat = np.degrees(np.arcsin(np.load(b / "fine_mu.npy")))
rows = slice(j0 * sub, (j0 + H) * sub)
cols = np.arange(i0 * sub, (i0 + W) * sub) % (nlon * sub)
fig, ax = plt.subplots(2, 3, figsize=(18, 9), constrained_layout=True)
for k, (name, d) in enumerate((("before (rain factor fix only)", b), ("after (edge rule and rain gate)", a))):
    r = np.load(d / "rain.npy")[rows][:, cols]
    cr = np.repeat(np.repeat(np.load(d / "cell_rain.npy")[j0:j0 + H][:, (cols[::sub] // sub)], sub, 0), sub, 1)
    for m, (title, img, kw) in enumerate((
        ("model cells", cr, dict(vmin=0, vmax=2, cmap="viridis")),
        ("drawn, linear 0-2 mm/day", r, dict(vmin=0, vmax=2, cmap="viridis")),
        ("drawn, log 0.01-30 mm/day", np.maximum(r, 1e-3), dict(norm=LogNorm(0.01, 30), cmap="turbo")),
    )):
        im = ax[k, m].imshow(img, interpolation="nearest", **kw)
        ax[k, m].set_title(f"{name}:\n{title}" + (" (invented detail)" if m else ""))
        for e in range(0, W * sub + 1, sub):
            ax[k, m].axvline(e - 0.5, color="w", lw=0.3, alpha=0.4)
        for e in range(0, H * sub + 1, sub):
            ax[k, m].axhline(e - 0.5, color="w", lw=0.3, alpha=0.4)
        ax[k, m].set_xticks([]); ax[k, m].set_yticks([])
        fig.colorbar(im, ax=ax[k, m], shrink=0.7, label="mm/day")
fig.suptitle(f"Drawn rain near dry cells, T42 sample, rows {j0}-{j0 + H} "
             f"({lat[rows][0]:.0f} to {lat[rows][-1]:.0f} deg), cols {i0}-{i0 + W}; white lines: model cells")
fig.savefig(sys.argv[3], dpi=80)
