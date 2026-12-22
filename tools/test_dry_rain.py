#!/usr/bin/env python3
"""Self-test of tools/dry_rain.py on made-up fields with known answers (no run and no reference data needed):
    python tools/test_dry_rain.py"""
import numpy as np

import dry_rain as d

lat, lon, w = d.grid()
fails = 0


def check(name, ok):
    global fails
    fails += not ok
    print("ok  " if ok else "FAIL", name)


# regions: classes by rain are disjoint and cover the land; the Sahara box is where it should be
rng = np.random.default_rng(0)
land = (rng.random((64, 128)) > 0.5).astype(float)
p = rng.random((64, 128)) * 1000
r = d.regions(p, land, lat, lon)
check("classes disjoint and complete", (r["driest"].astype(int) + r["dry"] + r["rest"] == (land >= 0.5)).all())
j, i = np.where(d.regions(p, np.ones((64, 128)), lat, lon)["Sahara"])
check("Sahara box crosses 0° E", lat[j].min() >= 18 and lat[j].max() <= 30 and {0, 127} <= set(i) and 40 not in i)
# storage change: cyclic, sums to about nothing, right size for a linear stretch
m = np.cumsum(d.MLEN) - d.MLEN / 2
wm = (10 + 5 * np.sin(2 * np.pi * m / d.YEAR))[:, None]
dw = d.storage_change(wm)[:, 0]
check("storage change closes over the year", abs(dw.sum()) < 0.05)
check("storage change size", abs(dw[0] - 5 * (np.sin(2 * np.pi * 31 / d.YEAR))) < 0.1)
# level interpolation
z = np.array([1.0, 2.5, 9.0])[:, None]
check("fit_levels", np.allclose(d.fit_levels(z, np.array([[2.0], [3.0], [4.0]]), np.array([[0.0], [10.0], [20.0]])).ravel(),
                                [0, 5, 20]))
# saturation: ice below 250.16 K, water above 273.16 K, as in the model's test
e = 611.21 * np.exp(17.502 * 20 / (293.16 - 32.19))
eps = 287.04 / 461.5
check("qsat over water", abs(d.qsat(293.16, 9e4) / (eps * e / (9e4 - (1 - eps) * e)) - 1) < 1e-12)
# the column weights: 550 hPa in all, trapezoid ends, nothing below ground
sw = d.sat_weights(np.array([[1e5, 8e4]]))[:, 0] * d.G / 100
check("column weights", np.allclose(sw[5:11, 0], [50, 100, 100, 100, 125, 75]) and np.isclose(sw[:, 0].sum(), 550) and sw[10, 1] == 0)
# rain evaporation: none in saturated air; in one layer F - ke (1 - RH) sqrt(F) dp / g; dry below a wet base only
rh, qs, dp = np.array([1.0, 0.5])[:, None], np.array([0.01, 0.01])[:, None], np.full((2, 1), 1e4)
f = np.array([1e-4])
want = 1e-5 * 0.5 * 1e-2 * 1e4 / d.G / 1e-4
check("rain evaporation, one layer", np.allclose(d.rain_evaporation(rh, qs, dp, f, 1e-5), want))
check("no evaporation in saturated air", d.rain_evaporation(np.ones((2, 1)), qs, dp, f, 1e-5)[0] == 0)
check("no base, no number", np.isnan(d.rain_evaporation(rh * 0.5, qs, dp, f, 1e-5)[0]))
check("never more than the rain", d.rain_evaporation(rh, qs * 100, dp * 50, f, 1e-2)[0] <= 1)
# wet-day statistics: 1 wet day of 10 mm and 1 trace day in 4; a gap day is dropped
s = d.wet_stats(np.array([[10.0], [0.5], [0.0], [0.0], [np.nan]]), np.ones(1))
check("wet days", s["days"] == 4 and s["wet_days"] == 0.25 and s["mm_per_wet_day"] == 10 and s["trace_days"] == 0.25)
# standardised rain: same rates, other distribution
x = np.array([[0.5], [0.5], [0.5], [1.5]])
y = np.array([[0.5], [1.5], [1.5], [1.5]])
b = d.both(x, y, np.array([0.0, 1.0, 2.0]), np.where(x > 1, 4.0, 0.0), np.where(y > 1, 4.0, 0.0), np.ones(1))
check("standardised rain", np.allclose(b["standard"], [1, 3, 1, 3]))
check("recycling", abs(d.recycling(100.0, 200.0) - 0.2) < 1e-12)
print(fails, "failed")
raise SystemExit(fails > 0)
