#!/usr/bin/env python3
"""P8 step 9: point-rain and point-wind (gust) generators fitted on the fit half of the station list, the held-out
half scored once by the four station rows of SPEC.md P8, and a climate table per station.

Usage:
    python tools/step9_stations.py <run> [--out DIR] [--isd out/isd]

The run must have hourly stations with precip, precip_conv, cape, pw, sfcwind, gust and tas at the stations of
docs/plans/p8_step9_stations.toml (owner ruling on question 119); observations come from `tools/isd_stations.py
fetch` (NOAA ISD, 2011-2020). Writes <out>/step9.json (parameters, every statistic, the score), <out>/tables/
<station>.csv (the climate tables), <out>/step9_scores.png and <out>/step9_tables.png. The run is only read.

Point rain (SPEC.md 9.4.9: a stochastic generator from the cell-mean hourly rain to point rain, with parameters
that are functions of large-scale predictors only, never of place). The model has no hourly-mean rain at the
stations: `stations.rs` samples the current state, so the station `precip` (and `precip_conv`) is the rate of the
latest physics step (15 min at T42) at each hourly sample, bilinear from four cells. R below is that sampled
rate; the generator maps it to the point's hourly amount, and its fit against hourly observations absorbs the
difference between a sampled 15-minute and a 60-minute cell mean (question 192). For a model hour with rate R
[mm/h], convective share c = precip_conv/precip, CAPE C [J/kg], column water W [kg/m2] and 10 m wind U [m/s]:
    r_c = exp(a0 + a1 c + a2 ln(1 + C/1000) + a3 ln(W/25) + a4 ln(max(U, 0.5)/5))   [mm/h]
    p   = 1 - exp(-R / r_c)                       the chance that the point is wet in that hour
    X | wet ~ Weibull(shape k = exp(b0 + b1 c), scale R / (p Γ(1 + 1/k)))
so the expected point amount in the hour is R × 1 h (the generator moves water in time and space, it does not create
it), and P(X >= x) = p exp(-(x/λ)^k) in closed form: the scored statistics are the generator's exact expected
values, not one random draw (`sample` draws one realisation).

Point wind (the gust generator of SPEC P8 item 2): U_point = U exp(m0 + σ Z - σ²/2), Z ~ N(0, 1), with
σ = exp(d0) (1 + g)^d1 and g = (gust - U)/max(U, 0.5) the model's own gust excess (its turbulence term). Its 95th
percentile is the exact quantile of the mixture over the year's hours.

Fit: on the 'fit' half only, the parameters minimise Σ (ln(model/obs) / ln(tolerance))² over the statistics the
SPEC rows name (wet-hour frequency, P(>=2), P(>=20) with tolerances 1.5, 3, 3; the wind 95th percentile with 1.3),
with a weak pull (0.01 per unit²) of the predictor coefficients toward 0, inside bounds kept by a steep penalty
(BOUNDS: r_c between 0.05 and 20 mm/h at the reference predictors, each predictor coefficient within ±3, the Weibull
shape between 0.3 and 3 at c = 0, b1 within ±2; m0 within ±1, σ between 0.01 and 1.5 at g = 0, d1 within ±2):
the rain fit has 7 parameters and few fit stations with an hourly rain record. Nelder-Mead from fixed starts; no
random numbers. The 'score' half enters nothing before the score.

Definitions (not in SPEC.md; recorded in step9.json):
- wet hour: >= 0.3 mm in the hour. ISD stores depths in 0.1 mm and US gauges report 0.01 in, which ISD writes as
  0.3 mm, so 0.3 mm is the smallest amount every station resolves;
- P(>= 2 mm/h), P(>= 20 mm/h): shares of all hours with a valid 1-hour amount. The score compares the raw shares;
  a share with no observed hour (0 events) is "no record" for its row, since a factor-3 test against 0 means
  nothing; the fit uses (n + 0.5)/(N + 1) so that its logarithm exists;
- 95th percentile of the hourly 10 m wind (ISD: the report nearest the full hour);
- diurnal range: max - min of the hourly 2 m temperature over a local day (UTC + longitude/15 h, days with at
  least 20 hourly values); its monthly mean per calendar month; the row is met at a station when every month
  with observations is within 3 K (the strict reading); the annual mean of the monthly means is given beside it;
- a station is scorable on a row when the observations have at least two years of valid hours for it
  (precipitation: 1-hour amounts); otherwise the row is "no record" there and counts as not met;
- the SPEC row "for at least 75 % of the stations" is reported per row and for all four rows at one station.

Height (question 197, 2026-12-21): the model's station series (`stations.rs`) is model output at the cell's own
surface and stays so. The climate tables add one column, `tas_C_model_at_station_height`: t − Γ (z_station − z_model)
with z_station the ISD elevation (`isd_elev_m`), z_model the model's surface at the station and Γ the model's lapse
rate of each calendar month, both from `toyclim lapse` (the Rust code the viewer uses, `atlas::height`; bilinear with
the weights of `stations.rs`). Nothing else (fit, score, DTR) uses it; the DTR is unchanged by a shift that is constant
within a month.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import argparse
import datetime as dt
import json
import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import isd_stations  # noqa: E402
import lapse_rate  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
WET = 0.3          # mm/h
THRESH = (2.0, 20.0)
TOL = {"wet": 1.5, "p2": 3.0, "p20": 3.0, "wind95": 1.3, "dtr_K": 3.0}
SHARE = 0.75
MIN_HOURS = 2 * 8766
NEEDED = ("precip", "precip_conv", "cape", "pw", "sfcwind", "gust", "tas")
RIDGE = 0.01
RAIN_BOUNDS = [(math.log(0.05), math.log(20.0)), (-3, 3), (-3, 3), (-3, 3), (-3, 3), (math.log(0.3), math.log(3.0)),
               (-2, 2)]
WIND_BOUNDS = [(-1, 1), (math.log(0.01), math.log(1.5)), (-2, 2)]
RAIN0 = np.array([math.log(2.0), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])   # a0..a4, b0, b1
WIND0 = np.array([0.0, math.log(0.3), 0.0])                     # m0, d0, d1
LABEL = ("statistical: point statistics from the P8 generators (fitted on the fit half of the stations), "
         "not model output")


# ---------------------------------------------------------------- the generators
_LANCZOS = (0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313,
            -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6,
            1.5056327351493116e-7)


def _gammaf(x):
    """Γ(x) for x > 0.5 (Lanczos, g = 7; relative error ~1e-15), vectorised."""
    z = np.asarray(x, float) - 1.0
    a = np.full_like(z, _LANCZOS[0])
    for i in range(1, 9):
        a = a + _LANCZOS[i] / (z + i)
    t = z + 7.5
    return math.sqrt(2.0 * math.pi) * t ** (z + 0.5) * np.exp(-t) * a


def rain_terms(theta, R, c, cape, pw, u):
    """p (wet chance), k (Weibull shape), lam (scale) per hour."""
    a0, a1, a2, a3, a4, b0, b1 = theta
    rc = np.exp(a0 + a1 * c + a2 * np.log1p(np.maximum(cape, 0.0) / 1000.0)
                + a3 * np.log(np.maximum(pw, 0.1) / 25.0) + a4 * np.log(np.maximum(u, 0.5) / 5.0))
    R = np.maximum(R, 0.0)
    p = -np.expm1(-R / rc)
    k = np.exp(np.clip(b0 + b1 * c, -3.0, 3.0))
    with np.errstate(divide="ignore", invalid="ignore"):
        lam = np.where(p > 0, R / (np.where(p > 0, p, 1.0) * _gammaf(1.0 + 1.0 / k)), 0.0)
    return p, k, lam


def rain_exceed(theta, x, R, c, cape, pw, u):
    """Expected share of hours with point rain >= x."""
    p, k, lam = rain_terms(theta, R, c, cape, pw, u)
    with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
        q = np.where(p > 0, p * np.exp(-(x / np.where(lam > 0, lam, 1.0)) ** k), 0.0)
    return float(np.mean(q))


def rain_stats(theta, pred):
    """Expected shares of hours with point rain >= 0.3, 2 and 20 mm (over all hours of `pred`)."""
    n = pred[0].size
    pos = pred[0] > 0
    sub = tuple(x[pos] for x in pred)
    p, k, lam = rain_terms(theta, *sub)
    out = {}
    for key, x in (("wet", WET), ("p2", THRESH[0]), ("p20", THRESH[1])):
        with np.errstate(over="ignore", invalid="ignore"):
            q = p * np.exp(-(x / np.where(lam > 0, lam, 1.0)) ** k)
        out[key] = float(np.sum(np.where(p > 0, q, 0.0)) / max(n, 1))
    return out


def rain_sample(theta, pred, rng):
    """One random realisation of point rain [mm/h] (for figures and the Monte-Carlo check of the closed form)."""
    p, k, lam = rain_terms(theta, *pred)
    wet = rng.random(p.shape) < p
    return np.where(wet, lam * (-np.log(rng.random(p.shape))) ** (1.0 / k), 0.0)


def _phi(z):
    """Standard normal CDF (Abramowitz & Stegun 7.1.26 for erf, |error| < 1.5e-7)."""
    x = np.abs(z) / math.sqrt(2.0)
    t = 1.0 / (1.0 + 0.3275911 * x)
    y = 1.0 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t \
        * np.exp(-x * x)
    return 0.5 * (1.0 + np.sign(z) * y)


def wind_sigma(phi, u, gust):
    m0, d0, d1 = phi
    g = np.maximum(gust - u, 0.0) / np.maximum(u, 0.5)
    return np.clip(np.exp(d0) * (1.0 + g) ** d1, 1e-3, 3.0)


def wind_quantile(phi, u, gust, q=0.95):
    """The q-quantile of the point wind over all hours (mixture of lognormals), by bisection."""
    m0 = phi[0]
    s = wind_sigma(phi, u, gust)
    lu = np.log(np.maximum(u, 0.05)) + m0 - 0.5 * s * s
    lo, hi = -5.0, 6.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        f = float(np.mean(_phi((mid - lu) / s)))
        lo, hi = (mid, hi) if f < q else (lo, mid)
    return math.exp(0.5 * (lo + hi))


def wind_sample(phi, u, gust, rng):
    s = wind_sigma(phi, u, gust)
    return np.maximum(u, 0.05) * np.exp(phi[0] + s * rng.standard_normal(u.shape) - 0.5 * s * s)


# ---------------------------------------------------------------- fitting
def nelder_mead(f, x0, step=0.5, iters=3000, tol=1e-10):
    n = len(x0)
    pts = [np.array(x0, float)] + [np.array(x0, float) + step * np.eye(n)[i] for i in range(n)]
    val = [f(p) for p in pts]
    for _ in range(iters):
        o = np.argsort(val)
        pts = [pts[i] for i in o]
        val = [val[i] for i in o]
        if abs(val[-1] - val[0]) < tol * (1.0 + abs(val[0])):
            break
        c = np.mean(pts[:-1], axis=0)
        xr = c + (c - pts[-1])
        fr = f(xr)
        if fr < val[0]:
            xe = c + 2.0 * (c - pts[-1])
            fe = f(xe)
            pts[-1], val[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < val[-2]:
            pts[-1], val[-1] = xr, fr
        else:
            xc = c + 0.5 * (pts[-1] - c)
            fc = f(xc)
            if fc < val[-1]:
                pts[-1], val[-1] = xc, fc
            else:
                pts = [pts[0]] + [pts[0] + 0.5 * (p - pts[0]) for p in pts[1:]]
                val = [val[0]] + [f(p) for p in pts[1:]]
    i = int(np.argmin(val))
    return pts[i], val[i]


def _outside(x, bounds):
    """Steep penalty outside the bounds (1e3 per unit² beyond them)."""
    return 1e3 * sum(max(0.0, lo - v, v - hi) ** 2 for v, (lo, hi) in zip(x, bounds))


def _lr(m, o, tol):
    return (math.log(max(m, 1e-12) / max(o, 1e-12)) / math.log(tol)) ** 2


def fit_rain(items):
    """items: [(pred, obs_stats)] of the fit half with a rain record. Returns theta, loss."""
    def loss(th):
        s = RIDGE * float(np.sum(np.asarray(th)[[1, 2, 3, 4, 6]] ** 2)) + _outside(th, RAIN_BOUNDS)
        for pred, o in items:
            m = rain_stats(th, pred)
            s += sum(_lr(m[k], o[k], TOL[k]) for k in ("wet", "p2", "p20"))
        return s
    best = None
    for start in (RAIN0, RAIN0 + np.array([1.0, 0, 0, 0, 0, -0.5, 0]), RAIN0 + np.array([-1.0, 0, 0, 0, 0, 0.5, 0])):
        th, v = nelder_mead(loss, start)
        th, v = nelder_mead(loss, th, step=0.2)
        if best is None or v < best[1]:
            best = (th, v)
    return best


def fit_wind(items):
    """items: [((u, gust), obs_wind95)]."""
    def loss(ph):
        s = RIDGE * float(ph[2] ** 2) + _outside(ph, WIND_BOUNDS)
        for (u, g), o in items:
            s += _lr(wind_quantile(ph, u, g), o, TOL["wind95"])
        return s
    ph, v = nelder_mead(loss, WIND0, step=0.3, iters=800)
    ph, v = nelder_mead(loss, ph, step=0.1, iters=800)
    return ph, v


# ---------------------------------------------------------------- observations
def smoothed_share(n, N):
    """(n + 0.5)/(N + 1): a share that is never 0, so its logarithm exists when a rare class was not observed."""
    return (n + 0.5) / (N + 1.0)


def local_days(hours, lon_deg):
    """Local day index of each hour (UTC + lon/15 h), hours counted from a midnight UTC."""
    lo = lon_deg - 360.0 if lon_deg > 180.0 else lon_deg
    return np.floor((hours + lo / 15.0) / 24.0).astype(np.int64)


def monthly_dtr(tas, days, months, min_values=20):
    """Monthly mean diurnal range [K] per calendar month 0-11 (NaN without days), from an hourly series."""
    ok = ~np.isnan(tas)
    out = np.full(12, np.nan)
    if not ok.any():
        return out
    d, t, m = days[ok], tas[ok], months[ok]
    order = np.argsort(d, kind="stable")
    d, t, m = d[order], t[order], m[order]
    cut = np.flatnonzero(np.diff(d)) + 1
    starts = np.r_[0, cut]
    n = np.diff(np.r_[starts, d.size])
    mx = np.maximum.reduceat(t, starts)
    mn = np.minimum.reduceat(t, starts)
    keep = n >= min_values
    rng, mm = (mx - mn)[keep], m[starts][keep]
    for k in range(12):
        sel = mm == k
        if sel.sum() >= 10:
            out[k] = float(rng[sel].mean())
    return out


def obs_stats(npz, lon_deg, hour0):
    d = np.load(npz)
    pr, wnd, tas = d["precip"].astype(float), d["sfcwind"].astype(float), d["tas"].astype(float)
    hours = np.arange(pr.size, dtype=float)
    t0 = dt.datetime.fromisoformat(hour0)
    days = local_days(hours, lon_deg)
    # calendar month of each local day
    first = dt.date(t0.year, t0.month, t0.day)
    lo = lon_deg - 360.0 if lon_deg > 180.0 else lon_deg
    dd = np.floor((hours + lo / 15.0) / 24.0).astype(int)
    uniq = np.unique(dd)
    mon_of = {int(x): (first + dt.timedelta(days=int(x))).month - 1 for x in uniq}
    months = np.vectorize(mon_of.get)(dd)
    out = {"hours": int(pr.size)}
    v = pr[~np.isnan(pr)]
    out["precip_hours"] = int(v.size)
    if v.size >= MIN_HOURS:
        for k, x in (("wet", WET), ("p2", THRESH[0]), ("p20", THRESH[1])):
            n = int((v >= x).sum())
            out[k] = smoothed_share(n, v.size)         # for the fit
            out[f"{k}_raw"] = n / v.size if n else None  # for the score
            out[f"n_{k}"] = n
        out["n_ge20"] = out["n_p20"]
        out["mean_mm_h"] = float(v.mean())
    w = wnd[~np.isnan(wnd)]
    out["wind_hours"] = int(w.size)
    if w.size >= MIN_HOURS:
        out["wind95"] = float(np.percentile(w, 95))
        out["wind_mean"] = float(w.mean())
    out["tas_hours"] = int((~np.isnan(tas)).sum())
    if out["tas_hours"] >= MIN_HOURS:
        md = monthly_dtr(tas, days, months)
        out["dtr_monthly"] = [None if np.isnan(x) else round(float(x), 3) for x in md]
    # climate table rows (calendar months)
    tab = []
    for k in range(12):
        s = months == k
        t = tas[s]
        p = pr[s]
        pv = p[~np.isnan(p)]
        tab.append({"tas_C": _r(np.nanmean(t)) if (~np.isnan(t)).sum() > 100 else None,
                    "precip_mm_month": _r(pv.mean() * 24 * _days_in(k)) if pv.size > 0.3 * s.sum() and s.sum() else None,
                    "wet_hour_share": _r((pv >= WET).mean(), 4) if pv.size > 0.3 * s.sum() and s.sum() else None,
                    "wind_mean": _r(np.nanmean(wnd[s])) if (~np.isnan(wnd[s])).sum() > 100 else None})
    out["table"] = tab
    return out


def _days_in(k):
    return (31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)[k]


def _r(x, n=2):
    return None if x is None or not np.isfinite(x) else round(float(x), n)


# ---------------------------------------------------------------- model
def model_series(run):
    """{name: {field: hourly series}} after the climatology start, with times, months and local days."""
    run = pathlib.Path(run)
    st = run / "stations"
    meta = json.loads((run / "meta.json").read_text())
    info = json.loads((st / "stations.json").read_text())
    have = set(info.get("fields") or [])
    miss = [f for f in NEEDED if f not in have]
    if miss:
        raise SystemExit(f"{run}: the stations lack {', '.join(miss)} (question 119 asks for them); step 9 not run")
    t = np.load(st / "time.npy").astype(float)
    start = float((meta.get("config") or {}).get("climatology", {}).get("start") or 0.0)
    sel = (t >= start) & (t > 0)
    year = float((meta.get("calendar") or {}).get("year", 365.25 * 86400.0))
    names = [s["name"] for s in info["stations"]]
    data = {f: np.load(st / f"{f}.npy")[sel].astype(float) for f in NEEDED}
    tt = t[sel]
    out = {}
    for j, s in enumerate(info["stations"]):
        r = {f: (data[f][:, j] if data[f].ndim == 2 else data[f][:, j, -1]) for f in NEEDED}
        r["hours"] = tt / 3600.0
        r["month"] = np.minimum(((tt / year) % 1.0 * 12).astype(int), 11)
        r["lon"] = s["lon"]
        out[s["name"]] = r
    return out, {"start_s": start, "hours": int(sel.sum()), "stations": names, "year_s": year}


def predictors(r):
    R = np.maximum(r["precip"], 0.0) * 3600.0
    with np.errstate(divide="ignore", invalid="ignore"):
        c = np.where(r["precip"] > 0, np.clip(r["precip_conv"] / np.where(r["precip"] > 0, r["precip"], 1.0), 0, 1), 0.0)
    return (R, c, r["cape"], r["pw"], r["sfcwind"])


def model_dtr(r):
    days = local_days(r["hours"], r["lon"])
    # the month of a local day: the month of its first hour
    return monthly_dtr(r["tas"] - 273.15, days, r["month"])


def height_terms(run, match, log=print):
    """{name: (z_station, z_model, [Γ per month])} from `toyclim lapse` (question 197), and a note; ({}, reason)
    where the run has no lapse rate."""
    import tempfile
    try:
        with tempfile.TemporaryDirectory() as tmp:
            info = lapse_rate.rust_lapse(run, tmp)
    except (lapse_rate.MissingField, ValueError, lapse_rate.RustLapseUnavailable) as e:
        log(f"no height correction: {e}")
        return {}, f"not available: {e}"
    at = {s["name"]: s for s in info["stations"]}
    out = {}
    for s in match:
        if s["name"] in at and s.get("isd_elev_m") is not None:
            a = at[s["name"]]
            out[s["name"]] = (float(s["isd_elev_m"]), float(a["z_model_m"]), [float(g) for g in a["gamma_K_per_m"]])
    return out, info["note"]


def model_table(r, theta, height=None):
    tab = []
    pred = predictors(r)
    for k in range(12):
        s = r["month"] == k
        if not s.any():
            tab.append({})
            continue
        sub = tuple(x[s] for x in pred)
        tas_c = np.mean(r["tas"][s]) - 273.15
        st = {} if height is None else {
            "tas_C_station": _r(lapse_rate.t_at(tas_c, height[1], height[0], height[2][k]))}
        tab.append({**st, "tas_C": _r(tas_c), "precip_mm_month": _r(np.mean(sub[0]) * 24 * _days_in(k)),
                    "wet_hour_share": _r(rain_exceed(theta, WET, *sub), 4), "wind_mean": _r(np.mean(r["sfcwind"][s])),
                    "convective_share": _r(np.sum(sub[0] * sub[1]) / max(np.sum(sub[0]), 1e-12), 3)})
    return tab


# ---------------------------------------------------------------- the step
def run_step9(run, out, isd_dir, log=print):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    isd = json.loads((pathlib.Path(isd_dir) / "isd.json").read_text())
    match = isd_stations.read_match()
    model, minfo = model_series(run)
    missing = [s["name"] for s in match if s["name"] not in model]
    if missing:
        raise SystemExit(f"{run}: stations missing from the run: {', '.join(missing)}; step 9 not run")
    obs = {}
    for s in match:
        f = pathlib.Path(isd_dir) / f"{s['name']}.npz"
        obs[s["name"]] = obs_stats(f, s["lon"], isd["hour0_utc"]) if f.exists() else {"table": [{}] * 12}
    fit = [s for s in match if s["half"] == "fit"]
    score = [s for s in match if s["half"] == "score"]
    # ---- fit (fit half only)
    rain_items = [(predictors(model[s["name"]]), obs[s["name"]]) for s in fit if "wet" in obs[s["name"]]]
    wind_items = [((model[s["name"]]["sfcwind"], model[s["name"]]["gust"]), obs[s["name"]]["wind95"])
                  for s in fit if "wind95" in obs[s["name"]]]
    theta, lr = fit_rain(rain_items)
    phi, lw = fit_wind(wind_items)
    log(f"fit: rain on {len(rain_items)} stations (loss {lr:.3f}), wind on {len(wind_items)} (loss {lw:.3f})")
    log("  theta " + " ".join(f"{x:.3f}" for x in theta) + "   phi " + " ".join(f"{x:.3f}" for x in phi))
    # ---- statistics at every station (the score half only after the fit)
    rows = {}
    for s in match:
        n = s["name"]
        r, o = model[n], obs[n]
        pred = predictors(r)
        m = rain_stats(theta, pred)
        raw = {"wet": float(np.mean(pred[0] >= WET)), "p2": float(np.mean(pred[0] >= 2.0)),
               "p20": float(np.mean(pred[0] >= 20.0))}
        mw = wind_quantile(phi, r["sfcwind"], r["gust"])
        md = model_dtr(r)
        row = {"half": s["half"], "koppen": s["koppen"], "isd": s.get("isd"), "model": {**m, "wind95": mw},
               "model_cell": {**raw, "wind95": float(np.percentile(r["sfcwind"], 95))},
               "obs": {k: o.get(k) for k in ("wet_raw", "p2_raw", "p20_raw", "wind95", "precip_hours", "wind_hours",
                                             "n_wet", "n_p2", "n_p20")},
               "dtr_model": [_r(x, 3) for x in md], "dtr_obs": o.get("dtr_monthly")}
        rows[n] = row
        ok = {}
        for k in ("wet", "p2", "p20"):
            ob = o.get(f"{k}_raw")
            mm = max(m[k], 1e-12)  # a model share of 0 is not within any factor
            ok[k] = None if ob is None else bool(max(mm, ob) / min(mm, ob) <= TOL[k])
        ok["wind95"] = None if o.get("wind95") is None else bool(abs(mw / o["wind95"] - 1.0) <= 0.30)
        # a month counts only with an observed monthly DTR; a station with enough hours but no month of >= 10 days
        # with >= 20 hourly values (e.g. 3-hourly reports) has no DTR record (fixed 2026-12-20: it was scored False)
        obs_m = [b for b in (o.get("dtr_monthly") or []) if b is not None]
        if obs_m:
            an = [(a, b) for a, b in zip(md, o["dtr_monthly"]) if b is not None and np.isfinite(a)]
            diffs = [abs(a - b) for a, b in an]
            ok["dtr"] = bool(diffs) and bool(max(diffs) <= TOL["dtr_K"])
            row["dtr_max_abs_diff_K"] = _r(max(diffs), 2) if diffs else None
            row["dtr_annual_model_obs"] = ([_r(np.mean([a for a, _ in an]), 2), _r(np.mean([b for _, b in an]), 2)]
                                           if an else None)
        else:
            ok["dtr"] = None
        row["rows"] = {"wet_hours": ok["wet"],
                       "p_ge_2_and_20": None if ok["p2"] is None or ok["p20"] is None else ok["p2"] and ok["p20"],
                       "wind95": ok["wind95"], "dtr": ok["dtr"]}
        row["all_four"] = all(v is True for v in row["rows"].values())
    # ---- the score, held-out half
    def share(half, key):
        st = [rows[s["name"]] for s in match if s["half"] == half]
        if key == "all":
            v = [r["all_four"] for r in st]
        else:
            v = [r["rows"][key] is True for r in st]
        scorable = [r for r in st if key == "all" or r["rows"][key] is not None]
        return {"met": int(sum(v)), "stations": len(st), "scorable": len(scorable), "share": round(sum(v) / len(st), 3)}
    summary = {h: {k: share(h, k) for k in ("wet_hours", "p_ge_2_and_20", "wind95", "dtr", "all")}
               for h in ("score", "fit")}
    verdict = {k: bool(summary["score"][k]["share"] >= SHARE) for k in summary["score"]}
    rec = {"label": LABEL, "run": str(run), "model": minfo, "observations": {k: isd[k] for k in
           ("source", "url", "licence", "years", "accessed")},
           "definitions": {"wet_hour_mm": WET, "thresholds_mm_h": THRESH, "tolerances": TOL, "share": SHARE,
                           "min_hours": MIN_HOURS, "dtr": "strict: every month with observations within 3 K"},
           "generator": {"rain_theta": [float(x) for x in theta], "rain_loss": float(lr),
                         "rain_names": ["a0", "a1 conv", "a2 ln(1+CAPE/1000)", "a3 ln(pw/25)", "a4 ln(U/5)", "b0", "b1 conv"],
                         "wind_phi": [float(x) for x in phi], "wind_loss": float(lw), "wind_names": ["m0", "d0", "d1"],
                         "fit_stations": [s["name"] for s in fit], "fit_rain_stations": len(rain_items),
                         "fit_wind_stations": len(wind_items)},
           "stations": rows, "summary": summary,
           "verdict_held_out": {k: ("MET" if v else "NOT MET") for k, v in verdict.items()}}
    hgt, hnote = height_terms(run, match, log)
    rec["height"] = {"note": "tables only: tas_C_model_at_station_height = t - Γ (z_station - z_model); " + hnote,
                     "stations": {n: {"z_station_m": v[0], "z_model_m": _r(v[1], 1)} for n, v in hgt.items()}}
    (out / "step9.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False))
    tables(out, match, model, obs, theta, hgt)
    figures(out, rec, match, model, obs, theta)
    for h in ("score", "fit"):
        log(f"{'held-out' if h == 'score' else 'fit (in-sample)'}: " + ", ".join(
            f"{k} {v['met']}/{v['stations']}" for k, v in summary[h].items()))
    return rec


def tables(out, match, model, obs, theta, height=None):
    tdir = out / "tables"
    tdir.mkdir(exist_ok=True)
    mon = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    for s in match:
        h = (height or {}).get(s["name"])
        mt = model_table(model[s["name"]], theta, h)
        ot = obs[s["name"]]["table"]
        hline = ("# tas_C_model_at_station_height: t - Γ (z_station - z_model), the model's Γ of the month (toyclim lapse); "
                 f"station {h[0]:.1f} m (ISD), model surface {h[1]:.1f} m" if h else
                 "# tas_C_model_at_station_height: not available (no station height or no model lapse rate)")
        lines = [f"# {s['name']} ({s['koppen']}, {s['half']} half); model: {LABEL}; observations: NOAA ISD "
                 f"{s.get('isd')} 2011-2020", hline,
                 "month,tas_C_model,tas_C_obs,precip_mm_model,precip_mm_obs,wet_hour_share_model,wet_hour_share_obs,"
                 "wind_mean_model,wind_mean_obs,convective_share_model,tas_C_model_at_station_height"]
        for k in range(12):
            a, b = mt[k], ot[k] if k < len(ot) else {}
            f = lambda d, key: "" if d.get(key) is None else str(d[key])  # noqa: E731
            lines.append(",".join([mon[k], f(a, "tas_C"), f(b, "tas_C"), f(a, "precip_mm_month"),
                                   f(b, "precip_mm_month"), f(a, "wet_hour_share"), f(b, "wet_hour_share"),
                                   f(a, "wind_mean"), f(b, "wind_mean"), f(a, "convective_share"),
                                   f(a, "tas_C_station")]))
        (tdir / f"{s['name']}.csv").write_text("\n".join(lines) + "\n")


def figures(out, rec, match, model, obs, theta):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    st = rec["stations"]
    fig, ax = plt.subplots(1, 5, figsize=(22, 4.6))
    panels = [("wet", "wet-hour frequency", 1.5), ("p2", "P(≥ 2 mm/h)", 3.0), ("p20", "P(≥ 20 mm/h)", 3.0),
              ("wind95", "95th pct 10 m wind [m/s]", 1.3)]
    for a, (k, title, tol) in zip(ax, panels):
        ok_ = "wind95" if k == "wind95" else f"{k}_raw"
        xs = [v["obs"].get(ok_) for v in st.values()]
        lo = min(x for x in xs if x) * 0.3 if any(xs) else 1e-4
        hi = max(x for x in xs if x) * 3 if any(xs) else 1
        for n, v in st.items():
            o = v["obs"].get(ok_)
            if o is None:
                continue
            col = "tab:red" if v["half"] == "score" else "0.6"
            a.scatter(o, v["model"][k], c=col, s=22, zorder=3)
            a.scatter(o, v["model_cell"][k], facecolors="none", edgecolors=col, s=14, zorder=2, lw=0.7)
            if v["half"] == "score":
                a.annotate(n, (o, v["model"][k]), fontsize=6)
        g = np.geomspace(lo, hi, 10)
        if k == "wind95":
            a.fill_between(g, g * 0.7, g * 1.3, color="tab:green", alpha=0.12)
        else:
            a.fill_between(g, g / tol, g * tol, color="tab:green", alpha=0.12)
            a.set_xscale("log")
            a.set_yscale("log")
        a.plot(g, g, "k-", lw=0.6)
        a.set_xlim(lo, hi)
        a.set_ylim(lo, hi)
        a.set_xlabel("observed (ISD 2011-2020)")
        a.set_ylabel("generator (filled) / model cell (open)")
        a.set_title(title, fontsize=10)
    a = ax[4]
    for n, v in st.items():
        if v.get("dtr_annual_model_obs") and None not in v["dtr_annual_model_obs"]:
            col = "tab:red" if v["half"] == "score" else "0.6"
            mo, ob = v["dtr_annual_model_obs"]
            a.scatter(ob, mo, c=col, s=22)
            if v["half"] == "score":
                a.annotate(f"{n} ({v['dtr_max_abs_diff_K']})", (ob, mo), fontsize=6)
    g = np.array([0, 25])
    a.fill_between(g, g - 3, g + 3, color="tab:green", alpha=0.12)
    a.plot(g, g, "k-", lw=0.6)
    a.set_xlim(0, 25)
    a.set_ylim(0, 25)
    a.set_xlabel("observed annual mean of monthly DTR [K]")
    a.set_ylabel("model [K] (label: worst month |diff|)")
    a.set_title("diurnal range (row: every month within 3 K)", fontsize=10)
    sm = rec["summary"]["score"]
    fig.suptitle("P8 step 9, held-out stations (red; grey: fit half). Held-out met: " + ", ".join(
        f"{k} {v['met']}/{v['stations']}" for k, v in sm.items()) + f"\n{LABEL}", fontsize=10)
    fig.tight_layout()
    fig.savefig(out / "step9_scores.png", dpi=110)
    plt.close(fig)
    # climate tables: monthly T and P, model vs observed, every station
    n = len(match)
    cols = 6
    fig, axs = plt.subplots((n + cols - 1) // cols, cols, figsize=(20, 3.0 * ((n + cols - 1) // cols)))
    for a, s in zip(axs.flat, match):
        mt = model_table(model[s["name"]], theta)
        ot = obs[s["name"]]["table"]
        x = np.arange(12)
        a2 = a.twinx()
        pm = [d.get("precip_mm_month") or np.nan for d in mt]
        po = [d.get("precip_mm_month") if d.get("precip_mm_month") is not None else np.nan for d in ot]
        a2.bar(x - 0.2, pm, 0.4, color="tab:blue", alpha=0.5)
        a2.bar(x + 0.2, po, 0.4, color="tab:cyan", alpha=0.5)
        a.plot(x, [d.get("tas_C") if d.get("tas_C") is not None else np.nan for d in mt], "r-")
        a.plot(x, [d.get("tas_C") if d.get("tas_C") is not None else np.nan for d in ot], "k--")
        a.set_title(f"{s['name']} {s['koppen']} ({s['half']})", fontsize=8)
        a.tick_params(labelsize=6)
        a2.tick_params(labelsize=6)
    for a in list(axs.flat)[n:]:
        a.axis("off")
    fig.suptitle("Climate tables: 2 m temperature (red model cell, black dashed ISD) [°C]; precipitation per month "
                 "(blue model cell, cyan ISD 1-hour amounts where recorded) [mm]", fontsize=10)
    fig.tight_layout()
    fig.savefig(out / "step9_tables.png", dpi=90)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--out", default=None)
    ap.add_argument("--isd", default=str(ROOT / "out/isd"))
    a = ap.parse_args(argv)
    out = a.out or str(ROOT / "out/step9" / pathlib.Path(a.run).name)
    run_step9(a.run, out, a.isd)
    return 0


if __name__ == "__main__":
    sys.exit(main())
