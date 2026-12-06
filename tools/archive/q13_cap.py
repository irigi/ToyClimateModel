"""Offline sizing of a physical-thickness cap on the water path of low stratiform cloud
(P4 question 13, owner decision after the v4 analysis, 2026-11-29, step 1).

    .venv/bin/python -I tools/q13_cap.py size out/p4/q13scr/s1_ref [--lon-stride 2]
        [--workers 12] [--json out/p4/q13cap/size_s1.json]

Source of the thicknesses: Wood (2012), "Stratocumulus Clouds", Mon. Wea. Rev. 140,
2373–2423, p. 2378 (author's copy of the published PDF, atmos.washington.edu/~robwood/papers/
reviews/MWR-D-11-00121.1.pdf, fetched 2026-12-01): field-study compilation (his Fig. 5b),
"the majority of cases showing thicknesses from 200–500 m, a median value of 320 m, and a
tendency for thicker clouds (median 420 m) in mid- and high latitudes"; satellite adiabatic
estimates "200–300 m over most of the cold subtropical eastern oceans to 400 m or more over the
midlatitude oceans and continents"; "200 < h < 400 m almost everywhere". Caps tested: 200
(low), 320 (central, the median) and 500 m (high).

Model state: the run's year-2 snapshots (`cl`, `cl_split`, `t`, `q`, `rh`, `omega`, `ps`, `ts`,
`land`, `sic`), every `lon_stride`-th longitude, all latitudes. The cloud memory is rebuilt as
the scheme builds it (in-cloud water r = min(β q_s, r_max), β 0.03, r_max 1.5e-4 kg/kg (r3),
path w = r Δp / g, ice share clamp((273.15 − T)/20, 0, 1)), and the model's own radiation is run
offline on it (`toyclim radiation`, as `tools/q13_v4.py cre`), with daily-mean insolation.
Surface albedo (vis / near-IR): ocean 0.06; sea ice 0.73 / 0.33 by `sic` over the ocean part;
land 0.15 / 0.30, blended to snow 0.96 / 0.68 linearly from T_s 273 K to 263 K (snow is not
saved). The offline numbers are used as differences from the offline uncapped case; the tables
add those differences to the run's online climatology.

Cap: geometric layer thickness Δz_k = (R_d T_k / g) ln(p_{k+1/2} / p_{k−1/2}). A cloud of
thickness H in that layer keeps the factor f = min(1, H / D) of its water, D the depth of the
cloud: (i) the LTS stratus only: D = Δz of the stratus layer, applied where the stratus sets
the layer's stratiform fraction (stratus > the gated RH cloud, recomputed as the scheme does);
(ii) all low stratiform cloud: every run of adjacent layers with p > 680 hPa and stratiform
fraction > 0 is one deck, D = the sum of its Δz. The factor scales the stratiform share of the
layer's cover only: w ← w (1 − (1 − f) c_s (1 − c_v) / c), c_v the convective fraction.

Water paths against ESA Cloud_cci AVHRR-PM v3 (as `tools/water_path.py`; liquid bias −3.2 g m⁻²
against A-Train; ice weak). MAC-LWP (Elsaesser et al. 2017) needs an Earthdata login (HTTP 401
on 2026-12-01) and was not fetched.
"""

import argparse
import json
import math
import os
import pathlib
import subprocess
import sys
import tempfile
from multiprocessing import Pool

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from q13_step1 import Run, wmean  # noqa: E402
from q13_v4 import insolation, rh_cloud, sigma_half  # noqa: E402
import water_path as wp  # noqa: E402

G, RD, CP = 9.80616, 287.04, 1004.64
KAPPA = RD / CP
BETA, RMAX = 0.03, 1.5e-4
P_LOW = 68000.0
EXE = ROOT / "target/release/toyclim"
KNOBS = "ozone_tau = 0.02425\nozone_p = 6429.6\n"
THICK = (200.0, 320.0, 500.0)
VARIANTS = ["clear", "all"] + [f"i{int(h)}" for h in THICK] + [f"ii{int(h)}" for h in THICK]
LWP_BANDS = wp.BANDS


def radiate(cols):
    with tempfile.TemporaryDirectory() as d:
        kf, cf = pathlib.Path(d) / "k.toml", pathlib.Path(d) / "c.json"
        kf.write_text(KNOBS)
        cf.write_text(json.dumps(cols))
        env = dict(os.environ, RAYON_NUM_THREADS="1")
        r = subprocess.run([str(EXE), "radiation", "--knobs", str(kf), "--columns", str(cf)],
                           capture_output=True, text=True, check=True, env=env)
    return [(x["olr"], x["sw_up_top"]) for x in json.loads(r.stdout)]


def stratus(T, q, rh, p, sigma, ps, ts, f_ocn):
    """The "slingo_lts" stratus of one column: (level, fraction after the RH cap) or None
    (`physics/clouds/low.rs`, `lts_stratus`; φ_s taken as 0 over the ocean)."""
    if f_ocn <= 0.01:
        return None
    L = len(T)
    th = T * (1e5 / p) ** KAPPA
    k700 = int(np.argmin(np.abs(sigma - 0.7)))
    th_s = ts * (1e5 / ps) ** KAPPA
    strat = min(1.0, max(0.0, f_ocn * (0.057 * (th[k700] - th_s) - 0.5573)))
    best, kb = None, None
    for k in range(1, L):
        if p[k] < 75000.0:
            continue
        s = (th[k] - th[k - 1]) / (p[k] - p[k - 1])
        if best is None or s < best:
            best, kb = s, k
    if kb is None:
        return None
    cap = max(rh[kb], rh[min(kb + 1, L - 1)])
    return kb, max(0.0, min(strat, cap))


def factors(c, cs, cv, dz, p, k_strat, strat_wins, h, form):
    """Per-layer water factor for cap thickness h [m]."""
    L = len(c)
    f = np.ones(L)
    share = np.where(c > 0, cs * (1 - cv) / np.maximum(c, 1e-12), 0.0)
    if form == "i":
        if k_strat is not None and strat_wins:
            fk = min(1.0, h / dz[k_strat])
            f[k_strat] = 1 - (1 - fk) * share[k_strat]
        return f
    k = 0
    while k < L:
        if p[k] > P_LOW and cs[k] > 0:
            k1 = k
            while k1 + 1 < L and p[k1 + 1] > P_LOW and cs[k1 + 1] > 0:
                k1 += 1
            fk = min(1.0, h / float(np.sum(dz[k:k1 + 1])))
            f[k:k1 + 1] = 1 - (1 - fk) * share[k:k1 + 1]
            k = k1 + 1
        else:
            k += 1
    return f


def do_snapshot(args):
    path, step, lon_stride = args
    run = Run(path)
    sh = sigma_half(run)
    L = len(run.sigma)

    def ld(n):
        return np.load(run.path / "fields" / f"{n}_{step:06d}.npy").astype(float).reshape(
            -1, run.nlat, run.nlon)

    cl, cls, T, q, rh, om = (ld(n) for n in ("cl", "cl_split", "t", "q", "rh", "omega"))
    ps, ts, land, sic = (ld(n)[0] for n in ("ps", "ts", "land", "sic"))
    s0, mu = insolation(step * run.dt, run.lat)
    lons = np.arange(0, run.nlon, lon_stride)
    nv = len(VARIANTS)
    # per latitude row: [variant][olr, swup] sums, lwp/iwp sums per variant, weight count
    rad = np.zeros((run.nlat, nv, 2))
    lwp = np.zeros((run.nlat, nv))
    iwp = np.zeros((run.nlat, nv))
    cnt = np.zeros(run.nlat)
    wins = np.zeros(run.nlat)
    cols, idx = [], []
    for i in range(run.nlat):
        for j in lons:
            p_half = sh * ps[i, j]
            dp = np.diff(p_half)
            p = run.sigma * ps[i, j]
            col_rh = rh[:, i, j]
            qs = q[:, i, j] / np.maximum(col_rh, 1e-9)
            c = cl[:, i, j]
            w = np.where(c > 0, np.minimum(BETA * qs, RMAX) * dp / G, 0.0)
            fi = np.clip((273.15 - T[:, i, j]) / 20.0, 0, 1)
            cs = np.minimum(cls[:, i, j], c)
            cv = np.clip(np.where(cs < 1, 1 - (1 - c) / np.maximum(1 - cs, 1e-12), 0.0), 0, 1)
            dz = RD * T[:, i, j] / G * np.log(p_half[1:] / np.maximum(p_half[:-1], 1e-6))
            fl = land[i, j]
            f_ocn = (1 - fl) * (1 - sic[i, j])
            st = stratus(T[:, i, j], q[:, i, j], col_rh, p, run.sigma, ps[i, j], ts[i, j], f_ocn)
            k_s, wins_s = None, False
            if st is not None and st[1] > 0:
                k_s = st[0]
                c_rh = rh_cloud(col_rh[:, None], q[:, i, j][:, None], om[:, i, j][:, None],
                                p[:, None], run.sigma[:, None], 0.95, 0.80, 4.0, 0.8)[:, 0]
                wins_s = st[1] > c_rh[k_s]
            wins[i] += float(wins_s)
            snow = np.clip((273.0 - ts[i, j]) / 10.0, 0, 1)
            a_land = [0.15 * (1 - snow) + 0.96 * snow, 0.30 * (1 - snow) + 0.68 * snow]
            a_ocn = [0.06 * (1 - sic[i, j]) + 0.73 * sic[i, j], 0.06 * (1 - sic[i, j]) + 0.33 * sic[i, j]]
            alb = [a_ocn[b] * (1 - fl) + a_land[b] * fl for b in range(2)]
            base = {"p_half": list(p_half), "t": list(T[:, i, j]), "q": list(q[:, i, j]),
                    "ts": float(ts[i, j]), "albedo": alb, "s0": float(s0[i]),
                    "mu0": float(mu[i]), "t_eff": 5772.0, "co2_ppm": 400.0, "mu_min": 0.05}
            for iv, v in enumerate(VARIANTS):
                col = dict(base)
                if v != "clear":
                    if v == "all":
                        fw = np.ones(L)
                    else:
                        form, h = ("i", float(v[1:])) if v[1] != "i" else ("ii", float(v[2:]))
                        fw = factors(c, cs, cv, dz, p, k_s, wins_s, h, form)
                    ww = w * fw
                    col["cloud"] = list(c) + list((1 - fi) * ww) + list(fi * ww)
                    lwp[i, iv] += float(np.sum(c * (1 - fi) * ww))
                    iwp[i, iv] += float(np.sum(c * fi * ww))
                cols.append(col)
                idx.append((i, iv))
            cnt[i] += 1
    res = radiate(cols)
    for (i, iv), (o, s) in zip(idx, res):
        rad[i, iv, 0] += o
        rad[i, iv, 1] += s
    return rad, lwp, iwp, cnt, wins


def band(lat, w, z, lo, hi):
    s = (lat >= lo) & (lat <= hi)
    return float(np.sum(z[s] * w[s]) / np.sum(w[s]))


def cmd_size(a):
    run = Run(ROOT / a.run)
    steps = [int(f.stem.split("_")[-1]) for t, f in run.snaps("cl") if t >= run.year]
    jobs = [(str(run.path), s, a.lon_stride) for s in steps]
    tot = None
    with Pool(a.workers) as pool:
        for n, r in enumerate(pool.imap(do_snapshot, jobs)):
            tot = list(r) if tot is None else [x + y for x, y in zip(tot, r)]
            print(f"  snapshot {n + 1}/{len(jobs)}", file=sys.stderr)
    rad, lwp, iwp, cnt, wins = tot
    rad /= cnt[:, None, None]
    lwp /= cnt[:, None]
    iwp /= cnt[:, None]
    wins /= cnt
    lat, w = run.lat, run.w
    iv = {v: k for k, v in enumerate(VARIANTS)}

    def cre(v, lo, hi):
        sw = band(lat, w, rad[:, iv["clear"], 1] - rad[:, iv[v], 1], lo, hi)
        lw = band(lat, w, rad[:, iv["clear"], 0] - rad[:, iv[v], 0], lo, hi)
        return sw, lw

    def clim(n):
        return np.load(run.path / "climatology" / f"mean_{n}.npy").astype(float).reshape(
            run.nlat, run.nlon)

    def online(lo, hi):
        sel = ((lat >= lo) & (lat <= hi))[:, None] & np.ones((1, run.nlon), bool)
        return (wmean(clim("asr") - clim("asr_cs"), w, sel),
                wmean(clim("olr_cs") - clim("olr"), w, sel))

    obs = wp.obs(ROOT / "reference/raw/cloud_cci")
    ok = np.isfinite(obs["lwp"])
    out = {"run": a.run, "n_snap": len(steps), "variants": {}}
    on_t, on_g = online(-20, 20), online(-90, 90)
    off_all_t, off_all_g = cre("all", -20, 20), cre("all", -90, 90)
    out["online"] = {"trop": on_t, "glob": on_g, "clwvi_glob_gm2":
                     wmean(clim("clwvi"), w, np.ones((run.nlat, run.nlon), bool)) * 1e3}
    out["obs_lwp"] = {b: wp.band_mean(obs["lat"][ok], obs["lwp"][ok], lo, hi) * 1e3
                      for b, lo, hi in LWP_BANDS}
    out["obs_iwp"] = {b: wp.band_mean(obs["lat"][ok], obs["iwp"][ok], lo, hi) * 1e3
                      for b, lo, hi in LWP_BANDS}
    out["stratus_sets_layer_share"] = {"20S-20N": band(lat, w, wins, -20, 20),
                                       "global": band(lat, w, wins, -90, 90)}
    for v in VARIANTS[1:]:
        t, g = cre(v, -20, 20), cre(v, -90, 90)
        dt = [t[0] - off_all_t[0], t[1] - off_all_t[1]]
        dg = [g[0] - off_all_g[0], g[1] - off_all_g[1]]
        out["variants"][v] = {
            "offline_trop": t, "offline_glob": g,
            "d_trop": dt, "d_glob": dg,
            "trop_net_est": on_t[0] + on_t[1] + dt[0] + dt[1],
            "glob_sw_est": on_g[0] + dg[0], "glob_lw_est": on_g[1] + dg[1],
            "lwp": {b: band(lat, w, lwp[:, iv[v]], lo, hi) * 1e3 for b, lo, hi in LWP_BANDS},
            "iwp": {b: band(lat, w, iwp[:, iv[v]], lo, hi) * 1e3 for b, lo, hi in LWP_BANDS},
            "zonal_lwp": list(lwp[:, iv[v]] * 1e3),
            "zonal_net_cre": list((rad[:, iv["clear"], 1] - rad[:, iv[v], 1])
                                  + (rad[:, iv["clear"], 0] - rad[:, iv[v], 0])),
        }
    out["lat"] = list(lat)
    out["obs_zonal"] = {"lat": list(obs["lat"]), "lwp": list(np.where(ok, obs["lwp"] * 1e3, np.nan))}
    # print
    print(f"\n### offline sizing on {a.run}, year 2 ({len(steps)} snapshots, lon stride "
          f"{a.lon_stride}); online all-sky 20°S–20°N SW / LW / net {on_t[0]:.1f} / {on_t[1]:.1f} / "
          f"{on_t[0] + on_t[1]:.1f}, global SW / LW {on_g[0]:.1f} / {on_g[1]:.1f}\n")
    print("| variant | Δ 20°S–20°N SW / LW / net (offline) | est. 20°S–20°N net (CERES −14.6) | "
          "Δ global SW / LW | est. global SW / LW (CERES −45.2 / +25.8) |")
    print("|---|---|---|---|---|")
    for v in VARIANTS[1:]:
        e = out["variants"][v]
        print(f"| {v} | {e['d_trop'][0]:+.1f} / {e['d_trop'][1]:+.1f} / "
              f"**{e['d_trop'][0] + e['d_trop'][1]:+.1f}** | {e['trop_net_est']:.1f} | "
              f"{e['d_glob'][0]:+.1f} / {e['d_glob'][1]:+.1f} | {e['glob_sw_est']:.1f} / "
              f"{e['glob_lw_est']:.1f} |")
    print("\n### grid-mean liquid (ice) water path [g m⁻²]\n")
    print("| | " + " | ".join(b[0] for b in LWP_BANDS) + " |")
    print("|---" * (len(LWP_BANDS) + 1) + "|")
    print("| Cloud_cci | " + " | ".join(f"{out['obs_lwp'][b[0]]:.1f} ({out['obs_iwp'][b[0]]:.1f})"
                                       for b in LWP_BANDS) + " |")
    for v in VARIANTS[1:]:
        e = out["variants"][v]
        print(f"| {v} | " + " | ".join(
            f"{e['lwp'][b[0]]:.1f} ({e['iwp'][b[0]]:.1f}); ×{e['lwp'][b[0]] / out['obs_lwp'][b[0]]:.1f}"
            for b in LWP_BANDS) + " |")
    print(f"\nstratus sets the layer (share of columns): {out['stratus_sets_layer_share']}")
    print(f"online global clwvi {out['online']['clwvi_glob_gm2']:.1f} g m⁻²; offline 'all' "
          f"global liquid + ice {out['variants']['all']['lwp']['global'] + out['variants']['all']['iwp']['global']:.1f}")
    return out


# ---------------------------------------------------------------- offline knob screen (step 3)
# (label, rh_crit_surface, rh_crit_upper, rh_crit_exponent, water_ratio, water_max); the run's
# own knobs (r3) first. Logged ranges (docs/tuning.md): RH_c 0.75–0.95, exponent 1–8,
# water_ratio 0.005–0.05, water_max 1e-4–1e-3.
KNOBSETS = [
    ("r3", 0.95, 0.80, 4.0, 0.03, 1.5e-4),
    ("beta.04", 0.95, 0.80, 4.0, 0.04, 1.5e-4),
    ("beta.05", 0.95, 0.80, 4.0, 0.05, 1.5e-4),
    ("rmax2e-4", 0.95, 0.80, 4.0, 0.03, 2.0e-4),
    ("rmax3e-4", 0.95, 0.80, 4.0, 0.03, 3.0e-4),
    ("u.75", 0.95, 0.75, 4.0, 0.03, 1.5e-4),
    ("s.85", 0.85, 0.80, 4.0, 0.03, 1.5e-4),
    ("s.75", 0.75, 0.80, 4.0, 0.03, 1.5e-4),
    ("n8", 0.95, 0.80, 8.0, 0.03, 1.5e-4),
    ("s.85+beta.05", 0.85, 0.80, 4.0, 0.05, 1.5e-4),
    ("u.75+beta.05", 0.95, 0.75, 4.0, 0.05, 1.5e-4),
    ("rmax2e-4+beta.05", 0.95, 0.80, 4.0, 0.05, 2.0e-4),
]
COVER_BANDS = [("20°S–20°N", -20, 20), ("32–57°N", 32, 57), ("45–60°S", -60, -45),
               ("60–77°N", 60, 77), ("global", -90, 90)]


def mr_total(c):
    """Maximum-random total cover of one column (top first)."""
    clear, prev = 1.0, 0.0
    for x in c:
        clear = clear * (1 - max(x, prev)) / (1 - prev) if prev < 1 else 0.0
        prev = x
    return 1 - clear


def do_screen(args):
    path, step, lon_stride, h = args
    run = Run(path)
    sh = sigma_half(run)

    def ld(n):
        return np.load(run.path / "fields" / f"{n}_{step:06d}.npy").astype(float).reshape(
            -1, run.nlat, run.nlon)

    cl, cls, T, q, rh, om = (ld(n) for n in ("cl", "cl_split", "t", "q", "rh", "omega"))
    ps, ts, land, sic = (ld(n)[0] for n in ("ps", "ts", "land", "sic"))
    s0, mu = insolation(step * run.dt, run.lat)
    lons = np.arange(0, run.nlon, lon_stride)
    nk = len(KNOBSETS)
    nv = nk + 1  # + clear
    rad = np.zeros((run.nlat, nv, 2))
    cov = np.zeros((run.nlat, nk))
    lwp = np.zeros((run.nlat, nk))
    cnt = np.zeros(run.nlat)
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
            cv = np.clip(np.where(cs_run < 1, 1 - (1 - c_run) / np.maximum(1 - cs_run, 1e-12), 0.0),
                         0, 1)
            col1 = lambda x: x[:, None]  # noqa: E731
            rh_run = rh_cloud(col1(r_), col1(q[:, i, j]), col1(om[:, i, j]), col1(p),
                              col1(run.sigma), 0.95, 0.80, 4.0, 0.8)[:, 0]
            extra = np.clip(cs_run - rh_run, 0, 1)  # the run's stratus where it beat the RH cloud
            fi = np.clip((273.15 - T[:, i, j]) / 20.0, 0, 1)
            dz = RD * T[:, i, j] / G * np.log(p_half[1:] / np.maximum(p_half[:-1], 1e-6))
            fl = land[i, j]
            snow = np.clip((273.0 - ts[i, j]) / 10.0, 0, 1)
            a_land = [0.15 * (1 - snow) + 0.96 * snow, 0.30 * (1 - snow) + 0.68 * snow]
            a_ocn = [0.06 * (1 - sic[i, j]) + 0.73 * sic[i, j], 0.06 * (1 - sic[i, j]) + 0.33 * sic[i, j]]
            alb = [a_ocn[b] * (1 - fl) + a_land[b] * fl for b in range(2)]
            base = {"p_half": list(p_half), "t": list(T[:, i, j]), "q": list(q[:, i, j]),
                    "ts": float(ts[i, j]), "albedo": alb, "s0": float(s0[i]),
                    "mu0": float(mu[i]), "t_eff": 5772.0, "co2_ppm": 400.0, "mu_min": 0.05}
            cols.append(dict(base))
            idx.append((i, nk))
            for ik, (_, s, u, n, beta, rmax) in enumerate(KNOBSETS):
                c_rh = rh_cloud(col1(r_), col1(q[:, i, j]), col1(om[:, i, j]), col1(p),
                                col1(run.sigma), s, u, n, 0.8)[:, 0]
                cs = np.maximum(c_rh, extra)
                c = 1 - (1 - cs) * (1 - cv)
                w = np.where(c > 0, np.minimum(beta * qs, rmax) * dp / G, 0.0)
                if h > 0:
                    w = w * factors(c, cs, cv, dz, p, None, False, h, "ii")
                col = dict(base)
                col["cloud"] = list(c) + list((1 - fi) * w) + list(fi * w)
                cols.append(col)
                idx.append((i, ik))
                cov[i, ik] += mr_total(c)
                lwp[i, ik] += float(np.sum(c * (1 - fi) * w))
            cnt[i] += 1
    res = radiate(cols)
    for (i, iv), (o, s) in zip(idx, res):
        rad[i, iv, 0] += o
        rad[i, iv, 1] += s
    return rad, cov, lwp, cnt


def cmd_screen(a):
    """Offline screen of in-range knob sets on a run's own state (variants c–f of step 3):
    the RH cloud recomputed with each set (the run's stratus and convective cloud kept, as in
    `q13_v4.py screen`), water with its β and r_max, the thickness cap `--cap` m (form ii),
    then the model's radiation offline. Changes are against the run's own knobs (first set)
    evaluated the same way, and are added to the run's online climatology."""
    run = Run(ROOT / a.run)
    steps = [int(f.stem.split("_")[-1]) for t, f in run.snaps("cl") if t >= run.year]
    jobs = [(str(run.path), s, a.lon_stride, a.cap) for s in steps]
    tot = None
    with Pool(a.workers) as pool:
        for n, r in enumerate(pool.imap(do_screen, jobs)):
            tot = list(r) if tot is None else [x + y for x, y in zip(tot, r)]
            print(f"  snapshot {n + 1}/{len(jobs)}", file=sys.stderr)
    rad, cov, lwp, cnt = tot
    rad /= cnt[:, None, None]
    cov /= cnt[:, None]
    lwp /= cnt[:, None]
    lat, w = run.lat, run.w
    nk = len(KNOBSETS)

    def clim(n):
        return np.load(run.path / "climatology" / f"mean_{n}.npy").astype(float).reshape(
            run.nlat, run.nlon)

    def zon(x):
        return x.mean(axis=1)

    on = {"sw": zon(clim("asr") - clim("asr_cs")), "lw": zon(clim("olr_cs") - clim("olr")),
          "clt": zon(clim("clt")), "asr": zon(clim("asr")), "olr": zon(clim("olr")),
          "rsdt": zon(clim("rsdt"))}
    sw = rad[:, nk, 1][:, None] - rad[:, :nk, 1]   # SW CRE per set (clear − cloudy SW up)
    lw = rad[:, nk, 0][:, None] - rad[:, :nk, 0]
    obs = wp.obs(ROOT / "reference/raw/cloud_cci")
    ok = np.isfinite(obs["lwp"])
    ceres = np.load(ROOT / "reference/derived" / f"t{run.meta['truncation']}" / "clt_ceres.npy"
                    ).astype(float).mean(axis=0).mean(axis=-1)
    out = {"run": a.run, "cap": a.cap, "sets": {}, "lat": list(lat), "ceres_clt": list(ceres)}
    g = lambda z, lo, hi: band(lat, w, z, lo, hi)  # noqa: E731
    print(f"\n### offline knob screen on {a.run} (cap {a.cap} m), year 2, {len(steps)} snapshots; "
          "estimates = online + offline change from the r3 set\n")
    print("| set | Δ global SW / LW / net | est. albedo | est. net TOA | est. SW / LW CRE | "
          "est. 20°S–20°N net CRE | est. cover | " + " | ".join(
              f"cover {b[0]} (CERES)" for b in COVER_BANDS[:-1]) + " | LWP 20°S–20°N / 15–35°N / "
          "45–65°S / global |")
    print("|---" * (8 + len(COVER_BANDS) - 1) + "|")
    alb0 = 1 - g(on["asr"], -90, 90) / g(on["rsdt"], -90, 90)
    ntoa0 = g(on["asr"], -90, 90) - g(on["olr"], -90, 90)
    for ik, ks in enumerate(KNOBSETS):
        dsw = sw[:, ik] - sw[:, 0]
        dlw = lw[:, ik] - lw[:, 0]
        dcov = cov[:, ik] - cov[:, 0]
        e = {"knobs": ks[1:], "d_glob_sw": g(dsw, -90, 90), "d_glob_lw": g(dlw, -90, 90)}
        e["albedo"] = alb0 - e["d_glob_sw"] / g(on["rsdt"], -90, 90)
        e["net_toa"] = ntoa0 + e["d_glob_sw"] + e["d_glob_lw"]
        e["sw_cre"] = g(on["sw"], -90, 90) + e["d_glob_sw"]
        e["lw_cre"] = g(on["lw"], -90, 90) + e["d_glob_lw"]
        e["trop_net"] = g(on["sw"] + on["lw"] + dsw + dlw, -20, 20)
        e["zonal_cover"] = list(on["clt"] + dcov)
        e["cover"] = {b: g(on["clt"] + dcov, lo, hi) for b, lo, hi in COVER_BANDS}
        e["ceres"] = {b: g(ceres, lo, hi) for b, lo, hi in COVER_BANDS}
        e["lwp"] = {b: g(lwp[:, ik], lo, hi) * 1e3 for b, lo, hi in LWP_BANDS}
        out["sets"][ks[0]] = e
        print(f"| {ks[0]} | {e['d_glob_sw']:+.1f} / {e['d_glob_lw']:+.1f} / "
              f"{e['d_glob_sw'] + e['d_glob_lw']:+.1f} | {e['albedo']:.3f} | {e['net_toa']:+.1f} | "
              f"{e['sw_cre']:.1f} / {e['lw_cre']:.1f} | {e['trop_net']:.1f} | "
              f"{e['cover']['global']:.3f} | " + " | ".join(
                  f"{e['cover'][b[0]]:.3f} ({e['ceres'][b[0]]:.3f})" for b in COVER_BANDS[:-1])
              + " | " + " / ".join(f"{e['lwp'][b]:.1f}" for b in ("20S-20N", "15-35N", "45-65S",
                                                                  "global")) + " |")
    print("\nCloud_cci liquid: " + ", ".join(
        f"{b} {wp.band_mean(obs['lat'][ok], obs['lwp'][ok], lo, hi) * 1e3:.1f}"
        for b, lo, hi in LWP_BANDS))
    return out


def cmd_fig(a):
    """Zonal liquid water path and offline net CRE change of the sizing (`size --json`)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    d = json.loads(pathlib.Path(a.run).read_text())
    lat = np.asarray(d["lat"])
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    ol = np.asarray(d["obs_zonal"]["lat"])
    ax[0].plot(ol, d["obs_zonal"]["lwp"], "k", lw=2, label="Cloud_cci liquid")
    sty = {"all": ("C0", "-"), "i200": ("C1", ":"), "i320": ("C1", "-"), "i500": ("C1", "--"),
           "ii200": ("C3", ":"), "ii320": ("C3", "-"), "ii500": ("C3", "--")}
    base = np.asarray(d["variants"]["all"]["zonal_net_cre"])
    for v, (c, ls) in sty.items():
        e = d["variants"][v]
        ax[0].plot(lat, e["zonal_lwp"], color=c, ls=ls, label=v)
        if v != "all":
            ax[1].plot(lat, np.asarray(e["zonal_net_cre"]) - base, color=c, ls=ls, label=v)
    ax[0].set(xlabel="latitude", ylabel="grid-mean liquid water path [g m⁻²]",
              title="s1 year 2: liquid water path, uncapped (all), (i) stratus, (ii) all low")
    ax[1].set(xlabel="latitude", ylabel="Δ net CRE [W m⁻²]",
              title="offline net CRE change from the uncapped clouds")
    for x in ax:
        x.legend(fontsize=8)
        x.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(a.json, dpi=110)
    print(a.json)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["size", "fig", "screen"])
    ap.add_argument("run")
    ap.add_argument("--lon-stride", type=int, default=2)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--cap", type=float, default=320.0)
    ap.add_argument("--json")
    a = ap.parse_args()
    if a.cmd == "fig":
        cmd_fig(a)
        return
    out = cmd_screen(a) if a.cmd == "screen" else cmd_size(a)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
