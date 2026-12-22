#!/usr/bin/env python3
"""Question 194: two station samplings scored side by side on one year. The rule, the statistics and the verdict were
fixed before scoring in docs/plans/q194-station-sampling.md (sections 5, 6 and 9).

Usage:
    python tools/q194_sampling.py check <run>                    # step 0: the present sampling only
    python tools/q194_sampling.py score <run> --out DIR [--note TEXT]
    python tools/q194_sampling.py figure DIR

Samplings, from the hourly maps `weather/` (four cells i, weights w_i of `PointSampler`, land fraction f_i):
- P, present: Σ w_i x_i;
- C, candidate: Σ w_i m_i x_i / Σ w_i m_i with m_i = 1 where f_i > 0.5, else 0; P where no weighted cell has f_i > 0.5.
Fields are formed in each cell first (wind = sqrt(uas² + vas²)). `check` compares P with the run's own station series and
never computes C. `score` runs the check first and stops if it fails. Nothing is fitted. Observations, days, months and
tolerances are those of tools/step9_stations.py. The wind row has no gust generator: it is not the published P8 row.

`score` writes DIR/scores.json, DIR/monthly.csv (monthly diurnal range per station: P, C, ISD). The run is only read.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import argparse
import csv
import datetime as dt
import json
import math
import pathlib
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import dtr_causes  # noqa: E402
import isd_stations  # noqa: E402
import lapse_rate  # noqa: E402
import step9_stations as s9  # noqa: E402

LAND_MIN = 0.5  # a land cell has more than this land fraction (ECMWF Forecast User Guide, sections 8.1.4.1, 2A.1.3.1)
CHECK_TOL = {"tas_K": 0.02, "wind_m_s": 0.01, "dtr_K": 0.01}  # plan, step 0 (invented: the gate year's values rounded up)
D_MIN = 0.3    # K (invented; plan, step 2)
N_MIN = 8      # of the affected stations (invented; plan, step 2)
AFFECTED = ("mumbai", "miami", "darwin", "tehran", "santiago", "buenos_aires", "london", "paris", "kiruna", "beijing")


# ---------------------------------------------------------------- the rule
def cells(lat, nlon, la_deg, lo_deg):
    """The four (row, column) cells and bilinear weights of `PointSampler::new` (grid.rs); lat in radians, descending."""
    la = math.radians(la_deg)
    if la >= lat[0]:
        j0, j1, wj = 0, 0, 0.0
    elif la <= lat[-1]:
        j0, j1, wj = len(lat) - 1, len(lat) - 1, 0.0
    else:
        j0 = int(np.sum(np.asarray(lat) >= la)) - 1
        j1 = j0 + 1
        wj = (lat[j0] - la) / (lat[j0] - lat[j1])
    x = (math.radians(lo_deg) % (2 * math.pi)) / (2 * math.pi / nlon)
    k0 = int(math.floor(x)) % nlon
    k1, wk = (k0 + 1) % nlon, x - math.floor(x)
    return ([(j0, k0), (j0, k1), (j1, k0), (j1, k1)],
            np.array([(1 - wj) * (1 - wk), (1 - wj) * wk, wj * (1 - wk), wj * wk]))


def land_weights(w, f):
    """Sampling C: the weights over the cells with land fraction > 0.5; the present weights where there is none."""
    m = np.where(np.asarray(f, float) > LAND_MIN, w, 0.0)
    s = m.sum()
    return m / s if s > 0 else np.array(w, float)


# ---------------------------------------------------------------- the verdict (plan, step 2 and ruling 3)
def verdict(D, n, b_p, b_c, dtr_p, dtr_c, wind_p, wind_c):
    if D >= D_MIN or dtr_c < dtr_p or wind_c < wind_p:
        return "worse"
    if D <= -D_MIN and n >= N_MIN and abs(b_c) < abs(b_p):
        return "better"
    return "no different"


# ---------------------------------------------------------------- reading
def stream(run, name, points):
    """Hourly values of weather field `name` at each station's four cells: a list of [time, 4] arrays."""
    w = pathlib.Path(run) / "weather"
    tr = {f["name"]: (f["offset"], f["scale"]) for f in json.loads((w / "weather.json").read_text())["fields"]}
    off, sc = tr.get(name, (0.0, 1.0))
    out = [[] for _ in points]
    for f in sorted((w / name).glob("*.npy"), key=lambda p: int(p.stem)):
        a = np.load(f, mmap_mode="r")
        for i, p in enumerate(points):
            out[i].append(np.stack([np.asarray(a[:, j, k], float) for j, k in p], axis=1) / sc + off)
    out = [np.concatenate(x) for x in out]
    if not all(np.isfinite(x).all() for x in out):
        raise SystemExit(f"{run}: weather {name} has non-finite values at the stations")
    return out


def stream_times(run):
    fs = sorted((pathlib.Path(run) / "weather" / "time").glob("*.npy"), key=lambda p: int(p.stem))
    return np.concatenate([np.load(f).ravel() for f in fs])


def load(run):
    """Everything both samplings need: stations, cells, weights, land fraction, cell series, the station series."""
    run = pathlib.Path(run)
    grid = json.loads((run / "meta.json").read_text())["grid"]
    land = np.load(sorted((run / "fields").glob("land_*.npy"))[0]).reshape(grid["nlat"], grid["nlon"]).astype(float)
    orog = np.load(sorted((run / "fields").glob("orog_*.npy"))[0]).reshape(land.shape).astype(float)
    match = isd_stations.read_match()
    series, info = s9.model_series(run)
    hours = series[match[0]["name"]]["hours"]
    t = stream_times(run)
    if t.size != hours.size or np.abs(t / 3600.0 - hours).max() > 1e-3:
        raise SystemExit(f"{run}: the hourly maps and the station series are not at the same times")
    pw = [cells(grid["lat"], grid["nlon"], s["lat"], s["lon"]) for s in match]
    pts = [p for p, _ in pw]
    tas = stream(run, "tas", pts)
    ua, va = stream(run, "uas", pts), stream(run, "vas", pts)
    out = []
    for i, s in enumerate(match):
        out.append({**s, "cells": pts[i], "w": pw[i][1], "f": np.array([land[q] for q in pts[i]]),
                    "z": np.array([orog[q] for q in pts[i]]), "tas4": tas[i], "wind4": np.hypot(ua[i], va[i]),
                    "series": series[s["name"]]})
    return out, info


def model_dtr(st, tas):
    return s9.model_dtr({**st["series"], "tas": tas})


# ---------------------------------------------------------------- step 0
def check(stations, log=print):
    """The present sampling from the hourly maps against the run's own station series. True when within CHECK_TOL."""
    worst = {k: (0.0, "-") for k in CHECK_TOL}
    for s in stations:
        r = s["series"]
        t = s["tas4"] @ s["w"]
        d = {"tas_K": np.abs(t - r["tas"]).max(), "wind_m_s": np.abs(s["wind4"] @ s["w"] - r["sfcwind"]).max(),
             "dtr_K": np.nanmax(np.abs(model_dtr(s, t) - model_dtr(s, r["tas"])))}
        for k, v in d.items():
            if not v <= worst[k][0]:  # a NaN counts as the worst
                worst[k] = (float(v), s["name"])
    ok = all(worst[k][0] <= CHECK_TOL[k] for k in CHECK_TOL)
    log(f"step 0 (present sampling, {len(stations)} stations): " + ", ".join(
        f"{k} {v:.4f} (limit {CHECK_TOL[k]}, {n})" for k, (v, n) in worst.items()) + (": pass" if ok else ": FAIL"))
    return ok, {k: v[0] for k, v in worst.items()}


# ---------------------------------------------------------------- the score
def station_stats(st, w, obs, obs_mm, gamma):
    """All statistics of one station under the weights w. obs: step 9's; obs_mm: ISD monthly mean daily max and min [°C]."""
    tas, wind = st["tas4"] @ w, st["wind4"] @ w
    r = {"w95": float(np.percentile(wind, 95)), "land": float(w @ st["f"]), "z_model": float(w @ st["z"])}
    if obs.get("wind95") is not None:
        r["wind_ratio"] = r["w95"] / obs["wind95"]
        r["wind_met"] = bool(abs(r["wind_ratio"] - 1.0) <= 0.30)
    od = np.array([np.nan if x is None else x for x in obs.get("dtr_monthly") or [None] * 12], float)
    md = model_dtr(st, tas)
    r["dtr_monthly"] = [float(x) for x in md]
    good = np.isfinite(od)
    if good.any():
        e = md[good] - od[good]
        r |= {"e_abs": float(np.abs(e).mean()), "e_signed": float(e.mean()), "e_max": float(np.abs(e).max()),
              "dtr_met": bool(np.abs(e).max() <= s9.TOL["dtr_K"])}
        days = s9.local_days(st["series"]["hours"], st["lon"])
        mm = dtr_causes.monthly(*dtr_causes.daily_maxmin(tas - 273.15, days, st["series"]["month"]))
        r["e_tmax"], r["e_tmin"] = (float(x) for x in np.nanmean((mm - obs_mm)[good], axis=0))
    to = np.array([np.nan if m.get("tas_C") is None else m["tas_C"] for m in obs["table"]], float)
    tm = np.array([tas[st["series"]["month"] == k].mean() - 273.15 for k in range(12)])
    if np.isfinite(to).any():
        r["tas_bias"] = float(np.nanmean(tm - to))
        if gamma is not None and st.get("isd_elev_m") is not None:
            g = np.array([sum(w[i] * gamma[k][q] for i, q in enumerate(st["cells"])) for k in range(12)])
            r["tas_bias_isd_height"] = float(np.nanmean(lapse_rate.t_at(tm, r["z_model"], st["isd_elev_m"], g) - to))
    return r


def summarise(rows):
    """D, n, B, N and the verdict from the per-station rows {name: {half, affected, P, C}}."""
    aff = [r for r in rows.values() if r["affected"]]
    una = [r for r in rows.values() if not r["affected"] and "e_abs" in r["P"]]
    if not all("e_abs" in r[x] and math.isfinite(r[x]["e_abs"]) for r in aff for x in "PC"):
        raise SystemExit("an affected station has no diurnal-range error: scoring stopped (plan, step 2)")
    d = [r["C"]["e_abs"] - r["P"]["e_abs"] for r in aff]
    held = [r for r in rows.values() if r["half"] == "score"]
    out = {"affected": len(aff), "unaffected": len(una), "D_K": float(np.mean(d)), "n": int(sum(x < 0 for x in d)),
           "held_out": len(held)}
    for x in "PC":
        out[f"B_{x}_K"] = float(np.mean([r[x]["e_signed"] for r in aff]) - np.mean([r[x]["e_signed"] for r in una]))
        out[f"N_dtr_{x}"] = sum(r[x].get("dtr_met") is True for r in held)
        out[f"N_wind_{x}"] = sum(r[x].get("wind_met") is True for r in held)
    out["verdict"] = verdict(out["D_K"], out["n"], out["B_P_K"], out["B_C_K"], out["N_dtr_P"], out["N_dtr_C"],
                             out["N_wind_P"], out["N_wind_C"])
    return out


def obs_maxmin(npz, lon, hour0):
    """ISD monthly mean daily max and min [°C], as tools/dtr_causes.py computes them."""
    tas = np.load(npz)["tas"].astype(float)
    day = s9.local_days(np.arange(tas.size, dtype=float), lon)
    d0 = dt.datetime.fromisoformat(hour0).date()
    mon = {int(x): (d0 + dt.timedelta(days=int(x))).month - 1 for x in np.unique(day)}
    mx, mn, mm = dtr_causes.daily_maxmin(tas, day, np.vectorize(mon.get)(day))
    return dtr_causes.monthly(mx, mn, mm) if len(mx) else np.full((12, 2), np.nan)


def score(run, out, isd_dir, note, log=print):
    stations, info = load(run)
    ok, worst = check(stations, log)
    if not ok:
        raise SystemExit("step 0 failed: nothing scored")
    isd_dir, out = pathlib.Path(isd_dir), pathlib.Path(out)
    hour0 = json.loads((isd_dir / "isd.json").read_text())["hour0_utc"]
    try:
        with tempfile.TemporaryDirectory() as tmp:
            lapse_rate.rust_lapse(run, tmp)
            gamma, gnote = np.load(pathlib.Path(tmp) / "gamma.npy"), "toyclim lapse"
    except (lapse_rate.MissingField, ValueError, lapse_rate.RustLapseUnavailable) as e:
        gamma, gnote = None, f"no bias at the ISD height: {e}"
        log(gnote)
    rows, obs_dtr = {}, {}
    for s in stations:
        wc = land_weights(s["w"], s["f"])
        npz = isd_dir / f"{s['name']}.npz"
        o = s9.obs_stats(npz, s["lon"], hour0) if npz.exists() else {"table": [{}] * 12}
        mm = obs_maxmin(npz, s["lon"], hour0) if npz.exists() else np.full((12, 2), np.nan)
        obs_dtr[s["name"]] = o.get("dtr_monthly") or [None] * 12
        rows[s["name"]] = {"half": s["half"], "affected": bool(np.abs(wc - s["w"]).max() > 1e-9),
                           "P": station_stats(s, s["w"], o, mm, gamma), "C": station_stats(s, wc, o, mm, gamma)}
    aff = {n for n, r in rows.items() if r["affected"]}
    if aff != set(AFFECTED):
        raise SystemExit(f"the affected stations are not the ones declared: {sorted(aff ^ set(AFFECTED))}")
    summ = summarise(rows)
    out.mkdir(parents=True, exist_ok=True)
    (out / "scores.json").write_text(json.dumps({"run": str(run), "note": note, "model": info, "step0": worst, "lapse": gnote,
                                                 "summary": summ, "stations": rows}, indent=1))
    with open(out / "monthly.csv", "w", newline="") as f:
        f.write(f"# {note}\n")
        c = csv.writer(f)
        c.writerow(["station", "half", "affected", "month", "dtr_P", "dtr_C", "dtr_isd"])
        for n, r in rows.items():
            for k in range(12):
                ob = obs_dtr[n][k]
                c.writerow([n, r["half"], int(r["affected"]), k + 1, f"{r['P']['dtr_monthly'][k]:.5f}",
                            f"{r['C']['dtr_monthly'][k]:.5f}", "" if ob is None else ob])
    report(rows, summ, note, log)
    return summ


def report(rows, summ, note, log=print):
    log(note)
    keys = (("e_abs", "|DTR err|"), ("e_signed", "DTR err"), ("e_max", "max month"), ("e_tmax", "Tmax err"),
            ("e_tmin", "Tmin err"), ("tas_bias", "tas bias"), ("tas_bias_isd_height", "at ISD z"), ("wind_ratio", "wind95 r"))
    log(f"{'station':13s} {'half':5s} " + " ".join(f"{h:>13s}" for _, h in keys) + "   (P / C)")
    for n, r in rows.items():
        if r["affected"]:
            log(f"{n:13s} {r['half']:5s} " + " ".join(
                f"{r['P'].get(k, np.nan):6.2f}/{r['C'].get(k, np.nan):6.2f}" for k, _ in keys))
    log(json.dumps(summ))


def figure(d):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = pathlib.Path(d)
    rec = json.loads((d / "scores.json").read_text())
    rows = {n: r for n, r in rec["stations"].items() if r["affected"]}
    names = sorted(rows, key=lambda n: rows[n]["P"]["land"], reverse=True)
    una = [r["P"]["e_signed"] for r in rec["stations"].values() if not r["affected"] and "e_signed" in r["P"]]
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    y = np.arange(len(names))
    for i, n in enumerate(names):
        ax.plot([rows[n][x]["e_signed"] for x in "PC"], [i, i], color="0.75", lw=2, zorder=1)
    for x, col, mk, lab in (("P", "#2a78d6", "o", "P: present sampling (four cells)"),
                            ("C", "#c2410c", "D", "C: cells with land fraction > 0.5")):
        ax.scatter([rows[n][x]["e_signed"] for n in names], y, color=col, marker=mk, s=46, zorder=3, label=lab)
    ax.axvline(0, color="0.3", lw=1)
    ax.axvline(np.mean(una), color="0.4", lw=1.2, ls="--", label=f"mean of the {len(una)} unaffected stations")
    ax.set_yticks(y, [f"{n.replace('_', ' ').title()} (land {rows[n]['P']['land']:.2f} → {rows[n]['C']['land']:.2f})"
                      for n in names])
    ax.set_xlabel("Diurnal temperature range, model − ISD [K], mean of the observed months")
    ax.set_title("Question 194: diurnal-range error under two station samplings", loc="left", fontsize=11)
    ax.grid(axis="x", color="0.92")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.4, -0.13), ncol=3)
    fig.text(0.01, 0.01, "Coupled viewer year: " + rec["note"], fontsize=8, color="0.3")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(d / "q194_dtr.png", dpi=130)
    print(d / "q194_dtr.png")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["check", "score", "figure"])
    ap.add_argument("path")
    ap.add_argument("--out")
    ap.add_argument("--isd", default=str(s9.ROOT / "out/isd"))
    ap.add_argument("--note", default="")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        return 0 if check(load(a.path)[0])[0] else 1
    if a.cmd == "figure":
        figure(a.path)
        return 0
    if not a.out:
        ap.error("score needs --out")
    score(a.path, a.out, a.isd, a.note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
