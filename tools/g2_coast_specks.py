#!/usr/bin/env python3
"""P10 G2: specks and teeth along the coasts of a height map, in rates per length of coast, so that Earth and generated
worlds compare (docs/plans/p10-g2-relief.md, section 8g; the words below are fixed there).

  tools/g2_coast_specks.py [--json out.json] [--width KM] MAP.npy [MAP.npy ...]
      MAP: heights [m] on an equirectangular grid, row 0 north (relief.npy, etopo_q.npy, ...). Sea level is 0.
  tools/g2_coast_specks.py --boxes [...]
      The same for the six boxes of 60 degrees of longitude each: the scatter within one world.
  tools/g2_coast_specks.py --amplitude EARTH CELLS NEW
      How rough Earth is by height near sea level: root mean square of ETOPO minus the raster of the cell means, on
      continental crust, everywhere and only away from steps (the cell and its neighbours differ by less than STEP m), and
      of the texture of NEW there. EARTH: folder of `world earth-moment`; CELLS and NEW: its remaps without and with
      --centres.

Wide land: land pixels within R + REACH of a land pixel that is farther than R from any sea pixel (R half the width, 40 km;
REACH 28 km, one pixel of 0.25 degrees at the equator, so that a straight coast and a square corner are wide). Thin land is
the rest of the land. The same for the sea. All distances are great-circle ones between pixel centres.
- islet: a piece of land (sides and corners) without wide land, at most NEAR km from wide land;
- tooth: a piece of thin land that touches wide land;
- pond: a piece of sea (sides only) without wide sea, at most NEAR km from wide sea;
- notch: a piece of thin sea that touches wide sea.
Farther pieces are counted apart ("far"). Everything between 60 S and 60 N; a piece is counted where its middle lies.
Rates are per length of the SMOOTH coast: the pixel sides around the places where a Gaussian mean (SMOOTH km) of the land mask
is above one half. The map's own coast would grow with the very fault that is counted. Its length over that of the smooth
coast is printed as "winding".
"""
import argparse
import json
import pathlib

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

KM = 6371.0
STEP = 500.0
HEIGHTS = [-2000, -1000, -500, -200, -100, -50, 0, 50, 100, 200, 300, 500, 750, 1000, 1500, 2000, 3000]
WIDTH, REACH, NEAR, SMOOTH, LAT = 80.0, 28.0, 300.0, 100.0, 60.0


def points(nlat):
    la = np.radians(90 - (np.arange(nlat) + 0.5) * 180 / nlat)[:, None]
    lo = np.radians((np.arange(2 * nlat) + 0.5) * 180 / nlat)[None, :]
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.broadcast_to(np.sin(la), (nlat, 2 * nlat))], -1)


def distance(p, of, to, most):
    """Distance [km] from the pixels `of` to the nearest pixel of `to`; infinite beyond `most`."""
    d = np.full(of.shape, np.inf)
    if to.any() and of.any():
        c = cKDTree(p[to]).query(p[of], distance_upper_bound=2 * np.sin(most / KM / 2))[0]
        d[of] = np.where(np.isfinite(c), 2 * KM * np.arcsin(np.clip(c / 2, 0, 1)), np.inf)
    return d


def wide(p, side, half):
    d = distance(p, side, ~side, half)
    return side & np.isfinite(distance(p, side, side & ~np.isfinite(d), half + REACH))


def pieces(mask, corners):
    """Labels of the connected pieces, joined round the globe."""
    lab, n = ndimage.label(mask, np.ones((3, 3)) if corners else None)
    root = np.arange(n + 1)

    def find(a):
        while root[a] != a:
            a = root[a]
        return a

    rows = lab.shape[0]
    for i in range(rows):
        for k in (-1, 0, 1) if corners else (0,):
            if 0 <= i + k < rows and lab[i, 0] and lab[i + k, -1]:
                a, b = find(lab[i, 0]), find(lab[i + k, -1])
                root[max(a, b)] = min(a, b)
    return np.array([find(a) for a in range(n + 1)])[lab], n


def grown(mask):
    m = np.pad(mask, ((0, 0), (1, 1)), mode="wrap")
    return ndimage.binary_dilation(m, np.ones((3, 3)))[:, 1:-1]


def features(p, side, broad, corners):
    """The pieces without wide pixels, and the thin pieces that touch wide ones: lists of (mask labels, ids)."""
    lab, n = pieces(side, corners)
    has = np.zeros(n + 1, bool)
    has[np.unique(lab[broad])] = True
    alone = np.where(side & ~has[lab], lab, 0)
    thin, m = pieces(side & ~broad & has[lab], corners)
    return alone, thin


def middle(p, lab, area, extra=None):
    """Latitude and longitude of the middle, area [km2], pixels, and the least of `extra` for every piece."""
    ids, inv = np.unique(lab[lab > 0], return_inverse=True)
    q = p[lab > 0]
    v = np.stack([np.bincount(inv, q[:, k], len(ids)) for k in range(3)], 1).astype(float)
    v /= np.maximum(np.linalg.norm(v, axis=1), 1e-12)[:, None]
    least = np.full(len(ids), np.inf)
    if extra is not None:
        np.minimum.at(least, inv, extra[lab > 0])
    return (np.degrees(np.arcsin(v[:, 2])), np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 360,
            np.bincount(inv, area[lab > 0], len(ids)), np.bincount(inv, minlength=len(ids)), least)


def coast(w):
    """Length [km] of the pixel sides around the mask `w`, per pixel."""
    nlat, nlon = w.shape
    dy = np.pi * KM / nlat
    edge = np.cos(np.radians(90 - np.arange(nlat + 1) * 180 / nlat)) * dy
    side = (w != np.roll(w, -1, 1)) * dy
    down = np.zeros(w.shape)
    down[:-1] = (w[1:] != w[:-1]) * edge[1:-1, None]
    return side + down


def smooth(mask):
    """Gaussian mean of a mask, SMOOTH km wide (standard deviation): along each row, then over the rows with their areas."""
    nlat, nlon = mask.shape
    c = np.cos(np.radians(90 - (np.arange(nlat) + 0.5) * 180 / nlat))[:, None]
    k = np.arange(nlon // 2 + 1)[None, :]
    row = np.fft.irfft(np.fft.rfft(mask.astype(float), axis=1) * np.exp(-0.5 * (k * SMOOTH / KM / c) ** 2), nlon, axis=1)
    sigma = SMOOTH / (np.pi * KM / nlat)
    f = lambda a: ndimage.gaussian_filter1d(a, sigma, axis=0, mode="nearest")  # noqa: E731
    return f(row * c) / f(np.broadcast_to(c, row.shape).copy())


def count(z, width=WIDTH):
    """Pieces and coast of a map: (kind -> columns lat, lon, area, pixels, far?), length per pixel of the smooth coast and
    of the map's own."""
    nlat = z.shape[0]
    p, land = points(nlat), z > 0
    s = np.sin(np.radians(90 - np.arange(nlat + 1) * 180 / nlat))
    area = np.repeat(((s[:-1] - s[1:]) * np.pi / nlat * KM**2)[:, None], 2 * nlat, 1)
    out = {}
    broad = {True: wide(p, land, width / 2), False: wide(p, ~land, width / 2)}
    for side, alone, thin in ((True, "islets", "teeth"), (False, "ponds", "notches")):
        a, t = features(p, land == side, broad[side], corners=side)
        d = distance(p, a > 0, broad[side], NEAR)
        out[alone], out[thin] = middle(p, a, area, d), middle(p, t, area)
    return out, coast(smooth(land) > 0.5), coast(land)


def rates(found, length, own, west=0.0, east=360.0):
    nlat, nlon = length.shape
    la = 90 - (np.arange(nlat) + 0.5) * 180 / nlat
    lo = (np.arange(nlon) + 0.5) * 360 / nlon
    km = float(length[np.abs(la) <= LAT][:, (lo >= west) & (lo < east)].sum())
    mine = float(own[np.abs(la) <= LAT][:, (lo >= west) & (lo < east)].sum())
    out = {"coast_km": km, "winding": mine / max(km, 1.0)}
    for kind, (lat, lon, area, pixels, d) in found.items():
        k = (np.abs(lat) <= LAT) & (lon >= west) & (lon < east)
        near = k & (np.isfinite(d) | (kind in ("teeth", "notches")))
        out[kind] = dict(number=int(near.sum()), per_1000_km=1000 * float(near.sum()) / max(km, 1.0),
                         one_pixel=int((near & (pixels == 1)).sum()),
                         area_per_km=float(area[near].sum()) / max(km, 1.0), far=int((k & ~near).sum()))
    return out


def amplitude(earth, cells, new):
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import g2_tiles_round as g
    from g2_grid_test import continental
    e = np.load(pathlib.Path(earth) / "etopo_q.npy").astype(np.float64)
    w = g.areas(e.shape[0])
    mean, _, near = g.tiles(cells)
    step = np.array([max(abs(mean[a] - mean[k]).max(), np.ptp(mean[a])) for k, a in enumerate(near)])
    cell = g.load(cells, "cell").astype(int)
    old, base, detail = g.load(cells, "raster"), g.load(new, "raster"), g.load(new, "detail")
    crust, quiet = continental(cells)[cell], step[cell] < STEP
    rms = lambda v, m: float(np.sqrt((w * v * v)[m].sum() / w[m].sum())) if m.any() else float("nan")  # noqa: E731
    print("| height of the raster [m] | share of the globe: all, away from steps | Earth, all [m] | away from steps [m] | its median size [m] | texture, away from steps [m] |")
    print("|---|---|---|---|---|---|")
    for lo, hi in zip(HEIGHTS, HEIGHTS[1:]):
        m = crust & (old > lo) & (old <= hi)
        k, n = m & quiet, crust & quiet & (base > lo) & (base <= hi)
        half = float(np.median(np.abs(e - old)[k])) if k.any() else float("nan")
        print(f"| {lo} to {hi} | {w[m].sum():.4f}, {w[k].sum():.4f} | {rms(e - old, m):.0f} | {rms(e - old, k):.0f} | {half:.0f} | {rms(detail - base, n):.0f} |")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("maps", nargs="*")
    ap.add_argument("--json")
    ap.add_argument("--width", type=float, default=WIDTH)
    ap.add_argument("--boxes", action="store_true")
    ap.add_argument("--amplitude", nargs=3, metavar=("EARTH", "CELLS", "NEW"))
    a = ap.parse_args()
    if a.amplitude:
        return amplitude(*a.amplitude)
    if not a.maps:
        ap.error("a map or --amplitude")
    res = {}
    for f in a.maps:
        z = np.load(f).astype(np.float64)
        assert z.ndim == 2 and z.shape[1] == 2 * z.shape[0], f"{f}: an equirectangular map expected"
        found, length, own = count(z, a.width)
        parts = {"all": rates(found, length, own)}
        if a.boxes:
            parts.update({f"{w}E": rates(found, length, own, w, w + 60) for w in range(0, 360, 60)})
        res[f] = parts
        for name, r in parts.items():
            print(f"{'/'.join(pathlib.Path(f).parts[-3:])} {name}: coast {r['coast_km']:.0f} km, winding {r['winding']:.2f}; " + "; ".join(
                f"{k} {r[k]['number']} ({r[k]['per_1000_km']:.2f} per 1000 km, {r[k]['one_pixel']} of one pixel, "
                f"{r[k]['area_per_km']:.2f} km2 per km, far {r[k]['far']})" for k in ("islets", "teeth", "ponds", "notches")))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
