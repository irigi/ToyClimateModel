#!/usr/bin/env python3
"""Ruling 7 of 2026-12-20: the model's snow-free land albedo per vegetation class, from saved output only.

    .venv/bin/python -I tools/veg_snowfree_albedo.py RUN [--trunc 42]

Constants are the model's (tools/veg_toa_attrib.py, with file:line of the Rust code): tree 0.05 / 0.23, grass
0.10 / 0.30 (BATS), bare = the PV-off land 0.15 / 0.30; broadband = visible fraction (5772 K Planck, < 0.7 um) x
visible + the rest x near-IR (surface/albedo.rs:62). Cell albedo = f a_tree + (v - f) a_grass + (1 - v) a_bare on the
last saved snapshot of treefrac / vegfrac / land in RUN/fields. Means are weighted by Gaussian weight x land fraction,
per model class (veg_compare.classify) and per reference class (Ramankutty & Foley, potveg_class.npy), in the latitude
bands of Gao et al. (2005) Tables 1 and 2. Compared by hand with Gao et al. (2005), JGR 110, D01104, Tables 1-2.
"""
import argparse
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import veg_compare as vc  # noqa: E402
from veg_toa_attrib import GRASS, LAND, TREE, vis_fraction  # noqa: E402

BANDS = [(60, 70), (50, 60), (40, 50), (30, 40), (40, 60), (20, 40), (0, 20), (-20, 0), (-40, -20), (-90, 90)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--trunc", type=int, default=42)
    a = ap.parse_args()
    f, ff = vc.last(a.run, "treefrac")
    v, _ = vc.last(a.run, "vegfrac")
    land, _ = vc.last(a.run, "land")
    print(f"state: {ff}")
    ref = np.load(vc.ROOT / "reference" / "derived" / f"t{a.trunc}" / "potveg_class.npy").astype(int)
    vf = vis_fraction()
    print(f"visible fraction {vf:.4f}")
    for n, x in (("tree", TREE), ("grass", GRASS), ("bare = PV-off land", LAND)):
        print(f"pure {n}: visible {x[0]:.3f} near-IR {x[1]:.3f} broadband {vf * x[0] + (1 - vf) * x[1]:.4f}")
    alb = [f * TREE[b] + (v - f) * GRASS[b] + (1 - v) * LAND[b] for b in (0, 1)]
    abb = vf * alb[0] + (1 - vf) * alb[1]
    nlat, nlon = land.shape
    w = vc.gaussian_weights(nlat, nlon) * land
    lat = np.degrees(np.arcsin(np.polynomial.legendre.leggauss(nlat)[0][::-1]))[:, None] * np.ones((1, nlon))
    model = np.where(land > 0, vc.classify(f, v), 0)
    for title, cls in (("model class", model), ("reference (R&F) class", np.where(land > 0, ref, 0))):
        print(f"\n{title}: visible / near-IR / broadband, mean f, v, share of all land (ice included)")
        for i, n in enumerate(vc.NAMES):
            for lo, hi in BANDS:
                sel = (cls == i + 1) & (lat >= lo) & (lat < hi)
                ww = w[sel]
                if ww.sum() == 0:
                    continue
                m = [float((x[sel] * ww).sum() / ww.sum()) for x in (alb[0], alb[1], abb, f, v)]
                print(f"  {n:7s} {lo:+4d}..{hi:+4d}: {m[0]:.3f} / {m[1]:.3f} / {m[2]:.3f}  f {m[3]:.2f} v {m[4]:.2f}"
                      f"  {ww.sum() / w[land > 0].sum() * 100:.1f} %")


if __name__ == "__main__":
    main()
