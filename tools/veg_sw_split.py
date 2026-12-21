#!/usr/bin/env python3
"""Split of the clear-sky SW change over land, vegetated (V) against vegetation off (G) (coordinator ruling 5 of
2026-12-20). An estimate from monthly means; one thread; saved output only.

    .venv/bin/python -I tools/veg_sw_split.py --veg out/pv/t42_veg_year5 --gate <gate run> --seg1 out/pv/t42_acc_s1

Surface albedo from the model's own formulas (tools/veg_toa_attrib.surface_albedo) on each run's monthly f, v, snow, T_s:
  a_V = albedo(f, v, S_V), a_V0 = albedo(f, v, 0); a_G = albedo(0, 0, S_G), a_G0 = albedo(0, 0, 0) (bare = PV-off land)
  (ii) snow-free land darker: a_V0 - a_G0;  (i) snow masking (change of the snow effect): (a_V - a_V0) - (a_G - a_G0)
TOA change of each part: -k * rsdt * da, month by month and cell by cell, one scalar k (clear-sky two-way factor)
fitted by least squares over all land cell-months of the measured d(asr_cs); (iii) remainder = measured - (i) - (ii).
Land = land fraction > 0.5; contributions to the global mean [W m-2] in 30-degree bands.
"""
import argparse
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import veg_compare as vc  # noqa: E402
from veg_toa_attrib import clim, surface_albedo, vis_fraction  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--veg", required=True)
    ap.add_argument("--gate", required=True)
    ap.add_argument("--seg1", required=True)
    a = ap.parse_args()
    land = vc.last(a.seg1, "land")[0]
    nlat, nlon = land.shape
    wg = vc.gaussian_weights(nlat, nlon) / nlon / 2.0
    lat = np.degrees(np.arcsin(np.polynomial.legendre.leggauss(nlat)[0][::-1]))[:, None] * np.ones((1, nlon))
    L = land > 0.5
    vf = vis_fraction()
    f, v = clim(a.veg, "treefrac")[1], clim(a.veg, "vegfrac")[1]
    sV, tV = clim(a.veg, "snw")[1], clim(a.veg, "ts")[1]
    sG, tG = clim(a.gate, "snw")[1], clim(a.gate, "ts")[1]
    rs = 0.5 * (clim(a.veg, "rsdt")[1] + clim(a.gate, "rsdt")[1])
    dasr = clim(a.veg, "asr_cs")[1] - clim(a.gate, "asr_cs")[1]
    z = np.zeros_like(f)
    aV, aV0 = surface_albedo(f, v, sV, tV, vf), surface_albedo(f, v, 0 * sV, tV, vf)
    aG, aG0 = surface_albedo(z, z, sG, tG, vf), surface_albedo(z, z, 0 * sG, tG, vf)
    x_free = -rs * (aV0 - aG0)
    x_snow = -rs * ((aV - aV0) - (aG - aG0))
    m = np.broadcast_to(L, dasr.shape)
    xs = (x_free + x_snow)[m]
    k = float((xs * dasr[m]).sum() / (xs * xs).sum())
    r2 = 1 - ((dasr[m] - k * xs) ** 2).sum() / ((dasr[m] - dasr[m].mean()) ** 2).sum()
    print(f"fitted clear-sky two-way factor k = {k:.3f} (R2 over land cell-months {r2:.2f})")
    parts = {"measured": dasr.mean(axis=0), "(i) snow masking": k * x_snow.mean(axis=0),
             "(ii) snow-free darker": k * x_free.mean(axis=0)}
    parts["(iii) remainder"] = parts["measured"] - parts["(i) snow masking"] - parts["(ii) snow-free darker"]
    bands = [(-90, -60), (-60, -30), (-30, 0), (0, 30), (30, 60), (60, 90)]
    print(f"{'land, W m-2 of global mean':28s}" + "".join(f"{lo:+d}..{hi:+d}".rjust(10) for lo, hi in bands) + "     total")
    for n, d in parts.items():
        c = d * wg
        print(f"{n:28s}" + "".join(f"{c[(lat >= lo) & (lat < hi) & L].sum():10.2f}" for lo, hi in bands)
              + f"{c[L].sum():10.2f}")
    for n, d in (("(i) surface only, k = 1", x_snow), ("(ii) surface only, k = 1", x_free)):
        print(f"{n:28s} total {(d.mean(axis=0) * wg)[L].sum():.2f}")


if __name__ == "__main__":
    main()
