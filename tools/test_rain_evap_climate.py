#!/usr/bin/env python3
"""Self-test of tools/rain_evap_climate.py: known answers, no saved run needed."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rain_evap_climate as rc  # noqa: E402  first: it limits the threads
import numpy as np  # noqa: E402


def main():
    bad = 0

    def check(name, ok):
        nonlocal bad
        bad += not ok
        print(("ok   " if ok else "FAIL ") + name)

    k = lambda n: int(np.where(rc.NAMES == n)[0][0])  # noqa: E731
    T, P = np.full((12, 1, 3), 300.0), np.zeros((12, 1, 3))
    P[:, 0, 1], P[:, 0, 2] = 40 / rc.wb.MONTH, 100 / rc.wb.MONTH
    check("no rain BWh, 480 mm/yr BSh, 1200 mm/yr Af at 27 C", list(rc.NAMES[rc.classes(T, P)[0]]) == ["BWh", "BSh", "Af"])
    obs, mod, w = np.array([k("BWh"), k("BWk"), k("BSh"), k("Af"), k("Cfa")]), np.array([k("BWh"), k("BSk"), k("BWh"), k("Af"), k("Dfa")]), np.array([1.0, 2, 3, 4, 0])
    r = rc.compare(mod, obs, w)
    check("areas; cells without weight do not count", r["BW"] == 4 and r["BS"] == 2)
    check("a third of the observed desert found, a quarter of the model's right", abs(r["BW found"] - 1 / 3) < 1e-12 and r["BW right"] == 0.25)
    check("dry found, main and exact class", r["dry found"] == 1 and r["main"] == 1 and r["all 30"] == 0.5)
    print(f"{bad} failed")
    raise SystemExit(bad > 0)


if __name__ == "__main__":
    main()
