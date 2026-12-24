#!/usr/bin/env python3
"""Observed cloud water for the proposed limit E4n (docs/plans/cloud-water-limit.md). Observations only: this
script opens no model output.

    .venv/bin/python -I tools/cloud_water_obs.py --dir out/cwlimit [--cci reference/raw/cloud_cci] [--json f] [--npz f]

Inputs, all fetched without an account:
- RSS version-7 monthly byte maps, AMSR-E (f32, 01:30 and 13:30 local) and SSM/I F13 (about 06 and 18), 2003-2008:
  data.remss.com/{amsre,ssmi/f13}/bmaps_v07/yYYYY/mMM/ -> DIR/rss/{f32,f13}/. Layout, scales and offsets from the
  RSS read routines (amsre_averaged_v7.py, ssmi_averaged_v7.py): bytes > 250 are missing (255 land, 252 ice).
- clear-sky correction and rain water: Elsaesser et al. 2017 (doi 10.1175/JCLI-D-16-0902.1), eq. 1 with Table 1
  (capped at +-0.030 kg m-2) and eq. 7, TLWP = CLWP + H 0.091 R^0.84 (kg m-2, km, mm/h). H here is the height of
  the 0 C level of the NCEP monthly climatology, not their SST fit (that paper could not be opened).
  The monthly mean R is used; since R^0.84 is concave this overstates the rain water: a cautious mask.
- ESA Cloud_cci AVHRR-PM v3 (clwvi, clivi; liquid = difference), the same years.
- CCIC GridSat total ice, sampled every 147 h in 2007-2008 (DIR/ccic_gridsat_2007_2008.npz).
All on 1 degree; g m-2; area-weighted.
"""
import argparse
import glob
import gzip
import json
import pathlib

import numpy as np

YEARS = range(2003, 2009)
REG = {"N ocean 40-60N": (40, 60), "N subtropics 15-40N": (15, 40), "tropics 15S-15N": (-15, 15),
       "S subtropics 15-40S": (-40, -15), "S ocean 40-60S": (-60, -40)}
LAT = np.arange(-89.5, 90)
W = np.cos(np.radians(LAT))[:, None] * np.ones((1, 360))


def deg1(a, f):
    """Mean of the available cells; needs at least half of them."""
    b = a.reshape(180, f, 360, f)
    n = np.isfinite(b).sum((1, 3))
    return np.where(n >= f * f / 2, np.nansum(b, (1, 3)) / np.maximum(n, 1), np.nan)


def rss(path, kind):
    b = np.frombuffer(gzip.open(path).read(), np.uint8).reshape(-1, 720, 1440)
    m = lambda k, s, o=0.0: np.where(b[k] > 250, np.nan, b[k] * s + o)  # noqa: E731
    if kind == "f32":
        return m(2, 0.2), m(3, 0.3), m(4, 0.01, -0.05), m(5, 0.1)
    return m(0, 0.2), m(1, 0.3), m(2, 0.01, -0.05), m(3, 0.1)


def clear_bias(v, u):
    c = (0.006107 - 1.258e-4 * v - 2.365e-3 * u - 1.393e-5 * v**2 + 9.531e-5 * u * v + 2.08e-4 * u**2
         + 3.127e-7 * v**3 - 7.838e-7 * u * v**2 - 4.802e-6 * v * u**2 - 8.658e-6 * u**3)
    return np.clip(c, -0.03, 0.03)


def freezing_height(root):
    """Zonal and monthly 0 C height [km] from the NCEP level temperatures (hypsometric from 1000 hPa)."""
    import netCDF4
    with netCDF4.Dataset(glob.glob(str(root / "ncep_air_p" / "air.mon.ltm*.nc"))[0]) as nc:
        t = np.ma.filled(nc["air"][:], np.nan).astype(float)
        p, la = np.asarray(nc["level"][:], float), np.asarray(nc["lat"][:], float)
        if "K" not in nc["air"].units:
            t = t + 273.15
    t = np.nanmean(t, axis=3)  # month, level, lat
    z = np.concatenate([np.zeros_like(t[:, :1]), np.cumsum(287.05 / 9.80665 * 0.5 * (t[:, 1:] + t[:, :-1])
                        * np.log(p[:-1] / p[1:])[None, :, None], axis=1)], axis=1) / 1e3
    out = np.zeros((12, 180))
    for m in range(12):
        h = np.zeros(len(la))
        for j in range(len(la)):
            k = np.where(t[m, :, j] > 273.15)[0]
            if len(k):
                k = k[-1]
                f = (t[m, k, j] - 273.15) / (t[m, k, j] - t[m, k + 1, j])
                h[j] = z[m, k, j] + f * (z[m, k + 1, j] - z[m, k, j])
        o = np.argsort(la)
        out[m] = np.interp(LAT, la[o], h[o])
    return out


def cci(d):
    import netCDF4
    r = {}
    for v in ("clwvi", "clivi"):
        r[v] = []
        for y in YEARS:
            with netCDF4.Dataset(glob.glob(f"{d}/{v}_mon_*_{y}01-*.nc")[0]) as nc:
                a = np.ma.filled(nc[v][:].astype(float), np.nan)
                la, lo = np.asarray(nc["lat"][:]), np.asarray(nc["lon"][:])
            if la[0] > la[-1]:
                a = a[:, ::-1]
            a = np.roll(a, -int((lo < 0).sum()), axis=2)
            r[v] += [deg1(x, 2) for x in a]
    ice = np.array(r["clivi"])
    return np.array(r["clwvi"]) - ice, ice


def clim(a):
    """Months of all years -> 12-month climatology -> annual mean, where at least 9 months exist."""
    c = np.nanmean(a.reshape(-1, 12, 180, 360), axis=0)
    return np.where(np.isfinite(c).sum(0) >= 9, np.nanmean(c, axis=0), np.nan)


def mean(a, m):
    m = m & np.isfinite(a)
    return float((a[m] * W[m]).sum() / W[m].sum()) if m.any() else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=pathlib.Path, required=True)
    ap.add_argument("--ref", type=pathlib.Path, default=pathlib.Path("reference/raw"))
    ap.add_argument("--land", type=pathlib.Path, default=pathlib.Path("reference/derived/t42/land.npy"),
                    help="land fraction on the model's Gaussian grid (north to south as the runs store it, from 0 E): "
                         "1-degree cells whose nearest model cell is half land or more are left out")
    ap.add_argument("--json")
    ap.add_argument("--npz", help="write the two masks (clear of rain, rainy) on 1 degree, south to north")
    a = ap.parse_args()
    np.seterr(all="ignore")
    import warnings
    warnings.simplefilter("ignore")
    H = freezing_height(a.ref)
    F = {}
    for kind in ("f32", "f13"):
        raw, cor, tot = [], [], []
        for y in YEARS:
            for m in range(12):
                u, v, c, r = rss(a.dir / "rss" / kind / f"{kind}_{y}{m + 1:02d}v7.gz", kind)
                cc = c - clear_bias(v, u)
                rw = np.repeat(H[m], 4)[:, None] * 0.091 * r**0.84
                raw.append(deg1(c, 4) * 1e3)
                cor.append(deg1(cc, 4) * 1e3)
                tot.append(deg1(cc + rw, 4) * 1e3)
        F[kind] = [np.array(x) for x in (raw, cor, tot)]
    liq, ice = (x * 1e3 for x in cci(a.ref / "cloud_cci"))
    mw = {k: [clim(x) for x in F[k]] for k in F}
    c_mw = 0.5 * (mw["f32"][1] + mw["f13"][1])
    t_mw = 0.5 * (mw["f32"][2] + mw["f13"][2])
    c_cci, i_cci = clim(liq), clim(ice)
    ocean = np.isfinite(c_mw)
    ratio = np.where(ocean, c_mw / t_mw, np.nan)
    land = np.load(a.land)
    ny, nx = land.shape
    gl = np.degrees(np.arcsin(np.polynomial.legendre.leggauss(ny)[0]))[::-1]
    jy = np.abs(LAT[:, None] - gl[None, :]).argmin(1)
    jx = np.round(np.arange(0.5, 360) / (360 / nx)).astype(int) % nx
    if not land[-1].mean() > 0.9 > 0.1 > land[0].mean():
        raise SystemExit("land file: Antarctica must be the last row")
    sea = land[np.ix_(jy, jx)] < 0.5
    both = ocean & np.isfinite(c_cci) & sea
    good = both & (ratio > 0.8)
    z = np.load(a.dir / "ccic_gridsat_2007_2008.npz") if (a.dir / "ccic_gridsat_2007_2008.npz").exists() else None
    if z is not None:
        s, n = z["sum"].reshape(140, 2, 360).sum(1), z["n"].reshape(140, 2, 360).sum(1)
        i_cc = np.full((180, 360), np.nan)
        i_cc[20:160] = np.where(n > 0, 1e3 * s / np.maximum(n, 1), np.nan)
    yr = lambda x, m: [mean(np.nanmean(x[12 * i:12 * i + 12], 0), m) for i in range(6)]  # noqa: E731
    out = {}
    for name, (lo, hi) in REG.items():
        band = ((LAT > lo) & (LAT < hi))[:, None] & np.ones((1, 360), bool)
        for tag, m in (("clear", good), ("rainy", both & ~good)):
            q = band & m
            y = np.array(yr(F["f32"][1], q))
            out[f"{name} | {tag}"] = {
                "share": float(W[q].sum() / W[band & both].sum()), "mw_raw": mean(0.5 * (mw["f32"][0] + mw["f13"][0]), q),
                "amsre": mean(mw["f32"][1], q), "f13": mean(mw["f13"][1], q), "mw": mean(c_mw, q),
                "mw_total": mean(t_mw, q), "cci": mean(c_cci, q), "year_sd": float(y.std(ddof=1)),
                "cci_ice": mean(i_cci, q),
                "cell_rms_log": float(np.sqrt(np.nansum((np.log(c_mw / c_cci)[q])**2 * W[q]) / W[q].sum()))}
        out[f"{name} | ice, land+sea"] = {"cci_ice": mean(i_cci, band),
                                         **({"ccic": mean(i_cc, band)} if z is not None else {})}
    # the limits (plan, section 4): centre, factor; rainy sea and ice as brackets
    cl = {n: out[f"{n} | clear"] for n in REG}
    d = {n: abs(np.log(r["mw"] / r["cci"])) / 2 for n, r in cl.items()}
    typ = float(np.sqrt(np.mean([x**2 for x in d.values()])))
    e = float(np.hypot(max(abs(np.log(r["amsre"] / r["f13"])) for r in cl.values()),
                       max(r["year_sd"] / r["amsre"] for r in cl.values())))
    print(f"typical half-spread {typ:.3f}, sensor and year error {e:.3f}")
    lim = {"typical_half_spread": typ, "e": e}
    for n in REG:
        r, w = cl[n], out[f"{n} | rainy"]
        c, f = float(np.sqrt(r["mw"] * r["cci"])), float(np.exp(max(d[n], typ) + e))
        i = out[f"{n} | ice, land+sea"]
        lim[n] = {"centre": c, "factor": f, "low": c / f, "high": c * f,
                  "rejects_2x": bool(2 * min(r["mw"], r["cci"]) > c * f and max(r["mw"], r["cci"]) / 2 < c / f),
                  "rainy_low": w["mw"] / 2, "rainy_high": w["mw_total"] * float(np.exp(e)),
                  "ice_low": i["cci_ice"], "ice_high": i.get("ccic", float("nan")) * float(np.exp(e))}
        print(n, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in lim[n].items()})
    out["limits"] = lim
    for k, r in list(out.items())[:-1]:
        print(f"{k:36s} " + "  ".join(f"{a_} {b:.3g}" for a_, b in r.items()))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))
    if a.npz:
        np.savez_compressed(a.npz, lat=LAT, lon=np.arange(0.5, 360), clear=good, rainy=both & ~good)


if __name__ == "__main__":
    main()
