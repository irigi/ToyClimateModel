#!/usr/bin/env python3
"""How stable is the model's time stepping over the columns of a saved state? Linear, offline, no model run.

    python tools/semi_implicit_stability.py RESTART_DIR [--dt 1200 600] [--t-ref 300 400] [--lat 45] [--stride 2]

Everything else (levels, radius, gas, step, smoothing, filter) is read from the state. Without a folder: the self-test only.

A resting, non-rotating atmosphere with the horizontally uniform temperature T(sigma) is disturbed by one spherical harmonic.
The discrete equations are the model's (crates/toyclim-core/src/primitive: vertical.rs, tendencies.rs, implicit.rs): gravity
waves about the isothermal reference t_ref are stepped semi-implicitly, the rest (true profile less reference, vertical
advection by centred differences) by leapfrog, with the Robert-Asselin-Williams filter (nu 0.1, alpha 0.53) and the implicit
del^8 smoothing. Printed per step length and reference: the largest growth factor per step over the columns (at total wavenumbers
10, 14, 17, 20) with its place, the share of columns above 1.01, and the same column's growth over all wavenumbers.
Idea: Simmons, Hoskins & Burridge (1978), not to be had; used as described by Benard (arXiv:physics/0311124, sections 1-2):
a reference far from the true profile can make the scheme grow, and a warm isothermal reference is the more robust choice.
Left out: wind, rotation, slopes of temperature, physics. A growth of a few 0.001 that a shorter step doesn't remove is a real
one (an overturning column), not the scheme's.
"""
import argparse
import json
import pathlib

import numpy as np

HALF = np.array([0.0, 0.004895209, 0.009882418, 0.01805201, 0.02983724, 0.04462334, 0.06160587, 0.07851243, 0.0923658, 0.10866359,
                 0.12783708, 0.15039371, 0.17693043, 0.20814944, 0.24487709, 0.28808522, 0.33891731, 0.39871865, 0.4690718,
                 0.55183871, 0.64920969, 0.74438289, 0.83102123, 0.90330029, 0.95599746, 0.9851122, 1.0])


def operator(tbar, r, kappa, half=HALF, reference=False):
    """d/dt of (div, T, ln ps) for a wave with -Laplacian = 1; tbar one value per level."""
    n, ds = len(half) - 1, np.diff(half)
    ln = np.zeros(n)
    ln[1:] = np.log(half[2:] / half[1:-1])
    al = np.ones(n) * np.log(2.0)
    al[1:] = 1 - half[1:-1] / ds[1:] * ln[1:]
    g = np.triu(np.tile(r * ln, (n, 1)), 1) + np.diag(r * al)
    tau = kappa * np.asarray(tbar)[:, None] * (np.tril(np.outer(ln / ds, ds), -1) + np.diag(al))
    if not reference:
        # sigma-dot at the lower half level k: minus the divergence above plus sigma times all of it
        sd = np.array([-1.0 * (np.arange(n) <= k) * ds + half[k + 1] * ds for k in range(n)])
        for k in range(n):
            if k < n - 1:
                tau[k] += sd[k] * (tbar[k + 1] - tbar[k]) / (2 * ds[k])
            if k > 0:
                tau[k] += sd[k - 1] * (tbar[k] - tbar[k - 1]) / (2 * ds[k])
    lam_part = np.zeros((2 * n + 1, 2 * n + 1))
    lam_part[:n, n:2 * n] = g
    lam_part[:n, 2 * n] = r * np.asarray(tbar)
    rest = np.zeros_like(lam_part)
    rest[n:2 * n, :n] = -tau
    rest[2 * n, :n] = -ds
    return lam_part, rest


def growth(tbar, dt, t_ref=300.0, r=296.8, cp=1039.7, radius=6.371e6, trunc=21, tau_diff=8640.0, nu=0.1, alpha=0.53, vector=False,
           half=HALF, ells=None):
    """Largest growth factor per step, its total wavenumber (and the temperature part of the growing mode)."""
    n = len(tbar)
    a, b = operator(np.asarray(tbar, float), r, r / cp, half)
    am, bm = operator(np.full(n, t_ref), r, r / cp, half, reference=True)
    best = (0.0, 0, None)
    eye, m = np.eye(2 * n + 1), 2 * n + 1
    for ell in ells or range(1, trunc + 1):
        lam = ell * (ell + 1) / radius**2
        full, ref = lam * a + b, lam * am + bm
        damp = np.ones(m)
        damp[:2 * n] = 1 / (1 + 2 * dt / tau_diff * (ell * (ell + 1) / (trunc * (trunc + 1))) ** 4)
        inv = damp[:, None] * np.linalg.inv(eye - dt * ref)
        p0, pm = inv @ (2 * dt * (full - ref)), inv @ (eye + dt * ref)
        # filter: d = nu/2 (x- - 2 x0 + x+); x0 += alpha d; x+ -= (1 - alpha) d
        h, k = 0.5 * nu * alpha, 0.5 * nu * (1 - alpha)
        x0 = np.hstack([(1 - 2 * h) * eye + h * p0, h * eye + h * pm])
        xp = np.hstack([(1 - k) * p0 + 2 * k * eye, (1 - k) * pm - k * eye])
        val, vec = np.linalg.eig(np.vstack([xp, x0]))
        i = int(np.argmax(abs(val)))
        if abs(val[i]) > best[0]:
            best = (float(abs(val[i])), ell, (val[i], vec[n:2 * n, i]))
    return best if vector else best[:2]


def self_test():
    # the reference atmosphere itself is stable; the wave speeds of the reference are those of an isothermal atmosphere
    assert growth(np.full(26, 300.0), 1200.0)[0] <= 1.0 + 1e-6
    assert growth(np.full(26, 250.0), 1200.0)[0] <= 1.0 + 1e-6
    # an isothermal profile: the full operator equals the reference operator
    a, b = operator(np.full(26, 300.0), 296.8, 0.2855)
    am, bm = operator(np.full(26, 300.0), 296.8, 0.2855, reference=True)
    assert np.allclose(a, am) and np.allclose(b, bm)


def temperature(folder, trunc, t_ref, nlat=32, nlon=64):
    """T on the grid [lev, lat, lon] and the latitudes, from the spectral coefficients (order m, then l; mean = first / sqrt 2)."""
    mu = np.polynomial.legendre.leggauss(nlat)[0][::-1]
    p, s = {(0, 0): np.full(nlat, 0.5**0.5)}, np.sqrt(1 - mu * mu)
    e = lambda l, m: np.sqrt((l * l - m * m) / (4 * l * l - 1.0))
    for m in range(trunc + 1):
        if m:
            p[m, m] = np.sqrt((2 * m + 1) / (2 * m)) * s * p[m - 1, m - 1]
        if m < trunc:
            p[m + 1, m] = np.sqrt(2 * m + 3) * mu * p[m, m]
        for l in range(m + 2, trunc + 1):
            p[l, m] = (mu * p[l - 1, m] - e(l - 1, m) * p[l - 2, m]) / e(l, m)
    lon, out = 2 * np.pi * np.arange(nlon) / nlon, []
    for f in sorted(folder.glob("curr_tmp_*.npy")):
        x = np.load(f)
        c, n, g = x[:, 0] + 1j * x[:, 1], 0, np.full((nlat, nlon), float(t_ref))
        for m in range(trunc + 1):
            a = sum(c[n + l - m] * p[l, m] for l in range(m, trunc + 1))
            n += trunc + 1 - m
            g += (1 if m == 0 else 2) * np.real(np.outer(a, np.exp(1j * m * lon)))
        out.append(g)
    return np.array(out), np.degrees(np.arcsin(mu))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("restart", nargs="?", type=pathlib.Path)
    ap.add_argument("--dt", type=float, nargs="+", help="step lengths [s] (default: the state's)")
    ap.add_argument("--t-ref", type=float, nargs="+", help="reference temperatures [K] (default: the state's)")
    ap.add_argument("--lat", type=float, default=45.0, help="columns up to this latitude")
    ap.add_argument("--stride", type=int, default=2, help="every n-th longitude")
    a = ap.parse_args()
    self_test()
    print("self-test passed")
    if a.restart is None:
        return
    c = json.loads((a.restart / "restart.json").read_text())["config"]
    pl, diff = c["planet"], c["diffusion"]
    if c["truncation"] != 21 or diff["order"] != 4 or pl.get("preset", "earth") != "earth":
        raise SystemExit("written for T21, del^8 smoothing and the Earth preset")
    own_ref = pl["t_ref"] or 300.0
    kw = {"r": pl["gas_constant"] or 287.04, "cp": pl["cp"] or 1004.64, "radius": pl["radius"] or 6.371e6, "tau_diff": diff["tau"],
          "half": np.array(c["sigma_half"])}
    f = c.get("time_filter") or {}
    kw |= {k: f[k] for k in ("nu", "alpha") if k in f}
    t, lat = temperature(a.restart, 21, own_ref)
    rows, cols = [j for j in range(32) if abs(lat[j]) <= a.lat], range(0, 64, a.stride)
    print(f"{a.restart}: own step {c['dt']:.0f} s, own reference {own_ref:.0f} K, radius {kw['radius']:.4g} m")
    for dt in a.dt or [c["dt"]]:
        for ref in a.t_ref or [own_ref]:
            g = np.array([[growth(t[:, j, i], dt, t_ref=ref, ells=(10, 14, 17, 20), **kw)[0] for i in cols] for j in rows])
            y, x = np.unravel_index(g.argmax(), g.shape)
            allk = growth(t[:, rows[y], cols[x]], dt, t_ref=ref, **kw)
            print(f"dt {dt:5.0f} s, reference {ref:.0f} K: largest {g.max():.3f} at {lat[rows[y]]:.0f} N {cols[x] * 5.625:.0f} E "
                  f"(all wavenumbers {allk[0]:.3f}, l = {allk[1]}); above 1.01: {100 * (g > 1.01).mean():.1f} % of {g.size} columns", flush=True)


if __name__ == "__main__":
    main()
