#!/usr/bin/env python3
"""Maps of the tuning's start state (docs/plans/earth-tuning-start-reading.md). Pictures only; no number here decides anything.

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/tuning_start_maps.py START_DIR RUN_3A OUT_DIR [JOINED WORDS TAG [OTHER]]     # START_DIR holds t42_12h/, t21_12h/, t21_2p4h/ and joined/
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import water_budget as wb  # noqa: E402  first: it limits the threads
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import earth_smoothing_t21 as e2  # noqa: E402
import energy_diag as ed  # noqa: E402

DIFF = plt.get_cmap("RdBu_r")
RAIN = plt.get_cmap("YlGnBu")


def panel(ax, x, lat, lon, land, title, cmap, lo, hi, mark=None):
    g = np.append(lon, 360.0)
    im = ax.pcolormesh(g, lat, np.c_[x, x[:, :1]], cmap=cmap, vmin=lo, vmax=hi, shading="nearest", rasterized=True)
    ax.contour(lon, lat, land, [0.5], colors="k", linewidths=0.6)
    if mark is not None:
        ax.contour(lon, lat, mark.astype(float), [0.5], colors="magenta", linewidths=1.0)
    ax.set_title(title, fontsize=9, loc="left")
    ax.set(xticks=range(0, 361, 60), yticks=range(-60, 61, 30), xlim=(0, 360), ylim=(-88, 88))
    ax.tick_params(labelsize=7)
    plt.colorbar(im, ax=ax, shrink=0.8, pad=0.02, extend="both" if lo < 0 else "max").ax.tick_params(labelsize=7)


def main(start, old, out, joined="joined", what="12 h, years 15 and 16", tag="", other="the older 3a run (2.4 h, 15 min, no energy repair)"):
    start, old, out = map(pathlib.Path, (start, old, out))
    lat, lon, w, obs, land, reg = wb.observed()
    dry, gpcp = reg["driest <60°"], obs.sum(0) / 365.25
    rain = lambda c: np.load(c / "climatology/mean_precip.npy").astype(float) * 86400  # noqa: E731
    a, b = rain(start / joined), rain(old)
    fig, ax = plt.subplots(2, 2, figsize=(13, 6.6), layout="constrained")
    panel(ax[0, 0], a, lat, lon, land, f"Rain, T42, {what} [mm/day]", RAIN, 0, 12)
    panel(ax[0, 1], a - gpcp, lat, lon, land, "less GPCP; pink: the driest land", DIFF.reversed(), -6, 6, dry)
    panel(ax[1, 0], a - b, lat, lon, land, f"less {other}", DIFF.reversed(), -3, 3, dry)
    panel(ax[1, 1], np.where(land > 0.5, (a - b) * 365.25, np.nan), lat, lon, land, "the same on land [mm/year], fine scale", DIFF.reversed(), -200, 200, dry)
    fig.savefig(out / f"start_rain_t42{tag}.png", dpi=110)
    m, o = ed.fields_model(start / joined / "climatology"), ed.fields_ceres(42)
    p = ed.parts(m, o)
    cov = np.load(start / joined / "climatology/mean_clt.npy").astype(float) - np.load(wb.ROOT / "reference/derived/t42/clt_ceres.npy").mean(0)
    t = np.load(start / joined / "climatology/mean_tas.npy").astype(float) - np.load(wb.ROOT / "reference/derived/t42/tas.npy").mean(0)
    fig, ax = plt.subplots(3, 2, figsize=(13, 9.8), layout="constrained")
    for q, x, n, k in ((ax[0, 0], p["cre_sw"], "Clouds' effect on sunlight less CERES; blue: clouds too bright [W/m²]", 50), (ax[0, 1], p["cre_lw"], "Clouds' effect on heat less CERES [W/m²]", 30),
                       (ax[1, 0], cov, "Cloud cover less CERES", 0.4), (ax[1, 1], p["clear_olr"], "Clear-sky heat: red: too little let out [W/m²]", 20),
                       (ax[2, 0], p["dN"] - p["insolation"], "Net at the top less CERES, without the difference in incoming sunlight [W/m²]", 50), (ax[2, 1], t, "Air at 2 m less observed [K] (no height correction)", 8)):
        panel(q, x, lat, lon, land, n, DIFF, -k, k)
    fig.savefig(out / f"start_clouds_t42{tag}.png", dpi=110)
    if tag:  # another run than the first start run: the T21 pair is the same
        return
    lat, lon, land, o = e2.LAT, e2.LON, e2.LAND, e2.REF["pr"].mean(0) * 86400 / e2.LV
    x, y = (np.mean([rain(start / f"t21_{n}/y{k}") for k in range(14, 19)], 0) for n in ("2p4h", "12h"))
    fig, ax = plt.subplots(2, 2, figsize=(13, 6.6), layout="constrained")
    panel(ax[0, 0], o, lat, lon, land, "Rain at T21: GPCP [mm/day]", RAIN, 0, 12)
    panel(ax[0, 1], y, lat, lon, land, "start state, 12 h, years 14 to 18", RAIN, 0, 12)
    panel(ax[1, 0], x - o, lat, lon, land, "2.4 h less GPCP", DIFF.reversed(), -6, 6)
    panel(ax[1, 1], y - x, lat, lon, land, "12 h less 2.4 h", DIFF.reversed(), -4, 4)
    fig.savefig(out / "start_rain_t21.png", dpi=110)


if __name__ == "__main__":
    main(*sys.argv[1:])
