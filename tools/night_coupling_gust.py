#!/usr/bin/env python3
"""Gustiness for run R3 of the night measurement (docs/plans/night-coupling-plan.md): the value with which the model's own law (Louis)
gives, in a saved end state, the exchange that Frierson et al. (2006) give with gustiness 1 m/s; and the frozen-air change of T_s for a
given value. Chosen from the exchange, not from a temperature.   usage: night_coupling_gust.py RUN [GUST ...]"""
import sys

import numpy as np

import night_coupling as nc
from night_coupling_gray import Z0H, Z0M, regions


def main(run, gusts):
    s = nc.State(run)
    t, q, u, v = s.t[-1], s.q[-1], s.u[-1], s.v[-1]
    dp = np.diff(s.half)[:, None, None] * s.ps
    rl = nc.rlds_gray(s.t, nc.tau_ms10(s.half, s.ps, (s.q * dp).sum(0) / s.g))
    qs = nc.qsat_liquid(s.ts, s.ps)

    def cond(law, w):
        ri, za, rho, wind = nc.richardson(t, q, u, v, s.ts, qs, s.ps, s.sig[-1], s.rd, s.cp, s.g, w)
        return rho * s.cp * nc.coefficients(law, za, Z0M, Z0H, ri)[1] * wind, ri

    ts0 = lambda law, w: nc.frozen_air_ts(t, q, np.sqrt(u ** 2 + v ** 2 + w ** 2 - 1), 0 * u, s.ps, s.sig[-1], rl, 0.0, Z0M, Z0H, s.rd, s.cp, s.g, law)
    f, ri = cond("fhz", 1.0)
    base = cond("louis", 1.0)[0]
    a, b = ts0("louis", 1.0), ts0("fhz", 1.0)
    print(run)
    for k, w in regions(s, True).items():
        w = w * (ri > 0)
        grid = np.arange(1, 12.01, 0.1)
        y = np.array([nc.wmean(cond("louis", x)[0], w) for x in grid])
        g = np.interp(nc.wmean(f, w), y, grid)
        out = f"  {k:24s} stable cells: rho cp C_H V louis {nc.wmean(base, w):6.2f}, frierson {nc.wmean(f, w):6.2f}; equal at gustiness {g:4.1f}; frozen dT_s: frierson {nc.wmean(b - a, w):+.2f}"
        for x in gusts:
            out += f", gust {x:g}: {nc.wmean(ts0('louis', x) - a, w):+.2f} (exchange {nc.wmean(cond('louis', x)[0], w):.2f})"
        print(out)


if __name__ == "__main__":
    main(sys.argv[1], [float(x) for x in sys.argv[2:]])
