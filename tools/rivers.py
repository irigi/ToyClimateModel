#!/usr/bin/env python3
"""Rivers and lakes from a run's runoff climatology on the world's relief (SPEC.md 9.4.9: "route
the runoff climatology downhill on the fine heightmap (D8 flow directions, depression filling),
giving discharge maps and lakes in closed basins"; P8 guide step 5). Statistical post-processing,
not model output: every product says so.

Usage:
    python tools/rivers.py out/<run> [--out DIR] [--res 0.25] [--data-root DIR] [--reference tools/rivers_reference_dai2002.json]

Reference lists: `rivers_reference_dai2002.json` is the owner's (ruling 4, question 121): Dai & Trenberth (2002) Table 2,
the ten largest by river-mouth volume, each found by the table's station. `rivers_reference.json` is the earlier
secondary list (Wikipedia), kept for the record of the earlier scorings.

With --reference (Earth): each listed river is found as the model basin containing its point, and
its rank among the model's basins by discharge at the mouth is reported (SPEC.md P8 row: at least
7 of the 10 largest among the model's 20 largest; a record unless the run is the accepted Earth run
and the runoff is the model's `mrro`).

Method (choices stated):
- **Grid.** The heightmap box-averaged onto an equirectangular grid of --res degrees (default
  0.25°): elevation the mean of max(h, 0), land where at least half the pixels are above 0 m, as
  in `tools/downscale.py`. **Sea:** a cell with less than half land that is connected (8-way)
  to a cell the model itself treats as ocean (model land fraction < 0.5). So the Caspian, ocean
  in the model, is a sea that the Volga ends in, as on Earth; a dry pit below sea level that
  the model counts as land (Qattara, Dead Sea, Tonle Sap at T42) is land: a depression that is
  filled and drains. (The first version took every cell below sea level as sea: the Qattara
  Depression then swallowed the Nile.) 8-connected, periodic in longitude, no step over a pole.
- **Runoff.** The model's monthly `mrro` (runoff, kg m⁻² s⁻¹, a cell mean), annual mean: each
  model cell's runoff × area goes onto its fine land cells (bilinear shape, negatives clipped, a
  factor per cell). Runoff of a model cell without fine land is not routed; its share is reported.
  Without `mrro`: the cell's P − E (negatives set to 0) × its land fraction, labelled as a stand-in
  (not an acceptance value; P8 guide step 5).
- **Depression filling:** Priority-Flood, Barnes, Lehman & Mulla (2014, Computers & Geosciences 62,
  117–127, Algorithm 1; arXiv:1511.04463, read 2026-12-18): the ocean cells next to land are the
  "edge" cells pushed first; the lowest open cell is popped; each unvisited neighbour n is raised
  to max(z(n), z(c)) and pushed. The result W is the lowest surface ≥ z with a non-ascending path
  from every cell to the sea (their criteria from Planchon & Darboux 2002, with ε = 0).
- **Flow direction (D8):** to the steepest-descent neighbour on W (drop over distance on the
  sphere) where one is strictly lower; on flats (lakes, filled depressions) to the neighbour from
  which the flood reached the cell. Both steps go to a cell popped earlier, so every path ends at
  the sea without cycles.
- **Filled depressions and the lake balance (owner ruling 7):** cells with W > z, depth W − z; each connected
  filled region is a lake that leaves at its spill cell. Each lake can evaporate up to its area times the
  open-water potential evaporation (Priestley & Taylor 1972, `tools/pet.py`, from the model cells' shf + lhf,
  ts, ps). A lake whose inflow is smaller is terminal (endorheic): no outflow, wet area = inflow / PE, the
  level lowered to it. `--lake-mode closed` (default): only terminal lakes evaporate; a depression that a
  river crosses passes everything on, since on an averaged relief most of them are flats, not lakes
  (P8 entry 2026-12-18 (7): 17 million km² filled on Earth at 0.25°). `--lake-mode all`: every lake
  evaporates. Without shf, lhf, ts, ps every depression is open (no balance), and rivers.json says why.
- **Discharge:** accumulated runoff × area [m³/s] in reverse flood order; basins are labelled by
  the coastal cell they reach.

Writes to --out: `discharge.npy` (m³/s, float32), `lake_depth.npy` (m), `water_class.npy` (uint8,
`WATER_CLASSES`: 1 lake = the wet cells of terminal lakes; 2 filled depression (floodplain or wetland, not lakes) =
spilling depressions deeper than 1 m; 0 neither; owner rulings on question 128), `basin.npy` (int32, −1
sea), `receiver.npy` (int64 flat index, −1 sea), `rivers.json` (method, label, largest basins,
budget) and `rivers.png`.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import argparse
import heapq
import json
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import downscale as ds  # noqa: E402
import pet  # noqa: E402
from world_data import MissingField, open_run  # noqa: E402

LABEL = ("Rivers and lakes routed from the model's runoff climatology on the relief (statistical post-processing, "
         "not model output).")


def neighbours(nlat, nlon):
    """(dj, di) offsets of the 8 neighbours."""
    return [(dj, di) for dj in (-1, 0, 1) for di in (-1, 0, 1) if dj or di]


def priority_flood(z, sea):
    """Barnes et al. (2014) Algorithm 1 with the sea as the edge. Returns W (filled), the pop order
    (flat indices of land cells, in the order popped) and the parent (flat index of the cell that
    flooded each land cell; -1 for the sea)."""
    nlat, nlon = z.shape
    W = z.astype(float).copy()
    closed = sea.copy()
    parent = np.full(nlat * nlon, -1, np.int64)
    zf = W.ravel()
    cf = closed.ravel()
    offs = neighbours(nlat, nlon)
    heap = []
    # edge: sea cells next to land, at their own height (≤ 0); a world without sea starts at its lowest cell
    land = ~sea
    edge = np.zeros_like(sea)
    for dj, di in offs:
        sh = np.roll(land, di, axis=1)
        if dj:
            sh = np.roll(sh, dj, axis=0)
            sh[0 if dj == 1 else -1] = False
        edge |= sea & sh
    seeds = np.flatnonzero(edge)
    if seeds.size == 0:
        seeds = np.array([int(np.argmin(zf))])
        cf[seeds[0]] = True
    counter = 0
    for s in seeds:
        heap.append((zf[s], counter, int(s)))
        counter += 1
    heapq.heapify(heap)
    order = []
    while heap:
        h, _, c = heapq.heappop(heap)
        j, i = divmod(c, nlon)
        if not sea.flat[c]:
            order.append(c)
        for dj, di in offs:
            jj = j + dj
            if jj < 0 or jj >= nlat:
                continue
            n = jj * nlon + (i + di) % nlon
            if cf[n]:
                continue
            cf[n] = True
            if zf[n] < h:
                zf[n] = h
            parent[n] = c
            heapq.heappush(heap, (zf[n], counter, n))
            counter += 1
    return W, np.asarray(order, np.int64), parent


def receivers(W, sea, parent, lat, radius):
    """D8 receiver of every land cell: steepest descent on W where strictly lower, else the parent."""
    nlat, nlon = W.shape
    dy = radius * np.pi / nlat
    dx = radius * np.cos(lat) * 2 * np.pi / nlon  # per row
    best = np.zeros((nlat, nlon))
    rec = parent.reshape(nlat, nlon).copy()
    jj, ii = np.meshgrid(np.arange(nlat), np.arange(nlon), indexing="ij")
    for dj, di in neighbours(nlat, nlon):
        nj = jj + dj
        ok = (nj >= 0) & (nj < nlat)
        njc = np.clip(nj, 0, nlat - 1)
        ni = (ii + di) % nlon
        dist = np.sqrt((dj * dy) ** 2 + (di * dx[jj]) ** 2)
        slope = np.where(ok, (W - W[njc, ni]) / dist, -np.inf)
        better = slope > best
        best = np.where(better, slope, best)
        rec = np.where(better, njc * nlon + ni, rec)
    rec[sea] = -1
    return rec.ravel()


OPEN_WATER_DEPTH = 1.0  # m: a spilling depression deeper than this is drawn (owner, question 128)
# the classes of water_class.npy (owner rulings on question 128): terminal lakes are lakes; a spilling depression is
# drawn, but is not a lake
WATER_CLASSES = {0: "neither", 1: "lake", 2: "filled depression (floodplain or wetland, not lakes)"}


def lakes_of(lake_depth, nlat, nlon, eps=1e-6):
    """Label the lakes: connected regions (8 neighbours, periodic in longitude) of filled depth > eps.
    Returns labels [nlat*nlon] (-1 outside lakes) and the number of lakes."""
    wet = (lake_depth > eps).ravel()
    lab = np.full(nlat * nlon, -1, np.int64)
    offs = neighbours(nlat, nlon)
    n = 0
    for c0 in np.flatnonzero(wet):
        if lab[c0] >= 0:
            continue
        lab[c0] = n
        stack = [int(c0)]
        while stack:
            c = stack.pop()
            j, i = divmod(c, nlon)
            for dj, di in offs:
                jj = j + dj
                if 0 <= jj < nlat:
                    m = jj * nlon + (i + di) % nlon
                    if wet[m] and lab[m] < 0:
                        lab[m] = n
                        stack.append(m)
        n += 1
    return lab, n


def route(z, sea, runoff, lat, radius, evap=None, lake_mode="closed"):
    """Fill, direct and accumulate. runoff [kg m-2 s-1] per cell (land). Returns a dict.

    evap [kg m-2 s-1] per cell (None: no lake balance, every filled depression overflows): the evaporation of an
    open water surface (tools/pet.py, Priestley & Taylor 1972 PE). Lake balance (P8, owner ruling 7): each lake
    (a connected filled region, at its spill level; depressions nested inside it are one lake) evaporates up
    to E·A, E its mean evaporation and A its full area, from the water that reaches its outlet; only the rest
    flows on. A lake whose inflow is below E·A has no outflow (a terminal lake): its wet area is inflow/E,
    filled from its lowest cells up, and its depth is reduced to that level.
    lake_mode "closed" (default): only terminal lakes evaporate ("lakes in closed basins", SPEC.md 9.4.9); a lake
    whose inflow reaches E·A passes all of it on, since on an averaged relief most filled depressions that rivers
    cross are not lakes (P8 entry 2026-12-18 (7)). "all": every lake evaporates up to E·A.
    A lake with several outlets shares its capacity between them in the order they are reached."""
    nlat, nlon = z.shape
    W, order, parent = priority_flood(z, sea)
    rec = receivers(W, sea, parent, lat, radius)
    area = (radius ** 2 * (np.sin(lat + np.pi / (2 * nlat)) - np.sin(lat - np.pi / (2 * nlat)))
            * 2 * np.pi / nlon)[:, None] * np.ones((1, nlon))
    q_local = np.where(sea, 0.0, runoff) * area / 1000.0  # m3/s
    Q = q_local.ravel().copy()
    pop_index = np.full(nlat * nlon, -1, np.int64)
    pop_index[order] = np.arange(order.size)
    land_flat = ~sea.ravel()
    assert np.all(pop_index[land_flat] >= 0), "every land cell is reached by the flood"
    r_land = rec[order]
    assert np.all((r_land < 0) | (~land_flat[np.maximum(r_land, 0)]) | (pop_index[np.maximum(r_land, 0)] < np.arange(order.size))), \
        "every receiver was popped earlier"
    outflow = np.zeros(nlat * nlon)  # into each sea cell; on a land cell: a sink (a world without sea)
    lake = np.where(sea, 0.0, W - z)
    lab, nlakes = lakes_of(lake, nlat, nlon) if evap is not None else (np.full(nlat * nlon, -1, np.int64), 0)
    if nlakes:
        # one outlet per lake: water in a lake leaves at its spill cell, the lake cell popped first (its receiver is
        # its flood parent, outside the lake); every other lake cell that drains out of the lake drains to it
        big = np.iinfo(np.int64).max
        first_pi = np.full(nlakes, big, np.int64)
        inl = np.flatnonzero(lab >= 0)
        np.minimum.at(first_pi, lab[inl], pop_index[inl])
        spill = order[first_pi]
        rec = rec.copy()
        r_in = rec[inl]
        leaves = (r_in < 0) | (lab[np.maximum(r_in, 0)] != lab[inl])
        redirect = inl[leaves & (inl != spill[lab[inl]])]
        rec[redirect] = spill[lab[redirect]]
        af = area.ravel()
        e_cell = np.maximum(np.asarray(evap, float), 0.0).ravel() * af / 1000.0  # m3/s at full area
        cap = np.bincount(lab[lab >= 0], weights=e_cell[lab >= 0], minlength=nlakes)
        lake_area = np.bincount(lab[lab >= 0], weights=af[lab >= 0], minlength=nlakes)
    else:
        cap = lake_area = np.zeros(0)
    left = cap.copy()
    lake_evap = np.zeros(nlakes)
    lake_out = np.zeros(nlakes)
    n_out = np.zeros(nlakes, np.int64)
    for c in order[::-1]:
        r = rec[c]
        L = lab[c]
        if L >= 0 and (r < 0 or lab[r] != L):  # an outlet of lake L: it evaporates first
            n_out[L] += 1
            take = min(Q[c], left[L]) if (lake_mode == "all" or Q[c] <= left[L]) else 0.0
            left[L] -= take
            lake_evap[L] += take
            Q[c] -= take
            lake_out[L] += Q[c]
        if r < 0:
            outflow[c] += Q[c]
        elif land_flat[r]:
            Q[r] += Q[c]
        else:
            outflow[r] += Q[c]
    lakes_info = []
    terminal_label = {}  # lake id -> its lowest cell, for terminal lakes
    for L in range(nlakes):
        cells = np.flatnonzero(lab == L)
        terminal = lake_out[L] == 0.0  # no outflow: all its inflow evaporates (none: a dry depression)
        if terminal:
            wet_area = lake_area[L] * min(lake_evap[L] / cap[L], 1.0) if cap[L] > 0 else 0.0
        else:
            wet_area = lake_area[L]
        lowest = int(cells[np.argmin(z.ravel()[cells])])
        if terminal:  # the lowest cells whose area reaches the evaporating area are wet (the k-th one included)
            terminal_label[L] = lowest
            zc = z.ravel()[cells]
            srt = np.argsort(zc)
            cum = np.cumsum(area.ravel()[cells][srt])
            if wet_area > 0:
                k = min(int(np.searchsorted(cum, wet_area - 1e-9 * lake_area[L])), cells.size - 1)
                above = zc[zc > zc[srt[k]]]  # the level lies halfway to the next higher height (ties share it)
                level = 0.5 * (zc[srt[k]] + above.min()) if above.size else zc[srt[k]] + 1.0
                lake.ravel()[cells] = np.maximum(level - zc, 0.0)
            else:
                lake.ravel()[cells] = 0.0
        jl, il = divmod(lowest, nlon)
        lakes_info.append({"id": L, "cells": int(cells.size), "area_km2": float(lake_area[L] / 1e6),
                           "lat": float(np.degrees(lat[jl])), "lon": float((il + 0.5) * 360.0 / nlon),
                           "inflow_m3s": float(lake_evap[L] + lake_out[L]), "outflow_m3s": float(lake_out[L]),
                           "evaporation_m3s": float(lake_evap[L]), "capacity_m3s": float(cap[L]),
                           "terminal": bool(terminal), "wet_area_km2": float(wet_area / 1e6), "outlets": int(n_out[L])})
    basin = np.full(nlat * nlon, -1, np.int64)
    # receivers first: a cell's basin is its receiver's (or the sea cell it reaches); a terminal lake ends a
    # basin, labelled by its lowest cell (its outflow is 0)
    for c in order:
        r = rec[c]
        Lc = lab[c]
        if Lc >= 0 and terminal_label.get(Lc, -1) >= 0:
            basin[c] = terminal_label[Lc]
        else:
            basin[c] = c if r < 0 else (basin[r] if land_flat[r] else r)
    Q[~land_flat] = 0.0
    # water for drawing (owner rulings on question 128): class 1 lake, the wet cells of terminal lakes; class 2 filled
    # depression (floodplain or wetland, not lakes), deeper than OPEN_WATER_DEPTH and spilling (no evaporation beyond
    # their land's)
    term = np.zeros(nlat * nlon, bool)
    for L in terminal_label:
        term |= lab == L
    lk = lake.ravel()
    water_class = np.where(term & (lk > 0.0) & land_flat, 1, np.where(~term & (lk > OPEN_WATER_DEPTH) & land_flat, 2, 0))
    return {"water_class": water_class.astype(np.uint8).reshape(nlat, nlon), "W": W, "rec": rec, "Q": Q.reshape(nlat, nlon), "outflow": outflow.reshape(nlat, nlon),
            "basin": basin.reshape(nlat, nlon), "lake": lake, "lake_id": lab.reshape(nlat, nlon),
            "lake_evaporation": float(lake_evap.sum()), "lakes": lakes_info,
            "q_local": q_local, "order": order}


def model_ocean_on_grid(world, nlat, nlon):
    """The model's ocean (land fraction < 0.5) on the routing grid, by the model's own cells."""
    jrow, kcol = world.cells_of(nlat, nlon)
    return (world.land_fraction() < 0.5)[jrow][:, kcol]


def connected_sea(wet, seeds):
    """The cells of `wet` connected (8-way, periodic in longitude) to a cell of `wet & seeds`."""
    sea = wet & seeds
    while True:
        grow = sea.copy()
        for dj in (-1, 0, 1):
            sh = sea if dj == 0 else np.roll(sea, dj, axis=0)
            if dj:
                sh = sh.copy()
                sh[0 if dj == 1 else -1] = False
            grow |= sh | np.roll(sh, 1, axis=1) | np.roll(sh, -1, axis=1)
        grow &= wet
        if (grow == sea).all():
            return sea
        sea = grow


def relief_on_grid(world, nlat, nlon, relief):
    """Elevation and land share on the routing grid."""
    elev = np.zeros((nlat, nlon))
    land = np.zeros((nlat, nlon))
    for r0 in range(0, nlat, 64):
        r1 = min(r0 + 64, nlat)
        elev[r0:r1], land[r0:r1] = relief.rows(r0, r1)
    return elev, land


def runoff_on_grid(world, nlat, nlon, sea):
    """Annual-mean runoff [kg m-2 s-1] on the routing grid's land; and its name, and the model's total [m3/s].

    The model's `mrro` is a cell mean (land runoff times the land fraction, `surface/mod.rs`), so each
    model cell's runoff × area is put on the cell's fine *land* cells (bilinear shape, a factor per
    cell; even where the shape is 0). A model cell with runoff but no fine land loses it: reported as
    the share not routed. The P − E stand-in is treated alike (its cell mean includes the ocean part of
    a coastal cell)."""
    try:
        r = world.monthly("mrro").mean(axis=0)
        what = "mrro (the model's runoff)"
    except MissingField:
        # cell-mean P − E (ocean part included) × the land fraction, as mrro is a land runoff × land fraction
        r = np.maximum(world.monthly("precip").mean(axis=0) - world.monthly("evap").mean(axis=0), 0.0) \
            * world.land_fraction()
        what = ("(P - E)+ x land fraction (STAND-IN: the run saved no mrro; not an acceptance value)")
    r = np.maximum(r, 0.0)
    lat = np.pi / 2 - np.pi * (np.arange(nlat) + 0.5) / nlat
    lon = 2 * np.pi * (np.arange(nlon) + 0.5) / nlon
    jrow, kcol = world.cells_of(nlat, nlon)
    # Σ cell mean × area, with the model cells' areas as the routing grid tiles them (as routed below)
    area = (world.radius ** 2 * (np.sin(lat + np.pi / (2 * nlat)) - np.sin(lat - np.pi / (2 * nlat))) * 2 * np.pi / nlon)
    model_total = float((r[jrow][:, kcol] * area[:, None]).sum() / 1000.0)
    r = r[None]
    K = np.zeros((nlon, world.nlon))
    K[np.arange(nlon), kcol] = 1.0
    cw = ds.lon_weights(world.nlon, lon)
    out = np.zeros((nlat, nlon))
    for j in range(world.nlat):
        rows = np.nonzero(jrow == j)[0]
        if rows.size == 0:  # --res coarser than the model rows: this row has no fine row
            continue
        r0, r1 = rows[0], rows[-1] + 1
        F = np.maximum(ds.bilinear(r, ds.lat_weights(world.lat, lat[r0:r1]), cw), 0.0)[0]
        cw_ = np.cos(lat[r0:r1])[:, None]
        m = (~sea[r0:r1]).astype(float)
        want = (cw_ * np.ones_like(F)).sum(0) @ K * r[0, j]  # per model cell: Σ cos × the cell mean
        have = (cw_ * F * m).sum(0) @ K
        lw = (cw_ * m).sum(0) @ K
        fac = np.where(have > 0, want / np.where(have > 0, have, 1.0), 0.0)
        even = np.where((have <= 0) & (lw > 0), want / np.where(lw > 0, lw, 1.0), 0.0)
        out[r0:r1] = m * (F * fac[kcol][None, :] + even[kcol][None, :])
    return out, what, model_total


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--out", default=None, help="output folder (default out/maps/<run name>/rivers)")
    ap.add_argument("--res", type=float, default=0.25)
    ap.add_argument("--data-root", default=None)
    ap.add_argument("--lake-mode", default="closed", choices=["closed", "all"],
                    help="closed: only terminal lakes evaporate (default); all: every filled depression evaporates")
    ap.add_argument("--no-lake-balance", action="store_true", help="every filled depression overflows (the earlier method)")
    ap.add_argument("--reference", default=None, help="JSON list of rivers with a point each (Earth)")
    a = ap.parse_args()
    t0 = time.time()
    w = open_run(a.run, a.data_root)
    out = pathlib.Path(a.out or pathlib.Path("out/maps") / w.run.name / "rivers")
    if w.run.resolve() in out.resolve().parents or out.resolve() == w.run.resolve():
        raise SystemExit("--out inside the run folder: the run is only read")
    out.mkdir(parents=True, exist_ok=True)
    h = w.heightmap()
    if h is None:
        raise SystemExit("layer not available: rivers need a heightmap (the run has none)")
    nlat = int(round(180.0 / a.res))
    nlon = 2 * nlat
    relief = ds.FineRelief(h, nlat, nlon)
    elev, landshare = relief_on_grid(w, nlat, nlon, relief)
    sea = connected_sea(landshare < 0.5, model_ocean_on_grid(w, nlat, nlon))
    runoff, what, model_total = runoff_on_grid(w, nlat, nlon, sea)
    lat = np.pi / 2 - np.pi * (np.arange(nlat) + 0.5) / nlat
    evap, lake_note = lake_evaporation(w, nlat, nlon, a.no_lake_balance)
    res = route(np.where(sea, np.minimum(elev, 0.0), elev), sea, runoff, lat, w.radius, evap, a.lake_mode)
    total_in = float(res["q_local"].sum())
    total_out = float(res["outflow"][sea].sum())
    total_sink = float(res["outflow"][~sea].sum())
    total_lake = res["lake_evaporation"]
    # largest basins by discharge at the mouth
    bas = res["basin"]
    mouth_q = res["outflow"].ravel()
    top = np.argsort(-mouth_q)[:20]
    basins = []
    for m in top:
        cells = bas == m
        jj, ii = divmod(int(m), nlon)
        basins.append({"mouth_lat": float(np.degrees(lat[jj])), "mouth_lon": float((ii + 0.5) * 360 / nlon),
                       "discharge_m3s": float(mouth_q[m]), "cells": int(cells.sum())})
    lake = res["lake"]
    np.save(out / "discharge.npy", res["Q"].astype(np.float32))
    np.save(out / "lake_depth.npy", lake.astype(np.float32))
    np.save(out / "water_class.npy", res["water_class"])
    np.save(out / "basin.npy", bas.astype(np.int32))
    np.save(out / "receiver.npy", res["rec"])
    area = (np.cos(lat)[:, None] * np.ones((1, nlon)))
    info = {"label": LABEL, "run": str(w.run.resolve()), "grid": {"nlat": nlat, "nlon": nlon, "res_deg": a.res},
            "runoff": what,
            "method": "Priority-Flood (Barnes et al. 2014, Alg. 1), D8 steepest descent on the filled surface, "
                      "flood parent on flats; sea = below-sea-level cells connected to the model's ocean; "
                      + lake_note,
            "inland_below_sea_level_cells_made_land": int(((landshare < 0.5) & ~sea).sum()),
            "budget_m3s": {"model_runoff_total": model_total, "runoff_routed": total_in,
                           "share_not_routed": 1.0 - total_in / max(model_total, 1e-300),
                           "outflow_to_sea": total_out, "to_sinks_without_sea": total_sink, "lake_gain": 0.0,
                           "lake_evaporation": total_lake,
                           "relative_error": abs(total_out + total_sink + total_lake - total_in) / max(total_in, 1e-300)},
            "lakes": lake_summary(res["lakes"], a.lake_mode),
            "filled_depression_share_of_land": float((area * (lake > 0.01)).sum() / (area * ~sea).sum()),
            "water_class": {"classes": WATER_CLASSES,
                            "share_of_land": {WATER_CLASSES[c]: float((area * (res["water_class"] == c)).sum() / (area * ~sea).sum())
                                              for c in (1, 2)},
                            "rule": f"lake: the wet cells of terminal lakes; filled depression: spilling, deeper than "
                                    f"{OPEN_WATER_DEPTH:g} m, drawn only (no evaporation beyond its land's)"},
            "largest_basins": basins, "seconds": round(time.time() - t0, 1)}
    if a.reference:
        info["reference"] = compare(json.loads(pathlib.Path(a.reference).read_text()), bas, mouth_q, nlat, nlon)
    (out / "rivers.json").write_text(json.dumps(info, indent=2))
    if a.reference:
        for r in info["reference"]["rivers"]:
            print(f"{r['name']:<20} observed {r['observed_m3s']:7.0f}  model {r['model_m3s']:8.0f} m3/s  rank {r['model_rank']}"
                  f"  basins {r['model_basins']}" + (f"  SHARES with {r['shares_a_basin_with']}" if r["shares_a_basin_with"] else ""))
        print(f"among the model's 20 largest: {info['reference']['in_top20']} of {len(info['reference']['rivers'])}")
    print(f"routed {w.run.name} on {nlat}x{nlon} in {info['seconds']} s; model runoff {model_total:.6g} m3/s, "
          f"routed {total_in:.6g} (not routed {info['budget_m3s']['share_not_routed']:.1e}), to the sea {total_out:.6g}, "
          f"to sinks {total_sink:.3g}, lake evaporation {total_lake:.4g} in {info['lakes']['count']} lakes ({info['lakes']['terminal']} terminal) (rel. error {info['budget_m3s']['relative_error']:.1e}); runoff: {what}")
    plot(out, res["Q"], sea, res["water_class"], info, w.run.name)


def lake_summary(lakes, mode):
    t = [x for x in lakes if x["terminal"]]
    o = [x for x in lakes if not x["terminal"]]
    return {"mode": mode, "count": len(lakes), "terminal": len(t),
            "terminal_evaporation_m3s": float(sum(x["evaporation_m3s"] for x in t)),
            "terminal_wet_area_km2": float(sum(x["wet_area_km2"] for x in t)),
            "open_evaporation_m3s": float(sum(x["evaporation_m3s"] for x in o)),
            "open_area_km2": float(sum(x["area_km2"] for x in o)),
            "filled_area_km2": float(sum(x["area_km2"] for x in lakes)),
            "with_several_outlets": int(sum(x["outlets"] > 1 for x in lakes)),
            "largest_terminal": sorted(t, key=lambda x: -x["wet_area_km2"])[:15],
            "largest": sorted(lakes, key=lambda x: -x["area_km2"])[:15]}


def lake_evaporation(world, nlat, nlon, off=False):
    """Open-water evaporation [kg m-2 s-1] on the rivers grid (the annual mean Priestley & Taylor PE of each pixel's
    model cell, tools/pet.py) and the method note; None when off or not available (every depression overflows)."""
    if off:
        return None, "all filled depressions open (no lake water balance: --no-lake-balance)"
    try:
        pe = pet.pe_monthly(world).mean(axis=0)
    except (MissingField, ValueError) as e:
        return None, f"all filled depressions open (lake water balance not available: {e})"
    jr, kc = world.cells_of(nlat, nlon)
    return (pe[jr][:, kc], "lake water balance: each lake evaporates up to its area times the annual Priestley & "
            "Taylor (1972) PE of its model cells (R-G = the land cells' shf + lhf, an approximation for open water); a "
            "lake whose inflow is smaller is terminal, its wet area = inflow / PE")


def compare(ref, bas, mouth_q, nlat, nlon):
    """Rank of each reference river's model basin by discharge at the mouth."""
    ranked = np.argsort(-mouth_q)
    rank_of = {int(m): k + 1 for k, m in enumerate(ranked[:2000])}
    rows = []
    owner = {}
    for r in ref["rivers"]:
        pts = r.get("points") or [r["point"]]
        ms = []
        for la, lo in pts:  # one point per mouth (a river with two mouths, as the Ganges and the Brahmaputra)
            j = min(int((90.0 - la) / 180.0 * nlat), nlat - 1)
            i = int((lo % 360.0) / 360.0 * nlon) % nlon
            m = int(bas[j, i])
            if m >= 0 and m not in ms:
                ms.append(m)
        q = float(sum(mouth_q[m] for m in ms))
        # rank among the model's basins, the river's own basins counted as one
        rank = (1 + int(np.sum(np.delete(mouth_q, ms) > q))) if ms else None
        shared = [owner[m] for m in ms if m in owner]
        for m in ms:
            owner.setdefault(m, r["name"])
        rows.append({"name": r["name"], "observed_m3s": r["discharge_m3s"], "model_m3s": q,
                     "model_rank": rank, "model_basins": len(ms), "point_is_sea": not ms,
                     "shares_a_basin_with": shared})
    # a model basin counts once: a river whose basin an earlier river already holds does not count
    n20 = sum(1 for r in rows if r["model_rank"] is not None and r["model_rank"] <= 20 and not r["shares_a_basin_with"])
    return {"source": ref.get("source"), "rivers": rows, "in_top20": n20}


def plot(out, Q, sea, water_class, info, name):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LogNorm
    fig, ax = plt.subplots(figsize=(18, 9), constrained_layout=True)
    ax.imshow(np.where(sea, 1.0, np.nan), extent=[0, 360, -90, 90], cmap="Blues", vmin=0, vmax=3)
    ax.imshow(np.where(sea, np.nan, 0.0), extent=[0, 360, -90, 90], cmap="Greys", vmin=-3, vmax=1)
    q = np.where(sea | (Q < 100.0), np.nan, Q)
    im = ax.imshow(q, extent=[0, 360, -90, 90], cmap="viridis_r", norm=LogNorm(100, 2e5), interpolation="nearest")
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Patch
    wc_colors = {1: "#1f4fd1", 2: "#d36ad6"}
    ax.imshow(np.where(water_class > 0, water_class, np.nan), extent=[0, 360, -90, 90], interpolation="nearest",
              cmap=ListedColormap([wc_colors[1], wc_colors[2]]), vmin=0.5, vmax=2.5, alpha=0.6)
    ax.legend(handles=[Patch(color=wc_colors[c], alpha=0.6, label=WATER_CLASSES[c]) for c in (1, 2)],
              loc="lower left", fontsize=8)
    fig.colorbar(im, ax=ax, label="discharge [m³/s] (≥ 100)", shrink=0.8)
    for b in info["largest_basins"][:10]:
        ax.plot(b["mouth_lon"], b["mouth_lat"], "r+", ms=8)
    ax.set_title(f"{name}: rivers ({info['grid']['nlat']}x{info['grid']['nlon']}), runoff: {info['runoff']}; "
                 f"lakes and filled depressions as in the legend; + the 10 largest mouths\n{LABEL}", fontsize=9)
    ax.set_xlabel("longitude [°E]")
    ax.set_ylabel("latitude [°]")
    fig.savefig(out / "rivers.png", dpi=100)
    plt.close(fig)
    print(out / "rivers.png")


if __name__ == "__main__":
    main()
