#!/usr/bin/env python3
"""Self-test of tools/rain_evap_records.py. python tools/test_rain_evap_records.py"""
import sys

import numpy as np

import rain_evap_records as r
import water_budget as wb

fails = 0


def check(name, ok):
    global fails
    fails += not ok
    print(("ok   " if ok else "FAIL ") + name)


lat, _, w = wb.grid()
b = r.bands(lat)
check("eight bands, every row once", len(b) == 8 and (sum(x.astype(int) for _, x in b) == 1).all())
check("names and order", b[0][0] == "60-90N" and b[0][1][0] and b[-1][0] == "60-90S" and b[-1][1][-1])
for x0 in (-7.3, 0.0, 5.1):
    m, c = r.belt(1 + 5 * np.exp(-((lat - x0) / 5) ** 2), lat, w[:, 0])
    check(f"belt at {x0}", abs(m - x0) < .15 and np.sign(round(c, 6)) == np.sign(x0))
check("a storm track is not the belt", abs(r.belt(5 * np.exp(-((lat - 5) / 5) ** 2) + 9 * np.exp(-((lat - 50) / 5) ** 2), lat, w[:, 0])[0] - 5) < .2)
print(f"{fails} failed")
sys.exit(bool(fails))
