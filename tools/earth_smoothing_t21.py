#!/usr/bin/env python3
"""Reading of the Earth at T21 with a smoothing time of 12 h against 2.4 h (docs/plans/earth-smoothing-t21.md; owner, 2026-12-28).
Information for the owner: no pass, no verdict, no proposal. From saved output.

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/earth_smoothing_t21.py control      # the 2.4 h years alone -> allowances (docs/plans/earth-smoothing-t21-limits.json), trial
    $P tools/earth_smoothing_t21.py read         # both runs; refused before `control` was run

Runs: out/smooth-t21/{2p4h,12h}/y01 .. y12 (TOYCLIM_SMOOTH overrides the folder), one model year each; years 3 to 12 are read.
- Rows and references are those of the T42 reading (tools/plant_resistance_rule.py, tools/ladder_sheet.py), on the T21 grid; the
  land references, which exist on T42 only, are averaged by area.
- A score is taken from the mean maps of the ten years. Its chance error: jackknife over the years (each left out once) of the
  2.4 h run. Allowance of the difference of two such runs: T95 * sqrt(2) * that error, T95 = 2.262 (9 degrees of freedom).
- The spectra use rule (A) of the T42 reading with the cut-off at 21, and the T42 Earth of step 1 as a yardstick.
"""
import argparse
import json
import os
import pathlib
import re
import tempfile

import earth_smoothing as es  # first: it limits the threads
import numpy as np

import scorecard as sc
import surface_heat_split as shs
import water_budget as wb

ls, pr = es.ls, es.pr
ROOT = wb.ROOT
RUNS = pathlib.Path(os.environ.get("TOYCLIM_SMOOTH", ROOT / "out/smooth-t21"))
LIMITS = pathlib.Path(os.environ.get("TOYCLIM_SMOOTH_LIMITS", ROOT / "docs/plans/earth-smoothing-t21-limits.json"))
ARMS = {"2p4h": 8640.0, "12h": 43200.0}
YEARS = range(3, 13)
YEAR, LV, T95 = 365.25, shs.LV, 2.262
PROGRAM = "2f0b206c6131"
LAT, LON, W2 = wb.grid(32, 64)
W = W2 / W2.sum()
D21 = wb.DATA / "reference/derived/t21"
LAND = np.load(D21 / "land.npy").astype(float)

# (key, words, unit, digits): errors against an observation, smaller is better
ERRORS = [("LE months", "evaporation by region and month", "W m-2", 1), ("H regions", "sensible heat by region", "W m-2", 1),
          ("LE wet", "evaporation of Amazon and Congo", "W m-2", 1), ("LE excess", "evaporation of land, distance from the reference", "W m-2", 1),
          ("runoff", "runoff share of land rain", "", 3), ("T months", "2 m temperature by region and month", "K", 2),
          ("T summer", "too warm in local summer, all land (may be negative: colder)", "K", 2), ("rain land", "rain, all land, |ln|", "", 3),
          ("rain regions", "rain, 13 regions, |ln|", "", 3), ("rain driest", "rain, driest class, |ln|", "", 3),
          ("rain map", "rain map, 1 - correlation", "", 3), ("net top", "net balance at the top", "W m-2", 2)]
VALUES = [("jet north", "jet, north, Dec-Feb, 200 hPa", "m/s", 1), ("jet north lat", "its latitude", "deg", 1), ("jet south", "jet, south, Jun-Aug", "m/s", 1),
          ("jet south lat", "its latitude", "deg", 1), ("eke globe", "eddy kinetic energy, globe", "m2/s2", 1), ("eke north", "the same, 30-60N", "m2/s2", 1),
          ("eke south", "the same, 30-60S", "m2/s2", 1), ("smoothing loss", "kinetic energy lost by the smoothing", "W m-2", 3),
          ("made", "energy made in the air (minus: lost)", "W m-2", 4), ("rain globe", "rain, globe", "mm/day", 3), ("rain driest mm", "rain, driest class", "mm/yr", 0),
          ("LE globe", "latent heat, globe", "W m-2", 1), ("H globe", "sensible heat, globe", "W m-2", 1), ("H sea", "sensible heat, open sea", "W m-2", 1),
          ("LE sea", "latent heat, open sea", "W m-2", 1), ("convective share", "convective share of the rain", "", 3), ("cloud cover", "cloud cover", "", 3),
          ("low", "low cloud", "", 3), ("middle", "middle cloud", "", 3), ("high", "high cloud", "", 3), ("cloud water", "cloud water and ice", "g m-2", 1),
          ("olr", "outgoing longwave", "W m-2", 1), ("asr", "absorbed sunlight", "W m-2", 1), ("sw cloud", "cloud effect on sunlight", "W m-2", 1),
          ("lw cloud", "cloud effect on longwave", "W m-2", 1), ("humidity", "humidity on rainless days, driest class", "", 3), ("G", "grid-point storm index", "", 2)]
MAPS = ["precip", "tas", "lhf", "shf", "mrro", "u200", "olr", "asr", "olr_cs", "asr_cs", "clt", "clwvi", "precip_conv", "sic"]


# ---- references on T21 ------------------------------------------------------------------------------------------------
def overlap_lat(n_fine, n_coarse):
    """[coarse, fine]: area shared by the rows of two Gaussian grids, in sin(latitude)."""
    e = [np.concatenate([[1.0], 1 - np.cumsum(wb.grid(n, 2 * n)[2][:, 0])]) for n in (n_coarse, n_fine)]
    return np.clip(np.minimum(e[0][:-1, None], e[1][None, :-1]) - np.maximum(e[0][1:, None], e[1][None, 1:]), 0, None)


def overlap_lon(n_fine, n_coarse):
    """The same for the columns, whose centres are at 0, 360/n, ..."""
    a, b = 360 / n_coarse, 360 / n_fine
    d = (np.arange(n_coarse)[:, None] * a - np.arange(n_fine) * b + 180) % 360 - 180
    return np.clip(np.minimum(a / 2, d * -1 + b / 2) - np.maximum(-a / 2, -d - b / 2), 0, None)


def to_t21(x, share=None):
    """Area mean of [..., 64, 128] over the T21 cells, over the values that exist; `share`: weight of each fine cell."""
    w = np.isfinite(x) * (1.0 if share is None else share)
    f = lambda q: np.einsum("ij,...jk,lk->...il", overlap_lat(64, 32), q, overlap_lon(128, 64))  # noqa: E731
    with np.errstate(invalid="ignore", divide="ignore"):
        return f(np.where(np.isfinite(x), x, 0) * w) / f(w * np.ones(x.shape))


def reference():
    r = shs.land_ref()
    lon = (LON + 180) % 360 - 180
    cov = to_t21(r["cov"])
    v = {k: to_t21(r[k], r["cov"] if k == "le" else None) for k in ("le", "p", "rn")}
    ok = (LAND >= 0.99) & (cov.mean(0) > 0.5) & (LAT > -60)[:, None] & np.isfinite(v["le"]).all(0)
    box = {n: ok & ((LAT >= s) & (LAT <= t))[:, None] & ((lon >= w) & (lon <= e))[None] for n, s, t, w, e in shs.BOXES}
    R = lambda n: np.load(D21 / f"{n}.npy").astype(float)  # noqa: E731
    obs = R("pr") * wb.MLEN[:, None, None]
    top = float(((R("rsdt_ceres") - R("rsut_ceres") - R("rlut_ceres")).mean(0) * W).sum())
    driest = wb.regions(obs.sum(0), LAND, LAT, LON)[ls.CLASS]
    return dict(v, ok=ok, box=box, pr=R("pr") / 86400 * LV, tas=R("tas"), orog=R("orog_tas_ref"), top=top, driest=driest)


REF = reference()


def mean(x, k):
    return np.average(x[..., k], weights=np.broadcast_to(W, LAND.shape)[k], axis=-1)


def boxes(x):
    return np.stack([mean(x, k) for k in REF["box"].values()])


def rms(x):
    return float(np.sqrt(np.mean(x ** 2)))


def gm(x):
    return float((x * W).sum()) if x.ndim == 2 else float((x.mean(0) * W).sum())


# ---- one year ---------------------------------------------------------------------------------------------------------
def last(p):
    g = np.genfromtxt(p / "diagnostics.csv", delimiter=",", names=True)
    return {k: float(g[k][-1]) for k in g.dtype.names}


def load(p):
    """Maps and numbers of one year. Running totals: from the last row of the piece before to the last row of this one."""
    meta = json.loads((p / "meta.json").read_text())
    c = p / "climatology"
    m = {n: np.load(c / f"monthly_{n}.npy").astype(float) for n in MAPS}
    a, b = last(p.with_name(f"y{int(p.name[1:]) - 1:02d}")), last(p)
    s, area = b["time_s"] - a["time_s"], 4 * np.pi * meta["planet"]["radius"] ** 2
    if abs(s / 86400 - YEAR) > 1e-6:
        raise SystemExit(f"{p}: {s / 86400} days, not one year")
    f = lambda k: (b[k] - a[k]) / s / area  # noqa: E731
    energy = f("energy") + f("latent_energy")
    m["numbers"] = np.array([f("cum_toa_net"), f("cum_diffusion_ke"), energy - f("cum_toa_net") + f("cum_sfc_net"), f("cum_precip") * 86400])
    for n in ("cll", "clm", "clh"):
        x = np.concatenate([np.asarray(q) for q in wb.hourly(p, n)])
        m[n] = x.mean(0, dtype=float)
    d = np.diff(meta["config"]["sigma_half"])[:, None]
    m["eke"] = (0.5 * (np.load(c / "zonal_eddy_uu.npy") + np.load(c / "zonal_eddy_vv.npy")) * d).sum(0)
    wt = wb.level_weights(np.load(c / "monthly_ps.npy").astype(float).mean(0))
    rh = wb.rainless(p, {ls.CLASS: REF["driest"]}, W2, wt)
    m["humidity"] = np.array(next(v["rh"] for k, v in rh.items() if k == f"{int(p.name[1:])}|proxy|{ls.CLASS}"))
    m["orog"] = np.load(sorted((p / "fields").glob("orog_*.npy"))[0]).astype(float)
    bad = [k for k, v in m.items() if not np.isfinite(v).all()]
    if bad:
        raise SystemExit(f"{p}: not finite: {bad}")
    return m


# ---- scores of a set of years -----------------------------------------------------------------------------------------
def peak(z, k):
    """Largest value of a row profile among the rows k and its latitude, by a parabola through three rows."""
    j = np.where(k)[0][z[k].argmax()]
    q = np.polyfit(LAT[j - 1:j + 2] - LAT[j], z[j - 1:j + 2], 2)
    x = -q[1] / (2 * q[0]) if q[0] < 0 else 0.0
    return float(np.polyval(q, x)), float(LAT[j] + x)


def scores(years):
    """Every row from the mean maps of the given years."""
    m = {k: np.mean([y[k] for y in years], 0) for k in years[0]}
    p, le, h, t, ok, o = m["precip"] * LV, m["lhf"], m["shf"], m["tas"], REF["ok"], {}
    oro = np.minimum(REF["le"].mean(0), REF["p"].mean(0))
    ln = lambda k: abs(float(np.log(mean(p.mean(0), k) / mean(REF["pr"].mean(0), k))))  # noqa: E731
    d = t + 0.0065 * (m["orog"] - REF["orog"]) - REF["tas"]
    north = (LAT > 0)[:, None]
    o["T months"] = rms(boxes(d))
    o["T summer"] = float(mean(np.where(north, d[pr.SEASONS["JJA"]].mean(0), d[pr.SEASONS["DJF"]].mean(0)), ok))
    o["rain land"], o["rain driest"] = ln(ok), ln(REF["driest"])
    o["rain regions"] = float(np.mean([ln(k) for k in REF["box"].values()]))
    o["rain map"] = 1 - sc.wcorr(p.mean(0), REF["pr"].mean(0), W)
    o["LE months"] = rms(boxes(le) - boxes(REF["le"]))
    o["H regions"] = rms(boxes(h.mean(0)) - boxes(REF["rn"].mean(0) - oro))
    o["LE wet"] = rms(np.array([mean(le.mean(0) - oro, REF["box"][n]) for n in pr.WET]))
    o["LE excess"] = abs(float(mean(le.mean(0) - oro, ok)))
    o["runoff"] = abs(float(mean(m["mrro"].mean(0), ok) * LV / mean(p.mean(0), ok) - (1 - mean(oro, ok) / mean(REF["p"].mean(0), ok))))
    top, o["smoothing loss"], o["made"], o["rain globe"] = (float(x) for x in m["numbers"])
    o["net top"] = abs(top - REF["top"])
    for n, ms, k in (("north", sc.DJF, (LAT > 15) & (LAT < 70)), ("south", sc.JJA, (LAT < -15) & (LAT > -70))):
        o[f"jet {n}"], o[f"jet {n} lat"] = peak(m["u200"][list(ms)].mean(0).mean(1), k)
    w = W[:, 0]
    for n, k in (("globe", abs(LAT) < 91), ("north", (LAT >= 30) & (LAT <= 60)), ("south", (LAT <= -30) & (LAT >= -60))):
        o[f"eke {n}"] = float((m["eke"] * w * k).sum() / (w * k).sum())
    o["rain driest mm"] = float(mean(p.mean(0), REF["driest"])) / LV * 86400 * YEAR
    sea = (LAND == 0) & (m["sic"] < 0.01)
    o |= {"LE globe": gm(le), "H globe": gm(h), "H sea": float((h * W * sea).sum() / (W * sea).sum()), "LE sea": float((le * W * sea).sum() / (W * sea).sum())}
    o |= {"convective share": gm(m["precip_conv"]) / gm(m["precip"]), "cloud cover": gm(m["clt"]), "low": gm(m["cll"]), "middle": gm(m["clm"]), "high": gm(m["clh"])}
    o |= {"cloud water": 1e3 * gm(m["clwvi"]), "olr": gm(m["olr"]), "asr": gm(m["asr"]), "sw cloud": gm(m["asr"]) - gm(m["asr_cs"]), "lw cloud": gm(m["olr_cs"]) - gm(m["olr"])}
    o |= {"humidity": float(m["humidity"]), "G": float(sc.storm_index(m["precip"].mean(0), m["orog"])[0])}
    return o


def jackknife(years):
    """Standard error of every row of the mean of the years."""
    n = len(years)
    x = [scores(years[:i] + years[i + 1:]) for i in range(n)]
    return {k: float(((n - 1) / n * sum((y[k] - np.mean([z[k] for z in x])) ** 2 for y in x)) ** 0.5) for k in x[0]}


# ---- rows of P4 and P5, health ----------------------------------------------------------------------------------------
def gate_rows(paths):
    """Rows of P4 and P5 of the mean of the years: a folder with the mean maps, the joined tables and stations, for the scorecard."""
    with tempfile.TemporaryDirectory() as tmp:
        run = pathlib.Path(tmp) / "mean"
        c = run / "climatology"
        c.mkdir(parents=True)
        (run / "stations").mkdir()
        for f in sorted((paths[0] / "climatology").glob("m[eo][an]*_*.npy")):
            np.save(c / f.name, np.mean([np.load(p / "climatology" / f.name).astype(float) for p in paths], 0))
        meta = json.loads((paths[-1] / "meta.json").read_text())
        (run / "meta.json").write_text(json.dumps(meta))
        first = json.loads((paths[0] / "run_health.json").read_text())["first_day"] * 86400
        info = json.loads((paths[0] / "climatology/sums.json").read_text()) | {"start_s": first}
        (c / "sums.json").write_text(json.dumps(info))
        rows = [(p / "diagnostics.csv").read_text().splitlines() for p in paths]
        before = (paths[0].with_name(f"y{int(paths[0].name[1:]) - 1:02d}") / "diagnostics.csv").read_text().splitlines()
        (run / "diagnostics.csv").write_text("\n".join([rows[0][0], before[-1], *(x for r in rows for x in r[1:])]) + "\n")
        (run / "fields").symlink_to((paths[0] / "fields").resolve())
        for n in ("tas", "time"):
            np.save(run / f"stations/{n}.npy", np.concatenate([np.load(p / f"stations/{n}.npy") for p in paths]))
        (run / "stations/stations.json").write_text((paths[0] / "stations/stations.json").read_text())
        a = sc.load(run)
        m = sc.world_metrics(run, *a)
        rows = sc.earth_energy(run, *a, m) + sc.earth_amip(run, *a, m)
        air = {"energy closure": m["energy_closure_atm_W_m2"], "water closure": m["water_closure_system_mm_day"], "fixer": m["fixer_percent_per_day"]}
    return {n: bool(ok) for n, ok in rows if not n.startswith("cost")}, air


def stability(paths):
    """The health record of every step of the read years."""
    h = [json.loads((p / "run_health.json").read_text()) for p in paths]
    c, v = (max((x[k] for x in h), key=lambda q: q["value"]) for k in ("courant_max", "vertical_courant_max"))
    d, dv = (np.concatenate([x[k] for x in h]) for k in ("daily_courant_max", "daily_vertical_courant_max"))
    t = [x["tested_range"] for x in h]
    air = [(float(x.min()), float(x.max())) for p in paths for x in (np.load(f) for f in sorted((p / "fields").glob("t_[0-9]*.npy")))]
    wall = [float((re.findall(r"in ([0-9.]+) s wall", p.with_suffix(".log").read_text()) or ["nan"])[-1]) for p in paths]
    n = len(paths)
    return {"largest Courant number": c["value"], "its day": c["day"], "steps above 0.8": sum(x["steps_above_warn"] for x in h), "steps above 1": sum(x["steps_above_limit"] for x in h),
            "median day": float(np.median(d)), "days a year above 0.5": float((d > 0.5).sum() / n), "largest vertical number": v["value"], "vertical: its day": v["day"],
            "vertical steps above 0.8": sum(x["vertical_steps_above_warn"] for x in h), "vertical steps above 1": sum(x["vertical_steps_above_limit"] for x in h), "vertical: median day": float(np.median(dv)),
            "skin, smallest": min(x["cell_ts_min"]["value"] for x in t), "skin, largest": max(x["cell_ts_max"]["value"] for x in t),
            "air, smallest (snapshots)": min(x for x, _ in air), "air, largest (snapshots)": max(x for _, x in air), "wall time a year, min (1 thread)": float(np.mean(wall)) / 60}


# ---- spectra ----------------------------------------------------------------------------------------------------------
def spectra(paths, lat, cut):
    """{level: [month, l]} with the tools of the T42 reading, set to another grid for the time of the call."""
    old = es.M, ls.LAT
    es.M, ls.LAT = cut, lat
    try:
        return {q: es.monthly_spectra(paths, q) for q in (200, 850)}
    finally:
        es.M, ls.LAT = old


def rule_a(E):
    old, es.M = es.M, 21
    try:
        r, up = es.tail(E)
        return float(np.exp(r.mean())), float(np.exp(up.mean())), es.word(r, up)
    finally:
        es.M = old


def yardstick(E, big):
    """ln of the energy at l 16-21 over that of the T42 Earth at the same l, with its standard error (months)."""
    a, b = (np.log(x[:, 16:22]).mean(1) for x in (E, big))
    return float(a.mean() - b.mean()), float((a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)) ** 0.5)


def print_spectra(arms):
    big = spectra(pr.CONTROL, ls.LAT, 42)
    out = {}
    for q in (200, 850):
        print(f"\n{q} hPa: eddies' kinetic energy near the cut-off (l 19-21), rule (A); against the T42 Earth (2.4 h there) at l 16-21")
        for n, E in arms.items():
            r, up, word = rule_a(E[q])
            d, s = yardstick(E[q], big[q])
            out[n, q] = d, s
            print(f"  {n}: / power law of l 7-14 {r:.2f}; / three before {up:.2f}: \"{word}\"; / T42 {np.exp(d):.2f} (ln {d:+.2f} +- {s:.2f}); total {E[q].sum(1).mean():.1f} m2/s2")
        m = {n: np.exp(np.log(E[q][:, 1:]).mean(0)) for n, E in arms.items()} | {"T42": np.exp(np.log(big[q][:, 1:22]).mean(0))}
        for n in arms:
            print(f"  {n} / T42 by l: " + " ".join(f"{i + 1}:{m[n][i] / m['T42'][i]:.2f}" for i in range(0, 21, 2)))
    return out


def strong(d, s, d12):
    """The word on the 2.4 h (plan, section 3)."""
    if d < -2.8 * s and abs(d12) < abs(d):
        return "too strong"
    return "not too strong" if d >= -2.8 * s else "undecided"


# ---- commands ---------------------------------------------------------------------------------------------------------
def planned(arm):
    """The years of a run, or the reason why they are not read."""
    paths = [RUNS / arm / f"y{y:02d}" for y in range(1, YEARS[-1] + 1)]
    for p in paths:
        done = p.with_suffix(".done")
        if not done.exists():
            raise SystemExit(f"{arm} NOT READ: {p.name} is not finished")
        if done.read_text().split() != ["0"]:
            stopped(arm, p)
        meta = json.loads((p / "meta.json").read_text())
        if meta["config"]["diffusion"]["tau"] != ARMS[arm] or meta["git_hash"] != PROGRAM or meta["truncation"] != 21:
            raise SystemExit(f"{arm} NOT READ: {p.name} is not the run of the plan")
    return paths[YEARS[0] - 1:]


def stopped(arm, p):
    """The model stopped itself in this year: that is the result. The health of the years there are, beside the other run's, no rows."""
    print(f"{arm}, {p.name}: THE MODEL STOPPED ITSELF\n  " + "\n  ".join(p.with_suffix(".log").read_text().splitlines()[-3:]))
    for n in ARMS:
        there = [q for q in sorted((RUNS / n).glob("y[0-9][0-9]")) if (q / "run_health.json").exists() and q.name <= p.name]
        for q in there:
            h = stability([q])
            print(f"  {n} {q.name}: Courant {h['largest Courant number']:.3f}, vertical {h['largest vertical number']:.3f}, steps above 1 {h['steps above 1']}, vertical {h['vertical steps above 1']}; "
                  f"skin {h['skin, smallest']:.1f} to {h['skin, largest']:.1f} K, air {h['air, smallest (snapshots)']:.1f} to {h['air, largest (snapshots)']:.1f} K")
    day = json.loads((p / "run_health.json").read_text())["model_day"] if (p / "run_health.json").exists() else "unknown"
    raise SystemExit(f"\nFIRST LINE OF THE REPORT: {'CLEAR HARM: the 12 h' if arm == '12h' else 'NO COMPARISON: the 2.4 h'} run stopped itself on day {day}")


def same_case():
    a, b = (json.loads((RUNS / n / "y12/meta.json").read_text())["config"] for n in ARMS)
    for x in (a, b):
        x.pop("description")
        x["diffusion"].pop("tau")
    if a != b:
        raise SystemExit("NOT READ: the two cases differ in more than the smoothing time")


def control():
    if (RUNS / "12h/READ").exists():
        raise SystemExit("the 12 h years were read already: the limits stay")
    paths = planned("2p4h")
    y = [load(p) for p in paths]
    s, e = scores(y), jackknife(y)
    lim = {k: {"2.4 h": s[k], "error": e[k], "allowance": T95 * 2 ** 0.5 * e[k]} for k in s}
    print("| row | 2.4 h, ten years | chance error | allowance of the difference |\n|---|---|---|---|")
    for k, w, u, n in ERRORS + VALUES:
        print(f"| {w}{', ' + u if u else ''} | {s[k]:.{n}f} | {e[k]:.{n + 1}f} | {lim[k]['allowance']:.{n + 1}f} |")
    # trial that can fail: five years against five, chance errors from the years themselves
    for name, a, b in (("odd against even years", y[::2], y[1::2]), ("first five against last five", y[:5], y[5:])):
        x, z = scores(a), scores(b)
        bad = [f"{k} ({x[k] - z[k]:+.3g}, allowance {2 ** 0.5 * lim[k]['allowance']:.3g})" for k in s if abs(x[k] - z[k]) > 2 ** 0.5 * lim[k]["allowance"]]
        print(f"UNCHANGED MODEL, {name}: {len(bad)} of {len(s)} rows beyond: {'; '.join(bad) or 'none'}")
    g, air = gate_rows(paths)
    half = [gate_rows(q)[0] for q in (paths[::2], paths[1::2], paths[:5], paths[5:])] if len(paths) > 5 else []
    unsure = [k for k in g if any(q[k] != g[k] for q in half)]
    LIMITS.write_text(json.dumps({"rows": lim, "P4/P5 rows that change within the 2.4 h run": unsure}, indent=1) + "\n")
    print(f"P4/P5 rows that pass in some halves of the unchanged run and not in others (never a clear gain or harm): {'; '.join(unsure) or 'none'}")
    print(f"P4/P5: {sum(g.values())} of {len(g)} rows pass; not: {', '.join(k for k, ok in g.items() if not ok) or 'none'}\nclosures {air}")
    for k, v in stability(paths).items():
        print(f"  {k}: {v:.3f}")
    print_spectra({"2.4 h": spectra(paths, LAT, 21)})


def word(k, d, a, error):
    if abs(d) <= a:
        return "no change seen"
    if k == "T summer":
        return "warmer beyond the allowance" if d > 0 else "colder beyond the allowance"
    if error:
        return f"**{'better' if d < 0 else 'worse'} beyond the allowance**"
    return f"**{'higher' if d > 0 else 'lower'}**"


def summary(change, lim, lost, won, health_bad):
    """The first line of the report by the rule of the plan, section 4."""
    e = [k for k, *_ in ERRORS if k != "T summer"]
    worse, better = ([k for k in e if s * change[k] > lim[k]["allowance"]] for s in (1, -1))
    far = lambda ks: [k for k in ks if abs(change[k]) > 2 * lim[k]["allowance"]]  # noqa: E731
    harm, gain = health_bad + lost + far(worse), won + far(better)
    harm += worse if len(worse) > 3 and not far(worse) else []
    gain += better if len(better) > 3 and not far(better) else []
    if harm and gain:
        return f"CLEAR GAIN AND CLEAR HARM. Gain: {'; '.join(gain)}. Harm: {'; '.join(harm)}"
    return f"CLEAR HARM: {'; '.join(harm)}" if harm else f"CLEAR GAIN: {'; '.join(gain)}" if gain else "NO CLEAR GAIN, NO CLEAR HARM"


def read():
    if not LIMITS.exists():
        raise SystemExit("run `control` first and commit its limits")
    frozen = json.loads(LIMITS.read_text())
    lim, unsure = frozen["rows"], frozen["P4/P5 rows that change within the 2.4 h run"]
    paths = {n: planned(n) for n in ARMS}
    same_case()
    (RUNS / "12h/READ").write_text("read\n")
    y = [load(p) for p in paths["12h"]]
    s, e = scores(y), jackknife(y)
    c = scores([load(p) for p in paths["2p4h"]])
    if any(abs(c[k] - lim[k]["2.4 h"]) > 1e-9 * max(1, abs(c[k])) for k in c):
        raise SystemExit("the 2.4 h years are not those of the limits")
    change = {k: s[k] - c[k] for k in s}
    for title, rows, error in (("ERRORS (smaller is better)", ERRORS, True), ("VALUES", VALUES, False)):
        print(f"\n{title}\n| row | 2.4 h | 12 h | change | allowance | word | chance error 2.4 h; 12 h |\n|---|---|---|---|---|---|---|")
        for k, w, u, n in rows:
            print(f"| {w}{', ' + u if u else ''} | {c[k]:.{n}f} | {s[k]:.{n}f} | {change[k]:+.{n}f} | {lim[k]['allowance']:.{n + 1}f} | {word(k, change[k], lim[k]['allowance'], error)} | {lim[k]['error']:.{n + 1}f}; {e[k]:.{n + 1}f} |")
    (g0, a0), (g1, a1) = (gate_rows(paths[n]) for n in ("2p4h", "12h"))
    lost, won = ([f"P4/P5 row {v}: {k}" for k in g0 if g0[k] != g1[k] and g1[k] == ok] for v, ok in (("lost", False), ("gained", True)))
    print(f"\nP4/P5: {sum(g0.values())} and {sum(g1.values())} of {len(g0)} rows pass (2.4 h; 12 h); {'; '.join(lost + won) or 'none lost, none gained'}\nclosures: 2.4 h {a0}; 12 h {a1}")
    h = {n: stability(p) for n, p in paths.items()}
    print("\n| stability and speed, years 3-12 | 2.4 h | 12 h |\n|---|---|---|")
    for k in h["2p4h"]:
        print(f"| {k} | {h['2p4h'][k]:.3f} | {h['12h'][k]:.3f} |")
    bad = [f"steps above Courant 1: {h['12h'][k]}" for k in ("steps above 1", "vertical steps above 1") if h["12h"][k] > h["2p4h"][k]]
    sp = print_spectra({"2.4 h": spectra(paths["2p4h"], LAT, 21), "12 h": spectra(paths["12h"], LAT, 21)})
    for q in (200, 850):
        print(f"  {q} hPa: the smoothing with 2.4 h is \"{strong(*sp['2.4 h', q], sp['12 h', q][0])}\"")
    weak = [x for x in lost + won if any(x.endswith(k) for k in unsure)]
    lost, won = ([x for x in q if x not in weak] for q in (lost, won))
    print("\nFIRST LINE OF THE REPORT: " + summary(change, lim, lost, won, bad) + (f" (weak evidence, not counted: {'; '.join(weak)})" if weak else ""))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["control", "read"])
    {"control": control, "read": read}[p.parse_args().cmd]()


if __name__ == "__main__":
    main()
