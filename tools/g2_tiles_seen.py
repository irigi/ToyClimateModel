#!/usr/bin/env python3
"""P10 G2 (418): what a map changes for the climate model, against today's map of the same world. A record, no pass row.

  tools/g2_tiles_seen.py [--json out.json] NAME=OLD_WORLD/FIELD,NEW_WORLD/FIELD [...]
      FIELD is raster (base without texture) or relief (finished), or owner: every pixel has the height of the tile
      that owns it (moment.csv and shifted_cell.npy), hard edges.
  tools/g2_tiles_seen.py --picture OUT.jpg EARTH SEED,TODAY,ROUND1,ROUND2 [...]
      The first fixed place of each seed: today, round one, round two, and Earth's three places.

Heights and max(height, 0) (what the model reads for the ground) cut to T42: root mean square and largest difference,
over the globe and over today's land; the land share of the full map; the 64 x 128 cells that are more than half land in
one map only; change of the means over the 470 km areas; false relief of the base (the row of g2_tiles_round.py).
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import g2_tiles_round as g  # noqa: E402


def field(spec):
    world, name = spec.rsplit("/", 1)
    if name == "owner":
        return world, g.tiles(world)[0][g.load(world, "shifted_cell").astype(int)]
    return world, g.load(world, name)


def cells(z, w):
    """Land share of the T42 cells: Gaussian rows, 128 columns."""
    nlat, nlon = z.shape
    x, gw = np.polynomial.legendre.leggauss(64)
    edge = np.concatenate([[1.0], 1 - np.cumsum(gw[::-1])])  # sine of the rows' borders, from the north
    s = np.sin(np.radians(90 - (np.arange(nlat) + 0.5) * 180 / nlat))
    i = np.clip(np.searchsorted(-edge, -s, side="right") - 1, 0, 63)
    j = np.round((np.arange(nlon) + 0.5) * 128 / nlon).astype(int) % 128  # centred on 0, as the model's points
    k = (i[:, None] * 128 + j[None, :]).ravel()
    a = np.bincount(k, w.ravel(), 64 * 128)
    return np.bincount(k, (w * (z > 0)).ravel(), 64 * 128) / a, a


def differences(a, b, w, over):
    d = g.truncated(b, w) - g.truncated(a, w)
    k = np.unravel_index(np.argmax(np.abs(np.where(over, d, 0))), d.shape)
    n = d.shape[0]
    return dict(rms=float(np.sqrt((w * d * d)[over].sum() / w[over].sum())), largest=float(d[k]),
                at=[90 - (k[0] + 0.5) * 180 / n, (k[1] + 0.5) * 180 / n])


def seen(old, new):
    (wo, a), (wn, b) = field(old), field(new)
    w = g.areas(a.shape[0])
    every, land = np.ones(a.shape, bool), a > 0
    ca, area = cells(a, w)
    cb, _ = cells(b, w)
    flip = (ca > 0.5) != (cb > 0.5)
    tile, x, near = g.tiles(wo)
    from scipy.spatial import cKDTree
    c = g.coarse_centres(x, near)
    n = a.shape[0]
    la = np.radians(90 - (np.arange(n) + 0.5) * 180 / n)[:, None]
    lo = np.radians((np.arange(2 * n) + 0.5) * 180 / n)[None, :]
    p = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.broadcast_to(np.sin(la), a.shape)], -1)
    k = cKDTree(c).query(p.reshape(-1, 3))[1].reshape(a.shape)
    values = tile[g.load(wo, "cell").astype(int)]
    size = np.bincount(k.ravel(), w.ravel(), len(c))
    d = {n: g.region_means(b, k, w, len(c)) - g.region_means(v, k, w, len(c)) for n, v in (("tiles", values), ("today", a))}
    out = dict(old=old, new=new, t42=differences(a, b, w, every), t42_land=differences(a, b, w, land),
               ground=differences(np.maximum(a, 0), np.maximum(b, 0), w, every),
               ground_land=differences(np.maximum(a, 0), np.maximum(b, 0), w, land),
               land=[float((w * (v > 0)).sum()) for v in (a, b)], t42_cells_land=[int((v > 0.5).sum()) for v in (ca, cb)],
               t42_land_area=[float(area[v > 0.5].sum()) for v in (ca, cb)], cells_changed=int(flip.sum()),
               cells_changed_area=float(area[flip].sum()),
               areas={n: dict(rms=float(np.sqrt((size * v * v).sum() / size.sum())), largest=float(v[np.argmax(np.abs(v))]))
                      for n, v in d.items()},
               mean=[float((w * v).sum()) for v in (a, b)])
    if new.endswith("owner"):
        out["false_relief"] = [0.0, 0.0]  # a tile's own height
    else:
        out["false_relief"] = g.false_relief(wn, "shifted_cell")
    return out


def picture(out, earth, worlds):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    e = np.load(pathlib.Path(earth) / "etopo_q.npy").astype(np.float64)
    fig, ax = plt.subplots(2 * len(worlds), 4, figsize=(32, 12 * len(worlds)))
    for y, text in enumerate(worlds):
        seed, *dirs = text.split(",")
        place = g.PLACES[int(seed)][0]
        maps = [(f"seed {seed}, {n}", g.load(d, "relief"), place) for n, d in zip(("today", "round one", "round two"), dirs)]
        for x, (name, z, at) in enumerate(maps + [("Earth (ETOPO)", e, g.EARTH[y % len(g.EARTH)])]):
            a, la = g.window(z, *at)
            ax[2 * y, x].imshow(g.shade(a, la), cmap="gray", vmin=0, vmax=1.2)
            ax[2 * y + 1, x].imshow(np.clip(a, -6000, 6000), cmap="terrain", vmin=-6000, vmax=6000)
            for q, c in ((ax[2 * y, x], "c"), (ax[2 * y + 1, x], "k")):
                q.contour(a, [0], colors=c, linewidths=0.9)
                q.axis("off")
            ax[2 * y, x].set_title(f"{name}: centre {at[0]}, {at[1]}", fontsize=15)
    plt.tight_layout()
    plt.savefig(out, dpi=50)


def main():
    res, out, args = {}, None, sys.argv[1:]
    if args[:1] == ["--picture"]:
        return picture(args[1], args[2], args[3:])
    if args[:1] == ["--json"]:
        out, args = args[1], args[2:]
    if not args:
        sys.exit(__doc__)
    for a in args:
        name, pair = a.split("=", 1)
        res[name] = r = seen(*pair.split(","))
        f = lambda d: f"{d['rms']:.0f} / {d['largest']:+.0f} at {d['at'][0]:.0f},{d['at'][1]:.0f}"  # noqa: E731
        print(f"{name}: T42 {f(r['t42'])}; on land {f(r['t42_land'])}; ground {f(r['ground'])}; on land {f(r['ground_land'])}; "
              f"land {r['land'][0]:.4f} {r['land'][1]:.4f}; cells {r['t42_cells_land']} changed {r['cells_changed']} "
              f"({100 * r['cells_changed_area']:.2f} %); areas against tiles {r['areas']['tiles']['rms']:.0f} {r['areas']['tiles']['largest']:+.0f}, "
              f"against today {r['areas']['today']['rms']:.0f} {r['areas']['today']['largest']:+.0f}; false {100 * sum(r['false_relief']):.2f} %; mean {r['mean'][1] - r['mean'][0]:+.1f}")
    if out:
        pathlib.Path(out).write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
