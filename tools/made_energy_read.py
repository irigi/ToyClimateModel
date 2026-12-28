#!/usr/bin/env python3
"""The frozen reading of the five test runs (docs/plans/investigation-dry-planet.md, H2).     python tools/made_energy_read.py [FOLDER]"""
import json
import pathlib
import sys

import numpy as np

from made_energy_restart import one

O = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "out/made_energy")


def load(n, days):
    """[record of the 10-day piece, tool's sum from the state at its end] per piece"""
    out = []
    for d in days:
        r = O / f"run{n}/d{d:03d}"
        c = json.loads((r / "run_health.json").read_text())["closure"]
        assert abs(c["window_days"] - 10) < 1.01, (r, c["window_days"])
        t, k, _, _ = one(r)
        out.append((c["energy_atm_W_m2"], t + k))
    return np.array(out)


def verdict(a, b, c):
    """a, b, c: runs 1 to 3; the three limits, their numbers and the word"""
    d = a[:, 1] - a[:, 0]
    e = d.std(ddof=1) / np.sqrt(len(d))
    rec, tool = a.mean(0)
    move = c.mean(0) - a[: len(c)].mean(0)
    one_, two = abs(d.mean()) <= max(0.10, 2 * e), abs(b[:, 0].mean()) < 0.15
    three = move[0] < -0.3 and 0.8 <= move[1] / move[0] <= 1.2
    print(f"1: record {rec:+.3f}, tool {tool:+.3f}, tool less record {d.mean():+.3f} +- {e:.3f} (0.10 or two errors): {one_}" + (", only by the two errors" if one_ and abs(d.mean()) > 0.10 else ""))
    print(f"2: record {b[:, 0].mean():+.3f} (below 0.15), tool {b[:, 1].mean():+.3f}: {two}")
    print(f"3: record moves by {move[0]:+.3f} (more than -0.3), tool by {move[1]:+.3f}, ratio {move[1] / move[0]:.2f} (0.8 to 1.2): {three}")
    if one_ and two and three:
        return "the smoothing makes it over high land"
    return "not it" if tool < rec / 3 else "part of it"


def selftest():
    n = np.array([0.02, -0.02, 0.01] * 3)
    f = lambda r, t, k=9: np.stack([r + n[:k], t - n[:k]], 1)
    assert verdict(f(0.6, 0.55), f(0.05, 0.02), f(-1, -1.0, 3)).startswith("the smoothing")
    assert verdict(f(0.6, 0.3), f(0.05, 0.02), f(-1, -1.3, 3)) == "part of it"
    assert verdict(f(0.6, 0.1), f(0.05, 0.02), f(-1, -1.5, 3)) == "not it"
    assert verdict(f(0.6, 0.55), f(0.2, 0.02), f(-1, -1.0, 3)) == "part of it"
    print("selftest passed")


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        selftest()
        sys.exit()
    long, short = range(100, 181, 10), (100, 110, 120)
    R = {n: load(n, long if n < 3 else short) for n in range(1, 6)}
    for n, x in R.items():
        print(f"run {n}: record " + " ".join("%+.3f" % v for v in x[:, 0]) + f" mean {x[:, 0].mean():+.3f}\n       tool   " + " ".join("%+.3f" % v for v in x[:, 1]) + f" mean {x[:, 1].mean():+.3f}; record less tool {(x[:, 0] - x[:, 1]).mean():+.3f}")
    print("\nBY THE LIMITS: " + verdict(R[1], R[2], R[3]))
    print("days 90 to 120, record less tool: " + ", ".join(f"run {n} {(x[:3, 0] - x[:3, 1]).mean():+.3f}" for n, x in R.items() if n != 3))
