#!/usr/bin/env python3
"""Stage A of the joint P5 sweep: how much of the L32 − L26 difference in the 20°S–20°N net
CRE comes from the RH cloud fraction being computed per half-layer (owner decision on the P5
sweep proposal, 2026-12-01: "measure offline how much is the RH fraction per layer").

    .venv/bin/python -I tools/p5_stage_a.py out/p5/A/b1 [--snap-stride 2] [--lon-stride 4]

On the L32 run's own state (year 2) the cloud memory is rebuilt twice with the run's knobs
(r3 + corrected freeze-dry + `low_thickness` 320 m, θ at 700 hPa, deep decks exempt), as in
`tools/p5_offline.py`:
- "own": the RH cloud of every L32 layer from that layer's RH (what the model does);
- "merged": the RH cloud of each pair of L32 half-layers that together make one L26 layer is
  computed once, from the pair's RH (Δp-weighted q over Δp-weighted q_s) at the L26 full σ,
  and given to both halves; the lowest L26 layer gets none (the scheme's lowest-layer rule).
Stratus, convective cloud, water, cap and radiation are the same in both. The difference
"own − merged" is the RH-fraction-per-layer part of b − a.
"""
import argparse
import json
import pathlib
import sys
from multiprocessing import Pool

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import p5_offline as po  # noqa: E402
import q13_cap as qc  # noqa: E402
from q13_step1 import Run  # noqa: E402
from q13_v4 import insolation, rh_cloud, sigma_half  # noqa: E402


def do_snapshot(args):
    path, step, lon_stride = args
    run = Run(path)
    sh = sigma_half(run)
    r26 = Run(ROOT / "out/p5/A/a1")  # an L26 run: its half and full σ
    l26 = sigma_half(r26)
    # L26 layer of each L32 layer (by the layer midpoint)
    mid = 0.5 * (sh[1:] + sh[:-1])
    parent = np.searchsorted(l26, mid) - 1
    sig26 = np.asarray(r26.sigma)

    def ld(n):
        return np.load(run.path / "fields" / f"{n}_{step:06d}.npy").astype(float).reshape(
            -1, run.nlat, run.nlon)

    cl, cls, T, q, rh, om = (ld(n) for n in ("cl", "cl_split", "t", "q", "rh", "omega"))
    ps, ts, land, sic = (ld(n)[0] for n in ("ps", "ts", "land", "sic"))
    s0, mu = insolation(step * run.dt, run.lat)
    rows = np.where(np.abs(run.lat) <= 20)[0]
    lons = np.arange(0, run.nlon, lon_stride)
    s, u, beta, rmax, cc, cm, icpt, cap = po.BASE
    out = np.zeros((run.nlat, 3, 2))  # clear, own, merged × (olr, swup)
    cnt = np.zeros(run.nlat)
    cols, idx = [], []
    for i in rows:
        for j in lons:
            p_half = sh * ps[i, j]
            dp = np.diff(p_half)
            p = run.sigma * ps[i, j]
            r_ = rh[:, i, j]
            qs = q[:, i, j] / np.maximum(r_, 1e-9)
            c_run = cl[:, i, j]
            cs_run = np.minimum(cls[:, i, j], c_run)
            cv = np.clip(np.where(cs_run < 1, 1 - (1 - c_run) / np.maximum(1 - cs_run, 1e-12),
                                  0.0), 0, 1)
            fi = np.clip((273.15 - T[:, i, j]) / 20.0, 0, 1)
            dz = po.RD * T[:, i, j] / po.G * np.log(p_half[1:] / np.maximum(p_half[:-1], 1e-6))
            fl = land[i, j]
            f_ocn = (1 - fl) * (1 - sic[i, j])
            snow = np.clip((273.0 - ts[i, j]) / 10.0, 0, 1)
            a_land = [0.15 * (1 - snow) + 0.96 * snow, 0.30 * (1 - snow) + 0.68 * snow]
            a_ocn = [0.06 * (1 - sic[i, j]) + 0.73 * sic[i, j],
                     0.06 * (1 - sic[i, j]) + 0.33 * sic[i, j]]
            alb = [a_ocn[b] * (1 - fl) + a_land[b] * fl for b in range(2)]
            base = {"p_half": list(p_half), "t": list(T[:, i, j]), "q": list(q[:, i, j]),
                    "ts": float(ts[i, j]), "albedo": alb, "s0": float(s0[i]),
                    "mu0": float(mu[i]), "t_eff": 5772.0, "co2_ppm": 400.0, "mu_min": 0.05}
            cols.append(dict(base))
            idx.append((i, 0))
            col1 = lambda x: x[:, None]  # noqa: E731
            own = rh_cloud(col1(r_), col1(q[:, i, j]), col1(om[:, i, j]), col1(p),
                           col1(run.sigma), s, u, 4.0, 0.8)[:, 0]
            # merged: per L26 layer, Δp-weighted q and q_s, ω; at the L26 σ
            n26 = len(sig26)
            qm, qsm, om_m, dpm = (np.zeros(n26) for _ in range(4))
            for k in range(len(p)):
                pk = parent[k]
                qm[pk] += q[k, i, j] * dp[k]
                qsm[pk] += qs[k] * dp[k]
                om_m[pk] += om[k, i, j] * dp[k]
                dpm[pk] += dp[k]
            qm, qsm, om_m = qm / dpm, qsm / dpm, om_m / dpm
            p26 = sig26 * ps[i, j]
            c26 = rh_cloud(col1(qm / qsm), col1(qm), col1(om_m), col1(p26), col1(sig26),
                           s, u, 4.0, 0.8)[:, 0]
            merged = c26[parent]
            st = po.stratus(T[:, i, j], r_, p, ps[i, j], ts[i, j], f_ocn, icpt)
            for v, crh in ((1, own), (2, merged)):
                cs = crh.copy()
                if st is not None:
                    cs[st[0]] = max(cs[st[0]], st[1])
                c = 1 - (1 - cs) * (1 - cv)
                w = np.where(c > 0, np.minimum(beta * qs, rmax) * dp / po.G, 0.0)
                w = w * po.cap_factors(c, cs, cv, dz, p)
                col = dict(base)
                col["cloud"] = list(c) + list((1 - fi) * w) + list(fi * w)
                cols.append(col)
                idx.append((i, v))
            cnt[i] += 1
    res = qc.radiate(cols)
    for (i, v), (o, sw) in zip(idx, res):
        out[i, v, 0] += o
        out[i, v, 1] += sw
    return out, cnt


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--snap-stride", type=int, default=2)
    ap.add_argument("--lon-stride", type=int, default=4)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--json")
    a = ap.parse_args()
    run = Run(ROOT / a.run)
    steps = [int(f.stem.split("_")[-1]) for t, f in run.snaps("cl") if t >= run.year]
    steps = steps[::a.snap_stride]
    tot = None
    with Pool(a.workers) as pool:
        for r in pool.imap_unordered(do_snapshot, [(str(run.path), s, a.lon_stride)
                                                     for s in steps]):
            tot = list(r) if tot is None else [x + y for x, y in zip(tot, r)]
    out, cnt = tot
    rows = cnt > 0
    out = out[rows] / cnt[rows, None, None]
    lat = np.asarray(run.lat)[rows]
    w = np.cos(np.radians(lat))
    net = lambda v: float(np.sum(w * ((out[:, 0, 1] - out[:, v, 1]) + (out[:, 0, 0] - out[:, v, 0])))  # noqa: E731,E501
                          / np.sum(w))
    res = {"snapshots": len(steps), "own_net_cre": net(1), "merged_net_cre": net(2),
           "rh_per_layer_part": net(1) - net(2)}
    print(json.dumps(res, indent=1))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
