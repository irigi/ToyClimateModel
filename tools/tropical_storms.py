"""Count the warm-core tropical storms in a run's weather stream (docs/plans/fine-detail.md).

A storm: a local minimum of sea-level pressure over water (mean SST > 24 C), 5 to 30 degrees from
the equator, at least --depth hPa below its 7 x 7 cell surroundings, with air at 250 hPa more than
1 K warmer than its surroundings and 10 m wind above --wind m/s in an adjacent cell, followed for
at least 2 days. Limits are Earth's habit of counting; storms elsewhere need their own.

Usage: python3 tools/tropical_storms.py <run> [--depth 5] [--wind 17]
"""
import argparse
import pathlib

import numpy as np
from detail_prototype import Weather


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--depth", type=float, default=5.0)
    ap.add_argument("--wind", type=float, default=17.0)
    a = ap.parse_args()
    w = Weather(a.run)
    tos = np.load(pathlib.Path(a.run) / "climatology" / "mean_tos.npy")
    tos = tos - 273.15 if np.nanmean(tos) > 100 else tos
    lat = np.degrees(np.arcsin(np.polynomial.legendre.leggauss(w.nlat)[0]))[::-1]
    here = np.isfinite(tos) & (tos > 24) & ((abs(lat) > 5) & (abs(lat) < 30))[:, None]

    def near(f, n):
        return [np.roll(np.roll(f, i, 0), j, 1) for i in range(-n, n + 1) for j in range(-n, n + 1)]

    tracks, active = [], []
    for k in range(int(w.start[-1])):
        psl, t, u, v = (w._step(n, k) for n in ("psl", "t250", "uas", "vas"))
        low = (sum(near(psl, 3)) / 49 - psl) / 100
        warm = np.max(near(t - sum(near(t, 3)) / 49, 1), 0)
        wind = np.max(near(np.hypot(u, v), 1), 0)
        hit = here & (psl == np.min(near(psl, 1), 0)) & (low > a.depth) & (warm > 1) & (wind > a.wind)
        for j, i in zip(*np.nonzero(hit)):
            p = (k, j, i, psl[j, i] / 100, wind[j, i])
            for tr in active:
                di = abs(i - tr[-1][2])
                if abs(j - tr[-1][1]) <= 2 and min(di, w.nlon - di) <= 3:
                    tr.append(p)
                    break
            else:
                tracks.append([p])
                active.append(tracks[-1])
        active = [tr for tr in active if k - tr[-1][0] < 4]
    day = w.every / 86400
    tracks = [tr for tr in tracks if (tr[-1][0] - tr[0][0]) * day >= 2]
    print(f"{len(tracks)} storms in {w.start[-1] * day:.0f} days")
    for tr in tracks:
        s, e = tr[0], tr[-1]
        print(f"  day {s[0] * day:5.0f}, {(e[0] - s[0]) * day:4.1f} days, from {lat[s[1]]:5.1f} N {s[2] * 360 / w.nlon:5.1f} E "
              f"to {lat[e[1]]:5.1f} N {e[2] * 360 / w.nlon:5.1f} E, lowest {min(p[3] for p in tr):4.0f} hPa, "
              f"wind {max(p[4] for p in tr):3.0f} m/s")


if __name__ == "__main__":
    main()
