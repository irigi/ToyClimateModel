"""The surface-temperature lines of Merlis & Schneider (2010), Fig. 1 (arXiv:1001.5117v1, page 4), from the drawing's coordinates."""
import re
import subprocess
import tempfile

import numpy as np

LEVEL = {"0,12.5,100": 250, "0,68.75,100": 260, "25,100,75": 270, "81.25,100,18.75": 280, "100,62.5,0": 290, "100,6.25,0": 300}


def contours(pdf):
    """Pieces of line: [slow case 1 or fast 0, level in K, longitude, latitude, length]. Needs pdftocairo."""
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["pdftocairo", "-svg", "-f", "4", "-l", "4", pdf, d + "/f.svg"], check=True)
        svg = open(d + "/f.svg").read()
    pts = []
    for p in re.findall(r"<path ([^>]*?)/>", svg, re.S):
        st, dd = re.search(r'stroke="rgb\(([^"]*)\)"', p), re.search(r'(?<![a-z])d="([^"]*)"', p)
        if "matrix(0.1, 0, 0, -0.1, 0, 792)" not in p or not st or not dd:
            continue
        lev = LEVEL.get(",".join("%g" % float(x.strip().rstrip("%")) for x in st.group(1).split(",")))
        if lev:
            a = np.array([float(x) for x in re.findall(r"-?\d+\.?\d*", dd.group(1))]).reshape(-1, 2) / 10
            mid, length = a.mean(0), np.hypot(*np.diff(a, axis=0).T).sum()
            slow = mid[0] < 322
            lon = (mid[0] - (128.8 if slow else 328.9)) / 187.25 * 360
            pts.append((slow, lev, lon, (mid[1] - 598.7) / 83.7 * 180 - 90, length))
    if len(pts) != 5847:
        raise SystemExit(f"{pdf}: {len(pts)} pieces of line in Fig. 1, 5847 expected; not the submitted version or another pdftocairo")
    return np.array(pts, float)


def sample(r, x, lon, lat):
    """x[lat][lon] of a run with r.lat (north to south, degrees) and r.lon at the points, bilinear."""
    la, xx = r.lat[::-1], np.concatenate([x[::-1], x[::-1, :1]], 1)
    lo = np.append(r.lon, r.lon[0] + 360)
    i = np.clip(np.searchsorted(la, lat) - 1, 0, la.size - 2)
    k = np.clip(np.searchsorted(lo, lon % 360, side="right") - 1, 0, lo.size - 2)
    f, g = np.clip((lat - la[i]) / (la[i + 1] - la[i]), 0, 1), ((lon % 360) - lo[k]) / (lo[k + 1] - lo[k])
    return (1 - f) * ((1 - g) * xx[i, k] + g * xx[i, k + 1]) + f * ((1 - g) * xx[i + 1, k] + g * xx[i + 1, k + 1])


def zones(q):
    """Named selections of pieces of line, and their weights."""
    al, night = np.abs(q[:, 3]), q[:, 2] <= 180
    return {"night 0-40": night & (al < 40), "night 40-70": night & (al >= 40) & (al < 70), "night below 70": night & (al < 70),
            "night 70-80": night & (al >= 70), "day below 70": ~night & (al < 70), "day 70-80": ~night & (al >= 70)}, \
        q[:, 4] * np.cos(np.radians(q[:, 3]))
