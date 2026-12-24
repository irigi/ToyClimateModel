#!/usr/bin/env python3
"""Earth's nights: the ground budget at the 35 stations, the nights sorted by wind and cloud, and the exchange under stable air
at land cells in local night (docs/plans/night-coupling-plan.md, part 3). Read-only.

  tools/night_coupling_earth.py [--run RUN] [--isd DIR] [--rows ROWS.json]
"""
import argparse
import datetime as dt
import glob
import json
import os
import pathlib

import numpy as np

import night_coupling as nc

TCM = pathlib.Path("/home/blue-whale/Projects/ToyClimateModel")
MAPS = pathlib.Path("/home/blue-whale/Projects/tcm-wt-maps")
INERTIA = np.sqrt(2.0e6 * 1.0)  # J m-2 K-1 s-1/2, the model's soil
RNG = np.random.default_rng(20261223)


def nights(hours, lon, month, tas, wind, cloud=None):
    """One row per local night (day index of its 18 h): month, minimum 18-8 h, evening mean 18-20 h, wind and cloud means 21-5 h."""
    lo = lon - 360 if lon > 180 else lon
    lh = hours + lo / 15.0
    d = np.floor((lh - 12.0) / 24.0).astype(int)  # noon to noon
    h = (lh - 12.0) % 24.0  # 6 = 18 h, 9 = 21 h, 17 = 5 h, 20 = 8 h
    n0 = d.min()
    size = d.max() - n0 + 1
    full = np.full((size, 24), np.nan)
    f = {"tas": full.copy(), "wind": full.copy(), "cloud": full.copy(), "month": full.copy()}
    k = np.clip(np.floor(h).astype(int), 0, 23)
    f["tas"][d - n0, k] = tas
    f["wind"][d - n0, k] = wind
    f["month"][d - n0, k] = month
    if cloud is not None:
        f["cloud"][d - n0, k] = cloud
    nt = f["tas"][:, 6:20]
    ok = (np.isfinite(nt).sum(1) >= 12) & (np.isfinite(f["wind"][:, 9:17]).sum(1) >= 6) & np.isfinite(f["tas"][:, 6:8]).any(1)
    with np.errstate(all="ignore"):
        import warnings
        warnings.simplefilter("ignore")
        r = np.c_[np.nanmin(f["month"], 1), np.nanmin(nt, 1), np.nanmean(f["tas"][:, 6:8], 1), np.nanmean(f["wind"][:, 9:17], 1),
                  np.nanmean(f["cloud"][:, 9:17], 1)]
    return r[ok]


def terciles(r, key):
    """Per calendar month the calm, middle, windy (or clear .. cloudy) third: means of (minimum, evening - minimum, key), months averaged."""
    out = []
    for m in range(12):
        x = r[r[:, 0] == m]
        if len(x) < 15:
            continue
        o = np.argsort(x[:, key], kind="stable")
        out.append([[g[:, 1].mean(), (g[:, 2] - g[:, 1]).mean(), g[:, key].mean()] for g in (x[i] for i in np.array_split(o, 3))])
    return (np.array(out), [m for m in range(12) if (r[:, 0] == m).sum() >= 15])


def boot(x, n=10000):
    x = np.asarray(x, float)
    b = x[RNG.integers(0, x.size, (n, x.size))].mean(1)
    return f"{x.mean():+.2f} [{np.percentile(b, 2.5):+.2f}, {np.percentile(b, 97.5):+.2f}]"


def stations(a):
    run = pathlib.Path(a.run)
    rows = json.loads(pathlib.Path(a.rows).read_text())
    meta = json.loads((run / "meta.json").read_text())
    names = [s["name"] for s in json.loads((run / "stations/stations.json").read_text())["stations"]]
    t = np.load(run / "stations/time.npy").astype(float)
    hrs = t / 3600.0
    mon = np.minimum(((t / float(meta["calendar"]["year"])) % 1.0 * 12).astype(int), 11)
    F = {k: np.load(run / f"stations/{k}.npy").astype(float) for k in
         ("tas", "ts", "rlds", "rlus", "shf", "lhf", "rsds", "sfcwind", "clt", "snw", "land")}
    y0 = dt.date(2011, 1, 1)
    bud, dc, dcf, tab, cl = [], [], [], [], []
    for r in rows:
        j = names.index(r["name"])
        lo = r["lon"] - 360 if r["lon"] > 180 else r["lon"]
        lh = (hrs + lo / 15.0) % 24
        s = ((lh >= 21) | (lh < 5)) & (F["rsds"][:, j] < 1.0)
        m = lambda k, z=s: F[k][z, j].mean()
        bud.append([m("ts"), m("tas") - m("ts"), m("rlds"), -m("rlus"), -m("shf"), -m("lhf"), m("rlus") - m("rlds") + m("shf") + m("lhf"), m("sfcwind"), m("clt")])
        mod = nights(hrs, r["lon"], mon, F["tas"][:, j], F["sfcwind"][:, j], F["clt"][:, j])
        z = np.load(pathlib.Path(a.isd) / (r["name"] + ".npz"))
        ot, ow = z["tas"].astype(float) + 273.15, z["sfcwind"].astype(float)
        oh = np.arange(ot.size, dtype=float)
        om = np.array([(y0 + dt.timedelta(days=int(d))).month - 1 for d in range(ot.size // 24 + 2)])[(oh // 24).astype(int)]
        obs = nights(oh, r["lon"], om, ot, ow)
        (M, mm), (O, oo) = terciles(mod, 3), terciles(obs, 3)
        both = [x for x in mm if x in oo]
        if len(both) < 6:
            print("  too few common months:", r["name"], len(both))
            continue
        M, O = (np.mean([X[i.index(x)] for x in both], 0) for X, i in ((M, mm), (O, oo)))
        tab.append([M, O])
        dc.append((M[0, 0] - O[0, 0]) - (M[2, 0] - O[2, 0]))
        dcf.append((M[0, 1] - M[2, 1]) - (O[0, 1] - O[2, 1]))
        C, _ = terciles(mod, 4)
        cl.append(C.mean(0))
    b = np.array(bud)
    il = np.array([r["land"] for r in rows]) > 0.99
    print(f"night budget at the {il.sum()} stations with land fraction > 0.99: " + ", ".join(f"{n} {x:.1f}" for n, x in zip(
        ("Ts", "tas-Ts", "LWdown", "-LWup", "-H", "-LE", "ground+snow", "wind", "cloud"), b[il].mean(0))))
    print(f"night budget 21-5 h without sun, mean of {len(b)} stations [W/m2, + warms the ground]")
    for n, x in zip(("Ts", "tas-Ts", "LWdown", "-LWup", "-H", "-LE", "from ground and snow", "wind 10 m", "cloud"), b.T):
        print(f"  {n:22s} mean {x.mean():8.2f}  median {np.median(x):8.2f}  range {x.min():.1f} .. {x.max():.1f}")
    T = np.array(tab)  # station, model/obs, third, (min, fall, wind)
    print(f"\nnights sorted by wind, {len(T)} stations; third: calm, middle, windy")
    for n, i in (("minimum - all-night mean", 0), ("evening - minimum", 1), ("wind", 2)):
        for w, k in (("model", 0), ("ISD", 1)):
            x = T[:, k, :, i] - (T[:, k, :, i].mean(1, keepdims=True) if i == 0 else 0)
            print(f"  {n:26s} {w:6s} " + " ".join(f"{v:7.2f}" for v in x.mean(0)))
    e = T[:, 0, :, 0] - T[:, 1, :, 0]
    print("  error of the minimum (model - ISD) calm / middle / windy: " + " / ".join(boot(e[:, i]) for i in range(3)))
    fe = T[:, 0, :, 1] - T[:, 1, :, 1]
    print("  error of the fall evening -> minimum:                     " + " / ".join(boot(fe[:, i]) for i in range(3)))
    print("  PLANNED TEST, error of the minimum, calm - windy:", boot(dc), "K;  positive at", int((np.array(dc) > 0).sum()), "of", len(dc))
    print("  the same for the fall (model - ISD; < 0: the model falls too little on calm nights):", boot(dcf))
    for lab, sel in (("land fraction > 0.9", np.array([r["land"] for r in rows]) > 0.9), ("|lat| > 35", np.abs([r["lat"] for r in rows]) > 35),
                     ("|lat| <= 35", np.abs([r["lat"] for r in rows]) <= 35)):
        if len(dc) == len(rows):
            print(f"    {lab:20s} n {sel.sum():2d}: minimum {boot(np.array(dc)[sel])}, fall {boot(np.array(dcf)[sel])}")
    C = np.array(cl)
    print("model alone, sorted by cloud (clear, middle, cloudy): cloud " + " ".join(f"{v:.2f}" for v in C[:, :, 2].mean(0)) + "; fall "
          + " ".join(f"{v:.2f}" for v in C[:, :, 1].mean(0)))


def ten_metre(ul, t, q, ts, ps, sig, rd, cp, g, z0m, z0h):
    """10 m wind over lowest-level wind for the code's law (surface_flux.rs, profile_fraction), from the state's own fluxes."""
    ri, za, rho, wind = nc.richardson(t, q, ul, 0 * ul, ts, q, ps, sig, rd, cp, g)
    cd, ch = nc.coefficients("louis", za, z0m, z0h, ri)
    us = np.maximum(np.sqrt(cd * wind * ul), 1e-3)  # u*^2 = |tau|/rho = C_D |V| u_L
    wth = ch * wind * (ts - t - g * za / cp)
    il = -nc.KARMAN * g * wth / (t * us ** 3)

    def psi(x):
        n = np.minimum(x, 0)
        y = (1 - 15 * n) ** 0.25
        un = np.log(((1 + y) / 2) ** 2 * (1 + y * y) / 2) - 2 * np.arctan(y) + np.pi / 2
        return np.where(x < 0, un, -4.7 * np.maximum(x, 0))

    f = lambda z: np.log(z / z0m) - psi(z * il) + psi(z0m * il)
    return np.clip(f(10.0) / f(za), 0.02, 1)


def weather(run, name, hour):
    """Hourly field at `hour` (chunks named by their first step of 900 s)."""
    j = json.loads((run / "weather/weather.json").read_text())
    c = next(x for x in j["fields"] if x["name"] == name)
    fs = sorted(glob.glob(str(run / f"weather/{name}/*.npy")))
    st = np.array([int(os.path.basename(x)[:-4]) for x in fs]) / 4.0
    i = np.searchsorted(st, hour, side="right") - 1
    x = np.load(fs[i], mmap_mode="r")
    return np.asarray(x[int(round(hour - st[i]))], float).reshape(j["nlat"], j["nlon"]) / c["scale"] + c["offset"]


def cells(a):
    run = pathlib.Path(a.run)
    meta = json.loads((run / "meta.json").read_text())
    lat, lon, w = (np.asarray(meta["grid"][k]) for k in ("lat", "lon", "weights"))
    pl, sig = meta["planet"], meta["sigma"][-1]
    rd, cp, g = pl["gas_constant"], pl["cp"], pl["gravity"]
    start = float(meta["config"]["climatology"]["start"]) / 900.0  # field names count steps of 900 s
    hs = [int(os.path.basename(f)[2:-4]) for f in glob.glob(str(run / "fields/t_*.npy"))]
    hs = sorted(h for h in hs if h >= start)
    acc = {}
    st = json.loads((run / "stations/stations.json").read_text())["stations"]
    tm = np.load(run / "stations/time.npy") / 3600
    shf, us = np.load(run / "stations/shf.npy"), [np.load(run / f"stations/{k}.npy") for k in ("tauu", "tauv")]
    val, vc = [], []
    for h in hs:
        f = lambda n: np.load(run / f"fields/{n}_{h}.npy", mmap_mode="r").astype(float)
        hour = h / 4.0
        if hour > tm[-1]:
            continue
        t, q, v = (np.asarray(np.load(run / f"fields/{n}_{h}.npy", mmap_mode="r")[-1], float) for n in "tqv")
        ts, ps, land, snw, sic = (np.asarray(f(n)) for n in ("ts", "ps", "land", "snw", "sic"))
        # the run saved no zonal wind at the lowest level: its speed is found from the hourly 10 m wind by inverting the code's own
        # 10 m interpolation; the saved lowest-level v checks it
        ua, va = weather(run, "uas", hour), weather(run, "vas", hour)
        s10 = np.hypot(ua, va)
        u = s10 * 1.4
        for _ in range(80):
            u = 0.5 * u + 0.5 * s10 / ten_metre(u, t, q, ts, ps, sig, rd, cp, g, 0.1, 0.01)
        chk = (land > 0.99) & (abs(va) > 1)
        vc.append(np.c_[(u * va / np.maximum(s10, 1e-6))[chk], v[chk]])
        v = 0 * u
        loc = (hour % 24 + np.degrees(lon) / 15) % 24
        night = ((loc >= 21) | (loc < 5))[None, :]
        z0 = 0.1
        ri, za, rho, wind = nc.richardson(t, q, u, v, ts, q, ps, sig, rd, cp, g)
        cl, cf = (nc.coefficients(x, za, z0, z0 / 10, ri) for x in ("louis", "fhz"))
        cn = nc.coefficients("louis", za, z0, z0 / 10, 0 * ri)[1]
        hh = rho * cp * cl[1] * wind * (ts - t - g * za / cp)
        i = int(round(np.interp(hour, tm, np.arange(tm.size))))
        for k, s in enumerate(st):  # check at stations whose nearest cell is all land
            jj, ii = np.abs(np.degrees(lat) - s["lat"]).argmin(), int(round((s["lon"] % 360) / np.degrees(lon[1]))) % lon.size
            if land[jj, ii] > 0.99 and night[0, ii] and tm[min(i, tm.size - 1)] == hour:
                val.append([hh[jj, ii], shf[i, k], np.sqrt(cl[0][jj, ii]) * wind[jj, ii], (np.hypot(us[0][i, k], us[1][i, k]) / rho[jj, ii]) ** 0.5])
        sel = night & (land > 0.99) & (np.abs(np.degrees(lat))[:, None] < 66)
        W = (w[:, None] * np.ones(ts.shape))[sel]
        sg = nc.SB * ts ** 4
        kg = INERTIA * np.sqrt(np.pi / 36000.0) / 2  # W m-2 K-1: response of the soil surface to a flux step held for 10 h
        dT = {}
        for law, c in (("louis", cl[1]), ("fhz", cf[1]), ("none", 0 * cl[1]), ("neutral", cn)):
            # frozen air and LWdown, ground answering with kg: change of T_s against the present state, coefficient iterated with Ri
            x = np.zeros_like(ts)
            for _ in range(60):
                tt = ts + x
                r2 = nc.richardson(t, q, u, v, tt, q, ps, sig, rd, cp, g)[0]
                cc = 0 * r2 if law == "none" else cn if law == "neutral" else nc.coefficients(law, za, z0, z0 / 10, r2)[1]
                res = -rho * cp * cc * wind * (tt - t - g * za / cp) + hh - kg * x - nc.SB * tt ** 4 + sg
                x = x + 0.5 * res / (kg + 4 * nc.SB * tt ** 3 + rho * cp * cc * wind)
            dT[law] = x
        for n, z in (("w", None), ("ri", ri), ("wind", wind), ("inv", t - ts), ("h", hh), ("cl", cl[1]), ("cf", cf[1]), ("cn", cn), ("g", rho * cp * cl[1] * wind), ("ts", ts),
                     ("infinite", t + g * za / cp - ts), *dT.items()):
            acc.setdefault(n, []).append(W if n == "w" else z[sel])
    A = {k: np.concatenate(v) for k, v in acc.items()}
    vc = np.concatenate(vc)
    print(f"\ncheck of the lowest-level wind: v from the 10 m wind against saved v, land, |v10| > 1 m/s: median ratio {np.median(vc[:, 0] / vc[:, 1]):.3f}, r {np.corrcoef(vc.T)[0, 1]:.3f}")
    val = np.array(val)
    s = val[:, 1] < -5
    print(f"\ncheck of the recomputed exchange at stations (nearest cell, all land, night): n {len(val)}, H recomputed/saved median {np.median(val[s, 0] / val[s, 1]):.2f} (saved H < -5, n {s.sum()}),"
          f" mean {val[:, 0].mean():.1f} against {val[:, 1].mean():.1f}; u* median ratio {np.median(val[:, 2] / val[:, 3]):.2f}")
    W = A["w"]
    m = lambda x, z=slice(None): nc.wmean(x[z], W[z])
    p = nc.wquant(A["ri"], W, (0.1, 0.25, 0.5, 0.75, 0.9))
    print(f"land cells in local night, |lat| < 66 (snapshots at 00 UTC: only about 45 W to 75 E), {W.size} cell-times: Ts {m(A['ts']):.1f}, T_L-Ts {m(A['inv']):+.2f} K, wind_L {m(A['wind']):.1f} m/s, H {m(A['h']):.1f} W/m2, rho cp C_H V {m(A['g']):.1f}")
    print("  Ri p10/25/50/75/90 " + " ".join(f"{x:.3f}" for x in p) + f"; share stable {m(A['ri'] > 0):.2f}, Ri > 0.25 {m(A['ri'] > 0.25):.2f}, > 1 {m(A['ri'] > 1):.2f}")
    print(f"  C_H*1e3 neutral {1e3 * m(A['cn']):.2f} louis {1e3 * m(A['cl']):.2f} fhz {1e3 * m(A['cf']):.2f}")
    print("  frozen air, change of T_s [K]: " + ", ".join(f"{k} {m(A[k]):+.2f}" for k in ("louis", "fhz", "none", "neutral", "infinite")))
    for lo, hi in ((-99, 0), (0, 0.1), (0.1, 0.25), (0.25, 0.5), (0.5, 1), (1, 1e9)):
        z = (A["ri"] > lo) & (A["ri"] <= hi)
        print(f"    Ri {lo:5} .. {hi:5}: share {W[z].sum() / W.sum():.2f}  H {m(A['h'], z):6.1f}  T_L-Ts {m(A['inv'], z):+5.2f}  wind {m(A['wind'], z):4.1f}  dTs fhz {m(A['fhz'], z):+5.2f} none {m(A['none'], z):+5.2f}")
    np.savez(os.path.join(os.environ.get("NC_OUT", "/tmp"), "earth_ri.npz"), ri=A["ri"], w=W, wind=A["wind"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--run", default=str(TCM / "out/q56/gate_view"))
    p.add_argument("--isd", default=str(MAPS / "out/isd"))
    p.add_argument("--rows", default=str(MAPS / "out/final/gate/dtr/rows.json"))
    a = p.parse_args()
    stations(a)
    cells(a)
