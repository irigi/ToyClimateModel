#!/usr/bin/env python3
"""P5 step 2b (owner decision of 2026-12-02): dense offline cloud screen on one state.

    .venv/bin/python -I tools/p5_dense.py out/<run> --score <score json> --name NAME
        --own <case toml> [--sets 1024] [--snap-stride 2] [--lon-stride 4] [--workers 16]
        [--json out.json] [--check-stage-c]

The physics and the bookkeeping are those of `tools/p5_offline.py` (stage C), written over
all selected columns of a snapshot at once instead of column by column:
- RH cloud (`q13_v4.rh_cloud`), the "slingo_lts" stratus with θ at 700 hPa interpolated in
  ln p, convective cover scaled from the run's own c_v, water r = min(β q_s, r_max), the
  320 m cap with deep decks exempt, the model's radiation offline (`toyclim radiation`,
  daily-mean insolation), changes against the run's own set added to the run's online
  climatology;
- one generalisation: the run's own convective coefficient b₀ and cap (from `--own`) replace
  stage C's fixed 0.125 / 0.8 in c_v ← min(cap, c_v,run · b / b₀) (stage C screened states
  that all ran with 0.125 / 0.8; the T42 d7 state ran with 0.1576 / 0.7352).

Cloud sets: the run's own set first; then the named sets a1 (stage-B base), d7 and d4; then a
Latin hypercube of `--sets` sets (seed 20261203) in the same seven knobs and ranges as stage C:
RH_c surface and upper 0.75–0.95, β 0.005–0.05, r_max 1e-4–1e-3 (uniform in log), conv_coef
0.05–0.25, conv_max 0.3–0.8, lts_intercept −0.75 to −0.35. `low_thickness` is 320 m in every
set (it is a fixed published value, not a knob, and d7 and d4 have it on; stage C alternated
it).

Per set: the stage-C outputs (albedo, OLR, net TOA, SW / LW CRE, cover, band error, E1–E8, J,
the hard filters) plus the bands' SW / LW / net CRE and cover, the 45–65°S liquid path and the
shape test (`q13_cap_report.shape_test`) with the latitude of the northern 40–70° maximum and
its distance in rows from the band's poleward row.

`--check-stage-c`: evaluate the 64 stage-C sets with b₀ = 0.125 / 0.8 and compare with the
stage-C json of the same state (written to stdout; for the equivalence check only).
"""

import argparse
import json
import math
import pathlib
import sys
import tomllib
from multiprocessing import Pool

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import cre_bands  # noqa: E402
import p5_offline as po  # noqa: E402
import q13_cap as qc  # noqa: E402
import water_path  # noqa: E402
from q13_cap_report import shape_test  # noqa: E402
from q13_step1 import SEAS, Run  # noqa: E402
from q13_v4 import insolation, low_cover, rh_cloud, sigma_half, total_cover  # noqa: E402

G, RD, CP = po.G, po.RD, po.CP
KAPPA = RD / CP
P_LOW = po.P_LOW
H_CAP = po.H_CAP
KEYS = ("rh_crit_surface", "rh_crit_upper", "water_ratio", "water_max", "conv_coef",
        "conv_max", "lts_intercept")
CODE_DEFAULT = {"rh_crit_surface": 0.95, "rh_crit_upper": 0.90, "water_ratio": 0.03,
                "water_max": 5e-4, "conv_coef": 0.125, "conv_max": 0.8,
                "lts_intercept": -0.5573}
A1 = po.BASE
D7 = (0.7550314347834994, 0.8737760561353968, 0.017098741251785416, 0.0002800246138883992,
      0.1576120454199349, 0.7352094944868224, -0.4497953733767561, True)
D4 = None  # filled from the stage-C json of r10_h07_t0_pt (its best set)


def own_set(case):
    c = tomllib.loads(pathlib.Path(case).read_text()).get("clouds", {})
    v = tuple(float(c.get(k, CODE_DEFAULT[k])) for k in KEYS)
    return v + (float(c.get("low_thickness", 0.0)) > 0,)


def lhs(n, seed=20261203):
    rng = np.random.default_rng(seed)
    d = len(po.RANGES)
    u = np.stack([(rng.permutation(n) + rng.random(n)) / n for _ in range(d)], 1)
    out = []
    for i in range(n):
        v = [lo + (hi - lo) * u[i, j] for j, (lo, hi) in enumerate(po.RANGES)]
        v[3] = math.exp(v[3])
        out.append(tuple(v) + (True,))
    return out


def cap_factors(c, cs, cv, dz, p):
    """`p5_offline.cap_factors` over columns: arrays [L, N] (top first)."""
    L = c.shape[0]
    share = np.where(c > 0, cs * (1 - cv) / np.maximum(c, 1e-12), 0.0)
    m = (p > P_LOW) & (cs > 0)
    fwd = np.zeros_like(dz)
    bwd = np.zeros_like(dz)
    for k in range(L):
        fwd[k] = np.where(m[k], dz[k] + (fwd[k - 1] if k > 0 else 0.0), 0.0)
    for k in range(L - 1, -1, -1):
        bwd[k] = np.where(m[k], dz[k] + (bwd[k + 1] if k < L - 1 else 0.0), 0.0)
    depth = fwd + bwd - dz
    deep = np.zeros(m.shape, bool)
    for k in range(L):
        if k == 0:
            continue
        start_deep = m[k] & ~m[k - 1] & (p[k - 1] <= P_LOW) & (cs[k - 1] > 0)
        deep[k] = m[k] & (start_deep | (m[k - 1] & deep[k - 1]))
    fk = np.minimum(1.0, H_CAP / np.maximum(depth, 1e-12))
    return np.where(m & ~deep, 1 - (1 - fk) * share, 1.0)


def stratus_parts(T, rh, p, ps, ts, f_ocn):
    """Intercept-independent parts of the stratus: (valid, level, LTS, RH cap) per column."""
    L, N = T.shape
    valid = f_ocn > 0.01
    lts = np.zeros(N)
    has700 = np.zeros(N, bool)
    for k in range(1, L):
        hit = (p[k - 1] < 7e4) & (7e4 <= p[k]) & ~has700
        x = np.log(7e4 / p[k - 1]) / np.log(p[k] / p[k - 1])
        th700 = (T[k - 1] + (T[k] - T[k - 1]) * x) * (1e5 / 7e4) ** KAPPA
        lts = np.where(hit, th700 - ts * (1e5 / ps) ** KAPPA, lts)
        has700 |= hit
    th = T * (1e5 / p) ** KAPPA
    s = np.full((L, N), np.inf)
    s[1:] = (th[1:] - th[:-1]) / (p[1:] - p[:-1])
    s[1:] = np.where(p[1:] >= 75000.0, s[1:], np.inf)
    kb = np.argmin(s, axis=0)
    hasb = np.isfinite(s[kb, np.arange(N)])
    cap = np.maximum(rh[kb, np.arange(N)], rh[np.minimum(kb + 1, L - 1), np.arange(N)])
    return valid & has700 & hasb, kb, lts, cap


def do_snapshot(args):
    path, step, lon_stride, sets, cc0, cm0 = args
    run = Run(path)
    sh = sigma_half(run)
    month = run.month_of(step * run.dt)

    def ld(n):
        return np.load(run.path / "fields" / f"{n}_{step:06d}.npy").astype(float).reshape(
            -1, run.nlat, run.nlon)

    lons = np.arange(0, run.nlon, lon_stride)
    sel = lambda a: a[:, :, lons].reshape(a.shape[0], -1)  # noqa: E731
    cl, cls, T, q, rh, om = (sel(ld(n)) for n in ("cl", "cl_split", "t", "q", "rh", "omega"))
    ps, ts, land, sic = (sel(ld(n))[0] for n in ("ps", "ts", "land", "sic"))
    N = ps.size
    irow = np.repeat(np.arange(run.nlat), len(lons))
    L = len(run.sigma)
    p_half = sh[:, None] * ps[None, :]
    dp = np.diff(p_half, axis=0)
    p = run.sigma[:, None] * ps[None, :]
    qs = q / np.maximum(rh, 1e-9)
    cs_run = np.minimum(cls, cl)
    cv_run = np.clip(np.where(cs_run < 1, 1 - (1 - cl) / np.maximum(1 - cs_run, 1e-12), 0.0),
                     0, 1)
    fi = np.clip((273.15 - T) / 20.0, 0, 1)
    dz = RD * T / G * np.log(p_half[1:] / np.maximum(p_half[:-1], 1e-6))
    f_ocn = (1 - land) * (1 - sic)
    snow = np.clip((273.0 - ts) / 10.0, 0, 1)
    a_land = [0.15 * (1 - snow) + 0.96 * snow, 0.30 * (1 - snow) + 0.68 * snow]
    a_ocn = [0.06 * (1 - sic) + 0.73 * sic, 0.06 * (1 - sic) + 0.33 * sic]
    alb = [a_ocn[b] * (1 - land) + a_land[b] * land for b in range(2)]
    s0, mu = insolation(step * run.dt, run.lat)
    valid, kb, lts, rcap = stratus_parts(T, rh, p, ps, ts, f_ocn)
    seas = [(0, 40, 60, "DJF"), (1, -60, -40, "JJA")]
    win = np.zeros((2, N), bool)
    for w, lo, hi, s in seas:
        if month in SEAS[s]:
            win[w] = (run.lat[irow] >= lo) & (run.lat[irow] <= hi) & (land < 0.5)
    wrow = np.asarray(run.w)[irow]
    nk = len(sets)
    cols = []
    for n in range(N):
        cols.append({"p_half": list(p_half[:, n]), "t": list(T[:, n]), "q": list(q[:, n]),
                     "ts": float(ts[n]), "albedo": [float(alb[0][n]), float(alb[1][n])],
                     "s0": float(s0[irow[n]]), "mu0": float(mu[irow[n]]), "t_eff": 5772.0,
                     "co2_ppm": 400.0, "mu_min": 0.05})
    rad = np.zeros((run.nlat, nk + 1, 2))

    def add(res, iv):
        for n, (o, sw) in enumerate(res):
            rad[irow[n], iv, 0] += o
            rad[irow[n], iv, 1] += sw

    add(qc.radiate(cols), nk)
    cov = np.zeros((run.nlat, nk))
    lwp = np.zeros((run.nlat, nk))
    wl = np.zeros((nk, 2))
    sig = run.sigma[:, None]
    batch, bidx = [], []
    for ik, (s, u, beta, rmax, cc, cm, icpt, cap) in enumerate(sets):
        cs = rh_cloud(rh, q, om, p, sig, s, u, 4.0, 0.8)
        strat = np.clip(f_ocn * (0.057 * lts + icpt), 0, 1)
        val = np.maximum(0.0, np.minimum(strat, rcap))
        cur = cs[kb, np.arange(N)]
        cs[kb, np.arange(N)] = np.where(valid, np.maximum(cur, val), cur)
        cv = np.where(cv_run > 0, np.minimum(cm, cv_run * cc / cc0), 0.0)
        c = 1 - (1 - cs) * (1 - cv)
        w = np.where(c > 0, np.minimum(beta * qs, rmax) * dp / G, 0.0)
        if cap:
            w = w * cap_factors(c, cs, cv, dz, p)
        wl_ = (1 - fi) * w
        wi_ = fi * w
        for n in range(N):
            col = dict(cols[n])
            col["cloud"] = list(c[:, n]) + list(wl_[:, n]) + list(wi_[:, n])
            batch.append(col)
        bidx.append(ik)
        np.add.at(cov[:, ik], irow, total_cover(c))
        np.add.at(lwp[:, ik], irow, np.sum(c * wl_, axis=0))
        lc = low_cover(c, p)
        for x in range(2):
            wl[ik, x] += float(np.sum(wrow[win[x]] * lc[win[x]]))
        if len(bidx) * N >= 8192 or ik == nk - 1:
            res = qc.radiate(batch)
            for j, iv in enumerate(bidx):
                add(res[j * N:(j + 1) * N], iv)
            batch, bidx = [], []
    wlw = np.array([float(np.sum(wrow[win[x]])) for x in range(2)])
    cnt = np.bincount(irow, minlength=run.nlat).astype(float)
    return rad, cov, lwp, cnt, wl, wlw


def band_mean(lat, z, lo, hi):
    s = (lat >= lo) & (lat <= hi)
    w = np.cos(np.radians(lat[s]))
    return float(np.sum(w * z[s]) / np.sum(w))


def north_max(lat, z):
    """Latitude of the 40–70°N maximum and its distance in rows from the poleward row."""
    s = (lat >= 40) & (lat <= 70)
    ls, zs = lat[s], z[s]
    order = np.argsort(ls)
    ls, zs = ls[order], zs[order]
    k = int(np.argmax(zs))
    return float(ls[k]), int(len(ls) - 1 - k)


def summarise(run, sc, sets, tot, names):
    rad, cov, lwp, cnt, wl, wlw = tot
    rad = rad / cnt[:, None, None]
    cov = cov / cnt[:, None]
    lwp = lwp / cnt[:, None]
    wl = wl / np.maximum(wlw, 1e-12)[None, :]
    lat = np.asarray(run.lat)
    nk = len(sets)
    sw = rad[:, nk, 1][:, None] - rad[:, :nk, 1]
    lw = rad[:, nk, 0][:, None] - rad[:, :nk, 0]
    p4 = sc["p4"]
    asr = p4["olr"] + p4["net_toa"]
    insol = asr / (1 - p4["albedo"])
    glob = lambda z: band_mean(lat, z, -90, 90)  # noqa: E731
    bands = cre_bands.BANDS[:-1]
    area = {n: math.sin(math.radians(hi)) - math.sin(math.radians(lo)) for n, lo, hi in bands}
    cz = sc["ceres_bands"]
    obs = __import__("p5_score").obs_lwp()
    zc0 = np.asarray(sc["zonal_clt"])
    out = []
    for ik, ks in enumerate(sets):
        dsw, dlw = sw[:, ik] - sw[:, 0], lw[:, ik] - lw[:, 0]
        dcov = cov[:, ik] - cov[:, 0]
        d_sw, d_lw = glob(dsw), glob(dlw)
        e = {"name": names[ik],
             "knobs": dict(zip(KEYS + ("low_thickness",),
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
            b[n]["net"] = b[n]["sw"] + b[n]["lw"]
        e["bands"] = b
        e2 = sum(area[n] * ((b[n]["sw"] - cz[n]["sw"]) ** 2 + (b[n]["lw"] - cz[n]["lw"]) ** 2)
                 for n in area)
        e["band_error"] = math.sqrt(e2 / (2 * sum(area.values())))
        tn = b["20°S–20°N"]["net"]
        e["trop_net_cre"] = tn
        e["so_net_cre"] = b["65–40°S"]["net"]
        e3 = math.sqrt(sum(area[n] * (b[n]["clt"] - cz[n]["clt"]) ** 2 for n in area)
                       / sum(area.values()))
        lwb = {}
        for n, lo, hi in [(x[0], x[1], x[2]) for x in water_path.BANDS]:
            r0 = band_mean(lat, lwp[:, 0], lo, hi)
            lwb[n] = sc["lwp"][n] * (band_mean(lat, lwp[:, ik], lo, hi) / r0 if r0 > 0 else 1.0)
        e["lwp"] = lwb
        e4 = math.sqrt(np.mean([math.log(lwb[n] / obs[n]) ** 2 for n in po.LWP_BANDS]))
        wlo = [sc["winter_low"][x] + wl[ik, x] - wl[0, x] for x in range(2)]
        e["winter_low"] = wlo
        E = dict(sc["E"])
        E["E1"] = e["band_error"] / 5
        E["E2"] = abs(tn - cz["20°S–20°N"]["net"]) / 10
        E["E3"] = e3 / 0.08
        E["E4"] = e4 / math.log(2)
        E["E5"] = (abs(wlo[0] - po.GOCCP[0]) + abs(wlo[1] - po.GOCCP[1])) / 2 / 0.10
        e["E"] = E
        e["J"] = sum(v * v for v in E.values())
        e["crit12"] = bool(0.27 <= e["albedo"] <= 0.33 and 228 <= e["olr"] <= 250
                           and abs(e["net_toa"]) <= 8 and -60 <= e["sw_cre"] <= -30
                           and 15 <= e["lw_cre"] <= 35)
        e["eligible"] = bool(e["crit12"] and e["cover"] >= 0.51 and sc["filters"]["closure"]
                             and sc["filters"]["precip"] and sc["filters"]["map_corr"])
        ok, notes = shape_test(lat, zcov)
        e["shape"] = bool(ok)
        e["shape_notes"] = notes
        e["n_max_lat"], e["n_max_rows_inside"] = north_max(lat, zcov)
        e["zonal_cover"] = [float(x) for x in zcov]
        out.append(e)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--score", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--own", required=True, help="the run's case file (its cloud set)")
    ap.add_argument("--sets", type=int, default=1024)
    ap.add_argument("--snap-stride", type=int, default=2)
    ap.add_argument("--lon-stride", type=int, default=4)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--max-snaps", type=int, default=0, help="timing tests only")
    ap.add_argument("--json")
    ap.add_argument("--check-stage-c", help="stage-C json of the same state")
    a = ap.parse_args()
    run = Run(ROOT / a.run)
    sc = json.loads(pathlib.Path(a.score).read_text())[a.name]
    own = own_set(a.own)
    if a.check_stage_c:
        sets = po.knob_sets(64)
        names = [f"c{i}" for i in range(64)]
        cc0, cm0 = 0.125, 0.8
    else:
        d4 = json.loads((ROOT / "out/p5/C/r10_h07_t0_pt.json").read_text())
        d4 = d4["sets"][d4["best"]]["knobs"]
        d4 = tuple(d4[k] for k in KEYS) + (d4["low_thickness"] > 0,)
        sets = [own, A1, D7, d4] + lhs(a.sets)
        names = ["own", "a1", "d7", "d4"] + [f"x{i}" for i in range(a.sets)]
        cc0, cm0 = own[4], own[5]
    steps = [int(f.stem.split("_")[-1]) for t, f in run.snaps("cl") if t >= run.year]
    steps = steps[::a.snap_stride]
    if a.max_snaps:
        steps = steps[:a.max_snaps]
    jobs = [(str(run.path), s, a.lon_stride, sets, cc0, cm0) for s in steps]
    tot = None
    with Pool(a.workers) as pool:
        for r in pool.imap_unordered(do_snapshot, jobs):
            tot = list(r) if tot is None else [x + y for x, y in zip(tot, r)]
    res = summarise(run, sc, sets, tot, names)
    if a.check_stage_c:
        ref = json.loads(pathlib.Path(a.check_stage_c).read_text())["sets"]
        worst = {}
        for k in ("J", "net_toa", "sw_cre", "lw_cre", "cover", "trop_net_cre", "band_error"):
            worst[k] = max(abs(r[k] - f[k]) for r, f in zip(res, ref))
        worst["zonal_cover"] = max(max(abs(x - y) for x, y in zip(r["zonal_cover"], f["zonal_cover"]))
                                   for r, f in zip(res, ref))
        worst["eligible_same"] = all(r["eligible"] == f["eligible"] for r, f in zip(res, ref))
        print(json.dumps(worst, indent=1))
    out = {"run": a.run, "name": a.name, "snapshots": len(steps), "snap_stride": a.snap_stride,
           "lon_stride": a.lon_stride, "own": list(own), "cc0": cc0, "cm0": cm0, "sets": res}
    ok = [e for e in res if e["eligible"]]
    print(f"{a.name}: {len(steps)} snapshots, {len(res)} sets; eligible {len(ok)}; "
          f"eligible + shape {sum(e['shape'] for e in ok)}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, default=float))


if __name__ == "__main__":
    main()
