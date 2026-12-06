#!/usr/bin/env python3
"""P6a rows (SPEC.md §9.6) for the Codron (2012) aquaplanet runs.

Usage: codron_oht.py RUN [RUN ...] [--fig out.png] [--json out.json]

Each RUN is an output directory of cases/bench/codron2012/codron_*_t21.toml. Reads
climatology/mean_{tos,sic,ocean_ekman_heat,ocean_diff_heat}.npy (heating per cell area,
W m⁻²), meta.json (latitudes) and diagnostics.csv (ocean_transport_net). Prints per run:

- the implied northward ocean heat transport (total, Ekman, diffusive) [PW]: across the edge
  south of row j it is minus the heating integrated over everything south of it, on the
  Gaussian cell areas the model uses; its peak and latitude per hemisphere;
- the zonal-mean annual-mean SST, its equatorial value and the tropical maxima (the
  equatorial minimum from upwelling);
- the conservation residual: max |ocean_transport_net| over the run [W m⁻²] (row: 1e-3);
- for an Ekman run, the rows against Codron (2012) Fig. 4, 1.5-layer (docs/papers/codron2012.md):
  total peak +3.1 PW at 18°N and −3.0 PW at 19°S, ±30 % and ±6°.
"""
import argparse
import csv
import json
import pathlib

import numpy as np

A = 6.371e6
PAPER = {"N": (3.1, 18.0), "S": (-3.0, -19.0)}  # Fig. 4 middle, total (PW, latitude)


def gauss(nlat):
    mu, w = np.polynomial.legendre.leggauss(nlat)
    return mu[::-1], w[::-1]  # north to south, as the model


def transport(h, w):
    """Northward transport [PW] across the row edges (nlat - 1, north to south), and their μ."""
    nlat = h.shape[0]
    row = 2 * np.pi * A * A * w * h.mean(axis=1)  # W per row
    south = np.cumsum(row[::-1])[::-1]  # heating of rows j..end
    f = -south[1:] / 1e15
    mu_edge = 1.0 - np.cumsum(w)[:-1]
    return f, np.degrees(np.arcsin(np.clip(mu_edge, -1, 1)))


def peaks(f, lat):
    out = {}
    for hs, sel, sgn in [("N", lat > 0, 1), ("S", lat < 0, -1)]:
        k = np.argmax(np.where(sel, sgn * f, -np.inf))
        out[hs] = (float(f[k]), float(lat[k]))
    return out


def analyse(run):
    c = run / "climatology"
    meta = json.loads((run / "meta.json").read_text())
    lat = np.degrees(np.asarray(meta["grid"]["lat"]))
    _, w = gauss(len(lat))
    r = {"run": str(run)}
    tos = np.load(c / "mean_tos.npy")
    sst = tos.mean(axis=1) - 273.15
    r["sst_zonal"] = sst.tolist()
    r["lat"] = lat.tolist()
    eq = np.argsort(np.abs(lat))[:2]
    trop = np.abs(lat) < 25
    r["sst_eq"] = float(sst[eq].mean())
    r["sst_trop_max"] = {
        hs: (float(sst[s & trop].max()), float(lat[s & trop][np.argmax(sst[s & trop])]))
        for hs, s in [("N", lat > 0), ("S", lat < 0)]
    }
    r["eq_minimum_K"] = float(min(v[0] for v in r["sst_trop_max"].values()) - r["sst_eq"])
    if (c / "mean_sic.npy").exists():
        sic = np.load(c / "mean_sic.npy").mean(axis=1)
        r["ice_edge"] = {
            hs: float(np.min(np.abs(lat[s & (sic > 0.5)]))) if np.any(s & (sic > 0.5)) else None
            for hs, s in [("N", lat > 0), ("S", lat < 0)]
        }
    if (c / "mean_ocean_ekman_heat.npy").exists():
        he = np.load(c / "mean_ocean_ekman_heat.npy")
        hd = np.load(c / "mean_ocean_diff_heat.npy")
        fe, le = transport(he, w)
        fd, _ = transport(hd, w)
        r["lat_edge"] = le.tolist()
        r["oht"] = {"total": (fe + fd).tolist(), "ekman": fe.tolist(), "diffusive": fd.tolist()}
        r["peaks"] = {k: peaks(np.asarray(v), le) for k, v in r["oht"].items()}
        r["ekman_on"] = bool(np.abs(he).max() > 0)
    with open(run / "diagnostics.csv") as fh:
        rows = list(csv.DictReader(fh))
    if rows and "ocean_transport_net" in rows[0]:
        r["residual_max"] = max(abs(float(x["ocean_transport_net"])) for x in rows)
    if r.get("ekman_on"):
        rows_ok = {}
        for hs, (pv, pl) in PAPER.items():
            v, l = r["peaks"]["total"][hs]
            rows_ok[f"peak_{hs}"] = abs(v / pv - 1) <= 0.30
            rows_ok[f"lat_{hs}"] = abs(l - pl) <= 6.0
        rows_ok["eq_minimum"] = r["eq_minimum_K"] > 0
        rows_ok["conservation"] = r.get("residual_max", 1.0) <= 1e-3
        r["rows"] = rows_ok
    return r


def report(r):
    print(f"== {r['run']}")
    print(f"  SST: equator {r['sst_eq']:.2f} C; tropical maxima "
          + ", ".join(f"{hs} {v:.2f} C at {l:.1f}" for hs, (v, l) in r["sst_trop_max"].items())
          + f"; equatorial minimum {r['eq_minimum_K']:.2f} K")
    if "ice_edge" in r:
        print(f"  ice edge (zonal sic > 0.5): {r['ice_edge']}")
    for k, p in r.get("peaks", {}).items():
        print(f"  OHT {k:9s}: " + ", ".join(f"{hs} {v:+.2f} PW at {l:+.1f}" for hs, (v, l) in p.items()))
    if "residual_max" in r:
        print(f"  conservation: max |ocean_transport_net| = {r['residual_max']:.2e} W/m2 (row 1e-3)")
    if "rows" in r:
        print("  rows vs Codron (2012) Fig. 4 1.5-layer: "
              + ", ".join(f"{k} {'PASS' if v else 'FAIL'}" for k, v in r["rows"].items()))


def figure(rs, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    for r in rs:
        name = pathlib.Path(r["run"]).name
        ax[0].plot(r["lat"], r["sst_zonal"], label=name)
        if "oht" in r:
            ax[1].plot(r["lat_edge"], r["oht"]["total"], label=f"{name} total")
            if r.get("ekman_on"):
                ax[1].plot(r["lat_edge"], r["oht"]["ekman"], "--", label=f"{name} Ekman")
                ax[1].plot(r["lat_edge"], r["oht"]["diffusive"], ":", label=f"{name} diffusive")
    for hs, (v, l) in PAPER.items():
        ax[1].errorbar([l], [v], xerr=6, yerr=0.3 * abs(v), fmt="ko", ms=4,
                       label="Codron 2012 Fig. 4 (±30 %, ±6°)" if hs == "N" else None)
    ax[0].set(xlabel="latitude [°]", ylabel="zonal-mean SST [°C]", title="Annual-mean SST")
    ax[1].set(xlabel="latitude [°]", ylabel="northward OHT [PW]", title="Ocean heat transport")
    ax[1].axhline(0, color="0.6", lw=0.6)
    for a in ax:
        a.grid(alpha=0.3)
        a.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=130)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+", type=pathlib.Path)
    ap.add_argument("--fig")
    ap.add_argument("--json")
    a = ap.parse_args()
    rs = [analyse(r) for r in a.runs]
    for r in rs:
        report(r)
    if a.fig:
        figure(rs, a.fig)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rs, indent=1))


if __name__ == "__main__":
    main()
