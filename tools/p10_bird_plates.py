#!/usr/bin/env python3
"""P10: how much sea floor a given number of plates makes (docs/plans/p10-sea-floor-change.md, section 3).

  python3 tools/p10_bird_plates.py earth DATA
      Earth with only its N largest plates: every smaller plate is joined, the smallest first, to the neighbour with which
      it then shares the longest edge, and moves with it. Printed: sea floor made per year, for N = 52, 20, 14, 10, 7.
  python3 tools/p10_bird_plates.py random [--draws 300]
      The same question without Earth's map: plates laid at random, poles and speeds drawn as the world generator does.
      No world is made; only the ratios between the plate numbers are of use.
  python3 tools/p10_bird_plates.py selftest [--data DATA]
      Two half spheres with a known answer; with --data also Bird's Table 3 (3.04 km2/a at sea) and the areas of his Table 1.

Source: Bird (2003), An updated digital model of plate boundaries, G-cubed 4(3), 1027, doi:10.1029/2001GC000252, and the
data set published with it. The data are not in this repository. Fetch them into an empty folder DATA:
  for f in steps.dat poles.dat plates.dig; do curl -sSLO http://peterbird.name/oldFTP/PB2002/PB2002_$f.txt; done
steps: 5819 pieces of plate edge with length, class and speed; poles: rotation of each plate against the Pacific; plates: outlines.

Sea floor made: edges at sea that open, length x speed across. "At sea" are Bird's ocean classes and his subduction zones
(OSR, OTF, OCB, SUB); of them today only ridges and transforms (OSR, OTF) make floor in his table, 3.04 km2/a. In the
joined Earths every opening edge at sea counts, so all 52 plates give a little more than 3.04.
"""
import argparse
import pathlib
import re
from collections import Counter

import numpy as np

R = 6371.0  # km
YEAR = 3.15576e7  # s
SEA = ("OSR", "OTF", "OCB", "SUB")
TABLE_3 = {"CCB": -0.013616, "CTF": -0.000599, "CRB": 0.011502, "OSR": 0.095348, "OTF": 0.001022, "OCB": -0.007141, "SUB": -0.086516}  # m2/s
TABLE_1 = {"PA": 2.57685, "AF": 1.44065, "AN": 1.43268, "SA": 1.03045, "AR": 0.12082, "OK": 0.07482}  # sr, some of the 52
# as crates/toyclim-terrain/src/plates/motion.rs and generate.rs
SLOW, FAST, CAP = (0.0025, 0.0053), (0.0074, 0.0164), 0.0164  # rad/Myr


def unit(lon, lat):
    lon, lat = np.radians(lon), np.radians(lat)
    return np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1)


def outline_area(lon, lat):
    """Area [sr] inside a closed outline (great-circle steps); one that goes round a pole holds that pole."""
    lon, t = np.radians(lon), np.tan(np.radians(lat) / 2)
    d = (np.diff(lon) + np.pi) % (2 * np.pi) - np.pi
    e = 2 * np.arctan2(np.tan(d / 2) * (t[1:] + t[:-1]), 1 + t[1:] * t[:-1]).sum()
    return 2 * np.pi - abs(e) if abs(d.sum()) > np.pi else abs(e)


class Bird:
    def __init__(self, folder):
        folder = pathlib.Path(folder)
        self.spin, self.area, self.steps = {}, {}, []
        for line in (folder / "PB2002_poles.dat.txt").read_text(errors="replace").splitlines():
            m = re.match(r"([A-Z]{2})\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s", line)
            if m:
                self.spin[m[1]] = unit(float(m[3]), float(m[2])) * np.radians(float(m[4]))
        name, points = None, []
        for line in (folder / "PB2002_plates.dig.txt").read_text(errors="replace").splitlines():
            if re.match(r"[A-Z]{2}\s*$", line):
                name, points = line.strip(), []
            elif line.startswith("***"):
                assert name not in self.area, f"two outlines of {name}"
                self.area[name] = outline_area(*np.array(points).T)
            elif line.strip():
                points.append([float(v) for v in line.split(",")])
        for line in (folder / "PB2002_steps.dat.txt").read_text(errors="replace").splitlines():
            f = line.split()
            if not f:
                continue
            m = re.match(r":?([A-Z]{2})[-/\\]([A-Z]{2})$", f[1])
            p, q = unit(float(f[2]), float(f[3])), unit(float(f[4]), float(f[5]))
            mid, along = p + q, q - p
            mid, along = mid / np.linalg.norm(mid), along / np.linalg.norm(along)
            # plates (left, right of the step), middle, the direction across to the right, length [km], opening [mm/a] as printed by Bird, class
            self.steps.append((m[1], m[2], mid, np.cross(along, mid), float(f[6]), float(f[10]), f[-1].strip(":*")))
        assert set(self.spin) == set(self.area) == {p for s in self.steps for p in s[:2]}, "the three files name other plates"
        self.order = sorted(self.area, key=lambda p: -self.area[p])

    def opening(self, a, b, step):
        """Speed at which plates a and b part across a step [km/Myr = mm/a]."""
        return np.dot(np.cross(self.spin[b] - self.spin[a], step[2]), step[3]) * R

    def by_class(self):
        """Area made per class [m2/s] from Bird's own speeds."""
        out = Counter()
        for s in self.steps:
            out[s[6]] += s[4] * s[5] / YEAR  # km x mm/a = m2/a
        return dict(out)

    def joined(self, n):
        """{plate: the one of the n largest that it moves with}."""
        to = {p: p for p in self.area}
        for p in reversed(self.order[n:]):
            shared = Counter()
            for s in self.steps:
                a, b = to[s[0]], to[s[1]]
                if a != b and p in (a, b):
                    shared[b if a == p else a] += s[4]
            into = max(shared, key=shared.get)
            to = {k: into if v == p else v for k, v in to.items()}
        return to

    def made(self, n):
        """Sea floor made by Earth with its n largest plates [km2/a]."""
        to = self.joined(n)
        ways = [(s[4], self.opening(to[s[0]], to[s[1]], s)) for s in self.steps if s[6] in SEA and to[s[0]] != to[s[1]]]
        return sum(length * v for length, v in ways if v > 0) * 1e-6


class Sphere:
    """Points on a sphere, their areas and the edges between them."""

    def __init__(self, n=5000):
        from scipy.spatial import SphericalVoronoi

        k = np.arange(n) + 0.5
        z, turn = 1 - 2 * k / n, 2 * np.pi * k / ((1 + 5**0.5) / 2)
        self.x = x = np.c_[np.sqrt(1 - z * z) * np.cos(turn), np.sqrt(1 - z * z) * np.sin(turn), z]
        sv = SphericalVoronoi(x)
        self.a = sv.calculate_areas()
        sv.sort_vertices_of_regions()
        sides = {}
        for i, r in enumerate(sv.regions):
            for p, q in zip(r, r[1:] + r[:1]):
                sides.setdefault((min(p, q), max(p, q)), []).append(i)
        e = np.array([(*v, *k) for k, v in sides.items() if len(v) == 2])
        self.i, self.j = e[:, 0], e[:, 1]
        self.length = R * 2 * np.arcsin(np.linalg.norm(sv.vertices[e[:, 2]] - sv.vertices[e[:, 3]], axis=1) / 2)
        self.mid = x[self.i] + x[self.j]
        self.mid /= np.linalg.norm(self.mid, axis=1)[:, None]
        self.across = x[self.j] - x[self.i]
        self.across /= np.linalg.norm(self.across, axis=1)[:, None]

    def no_net_rotation(self, plate, spin):
        """The spins with the net rotation taken off, all slowed together if one is then above the cap (motion.rs)."""
        w, x = spin[plate], self.x
        m = (self.a[:, None, None] * (np.eye(3) - x[:, :, None] * x[:, None, :])).sum(0)
        b = (self.a[:, None] * (w - x * (x * w).sum(1)[:, None])).sum(0)
        spin = spin - np.linalg.solve(m, b)
        return spin * min(1, CAP / np.linalg.norm(spin, axis=1).max())

    def made(self, plate, centres, spin, land):
        """(floor made at sea, all area made [km2/a], length of all edges [1000 km]).

        The edge between plates p and q is a circle around centres[q] - centres[p]; the steps of the points' edges are
        projected on it, so the zigzag adds no length and no opening.
        """
        k = plate[self.i] != plate[self.j]
        p, q, x = plate[self.i[k]], plate[self.j[k]], self.mid[k]
        n = centres[q] - centres[p]
        n = n - x * (n * x).sum(1)[:, None]
        n /= np.linalg.norm(n, axis=1)[:, None]
        length = self.length[k] * np.abs((n * self.across[k]).sum(1))
        v = (np.cross(spin[q] - spin[p], x) * n).sum(1) * R
        area, sea = length * np.maximum(v, 0) * 1e-6, ~(land[self.i[k]] & land[self.j[k]])
        return area[sea].sum(), area.sum(), length.sum() / 1000

    def draw(self, r, n, sizes=None):
        """One random plate map and its motions: made(), and how many plates are larger than 1 sr.

        `sizes`: areas the plates shall have (Bird's); else as the generator's start lays them.
        """
        def points(m):
            v = r.normal(size=(m, 3))
            return v / np.linalg.norm(v, axis=1)[:, None]

        while True:
            c = points(n)
            w = 0.15 * (2 * r.random(n) - 1)
            plate = np.argmax(self.x @ c.T + w, 1)
            if sizes is None:
                break
            want = np.sqrt(np.array(sizes[:n]) / sum(sizes[:n]) * 4 * np.pi)
            for _ in range(400):  # push the weights until the areas are the wanted ones
                have = np.sqrt(np.bincount(plate, self.a, n))
                w += 0.15 * np.clip(want - have, -0.3, 0.3) * np.minimum(1, 2 * want)
                plate = np.argmax(self.x @ c.T + w, 1)
            if np.abs(np.sqrt(np.bincount(plate, self.a, n)) - want).max() <= 0.08:
                break
        # six round continents on 37 % of the globe (about the worlds' middle); a plate half of land draws a slow speed
        far = np.arccos(np.clip(self.x @ points(6).T, -1, 1)).min(1)
        land = far < np.quantile(far, 0.37)
        area = np.bincount(plate, self.a, n)
        slow = np.bincount(plate, self.a * land, n) >= 0.5 * area
        speed = np.where(slow, r.uniform(*SLOW, n), r.uniform(*FAST, n))
        spin = self.no_net_rotation(plate, points(n) * speed[:, None])
        return (*self.made(plate, c, spin, land), (area > 1).sum())


# Bird's Table 1: areas of the 20 largest plates [sr], for the random maps with Bird's sizes
LARGEST = [2.57685, 1.44065, 1.43268, 1.36559, 1.19630, 1.13294, 1.03045, 0.47192, 0.39669, 0.30637,
           0.21967, 0.13409, 0.13066, 0.12082, 0.07482, 0.07304, 0.07223, 0.05425, 0.04190, 0.03765]


def earth(folder):
    b = Bird(folder)
    share = np.cumsum([b.area[p] for p in b.order]) / (4 * np.pi)
    print("Earth with its largest plates only, the others joined to a neighbour")
    for n in (52, 20, 14, 10, 7):
        print(f"  {n:2d} plates, the smallest {b.order[n - 1]} {b.area[b.order[n - 1]]:.4f} sr, their own area {100 * share[n - 1]:.0f} % of the globe: "
              f"{b.made(n):.2f} km2/a")
    mean = sum(b.area[p] * b.spin[p] for p in b.area) / sum(b.area.values())
    print("angular speed less the area-weighted mean [rad/Myr]: " + ", ".join(f"{p} {np.linalg.norm(b.spin[p] - mean):.4f}" for p in b.order[:20]))


def at_random(draws):
    s = Sphere()
    print(f"random plates, {draws} draws each: sea floor made [km2/a] (10 to 90 % of the draws; error of the mean), times that of 7")
    for name, sizes in (("sizes as the generator starts", None), ("Bird's sizes", LARGEST)):
        seven = None
        for n in (7, 10, 14, 20):
            d = np.array([s.draw(r, n, sizes) for r in np.random.default_rng([1, n]).spawn(draws)])
            sea = d[:, 0]
            seven = seven or sea.mean()
            print(f"  {name}, {n:2d} plates: {sea.mean():.2f} ({np.quantile(sea, 0.1):.2f} to {np.quantile(sea, 0.9):.2f}; {sea.std() / draws**0.5:.2f}), x {sea.mean() / seven:.2f}; "
                  f"with land {d[:, 1].mean():.2f}; edges {d[:, 2].mean():.0f} thousand km; {d[:, 3].mean():.1f} plates above 1 sr", flush=True)


def selftest(folder):
    def near(what, got, want, tol):
        print(f"  {what}: {got:.5g}, known {want:.5g} (within {tol:g})")
        assert abs(got - want) <= tol, what

    print("two half spheres that turn about an axis in their common edge")
    s = Sphere()
    c = np.array([[0, 0, 1.0], [0, 0, -1.0]])
    plate, sea = (s.x[:, 2] < 0).astype(int), np.zeros(len(s.x), bool)
    spin = np.array([[0.005, 0, 0], [-0.005, 0, 0]])
    got = s.made(plate, c, spin, sea)
    near("made on the opening half, 2 w R^2 [km2/a]", got[0], 2 * 0.01 * R**2 * 1e-6, 0.01)
    near("length of the edge [1000 km]", got[2], 2 * np.pi * R / 1000, 0.3)
    near("the same edge inside a continent makes no sea floor", s.made(plate, c, spin, ~sea)[0], 0, 0)
    near("two plates that turn together open nothing", s.made(plate, c, spin[[0, 0]], sea)[1], 0, 1e-12)
    near("one turn of all plates is taken off", np.abs(s.no_net_rotation(plate, spin[[0, 0]])).max(), 0, 1e-12)
    print("outlines: an eighth of the sphere; a cap round the pole")
    near("eighth", outline_area([0, 90, 90, 0], [0, 0, 90, 0]), np.pi / 2, 1e-6)
    ring = np.arange(0, 361, 1.0)
    near("cap of 30 degrees", outline_area((ring + 180) % 360 - 180, np.full(361, -60.0)), 2 * np.pi * (1 - np.cos(np.radians(30))), 1e-3)
    if folder:
        print("Bird's data")
        b = Bird(folder)
        assert (len(b.steps), len(b.area)) == (5819, 52)
        near("areas of all plates [sr]", sum(b.area.values()), 4 * np.pi, 1e-3)
        for p, want in TABLE_1.items():
            near(f"Table 1, area of {p} [sr]", b.area[p], want, 2e-4)
        assert np.allclose([b.area[p] for p in b.order[:20]], LARGEST, atol=2e-4), "the 20 largest"
        got = b.by_class()
        for k, want in TABLE_3.items():
            near(f"Table 3, {k} [m2/s]", got[k], want, 1e-5)
        near("Table 3, ridges and ocean transforms [km2/a]", (got["OSR"] + got["OTF"]) * YEAR * 1e-6, 3.04, 0.005)
        off = np.array([b.opening(q[0], q[1], q) - q[5] for q in b.steps])
        near("his speeds from his poles, rms misfit [mm/a]", float(np.sqrt((off**2).mean())), 0, 0.2)
        near("Earth with all its plates, every opening edge at sea [km2/a]", b.made(52), 3.04, 0.1)
        assert set(b.joined(7).values()) == set(b.order[:7])
    print("selftest passed" + ("" if folder else " (without Bird's data)"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="what", required=True)
    s.add_parser("earth").add_argument("data")
    s.add_parser("random").add_argument("--draws", type=int, default=300)
    s.add_parser("selftest").add_argument("--data")
    o = p.parse_args()
    if o.what == "earth":
        earth(o.data)
    elif o.what == "random":
        at_random(o.draws)
    else:
        selftest(o.data)
