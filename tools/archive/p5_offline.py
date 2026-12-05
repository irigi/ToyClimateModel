#!/usr/bin/env python3
"""Stage C of the joint P5 sweep: offline cloud-knob screen on a run's own state (owner
decision on the P5 sweep proposal, 2026-12-01; rule 4: the offline screen may stand in for an
online one because stage D confirms online).

    .venv/bin/python -I tools/p5_offline.py out/<run> --score <score json> --name NAME
        [--sets 64] [--snap-stride 2] [--lon-stride 4] [--workers 16] [--json out.json]

Cloud sets (the run's own knobs first, then a Latin hypercube, seed 20261201, inside the
logged ranges of docs/tuning.md): rh_crit_surface 0.75–0.95, rh_crit_upper 0.75–0.95,
water_ratio β 0.005–0.05, water_max 1e-4–1e-3 (uniform in log), conv_coef 0.05–0.25, conv_max
0.3–0.8, lts_intercept −0.75 to −0.35 (slope fixed at 0.057), low_thickness off / 320 m
(alternating). Held: rh_crit_exponent 4, low_sigma 0.8, optics, freeze-dry.

Per snapshot of year 2 (every `snap_stride`-th, every `lon_stride`-th longitude) the cloud
memory is rebuilt as the scheme builds it with each set:
- RH cloud (Sundqvist with the RH_c profile, freeze-dry at p ≥ 750 hPa, the eq. (7) gate at
  σ ≥ 0.8, none in the lowest layer; `q13_v4.rh_cloud`);
- the "slingo_lts" stratus recomputed with the set's intercept, θ at 700 hPa interpolated in
  ln p (`lts_level = "700hpa"`), θ_s from the snapshot's skin temperature over the open-ocean
  part (φ_s = 0), placed in the lower level of the most stable pair below 750 hPa, capped by
  the larger RH of that level and the one below, combined with the RH cloud by maximum;
- convective cover: the run's c_v (from `cl`, `cl_split`) scaled by conv_coef / 0.125 and
  capped at conv_max (c = b ln(1 + P) is linear in b; where the run's c_v sits at its cap 0.8
  the true P is unknown and the scaled value is a lower bound);
- water r = min(β q_s, r_max), w = r Δp / g, ice share clamp((273.15 − T)/20, 0, 1); with
  the cap, every low deck (p > 680 hPa, c_s > 0) not continuing above 680 hPa keeps
  min(1, 320 m / D) of its stratiform water (`low_thickness_deep = "exempt"`).
The model's radiation is run offline (`toyclim radiation`, daily-mean insolation, as
`tools/q13_cap.py`). Changes against the run's own set, evaluated the same way, are added to
the run's online climatology (bands, cover, CRE, net TOA); E1–E5 and the hard filters 1–2 and
cover are recomputed from these estimates; E6–E8, precipitation and closure are the run's
(clouds do not change them offline).
"""

import argparse
import json
import math
import pathlib
import sys
from multiprocessing import Pool

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import cre_bands  # noqa: E402
import q13_cap as qc  # noqa: E402
from q13_step1 import SEAS, Run  # noqa: E402
from q13_v4 import insolation, low_cover, rh_cloud, sigma_half  # noqa: E402

G, RD, CP = 9.80616, 287.04, 1004.64
KAPPA = RD / CP
P_LOW = 68000.0
H_CAP = 320.0
# (rh_crit_surface, rh_crit_upper, water_ratio, water_max, conv_coef, conv_max, lts_intercept, cap)
BASE = (0.95, 0.80, 0.03, 1.5e-4, 0.125, 0.8, -0.5573, True)
RANGES = [(0.75, 0.95), (0.75, 0.95), (0.005, 0.05), (math.log(1e-4), math.log(1e-3)),
          (0.05, 0.25), (0.3, 0.8), (-0.75, -0.35)]
GOCCP = (0.497, 0.584)
LWP_BANDS = ("10S-10N", "15-35N", "15-35S", "45-65S", "global")


def knob_sets(n, base=BASE):
    rng = np.random.default_rng(20261201)
    d = len(RANGES)
    u = np.stack([(rng.permutation(n - 1) + rng.random(n - 1)) / (n - 1) for _ in range(d)], 1)
    sets = [base]
    for i in range(n - 1):
        v = [lo + (hi - lo) * u[i, j] for j, (lo, hi) in enumerate(RANGES)]
        v[3] = math.exp(v[3])
        sets.append(tuple(v) + (i % 2 == 0,))
    return sets


def stratus(T, rh, p, ps, ts, f_ocn, intercept):
    """(level, fraction after the RH cap) of the "slingo_lts" stratus, 700 hPa form, or None."""
    if f_ocn <= 0.01:
        return None
    L = len(T)
    ks = [k for k in range(1, L) if p[k - 1] < 7e4 <= p[k]]
    if not ks:
        return None
    k = ks[0]
    x = math.log(7e4 / p[k - 1]) / math.log(p[k] / p[k - 1])
    th700 = (T[k - 1] + (T[k] - T[k - 1]) * x) * (1e5 / 7e4) ** KAPPA
    th_s = ts * (1e5 / ps) ** KAPPA
    strat = min(1.0, max(0.0, f_ocn * (0.057 * (th700 - th_s) + intercept)))
    th = T * (1e5 / p) ** KAPPA
    best, kb = None, None
    for j in range(1, L):
        if p[j] < 75000.0:
            continue
        s = (th[j] - th[j - 1]) / (p[j] - p[j - 1])
        if best is None or s < best:
            best, kb = s, j
    if kb is None:
        return None
    return kb, max(0.0, min(strat, max(rh[kb], rh[min(kb + 1, L - 1)])))


def cap_factors(c, cs, cv, dz, p):
    """Water factor per layer for the 320 m cap, deep decks exempt."""
    L = len(c)
    f = np.ones(L)
    share = np.where(c > 0, cs * (1 - cv) / np.maximum(c, 1e-12), 0.0)
    k = 0
    while k < L:
        if p[k] > P_LOW and cs[k] > 0:
            k1 = k
            while k1 + 1 < L and p[k1 + 1] > P_LOW and cs[k1 + 1] > 0:
                k1 += 1
            deep = k > 0 and p[k - 1] <= P_LOW and cs[k - 1] > 0
            if not deep:
                fk = min(1.0, H_CAP / float(np.sum(dz[k:k1 + 1])))
                f[k:k1 + 1] = 1 - (1 - fk) * share[k:k1 + 1]
            k = k1 + 1
        else:
            k += 1
    return f


def do_snapshot(args):
    path, step, lon_stride, sets = args
    run = Run(path)
    sh = sigma_half(run)
    month = run.month_of(step * run.dt)

    def ld(n):
        return np.load(run.path / "fields" / f"{n}_{step:06d}.npy").astype(float).reshape(
            -1, run.nlat, run.nlon)

    cl, cls, T, q, rh, om = (ld(n) for n in ("cl", "cl_split", "t", "q", "rh", "omega"))
    ps, ts, land, sic = (ld(n)[0] for n in ("ps", "ts", "land", "sic"))
    s0, mu = insolation(step * run.dt, run.lat)
    lons = np.arange(0, run.nlon, lon_stride)
    nk = len(sets)
    rad = np.zeros((run.nlat, nk + 1, 2))
    cov = np.zeros((run.nlat, nk))
    lwp = np.zeros((run.nlat, nk))
    cnt = np.zeros(run.nlat)
    # winter low cover over the ocean: [set, (N DJF, S JJA)] sums and weights
    wl = np.zeros((nk, 2))
    wlw = np.zeros(2)
    seas = [(0, 40, 60, "DJF"), (1, -60, -40, "JJA")]
    cols, idx = [], []
    for i in range(run.nlat):
        for j in lons:
            p_half = sh * ps[i, j]
            dp = np.diff(p_half)
            p = run.sigma * ps[i, j]
            r_ = rh[:, i, j]
            qs = q[:, i, j] / np.maximum(r_, 1e-9)
            c_run = cl[:, i, j]
            cs_run = np.minimum(cls[:, i, j], c_run)
            cv_run = np.clip(np.where(cs_run < 1, 1 - (1 - c_run) / np.maximum(1 - cs_run, 1e-12),
                                      0.0), 0, 1)
            fi = np.clip((273.15 - T[:, i, j]) / 20.0, 0, 1)
            dz = RD * T[:, i, j] / G * np.log(p_half[1:] / np.maximum(p_half[:-1], 1e-6))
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
            idx.append((i, nk))
            col1 = lambda x: x[:, None]  # noqa: E731
            win = [w for w, lo, hi, s in seas
                   if lo <= run.lat[i] <= hi and month in SEAS[s] and fl < 0.5]
            for w in win:
                wlw[w] += run.w[i]
            strat_cache = {}
            for ik, (s, u, beta, rmax, cc, cm, icpt, cap) in enumerate(sets):
                c_rh = rh_cloud(col1(r_), col1(q[:, i, j]), col1(om[:, i, j]), col1(p),
                                col1(run.sigma), s, u, 4.0, 0.8)[:, 0]
                cs = c_rh.copy()
                if icpt not in strat_cache:
                    strat_cache[icpt] = stratus(T[:, i, j], r_, p, ps[i, j], ts[i, j], f_ocn, icpt)
                st = strat_cache[icpt]
                if st is not None:
                    cs[st[0]] = max(cs[st[0]], st[1])
                cv = np.where(cv_run > 0, np.minimum(cm, cv_run * cc / 0.125), 0.0)
                c = 1 - (1 - cs) * (1 - cv)
                w = np.where(c > 0, np.minimum(beta * qs, rmax) * dp / G, 0.0)
                if cap:
                    w = w * cap_factors(c, cs, cv, dz, p)
                col = dict(base)
                col["cloud"] = list(c) + list((1 - fi) * w) + list(fi * w)
                cols.append(col)
                idx.append((i, ik))
                cov[i, ik] += qc.mr_total(c)
                lwp[i, ik] += float(np.sum(c * (1 - fi) * w))
                for wi in win:
                    wl[ik, wi] += run.w[i] * float(low_cover(c[:, None], p[:, None])[0])
            cnt[i] += 1
    res = qc.radiate(cols)
    for (i, iv), (o, s) in zip(idx, res):
        rad[i, iv, 0] += o
        rad[i, iv, 1] += s
    return rad, cov, lwp, cnt, wl, wlw


def band_mean(lat, z, lo, hi):
    sel = (lat >= lo) & (lat <= hi)
    w = np.cos(np.radians(lat[sel]))
    return float(np.sum(w * z[sel]) / np.sum(w))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--score", required=True, help="tools/p5_score.py json holding this run")
    ap.add_argument("--name", required=True, help="the run's name in that json")
    ap.add_argument("--sets", type=int, default=64)
    ap.add_argument("--snap-stride", type=int, default=2)
    ap.add_argument("--lon-stride", type=int, default=4)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--json")
    a = ap.parse_args()
    run = Run(ROOT / a.run)
    sc = json.loads(pathlib.Path(a.score).read_text())[a.name]
    sets = knob_sets(a.sets)
    steps = [int(f.stem.split("_")[-1]) for t, f in run.snaps("cl") if t >= run.year]
    steps = steps[::a.snap_stride]
    jobs = [(str(run.path), s, a.lon_stride, sets) for s in steps]
    tot = None
    with Pool(a.workers) as pool:
        for r in pool.imap_unordered(do_snapshot, jobs):
            tot = list(r) if tot is None else [x + y for x, y in zip(tot, r)]
    rad, cov, lwp, cnt, wl, wlw = tot
    rad /= cnt[:, None, None]
    cov /= cnt[:, None]
    lwp /= cnt[:, None]
    wl /= np.maximum(wlw, 1e-12)[None, :]
    lat = np.asarray(run.lat)
    nk = len(sets)
    sw = rad[:, nk, 1][:, None] - rad[:, :nk, 1]
    lw = rad[:, nk, 0][:, None] - rad[:, :nk, 0]
    p4 = sc["p4"]
    asr = p4["olr"] + p4["net_toa"]
    insol = asr / (1 - p4["albedo"])  # global-mean insolation of the run
    glob = lambda z: band_mean(lat, z, -90, 90)  # noqa: E731
    bands = cre_bands.BANDS[:-1]
    area = {n: math.sin(math.radians(hi)) - math.sin(math.radians(lo)) for n, lo, hi in bands}
    cz = sc["ceres_bands"]
    obs = __import__("p5_score").obs_lwp()
    zc0 = np.asarray(sc["zonal_clt"])
    out = {"run": a.run, "name": a.name, "snapshots": len(steps), "sets": []}
    for ik, ks in enumerate(sets):
        dsw, dlw = sw[:, ik] - sw[:, 0], lw[:, ik] - lw[:, 0]
        dcov = cov[:, ik] - cov[:, 0]
        d_sw, d_lw = glob(dsw), glob(dlw)
        e = {"knobs": dict(zip(("rh_crit_surface", "rh_crit_upper", "water_ratio", "water_max",
                                "conv_coef", "conv_max", "lts_intercept", "low_thickness"),
                               [float(x) for x in ks[:7]] + [H_CAP if ks[7] else 0.0]))}
        e["albedo"] = p4["albedo"] - d_sw / insol
        e["olr"] = p4["olr"] - d_lw
        e["net_toa"] = p4["net_toa"] + d_sw + d_lw
        e["sw_cre"], e["lw_cre"] = p4["sw_cre"] + d_sw, p4["lw_cre"] + d_lw
        zcov = zc0 + dcov
        e["cover"] = glob(zcov)
        b = {}
        for n, lo, hi in bands:
            b[n] = {"sw": sc["bands"][n]["sw"] + band_mean(lat, dsw, lo, hi),
                    "lw": sc["bands"][n]["lw"] + band_mean(lat, dlw, lo, hi),
                    "clt": sc["bands"][n]["clt"] + band_mean(lat, dcov, lo, hi)}
        e2 = sum(area[n] * ((b[n]["sw"] - cz[n]["sw"]) ** 2 + (b[n]["lw"] - cz[n]["lw"]) ** 2)
                 for n in area)
        e["band_error"] = math.sqrt(e2 / (2 * sum(area.values())))
        tn = b["20°S–20°N"]["sw"] + b["20°S–20°N"]["lw"]
        e["trop_net_cre"] = tn
        e3 = math.sqrt(sum(area[n] * (b[n]["clt"] - cz[n]["clt"]) ** 2 for n in area)
                       / sum(area.values()))
        # LWP: the run's online value times the offline ratio set / own set
        lw_on = sc["lwp"]
        lwb = {}
        for n, lo, hi in [(x[0], x[1], x[2]) for x in __import__("water_path").BANDS]:
            r0 = band_mean(lat, lwp[:, 0], lo, hi)
            lwb[n] = lw_on[n] * (band_mean(lat, lwp[:, ik], lo, hi) / r0 if r0 > 0 else 1.0)
        e["lwp"] = lwb
        e4 = math.sqrt(np.mean([math.log(lwb[n] / obs[n]) ** 2 for n in LWP_BANDS]))
        wlo = [sc["winter_low"][x] + wl[ik, x] - wl[0, x] for x in range(2)]
        e["winter_low"] = wlo
        E = dict(sc["E"])
        E["E1"] = e["band_error"] / 5
        E["E2"] = abs(tn - cz["20°S–20°N"]["net"]) / 10
        E["E3"] = e3 / 0.08
        E["E4"] = e4 / math.log(2)
        E["E5"] = (abs(wlo[0] - GOCCP[0]) + abs(wlo[1] - GOCCP[1])) / 2 / 0.10
        e["E"] = E
        e["J"] = sum(v * v for v in E.values())
        e["J_cloud"] = sum(E[k] ** 2 for k in ("E1", "E2", "E3", "E4", "E5"))
        e["crit12"] = (0.27 <= e["albedo"] <= 0.33 and 228 <= e["olr"] <= 250
                       and abs(e["net_toa"]) <= 8 and -60 <= e["sw_cre"] <= -30
                       and 15 <= e["lw_cre"] <= 35)
        e["eligible"] = bool(e["crit12"] and e["cover"] >= 0.51 and sc["filters"]["closure"]
                             and sc["filters"]["precip"] and sc["filters"]["map_corr"])
        e["zonal_cover"] = list(zcov)
        out["sets"].append(e)
    ok = [i for i, e in enumerate(out["sets"]) if e["eligible"]]
    best = min(ok, key=lambda i: out["sets"][i]["J"]) if ok else None
    out["best"] = best
    s0_ = out["sets"][0]
    print(f"{a.name}: {len(steps)} snapshots; own set J {s0_['J']:.2f} "
          f"(eligible {s0_['eligible']}); {len(ok)} of {nk} sets eligible; best "
          + (f"#{best} J {out['sets'][best]['J']:.2f} knobs {out['sets'][best]['knobs']}"
             if best is not None else "none"))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
