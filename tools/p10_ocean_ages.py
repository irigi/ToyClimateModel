#!/usr/bin/env python3
"""Earth's sea-floor area-age distribution for the start of a generated world (owner's ruling 3 of
question 109): the area share of each 10-Myr age bin, from the age grid of Müller, Sdrolias, Gaina &
Roest (2008), Geochem. Geophys. Geosyst. 9, Q04006, doi:10.1029/2007GC001743, version 3, 6-arc-minute
ASCII grid `age.3.6.xyz` (EarthByte, agegrid/2008/Grids). Each node is weighted by cos(latitude);
nodes without an age (continental crust, NaN) are left out. Prints the table of
`crates/toyclim-terrain/src/ocean_ages.rs` as it is committed (nine values a row).

Usage: OMP_NUM_THREADS=1 python3 tools/p10_ocean_ages.py out/data/age.3.6.xyz.bz2
"""
import bz2
import sys

import numpy as np


def main(path):
    d = np.loadtxt(bz2.open(path, "rt"))
    lat, age = d[:, 1], d[:, 2]
    ok = np.isfinite(age) & (age >= 0)
    w, age = np.cos(np.radians(lat[ok])), age[ok]
    print(f"// nodes with an age: {ok.sum()} of {len(d)}; area-weighted mean age "
          f"{(w * age).sum() / w.sum():.2f} Myr, oldest {age.max():.1f} Myr")
    top = 10.0 * np.ceil(age.max() / 10.0)
    edges = np.arange(0.0, top + 10.0, 10.0)
    share, _ = np.histogram(age, edges, weights=w)
    share = share / share.sum()
    print("pub const EARTH_OCEAN_AGE_SHARE: [f64; %d] = [" % len(share))
    vals = [f"{s:.6f}," for s in share]
    for i in range(0, len(vals), 9):
        print("    " + " ".join(vals[i:i + 9]))
    print("];")


if __name__ == "__main__":
    main(sys.argv[1])
