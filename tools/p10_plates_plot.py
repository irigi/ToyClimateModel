#!/usr/bin/env python3
"""Maps of plate-history moments (P10 G1). Each input is a CSV of world cells written by the
`plates` record tests or by `toyclim world generate` (columns: lat_deg, lon_deg, piece, plate,
continental, thickness_m, elevation_m, age_myr, belt_myr). Every cell is drawn on an equirectangular
raster by nearest cell centre (no smoothing).

    p10_plates_plot.py OUT.png "title A" a.csv "title B" b.csv ... [--field elevation|thickness]

Rows: one per moment; columns: elevation (or continental thickness) and the plates.
"""
import argparse
import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402


def read(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    col = lambda k, t=float: np.array([t(r[k]) for r in rows])  # noqa: E731
    return {
        "lat": col("lat_deg"),
        "lon": col("lon_deg"),
        "plate": col("plate", int),
        "continental": col("continental", int).astype(bool),
        "thickness": col("thickness_m") / 1000.0,
        "elevation": col("elevation_m") / 1000.0,
    }


def raster(d, nlat=360, nlon=720):
    lat, lon = np.radians(d["lat"]), np.radians(d["lon"])
    xyz = np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]
    glat = np.radians(90.0 - (np.arange(nlat) + 0.5) * 180.0 / nlat)
    glon = np.radians(-180.0 + (np.arange(nlon) + 0.5) * 360.0 / nlon)
    LO, LA = np.meshgrid(glon, glat)
    q = np.c_[(np.cos(LA) * np.cos(LO)).ravel(), (np.cos(LA) * np.sin(LO)).ravel(), np.sin(LA).ravel()]
    _, idx = cKDTree(xyz).query(q)
    return idx.reshape(nlat, nlon)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("pairs", nargs="+", help="title csv title csv ...")
    ap.add_argument("--field", default="elevation", choices=["elevation", "thickness"])
    a = ap.parse_args()
    pairs = list(zip(a.pairs[0::2], a.pairs[1::2]))
    fig, axes = plt.subplots(len(pairs), 2, figsize=(13, 3.4 * len(pairs)), squeeze=False)
    ext = [-180, 180, -90, 90]
    for row, (title, path) in zip(axes, pairs):
        d = read(path)
        idx = raster(d)
        if a.field == "elevation":
            f = d["elevation"][idx]
            im = row[0].imshow(f, extent=ext, cmap="terrain", vmin=-7, vmax=7, origin="upper")
            label = "elevation above sea level [km]"
        else:
            f = np.where(d["continental"], d["thickness"], np.nan)[idx]
            im = row[0].imshow(f, extent=ext, cmap="magma_r", vmin=20, vmax=75, origin="upper")
            row[0].set_facecolor("#9cc3e0")
            label = "continental crust thickness [km] (ocean blue)"
        plt.colorbar(im, ax=row[0], shrink=0.85, label=label)
        coast = d["continental"][idx]
        row[0].contour(np.linspace(-180, 180, idx.shape[1]), np.linspace(90, -90, idx.shape[0]),
                       coast.astype(float), levels=[0.5], colors="k", linewidths=0.5)
        row[0].set_title(f"{title}: {a.field}")
        plates = d["plate"][idx]
        _, inv = np.unique(plates, return_inverse=True)
        row[1].imshow(inv.reshape(plates.shape), extent=ext, cmap="tab20", origin="upper",
                      interpolation="nearest")
        row[1].contour(np.linspace(-180, 180, idx.shape[1]), np.linspace(90, -90, idx.shape[0]),
                       coast.astype(float), levels=[0.5], colors="k", linewidths=0.5)
        row[1].set_title(f"{title}: plates ({len(np.unique(plates))}), coasts in black")
        for ax in row:
            ax.set_xlabel("longitude [°]")
            ax.set_ylabel("latitude [°]")
    fig.tight_layout()
    fig.savefig(a.out, dpi=110)
    print(a.out)


if __name__ == "__main__":
    main()
