#!/usr/bin/env python3
"""Why the gate Earth's surface gives so little sensible heat (docs/plans/surface-heat-split.md).

Saved output only. Parts, each its own call so that slow ones run side by side:

  sea RUN K N     hourly sea state of RUN (gate, q142, q146), part K of N: the model's own exchange law
                  (crates/toyclim-core/src/physics/surface_flux.rs) on the saved 2 m / 10 m state, the ocean
                  formula of CAM 3.0 (NCAR/TN-464, section 4.10.2, eqs. 4.439-4.447; transcribed from the
                  report) and COARE 3.5 (NOAA PSL's own code, MIT licence, read from --coare).
  station         the same for the hourly station in the open tropical Pacific, against its saved flux.
  sea-report      tables of A.
  icoads          B: the model beside ICOADS (ships and buoys).

Results are npz/json files under out/surface-heat/.
"""
import glob
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f"{ROOT}/out/surface-heat"
RUNS = {
    "gate": ("/home/blue-whale/Projects/ToyClimateModel/out/q56/gate_view", 2191.5, 2556.75),
    "q142": ("/home/blue-whale/Projects/tcm-wt-maps/out/q142/years", 2556.75, 3287.25),
    "q146": ("/home/blue-whale/Projects/tcm-wt-maps/out/q146/years", 2556.75, 3287.25),
}
YEAR = 365.25
G, RD, CP, LV, K = 9.80616, 287.04, 1004.64, 2.5e6, 0.4
SIGMA_L = 0.9925468
SALT = 0.98


# --- saved output -----------------------------------------------------------------------
def meta(run):
    return json.load(open(f"{RUNS[run][0]}/meta.json"))


def weights(run="gate"):
    w = np.repeat(np.array(meta(run)["grid"]["weights"])[:, None], 128, 1)
    return w / w.sum()


def latlon(run="gate"):
    g = meta(run)["grid"]
    return np.degrees(g["lat"]), np.degrees(g["lon"])


def clim(run, name, monthly=True):
    return np.load(f"{RUNS[run][0]}/climatology/{'monthly' if monthly else 'mean'}_{name}.npy").astype(float)


def field_times(run, name):
    """5-daily files of `name`: day (dt = 900 s) and path, inside the scored window."""
    _, t0, t1 = RUNS[run]
    r = []
    for f in glob.glob(f"{RUNS[run][0]}/fields/{name}_[0-9]*.npy"):
        d = int(f.rsplit("_", 1)[1][:-4]) * 900 / 86400
        r.append((d, f))
    return sorted(r)


def static(run, name):
    return np.load(field_times(run, name)[0][1]).astype(float)


def classes(run="gate"):
    """Monthly masks [month, lat, lon] of sea, ice, land, coast (plan, section Mask)."""
    fl = static(run, "land")
    sic = clim(run, "sic")
    sea = (fl == 0) & (sic < 0.01)
    ice = (fl == 0) & (sic >= 0.01)
    land = np.broadcast_to(fl >= 0.99, sic.shape)
    return {"sea": sea, "ice": ice, "land": land, "coast": ~(sea | ice | land)}


def weather(run, name, sel):
    """Hourly field `name` at the record numbers `sel` (offset removed); days of the records."""
    d = f"{RUNS[run][0]}/weather"
    info = json.load(open(f"{d}/weather.json"))
    fi = next(f for f in info["fields"] if f["name"] == name)
    out, days, n = [], [], 0
    for f in sorted(glob.glob(f"{d}/{name}/*.npy")):
        a = np.load(f, mmap_mode="r")
        first = int(os.path.basename(f)[:-4])
        s = sel[(sel >= n) & (sel < n + len(a))] - n
        out.append(np.asarray(a[s], dtype=np.float64) / fi["scale"] + fi["offset"])
        days.append((first + 4 * s) * 900 / 86400)
        n += len(a)
    return np.concatenate(out), np.concatenate(days)


def n_records(run):
    d = f"{RUNS[run][0]}/weather/tas"
    return sum(np.load(f, mmap_mode="r").shape[0] for f in glob.glob(d + "/*.npy"))


# --- thermodynamics of the model (condensation.rs, ifs_mixed, over liquid above 0 degC) ---
def qsat(t, p):
    ew = 611.21 * np.exp(17.502 * (t - 273.16) / (t - 32.19))
    ei = 611.21 * np.exp(22.587 * (t - 273.16) / (t + 0.7))
    x = np.clip((t - 250.16) / 23.0, 0, 1) ** 2
    e = np.minimum(x * ew + (1 - x) * ei, 0.5 * p)
    eps = RD / 461.5
    return eps * e / (p - (1 - eps) * e)


# --- the model's exchange law -------------------------------------------------------------
def psi_m(z):
    x = (1 - 15 * np.minimum(z, 0)) ** 0.25
    u = np.log(((1 + x) / 2) ** 2 * (1 + x * x) / 2) - 2 * np.arctan(x) + np.pi / 2
    return np.where(z < 0, u, -4.7 * z)


def psi_h(z):
    y = np.sqrt(1 - 9 * np.minimum(z, 0))
    return np.where(z < 0, 2 * np.log((1 + y) / 2), -4.7 * z / 0.74)


def frac(z, za, z0, il, psi):
    f = lambda zz: np.log(zz / z0) - psi(zz * il) + psi(z0 * il)
    a, b = f(z), f(za)
    return np.where((a > 0) & (b > 0), np.clip(a / np.where(b > 0, b, 1), 0, 1), 0)


def louis(ri, cn, zz, cs):
    c = cs * cn * 9.4 * np.sqrt(zz)
    n = np.minimum(ri, 0)
    return np.where(ri < 0, 1 - 9.4 * n / (1 + c * np.sqrt(-n)), 1 / (1 + 4.7 * np.maximum(ri, 0)) ** 2)


def model_law(ts, tas, huss, u10, ps, n=25):
    """The model's fluxes over open water from its saved 2 m temperature and humidity and 10 m
    wind: the lowest-level state that the model's own profile functions attach to them, and the
    flux of the bulk law there. Returns H, LE [W m-2], theta_L (referred to the ground), q_L, U_L,
    z_L, u*, 1/L."""
    qs = SALT * qsat(ts, ps)
    th2 = tas + G * 2 / CP
    il = np.zeros_like(ts)
    us = 0.035 * np.maximum(u10, 0.5)
    tl, ql = th2 - 0.6, huss.copy()
    for _ in range(n):
        tv = tl * (1 + 0.608 * ql)
        za = RD * tv / G * np.log(1 / SIGMA_L)
        z0 = np.maximum(1.5e-5, 0.018 * us * us / G)
        rh = np.maximum(frac(2.0, za, z0, il, psi_h), 0.05)
        rm = np.maximum(frac(10.0, za, z0, il, psi_m), 0.05)
        thl = ts + (th2 - ts) / rh
        ql = qs + (huss - qs) / rh
        ul = u10 / rm
        tl = thl - G * za / CP
        w = np.sqrt(ul * ul + 1)
        sva, svs = CP * tl * (1 + 0.608 * ql) + G * za, CP * ts * (1 + 0.608 * qs)
        ri = G * za * (sva - svs) / (svs * w * w)
        cn = (K / np.log(za / z0)) ** 2
        cd, ch = cn * louis(ri, cn, za / z0, 7.4), cn * louis(ri, cn, za / z0, 5.3)
        rho = ps * SIGMA_L / (RD * tl * (1 + 0.608 * ql))
        wt, wq = ch * w * (ts - thl), ch * w * (qs - ql)
        us = 0.5 * us + 0.5 * np.sqrt(cd * w * ul)
        il_new = -K * G * (wt + 0.608 * tl * wq) / (tl * (1 + 0.608 * ql) * np.maximum(us, 1e-3) ** 3)
        il = 0.5 * il + 0.5 * il_new
    return dict(h=rho * CP * wt, le=rho * LV * wq, thl=thl, ql=ql, ul=ul, za=za, us=us, il=il, ch=ch * w)


def model_profile(s, ts, qs, z):
    """Air temperature, humidity and wind of the model at height z from its own functions."""
    z0 = np.maximum(1.5e-5, 0.018 * s["us"] ** 2 / G)
    rh, rm = frac(z, s["za"], z0, s["il"], psi_h), frac(z, s["za"], z0, s["il"], psi_m)
    return ts + (s["thl"] - ts) * rh - G * z / CP, qs + (s["ql"] - qs) * rh, s["ul"] * rm


# --- CAM 3.0 ocean formula (TN-464, 4.10.2) --------------------------------------------------
def cam3_law(ts, tair, q, u, z, ps, n=12):
    """Fluxes from air temperature, humidity and wind all at height z [m] (scalar or array)."""
    qs = SALT * qsat(ts, ps)
    th = tair + G * z / CP
    u = np.maximum(u, 0.5)
    dth, dq = th - ts, q - qs
    zet = np.zeros_like(ts)
    u10 = u.copy()
    for _ in range(n):
        x = (1 - 16 * np.minimum(zet, 0)) ** 0.25
        pm = np.where(zet < 0, 2 * np.log(0.5 * (1 + x)) + np.log(0.5 * (1 + x * x)) - 2 * np.arctan(x) + np.pi / 2, -5 * zet)
        ph = np.where(zet < 0, 2 * np.log(0.5 * (1 + x * x)), -5 * zet)
        c10 = 0.0027 / u10 + 0.000142 + 0.0000764 * u10
        z0m = 10 * np.exp(-K / np.sqrt(c10))
        z0h = np.where(zet > 0, 2.2e-9, 4.9e-5)
        sm = K / (np.log(z / z0m) - pm)
        cd = sm * sm
        ch = sm * K / (np.log(z / z0h) - ph)
        ce = sm * K / (np.log(z / 9.5e-5) - ph)
        us = np.sqrt(cd) * u
        ths, qst = ch * u * dth / us, ce * u * dq / us
        zn = K * G * z / us ** 2 * (ths / (th * (1 + 0.606 * q)) + qst / (1 / 0.606 + q))
        zet = np.clip(0.5 * zet + 0.5 * zn, -10, 10)
        u10 = np.maximum(0.5, u / (1 + np.sqrt(c10) / K * (np.log(z / 10) - pm)))
    rho = ps / (RD * tair * (1 + 0.608 * q))
    return -rho * CP * ch * u * dth, -rho * LV * ce * u * dq


def coare():
    p = f"{OUT}/papers/coare"
    if p not in sys.path:
        sys.path.append(p)
    import coare35vn as c

    return c.coare35vn


def coare_law(ts, tair, q, u, z, ps, rs, rl, jcool, zu=None):
    """COARE 3.5. Humidity goes in as relative humidity after its own Buck formula."""
    c = coare()
    import meteo

    pmb = ps / 100
    esat = meteo.qsat(tair - 273.15, pmb)  # mb
    ev = q * pmb / (0.622 + 0.378 * q)
    with np.errstate(all="ignore"):
        a = c(np.maximum(u, 0.3), tair - 273.15, 100 * ev / esat, ts - 273.15, P=pmb, Rs=rs, Rl=rl, zu=float(zu or z), zt=float(z), zq=float(z), jcool=jcool)
    return a[:, 2], a[:, 3]


# --- A ----------------------------------------------------------------------------------------
def sst_at(run, days):
    ft = field_times(run, "tos")
    d = np.array([x[0] for x in ft])
    a = np.stack([np.load(x[1]) for x in ft]).astype(float)
    i = np.clip(np.searchsorted(d, days) - 1, 0, len(d) - 2)
    f = np.clip((days - d[i]) / (d[i + 1] - d[i]), 0, 1)[:, None, None]
    return a[i] * (1 - f) + a[i + 1] * f


NAMES = ["h_mod", "le_mod", "h_cam2", "le_cam2", "h_camL", "le_camL", "h_co0", "le_co0", "h_co1", "le_co1",
         "dt2", "dt10", "dt20", "dtL", "dq2", "dq10", "dq20", "dqL", "u10", "u20", "uL", "za", "ch",
         "udt10", "udq10", "stable"]


def sea(run, k, n):
    t0, t1 = RUNS[run][1:]
    nrec = n_records(run)
    step = 5 if run == "gate" else 10 + 1  # coprime with 24: every hour of the day is sampled
    sel = np.arange(0, nrec, step)
    allsel = sel[k::n]
    cls = classes(run)
    acc = np.zeros((len(NAMES), 12, 64, 128))
    cnt = np.zeros((12, 64, 128))
    rs, rl = clim(run, "rsds"), clim(run, "rlds")
    orog = static(run, "orog")
    for part in np.array_split(allsel, max(1, len(allsel) // 40)):
        tas, days = weather(run, "tas", part)
        ok = (days > t0) & (days <= t1)
        if not ok.any():
            continue
        part, tas, days = part[ok], tas[ok], days[ok]
        get = lambda v: weather(run, v, part)[0]
        huss, u, v, psl = get("huss"), get("uas"), get("vas"), get("psl")
        sst = sst_at(run, days)
        mon = np.minimum(((days / YEAR) % 1 * 12).astype(int), 11)
        m = cls["sea"][mon]
        idx = np.nonzero(m)
        o = orog[idx[1], idx[2]]
        ts, ta, q, w = sst[m], tas[m], huss[m], np.hypot(u, v)[m]
        ps = psl[m] * np.exp(-G * o / (RD * ta))
        s = model_law(ts, ta, q, w, ps)
        qs = SALT * qsat(ts, ps)
        r = {"h_mod": s["h"], "le_mod": s["le"], "za": s["za"], "ch": s["ch"], "stable": (s["il"] > 0) * 1.0}
        for z in (2, 10, 20):
            t, qq, uu = model_profile(s, ts, qs, float(z))
            r[f"dt{z}"], r[f"dq{z}"] = ts - t, qs - qq
            if z >= 10:
                r[f"u{z}"] = uu
            if z == 10:
                r["udt10"], r["udq10"] = uu * (ts - t), uu * (qs - qq)
                r["h_cam2"], r["le_cam2"] = cam3_law(ts, t, qq, uu, 10.0, ps)
                a, b = rs[mon[idx[0]], idx[1], idx[2]], rl[mon[idx[0]], idx[1], idx[2]]
                r["h_co0"], r["le_co0"] = coare_law(ts, t, qq, uu, 10.0, ps, a, b, 0)
                r["h_co1"], r["le_co1"] = coare_law(ts, t, qq, uu, 10.0, ps, a, b, 1)
        tl = s["thl"] - G * s["za"] / CP
        r["dtL"], r["dqL"], r["uL"] = ts - tl, qs - s["ql"], s["ul"]
        r["h_camL"], r["le_camL"] = cam3_law(ts, tl, s["ql"], s["ul"], s["za"], ps)
        flat = np.ravel_multi_index((mon[idx[0]], idx[1], idx[2]), cnt.shape)
        good = np.all([np.isfinite(r[x]) for x in NAMES], axis=0)
        cnt += np.bincount(flat[good], minlength=cnt.size).reshape(cnt.shape)
        for i, x in enumerate(NAMES):
            acc[i] += np.bincount(flat[good], r[x][good], minlength=cnt.size).reshape(cnt.shape)
        r["bad"] = (~good).sum()
        if r["bad"]:
            print("not finite:", r["bad"], "of", len(good), flush=True)
    os.makedirs(OUT, exist_ok=True)
    np.savez_compressed(f"{OUT}/sea_{run}_{k}of{n}.npz", acc=acc, cnt=cnt)


def sea_load(run):
    fs = glob.glob(f"{OUT}/sea_{run}_*of*.npz")
    n = int(fs[0].rsplit("of", 1)[1][:-4])
    assert len(fs) == n, fs
    acc = sum(np.load(f)["acc"] for f in fs)
    cnt = sum(np.load(f)["cnt"] for f in fs)
    with np.errstate(all="ignore"):
        return {x: acc[i] / cnt for i, x in enumerate(NAMES)}, cnt


def station():
    d = f"{RUNS['gate'][0]}/stations"
    st = json.load(open(f"{d}/stations.json"))["stations"]
    i = [s["name"] for s in st].index("tropical_pacific")
    g = lambda v: np.load(f"{d}/{v}.npy")[:, i].astype(float)
    s = model_law(g("ts"), g("tas"), g("huss"), np.hypot(g("uas"), g("vas")), g("ps"))
    for a, b in (("h", "shf"), ("le", "lhf")):
        x, y = s[a], g(b)
        print(f"{b}: saved {y.mean():.2f}, model law on the saved state {x.mean():.2f}, rms difference {np.sqrt(((x-y)**2).mean()):.2f}, r {np.corrcoef(x,y)[0,1]:.4f}")


def mean(x, w):
    return float(np.nansum(x * w) / np.sum(w * np.isfinite(x)))


def sea_report(run):
    r, cnt = sea_load(run)
    lat, _ = latlon()
    sea_m = classes(run)["sea"]
    wt = weights() / 12
    shf, lhf = clim(run, "shf"), clim(run, "lhf")
    bands = [("60S-60N", -60, 60), ("60S-40S", -60, -40), ("40S-20S", -40, -20), ("20S-20N", -20, 20), ("20N-40N", 20, 40), ("40N-60N", 40, 60), ("all sea", -90, 90)]
    print(run, "sea; saved flux | model law | CAM3 at 10 m | CAM3 at lowest level | COARE3.5 SST=skin | COARE3.5 cool skin")
    for nm, a, b in bands:
        w = wt * sea_m * ((lat > a) & (lat < b))[None, :, None] * (cnt > 0)
        row = [mean(shf, w)] + [mean(r[x], w) for x in ("h_mod", "h_cam2", "h_camL", "h_co0", "h_co1")]
        rol = [mean(lhf, w)] + [mean(r[x], w) for x in ("le_mod", "le_cam2", "le_camL", "le_co0", "le_co1")]
        print(f"{nm:8s} area {w.sum():.3f} H " + " ".join(f"{x:6.1f}" for x in row) + "  LE " + " ".join(f"{x:6.1f}" for x in rol))
        print("          " + " ".join(f"{x}={mean(r[x], w) * (1e3 if x.startswith('dq') else 1):.2f}" for x in ("dt2", "dt10", "dt20", "dtL", "dq2", "dq10", "dq20", "dqL", "u10", "uL", "za", "stable")))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "sea":
        sea(a[1], int(a[2]), int(a[3]))
    elif a[0] == "station":
        station()
    elif a[0] == "sea-report":
        sea_report(a[1])
