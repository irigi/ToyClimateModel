#!/usr/bin/env python3
"""Why the open sea 60-40 S takes heat from the air (question 284; plan: docs/plans/southern-ocean-air.md). Saved output and
published data only.

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/southern_ocean_air.py fetch          # ERA5 1990-2019 monthly, 1.5 deg (WeatherBench 2)
    $P tools/southern_ocean_air.py hours K N      # ERA5, 360 single hours at 0.25 deg (ARCO-ERA5), part K of N
    $P tools/southern_ocean_air.py means STEP K N # the model's hourly air, STEP 0 (control year) or 1 (sea year)
    $P tools/southern_ocean_air.py split STEP K N # the flux gap taken apart; needs hours and means
    $P tools/southern_ocean_air.py report
    $P tools/southern_ocean_air.py after          # not in the plan, written after the report was read: heights and mixing

Fluxes are positive upward everywhere. "dt" is sea minus air temperature, "dq" is saturation at the sea (times 0.98) minus the
air's humidity. Results under out/southern-ocean-air/ (not committed). ERA5: Hersbach et al. (2020), Copernicus licence.
"""
import concurrent.futures as cf
import datetime
import hashlib
import http.client
import itertools
import json
import math
import pathlib
import sys
import time
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import water_budget as wb  # noqa: E402  first: it limits the threads
import numpy as np  # noqa: E402

import ladder_sheet as ls  # noqa: E402
import surface_heat_split as shs  # noqa: E402

OUT = wb.ROOT / "out/southern-ocean-air"
STEP = {0: wb.ROOT / "out/q141/year", 1: wb.ROOT / "out/ladder/sea/years"}
WB2 = "https://storage.googleapis.com/weatherbench2/datasets/era5-hourly-climatology/1990-2019_6h_240x121_equiangular_with_poles_conservative.zarr"
ARCO = "https://storage.googleapis.com/gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3"
BAND = (ls.LAT >= -60) & (ls.LAT <= -40)  # the rows of the model grid
FIVES = [(-60, -55), (-55, -50), (-50, -45), (-45, -40)]
LEVELS = [925.0, 850.0, 700.0, 500.0]
EDGES = [-2.0, 0.0, 2.0, 4.0]  # sea minus air at 2 m [K]
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
G, CP, LV, RD = ls.G, ls.CP, ls.LV, ls.RD


# ---- pure functions (tested) ------------------------------------------------------------------------------------------------
def bilinear(a, la, lo, lat, lon):
    """[..., la, lo] on a regular grid (la rising or falling, lo from 0 with even steps) at the points of lat x lon;
    missing values are left out and the rest reweighted, missing where less than half of the weight is there."""
    if la[0] > la[-1]:
        a, la = a[..., ::-1, :], la[::-1]
    i = np.clip(np.searchsorted(la, lat) - 1, 0, len(la) - 2)
    f = np.clip((lat - la[i]) / (la[i + 1] - la[i]), 0, 1)
    step = lo[1] - lo[0]
    x = ((lon - lo[0]) % 360) / step
    j = np.floor(x).astype(int) % len(lo)
    g = x - np.floor(x)
    v, w = 0.0, 0.0
    for ii, wi in ((i, 1 - f), (i + 1, f)):
        for jj, wj in ((j, 1 - g), ((j + 1) % len(lo), g)):
            y = a[..., ii[:, None], jj[None, :]]
            ww = wi[:, None] * wj[None, :] * np.isfinite(y)
            v, w = v + ww * np.where(np.isfinite(y), y, 0), w + ww
    with np.errstate(all="ignore"):
        return np.where(w >= 0.5, v / w, np.nan)


def bolton(td, p):
    """Specific humidity from the dew point over water, as ERA5 defines it (IFS documentation, Tetens over water)."""
    e = 611.21 * np.exp(17.502 * (td - 273.16) / (td - 32.19))
    eps = RD / 461.5
    return eps * e / (p - (1 - eps) * e)


def shapley(v, n):
    """{(0/1, ...): value} -> the mean over all orders of the change that each of the n switches makes."""
    out = []
    for i in range(n):
        s = 0.0
        for c in itertools.product((0, 1), repeat=n):
            if not c[i]:
                k = sum(c)
                s = s + math.factorial(k) * math.factorial(n - 1 - k) / math.factorial(n) * (v[c[:i] + (1,) + c[i + 1:]] - v[c])
        out.append(s)
    return out


def column(p, nodes_p, nodes_x):
    """x at pressure p in one column, linear in ln p between the nodes (pressure falling)."""
    o = np.argsort(nodes_p)
    return np.interp(np.log(p), np.log(np.asarray(nodes_p)[o]), np.asarray(nodes_x)[o])


def gap_word(model, nocs, era5):
    a, b = nocs - model, era5 - model
    if a * b <= 0:
        return "undecided: the references lie on different sides of the model"
    if abs(b) < 0.5 * abs(a):
        return "the gap is mostly the reference's"
    return "the gap is real" if min(abs(a), abs(b)) > 2 * abs(nocs - era5) else "real in sign, size uncertain"


def height_word(bias, at850):
    """bias at 2 m first, then upwards; at850 the value at 850 hPa. The rule of the plan, section 4."""
    r = at850 / bias[0]
    if r < 1 / 3 and abs(bias[0]) >= max(abs(x) for x in bias):
        return "made in the lowest layer"
    return "the whole lower air mass" if r >= 2 / 3 else "both stay open"


def part_word(shares, rests):
    """shares of the gap against NOCS and ERA5, and the share of the reference side's rest."""
    if min(shares) >= 0.5:
        return "main cause" if max(abs(x) for x in rests) <= 0.5 else "at least half, but the rest is larger than half: not called main"
    if min(shares) >= 0.2:
        return "contributes"
    return "not" if max(shares) < 0.2 else "undecided"


# ---- ERA5 -------------------------------------------------------------------------------------------------------------------
def load(url):
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except (OSError, http.client.HTTPException):
            if attempt == 4:
                raise
            time.sleep(5 * (attempt + 1))


SURFACE = {"sst": "sea_surface_temperature", "ice": "sea_ice_cover", "t2": "2m_temperature", "u10": "10m_wind_speed", "h": "mean_surface_sensible_heat_flux"}


def fetch(names=None, out="era5_surface.npz"):
    """Monthly means of the 1.5 degree climatology, on its own grid; read as tools/era5_sea_air.py does."""
    import numcodecs.blosc as blosc

    names = names or SURFACE
    mon = np.repeat(np.arange(12), [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
    meta = json.loads(load(f"{WB2}/.zmetadata"))["metadata"]
    lat, lon = (np.frombuffer(blosc.decompress(load(f"{WB2}/{n}/0")), "<f8") for n in ("latitude", "longitude"))
    res = {"lat": lat, "lon": lon}
    for key, name in names.items():
        assert meta[f"{name}/.zarray"]["chunks"] == [4, 30, 240, 121], name
        acc, cnt = np.zeros((12, 121, 240)), np.zeros(12)
        with cf.ThreadPoolExecutor(2) as ex:
            for d, raw in zip(range(13), ex.map(lambda d, name=name: load(f"{WB2}/{name}/0.{d}.0.0"), range(13))):
                x = np.frombuffer(blosc.decompress(raw), "<f4").reshape(4, 30, 240, 121).astype(float).mean(0)
                for i in range(30):
                    if 30 * d + i < 365:
                        acc[mon[30 * d + i]] += x[i].T
                        cnt[mon[30 * d + i]] += 1
        res[key] = (acc / cnt[:, None, None]).astype(np.float32)
        print(key, "done", flush=True)
    if "h" in res:
        res["h"] = -res["h"]
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / out, **res)


HOURS = ["sst", "t2", "dt", "q2", "dq", "u10", "h", "e", "h_law", "e_law", "stable", "v10", "vt"] + [f"bin{i}" for i in range(5)]


def bins(dt):
    k = np.searchsorted(EDGES, dt)
    return [(k == i) * 1.0 for i in range(5)]


def stable(ts, qs, t2, q2):
    """Virtual potential temperature at 2 m above that of the saturated sea."""
    return ((t2 + G * 2 / CP) * (1 + 0.608 * q2) > ts * (1 + 0.608 * qs)) * 1.0


def hours(k, n):
    """Single hours of ERA5 between 61.5 and 38.5 S, every second point, summed by month on the T42 grid. No hour is kept."""
    k, n = int(k), int(n)
    import numcodecs

    name = {"t2": "2m_temperature", "d2": "2m_dewpoint_temperature", "sst": "sea_surface_temperature", "u": "10m_u_component_of_wind",
            "v": "10m_v_component_of_wind", "h": "mean_surface_sensible_heat_flux", "e": "mean_surface_latent_heat_flux"}
    meta = json.loads(load(f"{ARCO}/.zmetadata"))["metadata"]
    assert meta["time/.zattrs"]["units"] == "hours since 1900-01-01 00:00:00"
    when = [datetime.datetime(y, m, d) for y in range(1991, 2019, 3) for m in range(1, 13) for d in (5, 15, 25)]
    when = [t + datetime.timedelta(hours=6 * (i % 4)) for i, t in enumerate(when)][k::n]
    lat, lon = 90 - 0.25 * np.arange(721), 0.25 * np.arange(1440)
    r = np.where((lat >= -61.5) & (lat <= -38.5))[0][::2]
    c = np.arange(0, 1440, 2)
    e5 = np.load(ls.FIX / "era5_monthly.npz")
    ps = bilinear(e5["sp"].astype(float), e5["lat"], e5["lon"], lat[r], lon[c])

    def one(key, t):
        z = meta[f"{name[key]}/.zarray"]
        i = int((t - datetime.datetime(1900, 1, 1)).total_seconds() // 3600)
        x = np.frombuffer(numcodecs.get_codec(z["compressor"]).decode(load(f"{ARCO}/{name[key]}/{i}.0.0")), z["dtype"])
        return x.reshape(721, 1440)[np.ix_(r, c)].astype(float)

    jj, ii = (np.broadcast_to(x, (len(r), len(c))) for x in (cell(lat[r])[:, None], np.round(lon[c] / 2.8125).astype(int)[None] % 128))
    w = np.broadcast_to(np.cos(np.radians(lat[r]))[:, None], jj.shape)

    def items():
        for t in when:
            with cf.ThreadPoolExecutor(2) as ex:
                a = dict(zip(name, ex.map(lambda key: one(key, t), name)))
            ok = np.isfinite(a["sst"]) & (a["sst"] > 271.5)
            p, sst, t2 = ps[t.month - 1][ok], a["sst"][ok], a["t2"][ok]
            u, q2, qs = np.hypot(a["u"], a["v"])[ok], bolton(a["d2"][ok], p), shs.SALT * shs.qsat(sst, p)
            hl, el = law(sst, t2, q2, u, p)
            yield (np.full(ok.sum(), t.month - 1), jj[ok], ii[ok]), [sst, t2, sst - t2, q2, qs - q2, u, -a["h"][ok], -a["e"][ok], hl, el,
                                                                     stable(sst, qs, t2, q2), a["v"][ok], a["v"][ok] * t2] + bins(sst - t2), w[ok]
            print(t, flush=True)
    collect(OUT / f"hours_{k}of{n}.npz", HOURS, items())


def cell(lat):
    """Row of the T42 grid whose cell holds the latitude."""
    e = np.concatenate([[90], (ls.LAT[1:] + ls.LAT[:-1]) / 2, [-90]])
    return np.clip(np.searchsorted(-e, -np.asarray(lat), side="right") - 1, 0, 63)


def law(ts, t, q, u10, ps, z=2.0):
    """COARE 3.5 without cool skin, from the air at height z and the 10 m wind."""
    return shs.coare_law(ts, t, q, u10, z, ps, np.full_like(ts, 150.0), np.full_like(ts, 370.0), 0, zu=10.0)


def collect(path, names, items, stamp=""):
    """Weighted sums by month and T42 cell; a point counts only if every column is finite there."""
    acc, cnt, bad, all_ = np.zeros((len(names), 12, 64, 128)), np.zeros((12, 64, 128)), 0, 0
    for ix, v, w in items:
        good = np.all(np.isfinite(v), axis=0)
        bad, all_ = bad + int((~good).sum()), all_ + good.size
        f = np.ravel_multi_index(ix, cnt.shape)[good]
        cnt += np.bincount(f, w[good], cnt.size).reshape(cnt.shape)
        for i, x in enumerate(v):
            acc[i] += np.bincount(f, (x * w)[good], cnt.size).reshape(cnt.shape)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, acc=acc, cnt=cnt, stamp=stamp)
    print(path.name, "points", all_, "left out (not finite)", bad)


def merged(pattern, names, stamp=""):
    fs = sorted(OUT.glob(pattern + "_*of*.npz"))
    if not fs or len(fs) != int(fs[0].stem.split("of")[-1]):
        raise SystemExit(f"{pattern}: parts missing, only {[f.name for f in fs]}")
    d = [np.load(f) for f in fs]
    if stamp and any(str(x["stamp"]) != stamp for x in d):
        raise SystemExit(f"{pattern}: made from other input files than those now there; run it again")
    with np.errstate(all="ignore"):
        return dict(zip(names, sum(x["acc"] for x in d) / sum(x["cnt"] for x in d)))


# ---- the model's hourly air ----------------------------------------------------------------------------------------------------
MEANS = HOURS + ["dt10", "dq10", "h10m", "h_v"]


def band_hours(step, k, n):
    r = ls.Run(STEP[step])
    for ix, ts, qs, ta, q, u, ps in ls.hours(r, int(k), int(n)):
        b = BAND[ix[1]]
        yield r, tuple(x[b] for x in ix), *(x[b] for x in (ts, qs, ta, q, u, ps))


def lowest(ts, qs, t, q, u10, ps, lw, z=2.0, n=30):
    """ladder_sheet.lowest for air given at height z instead of 2 m: the lowest-level state that the model's profile functions
    attach to it, 1/L, and the fluxes of the run's law there."""
    thz = t + G * z / CP
    thl, ql, ul, il = thz - 0.1, q.copy(), u10.copy(), np.zeros_like(ts)
    b = ls.bulk(ts, qs, thl, ql, ul, ps, lw, 8)
    for _ in range(n):
        _, _, _, new, za, z0, z0h, z0q = b
        il = 0.5 * il + 0.5 * new
        thl = ts + (thz - ts) / np.maximum(ls.share(z, za, z0h, il, shs.psi_h), 0.05)
        ql = qs + (q - qs) / np.maximum(ls.share(z, za, z0q, il, shs.psi_h), 0.05)
        ul = u10 / np.maximum(ls.share(10.0, za, z0, il, shs.psi_m), 0.05)
        b = ls.bulk(ts, qs, thl, ql, ul, ps, lw, 8)
    return thl, ql, ul, il, b


def at10(ts, qs, ta, q, u, ps, lw):
    """The model's 10 m air from its own profile functions, and its own fluxes."""
    thl, ql, _, il, (h, e, _, _, za, z0, z0h, z0q) = lowest(ts, qs, ta, q, u, ps, lw)
    f = lambda z: ls.share(10.0, za, z, il, shs.psi_h)  # noqa: E731
    return ts + (thl - ts) * f(z0h) - G * 10 / CP, qs + (ql - qs) * f(z0q), h, e


def means(step, k, n):
    step = int(step)
    r = ls.Run(STEP[step])
    vs = northward(r, int(k), int(n))

    def items():
        for (r_, ix, ts, qs, ta, q, u, ps), v in zip(band_hours(step, k, n), vs):
            t10, q10, h, e = at10(ts, qs, ta, q, u, ps, r_.law)
            hl, el = law(ts, ta, q, u, ps)
            yield ix, [ts, ta, ts - ta, q, qs - q, u, h, e, hl, el, stable(ts, qs, ta, q), v, v * ta] + bins(ts - ta) + [ts - t10, qs - q10, h, e], np.ones_like(ts)
    collect(OUT / f"means_{step}_{k}of{n}.npz", MEANS, items())


def northward(r, k, n):
    """The northward 10 m wind at the points and in the order of ladder_sheet.hours, band only."""
    sea = shs.classes(r.name)["sea"]
    sel = np.arange(0, shs.n_records(r.name), 5)[k::n]
    for part in np.array_split(sel, max(1, len(sel) // 40)):
        v, days = shs.weather(r.name, "vas", part)
        ok = (days > r.t0) & (days <= r.t1)
        if not ok.any():
            continue
        mon = np.minimum(((days[ok] / ls.YEAR) % 1 * 12).astype(int), 11)
        o = sea[mon]
        yield v[ok][o][BAND[np.nonzero(o)[1]]]


COMBOS = list(itertools.product((0, 1), repeat=4))  # temperature, humidity, wind of the reference; COARE in place of the run's law
SPLIT = [f"{ref} {x} {''.join(map(str, c))}" for ref in ("ERA5", "NOCS") for c in COMBOS for x in "he"]


def moves(step):
    """Monthly shifts of the model's air towards each reference: sea minus air [K], humidity difference [kg/kg], wind ratio."""
    m, e, o = merged(f"means_{step}", MEANS), merged("hours", HOURS), nocs()
    return {"ERA5": (e["dt"] - m["dt"], e["dq"] - m["dq"], e["u10"] / m["u10"]),
            "NOCS": (o["dt"] - m["dt10"], o["dq10"] - m["dq10"], o["wspd"] / m["u10"])}


def nocs():
    """The ships' climatology; "dq10" [kg/kg] is rebuilt at ERA5's surface pressure, because shs.nocs() saturates at 1013 hPa, which
    makes the difference about 0.1 g/kg too small in this band of low pressure."""
    o, a = shs.nocs(), np.load(ls.FIX / "era5_monthly.npz")
    ps = bilinear(a["sp"].astype(float), a["lat"], a["lon"], ls.LAT, ls.LON)
    return o | {"dq10": shs.SALT * shs.qsat(o["sst"] + 273.15, ps) - 1e-3 * o["qair"]}


def stamp(step):
    """Fingerprint of the files the shifts are made from; the split carries it and the report checks it."""
    h = hashlib.sha256()
    for f in sorted([*OUT.glob("hours_*of*.npz"), *OUT.glob(f"means_{step}_*of*.npz"), ls.FIX / "era5_monthly.npz", pathlib.Path(shs.OUT) / "nocs_t42.npz"]):
        h.update(f.read_bytes())
    return h.hexdigest()


def split(step, k, n):
    step = int(step)
    mv = moves(step)

    def items():
        for r, ix, ts, qs, ta, q, u, ps in band_hours(step, k, n):
            v = []
            t10, q10, _, _ = at10(ts, qs, ta, q, u, ps, r.law)
            for ref, z, t0, q0 in (("ERA5", 2.0, ta, q), ("NOCS", 10.0, t10, q10)):  # each moved at the height it was measured
                dt, dq, fu = (x[ix] for x in mv[ref])
                for a, b, c, d in COMBOS:
                    t_, q_, u_ = t0 - a * dt, np.maximum(q0 - b * dq, 1e-5), u * (fu if c else 1.0)
                    v += law(ts, t_, q_, u_, ps, z) if d else lowest(ts, qs, t_, q_, u_, ps, r.law, z)[4][:2]
            yield ix, v, np.ones_like(ts)
    collect(OUT / f"split_{step}_{k}of{n}.npz", SPLIT, items(), stamp(step))


# ---- report ----------------------------------------------------------------------------------------------------------------------
def era5():
    """ERA5's monthly climatology at the centres of the model's cells."""
    s, a = np.load(OUT / "era5_surface.npz"), np.load(ls.FIX / "era5_monthly.npz")
    f = lambda d, k: bilinear(d[k].astype(float), d["lat"], d["lon"], ls.LAT, ls.LON)  # noqa: E731
    r = {k: f(s, k) for k in ("sst", "ice", "t2", "u10", "h")} | {"e": -f(a, "lhf"), "ps": f(a, "sp"), "t": f(a, "t"), "q": f(a, "q")}
    return r | {"dt": r["sst"] - r["t2"], "level": 100 * a["level"]}


def ncep():
    import netCDF4

    raw = wb.DATA / "reference/raw"
    r = {}
    for k, d, v in (("t", "ncep_air_p/air", "air"), ("sst", "ncep_skt/skt.sfc", "skt"), ("h", "ncep_shtfl/shtfl.sfc", "shtfl"), ("e", "ncep_lhtfl/lhtfl.sfc", "lhtfl")):
        x = netCDF4.Dataset(raw / f"{d}.mon.ltm.1991-2020.nc")
        a = np.ma.filled(x[v][:].astype(float), np.nan)
        r[k] = bilinear(a, x["lat"][:].data.astype(float), x["lon"][:].data.astype(float), ls.LAT, ls.LON) + (273.15 if k in ("t", "sst") else 0)
        if k == "t":
            r["level"] = 100 * x["level"][:].data.astype(float)
    return r


def band(x, m, a=-60, b=-40, months=range(12)):
    """Area mean of [month, lat, lon] over the cells of m between the latitudes, every month with the same weight."""
    w = m * ls.W * ((ls.LAT >= a) & (ls.LAT <= b))[:, None]
    v = []
    for i in months:
        ok = w[i] > 0
        v.append((x[i][ok] * w[i][ok]).sum() / w[i][ok].sum())
    return float(np.mean(v))


def profile(t, ps, t2, sst, level=None, sig=None):
    """Air temperature minus the sea surface at the lowest level (about 60 m) and at LEVELS, [6?, month, lat, lon] in the band.
    A run gives its levels as sig; a reanalysis pressure levels, those within 15 hPa of the ground or below it left out."""
    out = np.full((1 + len(LEVELS), 12, 64, 128), np.nan)
    for m in range(12):
        for j in np.where(BAND)[0]:
            for i in range(128):
                p0 = ps[m, j, i]
                if not np.isfinite(p0 + sst[m, j, i]):
                    continue
                if sig is not None:
                    p, x = sig * p0, t[m, :, j, i]
                else:
                    ok = level < p0 - 1500
                    p, x = level[ok], t[m, ok, j, i]
                    if t2 is not None:
                        p, x = np.append(p, p0), np.append(x, t2[m, j, i])
                out[:, m, j, i] = column(np.array([shs.SIGMA_L * p0] + [100 * x_ for x_ in LEVELS]), p, x) - sst[m, j, i]
    if sig is None and t2 is None:
        out[0] = np.nan  # nothing near the ground to interpolate from
    return out


def budgets(step, layer):
    """Heating [K/day] and moistening [g/kg/day] of the layer by process, [month, lat, lon]."""
    b = wb.Budget(STEP[step])
    half = np.array(b.v["sigma_half"])
    ds = np.diff(half)[layer]
    res = {}
    for m, _, get in b.each():
        for key, terms, groups, f in (("heat", b.h["terms"], wb.HGROUP, 1.0), ("vapour", b.v["terms"], wb.VGROUP, 1e3)):
            g = wb.group(terms, get(f"{key}_terms"), groups) | {"storage": get(f"{key}_storage")}
            for k, x in g.items():
                y = np.tensordot(ds, x[layer], (0, 0)) / ds.sum() * 86400 * f
                res.setdefault((key, k), np.full((12, 64, 128), np.nan))[m] = y
    return res


def report():
    say, log = [], {}

    def p(*a):
        print(*a)
        say.append(" ".join(str(x) for x in a))
    e, h, o, nc = era5(), merged("hours", HOURS), nocs(), ncep()
    runs = {s: ls.Run(STEP[s]) for s in STEP}
    air = {s: merged(f"means_{s}", MEANS) for s in STEP}
    parts = {s: merged(f"split_{s}", SPLIT, stamp(s)) for s in STEP}
    sv = {s: {"h": r.get("shf"), "e": r.get("lhf"), "sst": r.get("tos"), "t2": r.get("tas"), "u10": r.get("sfcwind"), "q2": r.get("huss")} for s, r in runs.items()}
    open_ = np.all([shs.classes(r.name)["sea"] for r in runs.values()], axis=0) & np.isfinite(e["sst"]) & np.isfinite(h["h"])
    m = open_ & np.all([np.isfinite(o[k]) for k in ("shf", "lhf", "dt", "dq10", "wspd")], axis=0)
    B = lambda x, *a: band(x, m, *a)  # noqa: E731
    ref = {"NOCS": {"h": o["shf"], "e": o["lhf"]}, "ERA5": {"h": e["h"], "e": e["e"]}, "NCEP R1": {"h": nc["h"], "e": nc["e"]}}

    p("# 1. References. Cell-months: open sea", int((open_ & BAND[:, None]).sum()), "with NOCS", int((m & BAND[:, None]).sum()))
    p(f"ERA5 sea ice in these cells {B(e['ice']):.4f}")
    for k, nm in (("h", "sensible"), ("e", "latent")):
        p(f"\n{nm}, W m-2 up | band | " + " | ".join(f"{-a}-{-b}S" for a, b in FIVES))
        for n, x in [(f"step {s}", sv[s][k]) for s in STEP] + [(n, r[k]) for n, r in ref.items()] + [("ERA5, 360 hours", h[k])]:
            p(f"{n:16s} {B(x):7.1f} | " + " | ".join(f"{B(x, *f):6.1f}" for f in FIVES))
        for s in STEP:
            w = gap_word(B(sv[s][k]), B(ref["NOCS"][k]), B(ref["ERA5"][k]))
            log[f"gap {nm} step {s}"] = w
            p(f"  step {s}: gap to NOCS {B(ref['NOCS'][k]) - B(sv[s][k]):+.1f}, to ERA5 {B(ref['ERA5'][k]) - B(sv[s][k]):+.1f}, |NOCS - ERA5| {abs(B(ref['NOCS'][k]) - B(ref['ERA5'][k])):.1f} -> {w}")
    j, i = np.argmin(abs(ls.LAT + 47)), np.argmin(abs(ls.LON - 142))
    p(f"\nBuoy SOFS 47S 142E, cell {ls.LAT[j]:.1f} {ls.LON[i]:.1f}, open sea in {int(m[:, j, i].sum())} months. Buoy: sensible 11.65, latent 67.46, sea - air about 0.75")
    for n, a, b, d in [(f"step {s}", sv[s]["h"], sv[s]["e"], sv[s]["sst"] - sv[s]["t2"]) for s in STEP] + [
            ("NOCS (10 m)", o["shf"], o["lhf"], o["dt"]), ("ERA5", e["h"], e["e"], e["dt"]), ("NCEP R1", nc["h"], nc["e"], np.full_like(e["h"], np.nan))]:
        a, b, d = (x[:, j, i].mean() for x in (a, b, d))
        p(f"  {n:12s} sensible {a:6.1f} latent {b:6.1f} sea-air {d:5.2f}  -> {'supported' if abs(a - 11.65) <= 5 else 'NOT supported'} (sensible), {'supported' if abs(b - 67.46) <= 10 else 'NOT supported'} (latent)")
    p("\nNOCS, its own bias error, band mean: " + ", ".join(f"{k} {B(o[k + '_err_bias']):.2f}" for k in ("at", "sst", "qair", "wspd", "shf", "lhf")))
    flag = np.mean([o[f"{k}_qflag"] for k in ("at", "sst", "qair", "wspd")], axis=0)  # 1 good, 0 not; mean over ten years and four variables
    q = flag[m & BAND[:, None]]
    p("NOCS quality flag, share of cell-months: never good {:.3f}, good at most half of the time {:.3f}, more often {:.3f}".format((q == 0).mean(), ((q > 0) & (q <= 0.5)).mean(), (q > 0.5).mean()))
    p("NOCS minus ERA5: " + ", ".join(f"{n} {B(x):+.2f}" for n, x in (("sea", o["sst"] + 273.15 - e["sst"]), ("air (10 m - 2 m)", o["at"] + 273.15 - e["t2"]), ("sea-air", o["dt"] - e["dt"]),
                                                                    ("air humidity g/kg (10 m - 2 m)", o["qair"] - 1e3 * h["q2"]), ("wind", o["wspd"] - e["u10"]))))
    p("  by month, sensible NOCS - ERA5: " + " ".join(f"{a} {band(o['shf'] - e['h'], m, months=[i]):+.0f}" for i, a in enumerate(MONTHS)))
    best = m & (flag >= np.quantile(q, 0.8)) & (flag > 0)
    p(f"best-flagged cell-months: {int((best & BAND[:, None]).sum())}")
    yr = lambda x, mm: ls.gm(x, mm * BAND[:, None])  # noqa: E731  cell-months, for masks that miss whole months
    for k in "he":
        p(f"sampling, {k}: ERA5 all open sea minus NOCS cells {band(e[k], open_) - B(e[k]):+.2f}; best-flagged fifth minus all: ERA5 {yr(e[k], best) - yr(e[k], m):+.1f}, NOCS {yr(ref['NOCS'][k], best) - yr(ref['NOCS'][k], m):+.1f}; there NOCS - ERA5 {yr(ref['NOCS'][k] - e[k], best):+.1f}")

    p("\n# 2. State, band means of the year; then 5-degree bands and months")
    rows = [("sea surface, K", [sv[s]["sst"] for s in STEP] + [e["sst"], o["sst"] + 273.15]), ("air 2 m, K (NOCS 10 m)", [sv[s]["t2"] for s in STEP] + [e["t2"], o["at"] + 273.15]),
            ("sea - air 2 m, K", [air[s]["dt"] for s in STEP] + [e["dt"], np.full_like(e["dt"], np.nan)]), ("sea - air 10 m, K", [air[s]["dt10"] for s in STEP] + [np.full_like(e["dt"], np.nan), o["dt"]]),
            ("humidity 2 m, g/kg (NOCS 10 m)", [1e3 * sv[s]["q2"] for s in STEP] + [1e3 * h["q2"], o["qair"]]),
            ("qs - q 2 m, g/kg", [1e3 * air[s]["dq"] for s in STEP] + [1e3 * h["dq"], np.full_like(e["dt"], np.nan)]), ("qs - q 10 m, g/kg", [1e3 * air[s]["dq10"] for s in STEP] + [np.full_like(e["dt"], np.nan), 1e3 * o["dq10"]]),
            ("wind 10 m, m/s", [air[s]["u10"] for s in STEP] + [e["u10"], o["wspd"]]), ("stable, share of time", [air[s]["stable"] for s in STEP] + [h["stable"], np.full_like(e["dt"], np.nan)])]
    p("row | step 0 | step 1 | ERA5 | NOCS")
    for n, xs in rows:
        p(f"{n:32s} " + " | ".join(f"{B(x):8.2f}" for x in xs))
        for nm, x in zip(("step 0", "step 1", "ERA5", "NOCS"), xs):
            if np.isfinite(B(x)):
                p(f"    {nm}: bands " + " ".join(f"{B(x, *f):7.2f}" for f in FIVES) + "  months " + " ".join(f"{band(x, m, months=[i]):6.2f}" for i in range(12)))
    p("ERA5's 360 hours against its climatology: " + ", ".join(f"{k} {B(h[k]) - B(e[k]):+.2f}" for k in ("sst", "t2", "dt", "u10", "h", "e")))
    yrs = {y: ls.Year(y) for y in range(2, 7)}
    snap = {y: {k: q_.get(k) for k in ("ts", "tas", "t", "ps")} for y, q_ in yrs.items()}
    rng = lambda f: (lambda v: max(v) - min(v))([f(x) for x in snap.values()])  # noqa: E731
    p(f"range of years 2-6, band mean: air 2 m {rng(lambda x: B(x['tas'])):.2f} K, sea - air {rng(lambda x: B(x['ts'] - x['tas'])):.2f} K")
    for s in STEP:
        for n, x, d in (("ERA5", e["sst"], e["dt"]), ("NOCS", o["sst"] + 273.15, None)):
            miss = B(d) - B(air[s]["dt"]) if n == "ERA5" else B(o["dt"]) - B(air[s]["dt10"])
            cold = B(x) - B(sv[s]["sst"])
            word = "a cause" if cold >= 0.5 * miss else "not a cause" if cold < 0.2 * miss else "a part"
            log[f"sea surface step {s} {n}"] = word
            p(f"prescribed sea surface, step {s} against {n}: missing sea - air {miss:+.2f} K, {n}'s sea minus the model's {cold:+.2f} K -> {word}")

    p("\n# 3. Parts of the flux gap (reference minus model), W m-2")
    names = ["temperature", "humidity", "wind", "exchange coefficient"]
    share = {}
    for s in STEP:
        for k, nm in (("h", "sensible"), ("e", "latent")):
            for rf in ("NOCS", "ERA5"):
                v = {c: B(parts[s][f"{rf} {k} {''.join(map(str, c))}"]) for c in COMBOS}
                gap, sh = B(ref[rf][k]) - B(sv[s][k]), shapley(v, 4)
                mrest, rrest = v[0, 0, 0, 0] - B(sv[s][k]), B(ref[rf][k]) - v[1, 1, 1, 1]
                txt = f"step {s} {nm} {rf}: gap {gap:+.1f} = " + ", ".join(f"{a} {b:+.1f}" for a, b in zip(names, sh)) + f", rest model side {mrest:+.1f}, rest reference side {rrest:+.1f}"
                if rf == "ERA5":
                    txt += f" (weather {B(h[k + '_law']) - v[1, 1, 1, 1]:+.1f}, ERA5's own formula {B(h[k]) - B(h[k + '_law']):+.1f}, 360 hours {B(e[k]) - B(h[k]):+.1f})"
                p(txt + f"; sum {sum(sh) + mrest + rrest:+.1f}")
                share[s, k, rf] = [x / gap for x in sh] + [rrest / gap]
            for i, a in enumerate(names):
                w = part_word([share[s, k, r][i] for r in ("NOCS", "ERA5")], [share[s, k, r][4] for r in ("NOCS", "ERA5")])
                log[f"{nm} step {s}: {a}"] = w
                p(f"    {a}: {share[s, k, 'NOCS'][i]:+.0%} (NOCS), {share[s, k, 'ERA5'][i]:+.0%} (ERA5) -> {w}")

    p("\n# 4. Heights, weather, budgets")
    pe = profile(e["t"], e["ps"], e["t2"], e["sst"], level=e["level"])
    pn = profile(nc["t"], e["ps"], None, nc["sst"], level=nc["level"])
    sig = np.array(wb.Budget(STEP[0]).v["sigma"])
    nm = ["about 60 m"] + [f"{x:.0f} hPa" for x in LEVELS]
    pm = {s: profile(r.get("t"), r.get("ps"), None, sv[s]["sst"], sig=sig) for s, r in runs.items()}
    py = [profile(x["t"], x["ps"], None, x["ts"], sig=sig) for x in snap.values()]
    for s in STEP:
        d2 = -(air[s]["dt"] - e["dt"])
        bias = [("2 m", d2)] + [(n, pm[s][i] - pe[i]) for i, n in enumerate(nm)]
        p(f"step {s}: air minus sea surface, model minus ERA5, K (year; months; 5-degree bands)")
        for i, (n, x) in enumerate(bias):
            extra = f"  against R1 {B(pm[s][i - 1] - pn[i - 1]):+.2f}, range of years 2-6 {(lambda v: max(v) - min(v))([B(y[i - 1]) for y in py]):.2f}" if i > 1 else ""
            p(f"  {n:11s} {B(x):+.2f} | " + " ".join(f"{band(x, m, months=[q_]):+5.1f}" for q_ in range(12)) + " | " + " ".join(f"{B(x, *f):+5.1f}" for f in FIVES) + extra)
        r850 = B(bias[3][1]) / B(d2)
        w = height_word([B(x) for _, x in bias], B(bias[3][1]))
        log[f"heights step {s}"] = w
        p(f"  at 850 hPa {r850:.2f} of the 2 m value -> {w}")
        mm = [band(d2, m, months=[q_]) for q_ in range(12)]
        p(f"  every month at least half of the yearly mean: {min(mm) >= 0.5 * B(d2)} (least {min(mm):+.2f} in {MONTHS[int(np.argmin(mm))]}, most {max(mm):+.2f} in {MONTHS[int(np.argmax(mm))]})")
    p("share of the time with sea - air below -2 | -2..0 | 0..2 | 2..4 | above 4 K; mean north wind; north wind with temperature, monthly covariance [m/s K]")
    b5 = {n: [B(x[f"bin{i}"]) for i in range(5)] for n, x in (("step 0", air[0]), ("step 1", air[1]), ("ERA5", h))}
    for n, x in (("step 0", air[0]), ("step 1", air[1]), ("ERA5", h)):
        p(f"  {n:7s} " + " | ".join(f"{y:.3f}" for y in b5[n]) + f"; {B(x['v10']):+.2f}; {B(x['vt'] - x['v10'] * x['t2']):+.2f}")
    for s in STEP:
        a, b = b5[f"step {s}"], b5["ERA5"]
        log[f"weather step {s}"] = f"too few cold outbreaks: {sum(a[3:]) < 2 / 3 * sum(b[3:])}; too many warm spells: {sum(a[:2]) > 1.5 * sum(b[:2])}"
        p(f"  step {s}: {log[f'weather step {s}']}")
    half = np.array(wb.Budget(STEP[0]).v["sigma_half"])
    for lname, layer in (("lowest three levels", np.arange(23, 26)), ("ground to about 850 hPa", np.where(half[:-1] >= 0.83)[0])):
        for s in STEP:
            d2 = -(air[s]["dt"] - e["dt"])
            y = np.array([band(d2, m, *f, months=[q_]) for f in FIVES for q_ in range(12)])
            p(f"budget step {s}, {lname}: mean of the year; correlation with the 2 m bias over 48 band-months")
            for (kind, term), x in budgets(s, layer).items():
                z = np.array([band(x, m, *f, months=[q_]) for f in FIVES for q_ in range(12)])
                if abs(z).max() > 0.02:
                    p(f"    {kind:6s} {term:24s} {B(x):+7.2f}  r {np.corrcoef(y, z)[0, 1]:+.2f}")
    (OUT / "report.txt").write_text("\n".join(say) + "\n")
    (OUT / "verdicts.json").write_text(json.dumps(log, indent=1))


def flux_up(shf, heating, mass):
    """Heat carried upward by the mixing through the top of every layer [W m-2], from the flux of the surface and the heating
    [K/s] and mass [kg/m2] of the layers, top layer first. The heating of the model's scheme holds the frictional heating too, so a
    downward flux comes out too large by the friction below the level, at most by what is left at the top of the column."""
    return shf - np.cumsum((CP * heating * mass)[::-1], axis=0)[::-1]


def heights(t, q, p, p0):
    """Height above the sea [m] of the pressures p (ground first, falling) from the layer means of virtual temperature."""
    tv = t * (1 + 0.608 * q)
    lnp = np.log(np.append(p0, p))
    tm = np.append(tv[0], (tv[1:] + tv[:-1]) / 2)
    return np.cumsum(RD / G * tm * (lnp[:-1] - lnp[1:]))


def after():
    e = era5()
    out = []
    if not (OUT / "era5_blh.npz").exists():
        fetch({"blh": "boundary_layer_height"}, "era5_blh.npz")
    y = np.load(OUT / "era5_blh.npz")
    blh = bilinear(y["blh"].astype(float), y["lat"], y["lon"], ls.LAT, ls.LON)

    def p(*a):
        print(*a)
        out.append(" ".join(str(x) for x in a))
    for s in STEP:
        r = ls.Run(STEP[s])
        m = shs.classes(r.name)["sea"] & np.isfinite(e["sst"])
        B = lambda x, *a: band(x, m, *a)  # noqa: E731, B023
        b = wb.Budget(STEP[s])
        sig, ds = np.array(b.v["sigma"]), np.diff(b.v["sigma_half"])
        ps, sst = r.get("ps"), r.get("tos")
        p(f"step {s}: surface pressure {B(ps) / 100:.1f} hPa, ERA5 {B(e['ps']) / 100:.1f}; sea level {B(r.get('psl')) / 100:.1f}")
        p(f"  height of the mixed layer, m (defined differently in the two): model {B(r.get('pblh')):.0f}, ERA5 {B(blh):.0f}; months, model "
          + " ".join(f"{band(r.get('pblh'), m, months=[i]):.0f}" for i in range(12)) + "; ERA5 " + " ".join(f"{band(blh, m, months=[i]):.0f}" for i in range(12)))
        mix, up = np.zeros((26, 12, 64, 128)), np.zeros((26, 12, 64, 128))
        for mo, _, get in b.each():
            mix[:, mo] = wb.group(b.h["terms"], get("heat_terms"), wb.HGROUP)["boundary layer mixing"]
            up[:, mo] = flux_up(r.get("shf")[mo], mix[:, mo], ds[:, None, None] * ps[mo] / G)
        # temperature minus sea at equal heights above the sea, band and year mean of columns
        z_ = [100.0, 300, 500, 750, 1000, 1500, 2000, 3000]
        dt = {k: np.full((len(z_), 12, 64, 128), np.nan) for k in ("model", "ERA5")}
        t, q = r.get("t"), r.get("q")
        for mo, j, i in zip(*np.where(m & BAND[:, None])):
            pp = (sig * ps[mo, j, i])[::-1]
            zz = heights(t[mo, ::-1, j, i], q[mo, ::-1, j, i], pp, ps[mo, j, i])
            dt["model"][:, mo, j, i] = np.interp(z_, zz, t[mo, ::-1, j, i]) - sst[mo, j, i]
            p0 = e["ps"][mo, j, i]
            ok = e["level"][::-1] < p0 - 1500
            pp, tt, qq = (x[::-1][ok] for x in (e["level"], e["t"][mo, :, j, i], e["q"][mo, :, j, i]))
            zz = heights(tt, qq, pp, p0)
            dt["ERA5"][:, mo, j, i] = np.interp(z_, np.append(2.0, zz), np.append(e["t2"][mo, j, i], tt)) - e["sst"][mo, j, i]
        p("  height, m | air minus sea, model | ERA5 | difference")
        for n, z in enumerate(z_):
            p(f"  {z:6.0f} {B(dt['model'][n]):+7.2f} {B(dt['ERA5'][n]):+7.2f} {B(dt['model'][n] - dt['ERA5'][n]):+7.2f}")
        p("  level, hPa | heating by mixing, K/day | heat carried up through the top of the layer, W m-2 (year; DJF; JJA)")
        for k in range(25, 15, -1):
            p(f"  {sig[k] * B(ps) / 100:6.0f} {86400 * B(mix[k]):+6.2f}   {B(up[k]):+6.1f} {band(up[k], m, months=[11, 0, 1]):+6.1f} {band(up[k], m, months=[5, 6, 7]):+6.1f}")
        p(f"  left at the top of the column {B(up[0]):+.2f} W m-2: minus the frictional heating of the whole column, which the scheme adds as heat (boundary_layer.rs); surface {B(r.get('shf')):+.1f}")
    (OUT / "after.txt").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    {"fetch": fetch, "hours": hours, "means": means, "split": split, "report": report, "after": after}[sys.argv[1]](*sys.argv[2:])
