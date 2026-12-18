#!/usr/bin/env python3
"""Crust budget of a generated world (P10, design 5.5a): the history's budget as shares of the
starting continental volume, the same in km³/a beside Clift et al. (2009), and the land of the last
moment (continental area, median land height, continent under the sea, pits).

Usage: python tools/p10_crust_budget.py worlds/<name> [worlds/<name> ...]

Reads <world>/plates.json (the saved history: budget [sr, sr·m], time [Myr], settings) and
<world>/moment.csv (the last moment on the icosphere). Pits: continental cells whose six or five
nearest cells (the icosphere's neighbours) are all continental and which lie more than 1.5 km below
the lowest of them.
"""
import csv
import json
import pathlib
import sys

import numpy as np

# Clift, Vannucchi & Morgan (2009), Earth-Sci. Rev. 97, 80-104 [km³/a, sea floor km²/a]: abstract,
# Table 1 (sums over 32 trenches) and Table 8; Bird (2003) for the sea floor made.
CLIFT = {
    "eroded (decay)": "1.8 river export + 1.1 delamination = 2.9",
    "returned to margins": "1.8 − 1.65 = 0.15 (accreted at trenches ≈ 0.3)",
    "held for whole cells (at the end)": "none (a model term: owner's ruling 1 of question 113)",
    "arcs": "3.78 gross, 2.45 net of 1.33 forearc erosion (Table 1)",
    "arc magma made (also on ocean)": "3.78 (Table 1)",
    "sea floor turned continental": "none (oceanic plateaus accreted ≤ 1.1)",
    "arc magma accreted from sunk sea floor": "88 % of arc crust in the Taiwan collision (Fig. 6)",
    "arc magma sunk": "the other 12 %",
    "hotspot crust made": "1.1 oceanic plateaus + 0.12 continental flood basalts (§7.1–7.2)",
    "hotspot crust on continents (plume)": "0.12 flood basalts, and what plateaus are accreted (unknown)",
    "hotspot crust capped at h_max": "none",
    "plateau crust sunk": "unknown share; seamounts mostly subducted (§7.1)",
    "sea floor made [km²/a]": "Bird 2003 Table 3: 3.40 all divergent (ridges 3.01)",
    "sea floor subducted [km²/a]": "2.89 (Table 1); Bird: subduction zones 2.73 + oceanic convergence 0.23",
    "continental area made by stretching [km²/a]": "Bird: continental rifts 0.36",
    "continental area turned from sea floor [km²/a]": "none listed",
    "continental area removed by collisions [km²/a]": "Bird: continental convergence 0.43",
}


def neighbours(lat, lon, n=6):
    la, lo = np.radians(lat), np.radians(lon)
    x = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], axis=1)
    out = np.empty((len(x), n), dtype=int)
    for i in range(0, len(x), 512):
        d = x[i : i + 512] @ x.T
        out[i : i + 512] = np.argsort(-d, axis=1)[:, 1 : n + 1]
    # the 12 cells with five neighbours: drop a sixth that is much farther than the fifth
    return x, out


def world(path):
    p = json.load(open(path / "plates.json"))
    b, t = p["budget"], p["time"]
    r_km = p["settings"].get("radius_km", 6371.0)
    v0 = b["continental_start"]
    rows = list(csv.DictReader(open(path / "moment.csv")))
    lat = np.array([float(r["lat_deg"]) for r in rows])
    lon = np.array([float(r["lon_deg"]) for r in rows])
    cont = np.array([r["continental"] == "1" for r in rows])
    th = np.array([float(r["thickness_m"]) for r in rows])
    z = np.array([float(r["elevation_m"]) for r in rows])
    n = len(rows)
    vol = (th * cont).sum() * 4 * np.pi / n  # near-equal cells
    x, nb = neighbours(lat, lon)
    d6 = np.arccos(np.clip(np.einsum("ij,ij->i", x, x[nb[:, 5]]), -1, 1))
    d5 = np.arccos(np.clip(np.einsum("ij,ij->i", x, x[nb[:, 4]]), -1, 1))
    five = d6 > 1.3 * d5
    pits = 0
    for w in np.nonzero(cont)[0]:
        js = nb[w, :5] if five[w] else nb[w]
        if cont[js].all() and z[w] < z[js].min() - 1500.0:
            pits += 1
    land = np.sort(z[z > 0])
    km3 = r_km**2 * 1e-3  # sr·m -> km³
    # crust held until it makes whole cells (ruling 1 of question 113); part of `returned`, `arc`
    held = sum(e["volume"] for e in b.get("pending", []))
    per_a = 1.0 / (t * 1e6)
    print(f"== {path.name}: {t:.0f} Myr")
    print(
        f"shares of the start: volume {(vol + held) / v0:.3f} (moment and held) / "
        f"{(v0 + b['arc'] + b['turned'] - b['eroded'] + b.get('resampled', 0)) / v0:.3f} (budget); "
        f"decay removed {(b['eroded'] + b.get('returned', 0)) / v0:.3f}, lost {b['eroded'] / v0:.3f}, "
        f"returned {b.get('returned', 0) / v0:.3f} (laid down or held), held at the end {held / v0:.3f}; arcs {b['arc'] / v0:.3f} (magma made "
        f"{b.get('arc_made', 0) / v0:.3f}); turned {b['turned'] / v0:.3f} (by collisions, margins, arcs: "
        + ", ".join(f"{x / v0:.3f}" for x in b.get("turned_by", [0, 0, 0]))
        + ")"
    )
    print(
        f"land: continental area {cont.mean():.3f}, median land height {np.median(land):.0f} m, "
        f"continent under the sea {(cont & (z <= 0)).mean():.3f}, sea floor above it "
        f"{(~cont & (z > 0)).mean():.3f}, pits {pits} of {cont.sum()}"
    )
    model = {
        "eroded (decay)": (b["eroded"] + b.get("returned", 0)) * km3 * per_a,
        "returned to margins": b.get("returned", 0) * km3 * per_a,
        "held for whole cells (at the end)": held * km3 * per_a,
        "arcs": b["arc"] * km3 * per_a,
        "arc magma made (also on ocean)": b.get("arc_made", 0) * km3 * per_a,
        "sea floor turned continental": b["turned"] * km3 * per_a,
        "arc magma accreted from sunk sea floor": b.get("arc_accreted", 0) * km3 * per_a,
        "arc magma sunk": b.get("arc_sunk", 0) * km3 * per_a,
        "hotspot crust made": b.get("plume_made", 0) * km3 * per_a,
        "hotspot crust on continents (plume)": b.get("plume", 0) * km3 * per_a,
        "hotspot crust capped at h_max": b.get("plume_capped", 0) * km3 * per_a,
        "plateau crust sunk": b.get("plume_sunk", 0) * km3 * per_a,
        "sea floor made [km²/a]": b["new_ocean_area"] * r_km**2 * per_a,
        "sea floor subducted [km²/a]": b["subducted_ocean_area"] * r_km**2 * per_a,
        "continental area made by stretching [km²/a]": b.get("stretched_area", 0) * r_km**2 * per_a,
        "continental area turned from sea floor [km²/a]": b.get("turned_area", 0) * r_km**2 * per_a,
    }
    a0 = b.get("continental_area_start", 0.0)
    if a0 > 0:
        removed = a0 + b.get("turned_area", 0) + b.get("stretched_area", 0) - cont.mean() * 4 * np.pi
        model["continental area removed by collisions [km²/a]"] = removed * r_km**2 * per_a
    print("| term | model [km³/a or km²/a] | Clift et al. 2009, Bird 2003 |\n|---|---|---|")
    for k, v in model.items():
        print(f"| {k} | {v:.2f} | {CLIFT[k]} |")
    print(
        f"(start continental volume {v0 * km3:.3g} km³; Earth's 7.2e9 km³, Stern & Scholl 2010; "
        f"arc-fed share of the subducted area {b.get('arc_area', 0) / max(b['subducted_ocean_area'], 1e-30):.2f})"
    )


if __name__ == "__main__":
    for a in sys.argv[1:]:
        world(pathlib.Path(a))
