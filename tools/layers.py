#!/usr/bin/env python3
"""Further map layers of a world (P8 guide step 6; SPEC.md §9.4.9 and P8 item 3): Whittaker biomes,
Holdridge biotemperature, the `glacier` mask, the snow line, wind roses and ocean currents. Each layer
is written, or listed as "layer not available: <why>" (never an empty map).

Usage:
    python tools/layers.py out/<run> [--downscaled out/maps/<run>] [--out DIR] [--figures]

Inputs: the run (model grid) and its downscaled folder from `tools/downscale.py` (fine grid). Layers
on the fine grid are statistical post-processing of model output (not model output), as the downscaled
fields they come from; layers on the model grid are the model's own fields, reduced.

Layers (choices stated):
- **whittaker** (fine, int8): mean annual temperature and annual precipitation per 365.25 days
  (as Köppen, guide step 1) placed in the Whittaker diagram. Polygons: `tools/whittaker_biomes.json`
  (plotbiomes, after Ricklefs 2008 after Whittaker 1975; a secondary digitisation, see its "source").
  Codes 1–9 as there, 0 = outside every polygon (colder, hotter or wetter than the diagram), −1 = sea.
  On a shared edge the lower id wins.
- **biotemperature** (fine, °C): Holdridge (1966, Adansonia 6, 199–203, p. 200): temperatures below
  0 °C "eliminated" and, "more recent investigations ... above 30 °C temperatures must also be
  eliminated or discounted heavily". Here: each month's mean set to 0 where it is below 0 °C or above
  30 °C, then the mean over the months (the 1966 note gives the rule, not a formula; monthly means,
  not daily values). **holdridge** life zones (the chart's guide lines and names) are "not
  available": the chart (Holdridge 1947, Science 105, 367–368; 1967, Life Zone Ecology) could not be
  fetched (question in docs/progress.md).
- **glacier** (model grid, int8 0/1): SPEC.md §9.4 (snow): "Cells at the cap in every month of the
  climatology are reported as `glacier`". "At the cap" for a monthly mean: snw ≥ (1 − tol) × cap,
  tol = 0.01 by default (`--glacier-tolerance`): a monthly mean of a cell that is at the cap most of
  the month but melts a little in summer stays just below it. On eq6 (Earth, equilibrated): 14 cells
  at tol 2e-5, 128 at 1e-4, 330 at 1e-3, 415 at 0.01, 497 at 0.1 (question in docs/progress.md). The cap
  is the run's `surface.land.snow_cap` (default 5000 kg m⁻²). A run too short for the snow to reach the
  cap has no glacier. Also written on the fine grid (each fine land pixel of a glacier cell).
- **snow_line** (model grid, m): the climatic equilibrium-line altitude after Ohmura, Kasser & Funk
  (1992, J. Glaciol. 38, 397–411, p. 401): at the ELA, P = 645 + 296 T + 9 T² (P annual precipitation
  [mm w.e.], T mean temperature of the three summer months in the free atmosphere at the ELA [°C];
  70 glaciers, mid-latitude and polar, standard error 200 mm; tropical glaciers excluded). Per model
  cell: T(z) = T_s − Γ_s (z − z_model) with T_s the mean 2 m temperature of the warmest three
  consecutive twelfths of the year (the paper: JJA, DJF in the south) and Γ_s the model's lapse rate in
  those months (`tools/lapse_rate.py`); P the model's annual precipitation per 365.25 days, taken
  independent of height (until the orographic step). Solved for z on the rising branch of the
  polynomial (T ≥ −148/9 °C, its vertex). NaN where Γ_s ≤ 0.1 K/km or P ≤ 0.
  **glacier_possible** (fine, int8): fine land where P ≥ 645 + 296 T + 9 T² with the downscaled T of
  the three warmest twelfths and the downscaled P (T below the vertex counts as the vertex: any P > 0
  accumulates). The share of it with T outside −4 … 10 °C (the paper's Fig. 2), an extrapolation of
  the fit, is reported.
- **wind_rose** (model grid): frequencies of the 10 m wind by the direction it comes from (16 sectors
  of 22.5°, the first centred on north) and speed (0–2, 2–4, 4–6, 6–8, 8–10, 10–15, ≥ 15 m/s), from
  the run's weather stream (`weather/`, `uas`, `vas`; its sampling interval is stated). Array
  [lat][lon][16][7], each cell summing to 1. No stream: not available.
- **ocean_currents** (model grid, m/s): annual means of the monthly `uo`, `vo`, and the speed;
  NaN on land (model land fraction ≥ 0.5). Not available without `uo`, `vo`.
- **P/PET** (model grid, land): annual precipitation over the annual potential evaporation of Priestley &
  Taylor (1972) eq. 14, from the model's shf + lhf, ts, ps (`tools/pet.py`); `pet.npy` is the PE in mm per
  365.25 days. NaN where PE = 0 (no available energy all year, the ice sheets).

Writes `further_layers.json` (each layer: status, file, grid, units, label or why) and the .npy files to --out
(default <downscaled>/further; `tools/export_layers.py` writes its own `layers/`).
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import argparse
import json
import pathlib
import sys
import textwrap
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import lapse_rate  # noqa: E402
import pet  # noqa: E402
from world_data import MissingField, open_run  # noqa: E402

HERE = pathlib.Path(__file__).parent
FINE_LABEL = "Statistical post-processing of downscaled model output (not model output)."
MODEL_LABEL = "From the model's own fields on the model grid."
SECONDS_PER_YEAR = 365.25 * 86400.0
OHMURA = (645.0, 296.0, 9.0)
T_VERTEX = -OHMURA[1] / (2 * OHMURA[2])  # −16.44 °C
OHMURA_FIT_RANGE = (-4.0, 10.0)
SECTORS = 16
SPEED_EDGES = [0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 15.0, np.inf]
BAND = 256
GLACIER_TOL = 0.01


class Unavailable(Exception):
    pass


# ---- pure functions (tested in tools/test_layers.py) ------------------------------------------
def biotemperature(t_monthly_c):
    """Holdridge (1966): monthly means below 0 °C or above 30 °C count as 0; mean over the months."""
    t = np.asarray(t_monthly_c, float)
    return np.where((t < 0.0) | (t > 30.0), 0.0, t).mean(axis=0)


def ohmura_required(t_c):
    """Annual precipitation [mm w.e.] at the ELA for summer temperature t_c [°C] (Ohmura et al. 1992)."""
    t = np.maximum(np.asarray(t_c, float), T_VERTEX)
    a, b, c = OHMURA
    return a + b * t + c * t * t


def ohmura_temperature(p_mm):
    """The summer temperature [°C] at the ELA for annual precipitation p_mm: the rising-branch root."""
    a, b, c = OHMURA
    p = np.asarray(p_mm, float)
    disc = b * b - 4 * c * (a - p)
    return (-b + np.sqrt(np.maximum(disc, 0.0))) / (2 * c)


def warmest_three(monthly):
    """Index of the first of the three consecutive months (cyclic) with the highest mean, and that mean.
    monthly: [month][...]."""
    m = np.asarray(monthly, float)
    nm = m.shape[0]
    roll = (m + np.roll(m, -1, axis=0) + np.roll(m, -2, axis=0)) / 3.0
    k = np.argmax(roll, axis=0)
    return k, np.take_along_axis(roll, k[None], axis=0)[0]


def snow_line(t_summer_c, gam_summer, p_mm, z_model):
    """ELA [m] per cell: T_s − Γ_s (z − z_model) = T*(P). NaN where Γ_s ≤ 1e-4 K/m or P ≤ 0."""
    tstar = ohmura_temperature(p_mm)
    ok = (np.asarray(gam_summer) > 1e-4) & (np.asarray(p_mm) > 0.0)
    g = np.where(ok, gam_summer, 1.0)
    return np.where(ok, z_model + (t_summer_c - tstar) / g, np.nan)


def whittaker_codes(t_ann_c, p_ann_cm, biomes):
    """Codes of the Whittaker polygons (id), 0 outside all. Inputs flat arrays."""
    from matplotlib.path import Path
    pts = np.column_stack([np.asarray(t_ann_c, float), np.asarray(p_ann_cm, float)])
    out = np.zeros(len(pts), np.int8)
    for b in sorted(biomes, key=lambda b: b["id"]):
        path = Path(np.column_stack([b["temp_c"], b["precip_cm"]]))
        inside = path.contains_points(pts, radius=1e-9) | path.contains_points(pts, radius=-1e-9)
        out[(out == 0) & inside] = b["id"]
    return out


def rose_counts(u, v):
    """Counts [lat*lon][16*7] of samples u, v [time][lat][lon] (m/s), in float32 / small integers."""
    u = np.asarray(u, np.float32)
    v = np.asarray(v, np.float32)
    nt, nlat, nlon = u.shape
    nbin = len(SPEED_EDGES) - 1
    frm = np.degrees(np.arctan2(-u, -v)) % np.float32(360.0)  # direction the wind comes from, clockwise from north
    sector = (np.floor((frm + np.float32(180.0 / SECTORS)) / np.float32(360.0 / SECTORS)).astype(np.int16) % SECTORS)
    del frm
    sbin = np.clip(np.searchsorted(SPEED_EDGES, np.hypot(u, v), side="right") - 1, 0, nbin - 1).astype(np.int16)
    idx = (sector.astype(np.int32) * nbin + sbin).reshape(nt, -1)
    cell = np.arange(nlat * nlon, dtype=np.int64) * (SECTORS * nbin)
    return np.bincount((idx + cell[None, :]).ravel(), minlength=nlat * nlon * SECTORS * nbin).reshape(nlat * nlon, -1)


def wind_rose(u, v):
    """Frequencies [lat][lon][16][7] from samples u, v [time][lat][lon] (m/s)."""
    nt, nlat, nlon = np.shape(u)
    return (rose_counts(u, v) / nt).reshape(nlat, nlon, SECTORS, len(SPEED_EDGES) - 1)


# ---- inputs -------------------------------------------------------------------------------------
def weather_chunks(run, names=("uas", "vas"), with_time=False):
    """The weather stream of a run, chunk by chunk (io/weather.rs: `weather/time/<step>.npy` lists the
    chunks; each field has a file per chunk). Yields dicts name -> [time][lat][lon] float32, each chunk
    cut to the shortest of its time and field files (a run still writing leaves them uneven).
    With with_time, the chunk's times [s] (cut the same way) come third.
    Returns, via StopIteration, nothing; raises Unavailable when the stream or a field is missing."""
    d = pathlib.Path(run) / "weather"
    meta = d / "weather.json"
    if not meta.exists():
        raise Unavailable("hourly uas, vas missing: the run has no weather stream (weather/weather.json)")
    m = json.loads(meta.read_text())
    fields = {f["name"]: f for f in m["fields"]}
    for n in names:
        if n not in fields:
            raise Unavailable(f"field {n} missing in the weather stream")
    chunks = sorted((d / "time").glob("*.npy"))
    if not chunks:
        raise Unavailable("the weather stream has no time chunks (weather/time/)")
    for tc in chunks:
        try:
            times = np.load(tc)
            nt = len(times)
            arrs = {}
            for n in names:
                a = np.load(d / n / tc.name, mmap_mode="r")
                arrs[n] = a
                nt = min(nt, a.shape[0])
        except (OSError, ValueError) as e:  # missing or half-written chunk
            raise Unavailable(f"weather chunk {tc.name} unreadable ({e})") from e
        if nt == 0:
            continue
        f = fields
        ch = {n: np.asarray(arrs[n][:nt], np.float32) / np.float32(f[n]["scale"]) + np.float32(f[n]["offset"]) for n in names}
        yield (ch, float(m["every_s"]), np.asarray(times[:nt], float)) if with_time else (ch, float(m["every_s"]))


def wind_rose_stream(run):
    """Frequencies [lat][lon][16][7], the number of samples and the interval [s], chunk by chunk."""
    counts, total, every = None, 0, None
    for ch, every in weather_chunks(run):
        c = rose_counts(ch["uas"], ch["vas"])
        counts = c if counts is None else counts + c
        total += ch["uas"].shape[0]
        nlat, nlon = ch["uas"].shape[1:]
    if not total:
        raise Unavailable("the weather stream has no samples")
    return (counts / total).reshape(nlat, nlon, SECTORS, len(SPEED_EDGES) - 1), total, every


def open_downscaled(folder):
    folder = pathlib.Path(folder)
    info = json.loads((folder / "downscaled.json").read_text())
    return {
        "info": info,
        "T": np.load(folder / "tas_monthly.npy", mmap_mode="r"),
        "P": np.load(folder / "precip_monthly.npy", mmap_mode="r"),
        "land": np.load(folder / "land.npy", mmap_mode="r"),
    }


def snow_cap(world):
    """The run's snow cap: meta.json echoes it as `surface.snow_cap` (config v2 `[surface.land] snow_cap`)."""
    sf = world.config.get("surface") or {}
    if sf.get("snow_cap") is not None:
        return float(sf["snow_cap"])
    return float((sf.get("land") or {}).get("snow_cap", 5000.0))


# ---- the layers -------------------------------------------------------------------------------
def fine_layers(ds, out, biomes):
    """whittaker, biotemperature, glacier_possible on the fine grid, in bands of rows."""
    T, P, L = ds["T"], ds["P"], ds["land"]
    nm, nlat, nlon = T.shape
    wcode = np.lib.format.open_memmap(out / "whittaker.npy", "w+", np.int8, (nlat, nlon))
    bio = np.lib.format.open_memmap(out / "biotemperature.npy", "w+", np.float32, (nlat, nlon))
    gp = np.lib.format.open_memmap(out / "glacier_possible.npy", "w+", np.int8, (nlat, nlon))
    # shares are of land area (cos φ weights), not pixel counts (the grid is equirectangular)
    stats = {"whittaker_land_px": np.zeros(10), "outside_fit_px": 0.0, "glacier_possible_px": 0.0, "land_px": 0.0}
    for r0 in range(0, nlat, BAND):
        r1 = min(r0 + BAND, nlat)
        t = np.asarray(T[:, r0:r1], float) - 273.15
        p_month = np.asarray(P[:, r0:r1], float)  # mm per twelfth of 365.25 d
        land = np.asarray(L[r0:r1]) >= 0.5
        cw = np.cos(np.radians(90.0 - (np.arange(r0, r1) + 0.5) * 180.0 / nlat))[:, None] * np.ones((1, nlon))
        p_year_mm = p_month.mean(axis=0) * 12.0  # per 365.25 d
        codes = whittaker_codes(t.mean(axis=0)[land], p_year_mm[land] / 10.0, biomes)
        blk = np.full(land.shape, -1, np.int8)
        blk[land] = codes
        wcode[r0:r1] = blk
        bio[r0:r1] = np.where(land, biotemperature(t), np.nan)
        _, ts = warmest_three(t)
        g = land & (p_year_mm > 0) & (p_year_mm >= ohmura_required(ts))
        gp[r0:r1] = np.where(land, g.astype(np.int8), -1)
        stats["whittaker_land_px"] += np.bincount(codes, weights=cw[land], minlength=10)[:10]
        stats["outside_fit_px"] += float(cw[g & ((ts < OHMURA_FIT_RANGE[0]) | (ts > OHMURA_FIT_RANGE[1]))].sum())
        stats["glacier_possible_px"] += float(cw[g].sum())
        stats["land_px"] += float(cw[land].sum())
    for a in (wcode, bio, gp):
        a.flush()
    return stats


def model_layers(world, out, glacier_tol=GLACIER_TOL):
    """glacier, snow_line (model grid); returns dict of layer records and arrays for the figures."""
    rec, arrays = {}, {}
    try:
        snw = world.monthly("snw")
        cap = snow_cap(world)
        gl = (snw >= (1.0 - glacier_tol) * cap).all(axis=0) & (world.land_fraction() >= 0.5)
        np.save(out / "glacier.npy", gl.astype(np.int8))
        rec["glacier"] = {"status": "written", "file": "glacier.npy", "grid": "model", "units": "1 = glacier",
                          "label": f"{MODEL_LABEL} SPEC.md §9.4: snow water at the cap ({cap:g} kg m-2, monthly "
                                   f"means within {100 * glacier_tol:g} %) in every month",
                          "cells": int(gl.sum()), "max_snw_kg_m2": float(snw.max())}
        arrays["glacier"] = gl
    except (MissingField, ValueError) as e:  # ValueError: a month without samples
        rec["glacier"] = {"status": "not available", "why": f"layer not available: {e}"}
    try:
        tas = world.monthly("tas") - 273.15
        pr = world.monthly("precip").mean(axis=0) * SECONDS_PER_YEAR  # kg m-2 per 365.25 d = mm
        try:
            gam, _, note = lapse_rate.model_lapse(world)
        except (MissingField, ValueError) as e:
            gam, note = np.full(tas.shape, 0.0065), f"fixed 6.5 K/km: the model's own not available ({e})"
        k, ts = warmest_three(tas)
        nm = tas.shape[0]
        g3 = np.stack([np.take_along_axis(gam, ((k + i) % nm)[None], axis=0)[0] for i in range(3)]).mean(axis=0)
        z = snow_line(ts, g3, pr, world.orography())
        np.save(out / "snow_line.npy", z.astype(np.float32))
        rec["snow_line"] = {"status": "written", "file": "snow_line.npy", "grid": "model", "units": "m",
                            "label": f"{MODEL_LABEL} Climatic equilibrium-line altitude, Ohmura et al. (1992) "
                                     f"P = 645 + 296 T + 9 T2; lapse rate: {note}"}
        arrays["snow_line"] = z
    except (MissingField, ValueError) as e:
        rec["snow_line"] = {"status": "not available", "why": f"layer not available: {e}"}
    try:
        rose, nsamp, every = wind_rose_stream(world.run)
        np.save(out / "wind_rose.npy", rose.astype(np.float32))
        rec["wind_rose"] = {"status": "written", "file": "wind_rose.npy", "grid": "model",
                            "units": "frequency [lat][lon][sector from N, 22.5 deg][speed bin]",
                            "speed_edges_m_s": SPEED_EDGES[:-1], "samples": int(nsamp),
                            "every_s": every, "label": f"{MODEL_LABEL} 10 m wind every {every / 3600:g} h"}
        arrays["wind_rose"] = rose
    except Unavailable as e:
        rec["wind_rose"] = {"status": "not available", "why": f"layer not available: {e}"}
    try:
        uo = world.monthly("uo").mean(axis=0)
        vo = world.monthly("vo").mean(axis=0)
        sea = world.land_fraction() < 0.5
        uo, vo = np.where(sea, uo, np.nan), np.where(sea, vo, np.nan)
        np.save(out / "ocean_u.npy", uo.astype(np.float32))
        np.save(out / "ocean_v.npy", vo.astype(np.float32))
        np.save(out / "ocean_speed.npy", np.hypot(uo, vo).astype(np.float32))
        rec["ocean_currents"] = {"status": "written", "file": ["ocean_u.npy", "ocean_v.npy", "ocean_speed.npy"],
                                 "grid": "model", "units": "m/s", "label": f"{MODEL_LABEL} annual mean of monthly uo, vo"}
        arrays["ocean"] = (uo, vo)
    except (MissingField, ValueError) as e:
        rec["ocean_currents"] = {"status": "not available", "why": f"layer not available: {e}"}
    return rec, arrays


def p_pet_layer(world, out, arrays):
    """P/PET on the model grid's land: annual precipitation over annual Priestley & Taylor (1972) potential
    evaporation (tools/pet.py). PE = 0 (no available energy all year, the ice sheets) gives NaN."""
    try:
        pe = pet.pe_monthly(world).mean(axis=0) * SECONDS_PER_YEAR  # mm per 365.25 d
        pr = np.maximum(world.monthly("precip").mean(axis=0), 0.0) * SECONDS_PER_YEAR
        land = world.land_fraction() >= 0.5
    except (MissingField, ValueError) as e:
        return {"p_pet": {"status": "not available", "why": f"layer not available: {e}"}}
    ratio = np.where(land & (pe > 0), pr / np.where(pe > 0, pe, 1.0), np.nan)
    np.save(out / "p_pet.npy", ratio.astype(np.float32))
    np.save(out / "pet.npy", np.where(land, pe, np.nan).astype(np.float32))
    arrays["p_pet"] = ratio
    return {"p_pet": {"status": "written", "file": ["p_pet.npy", "pet.npy"], "grid": "model",
                      "units": "P/PET [1]; pet: mm per 365.25 d", "land_cells": int(land.sum()),
                      "land_cells_without_pet": int((land & ~(pe > 0)).sum()),
                      "label": f"{MODEL_LABEL} Aridity P/PET: precipitation over the potential evaporation of "
                               "Priestley & Taylor (1972) eq. 14, PE = 1.26 s/(s+gamma)(R-G), R-G = shf + lhf, "
                               "s at ts and ps (tools/pet.py); land only; NaN where PE = 0."}}


def make_layers(run, downscaled=None, out=None, figures=False, log=print, glacier_tol=GLACIER_TOL):
    t0 = time.time()
    world = open_run(run)
    downscaled = pathlib.Path(downscaled or pathlib.Path("out/maps") / world.run.name)
    out = pathlib.Path(out or downscaled / "further")
    if world.run.resolve() in out.resolve().parents or out.resolve() == world.run.resolve():
        raise SystemExit("--out inside the run folder: the run is only read")
    out.mkdir(parents=True, exist_ok=True)
    biomes = json.loads((HERE / "whittaker_biomes.json").read_text())["biomes"]
    rec, arrays = model_layers(world, out, glacier_tol)
    mismatch = None
    if (downscaled / "downscaled.json").exists():
        of = json.loads((downscaled / "downscaled.json").read_text()).get("run")
        if of is None or pathlib.Path(of).resolve() != world.run.resolve():
            mismatch = f"layer not available: {downscaled} was downscaled from {of}, not from {world.run}"
    if (downscaled / "downscaled.json").exists() and mismatch is None:
        ds = open_downscaled(downscaled)
        st = fine_layers(ds, out, biomes)
        lp = max(st["land_px"], 1)
        rec["whittaker"] = {"status": "written", "file": "whittaker.npy", "grid": "fine", "units": "code",
                            "legend": {str(b["id"]): b["name"] for b in biomes} | {"0": "outside the diagram", "-1": "sea"},
                            "land_share_by_code": {str(i): float(st["whittaker_land_px"][i] / lp) for i in range(10)},
                            "label": FINE_LABEL + " Whittaker polygons: plotbiomes after Ricklefs (2008) after Whittaker (1975)."}
        rec["biotemperature"] = {"status": "written", "file": "biotemperature.npy", "grid": "fine", "units": "degC",
                                 "label": FINE_LABEL + " Holdridge (1966): monthly means outside 0-30 degC count as 0."}
        rec["glacier_possible"] = {"status": "written", "file": "glacier_possible.npy", "grid": "fine",
                                   "units": "1 = above the snow line", "land_share": st["glacier_possible_px"] / lp,
                                   "share_of_it_outside_the_fit": st["outside_fit_px"] / max(st["glacier_possible_px"], 1e-300),
                                   "label": FINE_LABEL + " Ohmura et al. (1992) P >= 645 + 296 T + 9 T2 on the fine grid; "
                                            "the fit covers summer T of -4..10 degC and extratropical glaciers."}
        if "glacier" in arrays:
            jrow, kcol = world.cells_of(*ds["land"].shape)
            fl = np.asarray(ds["land"]) >= 0.5
            gfine = np.where(fl, arrays["glacier"][jrow][:, kcol], -1).astype(np.int8)  # -1 sea
            np.save(out / "glacier_fine.npy", gfine)
            rec["glacier"]["fine_file"] = "glacier_fine.npy"
            rec["glacier"]["fine_label"] = (FINE_LABEL + " The model-grid glacier mask on the fine grid by the model's "
                                            "cell membership, on downscaled land; 1 glacier, 0 land without, -1 sea.")
    else:
        why = mismatch or f"layer not available: no downscaled folder at {downscaled} (run tools/downscale.py first)"
        for n in ("whittaker", "biotemperature", "glacier_possible"):
            rec[n] = {"status": "not available", "why": why}
    rec["holdridge"] = {"status": "not available",
                        "why": "layer not available: the Holdridge chart (1947, 1967) could not be fetched; "
                               "biotemperature is written (question in docs/progress.md)"}
    rec.update(p_pet_layer(world, out, arrays))
    info = {"run": str(world.run.resolve()), "downscaled": str(downscaled), "layers": rec, "seconds": round(time.time() - t0, 1)}
    (out / "further_layers.json").write_text(json.dumps(info, indent=2))
    for n, r in rec.items():
        log(f"{n:18s} {r['status']}" + ("" if r["status"] == "written" else f": {r['why']}"))
    if figures:
        plot(world, out, rec, arrays, downscaled)
    return info


# ---- figures ------------------------------------------------------------------------------------
def plot(world, out, rec, arrays, downscaled):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    name = world.run.name
    if rec["whittaker"]["status"] == "written":
        w = np.load(out / "whittaker.npy", mmap_mode="r")
        step = max(1, w.shape[0] // 720)
        w = np.asarray(w[::step, ::step])
        cols = ["#c8e6f5", "#dddddd", "#9acd32", "#f4d58d", "#2e8b57", "#006400", "#d2b48c", "#a0c4d0",
                "#3c6e5a", "#e8d8a8", "#7fb069"]  # sea, outside, 1..9
        fig, ax = plt.subplots(figsize=(14, 7.5), constrained_layout=True)
        ax.imshow(w + 1, cmap=ListedColormap(cols), vmin=-0.5, vmax=10.5, extent=[0, 360, -90, 90],
                  interpolation="nearest")
        leg = rec["whittaker"]["legend"]
        share = rec["whittaker"]["land_share_by_code"]
        handles = [plt.Rectangle((0, 0), 1, 1, color=cols[int(k) + 1]) for k in ["0"] + [str(i) for i in range(1, 10)]]
        ax.legend(handles, [f"{leg[k]} ({100 * share[k]:.1f} %)" for k in ["0"] + [str(i) for i in range(1, 10)]],
                  loc="lower left", fontsize=8)
        ax.set_title(f"{name}: Whittaker biomes (share of land area)\n{rec['whittaker']['label']}", fontsize=9)
        fig.savefig(out / "whittaker.png", dpi=90)
        plt.close(fig)
    if "snow_line" in arrays:
        fig, ax = plt.subplots(figsize=(14, 7.5), constrained_layout=True)
        z = np.where(world.land_fraction() >= 0.5, arrays["snow_line"], np.nan)
        lon = np.degrees(world.lon)
        lat = np.degrees(world.lat)
        im = ax.pcolormesh(lon, lat, z / 1000.0, cmap="viridis", vmin=-2, vmax=6, shading="nearest")
        fig.colorbar(im, ax=ax, label="snow line (ELA) [km]", shrink=0.8)
        if "glacier" in arrays:
            ax.contour(lon, lat, arrays["glacier"].astype(float), levels=[0.5], colors="r", linewidths=1.2)
        ax.contour(lon, lat, world.land_fraction(), levels=[0.5], colors="k", linewidths=0.4)
        ax.set_title(textwrap.fill(f"{name}: snow line over land, Ohmura et al. (1992) (below 0 = glacier to sea "
                                   f"level); red: `glacier` (snow at the cap every month). {rec['snow_line']['label']}",
                                   170), fontsize=9)
        fig.savefig(out / "snow_line.png", dpi=90)
        plt.close(fig)
    if "wind_rose" in arrays:
        pts = [("London", 51.5, 0.0), ("Sahara", 24.0, 10.0), ("Trade winds, Pacific", 15.0, 210.0),
               ("Southern Ocean", -50.0, 90.0), ("Mumbai", 19.1, 72.9), ("Chicago", 42.0, 272.1)]
        rose = arrays["wind_rose"]
        fig = plt.figure(figsize=(15, 8.5), constrained_layout=True)
        theta = np.radians(np.arange(SECTORS) * 360.0 / SECTORS)
        cm = plt.get_cmap("viridis", rose.shape[-1])
        for n, (label, la, lo) in enumerate(pts):
            j = int(np.argmin(np.abs(np.degrees(world.lat) - la)))
            i = int(round(lo / 360 * world.nlon)) % world.nlon
            ax = fig.add_subplot(2, 3, n + 1, projection="polar")
            ax.set_theta_zero_location("N")
            ax.set_theta_direction(-1)
            base = np.zeros(SECTORS)
            for s in range(rose.shape[-1]):
                f = rose[j, i, :, s] * 100
                ax.bar(theta, f, width=2 * np.pi / SECTORS * 0.9, bottom=base, color=cm(s),
                       label=f"{SPEED_EDGES[s]:g}–{SPEED_EDGES[s + 1]:g} m/s" if np.isfinite(SPEED_EDGES[s + 1]) else f"≥ {SPEED_EDGES[s]:g} m/s")
                base += f
            ax.set_title(f"{label} ({np.degrees(world.lat[j]):.1f}°, {np.degrees(world.lon[i]):.1f}°E), % of samples", fontsize=9)
        ax.legend(loc="lower left", bbox_to_anchor=(1.05, 0.0), fontsize=8)
        fig.suptitle(f"{name}: wind roses (direction the 10 m wind comes from); {rec['wind_rose']['label']}; "
                     f"{rec['wind_rose']['samples']} samples", fontsize=10)
        fig.savefig(out / "wind_roses.png", dpi=90)
        plt.close(fig)
    if "ocean" in arrays:
        uo, vo = arrays["ocean"]
        lon = np.degrees(world.lon)
        lat = np.degrees(world.lat)
        fig, ax = plt.subplots(figsize=(14, 7.5), constrained_layout=True)
        im = ax.pcolormesh(lon, lat, np.hypot(uo, vo) * 100, cmap="magma_r", vmin=0, vmax=20, shading="nearest")
        fig.colorbar(im, ax=ax, label="speed [cm/s]", shrink=0.8)
        ax.quiver(lon[::2], lat[::2], uo[::2, ::2], vo[::2, ::2], scale=3.0, width=0.0012)
        ax.contour(lon, lat, world.land_fraction(), levels=[0.5], colors="k", linewidths=0.5)
        ax.set_title(f"{name}: ocean currents, annual mean of monthly uo, vo\n{rec['ocean_currents']['label']}", fontsize=9)
        fig.savefig(out / "ocean_currents.png", dpi=90)
        plt.close(fig)
    if "p_pet" in arrays:
        from matplotlib.colors import BoundaryNorm
        lon = np.degrees(world.lon)
        lat = np.degrees(world.lat)
        # UNEP (1992) aridity classes by P/PET, as commonly drawn (boundaries 0.05, 0.2, 0.5, 0.65; cited from
        # memory, a drawing aid only: the layer is the continuous ratio)
        bounds = [0, 0.05, 0.2, 0.5, 0.65, 1.0, 2.0, 5.0]
        fig, ax = plt.subplots(figsize=(14, 7.5), constrained_layout=True)
        im = ax.pcolormesh(lon, lat, arrays["p_pet"], cmap="BrBG", norm=BoundaryNorm(bounds, 256), shading="nearest")
        fig.colorbar(im, ax=ax, label="P/PET", shrink=0.8, ticks=bounds)
        ax.contour(lon, lat, world.land_fraction(), levels=[0.5], colors="k", linewidths=0.5)
        ax.set_title(f"{name}: P/PET on the model grid's land\n" + "\n".join(textwrap.wrap(rec["p_pet"]["label"], 150)),
                     fontsize=9)
        fig.savefig(out / "p_pet.png", dpi=90)
        plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--downscaled", default=None, help="folder written by tools/downscale.py (default out/maps/<run>)")
    ap.add_argument("--out", default=None, help="output folder (default <downscaled>/further)")
    ap.add_argument("--figures", action="store_true")
    ap.add_argument("--glacier-tolerance", type=float, default=GLACIER_TOL,
                    help="a monthly mean of snw within this fraction of the cap counts as at the cap (default 0.01)")
    a = ap.parse_args()
    info = make_layers(a.run, a.downscaled, a.out, a.figures, glacier_tol=a.glacier_tolerance)
    print(f"layers of {pathlib.Path(a.run).name} in {info['seconds']} s")


if __name__ == "__main__":
    main()
