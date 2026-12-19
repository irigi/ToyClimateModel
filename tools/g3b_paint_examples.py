#!/usr/bin/env python3
"""The two example paintings of the painted-world mode (P10 G3b).

    .venv/bin/python -I tools/g3b_paint_examples.py

Writes to `docs/examples/world_paint/`:
- `twin_mask.png` (720 × 360, colour): two continents and an island arc, sandy land on a blue sea,
  as a painter would colour a mask; `twin_ridges.png`: white ridge strokes on black (a range along
  each west coast, one across the northern continent).
- `sketch_grey.png` (1024 × 512, 8-bit grey): a sketch whose brightness orders the heights: dark
  deep basins, a mid-grey shelf ring, land rising to bright highlands.
The shapes come from smooth noise with a fixed seed: the same files on every run.
"""
import pathlib

import numpy as np
from PIL import Image, ImageDraw

OUT = pathlib.Path(__file__).resolve().parent.parent / "docs/examples/world_paint"


def smooth_noise(h, w, seed, kmax):
    """A smooth periodic random field from a few low wavenumbers."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w]
    lat = np.pi * (0.5 - (y + 0.5) / h)
    lon = 2 * np.pi * (x + 0.5) / w
    f = np.zeros((h, w))
    for kx in range(1, kmax + 1):
        for ky in range(0, kmax + 1):
            a, p1, p2 = rng.normal() / (kx * kx + ky * ky) ** 0.75, rng.uniform(0, 2 * np.pi), rng.uniform(0, 2 * np.pi)
            f += a * np.cos(kx * lon + p1) * np.cos(ky * lat + p2)
    return f


def lonlat_to_px(lon, lat, w, h):
    return ((lon % 360) / 360 * w, (90 - lat) / 180 * h)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # ---- twin continents: blobs plus noise, thresholded
    w, h = 720, 360
    y, x = np.mgrid[0:h, 0:w]
    lat = 90 - (y + 0.5) * 180 / h
    lon = (x + 0.5) * 360 / w
    n = smooth_noise(h, w, 7, 14)
    n = n / np.abs(n).max()

    def blob(lon0, lat0, a, b):
        dl = (lon - lon0 + 180) % 360 - 180
        return 1 - (dl * np.cos(np.radians(lat0)) / a) ** 2 - ((lat - lat0) / b) ** 2

    land = (np.maximum(blob(60, 30, 60, 32), blob(255, -15, 40, 45)) + 1.1 * n) > 0.2
    for k in range(7):  # an island arc
        land |= blob(150 + 6 * k, 10 + 3 * k * (1 if k % 2 else 0.6), 2.5, 2.0) > 0
    land[:8] = False  # no land at the poles
    land[-8:] = False
    rgb = np.where(land[..., None], np.array([230, 210, 150]), np.array([40, 80, 160])).astype(np.uint8)
    Image.fromarray(rgb, "RGB").save(OUT / "twin_mask.png", optimize=True)
    r = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(r)
    strokes = [
        ([(20, 48), (16, 38), (15, 28), (20, 16)], 255),        # west coast of the northern continent
        ([(35, 34), (60, 40), (85, 38), (105, 30)], 200),       # across it, lower
        ([(232, 12), (226, 0), (224, -15), (228, -35), (238, -50)], 255),  # west coast of the southern one
    ]
    for pts, v in strokes:
        d.line([lonlat_to_px(a, b, w, h) for a, b in pts], fill=v, width=2)
    r.save(OUT / "twin_ridges.png", optimize=True)
    # ---- grey sketch
    w, h = 1024, 512
    y, x = np.mgrid[0:h, 0:w]
    lat = 90 - (y + 0.5) * 180 / h
    lon = (x + 0.5) * 360 / w
    n = smooth_noise(h, w, 11, 8)
    n = (n - n.mean()) / n.std()
    def wrap(d):
        return (d + 180) % 360 - 180

    base = n + 0.9 * np.exp(-((wrap(lon - 120) / 50) ** 2 + ((lat - 20) / 35) ** 2)) \
        - 0.6 * np.exp(-((wrap(lon - 300) / 60) ** 2 + (lat / 40) ** 2)) \
        - 3.0 * np.clip((np.abs(lat) - 65) / 25, 0, 1)  # open polar seas, faded in from 65°
    g = np.clip(110 + 45 * base, 0, 255)
    Image.fromarray(g.astype(np.uint8), "L").save(OUT / "sketch_grey.png", optimize=True)
    for f in sorted(OUT.glob("*.png")):
        print(f"{f.name}: {f.stat().st_size} bytes")


if __name__ == "__main__":
    main()
