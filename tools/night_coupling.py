#!/usr/bin/env python3
"""Shared parts of the measurement "how heat reaches the ground under stable air" (docs/plans/night-coupling-plan.md):
the state of a restart on the grid, the surface-exchange laws, gray downward longwave, the ground balance with frozen air.
Read-only; no model run. Used by night_coupling_{gray,earth}.py.

Laws (coefficients for heat C_H and momentum C_D at the lowest level):
- louis: the model's, crates/toyclim-core/src/physics/surface_flux.rs (Louis 1979, separate z0m and z0h);
- fhz:   Frierson, Held & Zurita-Gotor (2006) eqs. 12-14, C_N (1 - Ri)^2 for 0 < Ri < 1, 0 above, C_N for Ri < 0;
         C_N here with the model's own two roughness lengths, so that only the stability function differs.
"""
import json
import os

import numpy as np

SB = 5.670374419e-8
KARMAN = 0.4


def solar_hours(t, lon_deg, meta):
    """Local mean solar time [h, counted on, not wrapped] at model time t [s]: the run's own solar day (meta.json, calendar.solar_day), not 86400 s,
    and its sub-stellar longitude at t = 0. The equation of time (up to 0.27 h on Earth) is left out, as in the stations' clock time."""
    day, sub0 = float(meta["calendar"]["solar_day"]), float(meta["config"]["orbit"]["substellar_lon"])
    lon = (np.asarray(lon_deg, float) + 180) % 360 - 180
    return np.asarray(t, float) * 24.0 / day + lon / 15.0 + 12.0 - (((sub0 + 180) % 360 - 180) / 15.0) % 24


def pbar(m, lmax, mu):
    """Normalised associated Legendre functions, [l-m][mu] (spectral/legendre.rs)."""
    eps = lambda l: np.sqrt((l * l - m * m) / (4.0 * l * l - 1.0))
    out = np.zeros((lmax + 1 - m, mu.size))
    p = np.full(mu.size, np.sqrt(0.5))
    for k in range(1, m + 1):
        p = p * np.sqrt((2 * k + 1) / (2 * k)) * np.sqrt(1 - mu ** 2)
    out[0] = p
    if lmax > m:
        out[1] = np.sqrt(2 * m + 3.0) * mu * p
    for l in range(m + 2, lmax + 1):
        out[l - m] = (mu * out[l - m - 1] - eps(l - 1) * out[l - m - 2]) / eps(l)
    return out


class State:
    """Instantaneous state of a restart: t, u, v, q [lev][lat][lon], ps, ts, ustar."""

    def __init__(self, run, level="curr"):
        self.meta = json.load(open(os.path.join(run, "meta.json")))
        g, pl = self.meta["grid"], self.meta["planet"]
        self.lat, self.lon, self.w = (np.asarray(g[k]) for k in ("lat", "lon", "weights"))
        self.sig = np.asarray(self.meta["sigma"])
        self.half = np.asarray(self.meta["config"]["sigma_half"] or half_levels(self.sig))
        self.g, self.cp, self.rd, self.a = pl["gravity"], pl["cp"], pl["gas_constant"], pl["radius"]
        self.r = os.path.join(run, "restart")
        M, L = self.meta["truncation"], self.sig.size
        mu = np.sin(self.lat)
        P = [pbar(m, M + 1, mu) for m in range(M + 1)]
        ex = np.exp(1j * np.outer(np.arange(M + 1), self.lon))
        eps = lambda l, m: np.sqrt((l * l - m * m) / (4.0 * l * l - 1.0)) if l > 0 else 0.0
        H = []
        for m in range(M + 1):
            h = np.zeros((M + 1 - m, mu.size))
            for l in range(m, M + 1):
                h[l - m] = -l * eps(l + 1, m) * P[m][l - m + 1]
                if l > m:
                    h[l - m] += (l + 1) * eps(l, m) * P[m][l - m - 1]
            H.append(h)
        off = np.cumsum([0] + [M + 1 - m for m in range(M + 1)])
        ls = np.concatenate([np.arange(m, M + 1) for m in range(M + 1)])
        ms = np.concatenate([np.full(M + 1 - m, m) for m in range(M + 1)])
        inv = np.where(ls > 0, -self.a ** 2 / np.maximum(ls * (ls + 1.0), 1), 0.0)
        c = lambda n: np.load(os.path.join(self.r, n + ".npy")) @ np.array([1, 1j])

        def syn(s, T):
            F = np.array([s[off[m]:off[m + 1]] @ T[m][:M + 1 - m] for m in range(M + 1)])
            F[1:] *= 2
            return (F.T @ ex).real

        self.shape = (self.lat.size, self.lon.size)
        grid = lambda n: np.load(os.path.join(self.r, n + ".npy")).reshape(self.shape)
        self.ps = np.exp(syn(c(level + "_lnps"), P))
        t_ref = pl.get("t_ref", 300.0)
        cos = np.cos(self.lat)[:, None]
        self.t, self.u, self.v, self.q = (np.zeros((L,) + self.shape) for _ in range(4))
        for k in range(L):
            self.t[k] = t_ref + syn(c(f"{level}_tmp_{k:03d}"), P)
            psi, chi = c(f"{level}_vor_{k:03d}") * inv, c(f"{level}_div_{k:03d}") * inv
            self.u[k] = (syn(1j * ms * chi, P) - syn(psi, H)) / self.a / cos
            self.v[k] = (syn(1j * ms * psi, P) + syn(chi, H)) / self.a / cos
            self.q[k] = grid(f"{level}_gtracer0_{k:03d}")
        self.ts, self.ustar = grid("grid_t_ml"), grid("grid_ustar")


def half_levels(full):
    from mse_flux import half_levels as h
    return h(list(full))


def qsat_liquid(t, p, rd=287.04):
    e = 610.78 * np.exp(-2.5e6 / 461.5 * (1 / t - 1 / 273.16))
    return rd / 461.5 * e / p


def lowest(t, q, ps, sig, rd, g):
    """Height and density at the lowest level."""
    tv = t * (1 + 0.608 * q)
    return rd * tv / g * np.log(1 / sig), sig * ps / (rd * tv), tv


def richardson(t, q, u, v, ts, qs, ps, sig, rd, cp, g, gust=1.0):
    za, rho, tv = lowest(t, q, ps, sig, rd, g)
    wind = np.sqrt(u ** 2 + v ** 2 + gust ** 2)
    sa, ss = cp * tv + g * za, cp * ts * (1 + 0.608 * qs)
    return g * za * (sa - ss) / (ss * wind ** 2), za, rho, wind


def louis_f(ri, cn, zz, cstar):
    r = np.minimum(ri, 0)
    un = 1 - 9.4 * r / (1 + cstar * cn * 9.4 * np.sqrt(zz) * np.sqrt(-r))
    return np.where(ri < 0, un, (1 + 4.7 * np.maximum(ri, 0)) ** -2.0)


def coefficients(law, za, z0m, z0h, ri):
    """(C_D, C_H)"""
    lm, lh = np.log(za / z0m), np.log(za / z0h)
    cm, ch = (KARMAN / lm) ** 2, KARMAN ** 2 / (lm * lh)
    if law == "louis":
        return cm * louis_f(ri, cm, za / z0m, 7.4), ch * louis_f(ri, cm, za / z0m, 5.3)
    if law == "fhz":
        f = np.where(ri < 0, 1.0, np.clip(1 - ri, 0, 1) ** 2)
        return cm * f, ch * f
    raise ValueError(law)


def frozen_air_ts(t, q, u, v, ps, sig, rlds, other, z0m, z0h, rd, cp, g, law, hold_c=None):
    """T_s that solves rlds + other - sigma T_s^4 + rho cp C_H |V| (theta-like difference) = 0 with the air frozen.
    `other` = every further term (positive warms: sunlight, latent, ground), held. law: louis, fhz, none, infinite."""
    za, rho, tv = lowest(t, q, ps, sig, rd, g)
    wind = np.sqrt(u ** 2 + v ** 2 + 1.0)
    top = t + g * za / cp
    if law == "infinite":
        return top
    if law == "none":
        return np.maximum(rlds + other, 1.0) ** 0.25 / SB ** 0.25

    def f(ts):
        ri = g * za * (cp * tv + g * za - cp * ts * (1 + 0.608 * q)) / (cp * ts * (1 + 0.608 * q) * wind ** 2)
        c = coefficients(law, za, z0m, z0h, ri)[1] if hold_c is None else hold_c
        return rlds + other - SB * ts ** 4 + rho * cp * c * wind * (top - ts)

    # the warmest root is followed from above (the balance can have more than one under very stable air); f < 0 above it
    lo, hi = np.full_like(top, 100.0), np.maximum(top, (np.maximum(rlds + other, 1.0) / SB) ** 0.25) + 0.5
    x = hi.copy()
    done = np.zeros(x.shape, bool)
    prev = x.copy()
    for _ in range(1500):
        neg = f(x) < 0
        new = np.where(neg & ~done, x - 0.1, x)
        done |= ~neg
        prev = np.where(done, prev, x)
        x = new
        if done.all():
            break
    lo, hi = x, prev
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        pos = f(mid) >= 0
        lo, hi = np.where(pos, mid, lo), np.where(pos, hi, mid)
    return 0.5 * (lo + hi)


def tau_ms10(half, ps, w):
    """Merlis & Schneider (2010) eqs. 2.2-2.3: tau0 = W g/p1, p1 = 980 Pa, tau1 = 1.2, p0 = 1e5 Pa."""
    x = half[:, None, None] * ps / 1e5
    return 1.2 * x + w * 9.80616 / 980.0 * x ** 4


def rlds_gray(t, tau):
    """Downward longwave at the ground, dD/dtau = B - D, isothermal layers."""
    d = np.zeros(t.shape[1:])
    for k in range(t.shape[0]):
        tr = np.exp(-(tau[k + 1] - tau[k]))
        d = d * tr + SB * t[k] ** 4 * (1 - tr)
    return d


def wmean(x, w):
    return float((x * w).sum() / w.sum())


def wquant(x, w, p):
    i = np.argsort(x, axis=None)
    c = np.cumsum(w.ravel()[i])
    return [float(x.ravel()[i][np.searchsorted(c, q * c[-1])]) for q in p]
