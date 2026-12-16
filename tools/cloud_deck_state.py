#!/usr/bin/env python3
"""Cloud state by distance from the substellar point (docs/plans/cloud-deck-diagnosis.md).

Usage: python tools/cloud_deck_state.py RUN [RUN ...] [--first N]
Reads the snapshots fields/*.npy from the N-th on (default 3) and climatology/mean_*.npy; reads only.
RH uses the model's mixed-phase saturation (IFS ramp, 250.16-273.16 K)."""
import argparse, glob, json
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("runs", nargs="+"); ap.add_argument("--first", type=int, default=3)
a = ap.parse_args()


def qsat(t, p, eps):
    al = np.clip((t - 250.16) / 23.0, 0, 1) ** 2
    ew = 611.21 * np.exp(17.502 * (t - 273.16) / (t - 32.19))
    ei = 611.21 * np.exp(22.587 * (t - 273.16) / (t + 0.7))
    e = np.minimum(al * ew + (1 - al) * ei, 0.9 * p)
    return eps * e / (p - (1 - eps) * e)


def find(o, key):
    """The list stored under `key` anywhere in the metadata."""
    for k, v in o.items():
        if k == key and isinstance(v, list):
            return v
        if isinstance(v, dict) and (r := find(v, key)) is not None:
            return r
    return None


for run in a.runs:
    m = json.load(open(f"{run}/meta.json")); g = m["grid"]; pl = m["planet"]
    lat, lon, w = (np.array(g[k]) for k in ("lat", "lon", "weights"))
    sh, sig = (np.array(find(m, k)) for k in ("sigma_half", "sigma")); ds = np.diff(sh)
    cosz = np.cos(lat)[:, None] * np.cos(lon - np.pi)[None, :]
    ang = np.degrees(np.arccos(np.clip(cosz, -1, 1)))
    area = np.repeat(w[:, None], len(lon), 1) / (w.sum() * len(lon))
    steps = sorted(f[-10:-4] for f in glob.glob(f"{run}/fields/cl_*.npy"))[a.first:]
    load = lambda v: np.stack([np.load(f"{run}/fields/{v}_{s}.npy") for s in steps]).astype(float)
    cl, wp, t, q, ps, clt = (load(v) for v in ("cl", "cldwp", "t", "q", "ps", "clt"))
    ps = ps.reshape(len(steps), *area.shape); clt = clt.reshape(ps.shape)
    p = sig[None, :, None, None] * ps[:, None]
    rh = q / qsat(t, p, pl["gas_constant"] / 461.5)
    dm = ds[None, :, None, None] * ps[:, None] / pl["gravity"]
    r = np.where(cl > 1e-3, wp / dm, np.nan)
    mean = lambda v: np.load(f"{run}/climatology/mean_{v}.npy").astype(float).reshape(area.shape)
    cm = {v: mean(v) for v in ("asr", "asr_cs", "rsdt", "olr", "olr_cs", "precip", "precip_conv", "conv_active",
                               "clt", "clwvi", "pw", "ts", "sic")}
    print(f"\n### {run}  steps {steps}")
    print("ring      area  rsdt  alb  alb_cs SWCRE LWCRE | P   Pconv conv_act | clt  high mid low  wp(grid) pw   ts   sic")
    unit = 86400 if cm["precip"].max() < 1 else 1
    rings = [(0, 15), (15, 30), (30, 45), (45, 60), (60, 75), (75, 90), (0, 90), (90, 180), (0, 180)]
    for lo, hi in rings:
        k = (ang >= lo) & (ang < hi); aw = area * k; av = lambda x: (x * aw).sum() / aw.sum()
        s = max(av(cm["rsdt"]), 1e-9)
        bnd = lambda a_, b_: av(np.max(np.where(((sig >= a_) & (sig < b_))[None, :, None, None], cl, 0), 1).mean(0))
        print(f"{lo:3d}-{hi:3d}  {aw.sum():.3f} {s:6.0f} {1-av(cm['asr'])/s:5.3f} {1-av(cm['asr_cs'])/s:5.3f} "
              f"{av(cm['asr']-cm['asr_cs']):6.1f} {av(cm['olr_cs']-cm['olr']):5.1f} | {unit*av(cm['precip']):5.2f} "
              f"{unit*av(cm['precip_conv']):5.2f} {av(cm['conv_active']):6.4f} | {av(cm['clt']):4.2f} {bnd(.05,.44):4.2f} "
              f"{bnd(.44,.68):4.2f} {bnd(.68,1):4.2f} {av(cm['clwvi']):6.4f} {av(cm['pw']):5.1f} {av(cm['ts']):5.1f} {av(cm['sic']):4.2f}")
    for lo, hi in ((0, 30), (30, 60), (60, 90)):
        k = (ang >= lo) & (ang < hi); aw = area * k; av = lambda x: (x * aw).sum() / aw.sum()
        print(f"profile {lo}-{hi}: sigma  T   RH   cl   r_incloud[mg/kg]  grid water g/m2  q g/kg")
        for j in range(5, len(sig)):
            c = cl[:, j].mean(0)
            print(f"  {sig[j]:.3f} {av(t[:,j].mean(0)):6.1f} {av(rh[:,j].mean(0)):5.2f} {av(c):5.3f} "
                  f"{1e6*av((cl[:,j]*wp[:,j]/dm[:,j]).mean(0))/max(av(c),1e-6):6.1f} {1e3*av((cl[:,j]*wp[:,j]).mean(0)):6.2f} {1e3*av(q[:,j].mean(0)):7.3f}")
