#!/usr/bin/env python3
"""Steady cold night over snow with the model's Louis law: skin temperature against wind for several roughness lengths, air held, no
heat from the ground. Also looks for two steady states at one wind. For docs/plans/snow-smooth-option.md, section 3.

    .venv/bin/python tools/snow_cold_night.py        (needs the gate run's meta.json, see bare_ground_roughness.RUN)
    ... --stable       A3 of the plan: the model's coefficients beside those of the IFS (Cy43r1 Part IV, eqs. 3.14-3.15, 3.22, 3.23)
    ... --column LOG   A4: LOG holds the lines "A4 ..." of the test wind_at_which_the_snow_comes_loose
"""
import argparse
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


def ifs(z, z0m, z0h, ri):
    """C_D and C_H of IFS Cy43r1 in stable air for a bulk Richardson number (zeta = z/L by bisection)."""
    a, b, c, d = 1.0, 2 / 3, 5.0, 0.35
    pm = lambda x: -b * (x - c / d) * np.exp(-d * x) - a * x - b * c / d
    ph = lambda x: -b * (x - c / d) * np.exp(-d * x) - (1 + 2 / 3 * a * x) ** 1.5 - b * c / d + 1

    def f(zeta):
        s = zeta / z
        m = np.log((z + z0m) / z0m) - pm((z + z0m) * s) + pm(z0m * s)
        h = np.log((z + z0m) / z0h) - ph((z + z0m) * s) + ph(z0h * s)
        return m, h

    lo, hi = 0.0, 1e4
    for _ in range(200):
        x = 0.5 * (lo + hi)
        m, h = f(x)
        lo, hi = (x, hi) if x * h / m**2 < ri else (lo, x)
    m, h = f(0.5 * (lo + hi))
    return nc.KARMAN**2 / m**2, nc.KARMAN**2 / (m * h)


def stable():
    print("A3: C_D / C_H in 1e-3 at 60 m, 1 / 0.1 mm, at the winter quartiles of Ri; model, IFS, model over IFS")
    for kind, rs in (("ice sheets", (0.054, 0.125, 0.390)), ("open snow", (0.039, 0.095, 0.300))):
        for ri in (0.0, *rs):
            m = [float(x) for x in nc.coefficients("louis", 60.0, 1e-3, 1e-4, np.array(ri))]
            i = ifs(60.0, 1e-3, 1e-4, ri)
            print(f"  {kind:10s} Ri {ri:.3f}: {1e3 * m[0]:.3f} / {1e3 * m[1]:.3f}; {1e3 * i[0]:.3f} / {1e3 * i[1]:.3f}; {m[0] / i[0]:.2f} / {m[1] / i[1]:.2f}")


def column(path, law):
    """The wind of the steepest change of the skin, beside van de Wiel et al. (2012), eq. 9, and Dome C, both brought to the level's height."""
    r = np.array([[float(x) for x in s.split()[1:]] for s in pathlib.Path(path).read_text().splitlines() if s.startswith("A4 ")])
    print("A4: winds at the lowest level [m/s]")
    for t in np.unique(r[:, 0]):
        for z0 in (100.0, 1.0):
            x = r[(r[:, 0] == t) & (r[:, 1] == z0)]
            x = x[np.argsort(x[:, 2])]
            d = np.diff(x[:, 3])
            k = int(d.argmax())
            air, down = x[k : k + 2, 4].mean(), x[k : k + 2, 6].mean()
            z = law.rd * air / law.g * np.log(1 / law.sig)
            loss = nc.SB * air**4 - down
            rho, m = 1e5 / (law.rd * air), z0 / 1000
            crit = (27 / 4 * 5 * law.g * loss / (air * nc.KARMAN**2 * rho * law.cp) * 40 * np.log(40 / m) ** 2) ** (1 / 3)
            up = lambda u, h: u * np.log(z / m) / np.log(h / m)
            print(f"  start {t:.0f} K, {z0:3.0f} mm: steepest at {x[k : k + 2, 2].mean():.2f} ({d[k]:+.1f} K per 0.5 m/s; air {air:.1f} K, net loss {loss:.0f} W/m2); "
                  f"van de Wiel 2012 {up(crit, 40):.1f} (at 40 m {crit:.1f}); Dome C {up(3, 10):.1f} to {up(7, 10):.1f}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--stable", action="store_true")
    p.add_argument("--column")
    a = p.parse_args()
    law = Snow(json.loads((pathlib.Path(RUN) / "meta.json").read_text()))
    if a.stable:
        return stable()
    if a.column:
        return column(a.column, law)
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
