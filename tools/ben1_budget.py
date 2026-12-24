#!/usr/bin/env python3
"""THAI Ben 1 (Turbet et al. 2022, PSJ 3, 211): our run beside each published model.

    .venv/bin/python tools/ben1_budget.py RUN THAI_DIR

THAI_DIR holds Ben1_time_mean_{ExoCAM,LMDG,ROCKE3D,UM}.nc from the THAI archive
(https://ckan.emac.gsfc.nasa.gov/organization/thai, CC-BY; 10-orbit means), and Ben1_time_mean_UMga7.nc, made by
tools/ben1_um_mean.py from the archive's Ben1_UM.nc (the 9-band run; the archive's own mean is of the 15-band run). Area-weighted means of the globe
and of the two halves (star above / below the horizon; cells centred on the terminator count half in each).
Downward longwave at the ground of ExoCAM and the UM is not saved: it is sigma*Ts^4 of the time mean plus the net flux.
Also the exact split of the difference in mean T_s:  sigma<Ts^4> = ASR + (OLR-ASR) + G,  <Ts> = <Ts^4>^(1/4) - C
(G greenhouse, C contrast term), each term's share averaged over all orders of replacement (Shapley)."""
import itertools, json, math, pathlib, sys
import numpy as np

SB = 5.670374419e-8
MODELS = ("ExoCAM", "LMDG", "ROCKE3D", "UMga7", "UM")  # UMga7: 10-orbit mean of Ben1_UM.nc; UM: the archive's time-mean file


def load_thai(d, m):
    import netCDF4
    n = netCDF4.Dataset(pathlib.Path(d) / f"Ben1_time_mean_{m}.nc")
    g = lambda k: np.ma.filled(np.ma.masked_invalid(n[k][:]), np.nan).astype(float)
    lat, lon = g("latitude"), g("longitude")
    if m == "ExoCAM":
        f = dict(ts=g("TS"), olr=g("FLNT"), asr=g("FSNT"), isr=g("FDSTOA"), rsds=g("FSDS"), lwnet=-g("FLNS"), t=g("T"), p=g("air_pressure"), ps=g("PS"), hr=g("QRL") / 86400)
    elif m == "LMDG":
        f = dict(ts=g("tsurf"), olr=g("OLR"), asr=g("ASR"), isr=g("ISR"), rsds=g("fluxsurfsw"), lwnet=g("netfluxsurflw"), lwd=g("fluxsurflw"), t=g("temp"), p=g("p"), ps=g("ps"), hr=g("zdtlw"))
    elif m == "ROCKE3D":
        f = dict(ts=g("tgrnd") + 273.15, olr=g("olrcs"), asr=g("incsw_toa") - g("swup_toa_clrsky"), isr=g("incsw_toa"), rsds=g("swds"), lwnet=g("lwds") - g("lwus"), lwd=g("lwds"), t=g("t"), p=100 * g("p_3d"), ps=100 * g("p_surf"), hr=g("lwhr"))
    else:
        s = "STASH_m01s"
        f = dict(ts=g(s + "00i024"), olr=g(s + "02i205"), isr=g(s + "01i207"), rsds=g(s + "01i235"), lwnet=g(s + "02i201"), t=g(s + "16i004"), p=g(s + "00i408"), hr=g(s + "02i232"))
        f["asr"] = f["isr"] - g(s + "01i205")
    # wrap-around column: the last longitude repeats the first
    if lon[-1] - lon[0] > 359.9:
        lon = lon[:-1]
        f = {k: v[..., :-1] for k, v in f.items()}
    f["lwd_from_ts"] = f["lwnet"] + SB * f["ts"] ** 4
    f.setdefault("lwd", f["lwd_from_ts"])
    return lat, lon, 0.0, f


def load_ours(run):
    run = pathlib.Path(run)
    meta = json.loads((run / "meta.json").read_text())
    lat = np.degrees(np.array(meta["grid"]["lat"]))
    c = lambda k: np.load(run / "climatology" / f"mean_{k}.npy").astype(float)
    f = dict(ts=c("ts"), olr=c("olr"), asr=c("asr"), isr=c("rsdt"), lwd=c("rlds"), lwu=c("rlus"), shf=c("shf"), tas=c("tas"), net=c("sfc_net"), t850=c("t850"))
    f["lwnet"] = f["lwd"] - f["lwu"]
    nlon = f["ts"].shape[1]
    return lat, np.arange(nlon) * 360.0 / nlon, 180.0, f


def weights(lat, lon, sub):
    """Cell areas from the band edges halfway between latitudes; day fraction 1, 1/2 or 0."""
    o = np.argsort(lat)
    e = np.concatenate([[-90], 0.5 * (lat[o][1:] + lat[o][:-1]), [90]])
    a = np.empty(len(lat))
    a[o] = np.diff(np.sin(np.radians(e)))
    w = np.repeat(a[:, None], len(lon), 1)
    w /= w.sum()
    c = np.cos(np.radians(lat))[:, None] * np.cos(np.radians(lon - sub))[None]
    day = np.where(np.abs(c) < 1e-6, 0.5, (c > 0) * 1.0)
    return w, day


def rows(lat, lon, sub, f):
    w, day = weights(lat, lon, sub)
    out = {}
    for n, m in (("globe", w), ("day", w * day), ("night", w * (1 - day))):
        out[n] = {k: float((v * m).sum() / m.sum()) for k, v in f.items() if v.ndim == 2}
        out[n]["emit"] = float((SB * f["ts"] ** 4 * m).sum() / m.sum())
        out[n]["min"], out[n]["max"] = float(f["ts"][m > 0].min()), float(f["ts"][m > 0].max())
    return out


def terms(g):
    e = g["emit"]
    return dict(asr=g["asr"], imb=g["olr"] - g["asr"], G=e - g["olr"], C=(e / SB) ** 0.25 - g["ts"])


def tmean(q):
    return ((q["asr"] + q["imb"] + q["G"]) / SB) ** 0.25 - q["C"]


def shapley(a, b):
    k = list(a)
    s = dict.fromkeys(k, 0.0)
    for p in itertools.permutations(k):
        q = dict(b)
        for x in p:
            t0 = tmean(q)
            q[x] = a[x]
            s[x] += (tmean(q) - t0) / math.factorial(len(k))
    return s


if __name__ == "__main__":
    res = {"ours": rows(*load_ours(sys.argv[1]))}
    for m in MODELS:
        res[m] = rows(*load_thai(sys.argv[2], m))
    keys = ["ts", "min", "max", "isr", "asr", "olr", "rsds", "lwd", "emit", "lwnet", "shf", "tas"]
    for part in ("globe", "day", "night"):
        print(f"\n{part:9s}" + "".join(f"{k:>9s}" for k in keys))
        for m, r in res.items():
            print(f"{m:9s}" + "".join(f"{r[part].get(k, float('nan')):9.2f}" for k in keys))
    print("\nplanetary albedo", {m: round(1 - r["globe"]["asr"] / r["globe"]["isr"], 4) for m, r in res.items()})
    print("\nterms (W/m2, C in K)")
    T = {m: terms(r["globe"]) for m, r in res.items()}
    for m, t in T.items():
        print(f"{m:9s}", {k: round(v, 2) for k, v in t.items()})
    T["mean3"] = {k: np.mean([T[m][k] for m in MODELS[:3]]) for k in T["ours"]}
    print("\nours minus model, shares in K")
    for m in list(res)[1:] + ["mean3"]:
        s = shapley(T["ours"], T[m])
        print(f"{m:9s}", {k: round(v, 2) for k, v in s.items()}, "sum", round(sum(s.values()), 2))
