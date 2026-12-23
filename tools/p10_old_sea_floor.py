#!/usr/bin/env python3
"""Where is the old sea floor? (P10, owner's order of 2026-12-18, step 2: diagnosis, no change.)

For each moment CSV of a generated world (`toyclim world generate --snapshots`): sea floor older
than OLD Myr (200; Earth's oldest in-place sea floor is about 180-200 Myr, Müller et al. 2008,
doi:10.1029/2007GC001743), as a share of the ocean; by plate (its share of that plate's sea floor,
the plate's area, its continental share); the nearest coast of each old cell: on the same plate (a
passive margin) or on another; its distance to the nearest plate boundary and to that coast. One
map per moment: sea-floor age, the old sea floor outlined in red, coasts black, plate boundaries
grey.

Usage: OMP_NUM_THREADS=1 python3 tools/p10_old_sea_floor.py OUT.png "title" moment.csv [...]
"""
import argparse
import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

OLD = 200.0
R_KM = 6371.0


def read(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    col = lambda k, t=float: np.array([t(r[k]) for r in rows])  # noqa: E731
    lat, lon = np.radians(col("lat_deg")), np.radians(col("lon_deg"))
    xyz = np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]
    return {
        "xyz": xyz,
        "lat": np.degrees(lat),
        "lon": np.degrees(lon),
        "plate": col("plate", int),
        "cont": col("continental", int).astype(bool),
        "age": col("age_myr"),
    }


def stats(d, title):
    xyz, plate, cont, age = d["xyz"], d["plate"], d["cont"], d["age"]
    n = len(age)
    sea = ~cont
    old = sea & (age > OLD)
    tree = cKDTree(xyz)
    _, nb = tree.query(xyz, 7)
    nb = nb[:, 1:]
    boundary = (plate[nb] != plate[:, None]).any(1)
    km = lambda chord: 2.0 * R_KM * np.arcsin(np.clip(chord / 2.0, 0.0, 1.0))  # noqa: E731
    d_bound = km(cKDTree(xyz[boundary]).query(xyz[old])[0]) if old.any() else np.array([])
    out = [
        f"{title}: sea floor {sea.mean():.3f} of the sphere, mean age {age[sea].mean():.0f} Myr; "
        f"older than {OLD:.0f} Myr {old.sum() / sea.sum():.3f} of it, oldest {age[sea].max():.0f} Myr"
    ]
    if not old.any():
        return "\n".join(out)
    # nearest coast (continental cell) of each old cell, and whether it is on the same plate
    ci = np.where(cont)[0]
    dc, j = cKDTree(xyz[ci]).query(xyz[old])
    same = plate[ci[j]] == plate[old]
    out.append(
        f"  nearest coast on the same plate (passive margin) for {same.mean():.2f} of it; distance to "
        f"that coast median {np.median(km(dc)):.0f} km; to a plate boundary median "
        f"{np.median(d_bound):.0f} km, {np.mean(d_bound > 1000):.2f} farther than 1000 km"
    )
    for p in sorted(set(plate[old]), key=lambda p: -np.sum(old & (plate == p))):
        on = plate == p
        out.append(
            f"  plate {p}: {np.sum(old & on) / old.sum():.2f} of the old sea floor; plate {on.mean():.3f} "
            f"of the sphere, continental {np.sum(on & cont) / on.sum():.2f}; its sea floor older than "
            f"{OLD:.0f} Myr {np.sum(old & on) / max(np.sum(sea & on), 1):.2f}, mean age "
            f"{age[sea & on].mean():.0f} Myr"
        )
    return "\n".join(out)


def raster(d, field, nlat=180, nlon=360):
    glat = np.radians(90.0 - (np.arange(nlat) + 0.5) * 180.0 / nlat)
    glon = np.radians(-180.0 + (np.arange(nlon) + 0.5) * 360.0 / nlon)
    la, lo = np.meshgrid(glat, glon, indexing="ij")
    q = np.c_[(np.cos(la) * np.cos(lo)).ravel(), (np.cos(la) * np.sin(lo)).ravel(), np.sin(la).ravel()]
    _, i = cKDTree(d["xyz"]).query(q)
    return field[i].reshape(nlat, nlon)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("pairs", nargs="+")
    a = ap.parse_args()
    pairs = list(zip(a.pairs[::2], a.pairs[1::2]))
    fig, axes = plt.subplots(len(pairs), 1, figsize=(9, 4.2 * len(pairs)), squeeze=False)
    ext = [-180, 180, -90, 90]
    for ax, (title, path) in zip(axes[:, 0], pairs):
        d = read(path)
        print(stats(d, title))
        age = np.where(d["cont"], np.nan, d["age"])
        im = ax.imshow(raster(d, age), extent=ext, cmap="viridis_r", vmin=0, vmax=300)
        cont = raster(d, d["cont"].astype(float))
        # outlined only against younger sea floor (continents masked)
        old = raster(d, np.where(d["cont"], np.nan, (d["age"] > OLD).astype(float)))
        plate = raster(d, d["plate"].astype(float))
        # plate edges, wrapping in longitude (the dateline column compared with the first)
        edge = (plate != np.roll(plate, 1, axis=1)) | (
            np.diff(plate, axis=0, prepend=plate[:1, :]) != 0
        )
        ax.imshow(np.where(edge, 1.0, np.nan), extent=ext, cmap="Greys", vmin=0, vmax=1.5)
        # the raster's cell centres, as sampled in `raster`
        nlat, nlon = cont.shape
        g = 90.0 - (np.arange(nlat) + 0.5) * 180.0 / nlat
        x = -180.0 + (np.arange(nlon) + 0.5) * 360.0 / nlon
        ax.contour(x, g, cont, levels=[0.5], colors="k", linewidths=0.7)
        ax.contour(x, g, old, levels=[0.5], colors="r", linewidths=1.2)
        ax.set_title(f"{title}: sea-floor age (continents white), older than {OLD:.0f} Myr in red, plate edges grey")
        ax.set_xlabel("longitude [°]")
        ax.set_ylabel("latitude [°]")
        fig.colorbar(im, ax=ax, label="sea-floor age [Myr]", shrink=0.8)
    fig.tight_layout()
    fig.savefig(a.out, dpi=110)
    print(a.out)


if __name__ == "__main__":
    main()
