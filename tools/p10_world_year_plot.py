#!/usr/bin/env python3
"""Figure of a generated world's T21 year (P10): days 90-365 mean of the 15-day outputs,
zonal-mean 2 m temperature, maps of 2 m temperature and precipitation with the coast.

Usage: python tools/p10_world_year_plot.py out/<run> figure.png [title]
"""
import json
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

FIRST_DAY = 90.0


def main():
    run = pathlib.Path(sys.argv[1])
    out = sys.argv[2]
    title = sys.argv[3] if len(sys.argv) > 3 else run.name
    meta = json.load(open(run / "meta.json"))
    lat = np.asarray(meta["grid"]["lat"], dtype=float)
    if np.abs(lat).max() < 2.0:
        lat = np.degrees(lat)
    dt_days = meta["config"]["dt"] / 86400.0
    files = sorted((run / "fields").glob("tas_*.npy"))
    keep = [f for f in files if int(f.stem.split("_")[1]) * dt_days >= FIRST_DAY]
    tas = np.mean([np.load(f) for f in keep], axis=0) - 273.15
    pr = np.mean([np.load(f.with_name(f.name.replace("tas_", "precip_"))) for f in keep], axis=0)
    pr = pr * 86400.0
    land = np.load(keep[-1].with_name(keep[-1].name.replace("tas_", "land_")))
    lon = np.arange(tas.shape[1]) * 360.0 / tas.shape[1]

    fig, ax = plt.subplots(1, 3, figsize=(17, 4.4), gridspec_kw={"width_ratios": [1, 1.6, 1.6]})
    ax[0].plot(tas.mean(axis=1), lat)
    ax[0].set_xlabel("2 m temperature, zonal mean [°C]")
    ax[0].set_ylabel("latitude [°]")
    ax[0].grid(alpha=0.3)
    panels = [
        (ax[1], tas, "2 m temperature [°C]", "RdBu_r", None),
        (ax[2], pr, "precipitation [mm/day]", "Blues", 15.0),
    ]
    for a, field, name, cmap, top in panels:
        im = a.pcolormesh(lon, lat, field, cmap=cmap, vmax=top, shading="nearest")
        a.contour(lon, lat, land, [0.5], colors="k", linewidths=0.7)
        a.set_title(f"{title}, days 90–365 mean of the 15-day outputs: {name}", fontsize=9)
        a.set_xlabel("longitude [°]")
        fig.colorbar(im, ax=a)
    fig.tight_layout()
    fig.savefig(out, dpi=110)

    i, j = np.unravel_index(pr.argmax(), pr.shape)
    print(
        f"outputs {len(keep)} of {len(files)}; 2 m temperature |lat| < 10: "
        f"{tas[np.abs(lat) < 10].mean():.1f} °C, lat > 70: {tas[lat > 70].mean():.1f}, "
        f"lat < -70: {tas[lat < -70].mean():.1f}; "
        f"precipitation max {pr.max():.1f} mm/day at {lat[i]:.1f}° {lon[j]:.1f}°"
    )


if __name__ == "__main__":
    main()
