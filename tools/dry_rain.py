#!/usr/bin/env python3
"""Where in the water cycle the model Earth's excess rain over dry land arises (docs/progress.md, entry "2026-12-22 — Why
the model Earth rains too much over dry land"; the plan and the decision rules there were committed before any result).

    python tools/dry_rain.py fetch                 # public reference data into out/dry_rain/ref (about 1.5 GB)
    python tools/dry_rain.py measure RUN --start RUN0   # every number, printed, and out/dry_rain/dry_rain.json
    python tools/dry_rain.py figures               # two figures from that JSON

The run folder is only read. RUN needs monthly climatology maps, the hourly weather stream (precip, precip_conv, uas, u850,
u250, vas, v850, v250) and snapshots of q, rh, t, v, ps on model levels.

Reference data (public, no account):
- GPCP v2.3 monthly, long-term means 1991-2020 (Adler et al. 2018, Atmosphere 9, 138), on the model grid as
  `reference/derived/t42/pr.npy`; an observation (gauges and satellites);
- GPCP daily v1.3, 1°, 2015-2016 (NOAA NCEI; Huffman et al. 2001, J. Hydrometeor. 2, 36-50);
- ERA5 from WeatherBench 2 (Hersbach et al. 2020; Rasp et al. 2024): the 1990-2019 climatology at 1.5° (rain, evaporation,
  moisture divergence, column water, vapour transport) and the 6-hourly series 2015-2016 at 128 x 64. A reanalysis: its
  rain and evaporation come from a model.

Terms [mm = kg m-2]: P rain, E evaporation, W column water, C = P - E + dW/dt moisture convergence (the remainder).
Self-test: tools/test_dry_rain.py.
"""
import argparse
import datetime
import glob
import json
import os
import pathlib
import subprocess
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import numpy as np  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "dry_rain"
REF = OUT / "ref"
DATA = pathlib.Path(os.environ.get("TOYCLIM_DATA", "/home/blue-whale/Projects/ToyClimateModel"))
G, LV, YEAR, A = 9.80665, 2.5e6, 365.25, 6.37122e6
MLEN = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
# (name, lat south, lat north, lon west, lon east) [degrees], fixed before any model rain was looked at
BOXES = [("Sahara", 18, 30, -10, 30), ("Arabia", 18, 28, 42, 55), ("central Asia", 36, 48, 52, 80),
         ("Australia", -30, -20, 120, 140), ("SW US", 30, 40, -120, -105), ("southern Africa", -30, -18, 14, 28)]
WB2 = "https://storage.googleapis.com/weatherbench2/datasets"
CLIM = f"{WB2}/era5-hourly-climatology/1990-2019_6h_240x121_equiangular_with_poles_conservative.zarr"
SERIES = f"{WB2}/era5/1959-2022-6h-128x64_equiangular_with_poles_conservative.zarr"
GPCPD = "https://www.ncei.noaa.gov/data/global-precipitation-climatology-project-gpcp-daily/access"
CVARS = ["mean_surface_latent_heat_flux", "total_precipitation_24hr", "total_column_water_vapour"]
SVARS = ["total_precipitation_24hr", "total_column_water_vapour"]
PVARS = {"omega": "vertical_velocity", "q": "specific_humidity", "t": "temperature", "u": "u_component_of_wind",
         "v": "v_component_of_wind"}  # on 13 pressure levels, 2015, 00 UTC
LEVELS = np.array([50, 100, 150, 200, 250, 300, 400, 500, 600, 700, 850, 925, 1000.0])


# ---- pure functions (tested) ------------------------------------------------------------------------------------------
def grid(nlat=64, nlon=128):
    x, w = np.polynomial.legendre.leggauss(nlat)
    return np.degrees(np.arcsin(x[::-1])), np.arange(nlon) * 360.0 / nlon, w[::-1][:, None] * np.ones(nlon)


def regions(p_year, land, lat, lon):
    """Masks from the observed annual rain [mm/yr], the land fraction and the boxes; never from the model's rain."""
    la, lo = np.meshgrid(lat, (lon + 180) % 360 - 180, indexing="ij")
    ld, low = land >= 0.5, abs(la) < 60
    driest, dry = ld & (p_year < 250), ld & (p_year >= 250) & (p_year < 500)
    m = {"driest": driest, "driest <60°": driest & low, "dry": dry, "dry <60°": dry & low, "rest": ld & (p_year >= 500)}
    for n, s, no, w, e in BOXES:
        m[n] = ld & (la >= s) & (la <= no) & (lo >= w) & (lo <= e)
    return m


def storage_change(w_month):
    """dW/dt per month [per month length] by centred differences of cyclic monthly means [12, ...]."""
    d = (np.roll(w_month, -1, 0) - np.roll(w_month, 1, 0))
    span = 0.5 * np.roll(MLEN, -1) + MLEN + 0.5 * np.roll(MLEN, 1)
    return d * (MLEN / span).reshape((12,) + (1,) * (w_month.ndim - 1))


def fit_levels(z, zp, fp):
    """Linear interpolation of fp(zp) to z along axis 0, constant beyond the ends; zp ascending, [n, ...]."""
    out = np.empty(z.shape)
    out[:] = np.where(z <= zp[0], fp[0], fp[-1])
    for i in range(len(zp) - 1):
        s = (z > zp[i]) & (z <= zp[i + 1])
        t = (z - zp[i]) / np.where(zp[i + 1] > zp[i], zp[i + 1] - zp[i], 1.0)
        out = np.where(s, fp[i] + t * (fp[i + 1] - fp[i]), out)
    return out


def qsat(t, p):
    """Mixed-phase saturation of the IFS (Cy41r2 Part IV, eqs. 7.4-7.6, 7.90), the rule of the model's gate Earth."""
    e = lambda a3, a4: 611.21 * np.exp(a3 * (t - 273.16) / (t - a4))  # noqa: E731
    al = np.clip((t - 250.16) / 23.0, 0, 1) ** 2
    es = np.minimum(al * e(17.502, 32.19) + (1 - al) * e(22.587, -0.7), 0.5 * p)
    eps = 287.04 / 461.5
    return eps * es / (p - (1 - eps) * es)


def standardise(share_a, rate_b, rate_a):
    """Rain with a's distribution over the bins and b's rate in each bin (a's rate where b never visits the bin)."""
    return float(np.nansum(share_a * np.where(np.isfinite(rate_b), rate_b, rate_a)))


def recycling(evap, inflow):
    """Brubaker et al. (1993) share of a region's rain that comes from its own evaporation: both in the same units."""
    return evap / (evap + 2.0 * inflow)


def rain_evaporation(rh, qs, dp, rain, ke, dt=900.0, base_rh=0.8):
    """Share of the rain flux [kg m-2 s-1] at the cloud base that would evaporate below it, offline: E = ke (1 - RH) F^1/2
    [s-1] (Sundqvist 1988 as in CAM 3.0, NCAR/TN-464, eqs. 4.103 and 4.139, no cloud overlap). The base is the lowest
    level with RH >= base_rh (an assumption). Levels top to bottom on axis 0. Bounded by the flux and by saturation in
    one step dt. No feedback of the added vapour: an estimate of the size, not a run. Columns without a base: NaN."""
    n = rh.shape[0]
    idx = np.where(rh >= base_rh, np.arange(n).reshape((n,) + (1,) * (rh.ndim - 1)), -1).max(0)
    f = rain.astype(float).copy()
    for k in range(n):
        e = ke * np.clip(1 - rh[k], 0, None) * np.sqrt(f)
        e = np.minimum(e, np.clip(1 - rh[k], 0, None) * qs[k] / dt) * dp[k] / G
        f = np.where(k > idx, np.maximum(f - e, 0.0), f)
    return np.where((idx >= 0) & (rain > 0), 1 - f / np.where(rain > 0, rain, 1), np.nan)


def wet_stats(daily, w):
    """daily [day, cell] mm/day, weights [cell]: share of days >= 1 mm, rain per wet day, share of rain in 1-10 mm days,
    share of days with 0.1-1 mm."""
    daily = daily[np.isfinite(daily).all(1)]  # whole days only (GPCP daily has gaps poleward of 60° and on 9 days)
    ww = w / w.sum()
    wet = daily >= 1.0
    f = float((wet.mean(0) * ww).sum())
    tot = (daily.mean(0) * ww).sum()
    return {"days": len(daily), "wet_days": f, "mm_per_wet_day": float(((daily * wet).mean(0) * ww).sum() / f),
            "share_1_10": float(((daily * (wet & (daily < 10))).mean(0) * ww).sum() / tot),
            "trace_days": float((((daily >= 0.1) & ~wet).mean(0) * ww).sum()), "mm_day": float(tot)}


# ---- reference data ---------------------------------------------------------------------------------------------------
def fetch():
    jobs = [(f"{CLIM}/{v}/0.{i}.0.0", REF / f"clim/{v}.{i}") for v in CVARS for i in range(13)]
    d0 = datetime.date(1959, 1, 1)
    c0, c1 = ((datetime.date(y, 1, 1) - d0).days * 4 // 40 for y in (2015, 2017))
    jobs += [(f"{SERIES}/{v}/{c}.0.0", REF / f"ts/{v}.{c}") for v in SVARS for c in range(c0, c1 + 1)]
    for y in (2015, 2016):
        page = subprocess.run(["curl", "-sf", f"{GPCPD}/{y}/"], capture_output=True, text=True, check=True).stdout
        names = sorted({s.split('"')[0] for s in page.split('href="') if s.startswith("gpcp_")})
        jobs += [(f"{GPCPD}/{y}/{n}", REF / "gpcpd" / n) for n in names]
    for url, dest in jobs:
        if dest.exists() and dest.stat().st_size:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.name + ".part")
        subprocess.run(["curl", "-sf", "--retry", "3", "-o", tmp, url], check=True)
        tmp.rename(dest)
    n0 = (datetime.date(2015, 1, 1) - d0).days * 4
    for k, v in PVARS.items():
        dest = REF / f"era5_2015_00utc_{k}.npy"
        if dest.exists():
            continue
        parts = []
        for c in range(n0 // 40, (n0 + 1459) // 40 + 1):
            tmp = REF / "chunk.part"
            subprocess.run(["curl", "-sf", "--retry", "3", "-o", tmp, f"{SERIES}/{v}/{c}.0.0.0"], check=True)
            parts.append(chunk(tmp, (40, 13, 128, 64))[0::4])  # 1959-01-01 00 UTC is step 0, so every 4th is 00 UTC
            tmp.unlink()
        a = np.concatenate(parts)[(n0 % 40) // 4:][:365].swapaxes(2, 3)
        np.save(dest, a.astype(np.float32))
        print(dest.name, a.shape, flush=True)
    print(len(jobs), "files present")


def chunk(path, shape):
    import numcodecs
    return np.frombuffer(numcodecs.blosc.decompress(path.read_bytes()), "<f4").reshape(shape)


def bilinear(a, la, lo, lat, lon):
    """a[..., lat ascending, lon from 0] on a regular grid, to the grid (lat, lon)."""
    j = np.clip(np.searchsorted(la, lat) - 1, 0, len(la) - 2)
    tj = np.clip((lat - la[j]) / (la[j + 1] - la[j]), 0, 1)[:, None]
    x = lon / (lo[1] - lo[0])
    i = np.floor(x).astype(int)
    ti, i1, i = x - i, (i + 1) % len(lo), i % len(lo)
    s = a[..., j, :] * (1 - tj) + a[..., j + 1, :] * tj
    return s[..., i] * (1 - ti) + s[..., i1] * ti


def era5_monthly(lat, lon):
    month = np.repeat(np.arange(12), [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
    la, lo, out = np.linspace(-90, 90, 121), np.arange(240) * 1.5, {}
    for v in CVARS:
        a = np.concatenate([chunk(REF / f"clim/{v}.{i}", (4, 30, 240, 121)).mean(0) for i in range(13)])[:365]
        m = np.stack([a[month == k].mean(0) for k in range(12)]).swapaxes(1, 2)
        out[v] = bilinear(m.astype(float), la, lo, lat, lon)
    d = MLEN[:, None, None]
    r = {"P": out[CVARS[1]] * 1e3 * d, "E": -out[CVARS[0]] / LV * 86400 * d, "W": out[CVARS[2]]}
    return r | {"C": r["P"] - r["E"] + storage_change(r["W"])}


def era5_daily(lat, lon):
    """2015-2016 at the nearest 128 x 64 cell: rain of the 24 h ending 12 UTC [mm], column water at 00 UTC in its middle."""
    d0 = datetime.date(1959, 1, 1)
    s0, s1 = ((datetime.date(y, 1, 1) - d0).days * 4 for y in (2015, 2017))
    r = {}
    for v in SVARS:
        a = np.concatenate([chunk(REF / f"ts/{v}.{c}", (40, 128, 64)) for c in range(s0 // 40, s1 // 40 + 1)])
        r[v] = a[s0 - s0 // 40 * 40:][: s1 - s0]
    j = abs(np.linspace(-90, 90, 64)[:, None] - lat).argmin(0)
    pick = lambda a: a.swapaxes(1, 2)[:, j]  # noqa: E731  (both grids: lon k * 2.8125)
    return pick(r[SVARS[0]][2::4]) * 1e3, pick(r[SVARS[1]][0::4])


def gpcp_daily(lat, lon):
    import netCDF4
    x = np.concatenate([[1.0], 1 - np.cumsum(grid()[2][:, 0])])
    out = []
    for f in sorted((REF / "gpcpd").glob("*.nc")):
        with netCDF4.Dataset(f) as d:
            la, lo = np.array(d["latitude"][:]), np.array(d["longitude"][:])
            p = np.ma.filled(d["precip"][0].astype(float), np.nan)
        p[(p < 0) | (p > 1000)] = np.nan
        j = np.clip(np.searchsorted(-x, -np.sin(np.radians(la)), side="left") - 1, 0, 63)
        i = np.floor((lo % 360) / 2.8125 + 0.5).astype(int) % 128
        c = (j[:, None] * 128 + i[None]).ravel()
        cw, ok = (np.cos(np.radians(la))[:, None] * np.ones(len(lo))).ravel(), np.isfinite(p.ravel())
        out.append((np.bincount(c[ok], (cw * p.ravel())[ok], 8192) / np.bincount(c[ok], cw[ok], 8192)).reshape(64, 128))
    return np.stack(out)


# ---- the run ----------------------------------------------------------------------------------------------------------
class Run:
    def __init__(self, path):
        self.p = pathlib.Path(path)

    def monthly(self, n):
        return np.load(self.p / f"climatology/monthly_{n}.npy").astype(float)

    def hourly(self, n, sel=None):
        meta = json.loads((self.p / "weather/weather.json").read_text())
        f = next(x for x in meta["fields"] if x["name"] == n)
        for c in sorted((self.p / "weather" / n).glob("*.npy")):
            a = np.load(c, mmap_mode="r")
            yield (a if sel is None else a[:, sel]).astype(np.float32) / f["scale"] + f["offset"]

    def snaps(self, n):
        return [pathlib.Path(f) for f in sorted(glob.glob(str(self.p / f"fields/{n}_[0-9]*.npy")))]


def measure(run_path, start=None):
    r = Run(run_path)
    lat, lon, w = grid()
    obs = np.load(DATA / "reference/derived/t42/pr.npy").astype(float) * MLEN[:, None, None]
    land = np.load(DATA / "reference/derived/t42/land.npy")
    reg = regions(obs.sum(0), land, lat, lon)
    glob_ = np.ones_like(land, bool)
    mean = lambda a, m: (a[..., m] * w[m]).sum(-1) / w[m].sum()  # noqa: E731
    res = {"run": str(run_path), "regions": {}}
    sec = MLEN[:, None, None] * 86400
    # 1-3: the monthly budgets
    M = {k: r.monthly(v) * sec for k, v in (("P", "precip"), ("Pc", "precip_conv"), ("Pl", "precip_ls"), ("E", "evap"),
                                            ("R", "mrro"), ("low_bl", "qlow_bl"), ("low_conv", "qlow_conv"),
                                            ("low_ls", "qlow_ls"))}
    M |= {k: r.monthly(v) for k, v in (("W", "pw"), ("huss", "huss"), ("rh_low", "rh_low"), ("mrso", "mrso"),
                                       ("cape", "cape"), ("conv_active", "conv_active"),
                                       ("conv_skipped", "conv_skipped"), ("tas", "tas"))}
    M["dW"] = storage_change(M["W"])
    M["C"] = M["P"] - M["E"] + M["dW"]
    e5 = era5_monthly(lat, lon)
    hours = np.concatenate([np.load(f) for f in sorted((r.p / "weather/time").glob("*.npy"))])
    ndays = int(round((hours[-1] - hours[0]) / 86400))
    p_day = np.concatenate([a for a in _daily(r, "precip")])[:ndays]
    gd, (ep, ew) = gpcp_daily(lat, lon), era5_daily(lat, lon)
    sn = snapshots(r, hours, lat, lon)
    e15 = era5_2015(lat, r.monthly("ps").mean(0))
    j15 = np.arange(365)
    hod = by_local_hour(r, hours)
    hourly = sum(a.sum(0, dtype=float) for a in r.hourly("precip")) / len(hours) * YEAR * 86400
    dstore = stored(r.p) - stored(pathlib.Path(start)) if start else np.full((64, 128), np.nan)
    evaporates = float(np.abs(M["P"] - M["Pc"] - M["Pl"]).max()) > 1e-3 * float(M["P"].max())
    for n, m in {"global": glob_, **reg}.items():
        d = {"cells": int(m.sum()), "gpcp": mean(obs, m).tolist()}
        d |= {k: mean(v, m).tolist() for k, v in M.items()}
        d["era5"] = {k: mean(v, m).tolist() for k, v in e5.items()}
        inl = m & (land >= 0.99)  # without the sea part of coastal cells, whose evaporation is the sea's
        if inl.any():
            d["inland"] = {"cells": int(inl.sum()), "gpcp": float(mean(obs, inl).sum())}
            d["inland"] |= {k: mean(M[k], inl).tolist() for k in ("P", "Pc", "E", "C", "R", "dW")}
            d["inland"]["P_hourly"], d["inland"]["dS"] = float(mean(hourly, inl)), float(mean(dstore, inl))
            d["inland"]["era5_P"], d["inland"]["era5_E"] = (float(mean(e5[k], inl).sum()) for k in ("P", "E"))
        # the last probe sits after the evaporation of falling rain: with that scheme on the difference is not what formed there
        d["ls_formed_low"] = float("nan") if evaporates else float(-(mean(M["low_ls"], m) - mean(M["low_conv"], m)).sum() / mean(M["Pl"], m).sum())
        d["rain_days"] = {"model": wet_stats(p_day[:, m], w[m]), "gpcp_daily": wet_stats(gd[:, m], w[m]),
                          "era5": wet_stats(ep[:, m], w[m])}
        d["local_hour"] = {k: (v[:, m] * w[m]).sum(1) / w[m].sum() for k, v in hod.items()}
        d["local_hour"] = {k: v.tolist() for k, v in d["local_hour"].items()}
        ww = np.broadcast_to(w, sn["p24"].shape)
        d["evaporated"] = {}
        for k in ("ev_1e-5_0.7", "ev_1e-5_0.8", "ev_1e-5_0.9", "ev_0.2e-5_0.8"):
            ok = np.isfinite(sn[k]) & m
            d["evaporated"][k] = float((sn[k] * sn["p_now"] * ww)[ok].sum() / (sn["p_now"] * ww)[ok].sum())
        ok = np.isfinite(sn["base"]) & m & (sn["p_now"] * 86400 > 1)
        d["rain_base_hpa"] = float(np.median(sn["base"][ok]) / 100) if ok.any() else None
        d["rh_below_base"] = float(np.average(sn["rh_sub"][ok], weights=(ww * sn["p_now"])[ok])) if ok.any() else None
        edges = np.array([0, 5, 10, 15, 20, 25, 30, 40, 80.0])
        d["by_w"] = both(sn["w"][:, m], ew[:, m], edges, sn["p24"][:, m], ep[:, m], w[m])
        es, eo = np.array([0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 9]), np.array([-9, -0.2, -0.1, -0.05, 0, 0.05, 0.1, 9])
        d["by_sat"] = both(sn["sat"][:, m], e15["sat"][:, m], es, sn["p24"][:, m], ep[j15][:, m], w[m])
        d["by_omega"] = both(sn["om700"][:, m], e15["om700"][:, m], eo, sn["p24"][:, m], ep[j15][:, m], w[m])
        ns = len(es) - 1
        joint = lambda x: (np.clip(np.digitize(x["om700"][:, m], eo) - 1, 0, len(eo) - 2) * ns  # noqa: E731
                           + np.clip(np.digitize(x["sat"][:, m], es) - 1, 0, ns - 1)) + 0.5
        d["by_both"] = both(joint(sn), joint(e15), np.arange(ns * (len(eo) - 1) + 1.0), sn["p24"][:, m], ep[j15][:, m], w[m])
        d["state"] = {k: [float(mean(x[k].mean(0), m)) for x in (sn, e15)] for k in ("sat", "om700", "om500")}
        # the state on days without rain (< 0.1 mm in the 24 h around): not made by the rain event itself
        d["dry_days"] = {}
        for k, x, p in (("model", sn, sn["p24"]), ("era5", e15, ep[j15])):
            ok = (p < 0.1)[:, m] * w[m]
            d["dry_days"][k] = {"share": float(ok.sum() / (w[m].sum() * len(p)))} | {
                v: float((x[v][:, m] * ok).sum() / ok.sum()) for v in ("sat", "wq", "wqs")}
        d["state"]["ascent_share"] = [float(mean((x["om700"] < -0.1).mean(0), m)) for x in (sn, e15)]
        res["regions"][n] = d
    res["profiles"] = profiles(sn, e15, reg, w, r.monthly("ps").mean(0))
    res["inflow"] = inflow(sn, e15, e5, M, lat, lon, land)
    res["years"] = other_years(reg, mean)
    (OUT / "dry_rain.json").write_text(json.dumps(res, indent=1, default=float))
    report(res)


def stored(path):
    """Bucket water and land snow at the end of a run [kg m-2]."""
    return sum(np.load(path / f"restart/grid_{n}.npy").reshape(64, 128) for n in ("bucket", "snow"))


def _daily(r, n):
    """Daily means [mm/day] from 24 hourly samples (days counted from the first sample)."""
    rest = np.empty((0, 64, 128), np.float32)
    for a in r.hourly(n):
        a = np.concatenate([rest, a])
        k = len(a) // 24
        yield a[: k * 24].reshape(k, 24, 64, 128).mean(1) * 86400
        rest = a[k * 24:]


def by_local_hour(r, hours):
    s = {k: np.zeros((24, 64, 128)) for k in ("P", "Pc")}
    n, i0 = np.zeros((24, 128)), 0
    for a, b in zip(r.hourly("precip"), r.hourly("precip_conv")):
        ut = np.round(hours[i0: i0 + len(a)] / 3600).astype(int) % 24
        i0 += len(a)
        for h in range(24):
            q = ut == h
            sa, sb = a[q].sum(0), b[q].sum(0)
            loc = (h + np.round(np.arange(128) * 24 / 128).astype(int)) % 24  # solar time: 0° is noon at 12 UT
            s["P"][loc, :, np.arange(128)] += sa.T
            s["Pc"][loc, :, np.arange(128)] += sb.T
            n[loc, np.arange(128)] += q.sum()
    return {k: v / n[:, None, :] * 86400 for k, v in s.items()}


def snapshots(r, hours, lat, lon):
    """Per snapshot: column water, 24-hour rain centred on it, vapour transport (v as saved; u from the hourly winds at
    10 m, 850 and 250 hPa, linear in p), the same rebuild of v as its check, offline rain evaporation."""
    meta = json.loads((r.p / "meta.json").read_text())
    sh = np.array(meta["config"]["sigma_half"])
    sig, ds = 0.5 * (sh[1:] + sh[:-1]), np.diff(sh)
    dt = meta["config"]["dt"]
    files = r.snaps("q")
    steps = np.array([int(f.stem.split("_")[1]) for f in files])
    ih = np.array([abs(hours - s * dt).argmin() for s in steps])
    hp = np.concatenate(list(r.hourly("precip")))
    c = {k: np.concatenate(list(r.hourly(k)))[ih] for k in ("uas", "u850", "u250", "vas", "v850", "v250")}
    o = {k: [] for k in ("wq", "wqs", "w", "p24", "p_now", "qu", "qv", "qv_fit", "base", "rh_sub", "sat", "om700", "om500",
                         "ev_1e-5_0.7", "ev_1e-5_0.8", "ev_1e-5_0.9", "ev_0.2e-5_0.8")}
    sat_m = sat_weights(r.monthly("ps").mean(0))
    o["lev"] = {k: np.zeros((13, 64, 128)) for k in ("q", "t", "rh")}
    for n, s in enumerate(steps):
        q, rh, t, v, om, ps = (np.load(r.p / f"fields/{k}_{s:06d}.npy").astype(float)
                               for k in ("q", "rh", "t", "v", "omega", "ps"))
        p, dp = sig[:, None, None] * ps, ds[:, None, None] * ps
        q = np.clip(q, 0, None)
        lv = np.broadcast_to(LEVELS[:, None, None] * 100, (13, 64, 128))
        ql, tl, ol = (fit_levels(lv, p, a) for a in (q, t, om))
        for k, a in (("q", ql), ("t", tl), ("rh", ql / qsat(tl, lv))):
            o["lev"][k] += a / len(steps)
        for k, a in zip(("sat", "wq", "wqs"), saturation_fraction(ql, tl, sat_m)):
            o[k].append(a)
        o["om700"].append(ol[9])
        o["om500"].append(ol[7])
        sfc = np.maximum(ps, 85100.0)
        zp = np.stack([np.full_like(ps, 25000.0), np.full_like(ps, 85000.0), sfc])
        u = fit_levels(p, zp, np.stack([c["u250"][n], c["u850"][n], c["uas"][n]]))
        vf = fit_levels(p, zp, np.stack([c["v250"][n], c["v850"][n], c["vas"][n]]))
        x = {k: (q * a * dp / G).sum(0) for k, a in (("qu", u), ("qv", v), ("qv_fit", vf))}
        for k, a in x.items():
            o[k].append(a)
        o["w"].append((q * dp / G).sum(0))
        a, b = max(ih[n] - 11, 0), ih[n] + 13
        o["p24"].append(hp[a:b].mean(0) * 86400)
        o["p_now"].append(hp[ih[n]])
        qs, now = qsat(t, p), hp[ih[n]]
        for ke, base in ((1e-5, 0.7), (1e-5, 0.8), (1e-5, 0.9), (0.2e-5, 0.8)):
            o[f"ev_{'1e-5' if ke == 1e-5 else '0.2e-5'}_{base}"].append(rain_evaporation(rh, qs, dp, now, ke, dt, base))
        idx = np.where(rh >= 0.8, np.arange(26)[:, None, None], -1).max(0)
        below = np.arange(26)[:, None, None] > idx
        o["base"].append(np.where(idx >= 0, np.take_along_axis(p, np.maximum(idx, 0)[None], 0)[0], np.nan))
        m = (below * dp).sum(0)
        o["rh_sub"].append(np.where(m > 0, (below * rh * dp).sum(0) / np.where(m > 0, m, 1), 1.0))
    return {k: np.stack(v) if isinstance(v, list) else v for k, v in o.items()}


def sat_weights(ps):
    """Mass [kg m-2] that each of the 13 levels stands for between 850 and 300 hPa (trapezoid rule), 0 for a level below
    the mean surface pressure ps [Pa]: the same cells and levels then enter the model's and ERA5's sums."""
    edge = np.clip(np.concatenate([[0], 0.5 * (LEVELS[1:] + LEVELS[:-1]), [2000]]), 300, 850)
    return np.diff(edge)[:, None, None] * 100 / G * (LEVELS[:, None, None] * 100 < ps)


def saturation_fraction(q, t, m):
    """Column relative humidity 850-300 hPa: sum q m / sum q_sat m with the weights m [13, lat, lon], and the two sums."""
    a, b = (q * m).sum(0), (qsat(t, LEVELS[:, None, None] * 100) * m).sum(0)
    return a / b, a, b


def era5_2015(lat, ps):
    """ERA5 at 00 UTC on every day of 2015, at the nearest 128 x 64 row: the model snapshots' hour."""
    j = abs(np.linspace(-90, 90, 64)[:, None] - lat).argmin(0)
    a = {k: np.load(REF / f"era5_2015_00utc_{k}.npy", mmap_mode="r")[:, :, j] for k in PVARS}
    lv, lev, sat = LEVELS[:, None, None] * 100, {k: np.zeros((13, 64, 128)) for k in ("q", "t", "rh")}, []
    # layers between level midpoints, cut at the model's mean surface pressure (1000 hPa data below ground are filled)
    top = np.concatenate([[0.0], 50 * (LEVELS[1:] + LEVELS[:-1])])[:, None, None]
    bot = np.concatenate([top[1:], [[[2e5]]]])
    dp = np.clip(np.minimum(bot, ps) - top, 0, None) / G
    qu, qv, sat_m = [], [], sat_weights(ps)
    for d in range(365):
        q, t = a["q"][d].astype(float), a["t"][d].astype(float)
        for k, x in (("q", q), ("t", t), ("rh", q / qsat(t, lv))):
            lev[k] += x / 365
        sat.append(saturation_fraction(q, t, sat_m))
        qu.append((q * a["u"][d] * dp).sum(0))
        qv.append((q * a["v"][d] * dp).sum(0))
    return {"qu": np.stack(qu), "qv": np.stack(qv), "lev": lev, **{k: np.stack([x[i] for x in sat]) for i, k in enumerate(("sat", "wq", "wqs"))}, "om700": a["omega"][:, 9], "om500": a["omega"][:, 7]}


def both(xm, xe, edges, pm, pe, w):
    """Rain by bin in the model and in ERA5, and the four standardised rains [mm/day]: model, model rate on ERA5's
    distribution, ERA5 rate on the model's distribution, ERA5."""
    a, b = by_bin(xm, pm, w, edges), by_bin(xe, pe, w, edges)
    sa, ra, sb, rb = (np.array(z) for z in (a["share"], a["rain"], b["share"], b["rain"]))
    return {"edges": edges.tolist(), "model": a, "era5": b,
            "standard": [standardise(sa, ra, ra), standardise(sb, ra, rb), standardise(sa, rb, ra), standardise(sb, rb, rb)],
            "era5_share_in_empty_model_bins": float(sb[~np.isfinite(ra)].sum())}


def by_bin(wv, p, w, edges):
    """Share of time and mean rain [mm/day] per bin of column water."""
    ww = np.broadcast_to(w, wv.shape)
    k = np.clip(np.digitize(wv, edges) - 1, 0, len(edges) - 2)
    n = np.bincount(k.ravel(), ww.ravel(), len(edges) - 1)
    s = np.bincount(k.ravel(), (ww * p).ravel(), len(edges) - 1)
    return {"share": (n / n.sum()).tolist(), "rain": np.where(n > 0, s / np.where(n > 0, n, 1), np.nan).tolist()}


def profiles(sn, e15, reg, w, ps):
    """Region means on the 13 levels, over the cells whose surface lies below the level; and their share of the region."""
    out = {}
    for n, m in reg.items():
        a = (LEVELS[:, None] * 100 < ps[m]) * w[m]
        tot = np.where(a.sum(1) > 0, a.sum(1), np.nan)
        out[n] = {k + s: ((x["lev"][k][:, m] * a).sum(1) / tot).tolist() for s, x in (("", sn), ("_era5", e15))
                  for k in ("q", "t", "rh")}
        out[n]["share"] = (a.sum(1) / w[m].sum()).tolist()
    return out


def inflow(sn, e15, e5, M, lat, lon, land):
    """Vapour flow into each box through its four walls, summed over the inward parts of every wall cell and snapshot
    [mm/yr over the box] and the evaporation of the box. The flow through the north and south walls uses the saved wind; the
    west and east walls need u, rebuilt from three heights, so the recycling ratio is given only as an upper bound, from
    the north and south inflow alone (the whole inflow is larger)."""
    out = {}
    dlon = np.radians(2.8125)
    xe = np.concatenate([[1.0], 1 - np.cumsum(grid()[2][:, 0])])
    lo180 = (lon + 180) % 360 - 180
    _, _, w = grid()
    err = np.sqrt(((sn["qv_fit"] - sn["qv"]) ** 2)[:, land >= .5].mean()) / np.sqrt((sn["qv"] ** 2)[:, land >= .5].mean())
    out["v_check_rel_rms_land"] = float(err)
    for n, s, no, we, ea in BOXES:
        js = np.where((lat >= s) & (lat <= no))[0]
        iis = np.where((lo180 >= we) & (lo180 <= ea))[0]
        iis = iis[np.argsort(lo180[iis])]
        jn, jx = js.min(), js.max()
        area = A * A * dlon * (xe[jn] - xe[jx + 1]) * len(iis)
        phi = np.degrees(np.arcsin(np.clip(xe, -1, 1)))
        dy = A * np.radians(phi[js] - phi[js + 1])
        iw, ie = (iis[0] - 1) % 128, (iis[-1] + 1) % 128

        def walls(qu, qv):
            nth = -0.5 * (qv[:, jn - 1][:, iis] + qv[:, jn][:, iis]) * A * np.cos(np.radians(phi[jn])) * dlon
            sth = 0.5 * (qv[:, jx + 1][:, iis] + qv[:, jx][:, iis]) * A * np.cos(np.radians(phi[jx + 1])) * dlon
            wst = 0.5 * (qu[:, js, iw] + qu[:, js, iis[0]]) * dy
            est = -0.5 * (qu[:, js, ie] + qu[:, js, iis[-1]]) * dy
            return np.concatenate([nth, sth, wst, est], 1)

        f, ff, fe = walls(sn["qu"], sn["qv"]), walls(sn["qu"], sn["qv_fit"]), walls(e15["qu"], e15["qv"])
        k = YEAR * 86400 / area
        ns = slice(0, 2 * len(iis))
        gross = lambda x: float(np.clip(x, 0, None).sum(1).mean() * k)  # noqa: E731
        box = np.zeros_like(w, bool)
        box[np.ix_(js, iis)] = True
        bm = lambda a: float((a.sum(0) * w)[box].sum() / w[box].sum())  # noqa: E731
        out[n] = {"inflow": gross(f), "net": float(f.sum(1).mean() * k), "E": bm(M["E"]), "P": bm(M["P"]),
                  "C_budget": bm(M["C"]), "ns_inflow": gross(f[:, ns]), "ns_inflow_fit": gross(ff[:, ns]),
                  "recycling_max": recycling(bm(M["E"]), gross(f[:, ns])), "ns_inflow_era5": gross(fe[:, ns]),
                  "inflow_era5": gross(fe), "E_era5": bm(e5["E"]), "recycling_era5": recycling(bm(e5["E"]), gross(fe))}
    return out


def other_years(reg, mean):
    """Annual rain [mm/yr], column water and evaporation of the gate Earth's saved years (fixed list, whatever RUN is), and
    of the coupled year."""
    q, out = DATA / "out/q56", {}
    months = lambda p, n: np.load(p / f"climatology/monthly_{n}.npy").astype(float)  # noqa: E731
    sets = {"years 2-3": q / "t42_cand_x81", "years 2-6": q / "t42_gate_x81", "gate_view (year 7)": q / "gate_view",
            "coupled year": q / "coupled/view"}  # the first two are one trajectory: the same binary and settings
    s = MLEN[:, None, None]
    got = {k: {v: months(p, v) for v in ("precip", "evap", "pw")} for k, p in sets.items() if (p / "climatology").exists()}
    if {"years 2-3", "years 2-6"} <= set(got):
        got["years 4-6"] = {v: (5 * got["years 2-6"][v] - 2 * got["years 2-3"][v]) / 3
                            for v in ("precip", "evap", "pw")}
    for k, g in got.items():
        out[k] = {n: {"P": float(mean((g["precip"] * s * 86400).sum(0), m)), "E": float(mean((g["evap"] * s * 86400).sum(0), m)),
                      "W": float(mean((g["pw"] * s).sum(0) / s.sum(), m)),
                      "months": mean(g["precip"] * s * 86400, m).tolist()} for n, m in reg.items()}
    return out


def report(res):
    R = res["regions"]
    s = lambda x: float(np.sum(x))  # noqa: E731
    wm = lambda x: float(np.dot(x, MLEN) / MLEN.sum())  # noqa: E731
    print("ANNUAL [mm/yr]\nregion | cells | GPCP | model | ratio | ERA5 P | E model | E ERA5 | C model | C ERA5 | runoff | conv % | W model "
          "| W ERA5 | ratio | (P/W model)/(GPCP/W ERA5) | large-scale rain formed in the lowest layer, sigma > 0.90")
    for n, d in R.items():
        e = d["era5"]
        print(f"{n} | {d['cells']} | {s(d['gpcp']):.0f} | {s(d['P']):.0f} | {s(d['P'])/s(d['gpcp']):.2f} | {s(e['P']):.0f} | {s(d['E']):.0f} | "
              f"{s(e['E']):.0f} | {s(d['C']):+.0f} | {s(e['C']):+.0f} | {s(d['R']):.0f} | {100*s(d['Pc'])/s(d['P']):.0f} | {wm(d['W']):.1f} | "
              f"{wm(e['W']):.1f} | {wm(d['W'])/wm(e['W']):.2f} | {s(d['P'])/s(d['gpcp'])/(wm(d['W'])/wm(e['W'])):.2f} | {d['ls_formed_low']:.3f}")
    print("\nINLAND CELLS (land >= 0.99) [mm/yr]: cells | GPCP | P (conv) | E | C | runoff | dS bucket and snow | residual of hourly P - E - R - dS | "
          "ERA5 P | ERA5 E")
    for n, d in R.items():
        if "inland" in d:
            i = d["inland"]
            print(f"{n} | {i['cells']} | {i['gpcp']:.0f} | {s(i['P']):.0f} ({s(i['Pc']):.0f}) | {s(i['E']):.0f} | {s(i['C']):+.0f} | "
                  f"{s(i['R']):.0f} | {i['dS']:+.1f} | {i['P_hourly'] - s(i['E']) - s(i['R']) - i['dS']:+.1f} | "
                  f"{i['era5_P']:.0f} | {i['era5_E']:.0f}")
            print("   P " + " ".join(f"{x:5.0f}" for x in i["P"]) + "\n   E " + " ".join(f"{x:5.0f}" for x in i["E"])
                  + "\n   C " + " ".join(f"{x:5.0f}" for x in i["C"]))
    print("\nMONTHLY [mm/month]: GPCP / model P (conv) / E / C / ERA5 E / ERA5 C / W ratio / bucket")
    for n, d in R.items():
        e = d["era5"]
        print(n)
        for k, a in (("GPCP", d["gpcp"]), ("P", d["P"]), ("P conv", d["Pc"]), ("E", d["E"]), ("C", d["C"]), ("ERA5 P", e["P"]),
                     ("ERA5 E", e["E"]), ("ERA5 C", e["C"]), ("bucket", d["mrso"])):
            print(f"  {k:7s}" + " ".join(f"{x:6.1f}" for x in a))
        print("  W ratio" + " ".join(f"{x/y:6.2f}" for x, y in zip(d["W"], e["W"])))
        print("  RH low " + " ".join(f"{x:6.2f}" for x in d["rh_low"]))
    print("\nRAIN DAYS (>= 1 mm on the T42 cell): share of days, mm per wet day, share of rain in 1-10 mm days, days 0.1-1 mm")
    for n, d in R.items():
        print(n, "| " + " | ".join(f"{k} {v['wet_days']:.3f} {v['mm_per_wet_day']:.1f} {v['share_1_10']:.2f} {v['trace_days']:.3f} ({v['mm_day']*YEAR:.0f})"
                                    for k, v in d["rain_days"].items()))
    print("\nSTANDARDISED RAIN [mm/yr]: model | model rate, ERA5 distribution | ERA5 rate, model distribution | ERA5 (GPCP of the "
          "same region is above)")
    for n, d in R.items():
        print(n, "| " + " | ".join(f"{k[3:]} " + " / ".join(f"{x*YEAR:.0f}" for x in d[k]["standard"])
                                   + f" (empty {d[k]['era5_share_in_empty_model_bins']:.3f})"
                                   for k in ("by_w", "by_sat", "by_omega", "by_both")))
    for key, t in (("by_w", "COLUMN WATER [kg m-2]"), ("by_sat", "COLUMN RELATIVE HUMIDITY 850-300 hPa"), ("by_omega", "OMEGA 700 hPa [Pa/s]")):
        print(f"\nRAIN BY {t}: share of time / mm per day, model then ERA5")
        for n in ("Sahara", "Arabia", "driest <60°", "dry <60°", "rest"):
            b = R[n][key]
            for k in ("model", "era5"):
                print(f"{n:12s}{k:6s}" + " ".join(f"{a:g}:{x:.3f}/{y:.2f}" for a, x, y in zip(b["edges"], b[k]["share"], b[k]["rain"])))
    print("\nSTATE at 00 UTC, model / ERA5 2015: column RH, omega 700, omega 500 [Pa/s], share of time omega700 < -0.1")
    for n, d in R.items():
        print(n, " | ".join(f"{a:.3f} / {b:.3f}" for a, b in d["state"].values()))
    print("\nDAYS WITHOUT RAIN (< 0.1 mm around 00 UTC), model / ERA5: share of days, column RH, water 850-300 hPa, saturation water")
    for n, d in R.items():
        a, b = d["dry_days"]["model"], d["dry_days"]["era5"]
        print(n, " | ".join(f"{a[k]:.3f} / {b[k]:.3f}" for k in a))
    print("\nLOCAL HOUR of the largest rain (3-h mean), its range, share of rain 12-21 h; rain evaporated offline; median rain base "
          "[hPa] and mean RH below it")
    for n, d in R.items():
        p = np.array(d["local_hour"]["P"])
        p3 = (p + np.roll(p, 1) + np.roll(p, -1)) / 3
        print(f"{n}: {p3.argmax()} h, {p3.min():.2f}-{p3.max():.2f} mm/day, {p[12:21].sum()/p.sum():.2f} | "
              + " ".join(f"{k[3:]} {v:.2f}" for k, v in d["evaporated"].items()) + f" | {d['rain_base_hpa']} {d['rh_below_base']}")
    print("\nCONVECTION: share of time deep convection acts / has CAPE but is held back; CAPE [J/kg]")
    for n, d in R.items():
        print(f"{n}: {np.mean(d['conv_active']):.4f} / {np.mean(d['conv_skipped']):.3f}; {np.mean(d['cape']):.0f}")
    print("\nPROFILES at 00 UTC: q model/ERA5, T model - ERA5 [K], RH model, ERA5 at 925 850 700 500 300 hPa")
    for n, d in res["profiles"].items():
        print(n, " ".join(f"{LEVELS[i]:.0f}: {d['q'][i]/d['q_era5'][i]:.2f} {d['t'][i]-d['t_era5'][i]:+.1f} ({d['rh'][i]:.2f},{d['rh_era5'][i]:.2f})"
                           for i in (11, 10, 9, 7, 5)))
    print("\nINFLOW (boxes, all cells)")
    for n, d in res["inflow"].items():
        print(n, d if not isinstance(d, dict) else {k: round(v, 3 if k.startswith("recycling") else 0) for k, v in d.items()})
    print("\nYEARS: P (E, W)")
    for k, d in res["years"].items():
        print(k, " | ".join(f"{n} {v['P']:.0f} ({v['E']:.0f}, {v['W']:.1f})" for n, v in d.items()))


def figures():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    R = json.loads((OUT / "dry_rain.json").read_text())["regions"]
    dest = ROOT / "docs/figures/P8"
    ink, muted = "#191919", "#666666"
    blue, orange, aqua = "#257de0", "#f47230", "#00b894"
    plt.rcParams |= {"font.size": 9, "axes.edgecolor": "#c3c2b7", "axes.labelcolor": muted, "xtick.color": muted,
                     "ytick.color": muted, "text.color": ink, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e1e0d9", "grid.linewidth": 0.6, "axes.axisbelow": True}
    names = ["driest <60°", "dry <60°", "rest", *(b[0] for b in BOXES)]
    fig, ax = plt.subplots(3, 3, figsize=(12, 9), layout="constrained")
    for a, n in zip(ax.flat, names):
        d = R[n]["inland"]
        gp = R[n]["gpcp"]
        for y, c, st, lb in ((R[n]["P"], blue, "-", "model rain"), (gp, orange, "-", "observed rain (GPCP v2.3)"),
                             (d["E"], aqua, "--", "model evaporation (inland cells)")):
            a.plot(range(12), y, st, color=c, lw=2, label=lb)
        a.set_xticks(range(12), "JFMAMJJASOND")
        a.set_ylim(0)
        a.set_title(f"{n}: {sum(R[n]['P']):.0f} against {sum(gp):.0f} mm/yr", loc="left", fontsize=10)
    for a in ax[:, 0]:
        a.set_ylabel("mm per month")
    fig.legend(*ax[0, 0].get_legend_handles_labels(), loc="outside upper center", ncol=3, frameon=False)
    fig.savefig(dest / "dry_rain_months.png", dpi=110)
    fig, ax = plt.subplots(2, 3, figsize=(12, 6.8), layout="constrained", sharex=True)
    lab = [f"{x/10:.1f}" for x in range(9)]
    for j, n in enumerate(("Sahara", "driest <60°", "rest")):
        b = R[n]["by_sat"]
        for k, c, lb, dx in (("model", blue, "model", -0.2), ("era5", orange, "ERA5 2015 (reanalysis)", 0.2)):
            ax[0, j].bar(np.arange(9) + dx, 100 * np.array(b[k]["share"]), 0.36, color=c, label=lb)
            ax[1, j].plot(range(9), b[k]["rain"], "o-", color=c, lw=2, ms=6, label=lb)
        ax[0, j].set_title(f"{n}: how often", loc="left", fontsize=10)
        ax[1, j].set_title(f"{n}: rain when it is so", loc="left", fontsize=10)
        ax[1, j].set_xticks(range(9), lab)
        ax[1, j].set_xlabel("column relative humidity 850–300 hPa, lower bin edge")
    ax[0, 0].set_ylabel("share of time [%]")
    ax[1, 0].set_ylabel("rain in the 24 h around [mm/day]")
    fig.legend(*ax[0, 0].get_legend_handles_labels(), loc="outside upper center", ncol=2, frameon=False)
    fig.savefig(dest / "dry_rain_humidity.png", dpi=110)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["fetch", "measure", "figures"])
    ap.add_argument("run", nargs="?")
    ap.add_argument("--start", help="the run whose restart RUN continued: gives the change of stored water (else NaN)")
    a = ap.parse_args()
    if a.command == "fetch":
        fetch()
    elif a.command == "measure":
        if not a.run:
            sys.exit("measure needs RUN")
        measure(a.run, a.start)
    else:
        figures()
