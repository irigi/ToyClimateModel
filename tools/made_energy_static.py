#!/usr/bin/env python3
"""ESTIMATE of the energy the temperature smoothing makes over mountains alone (docs/plans/investigation-dry-planet.md, section H). Reads only.

    python tools/made_energy_static.py RUN [HEIGHTMAP.npy FACTOR ...]

The zonal-mean T(latitude, pressure) of RUN's last state is laid over a surface pressure, so there is no weather and no contrast of land and sea; then one
smoothing step as in tools/made_energy_restart.py, in both forms of `[diffusion] temperature`. Surface pressure: RUN's own, or from the height map (row 0 = north,
first column = 180 W, sea = 0, times FACTOR) with 6.5 K/km below. Below the lowest pressure of a latitude T follows the reference shape. W m-2, + = made."""
import json
import pathlib
import sys

import numpy as np

import made_energy_restart as q


def heights(T, mu, nlon, path, factor, keep):
    """Box means of the land height, smoothed as the model does (surface/geography.rs): factor `keep` at the truncation."""
    h = np.load(path).astype(float).clip(0) * factor
    assert h.shape[0] >= 2 * len(mu) and h.shape[1] >= 2 * nlon, "height map too coarse for this grid"
    la = np.linspace(90, -90, 2 * h.shape[0] + 1)[1::2]
    lon = (np.arange(h.shape[1]) + 0.5) * 360 / h.shape[1] - 180
    cell = np.rint(lon % 360 / 360 * nlon).astype(int) % nlon
    lat, half = np.degrees(np.arcsin(mu)), 90 / len(mu)
    rows = [np.bincount(cell, h[np.abs(la - x) <= half].mean(0)) / np.bincount(cell) for x in lat]
    return T.syn(T.ana(np.array(rows)) * keep ** ((T.l * (T.l + 1) / (T.M * (T.M + 1))) ** 2))


def go(run, path=None, factor=1.0):
    run = pathlib.Path(run)
    j = json.loads((run / "meta.json").read_text())
    p, d, M = j["planet"], j["config"]["diffusion"], j["truncation"]
    dt = json.loads((run / "run_health.json").read_text())["dt"]
    mu, sig, nlon = np.sin(np.array(j["grid"]["lat"])), np.array(j["sigma"]), len(j["grid"]["lon"])
    T = q.Trans(M, mu, np.array(j["grid"]["weights"]), nlon)
    z = lambda n: (lambda x: x if np.iscomplexobj(x) else x[::2] + 1j * x[1::2])(np.load(run / f"restart/curr_{n}.npy").ravel())
    t = T.syn(np.array([z(f"tmp_{k:03d}") for k in range(len(sig))])) + p["t_ref"]
    ps = np.exp(T.syn(z("lnps")))
    lp = np.log(sig * 1.05 * max(p["p0"], ps.max()))
    prof = []
    for a in range(len(mu)):
        v = np.array([np.interp(lp, np.log(sig * ps[a, b]), t[:, a, b], right=np.nan) for b in range(nlon)])
        k = np.where(np.isfinite(v).any(0))[0][-1]
        x = np.nanmean(v[:, : k + 1], 0)
        prof.append(np.concatenate([x, x[-1] * np.exp(q.REF[2] * (lp[k + 1:] - lp[k]))]))
    prof = np.array(prof)
    if path:
        h = heights(T, mu, nlon, path, factor, (j["config"].get("surface") or {}).get("orography_filter", 0.1))
        ps = p["p0"] * (1 - 0.0065 * h / prof[:, -1:]).clip(0.2) ** (p["gravity"] / p["gas_constant"] / 0.0065)
    ps = np.exp(T.syn(T.ana(np.log(ps))))
    x = np.array([[np.interp(np.log(sig * ps[a, b]), lp, prof[a]) for b in range(nlon)] for a in range(len(mu))]).transpose(2, 0, 1)
    e = [0.0]
    for s in sig:
        e.append(2 * s - e[-1])
    D = np.where(T.l > 0, 1 / (1 + 2 * dt / d["tau"] * (T.l * (T.l + 1) / (M * (M + 1))) ** d["order"]), 1.0)
    t0, pr, ex, tt = q.REF
    R = T.ana(np.maximum(t0 * (sig[:, None, None] * ps / pr) ** ex, tt))
    X = T.ana(x)
    out = [p["cp"] / p["gravity"] / (2 * dt) * (np.diff(e) * T.mean(ps * T.syn((1 - D) * (r - X)))).sum() for r in (R, 0)]
    print(f"{'/'.join(run.parts[-2:]):30s} {'heights x %g' % factor if path else 'own p_s':14s} pressure form {out[0]:+.3f}, sigma form {out[1]:+.3f}; lowest p_s {ps.min() / 100:.0f} hPa")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        go(sys.argv[1])
    for f in sys.argv[3:]:
        go(sys.argv[1], sys.argv[2], float(f))
