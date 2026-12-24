#!/usr/bin/env python3
"""By how much the monthly mean rain rate overstates the rain water of the cloud-water limit (plan
docs/plans/cloud-water-limit.md, section 3): (mean R)^0.84 against the mean of R^0.84, June 2005, AMSR-E daily maps
(two passes a day). The rain water of a month is H 0.091 R^0.84 (Elsaesser et al. 2017, eq. 7), so the ratio is the
overstatement. After the blind reviewer's script (2026-12-24); observations only.

    .venv/bin/python -I tools/cloud_water_rain_mean.py --dir out/cwlimit     (daily files f32_200506DD.gz in DIR/daily)

Result of 2026-12-24: 1.45-1.59 in the sea clear of rain, 1.38-1.51 in the rainy sea.
"""
import argparse
import glob
import gzip
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cloud_water_obs import LAT, REG, deg1, mean  # noqa: E402

PLAN = pathlib.Path(__file__).resolve().parent.parent / "docs/plans/cloud-water-limit-masks.npz"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dir", type=pathlib.Path, required=True)
    a = ap.parse_args()
    np.seterr(all="ignore")
    s, p, n = (np.zeros((720, 1440)) for _ in range(3))
    files = sorted(glob.glob(str(a.dir / "daily" / "f32_200506*.gz")))
    if len(files) != 30:
        raise SystemExit(f"30 daily files expected, {len(files)} found")
    for f in files:
        for b in np.frombuffer(gzip.open(f).read(), np.uint8).reshape(2, 7, 720, 1440)[:, 6]:
            ok = b <= 250
            r = b[ok] * 0.1
            s[ok] += r
            p[ok] += r**0.84
            n[ok] += 1
    true, used = deg1(p / n, 4), deg1((s / n)**0.84, 4)
    masks = np.load(PLAN)
    for name, (lo, hi) in REG.items():
        band = ((LAT > lo) & (LAT < hi))[:, None]
        print(f"{name:22s}" + "".join(f"  {k} {mean(used, band & masks[k]) / mean(true, band & masks[k]):.2f}"
                                      for k in ("clear", "rainy")))


if __name__ == "__main__":
    main()
