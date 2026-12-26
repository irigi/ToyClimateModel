#!/usr/bin/env python3
"""Plant cover of the land in the model's T21 and T42 cells, for `[surface.land] plant_cover` (docs/plans/plant-resistance.md, section 5).
Copernicus Global Land Cover 100 m, v3.0.1, 2019, discrete map, read as tools/forest_share.py does. The recipe is here, the maps are not committed.

    .venv/bin/python -I tools/plant_cover.py MAP.tif DIR      (needs numpy; one process)

MAP.tif: https://zenodo.org/records/3939050, PROBAV_LC100_global_v3.0.1_2019-nrt_Discrete-Classification-map_EPSG-4326.tif,
md5 6898fbe3fb46a1110cd65e3a81ed7624 (1.7 GB). Buchhorn et al. (2020), doi:10.5281/zenodo.3939050, CC BY 4.0: name the source with any copy.

Writes DIR/t21/plant_cover_lc100.npy and DIR/t42/plant_cover_lc100.npy, float32 (nlat, nlon), rows north to south, column k centred at
2 pi k / nlon, and DIR/plant_cover_lc100_SOURCE.md. Share of a cell's land that is neither class 60 (bare or sparse, never more than 10 % plants) nor
class 70 (snow and ice); 0 where the map has no land (all of the land south of 60 S). Every other land class counts as fully covered, all year, as in
Milly & Shmakin (2002a, p. 290).
"""
import argparse
import importlib.util
from pathlib import Path

import numpy as np

spec = importlib.util.spec_from_file_location("forest", Path(__file__).resolve().parent / "forest_share.py")
fs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fs)

# covered, bare or sparse, ice; dropped: water, sea, no data
CODE = np.zeros(256, int)
CODE[60], CODE[70], CODE[[80, 200, 0, 255]] = 1, 2, 3


def cover(c):
    land = c.sum(-1)
    return np.where(land > 0, c[..., 0] / np.where(land > 0, land, 1), 0).clip(0, 1).astype(np.float32)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("map")
    p.add_argument("dir", type=Path)
    a = p.parse_args()
    for t, nlat in ((21, 32), (42, 64)):
        c = fs.counts(a.map, nlat, CODE, jobs=1)
        (a.dir / f"t{t}").mkdir(parents=True, exist_ok=True)
        np.save(a.dir / f"t{t}/plant_cover_lc100.npy", cover(c))
        n = c.sum((0, 1)) / c.sum()
        print(f"T{t}: shares of the land in the map: covered {n[0]:.3f}, bare or sparse {n[1]:.3f}, ice {n[2]:.3f}")
    (a.dir / "plant_cover_lc100_SOURCE.md").write_text(__doc__.strip() + "\n")


if __name__ == "__main__":
    main()
