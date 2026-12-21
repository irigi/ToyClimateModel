#!/usr/bin/env python3
"""PV: which input decides the vegetated fraction where the reference has desert (owner ruling after the T21
trial, 2026-12-19, point 4: "the Sahara as grass: rain too high, or the vegetated-fraction rule"). Evidence only.

On the reference's desert cells (Ramankutty & Foley 1999 class 14, `potveg_class.npy` == 3) inside a box, v* of
Bathiany et al. (2012) eq. (1) (the model's rule, crates/toyclim-core/src/surface/vegetation/mod.rs) is evaluated four
ways from monthly climatologies: the model's P and T, observed P (GPCP, `pr.npy`) with the model's T, the model's P with
observed T (`tas.npy`), and both observed. GDD0 from the 12 monthly means, as the model does (12 parts per orbit).
If v* with observed P is below the desert line (0.2) the rain decides; if it stays above, the rule does.
Run: python3 tools/veg_desert_inputs.py RUN [--box S N W E] (degrees, W/E in 0-360).
"""
import argparse
import os

import numpy as np

ALPHA, BETA, GAMMA, GDD_MIN = 0.0011, 28.0, 1.7e-4, 900.0  # Bathiany et al. 2012 eq. (1), as in the model
NUM, OFF = 1.03, 0.03
DAYS = 365.25
V_DESERT = 0.2


def v_star(gdd0, p_mm):
    delta = gdd0 - GDD_MIN
    e = np.exp(GAMMA * delta)
    p1 = BETA * np.exp(0.5 * GAMMA * delta)
    p2 = p1 + e / np.sqrt(OFF * ALPHA)
    r = (p_mm - p1) / e
    d = np.clip(NUM / (1.0 + ALPHA * r * r) - OFF, 0.0, None)
    d = np.where(p_mm < p1, 1.0, np.where(p_mm > p2, 0.0, d))
    return 1.0 - d, p1, p2


def gdd(t_months):
    return DAYS * np.clip(t_months - 273.15, 0.0, None).mean(axis=0)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("run")
    a.add_argument("--trunc", type=int, default=21)
    a.add_argument("--box", type=float, nargs=4, default=[15.0, 32.0, 340.0, 40.0])
    o = a.parse_args()
    ref = f"reference/derived/t{o.trunc}"
    cls = np.load(f"{ref}/potveg_class.npy")
    p_obs = np.load(f"{ref}/pr.npy").astype(float) * DAYS          # mm/day -> mm/yr
    t_obs = np.load(f"{ref}/tas.npy").astype(float)
    c = os.path.join(o.run, "climatology")
    p_mod = np.load(f"{c}/monthly_precip.npy").astype(float).mean(axis=0) * 86400.0 * DAYS  # kg m-2 s-1 -> mm/yr
    t_mod = np.load(f"{c}/monthly_tas.npy").astype(float)
    nlat, nlon = cls.shape
    x, w = np.polynomial.legendre.leggauss(nlat)
    lat = np.degrees(np.arcsin(x[::-1]))
    lon = np.arange(nlon) * 360.0 / nlon
    s, n, wl, el = o.box
    inlon = (lon >= wl) | (lon <= el) if wl > el else (lon >= wl) & (lon <= el)
    box = ((lat >= s) & (lat <= n))[:, None] & inlon[None, :]
    m = box & (cls == 3)
    wt = (w[::-1][:, None] * np.ones(nlon))[m]
    g_mod, g_obs = gdd(t_mod)[m], gdd(t_obs)[m]
    pm, po = p_mod.mean(axis=0)[m] if p_mod.ndim == 3 else p_mod[m], p_obs.mean(axis=0)[m]
    print(f"{m.sum()} reference-desert cells in box lat {s}..{n}, lon {wl}..{el} (Gaussian weights)")
    mean = lambda a: float((a * wt).sum() / wt.sum())
    print(f"annual P mm/yr: model {mean(pm):.0f}, observed {mean(po):.0f}; GDD0 K d: model {mean(g_mod):.0f}, "
          f"observed {mean(g_obs):.0f}")
    rows = [("model P, model T", pm, g_mod), ("observed P, model T", po, g_mod),
            ("model P, observed T", pm, g_obs), ("observed P, observed T", po, g_obs)]
    for name, p, g in rows:
        v, p1, p2 = v_star(g, p)
        print(f"{name:24s} v* mean {mean(v):.3f}, cells with v* < {V_DESERT}: {100 * mean(v < V_DESERT):5.1f} % "
              f"(P1 {mean(p1):.0f}, P2 {mean(p2):.0f} mm/yr)")
    print("per cell: lat lon | P model obs | GDD0 model obs | v* (model P,T) (obs P, model T) (obs P,T)")
    for j, i in zip(*np.where(m)):
        vm = v_star(gdd(t_mod[:, j, i][:, None])[0], p_mod[j, i])[0]
        vo = v_star(gdd(t_mod[:, j, i][:, None])[0], p_obs[:, j, i].mean())[0]
        vb = v_star(gdd(t_obs[:, j, i][:, None])[0], p_obs[:, j, i].mean())[0]
        print(f"{lat[j]:6.1f} {lon[i]:6.1f} | {p_mod[j, i]:6.0f} {p_obs[:, j, i].mean():6.0f} | "
              f"{gdd(t_mod[:, j, i][:, None])[0]:6.0f} {gdd(t_obs[:, j, i][:, None])[0]:6.0f} | "
              f"{float(vm):.2f} {float(vo):.2f} {float(vb):.2f}")


if __name__ == "__main__":
    main()
