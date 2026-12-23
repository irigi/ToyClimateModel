#!/usr/bin/env python3
"""Where does the old sea floor lie: against a continent, at a trench, or in mid-ocean?
(P10, question 170, owner's ruling of 2026-12-19: judge candidate rules (c) and (e) from the
saved 500 Myr moments, without building them.)

Usage: tools/p10_old_floor_where.py out/p10start/plates_s1 [more world dirs]
Each dir holds moment.csv and plates.json of one world (`toyclim world generate`).

Old sea floor: oceanic cells older than 200 Myr (the owner's measure, question 115).
Measured, per world (shares of the old floor unless said otherwise):
- against: within 300 km of continental crust on its own plate;
- near: within 1000 km of it;
- mid: more than 1000 km from any continent and from any converging boundary;
- e_basins: in old basins (connected old cells of one plate) that touch their own plate's continent;
- c_basins: in old basins that touch a converging boundary lying within 300 km of a continent;
- at_trench: within 300 km of a converging boundary;
- margin_old: share of the margin (ocean cells beside their own plate's continent) that is old;
- margin_trench: share of that old margin within 300 km of a converging boundary;
- margin_age: mean age of the margin [Myr];
- on_largest: share of the old floor on the largest plate.
A converging boundary cell has a neighbour on another plate that closes on it (relative velocity
from the pieces' rotations, any closing rate > 0). 300 km and 1000 km are bins of this measure,
not settings of the model. Distances are great-circle km on R = 6371 km.
"""
import csv
import json
import math
import sys

import numpy as np
from scipy.spatial import cKDTree

R = 6371.0
OLD = 200.0


def arc_km(chord):
    return 2 * np.arcsin(np.clip(chord / 2, 0, 1)) * R


def measure(d):
    rows = list(csv.DictReader(open(f"{d}/moment.csv")))
    lat = np.radians([float(r["lat_deg"]) for r in rows])
    lon = np.radians([float(r["lon_deg"]) for r in rows])
    x = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], 1)
    plate = np.array([int(r["plate"]) for r in rows])
    piece = np.array([int(r["piece"]) for r in rows])
    cont = np.array([r["continental"] == "1" for r in rows])
    age = np.array([float(r["age_myr"] or 0) for r in rows])
    spin = {p["id"]: np.array(p["pole"]) * p["omega"] for p in json.load(open(f"{d}/plates.json"))["plates"]}
    n = len(x)
    ocean = ~cont
    old = ocean & (age > OLD)
    nb = cKDTree(x).query_ball_point(x, 1.6 * math.sqrt(4 * math.pi / n))
    v = np.array([np.cross(spin[piece[i]], x[i]) for i in range(n)]) * R  # mm/yr
    trench = np.zeros(n, bool)
    for i in range(n):
        for j in nb[i]:
            if plate[j] != plate[i]:
                t = x[j] - x[i]
                t -= x[i] * np.dot(t, x[i])
                if -np.dot(v[j] - v[i], t / np.linalg.norm(t)) > 0:
                    trench[i] = True

    def nearest(src, dst):
        out = np.full(n, np.inf)
        if src.any() and dst.any():
            out[dst] = arc_km(cKDTree(x[src]).query(x[dst])[0])
        return out

    own = np.full(n, np.inf)
    for p in np.unique(plate):
        sel = plate == p
        d_p = nearest(cont & sel, old & sel)
        own[sel] = d_p[sel]
    d_cont = nearest(cont, old)
    d_tr = nearest(trench, old)
    tr_at_cont = trench & (nearest(cont, trench) <= 300)
    comp = -np.ones(n, int)
    basins = []
    for s in np.where(old)[0]:
        if comp[s] >= 0:
            continue
        comp[s] = len(basins)
        stack, cells = [s], []
        while stack:
            i = stack.pop()
            cells.append(i)
            for j in nb[i]:
                if old[j] and comp[j] < 0 and plate[j] == plate[i]:
                    comp[j] = comp[s]
                    stack.append(j)
        ring = {j for i in cells for j in nb[i]} | set(cells)
        basins.append((len(cells), any(cont[j] and plate[j] == plate[cells[0]] for j in ring),
                       any(tr_at_cont[j] for j in ring)))
    tot = old.sum()
    margin = np.array([ocean[i] and any(cont[j] and plate[j] == plate[i] for j in nb[i]) for i in range(n)])
    big = np.bincount(plate).argmax()
    return dict(
        old=tot / ocean.sum(),
        largest=(plate == big).sum() / n,
        against=((own <= 300) & old).sum() / tot,
        near=((own <= 1000) & old).sum() / tot,
        mid=((d_cont > 1000) & (d_tr > 1000) & old).sum() / tot,
        e_basins=sum(b[0] for b in basins if b[1]) / tot,
        c_basins=sum(b[0] for b in basins if b[2]) / tot,
        at_trench=((d_tr <= 300) & old).sum() / tot,
        margin_old=(margin & old).sum() / margin.sum(),
        margin_trench=(margin & old & (d_tr <= 300)).sum() / max((margin & old).sum(), 1),
        margin_age=age[margin].mean(),
        on_largest=(old & (plate == big)).sum() / tot,
    )


keys = ["old", "largest", "against", "near", "mid", "e_basins", "c_basins", "at_trench",
        "margin_old", "margin_trench", "margin_age", "on_largest"]
print("| world | " + " | ".join(keys) + " |")
print("|" + "---|" * (len(keys) + 1))
for d in sys.argv[1:]:
    m = measure(d)
    print(f"| {d.rstrip('/').split('/')[-1]} | " + " | ".join(
        f"{m[k]:.0f}" if k == "margin_age" else f"{m[k]:.2f}" for k in keys) + " |", flush=True)
