"""Offline size of two cloud-water changes: CAM 3.0 phase partition, `water_ratio` (question 38, step 3). Nothing in the model changes.

    .venv/bin/python -I tools/cloud_sizing.py RUN --exe TOYCLIM [--snapshots 48] [--lon-stride 8] [--from-day 365]

The model splits the cloud water path of a layer into liquid and ice linearly between 0 and -20 C. CAM 3.0 (Collins et al.
2004, NCAR/TN-464+STR, section 4.5.3, eq. 4.132, read on 2026-11-25, docs/progress/P4.md) does it between -10 and -40 C.
The same stored columns (t, q, cloud fraction, cloud water path after the thickness cap) go through the model's own radiation
(`toyclim radiation`) with both splits, and with the water of min(beta q_sat, water_max) for a larger beta (q_sat = q / rh). Held fixed: temperature, humidity, cover, total water, surface. Surface albedo is
rebuilt roughly (bare ice 0.73/0.33 plus snow rule of q13_cap.py), the same for both, so the difference is what counts.
Cover variants (`--cover`): the low RH cloud (sigma >= 0.8) recomputed without the omega gate (Slingo 1987 eq. 7), without the
freeze-dry factor, both, or with rh_crit_surface 0.75, joined with the stored stratiform cloud (maximum) and the stored
convective cloud (random); water of min(beta q_sat, water_max), low decks capped at 320 m as `cap_low_water`. Their baseline
("rebuilt") goes through the same steps with the model's own rules. Printed: change of absorbed solar and OLR by band, whole rows and sea-only, and offline against stored fluxes as a check.
"""
import argparse
import json
import os
import pathlib
import subprocess
import tempfile

import numpy as np

# name: (T below which ice starts, width [K], factor on water_ratio)
RAMPS = {"model": (273.15, 20.0, 1.0), "CAM3 phase": (263.15, 30.0, 1.0), "water_ratio x1.5": (273.15, 20.0, 1.5),
         "water_ratio x2": (273.15, 20.0, 2.0), "CAM3 phase + x1.5": (263.15, 30.0, 1.5)}
COVER = {"rebuilt": (1, 1, 0.8236), "no omega gate": (0, 1, 0.8236), "no freeze-dry": (1, 0, 0.8236),
         "neither": (0, 0, 0.8236), "rh_crit_surface 0.75": (1, 1, 0.75)}
BETA, WMAX = 0.0233, 1.1655e-4  # the frozen knobs; the stored water is min(BETA qs, WMAX) dp/g times the thickness cap
BANDS = [(-90, -55), (-70, -55), (-55, -40), (-40, -20), (-20, 20), (20, 40), (40, 65), (65, 90), (-90, 90)]


def rebuild(sig, p, dp, T, q, rh, om, cl, cs, gate, fd, rcs, rd, grav):
    """Cover and in-cloud water of a column with the low RH cloud by the given rules."""
    rc = 0.7941 + (rcs - 0.7941) * np.exp(1 - np.maximum(sig, 1e-6) ** -4.0)
    c = np.where(rh > rc, 1 - np.sqrt(np.clip(1 - rh, 0, None) / (1 - rc)), 0.0)
    c = c * np.where((sig >= 0.8) & (gate == 1), np.clip(-om / 0.1, 0, 1), 1.0)
    c = c * np.where((p >= 75000) & (fd == 1), np.clip(q / 3e-3, 0.15, 1), 1.0)
    c[-1] = 0.0
    c[sig < 0.1] = 0.0
    cv = np.where(cs < 1, 1 - (1 - cl) / np.maximum(1 - cs, 1e-9), 0.0).clip(0, 1)
    s = np.maximum(cs, np.where(sig >= 0.75, c, 0.0))
    tot = 1 - (1 - s) * (1 - cv)
    w = np.minimum(BETA * q / np.maximum(rh, 1e-6), WMAX) * dp / grav
    dz = rd * T / grav * np.log((p + dp / 2) / np.maximum(p - dp / 2, 1.0))
    k, L = 0, len(p)
    while k < L:
        if p[k] > 68000 and s[k] > 0:
            e = k
            while e + 1 < L and s[e + 1] > 0:
                e += 1
            f = 1.0 if k > 0 and p[k - 1] <= 68000 and s[k - 1] > 0 else min(1.0, 320.0 / dz[k:e + 1].sum())
            share = s[k:e + 1] * (1 - cv[k:e + 1]) / np.maximum(tot[k:e + 1], 1e-9)
            w[k:e + 1] *= 1 - (1 - f) * share
            k = e + 1
        else:
            k += 1
    return tot, w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--exe", required=True)
    ap.add_argument("--snapshots", type=int, default=48)
    ap.add_argument("--lon-stride", type=int, default=8)
    ap.add_argument("--from-day", type=float, default=365.0)
    ap.add_argument("--cover", action="store_true")
    a = ap.parse_args()
    ramps = {k: (273.15, 20.0, 1.0) for k in COVER} if a.cover else RAMPS
    run = pathlib.Path(a.run)
    m = json.loads((run / "meta.json").read_text())
    c = m["config"]
    lat = np.asarray(m["grid"]["lat"])
    w = np.asarray(m["grid"]["weights"])
    n, nl = len(lat), len(m["grid"]["lon"])
    lon = np.asarray(m["grid"]["lon"])
    sh = np.asarray(c["sigma_half"])
    dt = c["dt"]
    o = c["orbit"]
    steps = sorted(int(p.stem.split("_")[-1]) for p in (run / "fields").glob("cldwp_*.npy"))
    steps = [s for s in steps if s * dt / 86400 >= a.from_day]
    if not steps:
        raise SystemExit(f"{run}: no stored cldwp snapshot at or after day {a.from_day}")
    steps = [steps[i] for i in np.unique(np.linspace(0, len(steps) - 1, a.snapshots).round().astype(int))]
    js = np.arange(0, nl, a.lon_stride)
    res = np.zeros((len(ramps), n, 2, 2))  # ramp, row, (all, sea weight), (asr, olr)
    chk = np.zeros((n, 2))
    cnt = np.zeros((n, 2))
    sig = np.asarray(m["sigma"])
    cov = np.zeros((len(ramps), n))
    liq = np.zeros((len(ramps), n))
    for s in steps:
        f = lambda k: np.load(run / "fields" / f"{k}_{s:06d}.npy").astype(float).reshape(-1, n, nl)
        T, q, cl, cwp = f("t"), f("q"), f("cl"), f("cldwp")
        rh = f("rh")
        om, cst = (f("omega"), f("cl_split")) if a.cover else (None, None)
        qs = q / np.maximum(f("rh"), 1e-6)
        ps, ts, land, sic, snw, asr, olr, rs = (f(k)[0] if (run / "fields" / f"{k}_{s:06d}.npy").exists() else None
                                                for k in "ps ts land sic snw asr olr rsdt".split())
        # sun: circular-orbit declination with the eccentric distance, as system/orbit.rs (mean longitude first order in e)
        e, per = o["eccentricity"], np.radians(o["perihelion_longitude"])
        l0 = np.radians(o["start_solar_longitude"])
        nu0 = l0 - per
        E0 = 2 * np.arctan(np.sqrt((1 - e) / (1 + e)) * np.tan(nu0 / 2))
        M = E0 - e * np.sin(E0) + 2 * np.pi * s * dt / o["year"]
        nu = M + 2 * e * np.sin(M) + 1.25 * e * e * np.sin(2 * M)
        L = nu + per
        dec = np.arcsin(np.sin(np.radians(o["obliquity"])) * np.sin(L))
        s0 = o["instellation"] * ((1 + e * np.cos(nu)) / (1 - e * e)) ** 2
        # substellar point: the planet turns east, the sun advances along the orbit
        sub = np.radians(o["substellar_lon"]) - c["system"]["rotation_rate"] * s * dt + (L - l0)
        cols, idx = [], []
        for i in range(n):
            for j in js:
                mu = max(0.0, np.sin(lat[i]) * np.sin(dec) + np.cos(lat[i]) * np.cos(dec) * np.cos(lon[j] - sub))
                snow = np.clip(snw[i, j] / (snw[i, j] + 8.8), 0, 1)
                al = [0.15 * (1 - snow) + 0.96 * snow, 0.30 * (1 - snow) + 0.68 * snow]
                ao = [0.06 * (1 - sic[i, j]) + x * sic[i, j] for x in (0.90, 0.55)]
                alb = [ao[b] * (1 - land[i, j]) + al[b] * land[i, j] for b in (0, 1)]
                base = dict(p_half=list(sh * ps[i, j]), t=list(T[:, i, j]), q=list(q[:, i, j]), ts=float(ts[i, j]),
                            albedo=alb, s0=float(s0 * mu), mu0=float(mu), t_eff=5772.0, co2_ppm=400.0, mu_min=0.05)
                for r, (name, (t0, wd, fb)) in enumerate(ramps.items()):
                    x = qs[:, i, j]
                    # water scaled by the ratio of min(beta q_sat, water_max); 1 where q_sat = 0 (no water to scale)
                    den = np.minimum(BETA * x, WMAX)
                    wp = cwp[:, i, j] * np.divide(np.minimum(fb * BETA * x, WMAX), den, out=np.ones_like(den), where=den > 0)
                    cc = cl[:, i, j]
                    if a.cover:
                        ph = sh * ps[i, j]
                        cc, wp = rebuild(sig, sig * ps[i, j], np.diff(ph), T[:, i, j], q[:, i, j], rh[:, i, j], om[:, i, j],
                                         cc, cst[:, i, j], *COVER[name], 287.04, 9.80665)
                    cov[r, i] += 1 - np.prod(1 - cc)
                    fi = np.clip((t0 - T[:, i, j]) / wd, 0, 1)
                    cols.append(base | {"cloud": list(cc) + list((1 - fi) * wp) + list(fi * wp)})
                    idx.append((r, i, j, mu))
                    liq[r, i] += np.sum(cc * (1 - fi) * wp)
                cnt[i] += (1.0, 1 - land[i, j])
                chk[i] += (asr[i, j], olr[i, j])
        with tempfile.TemporaryDirectory() as d:
            k, cf = pathlib.Path(d) / "k.toml", pathlib.Path(d) / "c.json"
            k.write_text("ozone_tau = 0.02425\nozone_p = 6429.6\n")
            cf.write_text(json.dumps(cols))
            out = json.loads(subprocess.run([a.exe, "radiation", "--knobs", str(k), "--columns", str(cf)],
                                            capture_output=True, text=True, check=True,
                                            env=dict(os.environ)).stdout)
        for (r, i, j, mu), x in zip(idx, out):
            y = np.array([s0 * mu - x["sw_up_top"], x["olr"]])
            res[r, i, 0] += y
            res[r, i, 1] += y * (1 - land[i, j])
    print(f"{run}: {len(steps)} snapshots, {len(js)} longitudes")
    d = np.degrees(lat)
    for r, name in enumerate(ramps):
        print(f"{name}\nband        dASR   dOLR   dNet | over sea: dASR  dOLR | liquid path g/m2 | cover | offline minus stored ASR, OLR (model)")
        for lo, hi in BANDS:
            z = w * ((d > lo) & (d <= hi))
            g = lambda x, c: float((x * z).sum() / (c * z).sum())
            da, do = (g(res[r, :, 0, k] - res[0, :, 0, k], cnt[:, 0]) for k in (0, 1))
            sa, so = (g(res[r, :, 1, k] - res[0, :, 1, k], cnt[:, 1]) for k in (0, 1))
            print(f"{lo:4d}:{hi:3d} {da:8.2f} {do:6.2f} {da - do:6.2f} | {sa:8.2f} {so:6.2f} | {1e3 * g(liq[r], cnt[:, 0]):7.1f} | {g(cov[r], cnt[:, 0]):.3f} | "
                  f"{g(res[0, :, 0, 0] - chk[:, 0], cnt[:, 0]):7.2f} {g(res[0, :, 0, 1] - chk[:, 1], cnt[:, 0]):7.2f}")


if __name__ == "__main__":
    main()
