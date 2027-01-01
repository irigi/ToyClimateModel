#!/usr/bin/env python3
"""P10 G2: specks and teeth along the coasts of a height map, in rates per length of coast, so that Earth and generated
worlds compare (docs/plans/p10-g2-relief.md, section 8g; the words below are fixed there).

  tools/g2_coast_specks.py [--json out.json] [--width KM] MAP.npy [MAP.npy ...]
      MAP: heights [m] on an equirectangular grid, row 0 north (relief.npy, etopo_q.npy, ...). Sea level is 0.
  tools/g2_coast_specks.py --boxes [...]
      The same for the six boxes of 60 degrees of longitude each: the scatter within one world.
  tools/g2_coast_specks.py --closeup OUT.jpg TODAY.npy NEW.npy [LAT LON]
      20 by 30 degrees of both maps: at the place (whole 5 degrees, 50 S to 50 N) where the first has the most
      specks (islets and ponds that are not far), or at the one given.
  tools/g2_coast_specks.py --shapes
      Made shapes with known counts (a test of this tool).
  tools/g2_coast_specks.py --amplitude EARTH CELLS NEW
      How rough Earth is by height near sea level: root mean square of ETOPO minus the raster of the cell means, on
      continental crust, everywhere and only away from steps (the cell and its neighbours differ by less than STEP m), and
      of the texture of NEW there. EARTH: folder of `world earth-moment`; CELLS and NEW: its remaps without and with
      --centres.

Core land: farther than R from any sea pixel (R half the width, 40 km). Wide land: within R + REACH of core land of the same
piece (REACH 10 km, so that a square corner is wide; a tooth one pixel long, 28 km, is not; towards east or west a pixel is
shorter, and from 26 degrees of latitude on one alone is too short to count). Thin land is the rest. The same
for the sea. All distances are great-circle ones between pixel centres; pixels join over sides and corners, land and sea.
- islet: a piece of land without core land, at most NEAR km from wide land;
- tooth: a piece of thin land that touches wide land;
- pond: a piece of sea without core sea, at most NEAR km from wide sea;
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
WIDTH, REACH, NEAR, SMOOTH, LAT = 80.0, 10.0, 300.0, 100.0, 60.0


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


def wide(p, side, lab, half):
    """The wide part of `side`, whose pieces are `lab`: near a core pixel of the same piece (one of the 16 nearest)."""
    core = side & ~np.isfinite(distance(p, side, ~side, half))
    out = np.zeros(side.shape, bool)
    if core.any():
        far, at = cKDTree(p[core]).query(p[side], 16, distance_upper_bound=2 * np.sin((half + REACH) / KM / 2))
        mine = np.append(lab[core], -1)[at]  # -1: none that near
        out[side] = (np.isfinite(far) & (mine == lab[side][:, None])).any(1)
    return out


def pieces(mask):
    """Labels of the pieces connected over sides and corners, joined round the globe."""
    lab, n = ndimage.label(mask, np.ones((3, 3)))
    root = np.arange(n + 1)

    def find(a):
        while root[a] != a:
            a = root[a]
        return a

    rows = lab.shape[0]
    for i in range(rows):
        for k in (-1, 0, 1):
            if 0 <= i + k < rows and lab[i, 0] and lab[i + k, -1]:
                a, b = find(lab[i, 0]), find(lab[i + k, -1])
                root[max(a, b)] = min(a, b)
    return np.array([find(a) for a in range(n + 1)])[lab], n


def features(side, lab, n, broad):
    """The pieces without wide pixels, and the thin pieces of the others: two maps of labels."""
    has = np.zeros(n + 1, bool)
    has[np.unique(lab[broad])] = True
    return np.where(side & ~has[lab], lab, 0), pieces(side & ~broad & has[lab])[0]


def middle(p, lab, area, extra=None):
    """Latitude and longitude of the middle, area [km2], pixels, and the least of `extra` for every piece."""
    ids, inv = np.unique(lab[lab > 0], return_inverse=True)
    q = p[lab > 0]
    v = np.stack([np.bincount(inv, q[:, k], len(ids)) for k in range(3)], 1).astype(float)
    v /= np.maximum(np.linalg.norm(v, axis=1), 1e-12)[:, None]
    least = np.full(len(ids), np.inf)
    if extra is not None:
        np.minimum.at(least, inv, extra[lab > 0])
    lon = np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 360
    lon[lon >= 360] = 0  # a rounding error west of 0 E
    return (np.degrees(np.arcsin(v[:, 2])), lon,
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
    for side, alone, thin in ((True, "islets", "teeth"), (False, "ponds", "notches")):
        lab, n = pieces(land == side)
        broad = wide(p, land == side, lab, width / 2)
        a, t = features(land == side, lab, n, broad)
        d = distance(p, a > 0, broad, NEAR)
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


def shapes():
    lat, lon = np.meshgrid(90 - (np.arange(720) + 0.5) / 4, (np.arange(1440) + 0.5) / 4, indexing="ij")
    box = (abs(lat) < 20) & (lon > 40) & (lon < 120)
    row, east = (lat > 5) & (lat < 5.25), lambda a, b: (lon > a) & (lon < b)
    c = np.array([np.cos(np.radians(40)), 0.0, np.sin(np.radians(40))])
    inlet = box.copy()
    for k in range(12):
        inlet[row_at(lat, 5 + k / 4) & east(119.75 - k / 4, 120 - k / 4)] = False
    comb = east(120, 120.25) & (abs(lat) < 20)
    # islets, teeth, ponds, notches
    for name, land, want in (
            ("box", box, (0, 0, 0, 0)), ("sea box", ~box, (0, 0, 0, 0)),
            ("box over 0 E", (abs(lat) < 20) & ((lon > 320) | (lon < 40)), (0, 0, 0, 0)),
            ("disc at 40 N", points(720) @ c > np.cos(np.radians(15)), (0, 0, 0, 0)),
            ("20 teeth of one pixel", box | (comb & (np.floor(lat * 4) % 8 == 0)), (0, 20, 0, 0)),
            ("comb of one pixel", box | (comb & (np.floor(lat * 4) % 2 == 0)), (0, 80, 0, 79)),
            ("islet", box | (row & east(122, 122.5)), (1, 0, 0, 0)),
            ("islet over 0 E", ((abs(lat) < 20) & (lon > 3) & (lon < 80)) | (row & ((lon > 358.75) | (lon < 1.25))), (1, 0, 0, 0)), ("far islet", box | (row & east(150, 150.5)), (0, 0, 0, 0)),
            ("pond", box & ~(row & east(118, 118.5)), (0, 0, 1, 0)), ("notch", box & ~(row & east(119.75, 120)), (0, 0, 0, 1)),
            ("diagonal inlet", inlet, (0, 1, 0, 1))):
        found, length, own = count(np.where(land, 100.0, -100.0))
        have = rates(found, length, own)
        have = tuple(have[k]["number"] for k in ("islets", "teeth", "ponds", "notches"))
        print(name, have, "as wanted" if have == want else f"WRONG, wanted {want}")
        assert have == want


def closeup(out, today, new, *at):
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import g2_tiles_round as g
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    maps = [np.load(f).astype(np.float64) for f in (today, new)]
    found = [count(z)[0] for z in maps]

    def inside(f, lat, lon, kinds=("islets", "ponds")):
        return sum(int(((abs(a - lat) < 10) & (abs((b - lon + 180) % 360 - 180) < 15) & (np.isfinite(d) | (k in ("teeth", "notches")))).sum())
                   for k, (a, b, _, _, d) in f.items() if k in kinds)

    lat, lon = (int(v) for v in at) if at else max(
        ((a, b) for a in range(-50, 51, 5) for b in range(0, 360, 5)), key=lambda c: inside(found[0], *c))
    fig, ax = plt.subplots(2, 2, figsize=(20, 14))
    for x, (name, z, f) in enumerate(zip(("today", "new"), maps, found)):
        big, la = g.window(z, lat, lon)
        part, la = big[40:120, 60:180], la[40:120]
        ax[0, x].imshow(g.shade(big, g.window(z, lat, lon)[1])[40:120, 60:180], cmap="gray", vmin=0, vmax=1.2)
        ax[1, x].imshow(np.clip(part, -3000, 3000), cmap="terrain", vmin=-3000, vmax=3000)
        for q, c in ((ax[0, x], "c"), (ax[1, x], "k")):
            q.contour(part, [0], colors=c, linewidths=1.0)
            q.axis("off")
        ax[0, x].set_title(f"{name}: centre {lat}, {lon}; {inside(f, lat, lon)} specks, {inside(f, lat, lon, ("teeth", "notches"))} teeth and notches; below: heights -3 to 3 km", fontsize=14)
    plt.tight_layout()
    plt.savefig(out, dpi=55)
    print(out, lat, lon, [inside(f, lat, lon) for f in found])


def row_at(lat, south):
    return (lat > south) & (lat < south + 0.25)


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
    ap.add_argument("--closeup", nargs="+")
    ap.add_argument("--shapes", action="store_true")
    a = ap.parse_args()
    if a.closeup:
        return closeup(*a.closeup)
    if a.shapes:
        return shapes()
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
                f"{k} {r[k]['number']} ({r[k]['per_1000_km']:.3f} per 1000 km, {r[k]['one_pixel']} of one pixel, "
                f"{r[k]['area_per_km']:.2f} km2 per km, far {r[k]['far']})" for k in ("islets", "teeth", "ponds", "notches")))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
