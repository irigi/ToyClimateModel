#!/usr/bin/env python3
"""Self-test of tools/monsoon_shift.py: known answers, no saved run needed."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import monsoon_shift as ms  # first: it limits the threads
import numpy as np

import water_budget as wb


def main():
    bad = 0

    def check(name, ok):
        nonlocal bad
        bad += not ok
        print(("ok   " if ok else "FAIL ") + name)

    lat, lon, w = wb.grid()
    m = ms.box((10, 25, 70, 90), lat, lon)
    check("box: 5 rows, 8 columns", m.sum() == 40 and m.any(0).sum() == 8)
    check("box across Greenwich", ms.box((5, 15, -15, 20), lat, lon).any(0)[[0, 5, 125]].all() and not ms.box((5, 15, -15, 20), lat, lon).any(0)[60])
    # Gauss: a flow with known divergence, against the sum over the edges
    c = np.cos(np.radians(lat))[:, None]
    v = np.sin(np.radians(3 * lat))[:, None] * np.ones(128)
    u = np.sin(np.radians(2 * lon))[None] * c * np.ones((64, 1))
    area = w * 2 * np.pi * ms.A**2 / 128
    total, edges = -(ms.divergence(u, v, lat) * area)[m].sum(), sum(ms.inflow(u, v, m, lat).values())
    check(f"edges add up to the convergence ({edges / total:.3f})", abs(edges / total - 1) < 0.03)
    e = ms.inflow(np.ones((64, 128)), np.zeros((64, 128)), m, lat)
    check("eastward wind enters in the west and leaves in the east", e["west"] > 0 and abs(e["west"] + e["east"]) < 1e-6 * e["west"] and e["north"] == 0)
    e = ms.inflow(np.zeros((64, 128)), np.ones((64, 128)), m, lat)
    check("northward wind enters in the south", e["south"] > 0 > e["north"])
    wet = np.zeros((5, 8), bool)
    wet[0, 0] = wet[1, 1] = wet[4, 3:8] = wet[3, 7] = True
    check("areas touch by corners", sorted(ms.groups(wet)[0]) == [2, 6] and ms.groups(wet)[1][4, 4] == 6)
    rng = np.random.default_rng(1)
    x = rng.normal(0, 2, (4000, 7))
    sd = np.mean([ms.spread([a[:2].mean(), a[2:5].mean(), a[5], a[6]], [2, 3, 1, 1])[1] ** 2 for a in x]) ** 0.5
    check(f"spread of one year from means of several ({sd:.2f} for 2)", abs(sd - 2) < 0.08)
    check("rule: clear", ms.judge([10, 11], [1, 2, 3, 2])[2] == "clear" and ms.judge([10, 2.5], [1, 2, 3, 2])[2] != "clear")
    check("rule: indication", ms.indication([10, 11], [1, 2]) == "indication" and ms.indication([4, 6], [1, 2]) != "indication")
    check("months", list(ms.month_of([0, 30.4, 30.5, 365.2])) == [0, 0, 1, 11])
    print(f"{bad} failed")
    raise SystemExit(bad > 0)


if __name__ == "__main__":
    main()
