#!/usr/bin/env python3
"""P10 G2: is the history's cell grid visible in the relief? (Owner's ruling 1 of question 120; design
docs/plans/p10-g2-relief.md, section 7.)

Two statistics, each against what chance gives (the same statistic of ETOPO at 0.25 deg on the same
cell map: Earth's relief does not know the icosphere, so its values are the null):

1. Slope maxima on cell edges. The slope |grad z| per pixel (centred differences, metres per metre,
   longitude spacing scaled by cos(lat)). A pixel is "on an edge" if one of its 4 neighbours lies in
   another cell. Over the pixels between 60 S and 60 N on land (z > 0) and on the sea floor apart: the
   share of the steepest 5 % that lie on an edge, divided by the share of all pixels on an edge. 1 is
   chance; the grid shows as > 1 (kinks at the edges) or < 1 (flats at the edges). Reported with the
   ratio of ETOPO.
2. Excess power at the cell spacing. The radially averaged 2-D spectrum of the patches of
   tools/g2_etopo_spectrum.py; a straight line in log-log is fitted over 56-940 km leaving out the
   windows around the cells' wavelength d (the mean distance between neighbouring cell centres; a
   hexagonal lattice of spacing d has its first ring at wavelength d sqrt(3)/2) and its harmonics (/2,
   /3); the excess is the mean of log10(P / fit) inside each window (decades: 0.1 = 26 % more power).
   Reported with ETOPO's.

Usage: tools/g2_grid_test.py <world dir> [<world dir> ...] [--field detail|raster|relief]
       [--etopo worlds/earth_l5] [--out fig.png] [--json out.json]
"""
import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from g2_etopo_spectrum import patches, spectrum  # noqa: E402

RADIUS_KM = 6371.0


def slope(z):
    nlat, nlon = z.shape
    lat = np.radians(90 - (np.arange(nlat) + 0.5) * 180 / nlat)
    d = np.pi / nlat * RADIUS_KM * 1000
    gy = np.zeros_like(z)
    gy[1:-1] = (z[2:] - z[:-2]) / (2 * d)
    gx = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) / (2 * d * np.cos(lat)[:, None])
    return np.hypot(gx, gy), lat


def edges(cell):
    e = np.zeros(cell.shape, bool)
    e[:-1] |= cell[:-1] != cell[1:]
    e[1:] |= cell[1:] != cell[:-1]
    e |= cell != np.roll(cell, 1, 1)
    e |= cell != np.roll(cell, -1, 1)
    return e


def edge_ratio(z, cell, top=0.05):
    s, lat = slope(z)
    e = edges(cell)
    band = (np.abs(np.degrees(lat)) <= 60)[:, None] & np.ones_like(z, bool)
    band[0] = band[-1] = False
    out = {}
    for name, m in (("land", band & (z > 0)), ("sea", band & (z <= 0))):
        w = np.broadcast_to(np.cos(lat)[:, None], z.shape)[m]
        sv, ev = s[m], e[m]
        if sv.size < 1000:
            continue
        o = np.argsort(sv)[::-1]
        cw = np.cumsum(w[o])
        steep = o[: np.searchsorted(cw, top * cw[-1]) + 1]
        chance = np.average(ev, weights=w)
        share = np.average(ev[steep], weights=w[steep])
        out[name] = dict(edge_share_all=float(chance), edge_share_steep=float(share),
                         ratio=float(share / chance), pixels=int(sv.size))
    return out


def cell_spacing_km(cell):
    """Mean centre distance of neighbouring cells, from the cell count (a sphere tiled by n hexagons of
    area 4 pi R^2 / n: d = sqrt(2 A / sqrt 3))."""
    n = int(cell.max()) + 1
    a = 4 * np.pi * RADIUS_KM**2 / n
    return float(np.sqrt(2 * a / np.sqrt(3)))


def excess(z, d_km, lam=(56.0, 940.0)):
    ss = {"land": [], "sea": []}
    k = None
    for _, _, p, dx in patches(z):
        land = (p > 0).mean()
        c = "land" if land >= 0.9 else "sea" if land <= 0.1 else None
        if c is None:
            continue
        k, s = spectrum(p, dx)
        ss[c].append(s)
    lw = 1 / k
    first = d_km * np.sqrt(3) / 2
    wins = {f"d/{h}": (first / h / 1.15, first / h * 1.15) for h in (1, 2, 3)}
    out = {}
    for c, lst in ss.items():
        if not lst:
            continue
        p = np.mean(lst, axis=0)
        sel = (lw >= lam[0]) & (lw <= lam[1]) & (p > 0)
        inwin = np.zeros_like(sel)
        for lo, hi in wins.values():
            inwin |= (lw >= lo) & (lw <= hi)
        b, a = np.polyfit(np.log10(k[sel & ~inwin]), np.log10(p[sel & ~inwin]), 1)
        r = np.log10(p) - (a + b * np.log10(k))
        res = {}
        for name, (lo, hi) in wins.items():
            m = sel & (lw >= lo) & (lw <= hi)
            res[name] = float(r[m].mean()) if m.any() else None
        out[c] = dict(patches=len(lst), wavelength_km={n: [lo, hi] for n, (lo, hi) in wins.items()},
                      excess_decades=res, k=k.tolist(), residual=r.tolist())
    return out


def run(z, cell):
    return dict(edges=edge_ratio(z, cell), spectrum=excess(z, cell_spacing_km(cell)),
                cell_spacing_km=cell_spacing_km(cell))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("worlds", nargs="+")
    ap.add_argument("--field", default="detail")
    ap.add_argument("--etopo", default="worlds/earth_l5")
    ap.add_argument("--out")
    ap.add_argument("--json")
    a = ap.parse_args()
    res = {}
    e = pathlib.Path(a.etopo)
    ecell = np.load(e / "relief" / "cell.npy").astype(np.int64)
    res["ETOPO (null)"] = run(np.load(e / "etopo_q.npy").astype(np.float64), ecell)
    for w in a.worlds:
        p = pathlib.Path(w)
        z = np.load(p / "relief" / f"{a.field}.npy").astype(np.float64)
        cell = np.load(p / "relief" / "cell.npy").astype(np.int64)
        res[f"{p.name} {a.field}"] = run(z, cell)
    for name, r in res.items():
        line = [f"{name:28s}"]
        for c in ("land", "sea"):
            if c in r["edges"]:
                line.append(f"{c}: steep-on-edge ratio {r['edges'][c]['ratio']:.3f}")
            if c in r["spectrum"]:
                x = r["spectrum"][c]["excess_decades"]
                line.append("excess " + " ".join(f"{n} {v:+.3f}" for n, v in x.items() if v is not None))
        print(" | ".join(line))
    if a.json:
        slim = {n: dict(edges=r["edges"], cell_spacing_km=r["cell_spacing_km"],
                        spectrum={c: {k: v for k, v in s.items() if k not in ("k", "residual")}
                                  for c, s in r["spectrum"].items()}) for n, r in res.items()}
        pathlib.Path(a.json).write_text(json.dumps(slim, indent=1) + "\n")
    if a.out:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 3, figsize=(16, 4.8))
        names = list(res)
        for i, c in enumerate(("land", "sea")):
            for n in names:
                s = res[n]["spectrum"].get(c)
                if s is None:
                    continue
                k = np.array(s["k"])
                ax[i].semilogx(1 / k, s["residual"], label=n, lw=2.2 if n.startswith("ETOPO") else 1.2,
                               color="k" if n.startswith("ETOPO") else None)
            s0 = res[names[0]]["spectrum"].get(c) or res[names[-1]]["spectrum"][c]
            for wn, (lo, hi) in s0["wavelength_km"].items():
                ax[i].axvspan(lo, hi, color="tab:red", alpha=0.12)
                ax[i].text(np.sqrt(lo * hi), 0.9, wn, ha="center", fontsize=8)
            ax[i].axhline(0, color="grey", lw=0.5)
            ax[i].set_xlim(940, 56)
            ax[i].set_ylim(-1, 1)
            ax[i].set_xlabel("wavelength [km]")
            ax[i].set_ylabel("log10(P / power-law fit) [decades]")
            ax[i].set_title(f"{c}: spectrum / power-law fit (red: cell wavelength d, d/2, d/3)", fontsize=9)
            ax[i].legend(fontsize=7)
        x = np.arange(len(names))
        for j, c in enumerate(("land", "sea")):
            v = [res[n]["edges"].get(c, {}).get("ratio", np.nan) for n in names]
            ax[2].bar(x + (j - 0.5) * 0.38, v, 0.38, label=c)
        ax[2].axhline(1, color="k", lw=0.8)
        ax[2].set_xticks(x)
        ax[2].set_xticklabels(names, rotation=20, ha="right", fontsize=7)
        ax[2].set_ylabel("share of steepest 5 % on cell edges / share of all pixels")
        ax[2].set_title("slope maxima on the history's cell edges (1 = chance)")
        ax[2].legend()
        fig.tight_layout()
        fig.savefig(a.out, dpi=110)


if __name__ == "__main__":
    main()
