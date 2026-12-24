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


def law_variants(ts, s, ps):
    """The model's law on the lowest-level state with one ingredient exchanged at a time: `lp` =
    the thermal roughness of Large & Pond (CAM 3.0) in place of z0h = z0m, Louis kept; `mo` = the
    Monin-Obukhov functions of CAM 3.0 in place of Louis (1979), z0h = z0m kept. Sensible, latent."""
    qs = SALT * qsat(ts, ps)
    za, ul, q = s["za"], s["ul"], s["ql"]
    tl = s["thl"] - G * za / CP
    w = np.sqrt(ul * ul + 1)
    rho = ps * SIGMA_L / (RD * tl * (1 + 0.608 * q))
    z0 = np.maximum(1.5e-5, 0.018 * s["us"] ** 2 / G)
    sva, svs = CP * tl * (1 + 0.608 * q) + G * za, CP * ts * (1 + 0.608 * qs)
    ri = G * za * (sva - svs) / (svs * w * w)
    lm = np.log(za / z0)
    f = louis(ri, (K / lm) ** 2, za / z0, 5.3)
    lh = np.log(za / np.where(ri > 0, 2.2e-9, 4.9e-5))
    lq = np.log(za / 9.5e-5)
    a = rho * w * K * K * f / lm
    lp = (a / lh * CP * (ts - s["thl"]), a / lq * LV * (qs - q))
    zet = np.zeros_like(ts)
    for _ in range(12):
        x = (1 - 16 * np.minimum(zet, 0)) ** 0.25
        pm = np.where(zet < 0, 2 * np.log(0.5 * (1 + x)) + np.log(0.5 * (1 + x * x)) - 2 * np.arctan(x) + np.pi / 2, -5 * zet)
        ph = np.where(zet < 0, 2 * np.log(0.5 * (1 + x * x)), -5 * zet)
        sm, sh = K / (lm - pm), K / (lm - ph)
        us = np.maximum(sm * w, 1e-3)
        b = -(sh * (ts - s["thl"]) + 0.608 * tl * sh * (qs - q)) / (tl * (1 + 0.608 * q))
        zet = np.clip(0.5 * zet + 0.5 * K * G * za * b / us**2, -10, 10)
    c = rho * w * sm * sh
    return lp, (c * CP * (ts - s["thl"]), c * LV * (qs - q))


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
         "udt10", "udq10", "stable", "h_lp", "le_lp", "h_mo", "le_mo",
         "h_mod_s", "h_cam2_s", "h_co0_s", "h_lp_s", "h_mo_s", "le_mod_s", "le_cam2_s", "le_co0_s"]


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
        (r["h_lp"], r["le_lp"]), (r["h_mo"], r["le_mo"]) = law_variants(ts, s, ps)
        for x in ("h_mod", "h_cam2", "h_co0", "h_lp", "h_mo", "le_mod", "le_cam2", "le_co0"):
            r[x + "_s"] = r[x] * r["stable"]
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


# --- B ----------------------------------------------------------------------------------------
YEARS = range(1997, 2007)


def to_t42(a, la, lo, w=None):
    """Area means over the T42 cells of [month, la, lo] values on a regular grid (nan = missing).
    Each fine cell goes to the T42 cell its centre lies in. Returns mean and covered share."""
    lat, lon = latlon()
    edge = np.concatenate([[90], (lat[1:] + lat[:-1]) / 2, [-90]])
    i = np.clip(np.searchsorted(-edge, -la, side="right") - 1, 0, 63)
    j = np.round((lo % 360) / 2.8125).astype(int) % 128
    ii, jj = np.meshgrid(i, j, indexing="ij")
    f = (ii * 128 + jj).ravel()
    ca = np.repeat(np.cos(np.radians(la))[:, None], len(lo), 1).ravel()
    out, cov = np.full((len(a), 8192), np.nan), np.zeros((len(a), 8192))
    tot = np.bincount(f, ca, 8192)
    for m in range(len(a)):
        x = a[m].ravel()
        ok = np.isfinite(x)
        n = np.bincount(f[ok], ca[ok], 8192)
        with np.errstate(all="ignore"):
            out[m] = np.bincount(f[ok], ca[ok] * x[ok], 8192) / n
            cov[m] = n / tot
    return out.reshape(-1, 64, 128), cov.reshape(-1, 64, 128)


def nocs():
    """Monthly climatology 1997-2006 of NOCS v2.0 on the T42 grid. Fluxes made positive upward."""
    import netCDF4

    f = f"{OUT}/nocs_t42.npz"
    if os.path.exists(f):
        return dict(np.load(f))
    raw = {}
    for v in ("at", "sst", "qair", "wspd", "shf", "lhf"):
        for k in (v, v + "_err_bias", v + "_qflag"):
            st = []
            for y in YEARS:
                d = netCDF4.Dataset(f"{OUT}/ref/nocs/nocs_v2_0_{v}_{y}.nc")
                x = np.ma.filled(d[k][:].astype(float), np.nan)
                x[np.abs(x) > 1e4] = np.nan
                st.append(x)
                la, lo = d["lat"][:].data.astype(float), d["lon"][:].data.astype(float)
            raw[k] = np.nanmean(st, axis=0) if not k.endswith("flag") else np.nanmean(st, axis=0)
    ps = 1.013e5
    raw["qs"] = 1e3 * SALT * qsat(raw["sst"] + 273.15, ps)
    raw["dt"], raw["dq"] = raw["sst"] - raw["at"], raw["qs"] - raw["qair"]
    raw["shf"], raw["lhf"] = -raw["shf"], -raw["lhf"]
    r = {}
    for k, x in raw.items():
        r[k], c = to_t42(x, la, lo)
        r["cov"] = np.minimum(r.get("cov", 1), c)
    np.savez_compressed(f, **r)
    return r


def icoads():
    """ICOADS 2 degree enhanced, 1991-2020 monthly climatology on the T42 grid; a 2 degree cell
    counts in a calendar month if at least 5 of the 30 years have a value."""
    import netCDF4

    f = f"{OUT}/icoads_t42.npz"
    if os.path.exists(f):
        return dict(np.load(f))
    r, raw = {}, {}
    for v in ("smina", "qsminq", "wspd", "sflx", "lflx"):
        d = netCDF4.Dataset(f"{OUT}/ref/icoads/{v}.mean.nc")
        k = 12 * 191  # January 1991
        t = netCDF4.num2date(d["time"][k], d["time"].units)
        assert (t.year, t.month) == (1991, 1), t
        name = [x for x in d.variables if d.variables[x].ndim == 3][0]
        x = np.ma.filled(d[name][k : k + 360].astype(float), np.nan).reshape(30, 12, 90, 180)
        n = np.isfinite(x).sum(0)
        raw[v] = np.where(n >= 5, np.nanmean(x, axis=0), np.nan)
        la, lo = d["lat"][:].data.astype(float), d["lon"][:].data.astype(float)
    ok = np.all([np.isfinite(x) for x in raw.values()], axis=0)
    for v, x in raw.items():
        r[v], r["cov"] = to_t42(np.where(ok, x, np.nan), la, lo)
    np.savez_compressed(f, **r)
    return r


def icoads_report(run):
    r, cnt = sea_load(run)
    o = icoads()
    m = classes(run)["sea"] & (cnt > 0) & (o["cov"] > 0.3)
    wt = weights() / 12
    print(f"{run}: model at 2, 10, 20 m, lowest level | ICOADS 1991-2020, ship height; same cells and months")
    for nm, a, b, c, d in REGIONS:
        w = wt * m * region(a, b, c, d)
        M = lambda x: mean(x, w)
        print(f"{nm:8s} area {w.sum():.3f} SST-T " + " ".join(f"{M(r[x]):5.2f}" for x in ("dt2", "dt10", "dt20", "dtL")) + f" |{M(o['smina']):5.2f}   qs-q "
              + " ".join(f"{1e3*M(r[x]):5.2f}" for x in ("dq2", "dq10", "dq20", "dqL")) + f" |{M(o['qsminq']):5.2f}   U10, U20 {M(r['u10']):5.2f} {M(r['u20']):5.2f} |{M(o['wspd']):5.2f}"
              + f"   U dT {M(r['udt10']):5.1f} |{M(o['sflx']):5.1f}  U dq {1e3*M(r['udq10']):5.1f} |{M(o['lflx']):5.1f}")


def ledger(run):
    cl = classes(run)
    wt = weights() / 12
    shf, lhf = clim(run, "shf"), clim(run, "lhf")
    print(run, "class, share of the globe, sensible and latent mean, contribution to the global mean")
    for k, m in cl.items():
        w = wt * m
        print(f"  {k:6s} {w.sum():.3f}  H {mean(shf, w):6.2f}  LE {mean(lhf, w):6.2f}   {np.sum(shf*w):6.2f} {np.sum(lhf*w):6.2f}")
    fl = static(run, "land")
    a = 12 * (wt * fl).sum()
    print(f"  global H {np.sum(shf*wt):.2f} LE {np.sum(lhf*wt):.2f}; weighted by land fraction (coast flux shared alike): land {np.sum(shf*wt*fl)/a:.2f} / {np.sum(lhf*wt*fl)/a:.2f}, water {np.sum(shf*wt*(1-fl))/(1-a):.2f} / {np.sum(lhf*wt*(1-fl))/(1-a):.2f}, land share {a:.4f}")


def ncep(name):
    """NCEP/NCAR reanalysis flux, monthly 1991-2020, on the T42 grid (a model product). Upward positive."""
    import netCDF4

    raw = "/home/blue-whale/Projects/ToyClimateModel/reference/raw"
    d = netCDF4.Dataset(glob.glob(f"{raw}/ncep_{name}/*.nc")[0])
    return to_t42(np.ma.filled(d[name][:].astype(float), np.nan), d["lat"][:].data.astype(float), d["lon"][:].data.astype(float))[0]


def ncep_report(run="gate"):
    h, e = ncep("shtfl"), ncep("lhtfl")
    wt, fl = weights() / 12, static(run, "land")
    print("NCEP/NCAR (reanalysis, not observed): global H", round(mean(h, wt * np.ones_like(h)), 1), "LE", round(mean(e, wt * np.ones_like(e)), 1))
    for k, m in classes(run).items():
        print(f"  {k:6s} H {mean(h, wt * m):6.1f} LE {mean(e, wt * m):6.1f}")
    m = classes(run)["sea"] * region(-60, 60)
    print(f"  sea 60S-60N H {mean(h, wt * m):6.1f} LE {mean(e, wt * m):6.1f}")


def figure_sea():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    r, cnt = sea_load("gate")
    o, ic = nocs(), icoads()
    m = classes("gate")["sea"] & (cnt > 0) & (o["cov"] > 0.5)
    mi = m & (ic["cov"] > 0.3)
    lat, _ = latlon()
    z = lambda x, k=m: np.array([np.nanmean(np.where(k, x, np.nan)[:, j][k[:, j]]) if k[:, j].sum() > 60 else np.nan for j in range(64)])
    C = {"model": "#257de0", "nocs": "#f47230", "ic": "#00b894", "law": "#f2a600"}
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#8a8984", "text.color": "#0b0b0b"})
    f, ax = plt.subplots(2, 2, figsize=(10, 7), sharex=True, facecolor="#ffffff")
    law_h, law_e = (r["h_cam2"] + r["h_co0"]) / 2, (r["le_cam2"] + r["le_co0"]) / 2
    P = [("Sea surface minus air temperature, 10 m [K]", [(r["dt10"], "model", m, "-"), (o["dt"], "nocs", m, "-"), (ic["smina"], "ic", mi, "--")]),
         ("Saturation minus air humidity, 10 m [g/kg]", [(1e3 * r["dq10"], "model", m, "-"), (o["dq"], "nocs", m, "-"), (ic["qsminq"], "ic", mi, "--")]),
         ("Sensible heat, upward [W m$^{-2}$]", [(clim("gate", "shf"), "model", m, "-"), (o["shf"], "nocs", m, "-"), (law_h, "law", m, "-.")]),
         ("Latent heat, upward [W m$^{-2}$]", [(clim("gate", "lhf"), "model", m, "-"), (o["lhf"], "nocs", m, "-"), (law_e, "law", m, "-.")])]
    L = {"model": "model (gate Earth, year 7)", "nocs": "NOCS v2.0, ships, corrected, 10 m, 1997-2006", "ic": "ICOADS, raw, ship height, 1991-2020",
         "law": "published laws (CAM 3.0, COARE 3.5) on the model's state"}
    seen = {}
    for a, (t, ls) in zip(ax.flat, P):
        a.set_facecolor("#ffffff")
        for x, k, mm, st in ls:
            seen[k] = a.plot(lat, z(x, mm), st, color=C[k], lw=2)[0]
        a.axhline(0, color="#8a8984", lw=0.8)
        a.grid(color="#e6e5e0", lw=0.6)
        a.set_title(t, loc="left", fontsize=10)
        a.set_xlim(-60, 60)
        a.set_xticks(range(-60, 61, 20), ["60S", "40S", "20S", "0", "20N", "40N", "60N"])
    f.suptitle("Ice-free open sea, year mean by latitude", x=0.01, ha="left", fontsize=11)
    f.legend([seen[k] for k in L], [L[k] for k in L], loc="lower center", ncol=2, frameon=False)
    f.tight_layout(rect=(0, 0.07, 1, 1))
    f.savefig(f"{ROOT}/docs/figures/surface_heat_sea.png", dpi=110)


def laws_report(run):
    """Law term by stability, and the model's law with one ingredient exchanged."""
    r, cnt = sea_load(run)
    m = classes(run)["sea"] & (cnt > 0)
    wt = weights() / 12
    print(run, "H by stability (contribution to the regional mean; stable share first) and variants of the model's law")
    for nm, a, b, c, d in REGIONS:
        w = wt * m * region(a, b, c, d)
        M = lambda x: mean(r[x], w)
        print(f"{nm:8s} stable {M('stable'):.2f}  stable part: model {M('h_mod_s'):6.1f} CAM3 {M('h_cam2_s'):6.1f} COARE {M('h_co0_s'):6.1f} | L&P roughness {M('h_lp_s'):6.1f} MO functions {M('h_mo_s'):6.1f}"
              f"   unstable part: model {M('h_mod')-M('h_mod_s'):5.1f} CAM3 {M('h_cam2')-M('h_cam2_s'):5.1f} COARE {M('h_co0')-M('h_co0_s'):5.1f} | L&P {M('h_lp')-M('h_lp_s'):5.1f} MO {M('h_mo')-M('h_mo_s'):5.1f}"
              f"   LE model {M('le_mod'):.1f} L&P {M('le_lp'):.1f} MO {M('le_mo'):.1f}")


REGIONS = [("60S-60N", -60, 60, 0, 360), ("60S-40S", -60, -40, 0, 360), ("40S-20S", -40, -20, 0, 360),
           ("20S-20N", -20, 20, 0, 360), ("20N-40N", 20, 40, 0, 360), ("40N-60N", 40, 60, 0, 360),
           ("40S-60N", -40, 60, 0, 360)]


def region(a, b, c=0, d=360):
    lat, lon = latlon()
    return ((lat > a) & (lat < b))[:, None] & ((lon >= c) & (lon < d))[None, :]


def two_laws(ts, t, q, u, ps, rs, rl):
    """Mean of the CAM 3.0 formula and COARE 3.5 (sea surface taken as skin) at 10 m, and half
    their difference."""
    m = np.isfinite(ts + t + q + u)
    o = np.full((4,) + ts.shape, np.nan)
    a = [np.broadcast_to(x, ts.shape)[m].astype(float) for x in (ts, t, q, u, ps, rs, rl)]
    o[0][m], o[1][m] = cam3_law(*a[:4], 10.0, a[4])
    o[2][m], o[3][m] = coare_law(*a[:4], 10.0, a[4], a[5], a[6], 0)
    return o


def b_report(run, good=False):
    r, cnt = sea_load(run)
    o = nocs()
    m = classes(run)["sea"] & (cnt > 0) & (o["cov"] > 0.5)
    if good:
        m &= np.all([o[f"{v}_qflag"] >= 0.5 for v in ("at", "sst", "qair", "wspd")], axis=0)
    wt = weights() / 12
    shf, lhf, ts = clim(run, "shf"), clim(run, "lhf"), clim(run, "ts")
    ps, rs, rl = clim(run, "ps"), clim(run, "rsds"), clim(run, "rlds")
    qs = SALT * qsat(ts, ps)
    dt, dq, u = r["dt10"], r["dq10"], r["u10"]
    # observed differences put on the model's own sea surface, so that only the state above it differs
    T = lambda d: ts - d
    laws = {
        "model": two_laws(ts, T(dt), qs - dq, u, ps, rs, rl),
        "obs": two_laws(ts, T(o["dt"]), qs - o["dq"] / 1e3, o["wspd"], ps, rs, rl),
        "dT": two_laws(ts, T(o["dt"]), qs - dq, u, ps, rs, rl),
        "dq": two_laws(ts, T(dt), qs - o["dq"] / 1e3, u, ps, rs, rl),
        "U": two_laws(ts, T(dt), qs - dq, o["wspd"], ps, rs, rl),
        "dT+err": two_laws(ts, T(o["dt"] + 0.28), qs - o["dq"] / 1e3, o["wspd"], ps, rs, rl),
    }
    print(f"{run}: sea cells with NOCS v2.0 values (1997-2006){', flagged good only' if good else ''}; 10 m; model | NOCS")
    out = {}
    for nm, a, b, c, d in REGIONS:
        w = wt * m * region(a, b, c, d)
        M = lambda x: mean(x, w)
        h = {k: (M(v[0]) + M(v[2])) / 2 for k, v in laws.items()}
        e = {k: (M(v[1]) + M(v[3])) / 2 for k, v in laws.items()}
        law_h = [M(r["h_cam2"]) - M(shf), M(r["h_co0"]) - M(shf)]
        law_e = [M(r["le_cam2"]) - M(lhf), M(r["le_co0"]) - M(lhf)]
        out[nm] = dict(area=float(w.sum()), dt=[M(dt), M(o["dt"])], dq=[1e3 * M(dq), M(o["dq"])], u=[M(u), M(o["wspd"])],
                       sst=[M(ts) - 273.15, M(o["sst"])], h=[M(shf), M(o["shf"])], le=[M(lhf), M(o["lhf"])],
                       law_h=law_h, law_e=law_e, state_h=h["obs"] - h["model"], state_e=e["obs"] - e["model"],
                       state_h_err=h["dT+err"] - h["obs"], parts_h={k: h[k] - h["model"] for k in ("dT", "dq", "U")},
                       parts_e={k: e[k] - e["model"] for k in ("dT", "dq", "U")})
        x = out[nm]
        print(f"{nm:8s} area {x['area']:.3f} SST-T {x['dt'][0]:5.2f} |{x['dt'][1]:5.2f}  qs-q {x['dq'][0]:5.2f} |{x['dq'][1]:5.2f} U {x['u'][0]:5.2f} |{x['u'][1]:5.2f}  SST {x['sst'][0]:.2f} |{x['sst'][1]:.2f}  H {x['h'][0]:6.1f} |{x['h'][1]:6.1f}  LE {x['le'][0]:6.1f} |{x['le'][1]:6.1f}")
        print(f"         law term H {law_h[0]:+.1f} (CAM3) {law_h[1]:+.1f} (COARE), LE {law_e[0]:+.1f} {law_e[1]:+.1f}; state term H {x['state_h']:+.1f} +- {x['state_h_err']:.1f} (dT {x['parts_h']['dT']:+.1f} dq {x['parts_h']['dq']:+.1f} U {x['parts_h']['U']:+.1f}), LE {x['state_e']:+.1f} (dT {x['parts_e']['dT']:+.1f} dq {x['parts_e']['dq']:+.1f} U {x['parts_e']['U']:+.1f})")
    json.dump(out, open(f"{OUT}/b_{run}{'_good' if good else ''}.json", "w"), indent=1)


# --- C ----------------------------------------------------------------------------------------
RAW = "/home/blue-whale/Projects/ToyClimateModel/reference/raw"
# the first six are the boxes of tools/dry_rain.py; the others were fixed before their values were read
BOXES = [("Sahara", 18, 30, -10, 30), ("Arabia", 18, 28, 42, 55), ("central Asia", 36, 48, 52, 80),
         ("Australia", -30, -20, 120, 140), ("SW US", 30, 40, -120, -105), ("southern Africa", -30, -18, 14, 28),
         ("Amazon", -12, 2, -72, -52), ("Congo", -6, 5, 14, 30), ("India", 10, 28, 74, 88), ("Europe", 44, 56, 0, 40),
         ("eastern US", 32, 46, -95, -78), ("boreal Asia", 55, 68, 60, 130), ("boreal America", 52, 65, -125, -80)]


def land_ref():
    """Monthly reference on the T42 grid: evaporation X-BASE 2003-2012 [W m-2], net radiation CERES EBAF
    Ed4.1, rain GPCP 1991-2020 [W m-2 of latent heat]."""
    import netCDF4

    f = f"{OUT}/land_t42.npz"
    if os.path.exists(f):
        return dict(np.load(f))
    st = []
    for y in range(2003, 2013):
        d = netCDF4.Dataset(f"{OUT}/ref/xbase/ET_{y}.nc")
        st.append(np.ma.filled(d["ET"][:].astype(float), np.nan))
        la, lo = d["lat"][:].data.astype(float), d["lon"][:].data.astype(float)
    et, cov = to_t42(np.nanmean(st, axis=0) / 3600 * LV, la, lo)
    d = netCDF4.Dataset(glob.glob(f"{RAW}/ceres_ebaf/*.nc")[0])
    g = lambda v: to_t42(np.ma.filled(d[v][:].astype(float), np.nan), d["lat"][:].data.astype(float), d["lon"][:].data.astype(float))[0]
    rn = g("sfc_net_tot_all_mon")
    d = netCDF4.Dataset(f"{RAW}/gpcp/precip.mon.ltm.1991-2020.nc")
    p, _ = to_t42(np.ma.filled(d["precip"][:].astype(float), np.nan) / 86400 * LV, d["lat"][:].data.astype(float), d["lon"][:].data.astype(float))
    r = dict(le=et, cov=cov, rn=rn, p=p)
    np.savez_compressed(f, **r)
    return r


def land_state(run):
    h, e = clim(run, "shf"), clim(run, "lhf")
    return dict(h=h, le=e, rn=clim(run, "sfc_net") + h + e, p=clim(run, "precip") * LV, w=clim(run, "mrso"), snw=clim(run, "snw"))


def dryness_curve(ef, phi, w, x):
    """EF as a function of ln(dryness): weighted means in 16 equal-count bins, linear between."""
    o = np.argsort(phi)
    b = np.array_split(o, 16)
    cx = np.array([np.average(np.log(phi[i]), weights=w[i]) for i in b])
    cy = np.array([np.average(ef[i], weights=w[i]) for i in b])
    return np.interp(np.log(x), cx, cy), cx, cy


def land_report(run):
    r, m = land_ref(), land_state(run)
    lat, lon = latlon()
    lo = (lon + 180) % 360 - 180
    A = weights()
    ok = (static(run, "land") >= 0.99) & (r["cov"].mean(0) > 0.5) & (lat > -60)[:, None] & np.isfinite(r["le"].mean(0))
    y = {k: v.mean(0) for k, v in m.items()}
    o = {k: v.mean(0) for k, v in r.items()}
    raw = o["le"].copy()
    o["le"] = np.minimum(raw, o["p"])  # X-BASE evaporates more than the rain in deserts (Nelson et al. 2024)
    rel = {}
    use = ok & (o["rn"] > 20) & (y["rn"] > 20)
    phi_o, phi_m = o["rn"] / np.maximum(o["p"], 0.5), y["rn"] / np.maximum(y["p"], 0.5)
    x = np.full((2, 64, 128), np.nan)
    for i, ph in enumerate((phi_o, phi_m)):
        x[i][use], cx, cy = dryness_curve((o["le"] / o["rn"])[use], phi_o[use], (A * o["rn"])[use], ph[use])
    print(f"{run}: land cells {ok.sum()} ({A[ok].sum():.3f} of the globe), of them with net radiation > 20 W m-2 in both {use.sum()}; W m-2, year")
    print("region               share |  Rn mod  ref |  LE mod  ref (uncapped) |  H mod  ref |  P mod  ref | EF mod  ref | dEF: rain, scheme | H gap: partition, energy | wet beta")
    beta = np.clip(m["w"] / 112.5, 0, 1).mean(0)
    reg = [("all land", ok)] + [(f"{a}..{b}", ok & ((lat > a) & (lat <= b))[:, None]) for a, b in ((50, 90), (25, 50), (0, 25), (-25, 0), (-60, -25))]
    reg += [(n, ok & ((lat >= s) & (lat <= t))[:, None] & ((lo >= w) & (lo <= e))[None]) for n, s, t, w, e in BOXES]
    out = {}
    for n, k in reg:
        M = lambda q, k=k: float(np.average(q[k], weights=A[k]))
        ku = k & use
        U = lambda q: float(np.average(q[ku], weights=A[ku]))
        em, eo = M(y["le"]) / (M(y["le"]) + M(y["h"])), M(o["le"]) / M(o["rn"])
        er_o, er_m = U(x[0] * o["rn"]) / U(o["rn"]), U(x[1] * y["rn"]) / U(y["rn"])
        eum = U(y["le"]) / (U(y["le"]) + U(y["h"]))
        eu_o = U(o["le"]) / U(o["rn"])
        rno = M(o["rn"])
        rnm = M(y["le"]) + M(y["h"])
        part, en = (em - eo) * rno, (1 - em) * (rno - rnm)
        out[n] = dict(share=float(A[k].sum()), rn=[rnm, rno], le=[M(y["le"]), M(o["le"]), M(raw)], h=[M(y["h"]), rno - M(o["le"])], p=[M(y["p"]), M(o["p"])], ef=[em, eo],
                      d_rain=er_m - er_o, d_scheme=eum - er_m, d_curve=er_o - eu_o, part=part, energy=en, beta=M(beta))
        q = out[n]
        print(f"{n:16s} {k.sum():4d} {q['share']:.4f} | {rnm:5.1f} {rno:5.1f} | {q['le'][0]:5.1f} {q['le'][1]:5.1f} ({q['le'][2]:5.1f}) | {q['h'][0]:5.1f} {q['h'][1]:5.1f} | {q['p'][0]:5.1f} {q['p'][1]:5.1f} | {em:.2f} {eo:.2f} | {q['d_rain']:+.2f} {q['d_scheme']:+.2f} ({q['d_curve']:+.2f}) | {part:+5.1f} {en:+5.1f} | {q['beta']:.2f}")
    json.dump(out, open(f"{OUT}/c_{run}.json", "w"), indent=1)
    return x, use, phi_o, phi_m, o, y, A, (cx, cy)


def land_months(run):
    r, m = land_ref(), land_state(run)
    lat, lon = latlon()
    lo = (lon + 180) % 360 - 180
    A = weights()
    ok = (static(run, "land") >= 0.99) & (r["cov"].mean(0) > 0.5) & (lat > -60)[:, None] & np.isfinite(r["le"]).all(0)
    print(run, "by month, model / reference: EF = LE/(LE+H) model, LE/Rn reference (ground heat inside); beta of the bucket")
    S = {}
    if glob.glob(f"{OUT}/ref/somo/*.npz"):
        z = [np.load(f) for f in glob.glob(f"{OUT}/ref/somo/*.npz")]
        S["s"], _ = to_t42(np.mean([q["m"] for q in z], axis=0).astype(float), z[0]["la"].astype(float), z[0]["lo"].astype(float))
    for n, s, t, w, e in BOXES:
        k = ok & ((lat >= s) & (lat <= t))[:, None] & ((lo >= w) & (lo <= e))[None]
        M = lambda q: (q[:, k] * A[k]).sum(1) / A[k].sum()
        lm, hm, lo_, rn = M(m["le"]), M(m["h"]), M(r["le"]), M(r["rn"])
        f = lambda v, d=0: " ".join(f"{x:5.{d}f}" for x in v)
        print(f"{n}\n  LE mod {f(lm)}\n  LE ref {f(lo_)}\n  EF mod {f(np.where(lm+hm > 20, lm/(lm+hm), np.nan), 2)}\n  EF ref {f(np.where(rn > 20, lo_/rn, np.nan), 2)}\n  beta   {f(M(np.clip(m['w']/112.5, 0, 1)), 2)}")
        if S:
            kk = k & np.isfinite(S["s"]).all(0)
            q, b = ((x[:, kk] * A[kk]).sum(1) / A[kk].sum() for x in (S["s"], m["w"]))
            print(f"  SoMo   {f(q, 3)}   month of max/min: model {b.argmax()+1}/{b.argmin()+1}, SoMo {q.argmax()+1}/{q.argmin()+1}, r {np.corrcoef(b, q)[0, 1]:+.2f}")


def wet_limit(run):
    """The model's land evaporation beside what a wet surface gives after Priestley & Taylor (1972):
    alpha s/(s + gamma) R_n, alpha = 1.26, times the bucket's beta. No warm-air supply in it."""
    m = land_state(run)
    ta, ts = clim(run, "tas"), clim(run, "ts")
    ps = clim(run, "ps")
    lat, _ = latlon()
    A = weights()
    ok = (static(run, "land") >= 0.99) & (lat > -60)[:, None]
    slope = (qsat(ta + 0.5, ps) - qsat(ta - 0.5, ps)) * LV / CP  # s/gamma
    pt = 1.26 * slope / (1 + slope) * np.maximum(m["rn"], 0)
    fs = m["snw"] / (m["snw"] + 8.8)
    beta = np.clip(m["w"] / 112.5, 0, 1)
    be = fs + (1 - fs) * beta
    print(run, "land, W m-2: LE model | wet-surface rate x beta | LE model where H < 0, share of area-months with H < 0 | T_s - T_2m")
    for n, a, b in (("land", -60, 90), ("50N..90N", 50, 90), ("25..50N", 25, 50), ("0..25N", 0, 25), ("25S..0", -25, 0), ("60S..25S", -60, -25)):
        w = A * (ok & ((lat > a) & (lat <= b))[:, None])
        for q, mo in (("year", range(12)), ("Jun-Aug", (5, 6, 7)), ("Dec-Feb", (11, 0, 1))):
            mo = list(mo)
            M = lambda x: float((x[mo] * w).sum() / (w.sum() * len(mo)))
            print(f"  {n:9s} {q:8s} Rn {M(m['rn']):6.1f} LE {M(m['le']):6.1f} | {M(pt * be):6.1f} | H {M(m['h']):6.1f}, H<0 {M((m['h'] < 0) * 1.0):.2f}, LE there {M(m['le'] * (m['h'] < 0)):5.1f} | {M(ts - ta):+.2f}  beta {M(be):.2f}")


def figure_land():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    _, use, po, pm, o, y, A, (cx, cy) = land_report("gate")
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#8a8984", "text.color": "#191919"})
    f, ax = plt.subplots(1, 2, figsize=(10, 4.4), facecolor="#ffffff")
    a = ax[0]
    em = y["le"] / (y["le"] + y["h"])
    a.scatter(pm[use], em[use], s=6, color="#257de0", alpha=0.25, lw=0)
    _, mx, my = dryness_curve(em[use], pm[use], (A * y["rn"])[use], np.ones(1))
    a.plot(np.exp(mx), my, color="#257de0", lw=2, label="model")
    a.plot(np.exp(cx), cy, color="#f47230", lw=2, label="reference (X-BASE, CERES, GPCP)")
    a.set_xscale("log")
    a.set_xlim(0.3, 20)
    a.set_ylim(0, 1.8)
    a.set_xticks([0.5, 1, 2, 5, 10, 20], ["0.5", "1", "2", "5", "10", "20"])
    a.set_xlabel("dryness: net radiation / (L x rain)")
    a.axhline(1, color="#8a8984", lw=0.8)
    a.set_title("Evaporative fraction of land, year", loc="left", fontsize=10)
    a.legend(frameon=False, loc="upper right")
    c = json.load(open(f"{OUT}/c_gate.json"))
    n = [b[0] for b in BOXES][::-1]
    a = ax[1]
    i = np.arange(len(n))
    for k in i:
        a.plot(c[n[k]]["ef"], [k, k], color="#c9c8c2", lw=2, zorder=1)
    a.scatter([c[q]["ef"][0] for q in n], i, s=50, color="#257de0", zorder=2, label="model")
    a.scatter([c[q]["ef"][1] for q in n], i, s=50, color="#f47230", zorder=2, label="reference")
    a.set_yticks(i, n)
    a.set_xlim(0, 1.7)
    a.axvline(1, color="#8a8984", lw=0.8)
    a.set_title("Evaporative fraction by region, year", loc="left", fontsize=10)
    a.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.25), ncol=2)
    for a in ax:
        a.grid(color="#e6e5e0", lw=0.6)
        a.set_axisbelow(True)
    f.tight_layout()
    f.savefig(f"{ROOT}/docs/figures/surface_heat_land.png", dpi=110)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "sea":
        sea(a[1], int(a[2]), int(a[3]))
    elif a[0] == "station":
        station()
    elif a[0] == "sea-report":
        sea_report(a[1])
    elif a[0] in ("icoads", "ledger", "laws"):
        {"icoads": icoads_report, "ledger": ledger, "laws": laws_report}[a[0]](a[1])
    elif a[0] in ("land", "land-months", "wet"):
        {"land": land_report, "land-months": land_months, "wet": wet_limit}[a[0]](a[1])
    elif a[0] == "fig-land":
        figure_land()
    elif a[0] == "ncep":
        ncep_report()
    elif a[0] == "fig-sea":
        figure_sea()
    elif a[0] == "nocs":
        b_report(a[1], len(a) > 2)
