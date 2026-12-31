#!/usr/bin/env python3
"""P10 G2: how even and how patchy the roughness of a height map is, counted the same way on Earth and on generated worlds
(docs/plans/p10-g2-relief.md, section 8h; the words below are fixed there).

  tools/g2_plains.py [--json out.json] [--thirds] MAP.npy [MAP.npy ...]
      MAP: heights [m] on an equirectangular grid, row 0 north (relief.npy, etopo_q.npy, ...). Sea level is 0.
      --thirds: also three thirds of longitude, the scatter within one world.
  tools/g2_plains.py --shapes
      Made maps with known roughness (a test of this tool).
  tools/g2_plains.py --earth EARTH NEW [--ages age.3.6.xyz.bz2] [--estimate WORLD ...]
      What decides where Earth is rough. EARTH: folder of `world earth-moment` with etopo_q.npy; NEW: its remap, whose
      raster.npy is the base. Prints how much of the roughness each property explains, the law, how far patches reach, and
      what the law would give (an estimate at places and pixels, no map is made) on EARTH and on each WORLD's base.

  tools/g2_plains.py --check EARTH NEW
      Earth's map with `world remap --centres --plains`: does the texture give what the law asks for? (one number, section 8h)
  tools/g2_plains.py --flooded EARTH MAP.npy [MAP.npy ...]
      Share of rough low land that lies under water, on ETOPO and on each map of Earth (section 8i: how far lows are held up).
  tools/g2_plains.py --rows OUT.json EARTH OLD,TODAY,BEFORE,NEW [...]
      Every row of the pass rule for the new base, today, the form before and the new one side by side. OLD: the older form of
      the world (the rows of round three compare with it), TODAY: `generate --fine`. BEFORE and NEW: --plains and --height
      (section 8i), --height and --height --below-tops (8j), or TODAY again and --below-tops alone (8j with today's texture).
  tools/g2_plains.py --verdict JUDGED.json INFORMATION.json [...]
      Files of --rows, three worlds each: did the piece do its job on every judged world (8i: fewer ponds than today; 8j: false
      relief met, the world's totals exact), and which rows are met on all judged ones and missed on two of another group?
  tools/g2_plains.py --page OUT.jpg EARTH EARTH_REMAP TODAY BEFORE NEW
      Four places (a plain, a coast range, a high plateau, sea floor), each found by a rule on the base of BEFORE alone, that of
      Earth (EARTH_REMAP, with --plains) likewise: today, before, new and Earth, one scale in each row.
  tools/g2_plains.py --pictures OUT.jpg EARTH TODAY NEW LAT LON EARTH_LAT EARTH_LON
      20 by 30 degrees of a plain: base, today, new and Earth at the same scales.

Place: one of 12 000 points spread evenly over the globe, those within 60 degrees of the equator. Its roughness: the root mean
square of the heights within 120 km about their best plane. Land place: no pixel at or below sea level within 120 km; sea place:
no pixel above. (Coasts have their own counts, g2_coast_specks.py.)
- even: the roughness of 90 % of the places over that of 10 %. Small: the same bumps everywhere.
- patchy: the mean of |ln(roughness here / there)| over pairs of places of one kind 230 to 270 km apart.
- flat share: the share of land (pixels within 60 degrees) with a slope below 1 in 1000.
- calm inside: the median of the distances from the plane over their root mean square (0.67 for even bumps, less if a
  place is mostly flat with a few rough spots).
Regional relief of a tile (--earth): root mean square of the height differences to its neighbours OF THE SAME CRUST; at a
place the logarithms of the four nearest tiles, weighted by the inverse square of the distance.
"""
import argparse
import bz2
import csv
import json
import pathlib

import numpy as np
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from scipy.stats import norm

import g2_tiles_round as g
from g2_coast_specks import KM, points
from g2_grid_test import slope

RADIUS, PLACES, LAT, PAIR = 120.0, 12000, 60.0, (230.0, 270.0)
SHARES = (0.1, 0.25, 0.5, 0.75, 0.9)
LEVEL_5, DRAWS = 10242, 8  # tiles of the history; draws of the estimate
RELIEF_LOW, PATCH = 60.0, 2.0  # the law's lowest regional relief [m]; patches reach +-2 of their spread


def chord(km):
    return 2 * np.sin(km / KM / 2)


def places():
    """Points of a Fibonacci spiral: evenly spread and tied to no tile."""
    i = np.arange(PLACES) + 0.5
    z, a = 1 - 2 * i / PLACES, i * np.pi * (3 - 5**0.5)
    r = np.sqrt(1 - z * z)
    q = np.stack([r * np.cos(a), r * np.sin(a), z], 1)
    return q[np.abs(z) < np.sin(np.radians(LAT))]


class Circles:
    """The pixels within RADIUS of every place, with what the best plane needs."""

    def __init__(self, q, nlat):
        p, self.w = points(nlat).reshape(-1, 3), g.areas(nlat).ravel()
        near = cKDTree(p).query_ball_point(q, chord(RADIUS))
        self.n, self.count = len(q), np.array([len(a) for a in near])
        self.k, self.i = np.repeat(np.arange(self.n), self.count), np.concatenate([np.array(a, int) for a in near])
        east = np.cross([0, 0, 1.0], q)
        east /= np.linalg.norm(east, axis=1)[:, None]
        north, d = np.cross(q, east), (p[self.i] - q[self.k]) * KM / RADIUS
        self.a = np.stack([np.ones(len(d)), (d * east[self.k]).sum(1), (d * north[self.k]).sum(1)], 1)
        self.wi = self.w[self.i]
        m = np.array([[self.sum(self.wi * self.a[:, r] * self.a[:, c]) for c in range(3)] for r in range(3)])
        self.inverse, self.weight = np.linalg.inv(m.transpose(2, 0, 1)), self.sum(self.wi)

    def sum(self, v):
        return np.bincount(self.k, v, self.n)

    def plane(self, z):
        """The heights around every place, and its best plane: height there and rise over RADIUS to the east and north [m]."""
        v = z.ravel()[self.i]
        b = np.stack([self.sum(self.wi * self.a[:, r] * v) for r in range(3)], 1)
        return v, np.einsum("nij,nj->ni", self.inverse, b)

    def measure(self, z):
        """Roughness, height, lowest, highest [m] and "calm inside" of every place."""
        v, c = self.plane(z)
        off = np.abs(v - (self.a * c[self.k]).sum(1))
        rough = np.sqrt(self.sum(self.wi * off * off) / self.weight)
        start = np.cumsum(self.count) - self.count
        middle = off[np.lexsort((off, self.k))][start + self.count // 2]
        return rough, c[:, 0], np.minimum.reduceat(v, start), np.maximum.reduceat(v, start), middle / np.maximum(rough, 1e-9)


def pairs(q, low, high):
    """Pairs of places `low` to `high` km apart, and their distances."""
    p = cKDTree(q).query_pairs(chord(high), output_type="ndarray")
    d = 2 * KM * np.arcsin(np.linalg.norm(q[p[:, 0]] - q[p[:, 1]], axis=1) / 2)
    return p[d >= low], d[d >= low]


def log(v):
    return np.log(np.maximum(v, 1.0))  # below 1 m counts as 1 m


def spread(rough, over, near):
    """The counts of the places `over`."""
    if over.sum() < 20:
        return None
    s = np.quantile(rough[over], SHARES)
    p = near[over[near[:, 0]] & over[near[:, 1]]]
    y = log(rough)
    return dict(places=int(over.sum()), rough=[float(v) for v in s], even=float(s[4] / s[0]),
                patchy=float(np.abs(y[p[:, 0]] - y[p[:, 1]]).mean()) if len(p) else float("nan"))


def flat_share(s, land, w):
    return float(w[land & (s < 1e-3)].sum() / w[land].sum())


def count(z, circles, q, near, thirds=False):
    rough, _, low, high, calm = circles.measure(z)
    s, lat = slope(z)
    w = circles.w.reshape(z.shape)
    land = (z > 0) & (np.abs(np.degrees(lat)) <= LAT)[:, None]
    any_ = land.any()
    out = dict(flat=flat_share(s, land, w) if any_ else float("nan"),
               slope=[float(g.quantile(s[land], w[land], a)) if any_ else float("nan") for a in (0.5, 0.9)])
    lon = np.degrees(np.arctan2(q[:, 1], q[:, 0]))
    for name, side in (("land", low > 0), ("sea", high <= 0)):
        out[name] = spread(rough, side, near)
        if out[name]:
            out[name]["calm"] = float(np.median(calm[side]))
        if thirds:
            out[name + " thirds"] = [spread(rough, side & (lon >= a) & (lon < a + 120), near) for a in (-180, -60, 60)]
    return out


def show(name, r):
    print(f"{name}: flat share {r['flat']:.3f}, slope 50/90 % {r['slope'][0]:.5f} {r['slope'][1]:.5f}")
    for k, v in r.items():
        for part in v if isinstance(v, list) and "thirds" in k else [v] if k in ("land", "sea") else []:
            if part is None:
                print(f"  {k:12s} too few places")
                continue
            print(f"  {k:12s} {part['places']:5d} places, roughness 10/25/50/75/90 %",
                  *[f"{a:.1f}" for a in part["rough"]], f"m | even {part['even']:.2f} | patchy {part['patchy']:.3f}",
                  f"| calm inside {part['calm']:.3f}" if "calm" in part else "")


# ---- Earth: what decides where it is rough ----

def moment(folder):
    z, x, near = g.tiles(folder)
    with open(pathlib.Path(folder) / "moment.csv") as f:
        return z, x, near, np.array([r["continental"] == "1" for r in csv.DictReader(f)])


def relief(z, near, crust):
    """Regional relief of every tile [m]; a tile without a neighbour of its own crust has none (NaN)."""
    out = np.full(len(z), np.nan)
    for a, nb in enumerate(near):
        nb = nb[crust[nb] == crust[a]]
        out[a] = np.sqrt(np.mean((z[nb] - z[a]) ** 2)) if len(nb) else np.nan
    return out


class At:
    """Values of the tiles at other points: the four nearest, weighted by the inverse square of the distance."""

    def __init__(self, x, q):
        d, self.i = cKDTree(x).query(q, 4)
        w = 1 / np.maximum(d, 1e-3) ** 2
        self.w = w / w.sum(1)[:, None]

    def __call__(self, v):
        return (v[self.i] * self.w).sum(1)

    def relief(self, v):
        """In logarithms; tiles that have none are left out, and where no near tile has one it is the law's lowest."""
        has = np.isfinite(v)
        share = self(has.astype(float))
        y = self(np.log(np.where(has, np.maximum(v, 5.0), 1.0)))
        return np.where(share > 0, np.exp(y / np.where(share > 0, share, 1.0)), RELIEF_LOW)


def classes(v, n):
    return np.searchsorted(np.unique(np.quantile(v, np.linspace(0, 1, n + 1)[1:-1])), v, "right")


def explained(y, *by, n=6):
    """Share of the variance of y explained by its means in classes of `by`, corrected for their number."""
    k = np.zeros(len(y), int)
    for v in by:
        k = k * (n + 1) + classes(v, n)
    u, i = np.unique(k, return_inverse=True)
    mean = np.bincount(i, y) / np.bincount(i)
    return 1 - ((y - mean[i]) ** 2).sum() / ((y - y.mean()) ** 2).sum() * (len(y) - 1) / (len(y) - len(u))


def law(c, r, patch, top):
    """Earth's roughness [m] for a regional relief r and a patch value: c = (ln at 300 m, power, spread), kept in range."""
    return np.minimum(top[1], np.exp(c[0] + c[1] * np.log(np.clip(r, RELIEF_LOW, top[0]) / 300) + c[2] * patch))


def summary(y):
    return np.append(np.quantile(y, SHARES), 0.5 * np.log(np.mean(np.exp(2 * y))))


def fit(r, base, earth, patch, top):
    """The law whose larger-of-both with the base gives Earth's roughness in eight classes of regional relief."""
    k, made = classes(r, 8), lambda c: log(np.maximum(base, law(c, r, patch, top)))
    goal = np.array([summary(log(earth[k == i])) for i in range(8)])
    got = lambda c: np.array([summary(made(c)[:, k == i].ravel()) for i in range(8)])
    o = minimize(lambda c: ((got(c) - goal) ** 2).sum(), [4.2, 0.9, 1.0], method="Nelder-Mead",
                 options=dict(xatol=0.003, fatol=0.001, maxiter=150))
    for i in range(8):
        a = r[k == i]
        print(f"    relief {a.min():5.0f} to {a.max():5.0f} m: Earth", *[f"{v:4.0f}" for v in np.exp(goal[i])], "| law",
              *[f"{v:4.0f}" for v in np.exp(got(o.x)[i])], "| base median", f"{np.median(base[k == i]):.0f}")
    print(f"    law: {np.exp(o.x[0]):.1f} m at 300 m, power {o.x[1]:.3f}, spread {o.x[2]:.3f}; "
          f"misfit {np.sqrt(o.fun / goal.size):.3f} in the logarithm")
    return o.x


def fit_height(r, height, base, earth, top, law_8h):
    """The continental law with height (section 8i): the law of `fit` times (|height| / relief / its median)^power, the ratio
    kept to its middle three quarters; fitted alike, in five classes of relief by four of the ratio."""
    ratio = np.maximum(np.abs(height), 1) / np.clip(r, RELIEF_LOW, top[0])
    ends, middle = np.quantile(ratio, (0.125, 0.875)), np.median(ratio)
    y = np.log(np.clip(ratio, *ends) / middle)
    patch = np.clip(np.random.default_rng(1).standard_normal((20, len(r))), -PATCH, PATCH)
    k = classes(r, 5) * 10 + classes(ratio, 4)
    use = [u for u in np.unique(k) if (k == u).sum() >= 40]
    goal = np.array([summary(log(earth[k == u])) for u in use])
    with_height = lambda c: np.minimum(top[1], law(c, r, patch, (top[0], np.inf)) * np.exp(c[3] * y))

    def off(c):
        made = log(np.maximum(base, with_height(c)))
        return ((np.array([summary(made[:, k == u].ravel()) for u in use]) - goal) ** 2).sum()

    o = minimize(off, [4.2, 1.0, 0.85, 0.25], method="Nelder-Mead", options=dict(xatol=0.003, fatol=0.002, maxiter=250))
    print(f"    law with height: {np.exp(o.x[0]):.1f} m at 300 m, power {o.x[1]:.3f}, spread {o.x[2]:.3f}, power of the ratio "
          f"{o.x[3]:.3f}; ratio {ends[0]:.3f} to {ends[1]:.3f}, median {middle:.3f}; misfit {np.sqrt(o.fun / goal.size):.3f} "
          f"in {len(use)} classes, without height {np.sqrt(off([*law_8h, 0.0]) / goal.size):.3f}")


def flooded(earth, maps):
    """Land places by the mean height, with a roughness of 0.2 to 1 times it and a tilt that alone doesn't reach the sea: the
    share of their circles at or below sea level, and the skewness of their heights about the plane."""
    truth = np.load(pathlib.Path(earth) / "etopo_q.npy").astype(float)
    circles = Circles(places(), len(truth))
    for name, z in [("ETOPO", truth)] + [(m, np.load(m).astype(float)) for m in maps]:
        v, c = circles.plane(z)
        mean, d = circles.sum(circles.wi * v) / circles.weight, v - (circles.a * c[circles.k]).sum(1)
        rough = np.sqrt(circles.sum(circles.wi * d * d) / circles.weight)
        k = (mean > 0) & (np.hypot(c[:, 1], c[:, 2]) < mean) & (rough >= 0.2 * mean) & (rough < mean)
        wet = 100 * (circles.sum(circles.wi * (v <= 0)) / circles.weight)[k]
        skew = (circles.sum(circles.wi * d**3) / circles.weight / np.maximum(rough, 1) ** 3)[k]
        print(f"{name}: {k.sum()} places, under water {wet.mean():.2f} +- {wet.std() / len(wet) ** 0.5:.2f} %, "
              f"skewness {np.median(skew):+.2f}")


def ages(path, x):
    """Age of the ocean floor [Myr] at x (Mueller et al. 2008), not a number where there is none within 130 km."""
    rows = np.array([s.split()[:3] for s in bz2.open(path, "rt")], dtype=float)
    rows = rows[np.isfinite(rows[:, 2]) & (rows[:, 2] < 300)]
    la, lo = np.radians(rows[:, 1]), np.radians(rows[:, 0])
    d, i = cKDTree(np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]).query(x)
    return np.where(d < 130 / KM, rows[i, 2], np.nan)


def usable(world, tiles, size):
    """Refuses a remap the estimate can't read: another grid or number of tiles, another moment, a coasts step."""
    d = pathlib.Path(world) / "relief"
    remap = json.loads((d / "remap.json").read_text())
    if "a2_coasts" in remap or pathlib.Path(remap.get("moment", "moment.csv")).name != "moment.csv":
        raise SystemExit(f"{world}: made with the coasts step or from an older moment, not supported")
    if np.load(d / "raster.npy", mmap_mode="r").shape != size or len(g.tiles(tiles)[0]) != LEVEL_5:
        raise SystemExit(f"{world}: another grid than Earth's map, or not the 10 242 tiles the law is measured on")


def earth_record(earth, new, age_file, worlds):
    z, x, near, crust = moment(earth)
    size = np.load(pathlib.Path(earth) / "etopo_q.npy", mmap_mode="r").shape
    for world in [new, *worlds]:
        usable(world, earth if world == new else world, size)
    truth, base = np.load(pathlib.Path(earth) / "etopo_q.npy").astype(float), g.load(new, "raster")
    q = places()
    circles, at = Circles(q, len(truth)), At(x, q)
    rough, below = circles.measure(truth)[0], circles.measure(base)
    r, cont = at.relief(relief(z, near, crust)), at(crust.astype(float)) > 0.5
    margin = np.array([(crust[nb] != crust[a]).any() for a, nb in enumerate(near)])
    inside = ~margin[at.i].any(1)
    to = lambda mask: 2 * KM * np.arcsin(np.minimum(1, cKDTree(x[mask]).query(q)[0] / 2))
    by = {"height": below[1], "distance to a tile above 1500 m": to(z > 1500)}
    if age_file:
        by["age of the ocean floor"] = ages(age_file, q)
    top = (np.quantile(r[inside & cont], 0.98), np.quantile(rough[inside], 0.99))
    print(f"{len(q)} places, {(~inside).sum()} of them at a border between the crusts, left out of the law; "
          f"law kept to a relief of at most {top[0]:.0f} m and a roughness of at most {top[1]:.0f} m")
    rng, laws, near_pairs, km = np.random.default_rng(1), {}, *pairs(q, 230, 1200)
    patch = np.clip(rng.standard_normal((20, len(q))), -PATCH, PATCH)
    for name, k in (("continental", cont & inside), ("oceanic", ~cont & inside)):
        y = log(rough)
        print(f"  {name} crust, {k.sum()} places; explained of the logarithm of the roughness: regional relief "
              f"{explained(y[k], r[k]):.2f}")
        for a, v in by.items():
            ok = k & np.isfinite(v)
            if ok.sum() > 500 and not ("age" in a and name == "continental"):
                print(f"    {a}: alone {explained(y[ok], v[ok]):.2f}, with the relief {explained(y[ok], r[ok], v[ok]):.2f} "
                      f"(relief alone there {explained(y[ok], r[ok]):.2f})")
        left, c = np.zeros(len(q)), classes(r[k], 12)
        left[k] = y[k] - (np.bincount(c, y[k]) / np.maximum(np.bincount(c), 1))[c]
        p = k[near_pairs[:, 0]] & k[near_pairs[:, 1]]
        print(f"    left over: spread {left[k].std():.2f}; alike at", ", ".join(
            f"{a} to {b} km {(left[near_pairs[s, 0]] * left[near_pairs[s, 1]]).mean() / left[k].var():.2f}"
            for a, b in ((230, 300), (300, 450), (450, 650), (650, 900), (900, 1200)) for s in [p & (km >= a) & (km < b)]))
        laws[name] = fit(r[k], below[0][k], rough[k], patch[:, k], top)
        if name == "continental":
            fit_height(r[k], below[1][k], below[0][k], rough[k], top, laws[name])
    for name, k in (("continental", cont & ~inside), ("oceanic", ~cont & ~inside)):
        print(f"  border, {name}: roughness 10/50/90 % Earth", *np.quantile(rough[k], SHARES[::2]).round(),
              "| base", *np.quantile(below[0][k], SHARES[::2]).round(), "| law",
              *np.quantile(law(laws[name], r[k], patch[:, k], top), SHARES[::2]).round())
    for world in [new, *worlds]:
        estimate(world, earth if world == new else world, laws, top, q, circles)


def gradient(z):
    n = len(z)
    d = np.pi / n * KM * 1000
    lat = np.radians(90 - (np.arange(n) + 0.5) * 180 / n)[:, None]
    north = np.zeros_like(z)
    north[1:-1] = (z[2:] - z[:-2]) / (2 * d)
    return (np.roll(z, -1, 1) - np.roll(z, 1, 1)) / (2 * d * np.cos(lat)), north


def estimate(world, tiles, laws, top, q, circles):
    """What texture that fills the base up to the law would give: independent numbers at places and pixels, no map, no
    erosion; mean and spread of DRAWS draws, the same for every world. Slope and share of a circle of the texture are measured on the world's own detail of today."""
    z, x, near, crust = moment(tiles)
    base, detail = g.load(world, "raster"), g.load(world, "detail")
    n, p = len(base), points(len(base))
    w, lat = circles.w.reshape(base.shape), np.degrees(np.arcsin(p[..., 2]))
    here, calm = np.abs(lat) <= LAT, np.abs(lat) < 30
    texture = detail - base
    in_circle = np.sqrt((circles.measure(texture)[0] ** 2).mean() / (texture[here] ** 2).mean())
    gx, gy = gradient(texture)
    steep = np.sqrt((gx[calm] ** 2 + gy[calm] ** 2).mean() / (texture[calm] ** 2).mean() / 2)
    r, rough = relief(z, near, crust), circles.measure(base)
    pixels, near_pairs = p.reshape(-1, 3), pairs(q, *PAIR)[0]
    at_pixels, at_places = At(x, pixels), At(x, q)
    base_there = At(q, pixels).relief(rough[0])
    bx, by = gradient(base)
    land = (base > 0) & here

    def filled(at, patch, base_rough):
        v, c, s = at(patch), at(crust.astype(float)) > 0.5, at.relief(r)
        v = np.clip(v / v.std(), -PATCH, PATCH)
        goal = np.where(c, law(laws["continental"], s, v, top), law(laws["oceanic"], s, v, top))
        return np.sqrt(np.maximum(goal**2 - base_rough**2, 0))

    def crossed(t):
        return 100 * float((w * here * norm.cdf(-np.abs(base) / np.maximum(t, 1e-3))).sum())

    rng, got = np.random.default_rng(3), {}
    for _ in range(DRAWS):
        patch = rng.standard_normal(len(x))
        # neighbours a little alike, so that places 230 to 300 km apart are alike by about a third, as on Earth
        patch = patch + 0.12 * np.array([patch[a].sum() for a in near])
        size = filled(at_pixels, patch, base_there).reshape(base.shape) / in_circle * here
        s = np.hypot(bx + size * steep * rng.standard_normal(base.shape), by + size * steep * rng.standard_normal(base.shape))
        one = {"flat share": flat_share(s, land, w), "moved across sea level [% of the globe]": crossed(size)}
        one |= {f"land slope {100 * a:.0f} % [1/1000]": 1000 * g.quantile(s[land], w[land], a) for a in (0.5, 0.9)}
        total = np.hypot(rough[0], filled(at_places, patch, rough[0]))
        for name, side in (("land", rough[2] > 0), ("sea", rough[3] <= 0)):
            v = spread(total, side, near_pairs)
            if v:
                one |= {f"{name} roughness {k} % [m]": v["rough"][i] for i, k in ((0, 10), (2, 50), (4, 90))}
                one |= {f"{name} even": v["even"], f"{name} patchy": v["patchy"]}
        for k, v in one.items():
            got.setdefault(k, []).append(float(v))
    today = At(q, pixels)(circles.measure(texture)[0]).reshape(base.shape) / in_circle
    print(f"  ESTIMATE {world}, mean and spread of {DRAWS} draws; today moved across sea level: estimated alike "
          f"{crossed(today):.2f} %, counted {100 * float((w * here * ((detail > 0) != (base > 0))).sum()):.2f} %")
    for k, v in got.items():
        print(f"    {k}: {np.mean(v):.3f} +- {np.std(v):.3f}")


# ---- the round ----

def remap_of(world):
    return json.loads((pathlib.Path(world) / "relief" / "remap.json").read_text())


def form(world):
    """What the last remap of the world was made with: "today", "plains" or "height", with " below tops" (section 8j)."""
    j = remap_of(world)
    p = j.get("b_detail", {}).get("plains")
    name = "today" if p is None else "height" if "height" in p else "plains"
    tops = j["a_raster"].get("centres", {}).get("settings", {}).get("below_tops", False)
    return name + (" below tops" if tops else "")


FROZEN = dict(law=dict(at_300=72.7, power=1.075, spread=0.858), power=0.551, middle=2.302, range=[0.653, 5.214], lows=0.556)
TRIPLES = [("today", "plains", "height"), ("today", "height", "height below tops"), ("today", "today", "today below tops")]
SHORT = {"plains": "8h", "height": "8i", "today": "today", "height below tops": "8j", "today below tops": "8j, today's texture"}


def same_world(today, before, new):
    """Refuses maps of different worlds or bases, in another order, or made with trial constants."""
    if tuple(form(w) for w in (today, before, new)) not in TRIPLES:
        raise SystemExit(f"{today}, {before}, {new}: made with {[form(w) for w in (today, before, new)]}, not one of {TRIPLES}")
    for w in (before, new):
        p = remap_of(w).get("b_detail", {}).get("plains")
        if p and "height" in p and (p["height"] != FROZEN or p["seen"] != 0.5965 or not p["form"].startswith("relief and height")):
            raise SystemExit(f"{w}: not made with the constants of section 8i, or a world without sea")
    for w in (today, before):
        if (pathlib.Path(w) / "moment.csv").read_bytes() != (pathlib.Path(new) / "moment.csv").read_bytes():
            raise SystemExit(f"{w} and {new}: not the same world")
        if not (g.load(w, "base") == g.load(new, "base")).all():
            raise SystemExit(f"{w} and {new} have different bases before their volumes were held")


def check(earth, new):
    """The one number of section 8h: roughness after step b over what the law and the base make expected."""
    if form(new).startswith("today"):
        raise SystemExit(f"{new}: its last remap was not made with --plains")
    z, x, near, crust = moment(earth)
    q = places()
    base, detail, wanted = (g.load(new, f) for f in ("raster", "detail", "wanted"))
    circles, at = Circles(q, len(base)), At(x, q)
    margin = np.array([(crust[nb] != crust[a]).any() for a, nb in enumerate(near)])
    inside = ~margin[at.i].any(1)
    below = circles.measure(base)[0]
    here = g.load(new, "rough_base")
    square = (np.maximum(wanted, here) ** 2).ravel()[circles.i]
    expected = np.sqrt(circles.sum(circles.wi * square) / circles.weight)
    got, k = circles.measure(detail)[0], inside & (expected >= 1.5 * below)
    cont = at(crust.astype(float)) > 0.5
    print(f"{k.sum()} places; roughness after step b / expected: median {np.median(got[k] / expected[k]):.4f}, "
          f"continental {np.median((got / expected)[k & cont]):.3f}, oceanic {np.median((got / expected)[k & ~cont]):.3f}, "
          f"10 and 90 % {np.quantile(got[k] / expected[k], 0.1):.3f} {np.quantile(got[k] / expected[k], 0.9):.3f}")
    # the program's own roughness of the base against this tool's, at the places' nearest pixels
    near_pixel = cKDTree(points(len(base)).reshape(-1, 3)).query(q)[1]
    d = here.ravel()[near_pixel] / np.maximum(below, 1e-6)
    print(f"the program's roughness of the base over this tool's: median {np.median(d):.3f}, 5 and 95 % "
          f"{np.quantile(d, 0.05):.3f} {np.quantile(d, 0.95):.3f}")


def values(z, world, circles, q, near):
    """All numbers the rows need, of the map z of `world` (its base, or its finished map)."""
    import g2_coast_specks as c
    cell, crust, w = g.load(world, "cell").astype(np.int64), g.continental(world), g.areas(len(z))
    n = g.numbers(z, cell, crust, w)
    own = g.edge_ratio(z, g.load(world, "shifted_cell").astype(np.int64), crust)
    out = {}
    r = count(z, circles, q, near)
    for side in ("land", "sea"):
        out[f"{side}: roughness of 10 % [m]"] = r[side]["rough"][0]
        out[f"{side}: even"], out[f"{side}: patchy"] = r[side]["even"], r[side]["patchy"]
        out[f"{side}: roughness of 50 % [m]"], out[f"{side}: roughness of 90 % [m]"] = r[side]["rough"][2], r[side]["rough"][4]
    out["flat share of land"] = r["flat"]
    found, length, coast = c.count(z)
    rate = c.rates(found, length, coast)
    for k in ("islets", "teeth", "ponds", "notches"):
        out[k] = rate[k]["per_1000_km"]
    out["winding"] = rate["winding"]
    out["land slope 50 %"], out["land slope 90 %"] = n["slope"]
    for side in ("land", "sea"):
        out[f"steep on tile edges, all, {side}"] = n["edges"][side]["all"]
        out[f"steep on own outlines, interior, {side}"] = own[side]["ratio_interior"]
        out[f"spectrum at d, {side}"], out[f"spectrum at d/2, {side}"] = n["excess"][side]["d/1"], n["excess"][side]["d/2"]
        out[f"spectrum slope 56-470 km, {side}"] = n["beta"][side]
    out["lowest 1 % [m]"], out["highest 1 % [m]"] = n["heights"]
    out["false relief, share of the globe"] = sum(g.false_relief(world, "shifted_cell"))
    want = g.totals(g.tiles(world)[0][cell], crust[cell], w)
    have = g.totals(z, g.load(world, "continental") > 0.5, w)
    for k, name in zip(("water", "land", "continental"), TOTALS):
        out[name] = abs(have[k] / want[k] - 1)
    out["mean height of the world, error [m]"] = abs(have["mean"] - want["mean"])
    out["land share"], out["one-pixel islands"] = n["land"], n["islands"][0]
    return out


def judge(earth, older, false_limit=0.005):
    """Row -> (words of the limit, test, how far a value lies outside of it, for the rows of round three). `earth`: the counts of ETOPO, `older`: the older form's numbers."""
    between = lambda a, b: (f"{a:.4g} to {b:.4g}", lambda v: a <= v <= b, lambda v: max(a - v, v - b))
    least = lambda a: (f">= {a:.4g}", lambda v: v >= a, lambda v: a - v)
    most = lambda a: (f"<= {a:.4g}", lambda v: v <= a, lambda v: v - a)
    out = {}
    for side in ("land", "sea"):
        ten = earth[side]["rough"][0]
        out[f"{side}: roughness of 10 % [m]"] = between(ten / 2, 2 * ten)
        out[f"{side}: even"] = least(earth[side]["even"] / 2)
        out[f"{side}: patchy"] = least(0.75 * earth[side]["patchy"])
    out["flat share of land"] = between(earth["flat"] / 2, 2 * earth["flat"])
    # frozen in section 8g
    out |= {"islets": most(0.562), "teeth": between(0.953, 2.382), "ponds": most(0.253), "notches": between(0.943, 2.356),
            "winding": between(1.418, 2.216)}
    floor, top = earth["slope"][0], older["slope"][0]
    out["land slope 50 %"] = (f">= {floor:.5f} and no further from it than the older form ({top:.5f})",
                              lambda v: v >= floor and abs(v - floor) <= abs(top - floor), None)
    out["land slope 90 %"] = least(0.9 * older["slope"][1])
    for side in ("land", "sea"):
        out[f"steep on tile edges, all, {side}"] = most(1.10)
        out[f"steep on own outlines, interior, {side}"] = most(1.10)
        for d in ("d", "d/2"):
            out[f"spectrum at {d}, {side}"] = ("within 0.08", lambda v: abs(v) <= 0.08, lambda v: abs(v) - 0.08)
        out[f"spectrum slope 56-470 km, {side}"] = least(0.9 * older["beta"][side])
    out["lowest 1 % [m]"], out["highest 1 % [m]"] = most(older["heights"][0] + 300), least(older["heights"][1] - 300)
    out["false relief, share of the globe"] = most(false_limit)
    for k, top in TOTALS.items():
        out[k] = most(top)
    return out


TOTALS = {"water volume, relative error": 1e-6, "land volume, relative error": 1e-6,
          "continental area, relative error": 1e-5, "mean height of the world, error [m]": 0.01}
OLD_RULE = ("steep on", "spectrum", "lowest", "highest", "false relief", *TOTALS)  # rows of round three


def verdict(row, limit, today, new):
    """New against its limit. Of round three's rows a missed one also has to be no worse than today by more than 2 %."""
    if limit[1](new):
        return "met"
    if not row.startswith(OLD_RULE):
        return "MISSED"
    if limit[1](today):
        return "MISSED, was met"
    return "missed as today" if limit[2](new) <= limit[2](today) + 0.02 * abs(today) else "MISSED, worse"


def rows(out, earth, worlds):
    q, res = places(), {}
    near = pairs(q, *PAIR)[0]
    truth = np.load(pathlib.Path(earth) / "etopo_q.npy").astype(float)
    circles = Circles(q, len(truth))
    e = count(truth, circles, q, near)
    for t in worlds:
        old, today, before, new = t.split(",")
        cell, crust = g.load(old, "cell").astype(np.int64), g.continental(old)
        same_world(today, before, new)
        if (pathlib.Path(old) / "moment.csv").read_bytes() != (pathlib.Path(new) / "moment.csv").read_bytes() or "centres" in remap_of(old)["a_raster"]:
            raise SystemExit(f"{old} is not the older form of {new}")
        limits = judge(e, g.numbers(g.load(old, "relief"), cell, crust, g.areas(len(cell))))
        base = values(g.load(new, "raster"), new, circles, q, near)
        a, p, b = (values(g.load(w, "relief"), w, circles, q, near) for w in (today, before, new))
        name = SHORT[form(before)]
        table = [dict(row=k, limit=v[0], base=base[k], base_met=bool(v[1](base[k])), today=a[k], today_met=bool(v[1](a[k])),
                      before=p[k], before_met=bool(v[1](p[k])), new=b[k], new_met=bool(v[1](b[k])),
                      verdict=verdict(k, v, a[k], b[k]) + (f", met in {name}" if v[1](p[k]) and not v[1](b[k]) else ""))
                 for k, v in limits.items()]
        table += [dict(row=k, limit="printed", base=base[k], today=a[k], before=p[k], new=b[k]) for k in base if k not in limits]
        w, y = g.areas(len(cell)), g.load(new, "relief")
        t42 = {k: g.differences(g.load(x, "relief"), y, w, np.ones(y.shape, bool)) for k, x in (("today", today), ("before", before))}
        res[new] = dict(rows=table, t42=t42, forms=[form(w) for w in (today, before, new)])
        print(f"\n| {new}: row | limit | base | today | {name} | {SHORT[form(new)]} | |\n|---|---|---|---|---|---|---|")
        f = lambda v: f"{v:.1e}" if 0 < abs(v) < 1e-4 else f"{v:.5f}" if abs(v) < 0.1 else f"{v:.3f}" if abs(v) < 20 else f"{v:.0f}"
        for v in table:
            cells = " | ".join(f(v[k]) + ("" if v.get(k + "_met", True) else " x") for k in ("base", "today", "before", "new"))
            print(f"| {v['row']} | {v['limit']} | {cells} | {v.get('verdict', '')} |")
        for k, v in t42.items():
            print(f"T42 heights against {k}: rms {v['rms']:.1f} m, largest {v['largest']:.0f} m")
        pathlib.Path(out).write_text(json.dumps(res, indent=1) + "\n")


def overall(judged, *others):
    """Did the piece do its job, and which rows hold only on the worlds that are judged?"""
    groups = []
    for p in (judged, *others):
        d = json.loads(pathlib.Path(p).read_text())
        if len(d) != 3:
            raise SystemExit(f"{p}: three worlds expected")
        groups.append((list(d), [w["forms"][2] for w in d.values()], [{v["row"]: v for v in w["rows"]} for w in d.values()]))
    if len({f for g_ in groups for f in g_[1]}) != 1:
        raise SystemExit("the files hold different forms")
    old = groups[0][2]
    if groups[0][1][0] == "height":
        done = [w["ponds"]["new"] < w["ponds"]["today"] for w in old]
        print("ponds below today on the judged worlds:", done)
    else:
        needed = ("false relief, share of the globe", *TOTALS)
        done = [all(w[k]["new_met"] for k in needed) for w in old]
        print("false relief met and the world's totals exact on the judged worlds:", done)
    print("->", "has done its job" if all(done) else "HAS NOT DONE ITS JOB")
    for names, _, new in groups[1:]:
        only = [k for k, v in old[0].items() if "new_met" in v and all(w[k]["new_met"] for w in old)
                and sum(not w[k]["new_met"] for w in new) >= 2]
        print("met on all judged worlds and missed on at least two of", *names, ":", "; ".join(only) or "none")


def spots(world):
    """Middles of four windows of 20 by 30 degrees within 60 degrees of the equator, by the base alone: a plain (land, the
    most ground flatter than 1 in 1000), a coast range (35 to 75 % land, the most ground above 3000 m), a high plateau (75 % land
    or more, the most ground above 3000 m with a roughness below 200 m; not over the coast range) and sea floor (no land, the one of middle roughness)."""
    z, rough = g.load(world, "raster"), g.load(world, "rough_base")
    flat, w, per = slope(z)[0] < 1e-3, g.areas(len(z)), len(z) // 180
    found = []
    for lat in range(-50, 51, 5):
        rows_ = slice((80 - lat) * per, (100 - lat) * per)
        for lon in range(0, 360, 10):
            j = np.arange((lon - 15) * per, (lon + 15) * per) % (360 * per)
            mean = lambda v: float((v[rows_][:, j] * w[rows_][:, j]).sum() / w[rows_][:, j].sum())
            found.append((mean(z > 0), mean(flat), mean(rough), mean(z > 3000), mean((z > 3000) & (rough < 200)), (lat, lon)))
    land = [v for v in found if v[0] >= 0.95]
    sea = sorted((v for v in found if v[0] == 0), key=lambda v: v[2])
    coast, high = [v for v in found if 0.35 <= v[0] <= 0.75], [v for v in found if v[0] >= 0.75]
    if not (land and sea and coast):
        raise SystemExit(f"{world}: no window that is all land, all sea or half and half")
    ridge = max(coast, key=lambda v: v[3])[5]
    high = [v for v in high if abs(v[5][0] - ridge[0]) >= 20 or abs((v[5][1] - ridge[1] + 180) % 360 - 180) >= 30]
    return [max(land, key=lambda v: v[1])[5], ridge, max(high, key=lambda v: v[4])[5], sea[len(sea) // 2][5]]


def page(out, earth, remap, today, before, new):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    same_world(today, before, new)
    if form(before) == "today":
        raise SystemExit("--page finds its places with the base's roughness: BEFORE has to be made with --plains")
    maps = [("today", g.load(today, "relief")), (SHORT[form(before)], g.load(before, "relief")), (f"new ({SHORT[form(new)]})", g.load(new, "relief")),
            ("Earth", np.load(pathlib.Path(earth) / "etopo_q.npy").astype(float))]
    here, there = spots(before), spots(remap)
    # height range of the colours; the plain and the sea floor count from the middle height of their window
    kinds = [("plain", -600, 600, True), ("coast range", 0, 6000, False), ("high plateau", 0, 6000, False), ("sea floor", -1500, 1500, True)]
    land = matplotlib.colors.LinearSegmentedColormap.from_list("land", plt.get_cmap("terrain")(np.linspace(0.27, 0.98, 256)))
    sea = matplotlib.colors.LinearSegmentedColormap.from_list("sea", plt.get_cmap("Blues_r")(np.linspace(0.0, 0.8, 256)))
    fig, ax = plt.subplots(4, 4, figsize=(27, 19), layout="constrained")
    for y, (kind, low, high, middle) in enumerate(kinds):
        for x, (name, z) in enumerate(maps):
            at = there[y] if name == "Earth" else here[y]
            big, lat = g.window(z, *at)
            per = len(z) // 180
            cut = np.s_[10 * per:30 * per, 15 * per:45 * per]
            part, light = big[cut], g.shade(big, lat)[cut]
            zero = float(np.median(part)) if middle else 0.0
            colour = (sea if kind == "sea floor" else land)(np.clip((part - zero - low) / (high - low), 0, 1))[..., :3]
            if kind != "sea floor":  # the sea by its depth, down to 4000 m
                colour = np.where((part <= 0)[..., None], sea(np.clip(1 + part / 4000, 0, 1))[..., :3], colour)
            ax[y, x].imshow(np.clip(colour * (0.35 + 0.9 * light[..., None]), 0, 1), interpolation="nearest")
            if (part > 0).any() and (part <= 0).any():
                ax[y, x].contour(part, [0], colors="k", linewidths=1.0)
            ax[y, x].axis("off")
            ax[y, x].set_title(f"{kind}, {name}: {at[0]}, {at[1]}" + (f"; middle height {zero:.0f} m" if middle else ""), fontsize=13)
        bar = plt.cm.ScalarMappable(plt.Normalize(low, high), sea if kind == "sea floor" else land)
        fig.colorbar(bar, ax=ax[y, :], shrink=0.8, label="height above the middle [m]" if middle else "height above the sea [m]; sea: blue")
    fig.suptitle(f"{pathlib.Path(new).name}: 20 by 30 degrees, places found on the base alone; black line: sea level, blue: below it", fontsize=16)
    plt.savefig(out, dpi=55)
    print(out, "world", here, "Earth", there)


def pictures(out, earth, today, new, lat, lon, elat, elon):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    here, there = (int(lat), int(lon)), (int(elat), int(elon))
    maps = [("base alone", g.load(new, "raster"), here), ("today", g.load(today, "relief"), here),
            ("new", g.load(new, "relief"), here), ("Earth", np.load(pathlib.Path(earth) / "etopo_q.npy").astype(float), there)]
    fig, ax = plt.subplots(2, 4, figsize=(26, 10), layout="constrained")
    for x, (name, z, at) in enumerate(maps):
        big, la = g.window(z, *at)
        part = big[40:120, 60:180]
        middle = np.median(part[part > 0]) if (part > 0).any() else 0.0
        ax[0, x].imshow(g.shade(big, la)[40:120, 60:180], cmap="gray", vmin=0, vmax=1.2)
        h = ax[1, x].imshow(part - middle, cmap="terrain", vmin=-1000, vmax=1000)
        for a, c in ((ax[0, x], "c"), (ax[1, x], "k")):
            a.contour(part, [0], colors=c, linewidths=1.0)
            a.axis("off")
        ax[0, x].set_title(f"{name}: centre {at[0]}, {at[1]}; median height of the land {middle:.0f} m", fontsize=13)
    fig.colorbar(h, ax=ax[1, :], shrink=0.8, label="height above that median [m]")
    plt.savefig(out, dpi=60)


# ---- made maps ----

def shapes():
    """Bumps of a known size: the roughness must come out, the rest follow."""
    nlat, q = 720, places()
    circles, near = Circles(q, nlat), pairs(q, *PAIR)[0]
    p, rng = points(nlat), np.random.default_rng(2)
    noise = rng.standard_normal((nlat, 2 * nlat))
    lon = np.degrees(np.arctan2(p[..., 1], p[..., 0]))
    # patches: cells of about 500 km, each with its own size, e to the power -1, 0 or 1
    seeds = rng.standard_normal((2000, 3))
    seeds /= np.linalg.norm(seeds, axis=1)[:, None]
    size = np.exp(rng.integers(-1, 2, 2000).astype(float))[cKDTree(seeds).query(p.reshape(-1, 3))[1]].reshape(lon.shape)
    tilt = 1000 + 1000 * p[..., 2] + 500 * p[..., 0]
    bad = []

    def check(what, got, low, high):
        ok = low <= got <= high
        print(f"  {'ok ' if ok else 'BAD'} {what}: {got:.3f} (expected {low} to {high})")
        if not ok:
            bad.append(what)

    # the plane takes three of about 57 free numbers: 100 m of white noise come out as 100 sqrt(1 - 3/57) = 97 m
    r = count(3000 + 100 * noise, circles, q, near)
    check("even bumps of 100 m, roughness", r["land"]["rough"][2], 96, 99)
    check("even bumps, even", r["land"]["even"], 1.0, 1.4)
    check("even bumps, patchy", r["land"]["patchy"], 0.0, 0.15)
    check("even bumps, calm inside", r["land"]["calm"], 0.64, 0.70)
    check("even bumps, sea places", 0 if r["sea"] is None else 1, 0, 0)
    r = count(tilt + 3000, circles, q, near)
    check("a smooth tilt, roughness", r["land"]["rough"][4], 0, 1.0)
    check("a smooth tilt, flat share", r["flat"], 0.99, 1)
    r = count(np.where(lon > 0, 3000 + 10 * noise, -3000 + 100 * noise), circles, q, near)
    check("two halves, land roughness", r["land"]["rough"][2], 9.6, 9.9)
    check("two halves, sea roughness", r["sea"]["rough"][2], 96, 99)
    r = count(3000 + 30 * size * noise, circles, q, near)
    check("patches, even", r["land"]["even"], 5, 9)
    # few pairs lie in one patch: two free draws of -1, 0, 1 differ by 8/9 on average
    check("patches, patchy", r["land"]["patchy"], 0.3, 0.75)
    r = count(-3000 + 30 * noise * (rng.random(noise.shape) < 0.1), circles, q, near)
    check("a tenth of the pixels rough, calm inside", r["sea"]["calm"], 0, 0.2)
    raise SystemExit(f"{len(bad)} BAD" if bad else 0)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("maps", nargs="*")
    a.add_argument("--json")
    a.add_argument("--thirds", action="store_true")
    a.add_argument("--shapes", action="store_true")
    a.add_argument("--check", nargs=2, metavar=("EARTH", "NEW"))
    a.add_argument("--rows", nargs="+", metavar="OUT.json EARTH OLD,TODAY,BEFORE,NEW")
    a.add_argument("--flooded", nargs="+", metavar="EARTH MAP")
    a.add_argument("--verdict", nargs="+", metavar="JUDGED INFORMATION")
    a.add_argument("--page", nargs=6, metavar=("OUT", "EARTH", "EARTH_REMAP", "TODAY", "BEFORE", "NEW"))
    a.add_argument("--pictures", nargs=8, metavar=("OUT", "EARTH", "TODAY", "NEW", "LAT", "LON", "EARTH_LAT", "EARTH_LON"))
    a.add_argument("--earth", nargs=2, metavar=("EARTH", "NEW"))
    a.add_argument("--ages")
    a.add_argument("--estimate", nargs="+", default=[], metavar="WORLD")
    o = a.parse_args()
    if o.check:
        return check(*o.check)
    if o.rows:
        return rows(o.rows[0], o.rows[1], o.rows[2:])
    if o.flooded:
        return flooded(o.flooded[0], o.flooded[1:])
    if o.verdict:
        return overall(*o.verdict)
    if o.page:
        return page(*o.page)
    if o.pictures:
        return pictures(*o.pictures)
    if not (o.maps or o.shapes or o.earth):
        a.error("give maps or one of the modes")
    if (o.estimate or o.ages) and not o.earth or o.json and not o.maps:
        a.error("--ages and --estimate belong to --earth, --json to maps")
    if o.shapes:
        shapes()
    if o.earth:
        earth_record(*o.earth, o.ages, o.estimate)
    out, circles, q = {}, None, places()
    near = pairs(q, *PAIR)[0]
    for m in o.maps:
        z = np.load(m).astype(np.float64)
        if circles is None or len(circles.w) != z.size:
            circles = Circles(q, len(z))
        out[m] = count(z, circles, q, near, o.thirds)
        show(m, out[m])
    if o.json:
        pathlib.Path(o.json).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
