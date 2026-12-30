#!/usr/bin/env python3
"""P10 G2: the fine relief without the plate tiles (questions 413 to 416, round three) against its pass rule, beside today's
(docs/plans/p10-g2-relief.md, section 8f; the rule, the places and the fit are fixed there).

  tools/g2_tiles_round.py table --earth EARTH --pair OLD NEW [--pair OLD NEW ...] [--json out.json]
      OLD and NEW are world folders of the same history (moment.csv in OLD), with relief/*.npy of `toyclim world remap`
      without and with --centres. Every row of the rule per world, and what is only printed.
  tools/g2_tiles_round.py false WORLD [...]
      Only the share of false relief in the base.
  tools/g2_tiles_round.py fit EARTH ZERO HALF ONE [CHECK]
      The texture's two factors on Earth. EARTH: folder of `world earth-moment` (etopo_q.npy); ZERO, HALF and ONE:
      folders of its remap (--steps ab) with --centres 0,0, 0.5,0.5 and 1,1; CHECK: the same with the factors found.
  tools/g2_tiles_round.py earth EARTH NEW [--json out.json]
      Record: the tile means of Earth's map through the new steps against ETOPO's.
  tools/g2_tiles_round.py pictures OUT.jpg EARTH SEED OLD NEW
      The seed's three fixed places, today and new, and Earth's three at the same scale.
  tools/g2_tiles_round.py worst OUT.jpg SEED OLD NEW
      Today and new where the finished maps differ most after cutting both to T42.
"""
import argparse
import csv
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import g2_etopo_spectrum as spec  # noqa: E402
from g2_grid_test import continental, edge_ratio, run, slope  # noqa: E402

# centre latitude and longitude of the windows of 40 by 60 degrees (section 8f, fixed before the maps)
PLACES = {1: [(-5, 280), (0, 330), (20, 140)], 2: [(0, 280), (-30, 240), (10, 210)],
          3: [(-30, 200), (40, 130), (30, 170)]}
EARTH = [(-20, 290), (30, 90), (0, 120)]
# the fit of the texture: patch size [points of 0.25 deg], band [km], and how near the check must come
FIT_N, FIT_BAND, FIT_NEAR = 48, (56.0, 235.0), 0.05


def load(world, name):
    """A map of the last remap; refused if it is left from an older one that ran more steps."""
    d = pathlib.Path(world) / "relief"
    step = {"detail": "b_detail", "relief": "c_erosion"}.get(name)
    if step and step not in json.loads((d / "remap.json").read_text()):
        sys.exit(f"{d}: the last remap did not make {name}.npy")
    return np.load(d / f"{name}.npy").astype(np.float64)


def areas(nlat):
    """Share of the sphere of a pixel, per row (as `FineGrid::row_area`), on the whole grid."""
    s = np.sin(np.radians(np.linspace(90, -90, nlat + 1)))
    return np.repeat(((s[:-1] - s[1:]) / 2 / (2 * nlat))[:, None], 2 * nlat, 1)


def quantile(v, w, q):
    o = np.argsort(v)
    c = np.cumsum(w[o])
    return float(v[o][min(np.searchsorted(c, q * c[-1]), v.size - 1)])


def region_means(z, cell, w, n):
    a = np.bincount(cell.ravel(), w.ravel(), n)
    s = np.bincount(cell.ravel(), (w * z).ravel(), n)
    return np.divide(s, a, out=np.full(n, np.nan), where=a > 0)


def tiles(world):
    """Height, position and neighbours of every tile (a list of index arrays)."""
    from scipy.spatial import cKDTree
    with open(pathlib.Path(world) / "moment.csv") as f:
        rows = list(csv.DictReader(f))
    z = np.array([float(r["elevation_m"]) for r in rows])
    la, lo = (np.radians([float(r[k]) for r in rows]) for k in ("lat_deg", "lon_deg"))
    x = np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]
    d, i = cKDTree(x).query(x, 7)
    # six neighbours, five at the twelve corners; the second ring starts at 1.7 spacings
    ok = d[:, 1:] < 1.35 * d[:, 3:4]
    assert ok.sum() == 6 * len(z) - 12, "neighbours of the icosphere"
    return z, x, [i[k, 1:][ok[k]] for k in range(len(z))]


def pieces(mask):
    """Labels of the connected pieces (over pixel sides, round the globe) and their sizes in pixels."""
    from scipy import ndimage
    lab, n = ndimage.label(mask)
    root = np.arange(n + 1)

    def find(a):
        while root[a] != a:
            a = root[a]
        return a

    for a, b in zip(lab[:, 0], lab[:, -1]):
        if a and b:
            a, b = find(a), find(b)
            root[max(a, b)] = min(a, b)
    lab = np.array([find(a) for a in range(n + 1)])[lab]
    size = np.bincount(lab.ravel(), minlength=n + 1)
    size[0] = 0
    return lab, size


def one_tile(z, near, relief, owner, w):
    """One-tile lakes and islands of the history, and how many are still there: the pixels the tile owns on its own side
    of sea level make up a quarter of a mean tile."""
    n = len(z)
    up = z > 0
    alone = np.array([(up[k] != up[a]).all() for k, a in enumerate(near)])
    out = {}
    for name, side, sign in (("lakes", ~up, relief <= 0), ("islands", up, relief > 0)):
        own = np.bincount(owner[sign], w[sign], n) * n
        k = alone & side
        out[name] = [int(k.sum()), int((own[k] >= 0.25).sum())]
    return out


def truncated(z, w, top=42):
    """The field cut to spherical harmonics up to degree `top` (triangular)."""
    nlat, nlon = z.shape
    x = np.sin(np.radians(90 - (np.arange(nlat) + 0.5) * 180 / nlat))
    c = np.sqrt(1 - x * x)
    f = np.fft.rfft(z, axis=1)[:, : top + 1] / nlon
    g = np.zeros((nlat, nlon // 2 + 1), complex)
    area = w[:, 0] * nlon  # sums to one
    mm = np.ones(nlat)  # P_mm, mean square over the sphere 1 with exp(i m lon)
    for m in range(top + 1):
        if m:
            mm = mm * c * np.sqrt((2 * m + 1) / (2 * m))
        before, p = np.zeros(nlat), mm
        for l in range(m, top + 1):
            g[:, m] += p * (area * p * f[:, m]).sum()
            if l < top:
                a = np.sqrt((2 * l + 3) * (2 * l + 1) / ((l + 1 - m) * (l + 1 + m)))
                b = np.sqrt((2 * l + 3) * (l - m) * (l + m) / ((2 * l - 1) * (l + 1 - m) * (l + 1 + m))) if l > m else 0.0
                before, p = p, a * x * p - b * before
    return np.fft.irfft(g * nlon, nlon, axis=1)


def numbers(z, cell, crust, w):
    """The rows of one map; the lists end up beside those of the other map."""
    s, lat = slope(z)
    land = (z > 0) & (np.abs(np.degrees(lat)) <= 60)[:, None]
    r = run(z, cell, crust)
    beta = {("sea" if k == "ocean" else k): v["beta"] for k, v in spec.measure(z, "", 56, 470).items()}
    _, size = pieces(z > 0)
    return dict(
        edges={k: {q or "all": v["ratio" + (q and "_" + q)] for q in ("", "margin", "interior")}
               for k, v in r["edges"].items()},
        excess={k: {q: v["excess_decades"][q] for q in ("d/1", "d/2")} for k, v in r["spectrum"].items()},
        beta=beta, slope=[quantile(s[land], w[land], q) for q in (0.5, 0.9)],
        heights=[quantile(z.ravel(), w.ravel(), q) for q in (0.01, 0.99)],
        range=[float(z.min()), float(z.max())], land=float(w[z > 0].sum()), mean=float((w * z).sum()),
        water=float((w * np.maximum(-z, 0)).sum()),
        islands=[int((size == 1).sum()), int((size > 0).sum())])


def coarse_centres(x, near):
    """The centres of the icosphere one level coarser: the first quarter of the grid's order, checked by their distances."""
    n = (len(x) - 2) // 4 + 2
    from scipy.spatial import cKDTree
    d = cKDTree(x[:n]).query(x[:n], 2)[0][:, 1]
    fine = np.array([np.linalg.norm(x[k] - x[near[k]], axis=1).mean() for k in range(n)])
    assert (np.abs(d / fine - 2) < 0.35).all(), "the coarser icosphere's centres"
    return x[:n]


def area_error(z, x, near, values, w):
    """The means over the 470 km areas minus those of the tiles' values there [m]."""
    from scipy.spatial import cKDTree
    c = coarse_centres(x, near)
    nlat = z.shape[0]
    la = np.radians(90 - (np.arange(nlat) + 0.5) * 180 / nlat)[:, None]
    lo = np.radians((np.arange(2 * nlat) + 0.5) * 180 / nlat)[None, :]
    p = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.broadcast_to(np.sin(la), z.shape)], -1)
    k = cKDTree(c).query(p.reshape(-1, 3))[1].reshape(z.shape)
    d = region_means(z, k, w, len(c)) - region_means(values, k, w, len(c))
    size = np.bincount(k.ravel(), w.ravel(), len(c))
    return dict(rms=float(np.sqrt((size * d * d).sum() / size.sum())), largest=float(d[np.argmax(np.abs(d))]))


def differences(a, b, w, over):
    """b minus a after cutting both to T42, over the pixels `over`: root mean square, largest and its latitude and longitude."""
    d = truncated(b, w) - truncated(a, w)
    k = np.unravel_index(np.argmax(np.abs(np.where(over, d, 0))), d.shape)
    n = d.shape[0]
    return dict(rms=float(np.sqrt((w * d * d)[over].sum() / w[over].sum())), largest=float(d[k]),
                at=[90 - (k[0] + 0.5) * 180 / n, (k[1] + 0.5) * 180 / n])


def totals(z, crust, w):
    """The world's totals of a map: land and water volume, mean height (metres over the globe), continental share."""
    return dict(land=float((w * np.maximum(z, 0)).sum()), water=float((w * np.maximum(-z, 0)).sum()),
                mean=float((w * z).sum()), continental=float(w[crust].sum()))


def false_relief(world, owner, by=100.0, field="raster"):
    """Shares of the globe where the base (no texture) lies more than `by` metres above and below the range of all tiles
    within two rings of the tile that owns the pixel."""
    tile, _, near = tiles(world)
    lo, hi = tile, tile
    for _ in range(2):
        lo = np.array([min(lo[k], lo[a].min()) for k, a in enumerate(near)])
        hi = np.array([max(hi[k], hi[a].max()) for k, a in enumerate(near)])
    z = load(world, field)
    k = load(world, owner).astype(np.int64)
    w = areas(z.shape[0])
    return [float(w[z > hi[k] + by].sum()), float(w[z < lo[k] - by].sum())]


def compare(old, new, earth):
    cell = load(old, "cell").astype(np.int64)
    assert (cell == load(new, "cell")).all(), f"{old} and {new} have different tiles"
    owner = load(new, "shifted_cell").astype(np.int64)
    crust = continental(old)
    tile, x, near = tiles(old)
    a, b = load(old, "relief"), load(new, "relief")
    w = areas(a.shape[0])
    o, n = numbers(a, cell, crust, w), numbers(b, cell, crust, w)
    own = {k: {q or "all": v["ratio" + (q and "_" + q)] for q in ("", "margin", "interior")}
           for k, v in edge_ratio(b, owner, crust).items()}
    rows = []

    def row(name, value, limit, ok, today=None):
        rows.append(dict(row=name, today=today, new=value, limit=limit, met=bool(ok)))

    for k in ("land", "sea"):
        v = n["edges"][k]["all"]
        row(f"steep on tile edges, all, {k}", v, "<= 1.10", v <= 1.10, o["edges"][k]["all"])
    for k in ("land", "sea"):
        row(f"steep on own outlines, interior, {k}", own[k]["interior"], "<= 1.10", own[k]["interior"] <= 1.10)
    for k in ("land", "sea"):
        for q in ("d/1", "d/2"):
            v = n["excess"][k][q]
            row(f"spectrum at {q}, {k}", v, "within 0.08", abs(v) <= 0.08, o["excess"][k][q])
    for q, u, v in zip((50, 90), o["slope"], n["slope"]):
        row(f"land slope {q} %" + (", old rule, printed only" if q == 50 else ""), v, ">= 0.9 x today", v >= 0.9 * u, u)
    u, v = o["slope"][0], n["slope"][0]
    row("land slope 50 %, the rule (owner, 30 Dec)", v, f">= Earth's {earth:.4f}, no further from it than today",
        v >= earth and abs(v - earth) <= abs(u - earth), u)
    for k in ("land", "sea"):
        u, v = o["beta"][k], n["beta"][k]
        row(f"spectrum slope 56-470 km, {k}", v, ">= 0.9 x today", v >= 0.9 * u, u)
    (lo0, hi0), (lo1, hi1) = o["heights"], n["heights"]
    row("lowest 1 % [m]", lo1, "<= today + 300", lo1 <= lo0 + 300, lo0)
    row("highest 1 % [m]", hi1, ">= today - 300", hi1 >= hi0 - 300, hi0)
    u, v = sum(false_relief(old, "cell")), sum(false_relief(new, "shifted_cell"))
    row("false relief, share of the globe", v, "<= 0.005", v <= 0.005, u)
    remap = json.loads((pathlib.Path(new) / "relief" / "remap.json").read_text())["a_raster"]
    # the world's totals against the tiles' (round three); today's map has the tiles' crust type itself
    want, had = totals(tile[cell], crust[cell], w), totals(a, crust[cell], w)
    have = totals(b, load(new, "continental") > 0.5, w)
    for key, name, limit in (("water", "water volume", 1e-6), ("land", "land volume", 1e-6), ("continental", "continental area", 1e-5)):
        u, v = (abs(t[key] / want[key] - 1) for t in (had, have))
        row(f"{name}, relative error", v, f"<= {limit:.0e}", v <= limit, u)
    u, v = (abs(t["mean"] - want["mean"]) for t in (had, have))
    row("mean height of the world, error [m]", v, "<= 0.01", v <= 0.01, u)
    printed = dict(
        bound_excess_max=remap["report"]["bound_excess_max"],
        highest=dict(tiles=quantile(tile[cell].ravel(), w.ravel(), 0.99), today=hi0, new=hi1,
                     today_base=quantile(load(old, "raster").ravel(), w.ravel(), 0.99),
                     new_base=quantile(load(new, "raster").ravel(), w.ravel(), 0.99)),
        false_relief=[false_relief(old, "cell"), false_relief(new, "shifted_cell")],
        false_before_totals=false_relief(new, "shifted_cell", field="base"),
        t42=differences(a, b, w, np.ones(a.shape, bool)), t42_land=differences(a, b, w, a > 0),
        area_means=[area_error(z, x, near, tile[cell], w) for z in (a, b)], totals=dict(tiles=want, today=had, new=have),
        land=[float(w[tile[cell] > 0].sum()), o["land"], n["land"]],
        water=[float((w * np.maximum(-tile[cell], 0)).sum()), o["water"], n["water"]],
        mean=[float((w * tile[cell]).sum()), o["mean"], n["mean"]], range=[o["range"], n["range"]],
        margin_edges={k: [o["edges"][k]["margin"], n["edges"][k]["margin"]] for k in ("land", "sea")},
        interior_edges={k: [o["edges"][k]["interior"], n["edges"][k]["interior"]] for k in ("land", "sea")},
        own_all={k: own[k]["all"] for k in own}, one_pixel_islands=[o["islands"], n["islands"]],
        one_tile_today=one_tile(tile, near, a, cell, w), one_tile_new=one_tile(tile, near, b, owner, w),
        owned=remap["centres"]["owned"], shift={k: remap["centres"][k] for k in ("shift_rms", "shift_max", "steepness_max")},
        held=remap["totals"], texture=remap["centres"]["settings"]["texture"])
    return dict(old=str(old), new=str(new), rows=rows, printed=printed)


def table(pairs, earth, out):
    e = np.load(pathlib.Path(earth) / "etopo_q.npy").astype(np.float64)
    s, lat = slope(e)
    land = (e > 0) & (np.abs(np.degrees(lat)) <= 60)[:, None]
    median = quantile(s[land], areas(e.shape[0])[land], 0.5)
    res = [compare(*p, median) for p in pairs]
    f = lambda v: "-" if v is None else f"{v:.1e}" if 0 < abs(v) < 1e-4 else f"{v:.4f}" if abs(v) < 0.1 else f"{v:.2f}" if abs(v) < 100 else f"{v:.0f}"  # noqa: E731
    print("| row | limit | " + " | ".join(f"{pathlib.Path(r['new']).name}: today, new" for r in res) + " |")
    print("|---" * (2 + len(res)) + "|")
    for i, r in enumerate(res[0]["rows"]):
        q = [x["rows"][i] for x in res]
        print(f"| {r['row']} | {r['limit']} | "
              + " | ".join(f"{f(x['today'])}, {f(x['new'])} {'met' if x['met'] else '**missed**'}" for x in q) + " |")
    for r in res:
        print(pathlib.Path(r["new"]).name, json.dumps(r["printed"]))
    if out:
        pathlib.Path(out).write_text(json.dumps(res, indent=1) + "\n")


def band_power(z, classes):
    """Mean power in FIT_BAND over the patches of each class; `classes` by the patches' order (from ETOPO)."""
    out = {"land": [], "sea": []}
    for (_, _, p, dx), c in zip(patches(z), classes):
        if c:
            k, s = spec.spectrum(p, dx)
            m = (1 / k >= FIT_BAND[0]) & (1 / k <= FIT_BAND[1])
            out[c].append((s[m] * k[m]).sum())
    return {c: float(np.mean(v)) for c, v in out.items()}


def patches(z):
    n, spec.N = spec.N, FIT_N
    try:
        return spec.patches(z)
    finally:
        spec.N = n


def fit(earth, zero, middle, one, check=None):
    e = np.load(pathlib.Path(earth) / "etopo_q.npy").astype(np.float64)
    share = [(p > 0).mean() for _, _, p, _ in patches(e)]
    classes = ["land" if v >= 0.9 else "sea" if v <= 0.1 else None for v in share]
    want = band_power(e, classes)
    print("patches", {c: classes.count(c) for c in ("land", "sea")}, "ETOPO", want)
    p0, p1, half = (band_power(z, classes) for z in (load(f, "detail") for f in (zero, one, middle)))
    out = {}
    for c in ("land", "sea"):
        # P(f) = p0 + q f + r f^2 through 0, 1/2 and 1 (the map is linear in f but for the factors that hold the volumes)
        r = 2 * (p0[c] + p1[c] - 2 * half[c])
        q = p1[c] - p0[c] - r
        disc = q * q - 4 * r * (p0[c] - want[c])
        out[c] = float((-q + np.sqrt(disc)) / (2 * r)) if disc >= 0 else None
        print(f"{c}: power / ETOPO's without texture {p0[c] / want[c]:.3f}, with the table's {p1[c] / want[c]:.3f}; factor {out[c]}")
    ok = all(v is not None and 0 < v < 2 for v in out.values())
    print("factors between 0 and 2:", ok)
    if check:
        have = band_power(load(check, "detail"), classes)
        near = {c: have[c] / want[c] for c in have}
        print("check, power / ETOPO's:", near, "settled:", ok and all(abs(v - 1) <= FIT_NEAR for v in near.values()))


def earth_record(earth, new, out):
    e = np.load(pathlib.Path(earth) / "etopo_q.npy").astype(np.float64)
    cell = load(new, "cell").astype(np.int64)
    w = areas(e.shape[0])
    n = int(cell.max()) + 1
    want = region_means(e, cell, w, n)
    res = {}
    for f in ("raster", "relief"):
        d = region_means(load(new, f), cell, w, n) - want
        res[f] = dict(rms=float(np.sqrt(np.nanmean(d**2))), mean=float(np.nanmean(d)),
                      p50=float(np.nanmedian(np.abs(d))), p95=float(np.nanpercentile(np.abs(d), 95)),
                      max=float(np.nanmax(np.abs(d))),
                      sea_level_side_changed=int(((region_means(load(new, f), cell, w, n) > 0) != (want > 0)).sum()))
        z = load(new, f)
        res[f]["land"] = [float(w[e > 0].sum()), float(w[z > 0].sum())]
    print(json.dumps(res, indent=1))
    if out:
        pathlib.Path(out).write_text(json.dumps(res, indent=1) + "\n")


def window(z, lat, lon):
    """40 by 60 degrees around the place, and the latitudes of its rows."""
    per = z.shape[0] // 180
    i, j = (90 - lat - 20) * per, (lon - 30) * per
    rows = np.arange(i, i + 40 * per)
    return np.take(z, np.arange(j, j + 60 * per), 1, mode="wrap")[rows], np.radians(90 - (rows + 0.5) / per)


def shade(a, lat):
    gy, gx = np.gradient(a, np.pi / 180 / 4 * 6.371e6)
    gx = gx / np.cos(lat)[:, None]
    k = 25
    return (0.5 * k * gx + 0.5 * k * gy + 0.7) / np.sqrt(1 + (k * gx) ** 2 + (k * gy) ** 2)


def pictures(out, earth, seed, old, new):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    maps = [(f"seed {seed}, today", load(old, "relief"), PLACES[seed]), (f"seed {seed}, new", load(new, "relief"), PLACES[seed]),
            ("Earth (ETOPO)", np.load(pathlib.Path(earth) / "etopo_q.npy").astype(np.float64), EARTH)]
    fig, ax = plt.subplots(6, 3, figsize=(27, 38))
    for x, (name, z, places) in enumerate(maps):
        for y, (lat, lon) in enumerate(places):
            a, la = window(z, lat, lon)
            hill, height = ax[2 * y, x], ax[2 * y + 1, x]
            hill.imshow(shade(a, la), cmap="gray", vmin=0, vmax=1.2)
            height.imshow(np.clip(a, -6000, 6000), cmap="terrain", vmin=-6000, vmax=6000)
            for q in (hill, height):
                q.contour(a, [0], colors="c" if q is hill else "k", linewidths=0.9)
                q.set_title(f"{name}: centre {lat}, {lon}" + ("" if q is hill else ", heights -6 to 6 km"), fontsize=12)
                q.axis("off")
    plt.tight_layout()
    plt.savefig(out, dpi=58)


def worst(out, seed, old, new):
    """Today and new where they differ most at T42."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    a, b = load(old, "relief"), load(new, "relief")
    d = differences(a, b, areas(a.shape[0]), np.ones(a.shape, bool))
    lat, lon = d["at"]
    at = int(np.clip(round(lat), -70, 70)), int(round(lon)) % 360
    fig, ax = plt.subplots(2, 2, figsize=(18, 13))
    for x, (name, world) in enumerate((("today", old), ("new", new))):
        z, la = window(load(world, "relief"), *at)
        ax[0, x].imshow(shade(z, la), cmap="gray", vmin=0, vmax=1.2)
        ax[1, x].imshow(np.clip(z, -6000, 6000), cmap="terrain", vmin=-6000, vmax=6000)
        for q, c in ((ax[0, x], "c"), (ax[1, x], "k")):
            q.contour(z, [0], colors=c, linewidths=0.9)
            q.plot(((lon - at[1] + 180) % 360 - 180 + 30) * 4 - 0.5, (at[0] + 20 - lat) * 4 - 0.5, "o", ms=26, mfc="none", mec="r", mew=2)
            q.axis("off")
        ax[0, x].set_title(f"seed {seed}, {name}: largest T42 difference {d['largest']:+.0f} m at {lat:.1f}, {lon:.1f} (red)", fontsize=12)
    plt.tight_layout()
    plt.savefig(out, dpi=58)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    p = sub.add_parser("table")
    p.add_argument("--earth", required=True)
    p.add_argument("--pair", nargs=2, action="append", required=True)
    p.add_argument("--json")
    p = sub.add_parser("false")
    p.add_argument("worlds", nargs="+")
    p = sub.add_parser("fit")
    p.add_argument("folders", nargs="+")
    p = sub.add_parser("earth")
    p.add_argument("earth")
    p.add_argument("new")
    p.add_argument("--json")
    p = sub.add_parser("pictures")
    p.add_argument("out")
    p.add_argument("earth")
    p.add_argument("seed", type=int)
    p.add_argument("old")
    p.add_argument("new")
    p = sub.add_parser("worst")
    p.add_argument("out")
    p.add_argument("seed", type=int)
    p.add_argument("old")
    p.add_argument("new")
    a = ap.parse_args()
    if a.what == "false":
        for f in a.worlds:
            new = (pathlib.Path(f) / "relief" / "shifted_cell.npy").exists()
            print(f, "above, below the tiles' range:", false_relief(f, "shifted_cell" if new else "cell"))
    elif a.what == "worst":
        worst(a.out, a.seed, a.old, a.new)
    elif a.what == "table":
        table(a.pair, a.earth, a.json)
    elif a.what == "fit":
        fit(*a.folders)
    elif a.what == "earth":
        earth_record(a.earth, a.new, a.json)
    else:
        pictures(a.out, a.earth, a.seed, a.old, a.new)


if __name__ == "__main__":
    main()
