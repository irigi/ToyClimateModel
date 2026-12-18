#!/usr/bin/env python3
"""P10 G2: spectral slope of relief, measured on ETOPO5 (the calibration of step b) and on a generated
heightmap with the same method (acceptance row 4, record).

Method (no published method copied; stated in docs/plans/p10-g2-relief.md, section 3):
- square patches of 128 x 128 points, spaced dlat = 1/12 deg in latitude and dlat / cos(lat) in
  longitude (linear interpolation along the row), so the patch is locally isotropic, about 1190 km
  on a side on Earth; centres every 10 deg of latitude between 60 S and 60 N and every 10 deg of
  longitude;
- a plane removed by least squares, a 2-D Hann window, the 2-D periodogram radially averaged in
  bins of |k|;
- a patch is "land" if >= 90 % of its points are above 0 m, "ocean" if >= 90 % are below;
- the slope beta of P(k) ~ k^-beta is fitted by least squares in log-log over wavelengths
  [lam_min, lam_max] (default 56-470 km: from two pixels of the 0.25 deg grid to twice the cell of
  the history's level-5 icosphere), on the mean spectrum of each class.

Usage:
  tools/g2_etopo_spectrum.py etopo [--out docs/figures/P10/g2_spectrum_etopo.png]
  tools/g2_etopo_spectrum.py map <heightmap.npy> [--label NAME] [--out ...]
Prints a JSON line per class.
"""
import argparse
import json
import sys

import numpy as np

ETOPO = "/home/blue-whale/Projects/ToyClimateModel/reference/derived/earth_heightmap.npy"
RADIUS_KM = 6371.0
N = 128


def patches(h):
    nlat, nlon = h.shape
    dlat = 180.0 / nlat
    lats = 90.0 - (np.arange(nlat) + 0.5) * dlat
    lons = (np.arange(nlon) + 0.5) * dlat
    out = []
    for clat in range(-60, 61, 10):
        for clon in range(0, 360, 10):
            # rows: N points spaced dlat around clat (in steps of whole rows)
            i0 = int(round((90.0 - clat) / dlat - N / 2))
            rows = np.arange(i0, i0 + N)
            if rows[0] < 0 or rows[-1] >= nlat:
                continue
            c = np.cos(np.radians(clat))
            plon = clon + (np.arange(N) - N / 2) * dlat / c
            p = np.empty((N, N))
            for a, i in enumerate(rows):
                row = h[i]
                x = (plon - lons[0]) / dlat
                x0 = np.floor(x).astype(int)
                f = x - x0
                p[a] = row[x0 % nlon] * (1 - f) + row[(x0 + 1) % nlon] * f
            out.append((clat, clon, p, dlat * np.pi / 180 * RADIUS_KM))
    return out


def spectrum(p, dx):
    n = p.shape[0]
    y, x = np.mgrid[0:n, 0:n]
    a = np.c_[x.ravel(), y.ravel(), np.ones(n * n)]
    coef, *_ = np.linalg.lstsq(a, p.ravel(), rcond=None)
    q = p - (a @ coef).reshape(n, n)
    w = np.outer(np.hanning(n), np.hanning(n))
    f = np.fft.fftshift(np.fft.fft2(q * w))
    pw = np.abs(f) ** 2
    k = np.fft.fftshift(np.fft.fftfreq(n, d=dx))
    kx, ky = np.meshgrid(k, k)
    kr = np.hypot(kx, ky)
    edges = np.arange(1, n // 2 + 1) / (n * dx)
    idx = np.digitize(kr.ravel(), edges)
    s = np.bincount(idx, pw.ravel(), len(edges) + 1)
    c = np.bincount(idx, minlength=len(edges) + 1)
    kc = 0.5 * (edges[:-1] + edges[1:])
    return kc, s[1:len(edges)] / np.maximum(c[1:len(edges)], 1)


def fit(k, p, lam_min, lam_max):
    lam = 1.0 / k
    sel = (lam >= lam_min) & (lam <= lam_max) & (p > 0)
    b, a = np.polyfit(np.log(k[sel]), np.log(p[sel]), 1)
    return -b, int(sel.sum())


def measure(h, label, lam_min, lam_max):
    res = {}
    spectra = {}
    for clat, clon, p, dx in patches(h):
        land = (p > 0).mean()
        cls = "land" if land >= 0.9 else "ocean" if land <= 0.1 else None
        if cls is None:
            continue
        k, s = spectrum(p, dx)
        spectra.setdefault(cls, []).append(s)
    for cls, ss in spectra.items():
        mean = np.mean(ss, axis=0)
        beta, npts = fit(k, mean, lam_min, lam_max)
        # spread: beta of each patch
        each = [fit(k, s, lam_min, lam_max)[0] for s in ss]
        res[cls] = dict(
            label=label,
            cls=cls,
            patches=len(ss),
            beta=round(float(beta), 3),
            beta_patch_p10=round(float(np.percentile(each, 10)), 3),
            beta_patch_p50=round(float(np.percentile(each, 50)), 3),
            beta_patch_p90=round(float(np.percentile(each, 90)), 3),
            fit_points=npts,
            lam_km=[lam_min, lam_max],
            k=k.tolist(),
            spectrum=mean.tolist(),
        )
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["etopo", "map"])
    ap.add_argument("path", nargs="?")
    ap.add_argument("--label", default=None)
    ap.add_argument("--lam-min", type=float, default=56.0)
    ap.add_argument("--lam-max", type=float, default=470.0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    if a.what == "etopo":
        h = np.load(ETOPO).astype(np.float64)
        label = a.label or "ETOPO5"
    else:
        h = np.load(a.path).astype(np.float64)
        label = a.label or a.path
    res = measure(h, label, a.lam_min, a.lam_max)
    for cls, r in res.items():
        print(json.dumps({k: v for k, v in r.items() if k not in ("k", "spectrum")}))
    if a.json:
        with open(a.json, "w") as f:
            json.dump(res, f)
    if a.out:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(6, 4.5))
        for cls, r in res.items():
            k = np.array(r["k"])
            ax.loglog(1 / k, r["spectrum"], label=f"{cls}: beta {r['beta']} ({r['patches']} patches)")
        ax.axvspan(a.lam_min, a.lam_max, color="0.9")
        ax.invert_xaxis()
        ax.set_xlabel("wavelength [km]")
        ax.set_ylabel("mean radial power [m^2 per bin]")
        ax.set_title(f"{label}: relief spectrum; fit band shaded")
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(a.out, dpi=110)


if __name__ == "__main__":
    sys.exit(main())
