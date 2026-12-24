#!/usr/bin/env python3
"""10-orbit mean of the THAI archive's Ben1_UM.nc in the form tools/ben1_budget.py reads.

    .venv/bin/python tools/ben1_um_mean.py Ben1_UM.nc OUT/Ben1_time_mean_UMga7.nc

Longitudes are turned so that the star stands at 0 (range -180 to 180); fields are averaged over all their times."""
import sys

import netCDF4
import numpy as np

a, o = netCDF4.Dataset(sys.argv[1]), netCDF4.Dataset(sys.argv[2], "w")
lat, lon = a["latitude_t"][:], np.asarray(a["longitude_t"][:])
L = (lon + 180) % 360 - 180
k = np.argsort(L)
for n, x in (("latitude", lat), ("longitude", L[k])):
    o.createDimension(n, len(x))
    o.createVariable(n, "f8", (n,))[:] = x
o.createDimension("z", len(a.dimensions["thlev_eta_theta"]))
for v in ("00i024", "02i205", "01i207", "01i235", "02i201", "16i004", "00i408", "02i232", "01i205"):
    x = a["STASH_m01s" + v]
    n = x.shape[0]
    m = sum(np.asarray(x[t:t + 20], dtype=float).sum(0) for t in range(0, n, 20)) / n
    o.createVariable("STASH_m01s" + v, "f8", ("z", "latitude", "longitude")[-m.ndim:])[:] = m[..., k]
o.close()
