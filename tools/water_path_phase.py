#!/usr/bin/env python3
"""What E4 compares: two diagnostics beside the liquid water path against Cloud_cci (question 149).

    .venv/bin/python tools/water_path_phase.py [label=RUN ...] [--obs reference/raw/cloud_cci]

Not part of any score or pass rule. Written after the result of the cloud-water year was known.
E4 = rms over the five regions of ln(model / observed), divided by ln 2. Three versions:

  E4        all model liquid, sum_k cl w (1 - f_ice), against clwvi - clivi (as in tools/p5_score.py)
  total     liquid + ice against clwvi
  visible   model liquid weighted with the clear fraction of ice cloud above it, random overlap:
            sum_k cl_k w_k (1 - f_ice_k) prod_{j above k} (1 - ice_j), with ice_j = cl_j where
            f_ice_j > 0.5 and the in-cloud path w_j exceeds a threshold (0, 5, 20 g m-2), else 0;
            against clwvi - clivi

cl cover, w in-cloud path per layer (`cldwp`), f_ice = clamp((273.15 - T) / 20, 0, 1) from the
snapshots; level 0 is the model top. "visible" is a crude stand-in for a satellite simulator:
random overlap hides more than maximum overlap would, the threshold is a guess, and the ice cloud's
liquid share is still counted where it is not covered.
"""
import argparse
import glob
import math

import numpy as np
import water_path as wp

BANDS = [b for b in wp.BANDS if b[0] != "20S-20N"]
THRESHOLDS = (0.0, 5.0, 20.0)  # in-cloud path of an ice layer that hides what is below, g m-2


def e4(model, obs):
    return math.sqrt(np.mean([math.log(a / b) ** 2 for a, b in zip(model, obs)])) / math.log(2)


def bands(lat, z):
    ok = np.isfinite(z)
    return [1e3 * wp.band_mean(lat[ok], z[ok], lo, hi) for _, lo, hi in BANDS]


def visible(run, n):
    """Zonal-mean liquid path not under ice cloud, for each threshold, over the last n snapshots."""
    files = sorted(glob.glob(f"{run}/fields/cldwp_*.npy"))[-n:]
    acc = {th: 0.0 for th in THRESHOLDS}
    for f in files:
        w, c, t = (np.load(f.replace("cldwp_", v)).astype(float) for v in ("cldwp_", "cl_", "t_"))
        fi = np.clip((273.15 - t) / 20.0, 0.0, 1.0)
        for th in THRESHOLDS:
            clear = np.cumprod(1 - np.where((fi > 0.5) & (w * 1e3 > th), c, 0.0), axis=0)
            above = np.concatenate([np.ones_like(clear[:1]), clear[:-1]])
            acc[th] = acc[th] + (c * w * (1 - fi) * above).sum(0).mean(-1) / len(files)
    return acc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="*", default=["control=out/q141/year", "run=out/q146/year"])
    ap.add_argument("--obs", default="reference/raw/cloud_cci")
    a = ap.parse_args()
    o = wp.obs(a.obs)
    liq, tot = bands(o["lat"], o["lwp"]), bands(o["lat"], o["cwp"])

    def row(label, v, ref=None):
        cells = "".join(f"{x:8.1f}" + (f" ({x / r:4.2f})" if ref else " " * 7) for x, r in zip(v, ref or v))
        print(f"{label:32s}{cells}" + (f"  {e4(v, ref):.3f}" if ref else ""))

    print(f"{'g m-2 (ratio to observed)':32s}" + "".join(f"{b[0]:>8s}{'':7s}" for b in BANDS) + "  E4-like")
    row("Cloud_cci clwvi - clivi", liq)
    row("Cloud_cci clwvi", tot)
    for r in a.runs:
        label, path = r.split("=", 1)
        m = wp.model(path)
        row(f"{label}: all liquid (E4)", bands(m["lat"], m["lwp"]), liq)
        row(f"{label}: liquid + ice", bands(m["lat"], m["lwp"] + m["iwp"]), tot)
        for th, z in visible(path, m["n"]).items():
            row(f"{label}: visible liquid, > {th:g}", bands(m["lat"], z), liq)


if __name__ == "__main__":
    main()
