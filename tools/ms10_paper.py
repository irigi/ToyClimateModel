#!/usr/bin/env python3
"""Benchmark item 1 (Merlis & Schneider 2010): the numbers of a run beside its criteria, the steadiness check fixed
before the runs of 2026-12-22, and a figure after the paper's Figs. 1 and 2.

Definitions. Night: cos phi cos(lambda - 270 deg) <= 0 at the grid point. Means are area means (Gaussian weights) of the
climatology maps. Night minimum, day maximum and rain maximum are the extreme grid points of the time-mean maps.
Equatorial wind: zonal and time mean on the two rows next to the equator, the largest value for sigma 0.1-0.9 (positive =
superrotation). Free-troposphere contrast: maximum minus minimum and area-weighted standard deviation of the 500 hPa
temperature map; 850 hPa beside it.
Steady (fixed before the runs; case headers): from the daily global means over the averaging window, (a) T_s of the two
halves within 0.3 K, (b) T_s within 0.3 K of the same length of time just before the window, (c) net flux at the top
minus the atmosphere's closure residual within +-0.3 W m^-2. A run that stops before its configured length is not judged.

usage: ms10_paper.py RUN [RUN ...] [--figure OUT.png]   (figure: runs in the order fast, slow, fast, slow, ...)
"""
import argparse
import json
import os

import numpy as np
import planet_gate

LON0 = np.radians(270.0)
DAY = 86400.0


def load(run):
    meta = json.load(open(os.path.join(run, "meta.json")))
    g = meta["grid"]
    lat, lon, w = (np.asarray(g[k]) for k in ("lat", "lon", "weights"))
    f = lambda n: os.path.join(run, "climatology", n + ".npy")
    m = lambda n: np.load(f("mean_" + n)).reshape(lat.size, lon.size) if os.path.exists(f("mean_" + n)) else None
    return meta, lat, lon, w, m, np.load(f("zonal_u")).reshape(len(meta["sigma"]), lat.size)


def amean(x, w, mask=None):
    ww = np.broadcast_to(w[:, None], x.shape) * (1.0 if mask is None else mask)
    return float((x * ww).sum() / ww.sum())


def at(x, lat, lon, i):
    j, k = np.unravel_index(i, x.shape)
    return [float(x[j, k]), float(np.degrees(lat[j])), float(np.degrees(lon[k]))]


def steadiness(run, meta):
    d = np.genfromtxt(os.path.join(run, "diagnostics.csv"), delimiter=",", names=True)
    t = d["time_s"]
    start = json.load(open(os.path.join(run, "climatology", "sums.json")))["start_s"]
    i0, i1 = int(np.searchsorted(t, start)), t.size - 1
    n = i1 - i0
    out = {"window_days": [t[i0] / DAY, t[i1] / DAY], "rows_in_window": n}
    area = 4 * np.pi * meta["planet"]["radius"] ** 2
    T = (t[i1] - t[i0]) * area
    rate = lambda k: (d[k][i1] - d[k][i0]) / T
    toa, sfc = rate("cum_toa_net"), rate("cum_sfc_net")
    residual = (toa - sfc) - (rate("energy") + rate("latent_energy"))
    dw = rate("latent_energy") / 2.5e6
    out.update(net_toa=toa, closure_energy=residual,
               closure_water_mm_day=(dw - (rate("cum_evap") - rate("cum_precip"))) * DAY)
    end = meta["config"]["length"]
    if t[i1] < end - 1.5 * DAY:
        out["steady"] = f"not judged: the run ends at day {t[i1] / DAY:.0f} of {end / DAY:.0f}"
    elif n >= 40 and i0 >= n:
        ts = d["ts"]
        h = n // 2
        a = ts[i0 + 1 + h:i1 + 1].mean() - ts[i0 + 1:i0 + 1 + h].mean()
        b = ts[i0 + 1:i1 + 1].mean() - ts[i0 + 1 - n:i0 + 1].mean()
        c = toa - residual
        out.update(halves_K=a, before_K=b, toa_minus_residual=c,
                   steady=bool(abs(a) <= 0.3 and abs(b) <= 0.3 and abs(c) <= 0.3))
    else:
        out["steady"] = "not judged: too few diagnostics rows"
    return out


def summary(run):
    meta, lat, lon, w, m, u = load(run)
    night = np.cos(lat)[:, None] * np.cos(lon[None, :] - LON0) <= 1e-12
    ts, pr = m("ts"), m("precip") * DAY
    s = {"run": run.rstrip("/"), "truncation": meta["truncation"]}
    s["night_min_ts"] = at(ts, lat, lon, np.where(night, ts, 1e9).argmin())
    s["night_mean_ts"] = amean(ts, w, night)
    s["day_max_ts"] = at(ts, lat, lon, ts.argmax())
    s["day_mean_ts"] = amean(ts, w, ~night)
    s["global_ts"] = amean(ts, w)
    s["asr"], s["olr"] = amean(m("asr"), w), amean(m("olr"), w)
    s["night_olr"], s["day_olr"] = amean(m("olr"), w, night), amean(m("olr"), w, ~night)
    s["global_precip"], s["global_evap"] = amean(pr, w), amean(m("evap"), w) * DAY
    s["pw"] = amean(m("pw"), w)
    s["precip_max"] = at(pr, lat, lon, pr.argmax())
    sub = pr[pr.shape[0] // 2 - 1:pr.shape[0] // 2 + 1, int(np.argmin(abs(lon - LON0)))]
    s["precip_substellar_rows"] = [float(x) for x in sub]
    for k in ("shf", "lhf", "rlus", "rlds", "sfc_net"):
        if m(k) is not None:
            s["night_" + k] = amean(m(k), w, night)
    sig = np.asarray(meta["sigma"])
    ue = u[:, lat.size // 2 - 1:lat.size // 2 + 1].mean(1)
    k = np.where((sig >= 0.1) & (sig <= 0.9), ue, -1e9).argmax()
    s["equatorial_u_max"] = [float(ue[k]), float(sig[k])]
    for n in ("t500", "t850"):
        t = m(n)
        s[n + "_range"] = float(t.max() - t.min())
        s[n + "_std"] = amean((t - amean(t, w)) ** 2, w) ** 0.5
        s[n + "_day_minus_night"] = amean(t, w, ~night) - amean(t, w, night)
    s["ts_range"] = float(ts.max() - ts.min())
    h = json.load(open(os.path.join(run, "run_health.json")))
    s["spectral_courant_max"] = h["courant_max"]["value"]
    s["steadiness"] = steadiness(run, meta)
    return s


def figure(runs, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    n = len(runs) // 2
    fig, ax = plt.subplots(2 * n, 2, figsize=(11, 5.2 * n), sharex=True, sharey=True, squeeze=False)
    rain = [0.1 * 5.0 ** k for k in range(5)]  # the contour levels of the paper's Fig. 2
    for i, run in enumerate(runs):
        meta, lat, lon, _, m, _ = load(run)
        x, y = np.degrees(np.append(lon, 2 * np.pi)), np.degrees(lat)
        wrap = lambda f: np.concatenate([f, f[:, :1]], 1)
        a, b = ax[2 * (i // 2)][1 - i % 2], ax[2 * (i // 2) + 1][1 - i % 2]
        name = f"{os.path.basename(run.rstrip('/'))} (T{meta['truncation']})"
        cs = a.contourf(x, y, wrap(m("ts")), levels=np.arange(210, 321, 10), cmap="cividis", extend="both")
        c = a.contour(x, y, wrap(m("ts")), levels=np.arange(210, 321, 10), colors="k", linewidths=0.6)
        a.clabel(c, fmt="%d", fontsize=7)
        a.set_title(f"T$_s$ [K], {name}", fontsize=9)
        cr = b.contourf(x, y, wrap(m("precip") * DAY), levels=[0] + rain + [312.5], colors=plt.cm.Blues(
            np.linspace(0.05, 0.95, 6)))
        c = b.contour(x, y, wrap(m("precip") * DAY), levels=rain, colors="k", linewidths=0.6)
        b.clabel(c, fmt="%g", fontsize=7)
        b.set_title(f"precipitation [mm/day], {name}", fontsize=9)
        for p in (a, b):
            p.axvline(270, color="0.4", lw=0.5, ls=":")
            p.set_xticks(range(0, 361, 90))
            p.set_yticks(range(-90, 91, 30))
    for a in ax[-1]:
        a.set_xlabel("longitude")
    for a in ax[:, 0]:
        a.set_ylabel("latitude")
    fig.suptitle("After Merlis & Schneider (2010), Figs. 1 and 2: Ω$_E$/365 left, Ω$_E$ right; substellar point 270°")
    fig.tight_layout()
    fig.savefig(out, dpi=110)


def rounded(x):
    if isinstance(x, dict):
        return {k: rounded(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rounded(v) for v in x]
    return round(float(x), 4) if isinstance(x, (float, np.floating)) else x


def main():
    planet_gate.argv()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--figure")
    a = ap.parse_args()
    for r in a.runs:
        print(json.dumps(rounded(summary(r)), indent=1))
    if a.figure:
        figure(a.runs, a.figure)


if __name__ == "__main__":
    main()
