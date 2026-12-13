"""Files for `[surface.ocean] initial_state` (question 34, step 4, path B): the mixed-layer and thermocline
temperatures of an equilibrated run, put on another grid, with the layer of a steady run on that grid.

    .venv/bin/python -I tools/ocean_init_files.py SOURCE_RUN TARGET_RUN LAYER_DIR OUT_DIR

SOURCE_RUN: a run with the wind-driven ocean (its climatology means `mean_tos`, `mean_ocean_td`, land fraction).
TARGET_RUN: any run on the target grid (meta.json and fields/land_*.npy), e.g. a short run of the target case.
LAYER_DIR:  crates/toyclim-core/examples/ocean_steady.rs output on the target grid (ocean_eta.npy, ocean_u.npy,
            ocean_v.npy), copied unchanged.
Writes tos.npy and ocean_td.npy [nlat, nlon] (f64) of the target grid, and SOURCE.txt.

Method: the source's sea values (land fraction < 1) are first spread over its land cells by repeated averaging of
the sea neighbours (so a coast does not pull in land temperatures), then interpolated bilinearly in latitude
and longitude (periodic; beyond the outermost rows the outermost row's value) to the target cell centres. Where
the thermocline would be warmer than the mixed layer the pair is left as it is: the model mixes the column at
its first step (ocean_heat.rs, convective adjustment).
"""
import json
import pathlib
import shutil
import sys

import numpy as np


def grid(run):
    m = json.loads((run / "meta.json").read_text())
    lat = np.degrees(np.asarray(m["grid"]["lat"]))
    lon = np.degrees(np.asarray(m["grid"]["lon"]))
    land = np.load(sorted(run.glob("fields/land_*.npy"))[0]).reshape(len(lat), len(lon)).astype(float)
    return lat, lon, land, m


def fill(f, sea, sweeps=500):
    f = np.where(sea, f, np.nan)
    for _ in range(sweeps):
        if not np.isnan(f).any():
            break
        p = np.pad(f, ((1, 1), (0, 0)), mode="edge")
        nb = np.stack([np.roll(f, 1, 1), np.roll(f, -1, 1), p[:-2], p[2:]])
        cnt = (~np.isnan(nb)).sum(0)
        avg = np.where(cnt > 0, np.nansum(nb, 0) / np.maximum(cnt, 1), np.nan)
        f = np.where(np.isnan(f), avg, f)
    return f


def bilinear(f, lat, lon, tlat, tlon):
    # lat north to south: flip to increasing
    la, ff = lat[::-1], f[::-1]
    lo = np.concatenate([lon, [lon[0] + 360.0]])
    ff = np.concatenate([ff, ff[:, :1]], axis=1)
    out = np.empty((len(tlat), len(tlon)))
    for j, y in enumerate(tlat):
        yy = np.clip(y, la[0], la[-1])
        k = min(max(np.searchsorted(la, yy) - 1, 0), len(la) - 2)
        wy = (yy - la[k]) / (la[k + 1] - la[k])
        row = (1 - wy) * ff[k] + wy * ff[k + 1]
        out[j] = np.interp(np.mod(tlon - lo[0], 360.0) + lo[0], lo, row)
    return out


def main():
    src, tgt, layer, out = (pathlib.Path(x) for x in sys.argv[1:5])
    slat, slon, sland, smeta = grid(src)
    tlat, tlon, tland, tmeta = grid(tgt)
    sea = sland < 1.0
    out.mkdir(parents=True, exist_ok=True)
    note = [f"source {src} (T{smeta['truncation']}, git {smeta.get('git_hash')}), climatology means",
            f"target grid {tgt} (T{tmeta['truncation']}), layer {layer}"]
    for name, field in (("tos.npy", "tos"), ("ocean_td.npy", "ocean_td")):
        f = np.load(src / "climatology" / f"mean_{field}.npy").astype(float).reshape(len(slat), len(slon))
        g = bilinear(fill(f, sea), slat, slon, tlat, tlon)
        np.save(out / name, g)
        s = tland < 1.0
        note.append(f"{name}: target sea min {g[s].min():.2f} mean {g[s].mean():.2f} max {g[s].max():.2f} K")
    for name in ("ocean_eta.npy", "ocean_u.npy", "ocean_v.npy"):
        shutil.copy(layer / name, out / name)
    td, ts = np.load(out / "ocean_td.npy"), np.load(out / "tos.npy")
    s = tland < 1.0
    note.append(f"cells with T_d > T_s on the target sea: {int((td > ts)[s].sum())} of {int(s.sum())}")
    (out / "SOURCE.txt").write_text("\n".join(note) + "\n")
    print("\n".join(note))


if __name__ == "__main__":
    main()
