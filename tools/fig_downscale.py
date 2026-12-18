#!/usr/bin/env python3
"""Figure for P8 steps 1-2: a region of a downscaled run beside the model's cells.

Usage:
    python tools/fig_downscale.py out/<run> <downscaled dir> -o fig.png [--box lat0 lat1 lon0 lon1] [--month 6]

Four panels over the box: the model's cell values (each cell drawn flat, as the model's own boxes)
and the downscaled field, for the temperature of one month and the annual precipitation. Labelled
as statistical downscaling.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import argparse
import json
import pathlib
import sys
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import koppen  # noqa: E402
from downscale import LABEL  # noqa: E402
from world_data import open_run  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("downscaled")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--box", type=float, nargs=4, default=[40.0, 52.0, 0.0, 20.0])
    ap.add_argument("--month", type=int, default=6, help="0-based month of the temperature panels")
    a = ap.parse_args()
    w = open_run(a.run)
    d = pathlib.Path(a.downscaled)
    info = json.loads((d / "downscaled.json").read_text())
    T = np.load(d / "tas_monthly.npy", mmap_mode="r")
    P = np.load(d / "precip_monthly.npy", mmap_mode="r")
    elev = np.load(d / "elev.npy", mmap_mode="r")
    nlat, nlon = elev.shape
    lat0, lat1, lon0, lon1 = a.box
    r0 = int(np.floor((90 - lat1) / 180 * nlat))
    r1 = int(np.ceil((90 - lat0) / 180 * nlat))
    if lon1 <= lon0:
        lon1 += 360.0
    c0 = int(np.floor(lon0 / 360 * nlon))
    c1 = int(np.ceil(lon1 / 360 * nlon))
    cols = np.arange(c0, c1) % nlon  # across 0°E as well
    jrow, kcol = w.cells_of(nlat, nlon)
    J, Kc = jrow[r0:r1][:, None], kcol[cols][None, :]
    tas_m = w.monthly("tas")[a.month] - 273.15
    pr_m = w.monthly("precip").mean(0) * koppen.EARTH_YEAR_S
    model_T = tas_m[J, Kc]
    model_P = pr_m[J, Kc]
    fine_T = np.asarray(T[a.month, r0:r1], float)[:, cols] - 273.15
    fine_P = np.asarray(P[:, r0:r1], float)[:, :, cols].mean(0) * 12.0
    ext = [c0 / nlon * 360, c1 / nlon * 360, 90 - r1 / nlat * 180, 90 - r0 / nlat * 180]
    if ext[0] >= 180:
        ext[0], ext[1] = ext[0] - 360, ext[1] - 360
    fig, axs = plt.subplots(2, 2, figsize=(12, 8.2), constrained_layout=True)
    tl, th = np.percentile(fine_T, [1, 99])
    pl, ph = 0, np.percentile(fine_P, 99)
    mname = w.months[a.month]
    for ax, f, vmin, vmax, cmap, ttl, unit in [
        (axs[0, 0], model_T, tl, th, "RdYlBu_r", f"model cells, tas {mname}", "°C"),
        (axs[0, 1], fine_T, tl, th, "RdYlBu_r", f"downscaled, tas {mname}", "°C"),
        (axs[1, 0], model_P, pl, ph, "YlGnBu", "model cells, precipitation, annual", "mm per 365.25 d"),
        (axs[1, 1], fine_P, pl, ph, "YlGnBu", "downscaled, precipitation, annual", "mm per 365.25 d"),
    ]:
        im = ax.imshow(f, extent=ext, vmin=vmin, vmax=vmax, cmap=cmap, interpolation="nearest", aspect="auto")
        ax.contour(np.asarray(elev[r0:r1])[:, cols], levels=[1, 1000, 2000], colors=["k", "0.3", "0.3"],
                   linewidths=[0.8, 0.4, 0.4], extent=ext, origin="upper")
        ax.set_title(ttl, fontsize=10)
        fig.colorbar(im, ax=ax, label=unit, shrink=0.85)
        ax.set_xlabel("longitude [°E]")
        ax.set_ylabel("latitude [°]")
    g = info["grid"]
    head = f"{w.run.name}: downscaled to {g['nlat']}x{g['nlon']}; temperature: {info['method']['tas']}"
    fig.suptitle("\n".join(textwrap.wrap(head, 150)) + f"\n{LABEL}\ncontours: coast, 1000 m, 2000 m", fontsize=9)
    fig.savefig(a.output, dpi=100)
    print(a.output)


if __name__ == "__main__":
    main()
