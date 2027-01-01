#!/usr/bin/env python3
"""Read-only summary of the gray exoplanet benchmark runs (guide docs/plans/guides/exoplanet-benchmarks.md,
items 1, 2 and 9), from a run's online climatology (window: climatology start to the end).

Definitions (the scouting record, docs/scouting/p7_scouting_2026-12-13.md, "How the numbers were made"):
- global T_s: area mean of `mean_ts` (Gaussian weights);
- equator − pole, rows: zonal-mean T_s of the two rows next to the equator minus that of the two outermost rows
  (both hemispheres averaged); bands: |φ| < 10° minus |φ| > 70° (area means);
- jets: local maxima over latitude of the hemisphere-averaged zonal-mean u on the level nearest σ = 0.2, above 5 m/s;
- Hadley edge: the mean meridional mass streamfunction ψ = 2π a cos φ (p_s / g) ∫₀^σ [v] dσ' on the level nearest
  σ = 0.5; the first zero crossing poleward of the tropical extremum, both hemispheres averaged;
- tidally locked (--locked LON0): day = cos φ cos(λ − λ0) > 0; day / night area means, night minimum, equatorial u
  (largest |[u]| over levels on the two equator rows, signed), latitude of the largest zonal-mean precipitation.

Usage: tools/gray_bench.py RUN [RUN ...] [--locked 270]
"""
import argparse
import json
import os

import numpy as np
import planet_gate

G = 9.80616


def grid(run):
    meta = json.load(open(os.path.join(run, "meta.json")))
    g = meta["grid"]
    lat = np.asarray(g["lat"])
    lon = np.asarray(g["lon"]) if "lon" in g else None
    w = np.asarray(g["weights"]) if "weights" in g else None
    if w is None:
        mu, w = np.polynomial.legendre.leggauss(len(lat))
        w = w[np.argsort(-mu)]
    return meta, lat, lon, w, np.asarray(meta["sigma"])


def amean(f, w, mask=None):
    ww = np.broadcast_to(w[:, None], f.shape).astype(float)
    if mask is not None:
        ww = ww * mask
    return float((f * ww).sum() / ww.sum())


def summary(run, locked=None):
    meta, lat, lon, w, sigma = grid(run)
    c = os.path.join(run, "climatology")
    ts = np.load(os.path.join(c, "mean_ts.npy"))
    nlat, nlon = ts.shape
    if lon is None:
        lon = np.arange(nlon) * 2 * np.pi / nlon
    phi = np.degrees(lat)
    out = {"run": os.path.basename(run.rstrip("/")), "global_ts": amean(ts, w)}
    z = ts.mean(1)
    out["eq_pole_rows"] = 0.5 * (z[nlat // 2 - 1] + z[nlat // 2]) - 0.5 * (z[0] + z[-1])
    band = lambda m: amean(ts, w, np.broadcast_to(m[:, None], ts.shape))
    out["eq_pole_bands"] = band(np.abs(phi) < 10) - band(np.abs(phi) > 70)
    out["eq_ts"] = band(np.abs(phi) < 10)
    u = np.load(os.path.join(c, "zonal_u.npy"))
    k = int(np.argmin(np.abs(sigma - 0.2)))
    uh = 0.5 * (u[k] + u[k][::-1])[: nlat // 2]
    jets = [
        (float(phi[j]), float(uh[j]))
        for j in range(nlat // 2)
        if uh[j] > 5 and (j == 0 or uh[j] >= uh[j - 1]) and (j == nlat // 2 - 1 or uh[j] >= uh[j + 1])
    ]
    out["jets_sigma"] = float(sigma[k])
    out["jets"] = jets
    v = np.load(os.path.join(c, "zonal_v.npy"))
    ps = np.load(os.path.join(c, "zonal_ps.npy")).reshape(-1)
    a = meta["planet"]["radius"]
    g = meta["planet"].get("gravity", G)
    dsig = np.diff(np.concatenate([[0.0], 0.5 * (sigma[1:] + sigma[:-1]), [1.0]]))
    psi = 2 * np.pi * a * np.cos(lat)[None, :] * ps[None, :] / g * np.cumsum(v * dsig[:, None], axis=0)
    k5 = int(np.argmin(np.abs(sigma - 0.5)))
    edges = []
    for hemi in (slice(nlat // 2, nlat), slice(nlat // 2 - 1, None, -1)):  # S then N, from the equator out
        p = psi[k5][hemi]
        f = np.abs(phi[hemi])
        j0 = int(np.argmax(np.abs(p[: max(2, len(p) // 2)])))
        s0 = np.sign(p[j0])
        for j in range(j0, len(p) - 1):
            if np.sign(p[j + 1]) != s0:
                edges.append(f[j] + (f[j + 1] - f[j]) * p[j] / (p[j] - p[j + 1]))
                break
    out["hadley_edge"] = float(np.mean(edges)) if edges else float("nan")
    out["psi_max_1e10"] = float(np.abs(psi[k5]).max() / 1e10)
    if locked is not None:
        L = np.radians(locked)
        day = (np.cos(lat)[:, None] * np.cos(lon[None, :] - L)) > 0
        out["day_ts"] = amean(ts, w, day)
        out["night_ts"] = amean(ts, w, ~day)
        out["night_min"] = float(ts[~day].min())
        ue = u[:, nlat // 2 - 1 : nlat // 2 + 1].mean(1)
        out["eq_u"] = float(ue[np.argmax(np.abs(ue))])
        pr = np.load(os.path.join(c, "mean_precip.npy"))
        zp = pr.mean(1) * 86400.0
        out["precip_max_lat"] = float(phi[np.argmax(zp)])
        out["precip_max_mm_day"] = float(zp.max())
        out["ts_max"] = float(ts.max())
        jm, im = np.unravel_index(np.argmax(ts), ts.shape)
        out["ts_max_at"] = (float(phi[jm]), float(np.degrees(lon[im])))
    h = json.load(open(os.path.join(run, "run_health.json")))
    out["courant_max"] = h["courant_max"]["value"]
    tr = h.get("tested_range", {})
    if tr.get("global_ts_min"):
        out["global_ts_steps"] = (tr["global_ts_min"]["value"], tr["global_ts_max"]["value"])
    return out


def rounded(x):
    if isinstance(x, dict):
        return {k: rounded(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rounded(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return round(float(x), 3)
    return x


def main():
    planet_gate.argv()
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--locked", type=float, default=None, help="substellar longitude [deg]")
    args = ap.parse_args()
    for r in args.runs:
        s = summary(r, args.locked)
        print(json.dumps(rounded(s)))


if __name__ == "__main__":
    main()
