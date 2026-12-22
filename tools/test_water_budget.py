#!/usr/bin/env python3
"""Self-test of tools/water_budget.py: known answers for its pure functions. python tools/test_water_budget.py"""
import sys

import numpy as np

import water_budget as w

fails = 0


def check(name, ok):
    global fails
    fails += not ok
    print(("ok   " if ok else "FAIL ") + name)


lat, lon, wt = w.grid()
half = [0.0, 0.004895209, 0.009882418, 0.01805201, 0.02983724, 0.04462334, 0.06160587, 0.07851243, 0.0923658, 0.10866359,
        0.12783708, 0.15039371, 0.17693043, 0.20814944, 0.24487709, 0.28808522, 0.33891731, 0.39871865, 0.4690718, 0.55183871,
        0.64920969, 0.74438289, 0.83102123, 0.90330029, 0.95599746, 0.9851122, 1.0]
lay = w.layer_index(half)
check("layers cover every level once", sorted(np.concatenate(list(lay.values()))) == list(range(26)))
check("boundary layer is the lowest three levels", list(lay["boundary layer"]) == [23, 24, 25])
try:
    w.layer_index(np.linspace(0, 1, 27))
    check("layers refuse other levels", False)
except ValueError:
    check("layers refuse other levels", True)

g = w.group(["a", "b", "a"], np.array([1.0, 2, 3]), {"x": ["a"], "y": ["b"], "z": ["c"]})
check("groups add terms of the same name", (g["x"], g["y"], g["z"]) == (4, 2, 0))
try:
    w.group(["new"], np.array([1.0]), {"x": ["a"]})
    check("an unknown term is refused", False)
except ValueError:
    check("an unknown term is refused", True)
for gr in (w.VGROUP, w.HGROUP):
    names = [n for ns in gr.values() for n in ns]
    check("no term in two groups", len(names) == len(set(names)))

# wind from the pole in both hemispheres; west wind is u > 0
check("quadrants", list(w.quadrant(np.array([0, 0, 5, -5.0]), np.array([-3, -3, 1, 1.0]), np.array([40, -40, 40, 40.0]))) == [0, 1, 2, 3])
check("displaced", [w.displaced(x) for x in ([.7, .1, .1, .1], [.5, .5, 0, 0], [.6, .4, 0, 0])]
      == ["consistent with a displaced rain belt or storm track", "not the main explanation", "partly"])

land = np.ones((64, 128))
p = 100 + 10 * abs(abs(lat) - 25)[:, None] * np.ones(128)
ax = w.dry_axis(p, land, lat)
check("dry axis at 25 degrees", abs(lat[ax[0]] - 25) < 1.5 and abs(lat[ax[1]] + 25) < 1.5)
warm, pole = w.season_flank(lat, ax)
check("July is warm in the north only", warm[6, 10] and not warm[6, 50] and warm[0, 50] and not warm[0, 10])
check("flanks", pole[5] and pole[60] and not pole[31] and pole[ax[0]] and pole[ax[1]] and not pole[ax[0] + 1])

# rain formed in the top layer falls through one dry layer: E = ke (1 - RH) F^1/2 dp/g
f = np.array([1e-4, 0.0])
rh, qs, dp = np.array([1.0, 0.4]), np.array([1e-2, 1e-2]), np.array([1e4, 1e4])
want = 1e-5 * 0.6 * 1e-2 * 1e4 / w.G / 1e-4
sh = lambda a: a[:, None]  # noqa: E731
check("evaporation by hand", abs(w.evaporation(sh(f), sh(rh), sh(qs), sh(dp))[0] - min(want, 1)) < 1e-12)
check("rain in half the time loses less", w.evaporation(sh(f), sh(rh), sh(qs), sh(dp), rain_share=np.array([.5]))[0]
      < w.evaporation(sh(f), sh(rh), sh(qs), sh(dp))[0])
check("nothing evaporates in the layer where it forms", w.evaporation(sh(f[::-1]), sh(rh), sh(qs), sh(dp))[0] == 0)
check("never more than the rain", w.evaporation(sh(f * 1e-6), sh(rh), sh(qs), sh(dp))[0] <= 1)
edges = [1.0e-8, 2.6e-8, 5.8e-8, 1.2e-7, 3.0e-7]
check("weak bins", (w.rate_bins(edges, False), w.rate_bins(edges, True)) == (3, 1))
q = np.full((26, 1, 1), 5e-3)
sig = 0.5 * (np.array(half)[1:] + np.array(half)[:-1])
ps = np.full((1, 1), 1e5)
t = np.full((26, 1, 1), 280.0)
m = w.level_weights(ps)
s = w.saturation_fraction(q, t, ps, sig, m)
check("column relative humidity of a uniform column", abs(s[0, 0] - 5e-3 * m.sum() / (w.qsat(280.0, w.LEV[:, None, None]) * m).sum()) < 1e-12)
print(f"{fails} failed")
sys.exit(bool(fails))
