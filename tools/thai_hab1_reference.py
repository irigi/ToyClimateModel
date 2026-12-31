#!/usr/bin/env python3
"""THAI Hab 1: global, day-side and night-side means of the four published models, and the ranges of SPEC.md P-2.

Data (not in git): Hab1_time_mean_{ExoCAM,LMDG,ROCKE3D,UM}.nc from https://ckan-files.emac.gsfc.nasa.gov/thai/ into
reference/thai_hab1/ (Creative Commons Attribution). "THAI data have been obtained from
https://ckan.emac.gsfc.nasa.gov/organization/thai, a data repository of the Sellers Exoplanet Environments
Collaboration (SEEC), which is funded in part by the NASA Planetary Science Divisions Internal Scientist Funding
Model." Paper: Sergeev et al. (2022), Planet. Sci. J. 3, 212.

Each file is one time mean on (latitude, longitude), substellar point at longitude 0, as the authors' own tools
leave it. Day side = longitudes within 90 degrees of it. Total cloud cover is each model's own variable, with its own
overlap rule (max/random in the UM, minimum in ROCKE-3D).

Usage: ToyClimateModel/.venv/bin/python tools/thai_hab1_reference.py [folder] [--json out.json]
"""
import json
import pathlib
import sys

import netCDF4
import numpy as np

# name: (temperature, offset, cloud cover, factor to a fraction)
VARS = {
    "ExoCAM": ("TS", 0.0, "CLDTOT", 1.0),
    "LMDG": ("tsurf", 0.0, "CLFt", 1.0),
    "ROCKE3D": ("tgrnd", 273.15, "totcld", 0.01),
    "UM": ("STASH_m01s00i024", 0.0, "STASH_m01s09i217", 1.0),
}
# Printed in the paper: global (Table 4), day and night (Fig. 2 a-c) mean surface temperature, planetary albedo (Table 4)
PRINTED = {
    "ExoCAM": (245.6, 268, 224, 0.24),
    "LMDG": (242.2, 266, 220, 0.22),
    "ROCKE3D": (244.0, 264, 224, 0.27),
    "UM": (231.6, 261, 202, 0.28),
}


def field(d, name):
    v = d.variables[name][:]
    return np.ma.filled(np.ma.asarray(v, dtype=float), np.nan)


def side_means(f, lat, lon):
    """Global, day-side and night-side area means; cell edges halfway between the points, so a point on the
    terminator counts half and a repeated last longitude is dropped first."""
    lon = (np.asarray(lon, float) + 180.0) % 360.0 - 180.0
    _, keep = np.unique(np.round(lon, 6), return_index=True)  # drops the repeated wrap column
    f, lon = f[:, keep], lon[keep]
    lat = np.asarray(lat, float)
    order = np.argsort(lat)
    f, lat = f[order], lat[order]
    edge = np.concatenate([[-90.0], 0.5 * (lat[1:] + lat[:-1]), [90.0]])
    w = np.diff(np.sin(np.radians(edge)))
    dlon = np.diff(lon)
    assert np.allclose(dlon, dlon[0], rtol=1e-3), "uneven longitudes"
    half = dlon[0] / 2
    day = np.clip((np.minimum(lon + half, 90) - np.maximum(lon - half, -90)) / (2 * half), 0, 1)
    out = []
    for wl in (np.ones_like(lon), day, 1 - day):
        ww = w[:, None] * wl[None, :]
        assert np.isfinite(f[ww > 0]).all()
        out.append(float((f * ww).sum() / ww.sum()))
    return out


def albedo(m, d):
    """(as printed in Table 4: the area mean of every lit point's own albedo; reflected over incoming light)."""
    lat, lon = np.asarray(d.variables["latitude"][:], float), d.variables["longitude"][:]
    if m == "UM":
        inc = field(d, "STASH_m01s01i207")
        refl = field(d, "STASH_m01s01i205")
    else:
        net, inc = {"ExoCAM": ("FSNT", "FDSTOA"), "LMDG": ("ASR", "ISR"), "ROCKE3D": ("srnf_toa", "incsw_toa")}[m]
        inc = field(d, inc)
        refl = inc - field(d, net)
    lit = inc > 0
    w = np.cos(np.radians(lat))[:, None] * lit  # the authors' weights (calc.py, spatial_mean)
    local = np.where(lit, refl / np.where(lit, inc, 1.0), 0.0)
    return float((local * w).sum() / w.sum()), side_means(refl, lat, lon)[0] / side_means(inc, lat, lon)[0]


def p2(values):
    """SPEC.md P-2: the range of the models widened by half its width on each side."""
    lo, hi = min(values), max(values)
    return lo - (hi - lo) / 2, hi + (hi - lo) / 2


def main():
    args = [a for a in sys.argv[1:]]
    out = None
    if "--json" in args:
        i = args.index("--json")
        out = args[i + 1]
        del args[i : i + 2]
    folder = pathlib.Path(args[0] if args else "reference/thai_hab1")
    rows = {}
    for m, (t, off, c, fac) in VARS.items():
        d = netCDF4.Dataset(folder / f"Hab1_time_mean_{m}.nc")
        lat, lon = d.variables["latitude"][:], d.variables["longitude"][:]
        ts = [x + off for x in side_means(field(d, t), lat, lon)]
        cl = [x * fac for x in side_means(field(d, c), lat, lon)]
        rows[m] = ts + cl + list(albedo(m, d))
        p = PRINTED[m]
        print(f"{m:8} T_s {ts[0]:6.1f} {ts[1]:6.1f} {ts[2]:6.1f} (printed {p[0]} {p[1]} {p[2]})  cover {cl[0]:.3f} {cl[1]:.3f} "
              f"{cl[2]:.3f}  albedo {rows[m][6]:.3f} (printed {p[3]}), reflected/incoming {rows[m][7]:.3f}")
    names = ["ts_global", "ts_day", "ts_night", "clt_global", "clt_day", "clt_night", "albedo_paper", "albedo_flux"]
    res = {}
    for i, n in enumerate(names):
        v = [r[i] for r in rows.values()]
        res[n] = {"models": dict(zip(rows, v)), "min": min(v), "max": max(v), "p2": p2(v)}
        print(f"{n:12} models {min(v):7.3f} to {max(v):7.3f}   widened {p2(v)[0]:7.3f} to {p2(v)[1]:7.3f}")
    if out:
        pathlib.Path(out).write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
