#!/usr/bin/env python3
"""Self-test of tools/rain_evap_pair.py: the rule at its limits and the offline fall. python tools/test_rain_evap_pair.py"""
import sys

import numpy as np

import rain_evap_pair as r
import water_budget as wb

fails = 0


def check(name, ok):
    global fails
    fails += not ok
    print(("ok   " if ok else "FAIL ") + name)


check("rule at its limits", [r.verdict(*x) for x in ((233, .024), (233, .025), (233.1, .0), (302, .1), (302.1, -.1), (100, -.1))]
      == ["Main cause", "Moved, not removed", "Contributes", "Contributes", "Not the main cause", "Main cause"])
check("limits belong to half and a fifth of the excess", abs(r.gone(r.HALF)[0] - .5) < .005 and abs(r.gone(r.FIFTH)[0] - .2) < .005)
check("chance error 11 %", round(r.gone(300)[1], 2) == .11)

sh = lambda *a: np.array(a, float)[:, None]  # noqa: E731
p, dp, t = sh(6e4, 8e4, 9.5e4), sh(1e4, 1e4, 1e4), sh(285, 290, 292)
q = .4 * wb.qsat(t, p)
f0, none = 1e-3, np.zeros((3, 1))
e = r.fall(sh(f0, 0, 0), t, q, p, dp, none)[:, 0]
e1 = 1e-5 * .6 * f0 ** .5 * 1e4 / wb.G
e2 = 1e-5 * .6 * (f0 - e1) ** .5 * 1e4 / wb.G
check("two layers by hand", np.allclose(e, [0, e1, e2], rtol=1e-12))
c = r.fall(sh(f0, 0, 0), t, q, p, dp, sh(0, 1, .5))[:, 0]
check("cloud stops it", c[1] == 0 and abs(c[2] / (.5 * 1e-5 * .6 * f0 ** .5 * 1e4 / wb.G) - 1) < 1e-12)
check("never more than the rain", abs(r.fall(sh(1e-7, 0, 0), t, q, p, dp, none).sum() / 1e-7 - 1) < 1e-12)
check("nothing in saturated air", r.fall(sh(f0, 0, 0), t, wb.qsat(t, p), p, dp, none).sum() == 0)
cold = sh(240, 245, 250)
s = r.fall(sh(10., 0, 0), cold, .5 * wb.qsat(cold, p), p, dp, none)[1, 0] * wb.G / 1e4 * r.STEP
check("bounded by saturation", 0 < s < .5 * wb.qsat(cold, p)[1, 0])
print(f"{fails} failed")
sys.exit(bool(fails))
