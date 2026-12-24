#!/usr/bin/env python3
"""Steady cold night over snow with the model's Louis law: skin temperature against wind for several roughness lengths, air held, no
heat from the ground. Also looks for two steady states at one wind. For docs/plans/snow-smooth-option.md, section 3.

    .venv/bin/python tools/snow_cold_night.py        (needs the gate run's meta.json, see bare_ground_roughness.RUN)
"""
import json
import pathlib

import numpy as np

import night_coupling as nc
from bare_ground_roughness import RUN
from snow_roughness import Snow

CASES = ((270.0, 220.0, 1e5), (250.0, 170.0, 1e5), (250.0, 140.0, 1e5), (220.0, 85.0, 7e4), (220.0, 60.0, 7e4))  # air K, longwave down W/m2, Pa


def steady(law, ta, down, ps, wind, z0, step=0.01):
    """Skin temperatures minus the air's (both as dry static) at which emission balances longwave down and sensible heat."""
    th = ta + law.g * 55 / law.cp
    t = np.arange(140.0, ta + 3, step)
    full = lambda x: np.full(t.size, float(x))
    h, _, ri = law.both(t, full(th), full(1e-5), full(wind), full(ps), z0, 0 * t)[:3]
    f = nc.SB * t**4 - down + h
    k = np.flatnonzero(f[:-1] * f[1:] <= 0)
    return [(t[i] - th, -h[i], ri[i]) for i in k], (down / nc.SB) ** 0.25 - th


def main():
    law = Snow(json.loads((pathlib.Path(RUN) / "meta.json").read_text()))
    for ta, down, ps in CASES:
        print(f"\nair {ta:.0f} K, longwave down {down:.0f} W/m2: skin - air [K] (heat drawn from the air [W/m2])")
        for wind in (1, 3, 5, 8, 12):
            cells = []
            for z0 in (0.1, 0.01, 0.001):
                s, limit = steady(law, ta, down, ps, wind, z0)
                cells.append(f"{1000 * z0:3.0f} mm {s[0][0]:+6.1f} ({s[0][1]:2.0f})")
            print(f"  {wind:2d} m/s: " + "; ".join(cells) + f"; radiation alone {limit:+.1f}")
        for z0 in (0.1, 0.001):
            w = np.arange(0.5, 20, 0.25)
            s = [steady(law, ta, down, ps, x, z0)[0] for x in w]
            d = np.abs(np.diff([x[0][0] for x in s]))
            print(f"  {1000 * z0:3.0f} mm: winds with more than one steady state: {sum(len(x) > 1 for x in s)} of {w.size}; steepest at {w[d.argmax()]:.2f} m/s, {d.max():.1f} K per 0.25 m/s")


if __name__ == "__main__":
    main()
